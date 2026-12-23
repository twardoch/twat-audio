"""Tests for the vexy-audioflexy and vexy-speakup adapters; no child process runs."""
# this_file: tests/test_vexy.py

from __future__ import annotations

import json
import subprocess
import sys
from unittest.mock import Mock

import pytest

import twat_audio
from twat_audio import vexy
from twat_audio.__main__ import cmd_fx, main


class Recorder:
    """Stand-in for subprocess.run that records commands and returns a fixed result."""

    def __init__(self, returncode: int = 0, stdout: str = "", stderr: str = "") -> None:
        self.calls: list[tuple[list[str], dict[str, object]]] = []
        self.result = (returncode, stdout, stderr)

    def __call__(self, command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        self.calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, *self.result)


@pytest.fixture
def runner(monkeypatch: pytest.MonkeyPatch) -> Recorder:
    recorder = Recorder()
    monkeypatch.setattr(vexy.subprocess, "run", recorder)
    monkeypatch.setattr(vexy.shutil, "which", lambda name: f"/bin/{name}")
    return recorder


def test_run_audioflexy_when_vafx_on_path_then_preserves_arguments(runner: Recorder) -> None:
    args = ["tools", "run", "fx", "tool", "--gain=1.0", "a b.wav", "007", "--", "--json"]
    result = twat_audio.run_audioflexy(args)
    assert result.args == ["/bin/vafx", *args], "argument order and text must survive"
    assert runner.calls[0][1]["capture_output"] is False, "child output must stream"


def test_run_audioflexy_when_vafx_missing_then_uses_uvx(runner: Recorder, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(vexy.shutil, "which", lambda name: "/bin/uvx" if name == "uvx" else None)
    result = twat_audio.run_audioflexy(["version"])
    assert result.args == ["/bin/uvx", "--from", "git+https://github.com/vexyart/vexy-audioflexy", "vafx", "version"]


def test_run_audioflexy_when_no_launcher_then_explains(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(vexy.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError, match="uv"):
        twat_audio.run_audioflexy(["version"])


def test_list_tools_when_namespace_given_then_filters_locally(monkeypatch: pytest.MonkeyPatch) -> None:
    rows = [{"namespace": n, "tool": f"{n}.py", "kind": "runnable"} for n in ("asr", "fx")]
    recorder = Recorder(stdout=json.dumps(rows))
    monkeypatch.setattr(vexy.subprocess, "run", recorder)
    monkeypatch.setattr(vexy.shutil, "which", lambda name: f"/bin/{name}")
    assert vexy.list_tools("fx") == rows[1:]
    assert vexy.list_tools() == rows
    assert recorder.calls[0][0] == ["/bin/vafx", "--json", "tools", "list"]
    with pytest.raises(ValueError, match="asr, fx"):
        vexy.list_tools("bogus")


@pytest.mark.parametrize(("returncode", "stdout"), [(2, ""), (0, "not json"), (0, "{}"), (0, "[1]")])
def test_list_tools_when_output_unusable_then_raises(
    monkeypatch: pytest.MonkeyPatch, returncode: int, stdout: str
) -> None:
    monkeypatch.setattr(vexy.subprocess, "run", Recorder(returncode, stdout, "boom"))
    monkeypatch.setattr(vexy.shutil, "which", lambda name: f"/bin/{name}")
    with pytest.raises(RuntimeError):
        vexy.list_tools()


def test_run_speakup_when_on_path_then_calls_run(runner: Recorder) -> None:
    result = vexy.run_speakup(["in.mp4", "--duration=30"])
    assert result.args == ["/bin/vexy-speakup", "run", "in.mp4", "--duration=30"]


def test_run_speakup_when_only_importable_then_uses_module(runner: Recorder, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(vexy.shutil, "which", lambda name: None)
    monkeypatch.setattr(vexy.importlib.util, "find_spec", lambda name: object())
    result = vexy.run_speakup(["in.wav"])
    assert result.args == [sys.executable, "-m", "vexy_speakup", "run", "in.wav"]


def test_run_speakup_when_missing_then_names_extra(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(vexy.shutil, "which", lambda name: None)
    monkeypatch.setattr(vexy.importlib.util, "find_spec", lambda name: None)
    with pytest.raises(RuntimeError, match=r"twat-audio\[speakup\]"):
        vexy.run_speakup(["in.wav"])


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["fx", "tool", "--", "--help"], ["/bin/vafx", "tools", "run", "fx", "tool", "--help"]),
        (["separate", "x.wav", "--", "--n=2"], ["/bin/vafx", "tools", "separate", "x.wav", "--n=2"]),
        (["separate"], ["/bin/vafx", "tools", "separate"]),
        (["detect", "--", "--help"], ["/bin/vafx", "tools", "detect", "--help"]),
        (["restore", "in.wav", "--", "--force"], ["/bin/vexy-speakup", "run", "in.wav", "--force"]),
    ],
)
def test_main_when_passthrough_verb_then_forwards_argv(
    runner: Recorder, monkeypatch: pytest.MonkeyPatch, argv: list[str], expected: list[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["twat-audio", *argv])
    with pytest.raises(SystemExit) as caught:
        main()
    assert caught.value.code == 0
    assert runner.calls[0][0] == expected


@pytest.mark.parametrize(("returncode", "status"), [(7, 7), (-9, 137)])
def test_script_entry_when_child_fails_then_keeps_exit_status(
    monkeypatch: pytest.MonkeyPatch, returncode: int, status: int
) -> None:
    monkeypatch.setattr(vexy.subprocess, "run", Recorder(returncode))
    monkeypatch.setattr(vexy.shutil, "which", lambda name: f"/bin/{name}")
    monkeypatch.setattr(sys, "argv", ["twat-audio-fx", "tool"])
    with pytest.raises(SystemExit) as caught:
        cmd_fx()
    assert caught.value.code == status


@pytest.mark.parametrize("verb", ["fx", "separate", "detect", "restore"])
def test_main_when_verb_help_then_no_child_runs(runner: Recorder, monkeypatch: pytest.MonkeyPatch, verb: str) -> None:
    monkeypatch.setattr(sys, "argv", ["twat-audio", verb, "--help"])
    main()
    assert runner.calls == []


@pytest.mark.parametrize("option", ["--help", "--unknown"])
def test_fx_script_checks_options_before_launch(runner: Recorder, monkeypatch: pytest.MonkeyPatch, option: str) -> None:
    monkeypatch.setattr(sys, "argv", ["twat-audio-fx", "tool", option])
    if option == "--help":
        cmd_fx()
    else:
        with pytest.raises(SystemExit) as caught:
            cmd_fx()
        assert caught.value.code == 2
    assert runner.calls == []


def test_tools_verb_when_namespace_unknown_then_exits_with_message(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["twat-audio", "tools", "bogus"])
    with pytest.raises(SystemExit) as caught:
        main()
    assert caught.value.code == 1
    assert "Unknown namespace" in capsys.readouterr().err


def test_tools_when_listing_succeeds_then_prints_tools(
    runner: Recorder, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    runner.result = (0, '[{"namespace": "fx", "tool": "echo.py"}]', "")
    monkeypatch.setattr(sys, "argv", ["twat-audio", "tools", "fx"])
    main()
    assert "echo.py" in capsys.readouterr().out


@pytest.mark.parametrize("verb", ["fx", "restore", "tools"])
@pytest.mark.parametrize(
    ("error", "status"),
    [(OSError("permission denied"), 1), (KeyboardInterrupt(), 130)],
)
def test_main_when_child_launch_fails_then_exits_cleanly(
    monkeypatch: pytest.MonkeyPatch, verb: str, error: BaseException, status: int, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(vexy.shutil, "which", lambda name: f"/bin/{name}")
    monkeypatch.setattr(vexy.subprocess, "run", Mock(side_effect=error))
    monkeypatch.setattr(sys, "argv", ["twat-audio", verb, "fx"])
    with pytest.raises(SystemExit) as caught:
        main()
    assert caught.value.code == status
    if isinstance(error, OSError):
        assert str(error) in capsys.readouterr().err
