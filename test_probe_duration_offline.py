"""Analysis fills in a duration the Engine couldn't give, by probing the media file (ffprobe), through core.analyse."""
import os
import shutil
import stat
import tempfile
import threading
import time
import unittest
from unittest import mock

import core
import test_fixtures as fx

BASE = None


def setUpModule():
    global BASE
    BASE = fx.ensure_server()


def stub_ffprobe(body):
    """An environment whose PATH starts with a directory holding a fake ffprobe that runs `body` (shell)."""
    d = tempfile.mkdtemp(dir=fx.TMP)
    p = os.path.join(d, "ffprobe")
    with open(p, "w") as f:
        f.write(f"#!/bin/sh\n{body}\n")
    os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)
    return {"PATH": d + os.pathsep + os.environ["PATH"]}


class ProbeUnknownDuration(unittest.TestCase):
    def test_a_video_only_the_fallback_scan_finds_gets_its_length_from_the_file(self):
        video = core.analyse(BASE + "link.html")  # the Engine sees no video here; the scan finds clip.mp4 (2 s)
        self.assertEqual(video.engine_url, BASE + "clip.mp4")
        self.assertAlmostEqual(video.duration, 2, delta=0.5)

    def test_the_probe_sends_the_pages_referer_user_agent_and_cookies(self):
        log = os.path.join(tempfile.mkdtemp(dir=fx.TMP), "args")
        with mock.patch.dict(os.environ, stub_ffprobe(f'echo "$@" > {log}; echo 1800')):
            video = core.analyse(BASE + "guarded/page.html")
        self.assertEqual(video.duration, 1800)
        with open(log) as f:
            args = f.read()
        self.assertIn("Referer: " + BASE + "guarded/page.html", args)
        self.assertIn("vdl_tok=secret123", args)
        self.assertIn("Mozilla/5.0", args)

    def test_a_failed_probe_leaves_the_length_unknown(self):
        for body in ("exit 1", "echo N/A", "exec sleep 30"):
            with self.subTest(body=body), mock.patch.dict(os.environ, stub_ffprobe(body)), \
                    mock.patch("engine.PROBE_TIMEOUT", 1):
                video = core.analyse(BASE + "link.html")
                self.assertEqual(video.engine_url, BASE + "clip.mp4")
                self.assertIsNone(video.duration)

    def test_a_missing_ffprobe_leaves_the_length_unknown(self):
        d = tempfile.mkdtemp(dir=fx.TMP)  # a PATH holding only python3, so ffprobe can't start
        os.symlink(shutil.which("python3"), os.path.join(d, "python3"))
        with mock.patch.dict(os.environ, {"PATH": d}):
            video = core.analyse(BASE + "link.html")
        self.assertIsNone(video.duration)

    def test_a_cancelled_analysis_kills_the_probe(self):
        marker = os.path.join(tempfile.mkdtemp(dir=fx.TMP), "started")
        cancel = threading.Event()

        def cancel_once_probing():
            while not os.path.exists(marker):
                time.sleep(0.05)
            cancel.set()
        threading.Thread(target=cancel_once_probing, daemon=True).start()
        t0 = time.time()
        with mock.patch.dict(os.environ, stub_ffprobe(f"touch {marker}; exec sleep 30")):
            with self.assertRaises(core.AppError) as cm:
                core.analyse(BASE + "link.html", cancel)
        self.assertEqual(cm.exception.category, "cancelled")
        self.assertLess(time.time() - t0, 10)


if __name__ == "__main__":
    unittest.main()
