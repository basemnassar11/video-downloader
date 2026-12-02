# 05: Parallel downloads setting

**What to build:** A checkable "Parallel downloads" item in the header menu, off by default and remembered between launches in the same settings file as the Save folder (`parallel_downloads`). When it is on, up to 3 Queued downloads run at once and the rest wait. When it is off, they run one at a time in order. Turning it on or off affects only downloads that haven't started; running ones carry on untouched. Cancelling any one download never affects the others. Implementation: one single-worker and one three-worker `ThreadPoolExecutor`, with waiting items moved over, in order, when the setting changes. See the parallel-downloads spec.

**Blocked by:** 03 (Download queue, one at a time); 02 (Never overwrite a file in the Save folder); remember-save-folder 02 (Remember the Save folder between sessions), which provides the settings file.

**Status:** ready-for-agent

- [ ] Offline test: with the setting on, five submitted downloads peak at exactly 3 running and all five finish
- [ ] Offline test: cancelling one of three running downloads ends only that one; the other two finish
- [ ] Offline test: switching from off to on while downloads are waiting lets them start, up to 3 at a time
- [ ] The setting persists: turn it on, build a new Window, and it starts on (GUI smoke script, with isolated settings)
- [ ] An unreadable or corrupt settings file means "off", with no error shown
- [ ] VERSION bumped to 1.1.0 with a matching `v1.1.0` tag
