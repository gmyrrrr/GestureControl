"""Scénarios de suivi instable, changements de forme et relance de Shazam."""

import unittest
from unittest.mock import Mock, patch

import numpy as np

from src.continuity import HandHistory
from src.controller import Controller
from src.mac_actions import Mac
from src.settings import load
from tests.fixtures import hand


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        self.mac = Mock()
        self.ctrl = Controller(load(), self.mac)
        self.ctrl.select("2")
        self.shape = (400, 640, 3)

    def show(self, t, pose, x=150, pinched=False):
        hands = {"Left": hand(pose, x, pinched)} if pose else {}
        self.ctrl.step(hands, self.shape, t)

    def test_label_flip_and_timeout(self):
        history = HandHistory()
        cfg = self.ctrl.cfg["tracking"]
        history.assign({"Left": hand("1000")}, 0, cfg)
        self.assertIn("Left", history.assign({"Right": hand("1000", 105)}, 0.07, cfg))
        self.assertEqual(history.assign({}, 0.1, cfg), {})
        self.assertIn("Right", history.assign({"Right": hand("1000", 105)}, 0.5, cfg))

    def test_pause_does_not_jump(self):
        self.ctrl.select("1")
        gui = self.mac.ready.return_value
        gui.position.return_value = (400, 200)
        gui.size.return_value = (1000, 500)
        self.show(0, "1000")
        self.show(0.04, None)
        self.show(0.11, "1000", 180)
        self.mac.move.assert_not_called()
        self.show(0.18, "1000", 195)
        self.mac.move.assert_called_once()
        self.mac.click_at.assert_not_called()

    def test_pen_reconnect(self):
        for t in (0, 0.04):
            self.show(t, "1000", 150, True)
        self.show(0.06, None)
        self.show(0.10, "1000", 155, True)
        self.assertEqual(len(self.ctrl.intent.strokes), 1)
        self.show(0.13, None)
        for t in (0.16, 0.2):
            self.show(t, "1000", 360, True)
        self.assertEqual(len(self.ctrl.intent.strokes), 2)

    def test_scroll_speed(self):
        def count(y):
            self.ctrl.select("1")
            self.mac.scroll.reset_mock()
            for i in range(41):
                p = hand("1100")
                p[:, 1] += y - 50
                self.ctrl.step({"Left": p}, self.shape, i * 0.05)
            return self.mac.scroll.call_count

        self.assertEqual(count(200), 0)
        self.assertGreater(count(10), count(145))
        self.assertGreater(count(390), count(255))

    def test_cube_shortcut_and_double_pinch(self):
        for t in (0, 0.7):
            self.ctrl.step({"Right": hand("0000")}, self.shape, t)
        self.assertEqual(self.ctrl.mode, "5")
        for index, name in enumerate(("Pyramide", "Octaèdre", "Cube")):
            for t, closed in (
                (0, False),
                (0.1, True),
                (0.2, False),
                (0.4, True),
                (0.5, True),
            ):
                self.show(1 + index + t, "1000", pinched=closed)
            self.assertEqual(self.ctrl.intent.detail, name)
            self.assertTrue(
                self.ctrl.intent.render(np.zeros(self.shape, np.uint8)).any()
            )

    def test_shazam_restart(self):
        self.ctrl.select("4")
        for t in (0, 0.8, 1):
            self.show(t, "1111")
        self.mac.restart_shazam.assert_called_once()
        mac = Mac()
        mac.proc = Mock()
        mac.proc.poll.return_value = None
        cfg = self.ctrl.cfg["shazam"]
        mac.restart_shazam(cfg)
        mac.proc.terminate.assert_called_once()
        with patch.object(mac, "shazam") as launch:
            mac.poll()
            launch.assert_not_called()
            mac.proc.poll.return_value = -15
            mac.poll()
            launch.assert_called_once_with(cfg)
