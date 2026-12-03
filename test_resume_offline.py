"""Offline tests: a failed download keeps its partial files and a download given that folder continues from them."""
import os
import tempfile
import threading
import unittest

import core
import test_fixtures as fx

BASE = None
DROP = 20000  # bytes the fixture server sends before it drops the connection


def setUpModule():
    global BASE
    BASE = fx.ensure_server()


def hidden_folders(folder):
    return [n for n in os.listdir(folder) if n.startswith(".vdl-")]


class Resume(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(dir=fx.TMP)
        self.video = core.analyse(BASE + "resume.html")
        self.addCleanup(setattr, fx.Handler, "resume_drop", 0)

    def interrupted(self):
        fx.Handler.resume_drop = DROP
        with self.assertRaises(Exception) as cm:
            core.download(self.video, self.video.formats[0], self.folder, lambda p: None, threading.Event())
        fx.Handler.resume_drop = 0
        return cm.exception

    def test_a_failed_download_keeps_its_folder_and_partial_files(self):
        error = self.interrupted()
        [tmp] = hidden_folders(self.folder)
        self.assertEqual(error.partial_dir, os.path.join(self.folder, tmp))
        self.assertTrue(any(n.endswith(".part") for n in os.listdir(error.partial_dir)))
        self.assertEqual([n for n in os.listdir(self.folder) if n != tmp], [])

    def test_a_download_given_that_folder_continues_and_finishes_complete(self):
        tmp = self.interrupted().partial_dir
        fx.Handler.resume_ranges.clear()
        path = core.download(self.video, self.video.formats[0], self.folder, lambda p: None, threading.Event(), tmp)
        [rng] = fx.Handler.resume_ranges  # the Engine asked only for what was missing, from part-way in
        self.assertTrue(0 < int(rng[len("bytes="):-1]) <= DROP)
        self.assertEqual(os.path.getsize(path), os.path.getsize(os.path.join(fx.WWW, "clip.mp4")))
        self.assertEqual(fx.streams(path), ["audio", "video"])
        self.assertEqual(os.listdir(self.folder), [os.path.basename(path)])  # success removes the folder

    def test_cancelling_a_retry_removes_the_folder(self):
        tmp = self.interrupted().partial_dir
        cancel = threading.Event()
        cancel.set()
        with self.assertRaises(core.AppError) as cm:
            core.download(self.video, self.video.formats[0], self.folder, lambda p: None, cancel, tmp)
        self.assertEqual(cm.exception.category, "cancelled")
        self.assertEqual(os.listdir(self.folder), [])

    def test_a_retry_that_fails_again_keeps_the_same_folder(self):
        tmp = self.interrupted().partial_dir
        fx.Handler.resume_drop = DROP
        with self.assertRaises(Exception) as cm:
            core.download(self.video, self.video.formats[0], self.folder, lambda p: None, threading.Event(), tmp)
        self.assertEqual(cm.exception.partial_dir, tmp)
        self.assertEqual(len(hidden_folders(self.folder)), 1)


if __name__ == "__main__":
    unittest.main()
