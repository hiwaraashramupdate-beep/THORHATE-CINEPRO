# THORHATE CINEPRO

An open-source Windows 64-bit desktop video editor starter (v0.1), built with Python + PySide6 and FFmpeg.

## Current features
- Import video, audio, and image files into a media bin
- Preview video/audio in the built-in player
- Build a simple sequence by adding media to the timeline
- Reorder timeline clips
- Set per-clip In and Out points
- Export the sequence as an MP4 using FFmpeg
- Save and reopen project files (`.sve` JSON)

## Requirements
- Windows 10/11 (64-bit)
- Python 3.10 or newer
- FFmpeg installed and available on PATH
- Python packages listed in `requirements.txt`

## Run from source
1. Install FFmpeg and ensure `ffmpeg.exe` and `ffprobe.exe` are on PATH.
2. Install Python 3.10+.
3. Open PowerShell in this folder and run:

```powershell
py -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -r requirements.txt
python main.py
```

## Build a Windows 64-bit executable
Run `build_windows_64bit.bat` on a 64-bit Windows PC after installing 64-bit Python 3.10+ and FFmpeg. The app will be created in `dist\\THORHATECINEPRO\\`. PyInstaller must be run on Windows to produce a Windows executable.

## Notes
This is an initial, usable editing foundation—not yet a full Premiere/CapCut replacement. The first version exports clips in sequence with their selected in/out ranges. Mixed-resolution clips are normalized to 1920x1080, 30 fps, H.264/AAC. FFmpeg is a separate dependency; obtain it from a trusted FFmpeg distribution and review its licensing for your distribution model.

## License
MIT. See `LICENSE`.
