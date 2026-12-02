#!/usr/bin/env python3
"""Drive the real window through every state against the test fixtures, and save a PNG of each.

Run after any change to app.py:  python3 tools/gui_smoke.py [png-dir]
Needs a display (X11/Wayland), yt-dlp and ffmpeg on PATH. Exits non-zero if a state is not reached.
"""
import os
import sys
import tempfile
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
# set before GLib caches it, so a smoke run never reads or writes the real settings
os.environ["XDG_CONFIG_HOME"] = tempfile.mkdtemp(prefix="vdl-smoke-config-")
import test_fixtures  # noqa: E402  (sets VDL_DATA_DIR to a temp Engine dir; serves the fixtures, cleans up at exit)
import app  # noqa: E402
from gi.repository import Gio, GLib, Gtk  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="vdl-smoke-")
os.makedirs(OUT, exist_ok=True)
failures = []


def spin(seconds):
    end = time.time() + seconds
    while time.time() < end:
        GLib.MainContext.default().iteration(False)
        time.sleep(0.01)


def reach(w, state, shot=None, timeout=30):
    end = time.time() + timeout
    while w.stack.get_visible_child_name() != state and time.time() < end:
        spin(0.05)
    got = w.stack.get_visible_child_name()
    print(f"{'ok  ' if got == state else 'FAIL'} {state}" + ("" if got == state else f" (stuck on {got})"))
    if got != state:
        failures.append(state)
    if shot:
        spin(0.8)  # let the crossfade finish
        end = time.time() + 10
        while not w.get_mapped() and time.time() < end:  # the first frame can take a while on Wayland
            spin(0.05)
        snap = Gtk.Snapshot()
        Gtk.WidgetPaintable.new(w).snapshot(snap, w.get_width(), w.get_height())
        node = snap.to_node()
        if node is None:
            failures.append(f"screenshot {shot}")
            return
        w.get_native().get_renderer().render_texture(node, None).save_to_png(f"{OUT}/{shot}.png")


def run(w, url, state, shot=None):
    w.reset()
    w.entry.set_text(url)
    w.analyse()
    reach(w, state, shot)


class Smoke(app.App):
    def do_activate(self):
        try:
            self.steps()
        except Exception:  # PyGObject only prints exceptions from vfuncs; make them fail the run
            traceback.print_exc()
            failures.append("crash")
        self.quit()

    def steps(self):
        w = app.Window(self)
        w.present()
        w.folder = tempfile.mkdtemp(prefix="vdl-smoke-dl-")
        w.folder_row.set_subtitle(w.folder)
        base = BASE
        reach(w, "entry", "entry")
        run(w, "not a link", "error", "error-invalid")
        run(w, base + "slow.html", "analysing")
        w.escape()
        reach(w, "entry")
        run(w, base + "dash/m.mpd", "details", "details")
        w.show_all.set_active(True)
        spin(0.3)
        w.show_all.set_active(False)
        w.download()
        reach(w, "done", "done")
        if not (w.path and os.path.exists(w.path)):
            failures.append("saved file")
        run(w, "http://127.0.0.1:1/x", "error", "error-network")
        if not w.error_action.get_visible():
            failures.append("network error has no Retry button")
        run(w, base + "link.html", "details")  # via the Fallback scan


BASE = test_fixtures.ensure_server()
smoke = Smoke()
smoke.set_flags(smoke.get_flags() | Gio.ApplicationFlags.NON_UNIQUE)  # run even if the app is already open
smoke.run([])
print(f"screenshots: {OUT}")
sys.exit(1 if failures else 0)
