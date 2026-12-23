"""The solids of the weapon signatures (Data/WeaponFx): meshes with one painted 512 atlas a file, and the three markers.

    bpy-python -I build.py OUT_DIR
Writes wfx_grot.glb, wfx_sople.glb, wfx_piora.glb (+ PNG atlases) and pomiary.json.
A piece's frame = the game's (Data/WeaponFx): +Y its length from the root, Z square to its face, -X away from the weapon.
Blender: (x, y, z) -> (x, -z, y), so the exported file is in the game's axes.
"""
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

N = 512
PX = 200  # atlas pixels per stud


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


class Solid:
    """Vertices, triangles; `z` symmetric unless said. `uv` is planar (x, y) put at the slot of the piece."""

    def __init__(self):
        self.v, self.f = [], []

    def loft(self, rings, tip=None, root=None):
        """Rings of the same number of points, joined; closed by a point at each end."""
        n, first = len(rings[0]), len(self.v)
        for r in rings:
            self.v += [tuple(p) for p in r]
        for k in range(len(rings) - 1):
            for i in range(n):
                a, b = first + k * n + i, first + k * n + (i + 1) % n
                self.f += [(a, b, b + n), (a, b + n, a + n)]
        for end, at, flip in ((tip, len(rings) - 1, False), (root, 0, True)):
            if end is None:
                continue
            c = len(self.v)
            self.v.append(tuple(end))
            for i in range(n):
                a, b = first + at * n + i, first + at * n + (i + 1) % n
                self.f.append((b, a, c) if flip else (a, b, c))
        return self

    def blade(self, stations, tip, root):
        """A two-faced crystal blade: stations (y, left, right, ridge, height)."""
        return self.loft([[(l, y, 0), (r, y, h), (q, y, 0), (r, y, -h)][::1] for y, l, q, r, h in stations], tip, root)

    def outward(self):
        """Every triangle wound outwards (by the signed volume of the connected parts)."""
        parent = list(range(len(self.v)))

        def find(a):
            while parent[a] != a:
                a = parent[a]
            return a
        for a, b, c in self.f:
            parent[find(a)] = find(b)
            parent[find(b)] = find(c)
        vol = {}
        for a, b, c in self.f:
            p, q, r = (np.array(self.v[i]) for i in (a, b, c))
            vol[find(a)] = vol.get(find(a), 0) + float(np.dot(p, np.cross(q, r)))
        self.f = [(a, c, b) if vol[find(a)] < 0 else (a, b, c) for a, b, c in self.f]
        return self


def height(solid, x, y):
    """The front face's z over (x, y)."""
    best = 0
    for f in solid.f:
        (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = (solid.v[i] for i in f)
        d = (y2 - y3) * (x1 - x3) + (x3 - x2) * (y1 - y3)
        if abs(d) < 1e-9:
            continue
        a = ((y2 - y3) * (x - x3) + (x3 - x2) * (y - y3)) / d
        b = ((y3 - y1) * (x - x3) + (x1 - x3) * (y - y3)) / d
        if a >= -1e-6 and b >= -1e-6 and a + b <= 1 + 1e-6:
            best = max(best, a * z1 + b * z2 + (1 - a - b) * z3)
    return best


def vein(on, points, widths, lift=0.012):
    """A glowing crack through `on` along `points` (x, y): it stands out of both faces."""
    out, rings = Solid(), []
    for k, ((x, y), w) in enumerate(zip(points, widths)):
        a = points[max(0, k - 1)]
        b = points[min(len(points) - 1, k + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy)
        nx, ny = -dy / n * w / 2, dx / n * w / 2
        top = height(on, x, y) + lift
        rings.append([(x - nx, y - ny, 0), (x, y, top), (x + nx, y + ny, 0), (x, y, -top)])
        # the sides of the crack keep to the surface
        for s, j in ((-1, 0), (1, 2)):
            px, py, _ = rings[-1][j]
            rings[-1][j] = (px, py, 0)
        rings[-1] = [
            (x - nx, y - ny, height(on, x - nx, y - ny) + lift / 3), (x + nx, y + ny, height(on, x + nx, y + ny) + lift / 3),
            (x + nx, y + ny, -height(on, x + nx, y + ny) - lift / 3), (x - nx, y - ny, -height(on, x - nx, y - ny) - lift / 3)]
    e0, e1 = points[0], points[-1]
    return out.loft(rings, (*e1, 0), (*e0, 0)).outward()


def crystal(solid, root, tip, radius, sides=5, seed=0, bend=(0, 0, 0), waist=0.75):
    """A prism that widens a little from its root and ends in a slanted point."""
    rng = random.Random(seed)
    a, b = np.array(root, float), np.array(tip, float)
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, (0, 0, 1))
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    phase = rng.uniform(0, 1)
    rings = []
    for share, r in ((0.0, waist), (0.3, 1.0), (0.66, 0.74)):
        c = a + (b - a) * share + np.array(bend) * math.sin(math.pi * share)
        rings.append([c + (u * math.cos(t) + w * math.sin(t) * 0.8) * radius * r * (1 + 0.16 * rng.uniform(-1, 1))
                      + d * rng.uniform(-0.05, 0.05) * (share > 0.5) for t in (math.tau * (i + phase) / sides for i in range(sides))])
    return solid.loft(rings, b, a - d * 0.05)


def rim(points, r=0.022):
    """A burning edge along `points` (x, y), ending in a point."""
    rings = [[(x - r, y, 0), (x + r * 0.5, y, r), (x + r * 1.4, y, 0), (x + r * 0.5, y, -r)] for x, y in points[:-1]]
    return Solid().loft(rings, (*points[-1], 0), (points[0][0], points[0][1] - 2 * r, 0)).outward()


def join(*solids):
    out = Solid()
    for s in solids:
        n = len(out.v)
        out.v += s.v
        out.f += [tuple(i + n for i in f) for f in s.f]
    return out


# the pieces ------------------------------------------------------------------------------------------------------------
def grot():
    s = Solid()
    s.blade([(-0.36, -0.2, -0.03, -0.1, 0.04), (-0.05, -0.47, -0.02, -0.2, 0.15), (0.22, -0.52, -0.02, -0.2, 0.19),
             (0.62, -0.34, -0.01, -0.13, 0.15), (1.0, -0.17, 0.0, -0.07, 0.08)], (0.0, 1.42, 0), (-0.06, -0.52, 0))
    # the barb and a smaller one over it: they give the head its silhouette
    s.loft([[(-0.3, 0.28, 0), (-0.32, 0.1, 0.12), (-0.24, -0.08, 0), (-0.32, 0.1, -0.12)],
            [(-0.62, -0.02, 0), (-0.55, -0.14, 0.09), (-0.45, -0.24, 0), (-0.55, -0.14, -0.09)],
            [(-0.79, -0.38, 0), (-0.72, -0.43, 0.05), (-0.64, -0.46, 0), (-0.72, -0.43, -0.05)]], (-0.84, -0.86, 0), (-0.15, 0.12, 0))
    s.loft([[(-0.3, 0.72, 0), (-0.33, 0.6, 0.08), (-0.3, 0.46, 0), (-0.33, 0.6, -0.08)],
            [(-0.5, 0.5, 0), (-0.49, 0.42, 0.045), (-0.44, 0.36, 0), (-0.49, 0.42, -0.045)]], (-0.62, 0.2, 0), (-0.15, 0.62, 0))
    s.outward()
    z = vein(s, [(-0.12, -0.3), (-0.27, -0.06), (-0.17, 0.2), (-0.25, 0.42), (-0.1, 0.74), (-0.07, 1.08)],
             [0.03, 0.065, 0.055, 0.05, 0.04, 0.02])
    side = vein(s, [(-0.24, 0.14), (-0.4, 0.05), (-0.55, -0.12), (-0.7, -0.44)], [0.045, 0.04, 0.03, 0.015])
    n = len(z.v)
    z.v += side.v
    z.f += [tuple(i + n for i in f) for f in side.f]
    # the broken inner side burns: seen when the shards fly apart
    n = len(z.v)
    z.blade([(-0.2, -0.05, 0.008, -0.01, 0.045), (0.2, -0.05, 0.012, -0.01, 0.06), (0.7, -0.04, 0.012, -0.01, 0.045)], (0.012, 1.2, 0), (-0.01, -0.4, 0))
    edge = join(rim([(-0.48, -0.05), (-0.53, 0.22), (-0.35, 0.62), (-0.175, 1.0), (0.0, 1.45)]),
                rim([(-0.33, 0.26), (-0.63, -0.02), (-0.8, -0.38), (-0.85, -0.9)], 0.019))
    return {"lod": s, "zyla": z.outward(), "brzeg": edge}


def sopel(which):
    s, c = Solid(), Solid()
    if which == "a":
        crystal(s, (0, -0.1, 0), (0.1, 1.18, 0.0), 0.17, 5, 3, bend=(-0.07, 0, 0))
        crystal(s, (-0.09, -0.06, 0.05), (-0.36, 0.62, 0.12), 0.1, 4, 5)
        crystal(s, (0.08, -0.06, -0.05), (0.3, 0.46, -0.12), 0.085, 4, 8)
        crystal(c, (0.03, 0.0, 0.1), (0.07, 0.86, 0.105), 0.045, 4, 2, bend=(-0.05, 0, 0.035))
        crystal(c, (0.02, 0.0, -0.1), (0.06, 0.7, -0.1), 0.045, 4, 4, bend=(-0.05, 0, -0.035))
    else:
        crystal(s, (0, -0.1, 0), (0.05, 1.05, 0.0), 0.15, 5, 11, bend=(-0.05, 0, 0))
        crystal(s, (0.08, -0.05, 0.03), (0.38, 0.72, 0.06), 0.11, 5, 13)
        crystal(s, (-0.07, -0.05, -0.04), (-0.26, 0.38, -0.1), 0.08, 4, 17)
        crystal(c, (0.0, 0.0, 0.09), (0.03, 0.74, 0.09), 0.04, 4, 6, bend=(-0.04, 0, 0.03))
        crystal(c, (0.0, 0.0, -0.09), (0.03, 0.62, -0.09), 0.04, 4, 9, bend=(-0.04, 0, -0.03))
    return {"lod": s.outward(), "rdzen": c.outward()}


def quill(long, wide, back, bow, step=1):
    """A feather: the shaft bows by `bow` towards the axis (+x), the vane is wider on the outer side, `back` = its lean."""
    def shaft(u):
        return (-0.12 * math.sin(math.pi * min(1, u * 1.15)) * long * 0.8 + bow * u ** 2.2, long * u)
    outer = [(0.1, 0.25), (0.22, 0.78), (0.34, 1.0), (0.44, 0.86), (0.47, 0.98), (0.62, 0.92), (0.7, 0.7), (0.725, 0.82), (0.86, 0.55)]
    rows = []
    for u, w in outer[::step]:
        x, y = shaft(u)
        rows.append((y, x - wide * 0.62 * w, x + wide * 0.38 * min(1, w * 1.05), x, 0.034 * (1.15 - u)))
    s = Solid().blade(rows, (*shaft(1.0), 0), (0, -0.02, 0))
    return s, shaft


def pioro(which):
    long, wide, bow = {"a": (2.1, 0.56, 0.32), "b": (1.65, 0.54, 0.24), "c": (1.2, 0.48, 0.15)}[which]
    s, shaft = quill(long, wide, 0, bow)
    # a shorter covert feather over it, on both faces
    small, _ = quill(long * 0.45, wide * 0.8, 0, bow * 0.4, 2)
    small.v = [(x - 0.1 * wide, y, z * 2.3) for x, y, z in small.v]
    s = join(s, small).outward()
    # the middle of the vane shines, the outer rim burns
    mid = [(shaft(u)[0] - 0.05 * wide, shaft(u)[1]) for u in (0.03, 0.2, 0.42, 0.66, 0.97)]
    glow = vein(s, mid, [0.05, 0.36 * wide, 0.44 * wide, 0.36 * wide, 0.02], 0.016)
    line = []
    for u, w in ((0.12, 0.3), (0.34, 1.0), (0.62, 0.92), (0.86, 0.55), (1.0, 0.0)):
        x, y = shaft(u)
        line.append((x - wide * 0.62 * w, y))
    return {"pioro": s, "blask": glow, "brzeg": rim(line, 0.026)}


# paint -----------------------------------------------------------------------------------------------------------------
def noise(seed, cell, shape=(N, N), stretch=1):
    r = np.random.default_rng(seed)
    a = r.random((max(2, shape[0] // (cell * stretch) + 2), max(2, shape[1] // cell + 2)))
    return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((shape[1], shape[0]), Image.Resampling.BICUBIC), float) / 255


def mask_of(solids, slot):
    """The shape's silhouette in the atlas, and how deep inside it a pixel is (0 at the rim .. 1)."""
    im = Image.new("L", (N * 2, N * 2), 0)
    d = ImageDraw.Draw(im)
    for f in solids.f:
        d.polygon([tuple(2 * c for c in place(solids.v[i], slot)) for i in f], fill=255)
    im = im.resize((N, N), Image.Resampling.LANCZOS)
    deep = np.asarray(im.filter(ImageFilter.GaussianBlur(9)), float) / 255
    return np.asarray(im, float) / 255, np.clip((deep - 0.45) / 0.5, 0, 1)


def place(v, slot):
    return slot[0] + v[0] * PX, slot[1] - v[1] * PX


def mix(a, b, k):
    k = np.clip(k, 0, 1)[:, :, None]
    return a * (1 - k) + b * k


def paint_ice(shapes, deep_color, mid, pale, rime, gold=None, seed=1):
    """Old clear ice: dark in the depth of the root, pale at the point, white rime on the edges, cracks and trapped air."""
    img = np.tile(rgb(mid), (N, N, 1))
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    streak = noise(seed, 7, stretch=9)
    cloud = noise(seed + 1, 46)
    for solid, slot in shapes:
        mask, inner = mask_of(solid, slot)
        ys = [slot[1] - v[1] * PX for v in solid.v]
        low, high = max(ys), min(ys)
        up = np.clip((low - yy) / (low - high), 0, 1)
        c = mix(np.tile(rgb(deep_color), (N, N, 1)), np.tile(rgb(mid), (N, N, 1)), up * 1.9 + (cloud - 0.5) * 0.7)
        c = mix(c, np.tile(rgb(pale), (N, N, 1)), (up - 0.5) * 1.7 + (streak - 0.5) * 0.55)
        c = mix(c, np.tile(rgb(rime), (N, N, 1)), (1 - inner) ** 1.5 * (0.6 + 0.55 * cloud))
        c *= (0.84 + 0.3 * streak)[:, :, None]
        region = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(13)), float) / 255
        img = mix(img, c, region)
        # cracks: thin white lines with a dark side
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        rng = random.Random(seed + int(slot[0]))
        inside = np.argwhere(inner > 0.55)
        for _ in range(9):
            y, x = inside[rng.randrange(len(inside))]
            a = rng.uniform(-0.6, 0.6) + math.pi / 2
            pts = [(x, y)]
            for _ in range(rng.randint(3, 5)):
                a += rng.uniform(-0.8, 0.8)
                s = rng.uniform(6, 17)
                pts.append((pts[-1][0] + math.cos(a) * s, pts[-1][1] - math.sin(a) * s))
            d.line([(px + 1.5, py + 1) for px, py in pts], fill=tuple(int(v) for v in rgb(deep_color)), width=2)
            d.line(pts, fill=tuple(int(v) for v in rgb(rime)), width=1)
        for _ in range(16):
            y, x = inside[rng.randrange(len(inside))]
            r = rng.uniform(0.8, 2.4)
            d.ellipse([x - r, y - r * 1.5, x + r, y + r * 1.5], outline=tuple(int(v) for v in rgb(pale)))
        img = np.asarray(im, float)
    if gold is not None:
        for solid, slot in gold[1]:
            mask, _ = mask_of(solid, slot)
            halo = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)), float) / 255
            img = mix(img, np.tile(rgb(gold[0]), (N, N, 1)), halo * 0.85)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def paint_feather(shapes, glow):
    """Ivory vanes turning to old gold at the root, combed barbs, worn dark gaps between them."""
    img = np.tile(rgb("#E6CF95"), (N, N, 1))
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    cloud = noise(4, 40)
    for k, (solid, slot) in enumerate(shapes):
        mask, inner = mask_of(solid, slot)
        ys = [slot[1] - v[1] * PX for v in solid.v]
        low, high = max(ys), min(ys)
        up = np.clip((low - yy) / (low - high), 0, 1)
        c = mix(np.tile(rgb("#B8791F"), (N, N, 1)), np.tile(rgb("#EBCB80"), (N, N, 1)), up * 3.2 + (cloud - 0.5) * 0.4)
        c = mix(c, np.tile(rgb("#FFF6DE"), (N, N, 1)), (up - 0.26) * 1.9 + (cloud - 0.5) * 0.3)
        # the barbs run up and away from the shaft
        x0 = slot[0] - 8
        comb = np.sin((yy + np.abs(xx - x0) * 1.25) * math.tau / 7.5 + cloud * 5)
        c *= (0.93 + 0.09 * comb)[:, :, None]
        gap = (np.sin((yy + np.abs(xx - x0) * 1.25) * math.tau / 47 + 2 * k) > 0.93) & (inner < 0.75)
        c = mix(c, np.tile(rgb("#9A6420"), (N, N, 1)), gap * 0.75)
        c = mix(c, np.tile(rgb("#D9A441"), (N, N, 1)), (1 - inner) ** 2 * 0.6)
        region = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(11)), float) / 255
        img = mix(img, c, region)
    for solid, slot in glow:
        mask, _ = mask_of(solid, slot)
        halo = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), float) / 255
        img = mix(img, np.tile(rgb("#D98F2B"), (N, N, 1)), halo * 0.7)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


# out -------------------------------------------------------------------------------------------------------------------
def material(name, image=None, color=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.45
    if image:
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(image)
        m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
    else:
        c = rgb(color) / 255
        c = (*np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4), 1)
        b.inputs["Base Color"].default_value = b.inputs["Emission Color"].default_value = c
        b.inputs["Emission Strength"].default_value = 1
    return m


def make(name, solid, mat, slot):
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, -z, y) for x, y, z in solid.v], [], solid.f)
    uv = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        p.use_smooth = False
        for li, vi in zip(p.loop_indices, p.vertices):
            u, v = place(solid.v[vi], slot)
            uv.data[li].uv = (u / N, 1 - v / N)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def write(out, file, models, picture, lights):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    png = os.path.join(out, f"{file}_color.png")
    picture.save(png)
    mats = {"p": material(file + "_malowany", png), **{k: material(f"{file}_{k}", color=c) for k, c in lights.items()}}
    count = {}
    for name, (parts, slot) in models.items():
        for part, solid in parts.items():
            make(f"{name}_{part}", solid, mats.get(part, mats["p"]), slot)
            count[f"{name}_{part}"] = len(solid.f)
    for suffix, at in (("__ref", (0, 0, 0)), ("__up", (0, 0, 2)), ("__fwd", (0, 2, 0))):
        me = bpy.data.meshes.new(file + suffix)
        me.from_pydata([(x * .5, y * .5, z * .5) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)], [],
                       [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
        ob = bpy.data.objects.new(file + suffix, me)
        ob.location = at
        bpy.context.scene.collection.objects.link(ob)
    bpy.ops.export_scene.gltf(filepath=os.path.join(out, file + ".glb"), export_format="GLB", export_yup=True)
    return count


def main():
    out = sys.argv[-1]
    os.makedirs(out, exist_ok=True)
    report = {}
    g, slot = grot(), (260, 330)
    report.update(write(out, "wfx_grot", {"wfx_grot": (g, slot)},
                        paint_ice([(g["lod"], slot)], "#2450B0", "#4F90F2", "#BFE0FF", "#F2FAFF",
                                  gold=("#C98F2C", [(g["zyla"], slot)])), {"zyla": "#F0B23C", "brzeg": "#8FC4FF"}))
    a, b, sa, sb = sopel("a"), sopel("b"), (130, 330), (360, 330)
    report.update(write(out, "wfx_sople", {"wfx_sopel_a": (a, sa), "wfx_sopel_b": (b, sb)},
                        paint_ice([(a["lod"], sa), (b["lod"], sb)], "#1D6C9C", "#56B4E2", "#C9ECFF", "#FFFFFF", seed=20),
                        {"rdzen": "#7FD6FF"}))
    f = {k: pioro(k) for k in "abc"}
    s = {"a": (105, 470), "b": (260, 470), "c": (415, 470)}
    report.update(write(out, "wfx_piora", {f"wfx_pioro_{k}": (f[k], s[k]) for k in "abc"},
                        paint_feather([(f[k]["pioro"], s[k]) for k in "abc"], [(f[k]["blask"], s[k]) for k in "abc"]), {"blask": "#FFE7AC", "brzeg": "#FFB53A"}))
    whole = {"weapon_thorn_head": 3 * sum(v for k, v in report.items() if "grot" in k),
             "weapon_s2_iceedge": 3 * sum(v for k, v in report.items() if "sopel" in k),
             "weapon_holy": 2 * sum(v for k, v in report.items() if "pioro" in k)}
    json.dump({"trojkaty": report, "caly_podpis": whole, "limit": 1500, "atlas": N}, open(f"{out}/pomiary.json", "w"), indent=1)
    print(report, whole)


if __name__ == "__main__":
    main()
