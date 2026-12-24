"""Wspolne pedzle 2D (numpy + Pillow + cairosvg) dla ikon efektow i kosmetykow Vaelthorn: maski z symboli
game-icons.net (CC BY 3.0), faktura, wypukly metal, smugi energii, plomienie, iskry, poswiata. Deterministyczne (seed)."""
import io
import math
import os
import re

import cairosvg
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

S = 512
GI = os.environ.get("GAMEICONS", "/tmp/gameicons")
YY, XX = np.mgrid[0:S, 0:S].astype(np.float32)


def rgb(h):
    if not isinstance(h, str):
        return np.asarray(h, np.float32)
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)


def blur(a, s):
    if a.ndim == 3:
        return ndi.gaussian_filter(a, (s, s, 0))
    return ndi.gaussian_filter(a, s)


def smooth(a, lo, hi):
    t = np.clip((a - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


# ---- maski
def svg_mask(svg):
    png = cairosvg.svg2png(bytestring=svg.encode(), output_width=S * 2, output_height=S * 2)
    im = Image.open(io.BytesIO(png)).convert("RGBA").getchannel("A").resize((S, S), Image.Resampling.LANCZOS)
    return np.asarray(im, np.float32) / 255


def path_mask(d, extra=""):
    return svg_mask(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><g fill="#fff" {extra}>{d}</g></svg>')


def sym(name, cx=256, cy=256, size=400, rot=0, flip=False, squash=1.0):
    """Symbol game-icons jako maska: srodek, bok w px, obrot w stopniach."""
    s = open(os.path.join(GI, name + ".svg"), encoding="utf-8").read()
    ds = re.findall(r'<path[^>]*\sd="([^"]+)"', s) + re.findall(r'<path d="([^"]+)"', s)
    ds = [d for d in dict.fromkeys(ds) if d.replace(" ", "") != "M00h512v512H0z"]
    k = size / 512
    body = "".join(f'<path d="{d}"/>' for d in ds)
    return svg_mask(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512"><g fill="#fff" transform="translate({cx} {cy}) '
                    f'rotate({rot}) scale({-k if flip else k} {k * squash}) translate(-256 -256)">{body}</g></svg>')


def draw_mask(fn, k=3):
    im = Image.new("L", (S * k, S * k), 0)
    fn(ImageDraw.Draw(im), k)
    return np.asarray(im.resize((S, S), Image.Resampling.LANCZOS), np.float32) / 255


def disc(cx, cy, r, soft=1.0):
    return np.clip((r - np.hypot(XX - cx, YY - cy)) / soft + 0.5, 0, 1)


def ring(cx, cy, r, w, soft=1.0):
    return np.clip((w / 2 - np.abs(np.hypot(XX - cx, YY - cy) - r)) / soft + 0.5, 0, 1)


# ---- szum
_noise = {}


def fbm(seed, cell=64, octaves=4, sx=1.0, sy=1.0):
    """Szum 0..1, `cell` px na najwiekszy klebek; sx/sy rozciagaja."""
    key = (seed, cell, octaves, sx, sy)
    if key in _noise:
        return _noise[key]
    rng = np.random.default_rng(seed)
    out, amp, tot = np.zeros((S, S), np.float32), 1.0, 0.0
    for _ in range(octaves):
        cw, ch = max(2.0, cell * sx), max(2.0, cell * sy)
        gw, gh = int(S / cw) + 4, int(S / ch) + 4
        g = rng.random((gh, gw)).astype(np.float32)
        out += amp * ndi.map_coordinates(g, [YY / ch + 1.3, XX / cw + 1.3], order=3, mode="reflect")
        tot += amp
        amp *= 0.52
        cell /= 2
    out /= tot
    lo, hi = np.percentile(out, (1, 99))
    out = np.clip((out - lo) / (hi - lo), 0, 1)
    _noise[key] = out
    return out


def warp(a, dx, dy):
    if a.ndim == 3:
        return np.stack([warp(a[..., i], dx, dy) for i in range(3)], -1)
    return ndi.map_coordinates(a, [YY + dy, XX + dx], order=1, mode="nearest")


def ridges(seed, cell=90, power=7, amount=60, sx=1.0, sy=1.0):
    """Cienkie, wijace sie wlokna energii (grzbiety zakrzywionego szumu)."""
    n = fbm(seed, cell, 3, sx, sy)
    n = warp(n, (fbm(seed + 1, cell * 1.3, 3) - 0.5) * amount * 2, (fbm(seed + 2, cell * 1.3, 3) - 0.5) * amount * 2)
    return np.clip(1 - np.abs(n - 0.5) * 2.4, 0, 1) ** power


# ---- material
def ramp(v, stops):
    xs = [s[0] for s in stops]
    cs = np.stack([rgb(s[1]) for s in stops])
    return np.stack([np.interp(v, xs, cs[:, i]) for i in range(3)], -1).astype(np.float32)


def metal_stops(c, light="#fff4dc"):
    """Rampa malowanego metalu z jednej barwy: gleboki cien, barwa, polysk."""
    c = rgb(c)
    return [(0, c * 0.05), (0.28, c * 0.28), (0.52, c * 0.72), (0.72, np.clip(c * 1.12, 0, 1)),
            (0.87, c * 0.45 + rgb(light) * 0.55), (1, rgb(light))]


def paint(mask, stops, depth=16, seed=1, rough=0.35, light=(-0.55, -0.75), spec=0.9, bump=None, wear=0.5, contrast=1.0):
    """Wypukly, malowany ksztalt: wysokosc z odleglosci od krawedzi, swiatlo z lewej gory, rysy i plamy."""
    d = ndi.distance_transform_edt(mask > 0.5).astype(np.float32)
    t = np.clip(d / depth, 0, 1)
    h = np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1)) * depth
    h = blur(h, max(0.8, depth * 0.07))
    # wgniecenia mlotkiem: plaskie, szerokie; drobna kasza tylko sladowa (inaczej wszystko wyglada jak skala)
    h += (blur(fbm(seed, 42, 2), 3) - 0.5) * min(depth, 24) * 0.42 * rough + (fbm(seed + 5, 9, 2) - 0.5) * 0.45 * rough
    if bump is not None:
        h = h + bump
    gy, gx = np.gradient(h)
    n = np.stack([-gx, -gy, np.full_like(gx, 0.72)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    lz = 0.6
    l = np.array([light[0], light[1], lz], np.float32)
    l /= np.linalg.norm(l)
    dif = np.clip((n * l).sum(-1), 0, 1)
    hv = l + np.array([0, 0, 1])
    hv /= np.linalg.norm(hv)
    sp = np.clip((n * hv).sum(-1), 0, 1) ** 22
    ao = 0.45 + 0.55 * np.clip(d / (depth * 0.55), 0, 1)
    v = (0.10 + 0.72 * dif) * ao + spec * 0.42 * sp
    v += (fbm(seed + 9, 60, 4) - 0.5) * 0.24 * wear
    # pociagniecia pedzla po skosie
    br = warp(fbm(seed + 21, 26, 4, 0.22, 2.6), (YY - 256) * 0.55, np.zeros((S, S), np.float32))
    v += (br - 0.5) * 0.20 * wear
    v += (0.5 - (XX * 0.35 + YY * 0.65) / S) * 0.22
    v -= smooth(fbm(seed + 13, 60, 3, 0.25, 1.6), 0.72, 0.95) * 0.14 * wear
    v = np.clip((v - 0.45) * contrast + 0.45, 0, 1)
    return ramp(v, stops)


# ---- plotno
class Plotno:
    def __init__(self, base="#05060a", tint=None, amount=0.35, seed=3, centre=(256, 256), radius=330):
        r = np.hypot(XX - centre[0], YY - centre[1]) / radius
        v = np.clip(1 - r, 0, 1) ** 1.3
        self.c = np.broadcast_to(rgb(base), (S, S, 3)).astype(np.float32).copy()
        if tint is not None:
            cloud = 0.25 + 1.0 * fbm(seed, 170, 5) ** 1.6
            self.c += rgb(tint) * (v * cloud * amount * 0.42)[..., None]

    def add(self, col, a):
        self.c += (rgb(col) if not isinstance(col, np.ndarray) or col.ndim == 1 else col) * a[..., None]

    def over(self, col, a, k=1.0):
        a = np.clip(a * k, 0, 1)[..., None]
        col = rgb(col) if not isinstance(col, np.ndarray) or col.ndim == 1 else col
        self.c = self.c * (1 - a) + col * a

    def shadow(self, mask, dx=5, dy=9, s=9, k=0.8):
        self.c *= (1 - k * ndi.shift(blur(mask, s), (dy, dx), order=1))[..., None]

    def lay(self, mask, stops, outline=3.0, rim=None, rim_k=0.8, rim_dir=(0.6, 0.6), shade=0.8, **kw):
        """Cien, ciemny kontur, malowany material i kolorowe swiatlo krawedzi."""
        self.shadow(mask, k=shade)
        if outline:
            self.over("#040305", np.clip(blur(mask, outline * 0.5) * 3.2, 0, 1), 0.9)
        self.over(paint(mask, stops, **kw), mask)
        if rim is not None:
            inner = ndi.shift(blur(mask, 2.2), (-rim_dir[1] * 6, -rim_dir[0] * 6), order=1, mode="nearest")
            self.add(rim, np.clip(mask - inner, 0, 1) ** 1.4 * mask * rim_k * 0.8)

    def glow(self, mask, col, r=(5, 16, 44), k=(0.7, 0.6, 0.5), hide=0.0):
        g = sum(blur(mask, a) * b * (1.0 if a < 9 else 0.62) for a, b in zip(r, k))
        self.add(col, g * (1 - hide * mask))

    def wisps(self, mask, col, seed=1, reach=70, k=1.0, cell=80, power=8, hot=None, hide=1.0, amount=60, smoke=0.5):
        """Dym i wlokna energii trzymajace sie ksztaltu."""
        d = ndi.distance_transform_edt(mask < 0.5).astype(np.float32)
        d = d + (fbm(seed + 40, 90, 3) - 0.5) * reach * 1.1
        fall = np.exp(-np.clip(d, 0, None) / (reach * 0.36))
        gate = smooth(fbm(seed + 41, 120, 3), 0.2, 0.75)
        r = ridges(seed, cell, power, amount) + 0.6 * ridges(seed + 7, cell * 0.55, power * 1.3, amount * 0.7)
        soft = blur(r, 5)
        sm = warp(fbm(seed + 50, 110, 5), (fbm(seed + 51, 70, 3) - 0.5) * 120, (fbm(seed + 52, 70, 3) - 0.5) * 120) ** 2.2
        h = 1 - hide * mask
        self.add(col, (sm * smoke * 0.55 + soft * 0.5) * fall * h * k)
        self.add(hot if hot is not None else rgb(col) * 0.5 + 0.5, r * fall * gate * h * k * 0.95)

    def flames(self, src, stops, seed=1, height=130, k=1.0, turb=26, hide=None):
        """Plomienie: zrodlo ciagniete w gore przez zawirowany szum, barwa z temperatury."""
        n = 44
        step = height / n
        acc = np.zeros((S, S), np.float32)
        cur = blur(src, 2.0)
        nx = (fbm(seed, 46, 3, 1, 1.5) - 0.5)
        cut = fbm(seed + 3, 34, 3, 0.7, 1.9)
        for i in range(n):
            t = i / n
            cur = warp(cur, nx * turb * 0.24 * (0.4 + t), np.full((S, S), step, np.float32))
            cur = np.clip(cur * 1.0 - 0.046 * cut * (0.35 + 1.8 * t), 0, 1)
            acc = np.maximum(acc, cur * (1 - t) ** 0.65)
        acc *= 0.62 + 0.5 * fbm(seed + 8, 22, 3, 0.7, 1.7)
        col = ramp(np.clip(acc, 0, 1), stops)
        a = smooth(acc, 0.05, 0.42) * k
        if hide is not None:
            a = a * (1 - hide)
        self.c = self.c * (1 - 0.75 * np.clip(a, 0, 1)[..., None]) + col * a[..., None]
        self.add(rgb(stops[-2][1]), blur(acc, 20) * 0.35 * k)

    def sparks(self, col, n=40, seed=1, cx=256, cy=256, r=(120, 250), size=(1.2, 3.2), streak=0.0, up=False, k=1.0, hot="#ffffff"):
        rng = np.random.default_rng(seed)
        a = np.zeros((S, S), np.float32)
        for _ in range(n):
            t = rng.uniform(0, math.tau)
            q = rng.uniform(*r)
            x, y = cx + math.cos(t) * q, cy + math.sin(t) * q
            s = rng.uniform(*size)
            L = streak * rng.uniform(0.4, 1)
            ang = -math.pi / 2 + rng.uniform(-0.5, 0.5) if up else t
            x0, x1 = int(max(0, x - L - 9)), int(min(S, x + L + 10))
            y0, y1 = int(max(0, y - L - 9)), int(min(S, y + L + 10))
            if x1 <= x0 or y1 <= y0:
                continue
            dx, dy = XX[y0:y1, x0:x1] - x, YY[y0:y1, x0:x1] - y
            u = dx * math.cos(ang) + dy * math.sin(ang)
            w = -dx * math.sin(ang) + dy * math.cos(ang)
            u = np.clip(np.abs(u) - L, 0, None)
            a[y0:y1, x0:x1] += np.exp(-(u * u + w * w) / (s * s)) * rng.uniform(0.4, 1)
        self.add(hot, np.clip(a, 0, 1) * 0.8 * k)
        self.add(col, (a * 0.8 + blur(a, 4) * 2.2) * k)

    def rays(self, col, cx=256, cy=256, n=14, seed=1, r0=40, r1=260, k=0.4):
        th = np.arctan2(YY - cy, XX - cx)
        rr = np.hypot(XX - cx, YY - cy)
        rng = np.random.default_rng(seed)
        a = np.zeros((S, S), np.float32)
        for i in range(n):
            t = math.tau * (i + rng.uniform(-0.3, 0.3)) / n
            dt = np.abs((th - t + math.pi) % math.tau - math.pi)
            a += np.exp(-(dt / rng.uniform(0.015, 0.06)) ** 2) * rng.uniform(0.4, 1)
        self.add(col, a * smooth(rr, r0 * 0.6, r0 * 1.4) * np.clip(1 - rr / r1, 0, 1) ** 1.2 * k)

    def star(self, x, y, r, col, k=1.0, w=2.0, rot=0.0):
        dx, dy = XX - x, YY - y
        c, s = math.cos(rot), math.sin(rot)
        u, v = np.abs(dx * c + dy * s), np.abs(-dx * s + dy * c)
        arm = np.exp(-v / (w * np.clip(1 - u / r, 0.02, 1))) * np.clip(1 - u / r, 0, 1) + \
            np.exp(-u / (w * np.clip(1 - v / r, 0.02, 1))) * np.clip(1 - v / r, 0, 1)
        core = np.exp(-(dx * dx + dy * dy) / (r * 0.13) ** 2)
        self.add("#ffffff", (arm * 0.7 + core) * k)
        self.add(col, (arm + np.exp(-np.hypot(dx, dy) / (r * 0.28)) * 0.8) * k)

    def image(self, bloom=0.35, expo=1.15, vig=0.45, grain=0.02, sharpen=0.6, crush=0.42, sat=1.22):
        c = np.clip(self.c, 0, 6)
        hi = np.clip(c - 0.6, 0, 2.5)
        c = c + bloom * (blur(hi, 6) * 0.6 + blur(hi, 22) * 0.6)
        c = 1 - np.exp(-c * expo * 1.25)
        c = c / (1 - math.exp(-1.25 * 1.25))
        # krzywa: gleboka czern w tle, nasycone swiatla
        lum = np.maximum(c.max(-1), 1e-4)
        c = c * (np.clip((lum - 0.035) / 0.965, 0, 1) ** (1 + crush) / lum)[..., None]
        g = (c @ np.array([0.3, 0.55, 0.15], np.float32))[..., None]
        c = np.clip(g + (c - g) * sat, 0, 1.2)
        r = np.hypot(XX - 256, YY - 256) / 362
        c = c * (1 - vig * smooth(r, 0.62, 1.0))[..., None]
        c = c + sharpen * (c - blur(c, 1.6))
        c = c + ((fbm(77, 3, 1) - 0.5) * grain)[..., None] * (0.4 + c)
        return Image.fromarray((np.clip(c, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")


IRON = [(0, "#08080c"), (0.25, "#22232c"), (0.5, "#565a68"), (0.72, "#9aa0ae"), (0.88, "#d8dde6"), (1, "#ffffff")]
STEEL = [(0, "#0a0d14"), (0.25, "#2c3442"), (0.5, "#6d788a"), (0.72, "#b4bfce"), (0.88, "#e8eef6"), (1, "#ffffff")]
GOLD = [(0, "#120802"), (0.24, "#4a2607"), (0.48, "#a8660f"), (0.68, "#eeae2c"), (0.86, "#ffe58c"), (1, "#fffbe4")]
BONE = [(0, "#120c08"), (0.25, "#45372a"), (0.5, "#94805f"), (0.72, "#d8c79c"), (0.88, "#f6ecca"), (1, "#ffffff")]
FIRE = [(0, "#120101"), (0.15, "#5c0c02"), (0.36, "#d23c04"), (0.6, "#ff9216"), (0.82, "#ffd860"), (1, "#fff8d8")]
