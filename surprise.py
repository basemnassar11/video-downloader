"""Surprise me wiring for the Video Downloader window: search the pasted page, offer a pick, Skip for another.

Presentation only, like app.py; the search itself is discovery.py.
"""
import random
import threading

from gi.repository import GLib

import core
import discovery
from background import background


def start(win):
    """Collect Candidate pages from the pasted Page URL and show the first Surprise pick."""
    url = win.entry.get_text().strip()
    if url:
        win.retry = lambda: start(win)
        search(win, lambda: discovery.Searcher(discovery.collect_candidates(url), core.analyse, random.Random()))


def skip(win):
    """Another pick from the same Candidate pages, with a fresh budget."""
    win.retry = lambda: skip(win)
    search(win, lambda: win.searcher)


def search(win, get_searcher):
    if win.cancel:
        win.cancel.set()  # as in analyse: never leave an earlier search running unseen
    win.cancel = token = threading.Event()
    win.analysing_page.set_title("Looking for a video…")
    win.show("analysing")
    current = lambda: win.cancel is token and not token.is_set()  # noqa: E731

    def checking(n, limit):
        GLib.idle_add(lambda: current() and win.analysing_page.set_title(f"Checking video {n} of {limit}…"))

    def find():
        searcher = get_searcher()
        return searcher, searcher.next_pick(token, checking)

    def done(found):
        if current():
            win.searcher = found[0]
            win.got_video(found[1])
            win.skip_button.set_visible(True)  # got_video hides it for ordinary analysis
    background(find, done=done, fail=lambda e: current() and win.fail(e))
