# The Miss report shows link credentials, and names the wrong site

Status: ready-for-agent

## Problem

When a Surprise search finds nothing, the error page lists each Miss under a "Tried on <site>:" heading. Two things are wrong with how the site is written:

1. **Credentials on screen.** The site text comes from the URL's full authority (`discovery.py:52`, `_site_with_port`), which includes any `user:password@` part. A Candidate page linked as `https://user:secret@example.com/video/12345` shows `user:secret@example.com` in the heading or its Miss line. The repo is now public, so this matters more.
2. **Heading names a Candidate page's site, not the pasted one.** `Searcher` takes the heading from the first Candidate page in page order (`discovery.py:137`). `collect_candidates` matches sites by hostname without the port, so the first Candidate can sit on another port (`example.com:8080`). The heading then reads "Tried on example.com:8080:", and every Miss on the pasted site gets a host prefix, so they look foreign.

Both were found by a code review of 1114cd5 on 2026-12-13.

## Proposal

- Build the site text from hostname plus port only (`hostname` + `:port` when there is one), never from the raw authority, so credentials never reach the screen.
- Take the heading's site from the Page URL the user pasted, not from the first Candidate page. Pass it into `Searcher` from where the search starts.

## Acceptance criteria

- [ ] A Candidate page or Page URL with `user:password@` never shows those credentials anywhere on the error page
- [ ] The heading names the pasted Page URL's site (with its port if it had one), whatever order the Candidate pages come in
- [ ] A Miss on the pasted site has no host prefix; a Miss on another port or host keeps one
- [ ] Offline tests cover both cases, next to the existing Miss report tests
- [ ] `VERSION` is bumped with a matching tag (app change)
