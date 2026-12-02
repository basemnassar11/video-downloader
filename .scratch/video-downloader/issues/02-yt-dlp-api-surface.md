# What yt-dlp gives us for formats, progress, cancel and errors

Type: research
Status: open
Blocked by: none
Map: [Video Downloader](../map.md)

## Question

From yt-dlp's current docs/source: which info-dict fields back each column the user wants (container/ext, height/resolution, fps, vcodec/acodec incl. 'none', tbr/vbr/abr, filesize vs filesize_approx), how video-only + audio-only formats are merged via ffmpeg, what progress data is available (percent, speed, eta) via progress hooks or --progress-template JSON, how to cancel cleanly (and clean up .part files), how --no-playlist / playlist entries behave, and which exceptions/messages distinguish unsupported URL, no video, login required, DRM, geo-block, network failure.
