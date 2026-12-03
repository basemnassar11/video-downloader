"""Run work off the main thread and hand the outcome back on the GLib main loop."""
import threading

from gi.repository import GLib

import core


def background(fn, *args, done, fail):
    """Run fn off the main thread; hand its result or AppError back on the main loop."""
    def run():
        try:
            result = fn(*args)
        except core.AppError as e:
            GLib.idle_add(fail, e)
        except Exception as e:  # anything unexpected still reaches the user, never a frozen window
            GLib.idle_add(fail, core.AppError("engine_error", str(e)))
        else:
            GLib.idle_add(done, result)
    threading.Thread(target=run, daemon=True).start()
