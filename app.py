#!/usr/bin/env python3
"""Video Downloader: GTK4/libadwaita window over Core. Presentation only.

Run from the repo: python3 app.py
"""
import os
import sys
import threading
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gi  # noqa: E402

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

import core  # noqa: E402

APP_ID = "io.github.videodownloader.VideoDownloader"


SETTINGS = ("video-downloader", "settings.ini")


def remembered_folder():
    """The last Save folder the user picked, if it is usable right now; None otherwise."""
    kf = GLib.KeyFile()
    try:
        kf.load_from_file(os.path.join(GLib.get_user_config_dir(), *SETTINGS), GLib.KeyFileFlags.NONE)
        folder = kf.get_string("save", "folder")
    except GLib.Error:
        return None  # no file yet, or unreadable: use the default
    return folder if os.path.isdir(folder) and os.access(folder, os.W_OK) else None


def remember_folder(folder):
    """Store the Save folder; failing to remember it never gets in the way of a download."""
    kf = GLib.KeyFile()
    kf.set_string("save", "folder", folder)
    path = os.path.join(GLib.get_user_config_dir(), *SETTINGS)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        kf.save_to_file(path)
    except (OSError, GLib.Error):
        pass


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


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Video Downloader", default_width=640, default_height=640)
        self.cancel = None
        self.video = None
        self.path = None
        self.retry = None
        self.folder = (remembered_folder() or GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
                       or GLib.get_home_dir())

        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.toasts = Adw.ToastOverlay(child=self.stack)
        header = Adw.HeaderBar()
        menu = Gio.Menu()
        menu.append("Update engine", "app.update-engine")
        menu.append("About", "app.about")
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu, tooltip_text="Menu"))
        view = Adw.ToolbarView(content=self.toasts)
        view.add_top_bar(header)
        self.set_content(view)

        # setup
        self.setup_bar = Gtk.ProgressBar(width_request=300)
        self.stack.add_named(page("Setting up", self.setup_bar,
                                  description="Downloading the download engine (one time only)…",
                                  icon="folder-download-symbolic"), "setup")
        # entry
        self.entry = Gtk.Entry(placeholder_text="Paste a page link", width_request=420,
                               input_purpose=Gtk.InputPurpose.URL)
        self.entry.connect("activate", lambda *_: self.analyse())
        find = button("Find video", self.analyse, "suggested-action")
        self.stack.add_named(page("Video Downloader", self.entry, find,
                                  description="Paste the link of a page with a video on it.",
                                  icon="video-x-generic-symbolic"), "entry")
        # analysing
        self.stack.add_named(page("Looking for the video…", Adw.Spinner(width_request=32, height_request=32),
                                  button("Cancel", self.cancel_work)), "analysing")
        # details
        self.thumb = Gtk.Picture(width_request=192, height_request=108, content_fit=Gtk.ContentFit.COVER)
        self.thumb.add_css_class("card")
        self.title = Gtk.Label(wrap=True, xalign=0, css_classes=["title-3"])
        self.duration = Gtk.Label(xalign=0, css_classes=["dim-label"])
        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, valign=Gtk.Align.CENTER)
        info.append(self.title)
        info.append(self.duration)
        top = Gtk.Box(spacing=18)
        top.append(self.thumb)
        top.append(info)
        self.formats = Adw.PreferencesGroup(title="Format")
        self.show_all = Adw.SwitchRow(title="Show all formats")
        self.show_all.connect("notify::active", lambda *_: self.fill_formats())
        self.folder_row = Adw.ActionRow(title="Save to", subtitle=self.folder)
        change = Gtk.Button(label="Change…", valign=Gtk.Align.CENTER)
        change.connect("clicked", lambda *_: self.pick_folder())
        self.folder_row.add_suffix(change)
        options = Adw.PreferencesGroup()
        options.add(self.show_all)
        options.add(self.folder_row)
        self.download_button = button("Download", self.download, "suggested-action")
        actions = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER)
        actions.append(button("Back", self.reset))
        actions.append(self.download_button)
        details = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=18, margin_bottom=18)
        for w in (top, self.formats, options, actions):
            details.append(w)
        self.stack.add_named(Gtk.ScrolledWindow(child=Adw.Clamp(child=details, margin_start=12, margin_end=12),
                                                hscrollbar_policy=Gtk.PolicyType.NEVER), "details")
        # downloading
        self.bar = Gtk.ProgressBar(width_request=360, show_text=True)
        self.stats = Gtk.Label(css_classes=["dim-label"])
        self.downloading = page("Downloading", self.bar, self.stats, button("Cancel", self.cancel_work),
                                icon="folder-download-symbolic")
        self.stack.add_named(self.downloading, "downloading")
        # done
        done_actions = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER)
        done_actions.append(button("Open file", lambda: self.launch(False), "suggested-action"))
        done_actions.append(button("Show in folder", lambda: self.launch(True)))
        self.done_page = page("Download complete", done_actions, button("New download", self.reset),
                              icon="emblem-ok-symbolic")
        self.stack.add_named(self.done_page, "done")
        # error
        self.error_action = button("", self.error_action_clicked, "suggested-action")
        self.error_page = page("", self.error_action, button("Back", self.reset), icon="dialog-error-symbolic")
        self.stack.add_named(self.error_page, "error")

        keys = Gtk.ShortcutController(scope=Gtk.ShortcutScope.MANAGED)
        keys.add_shortcut(Gtk.Shortcut(trigger=Gtk.ShortcutTrigger.parse_string("Escape"),
                                       action=Gtk.CallbackAction.new(lambda *_: self.escape() or True)))
        self.add_controller(keys)

        if os.access(core.engine_path(), os.X_OK):
            self.reset()
        else:
            self.setup()

    # --- states -----------------------------------------------------------------

    def show(self, name):
        self.stack.set_visible_child_name(name)

    def reset(self):
        self.cancel = None
        self.show("entry")
        self.entry.grab_focus()

    def setup(self):
        self.setup_bar.set_fraction(0)
        self.show("setup")
        background(core.ensure_engine, lambda p: GLib.idle_add(self.setup_progress, p),
                   done=lambda _: self.reset(), fail=self.fail)

    def setup_progress(self, p):
        self.setup_bar.pulse() if p is None else self.setup_bar.set_fraction(p / 100)

    # error categories whose suggested action is a button; the rest show it as advice
    BUTTONS = {"engine_outdated": "update_engine", "engine_error": "update_engine", "engine_missing": "setup",
               "network": "retry_last"}

    def fail(self, e):
        self.cancel = None
        if e.category == "cancelled":
            return self.reset() if self.stack.get_visible_child_name() == "analysing" else self.show("details")
        self.error_category = e.category
        self.error_page.set_title(e.message)
        button = self.BUTTONS.get(e.category)
        self.error_action.set_visible(bool(button))
        self.error_action.set_label("Retry" if button == "retry_last" else e.action)
        self.error_page.set_description("\n".join(filter(None, (e.detail, None if button else e.action))) or None)
        self.show("error")

    def error_action_clicked(self):
        getattr(self, self.BUTTONS[self.error_category])()

    def retry_last(self):
        if self.retry:
            self.retry()

    def escape(self):
        if self.cancel:
            self.cancel_work()
        elif self.stack.get_visible_child_name() in ("details", "done", "error"):
            self.reset()

    def cancel_work(self):
        if self.cancel:
            self.cancel.set()
            if self.stack.get_visible_child_name() == "analysing":
                self.cancel = None
                self.reset()  # don't wait for a slow page fetch; its late result is dropped

    # --- analyse ------------------------------------------------------------------

    def analyse(self):
        url = self.entry.get_text().strip()
        if not url:
            return
        self.retry = self.analyse
        self.cancel = token = threading.Event()
        self.show("analysing")
        current = lambda: self.cancel is token and not token.is_set()  # noqa: E731
        background(core.analyse, url, token, done=lambda v: current() and self.got_video(v),
                   fail=lambda e: current() and self.fail(e))

    def got_video(self, video):
        self.cancel = None
        self.video = video
        self.title.set_label(video.title)
        self.duration.set_label("Duration " + clock(video.duration))
        self.thumb.set_paintable(None)
        self.thumb.set_visible(bool(video.thumbnail))
        if video.thumbnail:
            background(lambda u: urllib.request.urlopen(u, timeout=15).read(), video.thumbnail,
                       done=self.got_thumb, fail=lambda e: self.thumb.set_visible(False))
        self.show_all.set_active(False)
        self.fill_formats()
        self.show("details")
        self.download_button.grab_focus()

    def got_thumb(self, data):
        try:
            self.thumb.set_paintable(Gdk.Texture.new_from_bytes(GLib.Bytes.new(data)))
        except GLib.Error:
            self.thumb.set_visible(False)

    def fill_formats(self):
        if getattr(self, "format_rows", None):
            for row in self.format_rows:
                self.formats.remove(row)
        self.format_rows, self.choice, group = [], None, None
        for i, f in enumerate(self.video.all_formats if self.show_all.get_active() else self.video.formats):
            title, subtitle = describe(f)
            check = Gtk.CheckButton(group=group, active=i == 0)  # first row = best quality
            group = group or check
            check.connect("toggled", lambda c, f=f: c.get_active() and setattr(self, "choice", f))
            row = Adw.ActionRow(title=title, subtitle=subtitle, activatable_widget=check)
            row.add_prefix(check)
            self.formats.add(row)
            self.format_rows.append(row)
            if i == 0:
                self.choice = f

    def pick_folder(self):
        dialog = Gtk.FileDialog(title="Save to", initial_folder=Gio.File.new_for_path(self.folder))

        def picked(d, result):
            try:
                folder = d.select_folder_finish(result).get_path()
            except GLib.Error:
                return  # dialog dismissed
            self.set_folder(folder)
        dialog.select_folder(self, None, picked)

    def set_folder(self, folder):
        self.folder = folder
        self.folder_row.set_subtitle(folder)
        remember_folder(folder)

    # --- download -----------------------------------------------------------------

    def download(self):
        if self.cancel or not self.choice:
            return  # one download at a time
        self.retry = self.download
        self.cancel = threading.Event()
        self.download_button.set_sensitive(False)
        self.bar.set_fraction(0)
        self.bar.set_text("0%")
        self.stats.set_label("Starting…")
        self.downloading.set_title(self.video.title)
        self.show("downloading")

        def finished(path):
            self.cancel = None
            self.download_button.set_sensitive(True)
            self.path = path
            self.done_page.set_description(os.path.basename(path))
            self.show("done")

        def failed(e):
            self.download_button.set_sensitive(True)
            self.fail(e)

        background(core.download, self.video, self.choice, self.folder,
                   lambda p: GLib.idle_add(self.progress, p), self.cancel, done=finished, fail=failed)

    def progress(self, p):
        if p.percent is not None:
            self.bar.set_fraction(p.percent / 100)
            self.bar.set_text(f"{p.percent:.0f}%")
        if p.phase != "downloading":
            self.stats.set_label(p.phase.capitalize() + "…")
        else:
            speed = f"{p.speed / 1e6:.1f} MB/s" if p.speed else "—"
            self.stats.set_label(f"Downloading · {speed} · {clock(p.eta)} left")

    def launch(self, containing_folder):
        launcher = Gtk.FileLauncher.new(Gio.File.new_for_path(self.path))
        if containing_folder:
            launcher.open_containing_folder(self, None, None)
        else:
            launcher.launch(self, None, None)

    # --- engine -------------------------------------------------------------------

    def update_engine(self):
        self.toasts.add_toast(Adw.Toast(title="Updating engine…"))

        def done(version):
            self.toasts.add_toast(Adw.Toast(title=f"Engine is up to date ({version})"))
            if self.stack.get_visible_child_name() == "error":
                self.reset()
        background(core.update_engine, done=done, fail=self.fail)


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS)
        for name, cb in (("update-engine", lambda *_: self.props.active_window.update_engine()),
                         ("about", lambda *_: self.about())):
            action = Gio.SimpleAction(name=name)
            action.connect("activate", cb)
            self.add_action(action)

    def do_activate(self):
        (self.props.active_window or Window(self)).present()

    def about(self):
        Adw.AboutDialog(application_name="Video Downloader", application_icon=APP_ID, version=core.VERSION,
                        comments="Download the main video from a web page.").present(self.props.active_window)


if __name__ == "__main__":
    sys.exit(App().run(sys.argv))
