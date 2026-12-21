"""Engine: everything that touches the yt-dlp subprocess.

Runs it (with cancel watching and process killing), turns its errors into categories, installs and updates it.
No GTK here.
"""
import contextlib
import http.cookiejar
import os
import re
import signal
import subprocess
import tempfile
import threading
import urllib.request
from dataclasses import dataclass
from typing import NamedTuple

SURPRISE_ATTEMPTS = 5  # tries per Surprise search; discovery.ATTEMPTS and the no_surprise message share it
SURPRISE_MIN_DURATION = 600  # seconds; a Surprise pick is never shorter, and an unknown length counts as too short
_MIN_MINUTES = SURPRISE_MIN_DURATION // 60

REMEDY_LABELS = {"retry": "Retry", "update_engine": "Update engine", "setup": "Set up"}  # a button per remedy kind

MESSAGES = {  # category -> (message, remedy kind or None, advice); the error page shows advice when there is no remedy
    "invalid_url": ("That doesn't look like a web page link.", None, "Check the link and paste it again."),
    "no_video": ("No video was found on that page.", None, "Make sure the link opens the video's own page."),
    "browser_signin_failed": ("Couldn't use {browser}'s sign-in.", None,
                              "Open {browser}, sign in to the site, then try again."),
    "login_required": ("This video needs you to sign in, or is private.", None,
                       "Only public videos can be downloaded."),
    "forbidden": ("The site blocked this download.", "update_engine", "Update the engine, then try again."),
    "drm_protected": ("This video is copy-protected (DRM) and can't be downloaded.", None, "Watch it on the site."),
    "geo_blocked": ("This video isn't available in your country.", None, "Try another video."),
    "network": ("Couldn't reach the site.", "retry", "Check your internet connection and try again."),
    "engine_outdated": ("The download engine couldn't read this site; it may be out of date.", "update_engine",
                        "Update the engine, then try again."),
    "engine_missing": ("The download engine isn't installed yet.", "setup",
                       "Set up the engine (it needs an internet connection), then try again."),
    "ffmpeg_missing": ("ffmpeg is needed to merge or convert this format but isn't installed.", None,
                       "Install it with: sudo apt install ffmpeg"),
    "save_failed": ("Couldn't save to that folder.", None, "Choose a folder you can write to, with free space."),
    "no_audio": ("That file has no sound to convert.", None, "Choose a video or audio file with sound."),
    "unreadable_file": ("Couldn't read that file.", None, "It may be damaged, or in a format ffmpeg can't open."),
    "no_candidates": ("No video links found on this page.", None, "Paste a page that lists videos."),
    "no_surprise": (f"Couldn't find a video of {_MIN_MINUTES} minutes or more on this site "
                    f"after {SURPRISE_ATTEMPTS} tries.", None, "Try again, or paste a different page."),
    "no_more_candidates": (f"No more videos of {_MIN_MINUTES} minutes or more to try on this page.", None,
                           "Paste a different page."),
    "cancelled": ("Cancelled.", None, "Paste the link again to start over."),
    "engine_error": ("The download engine failed.", "update_engine", "Update the engine, then try again."),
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
        message, self.remedy, advice = MESSAGES[category]
        if category == "browser_signin_failed":
            message, advice = message.format(browser=name), advice.format(browser=name)
        self.message, self.advice = message, advice
        super().__init__(f"{self.message} {detail}".strip())

    def row_text(self):
        """What a download row shows: message, detail, advice."""
        return "\n".join(filter(None, (self.message, self.detail, self.advice)))

    def summary_text(self):
        """One-line failure summary for the entry page: message — detail, or message alone."""
        detail = " ".join(self.detail.split()) if self.detail else ""
        return f"{self.message} — {detail}" if detail else self.message


# Engine "ERROR:" line -> category, first match wins.
# ponytail: plain text matching on yt-dlp's messages; revisit if yt-dlp rewords them.
# The wording: unzip yt_dlp/<module>.py from engine_path() (a zipapp), not the system's yt_dlp (another version).
_SIGNALS = [
    # before login_required, which matches any line mentioning cookies; only checked when a browser was requested
    ("browser_signin_failed", r"cookies database|failed to load cookies|secretstorage|keyring|Local State|kwallet"),
    ("drm_protected", r"\bDRM\b"),
    ("geo_blocked", r"geo.?restrict|in your country|from your location"),
    ("login_required", r"sign in|log ?in|cookies|private video|members.only|HTTP Error 401|authenticat"
                       r"|not a bot|age.?restrict"),
    ("forbidden", r"HTTP Error 403"),
    ("save_failed", r"No space left|Permission denied|Read-only file system|Disk quota|unable to write"),
    ("network", r"Errno|timed out|getaddrinfo|Name or service|Network is unreachable|Connection (refused|reset)"
                r"|Failed to establish|Temporary failure|SSL"),
    ("no_video", r"HTTP Error 404|Unsupported URL|No video|no media|not a video"),
    ("engine_outdated", r"Unable to extract|report this issue|nsig|signature"),
]

_DETAIL_REASONS = (
    (r"not a bot", lambda line: "YouTube asked to confirm you're not a bot" if re.search(r"youtube", line, re.I)
     else "The site asked to confirm you're not a bot"),
    (r"private video", "This video is private"),
    (r"members.only|join this channel", "Members-only video"),
    (r"age.?restrict|confirm your age", "Age-restricted video"),
    (r"HTTP Error 403", "HTTP Error 403: Forbidden"),
    (r"HTTP Error 401", "HTTP Error 401: Unauthorized"),
)


def _clean_detail(line):
    for pattern, phrase in _DETAIL_REASONS:
        if re.search(pattern, line, re.I):
            return phrase(line) if callable(phrase) else phrase
    text = re.sub(r"\bUse\s+--cookies(?:-from-browser)?\b.*", "", line.strip(), flags=re.I)
    text = re.sub(r"--cookies(?:-from-browser)?(?:=\S+|\s+\S+)?", "", text, flags=re.I)
    text = re.sub(r"(?:https?://|www\.)\S+", "", text, flags=re.I)
    text = re.sub(r"\b(?:Cookie|Set-Cookie|Authorization):\s*[^;\n]*", "", text, flags=re.I)
    text = re.sub(r"\b(?:password|passwd|token|session|secret|cookie|sid|auth)=\S+", "", text, flags=re.I)
    text = re.sub(r"\S+:\S+@\S+", "", text)
    text = re.sub(r"^ERROR:\s*(?:\[[^\]]+\]\s*(?:[^\s:]+:\s+)?)?", "", text)
    text = " ".join(text.split()).strip(" .,:;-")
    return text[:120].rstrip() if text else ""


def _classify(line, browser=None):
    for category, pattern in _SIGNALS:
        if category == "browser_signin_failed" and not browser:
            continue  # only a Browser sign-in reads a browser; anonymous runs must not say browser failed
        if re.search(pattern, line, re.I):
            detail = _clean_detail(line) if category in ("login_required", "forbidden") else ""
            return AppError(category, detail, browser=browser)
    return AppError("engine_error", line.removeprefix("ERROR:").strip())


BROWSER_UA = ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")


@dataclass
class RequestContext:
    """What a page's own requests carry; the Engine and the shared fetch both send it."""
    referer: str | None = None
    user_agent: str | None = None
    cookie_jar: http.cookiejar.CookieJar | None = None
    browser: str | None = None  # Browser sign-in: the Engine reads this browser's cookies


class Response(NamedTuple):
    url: str  # after redirects
    content_type: str
    charset: str | None
    body: bytes


def fetch(url, context=None, *, byte_range=None, read=0, timeout=10):
    """GET url with the page's cookies, Referer and user agent; return its Response with the first `read` bytes.

    Raises OSError when the request fails.
    """
    headers = {"User-Agent": context.user_agent if context and context.user_agent else BROWSER_UA}
    if byte_range:
        headers["Range"] = f"bytes={byte_range}"
    if context and context.referer:
        headers["Referer"] = context.referer
    opener = (urllib.request.build_opener(urllib.request.HTTPCookieProcessor(context.cookie_jar))
              if context and context.cookie_jar is not None else urllib.request.build_opener())
    with opener.open(urllib.request.Request(url, headers=headers), timeout=timeout) as r:
        return Response(r.geturl(), (r.headers.get_content_type() or "").lower(),
                        r.headers.get_content_charset(), r.read(read) if read else b"")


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


RELEASES_LATEST = "https://github.com/yt-dlp/yt-dlp/releases/latest"  # redirects to .../releases/tag/<version>


class UpdateCheck(NamedTuple):
    answered: bool  # the server gave a usable answer, so this was the day's check
    newer: str | None  # the released version, when it is greater than the local Engine's


def newer_engine(url=RELEASES_LATEST):
    """Is a newer Engine released? Never raises: any failure is an unanswered check with nothing newer."""
    try:
        tag = re.search(r"/tag/(\d+(?:\.\d+)*)$", fetch(url).url)
        released = tag and tag[1]
    except OSError:
        released = None
    if not released:
        return UpdateCheck(False, None)
    try:
        local = subprocess.run([engine_path(), "--version"], capture_output=True, text=True, timeout=30).stdout
        # dotted numbers compare as numbers: 2026.9.30 < 2026.11.20, and 2026.11.20 < 2026.11.20.1
        newer = tuple(map(int, released.split("."))) > tuple(map(int, local.strip().split(".")))
    except (OSError, ValueError, subprocess.TimeoutExpired):
        newer = False
    return UpdateCheck(True, released if newer else None)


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


def kill_proc(proc, kill_pg=False, force=False):
    sig = signal.SIGKILL if force else signal.SIGTERM
    with contextlib.suppress(OSError):
        if kill_pg:
            os.killpg(proc.pid, sig)
        else:
            proc.kill() if force else proc.terminate()


def watch_cancel(proc, cancel, kill_pg=False):
    if not cancel:
        return

    def watch():
        while proc.poll() is None:
            if cancel.wait(0.1):
                kill_proc(proc, kill_pg=kill_pg)
                if kill_pg:
                    try:
                        proc.wait(timeout=1)
                    except subprocess.TimeoutExpired:
                        kill_proc(proc, kill_pg=True, force=True)
                return

    threading.Thread(target=watch, daemon=True).start()


def _run(args, cancel=None, on_line=None, context=None):
    """Run the Engine; return stdout. A failed run raises the matching AppError."""
    if not os.access(engine_path(), os.X_OK):
        raise AppError("engine_missing")
    if cancel and cancel.is_set():  # a cancelled worker thread must not start the Engine late
        raise AppError("cancelled")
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
        watch_cancel(proc, cancel)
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


PROBE_TIMEOUT = 15  # seconds a duration probe may take


def probe_duration(url, cancel=None, context=None):
    """Length in seconds of the media file at url, read with ffprobe; None when it can't be read.

    Sends the request context's Referer, User-Agent and cookies. Raises cancelled when cancel is set meanwhile.
    """
    if cancel and cancel.is_set():
        raise AppError("cancelled")
    headers = ""
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0"]
    if context:
        if context.referer:
            headers += f"Referer: {context.referer}\r\n"
        if context.cookie_jar is not None:
            req = urllib.request.Request(url)
            context.cookie_jar.add_cookie_header(req)
            if req.get_header("Cookie"):
                headers += f"Cookie: {req.get_header('Cookie')}\r\n"
        cmd += ["-user_agent", context.user_agent] if context.user_agent else []
    cmd += ["-headers", headers] if headers else []
    try:
        proc = subprocess.Popen([*cmd, url], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    except OSError:  # no ffprobe
        return None
    with proc:
        watch_cancel(proc, cancel)
        try:
            out, _ = proc.communicate(timeout=PROBE_TIMEOUT)
        except subprocess.TimeoutExpired:
            kill_proc(proc, force=True)
            out, _ = proc.communicate()
    if proc.returncode and cancel and cancel.is_set():
        raise AppError("cancelled")
    try:
        return (float(out.strip()) or None) if proc.returncode == 0 else None
    except ValueError:
        return None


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
