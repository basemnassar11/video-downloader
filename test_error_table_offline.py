"""The error category table: every category has a message, a remedy kind and advice that never names a button.

The error page shows a button for any remedy kind (labelled from REMEDY_LABELS) and the advice when there is none;
a download row shows the advice.
"""
import unittest

import core
from engine import MESSAGES, REMEDY_LABELS, AppError


class ErrorTable(unittest.TestCase):
    def test_every_category_has_a_message_a_known_remedy_and_advice_that_is_not_a_button_label(self):
        labels = {label.lower() for label in REMEDY_LABELS.values()}
        for category, (message, remedy, advice) in MESSAGES.items():
            with self.subTest(category):
                self.assertTrue(message)
                self.assertIn(remedy, (None, *REMEDY_LABELS))
                self.assertTrue(advice)
                self.assertNotIn(advice.strip(" .").lower(), labels)

    def test_the_remedies_are_the_ones_the_error_page_always_offered(self):
        remedies = {c: m[1] for c, m in MESSAGES.items() if m[1]}
        self.assertEqual(remedies, {"forbidden": "update_engine", "engine_outdated": "update_engine",
                                    "engine_error": "update_engine", "engine_missing": "setup", "network": "retry"})
        self.assertEqual(REMEDY_LABELS, {"retry": "Retry", "update_engine": "Update engine", "setup": "Set up"})

    def test_forbidden_says_the_site_blocked_the_download_and_offers_update_engine(self):
        self.assertEqual(MESSAGES["forbidden"], ("The site blocked this download.", "update_engine",
                                                 "Update the engine, then try again."))
        self.assertEqual(AppError("forbidden", "HTTP Error 403: Forbidden").row_text(),
                         "The site blocked this download.\nHTTP Error 403: Forbidden\n"
                         "Update the engine, then try again.")

    def test_a_file_that_cant_be_converted_says_so_and_offers_no_remedy_to_try(self):
        self.assertEqual(MESSAGES["no_audio"], ("That file has no sound to convert.", None,
                                                "Choose a video or audio file with sound."))
        self.assertEqual(MESSAGES["unreadable_file"], ("Couldn't read that file.", None,
                                                       "It may be damaged, or in a format ffmpeg can't open."))
        self.assertEqual(AppError("unreadable_file", "Invalid data").row_text(),
                         "Couldn't read that file.\nInvalid data\nIt may be damaged, or in a format ffmpeg can't open.")

    def test_an_error_carries_its_categorys_message_remedy_and_advice(self):
        e = AppError("network", "boom")
        self.assertEqual((e.message, e.remedy, e.advice), MESSAGES["network"])
        self.assertIs(core.AppError, AppError)


class DownloadRowText(unittest.TestCase):
    def test_an_outdated_engine_gives_the_same_advice_as_the_error_page(self):
        self.assertEqual(AppError("engine_outdated").row_text(),
                         "The download engine couldn't read this site; it may be out of date.\n"
                         "Update the engine, then try again.")

    def test_a_failed_save_shows_its_detail_and_advice(self):
        self.assertEqual(AppError("save_failed", "No space left").row_text(),
                         "Couldn't save to that folder.\nNo space left\n"
                         "Choose a folder you can write to, with free space.")


if __name__ == "__main__":
    unittest.main()
