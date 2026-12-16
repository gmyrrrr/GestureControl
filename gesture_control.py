"""Gesture Studio entry point."""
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


def capture(camera, frames, done):
    cap = tracker = None
    try:
        cap = cv2.VideoCapture(camera['index'])
        if not cap.isOpened():
            raise RuntimeError('Caméra inaccessible · vérifier les autorisations macOS')
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, camera['width'])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, camera['height'])
        tracker = Tracker(ROOT, camera['confidence'])
        while not done.is_set():
            ok, image = cap.read()
            if not ok:
                raise RuntimeError('Caméra interrompue')
            image = cv2.flip(image, 1)
            item = image, tracker.detect(image)
            if frames.full():
                try:
                    frames.get_nowait()
                except Empty:
                    pass
            frames.put(item)
    except Exception as error:
        logging.exception('Capture')
        frames.put(error)
    finally:
        if cap is not None:
            cap.release()
        if tracker is not None:
            tracker.close()


def main():
    logging.basicConfig(filename=ROOT/'gesture_feedback.log', level=logging.INFO,
                        format='%(asctime)s %(message)s')
    ctrl = Controller(load(), Mac())
    root = tk.Tk()
    view = Studio(root, ctrl)
    frames, done = Queue(1), Event()
    worker = Thread(target=capture, args=(ctrl.cfg['camera'], frames, done), daemon=True)
    previous, fps, shape = time.monotonic(), 0., None

    def fail(error):
        logging.exception('Studio')
        ctrl.stop()
        ctrl.feedback = 'Erreur · ' + str(error)[:95]

    def key(event):
        char = event.char.lower()
        if event.keysym == 'Escape' or char == ctrl.cfg['keys']['quit']:
            root.destroy()
        elif char and shape:
            try:
                ctrl.key(char, shape)
            except Exception as error:
                fail(error)

    def tick():
        nonlocal previous, fps, shape
        try:
            item = frames.get_nowait()
        except Empty:
            pass
        else:
            if isinstance(item, Exception):
                ctrl.stop()
                view.canvas.delete('all')
                view.canvas.create_text(32,64,anchor='nw',text=str(item),fill='white',width=640)
                return
            image, hands = item
            shape = image.shape
            now = time.monotonic()
            fps = .9*fps + .1/max(.001, now-previous)
            previous = now
            try:
                frame = ctrl.step(hands, shape, now)
                image = ctrl.intent.render(image)
                for hand in hands.values():
                    skeleton(image, hand)
                ctrl.feedback = ctrl.mac.poll() or ctrl.feedback
                view.show(image, frame, fps)
            except Exception as error:
                fail(error)
        root.after(ctrl.cfg['window']['refresh_ms'], tick)

    root.bind('<KeyPress>', key)
    worker.start()
    root.after(1, tick)
    try:
        root.mainloop()
    finally:
        done.set()
        worker.join(timeout=2)


if __name__ == '__main__':
    main()
