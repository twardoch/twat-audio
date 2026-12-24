# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [3.0.1] - 2026-12-24

### Documentation

- The code is the same as in the previous version.
- The tests run on Windows as well as Linux and macOS.
- `AGENTS.md` describes the layout, rules, checks and release of this package.
- Finished and outdated entries are gone from the planning files.

## [3.0.0]

### Fixed

- Transcode selects the codec by output extension, keeping 16-bit PCM for WAV unless overridden. Silence-trim copies streams only when the extensions match.
- FFmpeg errors show the first two error lines without the input and stream listings.
- Built-in file commands and their standalone scripts print only the written path on success. This replaces Fire’s `CommandResult` help page and the resampling summary. FFmpeg dry runs still print the shell command.
- FFmpeg and ffprobe treat relative paths containing colons or starting with a dash as literal local filenames.
- Built-in CLI flags accept case-insensitive `true` and `false` and reject invalid boolean values.
- Built-in audio operations refuse input aliases and preserve existing outputs if FFmpeg or resampling fails.

### Added

- Verbs `fx`, `separate`, `detect` and `tools` run vexy-audioflexy (`vafx`, else `uvx`); `restore` runs `vexy-speakup run`.
- Public `run_audioflexy` and `list_tools`.
- `speakup` extra (macOS).
- `overwrite` option / `--overwrite` flag on every built-in operation that writes a file.

### Changed

- Breaking: existing output files are no longer replaced by default.
- Requires Python 3.12+ and `twat>=3.0.0`. The host supplies Fire.
- All entry points preserve numeric-looking paths and validate the full command before running it. Unknown or repeated options and one-letter shortcuts are rejected. `-h` and `--help` show local help without running the command.
- Put child options after `--`, as in `twat-audio fx TOOL -- --help`. The launcher consumes the separator.
- FFmpeg dry runs print the command and check the destination. Built-in writes stage new files and replacements before publication. An output that aliases an input raises `ValueError` even with overwrite enabled.
- `resample_audio` and `AudioProcessConfig` moved to `twat_audio.operations`; Pedalboard and NumPy are imported only when resampling.

### Removed

- `generate_audio` (it called an API that `twat_genai` does not have) and the `twat_audio.twat_audio` module.
- `resample_audio(debug=...)`, the `parallel` extra and the unused `twat-mp` dependency.

## Before 3.0.0

### Added

- `ci.yml` GitHub Actions workflow: cross-platform matrix (ubuntu/windows/macos × Python 3.10–3.12), ruff lint+format check, mypy (non-blocking), pytest with coverage upload.
- `mkdocs.yml` with Material theme (deep purple palette, dark/light toggle, full nav and search).
- `src_docs/` documentation tree: index, installation, quick start, supported formats, CLI reference, Python API reference, contributing guide, style guide, changelog and license pages.
- `requirements-docs.txt` for mkdocs-material and plugins.
- `STYLE_GUIDE.md` covering type hints, docstrings, `dry_run` pattern, error handling, import order, and naming conventions.
- Python 3.13 classifier in `pyproject.toml`.

### Changed

- `pyproject.toml` docs optional-dependency group switched from Sphinx to mkdocs-material stack.
- `[tool.hatch.envs.docs.scripts]` updated from `sphinx-build` to `mkdocs build` / `mkdocs serve`.

## [2.7.10] — Previous

### Added

- Created `PLAN.md` with steps for MVP streamlining.
- Created `TODO.md` with initial task list.
- Created `CHANGELOG.md` (this file).

### Removed

- Deleted `.cursor/rules/0project.mdc` as its content conflicted with the project's scope (twat-audio vs. twat-fs).

### Fixed

- Ensured project identity is consistently `twat-audio` in `README.md` and `pyproject.toml`.
- Corrected `mypy` errors in `tests/test_twat_audio.py` by adding return type hints.
- Resolved `pytest` `AttributeError` for `__version__` in `tests/test_twat_audio.py` by using `importlib.metadata.version` and ensuring top-level imports.
- Updated `cleanup.py` to no longer require the deleted `.cursor/rules/0project.mdc` file.
- Modified `cleanup.py` to use `python -m hatch run ...` for executing linting, formatting, type checks, and tests, centralizing quality checks via Hatch.
- Temporarily commented out the `repomix()` call in `cleanup.py` to prevent `REPO_CONTENT.txt` generation.

### Removed

- Deleted `VERSION.txt` as it was found to be unused and redundant with `hatch-vcs` versioning.
- Deleted `package.toml` as it was found to be unused by any current project scripts or build processes and likely a remnant of a scaffolding tool.

### Changed

- Updated `README.md` with a project title, specific description for `twat-audio`, and more detailed development environment/testing instructions.
- Defined core MVP audio processing task: Load, resample, and export audio using the `pedalboard` library. Plan updated to reflect this.

### Added

- `pedalboard` dependency to `pyproject.toml`.
- Core audio resampling logic to `src/twat_audio/twat_audio.py` using `pedalboard`, including:
  - `AudioProcessConfig` dataclass for configuration.
  - `resample_audio` function for loading, resampling, and saving audio.
  - Basic error handling and logging.
  - Example usage in `main()` with dummy audio file creation.
- Unit tests for the `resample_audio` function in `tests/test_twat_audio.py`, covering:
  - Successful resampling.
  - Handling of same input/output sample rates.
  - File not found errors.
  - Basic stereo file processing.

### Changed

- Simplified `cleanup.py` by removing:
  - `prefix()` function (as `.cursor/rules/0project.mdc` was deleted).
  - `update()` and `push()` commands and their associated methods (git operations to be manual).
  - `repomix()` function (functionality already commented out and not required for MVP).
- Updated `cleanup.py` usage information to reflect removed commands.
