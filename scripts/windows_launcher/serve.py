"""Run the existing Streamlit app in one owned process with redacted local logs."""

from __future__ import annotations

import ctypes
import os
import sys
import threading
import time
from pathlib import Path

from launcher import redact


class SafeLog:
    encoding = "utf-8"

    def __init__(self, path: Path):
        self.handle = path.open("a", encoding="utf-8", buffering=1)

    def write(self, text: str) -> int:
        self.handle.write(redact(text))
        return len(text)

    def flush(self) -> None:
        self.handle.flush()

    def isatty(self) -> bool:
        return False


def watch_owner(stop_file: Path, owner: int) -> None:
    """Stop this worker on its private signal or on the owning window's exit."""
    parent_handle = None
    if owner and os.name == "nt":
        kernel = ctypes.windll.kernel32
        kernel.OpenProcess.restype = ctypes.c_void_p
        kernel.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        parent_handle = kernel.OpenProcess(0x00100000, False, owner)
        if not parent_handle:
            os._exit(1)
    while True:
        if stop_file.exists() or (
            parent_handle and ctypes.windll.kernel32.WaitForSingleObject(parent_handle, 0) == 0
        ):
            os._exit(0)
        time.sleep(0.5)


if __name__ == "__main__":
    app, port, log_path, owner = sys.argv[1:]
    output = SafeLog(Path(log_path))
    sys.stdout = sys.stderr = output
    threading.Thread(
        target=watch_owner, args=(Path(log_path).with_suffix(".stop"), int(owner)), daemon=True
    ).start()
    sys.argv = [
        "streamlit",
        "run",
        app,
        "--server.address=127.0.0.1",
        f"--server.port={int(port)}",
        "--server.headless=true",
        "--server.runOnSave=false",
        "--server.fileWatcherType=none",
        "--browser.gatherUsageStats=false",
    ]
    from streamlit.web.cli import main

    raise SystemExit(main())
