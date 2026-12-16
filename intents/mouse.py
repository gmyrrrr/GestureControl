import numpy as np
from .base import Intent


class Mouse(Intent):
    system = True

    def reset(self):
        super().reset()
        self.cursor = None
        self.clicking = False

    def update(self, f):
        c = self.cfg['mouse']
        message = self.swipe(f, 'tabs', lambda dx: self.mac.tabs(dx, c))
        click = 'click' in f.active
        edge = click and not self.clicking
        self.clicking = click
        if not f.armed or 'tabs' in f.active:
            return message
        if 'pointer' in f.active or click:
            # Freeze an established cursor during the pinch to avoid click drift.
            if not click or self.cursor is None:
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
            if edge:
                return self.mac.click()
        else:
            self.cursor = None
            if 'scroll' in f.active:
                offset = .5 - f.hand[8, 1]/f.height
                if abs(offset) > c['scroll_deadzone'] and self.ready('scroll', f.now, c['scroll_interval']):
                    return self.mac.scroll(1 if offset > 0 else -1)

    def key(self, key, armed, root, shape):
        if armed and key == self.cfg['keys']['test']:
            return self.mac.test_mouse()
