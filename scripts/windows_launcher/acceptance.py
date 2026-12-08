r"""Opt-in engineering smoke using owned child processes and development replay only.

Usage: .venv\Scripts\python.exe scripts\windows_launcher\acceptance.py --python <isolated-python>
Does not install packages, modify models, read final predictions, or stop existing services.
"""

from __future__ import annotations

import argparse
import json
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import launcher


class LookalikeHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok" if self.path.endswith("health") else b"Streamlit unrelated fixture")

    def log_message(self, *_args):
        pass


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--python", type=Path, required=True)
    args = parser.parse_args()
    output = launcher.RUNTIME / "acceptance_20261028"
    output.mkdir(parents=True, exist_ok=True)
    log = launcher.Log(output)
    results = {}
    launcher.check_application(args.python, log)
    code = """import sys,json
from pathlib import Path
root=Path(sys.argv[1]); sys.path.insert(0,str(root/'src'))
from pm25_forecasting.forecasting.contracts import ForecastRequest
from pm25_forecasting.forecasting.runtime import forecast_strict_replay,normalize_issue_time
result=forecast_strict_replay(ForecastRequest(issue_time=normalize_issue_time('2024-10-15T14:00:00+08:00')),root=root)
print(json.dumps([p.to_dict() for p in result.forecasts],sort_keys=True))
"""
    forecasts = []
    for python in [launcher.environment_python(launcher.ROOT / ".venv"), args.python]:
        result = launcher.capture([str(python), "-c", code, str(launcher.ROOT)])
        if result.returncode:
            raise launcher.LaunchError(result.stderr)
        forecasts.append(json.loads(result.stdout))
    differences = [
        abs(a["predicted_pm25_ugm3"] - b["predicted_pm25_ugm3"])
        for a, b in zip(*forecasts, strict=True)
    ]
    assert len(differences) == 15 and max(differences) <= 1e-12
    results["cpu_runtime_replay_fidelity"] = {
        "count": 15,
        "maximum_difference": max(differences),
        "issue_time": "2024-10-15T14:00:00+08:00",
        "scope": "engineering only; no scoring",
    }
    with ThreadingHTTPServer(("127.0.0.1", 0), LookalikeHandler) as fake:
        occupied = fake.server_address[1]
        if occupied > 65525:
            raise launcher.LaunchError("Please rerun: OS chose a high ephemeral port")
        thread = threading.Thread(target=fake.serve_forever, daemon=True)
        thread.start()
        child = None
        try:
            assert launcher.health(occupied)
            row = {"command": f'"{sys.executable}" acceptance.py', "pid": 0, "ports": [occupied]}
            assert launcher.existing_instance([row]) is None
            results["unrelated_http_200_not_adopted"] = "PASS"
            child, port, state = launcher.start_server(args.python, occupied, log)
            assert port != occupied and launcher.health(port)
            assert launcher.health(occupied)
            results["real_port_conflict"] = {
                "occupied": occupied,
                "selected": port,
                "pid": state["pid"],
                "unrelated_unchanged": True,
            }
            launcher.stop_child(child)
            deadline = time.monotonic() + 10
            while launcher.health(port) and time.monotonic() < deadline:
                time.sleep(0.25)
            assert not launcher.health(port)
            assert launcher.health(occupied)
            results["owned_stop_only"] = "PASS"
        finally:
            if child is not None:
                launcher.stop_child(child)
            fake.shutdown()
            thread.join(timeout=5)
    # Simulate closing the launch window by letting a separate owned controller
    # exit without a stop signal. Its worker must observe the dead owner.
    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        owner_port = reservation.getsockname()[1]
    if owner_port > 65525:
        raise launcher.LaunchError("Please rerun: OS chose a high ephemeral port")
    owner_code = """import sys,os,json
from pathlib import Path
sys.path.insert(0,sys.argv[1]); import launcher
log=launcher.Log(Path(sys.argv[2]))
child,port,state=launcher.start_server(Path(sys.argv[3]),int(sys.argv[4]),log)
print(json.dumps(state),flush=True)
os._exit(0)
"""
    owner = launcher.capture(
        [
            sys.executable,
            "-X",
            "utf8",
            "-c",
            owner_code,
            str(launcher.HERE),
            str(output),
            str(args.python),
            str(owner_port),
        ],
        timeout=120,
    )
    if owner.returncode:
        raise launcher.LaunchError(owner.stderr)
    owner_state = json.loads(owner.stdout.strip().splitlines()[-1])
    deadline = time.monotonic() + 15
    while launcher.health(owner_state["port"]) and time.monotonic() < deadline:
        time.sleep(0.5)
    assert not launcher.health(owner_state["port"])
    results["controller_exit_stops_own_worker"] = "PASS"
    launcher.atomic_json(output / "engineering_smoke.json", results)
    log.write(json.dumps(results, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
