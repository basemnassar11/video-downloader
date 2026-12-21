# Glossary

**Page URL**: The web page link the user pastes. Not necessarily a media file.

**Primary video**: The one video a Page URL is "about": the main content, never ads, thumbnails or unrelated embedded clips.

**Format**: One downloadable rendition of the Primary video (container, resolution, codecs, bitrate, size). May be video+audio, video-only or audio-only.

**Audio-only format**: A Format with no video stream, offered for users who want just the sound.

**Audio only**: The details-page switch that lists only Audio-only formats. It is remembered between sessions, and greyed out for a video with no sound.

**Local conversion**: Turning a video or audio file on this device into an MP3 or M4A file in the Save folder. The original file is never changed.
_Avoid_: transcode, rip

**Engine**: The extraction-and-download tool the app drives (yt-dlp), with ffmpeg used to merge streams.

**Save folder**: The folder a download is written to. Starts as the user's Downloads folder; after the user picks another, that one is used until they change it.
_Avoid_: output dir, destination

**Fallback scan**: Looking in a page's HTML—its embedded player iframes, or its rendered DOM when scripts populate the player—when the Engine cannot extract a video.
_Avoid_: scraper, sniffer

**Download queue**: The list of downloads the user has started in this session, whether waiting, running, finished or failed.
_Avoid_: jobs, tasks

**Queued download**: One item in the Download queue: a Primary video and a chosen Format, or a Local conversion; written to the Save folder. It has its own Progress and can be cancelled on its own. A failed one can be retried; it continues where it stopped (a Local conversion starts again).
_Avoid_: job, task, worker

**Parallel downloads**: The setting that lets up to three Queued downloads run at once. When it is off, they run one at a time in order.

**Candidate page**: A link on the same site as a pasted Page URL whose address looks like a video page.

**Find video**: Analysing the pasted **Page URL** itself and offering its **Primary video**, of any length. The paste screen's suggested action, beside Surprise me.

**Surprise pick**: A Primary video at least ten minutes long, found by checking random Candidate pages, offered to the user to download or skip. It is never downloaded automatically.

**Miss**: A Candidate page that uses up one Surprise try without giving a Surprise pick. A missing Engine ends the search at once; an outdated Engine or a network failure ends it only when every try failed that way.

**Browser sign-in**: Using the sign-in of the user's own web browser for one Primary video, only when the user asks after a sign-in error.
_Avoid_: cookie import, login
