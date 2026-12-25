"""Spalone Ruiny v01 (swiat.spalone-ruiny): the Burnt Ruins of Spalone Pustkowia (lvl 45-70), a hunting ground.

A once-proud walled town burnt by the volcano, now the imps' and scorpions' hunting ground. The old road comes from
the south over a half-collapsed stone bridge across a dry moat to the broken town gate: the west gate tower still
stands (merlons, arrow slits, soot streaks, burnt roof rafters), the east tower has collapsed into a rubble slope
spilling into the moat, half of the gate arch hangs from the west tower and a burnt gate leaf lies in the passage.
Broken town walls with round corner towers (one still crenellated, the others ragged or gone) ring the town, with
breaches to the west, east and north. A wide paved main street leads to the big round market square: a cracked dry
octagonal fountain with a snapped column and its toppled bowl, ember lumps in the basin, overturned and collapsed
market stalls with spilled crates, sacks, pots and torn awnings, and the melted fragments of the great bronze bell
(shell pieces, the crown, pools of re-hardened bronze) that fell from the town hall's belfry. North of the square
the town hall shell with a four-arch arcade and its roofless belfry; around the square nine charred house shells:
stone ground floors with door and window gaps, broken gables, soot streaks over the windows, blackened rafters on
one roof slope only (always parallel, never crossing), charred post stubs of the upper floors, fallen beams and
glowing coal cellars (imp nests). East of the square a lone chimney stack still stands over its house's footings,
with embers in its hearth. Ash drifts against the walls, rubble, and glowing ember cracks run through the paving.
The square, the main street, the ring street and the north-west yard are left open for monster groups.

Units: 1 Blender unit = 1 stud. Origin = the square's centre at ground level (0, 0, 0); the gate is at (0, -50), the
approach comes from -Y (game +Z before the placement's rotation). Blender Z up, the GLB is Y up. One object per
element group (ruiny_<group>), each with its own material slots, object origin = bottom centre; the 1-stud marker
cube `world_burnt_ruins_01__ref` sits at the scene origin. The dry moat in front of the south wall is modelled
3.5 studs below 0: terrain must leave the strip x -66..66, y -63.5..-52.5 open (see WPISY.md).

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 12345]   (5 = top-down check, not kept)
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v01')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_burnt_ruins_01'
PREFIX = 'ruiny_'

PAL = {
    # stone of the town: ash-grey limestone, darker plinths, pale quoins, soot
    'kamien': '#4F5159', 'kamien2': '#3C3D44', 'kamien3': '#63646C', 'sadza': '#1C1B1E', 'tynk': '#66625F',
    'tynk2': '#55524F', 'cegla': '#7A4434', 'cegla2': '#58342A', 'bruk': '#45464C', 'bruk2': '#53545A',
    'kraweznik': '#36373C',
    # ash, charcoal, embers
    'popiol': '#8E8C8E', 'popiol2': '#77767A', 'popiol3': '#9A989A', 'wegiel': '#221D1B', 'wegiel2': '#332C28',
    'czern': '#141110', 'szczelina': '#1C1714', 'zar': '#FF5A14', 'zar2': '#FF8A2E',
    # timber, cloth, goods
    'drewno': '#4E4034', 'deski': '#66543F', 'belki': '#3A2F26', 'plotno': '#8A4A34', 'plotno2': '#A88A5A',
    'plotno3': '#4E5E6A', 'worek': '#8E7C5E', 'lina': '#8E7C5C', 'dzban': '#8A5034', 'dzban2': '#A8663E',
    'dzban_c': '#4A2C22', 'wiklina': '#7A6444', 'metal': '#2E2C2C',
    # bronze of the bell
    'braz': '#9A6A34', 'braz2': '#B8843E', 'patyna': '#4E7A6A',
}
EMIT = {'zar': 3.2, 'zar2': 2.0}
ROUGH = {'braz': 0.35, 'braz2': 0.3, 'patyna': 0.6, 'metal': 0.5, 'bruk': 0.85}
METAL = {'braz': 0.85, 'braz2': 0.9, 'metal': 0.5}
CTX = {'c_ash': '#85817E', 'c_ash2': '#79746F', 'c_ash3': '#918C87', 'c_trail': '#66605A', 'c_rock': '#3E3C42',
       'c_rock2': '#4A474E', 'c_far': '#4A4258', 'c_far2': '#3A3448', 'c_volc': '#2E2729', 'c_lava': '#FF6A1F',
       'c_smoke': '#3E383E', 'c_smoke2': '#4A4248', 'c_dead': '#2A2320', 'c_man': '#3C4560', 'c_ruin': '#4E4842'}
EMIT.update({'c_lava': 3.0})
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261218)
LIGHTS = []


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


# ---------------------------------------------------------------- geometry store: group -> material -> bmesh
BM = {}
G = 'misc'
XF = Matrix.Identity(4)


def merge(src, m):
    b = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    mp = {v: b.verts.new(XF @ v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


class scaled:
    def __init__(self, s):
        self.M = Matrix.Scale(s, 4)

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


class place:
    """with place(c, rz): build in local coordinates."""

    def __init__(self, c, rz=0.0, rx=0.0, ry=0.0):
        self.M = mtx(c, (rx, ry, rz))

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bmesh.new()
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])
    merge(b, m)


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot)


def hull(m, pts, M=None):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def beam(m, a, b_, t, w=None, roll=0.0):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    w = w or t
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    pts = [(sx * w / 2, sy * t / 2, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)


def limb(m, a, b_, r1, r2, n=5):
    """Tapered round timber/branch from a (radius r1) to b (radius r2)."""
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4()
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append((r1 * math.cos(an), r1 * math.sin(an), 0))
        if r2 > 0.001:
            pts.append((r2 * math.cos(an), r2 * math.sin(an), d.length))
    if r2 <= 0.001:
        pts.append((0, 0, d.length))
    hull(m, pts, M)


def cyl(m, c, r, h, n=8, r2=None, rot=(0, 0, 0)):
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        a = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(a), r * math.sin(a), 0))
        if r2 > 0:
            pts.append((r2 * math.cos(a), r2 * math.sin(a), h))
    if r2 <= 0:
        pts.append((0, 0, h))
    hull(m, pts, mtx(c, rot))


def rock(m, c, s, seed, n=11, flat=0.0):
    rr = random.Random(seed)
    pts = []
    for _ in range(n):
        z = rr.uniform(-1, 1)
        a = rr.uniform(0, 2 * math.pi)
        rad = math.sqrt(1 - z * z)
        k = rr.uniform(0.72, 1.0)
        pz = z * k
        if flat and pz < -flat:
            pz = -flat
        pts.append((rad * math.cos(a) * k * s[0], rad * math.sin(a) * k * s[1], pz * s[2]))
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6.28))))


def blob(m, c, s, seed, n=10, rot=(0, 0, 0)):
    rr = random.Random(seed)
    pts = []
    for i in range(n):
        z = -1 + 2 * (i + 0.5) / n
        a = i * 2.4 + rr.uniform(-0.3, 0.3)
        rad = math.sqrt(max(0.0, 1 - z * z))
        pts.append((rad * math.cos(a) * s[0], rad * math.sin(a) * s[1], z * s[2]))
    hull(m, pts, mtx(c, rot))


def crate(c, s=2.4, rz=0.0, rot=None, m='deski'):
    rot = rot or (0, 0, rz)
    M = mtx(c, rot)
    h = s / 2
    pts = [(sx * h, sy * h, sz * h) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    hull(m, pts, M)
    # dark frame boards on the edges of two faces
    for sy in (-1, 1):
        for sx in (-1, 1):
            hull('belki', [(sx * (h + 0.05) + dx, sy * (h + 0.05) + dy, sz * h) for dx in (0, -sx * 0.32)
                           for dy in (0, -sy * 0.32) for sz in (-1, 1)], M)
    for sz in (-1, 1):
        hull('belki', [(sx * (h + 0.05), sy * (h + 0.05), sz * (h + 0.04) + dz)
                       for sx in (-1, 1) for sy in (-1, 1) for dz in (0, -sz * 0.3)], M)


def sack(c, s=1.0, rot=(0, 0, 0), seed=0, m='worek'):
    x, y, z = c
    blob(m, (x, y, z + 0.9 * s), (0.95 * s, 0.85 * s, 0.95 * s), seed, 12, rot)
    cyl(m, (x, y, z + 1.6 * s), 0.35 * s, 0.6 * s, 5, 0.5 * s, rot)
    cyl('lina', (x, y, z + 1.65 * s), 0.38 * s, 0.14 * s, 5, None, rot)


# ---------------------------------------------------------------- extra primitives
def poly(m, pts):
    b = bmesh.new()
    vs = [b.verts.new(XF @ Vector(p)) for p in pts]
    b.faces.new(vs)
    BMg = BM.setdefault(G, {}).setdefault(m, bmesh.new())
    mp = {v: BMg.verts.new(v.co) for v in b.verts}
    for f in b.faces:
        BMg.faces.new([mp[v] for v in f.verts])
    b.free()


def strip(m, A, B, closed=True, mats=None):
    """Quads between two point loops of equal length (A outer/upper, B inner/lower)."""
    n = len(A)
    for i in range(n if closed else n - 1):
        j = (i + 1) % n
        mm = mats(i) if mats else m
        b = bmesh.new()
        vs = [b.verts.new(XF @ Vector(p)) for p in (A[i], A[j], B[j], B[i])]
        b.faces.new(vs)
        BMg = BM.setdefault(G, {}).setdefault(mm, bmesh.new())
        mp = {v: BMg.verts.new(v.co) for v in b.verts}
        BMg.faces.new([mp[v] for v in vs])
        b.free()


def shard(c, s, seed, m='dzban'):
    rr = random.Random(seed)
    hull(m, [(c[0] + rr.uniform(-s, s), c[1] + rr.uniform(-s, s), c[2] + rr.uniform(0, 0.12)) for _ in range(5)])


def wheel(c, r, rot, m='drewno', spokes=6, broken=0):
    """Cart wheel: rim segments + hub + spokes; broken = number of missing rim segments/spokes."""
    M = mtx(c, rot)
    n = 10
    for i in range(n - broken):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        hull(m, [((r - dr) * math.cos(a), (r - dr) * math.sin(a), dz) for a in (a0, a1) for dr in (0, 0.32)
                 for dz in (-0.2, 0.2)], M)
    hull('belki', [(0.42 * math.cos(2 * math.pi * i / 6), 0.42 * math.sin(2 * math.pi * i / 6), dz)
                   for i in range(6) for dz in (-0.35, 0.35)], M)
    for i in range(spokes - (1 if broken else 0)):
        a = 2 * math.pi * (i + 0.3) / spokes
        hull('belki', [(rr_ * math.cos(a) + dx, rr_ * math.sin(a) + dy, dz) for rr_ in (0.35, r - 0.2)
                       for dx, dy in ((-0.07 * math.sin(a), 0.07 * math.cos(a)), (0.07 * math.sin(a), -0.07 * math.cos(a)))
                       for dz in (-0.09, 0.09)], M)


def ash_drift(c, L, W, h, rz, seed, m='popiol'):
    """Low asymmetric ash drift / dune: wide flat base, crest pushed to the lee side."""
    rr = random.Random(seed)
    if not m.startswith('c_'):
        h *= 0.7
    pts = []
    for i in range(12):
        a = 2 * math.pi * i / 12
        k = rr.uniform(0.85, 1.08)
        pts.append((L * math.cos(a) * k, W * math.sin(a) * k, -0.25))
    for t in (-0.55, -0.2, 0.2, 0.55):
        pts.append((t * L, W * 0.35 + rr.uniform(-0.1, 0.1) * W, h * (1 - 1.2 * t * t) * rr.uniform(0.85, 1.0)))
    for t in (-0.75, 0.0, 0.7):
        pts.append((t * L, -W * 0.45, h * 0.35 * (1 - t * t)))
    for i in range(10):
        a = 2 * math.pi * i / 10
        pts.append((0.68 * L * math.cos(a), 0.6 * W * math.sin(a) + 0.1 * W, h * 0.5 * rr.uniform(0.9, 1.05)))
    hull(m, pts, mtx(c, (0, 0, rz)))




# ---------------------------------------------------------------- helpers for this model
def light(p, w=220, col=(1.0, 0.5, 0.22)):
    LIGHTS.append((tuple(XF @ Vector(p)), w, col))


def stadium_loop(cx, cy, L, r, z, ncap=8, nside=16):
    """Closed loop round a stadium (straight sides along x from cx-L to cx+L, half width r), counter-clockwise."""
    out = []
    for i in range(ncap):
        a = -math.pi / 2 + math.pi * i / ncap
        out.append((cx + L + r * math.cos(a), cy + r * math.sin(a), z))
    for i in range(nside):
        out.append((cx + L - 2 * L * i / nside, cy + r, z))
    for i in range(ncap):
        a = math.pi / 2 + math.pi * i / ncap
        out.append((cx - L + r * math.cos(a), cy + r * math.sin(a), z))
    for i in range(nside):
        out.append((cx - L + 2 * L * i / nside, cy - r, z))
    return out


def circle_loop(cx, cy, r, z, n, jit=0.0, seed=0):
    rr = random.Random(seed)
    return [(cx + r * (1 + rr.uniform(-jit, jit)) * math.cos(2 * math.pi * i / n),
             cy + r * (1 + rr.uniform(-jit, jit)) * math.sin(2 * math.pi * i / n), z) for i in range(n)]


def arch_fill(m, u0, u1, uc, w, spring, rise, top, t, ring=None, nseg=8, keep=None):
    """A wall slab along local x (u0..u1, y -t/2..t/2, z 0..top) with one round-headed opening (centre uc, half width
    w, sides up to `spring`, head a semi-ellipse of `rise`). keep(k) -> False drops head segment k (a broken arch)."""
    if uc - w - u0 > 0.05:
        boxr(m, u0, uc - w, -t / 2, t / 2, 0, top)
    if u1 - uc - w > 0.05:
        boxr(m, uc + w, u1, -t / 2, t / 2, 0, top)
    for k in range(nseg):
        if keep and not keep(k):
            continue
        a0, a1 = math.pi * k / nseg, math.pi * (k + 1) / nseg
        p0 = (uc + w * math.cos(a0), spring + rise * math.sin(a0))
        p1 = (uc + w * math.cos(a1), spring + rise * math.sin(a1))
        pts = []
        for (u, z) in (p0, p1, (p0[0], top), (p1[0], top)):
            for y in (-t / 2, t / 2):
                pts.append((u, y, z))
        hull(m, pts)
        if ring:
            for y in (-t / 2 - 0.12, t / 2 + 0.12):
                ys = (y - 0.06, y + 0.06) if y < 0 else (y - 0.06, y + 0.06)
                q0 = (uc + (w + 0.9) * math.cos(a0), spring + (rise + 0.9) * math.sin(a0))
                q1 = (uc + (w + 0.9) * math.cos(a1), spring + (rise + 0.9) * math.sin(a1))
                hull(ring, [(p[0], yy, p[1]) for p in (p0, p1, q0, q1) for yy in ys])


def wall_run(L, H, t, openings=(), seed=0, m='kamien', broken=None, plinth='kamien2', soot=True):
    """A stone wall along local x from -L/2 to L/2 (y -t/2..t/2). openings: (u0, u1, z0, z1). The top is ragged: it is
    cut into chunks of random height; broken = (u0, u1, h) drops the top to h there (collapsed part)."""
    rr = random.Random(seed)
    cuts = sorted({-L / 2, L / 2} | {o[0] for o in openings} | {o[1] for o in openings})
    # extra cuts for a ragged top
    extra = []
    for i in range(len(cuts) - 1):
        a, b_ = cuts[i], cuts[i + 1]
        n = int((b_ - a) / 2.6)
        for k in range(1, n + 1):
            extra.append(a + (b_ - a) * k / (n + 1))
    cuts = sorted(set(cuts) | set(extra))
    for i in range(len(cuts) - 1):
        a, b_ = cuts[i], cuts[i + 1]
        if b_ - a < 0.05:
            continue
        mid = (a + b_) / 2
        top = H + rr.uniform(-0.9, 0.5)
        if broken and broken[0] <= mid <= broken[1]:
            top = broken[2] + rr.uniform(-0.6, 0.8)
        op = [o for o in openings if o[0] <= mid <= o[1]]
        if op:
            o = op[0]
            if o[2] > 0.05:
                boxr(m, a, b_, -t / 2, t / 2, 0, min(o[2], top))
            if top > o[3] + 0.3:
                boxr(m, a, b_, -t / 2, t / 2, o[3], top)
                if soot:
                    # soot streak over the opening, on the outside face
                    hull('sadza', [(a + 0.15, -t / 2 - 0.06, o[3]), (b_ - 0.15, -t / 2 - 0.06, o[3]),
                                   (a + 0.5, -t / 2 - 0.06, min(top, o[3] + 2.6)), (b_ - 0.5, -t / 2 - 0.06, min(top, o[3] + 2.6)),
                                   (a + 0.15, -t / 2 + 0.05, o[3]), (b_ - 0.15, -t / 2 + 0.05, o[3])])
        else:
            boxr(m, a, b_, -t / 2, t / 2, 0, top)
            if soot and rr.random() < 0.5 and top > 2.5:
                # charred crown: the top of the chunk burnt black
                boxr('sadza', a + 0.01, b_ - 0.01, -t / 2 - 0.04, t / 2 + 0.04, top - rr.uniform(0.8, 1.8), top + 0.04)
    if plinth:
        boxr(plinth, -L / 2, L / 2, -t / 2 - 0.2, t / 2 + 0.2, -0.3, 0.7)


def ember_crack(x, y, n, seed, step=1.6, wid=0.3, z=0.14):
    """A zig-zag glowing crack in the paving: dark rim + ember core, segments only end to end."""
    rr = random.Random(seed)
    a = rr.uniform(0, 2 * math.pi)
    p = Vector((x, y, z))
    for k in range(n):
        a += rr.uniform(-0.7, 0.7)
        q = p + Vector((math.cos(a) * step, math.sin(a) * step, 0))
        w = wid * (1 - 0.6 * abs(k - n / 2) / n)
        beam('szczelina', p, q, 0.08, w + 0.5)
        beam('zar', p + Vector((0, 0, 0.03)), q + Vector((0, 0, 0.03)), 0.08, w)
        p = q


def ember_heap(c, r, seed, n=5):
    rr = random.Random(seed)
    x, y, z = c
    for k in range(n):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0, r * 0.7)
        s = rr.uniform(0.35, 0.7) * r * 0.6
        blob('wegiel' if k % 2 else 'wegiel2', (x + d * math.cos(a), y + d * math.sin(a), z + s * 0.3), (s, s * 0.8, s * 0.55), seed + k, 8)
    for k in range(max(2, n // 2)):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0, r * 0.6)
        s = rr.uniform(0.25, 0.45) * r * 0.5
        blob('zar', (x + d * math.cos(a), y + d * math.sin(a), z + s * 0.5), (s, s, s * 0.7), seed + 50 + k, 8)


def rubble(c, r, seed, n=8, beams=0, ms=('kamien', 'kamien2', 'kamien3'), h=1.0):
    """A heap of fallen wall blocks; charred beams on it lie side by side, never across each other."""
    rr = random.Random(seed)
    x, y, z = c
    rock(ms[1], (x, y, z - 0.3), (r, r * 0.8, r * 0.38 * h), seed, 12, flat=0.3)
    for k in range(n):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0.2, 1.0) * r
        s = rr.uniform(0.6, 1.3)
        hh = z + max(0.0, (1 - d / r)) * r * 0.32 * h
        box(ms[k % len(ms)], (x + d * math.cos(a), y + d * math.sin(a), hh + s * 0.35),
            (s * rr.uniform(1.2, 1.8), s, s * 0.7), (rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0, 3)))
    ba = rr.uniform(0, 3.14)
    for k in range(beams):
        off = (k - (beams - 1) / 2) * 1.3
        cx = x + off * math.cos(ba + math.pi / 2)
        cy = y + off * math.sin(ba + math.pi / 2)
        L = rr.uniform(4, 7)
        z0 = z + rr.uniform(0.2, 0.8) * h
        beam('wegiel' if k % 2 else 'belki', (cx - L / 2 * math.cos(ba), cy - L / 2 * math.sin(ba), z0 + 0.4),
             (cx + L / 2 * math.cos(ba), cy + L / 2 * math.sin(ba), z0 + rr.uniform(-0.6, 0.6)), 0.6, 0.6)


# ---------------------------------------------------------------- dry moat and the half-collapsed bridge
MOAT = (0.0, -58.0, 60.0)     # centre x, y and half length of the straight part
MOAT_R, MOAT_D = 5.5, 3.5
COPING = (2.0, 3.4)     # the rim stones' lengths


def moat_bridge():
    global G
    G = 'fosa'
    cx, cy, L = MOAT
    lip = stadium_loop(cx, cy, L, MOAT_R, 0.02)
    mid = stadium_loop(cx, cy, L, MOAT_R - 1.2, -1.6)
    low = stadium_loop(cx, cy, L, MOAT_R - 2.4, -MOAT_D + 0.1)
    flo = stadium_loop(cx, cy, L, MOAT_R - 2.7, -MOAT_D)
    strip('kamien2', lip, mid, mats=lambda i: 'kamien2' if i % 4 else 'sadza')
    strip('kamien2', mid, low, mats=lambda i: 'kamien' if i % 3 else 'kamien2')
    strip('popiol2', low, flo)
    poly('popiol2', flo)
    # coping stones along the lip
    rr = random.Random(31)
    for side in (-1, 1):
        x = -L
        while x < L:
            l = rr.uniform(*COPING)
            if not (-5 < x + l / 2 < 5) and rr.random() > 0.12:
                box('kamien3', (x + l / 2, cy + side * (MOAT_R + 0.3), 0.15), (l - 0.15, 1.1, 0.4), (0, 0, rr.uniform(-0.03, 0.03)))
            x += l
    # ash drifts, burnt rubbish and fallen stones in the moat
    for k, (x, w) in enumerate(((-48, 9), (-30, 7), (-14, 6), (22, 7), (40, 9), (54, 6))):
        ash_drift((x, cy + rr.uniform(-0.8, 0.8), -MOAT_D + 0.1), w, 2.4, 1.1, 0.0, 400 + k, 'popiol' if k % 2 else 'popiol3')
    for k in range(10):
        x = rr.uniform(-56, 56)
        if -6 < x < 22:
            continue
        rock('kamien' if k % 2 else 'kamien2', (x, cy + rr.uniform(-1.6, 1.6), -MOAT_D + 0.3), (rr.uniform(0.7, 1.4),) * 2 + (0.7,), 420 + k, 8, flat=0.3)
    beam('wegiel', (-40, cy - 1.4, -MOAT_D + 0.3), (-34, cy + 0.6, -MOAT_D + 0.7), 0.6)
    beam('belki', (30, cy + 1.2, -MOAT_D + 0.3), (35.5, cy - 0.8, -MOAT_D + 0.5), 0.5)

    # the bridge: stone arch along y over the moat, deck x -4.2..4.2, the east half of the middle fallen in
    y0, y1 = -65.0, -51.2
    deck = 0.35
    with place((0, cy, 0), rz=math.pi / 2):
        # local x = world y - cy (pointing north), local y = -world x
        u0, u1 = y0 - cy, y1 - cy

        def keep_full(k):
            return True
        # west half (local y 0.2..4.2 -> world x -4.2..-0.2): whole
        with place((0, 2.2, -MOAT_D)):
            arch_fill('kamien', u0, u1, 0.0, 4.0, 0.0, 2.9, MOAT_D + deck, 4.0, ring='kamien3', nseg=8)
        # east half: only the abutments and the two outer head segments stand
        with place((0, -2.2, -MOAT_D)):
            boxr('kamien', u0, -4.0, -2.0, 2.0, 0, MOAT_D + deck)
            boxr('kamien', 4.0, u1, -2.0, 2.0, 0, MOAT_D + deck)
            arch_fill('kamien', -4.0, 4.0, 0.0, 4.0, 0.0, 2.9, MOAT_D + deck - 0.9, 4.0, ring='kamien3', nseg=8,
                      keep=lambda k: k in (0, 7))
    # broken edge of the deck: ragged blocks on the west half's east edge over the gap
    for k, y in enumerate((-60.6, -59.0, -57.4, -55.8)):
        box('kamien2', (0.1 + 0.3 * (k % 2), y, deck - 0.25), (0.9, 1.5, 0.7), (0.1, 0, 0.1 * k))
    # paving on the deck and the parapets (west whole with a gap, east only at the ends)
    for k in range(9):
        yy = y0 + 0.8 + k * 1.5
        if -62.0 < yy < -54.0:
            boxr('bruk2' if k % 2 else 'bruk', -4.0, -0.4, yy - 0.7, yy + 0.7, deck, deck + 0.12)
        else:
            boxr('bruk2' if k % 2 else 'bruk', -4.0, 4.0, yy - 0.7, yy + 0.7, deck, deck + 0.12)
    boxr('kamien3', -4.4, -3.5, y0, -59.5, deck, deck + 1.3)
    boxr('kamien3', -4.4, -3.5, -57.8, y1, deck, deck + 1.3)
    boxr('kamien3', 3.5, 4.4, y0, -62.5, deck, deck + 1.3)
    boxr('kamien3', 3.5, 4.4, -53.8, y1, deck, deck + 0.8)
    # the fallen half lies in the moat
    rr = random.Random(77)
    for k in range(7):
        box('kamien' if k % 2 else 'kamien2', (rr.uniform(1.0, 5.0), cy + rr.uniform(-2.6, 2.6), -MOAT_D + 0.6),
            (rr.uniform(1.4, 2.4), rr.uniform(1.2, 2.0), rr.uniform(0.9, 1.4)),
            (rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), rr.uniform(0, 3)))
    box('kamien3', (2.8, cy + 1.0, -MOAT_D + 0.5), (4.2, 0.9, 1.0), (0.15, -0.2, 0.25))   # a fallen parapet piece
    rock('kamien2', (3.5, cy - 0.5, -MOAT_D), (3.2, 2.6, 1.2), 78, 10, flat=0.2)


# ---------------------------------------------------------------- the town gate
def merlons(x0, x1, y0, y1, z, skip=(), m='kamien', w=1.4, h=1.5, seed=0):
    """Merlons along the four edges of a tower top (x0..x1, y0..y1)."""
    rr = random.Random(seed)
    k = 0
    for (a, b_, fixed, along_x) in ((x0, x1, y0, True), (x0, x1, y1, True), (y0, y1, x0, False), (y0, y1, x1, False)):
        n = int((b_ - a) / (w * 2))
        for i in range(n + 1):
            u = a + 0.4 + i * (b_ - a - 0.8) / max(1, n)
            k += 1
            if k in skip:
                continue
            hh = h * rr.uniform(0.55, 1.0) if rr.random() < 0.3 else h
            if along_x:
                box(m, (u, fixed, z + hh / 2), (w, 0.9, hh))
            else:
                box(m, (fixed, u, z + hh / 2), (0.9, w, hh))


def gate():
    global G
    G = 'brama'
    gy = -50.0
    # west tower: x -14.5..-5, y -55..-45.5, 20 high, battered plinth, string course, merlons, arrow slits, soot
    x0, x1, y0, y1 = -14.5, -5.0, -55.0, -45.5
    hull('kamien2', [(x0 - 0.8, y0 - 0.8, -0.4), (x1 + 0.3, y0 - 0.8, -0.4), (x0 - 0.8, y1 + 0.8, -0.4), (x1 + 0.3, y1 + 0.8, -0.4),
                     (x0, y0, 2.4), (x1, y0, 2.4), (x0, y1, 2.4), (x1, y1, 2.4)])
    boxr('kamien', x0, x1, y0, y1, 2.4, 19.0)
    boxr('kamien3', x0 - 0.3, x1 + 0.3, y0 - 0.3, y1 + 0.3, 10.0, 10.8)
    boxr('kamien3', x0 - 0.5, x1 + 0.5, y0 - 0.5, y1 + 0.5, 18.4, 19.4)
    boxr('sadza', x0 - 0.06, x1 + 0.06, y0 - 0.06, y1 + 0.06, 15.6, 18.4)
    for k in range(9):          # quoins on the four corners, alternating
        z = 2.6 + k * 1.75
        if 10.0 < z < 11.2:
            continue
        for (qx, qy) in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            sx = 1 if qx == x1 else -1
            sy = 1 if qy == y1 else -1
            lx, ly = (1.6, 0.9) if k % 2 else (0.9, 1.6)
            boxr('kamien3', qx - (lx if sx > 0 else 0) - 0.12 * -sx, qx + (lx if sx < 0 else 0) + 0.12 * sx,
                 qy - (ly if sy > 0 else 0) - 0.12 * -sy, qy + (ly if sy < 0 else 0) + 0.12 * sy, z, z + 0.85)
    for k in range(6):          # corbels under the parapet on the road face
        x = x0 + 0.8 + k * (x1 - x0 - 1.6) / 5
        boxr('kamien2', x - 0.35, x + 0.35, y0 - 0.5, y0, 17.6, 18.4)
    boxr('sadza', x1 - 0.5, x1 + 0.08, y0 + 2.0, y1 - 2.0, 2.4, 9.0)          # scorched passage face
    merlons(x0 - 0.1, x1 + 0.1, y0 - 0.1, y1 + 0.1, 19.4, skip=(3, 4, 9), seed=5)
    for x in (-12.2, -7.3):     # arrow slits on the south face (single vertical slots)
        boxr('czern', x - 0.25, x + 0.25, y0 - 0.06, y0 + 0.3, 5.0, 8.0)
        boxr('czern', x - 0.25, x + 0.25, y0 - 0.06, y0 + 0.3, 12.5, 15.5)
    for y in (-52.5, -48.0):    # slits facing the passage
        boxr('czern', x1 - 0.3, x1 + 0.06, y - 0.25, y + 0.25, 12.5, 15.5)
    boxr('czern', x0 + 2.8, x0 + 6.6, y1 - 0.3, y1 + 0.06, 0, 4.6)          # inner door to the tower (town side)
    # burnt roof: charred rafters lean from the north parapet inward, all parallel
    for k, x in enumerate((-13.2, -11.3, -9.4, -7.5)):
        L = (4.5, 6.5, 3.0, 5.5)[k]
        beam('wegiel', (x, y1 - 0.6, 19.6), (x, y1 - 0.6 - L * 0.85, 19.6 + L * 0.45), 0.45)
    # east tower: collapsed stump with a ragged top and a rubble slope into the moat and the street side
    x0, x1 = 5.0, 14.5
    hull('kamien2', [(x0 - 0.3, y0 - 0.8, -0.4), (x1 + 0.8, y0 - 0.8, -0.4), (x0 - 0.3, y1 + 0.8, -0.4), (x1 + 0.8, y1 + 0.8, -0.4),
                     (x0, y0, 2.4), (x1, y0, 2.4), (x0, y1, 2.4), (x1, y1, 2.4)])
    rr = random.Random(12)
    hs = [[9.5, 4.2, 3.0], [11.5, 6.8, 3.4], [5.6, 3.2, 2.8]]
    for i in range(3):
        for j in range(3):
            xa = x0 + i * (x1 - x0) / 3
            ya = y0 + j * (y1 - y0) / 3
            h = hs[i][j] + rr.uniform(-0.5, 0.5)
            if i == 1 and j == 1:
                h = 2.4  # hollow inside, filled with ash
                boxr('popiol2', xa, xa + (x1 - x0) / 3, ya, ya + (y1 - y0) / 3, 2.4, 3.2)
                continue
            boxr('kamien' if (i + j) % 2 else 'sadza' if h > 8 else 'kamien', xa, xa + (x1 - x0) / 3, ya, ya + (y1 - y0) / 3, 2.4, h)
    for k, (bx_, by_, bz_) in enumerate(((6.6, -53.2, 9.5), (9.8, -53.4, 11.5), (8.4, -50.4, 6.8), (12.6, -53.0, 5.6))):
        box('kamien' if k % 2 else 'kamien3', (bx_, by_, bz_ + 0.5), (2.6, 2.2, 1.4), (rr.uniform(-0.35, 0.35), rr.uniform(-0.35, 0.35), rr.uniform(0, 1)))
    boxr('sadza', x0 - 0.06, x0 + 0.5, y0 + 1.0, y1 - 1.0, 2.4, 8.5)
    rubble((19.0, -51.0, 0.0), 7.5, 13, n=16, beams=0, h=1.7)
    rubble((11.0, -44.0, 0.0), 3.0, 14, n=6, beams=2)
    rubble((12.0, -57.5, -2.0), 4.5, 15, n=8)
    for k in range(5):  # big tower blocks rolled off
        box('kamien' if k % 2 else 'kamien3', (16 + k * 1.9 + rr.uniform(-0.5, 0.5), -46 - k * 2.2, 0.8),
            (2.2, 1.8, 1.5), (rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0, 3)))
    # the gate arch: the west half still springs from the west tower, the rest fell
    with place((0, gy, 0)):
        for k in range(4):
            a0, a1 = math.pi - math.pi * k / 9, math.pi - math.pi * (k + 1) / 9
            p0 = (5.0 * math.cos(a0), 9.5 + 5.0 * math.sin(a0))
            p1 = (5.0 * math.cos(a1), 9.5 + 5.0 * math.sin(a1))
            q0 = (6.4 * math.cos(a0), 9.5 + 6.4 * math.sin(a0))
            q1 = (6.4 * math.cos(a1), 9.5 + 6.4 * math.sin(a1))
            hull('kamien3', [(p[0], y, p[1]) for p in (p0, p1, q0, q1) for y in (-4.6, 4.6)])
            hull('kamien', [(p[0], y, p[1]) for p in (q0, q1, (q0[0], 16.5 - k * 0.6), (q1[0], 16.5 - k * 0.6)) for y in (-4.4, 4.4)])
        boxr('kamien', -5.0, -4.4, -4.6, 4.6, 0, 9.5)          # the jamb
    # voussoirs that fell lie at the passage's east edge, the burnt gate leaf flat by the west jamb (planks only)
    for k in range(4):
        box('kamien3', (3.4 + 0.4 * (k % 2), -47.0 + k * 1.9, 0.5), (1.5, 1.4, 1.0), (0.2, 0.1, 0.3 * k))
    with place((-2.0, -43.5, 0.05), rz=0.25):
        for k in range(6):
            L = 7.0 - (0.0, 0.8, 2.2, 0.4, 3.0, 1.2)[k]
            boxr('wegiel' if k % 2 else 'drewno', -2.7 + k * 0.9, -1.95 + k * 0.9, -3.5, -3.5 + L, 0, 0.35)
    # charred planks heap by the east tower (all along one direction)
    for k in range(4):
        beam('wegiel2', (5.4 + k * 0.6, -44.0, 0.3 + 0.2 * k), (5.6 + k * 0.6, -40.0, 0.2 + 0.1 * k), 0.3, 0.55)


# ---------------------------------------------------------------- town walls and corner towers
WALL_T, WALL_H = 2.6, 8.5


def wall_line(a, b_, seed, breaches=(), low=()):
    """Wall chunks from a to b (2D); breaches = (t0, t1) parts along 0..1 left open with rubble, low = (t0, t1)
    collapsed to half height."""
    rr = random.Random(seed)
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    L = d.length
    ang = math.atan2(d.y, d.x)
    n = max(1, int(L / 4.6))
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        tm = (t0 + t1) / 2
        if any(b0 <= tm <= b1 for b0, b1 in breaches):
            continue
        h = WALL_H + rr.uniform(-1.2, 0.4)
        if any(l0 <= tm <= l1 for l0, l1 in low):
            h = rr.uniform(2.0, 4.5)
        c = a + d * tm
        # local -y must face out of the town (away from the square)
        out_ = Vector((math.sin(ang), -math.cos(ang)))
        rot_ = ang if out_.dot(Vector((c.x, c.y))) > 0 else ang + math.pi
        with place((c.x, c.y, 0), rz=rot_):
            hl = L / n / 2 + 0.02
            boxr('kamien', -hl, hl, -WALL_T / 2, WALL_T / 2, 0, h)
            boxr('kamien2', -hl, hl, -WALL_T / 2 - 0.3, WALL_T / 2 + 0.3, -0.3, 1.2)
            if h > WALL_H - 0.6:
                # walkway parapet with merlons on the outer side (local -y faces out)
                boxr('kamien3', -hl, hl, -WALL_T / 2 - 0.15, -WALL_T / 2 + 0.75, h, h + 0.9)
                for u in (-hl / 2, hl / 2):
                    if rr.random() > 0.25:
                        boxr('kamien', u - 0.65, u + 0.65, -WALL_T / 2 - 0.15, -WALL_T / 2 + 0.75, h + 0.9, h + 2.2)
            if rr.random() < 0.35:
                boxr('sadza', -hl + 0.3, hl - 0.3, -WALL_T / 2 - 0.08, -WALL_T / 2, h - 3.0, h - 0.2)
    for b0, b1 in breaches:
        c = a + d * ((b0 + b1) / 2)
        rubble((c.x, c.y, 0), max(3.0, (b1 - b0) * L * 0.6), seed + int(b0 * 100), n=10, beams=0, h=1.2)


def round_tower(c, r, hs, seed, merl=False):
    """Hollow round corner tower: 12 wedge chunks with heights hs(i) (ragged when broken), ash floor inside."""
    rr = random.Random(seed)
    x, y = c
    n = 12
    ri = r - 1.6
    for i in range(n):
        h = hs(i, rr)
        if h <= 0.2:
            continue
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        pts = [(x + rad * math.cos(a), y + rad * math.sin(a), z) for a in (a0, a1) for rad in (ri, r) for z in (-0.3, h)]
        hull('kamien' if i % 4 else 'kamien2', pts)
        if merl and i % 2 == 0 and h > 10:
            pts = [(x + rad * math.cos(a), y + rad * math.sin(a), z) for a in (a0, a1) for rad in (r - 0.9, r + 0.1)
                   for z in (h, h + 1.6)]
            hull('kamien3', pts)
    cyl('kamien2', (x, y, -0.4), r + 0.6, 1.8, 12, r)
    cyl('popiol2', (x, y, 0), ri + 0.05, 0.6, 12)


def walls():
    global G
    G = 'mury'
    SW, SE, NE, NW = (-57.0, -50.0), (57.0, -50.0), (55.0, 52.0), (-57.0, 50.0)
    wall_line((-14.5, -50.0), (SW[0] + 4.5, -50.0), 101, low=((0.55, 0.75),))
    wall_line((14.5, -50.0), (SE[0] - 4.5, -50.0), 102, breaches=((0.25, 0.42),))
    wall_line((SW[0], SW[1] + 4.5), (NW[0], NW[1] - 4.5), 103, breaches=((0.47, 0.6),), low=((0.6, 0.72),))
    wall_line((NW[0] + 4.5, NW[1]), (NE[0] - 3.5, NE[1]), 104, breaches=((0.24, 0.33),), low=((0.62, 0.8),))
    wall_line((SE[0], SE[1] + 4.5), (NE[0], NE[1] - 4.5), 105, breaches=((0.68, 0.8),), low=((0.25, 0.4),))
    G = 'baszty'
    round_tower(SW, 5.2, lambda i, rr: 13.0 + rr.uniform(-0.3, 0.3), 111, merl=True)
    round_tower(SE, 5.2, lambda i, rr: 4.0 + 5.0 * abs(math.sin(i * 0.9)) + rr.uniform(0, 1.5), 112)
    round_tower(NW, 5.2, lambda i, rr: (11.0 if i < 6 else 4.0) + rr.uniform(-1.2, 1.2), 113)
    round_tower(NE, 5.2, lambda i, rr: rr.uniform(1.0, 3.2) if i % 3 else 0.0, 114)
    rubble((NE[0] - 2, NE[1] - 4, 0), 5.5, 115, n=10, beams=0)
    G = 'mury'
    # ash drifts banked against the walls, inside and outside
    for k, (x, y, L, W, h, rz) in enumerate((
            (-50, -42, 7, 3.5, 1.6, 1.57), (-50, 20, 9, 3.2, 1.8, 1.57), (-63, -20, 10, 4, 2.2, 1.57),
            (-30, 45, 8, 3, 1.6, 0.0), (20, 46, 10, 3.2, 1.8, 0.0), (10, 59, 12, 4.5, 2.6, 0.0),
            (50, 30, 8, 3.2, 1.7, 1.57), (62, -10, 10, 4, 2.4, 1.57), (34, -45, 7, 3, 1.4, 0.0),
            (-36, -45, 6, 3, 1.3, 0.0), (49, -30, 6, 3, 1.4, 1.57), (-64, 36, 8, 3.6, 2.0, 1.57))):
        ash_drift((x, y, 0), L, W, h, rz, 500 + k, ('popiol', 'popiol3', 'popiol2')[k % 3])


# ---------------------------------------------------------------- charred house shells
def house(cx, cy, rz, W, D, H, seed, gables=(1, 0), rafters=5, upper=False, cellar=False, chimney=False,
          collapse=None, plaster=False):
    """Roofless stone house shell. Local frame: front (door) faces -y. gables = (east, west): 1 whole, 0.5 broken,
    0 none. Rafters only on the front roof slope, parallel, from the ridge down to the eave."""
    rr = random.Random(seed)
    t = 1.1
    wm = 'tynk' if plaster else 'kamien'
    gh = D * 0.55
    with place((cx, cy, 0), rz=rz):
        # floor of ash inside
        boxr('popiol2', -W / 2 + t, W / 2 - t, -D / 2 + t, D / 2 - t, -0.2, 0.12)
        # front wall: door in the middle, a window on each side
        with place((0, -D / 2 + t / 2, 0)):
            wall_run(W, H, t, openings=((-1.8, 1.8, 0.0, 6.2), (-W / 2 + 2.0, -W / 2 + 4.2, 2.6, 5.4),
                                        (W / 2 - 4.2, W / 2 - 2.0, 2.6, 5.4)), seed=seed, m=wm,
                     broken=collapse if collapse and collapse[3] == 'f' else None)
            boxr('kamien3', -2.2, 2.2, -t / 2 - 0.15, t / 2 + 0.15, 6.2, 7.0)            # lintel
        # back wall: two windows
        with place((0, D / 2 - t / 2, 0), rz=math.pi):
            wall_run(W, H, t, openings=((-W / 4 - 1.1, -W / 4 + 1.1, 2.6, 5.4), (W / 4 - 1.1, W / 4 + 1.1, 2.6, 5.4)),
                     seed=seed + 1, m=wm, broken=collapse if collapse and collapse[3] == 'b' else None)
        # side walls with gables
        for sx, g in ((1, gables[0]), (-1, gables[1])):
            with place((sx * (W / 2 - t / 2), 0, 0), rz=sx * math.pi / 2):
                wall_run(D - 2 * t + 0.02, H, t, openings=((-1.1, 1.1, 2.6, 5.4),) if rr.random() < 0.6 else (),
                         seed=seed + 2 + sx, m=wm, plinth=None)
                if g:
                    # stone gable triangle (D across); a broken one keeps only its lower part
                    tops = [(-D / 2, H), (D / 2, H), (0, H + gh)] if g == 1 else \
                        [(-D / 2, H), (D * 0.15, H), (-D * 0.2, H + gh * 0.55), (-D / 2 + 1.0, H + gh * 0.35)]
                    hull(wm, [(u * sx, y, z) for (u, z) in tops for y in (-t / 2, t / 2)])
        boxr('kamien2', W / 2 - 0.4, W / 2 + 0.3, -D / 2 - 0.3, -D / 2 + 0.6, -0.3, 1.0)
        # quoins at the front corners
        for sx in (-1, 1):
            for k in range(int(H / 1.6)):
                z = 0.8 + k * 1.6
                boxr('kamien3', sx * W / 2 - (0.9 if sx > 0 else -0.9) - 0.6, sx * W / 2 - (0.9 if sx > 0 else -0.9) + 0.6,
                     -D / 2 - 0.12, -D / 2 + 0.4, z, z + 0.7) if k % 2 == 0 else None
        # ridge and front-slope rafters (when at least one gable stands whole)
        if (gables[0] == 1 or gables[1] == 1) and not upper:
            # (a house with upper-floor post stubs keeps no roof timbers: posts and rafters never overlap in view)
            gx = W / 2 - t / 2 if gables[0] == 1 else -W / 2 + t / 2
            if gables[0] == 1 and gables[1] == 1:
                beam('wegiel', (-W / 2 + 0.4, 0, H + gh - 0.2), (W / 2 - 0.4, 0, H + gh - 0.2), 0.7)
                xs = [-W / 2 + 1.6 + k * (W - 3.2) / max(1, rafters - 1) for k in range(rafters)]
            else:
                # the ridge broke: it slopes from the standing gable's top down to the floor (no rafters left)
                beam('wegiel', (gx, 0, H + gh - 0.3), (-gx * 0.55, 0.6, 0.6), 0.7)
                xs = []
            for k, x in enumerate(xs):
                f = (1.0, 0.65, 1.0, 0.4, 0.85, 0.7)[k % 6]
                ztop = H + gh - 0.65
                zlow = H - 0.15
                ya, yb = -0.45, (-D / 2 + 0.9 if upper else -D / 2 - 0.7)
                beam('wegiel' if k % 2 else 'belki', (x, ya, ztop), (x, ya + (yb - ya) * f, ztop + (zlow - ztop) * f), 0.5)
        # upper storey: charred timber post stubs on the front wall (posts only, on a sill plate between the
        # corner posts), different heights
        if upper:
            beam('belki', (-W / 2 + 0.6, -D / 2 + 0.5, H + 0.3), (W / 2 - 0.6, -D / 2 + 0.5, H + 0.3), 0.7)
            for k in range(5):
                x = -W / 2 + 0.6 + k * (W - 1.2) / 4
                hh = (4.5, 2.0, 3.4, 1.2, 4.0)[(k + seed) % 5]
                beam('wegiel', (x, -D / 2 + 0.5, H + 0.6), (x, -D / 2 + 0.5, H + 0.6 + hh), 0.6)
        # floor joist stubs out of the side walls
        for k in range(3):
            y = -D / 2 + 2.5 + k * (D - 5) / 2
            beam('wegiel2', (W / 2 - 1.2, y, H * 0.55), (W / 2 + 0.8, y, H * 0.55 - 0.15), 0.45)
        # fallen beams inside, all along x, side by side
        for k in range(2 + seed % 2):
            y = 1.2 + k * 1.3
            beam('wegiel' if k % 2 else 'belki', (-W / 2 + 2.0 + k, y, 0.3), (W / 2 - 3.0, y + 0.2, 1.4 + k * 0.6), 0.6)
        rubble((W / 4, D / 4, 0.1), 2.2, seed + 7, n=4, beams=0)
        ash_drift((-W / 4, D / 2 - t - 1.2, 0.1), W * 0.3, 1.8, 1.0, 0.0, seed + 9, 'popiol3')
        if cellar:
            # the cellar hatch fell in: a pit of glowing coal (imp nest)
            boxr('czern', W / 4 - 2.0, W / 4 + 2.0, -D / 4 - 1.4, -D / 4 + 1.4, 0.0, 0.14)
            ember_heap((W / 4, -D / 4, 0.1), 2.4, seed + 11, 6)
            light((W / 4, -D / 4, 1.6), 140)
        if chimney:
            boxr('cegla2', -W / 2 - 0.6, -W / 2 + 2.2, 1.0, 4.0, 0, H + gh + 2.5)
            boxr('cegla', -W / 2 - 0.9, -W / 2 + 2.5, 0.7, 4.3, H + gh + 2.5, H + gh + 3.3)
            boxr('sadza', -W / 2 - 0.5, -W / 2 + 2.1, 1.1, 3.9, H + gh + 3.3, H + gh + 3.4)


HOUSES = [
    # x, y, rz, W, D, H, seed, gables, rafters, upper, cellar, chimney, collapse, plaster, group
    (-40.0, -35.0, math.pi, 15.0, 11.0, 7.0, 201, (1, 0.5), 5, False, True, False, None, False, 'domy_zach'),
    (-40.0, -11.0, math.pi / 2, 14.0, 11.0, 7.5, 202, (1, 1), 6, True, False, False, None, True, 'domy_zach'),
    (-42.0, 15.0, math.pi / 2, 15.0, 11.0, 6.5, 203, (0.5, 1), 4, False, True, True, (-8, 0, 2.6, 'f'), False, 'domy_zach'),
    (-43.0, 37.0, 0.0, 13.0, 10.0, 6.5, 204, (1, 0), 4, True, False, False, (1, 7, 2.2, 'b'), True, 'domy_zach'),
    (38.0, -35.0, math.pi, 14.0, 11.0, 7.0, 205, (0.5, 1), 5, True, False, True, None, False, 'domy_wsch'),
    (41.0, 14.0, -math.pi / 2, 15.0, 11.0, 7.5, 206, (1, 1), 6, False, True, False, (-7.5, -2, 3.0, 'b'), False, 'domy_wsch'),
    (29.0, 33.0, -0.65, 13.0, 10.0, 6.5, 207, (1, 0.5), 4, False, False, False, None, True, 'domy_wsch'),
    (-17.0, -37.0, math.pi / 2, 11.0, 9.0, 6.0, 208, (0, 1), 3, False, False, False, (-5.5, -1, 2.0, 'f'), False, 'domy_zach'),
    (18.0, -36.0, -math.pi / 2, 11.0, 9.0, 6.0, 209, (1, 0), 3, True, True, False, None, True, 'domy_wsch'),
]


def houses():
    global G
    for (x, y, rz, W, D, H, seed, gab, raf, up, cel, chim, col, pl, grp) in HOUSES:
        G = grp
        house(x, y, rz, W, D, H, seed, gab, raf, up, cel, chim, col, pl)


# ---------------------------------------------------------------- the town hall with its belfry
def town_hall():
    global G
    G = 'ratusz'
    cx, cy = 0.0, 38.0
    W, D, H, t = 30.0, 13.0, 9.0, 1.4
    with place((cx, cy, 0)):
        boxr('popiol2', -W / 2 + t, W / 2 - t, -D / 2 + t, D / 2 - t, -0.2, 0.12)
        # arcade front: five piers, four round arches (the west one broken)
        with place((0, -D / 2 + t / 2, 0)):
            span = (W - 2 * 2.2) / 4
            for k in range(4):
                uc = -W / 2 + 2.2 + span * (k + 0.5)
                u0 = uc - span / 2 if k else -W / 2
                u1 = uc + span / 2 if k < 3 else W / 2
                arch_fill('kamien', u0, u1, uc, 2.4, 5.0, 2.2, H + (0.0 if k != 0 else -2.5), t, ring='kamien3', nseg=7,
                          keep=(lambda s: s < 4) if k == 0 else None)
            boxr('kamien3', -W / 2 + 2.2 + span, W / 2 - 9.0, -t / 2 - 0.2, t / 2 + 0.2, H - 0.6, H)
            for k in range(4):
                uc = -W / 2 + 2.2 + span * (k + 0.5)
                hull('sadza', [(uc - 1.6, -t / 2 - 0.07, 7.2), (uc + 1.6, -t / 2 - 0.07, 7.2), (uc - 0.6, -t / 2 - 0.07, H - 0.7),
                               (uc + 0.6, -t / 2 - 0.07, H - 0.7), (uc, -t / 2 + 0.05, 7.4)])
        with place((0, D / 2 - t / 2, 0), rz=math.pi):
            wall_run(W, H - 1.5, t, openings=((-9, -6.6, 2.8, 6.0), (-1.2, 1.2, 2.8, 6.0), (6.6, 9, 2.8, 6.0)), seed=301,
                     broken=(2, 14, 3.5))
        for sx in (-1, 1):
            with place((sx * (W / 2 - t / 2), 0, 0), rz=sx * math.pi / 2):
                wall_run(D - 2 * t + 0.02, H - (0 if sx < 0 else 3.5), t, openings=((-1.2, 1.2, 2.8, 6.0),), seed=302 + sx, plinth=None)
        # the belfry tower on the back wall's middle: 8 x 8, open arched belfry 15..21, no roof any more
        bx, by = 0.0, D / 2 - 1.0
        boxr('kamien', bx - 4, bx + 4, by - 4, by + 4, 0, 14.5)
        boxr('kamien2', bx - 4.4, bx + 4.4, by - 4.4, by + 4.4, -0.3, 1.5)
        boxr('kamien3', bx - 4.4, bx + 4.4, by - 4.4, by + 4.4, 14.5, 15.3)
        boxr('czern', bx - 1.0, bx + 1.0, by - 4.06, by - 3.7, 9.5, 12.5)
        for k, rzz in enumerate((0, math.pi / 2, math.pi, -math.pi / 2)):
            with place((bx, by, 15.3), rz=rzz):
                with place((0, -3.4, 0)):
                    arch_fill('kamien', -4.0, 4.0, 0.0, 1.9, 3.4, 1.9, 6.2 - (2.2 if k == 1 else 0.0), 1.2, ring='kamien3', nseg=6,
                              keep=(lambda s: s < 2) if k == 1 else None)
        boxr('popiol2', bx - 3.2, bx + 3.2, by - 3.2, by + 3.2, 15.3, 15.7)
        # charred bell-frame posts stand in the belfry corners (no beam across, nothing hangs)
        for sx in (-1, 1):
            for sy in (-1, 1):
                beam('wegiel', (bx + sx * 2.4, by + sy * 2.4, 15.6), (bx + sx * 2.4, by + sy * 2.4, 15.6 + (3.0 if sx * sy > 0 else 1.8)), 0.6)
        # steps up into the arcade
        boxr('kamien2', -W / 2 + 1, W / 2 - 1, -D / 2 - 1.6, -D / 2, -0.2, 0.45)
        rubble((-W / 2 + 4, -D / 2 - 3.0, 0), 3.0, 305, n=6, beams=2)
        ember_heap((6.0, 0.5, 0.1), 2.2, 306, 5)
        light((6.0, 0.5, 1.5), 130)


# ---------------------------------------------------------------- market square: paving, fountain, stalls, bell
SQ = (0.0, 0.0, 23.0)


def square_paving():
    global G
    G = 'bruk'
    cx, cy, r = SQ
    n = 40
    rings = [7.2, 11.0, 15.0, 19.0, r]
    prev = circle_loop(cx, cy, rings[0], 0.12, n)
    for k, rad in enumerate(rings[1:]):
        cur = circle_loop(cx, cy, rad, 0.12, n)
        strip('bruk', cur, prev, mats=lambda i, k=k: ('bruk', 'bruk2', 'bruk', 'kamien2')[(i * i * 3 + k * 7 + i * k) % 4] if (i * 7 + k * 3) % 13 else 'popiol2')
        prev = cur
    # kerb ring
    outer = circle_loop(cx, cy, r + 1.1, 0.3, n)
    inner = circle_loop(cx, cy, r, 0.3, n)
    strip('kraweznik', outer, inner, mats=lambda i: 'kraweznik' if i % 9 else 'kamien2')
    strip('kraweznik', circle_loop(cx, cy, r + 1.1, -0.2, n), outer)
    # main street paving from the gate to the square: slab rows, a few missing
    rr = random.Random(41)
    y = -46.0
    row = 0
    while y < -r + 0.5:
        l = rr.uniform(1.6, 2.2)
        x = -7.0 + (0.6 if row % 2 else 0.0)
        while x < 7.0:
            w = rr.uniform(1.8, 2.8)
            x1 = min(7.0, x + w)
            if rr.random() > 0.08:
                boxr(('bruk', 'bruk2', 'kamien2')[rr.randrange(3)], x + 0.06, x1 - 0.06, y + 0.06, y + l - 0.06, -0.1, 0.12 + rr.uniform(-0.03, 0.04))
            x = x1
        y += l
        row += 1
    for sx in (-1, 1):
        boxr('kraweznik', sx * 7.0 - 0.5, sx * 7.0 + 0.5, -46.0, -r + 1.0, -0.2, 0.3)
    # glowing ember cracks through the paving
    for k, (x, y, n) in enumerate(((-3, -38, 7), (4, -29, 6), (-14, -6, 8), (12, 10, 7), (-8, 15, 6), (16, -12, 6), (2, -16, 5),
                                   (-20, 6, 5))):
        ember_crack(x, y, n, 600 + k)
    for (x, y) in ((-3, -38), (12, 10), (-14, -6)):
        light((x, y, 1.0), 90)


def fountain():
    global G
    G = 'rynek'
    cx, cy, _ = SQ
    with place((cx, cy, 0)):
        rr = random.Random(51)
        cyl('kamien2', (0, 0, -0.2), 7.2, 0.6, 8, 7.0, (0, 0, math.pi / 8))
        for k in range(8):
            a = k * math.pi / 4
            if k == 3:
                # the cracked segment split in two, its halves tipped apart
                for s, d in ((-1, 0.25), (1, -0.3)):
                    with place((math.cos(a) * 6.0 + s * 1.3 * -math.sin(a), math.sin(a) * 6.0 + s * 1.3 * math.cos(a), 0), rz=a + math.pi / 2):
                        box('kamien', (0, 0, 0.75), (2.1, 1.0, 1.5), (d * 0.4, 0, d))
                continue
            with place((math.cos(a) * 6.0, math.sin(a) * 6.0, 0), rz=a + math.pi / 2):
                box('kamien', (0, 0, 0.85), (4.9, 1.0, 1.7))
                box('kamien3', (0, 0, 1.82), (5.0, 1.3, 0.28))
                if k % 3 == 1:
                    box('szczelina', (rr.uniform(-1.4, 1.4), 0, 1.97), (0.2, 1.32, 0.04), (0, 0, rr.uniform(-0.4, 0.4)))
        cyl('kamien2', (0, 0, 0.1), 5.4, 0.3, 8, None, (0, 0, math.pi / 8))
        # the column snapped: stump in the middle, the upper part and the bowl lie in the basin
        cyl('kamien3', (0, 0, 0.3), 1.6, 0.8, 8)
        cyl('kamien', (0, 0, 1.1), 1.2, 2.6, 8, 1.1)
        hull('kamien', [(1.1 * math.cos(a), 1.1 * math.sin(a), 3.7 + 0.9 * math.cos(a - 0.6)) for a in [i * math.pi / 4 for i in range(8)]]
             + [(1.1 * math.cos(a), 1.1 * math.sin(a), 3.0) for a in [i * math.pi / 4 for i in range(8)]])
        cyl('kamien', (-1.0, 2.0, 1.1), 1.05, 3.4, 8, 1.0, (math.pi / 2 - 0.25, 0, 0.5))
        cyl('kamien3', (2.4, -1.6, 0.4), 2.6, 0.9, 8, 3.0, (0.55, 0.25, 0))       # the toppled bowl, leaning on the rim
        cyl('kamien2', (2.4, -1.6, 0.4), 2.2, 0.95, 8, 2.6, (0.55, 0.25, 0))
        # ash and embers in the dry basin
        ash_drift((-2.6, -2.4, 0.3), 2.6, 1.4, 0.5, 0.6, 53, 'popiol3')
        ember_heap((-2.8, 1.2, 0.35), 2.0, 54, 6)
        ember_heap((1.5, 3.2, 0.35), 1.4, 55, 4)
        light((-2.0, 1.5, 2.0), 260)


def bell_fragments():
    """Pieces of the great bronze bell, cracked by the fire and half melted, lying west of the fountain."""
    global G
    G = 'rynek'
    prof = [(2.7, 0.0), (2.6, 0.45), (2.15, 1.3), (1.85, 2.4), (1.75, 3.4), (1.35, 4.1), (0.6, 4.4), (0.0, 4.45)]

    def shell(a0, a1, r0, r1, M, nseg, mats=('braz', 'patyna')):
        parts = []
        for i in range(nseg):
            b0 = a0 + (a1 - a0) * i / nseg
            b1 = a0 + (a1 - a0) * (i + 1) / nseg
            for j in range(r0, r1):
                pts = []
                for (r, z) in (prof[j], prof[j + 1]):
                    for b in (b0, b1):
                        for th in (0.0, 0.32):
                            rr_ = max(0.05, r - th)
                            pts.append((rr_ * math.cos(b), rr_ * math.sin(b), z - th * 0.3))
                parts.append((mats[0] if (i + j) % 3 else mats[1], [M @ Vector(p) for p in pts]))
        dz = 0.12 - min(p.z for _, ps in parts for p in ps)
        for m, ps in parts:
            hull(m, [p + Vector((0, 0, dz)) for p in ps])
        return dz
    # big piece: a 150-degree side of the bell, lying on its flank
    shell(0.0, 2.6, 0, 6, mtx((-12.0, 6.0, 2.55), (math.pi / 2 + 0.15, 0.0, 0.9)), 5)
    # the crown cap upside down, with its stubby lug
    M = mtx((-8.5, 11.0, 1.3), (math.pi - 0.2, 0.1, 0.4))
    dz = shell(0.0, 2 * math.pi, 4, 7, M, 8, ('patyna', 'braz'))
    hull('braz', [M @ Vector((sx * 0.4, sy * 0.25, z)) + Vector((0, 0, dz)) for sx in (-1, 1) for sy in (-1, 1) for z in (4.4, 5.3)])
    # a lip shard and smaller pieces
    shell(3.4, 4.6, 0, 3, mtx((-15.0, 1.5, 1.4), (1.3, 0.2, 2.2)), 3)
    shell(5.0, 5.7, 1, 4, mtx((-10.5, -2.5, 1.0), (1.2, -0.2, -0.6)), 2)
    # pools of bronze that melted and set again, with drips
    rr = random.Random(61)
    for k, (x, y, s) in enumerate(((-11.0, 3.5, 2.6), (-9.0, 8.0, 1.8), (-13.5, 8.5, 1.4), (-7.5, 3.0, 1.0))):
        pts = []
        for i in range(9):
            a = 2 * math.pi * i / 9
            d = s * rr.uniform(0.6, 1.1)
            pts.append((x + d * math.cos(a), y + d * 0.75 * math.sin(a), 0.14))
            pts.append((x + d * 0.8 * math.cos(a), y + d * 0.6 * math.sin(a), 0.32 + rr.uniform(0, 0.08)))
        hull('braz2' if k % 2 else 'braz', pts)
    for k in range(6):
        blob('braz2', (-12.0 + rr.uniform(-3, 4), 5.0 + rr.uniform(-3, 4), 0.3), (0.35, 0.3, 0.22), 70 + k, 6)


def stall_overturned(c, rz, seed, cloth='plotno'):
    rr = random.Random(seed)
    with place(c, rz=rz):
        # the counter lies on its back, its legs up in the air
        boxr('deski', -2.6, 2.6, -1.0, 1.0, 0.0, 0.35)
        for sx in (-1, 1):
            beam('drewno', (sx * 2.3, 0.6, 0.35), (sx * 2.3, 0.6, 2.3), 0.35)
        # the awning poles fell side by side, the cloth draped over the ground
        for k in range(2):
            beam('drewno', (-3.5, 2.0 + k * 1.2, 0.25), (3.2, 2.4 + k * 1.2, 0.3), 0.3)
        hull(cloth, [(x, y, z) for x, y in ((-3.4, 1.6), (3.0, 1.9), (-2.8, 4.6), (3.3, 4.4), (0.0, 4.9)) for z in (0.05, 0.5 if x == 0 else 0.25)])
        for k in range(3):
            crate((rr.uniform(-2.5, 2.5), -2.2 - rr.uniform(0, 1.4), 0.75), 1.5, rot=(rr.uniform(-0.4, 0.4), 0, rr.uniform(0, 3)))
        sack((3.6, -1.5, 0), 0.8, (1.2, 0, 0.6), seed + 1)
        for k in range(4):
            blob(('dzban', 'dzban2', 'worek')[k % 3], (rr.uniform(-3, 3), rr.uniform(-4.0, -2.0), 0.3), (0.4, 0.4, 0.3), seed + 5 + k, 6)


def stall_standing(c, rz, seed):
    rr = random.Random(seed)
    with place(c, rz=rz):
        for sx in (-1, 1):
            for sy, h in ((-1, 4.6), (1, 3.6)):
                beam('drewno', (sx * 2.8, sy * 1.6, 0), (sx * 2.8, sy * 1.6, h), 0.4)
        # rails along x on front and back only; the canopy torn to two strips (sloping, nothing dangles)
        beam('belki', (-3.0, -1.6, 4.6), (3.0, -1.6, 4.6), 0.35)
        beam('belki', (-3.0, 1.6, 3.6), (3.0, 1.6, 3.6), 0.35)
        for x0, x1, m in ((-3.1, -0.9, 'plotno2'), (0.9, 2.4, 'plotno')):
            hull(m, [(x, y, z + dz) for x in (x0, x1) for (y, z) in ((-2.0, 4.8), (1.9, 3.8)) for dz in (0, 0.08)])
        boxr('deski', -2.8, 2.8, -1.4, -0.2, 2.2, 2.5)
        boxr('drewno', -2.6, 2.6, -1.3, -1.1, 0, 2.2)
        for k in range(3):
            cyl('wiklina', (-1.8 + k * 1.6, -0.8, 2.5), 0.6, 0.6, 7, 0.75)
        crate((3.8, 0.0, 0.7), 1.4, 0.4)
        crate((3.6, -1.9, 0.65), 1.3, rot=(0.0, 0.2, 1.0))


def stall_collapsed(c, rz, seed):
    rr = random.Random(seed)
    with place(c, rz=rz):
        # the whole canopy came down on the goods: a lumpy cloth over them, poles sticking out on one side
        for k, (x, y, s) in enumerate(((-1.6, 0.0, 1.2), (1.2, 0.4, 1.0), (0.0, -0.8, 0.9), (2.4, -0.6, 0.7))):
            blob('worek' if k % 2 else 'deski', (x, y, s * 0.6), (s, s * 0.9, s * 0.7), seed + k, 8)
        hull('plotno3', [(x, y, 0.05) for x, y in ((-3.6, -2.4), (3.6, -2.2), (3.4, 2.4), (-3.4, 2.2))]
             + [(-1.6, 0.0, 1.85), (1.2, 0.4, 1.6), (0.0, -0.8, 1.5), (2.4, -0.6, 1.2)])
        for k in range(3):
            beam('drewno', (-3.0 + k * 2.6, 2.0, 0.6), (-3.2 + k * 2.6, 4.6, 0.15), 0.3)
        for k in range(5):
            shard((rr.uniform(-3.5, 3.5), rr.uniform(-4.0, -2.5), 0.12), 0.45, seed + 20 + k, 'dzban' if k % 2 else 'dzban2')
        jar_lying((3.6, -3.2, 0.7), seed)


def jar_lying(c, seed):
    cyl('dzban', c, 0.75, 1.6, 7, 0.45, (math.pi / 2, 0, 0.7))


def cart_overturned(c, rz, seed):
    with place(c, rz=rz):
        # a market handcart on its side: bed standing up as a wall, one wheel up, the shafts on the ground, parallel
        boxr('deski', -2.4, 2.4, -0.2, 0.2, 0.0, 2.6)
        boxr('belki', -2.4, 2.4, 0.2, 0.6, 0.1, 0.5)
        wheel((0.0, 0.9, 2.2), 1.4, (math.pi / 2, 0, 0), 'drewno', 6, 2)
        wheel((1.6, -2.4, 0.18), 1.4, (0, 0, 0), 'drewno', 6, 0)
        for sx in (-1, 1):
            beam('drewno', (sx * 1.0, 0.6, 0.2), (sx * 1.1, 4.2, 0.15), 0.3)
        for k in range(4):
            blob('worek' if k % 2 else 'wiklina', (-2 + k * 1.2, -1.4 - (k % 2), 0.4), (0.6, 0.5, 0.45), seed + k, 7)


def market():
    global G
    G = 'rynek'
    fountain()
    bell_fragments()
    G = 'rynek'
    stall_overturned((13.5, -10.0, 0.12), 0.6, 71)
    stall_standing((-14.5, -11.5, 0.12), -0.7, 72)
    stall_collapsed((15.0, 9.0, 0.12), 2.2, 73)
    cart_overturned((8.5, 17.0, 0.12), 0.3, 74)
    stall_overturned((-17.0, 14.5, 0.12), 2.5, 75, 'plotno2')
    # loose goods scattered about
    rr = random.Random(76)
    for k in range(6):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(10, 19)
        crate((d * math.cos(a), d * math.sin(a), 0.75), rr.uniform(1.2, 1.6), rot=(0, 0, rr.uniform(0, 3)))
    for k in range(5):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(9, 20)
        sack((d * math.cos(a), d * math.sin(a), 0.1), 0.8, (1.4, 0, rr.uniform(0, 3)), 80 + k)
    # a well-head on the square's south-west quarter (dry, with its burnt winch posts and no rope)
    wx, wy = 21.0, -17.0
    cyl('kamien', (wx, wy, -0.2), 2.4, 1.6, 10, 2.3)
    cyl('czern', (wx, wy, 1.3), 1.7, 0.12, 10)
    cyl('kamien3', (wx, wy, 1.4), 2.55, 0.3, 10)
    for sx in (-1, 1):
        beam('wegiel', (wx + sx * 2.1, wy, 1.6), (wx + sx * 2.1, wy, 3.4 + (0.8 if sx > 0 else 0)), 0.45)


# ---------------------------------------------------------------- the lone chimney stack
def chimney_stack():
    global G
    G = 'komin'
    cx, cy = 41.0, -12.0
    with place((cx, cy, 0), rz=math.pi / 2):
        # the house's footings, a hand high to knee high
        rr = random.Random(91)
        for (x0, x1, y0, y1) in ((-7.0, 7.0, -5.5, -4.4), (-7.0, 7.0, 4.4, 5.5), (-7.0, -5.9, -4.4, 4.4), (5.9, 7.0, -4.4, 4.4)):
            n = max(1, int(max(x1 - x0, y1 - y0) / 2.2))
            for k in range(n):
                if rr.random() < 0.15:
                    continue
                if x1 - x0 > y1 - y0:
                    a, b_ = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
                    boxr('kamien' if k % 2 else 'kamien2', a, b_, y0, y1, -0.2, rr.uniform(0.6, 2.4))
                else:
                    a, b_ = y0 + (y1 - y0) * k / n, y0 + (y1 - y0) * (k + 1) / n
                    boxr('kamien' if k % 2 else 'kamien2', x0, x1, a, b_, -0.2, rr.uniform(0.6, 2.4))
        boxr('popiol2', -5.9, 5.9, -4.4, 4.4, -0.2, 0.12)
        # the chimney on the back wall: breast with the hearth, the stack tapering up to 22, a corbelled cap
        bx, by = 0.0, 4.4
        boxr('kamien', bx - 3.4, bx + 3.4, by - 1.8, by + 1.4, -0.2, 7.5)
        boxr('czern', bx - 1.7, bx + 1.7, by - 1.86, by + 0.2, 0.1, 3.1)
        boxr('kamien3', bx - 2.3, bx + 2.3, by - 2.1, by - 1.5, 3.1, 3.7)
        ember_heap((bx, by - 0.9, 0.15), 1.5, 92, 5)
        light((bx, by - 2.2, 1.4), 170)
        hull('kamien', [(bx + sx * 3.4, by + sy, 7.5) for sx in (-1, 1) for sy in (-1.8, 1.4)]
             + [(bx + sx * 1.8, by + sy, 10.0) for sx in (-1, 1) for sy in (-1.0, 1.2)])
        hull('cegla', [(bx + sx * 1.8, by + sy, 10.0) for sx in (-1, 1) for sy in (-1.0, 1.2)]
             + [(bx + sx * 1.5, by + sy, 21.0) for sx in (-1, 1) for sy in (-0.8, 1.0)])
        for z in (13.0, 16.5, 19.5):
            boxr('cegla2', bx - 1.75, bx + 1.75, by - 1.05, by + 1.25, z, z + 0.35)
        boxr('cegla2', bx - 2.0, bx + 2.0, by - 1.3, by + 1.5, 21.0, 21.8)
        boxr('cegla', bx - 1.7, bx + 1.7, by - 1.0, by + 1.2, 21.8, 22.6)
        boxr('sadza', bx - 1.0, bx + 1.0, by - 0.3, by + 0.5, 22.6, 22.7)
        for (dx, z) in ((-0.9, 11.4), (0.6, 14.4), (-0.3, 18.0), (1.0, 20.0)):   # missing bricks
            boxr('czern', bx + dx - 0.35, bx + dx + 0.35, by - 0.94, by - 0.6, z, z + 0.4)
        hull('sadza', [(bx - 1.2, by - 1.0, 10.4), (bx + 1.2, by - 1.0, 10.4), (bx - 0.7, by - 0.82, 20.6), (bx + 0.7, by - 0.82, 20.6),
                       (bx - 1.2, by - 0.9, 10.4), (bx + 1.2, by - 0.9, 10.4)])
        # a ragged piece of the back wall still clings to the breast
        hull('kamien2', [(bx + 3.4, by - 0.5, 0), (bx + 6.8, by - 0.5, 0), (bx + 3.4, by + 0.6, 0), (bx + 6.8, by + 0.6, 0),
                         (bx + 3.4, by - 0.5, 6.6), (bx + 3.4, by + 0.6, 6.6), (bx + 5.2, by - 0.5, 3.4), (bx + 5.2, by + 0.6, 3.4),
                         (bx + 6.8, by - 0.5, 1.6), (bx + 6.8, by + 0.6, 1.6)])
        rubble((-3.0, -1.0, 0.1), 3.0, 93, n=6, beams=3)
        ash_drift((3.5, 1.0, 0.1), 3.0, 2.0, 1.0, 0.3, 94, 'popiol3')
    # a second lone stack further north, shorter (row of chimneys towards the east)
    with place((47.0, 34.0, 0)):
        boxr('kamien', -2.4, 2.4, -1.6, 1.6, -0.2, 6.0)
        boxr('czern', -1.2, 1.2, -1.66, 0.0, 0.1, 2.4)
        hull('cegla', [(sx * 1.4, sy, 6.0) for sx in (-1, 1) for sy in (-1.0, 1.0)] + [(sx * 1.2, sy, 13.5) for sx in (-1, 1) for sy in (-0.85, 0.85)])
        boxr('cegla2', -1.6, 1.6, -1.1, 1.1, 13.5, 14.2)
        ember_heap((0, -0.8, 0.15), 1.0, 95, 3)


# ---------------------------------------------------------------- loose ash, rubble and scorch across the town
def debris():
    global G
    G = 'zgliszcza'
    for k, (x, y, L, W, h, rz) in enumerate((
            (-28.0, -22.0, 5, 2.5, 1.0, 0.5), (27.0, -22.0, 6, 2.8, 1.1, -0.4), (-30.0, 22.0, 5, 2.4, 0.9, 1.0),
            (25.0, 25.0, 5, 2.6, 1.0, 2.0), (-24.0, 46.0, 6, 2.6, 1.0, 0.1), (48.0, -2.0, 5, 2.4, 1.0, 1.4),
            (-48.0, -24.0, 5, 2.4, 1.0, 1.6), (-12.0, -46.0, 4, 2.0, 0.8, 0.0))):
        ash_drift((x, y, 0), L, W, h, rz, 700 + k, ('popiol', 'popiol3')[k % 2])
    for k, (x, y, r, b) in enumerate(((-27.0, -40.0, 2.4, 2), (27.0, -42.0, 2.6, 0), (-46.0, 0.5, 2.2, 2), (46.0, 1.0, 2.0, 0),
                                      (-16.0, 46.0, 2.4, 2), (18.0, 46.0, 2.6, 2), (-31.0, 4.0, 1.8, 0))):
        rubble((x, y, 0), r, 720 + k, n=5, beams=b)
    for k, (x, y, n) in enumerate(((-32, -24, 5), (30, -26, 5), (-34, 30, 6), (24, 24, 5), (0, 26, 4), (-44, 4, 5), (44, 26, 4))):
        ember_crack(x, y, n, 740 + k, step=1.4, wid=0.26, z=0.06)
    for k, (x, y) in enumerate(((-30, 40), (35, 27), (-47, -24))):
        ember_heap((x, y, 0), 1.6, 760 + k, 5)
    light((-30, 40, 1.4), 120)
    light((-34, 30, 0.8), 70)


# ---------------------------------------------------------------- render-only context
def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    cx, cy, L = MOAT
    # ash ground with the moat's hole, the old road from the south to the bridge
    lip = stadium_loop(cx, cy, L, MOAT_R, 0.0)
    far = []
    for (x, y, _) in lip:
        a = math.atan2(y - cy, x - cx)
        k = 900 / max(abs(math.cos(a)), abs(math.sin(a)))
        far.append((cx + k * math.cos(a), cy + k * math.sin(a), 0.0))
    strip('c_ash', far, lip)
    road = [(0.0, -64.0), (-1.0, -90.0), (-6.0, -125.0), (-14.0, -170.0), (-20.0, -260.0)]
    for i in range(len(road) - 1):
        (x0, y0), (x1, y1) = road[i], road[i + 1]
        w0, w1 = 5.5 + i * 0.6, 5.5 + (i + 1) * 0.6
        poly('c_trail', [(x0 - w0, y0, 0.05), (x0 + w0, y0, 0.05), (x1 + w1, y1, 0.05), (x1 - w1, y1, 0.05)][::-1])
    # the knoll's dunes of ash, basalt crags, dead trees, ruined outskirts
    k = 0
    while k < 34:
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(90, 230)
        x, y = math.cos(a) * d * 1.1, math.sin(a) * d
        if y < -60 and abs(x + 6) < 26:
            continue
        ash_drift((x, y, 0), rr.uniform(25, 50), rr.uniform(9, 16), rr.uniform(3, 7), rr.uniform(0, 3), 3000 + k,
                  'c_ash2' if k % 2 else 'c_ash3')
        k += 1
    k = 0
    while k < 16:
        a = rr.uniform(0.3, math.pi - 0.3)
        d = rr.uniform(120, 260)
        x, y = math.cos(a) * d * 1.3, math.sin(a) * d
        rock('c_rock' if k % 2 else 'c_rock2', (x, y, 2), (rr.uniform(8, 16), rr.uniform(6, 12), rr.uniform(6, 15)), 3100 + k, 11, flat=0.3)
        k += 1
    for k in range(16):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(75, 150)
        x, y = math.cos(a) * d, math.sin(a) * d
        if y < -60 and abs(x + 6) < 22:
            continue
        limb('c_dead', (x, y, -0.5), (x + rr.uniform(-1, 1), y + rr.uniform(-1, 1), 9), 0.8, 0.3, 5)
        for j in range(3):
            aa = rr.uniform(0, 6.28)
            limb('c_dead', (x, y, 5 + j * 1.5), (x + 3 * math.cos(aa), y + 3 * math.sin(aa), 8 + j * 1.5), 0.3, 0.05, 4)
    for k in range(8):   # outskirts: low burnt wall stubs outside the town
        a = rr.uniform(0, 6.28)
        d = rr.uniform(78, 110)
        x, y = math.cos(a) * d, math.sin(a) * d
        if y < -55 and abs(x) < 30:
            continue
        with place((x, y, 0), rz=rr.uniform(0, 3)):
            boxr('c_ruin', -5, 5, -0.6, 0.6, 0, rr.uniform(1.5, 4))
            boxr('c_ruin', -5, -3.8, 0.6, 6, 0, rr.uniform(1, 3))
    # far ridges and the smoking volcano to the north
    for k in range(14):
        x = -1500 + k * 230 + rr.uniform(-60, 60)
        y = 1250 + rr.uniform(-150, 150)
        h = rr.uniform(90, 200)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), rr.uniform(180, 260), h, 6, 0.0, (0, 0, rr.uniform(0, 3)))
    VX, VY = 330.0, 1650.0
    cyl('c_volc', (VX, VY, -10), 520, 420, 12, 85)
    cyl('c_lava', (VX, VY, 407), 80, 4, 12, 72)
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.28 + rr.uniform(-0.08, 0.08)
        p0 = Vector((VX + 78 * math.cos(a), VY + 78 * math.sin(a), 404))
        p1 = Vector((VX + 330 * math.cos(a), VY + 330 * math.sin(a), 140 + rr.uniform(-30, 30)))
        beam('c_lava', p0, p1, 4.0, 10.0)
    for k in range(9):    # a leaning plume of soft overlapping puffs drifting west
        blob('c_smoke' if k % 2 else 'c_smoke2', (VX - k * 70 + rr.uniform(-15, 15), VY + 40 + k * 20, 460 + k * 45),
             (90 + k * 22, 80 + k * 18, 55 + k * 10), 3300 + k, 18)
    for (fx, fy, frz) in FIGS:
        with place((fx, fy, 0.12), rz=frz):
            # a cloaked traveller 5 studs tall (cloak = one tapered block, no arms sticking out)
            hull('c_man', [(sx * 1.15, sy * 0.7, 0.0) for sx in (-1, 1) for sy in (-1, 1)]
                 + [(sx * 0.75, sy * 0.45, 3.9) for sx in (-1, 1) for sy in (-1, 1)])
            box('c_man', (0, 0, 4.45), (0.85, 0.85, 1.0))


FIGS = [(-2.2, -66.0, 0.3), (-5.0, -14.0, 2.6)]
# ---------------------------------------------------------------- materials, objects, export, render
def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    if name.startswith('c_smoke'):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        vol = nt.nodes.new('ShaderNodeVolumePrincipled')
        vol.inputs['Color'].default_value = (*lin(ALLPAL[name]), 1)
        vol.inputs['Density'].default_value = 0.05
        nt.links.new(vol.outputs[0], o.inputs['Volume'])
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(ALLPAL[name])
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.9)
    p.inputs['Metallic'].default_value = METAL.get(name, 0.0)
    if name in EMIT:
        p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = EMIT[name]
    return m


def build_group(g, items, coll):
    out = bmesh.new()
    mats = sorted(items)
    for mi, mname in enumerate(mats):
        b = items[mname]
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        mp = {v: out.verts.new(v.co) for v in b.verts}
        for f in b.faces:
            try:
                nf = out.faces.new([mp[v] for v in f.verts])
                nf.material_index = mi
            except ValueError:
                pass
        b.free()
    xs = [v.co.x for v in out.verts]
    ys = [v.co.y for v in out.verts]
    zs = [v.co.z for v in out.verts]
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs))) if g != 'ctx' else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = (PREFIX if g != 'ctx' else 'ctx_') + g
    me = bpy.data.meshes.new(name)
    out.to_mesh(me)
    out.free()
    for mname in mats:
        me.materials.append(material(mname))
    ob = bpy.data.objects.new(name, me)
    ob.location = org
    coll.objects.link(ob)
    return ob


def marker(coll):
    me = bpy.data.meshes.new(REF + '__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    ob = bpy.data.objects.new(REF + '__ref', me)
    ob.location = (0, 0, 0.5)
    ob.hide_render = True
    coll.objects.link(ob)
    return ob


def tris(objs):
    return sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def setup_world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('dusk')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    cr = ramp.color_ramp
    stops = [(0.0, '#C08A64'), (0.05, '#94706A'), (0.16, '#5A5068'), (0.4, '#2E2C48'), (1.0, '#16172A')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.1


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 1
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.35'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 1.9
    sun.data.color = (1.0, 0.62, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(66), 0, math.radians(-40)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.25
    fill.data.color = (0.55, 0.65, 1.0)
    fill.rotation_euler = Euler((math.radians(40), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.6
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = SHOTS if VER != 'v01' else [
        ((30.0, -122.0, 30.0), (0.0, -12.0, 3.0), 24, 'PERSP'),        # (1) approach from the south over the bridge
        ((-84.0, -92.0, 74.0), (2.0, -4.0, 0.0), 24, 'PERSP'),       # (2) 3/4 game camera
        ((112.0, 96.0, 78.0), (-2.0, -6.0, 0.0), 24, 'PERSP'),         # (3) from the north-east, over the walls
        ((-5.0, -92.0, 5.2), (1.0, -44.0, 7.5), 24, 'PERSP'),          # (4) player eye on the approach road
        ((0.0, -2.0, 300.0), (0.0, -1.9999, 0.0), 0, 'ORTHO'),         # (5) top-down footprint (check)
    ]
    only = [int(c) for c in arg('--shots', '12345')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 215.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)




def model_v01():
    moat_bridge()
    gate()
    walls()
    houses()
    town_hall()
    square_paving()
    market()
    chimney_stack()
    debris()


if VER != 'v01':    # the later versions: their own kit and layout over the functions above
    for part in ('mur.py', 'v02.py'):
        exec(compile(open(os.path.join(HERE, part)).read(), os.path.join(HERE, part), 'exec'), globals())


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (model_v01 if VER == 'v01' else model_v02)()
    sc = bpy.context.scene
    model = bpy.data.collections.new('spalone_ruiny')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-20s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', len(LIGHTS), [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene() if VER == 'v01' else context_v02()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_group('ctx', BM['ctx'], ctxc)
        render_all()


main()
