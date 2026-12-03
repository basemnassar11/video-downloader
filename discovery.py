"""Surprise me: collect Candidate pages from a Page URL, then analyse random ones until a Primary video turns up.

No GTK here. Fetching and analysing are injected so the search can be tested offline.
"""
import http.cookiejar
from html.parser import HTMLParser
from urllib.parse import parse_qs, urldefrag, urljoin, urlparse

import core
import fallback

ATTEMPTS = 5
_VIDEO_WORDS = {"watch", "video", "videos", "v", "embed", "clip"}


def _fetch(url):
    return fallback._fetch_html(url, http.cookiejar.CookieJar())  # the Fallback scan's fetch: same UA and cookies


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        href = dict(attrs).get("href")
        if tag == "a" and href:
            self.hrefs.append(href)


def _site(url):
    return (urlparse(url).hostname or "").removeprefix("www.")


def _looks_like_video_page(url):
    u = urlparse(url)
    return bool(_VIDEO_WORDS & set(u.path.lower().split("/")) or "v" in parse_qs(u.query))


def collect_candidates(page_url, fetch=_fetch):
    """Same-site links of page_url that look like video pages, in page order, without duplicates."""
    core._check_url(page_url)
    page_url = page_url.strip()
    try:
        final_url, html = fetch(page_url)
    except (OSError, ValueError) as e:
        raise core.AppError("network", str(e)) from e
    parser = _Links()
    parser.feed(html)
    own = {urldefrag(page_url)[0], urldefrag(final_url)[0]}
    found = {}  # a dict keeps first-seen order
    for href in parser.hrefs:
        url = urldefrag(urljoin(final_url, href))[0]
        if (urlparse(url).scheme in ("http", "https") and _site(url) == _site(page_url)
                and url not in own and _looks_like_video_page(url)):
            found[url] = None
    if not found:
        raise core.AppError("no_candidates")
    return list(found)


class Searcher:
    """Draws untried Candidate pages at random; each next_pick() gets a fresh budget of `attempts` tries."""

    def __init__(self, candidates, analyse, rng, attempts=ATTEMPTS):
        self.untried, self.analyse, self.rng, self.attempts = list(candidates), analyse, rng, attempts

    def next_pick(self, cancel=None, on_try=None):
        """Analyse random untried candidates until one has a Primary video; on_try(n, attempts) runs before each."""
        for n in range(1, self.attempts + 1):
            if cancel and cancel.is_set():
                raise core.AppError("cancelled")
            if not self.untried:
                raise core.AppError("no_more_candidates")
            url = self.untried.pop(self.rng.randrange(len(self.untried)))
            if on_try:
                on_try(n, self.attempts)
            try:
                return self.analyse(url, cancel)
            except core.AppError as e:
                if e.category == "cancelled":
                    raise
        raise core.AppError("no_surprise")
