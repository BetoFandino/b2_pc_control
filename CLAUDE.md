# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**b2_pc_control** is a Python application that uses hand gesture recognition via webcam to control the PC (cursor movement, clicks; window management planned) on a Linux/Wayland desktop. The dev machine runs **Ubuntu 26.04, GNOME/Wayland** (not Hyprland — the original README plan assumed Hyprland; `hyprctl` is not available here).

## Architecture

The pipeline has four stages, wired together in [src/b2_pc_control/app.py](src/b2_pc_control/app.py):

1. **Video capture** — [camera.py](src/b2_pc_control/camera.py): OpenCV (`cv2`) reads webcam frames and flips them as a mirror.
2. **Hand detection** — [hand_tracker.py](src/b2_pc_control/hand_tracker.py): MediaPipe **Tasks** `HandLandmarker` (VIDEO mode) detects 21 landmarks per hand. Returns normalized `(x, y)` points.
3. **Gesture logic** — [gestures.py](src/b2_pc_control/gestures.py): index fingertip → cursor; pinch distance (normalized by hand size) → clicks.
4. **OS interaction** — [controller.py](src/b2_pc_control/controller.py): actions dispatched via `ydotool`.

Config lives in [config.py](src/b2_pc_control/config.py) (`Config` dataclass); screen resolution autodetect in [screen.py](src/b2_pc_control/screen.py).

## Critical: MediaPipe API + Python version

- **System Python is 3.14, which MediaPipe does NOT support.** The project is pinned to **Python 3.12 via `uv`** (`.python-version`). Always run through `uv run`, never the system `python3`.
- **MediaPipe 0.10.35 removed the legacy `mp.solutions.hands` API.** Use the **Tasks API** (`mediapipe.tasks.python.vision.HandLandmarker`) only. This requires the model file `models/hand_landmarker.task` (downloaded, ~7.5MB; not committed if large — re-fetch from the Google Storage URL in this file if missing).
- Drawing uses a manual cv2 implementation (`HandTracker.draw`) because `mp.solutions.drawing_utils` is also gone.

## Key Technology Decisions

### Why ydotool instead of pyautogui
Wayland (Hyprland) blocks X11-based automation tools like `pyautogui`. `ydotool` works by sending input events directly to `/dev/uinput` at the kernel level, bypassing Wayland's security restrictions. The `ydotoold` daemon must be running.

### Why hyprctl for window management
Instead of simulating keyboard shortcuts (e.g., `Super+Q`), the app communicates directly with Hyprland's IPC socket. This is more reliable and faster than keystroke simulation.
Example commands:
```bash
hyprctl dispatch killactive
hyprctl dispatch workspace +1
```

### GUI options (not yet decided)
- **PyQt6/PySide6** — system tray support, runs silently in background, more complex
- **CustomTkinter** — lighter, modern-looking, faster to prototype

## Core Dependencies

```
opencv-python    # cv2 — webcam capture and frame processing
mediapipe        # hand landmark detection
ydotool          # cursor/click control on Wayland (system package + ydotoold daemon)
PyQt6 or CustomTkinter  # desktop GUI (TBD)
```

## Gesture-to-Action Mapping (implemented)

- **Index fingertip (landmark 8)** → cursor X/Y, mapped from an "active region" of the
  frame (`active_margin`) to the full screen, with exponential smoothing.
- **Pinch index tip (8) + thumb tip (4)** → left click. Normalized by hand size so it
  works at any distance from the camera.
- **Pinch middle tip (12) + thumb tip (4)** → right click.
- Window management (GNOME) → not yet implemented. Plan: keyboard shortcuts via
  `ydotool key` (GNOME interprets them), since `hyprctl` is unavailable here.

## Running

```bash
# Setup (once) — uv downloads Python 3.12 and all deps into .venv
uv sync

# Test hand detection WITHOUT controlling the PC (default = dry-run, shows a window)
uv run python main.py

# Real cursor control (requires ydotool + daemon, see below)
uv run python main.py --live

# Useful flags: --camera N, --no-window
```

### Enabling real control (ydotool)

`--live` mode needs `ydotool` (works on Wayland by injecting events into `/dev/uinput`):

```bash
sudo apt install ydotool
sudo ydotoold &        # daemon must be running; client reads its socket
```

`Controller(dry_run=False)` raises if `ydotool` is missing. In `dry_run` mode (default)
the app runs the full detection pipeline but issues no OS events — use it to calibrate.

### Notes for this machine

- Screen autodetect (via XWayland `xrandr`) returns **3840×1080** = dual 1920×1080
  monitors. Cursor mapping spans both; set `Config.screen_width/height` to pin to one.
- The MediaPipe model lives at `models/hand_landmarker.task`.
