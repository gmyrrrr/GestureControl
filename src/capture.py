"""Process camera frames and deliver the latest result without waiting for the UI."""

import logging
import time
from copy import copy
from queue import Empty

import cv2

from .continuity import HandHistory
from .hand_tracking import Tracker, skeleton
from .paths import MODELS

logger = logging.getLogger(__name__)


def publish(frames, item):
    # Keep capturing even when the window is hidden or minimized.
    try:
        frames.get_nowait()
    except Empty:
        pass
    frames.put_nowait(item)


def process(ctrl, image, hands, now, keys):
    while not keys.empty():
        ctrl.key(keys.get_nowait(), image.shape)
    frame = ctrl.step(hands, image.shape, now)
    ctrl.feedback = ctrl.mac.poll() or ctrl.feedback
    output = ctrl.intent.render(image)
    frame.camera = image
    for hand in hands.values():
        skeleton(output, hand)
        if image is not output:
            skeleton(image, hand)
    # Send the mode and indicators that belong to this frame.
    snapshot = copy(ctrl)
    snapshot.toggle = copy(ctrl.toggle)
    snapshot.clap = copy(ctrl.clap)
    snapshot.intents = {ctrl.mode: copy(ctrl.intent)}
    return output, frame, snapshot


def capture(ctrl, frames, keys, done):
    import objc

    camera = ctrl.cfg["camera"]
    while not done.is_set():
        cap = tracker = None
        try:
            cap = cv2.VideoCapture(camera["index"])
            if not cap.isOpened():
                raise RuntimeError(
                    "Camera unavailable · check macOS camera permissions"
                )
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, camera["width"])
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, camera["height"])
            MODELS.mkdir(exist_ok=True)
            history = HandHistory()
            tracker = Tracker(MODELS, camera["confidence"])
            failures = 0
            previous, fps = time.monotonic(), 0.0
            while not done.is_set():
                ok, image = cap.read()
                if not ok or image is None:
                    failures += 1
                    if failures >= camera["read_failures"]:
                        raise RuntimeError("Camera feed interrupted")
                    done.wait(0.04)
                    continue
                failures = 0
                image = cv2.flip(image, 1)
                hands = tracker.detect(image)
                now = time.monotonic()
                hands = history.assign(hands, now, ctrl.cfg["tracking"])
                fps = 0.9 * fps + 0.1 / max(0.001, now - previous)
                previous = now
                with objc.autorelease_pool():
                    try:
                        output, frame, state = process(ctrl, image, hands, now, keys)
                        publish(frames, (output, frame, state, fps))
                    except Exception as error:
                        logger.exception("Command")
                        ctrl.stop()
                        ctrl.feedback = "Error · " + str(error)[:95]
                        publish(frames, error)
        except Exception as error:
            logger.exception("Capture")
            enabled = ctrl.armed
            ctrl.stop()
            ctrl.armed = enabled
            ctrl.feedback = "Tracking reset"
            publish(frames, error)
        finally:
            if cap is not None:
                cap.release()
            if tracker is not None:
                tracker.close()
        done.wait(camera["retry_seconds"])
