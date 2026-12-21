"""Local conversion through convert.probe and convert.to_audio, on clips built here with ffmpeg."""
import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
from unittest import mock

import convert
import core

NEEDS = unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs ffmpeg and ffprobe")
LAVFI = ("-f", "lavfi", "-i", "testsrc=duration=2:size=160x120:rate=25")
SINE = ("-f", "lavfi", "-i", "sine=duration=2")


def ffmpeg_clip(path, *args):
    """Build the media file at path with ffmpeg."""
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *args, path], check=True)
    return path


def codec_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name",
                          "-of", "json", path], capture_output=True, text=True, check=True).stdout
    return json.loads(out)["streams"][0]["codec_name"]


def bit_rate_of(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=bit_rate",
                          "-of", "json", path], capture_output=True, text=True, check=True).stdout
    return int(json.loads(out)["streams"][0]["bit_rate"])


def fingerprint(path):
    """What would change if the file were modified: its bytes and modification time."""
    with open(path, "rb") as f:
        return f.read(), os.stat(path).st_mtime_ns


def leftovers(folder):
    return sorted(os.listdir(folder))


@NEEDS
class LocalConversion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.src = tempfile.mkdtemp(prefix="vdl-convert-src-")
        cls.clip = ffmpeg_clip(os.path.join(cls.src, "clip.mp4"), *LAVFI, *SINE, "-c:v", "libx264", "-c:a", "aac",
                               "-shortest")
        cls.low_aac = ffmpeg_clip(os.path.join(cls.src, "low.m4a"), *SINE, "-c:a", "aac", "-b:a", "64k")
        cls.mp3 = ffmpeg_clip(os.path.join(cls.src, "tune.mp3"), *SINE, "-c:a", "libmp3lame", "-b:a", "96k")
        cls.silent = ffmpeg_clip(os.path.join(cls.src, "silent.mp4"), *LAVFI, "-c:v", "libx264")
        cls.junk = os.path.join(cls.src, "junk.mp4")
        with open(cls.junk, "wb") as f:
            f.write(b"this is not media\n" * 50)
        cls.long = ffmpeg_clip(os.path.join(cls.src, "long.wav"), "-f", "lavfi", "-i",
                               "sine=duration=3600:sample_rate=8000", "-c:a", "pcm_s16le")  # ~6 s to convert
        cls.named = ffmpeg_clip(os.path.join(cls.src, "-clip ünï.mp4"), *LAVFI, *SINE, "-c:v", "libx264",
                                "-shortest")
        cls.addClassCleanup(shutil.rmtree, cls.src, ignore_errors=True)

    def setUp(self):
        self.folder = tempfile.mkdtemp(prefix="vdl-convert-out-")
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)
        self.reports = []

    def convert(self, path, ext="mp3", cancel=None):
        return convert.to_audio(path, ext, self.folder, self.reports.append, cancel or threading.Event())

    def test_probe_reads_the_length_and_the_sound(self):
        duration, codec = convert.probe(self.clip)
        self.assertAlmostEqual(duration, 2, delta=0.3)
        self.assertEqual(codec, "aac")

    def test_a_clip_with_no_sound_is_no_audio(self):
        for call in (lambda: convert.probe(self.silent), lambda: self.convert(self.silent)):
            with self.subTest(), self.assertRaises(core.AppError) as cm:
                call()
            self.assertEqual(cm.exception.category, "no_audio")
        self.assertEqual(leftovers(self.folder), [])

    def test_a_file_that_is_not_media_is_unreadable_with_the_reason(self):
        with self.assertRaises(core.AppError) as cm:
            self.convert(self.junk)
        self.assertEqual(cm.exception.category, "unreadable_file")
        self.assertTrue(cm.exception.detail)
        self.assertEqual(leftovers(self.folder), [])

    def test_a_file_that_is_not_there_is_unreadable(self):
        with self.assertRaises(core.AppError) as cm:
            convert.probe(os.path.join(self.src, "gone.mp4"))
        self.assertEqual(cm.exception.category, "unreadable_file")

    def test_mp3_output_is_named_after_the_source_and_is_mp3(self):
        saved = self.convert(self.clip)
        self.assertEqual(saved, os.path.join(self.folder, "clip.mp3"))
        self.assertEqual(codec_of(saved), "mp3")
        self.assertEqual(leftovers(self.folder), ["clip.mp3"])  # the temp folder is gone

    def test_m4a_from_an_aac_source_is_a_stream_copy(self):
        saved = self.convert(self.low_aac, "m4a")
        self.assertEqual(os.path.basename(saved), "low.m4a")
        self.assertEqual(codec_of(saved), "aac")
        self.assertAlmostEqual(bit_rate_of(saved), bit_rate_of(self.low_aac), delta=8000)  # re-encoding would be 192k
        self.assertLess(bit_rate_of(saved), 100_000)  # a re-encode at 192k would be well over

    def test_m4a_from_a_non_aac_source_is_aac_at_192k(self):
        saved = self.convert(self.mp3, "m4a")
        self.assertEqual(os.path.basename(saved), "tune.m4a")
        self.assertEqual(codec_of(saved), "aac")
        self.assertGreater(bit_rate_of(saved), 110_000)  # a sine encodes under 192k, but well over the 96k source
        self.assertEqual(leftovers(self.folder), ["tune.m4a"])

    def test_m4a_from_a_video_with_aac_sound_is_m4a(self):
        saved = self.convert(self.clip, "m4a")
        self.assertEqual((os.path.basename(saved), codec_of(saved)), ("clip.m4a", "aac"))

    def test_an_m4a_in_the_save_folder_converts_to_a_second_name_and_the_source_is_untouched(self):
        own = shutil.copy(self.low_aac, self.folder)
        before = fingerprint(own)
        saved = self.convert(own, "m4a")
        self.assertEqual(os.path.basename(saved), "low (2).m4a")
        self.assertEqual(leftovers(self.folder), ["low (2).m4a", "low.m4a"])
        self.assertEqual(fingerprint(own), before)

    def test_progress_never_goes_backwards_and_ends_at_100(self):
        self.convert(self.clip)
        percents = [p.percent for p in self.reports]
        self.assertTrue(percents and all(p is not None for p in percents))
        self.assertEqual(percents, sorted(percents))
        self.assertEqual(percents[-1], 100)
        self.assertTrue(all(p.phase == "converting" and 0 <= p.percent <= 100 for p in self.reports))

    def test_cancel_mid_run_raises_cancelled_and_leaves_nothing(self):
        cancel = threading.Event()
        convert_progress = []

        def on_progress(p):
            convert_progress.append(p)
            if p.percent:  # the encoder is running
                cancel.set()
        with self.assertRaises(core.AppError) as cm:
            convert.to_audio(self.long, "mp3", self.folder, on_progress, cancel)
        self.assertEqual(cm.exception.category, "cancelled")
        self.assertLess(convert_progress[-1].percent, 100)
        self.assertEqual(leftovers(self.folder), [])

    def test_cancelled_before_it_starts_runs_nothing(self):
        cancel = threading.Event()
        cancel.set()
        with self.assertRaises(core.AppError) as cm, mock.patch("subprocess.Popen") as popen:
            self.convert(self.clip, cancel=cancel)
        self.assertEqual(cm.exception.category, "cancelled")
        popen.assert_not_called()
        self.assertEqual(leftovers(self.folder), [])

    def test_the_source_is_never_modified(self):
        before = fingerprint(self.clip)
        self.convert(self.clip)
        self.assertEqual(fingerprint(self.clip), before)

    def test_converting_into_the_sources_own_folder_leaves_the_source_alone(self):
        folder = tempfile.mkdtemp(prefix="vdl-convert-same-")
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        own = shutil.copy(self.clip, folder)
        before = fingerprint(own)
        convert.to_audio(own, "mp3", folder, lambda p: None, threading.Event())
        self.assertEqual(leftovers(folder), ["clip.mp3", "clip.mp4"])
        self.assertEqual(fingerprint(own), before)

    def test_a_second_conversion_never_overwrites_the_first(self):
        first, second = self.convert(self.clip), self.convert(self.clip)
        self.assertEqual((os.path.basename(first), os.path.basename(second)), ("clip.mp3", "clip (2).mp3"))

    def test_a_source_named_with_a_leading_dash_and_accents_converts(self):
        saved = self.convert(self.named)
        self.assertEqual(os.path.basename(saved), "-clip ünï.mp3")
        self.assertEqual(codec_of(saved), "mp3")

    def test_a_relative_path_converts_and_the_name_is_taken_from_it(self):
        old = os.getcwd()
        os.chdir(self.src)
        self.addCleanup(os.chdir, old)
        self.assertEqual(os.path.basename(self.convert("./-clip ünï.mp4")), "-clip ünï.mp3")

    def test_an_unwritable_save_folder_is_save_failed(self):
        with self.assertRaises(core.AppError) as cm:
            convert.to_audio(self.clip, "mp3", os.path.join(self.folder, "missing"), lambda p: None,
                             threading.Event())
        self.assertEqual(cm.exception.category, "save_failed")

    def test_a_full_disk_mid_run_is_save_failed_with_its_reason(self):
        fake = tempfile.mkdtemp(prefix="vdl-convert-bin-")
        self.addCleanup(shutil.rmtree, fake, ignore_errors=True)
        ffmpeg = os.path.join(fake, "ffmpeg")
        with open(ffmpeg, "w") as f:
            f.write("#!/bin/sh\necho 'out.mp3: No space left on device' >&2\nexit 1\n")
        os.chmod(ffmpeg, 0o755)
        with mock.patch.dict(os.environ, {"PATH": fake + os.pathsep + os.environ["PATH"]}):
            with self.assertRaises(core.AppError) as cm:
                self.convert(self.clip)
        self.assertEqual((cm.exception.category, cm.exception.detail),
                         ("save_failed", "out.mp3: No space left on device"))
        self.assertEqual(leftovers(self.folder), [])

    def test_a_conversion_starts_its_progress_at_0_so_a_retry_starts_again(self):
        with mock.patch("convert.probe", side_effect=core.AppError("no_audio")), self.assertRaises(core.AppError):
            self.convert(self.clip)
        self.assertEqual([(p.percent, p.phase) for p in self.reports], [(0, "converting")])

    def test_ffmpeg_failing_mid_run_is_unreadable_with_its_reason(self):
        fake = tempfile.mkdtemp(prefix="vdl-convert-bin-")
        self.addCleanup(shutil.rmtree, fake, ignore_errors=True)
        ffmpeg = os.path.join(fake, "ffmpeg")
        with open(ffmpeg, "w") as f:
            f.write("#!/bin/sh\necho 'Conversion failed: boom' >&2\nexit 1\n")
        os.chmod(ffmpeg, 0o755)
        with mock.patch.dict(os.environ, {"PATH": fake + os.pathsep + os.environ["PATH"]}):
            with self.assertRaises(core.AppError) as cm:
                self.convert(self.clip)
        self.assertEqual((cm.exception.category, cm.exception.detail), ("unreadable_file", "Conversion failed: boom"))
        self.assertEqual(leftovers(self.folder), [])


class MissingTools(unittest.TestCase):
    def test_with_no_ffmpeg_or_ffprobe_on_the_path_both_calls_say_ffmpeg_missing(self):
        empty = tempfile.mkdtemp(prefix="vdl-convert-empty-")
        self.addCleanup(shutil.rmtree, empty, ignore_errors=True)
        with mock.patch.dict(os.environ, {"PATH": empty}):
            for call in (lambda: convert.probe("/x.mp4"),
                         lambda: convert.to_audio("/x.mp4", "mp3", empty, lambda p: None, threading.Event())):
                with self.subTest(), self.assertRaises(core.AppError) as cm:
                    call()
                self.assertEqual(cm.exception.category, "ffmpeg_missing")
        self.assertEqual(os.listdir(empty), [])


if __name__ == "__main__":
    unittest.main()
