import numpy as np
from .base import Intent


class Mouse(Intent):
    system = True

    def reset(self):
        super().reset()
        self.last = None
        self.thumb = None
        self.pressed = False
        self.detail = 'Index · direction'

    def update(self, f):
        c = self.cfg['mouse']
        message = self.swipe(f, 'tabs', lambda dx: self.mac.tabs(dx, c))
        if not f.armed:
            return message
        if 'pointer' not in f.active:
            self.last = self.thumb = None
            self.pressed = False
            self.detail = 'Curseur arrêté'
            if 'scroll' in f.active:
                offset = .5 - f.hand[8, 1]/f.height
                if abs(offset) > c['scroll_deadzone'] and self.ready('scroll', f.now, c['scroll_interval']):
                    return self.mac.scroll(1 if offset > 0 else -1)
            return message

        p = f.hand
        palm = max(np.linalg.norm(p[0]-p[9]), 1e-6)
        spread = np.linalg.norm(p[4]-p[5])/palm
        if self.thumb is None:
            self.thumb = spread
        self.thumb = min(self.thumb, spread)
        delta = spread-self.thumb
        dt = min(.08, f.now-self.last) if self.last is not None else 0
        self.last = f.now
        gui = self.mac.ready()
        if delta <= c['thumb_release']:
            self.pressed = False
        if delta >= c['thumb_click'] and not self.pressed:
            self.pressed = True
            if self.ready('click', f.now, c['click_interval']):
                self.detail = 'Clic · ramener le pouce'
                return self.mac.click_at(tuple(gui.position()))
        if self.pressed or delta > c['thumb_release']:
            return

        # Index direction relative to its knuckle, independent of wrist position.
        direction = (p[8,:2]-p[5,:2])/palm
        direction[np.abs(direction) < c['deadzone']] = 0
        direction /= max(1., np.linalg.norm(direction))
        self.detail = 'Index · direction'
        if dt and direction.any():
            size = np.array(gui.size())
            target = np.array(gui.position()) + dt*c['speed']*direction
            self.mac.move(tuple(map(int, np.clip(target.round(), 2, size-3))))

    def key(self, key, armed, root, shape):
        if armed and key == self.cfg['keys']['test']:
            return self.mac.test_mouse()
