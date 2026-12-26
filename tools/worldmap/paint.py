"""The painted map of the whole world, drawn from the game's own ground (raster.luau) and objects (things.luau).

  python tools/worldmap/paint.py <dir of build.sh> <out.png> [--style painted|ink|hybrid] [--scale studs per pixel]

Inside the playable edge everything is where the game has it: ground, water, roads, trees, roofs. Past the edge (the
walls no player crosses) the picture has its own mountain chains, one per gap between two lands, and a coast round the
world, so the lands read as one country instead of squares. Needs numpy, scipy, opencv, numba.
"""
import argparse
import glob
import json
import os
import re
import struct

import cv2
import numba as nb
import numpy as np
from scipy.spatial import cKDTree



def frame():
    """The picture's frame in world studs (west, north, width, height), as src/shared/Data/WorldPicture.luau has it."""
    here = os.path.dirname(os.path.abspath(__file__))
    text = open(os.path.join(here, "../../src/shared/Data/WorldPicture.luau")).read()
    line = re.search(r"local FRAME = \{(.*?)\}", text).group(1)
    return tuple(int(v) for v in re.findall(r"-?\d+", line))


WORLD = frame()
FRAME = WORLD  # what is drawn now: the world, or a part of it (--part, a sharper picture of the city)
CELL = np.dtype([("h", "<f4"), ("w", "<f4"), ("rim", "<f4"), ("m", "u1"), ("p", "u1")])

# which climate paints a map and its lands (things.json `lands`)
CLIMATE = {"meadows": "green", "city": "green", "duskwood": "dusk", "ashen": "ash", "frostpeak": "frost", "coast": "coast"}
SEA = "#22393F"  # the far sea round the picture; the map window's ground has the same colour
LEAN = 0.75  # how far a wild place's heights are pushed north: its walls and towers show
ROSE = (3400, 2900, 430)  # the compass on the sea: x, z, radius
BACKDROPS = ("volcano", "wyrm_spire")  # skyline models past the edge, not places
PAINT = {
    "green": dict(grass="#7C9150", leaf="#587843", ground="#97895C", mud="#76714C", rock="#85877F", sand="#C6B586",
                  low="#5E7A48", peak="#7D8084", cap="#DDE3E8", tree=("#3F6238", "#547A40", "#6B8C48")),
    "dusk": dict(grass="#4B6452", leaf="#34503F", ground="#5E5E4C", mud="#454E42", rock="#656C70", sand="#8C866C",
                 low="#2F4A3E", peak="#5C6570", cap="#C2CEDA", tree=("#22392F", "#2D4A3A", "#3B5945")),
    "ash": dict(grass="#8D7A5C", leaf="#6F6148", ground="#9C8264", mud="#6B5A4B", rock="#6C5F5A", sand="#A98C68",
                low="#8B735A", peak="#5A4C4B", cap="#83706A", tree=("#3E332E", "#54433A", "#6A5444")),
    "frost": dict(grass="#9FB4C6", leaf="#8AA3B6", ground="#A9B3BA", mud="#8E9BA5", rock="#808E9C", sand="#BFC8CC",
                  low="#A9BBC8", peak="#75859A", cap="#E2EAF1", tree=("#38545A", "#4B6A70", "#6D8A90")),
    "coast": dict(grass="#86955A", leaf="#5F7D4C", ground="#A59468", mud="#7F7853", rock="#8A8A82", sand="#D8C694",
                  low="#67804E", peak="#82857F", cap="#DDE3E8", tree=("#41643C", "#587C44", "#728E4E")),
}
MATERIAL = {
    "Grass": "grass", "LeafyGrass": "leaf", "Ground": "ground", "Mud": "mud", "Rock": "rock", "Slate": "rock",
    "Basalt": "#4E474B", "Sand": "sand", "Snow": "#AABDCE", "Glacier": "#B4D0E0", "Ice": "#8FBED6", "Salt": "#A9A69A",
    "Cobblestone": "#A59E8E", "Pavement": "#A39B8A", "Limestone": "#B0A78E", "Sandstone": "#A5684C",
    "Asphalt": "ground", "Concrete": "#C0B8A4", "CrackedLava": "#E2703A", "Void": "low",
}


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def blur(a, studs, s):
    return cv2.GaussianBlur(a, (0, 0), max(studs / s, 0.3))


def noise(X, Z, size, seed, octaves=4, ridged=False):
    """Fractal value noise of world coordinates (so the same at every scale), about -1..1 (ridged: 0..1)."""
    out = np.zeros(X.shape, np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        g = np.random.default_rng(seed * 31 + o).random((64, 64), np.float32) * 2 - 1
        f = size / 2 ** o
        u, v = (X / f) % 64, (Z / f) % 64
        n = cv2.remap(np.pad(g, ((0, 3), (0, 3)), mode="wrap"), u.astype(np.float32), v.astype(np.float32),
                      cv2.INTER_LINEAR)
        out += amp * ((1 - np.abs(n) * 1.6) if ridged else n)
        total += amp
        amp *= 0.5
    return out / total


def dense(pts, step=5):
    """A line's points every `step` studs."""
    p = np.asarray(pts, np.float32)
    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    t = np.linspace(0, d[-1], max(2, int(d[-1] / step) + 1))
    return np.stack([np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])], 1).astype(np.float32)


def load(folder):
    fr = [int(v) for v in open(os.path.join(folder, "frame.txt")).read().split()]
    names, bands = [], []
    for f in sorted(glob.glob(os.path.join(folder, "band_*.bin"))):
        a = np.fromfile(f, CELL).copy()
        lut = np.zeros(256, np.uint8)
        for i, n in enumerate(open(f + ".txt").read().split("\n")):
            if n not in names:
                names.append(n)
            lut[i] = names.index(n)
        a["m"] = lut[a["m"]]
        bands.append(a)
    return np.concatenate(bands).reshape(fr[3], fr[2]), names, fr


@nb.njit(cache=True)
def stand(col, lift, out, top):
    """Draws the ground with every point pushed north by its lift (pixels): mountains stand up like on an old map."""
    H, W = lift.shape
    for x in range(W):
        for y in range(H):  # north to south: nearer ground covers farther
            y0 = y - lift[y, x]
            y1 = (y + 1 - lift[y + 1, x]) if y + 1 < H else y0 + 1
            a, b = int(np.floor(y0)), int(np.ceil(max(y1, y0 + 1)))
            for t in range(max(a, 0), min(b, H)):
                if y >= top[t, x]:
                    top[t, x] = y
                    out[t, x] = col[y, x]


@nb.njit(cache=True, parallel=True)
def kuwahara(img, r):
    H, W, _ = img.shape
    out = np.empty_like(img)
    for y in nb.prange(H):
        for x in range(W):
            best = 1e9
            for q in range(4):
                sx = -r if q % 2 == 0 else 0
                sy = -r if q < 2 else 0
                m0 = m1 = m2 = v = 0.0
                n = 0
                for j in range(sy, sy + r + 1):
                    yy = min(max(y + j, 0), H - 1)
                    for i in range(sx, sx + r + 1):
                        xx = min(max(x + i, 0), W - 1)
                        a, b, c = img[yy, xx, 0], img[yy, xx, 1], img[yy, xx, 2]
                        m0 += a
                        m1 += b
                        m2 += c
                        v += a * a + b * b + c * c
                        n += 1
                m0 /= n
                m1 /= n
                m2 /= n
                v = v / n - (m0 * m0 + m1 * m1 + m2 * m2)
                if v < best:
                    best = v
                    out[y, x, 0], out[y, x, 1], out[y, x, 2] = m0, m1, m2
    return out


def leafy(r):
    """A crown or a bush built of parts (the city's trees)."""
    p = np.asarray(r["pts"])
    return r.get("m") in ("Grass", "LeafyGrass") and r["h"] > 2 and float(np.ptp(p, 0).max()) < 16


def art_of(model):
    """The GLB a placed model was made from (the header of its generated geometry names it), or None."""
    ready = "art/zespol/swiat/do_importu/%s.glb" % model
    if os.path.exists(ready):
        return ready
    for folder in ("Town", "WorldModels"):
        head = "src/shared/Data/%s/Models/%s.luau" % (folder, model)
        if os.path.exists(head):
            text = open(head).read(400).replace("\n-- ", " ")
            m = re.search(r"\((art/\S+?\.glb)", text)
            if m and os.path.exists(m[1]):
                return m[1]
            m = re.search(r"(v\w+\.glb) \(\w+\.([\w-]+)", text)
            if not m:
                return None
            # the version named there, else the newest one kept
            found = glob.glob("art/zespol/*/%s/%s" % (m[2], m[1])) or sorted(glob.glob("art/zespol/*/%s/v*.glb" % m[2]))
            return found[-1] if found else None
    return None


def glb(path, hide, only=""):
    """Triangles of a GLB as (n, 3, 3) glTF points and (n, 3) sRGB paints."""
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j, data = json.loads(b[20:20 + n]), b[28 + n:]
    kinds = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}

    def read(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        w = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        t = np.dtype(kinds[a["componentType"]])
        at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        step = v.get("byteStride", t.itemsize * w)
        raw = np.frombuffer(data, np.uint8, step * (a["count"] - 1) + t.itemsize * w, at)
        rows = np.lib.stride_tricks.as_strided(raw, (a["count"], t.itemsize * w), (step, 1))
        return np.ascontiguousarray(rows).view(t).reshape(a["count"], w)

    tris, paints = [], []

    def walk(i, M):
        node = j["nodes"][i]
        L = np.eye(4)
        if "matrix" in node:
            L = np.array(node["matrix"], float).reshape(4, 4).T
        else:
            x, y, z, w = node.get("rotation", (0, 0, 0, 1))
            R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            L[:3, :3] = R * np.array(node.get("scale", (1, 1, 1)))
            L[:3, 3] = node.get("translation", (0, 0, 0))
        M = M @ L
        name = node.get("name", "")
        if "mesh" in node and "marker" not in name.lower() and not any(name.startswith(h) for h in hide) \
                and name.startswith(only):
            for p in j["meshes"][node["mesh"]]["primitives"]:
                pos = read(p["attributes"]["POSITION"]).astype(float) @ M[:3, :3].T + M[:3, 3]
                idx = read(p["indices"])[:, 0] if "indices" in p else np.arange(len(pos))
                mat = j["materials"][p["material"]] if "material" in p else {}
                f = np.array(mat.get("pbrMetallicRoughness", {}).get("baseColorFactor", (0.3, 0.3, 0.3, 1))[:3])
                f = np.where(f < 0.0031308, f * 12.92, 1.055 * f ** (1 / 2.4) - 0.055)
                t = pos[idx.astype(int)].reshape(-1, 3, 3)
                tris.append(t)
                paints.append(np.repeat(f[None], len(t), 0))
        for c in node.get("children", ()):
            walk(c, M)

    for i in j["scenes"][j.get("scene", 0)]["nodes"]:
        walk(i, np.eye(4))
    return np.concatenate(tris).astype(np.float32), np.concatenate(paints).astype(np.float32)


@nb.njit(cache=True)
def above(tri, paint, out, high, lean):
    """Draws triangles (x, y pixels, height) from above, the highest wins, lit from the north-west. lean > 0: the points
    were pushed north by lean x height, so walls show under their roofs, as on an old map."""
    H, W = high.shape
    for k in range(len(tri)):
        ax, ay, az = tri[k, 0]
        bx, by, bz = tri[k, 1]
        cx, cy, cz = tri[k, 2]
        area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(area) < 1e-6:
            continue
        ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
        uy, vy = uy + lean * uz, vy + lean * vz
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        if nz + lean * ny < 0:
            nx, ny, nz = -nx, -ny, -nz
        q = (nx * nx + ny * ny + nz * nz) ** 0.5
        light = 0.62 + 0.62 * max(0.0, (-0.5 * nx - 0.45 * ny + 0.74 * nz) / q)
        for y in range(max(int(min(ay, by, cy)), 0), min(int(max(ay, by, cy)) + 1, H)):
            for x in range(max(int(min(ax, bx, cx)), 0), min(int(max(ax, bx, cx)) + 1, W)):
                px, py = x + 0.5, y + 0.5
                w0 = ((bx - px) * (cy - py) - (by - py) * (cx - px)) / area
                w1 = ((cx - px) * (ay - py) - (cy - py) * (ax - px)) / area
                w2 = 1 - w0 - w1
                if w0 < 0 or w1 < 0 or w2 < 0:
                    continue
                z = w0 * az + w1 * bz + w2 * cz
                if z > high[y, x]:
                    high[y, x] = z
                    for i in range(3):
                        out[y, x, i] = paint[k, i] * light


class Painter:
    def __init__(self, folder, scale, style, far=False):
        self.s, self.style, self.far = scale, style, far
        self.W, self.H = round(FRAME[2] / scale), round(FRAME[3] / scale)
        x = FRAME[0] + (np.arange(self.W, dtype=np.float32) + 0.5) * scale
        z = FRAME[1] + (np.arange(self.H, dtype=np.float32) + 0.5) * scale
        self.X, self.Z = np.meshgrid(x, z)
        self.things = json.load(open(os.path.join(folder, "things.json")))
        self.climates = {name: [] for name in PAINT}  # centre x, z, half sides of every land
        for a in self.things["lands"]:
            self.climates[CLIMATE[a["map"]]].append((a["x"], a["z"], a["hx"], a["hz"]))
        self.read(folder)
        self.shape()

    def scatter(self, rng, n):
        """n random points of the world (always the same ones), those of the drawn part: x, z, column, row."""
        xs, zs = WORLD[0] + rng.random(n) * WORLD[2], WORLD[1] + rng.random(n) * WORLD[3]
        ix, iz = np.floor((xs - FRAME[0]) / self.s).astype(int), np.floor((zs - FRAME[1]) / self.s).astype(int)
        ok = (ix >= 0) & (iz >= 0) & (ix < self.W) & (iz < self.H)
        return xs[ok], zs[ok], ix[ok], iz[ok]

    def px(self, pts):
        p = np.asarray(pts, np.float32)
        return np.stack([(p[:, 0] - FRAME[0]) / self.s, (p[:, 1] - FRAME[1]) / self.s], 1)

    def read(self, folder):
        a, self.names, (fx, fz, _, _, step) = load(folder)
        u = ((self.X - fx) / step - 0.5).astype(np.float32)
        v = ((self.Z - fz) / step - 0.5).astype(np.float32)

        def take(b, mode, border):
            return cv2.remap(b, u, v, mode, borderMode=cv2.BORDER_CONSTANT, borderValue=border)

        self.place = take(a["p"], cv2.INTER_NEAREST, 5)
        # the paint of the ground wanders off its true place a little, so no square seam shows between two lands
        far = smooth(560, 640, np.hypot(self.X, self.Z)) * 1.0
        wu = far * (60 * noise(self.X, self.Z, 150, 51, 4) + 90 * noise(self.X, self.Z, 520, 52, 2)) * 1.5 / step
        wv = far * (60 * noise(self.X, self.Z, 150, 53, 4) + 90 * noise(self.X, self.Z, 520, 54, 2)) * 1.5 / step
        self.mat = cv2.remap(a["m"], u + wu, v + wv, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT,
                             borderValue=self.names.index("Void"))
        grass, leaf = self.names.index("Grass"), self.names.index("LeafyGrass")
        town = (np.abs(self.X) < 640) & (np.abs(self.Z) < 640)
        self.mat[town & (self.mat == leaf)] = grass
        # forest floor and open grass run into each other in the green lands, never along the straight belt of an edge
        soft = ~town & (self.Z > -1000)
        patch = noise(self.X, self.Z, 260, 56, 4)
        self.mat[soft & (self.mat == leaf) & (patch > 0.10)] = grass
        self.mat[soft & (self.mat == grass) & (patch < -0.30)] = leaf
        self.h = take(a["h"], cv2.INTER_LINEAR, 0)
        wet = (~np.isnan(a["w"])).astype(np.float32)
        # the city's moat is narrower than the samples in the west: its pieces joined again
        i0, i1, j0, j1 = (int((v - o) / step) for v, o in ((-640, fz), (640, fz), (-640, fx), (-300, fx)))
        moat = cv2.dilate(wet[i0:i1, j0:j1], np.ones((3, 3), np.uint8))
        wet[i0:i1, j0:j1] = cv2.morphologyEx(moat, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
        thin = wet - cv2.morphologyEx(wet, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))  # one sample wide: drawn wider
        wet = np.maximum(wet, cv2.dilate(thin, cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))))
        # a stream under a log or a slab runs on
        wet = np.maximum(wet, cv2.morphologyEx(wet, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))))
        self.wet = take(wet, cv2.INTER_LINEAR, 0)
        rim = np.nan_to_num(a["rim"], nan=0)
        rim[np.isin(a["p"], [1, 3])] = -60  # the city and the ways between lands are open ground
        rim[np.isin(a["p"], [4, 5])] = 90
        self.rim = take(rim, cv2.INTER_LINEAR, 90)

    def shape(self):
        s, X, Z = self.s, self.X, self.Z
        roads = np.zeros((self.H, self.W), np.uint8)
        for r in self.things["roads"]:
            if r["kind"] != "tunnel":
                w = 2 if r["kind"] == "street" else 3
                cv2.polylines(roads, [np.round(self.px(r["pts"]) * 8).astype(np.int32)], False, 255,
                              max(1, round((r["w"] + 14 * (w == 3)) / s)), cv2.LINE_AA, 3)
        self.rim = blur(self.rim + noise(X, Z, 90, 3) * 26, 8, s)
        open_ = (self.rim < 4) | (roads > 128)
        # wet cells past the edge in the south are the real sea
        self.D = cv2.distanceTransform((~open_).astype(np.uint8), cv2.DIST_L2, 5) * s
        self.open = open_
        # the coast round the world: how far the land runs past the last playable ground
        reach = np.interp(Z, [-5600, -5000, 1200, 2500, 3150, 3420], [330, 480, 560, 460, 260, -260]).astype(np.float32)
        fill = blur(open_.astype(np.float32), 420, s) * 900 - 60  # bays between two lands fill up
        capes = 420 * noise(X, Z, 900, 11, 2) + 190 * noise(X, Z, 300, 12, 5)
        self.coast = reach + (capes + np.clip(fill, 0, 260)) * smooth(3500, 3000, Z) - self.D
        real = (self.wet > 0.5) & open_
        port = (Z > 3080) & (self.w0("coast") > 0.5)
        past = port & (Z > 3440) & (self.h < 6)
        south = (port & (self.wet > 0.5) & (cv2.blur(self.wet, (k3 := max(3, round(150 / s)), k3)) > 0.5)) | past
        self.sea = ((self.coast < 0) & ~open_) | south
        self.sea = cv2.morphologyEx(self.sea.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
        self.river = real & ~self.sea
        self.weights()
        # the mountains
        env = smooth(6, 120, self.D) * smooth(10, 330, self.coast)
        big = noise(X, Z, 210, 21, 5, ridged=True)
        bulk = 0.62 + 0.38 * noise(X, Z, 700, 5, 2)
        outer = smooth(150, 420, self.D)
        gentle = self.w["green"] * 0.35 + self.w["coast"] * 0.6
        self.peak = np.clip(env * (0.25 + 0.95 * np.clip(big, 0, 1) ** 1.3) * bulk * (1 - gentle * (0.4 + 0.6 * outer)), 0, 1.3)
        self.mount = blur(self.peak * 70, 10, s)
        k = smooth(0, 50, self.D)
        # the game's own walls round a land are the picture's mountains: near the edge the ground lies as inside it
        inner = (self.rim < -22).astype(np.float32) + 1e-4
        calm = blur(self.h * inner, 60, s) / blur(inner, 60, s)
        t = smooth(-26, -6, self.rim) * (roads < 128)
        land = blur(self.h * (1 - t) + calm * t, 5, s)
        self.ground = land * (1 - k) + self.mount + 6 * k

    def w0(self, name):
        near = np.zeros(self.X.shape, bool)
        for x, z, hx, hz in self.climates[name]:
            near |= (np.abs(self.X - x) < hx + 40) & (np.abs(self.Z - z) < hz + 40)
        return near.astype(np.float32)

    def weights(self):
        X = self.X + 190 * noise(self.X, self.Z, 300, 41, 4)
        Z = self.Z + 190 * noise(self.X, self.Z, 300, 42, 4)
        w = {}
        for name, rects in self.climates.items():
            d = np.full(X.shape, 1e9, np.float32)
            for cx, cz, hx, hz in rects:
                qx, qz = np.abs(X - cx) - hx, np.abs(Z - cz) - hz
                out = np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0)
                d = np.minimum(d, out)
            w[name] = np.exp(-np.clip(d + 200, 0, 4000) / 120)
        t = sum(w.values()) + 1e-20
        self.w = {k: (v / t).astype(np.float32) for k, v in w.items()}

    def mix(self, key):
        """A paint of the climates, blended where two lands meet."""
        return sum(self.w[c][..., None] * rgb(PAINT[c][key]) for c in PAINT)

    def base(self):
        s = self.s
        col = np.zeros((self.H, self.W, 3), np.float32)
        cache = {}
        # where two lands meet, or a land ends, the game's ground changes along a straight line: there it is read a
        # little beside its place, so the paint runs from one into the other in tongues
        edge = np.full(self.X.shape, 1e9, np.float32)
        for rects in self.climates.values():
            for cx, cz, hx, hz in rects:
                qx, qz = np.abs(self.X - cx) - hx, np.abs(self.Z - cz) - hz
                edge = np.minimum(edge, np.abs(np.hypot(np.maximum(qx, 0), np.maximum(qz, 0)) + np.minimum(np.maximum(qx, qz), 0)))
        k = smooth(260, 90, edge) * smooth(640, 800, np.hypot(self.X, self.Z)) * 95 / s
        gz, gx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        self.mat = cv2.remap(self.mat, gx + k * noise(self.X, self.Z, 150, 48, 4), gz + k * noise(self.X, self.Z, 150, 49, 4),
                             cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
        for i, n in enumerate(self.names):
            m = self.mat == i
            if not m.any():
                continue
            key = MATERIAL.get(n, "ground")
            if n in ("Snow", "Glacier"):  # snow thins out into the lower land's own grass, not along its square's edge
                if "snow" not in cache:
                    k = smooth(0.25, 0.85, self.w["frost"] + 0.25 * noise(self.X, self.Z, 160, 46, 4))[..., None]
                    cache["snow"] = self.mix("grass") * (1 - k) + rgb(MATERIAL["Snow"]) * k
                col[m] = cache["snow"][m]
            elif n in ("CrackedLava", "Sandstone"):  # in the forest only a dark scorched scar
                k = np.clip(self.w["dusk"][m] * 1.5, 0, 1)[:, None]
                col[m] = rgb(key) * (1 - k) + rgb("#6A5644") * k
            elif key.startswith("#"):
                col[m] = rgb(key)
            else:
                if key not in cache:
                    cache[key] = self.mix(key)
                    if key in ("ground", "mud", "sand"):  # worn earth in a meadow is a hint, not a second net of roads
                        g = (0.8 * np.clip(self.w["green"], 0, 1) * smooth(560, 700, np.hypot(self.X, self.Z)))[..., None]
                        cache[key] = cache[key] * (1 - g) + self.mix("grass") * g
                col[m] = cache[key][m]
        col = blur(col, 9, s)
        if "Ice" in self.names:  # a frozen lake has a shore
            ice = blur((self.mat == self.names.index("Ice")).astype(np.float32), 9, s)
            shore = np.exp(-((ice - 0.45) / 0.16) ** 2) * (np.hypot(self.X, self.Z) > 700)
            col = col * (1 - 0.45 * shore[..., None])
        # a cliff inside a land: bare rock with the pen's strokes down it
        ground = blur(self.h, 4, s)
        gz, gx = np.gradient(ground, s)
        steep = smooth(0.75, 1.5, np.hypot(gx, gz)) * (self.rim < -14) * (np.hypot(self.X, self.Z) > 520) * (self.wet < 0.1)
        self.steep = blur(steep.astype(np.float32), 3, s)
        col += (cache["rock"] if "rock" in cache else self.mix("rock")) * self.steep[..., None] * 0.75 - col * self.steep[..., None] * 0.75
        # the walls' bare rock round a land goes: grass runs up to the drawn mountains
        ragged = self.rim + 60 * noise(self.X, self.Z, 170, 44, 3) + 70 * noise(self.X, self.Z, 520, 45, 2)
        wall = blur(smooth(-62, -22, np.maximum(ragged, self.rim + 26)), 10, s)
        self.wall = wall * self.open
        # in the green lands the edge is only a little darker than the meadow, or it would draw the land's square
        wall = blur(wall, 30, s) * (0.55 - 0.37 * np.clip(self.w["green"] + self.w["coast"], 0, 1))
        # past the edge the meadow darkens slowly and unevenly towards the mountains
        mild = np.clip(self.w["green"] + self.w["coast"], 0, 1)
        uneven = self.D + 110 * noise(self.X, self.Z, 240, 47, 4) - 40
        past = smooth(-6, 40, self.D) * (1 - mild) + smooth(0, 240, uneven) * mild
        k = np.maximum(wall * (1 - 0.6 * mild), past * ~self.open)[..., None]
        low, peak, cap = self.mix("low"), self.mix("peak"), self.mix("cap")
        p = self.peak + 0.10 * noise(self.X, self.Z, 60, 77, 3)
        m = low + (peak - low) * 0.7 * smooth(0.10, 0.5, p)[..., None]
        col = col * (1 - k) + m * k
        col *= (1 + 0.07 * noise(self.X, self.Z, 130, 8, 4) + 0.04 * noise(self.X, self.Z, 24, 9, 2))[..., None]
        return col

    def light(self, col):
        s = self.s
        out = np.zeros(self.h.shape, np.float32)
        for studs, amount in ((4, 0.8), (16, 0.7), (48, 0.22)):
            g = blur(self.ground, studs, s)
            gz, gx = np.gradient(g, s)
            out += amount * np.tanh((gx * 0.75 + gz * 0.65) * 1.1)
        shade = out * 0.62
        shade = np.where(shade < 0, -0.52 * np.tanh(-shade / 0.52), np.minimum(shade, 0.34))[..., None]  # no black pits
        hollow = np.clip((blur(self.ground, 40, s) - self.ground) / 60, -0.4, 0.8)[..., None]
        warm, cool = np.array([1.34, 1.22, 1.04]), np.array([0.44, 0.46, 0.60])
        col = np.where(shade > 0, col * (1 + shade * (warm - 1)), col * (1 + shade * (1 - cool)))
        return (col * (1 - 0.35 * hollow)).astype(np.float32)

    def waters(self, col):
        s = self.s
        sea = self.sea
        off = cv2.distanceTransform(sea.astype(np.uint8), cv2.DIST_L2, 5) * s
        deep, mid, shallow = rgb("#1C3A4C"), rgb("#2F6070"), rgb("#5E9A98")
        off2 = blur(off, 14, s)
        w = shallow + (mid - shallow) * smooth(0, 110, off2)[..., None]
        w += (deep - w) * smooth(90, 620, off2)[..., None]
        w *= (1 + 0.05 * noise(self.X * 0.35, self.Z, 60, 15, 3))[..., None]
        for k, d in enumerate((16, 40, 76)):  # the wave lines off the shore
            band = np.exp(-(((off + 7 * noise(self.X, self.Z, 70, 60 + k, 3)) - d) / (2.2 + s * 0.35)) ** 2)
            w += (rgb("#BFDAD2") - w) * (band * (0.42 - 0.12 * k))[..., None]
        a = blur(sea.astype(np.float32), 2.5, s)[..., None]
        edge = np.exp(-(cv2.distanceTransform((~sea).astype(np.uint8), cv2.DIST_L2, 5) * s / 15) ** 2)[..., None]
        beach = np.where((self.w["frost"] > 0.5)[..., None], rgb("#DCE8EE"), rgb("#D2BE8C"))
        col = col + (beach - col) * edge * 0.75 * (1 - a)
        col = col * (1 - a) + w * a
        # its banks swell and narrow a little, never in steps
        wave = 0.05 * noise(self.X, self.Z, 70, 17, 3)
        wet = np.where(self.sea, 0, self.wet).astype(np.float32)
        wet = wet * self.spring(wet)
        r = np.clip(blur(wet, 5, s) + wave * (wet > 0), 0, 1)
        # a lake's shore bends in and out; the game's samples would leave it with corners
        k = max(3, round(64 / s) | 1)
        lake = cv2.morphologyEx((wet > 0.5).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        lake = np.clip(blur(lake.astype(np.float32), 14, s) * 2, 0, 1) * smooth(620, 700, np.hypot(self.X, self.Z))
        r = r * (1 - lake) + np.clip(blur(wet, 15, s) + 0.20 * noise(self.X, self.Z, 75, 18, 3) - 0.06, 0, 1) * lake
        r = smooth(0.20, 0.52, r)
        bank = np.clip(blur(r, 7, s) * 1.6, 0, 1)[..., None]
        col = col * (1 - 0.30 * bank)
        inner = blur(r, 6, s)[..., None]
        rc = rgb("#7FB4B4") + (rgb("#3B7286") - rgb("#7FB4B4")) * smooth(0.35, 0.95, inner)
        shore = np.clip(1 - np.abs(r - 0.45) * 2.6, 0, 1)[..., None] * 0.55
        inland = cv2.distanceTransform((~sea).astype(np.uint8), cv2.DIST_L2, 5) * s
        shore *= smooth(6, 26, inland)[..., None]  # no bank across a river's mouth
        r = smooth(0.3, 0.6, r)
        self.wetnow = r
        r = r[..., None]
        col = col * (1 - r) + rc * r
        return (col * (1 - shore) + rgb("#2B3A40") * shore).astype(np.float32)

    def spring(self, wet):
        """1 where a river or stream is drawn: all of it but its blunt ends on dry land, which run out to a point. Half as
        much water lies round an end as round the middle of the same stream."""
        s, R = self.s, 70
        on = (wet > 0.5).astype(np.uint8)
        wide = cv2.distanceTransform(np.pad(on, 1), cv2.DIST_L2, 5)[1:-1, 1:-1] * s
        k = max(3, round(2 * R / s) | 1)
        width = 2 * cv2.dilate(wide, np.ones((max(3, round(24 / s) | 1),) * 2, np.uint8))
        disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)).astype(np.float32)
        share = cv2.filter2D(wet + 0.5 * self.sea, -1, disc) * s * s / np.maximum(width * 2 * R, 1)
        n, tag, stats, _ = cv2.connectedComponentsWithStats(on, connectivity=8)
        broad = np.zeros(n)
        np.maximum.at(broad, tag.ravel(), 2 * wide.ravel())
        pond = stats[:, cv2.CC_STAT_AREA] * s * s < 3.5 * broad ** 2
        tip = (on > 0) & (width < 90) & ~pond[tag] & (share < 0.60)
        if not tip.any():
            return np.ones_like(wet)
        along = smooth(0, 1, cv2.distanceTransform((~tip).astype(np.uint8), cv2.DIST_L2, 5) * s / np.clip(2.2 * width, 60, 130))
        thin = (along < 1) & (width < 90) & ~pond[tag]
        return np.where(thin & (wide < (1 - along) * width / 2), 0, 1).astype(np.float32)

    def bridges(self, col):
        """A bridge wherever a road crosses water: planks across the road, a little broader than it, on its line."""
        s = self.s
        for r in sorted(self.things["roads"], key=lambda r: r["w"]):
            if r["kind"] == "tunnel":
                continue
            stone = r["kind"] == "street"  # the city's bridges are stone
            deck, seam, rail = [tuple(float(k) for k in rgb(h)) for h in
                                (("#B9AE98", "#8F8573", "#6B6358") if stone else ("#A9835A", "#6E5038", "#5A3F2B"))]
            p = np.asarray(r["pts"], np.float32)
            d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
            t = np.arange(0, d[-1], 3)
            q = np.stack([np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])], 1)
            side = np.gradient(q, axis=0)[:, ::-1] * (-1, 1) if len(q) > 1 else np.zeros_like(q)
            side = side / np.maximum(np.hypot(*side.T), 1e-3)[:, None]

            def water(at):
                i = np.floor(self.px(at)).astype(int)
                ok = (i[:, 0] >= 0) & (i[:, 1] >= 0) & (i[:, 0] < self.W) & (i[:, 1] < self.H) & ((np.hypot(*at.T) > 560) | stone)
                on = np.zeros(len(at), bool)
                on[ok] = self.wetnow[i[ok, 1], i[ok, 0]] > 0.45
                return on
            wet = water(q)
            for off in (14, 22, 32):  # a road on a dam: water on both its sides
                near = [np.convolve(water(q + side * off * k), np.ones(9), "same") > 0 for k in (-1, 1)]
                wet |= (near[0] & near[1])[:len(t)]
            n = 0
            while n < len(t):
                if not wet[n]:
                    n += 1
                    continue
                m = n
                while m + 1 < len(t) and (wet[m + 1] or wet[m + 1:m + 4].any()):
                    m += 1
                a, b = q[n], q[m]
                n = m + 1
                span = float(np.hypot(*(b - a)))
                if span > 170 or n >= len(t) - 1 or a is q[0]:
                    continue
                u = (b - a) / span if span > 1 else (q[min(m + 2, len(q) - 1)] - q[max(m - 2, 0)])
                u = u / max(float(np.hypot(*u)), 1e-3)
                v = np.array([-u[1], u[0]])
                half = max(r["w"] * (1.25 if r["w"] >= 12 else 1), 9) * 0.62 + 2
                a, b = a - u * 9, b + u * 9
                span = float(np.hypot(*(b - a)))
                quad = lambda c0, c1, h: np.round(self.px([c0 - v * h, c1 - v * h, c1 + v * h, c0 + v * h]) * 16).astype(np.int32)
                drop = np.round(np.array([5, 5]) / s * 16).astype(np.int32)
                cv2.fillConvexPoly(col, quad(a, b, half) + drop, tuple(float(k) for k in rgb("#26343A")), cv2.LINE_AA, 4)
                cv2.fillConvexPoly(col, quad(a - u * 1.8, b + u * 1.8, half + 1.8), tuple(float(k) for k in rgb("#2E241E")), cv2.LINE_AA, 4)
                cv2.fillConvexPoly(col, quad(a, b, half), deck, cv2.LINE_AA, 4)
                if s < 3:
                    for k in np.arange(5, span - 2, 5 if s < 1.5 else 8):
                        e = np.round(self.px([a + u * k - v * half, a + u * k + v * half]) * 16).astype(np.int32)
                        cv2.line(col, tuple(map(int, e[0])), tuple(map(int, e[1])), seam, 1, cv2.LINE_AA, 4)
                for side in (-1, 1):  # the rails
                    e = np.round(self.px([a + v * half * side, b + v * half * side]) * 16).astype(np.int32)
                    cv2.line(col, tuple(map(int, e[0])), tuple(map(int, e[1])), rail, max(1, round(2.6 / s)), cv2.LINE_AA, 4)
        return col

    def roads(self, col, where):
        """Trade roads broad, side roads narrower, trails in dashes; a road that ends in the wild narrows and fades out.
        `where`: how much of them is laid at every point (0-1)."""
        s = self.s
        roads = [r for r in self.things["roads"] if r["kind"] != "tunnel" and (not self.far or r["w"] >= 10)]
        # an end a little short of another road is drawn on to it, one just past it ends on it; a few steps of a road that
        # lead nowhere are left out
        near_ = [dense(r["pts"]) for r in roads]
        roads = [r for i, r in enumerate(roads) if r["kind"] == "street" or np.hypot(*np.diff(near_[i], axis=0).T).sum() > 95
                 or all(min(np.hypot(*(o - np.float32(r["pts"][k])).T).min() for j, o in enumerate(near_) if j != i) < 14 for k in (0, -1))]
        roads = [dict(r) for r in roads]
        lines = [dense(r["pts"]) for r in roads]
        for i, r in enumerate(roads):
            r["pts"] = [tuple(p) for p in r["pts"]]
            for k in (0, -1):
                e, best = np.float32(r["pts"][k]), (1e9, None)
                for j, other in enumerate(lines):
                    if j != i:
                        d = np.hypot(*(other - e).T)
                        if d.min() < best[0]:
                            best = (float(d.min()), other[int(np.argmin(d))], j)
                pair = {r["kind"], roads[best[2]]["kind"]}
                if not 6 < best[0] < 40 or "street" in pair and len(pair) > 1:
                    continue
                tail = lines[i][:20] if k == 0 else lines[i][-20:]
                near = cKDTree(lines[best[2]]).query(tail)[0]
                if near.min() < 0.6 * best[0] and "street" not in pair:
                    cut = int(np.argmin(near)) if k == 0 else len(near) - 1 - int(np.argmin(near[::-1]))
                    at = tail[cut]
                    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(np.float32(r["pts"]), axis=0).T))])
                    gone = float(np.hypot(*np.diff(tail[:cut + 1] if k == 0 else tail[cut:], axis=0).T).sum())
                    if gone < d[-1] - 20:  # the stub past the crossing is left out
                        r["pts"] = [tuple(at)] + [p for p, v in zip(r["pts"], d) if v > gone] if k == 0 else \
                            [p for p, v in zip(r["pts"], d) if v < d[-1] - gone] + [tuple(at)]
                elif k == 0:
                    r["pts"].insert(0, tuple(best[1]))
                else:
                    r["pts"].append(tuple(best[1]))
        ends = np.array([p for r in roads for p in (r["pts"][0], r["pts"][-1])], np.float32)
        points = np.concatenate([dense(r["pts"])
                                 for r in roads]).astype(np.float32)
        owner = np.concatenate([np.full(len(dense(r["pts"])), i) for i, r in enumerate(roads)])
        places = np.array([(m["x"], m["z"]) for m in self.things["models"]], np.float32)
        slim = {}  # road, end -> the share of its width it has there
        loose = {}  # road, end (0 or -1) -> studs over which it narrows
        for i, e in enumerate(ends):
            other = points[owner != i // 2]
            if np.hypot(*(other - e).T).min() < 40:
                continue
            long = 64 if np.hypot(*(places - e).T).min() < 95 else 170
            loose[(i // 2, -(i % 2))] = long

        # a street and the road past its gate end a few studs apart: joined, or the gate would cut the way
        flat_ends = [(np.float32(r["pts"][k]), i) for i, r in enumerate(roads) for k in (0, -1)]
        joins = [(a, b) for n, (a, i) in enumerate(flat_ends) for b, j in flat_ends[n + 1:]
                 if i != j and 4 < np.hypot(*(a - b)) < 46 and "street" in (roads[i]["kind"], roads[j]["kind"])
                 and max(np.abs(a).max(), np.abs(b).max()) > 380 and min(roads[i]["w"], roads[j]["w"]) >= 10]

        # a road's paint: duller in the dark and the white land, the streets' own colour towards the city's gates
        tone = (1 - 0.16 * self.w["dusk"] - 0.12 * self.w["frost"])[..., None]
        gate = smooth(720, 560, np.hypot(self.X, self.Z))[..., None]

        def soft(p):
            """The line with its corners rounded, never more than a few studs off the true one."""
            for reach in (26, 11):
                if len(p) < 3:
                    break
                out = [p[0]]
                for a, b, c in zip(p, p[1:], p[2:]):
                    for e in (a, c):
                        far = float(np.hypot(*(e - b)))
                        out.append(b + (e - b) * min(reach / max(far, 1e-3), 0.34))
                p = np.stack(out + [p[-1]])
            return p

        # where a broad road goes on as a narrower one it narrows to it, never in a step
        for i, r in enumerate(roads):
            for k in (0, -1):
                meets = [o["w"] for j, o in enumerate(roads) if j != i and o["kind"] != "street"
                         and min(np.hypot(*(np.float32(o["pts"][q]) - np.float32(r["pts"][k]))) for q in (0, -1)) < 8]
                if meets and (i, k) not in loose and 7 < max(meets) < r["w"]:
                    slim[(i, k)] = max(meets) / r["w"]

        def draw(kinds, extra, colour, alpha, col):
            m, tips = np.zeros((self.H, self.W), np.uint8), np.zeros((self.H, self.W), np.uint8)
            for a, b in joins if "way" in kinds else ():
                cv2.line(m, *[tuple(int(v) for v in np.round(q * 16)) for q in self.px([a, b])], 255,
                         max(1, round((17 + extra) / s)), cv2.LINE_AA, 4)
            for index, r in enumerate(roads):
                if r["kind"] not in kinds:
                    continue
                w = r["w"]
                w = (w * 1.25 if w >= 12 else max(w, 8) if w > 7 or r["kind"] != "road" else 5.5) + extra * (1 if w > 7 else 0.6)
                p = np.asarray(r["pts"], np.float32)
                if r["kind"] != "street":
                    p = soft(p)
                ends_at = [loose.get((index, k), 90 if (index, k) in slim else 0) for k in (0, -1)]
                if r["w"] <= 7 and r["kind"] == "road":
                    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
                    lines = []
                    for t in np.arange(0, d[-1], 26):
                        q = np.linspace(t, min(t + 13 + 5 * np.sin(t * 1.7), d[-1]), 4)
                        lines.append(np.stack([np.interp(q, d, p[:, 0]), np.interp(q, d, p[:, 1])], 1))
                elif any(ends_at):  # the middle in one stroke, the loose ends in ever thinner ones
                    d = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
                    on = lambda t: np.stack([np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])], 1)
                    a, b = min(ends_at[0], d[-1] / 2), d[-1] - min(ends_at[1], d[-1] / 2)
                    lines = [on(np.unique(np.concatenate([[a], d[(d > a) & (d < b)], [b]])))] if b > a else []
                    for start, end, tip in ((a, 0, slim.get((index, 0), 0.15)), (b, d[-1], slim.get((index, -1), 0.15))):
                        for k in range(10) if start != end else ():
                            t = start + (end - start) * np.array([k, k + 1]) / 10
                            shown = 255 if tip > 0.15 else int(255 * (1 - (k + 0.5) / 10))
                            cv2.polylines(tips, [np.round(self.px(on(t)) * 16).astype(np.int32)], False, shown,
                                          max(1, round(w * (1 - (1 - tip) * (k + 1) / 10) / s)), cv2.LINE_AA, 4)
                else:
                    lines = [p]
                for q in lines:
                    cv2.polylines(m, [np.round(self.px(q) * 16).astype(np.int32)], False, 255, max(1, round(w / s)), cv2.LINE_AA, 4)
            m = np.maximum(m, tips)
            a = (m.astype(np.float32) / 255 * alpha)[..., None] * where
            c = rgb(colour)
            if extra == 0 and "road" in kinds:
                c = c * tone * (1 - gate) + rgb("#CDBE9C") * gate
            return (col * (1 - a) + c * a).astype(np.float32)

        col = draw(("road", "way"), 7, "#4A3B2C", 0.62, col)
        col = draw(("street",), 3, "#4A3B2C", 0.3, col)
        col = draw(("street",), 0, "#CDBE9C", 0.8, col)
        return draw(("road", "way"), 0, "#D6BD88", 0.95, col)

    def roofs(self, col):
        """Every built thing seen from above, lowest first, with its shadow to the south-east."""
        s = self.s
        shadow = np.zeros((self.H, self.W), np.uint8)
        items = []
        for r in self.things["roofs"]:
            if r["tag"] in ("field", "ground", "outside", "retaining", "slope", "worldBossArena", "shrine") or r.get("id") in self.drawn or leafy(r):
                continue
            if r["tag"] == "cave":  # drawn as a cave's mouth (mouths)
                continue
            if r["tag"] == "landmark" and s > 1.5:
                continue
            p = self.px(r["pts"])
            hull = cv2.convexHull(p)
            if cv2.contourArea(hull) * s * s < 14:
                continue
            if np.abs(np.mean(r["pts"], 0)).max() > 600 and r["tag"] != "bridge":  # crumbs and bars say nothing on a map
                sides = sorted(v * s for v in cv2.minAreaRect(hull)[1])
                if r["tag"] in ("cliff", "crag", "traces") or sides[1] > 5 * sides[0] and sides[1] > 24 or s > 1.5 and sides[0] * sides[1] < 260:
                    continue
            items.append((r.get("y", r["h"]), r, hull))
        items.sort(key=lambda t: t[0])
        for _, r, hull in items:
            t = min(r["h"], 40) * 0.45 / s
            both = cv2.convexHull(np.concatenate([hull, hull + np.float32([t, t * 0.8])]))
            cv2.fillConvexPoly(shadow, np.round(both * 16).astype(np.int32), 255, cv2.LINE_AA, 4)
        a = blur(shadow.astype(np.float32) / 255, 2, s)[..., None] * 0.5
        col = (col * (1 - a) + col * rgb("#3A4468") * a).astype(np.float32)
        for _, r, hull in items:
            c = rgb(r["c"]) if r.get("c") else rgb(self.stand_in(r))
            if r["tag"] == "mushroom":  # a round cap, not the square part it is made of
                (x, y), k = cv2.minEnclosingCircle(hull)
                c = 0.55 * c + 0.45 * rgb("#7A6A5E")
                for k2, c2 in ((k * 0.72 + 1.6 / s, rgb("#2A2330")), (k * 0.72, c), (k * 0.36, np.clip(c * 1.25, 0, 1))):
                    cv2.circle(col, (int(x * 16), int(y * 16)), int(k2 * 16), tuple(float(v) for v in c2), -1, cv2.LINE_AA, 4)
                continue
            lum = float(c @ np.array([0.3, 0.59, 0.11]))
            c = np.clip(c * 1.15 + 0.10 + 0.05 * (lum < 0.3), 0, 1)
            c = c * min(1, 0.76 / max(float(c @ np.array([0.3, 0.59, 0.11])), 1e-3))  # nothing built outshines the marks
            if r["tag"] == "ramp":  # a street that climbs: its paving with a line at every slope, no roofs
                q = np.round(hull * 16).astype(np.int32)
                cv2.fillConvexPoly(col, q, tuple(float(v) for v in rgb("#BDB090")), cv2.LINE_AA, 4)
                cv2.polylines(col, [q], True, tuple(float(v) for v in rgb("#8F8369")), 1, cv2.LINE_AA, 4)
                continue
            if r["tag"] == "bridge" and np.abs(np.mean(r["pts"], 0)).max() > 600:  # a walkway in the wild: planks, not a scratch
                (x, y), (w, h), turn = cv2.minAreaRect(hull)
                hull = cv2.boxPoints(((x, y), (max(w, 11 / s), max(h, 11 / s)), turn))
                c = 0.35 * c + 0.65 * rgb("#A9835A")
            q = np.round(hull * 16).astype(np.int32)
            cv2.fillConvexPoly(col, q, tuple(float(v) for v in c), cv2.LINE_AA, 4)
            box = cv2.minAreaRect(hull)
            if r["tag"] == "bridge" and min(box[1]) * s > 7:  # a deck of slabs between two dark parapets
                b = cv2.boxPoints(box)
                if np.hypot(*(b[1] - b[0])) < np.hypot(*(b[2] - b[1])):
                    b = np.roll(b, -1, 0)
                c = c * 0.86
                cv2.fillConvexPoly(col, np.round(b * 16).astype(np.int32), tuple(float(v) for v in c), cv2.LINE_AA, 4)
                long, wide = b[1] - b[0], b[3] - b[0]
                n = max(3, int(np.hypot(*long) * s / 7))
                for k in range(1, n):
                    e = np.round((b[0] + long * k / n + np.float32([(0, 0), wide])) * 16).astype(np.int32)
                    cv2.line(col, tuple(map(int, e[0])), tuple(map(int, e[1])), tuple(float(v) for v in c * 0.72), 1, cv2.LINE_AA, 4)
                for side in (0.04, 0.96):
                    e = np.round((b[0] + wide * side + np.float32([(0, 0), long])) * 16).astype(np.int32)
                    cv2.line(col, tuple(map(int, e[0])), tuple(map(int, e[1])), tuple(float(v) for v in rgb("#4E463E")), max(1, round(2.8 / s)), cv2.LINE_AA, 4)
                continue
            if r["h"] > 7 and min(box[1]) * s > 8 and max(box[1]) * s < 60 and cv2.contourArea(hull) > 0.85 * box[1][0] * box[1][1]:
                p = cv2.boxPoints(box)  # a gable: a ridge along the roof, its north-west side in the light
                if np.hypot(*(p[1] - p[0])) < np.hypot(*(p[2] - p[1])):
                    p = np.roll(p, -1, 0)
                e0, e1 = (p[1] + p[2]) / 2, (p[3] + p[0]) / 2
                one, two = np.float32([p[0], p[1], e0, e1]), np.float32([p[2], p[3], e1, e0])
                lit = one if one.mean(0).sum() < two.mean(0).sum() else two
                cv2.fillConvexPoly(col, np.round(lit * 16).astype(np.int32), tuple(float(v) for v in np.clip(c * 1.18 + 0.03, 0, 1)), cv2.LINE_AA, 4)
                cv2.line(col, tuple(int(v * 16) for v in e0), tuple(int(v * 16) for v in e1), tuple(float(v) for v in c * 0.55),
                         max(1, round(1.2 / s)), cv2.LINE_AA, 4)
            cv2.polylines(col, [q], True, tuple(float(v) for v in rgb("#2A2330") * 0.8 + c * 0.2), max(1, round(1.3 / s)), cv2.LINE_AA, 4)
        return col

    def mouths(self, col):
        """Every cave's way in as a little rocky hill with a dark arch."""
        s, spots = self.s, []
        for r in self.things["roofs"]:
            if r["tag"] == "cave":
                c = np.mean(r["pts"], 0)
                for q in spots:
                    if np.hypot(*(q[0] / q[1] - c)) < 70:
                        q[0] += c
                        q[1] += 1
                        break
                else:
                    spots.append([c.copy(), 1])
        rock = self.mix("rock")

        def fill(pts, c):
            cv2.fillPoly(col, [np.round(np.float32(pts) * 16).astype(np.int32)], tuple(float(v) for v in np.clip(c, 0, 1)), cv2.LINE_AA, 4)
        for total, n in sorted(spots, key=lambda q: (q[0] / q[1])[1]):
            x, y = self.px([total / n])[0]
            i, j = int(x), int(y)
            if not (0 <= i < self.W and 0 <= j < self.H):
                continue
            k, c = 27 / s, rock[j, i]
            hill = [(-1.25, .55), (-1.1, -.1), (-.72, -.62), (-.3, -1.0), (.12, -.92), (.5, -1.08), (.86, -.5), (1.12, -.05), (1.3, .55)]
            at = lambda pts, g=1.0: [(x + a * k * g, y + b * k * g) for a, b in pts]
            fill(at([(a + .22, b + .12) for a, b in hill]), c * 0.35)
            fill(at(hill, 1.0 + 2.2 / (27 / max(s, 1))), rgb("#2A2330"))
            fill(at(hill), c * 0.72)
            fill(at([(-1.25, .55), (-1.1, -.1), (-.72, -.62), (-.3, -1.0), (.12, -.92), (.02, -.4), (.2, .55)]), c * 1.2 + 0.05)
            arch = [(np.cos(t) * .44, -.02 - np.sin(t) * .42) for t in np.linspace(0, np.pi, 12)]
            fill(at([(.44, .55)] + arch + [(-.44, .55)]), rgb("#1E1A24"))
        return col

    def models(self, col):
        """The placed Blender models drawn from above out of their own art. Returns the ids it drew."""
        s, fine = self.s, 2
        done, cache = set(), {}
        for m in self.things["models"]:
            path = art_of(m["model"])
            if m["id"] in BACKDROPS:
                done.add(m["id"])
                continue
            if not path:
                continue
            piece = m.get("piece") or {"mesh": "", "origin": (0, 0), "yaw": 0}
            key = (m["model"], piece["mesh"])
            if key not in cache:
                cache[key] = glb(path, m["hide"] if isinstance(m["hide"], list) else [], piece["mesh"])
            tri, paint = cache[key]
            # a piece of a set in its own frame: moved to its origin, turned back by its yaw (Blender x, y)
            yaw = np.radians(-piece["yaw"])
            bx, by = tri[..., 0] - piece["origin"][0], -tri[..., 2] - piece["origin"][1]
            bx, by = bx * np.cos(yaw) - by * np.sin(yaw), bx * np.sin(yaw) + by * np.cos(yaw)
            r = np.radians(m["rot"])
            wild = max(abs(m["x"]), abs(m["z"])) > 600
            lean = LEAN if wild else 0.0
            c, n, k = np.cos(r), np.sin(r), m["scale"]
            lx, lz, up = -bx * k, by * k, tri[..., 1] * k  # Logic/ModelFrame.point; glTF (x, y, z) = Blender (x, z, -y)
            q = np.stack([(m["x"] + lx * c + lz * n - FRAME[0]) / s, (m["z"] - lx * n + lz * c - FRAME[1]) / s, up / s], -1)
            if wild:
                q[..., 2] *= 1.25
                q[..., 1] -= lean * (q[..., 2] - np.percentile(q[..., 2], 5))
            x0, y0 = np.floor(q[..., :2].min((0, 1))).astype(int) - 2
            x1, y1 = np.ceil(q[..., :2].max((0, 1))).astype(int) + 14
            if x0 < 0 or y0 < 0 or x1 >= self.W or y1 >= self.H:
                continue
            q = (q - np.array([x0, y0, 0])) * fine
            out = np.zeros(((y1 - y0) * fine, (x1 - x0) * fine, 3), np.float32)
            high = np.full(out.shape[:2], -1e9, np.float32)
            above(q.astype(np.float32), paint, out, high, lean)
            a = (high > -1e8).astype(np.float32)
            floor = np.percentile(high[a > 0], 12) if a.any() else 0
            tall = np.where(a > 0, np.clip(high - floor, 0, 60 * fine / s), 0)
            # shadow: the heights pushed to the south-east
            shadow = np.zeros_like(a)
            for t in range(1, max(2, int(40 / s) + 1)):
                M = np.float32([[1, 0, t], [0, 1, t * 0.8]])
                shadow = np.maximum(shadow, (cv2.warpAffine(tall, M, a.shape[::-1]) > tall + t * 1.4).astype(np.float32))
            # the pen along every step in height, and round the whole
            flat = np.where(a > 0, high, floor - 8 * fine / s)
            step = np.maximum(np.abs(np.diff(flat, axis=0, prepend=flat[:1])), np.abs(np.diff(flat, axis=1, prepend=flat[:, :1])))
            small = wild and s > 1.5  # a small picture of a place: a few broad strokes, not every beam of it
            line = cv2.GaussianBlur((smooth(9 * fine / s, 17 * fine / s, step) if small else smooth(2.5 * fine / s, 6 * fine / s, step)), (0, 0), min(1.1 * fine / s, 1.1) + 0.2)
            line = np.clip(line * 2.2, 0, min(0.9, 1.1 / s + 0.12)) * a
            out = kuwahara(out, max(1, round((2.4 if s < 1.5 else 9 if small else 5) * fine / s)))
            tone = (out @ np.array([0.3, 0.59, 0.11], np.float32))[..., None] + 1e-3
            tones = 3 if small else 7
            step = tone * tones  # a few flat tones, as laid with a brush
            out = out * (0.35 + 0.65 * (np.floor(step) + smooth(0.35, 0.65, step - np.floor(step)) + 0.35) / tones / tone)
            size = (x1 - x0, y1 - y0)
            out[a > 0] *= (1 - 0.42 * shadow[a > 0])[:, None]
            out = 0.05 + out * 1.18
            out = np.clip(np.where(out > 0.62, 0.62 + (out - 0.62) * 0.38, out), 0, 1) * a[..., None]
            C = cv2.resize(out * a[..., None], size, interpolation=cv2.INTER_AREA)
            L = cv2.resize(line, size, interpolation=cv2.INTER_AREA)[..., None]
            if max(abs(m["x"]), abs(m["z"])) > 600:
                solid = self.standing(high, a, s / fine)
                out, line, shadow = out * solid[..., None], line * solid, shadow * (0.35 + 0.65 * solid)
                C = cv2.resize(out * a[..., None], size, interpolation=cv2.INTER_AREA)
                L = cv2.resize(line, size, interpolation=cv2.INTER_AREA)[..., None]
                a = a * solid
                mass = (solid > 0.6).astype(np.uint8)  # and the pen round all that stands
                ring = cv2.morphologyEx(mass, cv2.MORPH_GRADIENT, np.ones((5, 5) if small else (3, 3), np.uint8)).astype(np.float32)
                ring = np.clip(blur(ring, 0.5, s / fine) * 1.6, 0, 0.95) * min(1, 1.95 / s)
                grass = np.clip((out[..., 1] - np.maximum(out[..., 0], out[..., 2])) * 14 - 0.2, 0, 1)
                ring = ring * (1 - 0.9 * blur(grass.astype(np.float32), 2, s / fine))  # no pen round a piece of lawn
                L = np.maximum(L, cv2.resize(ring, size, interpolation=cv2.INTER_AREA)[..., None])
            if self.far and wild:  # from afar only the great places are drawn, the rest is a faint touch of paint
                k = 0.35 + 0.65 * smooth(110, 210, max(x1 - x0, y1 - y0) * s)
                a, L, C = a * k, L * k, C * k
            A = cv2.resize(a, size, interpolation=cv2.INTER_AREA)[..., None]
            S = cv2.resize(shadow * (1 - a), size, interpolation=cv2.INTER_AREA)[..., None] * (0.6 if small else 0.42)
            at = col[y0:y1, x0:x1]
            # the art's own colours, washed towards the ground they stand on
            grey = C @ np.array([0.3, 0.59, 0.11], np.float32)
            wash = blur(at.copy(), 60, s) * A
            if wild:  # no black on a painted map: the darks lifted, the art's colours kept
                lit = A * 0.16 + C * 0.95
                # its turf is the land's own: no bright island on a dark forest floor
                turf = np.clip((C[..., 1:2] - np.maximum(C[..., :1], C[..., 2:])) * 14 / np.maximum(A, 0.2) - 0.35, 0, 1) * 0.92 * (1 - 0.7 * L)
                lit = lit * (1 - turf) + wash * (0.72 + 0.75 * grey[..., None]) * turf
                C = 0.90 * lit + 0.10 * wash * (0.6 + 1.1 * grey[..., None])
                even = C @ np.array([0.3, 0.59, 0.11], np.float32)
                C = np.clip(even[..., None] + (C - even[..., None]) * (1.35 if small else 1.15), 0, 1) * (1.08 if small else 1)
                C, A = C * (1 - 0.75 * turf), A * (1 - 0.75 * turf)
            else:
                C = 0.62 * (0.72 * C + 0.28 * grey[..., None]) + 0.38 * wash * (0.55 + 1.1 * grey[..., None])
            C = C * (1 - L) + rgb("#2A2330") * L * A
            at[:] = (at * (1 - S) + at * rgb("#3A4468") * S) * (1 - A) + C
            done.add(m["id"])
        return done

    def standing(self, high, a, s):
        """How much of a placed model shows (0-1): what stands up in full, the plate of ground it came with hardly
        and never up to its edge, so a place grows out of the painted ground. s = studs a pixel."""
        on = a > 0
        if not on.any():
            return a
        low = float(np.percentile(high[on], 12))
        h = np.where(on, high, low).astype(np.float32) * s
        k = max(3, int(34 / s) | 1)
        under = blur(cv2.erode(h, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))), 8, s)
        rise = np.maximum(smooth(1.6, 3.6, h - under), smooth(9, 13, h - low * s)) * on
        # crumbs smaller than a hut's corner are noise on a map
        n, tag, stats, _ = cv2.connectedComponentsWithStats((rise > 0.5).astype(np.uint8), connectivity=8)
        small = stats[:, cv2.CC_STAT_AREA] * s * s < 16
        small[0] = False
        rise = np.where(small[tag], rise * 0.25, rise)
        deep = cv2.distanceTransform(np.pad(on, 1).astype(np.uint8), cv2.DIST_L2, 5)[1:-1, 1:-1] * s
        return np.clip(np.maximum(blur(rise.astype(np.float32), 0.8, s), 0.12 * smooth(4, 40, deep)), 0, 1).astype(np.float32) * on

    def stand_in(self, r):
        """The paint of a building whose art is not in the repository: its roof's over most of it, stone below."""
        if not hasattr(self, "roofOf"):
            self.roofOf, self.topOf = {}, {}
            for m in self.things["models"]:
                for folder in ("Town", "WorldModels"):
                    path = "src/shared/Data/%s/Models/%s.luau" % (folder, m["model"])
                    if os.path.exists(path):
                        found = re.search(r'\["dach\w*"\] = "(#\w+)"', open(path).read())
                        self.roofOf[m["id"]] = found[1] if found else "#7B7468"
            for q in self.things["roofs"]:
                if "id" in q:
                    self.topOf[q["id"]] = max(self.topOf.get(q["id"], 0), q["h"])
        i = r.get("id")
        if i in self.roofOf and r["h"] > 0.32 * self.topOf[i] and r["h"] > 7:
            return self.roofOf[i]
        return "#A39A88"

    def trees(self, col):
        """The game's own trees as little painted crowns, plus woods on the hills past the edge."""
        s = self.s
        rng = np.random.default_rng(4)
        T = []
        for t in self.things["trees"]:  # the game's rows along a land's edge are thinned: a row reads as a ruled line
            i, j = int((t[0] - FRAME[0]) / s), int((t[1] - FRAME[1]) / s)
            edge = 0 <= i < self.W and 0 <= j < self.H and self.rim[j, i] > -75 and np.hypot(t[0], t[1]) > 640
            if not edge or (t[0] * 5.7 + t[1] * 9.1) % 1 < 0.3:
                T.append((t[0], t[1], t[2], 0))
        for r in self.things["roofs"]:  # the city's trees are built of parts
            if leafy(r):
                x, z = np.mean(r["pts"], 0)
                T.append((x, z, "city" if r["h"] > 9 else "bush", 0))
        house = np.zeros((self.H, self.W), np.uint8)  # no crown on a wall or a statue
        for r in self.things["roofs"]:
            if r["h"] > 8 and r["tag"] in ("townmodel", "special", "plaza", "fountain") and not leafy(r):
                cv2.fillConvexPoly(house, cv2.convexHull(np.round(self.px(r["pts"])).astype(np.int32)), 255)
        n = 26000
        xs, zs, ix, iz = self.scatter(rng, n)
        wood = noise(self.X, self.Z, 330, 91, 3)
        ok = (self.D[iz, ix] > 34) & (self.coast[iz, ix] > 34) & (self.peak[iz, ix] < 0.26 + 0.12 * wood[iz, ix]) & ~self.sea[iz, ix]
        ok &= (wood[iz, ix] > -0.25) & (self.w["ash"][iz, ix] < 0.4 + 0.4 * rng.random(len(xs)))
        T += [(x, z, "any", 1) for x, z in zip(xs[ok], zs[ok])]
        # woods: leafy ground inside the edge is a forest floor in the game
        leaf = self.mat == self.names.index("LeafyGrass")
        built = np.zeros((self.H, self.W), np.uint8)
        for r in self.things["roads"]:
            cv2.polylines(built, [np.round(self.px(r["pts"])).astype(np.int32)], False, 255, max(1, round((r["w"] + 34) / s)))
        for r in self.things["roofs"]:
            cv2.fillConvexPoly(built, cv2.convexHull(np.round(self.px(r["pts"])).astype(np.int32)), 255)
        free = (cv2.dilate(built, np.ones((3, 3), np.uint8)) == 0) & (self.wet < 0.1)
        thick = noise(self.X, self.Z, 170, 92, 3)
        ok = (leaf[iz, ix] | (thick[iz, ix] > 0.42) & (self.w["green"][iz, ix] > 0.5) & (np.hypot(xs, zs) > 620)) & free[iz, ix] & self.open[iz, ix] & (thick[iz, ix] > 0.12)
        T += [(x, z, "any", 1) for x, z in zip(xs[ok], zs[ok])]
        # a belt of woods along a land's edge, so no straight line shows where the ground ends
        belt = noise(self.X, self.Z, 120, 93, 3)
        m = 60000
        xs, zs, ix, iz = self.scatter(rng, m)
        m = len(xs)
        ok = (self.wall[iz, ix] > 0.12 + 0.3 * rng.random(m)) & free[iz, ix] & (belt[iz, ix] > -0.12) & ~self.sea[iz, ix]
        ok &= (self.w["ash"][iz, ix] < 0.5) & (rng.random(m) < 1 - 0.55 * self.w["frost"][iz, ix])
        T += [(x, z, "any", 1) for x, z in zip(xs[ok], zs[ok])]
        if s > 1.5:  # from a distance a tree alone in a field is only noise
            P = np.array([(t[0], t[1]) for t in T], np.float32)
            near = cKDTree(P).query_ball_point(P, 46, return_length=True)
            T = [t for t, k in zip(T, near) if k >= 4 or t[2] in ("giantOak", "city") or (t[0] * 7.3 + t[1] * 3.1) % 1 < (0.1 if self.far else 0.3)]
        T.sort(key=lambda t: t[1])
        lift = self.lift
        names = list(PAINT)
        W = np.stack([self.w[c] for c in names], -1)
        paint = {c: [rgb(h) for h in PAINT[c]["tree"]] for c in names}
        way = np.zeros((self.H, self.W), np.uint8)  # no tree stands on a road
        for r in self.things["roads"]:
            if r["kind"] != "tunnel":
                cv2.polylines(way, [np.round(self.px(r["pts"])).astype(np.int32)], False, 255, max(1, round((r["w"] * 1.25 + 22) / s)))
        bank = blur(self.wetnow, 7, s)
        shade = np.zeros((self.H, self.W), np.uint8)
        spots = []
        for x, z, kind, extra in T:
            px, pz = (x - FRAME[0]) / s, (z - FRAME[1]) / s
            i, j = int(px), int(pz)
            if not (0 <= i < self.W and 0 <= j < self.H) or bank[j, i] > 0.12:
                continue
            c = names[int(np.argmax(W[j, i]))]
            pine = "ine" in kind or kind == "any" and rng.random() < {"green": .25, "dusk": .8, "ash": .1, "frost": 1, "coast": .5}[c]
            bare = kind in ("dead", "duskDead", "charredStump", "burntTree", "frozenDead", "blackDead", "deadPalm", "iceSpike") or (kind == "any" and c == "ash")
            if kind == "charredStump" or way[j, i] or kind in ("city", "bush") and house[j, i]:
                continue
            r = (13 if kind == "giantOak" else 5 if kind == "bush" else 9.5) * (0.8 + 0.45 * rng.random()) * (1.3 if c == "dusk" else 1) / s
            pz -= lift[j, i]
            spots.append((px, pz, r, c, pine, bare, rng.random()))
            cv2.ellipse(shade, ((px + r * .55) , (pz + r * .35)) and (int((px + r * .5) * 16), int((pz + r * .3) * 16)),
                        (int(r * 1.15 * 16), int(r * .6 * 16)), 0, 0, 360, 255, -1, cv2.LINE_AA, 4)
        a = blur(shade.astype(np.float32) / 255, 2, s)[..., None] * 0.5
        col = (col * (1 - a) + col * rgb("#323E60") * a).astype(np.float32)

        def poly(pts, c):
            cv2.fillConvexPoly(col, np.round(np.float32(pts) * 16).astype(np.int32), tuple(float(v) for v in np.clip(c, 0, 1)), cv2.LINE_AA, 4)

        def disc(x, y, r, c):
            cv2.circle(col, (int(x * 16), int(y * 16)), int(r * 16), tuple(float(v) for v in np.clip(c, 0, 1)), -1, cv2.LINE_AA, 4)

        pen = rgb("#22301F")  # a dark green pen, lighter than the mountains'
        rim = 1.0 + 0.6 / max(9.5 / s, 1)
        for x, y, r, c, pine, bare, q in spots:
            if not pine and not bare:
                disc(x, y - r * .6, r * .86 * rim + 0.4, pen)
        for x, y, r, c, pine, bare, q in spots:
            dark, mid, lit = paint[c]
            if pine:
                poly([(x - r * .98, y + r * .12), (x + r * .98, y + r * .12), (x, y - r * 2.62)], pen)
            v = 0.9 + 0.22 * q
            if bare:
                tip = x + (q - .5) * r * .5  # a bare trunk with two boughs
                for wide, c2 in ((4.4, rgb("#2A2330")), (2.2, rgb("#8A7A66") if c != "ash" else rgb("#5B4A40"))):
                    for a, b in (((x, y), (tip, y - r * 1.7)), ((x + (tip - x) * .45, y - r * .75), (x - r * .6, y - r * 1.35)),
                                 ((x + (tip - x) * .6, y - r), (x + r * .6, y - r * 1.55))):
                        cv2.line(col, (int(a[0] * 16), int(a[1] * 16)), (int(b[0] * 16), int(b[1] * 16)),
                                 tuple(float(k) for k in c2), max(1, round(wide / s)), cv2.LINE_AA, 4)
            elif pine:
                for k, (w, b, t) in enumerate(((.8, 0, 1.3), (.62, .7, 1.9), (.4, 1.35, 2.4))):
                    poly([(x - r * w, y - r * b), (x + r * w, y - r * b), (x, y - r * t)], dark * v)
                    poly([(x - r * w, y - r * b), (x - r * w * .1, y - r * b), (x, y - r * t)], lit * v if k else mid * v)
            else:
                disc(x, y - r * .6, r * .86, dark * v)
                disc(x - r * .14, y - r * .76, r * .66, mid * v)
                disc(x - r * .3, y - r * .95, r * .36, lit * v)
        return col

    def peaks(self, col):
        """The mountains past the edge as single drawn peaks, like in an old book: a lit west face, a hatched east
        one, snow by the climate. North to south, so the nearer peak stands before the farther."""
        s, rng = self.s, np.random.default_rng(12)
        score = blur(self.peak, 26, s)
        near = cv2.distanceTransform((~self.sea).astype(np.uint8), cv2.DIST_L2, 5) * s
        spots, grid = [], {}
        xs, zs, ix, iz = self.scatter(rng, 60000)
        order = np.argsort(-score[iz, ix], kind="stable")
        for i in order:
            x, z = xs[i], zs[i]
            c, r = int((x - FRAME[0]) / s), int((z - FRAME[1]) / s)
            v = score[r, c]
            if v < 0.13:
                break
            if self.D[r, c] < 26 or near[r, c] < 60:
                continue
            # few great peaks, many small ones, and gaps where woods stand
            q = rng.random()
            if q > 0.5 + 0.9 * min(v, 0.62):
                continue
            tall = (40 + 150 * min(v, 0.62) / 0.62) * (0.62 + 0.75 * rng.random() ** 1.6) * (2.1 if self.far else 1)
            # a peak never stands over open ground north of it: only as tall as the wall is deep, plus a little
            up = max(r - int(tall * 0.75 / s), 0)
            if self.open[up:r, c].any():
                tall = min(tall, (70 + 26 * rng.random()) * (1.5 if self.far else 1))
                if self.open[max(r - int(tall * 0.6 / s), 0):r, c].any():
                    continue
            gap = tall * 0.44 + 6
            cell = (int(x // 60), int(z // 60))
            if any((x - a) ** 2 + ((z - b) * 1.5) ** 2 < ((gap + g) * 0.62) ** 2
                   for i2 in range(-5, 6) for j2 in range(-5, 6) for a, b, g in grid.get((cell[0] + i2, cell[1] + j2), ())):
                continue
            grid.setdefault(cell, []).append((x, z, gap))
            spots.append((z, x, tall, r, c))
        spots.sort()
        # the ground between the peaks is the range's own dark foot, not a lawn
        foot_ = np.zeros((self.H, self.W), np.uint8)
        for z, x, tall, r, c in spots:
            cv2.ellipse(foot_, (c, r - int(tall * 0.12 / s)), (max(1, int(tall * 0.72 / s)), max(1, int(tall * 0.34 / s))), 0, 0, 360, 255, -1)
        a = blur(foot_.astype(np.float32) / 255, 16, s)[..., None] * 0.62
        col = (col * (1 - a) + (0.55 * self.mix("low") + 0.45 * self.mix("peak")) * 0.62 * a).astype(np.float32)
        col = np.ascontiguousarray(col)
        rock, cap, low = self.mix("peak"), self.mix("cap"), self.mix("low")
        f = 3
        pen = rgb("#2A2330")
        for z, x, tall, r, c in spots:
            h = tall / s * f
            half = h * (0.56 + 0.14 * rng.random())
            w, H = int(half * 2.5) + 8, int(h * 1.25) + 8
            pic, a = np.zeros((H, w, 3), np.float32), np.zeros((H, w), np.float32)
            cx, foot = w / 2, h * 1.12
            peakx = cx + (rng.random() - 0.5) * half * 0.5
            base = rock[r, c] * (0.92 + 0.16 * rng.random())
            lit, dim = base * 1.22 + np.array([0.09, 0.06, 0.01]), base * 0.60 + np.array([0.0, 0.005, 0.035])

            def side(sign, steps=5):
                pts = []
                for k in range(1, steps):
                    t = k / steps
                    pts.append((peakx + (cx + sign * half - peakx) * (t ** 0.86) + (rng.random() - 0.5) * half * 0.16,
                                foot - h * (1 - t) + (rng.random() - 0.5) * h * 0.07))
                return pts + [(cx + sign * half, foot)]

            tip = (peakx, foot - h)
            left, right = side(-1), side(1)
            ridge = [tip]
            for k in range(1, 5):
                t = k / 4
                ridge.append((peakx + half * (0.05 + 0.20 * t) + half * 0.13 * (-1) ** k * (1 - 0.3 * t), foot - h * (1 - t)))

            def fill(img, pts, v):
                cv2.fillPoly(img, [np.round(np.float32(pts) * 8).astype(np.int32)], v, cv2.LINE_AA, 3)

            def stroke(pts, width, v=pen):
                cv2.polylines(pic, [np.round(np.float32(pts) * 8).astype(np.int32)], False, tuple(float(q) for q in v),
                              max(1, round(width * f / s)), cv2.LINE_AA, 3)

            fill(a, [tip] + right + left[::-1], 1.0)
            pic[:] = lit
            fill(pic, [tip] + right + ridge[::-1], tuple(float(q) for q in dim))
            snow = np.clip(0.30 + 0.5 * self.w["frost"][r, c] + 0.12 * self.w["dusk"][r, c] - 0.6 * self.w["ash"][r, c]
                           - 0.25 * self.w["coast"][r, c], 0, 0.7) * (tall > 95 - 60 * self.w["frost"][r, c])
            if snow > 0.05:
                d = h * snow

                def at(line, y):
                    for (x0, y0), (x1, y1) in zip(line, line[1:]):
                        if y0 <= y <= y1:
                            return x0 + (x1 - x0) * (y - y0) / max(y1 - y0, 1e-3)
                    return line[-1][0]
                L, R = [tip] + left, [tip] + right
                y = foot - h + d
                mid = at(ridge, y)
                xl, xr = at(L, y), at(R, y)
                teeth = lambda u, v: [(u + (v - u) * t / 4, y + (d * 0.34 if t % 2 else -d * 0.12)) for t in range(5)]
                cc = cap[r, c]
                clipL = [p for p in L if p[1] < y]
                clipR = [p for p in R if p[1] < y]
                clipM = [p for p in ridge if p[1] < y]
                fill(pic, clipL + teeth(xl - 4, mid) + clipM[::-1], tuple(float(q) for q in np.clip(cc * 1.04, 0, 1)))
                fill(pic, clipM + teeth(mid, xr + 4) + clipR[::-1],
                     tuple(float(q) for q in cc * np.array([0.70, 0.76, 0.88])))
            for k in range(4):  # hatching down the dark face
                t = 0.22 + 0.19 * k
                i = min(int(t * 4), 3)
                q = t * 4 - i
                x0 = ridge[i][0] * (1 - q) + ridge[i + 1][0] * q
                y0 = ridge[i][1] * (1 - q) + ridge[i + 1][1] * q
                stroke([(x0 + h * .03, y0), (x0 + h * (.15 + .06 * rng.random()), y0 + h * .22)], 2.0, pen * 0.6 + dim * 0.4)
            stroke(ridge[:4], 2.4, pen * 0.75 + dim * 0.25)
            for k in range(2):
                x0, y0 = left[1 + k][0] + half * (0.20 + .1 * k), left[1 + k][1] + h * 0.05
                stroke([(x0, y0), (x0 - h * .07, y0 + h * .17)], 1.8, base * 0.72)
            stroke([left[-1]] + left[-2::-1] + [tip] + right, 3.2)
            fade = np.clip((foot + h * 0.02 - np.arange(H)) / (h * 0.26), 0, 1)[:, None]
            a *= fade
            # onto the picture
            ox, oy = (x - FRAME[0]) / s * f - cx, (z - FRAME[1]) / s * f - foot
            X0, Y0 = int(np.floor(ox / f)), int(np.floor(oy / f))
            W2, H2 = w // f + 2, H // f + 2
            M = np.float32([[1 / f, 0, ox / f - X0], [0, 1 / f, oy / f - Y0]])
            A = cv2.warpAffine(cv2.GaussianBlur(a, (0, 0), f * 0.4), M, (W2, H2), flags=cv2.INTER_LINEAR)
            C = cv2.warpAffine(cv2.GaussianBlur(pic * a[..., None], (0, 0), f * 0.4), M, (W2, H2), flags=cv2.INTER_LINEAR)
            if X0 < 0 or Y0 < 0 or X0 + W2 > self.W or Y0 + H2 > self.H:
                continue
            at_ = col[Y0:Y0 + H2, X0:X0 + W2]
            at_[:] = at_ * (1 - A[..., None]) + C
            self.cover[Y0:Y0 + H2, X0:X0 + W2] = np.maximum(self.cover[Y0:Y0 + H2, X0:X0 + W2], A)
        return col

    def ink(self, col, amount):
        """Dark pen along the ridges, the coast and the edge of the mountains."""
        s = self.s
        top = self.top.astype(np.float32)
        jump = np.abs(np.diff(top, axis=0, prepend=top[:1]))
        ridge = smooth(9 / s, 40 / s, jump)
        sea = self.sea.astype(np.float32)
        gy, gx = np.gradient(blur(sea, 1.5, s))
        line = np.clip(np.hypot(gx, gy) * 2.6, 0, 1) * (1 - np.clip(blur(self.wetnow, 6, s) * 1.6, 0, 1))
        a = np.clip(np.maximum(blur(ridge, 1.2, s) * 1.1, line * .8), 0, 1)[..., None] * amount
        return col * (1 - a) + rgb("#231F2B") * a

    def paint(self):
        s = self.s
        flat = self.light(self.base())
        flat = self.waters(flat)
        self.lift = np.where(self.sea, 0, self.mount * 0.62 / s).astype(np.float32)
        level = blur((self.lift < 0.5).astype(np.float32), 6, s)[..., None]  # 1 where nothing is pushed north
        flat = self.roads(flat, 1 - level)
        out, self.top = flat.astype(np.float32).copy(), np.full(self.lift.shape, -1, np.int32)
        stand(flat.astype(np.float32), self.lift, out, self.top)
        col = kuwahara(out, max(1, round(5 / s)))
        self.cover = np.zeros((self.H, self.W), np.float32)
        col = self.ink(col, {"painted": 0.25, "hybrid": 0.6, "ink": 0.85}[self.style]).astype(np.float32)
        col = self.roads(col, level)  # on level ground over the brushwork: its strokes would leave their edges in steps
        col = np.ascontiguousarray(col)
        self.drawn = self.models(col)
        col = np.ascontiguousarray(self.roofs(col))
        col = self.mouths(self.bridges(np.ascontiguousarray(self.strokes(self.pen(col)))))
        col = self.trees(col)
        col = self.peaks(np.ascontiguousarray(col))
        col = self.book(col)
        if self.style == "ink":
            col = self.parchment(col)
        return self.grade(col)

    def pen(self, col):
        """A thin pen line round what is built, so houses read as drawn and not as photographed."""
        grey = blur((col @ np.array([0.3, 0.59, 0.11], np.float32)).astype(np.float32), 2, self.s)
        gz, gx = np.gradient(grey)
        built = np.zeros((self.H, self.W), np.uint8)
        for r in self.things["roofs"]:
            if r["tag"] not in ("field", "ground", "outside", "retaining", "slope", "worldBossArena"):
                cv2.fillConvexPoly(built, cv2.convexHull(np.round(self.px(r["pts"])).astype(np.int32)), 255)
        mask = blur((built > 0).astype(np.float32), 5, self.s)
        a = (np.clip(np.hypot(gx, gz) * 4 * max(self.s, 1.4) - 0.2, 0, 0.85) * np.clip(mask * 2, 0, 1))[..., None]
        return (col * (1 - a) + rgb("#2A2330") * a).astype(np.float32)

    def strokes(self, col):
        """The pen on open ground, as in an old book: hatching down the cliffs, tufts of grass, ripples of the dunes, cracks
        in the snow. Nothing on roads, water and places, nothing in the far picture."""
        if self.far:
            return col
        s, rng = self.s, np.random.default_rng(23)
        busy = np.zeros((self.H, self.W), np.uint8)
        for r in self.things["roads"]:
            if r["kind"] != "tunnel":
                cv2.polylines(busy, [np.round(self.px(r["pts"])).astype(np.int32)], False, 255, max(1, round((r["w"] * 1.25 + 26) / s)))
        for r in self.things["roofs"]:
            cv2.fillConvexPoly(busy, cv2.convexHull(np.round(self.px(r["pts"])).astype(np.int32)), 255)
        free = (cv2.dilate(busy, np.ones((max(3, round(12 / s) | 1),) * 2, np.uint8)) == 0) & (blur(self.wetnow, 9, s) < 0.05) & ~self.sea
        free &= np.hypot(self.X, self.Z) > 640
        gz, gx = np.gradient(blur(self.h, 6, s), s)
        dark, light = np.zeros((self.H, self.W), np.uint8), np.zeros((self.H, self.W), np.uint8)
        wide = max(1, round(1.5 / s))

        def line(m, pts):
            cv2.polylines(m, [np.round(self.px(pts) * 16).astype(np.int32)], False, 255, wide, cv2.LINE_AA, 4)
        # cliffs: short strokes down the fall, close together
        n, tag, stats, _ = cv2.connectedComponentsWithStats((self.steep > 0.3).astype(np.uint8), connectivity=8)
        long = stats[:, cv2.CC_STAT_AREA] * s * s > 1800  # a hummock is no cliff
        long[0] = False
        rows = np.argwhere(long[tag] & free & self.open)
        used = {}
        for r, c in rows[rng.permutation(len(rows))]:
            x, z = self.X[r, c], self.Z[r, c]
            cell = (int(x // 8), int(z // 8))
            if cell in used:
                continue
            used[cell] = True
            d = np.array([gx[r, c], gz[r, c]])
            d = -d / max(float(np.hypot(*d)), 1e-3)
            n = (6 + 7 * rng.random()) / 2
            line(dark, [(x - d[0] * n, z - d[1] * n), (x + d[0] * n + rng.normal(), z + d[1] * n + rng.normal())])
        # open ground
        xs, zs, ix, iz = self.scatter(rng, 90000)
        patch = noise(self.X, self.Z, 230, 57, 3)
        ok = free[iz, ix] & self.open[iz, ix] & (self.steep[iz, ix] < 0.1) & (patch[iz, ix] > -0.1) & (self.wall[iz, ix] < 0.3)
        names = list(PAINT)
        used = {}
        for x, z, c, r in zip(xs[ok], zs[ok], ix[ok], iz[ok]):
            land = names[int(np.argmax([self.w[n][r, c] for n in names]))]
            size = 52 if land == "ash" else 44
            i, j = int(x // size), int(z // size)
            if any((i + a, j + b) in used for a in (-1, 0, 1) for b in (-1, 0, 1)):
                continue
            used[(i, j)] = True
            k = 0.8 + 0.5 * rng.random()
            if land == "ash":  # a ripple of sand, its lit side beside it
                t = np.linspace(-1, 1, 7)
                arc = np.stack([x + t * 17 * k, z - (1 - t * t) * 6 * k], 1)
                line(dark, arc)
                line(light, arc + (0, 3.2))
            elif land == "frost":  # the wind's line in the snow
                t = np.linspace(-1, 1, 7)
                wave = np.stack([x + t * 15 * k, z + np.sin(t * 2.6) * 2.8 * k], 1)
                line(dark, wave)
                line(light, wave - (0, 2.8))
            else:  # a tuft
                for a in (-0.55, -0.1, 0.4):
                    line(dark, [(x + a * 7 * k, z), (x + a * 13 * k, z - (8 - 5 * abs(a)) * k)])
        a, b = dark.astype(np.float32)[..., None] / 255, light.astype(np.float32)[..., None] / 255
        a = a * (0.42 + 0.22 * self.steep[..., None]) * (1 - 0.3 * self.w["frost"][..., None])
        col = col * (1 - a) + col * 0.42 * a
        return (col * (1 - b * 0.3) + np.clip(col * 1.3 + 0.06, 0, 1) * b * 0.3).astype(np.float32)

    def book(self, col):
        """Paint on old paper: warmer, a little faded, the sheet's grain through it."""
        grey = (col @ np.array([0.3, 0.59, 0.11], np.float32))[..., None]
        col = 0.80 * col + 0.20 * grey
        sheet = rgb("#F0DDB4")
        col = col * (0.35 + 0.65 * sheet / sheet.max()) * 1.06
        grain = 1 + 0.045 * noise(self.X, self.Z, 420, 70, 5) + 0.035 * noise(self.X, self.Z, 16, 71, 2)
        return (col * grain[..., None]).astype(np.float32)

    def parchment(self, col):
        grey = (col @ np.array([0.3, 0.59, 0.11], np.float32))[..., None]
        sheet = rgb("#D9C59A") * (1 + 0.06 * noise(self.X, self.Z, 300, 70, 5) + 0.03 * noise(self.X, self.Z, 14, 71, 2))[..., None]
        wash = 0.45 * col + 0.55 * grey
        k = np.clip(wash / 0.55, 0, 1.45)
        return np.clip(sheet * (0.25 + 0.75 * k), 0, 1)

    def grade(self, col):
        s = self.s
        # mist over the outer sea so the picture has no hard end
        ex = np.minimum(self.X - WORLD[0], WORLD[0] + WORLD[2] - self.X)
        ez = np.minimum(self.Z - WORLD[1], WORLD[1] + WORLD[3] - self.Z)
        edge = np.minimum(ex, ez) + 60 * noise(self.X, self.Z, 300, 33, 4)
        a = (1 - smooth(0, 420, edge))[..., None]
        end = rgb(SEA) if self.style != "ink" else rgb("#C4AE80")
        col = col * (1 - a) + end * a
        return np.clip(self.rose(np.ascontiguousarray(col.astype(np.float32))), 0, 1)

    def rose(self, col):
        """A compass rose on the open sea in the south-east, in the sea's own tones."""
        x, z, R = ROSE
        ink = np.zeros((self.H, self.W), np.float32)
        light = np.zeros((self.H, self.W), np.float32)

        def shape(m, pts):
            q = np.round(self.px([(x + a, z + b) for a, b in pts]) * 16).astype(np.int32)
            cv2.fillPoly(m, [q], 1.0, cv2.LINE_AA, 4)

        def ring(r, wide):
            c = self.px([(x, z)])[0]
            cv2.circle(light, (int(c[0] * 16), int(c[1] * 16)), int(r / self.s * 16), 1.0, max(1, round(wide / self.s)), cv2.LINE_AA, 4)
        ring(R * 0.62, 5)
        ring(R * 0.70, 3)
        for turn, long, wide in ((45, 0.66, 0.13), (0, 1.0, 0.17)):
            for k in range(4):
                a = np.radians(turn + 90 * k)
                t = np.array([np.sin(a), -np.cos(a)])
                for side in (-1, 1):
                    n = np.array([np.sin(a + side * np.pi / 4), -np.cos(a + side * np.pi / 4)])
                    pts = [(0, 0), tuple(t * R * long), tuple(n * R * wide)]
                    shape(light, pts)
                    if side > 0:
                        shape(ink, pts)
        w = self.sea.astype(np.float32)
        col = col * (1 - (light * w * 0.62)[..., None]) + rgb("#D6CBA2") * (light * w * 0.62)[..., None]
        return col * (1 - (ink * w * 0.55)[..., None]) + rgb("#1E3440") * (ink * w * 0.55)[..., None]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder")
    p.add_argument("out")
    p.add_argument("--style", default="hybrid")
    p.add_argument("--scale", type=float, default=4)
    p.add_argument("--far", action="store_true", help="the picture of the farthest zoom: main roads only")
    p.add_argument("--part", type=float, nargs=4, help="x z width height in studs: only this part of the world")
    o = p.parse_args()
    FRAME = tuple(o.part) if o.part else WORLD
    img = Painter(o.folder, o.scale, o.style, o.far).paint()
    cv2.imwrite(o.out, (img[..., ::-1] * 255 + 0.5).astype(np.uint8))
