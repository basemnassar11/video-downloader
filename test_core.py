"""Core tests: real Engine against a local http.server, fixtures made by ffmpeg.

Run: python3 -m unittest
"""
import contextlib
import functools
import glob
import http.server
import json
import os
import shutil
import subprocess
import tempfile
import threading
import time
import unittest

TMP = tempfile.mkdtemp(prefix="vdl-test-")
DATA = os.path.join(TMP, "data")
WWW = os.path.join(TMP, "www")
os.environ["VDL_DATA_DIR"] = DATA

import core  # noqa: E402  (after VDL_DATA_DIR is set)

PAGES = {
    "video.html": '<title>Plain video</title><video width="320" height="240" controls>'
                  '<source src="clip.mp4" type="video/mp4"></video>',
    "link.html": '<title>Link page</title><p>Get it <a href="clip.mp4">here</a></p>',
    "hls.html": '<title>Stream page</title><script>var src = "hls/i.m3u8";</script>',
    "two.html": '<title>Two videos</title><video src="https://doubleclick.net/ad.mp4"></video>'
                '<video src="clip.mp4"></video>',
    "player.html": '<title>Player page</title><video src="other.mp4"></video>'
                   '<video id="player_el" controls poster="//img.example.test/poster.webp" src="clip.mp4"></video>',
    "player_vid.html": '<title>Player vid</title><video src="other.mp4"></video>'
                       '<video controls poster="thumbs/p.webp" src="clip.vid"></video>',
    "bare_vid.html": '<title>Bare vid</title><p><a href="clip.vid">file</a></p>',
    "opaque_direct.html": '<title>Opaque direct</title>'
                          '<video id="player_el" controls src="/opaque/octet_mp4.vid"></video>',
    "opaque_mp4_ct.html": '<title>Opaque mp4 ct</title>'
                          '<video id="player_el" controls src="/opaque/mp4_ct.vid"></video>',
    "none.html": "<title>Nothing</title><p>No media here</p>",
    "decoy_thumb.html": '<title>Decoy thumb</title><a href="vidthumb.mp4">thumb</a>'
                        '<a href="preview/clip.mp4">preview</a>',
    "hover_thumb.html": '<title>Hover thumb</title><video src="https://doubleclick.net/ad.mp4"></video>'
                        '<video loop muted preload="none" src="vidthumb.mp4" style="display:none"></video>',
    "player_thumb.html": '<title>Player thumb</title><video src="https://doubleclick.net/ad.mp4"></video>'
                         '<video controls src="vidthumb.mp4"></video>',
    "js_player.html": '<title>JS Player</title><a href="vidthumb.mp4">thumb</a>'
                      '<video id="player_el" controls src="" poster="//img.example.test/js-poster.webp"></video>'
                      '<script>document.title = "(1) New Message!";'
                      'document.getElementById("player_el").src = "/opaque/octet_mp4.vid";</script>',
    "js_redirect.html": '<title>JS Redirect</title>'
                        '<video id="player_el" controls src=""></video>'
                        '<script>document.getElementById("player_el").src = "/redirect-vid";</script>',
    "slow.html": '<title>Slow video</title><video src="slow/big.mp4"></video>',
}


class Handler(http.server.SimpleHTTPRequestHandler):
    flaky_hits = 0
    cancel_on_fallback = None
    cancel_hits = 0
    cancel_on_render = None
    render_hits = 0

    def log_message(self, *a):
        pass

    def _send(self, body, content_type, extra_headers=()):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        for k, v in extra_headers:
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        with contextlib.suppress(OSError):
            self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/forbidden"):
            return self.send_error(403)
        if self.path == "/flaky-403/page.html":
            Handler.flaky_hits += 1
            if Handler.flaky_hits == 1:
                return self.send_error(403)
            body = b'<html><body><title>Recovered</title><video controls src="/clip.mp4"></video></body></html>'
            return self._send(body, "text/html; charset=utf-8")
        if self.path == "/cancel-fallback.html":
            Handler.cancel_hits += 1
            if Handler.cancel_hits >= 2 and Handler.cancel_on_fallback is not None:
                Handler.cancel_on_fallback.set()
            body = b'<html><body><title>Cancel fallback</title><a href="/clip.mp4">clip</a></body></html>'
            return self._send(body, "text/html; charset=utf-8")
        if self.path == "/cancel-render.html":
            Handler.render_hits += 1
            if Handler.render_hits >= 3 and Handler.cancel_on_render is not None:
                Handler.cancel_on_render.set()
                time.sleep(2.0)
            body = b'<html><body><title>Cancel render</title><video controls src=""></video></body></html>'
            return self._send(body, "text/html; charset=utf-8")
        if self.path == "/guarded/page.html":
            body = (b'<html><body><title>Guarded video</title>'
                    b'<video src="https://doubleclick.net/ad.mp4"></video>'
                    b'<video controls src="/guarded/stream.vid"></video></body></html>')
            return self._send(body, "text/html; charset=utf-8", [("Set-Cookie", "vdl_tok=secret123; Path=/")])
        if self.path == "/guarded/stream.vid":
            cookie = self.headers.get("Cookie") or ""
            referer = self.headers.get("Referer") or ""
            ua = self.headers.get("User-Agent") or ""
            if ("vdl_tok=secret123" not in cookie or not referer.endswith("/guarded/page.html")
                    or "Mozilla/5.0" not in ua):
                return self.send_error(403)
            with open(os.path.join(WWW, "clip.mp4"), "rb") as f:
                return self._send(f.read(), "video/mp4")
        if self.path == "/opaque/mp4_ct.vid":
            with open(os.path.join(WWW, "clip.mp4"), "rb") as f:
                return self._send(f.read(), "video/mp4")
        if self.path == "/redirect-vid":
            if "Range" not in self.headers:
                return self.send_error(403)
            self.send_response(302)
            self.send_header("Location", "/opaque/mp4_ct.vid")
            self.end_headers()
            return
        if self.path in ("/opaque/octet_mp4.vid", "/opaque/unknown.vid"):
            if self.path == "/opaque/octet_mp4.vid":
                with open(os.path.join(WWW, "clip.mp4"), "rb") as f:
                    data = f.read()
            else:
                data = b"\x00\x01\x02\x03" * 1024
            return self._send(data, "application/octet-stream")
        if self.path.startswith("/slow/"):  # throttled so a download is in flight
            target = os.path.join(WWW, self.path[len("/slow/"):])
            if not os.path.exists(target) and self.path == "/slow/big.mp4":
                ff("-f", "lavfi", "-i", "testsrc=duration=20:size=640x480:rate=25",
                   "-c:v", "libx264", "-b:v", "2M", "big.mp4")
            with open(target, "rb") as f:
                data = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "video/mp4")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            try:
                for i in range(0, len(data), 16384):
                    self.wfile.write(data[i:i + 16384])
                    time.sleep(0.05)
            except OSError:
                pass
            return
        super().do_GET()


def ff(*args):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True, cwd=WWW)


def setUpModule():
    global BASE, server
    os.makedirs(os.path.join(WWW, "dash"))
    os.makedirs(os.path.join(WWW, "hls"))
    os.makedirs(DATA)
    os.symlink(shutil.which("yt-dlp"), os.path.join(DATA, "yt-dlp"))  # stands in for the private Engine
    shutil.copy(shutil.which("yt-dlp"), os.path.join(WWW, "engine-release"))
    ff("-f", "lavfi", "-i", "testsrc=duration=2:size=320x240:rate=25", "-f", "lavfi", "-i", "sine=duration=2",
       "-c:v", "libx264", "-c:a", "aac", "-shortest", "clip.mp4")
    ff("-i", "clip.mp4", "-map", "0:v", "-map", "0:a", "-c", "copy", "-f", "dash", "dash/m.mpd")
    ff("-i", "clip.mp4", "-c", "copy", "-f", "hls", "-hls_time", "1", "hls/i.m3u8")
    shutil.copy(os.path.join(WWW, "clip.mp4"), os.path.join(WWW, "other.mp4"))
    shutil.copy(os.path.join(WWW, "clip.mp4"), os.path.join(WWW, "clip.vid"))
    shutil.copy(os.path.join(WWW, "clip.mp4"), os.path.join(WWW, "vidthumb.mp4"))
    os.makedirs(os.path.join(WWW, "preview"))
    shutil.copy(os.path.join(WWW, "clip.mp4"), os.path.join(WWW, "preview", "clip.mp4"))
    for name, body in PAGES.items():
        with open(os.path.join(WWW, name), "w") as f:
            f.write(f"<html><body>{body}</body></html>")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Handler, directory=WWW))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    BASE = f"http://127.0.0.1:{server.server_port}/"


def tearDownModule():
    server.shutdown()
    server.server_close()
    shutil.rmtree(TMP, ignore_errors=True)


@contextlib.contextmanager
def fake_engine(stdout="", stderr="", code=1):
    """Swap the Engine for a script that prints a recorded output."""
    d = tempfile.mkdtemp(dir=TMP)
    for name, text in (("out", stdout), ("err", stderr)):
        with open(os.path.join(d, name), "w") as f:
            f.write(text)
    script = os.path.join(d, "yt-dlp")
    with open(script, "w") as f:
        f.write(f"#!/bin/sh\ncat '{d}/out'\ncat '{d}/err' >&2\nexit {code}\n")
    os.chmod(script, 0o755)
    os.environ["VDL_DATA_DIR"] = d
    try:
        yield
    finally:
        os.environ["VDL_DATA_DIR"] = DATA


class Architecture(unittest.TestCase):
    def test_core_imports_no_gtk(self):
        probe = "import sys; sys.path.insert(0, '.'); import core; assert 'gi' not in sys.modules"
        r = subprocess.run(["python3", "-I", "-c", probe],
                           cwd=os.path.dirname(os.path.abspath(__file__)), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


class EnsureEngine(unittest.TestCase):
    def setUp(self):
        os.environ["VDL_DATA_DIR"] = os.path.join(tempfile.mkdtemp(dir=TMP), "fresh")

    def tearDown(self):
        os.environ["VDL_DATA_DIR"] = DATA

    def test_fetches_the_engine_then_analysis_works(self):
        seen = []
        core.ensure_engine(seen.append, url=BASE + "engine-release")
        self.assertEqual(seen[-1], 100)
        self.assertGreaterEqual(len(core.analyse(BASE + "video.html").formats), 1)

    def test_present_engine_is_not_fetched_again(self):
        core.ensure_engine(lambda p: None, url=BASE + "engine-release")
        core.ensure_engine(lambda p: None, url="http://127.0.0.1:1/unreachable")

    def test_failed_fetch_is_engine_missing_and_leaves_no_engine(self):
        with self.assertRaises(core.AppError) as cm:
            core.ensure_engine(lambda p: None, url="http://127.0.0.1:1/unreachable")
        self.assertEqual(cm.exception.category, "engine_missing")
        with self.assertRaises(core.AppError) as cm:
            core.analyse(BASE + "video.html")
        self.assertEqual(cm.exception.category, "engine_missing")


class Analyse(unittest.TestCase):
    def test_plain_video_page_gives_primary_video_with_formats(self):
        v = core.analyse(BASE + "video.html")
        self.assertIn("Plain video", v.title)
        self.assertGreaterEqual(len(v.formats), 1)
        self.assertFalse(v.from_fallback)


# Trimmed from a real multi-format site's info dump.
RECORDED = {
    "title": "Recorded talk", "duration": 212, "thumbnail": "https://i.example.com/t.jpg",
    "webpage_url": "https://example.com/watch?v=abc123",
    "formats": [
        {"format_id": "sb0", "ext": "mhtml", "vcodec": "none", "acodec": "none", "format_note": "storyboard"},
        {"format_id": "18", "ext": "mp4", "vcodec": "avc1.42001E", "acodec": "mp4a.40.2", "width": 640,
         "height": 360, "fps": 30, "tbr": 500, "filesize": 10_000_000},
        {"format_id": "140", "ext": "m4a", "vcodec": "none", "acodec": "mp4a.40.2", "abr": 129, "tbr": 129,
         "filesize": 3_000_000},
        {"format_id": "251", "ext": "webm", "vcodec": "none", "acodec": "opus", "abr": 135, "tbr": 135,
         "filesize_approx": 3_200_000},
        {"format_id": "136", "ext": "mp4", "vcodec": "avc1.4d401f", "acodec": "none", "width": 1280,
         "height": 720, "fps": 30, "tbr": 1500, "filesize": 40_000_000},
        {"format_id": "247", "ext": "webm", "vcodec": "vp9", "acodec": "none", "width": 1280, "height": 720,
         "fps": 30, "tbr": 1600, "filesize": 38_000_000},
        {"format_id": "313", "ext": "webm", "vcodec": "vp9", "acodec": "none", "width": 3840, "height": 2160,
         "fps": 60, "tbr": 18000},
    ],
}


class Formats(unittest.TestCase):
    def analyse_recorded(self):
        with fake_engine(stdout=json.dumps(RECORDED), code=0):
            return core.analyse("https://example.com/watch?v=abc123")

    def test_details_come_through(self):
        v = self.analyse_recorded()
        self.assertEqual((v.title, v.duration, v.thumbnail), ("Recorded talk", 212, "https://i.example.com/t.jpg"))

    def test_curated_list_has_one_row_per_resolution_best_first_then_audio(self):
        v = self.analyse_recorded()
        rows = [(f.quality, f.kind, f.id, f.container) for f in v.formats]
        self.assertEqual(rows, [
            ("4K", "video-only-paired", "313+251", "webm"),
            ("720p", "video-only-paired", "136+140", "mp4"),  # tie with VP9 goes to MP4/H.264
            ("360p", "video+audio", "18", "mp4"),
            ("Audio", "audio-only", "251", "webm"),
            ("Audio", "audio-only", "251", "mp3"),
            ("Audio", "audio-only", "251", "m4a"),
        ])

    def test_paired_sizes_are_summed_and_unknown_stays_unknown(self):
        f = {f.id: f for f in self.analyse_recorded().formats}
        self.assertEqual((f["136+140"].size, f["136+140"].size_estimated), (43_000_000, False))
        self.assertIsNone(f["313+251"].size)
        self.assertEqual((f["18"].size, f["18"].size_estimated), (10_000_000, False))
        self.assertEqual(f["136+140"].acodec, "mp4a.40.2")

    def test_estimated_sizes_are_marked(self):
        audio = next(f for f in self.analyse_recorded().formats if f.kind == "audio-only")
        self.assertEqual((audio.size, audio.size_estimated), (3_200_000, True))

    def test_all_formats_lists_every_raw_format(self):
        ids = [f.id for f in self.analyse_recorded().all_formats]
        self.assertEqual(sorted(ids), sorted(f["format_id"] for f in RECORDED["formats"] if f["format_id"] != "sb0"))

    def test_separate_streams_are_paired_with_audio(self):
        v = core.analyse(BASE + "dash/m.mpd")
        kinds = [f.kind for f in v.formats]
        self.assertEqual(kinds[0], "video-only-paired")
        self.assertIn("audio-only", kinds)
        self.assertEqual({f.convert for f in v.formats if f.kind == "audio-only"}, {None, "mp3", "m4a"})


def streams(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.split()
    return sorted(set(out))


class Errors(unittest.TestCase):
    def assertCategory(self, category, fn, *args):
        with self.assertRaises(core.AppError) as cm:
            fn(*args)
        self.assertEqual(cm.exception.category, category)
        self.assertTrue(cm.exception.message and cm.exception.action)
        return cm.exception

    def test_malformed_url_is_invalid_without_touching_the_engine(self):
        with fake_engine(stderr="ERROR: should never run"):
            for url in ("not a url", "ftp://example.com/x", "http://", "hello"):
                self.assertCategory("invalid_url", core.analyse, url)

    def test_missing_page_is_no_video(self):
        self.assertCategory("no_video", core.analyse, BASE + "missing.html")

    def test_unreachable_host_is_network(self):
        self.assertCategory("network", core.analyse, "http://127.0.0.1:1/page")

    def test_forbidden_page_is_login_required(self):
        self.assertCategory("login_required", core.analyse, BASE + "forbidden/page")

    def test_recorded_engine_errors_map_to_categories(self):
        cases = {
            "drm_protected": "ERROR: [example] abc123: This video is DRM protected",
            "geo_blocked": "ERROR: [example] abc123: The uploader has not made this video available in your country",
            "engine_outdated": "ERROR: [example] abc123: Unable to extract title; please report this issue on "
                               " https://github.com/yt-dlp/yt-dlp/issues?q= . Confirm you are on the latest version",
            "login_required": "ERROR: [example] abc123: Sign in to confirm your age. This video may be inappropriate",
            "save_failed": "ERROR: unable to write data: [Errno 28] No space left on device",
        }
        for category, text in cases.items():
            with self.subTest(category), fake_engine(stderr="WARNING: noise\n" + text + "\n"):
                self.assertCategory(category, core.analyse, BASE + "none.html")

    def test_unknown_engine_failure_shows_its_last_error_line(self):
        with fake_engine(stderr="ERROR: something odd happened\n"):
            e = self.assertCategory("engine_error", core.analyse, BASE + "none.html")
        self.assertIn("something odd happened", e.detail)

    def test_no_engine_is_engine_missing(self):
        d = tempfile.mkdtemp(dir=TMP)
        os.environ["VDL_DATA_DIR"] = d
        try:
            self.assertCategory("engine_missing", core.analyse, BASE + "video.html")
        finally:
            os.environ["VDL_DATA_DIR"] = DATA

    def test_paired_format_without_ffmpeg_is_ffmpeg_missing(self):
        v = core.analyse(BASE + "dash/m.mpd")
        paired = next(f for f in v.formats if f.kind == "video-only-paired")
        old = os.environ["PATH"]
        os.environ["PATH"] = TMP
        try:
            self.assertCategory("ffmpeg_missing", core.download, v, paired, tempfile.mkdtemp(dir=TMP),
                                lambda p: None, threading.Event())
        finally:
            os.environ["PATH"] = old

    def test_unwritable_folder_is_save_failed(self):
        v = core.analyse(BASE + "video.html")
        folder = tempfile.mkdtemp(dir=TMP)
        os.chmod(folder, 0o500)
        self.assertCategory("save_failed", core.download, v, v.formats[0], folder, lambda p: None, threading.Event())


class FallbackScan(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(dir=TMP)

    def assertFoundAndDownloads(self, page, title):
        v = core.analyse(BASE + page)
        self.assertTrue(v.from_fallback)
        self.assertEqual(v.title, title)
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertIn("video", streams(path))
        return v

    def test_direct_mp4_link(self):
        self.assertFoundAndDownloads("link.html", "Link page")

    def test_m3u8_link_in_a_script(self):
        self.assertFoundAndDownloads("hls.html", "Stream page")

    def test_ad_video_is_skipped_for_the_real_one(self):
        v = self.assertFoundAndDownloads("two.html", "Two videos")
        self.assertEqual(v.engine_url, BASE + "clip.mp4")

    def test_player_video_outranks_bare_video_and_sets_protocol_relative_poster(self):
        v = self.assertFoundAndDownloads("player.html", "Player page")
        self.assertEqual(v.engine_url, BASE + "clip.mp4")
        self.assertEqual(v.thumbnail, "http://img.example.test/poster.webp")

    def test_video_tag_accepts_vid_with_relative_poster_while_bare_vid_link_is_ignored(self):
        v = self.assertFoundAndDownloads("player_vid.html", "Player vid")
        self.assertEqual(v.engine_url, BASE + "clip.vid")
        self.assertEqual(v.thumbnail, BASE + "thumbs/p.webp")
        with self.assertRaises(core.AppError) as cm:
            core.analyse(BASE + "bare_vid.html")
        self.assertEqual(cm.exception.category, "no_video")

    def test_page_without_video_is_no_video(self):
        with self.assertRaises(core.AppError) as cm:
            core.analyse(BASE + "none.html")
        self.assertEqual(cm.exception.category, "no_video")

    def test_bare_preview_and_thumb_links_are_ignored_while_explicit_video_tag_works(self):
        for page in ("decoy_thumb.html", "hover_thumb.html"):
            with self.subTest(page):
                with self.assertRaises(core.AppError) as cm:
                    core.analyse(BASE + page)
                self.assertEqual(cm.exception.category, "no_video")
        v = self.assertFoundAndDownloads("player_thumb.html", "Player thumb")
        self.assertEqual(v.engine_url, BASE + "vidthumb.mp4")

    def test_cookie_and_referer_protected_video_downloads_cleanly(self):
        v = self.assertFoundAndDownloads("guarded/page.html", "Guarded video")
        self.assertEqual(v.engine_url, BASE + "guarded/stream.vid")
        self.assertEqual(glob.glob(os.path.join(tempfile.gettempdir(), ".vdl-cookies-*")), [])
        self.assertEqual(glob.glob(os.path.join(self.folder, ".vdl-cookies-*")), [])

    def test_engine_403_falls_back_when_scan_finds_video(self):
        Handler.flaky_hits = 0
        v = self.assertFoundAndDownloads("flaky-403/page.html", "Recovered")
        self.assertEqual(v.engine_url, BASE + "clip.mp4")

    def test_cancel_during_fallback_scan_raises_cancelled(self):
        cancel = threading.Event()
        Handler.cancel_hits = 0
        Handler.cancel_on_fallback = cancel
        try:
            with self.assertRaises(core.AppError) as cm:
                core.analyse(BASE + "cancel-fallback.html", cancel=cancel)
            self.assertEqual(cm.exception.category, "cancelled")
            self.assertGreaterEqual(Handler.cancel_hits, 2)
        finally:
            Handler.cancel_on_fallback = None


HAS_CHROMIUM = any(shutil.which(b) for b in ("google-chrome", "chromium", "chromium-browser", "brave-browser"))


class RenderedFallback(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(dir=TMP)

    @unittest.skipUnless(HAS_CHROMIUM, "no Chromium-family browser installed")
    def test_js_populated_empty_player_downloads_normalized_mp4_with_poster_and_cleans_profile(self):
        v = core.analyse(BASE + "js_player.html")
        self.assertTrue(v.from_fallback)
        self.assertEqual(v.title, "JS Player")
        self.assertEqual(v.engine_url, BASE + "opaque/octet_mp4.vid")
        self.assertEqual(v.thumbnail, "http://img.example.test/js-poster.webp")
        self.assertEqual(v.formats[0].container, "mp4")
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertTrue(path.endswith(".mp4"), path)
        self.assertIn("video", streams(path))
        mp3 = next(f for f in v.formats if f.convert == "mp3")
        mp3_path = core.download(v, mp3, self.folder, lambda p: None, threading.Event())
        self.assertTrue(mp3_path.endswith(".mp3"), mp3_path)
        self.assertEqual(streams(mp3_path), ["audio"])
        self.assertEqual(glob.glob(os.path.join(tempfile.gettempdir(), ".vdl-browser-*")), [])

    @unittest.skipUnless(HAS_CHROMIUM, "no Chromium-family browser installed")
    def test_js_populated_redirect_candidate_resolves_final_media_url(self):
        v = core.analyse(BASE + "js_redirect.html")
        self.assertTrue(v.from_fallback)
        self.assertEqual(v.title, "JS Redirect")
        self.assertEqual(v.engine_url, BASE + "opaque/mp4_ct.vid")
        self.assertEqual(v.formats[0].container, "mp4")

    def test_disabled_browser_degrades_gracefully_to_no_video(self):
        old = os.environ.get("VDL_BROWSER")
        os.environ["VDL_BROWSER"] = ""
        try:
            with self.assertRaises(core.AppError) as cm:
                core.analyse(BASE + "js_player.html")
            self.assertEqual(cm.exception.category, "no_video")
        finally:
            if old is None:
                os.environ.pop("VDL_BROWSER", None)
            else:
                os.environ["VDL_BROWSER"] = old

    @unittest.skipUnless(HAS_CHROMIUM, "no Chromium-family browser installed")
    def test_cancel_during_rendered_fallback_raises_cancelled(self):
        cancel = threading.Event()
        Handler.render_hits = 0
        Handler.cancel_on_render = cancel
        try:
            with self.assertRaises(core.AppError) as cm:
                core.analyse(BASE + "cancel-render.html", cancel=cancel)
            self.assertEqual(cm.exception.category, "cancelled")
            self.assertGreaterEqual(Handler.render_hits, 3)
            self.assertEqual(glob.glob(os.path.join(tempfile.gettempdir(), ".vdl-browser-*")), [])
        finally:
            Handler.cancel_on_render = None


class OpaqueContainer(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(dir=TMP)

    def test_direct_engine_vid_with_mp4_content_type_normalizes_to_mp4(self):
        v = core.analyse(BASE + "opaque_mp4_ct.html")
        self.assertFalse(v.from_fallback)
        self.assertEqual(v.formats[0].container, "mp4")
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertTrue(path.endswith(".mp4"), path)
        self.assertIn("video", streams(path))

    def test_direct_engine_vid_with_octet_stream_normalizes_to_mp4(self):
        v = core.analyse(BASE + "opaque_direct.html")
        self.assertFalse(v.from_fallback)
        self.assertEqual(v.formats[0].container, "mp4")
        self.assertEqual(v.all_formats[0].container, "mp4")
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertTrue(path.endswith(".mp4"), path)
        self.assertIn("video", streams(path))

    def test_fallback_guarded_vid_normalizes_to_mp4_and_supports_mp3_conversion(self):
        v = core.analyse(BASE + "guarded/page.html")
        self.assertTrue(v.from_fallback)
        self.assertEqual(v.formats[0].container, "mp4")
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertTrue(path.endswith(".mp4"), path)
        mp3 = next(f for f in v.formats if f.convert == "mp3")
        mp3_path = core.download(v, mp3, self.folder, lambda p: None, threading.Event())
        self.assertTrue(mp3_path.endswith(".mp3"), mp3_path)
        self.assertEqual(streams(mp3_path), ["audio"])

    def test_unrecognizable_vid_keeps_original_extension(self):
        v = core.analyse(BASE + "opaque/unknown.vid")
        self.assertEqual(v.formats[0].container, "vid")
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertTrue(path.endswith(".vid"), path)


class Download(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(dir=TMP)

    def test_download_writes_file_and_reports_increasing_percent(self):
        v = core.analyse(BASE + "video.html")
        seen = []
        path = core.download(v, v.formats[0], self.folder, seen.append, threading.Event())
        self.assertEqual(os.path.dirname(path), self.folder)
        self.assertGreater(os.path.getsize(path), 1000)
        percents = [p.percent for p in seen if p.percent is not None]
        self.assertEqual(percents, sorted(percents))
        self.assertEqual(percents[-1], 100)

    def test_paired_format_gives_one_file_with_video_and_audio(self):
        v = core.analyse(BASE + "dash/m.mpd")
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertEqual(streams(path), ["audio", "video"])
        self.assertEqual(os.listdir(self.folder), [os.path.basename(path)])

    def test_progress_reports_speed_eta_and_merging_phase(self):
        v = core.analyse(BASE + "dash/m.mpd")
        seen = []
        core.download(v, v.formats[0], self.folder, seen.append, threading.Event())
        percents = [p.percent for p in seen if p.percent is not None]
        self.assertEqual(percents, sorted(percents))  # stays monotonic across the two streams
        self.assertEqual(percents[-1], 100)
        self.assertIn("merging", [p.phase for p in seen])

    def test_slow_download_reports_speed_and_eta(self):
        v = core.analyse(BASE + "slow.html")
        seen, cancel = [], threading.Event()

        def on_progress(p):
            seen.append(p)
            if p.speed and p.eta is not None:
                cancel.set()

        with self.assertRaises(core.AppError):
            core.download(v, v.formats[0], self.folder, on_progress, cancel)
        self.assertTrue(any(p.speed and p.eta is not None for p in seen))

    def test_cancel_mid_download_raises_cancelled_and_leaves_nothing(self):
        v = core.analyse(BASE + "slow.html")
        cancel = threading.Event()

        def on_progress(p):
            if p.percent and p.percent > 5:
                cancel.set()

        with self.assertRaises(core.AppError) as cm:
            core.download(v, v.formats[0], self.folder, on_progress, cancel)
        self.assertEqual(cm.exception.category, "cancelled")
        self.assertEqual(os.listdir(self.folder), [])

    def test_mp3_format_gives_an_mp3(self):
        v = core.analyse(BASE + "dash/m.mpd")
        mp3 = next(f for f in v.formats if f.convert == "mp3")
        path = core.download(v, mp3, self.folder, lambda p: None, threading.Event())
        self.assertTrue(path.endswith(".mp3"))
        self.assertEqual(streams(path), ["audio"])


if __name__ == "__main__":
    unittest.main()
