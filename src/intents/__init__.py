"""Map configuration names to the classes that implement each mode."""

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
