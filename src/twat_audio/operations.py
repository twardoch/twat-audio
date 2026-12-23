"""Deterministic audio-file operations for twat-audio (ffmpeg and Pedalboard)."""
# this_file: src/twat_audio/operations.py

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from twat.common.files import atomic_output, check_output

from twat_audio.ffmpeg import CommandResult, file_arg, probe_audio, run_ffmpeg

if TYPE_CHECKING:
    import numpy as np


def _ffmpeg_to_file(
    args: Sequence[str], inputs: Sequence[str | Path], output_path: str | Path, *, overwrite: bool, dry_run: bool
) -> CommandResult:
    """Preview the requested path or run ffmpeg with overwrite protection."""
    if dry_run:
        check_output(output_path, inputs, overwrite=overwrite)
        return run_ffmpeg(["-y" if overwrite else "-n", *args, file_arg(output_path)], dry_run=True)
    with atomic_output(output_path, inputs=inputs, overwrite=overwrite) as target:
        # FFmpeg must overwrite the empty staging file even for a new destination.
        return run_ffmpeg(["-y", *args, file_arg(target)])


def normalize_audio(
    input_path: str | Path,
    output_path: str | Path,
    *,
    target_i: float = -16.0,
    overwrite: bool = False,
    dry_run: bool = False,
) -> CommandResult:
    """Normalize loudness with ffmpeg's loudnorm filter."""
    args = ["-i", file_arg(input_path), "-af", f"loudnorm=I={target_i:g}:TP=-1.5:LRA=11"]
    return _ffmpeg_to_file(args, [input_path], output_path, overwrite=overwrite, dry_run=dry_run)


def trim_audio(
    input_path: str | Path,
    output_path: str | Path,
    *,
    start: float = 0.0,
    duration: float | None = None,
    overwrite: bool = False,
    dry_run: bool = False,
) -> CommandResult:
    """Trim an audio segment."""
    args = ["-ss", f"{start:g}", "-i", file_arg(input_path)]
    if duration is not None:
        args += ["-t", f"{duration:g}"]
    if Path(input_path).suffix.lower() == Path(output_path).suffix.lower():
        args += ["-c", "copy"]
    return _ffmpeg_to_file(args, [input_path], output_path, overwrite=overwrite, dry_run=dry_run)


def extract_audio(
    input_path: str | Path,
    output_path: str | Path,
    *,
    codec: str | None = None,
    overwrite: bool = False,
    dry_run: bool = False,
) -> CommandResult:
    """Extract audio from a media file."""
    args = ["-i", file_arg(input_path), "-vn"]
    if codec is None and Path(output_path).suffix.lower() == ".wav":
        codec = "pcm_s16le"
    if codec is not None:
        args += ["-acodec", codec]
    return _ffmpeg_to_file(args, [input_path], output_path, overwrite=overwrite, dry_run=dry_run)


def replace_audio(
    video_path: str | Path,
    audio_path: str | Path,
    output_path: str | Path,
    *,
    overwrite: bool = False,
    dry_run: bool = False,
) -> CommandResult:
    """Replace a media file's audio stream with a separate audio file."""
    args = ["-i", file_arg(video_path), "-i", file_arg(audio_path), "-map", "0:v:0", "-map", "1:a:0"]
    args += ["-c:v", "copy", "-shortest"]
    return _ffmpeg_to_file(args, [video_path, audio_path], output_path, overwrite=overwrite, dry_run=dry_run)


def simple_effect(
    input_path: str | Path,
    output_path: str | Path,
    effect: str,
    *,
    overwrite: bool = False,
    dry_run: bool = False,
) -> CommandResult:
    """Apply a caller-provided ffmpeg audio filter string."""
    if not effect.strip():
        msg = "effect filter must not be empty"
        raise ValueError(msg)
    args = ["-i", file_arg(input_path), "-af", effect]
    return _ffmpeg_to_file(args, [input_path], output_path, overwrite=overwrite, dry_run=dry_run)


def audio_metadata(path: str | Path, *, dry_run: bool = False) -> dict[str, object] | CommandResult:
    """Return audio/media metadata via ffprobe."""
    return probe_audio(path, dry_run=dry_run)


@dataclass
class AudioProcessConfig:
    """Input, output and target sample rate for `resample_audio`."""

    input_file: str | Path
    output_file: str | Path
    target_samplerate: float = 22050.0


def resample_audio(config: AudioProcessConfig, *, overwrite: bool = False) -> dict[str, Any]:
    """Resample an audio file with Pedalboard and linear interpolation."""
    input_path = Path(config.input_file)
    if not input_path.exists():
        msg = f"Input audio file not found: {input_path}"
        raise FileNotFoundError(msg)
    output_path = check_output(config.output_file, [input_path], overwrite=overwrite)

    from pedalboard.io import AudioFile  # noqa: PLC0415

    with AudioFile(str(input_path)) as source:
        original_samplerate = source.samplerate
        num_channels = source.num_channels
        duration_seconds = source.duration
        audio = source.read(source.frames)

    if original_samplerate != config.target_samplerate:
        audio = _resample_array(audio, original_samplerate, config.target_samplerate)

    with (
        atomic_output(output_path, inputs=[input_path], overwrite=overwrite) as path,
        AudioFile(str(path), "w", config.target_samplerate, audio.shape[0]) as target,
    ):
        target.write(audio)

    return {
        "input_file": str(input_path),
        "output_file": str(output_path),
        "original_samplerate": original_samplerate,
        "target_samplerate": config.target_samplerate,
        "num_channels": num_channels,
        "duration_seconds": duration_seconds,
        "status": "success",
    }


def _resample_array(audio: np.ndarray, original_samplerate: float, target_samplerate: float) -> np.ndarray:
    """Return (channels, frames) audio with a frame count matching the target rate."""
    import numpy as np  # noqa: PLC0415

    if original_samplerate <= 0 or target_samplerate <= 0:
        msg = "Sample rates must be positive"
        raise ValueError(msg)

    audio = np.atleast_2d(audio)
    source_frames = audio.shape[1]
    target_frames = max(1, round(source_frames * target_samplerate / original_samplerate))
    source_positions = np.linspace(0.0, 1.0, source_frames, endpoint=False)
    target_positions = np.linspace(0.0, 1.0, target_frames, endpoint=False)
    channels = [np.interp(target_positions, source_positions, channel) for channel in audio]
    return np.vstack(channels).astype(np.float32)
