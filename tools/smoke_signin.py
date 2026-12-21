"""The GUI smoke's Browser sign-in flow: error page and failed Download queue row actions.

Called by tools/gui_smoke.py; not run on its own. Never reads a real browser: the pressed button meets a fake Engine.
"""
import dataclasses
import os
import shutil

import app
import test_fixtures as fx
from smoke_find_video import find


def _enqueue_failing(smoke, w, video, fmt, make_error):
    """Queue video/fmt with a faked core.download that raises make_error(video, tmp); returns the row."""
    real_download = app.core.download
    seen = []

    def fail(v, f, folder, progress, cancel, tmp=None):
        left = tmp or os.path.join(folder, ".vdl-row-signin")
        os.makedirs(left, exist_ok=True)
        seen.append((v.request_context.browser if v.request_context else None, tmp))
        err = make_error(v, left)
        err.partial_dir = left
        raise err

    app.core.download = fail
    w.enqueue(video, fmt, w.folder)
    row = w.rows.get_last_child()
    smoke.check(smoke.wait_for(row.retry.get_visible), "queued row failed")
    return row, seen, real_download


def row_flow(smoke, w, base, reach):
    check = smoke.check
    real_download = app.core.download
    w.clear_finished()
    sample = app.core.analyse(base + "dash/m.mpd")
    fmt = next(f for f in sample.formats if f.convert == "mp3")  # Audio-only format exercises the same path

    # forbidden row: Update engine + Retry, entry summary shows "<message> — <detail>"
    os.environ["VDL_BROWSER"] = "google-chrome"
    forbidden_row, _, _ = _enqueue_failing(
        smoke, w, dataclasses.replace(sample), fmt,
        lambda v, left: app.core.AppError("forbidden", "HTTP Error 403: Forbidden"))
    app.core.download = real_download
    check(forbidden_row.update.get_visible() and forbidden_row.retry.get_visible(),
          "forbidden row shows Update engine and Retry")
    check(not forbidden_row.signin.get_visible(), "forbidden row has no Browser sign-in button")
    check(forbidden_row.summary.get_subtitle() == "The site blocked this download. — HTTP Error 403: Forbidden",
          "entry summary shows message — detail for forbidden")

    # login_required row with empty detail: summary shows message only (no trailing dash)
    os.environ["VDL_BROWSER"] = "lynx"
    no_browser_row, _, _ = _enqueue_failing(
        smoke, w, dataclasses.replace(sample), fmt,
        lambda v, left: app.core.AppError("login_required"))
    app.core.download = real_download
    check(no_browser_row.summary.get_subtitle() == app.core.MESSAGES["login_required"][0],
          "entry summary has no trailing dash when detail is empty")
    check(not no_browser_row.signin.get_visible(), "login_required row hides Browser sign-in without a browser")

    # login_required row when Chrome is detected: retries in place, preserves partial, carries browser
    os.environ["VDL_BROWSER"] = "google-chrome"
    mode = ["login_required"]
    other_video = dataclasses.replace(sample)
    row, seen, _ = _enqueue_failing(
        smoke, w, dataclasses.replace(sample), fmt,
        lambda v, left: app.core.AppError(
            mode[0],
            "YouTube asked to confirm you're not a bot" if mode[0] == "login_required" else "",
            browser=v.request_context.browser if v.request_context else None))
    try:
        partial_before = row.partial
        rows_before = len(list(w.rows))
        check(row.signin.get_visible() and row.signin.get_label() == "Try with Chrome sign-in",
              "login_required row offers Try with Chrome sign-in")
        check(row.summary.get_subtitle() ==
              f"{app.core.MESSAGES['login_required'][0]} — YouTube asked to confirm you're not a bot",
              "entry summary shows message — detail for login_required")
        w.toggle_downloads()
        reach(w, "downloads", "downloads-signin")

        # press Try with Chrome sign-in: retries same row in place, hides button, keeps partial & sets browser
        mode[0] = "login_required"
        row.signin.emit("clicked")
        check(row.stats.get_label() == "Waiting", "row sign-in moves row back to waiting")
        check(len(list(w.rows)) == rows_before, "row sign-in retries same row in place")
        check(not row.signin.get_visible() and not row.retry.get_visible(), "row sign-in hides buttons at once")
        check(smoke.wait_for(lambda: len(seen) >= 2 and row.retry.get_visible()), "second login_required finishes")
        check(seen[0] == (None, None) and seen[1] == ("chrome", partial_before),
              "row sign-in passes chrome and keeps partial folder")
        check(not row.signin.get_visible(), "row sign-in stays hidden after repeated login_required")
        check(row.retry.get_visible(), "Retry stays visible after repeated login_required")
        check(other_video.request_context is None, "row sign-in never mutates another video")

        # Retry after browser_signin_failed stays visible and keeps carrying browser
        mode[0] = "browser_signin_failed"
        row.retry.emit("clicked")
        check(smoke.wait_for(lambda: len(seen) >= 3 and row.retry.get_visible()), "browser_signin_failed finishes")
        check(seen[2][0] == "chrome", "Retry keeps carrying chrome")
        check(row.item.error.category == "browser_signin_failed"
              and row.item.error.message == "Couldn't use Chrome's sign-in.",
              "row reports browser_signin_failed with browser name")
        check(not row.signin.get_visible() and row.retry.get_visible(),
              "browser_signin_failed row hides Browser sign-in and keeps Retry")
        row.retry.emit("clicked")
        check(smoke.wait_for(lambda: len(seen) >= 4 and row.retry.get_visible()), "Retry after browser_signin_failed")
        check(seen[3][0] == "chrome", "Retry after browser_signin_failed still carries chrome")

        # video already analysed with Browser sign-in hides row button from the start
        already = dataclasses.replace(sample, request_context=app.core.RequestContext(browser="chrome"))
        already_row, _, _ = _enqueue_failing(
            smoke, w, already, fmt,
            lambda v, left: app.core.AppError("login_required", "HTTP Error 401: Unauthorized"))
        check(not already_row.signin.get_visible(),
              "row whose Find video used Browser sign-in hides the button")
        check(already_row.retry.get_visible(), "such a row still offers Retry")
    finally:
        app.core.download = real_download
        shutil.rmtree(os.path.join(w.folder, ".vdl-row-signin"), ignore_errors=True)
        w.clear_finished()
        w.reset()


def flow(smoke, w, base, reach):
    check = smoke.check
    page = base + "signin-test"
    old_browser = os.environ.pop("VDL_BROWSER", None)
    try:
        # no supported browser detected: no Browser sign-in button on login_required
        os.environ["VDL_BROWSER"] = "lynx"
        with fx.fake_engine(stderr="ERROR: [youtube] abc: HTTP Error 401: Unauthorized\n"):
            find(w, page)
            reach(w, "error")
        check(w.error_page.get_title() == app.core.MESSAGES["login_required"][0],
              "401 error shows login_required message")
        check(not w.error_action.get_visible(), "sign-in error: no button without a supported browser")

        # supported browser detected: button offers Try with Chrome sign-in, then hides after one try
        os.environ["VDL_BROWSER"] = "google-chrome"
        with fx.fake_engine(stderr="ERROR: [youtube] abc: Sign in to confirm you're not a bot.\n"):
            find(w, page)
            reach(w, "error", "error-signin")
        check(w.error_action.get_visible() and w.error_action.get_label() == "Try with Chrome sign-in",
              "sign-in error: offers Try with Chrome sign-in")
        with fx.fake_engine(stderr="ERROR: [youtube] abc: HTTP Error 401: Unauthorized\n") as calls:
            w.error_action.emit("clicked")
            check(w.stack.get_visible_child_name() == "analysing", "Try with Chrome sign-in analyses again")
            reach(w, "error", "error-signin-again")
        check(calls() and "--cookies-from-browser chrome" in calls()[0], "the Engine was asked to read Chrome")
        check(not w.error_action.get_visible(), "sign-in error after a Browser sign-in: no button")

        # browser_signin_failed: advice-only, no Browser sign-in or retry button
        with fx.fake_engine(stderr="ERROR: [youtube] abc: HTTP Error 401: Unauthorized\n"):
            find(w, page)
            reach(w, "error")
        with fx.fake_engine(stderr="ERROR: could not find chrome cookies database\n"):
            w.error_action.emit("clicked")
            reach(w, "error", "error-browser-signin-failed")
        check(w.error_page.get_title() == "Couldn't use Chrome's sign-in.",
              "browser_signin_failed names the browser")
        check(not w.error_action.get_visible(), "browser_signin_failed has no action button")
        check("Open Chrome, sign in to the site, then try again." in (w.error_page.get_description() or ""),
              "browser_signin_failed shows advice")

        row_flow(smoke, w, base, reach)
    finally:
        if old_browser is not None:
            os.environ["VDL_BROWSER"] = old_browser
        else:
            os.environ.pop("VDL_BROWSER", None)
    w.reset()
