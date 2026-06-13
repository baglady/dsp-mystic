---
name: norns-web-control
description: Use this skill when the user wants to control a norns script (or any OSC-addressable device) from a phone/tablet web browser instead of TouchOSC -- especially when they want MULTIPLE people to connect at once (e.g. via the norns hotspot) and/or want live feedback synced across devices. Triggers include "make this a webpage", "host this locally", "let people scan a QR code to control it", "multiple people controlling my norns", or requests to convert an existing TouchOSC layout into a browser-based control surface. Covers the full architecture: a small Python bridge on norns translating HTTP -> OSC, a config-driven HTML/JS frontend with buttons/sliders/configurable XY pads, and QR-code-based discovery for norns' hotspot network.
---

# norns Web Control

## Why this exists

TouchOSC is single-user and per-device. For live performance situations
where an audience or group should be able to poke at parameters together
(via norns' own WiFi hotspot, which has NO internet access), a local
webpage is far more accessible -- no app install, just scan a QR code.

## Architecture (always this shape)

```
[phones/tablets] --HTTP/WS--> [Python bridge on norns] --UDP OSC--> [matron :10111]
```

- **norns has no built-in HTTP server for custom UIs.** It's a full Linux
  box (Debian-based, SSH as `we@norns.local`, password `sleep` by
  default) -- the bridge is a small Python script run via SSH or cron.
- **Use Python, not Node.** norns does NOT ship with Node.js and
  installing it requires manual download + build (RAM-constrained,
  fragile). Python 3 + stdlib (`http.server`, `socketserver`, raw UDP
  socket for OSC) needs ZERO extra installs. Only the optional live-sync
  WebSocket feedback needs `pip3 install websockets --break-system-packages`
  (pure-Python wheels exist for ARM, this is safe).
- **Hand-roll OSC encoding.** Don't bother with `python-osc` -- OSC
  messages are trivial: null-padded address string + null-padded type-tag
  string (`,f` or `,i`) + big-endian packed args, everything aligned to 4
  bytes. ~20 lines, see `encode_osc_message` pattern below.
- **norns hotspot networking facts** (SYSTEM > WIFI > HOTSPOT):
  - SSID `norns`, password `nnnnnnnn` by default
  - norns is the gateway at **172.24.1.1**
  - NO internet access -- any CDN-hosted JS (QR libraries, fonts, icon
    sets) will fail to load. Everything must be vendored/local or avoided.
  - Default bridge URL becomes `http://172.24.1.1:8080/`

## File layout to produce

```
project_web/
  server.py          -- the bridge (see below)
  generate_qr.py      -- regenerates static/qr.png for a given IP/port
  static/
    index.html
    app.js            -- rendering + event logic, rarely needs edits
    config.js         -- ALL layout/mapping lives here, edit this for changes
    qr.png            -- pre-generated for 172.24.1.1:8080
  README.md           -- setup + connection instructions
```

## server.py essentials

- `ThreadingHTTPServer` serving `static/` on port 8080
- `POST /osc` endpoint: body `{"path": "...", "args": [...]}`, encodes and
  sends via UDP to `127.0.0.1:10111`
- Optional `websockets`-based broadcaster on port 8081: every `/osc` POST
  also broadcasts the same `{path, args}` as JSON to all connected
  WebSocket clients, so every browser's UI stays in sync (e.g. if one
  person moves a slider, everyone sees it move)
- Gracefully degrade if `websockets` isn't installed -- controls still work,
  just no cross-client sync. Never let a missing optional dependency break
  core functionality.

## config.js essentials (the part the user will iterate on)

Three control types, each as a list of items in a config object:

1. **buttons** -- `{label, path, type: "toggle"|"momentary"}`. Toggle
   sends 1/0 alternating; momentary sends 1 on press, 0 on release.
2. **sliders** -- `{label, path, default}`. Single float 0-1 -> `path`.
3. **xyPads** -- the interesting one. Each pad has `xAxisOptions` and
   `yAxisOptions`, each a list of `{label, paths: [...]}`. A `<select>`
   dropdown per axis lets ANY connected user re-target what that axis
   controls live, without touching code. `paths` is an array so one axis
   can drive multiple OSC addresses at once (e.g. two voices' pan in
   parallel) -- this is how "4 parameters from one pad" works: 2 on X
   (rare, usually 1) and up to N on Y, or split as the user wants across
   the two axes' option lists.

Y axis convention: invert so top of pad = 1, bottom = 0 (standard synth
XY pad feel) -- `yVal = 1 - normalizedPointerY`.

## Frontend design notes

- Dark theme, large touch targets (44px+ minimum, sliders use oversized
  thumbs), `touch-action: none` on XY pads to prevent scroll-hijacking
  during drags.
- Use `pointerdown/move/up/cancel` events (not mouse/touch separately) --
  covers both with one set of listeners and handles multi-touch correctly
  via `setPointerCapture`.
- Match the visual identity to the script/project being controlled (e.g.
  a "barcode" scanner script got a barcode/scanline motif with red accent
  on near-black) -- don't default to generic Bootstrap-blue.

## QR code generation

Generate server-side with the `qrcode` Python package (`pip install
qrcode`) pointing at the expected hotspot URL `http://172.24.1.1:8080/`,
save as a static PNG checked into `static/`. Do NOT use a JS QR library
from a CDN -- the hotspot has no internet, so CDN scripts fail silently
and the code never renders. Provide `generate_qr.py` so the user can
regenerate for a different IP if they're on regular WiFi instead of the
hotspot.

## Common pitfalls (from prior debugging)

- norns param IDs with spaces (e.g. `"rec level"`) break as literal
  `/param/rec level` OSC addresses. If bridging to such params, route
  through a custom `/your_prefix/rec_level`-style path in the script's
  `osc.event` handler and call `params:set("rec level", v)` internally --
  Lua strings handle spaces fine, only the OSC layer can't.
- Test incrementally: confirm the bridge receives POSTs (print/log every
  `/osc` call) before worrying about whether norns responds -- isolates
  network/bridge issues from script-side OSC handler issues.
