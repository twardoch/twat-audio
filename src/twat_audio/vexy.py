"""Adapters that run the vexy-audioflexy (`vafx`) and vexy-speakup command lines.

Used by the `fx`, `separate`, `detect`, `tools` and `restore` verbs, and by
other twat packages through `run_audioflexy`.
"""
# this_file: src/twat_audio/vexy.py

from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
from collections.abc import Sequence

AUDIOFLEXY_SOURCE = "git+https://github.com/vexyart/vexy-audioflexy"
NAMESPACES = ("asr", "fx", "tts")


def run_audioflexy(args: Sequence[str], *, capture: bool = False) -> subprocess.CompletedProcess[str]:
    """Run `vafx` with `args` unchanged and in order.

    `vafx` comes from `PATH`, else from `uvx`; `.args` of the result shows which.
    A non-zero exit is returned in `.returncode`, not raised. Output streams to
    the terminal unless `capture` is true.
    """
    if vafx := shutil.which("vafx"):
        launcher = [vafx]
    elif uvx := shutil.which("uvx"):
        launcher = [uvx, "--from", AUDIOFLEXY_SOURCE, "vafx"]
    else:
        msg = "Neither vafx nor uvx is on PATH; install uv: https://docs.astral.sh/uv/"
        raise RuntimeError(msg)
    return subprocess.run([*launcher, *args], check=False, capture_output=capture, text=True)


def list_tools(namespace: str | None = None) -> list[dict[str, str]]:
    """Return the vexy-audioflexy tools, optionally only those of one namespace."""
    if namespace is not None and namespace not in NAMESPACES:
        msg = f"Unknown namespace {namespace!r}; choose {', '.join(NAMESPACES)}"
        raise ValueError(msg)
    # Filtered here: `vafx tools list NAMESPACE` rejects its argument on Python 3.14.
    result = run_audioflexy(["--json", "tools", "list"], capture=True)
    if result.returncode != 0:
        msg = f"vafx tools list failed ({result.returncode}): {result.stderr.strip()}"
        raise RuntimeError(msg)
    try:
        rows = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        msg = "vafx tools list did not return JSON"
        raise RuntimeError(msg) from exc
    if not isinstance(rows, list) or not all(isinstance(row, dict) and "namespace" in row for row in rows):
        msg = "vafx tools list did not return a list of tools"
        raise RuntimeError(msg)
    return [row for row in rows if namespace in (None, row["namespace"])]


def run_speakup(args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    """Run `vexy-speakup run` with `args` unchanged (the `restore` verb)."""
    if executable := shutil.which("vexy-speakup"):
        launcher = [executable]
    elif importlib.util.find_spec("vexy_speakup"):
        # Installed by the extra into an environment whose scripts are not on PATH.
        launcher = [sys.executable, "-m", "vexy_speakup"]
    else:
        msg = "vexy-speakup is not installed; on macOS run: pip install 'twat-audio[speakup]'"
        raise RuntimeError(msg)
    return subprocess.run([*launcher, "run", *args], check=False, text=True)
