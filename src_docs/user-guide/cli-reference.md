# CLI Reference

The `twat` launcher validates arguments before any command runs. Use full option names or `-h` for help. Every subcommand is also available as a standalone entry point (e.g. `twat-audio-resample`).

## Global Usage

```
python -m twat_audio [COMMAND] [ARGS...]
twat-audio [COMMAND] [ARGS...]
```

## Commands

### `version`

Print the installed version string.

```bash
twat-audio version
```

### `info`

Return audio/media metadata via `ffprobe`.

```
twat-audio info PATH
```

| Argument | Type | Description                 |
| -------- | ---- | --------------------------- |
| `PATH`   | str  | Path to audio or video file |

### `resample`

Resample an audio file using Pedalboard (high-quality linear interpolation).

```
twat-audio resample INPUT OUTPUT [--samplerate RATE] [--overwrite]
```

| Argument       | Default   | Description              |
| -------------- | --------- | ------------------------ |
| `INPUT`        | —         | Input audio file         |
| `OUTPUT`       | —         | Output audio file        |
| `--samplerate` | `22050.0` | Target sample rate in Hz |

### `normalize`

Normalize loudness with ffmpeg's `loudnorm` filter (EBU R128).

```
twat-audio normalize INPUT OUTPUT [--target-i DB] [--overwrite] [--dry-run]
```

| Argument     | Default | Description                       |
| ------------ | ------- | --------------------------------- |
| `INPUT`      | —       | Input audio file                  |
| `OUTPUT`     | —       | Output audio file                 |
| `--target-i` | `-16.0` | Integrated loudness target (LUFS) |
| `--dry-run`  | `False` | Print command without executing   |

### `silence-trim`

Trim an audio segment by time range.

```
twat-audio silence-trim INPUT OUTPUT [--start S] [--duration D] [--overwrite] [--dry-run]
```

| Argument     | Default | Description                                |
| ------------ | ------- | ------------------------------------------ |
| `INPUT`      | —       | Input audio file                           |
| `OUTPUT`     | —       | Output audio file                          |
| `--start`    | `0.0`   | Start offset in seconds                    |
| `--duration` | `None`  | Duration in seconds (omit for end of file) |
| `--dry-run`  | `False` | Print command without executing            |

### `transcode`

Extract (and optionally re-encode) audio from a media file.

```
twat-audio transcode INPUT OUTPUT [--codec CODEC] [--overwrite] [--dry-run]
```

| Argument    | Default     | Description                     |
| ----------- | ----------- | ------------------------------- |
| `INPUT`     | —           | Input file (audio or video)     |
| `OUTPUT`    | —           | Output audio file               |
| `--codec`   | `pcm_s16le` | ffmpeg audio codec              |
| `--dry-run` | `False`     | Print command without executing |

### `effect`

Apply any ffmpeg audio filter string.

```
twat-audio effect INPUT OUTPUT --audio-filter FILTER [--overwrite] [--dry-run]
```

| Argument         | Default | Description                     |
| ---------------- | ------- | ------------------------------- |
| `INPUT`          | —       | Input audio file                |
| `OUTPUT`         | —       | Output audio file               |
| `--audio-filter` | —       | ffmpeg `-af` filter expression  |
| `--dry-run`      | `False` | Print command without executing |

**Example:**

```bash
twat-audio effect input.wav loud.wav --audio-filter "volume=2.0"
```

### `replace`

Replace a media file's audio stream with a separate audio file.

```
twat-audio replace VIDEO AUDIO OUTPUT [--overwrite] [--dry-run]
```

| Argument    | Default | Description                     |
| ----------- | ------- | ------------------------------- |
| `VIDEO`     | —       | Input video file                |
| `AUDIO`     | —       | Replacement audio file          |
| `OUTPUT`    | —       | Output file with replaced audio |
| `--dry-run` | `False` | Print command without executing |

The commands above refuse an existing output file unless `--overwrite` is given. The verbs below are different: `fx`, `separate`, `detect` and `restore` follow the child tool's own flags and overwrite rules; `restore` refuses an existing output unless you pass `-- --force`.

## AI audio and speech restoration

Put child options after `--`. The launcher removes this separator and forwards the remaining arguments unchanged. The child’s exit status is preserved.

```bash
twat-audio tools            # list vexy-audioflexy tools
twat-audio tools fx         # one namespace: asr, fx or tts
twat-audio fx TOOL -- ARGS...  # vafx tools run fx TOOL ARGS...
twat-audio separate -- ARGS... # vafx tools separate ARGS...
twat-audio detect -- ARGS...   # vafx tools detect ARGS...
twat-audio restore INPUT -- ARGS...  # vexy-speakup run INPUT ARGS...
```

- `vafx` ([vexy-audioflexy](https://github.com/vexyart/vexy-audioflexy)) is taken from `PATH`; without it, `uvx --from git+https://github.com/vexyart/vexy-audioflexy vafx` is used. Its tools may download models on first use.
- `restore` needs [vexy-speakup](https://pypi.org/project/vexy-speakup/), macOS only: `pip install 'twat-audio[speakup]'`.
- `twat-audio fx TOOL --help` shows local help without launching the tool. Use `twat-audio fx TOOL -- --help` or `twat-audio separate -- --help` for child help.
