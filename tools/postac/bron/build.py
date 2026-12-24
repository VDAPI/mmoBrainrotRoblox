"""The solids of the weapon signatures (Data/WeaponFx): meshes with one painted 512 atlas a file, and the three markers.

    bpy-python -I build.py OUT_DIR
Writes wfx_grot, wfx_sople, wfx_piora, wfx_lodowiec, wfx_gladiator, wfx_platek .glb (+ PNG atlases) and pomiary.json.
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
             [0.018, 0.039, 0.033, 0.03, 0.024, 0.012])
    side = vein(s, [(-0.24, 0.14), (-0.4, 0.05), (-0.55, -0.12), (-0.7, -0.44)], [0.027, 0.024, 0.018, 0.009])
    n = len(z.v)
    z.v += side.v
    z.f += [tuple(i + n for i in f) for f in side.f]
    # the broken inner side burns: seen when the shards fly apart
    n = len(z.v)
    z.blade([(-0.2, -0.03, 0.006, -0.01, 0.027), (0.2, -0.03, 0.01, -0.01, 0.036), (0.7, -0.024, 0.01, -0.01, 0.027)], (0.012, 1.2, 0), (-0.01, -0.4, 0))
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


def odlam():
    """The piece that flies when a crystal snaps."""
    s, c = Solid(), Solid()
    crystal(s, (-0.02, -0.3, 0), (0.08, 0.62, 0.02), 0.17, 5, 23)
    crystal(c, (0.0, -0.1, 0.1), (0.05, 0.4, 0.09), 0.04, 4, 6)
    return {"lod": s.outward(), "rdzen": c.outward()}


CORE, LIP = 0.115, 0.215  # studs the light reaches over the weapon; half its depth
WHITE = 0.018  # studs from a block's inner side to the white core: the blue lip is before it


def bryla(which):
    """A block of old ice, a hand thick: the inner side (x = 0) burns blue, the outer one is broken in ledges."""
    seed, rows, ledge = {
        "a": (31, [(-0.14, 0.24, 0.17), (0.06, 0.4, 0.25), (0.42, 0.5, 0.27), (0.44, 0.36, 0.25), (0.8, 0.3, 0.2)], (0.3, 0.62)),
        "b": (37, [(-0.12, 0.3, 0.2), (0.12, 0.5, 0.27), (0.36, 0.46, 0.28), (0.66, 0.5, 0.24), (0.9, 0.24, 0.15)], (0.05, 0.46)),
        "c": (41, [(-0.12, 0.34, 0.2), (0.2, 0.62, 0.25), (0.52, 0.62, 0.24), (0.55, 0.42, 0.22), (1.06, 0.14, 0.1)], (0.12, 0.6)),
    }[which]
    rng = random.Random(seed)
    s, rings = Solid(), []
    for y, wide, deep in rows:
        j = lambda k: rng.uniform(-k, k)  # noqa: E731
        rings.append([(-0.01, y + j(0.03), deep * 0.7), (-wide * 0.55, y + j(0.05), deep * (1 + j(0.12))),
                      (-wide * (1 + j(0.1)), y + j(0.05) - 0.03, deep * 0.45), (-wide * (1 + j(0.1)), y + j(0.05) - 0.03, -deep * 0.45),
                      (-wide * 0.55, y + j(0.05), -deep * (1 + j(0.12))), (-0.01, y + j(0.03), -deep * 0.7)])
    top, low = rows[-1], rows[0]
    s.loft(rings, (-top[1] * 0.35, top[0] + 0.1, 0.02), (-low[1] * 0.4, low[0] - 0.09, 0))
    # a splinter standing off the ledge
    crystal(s, (-0.3, ledge[0], 0.05), (-0.62, ledge[1] + 0.12, 0.1), 0.13, 4, seed)
    s.outward()
    w = rows[2][1]
    crack = vein(s, [(-0.05, rows[1][0] + 0.02), (-0.4 * w, rows[1][0] + 0.12), (-0.55 * w, rows[2][0] - 0.02), (-0.95 * w, rows[2][0] - 0.08)], [0.08, 0.06, 0.046, 0.02])
    # one unbroken cut of light along the inner side: a deep blue lip over the ice's edge and, out of it, a white core that
    # reaches over the weapon. Every block has the same section, so neighbours run into one line; the ends thin out, the
    # topmost block's into a blade's point over the weapon's tip
    y0, y1 = low[0] - 0.12, top[0] + 0.12
    point = which == "c"
    shares = (0.03, 0.14, 0.4, 0.62, 0.86, 0.97) if not point else (0.03, 0.14, 0.4, 0.64, 0.8, 0.92)
    fat = (0.45, 1, 1, 1, 1, 0.45) if not point else (0.45, 1, 1, 1, 0.58, 0.24)
    lip, core = [], []
    for share, k in zip(shares, fat):
        y, out = y0 + (y1 - y0) * share, -0.12 * k
        shift = CORE * (1 - k) * 0.7 if point else 0  # both sides run together over the weapon
        z = LIP * (0.4 + 0.6 * k)
        lip.append([(out + shift, y, max(z * 0.9, height(s, out, y) + 0.012)), ((WHITE + 0.02) * k + shift, y, z * 0.96)])
        lip[-1] += [(x, y, -z) for x, y, z in lip[-1][::-1]]
        core.append([(shift + WHITE * k, y, z * 0.99), (CORE * k + shift, y, z * 0.62), (CORE * k + shift, y, -z * 0.62), (shift + WHITE * k, y, -z * 0.99)])
    lip = Solid().loft(lip, (CORE * 0.7 if point else 0, y1 + 0.08 * point, 0), (0, y0, 0))
    core = Solid().loft(core, (CORE * 0.8 if point else 0.02, y1 + 0.16 * point, 0), (0.02, y0 - 0.02, 0))
    return {"lod": s, "szczelina": join(lip.outward(), crack), "rdzen": core.outward()}


def kra():
    """A lump that breaks off, without a light of its own (15 Neon parts a player)."""
    s = Solid()
    crystal(s, (-0.05, -0.22, 0), (0.1, 0.26, 0.03), 0.2, 5, 51, waist=0.9)
    return {"lod": s.outward()}


RIVETS = (-38, 4, 44)  # degrees along the great blade, near its inner side


def sierp(big):
    """A forged half-moon axe blade ending in needle points, with one deep notch; the edge is at white heat."""
    c, R, w, end = (0.16, 0.95, 0.56, 78) if big else (0.1, 0.62, 0.38, 84)
    angles = [-66, -52, -36, -18, 0, 18, 23, 38, 53, 66] if big else [-68, -45, -20, 20, 45, 68]
    cut = {23: 0.88} if big else {}  # the edge steps in behind the tooth

    def at(a, r):
        return c - r * math.cos(math.radians(a)), r * math.sin(math.radians(a))

    def deep(a):
        return math.cos(math.radians(a * 90 / end)) ** 0.75
    rows, edge = [], []
    for a in angles:
        k = deep(a)
        r = R * cut.get(a, 1.0)
        o, m, i = at(a, r), at(a, R - 0.42 * w * k), at(a, R - w * k)
        h = 0.095 * k + 0.008
        rows.append([(*o, 0), (*m, h), (*i, h * 0.45), (*i, -h * 0.45), (*m, -h)])
        edge.append(o)
    tips = [(*at(s * end, R * 1.09), 0) for s in (1, -1)]
    s = Solid().loft(rows, *tips)
    if big:
        s.outward()
        # forged rivets on both faces
        for a in RIVETS:
            x, y = at(a, R - 0.68 * w * deep(a))
            top = height(s, x, y)
            for z in (1, -1):
                ring = [(x + 0.05 * math.cos(t), y + 0.05 * math.sin(t), z * (top - 0.02)) for t in (math.tau * n / 6 for n in range(6))]
                s.loft([ring, [(x + (p - x) * 0.7, y + (q - y) * 0.7, z * (top + 0.03)) for p, q, _ in ring]], (x, y, z * (top + 0.042)), (x, y, 0))
    s.outward()
    r = 0.024 if big else 0.02
    # flat round the edge, wider over the faces: heat that eats into the bronze
    heat = Solid().loft([[(x - r, y, 0), (x + r * 2.6, y, r * 1.35), (x + r * 2.6, y, -r * 1.35)] for x, y in edge],
                        (tips[0][0] - 0.02, tips[0][1] + 0.03, 0), (tips[1][0] - 0.02, tips[1][1] - 0.03, 0)).outward()
    if not big:
        return {"braz": s, "zar": heat}
    # the gleam of polished metal: a thin sickle of light along the inner bow, on both faces
    turns = (-50, -30, -8, 14, 34, 50)
    return {"braz": s, "zar": heat, "odblask": vein(s, [at(a, R - 0.87 * w * deep(a)) for a in turns], [0.016, 0.042, 0.062, 0.062, 0.042, 0.016])}


def zuzel():
    s, c = Solid(), Solid()
    crystal(s, (0, -0.19, 0), (0.08, 0.26, 0), 0.12, 4, 61)
    crystal(c, (0, -0.26, 0), (0.08, 0.35, 0), 0.08, 4, 61)
    c.v = [(x + 0.056, y, z) for x, y, z in c.v]
    return {"braz": s.outward(), "zar": c.outward()}


def blysk():
    """The flash of the blow: a star of eight rays, thin from the side, one pair crossing it."""
    s = Solid()
    for k in range(8):
        spoke(s, 45 * k + 90, 0.05, 0.62 if k % 2 else (1.35 if k % 4 == 0 else 1.05), 0.09 if k % 2 else 0.12, 0.09, 0.2)
    for z in (1, -1):
        s.loft([[(0.1, 0, 0), (0, 0.1, 0), (-0.1, 0, 0), (0, -0.1, 0)]], (0, 0, 0.7 * z), (0, 0, 0))
    return {"zar": s.outward()}


def spoke(s, a, r0, r1, wide, deep, mid=0.6):
    """A bar of ice from radius r0 to r1 on the angle `a` (degrees), a diamond in section, pointed at its end."""
    c, n = math.cos(math.radians(a)), math.sin(math.radians(a))

    def p(r, t, z):
        return c * r - n * t, n * r + c * t, z

    def ring(r, w, d):
        return [p(r, w, 0), p(r, 0, d), p(r, -w, 0), p(r, 0, -d)]
    m = r0 + (r1 - r0) * mid
    return s.loft([ring(r0, wide * 0.8, deep), ring(m, wide, deep)], p(r1, 0, 0), p(r0 - 0.03, 0, 0))


def twig(s, a, r, side, long, wide, deep):
    """A side needle of a spoke, 60 degrees off it."""
    x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
    b = math.radians(a + 60 * side)
    c, n = math.cos(b), math.sin(b)
    m = long * 0.45
    ring = [(x + c * m - n * wide, y + n * m + c * wide, 0), (x + c * m, y + n * m, deep), (x + c * m + n * wide, y + n * m - c * wide, 0), (x + c * m, y + n * m, -deep)]
    return s.loft([ring], (x + c * long, y + n * long, 0), (x, y, 0))


def platek(which):
    s, c = Solid(), Solid()
    if which == "a":
        for k in range(6):
            a = 60 * k + 90
            spoke(s, a, 0.3, 1.2, 0.075, 0.075, 0.74)
            for r, n in ((0.52, 0.32), (0.8, 0.27)):
                for q in (1, -1):
                    twig(s, a, r, q, n, 0.045, 0.05)
        s.outward()
        for k in range(6):
            a = math.radians(60 * k + 90)
            pts = [(math.cos(a) * r, math.sin(a) * r) for r in (0.36, 0.7, 1.02)]
            c = join(c, vein(s, pts, [0.03, 0.06, 0.015], 0.016))
    elif which == "b":
        for k in range(6):
            spoke(s, 60 * k + 120, 0.3, 0.72, 0.13, 0.085, 0.3)
        hexes = [(math.cos(math.radians(60 * k + 120)), math.sin(math.radians(60 * k + 120))) for k in range(6)]
        for r, d in ((0.31, 0.12),):
            rows = [[(x * r, y * r, d), (x * (r + 0.07), y * (r + 0.07), 0), (x * r, y * r, -d), (x * (r - 0.07), y * (r - 0.07), 0)] for x, y in [*hexes, hexes[0]]]
            c.loft(rows)
        n = len(c.v)
        c.v += [(x * 0.17, y * 0.17, 0) for x, y in hexes] + [(0, 0, 0.15), (0, 0, -0.15)]
        c.f += [t for k in range(6) for t in ((n + k, n + (k + 1) % 6, n + 6), (n + (k + 1) % 6, n + k, n + 7))]
    else:
        for k in range(6):
            a = 60 * k + 90
            spoke(s, a, 0.08, 0.52, 0.05, 0.05, 0.6)
            for q in (1, -1):
                twig(s, a, 0.24, q, 0.19, 0.035, 0.035)
        c.v += [(math.cos(math.radians(60 * k + 120)) * 0.13, math.sin(math.radians(60 * k + 120)) * 0.13, 0) for k in range(6)] + [(0, 0, 0.1), (0, 0, -0.1)]
        c.f += [t for k in range(6) for t in ((k, (k + 1) % 6, 6), ((k + 1) % 6, k, 7))]
    return {"szron": s.outward(), "swiatlo": c.outward()}


def krag():
    """The ring of rime that bursts off a flake as it locks: a thin hexagon with splinters flying off its corners."""
    s = Solid()
    hexes = [(math.cos(math.radians(60 * k + 90)), math.sin(math.radians(60 * k + 90))) for k in range(6)]
    s.loft([[(x * r, y * r, z) for r, z in ((1.24, 0), (1.32, 0.06), (1.4, 0), (1.32, -0.06))] for x, y in [*hexes, hexes[0]]])
    for k in range(6):
        spoke(s, 60 * k + 90, 1.36, 1.7, 0.09, 0.04, 0.3)
        spoke(s, 60 * k + 120, 1.22, 1.5, 0.07, 0.04, 0.3)
    return {"blysk": s.outward()}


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
    if which == "d":  # the one that falls: a single light feather, its middle alight
        s, shaft = quill(1.2, 0.48, 0, 0.15)
        s.outward()
        mid = [(shaft(u)[0] - 0.02, shaft(u)[1]) for u in (0.03, 0.35, 0.66, 0.97)]
        return {"pioro": s, "blask": vein(s, mid, [0.03, 0.2, 0.17, 0.02], 0.014)}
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
    if which == "c":  # the least one burns in one colour: its light goes to the falling feathers (15 Neon parts a player)
        return {"pioro": s, "blask": join(glow, rim(line, 0.026))}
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
    """`slot` = where the piece's origin lies in the atlas, and its scale there (1 = PX)."""
    k = PX * (slot[2] if len(slot) > 2 else 1)
    return slot[0] + v[0] * k, slot[1] - v[1] * k


def mix(a, b, k):
    k = np.clip(k, 0, 1)[:, :, None]
    return a * (1 - k) + b * k


def paint_ice(shapes, deep_color, mid, pale, rime, gold=None, seed=1, radial=False, crest=None):
    """Old clear ice: dark in the depth of the root, pale at the point, white rime on the edges, cracks and trapped air."""
    img = np.tile(rgb(mid), (N, N, 1))
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    streak = noise(seed, 7, stretch=9)
    cloud = noise(seed + 1, 46)
    for solid, slot in shapes:
        mask, inner = mask_of(solid, slot)
        ys = [place(v, slot)[1] for v in solid.v]
        low, high = max(ys), min(ys)
        up = np.clip((low - yy) / (low - high), 0, 1)
        if radial:  # a flake grows from its middle
            r = np.hypot(xx - slot[0], yy - slot[1])
            up = np.clip(r / max(math.dist(place(v, slot), slot[:2]) for v in solid.v), 0, 1)
        c = mix(np.tile(rgb(deep_color), (N, N, 1)), np.tile(rgb(mid), (N, N, 1)), up * 1.9 + (cloud - 0.5) * 0.7)
        c = mix(c, np.tile(rgb(pale), (N, N, 1)), (up - 0.5) * 1.7 + (streak - 0.5) * 0.55)
        c = mix(c, np.tile(rgb(rime), (N, N, 1)), (1 - inner) ** 1.5 * (0.6 + 0.55 * cloud))
        c *= (0.84 + 0.3 * streak)[:, :, None]
        if crest:  # its upper edges catch the sky
            for d, k in ((10, 1.0), (20, 0.5)):
                over = np.minimum(np.roll(mask, d, 0), np.minimum(np.roll(mask, (d, d // 2), (0, 1)), np.roll(mask, (d, -d // 2), (0, 1))))
                c = mix(c, np.tile(rgb(crest), (N, N, 1)), (1 - over) * k)
            c = mix(c, np.tile(rgb(crest), (N, N, 1)), (up - 0.86 + (cloud - 0.5) * 0.2) * 6)
        region = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(13)), float) / 255
        img = mix(img, c, region)
        # cracks: thin white lines with a dark side
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        rng = random.Random(seed + int(slot[0]))
        inside = np.argwhere(inner > min(0.55, inner.max() * 0.7))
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
            img = mix(img, np.tile(rgb(gold[0]), (N, N, 1)), halo * gold[2])
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def paint_bronze(shapes):
    """Smooth dark bronze, a little brighter where the hand has worn it, three deep scars and bright rivets; red-hot only
    by the edge."""
    img = np.tile(rgb("#4A2A14"), (N, N, 1))
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    cloud = noise(71, 60)
    for solid, slot, arc in shapes:
        mask, inner = mask_of(solid, slot)
        c = mix(np.tile(rgb("#5C3816"), (N, N, 1)), np.tile(rgb("#C28638"), (N, N, 1)), 0.2 + inner * 0.55 + (cloud - 0.5) * 0.45)
        if not arc:
            c = c * 1.2
        if arc:
            (cx, cy), R, w = place((arc[0], 0), slot), arc[1] * PX, arc[2] * PX
            r = np.hypot(xx - cx, yy - cy)
            turn = np.degrees(np.arctan2(cy - yy, cx - xx))
            # the ridge catches the light
            c = mix(c, np.tile(rgb("#E2AC5C"), (N, N, 1)), (1 - np.abs(r - (R - 0.5 * w)) / (0.07 * w)) * 0.8)
            # polished metal, not hide: a long bright gleam follows the inner bow, a dark line behind it
            inn = r - (R - w * np.clip(np.cos(np.radians(turn * 90 / (78 if arc[1] > 0.8 else 84))), 0.02, 1) ** 0.75)
            c = mix(c, np.tile(rgb("#3A200C"), (N, N, 1)), (1 - np.abs(inn - 0.25 * w) / (0.07 * w)) * 0.5)
            c = mix(c, np.tile(rgb("#FFE9B4"), (N, N, 1)), (1 - np.abs(inn - 0.1 * w) / (0.11 * w)) * 1.6)
            for at, lean, a0 in ((-28, 26, 0.38), (13, -20, 0.3), (47, 30, 0.42)):  # the scars: a dark cut with one bright lip
                off = (turn - at) - lean * ((R - r) / w - 0.6)
                here = np.clip(1 - np.abs((R - r) / w - 0.62) / a0, 0, 1)
                c = mix(c, np.tile(rgb("#120803"), (N, N, 1)), (1.3 - np.abs(off) / 1.5) * here * 2.5)
                c = mix(c, np.tile(rgb("#F2B765"), (N, N, 1)), (1 - np.abs(off - 2.4) / 1.1) * here * 1.6)
            heat = np.clip((r - (R - 0.3 * w)) / (0.26 * w) + (cloud - 0.5) * 0.3, 0, 1)
            c = mix(c, np.tile(rgb("#C8401A"), (N, N, 1)), heat * 1.1)
            c = mix(c, np.tile(rgb("#FFA63A"), (N, N, 1)), (heat - 0.5) * 2)
            if arc[1] > 0.8:
                for a in RIVETS:
                    q = math.radians(a)
                    k = math.cos(math.radians(a * 90 / 78)) ** 0.75
                    ro = R - 0.68 * w * k
                    d = np.hypot(xx - (cx - ro * math.cos(q)), yy - (cy - ro * math.sin(q)))
                    c = mix(c, np.tile(rgb("#170B05"), (N, N, 1)), (15 - d) / 3)
                    c = mix(c, np.tile(rgb("#E0A255"), (N, N, 1)), (10.5 - d) / 2)
        region = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(11)), float) / 255
        img = mix(img, c, region)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def paint_feather(shapes, glow):
    """Ivory vanes turning to old gold at the root, combed barbs, worn dark gaps between them."""
    img = np.tile(rgb("#E6CF95"), (N, N, 1))
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    cloud = noise(4, 40)
    for k, (solid, slot) in enumerate(shapes):
        mask, inner = mask_of(solid, slot)
        ys = [place(v, slot)[1] for v in solid.v]
        low, high = max(ys), min(ys)
        up = np.clip((low - yy) / (low - high), 0, 1)
        c = mix(np.tile(rgb("#B8791F"), (N, N, 1)), np.tile(rgb("#EBCB80"), (N, N, 1)), up * 3.2 + (cloud - 0.5) * 0.4)
        c = mix(c, np.tile(rgb("#FFF6DE"), (N, N, 1)), (up - 0.26) * 1.9 + (cloud - 0.5) * 0.3)
        if k == 3:  # the falling one is pale all over: it must be seen against the night
            c = mix(np.tile(rgb("#FFE3A0"), (N, N, 1)), np.tile(rgb("#FFFFFF"), (N, N, 1)), up * 2.4)
        # the barbs run up and away from the shaft
        x0 = slot[0] - 8
        comb = np.sin((yy + np.abs(xx - x0) * 1.25) * math.tau / 7.5 + cloud * 5)
        c *= (0.93 + 0.09 * comb)[:, :, None]
        gap = (np.sin((yy + np.abs(xx - x0) * 1.25) * math.tau / 47 + 2 * k) > 0.93) & (inner < 0.75)
        c = mix(c, np.tile(rgb("#9A6420"), (N, N, 1)), gap * (0.3 if k == 3 else 0.75))
        c = mix(c, np.tile(rgb("#FFD27A" if k == 3 else "#D9A441"), (N, N, 1)), (1 - inner) ** 2 * 0.6)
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
                                  gold=("#8F7434", [(g["zyla"], slot)], 0.5)), {"zyla": "#E8C25A", "brzeg": "#8FC4FF"}))
    a, b, d, sa, sb, sd = sopel("a"), sopel("b"), odlam(), (130, 270), (360, 270), (256, 440)
    report.update(write(out, "wfx_sople", {"wfx_sopel_a": (a, sa), "wfx_sopel_b": (b, sb), "wfx_odlam": (d, sd)},
                        paint_ice([(a["lod"], sa), (b["lod"], sb), (d["lod"], sd)], "#1D6C9C", "#56B4E2", "#C9ECFF", "#FFFFFF", seed=20),
                        {"rdzen": "#7FD6FF"}))
    f = {k: pioro(k) for k in "abcd"}
    s = {"a": (95, 470), "b": (225, 470), "c": (350, 470), "d": (460, 470)}
    report.update(write(out, "wfx_piora", {f"wfx_pioro_{k}": (f[k], s[k]) for k in "abcd"},
                        paint_feather([(f[k]["pioro"], s[k]) for k in "abcd"], [(f[k]["blask"], s[k]) for k in "abc"]), {"blask": "#FFE7AC", "brzeg": "#FFB53A"}))
    bl = {f"wfx_bryla_{k}": (bryla(k), at) for k, at in (("a", (150, 270)), ("b", (315, 270)), ("c", (480, 270)))}
    bl["wfx_kra"] = (kra(), (256, 440))
    report.update(write(out, "wfx_lodowiec", bl, paint_ice([(m["lod"], at) for m, at in bl.values()], "#0A2A66", "#1B6FC0", "#5CC6EE", "#D6F4FF", seed=44, crest="#9ED8FF"),
                        {"szczelina": "#1E9EFA", "rdzen": "#EFFBFF"}))
    gl = {"wfx_sierp": (sierp(True), (210, 225)), "wfx_sierp_maly": (sierp(False), (430, 225)), "wfx_zuzel": (zuzel(), (256, 455))}
    flash = {"wfx_blysk": (blysk(), (256, 256, 0.4))}
    report.update(write(out, "wfx_gladiator", {**gl, **flash}, paint_bronze([(m["braz"], at, arc) for (m, at), arc in zip(gl.values(), ((0.16, 0.95, 0.56), (0.1, 0.62, 0.38), None))]),
                        {"zar": "#FFC45A", "odblask": "#FFE9B4"}))
    pl = {"wfx_platek_a": (platek("a"), (130, 130, 0.5)), "wfx_platek_b": (platek("b"), (385, 130, 0.8)), "wfx_platek_maly": (platek("m"), (256, 385, 0.95))}
    pl_ring = {"wfx_krag": (krag(), (256, 256, 0.4))}
    report.update(write(out, "wfx_platek", {**pl, **pl_ring}, paint_ice([(m["szron"], at) for m, at in pl.values()], "#2FA2E6", "#8FDDFB", "#E8FBFF", "#FFFFFF", seed=63, radial=True),
                        {"swiatlo": "#8FF0FF", "blysk": "#E4FCFF"}))

    def sum_of(*names):
        return sum(v for n in names for k, v in report.items() if k.rsplit("_", 1)[0] == n)
    p, k = "wfx_pioro_", "wfx_bryla_"
    whole = {"weapon_thorn_head": 3 * sum_of("wfx_grot"),
             "weapon_s2_iceedge": 3 * sum_of("wfx_sopel_a", "wfx_sopel_b") + 4 * sum_of("wfx_odlam"),
             "weapon_holy": 2 * sum_of(p + "a", p + "b", p + "c") + 3 * sum_of(p + "d"),
             "weapon_s1_glacier": 2 * sum_of(k + "a", k + "b", k + "c") + 4 * sum_of("wfx_kra"),
             "weapon_gladiator": 2 * sum_of("wfx_sierp", "wfx_sierp_maly") + 4 * sum_of("wfx_zuzel") + sum_of("wfx_blysk"),
             "weapon_frost": sum_of("wfx_platek_a", "wfx_platek_b") + 2 * sum_of("wfx_platek_maly") + sum_of("wfx_krag")}
    json.dump({"trojkaty": report, "caly_podpis": whole, "limit": 1500, "atlas": N}, open(f"{out}/pomiary.json", "w"), indent=1)
    print(report, whole)


if __name__ == "__main__":
    main()
