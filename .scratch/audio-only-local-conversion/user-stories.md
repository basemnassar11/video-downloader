# User stories: Audio only and Local conversion

Part of [spec.md](spec.md).


### Audio only

1. As a user who wants just the sound, I want an Audio only switch on the details page, so that I don't have to scroll past every video Format to find MP3.
2. As a user, I want Audio only on to list only Audio-only formats, so that the choice in front of me is only about sound.
3. As a user, I want MP3 pre-selected when Audio only is on, so that one click on Download gives me the most widely playable audio file.
4. As a user, I want the page's own best audio stream and M4A still listed under Audio only, so that I can pick them instead of MP3.
5. As a user, I want Audio only off to bring back exactly today's Format list and 720p default, so that the switch never changes how video downloads behave.
6. As a user who has both switches on, I want the curated Audio-only formats first and the Engine's other audio streams after them, so that I can pick a specific raw stream when I need one.
7. As a user, I want the selection to go back to the default each time I flip a switch, so that what is selected is always predictable (the same rule as Show all formats).
8. As a user who always wants audio, I want Audio only remembered between sessions, so that every video opens with it on.
9. As a user, I want Audio only to apply to Surprise picks too, so that the details page behaves the same however I got there.
10. As a user looking at a video with no sound, I want the switch greyed out with "This video has no sound", so that I understand why I can't use it.
11. As a user who left Audio only on, I want a silent video not to switch my setting off, so that the next video with sound opens in Audio only again.
12. As a user, I want a video whose sound the Engine can't confirm (a direct file of unknown codecs) to count as having sound, so that the switch isn't greyed out by mistake.

### Local conversion: getting a file in

13. As a user with a video on my computer, I want a "Convert a file…" button on the paste screen, so that I can turn it into audio without a terminal.
14. As a user, I want the button usable without pasting a link first, so that converting doesn't depend on the link field.
15. As a user, I want the file chooser to show video and audio files, so that I'm not picking through unrelated documents.
16. As a user, I want cancelling the file chooser to leave me on the paste screen with nothing changed, so that opening it by mistake costs nothing.
17. As a user who picked a file on a network location with no local path, I want a toast saying "Choose a file on this computer", so that I know what went wrong.
18. As a user, I want "Reading the file…" with Cancel while the app checks the file, so that a slow disk doesn't look like a hang.
19. As a user who picked a file with no sound, I want the error page to say "That file has no sound to convert." with Back, so that nothing useless is queued.
20. As a user who picked a damaged or unreadable file, I want the error page to say "Couldn't read that file.", with ffmpeg's reason as detail, so that I know the file is the problem and not the app.
21. As a user without ffmpeg installed, I want the existing "ffmpeg is needed…" error and its install advice, so that I know how to fix it.
22. As a user with an audio file (FLAC, WAV, OGG, M4A…), I want to convert it too, so that one button covers every file with sound.

### Local conversion: the convert page

23. As a user, I want the file's name shown as the page title, so that I know I picked the right one.
24. As a user, I want the file's duration shown, so that I can tell a full recording from a clip.
25. As a user, I want a "Convert to" choice of MP3 or M4A with MP3 pre-selected, so that the common case is one click.
26. As a user, I want the Save to row with Change… on this page, so that I can choose where the audio file goes.
27. As a user, I want changing the folder here to change the one Save folder the whole app uses, so that the details page and the convert page never disagree.
28. As a user, I want Start over and Escape to take me back to the paste screen, so that I can back out at any point.
29. As a user whose Save folder was unplugged, deleted or made read-only, I want Convert to show the same "Can't save to …" toast with Change… that Download shows, so that I can fix it on the spot.
30. As a user, I want Convert to add the conversion to the Download queue, toast "Added to downloads" and return to the paste screen, so that it works just like Download.

### Local conversion: in the Download queue

31. As a user, I want a conversion to appear on the Downloads page with the file name and "Audio · MP3 (converted)", so that I can tell it from downloads.
32. As a user, I want "Converting · 42%" with a moving bar while it runs, so that I can see how far it has got.
33. As a user converting a file whose duration can't be read, I want "Converting…" with the conversion still running, so that a missing duration doesn't block me.
34. As a user, I want conversions to wait their turn in the Download queue and honour Parallel downloads, so that they don't swamp the machine.
35. As a user, I want to cancel a conversion, with no partial file left behind, so that my Save folder stays clean.
36. As a user, I want to retry a failed conversion, starting again from the beginning, so that a passing problem doesn't make me pick the file again.
37. As a user, I want a cancelled conversion to have no Retry, as with downloads, so that the queue's rules stay the same for every item.
38. As a user, I want a finished conversion to offer Open and Show in folder, so that I can play the audio straight away.
39. As a user looking at another window, I want a "Converted" or "Conversion failed" notification, so that I know it ended without watching the app.
40. As a user quitting while a conversion runs, I want it counted in "Cancel N downloads and quit?", and ffmpeg stopped before the app closes, so that nothing is left running.
41. As a user, I want a failed conversion never to offer Update engine, so that I'm not sent to fix something that isn't involved.

### Local conversion: safety

42. As a user, I want the original file never overwritten or modified, so that converting is always safe.
43. As a user converting into the source's own folder, I want "name (2).m4a" when "name.m4a" exists, so that nothing is ever replaced.
44. As a user, I want the output named after the source file, so that I can find it.
45. As a user with files named with spaces, accents, non-Latin script or a leading "-", I want them converted like any other, so that names never break the conversion.
46. As a user converting to M4A from a file whose sound is already AAC, I want the sound copied without re-encoding, so that it's fast and loses no quality.
47. As a user converting to M4A from any other sound, I want it encoded as AAC at 192 kbit/s, so that the result plays everywhere.
48. As a user converting to MP3, I want high quality VBR MP3, so that the result sounds like the source.

