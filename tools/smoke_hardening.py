"""The GUI smoke's hardening flow: the guards added in v1.4.2, each driven through the real window.

Called by tools/gui_smoke.py; not run on its own.
"""
import dataclasses
import threading

import app
from gi.repository import Gdk, GLib, Gtk


def shown_text(widget, label):
    """What the user sees in the label under `widget` whose source text is `label` (markup or plain)."""
    child = widget.get_first_child()
    while child:
        if isinstance(child, Gtk.Label) and child.get_label() == label:
            return child.get_text()
        found = shown_text(child, label)
        if found is not None:
            return found
        child = child.get_next_sibling()
    return None


def flow(smoke, w, base, run):
    check = smoke.check
    run(w, base + "dash/m.mpd", "details")
    video = w.video

    # Find video and Surprise me wait for a link
    buttons = [w.entry.get_next_sibling()]
    buttons.append(buttons[0].get_next_sibling())
    w.reset()
    for text, on in (("", False), ("   ", False), (base, True)):
        w.entry.set_text(text)
        check([b.get_sensitive() for b in buttons] == [on, on], f"Find video and Surprise me for {text!r}: {on}")

    # text with & and < shows as typed, never blanked by markup parsing
    w.fail(app.core.AppError("network", "https://x.test/?a=1&b=<2>"))
    check(shown_text(w.error_page, w.error_page.get_description()) == "https://x.test/?a=1&b=<2>",
          "error detail with & shows as typed")
    folder = w.folder
    w.set_folder("/tmp/Tom & Jerry")
    check(shown_text(w.folder_row, "/tmp/Tom & Jerry") == "/tmp/Tom & Jerry", "Save to folder with & shows")
    w.set_folder(folder)

    # a late thumbnail of an earlier video, and a non-http one, never land
    fetches, real = [], app.background
    app.background = lambda fn, *args, done, fail: fetches.append(done)
    w.got_video(dataclasses.replace(video, thumbnail="file:///etc/hostname"))
    check(not fetches and not w.thumb.get_visible(), "file:// thumbnail not fetched")
    w.got_video(dataclasses.replace(video, thumbnail="http://127.0.0.1:1/a.png"))
    app.background = real
    w.got_video(dataclasses.replace(video, title="Another video", thumbnail=None))
    png = Gdk.MemoryTexture.new(1, 1, Gdk.MemoryFormat.R8G8B8A8, GLib.Bytes.new(b"\0\0\0\xff"), 4)
    fetches[0](png.save_to_png_bytes().get_data())
    check(w.thumb.get_paintable() is None and not w.thumb.get_visible(), "late thumbnail of an earlier video dropped")

    # no Formats: Download waits for Show all formats
    w.got_video(dataclasses.replace(video, formats=[]))
    check(not w.download_button.get_sensitive(), "no Formats: Download disabled")
    w.show_all.set_active(True)
    check(w.download_button.get_sensitive(), "Show all formats enables Download")
    w.got_video(video)

    # a Save folder that went away: a toast with Change…, nothing queued
    toasts, add = [], w.toasts.add_toast
    w.toasts.add_toast = lambda t: (toasts.append(t), add(t))
    queued = len(w.queue.items)
    w.folder = "/nonexistent-vdl-smoke"
    w.download()
    w.folder = folder
    check(len(w.queue.items) == queued and toasts and toasts[-1].get_button_label() == "Change…",
          "missing Save folder: toast offers Change…, nothing queued")

    # Update engine runs once at a time; its network failure's Retry retries the update
    gate, real = threading.Event(), app.core.update_engine
    app.core.update_engine = lambda: gate.wait() and "test"
    action = w.get_application().lookup_action("update-engine")
    w.update_engine()
    check(not action.get_enabled(), "Update engine disabled while updating")
    gate.set()
    check(smoke.wait_for(action.get_enabled, 5), "Update engine enabled again")

    def offline():
        raise app.core.AppError("network")
    app.core.update_engine = offline
    w.reset()
    w.update_engine()
    smoke.wait_for(lambda: w.stack.get_visible_child_name() == "error", 5)
    check(w.retry == w.update_engine, "update's network Retry retries the update")

    # an outdated Engine on every try shows Update engine; a failed update then a good one reruns the search
    analyse = app.core.analyse

    def outdated(url, cancel=None):
        raise app.core.AppError("engine_outdated")
    app.core.analyse = outdated
    run(w, base + "dash/m.mpd", "error", "surprise_engine_outdated")
    check(w.error_action.get_visible() and w.error_action.get_label() == "Update engine",
          "Surprise error with an outdated Engine shows Update engine")
    app.core.analyse = analyse
    w.error_action.emit("clicked")  # the update fails (offline): Retry retries the update
    smoke.wait_for(lambda: w.retry == w.update_engine, 5)
    app.core.update_engine = lambda: "test"
    w.retry_last()
    check(smoke.wait_for(lambda: w.stack.get_visible_child_name() == "details", 30),
          "a successful update from the error page reruns the search")
    app.core.update_engine = real

    # an update started from the menu on another page forgets the old search: its failed Retry then succeeding resets
    app.core.analyse = outdated
    run(w, base + "dash/m.mpd", "error")
    app.core.analyse = analyse
    app.core.update_engine = offline
    w.error_action.emit("clicked")  # fails offline: the error page's rerun is kept for this update's Retry
    smoke.wait_for(lambda: w.retry == w.update_engine, 5)
    w.reset()
    w.update_engine()  # from the menu, not the error page
    smoke.wait_for(lambda: w.stack.get_visible_child_name() == "error", 5)
    app.core.update_engine = lambda: "test"
    w.retry_last()
    check(smoke.wait_for(lambda: w.stack.get_visible_child_name() == "entry", 30),
          "an update started from the menu does not rerun an old search")
    app.core.update_engine = real

    # a second analysis cancels the first
    w.reset()
    w.entry.set_text(base + "slow.html")
    w.surprise()
    first = w.cancel
    w.surprise()
    check(first.is_set() and w.cancel is not first, "second analysis cancels the first")
    w.escape()
    w.toasts.add_toast = add
