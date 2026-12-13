# Desktop Posture Pet

A desktop-pet prototype for the AI Desktop Companion group project. The pet sits on the desktop and is designed to remind the user to check their posture and take breaks during long computer sessions.

> **Current status: prototype.** This version includes the desktop pet, settings, camera preview, keyboard/mouse activity detection and test reminders. **Posture detection is not included yet** — the reminder messages in this build are test messages and do not mean a posture problem was detected.

## What is implemented

- Draggable desktop pet (`assets/pet.png`) that stays on top of other windows
- Settings window with a choice of reminder tone (gentle / dramatic) and a test-reminder button
- Camera selection and live preview (frames are shown locally only; nothing is saved or uploaded)
- Keyboard and mouse **activity** detection using `pynput` — only whether activity happened is used, key contents and mouse details are discarded immediately and never stored
- Windows packaging with PyInstaller (`build.bat`, `DesktopPosturePet.spec`)

## Planned

- Posture detection with MediaPipe Pose Landmarker (camera → pose landmarks → posture check → pet reminder), with a cooldown between reminders so it does not nag
- Reminder timing based on sustained posture and continuous activity
- Local settings storage with SQLite, if the project decides it is needed

The planned design keeps processing on the user's own computer and offline where possible: no camera video, screenshots or typed input are stored or uploaded.

## Run from source

Requires 64-bit Python 3.14.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS:   source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Camera and input-monitoring permissions may be requested by the operating system.

## Build the Windows executable

On Windows x64 with 64-bit Python 3.14 (including the Python Launcher), run:

```bat
build.bat
```

The first build downloads PySide6, pynput and PyInstaller, then produces `dist\DesktopPosturePet.exe`. A prebuilt Windows test build is attached to this repository's Releases. It is unsigned, so Windows SmartScreen may show a warning.

See `README.txt` for the original Windows build and testing notes (in Chinese).

## Tech stack

- Python 3.14
- PySide6 (desktop UI and camera preview)
- pynput (keyboard/mouse activity)
- PyInstaller (Windows packaging)
- MediaPipe Pose Landmarker (planned, for posture detection)
