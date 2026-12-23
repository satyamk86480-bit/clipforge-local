# ClipForge Local 🎬
**Turn a long video into vertical, ready-to-edit clips on your own computer.**

ClipForge is a local-first Python + FFmpeg tool for creators who want to find potential highlights and render 9:16 clips without uploading their footage to a rendering service. It supports an optional local Whisper transcription model for speech-aware scoring and timestamped subtitles.

## Features
- Audio-energy-based highlight selection with mostly non-overlapping clips.
- Optional AI speech analysis using faster-whisper; SRT subtitles for each selected clip.
- 1080 × 1920 MP4 (H.264/AAC) at 30 fps, with smaller preview resolutions.
- Center crop or blurred background to preserve horizontal footage.
- JSON edit manifest, browser dashboard and downloadable ZIP.
- No API key, account, cloud render or subscription required for the core workflow.

**Important:** Scores are simple audio/speech heuristics, not a prediction of views or virality. Captions are separate SRT files, not burned into the video. ClipForge does not download or upload social media content.

## Quick start (Windows)
1. Install Python 3.10+ and FFmpeg: `winget install Gyan.FFmpeg` and reopen your terminal.
2. Clone/download the repository and double-click `start.bat`. It creates an isolated Python environment and installs the dashboard.
3. Select a video you own, choose clip settings, generate and download.

### Linux/macOS
```sh
# Install FFmpeg with your OS package manager first.
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[ui]"
python -m streamlit run app.py --server.address 127.0.0.1
```

### CLI — no Python dependencies
```sh
python -m clipforge input.mp4 --count 5 --length 30 --output output
python -m clipforge input.mp4 --count 3 --length 45 --mode crop --size 720
```

### Optional AI
```sh
python -m pip install -e ".[ai]"
python -m clipforge input.mp4 --ai --model base --count 3
```
Whisper model weights are downloaded the first time; processing runs locally afterward. CPU transcription may take time. Check machine storage and memory. For the default dashboard upload size, adjust Streamlit server configuration if needed.

## Output
```
output/
  short_01.mp4
  short_01.srt  # when AI transcript is available
  short_02.mp4
  manifest.json
```
The manifest stores source-relative start/end time, selection score, reason and export filenames. Short source footage or overlapping candidates may produce fewer clips than requested.

## Architecture
```
Input → FFprobe metadata → FFmpeg audio samples
                     ↘ optional Whisper transcript
     → ranked time windows → FFmpeg reframe/export → MP4 / SRT / JSON
```
Core code uses Python's standard library; FFmpeg handles media. The optional UI runs on your own machine, bound to loopback. No personal footage is included in the repository.

## Tests
```sh
python -m unittest discover -s tests -v
```

## License
MIT. Use footage you own or have permission to edit. FFmpeg binaries and optional AI models have their own licenses.

> Created for GitJugaad with AI-assisted development. The core export pipeline and tests were run on synthetic, non-personal footage.
