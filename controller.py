"""Gesture state machine. All times are monotonic seconds."""
from dataclasses import dataclass, field
from enum import Enum, auto
import json
from pathlib import Path
import numpy as np

from hand_tracking import finger_pose, pinch_ratio, matches
from intents.cube import Cube
from intents.desktop import Desktop
from intents.drawing import Drawing
from intents.mouse import Mouse
from intents.volume import Volume

ROOT = Path(__file__).resolve().parent
MODES = {'1': Volume, '2': Mouse, '3': Desktop, '4': Cube, '5': Drawing}


def load(path=ROOT/'gestures.json'):
    cfg = json.loads(path.read_text())
    t, d, m, v, n = (cfg[k] for k in ('tracking', 'drawing', 'mouse', 'volume', 'navigation'))
    if not (0 < t['pinch_on'] < t['pinch_off'] and 0 < t['smoothing'] <= 1
            and v['min_ratio'] < v['max_ratio'] and 0 <= m['margin'] < .5
            and 0 < m['slow'] <= m['fast'] <= 1 and m['acceleration'] > 0):
        raise ValueError('Seuils de suivi, souris ou volume invalides')
    if any(len(color) != 3 or any(type(ch) is not int or not 0 <= ch <= 255 for ch in color)
           for color in d['colors_bgr']):
        raise ValueError('Couleur BGR invalide')
    if any(type(d[k]) is not int for k in ('width','max_width','eraser_width')):
        raise ValueError('Les largeurs doivent être entières')
    if not d['colors_bgr'] or not 1 <= d['width'] <= d['max_width'] or d['eraser_width'] < 1:
        raise ValueError('Palette ou largeur invalide')
    if cfg['modes'].keys() != MODES.keys() or cfg['start'] not in MODES:
        raise ValueError('Modes invalides')
    for rule in [*cfg['bindings'].values(), *cfg['modes'].values(), n['menu'], n['arm']]:
        pose = rule.get('pose', '****')
        if (len(pose) != 4 or set(pose)-set('01*') or rule.get('mode','1') not in MODES
                or rule.get('hold', 1) <= 0):
            raise ValueError(f'Geste invalide {rule}')
    if min(n['select_hold'], n['release'], n['timeout'], n['disarm_after']) <= 0:
        raise ValueError('Durée invalide')
    return cfg


class State(Enum):
    ACTIVE = auto()
    MENU = auto()
    RELEASE = auto()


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


class Controller:
    def __init__(self, cfg, mac):
        self.cfg, self.mac = cfg, mac
        self.intents = {key: cls(cfg, mac) for key, cls in MODES.items()}
        self.mode = cfg['start']
        self.feedback = 'Prêt'
        self.last_seen = None
        self.stop()

    @property
    def intent(self):
        return self.intents[self.mode]

    def stop(self):
        self.intent.reset()
        self.armed = self.pinched = False
        self.wrist = self.candidate = None
        self.progress = 0
        self.state = State.ACTIVE

    def select(self, mode):
        self.stop()
        self.mode = mode
        self.intent.reset()
        self.feedback = self.cfg['modes'][mode]['title']

    def toggle(self):
        if not self.intent.system:
            return
        if not self.armed and isinstance(self.intent, (Mouse, Desktop)):
            self.mac.ready()
        self.intent.reset()
        self.armed = not self.armed
        self.feedback = 'Commandes Mac activées' if self.armed else 'Aperçu uniquement'

    def hold(self, name, now, delay):
        if self.candidate != name:
            self.candidate, self.since = name, now
        self.progress = min(1., (now-self.since)/delay)
        return self.progress >= 1

    def key(self, key, shape):
        keys = self.cfg['keys']
        if key in MODES:
            self.select(key)
        elif key == keys['reload']:
            cfg = load()
            self.stop()
            self.cfg = cfg
            drawing = self.intents['5']
            drawing.white = cfg['drawing']['background'] == 'white'
            drawing.color %= len(cfg['drawing']['colors_bgr'])
            for intent in self.intents.values():
                intent.cfg = cfg
            self.feedback = 'Configuration rechargée'
        elif self.state == State.ACTIVE:
            if key == keys['arm']:
                self.toggle()
            else:
                self.feedback = self.intent.key(key, self.armed, ROOT, shape) or self.feedback

    def step(self, hands, shape, now):
        h, w = shape[:2]
        f = Frame(now, hands, w, h)
        nav, t = self.cfg['navigation'], self.cfg['tracking']
        if self.last_seen is not None and now-self.last_seen >= nav['disarm_after'] and self.armed:
            self.stop()
            self.feedback = 'Suivi perdu · Mac désactivé'
        if self.state == State.MENU and now >= self.deadline:
            self.select(self.mode)
        if hands:
            self.last_seen = now
            if self.wrist is None:
                f.hand = max(hands, key=lambda p: np.linalg.norm(p[0]-p[9]))
            else:
                f.hand = min(hands, key=lambda p: np.linalg.norm(p[0,:2]-self.wrist))
            self.wrist = f.hand[0,:2].copy()
            f.pose = finger_pose(f.hand, t['finger_cosine'])
            f.ratio = pinch_ratio(f.hand)
            self.pinched = f.pinch = f.ratio < t['pinch_off' if self.pinched else 'pinch_on']
        else:
            self.wrist, self.pinched = None, False
            self.intent.reset()

        def seen(rule):
            return len(hands) == 1 and matches(rule, f.pose, f.pinch, len(hands))

        if self.state == State.RELEASE:
            if seen(self.locked):
                self.since = now
            elif now-self.since >= nav['release']:
                self.state = State.ACTIVE
            return f

        if self.state == State.MENU:
            for mode, rule in self.cfg['modes'].items():
                if seen(rule):
                    if self.hold(mode, now, nav['select_hold']):
                        self.select(mode)
                        self.locked, self.since, self.state = rule, now, State.RELEASE
                    return f
            self.candidate, self.progress = None, 0
            return f

        for action in ('menu', 'arm'):
            if action == 'arm' and not self.intent.system:
                continue
            rule = nav[action]
            if seen(rule):
                self.intent.reset()
                if self.hold(action, now, rule['hold']):
                    if action == 'menu':
                        self.stop()
                        self.state, self.deadline = State.MENU, now + nav['timeout']
                        self.feedback = 'Choisis un mode'
                    else:
                        self.toggle()
                        self.locked, self.since, self.state = rule, now, State.RELEASE
                        self.candidate, self.progress = None, 0
                return f
        self.candidate, self.progress = None, 0
        if hands:
            f.active = {name for name, rule in self.cfg['bindings'].items()
                        if rule['mode'] == self.mode and matches(rule, f.pose, f.pinch, len(hands))}
            f.armed = self.armed
            self.feedback = self.intent.update(f) or self.feedback
        return f
