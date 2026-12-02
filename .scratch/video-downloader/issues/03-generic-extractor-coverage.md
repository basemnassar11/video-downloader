# Does yt-dlp's generic extractor already do the fallback scan?

Type: research
Status: open
Blocked by: none
Map: [Video Downloader](../map.md)

## Question

The brief asks for a fallback that scans HTML for <video>/<source> tags and direct .mp4/.m3u8 links when yt-dlp fails. yt-dlp's generic extractor already does some of this (HTML5 media, JSON-LD, og:video, direct media URLs). Exactly what does it cover, what does it miss, and in which realistic cases would our own scan still find a video yt-dlp didn't? Answer decides whether the fallback is worth building at all.
