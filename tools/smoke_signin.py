"""The GUI smoke's Browser sign-in flow: the sign-in error page's button, driven through the real window.

Called by tools/gui_smoke.py; not run on its own. Never reads a real browser: the pressed button meets a fake Engine.
"""
import os

import test_fixtures as fx


def flow(smoke, w, base, run, reach):
    check, forbidden = smoke.check, base + "forbidden/page"

    os.environ["VDL_BROWSER"] = "lynx"  # a browser the Engine can't read
    run(w, forbidden, "error")
    check(not w.error_action.get_visible(), "sign-in error: no button without a supported browser")

    os.environ["VDL_BROWSER"] = "google-chrome"
    run(w, forbidden, "error", "error-signin")
    check(w.error_action.get_visible() and w.error_action.get_label() == "Try with Chrome sign-in",
          "sign-in error: offers Try with Chrome sign-in")
    with fx.fake_engine(stderr="ERROR: [generic] page: HTTP Error 403: Forbidden\n") as calls:
        w.error_action.emit("clicked")
        check(w.stack.get_visible_child_name() == "analysing", "Try with Chrome sign-in analyses again")
        reach(w, "error", "error-signin-again")
    check(calls() and "--cookies-from-browser chrome" in calls()[0], "the Engine was asked to read Chrome")
    check(not w.error_action.get_visible(), "sign-in error after a Browser sign-in: no button")
    del os.environ["VDL_BROWSER"]
    w.reset()
