# this_file: tests/test_cli.py
"""CLI smoke tests for twat-audio Fire entry points."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from twat_audio.__main__ import main


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "twat_audio", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_help_exits_zero() -> None:
    """twat_audio --help exits 0."""
    result = _run("--help")
    assert result.returncode == 0, result.stderr


def test_help_lists_commands() -> None:
    """--help output mentions known subcommands."""
    result = _run("--help")
    assert result.returncode == 0
    out = result.stdout + result.stderr
    assert "version" in out
    assert "info" in out
    assert "transcode" in out
    assert "normalize" in out


def test_version_exits_zero() -> None:
    """twat_audio version exits 0."""
    result = _run("version")
    assert result.returncode == 0, result.stderr


def test_version_prints_semver() -> None:
    """version subcommand prints a semver-ish string."""
    result = _run("version")
    assert result.returncode == 0
    out = (result.stdout + result.stderr).strip()
    assert out, "version output must not be empty"
    # semver has at least one dot
    assert "." in out, f"Expected semver, got: {out!r}"


def test_info_help_exits_zero() -> None:
    """twat_audio info --help exits 0."""
    result = _run("info", "--help")
    assert result.returncode == 0, result.stderr


def test_transcode_help_exits_zero() -> None:
    """twat_audio transcode --help exits 0."""
    result = _run("transcode", "--help")
    assert result.returncode == 0, result.stderr


def test_normalize_help_exits_zero() -> None:
    """twat_audio normalize --help exits 0."""
    result = _run("normalize", "--help")
    assert result.returncode == 0, result.stderr


def test_silence_trim_help_exits_zero() -> None:
    """twat_audio silence-trim --help exits 0."""
    result = _run("silence-trim", "--help")
    assert result.returncode == 0, result.stderr


def test_resample_help_exits_zero() -> None:
    """twat_audio resample --help exits 0."""
    result = _run("resample", "--help")
    assert result.returncode == 0, result.stderr


def test_effect_help_exits_zero() -> None:
    """twat_audio effect --help exits 0."""
    result = _run("effect", "--help")
    assert result.returncode == 0, result.stderr


def test_replace_help_exits_zero() -> None:
    """twat_audio replace --help exits 0."""
    result = _run("replace", "--help")
    assert result.returncode == 0, result.stderr


def test_normalize_when_output_exists_then_exits_cleanly(tmp_path: Path) -> None:
    output = tmp_path / "existing.wav"
    output.write_bytes(b"keep")
    result = _run("normalize", "input.wav", str(output))
    assert result.returncode != 0
    assert "Output file exists" in result.stderr
    assert "Traceback" not in result.stderr
    assert output.read_bytes() == b"keep"


@pytest.mark.parametrize("flag", ["--overwrite", "--overwrite=TrUe"])
def test_resample_when_overwrite_flag_given_then_forwards_it(monkeypatch: pytest.MonkeyPatch, flag: str) -> None:
    monkeypatch.setattr(sys, "argv", ["twat-audio", "resample", "in.wav", "out.wav", flag])
    with patch("twat_audio.operations.resample_audio", return_value=None) as resample:
        main()
    assert resample.call_args.kwargs["overwrite"] is True


def test_import_when_fresh_then_keeps_audio_dependencies_unloaded() -> None:
    code = "import sys, twat_audio; print(sorted({'pedalboard', 'numpy'}.intersection(sys.modules)))"
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert result.stdout.strip() == "[]"


@pytest.mark.parametrize(
    ("verb", "operation", "args"),
    [
        ("normalize", "normalize_audio", []),
        ("silence-trim", "trim_audio", []),
        ("transcode", "extract_audio", []),
        ("effect", "simple_effect", ["volume=2"]),
        ("replace", "replace_audio", ["out.mp4"]),
        ("resample", "resample_audio", []),
    ],
)
def test_file_flags_parse_false(monkeypatch: pytest.MonkeyPatch, verb: str, operation: str, args: list[str]) -> None:
    argv = ["twat-audio", verb, "in.wav", "other.wav", *args, "--overwrite=false"]
    if verb != "resample":
        argv.append("--dry_run=false")
    monkeypatch.setattr(sys, "argv", argv)
    with patch(f"twat_audio.operations.{operation}", return_value=None) as run:
        main()
    assert run.call_args.kwargs["overwrite"] is False
    if verb != "resample":
        assert run.call_args.kwargs["dry_run"] is False


@pytest.mark.parametrize("flag", ["--overwrite=1", "--dry-run=maybe"])
def test_invalid_boolean_stops_before_operation(monkeypatch: pytest.MonkeyPatch, flag: str) -> None:
    monkeypatch.setattr(sys, "argv", ["twat-audio", "normalize", "in.wav", "out.wav", flag])
    with patch("twat_audio.operations.normalize_audio", return_value=None) as run:
        with pytest.raises(SystemExit, match="true or false"):
            main()
        run.assert_not_called()


def test_restore_forwards_boolean_strings_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    args = ["input.wav", "--overwrite=false", "--dry_run=maybe"]
    monkeypatch.setattr(sys, "argv", ["twat-audio", "restore", *args])
    with patch("twat_audio.vexy.run_speakup", return_value=subprocess.CompletedProcess([], 0)) as run:
        with pytest.raises(SystemExit):
            main()
        run.assert_called_once_with(args)
