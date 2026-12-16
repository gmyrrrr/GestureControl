"""Resizable Tk view. Capture and inference never run on the UI thread."""
import tkinter as tk
import cv2
from PIL import Image, ImageTk
from controller import State
from intents.drawing import Drawing
from intents.volume import Volume

BG, PANEL, INK, MUTED, MINT, GOLD = '#10141c','#1a202c','#f2f6ff','#aab7ca','#62edc3','#ffcb78'


class Studio:
    def __init__(self, root, controller):
        self.root, self.ctrl = root, controller
        cfg = controller.cfg['window']
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        w, h = int(sw*cfg['width']), int(sh*cfg['height'])
        root.title('Gesture Studio')
        root.geometry(f'{w}x{h}+{(sw-w)//2}+{(sh-h)//2}')
        root.minsize(min(800, sw), min(540, sh))
        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.canvas.create_text(w/2, h/2, text='Initialisation de la caméra…', fill=MINT)
        self.photo = None

    def show(self, image, f, fps):
        c, ctrl = self.canvas, self.ctrl
        menu = ctrl.state == State.MENU
        cfg, intent = ctrl.cfg, ctrl.intent
        modes, nav, keys = cfg['modes'], cfg['navigation'], cfg['keys']
        w, h = c.winfo_width(), c.winfo_height()
        if min(w,h) < 10:
            return
        c.delete('all')
        side = min(410, max(310, int(.31*w)))
        split = w-side
        unit = min(1.35, h/690, side/350)

        def label(x, y, s, size=15, color=INK, bold=False, **kw):
            c.create_text(x, y, text=s, anchor='w', fill=color,
                          font=('Helvetica', -round(size*unit), 'bold' if bold else 'normal'), **kw)

        def bar(x, y, length, fraction, color=MINT):
            c.create_rectangle(x,y,x+length,y+5,fill='#354052',outline='')
            c.create_rectangle(x,y,x+length*fraction,y+5,fill=color,outline='')

        c.create_rectangle(split,0,w,h,fill=PANEL,outline='')
        label(20, 30, 'GESTURE   /   STUDIO', 17, MINT, True)
        label(split-114, 30, f'{fps:.0f}  FPS', 13, MUTED)
        ih, iw = image.shape[:2]
        scale = min((split-32)/iw, (h-148)/ih)
        dims = max(1,int(iw*scale)), max(1,int(ih*scale))
        resized = cv2.resize(image, dims)
        self.photo = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)))
        c.create_image(split/2, (h-30)/2, image=self.photo)
        if isinstance(intent, Volume) and not menu and intent.target is not None:
            mid = split/2
            bottom = (h-30+dims[1])/2 - 12
            c.create_rectangle(mid-150,bottom-62,mid+150,bottom,fill=BG,outline='')
            label(mid-130,bottom-41,intent.detail,16,INK,True)
            bar(mid-130,bottom-22,260,intent.target/100)
            bar(mid-130,bottom-13,260,(intent.actual or 0)/100,GOLD)
        label(20,h-62,'   ·   '.join(f'{k} {v["title"]}' for k,v in modes.items()),14,MUTED)
        label(20,h-28,ctrl.feedback,14,GOLD if ctrl.feedback.startswith('Erreur') else MINT,
              width=split-36)
        x = split+20
        def row(y, s, *args, **kw):
            label(x, y*unit, s, *args, **kw)
        row(36, 'Choisir le mode' if menu else modes[ctrl.mode]['title'], 27, INK, True)
        status = 'MAC ACTIF' if ctrl.armed else 'APERÇU' if intent.system else 'LOCAL'
        if menu:
            status = 'ACTIONS SUSPENDUES'
        row(74, status+'   /   '+(f.pose if f.hands else 'Aucune main'), 14, MINT if ctrl.armed else MUTED, True)
        if menu:
            row(116, f"Maintenir le geste {nav['select_hold']} s", 16, GOLD)
            for i,(key,rule) in enumerate(modes.items()):
                row(164+i*54, f"{rule['title']}   ·   {rule['description']}", 15,
                    MINT if ctrl.candidate == key else INK, True)
        else:
            row(116, intent.detail or 'Gestes du mode', 17, MINT, True)
            if isinstance(intent, Drawing):
                for i,bgr in enumerate(intent.settings['colors_bgr']):
                    left = x+i*min(40,(side-48)/len(intent.settings['colors_bgr']))
                    c.create_oval(left,138*unit,left+21,138*unit+21,fill='#%02x%02x%02x'%tuple(reversed(bgr)),
                                  outline=INK if i == intent.color else PANEL,width=2)
                row(372, f"{keys['colors']} Couleurs   {keys['increase'][0]}/{keys['decrease']} Taille",14,MUTED)
                row(400, f"{keys['undo']} Annuler   {keys['clear']} Effacer   {keys['background']} Fond   {keys['save']} PNG",14,MUTED)
            if isinstance(intent, Volume):
                bar(x,146*unit,side-42,(intent.target or 0)/100)
                bar(x,160*unit,side-42,(intent.actual or 0)/100,GOLD)
            rules = [(k,r) for k,r in cfg['bindings'].items() if r['mode']==ctrl.mode]
            for i,(name,r) in enumerate(rules):
                duration = f"  {r['hold']} s" if 'hold' in r else ''
                row(202+i*44, r['description']+duration,15,MINT if name in f.active else INK,width=side-38)
        row(451, 'NAVIGATION', 13, MUTED, True)
        for i,action in enumerate(['menu','arm']):
            if i and (menu or not intent.system):
                break
            rule = nav[action]
            title = 'Menu' if not i else 'Désactiver' if ctrl.armed else 'Activer'
            row(484+i*60, f"{title}   ·   {rule['hold']} s",15,MINT,True)
            row(507+i*60, rule['description'],15)
        row(602, 'Relâche le geste' if ctrl.state == State.RELEASE else
            'Maintenir…' if ctrl.candidate else 'Une main pour naviguer',14,GOLD)
        bar(x,624*unit,side-42,ctrl.progress)
        row(660, f"{keys['arm']} Mac    {keys['test']} Test    {keys['reload']} Recharger    {keys['quit']} Quitter",13,MUTED)
