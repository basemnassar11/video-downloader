"""Offline tests: the Miss list a failed Surprise search carries (fake analyse; fixed draw order)."""
import unittest

import core
import discovery
import test_discovery_offline as base


class First:
    """An rng that always draws the first untried Candidate page, so a test can fix the tried order."""

    def randrange(self, n):
        return 0


class Last:
    """An rng that always draws the last untried Candidate page."""

    def randrange(self, n):
        return n - 1


class MissReportTests(unittest.TestCase):
    """The Miss list a failed Surprise search carries: the Candidate pages it tried, and why."""

    def report(self, outcomes, urls=None):
        """One next_pick whose tries follow outcomes (an error category, a duration, or None for unknown length)."""
        urls = urls or base.many(len(outcomes))
        calls = []

        def analyse(url, cancel=None):
            outcome = outcomes[len(calls)]
            calls.append(url)
            if isinstance(outcome, str):
                raise core.AppError(outcome)
            return base.Pick(url, outcome)
        searcher = discovery.Searcher(urls, analyse, First(), attempts=len(outcomes))
        with self.assertRaises(core.AppError) as caught:
            searcher.next_pick()
        return caught.exception

    def test_a_failed_search_lists_each_tried_page_and_why(self):
        e = self.report(["no_video", 60, "network"])
        self.assertEqual(e.category, "no_surprise")
        self.assertEqual(e.detail, "Tried on example.com:\n"
                                   "/watch?v=0 · no video\n"
                                   "/watch?v=1 · shorter than ten minutes (1:00)\n"
                                   "/watch?v=2 · network failure")

    def test_each_failure_reads_as_a_short_phrase(self):
        reasons = {category: self.report([category], urls=[f"https://example.com/{category}"]).detail.split(" · ")[1]
                   for category in ("no_video", "login_required", "forbidden", "drm_protected", "geo_blocked",
                                    "engine_error", "save_failed")}
        self.assertEqual(reasons, {"no_video": "no video", "login_required": "sign-in needed",
                                   "forbidden": "access blocked", "drm_protected": "copy-protected",
                                   "geo_blocked": "not available here", "engine_error": "engine failed",
                                   "save_failed": "couldn't analyse"})

    def test_surprise_searcher_never_passes_browser_on_forbidden_or_signin_errors(self):
        calls = []

        def analyse(*args, **kwargs):
            calls.append((args, kwargs))
            raise core.AppError("forbidden" if len(calls) == 1 else "login_required")

        searcher = discovery.Searcher(base.many(2), analyse, First(), attempts=2)
        with self.assertRaises(core.AppError):
            searcher.next_pick()
        self.assertEqual(len(calls), 2)
        for args, kwargs in calls:
            self.assertEqual(len(args), 2)
            self.assertNotIn("browser", kwargs)

    def test_an_unknown_length_says_so(self):
        e = self.report([None])
        self.assertEqual(e.detail, "Tried on example.com:\n/watch?v=0 · length unknown")

    def test_a_uniform_failure_carries_every_tried_page(self):
        e = self.report(["network"] * 5)
        self.assertEqual(e.category, "network")
        self.assertEqual(e.detail.count(" · network failure"), 5)
        self.assertTrue(e.detail.startswith("Tried on example.com:\n"))

    def test_an_outdated_engine_carries_every_tried_page(self):
        e = self.report(["engine_outdated"] * 5)
        self.assertEqual(e.category, "engine_outdated")
        self.assertEqual(e.detail.count(" · engine out of date"), 5)

    def test_engine_missing_and_cancelled_carry_no_list(self):
        for category in ("engine_missing", "cancelled"):
            with self.subTest(category):
                self.assertEqual(self.report([category]).detail, "")

    def test_a_search_that_tried_nothing_carries_no_list(self):
        searcher = discovery.Searcher([], lambda url, cancel=None: base.Pick(url, 700), First())
        with self.assertRaises(core.AppError) as caught:
            searcher.next_pick()
        self.assertEqual(caught.exception.category, "no_surprise")
        self.assertEqual(caught.exception.detail, "")

    def test_the_pages_are_plain_text_with_their_query_kept(self):
        e = self.report(["no_video"], urls=["https://example.com/watch?a=1&b=<2>"])
        self.assertEqual(e.detail, "Tried on example.com:\n/watch?a=1&b=<2> · no video")

    def test_a_page_on_another_site_names_that_site_on_its_line(self):
        e = self.report(["no_video", "no_video"], urls=["https://example.com/a", "https://other.com/b?c=3"])
        self.assertEqual(e.detail, "Tried on example.com:\n/a · no video\nother.com/b?c=3 · no video")

    def test_the_heading_is_the_search_site_even_when_the_first_miss_is_elsewhere(self):
        urls = ["https://example.com/a", "https://other.com/b?c=3"]
        calls = []

        def analyse(url, cancel=None):
            calls.append(url)
            raise core.AppError("no_video")
        searcher = discovery.Searcher(urls, analyse, Last(), attempts=2)
        with self.assertRaises(core.AppError) as caught:
            searcher.next_pick()
        self.assertEqual(caught.exception.detail, "Tried on example.com:\n"
                                                 "other.com/b?c=3 · no video\n/a · no video")

    def test_more_than_five_misses_show_the_five_most_recent_then_a_summary(self):
        e = self.report(["no_video", 60, "no_video", None, "no_video", "login_required"])
        self.assertEqual(e.detail, "Tried on example.com:\n"
                                   "/watch?v=1 · shorter than ten minutes (1:00)\n"
                                   "/watch?v=2 · no video\n"
                                   "/watch?v=3 · length unknown\n"
                                   "/watch?v=4 · no video\n"
                                   "/watch?v=5 · sign-in needed\n"
                                   "Earlier: 1 Miss · 1 no video")

    def test_the_summary_counts_each_reason_and_drops_the_length(self):
        e = self.report(["no_video", 60, 30, "network", "no_video", None, 90])
        self.assertEqual(e.detail, "Tried on example.com:\n"
                                   "/watch?v=2 · shorter than ten minutes (0:30)\n"
                                   "/watch?v=3 · network failure\n"
                                   "/watch?v=4 · no video\n"
                                   "/watch?v=5 · length unknown\n"
                                   "/watch?v=6 · shorter than ten minutes (1:30)\n"
                                   "Earlier: 2 Misses · 1 no video, 1 shorter than ten minutes")

    def test_exactly_five_misses_have_no_summary(self):
        e = self.report(["no_video"] * 5)
        self.assertNotIn("Earlier:", e.detail)
        self.assertEqual(e.detail.count(" · no video"), 5)

    def test_a_skip_that_fails_reports_the_earlier_misses_too(self):
        urls = base.many(6)
        calls = []

        def analyse(url, cancel=None):
            calls.append(url)
            if len(calls) <= 5:
                raise core.AppError("no_video")
            return base.Pick(url, 60)
        searcher = discovery.Searcher(urls, analyse, First())
        with self.assertRaises(core.AppError):
            searcher.next_pick()  # five Misses, the first call's whole budget
        with self.assertRaises(core.AppError) as caught:
            searcher.next_pick()  # the sixth page is short: one more Miss, over the Searcher's whole life
        self.assertEqual(caught.exception.category, "no_more_candidates")
        self.assertIn("Earlier: 1 Miss · 1 no video", caught.exception.detail)
        self.assertIn("shorter than ten minutes (1:00)", caught.exception.detail)

    def test_a_pick_found_after_misses_shows_no_list_and_keeps_them_for_a_later_skip(self):
        urls = base.many(3)
        calls = []

        def analyse(url, cancel=None):
            calls.append(url)
            if len(calls) == 1:
                raise core.AppError("no_video")
            if len(calls) == 2:
                return base.Pick(url, 700)
            raise core.AppError("no_video")
        searcher = discovery.Searcher(urls, analyse, First())
        self.assertEqual(searcher.next_pick(), urls[1])
        with self.assertRaises(core.AppError) as caught:
            searcher.next_pick()
        self.assertEqual(caught.exception.category, "no_more_candidates")
        self.assertEqual(caught.exception.detail, "Tried on example.com:\n"
                                                 "/watch?v=0 · no video\n/watch?v=2 · no video")

    def test_a_new_searcher_starts_with_no_misses(self):
        urls = base.many(2)

        def analyse(url, cancel=None):
            raise core.AppError("no_video")
        with self.assertRaises(core.AppError):
            discovery.Searcher(urls, analyse, First()).next_pick()
        with self.assertRaises(core.AppError) as caught:
            discovery.Searcher(urls, analyse, First()).next_pick()
        self.assertEqual(caught.exception.detail, "Tried on example.com:\n/watch?v=0 · no video\n"
                                                  "/watch?v=1 · no video")


if __name__ == "__main__":
    unittest.main()
