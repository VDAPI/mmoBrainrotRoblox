"""Draws views of the painted map with the game's marks on it (marks.luau), for a look before anything is built.

  python tools/worldmap/preview.py <painting.png> <marks.json> <out prefix> [west north width]
"""
import json
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
from paint import FRAME  # noqa: E402

K = 2  # drawn at twice the size
FONTS = "art/zespol/hud/_kit/fonts/"
ART = json.load(open("/tmp/wm/uiart.json")) if os.path.exists("/tmp/wm/uiart.json") else {}
BAND = {"grey": "#9A978F", "green": "#86DB74", "white": "#F4EBD2", "yellow": "#F2C24E", "red": "#EE6A55"}
INK, PAPER = (30, 22, 16), (250, 240, 214)


def font(size, heavy=True, cache={}):
    key = (size, heavy)
    if key not in cache:
        cache[key] = ImageFont.truetype("/tmp/wm/merri900.ttf" if heavy else "/tmp/wm/merri700.ttf", round(size * K))
    return cache[key]


def hexa(h, a=255):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) + (a,)


def text(d, x, y, words, size, colour, heavy=True, stroke=2.2, spacing=0):
    f = font(size, heavy)
    if spacing:
        total = sum(f.getlength(c) for c in words) + spacing * K * (len(words) - 1)
        cx = x * K - total / 2
        for c in words:
            d.text((cx, y * K), c, font=f, fill=colour, anchor="lm", stroke_width=round(stroke * K), stroke_fill=INK + (235,))
            cx += f.getlength(c) + spacing * K
        return
    d.text((x * K, y * K), words, font=f, fill=colour, anchor="mm", stroke_width=round(stroke * K), stroke_fill=INK + (235,))


def picture(key, size, colour, cache={}):
    e = ART.get(key)
    if not e:
        return None
    path = "art/ui/ui_%s_%02d.png" % (e["atlas"], e["s"])
    if path not in cache:
        cache[path] = Image.open(path).convert("RGBA")
    a = cache[path].crop((e["x"], e["y"], e["x"] + 128, e["y"] + 128)).resize((round(size * K),) * 2, Image.LANCZOS)
    if e["atlas"] == "map":  # white silhouettes take the colour
        flat = Image.new("RGBA", a.size, colour)
        flat.putalpha(a.getchannel("A"))
        return flat
    return a


def plate(im, d, x, y, size, shape, colour, art, badge=0, ground=(26, 19, 14, 255), star=False):
    r = size / 2 * K
    x, y = x * K, y * K
    ring = hexa(colour)
    box = lambda q: (x - q, y - q, x + q, y + q)
    shade = (0, 0, 0, 90)
    if shape == "diamond":
        q = r * 1.16
        pts = lambda t, o=0: [(x, y - t + o), (x + t, y + o), (x, y + t + o), (x - t, y + o)]
        d.polygon(pts(q + 3, 4), fill=shade)
        d.polygon(pts(q + 1), fill=ring)
        d.polygon(pts(q - 2.4 * K), fill=ground)
    elif shape == "square":
        d.rounded_rectangle((x - r, y - r + 5, x + r, y + r + 5), 7 * K, fill=shade)
        d.rounded_rectangle(box(r), 7 * K, fill=ring)
        d.rounded_rectangle(box(r - 2 * K), 5.5 * K, fill=ground)
    else:
        d.ellipse((x - r, y - r + 5, x + r, y + r + 5), fill=shade)
        d.ellipse(box(r), fill=ring)
        d.ellipse(box(r - 2 * K), fill=ground)
    a = picture(art, size * 0.66, ring)
    if a:
        im.alpha_composite(a, (round(x - a.width / 2), round(y - a.height / 2)))
    if star:
        bx, by = x + r * 0.95, y - r * 0.95
        d.ellipse((bx - 8 * K, by - 8 * K, bx + 8 * K, by + 8 * K), fill=hexa("#F2E28A"), outline=INK + (255,), width=K)
        p = [(bx + q * K * np.sin(a), by - q * K * np.cos(a)) for a, q in ((k * np.pi / 5, 6 if k % 2 == 0 else 2.6) for k in range(10))]
        d.polygon(p, fill=INK + (255,))
    if badge:
        bx, by = x + r * 0.85, y - r * 0.85
        d.ellipse((bx - 8 * K, by - 8 * K, bx + 8 * K, by + 8 * K), fill=hexa("#F2E28A"), outline=INK + (255,), width=K)
        d.text((bx, by), str(badge + 1), font=font(10), fill=INK + (255,), anchor="mm")


def view(painting, scale_img, result, extra):
    v = result["view"]
    W, H, s = round(v["w"]), round(v["h"]), v["scale"]
    M = np.float32([[s * K * scale_img, 0, (FRAME[0] - v["x"]) * s * K + W * K / 2],
                    [0, s * K * scale_img, (FRAME[1] - v["z"]) * s * K + H * K / 2]])
    src = painting
    shrink = 1 / (s * K * scale_img)
    if shrink > 1.3:  # a clean small picture
        q = 1 / shrink
        src = cv2.resize(painting, None, fx=q, fy=q, interpolation=cv2.INTER_AREA)
        M = np.float32([[1, 0, M[0, 2]], [0, 1, M[1, 2]]])
    bg = cv2.warpAffine(src, M, (W * K, H * K), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(0x3F, 0x39, 0x22))
    im = Image.fromarray(cv2.cvtColor(bg, cv2.COLOR_BGR2RGB)).convert("RGBA")
    at = lambda x, z: ((x - v["x"]) * s + W / 2, (z - v["z"]) * s + H / 2)
    # the hunting grounds' ground
    if result["tier"] >= 2:
        veil = Image.new("RGBA", im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(veil)
        for m in result["shown"]:
            if m["kind"] == "area" and m.get("good"):  # only the grounds made for the character are tinted
                x0, y0 = at(m["rect"][0], m["rect"][1])
                x1, y1 = at(m["rect"][2], m["rect"][3])
                i = 5
                c = BAND[m["band"]]
                # a soft uneven stain of the level's colour, no frame
                w, h = int((x1 - x0) * K / 4), int((y1 - y0) * K / 4)
                gy, gx = np.mgrid[0:h, 0:w].astype(np.float32)
                g = np.random.default_rng(sum(map(ord, m["key"]))).random((7, 7), np.float32)
                g = cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC) - 0.5
                q = (np.abs(gx / w * 2 - 1) ** 3 + np.abs(gy / h * 2 - 1) ** 3) ** (1 / 3)
                rest = np.clip((0.96 - q) / 0.2, 0, 1)  # nothing is left at the box's edge
                q = q + g * 0.4
                a = np.clip((0.95 - q) / 0.45, 0, 1) * rest
                edge = np.exp(-((q - 0.80) / 0.055) ** 2) if m.get("good") else 0
                a = np.clip(a * (50 if m.get("good") else 34) + edge * rest * 22, 0, 255).astype(np.uint8)
                a = Image.fromarray(a).resize((w * 4, h * 4), Image.BICUBIC)
                stain = Image.new("RGBA", a.size, hexa(c))
                stain.putalpha(a)
                veil.alpha_composite(stain, (max(round(x0 * K), 0), max(round(y0 * K), 0)),
                                     (max(-round(x0 * K), 0), max(-round(y0 * K), 0)))
        im.alpha_composite(veil)
    d = ImageDraw.Draw(im)
    for route in extra.get("route", []):
        pts = [at(*p) for p in route]
        far = np.concatenate([[0], np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])])])
        if len(pts) > 1:
            for t in np.arange(16, far[-1] - 14, 12):
                x, y = np.interp(t, far, [p[0] for p in pts]), np.interp(t, far, [p[1] for p in pts])
                d.ellipse(((x - 3.4) * K, (y - 3.4) * K, (x + 3.4) * K, (y + 3.4) * K), fill=INK + (220,))
                d.ellipse(((x - 2.2) * K, (y - 2.2) * K, (x + 2.2) * K, (y + 2.2) * K), fill=hexa("#FFD45A"))
    for m in reversed(result["shown"]):
        if m.get("icon"):
            colour = BAND[m["band"]] if m["kind"] == "area" and m.get("band") and not m.get("party") else (m.get("color") or "#F2E8C9")
            ground = (26, 19, 14, 255)
            if m["kind"] == "npc" and colour != "#FFC83D":
                colour = "#F2E8C9"
            if m["kind"] in ("boss", "worldboss"):  # a boss: cream on crimson; the level's colour is only its number's
                colour, ground = "#F6E3B4", (122, 28, 24, 255)
            if m["kind"] == "city":
                colour = "#FFD98A"
            plate(im, d, m["x"], m["y"], m["icon"], m.get("shape") or "round", colour, m.get("art"), m["more"] if m["kind"] == "npc" else 0, ground, bool(m.get("good")))
    for m in result["shown"]:
        l = m.get("label")
        if not l:
            continue
        kind, name, size = m["kind"], m["name"], l["size"]
        colour = {"land": hexa("#FFF1CF"), "sub": hexa("#F3E3B8"), "city": hexa("#FFE3A0")}.get(kind, hexa("#FBF1DA"))
        y = l["y"]
        sub = l.get("sub")
        if sub:
            ss = max(13, int(size * 0.66))
            y = l["y"] - ss * 0.55 - 2
            text(d, l["x"], l["y"] + size * 0.55 + 2, sub, ss, hexa({"grey": "#C2BCB0"}.get(m["band"], BAND[m["band"]])) if m.get("band") else colour, True, 1.8)
        text(d, l["x"], y, name, size, colour, kind != "sub", 2.6 if kind in ("land", "city") else 1.9)
    if "you" in extra:
        x, y = at(*extra["you"])
        p = [(0, -13), (9, 10), (0, 5), (-9, 10)]
        d.polygon([((x + a * 1.35) * K, (y + b * 1.35) * K) for a, b in p], fill=INK + (255,))
        d.polygon([((x + a) * K, (y + b) * K) for a, b in p], fill=(255, 255, 255, 255))
    if "quest" in extra:
        x, y = at(*extra["quest"])
        x, y = min(max(x, 24), W - 24), min(max(y, 28), H - 24)  # past the view: held at its edge
        plate(im, d, x, y - 4, 34, "round", "#FFC83D", "mapa/map_quest")
    return im.convert("RGB")


if __name__ == "__main__":
    painting = cv2.imread(sys.argv[1])
    if len(sys.argv) > 6:  # a part of the world: its west, north and width
        FRAME = [float(v) for v in sys.argv[4:7]]
    scale_img = FRAME[2] / painting.shape[1]
    for i, result in enumerate(json.load(open(sys.argv[2]))):
        view(painting, scale_img, result, result["view"].get("extra", {})).save("%s%d.png" % (sys.argv[3], i + 1))
