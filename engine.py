"""Engine: everything that touches the yt-dlp subprocess.

Runs it (with cancel watching and process killing), turns its errors into categories, installs and updates it.
No GTK here.
"""
import contextlib
import os
import re
import signal
import subprocess
import tempfile
import threading
import urllib.request

SURPRISE_ATTEMPTS = 5  # tries per Surprise search; discovery.ATTEMPTS and the no_surprise message share it
SURPRISE_MIN_DURATION = 600  # seconds; a Surprise pick is never shorter, and an unknown length counts as too short
_MIN_MINUTES = SURPRISE_MIN_DURATION // 60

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
    "no_candidates": ("No video links found on this page.", "Paste a page that lists videos."),
    "no_surprise": (f"Couldn't find a video of {_MIN_MINUTES} minutes or more on this site "
                    f"after {SURPRISE_ATTEMPTS} tries.", "Try again, or paste a different page."),
    "no_more_candidates": (f"No more videos of {_MIN_MINUTES} minutes or more to try on this page.",
                           "Paste a different page."),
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
# The wording: unzip yt_dlp/<module>.py from engine_path() (a zipapp), not the system's yt_dlp (another version).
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
