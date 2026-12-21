"""Offline tests: the Format list and default the details page shows with Audio only, through core.analyse."""
import unittest

import core
import test_fixtures as fx

BASE = None


def setUpModule():
    global BASE
    BASE = fx.ensure_server()


def titles(formats):
    return [(f.kind, f.container, f.convert) for f in formats]


class AudioOnlyFormats(unittest.TestCase):
    """The DASH multi-resolution page (separate audio) and the plain single-file page, each in the three modes."""

    def test_dash_off_is_the_curated_list_with_the_paired_720p(self):
        v = core.analyse(BASE + "dash/multi.mpd")
        formats, default = core.shown(v, False, False)
        self.assertEqual(formats, v.formats)
        self.assertEqual((default.id, default.kind, default.height), ("1+3", "video-only-paired", 720))

    def test_dash_on_lists_only_audio_only_with_the_mp3_row_selected(self):
        formats, default = core.shown(core.analyse(BASE + "dash/multi.mpd"), False, True)
        self.assertEqual(titles(formats), [("audio-only", "m4a", None), ("audio-only", "mp3", "mp3"),
                                           ("audio-only", "m4a", "m4a")])
        self.assertIs(default, formats[1])

    def test_dash_on_with_show_all_keeps_the_curated_rows_first_without_repeating_the_audio_stream(self):
        v = core.analyse(BASE + "dash/multi.mpd")
        formats, default = core.shown(v, True, True)
        self.assertEqual(formats, core.shown(v, False, True)[0])
        self.assertEqual((default.convert, default.container), ("mp3", "mp3"))

    def test_plain_off_is_the_curated_list_with_the_video(self):
        v = core.analyse(BASE + "video.html")
        formats, default = core.shown(v, False, False)
        self.assertEqual(formats, v.formats)
        self.assertEqual((default.kind, default.container), ("video+audio", "mp4"))

    def test_plain_on_lists_only_the_conversion_rows_with_mp3_selected(self):
        formats, default = core.shown(core.analyse(BASE + "video.html"), False, True)
        self.assertEqual(titles(formats), [("audio-only", "mp3", "mp3"), ("audio-only", "m4a", "m4a")])
        self.assertIs(default, formats[0])

    def test_plain_on_with_show_all_adds_no_video_rows(self):
        v = core.analyse(BASE + "video.html")
        formats, default = core.shown(v, True, True)
        self.assertTrue(formats and all(f.kind == "audio-only" for f in formats))
        self.assertEqual(default.convert, "mp3")

    def test_show_all_alone_is_the_curated_list_then_the_raw_extras(self):
        v = core.analyse(BASE + "dash/multi.mpd")
        formats, default = core.shown(v, True, False)
        self.assertEqual(formats[:len(v.formats)], v.formats)
        self.assertEqual([f.kind for f in formats[len(v.formats):]], ["video-only"] * 3)
        self.assertEqual(default.id, "1+3")

    def test_raw_audio_streams_not_already_listed_come_after_the_curated_rows(self):
        raw = [core.Format(id=i, kind="audio-only", container="opus") for i in ("a1", "a2")]
        v = core.PrimaryVideo(title="t", page_url="u", engine_url="u", formats=[raw[0]], all_formats=raw)
        self.assertEqual(core.shown(v, True, True)[0], raw)
        self.assertEqual(core.shown(v, False, True)[0], raw[:1])


class HasSound(unittest.TestCase):
    def test_a_video_with_audio_has_sound(self):
        self.assertTrue(core.has_sound(core.analyse(BASE + "dash/multi.mpd")))
        self.assertTrue(core.has_sound(core.analyse(BASE + "video.html")))

    def test_a_video_whose_formats_are_all_video_only_has_no_sound(self):
        self.assertFalse(core.has_sound(core.analyse(BASE + "dash/silent.mpd")))

    def test_an_unknown_audio_codec_counts_as_sound(self):
        raw = [{"format_id": "v", "vcodec": "avc1", "acodec": "none"}, {"format_id": "d", "vcodec": "avc1"}]
        formats = [core.format_from_raw(f) for f in raw]
        v = core.PrimaryVideo(title="t", page_url="u", engine_url="u", all_formats=formats)
        self.assertTrue(core.has_sound(v))


if __name__ == "__main__":
    unittest.main()
