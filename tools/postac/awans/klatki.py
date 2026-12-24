"""The level-up scenes over the plates of tools/postac/aury/tlo.py (a dressed character in the player's camera, night and day,
and in the wardrobe's window), drawn from klatki.luau's numbers as Vfx/LevelUpFx draws them:
  solid  its shape's faces, Neon a flat colour, the rest lit by the sky, the sun and the scene's light; hidden by depth
  image  art/vfx's picture facing the camera, unlit; flat: the same lying on the ground
  band   its strip (a tile of the texture to a beam), blended by LightEmission
  burst  a ParticleEmitter's particles: Speed, SpreadAngle, Acceleration, Drag, Size and Transparency over their life
No bloom (the game adds its own). In the wardrobe pictures and bands are decals: plain blend, lit by the window's light.

    from klatki import Scene, Plate
    Scene("levelup_runes.json").draw(Plate("noc_gra.npz"), 3) -> PIL image (the 4th moment)
"""
import json
import math
import os
import random

import numpy as np
from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SOLE = -2.223  # the ground in the plates
GLOW = 1.2  # Vfx/LevelUpFx
SKY = {  # what a lit surface gets: from all round, from the sun and from where (Blender's axes)
    "noc": (np.array([0.13, 0.16, 0.25]), np.array([0.3, 0.38, 0.55]), np.array([0.5, 0.7, 0.8])),
    "dzien": (np.array([0.5, 0.54, 0.6]), np.array([0.75, 0.7, 0.6]), np.array([0.45, 0.7, 0.9])),
    "garderoba": (np.array([0.5, 0.46, 0.42]), np.array([0.6, 0.56, 0.5]), np.array([-0.58, 0.58, 0.58])),
}
_pictures = {}


def lin(v):
    v = np.asarray(v, dtype=np.float32)
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def rgb(h):
    return lin(np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]))


def picture(file):
    """Its sizes, each half the last, premultiplied and linear."""
    if file not in _pictures:
        a = np.asarray(Image.open(f"{REPO}/art/vfx/{file}").convert("RGBA"), dtype=np.float32) / 255
        if file in ("smoke.png", "leaf.png"):  # one frame of a flipbook
            n = a.shape[0] // (4 if file == "smoke.png" else 2)
            a = a[:n, :n]
        a = np.dstack([lin(a[:, :, :3]) * a[:, :, 3:], a[:, :, 3]])
        rows = [a]
        while min(rows[-1].shape[:2]) > 4:
            b = rows[-1]
            rows.append((b[::2, ::2] + b[1::2, ::2] + b[::2, 1::2] + b[1::2, 1::2]) / 4)
        _pictures[file] = rows
    return _pictures[file]


class Plate:
    def __init__(self, path):
        d = np.load(path)
        self.rgb, self.depth, self.focal = d["rgb"], d["depth"], float(d["focal"])
        cam = d["cam"]
        self.world = cam
        self.cam = np.linalg.inv(cam)
        self.eye = cam[:3, 3]
        self.sky = next(k for k in SKY if k in os.path.basename(path))
        c = np.array([self.eye[0], self.eye[1], 0])
        c /= np.linalg.norm(c)
        self.axes = np.stack([np.array([-c[1], c[0], 0]), np.array([0, 0, 1.0]), c], 1)  # the scene's x, y, z

    def place(self, p):
        return self.axes @ np.asarray(p, dtype=float) + np.array([0, 0, SOLE])


def turn(pitch, yaw, roll):
    """CFrame.fromEulerAnglesYXZ."""
    cx, sx, cy, sy, cz, sz = math.cos(pitch), math.sin(pitch), math.cos(yaw), math.sin(yaw), math.cos(roll), math.sin(roll)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Y @ X @ Z


def ball():
    pts, faces, n, m = [], [], 36, 18
    for j in range(m + 1):
        for i in range(n):
            a, b = i / n * math.tau, j / m * math.pi
            pts.append((0.5 * math.sin(b) * math.cos(a), 0.5 * math.cos(b), 0.5 * math.sin(b) * math.sin(a)))
    for j in range(m):
        for i in range(n):
            k = (i + 1) % n
            faces.append((j * n + i, j * n + k, (j + 1) * n + k, (j + 1) * n + i))
    return pts, faces


def rod():
    n = 10
    pts = [(0.5 * math.cos(i / n * math.tau), y, 0.5 * math.sin(i / n * math.tau)) for y in (-0.5, 0.5) for i in range(n)]
    return pts, [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]


BOX = ([(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)],
       [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
SPIKE = ([(-0.5, -0.5, -0.5), (0.5, -0.5, -0.5), (0, 0.5, -0.5), (-0.5, -0.5, 0.5), (0.5, -0.5, 0.5), (0, 0.5, 0.5)],
         [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)])
_mesh = json.load(open(f"{REPO}/art/zespol/postac/awans_uklady/lu_crystal.json"))
# one wedge of a spike: the right one, the left one
HALVES = {1: ([(0, -0.5, -0.5), (0.5, -0.5, -0.5), (0, 0.5, -0.5), (0, -0.5, 0.5), (0.5, -0.5, 0.5), (0, 0.5, 0.5)], SPIKE[1]),
          2: ([(-0.5, -0.5, -0.5), (0, -0.5, -0.5), (0, 0.5, -0.5), (-0.5, -0.5, 0.5), (0, -0.5, 0.5), (0, 0.5, 0.5)], SPIKE[1])}
SHAPES = {"ball": ball(), "rod": rod(), "slab": BOX, "spike": SPIKE, "lu_crystal": (_mesh["points"], _mesh["faces"])}


class Scene:
    def __init__(self, path, stand=False, reduced=False, seed=5):
        """stand = before the upload: the stand-in textures, no mesh. reduced = a phone, or another player's."""
        self.d = json.load(open(path))
        self.stand, self.reduced, self.seed = stand, reduced, seed

    def file(self, key):
        return self.d["files"][key]["stand" if self.stand else "file"]

    # --- what there is at a moment: (distance, order, draw) --------------------------------------------------------------
    def draw(self, plate, moment, crop=None):
        d, t = self.d, self.d["times"][moment]
        self.p, self.t = plate, t
        self.view = plate.sky == "garderoba"
        self.img, self.depth = plate.rgb.copy(), plate.depth.copy()
        self.inv = plate.axes
        L = d["light"]
        u = t / d["peak"] if t < d["peak"] else (d["seconds"] - t) / (d["seconds"] - d["peak"])
        self.lamp = (plate.place((L["x"], L["y"], L["z"])), rgb(L["color"]) * L["brightness"] * max(0, min(1, u)) ** 1.5, L["range"])
        if self.view:
            self.lamp = None
        else:
            self.shine()
        solid, clear = [], []
        for a in d["actors"]:
            if self.reduced and a.get("extra"):
                continue
            f = a["frames"][moment]
            if a["kind"] == "solid":
                (solid if f[9] > 0.98 else clear).extend(self.solid(a, f))
            elif a["kind"] == "band":
                clear.extend(self.band(a, f))
            else:
                clear.extend(self.sheet(a, f))
        for i, b in enumerate(d["bursts"]):
            if not (self.reduced and b.get("extra")):
                clear.extend(self.burst(b, i))
        for tri in sorted(solid, key=lambda x: x[0]):
            self.raster(*tri[1:], opaque=True)
        for tri in sorted(clear, key=lambda x: -x[0]):
            self.raster(*tri[1:])
        return Image.fromarray((srgb(self.img) * 255 + 0.5).astype(np.uint8))

    def shine(self):
        """The scene's PointLight on the figure and the ground."""
        at, color, reach = self.lamp
        h, w = self.depth.shape
        ii, jj = np.meshgrid(np.arange(w) + 0.5 - w / 2, h / 2 - np.arange(h) - 0.5)
        k = np.where(np.isfinite(self.depth), self.depth, 1e6) / self.p.focal
        q = np.stack([ii * k, jj * k, -k * self.p.focal], -1) @ self.p.world[:3, :3].T + self.p.eye
        far = np.linalg.norm(q - at, axis=-1)
        fall = np.clip(1 - far / reach, 0, 1) ** 2
        own = np.clip(self.img / (SKY[self.p.sky][0] + 0.6 * SKY[self.p.sky][1]), 0, 0.8)
        self.img += own * fall[:, :, None] * color * 0.6

    def gets(self, at, normal):
        """The light a lit face gets."""
        amb, sun, way = SKY[self.p.sky]
        out = amb + sun * max(0.0, float(normal @ way) / np.linalg.norm(way))
        if self.lamp:
            to = self.lamp[0] - at
            n = np.linalg.norm(to)
            out = out + self.lamp[1] * max(0, 1 - n / self.lamp[2]) ** 2 * (0.35 + 0.65 * max(0.0, float(normal @ to) / (n + 1e-6)))
        return out

    def solid(self, a, f):
        x, y, z, pitch, yaw, roll, sx, sy, sz, seen = f
        if seen <= 0.004 or min(sx, sy) < 0.01:
            return []
        shape = a["mesh"] if a.get("mesh") and not self.stand else a["shape"]
        pts, faces = HALVES[a["half"]] if a.get("half") else SHAPES[shape]
        R = turn(pitch, yaw, roll)
        world = [self.p.place(R @ (np.array(p) * (sx, sy, sz)) + (x, y, z)) for p in pts]
        mid = sum(world) / len(world)
        out, base = [], rgb(a["color"])
        for face in faces:
            q = [world[i] for i in face]
            n = np.cross(q[1] - q[0], q[2] - q[0]) if len(q) != 4 else np.cross(q[2] - q[0], q[3] - q[1])  # a ball's pole
            size = np.linalg.norm(n)
            if size < 1e-9:
                continue
            n /= size
            c = sum(q) / len(q)
            if n @ (c - mid) < 0:
                n = -n
            if n @ (self.p.eye - c) <= 0:
                continue
            col = base * (1 if (a.get("material") or "Neon") == "Neon" else self.gets(c, n))
            for k in range(1, len(q) - 1):
                out.append((self.far(c), [q[0], q[k], q[k + 1]], None, None, [col] * 3, [seen] * 3, 0.0))
        return out

    def far(self, at):
        return float(-(self.p.cam @ np.append(at, 1))[2])

    def tint(self, color):
        if not self.view:
            return color * GLOW
        return color * np.minimum(1, SKY["garderoba"][0] + SKY["garderoba"][1] * 0.75)

    def quad(self, q, uv, file, colors, seen, emission, far):
        return [(far, [q[i] for i in k], [uv[i] for i in k], file, [colors[i] for i in k], [seen[i] for i in k], emission)
                for k in ((0, 1, 2), (0, 2, 3))]

    def sheet(self, a, f):
        x, y, z, _, yaw, roll, sx, sy, _, seen = f
        if seen <= 0.004 or sx < 0.02:
            return []
        c1, c2 = rgb(a["color"]), rgb(a.get("color2") or a["color"])
        if self.view and a.get("color2"):  # a decal has one colour
            c1 = c2 = lin(srgb(c1) * 0.65 + srgb(c2) * 0.35)
        col = [self.tint(c1)] * 2 + [self.tint(c2)] * 2
        if a["kind"] == "flat":
            R, h = turn(0, yaw, 0), sx / 2
            q = [self.p.place(R @ np.array(p) + (x, y, z)) for p in ((-h, 0, h), (h, 0, h), (h, 0, -h), (-h, 0, -h))]
            return self.quad(q, ((0, 1), (1, 1), (1, 0), (0, 0)), self.file(a["texture"]), col, [seen] * 4, 0.0, 1e5)
        return self.board(self.p.place((x, y, z)), sx, sy, roll, self.file(a["texture"]), col, seen, 0.0)

    def board(self, at, sx, sy, roll, file, color, seen, emission):
        right, up = self.p.world[:3, 0], self.p.world[:3, 1]
        c, s = math.cos(roll), math.sin(roll)
        X, Y = (right * c + up * s) * sx / 2, (up * c - right * s) * sy / 2
        q = [at - X - Y, at + X - Y, at + X + Y, at - X + Y]
        return self.quad(q, ((0, 1), (1, 1), (1, 0), (0, 0)), file, color if isinstance(color, list) else [color] * 4, [seen] * 4, emission, self.far(at))

    def band(self, a, nodes):
        c1, c2 = rgb(a["color"]), rgb(a.get("color2") or a["color"])
        n, fine = len(nodes) - 1, self.d["fine"]
        if a.get("tip") and not (self.view and not a.get("texture")):
            nodes = [k[:4] + [k[4] * min(1, (1 - i / n) / a["tip"])] + k[5:] for i, k in enumerate(nodes)]
        pts = [self.p.place(k[:3]) for k in nodes]
        file = self.file(a["texture"]) if a.get("texture") else None
        if self.view and not file:
            return self.plates(a, nodes, pts)
        if self.view and a.get("turning"):
            return self.loop(a, nodes, pts)
        out, rows = [], []
        for i, k in enumerate(nodes):
            along = pts[min(n, i + 1)] - pts[max(0, i - 1)]
            w = self.p.axes @ np.array(k[5:8])
            side = w if np.linalg.norm(w) > 0.01 else np.cross(along, self.p.eye - pts[i])
            side = side - along * (side @ along) / max(1e-9, along @ along)
            size = np.linalg.norm(side)
            side = side / size if size > 1e-6 else np.array([0, 0, 1.0])
            if rows and side @ rows[-1][0] < 0 and np.linalg.norm(w) < 0.01:
                side = -side
            rows.append((side, pts[i] - side * k[3] / 2, pts[i] + side * k[3] / 2))
        for i in range(n):
            s0, s1 = nodes[i][4], nodes[i + 1][4]
            if max(s0, s1) <= 0.004 or np.linalg.norm(pts[i + 1] - pts[i]) < 1e-4:
                continue
            u0 = (i % fine) / fine
            q = [rows[i][1], rows[i + 1][1], rows[i + 1][2], rows[i][2]]
            uv = ((u0, 1), (u0 + 1 / fine, 1), (u0 + 1 / fine, 0), (u0, 0))
            a0, a1 = self.tint(c1 + (c2 - c1) * i / n), self.tint(c1 + (c2 - c1) * (i + 1) / n)
            em = 0.0 if self.view else a.get("emission", 0.4)
            out += self.quad(q, uv, file, [a0, a1, a1, a0], [s0, s1, s1, s0], em, self.far((pts[i] + pts[i + 1]) / 2))
        return out

    def loop(self, a, nodes, pts):
        """A `turning` band in a viewport: soft patches facing the eye and lying over one another
        (LevelUpFx.PATCHES: a wide blue haze, the thread of snow over it), so no joint or cut end shows."""
        out, n, count = [], len(nodes) - 1, a.get("count") or 1
        c1, c2 = srgb(rgb(a["color"])), srgb(rgb(a.get("color2") or a["color"]))
        for cut, long, wide, share, thin, faint, color in ((4, 2.8, 1.25, 0.45, 0.45, 0.75, "#6F9CC8"), (7, 3.4, 0.3, 0.6, 0.6, 0.5, None)):
            m = count * cut
            for i in range(m):
                k0, k1 = round(i / m * n), round((i + 1) / m * n)
                p, q, A, B = nodes[k0], nodes[k1], pts[k0], pts[k1]
                along, mid = B - A, (A + B) / 2
                to = self.p.eye - mid
                size = np.linalg.norm(along)
                if size < 0.01:
                    continue
                edge = min(1, max(0, (abs(along @ to) / size / np.linalg.norm(to) - 0.5) / 0.4))
                seen = (p[4] + q[4]) / 2 * share * (1 - faint * edge)
                if seen <= 0.002:
                    continue
                side = np.cross(along, to)
                side = side / (np.linalg.norm(side) + 1e-9) * max(0.05, wide * (1 - thin * edge) * (p[3] + q[3]) / 2) / 2
                x = along * long / 2
                col = self.tint(rgb(color) if color else lin(c1 + (c2 - c1) * (i + 0.5) / m))
                out += self.quad([mid - x - side, mid + x - side, mid + x + side, mid - x + side], ((0, 1), (1, 1), (1, 0), (0, 0)), "glow.png",
                                 [col] * 4, [seen] * 4, 0.0, self.far(mid) + (0.02 if color else 0))
        return out

    def plates(self, a, nodes, pts):
        """An untextured band in a viewport: plates of one width and colour, its pointed end two wedges."""
        count, fine = a.get("count") or 1, self.d["fine"]
        n = count if count == 1 or a.get("sharp") else count * 3
        c1, c2, out = srgb(rgb(a["color"])), srgb(rgb(a.get("color2") or a["color"])), []
        at = lambda u: (sum(np.array(nodes[min(len(nodes) - 1, int(u * count * fine) + k)]) * f for k, f in
                            ((0, 1 - u * count * fine % 1), (1, u * count * fine % 1))))
        for i in range(n):
            p, q = at(i / n), at((i + 1) / n)
            A, B = self.p.place(p[:3]), self.p.place(q[:3])
            along, seen = B - A, (p[4] + q[4]) / 2
            if seen <= 0.004 or np.linalg.norm(along) < 1e-3:
                continue
            w = self.p.axes @ p[5:8]
            side = w if np.linalg.norm(w) > 0.01 else np.cross(along, self.p.eye - (A + B) / 2)
            side = side - along * (side @ along) / (along @ along)
            side = side / (np.linalg.norm(side) + 1e-9)
            far = self.far((A + B) / 2)
            tone = lambda u: lin(c1 + (c2 - c1) * u)
            if a.get("sharp") or a.get("point") and i == n - 1:
                if q[3] > p[3]:
                    A, B, p = B, A, q
                for s, u in ((1, 0.2), (-1, 0.75)):
                    out.append((far, [A, A + side * s * p[3] / 2, B], None, None, [tone(u)] * 3, [seen] * 3, 0.0))
            else:
                half = side * (p[3] + q[3]) / 4
                out += self.quad([A - half, B - half, B + half, A + half], ((0, 1), (1, 1), (1, 0), (0, 0)), None,
                                 [tone((i + 0.5) / n)] * 4, [seen] * 4, 0.0, far)
        return out

    def burst(self, b, index):
        out = []
        n = math.ceil(b["count"] * 0.5) if self.reduced else b["count"]
        for i in range(n):
            rng = random.Random(f"{self.seed}/{self.d['id']}/{index}/{i}")
            life, age = rng.uniform(*b["life"]), self.t - b["at"]
            box = b.get("box") or (0.2, 0.2, 0.2)
            p = [b[k] + rng.uniform(-0.5, 0.5) * box[j] for j, k in enumerate("xyz")]
            c = rng.uniform(math.cos(math.radians(min(180, b["spread"]))), 1)
            a, s = rng.uniform(0, math.tau), math.sqrt(max(0, 1 - c * c))
            way = (s * math.cos(a), c * (b.get("dir") or 1), s * math.sin(a))
            speed, roll = rng.uniform(*b["speed"]), rng.uniform(0, math.tau)
            spin = math.radians((b.get("spin") or 0) * rng.uniform(-1, 1))
            if not 0 <= age < life:
                continue
            k = (b.get("drag") or 0) * math.log(2)
            g = (1 - math.exp(-k * age)) / k if k else age
            fall = (age - g) / k if k else age * age / 2
            p = [p[j] + way[j] * speed * g for j in range(3)]
            p[1] += b["rise"] * fall
            u = age / life
            size = b["size"][0] + (b["size"][1] - b["size"][0]) * u
            seen = b["seen"][0] + (b["seen"][1] - b["seen"][0]) * u
            color = rgb(b["color"])
            if b.get("color2"):
                color = color + (rgb(b["color2"]) - color) * u
            em = {"dust": 0, "smoke": 0, "leaf": 0, "snowflake": 1, "iceShard": 0.6}.get(b["texture"], 1)
            if not self.view:
                sky = SKY[self.p.sky]
                color = color * (em + (1 - em) * (sky[0] + 0.6 * sky[1]))
            out += self.board(self.p.place(p), size, size, roll + spin * age, self.file(b["texture"]), color, seen, 0 if self.view else em)
        return out

    # --- one triangle ----------------------------------------------------------------------------------------------------
    def raster(self, tri, uv, file, colors, seen, emission, opaque=False):
        h, w = self.depth.shape
        q = np.array([self.p.cam @ np.append(v, 1) for v in tri])
        z = -q[:, 2]
        if (z < 0.5).any():
            return
        X, Y = w / 2 + q[:, 0] / z * self.p.focal, h / 2 - q[:, 1] / z * self.p.focal
        x0, x1 = max(0, int(X.min())), min(w, int(X.max()) + 2)
        y0, y1 = max(0, int(Y.min())), min(h, int(Y.max()) + 2)
        if x0 >= x1 or y0 >= y1:
            return
        area = (X[1] - X[0]) * (Y[2] - Y[0]) - (X[2] - X[0]) * (Y[1] - Y[0])
        if abs(area) < 1e-3:
            return
        gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
        b0 = ((X[1] - gx) * (Y[2] - gy) - (X[2] - gx) * (Y[1] - gy)) / area
        b1 = ((X[2] - gx) * (Y[0] - gy) - (X[0] - gx) * (Y[2] - gy)) / area
        b2 = 1 - b0 - b1
        inside = (b0 >= 0) & (b1 >= 0) & (b2 > 0)
        if not inside.any():
            return
        k = np.stack([b0 / z[0], b1 / z[1], b2 / z[2]], -1)
        far = 1 / k.sum(-1)
        k *= far[:, :, None]
        depth = self.depth[y0:y1, x0:x1]
        inside &= far < depth + 0.02
        if not inside.any():
            return
        k = k[inside]
        col, a = k @ np.array(colors), k @ np.array(seen)
        if file:
            rows = picture(file)
            U = np.array(uv)
            size = rows[0].shape
            texels = abs((U[1][0] - U[0][0]) * (U[2][1] - U[0][1]) - (U[2][0] - U[0][0]) * (U[1][1] - U[0][1])) * size[0] * size[1]
            level = max(0, min(len(rows) - 1, int(round(0.5 * math.log2(max(1e-6, texels / abs(area)))))))
            tex = rows[level]
            m = k @ U
            px, py = m[:, 0] * tex.shape[1] - 0.5, m[:, 1] * tex.shape[0] - 0.5
            i, j = np.floor(px).astype(int), np.floor(py).astype(int)
            fx, fy = (px - i)[:, None], (py - j)[:, None]
            at = lambda jj, ii: tex[np.clip(jj, 0, tex.shape[0] - 1), np.clip(ii, 0, tex.shape[1] - 1)]
            s = (at(j, i) * (1 - fx) + at(j, i + 1) * fx) * (1 - fy) + (at(j + 1, i) * (1 - fx) + at(j + 1, i + 1) * fx) * fy
            col, a = col * s[:, :3], a * s[:, 3]
            col = col * (k @ np.array(seen))[:, None]
        else:
            col = col * a[:, None]
        area_ = self.img[y0:y1, x0:x1]
        old = area_[inside]
        area_[inside] = np.minimum(1.5, old * (1 - a[:, None] * (1 - emission)) + col)
        if opaque:
            depth[inside] = far[inside]
