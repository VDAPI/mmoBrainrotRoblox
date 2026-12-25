"""Lew Wojenny (postac.lew_wojna, mountskin_lion_war): the lion of a siege veteran. One battered steel, dark leather, faded
crimson cloth. Signature: a ridge of heavy overlapping plates with blunt spikes from the cantle to the tail, and two torn
banners on snapped lances in forged cups, on iron arms braced against the rump, past the widest cape.

  MG_LIBS=<scipy folder> LUNE=<lune> python -I lew_wojna.py --variant v2 --out DIR [--only sheet,close,...] [--fast]

v1 = short lances with a crossbar, the cloth square to the camera (v1a, banners flying back, was dropped); v2 = real breaks, braced black iron
mounts, dull crimson with dry soot, a beaten ridge, the collar on a leather gorget pressed into the mane. The one odd shoulder plate is on +X. Saddle, girth, stirrups come from lew_baza.py, the
fit of shoulders and girth from lew_slonce.py. Crimson is cloth only: paint on steel would look like blood."""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lux as L  # noqa: E402,I001
import numpy as np  # noqa: E402
from lux import V, unit, smooth  # noqa: E402
import lew_baza as B  # noqa: E402
import lew_board  # noqa: E402
from lew_baza import CX, P, ZL, K, leather  # noqa: E402
from lew_pustynny import DesertLion  # noqa: E402
from lew_slonce import SunLion  # noqa: E402

STEEL, STEEL_D, STEEL_E, CREASE = "#8E949C", "#3B3E44", "#E4E9ED", "#121316"  # one steel (#B9BEC6 of Data/Cosmetics is its lit tone)
CLOTH, BONE = "#6F2220", "#CDBFA2"  # in the light of the scene the cloth comes out as the dull crimson #8E1B1B of Data/Cosmetics
IRON = "#33363B"  # the black forged iron of the banner mounts
ASH, SINGE = "#403A33", "#7C5F45"  # dry soot, the scorched thread before it
SOOT = "#1B1917"
RAW, RAW_D = "#DCC79C", "#A88756"  # wood inside a fresh break

if "warsteel" not in K.SLOTS:
    K.SLOTS.append("warsteel")
K.SLOT_PROPS["warsteel"] = (0.47, 0.62, 0.0, 0.0)


# ---------------------------------------------------------------------------------------------------------- painters
def lay_forged(seed=1, col=STEEL, dents=1.0, soot=1.0, scratches=1.0):
    """Beaten steel: big uneven dents (a dark hollow with a lit lower lip), calm metal between them, soot lying in the hollows and
    toward the root of the plate, a few short scratches in every direction. No streaks: nothing here runs along the plate."""
    def f(cv):
        r = np.random.default_rng(seed + 300)
        n = P.value_noise(cv.h, cv.w, max(8, cv.ppu * 0.26), r)
        q = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), r)
        img = np.broadcast_to(P.hexf(col), cv.img.shape) * (1 + 0.10 * n + 0.035 * q)[..., None]
        area = cv.W * cv.H
        hol, lit = np.zeros(cv.su.shape), np.zeros(cv.su.shape)
        for _ in range(int(min(46, 3 + area / 0.052) * min(1, dents) + 0.5)):
            a, b = r.uniform(-0.5, 0.5) * cv.W, r.uniform(0, 1) * cv.H
            rad, k = r.uniform(0.045, 0.125) if r.random() < 0.8 else r.uniform(0.13, 0.18), r.uniform(0.3, 1.0)
            t, sq = r.uniform(0, math.pi), r.uniform(0.55, 1.0)
            dx, dy = cv.su - a, cv.sv - b
            u, v = (dx * math.cos(t) + dy * math.sin(t)) / rad, (-dx * math.sin(t) + dy * math.cos(t)) / (rad * sq)
            d = np.hypot(u, v) * (1 + 0.16 * q)
            g = np.clip(1 - d * d, 0, 1) ** 1.3 * k
            hol = np.maximum(hol, g)
            lit += np.exp(-((d - 0.95) / 0.20) ** 2) * k * np.clip(-dy / rad, -0.25, 1) - 0.8 * g * np.clip(dy / rad + 0.25, 0, 1)
        img = img * (1 + 0.26 * np.clip(lit, -1, 1))[..., None]
        cv.img = img.astype(np.float32)
        cv.img = L.mix(cv.img, STEEL_D, np.clip(0.50 * hol + 0.45 * smooth(0.15, 0.95, n), 0, 0.75) * min(1, soot))
        up = smooth(0.35, 1.0, cv.V + 0.22 * n + 0.08 * q)  # the root of a plate, where the next one lies over it
        cv.img = L.mix(cv.img, SOOT, 0.55 * soot * up)
        cv.img = L.mix(cv.img, "#5A4636", 0.20 * smooth(0.45, 0.9, -n + 0.4 * q))  # a breath of old rust, brown
        for _ in range(int(min(30, area / 0.045) * scratches)):
            a, b, t, ln = r.uniform(-0.5, 0.5) * cv.W, r.uniform(0, 1) * cv.H, r.uniform(0, math.pi), r.uniform(0.03, 0.10)
            u, v = (cv.su - a) * math.cos(t) + (cv.sv - b) * math.sin(t), -(cv.su - a) * math.sin(t) + (cv.sv - b) * math.cos(t)
            on = smooth(ln, ln * 0.5, np.abs(u))
            cv.img = L.mix(cv.img, STEEL_E, 0.75 * on * np.exp(-(v / 0.0045) ** 2))
            cv.img = L.mix(cv.img, CREASE, 0.45 * on * np.exp(-((v + 0.009) / 0.0045) ** 2))
        cv.hgt = -0.85 * hol * min(1, dents)
    return f


def lay_steel_rim(w=0.055, bottom=None, top=None, sides=True, start=0.0):
    """The rolled edge of a plate: worn to bright metal in patches, a black crease with soot behind it. `start` = where the rim
    begins, from the edge of the canvas (the turned-in edge of the mesh comes first)."""
    def f(cv):
        b, t = w if bottom is None else bottom, w if top is None else top
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.07), np.random.default_rng(23))
        x = np.full(cv.img.shape[:2], 9.0)
        for d, ww in ((cv.sv, b), (cv.H - cv.sv, t), (cv.edge if sides and not cv.closed else None, w)):
            if d is not None and ww > 0:
                x = np.minimum(x, (d - start) / ww)
        k = smooth(1.03, 0.97, x)
        rnd = np.sqrt(np.clip(1 - ((np.clip(x, 0, 1) - 0.45) / 0.62) ** 2, 0, 1))
        c = np.broadcast_to(P.hexf(STEEL), cv.img.shape) * (0.45 + 0.62 * rnd + 0.08 * n)[..., None]
        cv.img = (cv.img * (1 - k[..., None]) + c * k[..., None]).astype(np.float32)
        cv.img = L.mix(cv.img, STEEL_E, k * np.exp(-((x - 0.42) / 0.24) ** 2) * np.clip(0.60 + 0.75 * n, 0.08, 0.98))
        cv.img = L.mix(cv.img, CREASE, np.exp(-((x - 1.10) / 0.14) ** 2) * 0.88)
        cv.img = L.mix(cv.img, SOOT, 0.50 * np.exp(-np.clip(x - 1.1, 0, 9) / 0.7) * (x > 1.05) * np.clip(0.75 + 0.5 * n, 0, 1))
        cv.hgt = np.where(k > 0.5, 1.2 * rnd, cv.hgt) - 1.0 * np.exp(-((x - 1.10) / 0.14) ** 2)
    return f


def stud_at(cv, d, r=0.021):
    """One domed rivet from its distance field: a dark ring, a round head, a spot of light."""
    m = smooth(r, r - 0.005, d)
    cv.img = L.mix(cv.img, CREASE, np.exp(-((d - r - 0.004) / 0.009) ** 2) * 0.75)
    cv.img = L.mix(cv.img, STEEL, m)
    cv.img = L.mix(cv.img, STEEL_E, m * np.exp(-(d / (r * 0.55)) ** 2) * 0.95)
    cv.hgt = cv.hgt + 1.3 * m * np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))


def lay_rivets(offset=0.13, step=0.17, where="bottom", r=0.021, seed=1):
    """Rivets in a row at `offset` from an edge, one here and there lost (a dark hole)."""
    def f(cv):
        g = np.random.default_rng(seed)
        for y, along, ln in {"bottom": [(cv.sv, cv.su, cv.W)], "top": [(cv.H - cv.sv, cv.su, cv.W)],
                             "mid": [(cv.sv - cv.H * 0.5 + offset, cv.su, cv.W)],
                             "sides": [(cv.W / 2 - np.abs(cv.su), cv.sv + s * 9.0 * (cv.su > 0) * 0 - cv.H / 2, cv.H) for s in (1,)]}[where]:
            n = max(2, int(round((ln - 0.16) / step)))
            for i in range(n):
                at = -ln / 2 + 0.08 + (i + 0.5) * (ln - 0.16) / n + g.uniform(-0.012, 0.012)
                d = np.hypot(along - at, y - offset)
                if g.random() < 0.07:
                    cv.img = L.mix(cv.img, CREASE, smooth(r, r - 0.006, d) * 0.9)
                    cv.hgt = cv.hgt - smooth(r, r - 0.006, d)
                else:
                    stud_at(cv, d, r)
    return f


def lay_dint(dents):
    """The deep blows of a ridge plate (`WarLion.DENTS`) where the mesh is beaten in: soot in the hollow, a lit lower lip, creases that
    run out of it."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), np.random.default_rng(27))
        for x, y, _, _, _ in dents:
            dx, dy = cv.su - y * 0.46 * cv.W, cv.sv - (0.10 + (1 - x) * 0.80) * cv.H
            d = np.hypot(dx / 0.165, dy / 0.105) * (1 + 0.14 * n)
            cv.img = L.mix(cv.img, "#1E2024", 0.88 * np.clip(1 - d * d, 0, 1) ** 0.6)
            cv.img = L.mix(cv.img, STEEL_E, 0.85 * np.exp(-((d - 1.05) / 0.13) ** 2) * np.clip(0.35 - dy / 0.09, 0, 1))
            for a in (0.5, 2.3, 3.9):
                u, v = dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)
                k = (u > 0.10) * smooth(0.24, 0.14, u) * np.exp(-((v - 0.03 * np.sin(u * 30)) / 0.006) ** 2)
                cv.img = L.mix(cv.img, CREASE, 0.8 * k)
            cv.hgt = cv.hgt - 1.6 * np.clip(1 - d * d, 0, 1)
    return f


def lay_keel(w=0.10):
    """The raised spine of a ridge plate: a lit crest, shade along both feet."""
    def f(cv):
        d = np.abs(cv.su)
        cv.mul(1 - 0.42 * np.exp(-((d - w) / 0.035) ** 2))
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), np.random.default_rng(9))
        cv.img = L.mix(cv.img, STEEL_E, 0.6 * np.exp(-(d / 0.022) ** 2) * np.clip(0.6 + 0.6 * n, 0, 1))
        cv.hgt = cv.hgt + 0.5 * np.exp(-(d / 0.05) ** 2)
    return f


def lay_repair():
    """The odd shoulder plate: split once and closed with six iron staples, a square patch riveted over the worst place."""
    def f(cv):
        q = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.10), np.random.default_rng(5))
        y0 = cv.H * 0.60
        u = np.clip((cv.su / cv.W + 0.42) / 0.62, 0, 1)
        d = cv.sv - y0 - 0.05 * np.sin(cv.su * 9) - 0.035 * q + 0.10 * u
        on = (cv.su > -0.42 * cv.W) * (cv.su < 0.20 * cv.W)
        cv.img = L.mix(cv.img, CREASE, on * np.exp(-(d / 0.011) ** 2) * 0.95)
        cv.img = L.mix(cv.img, STEEL_E, on * np.exp(-((d + 0.018) / 0.007) ** 2) * 0.6)
        cv.hgt = cv.hgt - 1.2 * on * np.exp(-(d / 0.012) ** 2)
        for i in range(5):
            x = cv.su - cv.W * (-0.37 + 0.115 * i)
            bar = smooth(0.016, 0.010, np.abs(x)) * smooth(0.062, 0.054, np.abs(d))
            cv.img = L.mix(cv.img, CREASE, 0.7 * smooth(0.028, 0.012, np.abs(x)) * smooth(0.072, 0.058, np.abs(d)) * (1 - bar))
            cv.img = L.mix(cv.img, "#B9BEC6", bar * 0.95)
            cv.hgt = cv.hgt + 1.2 * bar
        c, s = math.cos(math.radians(-11)), math.sin(math.radians(-11))
        x, y = cv.su - 0.17 * cv.W, cv.sv - 0.40 * cv.H
        a, b = x * c + y * s, -x * s + y * c
        e = np.minimum(0.175 - np.abs(a), 0.150 - np.abs(b))  # the patch
        k = smooth(0.0, 0.006, e)
        cv.img = L.mix(cv.img, CREASE, 0.85 * np.exp(-(np.clip(-e, 0, 9) / 0.020) ** 2) * (1 - k))
        cv.img = L.mix(cv.img, "#A3A9B1", k * 0.85)
        cv.mul(1 + k * 0.10 * q)
        cv.img = L.mix(cv.img, STEEL_E, k * np.exp(-((e - 0.010) / 0.008) ** 2) * np.clip(0.7 + 0.5 * q, 0.2, 1))
        cv.hgt = np.where(k > 0.5, 1.4, cv.hgt)
        for i in (-1, 1):
            for j in (-1, 1):
                stud_at(cv, np.hypot(a - i * 0.130, b - j * 0.108), 0.024)
    return f


def lay_flutes(n=5):
    """The odd plate comes from another armour: three hammered ribs fan over its lower half."""
    def f(cv):
        x = cv.su / cv.W * n
        g = np.abs(x - np.round(x)) * cv.W / n
        on = smooth(0.42, 0.30, cv.V) * smooth(0.13, 0.17, cv.sv) * (np.abs(cv.su) < cv.W * 0.42)
        cv.img = L.mix(cv.img, CREASE, 0.7 * on * np.exp(-((g - 0.026) / 0.010) ** 2))
        cv.img = L.mix(cv.img, STEEL_E, 0.55 * on * np.exp(-(g / 0.012) ** 2))
        cv.hgt = cv.hgt + on * np.exp(-(g / 0.018) ** 2)
    return f


TOWER = [(0.14, 0.0), (0.86, 0.0), (0.78, 0.12), (0.78, 0.56), (0.94, 0.66), (0.94, 1.0), (0.72, 1.0), (0.72, 0.82), (0.61, 0.82), (0.61, 1.0),
         (0.39, 1.0), (0.39, 0.82), (0.28, 0.82), (0.28, 0.90), (0.06, 0.96), (0.06, 0.66), (0.22, 0.56), (0.22, 0.12)]
GATE = [(0.39, 0.0), (0.61, 0.0), (0.61, 0.22), (0.56, 0.31), (0.44, 0.31), (0.39, 0.22)]
CRACK = [(0.70, 0.84), (0.63, 0.70), (0.70, 0.60), (0.62, 0.46), (0.665, 0.60), (0.59, 0.70), (0.66, 0.84)]


def lay_tower(cx=0.0, cy=0.60, size=0.62, col=BONE, amount=0.92):
    """The company's sign, faded: a cracked siege tower."""
    from PIL import Image, ImageDraw

    def f(cv):
        q = 4
        im = Image.new("L", (cv.w * q, cv.h * q), 0)
        d = ImageDraw.Draw(im)
        for poly, v in ((TOWER, 255), (GATE, 0), (CRACK, 0)):
            d.polygon([(a * q, b * q) for a, b in (cv.px(cx * cv.W / 2 + (x - 0.5) * size, cy * cv.H + (y - 0.5) * size * 1.12) for x, y in poly)], fill=v)
        m = np.asarray(im.resize((cv.w, cv.h), Image.BOX), np.float32) / 255
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.045), np.random.default_rng(31))
        k = (m * np.clip(amount - 0.12 * smooth(0.25, 0.8, n), 0, 1))[..., None]
        lum = np.clip(cv.img.mean(2, keepdims=True) / max(1e-4, float(cv.img.mean())), 0.4, 1.3)
        cv.img = (cv.img * (1 - k) + P.hexf(col) * lum * k).astype(np.float32)
    return f


def tower_fig(d, at):
    d.polygon([at(x, y) for x, y in TOWER], fill=255)


def tower_cut(d, at):
    for poly in (GATE, CRACK):
        d.polygon([at(x, y) for x, y in poly], fill=255)


def lay_burnt_hem(up=0.30, seed=5, band=True):
    """The free edge (V 0): matt grey-brown soot with a sharp ragged border and a thin singed line before it, flakes of ash, threads.
    Never red going dark by degrees: that reads as wet (Roblox moderation)."""
    def f(cv):
        r = np.random.default_rng(seed)
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.10), r)
        q = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.03), r)
        e = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.05), r)
        if band:
            d = cv.W / 2 - np.abs(cv.su)
            cv.img = L.mix(cv.img, BONE, smooth(0.018, 0.012, np.abs(d - 0.085)) * np.clip(0.75 + 0.4 * q, 0, 1) * 0.85)
        s = cv.sv + 0.11 * n + 0.05 * q - up * 0.62  # < 0: burnt
        cv.img = L.mix(cv.img, SINGE, 0.80 * smooth(0.042, 0.022, s))
        ash = np.broadcast_to(P.hexf(ASH), cv.img.shape) * (1 + 0.05 * e + 0.05 * q)[..., None]
        k = smooth(0.004, -0.004, s)[..., None]
        cv.img = (cv.img * (1 - k) + ash * k).astype(np.float32)
        cv.img = L.mix(cv.img, "#7A7168", k[..., 0] * 0.16 * smooth(0.45, 0.75, e))
        for _ in range(int(cv.W / 0.16)):  # sparks that burnt small holes above the edge
            a, b, w = r.uniform(-0.45, 0.45) * cv.W, r.uniform(0.7, 1.7) * up, r.uniform(0.008, 0.020)
            d = np.hypot(cv.su - a, cv.sv - b) + 0.006 * q
            cv.img = L.mix(cv.img, SINGE, 0.7 * smooth(w + 0.010, w + 0.003, d))
            cv.img = L.mix(cv.img, ASH, smooth(w, w - 0.004, d))
    return f


def lay_hem_stripe(at=0.40):
    """A pale stripe woven along the hem, worn through here and there: the cloth reads as cloth."""
    def f(cv):
        q = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(15))
        for a, w in ((at, 0.022), (at + 0.055, 0.008)):
            cv.img = L.mix(cv.img, BONE, smooth(w + 0.005, w, np.abs(cv.sv - a)) * np.clip(0.72 + 0.6 * q, 0.05, 0.9))
    return f


def lay_edge_thread():
    def f(cv):
        cv.img = L.mix(cv.img, BONE, smooth(0.014, 0.009, np.abs(cv.sv - 0.050)) * 0.8)
    return f


def lay_wood(seed=1):
    """Ash wood darkened by hands: fine lengthwise lines, soft."""
    def f(cv):
        r = np.random.default_rng(seed)
        x = cv.U * cv.W
        n = P.value_noise(cv.h, cv.w, max(4, cv.ppu * 0.12), r)
        cv.mul(1 + 0.14 * np.sin(x / 0.011 + 5 * n) + 0.12 * n)
        cv.img = L.mix(cv.img, "#1E1510", 0.45 * smooth(0.2, 0.9, n))
    return f


def lay_splinter():
    """A splinter: dark bark on the first third of the canvas (its outer face), raw pale wood with long fibres on the other two."""
    def f(cv):
        r = np.random.default_rng(17)
        n = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.03), r)
        line = np.sin(cv.U * 60 + 3 * n)
        raw = np.broadcast_to(P.hexf(RAW), cv.img.shape) * (1 + 0.05 * n)[..., None]
        raw = L.mix(raw.astype(np.float32), RAW_D, 0.55 * smooth(0.45, 0.95, line) + 0.35 * smooth(0.35, 0.0, cv.V))
        out = (cv.U < 0.335) * smooth(0.50, 0.42, cv.V + 0.14 * n)
        cv.img = L.mix(raw, "#5E4530", out * 0.95)
        cv.img = L.mix(cv.img, "#1E1510", out * 0.4 * smooth(0.5, 0.95, line))
    return f


def lay_break():
    """The face of a snapped spike: coarse bright grain in a dark ring."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(2, cv.ppu * 0.02), np.random.default_rng(6))
        cv.img = (np.broadcast_to(P.hexf("#A7ABAF"), cv.img.shape) * (1 + 0.30 * n)[..., None]).astype(np.float32)
    return f


def lay_socket():
    """The forged cup of a banner: two bands with a rivet every quarter, light on the lips."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(19))
        for y in (0.24, 0.62):
            d = cv.sv - y * cv.H
            cv.img = L.mix(cv.img, CREASE, 0.9 * np.exp(-((np.abs(d) - 0.050) / 0.010) ** 2))
            cv.img = L.mix(cv.img, STEEL, 0.55 * smooth(0.044, 0.038, np.abs(d)))
            cv.img = L.mix(cv.img, STEEL_E, 0.7 * np.exp(-((np.abs(d) - 0.036) / 0.007) ** 2) * np.clip(0.6 + 0.6 * n, 0, 1))
            for i in range(4):
                stud_at(cv, np.hypot(cv.su + cv.W * (0.375 - 0.25 * i), d), 0.022)
        cv.img = L.mix(cv.img, STEEL_E, 0.75 * smooth(0.93, 0.97, cv.V) * np.clip(0.6 + 0.6 * n, 0, 1))
    return f


def lay_gorget():
    """The padded leather between the collar and the mane: quilted ribs down it, a pale stitched lower edge."""
    def f(cv):
        t = np.modf(cv.su / 0.24 + 50)[0]
        cv.mul(0.86 + 0.20 * np.sin(np.pi * t) ** 0.5)
        cv.hgt = cv.hgt + 0.6 * np.sin(np.pi * t)
        cv.img = L.mix(cv.img, "#14100D", 0.7 * smooth(0.72, 1.0, cv.V))  # under the collar
        cv.img = L.mix(cv.img, "#8C6A4C", 0.8 * smooth(0.030, 0.018, cv.sv))
        dash = np.abs(np.modf(cv.su / 0.045 + 50)[0] - 0.5) < 0.32
        cv.img = L.mix(cv.img, "#9A8262", dash * smooth(0.011, 0.007, np.abs(cv.sv - 0.060)))
    return f


def lay_spiked():
    """A blunt spike: sooty at its foot, edges and tip rubbed bright."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(3))
        g = np.abs(np.modf(cv.U * 4 + 0.5)[0] - 0.5) * 2  # 0 on the four edges .. (the canvas starts on one)
        cv.img = (np.broadcast_to(P.hexf(STEEL), cv.img.shape) * (1 + 0.12 * n)[..., None]).astype(np.float32)
        cv.img = L.mix(cv.img, SOOT, 0.85 * smooth(0.60, 0.05, cv.V + 0.12 * n))
        cv.img = L.mix(cv.img, STEEL_E, np.clip(0.62 * smooth(0.55, 1.0, cv.V) + 0.40 * smooth(0.72, 0.95, g) * smooth(0.1, 0.4, cv.V), 0, 0.92))
    return f


def steel(seed, layers=(), rim=True, dents=1.0, soot=1.0, scratches=1.0, dens=1.0, **kw):
    lay = [lay_forged(seed, dents=dents, soot=soot, scratches=scratches)] + list(layers)
    if rim:
        lay.append(lay_steel_rim(**kw))
    return dict(kind="cloth", col=STEEL, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=dens, layers=lay)


def styles():
    st = B.base_styles()
    none = dict(kind="cloth", weave=0.0, fold_amount=0.0, edge_light=0.0)
    for k in range(5):
        st["ridge%d" % k] = steel(30 + k, [lay_keel(), lay_rivets(0.20, 0.19, seed=k), lay_dint(WarLion.DENTS.get(k, ()))], top=0.0, w=0.045, bottom=0.060, start=0.070)
    for k in range(4):
        st["pauld%d" % k] = steel(40 + k, [lay_rivets(0.215, 0.20, seed=5 + k)], w=0.045, bottom=0.068, top=0.0 if k else 0.05, start=0.069)
    st["odd"] = steel(47, [lay_flutes(), lay_repair()], w=0.060, bottom=0.068, top=0.05, start=0.069, dents=0.7)
    st["breast"] = steel(50, [lay_rivets(0.185, 0.21, seed=3)], w=0.055, start=0.072, dens=1.3)
    st["breast2"] = steel(51, [lay_rivets(0.185, 0.21, seed=4)], w=0.055, start=0.072, dens=1.2)
    st["stud"] = steel(52, [], rim=True, w=0.034, start=0.0, dents=0.6, soot=1.0, scratches=0)
    st["face"] = steel(53, [], w=0.036, start=0.055, dens=1.4)
    st["greave"] = steel(54, [lay_rivets(0.20, 0.17, seed=6)], w=0.05, bottom=0.060, top=0.050, start=0.125, sides=False)
    st["knee"] = steel(55, [], w=0.045, start=0.062, dents=0.7)
    st["collar"] = steel(56, [], rim=False, dents=0.7, soot=1.0, scratches=0, dens=1.1)
    st["collar"]["layers"] += [lay_collar()]
    st["spike"] = dict(none, col=STEEL, mottle=0.0, layers=[lay_spiked()])
    st["iron"] = dict(kind="cloth", col=IRON, weave=0.0, mottle=0.0, fold_amount=0.0, edge_light=0.0, density=1.0, layers=[
        lay_forged(57, col=IRON, dents=0.25, soot=0.4, scratches=0), lay_edges()])
    st["socket"] = dict(st["iron"], layers=[lay_forged(58, col=IRON, dents=0.5, soot=0.4, scratches=0), lay_socket()])
    st["ironplate"] = dict(st["iron"], layers=[lay_forged(59, col=IRON, dents=0.6, soot=0.6, scratches=0), lay_bolts()])
    st["lance"] = dict(none, col="#5E4530", mottle=0.08, layers=[lay_wood()])
    st["splinter"] = dict(none, col=RAW, mottle=0.0, layers=[lay_splinter()])
    st["break"] = dict(none, col=STEEL, mottle=0.0, layers=[lay_break()])
    st["gorget"] = leather("#3A271C", 8, stitch=False, rub=0.35, rub_col="#7A5C42", layers=[lay_gorget()])
    st["boss"] = steel(52, [], rim=True, w=0.034, start=0.0, dents=0.6, soot=1.0, scratches=0)
    st["wrap"] = leather("#33211A", 6, stitch=False, rub=0.4, rub_col="#7A5C42", layers=[lay_turns()])
    for name, seed in (("banner", 8), ("bannerin", 9)):
        st[name] = dict(kind="cloth", col=CLOTH, weave=0.06, weave_period=0.034, mottle=0.10, slub=0.05, fold_amount=0.20, edge_light=0.0, layers=[
            ZL.lay_wool_folds(0.30, 0.10), lay_tower(cy=0.70, size=0.64), lay_burnt_hem(0.30, seed)])
    st["cloth"] = dict(kind="cloth", col=CLOTH, weave=0.06, weave_period=0.030, mottle=0.10, slub=0.04, fold_amount=0.20, edge_light=0.0, layers=[
        ZL.lay_wool_folds(0.30, 0.08), lay_hem_stripe(0.40), lay_burnt_hem(0.30, 6)])
    st["tatter"] = dict(kind="cloth", col=ASH, weave=0.10, mottle=0.12, fold_amount=0.0, edge_light=0.0, layers=[
        L.lay_grad([(0, "#5A524A"), (0.35, ASH), (1, "#332E29")])])
    st["lappet"] = dict(kind="cloth", col="#3B332C", weave=0.08, mottle=0.08, fold_amount=0.5, edge_light=0.0, layers=[ZL.lay_wool_folds(0.16, 0.12)])
    st["rug"] = dict(kind="cloth", col=CLOTH, weave=0.06, mottle=0.10, fold_amount=0.0, layers=[lay_edge_thread()])
    st["cantle"] = steel(18, [lay_rivets(0.13, 0.15, "top", seed=2)], w=0.055, bottom=0.05, top=0.05)
    st["pommel"] = steel(19, [], w=0.045, bottom=0.04, top=0.04)
    st["stirrup"] = steel(20, [], w=0.035, dents=0.5)
    st["tread"] = steel(21, [], rim=False, dents=0.5)
    st["nail"] = steel(22, [], rim=False, dents=0.0, soot=0.15, scratches=0)
    for sd in (-1, 1):
        st["flap%d" % sd] = leather("#3E271B", 3, layers=[
            L.lay_stitches((0.15,), seed=4, col="#9A8262"), B.lay_tooled(-sd, tower_fig, tower_cut, box=(-0.34, 0.10, 0.16, 0.82), raised="#7E5B40"),
            B.lay_light_rim(col="#8C6A4C")], stitch=False, rub=0.30)
    st["seat"] = leather("#3A2519", 1, layers=[B.lay_pads()], rub=0.38, rub_col="#80604A")
    st["padded"] = leather("#3A2519", 2, layers=[B.lay_quilt()], rub_col="#80604A")
    st["fender"] = leather("#3E271B", 16, layers=[L.lay_stitches((0.045,), col="#9A8262", seed=9), B.lay_light_rim(col="#8C6A4C")], stitch=False, rub=0.35)
    st["apron"] = leather("#33211A", 18, rub=0.35, rub_col="#7A5C42", stitch=False, layers=[L.lay_stitches((0.085, 0.12), col="#9A8262", seed=11)])
    st["girth"] = leather("#33211A", 14, rub=0.25, stitch=False, layers=[B.lay_band()])
    return st


def lay_collar():
    """One plate of the collar (the canvas goes round its section): a rubbed ridge outside, dark ends where the next lies over."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.06), np.random.default_rng(13))
        g = np.abs(np.modf(cv.U * 6 + 0.5)[0] - 0.5) * 2 / 12 * cv.W * 1.0
        cv.img = L.mix(cv.img, STEEL_E, np.exp(-((cv.W / 12 - g) / 0.014) ** 2) * np.clip(0.42 + 0.7 * n, 0.05, 0.8))
        e = np.minimum(cv.sv, cv.H - cv.sv)
        cv.img = L.mix(cv.img, STEEL_E, smooth(0.024, 0.010, e) * np.clip(0.6 + 0.6 * n, 0.1, 0.9))
        cv.img = L.mix(cv.img, CREASE, np.exp(-((e - 0.040) / 0.010) ** 2) * 0.75)
    return f


def lay_edges():
    """A black iron bar: its four edges rubbed to grey, evenly."""
    def f(cv):
        g = np.abs(np.modf(cv.U * 4 + 0.5)[0] - 0.5) * 2
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.10), np.random.default_rng(14))
        cv.img = L.mix(cv.img, "#8A9098", smooth(0.80, 0.97, g) * np.clip(0.50 + 0.25 * n, 0.2, 0.8))
    return f


def lay_bolts():
    """The foot of an arm: four bolts in the corners, a worn edge."""
    def f(cv):
        n = P.value_noise(cv.h, cv.w, max(3, cv.ppu * 0.05), np.random.default_rng(24))
        for a in (-1, 1):
            for b in (-1, 1):
                stud_at(cv, np.hypot(cv.su - a * 0.27 * cv.W, cv.sv - cv.H * (0.5 + 0.27 * b)), 0.026)
        cv.img = L.mix(cv.img, STEEL_E, 0.7 * smooth(0.045, 0.030, np.minimum(np.minimum(cv.sv, cv.H - cv.sv), cv.edge)) * np.clip(0.5 + 0.7 * n, 0.05, 1))
    return f


def lay_turns(step=0.055):
    def f(cv):
        t = np.modf(cv.sv / step + cv.U + 9)[0]
        cv.mul(0.55 + 0.55 * np.sin(np.pi * t))
        cv.hgt = cv.hgt + np.sin(np.pi * t)
    return f


# ---------------------------------------------------------------------------------------------------------- the set
class WarLion(SunLion):
    ODD = 1  # the side of the replaced shoulder plate

    def __init__(self, variant):
        super().__init__(variant)
        self.seats = {}  # piece -> the plate it is riveted to (`fitted` puts it back on the finished plate)

    def drop(self, *names):
        self.st.pieces = [p for p in self.st.pieces if not p.name.startswith(names)]

    def spur(self, name, p, d, ln, r, bind, host=None, part="Kolce", up=V(0, 1, 0), bend=0.0, snap=False):
        """A short blunt spike: a four-sided pyramid with its point beaten off. bend: the tip knocked aside, in studs; snap: broken off
        slantwise at two fifths."""
        d = unit(d)
        x = unit(np.cross(d, up))
        y = np.cross(d, x)
        ring = ((1, 0), (0, 1), (-1, 0), (0, -1))
        at = ((-0.12, 1.0), (0.42, 0.78)) if snap else ((-0.12, 1.0), (0.40, 0.79), (0.72, 0.62), (1.0, 0.40)) if bend else ((-0.12, 1.0), (0.66, 0.66), (1.0, 0.40))
        rows = np.array([[p + d * ln * a + x * bend * max(0.0, a - 0.30) ** 1.4 + (x * i + y * j) * r * k for i, j in ring] for a, k in at])
        tip = p + d * ln * 1.04 + x * bend * 0.62
        if snap:  # one lip stands, the other is torn down
            rows[1] += d * r * np.array([0.75, -0.10, -0.60, 0.25])[:, None]
            tip = rows[1].mean(0) - d * r * 0.25
        self.st.grid("spike" + name, rows, "warsteel", "spike", bind, part, closed=True, uv="norm", share="spike", inside=p + d * ln * 0.2,
                     caps=(None, None if snap else tip), dens=1.3)
        self.st.pieces[-1].flat = True
        if snap:
            self.st.grid("spikecap" + name, np.array([rows[1], [tip] * 4]), "warsteel", "break", bind, part, closed=True, uv="norm", share="break", inside=p - d * 3, dens=1.0)
            self.st.pieces[-1].flat = True
        if host:
            for n in ("spike", "spikecap")[: 1 + snap]:
                self.seats[n + name] = (host, p, d)

    # ------------------------------------------------------------------------------------------------ banners
    # the iron arm: its foot on the saddle's rear corner, its end in the socket (+X side), outside the widest cape
    ARM = ((0.74, 3.27, 1.00), (1.28, 3.15, 1.26), (1.86, 3.07, 1.64))
    POLE = {1: (0.14, 2.20, 0.40), -1: (0.09, 2.36, 0.60)}  # how far the lance leans out, height of the crossbar over its foot, what stands over the bar
    BRACE = (0.50, 0.76)  # where the brace stands on the rump (`cr`)

    def lance(self, sd, foot, b):
        """The stump of a heavy lance, its head snapped off: uneven splinters round a slanting break, raw wood inside."""
        out, bar, over = self.POLE[sd]
        r = np.random.default_rng(40 + sd)
        d = unit(V(out * sd, 2.36, 0.50))
        ln, R = bar + over, 0.082
        top = foot + d * ln
        self.st.tube(f"lance{sd}", foot + d * (ln * np.array([0, 0.4, 0.8, 1.0]))[:, None], lambda t: R * (1.06 - 0.10 * t), "hide", "lance", b, "Choragwie", sides=7, share="lance")
        x = unit(np.cross(d, V(0, 0, 1)))
        y = np.cross(d, x)
        n = 6 if sd > 0 else 5
        g = np.cumsum(r.uniform(0.6, 1.5, n))
        g = np.concatenate([[0], g]) / g[-1] * 2 * math.pi + 0.4
        hi = 2.0 if sd > 0 else 4.4  # where the break is highest
        for j in range(n):
            a0, a1 = g[j] - 0.08, g[j + 1] + 0.08
            am = (a0 + a1) / 2
            h = (0.11 + 0.25 * (0.5 + 0.5 * math.cos(am - hi)) ** 1.3) * r.uniform(0.80, 1.15) + (0.05 if j % 2 else 0)
            way = lambda a: x * math.cos(a) + y * math.sin(a)  # noqa: E731
            curl = 0.16 if j == n - 1 else r.uniform(0.0, 0.035)  # one is torn loose and hangs out
            rows = []
            for q, w in ((-0.12, 1.0), (0.45, r.uniform(0.62, 0.80)), (1.0, 0.10)):
                c = top + d * h * q + way(am) * curl * max(q, 0) ** 1.6
                m = (a1 - a0) / 2 * w
                k = R * (0.97 if q < 0.9 else 0.90)
                rows.append([c + way(am - m) * k, c + way(am + m) * k, c + way(am) * k * (0.25 + 0.55 * max(q, 0))])
            rows = np.array(rows)
            self.st.grid(f"splinter{sd}{j}", rows, "hide", "splinter", b, "Choragwie", closed=True, uv="norm", share="splinter", inside=rows[:2].mean((0, 1)), dens=1.5)
            self.st.pieces[-1].flat = True
        return d, ln

    def banners(self):
        """A heavy iron arm from the saddle's rear corner, propped by a brace that stands on the rump plate, in its forged cup the stump
        of a lance; the banner hangs torn from a crossbar, most of it outside the lance, so the lance does not cross the sign."""
        b = self.b_saddle
        for sd in (-1, 1):
            m = V(sd, 1, 1)
            arm = np.array(self.ARM) * m
            self.st.tube(f"arm{sd}", arm, lambda t: 0.168 - 0.022 * t, "warsteel", "iron", b, "Choragwie", sides=4, share="arm")
            self.st.pieces[-1].flat = True
            self.disc(f"armplate{sd}", arm[0] + V(sd * 0.05, 0, 0), V(sd, 0.55, 0.35), 0.22, "ironplate", b, "Choragwie", dome=0.03)
            self.st.pieces[-1].share = "ironplate"
            # the brace: it goes with the saddle above and with the rump below
            p, n = self.cr(self.BRACE[0], self.BRACE[1] * sd, 0.135)
            up = arm[1] * 0.30 + arm[2] * 0.70 - V(0, 0.05, 0)
            low = self.b_croup

            def bind(pos, p=p, up=up):
                k = np.clip((pos - p) @ (up - p) / ((up - p) @ (up - p)), 0, 1)[:, None]
                return np.repeat(low(p[None]), len(pos), 0) * (1 - k) + b(pos) * k
            bind.keep = low.keep
            self.st.tube(f"brace{sd}", [p, (p + up) / 2 + V(sd * 0.05, -0.03, 0), up], 0.105, "warsteel", "iron", bind, "Choragwie", sides=4, share="brace")
            self.st.pieces[-1].flat = True
            self.disc(f"bracefoot{sd}", p - n * 0.03, n, 0.17, "ironplate", self.rigid(p, self.croup_skin), "Choragwie", dome=0.02)
            self.st.pieces[-1].share = "ironplate"
            foot = arm[2] - V(0, 0.22, 0.05)
            d, ln = self.lance(sd, foot, b)
            c = foot + d * np.array([-0.10, -0.03, 0.34, 0.40, 0.47, 0.48])[:, None]
            self.ringed(f"socket{sd}", c, d, [0.12, 0.165, 0.180, 0.215, 0.215, 0.15], "warsteel", "socket", b, "Choragwie", cols=8, share="socket")
            self.st.pieces[-1].caps = (L.vec(c[0] - d * 0.03), L.vec(c[-1]))
            q = foot + d * np.array([0.47, 0.72])[:, None]
            self.ringed(f"ringwrap{sd}", q, d, [0.112, 0.104], "hide", "wrap", b, "Choragwie", cols=7, share="ringwrap")
            self.st.pieces[-1].caps = tuple(L.vec(x) for x in q)
            # torn lengths of the thirteen columns: uneven, blunt, one deep tear, one corner gone
            tear = np.array([0.90, 0.97, 0.87, 0.93, 0.80, 0.60, 0.91, 1.0, 0.93, 0.98, 0.82, 0.86, 0.72])[:: sd]
            u, h = np.linspace(-1, 1, 13), np.array([0, 0.18, 0.36, 0.54, 0.77, 1.0])
            bar = foot + d * self.POLE[sd][1] + V(0.36 * sd, 0, 0.02)  # (the lance holds it at its inner quarter)
            e = V(0.50 * sd, 0.050 * sd, 0.06)  # knocked crooked
            self.st.tube(f"bar{sd}", [bar - e * 1.10, bar, bar + e * 1.10], 0.052, "warsteel", "iron", b, "Choragwie", sides=4, share="bar")
            self.st.pieces[-1].flat = True
            end = bar + e * 0.95  # its outer end hangs from the lance on a cord
            self.st.tube(f"cord{sd}", [end, foot + d * (self.POLE[sd][1] + self.POLE[sd][2] * 0.62)], 0.020, "hide", "wrap", b, "Choragwie", sides=3, share="cord")
            long = lambda q, i: q if q < 0.55 else 0.54 + (tear[i] - 0.54) * (q - 0.54) / 0.46  # noqa: E731,B023  (level down to the tears: the sign keeps its shape)
            wave = np.array([[math.sin(u[i] * 5.0 + 1.5 * q) * min(1, q * 2.2) for i in range(13)] for q in h])
            P0 = np.array([[bar + e * u[i] * (1 - 0.06 * q) * sd + V(0, -0.02 - 1.92 * long(q, i), 0.105 + 0.27 * q * q) +
                            V(0.05 * math.sin(3 * q + u[i] * 2), 0, 0.085 * wave[j, i]) for i in range(13)] for j, q in enumerate(h)])
            face = V(0.3 * sd, 0.1, 1)
            N = L.grid_normals(P0, face)
            back = P0 - unit(N.reshape(-1, 3).mean(0)) * 0.022  # one way for all: along the normals the two skins part at the tears
            mid = P0.reshape(-1, 3).mean(0)
            for name, rows, s in (("banner", P0, -1), ("bannerin", back, 1)):
                self.st.grid(f"{name}{sd}", rows[::-1], "canvas", name, b, "Choragwie", uv="norm", inside=mid + face * 6 * s, fold=wave[::-1] * 0.9, dens=1.25, share="banner")
                self.st.pieces[-1].vrow = self.st.pieces[-1].two_sided = True  # its rows stay level on the canvas: the tears do not shear the sign

    # ------------------------------------------------------------------------------------------------ collar
    COLLAR = (0.115, 0.095)  # half its width, half its thickness
    SIT = -0.13  # where it stands on the fan's axis (- = toward the head)
    BENT, SNAPPED = {2: 0.30, 5: -0.16}, (6,)

    @staticmethod
    def round_mane(deg):
        """The collar's middle line, from the fan's hub: pressed into the mane (measured there: 1.0-1.2 at the sides, 1.45 on top)."""
        return 1.150 + 0.265 * np.sin(np.radians(deg)) ** 3

    def mane_at(self, deg, off):
        """How far the mane reaches from the hub in the fan's plane at `off`."""
        if not hasattr(self, "_mane"):
            m = self.st.m
            self._mane = L.BVHTree.FromPolygons(m.pos.tolist(), m.faces[self.neck_skin[m.faces].all(1)].tolist())
        r = []
        for a in np.atleast_1d(deg):
            o, d, _ = self.fan(a, 3.0, off)
            hit = self._mane.ray_cast(L.Vector(o.tolist()), L.Vector((-d).tolist()), 2.6)
            r.append(3.0 - hit[3] if hit[0] else np.nan)
        r = np.array(r)
        return np.where(np.isnan(r), np.nanmedian(r), r)

    def collar(self):
        """Nine heavy plates in an arc round the rear of the mane, each a little out of line with the next, a blunt spike on each (one bent
        over, one snapped off); under them a padded leather gorget that runs from the steel down on to the hair."""
        b = self.rigid(V(CX, 4.35, -1.05), self.neck_skin, 60)
        r = np.random.default_rng(4)
        w, h = self.COLLAR
        a = np.linspace(10, 170, 10)
        for i in range(9):
            o, k = 0.022 * (1 if i % 2 else -1) + r.uniform(-0.008, 0.008), 1.0 + 0.10 * (i % 2)
            rows = []
            for q in (a[i] - 2.2, (a[i] + a[i + 1]) / 2, a[i + 1] + 2.2):
                p, d, back = self.fan(q, self.round_mane(q) + o, self.SIT)
                rows.append([p + d * w * k * x + back * h * k * z for x, z in ((-1, -0.25), (-0.75, 1), (0.55, 1), (1, 0.2), (0.75, -1), (-0.55, -1))])
            rows = np.array(rows)
            self.st.grid(f"collar{i}", rows, "warsteel", "collar", b, "Kolnierz", closed=True, uv="norm", share="collar", inside=rows.mean((0, 1)),
                         caps=(rows[0].mean(0), rows[-1].mean(0)))
            self.st.pieces[-1].flat = True
            q = (a[i] + a[i + 1]) / 2 + r.uniform(-1.5, 1.5)
            p, d, back = self.fan(q, self.round_mane(q) + w * 0.8 + o, self.SIT)
            self.spur(f"c{i}", p, d + back * 0.22, (0.32, 0.39, 0.36, 0.41, 0.36, 0.41, 0.36, 0.39, 0.32)[i], 0.100, b, part="Kolnierz", up=back,
                      bend=self.BENT.get(i, 0.0), snap=i in self.SNAPPED)
        t = np.linspace(9, 171, 23)
        r1 = self.round_mane(t)

        def over(off):  # clear of every tip of hair near by
            v = np.array([self.mane_at(t + x, off + y) for x in (-4, -2, 0, 2, 4) for y in (-0.06, 0, 0.06)]).max(0) + 0.035
            return np.minimum(np.maximum(v, np.convolve(np.pad(v, 1, mode="edge"), (0.25, 0.5, 0.25), "valid")), r1 + 0.05)
        a0, a1, a2 = over(0.19), over(0.09), over(-0.01)
        rows = np.array([[self.fan(x, v, o)[0] for x, v in zip(t, vv)] for vv, o in (
            (a0 - 0.13, 0.215), (a0, 0.19), (np.maximum(a1, (a0 + r1) / 2), 0.09), (np.maximum(a2, r1 - 0.02), -0.01), (r1 - 0.03, self.SIT + 0.02))])
        self.st.grid("gorget", rows, "hide", "gorget", b, "Kolnierz", inside=self.HUB + V(0, 0.2, -5), dens=0.9)
        for sd, q in ((1, 9), (-1, 171)):  # the bosses that close its ends
            p, d, back = self.fan(q, self.round_mane(q), self.SIT + 0.09)
            self.disc(f"horn{sd}", p, back + V(sd * 0.35, 0, 0), 0.150, "stud", b, "Kolnierz", dome=0.045)
            self.st.pieces[-1].share = "stud"

    # ------------------------------------------------------------------------------------------------ the ridge
    # start along the croup, length, half span on -X and on +X, how it sits askew
    RIDGE = ((0.03, 0.27, 0.76, 0.70, 0.010), (0.21, 0.29, 0.80, 0.88, 0.035), (0.41, 0.28, 0.86, 0.74, -0.030), (0.60, 0.27, 0.74, 0.70, 0.030), (0.77, 0.23, 0.50, 0.46, -0.015))
    # blows it took: plate -> along it (0 root, 1 lower edge), across (-1..1), depth, radius along and across
    DENTS = {1: ((0.82, -0.36, 0.125, 0.34, 0.15),), 2: ((0.86, 0.40, 0.135, 0.36, 0.17),), 3: ((0.80, -0.30, 0.120, 0.36, 0.18),)}
    CURL = {3: (-1, 0.15), 1: (1, 0.05)}  # plate -> the side whose end is bent up off the rump, how far

    def crupper(self):
        """Five plates from the cantle to the tail, each over the next, with a raised spine and blunt spikes on it and on both hips, beaten
        in, bent, one spike gone; under them the torn crimson cloth."""
        super().crupper()
        self.drop("hipsun", "crup")
        st = self.st
        t = np.array([-1, -0.82, -0.62, -0.46, -0.30, -0.13, 0, 0.13, 0.27, 0.40, 0.53, 0.68, 0.84, 1.0])
        r = np.random.default_rng(21)
        for k, (v0, ln, wl, wr, skew) in enumerate(self.RIDGE):
            wide = np.where(t < 0, wl, wr)
            rag = r.uniform(-0.014, 0.014, len(t))  # no two hand-cut edges run true
            if k == 3:  # a bite out of its lower edge
                rag = rag - 0.075 * np.exp(-((t - 0.55) / 0.10) ** 2)
            rows, nn = [], []
            for a, off in ((1.0, 0.175), (0.74, 0.157), (0.45, 0.130), (0.0, 0.065)) if k in self.DENTS else ((1.0, 0.175), (0.5, 0.135), (0.0, 0.065)):
                keel = 0.075 * np.exp(-(t / 0.13) ** 2)
                cut = -0.13 * np.exp(-(t / 0.20) ** 2) * a if k == 4 else 0.045 * np.clip(1 - np.abs(t) / 0.25, 0, 1) * a
                vv = v0 + ln * a + cut + (skew * t + rag) * a - 0.05 * np.abs(t) ** 3 * a
                o = 0.045 + (off - 0.045) * (1 - 0.70 * np.abs(t) ** 3) + keel
                for x, y, deep, ra, rt in self.DENTS.get(k, ()):
                    o = o + 0.03 * a - deep * np.exp(-((a - x) / ra) ** 2 - ((t - y) / rt) ** 2) + 0.022 * np.exp(-((np.hypot((a - x) / ra, (t - y) / rt) - 1.5) / 0.35) ** 2)
                for _, y, deep, _, rt in self.DENTS.get(k - 1, ()):  # the root under a dent goes down with it
                    o = o - 0.06 * (1 - a) * np.exp(-((t - y) / (rt * 1.5)) ** 2)
                if k in self.CURL:
                    s, up = self.CURL[k]
                    o = o + up * smooth(0.62, 1.0, t * s) * (0.15 + 0.85 * a ** 2)
                p, n = self.cr(np.minimum(vv, 1.0), t * wide, np.maximum(o, 0.045))
                rows.append(p)
                nn.append(n)
            rows, nn = B.beaded(np.array(rows), np.array(nn))
            st.plate(f"ridge{k}", rows, "warsteel", "ridge%d" % k, self.b_croup, "Zad", nn, thick=0.095, roll=0.012, sides="blr", dens=1.15)
            for j, (tt, h, rr) in enumerate(((0.0, (0.34, 0.36, 0.34, 0.28, 0)[k], 0.100), (-0.64, (0, 0, 0.33, 0.24, 0)[k], 0.095), (0.64, (0, 0.31, 0.36, 0.24, 0)[k], 0.095))):
                if not h:
                    continue
                vv = v0 + ln * 0.70
                w = wl if tt < 0 else wr
                p, n = self.cr(vv, tt * w, 0.15 + 0.07 * (j == 0))
                q, _ = self.cr(vv + 0.1, tt * w, 0.15)
                self.spur(f"r{k}{j}", p, n + unit(q - p) * 0.55, h, rr, self.rigid(p, self.croup_skin), f"ridge{k}", up=unit(q - p),
                          snap=(k, j) == (1, 2), bend={(2, 1): 0.20, (1, 0): -0.12}.get((k, j), 0.0))

    # ------------------------------------------------------------------------------------------------ shoulders
    def pauldrons(self):
        """Four lames a shoulder, square-cut, spikes on the upper two. On the ODD side the top lame is another armour's: larger, cut
        slantwise, ribbed, stapled and patched, without spikes."""
        st = self.st
        for sd in (-1, 1):
            q = np.linspace(-1, 1, 9)
            for k, (yt, yl, z0, z1) in enumerate(self.PAULD):
                odd = k == 0 and sd == self.ODD
                z = (z0 + z1) / 2 + (z1 - z0) / 2 * q
                rows = []
                for a, off in ((0.0, 0.13), (0.45, 0.10), (1.0, 0.045)) if k else ((0.0, 0.165 if odd else 0.145), (0.34, 0.165 if odd else 0.15), (0.68, 0.14), (1.0, 0.02)):
                    lo = yl + (0.09 * np.abs(q) ** 5 - 0.012 * np.cos(q * 9 + k) if not odd else -0.11 + 0.07 * q)
                    lo = lo + (0.16 * smooth(0.3, 1.0, q) if k == 0 else 0)
                    hi = yt - (0.0 if k else 0.36) * np.abs(q) ** 2 - (0.24 * smooth(0.45, 1.0, -q) if k == 1 else 0)
                    rows.append(self.sh(sd, lo + (hi - lo) * a, z, off + 0.05 * smooth(0.35, 0.8, -q) * (k == 1))[0])  # (clear of the chest flap)
                rows = np.array(rows)
                low = self.even(rows[: 3 if k else 2], sd)
                rows = np.concatenate([low, rows[len(low):]])
                if k == 0:  # as on the sun set: clear of the leather behind it, its rear edge closed in on the body
                    rows[1:, :, 0] += sd * 0.045 * smooth(-0.1, 0.5, q) * np.array([0.6, 1.0, 1.0])[:, None]
                    rows[:, -1, 0] = sd * np.minimum(rows[:, -1, 0] * sd, self.sh(sd, rows[:, -1, 1], rows[:, -1, 2], 0.03)[0][:, 0] * sd + 0.02)
                    rows[:, -2, 0] = rows[:, -2, 0] * 0.8 + rows[:, -1, 0] * 0.2
                nn = L.grid_normals(rows, V(sd, 0.2, 0))
                at, n = rows[1, 4], nn[1, 4]
                spots = [] if k > 1 or sd == self.ODD else [(rows[1, i] * 0.7 + rows[2 if k == 0 else 0, i] * 0.3, nn[1, i], h) for i, h in (((2, 0.22), (4, 0.26), (6, 0.22)) if k == 0 else ((3, 0.18), (5, 0.18)))]
                rows, nn = B.beaded(rows, nn)
                b = self.rigid(at - n * 0.1, self.shoulder_skin if k else self.pads, 40)
                if k == 0:
                    b = self.bending(b, L.surface_bind(st, self.pads, 60), 3.30, 3.72, 0.7)
                st.plate(f"lame{k}{sd}", rows[:, ::-sd], "warsteel", "odd" if odd else "pauld%d" % k, b, "Naramienniki", nn[:, ::-sd], thick=0.055,
                         roll=0.014, sides="blr" if k else "tblr", dens=1.15)
                for j, (p, m, h) in enumerate(spots):
                    self.spur(f"s{k}{j}{sd}", p, m + V(0, 0.15, 0), h, 0.082, b, f"lame{k}{sd}")
            z = np.linspace(-1.86, -1.10, 13)
            w = np.abs(np.modf(np.arange(13) / 2)[0]) * 2
            r = np.random.default_rng(6)
            rows = np.array([self.sh(sd, y + (j * (0.05 * r.uniform(-1, 1, 13))), z, o + 0.03 * w * j)[0] for y, o, j in ((1.94, 0.085, 1), (2.32, 0.05, 0))])
            mid = rows.reshape(-1, 3).mean(0)
            st.plate(f"lappet{sd}", rows[:, ::-sd], "canvas", "lappet", self.rigid(mid, self.shoulder_skin, 40), "Naramienniki", V(sd, 0, 0), thick=0.02, sides="b", dens=1.0)

    # ------------------------------------------------------------------------------------------------ chest, head, legs
    def breast(self):
        """Two plates under the beard of the mane, the upper over the lower, square-shouldered; three blunt spikes along the upper;
        leather from them to the shoulders."""
        st = self.st
        a = np.linspace(-74, 74, 17)
        org = V(CX, 0, -1.55)

        def way(aa):
            return np.stack([np.sin(np.radians(aa)), 0 * aa, -np.cos(np.radians(aa))], -1)

        def rise(aa):
            return 0.50 * (np.abs(aa) / 80) ** 1.5
        r = np.array([max((self.ch(yy + d, x)[0] - org)[[0, 2]] @ w[[0, 2]] for d in (-0.08, 0, 0.08)) for yy, x, w in zip(2.42 + rise(a), a, way(a))])
        fit = np.polyval(np.polyfit(a, r, 4), a)
        R = fit + 0.6 * max(0.0, (r - fit).max())

        def line(aa, dy, off):
            return org + way(aa) * (np.interp(aa, a, R) + off)[:, None] + V(0, 1, 0) * (2.42 + rise(aa) + dy)[:, None]
        sink = -0.05 + 0.08 * smooth(26, 44, np.abs(a))
        st.plate("breaststrap", np.array([line(a, -0.10 - 0.18 * smooth(66, 48, np.abs(a)), sink), line(a, 0 * a + 0.10, sink)]), "hide", "strap", self.b_chest, "Napiersnik",
                 np.stack([way(a)] * 2) + V(0, 0.1, 0), thick=0.04, sides="tb")
        b = self.rigid(line(np.array([0.0]), np.zeros(1), 0.0)[0], self.chest_skin, 40)
        b = self.bending(b, L.surface_bind(st, self.chest_skin, 60), 2.55, 2.95, 0.6)
        for name, span, top, low, o0 in (("breastlow", 33, lambda q: -0.02 + 0 * q, lambda q: -0.50 + 0.16 * q ** 4 + 0.05 * np.cos(q * 7), 0.050),
                                         ("breastplate", 42, lambda q: 0.20 + 0.12 * q ** 2, lambda q: -0.19 + 0.10 * q ** 5, 0.105)):
            s = np.linspace(-1, 1, 11)
            aa, q = s * span, np.abs(s)
            t, u = top(q), low(q)
            rows = np.array([line(aa, u + (t - u) * f, o0 + 0.03 * math.sin(math.pi * f) + 0.03 * np.exp(-(q / 0.5) ** 2) - 0.015 * (f == 0) + 0.05 * f * smooth(0.45, 0.9, q)) for f in (0, 0.5, 1.0)])
            nn = np.stack([way(aa)] * 3) + V(0, 0.05, 0)
            rows, nn = B.beaded(rows, nn)
            st.plate(name, rows, "warsteel", "breast" if name == "breastplate" else "breast2", b, "Napiersnik", nn, thick=0.06, roll=0.012, dens=1.3)
        for j, x in enumerate((-22, 0, 22)):
            p = line(np.array([1.0 * x]), np.array([0.045]), 0.15)[0]
            self.spur(f"b{j}", p, way(np.array([1.0 * x]))[0] + V(0, 0.10, 0), 0.24 if x == 0 else 0.20, 0.085, b, "breastplate")
        for sd in (-1, 1):
            for j, x in enumerate((52, 64)):
                p = line(np.array([x * sd * 1.0]), np.zeros(1), 0.045 if j == 0 else 0.095)[0]
                self.disc(f"plaque{sd}{j}", p, way(np.array([x * sd * 1.0]))[0] + V(0, 0.1, 0), 0.085, "stud", self.rigid(p, self.chest_skin, 20), "Napiersnik", th=0.03, dome=0.03, dens=1.0)
                st.pieces[-1].share = "stud"

    def mask(self):
        """A plain steel browband, broad over the brow, with a nose piece and one stub; from its ends a riveted strap runs down behind the
        eyes and into the mane. Eyes and ears are free."""
        st, b = self.st, self.b_head
        s = np.array([0.10, 0.24, 0.42, 0.56, 0.68, 0.80, 0.90])
        hw = np.array([0.11, 0.19, 0.17, 0.26, 0.60, 0.64, 0.36])
        t = np.linspace(-1, 1, 9)
        drop = np.array([0, 0, 0, 0, -0.03, -0.05, 0.0])[:, None] * np.abs(t)[None] ** 2
        P0, N = self.fc(s[:, None] + drop, hw[:, None] * t[None], 0.035)
        P0 = P0 + N * (0.03 * np.exp(-(t / 0.3) ** 2))[None, :, None]
        st.plate("mask", P0, "warsteel", "face", b, "Maska", N, thick=0.045, roll=0.01, dens=1.5)
        p, n = self.fc(0.75, 0.0, 0.075)
        self.spur("m", p, n + V(0, 0.55, 0), 0.25, 0.085, b, "mask")
        m = st.m
        skin = L.BVHTree.FromPolygons(m.pos.tolist(), m.faces.tolist())
        for sd in (-1, 1):
            j = 0 if sd < 0 else -1
            mid, r = [(P0[5, j] * 0.88 + P0[5, 4] * 0.12 + N[5, j] * 0.030, N[5, j])], 0.6
            for y, a in self.CHEEK:
                d = V(math.sin(math.radians(a)) * sd, 0, -math.cos(math.radians(a)))
                o = V(CX, y, -1.95)
                hit = skin.ray_cast(L.Vector((o + d * 2).tolist()), L.Vector((-d).tolist()), 2.0)
                r = min(2 - hit[3], 0.74) if hit[0] else r  # (behind the cheek it goes in under the mane)
                mid.append((o + d * (r + 0.035), d))
            c, nn = np.array([x for x, _ in mid]), np.array([x for _, x in mid])
            run = unit(np.gradient(c, axis=0))
            side = unit(np.cross(run, nn))
            rows = np.array([c - side * 0.055, c + side * 0.055])
            st.plate(f"cheek{sd}", rows, "hide", "strap", b, "Maska", np.stack([nn] * 2), thick=0.03, sides="tb", dens=1.2)
            self.disc(f"cheekstud{sd}", c[0] + nn[0] * 0.02, nn[0], 0.075, "stud", b, "Maska", th=0.025, dome=0.025, dens=1.0)
            st.pieces[-1].share = "stud"

    CHEEK = ((4.46, 47), (4.31, 54), (4.19, 59), (4.08, 64), (3.98, 72))  # the cheek strap: height, degrees round the head from its nose

    def greaves(self):
        DesertLion.greaves(self)
        st = self.st
        for sd in (-1, 1):
            sh, _ = self.limb(sd, True)
            b = next(st.binds[id(p)] for p in st.pieces if p.name == f"greave{sd}True")
            q = np.linspace(-1, 1, 7)
            top, low = 0.95 - 0.13 * q ** 2, 0.66 + 0.06 * np.abs(q)
            rows = np.array([sh.at(low + (top - low) * f, (0.165 * q * (1 - 0.12 * f)) % 1.0, o) for f, o in ((0, 0.125), (0.45, 0.145), (1.0, 0.105))])
            st.plate(f"greavetop{sd}", rows, "warsteel", "knee", b, "Nagolenniki", L.grid_normals(rows, V(0, 0.1, -1)), thick=0.05, share="knee", dens=1.2)

    def fitted(self, baked, frames):
        super().fitted(baked, frames)
        b, names = baked, [p.name for p in self.st.pieces]
        me = b.ob.data
        me.calc_loop_triangles()
        tri = np.array([tuple(q.vertices) for q in me.loop_triangles])
        for n, (host, p, d) in self.seats.items():  # every spike back on its finished plate, with that very spot's weights
            T = tri[(b.piece[tri[:, 0]] == names.index(host)) & ~b.turned[tri].any(1)]
            bv = L.BVHTree.FromPolygons(b.rest.tolist(), T.tolist())
            at, _, i, _ = bv.ray_cast(L.Vector((p + d * 0.5).tolist()), L.Vector((-d).tolist()), 1.2)
            k = np.nonzero(b.piece == names.index(n))[0]
            if at is None:
                at, _, i, _ = bv.find_nearest(L.Vector(p.tolist()))
            b.rest[k] += np.array(at) - p
            w = 1 / (np.linalg.norm(b.rest[T[i]] - np.array(at), axis=1) + 1e-3)
            b.W[k] = (b.W[T[i]] * (w / w.sum())[:, None]).sum(0)
        L.set_points(b.ob, b.rest)

    def finish(self, paths):
        """Nothing: every steel part has the one slot already."""

    def signature(self):
        self.banners()  # first: pieces that share a canvas take the size of the first one
        self.collar()
        self.pauldrons()
        self.breast()
        self.mask()
        self.greaves()
        self.crupper()

    def build(self):
        st = super().build()
        for p in st.pieces:
            if p.name.startswith("rug"):  # its lower front corner is cut back too: the elbow came out through it in the gallop
                for row in p.rows:
                    for q in row:
                        q.y -= 0.22 * smooth(0.0, -0.30, -q.y) * smooth(2.75, 2.60, q.z)
            if p.slot in ("ivory", "sungold", "brassp", "nail"):
                p.slot = "warsteel"
        return st


CLOSE = [("zlamana lanca", 165, 14, (2.02, 5.30, 1.85), 1.5), ("druga lanca", 195, 14, (-1.92, 5.45, 1.85), 1.5), ("mocowanie choragwi", 165, 12, (1.35, 2.95, 1.2), 2.0),
         ("grzbiet z plyt", 150, 30, (0.1, 3.3, 1.5), 3.2), ("choragwie", 172, 16, (0.05, 4.3, 1.3), 5.8), ("kolnierz i maska", 30, 12, (0, 4.3, -1.9), 3.6),
         ("naramiennik", 275, 10, (-1.0, 2.8, -1.5), 2.3), ("naprawiony naramiennik", 75, 10, (1.0, 2.8, -1.5), 2.3),
         ("siodlo i strzemie", 90, 14, (0.6, 3.5, 0.2), 2.8), ("napiersnik", 10, 4, (0.08, 2.5, -2.4), 2.4), ("nagolennik", 60, 10, (0.9, 0.9, -1.5), 1.8)]

if __name__ == "__main__":
    lew_board.NOT_WORN += ("Choragwie", "Kolnierz", "Kolce")
    B.run(WarLion, styles, "gear_mountskin_lion_war", "Lew Wojenny", "art/mounts/gear/gear_mountskin_lion_war.glb", "v2", icon=8.2, close=CLOSE, beside="przy choragwiach")
