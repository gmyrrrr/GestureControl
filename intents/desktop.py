from .base import Intent


class Desktop(Intent):
    system = True

    def reset(self):
        super().reset()
        self.fired = False

    def update(self, f):
        if 'shazam' not in f.active:
            self.fired = False
        if self.held('shazam', f, self.cfg['bindings']['shazam']['hold']) and f.armed and not self.fired:
            self.fired = True
            return self.mac.shazam(self.cfg['shazam'])
        return self.swipe(f, 'desktop', self.mac.desktop)

    def key(self, key, armed, root, shape):
        if armed and key == self.cfg['keys']['launch']:
            return self.mac.shazam(self.cfg['shazam'])
