---
name: Video Downloader
description: Paste a page link, pick a Format, download the Primary video. Stock GNOME, nothing custom.
colors:
  accent: "#488001"
  window-bg: "#2c2c2c"
  card-bg: "#3d3d3d"
  control-bg: "#414141"
  foreground: "#ffffff"
typography:
  display:
    fontFamily: "system UI font (Ubuntu on the reference desktop; Adwaita Sans on stock GNOME)"
    fontSize: "181%"
    fontWeight: 800
  title:
    fontFamily: "system UI font"
    fontSize: "120%"
    fontWeight: 700
  heading:
    fontFamily: "system UI font"
    fontSize: "100%"
    fontWeight: 700
  body:
    fontFamily: "system UI font"
    fontSize: "11pt"
    fontWeight: 400
  caption:
    fontFamily: "system UI font"
    fontSize: "82%"
    fontWeight: 400
rounded:
  control: "6px"
  card: "12px"
  pill: "9999px"
spacing:
  tight: "6px"
  base: "12px"
  section: "18px"
components:
  button-suggested:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.pill}"
  button-pill:
    backgroundColor: "{colors.control-bg}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.pill}"
  button-small:
    backgroundColor: "{colors.control-bg}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.control}"
  entry:
    backgroundColor: "{colors.control-bg}"
    textColor: "{colors.foreground}"
    rounded: "{rounded.control}"
    width: "420px"
  boxed-list:
    backgroundColor: "{colors.card-bg}"
    rounded: "{rounded.card}"
  thumbnail:
    rounded: "{rounded.card}"
    width: "192px"
    height: "108px"
---

# Design System: Video Downloader

## Overview

**Creative North Star: "The Stock Instrument"**

Video Downloader is a plain, exact tool built only from stock GNOME parts. It should look like it shipped with the desktop: every surface, colour, font and corner comes from libadwaita and the user's system settings, so the app changes with them (accent colour, light or dark, font). There is no app stylesheet and no hardcoded colour anywhere in the code.

Each screen is one centred decision: paste a link, choose a Format, watch the Download queue. The window is small (640 × 640 by default), content sits in a clamped centre column, and the only colour that speaks is the system accent on the one suggested action. Buttons and lists are soft and obvious: pill buttons, boxed lists for choices, nothing to learn.

**Key Characteristics:**
- Zero custom CSS; only libadwaita style classes.
- System accent, system font, system light/dark scheme.
- One suggested (accent) action per screen.
- Status pages for empty, working and error states.
- Toasts for confirmations, banners for offers.

## Colors

The palette is the system's, not the app's. The values in the frontmatter are what libadwaita rendered on the reference desktop (dark scheme, green accent) and are recorded for reference only; the code never names them.

### Primary
- **System Accent** (green on the reference desktop): the fill of the one `suggested-action` button per screen (Find video, Download, the error page's action) and the focus ring on the link entry. Nothing else carries it.

### Neutral
- **Window Background**: the base surface behind every page.
- **Card Surface**: boxed lists, download rows and the thumbnail card, one step lighter than the window.
- **Control Fill**: ordinary buttons and the entry.
- **Foreground**: titles and labels; secondary text uses the `dim-label` class (the same colour at reduced opacity), never a new colour.

### Named Rules
**The Borrowed Palette Rule.** The app owns no colours. If a change needs a hex value, `@define-color`, or a `CssProvider`, it is the wrong change: use a libadwaita style class instead.

**The One Accent Rule.** At most one `suggested-action` button is visible at a time. Destructive choices use `Adw.ResponseAppearance.DESTRUCTIVE` in a dialog, never a red button on a page.

## Typography

**Body Font:** the system UI font (Ubuntu 11 on the reference desktop; Adwaita Sans on stock GNOME).

**Character:** whatever the desktop speaks. Hierarchy comes only from libadwaita's type classes, never from set sizes or font names.

### Hierarchy
- **Display** (800, 181%): the `Adw.StatusPage` title: "Video Downloader", "Looking for the video…", error headings.
- **Title** (700, 120%, class `title-3`): the video title on the details page.
- **Heading** (700, 100%, class `heading`): the video title in each download row.
- **Body** (400, 11pt): row titles, button labels, status page descriptions.
- **Caption** (400, 82%): `Adw.ActionRow` subtitles (format details, the Save folder path).

### Named Rules
**The Class-Only Type Rule.** Type is set with `title-3`, `heading`, `dim-label` and the widgets' own title and subtitle slots. No Pango markup sizes, no font names in code.

## Layout

- **Window:** 640 × 640 default, one `Gtk.Stack` with crossfade transitions between pages (entry, analysing, details, downloads, error, setup).
- **Centred pages:** entry, analysing, setup and error are `Adw.StatusPage`s with an icon, a title, a one-line description and a vertical box of controls (12px gap, centred).
- **Column pages:** details and downloads are an `Adw.Clamp` (12px side margins) inside a vertically scrolling window; sections stack with 18px gaps and 18px top and bottom margins.
- **Rhythm:** 6px inside a tight group (a row's labels, its small buttons), 12px between controls, 18px between sections. No other spacing values.
- **Top bars:** `Adw.HeaderBar` with the Downloads button (shown only while the queue has items) and the main menu; the Clipboard prompt banner sits directly below it.

## Elevation & Depth

Flat, layered by tone. Depth comes from the card surface sitting one step lighter than the window, never from shadows the app adds. The only floating elements are libadwaita's own: toasts, popover menus and alert dialogs.

### Named Rules
**The Stock Depth Rule.** Nothing gets a shadow, border or blur the widget doesn't already have.

## Shapes

Three corners, all libadwaita's: full pills for primary page buttons, 12px for cards and boxed lists, 6px for the entry and small in-row buttons. The video thumbnail is a 16:9 `card` (192 × 108, cover fit).

## Components

### Buttons
- **Shape:** pill (`pill` class) for page actions; plain 6px rounded for small row actions.
- **Suggested:** `suggested-action` + `pill`, accent fill. One per screen.
- **Secondary:** `pill` only, control fill (Start over, Back, Cancel, Clear finished).
- **Quiet:** `flat` + `pill`, no fill, for a side path that must stay one click away (Surprise me under Find video).
- **Row actions:** small plain buttons, right-aligned with 6px gaps, shown only when they apply (Cancel, Retry, Open, Show in folder), each with an accessible label naming the video.
- **Flat:** `flat` for icon buttons inside bars (the banner's close button).

### Inputs / Fields
- **Link entry:** a `Gtk.Entry` 420px wide, URL input purpose, placeholder "Paste a page link"; Enter runs Find video. Focus shows the system accent ring.

### Lists
- **Format picker:** an `Adw.PreferencesGroup` titled "Format", one `Adw.ActionRow` per Format with a radio `Gtk.CheckButton` prefix; the first row (best quality) starts selected.
- **Options:** a second group with an `Adw.SwitchRow` ("Show all formats") and an `Adw.ActionRow` ("Save to", folder path subtitle, "Change…" suffix button).
- **Entry page Downloads list:** while the Download queue has items, an `Adw.PreferencesGroup` under the entry buttons, as wide as the entry, with the newest 3 as one-line activatable `Adw.ActionRow`s (title, status subtitle) and a "See all N downloads" row past that. Every row opens the Downloads page; the status page turns `compact` while it shows.
- **Download queue:** a `boxed-list` `Gtk.ListBox`, no selection. Each row: heading title, dim quality line, progress bar while waiting or running, dim status line ("Downloading · 2.1 MB/s · 0:42 left"), then the row actions.

### Feedback
- **Status pages** for empty, working (`Adw.Spinner`, 32px) and error states, each with its next step as buttons.
- **Toasts** for confirmations ("Added to downloads", "Engine is up to date").
- **Banner** (`Adw.Banner`) for the dismissable Clipboard prompt, with an "Analyse" button and a close button.
- **Alert dialog** before a destructive choice ("Cancel 2 downloads and quit?").

## Do's and Don'ts

### Do:
- **Do** build every new screen from libadwaita widgets and style classes: `Adw.StatusPage`, `Adw.PreferencesGroup`, `Adw.ActionRow`, `boxed-list`, `card`, `pill`, `suggested-action`, `dim-label`, `title-3`, `heading`.
- **Do** keep one `suggested-action` per screen, on the step the user most likely wants next.
- **Do** use the 6 / 12 / 18px spacing steps and `Adw.Clamp` for any column of content.
- **Do** give every state a next step: a status page with buttons, never a dead end.
- **Do** check new screens in both light and dark, and with a non-default accent colour.

### Don't:
- **Don't** add a stylesheet, `Gtk.CssProvider`, hex colour or font name.
- **Don't** add shadows, borders, gradients or custom radii.
- **Don't** put two accent buttons on one screen, or use red buttons outside a confirmation dialog.
- **Don't** invent custom widgets where a libadwaita row, banner, toast or dialog already fits.
