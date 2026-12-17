"""Represent a single camera observation before dispatch to a mode."""

from dataclasses import dataclass, field

from .hand_tracking import finger_pose


@dataclass
class Frame:
    """Observations and gestures passed to the active mode for one frame."""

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

    @classmethod
    def observe(cls, hands, shape, now, cfg):
        height, width = shape[:2]
        frame = cls(now, list(hands.values()), width, height)
        frame.hand, frame.left = hands.get("Right"), hands.get("Left")
        if cfg["navigation"]["swap_hands"]:
            frame.hand, frame.left = frame.left, frame.hand
        threshold = cfg["tracking"]["finger_cosine"]
        if frame.hand is not None:
            frame.pose = finger_pose(frame.hand, threshold)
        if frame.left is not None:
            frame.left_pose = finger_pose(frame.left, threshold)
        return frame
