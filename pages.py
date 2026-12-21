"""Page building for the Video Downloader window: shared widget helpers and the setup, details and error pages.

Presentation only, like app.py; each builder takes the Window and adds its page to the window's stack.
"""
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk, Pango  # noqa: E402

import core  # noqa: E402
from engine import REMEDY_LABELS  # noqa: E402
from settings import remember, remembered_audio_only  # noqa: E402


def human_size(f):
    if f.size is None:
        return "unknown"
    n = float(f.size)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1000 or unit == "GB":
            break
        n /= 1000
    return f"{'~' if f.size_estimated else ''}{n:.1f} {unit}"


def clock(seconds):
    if seconds is None:
        return "unknown"
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"


def describe(f):
    title = f"{f.quality} · {f.container.upper()}" + (" (converted)" if f.convert else "")
    bits = []
    if f.width and f.height:
        bits.append(f"{f.width}×{f.height}")
    if f.fps:
        bits.append(f"{f.fps:g} fps")
    codecs = " + ".join(c.split(".")[0] for c in (f.vcodec, f.acodec) if c)
    if codecs:
        bits.append(codecs)
    if f.bitrate:
        bits.append(f"{f.bitrate:.0f} kbit/s")
    bits.append(human_size(f))
    return title, " · ".join(bits)


def button(label, cb, style=None):
    b = Gtk.Button(label=label, halign=Gtk.Align.CENTER)
    if style:
        b.add_css_class(style)
    b.add_css_class("pill")
    b.connect("clicked", lambda *_: cb())
    return b


def page(title, *children, description=None, icon=None):
    status = Adw.StatusPage(title=title, description=description, icon_name=icon)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12, halign=Gtk.Align.CENTER)
    for c in children:
        box.append(c)
    status.set_child(box)
    return status


def build_setup(win):
    """Add the Setup page (Engine download progress)."""
    win.setup_bar = Gtk.ProgressBar(width_request=300)
    win.stack.add_named(page("Setting up", win.setup_bar,
                              description="Downloading the download engine (one time only)…",
                              icon="folder-download-symbolic"), "setup")


def build_entry(win, recent):
    """Add the paste screen: the link entry, Find video, Surprise me, Convert a file… and the Downloads list."""
    win.entry = Gtk.Entry(placeholder_text="Paste a page link", width_request=420,
                          input_purpose=Gtk.InputPurpose.URL)
    win.entry.connect("activate", lambda *_: win.analyse())
    find = button("Find video", win.analyse, "suggested-action")
    surprise_me = button("Surprise me", win.surprise, "flat")
    convert_file = button("Convert a file…", win.convert_file, "flat")  # always possible: no link needed
    for b in (find, surprise_me):
        b.set_sensitive(False)  # nothing to look at until a link is pasted
        win.entry.connect("changed", lambda e, b=b: b.set_sensitive(bool(e.get_text().strip())))
    win.entry_page = page("Video Downloader", win.entry, find, surprise_me, convert_file, recent,
                          description="Paste the link of a video page, or of a site that lists videos.",
                          icon="video-x-generic-symbolic")
    win.stack.add_named(win.entry_page, "entry")


def build_details(win):
    """Add the details page: the video, its Formats, and the Save folder."""
    win.thumb = Gtk.Picture(width_request=192, height_request=108, content_fit=Gtk.ContentFit.COVER)
    win.thumb.add_css_class("card")
    # WORD_CHAR: a title can be a bare URL with nowhere to break
    win.title = Gtk.Label(wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, xalign=0, css_classes=["title-3"])
    win.duration = Gtk.Label(xalign=0, css_classes=["dim-label"])
    info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, valign=Gtk.Align.CENTER)
    info.append(win.title)
    info.append(win.duration)
    top = Gtk.Box(spacing=18)
    top.append(win.thumb)
    top.append(info)
    win.formats = Adw.PreferencesGroup(title="Format")
    win.audio_only = Adw.SwitchRow(title="Audio only", use_markup=False)
    win.audio_only_flip = win.audio_only.connect("notify::active", lambda row, _: (
        remember("audio_only", row.get_active()), win.fill_formats()))  # only the user's flip is remembered
    win.show_all = Adw.SwitchRow(title="Show all formats", use_markup=False)
    win.show_all.connect("notify::active", lambda *_: win.fill_formats())
    win.folder_row = Adw.ActionRow(title="Save to", subtitle=win.folder, use_markup=False)  # "Tom & Jerry"
    change = Gtk.Button(label="Change…", valign=Gtk.Align.CENTER)
    change.connect("clicked", lambda *_: win.pick_folder())
    win.folder_row.add_suffix(change)
    options = Adw.PreferencesGroup()
    options.add(win.audio_only)
    options.add(win.show_all)
    options.add(win.folder_row)
    win.download_button = button("Download", win.download, "suggested-action")
    actions = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER)
    win.back_button = button("Start over", win.reset)
    actions.append(win.back_button)
    win.skip_button = button("Skip", win.skip)
    actions.append(win.skip_button)
    actions.append(win.download_button)
    details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=18, margin_bottom=18)
    for w in (top, win.formats, options, actions):
        details.append(w)
    win.stack.add_named(Gtk.ScrolledWindow(child=Adw.Clamp(child=details, margin_start=12, margin_end=12),
                                            hscrollbar_policy=Gtk.PolicyType.NEVER), "details")


def set_audio_only(win, video):
    """Set the Audio only switch for a new video without remembering it: the remembered value, or off and
    greyed out when the video has no sound."""
    sound = core.has_sound(video)
    win.audio_only.handler_block(win.audio_only_flip)
    win.audio_only.set_active(sound and remembered_audio_only())
    win.audio_only.handler_unblock(win.audio_only_flip)
    win.audio_only.set_sensitive(sound)
    win.audio_only.set_subtitle("" if sound else "This video has no sound")


def build_error(win):
    """Add the error page."""
    remedies = {"retry": win.retry_last, "update_engine": win.update_engine, "setup": win.setup, "signin": win.signin}
    win.error_action = button("", lambda: remedies[win.error_remedy](), "suggested-action")
    win.error_page = page("", win.error_action, button("Back", win.reset), icon="dialog-error-symbolic")
    win.stack.add_named(win.error_page, "error")


def signin_label(browser):
    return f"Try with {core.BROWSER_NAMES.get(browser, browser)} sign-in"


def show_error(win, e, browser=None):
    """Fill the error page from an AppError and show it; with a browser, offer a Browser sign-in."""
    win.error_page.set_title(e.message)
    win.error_browser = browser
    win.error_remedy = action = "signin" if browser else e.remedy
    win.error_action.set_visible(bool(action))
    label = signin_label(browser) if action == "signin" else REMEDY_LABELS.get(action, "")
    win.error_action.set_label(label)
    text = "\n".join(filter(None, (e.detail, None if action else e.advice)))
    win.error_page.set_description(GLib.markup_escape_text(text) if text else None)  # description is markup
    win.show_result("error")
