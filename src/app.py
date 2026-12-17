"""Create the window, forward key events and manage the tracking thread."""

import logging
import tkinter as tk
from queue import Empty, Queue
from threading import Event, Thread

from .capture import capture
from .controller import Controller
from .mac_actions import Mac
from .paths import LOG
from .preview import SpacePreview
from .settings import load
from .studio import Studio


def main():
    from Foundation import NSActivityUserInitiatedAllowingIdleSystemSleep, NSProcessInfo

    LOG.parent.mkdir(exist_ok=True)
    logging.basicConfig(
        filename=LOG, level=logging.INFO, format="%(asctime)s %(message)s"
    )
    ctrl = Controller(load(), Mac())
    root = tk.Tk()
    frames, keys, done = Queue(1), Queue(), Event()
    view = Studio(root, ctrl, keys.put)
    preview = SpacePreview(root, ctrl.cfg["window"])
    worker = Thread(target=capture, args=(ctrl, frames, keys, done), daemon=True)

    def key(event):
        char = event.char.lower()
        if event.keysym == "Escape" or char == ctrl.cfg["keys"]["quit"]:
            done.set()
            root.destroy()
        elif char:
            keys.put(char)

    handled_home = 0

    def tick():
        nonlocal handled_home
        try:
            item = frames.get_nowait()
        except Empty:
            pass
        else:
            if isinstance(item, Exception):
                preview.hide()
                view.canvas.delete("all")
                view.canvas.create_text(
                    32, 64, anchor="nw", text=str(item), fill="white", width=640
                )
            else:
                image, frame, view.ctrl, fps = item
                if view.ctrl.quit_requested:
                    done.set()
                    root.destroy()
                    return
                if view.ctrl.home_request != handled_home:
                    handled_home = view.ctrl.home_request
                    preview.return_home()
                previous = preview.away
                preview.update(image, frame, view.ctrl)
                if previous != preview.away:
                    keys.put("workspace:away" if preview.away else "workspace:home")
                if not preview.away or not preview.cfg["preview"]:
                    view.show(image, frame, fps)
        finally:
            if not done.is_set():
                root.after(ctrl.cfg["window"]["refresh_ms"], tick)

    root.bind("<KeyPress>", key)
    info = NSProcessInfo.processInfo()
    activity = info.beginActivityWithOptions_reason_(
        NSActivityUserInitiatedAllowingIdleSystemSleep, "Camera gesture tracking"
    )
    try:
        root.after_idle(preview.locate)
        if ctrl.access_pending:
            root.after_idle(ctrl.mac.request_control)
        worker.start()
        root.after(1, tick)
        root.mainloop()
    finally:
        done.set()
        preview.close()
        worker.join(timeout=2)
        info.endActivity_(activity)
