# this_file: src/twat_audio/__main__.py
"""Fire CLI entry point for twat-audio."""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable
from typing import NoReturn

import fire


def _version() -> str:
    """Print the installed twat-audio version."""
    from twat_audio.__version__ import __version__  # noqa: PLC0415

    return __version__


def _info(path: str) -> object:
    """Return audio/media metadata via ffprobe."""
    from twat_audio.operations import audio_metadata  # noqa: PLC0415

    return audio_metadata(path)


def _parse_bool(value: str) -> bool:
    """Parse Fire flags before its default parser can coerce other literals."""
    match value.lower():
        case "true":
            return True
        case "false":
            return False
        case _:
            sys.exit(f"Expected true or false, got {value!r}")


_file_flags = fire.decorators.SetParseFns(overwrite=_parse_bool, dry_run=_parse_bool)


@_file_flags
def _transcode(
    input_path: str,
    output_path: str,
    codec: str = "pcm_s16le",
    *,
    overwrite: bool = False,
    dry_run: bool = False,
) -> object:
    """Extract/transcode audio from a media file."""
    from twat_audio.operations import extract_audio  # noqa: PLC0415

    return extract_audio(input_path, output_path, codec=codec, overwrite=overwrite, dry_run=dry_run)


@_file_flags
def _normalize(
    input_path: str,
    output_path: str,
    target_i: float = -16.0,
    *,
    overwrite: bool = False,
    dry_run: bool = False,
) -> object:
    """Normalize loudness with ffmpeg's loudnorm filter."""
    from twat_audio.operations import normalize_audio  # noqa: PLC0415

    return normalize_audio(input_path, output_path, target_i=target_i, overwrite=overwrite, dry_run=dry_run)


@_file_flags
def _silence_trim(
    input_path: str,
    output_path: str,
    start: float = 0.0,
    duration: float | None = None,
    *,
    overwrite: bool = False,
    dry_run: bool = False,
) -> object:
    """Trim an audio segment."""
    from twat_audio.operations import trim_audio  # noqa: PLC0415

    return trim_audio(input_path, output_path, start=start, duration=duration, overwrite=overwrite, dry_run=dry_run)


@fire.decorators.SetParseFns(overwrite=_parse_bool)
def _resample(
    input_path: str,
    output_path: str,
    samplerate: float = 22050.0,
    *,
    overwrite: bool = False,
) -> object:
    """Resample an audio file with Pedalboard."""
    from twat_audio.operations import AudioProcessConfig, resample_audio  # noqa: PLC0415

    return resample_audio(AudioProcessConfig(input_path, output_path, samplerate), overwrite=overwrite)


@_file_flags
def _effect(
    input_path: str,
    output_path: str,
    audio_filter: str,
    *,
    overwrite: bool = False,
    dry_run: bool = False,
) -> object:
    """Apply a caller-provided ffmpeg audio filter string."""
    from twat_audio.operations import simple_effect  # noqa: PLC0415

    return simple_effect(input_path, output_path, audio_filter, overwrite=overwrite, dry_run=dry_run)


@_file_flags
def _replace(
    video: str,
    audio: str,
    output_path: str,
    *,
    overwrite: bool = False,
    dry_run: bool = False,
) -> object:
    """Replace a media file's audio stream with a separate audio file."""
    from twat_audio.operations import replace_audio  # noqa: PLC0415

    return replace_audio(video, audio, output_path, overwrite=overwrite, dry_run=dry_run)


def _exit_with(run: Callable[[], subprocess.CompletedProcess[str]]) -> NoReturn:
    """Exit with the child's status; a signal becomes 128 + its number."""
    try:
        code = run().returncode
    except RuntimeError as exc:
        sys.exit(str(exc))
    except OSError as exc:
        sys.exit(f"Could not launch child process: {exc}")
    except KeyboardInterrupt:
        sys.exit(130)
    sys.exit(128 - code if code < 0 else code)


def _forward(verb: str, args: list[str]) -> NoReturn:
    """Run the child command behind a passthrough verb and exit with its status."""
    from twat_audio.vexy import run_audioflexy, run_speakup  # noqa: PLC0415

    prefixes = {
        "fx": ("tools", "run", "fx"),
        "separate": ("tools", "separate"),
        "detect": ("tools", "detect"),
    }
    if verb == "restore":
        _exit_with(lambda: run_speakup(args))
    _exit_with(lambda: run_audioflexy([*prefixes[verb], *args]))


# The next four only give Fire a signature and help text. `main` forwards the raw
# argv before Fire sees it, so that Fire cannot consume or retype child options.
def _fx(tool: str, *args: str) -> None:
    """Run a vexy-audioflexy fx tool: fx TOOL [ARGS...] (ARGS go to the tool)."""
    _forward("fx", [tool, *args])


def _separate(*args: str) -> None:
    """Run vexy-audioflexy source separation; ARGS go to the batch tool."""
    _forward("separate", list(args))


def _detect(*args: str) -> None:
    """Run vexy-audioflexy audio detection; ARGS go to the batch tool."""
    _forward("detect", list(args))


def _restore(input_path: str, *args: str) -> None:
    """Restore speech with `vexy-speakup run INPUT_PATH [ARGS...]` (macOS)."""
    _forward("restore", [input_path, *args])


def _tools(namespace: str | None = None) -> object:
    """List vexy-audioflexy tools, optionally for one namespace (asr, fx, tts)."""
    from twat_audio.vexy import list_tools  # noqa: PLC0415

    try:
        return list_tools(namespace)
    except (RuntimeError, ValueError) as exc:
        sys.exit(str(exc))
    except OSError as exc:
        sys.exit(f"Could not launch child process: {exc}")
    except KeyboardInterrupt:
        sys.exit(130)


PASSTHROUGH: dict[str, Callable[..., None]] = {
    "fx": _fx,
    "separate": _separate,
    "detect": _detect,
    "restore": _restore,
}


def _wants_forwarding(args: list[str]) -> bool:
    """True unless `args` is empty or asks for local help."""
    return bool(args) and args[0] not in ("--help", "-h")


def _run_verb(verb: str) -> None:
    """Run a passthrough verb's standalone script."""
    args = sys.argv[1:]
    if _wants_forwarding(args):
        _forward(verb, args)
    fire.Fire(PASSTHROUGH[verb], command=args, name=f"twat-audio-{verb}")


COMMANDS: dict[str, object] = {
    "version": _version,
    "info": _info,
    "transcode": _transcode,
    "normalize": _normalize,
    "silence-trim": _silence_trim,
    "resample": _resample,
    "effect": _effect,
    "replace": _replace,
    **PASSTHROUGH,
    "tools": _tools,
}


def main() -> None:
    """Fire CLI dispatcher for twat-audio."""
    argv = sys.argv[1:]
    if argv and argv[0] in PASSTHROUGH and _wants_forwarding(argv[1:]):
        _forward(argv[0], argv[1:])
    _run_file_command(COMMANDS, name="twat-audio")


def _run_file_command(component: object, *, name: str) -> None:
    """Run Fire and present an existing-output error without a traceback."""
    try:
        fire.Fire(component, name=name)
    except FileExistsError as exc:
        sys.exit(str(exc))


def cmd_version() -> None:
    """Print the installed twat-audio version."""
    fire.Fire(_version, name="twat-audio-version")


def cmd_info() -> None:
    """Return audio/media metadata via ffprobe."""
    fire.Fire(_info, name="twat-audio-info")


def cmd_transcode() -> None:
    """Extract/transcode audio from a media file."""
    _run_file_command(_transcode, name="twat-audio-transcode")


def cmd_normalize() -> None:
    """Normalize loudness with ffmpeg's loudnorm filter."""
    _run_file_command(_normalize, name="twat-audio-normalize")


def cmd_silence_trim() -> None:
    """Trim an audio segment."""
    _run_file_command(_silence_trim, name="twat-audio-silence-trim")


def cmd_resample() -> None:
    """Resample an audio file with Pedalboard."""
    _run_file_command(_resample, name="twat-audio-resample")


def cmd_effect() -> None:
    """Apply a caller-provided ffmpeg audio filter string."""
    _run_file_command(_effect, name="twat-audio-effect")


def cmd_replace() -> None:
    """Replace a media file's audio stream with a separate audio file."""
    _run_file_command(_replace, name="twat-audio-replace")


def cmd_fx() -> None:
    """Entry point for twat-audio-fx."""
    _run_verb("fx")


def cmd_separate() -> None:
    """Entry point for twat-audio-separate."""
    _run_verb("separate")


def cmd_detect() -> None:
    """Entry point for twat-audio-detect."""
    _run_verb("detect")


def cmd_restore() -> None:
    """Entry point for twat-audio-restore."""
    _run_verb("restore")


def cmd_tools() -> None:
    """List vexy-audioflexy tools."""
    fire.Fire(_tools, name="twat-audio-tools")


if __name__ == "__main__":
    main()
