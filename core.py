"""Core: finds the Primary video behind a Page URL and downloads a Format of it.

No GTK here. The Engine (yt-dlp) runs as a subprocess.
"""
import contextlib
import http.cookiejar
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
from dataclasses import dataclass, field
from html import unescape
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
import urllib.request

VERSION = "1.0.3"

MESSAGES = {  # category -> (message, suggested action)
    "invalid_url": ("That doesn't look like a web page link.", "Check the link and paste it again."),
    "no_video": ("No video was found on that page.", "Make sure the link opens the video's own page."),
    "login_required": ("This video needs you to sign in, or is private.",
                       "Only public videos can be downloaded."),
    "drm_protected": ("This video is copy-protected (DRM) and can't be downloaded.", "Watch it on the site."),
    "geo_blocked": ("This video isn't available in your country.", "Try another video."),
    "network": ("Couldn't reach the site.", "Check your internet connection and try again."),
    "engine_outdated": ("The download engine couldn't read this site; it may be out of date.", "Update engine"),
    "engine_missing": ("The download engine isn't installed yet.", "Retry"),
    "ffmpeg_missing": ("ffmpeg is needed to merge or convert this format but isn't installed.",
                       "Install it with: sudo apt install ffmpeg"),
    "save_failed": ("Couldn't save to that folder.", "Choose a folder you can write to, with free space."),
    "cancelled": ("Cancelled.", "Start again"),
    "engine_error": ("The download engine failed.", "Update engine"),
}


class AppError(Exception):
    def __init__(self, category, detail=""):
        self.category, self.detail = category, detail
        self.message, self.action = MESSAGES[category]
        super().__init__(f"{self.message} {detail}".strip())


# Engine "ERROR:" line -> category, first match wins.
# ponytail: plain text matching on yt-dlp's messages; revisit if yt-dlp rewords them.
_SIGNALS = [
    ("drm_protected", r"\bDRM\b"),
    ("geo_blocked", r"geo.?restrict|in your country|from your location"),
    ("login_required", r"sign in|log ?in|cookies|private video|members.only|HTTP Error 40[13]|authenticat"),
    ("save_failed", r"No space left|Permission denied|Read-only file system|Disk quota|unable to write"),
    ("network", r"Errno|timed out|getaddrinfo|Name or service|Network is unreachable|Connection (refused|reset)"
                r"|Failed to establish|Temporary failure|SSL"),
    ("no_video", r"HTTP Error 404|Unsupported URL|No video|no media|not a video"),
    ("engine_outdated", r"Unable to extract|report this issue|nsig|signature"),
]


def _classify(line):
    for category, pattern in _SIGNALS:
        if re.search(pattern, line, re.I):
            return AppError(category)
    return AppError("engine_error", line.removeprefix("ERROR:").strip())


def _check_url(url):
    u = urlparse(url.strip())
    host = u.hostname or ""
    if u.scheme not in ("http", "https") or " " in url.strip() or not ("." in host or host == "localhost"):
        raise AppError("invalid_url")


def data_dir():
    return os.environ.get("VDL_DATA_DIR") or os.path.join(
        os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), "video-downloader")


def engine_path():
    return os.path.join(data_dir(), "yt-dlp")


ENGINE_URL = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp"  # official standalone release


def ensure_engine(on_progress, url=ENGINE_URL):
    """Fetch the private Engine on first run. on_progress gets a percent (or None when the size is unknown)."""
    path = engine_path()
    if os.access(path, os.X_OK):
        return path
    tmp = None
    try:
        os.makedirs(data_dir(), exist_ok=True)
        with urllib.request.urlopen(url, timeout=30) as r, \
                tempfile.NamedTemporaryFile(dir=data_dir(), delete=False) as f:
            tmp = f.name
            total, done = int(r.headers.get("Content-Length") or 0), 0
            while chunk := r.read(65536):
                f.write(chunk)
                done += len(chunk)
                on_progress(done * 100 / total if total else None)
        os.chmod(f.name, 0o755)
        os.replace(f.name, path)
    except OSError as e:
        if tmp:
            with contextlib.suppress(OSError):
                os.unlink(tmp)
        raise AppError("engine_missing", str(e)) from e
    on_progress(100)
    return path


def update_engine():
    """Self-update the private Engine; return its version afterwards."""
    if not os.access(engine_path(), os.X_OK):
        raise AppError("engine_missing")
    try:
        r = subprocess.run([engine_path(), "-U"], capture_output=True, text=True, timeout=300)
    except subprocess.TimeoutExpired:
        raise AppError("network", "The update timed out.") from None
    if r.returncode:
        raise _classify((r.stderr.strip().splitlines() or ["update failed"])[-1])
    return subprocess.run([engine_path(), "--version"], capture_output=True, text=True).stdout.strip()


@dataclass
class Format:
    id: str  # Engine selector; may be a "video+audio" pair
    kind: str  # "video+audio" | "video-only-paired" | "video-only" | "audio-only"
    container: str
    width: int | None = None
    height: int | None = None
    quality: str = ""
    fps: float | None = None
    vcodec: str | None = None
    acodec: str | None = None
    bitrate: float | None = None  # kbit/s
    size: int | None = None  # bytes, None = unknown
    size_estimated: bool = False
    convert: str | None = None  # "mp3" / "m4a": extract audio to this
    normalized: bool = False  # True when container was inferred for an opaque URL extension


@dataclass
class _RequestContext:
    referer: str | None = None
    user_agent: str | None = None
    cookie_jar: http.cookiejar.CookieJar | None = None


@dataclass
class PrimaryVideo:
    title: str
    page_url: str
    engine_url: str  # what the Engine is pointed at (the Page URL, or the Fallback scan's pick)
    duration: float | None = None
    thumbnail: str | None = None
    formats: list = field(default_factory=list)
    all_formats: list = field(default_factory=list)
    from_fallback: bool = False
    request_context: _RequestContext | None = field(default=None, repr=False)


@dataclass
class Progress:
    percent: float | None = None
    speed: float | None = None  # bytes/s
    eta: int | None = None  # seconds
    phase: str = "downloading"  # "downloading" | "merging" | "converting"


@contextlib.contextmanager
def _engine_context_args(context):
    if not context:
        yield []
        return
    extra = []
    if context.referer:
        extra += ["--referer", context.referer]
    if context.user_agent:
        extra += ["--user-agent", context.user_agent]
    cookie_file = None
    try:
        cookies_txt = _cookies_to_netscape(context.cookie_jar) if context.cookie_jar else None
        if cookies_txt:
            with tempfile.NamedTemporaryFile("w", prefix=".vdl-cookies-", suffix=".txt",
                                             encoding="utf-8", delete=False) as f:
                f.write(cookies_txt)
                cookie_file = f.name
            extra += ["--cookies", cookie_file]
        yield extra
    finally:
        if cookie_file:
            with contextlib.suppress(OSError):
                os.unlink(cookie_file)


def _kill_proc(proc, kill_pg=False, force=False):
    sig = signal.SIGKILL if force else signal.SIGTERM
    with contextlib.suppress(OSError):
        if kill_pg:
            os.killpg(proc.pid, sig)
        else:
            proc.kill() if force else proc.terminate()


def _watch_cancel(proc, cancel, kill_pg=False):
    if not cancel:
        return

    def watch():
        while proc.poll() is None:
            if cancel.wait(0.1):
                _kill_proc(proc, kill_pg=kill_pg)
                if kill_pg:
                    try:
                        proc.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        _kill_proc(proc, kill_pg=True, force=True)
                return

    threading.Thread(target=watch, daemon=True).start()


def _run(args, cancel=None, on_line=None, context=None):
    """Run the Engine; return stdout. A failed run raises the matching AppError."""
    if not os.access(engine_path(), os.X_OK):
        raise AppError("engine_missing")
    with _engine_context_args(context) as ctx_args, subprocess.Popen(
            [engine_path(), "--no-update", "--no-playlist", *ctx_args, *args],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc:
        err = []

        def read_err():  # yt-dlp writes postprocessor progress to stderr
            for line in proc.stderr:
                err.append(line)
                if on_line and line.startswith("VDL"):
                    on_line(line.rstrip("\n"))
        t = threading.Thread(target=read_err, daemon=True)
        t.start()
        _watch_cancel(proc, cancel)
        out = []
        for line in proc.stdout:
            out.append(line)
            if on_line:
                on_line(line.rstrip("\n"))
        code = proc.wait()
        t.join()
    if code and cancel and cancel.is_set():  # a run that finished anyway still counts as finished
        raise AppError("cancelled")
    if code:
        errors = [e.strip() for e in err if e.startswith("ERROR:")] or [e.strip() for e in err if e.strip()]
        raise _classify((errors or ["exit code %d" % code])[-1])
    return "".join(out)


def _has(codec):
    return codec != "none"  # None = unknown, assume present (direct files from the generic extractor)


def _quality(height):
    return {4320: "8K", 2160: "4K"}.get(height, f"{height}p") if height else "Source"


def _size(f):
    exact = f.get("filesize")
    return (exact, False) if exact else (f.get("filesize_approx"), bool(f.get("filesize_approx")))


def _format(f, kind=None):
    size, est = _size(f)
    video, audio = _has(f.get("vcodec")), _has(f.get("acodec"))
    kind = kind or ("audio-only" if not video else "video+audio" if audio else "video-only")
    return Format(id=f["format_id"], kind=kind,
                  container=f.get("ext") or "", width=f.get("width"), height=f.get("height"),
                  quality=_quality(f.get("height")) if video else "Audio", fps=f.get("fps"),
                  vcodec=f.get("vcodec") if video else None, acodec=f.get("acodec") if audio else None,
                  bitrate=f.get("tbr"), size=size, size_estimated=est,
                  normalized=bool(f.get("_normalized_ext")))


def _pair(v, a):
    container = ("mp4" if v["ext"] == "mp4" and a["ext"] in ("m4a", "mp4")
                 else "webm" if v["ext"] == a["ext"] == "webm" else "mkv")
    (vs, ve), (as_, ae) = _size(v), _size(a)
    f = _format(v, "video-only-paired")
    f.id, f.container, f.acodec = f"{v['format_id']}+{a['format_id']}", container, a.get("acodec")
    f.bitrate = (v.get("tbr") or 0) + (a.get("tbr") or 0) or None
    f.size, f.size_estimated = (vs + as_, ve or ae) if vs and as_ else (None, False)
    return f


def _curate(raw):
    """One row per height (best stream, MP4/H.264 on ties, paired with audio), then Audio-only rows."""
    audios = sorted((f for f in raw if not _has(f.get("vcodec"))),
                    key=lambda f: f.get("abr") or f.get("tbr") or 0, reverse=True)
    best = {}
    for f in raw:
        if _has(f.get("vcodec")):
            key = (f.get("fps") or 0, f.get("ext") == "mp4" and (f.get("vcodec") or "avc").startswith(("avc", "h264")),
                   f.get("tbr") or 0)
            h = f.get("height") or 0
            if h not in best or key > best[h][0]:
                best[h] = (key, f)
    rows = []
    for h in sorted(best, reverse=True):
        v = best[h][1]
        if _has(v.get("acodec")) or not audios:
            rows.append(_format(v))
        else:  # same-container audio first, so the merge needs no re-encode
            mate = {"mp4": ("m4a", "mp4"), "webm": ("webm",)}.get(v.get("ext"), ())
            rows.append(_pair(v, next((a for a in audios if a.get("ext") in mate), audios[0])))
    source = audios[0] if audios else (best[max(best)][1] if best else None)
    if audios:
        rows.append(_format(audios[0]))
    if source:
        for ext in ("mp3", "m4a"):
            f = _format(source, "audio-only")
            f.container, f.convert, f.quality, f.vcodec = ext, ext, "Audio", None
            f.size, f.size_estimated, f.normalized = None, False, False
            rows.append(f)
    return rows


_FALLBACK_CATEGORIES = ("no_video", "login_required", "engine_error")
_BROWSER_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
               "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")
_KNOWN_CONTAINERS = frozenset({
    "mp4", "webm", "mkv", "m4a", "mp3", "mov", "ts", "flv", "ogg", "opus", "aac", "wav", "m3u8",
})
_MIME_CONTAINERS = {
    "video/mp4": "mp4",
    "video/webm": "webm",
    "video/x-matroska": "mkv",
    "video/quicktime": "mov",
    "video/x-flv": "flv",
    "video/ogg": "ogg",
    "video/mp2t": "ts",
    "audio/mp4": "m4a",
    "audio/mpeg": "mp3",
    "audio/ogg": "ogg",
    "audio/webm": "webm",
    "application/vnd.apple.mpegurl": "m3u8",
    "application/x-mpegurl": "m3u8",
}


def _sniff_container(head):
    if len(head) >= 8 and head[4:8] == b"ftyp":
        return "mov" if head[8:12] == b"qt  " else "mp4"
    if head.startswith(b"\x1a\x45\xdf\xa3"):
        return "webm" if b"webm" in head[:64].lower() else "mkv"
    if head.lstrip().startswith(b"#EXTM3U"):
        return "m3u8"
    if head.startswith(b"FLV"):
        return "flv"
    if head.startswith(b"OggS"):
        return "ogg"
    return None


def _probe_container(media_url, context=None, cancel=None):
    if cancel and cancel.is_set():
        raise AppError("cancelled")
    if not media_url or not media_url.startswith(("http://", "https://")):
        return None
    headers = {
        "Range": "bytes=0-4095",
        "User-Agent": context.user_agent if context and context.user_agent else _BROWSER_UA,
    }
    if context and context.referer:
        headers["Referer"] = context.referer
    opener = (urllib.request.build_opener(urllib.request.HTTPCookieProcessor(context.cookie_jar))
              if context and context.cookie_jar else urllib.request.build_opener())
    try:
        with opener.open(urllib.request.Request(media_url, headers=headers), timeout=10) as r:
            ct = (r.headers.get_content_type() or "").lower()
            if ct in _MIME_CONTAINERS:
                return _MIME_CONTAINERS[ct]
            return _sniff_container(r.read(4096))
    except OSError:
        return None


def _normalize_containers(raw, info, context, cancel):
    cache = {}
    for f in raw:
        ext = (f.get("ext") or "").lower()
        if ext in _KNOWN_CONTAINERS:
            continue
        media_url = f.get("url") or info.get("url")
        if media_url not in cache:
            cache[media_url] = _probe_container(media_url, context=context, cancel=cancel)
        if cache[media_url]:
            f["ext"] = cache[media_url]
            f["_normalized_ext"] = True


def _engine_analyse(url, cancel, context=None):
    """Engine's view of url: a PrimaryVideo, or None when it found several videos (the scan picks then)."""
    info = json.loads(_run(["-J", url], cancel, context=context))
    if info.get("_type") == "playlist":
        return None
    raw = [f for f in info.get("formats") or [info]
           if f.get("format_id") and f.get("ext") != "mhtml" and (_has(f.get("vcodec")) or _has(f.get("acodec")))]
    if not raw:
        raise AppError("no_video")
    _normalize_containers(raw, info, context, cancel)
    return PrimaryVideo(title=info.get("title") or url, page_url=url, engine_url=info.get("webpage_url") or url,
                        duration=info.get("duration"), thumbnail=info.get("thumbnail"),
                        formats=_curate(raw), all_formats=[_format(f) for f in raw],
                        request_context=context)


def analyse(page_url, cancel=None):
    _check_url(page_url)
    page_url = page_url.strip()
    original_error = None
    try:
        video = _engine_analyse(page_url, cancel)
    except AppError as e:
        if e.category not in _FALLBACK_CATEGORIES:
            raise
        original_error, video = e, None
    if video:
        return video
    try:
        return _fallback_scan(page_url, cancel)
    except AppError as e:
        if e.category == "no_video" and original_error is not None:
            raise original_error from None
        raise


# ponytail: short built-in list; a real filter list only if ads slip through in practice.
AD_DOMAINS = ("doubleclick.net", "googlesyndication.com", "googleadservices.com", "imasdk.googleapis.com",
              "adnxs.com", "amazon-adsystem.com", "adsrvr.org", "taboola.com", "outbrain.com",
              "springserve.com", "spotxchange.com", "teads.tv")
_MEDIA_LINK = re.compile(r"""["'=]\s*([^"'\s<>]+?\.(?:mp4|webm|m3u8)(?:\?[^"'\s<>]*)?)(?=["'\s>])""", re.I)
_PREVIEW_CLIP = re.compile(
    r"(?:^|[/._-])(?:vidthumb|thumb(?:nail)?s?|previews?|teasers?|hover|sprites?)\d*(?:[/._-]|$)",
    re.I,
)


class _Scan(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title, self.videos, self._video, self._in_title = "", [], None, False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "video":
            self._video = []
            is_player = bool((a.get("width") and a.get("height")) or "controls" in a or a.get("poster"))
            self.videos.append((is_player, a.get("poster") or None, self._video))
            tag = "source"
        if tag == "source" and self._video is not None and a.get("src"):
            self._video.append(a["src"])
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


def _candidates(html, base, skip_bare_if_empty_player=True):
    scan = _Scan()
    scan.feed(html)
    has_empty_player = any(is_player and not srcs for is_player, _, srcs in scan.videos)
    ranked = [
        (src, poster, not is_player)
        for is_player, poster, srcs in sorted(scan.videos, key=lambda v: not v[0])
        for src in srcs
    ]
    if not (skip_bare_if_empty_player and has_empty_player):
        ranked += [(src, None, True) for src in _MEDIA_LINK.findall(html)]
    out, seen = [], set()
    for src, poster, filter_preview in ranked:
        url = urljoin(base, unescape(src))
        host = urlparse(url).hostname or ""
        is_ad = any(host == d or host.endswith("." + d) for d in AD_DOMAINS)
        if url.startswith("http") and url not in seen and not is_ad and not (filter_preview and _is_preview_clip(url)):
            seen.add(url)
            resolved_poster = urljoin(base, unescape(poster)) if poster else None
            if resolved_poster and not resolved_poster.startswith(("http://", "https://")):
                resolved_poster = None
            out.append((url, resolved_poster))
    return scan.title.strip(), out, has_empty_player


def _cookies_to_netscape(jar):
    if not len(jar):
        return None
    lines = ["# Netscape HTTP Cookie File"]
    for c in jar:
        flag = "TRUE" if c.domain.startswith(".") else "FALSE"
        secure = "TRUE" if c.secure else "FALSE"
        expires = str(int(c.expires)) if c.expires else "0"
        lines.append("\t".join([c.domain, flag, c.path or "/", secure, expires, c.name, c.value or ""]))
    return "\n".join(lines) + "\n"


_BROWSER_CANDIDATES = ("google-chrome", "chromium", "chromium-browser", "brave-browser")
_RENDER_TIMEOUT = 15


def _find_browser():
    if "VDL_BROWSER" in os.environ:
        val = os.environ["VDL_BROWSER"].strip()
        return shutil.which(val) if val else None
    for name in _BROWSER_CANDIDATES:
        path = shutil.which(name)
        if path:
            return path
    return None


def _render_dom(url, user_agent, cancel=None):
    if cancel and cancel.is_set():
        raise AppError("cancelled")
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
            _watch_cancel(proc, cancel, kill_pg=True)
            try:
                out, _ = proc.communicate(timeout=_RENDER_TIMEOUT)
            except subprocess.TimeoutExpired:
                _kill_proc(proc, kill_pg=True, force=True)
                proc.communicate()
                if cancel and cancel.is_set():
                    raise AppError("cancelled") from None
                return None
        if cancel and cancel.is_set():
            raise AppError("cancelled")
        return out if proc.returncode == 0 and out.strip() else None
    finally:
        shutil.rmtree(profile, ignore_errors=True)


def _resolve_media_url(url, context, cancel):
    if cancel and cancel.is_set():
        raise AppError("cancelled")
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


def _fallback_scan(page_url, cancel):
    jar = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    try:
        req = urllib.request.Request(page_url, headers={"User-Agent": _BROWSER_UA})
        # ponytail: first 5 MB of HTML only; video tags sit well inside that on real pages
        with opener.open(req, timeout=20) as r:
            base, html = r.geturl(), r.read(5_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")
    except OSError:
        raise AppError("no_video") from None
    if cancel and cancel.is_set():
        raise AppError("cancelled")
    context = _RequestContext(referer=base, user_agent=_BROWSER_UA, cookie_jar=jar)

    def try_pass(cands, title):
        for url, poster in cands[:5]:  # ponytail: best 5 only, each is a full Engine run
            video = None
            try:
                video = _engine_analyse(url, cancel, context=context)
            except AppError as e:
                if e.category == "cancelled":
                    raise
                resolved = _resolve_media_url(url, context, cancel)
                if resolved and resolved != url:
                    try:
                        video = _engine_analyse(resolved, cancel, context=context)
                    except AppError as e2:
                        if e2.category == "cancelled":
                            raise
            if video:
                video.title, video.page_url, video.from_fallback = title or video.title, page_url, True
                if not video.thumbnail and poster:
                    video.thumbnail = poster
                return video
        return None

    title, candidates, has_empty_player = _candidates(html, base, skip_bare_if_empty_player=True)
    if not has_empty_player and (video := try_pass(candidates, title)):
        return video
    rendered_html = _render_dom(base, _BROWSER_UA, cancel)
    if rendered_html:
        r_title, r_candidates, _ = _candidates(rendered_html, base, skip_bare_if_empty_player=False)
        if video := try_pass(r_candidates, title or r_title):
            return video
    if has_empty_player and candidates and (video := try_pass(candidates, title)):
        return video
    raise AppError("no_video")


_PROGRESS = ('download:VDLP {"d":%(progress.downloaded_bytes|null)s,"t":%(progress.total_bytes|null)s,'
             '"e":%(progress.total_bytes_estimate|null)s,"s":%(progress.speed|null)s,'
             '"eta":%(progress.eta|null)s,"f":%(info.format_id)j}')


_POSTPROCESS_TEMPLATE = 'postprocess:VDLPP {"pp":%(progress.postprocessor)j,"st":%(progress.status)j}'


def download(video, fmt, folder, on_progress, cancel):
    if ("+" in fmt.id or fmt.convert) and not shutil.which("ffmpeg"):
        raise AppError("ffmpeg_missing")
    try:
        tmp = tempfile.mkdtemp(prefix=".vdl-", dir=folder)
    except OSError as e:
        raise AppError("save_failed", str(e)) from e
    saved, streams, best = [], fmt.id.split("+"), [0.0]

    def line(text):
        if text.startswith("VDLP "):
            p = json.loads(text[5:])
            total = p["t"] or p["e"]
            if not (total and p["d"] is not None):
                return on_progress(Progress(speed=p["s"], eta=p["eta"]))
            # each stream of a pair is an equal share of the bar; never let the bar move backwards
            stage = streams.index(p["f"]) if p["f"] in streams else 0
            best[0] = max(best[0], (stage + min(1, p["d"] / total)) * 100 / len(streams))
            on_progress(Progress(percent=best[0], speed=p["s"], eta=p["eta"]))
        elif text.startswith("VDLPP "):
            p = json.loads(text[6:])
            phase = {"Merger": "merging", "ExtractAudio": "converting"}.get(p["pp"])
            if phase and p["st"] == "started":
                on_progress(Progress(percent=best[0], phase=phase))
        elif text.startswith("VDLFILE "):
            saved.append(text[8:])

    out_tmpl = "%(title)s.%(ext)s"
    if fmt.convert:
        extra = ["-x", "--audio-format", fmt.convert]
    elif "+" in fmt.id:
        extra = ["--merge-output-format", fmt.container]
    else:
        extra = []
        if fmt.normalized and fmt.container:
            out_tmpl = f"%(title)s.{fmt.container}"
    try:
        _run([*extra, "-f", fmt.id, "-P", folder, "-P", "temp:" + tmp, "-o", out_tmpl,
              "--newline", "--progress", "--progress-template", _PROGRESS, "--progress-template", _POSTPROCESS_TEMPLATE,
              "--print", "after_move:VDLFILE %(filepath)s", video.engine_url],
             cancel, line, context=video.request_context)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return saved[-1]
