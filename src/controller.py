"""Sélectionne le mode avec la main gauche et transmet les gestes au mode actif. Les durées sont en secondes."""

from dataclasses import dataclass, field
from enum import Enum, auto

import numpy as np

from .hand_tracking import finger_pose, matches, pinch_ratio
from .intents import INTENTS, Drawing, Mouse
from .paths import ROOT
from .settings import load


class State(Enum):
    """Action en cours, choix en attente ou choix validé jusqu’au relâchement."""

    ACTIVE = auto()
    SELECTING = auto()
    LOCKED = auto()


@dataclass
class Frame:
    """Observations et gestes reconnus pour une image, transmis au mode actif."""

    now: float
    hands: list
    width: int
    height: int
    hand: object = None
    pose: str = "----"
    ratio: float = 0.0
    pinch: bool = False
    active: set = field(default_factory=set)
    armed: bool = False
    left: object = None
    left_pose: str = "----"
    left_draw: bool = False
    camera: object = None


class Controller:
    def __init__(self, cfg, mac):
        self.cfg, self.mac = cfg, mac
        self.intents = {
            k: INTENTS[r["intent"]](cfg, mac) for k, r in cfg["modes"].items()
        }
        self.mode = cfg["start"]
        self.feedback = "Prêt"
        self.stop()
        self.armed = self.intent.system

    @property
    def intent(self):
        return self.intents[self.mode]

    def stop(self):
        self.intent.reset()
        self.armed = self.pinched = False
        self.left_pinch = False
        self.last_choice = self.last_right = None
        self.thumb_open = None
        self.candidate = None
        self.progress = 0
        self.state = State.ACTIVE

    def select(self, mode):
        self.stop()
        self.mode = mode
        self.intent.reset()
        self.feedback = self.cfg["modes"][mode]["title"]
        if isinstance(self.intent, Mouse):
            self.mac.ready()
        self.armed = self.intent.system
        self.feedback = self.intent.enter() or self.feedback

    def hold(self, name, now, delay):
        if self.candidate != name:
            self.candidate, self.since = name, now
        self.progress = min(1.0, (now - self.since) / delay)
        return self.progress >= 1

    def key(self, key, shape):
        keys = self.cfg["keys"]
        if key in self.intents:
            self.select(key)
        elif key == keys["reload"]:
            cfg = load()
            self.stop()
            self.cfg = cfg
            by_type = {type(i): i for i in self.intents.values()}
            self.intents = {
                k: by_type[INTENTS[r["intent"]]] for k, r in cfg["modes"].items()
            }
            drawing = by_type[Drawing]
            drawing.white = cfg["drawing"]["background"] == "white"
            drawing.color %= len(cfg["drawing"]["colors_bgr"])
            for intent in self.intents.values():
                intent.cfg = cfg
            self.select(self.mode)
            self.feedback = "Configuration rechargée"
        else:
            self.feedback = (
                self.intent.key(key, self.armed, ROOT, shape) or self.feedback
            )

    def navigate(self, f):
        nav = self.cfg["navigation"]
        choice = None
        fist = f.left_pose == "0000" and np.linalg.norm(
            f.left[8] - f.left[0]
        ) < 1.45 * np.linalg.norm(f.left[9] - f.left[0])
        if (
            f.left is not None
            and f.hand is None
            and (not self.left_pinch or (fist and not f.left_draw))
        ):
            p = f.left
            spread = np.linalg.norm(p[4] - p[5]) / max(
                np.linalg.norm(p[0] - p[9]), 1e-6
            )
            margin = (
                0
                if self.thumb_open is None
                else nav["thumb_margin"] * (-1 if self.thumb_open else 1)
            )
            thumb = self.thumb_open = spread > nav["thumb_spread"] + margin
            open_hand = finger_pose(p, nav["open_cosine"]) == "1111"
            pose = "1111" if open_hand else f.left_pose
            for mode, rule in self.cfg["modes"].items():
                if rule.get("alternate") == pose or (
                    matches(rule, pose, False, 1) and rule.get("thumb", thumb) == thumb
                ):
                    choice = mode
                    break
        if not choice:
            if (
                f.hand is None
                and self.last_choice is not None
                and f.now - self.last_choice < self.cfg["tracking"]["grace"]
                and not self.left_pinch
            ):
                return False
            self.thumb_open = None
            self.state, self.candidate, self.progress = State.ACTIVE, None, 0
        elif self.state != State.LOCKED or choice != self.candidate:
            self.state = State.SELECTING
            if self.hold(choice, f.now, nav["select_hold"]):
                self.select(choice)
                self.state, self.candidate, self.progress = State.LOCKED, choice, 1
        if choice:
            self.last_choice = f.now
        return bool(choice)

    def step(self, hands, shape, now):
        h, w = shape[:2]
        f = Frame(now, list(hands.values()), w, h)
        t = self.cfg["tracking"]
        drawing = isinstance(self.intent, Drawing)
        thresholds = self.cfg["drawing"] if drawing else t

        def ratio(p):
            if drawing:
                # Une superposition en 2D seule ne suffit pas à fermer la pince.
                scale = max(np.linalg.norm(p[0] - p[9]), 1e-6)
                if np.linalg.norm(p[8] - p[0]) < thresholds["min_reach"] * scale:
                    return float("inf")
                if abs(p[4, 2] - p[8, 2]) > thresholds["depth_limit"] * scale:
                    return float("inf")
                return float(
                    np.linalg.norm(p[4, :2] - p[8, :2])
                    / max(np.linalg.norm(p[0] - p[9]), 1e-6)
                )
            return pinch_ratio(p)

        f.hand, f.left = hands.get("Right"), hands.get("Left")
        if self.cfg["navigation"]["swap_hands"]:
            f.hand, f.left = f.left, f.hand
        if f.left is not None:
            f.left_pose = finger_pose(f.left, t["finger_cosine"])
            self.left_pinch = (
                ratio(f.left)
                < thresholds["pinch_off" if self.left_pinch else "pinch_on"]
            )
            f.left_draw = matches(
                self.cfg["bindings"]["draw"], f.left_pose, self.left_pinch, len(hands)
            )
        else:
            self.left_pinch = False
        if drawing and self.intent.erasing and f.hand is None:
            f.left_draw = False
        elif self.navigate(f):
            self.intent.reset()
            return f
        if f.hand is not None:
            self.last_right = now
            f.pose = finger_pose(f.hand, t["finger_cosine"])
            f.ratio = ratio(f.hand)
            self.pinched = f.pinch = (
                f.ratio < thresholds["pinch_off" if self.pinched else "pinch_on"]
            )
            f.active = {
                name
                for name, rule in self.cfg["bindings"].items()
                if rule["mode"] == self.mode
                and matches(rule, f.pose, f.pinch, len(hands))
            }
        else:
            self.pinched = False
            if not isinstance(self.intent, Drawing):
                if self.last_right is not None and now - self.last_right <= t["grace"]:
                    if isinstance(self.intent, Mouse):
                        self.intent.pause(now)
                    return f
                self.intent.reset()
                return f
        f.armed = self.armed
        self.feedback = self.intent.update(f) or self.feedback
        return f
