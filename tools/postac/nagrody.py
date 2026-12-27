"""The fourteen reward outfits on body B (docs/zespol/postac/NAGRODY.md): finished layers of one outfit, some of them left
out, one new colour map and one small new rigid ornament. The outfits and their paint: nagrody_stroje.py.

    python -I tools/postac/nagrody.py maps  --out DIR [--only a,b]        DIR/<id>_mapa.png (alpha = the dyed cloth), <id>.json
    python -I tools/postac/nagrody.py sheet --out DIR [--only a,b]        DIR/<id>_arkusz.png: man and woman, at rest, running, 1x
    python -I tools/postac/nagrody.py pair  --out DIR [--only a,b]        DIR/obok_<id>.png: the source outfit | the reward
    python -I tools/postac/nagrody.py pairs --out DIR --name N [--only a,b]  the `pair` sheets of DIR on one
    python -I tools/postac/nagrody.py draft --out DIR [--woman]           DIR/szkic_<id>.png: a quick look while painting
    python -I tools/postac/nagrody.py pack  --maps DIR --out DIR          the files for the game (kb_<look>.fbx, maps, json)
    python -I tools/postac/nagrody.py board --out DIR --only a,b          DIR/zestaw.png: front and back of each
`--src` = the folder of the rounds (R02..R13 with the sources' GLB and maps). Renders and models stay out of the repo.

The map is painted by place, not by hand on the atlas: every texel knows where it lies on the figure at rest (`place`), so a hem of
embers, moss on the shoulders or a crest across the back are functions of x, y, z. The ornament's texels go into the squares
of the atlas the left out layers leave free, so an outfit stays at one 1024 map.
"""

import argparse
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "glowa")]
if os.environ.get("GLOWA_LIB"):  # a folder with scipy, when the Blender python has none
    sys.path.append(os.environ["GLOWA_LIB"])
import bpy  # noqa: E402,I001
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter, ImageFont  # noqa: E402

import barwniki as D  # noqa: E402
import cialo_b  # noqa: E402
import cialo_k  # noqa: E402
import importlib  # noqa: E402
import rzezba as rz  # noqa: E402
import scena  # noqa: E402
import twarze  # noqa: E402
import wlosy  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
SIZE = D.SIZE
SKIN = "#D6A57C"
ROUND = {
    "zelazny_lord": "R05", "czarnoksieznik": "R12", "kaplan_switu": "R02", "lowca_nocy": "R03", "zakon_lampy": "R03",
    "mag_szronu": "R03", "pielgrzym": "R05", "wydmowy_biegacz": "R04", "pan_choragwi": "R11", "wladca_nocy": "R13",
    "wedrowiec": "R06", "wilcza_skora": "R11", "szlachcic": "R06", "uczen_akademii": "R05",
    "pogromca": "R11", "druid_jesieni": "R13", "straz_switu": "R11", "straznik_lasu": "R02", "rycerz_zmierzchu": "R03",
    "popielny_arcymag": "R04", "wyrocznia": "R04", "cien": "R13",
}


# ---------------------------------------------------------------------------------------------------------------
# the source outfit


def files(src, base):
    """{glb, color, normal, metal, rough} of the newest version."""
    root = os.path.join(src, ROUND[base], base)
    glb = max(glob.glob(os.path.join(root, f"v*_{base}.glb")), key=os.path.basename)
    v = os.path.join(root, os.path.basename(glb).split("_")[0])
    first = lambda *names: next((f"{v}_{n}.png" for n in names if os.path.exists(f"{v}_{n}.png")), None)  # noqa: E731
    return {"glb": glb, "color": first("atlas"), "normal": first("normal", "atlas_normal"), "mr": first("mr"),
            "metal": first("metal"), "rough": first("rough")}


def metal_of(f):
    if f["mr"]:
        return D.image(f["mr"])[..., 2]
    return D.image(f["metal"])[..., 0] if f["metal"] else np.zeros((SIZE, SIZE))


def name_of(ob):
    return ob.name.split(".")[0]


def layers_of(glb):
    """{layer: object} of a GLB in an empty scene."""
    objs = D.load(glb)
    bpy.context.view_layer.update()
    return {n.split(".")[0]: o for n, o in objs.items() if not n.startswith(("Body_", "Icosphere"))}


def cut_loose(layers, extract):
    """Pieces of a layer as objects of their own (roblox_b `extract`): the faces on the given bones."""
    for new, spec in (extract or {}).items():
        ob = layers[spec["from"]]
        if "box" in spec:  # the connected pieces wholly inside it
            on, (lo, hi) = [False] * len(ob.data.vertices), spec["box"]
            next_, seen = [[] for _ in on], set()
            for e in ob.data.edges:
                next_[e.vertices[0]].append(e.vertices[1])
                next_[e.vertices[1]].append(e.vertices[0])
            for k in range(len(on)):
                if k in seen:
                    continue
                part, todo = [], [k]
                seen.add(k)
                while todo:
                    q = todo.pop()
                    part.append(q)
                    more = [r for r in next_[q] if r not in seen]
                    seen.update(more)
                    todo += more
                if all(all(lo[i] <= (ob.matrix_world @ ob.data.vertices[q].co)[i] <= hi[i] for i in range(3)) for q in part):
                    for q in part:
                        on[q] = True
        else:
            idx = {g.index for g in ob.vertex_groups if g.name in spec["bones"]}
            on = [any(g.group in idx and g.weight > 0.5 for g in v.groups) for v in ob.data.vertices]
        for p in ob.data.polygons:
            p.select = all(on[k] for k in p.vertices)
        for e in ob.data.edges:
            e.select = all(on[k] for k in e.vertices)
        for v in ob.data.vertices:
            v.select = on[v.index]
        before = set(bpy.data.objects)
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.separate(type="SELECTED")
        bpy.ops.object.mode_set(mode="OBJECT")
        got = (set(bpy.data.objects) - before).pop()
        got.name = new
        layers[new] = got
    return layers


class Place:
    """Where each texel of the worn layers lies: P (x, y, z; +Y the back, +X the figure's left), N, `layer` (index, -1 none)."""

    def __init__(self, layers):
        self.names = list(layers)
        self.P = np.zeros((SIZE, SIZE, 3))
        self.N = np.zeros((SIZE, SIZE, 3))
        self.layer = np.full((SIZE, SIZE), -1, np.int16)
        for i, (_, ob) in enumerate(layers.items()):
            me, m = ob.data, ob.matrix_world
            r = m.to_3x3()
            uv = me.uv_layers.active.data
            pos = [m @ v.co for v in me.vertices]
            me.calc_loop_triangles()
            for t in me.loop_triangles:
                a = np.array([(uv[k].uv.x * SIZE, (1 - uv[k].uv.y) * SIZE) for k in t.loops]) - 0.5
                self._tri(a, np.array([pos[k] for k in t.vertices]), np.array((r @ t.normal).normalized()), i)
        for _ in range(5):  # a margin, so no seam shows the old colours
            self._grow()
        self.on = self.layer >= 0

    def _tri(self, a, p, n, i):
        x0, y0 = np.maximum(np.floor(a.min(0)).astype(int), 0)
        x1, y1 = np.minimum(np.ceil(a.max(0)).astype(int) + 1, SIZE)
        if x1 <= x0 or y1 <= y0:
            return
        d = (a[1][1] - a[2][1]) * (a[0][0] - a[2][0]) + (a[2][0] - a[1][0]) * (a[0][1] - a[2][1])
        if abs(d) < 1e-9:
            return
        y, x = np.mgrid[y0:y1, x0:x1]
        u = ((a[1][1] - a[2][1]) * (x - a[2][0]) + (a[2][0] - a[1][0]) * (y - a[2][1])) / d
        v = ((a[2][1] - a[0][1]) * (x - a[2][0]) + (a[0][0] - a[2][0]) * (y - a[2][1])) / d
        w = 1 - u - v
        hit = (u > -0.02) & (v > -0.02) & (w > -0.02)
        # a square shared by two sides keeps the one seen from behind
        old = self.layer[y0:y1, x0:x1]
        hit &= (old < 0) | (n[1] >= self.N[y0:y1, x0:x1, 1])
        self.P[y0:y1, x0:x1][hit] = (u[..., None] * p[0] + v[..., None] * p[1] + w[..., None] * p[2])[hit]
        self.N[y0:y1, x0:x1][hit] = n
        old[hit] = i

    def _grow(self):
        for ax, by in ((0, 1), (0, -1), (1, 1), (1, -1)):
            near = np.roll(self.layer, by, ax)
            hit = (self.layer < 0) & (near >= 0)
            self.P[hit] = np.roll(self.P, by, ax)[hit]
            self.N[hit] = np.roll(self.N, by, ax)[hit]
            self.layer[hit] = near[hit]

    def of(self, *names):
        """The texels of these layers ("*": all of them)."""
        if names == ("*",):
            return self.on
        return np.isin(self.layer, [self.names.index(n) for n in names if n in self.names])


def ao(layers, worn):
    """The AO of the layers `worn` on the atlas, none from the others (starty.ao at half the size: it is blurred anyway)."""
    n = SIZE // 2
    im = bpy.data.images.new("ao", n, n, float_buffer=True)
    im.generated_color = (1, 1, 1, 1)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 12
    sc.render.threads_mode, sc.render.threads = "FIXED", int(os.environ.get("GLOWA_THREADS", "1"))
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.light_settings.distance = 0.35
    bpy.ops.object.select_all(action="DESELECT")
    for name, ob in layers.items():
        ob.hide_render = name not in worn
        if name not in worn:
            continue
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        for slot in ob.material_slots:
            nt = slot.material.node_tree
            t = nt.nodes.get("ao") or nt.nodes.new("ShaderNodeTexImage")
            t.name, t.image = "ao", im
            nt.nodes.active = t
    bpy.ops.object.bake(type="AO", margin=4)
    a = np.array(im.pixels[:], dtype=np.float32).reshape(n, n, 4)[::-1, :, 0]
    bpy.data.images.remove(im)
    return np.clip(a, 0, 1).repeat(2, 0).repeat(2, 1).astype(np.float64)


# ---------------------------------------------------------------------------------------------------------------
# paint


def step(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


_table = np.random.default_rng(11).random((32, 32, 32))


_flat = _table.astype(np.float32).ravel()
_spot = np.stack([_table, _table.transpose(2, 0, 1), _table.transpose(1, 2, 0)], -1).astype(np.float32).reshape(-1, 3)
ACTIVE = [None]  # the atlas's used texels: the noises of a whole atlas are worked out only there


def on_used(f):
    def g(p, *a, **k):
        use = ACTIVE[0]
        if use is None or p.shape[:2] != use.shape:
            return f(p.astype(np.float32), *a, **k)
        got = f(p[use].astype(np.float32), *a, **k)

        def back(v, empty):
            out = np.full(use.shape, empty)
            out[use] = v
            return out
        return back(got, 0.5) if not isinstance(got, tuple) else (back(got[0], 1.0), back(got[1], 1.0), back(got[2], 0.0))
    return g


def noise_(p, scale, seed=0):
    """Smooth noise 0..1 in space, `scale` cells a stud."""
    q = p * np.float32(scale) + np.float32(17.3 * (seed + 1))
    i = np.floor(q).astype(np.int32)
    f = q - i
    f = f * f * (3 - 2 * f)
    lo, hi = i & 31, (i + 1) & 31
    out = 0
    for dx, wx in ((lo, 1 - f), (hi, f)):
        for dy, wy in ((lo, 1 - f), (hi, f)):
            for dz, wz in ((lo, 1 - f), (hi, f)):
                out = out + wx[..., 0] * wy[..., 1] * wz[..., 2] * _flat[(dx[..., 0] << 10) + (dy[..., 1] << 5) + dz[..., 2]]
    return out


noise = on_used(noise_)


@on_used
def fbm(p, scale, seed=0, n=3):
    return sum(noise_(p, scale * 2**k, seed + k) / 2**k for k in range(n)) / sum(1 / 2**k for k in range(n))


@on_used
def cells(p, scale, seed=0, jitter=0.9):
    """(distance to the nearest cell's middle, distance to the edge between two cells, the cell's random 0..1), in cells."""
    q = p * np.float32(scale) + np.float32(3.7 * (seed + 1))
    i = np.floor(q).astype(np.int32)
    f = q - i
    d1, d2, who = np.full(q.shape[:-1], 9.0, np.float32), np.full(q.shape[:-1], 9.0, np.float32), np.zeros(q.shape[:-1], np.float32)
    for step_ in np.ndindex(3, 3, 3):
        o = np.array(step_, np.int32) - 1
        c = (i + o) & 31
        at = _spot[(c[..., 0] << 10) + (c[..., 1] << 5) + c[..., 2]]
        v = (at - 0.5) * jitter + (o + 0.5).astype(np.float32) - f
        d = np.sqrt((v * v).sum(-1))
        near = d < d1
        d2 = np.where(near, d1, np.minimum(d2, d))
        who = np.where(near, at[..., 0], who)
        d1 = np.where(near, d, d1)
    return d1, d2 - d1, who


class Paint:
    """The colour map being painted: `c` (linear), `m` (the main cloth, 0..1) and the place of every texel."""

    def __init__(self, place, c, old, metal):
        self.pl, self.c, self.old, self.metal = place, c, old, metal
        self.P, self.N = place.P, place.N
        self.x, self.y, self.z = (self.P[..., k] for k in range(3))
        self.m = np.zeros((SIZE, SIZE))
        self.back = step(0.05, 0.35, self.N[..., 1])
        self.even = np.zeros((SIZE, SIZE))  # where the source's relief goes: the normal map there is flat (an own map)

    def swap(self, layers, pairs, g=1.0, reach=0.035, light=0.25):
        """The painted cloths of these layers in new colours: pairs (its old shades, the new colour or None = as it is[, contrast]);
        every texel goes to the nearest old colour (hue first), keeps its shade over that cloth's mean. A new colour that starts
        with "*" is the dyed cloth."""
        area = self.pl.of(*layers)
        old = self.old[area]
        feat = np.concatenate([D.chroma(old), light * D.srgb(D.lum(old))[..., None]], -1)
        d, news, powers = [], [], []
        for olds, new, *more in pairs:
            each = []
            for a in olds.split():
                q = D.hex_lin(a)
                f = np.concatenate([D.chroma(q), [light * D.srgb(D.lum(q))]])
                each.append(np.linalg.norm(feat - f, axis=-1))
            d.append(np.min(each, axis=0))
            news.append(new)
            powers.append(more[0] if more else g)
        d = np.array(d)
        w = np.exp(-(((d - d.min(0)) / reach) ** 2))
        w /= w.sum(0)
        now = self.c[area]
        out = np.zeros_like(now)
        y = D.lum(now)
        for new, power, k in zip(news, powers, w):
            if new is None:
                out += now * k[:, None]
                continue
            hard = k > 0.5
            mean = y[hard].mean() if hard.sum() > 20 else y.mean()
            shade = np.clip(y / max(mean, 1e-4), 0.05, 2.6) ** power
            out += D.hex_lin(new.lstrip("*")) * shade[:, None] * k[:, None]
            if new.startswith("*"):
                self.m[area] = np.maximum(self.m[area], k)
        self.c[area] = out

    def lay(self, colour, mask, cloth=False):
        """Paint over; `colour`: hex or an array; the painted place is no longer dyed cloth."""
        mask = np.clip(mask, 0, 1) * self.pl.on
        k = D.hex_lin(colour) if isinstance(colour, str) else colour
        self.c = self.c * (1 - mask[..., None]) + k * mask[..., None]
        if not cloth:
            self.m = self.m * (1 - mask)

    def shade(self, k, mask):
        """Darker or lighter, still the same cloth."""
        self.c = self.c * (1 + (k - 1) * np.clip(mask, 0, 1))[..., None]

    def flat(self, layers, box, side="back"):
        """No relief of the source in the box (its new paint would show the old crest in the light)."""
        x0, x1, z0, z1 = box
        face = self.N[..., 1] if side == "back" else -self.N[..., 1]
        area = self.pl.of(*layers) & (face > 0.05) & (self.x > x0) & (self.x < x1) & (self.z > z0) & (self.z < z1)
        self.even = np.maximum(self.even, area)

    def heal(self, layers, box, side="back"):
        """An old crest taken off, its relief too: the cloth in the box (x0, x1, z0, z1 on that side) from its surroundings."""
        self.flat(layers, box, side)
        area = self.pl.of(*layers) & ((self.N[..., 1] if side == "back" else -self.N[..., 1]) > 0.05)
        x0, x1, z0, z1 = box
        inside = area & (self.x > x0) & (self.x < x1) & (self.z > z0) & (self.z < z1)
        if not inside.any():
            return
        good = (area & ~inside).astype(np.float64)
        soft = smooth(inside.astype(np.float64), 3)[..., None] * inside[..., None]
        grain = 1 + 0.35 * (fbm(self.P, 22, 5) - 0.5)
        for name in ("c", "old"):  # `old` too: `swap` tells the cloths apart by it
            now = getattr(self, name)
            fill, have = np.zeros_like(now), np.zeros((SIZE, SIZE))
            for r in (6, 14, 30, 60, 110):
                w = smooth(good, r)
                v = np.stack([smooth(now[..., k] * good, r) for k in range(3)], -1) / np.maximum(w, 1e-6)[..., None]
                take = np.clip(w / 0.06, 0, 1) * (1 - have)
                fill += v * take[..., None]
                have += take
            fill /= np.maximum(have, 1e-6)[..., None]
            setattr(self, name, now * (1 - soft) + fill * grain[..., None] * soft)
        main = smooth(self.m * good, 60) / np.maximum(smooth(good, 60), 1e-6)
        self.m = np.where(inside, np.round(main), self.m)

    def mend(self, rects, relief=True):
        """Small marks of the source (patches, stars, stitches) taken off by their squares on the atlas (x0, y0, x1, y1):
        every column runs on from the cloth above the square to the one below it, so the folds stay."""
        for x0, y0, x1, y1 in rects:
            t = np.linspace(0, 1, y1 - y0)[:, None, None]
            grain = (1 + 0.25 * (fbm(self.P, 22, 5) - 0.5))[y0:y1, x0:x1]
            for name in ("c", "old", "m"):
                v = getattr(self, name)
                a, b = v[y0 - 5:y0, x0:x1].mean(0), v[y1:y1 + 5, x0:x1].mean(0)
                if name == "m":
                    v[y0:y1, x0:x1] = np.round(a * (1 - t[..., 0]) + b * t[..., 0])
                else:
                    v[y0:y1, x0:x1] = (a * (1 - t) + b * t) * grain[..., None]
            if relief:
                self.even[y0:y1, x0:x1] = 1

    def picture(self, layers, box, draw, res=900, side="back"):
        """A picture on the back (or "front") of these layers: `draw(d, w, h)` on a see-through sheet, x to the viewer's
        right; returns its colour (linear) and alpha per texel."""
        x0, x1, z0, z1 = box
        w, h = res, int(res * (z1 - z0) / (x1 - x0))
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        draw(ImageDraw.Draw(im), w, h)
        im = im.filter(ImageFilter.GaussianBlur(res / 700))
        a = np.asarray(im).astype(np.float64) / 255
        u = (x1 - self.x) / (x1 - x0) if side == "back" else (self.x - x0) / (x1 - x0)
        v = (z1 - self.z) / (z1 - z0)
        ix, iy = np.clip((u * w).astype(int), 0, w - 1), np.clip((v * h).astype(int), 0, h - 1)
        got = a[iy, ix]
        face = self.N[..., 1] if side == "back" else -self.N[..., 1]
        ok = self.pl.of(*layers) & (u > 0) & (u < 1) & (v > 0) & (v < 1) & (face > 0.02)
        return D.lin(got[..., :3]), got[..., 3] * ok

    def crest(self, layers, box, draw, shade=0.5, **kw):
        """`picture` laid on as embroidery: it takes the folds' light."""
        col, a = self.picture(layers, box, draw, **kw)
        y = D.lum(self.c)
        base = np.maximum(smooth(y, 40), 1e-4)
        self.lay(col * (1 - shade + shade * np.clip(y / base, 0.3, 1.8))[..., None], a)


def smooth(v, r):
    """A box blur twice each way, in floats."""
    for axis in (0, 1, 0, 1):
        v = np.moveaxis(v, axis, 0)
        t = np.pad(v, ((r + 1, r), (0, 0)), "edge").cumsum(0)
        v = np.moveaxis((t[2 * r + 1:] - t[: -2 * r - 1]) / (2 * r + 1), 0, axis)
    return v


# ---------------------------------------------------------------------------------------------------------------
# the ornament


class Ornament:
    """Triangles with a swatch each: points in body B's space, uv inside the swatch 0..1. Rigid on one body part."""

    def __init__(self, part="UpperTorso"):
        self.part, self.v, self.f, self.sharp = part, [], [], 40

    def face(self, pts, tile, uvs):
        n = len(self.v)
        self.v += [tuple(map(float, p)) for p in pts]
        self.f.append((tuple(range(n, n + len(pts))), tile, uvs))

    def both(self, pts, tile, uvs):
        """A sheet seen from either side: its back a hair behind it (the same points twice would be one face)."""
        self.face(pts, tile, uvs)
        a, b, c = (Vector(q) for q in pts[:3])
        n = (b - a).cross(c - a).normalized() * 0.006
        self.face([Vector(q) - n for q in pts][::-1], tile, uvs[::-1])

    def tube(self, path, radii, sides, tile, flat=1.0, caps=True, v0=0.0, v1=1.0, up=(0, 1, 0), u1=1.0):
        """A tube along the points; `flat`: its second axis over the first; v runs along it."""
        pts = [Vector(p) for p in path]
        rings, last = [], None
        for i, p in enumerate(pts):
            t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
            a = t.cross(Vector(up)) if last is None else last - t * last.dot(t)
            if a.length < 1e-4:
                a = t.cross(Vector((1, 0, 0)))
            a.normalize()
            last = a
            b = t.cross(a)
            r = radii[i] if isinstance(radii, (list, tuple)) else radii
            rings.append([p + (a * np.cos(q) + b * np.sin(q) * flat) * r for q in np.arange(sides) * 2 * np.pi / sides])
        k = len(pts) - 1
        for i in range(k):
            va, vb = v0 + (v1 - v0) * i / k, v0 + (v1 - v0) * (i + 1) / k
            for j in range(sides):
                q = (j + 1) % sides
                ua, ub = u1 * j / sides, u1 * (j + 1) / sides
                ra, rb = (radii[i], radii[i + 1]) if isinstance(radii, (list, tuple)) else (radii, radii)
                if rb < 1e-4:
                    self.face([rings[i][j], rings[i][q], pts[i + 1]], tile, [(ua, va), (ub, va), ((ua + ub) / 2, vb)])
                elif ra < 1e-4:
                    self.face([pts[i], rings[i + 1][q], rings[i + 1][j]], tile, [((ua + ub) / 2, va), (ub, vb), (ua, vb)])
                else:
                    self.face([rings[i][j], rings[i][q], rings[i + 1][q], rings[i + 1][j]], tile, [(ua, va), (ub, va), (ub, vb), (ua, vb)])
        for i, ring in ((0, rings[0][::-1]), (k, rings[-1])):
            r = radii[i] if isinstance(radii, (list, tuple)) else radii
            if caps and r > 1e-4:
                e = v0 if i == 0 else v1
                self.face(ring, tile, [(0.5 + 0.5 * np.cos(q), min(max(e, 0.02), 0.98)) for q in np.arange(sides) * 2 * np.pi / sides])

    def block(self, base, axis, long, r, sides, tile, turn=0.0, cut=0.35, flat=0.8, lean=(1.0, 0.0)):
        """A block of volcanic glass: an uneven prism along `axis`, widest at a third, its top broken off on the slant
        (`cut` of its length, the low side towards `lean`)."""
        d = Vector(axis).normalized()
        a = d.cross(Vector((0, 1, 0))).normalized()
        b = d.cross(a)
        rng = np.random.default_rng(int(1000 * (long + r)))
        k = [1 + 0.28 * (rng.random() - 0.5) for _ in range(sides)]
        q = [turn + 2 * np.pi * (i + 0.3 * (rng.random() - 0.5)) / sides for i in range(sides)]
        rings = []
        for t, w in ((0.0, 0.85), (0.33, 1.12), (0.86, 0.66)):
            ring = []
            for i in range(sides):
                x, y = np.cos(q[i]) * r * k[i] * w, np.sin(q[i]) * r * k[i] * w * flat
                down = cut * long * (0.5 + 0.5 * (x * lean[0] + y * lean[1]) / r) if t > 0.5 else 0
                ring.append(Vector(base) + a * x + b * y + d * (long * t - down))
            rings.append(ring)
        for i, (v0, v1) in enumerate(((0.0, 0.33), (0.33, 0.86))):
            for j in range(sides):
                n = (j + 1) % sides
                f = [rings[i][j], rings[i][n], rings[i + 1][n], rings[i + 1][j]]
                self.face(f, tile, [(j / sides, v0), ((j + 1) / sides, v0), ((j + 1) / sides, v1), (j / sides, v1)])
        top = sum(rings[2], Vector()) / sides + d * long * 0.05
        for j in range(sides):
            self.face([rings[2][j], rings[2][(j + 1) % sides], top], tile, [(0.05, 0.9), (0.15, 0.9), (0.1, 0.99)])

    def shard(self, base, tip, r, tile, sides=4, twist=0.4, waist=0.45, wide=1.15, flat=0.7, v0=0.0, v1=1.0):
        """A crystal or a blade: from `base` a little wider at `waist`, to a point."""
        a, b = Vector(base), Vector(tip)
        self.tube([a, a.lerp(b, waist), b], [r, r * wide, 0], sides, tile, flat, caps=False, v0=v0, v1=v1,
                  up=(np.sin(twist), np.cos(twist), 0.1))

    def leaf(self, a, b, across, wide, tile, bow=0.0, up=(0, 0, 0)):
        """A leaf or a tuft from `a` to `b`: four points, both faces; `across`: its width's direction, `bow`: its middle out."""
        a, b, x = Vector(a), Vector(b), Vector(across).normalized()
        m = a.lerp(b, 0.45) + Vector(up) * bow
        self.both([a, m + x * wide, b, m - x * wide], tile, [(0.5, 0), (1, 0.45), (0.5, 1), (0, 0.45)])

    def slab(self, outline, thick, normal, tile, side=None, bevel=0.0):
        """A flat plate: `outline` (points, seen from the front counter-clockwise) and its back `thick` behind along `normal`."""
        n = Vector(normal).normalized() * thick
        pts = [Vector(p) for p in outline]
        c = sum(pts, Vector()) / len(pts)
        ax = (pts[1] - pts[0]).normalized()
        ay = Vector(normal).normalized().cross(ax)
        size = max(max(abs((p - c).dot(ax)), abs((p - c).dot(ay))) for p in pts) * 2
        uv = [(0.5 + (p - c).dot(ax) / size, 0.5 + (p - c).dot(ay) / size) for p in pts]
        top = [c + (p - c) * (1 - bevel) for p in pts]
        self.face(top, tile, uv)
        self.face([p - n for p in pts][::-1], tile, uv[::-1])
        k = len(pts)
        for i in range(k):
            j = (i + 1) % k
            self.face([pts[i] - n, pts[j] - n, top[j], top[i]], side or tile, [(0, 0.05), (1, 0.05), (1, 0.95), (0, 0.95)])

    def tris(self):
        return sum(len(f[0]) - 2 for f in self.f)

    def build(self, rects, name="Ozdoba"):
        """The mesh object, its uv in the atlas squares `rects` {tile: (x, y, w, h)}."""
        import bmesh
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], [f[0] for f in self.f])
        uv = me.uv_layers.new(name="UVMap")
        for poly, (_, tile, uvs) in zip(me.polygons, self.f):
            x, y, w, h = rects[tile]
            for k, (u, v) in zip(poly.loop_indices, uvs):
                uv.data[k].uv = ((x + 2 + u * (w - 4)) / SIZE, 1 - (y + 2 + (1 - v) * (h - 4)) / SIZE)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            e.smooth = len(e.link_faces) == 2 and bool(e.calc_face_angle(0) < np.radians(self.sharp))
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# metal, roughness of the ornaments' swatches by name (a cfg's "gloss" goes before)
MATTER = {
    "ostrze": (0.55, 0.45), "zar": (0.0, 0.9), "obsydian": (0.1, 0.38), "braz": (0.85, 0.4), "wosk": (0.0, 0.5), "plomien": (0.0, 0.9),
    "skora": (0.0, 0.35), "glowa": (0.0, 0.35), "oko": (0.0, 0.12), "kora": (0.0, 0.9), "lisc": (0.0, 0.7), "lod": (0.05, 0.15),
    "srebro": (0.9, 0.32), "mosiadz": (0.9, 0.3), "rog": (0.0, 0.35), "kociol": (0.85, 0.42), "futro": (0.0, 0.95), "kiel": (0.0, 0.4),
    "gwiazda": (0.7, 0.3),
}


class Worn:
    """The surface of the worn layers at rest, for an ornament that lies on it."""

    def __init__(self, layers):
        from mathutils.bvhtree import BVHTree
        vs, fs = [], []
        for ob in layers.values():
            n = len(vs)
            vs += [ob.matrix_world @ v.co for v in ob.data.vertices]
            fs += [[n + k for k in q.vertices] for q in ob.data.polygons]
        self.tree = BVHTree.FromPolygons(vs, fs)

    def _ray(self, a, d, out):
        q = self.tree.ray_cast(Vector(a), Vector(d))[0]
        return q - Vector(d) * out if q is not None else None

    def back(self, x, z, out=0.0):
        return self._ray((x, 6, z), (0, -1, 0), out)

    def front(self, x, z, out=0.0):
        return self._ray((x, -6, z), (0, 1, 0), out)

    def top(self, x, y, out=0.0, z=6):
        return self._ray((x, y, z), (0, 0, -1), out)


def find_room(taken, tiles):
    """{tile: (x, y, w, h)}: squares of the atlas no worn layer uses, the largest tile first."""
    t = taken.copy()
    out = {}
    for name, (w, h, _) in sorted(tiles.items(), key=lambda k: -k[1][0] * k[1][1]):
        s = np.pad(t.astype(np.int64), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
        free = s[h:, w:] - s[:-h, w:] - s[h:, :-w] + s[:-h, :-w] == 0
        at = np.argwhere(free)
        if not len(at):
            raise SystemExit(f"no room for {name} {w}x{h}")
        y, x = at[0]
        out[name] = (int(x), int(y), w, h)
        t[y:y + h, x:x + w] = True
    return out


def grid(w, h):
    """u, v of a swatch's texels (v up) and them as points for `noise`."""
    v, u = np.mgrid[0:h, 0:w]
    u, v = (u + 0.5) / w, 1 - (v + 0.5) / h
    return u, v, np.stack([u, v, u * 0], -1)


# ---------------------------------------------------------------------------------------------------------------
# one outfit's map


def tint_cloth(mean):
    """The `cloth` colour whose tint (Logic/OutfitDye) is twice the cloth's mean: half the light is left to the texels."""
    t = 2 * mean
    y = D.lum(t)
    return np.clip((t - D.SOFT * y) / (1 - D.SOFT) / D.DEPTH, 0, 1)


def hexa(c):
    return "#" + "".join(f"{int(round(v * 255)):02X}" for v in D.srgb(c))


def make_map(rid, cfg, src, out):
    f = files(src, cfg["base"])
    layers = cut_loose(layers_of(f["glb"]), cfg.get("extract"))
    worn = {n: o for n, o in layers.items() if n not in cfg["off"]}
    missing = [n for n in cfg["off"] if n not in layers]
    if missing:
        raise SystemExit(f"{rid}: no layers {missing} in {list(layers)}")
    old = D.lin(D.image(f["color"]))
    share = cfg.get("shade", 0.6)

    def soft(a):
        return smooth(a, 3)

    # the shade the left out layers cast is baked in the atlas: taken out (starty.py)
    kept = os.path.join(out, f"_ao_{rid}_{len(worn)}.npy")
    if not os.path.exists(kept):
        np.save(kept, np.stack([soft(ao(layers, list(layers))), soft(ao(layers, list(worn)))]).astype(np.float32))
    a0, a1 = np.load(kept)
    k = np.clip((1 - share + share * a1) / (1 - share + share * a0), 1, 4)
    place = Place(worn)
    ACTIVE[0] = place.on
    p = Paint(place, np.clip(old * k[..., None], 0, 1), old, metal_of(f))
    cfg["paint"](p)
    c = np.clip(p.c, 0, 1)
    orn, tiles = cfg["ornament"](Worn(worn))
    rects = find_room(D.uv_area(worn, list(worn), 9), tiles)
    for name, (x, y, w, h) in rects.items():
        c[y:y + h, x:x + w] = np.clip(tiles[name][2](w, h), 0, 1)
        p.m[y:y + h, x:x + w] = 0
    main = p.m > 0.6
    if main.sum() < 400:
        raise SystemExit(f"{rid}: no dyed cloth")
    cloth = hexa(tint_cloth(c[main].mean(0)))
    tint = D.tint_of(cloth)
    m = p.m[..., None]
    c = np.clip(c / (1 - m + m * tint), 0, 1)  # what the game multiplies back
    # the normal map: the source's, or an own one without the old crests' relief (and none under the ornament)
    was = D.image(f["normal"])
    none = np.array([128, 128, 255]) / 255
    gone = (np.abs(was - none).max(-1) > 0.08) & (p.even > 0.5)
    own = int(gone.sum()) > 250
    normal = os.path.join(out, f"{rid}_normal.png")
    if own:
        k = np.clip(smooth(p.even, 1), 0, 1)
        for x, y, w, h in rects.values():
            k[y:y + h, x:x + w] = 1
        k = k[..., None]
        Image.fromarray(np.round((was * (1 - k) + none * k) * 255).astype(np.uint8)).save(normal, optimize=True)
    elif os.path.exists(normal):
        os.remove(normal)
    shiny = float((p.metal[(p.even > 0.5) & place.on] > 0.35).mean()) if p.even.any() else 0.0
    # the ornament's metal and roughness: a value a swatch, a quarter of the size
    q = 4
    gloss = [np.full((SIZE // q, SIZE // q), v, np.uint8) for v in (0, 178)]
    for name, (x, y, w, h) in rects.items():
        for g, v in zip(gloss, cfg.get("gloss", {}).get(name) or MATTER.get(name, (0.0, 0.75))):
            g[y // q:-(-(y + h) // q), x // q:-(-(x + w) // q)] = round(255 * v)
    for g, n in zip(gloss, ("metal", "rough")):
        Image.fromarray(g, "L").save(os.path.join(out, f"{rid}_ozdoba_{n}.png"), optimize=True)
    a = np.maximum(np.round(p.m * 255), D.ALPHA_MIN)
    im = np.dstack([np.round(D.srgb(c) * 255), a]).astype(np.uint8)
    Image.fromarray(im, "RGBA").save(os.path.join(out, f"{rid}_mapa.png"), optimize=True)
    tri = lambda o: sum(len(q.vertices) - 2 for q in o.data.polygons)  # noqa: E731
    lo, hi = np.min(orn.v, 0), np.max(orn.v, 0)
    at = sizes("OutfitsB.luau")[orn.part][0]
    mid = [(-lo[0] - hi[0]) / 2, (lo[2] + hi[2]) / 2, (lo[1] + hi[1]) / 2]
    info = {"look": cfg["look"], "base": cfg["base"], "off": cfg["off"], "cloth": cloth, "rects": rects, "part": orn.part,
            "offset": [round(float(m - c), 4) for m, c in zip(mid, at)], "size": [round(float(v), 4) for v in (hi - lo)[[0, 2, 1]]],
            "normal": own, "metal_pod_wzorem": round(shiny, 3), "ozdoba": orn.tris(),
            "trojkaty": sum(map(tri, worn.values())) + orn.tris(), "farbowane": round(float(main.sum() / place.on.sum()), 3)}
    with open(os.path.join(out, f"{rid}.json"), "w") as fh:
        json.dump({**info, "mesh": [orn.v, orn.f, orn.sharp]}, fh)
    shown(im, cloth).save(os.path.join(out, f"{rid}_atlas.png"))
    print(rid, info, flush=True)


def shown(im, cloth):
    """The map as the game draws it: the tint over its cloth."""
    c, m = D.lin(im[..., :3] / 255.0), im[..., 3:] / 255.0
    return Image.fromarray(np.round(D.srgb(c * (1 - m) + c * m * D.tint_of(cloth)) * 255).astype(np.uint8))


# ---------------------------------------------------------------------------------------------------------------
# the figure


def sizes(name):
    """{part: (middle, size)} of Data/OutfitsB or Data/BodyK (Roblox axes)."""
    text = open(os.path.join(REPO, "src/shared/Data", name), encoding="utf-8").read()
    block = re.search(r"\.parts = table\.freeze\(\{(.*?)\n\}", text, re.S)[1]
    return {p: ([float(v) for v in a.split(",")], [float(v) for v in s.split(",")])
            for p, a, s in re.findall(r"(\w+) = \{ at = \{ ([^}]*) \}, size = \{ ([^}]*) \} \}", block)}


def on_woman(ob, part):
    """The man's rigid piece on the woman's body as Util/AvatarBuild puts it: about the part's middle, grown with its size."""
    (a, s), (b, t) = sizes("OutfitsB.luau")[part], sizes("BodyK.luau")[part]
    for v in ob.data.vertices:
        p = (-v.co.x, v.co.z, v.co.y)
        q = [b[i] + (p[i] - a[i]) * t[i] / s[i] for i in range(3)]
        v.co = (-q[0], q[2], q[1])
    ob.data.update()


HAIR = {"man": ("face_calm", "hair_short", "#5A3A24"), "woman": ("face_k_runa", "hair_k_crown", "#8A5A2E")}
_hair, _face = {}, {}


def person(woman, mode="all"):
    """The head with its hair, body parts are the outfit file's own."""
    face, hair, color = HAIR["woman" if woman else "man"]
    if face not in _face:
        shape, look = twarze.FACES[face]
        s = rz.Sculpt(shape)
        import malarz
        _face[face] = (s, look, malarz.face_texture(s, look))
    s, look, tex = _face[face]
    before = set(bpy.data.objects)
    scena.head(s, look, SKIN, "#4F6F8F" if woman else "#6B4A2E", tex)
    scena.brows(s, "brows_1", color)
    if mode == "all":
        kit = importlib.import_module(f"fryzury.{hair}").build()
        col, nor = wlosy.strands()
        for role, (v, n, uv, f) in kit.meshes().items():
            k = {"hair": color, "hairdark": wlosy.shade(color, -0.3), "hairlight": wlosy.shade(color, 0.15)}.get(role)
            m = scena.material(role, k, col, nor, rough=0.7) if k else scena.material(role, wlosy.ROLE_COLORS[role])
            scena.wear(scena.mesh(role, v, f, n, uv), m)
    for o in set(bpy.data.objects) - before:
        if o.parent is None:
            o.location.z += scena.HEAD_AT
            o.rotation_euler.z += np.pi  # the head's own frame faces +Y


def bend_bones(arm, warp):
    """The outfit file's bones where the woman's joints are."""
    moved = warp.joints()
    near = {tuple(round(c, 2) for c in v): moved[k] for k, v in cialo_b.JOINTS.items() if k in moved}
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    mw, inv = arm.matrix_world.copy(), arm.matrix_world.inverted()
    for b in arm.data.edit_bones:
        b.use_connect = False
    for b in arm.data.edit_bones:
        head = mw @ b.head
        to = near.get(tuple(round(c, 2) for c in head))
        if to is not None:
            d = inv.to_3x3() @ (Vector(to) - head)
            b.head += d
            b.tail += d
    bpy.ops.object.mode_set(mode="OBJECT")


def pose(arm, name):
    """At rest or the stride of the outfits' tests (kaplan_switu_kit.set_pose)."""
    def rot(bone, deg):
        b = arm.data.bones[bone]
        ax = (b.matrix_local.to_3x3().inverted() @ Vector((1, 0, 0))).normalized()
        arm.pose.bones[bone].matrix_basis = Matrix.Rotation(np.radians(deg), 4, ax)

    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    if name == "run":
        for bone, deg in (("LeftUpperLeg", -46), ("LeftLowerLeg", 22), ("RightUpperLeg", 34), ("RightLowerLeg", 62), ("LeftUpperArm", 42),
                          ("LeftLowerArm", -40), ("RightUpperArm", -42), ("RightLowerArm", -50)):
            rot(bone, deg)
    bpy.context.view_layer.update()


def figure(rid, cfg, src, maps, woman, reward=True):
    """The outfit (or its source) worn; returns its armature."""
    scena.clear()
    base = cfg["base"]
    person(woman, "all" if reward else cfg.get("source_hair", "all"))
    before = set(bpy.data.objects)
    f = files(src, base)
    bpy.ops.import_scene.gltf(filepath=f["glb"])
    new = [o for o in bpy.data.objects if o not in before]
    layers = {name_of(o): o for o in new if o.type == "MESH" and not o.name.startswith(("Body_", "Icosphere"))}
    cut_loose(layers, cfg.get("extract"))
    arm = next(o for o in new if o.type == "ARMATURE")
    arm.animation_data_clear()
    pose(arm, "rest")
    for o in new:
        if o.name.startswith(("Icosphere", "Body_Head")):
            o.hide_render = True
    warp = cialo_k.Warp("k3") if woman else None
    if warp:
        import roblox_k
        for o in list(layers.values()) + [o for o in new if o.type == "MESH" and o.name.startswith("Body_")]:
            room = roblox_k.HEAD_ROOM.get((base, name_of(o)))
            old = [v.co.copy() for v in o.data.vertices] if room else None
            if room == (0.0, 0.0):
                continue
            part = o.name.split(".")[0][5:] if o.name.startswith("Body_") else None
            warp.mesh(o, part)
            if room:
                for v, p in zip(o.data.vertices, old):
                    t = np.clip((p.z - room[0]) / (room[1] - room[0]), 0, 1)
                    v.co = v.co.lerp(p, t * t * (3 - 2 * t))
        bend_bones(arm, warp)
    for mat in bpy.data.materials:
        if mat.name.startswith("B_Skin") and mat.use_nodes:
            mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*scena.lin(SKIN), 1)
    if not reward:
        return arm
    info = json.load(open(os.path.join(maps, f"{rid}.json")))
    path = os.path.join(maps, f"{rid}_atlas.png")
    img = bpy.data.images.load(path)
    own = None
    if info.get("normal"):
        own = bpy.data.images.load(os.path.join(maps, f"{rid}_normal.png"))
        own.colorspace_settings.name = "Non-Color"
    for name, ob in layers.items():
        ob.hide_render = name in cfg["off"]
        for slot in ob.material_slots:
            for n in slot.material.node_tree.nodes:
                links = n.outputs["Color"].links if n.type == "TEX_IMAGE" else ()
                if links and links[0].to_socket.name in ("Base Color", "A"):
                    n.image = img
                elif own and links and links[0].to_node.type == "NORMAL_MAP":
                    n.image = own
    orn = Ornament(info["part"])
    orn.v, orn.f, orn.sharp = info["mesh"]
    ob = orn.build(info["rects"])
    mat = scena.wear(ob, scena.material("ozdoba", "#808080", path, rough=0.5, one_sided=True)).material_slots[0].material
    for n, socket in (("metal", "Metallic"), ("rough", "Roughness")):
        p = os.path.join(maps, f"{rid}_ozdoba_{n}.png")
        if os.path.exists(p):
            t = mat.node_tree.nodes.new("ShaderNodeTexImage")
            t.image = bpy.data.images.load(p)
            t.image.colorspace_settings.name = "Non-Color"
            mat.node_tree.links.new(t.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs[socket])
    if woman:
        on_woman(ob, orn.part)
    g = ob.vertex_groups.new(name=orn.part)
    g.add(range(len(ob.data.vertices)), 1.0, "REPLACE")
    ob.modifiers.new("Armature", "ARMATURE").object = arm
    return arm


def studio(res, samples=20):
    os.environ.setdefault("GLOWA_THREADS", "3")
    scena.studio(res=res, samples=samples)
    for o in bpy.data.objects:  # the studio's lamps are set for a head that faces +Y; the figure faces -Y
        if o.type == "LIGHT":
            o.rotation_euler.z += np.pi


def shot(az, el=8, dist=14.2, target=(0, 0, 0.62), path=None):
    """az: 0 = the front, 90 = the figure's right side, 180 = the back."""
    sc = bpy.context.scene
    cam = scena.camera(az + 180, el, dist, target)
    sc.camera = cam
    path = path or os.path.join(scena.TMP, "shot.png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    return Image.open(path).convert("RGB").copy()


def ground():
    s, g = 90, cialo_b.GROUND
    ob = scena.mesh("bruk", [(-s, -s, g), (s, -s, g), (s, s, g), (-s, s, g)], [(0, 1, 2, 3)])
    m = bpy.data.materials.new("bruk")
    m.use_nodes = True
    nt = m.node_tree
    vor, tc, ramp = (nt.nodes.new(k) for k in ("ShaderNodeTexVoronoi", "ShaderNodeTexCoord", "ShaderNodeValToRGB"))
    vor.inputs["Scale"].default_value, vor.feature = 0.45, "DISTANCE_TO_EDGE"
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.05, 0.05, 0.055, 1), (0.115, 0.115, 0.12, 1)
    ramp.color_ramp.elements[1].position = 0.06
    nt.links.new(tc.outputs["Object"], vor.inputs["Vector"])
    nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
    nt.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    ob.data.materials.append(m)


def player(path=None):
    """The game's camera from behind: 70 degrees, 35 studs, 35 down, a 1080 screen; the middle at 1x."""
    sc = bpy.context.scene
    ground()
    sc.render.resolution_x, sc.render.resolution_y = 300, 1080
    sc.render.use_border = sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_max_x = 0, 1
    sc.render.border_min_y, sc.render.border_max_y = 0.39, 0.61
    cam = scena.camera(180 + 160, 35, 35, (0, 0, 0.8))
    cam.data.sensor_fit = "VERTICAL"
    cam.data.angle = np.radians(70)
    sc.camera = cam
    path = path or os.path.join(scena.TMP, "shot.png")
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    sc.render.use_border = False
    return Image.open(path).convert("RGB").copy()


def font(n):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", n)


def label(im, text, n=20):
    ImageDraw.Draw(im).text((10, 8), text, "#FFFFFF", font(n), stroke_width=2, stroke_fill="#20242A")
    return im


VIEWS = (("przód", 0), ("3/4", 38), ("bok", 90), ("tył", 180))
W, H = 330, 520


def cmd_sheet(a, outfits):
    for rid in a.only:
        cfg = outfits[rid]
        sheet = Image.new("RGB", (6 * W, 2 * H + 46), "#20242A")
        ImageDraw.Draw(sheet).text((12, 9), f"{cfg['name']}  ({rid})", "#FFFFFF", font(24))
        for row, woman in enumerate((False, True)):
            arm = figure(rid, cfg, a.src, a.maps or a.out, woman)
            studio((W, H))
            for i, (t, az) in enumerate(VIEWS):
                sheet.paste(label(shot(az), t), (i * W, 46 + row * H))
            pose(arm, "run")
            sheet.paste(label(shot(155), "bieg"), (4 * W, 46 + row * H))
            one = player()
            sheet.paste(one, (5 * W + (W - one.width) // 2, 46 + row * H + 60))
            mid = one.crop((one.width // 2 - 55, one.height // 2 - 62, one.width // 2 + 55, one.height // 2 + 48))
            sheet.paste(mid.resize((220, 220), Image.LANCZOS), (5 * W + 55, 46 + row * H + 298))
            d = ImageDraw.Draw(sheet)
            d.text((5 * W + 15, 46 + row * H + 30), "kamera gracza 1x", "#FFFFFF", font(17))
        sheet.save(os.path.join(a.out, f"{rid}_arkusz.png"))
        print("ARKUSZ", rid, flush=True)


def row_of(rid, cfg, a, reward, views, woman=False, size=(W, H)):
    figure(rid, cfg, a.src, a.maps or a.out, woman, reward)
    studio(size)
    return [shot(az) for az in views]


def cmd_pack(a, outfits):
    """What goes to the game, by the outfit's `look`: <look>/ with its maps and kb_<look>.fbx (the ornament in body B's space
    with the kit's markers and the maps on it, by roblox_b's exporter) and <look>.json."""
    import shutil

    import roblox_b
    for rid in a.only:
        info = json.load(open(os.path.join(a.maps, f"{rid}.json")))
        look, to = info["look"], os.path.join(a.out, info["look"])
        if not re.fullmatch("[a-z_]+", look):
            raise SystemExit(f"{rid}: {look} has a character import_dyes does not read")
        shutil.rmtree(to, ignore_errors=True)
        os.makedirs(to)
        maps = {k: os.path.join(to, f"{look}_{n}.png") for k, n in (("color", "color"), ("metal", "ozdoba_metal"), ("rough", "ozdoba_rough"), ("normal", "normal"))}
        for k, n in (("color", "mapa"), ("metal", "ozdoba_metal"), ("rough", "ozdoba_rough"), ("normal", "normal")):
            if k == "normal" and not info["normal"]:
                maps.pop(k)
                continue
            shutil.copyfile(os.path.join(a.maps, f"{rid}_{n}.png"), maps[k])
        Image.open(maps["color"]).getchannel("A").save(os.path.join(to, f"{look}_maska.png"), optimize=True)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        orn = Ornament(info["part"])
        orn.v, orn.f, orn.sharp = info["mesh"]
        ob = orn.build(info["rects"], ob_name(look, info["part"]))
        scena.wear(ob, roblox_b.outfit_material(look, maps))
        objs = [ob, *roblox_b.markers(f"kb_{look}")]
        for o in objs:
            o.data.name = o.name
        path = roblox_b.fbx(os.path.join(to, f"kb_{look}.fbx"), objs, ob)
        # read back: the same box, the same markers
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.fbx(filepath=path)
        bpy.context.view_layer.update()
        got = {o.name: [o.matrix_world @ v.co for v in o.data.vertices] for o in bpy.data.objects if o.type == "MESH"}
        lo, hi = roblox_b.box(got[ob_name(look, info["part"])])
        size = [hi.x - lo.x, hi.z - lo.z, hi.y - lo.y]
        off = max(abs(p - q) for p, q in zip(size, info["size"]))
        fwd = sum(got[f"kb_{look}__fwd"], Vector()) / 8
        if off > 0.002 or (fwd - Vector((0, -2, 0))).length > 0.002 or len(got) != 4:
            raise SystemExit(f"{look}: the file reads back differently ({off}, {tuple(fwd)}, {list(got)})")
        out = {"id": rid, "look": look, "name": outfits[rid]["name"], "base": info["base"], "off": [roblox_b.ascii_name(n) for n in info["off"]],
               "cloth": info["cloth"], "dye": True, "source_hair": outfits[rid].get("source_hair"),
               "ornament": {"kit": f"kb_{look}", "piece": ob_name(look, info["part"]), "part": info["part"], "offset": info["offset"], "size": info["size"],
                            "triangles": info["ozdoba"]},
               "own_normal": info["normal"], "triangles": info["trojkaty"], "files": sorted(os.listdir(to))}
        with open(os.path.join(to, f"{look}.json"), "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
        print("FBX", look, os.path.getsize(path) // 1024, "KB", info["ozdoba"], info["trojkaty"], "normal" if info["normal"] else "", flush=True)


def ob_name(look, part):
    return f"lb_{look}_ozdoba__{part}"


def cmd_pairs(a, outfits):
    """The pairs of `pair` on one sheet, two in a row."""
    ims = [Image.open(os.path.join(a.out, f"obok_{rid}.png")) for rid in a.only]
    w, h = ims[0].size
    sheet = Image.new("RGB", (2 * w + 20, -(-len(ims) // 2) * (h + 10)), "#20242A")
    for n, im in enumerate(ims):
        sheet.paste(im, (n % 2 * (w + 20), n // 2 * (h + 10)))
    sheet.save(os.path.join(a.out, a.name + ".png"))


def cmd_pair(a, outfits):
    for rid in a.only:
        cfg = outfits[rid]
        ims = row_of(rid, cfg, a, False, (28, 180)) + row_of(rid, cfg, a, True, (28, 180))
        sheet = Image.new("RGB", (4 * W + 12, H + 40), "#20242A")
        d = ImageDraw.Draw(sheet)
        for i, im in enumerate(ims):
            sheet.paste(im, (i * W + 12 * (i > 1), 40))
        d.text((10, 8), "źródło: " + cfg["base"], "#FFFFFF", font(20))
        d.text((2 * W + 22, 8), "nagroda: " + cfg["name"], "#FFFFFF", font(20))
        sheet.save(os.path.join(a.out, f"obok_{rid}.png"))
        print("OBOK", rid, flush=True)


def cmd_draft(a, outfits):
    """A quick look while painting: front, side, back and the run, few samples; every other one on the woman."""
    for rid in a.only:
        woman = a.woman
        arm = figure(rid, outfits[rid], a.src, a.maps or a.out, woman)
        studio((400, 560), 10)
        ims = [shot(az, 8, 11.6) for az in (12, 90, 180)]
        pose(arm, "run")
        ims.append(shot(155, 8, 11.6))
        sheet = Image.new("RGB", (400 * len(ims), 560))
        for i, im in enumerate(ims):
            sheet.paste(im, (400 * i, 0))
        label(sheet, rid).save(os.path.join(a.out, f"szkic_{rid}.png"))
        print("SZKIC", rid, flush=True)


def cmd_board(a, outfits):
    cols = 5
    cells = []
    for n, rid in enumerate(a.only):
        ims = row_of(rid, outfits[rid], a, True, (24, 162), woman=n % 2 == 1, size=(300, 470))
        cell = Image.new("RGB", (600, 502), "#20242A")
        ImageDraw.Draw(cell).text((10, 5), outfits[rid]["name"], "#FFFFFF", font(19))
        for i, im in enumerate(ims):
            cell.paste(im, (300 * i, 32))
        cell.save(os.path.join(a.out, f"_{rid}.png"))
        cells.append(cell)
        print("ZESTAW", rid, flush=True)
    sheet = Image.new("RGB", (612 * min(cols, len(cells)), 510 * -(-len(cells) // cols)), "#20242A")
    for n, c in enumerate(cells):
        sheet.paste(c, (n % cols * 612, n // cols * 510))
    sheet.save(os.path.join(a.out, a.name + ".png"))


def main():
    import nagrody_stroje
    outfits = nagrody_stroje.OUTFITS
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["maps", "sheet", "pair", "board", "draft", "pack", "pairs"])
    ap.add_argument("--woman", action="store_true")
    ap.add_argument("--src", default="/mnt/project-files/zespol/postac")
    ap.add_argument("--maps")
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="zestaw")
    ap.add_argument("--only", type=lambda s: s.split(","), default=list(outfits))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.cmd == "maps":
        for rid in a.only:
            make_map(rid, outfits[rid], a.src, a.out)
    else:
        {"sheet": cmd_sheet, "pair": cmd_pair, "board": cmd_board, "draft": cmd_draft, "pack": cmd_pack, "pairs": cmd_pairs}[a.cmd](a, outfits)


if __name__ == "__main__":
    main()
