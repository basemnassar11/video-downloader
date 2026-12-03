"""The GUI smoke's download notification flow: what the app is asked to send, and what a click shows.

Used by tools/gui_smoke.py; not run on its own.
"""
import app
from gi.repository import Gio

# set by gui_smoke.py, which runs as __main__ and so cannot be imported back from here
reach = run = spin = None


def record_what_is_built():
    """Gio.Notification has no getters: note the title, body and default action on each one as it is built."""
    new, set_body, set_action = Gio.Notification.new, Gio.Notification.set_body, Gio.Notification.set_default_action

    def build(title):
        n = new(title)
        n.rec = {"title": title}
        return n
    Gio.Notification.new = staticmethod(build)
    Gio.Notification.set_body = lambda n, body: (n.rec.update(body=body), set_body(n, body))[1]
    Gio.Notification.set_default_action = lambda n, action: (n.rec.update(action=action), set_action(n, action))[1]


record_what_is_built()  # at import: other flows send notifications too, whether or not the window is active


class Notifications:
    """Mixed into the smoke's application: records every notification instead of sending it."""
    sent = []

    def send_notification(self, nid, notification):
        r = notification.rec
        self.sent.append((nid, r["title"], r["body"], r["action"]))


def flow(smoke, w, base):
    """Inactive window: a finished and a failed download each notify, a retry replaces; active or cancelled: none."""
    check, sent = smoke.check, smoke.sent
    sent.clear()
    w.is_active = lambda: False  # the window is behind the browser
    def details():  # Download leaves the details page, so each download starts from a fresh analysis
        run(w, base + "dash/m.mpd", "details")
    details()
    title = w.video.title
    w.download()
    check(smoke.wait_for(lambda: len(sent) == 1), "finished download sends one notification")
    check(sent and sent[0][1:] == ("Downloaded", title, "app.show-downloads"),
          "finished notification: Downloaded, the title, and the action that shows Downloads")

    real = app.core.download

    def broken(*args):
        raise app.core.AppError("network")
    app.core.download = broken
    details()
    w.download()
    failed = w.queue.items[-1]
    check(smoke.wait_for(lambda: len(sent) == 2), "failed download sends one notification")
    row = w.rows.get_last_child()
    check(len(sent) == 2 and sent[1][1:3] == ("Download failed", f"{title} · {failed.error.row_text()}"),
          "failed notification: title, then the row's own error message")
    check(len(sent) == 2 and sent[0][0] != sent[1][0], "each download has its own notification id")
    app.core.download = real
    row.retry.emit("clicked")
    check(smoke.wait_for(lambda: len(sent) == 3 and failed.status == "finished"), "retried download notifies")
    check(len(sent) == 3 and sent[2][0] == sent[1][0] and sent[2][1] == "Downloaded",
          "a retried download's notification reuses its id, so it replaces the failure")

    w.is_active = lambda: True  # the user is looking at it
    details()
    w.download()
    check(smoke.wait_for(lambda: w.queue.items[-1].status == "finished"), "download finishes in an active window")
    spin(0.5)
    check(len(sent) == 3, "no notification while the window is active")

    w.is_active = lambda: False
    details()
    slow = smoke.hanging_download(w)
    slow.cancel()
    check(smoke.wait_for(lambda: slow.status == "cancelled"), "hanging download cancelled")
    spin(0.5)
    check(len(sent) == 3, "a cancelled download never notifies")
    w.clear_finished()

    # a click shows the Downloads page and leaves a Surprise search running
    run(w, base + "slow.html", "analysing")
    smoke.activate_action("show-downloads", None)
    reach(w, "downloads")
    check(w.cancel is not None and not w.cancel.is_set(), "the notification's action leaves the search running")
    w.toggle_downloads()
    w.cancel_work()
    reach(w, "entry")
    smoke.activate_action("show-downloads", None)
    reach(w, "downloads")
    smoke.activate_action("show-downloads", None)
    check(w.stack.get_visible_child_name() == "downloads" and w.came_from == "entry",
          "the action again stays on the Downloads page, Back still lands on the entry")
    w.toggle_downloads()
    reach(w, "entry")
    del w.is_active
