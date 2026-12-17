"""Map the thumb-to-index distance to a target volume and display the macOS reading."""

from ..hand_tracking import clamp
from .base import Intent


class Volume(Intent):
    system = True
    actual = None
    target = None

    def reset(self):
        super().reset()
        self.last = None

    @property
    def detail(self):
        actual = "—" if self.actual is None else f"{self.actual} %"
        target = "—" if self.target is None else f"{self.target:.0f} %"
        return f"Target   {target}     ·     Mac  {actual}"

    def update(self, f):
        if "volume" not in f.active:
            return
        v = self.cfg["volume"]
        target = 100 * clamp(
            (f.ratio - v["min_ratio"]) / (v["max_ratio"] - v["min_ratio"])
        )
        if self.target is None or self.last is None:
            self.target = target
        self.target += self.cfg["tracking"]["smoothing"] * (target - self.target)
        changed = self.last is None or abs(self.target - self.last) >= v["deadband"]
        if f.armed and changed and self.ready("volume", f.now, v["interval"]):
            self.actual = self.mac.volume(round(self.target))
            self.last = self.target
            return f"Volume confirmed by macOS · {self.actual} %"

    def key(self, key, armed, root, shape):
        if key == self.cfg["keys"]["test"]:
            self.actual = self.mac.volume_read()
            return self.detail
