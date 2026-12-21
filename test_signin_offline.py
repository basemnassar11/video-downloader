"""Offline tests: Browser sign-in detection, Engine/Core propagation, and browser_signin_failed guard."""
import json
import os
import subprocess
import tempfile
import threading
import unittest
from unittest import mock

import core
import engine
import test_fixtures as fx

BASE = None

INFO = {
    "title": "Member talk",
    "duration": 60,
    "webpage_url": "https://example.com/watch?v=member1",
    "formats": [
        {"format_id": "18", "ext": "mp4", "vcodec": "avc1", "acodec": "mp4a", "width": 640, "height": 360},
    ],
}


def setUpModule():
    global BASE
    BASE = fx.ensure_server()


class SigninBrowser(unittest.TestCase):
    def setUp(self):
        self.old = os.environ.pop("VDL_BROWSER", None)

    def tearDown(self):
        if self.old is not None:
            os.environ["VDL_BROWSER"] = self.old
        else:
            os.environ.pop("VDL_BROWSER", None)

    def test_vdl_browser_env_wins_over_xdg_settings(self):
        os.environ["VDL_BROWSER"] = "google-chrome"
        with mock.patch.object(engine.subprocess, "run") as run:
            self.assertEqual(core.signin_browser(), "chrome")
        run.assert_not_called()

    def test_vdl_browser_unknown_returns_none(self):
        os.environ["VDL_BROWSER"] = "lynx"
        self.assertIsNone(core.signin_browser())

    def test_xdg_settings_desktop_ids(self):
        cases = [
            ("firefox_firefox.desktop\n", "firefox"),
            ("google-chrome.desktop\n", "chrome"),
            ("chromium.desktop\n", "chromium"),
            ("brave-browser.desktop\n", "brave"),
            ("org.gnome.Epiphany.desktop\n", None),
            ("", None),
        ]
        for stdout, expected in cases:
            with self.subTest(stdout), mock.patch.object(
                    engine.subprocess, "run",
                    return_value=subprocess.CompletedProcess(["xdg-settings"], 0, stdout=stdout)):
                self.assertEqual(core.signin_browser(), expected)

    def test_missing_or_timed_out_xdg_settings_returns_none(self):
        for exc in (FileNotFoundError("xdg-settings"), subprocess.TimeoutExpired("xdg-settings", 5)):
            with self.subTest(exc), mock.patch.object(engine.subprocess, "run", side_effect=exc):
                self.assertIsNone(core.signin_browser())

    def test_browser_names_match_expected_labels(self):
        self.assertEqual(core.BROWSER_NAMES, {
            "firefox": "Firefox",
            "chrome": "Chrome",
            "chromium": "Chromium",
            "brave": "Brave",
        })


class BrowserPropagation(unittest.TestCase):
    def test_analyse_and_download_pass_cookies_from_browser_when_set(self):
        with fx.fake_engine(stdout=json.dumps(INFO), code=0) as calls:
            video = core.analyse("https://example.com/watch?v=member1", browser="chrome")
            self.assertIsNotNone(video.request_context)
            self.assertEqual(video.request_context.browser, "chrome")
            self.assertIn("--cookies-from-browser chrome", calls()[0])

        folder = tempfile.mkdtemp(dir=fx.TMP)
        with fx.fake_engine(stderr="ERROR: unable to download video data: HTTP Error 401: Unauthorized\n") as calls:
            with self.assertRaises(core.AppError) as cm:
                core.download(video, video.formats[0], folder, lambda p: None, threading.Event())
        self.assertEqual(cm.exception.category, "login_required")
        self.assertIn("--cookies-from-browser chrome", calls()[0])

    def test_analyse_without_browser_never_passes_cookies_from_browser(self):
        with fx.fake_engine(stdout=json.dumps(INFO), code=0) as calls:
            video = core.analyse("https://example.com/watch?v=member1")
        self.assertIsNone(video.request_context)
        self.assertNotIn("--cookies-from-browser", calls()[0])

    def test_fallback_scan_never_receives_browser_context(self):
        seen_contexts = []
        real_engine_analyse = core._engine_analyse

        def spy(url, cancel, context=None):
            seen_contexts.append(context)
            if len(seen_contexts) == 1:
                raise core.AppError("login_required")
            return core.PrimaryVideo(title="Found", page_url=url, engine_url=url, duration=10,
                                     formats=[INFO["formats"][0]], request_context=context)

        with mock.patch.object(core, "_engine_analyse", side_effect=spy), \
                mock.patch.object(core.fallback, "scan",
                                  side_effect=lambda url, cancel, fn: fn(url + "#embed", cancel)):
            video = core.analyse("https://example.com/page", browser="firefox")

        self.assertEqual(len(seen_contexts), 2)
        self.assertEqual(seen_contexts[0].browser, "firefox")
        self.assertIsNone(seen_contexts[1])
        self.assertIsNone(video.request_context)
        self.assertIsNot(real_engine_analyse, spy)


class BrowserSigninFailed(unittest.TestCase):
    def run_error(self, stderr, browser):
        ctx = engine.RequestContext(browser=browser) if browser else None
        with fx.fake_engine(stderr=stderr):
            with self.assertRaises(engine.AppError) as cm:
                engine._run(["-J", "https://example.com/x"], context=ctx)
        return cm.exception

    def test_browser_read_failures_classify_as_browser_signin_failed_with_browser(self):
        lines = [
            "ERROR: could not find chrome cookies database in /home/user/.config/google-chrome\n",
            "ERROR: failed to load cookies\n",
            "ERROR: secretstorage is not installed\n",
            "ERROR: Could not unlock GNOME keyring\n",
            "ERROR: Failed to decrypt with kwallet\n",
            "ERROR: Local State not found\n",
        ]
        for line in lines:
            with self.subTest(line):
                e = self.run_error(line, "chrome")
                self.assertEqual(e.category, "browser_signin_failed")
                self.assertIsNone(e.remedy)
                self.assertEqual(e.message, "Couldn't use Chrome's sign-in.")
                self.assertEqual(e.advice, "Open Chrome, sign in to the site, then try again.")

    def test_same_lines_without_browser_never_classify_as_browser_signin_failed(self):
        lines = [
            "ERROR: failed to load cookies\n",
            "ERROR: could not find chrome cookies database\n",
            "ERROR: secretstorage is not installed\n",
        ]
        for line in lines:
            with self.subTest(line):
                e = self.run_error(line, None)
                self.assertNotEqual(e.category, "browser_signin_failed")

    def test_site_still_requiring_signin_after_browser_stays_login_required(self):
        stderr = ("WARNING: Some cookies could not be decrypted\n"
                  "ERROR: [youtube] abc: Sign in to confirm you're not a bot. "
                  "Use --cookies-from-browser or --cookies for the authentication.\n")
        e = self.run_error(stderr, "firefox")
        self.assertEqual(e.category, "login_required")
        self.assertEqual(e.detail, "YouTube asked to confirm you're not a bot")

    def test_partial_decryption_warning_on_success_is_not_an_error(self):
        with fx.fake_engine(stdout=json.dumps(INFO),
                            stderr="WARNING: Some chrome cookies could not be decrypted\n",
                            code=0):
            video = core.analyse("https://example.com/watch?v=member1", browser="chrome")
        self.assertEqual(video.title, "Member talk")


if __name__ == "__main__":
    unittest.main()
