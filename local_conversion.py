"""Local conversion wiring for the Video Downloader window: pick a file, read it, choose what to convert to,
queue the conversion. Presentation only, like surprise.py; the conversion itself is convert.py.
"""
import os
import threading

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib, GObject, Gtk, Pango  # noqa: E402

import convert  # noqa: E402
from background import background, on_main  # noqa: E402
from downloads_page import DownloadRow  # noqa: E402
from pages import button, clock  # noqa: E402

EXTENSIONS = ("mp3", "m4a")


def build(win):
    """Add the convert page: the file, a "Convert to" choice, the Save folder and the actions."""
    win.source = None  # (path, duration) of the file being offered
    win.source_name = Gtk.Label(wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, xalign=0, css_classes=["title-3"])
    win.source_duration = Gtk.Label(xalign=0, css_classes=["dim-label"])
    info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    info.append(win.source_name)
    info.append(win.source_duration)
    win.convert_to = Adw.PreferencesGroup(title="Convert to")
    win.convert_checks, group = {}, None
    for ext in EXTENSIONS:
        check = Gtk.CheckButton(group=group, active=ext == "mp3")  # MP3 every time: the choice isn't remembered
        group = group or check
        row = Adw.ActionRow(title=ext.upper(), activatable_widget=check, use_markup=False)
        row.add_prefix(check)
        row.set_sensitive(ext == "mp3")  # M4A: not yet
        win.convert_to.add(row)
        win.convert_checks[ext] = check
    folder_row = Adw.ActionRow(title="Save to", use_markup=False)
    win.folder_row.bind_property("subtitle", folder_row, "subtitle", GObject.BindingFlags.SYNC_CREATE)  # one folder
    change = Gtk.Button(label="Change…", valign=Gtk.Align.CENTER)
    change.connect("clicked", lambda *_: win.pick_folder())
    folder_row.add_suffix(change)
    options = Adw.PreferencesGroup()
    options.add(folder_row)
    win.convert_button = button("Convert", lambda: start(win), "suggested-action")
    actions = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER)
    actions.append(button("Start over", win.reset))
    actions.append(win.convert_button)
    column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=18, margin_bottom=18)
    for w in (info, win.convert_to, options, actions):
        column.append(w)
    win.stack.add_named(Gtk.ScrolledWindow(child=Adw.Clamp(child=column, margin_start=12, margin_end=12),
                                            hscrollbar_policy=Gtk.PolicyType.NEVER), "convert")


def choose(win):
    """Convert a file…: a chooser for video and audio files; whatever is picked goes to chosen()."""
    media = Gtk.FileFilter(name="Video and audio files")
    media.add_mime_type("video/*")
    media.add_mime_type("audio/*")
    filters = Gio.ListStore.new(Gtk.FileFilter)
    filters.append(media)
    dialog = Gtk.FileDialog(title="Convert a file", filters=filters, default_filter=media)

    def picked(d, result):
        try:
            chosen(win, d.open_finish(result))
        except GLib.Error:
            return  # dialog dismissed
    dialog.open(win, None, picked)


def chosen(win, file):
    path = file.get_path()
    if path:
        read(win, path)
    else:  # a network location with no local path: ffmpeg is given paths
        win.toast("Choose a file on this computer")


def read(win, path):
    """Probe path in the background under "Reading the file…"; then the convert page, or the error page."""
    if win.cancel:
        win.cancel.set()  # never leave an earlier reading running unseen
    win.cancel = token = threading.Event()
    win.analysing_page.set_title("Reading the file…")
    win.show("analysing")
    current = lambda: win.cancel is token and not token.is_set()  # noqa: E731
    background(convert.probe, path, token, done=lambda found: current() and offer(win, path, found[0]),
               fail=lambda e: current() and win.fail(e))


def offer(win, path, duration):
    """Show the convert page for path, MP3 selected."""
    win.cancel = None
    win.source = path, duration
    win.source_name.set_label(os.path.basename(path))
    win.source_duration.set_label("Duration " + clock(duration))
    win.convert_checks["mp3"].set_active(True)
    win.show_result("convert")
    win.convert_button.grab_focus()


def start(win):
    """Convert: queue the conversion of the offered file into the Save folder, then back to the paste screen."""
    if not win.source or not win.folder_writable():
        return
    (path, _), folder = win.source, win.folder  # the Save folder in effect right now
    ext = next(e for e, check in win.convert_checks.items() if check.get_active())
    row = DownloadRow(win, os.path.basename(path), f"Audio · {ext.upper()} (converted)", folder, conversion=True)
    win.queue_row(row, lambda cancel: convert.to_audio(path, ext, folder, lambda p: on_main(row.progress, p), cancel))
    win.toast("Added to downloads")
    win.reset()
