"""Open the project in Codex and trigger the voice chat shortcut."""

from ..paths import ROOT
from .base import Intent


class Voice(Intent):
    system = True
    detail = "Codex · GestureControl"

    def enter(self):
        return self.mac.open_codex(ROOT)

    def update(self, f):
        if f.armed and self.trigger("voice", f):
            return self.mac.voice(self.cfg["codex"])
