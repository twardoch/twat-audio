"""twat-audio: audio-file processing utilities for TWAT."""
# this_file: src/twat_audio/__init__.py

from __future__ import annotations

from twat_audio.__version__ import __version__
from twat_audio.ffmpeg import CommandResult, probe_audio, run_command, run_ffmpeg
from twat_audio.operations import (
    AudioProcessConfig,
    audio_metadata,
    extract_audio,
    normalize_audio,
    replace_audio,
    resample_audio,
    simple_effect,
    trim_audio,
)
from twat_audio.vexy import list_tools, run_audioflexy


def main() -> None:
    """CLI entry point for twat-audio."""
    from twat_audio.__main__ import main as cli_main  # noqa: PLC0415

    cli_main()


__all__ = [
    "AudioProcessConfig",
    "CommandResult",
    "__version__",
    "audio_metadata",
    "extract_audio",
    "list_tools",
    "main",
    "normalize_audio",
    "probe_audio",
    "replace_audio",
    "resample_audio",
    "run_audioflexy",
    "run_command",
    "run_ffmpeg",
    "simple_effect",
    "trim_audio",
]
