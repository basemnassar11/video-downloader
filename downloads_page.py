"""The Downloads page: one row per Queued download, and the header button that opens it. Presentation only."""
import dataclasses
import os
import shutil

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GObject, Gtk, Pango  # noqa: E402

import core  # noqa: E402
from pages import button, clock  # noqa: E402


def small_button(label, cb, accessible):
    b = Gtk.Button(label=label, valign=Gtk.Align.CENTER)
    b.update_property([Gtk.AccessibleProperty.LABEL], [accessible])
    b.connect("clicked", lambda *_: cb())
    return b


class DownloadRow(Gtk.ListBoxRow):
    """Title, quality line, Progress and buttons of one Queued download; refresh() follows its status."""

    def __init__(self, win, title, quality, folder, conversion=False, video=None):
        super().__init__(activatable=False, selectable=False)
        self.win, self.item, self.title, self.conversion = win, None, title, conversion
        self.video = video
        self.noun = noun = "conversion" if conversion else "download"
        self.partial = None  # the folder a failed attempt left, for Retry to continue from
        self.signin_browser = None
        self.signin_tried = bool(video and video.request_context and video.request_context.browser)
        title_label = Gtk.Label(label=title, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, xalign=0,
                                css_classes=["heading"])
        quality_label = Gtk.Label(label=quality, xalign=0, css_classes=["dim-label"])
        self.bar = Gtk.ProgressBar()
        self.stats = Gtk.Label(label="Waiting", xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR,
                               css_classes=["dim-label"])
        self.cancel = small_button("Cancel", lambda: self.item.cancel(), f"Cancel {noun} of {title}")
        self.signin = small_button("", self.signin_item, f"Try {noun} of {title} with browser sign-in")
        self.retry = small_button("Retry", self.retry_item, f"Retry {noun} of {title}")
        self.update = small_button("Update engine", lambda: win.update_engine(self),
                                   f"Update engine, then retry {noun} of {title}")
        self.update.set_sensitive(win.get_application().lookup_action("update-engine").get_enabled())
        self.open = small_button("Open", lambda: self.launch(False), f"Open {title}")
        self.folder = small_button("Show in folder", lambda: self.launch(True), f"Show {title} in folder")
        actions = Gtk.Box(spacing=6, halign=Gtk.Align.END)
        for b in (self.cancel, self.signin, self.retry, self.update, self.open, self.folder):
            actions.append(b)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, margin_top=12, margin_bottom=12,
                      margin_start=12, margin_end=12)
        for w in (title_label, quality_label, self.bar, self.stats, actions):
            box.append(w)
        self.set_child(box)
        # the same download, as a one-line row for the entry page's Downloads list
        self.summary = Adw.ActionRow(title=title, use_markup=False, title_lines=1, subtitle_lines=1,
                                     activatable=True)
        self.summary.connect("activated", lambda *_: win.toggle_downloads())
        self.stats.bind_property("label", self.summary, "subtitle", GObject.BindingFlags.SYNC_CREATE,
                                 lambda _, text: self._summary_subtitle(text))
        self.refresh()

    def _summary_subtitle(self, text):
        if self.item and self.item.status == "failed" and self.item.error:
            err = self.item.error
            detail = " ".join(err.detail.split()) if err.detail else ""
            return f"{err.message} — {detail}" if detail else err.message
        return text.split("\n")[0]

    def retry_item(self):
        self.item.retry()
        self.refresh()  # Waiting at once, so a second click has no button to press

    def signin_item(self):
        if not self.signin_browser or not self.video:
            return
        ctx = dataclasses.replace(self.video.request_context) if self.video.request_context else core.RequestContext()
        ctx.browser = self.signin_browser
        self.video = dataclasses.replace(self.video, request_context=ctx)
        self.signin_tried = True
        self.retry_item()

    def discard_partial(self):
        if self.partial:
            shutil.rmtree(self.partial, ignore_errors=True)
            self.partial = None

    def progress(self, p):
        if p.percent is not None:
            self.bar.set_fraction(p.percent / 100)
        if p.phase == "converting" and p.percent is not None and p.percent < 100:  # the Engine's step reports 100
            self.stats.set_label(f"Converting · {p.percent:.0f}%")
        elif p.phase != "downloading":
            self.stats.set_label(p.phase.capitalize() + "…")
        else:
            speed = f"{p.speed / 1e6:.1f} MB/s" if p.speed else "—"
            done = f"{p.percent:.0f}% · " if p.percent is not None else ""
            self.stats.set_label(f"Downloading · {done}{speed} · {clock(p.eta)} left")

    def refresh(self):
        status = self.item.status if self.item else "waiting"
        self.bar.set_visible(status in ("waiting", "running"))
        self.cancel.set_visible(status in ("waiting", "running"))
        browser = None
        if (status == "failed" and not self.conversion and not self.signin_tried
                and self.video and self.item.error.category == "login_required"):
            browser = core.signin_browser()
        self.signin_browser = browser
        if browser:
            name = core.BROWSER_NAMES.get(browser, browser)
            self.signin.set_label(f"Try with {name} sign-in")
            self.signin.update_property([Gtk.AccessibleProperty.LABEL],
                                        [f"Try {self.noun} of {self.title} with {name} sign-in"])
        self.signin.set_visible(bool(browser))
        self.retry.set_visible(status == "failed")
        self.update.set_visible(status == "failed" and self.item.error.remedy == "update_engine")
        self.open.set_visible(status == "finished")
        self.folder.set_visible(status == "finished")
        if status == "waiting":  # also a failed download queued again: the bar keeps where it stopped
            self.stats.set_label("Waiting")
        elif status == "running" and self.stats.get_label() == "Waiting":
            self.stats.set_label("Starting…")
        elif status == "finished":
            self.stats.set_label(os.path.basename(self.item.result))
        elif status == "failed":
            self.stats.set_label(self.item.error.row_text())
        elif status == "cancelled":
            self.stats.set_label("Cancelled")

    def launch(self, containing_folder):
        launcher = Gtk.FileLauncher.new(Gio.File.new_for_path(self.item.result))
        if containing_folder:
            launcher.open_containing_folder(self.win, None, None)
        else:
            launcher.launch(self.win, None, None)


def build_downloads(win):
    """Add the Downloads page, and the header button that opens it (visible once there is something to show)."""
    win.rows = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
    column = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=18, margin_bottom=18)
    column.append(win.rows)
    actions = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER)  # one closing row, as on the details page
    actions.append(button("Back", win.toggle_downloads))
    actions.append(button("Clear finished", win.clear_finished))
    column.append(actions)
    win.stack.add_named(Gtk.ScrolledWindow(child=Adw.Clamp(child=column, margin_start=12, margin_end=12),
                                            hscrollbar_policy=Gtk.PolicyType.NEVER), "downloads")
    win.count = Adw.ButtonContent(icon_name="folder-download-symbolic")
    win.downloads_button = Gtk.Button(child=win.count, visible=False, tooltip_text="Downloads")
    win.downloads_button.connect("clicked", lambda *_: win.toggle_downloads())
    return win.downloads_button


SHOWN = 3  # rows on the entry page; the rest are behind "See all"


def build_recent(win):
    """The entry page's Downloads list: the newest Queued downloads, each opening the Downloads page."""
    win.recent = Adw.PreferencesGroup(title="Downloads", visible=False, margin_top=6)
    win.recent_shown = []
    win.see_all = Adw.ActionRow(activatable=True, use_markup=False)
    win.see_all.add_suffix(Gtk.Image(icon_name="go-next-symbolic"))
    win.see_all.connect("activated", lambda *_: win.toggle_downloads())
    return Adw.Clamp(child=win.recent, maximum_size=420, tightening_threshold=420)  # as wide as the entry


def show_recent(win):
    rows, r = [], win.rows.get_first_child()
    while r:
        rows.append(r)
        r = r.get_next_sibling()
    for s in win.recent_shown:
        win.recent.remove(s)
    win.recent_shown = [r.summary for r in rows[-SHOWN:]]
    if len(rows) > SHOWN:
        win.see_all.set_title(f"See all {len(rows)} downloads")
        win.recent_shown.append(win.see_all)
    for s in win.recent_shown:
        win.recent.add(s)
    win.recent.set_visible(bool(rows))
    # no icon and a smaller title while the list is showing, so the entry and the list both fit
    (win.entry_page.add_css_class if rows else win.entry_page.remove_css_class)("compact")
    win.entry_page.set_icon_name(None if rows else "video-x-generic-symbolic")


def update_count(win):
    """Show the number of waiting and running downloads on the header button."""
    n = win.queue.active()
    win.count.set_label(str(n) if n else "")
    win.downloads_button.set_visible(win.rows.get_first_child() is not None)
    win.downloads_button.update_property([Gtk.AccessibleProperty.LABEL],
                                         [f"Downloads, {n} waiting or running" if n else "Downloads"])
    show_recent(win)
