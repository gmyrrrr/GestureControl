class Intent:
    system = False
    detail = ""

    def __init__(self, cfg, mac):
        self.cfg, self.mac = cfg, mac
        self.reset()

    def reset(self):
        self.started = {}
        self.sent = {}
        self.origin = None

    def held(self, name, frame, seconds):
        if name not in frame.active:
            self.started.pop(name, None)
            return False
        return frame.now - self.started.setdefault(name, frame.now) >= seconds

    def ready(self, name, now, interval):
        if now - self.sent.get(name, float('-inf')) < interval:
            return False
        self.sent[name] = now
        return True

    def swipe(self, f, name, send):
        if name not in f.active:
            self.origin = None
            return
        t = self.cfg['tracking']
        x = f.hand[0, 0] / f.width
        if self.origin is None or f.now - self.origin[1] > t['swipe_seconds']:
            self.origin = x, f.now
        dx = x - self.origin[0]
        if abs(dx) >= t['swipe_distance']:
            self.origin = x, f.now
            if self.ready(name, f.now, self.cfg['mouse']['swipe_cooldown']):
                return send(dx) if f.armed else 'Aperçu · balayage détecté'

    def render(self, image):
        return image

    def key(self, key, armed, root, shape):
        pass
