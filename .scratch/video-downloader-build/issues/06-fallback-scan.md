# 06: Fallback scan for pages the Engine can't read

Spec: [Video Downloader spec](../../video-downloader/spec.md)

**What to build:** When the Engine reports no video or an unsupported URL, Core fetches the page HTML and collects candidates from `<video src>`, `<video><source src>` and direct .mp4/.webm/.m3u8 links (resolved against the Page URL). It skips a short built-in ad/tracker domain list, prefers `<video>` elements over bare links, and prefers the first `<video>` with explicit dimensions (otherwise the first). The chosen candidate goes back through the Engine, so Formats, progress and merging behave the same. If neither path finds a video, it raises `no_video`. The PrimaryVideo records that it came from the Fallback scan.

**Blocked by:** 01, 05

**Status:** done

**Decision note:** Map decision tickets "Does yt-dlp's generic extractor already do the fallback scan?" and "Fallback scan scope and ranking heuristic" may shrink or reshape this. Check them first; the research may show the Engine already covers most of it.

- [x] A fixture page that the Engine can't read but has a direct .mp4 link is analysed and downloaded successfully
- [x] A fixture with a .m3u8 link yields a downloadable PrimaryVideo
- [x] A fixture with an ad-domain video and the real video picks the real one
- [x] A page with no video at all raises `no_video`
