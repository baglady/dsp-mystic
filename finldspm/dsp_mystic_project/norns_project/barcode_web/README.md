# barcode web control

A local webpage for controlling the `barcode` norns script from any phone
or tablet on the same network -- including norns' own hotspot. Multiple
people can connect and play with it simultaneously.

## What's included

- `server.py` -- runs on norns, serves the webpage and forwards control
  messages to norns' OSC listener (port 10111)
- `static/index.html`, `static/app.js`, `static/config.js` -- the webpage
- `generate_qr.py` -- regenerates the QR code if your IP/port differ
- `static/qr.png` -- pre-generated QR code for the default hotspot address
  `http://172.24.1.1:8080/`

## Requirements on barcode.lua

This assumes the OSC patch from `osc_patch_snippet.lua` (from our earlier
work) is already added to `init()` in `barcode.lua`, so it can respond to
`/barcode/...` addresses for per-voice bias/LFO controls and the
space-containing global params (pre/rec level, slew times).

The CONTROL-page-equivalent buttons (recording, clear, reverse, LFO sync)
and the filter sliders use norns' built-in `/param/<id>` OSC API and work
with stock `barcode.lua`.

## Setup on norns (one-time)

1. Get the files onto norns. Easiest via SFTP (Cyberduck etc.) to
   `/home/we/dust/code/barcode_web/`, or `git clone` if you push this to a
   repo, or `scp -r barcode_web we@norns.local:dust/code/`.

2. SSH in:
   ```
   ssh we@norns.local
   ```
   (password `sleep` unless you changed it)

3. (Optional, for live multi-user feedback) install `websockets`:
   ```
   pip3 install websockets --break-system-packages
   ```
   If this fails or you skip it, the page still works for sending
   controls -- you just won't see other users' changes reflected live.

4. Run the bridge:
   ```
   cd ~/dust/code/barcode_web
   python3 server.py
   ```
   You should see:
   ```
   Serving .../static on http://0.0.0.0:8080/
   Sending OSC to 127.0.0.1:10111
   Feedback WebSocket on ws://0.0.0.0:8081/
   ```

## Connecting from phones/tablets

### Option A: norns hotspot (no router needed)
1. On norns: SYSTEM > WIFI > HOTSPOT
2. On each phone: join WiFi network "norns", password "nnnnnnnn" (or your
   custom password if changed)
3. Open a browser and go to `http://172.24.1.1:8080/`, or scan the QR
   code shown at the top of the page (or print `static/qr.png`)

### Option B: shared WiFi network
1. Connect norns to your WiFi (SYSTEM > WIFI)
2. Find norns' IP address (shown in SYSTEM > WIFI)
3. Run `python3 generate_qr.py <norns-ip> 8080` to make a matching QR code
4. Everyone connects to the same WiFi, then visits `http://<norns-ip>:8080/`

## Running on boot (optional)

To avoid SSHing in every time, add a cron `@reboot` entry:
```
crontab -e
```
add:
```
@reboot sleep 15 && cd /home/we/dust/code/barcode_web && python3 server.py >> /home/we/barcode_web.log 2>&1
```

## Customizing the layout

Edit `static/config.js`:

- **buttons**: add/remove entries under `buttons.items`. `type: "toggle"`
  stays lit until tapped again; `type: "momentary"` is pressed/released.
- **sliders**: add/remove entries under `sliders.items`. Each sends a
  single float 0-1 to its `path`.
- **XY pads**: each pad has `xAxisOptions` and `yAxisOptions` -- dropdown
  menus letting anyone change what the pad's X and Y axes control live.
  Each option has a `paths` array -- list more than one path to have a
  single axis drive multiple parameters at once (e.g. two voices' pan
  together).

After editing, just reload the page in the browser -- no server restart
needed (config.js is loaded fresh each time).

## Troubleshooting

- **Nothing happens when I touch a control**: check the bridge's terminal
  output for errors; confirm `barcode.lua` has the OSC patch if you're
  using `/barcode/...` paths.
- **"connected" never appears at top right**: the WebSocket feedback
  channel isn't running (likely `websockets` isn't installed) -- controls
  still work, just without live sync between users.
- **QR code goes to the wrong address**: run `generate_qr.py` with your
  actual norns IP and port.

## Show file gallery (new)

The bridge now also hosts a crowd media gallery for the show:

- Visit `http://<norns-ip>:8080/gallery` (or tap "SHOW GALLERY" on the
  control page).
- Anyone can upload images / video / audio (up to 200 MB each). Files save
  to `barcode_web/uploads/` on norns.
- The gallery auto-refreshes every few seconds so everyone sees new uploads
  appear during the show.
- Uploads are NOT committed to git (see project .gitignore).

## Two-way feedback (optional)

The bridge listens on udp/10112 for OSC coming back FROM norns and
broadcasts it to all web clients. Phone-to-phone sync already works without
any extra setup. To also reflect changes made ON the norns (encoders, etc.)
onto phones, see `barcode_lua/two_way_feedback_optional.lua`.

## Aesthetic

The control surface and gallery use the "DSP Mystic 1" look: deep aubergine
background, cosmic-disco glow palette (sun/pink/teal/lilac), Fraunces italic
+ Space Mono type, with intentionally large text and big XY-pad selectors
for readability at a distance and across ages. Fonts fall back gracefully
to system serif/mono when the hotspot has no internet to fetch webfonts.
