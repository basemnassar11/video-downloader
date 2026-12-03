# 03: Saved file is named after the title

**What to build:** A downloaded file lands in the Save folder named after the title shown on the details page, including the page title the Fallback scan found, instead of the Engine's name for the media URL (e.g. "videoplayback"). Spec: `.scratch/surprise-only-flow/spec.md`. Commit without a VERSION bump.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] The name comes from the Primary video's title: "/" becomes "-", NUL is removed, surrounding whitespace and then leading dots are stripped, and the name is trimmed to 150 UTF-8 bytes without splitting a character
- [ ] A "%" in the title is kept literally (escaped for the Engine's output template)
- [ ] An empty cleaned title, or a title starting with `http://` / `https://`, falls back to the Engine's own title
- [ ] The extension is unchanged: the Engine's extension normally, the inferred container for a normalized Format; merged pairs and mp3/m4a conversions use the title too
- [ ] A second download of the same video is saved as "Title (2).ext"
- [ ] Offline download tests against the fixture server: normal title, title with "/", empty title, URL title, leading dots and "%", long multibyte title, collision, normalized Format
