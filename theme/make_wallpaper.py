#!/usr/bin/env python3
"""Generate the MARLO default wallpaper (pure Python, no dependencies)."""
import math, struct, sys, zlib

def glow(x, y, cx, cy, rx, ry):
    d = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
    return max(0.0, 1.0 - d) ** 1.6

def make(path, w=1920, h=1080, variant="blue"):
    rows = []
    for j in range(h):
        row = bytearray([0])
        for i in range(w):
            u, v = i / w, j / h
            t = min(1.0, (u * 0.4 + v * 0.8) / 1.2)
            r, g, b = 4 + 6 * t, 32 + 36 * (1 - t) + 20 * t, 47 + 70 * (1 - t) + 20 * t
            a = glow(u, v, 0.75, 0.22, 0.6, 0.45)   # bright top-right glow
            c = glow(u, v, 0.2, 0.88, 0.7, 0.5)     # deep bottom-left glow
            r += 60 * a + 0 * c; g += 140 * a + 60 * c; b += 220 * a + 140 * c
            if variant == "violet":
                r, g, b = r + b * 0.45, g * 0.6, b
            elif variant == "teal":
                r, g, b = r * 0.5, g * 1.15 + b * 0.2, b * 0.85
            row += bytes(min(255, int(k)) for k in (r, g, b))
        rows.append(bytes(row))
    raw = b"".join(rows)
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    open(path, "wb").write(png)

if __name__ == "__main__":
    make(sys.argv[1] if len(sys.argv) > 1 else "marlo-glass.png", variant=sys.argv[2] if len(sys.argv) > 2 else "blue")
