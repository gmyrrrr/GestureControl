"""Test the macOS preview with a simulated desktop switch and camera image."""

import tkinter as tk
from unittest.mock import Mock

import numpy as np

from src.controller import Controller
from src.preview import SpacePreview
from src.settings import load
from src.studio import Studio


def run():
    root = tk.Tk()
    ctrl = Controller(load(), Mock())
    Studio(root, ctrl)
    root.update()
    preview = SpacePreview(root, ctrl.cfg["window"])
    try:
        preview.locate()
        root.update()
        assert preview.home is not None
        assert (
            abs(
                preview.home.frame().size.width
                - preview.home.screen().visibleFrame().size.width
            )
            < 5
        )
        window = preview.home
        preview.home = Mock(wraps=window)
        preview.home.isOnActiveSpace.return_value = False
        image = np.zeros((540, 960, 3), np.uint8)
        frame = ctrl.step({}, image.shape, 1)
        preview.update(image, frame, ctrl)
        root.update()
        assert preview.panel.isVisible()
        assert preview.panel.ignoresMouseEvents()
        assert preview.video.image() is not None
        assert "Mouse" in preview.labels[0].stringValue()
        preview.return_home()
        preview.home.makeKeyAndOrderFront_.assert_called_once()
        preview.home.isOnActiveSpace.return_value = True
        preview.update(image, frame, ctrl)
        root.update()
        assert not preview.panel.isVisible()
    finally:
        preview.close()
        root.destroy()


if __name__ == "__main__":
    run()
