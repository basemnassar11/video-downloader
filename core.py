"""Core: finds the Primary video behind a Page URL and downloads a Format of it.

No GTK here. The Engine (yt-dlp) runs as a subprocess.
"""
import contextlib
import http.cookiejar
import itertools
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
from dataclasses import dataclass, field
from urllib.parse import urlparse
import urllib.request

import fallback
from formats import (Format as Format, curate, default_format as default_format, format_from_raw, has_codec,
                     normalize_containers)

VERSION = "1.5.3"
SURPRISE_ATTEMPTS = 5  # tries per Surprise search; discovery.ATTEMPTS and the no_surprise message share it
SURPRISE_MIN_DURATION = 600  # seconds; a Surprise pick is never shorter, and an unknown length counts as too short

MESSAGES = {  # category -> (message, suggested action)
    "invalid_url": ("That doesn't look like a web page link.", "Check the link and paste it again."),
    "no_video": ("No video was found on that page.", "Make sure the link opens the video's own page."),
    "browser_signin_failed": ("Couldn't use {browser}'s sign-in.",
                              "Open {browser}, sign in to the site, then try again."),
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
    "no_candidates": ("No video links found on this page.", "Paste a page that lists videos."),
    "no_surprise": (f"Couldn't find a video of 10 minutes or more on this site after {SURPRISE_ATTEMPTS} tries.",
                    "Try again, or paste a different page."),
    "no_more_candidates": ("No more videos of 10 minutes or more to try on this page.", "Paste a different page."),
    "cancelled": ("Cancelled.", "Start again"),
    "engine_error": ("The download engine failed.", "Update engine"),
}


# Engine browser name -> what the user sees; the browsers a Browser sign-in can read
BROWSER_NAMES = {"firefox": "Firefox", "chrome": "Chrome", "chromium": "Chromium", "brave": "Brave"}


def _browser_named(name):
    """The Engine's name for a browser command or desktop id ("google-chrome.desktop" -> "chrome"), or None."""
    return next((b for b in BROWSER_NAMES if b in name.lower()), None)


def signin_browser():
    """The browser a Browser sign-in reads: VDL_BROWSER, else the desktop's default browser; None if unsupported."""
    if os.environ.get("VDL_BROWSER"):
        return _browser_named(os.environ["VDL_BROWSER"])
    try:
        r = subprocess.run(["xdg-settings", "get", "default-web-browser"], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return _browser_named(r.stdout.strip())


class AppError(Exception):
    def __init__(self, category, detail="", browser=None):
        self.category, self.detail = category, detail
        name = BROWSER_NAMES.get(browser, "your browser")
        self.message, self.action = (text.format(browser=name) for text in MESSAGES[category])
        super().__init__(f"{self.message} {detail}".strip())


# Engine "ERROR:" line -> category, first match wins.
# ponytail: plain text matching on yt-dlp's messages; revisit if yt-dlp rewords them.
# The wording: unzip yt_dlp/<module>.py from engine_path() (a zipapp), not the system's yt_dlp (another version).
_SIGNALS = [
    # before login_required, which matches any line mentioning cookies
    ("browser_signin_failed", r"cookies database|failed to load cookies|secretstorage|keyring|Local State|kwallet"),
    ("drm_protected", r"\bDRM\b"),
    ("geo_blocked", r"geo.?restrict|in your country|from your location"),
    ("login_required", r"sign in|log ?in|cookies|private video|members.only|HTTP Error 40[13]|authenticat"),
    ("save_failed", r"No space left|Permission denied|Read-only file system|Disk quota|unable to write"),
    ("network", r"Errno|timed out|getaddrinfo|Name or service|Network is unreachable|Connection (refused|reset)"
                r"|Failed to establish|Temporary failure|SSL"),
    ("no_video", r"HTTP Error 404|Unsupported URL|No video|no media|not a video"),
    ("engine_outdated", r"Unable to extract|report this issue|nsig|signature"),
]


def _classify(line, browser=None):
    for category, pattern in _SIGNALS:
        if category == "browser_signin_failed" and not browser:
            continue  # only a Browser sign-in reads a browser; a --cookies file's failure is not one
        if re.search(pattern, line, re.I):
            return AppError(category, browser=browser)
    return AppError("engine_error", line.removeprefix("ERROR:").strip())


def _check_url(url):
    u = urlparse(url.strip())
    host = u.hostname or ""
    if u.scheme not in ("http", "https") or " " in url.strip() or not ("." in host or host == "localhost"):
        raise AppError("invalid_url")


def is_page_url(text):
    """Whether `text` passes the same check a pasted Page URL does."""
    try:
        _check_url(text)
    except AppError:
        return False
    return True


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
class _RequestContext:
    referer: str | None = None
    user_agent: str | None = None
    cookie_jar: http.cookiejar.CookieJar | None = None
    browser: str | None = None  # Browser sign-in: the Engine reads this browser's cookies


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
    if context.browser:
        extra += ["--cookies-from-browser", context.browser]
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
        raise _classify((errors or ["exit code %d" % code])[-1], context and context.browser)
    return "".join(out)


_FALLBACK_CATEGORIES = ("no_video", "login_required", "engine_error")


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


def _engine_analyse(url, cancel, context=None):
    """Engine's view of url: a PrimaryVideo, or None when it found several videos (the scan picks then)."""
    info = json.loads(_run(["-J", url], cancel, context=context))
    if info.get("_type") == "playlist":
        return None
    raw = [f for f in info.get("formats") or [info]
           if f.get("format_id") and f.get("ext") != "mhtml"
           and (has_codec(f.get("vcodec")) or has_codec(f.get("acodec")))]
    if not raw:
        raise AppError("no_video")
    normalize_containers(raw, info, context, cancel, AppError)
    return PrimaryVideo(title=info.get("title") or url, page_url=url, engine_url=info.get("webpage_url") or url,
                        duration=info.get("duration"), thumbnail=info.get("thumbnail"),
                        formats=curate(raw), all_formats=[format_from_raw(f) for f in raw],
                        request_context=context)


def analyse(page_url, cancel=None, browser=None):
    """The Primary video behind page_url. With a browser, the Engine (never the Fallback scan) reads its sign-in."""
    _check_url(page_url)
    page_url = page_url.strip()
    original_error = None
    try:
        video = _engine_analyse(page_url, cancel, _RequestContext(browser=browser) if browser else None)
    except AppError as e:
        if e.category not in _FALLBACK_CATEGORIES:
            raise
        original_error, video = e, None
    if video:
        return video
    try:
        return fallback.scan(page_url, cancel, engine_analyse=_engine_analyse,
                             request_context=_RequestContext, error_cls=AppError,
                             kill_proc=_kill_proc, watch_cancel=_watch_cancel)
    except AppError as e:
        if e.category == "no_video" and original_error is not None:
            raise original_error from None
        raise


_PROGRESS = ('download:VDLP {"d":%(progress.downloaded_bytes|null)s,"t":%(progress.total_bytes|null)s,'
             '"e":%(progress.total_bytes_estimate|null)s,"s":%(progress.speed|null)s,'
             '"eta":%(progress.eta|null)s,"f":%(info.format_id)j}')


_POSTPROCESS_TEMPLATE = 'postprocess:VDLPP {"pp":%(progress.postprocessor)j,"st":%(progress.status)j}'


_claim_lock = threading.Lock()


def _claim(src, folder):
    """Move the finished file into the Save folder under the first free "Title (N).ext"; return where it went."""
    stem, ext = os.path.splitext(os.path.basename(src))
    with _claim_lock:
        for n in itertools.count(1):
            dest = os.path.join(folder, f"{stem}{f' ({n})' if n > 1 else ''}{ext}")
            try:
                os.close(os.open(dest, os.O_CREAT | os.O_EXCL | os.O_WRONLY))  # exclusive: never overwrites
            except FileExistsError:
                continue
            try:
                os.replace(src, dest)
            except OSError:
                with contextlib.suppress(OSError):
                    os.unlink(dest)
                raise
            return dest


def _title_stem(title):
    """The Engine output-template stem for a title: a valid file name, or the Engine's own title when none is usable."""
    t = title.replace("\0", "").strip()
    if t.lower().startswith(("http://", "https://")):
        return "%(title)s"
    t = t.replace("/", "-").lstrip(".").encode()[:150].decode("utf-8", "ignore")
    return t.replace("%", "%%") or "%(title)s"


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

    stem = _title_stem(video.title)
    out_tmpl = f"{stem}.%(ext)s"
    if fmt.convert:
        extra = ["-x", "--audio-format", fmt.convert]
    elif "+" in fmt.id:
        extra = ["--merge-output-format", fmt.container]
    else:
        extra = []
        if fmt.normalized and fmt.container:
            out_tmpl = f"{stem}.{fmt.container}"
    try:
        _run([*extra, "-f", fmt.id, "-P", tmp, "-o", out_tmpl,
              "--newline", "--progress", "--progress-template", _PROGRESS, "--progress-template", _POSTPROCESS_TEMPLATE,
              "--print", "after_move:VDLFILE %(filepath)s", video.engine_url],
             cancel, line, context=video.request_context)
        try:
            return _claim(saved[-1], folder)
        except OSError as e:  # only claiming the name and moving the file is a save problem
            raise AppError("save_failed", str(e)) from e
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
