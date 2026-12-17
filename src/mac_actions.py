"""Exécute les commandes macOS et pilote les applications externes Shazam et Codex."""

import os
import shutil
import subprocess
from pathlib import Path


class Mac:
    def __init__(self):
        self.gui = None
        self.proc = None
        self.restart_cfg = None

    def ready(self):
        if self.gui is None:
            import pyautogui

            self.gui = pyautogui
            self.gui.PAUSE = 0
            self.gui.FAILSAFE = True
        from Quartz import CGPreflightPostEventAccess

        if not CGPreflightPostEventAccess():
            raise PermissionError(
                "Autoriser le lanceur Python dans Réglages > Confidentialité et sécurité > Accessibilité"
            )
        return self.gui

    @staticmethod
    def osa(script):
        p = subprocess.run(
            ["osascript", "-e", script],
            capture_output=True,
            text=True,
            timeout=4,
            check=False,
        )
        if p.returncode:
            raise RuntimeError(p.stderr.strip() or "osascript failed")
        return p.stdout.strip()

    def volume_read(self):
        return int(self.osa("output volume of (get volume settings)"))

    def volume(self, value):
        value = int(value)
        actual = int(
            self.osa(
                f"set volume output volume {value}\noutput volume of (get volume settings)"
            )
        )
        if abs(actual - value) > 2:
            raise RuntimeError(
                f"Volume requested {value}%, read {actual}% (output may be fixed)"
            )
        return actual

    def tabs(self, dx, cfg):
        self.ready().hotkey(*cfg["tab_right" if dx > 0 else "tab_left"])
        return "Raccourci envoyé · onglet " + ("suivant" if dx > 0 else "précédent")

    def move(self, xy):
        # Juste après moveTo, macOS peut encore renvoyer la position précédente.
        self.ready().moveTo(*xy)
        return "Déplacement envoyé"

    def click_at(self, xy):
        self.ready().click(*xy)
        return "Clic envoyé"

    def scroll(self, d):
        self.ready().scroll(d)
        return "SENT scroll (app response not verified)"

    def desktop(self, d):
        import Quartz as Q

        self.ready().failSafeCheck()
        # Les touches fléchées macOS portent explicitement le modificateur Ctrl.
        code = 124 if d > 0 else 123
        for down in (True, False):
            event = Q.CGEventCreateKeyboardEvent(None, code, down)
            Q.CGEventSetFlags(
                event,
                Q.kCGEventFlagMaskControl
                | Q.kCGEventFlagMaskSecondaryFn
                | Q.kCGEventFlagMaskNumericPad,
            )
            Q.CGEventPost(Q.kCGHIDEventTap, event)
        return (
            "Ctrl + "
            + ("→" if d > 0 else "←")
            + " envoyé · bureau "
            + ("droit" if d > 0 else "gauche")
        )

    def open_codex(self, root):
        cli = (
            shutil.which("codex")
            or "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
        )
        subprocess.run([cli, "app", str(root)], check=True, timeout=10)
        return "Codex · montrer la paume droite pour parler"

    def voice(self, cfg):
        from AppKit import NSWorkspace

        gui = self.ready()
        active = NSWorkspace.sharedWorkspace().frontmostApplication()
        if not active or active.bundleIdentifier() != cfg["bundle"]:
            return "Mettre Codex au premier plan puis refaire le geste"
        gui.hotkey(*cfg["shortcut"])
        return "Raccourci vocal envoyé à Codex"

    def restart_shazam(self, cfg):
        # Seul le processus lancé par cette application peut être relancé.
        if self.proc is None or self.proc.poll() is not None:
            return self.shazam(cfg)
        if self.restart_cfg is None:
            self.proc.terminate()
            self.restart_cfg = cfg.copy()
        return "Relance de l’écoute…"

    def shazam(self, cfg):
        self.restart_cfg = None
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            return "Arrêt de Shazam demandé"
        folder = Path(cfg["folder"]).expanduser()
        exe = Path(cfg["python"]).expanduser()
        script = Path(cfg["script"]).expanduser()
        if not exe.is_absolute():
            exe = folder / exe
        if not script.is_absolute():
            script = folder / script
        if not exe.is_file() or not script.is_file():
            raise FileNotFoundError(f"Check Shazam paths: {exe}, {script}")
        env = os.environ.copy()
        env["PATH"] = "/opt/homebrew/bin:/usr/local/bin:" + env.get("PATH", "")
        command = [str(exe), "-u", str(script)]
        if script.name == "karaoke.py":
            command = [
                str(exe),
                "-u",
                str(Path(__file__).with_name("karaoke_launcher.py")),
                str(script),
                str(cfg["sample_seconds"]),
                str(cfg["retry_seconds"]),
            ]
        with (folder / "gesture_karaoke.log").open("a") as log:
            self.proc = subprocess.Popen(
                command,
                cwd=folder,
                env=env,
                stdout=log,
                stderr=log,
                stdin=subprocess.DEVNULL,
                start_new_session=True,
            )
        return "Shazam lancé · écoute en cours de démarrage"

    def poll(self):
        if self.proc and self.proc.poll() is not None:
            code = self.proc.returncode
            self.proc = None
            if self.restart_cfg is not None:
                return self.shazam(self.restart_cfg)
            return f"Shazam arrêté ({code}) · voir gesture_karaoke.log"

    def test_mouse(self):
        g = self.ready()
        x, y = g.position()
        w, h = g.size()
        target = (max(5, min(w - 5, x + 30)), max(5, min(h - 5, y + 15)))
        return self.move(target)
