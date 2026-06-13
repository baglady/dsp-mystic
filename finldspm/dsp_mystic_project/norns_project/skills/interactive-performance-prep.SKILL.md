---
name: interactive-performance-prep
description: Use this skill when preparing an interactive/participatory live performance or installation where an audience or group controls or contributes to a system (music, visuals, lighting) from their own phones. Covers the recurring architecture - a local Python server on the performance machine that (a) bridges a touch web UI to the instrument via OSC/MIDI, (b) hosts a multi-user file-upload gallery for crowd-sourced show media, (c) keeps multiple clients in sync, and (d) is reachable via a device hotspot with QR-code onboarding. Also covers what is NOT possible (e.g. embedding a live web view inside TouchOSC), git-based file sync to embedded devices, and the math of acoustic feedback when the instrument is a mic/speaker loop. Trigger for "interactive show", "audience controls", "everyone scans a QR to play/upload", "crowd-sourced visuals", or extending a single-user controller into a multi-user one.
---

# Interactive Performance Prep

## The recurring architecture

For "many phones, one instrument/installation" shows, the same shape keeps
working:

```
[phones] --HTTP/WS--> [Python server on the show machine] --OSC/MIDI--> [instrument]
                              |
                              +-- also hosts: file-upload gallery, synced state
                              +-- reachable via device hotspot, QR onboarding
```

One Python process (stdlib only -- see norns-web-control skill for why not
Node) does everything: serves the control surface, serves a media gallery,
forwards control OSC, accepts uploads, and broadcasts state to keep clients
synced. This avoids running multiple servers/ports the audience has to
juggle.

## Multi-user sync: two directions, very different cost

- **client <-> client** (phone A moves a slider, phone B sees it): CHEAP.
  The server already receives every control message; just broadcast it to
  all connected WebSocket clients. ~10 lines. Do this by default.
- **instrument -> clients** (a knob moved ON the device shows on phones):
  COSTLY in proportion to coverage. The instrument must (a) know the
  server's address and (b) emit on every relevant change. Full coverage of
  N params means wrapping N actions. The 80/20: only mirror the few
  controls people fight over (master level, filter). Don't promise full
  bidirectional mirroring in an hour -- scope it honestly.

Rate-limit instrument->client feedback (~10-20 Hz). Never echo on every
audio/LFO tick or you flood the network.

## File-upload gallery (crowd-sourced show media)

Pure-stdlib Python can do multipart upload WITHOUT the `cgi` module (which
was REMOVED in Python 3.13 -- don't rely on it). Hand-roll the multipart
split on the boundary from the Content-Type header. Key points:
- Whitelist extensions; cap request size (e.g. 200 MB).
- Prefix saved filenames with a timestamp to avoid collisions; sanitize
  (`os.path.basename`, strip `..`, `/`, `\`).
- Serve uploads back from a dedicated `/uploads/<file>` route, not the
  static dir.
- A `/list` JSON endpoint + a gallery page that polls it every few seconds
  lets everyone see new uploads appear live.
- Gallery tiles: `<img>` for images, `<video controls>` for video,
  `<audio controls>` for audio, link for other.

## Onboarding: hotspot + QR

Device hotspots have NO internet (see norns-web-control skill: norns
hotspot is 172.24.1.1). So:
- Generate the QR as a static PNG at build time (with internet), pointing
  at the fixed hotspot URL. Never use a CDN-hosted JS QR lib -- it won't
  load on the hotspot.
- Show the QR + URL on the page itself so anyone already connected can hold
  their phone up for others.

## What is NOT possible (don't promise these)

- **Embedding a live web page inside TouchOSC**: TouchOSC (Mk1 or Mk2) has
  no web-view / iframe / "open URL" control. Its control types are faders,
  encoders, buttons, toggles, XY pads, multi-faders, LEDs, labels. Mk2 adds
  Lua scripting for control LOGIC, not web embedding. TouchOSC and a custom
  web page coexist as two independent OSC clients pointing at the same
  instrument; they don't nest.
- Conversely a browser page can't embed the TouchOSC app.

## Aesthetics for performance UIs

- LARGE everything. Readable from a distance, by all ages, in a dark venue.
  Body text >=18px, control labels >=18px, selector dropdowns >=20px with
  >=56px tap height. Big slider thumbs (40px+), big crosshairs on XY pads.
- Dark background is stage-friendly. If matching an existing brand/site
  aesthetic, pull its actual design tokens (fonts, palette) from prior work
  rather than inventing -- search past conversations for the established
  look.
- Offline-safe fonts: name the brand fonts but always include robust system
  fallbacks, since the hotspot can't fetch Google Fonts. The page must look
  intentional even when the webfont never loads.

## Acoustic feedback as instrument (if the show is feedback-based)

If the instrument is a mic->processing->speaker loop, the controllable
physics is the Barkhausen criterion: sustained feedback when loop gain
|A.B| = 1 AND loop phase = multiple of 360 degrees. Levers, by power:
distance (inverse-square, ~6 dB per doubling of mic-speaker distance), amp
gain, mic/speaker directionality (null-pointing), room modes, and EQ
notching. Anything inserted in the loop (a delay, filter, looper) becomes
part of B and retunes which frequencies feed back. See
feedback_math_for_sound_art.md for the full writeup and formulas.

## Build/validate checklist

- Server: `python3 -c "import py_compile; py_compile.compile('server.py', doraise=True)"`
- Live smoke test every endpoint with curl before the show (GET pages, POST
  /osc, POST /upload, GET /list, GET /uploads/<f>).
- Front-end JS: `node -c app.js && node -c config.js`.
- Lua patches: see lua-syntax-validation skill (`luac5.4 -p`).
- File sync to the device: use git (see git-sync-embedded-device skill), not
  SMB/paste -- those repeatedly failed/truncated in practice.
