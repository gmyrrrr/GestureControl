"""Start, stop or restart Shazam when the user holds a gesture."""

from .base import Intent


class Shazam(Intent):
    system = True

    def available(self):
        return self.mac.shazam_available(self.cfg["shazam"])

    def update(self, f):
        retry = self.trigger("retry", f)
        toggle = self.trigger("shazam", f)
        if f.armed and retry:
            return self.mac.restart_shazam(self.cfg["shazam"])
        if f.armed and toggle:
            return self.mac.shazam(self.cfg["shazam"])

    def key(self, key, armed, root, shape):
        if armed and key == self.cfg["keys"]["retry"]:
            return self.mac.restart_shazam(self.cfg["shazam"])
        if armed and key == self.cfg["keys"]["launch"]:
            return self.mac.shazam(self.cfg["shazam"])
