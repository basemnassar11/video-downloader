"""The GUI smoke's Show all formats flow: curated Formats first, raw extras after, curated default kept.

Called by tools/gui_smoke.py; not run on its own.
"""
import dataclasses
import pathlib

import app
import settings
import smoke_find_video
from gi.repository import Adw, Gtk


def format_rows(w):
    rows = []

    def walk(widget):
        child = widget.get_first_child()
        while child:
            if isinstance(child, Adw.ActionRow) and isinstance(child.get_activatable_widget(), Gtk.CheckButton):
                rows.append(child)
            walk(child)
            child = child.get_next_sibling()

    walk(w.formats)
    return rows


def selected_row(w):
    active = [row for row in format_rows(w) if row.get_activatable_widget().get_active()]
    return active[0] if len(active) == 1 else None


def paired_720_selected(w):
    row = selected_row(w)
    return (row is not None and row.get_title() == "720p · MP4" and "avc1 + mp4a" in (row.get_subtitle() or "")
            and w.choice is not None and w.choice.id == "1+3" and w.choice.kind == "video-only-paired")


def flow(smoke, w, base, reach, run):
    check = smoke.check
    curated = ["1080p · MP4", "720p · MP4", "480p · MP4", "Audio · M4A",
               "Audio · MP3 (converted)", "Audio · M4A (converted)"]
    extras = ["480p · MP4", "720p · MP4", "1080p · MP4"]

    smoke_find_video.find(w, base + "dash/multi.mpd")
    reach(w, "details")
    check([row.get_title() for row in format_rows(w)] == curated, "curated Formats are listed before Show all")
    check(paired_720_selected(w), "curated paired 720p is pre-selected")

    w.show_all.set_active(True)
    titles = [row.get_title() for row in format_rows(w)]
    check(titles == curated + extras, "Show all lists curated Formats then raw extras")
    check(titles.count("Audio · M4A (converted)") == 1 and "Audio · MP3 (converted)" in titles,
          "Show all keeps MP3 and M4A conversion rows without duplicates")
    check(paired_720_selected(w), "Show all keeps the curated paired 720p selected")
    check(w.download_button.get_sensitive(), "Show all keeps Download enabled")

    rows = format_rows(w)
    mp3 = next(row for row in rows if row.get_title() == "Audio · MP3 (converted)")
    mp3.get_activatable_widget().set_active(True)
    check(w.choice is not None and w.choice.convert == "mp3" and w.choice.id == "3",
          "Show all keeps the MP3 conversion selectable")
    raw_720 = next(row for row in rows if row.get_title() == "720p · MP4"
                   and "+ mp4a" not in (row.get_subtitle() or ""))
    raw_720.get_activatable_widget().set_active(True)
    check(w.choice is not None and w.choice.id == "1" and w.choice.kind == "video-only",
          "Show all keeps raw extras selectable")

    w.show_all.set_active(False)
    check([row.get_title() for row in format_rows(w)] == curated, "Show all off restores the curated list")
    check(paired_720_selected(w), "Show all off selects the curated paired 720p again")

    video = w.video
    w.got_video(dataclasses.replace(video, formats=[]))
    check(not w.download_button.get_sensitive(), "no curated Formats: Download disabled until Show all")
    w.show_all.set_active(True)
    check(w.download_button.get_sensitive() and w.choice is not None and w.choice.id == "1"
          and w.choice.height == 720, "empty curated list falls back to the expanded list default")
    w.got_video(dataclasses.replace(video, formats=[], all_formats=[]))
    w.show_all.set_active(True)
    check(not w.download_button.get_sensitive(), "no Formats at all keeps Download disabled")
    w.got_video(video)
    audio_only_flow(smoke, w, base, reach, run)


def stored():
    """The audio_only line in the settings file, or None when it was never written."""
    text = pathlib.Path(settings.settings_path()).read_text() if pathlib.Path(settings.settings_path()).exists() else ""
    return next((line for line in text.splitlines() if line.startswith("audio_only")), None)


def audio_only_flow(smoke, w, base, reach, run):
    """Audio only: the list it leaves, remembered across windows and Surprise picks, greyed out for a silent video."""
    check = smoke.check
    audio = ["Audio · M4A", "Audio · MP3 (converted)", "Audio · M4A (converted)"]

    def titles(win):
        return [row.get_title() for row in format_rows(win)]

    smoke_find_video.find(w, base + "dash/multi.mpd")
    reach(w, "details", "details-audio-off")
    check(w.audio_only.get_sensitive() and not w.audio_only.get_active() and stored() is None,
          "Audio only starts off and a new video does not write it")
    w.audio_only.set_active(True)
    check(titles(w) == audio and selected_row(w).get_title() == "Audio · MP3 (converted)"
          and w.choice.convert == "mp3", "Audio only lists only Audio-only formats with MP3 selected")
    reach(w, "details", "details-audio-only")
    w.show_all.set_active(True)
    check(titles(w) == audio and w.choice.convert == "mp3", "Audio only with Show all lists no video Formats")
    w.show_all.set_active(False)
    check(stored() == "audio_only=true", "a flip by the user is remembered")
    w.audio_only.set_active(False)
    check(titles(w)[:2] == ["1080p · MP4", "720p · MP4"] and paired_720_selected(w) and stored() == "audio_only=false",
          "Audio only off restores the list and the 720p default")
    w.audio_only.set_active(True)

    fresh = app.Window(smoke)
    fresh.got_video(w.video)
    check(fresh.audio_only.get_active() and titles(fresh) == audio, "Audio only is remembered by a fresh window")
    fresh.destroy()  # a lingering window would become the app's active window and take later flows' actions
    run(w, base + "dash/multi.mpd", "details")
    check(w.audio_only.get_active() and titles(w) == audio and w.skip_button.get_visible(),
          "Audio only applies on a Surprise pick")

    smoke_find_video.find(w, base + "dash/silent.mpd")
    reach(w, "details", "details-silent")
    check(not w.audio_only.get_sensitive() and not w.audio_only.get_active()
          and w.audio_only.get_subtitle() == "This video has no sound" and selected_row(w) is not None
          and w.choice.kind != "audio-only", "a silent video greys out the switch, off, with the reason")
    check(stored() == "audio_only=true" and settings.remembered_audio_only(),
          "a silent video does not overwrite the remembered setting")
    smoke_find_video.find(w, base + "dash/multi.mpd")
    reach(w, "details")
    check(w.audio_only.get_sensitive() and w.audio_only.get_active() and w.audio_only.get_subtitle() == "",
          "the next video with sound opens in Audio only again")

    w.audio_only.set_active(False)  # leave the smoke's settings as the other flows expect them
    w.got_video(w.video)
