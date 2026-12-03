"""Engine setup and Update engine wiring for the Video Downloader window: busy state, daily check, update.

Presentation only, like app.py; the Engine itself is engine.py. The Window takes these functions as its methods.
"""
import core
from background import background, on_main
from settings import engine_checked_today, remember_engine_checked


def setup(win):
    win.setup_bar.set_fraction(0)
    win.show("setup")
    win.engine_busy(True)

    def finished(handle):
        return lambda result: win.engine_busy(False) or handle(result)
    background(core.ensure_engine, lambda p: on_main(win.setup_progress, p),
               done=finished(lambda _: win.reset()), fail=finished(win.fail))


def setup_progress(win, p):
    win.setup_bar.pulse() if p is None else win.setup_bar.set_fraction(p / 100)


def busy(win, on):
    """While the Engine is being fetched or updated, Update engine waits."""
    win.get_application().lookup_action("update-engine").set_enabled(not on)
    win.error_action.set_sensitive(not on)
    for row in win.rows:
        row.update.set_sensitive(not on)


def check(win):
    """Once a day, offer a newer Engine; a check that got no answer shows nothing and tries again next launch."""
    if engine_checked_today():
        return

    def done(check):
        if check.answered:
            remember_engine_checked()
        if check.newer and win.get_application().lookup_action("update-engine").get_enabled():
            win.toast("A newer engine is available", "Update",
                      lambda: win.get_application().activate_action("update-engine", None))
    background(core.newer_engine, done=done, fail=lambda e: None)


def update(win, row=None):
    """Update the Engine; started from a failed download's row, retry that row afterwards, if it is still failed."""
    if not row:  # an update from a row retries only its row, and never touches the error page's rerun
        if win.stack.get_visible_child_name() != "error":
            win.rerun = None  # only an update started on the error page reruns its search
        elif win.retry != win.update_engine:  # a Retry of a failed update must not forget the search
            win.rerun = win.retry
    pressed = row and row.item.error  # each failure is a new error: still this one means still failed
    win.toast("Updating engine…")
    win.engine_busy(True)

    def done(version):
        win.engine_busy(False)
        win.toast(f"Engine is up to date ({version})")
        if row:  # retried by hand (even if it failed again) or removed by Clear finished meanwhile: leave it
            if row.item.error is pressed and row.get_parent() is win.rows:
                row.retry_item()
            return
        rerun, win.rerun = win.rerun, None
        if win.stack.get_visible_child_name() == "error":
            win.retry = rerun
            if win.retry:
                win.retry_last()  # the same search, with the updated Engine
            else:
                win.reset()

    def fail(e):
        win.engine_busy(False)
        if win.cancel or row:  # an analysis is under way, or the user is on the row: stay put
            return win.toast(e.message)
        win.retry = win.update_engine  # a network failure's Retry retries the update, not the last link
        win.fail(e)
    background(core.update_engine, done=done, fail=fail)
