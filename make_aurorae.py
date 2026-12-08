#!/usr/bin/env python3
"""Generate the optional MARLO Glass Aurorae window decoration (opt-in, experimental)."""
import os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aurorae", "MarloGlass")
NAMES = ["topleft","top","topright","left","center","right","bottomleft","bottom","bottomright"]
POS = [(0,0),(12,0),(24,0),(0,12),(12,12),(24,12),(0,24),(12,24),(24,24)]

def frame_svg():
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="36" height="84" viewBox="0 0 36 84"><defs>'
             '<linearGradient id="ga" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1d4470" stop-opacity=".72"/><stop offset="1" stop-color="#0a1626" stop-opacity=".82"/></linearGradient>'
             '<linearGradient id="gi" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#16263c" stop-opacity=".55"/><stop offset="1" stop-color="#0a1626" stop-opacity=".65"/></linearGradient>'
             '<linearGradient id="gl" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".32"/><stop offset="1" stop-color="#fff" stop-opacity=".03"/></linearGradient></defs>']
    for prefix, y0, grad in (("decoration", 0, "ga"), ("decoration-inactive", 44, "gi")):
        parts.append(f'<rect x=".5" y="{y0+.5}" width="35" height="35" rx="10" fill="url(#{grad})" stroke="#fff" stroke-opacity=".4"/>')
        parts.append(f'<rect x="1" y="{y0+1}" width="34" height="14" rx="9" fill="url(#gl)"/>')
        for n, (x, y) in zip(NAMES, POS):
            parts.append(f'<rect id="{prefix}-{n}" x="{x}" y="{y0+y}" width="12" height="12" fill="none"/>')
    parts.append("</svg>")
    return "".join(parts)

def glyph(kind, c):
    s = f'stroke="{c}" stroke-width="1.6" fill="none" stroke-linecap="round" stroke-linejoin="round"'
    return {
        "close": f'<path d="M8 8L16 16M16 8L8 16" {s}/>',
        "minimize": f'<path d="M8 15H16" {s}/>',
        "maximize": f'<rect x="8" y="8" width="8" height="8" rx="1" {s}/>',
        "restore": f'<rect x="8" y="10" width="6" height="6" rx="1" {s}/><path d="M10 8H16V14" {s}/>',
        "alldesktops": f'<circle cx="12" cy="12" r="3" fill="{c}"/>',
        "keepabove": f'<path d="M8 14L12 9L16 14" {s}/>',
        "keepbelow": f'<path d="M8 10L12 15L16 10" {s}/>',
        "shade": f'<path d="M8 9H16M8 14H16" {s}/>',
        "help": f'<text x="12" y="16.5" font-size="11" font-weight="700" text-anchor="middle" fill="{c}" font-family="sans-serif">?</text>',
    }[kind]

def button_svg(kind):
    p = ['<svg xmlns="http://www.w3.org/2000/svg" width="72" height="72" viewBox="0 0 72 72">']
    for row, state in enumerate(("active", "inactive", "deactivated")):
        for col, mode in enumerate(("center", "hover", "pressed")):
            x, y = col * 24, row * 24
            fg = "#ffffff" if state == "active" else "#b9c7da"
            op = {"center": .0, "hover": .28, "pressed": .45}[mode]
            bg = ("#e0344a" if kind == "close" else "#ffffff")
            if state == "deactivated": fg = "#7d8aa0"
            p.append(f'<g id="{state}-{mode}" transform="translate({x} {y})"><rect id="{state}-{mode}-bg" x="1" y="1" width="22" height="22" rx="6" fill="{bg}" fill-opacity="{op}"/>{glyph(kind, fg)}</g>')
    p.append("</svg>")
    return "".join(p)

def main():
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "decoration.svg"), "w").write(frame_svg())
    for k in ("close","minimize","maximize","restore","alldesktops","keepabove","keepbelow","shade","help"):
        open(os.path.join(OUT, k + ".svg"), "w").write(button_svg(k))
    open(os.path.join(OUT, "metadata.desktop"), "w").write(
        "[Desktop Entry]\nName=MARLO Glass\nComment=MARLO OS glass window decoration (experimental)\n"
        "X-KDE-PluginInfo-Name=MarloGlass\nX-KDE-PluginInfo-Author=MARLO OS\nX-KDE-PluginInfo-Version=0.2\n"
        "X-KDE-PluginInfo-License=GPL\n")
    open(os.path.join(OUT, "MarloGlassrc"), "w").write(
        "[General]\nActiveTextColor=255,255,255\nInactiveTextColor=185,199,218\nTitleAlignment=Left\nTitleVerticalAlignment=Center\n"
        "ButtonWidth=26\nButtonHeight=26\nButtonSpacing=3\nButtonMarginTop=4\nButtonsOnLeft=\nButtonsOnRight=HIAX\n"
        "Shadow=true\n\n[Layout]\nBorderLeft=5\nBorderRight=5\nBorderBottom=5\nTitleEdgeTop=5\nTitleEdgeBottom=3\n"
        "TitleEdgeLeft=6\nTitleEdgeRight=6\nTitleBorderLeft=6\nTitleBorderRight=6\nTitleHeight=32\nPaddingTop=0\nPaddingBottom=0\n")

if __name__ == "__main__":
    main()
