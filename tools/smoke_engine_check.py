"""The GUI smoke's daily Engine update check: when it runs, when it offers Update, and when it stays quiet.

Called by tools/gui_smoke.py; not run on its own. The check itself is faked: no run of the smoke touches GitHub.
"""
import os
import pathlib
import tempfile

import app
import core
import settings


def flow(smoke, w, spin):
    check, today = smoke.check, settings.settings_path()
    calls, answer = [], [core.UpdateCheck(True, "2099.01.01")]
    core.newer_engine = lambda: calls.append(1) or answer[0]

    def launch(busy=False):
        """A new window after a launch, with what it tells the user (toasts) and how many checks it ran."""
        calls.clear()
        shown, win = [], app.Window(smoke)
        win.toast = lambda *a: shown.append(a[:2])
        win.engine_busy(busy)
        smoke.wait_for(lambda: calls)
        spin(0.5)
        return win, shown

    pathlib.Path(today).unlink(missing_ok=True)
    win, shown = launch()
    check(shown == [("A newer engine is available", "Update")], "a newer Engine is offered with Update")
    check(settings.engine_checked_today(), "an answered check is remembered")
    win.engine_busy(False)
    pressed = []
    real, app.Window.update_engine = app.Window.update_engine, lambda self: pressed.append(1)
    w.get_application().activate_action("update-engine", None)
    app.Window.update_engine = real
    check(pressed, "the menu's Update engine is what Update runs")

    _, shown = launch()
    check(not calls and not shown, "a check time of today means no check")

    pathlib.Path(today).unlink()
    answer[0] = core.UpdateCheck(True, None)
    _, shown = launch()
    check(calls and not shown and settings.engine_checked_today(), "an up-to-date Engine shows no toast")

    pathlib.Path(today).unlink()
    answer[0] = core.UpdateCheck(False, None)
    _, shown = launch()
    check(calls and not shown and not settings.engine_checked_today(), "a failed check shows nothing, not remembered")

    pathlib.Path(today).unlink(missing_ok=True)
    answer[0] = core.UpdateCheck(True, "2099.01.01")
    _, shown = launch(busy=True)
    check(not shown, "no toast while an Engine update is under way")

    # a first-run launch (no Engine yet) downloads it and does not check
    data, core.ensure_engine = os.environ["VDL_DATA_DIR"], lambda on_progress: on_progress(100)
    os.environ["VDL_DATA_DIR"] = tempfile.mkdtemp(prefix="vdl-smoke-fresh-")
    pathlib.Path(today).unlink(missing_ok=True)
    calls.clear()
    app.Window(smoke)
    spin(1)
    os.environ["VDL_DATA_DIR"] = data
    check(not calls, "a first-run launch means no check")
