# 03: Video details and curated Format list

Spec: [Video Downloader spec](../../video-downloader/spec.md)

**What to build:** After analysis the user sees the thumbnail, title and duration, plus a curated Format list. It has one row per resolution: the best stream at that height, preferring MP4/H.264 on ties, with video-only streams paired with the best audio. Then come Audio-only format rows (best native audio, plus MP3 and M4A conversion). Each row shows container, quality label (144p…1080p, 1440p, 4K, 8K), fps, video and audio codecs, bitrate and approximate size: paired sizes are summed, Engine estimates are marked "~", missing sizes show "unknown". A "show all formats" toggle lists every raw Format. The best-quality row is preselected. The save folder defaults to Downloads and can be changed with the native folder picker. Downloading a paired or converted Format produces one merged or converted file via ffmpeg.

**Blocked by:** 01

**Status:** done

**Decision note:** Map decision ticket "How the format list is presented" may refine this presentation.

- [x] For a fixture with separate video and audio streams, `analyse` returns curated Formats that pair video with audio, include Audio-only formats, and sum sizes
- [x] Unknown sizes come back marked unknown, never 0
- [x] Conversion of raw format data into the curated list is tested from a small recorded Engine JSON fixture (offline)
- [x] Downloading a paired Format yields a single file with both video and audio; downloading MP3 yields an .mp3
- [x] The window shows the thumbnail, title, duration, list, toggle and folder picker
