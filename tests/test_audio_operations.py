"""Tests for twat_audio ffmpeg command construction."""
# this_file: tests/test_audio_operations.py

from functools import partial
from pathlib import Path
from subprocess import CompletedProcess
from unittest.mock import patch

import pytest

from twat_audio import (
    AudioProcessConfig,
    CommandResult,
    audio_metadata,
    extract_audio,
    normalize_audio,
    replace_audio,
    resample_audio,
    simple_effect,
    trim_audio,
)


@pytest.mark.parametrize("name", ["12:30", "-clip", "file:example"])
def test_relative_paths_are_literal(name: str) -> None:
    source, output = f"{name}.wav", f"{name}-out.wav"
    for operation in (normalize_audio, trim_audio, extract_audio, partial(simple_effect, effect="volume=1")):
        command = operation(source, output, dry_run=True).command
        assert command[command.index("-i") + 1] == f"file:{source}"
        assert command[-1] == f"file:{output}"

    command = replace_audio(f"{name}.mp4", source, output, dry_run=True).command
    assert command[5:9] == ["-i", f"file:{name}.mp4", "-i", f"file:{source}"]
    assert command[-1] == f"file:{output}"


@pytest.mark.parametrize("name", ["12:30.wav", "-clip.wav", "file:example.wav"])
def test_probe_uses_literal_path(name: str, tmp_path: Path) -> None:
    for path, expected in [(name, f"file:{name}"), (tmp_path / name, str(tmp_path / name))]:
        result = audio_metadata(path, dry_run=True)
        assert isinstance(result, CommandResult)
        assert result.command[-1] == expected


def test_file_prefix_cannot_redirect_input(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    output = Path("example.wav")
    output.write_bytes(b"keep")

    def encode(command: list[str], **kwargs: object) -> CompletedProcess[str]:
        source = command[command.index("-i") + 1].removeprefix("file:")
        assert source == "file:example.wav"
        assert not Path(source).exists()
        return CompletedProcess(command, 1, "", "No such file or directory")

    with (
        patch("twat_audio.ffmpeg.subprocess.run", side_effect=encode),
        pytest.raises(RuntimeError, match="No such file"),
    ):
        normalize_audio("file:example.wav", output, overwrite=True)
    assert output.read_bytes() == b"keep"


def test_normalize_trim_extract_replace_commands() -> None:
    normalized = normalize_audio("in.wav", "out.wav", target_i=-18, dry_run=True)
    assert any("loudnorm=I=-18" in part for part in normalized.command)
    trimmed = trim_audio("in.wav", "clip.wav", start=1.25, duration=2.5, dry_run=True)
    assert "-ss" in trimmed.command and "1.25" in trimmed.command
    extracted = extract_audio("movie.mp4", "voice.wav", dry_run=True)
    assert "-vn" in extracted.command
    replaced = replace_audio("movie.mp4", "voice.wav", "muxed.mp4", dry_run=True)
    assert replaced.command.count("-i") == 2


def test_simple_effect_rejects_empty_filter() -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        simple_effect("in.wav", "out.wav", "  ", dry_run=True)


def test_simple_effect_builds_filter_command() -> None:
    result = simple_effect("in.wav", "out.wav", "volume=0.5", dry_run=True)
    assert "volume=0.5" in result.command


@pytest.mark.parametrize("operation", ["normalize", "trim", "extract", "replace", "effect"])
def test_operation_when_output_exists_then_refuses_without_overwrite(tmp_path: Path, operation: str) -> None:
    out = tmp_path / "out.wav"
    calls = {
        "normalize": partial(normalize_audio, "in.wav", out),
        "trim": partial(trim_audio, "in.wav", out),
        "extract": partial(extract_audio, "in.wav", out),
        "replace": partial(replace_audio, "in.mp4", "in.wav", out),
        "effect": partial(simple_effect, "in.wav", out, "volume=1"),
    }
    preview = calls[operation](dry_run=True).command
    assert "-n" in preview and preview[-1] == str(out)
    assert not out.exists()
    out.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        calls[operation]()
    with pytest.raises(FileExistsError):
        calls[operation](dry_run=True)
    assert "-y" in calls[operation](overwrite=True, dry_run=True).command
    assert out.read_bytes() == b"keep"


def test_resample_when_output_exists_then_refuses_without_overwrite(tmp_path: Path) -> None:
    source, out = tmp_path / "in.wav", tmp_path / "out.wav"
    source.write_bytes(b"x")
    out.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        resample_audio(AudioProcessConfig(source, out))
    assert out.read_bytes() == b"keep"


@pytest.mark.parametrize("link", ["symlink", "hardlink"])
@pytest.mark.parametrize("operation", ["normalize", "trim", "extract", "video", "audio", "effect", "resample"])
def test_output_alias_refused_before_writing(tmp_path: Path, operation: str, link: str) -> None:
    source, other, out = tmp_path / "in.wav", tmp_path / "other.wav", tmp_path / "out.wav"
    source.write_bytes(b"keep")
    other.touch()
    if link == "symlink":
        out.symlink_to(source)
    else:
        out.hardlink_to(source)
    calls = {
        "normalize": partial(normalize_audio, source, out),
        "trim": partial(trim_audio, source, out),
        "extract": partial(extract_audio, source, out),
        "video": partial(replace_audio, source, other, out),
        "audio": partial(replace_audio, other, source, out),
        "effect": partial(simple_effect, source, out, "volume=1"),
        "resample": partial(resample_audio, AudioProcessConfig(source, out)),
    }
    with patch("twat_audio.operations.run_ffmpeg") as run, patch("pedalboard.io.AudioFile") as audio:
        with pytest.raises(ValueError, match="also an input"):
            calls[operation](overwrite=True)
        if operation != "resample":
            with pytest.raises(ValueError, match="also an input"):
                calls[operation](overwrite=True, dry_run=True)
        run.assert_not_called()
        audio.assert_not_called()
    assert source.read_bytes() == b"keep"


@pytest.mark.parametrize("fail", [True, False])
@pytest.mark.parametrize("overwrite", [True, False])
def test_ffmpeg_publishes_only_on_success(tmp_path: Path, fail: bool, overwrite: bool) -> None:
    source, out = tmp_path / "in.wav", tmp_path / "out.wav"
    source.touch()
    if overwrite:
        out.write_bytes(b"keep")

    def encode(command: list[str], **kwargs: object) -> CompletedProcess[str]:
        target = Path(command[-1])
        assert target != out and target.exists() and "-y" in command
        target.write_bytes(b"new")
        assert target.parent == out.parent and target.suffix == out.suffix
        return CompletedProcess(command, int(fail), "", "encoding failed")

    with patch("twat_audio.ffmpeg.subprocess.run", side_effect=encode):
        if fail:
            with pytest.raises(RuntimeError, match="encoding failed"):
                normalize_audio(source, out, overwrite=overwrite)
        else:
            normalize_audio(source, out, overwrite=overwrite)
    if fail and not overwrite:
        assert set(tmp_path.iterdir()) == {source}
        return
    assert out.read_bytes() == (b"keep" if fail else b"new")
    assert set(tmp_path.iterdir()) == {source, out}


def test_extract_codec_defaults_and_override() -> None:
    assert "-acodec" not in extract_audio("in.wav", "out.flac", dry_run=True).command
    for codec, expected in [(None, "pcm_s16le"), ("pcm_s24le", "pcm_s24le")]:
        command = extract_audio("in.flac", "out.WAV", codec=codec, dry_run=True).command
        assert command[command.index("-acodec") + 1] == expected
