"""Test startup, two-handed erasing, circle fitting and unrestricted zoom."""

import unittest
from unittest.mock import Mock

import numpy as np

from src.controller import Controller
from src.intents.shapes import snap
from src.settings import load
from tests.fixtures import hand


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.mac = Mock()
        self.ctrl = Controller(load(), self.mac)
        self.image = np.zeros((540, 960, 3), np.uint8)

    def step(self, now, right, left=None):
        hands = {}
        if right is not None:
            hands["Left"] = right
        if left is not None:
            hands["Right"] = left
        return self.ctrl.step(hands, self.image.shape, now)

    def test_mouse_recovers_after_access_grant(self):
        self.mac.can_control.return_value = False
        self.ctrl = Controller(load(), self.mac)
        self.step(0, hand("1000"))
        self.assertTrue(self.ctrl.access_pending)
        self.assertFalse(self.ctrl.armed)
        self.mac.ready.assert_not_called()
        self.mac.can_control.return_value = True
        self.step(1, hand("1000"))
        self.assertTrue(self.ctrl.armed)
        self.assertFalse(self.ctrl.access_pending)
        self.mac.move.assert_not_called()
        self.mac.ready.side_effect = PermissionError()
        self.step(1.1, hand("1000"))
        self.assertTrue(self.ctrl.access_pending)
        self.ctrl.select("2")
        self.step(2, None)
        self.assertFalse(self.ctrl.access_pending)
        self.assertFalse(self.ctrl.armed)

    def test_default_and_mirrored_swipe(self):
        self.assertEqual(self.ctrl.mode, "1")
        self.step(0, hand("1111", 100))
        self.step(0.05, None)
        self.step(0.1, hand("1110", 210))
        self.assertLess(self.mac.desktop.call_args.args[0], 0)
        self.step(1.3, hand("1111", 240))
        self.step(1.5, hand("1111", 100))
        self.assertGreater(self.mac.desktop.call_args.args[0], 0)

    def test_no_scale_ceiling(self):
        self.ctrl.select("5")
        cube = self.ctrl.intent
        self.step(0, hand("1000", 850), hand("1000", 100))
        self.assertGreater(cube.state[1], 600)
        self.ctrl.key("+", self.image.shape)
        self.assertGreater(cube.zoom, 1)
        self.ctrl.key("-", self.image.shape)
        self.assertAlmostEqual(cube.zoom, 1)

    def test_eraser_is_one_stroke(self):
        self.ctrl.select("2")
        drawing = self.ctrl.intent
        for t in (0, 0.1, 0.2, 0.25):
            self.step(t, hand("1100", 250), hand("1000", 100, True))
        self.assertEqual(len(drawing.strokes), 1)
        self.assertNotIn("left", drawing.pens)
        small = drawing.settings["eraser_width"]
        self.step(0.3, hand("1100", 255), hand("1000", 100))
        self.assertGreater(drawing.settings["eraser_width"], small)
        drawing.render(self.image)
        self.step(0.4, hand("1100", 260), hand("1000", 100, True))
        self.assertEqual(len(drawing.strokes), 1)
        self.ctrl.key("u", self.image.shape)
        self.assertFalse(drawing.strokes)

    def test_pen_rotation_and_release(self):
        self.ctrl.select("2")
        drawing = self.ctrl.intent
        for t in (0, 0.04):
            self.step(t, hand("1000", 150, True))
        hidden = hand("1000", 156, True)
        hidden[4, 2] = 25
        for t in (0.1, 0.2, 0.3):
            self.step(t, hidden)
        self.step(0.35, hand("1000", 168, True))
        self.assertEqual(len(drawing.strokes), 1)
        self.assertGreater(drawing.strokes[0][1][-1][0], 150)
        self.step(0.4, hand("1000", 180))
        self.assertFalse(drawing.pens)

    def test_rough_circle_but_not_half_circle(self):
        c = self.ctrl.cfg["drawing"]
        angles = np.linspace(0, 1.73 * np.pi, 45)
        points = np.column_stack((80 * np.cos(angles), 75 * np.sin(angles)))
        points[10] *= 1.35
        self.assertEqual(len(snap(points, c)), 129)
        self.assertIsNone(snap(points[:23], c))
