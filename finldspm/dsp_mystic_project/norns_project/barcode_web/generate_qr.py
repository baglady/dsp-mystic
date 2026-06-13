#!/usr/bin/env python3
"""
Regenerate the QR code if your norns' IP/port differs from the default.

Default assumes norns hotspot mode (SYSTEM > WIFI > HOTSPOT), where norns
is the gateway at 172.24.1.1. If you're on a regular WiFi network instead,
check norns' IP under SYSTEM > WIFI and pass it here.

Usage:
    python3 generate_qr.py                      # uses hotspot default
    python3 generate_qr.py 192.168.1.42 8080    # custom IP/port
"""
import sys

try:
    import qrcode
except ImportError:
    print("Install with: pip3 install qrcode --break-system-packages")
    sys.exit(1)

ip = sys.argv[1] if len(sys.argv) > 1 else "172.24.1.1"
port = sys.argv[2] if len(sys.argv) > 2 else "8080"
url = f"http://{ip}:{port}/"

img = qrcode.make(url, box_size=8, border=2)
img.save("static/qr.png")
print(f"Saved static/qr.png for {url}")
