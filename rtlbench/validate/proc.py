"""Run an EDA command with a hard timeout that also kills its children.

Icarus runs ivlpp and ivl as subprocesses, so killing only the direct child on timeout can leave orphans
behind. Each command gets its own session (process group); on timeout the whole group is killed.
"""

import os
import signal
import subprocess
from pathlib import Path


def run(cmd: list[str], cwd: Path, timeout: float) -> tuple[int | None, str]:
    """(exit code, stdout + stderr); exit code None means the timeout hit and the process group was killed."""
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                         errors="replace", start_new_session=True)
    try:
        out, _ = p.communicate(timeout=timeout)
        return p.returncode, out
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        out, _ = p.communicate()
        return None, out or ""
