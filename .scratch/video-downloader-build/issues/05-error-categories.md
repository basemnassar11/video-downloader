# 05: Error categories and messages

Spec: [Video Downloader spec](../../video-downloader/spec.md)

**What to build:** Every failure reaches the user as one of the spec's AppError categories (`invalid_url`, `no_video`, `login_required`, `drm_protected`, `geo_blocked`, `network`, `engine_outdated`, `engine_missing`, `ffmpeg_missing`, `save_failed`, `cancelled`), each with a fixed plain-language message and a suggested action. Unrecognised Engine failures show the Engine's last error line and suggest "Update engine". The GUI has an error state that shows the message and the action button.

**Blocked by:** 01

**Status:** done

**Decision note:** Map decision tickets "What yt-dlp gives us for formats, progress, cancel and errors" and "Error categories and user-facing messages" may refine the signal → category mapping.

- [x] A malformed URL raises `invalid_url` without any network access
- [x] A 404 page, an unreachable host and a 403 response map to the right categories (local server fixtures)
- [x] DRM, geo-block and Engine-outdated are tested with a fake Engine executable that prints a recorded error message and exits non-zero
- [x] Missing ffmpeg and a non-writable folder raise `ffmpeg_missing` / `save_failed`
- [x] The GUI error state shows the message and its suggested action
