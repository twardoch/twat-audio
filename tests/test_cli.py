# this_file: tests/test_cli.py
"""CLI smoke tests for twat-audio entry points."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from twat_audio import main
from twat_audio.__main__ import cmd_normalize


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


@pytest.mark.parametrize("verb", ["info", "transcode", "normalize", "silence-trim", "resample", "effect", "replace"])
def test_verb_help_exits_zero(verb: str) -> None:
    result = _run(verb, "--help")
    assert result.returncode == 0, result.stderr


def test_module_dry_run_keeps_numeric_path() -> None:
    result = _run("normalize", "2024_01", "out.wav", "--overwrite=false", "--dry-run")
    assert result.returncode == 0, result.stderr
    assert (
        result.stdout
        == "ffmpeg -hide_banner -v error -n -i file:2024_01 -af loudnorm=I=-16:TP=-1.5:LRA=11 file:out.wav\n"
    )


def test_standalone_normalize_keeps_typed_arguments(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["twat-audio-normalize", "2024_01", "out.wav", "--overwrite=false"])
    with patch("twat_audio.operations.normalize_audio", return_value=None) as run:
        cmd_normalize()
    assert run.call_args.args == ("2024_01", "out.wav")
    assert run.call_args.kwargs["overwrite"] is False


def test_normalize_when_output_exists_then_exits_cleanly(tmp_path: Path) -> None:
    output = tmp_path / "existing.wav"
    output.write_bytes(b"keep")
    result = _run("normalize", "input.wav", str(output))
    assert result.returncode != 0
    assert "Output exists" in result.stderr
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


@pytest.mark.parametrize("flag", ["--overwrite=1", "--dry-run=maybe", "--unknown", "-o"])
def test_invalid_option_stops_before_operation(monkeypatch: pytest.MonkeyPatch, flag: str) -> None:
    monkeypatch.setattr(sys, "argv", ["twat-audio", "normalize", "in.wav", "out.wav", flag])
    with patch("twat_audio.operations.normalize_audio", return_value=None) as run:
        with pytest.raises(SystemExit) as caught:
            main()
        assert caught.value.code == 2
        run.assert_not_called()


def test_help_with_complete_command_skips_operation(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["twat-audio", "normalize", "in.wav", "out.wav", "--help"])
    with patch("twat_audio.operations.normalize_audio", return_value=None) as run:
        main()
        run.assert_not_called()


def test_restore_forwards_boolean_strings_unchanged(monkeypatch: pytest.MonkeyPatch) -> None:
    args = ["input.wav", "--overwrite=false", "--dry_run=maybe"]
    monkeypatch.setattr(sys, "argv", ["twat-audio", "restore", "--", *args])
    with patch("twat_audio.vexy.run_speakup", return_value=subprocess.CompletedProcess([], 0)) as run:
        with pytest.raises(SystemExit):
            main()
        run.assert_called_once_with(args)


@pytest.fixture
def audio_file(tmp_path: Path) -> Path:
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg is required to generate local media and test CLI output")
    audio = tmp_path / "input.wav"
    subprocess.run(["ffmpeg", "-f", "lavfi", "-i", "sine=duration=0.25", audio], check=True, capture_output=True)
    return audio


@pytest.mark.parametrize("standalone", [False, True])
@pytest.mark.parametrize("verb", ["normalize", "silence-trim", "transcode", "effect", "replace", "resample"])
def test_file_command_prints_only_destination(audio_file: Path, verb: str, standalone: bool) -> None:
    command = [f"twat-audio-{verb}"] if standalone else ["twat-audio", verb]
    output = audio_file.with_name("written file.wav")
    if verb == "replace":
        video = audio_file.with_suffix(".avi")
        subprocess.run(["ffmpeg", "-f", "lavfi", "-i", "color=s=32x32:d=0.25", video], check=True, capture_output=True)
        command.append(str(video))
        output = output.with_suffix(".mov")
    command.extend([str(audio_file), str(output)])
    if verb == "effect":
        command.append("volume=0.5")
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    assert output.stat().st_size > 0
    assert result.stdout == f"{output}\n"


def test_failed_effect_reports_ffmpeg_error(audio_file: Path) -> None:
    output = audio_file.with_name("failed.wav")
    result = _run("effect", str(audio_file), str(output), "nonexistent_audio_filter")
    assert result.returncode != 0
    assert result.stdout == ""
    assert "nonexistent_audio_filter" in result.stderr
    assert "Traceback" not in result.stderr
    assert not output.exists()


@pytest.mark.parametrize("verb", ["transcode", "silence-trim"])
@pytest.mark.parametrize("extension", ["flac", "mp3", "m4a", "ogg", "opus"])
def test_output_format_follows_extension(audio_file: Path, verb: str, extension: str) -> None:
    output = audio_file.with_suffix(f".{extension}")
    result = _run(verb, str(audio_file), str(output))
    assert result.returncode == 0, result.stderr
    subprocess.run(["ffmpeg", "-v", "error", "-i", output, "-f", "null", "-"], check=True)


def test_incompatible_codec_reports_only_failure(audio_file: Path) -> None:
    output = audio_file.with_suffix(".flac")
    result = _run("transcode", str(audio_file), str(output), "--codec=pcm_s16le")
    assert result.returncode != 0
    assert "flac" in result.stderr.lower()
    assert "Input #0" not in result.stderr and "Stream mapping" not in result.stderr
    assert "Terminating thread" not in result.stderr
    assert not output.exists()
