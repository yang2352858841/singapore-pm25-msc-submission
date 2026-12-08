"""Local launcher control plane; no training, scoring, downloads of data, or Git writes."""

from __future__ import annotations

import argparse
import contextlib
import ctypes
import hashlib
import json
import os
import re
import socket
import subprocess
import time
import uuid
import venv
import webbrowser
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RUNTIME = ROOT / ".pm25-launcher"
REQUIREMENTS = HERE / "requirements.txt"
APP = ROOT / "streamlit_app.py"
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class LaunchError(RuntimeError):
    """An actionable launch failure suitable for the local console."""


def redact(text: str) -> str:
    """Remove configured secrets and credential-bearing URLs from launcher logs."""
    for key, value in os.environ.items():
        if value and len(value) >= 4 and re.search(r"KEY|TOKEN|PASSWORD|SECRET", key, re.I):
            text = text.replace(value, "[REDACTED]")
    text = re.sub(r"(https?://)[^\s/@]+:[^\s/@]+@", r"\1[REDACTED]@", text)
    return re.sub(r"(?i)((?:api[_-]?key|token|password)=)[^\s&]+", r"\1[REDACTED]", text)


class Log:
    def __init__(self, directory: Path):
        directory.mkdir(parents=True, exist_ok=True)
        self.path = (
            directory / f"launch-{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}.log"
        )

    def write(self, text: str, *, console: bool = True) -> None:
        clean = redact(str(text))
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(clean.rstrip() + "\n")
        if console:
            print(clean, flush=True)


def child_environment() -> dict[str, str]:
    env = dict(os.environ)
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    # Do not let an unrelated PYTHONPATH/PYTHONHOME redirect this app's imports.
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    return env


def capture(args: list[str], *, timeout: float = 90) -> subprocess.CompletedProcess:
    return subprocess.run(
        args,
        cwd=ROOT,
        env=child_environment(),
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        timeout=timeout,
        creationflags=NO_WINDOW,
        check=False,
    )


def atomic_json(path: Path, payload: dict) -> None:
    temporary = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


@contextlib.contextmanager
def launch_lock(path: Path, timeout: float = 900):
    """OS-backed lock: concurrent clicks wait; process exit always releases it."""
    with path.open("a+b") as handle:
        handle.seek(0, 2)
        if handle.tell() == 0:
            handle.write(b"0")
            handle.flush()
        deadline = time.monotonic() + timeout
        announced = False
        while True:
            try:
                handle.seek(0)
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if not announced:
                    print("另一个启动窗口正在初始化，等待其完成；不会重复安装或启动。", flush=True)
                    announced = True
                if time.monotonic() >= deadline:
                    raise LaunchError("等待另一个启动窗口超时。请检查其状态后重试。") from None
                time.sleep(0.5)
        try:
            yield
        finally:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle, fcntl.LOCK_UN)


def environment_python(directory: Path) -> Path:
    return directory / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def compatible(python: Path) -> bool:
    if not python.is_file():
        return False
    try:
        result = capture(
            [
                str(python),
                "-I",
                "-c",
                "import sys,struct; sys.exit(0 if sys.version_info[:2] in "
                "((3,12),(3,11)) and struct.calcsize('P')==8 "
                "and sys.prefix!=sys.base_prefix else 1)",
            ],
            timeout=15,
        )
        return result.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def dependency_probe(python: Path) -> dict:
    result = capture([str(python), str(HERE / "probe.py"), "dependencies"])
    try:
        return json.loads(result.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"ok": False, "errors": ["依赖检查未返回有效结果：" + result.stderr[-1500:]]}


def requirement_hash() -> str:
    return hashlib.sha256(REQUIREMENTS.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def ensure_environment(log: Log, explicit: Path | None = None) -> Path:
    """Reuse healthy shared .venv read-only; install only into our owned environment."""
    owned = explicit or ROOT / ".venv-pm25"
    owned = owned.resolve()
    if owned == ROOT or owned == (ROOT / ".venv").resolve():
        raise LaunchError("安装目标不能是项目根目录或共享 .venv；请使用启动器专属环境。")
    candidate = environment_python(owned)
    if not explicit and not owned.exists():
        shared = environment_python(ROOT / ".venv")
        if compatible(shared):
            check = dependency_probe(shared)
            if check["ok"]:
                log.write("现有 .venv 导入与固定版本核对通过，跳过安装（只读复用）。")
                return shared
            log.write("共享 .venv 依赖不完整；将使用独立 .venv-pm25，不修改共享环境。")
    owner_file = owned / "pm25-launcher-owner.json"
    owner = {"schema": 1, "project": str(ROOT), "environment": str(owned)}
    if owned.exists() and not owner_file.is_file():
        if compatible(candidate) and dependency_probe(candidate)["ok"]:
            log.write(f"环境核对通过，跳过安装（只读复用）：{owned}")
            return candidate
        raise LaunchError(f"环境目录已存在且不归本启动器管理，拒绝修改：{owned}")
    if owner_file.is_file():
        try:
            if json.loads(owner_file.read_text(encoding="utf-8")) != owner:
                raise ValueError("owner differs")
        except (ValueError, OSError) as error:
            raise LaunchError(f"环境所有权记录不匹配，拒绝修改：{owned}") from error
    else:
        owned.mkdir(parents=True, exist_ok=False)
        atomic_json(owner_file, owner)
        (owned / ".gitignore").write_text("*\n", encoding="utf-8")
    if not candidate.exists():
        log.write(f"首次初始化：创建独立虚拟环境 {owned}")
        venv.EnvBuilder(with_pip=True).create(owned)
    if not compatible(candidate):
        raise LaunchError(f"独立环境不是兼容的 64 位 Python 3.12 / 3.11：{owned}。不会自动删除。")
    check = dependency_probe(candidate)
    stamp = owned / "pm25-launcher-installed.json"
    previous = {}
    if stamp.is_file():
        try:
            previous = json.loads(stamp.read_text(encoding="utf-8"))
        except ValueError:
            pass
    if check["ok"]:
        log.write("固定版本及实际导入通过，跳过下载和安装。")
    else:
        log.write("依赖需要安装/修复：" + "; ".join(check["errors"]))
        log.write("从官方 PyPI 安装固定 CPU 运行依赖；首次运行可能需要几分钟。")
        # --isolated ignores pip user settings and environment index overrides.
        args = [
            str(candidate),
            "-m",
            "pip",
            "--isolated",
            "--disable-pip-version-check",
            "install",
            "--no-input",
            "--only-binary=:all:",
            "--retries",
            "2",
            "--timeout",
            "20",
            "--index-url",
            "https://pypi.org/simple",
            "-r",
            str(REQUIREMENTS),
        ]
        if check.get("broken_imports"):
            # Repair only the direct distributions proven broken by an import.
            repair = args[: args.index("-r")] + ["--force-reinstall", "--no-deps"]
            pins = {
                line.split("==")[0]: line
                for line in REQUIREMENTS.read_text().splitlines()
                if line and not line.startswith("#")
            }
            repair += [pins[name] for name in check["broken_imports"]]
            log.write("修复无法导入的包：" + ", ".join(check["broken_imports"]))
            install_dependencies(repair, log)
        install_dependencies(args, log)
        check = dependency_probe(candidate)
        if not check["ok"]:
            raise LaunchError("安装后实际导入仍失败：" + "; ".join(check["errors"]))
    if (
        not check["ok"]
        or previous.get("requirements_sha256") != requirement_hash()
        or (previous.get("versions") != check["versions"])
    ):
        consistency = capture([str(candidate), "-m", "pip", "check"])
        if consistency.returncode:
            log.write(consistency.stdout + consistency.stderr, console=False)
            raise LaunchError("依赖一致性检查失败，详见日志。")
    atomic_json(
        stamp,
        {
            "requirements_sha256": requirement_hash(),
            "versions": check["versions"],
            "python": str(candidate),
        },
    )
    return candidate


def install_dependencies(args: list[str], log: Log) -> None:
    """Keep partial pip output on timeouts and failure; never hide a failed install."""
    try:
        result = capture(args, timeout=1200)
    except subprocess.TimeoutExpired as error:
        for partial in (error.stdout, error.stderr):
            if partial:
                log.write(
                    partial.decode("utf-8", errors="replace")
                    if isinstance(partial, bytes)
                    else partial,
                    console=False,
                )
        raise LaunchError("依赖安装超时；已保留下载日志，恢复网络后再次双击重试。") from error
    log.write(result.stdout + result.stderr, console=False)
    if result.returncode:
        raise LaunchError("依赖安装失败（可能网络中断）。日志已保留；恢复网络后再次双击即可重试。")


def local_path(configured: str) -> Path:
    path = (ROOT / configured).resolve()
    if not path.is_relative_to(ROOT):
        raise LaunchError(f"配置路径越出项目目录：{configured}")
    # Never enter the protected scientific release, even via a changed config.
    if path.is_relative_to(ROOT / "reports/final"):
        raise LaunchError("启动器禁止使用科学 final release 路径。")
    return path


def required_files() -> list[Path]:
    """Resolve named runtime files only; never enumerate datasets or the repository."""
    files = [
        APP,
        ROOT / "configs/forecast_vertical_slice_v0.json",
        ROOT / "configs/live_pm25_runtime_v1.json",
    ]
    for path in files:
        if not path.is_file():
            raise LaunchError(f"缺少必要文件：{path.relative_to(ROOT)}")
    replay = json.loads(files[1].read_text(encoding="utf-8-sig"))
    live = json.loads(files[2].read_text(encoding="utf-8-sig"))
    for key in ("reference_spec_path", "phase3_feature_config_path"):
        files.append(local_path(replay["feature_contract"][key]))
    for key in ("wide_path", "split_manifest_path"):
        files.append(local_path(replay["historical_input"][key]))
    files.append(local_path(live["source"]["registry_path"]))
    for pack in (replay["model_pack"], live["runtime"]["deployment_model_pack"]):
        directory = local_path(pack["path"])
        files.append(local_path(str(directory.relative_to(ROOT) / pack["manifest"])))
        for filename in pack["expected_filename_by_horizon"].values():
            files.append(local_path(str(directory.relative_to(ROOT) / filename)))
    return files


def check_application(python: Path, log: Log) -> None:
    missing = [str(p.relative_to(ROOT)) for p in required_files() if not p.is_file()]
    if missing:
        raise LaunchError("缺少必要模型/配置/输入文件：\n" + "\n".join(missing))
    result = capture([str(python), str(HERE / "probe.py"), "application"], timeout=120)
    log.write(result.stdout + result.stderr, console=False)
    try:
        report = json.loads(result.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        raise LaunchError("模型/页面预检查没有返回有效结果，请查看日志。") from None
    if result.returncode or not report["ok"]:
        raise LaunchError("模型/页面预检查失败：" + "; ".join(report.get("errors", [])))
    log.write("12 个模型的哈希和特征检查通过，三模型离线回放预检和初始页面通过。")
    log.write("官方数据尚未请求，LIVE 预测和自动刷新尚未触发。")


def split_windows_command(command: str) -> list[str]:
    argc = ctypes.c_int()
    parse = ctypes.windll.shell32.CommandLineToArgvW
    parse.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_int)]
    parse.restype = ctypes.POINTER(ctypes.c_wchar_p)
    pointer = parse(command, ctypes.byref(argc))
    if not pointer:
        return []
    try:
        return [pointer[i] for i in range(argc.value)]
    finally:
        ctypes.windll.kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        ctypes.windll.kernel32.LocalFree(pointer)


def process_snapshot() -> list[dict]:
    """Read listener owners only. Do not log unrelated command lines or touch processes."""
    if os.name != "nt":
        raise LaunchError("本入口的进程身份检查目前仅在 Windows 验证；macOS 需独立适配。")
    script = """$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false)
$listeners=@(Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue)
$rows=@(foreach($owner in ($listeners.OwningProcess | Sort-Object -Unique)) {
  $p=Get-CimInstance Win32_Process -Filter ('ProcessId='+$owner) -ErrorAction SilentlyContinue
  if($p) { [pscustomobject]@{pid=[int]$p.ProcessId; parent=[int]$p.ParentProcessId; started=$p.CreationDate.ToUniversalTime().ToString('o');
    command=[string]$p.CommandLine; ports=@($listeners | Where-Object OwningProcess -eq $owner | Select-Object -ExpandProperty LocalPort -Unique)} }
})
ConvertTo-Json -InputObject $rows -Compress -Depth 4
"""
    result = capture(["powershell.exe", "-NoLogo", "-NoProfile", "-Command", script], timeout=30)
    if result.returncode:
        raise LaunchError("无法核实端口进程身份。请查看 Windows 网络状态后重试。")
    return json.loads(result.stdout or "[]")


def is_project_process(row: dict) -> bool:
    args = split_windows_command(row.get("command", ""))
    # Both our wrapper and a manually started Streamlit with an absolute app path
    # can be proven to belong here. An ambiguous relative path is never adopted.
    managed = str(HERE / "serve.py").casefold() in [a.casefold() for a in args]
    direct = any(args[i : i + 3] == ["-m", "streamlit", "run"] for i in range(len(args)))
    return (managed or direct) and str(APP).casefold() in [a.casefold() for a in args]


def health(port: int) -> bool:
    """Local probes bypass HTTP proxies; neither probe reads official API data."""
    opener = build_opener(ProxyHandler({}))
    try:
        with opener.open(f"http://127.0.0.1:{port}/_stcore/health", timeout=2) as response:
            if response.status != 200 or response.read(64).strip() != b"ok":
                return False
        with opener.open(f"http://127.0.0.1:{port}/", timeout=2) as response:
            return response.status == 200 and b"streamlit" in response.read(65536).lower()
    except (OSError, ValueError):
        return False


def free_port(preferred: int) -> int:
    for port in range(preferred, preferred + 10):
        try:
            with socket.socket() as sock:
                if os.name == "nt":
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
                sock.bind(("127.0.0.1", port))
                return port
        except OSError:
            continue
    raise LaunchError(f"{preferred}–{preferred + 9} 端口均不可用；不会关闭任何占用进程。")


def existing_instance(rows: list[dict]) -> tuple[dict, int] | None:
    for row in rows:
        if is_project_process(row):
            for port in row["ports"]:
                if health(int(port)):
                    return row, int(port)
    return None


def start_server(
    python: Path, preferred: int, log: Log, *, detached: bool = False
) -> tuple[subprocess.Popen, int, dict]:
    port = free_port(preferred)
    if port != preferred:
        log.write(f"端口 {preferred} 已被占用，保留该进程并改用 {port}。")
    server_log = log.path.with_name(log.path.stem + "-server.log")
    child = subprocess.Popen(
        [
            str(python),
            str(HERE / "serve.py"),
            str(APP),
            str(port),
            str(server_log),
            "0" if detached else str(os.getpid()),
        ],
        cwd=ROOT,
        env=child_environment(),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=NO_WINDOW | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0),
    )
    child.pm25_stop_file = server_log.with_suffix(".stop")
    try:
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            if child.poll() is not None:
                raise LaunchError(f"网页服务提前退出（{child.returncode}）。服务日志：{server_log}")
            if health(port):
                # Check actual listener PID too: a racing unrelated bind cannot pass.
                match = next(
                    (
                        r
                        for r in process_snapshot()
                        if (r["pid"] == child.pid or r.get("parent") == child.pid)
                        and port in r["ports"]
                        and is_project_process(r)
                    ),
                    None,
                )
                if match is not None:
                    return (
                        child,
                        port,
                        {
                            "pid": match["pid"],
                            "controller_child_pid": child.pid,
                            "started": match["started"],
                            "port": port,
                            "project": str(ROOT),
                            "server_log": str(server_log),
                        },
                    )
            time.sleep(0.5)
        raise LaunchError(f"网页健康检查超时；未打开浏览器。服务日志：{server_log}")
    except BaseException:
        stop_child(child)
        raise


def stop_child(child: subprocess.Popen) -> None:
    """Only the Popen handle created by this invocation may be terminated."""
    if child.poll() is None:
        # A Windows venv redirector may own the actual listener as its child.
        stop_file = getattr(child, "pm25_stop_file", None)
        if stop_file is not None:
            stop_file.touch()
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.terminate()
            child.wait(timeout=5)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="新加坡区域 PM2.5 短时浓度预测与趋势解释 — Windows 启动器"
    )
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--detach", action="store_true")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--env-dir", type=Path)
    parser.add_argument("--port", type=int, default=8501)
    args = parser.parse_args()
    if not 1024 <= args.port <= 65525:
        parser.error("port must be between 1024 and 65525")
    log = Log(RUNTIME / "logs")
    child = None
    detached = False
    try:
        log.write("新加坡区域 PM2.5 短时浓度预测与趋势解释")
        log.write(f"启动日志：{log.path}")
        with launch_lock(RUNTIME / "launch.lock"):
            log.write("[2/5] 检查运行环境")
            python = ensure_environment(log, args.env_dir)
            log.write(f"运行 Python：{python}")
            log.write("[3/5] 检查模型文件与应用初始界面")
            check_application(python, log)
            if args.check_only:
                log.write("预检查完成；未启动服务，未打开浏览器。")
                return 0
            log.write("[4/5] 启动网页服务")
            existing = existing_instance(process_snapshot())
            if existing:
                row, port = existing
                log.write(f"已核实本项目实例（PID {row['pid']}），复用当前服务。")
            else:
                child, port, state = start_server(python, args.port, log, detached=args.detach)
                atomic_json(RUNTIME / "instance.json", state)
            url = f"http://127.0.0.1:{port}"
            log.write("[5/5] 打开浏览器（服务器健康检查已通过）")
            if not args.no_browser:
                try:
                    if not webbrowser.open(url):
                        log.write(f"浏览器未自动打开，请手动访问：{url}")
                except Exception:
                    log.write(f"浏览器未自动打开，请手动访问：{url}")
            log.write(f"PM2.5 预测系统已启动：{url}")
            log.write("此状态仅表示服务与初始页面就绪；LIVE 数据/预测请在网页分别确认。")
        if child is None:
            log.write("本窗口没有创建新服务，可关闭；停止服务请使用原启动窗口。")
            return 0
        if args.detach:
            log.write(f"后台诊断模式：服务 PID {child.pid}；状态记录 {RUNTIME / 'instance.json'}")
            detached = True
            return 0
        log.write("保持此窗口运行。输入 Q 后回车停止本窗口创建的服务；Ctrl+C 也可停止。")
        # Polling catches service death without waiting indefinitely for console input.
        import msvcrt

        while child.poll() is None:
            if msvcrt.kbhit():
                key = msvcrt.getwch()
                if key.lower() == "q" or key == "\x03":
                    break
            time.sleep(0.25)
        if child.poll() is not None:
            raise LaunchError(f"服务已退出（{child.returncode}）；请查看对应 server.log。")
        log.write("正在停止本窗口创建的服务。")
        return 0
    except KeyboardInterrupt:
        log.write("已取消启动/停止本窗口创建的服务。")
        return 130
    except Exception as error:
        log.write(f"[失败] {type(error).__name__}: {error}")
        log.write(f"未宣称启动成功。排查日志：{log.path}")
        return 1
    finally:
        if child is not None and not detached:
            stop_child(child)


if __name__ == "__main__":
    raise SystemExit(main())
