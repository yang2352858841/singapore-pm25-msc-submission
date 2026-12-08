"""Focused launcher safety tests. Fixtures never alter shared models or environments."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import launcher


def test_missing_model_lists_exact_file(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher, "ROOT", tmp_path)
    monkeypatch.setattr(launcher, "APP", tmp_path / "streamlit_app.py")
    (tmp_path / "streamlit_app.py").touch()
    (tmp_path / "configs").mkdir()
    replay = {
        "feature_contract": {
            "reference_spec_path": "spec.csv",
            "phase3_feature_config_path": "features.json",
        },
        "historical_input": {"wide_path": "wide.csv", "split_manifest_path": "split.json"},
        "model_pack": {
            "path": "models/replay",
            "manifest": "manifest.json",
            "expected_filename_by_horizon": {"1": "missing_h1.ubj"},
        },
    }
    live = {
        "source": {"registry_path": "sources.json"},
        "runtime": {
            "deployment_model_pack": {
                "path": "models/live",
                "manifest": "manifest.json",
                "expected_filename_by_horizon": {"1": "live_h1.ubj"},
            }
        },
    }
    (tmp_path / "configs/forecast_vertical_slice_v0.json").write_text(json.dumps(replay))
    (tmp_path / "configs/live_pm25_runtime_v1.json").write_text(json.dumps(live))
    with pytest.raises(launcher.LaunchError, match="missing_h1.ubj"):
        launcher.check_application(Path(sys.executable), launcher.Log(tmp_path / "logs"))


@pytest.mark.parametrize("path", ["../outside", "reports/final/protected.csv"])
def test_runtime_paths_cannot_escape_or_enter_scientific_release(path):
    with pytest.raises(launcher.LaunchError):
        launcher.local_path(path)


def test_unrelated_port_is_never_reused():
    fake = {"command": f'"{sys.executable}" -m http.server 18500', "pid": 123, "ports": [18500]}
    assert not launcher.is_project_process(fake)
    assert launcher.existing_instance([fake]) is None


def test_relative_app_identity_is_ambiguous():
    assert not launcher.is_project_process({"command": "python -m streamlit run streamlit_app.py"})


def test_absolute_app_identity_preserves_spaces():
    command = subprocess.list2cmdline([sys.executable, "-m", "streamlit", "run", str(launcher.APP)])
    assert launcher.is_project_process({"command": command})


def test_port_conflict_selects_another_without_killing_owner():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen()
        port = sock.getsockname()[1]
        if port > 65525:
            pytest.skip("ephemeral port too high for ten-port test")
        assert launcher.free_port(port) != port
        assert sock.getsockname()[1] == port


def test_unowned_incomplete_environment_is_not_modified(tmp_path):
    env = tmp_path / "existing-env"
    env.mkdir()
    sentinel = env / "other-session.txt"
    sentinel.write_text("preserve")
    with pytest.raises(launcher.LaunchError, match="拒绝修改"):
        launcher.ensure_environment(launcher.Log(tmp_path / "logs"), env)
    assert sentinel.read_text() == "preserve"
    assert list(env.iterdir()) == [sentinel]


def test_shared_healthy_environment_skips_install(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher, "ROOT", tmp_path)
    monkeypatch.setattr(launcher, "compatible", lambda p: True)
    monkeypatch.setattr(launcher, "dependency_probe", lambda p: {"ok": True})
    assert launcher.ensure_environment(launcher.Log(tmp_path / "logs")) == (
        launcher.environment_python(tmp_path / ".venv")
    )
    assert not (tmp_path / ".venv-pm25").exists()


def test_failed_install_has_log_and_no_success_marker(tmp_path, monkeypatch):
    env = tmp_path / "owned-env"
    env.mkdir()
    (env / "pm25-launcher-owner.json").write_text(
        json.dumps({"schema": 1, "project": str(launcher.ROOT), "environment": str(env)})
    )
    candidate = launcher.environment_python(env)
    candidate.parent.mkdir()
    candidate.touch()
    monkeypatch.setattr(launcher, "compatible", lambda p: True)
    monkeypatch.setattr(
        launcher, "dependency_probe", lambda p: {"ok": False, "errors": ["missing numpy"]}
    )
    monkeypatch.setattr(
        launcher,
        "capture",
        lambda *a, **kw: subprocess.CompletedProcess(
            a, 1, "", "ConnectionError: network unavailable"
        ),
    )
    log = launcher.Log(tmp_path / "logs")
    with pytest.raises(launcher.LaunchError, match="再次双击"):
        launcher.ensure_environment(log, env)
    assert not (env / "pm25-launcher-installed.json").exists()
    assert "network unavailable" in log.path.read_text(encoding="utf-8")


def test_install_timeout_preserves_partial_download_log(tmp_path, monkeypatch):
    def timeout(*_args, **_kwargs):
        raise subprocess.TimeoutExpired(
            "pip", 20, output=b"Downloaded partial wheel", stderr=b"network lost"
        )

    monkeypatch.setattr(launcher, "capture", timeout)
    log = launcher.Log(tmp_path / "logs")
    with pytest.raises(launcher.LaunchError, match="超时"):
        launcher.install_dependencies(["pip"], log)
    text = log.path.read_text(encoding="utf-8")
    assert "partial wheel" in text and "network lost" in text


def test_no_success_message_before_verified_service(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher, "RUNTIME", tmp_path)
    monkeypatch.setattr(sys, "argv", ["launcher.py", "--detach", "--no-browser"])
    monkeypatch.setattr(launcher, "ensure_environment", lambda *a: Path(sys.executable))
    monkeypatch.setattr(launcher, "check_application", lambda *a: None)
    monkeypatch.setattr(launcher, "process_snapshot", lambda: [])
    log_checked = []

    def server(*a, **kw):
        text = next((tmp_path / "logs").glob("*.log")).read_text(encoding="utf-8")
        assert "PM2.5 预测系统已启动" not in text
        log_checked.append(True)
        raise launcher.LaunchError("server deliberately failed")

    monkeypatch.setattr(launcher, "start_server", server)
    assert launcher.main() == 1
    assert log_checked == [True]


def test_redaction_hides_configured_secrets_and_url_credentials(monkeypatch):
    monkeypatch.setenv("DATA_GOV_SG_API_KEY", "private-demo-key")
    output = launcher.redact("private-demo-key https://user:pass@example.org token=abc123")
    assert "private-demo-key" not in output
    assert "user:pass" not in output
    assert "abc123" not in output


def test_failure_never_opens_browser(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher, "RUNTIME", tmp_path)
    monkeypatch.setattr(sys, "argv", ["launcher.py", "--detach"])
    monkeypatch.setattr(launcher, "ensure_environment", lambda *a: Path(sys.executable))
    monkeypatch.setattr(launcher, "check_application", lambda *a: None)
    monkeypatch.setattr(launcher, "process_snapshot", lambda: [])

    def fail(*a, **kw):
        raise launcher.LaunchError("health timeout")

    monkeypatch.setattr(launcher, "start_server", fail)
    calls = []
    monkeypatch.setattr(launcher.webbrowser, "open", lambda url: calls.append(url))
    assert launcher.main() == 1
    assert not calls
    text = next((tmp_path / "logs").glob("*.log")).read_text(encoding="utf-8")
    assert "PM2.5 预测系统已启动" not in text


def test_batch_and_powershell_encodings():
    for path in [launcher.ROOT / "START_PM25.bat", launcher.ROOT / "teacher_demo/START_DEMO.bat"]:
        content = path.read_bytes()
        assert b"\r\n" in content
        assert b"\n" not in content.replace(b"\r\n", b"")
    assert (HERE / "start.ps1").read_bytes().startswith(b"\xef\xbb\xbf")


def test_runtime_environment_never_uses_system_site_packages():
    assert "PYTHONPATH" not in launcher.child_environment()
    assert "PYTHONHOME" not in launcher.child_environment()
    assert launcher.child_environment()["PYTHONDONTWRITEBYTECODE"] == "1"


def test_version_file_changes_change_environment_fingerprint(tmp_path, monkeypatch):
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("numpy==2.2.6\n")
    monkeypatch.setattr(launcher, "REQUIREMENTS", requirements)
    old = launcher.requirement_hash()
    requirements.write_text("numpy==2.2.7\n")
    assert launcher.requirement_hash() != old


@pytest.mark.skipif(os.name != "nt", reason="Windows process identity test")
def test_listener_snapshot_does_not_mutate_services():
    snapshot = launcher.process_snapshot()
    assert isinstance(snapshot, list)
    assert all({"pid", "started", "command", "ports"} <= row.keys() for row in snapshot)
