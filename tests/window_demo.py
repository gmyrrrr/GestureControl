"""Check that all six modes fit the window at two different sizes."""

import tkinter as tk
from unittest.mock import Mock

import numpy as np

from src.controller import Controller, State
from src.settings import load
from src.studio import Studio

root = tk.Tk()
ctrl = Controller(load(), Mock())
ctrl.mac.open_codex.return_value = "Codex opened"
send = Mock()
view = Studio(root, ctrl, send)
image = np.zeros((540, 960, 3), np.uint8)
for size in ("800x540", "1100x700"):
    root.geometry(size)
    root.update()
    for mode in ctrl.intents:
        ctrl.select(mode)
        frame = ctrl.step({}, image.shape, 0)
        if mode == "3":
            ctrl.intent.target = ctrl.intent.actual = 100
        for state in (State.ACTIVE, State.SELECTING):
            ctrl.state = state
            view.show(ctrl.intent.render(image.copy()), frame, 30)
            root.update()
            assert bool(view.retry.winfo_ismapped()) == (mode == "4")
            if mode == "4":
                view.retry.invoke()
                send.assert_called_with(ctrl.cfg["keys"]["retry"])
            for item in view.canvas.find_all():
                if view.canvas.type(item) == "text":
                    a, b, x, y = view.canvas.bbox(item)
                    assert (
                        x <= view.canvas.winfo_width()
                        and y <= view.canvas.winfo_height()
                    ), view.canvas.itemcget(item, "text")
ctrl.mac.can_control.return_value = False
ctrl.select("1")
frame = ctrl.step({}, image.shape, 1)
view.show(image, frame, 30)
root.update()
assert view.access.winfo_ismapped()
ctrl.mac.can_control.return_value = True
frame = ctrl.step({}, image.shape, 2)
view.show(image, frame, 30)
root.update()
assert not view.access.winfo_ismapped()
ctrl.mac.shazam_available.return_value = False
ctrl.key("r", image.shape)
ctrl.key("4", image.shape)
frame = ctrl.step({}, image.shape, 3)
view.show(image, frame, 30)
root.update()
assert not view.retry.winfo_ismapped()
assert any(
    "Not installed" in view.canvas.itemcget(item, "text")
    for item in view.canvas.find_all()
    if view.canvas.type(item) == "text"
)
root.destroy()
