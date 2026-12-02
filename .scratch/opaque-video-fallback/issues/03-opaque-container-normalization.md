# 03: Opaque container normalization for analysis and download

**What to build:** Whenever the Engine reports an opaque or non-standard container extension (such as `vid`)—on either the direct Engine path or the Fallback scan path—Core probes the media URL (carrying any captured request context) to detect the real playable container from HTTP `Content-Type` and lightweight header-byte sniffing. The detected container (for example, `mp4`, `webm`, `mkv`, `m3u8`, `flv`, `ogg`) is shown in the Format list and used as the saved file extension on download, without re-encoding or requiring `ffmpeg`, while preserving Audio-only format conversion and gracefully keeping the original extension when the payload is unrecognizable.

**Blocked by:** 02 (Ephemeral request context and expanded Fallback scan trigger)

**Status:** done

- [x] A `.vid` stream served with `Content-Type: video/mp4` reports `mp4` in the Format list and saves as a `.mp4` file (on both the direct Engine path and the Fallback scan path)
- [x] A `.vid` stream served with `Content-Type: application/octet-stream` and MP4 header bytes (`ftyp`) reports `mp4` in the Format list and saves as a `.mp4` file
- [x] Container probing sends any captured request context (`Referer`, `User-Agent`, session cookies) so CDN-protected `.vid` URLs are probed without 403 failures
- [x] Header-byte sniffing recognizes standard containers (ISO BMFF `ftyp` → `mp4`, EBML → `webm`/`mkv`, `#EXTM3U` → `m3u8`, `FLV` → `flv`, `OggS` → `ogg`)
- [x] An opaque `.vid` stream with generic `Content-Type` and unrecognizable bytes falls back cleanly to its original extension without failing
- [x] Audio-only format extraction (such as MP3/M4A conversion) continues to work and save with the chosen audio extension
- [x] End-to-end Core tests verify container normalization and saved filenames against local HTTP fixtures with the real Engine
