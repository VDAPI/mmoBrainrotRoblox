"""The Guide's Lantern (postac.swiatlo_latarnia, worn light light_latarnia): geometry, baked atlas, GLB, measures.

    bpy-python -I build.py --variant v5 --out DIR   (older variants: their shapes, painted as v5; as they were in git)

Origin = the hook (top of the hanging ring), Z up, the front to -Y; markers __ref / __up / __fwd (Util/MarkerFrame).
Meshes, each one MeshPart in the game:
  latarnia_kuta   steel, brass, wax: SurfaceAppearance (colour, normal, metalness + roughness)
  latarnia_szyby  the panes (Glass)
  latarnia_zar    the light on the inner side of the panes (Neon), faces turned inwards: always seen through the pane
                  in front, never in front of the flame
  latarnia_blask  (v2+) the same light, brighter, round the flame: three tones from the frame to the flame
  plomien_glow    the flame (Neon; "glow" = dims with the beat)
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector

HEIGHT, LIMIT_TRIS, ATLAS = 1.1, 1200, 512
FLAME, BLAZE, EMBER, PANE = "#FFE2A0", "#F2A04A", "#D2742A", "#FFB35C"
STEEL, BRASS, WAX, SCRATCH = range(4)


def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


class Mesh:
    def __init__(self):
        self.v, self.f, self.m, self.s = [], [], [], []

    def add(self, verts, faces, mat=0, smooth=False):
        n = len(self.v)
        self.v += [Vector(p) for p in verts]
        self.f += [tuple(n + i for i in f) for f in faces]
        self.m += [mat] * len(faces)
        self.s += [smooth] * len(faces)
        return range(n, len(self.v))

    def loft(self, rings, mat=0, caps=(False, False), smooth=False):
        """Rings of equal length, bottom to top, counterclockwise from above."""
        k = len(rings[0])
        faces = [(r * k + i, r * k + (i + 1) % k, (r + 1) * k + (i + 1) % k, (r + 1) * k + i)
                 for r in range(len(rings) - 1) for i in range(k)]
        if caps[0]:
            faces.append(tuple(range(k - 1, -1, -1)))
        if caps[1]:
            faces.append(tuple(range((len(rings) - 1) * k, len(rings) * k)))
        return self.add([p for r in rings for p in r], faces, mat, smooth)

    def bar(self, a, b, w, h, mat=0, up=(0, 0, 1), caps=True):
        a, b = Vector(a), Vector(b)
        d = (b - a).normalized()
        side = d.cross(Vector(up)).normalized()
        top = side.cross(d)
        ring = lambda p: [p + side * sx * w / 2 + top * sy * h / 2 for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        # the ring turns counterclockwise seen from the bar's end b looking back
        rs = [ring(a), ring(b)]
        k = self.loft(rs, mat, (caps, caps))
        self.fix(k, (a + b) / 2)

    def fix(self, idx, centre):
        """Turns a convex piece's faces outwards."""
        idx = set(idx)
        for i, f in enumerate(self.f):
            if f[0] in idx:
                p = [self.v[j] for j in f]
                n = sum(((p[j] - p[0]).cross(p[j + 1] - p[0]) for j in range(1, len(p) - 1)), Vector())
                if n.dot(sum(p, Vector()) / len(p) - centre) < 0:
                    self.f[i] = f[::-1]

    def torus(self, m, rx, rz, r, seg, sides, mat, gap=0.0):
        """A ring in the local XZ plane (rx, rz its half axes); `gap` (share of the turn) leaves it broken at the bottom."""
        vs, fs = [], []
        n = seg + (1 if gap else 0)
        for i in range(n):
            a = -math.pi / 2 + math.tau * (gap / 2 + (1 - gap) * i / seg)
            c, s = math.cos(a), math.sin(a)
            for j in range(sides):
                b = math.tau * j / sides + 0.4
                vs.append(m @ Vector(((rx + r * math.cos(b)) * c, r * math.sin(b), (rz + r * math.cos(b)) * s)))
        for i in range(seg):
            i2 = (i + 1) % n
            for j in range(sides):
                j2 = (j + 1) % sides
                fs.append((i * sides + j, i * sides + j2, i2 * sides + j2, i2 * sides + j))
        if gap:
            fs += [tuple(range(sides)), tuple(range((n - 1) * sides, n * sides))[::-1]]
        self.add(vs, fs, mat, True)

    def rivet(self, p, n, r, mat):
        p, n = Vector(p), Vector(n).normalized()
        u = n.orthogonal().normalized()
        w = n.cross(u)
        ring = [p + (u * math.cos(a) + w * math.sin(a)) * r for a in (0, math.tau / 4, math.tau / 2, math.tau * .75)]
        self.add([*ring, p + n * r * 0.8], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)], mat, True)


def square(h, z, dx=0.0, dy=0.0, turn=0.0, cut=0.0):
    """A square ring of half side h; `cut` chamfers the corners (8 points)."""
    pts = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    if cut:
        c = cut / h
        pts = [(-1 + c, -1), (1 - c, -1), (1, -1 + c), (1, 1 - c), (1 - c, 1), (-1 + c, 1), (-1, 1 - c), (-1, -1 + c)]
    m = Matrix.Rotation(turn, 2)
    return [Vector((*(m @ Vector((x * h, y * h))), z)) + Vector((dx, dy, 0)) for x, y in pts]


def disc(r, z, n, dx=0.0, dy=0.0, a0=0.0):
    return [Vector((dx + r * math.cos(a0 + math.tau * i / n), dy + r * math.sin(a0 + math.tau * i / n), z))
            for i in range(n)]


def flame(z0, height, r, n=8):
    m = Mesh()
    prof = ((0.0, 0.35), (0.12, 0.82), (0.30, 1.0), (0.52, 0.72), (0.76, 0.32))
    rings = []
    for u, w in prof:
        lean = 0.035 * math.sin(u * 4.2)
        rings.append([Vector((p.x + lean, p.y - lean * 0.6, p.z)) for p in disc(r * w, z0 + u * height, n, a0=u * 0.9)])
    k = m.loft(rings, 0, (True, False), True)
    base = len(m.v) - n
    m.add([(0.03, 0.01, z0 + height)], [])
    m.f += [(base + i, base + (i + 1) % n, len(m.v) - 1) for i in range(n)]
    m.m += [0] * n
    m.s += [True] * n
    return m


def soft_flame(z0, height, r, n=12):
    """v5: a slim smooth tongue whose tip bends over; it leans to the diagonal, so all four sides see the bend."""
    m = Mesh()
    prof = ((0.0, 0.46), (0.05, 0.74), (0.13, 0.93), (0.24, 1.0), (0.37, 0.93), (0.52, 0.71), (0.68, 0.44), (0.84, 0.2))
    bend = lambda u: -0.022 * math.sin(u * math.pi * 0.95) + 0.062 * max(0.0, u - 0.42) ** 1.5 / 0.58 ** 1.5
    rings = [disc(r * w, z0 + u * height, n, bend(u), -bend(u)) for u, w in prof]
    m.loft(rings, 0, (True, False), True)
    base = len(m.v) - n
    m.add([(bend(1), -bend(1), z0 + height)], [])
    m.f += [(base + i, base + (i + 1) % n, len(m.v) - 1) for i in range(n)]
    m.m += [0] * n
    m.s += [True] * n
    return m


def side(i):
    """The turn that takes the front (-Y) side to side i (0 front, 1 right hand of the picture, 2 back, 3)."""
    return Matrix.Rotation(i * math.pi / 2, 4, "Z")


def pane(outline, m, broken=None, seed=1):
    """(pane mesh pieces) one pane from its outline (front side, counterclockwise from outside); `broken` = the point it
    was hit at: shards with gaps between them, one of them gone."""
    if broken is None:
        return [[m @ Vector(p) for p in outline]]
    rnd = random.Random(seed)
    hit = Vector(broken)
    rim = []
    for i, p in enumerate(outline):  # one more point on every long edge
        q = outline[(i + 1) % len(outline)]
        rim.append(Vector(p))
        if (Vector(q) - Vector(p)).length > 0.2:
            rim.append(Vector(p).lerp(Vector(q), rnd.uniform(0.35, 0.62)))
    out = []
    for i, p in enumerate(rim):
        if i == 1:
            continue  # the shard that fell out
        q = rim[(i + 1) % len(rim)]
        near = hit.lerp(p, 0.10), hit.lerp(q, 0.10)
        tri = [near[0], p, q, near[1]]
        c = sum(tri, Vector()) / 4
        out.append([m @ (c + (v - c) * 0.95) for v in tri])
    return out


def chain(k, top, links, lx, lz, r, sway, mat=STEEL, broken=True, seg=8, sides=3):
    """Links hanging from `top`, every other one turned; the last one torn open."""
    p, tilt = Vector(top), 0.0
    for i in range(links):
        last = broken and i == links - 1
        tilt += sway * (1 + 0.5 * i)
        m = (Matrix.Translation(p) @ Matrix.Rotation(tilt, 4, "Y") @ Matrix.Rotation(i * math.pi / 2 + 0.5, 4, "Z")
             @ Matrix.Translation((0, 0, -lz)))
        k.torus(m, lx * (1.25 if last else 1), lz, r, seg, sides, mat, 0.2 if last else 0)
        p = m @ Vector((0, 0, -lz + 2.0 * r))


def shell(k, m, r, mat):
    """The pilgrim's scallop: a ribbed fan standing out of a plate."""
    n = 6
    vs = [m @ Vector((0, -0.006, -r * 0.75))]
    for i in range(n + 1):
        a = math.radians(-20 + 220 * i / n)
        vs.append(m @ Vector((r * math.cos(a), -0.028 if i % 2 else -0.008, r * 0.95 * math.sin(a))))
    k.add(vs, [(0, i + 1, i + 2) for i in range(n)], mat)


def candle(k, z, r, h):
    k.loft([disc(r * 1.9, z, 8), disc(r * 2.1, z + 0.03, 8)], BRASS, (False, True), True)
    rings = [disc(r * 1.1, z + 0.03, 8), disc(r, z + 0.03 + h, 8)]
    for i, p in enumerate(rings[1]):
        p.z += (0.018, -0.012, 0.01, -0.03, 0.0, 0.02, -0.02, 0.012)[i]
    k.loft(rings, WAX, (False, True), True)


def cage_a():
    """v1a: the pilgrim's cage. A stout square cage wider at the foot, barred panes leaning up to the camera, a steep
    pyramid roof with a chimney; the torn chain under the middle."""
    k, panes, ember = Mesh(), [], Mesh()
    zb, zt, hb, ht = -0.86, -0.42, 0.315, 0.225
    k.torus(Matrix.Translation((0, 0, -0.065)), 0.062, 0.062, 0.013, 10, 4, BRASS)
    k.loft([disc(0.055, -0.21, 6), disc(0.055, -0.15, 6)], STEEL)
    k.loft([disc(0.10, -0.165, 8), disc(0.03, -0.12, 8)], BRASS, (True, True), True)
    d = 0.02
    k.loft([square(0.285, zt - 0.005), square(0.295, zt + 0.02), square(0.155, -0.30, d), square(0.06, -0.19, d)],
           STEEL, (True, True))
    k.loft([square(0.335, -0.93, cut=.05), square(0.365, -0.90, cut=.05), square(0.35, zb, cut=.05)], STEEL, (True, True))
    for i in range(4):
        m = side(i)
        c0, c1 = m @ Vector((-hb, -hb, zb)), m @ Vector((-ht, -ht, zt))
        k.bar(c0, c1, 0.055, 0.055, STEEL, up=m @ Vector((0, 1, 0)), caps=False)
        y = lambda z: -(hb + (ht - hb) * (z - zb) / (zt - zb))
        k.bar(m @ Vector((-hb, -hb, zb + 0.015)), m @ Vector((hb, -hb, zb + 0.015)), 0.04, 0.035, BRASS, caps=False)
        zm = zb + 0.22
        k.bar(m @ Vector((y(zm), y(zm) - .012, zm)), m @ Vector((-y(zm), y(zm) - .012, zm)), 0.018, 0.018, STEEL, caps=False)
        k.bar(m @ Vector((0, y(zb) - .012, zb)), m @ Vector((0, y(zt) - .012, zt)), 0.018, 0.018, STEEL,
              up=m @ Vector((0, 1, 0)), caps=False)
        out = [(-hb + .02, -hb, zb), (hb - .02, -hb, zb), (ht - .02, -ht, zt), (-ht + .02, -ht, zt)]
        panes += pane(out, m, (0.09, -(hb + ht) / 2, -0.62) if i == 2 else None)
        ember.add([m @ (Vector(p) + Vector((0, 0.03, 0))) for p in out], [(3, 2, 1, 0)])
        for sx in (-1, 1):
            k.rivet(m @ Vector((sx * 0.27, -0.36, -0.88)), m @ Vector((0, -1, 0)), 0.018, BRASS)
    ember.loft([square(0.28, zb + 0.002), square(0.27, zb + 0.004)], 0, (False, True))
    candle(k, zb, 0.05, 0.07)
    chain(k, (0, 0, -0.92), 3, 0.024, 0.036, 0.009, 0.09)
    return k, panes, ember, flame(zb + 0.12, 0.27, 0.085), Mesh()


def chapel_b(p):
    """v1b, v2: the wayside chapel. Four gables, a pointed window in each: the light climbs into the gable, where the
    camera from above still sees it; corner buttresses with brass, a smoke hood on the crossing."""
    k, panes, ember, blaze = Mesh(), [], Mesh(), Mesh()
    wide = p.get("wide")
    b, w = p["body"], p["win"]
    zb, ze, zr = p["foot"], p["eave"], p["ridge"]
    lip, half = p["lip"], b + p["lip"]
    top = p["ring"]
    k.torus(Matrix.Translation((0, 0, -top)) @ Matrix.Rotation(0.6, 4, "Z"), top - 0.012, top - 0.012, 0.013, 10, 4, BRASS)
    zc = -2 * top + 0.012  # under the ring
    # the smoke hood: neck and hat
    n = p.get("hood", 8)
    k.loft([disc(0.062, zr - 0.035, n - 2), disc(0.05, zc - 0.045, n - 2, dx=0.004)], STEEL, (False, False), True)
    k.loft([disc(0.095, zc - 0.05, n), disc(0.088, zc - 0.032, n), disc(0.022, zc + 0.004, n)], BRASS, (True, True), True)
    # the roof: eight planes over two crossing ridges, the ridge ends a little risen, one corner knocked in
    eh = half * p["eave_out"]
    corner = [Vector((sx * eh, sy * eh, ze)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    corner[p["dent"]] = corner[p["dent"]] * 0.95 + Vector((0, 0, 0.0))
    corner[p["dent"]].z = ze + 0.028
    ends = [Vector((0, -half, zr)), Vector((half, 0, zr)), Vector((0, half, zr)), Vector((-half, 0, zr))]
    ends = [e + Vector((0, 0, 0.012)) for e in ends]
    mid = Vector((0, 0, zr - 0.004))
    th = Vector((0, 0, -p["thick"]))
    vs = [mid] + [q for i in range(4) for q in (corner[i], ends[i])]
    vs += [v + th for v in vs]
    fs = []
    for i in range(8):
        a, c = 1 + i, 1 + (i + 1) % 8
        fs += [(0, a, c), (9, c + 9, a + 9), (a, a + 9, c + 9, c)]
    k.add(vs, fs, STEEL)
    # brass along the ridges
    for i in range(4):
        e = ends[i]
        k.bar(e * 1.0 + Vector((0, 0, 0.004)) + e.normalized() * 0.0, Vector((e.x * 0.2, e.y * 0.2, zr + 0.002)), 0.03, 0.022, STEEL if p.get("dark") else BRASS)
        if wide:  # a brass knob on every gable
            c, g = e * 1.02 + Vector((0, 0, 0.012)), 0.026
            t0, t1 = Vector((0, 0, g * 1.5)), Vector((0, 0, -g))
            ring = [c + Vector((x * g, y_ * g, 0)) for x, y_ in ((1, 0), (0, 1), (-1, 0), (0, -1))]
            k.add([*ring, c + t0, c + t1], [(j, (j + 1) % 4, 4) for j in range(4)] + [((j + 1) % 4, j, 5) for j in range(4)],
                  BRASS, True)
    # the foot: a chamfered plinth over a smaller pan
    k.loft([square(b * 0.62, zb - 0.115), square(b * 0.98, zb - 0.075), square(b + 0.045, zb - 0.06), square(b + 0.045, zb - 0.012),
            square(b + 0.012, zb)], STEEL, (True, True))
    slope = (zr - ze) / half
    apex = zr - p["thick"] - 0.03
    y = -b
    if wide:  # the window fills the gable: its slopes run under the roof's
        p = dict(p, spring=zr - p["thick"] - 0.058 - slope * w)
        apex = zr - p["thick"] - 0.058
    for i in range(4):
        m = side(i)
        q = lambda x, yy, z: m @ Vector((x, yy, z))
        # corner buttress and its brass shoe
        k.loft([[q(-b - .03 + dx, -b - .03 + dy, z) for dx, dy in ((0, .02), (.02, 0), (.075, 0), (.075, .075), (0, .075))]
                for z in (zb - 0.01, ze + 0.02)], STEEL)
        k.loft([[q(-b - .042 + dx, -b - .042 + dy, z) for dx, dy in ((0, .022), (.022, 0), (.095, 0), (.095, .095), (0, .095))]
                for z in (zb - 0.02, zb + 0.05)], BRASS, (False, True))
        # sill, and the gable's two rafters over the pointed window
        k.bar(q(-b, y - .004, zb + p.get("sill", .012)), q(b, y - .004, zb + p.get("sill", .012)), 0.035, 0.028, STEEL, caps=False)
        for sx in (-1, 1):
            if wide:
                k.bar(q(sx * (b + .02), y - .004, apex + .032 - slope * (b + .02)), q(0, y - .004, apex + .032), 0.05, 0.05,
                      STEEL, caps=False)
            else:
                k.bar(q(sx * (w + .022), y - .002, p["spring"] - 0.01), q(0, y - .002, apex + 0.012), 0.03, 0.045, STEEL,
                      up=m @ Vector((0, 0, 1)), caps=False)
            k.rivet(q(sx * (w + .02), y - (.028 if wide else .025), p["spring"] + .012), m @ Vector((0, -1, 0)),
                    0.018 if wide else 0.014, BRASS)
        if p.get("dark"):  # a boss where the rafters meet
            k.rivet(q(0, y - .022, apex + .034), m @ Vector((0, -1, 0)), 0.036, BRASS)
        # the pane and the light on its inner side
        out = [(-w, y, zb + .02), (w, y, zb + .02), (w, y, p["spring"]), (0, y, apex), (-w, y, p["spring"])]
        panes += pane(out, m, (-0.05, y, (zb + p["spring"]) / 2 + .05) if i == p["crack"] else None, p["seed"])
        ember.add([m @ (Vector(v) + Vector((0, 0.035, 0))) for v in out], [(4, 3, 2, 1, 0)])
        if wide:
            mid_z = zb + 0.24
            n_, zm, h_ = 13, zb + 0.23, 0.2
            tear = [(math.sin(a), -math.cos(a)) for a in (math.tau * j / n_ for j in range(n_))]
            if p.get("halo"):  # v5: a smooth drop of light, 24 sides
                hw, z0_, hh = p["halo"]
                drop = []
                for j in range(24):
                    a = math.tau * j / 24
                    up = (1 - math.cos(a)) / 2
                    drop.append((hw * math.sin(a) * (1.08 - .42 * up ** 1.6), zb + z0_ + hh * up))
                blaze.add([q(x, y + .045, z) for x, z in drop], [tuple(range(23, -1, -1))])
            elif p.get("dark"):  # a glow drawn out upwards, like the flame it is of
                blaze.add([q(x * w * (.8 - .12 * max(0, z)), y + .045, zm + z * h_ * (1.32 if z > 0 else .95)) for x, z in tear],
                          [tuple(range(n_ - 1, -1, -1))])
            else:
                blaze.add([q(x * w, y + .045, z) for x, z in ((.0, zb + .03), (.5, zb + .06), (.72, mid_z - .05), (.62, mid_z + .1),
                                                         (.0, apex - .09), (-.62, mid_z + .1), (-.72, mid_z - .05), (-.5, zb + .06))],
                          [tuple(range(7, -1, -1))])
        # one upright bar (v2+: only in the gable, clear of the flame) and one crossbar, forged thin
        t = p["bars"]
        k.bar(q(0, y - .012, p["spring"] if wide else zb), q(0, y - .012, apex), t, t, STEEL, up=m @ Vector((0, 1, 0)), caps=False)
        k.bar(q(-w - .02, y - .012, p["spring"]), q(w + .02, y - .012, p["spring"]), t, t, STEEL, caps=False)
        if wide and i == p["crack"]:  # pale edges of the crack, running from where it was hit
            hit = Vector((-0.05, y - .004, (zb + p["spring"]) / 2 + .05))
            for kink, (x, z) in ((.3, (-w, zb + .1)), (-.2, (-w * .55, p["spring"] + .04)), (.15, (.05, apex - .13)),
                                 (-.12, (w * .9, zb + .13))):
                e, u = Vector((x, y - .004, z)), .0035
                d = e - hit
                n = Vector((-d.z, 0, d.x))
                bend = hit + d * .45 + n * kink * .3
                n = n.normalized() * u
                k.add([m @ (hit + n), m @ (hit - n), m @ (bend - n * .8), m @ (bend + n * .8), m @ e],
                      [(0, 1, 2, 3), (3, 2, 4)], SCRATCH)
        # scratches on the glass: slivers a hair in front of it
        rnd = random.Random(p["seed"] + 7 * i)
        for _ in range(p["scratches"]):
            x0, z0 = rnd.uniform(-w * .8, w * .5), rnd.uniform(zb + .06, p["spring"] - .04)
            a, ln = rnd.uniform(0.5, 1.1), rnd.uniform(.06, .13)
            dx, dz = math.cos(a) * ln, math.sin(a) * ln
            if p.get("halo"):  # v5: longer and broader, a lens instead of a sliver
                dx, dz, t_ = dx * 1.15, dz * 1.15, .0046
                nx, nz = -math.sin(a) * t_, math.cos(a) * t_
                k.add([q(x0, y - .004, z0), q(x0 + dx * .4 - nx, y - .004, z0 + dz * .4 - nz), q(x0 + dx, y - .004, z0 + dz),
                       q(x0 + dx * .4 + nx, y - .004, z0 + dz * .4 + nz)], [(0, 1, 2, 3)], SCRATCH)
                continue
            k.add([q(x0, y - .004, z0), q(x0 + dx * .5 + .006, y - .004, z0 + dz * .5 - .004), q(x0 + dx, y - .004, z0 + dz)],
                  [(0, 1, 2)], SCRATCH)
    ember.loft([square(b - .05, zb + .004), square(b - .06, zb + .006)], 0, (False, True))
    candle(k, zb, 0.042, 0.06)
    if p["shell"]:
        shell(k, Matrix.Translation((0, -b - 0.045, zb - 0.036)), p["shell"], BRASS)
        shell(k, side(2) @ Matrix.Translation((0, -b - 0.045, zb - 0.036)), p["shell"], BRASS)
    chain(k, p["chain_at"], p["links"], p["link"][0], p["link"][1], p["link"][2], p["sway"], seg=p["seg"],
          sides=p.get("sides", 3))
    if p.get("halo"):
        return k, panes, ember, soft_flame(zb + 0.097, *p["flame"]), blaze
    return k, panes, ember, flame(zb + 0.105, p["flame"][0], p["flame"][1], p.get("tongue", 8)), blaze


B = dict(body=0.255, win=0.185, foot=-0.845, eave=-0.5, spring=-0.56, ridge=-0.225, lip=0.045, eave_out=1.0, ring=0.065,
         thick=0.03, bars=0.014, dent=1, crack=2, seed=3, scratches=3, shell=0.045, chain_at=(0, 0, -0.93), links=3,
         link=(0.026, 0.04, 0.009), sway=0.09, seg=8, flame=(0.3, 0.085))
V2 = dict(B, wide=True, body=0.285, lip=0.032, win=0.232, foot=-0.835, eave=-0.52, ridge=-0.205, ring=0.056, seed=5, scratches=2,
          bars=0.013, link=(0.031, 0.047, 0.0115), chain_at=(0, 0, -0.925), shell=0.055, flame=(0.36, 0.09), sill=0.004,
          hood=10, tongue=9)
V3 = dict(V2, dark=True, scratches=3)
# v4: more window, less roof for the camera above: steeper gables, a lower foot, no eaves to speak of
V4 = dict(V3, body=0.302, lip=0.02, win=0.25, foot=-0.872, eave=-0.515, ridge=-0.178, ring=0.05, links=3, link=(0.028, 0.041, 0.0105),
          chain_at=(0, 0, -0.962), flame=(0.4, 0.1))
# v5: the roof 14% lower and the panes taller by as much, a smooth slim flame in a smaller smooth glow, a stouter chain
V5 = dict(V4, eave=-0.468, flame=(0.375, 0.08), halo=(0.150, 0.05, 0.445), link=(0.031, 0.043, 0.0132), scratches=4,
          chain_at=(0, 0, -0.960))
VARIANTS = {"v5": lambda: chapel_b(V5), "v4": lambda: chapel_b(V4), "v3": lambda: chapel_b(V3), "v2": lambda: chapel_b(V2), "v1a": cage_a, "v1b": lambda: chapel_b(B)}


# ---------------------------------------------------------------------------------------------------------------- bake

def paint(kind):
    """The painted metal: hammered base, worn bright edges, dirt in the corners, soot towards the smoke hood."""
    m = bpy.data.materials.new(f"src{kind}")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new

    def math_(op, a, b=None, c=None, clamp=True):
        n = N("ShaderNodeMath")
        n.operation, n.use_clamp = op, clamp
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    def mix(f, a, b):
        n = N("ShaderNodeMix")
        n.data_type = "RGBA"
        for s, v in ((n.inputs[0], f), (n.inputs[6], a), (n.inputs[7], b)):
            if isinstance(v, (int, float)):
                s.default_value = v
            elif isinstance(v, tuple):
                s.default_value = (*v, 1)
            else:
                L(v, s)
        return n.outputs[2]

    def noise(scale, detail=3.0):
        n = N("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        L(tc.outputs["Object"], n.inputs["Vector"])
        return n.outputs["Fac"]

    def ramp(v, lo, hi):
        n = N("ShaderNodeMapRange")
        n.inputs["From Min"].default_value, n.inputs["From Max"].default_value = lo, hi
        L(v, n.inputs["Value"])
        return n.outputs["Result"]

    tc, geo = N("ShaderNodeTexCoord"), N("ShaderNodeNewGeometry")
    sep = N("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sep.inputs[0])
    bev = N("ShaderNodeBevel")
    bev.samples, bev.inputs["Radius"].default_value = 8, 0.011
    dot = N("ShaderNodeVectorMath")
    dot.operation = "DOT_PRODUCT"
    L(bev.outputs[0], dot.inputs[0])
    L(geo.outputs["True Normal" if kind != BRASS else "Normal"], dot.inputs[1])
    edge = ramp(dot.outputs["Value"], 0.995, 0.86)
    ao = N("ShaderNodeAmbientOcclusion")
    ao.samples, ao.inputs["Distance"].default_value = 16, 0.09
    dirt = ramp(ao.outputs["AO"], 0.85, 0.35)
    big, fine = noise(5.0), noise(26.0)
    worn = math_("MULTIPLY", edge, ramp(fine, 0.36, 0.56))
    # soot: round the smoke hood, and in a tongue over the peak of each window
    ax, ay = math_("ABSOLUTE", sep.outputs["X"], clamp=False), math_("ABSOLUTE", sep.outputs["Y"], clamp=False)
    near, far = math_("MINIMUM", ax, ay, clamp=False), math_("MAXIMUM", ax, ay, clamp=False)
    hyp = math_("SQRT", math_("ADD", math_("MULTIPLY", ax, ax), math_("MULTIPLY", ay, ay)))
    hood = math_("MULTIPLY", ramp(math_("ADD", hyp, math_("MULTIPLY", big, 0.12)), 0.27, 0.12), ramp(sep.outputs["Z"], -0.36, -0.24))
    peak = math_("MULTIPLY", ramp(math_("ADD", near, math_("MULTIPLY", big, 0.08)), 0.125, 0.055), ramp(far, 0.2, 0.26))
    peak = math_("MULTIPLY", peak, ramp(sep.outputs["Z"], -0.34, -0.25))
    soot = math_("MAXIMUM", hood, math_("MULTIPLY", peak, 0.85))
    rough = 0.5
    if kind == STEEL:
        col = mix(ramp(big, 0.3, 0.7), lin("#33383E"), lin("#565D66"))
        roof = mix(ramp(big, 0.3, 0.7), lin("#3D434B"), lin("#5F6771"))  # the roof a tone lighter, clear of a night sky
        col = mix(ramp(sep.outputs["Z"], -0.52, -0.44), col, roof)
        col = mix(math_("MULTIPLY", ramp(fine, 0.56, 0.7), 0.55), col, lin("#5E4632"))  # old dry rust, brown
        col = mix(dirt, col, lin("#17171A"))
        col = mix(math_("MULTIPLY", soot, 0.9), col, lin("#121110"))
        col = mix(math_("MULTIPLY", worn, 0.9), col, lin("#9AA3AD"))
        metal = 0.75
        rough = math_("ADD", math_("MULTIPLY", worn, -0.25), 0.62)
    elif kind == BRASS:
        col = mix(ramp(big, 0.3, 0.7), lin("#8C6A34"), lin("#C49A54"))
        col = mix(dirt, col, lin("#3E2F1A"))
        col = mix(math_("MULTIPLY", soot, 0.75), col, lin("#2A2118"))
        col = mix(worn, col, lin("#EBCB8A"))
        metal, rough = 0.8, math_("ADD", math_("MULTIPLY", worn, -0.2), 0.45)
    elif kind == WAX:
        col, metal, rough = mix(ramp(sep.outputs["Z"], -0.82, -0.74), lin("#C98A48"), lin("#FFE2A6")), 0.0, 0.6
    else:
        col, metal, rough = lin("#FFE3B4"), 0.0, 0.5
    if kind in (STEEL, BRASS):
        # the flame's light on the inner sides of the cage
        rad = N("ShaderNodeVectorMath")
        rad.operation = "NORMALIZE"
        cmb = N("ShaderNodeCombineXYZ")
        L(math_("MULTIPLY", sep.outputs["X"], -1.0, clamp=False), cmb.inputs[0])
        L(math_("MULTIPLY", sep.outputs["Y"], -1.0, clamp=False), cmb.inputs[1])
        L(cmb.outputs[0], rad.inputs[0])
        inn = N("ShaderNodeVectorMath")
        inn.operation = "DOT_PRODUCT"
        L(rad.outputs[0], inn.inputs[0])
        L(geo.outputs["True Normal"], inn.inputs[1])
        band = math_("MULTIPLY", ramp(sep.outputs["Z"], -0.9, -0.84), ramp(sep.outputs["Z"], -0.28, -0.4))
        col = mix(math_("MULTIPLY", math_("MULTIPLY", ramp(inn.outputs["Value"], 0.25, 0.7), band), 0.75), col, lin("#D07A2C"))
    bump = N("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = (0.35, 0.02) if kind < WAX else (0.1, 0.01)
    L(noise(17.0, 2.0), bump.inputs["Height"])
    L(bev.outputs[0], bump.inputs["Normal"])
    bsdf, out, em = N("ShaderNodeBsdfPrincipled"), N("ShaderNodeOutputMaterial"), N("ShaderNodeEmission")
    L(bump.outputs[0], bsdf.inputs["Normal"])
    chan = {"color": col, "metal": metal, "rough": rough}

    def show(which):
        if which == "normal":
            L(bsdf.outputs[0], out.inputs[0])
            return
        v = chan[which]
        for ln in list(em.inputs[0].links):
            nt.links.remove(ln)
        if isinstance(v, float):
            em.inputs[0].default_value = (v, v, v, 1)
        elif isinstance(v, tuple):
            em.inputs[0].default_value = (*v, 1)
        else:
            L(v, em.inputs[0])
        L(em.outputs[0], out.inputs[0])

    target = N("ShaderNodeTexImage")
    nt.nodes.active = target
    return m, show, target


def bake(ob, out, ver):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.threads_mode, sc.render.threads = "FIXED", 1
    sc.cycles.samples = 32
    kinds = [paint(i) for i in range(4)]
    for i, (m, _, _) in enumerate(kinds):
        ob.data.materials[i] = m
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0.006, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.uv.pack_islands(margin=0.006, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    maps = {}
    for which in ("color", "normal", "metal", "rough"):
        im = bpy.data.images.new(f"{ver}_{which}", ATLAS, ATLAS, float_buffer=False)
        im.colorspace_settings.name = "sRGB" if which == "color" else "Non-Color"
        for _, show, target in kinds:
            show(which)
            target.image = im
        bpy.ops.object.bake(type="NORMAL" if which == "normal" else "EMIT", margin=4)
        maps[which] = im
    px = {n: list(maps[n].pixels) for n in ("metal", "rough")}
    mr = bpy.data.images.new(f"{ver}_mr", ATLAS, ATLAS)
    mr.colorspace_settings.name = "Non-Color"
    flat = [0.0] * len(px["metal"])
    flat[1::4], flat[2::4], flat[3::4] = px["rough"][0::4], px["metal"][0::4], [1.0] * (ATLAS * ATLAS)
    mr.pixels = flat
    maps["mr"] = mr
    for n, f in (("color", "atlas"), ("normal", "normal"), ("mr", "mr"), ("metal", "metal"), ("rough", "rough")):
        maps[n].filepath_raw, maps[n].file_format = os.path.join(out, f"{ver}_{f}.png"), "PNG"
        maps[n].save()
    m = bpy.data.materials.new("Latarnia_Metal")
    m.use_nodes = True
    m.use_backface_culling = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tex = {}
    for n in ("color", "normal", "mr"):
        tex[n] = nt.nodes.new("ShaderNodeTexImage")
        tex[n].image = maps[n]
    sp, nm = nt.nodes.new("ShaderNodeSeparateColor"), nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tex["color"].outputs[0], b.inputs["Base Color"])
    nt.links.new(tex["mr"].outputs[0], sp.inputs[0])
    nt.links.new(sp.outputs[1], b.inputs["Roughness"])
    nt.links.new(sp.outputs[2], b.inputs["Metallic"])
    nt.links.new(tex["normal"].outputs[0], nm.inputs["Color"])
    nt.links.new(nm.outputs[0], b.inputs["Normal"])
    ob.data.materials.clear()
    ob.data.materials.append(m)
    for p in ob.data.polygons:
        p.material_index = 0


def simple(name, color, emission=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin(color), 1)
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Roughness"].default_value = 0.2
    if emission:
        b.inputs["Emission Color"].default_value = (*lin(color), 1)
        b.inputs["Emission Strength"].default_value = emission
    return m


def make(name, mesh, mats=()):
    me = bpy.data.meshes.new(name)
    me.from_pydata(mesh.v, [], mesh.f)
    for m in mats:
        me.materials.append(m)
    for p, mi, s in zip(me.polygons, mesh.m, mesh.s):
        p.material_index, p.use_smooth = (mi if len(mats) != 1 else 0), s
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def main():
    opt = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    ver, out = opt["--variant"], opt["--out"]
    os.makedirs(out, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kuta, panes, ember, fire, blaze = VARIANTS[ver]()
    glass = Mesh()
    for poly in panes:
        glass.add(poly, [tuple(range(len(poly)))])
    lows = [v.z for v in kuta.v]
    scale = HEIGHT / (max(lows) - min(lows))
    shift = max(lows)
    for mesh in (kuta, glass, ember, fire, blaze):
        mesh.v = [Vector((v.x, v.y, v.z - shift)) * scale for v in mesh.v]
    slots = [bpy.data.materials.new(f"s{i}") for i in range(4)]
    obs = [make("latarnia_kuta", kuta, slots),
           make("latarnia_szyby", glass, [simple("Latarnia_Szklo", PANE, 0, 0.45)]),
           make("latarnia_zar", ember, [simple("Latarnia_Zar", EMBER, 1.0)]),
           make("plomien_glow", fire, [simple("Latarnia_Plomien", FLAME, 1.0)])]
    if blaze.f:
        obs.append(make("latarnia_blask", blaze, [simple("Latarnia_Blask", BLAZE, 1.0)]))
    bake(obs[0], out, ver)
    for suffix, at in (("__ref", (0, 0, 0)), ("__up", (0, 0, 2)), ("__fwd", (0, -2, 0))):
        s = 0.5
        me = Mesh()
        me.add([(x * s, y * s, z * s) for z in (-1, 1) for y in (-1, 1) for x in (-1, 1)],
               [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
        ob = make("light_latarnia" + suffix, me)
        ob.location = at
    glb = os.path.join(out, f"{ver}_swiatlo_latarnia.glb")
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", export_yup=True, export_image_format="AUTO")
    pts = [v.co for o in obs for v in o.data.vertices]
    size = [round(max(p[i] for p in pts) - min(p[i] for p in pts), 3) for i in range(3)]
    fv = [v.co for v in obs[3].data.vertices]
    count = {o.name: tris(o) for o in obs}
    rep = {"wersja": ver, "trojkaty": count, "trojkaty_razem": sum(count.values()), "limit_trojkaty": LIMIT_TRIS,
           "wymiary_szer_gl_wys": size, "limit_wys": HEIGHT, "atlas": ATLAS, "mapy": ["color", "normal", "metal", "rough"],
           "srodek_plomienia_pod_hakiem": [round(sum(p[i] for p in fv) / len(fv), 3) for i in range(3)],
           "glb_kB": round(os.path.getsize(glb) / 1024)}
    json.dump(rep, open(os.path.join(out, f"{ver}_pomiary.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(rep, ensure_ascii=False))


if __name__ == "__main__":
    main()
