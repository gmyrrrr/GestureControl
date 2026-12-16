import numpy as np
from .base import Intent


class Mouse(Intent):
    system = True

    def reset(self):
        super().reset()
        self.cursor = None
        self.history = []

    def update(self, f):
        c = self.cfg['mouse']
        message = self.swipe(f, 'tabs', lambda dx: self.mac.tabs(dx, c))
        if not f.armed:
            return message
        if 'click' in f.active and self.history:
            last = self.history[-1][0]
            anchor = self.history[0][1]
            self.history.clear()
            if f.now-last <= c['tap_window'] and self.ready('click', f.now, c['tap_cooldown']):
                self.cursor = anchor.copy()
                return self.mac.click_at(tuple(map(int, anchor)))
        if 'pointer' in f.active:
            size = np.array(self.mac.ready().size())
            pos = f.hand[8, :2] / [f.width, f.height]
            m = c['margin']
            target = np.clip((pos-m)/(1-2*m), .005, .995) * size
            if self.cursor is None:
                self.cursor = target
            delta = target - self.cursor
            speed = min(1., np.linalg.norm(delta/size)/c['acceleration'])
            self.cursor += delta * (c['slow'] + speed*(c['fast']-c['slow']))
            self.mac.move(tuple(map(int, self.cursor)))
            self.history = [p for p in self.history if f.now-p[0] <= c['tap_history']]
            self.history.append((f.now, self.cursor.copy()))
        elif 'click' not in f.active and not (f.pinch and f.pose == '1000'):
            self.history.clear()
            self.cursor = None
            if 'scroll' in f.active:
                offset = .5 - f.hand[8, 1]/f.height
                if abs(offset) > c['scroll_deadzone'] and self.ready('scroll', f.now, c['scroll_interval']):
                    return self.mac.scroll(1 if offset > 0 else -1)

        return message

    def key(self, key, armed, root, shape):
        if armed and key == self.cfg['keys']['test']:
            return self.mac.test_mouse()
