"""The GUI smoke's Show all formats flow: curated Formats first, raw extras after, curated default kept.

Called by tools/gui_smoke.py; not run on its own.
"""
import dataclasses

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


def flow(smoke, w, base, reach):
    check = smoke.check
    curated = ["1080p · MP4", "720p · MP4", "480p · MP4", "Audio · M4A",
               "Audio · MP3 (converted)", "Audio · M4A (converted)"]
    extras = ["480p · MP4", "720p · MP4", "1080p · MP4"]

    smoke_find_video.find(w, base + "dash/multi.mpd")
    reach(w, "details")
    check([row.get_title() for row in format_rows(w)] == curated, "curated Formats are listed before Show all")
    row = selected_row(w)
    check(row is not None and row.get_title() == "720p · MP4" and "avc1 + mp4a" in (row.get_subtitle() or "")
          and w.choice is not None and w.choice.id == "1+3" and w.choice.kind == "video-only-paired",
          "curated paired 720p is pre-selected")

    w.show_all.set_active(True)
    titles = [row.get_title() for row in format_rows(w)]
    check(titles == curated + extras, "Show all lists curated Formats then raw extras")
    check(titles.count("Audio · M4A (converted)") == 1 and "Audio · MP3 (converted)" in titles,
          "Show all keeps MP3 and M4A conversion rows without duplicates")
    row = selected_row(w)
    check(row is not None and row.get_title() == "720p · MP4" and "avc1 + mp4a" in (row.get_subtitle() or "")
          and w.choice is not None and w.choice.id == "1+3" and w.choice.kind == "video-only-paired",
          "Show all keeps the curated paired 720p selected")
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
    row = selected_row(w)
    check(row is not None and row.get_title() == "720p · MP4" and "avc1 + mp4a" in (row.get_subtitle() or "")
          and w.choice is not None and w.choice.id == "1+3",
          "Show all off selects the curated paired 720p again")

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
