"""Is there a newer Engine? Answered through core.newer_engine against the local fixture server and a fake Engine."""
import os
import unittest

import core
import test_fixtures as fx

BASE = None


def setUpModule():
    global BASE
    BASE = fx.ensure_server()


def check(released, local_version):
    """The check when the latest release is `released` and the local Engine prints `local_version`."""
    with fx.fake_engine(stdout=local_version + "\n", code=0):
        return core.newer_engine(BASE + "latest/" + released)


class NewerEngine(unittest.TestCase):
    def test_an_older_local_engine_gets_the_newer_version(self):
        self.assertEqual(check("2026.11.20", "2026.10.05"), (True, "2026.11.20"))
        self.assertEqual(check("2026.11.20.1", "2026.11.20"), (True, "2026.11.20.1"))

    def test_the_same_or_a_newer_engine_gets_nothing(self):
        for released, local in (("2026.11.20", "2026.11.20"), ("2026.11.20", "2026.11.21"),
                                ("2026.11.20", "2026.11.20.1"), ("2026.11.20", "2027.01.02")):
            with self.subTest(released=released, local=local):
                self.assertEqual(check(released, local), (True, None))

    def test_versions_compare_as_numbers_not_text(self):
        self.assertEqual(check("2026.11.20", "2026.9.30"), (True, "2026.11.20"))

    def test_a_missing_or_broken_engine_gets_nothing(self):
        with fx.fake_engine(stdout="not a version\n", code=0):
            self.assertEqual(core.newer_engine(BASE + "latest/2026.11.20"), (True, None))
        with fx.fake_engine(stdout="2026.10.05\n", code=0):
            os.unlink(core.engine_path())
            self.assertEqual(core.newer_engine(BASE + "latest/2026.11.20"), (True, None))

    def test_a_failed_check_gets_nothing_and_does_not_count(self):
        with fx.fake_engine(stdout="2026.10.05\n", code=0):
            for url in (BASE + "forbidden", BASE + "none.html", "http://127.0.0.1:1/latest/2026.11.20"):
                with self.subTest(url=url):
                    self.assertEqual(core.newer_engine(url), (False, None))


if __name__ == "__main__":
    unittest.main()
