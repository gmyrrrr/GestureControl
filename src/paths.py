"""Chemins du projet, indépendants du dossier depuis lequel on lance Python."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "gestures.json"
MODELS = ROOT / "models"
LOG = ROOT / "logs" / "gesture_feedback.log"
