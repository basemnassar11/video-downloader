"""Browser sign-in: which browser Core picks, and that only the asked-for Primary video's Engine runs read it.

Run: python3 -m unittest test_signin_offline
"""
import json
import os
import tempfile
import unittest
from unittest import mock

import test_fixtures as fx
import core
from test_core import RECORDED

FLAG = "--cookies-from-browser chrome"


class SigninBrowser(unittest.TestCase):
    def pick(self, env_browser=None, desktop_id=None):
        """signin_browser() with VDL_BROWSER set (or not) and a stub xdg-settings printing desktop_id (or none)."""
        d = tempfile.mkdtemp(dir=fx.TMP)
        if desktop_id is not None:
            stub = os.path.join(d, "xdg-settings")
            with open(stub, "w") as f:
                f.write(f"#!/bin/sh\necho {desktop_id}\n")
            os.chmod(stub, 0o755)
        env = {"PATH": d}
        if env_browser is not None:
            env["VDL_BROWSER"] = env_browser
        with mock.patch.dict(os.environ, env):
            if env_browser is None:
                os.environ.pop("VDL_BROWSER", None)
            return core.signin_browser()

    def test_vdl_browser_wins_and_is_mapped_to_the_engine_name(self):
        self.assertEqual(self.pick("google-chrome", "firefox_firefox.desktop"), "chrome")
        self.assertEqual(self.pick("chromium-browser"), "chromium")
        self.assertEqual(self.pick("brave-browser"), "brave")
        self.assertEqual(self.pick("firefox"), "firefox")

    def test_unknown_vdl_browser_gives_none(self):
        self.assertIsNone(self.pick("lynx", "google-chrome.desktop"))

    def test_desktop_default_is_mapped(self):
        self.assertEqual(self.pick(desktop_id="firefox_firefox.desktop"), "firefox")
        self.assertEqual(self.pick(desktop_id="google-chrome.desktop"), "chrome")
        self.assertEqual(self.pick(desktop_id="chromium_chromium.desktop"), "chromium")
        self.assertEqual(self.pick(desktop_id="brave-browser.desktop"), "brave")

    def test_unknown_or_missing_desktop_default_gives_none(self):
        self.assertIsNone(self.pick(desktop_id="org.gnome.Epiphany.desktop"))
        self.assertIsNone(self.pick())


class BrowserSigninEngineCalls(unittest.TestCase):
    PAGE = "https://example.com/watch?v=abc123"

    def analyse_and_download(self, browser):
        """The Engine calls of an analysis with `browser`, then of a download of the resulting Primary video."""
        with fx.fake_engine(stdout=json.dumps(RECORDED), code=0) as analysed:
            video = core.analyse(self.PAGE, None, browser)
        with fx.fake_engine(stderr="ERROR: something odd happened\n") as downloaded:
            with self.assertRaises(core.AppError):
                core.download(video, video.formats[2], tempfile.mkdtemp(dir=fx.TMP), lambda p: None, None)
        return analysed(), downloaded()

    def test_browser_reaches_the_engine_for_analysis_and_download(self):
        analysed, downloaded = self.analyse_and_download("chrome")
        self.assertTrue(analysed and downloaded)
        self.assertTrue(all(FLAG in c for c in analysed + downloaded))

    def test_no_browser_no_flag(self):
        analysed, downloaded = self.analyse_and_download(None)
        self.assertFalse(any("--cookies-from-browser" in c for c in analysed + downloaded))

    def test_fallback_scan_never_reads_the_browser(self):
        base = fx.ensure_server()
        with fx.fake_engine(stderr="ERROR: Unsupported URL: x\n") as calls, self.assertRaises(core.AppError):
            core.analyse(base + "video.html", None, "chrome")
        first, *scan = calls()
        self.assertIn(FLAG, first)
        self.assertTrue(scan, "the Fallback scan asked the Engine about the page's video")
        self.assertFalse(any("--cookies-from-browser" in c for c in scan))


if __name__ == "__main__":
    unittest.main()
