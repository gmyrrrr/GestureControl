"""Associe les identifiants de la configuration aux classes qui implémentent les modes."""

from .cube import Cube
from .drawing import Drawing
from .mouse import Mouse
from .shazam import Shazam
from .voice import Voice
from .volume import Volume

INTENTS = {
    "mouse": Mouse,
    "drawing": Drawing,
    "volume": Volume,
    "shazam": Shazam,
    "cube": Cube,
    "voice": Voice,
}
