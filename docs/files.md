# Editing Midas

See [README](../README.md) for setup, [Gestures](gestures.md) for controls and [Engineering](engineering.md) for the math and event flow.

## Where to change behavior

- **Sensitivity** lives in [config/gestures.json](../config/gestures.json). Increase `tracking.pinch_on` to start a pinch with a wider gap. Keep it below `pinch_off` to avoid repeated toggles. Press **R** to reload.
- **Actions** depend on the JSON `bindings` and the active mode. For example, check the two-finger binding first, then edit scrolling behavior in [mouse.py](../src/intents/mouse.py).
- **Shared gestures** belong in [gestures.py](../src/gestures.py). Route them through [Controller.step](../src/controller.py). Test release, tracking loss and pause.
- **New modes** follow the interface in `src/intents/base.py`. Register the class in `INTENTS`, update configuration and validation, then check navigation, keyboard shortcuts and layout.

## Project root

- [midas.py](../midas.py) launches Midas.
- [gesture_control.py](../gesture_control.py) preserves existing shortcuts.
- [README.md](../README.md) covers installation, startup and testing.
- [docs/files.md](files.md) maps files to responsibilities.
- [docs/gestures.md](gestures.md) describes gestures and shortcuts.
- [docs/engineering.md](engineering.md) explains tracking and event flow.
- [config/gestures.json](../config/gestures.json) defines mode selection in `modes`, action triggers in `bindings` and tuning parameters for tracking and individual modes.
- `requirements.txt` lists Python dependencies.
- `.gitignore` excludes local environments, models, logs and drawings.

## src

| File | Responsibility |
| --- | --- |
| [`__init__.py`](../src/__init__.py) | Application package marker |
| [`paths.py`](../src/paths.py) | Project-relative settings, model and log paths |
| [`settings.py`](../src/settings.py) | Configuration loading and validation |
| [`app.py`](../src/app.py) | Startup, UI updates and shutdown |
| [`capture.py`](../src/capture.py) | Camera loop, recovery and latest-frame queue |
| [`frame.py`](../src/frame.py) | Hand observations and gestures for one frame |
| [`hand_tracking.py`](../src/hand_tracking.py) | MediaPipe landmarks, measurements and finger poses |
| [`continuity.py`](../src/continuity.py) | Hand identity across frames |
| [`gestures.py`](../src/gestures.py) | Clap, double fist and left click detection |
| [`pause.py`](../src/pause.py) | Pause and resume through hold and release |
| [`controller.py`](../src/controller.py) | Global gestures, mode selection and dispatch |
| [`mac_actions.py`](../src/mac_actions.py) | Pointer, keyboard and macOS commands |
| [`studio.py`](../src/studio.py) | Main Tk window and controls |
| [`preview.py`](../src/preview.py) | Floating camera view on other desktops |
| [`karaoke_launcher.py`](../src/karaoke_launcher.py) | Karaoke startup in its own Python environment |

## src/intents

| File | Responsibility |
| --- | --- |
| [`__init__.py`](../src/intents/__init__.py) | Registry mapping configuration names to classes |
| [`base.py`](../src/intents/base.py) | Common mode interface |
| [`mouse.py`](../src/intents/mouse.py) | Pointer movement, scrolling and desktop switching |
| [`drawing.py`](../src/intents/drawing.py) | Pens, strokes, erasing and transformations |
| [`shapes.py`](../src/intents/shapes.py) | Line and circle fitting for Drawing |
| [`volume.py`](../src/intents/volume.py) | Pinch distance to volume conversion |
| [`shazam.py`](../src/intents/shazam.py) | Karaoke availability and process control |
| [`cube.py`](../src/intents/cube.py) | 3D object manipulation and rendering |
| [`voice.py`](../src/intents/voice.py) | Codex launch and voice shortcut |

## tests

| File | Responsibility |
| --- | --- |
| [`__init__.py`](../tests/__init__.py) | Test package marker |
| [`fixtures.py`](../tests/fixtures.py) | Simulated hands |
| [`test_background.py`](../tests/test_background.py) | Background tracking and camera recovery |
| [`test_continuity.py`](../tests/test_continuity.py) | Tracking gaps, shape changes and karaoke restarts |
| [`test_interactions.py`](../tests/test_interactions.py) | Gesture sequences, routing and stroke editing |
| [`test_optional_shazam.py`](../tests/test_optional_shazam.py) | Optional installation checks |
| [`test_pause.py`](../tests/test_pause.py) | Pause and resume transitions |
| [`test_studio.py`](../tests/test_studio.py) | Mode switches and simulated Mac commands |
| [`test_workspace.py`](../tests/test_workspace.py) | Startup, erasing, circle fitting and zoom |
| [`preview_demo.py`](../tests/preview_demo.py) | Preview during a simulated desktop switch |
| [`startup_demo.py`](../tests/startup_demo.py) | Tk and MediaPipe startup with a simulated camera |
| [`window_demo.py`](../tests/window_demo.py) | Six modes at two window sizes |

Run `.venv/bin/python -m unittest discover -v` from the project root. The three demos are separate visual checks.
