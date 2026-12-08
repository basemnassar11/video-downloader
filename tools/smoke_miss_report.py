"""The GUI smoke's Miss report flow: a failed Surprise search lists the Candidate pages it tried.

Called by tools/gui_smoke.py; not run on its own.
"""
import app
import smoke_hardening


def flow(smoke, w, base, reach):
    check = smoke.check
    real = app.core.analyse
    calls = []

    def two_misses_then_a_pick(url, cancel=None):
        """The first two tries miss; the third finds a pick; every try after it misses, so Skip fails."""
        calls.append(url)
        if len(calls) == 3:
            return real(url, cancel)  # the smoke searcher gives it a pick's ten-minute length
        raise app.core.AppError("no_video")
    app.core.analyse = two_misses_then_a_pick
    try:
        w.reset()
        w.entry.set_text(base + "misses.html")
        w.surprise()
        reach(w, "details", "surprise-misses-pick")  # two Misses, then a pick
        w.skip()
        reach(w, "error", "surprise-misses-error")  # five more Misses
        shown = smoke_hardening.shown_text(w.error_page, w.error_page.get_description())
        check(w.error_page.get_title() == app.core.MESSAGES["no_surprise"][0], "a failed search keeps its message")
        check(shown.startswith("Tried on 127.0.0.1:"), "the Miss list names the site")
        check(shown.count(" · no video") == 5, "five recent Misses are listed")
        check("Earlier: 2 Misses · 2 no video" in shown, "the earlier Misses are summarised")
        check(not w.error_action.get_visible(), "a no_surprise error offers no remedy")
    finally:
        app.core.analyse = real
