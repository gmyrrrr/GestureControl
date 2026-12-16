"""Gesture Studio. Tracking and actions run independently of window refresh."""
from copy import copy
import logging
from queue import Queue, Empty
from threading import Event, Thread
import time
import tkinter as tk

import cv2
from controller import Controller, ROOT, load
from hand_tracking import Tracker, skeleton
from mac_actions import Mac
from studio import Studio


def publish(frames, item):
    # Never wait for an occluded or minimized window.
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
    for hand in hands.values():
        skeleton(output, hand)
    # Tk gets the mode and metadata corresponding to this particular image.
    snapshot = copy(ctrl)
    snapshot.intents = {ctrl.mode: copy(ctrl.intent)}
    return output, frame, snapshot


def capture(ctrl, frames, keys, done):
    import objc
    camera = ctrl.cfg['camera']
    while not done.is_set():
        cap = tracker = None
        try:
            cap = cv2.VideoCapture(camera['index'])
            if not cap.isOpened():
                raise RuntimeError('Caméra inaccessible · vérifier les autorisations macOS')
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, camera['width'])
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, camera['height'])
            tracker = Tracker(ROOT, camera['confidence'])
            failures = 0
            previous, fps = time.monotonic(), 0.
            while not done.is_set():
                ok, image = cap.read()
                if not ok or image is None:
                    failures += 1
                    if failures >= camera['read_failures']:
                        raise RuntimeError('Caméra interrompue')
                    done.wait(.04)
                    continue
                failures = 0
                image = cv2.flip(image, 1)
                hands = tracker.detect(image)
                now = time.monotonic()
                fps = .9*fps + .1/max(.001, now-previous)
                previous = now
                with objc.autorelease_pool():
                    try:
                        output, frame, state = process(ctrl, image, hands, now, keys)
                        publish(frames, (output, frame, state, fps))
                    except Exception as error:
                        logging.exception('Commande')
                        ctrl.stop()
                        ctrl.feedback = 'Erreur · ' + str(error)[:95]
                        publish(frames, error)
        except Exception as error:
            logging.exception('Capture')
            enabled = ctrl.armed
            ctrl.stop()
            ctrl.armed = enabled
            ctrl.feedback = 'Suivi réinitialisé'
            publish(frames, error)
        finally:
            if cap is not None:
                cap.release()
            if tracker is not None:
                tracker.close()
        done.wait(camera['retry_seconds'])


def main():
    from Foundation import NSProcessInfo, NSActivityUserInitiatedAllowingIdleSystemSleep
    logging.basicConfig(filename=ROOT/'gesture_feedback.log', level=logging.INFO,
                        format='%(asctime)s %(message)s')
    ctrl = Controller(load(), Mac())
    root = tk.Tk()
    view = Studio(root, ctrl)
    frames, keys, done = Queue(1), Queue(), Event()
    worker = Thread(target=capture, args=(ctrl, frames, keys, done), daemon=True)

    def key(event):
        char = event.char.lower()
        if event.keysym == 'Escape' or char == ctrl.cfg['keys']['quit']:
            done.set()
            root.destroy()
        elif char:
            keys.put(char)

    def tick():
        try:
            item = frames.get_nowait()
        except Empty:
            pass
        else:
            if isinstance(item, Exception):
                view.canvas.delete('all')
                view.canvas.create_text(32,64,anchor='nw',text=str(item),fill='white',width=640)
            else:
                image, frame, view.ctrl, fps = item
                view.show(image, frame, fps)
        finally:
            root.after(ctrl.cfg['window']['refresh_ms'], tick)

    root.bind('<KeyPress>', key)
    info = NSProcessInfo.processInfo()
    activity = info.beginActivityWithOptions_reason_(
        NSActivityUserInitiatedAllowingIdleSystemSleep, 'Suivi gestuel de la caméra')
    try:
        worker.start()
        root.after(1, tick)
        root.mainloop()
    finally:
        done.set()
        worker.join(timeout=2)
        info.endActivity_(activity)


if __name__ == '__main__':
    main()
