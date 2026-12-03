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

from background import background, on_main  # noqa: E402
import core  # noqa: E402
import surprise  # noqa: E402
from settings import (engine_checked_today, remember, remember_engine_checked,  # noqa: E402
                      remembered_folder, remembered_parallel)
from download_queue import DownloadQueue  # noqa: E402
from downloads_page import DownloadRow, build_downloads, build_recent, update_count  # noqa: E402
from pages import build_details, build_error, build_setup, button, clock, describe, page, show_error  # noqa: E402

APP_ID = "io.github.videodownloader.VideoDownloader"
THUMB_MAX = 8_000_000  # bytes; a thumbnail bigger than this is not a thumbnail


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Video Downloader", default_width=640, default_height=640)
        self.cancel = None
        self.video = None
        self.searcher = None  # the Surprise Searcher of the last search; Skip draws from it
        parallel_on = remembered_parallel()
        self.queue = DownloadQueue(parallel=parallel_on)
        self.came_from = "entry"
        self.retry = None
        self.rerun = None  # the retry action to run once an Update engine started on the error page succeeds
        self.folder = (remembered_folder() or GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DOWNLOAD)
                       or GLib.get_home_dir())

        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.toasts = Adw.ToastOverlay(child=self.stack)
        header = Adw.HeaderBar()
        parallel = Gio.SimpleAction.new_stateful("parallel-downloads", None,
                                                 GLib.Variant.new_boolean(parallel_on))
        parallel.connect("activate", lambda a, _: self.set_parallel(not a.get_state().get_boolean()))
        self.add_action(parallel)
        menu = Gio.Menu()
        menu.append("Parallel downloads", "win.parallel-downloads")
        menu.append("Update engine", "app.update-engine")
        menu.append("About", "app.about")
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu, tooltip_text="Menu"))
        header.pack_end(build_downloads(self))
        view = Adw.ToolbarView(content=self.toasts)
        view.add_top_bar(header)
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
                               description="Paste the link of a video page, or of a site that lists videos.",
                               icon="video-x-generic-symbolic")
        self.stack.add_named(self.entry_page, "entry")
        # analysing
        self.analysing_page = page("Looking for a video…", Adw.Spinner(width_request=32, height_request=32),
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

        if os.access(core.engine_path(), os.X_OK):
            self.reset()
            self.check_engine()  # not after setup: an Engine just downloaded is the newest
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
        background(core.ensure_engine, lambda p: on_main(self.setup_progress, p),
                   done=finished(lambda _: self.reset()), fail=finished(self.fail))

    def setup_progress(self, p):
        self.setup_bar.pulse() if p is None else self.setup_bar.set_fraction(p / 100)

    def fail(self, e):
        self.cancel = None
        if e.category == "cancelled":
            return self.reset()
        show_error(self, e)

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

    # --- find video and surprise me -----------------------------------------------

    def analyse(self):
        """Find video: analyse the entry's Page URL; its Primary video, of any length, goes to the details page."""
        url = self.entry.get_text().strip()
        if not url:
            return
        self.retry = self.analyse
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

    def got_video(self, video, skippable=False):
        """Show video on the details page; only a Surprise pick (skippable) offers Skip."""
        self.cancel = None
        self.video = video
        self.skip_button.set_visible(skippable)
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
        formats = self.video.all_formats if self.show_all.get_active() else self.video.formats
        default = core.default_format(formats)
        for f in formats:
            title, subtitle = describe(f)
            check = Gtk.CheckButton(group=group, active=f is default)
            group = group or check
            check.connect("toggled", lambda c, f=f: c.get_active() and setattr(self, "choice", f))
            row = Adw.ActionRow(title=title, subtitle=subtitle, activatable_widget=check, use_markup=False)
            row.add_prefix(check)
            self.formats.add(row)
            self.format_rows.append(row)
            if f is default:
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

        def run(cancel):  # a failure's partial folder stays with the row, for Retry to continue from
            try:
                return core.download(video, fmt, folder, lambda p: on_main(row.progress, p), cancel, row.partial)
            except Exception as e:
                row.partial = getattr(e, "partial_dir", None)
                raise
        row.item = self.queue.submit(run, on_change=lambda item: on_main(self.item_changed, row, item.status))
        update_count(self)

    def clear_finished(self):
        gone = self.queue.clear_finished()
        row = self.rows.get_first_child()
        while row:
            nxt = row.get_next_sibling()
            if row.item in gone:
                row.discard_partial()
                self.rows.remove(row)
            row = nxt
        update_count(self)

    def item_changed(self, row, status):  # status as it was at this change; the row may have moved on since
        if row.item.status == "cancelled" and not row.item.started:  # never ran (again): nothing to show or keep
            row.discard_partial()
            if row.get_parent() is self.rows:  # Clear finished may have taken it already
                self.rows.remove(row)
        else:
            row.refresh()
            if status == row.item.status in ("finished", "failed") and not self.is_active():  # not an outdated event
                self.notify_ended(row, status)
        update_count(self)

    def notify_ended(self, row, status):
        """How a Queued download ended, for a user looking elsewhere. One id per download, so a Retry replaces."""
        title = row.title
        if status == "finished":
            note = Gio.Notification.new("Downloaded")
            note.set_body(title)
        else:
            note = Gio.Notification.new("Download failed")
            note.set_body(f"{title} · {row.item.error.row_text()}")
        note.set_default_action("app.show-downloads")
        self.get_application().send_notification(f"download-{id(row.item)}", note)

    def show_downloads(self):
        self.present()
        if self.stack.get_visible_child_name() != "downloads":
            self.toggle_downloads()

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
        if self.cancel:
            self.cancel.set()  # an analysis under way must not start an Engine process behind the quit

        def wait():
            self.queue.cancel_all()  # waits for every Engine process to end; the count is then zero
            on_main(self.quit_now)
        threading.Thread(target=wait, daemon=True).start()  # not on the main thread: the window stays alive

    def quit_now(self):
        row = self.rows.get_first_child()
        while row:  # failed downloads keep partial files until now
            row.discard_partial()
            row = row.get_next_sibling()
        self.close()

    # --- engine -------------------------------------------------------------------

    def engine_busy(self, on):
        """While the Engine is being fetched or updated, Update engine waits."""
        self.get_application().lookup_action("update-engine").set_enabled(not on)
        self.error_action.set_sensitive(not on)

    def check_engine(self):
        """Once a day, offer a newer Engine; a check that got no answer shows nothing and tries again next launch."""
        if engine_checked_today():
            return

        def done(check):
            if check.answered:
                remember_engine_checked()
            if check.newer and self.get_application().lookup_action("update-engine").get_enabled():
                self.toast("A newer engine is available", "Update",
                           lambda: self.get_application().activate_action("update-engine", None))
        background(core.newer_engine, done=done, fail=lambda e: None)

    def update_engine(self):
        if self.stack.get_visible_child_name() != "error":
            self.rerun = None  # only an update started on the error page reruns its search
        elif self.retry != self.update_engine:  # a Retry of a failed update must not forget the search
            self.rerun = self.retry
        self.toast("Updating engine…")
        self.engine_busy(True)

        def done(version):
            self.engine_busy(False)
            self.toast(f"Engine is up to date ({version})")
            rerun, self.rerun = self.rerun, None
            if self.stack.get_visible_child_name() == "error":
                self.retry = rerun
                if self.retry:
                    self.retry_last()  # the same search, with the updated Engine
                else:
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
                         ("show-downloads", lambda *_: self.props.active_window.show_downloads()),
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
