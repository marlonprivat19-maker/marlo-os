#!/usr/bin/env python3
"""Generate the MARLO Plasma desktop themes: marlo-glass (translucent) and marlo-glass-opaque."""
import json, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plasma-theme")
GRID = [("topleft",0,0),("top",12,0),("topright",24,0),("left",0,12),("center",12,12),("right",24,12),
        ("bottomleft",0,24),("bottom",12,24),("bottomright",24,24)]

def svg(rx, margin, top_a, bot_a):
    ids = "".join(f'<rect id="{n}" x="{x}" y="{y}" width="12" height="12" fill="none"/>' for n, x, y in GRID)
    hints = (f'<rect id="hint-left-margin" width="{margin}" height="1" fill="none"/><rect id="hint-right-margin" width="{margin}" height="1" fill="none"/>'
             f'<rect id="hint-top-margin" width="1" height="{margin}" fill="none"/><rect id="hint-bottom-margin" width="1" height="{margin}" fill="none"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 36 36">
<defs>
<linearGradient id="body" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#16314f" stop-opacity="{top_a}"/><stop offset="1" stop-color="#0a1626" stop-opacity="{bot_a}"/></linearGradient>
<linearGradient id="gloss" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff" stop-opacity=".30"/><stop offset="1" stop-color="#ffffff" stop-opacity=".03"/></linearGradient>
</defs>
<rect x=".5" y=".5" width="35" height="35" rx="{rx}" fill="url(#body)" stroke="#ffffff" stroke-opacity=".38"/>
<rect x="1" y="1" width="34" height="16" rx="{max(rx-1,0)}" fill="url(#gloss)"/>
{ids}{hints}
</svg>
'''

def build(theme_id, name, top_a, bot_a):
    base = os.path.join(ROOT, theme_id)
    for d in ("widgets", "dialogs"):
        os.makedirs(os.path.join(base, d), exist_ok=True)
    json.dump({"KPackageStructure": "Plasma/Theme", "KPlugin": {"Id": theme_id, "Name": name,
               "Description": "MARLO OS glass look", "Authors": [{"Name": "MARLO OS"}], "Version": "0.2",
               "License": "GPL-3.0+"}}, open(os.path.join(base, "metadata.json"), "w"), indent=2)
    for rel, rx, m in (("widgets/panel-background.svg", 0, 2), ("widgets/background.svg", 12, 10), ("dialogs/background.svg", 12, 10)):
        open(os.path.join(base, rel), "w").write(svg(rx, m, top_a, bot_a))

if __name__ == "__main__":
    build("marlo-glass", "MARLO Glass", ".62", ".80")
    build("marlo-glass-opaque", "MARLO Glass (opaque)", "1", "1")
