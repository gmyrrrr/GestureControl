"""Display the camera feed, gesture guide and active mode indicators in Tk."""

import tkinter as tk

import cv2
from PIL import Image, ImageTk

from .intents.drawing import Drawing
from .intents.mouse import Mouse
from .intents.shazam import Shazam
from .intents.volume import Volume

BG, PANEL, INK, MUTED, MINT, GOLD = (
    "#10141c",
    "#1a202c",
    "#f2f6ff",
    "#aab7ca",
    "#62edc3",
    "#ffcb78",
)


class Studio:
    def __init__(self, root, controller, dispatch=None):
        self.root, self.ctrl = root, controller
        cfg = controller.cfg["window"]
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        w, h = int(sw * cfg["width"]), int(sh * cfg["height"])
        root.title("Gesture Studio")
        root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
        root.minsize(min(800, sw), min(540, sh))
        self.canvas = tk.Canvas(root, bg=BG, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.create_text(w / 2, h / 2, text="Starting camera…", fill=MINT)
        self.photo = None
        self.access = tk.Button(
            root, text="Open Accessibility Settings", command=self.open_accessibility
        )
        self.retry = tk.Button(
            root,
            text="Restart recognition",
            command=lambda: (
                dispatch(self.ctrl.cfg["keys"]["retry"]) if dispatch else None
            ),
        )

    def open_accessibility(self):
        from AppKit import NSURL, NSWorkspace

        url = NSURL.URLWithString_(
            "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"
        )
        NSWorkspace.sharedWorkspace().openURL_(url)

    def show(self, image, f, fps):
        c, ctrl = self.canvas, self.ctrl
        cfg, intent = ctrl.cfg, ctrl.intent
        modes, nav, keys = cfg["modes"], cfg["navigation"], cfg["keys"]
        w, h = c.winfo_width(), c.winfo_height()
        if min(w, h) < 10:
            return
        c.delete("all")
        side = min(410, max(310, int(0.31 * w)))
        split = w - side
        unit = min(1.35, h / 690, side / 350)

        if ctrl.access_pending:
            self.access.place(x=split + 18, y=350 * unit, width=side - 36, height=36)
        else:
            self.access.place_forget()
        if isinstance(intent, Shazam):
            self.retry.configure(text=f"Restart recognition  ({keys['retry'].upper()})")
            self.retry.place(x=split + 18, y=290 * unit, width=side - 36, height=36)
        else:
            self.retry.place_forget()

        def label(x, y, s, size=15, color=INK, bold=False, **kw):
            c.create_text(
                x,
                y,
                text=s,
                anchor="w",
                fill=color,
                font=("Helvetica", -round(size * unit), "bold" if bold else "normal"),
                **kw,
            )

        def bar(x, y, length, fraction, color=MINT):
            c.create_rectangle(x, y, x + length, y + 5, fill="#354052", outline="")
            c.create_rectangle(
                x, y, x + length * fraction, y + 5, fill=color, outline=""
            )

        c.create_rectangle(split, 0, w, h, fill=PANEL, outline="")
        label(20, 30, "GESTURE   /   STUDIO", 17, MINT, True)
        label(split - 114, 30, f"{fps:.0f}  FPS", 13, MUTED)
        ih, iw = image.shape[:2]
        scale = min((split - 32) / iw, (h - 148) / ih)
        dims = max(1, int(iw * scale)), max(1, int(ih * scale))
        resized = cv2.resize(image, dims)
        self.photo = ImageTk.PhotoImage(
            Image.fromarray(cv2.cvtColor(resized, cv2.COLOR_BGR2RGB))
        )
        c.create_image(split / 2, (h - 30) / 2, image=self.photo)
        if isinstance(intent, Volume) and intent.target is not None:
            mid = split / 2
            bottom = (h - 30 + dims[1]) / 2 - 12
            c.create_rectangle(
                mid - 150, bottom - 62, mid + 150, bottom, fill=BG, outline=""
            )
            label(mid - 130, bottom - 41, intent.detail, 16, INK, True)
            bar(mid - 130, bottom - 22, 260, intent.target / 100)
            bar(mid - 130, bottom - 13, 260, (intent.actual or 0) / 100, GOLD)
        label(
            20,
            h - 62,
            "Left · mode     /     Right · action     /     "
            + ("Double clap" if ctrl.double_clap else "Clap")
            + " · quit",
            14,
            MUTED,
        )
        label(
            20,
            h - 28,
            ctrl.status,
            14,
            GOLD if ctrl.feedback.startswith("Error") else MINT,
            width=split - 36,
        )
        x = split + 20

        def row(y, s, *args, **kw):
            label(x, y * unit, s, *args, **kw)

        row(36, modes[ctrl.mode]["title"], 27, INK, True)
        status = (
            "PAUSED"
            if ctrl.paused
            else "MAC ENABLED"
            if ctrl.armed
            else "BLOCKED"
            if intent.system
            else "LOCAL"
        )
        row(74, f"{status}    L {f.left_pose}    R {f.pose}", 14, MUTED, True)
        row(116, intent.detail or "Mode gestures", 17, MINT, True)
        if isinstance(intent, Drawing):
            for i, bgr in enumerate(intent.settings["colors_bgr"]):
                left = x + i * min(40, (side - 48) / len(intent.settings["colors_bgr"]))
                c.create_oval(
                    left,
                    138 * unit,
                    left + 21,
                    138 * unit + 21,
                    fill="#" + bytes(reversed(bgr)).hex(),
                    outline=INK if i == intent.color else PANEL,
                    width=2,
                )
            row(
                372,
                f"{keys['colors']} Colors   {keys['increase'][0]}/{keys['decrease']} Size",
                14,
                MUTED,
            )
            row(
                400,
                f"{keys['undo']} Undo   {keys['clear']} Clear   {keys['background']} Background   {keys['save']} PNG",
                14,
                MUTED,
            )
        if ctrl.access_pending:
            row(407, "Waiting for macOS permission…", 14, GOLD)
        elif isinstance(intent, Mouse):
            bar(x, 151 * unit, side - 42, abs(intent.swipe_fraction), GOLD)
            row(363, "Left fist · click", 14, MUTED)
            row(389, "Double right fist · return here", 14, MUTED)
        if isinstance(intent, Volume):
            bar(x, 146 * unit, side - 42, (intent.target or 0) / 100)
            bar(x, 160 * unit, side - 42, (intent.actual or 0) / 100, GOLD)
        rules = [(k, r) for k, r in cfg["bindings"].items() if r["mode"] == ctrl.mode]
        for i, (name, r) in enumerate(rules):
            duration = f"  {r['hold']} s" if "hold" in r else ""
            row(
                193 + i * 36,
                r["description"] + duration,
                15,
                MINT if name in f.active else INK,
                width=side - 38,
            )
        row(440, f"LEFT HAND ONLY   ·   {nav['select_hold']} s", 14, GOLD, True)
        for i, (key, rule) in enumerate(modes.items()):
            if key in ctrl.disabled:
                row(
                    467 + i * 25,
                    f"{key}   {rule['title']}   ·   Not installed",
                    15,
                    MUTED,
                )
                continue
            color = GOLD if ctrl.candidate == key else MINT if key == ctrl.mode else INK
            row(
                467 + i * 25,
                f"{key}   {rule['title']}   ·   {rule['description']}",
                15,
                color,
            )
        bar(x, 624 * unit, side - 42, ctrl.progress)
        row(
            655,
            f"Right pinky / {keys['pause']} Pause   {keys['quit']} Quit",
            13,
            MUTED,
        )
