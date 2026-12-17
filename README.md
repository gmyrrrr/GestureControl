# Gesture Studio

Control your Mac, draw with both hands and manipulate 3D shapes using a webcam. Hand tracking runs locally. Gesture Studio starts in mouse mode with the window maximized.

**[Gesture and keyboard guide](docs/gestures.md)** · **[Engineering walkthrough](docs/engineering.md)** · **[Settings](config/gestures.json)** · **[Entry point](gesture_control.py)**

Hold up only your right pinky for 0.65 seconds to pause controls. Lower it and repeat to resume. **P** also works in the main window.

## Run on macOS

If you already have the project environment, run this command from the project folder.

```sh
.venv/bin/python gesture_control.py
```

For a fresh installation, use Python with Tk support. Create the environment and install the dependencies before launching the app.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

The first launch downloads the MediaPipe hand model. Grant camera access in **System Settings → Privacy & Security → Camera**. For mouse control and keyboard shortcuts, also grant the app that launches Python access under **Accessibility**.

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
