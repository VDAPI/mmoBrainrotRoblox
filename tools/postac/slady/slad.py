"""Paints the frames of klatki.luau over the plates of tlo.py as the engine blends them: every piece with its own texture
from art/vfx, hidden behind the figure and the ground, LightEmission between covering and adding. No bloom (the game has
some, so what glows here glows a little more there).

    from slad import Plate, paint
    paint(Plate("plates/x.npz"), frame) -> PIL image
"""
import json
import math
import os

import numpy as np
from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MANIFEST = {r["key"]: r for r in json.load(open(f"{REPO}/art/vfx/manifest.json"))["textures"]}
SCENE = {"noc": np.array([0.2, 0.24, 0.36]), "dzien": np.array([1.0, 0.98, 0.92]), "garderoba": np.array([0.9, 0.88, 0.85])}
SS = 2  # samples a pixel, either way
_mips = {}


def lin(v):
    v = np.asarray(v, dtype=np.float32)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def mips(key):
    """The texture and its halves: premultiplied, linear."""
    if key not in _mips:
        t = np.asarray(Image.open(f"{REPO}/art/vfx/{MANIFEST[key]['file']}").convert("RGBA"), dtype=np.float32) / 255
        t = np.dstack([lin(t[:, :, :3]) * t[:, :, 3:], t[:, :, 3]])
        out = [t]
        while min(out[-1].shape[:2]) > 8:
            a = out[-1]
            h, w = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
            out.append(a[:h, :w].reshape(h // 2, 2, w // 2, 2, 4).mean((1, 3)))
        _mips[key] = out
    return _mips[key]


class Plate:
    def __init__(self, path, res=None):
        d = np.load(path)
        rgb, depth = d["rgb"], d["depth"]
        self.rgb = np.repeat(np.repeat(rgb, SS, 0), SS, 1)
        self.depth = np.repeat(np.repeat(depth, SS, 0), SS, 1)
        self.focal, self.m = float(d["focal"]) * SS, d["cam"]
        self.cam, self.eye = np.linalg.inv(d["cam"]), d["cam"][:3, 3]
        self.right, self.up = d["cam"][:3, 0], d["cam"][:3, 1]
        name = os.path.basename(path)
        self.sky = "garderoba" if "garderoba" in name else "noc" if "_noc" in name else "dzien"

    def project(self, q):
        """Pixels and depth of Blender points (n, 3)."""
        c = q @ self.cam[:3, :3].T + self.cam[:3, 3]
        h, w = self.depth.shape
        z = np.maximum(1e-3, -c[:, 2])
        return w / 2 + c[:, 0] / z * self.focal, h / 2 - c[:, 1] / z * self.focal, -c[:, 2]


def world(p):
    """The root's frame of the game -> Blender."""
    return np.array([-p[0], p[2], p[1] + 1.0])


def turn(v):
    return np.array([-v[0], v[2], v[1]])


def shape(plate, piece):
    """A piece as a parallelogram: its middle, its sides along U and along V (Blender), the span of U, of V."""
    kind = piece["k"]
    if kind == "quad" and piece.get("face"):  # it turns about its own height to the camera
        side = plate.right * (1 if plate.right @ turn(piece["a"]) >= 0 else -1)
        down, lean = turn(piece["b"]), piece.get("tilt") or 0  # it leans round its foot
        foot, high = world(piece["p"]) + down / 2, np.linalg.norm(down)
        up = np.array([0, 0, 1.0])
        down = -(up * math.cos(lean) + side * math.sin(lean)) * high
        side = side * math.cos(lean) - up * math.sin(lean)
        return foot - down / 2, side * piece["width"], down, (0, 1), (0, 1)
    if kind == "quad" and piece.get("sail"):  # TrailWalk.sail
        q = piece["sail"]
        along, right, foot = turn(piece["a"]), turn(q["right"]), world(q["foot"])
        normal = np.cross(right, along / np.linalg.norm(along))
        eye = plate.eye - foot
        t = min(1, max(0, (75 - math.degrees(math.atan2(eye @ normal, eye @ right))) / 12))
        lean = math.radians(q["lean"] + (86 - q["lean"]) * t * t * (3 - 2 * t))
        up = right * math.cos(lean) + normal * math.sin(lean)
        wide = min(q["width"], q["high"] / math.sin(lean)) * q.get("share", 1)
        return foot + up * wide / 2, along, -up * wide, piece["u"], (0, 1)
    if kind == "quad":
        return world(piece["p"]), turn(piece["a"]), turn(piece["b"]), piece.get("u") or (0, 1), (0, 1)
    if kind == "line":  # turned to the camera about its own line
        a, b = world(piece["from"]), world(piece["to"])
        along = b - a
        side = np.cross(along, plate.eye - (a + b) / 2)
        n = np.linalg.norm(side)
        if n < 1e-6:
            return None
        if (piece.get("tex") and not piece.get("shard")) or piece.get("soft"):  # one band in pieces: they overlap where it bends
            along = along * 1.4
        return (a + b) / 2, along, side / n * piece["width"], piece.get("u") or (0, 1), (0, 1)
    size, roll = piece["size"], piece.get("roll") or 0
    if kind == "ground":
        x, y = np.array([1.0, 0, 0]), np.array([0, -1.0, 0])
    else:
        x, y = plate.right, -plate.up
    c, s = math.cos(roll), math.sin(roll)
    p = world(piece["p"])
    if kind == "ground":
        p[2] = max(p[2], -2.223 + 0.03)
    wide = 2.0 ** -(piece.get("squash") or 0)  # ParticleEmitter.Squash: below 0 wider and lower
    return p, (x * c + y * s) * size * wide, (y * c - x * s) * size / wide, (0, 1), (0, 1)


def paint(plate, frame, only=None):
    img = plate.rgb.copy()
    h, w = plate.depth.shape
    todo, tails = [], np.zeros_like(img)
    for piece in frame["pieces"]:
        if piece["seen"] <= 0.01 or (only and not only(piece)):
            continue
        made = shape(plate, piece)
        if made:
            low = piece["k"] == "ground" or (piece["k"] == "quad" and abs(turn(piece["b"])[2]) < 0.3 * np.linalg.norm(piece["b"]))
            low = low and not piece.get("front")  # what comes nearer to the camera lies over the strips
            todo.append((0 if low else 1, (piece.get("front") or 0) - np.linalg.norm(made[0] - plate.eye), len(todo), piece, made))
    for low, _, _, piece, (mid, a, b, (u0, u1), (v0, v1)) in sorted(todo, key=lambda t: t[:3]):
        corners = np.array([mid - a / 2 - b / 2, mid + a / 2 - b / 2, mid + a / 2 + b / 2, mid - a / 2 + b / 2])
        px, py, pz = plate.project(corners)
        if pz.min() < 0.5:
            continue
        x0, x1 = max(0, int(px.min()) - 1), min(w, int(px.max()) + 2)
        y0, y1 = max(0, int(py.min()) - 1), min(h, int(py.max()) + 2)
        if x0 >= x1 or y0 >= y1:
            continue
        ii, jj = np.meshgrid(np.arange(x0, x1) + 0.5 - w / 2, h / 2 - np.arange(y0, y1) - 0.5)
        rays = np.stack([ii, jj, np.full_like(ii, -plate.focal)], -1) @ plate.m[:3, :3].T
        normal = np.cross(a, b)
        size = np.linalg.norm(normal)
        if size < 1e-9:
            continue
        normal /= size
        facing = rays @ normal
        k = np.where(np.abs(facing) > 1e-9, ((mid - plate.eye) @ normal) / np.where(facing == 0, 1e-9, facing), -1)
        rel = plate.eye + rays * k[:, :, None] - mid
        # u, v of the parallelogram
        aa, bb, ab = a @ a, b @ b, a @ b
        det = aa * bb - ab * ab
        ra, rb = rel @ a, rel @ b
        s, t = (ra * bb - rb * ab) / det + 0.5, (rb * aa - ra * ab) / det + 0.5
        if piece.get("taper") is not None:  # it narrows towards its end
            hold = 1 if piece.get("sail") else 0.5  # a sail keeps its foot down
            t = (t - hold) / (1 + (piece["taper"] - 1) * np.clip(s, 0, 1)) + hold
        if piece.get("tex") and piece.get("tip") is not None:
            t = (t - 0.5) / (1 + (piece["tip"] - 1) * np.clip(s, 0, 1)) + 0.5
        inside = (k > 0) & (s >= 0) & (s < 1) & (t >= 0) & (t < 1) & (k * plate.focal < plate.depth[y0:y1, x0:x1] + 0.02 + (piece.get("near") or 0))
        if not inside.any():
            continue
        cover = piece["seen"]
        if piece.get("tex") and (piece["k"] != "line" or piece.get("shard")):
            levels = mips(piece["tex"])
            wide = max(np.hypot(px[1] - px[0], py[1] - py[0]), np.hypot(px[2] - px[3], py[2] - py[3])) / max(1e-6, abs(u1 - u0))
            tall = max(np.hypot(px[3] - px[0], py[3] - py[0]), np.hypot(px[2] - px[1], py[2] - py[1]))
            shrink = min(levels[0].shape[1] / max(1, wide), levels[0].shape[0] / max(1, tall))
            tex = levels[int(np.clip(round(math.log2(max(1, shrink))), 0, len(levels) - 1))]
            th, tw = tex.shape[:2]
            fu = (u0 + (u1 - u0) * s) * tw - 0.5
            fv = np.clip(t * th - 0.5, 0, th - 1)
            iu, iv = np.floor(fu).astype(int), np.floor(fv).astype(int)
            du, dv = (fu - iu)[:, :, None], (fv - iv)[:, :, None]
            iv1 = np.minimum(iv + 1, th - 1)
            if "u" in piece:
                a0, a1 = iu % tw, (iu + 1) % tw
            else:
                a0, a1 = np.clip(iu, 0, tw - 1), np.clip(iu + 1, 0, tw - 1)
            at = (np.clip(iv, 0, th - 1), iv1)
            texel = (tex[at[0], a0] * (1 - du) + tex[at[0], a1] * du) * (1 - dv) + (tex[at[1], a0] * (1 - du) + tex[at[1], a1] * du) * dv
        else:
            edge = np.ones_like(s)
            if piece.get("tex") or piece.get("soft"):  # the soft band (trailSoft)
                edge = np.clip(1 - np.abs(t * 2 - 1), 0, 1) ** 1.3
            elif piece.get("tip") is not None:  # it narrows and goes out towards its end
                share = 1 + (piece["tip"] - 1) * s
                edge = (np.abs(t * 2 - 1) < share) * share
            texel = np.dstack([edge, edge, edge, edge]).astype(np.float32)
        if piece.get("tex") and piece.get("tip") is not None:
            texel = texel * (1 + (piece["tip"] - 1) * np.clip(s, 0, 1))[:, :, None]
        if piece.get("over") or piece.get("rims"):  # TrailPieces.along
            s0, s1 = piece.get("over") or (1, 1)
            e0, e1, r0, r1 = piece.get("rims") or (1, 1, 1, 1)
            much = (s0 + (s1 - s0) * s) * (r0 + (1 - r0) * np.clip(s / e0, 0, 1)) * (r1 + (1 - r1) * np.clip((1 - s) / e1, 0, 1))
            texel = texel * much[:, :, None]
        light = piece["infl"] * SCENE[plate.sky] + (1 - piece["infl"])
        alpha = (texel[:, :, 3] * inside * cover)[:, :, None]
        color = texel[:, :, :3] * (inside * cover)[:, :, None] * lin(piece["color"]) * light * piece["bright"]
        if piece.get("soft") or (piece["k"] == "line" and piece.get("tex") and not piece.get("shard")):  # one Trail in pieces: where two of them meet the light does not add up
            np.maximum(tails[y0:y1, x0:x1], color, out=tails[y0:y1, x0:x1])
            continue
        area = img[y0:y1, x0:x1]
        area[:] = np.minimum(1.0, area * (1 - alpha * (1 - piece["light"])) + color)
    img = np.minimum(1.0, img + tails)
    out = img.reshape(h // SS, SS, w // SS, SS, 3).mean((1, 3))
    return Image.fromarray((srgb(out) * 255 + 0.5).astype(np.uint8))
