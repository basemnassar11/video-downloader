"""The Fallback scan's ordering rules, through scan(url, cancel, engine_analyse) with a fake Engine analysis.

Page HTML comes from the fixtures' local server; no Engine, no Chromium (a stub browser stands in for the render).
"""
import os
import stat
import tempfile
import threading
import unittest
from unittest import mock

import core
import fallback
import test_fixtures as fx

BASE = None


def setUpModule():
    global BASE
    BASE = fx.ensure_server()


class FakeEngine:
    """engine_analyse stand-in: records the URLs it is asked about, finds a video only at `finds`."""

    def __init__(self, finds=()):
        self.finds, self.calls = finds, []

    def __call__(self, url, cancel, context=None):
        self.calls.append(url)
        if url in self.finds:
            return core.PrimaryVideo(title="Found", page_url=url, engine_url=url)
        raise core.AppError("no_video")


def stub_browser(dom):
    """A fake Chromium that prints `dom`, so the render step runs offline."""
    path = os.path.join(tempfile.mkdtemp(dir=fx.TMP), "browser.sh")
    with open(path, "w") as f:
        f.write(f"#!/bin/sh\ncat <<'EOF'\n{dom}\nEOF\n")
    os.chmod(path, os.stat(path).st_mode | stat.S_IEXEC)
    return path


class ScanOrdering(unittest.TestCase):
    def scan(self, page, engine, browser=""):
        with mock.patch.dict(os.environ, {"VDL_BROWSER": browser}):  # empty: no render
            return fallback.scan(BASE + page, threading.Event(), engine)

    def test_at_most_five_candidates_are_tried(self):
        engine = FakeEngine()
        with self.assertRaises(core.AppError) as cm:
            self.scan("many_links.html", engine)
        self.assertEqual(cm.exception.category, "no_video")
        self.assertEqual(len(engine.calls), 5)

    def test_at_most_three_iframes_are_tried(self):
        engine = FakeEngine()
        with self.assertRaises(core.AppError):
            self.scan("many_iframes.html", engine)
        self.assertEqual(len(engine.calls), 3)

    def test_the_render_comes_first_when_the_player_is_empty(self):
        engine = FakeEngine(finds={BASE + "rendered.mp4"})
        browser = stub_browser('<html><body><video controls src="rendered.mp4"></video></body></html>')
        video = self.scan("empty_player.html", engine, browser)
        self.assertEqual(engine.calls, [BASE + "rendered.mp4"])  # the bare link on the page was never tried
        self.assertEqual((video.engine_url, video.title, video.page_url),
                         (BASE + "rendered.mp4", "Empty player", BASE + "empty_player.html"))

    def test_an_empty_render_falls_back_to_the_pages_own_links(self):
        engine = FakeEngine(finds={BASE + "bare.mp4"})
        self.assertEqual(self.scan("empty_player.html", engine).engine_url, BASE + "bare.mp4")


if __name__ == "__main__":
    unittest.main()
