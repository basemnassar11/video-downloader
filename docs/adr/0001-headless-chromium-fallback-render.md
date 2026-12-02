# Optional system Chromium subprocess for JS-populated Fallback scan

When a Page URL has a player `<video>` element whose `src` is populated by client-side JavaScript (empty `src=""` in static HTML) and the Engine cannot extract it, Core invokes an installed Chromium-family browser (`google-chrome`, `chromium`, `chromium-browser`, or `brave-browser`, overridable via `VDL_BROWSER`) with `--headless=new --dump-dom` in a fresh ephemeral `--user-data-dir` and feeds the rendered DOM back into the existing Fallback scan parser. This keeps Core stdlib-only and free of GTK/packaging bloat while degrading gracefully when no Chromium browser is installed.

## Considered Options

- **Playwright (Python + bundled browser)**: rejected because it adds a non-stdlib Python dependency and a ~300 MB browser download to `.deb` packaging.
- **WebKitGTK**: rejected because it couples Core to GTK/WebKit, breaking Core's no-GTK boundary.
- **Custom CDP WebSocket client**: deferred; `--dump-dom` reuses the HTTP session cookies/Referer already captured by Core's initial fetch with far less code.

## Consequences

- Pages that set required media cookies *only* inside JavaScript (not via the initial HTTP response) are not covered until CDP cookie extraction is added.
- The rendered fallback runs only when static HTML has an empty-`src` player `<video>` or yields no playable candidate, keeping normal Engine and static-HTML analyses fast.
