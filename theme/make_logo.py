#!/usr/bin/env python3
"""Draw the MARLO orb logo (glossy blue sphere) as PNG, pure Python."""
import math, struct, sys, zlib
def png(path, size=256, wide=False):
    w, h = (size * 3, size) if wide else (size, size)
    rows = []
    for j in range(h):
        row = bytearray([0])
        for i in range(w):
            if wide:   # welcome banner: dark gradient with orb at left
                u = i / w; r, g, b = 10 + 20 * u, 30 + 40 * (1 - j / h), 60 + 70 * (1 - u); a = 255
                dx, dy = i - h / 2, j - h / 2
            else:
                r = g = b = 0; a = 0; dx, dy = i - w / 2, j - h / 2
            d = math.hypot(dx, dy) / (h * 0.42)
            if d <= 1:
                hl = max(0.0, 1 - math.hypot(dx + h * 0.12, dy + h * 0.16) / (h * 0.3))
                rr, gg, bb = 20 + 100 * (1 - d), 90 + 120 * (1 - d * 0.6), 190 + 60 * (1 - d)
                r, g, b = rr + 200 * hl ** 2, gg + 150 * hl ** 2, bb + 60 * hl ** 2
                a = 255 if d < 0.97 else int(255 * (1 - d) / 0.03)
                if wide: a = 255
            row += bytes((min(255, int(r)), min(255, int(g)), min(255, int(b)), a))
        rows.append(bytes(row))
    def ch(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
                           + ch(b"IDAT", zlib.compress(b"".join(rows), 9)) + ch(b"IEND", b""))
if __name__ == "__main__":
    png(sys.argv[1], 256, len(sys.argv) > 2 and sys.argv[2] == "wide")
