"""Test workspace routing, gesture sequences and editing a fitted stroke."""

import unittest
from unittest.mock import Mock

import numpy as np

from src.controller import Controller
from src.settings import load
from tests.fixtures import hand


class InteractionTests(unittest.TestCase):
    def setUp(self):
        self.mac = Mock()
        self.ctrl = Controller(load(), self.mac)
        self.gui = self.mac.ready.return_value
        self.gui.position.return_value = (430, 290)
        self.gui.size.return_value = (1200, 800)
        self.shape = (540, 960, 3)

    def step(self, t, right=None, left=None):
        hands = {}
        if right is not None:
            hands["Left"] = right
        if left is not None:
            hands["Right"] = left
        return self.ctrl.step(hands, self.shape, t)

    def test_space_lock_and_return(self):
        self.ctrl.select("2")
        self.ctrl.key("workspace:away", self.shape)
        self.ctrl.key("4", self.shape)
        for t in (0, 1, 2):
            self.step(t, left=hand("1100"))
        self.assertEqual(self.ctrl.mode, "1")
        self.assertIsNone(self.ctrl.candidate)
        for i, pose in enumerate(("1111", "0000", "0000", "1111", "0000", "0000")):
            self.step(3 + i * 0.12, hand(pose))
        self.assertEqual(self.ctrl.home_request, 1)
        self.mac.click_at.assert_not_called()
        self.ctrl.key("workspace:home", self.shape)
        for t in (5, 6):
            self.step(t, left=hand("1100"))
        self.assertEqual(self.ctrl.mode, "2")

    def test_fist_click_once(self):
        for t in (0, 0.1, 0.2, 0.3):
            self.step(t, hand("1000"), hand("0000"))
        self.mac.click_at.assert_called_once_with((430, 290))
        self.mac.move.assert_not_called()
        self.step(0.4, hand("1000"), hand("1111"))
        self.ctrl.set_workspace(True)
        for t in (0.6, 0.7, 1, 1.1):
            self.step(t, left=hand("0000"))
        self.assertEqual(self.mac.click_at.call_count, 2)
        self.assertEqual(self.ctrl.mode, "1")

    def test_visual_clap_in_every_mode(self):
        for mode in self.ctrl.intents:
            with self.subTest(mode=mode):
                self.ctrl = Controller(load(), self.mac)
                self.ctrl.select(mode)
                self.step(0, hand("1111", 280), hand("1111", 80))
                self.step(0.2, hand("1111", 192), hand("1111", 165))
                self.assertFalse(self.ctrl.quit_requested)
                self.step(0.42, hand("1111", 260), hand("1111", 100))
                self.assertTrue(self.ctrl.quit_requested)
        self.mac.desktop.assert_not_called()

    def test_slow_or_one_sided_motion_is_not_a_clap(self):
        for t, x, y in [
            (0, 280, 80),
            (0.7, 192, 165),
            (0.8, 280, 80),
            (0.93, 100, 80),
            (1.1, 280, 80),
        ]:
            self.step(t, hand("1111", x), hand("1111", y))
        self.assertFalse(self.ctrl.quit_requested)

    def test_drag_line_then_release(self):
        self.ctrl.select("2")
        d = self.ctrl.intent
        for i in range(12):
            d.add_point("right", (d.ink, 6), np.array([50.0 + 10 * i, 80.0]), i * 0.04)
        d.add_point("right", (d.ink, 6), np.array([160.0, 80.0]), 1.0)
        before = np.array(d.strokes[0][1])
        self.assertEqual(len(before), 2)
        d.add_point("right", (d.ink, 6), np.array([190.0, 120.0]), 1.1)
        np.testing.assert_array_equal(d.strokes[0][1], before + [30, 40])
        self.step(1.2, hand("1000"))
        self.assertFalse(d.pens)
        self.assertEqual(len(d.strokes), 1)

    def test_resize_circle_about_fixed_center(self):
        self.ctrl.select("2")
        d = self.ctrl.intent
        d.cfg["tracking"]["smoothing"] = 1

        def point(xy, t):
            d.add_point("right", (d.ink, 6), np.array(xy, dtype=float), t)

        for i, a in enumerate(np.linspace(0, 2 * np.pi, 64)):
            point((200 + 60 * np.cos(a), 160 + 60 * np.sin(a)), i * 0.02)
        point((260, 160), 2)
        for radius in (90, 30, 60):
            point((200 + radius, 160), 3)
            p = np.array(d.strokes[0][1])
            self.assertEqual(len(p), 129)
            np.testing.assert_allclose((p[0] + p[64]) / 2, [200, 160], atol=1)
            self.assertAlmostEqual(np.ptp(p[:, 0]), 2 * radius, delta=2)
