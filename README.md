# Gesture Studio

Use your webcam to move the pointer, switch desktops, draw with both hands, change the volume or manipulate 3D shapes. Hand tracking runs locally with MediaPipe.

**macOS only** · Tested with Python 3.12 · [Gesture guide](docs/gestures.md) · [How it works](docs/engineering.md) · [Settings](config/gestures.json)

## Quick start

### 1. Check your Mac

You need a webcam, Git, Python 3.12 with Tk and an internet connection for installation and the first model download. In Terminal, run the following check. Close the small Tk window before continuing.

```sh
python3.12 -m tkinter
```

If Python or Tk is missing and you use Homebrew, run `brew install python@3.12 python-tk@3.12`. If Git is missing, run `xcode-select --install` and finish the installer.

### 2. Install and launch

Copy this block into Terminal. It puts the project in your home folder and installs dependencies inside the project.

```sh
cd "$HOME"
git clone https://github.com/gmyrrrr/GestureControl.git
cd GestureControl
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python gesture_control.py
```

Already cloned the repository? Open Terminal in the project folder and start at the `python3.12 -m venv .venv` line.

### 3. Allow the features you use

Open **System Settings → Privacy & Security** if macOS asks for access.

- **Camera** lets the app see your hands. The first launch also downloads the hand model.
- **Accessibility** lets the launcher control the pointer and send shortcuts. Only grant this to a trusted launcher. The permission can extend to other scripts run through it. You can try Drawing and 3D without granting mouse control.
- **Microphone** is unnecessary for visual gestures, including claps. The optional karaoke integration uses it.

### 4. Try a gesture

Start with your hands out of view. The app opens in mouse mode. Raise your right index finger, move it slowly and close your left fist to click. For a simple camera test, press **2** in the main window and pinch your thumb and index finger to draw. Press **S** to save before quitting.

| Key | Mode | First action |
|---|---|---|
| 1 | Mouse and desktops | Hold two fingers above the center to scroll down |
| 2 | Drawing | Pinch to draw and hold still to straighten a line |
| 3 | Volume | Change the distance between thumb and index finger |
| 5 | 3D shapes | Move two hands apart to enlarge the object |
| 4 | Shazam (optional) | Configure the external karaoke project first |
| 0 | Codex (optional) | Install the Codex desktop app first |

To switch without the keyboard, show only your left hand and hold a [mode gesture](docs/gestures.md) for 0.65 seconds.

**Pause or resume** with **P** or hold up only your right pinky for 0.65 seconds, then lower it. **Quit** with **Esc** or **Q** in the main window. You can also clap and separate your hands. In 3D mode, complete two claps within 1.15 seconds so one fast zoom cannot close the app.

### Launch again

```sh
cd "$HOME/GestureControl"
.venv/bin/python gesture_control.py
```

## Optional music recognition

Mode **4** stays disabled until you install [Karaoke Live](https://github.com/gmyrrrr/Shazam). The other modes work independently. To install it in the default location, run this once in a new Terminal window.

```sh
mkdir -p "$HOME/Documents/Projects"
cd "$HOME/Documents/Projects"
git clone https://github.com/gmyrrrr/Shazam.git
cd Shazam
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

If you already have the project, skip cloning and use your existing folder. Set `shazam.folder` in [settings](config/gestures.json) if you chose a different location. Return to Gesture Studio, press **R**, then **4** and **K**. This starts microphone capture and online song recognition. Press **K** again to stop. Pausing gestures leaves the karaoke process running.

## Troubleshooting

| Symptom | What to try |
|---|---|
| Mouse blocked | Check Accessibility for the launcher you actually used. Reopen with that same launcher. |
| No camera image | Check Camera access, close other camera apps and verify `camera.index` in [settings](config/gestures.json). |
| Hands reversed | Toggle `navigation.swap_hands` and press **R**. |
| Scroll sent but nothing moves | Place the pointer over a long document. Check that the preview reads **R 1100**. |
| Optional mode unavailable | See [Shazam and Codex setup](docs/gestures.md). The external apps and their dependencies are separate. |

## Follow a click through the code

1. [gesture_control.py](gesture_control.py) calls [main()](src/app.py), which creates the window and starts the background tracking thread.
2. [capture.py](src/capture.py) reads a camera frame. [hand_tracking.py](src/hand_tracking.py) locates the fingers. [continuity.py](src/continuity.py) tracks palm positions across frames to reduce left and right hand mix-ups.
3. [frame.py](src/frame.py) assigns hand roles and measures finger poses. [controller.py](src/controller.py) checks [pause.py](src/pause.py) before routing gestures to the active mode.
4. [mouse.py](src/intents/mouse.py) tracks the right index finger. [gestures.py](src/gestures.py) recognizes a left fist and the controller pauses the pointer while [mac_actions.py](src/mac_actions.py) sends a click. The same gesture module detects a double right fist to return to the controller and a clap to quit.
5. [studio.py](src/studio.py) shows the latest frame and gesture feedback. Tracking continues in the background. On other desktops, the mode locks to Mouse and desktops and [preview.py](src/preview.py) displays the camera feed and gestures in a floating panel that lets clicks pass through.

The controller has three states. In `ACTIVE`, the current mode handles gestures. In `SELECTING`, the controller waits for the left hand to hold a choice. In `LOCKED`, the selected mode stays active without repeatedly triggering the same selection.

## Where to change a behavior

Each mode is a class in [src/intents/](src/intents/). Its `update` method handles gestures, `render` draws on the frame and `key` handles mode-specific shortcuts.

| File | What it does |
|---|---|
| [base.py](src/intents/base.py) | Handles holds, cooldowns and swipes shared by multiple modes. |
| [__init__.py](src/intents/__init__.py) | Maps configuration names to mode classes through the `INTENTS` registry. |
| [mouse.py](src/intents/mouse.py) | Controls pointer acceleration, clicks, scrolling, tabs and desktops. |
| [drawing.py](src/intents/drawing.py) | Manages two pens, the eraser, colors, stroke history and PNG export. |
| [shapes.py](src/intents/shapes.py) | Fits straight lines and circles to hand-drawn strokes. |
| [volume.py](src/intents/volume.py) | Converts pinch distance to volume and reads the result from macOS. |
| [shazam.py](src/intents/shazam.py) | Starts, stops and restarts the external karaoke script. |
| [cube.py](src/intents/cube.py) | Handles double pinches and projects, rotates and scales three 3D shapes. |
| [voice.py](src/intents/voice.py) | Opens the project in Codex and sends the voice chat shortcut. |

The [karaoke launcher](src/karaoke_launcher.py) loads the external `karaoke.py` script in its own Python environment. Recording and retry settings apply only to that process. Set the external project's paths in the `shazam` section of the configuration.

## Settings and local files

In [config/gestures.json](config/gestures.json), `modes` assigns a mode to each number and `bindings` assigns gestures to actions. [settings.py](src/settings.py) validates these values. Press **R** to reload. Restart the app after changing camera, window or preview settings.

- A pose lists the index, middle, ring and little fingers in that order. Use `1` for extended, `0` for folded and `*` for either. For example, `1100` means the index and middle fingers are extended.
- `navigation.swap_hands` swaps the roles if the camera reports the wrong hand.
- `mouse.gain` controls direct movement. `mouse.speed` sets the maximum additional speed in pixels per second.
- `drawing` contains the BGR color palette, stroke widths and pinch thresholds.

[paths.py](src/paths.py) resolves paths from the project root. The model in `models/`, the log in `logs/gesture_feedback.log` and exports in `drawings/` stay local through [.gitignore](.gitignore). [requirements.txt](requirements.txt) lists Python dependencies. [src/__init__.py](src/__init__.py) and [tests/__init__.py](tests/__init__.py) mark the two Python packages.

### Tune gestures

| Setting | Default | Effect |
|---|---|---|
| `tracking.grace` | 0.20 s | How long to retain hand positions after a brief tracking loss. |
| `navigation.thumb_spread` | 0.63 | Thumb extension threshold separating four and five fingers, in palm lengths. |
| `mouse.radius` | 0.28 | Direct tracking radius as a fraction of the shorter frame dimension. |
| `mouse.palm_weight` | 0.38 | Palm motion's contribution to pointer movement. |
| `mouse.boost_range` | 0.18 | Distance beyond the ring needed to reach maximum extra speed, relative to the shorter frame dimension. |
| `mouse.scroll_slow` and `mouse.scroll_interval` | 0.38 and 0.095 s | Delays between scroll steps near the center and edge. Increase to slow down. |
| `drawing.pinch_on` and `drawing.pinch_off` | 0.235 and 0.36 | Pinch and release thresholds in palm lengths. |
| `drawing.depth_limit` | 0.32 | Maximum depth difference between thumb and index finger, in palm lengths. |
| `drawing.confirm_frames` | 2 | Consecutive frames needed to start a stroke. |
| `cube.double_seconds` | 0.72 s | Maximum time between two pinches. |

Set the eraser diameter range in pixels with `drawing.eraser_min` and `drawing.eraser_max`. Use `drawing.occlusion_seconds` to limit how long a stroke can pause. Change desktop swipe direction with `bindings.desktop.invert`. Disable `window.maximize` to keep your chosen window size or `window.preview` to hide the camera on other desktops.

## Verify changes

The tests use simulated hands from [fixtures.py](tests/fixtures.py). None requires a physical webcam.

| Command | Coverage |
|---|---|
| `.venv/bin/python -m unittest discover -v` | [Modes and gestures](tests/test_studio.py), [workspace and shape interactions](tests/test_interactions.py), [desktops and drawing](tests/test_workspace.py), [tracking and restarts](tests/test_continuity.py), [background tracking and camera recovery](tests/test_background.py). |
| `.venv/bin/python -m tests.window_demo` | [All six modes](tests/window_demo.py) at two window sizes. |
| `.venv/bin/python -m tests.startup_demo` | [Tk and MediaPipe startup](tests/startup_demo.py) with simulated frames. |
| `.venv/bin/python -m tests.preview_demo` | [Floating preview](tests/preview_demo.py) with a simulated camera image and desktop switch. |
