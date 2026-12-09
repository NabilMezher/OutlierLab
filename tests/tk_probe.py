"""Find out once per test session whether this machine can show a Tk window.

Most GUI tests keep the window hidden (withdraw()) and pass everywhere. A few
layout tests must really show the window to measure where widgets land. On a
CI machine with no window server (for example a macOS runner without a
logged-in desktop), showing a window can block forever inside Tk's C code,
where no Python timeout can stop it. So we try it once in a separate process
that we can kill, and only run the layout checks if it worked.
"""
from __future__ import annotations

import functools
import os
import subprocess
import sys

_PROBE = """
import tkinter as tk
root = tk.Tk()
root.geometry("200x100")
root.deiconify()
root.update()
print("viewable" if root.winfo_viewable() else "hidden")
root.destroy()
"""

ENV_FLAG = "OUTLIERLAB_SHOW_WINDOWS"


@functools.lru_cache(maxsize=None)
def can_show_windows(timeout: float = 20.0) -> bool:
    """True if a Tk window can be shown and drawn here within ``timeout`` s."""
    if sys.platform not in ("win32", "darwin") and not os.environ.get("DISPLAY"):
        return False
    try:
        completed = subprocess.run(
            [sys.executable, "-c", _PROBE], capture_output=True, text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return False
    return completed.returncode == 0 and "viewable" in completed.stdout


def subprocess_env() -> dict[str, str]:
    """Environment for GUI check subprocesses, telling them the probe result."""
    return {**os.environ, ENV_FLAG: "1" if can_show_windows() else "0"}


SKIP_REASON = ("This machine cannot show a window (no window server), so the "
               "on-screen layout check cannot run here; it runs on Windows.")
