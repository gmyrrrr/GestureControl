"""Recognize a visual clap and a right-hand double fist across video frames."""

import numpy as np

from .hand_tracking import finger_pose


class Clap:
    def __init__(self):
        self.first_clap = None
        self.starts = []
        self.contact = self.near = None

    def update(self, frame, cfg, *, double=False):
        """Require a second complete motion in modes that use two-hand zoom."""
        if (
            self.first_clap is not None
            and frame.now - self.first_clap > cfg["clap"]["repeat_window"]
        ):
            self.first_clap = None
        if not self.detect_motion(frame, cfg):
            return False
        if double and self.first_clap is None:
            self.first_clap = frame.now
            return False
        self.first_clap = None
        return True

    def detect_motion(self, frame, cfg):
        c = cfg["clap"]
        now = frame.now
        self.starts = [item for item in self.starts if now - item[0] <= c["approach"]]
        if self.contact is not None and now - self.contact > c["release"]:
            self.contact = None
        if not c["enabled"]:
            return False
        if len(frame.hands) != 2:
            # Edge-on palms can merge into a single detection at impact.
            if self.near is not None and now - self.near <= c["occlusion"]:
                self.contact = now
                self.starts.clear()
                self.near = None
            return False
        self.near = None
        hands = frame.hands
        a, b = sorted(
            (p[[0, 5, 9, 13, 17], :2].mean(axis=0) for p in hands), key=lambda v: v[0]
        )
        scale = max(1.0, np.mean([np.linalg.norm(p[0] - p[9]) for p in hands]))
        gap = np.linalg.norm(b - a) / scale
        if abs(b[1] - a[1]) > scale * c["vertical"]:
            self.starts.clear()
            self.contact = None
        elif self.contact is not None:
            if gap >= c["reopen"]:
                self.contact = None
                # The rebound can also start the next clap.
                if gap >= c["apart"] and all(
                    finger_pose(p, cfg["navigation"]["open_cosine"]).count("1") >= 3
                    for p in hands
                ):
                    self.starts.append((now, a[0], b[0]))
                return True
        elif gap >= c["apart"]:
            if all(
                finger_pose(p, cfg["navigation"]["open_cosine"]).count("1") >= 3
                for p in hands
            ):
                self.starts.append((now, a[0], b[0]))
        elif gap <= c["near"] and any(
            min(a[0] - left, right - b[0]) >= scale * c["travel"]
            for _, left, right in self.starts
        ):
            if gap <= c["touch"]:
                self.contact = now
                self.starts.clear()
            else:
                self.near = now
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
