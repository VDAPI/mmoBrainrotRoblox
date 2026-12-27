"""An aura's particles over the plates of tlo.py, as the engine draws them: the layers of Data/CosmeticStyles (dumped by
tools/icons/cosmetic_styles.luau) with their own Rate, Lifetime, Size, Transparency, Drag and Acceleration, the keypoints
Util/CosmeticLook sets, art/vfx's textures and flipbooks, hidden behind the figure, blended by LightEmission. No bloom.
`preview` = the wardrobe (Vfx/PreviewFx): decals lit by the viewport, a turning scrap narrowed by hand.

    from aura import Aura, Plate
    Aura("new.json", "aura_gold").draw(Plate("plates/x.npz"), t=1.0) -> PIL image
"""
import json
import math
import os
import random

import numpy as np
from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MANIFEST = {r["key"]: r for r in json.load(open(f"{REPO}/art/vfx/manifest.json"))["textures"]}
STILL = {"fire": "flame", "smoke": "dust", "leaf": "leafOne", "debris": "dust", "foil": "foilOne"}
SCENE = {"noc": np.array([0.2, 0.24, 0.36]), "dzien": np.array([1.0, 0.98, 0.92])}  # what a lit particle gets
PAINTED = ("foil", "foilOne")  # Data/VfxTextures `painted`
_textures = {}


def lin(v):
    v = np.asarray(v, dtype=np.float32)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])


def texture(key, frame=0):
    if (key, frame) not in _textures:
        row = MANIFEST[key]
        img = Image.open(f"{REPO}/art/vfx/{row['file']}").convert("RGBA")
        if row["grid"]:
            n = int(row["grid"][0])
            s = img.size[0] // n
            img = img.crop((frame % n * s, frame // n * s, frame % n * s + s, frame // n * s + s))
        if img.size[0] != img.size[1]:  # a particle is a square: the engine stretches the picture over it
            img = img.resize((max(img.size),) * 2, Image.BICUBIC)
        _textures[key, frame] = img
    return _textures[key, frame]


class Plate:
    def __init__(self, path):
        d = np.load(path)
        self.rgb, self.depth, self.focal = d["rgb"], d["depth"], float(d["focal"])
        self.cam = np.linalg.inv(d["cam"])
        self.sky = "garderoba" if "garderoba" in path else "noc" if "_noc_" in path else "dzien"
        m = d["cam"][:3, :3]
        self.right, self.up, self.to = m[:, 0], m[:, 1], m[:, 2]

    def project(self, p):
        x, y, z = p
        q = self.cam @ np.array([-x, z, y + 1, 1.0])
        h, w = self.depth.shape
        return w / 2 + q[0] / -q[2] * self.focal, h / 2 - q[1] / -q[2] * self.focal, -q[2]


def glint(turns, t):
    """CosmeticStyles.glint."""
    n = math.floor(t * turns)
    u = t * turns - n
    return max(0, min((u - 0.36) / 0.2, (0.76 - u) / 0.2)) * (1 if n % 2 == 0 else 0.35)


def smear(keys, t):
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            return x + (y - x) * (t - a) / max(1e-6, b - a)
    return keys[-1][1]


class Aura:
    def __init__(self, styles, id_, seed=3, stand=None):
        data = json.load(open(styles))
        entry = next(c for c in data["cosmetics"] if c["id"] == id_)
        self.H, self.layers = data["heights"], [dict(x) for x in entry["style"]["layers"]]
        self.c = (rgb(entry["color"]), rgb(entry["color2"]))
        self.seed, self.stand = seed, stand or {}

    def alive(self, t, run=False, preview=False):
        """The particles at `t` seconds: (layer, share of life, position in the root's frame, size, roll)."""
        out = []
        for i, l in enumerate(self.layers):
            n0, n1 = math.floor((t - l["life"][1] - 1) * l["rate"]), math.ceil(t * l["rate"])
            for n in range(n0, n1 + 1):
                rng = random.Random(f"{self.seed}/{i}/{n}")
                # the big scrap's first flight starts at 0.6 s of the strip
                age = t - (n + (0.2 if l["rate"] < 0.5 else 0.0)) / l["rate"]
                life = rng.uniform(*l["life"])
                if not 0 <= age < life:
                    continue
                speed = l["speed"] * (1 if l.get("even") else rng.uniform(0.5, 1))
                ring, a = l.get("ring") or 0, rng.uniform(0, math.tau)
                at, turn = l["at"], rng.uniform(0, math.tau)
                axis = {"up": (0, 1, 0), "down": (0, -1, 0), "back": (0, 0, 1), "right": (1, 0, 0)}.get(l["dir"], (0, 1, 0))
                if l["spread"] >= 180:
                    c = rng.uniform(-1, 1)
                    axis = (math.cos(turn) * math.sqrt(1 - c * c), c, math.sin(turn) * math.sqrt(1 - c * c))
                if at == "shell":
                    p = (math.cos(a) * ring, rng.uniform(*l["span"]), math.sin(a) * (l.get("deep") or ring))
                    axis = (math.cos(a), 0, math.sin(a))
                elif at == "back":
                    p = tuple(self.H["back"])
                elif at in ("head", "feet", "above"):
                    d = ring if l.get("edge") else ring * math.sqrt(rng.random())
                    p = (math.cos(a) * d, self.H[at], math.sin(a) * d)
                else:
                    p = (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.5, 0.5))
                k = (l.get("drag") or 0) * math.log(2)
                g = (1 - math.exp(-k * age)) / k if k else age
                fall = (age - g) / k if k else age * age / 2
                shift = l.get("shift") or (0, 0, 0)
                pos = [p[j] + shift[j] + axis[j] * speed * g for j in range(3)]
                pos[1] += l["rise"] * fall
                if run and not l.get("locked"):
                    pos[2] += 16 * age  # left behind in the world
                u = age / life
                vary = l.get("vary") or 0
                size = l["size"][0] + (l["size"][1] - l["size"][0]) * u + rng.uniform(-vary, vary)
                tilt = l.get("tilt")
                first = rng.uniform(0, math.tau) if tilt is None else math.radians(rng.uniform(-tilt, tilt))
                roll = first + math.radians((l.get("spin") or 0) * rng.uniform(-1, 1)) * age
                out.append((l, u, pos, size, roll))
        return out

    def fade(self, l, u, preview):
        a, b = l["alpha"]
        if l.get("flat"):
            hold = l.get("hold")
            keys = [(0, 1), (0.15, a)] + ([(hold or 0.6, a)] if hold or preview else []) + [(1, 1 if preview else b)]
        elif preview:
            keys = [(0, a), (l.get("hold") or 0, a), (1, b)]
        else:
            keys = [(0, min(1, a + 0.4)), (0.12, a)] + ([(l["hold"], a)] if l.get("hold") else []) + [(1, b)]
        return smear(keys, u)

    def tint(self, l, u, painted, preview):
        c1, c2 = self.c
        if l.get("tone"):
            return rgb(l["tone"])
        if painted and not preview:
            return c2
        if l["color"] == 2:
            return c2
        share = u if l["color"] == 3 else 0
        if l.get("turns"):  # CosmeticStyles PAINTED_REST, PLAIN_FLASH
            share = 0.7 + 0.3 * glint(l["turns"], u) if painted else 0.5 * glint(l["turns"], u)
        return c1 + (c2 - c1) * share

    def draw(self, plate, t, run=False):
        preview = plate.sky == "garderoba"
        img = plate.rgb.copy()
        order = []
        for l, u, pos, size, roll in self.alive(t, run, preview):
            x, y, z = plate.project(pos)
            order.append((not l.get("flat"), -z, l, u, pos, size, roll, x, y, z))
        for _, _, l, u, pos, size, roll, x, y, z in sorted(order, key=lambda o: o[:2]):
            cover = 1 - self.fade(l, u, preview)
            s = size / z * plate.focal
            if cover <= 0.01 or s < 0.5:
                continue
            key = l["texture"]
            if preview:
                key = STILL.get(key, key)
            key = self.stand.get(key, key)
            frames = MANIFEST[key]["frames"]
            tex = texture(key, min(frames - 1, int(u * frames)) if frames else 0)
            col = self.tint(l, u, key in PAINTED, preview)
            if preview:
                col = col + (1 - col) * 0.3 * l["light"]
            # premultiplied, so a shrunken scrap keeps its colours at the edge
            t4 = np.asarray(tex, dtype=np.float32) / 255
            src = np.dstack([lin(t4[:, :, :3]) * t4[:, :, 3:], t4[:, :, 3]])
            if l.get("flat"):
                patch, depth, x0, y0 = self.ground(plate, src, pos, size, roll)
            else:
                wide = max(0.2, abs(math.sin(math.pi * l["turns"] * u))) if preview and l.get("turns") else 1
                patch, x0, y0 = stamp(src, x, y, s * wide, s, roll)
                depth = z
            h, w = plate.depth.shape
            ax, ay, bx, by = max(0, x0), max(0, y0), min(w, x0 + patch.shape[1]), min(h, y0 + patch.shape[0])
            if ax >= bx or ay >= by:
                continue
            patch = patch[ay - y0:by - y0, ax - x0:bx - x0]
            if not np.isscalar(depth):
                depth = depth[ay - y0:by - y0, ax - x0:bx - x0]
            seen = (plate.depth[ay:by, ax:bx] > depth)[:, :, None] * cover
            if preview:  # a decal: Ambient + LightColor by its normal, which looks at the camera
                n = plate.to
                shine = max(0.0, float(np.dot(n, np.array([-1, 1, 1]) / math.sqrt(3))))
                lit, emission = np.minimum(1, lin([0.63, 0.59, 0.55]) ** 0.45 + shine * np.array([1, 0.94, 0.86])), 0
            else:
                infl = l["influence"] if l.get("influence") is not None else 1 - l["light"]
                lit, emission = infl * SCENE[plate.sky] + (1 - infl), l["light"]
            a = patch[:, :, 3:] * seen
            area = img[ay:by, ax:bx]
            area[:] = np.minimum(1, area * (1 - a * (1 - emission)) + patch[:, :, :3] * seen * lin(col) * lit)
        return Image.fromarray((srgb(img) * 255 + 0.5).astype(np.uint8))

    def ground(self, plate, src, pos, size, roll):
        """A flat layer: every pixel of its box asks the ground's plane at the layer's height."""
        h, w = plate.depth.shape
        inv = np.linalg.inv(plate.cam)
        eye = inv[:3, 3]
        ii, jj = np.meshgrid(np.arange(w) + 0.5 - w / 2, h / 2 - np.arange(h) - 0.5)
        rays = np.stack([ii, jj, np.full_like(ii, -plate.focal)], -1) @ inv[:3, :3].T
        k = (pos[1] + 1 - eye[2]) / rays[:, :, 2]
        hit = eye + rays * k[:, :, None]
        dx, dy = hit[:, :, 0] + pos[0], hit[:, :, 1] - pos[2]
        n = src.shape[0]
        u, v = ((dx / size + 0.5) * n).astype(int), ((dy / size + 0.5) * n).astype(int)
        ok = (k > 0) & (u >= 0) & (v >= 0) & (u < n) & (v < n)
        out = np.zeros((h, w, 4), dtype=np.float32)
        out[ok] = src[v[ok], u[ok]]
        return out, k * plate.focal, 0, 0

    def budget(self, times):
        """Mean and most particles alive, and the cover of docs/zespol/postac/DODATKI.md (count x size^2 x opacity)."""
        rows = [self.alive(t) for t in times]
        cover = [sum(s * s * (1 - self.fade(l, u, False)) for l, u, _, s, _ in r) for r in rows]
        return sum(map(len, rows)) / len(rows), max(map(len, rows)), sum(cover) / len(cover), max(cover)


def stamp(src, x, y, w, h, roll):
    """The picture `src` at (x, y), w x h pixels, turned: every pixel of its box is an average of 3 x 3 samples of a
    picture first shrunk to about that size."""
    n = src.shape[0]
    small = max(1, int(n / max(w, h, 1) / 1.5))
    if small > 1:
        m = n // small
        src = src[: m * small, : m * small].reshape(m, small, m, small, 4).mean((1, 3))
        n = m
    r = int(math.hypot(w, h) / 2) + 2
    x0, y0 = int(x) - r, int(y) - r
    size = 2 * r + 1
    g = (np.arange(size * 3) + 0.5) / 3
    gx, gy = np.meshgrid(g + x0 - x, g + y0 - y)
    c, s = math.cos(roll), math.sin(roll)
    u = ((gx * c + gy * s) / w + 0.5) * n
    v = ((gy * c - gx * s) / h + 0.5) * n
    ok = (u >= 0) & (v >= 0) & (u < n) & (v < n)
    out = np.zeros((size * 3, size * 3, 4), dtype=np.float32)
    out[ok] = src[v[ok].astype(int), u[ok].astype(int)]
    return out.reshape(size, 3, size, 3, 4).mean((1, 3)), x0, y0
