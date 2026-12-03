"""Offline tests: the saved file is named after the title, through download() against the fixture server."""
import os
import tempfile
import threading
import unittest

import core
import test_fixtures as fx

BASE = None


def setUpModule():
    global BASE
    BASE = fx.ensure_server()


class SavedName(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp(dir=fx.TMP)

    def save(self, title, page="video.html", pick=lambda v: v.formats[0]):
        v = core.analyse(BASE + page)
        v.title = title
        return os.path.basename(core.download(v, pick(v), self.folder, lambda p: None, threading.Event()))

    def test_normal_title(self):
        self.assertEqual(self.save("My Holiday"), "My Holiday.mp4")

    def test_slash_becomes_dash(self):
        self.assertEqual(self.save("AC/DC Live"), "AC-DC Live.mp4")

    def test_empty_or_blank_title_uses_the_engines_name(self):
        for title in ("", " \x00 ", "...", " . "):
            with self.subTest(title=title):
                name = self.save(title)
                self.assertTrue(name.endswith(".mp4") and len(name) > 4, name)
                self.assertFalse(name.startswith("."), name)

    def test_url_title_uses_the_engines_name(self):
        for title in ("http://x.test/a", "  https://x.test/a"):
            with self.subTest(title=title):
                self.assertNotIn("x.test", self.save(title))

    def test_leading_dots_stripped_and_percent_kept(self):
        self.assertEqual(self.save("  ..100% Live\x00  "), "100% Live.mp4")
        self.assertEqual(self.save("%(title)s %d"), "%(title)s %d.mp4")

    def test_whitespace_between_leading_dots_is_stripped_too(self):
        self.assertEqual(self.save(". . x"), "x.mp4")
        self.assertEqual(self.save(".\t. .y"), "y.mp4")

    def test_trim_leaves_no_trailing_space(self):
        stem = os.path.splitext(self.save("a" * 149 + " b"))[0]  # byte 150 is the space
        self.assertEqual(stem, "a" * 149)

    def test_long_multibyte_title_is_trimmed_to_150_bytes_on_a_character_boundary(self):
        stem = os.path.splitext(self.save("é" * 100))[0]  # 200 bytes
        self.assertEqual(stem, "é" * 75)
        stem = os.path.splitext(self.save("a" + "é" * 100))[0]  # 151st byte would split a character
        self.assertEqual(stem.encode(), ("a" + "é" * 74).encode())
        self.assertLessEqual(len(stem.encode()), 150)

    def test_second_download_of_the_same_title_gets_a_number(self):
        self.assertEqual([self.save("Twice"), self.save("Twice")], ["Twice.mp4", "Twice (2).mp4"])

    def test_normalized_format_uses_the_inferred_container(self):
        self.assertEqual(self.save("Opaque", "player_vid.html"), "Opaque.mp4")

    def test_merged_pair_and_mp3_conversion_use_the_title(self):
        self.assertEqual(self.save("Pair", "dash/m.mpd"), "Pair.mp4")
        mp3 = lambda v: next(f for f in v.formats if f.convert == "mp3")  # noqa: E731
        self.assertEqual(self.save("Pair", "dash/m.mpd", mp3), "Pair.mp3")


if __name__ == "__main__":
    unittest.main()
