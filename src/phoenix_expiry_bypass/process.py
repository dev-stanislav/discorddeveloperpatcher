"""Cross-platform stop/start helpers for the Discord Phoenix client."""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from .targets import platform_name


def _running_pids(target: Path) -> list[int]:
    """Find PIDs whose command line or executable name matches *target*."""
    current = os.getpid()
    name = target.name.lower()
    resolved = str(target.resolve()).lower()
    pids: set[int] = set()

    if platform_name() == "win":
        # taskkill matches by image name; only target names we recognize.
        result = subprocess.run(
            ["tasklist", "/FO", "CSV", "/NH"],
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
        )
        for line in result.stdout.splitlines():
            parts = [p.strip(' "') for p in line.split('","')]
            if len(parts) >= 2 and parts[0].lower() == name:
                try:
                    pid = int(parts[1])
                except ValueError:
                    continue
                if pid != current:
                    pids.add(pid)
        return sorted(pids)

    try:
        result = subprocess.run(
            ["ps", "-eo", "pid=,comm=,args="],
            capture_output=True,
            text=True,
            errors="replace",
            check=False,
        )
    except OSError:
        return []
    for line in result.stdout.splitlines():
        parts = line.strip().split(None, 2)
        if len(parts) < 2:
            continue
        try:
            pid = int(parts[0])
        except ValueError:
            continue
        if pid in (current, os.getppid()):
            continue
        comm, args = parts[1].lower(), (parts[2].lower() if len(parts) > 2 else "")
        if resolved in args or os.path.basename(comm) == name or name in args.split():
            pids.add(pid)
    return sorted(pids)


def stop_client(target: Path, timeout: float = 5.0) -> int:
    """Terminate running instances of *target*. Returns the number killed."""
    pids = _running_pids(target)
    if not pids:
        return 0

    if platform_name() == "win":
        subprocess.run(
            ["taskkill", "/F", "/IM", target.name],
            capture_output=True,
            check=False,
        )
        return len(pids)

    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline and _running_pids(target):
        time.sleep(0.2)
    for pid in _running_pids(target):
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
    return len(pids)


def start_client(target: Path) -> bool:
    """Launch *target* detached from this process. Returns False if unsupported."""
    if platform_name() == "darwin" and ".app/Contents/MacOS/" in str(target):
        app = str(target).split(".app/Contents/MacOS/")[0] + ".app"
        subprocess.Popen(
            ["open", "-a", app],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        return True

    kwargs: dict = {
        "cwd": str(target.parent),
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen([str(target)], **kwargs)
    return True
