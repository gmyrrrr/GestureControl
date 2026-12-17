"""Teste le démarrage de Tk et MediaPipe avec une caméra simulée."""

import time
import tkinter as tk
from unittest.mock import patch

import numpy as np

from src import app, capture


def run():
    root = tk.Tk()
    observed = []
    original = app.Studio.show

    def display(view, image, frame, fps):
        original(view, image, frame, fps)
        observed.append(frame.now)
        if len(observed) == 3:
            root.after_idle(root.destroy)

    def read():
        time.sleep(0.03)
        return True, np.zeros((540, 960, 3), np.uint8)

    root.after(20000, root.destroy)
    with (
        patch.object(app.tk, "Tk", return_value=root),
        patch.object(app.Studio, "show", display),
        patch.object(capture.cv2, "VideoCapture") as camera,
        patch.object(app, "Mac"),
    ):
        camera.return_value.read.side_effect = read
        app.main()
        assert len(observed) >= 3, "No live preview"
        camera.return_value.release.assert_called_once()


if __name__ == "__main__":
    run()
