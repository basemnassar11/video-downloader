"""Format curation and opaque container normalization for Core."""
from dataclasses import dataclass

from engine import AppError, fetch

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


def has_codec(codec):
    return codec != "none"  # None = unknown, assume present (direct files from the generic extractor)


def _quality(height):
    return {4320: "8K", 2160: "4K"}.get(height, f"{height}p") if height else "Source"


def _size(f):
    exact = f.get("filesize")
    return (exact, False) if exact else (f.get("filesize_approx"), bool(f.get("filesize_approx")))


def format_from_raw(f, kind=None):
    size, est = _size(f)
    video, audio = has_codec(f.get("vcodec")), has_codec(f.get("acodec"))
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
    f = format_from_raw(v, "video-only-paired")
    f.id, f.container, f.acodec = f"{v['format_id']}+{a['format_id']}", container, a.get("acodec")
    f.bitrate = (v.get("tbr") or 0) + (a.get("tbr") or 0) or None
    f.size, f.size_estimated = (vs + as_, ve or ae) if vs and as_ else (None, False)
    return f


def curate(raw):
    """One row per height (best stream, MP4/H.264 on ties, paired with audio), then Audio-only rows."""
    audios = sorted((f for f in raw if not has_codec(f.get("vcodec"))),
                    key=lambda f: f.get("abr") or f.get("tbr") or 0, reverse=True)
    best = {}
    for f in raw:
        if has_codec(f.get("vcodec")):
            key = (f.get("fps") or 0, f.get("ext") == "mp4" and (f.get("vcodec") or "avc").startswith(("avc", "h264")),
                   f.get("tbr") or 0)
            h = f.get("height") or 0
            if h not in best or key > best[h][0]:
                best[h] = (key, f)
    rows = []
    for h in sorted(best, reverse=True):
        v = best[h][1]
        if has_codec(v.get("acodec")) or not audios:
            rows.append(format_from_raw(v))
        else:  # same-container audio first, so the merge needs no re-encode
            mate = {"mp4": ("m4a", "mp4"), "webm": ("webm",)}.get(v.get("ext"), ())
            rows.append(_pair(v, next((a for a in audios if a.get("ext") in mate), audios[0])))
    source = audios[0] if audios else (best[max(best)][1] if best else None)
    if audios:
        rows.append(format_from_raw(audios[0]))
    if source:
        for ext in ("mp3", "m4a"):
            f = format_from_raw(source, "audio-only")
            f.container, f.convert, f.quality, f.vcodec = ext, ext, "Audio", None
            f.size, f.size_estimated, f.normalized = None, False, False
            rows.append(f)
    return rows


def default_format(formats):
    """The Format to pre-select: 720p, else the closest height below, else the lowest height."""
    heights = [f for f in formats if f.kind != "audio-only" and f.height]
    if not heights:
        return formats[0] if formats else None
    below = [f for f in heights if f.height <= 720]
    return max(below, key=lambda f: f.height) if below else min(heights, key=lambda f: f.height)


def shown(video, show_all, audio_only):
    """The Formats the details page lists and the one it pre-selects: today's rules, or the Audio-only formats."""
    formats = video.formats
    if show_all:
        listed = {f.id for f in formats}
        formats = formats + [f for f in video.all_formats if f.id not in listed]
    if audio_only:
        formats = [f for f in formats if f.kind == "audio-only"]
        return formats, next((f for f in formats if f.convert == "mp3"), formats[0] if formats else None)
    return formats, default_format(video.formats or formats)


def has_sound(video):
    """False only when every Format the Engine reported is video-only; an unknown codec counts as sound."""
    return not video.all_formats or any(f.kind != "video-only" for f in video.all_formats)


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
    try:
        r = fetch(media_url, context, byte_range="0-4095", read=4096)
    except OSError:
        return None
    return _MIME_CONTAINERS.get(r.content_type) or _sniff_container(r.body)


def normalize_containers(raw, info, context, cancel):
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
