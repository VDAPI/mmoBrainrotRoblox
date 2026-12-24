# HUD R02 (F0c): the three HUD atlases and the loading picture of round R02, drawn as SVG, rendered by headless Chrome
# (tools/icons/render_svg.sh, transparent background) and laid out with Pillow.
#   python3 tools/icons/build_hud_r02.py [--out art/zespol/hud/_wgranie/R02] [--no-render] [--keep-uploaded]
# --keep-uploaded: the sheets the owner already uploaded (UPLOADED_ICONS, frames, fx, loading) stay as they are in
# --out (never redrawn, so their ids keep matching) and only the new icon sheets (05 ...) are rendered.
# Writes ui_hudicons_01.png, _02.png (8x8 cells of 128 px, the icons of art/zespol/hud/ikony/svg/A by name, 64 a
# sheet), ui_hudframes_01.png
# (frames, 9-slice plates, rarity and effect frames), ui_hudfx_01.png (cooldown half disc, rays, edge flash, vignette,
# lanterns, plank tile), single/loading__brama.jpg (1280x720) and hud_r02.json (regions: key -> file, x, y, w, h,
# slice). The page sources go to art/zespol/hud/atlasy/. tools/icons/import_ui.py --hud <manifest> takes them into the
# game (art/ui, Data/UiArt). Pictures only: no blood, wounds or gore (moderation, GUST.md).
import argparse
import base64
import hashlib
import json
import os
import subprocess
import sys

from PIL import Image, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ICON_DIR = os.path.join(ROOT, "art", "zespol", "hud", "ikony", "svg", "A")
PAGES = os.path.join(ROOT, "art", "zespol", "hud", "atlasy")
RENDER = os.path.join(ROOT, "tools", "icons", "render_svg.sh")
BRAMA = os.path.join(ROOT, "art", "zespol", "hud", "_kit", "tlo_brama.jpg")
SIDE, CELL, GRID = 1024, 128, 8
LOADING_SIZE = (1280, 720)

OUTLINE = "#100c08"
IRON = ("#5d6578", "#3a4050", "#1d212b")  # light, mid, dark
BRASS = ("#fbe3a4", "#c99a4a", "#5a3a12")
WOOD = ("#6a4a2e", "#4b3220", "#2a1a0e")
RARITY = {  # sloty.css r1..r5 (Data/Rarities: common, unique, heroic, legendary, mythic)
    "common": ("#f2f4f7", "#b9bec6", "#7a8089", 7),
    "unique": ("#fff3a8", "#f2d33a", "#8f7410", 8),
    "heroic": ("#b6d4ff", "#3d8bff", "#1a4aa0", 8),
    "legendary": ("#ffe08a", "#ff9f1c", "#9a4e00", 10),
    "mythic": ("#ff8fb1", "#e5302a", "#7a0e14", 10),
}


# ------------------------------------------------------------------------------------------------ shared defs

def grad(gid, stops, x1=0, y1=0, x2=0, y2=1):
    s = "".join(f'<stop offset="{o}" stop-color="{c}"{"" if a is None else f" stop-opacity={chr(34)}{a}{chr(34)}"}/>'
                for o, c, a in stops)
    return f'<linearGradient id="{gid}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{s}</linearGradient>'


def rgrad(gid, stops, cx=".5", cy=".5", r=".5"):
    s = "".join(f'<stop offset="{o}" stop-color="{c}"{"" if a is None else f" stop-opacity={chr(34)}{a}{chr(34)}"}/>'
                for o, c, a in stops)
    return f'<radialGradient id="{gid}" cx="{cx}" cy="{cy}" r="{r}">{s}</radialGradient>'


def svg(w, h, defs, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
            f'<defs>{defs}</defs>{body}</svg>')


def rivet(cx, cy, r=4.0, gid="rv"):
    return (f'<circle cx="{cx}" cy="{cy + 1}" r="{r + 0.6}" fill="#000" opacity=".55"/>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{gid})" stroke="{OUTLINE}" stroke-width="1"/>')


RIVET_DEFS = rgrad("rv", [(0, BRASS[0], None), (".5", BRASS[1], None), (1, BRASS[2], None)], cx=".35", cy=".35", r=".7")
IRON_RIVET_DEFS = rgrad("irv", [(0, "#c9ced8", None), (".5", "#5a606c", None), (1, "#16181d", None)],
                        cx=".35", cy=".35", r=".7")
BRASS_V = grad("brv", [(0, BRASS[0], None), (".45", BRASS[1], None), (1, BRASS[2], None)])
IRON_V = grad("irn", [(0, IRON[0], None), (".4", IRON[1], None), (1, IRON[2], None)])


def grain(gid, fx, fy, seed, w, h, alpha="1.9 -0.95", light=False):
    rgb = "0 0 0 0 1  0 0 0 0 0.86  0 0 0 0 0.62" if light else "0 0 0 0 0  0 0 0 0 0  0 0 0 0 0"
    return (f'<filter id="{gid}" x="0" y="0" width="{w}" height="{h}" filterUnits="userSpaceOnUse">'
            f'<feTurbulence type="fractalNoise" baseFrequency="{fx} {fy}" numOctaves="4" seed="{seed}" '
            f'stitchTiles="stitch"/><feColorMatrix values="{rgb}  0 0 0 {alpha}"/></filter>')


# ------------------------------------------------------------------------------------------------ hudframes

def window_frame():
    """256x256, 9-slice SliceCenter 72: oak planks (grain along each side), brass inner line, iron corner brackets."""
    defs = (grad("wh", [(0, WOOD[0], None), (".3", WOOD[1], None), (1, WOOD[2], None)])
            + grad("wv", [(0, WOOD[0], None), (".35", WOOD[1], None), (1, WOOD[2], None)], 0, 0, 1, 0)
            + grad("in", [(0, "#0b0e16", None), (".28", "#151a27", None), (1, "#151a27", None)])
            + grain("gh", "0.004", "0.25", 3, 256, 256) + grain("gv", "0.25", "0.004", 9, 256, 256)
            + RIVET_DEFS + BRASS_V + IRON_V)
    b = []
    b.append(f'<rect x="2" y="2" width="252" height="252" rx="9" fill="{WOOD[2]}" stroke="#0a0502" stroke-width="3"/>')
    # side posts (vertical grain), then top and bottom beams (horizontal grain) over them
    for x in (4, 212):
        b.append(f'<rect x="{x}" y="4" width="40" height="248" fill="url(#wv)"/>')
        b.append(f'<rect x="{x}" y="4" width="40" height="248" filter="url(#gv)" opacity=".55"/>')
        b.append(f'<rect x="{x + 39}" y="4" width="1.5" height="248" fill="#0a0502" opacity=".8"/>')
    for y in (4, 212):
        b.append(f'<rect x="4" y="{y}" width="248" height="40" fill="url(#wh)"/>')
        b.append(f'<rect x="4" y="{y}" width="248" height="40" filter="url(#gh)" opacity=".55"/>')
        b.append(f'<rect x="4" y="{y + 19}" width="248" height="1.5" fill="#0a0502" opacity=".7"/>')
        b.append(f'<rect x="4" y="{y}" width="248" height="1.5" fill="#ffe2b0" opacity=".25"/>')
    # inner panel with a soft shadow under the frame (uniform in the centre)
    b.append('<rect x="44" y="44" width="168" height="168" fill="url(#in)"/>')
    b.append('<rect x="44" y="44" width="168" height="168" fill="none" stroke="#000" stroke-width="5" opacity=".45"/>')
    b.append(f'<rect x="43" y="43" width="170" height="170" fill="none" stroke="url(#brv)" stroke-width="2.5"/>')
    # iron corner brackets (inside the 72 px corners), brass rivets
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
        tx = 0 if sx > 0 else 256
        ty = 0 if sy > 0 else 256
        b.append(f'<g transform="translate({tx} {ty}) scale({sx} {sy})">'
                 f'<path d="M3 3 H62 L54 15 H15 V54 L3 62 Z" fill="url(#irn)" stroke="{OUTLINE}" stroke-width="2"'
                 f' stroke-linejoin="round"/>'
                 f'<path d="M6 6 H56" stroke="#c9ced8" stroke-width="1.2" opacity=".55"/>'
                 f'{rivet(10, 10, 3.6)}{rivet(40, 9, 3)}{rivet(9, 40, 3)}</g>')
    return svg(256, 256, defs, "".join(b))


def corner_fitting():
    """64x64 brass corner fitting, top-left (mirror for the other corners)."""
    defs = BRASS_V + RIVET_DEFS + IRON_RIVET_DEFS
    shape = "M4 4 H58 L50 16 H28 C21 16 16 21 16 28 V50 L4 58 Z"
    body = (f'<path d="{shape}" transform="translate(1 2)" fill="#000" opacity=".5"/>'
            f'<path d="{shape}" fill="url(#brv)" stroke="{OUTLINE}" stroke-width="2.4" stroke-linejoin="round"/>'
            f'<path d="M8 7.5 H50 M7.5 8 V50" stroke="{BRASS[0]}" stroke-width="1.4" opacity=".75"/>'
            f'<path d="M16 28 C16 21 21 16 28 16" fill="none" stroke="{BRASS[2]}" stroke-width="2" opacity=".8"/>'
            + rivet(11, 11, 4.2, "irv") + rivet(38, 10, 2.8, "irv") + rivet(10, 38, 2.8, "irv"))
    return svg(64, 64, defs, body)


def ribbon():
    """256x64 title plaque with pointed ends, horizontal 9-slice (ends in the first / last 44 px)."""
    defs = (grad("rb", [(0, "#2a3248", None), (".5", "#1a2033", None), (1, "#0e1220", None)]) + BRASS_V + RIVET_DEFS)
    path = "M6 32 L30 8 H226 L250 32 L226 56 H30 Z"
    body = (f'<path d="{path}" transform="translate(0 2)" fill="#000" opacity=".5"/>'
            f'<path d="{path}" fill="url(#brv)" stroke="{OUTLINE}" stroke-width="2.4" stroke-linejoin="round"/>'
            f'<path d="M16 32 L34 14 H222 L240 32 L222 50 H34 Z" fill="url(#rb)" stroke="{BRASS[2]}" stroke-width="1.5"/>'
            f'<path d="M36 17 H220" stroke="#ffffff" stroke-width="1" opacity=".12"/>'
            + rivet(24, 32, 3.2) + rivet(232, 32, 3.2))
    return svg(256, 64, defs, body)


def medallion_ring():
    """128x128 forged ring around a 70 px hole (portrait)."""
    defs = (rgrad("mr", [(".55", "#6b4a1c", None), (".6", BRASS[1], None), (".66", IRON[2], None),
                         (".76", IRON[0], None), (".9", IRON[1], None), (".95", BRASS[1], None), (1, BRASS[2], None)],
                  r=".5")
            + grad("mo", [(0, "#ffffff", ".35"), (".5", "#ffffff", "0"), (1, "#000000", ".45")]) + IRON_RIVET_DEFS + RIVET_DEFS)
    ring = "M64 2 A62 62 0 1 1 63.9 2 Z M64 29 A35 35 0 1 0 64.1 29 Z"
    body = [f'<path d="{ring}" fill-rule="evenodd" transform="translate(0 2)" fill="#000" opacity=".5"/>',
            f'<path d="{ring}" fill-rule="evenodd" fill="url(#mr)" stroke="{OUTLINE}" stroke-width="2.4"/>',
            f'<path d="{ring}" fill-rule="evenodd" fill="url(#mo)"/>',
            f'<circle cx="64" cy="64" r="35.5" fill="none" stroke="{OUTLINE}" stroke-width="3"/>',
            f'<circle cx="64" cy="64" r="38.5" fill="none" stroke="{BRASS[1]}" stroke-width="2.4"/>',
            f'<circle cx="64" cy="64" r="57" fill="none" stroke="{BRASS[1]}" stroke-width="2"/>']
    import math
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        body.append(rivet(round(64 + 48 * math.cos(a), 2), round(64 + 48 * math.sin(a), 2), 3.4))
    return svg(128, 128, defs, "".join(body))


def wedge():
    """256x64 iron wedge (character frame bar holder) ending in an arrowhead on the right."""
    defs = IRON_V + RIVET_DEFS + BRASS_V
    path = "M4 10 H196 L214 4 L252 32 L214 60 L196 54 H4 Z"
    body = (f'<path d="{path}" transform="translate(0 2)" fill="#000" opacity=".5"/>'
            f'<path d="{path}" fill="url(#irn)" stroke="{OUTLINE}" stroke-width="2.4" stroke-linejoin="round"/>'
            f'<path d="M6 13 H196 L214 8" stroke="#c9ced8" stroke-width="1.3" fill="none" opacity=".5"/>'
            f'<path d="M206 22 L226 32 L206 42 Z" fill="url(#brv)" stroke="{OUTLINE}" stroke-width="1.6"'
            f' stroke-linejoin="round"/>'
            f'<rect x="4" y="50" width="192" height="4" fill="#000" opacity=".35"/>'
            + rivet(14, 32, 3.4))
    return svg(256, 64, defs, body)


def iron_plate():
    """96x96 iron plate with rivets, 9-slice 24 (rivets inside the corners)."""
    defs = (grad("pl", [(0, "#4a5266", None), (".5", "#2e3442", None), (1, "#1a1e28", None)], 0, 0, ".4", 1)
            + IRON_RIVET_DEFS + BRASS_V)
    body = (f'<rect x="3" y="5" width="90" height="90" rx="8" fill="#000" opacity=".5"/>'
            f'<rect x="3" y="3" width="90" height="90" rx="8" fill="url(#pl)" stroke="{OUTLINE}" stroke-width="2.4"/>'
            f'<rect x="7" y="7" width="82" height="82" rx="5" fill="none" stroke="url(#brv)" stroke-width="1.6"'
            f' opacity=".85"/>'
            f'<path d="M10 6 H86" stroke="#c9ced8" stroke-width="1.2" opacity=".45"/>'
            + rivet(14, 14, 3.2, "irv") + rivet(82, 14, 3.2, "irv") + rivet(14, 82, 3.2, "irv")
            + rivet(82, 82, 3.2, "irv"))
    return svg(96, 96, defs, body)


def rarity_frame(name):
    """128x128 rarity border (transparent inside); heroic and up get corner studs, legendary and mythic a glow."""
    hi, mid, lo, band = RARITY[name]
    defs = (grad("rf", [(0, hi, None), (".38", mid, None), (1, lo, None)], 0, 0, ".3", 1)
            + rgrad("gm", [(0, "#ffffff", None), (".45", hi, None), (1, lo, None)], cx=".35", cy=".35", r=".7"))
    o, r = 6, 16
    inner = o + band
    ring = (f"M{o + r} {o} H{128 - o - r} A{r} {r} 0 0 1 {128 - o} {o + r} V{128 - o - r} A{r} {r} 0 0 1 "
            f"{128 - o - r} {128 - o} H{o + r} A{r} {r} 0 0 1 {o} {128 - o - r} V{o + r} A{r} {r} 0 0 1 {o + r} {o} Z "
            f"M{inner + r - band} {inner} H{128 - inner - r + band} A{r - band} {r - band} 0 0 1 {128 - inner} "
            f"{inner + r - band} V{128 - inner - r + band} A{r - band} {r - band} 0 0 1 {128 - inner - r + band} "
            f"{128 - inner} H{inner + r - band} A{r - band} {r - band} 0 0 1 {inner} {128 - inner - r + band} "
            f"V{inner + r - band} A{r - band} {r - band} 0 0 1 {inner + r - band} {inner} Z")
    body = []
    if name in ("legendary", "mythic"):
        body.append(f'<path d="{ring}" fill-rule="evenodd" fill="{mid}" opacity=".55" '
                    f'style="filter:blur(4px)"/>')
    body += [f'<path d="{ring}" fill-rule="evenodd" fill="url(#rf)" stroke="{OUTLINE}" stroke-width="2"/>',
             f'<path d="M{o + r} {o + 2.5} H{128 - o - r}" stroke="#ffffff" stroke-width="1.4" opacity=".45"/>']
    if name in ("heroic", "legendary", "mythic"):
        for cx, cy in ((o + 5, o + 5), (123 - o, o + 5), (o + 5, 123 - o), (123 - o, 123 - o)):
            gem = 5 if name == "heroic" else 6.5
            body.append(f'<path d="M{cx} {cy - gem} L{cx + gem} {cy} L{cx} {cy + gem} L{cx - gem} {cy} Z" '
                        f'fill="url(#gm)" stroke="{OUTLINE}" stroke-width="1.4" stroke-linejoin="round"/>')
    return svg(128, 128, defs, "".join(body))


def effect_frame(good):
    """64x64 effect border: buff = rounded square (green), debuff = cut corners (red), so shape also tells them apart."""
    hi, mid, lo = ("#b8f5d2", "#62d49a", "#1f6e47") if good else ("#ffb0a2", "#e8503f", "#7e1a12")
    defs = grad("ef", [(0, hi, None), (".4", mid, None), (1, lo, None)], 0, 0, ".3", 1)
    if good:
        outer = "M14 3 H50 A11 11 0 0 1 61 14 V50 A11 11 0 0 1 50 61 H14 A11 11 0 0 1 3 50 V14 A11 11 0 0 1 14 3 Z"
        inner = "M14 8 H50 A6 6 0 0 1 56 14 V50 A6 6 0 0 1 50 56 H14 A6 6 0 0 1 8 50 V14 A6 6 0 0 1 14 8 Z"
    else:
        outer = "M16 3 H48 L61 16 V48 L48 61 H16 L3 48 V16 Z"
        inner = "M18 8 H46 L56 18 V46 L46 56 H18 L8 46 V18 Z"
    body = (f'<path d="{outer} {inner}" fill-rule="evenodd" fill="url(#ef)" stroke="{OUTLINE}" stroke-width="1.8"'
            f' stroke-linejoin="round"/>')
    return svg(64, 64, defs, body)


def chevron():
    defs = BRASS_V
    body = (f'<path d="M10 5 L23 16 L10 27 L6 23 L14 16 L6 9 Z" fill="url(#brv)" stroke="{OUTLINE}" stroke-width="1.8"'
            f' stroke-linejoin="round"/>')
    return svg(32, 32, defs, body)


def slider_groove():
    """64x64 recessed track across the middle (9-slice horizontally: ends in the first / last 16 px)."""
    defs = grad("gr", [(0, "#05070d", None), (".5", "#111522", None), (1, "#2a3042", None)])
    body = (f'<rect x="3" y="23" width="58" height="18" rx="9" fill="url(#gr)" stroke="{OUTLINE}" stroke-width="2"/>'
            f'<rect x="5" y="39" width="54" height="2" rx="1" fill="#c99a4a" opacity=".45"/>')
    return svg(64, 64, defs, body)


def slider_knob():
    defs = (rgrad("kb", [(0, BRASS[0], None), (".55", BRASS[1], None), (1, BRASS[2], None)], cx=".38", cy=".32",
                  r=".7") + IRON_RIVET_DEFS)
    body = (f'<circle cx="32" cy="34" r="22" fill="#000" opacity=".5"/>'
            f'<circle cx="32" cy="32" r="22" fill="url(#kb)" stroke="{OUTLINE}" stroke-width="2.4"/>'
            f'<circle cx="32" cy="32" r="15" fill="none" stroke="{BRASS[2]}" stroke-width="1.5" opacity=".8"/>'
            + rivet(32, 32, 6, "irv"))
    return svg(64, 64, defs, body)


# ------------------------------------------------------------------------------------------------ hudfx

def clock_half():
    """128x128: the right half of a white disc (two of them, rotated, draw the cooldown dial)."""
    return svg(128, 128, "", '<path d="M64 0 A64 64 0 0 1 64 128 Z" fill="#ffffff"/>')


def rays():
    import math
    defs = rgrad("ry", [(0, "#ffffff", "1"), (".35", "#fff1c8", ".75"), (1, "#ffd08a", "0")])
    paths = []
    for i in range(16):
        a = math.radians(i * 22.5)
        wdt = math.radians(5.5 if i % 2 == 0 else 3)
        ln = 126 if i % 2 == 0 else 100
        p1 = (128 + ln * math.cos(a - wdt), 128 + ln * math.sin(a - wdt))
        p2 = (128 + ln * math.cos(a + wdt), 128 + ln * math.sin(a + wdt))
        paths.append(f"M128 128 L{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f} Z")
    body = (f'<path d="{" ".join(paths)}" fill="url(#ry)"/>'
            f'<circle cx="128" cy="128" r="40" fill="url(#ry)" opacity=".8"/>')
    return svg(256, 256, defs, body)


def edge_flash():
    """256x256: white light along the edges, clear centre (screen hit / heal flash, tinted in game)."""
    stops = [(0, "#ffffff", "1"), (".45", "#ffffff", ".35"), (1, "#ffffff", "0")]
    defs = (grad("et", stops) + grad("eb", stops, 0, 1, 0, 0) + grad("el", stops, 0, 0, 1, 0)
            + grad("er", stops, 1, 0, 0, 0))
    body = ('<rect width="256" height="72" fill="url(#et)"/><rect y="184" width="256" height="72" fill="url(#eb)"/>'
            '<rect width="72" height="256" fill="url(#el)"/><rect x="184" width="72" height="256" fill="url(#er)"/>')
    return svg(256, 256, defs, body)


def vignette():
    defs = rgrad("vg", [(0, "#000000", "0"), (".55", "#000000", "0"), (".8", "#000000", ".45"), (1, "#000000", ".85")],
                 r=".72")
    return svg(256, 256, defs, '<rect width="256" height="256" fill="url(#vg)"/>')


def lantern(f, idx):
    """128x128 lantern (death screen): f = flame strength 1 (lit), 0.5 (dying), 0 (out)."""
    a, s = 0.25 + 0.75 * f, 0.45 + 0.55 * f
    defs = (rgrad(f"fl{idx}", [(0, "#fff6d8", None), (".45", "#ffd08a", None), (1, "#e0761e", "0")], cy=".6")
            + grad(f"ir{idx}", [(0, "#1a2033", None), (".5", "#4a5570", None), (1, "#1a2033", None)], 0, 0, 1, 0)
            + grad(f"gl{idx}", [(0, "#ffb35c", f"{0.10 + 0.32 * f:.2f}"), (1, "#7a3a10", f"{0.05 + 0.2 * f:.2f}")])
            + rgrad(f"ha{idx}", [(0, "#ffc46a", f"{0.55 * f:.2f}"), (1, "#ffc46a", "0")]))
    flame = "" if f <= 0 else (
        f'<g transform="translate(38 64) scale({s:.2f})" opacity="{a:.2f}"><ellipse rx="16" ry="24" fill="url(#fl{idx})"/>'
        f'<path d="M0 -16 C7 -6 7 4 0 10 C-7 4 -7 -6 0 -16Z" fill="#fff4d6"/></g>')
    smoke = "" if f > 0 else (
        '<path d="M38 70 C34 62 42 58 38 50 C35 44 40 40 38 34" fill="none" stroke="#9aa3b8" stroke-width="2.5"'
        ' stroke-linecap="round" opacity=".6"/>')
    lamp = (f'<circle cx="38" cy="8" r="6" fill="none" stroke="url(#ir{idx})" stroke-width="3"/>'
            f'<path d="M22 22 L54 22 L60 30 L16 30 Z" fill="url(#ir{idx})" stroke="#05070d" stroke-width="1.5"/>'
            f'<rect x="34" y="13" width="8" height="10" fill="#2a3248"/>'
            f'<path d="M19 30 L57 30 L53 86 L23 86 Z" fill="url(#gl{idx})" stroke="#05070d" stroke-width="1.5"/>'
            f'{flame}{smoke}'
            f'<path d="M19 30 L23 86 M57 30 L53 86 M38 30 L38 86" stroke="url(#ir{idx})" stroke-width="3"/>'
            f'<path d="M14 86 L62 86 L58 96 L18 96 Z" fill="url(#ir{idx})" stroke="#05070d" stroke-width="1.5"/>'
            f'<rect x="24" y="96" width="28" height="6" rx="2" fill="#1a2033"/>')
    body = (f'<circle cx="64" cy="70" r="60" fill="url(#ha{idx})"/>'
            f'<g transform="translate(26.5 9) scale(1)">{lamp}</g>')
    return svg(128, 128, defs, body)


def plank_tile():
    """256x256 seamless dark oak planks (4 boards of 64 px, staggered joints): wooden window panels, Tile mode."""
    defs = (grain("pg", "0.004", "0.18", 5, 256, 256) + grain("pl", "0.006", "0.3", 41, 256, 256, "2.2 -1.15", True)
            + grad("pb", [(0, "#ffe7c0", ".14"), (".18", "#ffe7c0", "0"), (".7", "#000", "0"), (1, "#000", ".45")])
            + IRON_RIVET_DEFS)
    b = [f'<rect width="256" height="256" fill="{WOOD[1]}"/>',
         '<rect width="256" height="256" filter="url(#pg)" opacity=".6"/>',
         '<rect width="256" height="256" filter="url(#pl)" opacity=".35"/>']
    joints = (96, 224, 32, 160)
    for i in range(4):
        y = i * 64
        b.append(f'<rect y="{y}" width="256" height="64" fill="url(#pb)"/>')
        b.append(f'<rect y="{y + 62}" width="256" height="2" fill="#0a0502" opacity=".9"/>')
        jx = joints[i]
        b.append(f'<rect x="{jx}" y="{y}" width="2" height="62" fill="#0a0502" opacity=".85"/>')
        b.append(rivet(jx - 7, y + 14, 2.2, "irv") + rivet(jx - 7, y + 48, 2.2, "irv")
                 + rivet(jx + 9, y + 14, 2.2, "irv") + rivet(jx + 9, y + 48, 2.2, "irv"))
    return svg(256, 256, defs, "".join(b))


# ------------------------------------------------------------------------------------------------ layout

def icon_names():
    return sorted(os.path.splitext(n)[0] for n in os.listdir(ICON_DIR) if n.endswith(".svg"))


# The uploaded icon sheets (Data/UiArtSheets has their ids): ui_hudicons_01.png is the F0c layout (commit d92618b, 50
# older drawings) and ui_hudicons_02.png the wave 4 tail. They are never redrawn: their cells keep these places and
# every other icon goes on the next sheets (ui_hudicons_03.png ...), alphabetically. None = a cell that stays in the
# picture but has no key (the F0c gear "menu" and the older st_* / target, whose keys live on sheet 2).
UPLOADED_ICONS = {
    1: ["arena", "attack", "auto", "character", "chat", "drawer", "friends", "guild", "inventory", "it_armor", "it_bow",
        "it_helmet", "it_potion_hp", "it_potion_mp", "it_ring", "it_staff", "it_sword", "jump", "login", "lure", "mail",
        "map", None, "more", "mount", "party", "premium", "pvp", "quests", "rankings", "season", "settings",
        "sk_arrow", "sk_curse", "sk_fire", "sk_heal", "sk_ice", "sk_lightning", "sk_poison", "sk_shield", "sk_slash",
        "sk_whirl", "skills", "sprint", None, None, None, None, None, None],
    2: ["st_info", "st_locked", "st_new", "st_wait", "st_warn", "target", "vip", "walk", "wardrobe", "whatsnew"],
    # 3: waiting for the owner's upload (R02 ikony), fixed like an uploaded sheet: new icons (R02b emoji -> ikony,
    # 2026-12-16) go on ui_hudicons_04.png and later, so this picture never changes under the owner's hands
    3: ["achievements", "auto_potion", "bloodmoon", "crest_animal", "crest_beast", "crest_dragon", "crest_elemental",
        "crest_humanoid", "crest_undead", "emotes", "guide", "hunt", "layout", "md_arena", "md_boss", "md_event",
        "md_moon", "md_quests", "md_timers", "md_tourney", "menu"],
    # 4: uploaded (R02b emoji -> ikony); the icons of 2026-12-24 go on ui_hudicons_05.png
    4: ["book", "calendar", "crown", "cue_run", "cue_together", "dice", "fishing", "freeze", "gift", "medal_1",
        "medal_2", "medal_3", "notice", "rest", "scroll", "search", "streak", "surrender", "title", "trash"],
}


def icon_sheets(names, keep_uploaded):
    """{sheet: [(name or None, place)]}: alphabetical 64 a sheet, or with keep_uploaded the uploaded places first."""
    per = GRID * GRID
    if not keep_uploaded:
        return {k // per + 1: [(n, i) for i, n in enumerate(names[k:k + per])] for k in range(0, len(names), per)}
    sheets = {s: [(n, i) for i, n in enumerate(ns)] for s, ns in UPLOADED_ICONS.items()}
    placed = {n for ns in UPLOADED_ICONS.values() for n in ns if n}
    missing = sorted(placed - set(names))
    if missing:
        raise SystemExit(f"uploaded icons without an SVG: {missing}")
    rest = [n for n in names if n not in placed]
    first = max(UPLOADED_ICONS) + 1
    for k in range(0, len(rest), per):
        sheets[first + k // per] = [(n, i) for i, n in enumerate(rest[k:k + per])]
    return sheets


# key (without the atlas folder), x, y, w, h, svg, slice (SliceCenter in region pixels: x0, y0, x1, y1) or None
def frames_layout():
    out = [
        ("window", 0, 0, 256, 256, window_frame(), (72, 72, 184, 184)),
        ("ribbon", 0, 264, 256, 64, ribbon(), (44, 16, 212, 48)),
        ("wedge", 0, 336, 256, 64, wedge(), (28, 20, 184, 44)),
        ("corner", 264, 0, 64, 64, corner_fitting(), None),
        ("chevron", 336, 0, 32, 32, chevron(), None),
        ("plate", 264, 72, 96, 96, iron_plate(), (24, 24, 72, 72)),
        ("medallion", 376, 0, 128, 128, medallion_ring(), None),
        ("slider_groove", 512, 0, 64, 64, slider_groove(), (16, 0, 48, 64)),
        ("slider_knob", 584, 0, 64, 64, slider_knob(), None),
        ("buff", 656, 0, 64, 64, effect_frame(True), None),
        ("debuff", 728, 0, 64, 64, effect_frame(False), None),
    ]
    for i, name in enumerate(RARITY):
        out.append((f"rarity_{name}", i * 136, 408, 128, 128, rarity_frame(name), None))
    return out


def fx_layout():
    out = [
        ("clock_half", 0, 0, 128, 128, clock_half(), None),
        ("rays", 136, 0, 256, 256, rays(), None),
        ("edge_flash", 400, 0, 256, 256, edge_flash(), (96, 96, 160, 160)),
        ("vignette", 664, 0, 256, 256, vignette(), None),
        ("plank", 0, 400, 256, 256, plank_tile(), None),
    ]
    for i, (name, f) in enumerate((("lit", 1.0), ("dim", 0.5), ("out", 0.0))):
        out.append((f"lantern_{name}", i * 136, 264, 128, 128, lantern(f, i), None))
    return out


def page(items):
    parts = ['<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;padding:0;'
             'background:transparent;overflow:hidden;width:1024px;height:1024px}'
             '.r{position:absolute;display:block}</style></head><body>']
    for _, x, y, w, h, content, _ in items:
        if content.startswith("file:"):
            parts.append(f'<img class="r" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px" src="{content[5:]}">')
        else:
            # each SVG as its own image document, so gradient ids of different regions never clash
            data = base64.b64encode(content.encode()).decode()
            parts.append(f'<img class="r" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px" '
                         f'src="data:image/svg+xml;base64,{data}">')
    parts.append("</body></html>")
    return "".join(parts)


def overlaps(items):
    for i, a in enumerate(items):
        if a[1] + a[3] > SIDE or a[2] + a[4] > SIDE:
            raise SystemExit(f"{a[0]}: outside the sheet")
        for b in items[i + 1:]:
            if a[1] < b[1] + b[3] and b[1] < a[1] + a[3] and a[2] < b[2] + b[4] and b[2] < a[2] + a[4]:
                raise SystemExit(f"{a[0]} overlaps {b[0]}")


def sha(path):
    return hashlib.sha1(open(path, "rb").read()).hexdigest()[:12]


def main():
    ap = argparse.ArgumentParser(description="HUD R02 atlases (F0c)")
    ap.add_argument("--out", default=os.path.join(ROOT, "art", "zespol", "hud", "_wgranie", "R02"))
    ap.add_argument("--no-render", action="store_true", help="only the pages and the manifest")
    ap.add_argument("--keep-uploaded", action="store_true",
                    help="keep the uploaded sheets (UPLOADED_ICONS, frames, fx, loading) as they are in --out, render "
                         "only the new icon sheets")
    a = ap.parse_args()
    os.makedirs(PAGES, exist_ok=True)
    os.makedirs(os.path.join(a.out, "single"), exist_ok=True)
    names = icon_names()
    # R02 ikony (wave 4): more than 64 icons go on further sheets ui_hudicons_02.png ... (import_ui.py: cell index
    # (sheet - 1) * 64 + place, Data/UiArt ICONS s = sheet)
    sheets = {}
    kept = set()
    for n, part in icon_sheets(names, a.keep_uploaded).items():
        if a.keep_uploaded and n in UPLOADED_ICONS:
            kept.add(f"ui_hudicons_{n:02d}.png")
        sheets[("hudicons", n)] = [
            (k, (i % GRID) * CELL, (i // GRID) * CELL, CELL, CELL,
             "file:" + os.path.relpath(os.path.join(ICON_DIR, k + ".svg"), PAGES).replace(os.sep, "/"), None)
            for k, i in part if k]
    if a.keep_uploaded:
        kept |= {"ui_hudframes_01.png", "ui_hudfx_01.png"}
    sheets[("hudframes", 1)] = frames_layout()
    sheets[("hudfx", 1)] = fx_layout()
    manifest = {"_": "HUD R02 F0c: tools/icons/build_hud_r02.py; import: tools/icons/import_ui.py --hud <this file>",
                "cell": CELL, "sheets": {}, "regions": {}, "singles": {}}
    for (atlas, n), items in sheets.items():
        overlaps(items)
        html = os.path.join(PAGES, f"{atlas}.html" if n == 1 else f"{atlas}_{n:02d}.html")
        with open(html, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(page(items))
        file = f"ui_{atlas}_{n:02d}.png"
        png = os.path.join(a.out, file)
        if file in kept and not os.path.exists(png):
            raise SystemExit(f"{file}: --keep-uploaded, but the uploaded picture is not in {a.out}")
        if not a.no_render and file not in kept:
            subprocess.run(["bash", RENDER, html, png, str(SIDE), str(SIDE)], check=True, stdout=subprocess.DEVNULL)
            img = Image.open(png).convert("RGBA")
            if img.size != (SIDE, SIDE):
                raise SystemExit(f"{file}: {img.size}")
            img.save(png, optimize=True)
        manifest["sheets"][file] = {"atlas": atlas, "hash": sha(png) if os.path.exists(png) else ""}
        for key, x, y, w, h, _, sl in items:
            entry = {"file": file, "x": x, "y": y, "w": w, "h": h}
            if sl:
                entry["slice"] = list(sl)
            manifest["regions"][f"{atlas}/{key}"] = entry
    jpg = os.path.join(a.out, "single", "loading__brama.jpg")
    if not a.no_render and not a.keep_uploaded:
        img = ImageOps.fit(Image.open(BRAMA).convert("RGB"), LOADING_SIZE, Image.LANCZOS)
        img.save(jpg, quality=88, optimize=True, progressive=False)
    manifest["singles"]["loading/brama"] = {"file": "loading__brama.jpg", "w": LOADING_SIZE[0], "h": LOADING_SIZE[1],
                                            "hash": sha(jpg) if os.path.exists(jpg) else ""}
    with open(os.path.join(a.out, "hud_r02.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(manifest, fh, indent=1, sort_keys=True)
        fh.write("\n")
    print(f"{len(names)} icons, {len(manifest['regions'])} regions -> {os.path.relpath(a.out, ROOT)}")


if __name__ == "__main__":
    sys.exit(main())
