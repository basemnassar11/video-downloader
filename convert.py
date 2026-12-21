"""Local conversion: turn a video or audio file on this device into an MP3 or M4A in the Save folder.

Drives ffprobe and ffmpeg. No GTK here. The source is only ever read.
"""
import json
import os
import shutil
import subprocess
import tempfile
import threading

from core import AppError, Progress, _claim
from engine import watch_cancel


def _last_line(text):
    return (text.strip().splitlines() or [""])[-1]


def probe(path, cancel=None):
    """(duration in seconds or None, codec of the first audio stream) of the file at path.

    Raises no_audio, unreadable_file (detail: ffprobe's last stderr line), ffmpeg_missing, or cancelled.
    """
    cmd = ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name:format=duration",
           "-of", "json", os.path.abspath(path)]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except OSError as e:  # no ffprobe
        raise AppError("ffmpeg_missing") from e
    with proc:
        watch_cancel(proc, cancel)
        out, err = proc.communicate()
    if proc.returncode and cancel and cancel.is_set():
        raise AppError("cancelled")
    try:
        if proc.returncode:
            raise ValueError
        info = json.loads(out)
        streams = info["streams"]
    except (ValueError, KeyError):
        raise AppError("unreadable_file", _last_line(err)) from None
    if not streams:
        raise AppError("no_audio")
    try:
        duration = float(info.get("format", {}).get("duration")) or None
    except (TypeError, ValueError):
        duration = None
    return duration, streams[0].get("codec_name")


def _encoding(ext, source_codec):
    """ffmpeg's audio options for ext: M4A copies AAC sound unchanged and encodes anything else as AAC."""
    if ext == "mp3":
        return ["-c:a", "libmp3lame", "-q:a", "2"]  # VBR, high quality
    if ext == "m4a":
        return ["-c:a", "copy"] if source_codec == "aac" else ["-c:a", "aac", "-b:a", "192k"]
    raise ValueError(f"can't convert to {ext}")


def _encode(src, out, duration, encoding, on_progress, cancel):
    """Run ffmpeg from src to out, reporting Progress; the first audio stream only, no video."""
    cmd = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-i", src, "-vn", "-map", "0:a:0", *encoding,
           "-progress", "pipe:1", "-nostats", out]
    try:
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    except OSError as e:  # no ffmpeg
        raise AppError("ffmpeg_missing") from e
    on_progress(Progress(percent=0 if duration else None, phase="converting"))
    best, err = 0.0, []
    with proc:
        reader = threading.Thread(target=lambda: err.extend(proc.stderr), daemon=True)
        reader.start()
        watch_cancel(proc, cancel)
        for line in proc.stdout:
            key, _, value = line.strip().partition("=")
            if key == "out_time_us" and duration and value.lstrip("-").isdigit():
                best = max(best, min(100.0, int(value) / 1e6 * 100 / duration))  # never backwards, never past 100
                on_progress(Progress(percent=best, phase="converting"))
        code = proc.wait()
        reader.join()
    if code and cancel.is_set():
        raise AppError("cancelled")
    if code:
        raise AppError("unreadable_file", _last_line("".join(err)))
    if duration:
        on_progress(Progress(percent=100, phase="converting"))


def to_audio(path, ext, folder, on_progress, cancel):
    """Convert the file at path to ext ("mp3" or "m4a") in folder; return the saved path.

    The name is "name.ext", or "name (2).ext" if that is taken.

    on_progress gets Core's Progress, phase converting. A conversion keeps no partial file: the temp folder it works
    in goes away on success, failure and cancel. Raises cancelled, no_audio, unreadable_file, ffmpeg_missing,
    save_failed.
    """
    if cancel.is_set():
        raise AppError("cancelled")
    src = os.path.abspath(path)  # an absolute path can't be read as an option, whatever the name starts with
    folder = os.path.abspath(folder)
    on_progress(Progress(percent=0, phase="converting"))  # a Retry starts again from 0%
    duration, codec = probe(src, cancel)
    try:
        tmp = tempfile.mkdtemp(prefix=".vdl-", dir=folder)
    except OSError as e:
        raise AppError("save_failed", str(e)) from e
    try:
        out = os.path.join(tmp, os.path.splitext(os.path.basename(src))[0] + "." + ext)
        try:
            _encode(src, out, duration, _encoding(ext, codec), on_progress, cancel)
        except AppError as e:  # a full disk, or a Save folder gone mid-run, is the save failing, not the file
            if e.category == "unreadable_file" and ("No space left" in e.detail or not os.path.isdir(tmp)):
                raise AppError("save_failed", e.detail) from None
            raise
        try:
            return _claim(out, folder)
        except OSError as e:
            raise AppError("save_failed", str(e)) from e
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
