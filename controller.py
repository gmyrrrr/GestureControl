"""Gesture state machine. All times are monotonic seconds."""
from dataclasses import dataclass, field
from enum import Enum, auto
import json
from pathlib import Path
import numpy as np

from hand_tracking import finger_pose, pinch_ratio, matches
from intents.cube import Cube
from intents.shazam import Shazam
from intents.drawing import Drawing
from intents.mouse import Mouse
from intents.volume import Volume
from intents.voice import Voice

ROOT = Path(__file__).resolve().parent
INTENTS = dict(mouse=Mouse, drawing=Drawing, volume=Volume, shazam=Shazam, cube=Cube, voice=Voice)


def load(path=ROOT/'gestures.json'):
    cfg = json.loads(path.read_text())
    t, d, m, v, n = (cfg[k] for k in ('tracking', 'drawing', 'mouse', 'volume', 'navigation'))
    if not (0 < t['pinch_on'] < t['pinch_off'] and 0 < t['smoothing'] <= 1
            and v['min_ratio'] < v['max_ratio'] and 0 <= m['thumb_release'] < m['thumb_click']
            and m['speed'] > 0 and m['axis_ratio'] >= 1 and 0 < m['scroll_deadzone'] < .5
            and m['gain'] > 0 and m['radius'] > 0 and m['scroll_delay'] >= 0
            and 0 < d['pinch_on'] < d['pinch_off']):
        raise ValueError('Seuils de suivi, souris ou volume invalides')
    if any(len(color) != 3 or any(type(ch) is not int or not 0 <= ch <= 255 for ch in color)
           for color in d['colors_bgr']):
        raise ValueError('Couleur BGR invalide')
    if any(type(d[k]) is not int for k in ('width','max_width','eraser_width')):
        raise ValueError('Les largeurs doivent être entières')
    if not d['colors_bgr'] or not 1 <= d['width'] <= d['max_width'] or d['eraser_width'] < 1:
        raise ValueError('Palette ou largeur invalide')
    modes = cfg['modes']
    if (len(modes) != len(INTENTS) or {r['intent'] for r in modes.values()} != INTENTS.keys()
            or cfg['start'] not in modes):
        raise ValueError('Modes invalides')
    for rule in [*cfg['bindings'].values(), *cfg['modes'].values()]:
        pose = rule.get('pose', '****')
        if (len(pose) != 4 or set(pose)-set('01*') or rule.get('mode',cfg['start']) not in modes
                or rule.get('hold', 1) <= 0):
            raise ValueError(f'Geste invalide {rule}')
    if n['select_hold'] <= 0:
        raise ValueError('Durée invalide')
    return cfg


class State(Enum):
    ACTIVE = auto()
    SELECTING = auto()
    LOCKED = auto()


@dataclass
class Frame:
    now: float
    hands: list
    width: int
    height: int
    hand: object = None
    pose: str = '----'
    ratio: float = 0.
    pinch: bool = False
    active: set = field(default_factory=set)
    armed: bool = False
    left: object = None
    left_pose: str = "----"
    left_draw: bool = False


class Controller:
    def __init__(self, cfg, mac):
        self.cfg, self.mac = cfg, mac
        self.intents = {k: INTENTS[r['intent']](cfg, mac) for k, r in cfg['modes'].items()}
        self.mode = cfg['start']
        self.feedback = 'Prêt'
        self.stop()
        self.armed = self.intent.system

    @property
    def intent(self):
        return self.intents[self.mode]

    def stop(self):
        self.intent.reset()
        self.armed = self.pinched = False
        self.left_pinch = False
        self.candidate = None
        self.progress = 0
        self.state = State.ACTIVE

    def select(self, mode):
        self.stop()
        self.mode = mode
        self.intent.reset()
        self.feedback = self.cfg['modes'][mode]['title']
        if isinstance(self.intent, Mouse):
            self.mac.ready()
        self.armed = self.intent.system
        self.feedback = self.intent.enter() or self.feedback

    def hold(self, name, now, delay):
        if self.candidate != name:
            self.candidate, self.since = name, now
        self.progress = min(1., (now-self.since)/delay)
        return self.progress >= 1

    def key(self, key, shape):
        keys = self.cfg['keys']
        if key in self.intents:
            self.select(key)
        elif key == keys['reload']:
            cfg = load()
            self.stop()
            self.cfg = cfg
            by_type = {type(i): i for i in self.intents.values()}
            self.intents = {k: by_type[INTENTS[r['intent']]] for k, r in cfg['modes'].items()}
            drawing = by_type[Drawing]
            drawing.white = cfg['drawing']['background'] == 'white'
            drawing.color %= len(cfg['drawing']['colors_bgr'])
            for intent in self.intents.values():
                intent.cfg = cfg
            self.select(self.mode)
            self.feedback = 'Configuration rechargée'
        else:
            self.feedback = self.intent.key(key, self.armed, ROOT, shape) or self.feedback

    def navigate(self, f):
        nav = self.cfg['navigation']
        choice = None
        if f.left is not None and f.hand is None and not self.left_pinch:
            p = f.left
            spread = np.linalg.norm(p[4]-p[5])/max(np.linalg.norm(p[0]-p[9]), 1e-6)
            thumb = spread > nav['thumb_spread']
            for mode, rule in self.cfg['modes'].items():
                if matches(rule, f.left_pose, False, 1) and rule.get('thumb', thumb) == thumb:
                    choice = mode
                    break
        if not choice:
            self.state, self.candidate, self.progress = State.ACTIVE, None, 0
        elif self.state != State.LOCKED or choice != self.candidate:
            self.state = State.SELECTING
            if self.hold(choice, f.now, nav['select_hold']):
                self.select(choice)
                self.state, self.candidate, self.progress = State.LOCKED, choice, 1
        return bool(choice)

    def step(self, hands, shape, now):
        h, w = shape[:2]
        f = Frame(now, list(hands.values()), w, h)
        t = self.cfg['tracking']
        drawing = isinstance(self.intent, Drawing)
        thresholds = self.cfg['drawing'] if drawing else t

        def ratio(p):
            if drawing:
                # Depth estimates fluctuate when the fingertips occlude each other.
                return float(np.linalg.norm(p[4,:2]-p[8,:2])/max(np.linalg.norm(p[0]-p[9]), 1e-6))
            return pinch_ratio(p)

        f.hand, f.left = hands.get('Right'), hands.get('Left')
        if self.cfg['navigation']['swap_hands']:
            f.hand, f.left = f.left, f.hand
        if f.left is not None:
            f.left_pose = finger_pose(f.left, t['finger_cosine'])
            self.left_pinch = ratio(f.left) < thresholds['pinch_off' if self.left_pinch else 'pinch_on']
            f.left_draw = matches(self.cfg['bindings']['draw'], f.left_pose, self.left_pinch, len(hands))
        else:
            self.left_pinch = False
        if self.navigate(f):
            self.intent.reset()
            return f
        if f.hand is not None:
            f.pose = finger_pose(f.hand, t['finger_cosine'])
            f.ratio = ratio(f.hand)
            self.pinched = f.pinch = f.ratio < thresholds['pinch_off' if self.pinched else 'pinch_on']
            f.active = {name for name, rule in self.cfg['bindings'].items()
                        if rule['mode'] == self.mode and matches(rule, f.pose, f.pinch, len(hands))}
        else:
            self.pinched = False
            if not isinstance(self.intent, Drawing):
                self.intent.reset()
                return f
        f.armed = self.armed
        self.feedback = self.intent.update(f) or self.feedback
        return f
