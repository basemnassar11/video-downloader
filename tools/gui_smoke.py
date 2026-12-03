#!/usr/bin/env python3
"""Drive the real window through every state against the test fixtures, and save a PNG of each.

Run after any change to app.py, pages.py or downloads_page.py:  python3 tools/gui_smoke.py [png-dir]
Needs a display (X11/Wayland), yt-dlp and ffmpeg on PATH. Exits non-zero if a state is not reached.
"""
import dataclasses
import fcntl
import os
import pathlib
import subprocess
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
import smoke_hardening  # noqa: E402  (tools/, next to this script)
from gi.repository import Gio, GLib, Gtk  # noqa: E402

# One smoke run per display at a time: overlapping runs fight over keyboard focus and fail at random.
_lock = open(os.path.join(os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir(), "vdl-gui-smoke.lock"), "w")  # noqa: SIM115  (held until exit)
fcntl.flock(_lock, fcntl.LOCK_EX)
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
        run(w, base + "dash/multi.mpd", "details", "details-720")
        self.check(getattr(w.choice, "height", None) == 720, "720p is pre-selected among 1080/720/480")
        self.queue_flow(w)
        self.retry_and_clear_flow(w, base)
        self.cancel_waiting_flow(w, base)
        self.result_while_on_downloads_flow(w, base)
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
        self.surprise_only_flow(w, base)
        smoke_hardening.flow(self, w, base, run)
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

    def queue_flow(self, w):
        """Download adds a Queued download, shows a toast and the header count, and a row reaches finished."""
        toasts, add = [], w.toasts.add_toast
        w.toasts.add_toast = lambda t: (toasts.append(t.get_title()), add(t))
        w.download()
        self.check("Added to downloads" in toasts, "toast")
        reach(w, "entry")
        self.check(w.downloads_button.get_visible() and w.count.get_label() == "1", "header count is 1")
        item = w.queue.items[0]
        self.check(self.wait_for(lambda: item.status == "finished"), "row reaches finished")
        self.check(bool(item.result) and os.path.exists(item.result), "saved file")
        self.check(self.wait_for(lambda: w.count.get_label() == "") and w.downloads_button.get_visible(),
                   "header count back to none")
        w.toggle_downloads()
        reach(w, "downloads", "downloads")
        w.toggle_downloads()
        reach(w, "entry")

    def retry_and_clear_flow(self, w, base):
        """A failed row offers Retry (same video and Format again); Clear finished drops rows that are done."""
        run(w, base + "dash/m.mpd", "details")
        real = app.core.download
        def broken(*args):
            raise app.core.AppError("network")
        app.core.download = broken
        w.download()
        failed = w.queue.items[-1]
        self.check(self.wait_for(lambda: failed.status == "failed"), "download fails")
        app.core.download = real
        row = w.rows.get_last_child()
        self.check(self.wait_for(row.retry.get_visible), "failed row has Retry")
        row.retry.emit("clicked")
        again = w.queue.items[-1]
        self.check(again is not failed and again.status in ("waiting", "running", "finished"),
                   "Retry queues a new download")
        self.check(self.wait_for(lambda: again.status == "finished"), "retried download finishes")
        self.check(bool(again.result) and os.path.dirname(again.result) == w.folder,
                   "retry saved to the same Save folder")
        run(w, base + "dash/m.mpd", "details")
        slow = self.hanging_download(w)
        w.clear_finished()
        self.check(w.queue.items == [slow] and len(list(w.rows)) == 1, "Clear finished leaves only the running row")
        self.check(w.count.get_label() == "1", "header count unaffected by clearing")
        slow.cancel()
        self.check(self.wait_for(lambda: slow.status == "cancelled"), "hanging download cancelled")
        w.clear_finished()
        self.check(not w.queue.items and w.rows.get_first_child() is None, "Clear finished removes cancelled rows")

    def cancel_waiting_flow(self, w, base):
        """Cancelling a waiting download removes its row; cancelling a running one leaves a Cancelled row."""
        running = self.hanging_download(w)
        run(w, base + "dash/m.mpd", "details")
        w.download()
        waiting = w.queue.items[-1]
        self.check(waiting.status == "waiting" and len(list(w.rows)) == 2, "second download waits behind the first")
        waiting.cancel()
        self.check(self.wait_for(lambda: len(list(w.rows)) == 1), "cancelling a waiting download removes its row")
        running.cancel()
        self.check(self.wait_for(lambda: running.status == "cancelled"), "running download cancelled")
        row = w.rows.get_first_child()
        self.check(row is not None and self.wait_for(lambda: row.stats.get_label() == "Cancelled"),
                   "cancelled running download keeps a Cancelled row")
        w.clear_finished()
        self.check(w.rows.get_first_child() is None, "rows cleared")

    def result_while_on_downloads_flow(self, w, base):
        """A finished analysis (or error) doesn't pull the user off the Downloads page; Back lands on the result."""
        for url, state in ((base + "dash/m.mpd", "details"), ("http://127.0.0.1:1/x", "error")):
            w.reset()
            w.entry.set_text(via(url))
            w.surprise()
            w.toggle_downloads()
            self.check(self.wait_for(lambda: w.cancel is None), f"analysis for {state} finished")
            spin(0.3)
            self.check(w.stack.get_visible_child_name() == "downloads", f"{state} result leaves Downloads page alone")
            w.toggle_downloads()
            reach(w, state)
        w.reset()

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

    def surprise_only_flow(self, w, base):
        """Surprise me is the only way in: one suggested button, Enter runs it, nothing sign-in or clipboard."""
        w.reset()
        button = w.entry.get_next_sibling()
        self.check(button.get_label() == "Surprise me" and button.has_css_class("suggested-action"),
                   "Surprise me is the paste screen's suggested button")
        self.check("Find video" not in shown(w.entry_page), "no Find video on the paste screen")
        w.entry.set_text(via(base + "dash/m.mpd"))
        w.entry.emit("activate")
        reach(w, "details")
        self.check(w.skip_button.get_visible(), "Enter in the link field runs Surprise me (Skip on its pick)")
        w.reset()
        self.check(w.lookup_action("clipboard-watch") is None and not hasattr(w, "clip_banner"),
                   "no Clipboard watch action or Clipboard prompt")
        pathlib.Path(app.settings_path()).write_text("[save]\nclipboard_watch=true\n")
        old = app.Window(self)
        self.check(old.lookup_action("clipboard-watch") is None, "an old clipboard_watch setting is ignored")
        os.environ["VDL_BROWSER"] = "google-chrome"  # a browser the old Browser sign-in would have offered
        w.fail(app.core.AppError("login_required"))
        self.check(not w.error_action.get_visible(), "a sign-in error never offers a Browser sign-in")
        del os.environ["VDL_BROWSER"]
        run(w, "http://127.0.0.1:1/x", "error")  # Retry on a Surprise error searches again
        self.check(w.error_action.get_visible() and w.error_action.get_label() == "Retry", "Surprise error has Retry")
        w.error_action.emit("clicked")
        reach(w, "analysing")
        reach(w, "error")
        run(w, base + "slow.html", "analysing")  # Cancel on the Looking page goes back to the paste screen
        w.cancel_work()
        reach(w, "entry")

    def hanging_download(self, w):
        """A running download that only ends when cancelled, without depending on the fixture server's timing."""
        real = app.core.download

        def hang(video, fmt, folder, progress, cancel):
            cancel.wait()
            raise app.core.AppError("cancelled")
        app.core.download = hang
        w.download()
        item = w.queue.items[-1]
        self.check(self.wait_for(lambda: item.status == "running"), "hanging download running")
        app.core.download = real
        return item

    def quit_flow(self, w, base):
        """Analysing works while a download runs, Escape leaves it alone, quitting asks and leaves no Engine."""
        run(w, base + "slow.html", "details")
        w.download()
        item = w.queue.items[-1]
        self.check(self.wait_for(lambda: item.status == "running"), "slow download running")
        run(w, base + "dash/m.mpd", "details")  # analyse and pick a Format while the other runs
        w.reset()
        w.escape()
        spin(0.3)
        self.check(item.status == "running", "Escape leaves downloads alone")
        self.check(w.close_requested() is True, "quit asks while a download runs")
        cancel_all = w.queue.cancel_all
        w.queue.cancel_all = lambda: (time.sleep(1), cancel_all())  # a slow wait must not freeze the window
        started = time.time()
        w.quit_answered("quit")
        self.check(time.time() - started < 0.5, "quit does not wait on the main thread")
        self.wait_for(lambda: item.status == "cancelled")
        mine = subprocess.run(["pgrep", "-P", str(os.getpid())], capture_output=True, text=True).stdout.split()
        # the fixtures server's own ffmpeg (lavfi) stays; anything else is a leftover Engine process
        children = [c for c in mine if b"lavfi" not in pathlib.Path(f"/proc/{c}/cmdline").read_bytes()]
        self.check(item.status == "cancelled" and not children, "quit cancels and leaves no Engine process")
        self.check(not [f for f in os.listdir(w.folder) if f.startswith(".")], "no partial files")

    def parallel_setting(self, w):
        """The Parallel downloads item starts off, switches the queue, and survives a restart and a new Save folder."""
        self.check(not app.Window(self).queue._parallel and not app.remembered_parallel(), "parallel starts off")
        self.check(app.Window(self).searcher is None, "a new window holds no Surprise searcher")
        w.activate_action("win.parallel-downloads", None)
        again = app.Window(self)
        self.check(w.queue._parallel and again.queue._parallel, "parallel on after restart")
        self.check(again.lookup_action("parallel-downloads").get_state().get_boolean(), "menu item checked")
        again.set_folder(tempfile.mkdtemp(prefix="vdl-smoke-pick-"))
        self.check(app.Window(self).queue._parallel, "parallel kept when the Save folder changes")
        path = app.settings_path()
        for junk in ("\x00\xffnot a keyfile", "[save]\nparallel_downloads=maybe\n"):
            pathlib.Path(path).write_text(junk)
            self.check(not app.Window(self).queue._parallel, "corrupt settings mean off")
        w.activate_action("win.parallel-downloads", None)
        self.check(not app.remembered_parallel(), "parallel off again")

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


def fixture_searcher(candidates, analyse, rng):
    """A Searcher with the real 10-minute minimum; the fixture videos are short, so they are given a long length."""
    def with_length(url, cancel=None):
        return dataclasses.replace(analyse(url, cancel), duration=core.SURPRISE_MIN_DURATION)
    return real_searcher(candidates, with_length, rng)


real_searcher, discovery.Searcher = discovery.Searcher, fixture_searcher
smoke = Smoke()
smoke.set_flags(smoke.get_flags() | Gio.ApplicationFlags.NON_UNIQUE)  # run even if the app is already open
smoke.run([])
print(f"screenshots: {OUT}")
if failures:
    print("FAILED:", ", ".join(failures))
sys.exit(1 if failures else 0)
