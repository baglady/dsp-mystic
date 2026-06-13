# DSP MYSTIC 1 — interactive performance project

Everything for running the `barcode` norns script as a multi-user,
interactive live instrument: a phone-based control surface, a crowd media
gallery, a full TouchOSC layout, and the supporting docs/skills.

## Contents

- `barcode_lua/`
  - `barcode.lua` — patched + syntax-validated script (OSC bridge built in)
  - `osc_patch_snippet.lua` — just the `osc.event` handler, documented
  - `two_way_feedback_optional.lua` — optional norns→web feedback add-on
- `barcode_web/` — the local web control surface + show gallery + Python
  bridge. "DSP Mystic 1" aesthetic, large accessible text. See its README.
- `touchosc/barcode_full_control.tosc` — TouchOSC layout with complete
  per-voice control (6 voice pages × 11 params each + a global page).
- `feedback_math_for_sound_art.md` — the math of mic/speaker feedback
  (Barkhausen criterion, inverse-square distance) for feedback-based pieces.
- `GIT_SETUP.md` — how to sync this whole project with norns via git (one
  `git pull` instead of SMB/FileZilla/paste pain).
- `skills/` — reusable skills:
  - `norns-web-control` — norns→webpage control architecture
  - `lua-syntax-validation` — validating Lua edits with `luac -p`
  - `interactive-performance-prep` — the whole multi-user show pattern
  - `git-sync-embedded-device` — git workflow for SSH-accessed devices

## Quick start

1. Get this project onto norns via git (see `GIT_SETUP.md`).
2. Point barcode at `barcode_lua/barcode.lua` (symlink or re-select).
   Reload the script on norns.
3. `cd barcode_web && python3 server.py`
4. Connect phones via norns hotspot (join wifi "norns", password
   "nnnnnnnn"), visit `http://172.24.1.1:8080/`, or scan the QR on the page.
5. Control surface at `/`, crowd gallery at `/gallery`.

## Capabilities

- **Control surface** (`/`): transport buttons (record/clear/reverse/LFO
  sync), level/filter/slew sliders, and 2 XY pads whose axes can each be
  pointed at ANY of the 70 parameters via big grouped dropdowns. Defaults:
  PAD A = texture morph (V1 rate/level), PAD B = LFO chaos (V3 rate/pan LFO).
- **TouchOSC** (`touchosc/`): every per-voice parameter across 6 voice
  pages + global page, for a single dedicated performer.
- **Show gallery** (`/gallery`): audience uploads photos/video/audio that
  appear live for everyone.
- **Multi-user sync**: all phones stay in sync with each other; optional
  patch adds norns→phone mirroring.

## What's NOT possible (researched)

- Embedding the web page inside TouchOSC, or vice versa — TouchOSC has no
  web view. They coexist as independent OSC clients to norns.

## Validation status

- `barcode.lua` passes `luac5.4 -p`.
- `server.py` compiles; all endpoints smoke-tested with curl (pages, /osc,
  /upload, /list, /uploads/<f>).
- `app.js` / `config.js` pass `node -c`.
- `.tosc` is valid zlib+XML, 77 unique OSC paths, no space-containing
  addresses.
