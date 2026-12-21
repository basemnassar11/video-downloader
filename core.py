"""Core: finds the Primary video behind a Page URL and downloads a Format of it.

No GTK here. The Engine (yt-dlp) runs as a subprocess.
"""
import contextlib
import itertools
import json
import os
import re
import shutil
import tempfile
import threading
import dataclasses
from dataclasses import dataclass, field
from urllib.parse import urlparse

import fallback
from formats import (Format as Format, curate, default_format as default_format, format_from_raw, has_codec,
                     has_sound as has_sound, normalize_containers, shown as shown)
from engine import (AppError as AppError, BROWSER_NAMES as BROWSER_NAMES, MESSAGES as MESSAGES,
                    SURPRISE_ATTEMPTS as SURPRISE_ATTEMPTS, SURPRISE_MIN_DURATION as SURPRISE_MIN_DURATION,
                    RequestContext, _run, UpdateCheck as UpdateCheck, newer_engine as newer_engine, probe_duration,
                    engine_path as engine_path, ensure_engine as ensure_engine, signin_browser as signin_browser,
                    update_engine as update_engine)

VERSION = "1.13.1"


def is_page_url(text):
    """Whether `text` looks like a web page link: http(s), no spaces, a dotted host or localhost."""
    url = text.strip()
    u = urlparse(url)
    host = u.hostname or ""
    return u.scheme in ("http", "https") and " " not in url and ("." in host or host == "localhost")


@dataclass
class PrimaryVideo:
    title: str
    page_url: str
    engine_url: str  # what the Engine is pointed at (the Page URL, or the Fallback scan's pick)
    duration: float | None = None
    thumbnail: str | None = None
    formats: list = field(default_factory=list)
    all_formats: list = field(default_factory=list)
    request_context: RequestContext | None = field(default=None, repr=False)

    @property
    def browser(self):
        return self.request_context.browser if self.request_context else None

    def with_browser(self, browser):
        """A copy of this PrimaryVideo whose request context uses browser (without mutating the original)."""
        ctx = dataclasses.replace(self.request_context, browser=browser) if self.request_context else RequestContext(
            browser=browser)
        return dataclasses.replace(self, request_context=ctx)


@dataclass
class Progress:
    percent: float | None = None
    speed: float | None = None  # bytes/s
    eta: int | None = None  # seconds
    phase: str = "downloading"  # "downloading" | "merging" | "converting"


_FALLBACK_CATEGORIES = ("no_video", "login_required", "forbidden", "engine_error")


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
    normalize_containers(raw, info, context, cancel)
    return PrimaryVideo(title=info.get("title") or url, page_url=url, engine_url=info.get("webpage_url") or url,
                        duration=info.get("duration"), thumbnail=info.get("thumbnail"),
                        formats=curate(raw), all_formats=[format_from_raw(f) for f in raw],
                        request_context=context)


def analyse(page_url, cancel=None, browser=None):
    """The Primary video behind page_url: the Engine's view of it, else the Fallback scan's.

    With browser set, only the Engine (never the Fallback scan) reads that browser's sign-in.
    A video the Engine couldn't time gets its duration probed from the media file; a failed probe leaves it unknown.

    When the Engine failed and the scan finds no video either, the Engine's own error is the one raised.
    """
    if not is_page_url(page_url):
        raise AppError("invalid_url")
    page_url = page_url.strip()
    original_error = None
    context = RequestContext(browser=browser) if browser else None
    try:
        video = _engine_analyse(page_url, cancel, context)
    except AppError as e:
        if e.category not in _FALLBACK_CATEGORIES:
            raise
        original_error, video = e, None
    if not video:
        try:
            video = fallback.scan(page_url, cancel, _engine_analyse)
        except AppError as e:
            if e.category == "no_video" and original_error is not None:
                raise original_error from None
            raise
    if video.duration is None:
        video.duration = probe_duration(video.engine_url, cancel, video.request_context)
    return video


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
    engine_title = "%(title)s"
    t = title.replace("\0", "").strip()
    if t.lower().startswith(("http://", "https://")):
        return engine_title
    t = re.sub(r"^[.\s]+", "", t.replace("/", "-"))  # leading dots and the whitespace between them
    t = t.encode()[:150].decode("utf-8", "ignore").rstrip()
    return t.replace("%", "%%") or engine_title


def download(video, fmt, folder, on_progress, cancel, tmp=None):
    """Save fmt of video into folder. tmp: the folder a failed attempt left, to continue from. A failure other than
    a cancel leaves that folder in place and names it in the error's partial_dir."""
    if not tmp:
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
        if ("+" in fmt.id or fmt.convert) and not shutil.which("ffmpeg"):
            raise AppError("ffmpeg_missing")
        _run([*extra, "-f", fmt.id, "-P", tmp, "-o", out_tmpl,
              "--newline", "--progress", "--progress-template", _PROGRESS, "--progress-template", _POSTPROCESS_TEMPLATE,
              "--print", "after_move:VDLFILE %(filepath)s", video.engine_url],
             cancel, line, context=video.request_context)
        try:
            path = _claim(saved[-1], folder)
        except OSError as e:  # only claiming the name and moving the file is a save problem
            raise AppError("save_failed", str(e)) from e
    except Exception as e:
        if isinstance(e, AppError) and e.category == "cancelled":
            shutil.rmtree(tmp, ignore_errors=True)
        else:
            e.partial_dir = tmp
        raise
    shutil.rmtree(tmp, ignore_errors=True)
    return path
