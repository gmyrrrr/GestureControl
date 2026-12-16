"""Actual system commands; distinguish readback from unconfirmed events."""
import os
from pathlib import Path
import subprocess
import time
import logging

class Mac:
    def __init__(self):
        self.gui=None; self.proc=None; self.error=None
    def ready(self):
        if self.gui is None:
            import pyautogui
            self.gui=pyautogui; self.gui.PAUSE=0; self.gui.FAILSAFE=True
        try:
            from Quartz import AXIsProcessTrusted
            if not AXIsProcessTrusted(): raise PermissionError('Accessibility permission missing (Terminal or launcher)')
        except ImportError: pass
        return self.gui
    @staticmethod
    def osa(script):
        p=subprocess.run(['osascript','-e',script],capture_output=True,text=True,timeout=4)
        if p.returncode: raise RuntimeError(p.stderr.strip() or 'osascript failed')
        return p.stdout.strip()
    def volume_read(self): return int(self.osa('output volume of (get volume settings)'))
    def volume(self, value):
        value=int(value)
        actual=int(self.osa(f'set volume output volume {value}\noutput volume of (get volume settings)'))
        if abs(actual-value)>2: raise RuntimeError(f'Volume requested {value}%, read {actual}% (output may be fixed)')
        return actual

    def tabs(self, dx, cfg):
        self.ready().hotkey(*cfg['tab_right' if dx > 0 else 'tab_left'])
        return 'Raccourci envoyé · onglet ' + ('suivant' if dx > 0 else 'précédent')

    def move(self,xy):
        g=self.ready(); g.moveTo(*xy); actual=g.position()
        if max(abs(actual[i]-xy[i]) for i in (0,1))>12: raise RuntimeError(f'Cursor mismatch: target {xy}, actual {tuple(actual)}')
        return f'VERIFIED cursor {actual.x}, {actual.y}'
    def click(self): self.ready().click(); return 'SENT click (app response not verified)'
    def scroll(self,d): self.ready().scroll(d); return 'SENT scroll (app response not verified)'
    def desktop(self,d): self.ready().hotkey('ctrl','right' if d>0 else 'left'); return 'SENT Ctrl+arrow (Space change not verified)'
    def shazam(self,cfg):
        if self.proc and self.proc.poll() is None: return 'RUNNING Shazam (already launched)'
        folder=Path(cfg['folder']).expanduser(); exe=Path(cfg['python']).expanduser(); script=Path(cfg['script']).expanduser()
        if not exe.is_absolute(): exe=folder/exe
        if not script.is_absolute(): script=folder/script
        if not exe.is_file() or not script.is_file(): raise FileNotFoundError(f'Check Shazam paths: {exe}, {script}')
        env=os.environ.copy(); env['PATH']='/opt/homebrew/bin:/usr/local/bin:'+env.get('PATH','')
        with (folder/'gesture_karaoke.log').open('a') as log:
            self.proc=subprocess.Popen([str(exe),'-u',str(script)],cwd=folder,env=env,stdout=log,stderr=log,stdin=subprocess.DEVNULL,start_new_session=True)
        return f'STARTED Shazam PID {self.proc.pid} (check window)'
    def poll(self):
        if self.proc and self.proc.poll() is not None:
            code=self.proc.returncode; self.proc=None
            return f'Shazam exited ({code}); see gesture_karaoke.log'
    def test_mouse(self):
        g=self.ready(); x,y=g.position(); w,h=g.size(); target=(max(5,min(w-5,x+30)),max(5,min(h-5,y+15)))
        return self.move(target)
