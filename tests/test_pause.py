"""Exercise real controller transitions using timestamped landmark observations."""

import unittest
from unittest.mock import Mock

from src.controller import Controller
from src.settings import load
from tests.fixtures import hand


class PauseTests(unittest.TestCase):
    shape = (540, 960, 3)

    def setUp(self):
        self.mac = Mock()
        self.mac.ready.return_value.size.return_value = (1200, 800)
        self.mac.ready.return_value.position.return_value = (600, 400)
        self.ctrl = Controller(load(), self.mac)

    def observe(self, now, pose, x=100):
        hands = {"Left": hand(pose, x)} if pose else {}
        return self.ctrl.step(hands, self.shape, now)

    def hold(self, start):
        for i in range(9):
            self.observe(start + i / 10, "0001")

    def test_dropout_does_not_repeat_toggle(self):
        self.hold(0)
        self.observe(0.9, None)
        self.observe(1.2, None)
        self.hold(1.3)
        self.assertTrue(self.ctrl.paused)
        self.assertFalse(self.ctrl.armed)

    def test_resume_ignores_unfolding_and_recenters(self):
        self.observe(0, "1000")
        self.hold(0.1)
        for i in range(4):
            self.observe(1 + i / 10, "1000")
        self.hold(1.5)
        self.assertFalse(self.ctrl.paused)
        self.assertIn("RESUMING", self.ctrl.status)
        for i, x in enumerate([100, 400, 700]):
            self.observe(2.4 + 0.1 * i, "1000", x)
        self.mac.move.assert_not_called()
        self.observe(2.7, "1000", 720)
        self.mac.move.assert_called_once()

    def test_keyboard_discards_partial_hold_and_swipe(self):
        self.observe(0, "1111", 100)
        self.observe(0.1, "0001")
        self.ctrl.key("p", self.shape)
        self.assertFalse(self.ctrl.intent.path)
        self.ctrl.key("p", self.shape)
        self.observe(0.2, "1111", 600)
        self.mac.desktop.assert_not_called()
        self.assertFalse(self.ctrl.paused)

    def test_paused_drawing_keeps_ink_without_reconnecting(self):
        self.ctrl.select("2")
        drawing = self.ctrl.intent
        for i in range(3):
            self.ctrl.step(
                {"Left": hand("1000", 100 + i * 10, True)}, self.shape, i * 0.1
            )
        self.hold(0.3)
        self.assertFalse(drawing.pens)
        self.assertFalse(drawing.pending)
        self.assertEqual(len(drawing.strokes), 1)
        self.ctrl.key("p", self.shape)
        for i in range(3):
            self.ctrl.step(
                {"Left": hand("1000", 500 + i * 10, True)}, self.shape, 2 + i * 0.1
            )
        self.assertEqual(len(drawing.strokes), 2)

    def test_low_frame_rate_still_accepts_a_hold(self):
        for t in (0, 0.25, 0.5, 0.75):
            self.observe(t, "0001")
        self.assertTrue(self.ctrl.paused)

    def test_pause_survives_workspace_change(self):
        self.ctrl.key("p", self.shape)
        self.ctrl.key("workspace:away", self.shape)
        self.assertFalse(self.ctrl.armed)
        self.ctrl.key("p", self.shape)
        self.assertTrue(self.ctrl.armed)
        self.assertTrue(self.ctrl.away)
