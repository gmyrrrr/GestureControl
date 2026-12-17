# Gesture and keyboard guide

Gesture Studio starts in **mode 1, Mouse and desktops**, with the window maximized. On the desktop containing Gesture Studio, switch modes by showing only your left hand and holding the gesture for 0.65 seconds without pinching. The selected mode takes effect immediately.

| Key | Mode | Left-hand gesture |
|---|---|---|
| 1 | Mouse and desktops | Index finger |
| 2 | Drawing | Index and middle fingers |
| 3 | Volume | Index, middle and ring fingers |
| 4 | Shazam | Four fingers, thumb tucked in |
| 5 | 3D Cube | All five fingers spread or a closed fist |
| 0 | Codex | Index and little fingers |

The panel labels the left hand **L** and the right hand **R**. The default [settings](../config/gestures.json) use `navigation.swap_hands` to compensate for the camera's mirrored view. If the hands are reversed, change that setting to `false` and press **R**.

Use your right hand for actions. Moving it out of view stops commands and keeps the current mode selected. After a macOS permission error, correct the permissions and select the mode again. PyAutoGUI's corner fail-safe stays enabled.

Tracking uses recent palm positions to correct brief hand label changes. When tracking drops, movement pauses and the app retains the hand position for up to 0.20 seconds. Keep your hands apart and turn your palm toward the camera if a finger disappears. The pointer stays still while the hand is missing.

## Pause and resume

Hold up only your **right pinky** for 0.65 seconds. Look for **PAUSED** in the main window or preview. Lower it visibly for 0.18 seconds, then repeat the hold to resume. When **RESUMING** appears, switch to your normal pose and keep it steady for 0.18 seconds. The pointer starts from this new position. If you remove your hand entirely, allow 0.65 seconds out of view. **P** also toggles pause with the window focused. Tracking stays live. Mode selection, clicks, scrolling, drawing and clap-to-quit are ignored while paused. Existing external apps continue running. A pause ends an active stroke and preserves the canvas.

## Quit from any active mode

**In 3D mode, clap twice.** Separate your hands after each clap. Complete the second clap within 1.15 seconds of the first. A single fast zoom may show **Clap again to quit**. Keep working and the message will expire.

**In all other modes, clap once and separate your hands immediately.** Start with both open hands apart at the same height, bring both palms together within 0.46 seconds, then separate them within 0.55 seconds. Look for **Separate hands to quit**. The tracker tolerates fingers curling during the approach and a brief loss of a hand after both palms converge. If it misses, start wider and keep both wrists visible before and after contact. The app looks for motion and uses no microphone for this gesture. Quitting discards unsaved drawings. Press **S** in Drawing first to keep a PNG. Set `clap.enabled` to `false` to disable this gesture.

## Mouse and desktops

If you see **Mouse blocked**, click **Open Accessibility Settings**. In **Privacy & Security → Accessibility**, enable the trusted launcher identified by the macOS prompt. Running through Shortcuts may require separate approval from running in Terminal. Documents and Camera permissions do not grant mouse control. Gesture Studio checks again automatically. If macOS still reports blocked access, quit and reopen the app using the same launcher.

**Move the pointer.** Raise your index finger with your thumb tucked in. The ring centers on your starting position. Tracking combines finger and palm movement to soften small rotations. Inside the green ring, holding still stops the pointer. Outside the ring, the indicator turns orange and the pointer keeps moving. Move farther out to accelerate. To recenter, close your right fist for a quarter of a second and raise your index finger again.

**Click.** Aim with your right index finger. Close your left fist for at least 0.07 seconds. The pointer pauses and clicks once at its current position. Open your left hand before the next click. On the controller desktop, keep your right hand visible while clicking because a left fist alone selects 3D. On other desktops the left fist works alone. The old thumb click is optional via `mouse.thumb_enabled` and starts disabled.

**Scroll.** Put the pointer over a scrollable page. Raise your right index and middle fingers together. Check for **R 1100**. Your thumb can rest naturally. Their position in the camera frame determines the direction and speed.

| Fingertip position | Result |
|---|---|
| Above the center band | Scroll down the page |
| Inside the central 22% of the frame | Stop scrolling |
| Below the center band | Scroll up the page |

Stay near the center band to read slowly or move toward the edge to speed up. Scrolling starts after 0.19 seconds. Each step requests 36 pixels through Quartz. **Scroll sent** confirms dispatch only. Adjust `mouse.scroll_pixels` to change the distance. The delay between steps ranges from 0.38 seconds near the center to 0.095 seconds at the edge.

**Switch tabs.** Start near the center and swipe horizontally with two fingers. After the swipe cooldown, keep both fingers raised above or below center to scroll again.

**Switch desktops.** Swipe horizontally with an open palm. Swipe right for the desktop on the left and left for the desktop on the right. Cover at least 8% of the frame width within 0.65 seconds. The yellow bar shows progress. Wait 0.85 seconds between swipes.

**Return to Gesture Studio.** In mouse mode, open your right hand, close it, reopen it and close it again. Leave 0.2 to 0.95 seconds between closures. The app asks macOS to bring its main window forward.

On other desktops, Gesture Studio stays in Mouse and desktops mode. Left-hand mode selection is disabled until you return. A camera preview in the upper-right corner shows detected fingers, the current action and feedback. Clicks pass through it. When you return to Gesture Studio's desktop, the preview disappears and the main window expands to the available screen area. To disable the preview, set `window.preview` to `false` and restart.

If the bar fills but the desktop stays the same, check that a desktop exists in that direction. Try **Control + Left Arrow** or **Control + Right Arrow** on the keyboard. Check Mission Control shortcuts in macOS Keyboard settings and grant the Python launcher Accessibility access. Select mode 1 again after making changes.

## Drawing

Drawing starts with black ink on white. Pinch the thumb and index finger of either or both hands in front of your palms. Keep the fingertips visible. Drawing starts after two consecutive frames and includes the first point. Depth estimation helps reject fingers that only overlap in the camera image.

- **Lift the pen** by separating your fingers before moving across the page. A stroke can resume if a hidden fingertip reappears nearby within 0.32 seconds.
- **Straighten a line or smooth a circle** by holding the pinch still for 0.48 seconds at the end of the stroke, then keeping the pinch closed to edit. For a circle, complete at least 82% of a turn and finish near the starting point.
- **Move a fitted line** by moving the pinched hand. Both endpoints move together. To rotate it, keep pinching and pinch with the other hand. Move that second hand in an arc around the first. Release the second pinch to keep the angle, then release the drawing hand to finish.
- **Resize a fitted circle** by moving toward its center to shrink it or away to enlarge it. The center stays fixed. Release to finish. One undo removes the entire stroke, including its edits.
- **Erase** by holding up your right index and middle fingers for 0.18 seconds. Spread your left thumb and index finger to enlarge the eraser or bring them together to shrink it. The diameter ranges from 12 to 155 pixels and stays set when you remove your left hand. The left hand cannot draw while adjusting the eraser. Release the pinch before drawing again. Press **U** once to undo the entire eraser pass.
- **Change color** by raising your right index and little fingers for 0.45 seconds. Release before repeating.
- **Clear the canvas** by swiping your open right palm horizontally across 16% of the frame in under 0.48 seconds. Press **U** to restore the drawing.

## Volume

Fold your middle, ring and little fingers. Vary the distance between your thumb and index finger. The green gauge shows the target and the yellow gauge shows the last volume reading from macOS. Press **T** to refresh the reading.

## Shazam

This optional mode requires [Karaoke Live](https://github.com/gmyrrrr/Shazam). Follow the [installation steps](../README.md#optional-music-recognition). At startup and on **R**, Gesture Studio checks the script and executable. For the standard virtual environment it also looks for ShazamIO and sounddevice. Custom launchers manage their own dependencies. If the mode shows **Not installed**, key **4** and its selection gesture leave the current mode unchanged.

- **Start or stop** by raising your right index and little fingers for 0.55 seconds or pressing **K**. Release before repeating.
- **Restart recognition** by showing your open right palm for 0.7 seconds, pressing **J** or clicking **Restart recognition**. This restarts the process launched by Gesture Studio and resets the song and timing offset. If that process is stopped, the command starts it. Separately launched instances are unaffected.
- The **Reset** button in Karaoke Live only resets the lyrics timing offset.

The external script uses the microphone and online music recognition and lyrics services. When launched from Gesture Studio, it records five seconds of audio and waits three seconds between attempts. Network response time adds to the delay. If recognition misses songs, set `shazam.sample_seconds` to 8, press **R** and restart recognition.

## 3D Cube

Show all five fingers of your left hand with your thumb extended. If this selects Shazam, hold up your closed left fist alone for 0.65 seconds or press **5**.

Move, spread and tilt both index fingers to manipulate the shape. Zoom follows the distance between your fingers. Press **+** or **−** to multiply or divide the zoom by 1.25 with no preset upper limit. Zoom out if the shape extends beyond the frame.

Pinch your right thumb and index finger, release and pinch again. Allow 0.16 to 0.72 seconds between pinches. Pressing **N** has the same effect. Shapes cycle through **cube → pyramid → octahedron → cube**.

## Codex

Selecting Codex opens the project with `codex app`. Wait for the project to open in the foreground, then show your right palm for 0.8 seconds to send **Control + Shift + V**. This requires voice chat in Codex, microphone access for Codex and Accessibility access for the Python launcher. Gesture Studio does not record audio itself. Codex determines which conversation opens.

## Keyboard shortcuts

These shortcuts work while the Gesture Studio window has focus.

| Keys | Action |
|---|---|
| **0–5** | Select a mode |
| **T** | Read output volume or test the active mouse |
| **K** / **J** | Toggle Shazam / restart recognition |
| **N** | Cycle through 3D shapes |
| **R** | Reload settings |
| **P** | Pause or resume controls |
| **Q** or **Esc** | Quit |
| **6–9** | Select a drawing color |
| **+** / **−** | Adjust pen width or 3D zoom |
| **U** / **C** | Undo / clear the canvas |
| **B** | Switch between white and camera backgrounds |
| **S** | Export a PNG to `drawings/` without the camera image |

Tracking continues when the window is hidden or on another desktop while the app is running and the Mac is awake. The app automatically retries an interrupted camera connection.
