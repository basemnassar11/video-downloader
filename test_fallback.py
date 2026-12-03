"""Fallback scan, rendered DOM fallback, and opaque container normalization tests."""
import glob
import os
import tempfile
import threading
import unittest

import test_fixtures as fx
import core

BASE = None


def setUpModule():
    global BASE
    BASE = fx.ensure_server()


class FallbackScan(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(dir=fx.TMP)

    def assertFoundAndDownloads(self, page, title):
        v = core.analyse(BASE + page)
        self.assertTrue(v.from_fallback)
        self.assertEqual(v.title, title)
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertIn("video", fx.streams(path))
        return v

    def test_direct_mp4_link(self):
        self.assertFoundAndDownloads("link.html", "Link page")

    def test_m3u8_link_in_a_script(self):
        self.assertFoundAndDownloads("hls.html", "Stream page")

    def test_multi_resolution_links_pick_highest_resolution(self):
        v = self.assertFoundAndDownloads("multi_res.html", "Multi res")
        self.assertEqual(v.engine_url, BASE + "1080.mp4")

    def test_m3u8_manifest_outranks_direct_mp4_in_same_tier(self):
        v = self.assertFoundAndDownloads("m3u8_vs_mp4.html", "HLS vs MP4")
        self.assertEqual(v.engine_url, BASE + "hls/i.m3u8")

    def test_untagged_candidates_preserve_document_order(self):
        v = self.assertFoundAndDownloads("tie_order.html", "Tie order")
        self.assertEqual(v.engine_url, BASE + "other.mp4")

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
        cookie_files = os.path.join(tempfile.gettempdir(), ".vdl-cookies-*")
        before = set(glob.glob(cookie_files))  # other runs' leftovers are not this test's to judge
        v = self.assertFoundAndDownloads("guarded/page.html", "Guarded video")
        self.assertEqual(v.engine_url, BASE + "guarded/stream.vid")
        self.assertEqual(set(glob.glob(cookie_files)) - before, set())
        self.assertEqual(glob.glob(os.path.join(self.folder, ".vdl-cookies-*")), [])

    def test_engine_403_falls_back_when_scan_finds_video(self):
        fx.Handler.flaky_hits = 0
        v = self.assertFoundAndDownloads("flaky-403/page.html", "Recovered")
        self.assertEqual(v.engine_url, BASE + "clip.mp4")

    def test_cancel_during_fallback_scan_raises_cancelled(self):
        cancel = threading.Event()
        fx.Handler.cancel_hits = 0
        fx.Handler.cancel_on_fallback = cancel
        try:
            with self.assertRaises(core.AppError) as cm:
                core.analyse(BASE + "cancel-fallback.html", cancel=cancel)
            self.assertEqual(cm.exception.category, "cancelled")
            self.assertGreaterEqual(fx.Handler.cancel_hits, 2)
        finally:
            fx.Handler.cancel_on_fallback = None

    def test_static_referer_gated_player_iframe_downloads_without_browser(self):
        old = os.environ.get("VDL_BROWSER")
        os.environ["VDL_BROWSER"] = ""
        try:
            v = self.assertFoundAndDownloads("embed-outer/page.html", "Outer Video Title")
            self.assertEqual(v.page_url, BASE + "embed-outer/page.html")
            self.assertEqual(v.engine_url, BASE + "embed-media/1080.mp4")
        finally:
            if old is None:
                os.environ.pop("VDL_BROWSER", None)
            else:
                os.environ["VDL_BROWSER"] = old

    def test_ad_only_and_unreachable_iframes_fail_with_no_video(self):
        with self.assertRaises(core.AppError) as cm:
            core.analyse(BASE + "iframe_ads_only.html")
        self.assertEqual(cm.exception.category, "no_video")

    def test_cancel_during_iframe_fallback_raises_cancelled(self):
        cancel = threading.Event()
        fx.Handler.cancel_iframe_hits = 0
        fx.Handler.cancel_on_iframe = cancel
        try:
            with self.assertRaises(core.AppError) as cm:
                core.analyse(BASE + "cancel-iframe/page.html", cancel=cancel)
            self.assertEqual(cm.exception.category, "cancelled")
            self.assertGreaterEqual(fx.Handler.cancel_iframe_hits, 1)
        finally:
            fx.Handler.cancel_on_iframe = None


class RenderedFallback(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(dir=fx.TMP)

    @unittest.skipUnless(fx.HAS_CHROMIUM, "no Chromium-family browser installed")
    def test_js_populated_empty_player_downloads_normalized_mp4_with_poster_and_cleans_profile(self):
        v = core.analyse(BASE + "js_player.html")
        self.assertTrue(v.from_fallback)
        self.assertEqual(v.title, "JS Player")
        self.assertEqual(v.engine_url, BASE + "opaque/octet_mp4.vid")
        self.assertEqual(v.thumbnail, "http://img.example.test/js-poster.webp")
        self.assertEqual(v.formats[0].container, "mp4")
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertTrue(path.endswith(".mp4"), path)
        self.assertIn("video", fx.streams(path))
        mp3 = next(f for f in v.formats if f.convert == "mp3")
        mp3_path = core.download(v, mp3, self.folder, lambda p: None, threading.Event())
        self.assertTrue(mp3_path.endswith(".mp3"), mp3_path)
        self.assertEqual(fx.streams(mp3_path), ["audio"])
        self.assertEqual(glob.glob(os.path.join(tempfile.gettempdir(), ".vdl-browser-*")), [])

    @unittest.skipUnless(fx.HAS_CHROMIUM, "no Chromium-family browser installed")
    def test_js_populated_redirect_candidate_resolves_final_media_url(self):
        v = core.analyse(BASE + "js_redirect.html")
        self.assertTrue(v.from_fallback)
        self.assertEqual(v.title, "JS Redirect")
        self.assertEqual(v.engine_url, BASE + "opaque/mp4_ct.vid")
        self.assertEqual(v.formats[0].container, "mp4")

    @unittest.skipUnless(fx.HAS_CHROMIUM, "no Chromium-family browser installed")
    def test_js_injected_iframe_resolves_via_rendered_dom(self):
        v = core.analyse(BASE + "js_iframe.html")
        self.assertTrue(v.from_fallback)
        self.assertEqual(v.title, "JS Iframe")
        self.assertEqual(v.page_url, BASE + "js_iframe.html")
        self.assertEqual(v.engine_url, BASE + "embed-player/js")
        self.assertEqual(v.formats[0].container, "mp4")
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertTrue(path.endswith(".mp4"), path)
        self.assertIn("video", fx.streams(path))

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

    @unittest.skipUnless(fx.HAS_CHROMIUM, "no Chromium-family browser installed")
    def test_cancel_during_rendered_fallback_raises_cancelled(self):
        cancel = threading.Event()
        fx.Handler.render_hits = 0
        fx.Handler.cancel_on_render = cancel
        try:
            with self.assertRaises(core.AppError) as cm:
                core.analyse(BASE + "cancel-render.html", cancel=cancel)
            self.assertEqual(cm.exception.category, "cancelled")
            self.assertGreaterEqual(fx.Handler.render_hits, 3)
            self.assertEqual(glob.glob(os.path.join(tempfile.gettempdir(), ".vdl-browser-*")), [])
        finally:
            fx.Handler.cancel_on_render = None


class OpaqueContainer(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(dir=fx.TMP)

    def test_direct_engine_vid_with_mp4_content_type_normalizes_to_mp4(self):
        v = core.analyse(BASE + "opaque_mp4_ct.html")
        self.assertFalse(v.from_fallback)
        self.assertEqual(v.formats[0].container, "mp4")
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertTrue(path.endswith(".mp4"), path)
        self.assertIn("video", fx.streams(path))

    def test_direct_engine_vid_with_octet_stream_normalizes_to_mp4(self):
        v = core.analyse(BASE + "opaque_direct.html")
        self.assertFalse(v.from_fallback)
        self.assertEqual(v.formats[0].container, "mp4")
        self.assertEqual(v.all_formats[0].container, "mp4")
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertTrue(path.endswith(".mp4"), path)
        self.assertIn("video", fx.streams(path))

    def test_fallback_guarded_vid_normalizes_to_mp4_and_supports_mp3_conversion(self):
        v = core.analyse(BASE + "guarded/page.html")
        self.assertTrue(v.from_fallback)
        self.assertEqual(v.formats[0].container, "mp4")
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertTrue(path.endswith(".mp4"), path)
        mp3 = next(f for f in v.formats if f.convert == "mp3")
        mp3_path = core.download(v, mp3, self.folder, lambda p: None, threading.Event())
        self.assertTrue(mp3_path.endswith(".mp3"), mp3_path)
        self.assertEqual(fx.streams(mp3_path), ["audio"])

    def test_unrecognizable_vid_keeps_original_extension(self):
        v = core.analyse(BASE + "opaque/unknown.vid")
        self.assertEqual(v.formats[0].container, "vid")
        path = core.download(v, v.formats[0], self.folder, lambda p: None, threading.Event())
        self.assertTrue(path.endswith(".vid"), path)


if __name__ == "__main__":
    unittest.main()
