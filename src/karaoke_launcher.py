"""Run Karaoke in its own Python environment with the timing settings from Gesture Studio."""

import importlib.util
import sys
import tkinter as tk
from pathlib import Path


def launch(script, seconds, wait):
    # Keep the external script’s own directory available for imports and resources.
    sys.path.insert(0, str(Path(script).parent))
    spec = importlib.util.spec_from_file_location("gesture_karaoke", script)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    module.SAMPLE_SECONDS = int(seconds)
    module.RESYNC_WAIT = int(wait)
    root = tk.Tk()
    module.Karaoke(root)
    root.mainloop()


if __name__ == "__main__":
    launch(*sys.argv[1:])
