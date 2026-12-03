"""Offline tests: the Download queue (fake downloads that block until released)."""
import threading
import time
import unittest

import core
from download_queue import DownloadQueue


class Fake:
    """Records which downloads started and how many ran at once; each blocks on `release` or its own cancel."""

    def __init__(self):
        self.release = threading.Event()
        self.lock = threading.Lock()
        self.started, self.running, self.peak = [], 0, 0

    def download(self, name):
        def run(cancel):
            with self.lock:
                self.started.append(name)
                self.running += 1
                self.peak = max(self.peak, self.running)
            try:
                while not (self.release.is_set() or cancel.is_set()):
                    time.sleep(0.005)
                if cancel.is_set():
                    raise core.AppError("cancelled")
                return name
            finally:
                with self.lock:
                    self.running -= 1
        return run


def until(condition, timeout=5):
    end = time.time() + timeout
    while not condition() and time.time() < end:
        time.sleep(0.005)
    return condition()


class DownloadQueueTests(unittest.TestCase):
    def setUp(self):
        self.fake = Fake()
        self.queue = DownloadQueue()
        self.addCleanup(self.queue.cancel_all)
        self.addCleanup(self.fake.release.set)

    def submit(self, *names):
        return [self.queue.submit(self.fake.download(n)) for n in names]

    def test_parallel_on_runs_three_at_a_time_and_all_finish(self):
        self.queue.set_parallel(True)
        items = self.submit(*"abcde")
        self.assertTrue(until(lambda: len(self.fake.started) == 3))
        time.sleep(0.1)
        self.assertEqual(len(self.fake.started), 3)
        self.fake.release.set()
        self.assertTrue(until(lambda: all(i.status == "finished" for i in items)))
        self.assertEqual(self.fake.peak, 3)

    def test_parallel_off_runs_one_at_a_time_in_order(self):
        items = self.submit(*"abc")
        self.fake.release.set()
        self.assertTrue(until(lambda: all(i.status == "finished" for i in items)))
        self.assertEqual(self.fake.started, ["a", "b", "c"])
        self.assertEqual(self.fake.peak, 1)
        self.assertEqual([i.result for i in items], ["a", "b", "c"])

    def test_cancelling_a_running_item_leaves_the_others_to_finish(self):
        self.queue.set_parallel(True)
        a, b, c = self.submit(*"abc")
        self.assertTrue(until(lambda: self.fake.running == 3))
        b.cancel()
        self.assertTrue(until(lambda: b.status == "cancelled"))
        self.assertEqual((a.status, c.status), ("running", "running"))
        self.fake.release.set()
        self.assertTrue(until(lambda: a.status == c.status == "finished"))

    def test_cancelling_a_waiting_item_means_it_is_never_called(self):
        a, b, c = self.submit(*"abc")
        self.assertTrue(until(lambda: a.status == "running"))
        self.assertEqual(b.status, "waiting")
        b.cancel()
        self.assertEqual(b.status, "cancelled")
        self.fake.release.set()
        self.assertTrue(until(lambda: c.status == "finished"))
        self.assertEqual(self.fake.started, ["a", "c"])

    def test_an_item_knows_whether_it_ever_started(self):
        a, b = self.submit("a", "b")
        self.assertTrue(until(lambda: a.status == "running"))
        a.cancel()
        b.cancel()
        self.assertTrue(until(lambda: a.status == "cancelled"))
        self.assertEqual((a.started, b.started), (True, False))

    def test_turning_parallel_on_lets_waiting_items_start_up_to_three(self):
        items = self.submit(*"abcde")
        self.assertTrue(until(lambda: self.fake.started == ["a"]))
        self.queue.set_parallel(True)
        self.assertTrue(until(lambda: self.fake.running == 4))  # a keeps running; b, c, d start
        time.sleep(0.1)
        self.assertEqual(self.fake.started, ["a", "b", "c", "d"])
        self.assertEqual(items[4].status, "waiting")
        self.fake.release.set()
        self.assertTrue(until(lambda: all(i.status == "finished" for i in items)))

    def test_turning_parallel_off_keeps_waiting_items_in_order(self):
        self.queue.set_parallel(True)
        items = self.submit(*"abcde")
        self.assertTrue(until(lambda: self.fake.running == 3))
        self.queue.set_parallel(False)
        self.fake.release.set()
        self.assertTrue(until(lambda: all(i.status == "finished" for i in items)))
        self.assertEqual(self.fake.started[3:], ["d", "e"])

    def test_an_error_fails_only_that_item(self):
        def boom(cancel):
            raise core.AppError("ffmpeg_missing")
        bad = self.queue.submit(boom)
        good, = self.submit("a")
        self.fake.release.set()
        self.assertTrue(until(lambda: good.status == "finished"))
        self.assertEqual(bad.status, "failed")
        self.assertEqual(bad.error.category, "ffmpeg_missing")

    def test_an_unexpected_exception_fails_the_item_as_an_engine_error(self):
        def boom(cancel):
            raise ValueError("odd")
        bad = self.queue.submit(boom)
        self.assertTrue(until(lambda: bad.status == "failed"))
        self.assertEqual(bad.error.category, "engine_error")

    def test_active_counts_waiting_and_running_and_changes_are_reported(self):
        changes = []
        a = self.queue.submit(self.fake.download("a"), on_change=lambda i: changes.append(i.status))
        self.submit("b")
        self.assertTrue(until(lambda: a.status == "running"))
        self.assertEqual(self.queue.active(), 2)
        self.fake.release.set()
        self.assertTrue(until(lambda: self.queue.active() == 0))
        self.assertEqual(changes, ["running", "finished"])

    def test_cancel_all_stops_everything_and_waits_for_it(self):
        items = self.submit(*"abc")
        self.assertTrue(until(lambda: self.fake.running == 1))
        self.queue.cancel_all()
        self.assertEqual(self.fake.running, 0)
        self.assertEqual([i.status for i in items], ["cancelled"] * 3)
        self.assertEqual(self.fake.started, ["a"])

    def test_clear_finished_removes_only_items_that_are_no_longer_waiting_or_running(self):
        done, failed = self.queue.submit(lambda c: "x"), self.queue.submit(self.boom)
        self.assertTrue(until(lambda: done.status == "finished" and failed.status == "failed"))
        running, waiting = self.submit("r", "w")
        self.assertTrue(until(lambda: running.status == "running"))
        cancelled = self.queue.submit(self.fake.download("c"))
        cancelled.cancel()
        removed = self.queue.clear_finished()
        self.assertEqual(removed, [done, failed, cancelled])
        self.assertEqual(self.queue.items, [running, waiting])
        self.assertEqual(self.queue.active(), 2)

    def test_retrying_a_failed_item_runs_the_same_item_again_at_the_back(self):
        changes, calls = [], []
        def flaky(cancel):
            calls.append(len(calls))
            if len(calls) == 1:
                raise core.AppError("network")
            return "ok"
        bad = self.queue.submit(flaky, on_change=lambda i: changes.append(i.status))
        self.assertTrue(until(lambda: bad.status == "failed"))
        first_cancel = bad.cancel_event
        a, = self.submit("a")
        self.assertTrue(until(lambda: a.status == "running"))
        bad.retry()
        self.assertEqual(bad.status, "waiting")
        self.assertIsNot(bad.cancel_event, first_cancel)
        self.assertEqual(self.queue.items, [bad, a])
        time.sleep(0.1)
        self.assertEqual(len(calls), 1)  # behind a on the one-at-a-time pool
        self.fake.release.set()
        self.assertTrue(until(lambda: bad.status == "finished"))
        self.assertEqual((bad.result, bad.error), ("ok", None))
        self.assertEqual(changes, ["running", "failed", "waiting", "running", "finished"])

    def test_retrying_any_item_that_has_not_failed_does_nothing(self):
        done = self.queue.submit(lambda c: "x")
        self.assertTrue(until(lambda: done.status == "finished"))
        running, waiting = self.submit("r", "w")
        self.assertTrue(until(lambda: running.status == "running"))
        cancelled = self.queue.submit(self.fake.download("c"))
        cancelled.cancel()
        for item, status in ((done, "finished"), (running, "running"), (waiting, "waiting"), (cancelled, "cancelled")):
            item.retry()
            self.assertEqual(item.status, status)
        self.fake.release.set()
        self.assertTrue(until(lambda: self.queue.active() == 0))
        self.assertEqual(self.fake.started, ["r", "w"])

    def test_a_retried_item_follows_the_parallel_setting(self):
        attempts = []
        def flaky(cancel):
            attempts.append(1)
            if len(attempts) == 1:
                raise core.AppError("network")
            return "ok"
        bad = self.queue.submit(flaky)
        self.assertTrue(until(lambda: bad.status == "failed"))
        self.queue.set_parallel(True)
        self.submit(*"ab")
        self.assertTrue(until(lambda: self.fake.running == 2))
        bad.retry()
        self.assertTrue(until(lambda: bad.status == "finished"))  # a slot was free while a and b still run
        self.assertEqual(self.fake.running, 2)

    @staticmethod
    def boom(cancel):
        raise core.AppError("network")


if __name__ == "__main__":
    unittest.main()
