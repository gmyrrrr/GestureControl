from datetime import datetime
import cv2
import numpy as np
from hand_tracking import clamp
from .base import Intent


class Drawing(Intent):
    def __init__(self, cfg, mac):
        self.strokes = []
        self.color = 0
        self.white = cfg['drawing']['background'] == 'white'
        self.layer = None
        super().__init__(cfg, mac)

    @property
    def settings(self):
        return self.cfg['drawing']

    @property
    def ink(self):
        palette = self.settings['colors_bgr']
        return tuple(palette[self.color % len(palette)])

    @property
    def detail(self):
        return f"{len(self.strokes)} traits   ·   {self.settings['width']} px"

    def reset(self):
        super().reset()
        self.point = None
        self.kind = None
        self.changed = False

    def update(self, f):
        c = self.settings
        if 'color' not in f.active:
            self.changed = False
        if self.held('color', f, self.cfg['bindings']['color']['hold']) and not self.changed:
            self.changed = True
            self.color = (self.color + 1) % len(c['colors_bgr'])
        erase = self.held('erase', f, c['erase_hold'])
        if not erase and 'draw' not in f.active:
            self.point = self.kind = None
            return
        kind = (None, c['eraser_width']) if erase else (self.ink, c['width'])
        point = f.hand[8, :2]
        if kind != self.kind:
            self.kind = kind
            self.point = point
            self.strokes.append((kind, []))
        self.point = self.point + self.cfg['tracking']['smoothing'] * (point-self.point)
        pts = self.strokes[-1][1]
        xy = tuple(map(int, self.point))
        if not pts or pts[-1] != xy:
            if self.layer is not None:
                self.segment(kind, pts[-1] if pts else xy, xy)
            pts.append(xy)

    def segment(self, kind, a, b):
        color, width = kind
        cv2.line(self.layer, a, b, color or (0, 0, 0), width, cv2.LINE_AA)
        cv2.line(self.mask, a, b, 255 if color else 0, width, cv2.LINE_AA)

    def render(self, image, export=False):
        if self.layer is None or self.layer.shape != image.shape:
            self.layer = np.zeros_like(image)
            self.mask = np.zeros(image.shape[:2], np.uint8)
            for kind, pts in self.strokes:
                for i, point in enumerate(pts):
                    self.segment(kind, pts[max(0, i-1)], point)
        base = np.full_like(image, 255) if export or self.white else image
        # The antialiased ink layer already contains premultiplied colour.
        result = cv2.add(cv2.multiply(base, cv2.cvtColor(255-self.mask, cv2.COLOR_GRAY2BGR),
                                     scale=1/255), self.layer)
        if not export and self.point is not None:
            cv2.circle(result, tuple(map(int, self.point)), max(4, self.kind[1]//2),
                       self.kind[0] or (80, 80, 255), 2)
        return result

    def key(self, key, armed, root, shape):
        keys, c = self.cfg['keys'], self.settings
        self.reset()
        if key in keys['colors']:
            self.color = keys['colors'].index(key) % len(c['colors_bgr'])
        elif key in keys['increase'] + keys['decrease']:
            c['width'] = clamp(c['width'] + (1 if key in keys['increase'] else -1), 1, c['max_width'])
        elif key == keys['undo'] and self.strokes:
            self.strokes.pop()
            self.layer = None
        elif key == keys['clear']:
            self.strokes.clear()
            self.layer = None
        elif key == keys['background']:
            self.white = not self.white
        elif key == keys['save']:
            folder = root/'drawings'
            folder.mkdir(exist_ok=True)
            path = folder/datetime.now().strftime('drawing_%Y%m%d_%H%M%S_%f.png')
            if not cv2.imwrite(str(path), self.render(np.zeros(shape, np.uint8), True)):
                raise OSError('Échec export PNG')
            return path.name
