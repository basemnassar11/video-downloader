# 04: Retry failed downloads and clear finished ones

**What to build:** A failed row gets a "Retry" button that queues the same Primary video and Format again, without re-analysing. A "Clear finished" button on the Downloads page removes finished, failed and cancelled rows, leaving waiting and running ones. The list starts empty at every launch.

**Blocked by:** 03 (Download queue, one at a time).

**Status:** ready-for-agent

- [ ] Retry on a failed row queues a new Queued download for the same video and Format into the same Save folder
- [ ] Clear finished removes only rows that are no longer waiting or running
- [ ] The header count is unaffected by clearing
- [ ] The GUI smoke script checks Clear finished on a finished row
- [ ] VERSION bumped (next patch) with a matching tag
