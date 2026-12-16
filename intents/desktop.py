from .base import Intent


class Desktop(Intent):
    system = True

    def update(self, f):
        if f.armed and self.trigger('shazam', f):
            return self.mac.shazam(self.cfg['shazam'])
        return self.swipe(f, 'desktop', self.mac.desktop)

    def key(self, key, armed, root, shape):
        if armed and key == self.cfg['keys']['launch']:
            return self.mac.shazam(self.cfg['shazam'])
