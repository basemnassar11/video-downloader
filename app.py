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

from background import background  # noqa: E402
import clipwatch  # noqa: E402
import core  # noqa: E402
import surprise  # noqa: E402
from download_queue import DownloadQueue  # noqa: E402
from downloads_page import DownloadRow, build_downloads, build_recent, update_count  # noqa: E402
from pages import build_details, build_error, build_setup, button, clock, describe, page  # noqa: E402

APP_ID = "io.github.videodownloader.VideoDownloader"
THUMB_MAX = 8_000_000  # bytes; a thumbnail bigger than this is not a thumbnail


SETTINGS = ("video-downloader", "settings.ini")


def settings_path():
    return os.path.join(GLib.get_user_config_dir(), *SETTINGS)


def load_settings():
    """The settings file as a KeyFile; empty when it is missing or unreadable."""
    kf = GLib.KeyFile()
    try:
        kf.load_from_file(settings_path(), GLib.KeyFileFlags.NONE)
    except GLib.Error:
        return GLib.KeyFile()  # a half-loaded corrupt file must not leak into what we save back
    return kf


def remembered_folder():
    """The last Save folder the user picked, if it is usable right now; None otherwise."""
    try:
        folder = load_settings().get_string("save", "folder")
    except GLib.Error:
        return None  # not stored yet: use the default
    return folder if os.path.isdir(folder) and os.access(folder, os.W_OK) else None


def remembered_flag(key):
    """Whether a checkable menu setting was left on; off when unset or unreadable."""
    try:
        return load_settings().get_boolean("save", key)
    except GLib.Error:
        return False


def remembered_parallel():
    return remembered_flag("parallel_downloads")


def remember(key, value):
    """Store one setting; failing to remember it never gets in the way of a download."""
    kf = load_settings()
    (kf.set_boolean if isinstance(value, bool) else kf.set_string)("save", key, value)
    try:
        os.makedirs(os.path.dirname(settings_path()), exist_ok=True)
        kf.save_to_file(settings_path())
    except (OSError, GLib.Error):
        pass


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Video Downloader", default_width=640, default_height=640)
        self.cancel = None
        self.video = None
        parallel_on = remembered_parallel()
        self.queue = DownloadQueue(parallel=parallel_on)
        self.came_from = "entry"
        self.retry = None
        self.folder = (remembered_folder() or GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
                       or GLib.get_home_dir())

        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.toasts = Adw.ToastOverlay(child=self.stack)
        header = Adw.HeaderBar()
        parallel = Gio.SimpleAction.new_stateful("parallel-downloads", None,
                                                 GLib.Variant.new_boolean(parallel_on))
        parallel.connect("activate", lambda a, _: self.set_parallel(not a.get_state().get_boolean()))
        self.add_action(parallel)
        watch_on = remembered_flag("clipboard_watch")
        watch = Gio.SimpleAction.new_stateful("clipboard-watch", None, GLib.Variant.new_boolean(watch_on))
        watch.connect("activate", lambda a, _: self.set_clipboard_watch(not a.get_state().get_boolean()))
        self.add_action(watch)
        menu = Gio.Menu()
        menu.append("Parallel downloads", "win.parallel-downloads")
        menu.append("Watch clipboard", "win.clipboard-watch")
        menu.append("Update engine", "app.update-engine")
        menu.append("About", "app.about")
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu, tooltip_text="Menu"))
        header.pack_end(build_downloads(self))
        view = Adw.ToolbarView(content=self.toasts)
        view.add_top_bar(header)
        view.add_top_bar(clipwatch.build(self))
        self.set_content(view)

        build_setup(self)
        # entry
        self.entry = Gtk.Entry(placeholder_text="Paste a page link", width_request=420,
                               input_purpose=Gtk.InputPurpose.URL)
        self.entry.connect("activate", lambda *_: self.analyse())
        find = button("Find video", self.analyse, "suggested-action")
        surprise_me = button("Surprise me", self.surprise, "flat")
        for b in (find, surprise_me):
            b.set_sensitive(False)  # nothing to look at until a link is pasted
            self.entry.connect("changed", lambda e, b=b: b.set_sensitive(bool(e.get_text().strip())))
        self.entry_page = page("Video Downloader", self.entry, find, surprise_me, build_recent(self),
                               description="Paste the link of a page with a video on it.",
                               icon="video-x-generic-symbolic")
        self.stack.add_named(self.entry_page, "entry")
        # analysing
        self.analysing_page = page("Looking for the video…", Adw.Spinner(width_request=32, height_request=32),
                                   button("Cancel", self.cancel_work))
        self.stack.add_named(self.analysing_page, "analysing")
        build_details(self)
        build_error(self)

        keys = Gtk.ShortcutController(scope=Gtk.ShortcutScope.MANAGED)
        keys.add_shortcut(Gtk.Shortcut(trigger=Gtk.ShortcutTrigger.parse_string("Escape"),
                                       action=Gtk.CallbackAction.new(lambda *_: self.escape() or True)))
        self.add_controller(keys)
        self.connect("close-request", lambda *_: self.close_requested())
        self.closing = False  # the quit question is up, or downloads are being cancelled to quit

        self.clip_on = watch_on  # already on at launch: what is on the clipboard still counts as new
        if os.access(core.engine_path(), os.X_OK):
            self.reset()
        else:
            self.setup()

    # --- states -----------------------------------------------------------------

    def show(self, name):
        self.stack.set_visible_child_name(name)

    def show_result(self, name):
        """Show a finished analysis, unless the user went to the Downloads page meanwhile: Back lands on it then."""
        if self.stack.get_visible_child_name() == "downloads" and self.came_from == "analysing":
            self.came_from = name
        else:
            self.show(name)

    def reset(self):
        self.cancel = None
        self.show("entry")
        self.entry.grab_focus()

    def setup(self):
        self.setup_bar.set_fraction(0)
        self.show("setup")
        self.engine_busy(True)

        def finished(handle):
            return lambda result: self.engine_busy(False) or handle(result)
        background(core.ensure_engine, lambda p: GLib.idle_add(self.setup_progress, p),
                   done=finished(lambda _: self.reset()), fail=finished(self.fail))

    def setup_progress(self, p):
        self.setup_bar.pulse() if p is None else self.setup_bar.set_fraction(p / 100)

    # error categories whose suggested action is a button; the rest show it as advice
    BUTTONS = {"engine_outdated": "update_engine", "engine_error": "update_engine", "engine_missing": "setup",
               "network": "retry_last"}

    def fail(self, e):
        self.cancel = None
        if e.category == "cancelled":
            return self.reset()
        self.error_category = e.category
        self.error_page.set_title(e.message)
        button = self.BUTTONS.get(e.category)
        self.error_action.set_visible(bool(button))
        self.error_action.set_label("Retry" if button == "retry_last" else e.action)
        text = "\n".join(filter(None, (e.detail, None if button else e.action)))
        self.error_page.set_description(GLib.markup_escape_text(text) if text else None)  # description is markup
        self.show_result("error")

    def error_action_clicked(self):
        getattr(self, self.BUTTONS[self.error_category])()

    def retry_last(self):
        if self.retry:
            self.retry()

    def escape(self):
        if self.cancel:
            self.cancel_work()
        elif self.stack.get_visible_child_name() in ("details", "downloads", "error"):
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
        self.clip_seen.add(url)  # a link analysed any way never prompts again this session
        if self.cancel:
            self.cancel.set()  # a second Enter must not leave the first analysis running unseen
        self.cancel = token = threading.Event()
        self.analysing_page.set_title("Looking for the video…")
        self.show("analysing")
        current = lambda: self.cancel is token and not token.is_set()  # noqa: E731
        background(core.analyse, url, token, done=lambda v: current() and self.got_video(v),
                   fail=lambda e: current() and self.fail(e))

    def surprise(self):
        surprise.start(self)

    def skip(self):
        surprise.skip(self)

    def got_video(self, video):
        self.cancel = None
        self.video = video
        self.skip_button.set_visible(False)  # only a Surprise pick offers Skip
        self.title.set_label(video.title)
        self.duration.set_label("Duration " + clock(video.duration))
        self.thumb.set_paintable(None)
        thumb = video.thumbnail if (video.thumbnail or "").startswith(("https://", "http://")) else None
        self.thumb.set_visible(bool(thumb))
        if thumb:  # a late thumbnail of an earlier video must not land on this one
            background(lambda u: urllib.request.urlopen(u, timeout=15).read(THUMB_MAX), thumb,
                       done=lambda data: self.video is video and self.got_thumb(data),
                       fail=lambda e: self.video is video and self.thumb.set_visible(False))
        self.show_all.set_active(False)
        self.fill_formats()
        self.show_result("details")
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
            row = Adw.ActionRow(title=title, subtitle=subtitle, activatable_widget=check, use_markup=False)
            row.add_prefix(check)
            self.formats.add(row)
            self.format_rows.append(row)
            if i == 0:
                self.choice = f
        self.download_button.set_sensitive(self.choice is not None)  # no Formats: try Show all formats

    def pick_folder(self):
        dialog = Gtk.FileDialog(title="Save to", initial_folder=Gio.File.new_for_path(self.folder))

        def picked(d, result):
            try:
                folder = d.select_folder_finish(result).get_path()
            except GLib.Error:
                return  # dialog dismissed
            if folder:
                self.set_folder(folder)
            else:  # a network location with no local path: the Engine cannot write there
                self.toast("Choose a folder on this computer")
        dialog.select_folder(self, None, picked)

    def set_folder(self, folder):
        self.folder = folder
        self.folder_row.set_subtitle(folder)
        remember("folder", folder)

    def set_parallel(self, on):
        self.lookup_action("parallel-downloads").set_state(GLib.Variant.new_boolean(on))
        self.queue.set_parallel(on)
        remember("parallel_downloads", on)

    def set_clipboard_watch(self, on):
        self.lookup_action("clipboard-watch").set_state(GLib.Variant.new_boolean(on))
        clipwatch.turn(self, on)
        remember("clipboard_watch", on)

    # --- download -----------------------------------------------------------------

    def download(self):
        if not self.choice:
            return
        if not (os.path.isdir(self.folder) and os.access(self.folder, os.W_OK)):  # unplugged, deleted, read-only
            return self.toast(f"Can't save to {os.path.basename(self.folder) or self.folder}", "Change…",
                              self.pick_folder)
        self.enqueue(self.video, self.choice, self.folder)  # the Save folder in effect right now
        self.toast("Added to downloads")
        self.reset()

    def toast(self, text, button=None, cb=None):
        toast = Adw.Toast(title=text, use_markup=False, button_label=button)
        if cb:
            toast.connect("button-clicked", lambda *_: cb())
        self.toasts.add_toast(toast)

    def enqueue(self, video, fmt, folder):
        row = DownloadRow(self, video, fmt, folder)
        self.rows.append(row)

        def run(cancel):
            return core.download(video, fmt, folder, lambda p: GLib.idle_add(row.progress, p), cancel)
        row.item = self.queue.submit(run, on_change=lambda item: GLib.idle_add(self.item_changed, row))
        update_count(self)

    def clear_finished(self):
        gone = self.queue.clear_finished()
        row = self.rows.get_first_child()
        while row:
            nxt = row.get_next_sibling()
            if row.item in gone:
                self.rows.remove(row)
            row = nxt
        update_count(self)

    def item_changed(self, row):
        if row.item.status == "cancelled" and not row.item.started:  # never ran: nothing to show
            if row.get_parent() is self.rows:  # Clear finished may have taken it already
                self.rows.remove(row)
        else:
            row.refresh()
        update_count(self)

    def toggle_downloads(self):
        if self.stack.get_visible_child_name() == "downloads":
            self.show(self.came_from)
        else:
            self.came_from = self.stack.get_visible_child_name()
            self.show("downloads")

    def close_requested(self):
        """Ask before quitting with downloads waiting or running; return True to keep the window open."""
        n = self.queue.active()
        if not n:
            return False
        if self.closing:  # already asked, or already cancelling: one question at a time
            return True
        self.closing = True
        dialog = Adw.AlertDialog(heading=f"Cancel {n} download{'s' * (n != 1)} and quit?")
        dialog.add_response("keep", "Keep downloading")
        dialog.add_response("quit", "Cancel and quit")
        dialog.set_response_appearance("quit", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("keep")
        dialog.set_close_response("keep")
        dialog.connect("response", lambda _, response: self.quit_answered(response))
        dialog.present(self)
        return True

    def quit_answered(self, response):
        if response != "quit":
            self.closing = False
            return
        self.toast("Cancelling downloads…")

        def wait():
            self.queue.cancel_all()  # waits for every Engine process to end; the count is then zero
            GLib.idle_add(self.close)
        threading.Thread(target=wait, daemon=True).start()  # not on the main thread: the window stays alive

    # --- engine -------------------------------------------------------------------

    def engine_busy(self, on):
        """While the Engine is being fetched or updated, Update engine waits."""
        self.get_application().lookup_action("update-engine").set_enabled(not on)
        self.error_action.set_sensitive(not on)

    def update_engine(self):
        self.toast("Updating engine…")
        self.engine_busy(True)

        def done(version):
            self.engine_busy(False)
            self.toast(f"Engine is up to date ({version})")
            if self.stack.get_visible_child_name() == "error":
                self.reset()

        def fail(e):
            self.engine_busy(False)
            if self.cancel:  # an analysis is under way: don't pull the user off it
                return self.toast(e.message)
            self.retry = self.update_engine  # a network failure's Retry retries the update, not the last link
            self.fail(e)
        background(core.update_engine, done=done, fail=fail)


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
