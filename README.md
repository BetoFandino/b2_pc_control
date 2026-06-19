# b2_pc_control

Control your PC using **hand gestures** captured by your webcam: move the cursor and
click by moving your fingers, without touching the mouse. Personal project in active
development.

> Status: **working prototype** — moves the cursor with the index finger and performs
> left/right clicks with pinch gestures. Window management is planned.

---

## Tech stack

| Layer | Tool | Why |
|-------|------|-----|
| Language | **Python 3.12** (via `uv`) | MediaPipe does not support Python 3.14 (the system one). `uv` installs an isolated 3.12 without touching your OS. |
| Video capture | **OpenCV** (`opencv-python`) | Webcam access and real-time frame processing. |
| Hand detection | **MediaPipe Tasks** (`HandLandmarker`) | Google's pretrained model: 21 hand keypoints in real time with low resource usage. |
| OS control | **ydotool** | Injects events at the `/dev/uinput` level, so it works on **Wayland** (where `pyautogui` fails). |
| Environment management | **uv** | Manages the Python version and dependencies reproducibly. |

---

## Architecture

The pipeline has four stages, wired together in `app.py`:

```text
┌─────────────┐   ┌──────────────┐   ┌─────────────┐   ┌──────────────┐
│  camera.py  │ → │ hand_tracker │ → │ gestures.py │ → │ controller.py│
│  (OpenCV)   │   │ (MediaPipe)  │   │  (logic)    │   │  (ydotool)   │
│  webcam     │   │ 21 landmarks │   │ cursor/click│   │  move/click  │
└─────────────┘   └──────────────┘   └─────────────┘   └──────────────┘
```

1. **Capture** (`camera.py`): reads webcam frames and flips them (mirror effect).
2. **Detection** (`hand_tracker.py`): MediaPipe returns the 21 normalized hand landmarks.
3. **Gestures** (`gestures.py`): the index finger sets the cursor position; the distance
   between the index fingertip and thumb (normalized by hand size) triggers clicks.
4. **OS control** (`controller.py`): sends cursor moves and clicks to the system via `ydotool`.

Project structure:

```text
src/b2_pc_control/
  camera.py        # Webcam capture (OpenCV, mirror effect)
  hand_tracker.py  # MediaPipe Tasks → 21 hand landmarks
  gestures.py      # Turns landmarks into actions (cursor, clicks)
  controller.py    # OS interaction via ydotool
  screen.py        # Screen resolution autodetection
  config.py        # All calibration in one place (Config)
  app.py           # Main loop that wires everything together
main.py            # Entry point: python main.py [--live]
models/
  hand_landmarker.task   # MediaPipe model (~7.5 MB)
```

### Implemented gestures

| Gesture | Action |
|---------|--------|
| Move the **index fingertip** | Move the cursor |
| Pinch **index + thumb** | Left click |
| Pinch **middle + thumb** | Right click |

All sensitivity settings (pinch threshold, smoothing, active region, resolution) are
tuned in `src/b2_pc_control/config.py`, without touching the logic.

---

## Getting started

### 1. Prerequisites

- [`uv`](https://docs.astral.sh/uv/) installed.
- A connected webcam.

```bash
cd b2_pc_control
uv sync          # downloads Python 3.12 and all dependencies into .venv
```

### 2. Test detection (safe mode, no PC control)

By default it starts in **dry-run**: it shows the camera with the detected hand and the
recognized gesture, but **does not move the cursor**. Ideal for calibration.

```bash
uv run python main.py
```

Bring your index finger and thumb together to see how clicks are detected. Press **`q`**
or **`Esc`** to quit.

### 3. Enable real cursor control

You need `ydotool` and its daemon running:

```bash
sudo apt install ydotool      # Debian/Ubuntu
sudo ydotoold &               # the daemon must be running

uv run python main.py --live
```

### Command-line options

| Flag | Description |
|------|-------------|
| `--live` | Enables real cursor control (requires ydotool). Without it = dry-run. |
| `--camera N` | Camera index to use (default `0`). |
| `--no-window` | Do not show the video window. |

---

## Supported operating systems

| OS / Environment | Status | Notes |
|------------------|--------|-------|
| **Linux + Wayland (GNOME)** | ✅ Tested | Current development environment (Ubuntu 26.04). Control goes through `ydotool`. |
| **Linux + Wayland (Hyprland)** | 🟡 Expected | `ydotool` works the same. Window management via `hyprctl` is part of the original idea. |
| **Linux + X11** | 🟡 Likely | `ydotool` works; not yet tested. |
| **Windows / macOS** | ❌ No | `ydotool` is Linux-specific. Would require a different OS-control layer. |

> Hand detection (OpenCV + MediaPipe) is cross-platform; the limitation is in the
> OS-control layer (`controller.py`), which currently depends on `ydotool`.

---

## Development notes

- **Python**: always use `uv run` (not the system `python3`, which is 3.14 and
  incompatible with MediaPipe).
- **MediaPipe API**: uses the new **Tasks API** (`HandLandmarker`); the old
  `mp.solutions.hands` API was removed in MediaPipe 0.10.35.
- **Multi-monitor**: autodetection may return the combined area (e.g. `3840x1080` with
  two monitors). To pin a single monitor, set `screen_width`/`screen_height` in `config.py`.

## Roadmap

- [ ] GNOME window management (shortcuts via `ydotool key`: close window, switch workspace).
- [ ] Desktop UI (PyQt6 or CustomTkinter) to toggle on/off and calibrate.
- [ ] More gestures (scroll, drag and drop).
- [ ] Persist user configuration.
