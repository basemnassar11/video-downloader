"""Fallback scan: finds the Primary video from page HTML, embedded player iframes, or rendered DOM."""
import http.cookiejar
import os
import re
import shutil
import subprocess
import tempfile
from html import unescape
from html.parser import HTMLParser
from typing import NamedTuple
from urllib.parse import urljoin, urlparse
import urllib.request

from formats import _BROWSER_UA

# ponytail: short built-in list; a real filter list only if ads slip through in practice.
AD_DOMAINS = ("doubleclick.net", "googlesyndication.com", "googleadservices.com", "imasdk.googleapis.com",
              "adnxs.com", "amazon-adsystem.com", "adsrvr.org", "taboola.com", "outbrain.com",
              "springserve.com", "spotxchange.com", "teads.tv")
_MEDIA_LINK = re.compile(r"""["'=]\s*([^"'\s<>]+?\.(?:mp4|webm|m3u8)(?:\?[^"'\s<>]*)?)(?=["'\s>])""", re.I)
# ponytail: tr_ (hover trailers like tr_240p.mp4) is dropped even when it is a page's only video;
# keep a lone preview as a last resort if a trailer-only site turns up.
_PREVIEW_CLIP = re.compile(
    r"(?:^|[/._-])(?:vidthumb|thumb(?:nail)?s?|previews?|teasers?|tr(?=_\d)|hover|sprites?)\d*(?:[/._-]|$)",
    re.I,
)
_RES_TOKEN = re.compile(r"(?:^|[/._-])(4k|2160|1440|1080|720|480|360|240)p?(?:[/._-]|$)", re.I)
_FULLSCREEN_ALLOW = re.compile(r"\bfullscreen\b", re.I)
_CSS_PX = {
    "width": re.compile(r"(?:^|;)\s*width\s*:\s*(\d+(?:\.\d+)?)\s*px", re.I),
    "height": re.compile(r"(?:^|;)\s*height\s*:\s*(\d+(?:\.\d+)?)\s*px", re.I),
}
_CSS_ASPECT = re.compile(r"aspect-ratio\s*:\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)", re.I)
_BROWSER_CANDIDATES = ("google-chrome", "chromium", "chromium-browser", "brave-browser")
_RENDER_TIMEOUT = 15


class _Iframe(NamedTuple):
    src: str
    fullscreen: bool
    width: str
    height: str
    style: str


class _Scan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title, self.videos, self.iframes, self._video, self._in_title = "", [], [], None, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "video":
            self._video = []
            is_player = bool((a.get("width") and a.get("height")) or "controls" in a or a.get("poster"))
            self.videos.append((is_player, a.get("poster") or None, self._video))
            tag = "source"
        if tag == "source" and self._video is not None and a.get("src"):
            self._video.append(a["src"])
        if tag == "iframe" and a.get("src"):
            fullscreen = "allowfullscreen" in a or bool(_FULLSCREEN_ALLOW.search(a.get("allow") or ""))
            self.iframes.append(_Iframe(
                a["src"], fullscreen, a.get("width") or "", a.get("height") or "", a.get("style") or "",
            ))
        self._in_title = tag == "title"

    def handle_endtag(self, tag):
        if tag == "video":
            self._video = None
        self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def _is_preview_clip(url):
    return bool(_PREVIEW_CLIP.search(urlparse(url).path))


def _is_ad_host(url):
    host = urlparse(url).hostname or ""
    return any(host == d or host.endswith("." + d) for d in AD_DOMAINS)


def _parse_px(val, style, prop):
    m = re.match(r"^\s*(\d+(?:\.\d+)?)\s*(?:px)?\s*$", val or "", re.I)
    if m:
        return float(m.group(1))
    m = _CSS_PX[prop].search(style or "")
    return float(m.group(1)) if m else None


def _is_banner_iframe(fullscreen, width, height, style):
    if fullscreen:
        return False
    w, h = _parse_px(width, style, "width"), _parse_px(height, style, "height")
    if h is not None and h <= 120:
        return True
    if w is not None and h is not None and h > 0 and (w / h) >= 4.0:
        return True
    m = _CSS_ASPECT.search(style or "")
    return bool(m and float(m.group(2)) > 0 and (float(m.group(1)) / float(m.group(2))) >= 4.0)


def _iframe_candidates(iframes, base):
    ranked = sorted(iframes, key=lambda item: not item.fullscreen)
    out, seen = [], set()
    for item in ranked:
        url = urljoin(base, unescape(item.src))
        if (url.startswith(("http://", "https://")) and url not in seen
                and not _is_ad_host(url)
                and not _is_banner_iframe(item.fullscreen, item.width, item.height, item.style)):
            seen.add(url)
            out.append(url)
    return out


def _candidate_rank(url):
    path = urlparse(url).path.lower()
    is_hls = path.endswith(".m3u8")
    res = max((2160 if m == "4k" else int(m) for m in _RES_TOKEN.findall(path)), default=0)
    return (not is_hls, -res)


def _candidates(html, base, skip_bare_if_empty_player=True):
    scan = _Scan()
    scan.feed(html)
    has_empty_player = any(is_player and not srcs for is_player, _, srcs in scan.videos)
    ranked = [
        (0 if is_player else 1, src, poster, not is_player)
        for is_player, poster, srcs in sorted(scan.videos, key=lambda v: not v[0])
        for src in srcs
    ]
    if not (skip_bare_if_empty_player and has_empty_player):
        ranked += [(2, src, None, True) for src in _MEDIA_LINK.findall(html)]
    entries, seen = [], set()
    for tier, src, poster, filter_preview in ranked:
        url = urljoin(base, unescape(src))
        if (url.startswith("http") and url not in seen and not _is_ad_host(url)
                and not (filter_preview and _is_preview_clip(url))):
            seen.add(url)
            resolved_poster = urljoin(base, unescape(poster)) if poster else None
            if resolved_poster and not resolved_poster.startswith(("http://", "https://")):
                resolved_poster = None
            entries.append((tier, url, resolved_poster))
    entries.sort(key=lambda e: (e[0], *_candidate_rank(e[1])))
    return (scan.title.strip(), [(url, poster) for _, url, poster in entries],
            has_empty_player, _iframe_candidates(scan.iframes, base))


def _find_browser():
    if "VDL_BROWSER" in os.environ:
        val = os.environ["VDL_BROWSER"].strip()
        return shutil.which(val) if val else None
    for name in _BROWSER_CANDIDATES:
        path = shutil.which(name)
        if path:
            return path
    return None


def _render_dom(url, user_agent, cancel, error_cls, kill_proc, watch_cancel):
    if cancel and cancel.is_set():
        raise error_cls("cancelled")
    browser = _find_browser()
    if not browser:
        return None
    profile = tempfile.mkdtemp(prefix=".vdl-browser-")
    cmd = [
        browser, "--headless=new", "--dump-dom", "--virtual-time-budget=3000",
        "--disable-gpu", "--mute-audio", "--autoplay-policy=no-user-gesture-required",
        f"--user-agent={user_agent}", f"--user-data-dir={profile}", url,
    ]
    try:
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                    text=True, encoding="utf-8", errors="replace", start_new_session=True)
        except OSError:
            return None
        with proc:
            watch_cancel(proc, cancel, kill_pg=True)
            try:
                out, _ = proc.communicate(timeout=_RENDER_TIMEOUT)
            except subprocess.TimeoutExpired:
                kill_proc(proc, kill_pg=True, force=True)
                proc.communicate()
                if cancel and cancel.is_set():
                    raise error_cls("cancelled") from None
                return None
        if cancel and cancel.is_set():
            raise error_cls("cancelled")
        return out if proc.returncode == 0 and out.strip() else None
    finally:
        shutil.rmtree(profile, ignore_errors=True)


def _resolve_media_url(url, context, cancel, error_cls):
    if cancel and cancel.is_set():
        raise error_cls("cancelled")
    headers = {
        "Range": "bytes=0-0",
        "User-Agent": context.user_agent if context and context.user_agent else _BROWSER_UA,
    }
    if context and context.referer:
        headers["Referer"] = context.referer
    opener = (urllib.request.build_opener(urllib.request.HTTPCookieProcessor(context.cookie_jar))
              if context and context.cookie_jar else urllib.request.build_opener())
    try:
        with opener.open(urllib.request.Request(url, headers=headers), timeout=10) as r:
            return r.geturl()
    except OSError:
        return None


def fetch_html(url, jar, referer=None):
    headers = {"User-Agent": _BROWSER_UA}
    if referer:
        headers["Referer"] = referer
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    # ponytail: first 5 MB of HTML only; video tags sit well inside that on real pages
    with opener.open(urllib.request.Request(url, headers=headers), timeout=20) as r:
        return r.geturl(), r.read(5_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")


def scan(page_url, cancel, *, engine_analyse, request_context, error_cls, kill_proc, watch_cancel):
    jar = http.cookiejar.CookieJar()
    try:
        base, html = fetch_html(page_url, jar)
    except OSError:
        raise error_cls("no_video") from None
    if cancel and cancel.is_set():
        raise error_cls("cancelled")
    context = request_context(referer=base, user_agent=_BROWSER_UA, cookie_jar=jar)

    def try_pass(cands, title, ctx):
        for url, poster in cands[:5]:  # ponytail: best 5 only, each is a full Engine run
            if cancel and cancel.is_set():
                raise error_cls("cancelled")
            video = None
            try:
                video = engine_analyse(url, cancel, context=ctx)
            except error_cls as e:
                if e.category == "cancelled":
                    raise
                resolved = _resolve_media_url(url, ctx, cancel, error_cls)
                if resolved and resolved != url:
                    try:
                        video = engine_analyse(resolved, cancel, context=ctx)
                    except error_cls as e2:
                        if e2.category == "cancelled":
                            raise
            if video:
                video.title, video.page_url, video.from_fallback = title or video.title, page_url, True
                if not video.thumbnail and poster:
                    video.thumbnail = poster
                return video
        return None

    def try_iframes(iframe_urls, outer_title, tried):
        attempts = 0
        for iframe_url in iframe_urls:
            if iframe_url in tried:
                continue
            if attempts >= 3:
                break
            tried.add(iframe_url)
            attempts += 1
            if cancel and cancel.is_set():
                raise error_cls("cancelled")
            embed_ctx = request_context(referer=base, user_agent=_BROWSER_UA)
            try:
                video = engine_analyse(iframe_url, cancel, context=embed_ctx)
            except error_cls as e:
                if e.category == "cancelled":
                    raise
                video = None
            if video:
                video.title, video.page_url, video.from_fallback = outer_title or video.title, page_url, True
                return video
            if cancel and cancel.is_set():
                raise error_cls("cancelled")
            iframe_jar = http.cookiejar.CookieJar()
            try:
                iframe_base, iframe_html = fetch_html(iframe_url, iframe_jar, referer=base)
            except OSError:
                continue
            if cancel and cancel.is_set():
                raise error_cls("cancelled")
            iframe_title, iframe_cands, _, _ = _candidates(iframe_html, iframe_base, skip_bare_if_empty_player=False)
            iframe_ctx = request_context(referer=iframe_base, user_agent=_BROWSER_UA, cookie_jar=iframe_jar)
            if video := try_pass(iframe_cands, outer_title or iframe_title, iframe_ctx):
                return video
        return None

    title, candidates, has_empty_player, iframes = _candidates(html, base, skip_bare_if_empty_player=True)
    tried_iframes = {base, page_url}
    if not has_empty_player:
        if video := try_pass(candidates, title, context):
            return video
        if video := try_iframes(iframes, title, tried_iframes):
            return video
    rendered_html = _render_dom(base, _BROWSER_UA, cancel, error_cls, kill_proc, watch_cancel)
    if rendered_html:
        r_title, r_candidates, _, r_iframes = _candidates(rendered_html, base, skip_bare_if_empty_player=False)
        if video := try_pass(r_candidates, title or r_title, context):
            return video
        if video := try_iframes(r_iframes, title or r_title, tried_iframes):
            return video
    if has_empty_player:
        if candidates and (video := try_pass(candidates, title, context)):
            return video
        if iframes and (video := try_iframes(iframes, title, tried_iframes)):
            return video
    raise error_cls("no_video")
