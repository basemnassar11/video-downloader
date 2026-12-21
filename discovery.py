"""Surprise me: collect Candidate pages from a Page URL, then analyse random ones until a Primary video turns up.

No GTK here. Fetching and analysing are injected so the search can be tested offline.
"""
import http.cookiejar
import re
from collections import Counter
from html.parser import HTMLParser
from typing import NamedTuple
from urllib.parse import parse_qs, urldefrag, urljoin, urlparse

import core
import fallback

ATTEMPTS = core.SURPRISE_ATTEMPTS
_VIDEO_WORDS = {"watch", "video", "videos", "v", "embed", "clip", "post"}
_ENDS_WHEN_ALL_FAIL = {"engine_outdated", "network"}  # a broken Engine or connection, not a bad page
_NUMERIC_ID = re.compile(r"\d{4,}(?![\da-z])")  # 128843-slug, 12345.html; not 1080p or a hex id like 12345abc
_REASONS = {"no_video": "no video", "login_required": "sign-in needed", "forbidden": "access blocked",
            "drm_protected": "copy-protected",
            "geo_blocked": "not available here", "network": "network failure", "engine_outdated": "engine out of date",
            "engine_error": "engine failed"}  # what a Miss says; any other category reads "couldn't analyse"
_TOO_SHORT = "shorter than ten minutes"  # the copy for a passed-over video; matches SURPRISE_MIN_DURATION
RECENT_MISSES = 5  # how many Miss lines the error page shows before summarising the rest


class Miss(NamedTuple):
    """A Candidate page that gave no Surprise pick: its URL, the failure's category, or None for a passed-over video."""
    url: str
    category: str | None
    duration: float | None = None


def _fetch(url):
    return fallback.fetch_html(url, http.cookiejar.CookieJar())  # the Fallback scan's fetch: same UA and cookies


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


def _site_with_port(url):
    return (urlparse(url).netloc or "").removeprefix("www.")


def _duration_text(seconds):
    m, s = divmod(int(seconds), 60)
    return f"{m}:{s:02}"


def _reason(miss):
    if miss.category is None:
        return f"{_TOO_SHORT} ({_duration_text(miss.duration)})" if miss.duration is not None else "length unknown"
    return _REASONS.get(miss.category, "couldn't analyse")


def _miss_line(miss, site):
    u = urlparse(miss.url)
    where = (u.path or "/") + (f"?{u.query}" if u.query else "")
    host = _site_with_port(miss.url)
    return f"{host + where if host != site else where} · {_reason(miss)}"


def _miss_detail(misses, site):
    """The Miss list an error carries: the site once, then the most recent lines and any earlier ones counted."""
    if not misses:
        return ""
    earlier, recent = misses[:-RECENT_MISSES], misses[-RECENT_MISSES:]
    lines = [f"Tried on {site}:", *(_miss_line(m, site) for m in recent)]
    if earlier:
        counts = Counter(_counted(m) for m in earlier)
        lines.append(f"Earlier: {len(earlier)} Miss{'' if len(earlier) == 1 else 'es'} · "
                     + ", ".join(f"{n} {reason}" for reason, n in counts.items()))
    return "\n".join(lines)


def _counted(miss):
    """The reason a summary counts, without the length: "shorter than ten minutes (4:32)" counts as the phrase."""
    return _TOO_SHORT if miss.category is None and miss.duration is not None else _reason(miss)


def _bare(url):
    """url without its fragment and without a leading "www.", for telling whether it is the pasted page itself."""
    return urldefrag(url)[0].replace("//www.", "//", 1)


def _looks_like_video_page(url):
    u = urlparse(url)
    segments = u.path.lower().split("/")
    # ponytail: any segment starting with a numeric id counts, so date archives (/2024/...) slip in too;
    # rank video-word links first if those wasted tries start to matter.
    has_id = any(_NUMERIC_ID.match(s) for s in segments)
    return bool(_VIDEO_WORDS & set(segments) or has_id or "v" in parse_qs(u.query))


def collect_candidates(page_url, fetch=_fetch):
    """Same-site links of page_url that look like video pages, in page order, without duplicates."""
    if not core.is_page_url(page_url):
        raise core.AppError("invalid_url")
    page_url = page_url.strip()
    try:
        final_url, html = fetch(page_url)
    except (OSError, ValueError) as e:
        raise core.AppError("network", str(e)) from e
    parser = _Links()
    parser.feed(html)
    own = {_bare(page_url), _bare(final_url)}
    found = {}  # a dict keeps first-seen order
    for href in parser.hrefs:
        url = urldefrag(urljoin(final_url, href))[0]
        if (urlparse(url).scheme in ("http", "https") and _site(url) == _site(page_url)
                and _bare(url) not in own and _looks_like_video_page(url)):
            found[url] = None
    if not found:
        raise core.AppError("no_candidates")
    return list(found)


class Searcher:
    """Draws untried Candidate pages at random; each next_pick() gets a fresh budget of `attempts` tries."""

    def __init__(self, candidates, analyse, rng, attempts=ATTEMPTS, min_duration=core.SURPRISE_MIN_DURATION):
        self.untried, self.analyse, self.rng, self.attempts = list(candidates), analyse, rng, attempts
        self.min_duration = min_duration
        self.searched = False  # set by the first next_pick(); only later calls (Skip) report "no more candidates"
        self.misses = []  # every Miss since this Searcher was made: what a failed skip reports
        self.site = _site_with_port(self.untried[0]) if self.untried else ""  # the heading; the search's own site

    def next_pick(self, cancel=None, on_try=None):
        """Analyse random untried candidates until one is at least min_duration long;
        on_try(n, attempts) runs before each.

        The Miss rule: a failed or passed-over try just uses up a try, except that engine_missing ends the search
        at once, and engine_outdated or network ends it only when every try failed with that same category.
        A search that gives up after at least one try carries its Misses in the error's detail."""
        first, self.searched = not self.searched, True
        outcomes = []  # per try in this call: the failure's category, or None for a page analysed but passed over

        def give_up(default):
            seen = set(outcomes)
            raise core.AppError(seen.pop() if len(seen) == 1 and seen <= _ENDS_WHEN_ALL_FAIL else default,
                                _miss_detail(self.misses, self.site))

        for n in range(1, self.attempts + 1):
            if cancel and cancel.is_set():
                raise core.AppError("cancelled")
            if not self.untried:
                give_up("no_surprise" if first else "no_more_candidates")
            url = self.untried.pop(self.rng.randrange(len(self.untried)))
            if on_try:
                on_try(n, self.attempts)
            try:
                video = self.analyse(url, cancel)
            except core.AppError as e:
                if e.category in ("cancelled", "engine_missing"):
                    raise
                outcomes.append(e.category)
                self.misses.append(Miss(url, e.category))
                continue
            if video.duration is not None and video.duration >= self.min_duration:  # unknown length: passed over
                return video
            outcomes.append(None)
            self.misses.append(Miss(url, None, video.duration))
        give_up("no_surprise")
