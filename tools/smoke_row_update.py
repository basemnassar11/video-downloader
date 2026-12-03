"""The GUI smoke's Update engine on a failed row: who gets the button, what an update retries, what it leaves.

Called by tools/gui_smoke.py; not run on its own. Updates and downloads are faked: no run of the smoke touches GitHub.
"""
import threading

import app

core = app.core


def flow(smoke, w, base, run):
    check, calls, gate = smoke.check, [], threading.Event()
    real_download, real_update = core.download, core.update_engine

    def hang(video, fmt, folder, progress, cancel, tmp=None):
        calls.append(1)
        cancel.wait()
        raise core.AppError("cancelled")

    def failed(category):
        """A row whose download failed with `category`; its Retry then runs `hang`."""
        run(w, base + "dash/m.mpd", "details")

        def broken(*args, **kwargs):
            core.download = hang
            raise core.AppError(category)
        core.download = broken
        w.download()
        row = w.rows.get_last_child()
        smoke.wait_for(row.retry.get_visible)  # the row, not only the item: it refreshes on the main loop
        return row

    def press(row, ok=True):
        """Press the row's Update engine, with an update held at the gate until it is released."""
        gate.clear()
        core.update_engine = (lambda: gate.wait() and "test") if ok else gate_then_fail
        row.update.emit("clicked")

    def gate_then_fail():
        gate.wait()
        raise core.AppError("network")

    def release():
        gate.set()
        smoke.wait_for(lambda: w.get_application().lookup_action("update-engine").get_enabled(), 5)
        smoke.wait_for(lambda: False, 0.3)  # a retry, if any, reaches the queue

    toasts = []
    w.toast = lambda text, *a: toasts.append(text)
    outdated, network, other = failed("engine_outdated"), failed("network"), failed("engine_error")
    w.toggle_downloads()
    check(outdated.update.get_visible() and other.update.get_visible(), "an Engine failure's row has Update engine")
    check(not network.update.get_visible(), "a network failure's row has no Update engine")
    check(outdated.stats.get_label().endswith("Update the engine, then try again."), "row gives the table's advice")

    press(outdated)
    check(not outdated.update.get_sensitive() and not other.update.get_sensitive(),
          "every row's Update engine is off while an update runs")
    check(outdated.retry.get_sensitive(), "Retry stays pressable while an update runs")
    release()
    smoke.wait_for(lambda: calls, 5)
    check(outdated.item.status in ("waiting", "running") and len(calls) == 1, "a done update retries the row")
    check(other.item.status == "failed" and network.item.status == "failed", "other failed rows stay failed")
    check(other.update.get_sensitive(), "Update engine is back once the update ends")
    check(not outdated.update.get_visible(), "a retried row has no Update engine")
    check(toasts[-1] == "Engine is up to date (test)", "the update's usual toast")
    outdated.item.cancel()
    smoke.wait_for(lambda: outdated.item.status == "cancelled")
    check(not outdated.update.get_visible(), "a cancelled row has no Update engine")

    press(other, ok=False)
    release()
    check(toasts[-1] == "Couldn't reach the site." and w.stack.get_visible_child_name() == "downloads",
          "a failed update shows a toast and keeps the Downloads page")
    check(other.item.status == "failed" and other.update.get_visible() and other.retry.get_visible(),
          "a failed update leaves the row failed with both buttons")

    calls.clear()
    press(other)

    def offline(*args, **kwargs):
        core.download = hang  # a second retry, if any, would be counted
        raise core.AppError("network")
    core.download = offline
    other.retry.emit("clicked")  # retried by hand during the update, and failed again
    smoke.wait_for(lambda: other.item.error and other.item.error.category == "network")
    release()
    check(other.item.status == "failed" and other.item.error.category == "network" and not calls,
          "a row retried by hand during the update is not retried again, even when it failed again")

    gone = failed("engine_outdated")
    calls.clear()
    press(gone)
    w.clear_finished()
    release()
    check(not calls and gone.get_parent() is None and gone.item.status == "failed",
          "a row cleared during the update is not retried")

    row = failed("engine_outdated")
    gate.clear()
    core.update_engine = lambda: gate.wait() and "test"
    w.update_engine()  # from the menu
    check(not row.update.get_sensitive(), "the menu's update turns the row's Update engine off")
    release()
    check(row.item.status == "failed", "the menu's update retries no row")

    reran = []
    press(row)
    w.retry = lambda: reran.append(1)
    w.fail(core.AppError("network"))  # an error page shows while the row's update runs
    release()
    check(w.stack.get_visible_child_name() == "error" and not reran,
          "a row's update leaves the error page and its Retry alone")
    check(row.item.status in ("waiting", "running"), "the row is retried behind the error page")
    row.item.cancel()
    smoke.wait_for(lambda: row.item.status == "cancelled")
    w.clear_finished()
    del w.toast
    core.download, core.update_engine = real_download, real_update
    w.reset()
