"""Core tests: real Engine against a local http.server, fixtures made by ffmpeg.

Run: python3 -m unittest
"""
import json
import os
import subprocess
import tempfile
import threading
import unittest
from unittest import mock

import test_fixtures as fx
import core
import engine

BASE = None


def setUpModule():
    global BASE
    BASE = fx.ensure_server()


class Architecture(unittest.TestCase):
    GUI = {"app", "pages", "downloads_page", "surprise", "local_conversion", "engine_update", "background", "settings"}

    def test_core_imports_no_gtk(self):
        """Every non-test module outside GUI loads without GTK; a new module is headless unless listed in GUI."""
        here = os.path.dirname(os.path.abspath(__file__))
        mods = sorted(f[:-3] for f in os.listdir(here)
                      if f.endswith(".py") and not f.startswith("test_") and f[:-3] not in self.GUI)
        probe = f"import sys; sys.path.insert(0, '.'); import {', '.join(mods)}; assert 'gi' not in sys.modules"
        r = subprocess.run(["python3", "-I", "-c", probe], cwd=here, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)


class EnsureEngine(unittest.TestCase):
    def setUp(self):
        os.environ["VDL_DATA_DIR"] = os.path.join(tempfile.mkdtemp(dir=fx.TMP), "fresh")

    def tearDown(self):
        os.environ["VDL_DATA_DIR"] = fx.DATA

    def test_fetches_the_engine_then_analysis_works(self):
        seen = []
        engine.ensure_engine(seen.append, url=BASE + "engine-release")
        self.assertEqual(seen[-1], 100)
        self.assertGreaterEqual(len(core.analyse(BASE + "video.html").formats), 1)

    def test_present_engine_is_not_fetched_again(self):
        engine.ensure_engine(lambda p: None, url=BASE + "engine-release")
        engine.ensure_engine(lambda p: None, url="http://127.0.0.1:1/unreachable")

    def test_failed_fetch_is_engine_missing_and_leaves_no_engine(self):
        with self.assertRaises(engine.AppError) as cm:
            engine.ensure_engine(lambda p: None, url="http://127.0.0.1:1/unreachable")
        self.assertEqual(cm.exception.category, "engine_missing")
        with self.assertRaises(engine.AppError) as cm:
            core.analyse(BASE + "video.html")
        self.assertEqual(cm.exception.category, "engine_missing")


class Analyse(unittest.TestCase):
    def test_plain_video_page_gives_primary_video_with_formats(self):
        v = core.analyse(BASE + "video.html")
        self.assertIn("Plain video", v.title)
        self.assertGreaterEqual(len(v.formats), 1)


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
        with fx.fake_engine(stdout=json.dumps(RECORDED), code=0):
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


class Errors(unittest.TestCase):
    def assertCategory(self, category, fn, *args):
        with self.assertRaises(engine.AppError) as cm:
            fn(*args)
        self.assertEqual(cm.exception.category, category)
        self.assertTrue(cm.exception.message and cm.exception.advice)
        return cm.exception

    def test_malformed_url_is_invalid_without_touching_the_engine(self):
        with fx.fake_engine(stderr="ERROR: should never run"):
            for url in ("not a url", "ftp://example.com/x", "http://", "hello"):
                self.assertCategory("invalid_url", core.analyse, url)

    def test_missing_page_is_no_video(self):
        self.assertCategory("no_video", core.analyse, BASE + "missing.html")

    def test_unreachable_host_is_network(self):
        self.assertCategory("network", core.analyse, "http://127.0.0.1:1/page")

    def test_forbidden_page_is_forbidden(self):
        """The Engine's own error outranks the Fallback scan's "no video"."""
        e = self.assertCategory("forbidden", core.analyse, BASE + "forbidden/page")
        self.assertEqual(e.detail, "HTTP Error 403: Forbidden")

    def test_recorded_engine_errors_map_to_categories(self):
        cases = {
            "drm_protected": "ERROR: [example] abc123: This video is DRM protected",
            "geo_blocked": "ERROR: [example] abc123: The uploader has not made this video available in your country",
            "engine_outdated": "ERROR: [example] abc123: Unable to extract title; please report this issue on "
                               " https://github.com/yt-dlp/yt-dlp/issues?q= . Confirm you are on the latest version",
            "login_required": "ERROR: [example] abc123: Sign in to confirm your age. This video may be inappropriate",
            "forbidden": "ERROR: unable to download video data: HTTP Error 403: Forbidden",
            "save_failed": "ERROR: unable to write data: [Errno 28] No space left on device",
        }
        for category, text in cases.items():
            with self.subTest(category), fx.fake_engine(stderr="WARNING: noise\n" + text + "\n"):
                self.assertCategory(category, engine._run, ["-J", BASE + "none.html"])

    def test_login_and_forbidden_details_are_plain_and_scrubbed(self):
        cases = [
            ("forbidden", "ERROR: unable to download video data: HTTP Error 403: Forbidden",
             "HTTP Error 403: Forbidden"),
            ("login_required", "ERROR: [youtube] abc: HTTP Error 401: Unauthorized",
             "HTTP Error 401: Unauthorized"),
            ("login_required", "ERROR: [youtube] abc: Sign in to confirm you're not a bot. "
                               "Use --cookies-from-browser or --cookies for the authentication.",
             "YouTube asked to confirm you're not a bot"),
            ("login_required", "ERROR: [youtube] abc: HTTP Error 403: Sign in to confirm you're not a bot.",
             "YouTube asked to confirm you're not a bot"),
            ("login_required", "ERROR: [youtube] abc: Private video. Sign in if you've been granted access.",
             "This video is private"),
            ("login_required", "ERROR: [youtube] abc: Join this channel to get access to members-only content.",
             "Members-only video"),
            ("login_required", "ERROR: [example] abc: Sign in to confirm your age. This video may be inappropriate",
             "Age-restricted video"),
            ("login_required", "ERROR: [generic] https://secret.example.com/v?token=xyz123 "
                               "requires authentication --cookies-from-browser chrome --cookies /tmp/c.txt",
             "requires authentication"),
            ("login_required", "ERROR: Use --cookies-from-browser firefox https://user:pass@example.com/x",
             ""),
            ("login_required", "ERROR: [generic] requires authentication "
                               "--cookies-from-browser=chrome --cookies=/tmp/c.txt",
             "requires authentication"),
            ("login_required", "ERROR: [generic] Cookie: rawsecretval; requires authentication",
             "requires authentication"),
        ]
        for category, line, expected in cases:
            with self.subTest(line), fx.fake_engine(stderr=line + "\n"):
                e = self.assertCategory(category, engine._run, ["-J", BASE + "none.html"])
                self.assertEqual(e.detail, expected)
                for forbidden_text in ("http://", "https://", "--cookies", "token=", "user:pass",
                                       "rawsecretval", "/tmp/c.txt"):
                    self.assertNotIn(forbidden_text, e.detail)

    def test_unknown_engine_failure_shows_its_last_error_line(self):
        with fx.fake_engine(stderr="ERROR: something odd happened\n"):
            e = self.assertCategory("engine_error", engine._run, ["-J", BASE + "none.html"])
        self.assertIn("something odd happened", e.detail)

    def test_run_cancelled_before_it_starts_never_starts_the_engine(self):
        cancel = threading.Event()
        cancel.set()
        with fx.fake_engine(stdout="{}", code=0), mock.patch.object(engine.subprocess, "Popen") as popen:
            self.assertCategory("cancelled", engine._run, ["-J", BASE + "none.html"], cancel)
        popen.assert_not_called()

    def test_no_engine_is_engine_missing(self):
        d = tempfile.mkdtemp(dir=fx.TMP)
        os.environ["VDL_DATA_DIR"] = d
        try:
            self.assertCategory("engine_missing", core.analyse, BASE + "video.html")
        finally:
            os.environ["VDL_DATA_DIR"] = fx.DATA

    def test_paired_format_without_ffmpeg_is_ffmpeg_missing(self):
        v = core.analyse(BASE + "dash/m.mpd")
        paired = next(f for f in v.formats if f.kind == "video-only-paired")
        old = os.environ["PATH"]
        os.environ["PATH"] = fx.TMP
        try:
            self.assertCategory("ffmpeg_missing", core.download, v, paired, tempfile.mkdtemp(dir=fx.TMP),
                                lambda p: None, threading.Event())
        finally:
            os.environ["PATH"] = old

    def test_unwritable_folder_is_save_failed(self):
        v = core.analyse(BASE + "video.html")
        folder = tempfile.mkdtemp(dir=fx.TMP)
        os.chmod(folder, 0o500)
        self.assertCategory("save_failed", core.download, v, v.formats[0], folder, lambda p: None, threading.Event())


class Download(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(dir=fx.TMP)

    def test_engine_start_failure_is_not_reported_as_save_failed(self):
        v = core.analyse(BASE + "video.html")
        with mock.patch.object(core, "_run", side_effect=OSError("cannot start")):
            with self.assertRaises(OSError):  # not AppError("save_failed"): only claiming the file is a save problem
                core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())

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
        self.assertEqual(fx.streams(path), ["audio", "video"])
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
        self.assertEqual(fx.streams(path), ["audio"])


    def download_twice(self, page, pick=lambda v: v.formats[0]):
        v = core.analyse(BASE + page)
        return [core.download(v, pick(v), self.folder, lambda p: None, threading.Event()) for _ in range(2)]

    def test_same_download_twice_keeps_both_and_never_touches_the_first(self):
        first, second = self.download_twice("video.html")
        stem, ext = os.path.splitext(first)
        self.assertEqual(second, f"{stem} (2){ext}")
        self.assertEqual(sorted(os.listdir(self.folder)), sorted(map(os.path.basename, [first, second])))
        self.assertEqual(fx.streams(first), fx.streams(second))

    def test_paired_and_converted_downloads_also_get_a_free_name(self):
        for pick in (lambda v: v.formats[0], lambda v: next(f for f in v.formats if f.convert == "mp3")):
            folder = self.folder = tempfile.mkdtemp(dir=fx.TMP)
            first, second = self.download_twice("dash/m.mpd", pick)
            self.assertIn(" (2).", second)
            self.assertEqual(len(os.listdir(folder)), 2)
            self.assertTrue(fx.streams(second))

    def test_downloads_finishing_together_never_share_a_name(self):
        v = core.analyse(BASE + "video.html")
        paths = []
        threads = [threading.Thread(target=lambda: paths.append(
            core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event()))) for _ in range(3)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(set(paths)), 3)
        self.assertEqual(len(os.listdir(self.folder)), 3)


if __name__ == "__main__":
    unittest.main()
