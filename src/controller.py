"""Select modes with the left hand and dispatch gestures to the active mode. Times are in seconds."""

from enum import Enum, auto

import numpy as np

from .frame import Frame
from .gestures import Clap, DoubleFist, LeftClick
from .hand_tracking import finger_pose, matches
from .intents import INTENTS, Drawing, Mouse
from .paths import ROOT
from .pause import PauseGesture, Phase
from .settings import load


class State(Enum):
    """Process gestures, wait for a selection or lock the choice until release."""

    ACTIVE = auto()
    SELECTING = auto()
    LOCKED = auto()


class Controller:
    def __init__(self, cfg, mac):
        self.cfg, self.mac = cfg, mac
        self.intents = {
            k: INTENTS[r["intent"]](cfg, mac) for k, r in cfg["modes"].items()
        }
        self.away = self.paused = False
        self.toggle = PauseGesture()
        self.quit_requested = False
        self.home_request = 0
        self.refresh_modes()
        self.mode = self.fallback_mode(cfg["start"])
        self.feedback = "Ready"
        self.stop()
        self.enable_mode()

    @property
    def intent(self):
        return self.intents[self.mode]

    def refresh_modes(self):
        # Snapshots only copy the active intent, so keep menu availability separately.
        self.disabled = frozenset(
            key for key, intent in self.intents.items() if not intent.available()
        )

    def fallback_mode(self, mode):
        if mode not in self.disabled:
            return mode
        return next(
            key for key, intent in self.intents.items() if isinstance(intent, Mouse)
        )

    def enable_mode(self):
        if self.paused:
            return
        self.armed = self.intent.system
        if isinstance(self.intent, Mouse) and not self.mac.can_control():
            self.wait_for_access()

    def wait_for_access(self):
        self.intent.reset()
        self.armed = False
        self.access_pending = True
        self.next_check = 0.0
        self.feedback = "Mouse blocked · allow this launcher in macOS Accessibility"

    def set_workspace(self, away):
        if self.away == away:
            return
        self.away = away
        self.select(next(k for k, v in self.intents.items() if isinstance(v, Mouse)))
        if away and self.armed:
            self.feedback = "Mouse locked · double right fist to return"

    def stop(self):
        self.clap = Clap()
        self.double_fist = DoubleFist()
        self.left_click = LeftClick()
        self.access_pending = False
        self.intent.reset()
        self.armed = self.pinched = False
        self.since = self.next_check = None
        self.left_pinch = False
        self.last_choice = self.last_right = None
        self.thumb_open = None
        self.candidate = None
        self.progress = 0
        self.state = State.ACTIVE

    def select(self, mode):
        if mode in self.disabled:
            title = self.cfg["modes"][mode]["title"]
            self.feedback = f"{title} unavailable · install and press R"
            return
        if self.away and not isinstance(self.intents[mode], Mouse):
            return
        self.stop()
        self.mode = mode
        self.intent.reset()
        self.feedback = self.cfg["modes"][mode]["title"]
        self.enable_mode()
        self.feedback = self.intent.enter() or self.feedback

    def hold(self, name, now, delay):
        if self.candidate != name:
            self.candidate, self.since = name, now
        self.progress = min(1.0, (now - self.since) / delay)
        return self.progress >= 1

    def toggle_pause(self):
        self.paused = not self.paused
        self.stop()
        self.enable_mode()
        if not self.access_pending:
            self.feedback = "Paused" if self.paused else "Resumed"

    @property
    def double_clap(self):
        return self.cfg["modes"][self.mode].get("double_clap", False)

    @property
    def status(self):
        if self.toggle.phase == Phase.WAIT_RELEASE:
            return ("PAUSED" if self.paused else "RESUMING") + " · lower right pinky"
        if self.paused:
            return "PAUSED · right pinky to resume"
        if self.clap.first_clap is not None:
            return "Clap again to quit"
        if self.clap.contact is not None and not self.double_clap:
            return "Separate hands to quit"
        return self.feedback

    def key(self, key, shape):
        keys = self.cfg["keys"]
        if key in ("workspace:away", "workspace:home"):
            self.set_workspace(key == "workspace:away")
        elif key == keys["pause"]:
            self.toggle = PauseGesture()
            self.toggle_pause()
        elif self.paused or self.toggle.phase == Phase.WAIT_RELEASE:
            return
        elif key in self.intents:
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
            self.refresh_modes()
            self.select(self.fallback_mode(self.mode))
            if not self.access_pending:
                self.feedback = "Settings reloaded"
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
                if mode in self.disabled:
                    continue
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
        if self.access_pending and now >= self.next_check:
            self.next_check = now + 0.75
            if self.mac.can_control():
                self.intent.reset()
                self.access_pending = False
                self.armed = True
                self.feedback = "Mouse ready · raise your index finger"
        f = Frame.observe(hands, shape, now, self.cfg)
        t = self.cfg["tracking"]
        drawing = isinstance(self.intent, Drawing)
        pause = self.cfg["pause"]
        if self.toggle.update(f.pose, now, pause):
            self.toggle_pause()
        if self.paused or self.toggle.phase != Phase.READY:
            return f
        if isinstance(self.intent, Mouse):
            self.intent.refine_pose(f)
        thresholds = self.intent.pinch_settings
        if f.left is not None:
            self.left_pinch = (
                self.intent.measure_pinch(f.left)
                < thresholds["pinch_off" if self.left_pinch else "pinch_on"]
            )
            f.left_draw = matches(
                self.cfg["bindings"]["draw"], f.left_pose, self.left_pinch, len(hands)
            )
        else:
            self.left_pinch = False
        if self.quit_requested or self.clap.update(
            f, self.cfg, double=self.double_clap
        ):
            self.quit_requested = True
            return f
        if self.clap.contact is not None and not self.double_clap:
            return f
        if isinstance(self.intent, Mouse):
            if f.hand is not None and self.double_fist.update(
                f.pose, now, self.cfg["mouse"]
            ):
                self.home_request += 1
                self.feedback = "Returning to Gesture Studio"
                self.intent.reset()
                return f
            if self.left_click.update(f, self.away, self.cfg):
                self.intent.pause(now)
                if self.armed and self.left_click.fired:
                    try:
                        self.feedback = self.mac.click_at(
                            tuple(self.mac.ready().position())
                        )
                    except PermissionError:
                        self.wait_for_access()
                return f
            # Both open hands may be preparing to clap, not swiping desktops.
            if f.left_pose.count("1") >= 3 and f.pose.count("1") >= 3:
                self.intent.reset()
                return f
        if drawing and self.intent.erasing and f.hand is None:
            f.left_draw = False
        elif not self.away and self.navigate(f):
            self.intent.reset()
            return f
        if f.hand is not None:
            self.last_right = now
            f.ratio = self.intent.measure_pinch(f.hand)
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
        if not self.access_pending:
            try:
                self.feedback = self.intent.update(f) or self.feedback
            except PermissionError:
                if not isinstance(self.intent, Mouse):
                    raise
                self.wait_for_access()
        return f
