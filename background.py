"""Run work off the main thread and hand the outcome back on the GLib main loop."""
import threading

from gi.repository import GLib

import core


def on_main(fn, *args):
    """Run fn(*args) on the GLib main loop, once: whatever fn returns, GLib is told to stop."""
    def once():
        fn(*args)
        return False
    GLib.idle_add(once)


def background(fn, *args, done, fail):
    """Run fn off the main thread; hand its result or AppError back on the main loop."""
    def run():
        try:
            result = fn(*args)
        except core.AppError as e:
            on_main(fail, e)
        except Exception as e:  # anything unexpected still reaches the user, never a frozen window
            on_main(fail, core.AppError("engine_error", str(e)))
        else:
            on_main(done, result)
    threading.Thread(target=run, daemon=True).start()
