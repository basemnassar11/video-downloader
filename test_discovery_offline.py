"""Offline tests: Surprise me discovery (fake fetch and analyse, seeded Random)."""
import random
import threading
import unittest

import core
import discovery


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

    def test_collect_accepts_post_pages_but_not_blog_or_category_pages(self):
        page = ('<a href="/post/6b0fcaa18e6a8.html">p</a><a href="/blog/5f3950a938042/0.html">blog</a>'
                '<a href="/Drama.html">cat</a>')
        got = discovery.collect_candidates("https://site-a.example/", fetch=lambda url: (url, page))
        self.assertEqual(got, ["https://site-a.example/post/6b0fcaa18e6a8.html"])

    def test_collect_accepts_pages_whose_address_starts_with_a_numeric_id(self):
        page = ('<a href="/hd/128843-first_title.html">v</a><a href="/category/comedy">cat</a>'
                '<a href="/category/1080p-hd">res</a><a href="/people/jane-doe">people</a>'
                '<a href="/12345">bare id</a><a href="/tag/12345abcdef">hex-ish</a>')
        got = discovery.collect_candidates("https://site-b.example/", fetch=lambda url: (url, page))
        self.assertEqual(sorted(got), ["https://site-b.example/12345",
                                       "https://site-b.example/hd/128843-first_title.html"])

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
