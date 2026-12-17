"""Déclenche le démarrage ou l’arrêt de Shazam après maintien du geste."""

from .base import Intent


class Shazam(Intent):
    system = True

    def update(self, f):
        if f.armed and self.trigger("shazam", f):
            return self.mac.shazam(self.cfg["shazam"])

    def key(self, key, armed, root, shape):
        if armed and key == self.cfg["keys"]["launch"]:
            return self.mac.shazam(self.cfg["shazam"])
