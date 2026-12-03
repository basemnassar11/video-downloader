# 08: Read the length of a video the Engine couldn't time

**What to build:** When the Engine returns a Primary video with no duration, analysis reads the duration from the media file itself with `ffprobe`. The probe sends the same Referer, User-Agent and cookies as the request context the download will use. This mostly happens with videos the Fallback scan found, where the Engine only sees a direct media URL. Without the duration, the 10-minute rule passes over every one of those videos. On site-b.example, site-a.example and site-c.example, Surprise me always ends in "Couldn't find a video of 10 minutes or more", even though their videos are 30–55 minutes long. Find video shows the probed duration on the details page too. Version 1.6.9.

Diagnosis, 2026-12-03:
- Real Candidate pages on all three sites analyse OK, but every one comes back with `duration=None`.
- `ffprobe -headers 'Referer: <page>' -show_entries format=duration` on the video's media URL returned 1800 s and 3368 s, each in about 1.5 s.
- site-c also lists many `/video/<search words>` links that are search pages, and they give `no_video`. That leaves about 24 of its 64 Candidate pages as real videos. With durations fixed, a Surprise search should still usually find one, so candidate ranking is out of scope.

**Blocked by:** review fixes (v1.6.8)

**Status:** ready-for-agent

- [ ] Analysis of a Page URL fills in a missing duration from `ffprobe` on the video's media URL. It passes the page's Referer, User-Agent and cookies, and has a short timeout (about 15 s).
- [ ] The probe obeys the cancel token. A cancelled analysis kills it and raises `cancelled`.
- [ ] If `ffprobe` is missing, fails, times out or prints no duration, the duration stays unknown and analysis does not fail.
- [ ] Offline test through `core.analyse`: a local fixture page whose video only the Fallback scan finds, and whose media file has a known length, gets that duration.
- [ ] Offline test: if the probe fails, analysis still returns the Primary video, with its duration unknown.
- [ ] ADR 0003's line "Unknown counts as too short, so on sites where only the Fallback scan finds videos Surprise me will mostly end in 'couldn't find'" gets a note: since 1.6.9 the length is probed, so this only happens when the probe fails.
- [ ] VERSION 1.6.9 and tag `v1.6.9`. Each staged file stays under the 5,000-token cap.
