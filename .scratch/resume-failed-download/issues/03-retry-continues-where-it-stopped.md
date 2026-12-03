# 03: Retry continues from where it stopped

**What to build:** A Queued download that fails keeps its partial files for the rest of the session, and Retry continues from them: the Engine picks up the bytes it already has and the progress bar starts near where the failed attempt stopped. Cancel still throws the partial files away, and Clear finished and quitting remove those of failed downloads. Works for single-file, merged video+audio and converted Audio-only formats. Spec: `.scratch/resume-failed-download/spec.md` (stories 1–6, 13–20, 22–23).

**Blocked by:** 02 (Retry reruns the same Queued download in its row)

**Status:** ready-for-agent

- [ ] Core's download takes an optional temporary folder to reuse; on success or cancel the folder is removed; on any other failure it stays, with its partial files, and the caller learns which folder it was
- [ ] Retry passes that folder back to Core; the Engine continues the partial files with no new flag and no change to the output name
- [ ] Cancelling a download (first attempt or retry) leaves no temporary folder
- [ ] Clear finished removes the temporary folders of the failed downloads it clears; quitting removes those of every failed download after all downloads are cancelled
- [ ] The finished file lands in the Save folder under the usual name and never overwrites an existing file
- [ ] Offline Core tests, using the real Engine against the local fixture server: a failed download leaves its folder and partial files; a download given a folder holding a partial file finishes complete and is shown to have continued (e.g. the fixture server saw a ranged request); a cancelled download leaves no folder. Add ranged-request support to the fixture server if needed
- [ ] All offline tests and the GUI smoke check pass; every staged file is under the cap
- [ ] `VERSION = "1.7.1"`, tagged `v1.7.1`
