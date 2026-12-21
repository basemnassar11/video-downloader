"""The GUI smoke's Find video flow: the details page, its errors and the Update engine rerun, through the real window.

Called by tools/gui_smoke.py; not run on its own.
"""
import app


def find(w, url):
    """Find video on url, through the paste screen's button, not Surprise me."""
    w.reset()
    w.entry.set_text(url)
    w.entry.get_next_sibling().emit("clicked")


def flow(smoke, w, base, reach):
    check = smoke.check
    paste = w.entry.get_next_sibling()  # Find video, then Surprise me, in the paste screen's box
    check(paste.get_label() == "Find video" and paste.has_css_class("suggested-action"),
          "Find video is the paste screen's suggested button")
    check(paste.get_next_sibling().get_label() == "Surprise me" and not paste.get_next_sibling().has_css_class(
          "suggested-action"), "Surprise me sits beside it, not suggested")

    # Enter runs Find video: the page's Primary video, no Skip, even when it is shorter than 10 minutes
    w.reset()
    w.entry.set_text(base + "dash/m.mpd")
    w.entry.emit("activate")
    reach(w, "details", "find-details")
    check(not w.skip_button.get_visible(), "no Skip after Find video")
    check(w.video.page_url == base + "dash/m.mpd", "Find video offers the pasted page's own video")
    check((w.video.duration or 0) < app.core.SURPRISE_MIN_DURATION, "Find video has no 10-minute minimum")
    w.reset()
    w.entry.set_text(base + "listing.html")
    w.surprise()
    reach(w, "details")
    check(w.skip_button.get_visible(), "Skip shows after a Surprise pick")
    find(w, base + "dash/m.mpd")
    reach(w, "details")
    check(not w.skip_button.get_visible(), "Skip hides again after Find video")

    # errors: a malformed link, the Engine's own error over "no video", and Retry repeating Find video
    find(w, "not a link")
    reach(w, "error", "find-error-invalid")
    check(w.error_page.get_title() == app.core.MESSAGES["invalid_url"][0], "malformed link gives invalid_url")
    find(w, base + "forbidden/page")
    reach(w, "error")
    check(w.error_page.get_title() == app.core.MESSAGES["forbidden"][0],
          "a refused page shows the Engine's forbidden error, not 'no video'")
    check(w.error_action.get_visible() and w.error_action.get_label() == "Update engine",
          "forbidden error offers Update engine")
    find(w, "http://127.0.0.1:1/x")
    reach(w, "error", "find-error-network")
    check(w.error_action.get_visible() and w.error_action.get_label() == "Retry", "Find video error has Retry")
    w.error_action.emit("clicked")
    reach(w, "analysing")
    check(w.analysing_page.get_title() == "Looking for the video…", "Retry repeats Find video, not a search")
    reach(w, "error")

    # an outdated Engine: Update engine, and a successful update reruns the same Find video
    analyse, update = app.core.analyse, app.core.update_engine

    def outdated(url, cancel=None):
        raise app.core.AppError("engine_outdated")
    app.core.analyse = outdated
    find(w, base + "dash/m.mpd")
    reach(w, "error", "find-error-outdated")
    check(w.error_action.get_label() == "Update engine", "outdated Engine shows Update engine after Find video")
    app.core.analyse = analyse
    app.core.update_engine = lambda: "test"
    w.error_action.emit("clicked")
    reach(w, "details")
    check(not w.skip_button.get_visible() and w.video.page_url == base + "dash/m.mpd",
          "a successful update reruns the same Find video")
    app.core.update_engine = update

    # a second Find video cancels the first; Cancel on the Looking page goes back to the paste screen
    find(w, base + "slow.html")
    first = w.cancel
    w.entry.emit("activate")
    check(first.is_set() and w.cancel is not first, "second Find video cancels the first")
    w.cancel_work()
    reach(w, "entry")
