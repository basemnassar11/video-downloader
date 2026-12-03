"""Offline tests: the Download queue (fake downloads that block until released) and Surprise me discovery."""
import random
import threading
import time
import unittest

import core
import discovery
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

    @staticmethod
    def boom(cancel):
        raise core.AppError("network")


SITE = "https://example.com/browse"
LISTING = """<a href="/watch?v=1">a</a> <a href="https://www.example.com/videos/two">b</a>
<a href="clip/three#t=5">c</a> <a href="/watch?v=1#again">dup</a> <a href="http://example.com/embed/4">d</a>
<a href="https://other.com/watch?v=9">other host</a> <a href="https://cdn.example.com/watch?v=9">subdomain</a>
<a href="/about">about</a> <a href="/browse">self</a> <a href="mailto:a@example.com">mail</a>"""
EXPECTED = ["https://example.com/watch?v=1", "https://www.example.com/videos/two", "https://example.com/clip/three",
            "http://example.com/embed/4"]


def many(n=8):
    return [f"https://example.com/watch?v={i}" for i in range(n)]


class DiscoveryTests(unittest.TestCase):
    def search(self, urls, ok=(), limit=5, seed=1):
        self.analysed = []

        def analyse(url, cancel=None):
            self.analysed.append(url)
            if url in ok:
                return url
            raise core.AppError("no_video")
        return discovery.Searcher(urls, analyse, random.Random(seed), limit)

    def test_collect_keeps_only_same_site_video_looking_links(self):
        got = discovery.collect_candidates(SITE, fetch=lambda url: (url, LISTING))
        self.assertEqual(sorted(got), sorted(EXPECTED))

    def test_collect_ignores_www_on_the_pasted_url_and_resolves_against_the_final_url(self):
        got = discovery.collect_candidates("https://www.example.com/x", fetch=lambda url: ("https://example.com/a/b",
                                           '<a href="../watch?v=7">x</a><a href="/a/b">self</a>'))
        self.assertEqual(got, ["https://example.com/watch?v=7"])

    def test_collect_leaves_out_the_pasted_page_even_when_it_differs_only_by_www(self):
        got = discovery.collect_candidates("https://example.com/watch?v=1", fetch=lambda url: (url,
                                           '<a href="https://www.example.com/watch?v=1#t">self</a>'
                                           '<a href="/watch?v=2">x</a>'))
        self.assertEqual(got, ["https://example.com/watch?v=2"])

    def test_collect_without_matching_links_raises_no_candidates(self):
        with self.assertRaises(core.AppError) as caught:
            discovery.collect_candidates(SITE, fetch=lambda url: (url, '<a href="/about">a</a>'))
        self.assertEqual(caught.exception.category, "no_candidates")

    def test_collect_reports_an_unreachable_page_as_network_and_a_bad_url_as_invalid(self):
        def down(url):
            raise OSError("refused")
        with self.assertRaises(core.AppError) as caught:
            discovery.collect_candidates(SITE, fetch=down)
        self.assertEqual(caught.exception.category, "network")
        with self.assertRaises(core.AppError) as caught:
            discovery.collect_candidates("not a link", fetch=down)
        self.assertEqual(caught.exception.category, "invalid_url")

    def test_first_success_is_the_pick_and_only_candidates_were_analysed(self):
        urls = many(5)  # within one budget of five, the one good candidate is always reached
        searcher = self.search(urls, ok={urls[3]})
        self.assertEqual(searcher.next_pick(), urls[3])
        self.assertEqual(self.analysed[-1], urls[3])
        self.assertTrue(set(self.analysed) <= set(urls))

    def test_when_every_analyse_fails_five_distinct_candidates_are_tried_then_no_surprise(self):
        searcher = self.search(many())
        with self.assertRaises(core.AppError) as caught:
            searcher.next_pick()
        self.assertEqual(caught.exception.category, "no_surprise")
        self.assertEqual(len(self.analysed), 5)
        self.assertEqual(len(set(self.analysed)), 5)

    def test_first_search_running_out_of_candidates_early_is_no_surprise_not_no_more_candidates(self):
        searcher = self.search(many(3))
        with self.assertRaises(core.AppError) as caught:
            searcher.next_pick()
        self.assertEqual(caught.exception.category, "no_surprise")
        self.assertEqual(len(self.analysed), 3)

    def test_the_no_surprise_message_names_the_attempt_limit(self):
        self.assertIn(str(discovery.ATTEMPTS), core.MESSAGES["no_surprise"][0])

    def test_skip_never_reanalyses_a_tried_url_and_ends_with_no_more_candidates(self):
        urls = many(7)
        searcher = self.search(urls, ok=set(urls))
        picks = [searcher.next_pick() for _ in range(7)]
        self.assertEqual(sorted(picks), sorted(urls))
        self.assertEqual(sorted(self.analysed), sorted(urls))
        with self.assertRaises(core.AppError) as caught:
            searcher.next_pick()
        self.assertEqual(caught.exception.category, "no_more_candidates")
        self.assertEqual(len(self.analysed), 7)

    def test_each_skip_gets_a_fresh_budget_of_five_without_repeating_a_url(self):
        searcher = self.search(many(12))
        for _ in range(2):
            with self.assertRaises(core.AppError) as caught:
                searcher.next_pick()
            self.assertEqual(caught.exception.category, "no_surprise")
        self.assertEqual(len(set(self.analysed)), 10)
        with self.assertRaises(core.AppError) as caught:  # only 2 left: the list runs out
            searcher.next_pick()
        self.assertEqual(caught.exception.category, "no_more_candidates")
        self.assertEqual(len(set(self.analysed)), 12)

    def test_repeated_searches_with_different_seeds_show_different_videos(self):
        picks = {self.search(many(), ok=set(many()), seed=seed).next_pick() for seed in range(5)}
        self.assertGreater(len(picks), 1)

    def test_each_try_is_reported_as_n_of_the_limit(self):
        seen = []
        with self.assertRaises(core.AppError):
            self.search(many()).next_pick(on_try=lambda n, limit: seen.append((n, limit)))
        self.assertEqual(seen, [(i, 5) for i in range(1, 6)])

    def test_cancel_stops_the_search_before_the_next_try(self):
        cancel = threading.Event()
        calls = []

        def analyse(url, token=None):
            calls.append(url)
            cancel.set()  # the user cancels during the first try
            raise core.AppError("cancelled")
        searcher = discovery.Searcher(many(), analyse, random.Random(1))
        with self.assertRaises(core.AppError) as caught:
            searcher.next_pick(cancel)
        self.assertEqual(caught.exception.category, "cancelled")
        self.assertEqual(len(calls), 1)
        with self.assertRaises(core.AppError) as caught:  # already cancelled: no try is started at all
            searcher.next_pick(cancel)
        self.assertEqual(caught.exception.category, "cancelled")
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
