"""Manage both pens, the eraser, colors, stroke history and PNG export."""

from dataclasses import dataclass
from datetime import datetime

import cv2
import numpy as np

from ..hand_tracking import clamp, pinch_ratio
from .base import Intent
from .shapes import snap


@dataclass
class Pen:
    kind: tuple
    points: list
    point: np.ndarray
    anchor: np.ndarray
    since: float
    fitted: np.ndarray | None = None
    angle: float | None = None


class Drawing(Intent):
    def __init__(self, cfg, mac):
        self.strokes = []
        self.cleared = None
        self.color = 0
        self.white = cfg["drawing"]["background"] == "white"
        self.layer = None
        super().__init__(cfg, mac)

    @property
    def settings(self):
        return self.cfg["drawing"]

    @property
    def pinch_settings(self):
        return self.settings

    def measure_pinch(self, hand):
        """Reject a folded index or fingertips overlapping only in the image plane."""
        scale = max(np.linalg.norm(hand[0] - hand[9]), 1e-6)
        if np.linalg.norm(hand[8] - hand[0]) < self.settings["min_reach"] * scale:
            return float("inf")
        if abs(hand[4, 2] - hand[8, 2]) > self.settings["depth_limit"] * scale:
            return float("inf")
        return float(np.linalg.norm(hand[4, :2] - hand[8, :2]) / scale)

    @property
    def ink(self):
        palette = self.settings["colors_bgr"]
        return tuple(palette[self.color % len(palette)])

    @property
    def detail(self):
        for pen in self.pens.values():
            if pen.fitted is not None:
                return (
                    "Pinch other hand to rotate"
                    if len(pen.fitted) == 2
                    else "Resize circle · release to set"
                )
        if self.erasing:
            return f"Eraser · {self.settings['eraser_width']} px"
        return f"{len(self.strokes)} strokes   ·   {self.settings['width']} px"

    def reset(self):
        super().reset()
        self.pens = {}
        self.pending = {}
        self.missing = {}
        self.changed = False
        self.erasing = False
        self.left_locked = False
        self.rotation_hand = None

    def update(self, f):
        c = self.settings
        if "color" not in f.active:
            self.changed = False
        if (
            self.held("color", f, self.cfg["bindings"]["color"]["hold"])
            and not self.changed
        ):
            self.changed = True
            self.color = (self.color + 1) % len(c["colors_bgr"])
        erase = self.held("erase", f, c["erase_hold"])
        self.erasing = "erase" in f.active
        if self.erasing:
            # Reserve the left hand as soon as the pose starts, before the eraser activates.
            self.left_locked = True
            if f.left is not None:
                lo, hi = c["eraser_span"]
                size = np.interp(
                    pinch_ratio(f.left), [lo, hi], [c["eraser_min"], c["eraser_max"]]
                )
                c["eraser_width"] = round(size)
        elif (
            f.hand is not None
            and f.left is not None
            and not f.left_draw
            or f.left is None
            and not self.erasing
        ):
            self.left_locked = False
        message = self.swipe(f, "clear", self.clear)
        if message:
            return message
        ink = (self.ink, c["width"])
        right = (
            (None, c["eraser_width"]) if erase else ink if "draw" in f.active else None
        )
        tools = {
            "right": right,
            "left": ink if f.left_draw and not self.left_locked else None,
        }
        hands = {"right": f.hand, "left": f.left}
        # Reserve the helper until it releases, even if the drawing hand lifts first.
        helper = self.rotation_hand
        if helper and hands[helper] is not None and tools[helper] is None:
            self.rotation_hand = None
        for owner, other in (("right", "left"), ("left", "right")):
            pen = self.pens.get(owner)
            if pen is None or pen.fitted is None or len(pen.fitted) != 2:
                continue
            if tools[owner] == ink and tools[other] == ink and other not in self.pens:
                self.rotation_hand = other
                self.pending.pop(other, None)
                self.rotate(pen, hands[other][8, :2] - hands[owner][8, :2])
            else:
                pen.angle = None
        if self.rotation_hand:
            tools[self.rotation_hand] = None
        self.trace("right", f.hand, tools["right"], f.now)
        if self.left_locked:
            self.pens.pop("left", None)
            self.pending.pop("left", None)
            self.missing.pop("left", None)
        else:
            self.trace("left", f.left, tools["left"], f.now)

    def rotate(self, pen, vector):
        if np.linalg.norm(vector) < self.settings["edit_min_radius"]:
            pen.angle = None
            return
        angle = np.arctan2(vector[1], vector[0])
        if pen.angle is not None:
            delta = angle - pen.angle
            c, s = np.cos(delta), np.sin(delta)
            center = pen.fitted.mean(axis=0)
            pen.fitted = center + (pen.fitted - center) @ np.array([[c, s], [-s, c]])
            points = pen.fitted + pen.point - pen.anchor
            pen.points[:] = [tuple(map(int, xy)) for xy in points.round()]
            self.layer = None
        pen.angle = angle

    def clear(self, direction=None):
        self.rotation_hand = None
        self.pending.clear()
        self.missing.clear()
        self.pens.clear()
        if self.strokes:
            self.cleared = self.strokes
            self.strokes = []
        self.layer = None
        return f"Canvas cleared · press {self.cfg['keys']['undo'].upper()} to restore"

    def trace(self, side, hand, kind, now):
        c = self.settings
        pen = self.pens.get(side)
        grace = c["occlusion_seconds"]
        # Briefly preserve an active stroke when rotation makes depth unreliable.
        # Clearly separated fingers still lift the pen immediately.
        if hand is not None and pen and pen.kind[0] is not None and kind is None:
            scale = max(1.0, np.linalg.norm(hand[0] - hand[9]))
            if np.linalg.norm(hand[8, :2] - hand[4, :2]) < c["pinch_off"] * scale:
                hand = None
        if (
            hand is None
            and pen is not None
            and now - self.missing.setdefault(side, now) < grace
        ):
            return
        if side in self.missing and hand is not None and pen is not None:
            distance = np.linalg.norm(hand[8, :2] - pen.point)
            if now - self.missing[side] >= grace or distance > c[
                "bridge_ratio"
            ] * np.linalg.norm(hand[0] - hand[9]):
                self.pens.pop(side)
                pen = None
        self.missing.pop(side, None)
        if kind is None:
            self.pens.pop(side, None)
            self.pending.pop(side, None)
            return
        raw = hand[8, :2]
        if kind[0] is not None and (pen is None or pen.kind != kind):
            self.pens.pop(side, None)
            samples = self.pending.setdefault(side, [])
            samples.append((raw.copy(), now))
            if len(samples) < c["confirm_frames"]:
                return
            for point, timestamp in self.pending.pop(side):
                self.add_point(side, kind, point, timestamp)
            return
        self.pending.pop(side, None)
        self.add_point(side, kind, raw, now)

    def add_point(self, side, kind, raw, now):
        c = self.settings
        pen = self.pens.get(side)
        if pen and pen.kind[0] is None and kind[0] is None:
            pen.kind = kind
        if pen is None or pen.kind != kind:
            pen = self.pens[side] = Pen(kind, [], raw, raw, now)
            self.strokes.append((kind, pen.points))
        if pen.fitted is not None:
            # Always transform the original fit to avoid accumulating rounding errors.
            if np.linalg.norm(raw - pen.point) < c["edit_deadzone"]:
                return
            pen.point = raw.copy()
            if len(pen.fitted) == 2:
                points = pen.fitted + (raw - pen.anchor)
            else:
                center = (pen.fitted[0] + pen.fitted[(len(pen.fitted) - 1) // 2]) / 2
                initial = np.linalg.norm(pen.anchor - center)
                factor = max(c["edit_min_radius"], np.linalg.norm(raw - center)) / max(
                    initial, 1.0
                )
                points = center + (pen.fitted - center) * factor
            pen.points[:] = [tuple(map(int, xy)) for xy in points.round()]
            self.layer = None
            return
        if np.linalg.norm(raw - pen.anchor) > c["still_px"]:
            pen.anchor, pen.since = raw, now
        elif kind[0] is not None and now - pen.since >= c["shape_hold"]:
            fitted = snap(pen.points, c)
            pen.since = now
            if fitted:
                pen.points[:] = fitted
                pen.fitted = np.asarray(fitted, dtype=float)
                pen.anchor = pen.point = raw.copy()
                self.layer = None
                return
        pen.point = pen.point + self.cfg["tracking"]["smoothing"] * (raw - pen.point)
        xy = tuple(map(int, pen.point))
        if kind[0] is None:
            # Store each point’s diameter so one undo restores the entire eraser pass.
            xy = (*xy, kind[1])
        pts = pen.points
        if not pts or pts[-1] != xy:
            if self.layer is not None:
                self.segment(kind, pts[-1] if pts else xy, xy)
            pts.append(xy)

    def segment(self, kind, a, b):
        color, width = kind
        if color is None:
            width = b[2]
            a, b = a[:2], b[:2]
        cv2.line(self.layer, a, b, color or (0, 0, 0), width, cv2.LINE_AA)
        cv2.line(self.mask, a, b, 255 if color else 0, width, cv2.LINE_AA)

    def render(self, image, export=False):
        if self.layer is None or self.layer.shape != image.shape:
            self.layer = np.zeros_like(image)
            self.mask = np.zeros(image.shape[:2], np.uint8)
            for kind, pts in self.strokes:
                for i, point in enumerate(pts):
                    self.segment(kind, pts[max(0, i - 1)], point)
        base = np.full_like(image, 255) if export or self.white else image
        # The stroke color already includes the opacity of antialiased edges.
        result = cv2.add(
            cv2.multiply(
                base, cv2.cvtColor(255 - self.mask, cv2.COLOR_GRAY2BGR), scale=1 / 255
            ),
            self.layer,
        )
        if not export:
            for pen in self.pens.values():
                cv2.circle(
                    result,
                    tuple(map(int, pen.point)),
                    max(4, pen.kind[1] // 2),
                    pen.kind[0] or (80, 80, 255),
                    2,
                )
        return result

    def key(self, key, armed, root, shape):
        keys, c = self.cfg["keys"], self.settings
        self.reset()
        if key in keys["colors"]:
            self.color = keys["colors"].index(key) % len(c["colors_bgr"])
        elif key in keys["increase"] + keys["decrease"]:
            c["width"] = clamp(
                c["width"] + (1 if key in keys["increase"] else -1), 1, c["max_width"]
            )
        elif key == keys["undo"] and self.strokes:
            self.strokes.pop()
            self.layer = None
        elif key == keys["undo"] and self.cleared:
            self.strokes, self.cleared = self.cleared, None
            self.layer = None
        elif key == keys["clear"]:
            return self.clear()
        elif key == keys["background"]:
            self.white = not self.white
        elif key == keys["save"]:
            folder = root / "drawings"
            folder.mkdir(exist_ok=True)
            path = folder / datetime.now().strftime("drawing_%Y%m%d_%H%M%S_%f.png")
            if not cv2.imwrite(str(path), self.render(np.zeros(shape, np.uint8), True)):
                raise OSError("PNG export failed")
            return path.name
