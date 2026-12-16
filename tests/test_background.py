from queue import Queue
from threading import Event
import unittest
from unittest.mock import Mock, patch

import numpy as np

from controller import Controller, load
from gesture_control import capture
from tests.test_studio import hand


class BackgroundTests(unittest.TestCase):
    @patch('gesture_control.Tracker')
    @patch('gesture_control.cv2.VideoCapture')
    def test_camera_recovery_without_window(self, camera, tracker):
        ctrl = Controller(load(), Mock())
        ctrl.cfg['camera'].update(read_failures=1, retry_seconds=0)
        ctrl.select('3')
        frames, done = Queue(1), Event()
        image = np.zeros((200,250,3), np.uint8)
        camera.return_value.read.side_effect = [(False,None),(True,image),(True,image)]
        def detect(_):
            if tracker.return_value.detect.call_count == 1:
                return {'Right': hand('1111',50)}
            done.set()
            return {'Right': hand('1111',130)}
        tracker.return_value.detect.side_effect = detect
        with self.assertLogs(level='ERROR'):
            capture(ctrl, frames, Queue(), done)
        self.assertEqual(camera.call_count, 2)
        self.assertEqual(camera.return_value.release.call_count, 2)
        ctrl.mac.desktop.assert_called_once()
        self.assertEqual(frames.qsize(), 1)

    def test_swipe_back_while_window_hidden(self):
        from gesture_control import process
        ctrl = Controller(load(), Mock())
        ctrl.select('3')
        for t,x in ((0,30),(.2,110),(1.3,110),(1.5,30)):
            process(ctrl, np.zeros((200,250,3), np.uint8),
                    {'Right': hand('1111',x)}, t, Queue())
        first, second = ctrl.mac.desktop.call_args_list
        self.assertGreater(first.args[0],0)
        self.assertLess(second.args[0],0)
