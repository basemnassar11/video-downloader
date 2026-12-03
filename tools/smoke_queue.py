"""The GUI smoke's Download queue flows, as methods the Smoke class inherits.

Used by tools/gui_smoke.py; not run on its own.
"""
import os
import pathlib
import subprocess
import tempfile
import time

import app
import settings

# set by gui_smoke.py, which runs as __main__ and so cannot be imported back from here
reach = run = via = spin = None


class QueueFlows:
    def queue_flow(self, w):
        """Download adds a Queued download, shows a toast and the header count, and a row reaches finished."""
        toasts, add = [], w.toasts.add_toast
        w.toasts.add_toast = lambda t: (toasts.append(t.get_title()), add(t))
        w.download()
        self.check("Added to downloads" in toasts, "toast")
        reach(w, "entry")
        self.check(w.downloads_button.get_visible() and w.count.get_label() == "1", "header count is 1")
        item = w.queue.items[0]
        self.check(self.wait_for(lambda: item.status == "finished"), "row reaches finished")
        self.check(bool(item.result) and os.path.exists(item.result), "saved file")
        self.check(self.wait_for(lambda: w.count.get_label() == "") and w.downloads_button.get_visible(),
                   "header count back to none")
        w.toggle_downloads()
        reach(w, "downloads", "downloads")
        w.toggle_downloads()
        reach(w, "entry")

    def retry_and_clear_flow(self, w, base):
        """A failed row offers Retry (same video and Format again); Clear finished drops rows that are done."""
        left = self.failed_download(w, base)
        failed = w.queue.items[-1]
        row = w.rows.get_last_child()
        self.check(self.wait_for(row.retry.get_visible), "failed row has Retry")
        rows, items = len(list(w.rows)), len(w.queue.items)
        row.retry.emit("clicked")
        again = w.queue.items[-1]
        self.check(again is failed and len(w.queue.items) == items and len(list(w.rows)) == rows and row.item is failed,
                   "Retry reuses the failed row and adds no new one")
        self.check(not row.retry.get_visible(), "Retry disappears once pressed")
        self.check(self.wait_for(lambda: again.status == "finished"), "retried download finishes")
        self.check(bool(again.result) and os.path.dirname(again.result) == w.folder,
                   "retry saved to the same Save folder")
        self.check(not os.path.exists(left), "the retry continued in the failed attempt's folder and removed it")
        run(w, base + "dash/m.mpd", "details")
        slow = self.hanging_download(w)
        w.clear_finished()
        self.check(w.queue.items == [slow] and len(list(w.rows)) == 1, "Clear finished leaves only the running row")
        self.check(w.count.get_label() == "1", "header count unaffected by clearing")
        slow.cancel()
        self.check(self.wait_for(lambda: slow.status == "cancelled"), "hanging download cancelled")
        w.clear_finished()
        self.check(not w.queue.items and w.rows.get_first_child() is None, "Clear finished removes cancelled rows")

    def cancel_waiting_flow(self, w, base):
        """Cancelling a waiting download removes its row; cancelling a running one leaves a Cancelled row."""
        running = self.hanging_download(w)
        run(w, base + "dash/m.mpd", "details")
        w.download()
        waiting = w.queue.items[-1]
        self.check(waiting.status == "waiting" and len(list(w.rows)) == 2, "second download waits behind the first")
        waiting.cancel()
        self.check(self.wait_for(lambda: len(list(w.rows)) == 1), "cancelling a waiting download removes its row")
        running.cancel()
        self.check(self.wait_for(lambda: running.status == "cancelled"), "running download cancelled")
        row = w.rows.get_first_child()
        self.check(row is not None and self.wait_for(lambda: row.stats.get_label() == "Cancelled"),
                   "cancelled running download keeps a Cancelled row")
        w.clear_finished()
        self.check(w.rows.get_first_child() is None, "rows cleared")
        left = self.failed_download(w, base)
        failed, row = w.queue.items[-1], w.rows.get_last_child()
        run(w, base + "dash/m.mpd", "details")
        running = self.hanging_download(w)
        row.retry.emit("clicked")
        failed.cancel()  # cancelled while Waiting after a Retry: nothing to show, nothing to keep
        self.check(self.wait_for(lambda: not os.path.exists(left) and row.get_parent() is None),
                   "cancelling a retried waiting download removes its row and partial folder")
        running.cancel()
        self.check(self.wait_for(lambda: running.status == "cancelled"), "hanging download cancelled")
        w.clear_finished()

    def failed_download(self, w, base, category="network"):
        """A download that failed with `category` and left a partial folder; returns that folder."""
        run(w, base + "dash/m.mpd", "details")
        real, left = app.core.download, os.path.join(w.folder, ".vdl-smoke")

        def broken(*args, **kwargs):
            os.makedirs(left, exist_ok=True)  # what a failed attempt leaves
            error = app.core.AppError(category)
            error.partial_dir = left
            raise error
        app.core.download = broken
        w.download()
        row = w.rows.get_last_child()
        # item.status changes on the worker thread; the row refreshes later, on the main loop: wait on the row
        self.check(self.wait_for(row.retry.get_visible), "download fails")
        app.core.download = real
        return left

    def result_while_on_downloads_flow(self, w, base):
        """A finished analysis (or error) doesn't pull the user off the Downloads page; Back lands on the result."""
        for url, state in ((base + "dash/m.mpd", "details"), ("http://127.0.0.1:1/x", "error")):
            w.reset()
            w.entry.set_text(via(url))
            w.surprise()
            w.toggle_downloads()
            self.check(self.wait_for(lambda: w.cancel is None), f"analysis for {state} finished")
            spin(0.3)
            self.check(w.stack.get_visible_child_name() == "downloads", f"{state} result leaves Downloads page alone")
            w.toggle_downloads()
            reach(w, state)
        w.reset()

    def hanging_download(self, w):
        """A running download that only ends when cancelled, without depending on the fixture server's timing."""
        real = app.core.download

        def hang(video, fmt, folder, progress, cancel, tmp=None):
            cancel.wait()
            raise app.core.AppError("cancelled")
        app.core.download = hang
        w.download()
        item = w.queue.items[-1]
        self.check(self.wait_for(lambda: item.status == "running"), "hanging download running")
        app.core.download = real
        return item

    def quit_flow(self, w, base):
        """Analysing works while a download runs, Escape leaves it alone, quitting asks and leaves no Engine."""
        run(w, base + "slow.html", "details")
        w.download()
        item = w.queue.items[-1]
        self.check(self.wait_for(lambda: item.status == "running"), "slow download running")
        run(w, base + "dash/m.mpd", "details")  # analyse and pick a Format while the other runs
        w.reset()
        w.escape()
        spin(0.3)
        self.check(item.status == "running", "Escape leaves downloads alone")
        self.check(w.close_requested() is True, "quit asks while a download runs")
        cancel_all = w.queue.cancel_all
        w.queue.cancel_all = lambda: (time.sleep(1), cancel_all())  # a slow wait must not freeze the window
        started = time.time()
        w.quit_answered("quit")
        self.check(time.time() - started < 0.5, "quit does not wait on the main thread")
        self.wait_for(lambda: item.status == "cancelled")
        mine = subprocess.run(["pgrep", "-P", str(os.getpid())], capture_output=True, text=True).stdout.split()
        # the fixtures server's own ffmpeg (lavfi) stays; anything else is a leftover Engine process
        children = [c for c in mine if b"lavfi" not in pathlib.Path(f"/proc/{c}/cmdline").read_bytes()]
        self.check(item.status == "cancelled" and not children, "quit cancels and leaves no Engine process")
        self.check(not [f for f in os.listdir(w.folder) if f.startswith(".")], "no partial files")

    def parallel_setting(self, w):
        """The Parallel downloads item starts off, switches the queue, and survives a restart and a new Save folder."""
        self.check(not app.Window(self).queue._parallel and not settings.remembered_parallel(), "parallel starts off")
        self.check(app.Window(self).searcher is None, "a new window holds no Surprise searcher")
        w.activate_action("win.parallel-downloads", None)
        again = app.Window(self)
        self.check(w.queue._parallel and again.queue._parallel, "parallel on after restart")
        self.check(again.lookup_action("parallel-downloads").get_state().get_boolean(), "menu item checked")
        again.set_folder(tempfile.mkdtemp(prefix="vdl-smoke-pick-"))
        self.check(app.Window(self).queue._parallel, "parallel kept when the Save folder changes")
        path = settings.settings_path()
        for junk in ("\x00\xffnot a keyfile", "[save]\nparallel_downloads=maybe\n"):
            pathlib.Path(path).write_text(junk)
            self.check(not app.Window(self).queue._parallel, "corrupt settings mean off")
        w.activate_action("win.parallel-downloads", None)
        self.check(not settings.remembered_parallel(), "parallel off again")
