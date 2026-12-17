"""Share hold timers, cooldowns and swipe detection across modes."""

import numpy as np

from ..hand_tracking import pinch_ratio


class Intent:
    measure_pinch = staticmethod(pinch_ratio)

    @property
    def pinch_settings(self):
        return self.cfg["tracking"]

    system = False
    detail = ""

    def __init__(self, cfg, mac):
        self.cfg, self.mac = cfg, mac
        self.reset()

    def reset(self):
        """Discard input history while preserving the user’s work."""
        self.started = {}
        self.sent = {}
        self.path = []
        self.swipe_fraction = 0.0
        self.latched = set()

    def available(self):
        """Report whether this mode can be selected at startup or on reload."""
        return True

    def enter(self):
        pass

    def trigger(self, name, frame):
        if name not in frame.active:
            self.latched.discard(name)
        held = self.held(name, frame, self.cfg["bindings"][name]["hold"])
        if held and name not in self.latched:
            self.latched.add(name)
            return True
        return False

    def held(self, name, frame, seconds):
        if name not in frame.active:
            self.started.pop(name, None)
            return False
        return frame.now - self.started.setdefault(name, frame.now) >= seconds

    def ready(self, name, now, interval):
        if now - self.sent.get(name, float("-inf")) < interval:
            return False
        self.sent[name] = now
        return True

    def swipe(self, f, name, send):
        t = self.cfg["tracking"]
        rule = self.cfg["bindings"][name]
        self.swipe_fraction = 0.0
        if name not in f.active:
            if self.path and f.now - self.path[-1][0] > t["swipe_gap"]:
                self.path.clear()
            return
        # A rolling window lets a swipe start after a pause.
        x, y = f.hand[[0, 5, 9, 13, 17], :2].mean(axis=0) / f.width
        window = rule.get("seconds", t["swipe_seconds"])
        self.path = [p for p in self.path if f.now - p[0] <= window]
        self.path.append((f.now, x, y))
        _, a, b = max(self.path, key=lambda p: abs(x - p[1]))
        dx = x - a
        self.swipe_fraction = (
            np.clip(dx / rule.get("distance", t["swipe_distance"]), -1.0, 1.0)
            if abs(dx) > abs(y - b)
            else 0.0
        )
        if abs(dx) >= rule.get("distance", t["swipe_distance"]) and abs(dx) > abs(
            y - b
        ):
            self.path.clear()
            if self.ready(name, f.now, self.cfg["mouse"]["swipe_cooldown"]):
                if self.system and not f.armed:
                    return "Swipe detected · check Accessibility permissions"
                return send(-dx if rule.get("invert") else dx)

    def render(self, image):
        return image

    def key(self, key, armed, root, shape):
        pass
