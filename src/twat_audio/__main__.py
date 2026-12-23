# this_file: src/twat_audio/__main__.py
"""CLI entry point for twat-audio."""

from __future__ import annotations

import shlex
import sys
from typing import NoReturn

from twat.common.cli import run_cli

from twat_audio import vexy


def _version() -> str:
    """Print the installed twat-audio version."""
    from twat_audio.__version__ import __version__  # noqa: PLC0415

    return __version__


def _info(path: str) -> object:
    """Return audio/media metadata via ffprobe."""
    from twat_audio.operations import audio_metadata  # noqa: PLC0415

    return audio_metadata(path)


def _transcode(
    input_path: str,
    output_path: str,
    codec: str | None = None,
    *,
    overwrite: bool = False,
    dry_run: bool = False,
) -> str:
    """Extract/transcode audio from a media file."""
    from twat_audio.operations import extract_audio  # noqa: PLC0415

    result = extract_audio(input_path, output_path, codec=codec, overwrite=overwrite, dry_run=dry_run)
    return shlex.join(result.command) if dry_run else output_path


def _normalize(
    input_path: str,
    output_path: str,
    target_i: float = -16.0,
    *,
    overwrite: bool = False,
    dry_run: bool = False,
) -> str:
    """Normalize loudness with ffmpeg's loudnorm filter."""
    from twat_audio.operations import normalize_audio  # noqa: PLC0415

    result = normalize_audio(input_path, output_path, target_i=target_i, overwrite=overwrite, dry_run=dry_run)
    return shlex.join(result.command) if dry_run else output_path


def _silence_trim(
    input_path: str,
    output_path: str,
    start: float = 0.0,
    duration: float | None = None,
    *,
    overwrite: bool = False,
    dry_run: bool = False,
) -> str:
    """Trim an audio segment."""
    from twat_audio.operations import trim_audio  # noqa: PLC0415

    result = trim_audio(input_path, output_path, start=start, duration=duration, overwrite=overwrite, dry_run=dry_run)
    return shlex.join(result.command) if dry_run else output_path


def _resample(
    input_path: str,
    output_path: str,
    samplerate: float = 22050.0,
    *,
    overwrite: bool = False,
) -> str:
    """Resample an audio file with Pedalboard."""
    from twat_audio.operations import AudioProcessConfig, resample_audio  # noqa: PLC0415

    resample_audio(AudioProcessConfig(input_path, output_path, samplerate), overwrite=overwrite)
    return output_path


def _effect(
    input_path: str,
    output_path: str,
    audio_filter: str,
    *,
    overwrite: bool = False,
    dry_run: bool = False,
) -> str:
    """Apply a caller-provided ffmpeg audio filter string."""
    from twat_audio.operations import simple_effect  # noqa: PLC0415

    result = simple_effect(input_path, output_path, audio_filter, overwrite=overwrite, dry_run=dry_run)
    return shlex.join(result.command) if dry_run else output_path


def _replace(
    video: str,
    audio: str,
    output_path: str,
    *,
    overwrite: bool = False,
    dry_run: bool = False,
) -> str:
    """Replace a media file's audio stream with a separate audio file."""
    from twat_audio.operations import replace_audio  # noqa: PLC0415

    result = replace_audio(video, audio, output_path, overwrite=overwrite, dry_run=dry_run)
    return shlex.join(result.command) if dry_run else output_path


def _exit_with(code: int) -> NoReturn:
    """Preserve the child's status, mapping signals to 128 + signal number."""
    sys.exit(128 - code if code < 0 else code)


def _fx(tool: str, *args: str) -> NoReturn:
    """Run a vexy-audioflexy fx tool. Put tool options after --."""
    _exit_with(vexy.run_audioflexy(["tools", "run", "fx", tool, *args]).returncode)


def _separate(*args: str) -> NoReturn:
    """Run vexy-audioflexy source separation. Put tool options after --."""
    _exit_with(vexy.run_audioflexy(["tools", "separate", *args]).returncode)


def _detect(*args: str) -> NoReturn:
    """Run vexy-audioflexy audio detection. Put tool options after --."""
    _exit_with(vexy.run_audioflexy(["tools", "detect", *args]).returncode)


def _restore(input_path: str, *args: str) -> NoReturn:
    """Restore speech with vexy-speakup (macOS). Put tool options after --."""
    _exit_with(vexy.run_speakup([input_path, *args]).returncode)


COMMANDS: dict[str, object] = {
    "version": _version,
    "info": _info,
    "transcode": _transcode,
    "normalize": _normalize,
    "silence-trim": _silence_trim,
    "resample": _resample,
    "effect": _effect,
    "replace": _replace,
    "fx": _fx,
    "separate": _separate,
    "detect": _detect,
    "restore": _restore,
    "tools": vexy.list_tools,
}


def main() -> None:
    """CLI dispatcher for twat-audio."""
    run_cli(COMMANDS, name="twat-audio")


def cmd_version() -> None:
    """Print the installed twat-audio version."""
    run_cli(_version, name="twat-audio-version")


def cmd_info() -> None:
    """Return audio/media metadata via ffprobe."""
    run_cli(_info, name="twat-audio-info")


def cmd_transcode() -> None:
    """Extract/transcode audio from a media file."""
    run_cli(_transcode, name="twat-audio-transcode")


def cmd_normalize() -> None:
    """Normalize loudness with ffmpeg's loudnorm filter."""
    run_cli(_normalize, name="twat-audio-normalize")


def cmd_silence_trim() -> None:
    """Trim an audio segment."""
    run_cli(_silence_trim, name="twat-audio-silence-trim")


def cmd_resample() -> None:
    """Resample an audio file with Pedalboard."""
    run_cli(_resample, name="twat-audio-resample")


def cmd_effect() -> None:
    """Apply a caller-provided ffmpeg audio filter string."""
    run_cli(_effect, name="twat-audio-effect")


def cmd_replace() -> None:
    """Replace a media file's audio stream with a separate audio file."""
    run_cli(_replace, name="twat-audio-replace")


def cmd_fx() -> None:
    """Entry point for twat-audio-fx."""
    run_cli(_fx, name="twat-audio-fx")


def cmd_separate() -> None:
    """Entry point for twat-audio-separate."""
    run_cli(_separate, name="twat-audio-separate")


def cmd_detect() -> None:
    """Entry point for twat-audio-detect."""
    run_cli(_detect, name="twat-audio-detect")


def cmd_restore() -> None:
    """Entry point for twat-audio-restore."""
    run_cli(_restore, name="twat-audio-restore")


def cmd_tools() -> None:
    """List vexy-audioflexy tools."""
    run_cli(vexy.list_tools, name="twat-audio-tools")


if __name__ == "__main__":
    main()
