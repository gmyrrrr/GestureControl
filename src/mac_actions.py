"""Send macOS commands and control the external Shazam and Codex apps."""

import os
import shutil
import subprocess
import time
from pathlib import Path


class Mac:
    def __init__(self):
        self.gui = None
        self.proc = None
        self.restart_cfg = None

    @staticmethod
    def can_control():
        from Quartz import CGPreflightPostEventAccess

        return bool(CGPreflightPostEventAccess())

    @staticmethod
    def request_control():
        """Ask macOS to identify the current launcher in the permission prompt."""
        from Quartz import CGRequestPostEventAccess

        return bool(CGRequestPostEventAccess())

    def ready(self):
        if self.gui is None:
            import pyautogui

            self.gui = pyautogui
            self.gui.PAUSE = 0
            self.gui.FAILSAFE = True
        if not self.can_control():
            raise PermissionError(
                "Allow the Python launcher in System Settings > Privacy & Security > Accessibility"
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
        return "Tab shortcut sent · " + ("next" if dx > 0 else "previous")

    def move(self, xy):
        # macOS can still report the previous position immediately after moveTo.
        self.ready().moveTo(*xy)
        return "Pointer movement sent"

    def click_at(self, xy):
        self.ready().click(*xy)
        return "Click sent"

    def scroll(self, d, *, pixels):
        import Quartz as q

        gui = self.ready()
        gui.failSafeCheck()
        event = q.CGEventCreateScrollWheelEvent(
            None, q.kCGScrollEventUnitPixel, 1, int(d * pixels)
        )
        if event is None:
            return "Error creating scroll event"
        q.CGEventSetLocation(event, tuple(gui.position()))
        q.CGEventPost(q.kCGHIDEventTap, event)
        return "Scroll sent ↓" if d < 0 else "Scroll sent ↑"

    def desktop(self, d):
        import Quartz as Q

        self.ready().failSafeCheck()
        # Post the modifier transition as well as the arrow, like a physical keyboard.
        code = 124 if d > 0 else 123
        ctrl = Q.kCGEventFlagMaskControl
        flags = ctrl | Q.kCGEventFlagMaskSecondaryFn | Q.kCGEventFlagMaskNumericPad

        def post(key, down, modifiers):
            event = Q.CGEventCreateKeyboardEvent(None, key, down)
            Q.CGEventSetFlags(event, modifiers)
            Q.CGEventPost(Q.kCGHIDEventTap, event)

        post(59, True, ctrl)
        try:
            post(code, True, flags)
            time.sleep(0.025)
            post(code, False, flags)
        finally:
            post(59, False, 0)
        return (
            "Ctrl + "
            + ("→" if d > 0 else "←")
            + " sent · desktop to the "
            + ("right" if d > 0 else "left")
        )

    def open_codex(self, root):
        cli = (
            shutil.which("codex")
            or "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex"
        )
        subprocess.run([cli, "app", str(root)], check=True, timeout=10)
        return "Codex · show your right palm to speak"

    def voice(self, cfg):
        from AppKit import NSWorkspace

        gui = self.ready()
        active = NSWorkspace.sharedWorkspace().frontmostApplication()
        if not active or active.bundleIdentifier() != cfg["bundle"]:
            return "Bring Codex to the front and repeat the gesture"
        gui.hotkey(*cfg["shortcut"])
        return "Voice shortcut sent to Codex"

    @staticmethod
    def shazam_paths(cfg):
        folder = Path(cfg["folder"]).expanduser()
        exe = Path(cfg["python"]).expanduser()
        script = Path(cfg["script"]).expanduser()
        if not exe.is_absolute():
            exe = folder / exe
        if not script.is_absolute():
            script = folder / script
        return folder, exe, script

    @classmethod
    def shazam_available(cls, cfg):
        """Check the external environment without running code or opening audio."""
        folder, exe, script = cls.shazam_paths(cfg)
        if not (
            folder.is_dir()
            and exe.is_file()
            and os.access(exe, os.X_OK)
            and script.is_file()
            and os.access(script, os.R_OK)
        ):
            return False
        prefix = exe.parent.parent
        if script.name != "karaoke.py" or not (prefix / "pyvenv.cfg").is_file():
            # A custom launcher may use its own dependency layout.
            return True
        return any(
            (site / "shazamio" / "__init__.py").is_file()
            and (site / "sounddevice.py").is_file()
            for site in prefix.glob("lib/python*/site-packages")
        )

    def restart_shazam(self, cfg):
        # Only restart the process that this app launched.
        if self.proc is None or self.proc.poll() is not None:
            return self.shazam(cfg)
        if self.restart_cfg is None:
            self.proc.terminate()
            self.restart_cfg = cfg.copy()
        return "Restarting recognition…"

    def shazam(self, cfg):
        self.restart_cfg = None
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            return "Requested Shazam shutdown"
        folder, exe, script = self.shazam_paths(cfg)
        if not self.shazam_available(cfg):
            return "Shazam unavailable · check installation and press R"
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
        return "Shazam launched · starting recognition"

    def poll(self):
        if self.proc and self.proc.poll() is not None:
            code = self.proc.returncode
            self.proc = None
            if self.restart_cfg is not None:
                return self.shazam(self.restart_cfg)
            return f"Shazam stopped ({code}) · see gesture_karaoke.log"

    def test_mouse(self):
        g = self.ready()
        x, y = g.position()
        w, h = g.size()
        target = (max(5, min(w - 5, x + 30)), max(5, min(h - 5, y + 15)))
        return self.move(target)
