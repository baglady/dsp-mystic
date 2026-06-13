#!/usr/bin/env python3
"""
Norns web control bridge + show file host.

Endpoints:
  GET  /                 -> control surface (static/index.html)
  GET  /gallery          -> uploaded media gallery (static/gallery.html)
  POST /osc              -> {"path":..., "args":[...]} forwarded to norns
  POST /upload           -> multipart file upload, saved to uploads/
  GET  /uploads/<file>   -> serve an uploaded file
  GET  /list             -> JSON list of uploaded files

Python standard library only. Optional WebSocket sync needs `websockets`.
"""

import asyncio
import http.server
import json
import os
import socket
import socketserver
import struct
import threading
import time
import urllib.parse

HTTP_PORT = 8080
WS_PORT = 8081
OSC_HOST = "127.0.0.1"
OSC_PORT = 10111
FEEDBACK_PORT = 10112

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

ALLOWED_EXT = {
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp", ".heic",
    ".mp4", ".mov", ".webm", ".m4v", ".avi", ".mkv",
    ".mp3", ".wav", ".aif", ".aiff", ".flac", ".ogg", ".m4a",
    ".pdf", ".txt",
}
MAX_UPLOAD_BYTES = 200 * 1024 * 1024


# ---- OSC encode ----
def _osc_pad(b): return b + b"\x00" * ((4 - (len(b) % 4)) % 4)
def _osc_string(s): return _osc_pad(s.encode("utf-8") + b"\x00")

def encode_osc_message(path, args):
    tags = ","; ab = b""
    for a in args:
        if isinstance(a, float): tags += "f"; ab += struct.pack(">f", a)
        elif isinstance(a, int): tags += "i"; ab += struct.pack(">i", a)
        else: tags += "f"; ab += struct.pack(">f", float(a))
    return _osc_string(path) + _osc_string(tags) + ab

_osc_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def send_osc(path, args):
    _osc_socket.sendto(encode_osc_message(path, args), (OSC_HOST, OSC_PORT))


# ---- WebSocket feedback (optional) ----
try:
    import websockets
    HAVE_WEBSOCKETS = True
except ImportError:
    HAVE_WEBSOCKETS = False

_ws_clients = set()
_ws_loop = None

async def _ws_handler(websocket):
    _ws_clients.add(websocket)
    try:
        async for _ in websocket: pass
    finally:
        _ws_clients.discard(websocket)

async def _ws_main():
    async with websockets.serve(_ws_handler, "0.0.0.0", WS_PORT):
        await asyncio.Future()

def broadcast_feedback(payload):
    if not HAVE_WEBSOCKETS or _ws_loop is None: return
    msg = json.dumps(payload)
    async def _send():
        if _ws_clients:
            await asyncio.gather(*(c.send(msg) for c in list(_ws_clients)),
                                 return_exceptions=True)
    asyncio.run_coroutine_threadsafe(_send(), _ws_loop)

def start_ws_server_thread():
    if not HAVE_WEBSOCKETS:
        print("websockets module not found -- feedback channel disabled.")
        print("  install with: pip3 install websockets --break-system-packages")
        return
    global _ws_loop
    def runner():
        global _ws_loop
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        _ws_loop = loop
        loop.run_until_complete(_ws_main())
    threading.Thread(target=runner, daemon=True).start()


# ---- OSC feedback listener (norns -> web 2-way) ----
def _decode_osc(data):
    try:
        end = data.index(b"\x00")
        path = data[:end].decode("utf-8")
        idx = (end + 4) & ~3
        if idx >= len(data) or data[idx:idx+1] != b",":
            return (path, [])
        tend = data.index(b"\x00", idx)
        tags = data[idx+1:tend].decode("utf-8")
        idx = (tend + 4) & ~3
        args = []
        for t in tags:
            if t == "f": args.append(struct.unpack(">f", data[idx:idx+4])[0]); idx += 4
            elif t == "i": args.append(struct.unpack(">i", data[idx:idx+4])[0]); idx += 4
            elif t == "s":
                se = data.index(b"\x00", idx)
                args.append(data[idx:se].decode("utf-8")); idx = (se + 4) & ~3
        return (path, args)
    except Exception:
        return None

def start_osc_feedback_listener():
    def runner():
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.bind(("0.0.0.0", FEEDBACK_PORT))
        except OSError as e:
            print(f"OSC feedback listener could not bind {FEEDBACK_PORT}: {e}")
            return
        print(f"Listening for norns OSC feedback on udp/{FEEDBACK_PORT}")
        while True:
            data, _ = s.recvfrom(4096)
            d = _decode_osc(data)
            if d: broadcast_feedback({"path": d[0], "args": d[1]})
    threading.Thread(target=runner, daemon=True).start()


# ---- multipart parsing (no cgi module) ----
def parse_multipart(body, boundary):
    delim = b"--" + boundary
    for part in body.split(delim):
        if not part or part in (b"--\r\n", b"--", b"\r\n"): continue
        if part.startswith(b"\r\n"): part = part[2:]
        he = part.find(b"\r\n\r\n")
        if he == -1: continue
        raw = part[:he].decode("utf-8", "replace")
        content = part[he+4:]
        if content.endswith(b"\r\n"): content = content[:-2]
        filename = None
        for line in raw.split("\r\n"):
            if line.lower().startswith("content-disposition"):
                for tok in line.split(";"):
                    tok = tok.strip()
                    if tok.startswith("filename="):
                        filename = tok[len("filename="):].strip('"')
        if filename:
            yield (filename, content)

def safe_filename(name):
    name = os.path.basename(name).replace("\\", "_").replace("/", "_").replace("..", "_")
    return f"{int(time.time())}_{name}"


# ---- HTTP ----
class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def do_GET(self):
        if self.path == "/list": return self._serve_list()
        if self.path.startswith("/uploads/"): return self._serve_upload()
        if self.path == "/gallery": self.path = "/gallery.html"
        return super().do_GET()

    def _serve_list(self):
        files = []
        for f in sorted(os.listdir(UPLOAD_DIR), reverse=True):
            full = os.path.join(UPLOAD_DIR, f)
            if os.path.isfile(full):
                ext = os.path.splitext(f)[1].lower()
                kind = "other"
                if ext in (".jpg",".jpeg",".png",".gif",".webp",".bmp",".heic"): kind = "image"
                elif ext in (".mp4",".mov",".webm",".m4v",".avi",".mkv"): kind = "video"
                elif ext in (".mp3",".wav",".aif",".aiff",".flac",".ogg",".m4a"): kind = "audio"
                files.append({"name": f, "kind": kind, "size": os.path.getsize(full)})
        body = json.dumps(files).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_upload(self):
        fname = os.path.basename(urllib.parse.unquote(self.path[len("/uploads/"):]))
        full = os.path.join(UPLOAD_DIR, fname)
        if not os.path.isfile(full):
            self.send_response(404); self.end_headers(); return
        self.send_response(200)
        self.send_header("Content-Length", str(os.path.getsize(full)))
        self.end_headers()
        with open(full, "rb") as f:
            self.wfile.write(f.read())

    def do_POST(self):
        if self.path == "/osc": return self._handle_osc()
        if self.path == "/upload": return self._handle_upload()
        self.send_response(404); self.end_headers()

    def _handle_osc(self):
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        try:
            data = json.loads(body)
            path = data["path"]; args = data.get("args", [])
            print(f"OSC OUT: {path} {args}")
            send_osc(path, args)
            broadcast_feedback({"path": path, "args": args})
            self.send_response(200)
            self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(b'{"ok":true}')
        except Exception as e:
            self.send_response(400)
            self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode())

    def _handle_upload(self):
        ctype = self.headers.get("Content-Type", "")
        length = int(self.headers.get("Content-Length", 0))
        if length > MAX_UPLOAD_BYTES:
            self.send_response(413); self.end_headers()
            self.wfile.write(b'{"ok":false,"error":"file too large"}'); return
        if "multipart/form-data" not in ctype or "boundary=" not in ctype:
            self.send_response(400); self.end_headers()
            self.wfile.write(b'{"ok":false,"error":"expected multipart"}'); return
        boundary = ctype.split("boundary=")[1].strip().strip('"').encode()
        body = self.rfile.read(length)
        saved = []
        try:
            for filename, content in parse_multipart(body, boundary):
                ext = os.path.splitext(filename)[1].lower()
                if ext not in ALLOWED_EXT: continue
                safe = safe_filename(filename)
                with open(os.path.join(UPLOAD_DIR, safe), "wb") as f:
                    f.write(content)
                saved.append(safe)
            self.send_response(200)
            self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "saved": saved}).encode())
        except Exception as e:
            self.send_response(500)
            self.send_header("Content-Type", "application/json"); self.end_headers()
            self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode())

    def log_message(self, fmt, *args): pass


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    start_ws_server_thread()
    start_osc_feedback_listener()
    server = ThreadingHTTPServer(("0.0.0.0", HTTP_PORT), Handler)
    print(f"Serving {STATIC_DIR} on http://0.0.0.0:{HTTP_PORT}/")
    print(f"  control surface : http://0.0.0.0:{HTTP_PORT}/")
    print(f"  show gallery    : http://0.0.0.0:{HTTP_PORT}/gallery")
    print(f"  uploads saved to: {UPLOAD_DIR}")
    print(f"Sending OSC to {OSC_HOST}:{OSC_PORT}")
    if HAVE_WEBSOCKETS:
        print(f"Feedback WebSocket on ws://0.0.0.0:{WS_PORT}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass

if __name__ == "__main__":
    main()
