import numpy as np
from .base import Intent


class Mouse(Intent):
    system = True

    def reset(self):
        super().reset()
        self.fingers = []
        self.axis = None
        self.last = None
        self.thumb = None
        self.pressed = False
        self.detail = 'Index · direction'

    def two_fingers(self, f):
        c, t = self.cfg['mouse'], self.cfg['tracking']
        # Measure travel, not position. A stationary hand never scrolls.
        point = f.hand[[8, 12], :2].mean(axis=0)
        self.fingers = [(time, pos) for time, pos in self.fingers
                        if f.now-time <= t['swipe_seconds']]
        if not self.fingers:
            self.axis = None
        self.fingers.append((f.now, point))
        dx, dy = point-self.fingers[0][1]
        ratio = c['axis_ratio']
        if self.axis is None:
            if 'tabs' in f.active and abs(dx) >= t['swipe_distance']*f.width and abs(dx) > ratio*abs(dy):
                self.axis = 'tabs'
                if self.ready('tabs', f.now, c['swipe_cooldown']):
                    return self.mac.tabs(dx, c)
            elif 'scroll' in f.active and abs(dy) >= c['scroll_deadzone']*f.height and abs(dy) > ratio*abs(dx):
                self.axis = 'scroll'
        if self.axis == 'scroll' and abs(dy) >= c['scroll_deadzone']*f.height:
            if self.ready('scroll', f.now, c['scroll_interval']):
                self.fingers = [(f.now, point)]
                return self.mac.scroll(c['scroll_steps'] if dy < 0 else -c['scroll_steps'])

    def update(self, f):
        c = self.cfg['mouse']
        message = self.swipe(f, 'desktop', self.mac.desktop)
        if not f.armed:
            return message
        two = bool({'tabs', 'scroll'} & f.active)
        if not two:
            self.fingers.clear()
            self.axis = None
        if 'pointer' not in f.active:
            self.last = self.thumb = None
            self.pressed = False
            self.detail = 'Curseur arrêté'
            if two:
                self.path.clear()
                return self.two_fingers(f)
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
