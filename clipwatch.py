"""Clipboard watch wiring for the Video Downloader window: offer to analyse a newly copied link.

Presentation only, like surprise.py. The URL check is Core's; the clipboard is read only when the window
gains focus (or returns to the paste screen), and nothing copied is stored anywhere or fetched before "Analyse".
"""
from gi.repository import Adw, GLib, GObject, Gtk

import core


def build(win):
    """The Clipboard prompt: a banner with an Analyse button and a close button, hidden until a new link."""
    win.clip_on = False
    # links prompted, dismissed or analysed, or already copied when turned on; memory only
    win.clip_seen = set()
    win.clip_link = None  # the offered link, kept apart from the banner text
    win.clip_banner = Adw.Banner(button_label="Analyse", hexpand=True, use_markup=False)
    win.clip_close = Gtk.Button(icon_name="window-close-symbolic", tooltip_text="Dismiss", valign=Gtk.Align.CENTER,
                                css_classes=["flat"])
    win.clip_banner.bind_property("revealed", win.clip_close, "visible", GObject.BindingFlags.SYNC_CREATE)
    win.clip_banner.connect("button-clicked", lambda *_: accept(win))
    win.clip_close.connect("clicked", lambda *_: win.clip_banner.set_revealed(False))
    win.connect("notify::is-active", lambda *_: win.is_active() and check(win))
    win.stack.connect("notify::visible-child-name", lambda *_: check(win))
    bar = Gtk.Box()
    bar.append(win.clip_banner)
    bar.append(win.clip_close)
    return bar


def turn(win, on):
    """Switch Clipboard watch; whatever is on the clipboard right now counts as seen."""
    win.clip_on = on
    if on:
        read(win, win.clip_seen.add)
    else:
        win.clip_banner.set_revealed(False)


def read(win, use):
    """Hand the clipboard's trimmed text to `use`; an empty, image or unreadable clipboard is ignored."""
    def done(clipboard, result):
        try:
            text = clipboard.read_text_finish(result)
        except GLib.Error:
            return
        if text and text.strip():
            use(text.strip())
    win.get_clipboard().read_text_async(None, done)


def check(win):
    """Offer a new link from the clipboard, on the paste screen only."""
    if not win.clip_on or win.stack.get_visible_child_name() != "entry":
        win.clip_banner.set_revealed(False)
        return
    read(win, lambda text: offer(win, text))


def offer(win, text):
    if text in win.clip_seen or not core.is_page_url(text):
        return
    win.clip_seen.add(text)
    win.clip_link = text
    win.clip_banner.set_title(f"Analyse this video?\n{text}")
    win.clip_banner.set_revealed(win.clip_on and win.stack.get_visible_child_name() == "entry")


def accept(win):
    win.clip_banner.set_revealed(False)
    win.entry.set_text(win.clip_link)
    win.analyse()
