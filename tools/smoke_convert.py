"""The GUI smoke's Local conversion flow: the button, Reading the file…, the convert page, a conversion row.

Called by tools/gui_smoke.py (or alone, with --only convert); not run on its own. The file dialog is stood in for by
calling the handler that follows it; no run touches the real Save folder.
"""
import os
import shutil
import tempfile
import threading

import app
import convert
import local_conversion
from gi.repository import Gio, Gtk
from test_convert_offline import LAVFI, SINE, ffmpeg_clip, fingerprint

core = app.core


def texts(widget):
    """Every label's text under widget, in tree order."""
    found = [widget.get_label()] if isinstance(widget, (Gtk.Label, Gtk.Button)) and widget.get_label() else []
    child = widget.get_first_child()
    while child:
        found += texts(child)
        child = child.get_next_sibling()
    return found


def find_button(widget, label):
    if isinstance(widget, Gtk.Button) and widget.get_label() == label:
        return widget
    child = widget.get_first_child()
    while child:
        if found := find_button(child, label):
            return found
        child = child.get_next_sibling()
    return None


def flow(smoke, w, reach, spin):
    check, wait = smoke.check, smoke.wait_for
    def clip_of(name, *args):  # built while the main loop spins: a window that stops answering gets closed
        path = os.path.join(media, name)
        builder = threading.Thread(target=ffmpeg_clip, args=(path, *args))
        builder.start()
        while builder.is_alive():
            spin(0.05)
        return path
    media = tempfile.mkdtemp(prefix="vdl-smoke-media-")
    clip = clip_of("holiday clip.mp4", *LAVFI, *SINE, "-c:v", "libx264", "-shortest")
    silent = clip_of("silent.mp4", *LAVFI, "-c:v", "libx264")
    junk = os.path.join(media, "junk.mp4")
    with open(junk, "wb") as f:
        f.write(b"not media\n" * 100)
    long = clip_of("long talk.wav", "-f", "lavfi", "-i", "sine=duration=14400:sample_rate=8000",
                   "-c:a", "pcm_u8")  # 4 hours: ~25 s to convert
    saved_folder, w.folder = w.folder, tempfile.mkdtemp(prefix="vdl-smoke-convert-")
    w.folder_row.set_subtitle(w.folder)
    toasts, add = [], w.toasts.add_toast
    w.toasts.add_toast = lambda t: (toasts.append(t.get_title()), add(t))
    real_to_audio, real_probe, real_remember = convert.to_audio, convert.probe, app.remember
    rows = lambda: len(list(w.rows))  # noqa: E731
    w.reset()

    # the button: always there, and no link needed
    w.entry.set_text("")
    button = find_button(w.entry_page, "Convert a file…")
    check(button is not None and button.get_sensitive() and not w.entry.get_text(),
          "the paste screen has Convert a file…, usable with no link")
    reach(w, "entry", "convert-entry")
    local_conversion.chosen(w, Gio.File.new_for_uri("https://example.com/a.mp4"))  # no local path
    check(toasts[-1:] == ["Choose a file on this computer"] and w.stack.get_visible_child_name() == "entry",
          "a file with no local path gets a toast and nothing else")

    # Reading the file… with Cancel, and a late result of a cancelled reading is dropped
    convert.probe = lambda path, cancel=None: (cancel.wait(3), (2.0, "aac"))[1]
    local_conversion.chosen(w, Gio.File.new_for_path(clip))
    check(w.stack.get_visible_child_name() == "analysing" and w.analysing_page.get_title() == "Reading the file…",
          "Reading the file… shows while the file is probed")
    w.cancel_work()
    reach(w, "entry")
    spin(3.5)
    check(w.stack.get_visible_child_name() == "entry", "a cancelled reading's late result changes nothing")
    convert.probe = real_probe

    # the convert page
    local_conversion.chosen(w, Gio.File.new_for_path(clip))
    reach(w, "convert", "convert")
    page = texts(w.stack.get_child_by_name("convert"))
    check(page[:2] == ["holiday clip.mp4", "Duration 0:02"], "the convert page shows the file name and duration")
    check("Convert to" in page and "Start over" in page and "Convert" in page, "the convert page has its groups")
    check(w.convert_checks["mp3"].get_active() and w.convert_checks["mp3"].is_sensitive()
          and w.convert_checks["m4a"].is_sensitive() and not w.convert_checks["m4a"].get_active(),
          "MP3 is selected, M4A can be chosen")
    mine, other = w.folder, tempfile.mkdtemp(prefix="vdl-smoke-other-")
    app.remember = lambda *args: None  # the smoke's settings file is not the place to try folders out
    w.set_folder(other)
    check(w.folder_row.get_subtitle() == other and other in texts(w.stack.get_child_by_name("convert")),
          "changing the Save folder changes both pages' Save to rows")
    w.set_folder(mine)
    app.remember = real_remember
    shutil.rmtree(other)
    w.escape()
    reach(w, "entry")  # Escape on the convert page returns to the paste screen

    # Convert: a writable-folder check, then a queued conversion that finishes
    before = fingerprint(clip)
    local_conversion.chosen(w, Gio.File.new_for_path(clip))
    reach(w, "convert")
    w.folder = os.path.join(w.folder, "gone")
    w.convert_button.emit("clicked")
    check(toasts[-1].startswith("Can't save to") and w.stack.get_visible_child_name() == "convert" and not rows(),
          "Convert in an unusable Save folder toasts and queues nothing")
    w.folder = os.path.dirname(w.folder)
    w.convert_button.emit("clicked")
    reach(w, "entry")
    check(toasts[-1] == "Added to downloads" and rows() == 1, "Convert queues the conversion and returns")
    item, row = w.queue.items[-1], w.rows.get_last_child()
    check(wait(lambda: item.status == "finished"), "the conversion finishes")
    check(item.result == os.path.join(w.folder, "holiday clip.mp3") and os.path.exists(item.result), "mp3 saved")
    check(wait(lambda: row.open.get_visible() and row.folder.get_visible()),
          "a finished row has Open and Show in folder")
    check(not row.update.get_visible() and not row.retry.get_visible(), "no Update engine or Retry on a finished row")
    check(["holiday clip.mp4", "Audio · MP3 (converted)"] == texts(row)[:2], "the row's title and quality line")
    check(before == fingerprint(clip), "the source is untouched")
    check(sorted(os.listdir(w.folder)) == ["holiday clip.mp3"], "nothing else is left in the Save folder")
    w.toggle_downloads()
    reach(w, "downloads", "convert-finished")
    w.toggle_downloads()
    reach(w, "entry")

    # M4A: choose the row, convert; the choice is not remembered by the next file
    local_conversion.chosen(w, Gio.File.new_for_path(clip))
    reach(w, "convert", "convert-m4a")
    w.convert_checks["m4a"].set_active(True)
    w.convert_button.emit("clicked")
    reach(w, "entry")
    item, row = w.queue.items[-1], w.rows.get_last_child()
    check(wait(lambda: item.status == "finished"), "the M4A conversion finishes")
    check(item.result == os.path.join(w.folder, "holiday clip.m4a") and os.path.exists(item.result), "m4a saved")
    check(["holiday clip.mp4", "Audio · M4A (converted)"] == texts(row)[:2], "the M4A row's title and quality line")
    local_conversion.chosen(w, Gio.File.new_for_path(clip))
    reach(w, "convert")
    check(w.convert_checks["mp3"].get_active(), "the next file starts on MP3 again")
    w.reset()
    w.toggle_downloads()
    reach(w, "downloads", "convert-m4a-finished")
    w.toggle_downloads()
    reach(w, "entry")
    os.unlink(item.result)
    w.clear_finished()

    # a failure: Conversion failed, no Update engine, Retry starts again; the notifications say Converted
    smoke.sent.clear()
    w.is_active = lambda: False

    def broken(*args):
        raise core.AppError("unreadable_file", "boom")
    convert.to_audio = broken
    local_conversion.chosen(w, Gio.File.new_for_path(clip))
    reach(w, "convert")
    w.convert_button.emit("clicked")
    failed, row = w.queue.items[-1], w.rows.get_last_child()
    check(wait(row.retry.get_visible) and not row.update.get_visible(),
          "a failed conversion has Retry, not Update engine")
    check("Couldn't read that file." in row.stats.get_label(), "the row says why")
    check(wait(lambda: len(smoke.sent) == 1) and smoke.sent[0][1:3] == ("Conversion failed",
          f"holiday clip.mp4 · {failed.error.row_text()}"), "a failed conversion notifies Conversion failed")
    convert.to_audio = real_to_audio
    row.retry.emit("clicked")
    check(wait(lambda: failed.status == "finished"), "Retry converts again")
    check(wait(lambda: len(smoke.sent) == 2) and smoke.sent[1][1:3] == ("Converted", "holiday clip.mp4")
          and smoke.sent[0][0] == smoke.sent[1][0], "the retry notifies Converted, replacing the failure")
    del w.is_active
    check(sorted(os.listdir(w.folder)) == ["holiday clip (2).mp3", "holiday clip.mp3"],
          "the second conversion didn't overwrite the first")
    w.clear_finished()

    # a running conversion: its Progress, counted by the quit question, then Cancel leaves nothing
    listing = sorted(os.listdir(w.folder))
    local_conversion.chosen(w, Gio.File.new_for_path(long))
    reach(w, "convert")
    w.convert_button.emit("clicked")
    running, row = w.queue.items[-1], w.rows.get_last_child()
    check(wait(lambda: row.stats.get_label().startswith("Converting · ")), "a running conversion shows Converting · N%")
    check(w.queue.active() == 1, "the quit question counts the running conversion")
    check(wait(lambda: row.bar.get_fraction() > 0) and row.cancel.get_visible(), "the bar moves and Cancel shows")
    w.toggle_downloads()
    reach(w, "downloads", "convert-running")
    w.toggle_downloads()
    reach(w, "entry")
    row.cancel.emit("clicked")
    check(wait(lambda: running.status == "cancelled" and row.stats.get_label() == "Cancelled"), "Cancel stops it")
    check(not row.retry.get_visible(), "a cancelled conversion has no Retry")
    check(sorted(os.listdir(w.folder)) == listing, "a cancelled conversion leaves no partial file or temp folder")
    w.clear_finished()

    # no duration: Converting… and the bar stays put
    unknown = local_conversion.DownloadRow(w, "x.mp3", "Audio · MP3 (converted)", w.folder, conversion=True)
    unknown.progress(core.Progress(percent=None, phase="converting"))
    check(unknown.stats.get_label() == "Converting…" and unknown.bar.get_fraction() == 0, "no duration: Converting…")
    unknown.progress(core.Progress(percent=100, phase="converting"))
    check(unknown.stats.get_label() == "Converting…", "the Engine's own convert step looks as before")

    # errors go to the error page, with Back, and queue nothing
    for path, shot, title in ((silent, "no-audio", "That file has no sound to convert."),
                              (junk, "unreadable", "Couldn't read that file.")):
        local_conversion.chosen(w, Gio.File.new_for_path(path))
        reach(w, "error", "convert-error-" + shot)
        check(w.error_page.get_title() == title and not w.error_action.get_visible(), f"error page: {title}")
        check(not w.queue.active() and not rows(), "nothing is queued")
        w.reset()
    local_conversion.chosen(w, Gio.File.new_for_path(clip))
    reach(w, "convert")
    w.reset()

    w.toasts.add_toast = add
    w.folder = saved_folder
    w.folder_row.set_subtitle(saved_folder)
    shutil.rmtree(media, ignore_errors=True)
