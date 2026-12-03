"""Offline tests: which Format the details page pre-selects."""
import unittest

from formats import Format, default_format


def video(height, id=None):
    return Format(id=id or f"v{height}", kind="video+audio", container="mp4", height=height)


def audio(id="a", height=None):
    return Format(id=id, kind="audio-only", container="mp3", height=height, convert="mp3")


def default_id(formats):
    return default_format(formats).id


class DefaultFormatTests(unittest.TestCase):
    def test_720_is_chosen_among_higher_and_lower(self):
        self.assertEqual(default_id([video(1080), video(720), video(480)]), "v720")

    def test_no_720_takes_the_closest_height_below(self):
        self.assertEqual(default_id([video(1080), video(480), video(360)]), "v480")

    def test_all_above_720_takes_the_lowest(self):
        self.assertEqual(default_id([video(1440), video(1080)]), "v1080")

    def test_audio_rows_are_never_chosen_even_with_a_height(self):
        self.assertEqual(default_id([audio("a720", 720), video(1080), audio("m4a", 480)]), "v1080")

    def test_source_rows_without_a_height_are_skipped_when_a_height_exists(self):
        self.assertEqual(default_id([video(None, "src"), video(1080), video(720)]), "v720")

    def test_no_heights_takes_the_first_row(self):
        self.assertEqual(default_id([video(None, "src"), audio()]), "src")

    def test_empty_list_has_no_default(self):
        self.assertIsNone(default_format([]))


if __name__ == "__main__":
    unittest.main()
