"""The Download queue: runs Queued downloads one at a time, or up to three at once. Headless, no GTK."""
import threading
from concurrent.futures import ThreadPoolExecutor

from core import AppError

PARALLEL_LIMIT = 3


class QueuedDownload:
    """One item in the queue. status: waiting, running, finished, failed or cancelled;
    started says whether it ever ran."""

    def __init__(self, queue, run, on_change):
        self.status, self.result, self.error, self.started = "waiting", None, None, False
        self.cancel_event = threading.Event()
        self._queue, self._run, self._on_change, self._future = queue, run, on_change, None

    def cancel(self):
        self._queue._cancel(self)

    def retry(self):
        self._queue._retry(self)


class DownloadQueue:
    def __init__(self, parallel=False):
        self.items = []
        self._parallel = parallel
        self._lock = threading.RLock()
        self._pools = {False: ThreadPoolExecutor(1), True: ThreadPoolExecutor(PARALLEL_LIMIT)}

    def submit(self, run, on_change=None):
        """Queue run(cancel_event) -> result. on_change(item) is called from another thread on each status change."""
        item = QueuedDownload(self, run, on_change)
        with self._lock:
            self.items.append(item)
            item._future = self._pools[self._parallel].submit(self._start, item)
        return item

    def _retry(self, item):
        """A failed item runs again: same item, fresh cancel, back of the current pool. Any other item: nothing."""
        with self._lock:
            if item.status != "failed":
                return
            item.cancel_event = threading.Event()
            item.error, item.started = None, False
            self._set(item, "waiting")
            item._future = self._pools[self._parallel].submit(self._start, item)

    def set_parallel(self, on):
        """Waiting items move to the matching pool in order; running ones are never moved."""
        with self._lock:
            if on == self._parallel:
                return
            self._parallel = on
            for item in self.items:
                if item.status == "waiting" and item._future.cancel():
                    item._future = self._pools[on].submit(self._start, item)

    def active(self):
        with self._lock:
            return sum(i.status in ("waiting", "running") for i in self.items)

    def clear_finished(self):
        """Drop every item that is no longer waiting or running; returns the dropped items."""
        with self._lock:
            gone = [i for i in self.items if i.status not in ("waiting", "running")]
            self.items = [i for i in self.items if i not in gone]
        return gone

    def cancel_all(self):
        """For quitting: cancel everything and wait until every Engine process has ended."""
        with self._lock:
            for item in self.items:
                self._cancel(item)
        for pool in self._pools.values():
            pool.shutdown(wait=True)

    def _set(self, item, status):
        item.status = status
        if item._on_change:
            item._on_change(item)

    def _cancel(self, item):
        with self._lock:
            if item.status not in ("waiting", "running"):
                return
            item.cancel_event.set()
            if item.status == "waiting" and item._future.cancel():  # never started: its callable is never called
                self._set(item, "cancelled")

    def _start(self, item):
        with self._lock:
            if item.cancel_event.is_set():  # cancelled just as it was about to start
                return self._set(item, "cancelled")
            item.started = True
            self._set(item, "running")
        try:
            result = item._run(item.cancel_event)
        except AppError as e:
            outcome, error = ("cancelled" if e.category == "cancelled" else "failed"), e
        except Exception as e:  # anything unexpected fails only this item
            outcome, error = "failed", AppError("engine_error", str(e))
        else:
            outcome, error = "finished", None
            item.result = result
        item.error = error
        with self._lock:
            self._set(item, outcome)
