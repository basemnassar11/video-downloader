# 02: Never overwrite a file in the Save folder

**What to build:** When a finished download would take a name already used in the Save folder (an earlier file, or another download from this session), it is saved as "Title (2).ext", "Title (3).ext" and so on. Nothing is ever overwritten. Today the Engine would skip the second file and report the first one as the result. Core finishes each download in its private temp folder, then claims the final name itself, under a lock with an exclusive create, and returns the path actually written. Core's download interface does not change, and the GUI's "Done" page shows the real name. See the parallel-downloads spec, "No overwrite".

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] Downloading the same fixture twice into one Save folder leaves "X.ext" and "X (2).ext", both valid media, with the first unchanged (new case in the real-Engine Core tests)
- [ ] Two downloads finishing at the same moment in one process never get the same name
- [ ] The returned path is the file actually written
- [ ] Cancelling or failing still leaves no partial files in the Save folder
- [ ] Merged (video+audio) and converted (audio-only) downloads follow the same rule
- [ ] VERSION bumped to 1.0.6 with a matching `v1.0.6` tag (use the next free patch number if 1.0.5 isn't out yet)
