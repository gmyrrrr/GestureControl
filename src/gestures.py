"""Recognize a visual clap and a right-hand double fist across video frames."""

import numpy as np

from .hand_tracking import finger_pose


class Clap:
    def __init__(self):
        self.start = self.contact = None

    def update(self, frame, cfg):
        c = cfg["clap"]
        now = frame.now
        if self.start and now - self.start[0] > c["approach"]:
            self.start = None
        if self.contact is not None and now - self.contact > c["release"]:
            self.contact = None
        if not c["enabled"] or len(frame.hands) != 2:
            return False
        hands = frame.hands
        if any(
            finger_pose(p, cfg["navigation"]["open_cosine"]).count("1") < 3
            for p in hands
        ):
            self.start = self.contact = None
            return False
        a, b = sorted(
            (p[[0, 5, 9, 13, 17], :2].mean(axis=0) for p in hands), key=lambda v: v[0]
        )
        scale = max(1.0, np.mean([np.linalg.norm(p[0] - p[9]) for p in hands]))
        gap = np.linalg.norm(b - a) / scale
        if abs(b[1] - a[1]) > scale * c["vertical"]:
            self.start = self.contact = None
        elif self.contact is not None:
            if gap >= c["reopen"]:
                self.contact = None
                return True
        elif gap >= c["apart"]:
            self.start = (now, a[0], b[0])
        elif self.start and gap <= c["touch"]:
            _, left, right = self.start
            if min(a[0] - left, right - b[0]) >= scale * c["travel"]:
                self.contact = now
            self.start = None
        return False


class DoubleFist:
    def __init__(self):
        self.first = None
        self.open = False

    def update(self, pose, now, cfg):
        if self.first is not None and now - self.first > cfg["double_fist_seconds"]:
            self.first = None
        if pose.count("1") >= 3 or (self.first is None and pose == "1000"):
            self.open = True
        elif pose == "0000" and self.open:
            self.open = False
            if self.first is not None and now - self.first >= cfg["double_fist_min"]:
                self.first = None
                return True
            self.first = now
        return False


class LeftClick:
    """Freeze the pointer during a fist and fire once, even across short dropouts."""

    def __init__(self):
        self.start = self.last = None
        self.latched = self.fired = False

    def update(self, frame, away, cfg):
        self.fired = False
        if frame.left_pose == "0000" and (away or frame.hand is not None):
            self.last = frame.now
            if self.start is None:
                self.start = frame.now
            if (
                not self.latched
                and frame.now - self.start >= cfg["mouse"]["left_click_hold"]
            ):
                self.latched = self.fired = True
            return True
        if (
            self.last is not None
            and frame.left is None
            and frame.now - self.last <= cfg["tracking"]["grace"]
        ):
            return True
        self.start = self.last = None
        self.latched = False
        return False
