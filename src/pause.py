"""Control pause and release timing independently of tracking and mode actions."""

from enum import Enum, auto


class Phase(Enum):
    READY = auto()
    HOLDING = auto()
    WAIT_RELEASE = auto()


class PauseGesture:
    """Emit one toggle per hold. Consume transition frames on both edges."""

    def __init__(self):
        self.phase = Phase.READY
        self.since = self.last_seen = self.release_since = None
        self.missing = False

    def update(self, pose, now, cfg):
        matching = pose == cfg["pose"]
        if self.phase == Phase.WAIT_RELEASE:
            if matching:
                self.release_since = None
            else:
                missing = pose == "----"
                if self.release_since is None or missing != self.missing:
                    self.missing = missing
                    self.release_since = now
                # A lost hand is weaker evidence of release than a visible new pose.
                delay = cfg["hold"] if missing else cfg["release"]
                if now - self.release_since >= delay:
                    self.phase = Phase.READY
            return False

        if not matching:
            if self.last_seen is not None and now - self.last_seen >= cfg["release"]:
                self.phase = Phase.READY
            return False

        if self.phase == Phase.READY or now - self.last_seen > cfg["max_frame_gap"]:
            self.phase = Phase.HOLDING
            self.since = now
        self.last_seen = now
        if now - self.since < cfg["hold"]:
            return False
        self.phase = Phase.WAIT_RELEASE
        self.release_since = None
        return True
