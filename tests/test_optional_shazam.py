"""Exercise optional Karaoke Live installation without launching any programs."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from src.controller import Controller
from src.mac_actions import Mac
from src.settings import load
from tests.fixtures import hand


class OptionalShazamTests(unittest.TestCase):
    shape = (540, 960, 3)

    def test_missing_mode_ignored_by_keys_and_gestures(self):
        mac = Mock()
        mac.shazam_available.return_value = False
        ctrl = Controller(load(), mac)
        ctrl.select("2")
        ctrl.key("4", self.shape)
        self.assertIn("unavailable", ctrl.feedback)
        left = hand("1111")
        left[4] = left[5]
        for now in (0, 1):
            ctrl.step({"Right": left}, self.shape, now)
        self.assertIsNone(ctrl.candidate)
        self.assertEqual(ctrl.mode, "2")
        mac.shazam.assert_not_called()
        mac.shazam_available.assert_called_once()

    def test_refresh_after_install_and_removal(self):
        mac = Mock()
        mac.shazam_available.return_value = False
        cfg = load()
        cfg["start"] = "4"
        ctrl = Controller(cfg, mac)
        self.assertEqual(ctrl.mode, "1")
        mac.shazam_available.return_value = True
        ctrl.key("r", self.shape)
        ctrl.key("4", self.shape)
        self.assertEqual(ctrl.mode, "4")
        mac.shazam_available.return_value = False
        ctrl.key("r", self.shape)
        self.assertEqual(ctrl.mode, "1")
        self.assertIn("4", ctrl.disabled)

    def test_local_environment_checks(self):
        with (
            TemporaryDirectory() as folder,
            patch("src.mac_actions.subprocess.Popen") as launch,
        ):
            cfg = load()["shazam"]
            cfg["folder"] = folder
            root = Path(folder)
            mac = Mac()
            self.assertFalse(mac.shazam_available(cfg))
            (root / "karaoke.py").touch()
            self.assertFalse(mac.shazam_available(cfg))
            python = root / ".venv/bin/python"
            python.parent.mkdir(parents=True)
            python.touch(mode=0o755)
            (root / ".venv/pyvenv.cfg").touch()
            self.assertFalse(mac.shazam_available(cfg))
            self.assertIn("unavailable", mac.shazam(cfg))
            site = root / ".venv/lib/python3.12/site-packages"
            (site / "shazamio").mkdir(parents=True)
            (site / "shazamio/__init__.py").touch()
            self.assertFalse(mac.shazam_available(cfg))
            (site / "sounddevice.py").touch()
            self.assertTrue(mac.shazam_available(cfg))
            launch.assert_not_called()
