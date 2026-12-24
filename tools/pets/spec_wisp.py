"""The wisp (pet_wraith, worn by the cosmetic pet_wisp, flies; postac.pet_duszek, owner 2026-12-24: serious fantasy, not a mascot), 1.7 studs in the game
on the bones of the first wisp (the same names, Logic/PetMotion's `wraith` moves it). A soul caught in crystal: a hooded
cloak with nobody in it, two points of light in the dark of the hood; where a heart would be a bright shard hangs on
silver chains in the parted cloak and lights its lining. v3: its other end, larger, hangs out of the back under an amber
ribbon, the brightest thing on it for the one who walks behind. v4: long creases gathered from the hood's trim to its
peak on a clean cone, the largest splinter goes round low and never crosses the hood. Three uneven splinters in silver claws go round it on the Mote bones.

Nothing is transparent and nothing glows by itself: the light is painted, falling off from the
heart and from the eyes; the game adds its one light behind the heart's rear end (Data/PetRigs `glowAt`).

The dark inside is the skin of a distance field; cloth (two sheets, outside and lining), crystals and silver are light
meshes of their own.

  python build.py wisp --out DIR            (WISP_VARIANT=a cloak in tatters | b rising out of its broken shell)"""

import math
import os

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import creature as cr
import petkit as pk
import sdf
import texel as tx
from quad import Quad, V, side

CLOTH, LINING, CRYSTAL, SILVER = (cr.PART_EXTRA + i for i in range(4))
NAMES = {0: 'wnetrze', 1: 'oczy', 2: 'powieki', CLOTH: 'plotno', LINING: 'podszewka', CRYSTAL: 'krysztaly', SILVER: 'srebro'}
HOOD, MANTLE, ROBE, SLEEVE, RIBBON, CORD = 1, 2, 3, 4, 5, 6  # `gid` of the cloth
HEART, SPINE, MOTE, GEM = 1, 2, 3, 4  # `gid` of the crystals
UP = V((0.0, 0.0, 1.0))
KEYS = ('t', 'x', 'gid', 'gu', 'gv', 'wid')


def unit(v):
    v = V(v, dtype=np.float64)
    return v / np.linalg.norm(v)


def ss(a, b, x):
    return float(tx.smooth(a, b, np.float64(x)))


class Wisp(Quad):
    ID = 'pet_wraith'
    VARIANT = 'a'
    BOX = ((-0.4, -0.4, 0.3), (0.4, 0.4, 1.62))
    VOXEL = 0.0125
    TRIS = 420
    SMOOTH = 4
    GAME = 1.5  # Data/PetRigs `scale`: modelled in the game's studs, exported smaller, as the first wisp was
    SCALE = 1 / GAME
    BODY_BONE = 'Body'
    DETAIL = {'Crown': 1.15}
    EYE_DETAIL = 2.6
    UV_MARGIN = 0.003
    AO_STEP = 0.04
    ROUGH = 0.8
    SHARP = {}
    ATTRS = KEYS + ('vao',)
    H = V((0.0, 0.0, 1.28))
    EYE_R = 0.1
    EYE_AT = (0.109, 0.232, -0.035)  # low and forward: seen under the brim from the camera above
    GAZE = (0.2, 1.0, 0.28)
    EYE_SINK = 0.02
    LID = 112.0
    # colours
    ICE = '#9ED8FF'  # the brief's
    PALE = '#DDF3FF'
    BLUE = '#4C8CC2'
    DEEP = '#23508A'
    NIGHT = '#101B3A'
    VOID = '#070B1A'
    HEART_AT = V((0.0, 0.235, 0.7))
    AXIS_AT = V((0.0, 0.0, 0.78))
    # the heart's rear end: its root in the back, its axis (down and out, so that a camera above and behind sees all of
    # its length), length, thickness
    REAR = (V((0.0, -0.17, 0.99)), unit((0.05, -0.6, -0.8)), 0.8, 0.15)
    # each splinter: its place, its axis, length, thickness
    # (the largest low, under the hood's edge from every side; the smallest high)
    MOTES = ((V((0.72, 0.72, 0.36)), V((0.25, 0.1, 1.0)), 0.44, 0.072), (V((-0.7, -0.66, 0.62)), V((-0.3, 0.1, 1.0)), 0.33, 0.062),
             (V((0.62, -0.76, 1.58)), V((0.3, -0.2, 1.0)), 0.25, 0.052))

    def __init__(self, variant=None):
        if variant:
            self.VARIANT = variant

    # ------------------------------------------------------------------------------------------------------ skeleton

    PEAK = [V((0, -0.24, 1.4)), V((0.03, -0.37, 1.49)), V((0.08, -0.47, 1.58)), V((0.2, -0.57, 1.6))]

    def head_point(self):
        return self.H

    def skeleton(self):
        B = cr.Bone
        pk_ = self.PEAK
        out = [B('PetRoot', None, (0, 0, 0), (0, 0.35, 0)), B('Body', 'PetRoot', (0, 0, 0.62), self.AXIS_AT),
               B('Crown', 'Body', (0, 0, 1.06), (0, 0, 1.4)),
               B('Flame1', 'Crown', pk_[0], pk_[1]), B('Flame2', 'Flame1', pk_[1], pk_[2]), B('Flame3', 'Flame2', pk_[2], pk_[3]),
               B('Tail1', 'Body', (0, -0.16, 0.7), (0, -0.32, 0.36)), B('Tail2', 'Tail1', (0, -0.32, 0.36), (0, -0.5, 0.02))]
        for s, t in ((-1, 'L'), (1, 'R')):
            out.append(B('Lick' + t, 'Body', (s * 0.2, 0.02, 0.68), (s * 0.38, 0.06, 0.14)))
        for s, t in ((-1, 'L'), (1, 'R')):
            out.append(B('Arm' + t, 'Body', (s * 0.24, 0.0, 0.99), (s * 0.41, 0.3, 0.65)))
        for s, t in ((-1, 'L'), (1, 'R')):
            c = self.eyeball(s)
            out.append(B('Lid' + t, 'Crown', c, c + unit(np.cross(self.gaze(s), UP)) * 0.08))
        for i, m in enumerate(self.MOTES):
            out.append(B(f'Mote{i + 1}', 'Body', self.AXIS_AT, m[0]))
        return out

    # ------------------------------------------------------------------------------------------------- the dark inside

    def shapes(self, F):
        E, RC = sdf.ellipsoid, sdf.round_cone
        F.add(E(self.H + V((0, -0.03, 0.0)), (0.215, 0.19, 0.235), tag='Crown'), k=0.05)
        F.add(RC((0, -0.03, 1.1), (0, -0.04, 0.96), 0.1, 0.12, tag='Body'), k=0.06)
        F.add(RC((0, -0.04, 0.95), (0, -0.06, 0.74), 0.12, 0.03, tag='Body'), k=0.05)
        self.sample = tx.sdf_sampler(F)

    # ------------------------------------------------------------------------------------------------------- meshes

    def put(self, part, bone, vs, fs, out=None, sharp=None, w=None, **at):
        """A mesh of its own. `w`: a {bone: weight} for every vertex, else rigid on `bone`. `sharp` (deg): the edges bent
        more stay hard. `out` (point -> direction) turns the faces."""
        vs = [V(v, dtype=np.float64) for v in vs]
        fixed = []
        for f in fs:
            if out is not None:
                p = [vs[i] for i in f]
                if np.cross(p[1] - p[0], p[2] - p[0]) @ out(sum(p) / len(p)) < 0:
                    f = f[::-1]
            fixed.append(tuple(f))
        n = len(vs)
        me = bpy.data.meshes.new('piece')
        me.from_pydata([tuple(v) for v in vs], [], fixed)
        wid = np.zeros(n)
        if w is not None:
            for i, d in enumerate(w):
                self.wtab.append(d)
                wid[i] = len(self.wtab) - 1
        for key in KEYS:
            val = wid if key == 'wid' else at.get(key, 0.0)
            val = np.full(n, val, dtype=np.float32) if np.isscalar(val) else np.asarray(val, dtype=np.float32)
            me.attributes.new(key, 'FLOAT', 'POINT').data.foreach_set('value', val)
        for p in me.polygons:
            p.use_smooth = True
        if sharp is not None:
            me.update()
            me.set_sharp_from_angle(angle=math.radians(sharp))
        o = bpy.data.objects.new('piece', me)
        bpy.context.scene.collection.objects.link(o)
        self.parts.append((o, part, bone, {}))
        return o

    def drape(self, gid, bone, pos, strips, rows, cols=3, split=0.6, w=None, thick=0.014, sharp=70, taper=1.0, flip=False, bite=0.2, sway=0.3):
        """Cloth hanging in tatters: `strips` = [(a0, a1, length)] side by side, pos(a, h) the place at the angle `a` and the
        drop `h`. Above `split` (of its length) a strip holds to its neighbours, below it narrows to a torn point. Two
        sheets: the outside and the lining, met at the edges."""
        flat = {}
        even = sum(q[2] for q in strips) / len(strips)  # (where they hold together the rows of all are level: no gaps)
        vs, fs, gu, gv, x, hs, nearly = [], [], [], [], [], [], []
        for k, (a0, a1, ln) in enumerate(strips):
            ids = []
            for i, v in enumerate(rows):
                h = v * even if v <= split else split * even + (v - split) / (1 - split) * (ln - split * even)
                nar = np.clip((v - split) / (1 - split), 0, 1)
                row = []
                for j in range(cols + 1):
                    u = j / cols
                    wd = 1 - nar ** taper * (0.97 if v < 1 else 1.0)
                    # torn: the edges bite in unevenly
                    if 0 < nar < 1 and j in (0, cols):
                        wd *= 1 + min(1, nar * 2.5) * bite * (math.sin(k * 7.3 + i * 2.6 + j) - 0.7)
                    lean = sway * math.sin(k * 2.7 + gid) * nar
                    a = (a0 + a1) / 2 + (a1 - a0) * ((u - 0.5) * wd + lean * 0.5)
                    if i == len(rows) - 1:
                        if j:
                            row.append(row[0])
                            continue
                    p = pos(a, h)
                    key = tuple(np.round(p, 5))
                    if key in flat:
                        row.append(flat[key])
                        continue
                    flat[key] = len(vs)
                    row.append(len(vs))
                    vs.append(p)
                    gu.append(u)
                    gv.append(v)
                    x.append(k)
                    hs.append((a, h))
                    nearly.append(nar)
                ids.append(row)
            for ra, rb in zip(ids, ids[1:]):
                for j in range(cols):
                    f = [ra[j], ra[j + 1], rb[j + 1], rb[j]]
                    f = [q for n_, q in enumerate(f) if q not in f[:n_]]
                    if len(f) > 2:
                        fs.append(tuple(f))
        e = 0.004
        nrm = [unit(np.cross(pos(a + e, h) - pos(a - e, h), pos(a, h + e) - pos(a, max(h - e, 0)))) for a, h in hs]
        if flip:
            nrm = [-q for q in nrm]
        ws = [w(a, h) for a, h in hs] if w else None
        # the sheets part in the middle of the cloth and meet at its torn edge
        inner = [p + n * -thick * (0.0 if g in (0, 1) and q > 0 else 1.0) for p, n, g, q in zip(vs, nrm, gu, nearly)]
        nn = V(nrm)

        def turned(sheet, sg):
            return [f if np.cross(sheet[f[1]] - sheet[f[0]], sheet[f[2]] - sheet[f[0]]) @ nn[list(f)].mean(axis=0) * sg > 0 else f[::-1] for f in fs]

        at = dict(gu=gu, gv=gv, x=x, gid=gid, t=[h for _, h in hs])
        vs = V(vs)
        self.put(CLOTH, bone, vs, turned(vs, 1), None, sharp, ws, **at)
        inner = V(inner)
        self.put(LINING, bone, inner, turned(inner, -1), None, sharp, ws, **at)

    def crystal(self, gid, bone, base, axis, length, r, seed=0, sides=6, both=False, shoulder=0.66, low=0.24, w=None):
        """A hewn crystal from its base along `axis`: uneven sides, an off-centre point; every facet by itself (`gu` across
        it, `t` from the root to the point). `both`: pointed below as well."""
        ax = unit(axis)
        u = unit(np.cross(ax, UP if abs(ax[2]) < 0.95 else V((0, 1.0, 0))))
        v = np.cross(ax, u)
        rng = np.random.default_rng(seed)
        base = V(base, dtype=np.float64)
        an = [2 * math.pi * (k + 0.24 * (rng.random() - 0.5)) / sides for k in range(sides)]
        rr = [r * (0.88 + 0.3 * rng.random()) for _ in range(sides)]
        sh = [length * (shoulder + 0.16 * (rng.random() - 0.5)) for _ in range(sides)]
        off = (u * (rng.random() - 0.5) + v * (rng.random() - 0.5)) * r * 0.7
        lo = [base + (u * math.cos(a) + v * math.sin(a)) * q * (0.96 if both else 0.8) + ax * length * (low + 0.1 * (rng.random() - 0.5) if both else 0) for a, q in zip(an, rr)]
        hi = [base + (u * math.cos(a) + v * math.sin(a)) * q + ax * z for a, q, z in zip(an, rr, sh)]
        tip = base + ax * length + off
        vs, fs, t, gu, x = [], [], [], [], []

        def face(ps, us):
            fs.append(tuple(range(len(vs), len(vs) + len(ps))))
            for p, q in zip(ps, us):
                vs.append(p)
                t.append((p - base) @ ax / length)
                gu.append(q)
                x.append(len(fs))

        for k in range(sides):
            n = (k + 1) % sides
            face([lo[k], lo[n], hi[n], hi[k]], [0, 1, 1, 0])
            face([hi[k], hi[n], tip], [0, 1, 0.5])
            if both:
                face([lo[n], lo[k], base], [0, 1, 0.5])
        c = base + ax * length / 2

        def out(q):
            e = q - c
            return e - ax * (e @ ax) * 0.5

        self.put(CRYSTAL, bone, vs, fs, out, 5, [w] * len(vs) if w else None, t=t, gu=gu, x=x, gid=gid)
        return u, v

    def rod(self, part, bone, pts, radii, sides=5, sharp=50, w=None, closed=False, **at):
        """A rod through the points (a claw, a ring when `closed`): a radius 0 is a point."""
        pts = [V(p, dtype=np.float64) for p in pts]
        n = len(pts)
        vs, fs, rings, t = [], [], [], []
        hint = None
        for i, p in enumerate(pts):
            d = unit(pts[(i + 1) % n] - pts[i - 1]) if closed else unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
            if hint is None:
                hint = unit(np.cross(d, UP if abs(d[2]) < 0.9 else V((0, 1.0, 0))))
            u = unit(hint - d * (hint @ d))
            hint = u
            v = np.cross(d, u)
            ring = []
            for k in range(sides if radii[i] > 0 else 1):
                a = 2 * math.pi * (k + 0.5) / sides
                ring.append(len(vs))
                vs.append(p + (u * math.cos(a) + v * math.sin(a)) * radii[i])
                t.append(i / max(n - 1, 1))
            rings.append(ring)
        for a, b in list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else []):
            for k in range(sides):
                fs.append((a[k], a[(k + 1) % sides], b[0]) if len(b) == 1 else (a[k], a[(k + 1) % sides], b[(k + 1) % sides], b[k]))
        if not closed:
            fs += [tuple(r) for r in (rings[0], rings[-1]) if len(r) > 1]
        mid = [(a + b) / 2 for a, b in zip(pts, pts[1:])] + pts

        def out(q):
            return q - min(mid, key=lambda m: np.linalg.norm(q - m))

        ws = [d for ring, d in zip(rings, w) for _ in ring] if isinstance(w, list) else [w] * len(vs) if w else None
        return self.put(part, bone, vs, fs, out, sharp, ws, t=t, **at)

    def claw(self, bone, c, ax, r, height, prongs=3, w=None, seed=0.0, flare=(1.02, 1.3, 0.98)):
        """A silver setting round a crystal's root: a band and claws bent over the stone, a drop below. `flare`: how far
        from the axis a claw runs (in `r`) at its root, its middle and its point."""
        ax = unit(ax)
        u = unit(np.cross(ax, V((0.3, 1.0, 0.1))))
        v = np.cross(ax, u)
        ring = [c + (u * math.cos(a) + v * math.sin(a)) * r for a in np.arange(6) * math.pi / 3]
        self.rod(SILVER, bone, ring, [r * 0.24] * 6, 4, w=w, closed=True)
        for k in range(prongs):
            a = 2 * math.pi * (k + seed) / prongs
            d = u * math.cos(a) + v * math.sin(a)
            self.rod(SILVER, bone, [c + d * r * flare[0] - ax * r * 0.3, c + d * r * flare[1] + ax * height * 0.5, c + d * r * flare[2] + ax * height],
                     [r * 0.26, r * 0.2, 0.0], 4, w=w)

    # ------------------------------------------------------------------------------------------------------- the hood

    # y, z of each section's middle, half width, half height up and down, how far the peak has bent aside; the last is its point
    SECTIONS = ((0.29, 1.265, 0.225, 0.25, 0.265, 0.0), (0.17, 1.285, 0.27, 0.275, 0.29, 0.0), (0.02, 1.295, 0.285, 0.285, 0.29, 0.0), (-0.12, 1.31, 0.255, 0.265, 0.27, 0.0),
                (-0.25, 1.375, 0.185, 0.21, 0.215, 0.008), (-0.35, 1.455, 0.12, 0.14, 0.14, 0.028), (-0.435, 1.54, 0.08, 0.09, 0.09, 0.06),
                (-0.51, 1.595, 0.048, 0.052, 0.052, 0.12), (-0.59, 1.6, 0.0, 0.0, 0.0, 0.22))
    ROUND = 32
    # the rings of the mesh, as places among the sections (the trim lies between the second and the fourth, its diamonds'
    # corners on the vertices)
    RINGS = (0, 0.62, 1.1, 1.58, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.6, 6.3, 7.0)
    # creases gathered from behind the trim to the peak: the mesh's column (0 the crown, + right) that runs down each, the
    # angle where it ends, how deep (of the radius), the rings where it starts and dies. The columns turn with the creases, so
    # that a crease is one row of vertices and one straight line of `gu`.
    CREASES = ((4, 24, 0.06, 1.65, 7.4), (-7, -44, 0.07, 1.65, 7.4), (9, 62, 0.05, 1.8, 6.8))
    TUCK = {-3: 0.12, -2: 0.3, -1: 0.45, 0: -1.0, 1: -0.45, 2: -0.1}  # a tuck across: its lip, its hollow, its way back

    def hood_weights(self, y):
        """Along the peak: Crown, Flame1..3."""
        s = np.clip((-0.2 - y) / 0.35 * 3, 0, 3)
        out = {}
        for nm, k in (('Crown', 0), ('Flame1', 1), ('Flame2', 2), ('Flame3', 3)):
            v = max(0.0, 1 - abs(s - k))
            if v > 0.02:
                out[nm] = v
        return out

    def among(self, f):
        """The sections' numbers at the place `f` among them, on a smooth curve."""
        S = V(self.SECTIONS)
        i = min(int(f), len(S) - 2)
        u = f - i
        p0, p1, p2, p3 = (S[min(max(i + k, 0), len(S) - 1)] for k in (-1, 0, 1, 2))
        return p1 + 0.5 * u * (p2 - p0 + u * (2 * p0 - 5 * p1 + 4 * p2 - p3 + u * (3 * (p1 - p2) + p3 - p0)))

    def crease(self, c, f):
        """How open the crease `c` is at the ring `f`, 0..1."""
        k = np.clip((f - c[3]) / (c[4] - c[3]), 0, 1)
        return np.sin(np.pi * k ** 0.62) ** 0.6

    def fold(self, k, f):
        """The creases' height at the column `k` of the ring `f`."""
        j = k if k <= self.ROUND // 2 else k - self.ROUND
        return sum(c[2] * self.crease(c, f) * self.TUCK.get((j - c[0]) * (1 if c[0] > 0 else -1), 0.0) for c in self.CREASES)

    def turned(self, k, f):
        """The angle of the column `k` at the ring `f`."""
        step = 360 / self.ROUND
        go = ss(1.6, 7.0, f)
        knots = sorted([(-180, -180), (0, 0), (180, 180)] + [(c[0] * step, c[0] * step + (c[1] - c[0] * step) * go) for c in self.CREASES])
        j = k if k <= self.ROUND // 2 else k - self.ROUND
        return math.radians(np.interp(j * step, *zip(*knots)))

    def section(self, f, grow=0.0, dy=0.0):
        y, z, rx, ru, rd, aside = self.among(f)
        a, b = self.among(max(f - 0.5, 0)), self.among(min(f + 0.5, len(self.SECTIONS) - 1))
        d = unit((0, b[0] - a[0], b[1] - a[1]))
        up = unit(UP - d * (UP @ d))
        if up[2] < 0:
            up = -up
        out = []
        for k in range(self.ROUND):
            th = self.turned(k, f)
            c, s = math.cos(th), math.sin(th)
            far = abs(th)
            top = 1 + 0.16 * math.exp(-(far / 0.45) ** 2)  # the crease along the crown
            sag = 1 + self.fold(k, f)
            chin = np.interp(f, [1, 2], [0.34, 0.12]) * max(-c, 0) ** 1.5
            turn = 0.75 * aside / 0.22  # its rings turn with the bend
            wide = s * (rx + grow) * sag * (1 - chin)
            p = V((aside + wide * math.cos(turn), y + dy + wide * math.sin(turn), z)) + up * c * ((ru if c > 0 else rd) + grow) * top * sag
            if f == 0:  # the brim: a beak over the brow, drawn back at the chin
                p = p + V((0, 0.01 * max(c, 0) ** 2 - 0.06 * max(-c, 0) ** 2, 0))
            out.append(p)
        return out

    def hood(self):
        n, R = len(self.SECTIONS), self.ROUND
        rows = [self.section(f) for f in self.RINGS]
        vs, t, gu, ys, x = [], [], [], [], []

        def add(row, tt, y, f=0.0):
            for k, p in enumerate(row + row[:1]):  # (closed by a seam of its own: `gu` runs 0..1)
                vs.append(p)
                t.append(tt)
                gu.append(k / R)
                ys.append(y)
                x.append(self.fold(k % R, f) / 0.07)

        # the brim is a rolled hem: inside edge, its front, then the hood
        add(self.section(0, -0.03, 0.0), -0.12, 0)
        add(self.section(0, 0.004, 0.028), -0.05, 0)
        for f, row in zip(self.RINGS, rows):
            add(row, f / (n - 1), self.among(f)[0], f)
        vs.append(V((self.SECTIONS[-1][5], self.SECTIONS[-1][0], self.SECTIONS[-1][1])))
        t.append(1)
        gu.append(0.5)
        ys.append(self.SECTIONS[-1][0])
        x.append(0)
        m, C = len(rows) + 2, R + 1
        fs = [(i * C + k, i * C + k + 1, i * C + C + k + 1, i * C + C + k) for i in range(m - 1) for k in range(R)]
        fs += [((m - 1) * C + k, (m - 1) * C + k + 1, m * C) for k in range(R)]
        mids = [V((s[5], s[0], s[1])) for s in map(self.among, self.RINGS)]

        def out(q):
            if q[1] > 0.3:
                return q - V((0, 0.2, 1.27))
            return q - min(mids, key=lambda e: np.linalg.norm(q - e))

        self.put(CLOTH, 'Crown', vs, fs, out, 80, [self.hood_weights(y) for y in ys], t=t, gu=gu, x=x, gid=HOOD)
        # the seam along the crown: a raised cord from the trim to the peak
        at = [f for f in self.RINGS if f > 1.5] + [7.6]
        self.rod(CLOTH, 'Crown', [self.section(f)[0] + V((0, 0, 0.002 if f > 1.6 else -0.004)) for f in at], [0.007] + [0.012] * (len(at) - 4) + [0.01, 0.008, 0.005], 4, 80,
                 [self.hood_weights(self.among(f)[0]) for f in at], gu=0.5, gv=0.0, gid=CORD)
        # the lining goes back into the dark
        vs, t, gu, x = [], [], [], []
        for g, dy, tt in ((-0.03, 0.0, 0.0), (-0.045, -0.13, 0.5), (-0.05, -0.28, 1.0)):
            add(self.section(0, g, dy), tt, 0)
        fs = [(i * C + k, i * C + k + 1, i * C + C + k + 1, i * C + C + k) for i in range(2) for k in range(R)]
        self.put(LINING, 'Crown', vs, fs, lambda q: V((0, q[1], 1.27)) - q, 65, t=t, gu=gu, gid=HOOD)

    # ------------------------------------------------------------------------------------------------------- the cloak

    @staticmethod
    def ring(a, rx, ry):
        """Round the body: 0 in front, + to the right (degrees)."""
        r = math.radians(a)
        return V((math.sin(r) * rx, math.cos(r) * ry, 0.0))

    def mantle(self):
        def pos(a, h):
            k = h / 0.3
            open_ = 26 + 16 * min(k, 1)  # parted in front, over the heart
            a = open_ + (a / 360) * (360 - 2 * open_)
            rx = np.interp(h, [0, 0.05, 0.13, 0.22, 0.36, 0.5], [0.205, 0.24, 0.335, 0.4, 0.44, 0.475])
            ry = np.interp(h, [0, 0.05, 0.13, 0.22, 0.36, 0.5], [0.2, 0.22, 0.26, 0.3, 0.335, 0.37])
            f = 1 + 0.05 * k * math.sin(math.radians(a) * 9 + 1)
            z = 1.13 - 0.13 * max(math.cos(math.radians(a)), 0) - h * (1 - 0.18 * abs(math.sin(math.radians(a))))
            return self.ring(a, rx * f, ry * f) + V((0, -0.02, z))

        ln = [0.33, 0.38, 0.32, 0.37, 0.3, 0.37, 0.32, 0.38, 0.33]
        n = len(ln)
        strips = [(360 * i / n, 360 * (i + 1) / n, q) for i, q in enumerate(ln)]

        def w(a, h):
            sd = math.sin(math.radians(a))
            k = ss(0.12, 0.34, h) * ss(0.35, 0.8, abs(sd)) * 0.5
            c = ss(0.08, 0.0, h) * 0.6
            return {'Body': 1 - k - c, 'Crown': c, 'ArmR' if sd > 0 else 'ArmL': k}

        self.drape(MANTLE, 'Body', pos, strips, [0, 0.16, 0.38, 0.58, 0.74, 0.88, 1.0], 4, 0.7, w, taper=1.4, bite=0.1, sway=0.2)

    HEM = (0.88, 0.74, 0.99, 0.8, 0.95, 1.1, 0.98, 0.83, 1.02, 0.76, 0.86)

    def robe(self):
        b = self.VARIANT == 'b'

        def pos(a, h):
            sl = np.interp(h, [0, 0.12, 0.34, 0.62, 1.0], [16, 30, 44, 36, 30])
            t = a / 360
            a = sl + t * (360 - 2 * sl) + 12 * math.sin(h * 3 + t * 9) * h
            rx = np.interp(h, [0, 0.15, 0.4, 0.7, 1.1], [0.24, 0.28, 0.29, 0.37, 0.44])
            ry = np.interp(h, [0, 0.15, 0.4, 0.7, 1.1], [0.2, 0.235, 0.25, 0.33, 0.39])
            if b:
                rx, ry = rx * (1 - 0.35 * ss(0.35, 0.7, h)), ry * (1 - 0.35 * ss(0.35, 0.7, h))
            r = math.radians(a)
            f = 1 + (0.04 + 0.15 * h) * math.sin(r * 11 + 1.5 * math.sin(h * 4)) + 0.05 * h * math.sin(r * 3 + 1)
            back = 0.14 * h * h
            return self.ring(a, rx * f, ry * f) + V((0, -0.02 - back, 1.04 - h - 0.09 * max(math.cos(r), 0) * (1 - min(h / 0.4, 1))))

        n = len(self.HEM)
        strips = [(360 * i / n, 360 * (i + 1) / n, q * (0.98 if not b else 0.9)) for i, q in enumerate(self.HEM)]

        def w(a, h):
            r = math.radians(12 + a * 336 / 360)
            back = ss(0.1, 0.75, -math.cos(r))
            low = ss(0.28, 0.66, h)
            deep = ss(0.62, 0.95, h)
            sd = 'LickR' if math.sin(r) > 0 else 'LickL'
            out = {'Body': 1 - low, sd: low * (1 - back), 'Tail1': low * back * (1 - deep), 'Tail2': low * back * deep}
            return {k: v for k, v in out.items() if v > 0.02}

        self.drape(ROBE, 'Body', pos, strips, [0, 0.14, 0.3, 0.44, 0.58, 0.72, 0.86, 1.0], 4, 0.5, w, taper=0.9)

    def sleeve(self, s):
        t = 'R' if s > 0 else 'L'
        line = [V((s * 0.2, 0.0, 1.0)), V((s * 0.33, 0.05, 0.94)), V((s * 0.42, 0.115, 0.82)), V((s * 0.435, 0.2, 0.7)), V((s * 0.4, 0.32, 0.64)), V((s * 0.355, 0.43, 0.57))]
        rad = [0.12, 0.145, 0.14, 0.13, 0.155, 0.18]
        ks = np.linspace(0, 0.75, len(line))
        # (on a smooth curve: no knees between the rows)
        fine = np.linspace(0, 0.75, 31)
        soft = lambda v: np.convolve(np.pad(np.interp(fine, ks, v), 4, mode='reflect', reflect_type='odd'), np.hanning(11)[1:-1] / np.hanning(11).sum(), 'valid')  # noqa: E731
        line, rad, ks = np.stack([soft([p[i] for p in line]) for i in range(3)], 1), soft(rad), fine

        def at(h):
            return V([np.interp(h, ks, [p[i] for p in line]) for i in range(3)])

        def pos(a, h):
            c = at(h)
            d = unit(at(min(h + 0.06, 0.75)) - at(max(h - 0.06, 0)))
            u = unit(np.cross(d, UP)) * s
            v = np.cross(d, u) * s
            v = v if v[2] > 0 else -v
            r = np.interp(h, ks, rad) * (1 + 0.05 * math.sin(math.radians(a) * 4 + h * 5))
            q = math.radians(a)
            cs = math.cos(q)
            return c + u * math.sin(q) * r * 0.82 + v * cs * r * (1.0 if cs > 0 else 1.28) - UP * max(-cs, 0) * 0.35 * max(h - 0.3, 0)

        ln = [0.62, 0.68, 0.76, 0.68]  # the cuff hangs longest below
        n = len(ln)
        strips = [(360 * (i - 0.5) / n, 360 * (i + 0.5) / n, q) for i, q in enumerate(ln)]

        def w(a, h):
            k = ss(0.02, 0.22, h)
            return {'Body': 1 - k, 'Arm' + t: k} if 0.02 < k < 0.98 else {'Arm' + t if k > 0.5 else 'Body': 1.0}

        self.drape(SLEEVE, 'Arm' + t, pos, strips, [0, 0.22, 0.42, 0.58, 0.72, 0.84, 0.94, 1.0], 5, 0.76, w, sharp=120, taper=1.6, flip=s < 0, bite=0.06, sway=0.22)
        # a fold of the lining across it, so that no black hole opens under the mantle
        ring = [pos(a, 0.44) * 0.96 + at(0.44) * 0.04 for a in np.arange(10) * 36]
        d = unit(at(0.5) - at(0.4))
        hub = at(0.4)
        self.put(LINING, 'Arm' + t, ring + [hub], [(i, (i + 1) % 10, 10) for i in range(10)], lambda q: d, None, [{'Arm' + t: 1.0}] * 11, gu=0.5, gv=0.55, t=0.44, gid=SLEEVE)

    # ------------------------------------------------------------------------------------------------ crystals, silver

    def heart(self):
        c = self.HEART_AT
        L, r = 0.62, 0.1
        self.crystal(HEART, 'Body', c - UP * L * 0.5, (0.04, 0.02, 1), L, r, seed=3, both=True, shoulder=0.62, low=0.34)
        self.claw('Body', c + UP * 0.165, -UP, r * 0.69, 0.15, 3, seed=0.25, flare=(1.05, 1.52, 1.5))
        # it hangs on two chains from the clasps of the mantle
        for s in (-1, 1):
            a, b = V((s * 0.15, 0.2, 1.045)), c + V((s * 0.062, 0.0, 0.175))
            for k in range(4):
                m = a + (b - a) * (k + 0.5) / 4 + V((0, 0.015 - 0.012 * abs(k - 1.5), -0.012 * (1.5 - abs(k - 1.5))))
                d = unit(b - a)
                n = unit(np.cross(d, V((0, 1.0, 0)))) if k % 2 else unit(V((0, 1.0, 0)) - d * d[1])
                ln = np.linalg.norm(b - a) / 4 * 0.66
                self.rod(SILVER, 'Body', [m + d * ln, m + n * ln * 0.5, m - d * ln, m - n * ln * 0.5], [0.0095] * 4, 3, closed=True)
            # the clasp: a silver boss with a splinter of the same crystal
            p, q = a + V((0, 0.012, 0.01)), unit((s * 0.35, 1, 0.45))
            u = unit(np.cross(q, UP))
            v = np.cross(u, q)
            ring = [p + (u * math.cos(e) + v * math.sin(e)) * 0.05 for e in np.arange(6) * math.pi / 3]
            self.put(SILVER, 'Body', ring + [e + q * 0.018 - (e - p) * 0.25 for e in ring] + [p + q * 0.022], [(i, (i + 1) % 6, 6 + (i + 1) % 6, 6 + i) for i in range(6)]
                     + [(6 + i, 6 + (i + 1) % 6, 12) for i in range(6)], lambda e, p=p, q=q: (e - p) + q * 0.01, 30)
            self.crystal(GEM, 'Body', p + q * 0.012, q, 0.05, 0.026, seed=9, sides=5, shoulder=0.3)

    def spine(self):
        """The crystal that broke out through its back."""
        b = self.VARIANT == 'b'
        # broken wings: a long one and a short one to each side, the great one down the back; no two alike
        rows = [((0.06, -0.12, 0.95), (0.86, -0.5, 0.42), 0.55, 0.07), ((-0.06, -0.12, 0.92), (-0.88, -0.52, 0.2), 0.5, 0.074),
                ((-0.05, -0.12, 0.99), (-0.6, -0.6, 0.62), 0.4, 0.048)]
        for k, (p, d, ln, r) in enumerate(rows):
            self.crystal(SPINE, 'Body', p, d, ln, r, seed=21 + k)
        # the heart itself comes out between them
        p, d, ln, r = self.REAR
        self.crystal(HEART, 'Body', p, d, ln, r, seed=3, both=True, shoulder=0.6, low=0.26)

    def ribbon(self, pts, width, face, w, steps, seed=0):
        """A band of faded silk on a smooth curve through the points, seen from both sides; its end torn to two uneven tails with
        threads hanging out of it. `t` its length in studs."""
        P0 = V(pts, dtype=np.float64)
        rng = np.random.default_rng(seed)

        def at(f):
            i = min(int(f), len(P0) - 2)
            u = f - i
            a, b, c, d = (P0[min(max(i + k, 0), len(P0) - 1)] for k in (-1, 0, 1, 2))
            return b + 0.5 * u * (c - a + u * (2 * a - 5 * b + 4 * c - d + u * (3 * (b - c) + d - a)))

        pts = [at(f) for f in np.linspace(0, len(P0) - 1, steps)]
        n = len(pts)
        vs, gu, gv, t, along = [], [], [], [], 0.0
        for i, p in enumerate(pts):
            d = unit(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)])
            sd = unit(np.cross(d, unit(face)))
            along += np.linalg.norm(p - pts[i - 1]) if i else 0
            for x in (-1, 0, 1):
                end = d * width * {-1: 0.25, 0: -0.75, 1: -0.12}[x] if i == n - 1 else 0
                vs.append(p + sd * x * width / 2 * (1 + 0.05 * math.sin(i * 2.1 + seed)) + end)
                gu.append((x + 1) / 2)
                gv.append(i / (n - 1))
                t.append(along)
        fs = [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(n - 1) for k in (0, 1)]
        a, m, b = vs[-3:]
        for q, o in ((a * 0.85 + m * 0.15, a), (a * 0.45 + m * 0.55, a), (b * 0.75 + m * 0.25, b), (b * 0.3 + m * 0.7, b)):
            k = len(vs)
            vs += [q - sd * width * 0.05, q + sd * width * 0.05, q + (d + sd * rng.uniform(-0.45, 0.45)) * width * rng.uniform(0.5, 0.95)]
            gu += [0.45, 0.55, 0.5]
            gv += [1.0, 1.0, 1.0]
            t += [along] * 3
            fs.append((k, k + 1, k + 2))
        for sg in (1, -1):
            self.put(CLOTH, 'Body', vs, fs, lambda q, sg=sg: unit(face) * sg, 60, [w] * len(vs), gu=gu, gv=gv, t=t, gid=RIBBON)

    def ribbons(self):
        # tied round the great crystal in its back, both ends blowing
        p, d, ln, r = self.REAR
        c = p + d * ln * 0.29
        u = unit(np.cross(d, UP))
        v = np.cross(u, d)
        ring = [c + (u * math.cos(a) + v * math.sin(a)) * r * 1.1 for a in np.radians(np.linspace(-15, 195, 9))]  # (open to the body)
        vs = [p + d * o for p in ring for o in (-0.02, 0.02)]
        self.put(CLOTH, 'Body', vs, [(i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2) for i in range(8)], lambda q: q - c, 60, [{'Body': 1.0}] * len(vs), gu=[0.1, 0.9] * 9, gv=0.3, t=np.repeat(np.arange(9) * 0.065, 2), gid=RIBBON)
        k = c + v * r * 1.13
        for s, ln in ((-1, 0.34), (1, 0.26)):
            self.ribbon([k, k + V((s * 0.07, -0.02, 0.04)), k + V((s * 0.13, -0.05, -0.0)), k + V((s * 0.19, -0.1, -ln * 0.4)), k + V((s * 0.235, -0.11, -ln * 0.7)), k + V((s * 0.25, -0.17, -ln))],
                        0.062, (0, -0.8, 0.6), {'Body': 0.6, 'Tail1': 0.4}, 8, 3 + s)
        a = V((0.15, 0.225, 1.03))
        self.ribbon([a, a + V((0.02, 0.05, -0.07)), a + V((0.045, 0.06, -0.16)), a + V((0.04, 0.085, -0.25)), a + V((0.06, 0.08, -0.33))], 0.056, (0.2, 1, 0.2), {'Body': 1.0}, 6, 7)

    def shell(self):
        """Variant b: the broken geode it rises from, in a silver band."""
        for k in range(11):
            a = 360 * k / 11 + 9 * math.sin(k * 3)
            up = k % 2
            d = self.ring(a, 1, 1)
            base = d * 0.2 + V((0, -0.08, 0.5))
            self.crystal(SPINE, 'Body', base, d * (0.75 if up else 0.42) + UP * (0.75 if up else -1.0), 0.33 if up else 0.5 + 0.06 * math.sin(k * 5), 0.075 if up else 0.088, seed=40 + k)
        ring = [self.ring(a, 0.29, 0.29) + V((0, -0.08, 0.5)) for a in np.arange(12) * 30]
        self.rod(SILVER, 'Body', ring, [0.03] * 12, 4, closed=True)

    def motes(self):
        for i, (p, ax, ln, r) in enumerate(self.MOTES):
            ax = unit(ax)
            nm = f'Mote{i + 1}'
            base = p - ax * ln * 0.5
            self.crystal(MOTE, nm, base, ax, ln, r, seed=30 + i, both=True, shoulder=0.6)
            self.claw(nm, base + ax * ln * 0.2, ax, r * 1.05, ln * 0.26, 3, seed=i * 0.3)

    # ------------------------------------------------------------------------------------------------------- assembly

    def extras(self):
        self.parts, self.wtab = [], [{}]
        for s, t in ((-1, 'L'), (1, 'R')):
            self.parts.append(cr.eye('eye' + t, self.eyeball(s), self.EYE_R, self.gaze(s), 'Crown', segments=12, rings=9, keep_deg=80))
            self.parts.append(cr.lid('lid' + t, self.eyeball(s), self.EYE_R * 1.07, self.gaze(s), 'Lid' + t, open_deg=self.LID, segs=8, rings=5))
        self.hood()
        self.mantle()
        self.robe()
        side(self.sleeve)
        self.heart()
        self.spine()
        if self.VARIANT != 'b':
            self.ribbons()
        if self.VARIANT == 'b':
            self.shell()
        self.motes()
        return self.parts

    @staticmethod
    def attr(me, key):
        out = np.zeros(len(me.vertices), dtype=np.float32)
        me.attributes[key].data.foreach_get('value', out)
        return out

    def skin(self, pet, bone, part, w):
        """The cloth's own weights; bakes `vao`, the whole mesh's occlusion per vertex (the splinters that go round left out)."""
        me = pet.data
        co = pk.coords(pet)
        names = [b.name for b in self.skeleton()]
        gid, wid = (np.round(self.attr(me, k)).astype(int) for k in ('gid', 'wid'))
        out = w.copy()
        for i in np.nonzero(wid > 0)[0]:
            out[i] = 0
            for nm, v in self.wtab[wid[i]].items():
                out[i, names.index(nm)] = max(v, 0)
        out /= out.sum(axis=1, keepdims=True)
        assert (np.count_nonzero(out > 0, axis=1) <= 4).all()
        self.rest = {'co': co.copy(), 'part': part.copy(), 'gid': gid, 'bone': bone.copy(), 't': self.attr(me, 't')}
        polys = [tuple(p.vertices) for p in me.polygons if not names[bone[p.vertices[0]]].startswith('Mote')]
        bvh = BVHTree.FromPolygons([tuple(c) for c in co], polys)
        nrm = np.empty(len(co) * 3, dtype=np.float32)
        me.vertex_normals.foreach_get('vector', nrm)
        nrm = nrm.reshape(-1, 3)
        k = np.arange(24) + 0.5
        phi = math.pi * (1 + 5 ** 0.5) * k
        z = np.sqrt(k / 24)
        rad = np.sqrt(1 - z * z)
        dirs = np.stack([rad * np.cos(phi), rad * np.sin(phi), z], axis=1)
        vao = np.ones(len(co), dtype=np.float32)
        for i in range(len(co)):
            m = sdf.rot_between((0, 0, 1), nrm[i]) if np.linalg.norm(nrm[i]) > 0.5 else np.eye(3)
            o = Vector(co[i] + nrm[i] * 0.014)
            hit = 0.0
            for d in dirs @ m.T:
                h = bvh.ray_cast(o, Vector(d), 0.3)
                if h[0] is not None:
                    hit += 1 - h[3] / 0.3 * 0.7
            vao[i] = 1 - hit / len(dirs)
        me.attributes.new('vao', 'FLOAT', 'POINT').data.foreach_set('value', vao)
        return out

    def own_uv(self, bm, uvl):
        """The atlas goes to what is seen: less to the dark inside and the lids, more to the heart."""
        pl, gl, tl = bm.verts.layers.int.get('part'), bm.verts.layers.float.get('gid'), bm.verts.layers.float.get('t')
        for f in bm.faces:
            v = f.verts[0]
            k = {cr.PART_BODY: 0.3, cr.PART_LID: 0.4, LINING: 0.75}.get(v[pl], 1.0)
            if v[pl] == CRYSTAL and round(v[gl]) in (HEART, SPINE):
                k = 1.25
            if v[pl] == CLOTH and round(v[gl]) == HOOD and max(q[tl] for q in f.verts) < 0.21:
                k = 1.8  # the trim's fine lines
            if v[pl] == CLOTH and round(v[gl]) == RIBBON:
                k = 2.0  # its weave
            for l in f.loops:
                l[uvl].uv *= k

    # --------------------------------------------------------------------------------------------------------- paint

    def fur(self, ctx):
        """Linen's weave and creases, hammered silver, the crystals' growth lines."""
        n = np.zeros((ctx.n, 3))
        n[:, 2] = 1
        self.h = np.zeros(ctx.n)
        for part, f, s in ((CLOTH, 'cloth', 0.011), (LINING, 'cloth', 0.008), (SILVER, 'silver', 0.004), (CRYSTAL, 'stone', 0.0016)):
            m = ctx.part == part
            if not m.any():
                continue

            def height(p, f=f, hd=np.round(ctx.f['gid'][m]) == HOOD, sl=np.round(ctx.f['gid'][m]) == SLEEVE):
                if f == 'cloth':  # creases run down the cloak, back along the hood to its peak
                    aft = np.clip(-0.12 - p[:, 1], 0, 1)  # about the hood's own bent axis
                    up = p[:, 2] - 1.28 - 0.75 * aft
                    ang = np.arctan2(p[:, 0] - 0.9 * aft ** 2, up)
                    back = np.stack([np.sin(ang) * 2.6, np.cos(ang) * 2.6, p[:, 1] * 2.2], axis=1)
                    ang = np.arctan2(p[:, 0], p[:, 1])
                    robe = np.stack([np.sin(ang) * 3.4, np.cos(ang) * 3.4, p[:, 2] * 1.3], axis=1)
                    ax = np.stack([np.sign(p[:, 0]) * 0.36, np.full(len(p), 0.55), np.full(len(p), -0.75)], axis=1)
                    along = (p * ax).sum(axis=1)[:, None]
                    arm = (p - ax * along) * 13 + ax * along * 1.6
                    q = np.where(sl[:, None], arm, robe)
                    down = tx.vnoise(q) + 0.55 * tx.vnoise(q * V((2.3, 2.3, 1.5)) + 5)
                    pleat = (tx.vnoise(back) + 0.6 * tx.vnoise(back * V((2.1, 2.1, 1.6)) + 5)) * tx.smooth(0.03, 0.2, np.hypot(p[:, 0] - 0.9 * aft ** 2, up))
                    fold = np.where(hd, pleat * 0.16, down)  # (the hood's folds are modelled)
                    return fold + 0.12 * tx.vnoise(p * 75)
                if f == 'silver':
                    return tx.vnoise(p * 60) + 0.5 * tx.vnoise(p * 130)
                return tx.vnoise(p * V((26, 26, 5)))

            a, h = tx.tangent_normals(height, ctx.P[m], ctx.N[m], ctx.T[m], ctx.B[m], 0.003, s)
            n[m] = a
            self.h[m] = h
        ctx.furh = self.h
        return n / np.linalg.norm(n, axis=1)[:, None]

    def paint(self, ctx):
        P, N, h = ctx.P, ctx.N, tx.hexc
        tile = lambda c: np.tile(h(c), (ctx.n, 1))  # noqa: E731
        t, x, gu, gv = (ctx.f[k] for k in ('t', 'x', 'gu', 'gv'))
        gid = np.round(ctx.f['gid']).astype(int)
        part = ctx.part
        n1 = tx.fbm(P, 3.2, 3)
        n2 = tx.fbm(P, 17.0, 2, seed=6)
        n3 = tx.fbm(P * V((1, 1, 0.2)), 34.0, 2, seed=3)
        occ = tx.smooth(0.05, 0.9, ctx.f['vao'])
        cloth, lining = part == CLOTH, part == LINING
        # the heart's light on whatever turns to it
        to = self.HEART_AT + V((0, 0.0, 0.0)) - P
        d = np.linalg.norm(to, axis=1)
        face = np.clip((to * N).sum(axis=1) / np.maximum(d, 1e-6) * 0.8 + np.where(part == LINING, 0.45, 0.25), 0, 1)
        lit = np.where(part == LINING, tx.smooth(0.78, 0.1, d), tx.smooth(0.62, 0.1, d)) * face
        # cloth: pale ice on the hood, falling to deep blue at the waist, the torn ends dissolving into light again
        fold = np.clip(0.5 + 0.5 * self.h, 0, 1)
        col = tile(self.ICE)
        hood, man, robe, slv = (cloth & (gid == g) for g in (HOOD, MANTLE, ROBE, SLEEVE))
        z = P[:, 2]
        # the shoulders pale, the light running out of them downwards
        mt = tx.mix(tile(self.ICE), h('#4583BE'), tx.smooth(0.5, 1.0, gv + 0.08 * n1) * 0.85)
        col = np.where(man[:, None], mt, col)
        rob = tx.mix(tile(self.BLUE), h(self.DEEP), tx.smooth(0.85, 0.45, z + 0.06 * n1))
        rob = tx.mix(rob, h(self.ICE), tx.smooth(0.6, 0.88, gv + 0.08 * n1) * 0.95)
        rob = tx.mix(rob, h(self.PALE), tx.smooth(0.78, 0.95, gv + 0.05 * n2))
        col = np.where(robe[:, None], rob, col)
        sl = tx.mix(tile(self.ICE), h('#3E7DB8'), tx.smooth(0.25, 0.8, gv + 0.05 * n1) * 0.85)
        sl = tx.mix(sl, h(self.PALE), tx.smooth(0.82, 1.0, gv + 0.06 * n2) * 0.9)
        col = np.where(slv[:, None], sl, col)
        col = tx.mix(col, h(self.PALE), hood * tx.smooth(0.2, 0.95, N[:, 2]) * 0.3)
        col = tx.mix(col, h(self.BLUE), hood * tx.smooth(0.42, 0.72, t) * 0.55)  # the peak stands off the crown behind it
        nape = hood * tx.smooth(1.36, 1.08, P[:, 2]) * tx.smooth(0.08, 0.2, t)
        col = tx.mix(col, h(self.DEEP), nape * 0.6)
        # the modelled folds: their hollows deep, their ridges worn pale
        disc = np.hypot(P[:, 0] + 0.085 + 0.1 * (P[:, 2] - 1.42), (P[:, 2] - 1.42) * 0.72 + (P[:, 1] + 0.225) * 0.62)
        clear = tx.smooth(0.1, 0.125, disc)  # (its sign lies over them)
        ring = t * (len(self.SECTIONS) - 1)
        for c in self.CREASES:
            j = ((gu * self.ROUND - c[0] + self.ROUND / 2) % self.ROUND - self.ROUND / 2) * (1 if c[0] > 0 else -1)
            j = j + 0.12 * n2
            k = hood * self.crease(c, ring) * clear
            col = tx.mix(col, h('#2F69AB'), k * np.where(j > 0, tx.smooth(2.6, 0.1, j), tx.smooth(-0.75, -0.05, j)) * 0.8)
            col = tx.mix(col, h('#173A70'), k * tx.smooth(0.42, 0.05, np.abs(j - 0.08)) * 0.9)
            col = tx.mix(col, h('#E9F7FF'), k * tx.smooth(0.55, 0.0, np.abs(j + 1.0)) * 0.75)
        # its sign on the back of the hood, for the one who walks behind: a shard with its light, in silver thread
        q = P - V((-0.085, -0.225, 1.42))
        su, sv_ = q[:, 0] + 0.1 * q[:, 2], q[:, 2] * 0.72 + q[:, 1] * 0.62
        dia = np.abs(su) / 0.03 + np.abs(sv_) / 0.066
        ra, an_ = np.hypot(su, sv_), np.arctan2(su, sv_)
        rays = tx.smooth(0.0075, 0.0035, np.abs(np.sin(an_ * 4)) * ra / 4) * tx.smooth(0.052, 0.058, ra) * tx.smooth(0.092, 0.084, ra) * (dia > 1.6)
        sign = np.maximum(np.maximum(tx.smooth(0.22, 0.1, np.abs(dia - 1)), dia < 0.45), np.maximum(rays, tx.smooth(0.0055, 0.0025, np.abs(ra - 0.105))))
        on = hood * (P[:, 1] < -0.02)
        col = tx.mix(col, h(self.DEEP), on * tx.smooth(0.112, 0.104, ra) * 0.8)
        col = tx.mix(col, h('#F2F8FF'), on * sign * 0.95)
        ang = np.abs(((gu + 0.5) % 1) - 0.5)  # 0 along the crown: the cloth sinks towards the cord
        col = tx.mix(col, h('#2C62A2'), hood * tx.smooth(0.055, 0.015, ang) * tx.smooth(0.2, 0.24, t) * 0.7)
        cord = cloth & (gid == CORD)
        col = np.where(cord[:, None], h('#4482BC'), col)
        col = tx.mix(col, h(self.PALE), hood * tx.smooth(0.8, 0.95, t))
        col = col * (0.8 + np.where(hood, 0.2, 0.34) * fold + np.where(hood, 0.03, 0.1) * n1 + 0.14 * n3)[:, None]
        col = col / np.maximum(col.max(axis=1), 1)[:, None]  # (over white it would turn green)
        col = tx.mix(col, h('#E4F6FF'), cloth * tx.smooth(0.45, 0.62, self.h + 0.2 * n3) * np.where(hood, 0.12, 0.42))  # worn on the creases
        col = tx.mix(col, h('#1E4478'), cloth * tx.smooth(-0.3, -0.5, self.h + 0.15 * n3) * np.where(hood & (t > 0.08), 0.12, np.where(man | slv, 0.18, 0.5)) * ~(hood & (t < 0.08)))
        edge = np.minimum(gu, 1 - gu) * 2
        ragged = np.where(robe, tx.smooth(0.5, 0.62, gv), np.where(man, tx.smooth(0.6, 0.72, gv), tx.smooth(0.74, 0.84, gv)))
        col = tx.mix(col, h('#EEFAFF'), (man | robe | slv) * ragged * tx.smooth(np.where(robe, 0.42, 0.24), np.where(robe, 0.16, 0.06), edge + 0.08 * n2) * 0.9)
        # silver thread: a double line and stitches round the brim and over the mantle's hem
        band = np.where(hood, tx.smooth(0.075, 0.1, t) * tx.smooth(0.2, 0.175, t), 0)
        col = tx.mix(col, h(self.DEEP), band * 0.75)
        th = np.abs(((gu * 16) % 1) - 0.5)
        dz = np.abs(np.abs(t - 0.1375) / 0.034 - (0.5 - th) * 2)
        rune = np.maximum(tx.smooth(0.34, 0.16, dz), tx.smooth(0.34, 0.2, np.abs(t - 0.1375) / 0.034 + np.abs(0.5 - th) * 4.4 - 0.05))
        col = tx.mix(col, h('#EAF2FA'), band * rune * 0.9)
        for r in (0.078, 0.197):
            col = tx.mix(col, h('#EAF2FA'), hood * tx.smooth(0.0085, 0.003, np.abs(t - r)) * 0.8)
        for r, wd in ((0.18, 0.006), (0.205, 0.004)):
            col = tx.mix(col, h('#EAF2FA'), man * tx.smooth(wd * 1.5, wd * 0.6, np.abs(t - r)) * 0.8)
        silk = tx.mix(tile('#E09A3A'), h('#B06A26'), tx.smooth(0.0, 0.45, n1 + 0.4 * n3) * 0.6)
        across, down = gu * 7, t / 0.0088  # a plain weave: every thread over one and under the next
        over = (np.floor(across) + np.floor(down)) % 2
        thread = np.where(over > 0.5, np.abs((across % 1) - 0.5), np.abs((down % 1) - 0.5)) * 2
        weave = np.where(over > 0.5, 1.0, 0.55) * (1 - thread ** 2 * 0.7)
        silk = silk * (0.9 + 0.24 * weave)[:, None]
        silk = tx.mix(silk, h('#FFD88C'), tx.smooth(0.55, 0.9, weave) * tx.smooth(0.35, 0.7, edge) * 0.45)
        silk = tx.mix(silk, h('#6E3C14'), tx.smooth(0.24, 0.12, edge) * 0.75)  # the selvedge
        silk = tx.mix(silk, h('#EBD3A4'), tx.smooth(0.8, 1.0, gv + 0.1 * n2) * (0.3 + 0.5 * weave))  # worn pale and bare at the end
        rib = cloth & (gid == RIBBON)
        col = np.where(rib[:, None], silk, col)
        # lining: night, with the heart's light in it
        lin = tx.mix(tile('#162750'), h('#2B5192'), np.clip(0.5 + 0.5 * n1 + 0.4 * self.h, 0, 1))
        lin = np.where(((gid == HOOD) & lining)[:, None], tx.mix(tile('#122148'), h(self.VOID), tx.smooth(0.0, 0.35, t)), lin)
        lin = np.where((lining & (gid == SLEEVE))[:, None], tx.mix(lin, h('#4A8AD0'), 0.75), lin)
        lin = np.where((lining & (gid == MANTLE))[:, None], tx.mix(lin, h('#3A72B4'), 0.6), lin)
        lin = lin * (0.85 + 0.2 * n3)[:, None]
        lin = tx.mix(lin, h(self.ICE), lining * tx.smooth(0.62, 0.95, gv) * (gid == ROBE) * 0.75)
        col = np.where(lining[:, None], lin, col)
        # the dark inside
        col = np.where((part == cr.PART_BODY)[:, None], tile(self.VOID), col)
        # silver
        sky = np.clip(N[:, 2] * 0.5 + 0.5, 0, 1)
        sv = tx.mix(tile('#59687E'), h('#EEF3F8'), np.clip(tx.smooth(0.25, 0.85, sky) + 0.12 * n2, 0, 1))
        sv = tx.mix(sv, h('#2A3346'), tx.smooth(0.2, 0.7, n1 + 0.3 * n2) * 0.3)
        col = np.where((part == SILVER)[:, None], sv, col)
        # shade, then light
        under = (gid == SLEEVE) & (lining | (cloth & (gv < 0.6))) | (gid == MANTLE) & lining  # (no black under the shoulder's cloth)
        ao = np.where(part == cr.PART_EYE, 1.0, 0.4 + 0.6 * np.where(under, np.maximum(occ, 0.95), occ))
        shade = h('#33507E')
        col = col * (shade + (1 - shade) * ao[:, None])
        col = col * (0.95 + 0.12 * np.clip(N[:, 2], -0.5, 1))[:, None]
        k = np.where(lining, 1.0, np.where(cloth, np.where(rib, 0.0, 0.5), np.where(part == SILVER, 0.6, 0.55)))
        k = np.where((gid == HOOD) & lining, 0.3, k) * (part != cr.PART_EYE) * (part != cr.PART_LID) * (part != CRYSTAL)
        col = tx.mix(col, h('#3E9BE8'), np.clip(lit * 1.5, 0, 1) * k * 0.85)
        col = tx.mix(col, h('#CDF1FF'), tx.smooth(0.35, 0.95, lit) * k)
        # and what the rear end throws on the cloth round it
        p0, ax, ln, r0 = self.REAR
        al = np.clip((P - p0) @ ax, 0.1 * ln, 0.8 * ln)
        wound = np.linalg.norm(P - p0 - ax * al[:, None], axis=1) - r0
        col = tx.mix(col, h('#4FAEF2'), (cloth & ~rib) * (gid != HOOD) * tx.smooth(0.16, 0.0, wound + 0.04 * n2) * (N[:, 1] < 0.2) * 0.7)
        # the eyes' light in the hood
        near = np.min([np.linalg.norm(P - (self.eyeball(s) + self.gaze(s) * self.EYE_R), axis=1) for s in (-1, 1)], axis=0)
        inside = (part == cr.PART_BODY) | (part == cr.PART_LID) | (lining & (gid == HOOD))
        col = tx.mix(col, h('#2F7FD0'), inside * tx.smooth(0.15, 0.03, near) * 0.5)
        self.paint_crystals(ctx, col, n1, n2, occ)
        m = part == cr.PART_LID
        col[m] = tx.mix(np.tile(h(self.VOID), (m.sum(), 1)), h('#1C3C74'), tx.smooth(0.6, 0.95, ctx.f['rim'][m]) * 0.5)
        self.paint_eyes(ctx, col)
        return np.clip(col, 0, 1)

    def paint_crystals(self, ctx, col, n1, n2, occ):
        """Night at the root, ice in the body, white at the point; edges that catch the light, veils and cracks inside."""
        m = ctx.part == CRYSTAL
        h = tx.hexc
        t, x, gu = (ctx.f[k][m] for k in ('t', 'x', 'gu'))
        gid = np.round(ctx.f['gid'][m]).astype(int)
        P, N = ctx.P[m], ctx.N[m]
        facet = np.modf(np.abs(np.sin(np.round(x) * 12.9898 + gid * 7.7) * 43758.5453))[0]
        v = np.clip(t + 0.14 * n1[m] + 0.16 * (facet - 0.5), 0, 1)
        c = tx.mix(np.tile(h('#14265A'), (len(t), 1)), h('#2E77C8'), tx.smooth(0.16, 0.45, v))
        c = tx.mix(c, h('#8FD6FF'), tx.smooth(0.35, 0.68, v))
        c = tx.mix(c, h('#F2FCFF'), tx.smooth(0.66, 0.95, v) * np.where(gid == SPINE, 0.45, 1.0))
        hot = gid == HEART
        mid = 1 - np.abs(t - 0.52) * 2
        # the heart: depth. Each facet runs from a deep edge to one clear streak that burns off its middle, brightest a
        # little below half its length; both points and the root go down to night blue
        e = np.minimum(gu, 1 - gu)
        streak = 0.5 + 0.2 * (facet - 0.5) + 0.1 * np.sin(t * 5 + facet * 6)
        w = np.clip(1 - np.abs(gu - streak) / 0.54, 0, 1) ** 0.95
        w = w * np.clip(1.25 - ((t - 0.53) / 0.4) ** 2, 0, 1) * (0.86 + 0.28 * facet) + 0.07 * n1[m]
        hc = tx.mix(np.tile(h('#0C3A8C'), (len(t), 1)), h('#1A6CD2'), tx.smooth(0.03, 0.26, w))
        hc = tx.mix(hc, h('#3C9DEE'), tx.smooth(0.2, 0.48, w))
        hc = tx.mix(hc, h('#8AD6FB'), tx.smooth(0.42, 0.7, w))
        hc = tx.mix(hc, h('#F4FDFF'), tx.smooth(0.68, 0.95, w))
        hc = hc * (0.62 + 0.38 * tx.smooth(0.02, 0.4, np.minimum(t, 1.12 - t)))[:, None]
        c = np.where(hot[:, None], hc, c)
        c = np.where((gid == GEM)[:, None], tx.mix(np.tile(h('#5FBAF5'), (len(t), 1)), h('#F2FCFF'), facet), c)
        c = c * np.where(hot, 1.0, 0.82 + 0.3 * facet)[:, None]
        a, b = tx.worley(P * V((1, 1, 0.5)), 16.0, seed=4)
        crack = tx.smooth(0.06, 0.01, b - a)
        a, b = tx.worley(P * V((1, 1, 0.55)), 8.5, seed=11)  # the heart's: few and long
        crack = np.where(hot, tx.smooth(0.05, 0.012, b - a), crack)
        c = tx.mix(c, h('#F4FCFF'), crack * np.where(hot, 0, 0.4) * tx.smooth(0.15, 0.5, t))
        c = tx.mix(c, np.where((w > 0.5)[:, None], h('#4FAEF4'), h('#79C6FA')), crack * hot * 0.5)
        c = tx.mix(c, h('#FFFFFF'), ~hot * tx.smooth(0.09, 0.02, e) * tx.smooth(0.1, 0.5, t) * np.where(gid == SPINE, 0.45, 0.75))
        c = c * (0.55 + 0.45 * np.where(hot, 1, occ[m]))[:, None]
        col[m] = c

    def paint_eyes(self, ctx, col):
        """A point of light, a narrow almond burning white, its glow dying in the dark round it."""
        em = ctx.part == cr.PART_EYE
        P, h = ctx.P[em], tx.hexc
        out = np.zeros((len(P), 3))
        for s in (-1, 1):
            sel = np.sign(P[:, 0]) == s
            g = unit(self.gaze(s))
            sd = unit(np.cross(g, UP)) * s  # outwards
            up = np.cross(sd, g) * s
            v = P[sel] - self.eyeball(s)
            v /= np.linalg.norm(v, axis=1)[:, None]
            u, w = v @ sd, v @ up
            w2 = w - 0.58 * u  # stern: the outer corners high
            q = np.sqrt((u / 0.7) ** 2 + (w2 / (0.43 * np.clip(1.05 - 0.3 * u, 0.6, 1.3))) ** 2)
            c = tx.mix(np.tile(h(self.VOID), (len(u), 1)), h('#1B5FB4'), tx.smooth(1.5, 1.05, q))
            c = tx.mix(c, h('#7FD4FF'), tx.smooth(1.12, 0.96, q))
            c = tx.mix(c, h('#FFFFFF'), tx.smooth(1.0, 0.88, q))
            out[sel] = c
        col[em] = out

    def metal_rough(self, ctx):
        out = np.zeros((ctx.n, 3))
        out[:, 1] = 0.9
        for part, rough, metal in ((cr.PART_EYE, 0.5, 0), (CLOTH, 0.82, 0), (LINING, 0.9, 0), (CRYSTAL, 0.16, 0), (SILVER, 0.34, 0.45)):
            out[ctx.part == part, 1] = rough
            out[ctx.part == part, 2] = metal
        return out


SPEC = Wisp(os.environ.get('WISP_VARIANT'))
