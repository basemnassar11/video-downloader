#!/usr/bin/env python3
"""Drive the real window through every state against the test fixtures, and save a PNG of each.

Run after any change to a GUI module (the GUI set in test_core.py):  python3 tools/gui_smoke.py [png-dir]
While iterating, run one tools/smoke_<name>.py flow:  python3 tools/gui_smoke.py [png-dir] --only <name>
Everything printed is also saved to <png-dir>/log.txt.
Needs a display (X11/Wayland), yt-dlp and ffmpeg on PATH. Exits non-zero if a state is not reached.
"""
import dataclasses
import fcntl
import inspect
import os
import pathlib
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
import core  # noqa: E402
import discovery  # noqa: E402
import smoke_convert  # noqa: E402  (tools/, next to this script)
import smoke_engine_check  # noqa: E402  (tools/, next to this script)
import smoke_find_video  # noqa: E402  (tools/, next to this script)
import smoke_formats  # noqa: E402  (tools/, next to this script)
import smoke_hardening  # noqa: E402  (tools/, next to this script)
import smoke_miss_report  # noqa: E402  (tools/, next to this script)
import smoke_notify  # noqa: E402  (tools/, next to this script)
import smoke_queue  # noqa: E402  (tools/, next to this script)
import smoke_row_update  # noqa: E402  (tools/, next to this script)
import smoke_signin  # noqa: E402  (tools/, next to this script)
import settings  # noqa: E402
from gi.repository import Gio, GLib, Gtk  # noqa: E402

# One smoke run per display at a time: overlapping runs fight over keyboard focus and fail at random.
_lock = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir(), "vdl-gui-smoke.lock"), "w")  # noqa: SIM115  (held until exit)
fcntl.flock(_lock, fcntl.LOCK_EX)
ARGS, ONLY = sys.argv[1:], None
if "--only" in ARGS:
    i = ARGS.index("--only")
    ONLY = ARGS[i + 1]
    del ARGS[i:i + 2]
OUT = ARGS[0] if ARGS else tempfile.mkdtemp(prefix="vdl-smoke-")
os.makedirs(OUT, exist_ok=True)


class Tee:
    """Print to the terminal and to OUT/log.txt, so a filtered view never costs a rerun."""
    def __init__(self, stream, log):
        self.stream, self.log = stream, log

    def write(self, text):
        self.log.write(text)
        return self.stream.write(text)

    def flush(self):
        self.log.flush()
        self.stream.flush()


_log = open(f"{OUT}/log.txt", "w")  # noqa: SIM115  (held until exit)
sys.stdout, sys.stderr = Tee(sys.stdout, _log), Tee(sys.stderr, _log)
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
        with open(f"{OUT}/{shot}.txt", "w") as f:  # what the page says: diffable between runs, unlike the PNG
            f.write("\n".join(shown(w.stack.get_visible_child())) + "\n")
        end, node = time.time() + 10, None
        while node is None and time.time() < end:  # empty until the compositor has drawn a frame
            snap = Gtk.Snapshot()
            Gtk.WidgetPaintable.new(w).snapshot(snap, w.get_width(), w.get_height())
            node = snap.to_node() if w.get_mapped() else None
            if node is None:
                spin(0.1)
        if node is None:  # a window that is off screen or covered may never draw; the state check above still counts
            print(f"skip screenshot {shot} (window not drawn)")
            return
        w.get_native().get_renderer().render_texture(node, None).save_to_png(f"{OUT}/{shot}.png")


def shown(widget):
    """The text of every label on screen under `widget`, in tree order (titles, descriptions, button labels)."""
    if not widget.get_mapped():
        return []
    texts = [widget.get_text()] if isinstance(widget, Gtk.Label) and widget.get_text() else []
    child = widget.get_first_child()
    while child:
        texts += shown(child)
        child = child.get_next_sibling()
    return texts


def via(url):
    """The fixture listing whose one video link is `url`; anything off the fixture server stands for itself."""
    return BASE + "via/" + url[len(BASE):] if url.startswith(BASE) else url


def run(w, url, state, shot=None):
    """Surprise me on the page that links to `url`, until the window reaches `state`."""
    w.reset()
    w.entry.set_text(via(url))
    w.surprise()
    reach(w, state, shot)


class Smoke(smoke_queue.QueueFlows, smoke_notify.Notifications, app.App):
    def do_activate(self):
        try:
            self.steps()
        except Exception:  # PyGObject only prints exceptions from vfuncs; make them fail the run
            traceback.print_exc()
            failures.append("crash")
        self.quit()

    def steps(self):
        w = app.Window(self)
        # a close from outside the run (a click or key on the desktop it pops up on) would end every flow after it
        w.connect("close-request", lambda *_: not w.closing and not print("note: ignored a close from outside"))
        w.present()
        w.folder = tempfile.mkdtemp(prefix="vdl-smoke-dl-")
        w.folder_row.set_subtitle(w.folder)
        base = BASE
        reach(w, "entry", "entry")
        if ONLY:  # one tools/smoke_<ONLY>.py flow, given the arguments its signature names
            flow = globals()[f"smoke_{ONLY}"].flow
            given = {"smoke": self, "w": w, "base": base, "run": run, "reach": reach, "spin": spin}
            return flow(**{name: given[name] for name in inspect.signature(flow).parameters})
        run(w, "not a link", "error", "error-invalid")
        run(w, base + "slow.html", "analysing")
        w.escape()
        reach(w, "entry")
        run(w, base + "dash/m.mpd", "details", "details")
        run(w, base + "dash/multi.mpd", "details", "details-720")
        self.check(getattr(w.choice, "height", None) == 720, "720p is pre-selected among 1080/720/480")
        smoke_formats.flow(self, w, base, reach, run)
        self.queue_flow(w)
        self.retry_and_clear_flow(w, base)
        smoke_notify.flow(self, w, base)
        self.cancel_waiting_flow(w, base)
        self.result_while_on_downloads_flow(w, base)
        smoke_row_update.flow(self, w, base, run)
        smoke_convert.flow(self, w, reach, spin)
        run(w, "http://127.0.0.1:1/x", "error", "error-network")
        if not w.error_action.get_visible():
            failures.append("network error has no Retry button")
        w.fail(app.core.AppError("engine_missing"))
        reach(w, "error", "error-setup")
        self.check(w.error_action.get_visible() and w.error_action.get_label() == "Set up", "engine_missing has Set up")
        run(w, base + "link.html", "details")  # via the Fallback scan
        self.surprise_flow(w, base)
        self.save_folder()
        self.parallel_setting(w)
        self.paste_screen_flow(w)
        smoke_signin.flow(self, w, base, reach)
        smoke_find_video.flow(self, w, base, reach)
        self.surprise_retry_flow(w, base)
        smoke_hardening.flow(self, w, base, run)
        smoke_miss_report.flow(self, w, base, reach)
        smoke_engine_check.flow(self, w, spin)
        self.quit_flow(w, base)

    def check(self, ok, label):
        print(f"{'ok  ' if ok else 'FAIL'} {label}")
        if not ok:
            failures.append(label)

    def wait_for(self, condition, timeout=30):
        end = time.time() + timeout
        while not condition() and time.time() < end:
            spin(0.05)
        return condition()

    def surprise_flow(self, w, base):
        """Surprise me on a page that links to videos shows a pick with Skip; Skip draws another; Back keeps the URL."""
        w.reset()
        w.entry.set_text(base + "listing.html")
        w.surprise()
        reach(w, "details", "surprise")
        self.check(w.skip_button.get_visible(), "Skip is visible on a Surprise pick")
        self.check(w.back_button.get_label() == "Start over", "details back button is Start over")
        self.check(w.video.page_url.startswith(base) and "?v=" in w.video.page_url, "pick keeps its own Page URL")
        first = w.video.page_url
        w.skip()
        reach(w, "details")
        self.check(w.video.page_url != first, "Skip shows a different video")
        w.reset()
        self.check(w.entry.get_text() == base + "listing.html", "Start over keeps the site URL")
        w.reset()
        w.entry.set_text(base + "none.html")
        w.surprise()
        reach(w, "error")
        self.check(w.error_page.get_title() == "No video links found on this page.", "no links error")
        w.reset()

    def paste_screen_flow(self, w):
        """Nothing clipboard: no Clipboard watch; Surprise me never offers a Browser sign-in."""
        self.check(w.lookup_action("clipboard-watch") is None and not hasattr(w, "clip_banner"),
                   "no Clipboard watch action or Clipboard prompt")
        pathlib.Path(settings.settings_path()).write_text("[save]\nclipboard_watch=true\n")
        old = app.Window(self)
        self.check(old.lookup_action("clipboard-watch") is None, "an old clipboard_watch setting is ignored")
        os.environ["VDL_BROWSER"] = "google-chrome"
        w.fail(app.core.AppError("login_required"))
        self.check(not w.error_action.get_visible(), "a Surprise sign-in error never offers a Browser sign-in")
        del os.environ["VDL_BROWSER"]

    def surprise_retry_flow(self, w, base):
        """Retry on a Surprise error searches again; Cancel on the Looking page goes back to the paste screen."""
        run(w, "http://127.0.0.1:1/x", "error")  # Retry on a Surprise error searches again
        self.check(w.error_action.get_visible() and w.error_action.get_label() == "Retry", "Surprise error has Retry")
        w.error_action.emit("clicked")
        reach(w, "analysing")
        reach(w, "error")
        run(w, base + "slow.html", "analysing")  # Cancel on the Looking page goes back to the paste screen
        w.cancel_work()
        reach(w, "entry")

    def save_folder(self):
        """The picked Save folder survives a restart; an unavailable one falls back but stays remembered."""
        default = app.Window(self).folder
        picked = tempfile.mkdtemp(prefix="vdl-smoke-pick-")
        app.Window(self).set_folder(picked)
        for label, expected in (("remembered", picked), ("missing -> default", default), ("back", picked)):
            if label.startswith("missing"):
                os.rmdir(picked)
            elif label == "back" and not os.path.isdir(picked):
                os.mkdir(picked)
            got = app.Window(self).folder
            print(f"{'ok  ' if got == expected else 'FAIL'} save folder {label}" +
                  ("" if got == expected else f" (got {got})"))
            if got != expected:
                failures.append(f"save folder {label}")


BASE = test_fixtures.ensure_server()
smoke_queue.reach, smoke_queue.run, smoke_queue.via, smoke_queue.spin = reach, run, via, spin
smoke_notify.reach, smoke_notify.run, smoke_notify.spin = reach, run, spin


def fixture_searcher(candidates, analyse, rng):
    """A Searcher with the real 10-minute minimum; the fixture videos are short, so they are given a long length."""
    def with_length(url, cancel=None):
        return dataclasses.replace(analyse(url, cancel), duration=core.SURPRISE_MIN_DURATION)
    return real_searcher(candidates, with_length, rng)


core.newer_engine = lambda: core.UpdateCheck(False, None)  # no smoke run asks GitHub about the Engine
real_searcher, discovery.Searcher = discovery.Searcher, fixture_searcher
smoke = Smoke()
smoke.set_flags(smoke.get_flags() | Gio.ApplicationFlags.NON_UNIQUE)  # run even if the app is already open
smoke.run([])
print(f"screenshots: {OUT}")
if failures:
    print("FAILED:", ", ".join(failures))
sys.exit(1 if failures else 0)
