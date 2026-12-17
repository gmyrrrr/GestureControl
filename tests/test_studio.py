"""Test gestures, mode transitions and commands with a simulated Mac."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

import cv2
import numpy as np

from src.controller import Controller
from src.mac_actions import Mac
from src.settings import load
from tests.fixtures import hand


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.mac = Mock()
        self.ctrl = Controller(load(), self.mac)
        self.ctrl.select("2")
        self.image = np.zeros((200, 250, 3), np.uint8)

    def step(self, t, pose, pinch=False, x=100):
        hands = {} if not pose else {"Left": hand(pose, x, pinch)}
        return self.ctrl.step(hands, self.image.shape, t)

    def test_left_modes(self):
        for mode, rule in self.ctrl.cfg["modes"].items():
            left = hand(rule["pose"])
            if mode == "4":
                left[4] = left[5]
            self.ctrl.step({"Right": left}, self.image.shape, 0)
            self.ctrl.step({"Right": left}, self.image.shape, 0.8)
            self.assertEqual(self.ctrl.mode, mode)
            self.assertEqual(self.ctrl.armed, mode in "1340")
            self.ctrl.step({}, self.image.shape, 1)
        self.mac.click_at.assert_not_called()

    def test_two_pens_and_clear(self):
        for i in range(3):
            hands = {
                "Right": hand("1000", 40 + i, True),
                "Left": hand("1000", 180 + i, True),
            }
            self.ctrl.step(hands, self.image.shape, i * 0.1)
        d = self.ctrl.intent
        self.assertEqual(len(d.strokes), 2)
        image = d.render(self.image, True)
        self.assertFalse(image[50, 40].any())
        self.assertFalse(image[50, 180].any())
        self.assertTrue(image[50, 110].all())
        self.step(1, "1111", False, 50)
        self.step(1.3, "1111", False, 150)
        self.assertFalse(d.strokes)

    def test_shapes(self):
        d = self.ctrl.intent
        d.cfg["tracking"]["smoothing"] = 1
        for i in range(10):
            self.step(i * 0.05, "1000", True, 40 + 10 * i)
        self.step(1.2, "1000", True, 130)
        self.assertEqual(len(d.strokes[0][1]), 2)
        self.step(1.4, None)
        for i, t in enumerate(np.linspace(0, 2 * np.pi, 41)):
            p = hand("1000", 100, True)
            p[4, :2] = p[8, :2] = [100 + 35 * np.cos(t), 60 + 35 * np.sin(t)]
            self.ctrl.step({"Left": p}, self.image.shape, 2 + i * 0.03)
        self.ctrl.step({"Left": p}, self.image.shape, 4)
        self.assertEqual(len(d.strokes[-1][1]), 129)

    def test_desktop(self):
        self.ctrl.select("1")
        for t, x in [(0, 50), (0.6, 50), (0.7, 75), (0.8, 110)]:
            self.step(t, "1111", False, x)
        self.mac.desktop.assert_called_once()

    def test_drawing(self):
        d = self.ctrl.intent
        self.step(0, "1000", True)
        self.step(0.03, "1000", True)
        self.assertTrue(d.render(self.image).any())
        self.step(0.1, "1000", True, 140)
        self.step(0.2, "1100")
        self.assertEqual(len(d.strokes), 1)
        self.step(0.5, "1100")
        self.assertTrue(d.render(self.image, True)[50, 100].all())
        d.key("u", False, None, None)
        self.assertFalse(d.render(self.image, True)[50, 100].any())
        for t in (0.6, 1.2, 2):
            self.step(t, "1001")
        self.assertEqual(d.color, 1)
        d.key("+", False, None, None)
        self.assertEqual(d.settings["width"], 7)
        with TemporaryDirectory() as folder:
            name = d.key("s", False, Path(folder), self.image.shape)
            png = cv2.imread(str(Path(folder) / "drawings" / name))
            self.assertTrue((png[0, 0] == 255).all())
            self.assertFalse((png[50, 100] == 255).all())

    def test_mac_dispatch(self):
        mac = Mac()
        gui = Mock()
        mac.ready = Mock(return_value=gui)
        mac.move((230, 120))
        gui.position.assert_not_called()
        mac.click_at((220, 110))
        gui.click.assert_called_once_with(220, 110)
        mac.tabs(-1, self.ctrl.cfg["mouse"])
        gui.hotkey.assert_called_once_with("ctrl", "shift", "tab")
        import Quartz as Q

        with patch.object(Q, "CGEventPost") as post:
            mac.desktop(1)
            self.assertEqual(post.call_count, 4)
            event = post.call_args_list[1].args[1]
            self.assertEqual(
                Q.CGEventGetIntegerValueField(event, Q.kCGKeyboardEventKeycode), 124
            )
            self.assertTrue(Q.CGEventGetFlags(event) & Q.kCGEventFlagMaskControl)

    def test_no_accidental_clear(self):
        self.step(0, "1000", True)
        self.step(0.03, "1000", True)
        for t, x in [(1, 50), (1.5, 90), (2, 150)]:
            self.step(t, "1111", False, x)
        self.assertEqual(len(self.ctrl.intent.strokes), 1)

    def test_optional_thumb_click(self):
        self.ctrl.cfg["mouse"]["thumb_enabled"] = True
        self.ctrl.select("1")
        gui = self.mac.ready.return_value
        gui.size.return_value = (1000, 500)
        gui.position.return_value = (400, 300)
        p = hand("1000")
        p[4] = p[5]
        self.ctrl.step({"Left": p}, self.image.shape, 0)
        self.ctrl.step({"Left": p}, self.image.shape, 0.04)
        self.mac.move.assert_not_called()
        p[:, 0] += 10
        self.ctrl.step({"Left": p}, self.image.shape, 0.06)
        self.mac.move.assert_called_once_with((458, 300))
        self.ctrl.step({"Left": p}, self.image.shape, 0.08)
        self.assertEqual(self.mac.move.call_count, 1)
        p[4, 0] += 25
        for t in (0.1, 0.2):
            self.ctrl.step({"Left": p}, self.image.shape, t)
        self.mac.click_at.assert_called_once_with((400, 300))
        self.assertEqual(self.mac.move.call_count, 1)
        self.step(0.3, "1100")
        self.step(0.5, "1100", False, 190)
        self.mac.tabs.assert_called_once()
        self.step(3, None)
        self.assertTrue(self.ctrl.armed)

    def test_acceleration_and_recenter(self):
        self.ctrl.select("1")
        gui = self.mac.ready.return_value
        gui.size.return_value = (1000, 500)
        gui.position.return_value = (400, 300)
        for t, x in [(0, 100), (0.04, 180), (0.08, 180)]:
            self.step(t, "1000", False, x)
        self.assertEqual(self.mac.move.call_count, 2)
        self.assertGreater(self.mac.move.call_args.args[0][0], 400)
        self.assertTrue(self.ctrl.intent.render(self.image).any())
        self.step(0.1, "0000")
        self.step(0.2, "1000", False, 150)
        self.assertEqual(self.mac.move.call_count, 2)

    def test_short_clear_and_undo(self):
        self.step(0, "1000", True)
        self.step(0.03, "1000", True)
        self.step(0.2, "1111", False, 50)
        self.step(0.5, "1110", False, 95)
        self.assertFalse(self.ctrl.intent.strokes)
        self.ctrl.key("u", self.image.shape)
        self.assertEqual(len(self.ctrl.intent.strokes), 1)

    def test_vertical_scroll_only(self):
        self.ctrl.select("1")
        for i, dy in enumerate((0, 0, 0, 0, 0, 50, 100, 100)):
            p = hand("1100", 90 + i * 2)
            p[:, 1] += dy
            self.ctrl.step({"Left": p}, self.image.shape, i * 0.1)
        self.assertEqual(
            [call.args[0] for call in self.mac.scroll.call_args_list], [-1, 1]
        )
        self.mac.tabs.assert_not_called()
        self.mac.desktop.assert_not_called()

    def test_swipe_isolation(self):
        self.ctrl.select("1")
        for i, (pose, x) in enumerate(
            [("1111", 30), ("1111", 100), ("1100", 150), ("1100", 80)]
        ):
            self.step(i * 0.1, pose, False, x)
        self.mac.desktop.assert_called_once()
        self.mac.tabs.assert_called_once()
        self.mac.scroll.assert_not_called()

    def test_voice_and_shazam(self):
        self.ctrl.select("0")
        self.mac.open_codex.assert_called_once()
        for t in (0, 1, 2):
            self.step(t, "1111")
        self.mac.voice.assert_called_once()
        self.ctrl.select("4")
        for t in (3, 4, 5):
            self.step(t, "1001")
        self.step(6, "0000")
        for t in (7, 8):
            self.step(t, "1001")
        self.assertEqual(self.mac.shazam.call_count, 2)
        mac = Mac()
        mac.proc = Mock()
        mac.proc.poll.return_value = None
        mac.shazam({})
        mac.proc.terminate.assert_called_once()

    def test_pinch_with_extended_fingers(self):
        p = hand("1111", pinch=True)
        p[4, 2] = 40
        for t in (0, 0.04):
            self.ctrl.step({"Left": p}, self.image.shape, t)
        self.assertFalse(self.ctrl.intent.strokes)
        p[4, 2] = 2
        self.ctrl.step({"Left": p}, self.image.shape, 0.1)
        self.assertFalse(self.ctrl.intent.strokes)
        self.ctrl.step({"Left": p}, self.image.shape, 0.14)
        self.assertFalse(self.ctrl.intent.render(self.image, True)[50, 100].any())

    def test_volume(self):
        self.ctrl.select("3")
        self.step(0, "1000")
        self.mac.volume.assert_called_once()
        self.mac.volume.return_value = 76
        self.step(0.6, "1000", True)
        self.assertEqual(self.ctrl.intent.actual, 76)
        self.ctrl.select("1")
        self.assertTrue(self.ctrl.armed)

    def test_cube(self):
        self.ctrl.select("5")
        self.ctrl.step(
            {"Right": hand("1110"), "Left": hand("1110", 180)}, self.image.shape, 0
        )
        self.assertTrue(self.ctrl.intent.render(self.image).any())
        self.assertIsNone(self.ctrl.candidate)
