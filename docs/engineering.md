# From camera pixels to a Mac command

Start with a question you can answer by running the program. Why can the app see two fingers while the page stays still? Follow the data through the stages below. Each stage has a different failure mode.

## 1. Finding the hand

[Tracker](../src/hand_tracking.py) uses MediaPipe's pretrained Hand Landmarker. The model is downloaded on first launch and inference runs locally. It provides a handedness estimate and 21 landmarks per hand. The project uses this model and has no custom hand detector training pipeline.

Draw a triangle between the wrist (0), middle knuckle (9) and index tip (8). The first edge gives a rough palm scale. Dividing thumb-to-index distance by palm scale makes the pinch threshold usable at different camera distances. A 12 px gap with a 60 px palm and a 24 px gap with a 120 px palm both give 0.2. Turning edge-on can distort this estimate.

[HandHistory](../src/continuity.py) compares possible left/right assignments by motion cost plus a penalty for changing the model label. With two hands there are only two complete assignments. A brief label flip costs less to correct than a huge jump across the image. Crossing hands can still confuse this method. A missing hand produces no estimated pointer command.

## 2. Turning geometry into a gesture

In [finger_pose](../src/hand_tracking.py), two vectors point from a finger joint toward the knuckle and tip. Their normalized dot product is the cosine of the angle. A straight finger gives nearly −1. The reach check rejects a folded fingertip near the wrist. Read the four bits in index, middle, ring and pinky order. The thumb is measured separately.

[Controller.step](../src/controller.py) applies the camera handedness convention, recognizes global gestures, checks navigation and passes matching bindings to one active mode. The navigation state machine waits for a sustained choice and locks it until release. This prevents one held pose from selecting the same mode every frame. [PauseGesture](../src/pause.py) runs before clap detection. READY accepts a new pinky pose. HOLDING measures its duration. WAIT_RELEASE blocks commands while the fingers unfold, including after resume. A short tracking loss cannot rearm the toggle. See [the transition tests](../tests/test_pause.py).

The controller clears navigation, clicks, clap history and pinch state on each toggle. Each mode owns its reset method. Mouse drops its reference position so the next index observation establishes a fresh origin. Drawing ends active pens and rotation but retains completed strokes. The 3D view retains its object. Reset never calls a mode’s entry action, which could otherwise reopen another application. Tracking must keep running to recognize resume.

[Clap](../src/gestures.py) stores recent open-hand positions. Both palms must move inward quickly. Contact can be directly visible or inferred from a brief dropout just after convergence. Separation confirms the motion. A fast 3D zoom can produce exactly this motion. The 3D mode sets `double_clap` to keep zoom active and require two complete cycles within `clap.repeat_window`. A camera cannot establish physical contact. A fast imitation can quit the app, and a clap entirely between frames can be missed.

## 3. Dispatching and debugging a scroll

[Mouse](../src/intents/mouse.py) averages the two fingertip heights. On a 540 px image, y = 135 gives an offset of −0.25 from center. Removing the 0.11 dead zone leaves 0.14. Dividing by the usable range of 0.39 gives about 36% speed depth. Linear interpolation between 380 and 95 ms requests a step about every 278 ms, subject to frame timing. A brief initial delay lets a horizontal swipe win.

1. If the display never shows 1100, inspect the skeleton and finger angles.
2. If it shows 1100, hold above the center band. Check the pause and Accessibility indicators.
3. If you see “Scroll sent”, [Mac.scroll](../src/mac_actions.py) posted a Quartz pixel event at the pointer. Try a long document with the pointer inside its content. The OS call does not report whether that view scrolled.

[Capture](../src/capture.py) runs outside the Tk event loop. Its one-slot queue replaces stale display frames so a slow UI cannot build a backlog. Recognition runs before publication. A slow system action on the capture thread can still delay the next observation. [The app](../src/app.py) checks a persistent quit flag so replacing one display frame cannot lose an exit request.

## 4. Editing geometry

[Drawing](../src/intents/drawing.py) uses separate start and release thresholds. This hysteresis prevents noisy measurements around a single threshold from repeatedly dropping the pen. After a stationary hold, [snap](../src/intents/shapes.py) tests the maximum perpendicular distance to the endpoint line. For circles, it solves x² + y² = 2ax + 2by + k by least squares, then checks radial error, closure and angular coverage. A short arc can fit a circle perfectly and still fail the coverage test.

The first pinch translates a fitted line. The vector from that pinch to the second pinch defines an angle via atan2. The first sample establishes a reference, avoiding a jump. Each angular change rotates the floating-point endpoints around their midpoint. Rounding only for display keeps repeated rotations from shrinking the segment. A short vector gives an unstable angle, so close pinches reset the reference.

In [3D mode](../src/intents/cube.py), inspect the rotation matrices in project(). Try setting one angle at a time to zero and predict which edges will move. The object is a set of vertices and edges. Two tracked points control its apparent pose and scale.

## 5. Evidence for a portfolio

Run `.venv/bin/python -m unittest discover`. Read [the interaction tests](../tests/test_interactions.py) as timestamped experiments. The native scroll test creates a real event and intercepts posting. It proves the signed pixel delta and target coordinates. It cannot establish webcam accuracy or app response.

For a live evaluation, save your drawing first. Try ten scroll starts in each direction and ten claps across two lighting conditions. Record successes, misses, unintended actions during normal typing and delay from pose to visible feedback. Report the hardware, sample size and limitations. Describe your design decisions, user testing and AI-assisted implementation accurately. Only claim measurements you actually collected.

A useful first ML experiment is a small temporal classifier on landmark sequences. Record consented examples of claps, zooms, crossing hands and idle motion. Preserve relative palm displacement when normalizing. Split by session or person before cutting sequences into windows. Compare against the current rules on the same held-out recordings using recall, false exits per hour and latency. Run predictions in observation mode before connecting them to quit.
