"""Resolve project paths independently of the working directory."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "gestures.json"
MODELS = ROOT / "models"
LOG = ROOT / "logs" / "gesture_feedback.log"
