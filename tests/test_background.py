"""Vérifie le suivi sans affichage et la reprise après perte de la caméra."""

import unittest
from queue import Queue
from threading import Event
from unittest.mock import Mock, patch

import numpy as np

from src.capture import capture
from src.controller import Controller
from src.settings import load
from tests.fixtures import hand


class BackgroundTests(unittest.TestCase):
    @patch("src.capture.Tracker")
    @patch("src.capture.cv2.VideoCapture")
    def test_camera_recovery_without_window(self, camera, tracker):
        ctrl = Controller(load(), Mock())
        ctrl.cfg["camera"].update(read_failures=1, retry_seconds=0)
        ctrl.select("1")
        frames, done = Queue(1), Event()
        image = np.zeros((200, 250, 3), np.uint8)
        camera.return_value.read.side_effect = [
            (False, None),
            (True, image),
            (True, image),
        ]

        def detect(_):
            if tracker.return_value.detect.call_count == 1:
                return {"Left": hand("1111", 50)}
            done.set()
            return {"Left": hand("1111", 130)}

        tracker.return_value.detect.side_effect = detect
        with self.assertLogs(level="ERROR"):
            capture(ctrl, frames, Queue(), done)
        self.assertEqual(camera.call_count, 2)
        self.assertEqual(camera.return_value.release.call_count, 2)
        ctrl.mac.desktop.assert_called_once()
        self.assertEqual(frames.qsize(), 1)

    def test_swipe_back_while_window_hidden(self):
        from src.capture import process

        ctrl = Controller(load(), Mock())
        ctrl.select("1")
        for t, x in ((0, 30), (0.2, 110), (1.3, 110), (1.5, 30)):
            process(
                ctrl,
                np.zeros((200, 250, 3), np.uint8),
                {"Left": hand("1111", x)},
                t,
                Queue(),
            )
        first, second = ctrl.mac.desktop.call_args_list
        self.assertLess(first.args[0], 0)
        self.assertGreater(second.args[0], 0)
