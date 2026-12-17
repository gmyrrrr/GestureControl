"""Move the pointer and handle clicks, scrolling, tab switches and desktop changes."""

import cv2
import numpy as np

from ..hand_tracking import finger_pose
from .base import Intent


class Mouse(Intent):
    system = True

    def reset(self):
        super().reset()
        self.filtered = self.previous = self.palm_offset = None
        self.two_since = self.tab_time = self.lost_since = None
        self.fingers = []
        self.axis = None
        self.last = None
        self.thumb = None
        self.pressed = False
        self.center = None
        self.boost = False
        self.detail = "Raise your index finger to center"
        self.interrupted = False

    def refine_pose(self, frame):
        if frame.pose in ("1000", "0100"):
            relaxed = finger_pose(frame.hand, self.cfg["mouse"]["scroll_cosine"])
            if relaxed == "1100":
                frame.pose = relaxed

    def pause(self, now):
        # Never move the pointer based on an extrapolated position.
        if not self.interrupted:
            self.lost_since = now
        self.interrupted = True
        self.last = None
        if self.path and now - self.path[-1][0] > self.cfg["tracking"]["swipe_gap"]:
            self.path.clear()
        if self.fingers and now - self.fingers[-1][0] > self.cfg["tracking"]["grace"]:
            self.fingers.clear()
            self.axis = None
        self.detail = "Tracking paused"

    def two_fingers(self, f):
        c, t = self.cfg["mouse"], self.cfg["tracking"]
        point = f.hand[[8, 12], :2].mean(axis=0)
        if not self.fingers:
            self.two_since = f.now
        self.fingers = [
            (time, pos)
            for time, pos in self.fingers
            if f.now - time <= t["swipe_seconds"]
        ]
        self.fingers.append((f.now, point))
        dx, dy = point - self.fingers[0][1]
        if self.axis == "tabs":
            if f.now - self.tab_time < c["swipe_cooldown"]:
                return
            self.axis = None
            self.fingers = [(f.now, point)]
            dx = dy = 0
        # Allow time for a horizontal tab swipe before starting to scroll.
        if (
            self.axis is None
            and "tabs" in f.active
            and abs(dx) >= t["swipe_distance"] * f.width
            and abs(dx) > c["axis_ratio"] * abs(dy)
        ):
            self.axis = "tabs"
            self.tab_time = f.now
            if self.ready("tabs", f.now, c["swipe_cooldown"]):
                return self.mac.tabs(dx, c)
            return
        offset = point[1] / f.height - 0.5
        if abs(offset) <= c["scroll_deadzone"]:
            self.detail = "Scroll centered"
            self.axis = None
            return
        if "scroll" in f.active and f.now - self.two_since >= c["scroll_delay"]:
            self.axis = "scroll"
            self.detail = "Scrolling ↓" if offset < 0 else "Scrolling ↑"
            depth = min(
                1.0, (abs(offset) - c["scroll_deadzone"]) / (0.5 - c["scroll_deadzone"])
            )
            interval = c["scroll_slow"] + depth * (
                c["scroll_interval"] - c["scroll_slow"]
            )
            if self.ready("scroll", f.now, interval):
                return self.mac.scroll(
                    -c["scroll_steps"] if offset < 0 else c["scroll_steps"],
                    pixels=c["scroll_pixels"],
                )

    def follow(self, f, gui, dt):
        c = self.cfg["mouse"]
        # Blend palm motion with the fingertip to damp small rotations.
        palm = f.hand[[0, 5, 9, 13, 17], :2].mean(axis=0)
        tip = f.hand[8, :2].copy()
        if self.center is None:
            self.palm_offset = tip - palm
        target = tip + c["palm_weight"] * (palm + self.palm_offset - tip)
        if self.interrupted and self.center is not None:
            self.center = self.center + target - self.previous
            self.previous = self.filtered = target
            self.interrupted = False
            return
        self.interrupted = False
        if self.center is not None:
            speed = np.linalg.norm(target - self.filtered)
            alpha = np.clip(speed / (c["jitter_px"] * 5), 0.28, 1.0)
            self.filtered = self.filtered + alpha * (target - self.filtered)
            tip = self.filtered
        if self.center is None:
            self.center = self.previous = self.filtered = tip
            self.radius = min(f.width, f.height) * c["radius"]
            return
        offset = tip - self.center
        distance = np.linalg.norm(offset)
        strength = np.clip(
            (distance - self.radius) / (min(f.width, f.height) * c["boost_range"]),
            0.0,
            1.0,
        )
        self.boost = strength > 0
        self.detail = "Accelerating" if self.boost else "Close left fist to click"
        # Beyond the ring, add velocity in proportion to the overshoot.
        delta = tip - self.previous
        size = np.asarray(gui.size())
        motion = np.zeros(2)
        if np.linalg.norm(delta) >= c["jitter_px"]:
            motion = delta * c["gain"] * size[0] / f.width
            self.previous = tip
        if self.boost:
            motion += offset / distance * strength * c["speed"] * dt
        if motion.any():
            target = np.array(gui.position()) + motion
            self.mac.move(tuple(map(int, np.clip(target.round(), 2, size - 3))))

    def render(self, image):
        if self.center is not None:
            center = tuple(map(int, self.center))
            color = (70, 185, 255) if self.boost else (170, 245, 95)
            cv2.circle(image, center, round(self.radius), color, 2, cv2.LINE_AA)
            cv2.circle(image, center, 3, color, -1)
            cv2.line(
                image, center, tuple(map(int, self.previous)), color, 1, cv2.LINE_AA
            )
        return image

    def update(self, f):
        c = self.cfg["mouse"]
        message = self.swipe(f, "desktop", self.mac.desktop)
        if not f.armed:
            return message
        two = bool({"tabs", "scroll"} & f.active)
        if not two:
            self.fingers.clear()
            self.axis = None
        if "pointer" not in f.active:
            if not two and "desktop" not in f.active and self.center is not None:
                self.pause(f.now)
                if f.now - self.lost_since < self.cfg["tracking"]["grace"]:
                    return
            self.last = self.thumb = self.center = None
            self.boost = False
            self.pressed = False
            self.detail = "Pointer stopped"
            if two:
                self.path.clear()
                return self.two_fingers(f)
            return message

        p = f.hand
        palm = max(np.linalg.norm(p[0] - p[9]), 1e-6)
        spread = np.linalg.norm(p[4] - p[5]) / palm
        if self.interrupted:
            self.thumb = None
        if self.thumb is None:
            self.thumb = spread
        self.thumb = min(self.thumb, spread)
        delta = spread - self.thumb
        dt = min(0.08, f.now - self.last) if self.last is not None else 0
        self.last = f.now
        gui = self.mac.ready()
        if self.pressed and delta <= c["thumb_release"]:
            self.pressed = False
            self.center = None
            self.boost = False
        if c["thumb_enabled"] and delta >= c["thumb_click"] and not self.pressed:
            self.pressed = True
            if self.ready("click", f.now, c["click_interval"]):
                self.detail = "Clicked · bring thumb back"
                return self.mac.click_at(tuple(gui.position()))
        if self.pressed:
            return

        self.follow(f, gui, dt)

    def key(self, key, armed, root, shape):
        if armed and key == self.cfg["keys"]["test"]:
            return self.mac.test_mouse()
