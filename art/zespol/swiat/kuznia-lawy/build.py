"""Kuźnia przy Lawie v02 (swiat.kuznia-lawy): the Lava Forge of Spalone Pustkowia (lvl 45-70), a hunting ground.

The dwarves were arming a stone colossus here when the fire took the place. North of the channel an open forge court:
the great anvil with a white-hot blade on it before the Great Furnace, a smith's head of stone as large as a house (the
fire in its mouth, eyes for vents, a bronze moustache, a plaited beard, the chimney on its helm), a giant bellows either
side. The smith's face is the makers' sign and comes back on the gate's pylons, the towers and the sluice. In
the east the sluice tower and the crucible, whose melt runs past two flasks and half way round the iron casting floor (the
Elite's place); round it lie the colossus's half-made helm, axe and blade, by the road its shield. West of the ringed yard
the colossus on its cradle, one arm and a leg still off. v01 (a gabled hall) is in the git history.

Units: 1 Blender unit = 1 stud. Origin = centre of the forecourt at ground level; the approach road comes from -Y
(game +Z). Blender Z up, the GLB is Y up. One object per element group (kuznia_<group>), each with its own material
slots, object origin = bottom centre; the 1-stud marker cube `world_lava_forge_01__ref` sits at the scene origin.
The lava channel is sunk below 0 (lava at -2.0, bed -4.0): terrain must leave the strip x -66..62, y 11..25.4 open
(see WPISY.md).

    /tmp/bpyenv/bin/python build.py --ver v02 [--no-render] [--samples 24] [--shots 1234]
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
VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv
REF = 'world_lava_forge_01'
PREFIX = 'kuznia_'

PAL = {
    # basalt and dwarven stone
    'bazalt': '#2E2C31', 'bazalt2': '#3B383E', 'bazalt3': '#4A464C', 'plyty': '#57514D', 'plyty2': '#4B4643',
    'fuga': '#1E1B1C', 'kamien_k': '#6E655C', 'kamien_k2': '#5A524B', 'dach': '#34303A', 'dach2': '#2A2730',
    # metals
    'braz': '#A0703A', 'braz2': '#7A532C', 'rdza': '#7A4A32', 'rdza2': '#5C3A2A', 'zelazo': '#38353A',
    # lava, embers, glow
    'lawa': '#FF4E0C', 'lawa2': '#FF8A22', 'skorupa': '#2A1E1C', 'zar': '#FF4E12', 'zar_c': '#A8340E',
    'okno': '#FFB35C', 'ogien': '#FFB35C', 'plomien': '#FF8A2A', 'czern': '#120F10', 'olej': '#16141A',
    # slag, obsidian, ore
    'zuzel': '#3A3330', 'zuzel2': '#4E4440', 'obsydian': '#1A1620', 'obsydian2': '#2C2438', 'ruda': '#6E5A4E',
    'ruda2': '#A86A3A', 'wegiel': '#1E1A19', 'popiol': '#7A6756', 'stal': '#7C8088',
    # timber, leather
    'drewno': '#5A4434', 'belki': '#33261E', 'skora': '#93592F', 'skora2': '#6E4026',
    # golem
    'golem': '#6E6A64', 'golem2': '#585550', 'golem_m': '#46494F', 'runa_c': '#2A2422',
    # smoke
    'dym': '#4A4448', 'dym2': '#5C5458',
}
EMIT = {'lawa': 1.35, 'lawa2': 2.1, 'zar': 2.4, 'zar_c': 0.7, 'okno': 2.2, 'ogien': 2.6, 'plomien': 2.2}
ROUGH = {'stal': 0.4, 'obsydian': 0.15, 'obsydian2': 0.2, 'braz': 0.45, 'braz2': 0.5, 'zelazo': 0.6, 'golem_m': 0.55,
         'olej': 0.1, 'skora': 0.7}
METAL = {'stal': 0.35, 'braz': 0.6, 'braz2': 0.5, 'zelazo': 0.4, 'golem_m': 0.3}
CTX = {'c_ash': '#6E6862', 'c_ash2': '#5E5954', 'c_ash3': '#7C766F', 'c_rock': '#2E2C32', 'c_rock2': '#3C3940',
       'c_far': '#3A3446', 'c_far2': '#2E2A3A', 'c_volc': '#2A2426', 'c_lava': '#FF6A1F', 'c_smoke': '#3A353B',
       'c_smoke2': '#463F45', 'c_man': '#C22A22', 'c_crust': '#241A18'}
EMIT.update({'c_lava': 1.35})
ALLPAL = dict(PAL, **CTX)

R = random.Random(20261222)
LIGHTS = []
CH_Y0, CH_Y1 = 13.0, 23.0   # lava channel inner faces
CH_X0, CH_X1 = -66.0, 62.0  # channel ends (west weir, east sluice tower)
LAVA_Z = -2.0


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
    """with place(c, rz): build in local coordinates (k: their scale)."""

    def __init__(self, c, rz=0.0, rx=0.0, ry=0.0, k=1.0):
        self.M = mtx(c, (rx, ry, rz)) @ Matrix.Scale(k, 4)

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



# ---------------------------------------------------------------- shared small pieces
def wall(m, a, b_, th, h, seed, z0=0.0, broken=0.0, step=3.0, cap=None):
    """Straight wall a->b (2D), thickness th, height h; broken > 0 = jagged tops down to h*(1-broken)."""
    rr = random.Random(seed)
    a, b_ = Vector((a[0], a[1], 0)), Vector((b_[0], b_[1], 0))
    d = b_ - a
    L = d.length
    n = max(1, int(round(L / step)))
    u = d / L
    nv = Vector((-u.y, u.x, 0)) * th / 2
    hs = [h * (1 - broken * rr.uniform(0, 1)) for _ in range(n + 1)]
    for i in range(n):
        p0, p1 = a + d * (i / n), a + d * ((i + 1) / n)
        pts = []
        for p, hh in ((p0, hs[i]), (p1, hs[i + 1])):
            for s in (-1, 1):
                q = p + nv * s
                pts += [(q.x, q.y, z0), (q.x, q.y, z0 + hh)]
        hull(m, pts)
        if cap and not broken:
            cp = [((p + nv * s * 1.15).x, (p + nv * s * 1.15).y, z0 + h + dz) for p in (p0, p1) for s in (-1, 1)
                  for dz in (0, 0.5)]
            hull(cap, cp)


def chain(a, b_, sag, link=1.0, m='zelazo'):
    a, b_ = Vector(a), Vector(b_)
    L = (b_ - a).length + sag
    n = max(3, int(L / (link * 0.78)))
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append(a + (b_ - a) * t - Vector((0, 0, 4 * sag * t * (1 - t))))
    for i in range(n):
        beam(m, pts[i], pts[i + 1], 0.17, 0.5, roll=(math.pi / 2 if i % 2 else 0.0))


def flame(c, s=1.0):
    x, y, z = c
    cyl('plomien', (x, y, z), 0.6 * s, 1.8 * s, 5, 0.0)
    cyl('ogien', (x, y, z), 0.34 * s, 1.2 * s, 4, 0.0, (0, 0, 0.6))


def brazier(c, h=3.4):
    """Square dwarven pylon with a bronze fire bowl (no arm, nothing hanging)."""
    x, y, z = c
    boxr('kamien_k2', x - 1.1, x + 1.1, y - 1.1, y + 1.1, z, z + 0.6)
    boxr('kamien_k', x - 0.8, x + 0.8, y - 0.8, y + 0.8, z + 0.6, z + h)
    boxr('kamien_k2', x - 1.0, x + 1.0, y - 1.0, y + 1.0, z + h, z + h + 0.35)
    cyl('braz', (x, y, z + h + 0.35), 0.8, 0.9, 8, 1.4)
    cyl('zar', (x, y, z + h + 1.05), 1.2, 0.15, 8)
    flame((x, y, z + h + 1.1), 1.1)
    LIGHTS.append((tuple(XF @ Vector((x, y, z + h + 2.4))), 900, (1.0, 0.6, 0.3)))


def shard(m, c, h, r, seed, lean=0.25):
    rr = random.Random(seed)
    x, y, z = c
    pts = [(x + r * math.cos(a), y + r * math.sin(a), z - 0.3) for a in
           (rr.uniform(0, 2), rr.uniform(2.1, 4.1), rr.uniform(4.2, 6.2))]
    pts.append((x + rr.uniform(-lean, lean) * h, y + rr.uniform(-lean, lean) * h, z + h))
    hull(m, pts)


def ingots(c, nx, ny, nz, rz=0.0, m='braz', s=1.0):
    with place(c, rz=rz):
        for k in range(nz):
            for i in range(nx if k % 2 == 0 else ny):
                if k % 2 == 0:
                    hull(m, [(sx * 0.45 * s + (i - (nx - 1) / 2) * 1.05 * s, sy * 1.3 * s, k * 0.5 * s + sz * 0.5 * s)
                             for sx in (-1, 1) for sy in (-1, 1) for sz in (0, 1)] +
                         [])
                else:
                    hull(m, [(sx * 1.3 * s, sy * 0.45 * s + (i - (ny - 1) / 2) * 1.05 * s, k * 0.5 * s + sz * 0.5 * s)
                             for sx in (-1, 1) for sy in (-1, 1) for sz in (0, 1)])


# ================================================================ v02 =============================================
# What a player walks round (tools/kit/world_models.py `art_solids`): ('cyl', (x, y), r, z) or ('box' | 'ramp', x, y,
# z, yaw degrees), in the scene's own studs.
SOLIDS = []


def solid(x, y, z, yaw=0.0, kind='box'):
    SOLIDS.append((kind, x, y, z, yaw))


def solid_at(c, hx, hy, z, rz=0.0, kind='box'):
    SOLIDS.append((kind, (c[0] - hx, c[0] + hx), (c[1] - hy, c[1] + hy), z, math.degrees(rz)))


def solid_cyl(x, y, r_, z0, z1):
    SOLIDS.append(('cyl', (x, y), r_, (z0, z1)))


def frus(m, c, a, b_, h, ch=0.0):
    """Tapered block: foot size a, top size b_, height h; ch = the chamfer of its upright edges."""
    pts = []
    for (w, d), z in ((a, 0.0), (b_, h)):
        for sx in (-1, 1):
            for sy in (-1, 1):
                if ch:
                    pts += [(sx * (w / 2 - ch), sy * d / 2, z), (sx * w / 2, sy * (d / 2 - ch), z)]
                else:
                    pts.append((sx * w / 2, sy * d / 2, z))
    hull(m, [(c[0] + x, c[1] + y, c[2] + z) for x, y, z in pts])


def wedge(m, c, r0, r1, a0, a1, z0, z1, gap=0.15, jit=None):
    """A ring's slab (its joints parallel): between the radii and angles, no underside."""
    out = []
    n = 2 if (a1 - a0) * r1 > 5.5 else 1
    for r_ in (r0 + gap, r1 - gap):
        g = gap / r_
        row = [a0 + g + (a1 - a0 - 2 * g) * i / n for i in range(n + 1)]
        out.append([(c[0] + r_ * math.cos(t), c[1] + r_ * math.sin(t)) for t in row])
    loop = out[0] + out[1][::-1]
    dz = jit or (0.0, 0.0)
    top = [(x, y, z1 + dz[0] * (x - loop[0][0]) + dz[1] * (y - loop[0][1])) for x, y in loop]
    poly(m, top[::-1])
    strip(m, top[::-1], [(x, y, z0) for x, y in loop[::-1]])


def arc_band(m, c, r0, r1, a0, a1, z0, z1, n):
    """A raised band along an arc, no underside."""
    P = [[(c[0] + r_ * math.cos(a0 + (a1 - a0) * i / n), c[1] + r_ * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
         for r_ in (r0, r1)]
    I, O = P
    for i in range(n):
        poly(m, [(*I[i], z1), (*O[i], z1), (*O[i + 1], z1), (*I[i + 1], z1)])
        poly(m, [(*O[i], z1), (*O[i], z0), (*O[i + 1], z0), (*O[i + 1], z1)])
        poly(m, [(*I[i + 1], z1), (*I[i + 1], z0), (*I[i], z0), (*I[i], z1)])
    if abs(a1 - a0) < 6.2:
        poly(m, [(*I[0], z1), (*I[0], z0), (*O[0], z0), (*O[0], z1)])
        poly(m, [(*O[n], z1), (*O[n], z0), (*I[n], z0), (*I[n], z1)])


def ruin_wall(a, b_, h, seed, broken=0.5, th=1.8, z0=0.0, m='bazalt2', step=2.7, full=0.0):
    """A broken wall of coursed blocks: a plinth, columns stepping by whole courses (no saw teeth), coping where it
    still stands. `full`: the part (0 .. 1) at a's end that stands to its whole height."""
    rr = random.Random(seed)
    a, b_ = Vector((a[0], a[1])), Vector((b_[0], b_[1]))
    d = b_ - a
    rz = math.atan2(d.y, d.x)
    n = max(1, round(d.length / step))
    L = d.length / n
    course = 1.35
    top = max(2, round(h / course))
    k = top
    with place((a.x, a.y, z0), rz=rz):
        boxr('kamien_k2', -0.2, d.length + 0.2, -th / 2 - 0.35, th / 2 + 0.35, 0.0, 0.9)
        for i in range(n):
            if (i + 0.5) / n > full:
                low = max(1, round(top * (1 - broken)))
                k = min(top, max(low, k + rr.choice((-2, -1, -1, 0, 1, 1))))
            t = th + rr.uniform(-0.1, 0.1)
            hh = k * course
            low_z = 0.8 + max(1, round(top * (1 - broken))) * course * 0.62     # (lower than every broken column)
            low_z = min(low_z, hh - 0.4)
            u0, u1 = max(0.0, (i - 0.45) * L), (i + 0.55) * L if i < n - 1 else d.length
            boxr('bazalt3' if rr.random() < 0.3 else m, u0, u1, -t / 2 - 0.16, t / 2 + 0.16, 0.8, low_z)
            boxr(m if rr.random() < 0.75 else 'bazalt3', i * L, (i + 1) * L, -t / 2, t / 2, low_z, hh)
            if k == top:
                boxr('kamien_k', i * L + 0.05, (i + 1) * L - 0.05, -th / 2 - 0.3, th / 2 + 0.3, hh, hh + 0.55)
            elif rr.random() < 0.45:
                box('kamien_k2', ((i + rr.uniform(0.35, 0.65)) * L, 0, hh + 0.35), (1.3, th * 0.8, 0.8), (0, 0, rr.uniform(-0.3, 0.3)))
            if i % 2 == 0 and k > 2:
                solid_at(((a.x + math.cos(rz) * min(d.length, (i + 1) * L)), a.y + math.sin(rz) * min(d.length, (i + 1) * L)),
                         min(L, d.length / 2) + 0.1, th / 2 + 0.1, (z0 - 0.5, z0 + hh), rz)
            elif i % 2 == 0:
                solid_at(((a.x + math.cos(rz) * min(d.length, (i + 1) * L)), a.y + math.sin(rz) * min(d.length, (i + 1) * L)),
                         min(L, d.length / 2) + 0.1, th / 2 + 0.1, (z0 - 0.5, z0 + max(hh, 1.35)), rz)


def fire_bowl(c, s=1.0):
    x, y, z = c
    cyl('braz', (x, y, z), 0.75 * s, 0.9 * s, 8, 1.45 * s)
    cyl('zar', (x, y, z + 0.75 * s), 1.2 * s, 0.25 * s, 7)
    cyl('plomien', (x, y, z + 0.9 * s), 0.8 * s, 2.0 * s, 5, 0.0)
    cyl('ogien', (x + 0.45 * s, y - 0.3 * s, z + 0.9 * s), 0.42 * s, 1.3 * s, 4, 0.0)
    cyl('plomien', (x - 0.5 * s, y + 0.3 * s, z + 0.9 * s), 0.4 * s, 1.1 * s, 4, 0.0)
    LIGHTS.append((tuple(XF @ Vector((x, y, z + 2.4 * s))), 900, (1.0, 0.6, 0.3)))


def pedestal(c, h=3.4):
    """A tapered stone post with a bronze collar and a fire bowl."""
    x, y, z = c
    frus('kamien_k2', (x, y, z), (2.6, 2.6), (2.3, 2.3), 0.7, 0.4)
    frus('kamien_k', (x, y, z + 0.7), (1.9, 1.9), (1.4, 1.4), h - 0.7, 0.3)
    frus('braz2', (x, y, z + h - 0.9), (1.85, 1.85), (1.75, 1.75), 0.4, 0.3)
    frus('kamien_k2', (x, y, z + h), (1.7, 1.7), (2.2, 2.2), 0.45, 0.4)
    fire_bowl((x, y, z + h + 0.45), 0.85)
    p = XF @ Vector((x, y, z))
    solid_cyl(round(p.x, 2), round(p.y, 2), 1.25, p.z - 0.5, p.z + h + 1.2)


def mask(at, s, glow='zar'):
    """The dwarves' sign: a smith's face (brow, slanted eyes, nose, moustache, plaited beard) on a wall. `at(u, v, o)`:
    the wall's point across, up and out of it; s = its size (the brow 2 wide at 1)."""
    def pl(m, pts, o0, o1, k=0.82):
        cu = sum(p[0] for p in pts) / len(pts)
        cv = sum(p[1] for p in pts) / len(pts)
        hull(m, [at(u * s, v * s, o0 * s) for u, v in pts] +
             [at((cu + (u - cu) * k) * s, (cv + (v - cv) * k) * s, o1 * s) for u, v in pts])
    for sx in (-1, 1):
        pl('kamien_k', [(sx * 0.05, 0.55), (sx * 1.15, 0.85), (sx * 1.15, 1.2), (sx * 0.05, 0.95)], -0.1, 0.45)
        pl(glow, [(sx * 0.25, 0.34), (sx * 0.85, 0.52), (sx * 0.85, 0.68), (sx * 0.25, 0.56)], -0.1, 0.14, 1.0)
        pl('kamien_k', [(sx * 0.02, 0.0), (sx * 0.95, -0.42), (sx * 1.2, -0.18), (sx * 0.35, 0.2)], -0.1, 0.34)
        pl('kamien_k2', [(sx * 0.42, -0.45), (sx * 0.95, -0.62), (sx * 0.85, -1.75), (sx * 0.5, -1.9)], -0.1, 0.24)
    pl('kamien_k', [(-0.2, 0.7), (0.2, 0.7), (0.34, 0.05), (-0.34, 0.05)], -0.1, 0.62, 0.7)
    pl('kamien_k2', [(-0.36, -0.3), (0.36, -0.3), (0.3, -2.0), (0.0, -2.3), (-0.3, -2.0)], -0.1, 0.32)
    pl('braz', [(-0.4, -1.45), (0.4, -1.45), (0.38, -1.7), (-0.38, -1.7)], 0.0, 0.42, 1.0)


# ---------------------------------------------------------------- the entrance: two worked pylons, the wall beside them
GATE_X, GATE_Y = 11.4, -63.5


def entrance():
    global G
    G = 'brama'
    for sx in (-1, 1):
        w0, w1, zb, h = 4.9, 3.7, 1.7, 11.0

        def half(z):
            return (w0 + (w1 - w0) * (z - zb) / h) / 2

        with place((sx * GATE_X, GATE_Y, 0.0)):
            frus('kamien_k2', (0, 0, 0), (6.6, 6.6), (6.2, 6.2), 1.0, 0.7)
            frus('kamien_k', (0, 0, 1.0), (5.7, 5.7), (5.3, 5.3), 0.7, 0.6)
            frus('bazalt2', (0, 0, zb), (w0, w0), (w1, w1), h, 0.55)
            frus('braz2', (0, 0, zb + 1.3), (5.1, 5.1), (5.05, 5.05), 0.55, 0.6)
            frus('braz', (0, 0, zb + h - 1.1), (4.15, 4.15), (4.1, 4.1), 0.6, 0.6)
            frus('kamien_k', (0, 0, zb + h), (4.2, 4.2), (5.4, 5.4), 1.1, 0.7)
            frus('kamien_k2', (0, 0, zb + h + 1.1), (5.4, 5.4), (5.0, 5.0), 0.8, 0.7)
            fire_bowl((0, 0, zb + h + 1.9), 1.5)
            for turn in range(4):
                a = turn * math.pi / 2
                ca, sa = math.cos(a), math.sin(a)

                def at(u, z, o, ca=ca, sa=sa):
                    y = -half(z) - o
                    return (u * ca - y * sa, u * sa + y * ca, z)
                outer = (turn == 1 and sx < 0) or (turn == 3 and sx > 0)
                if turn in (0, 2):      # the front and the yard's side: the smith's face over a glowing seam
                    mask(lambda u, v, o: at(u, 9.6 + v, o), 1.15)
                    zs = (3.7, 5.0, 6.0, 6.9)
                    for i in range(3):
                        u0, u1 = (0.5 if i % 2 else -0.5), (-0.5 if i % 2 else 0.5)
                        hull('zar', [at(u + d, z, o) for u, z in ((u0, zs[i]), (u1, zs[i + 1])) for d in (-0.17, 0.17)
                                     for o in (-0.2, 0.1)])
                    for s in (-1, 1):   # the panel's raised frame
                        hull('kamien_k2', [at(s * 1.25 + d, z, o) for z in (3.6, 6.9) for d in (-0.2, 0.2) for o in (-0.2, 0.22)])
                elif not outer:         # towards the road: three upright glowing slots between raised strips
                    for u in (-0.95, 0.0, 0.95):
                        hull('zar', [at(u + d, z, o) for z in (4.0, 8.8 if u == 0 else 7.6) for d in (-0.16, 0.16) for o in (-0.2, 0.08)])
                    for u in (-1.45, -0.48, 0.48, 1.45):
                        hull('kamien_k2', [at(u + d, z, o) for z in (3.6, 9.4) for d in (-0.17, 0.17) for o in (-0.2, 0.26)])
        solid_at((sx * GATE_X, GATE_Y), 3.15, 3.15, (-0.5, 1.7))
        solid_at((sx * GATE_X, GATE_Y), 2.45, 2.45, (1.7, 15.5))
    G = 'mur'
    ruin_wall((-14.8, GATE_Y), (-36.0, GATE_Y), 6.8, 121, 0.7, 1.7, full=0.3)
    ruin_wall((14.8, GATE_Y - 0.5), (26.0, GATE_Y - 2.5), 6.8, 122, 0.6, 1.7, full=0.35)
    for sx in (-1, 1):
        pedestal((sx * 9.3, -43.5, 0.0), 4.0)


# ---------------------------------------------------------------- the yard: ringed paving round the smiths' ring
PX, PY = -2.0, -14.0
EX, EY, ER = 26.0, -38.5, 15.0


def plaza():
    global G
    G = 'dziedziniec'
    rr = random.Random(11)
    c = (PX, PY)

    def taken(x, y, m=0.0):
        return ((x - EX) ** 2 + (y - EY) ** 2 < (17.6 + m) ** 2 or y > 3.0 - m and abs(x) < 9.0 + m and y > 3.6 or y > 9.6 - m
                or x > 27.6 - m and y > -21.5 or (x + 44) ** 2 + (y + 14) ** 2 < 16.5 ** 2)
    # the bed under the joints: dark, inside the slabs' rim
    n = 40
    loop = []
    for i in range(n):
        a = 2 * math.pi * i / n
        r_ = 24.2
        while r_ > 12 and taken(c[0] + r_ * math.cos(a), c[1] + r_ * math.sin(a), 0.9):
            r_ -= 0.4
        loop.append((c[0] + r_ * math.cos(a), c[1] + r_ * math.sin(a), 0.08))
    poly('fuga', loop)
    rings = ((3.4, 7.6, 9), (7.6, 11.2, 14), (13.0, 17.0, 20), (17.0, 21.0, 25), (21.0, 25.2, 29))
    tones = ('plyty', 'plyty', 'plyty2', 'bazalt3')
    for ri, (r0, r1, k) in enumerate(rings):
        off = rr.uniform(0, 1)
        for i in range(k):
            a0, a1 = 2 * math.pi * (i + off) / k, 2 * math.pi * (i + 1 + off) / k
            am = (a0 + a1) / 2
            x, y = c[0] + (r0 + r1) / 2 * math.cos(am), c[1] + (r0 + r1) / 2 * math.sin(am)
            if any(taken(c[0] + q * math.cos(t), c[1] + q * math.sin(t), 0.2) for q in (r0, r1) for t in (a0, am, a1)):
                continue
            if ri == 4 and rr.random() < 0.2 or ri == 3 and rr.random() < 0.05:
                continue
            re = r1 - (rr.uniform(0.3, 1.8) if ri == 4 else 0)
            top = rr.uniform(0.32, 0.5)
            wedge(rr.choice(tones), c, r0, re, a0, a1, 0.02, top, 0.16, (rr.uniform(-0.012, 0.012), rr.uniform(-0.012, 0.012)))
            if ri in (2, 3) and rr.random() < 0.16:       # heat in a joint
                da = 0.2 / r0
                hull('zar_c', [(c[0] + q * math.cos(a0 + s * da), c[1] + q * math.sin(a0 + s * da), z)
                               for q in (r0 + 0.3, r1 - 0.3) for s in (-1, 1) for z in (0.05, 0.22)])
    for x, y, w, rz in ((-20.0, -42.5, 3.2, 0.3), (-24.4, -38.0, 2.6, 1.0), (-13.0, -45.0, 2.8, 0.7), (-16.0, -50.0, 2.2, 0.2), (-29.0, 4.4, 2.8, 0.5), (-31.4, 0.4, 2.2, 1.1),
                        (-12.4, -53.4, 2.6, 1.2), (12.6, -53.6, 2.4, 0.4), (16.4, 7.0, 3.0, 0.2), (21.4, 6.2, 2.4, 0.9), (26.2, 2.4, 2.2, 0.5), (-34.0, -52.5, 2.6, 0.2),
                        (-10.8, -57.8, 2.0, 0.1), (58.0, -6.0, 2.8, 0.6)):
        t = rr.uniform(0.26, 0.4)
        box(rr.choice(tones), (x, y, t / 2 - 0.05), (w, w * rr.uniform(0.7, 1.0), t + 0.1), (rr.uniform(-0.02, 0.02), rr.uniform(-0.02, 0.02), rz))
    # the smiths' ring: molten iron in a groove between two bronze hoops, bridged by the road's sill stones
    for a0, a1 in ((-1.32, 1.42), (1.82, 4.5)):
        arc_band('lawa', c, 11.75, 12.45, a0, a1, 0.0, 0.2, 14)
        arc_band('braz', c, 11.2, 11.75, a0, a1, 0.0, 0.52, 14)
        arc_band('braz2', c, 12.45, 13.0, a0, a1, 0.0, 0.52, 14)
    for a0, a1 in ((1.42, 1.82), (4.5, 4.96)):
        wedge('kamien_k', c, 11.2, 13.0, a0, a1, 0.0, 0.5, 0.1)
    # the middle: a bronze plate with an anvil cast on it
    cyl('braz2', (*c, 0.0), 3.2, 0.5, 14)
    cyl('zelazo', (*c, 0.45), 2.7, 0.15, 14)
    with place((c[0], c[1], 0.6)):
        for pts in (((-1.1, -1.5), (1.1, -1.5), (0.8, -1.0), (-0.8, -1.0)), ((-0.5, -1.0), (0.5, -1.0), (0.6, 0.0), (-0.6, 0.0)),
                    ((-1.5, 0.0), (0.9, 0.0), (1.9, 0.75), (0.9, 0.85), (-1.5, 0.85))):
            hull('braz', [(x, y, z) for x, y in pts for z in (0.0, 0.14)])
    # the road in: three courses of worn slabs from outside the gate to the yard
    y = -73.0
    j = 0
    while y < -38.6:
        L = rr.uniform(3.0, 4.2)
        for i in (-1, 0, 1):
            if rr.random() < 0.06 or (abs(i * 3.7) < 9 and math.hypot(i * 3.7 - PX, y + L - PY) < 25.0):
                continue
            t = rr.uniform(0.3, 0.46)
            box(rr.choice(tones), (i * 3.7 + rr.uniform(-0.1, 0.1), y + L / 2 + rr.uniform(-0.2, 0.2), t / 2 - 0.05),
                (3.4, L - 0.35, t + 0.1), (rr.uniform(-0.012, 0.012), rr.uniform(-0.012, 0.012), rr.uniform(-0.05, 0.05)))
        if j % 2 == 0:
            for sx in (-1, 1):
                if abs(y - GATE_Y) > 5 and not (sx > 0 and y > -56):
                    box('kamien_k2', (sx * 6.3, y + 1.6, 0.4), (1.0, 2.6, 0.9), (0, 0, rr.uniform(-0.12, 0.12)))
        y += L
        j += 1


# ---------------------------------------------------------------- the lava channel, sluice tower, bridge
def channel():
    global G
    G = 'kanal'
    rr = random.Random(21)
    x0, x1 = CH_X0, CH_X1
    boxr('bazalt', x0, x1, CH_Y0 - 0.2, CH_Y1 + 0.2, -4.4, -3.8)
    for y0, y1 in ((CH_Y0 - 2.2, CH_Y0), (CH_Y1, CH_Y1 + 2.2)):
        boxr('bazalt2', x0, x1, y0, y1, -4.2, -0.05)
    boxr('lawa', x0, x1 + 0.5, CH_Y0, CH_Y1, LAVA_Z - 0.6, LAVA_Z)
    for k in range(12):
        y = rr.uniform(CH_Y0 + 1.2, CH_Y1 - 1.2)
        xa = rr.uniform(x0, x1 - 18)
        beam('lawa2', (xa, y, LAVA_Z), (xa + rr.uniform(8, 18), y + rr.uniform(-1, 1), LAVA_Z), 0.3, rr.uniform(0.4, 0.9))
    for k in range(34):
        x = rr.uniform(x0 + 2, x1 - 2)
        y = rr.uniform(CH_Y0 + 0.8, CH_Y1 - 0.8)
        s = rr.uniform(0.8, 2.2)
        hull('skorupa', [(x + s * rr.uniform(0.7, 1.3) * math.cos(a), y + s * rr.uniform(0.5, 1.0) * math.sin(a), LAVA_Z + dz)
                         for a in (0.3, 1.5, 2.7, 3.9, 5.1) for dz in (-0.1, 0.3)])
    # coping on both banks; every fifth stone a taller bollard with a bronze cap
    x, i = x0, 0
    while x < x1 - 0.5:
        L = rr.uniform(3.2, 4.2)
        xe = min(x + L, x1)
        for sy, y0, y1 in ((-1, CH_Y0 - 2.6, CH_Y0 + 0.25), (1, CH_Y1 - 0.25, CH_Y1 + 2.6)):
            if x < 9.4 and xe > -9.4 or sy < 0 and x > 33:
                continue
            tall = i % 5 == 2
            box('kamien_k' if rr.random() < 0.65 else 'kamien_k2', ((x + xe) / 2, (y0 + y1) / 2, 0.4 + (0.35 if tall else rr.uniform(-0.04, 0.04))),
                (xe - x - 0.14, y1 - y0, 0.9 + (0.7 if tall else 0)), (0, 0, rr.uniform(-0.02, 0.02)))
            if tall:
                frus('braz2', ((x + xe) / 2, (y0 + y1) / 2, 1.5), (xe - x - 0.7, y1 - y0 - 0.6), (xe - x - 1.5, y1 - y0 - 1.4), 0.5)
        x += L
        i += 1
    for k in range(14):
        side = 1 if k % 2 else -1
        x = rr.uniform(x0 + 4, x1 - 34)
        if -45 < x < 14:
            continue
        y = (CH_Y1 + 3.8) if side > 0 else (CH_Y0 - 3.8)
        for j in range(3):
            shard('obsydian' if j % 2 else 'obsydian2', (x + rr.uniform(-1.4, 1.4), y + side * rr.uniform(0, 2), 0.2),
                  rr.uniform(1.0, 2.8), rr.uniform(0.4, 0.8), 700 + k * 7 + j)
    # west end: the weir between two posts
    boxr('kamien_k2', x0 - 0.8, x0 + 1.2, CH_Y0, CH_Y1, -4.0, LAVA_Z - 0.4)
    beam('lawa2', (x0 + 1.4, (CH_Y0 + CH_Y1) / 2, LAVA_Z + 0.02), (x0 - 1.6, (CH_Y0 + CH_Y1) / 2, LAVA_Z - 1.6), 0.4, 7.0)
    for y in (CH_Y0 - 1.4, CH_Y1 + 1.4):
        frus('kamien_k2', (x0, y, 0), (3.8, 3.8), (3.4, 3.4), 0.9, 0.5)
        frus('kamien_k', (x0, y, 0.9), (2.9, 2.9), (2.4, 2.4), 3.0, 0.4)
        frus('braz2', (x0, y, 3.1), (2.75, 2.75), (2.7, 2.7), 0.45, 0.4)
        frus('kamien_k2', (x0, y, 3.9), (2.6, 2.6), (3.2, 3.2), 0.6, 0.5)
        fire_bowl((x0, y, 4.5), 0.9)
        solid_at((x0, y), 1.6, 1.6, (-1.0, 4.5))
    for ys in ((CH_Y0 - 2.4, CH_Y0), (CH_Y1, CH_Y1 + 2.4)):
        solid((x0 - 0.5, -7.5), ys, (-4.4, 0.8))
        solid((7.5, x1), ys, (-4.4, 0.8))
    sluice(rr)
    bridge()


def sluice(rr):
    """East: the sluice tower, a lava cistern on top, the bronze gate with its wheel, the fall into the channel."""
    global G
    G = 'sluza'
    tx0, tx1, ty0, ty1 = 62.0, 69.0, 6.0, 30.0
    yc = (CH_Y0 + CH_Y1) / 2
    cx, cy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
    hull('bazalt2', [(x, y, z) for x in (tx0, tx1) for y in (ty0, ty1) for z in (-4.2, 1.0)] +
         [(x, y, 18.4) for x in (tx0 + 0.9, tx1 - 0.3) for y in (ty0 + 0.9, ty1 - 0.9)])
    boxr('kamien_k', tx0 - 0.6, tx1 + 0.6, ty0 - 0.6, yc - 5.0, 0.0, 1.8)
    boxr('kamien_k', tx0 - 0.6, tx1 + 0.6, yc + 5.0, ty1 + 0.6, 0.0, 1.8)

    def west(u, z, o):       # the tower's west face: u from its middle
        return (tx0 + 0.9 * max(0.0, z - 1.0) / 17.4 - o, yc + u, z)

    def south(u, z, o):
        return (cx + u, ty0 + 0.9 * max(0.0, z - 1.0) / 17.4 - o, z)
    for u in (-10.6, -4.6, 4.6, 10.6):
        hull('kamien_k2', [west(u + d, z, o) for d in (-0.9, 0.9) for z in (1.6, 18.4) for o in (-0.3, 0.65)])
    for s in (-1, 1):       # a glowing seam between the buttresses, a smith's face over it
        zs = (3.0, 5.2, 7.0, 9.4)
        for i in range(3):
            u0, u1 = (0.7, -0.7) if i % 2 else (-0.7, 0.7)
            hull('zar', [west(s * 7.6 + u + d, z, o) for u, z in ((u0, zs[i]), (u1, zs[i + 1])) for d in (-0.22, 0.22) for o in (-0.3, 0.12)])
        mask(lambda u, v, o, s=s: west(s * 7.6 - u, 14.2 + v, o), 1.7)
    for u in (-2.6, 2.6):
        hull('kamien_k2', [south(u + d, z, o) for d in (-0.7, 0.7) for z in (1.6, 18.4) for o in (-0.3, 0.6)])
    mask(lambda u, v, o: south(u, 13.2 + v, o), 1.5)
    # crown: a cornice, the cistern's lip, stepped merlons
    boxr('kamien_k', tx0 + 0.1, tx1 + 0.4, ty0 + 0.1, ty1 - 0.1, 18.4, 19.6)
    boxr('braz2', tx0 + 0.4, tx1 + 0.1, ty0 + 0.4, ty1 - 0.4, 19.6, 20.1)
    for y0, y1 in ((ty0 + 0.6, ty0 + 3.6), (ty1 - 3.6, ty1 - 0.6)):
        boxr('kamien_k', tx0 + 0.6, tx1 - 0.2, y0, y1, 20.1, 23.0)
        boxr('kamien_k2', tx0 + 1.4, tx1 - 1.0, y0 + 0.6, y1 - 0.6, 23.0, 24.4)
    for y in (12.0, 24.0):
        boxr('kamien_k2', tx0 + 0.6, tx0 + 1.8, y - 1.2, y + 1.2, 20.1, 21.6)
    boxr('lawa', tx0 + 1.8, tx1 - 1.2, ty0 + 3.6, ty1 - 3.6, 20.0, 20.8)
    # the outlet: its frame, the raised bronze gate, the wheel that lifts it
    boxr('czern', tx0 - 0.1, tx0 + 0.6, yc - 3.0, yc + 3.0, 2.0, 6.6)
    boxr('kamien_k', tx0 - 1.1, tx0 + 0.6, yc - 3.7, yc + 3.7, 6.5, 7.5)
    for s in (-1, 1):
        hull('zelazo', [west(s * 3.35 + d, z, o) for d in (-0.35, 0.35) for z in (2.0, 12.6) for o in (-0.3, 0.8)])
    hull('braz', [west(u, z, o) for u in (-3.0, 3.0) for z in (7.5, 11.6) for o in (-0.2, 0.4)])
    for z in (8.4, 10.4):
        hull('braz2', [west(u, zz, o) for u in (-2.95, 2.95) for zz in (z, z + 0.5) for o in (0.2, 0.62)])
    wz = 15.4
    for k in range(12):
        a, b_ = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
        hull('braz', [west(r_ * math.cos(t), wz + r_ * math.sin(t), o) for t in (a, b_) for r_ in (2.0, 2.5) for o in (0.5, 0.95)])
    for k in range(5):
        a = 2 * math.pi * k / 5 + 0.3
        beam('braz2', west(0.3 * math.cos(a), wz + 0.3 * math.sin(a), 0.72), west(2.1 * math.cos(a), wz + 2.1 * math.sin(a), 0.72), 0.3, 0.4)
    hull('zelazo', [west(0.6 * math.cos(t), wz + 0.6 * math.sin(t), o) for t in [k * math.pi / 4 for k in range(8)] for o in (-0.3, 1.2)])
    beam('lawa2', (tx0 + 0.2, yc, 3.6), (tx0 - 2.2, yc, LAVA_Z + 0.4), 1.0, 5.4)
    beam('lawa', (tx0 - 0.4, yc, 2.6), (tx0 - 3.4, yc, LAVA_Z + 0.2), 0.6, 6.4)
    for k in range(5):
        blob('skorupa', (tx0 - 3 - k * 1.3, yc + rr.uniform(-3, 3), LAVA_Z + 0.1), (1.0, 0.8, 0.3), 800 + k, 8)
    for k in range(6):
        rock('bazalt' if k % 2 else 'bazalt3', (tx1 + 2.5 + rr.uniform(0, 3), ty0 - 2 + k * 5.0, 0.0),
             (rr.uniform(3.5, 5.5), rr.uniform(3, 4.5), rr.uniform(7, 15)), 900 + k, 12, 0.3)
    # the low outlet south and the raised sluice to the ladle basin on the crucible's platform
    boxr('kamien_k', 63.0, 67.0, ty0 - 0.9, ty0 + 0.4, 5.0, 6.0)
    boxr('czern', 63.4, 66.6, ty0 - 0.25, ty0 + 0.4, 2.9, 5.0)
    boxr('kamien_k', 63.2, 66.8, ty0 - 1.6, ty0, 0.0, 2.9)
    xa, xb, ya = 66.0, 57.4, 4.3
    hull('kamien_k', [(x, ya + sy * 1.3, z) for x in (xa, xb) for sy in (-1, 1) for z in (0.0, 3.3)])
    hull('lawa', [(x, ya + sy * 0.55, z) for x in (xa, xb) for sy in (-1, 1) for z in (3.1, 3.5)])
    for sy in (-1, 1):
        boxr('kamien_k2', xb, xa, ya + sy * 1.05 - 0.3, ya + sy * 1.05 + 0.3, 3.3, 3.9)
    solid((tx0 - 0.5, tx1 + 0.5), (ty0 - 0.5, ty1 + 0.5), (-4.2, 23.0))
    solid((xb, xa), (ya - 1.4, ya + 1.4), (-0.5, 3.9))


def bridge():
    global G
    G = 'most'
    bx = 7.5
    yc = (CH_Y0 + CH_Y1) / 2
    hs = 5.0
    N = 8

    def za(y):
        t = (y - yc) / hs
        return LAVA_Z + 2.9 * math.sqrt(max(0.0, 1 - t * t)) + 0.2
    for i in range(N):
        ya, yb = CH_Y0 + (CH_Y1 - CH_Y0) * i / N, CH_Y0 + (CH_Y1 - CH_Y0) * (i + 1) / N
        hull('bazalt3', [(sx * bx, y, z) for sx in (-1, 1) for y, zz in ((ya, za(ya)), (yb, za(yb))) for z in (zz, 1.0)])
        for sx in (-1, 1):
            hull('kamien_k', [(sx * (bx + dx), y, z) for dx in (-0.1, 0.35) for y, zz in ((ya, za(ya)), (yb, za(yb)))
                              for z in (zz, zz + 0.9)])
    for y0, y1 in ((CH_Y0 - 3.0, CH_Y0), (CH_Y1, CH_Y1 + 2.4)):
        boxr('bazalt3', -bx, bx, y0, y1, -4.0, 1.0)
    boxr('kamien_k2', -bx - 0.3, bx + 0.3, CH_Y0 - 3.0, CH_Y1 + 2.4, 1.0, 1.75)
    rr = random.Random(22)
    for j in range(6):
        y = CH_Y0 - 2.7 + j * 2.52
        for i in range(3):
            boxr(rr.choice(('plyty', 'plyty2', 'bazalt3')), -6.5 + i * 4.4, -2.25 + i * 4.4, y, y + 2.36, 1.6, 1.98 + rr.uniform(-0.03, 0.05))
    hull('bazalt3', [(sx * bx, y, z) for sx in (-1, 1) for y, z in ((CH_Y0 - 3.0, 1.75), (CH_Y0 - 3.0, 0.0), (CH_Y0 - 9.5, 0.0))])
    for k in range(4):          # the ramp's treads
        ya, yb = CH_Y0 - 9.2 + k * 1.55, CH_Y0 - 9.2 + k * 1.55 + 1.4

        def zr(y):
            return 1.95 * (y - (CH_Y0 - 9.5)) / 6.5
        hull('plyty' if k % 2 else 'plyty2', [(sx * (bx - 1.0), y, z) for sx in (-1, 1) for y in (ya, yb) for z in (zr(y) - 0.2, zr(y) + 0.14)])
    for sx in (-1, 1):
        hull('kamien_k2', [(sx * (bx + dx), y, z) for dx in (-0.6, 0.3) for y, z in ((CH_Y0 - 3.0, 2.8), (CH_Y0 - 9.5, 0.9))] +
             [(sx * (bx + dx), y, 0.0) for dx in (-0.6, 0.3) for y in (CH_Y0 - 3.0, CH_Y0 - 9.5)])
        # parapets: stone, a bronze rail stone, four stout posts
        ys = (CH_Y0 - 3.0, 14.6, 19.6, CH_Y1 + 2.4)
        for y0, y1 in zip(ys, ys[1:]):
            boxr('kamien_k2', sx * bx - 0.6, sx * bx + 0.3, y0, y1, 1.75, 2.9)
            boxr('kamien_k', sx * bx - 0.8, sx * bx + 0.5, y0, y1, 2.9, 3.35)
        for y in ys[1:3]:
            frus('kamien_k', (sx * bx - 0.15, y, 1.7), (1.9, 1.9), (1.7, 1.7), 2.4, 0.3)
            frus('braz', (sx * bx - 0.15, y, 4.1), (1.7, 1.7), (0.7, 0.7), 0.6, 0.3)
        pedestal((sx * (bx + 1.5), CH_Y0 - 4.6, 0.0), 3.6)
        solid((min(sx * bx - 0.8, sx * bx + 0.8), max(sx * bx - 0.8, sx * bx + 0.8)), (CH_Y0 - 3.0, CH_Y1 + 2.4), (1.8, 2.9))
    solid((-bx, bx), (CH_Y0 - 3.0, CH_Y1 + 2.4), (-0.6, 1.95))
    solid((-bx, bx), (CH_Y0 - 9.5, CH_Y0 - 3.0), (0.05, 1.95), 0.0, 'ramp')


# ---------------------------------------------------------------- the forge: an open court before the Great Furnace
HX0, HX1, HY0, HY1 = -30.0, 30.0, 32.0, 70.0
HZ = 1.8          # its floor (plinth top)
WT = 14.6         # the side walls' top
FY = 55.0         # the furnace's front


def face_at(u, z, o):
    """A point of the furnace's battered front: u across, z up, o out of it (towards the yard)."""
    return (u, FY + 1.6 * (z - HZ) / 30.0 - o, z)


def fplate(m, pts, o0, o1, k=0.85):
    cu = sum(p[0] for p in pts) / len(pts)
    cv = sum(p[1] for p in pts) / len(pts)
    hull(m, [face_at(u, v, o0) for u, v in pts] + [face_at(cu + (u - cu) * k, cv + (v - cv) * k, o1) for u, v in pts])


def hall():
    global G
    G = 'hala'
    rr = random.Random(31)
    boxr('bazalt2', HX0 - 3, HX1 + 3, HY0 - 3, HY1 + 3, 0.0, 1.2)
    boxr('kamien_k', HX0 - 2.4, HX1 + 2.4, HY0 - 2.4, HY1 + 2.4, 1.2, HZ)
    boxr('kamien_k', -16, 16, CH_Y1 + 2.4, HY0 - 2.4, 0.0, HZ - 0.05)
    for dz, dx in ((0.6, 2.4), (1.2, 1.2)):
        for sx in (-1, 1):
            boxr('kamien_k2', min(sx * 16, sx * (16 + dx)), max(sx * 16, sx * (16 + dx)), CH_Y1 + 2.4, HY0 - 3.0, 0.0, dz)
    # the court's floor
    y = HY0 - 1.8
    j = 0
    while y < 55:
        x = -25.5 + (j % 2) * 2.2
        while x < 25:
            w = min(4.4, 27.0 - x)
            if not (abs(x + w / 2) < 11 and 39 < y + 2 < 49) and rr.random() > 0.05:
                boxr(rr.choice(('plyty', 'plyty2', 'plyty2', 'bazalt3')), x + 0.12, x + w - 0.12, y + 0.12, min(y + 4.2, 55.0) - 0.12, HZ - 0.2,
                     HZ + rr.uniform(0.1, 0.24))
            x += w
        y += 4.2
        j += 1
    # side walls: buttresses, a bronze string course, glowing slits (no bars), coping
    for sx in (-1, 1):
        xo = sx * 30.0                      # the outer face
        xi = sx * 27.4

        def wx(d):                          # d studs out of the outer face
            return xo + sx * d
        full = 70.0 if sx < 0 else 50.0
        boxr('bazalt2', min(xo, xi), max(xo, xi), 36.0, full, HZ, WT)
        boxr('kamien_k', min(wx(0.5), xi - sx * 0.3), max(wx(0.5), xi - sx * 0.3), 36.0, full, WT, WT + 0.8)
        boxr('braz2', min(wx(0.25), xo - sx * 0.2), max(wx(0.25), xo - sx * 0.2), 36.0, full, 10.6, 11.2)
        for yb in (41.0, 48.0, 55.0, 62.0, 69.0):
            if yb > full:
                break
            hull('kamien_k2', [(wx(o), yb + d, z) for d in (-1.0, 1.0) for o, z in ((-0.2, HZ), (1.5, HZ), (-0.2, WT - 0.6), (0.6, WT - 1.6))])
        for yw in (44.5, 51.5, 58.5, 65.5):
            if yw > full:
                break
            boxr('kamien_k', min(wx(0.35), xo - sx * 0.2), max(wx(0.35), xo - sx * 0.2), yw - 1.3, yw + 1.3, 3.8, 9.8)
            boxr('okno', min(wx(0.48), xo), max(wx(0.48), xo), yw - 0.55, yw + 0.55, 4.6, 9.0)
        solid((min(xo, xi) - (0.6 if sx < 0 else 0), max(xo, xi) + (0.6 if sx > 0 else 0)), (35.0, full), (HZ, WT + 0.8))
    ruin_wall((28.7, 50.0), (28.7, 69.0), 9.4, 33, 0.75, 2.6, HZ)
    # front: corner towers, gate piers, a low wall between them so the anvil and the furnace show from the road
    for sx in (-1, 1):
        with place((sx * 28.1, 35.5, HZ)):
            frus('kamien_k2', (0, 0, 0), (7.0, 7.0), (6.6, 6.6), 1.4, 0.6)
            frus('bazalt2', (0, 0, 1.4), (6.0, 6.0), (4.8, 4.8), 17.0, 0.6)
            frus('braz2', (0, 0, 4.2), (5.95, 5.95), (5.9, 5.9), 0.6, 0.6)
            frus('kamien_k', (0, 0, 18.4), (5.0, 5.0), (6.4, 6.4), 1.4, 0.7)
            frus('kamien_k2', (0, 0, 19.8), (6.4, 6.4), (6.0, 6.0), 1.2, 0.7)
            frus('bazalt3', (0, 0, 21.0), (4.4, 4.4), (3.8, 3.8), 1.6, 0.6)
            fire_bowl((0, 0, 22.6), 1.6)

            def at(u, z, o, side=0):
                h_ = (6.0 - 1.2 * (z - 1.4) / 17.0) / 2
                return (u, -h_ - o, z) if side == 0 else (sx * (h_ + o), u * sx, z)
            for side in (0, 1):
                mask(lambda u, v, o, side=side: at(u, 14.8 + v, o, side), 1.6)
                zs = (5.8, 7.4, 8.8, 10.4)
                for i in range(3):
                    u0, u1 = (0.6, -0.6) if i % 2 else (-0.6, 0.6)
                    hull('zar', [at(u + d, z, o, side) for u, z in ((u0, zs[i]), (u1, zs[i + 1])) for d in (-0.2, 0.2) for o in (-0.25, 0.1)])
                for u in (-1.7, 1.7):
                    hull('kamien_k2', [at(u + d, z, o, side) for z in (5.0, 11.4) for d in (-0.28, 0.28) for o in (-0.25, 0.25)])
        solid_at((sx * 28.1, 35.5), 3.0, 3.0, (HZ, 24.0))
        with place((sx * 15.6, 33.9, HZ)):
            frus('kamien_k2', (0, 0, 0), (4.4, 4.4), (4.1, 4.1), 1.2, 0.5)
            frus('bazalt3', (0, 0, 1.2), (3.4, 3.4), (2.7, 2.7), 9.0, 0.4)
            frus('braz', (0, 0, 9.0), (3.15, 3.15), (3.1, 3.1), 0.55, 0.4)
            frus('kamien_k', (0, 0, 10.2), (2.9, 2.9), (4.2, 4.2), 1.1, 0.5)
            fire_bowl((0, 0, 11.3), 1.25)
            for i in range(3):
                z0 = 2.6 + i * 2.0
                for s in (-1, 1):       # chevrons up the front
                    hull('zar', [(s * (0.05 + t * 0.85) , -1.7 + 0.04 * z - o, z) for t, zz in ((0, z0 + 0.7), (1, z0)) for z in (zz, zz + 0.32)
                                 for o in (-0.25, 0.12)])
        solid_at((sx * 15.6, 33.9), 1.9, 1.9, (HZ, 13.0))
        xa, xb = sorted((sx * 17.6, sx * 25.0))
        boxr('bazalt2', xa, xb, 32.9, 34.5, HZ, 4.6)
        boxr('kamien_k', xa, xb, 32.6, 34.8, 4.6, 5.2)
        for x in (xa + 1.8, (xa + xb) / 2, xb - 1.8):
            boxr('zar', x - 0.35, x + 0.35, 32.8, 33.0, 2.5, 4.0)
        solid((xa, xb), (32.6, 34.8), (HZ, 5.2))
    solid((HX0 - 3.0, HX1 + 3.0), (HY0 - 3.0, HY1 + 3.0), (-0.5, HZ))
    solid((-16.0, 16.0), (CH_Y1 + 2.4, HY0 - 2.4), (-0.5, HZ))
    furnace(rr)
    aisles(rr)
    chimneys()


def furnace(rr):
    """The Great Furnace: a smith's head of stone, the fire in its mouth, its helm carrying the great stack."""
    global G
    G = 'piec'
    AZ, AR, SILL = 10.4, 9.2, 2.7         # the mouth's arch: centre height, radius; the hearth's sill
    back = HY1
    # the head: jambs, the arch cut out of the block above the mouth, all tapering upwards
    for s in (-1, 1):
        hull('bazalt2', [(s * u, y, z) for z, uo in ((HZ, 17.0), (21.0, 16.0)) for u in (AR, uo)
                         for y in (face_at(0, z, 0)[1], back)])
        hull('bazalt', [(s * AR, y, z) for z in (HZ, AZ) for y in (face_at(0, z, 0)[1] + 0.3, back)] +
             [(s * (AR + 0.4), y, z) for z in (HZ, AZ) for y in (face_at(0, z, 0)[1] + 0.3, back)])
    N = 8
    for i in range(N):
        u0, u1 = -AR + 2 * AR * i / N, -AR + 2 * AR * (i + 1) / N
        z0, z1 = (AZ + math.sqrt(max(0.0, AR * AR - u * u)) for u in (u0, u1))
        hull('bazalt2', [(u, y, z) for u, zz in ((u0, z0), (u1, z1)) for z in (zz, 21.0) for y in (face_at(0, z, 0)[1], back)])
    hull('bazalt2', [(s * uo, y, z) for s in (-1, 1) for z, uo in ((21.0, 16.0), (32.0, 15.2)) for y in (face_at(0, z, 0)[1], back)])
    # the fire: hearth sill, coals, nested sheets of flame at the back
    boxr('kamien_k', -AR, AR, FY - 1.2, 64.0, HZ, SILL)
    boxr('braz2', -AR - 0.3, AR + 0.3, FY - 1.6, FY - 0.8, HZ, SILL + 0.15)
    boxr('lawa', -AR + 0.5, AR - 0.5, FY + 0.3, 63.0, SILL - 0.3, SILL + 0.25)
    for k, (m, r_, y) in enumerate((('zar', 9.6, 63.6), ('lawa2', 7.2, 63.2), ('okno', 4.6, 62.8))):
        hull(m, [(r_ * math.cos(t), y + d, (AZ - k * 1.2) + r_ * math.sin(t)) for t in [math.pi * i / 8 for i in range(9)] for d in (0, 0.5)] +
             [(s * r_, y + d, SILL) for s in (-1, 1) for d in (0, 0.5)])
    for k in range(9):
        rock('wegiel', (rr.uniform(-7, 7), rr.uniform(56.5, 61), SILL + 0.2), (rr.uniform(0.7, 1.4),) * 2 + (0.8,), 1100 + k, 7)
    for x, y, s in ((-4.6, 59.0, 2.2), (0.4, 60.0, 3.0), (4.8, 58.6, 2.0), (-1.8, 57.6, 1.5), (2.8, 57.4, 1.2)):
        cyl('plomien', (x, y, SILL + 0.1), 0.62 * s, 2.0 * s, 5, 0.0)
        cyl('ogien', (x + 0.3 * s, y - 0.3 * s, SILL + 0.1), 0.34 * s, 1.2 * s, 4, 0.0)
    # voussoirs round the mouth
    M = 9
    for i in range(M):
        a0, a1 = math.pi * i / M + 0.018, math.pi * (i + 1) / M - 0.018
        key = i == M // 2
        r1 = AR + (3.0 if key else 2.2)
        hull('braz' if key else ('kamien_k' if i % 2 else 'kamien_k2'),
             [face_at(r_ * math.cos(a), AZ + r_ * math.sin(a), o) for a in (a0, a1) for r_ in (AR - 0.15, r1) for o in (-0.4, 1.3 if key else 0.9)])
    # moustache: two bronze sweeps with raised tips; nose; brows; eyes
    for s in (-1, 1):
        fplate('braz', [(s * 0.3, 22.4), (s * 5.4, 20.9), (s * 9.6, 18.6), (s * 11.0, 20.0), (s * 6.4, 24.0), (s * 1.2, 24.6)], -0.3, 2.0, 0.8)
        fplate('braz2', [(s * 9.2, 18.4), (s * 11.6, 17.4), (s * 14.2, 19.0), (s * 14.4, 21.4), (s * 13.0, 20.6), (s * 10.8, 20.4)], -0.3, 1.5, 0.8)
        fplate('czern', [(s * 2.4, 25.6), (s * 9.8, 27.0), (s * 9.8, 29.8), (s * 2.4, 28.4)], -0.3, 0.12, 1.0)
        fplate('okno', [(s * 3.2, 26.3), (s * 9.0, 27.5), (s * 8.8, 28.9), (s * 3.2, 27.9)], -0.3, 0.3, 1.0)
        fplate('kamien_k', [(s * 0.6, 28.0), (s * 11.6, 30.0), (s * 12.4, 32.2), (s * 0.6, 31.2)], -0.4, 2.4, 0.86)
        fplate('kamien_k2', [(s * 10.6, 24.6), (s * 14.6, 25.4), (s * 14.0, 29.4), (s * 10.8, 28.6)], -0.4, 1.0, 0.75)   # cheekbones
        # the beard: two plaits either side of the mouth, bronze rings on their ends
        for u, z1, zr in ((s * 12.3, 16.6, 4.2), (s * 14.9, 18.4, 6.4)):
            n = 4
            for i in range(n):
                za, zb = z1 - (z1 - zr) * i / n, z1 - (z1 - zr) * (i + 1) / n
                w = 1.25 - 0.09 * i
                fplate('kamien_k' if i % 2 else 'kamien_k2', [(u - w, za), (u + w, za), (u + w * 0.95, zb + 0.9), (u, zb - 0.3), (u - w * 0.95, zb + 0.9)],
                       -0.3, 1.2, 0.72)
            fplate('braz', [(u - 1.0, zr + 0.4), (u + 1.0, zr + 0.4), (u + 1.0, zr - 0.6), (u - 1.0, zr - 0.6)], -0.3, 1.45, 0.95)
            fplate('kamien_k', [(u - 0.7, zr - 0.6), (u + 0.7, zr - 0.6), (u, zr - 1.9)], -0.3, 0.9, 0.7)
    fplate('kamien_k', [(-1.5, 30.6), (1.5, 30.6), (2.5, 24.6), (1.7, 23.4), (-1.7, 23.4), (-2.5, 24.6)], -0.4, 3.6, 0.62)
    # the helm: a bronze brim, a stone cap with bronze ribs, bosses over the ears
    fy = face_at(0, 32, 0)[1]
    hull('braz', [(sx * u, y, z) for sx in (-1, 1) for u, y0, z in ((16.8, fy - 1.9, 32.0), (16.4, fy - 1.5, 34.0)) for y in (y0, back + 0.8)])
    cap = [(sx * u, y, z) for sx in (-1, 1) for u, y0, y1, z in ((15.2, fy - 0.5, back - 0.2, 34.0), (12.4, fy + 1.0, back - 1.0, 39.0),
                                                                (6.4, fy + 3.4, back - 2.2, 42.4)) for y in (y0, y1)]
    hull('bazalt3', cap)
    for u0, u1, u2 in ((-9.5, -7.8, -4.2), (0, 0, 0), (9.5, 7.8, 4.2)):
        P = [(u0, fy - 0.5, 34.0), (u1, fy + 1.0, 39.0), (u2, fy + 3.4, 42.4)]
        for a, b_ in zip(P, P[1:]):
            hull('braz2', [(a[0] + d, a[1] - o, a[2]) for d in (-0.7, 0.7) for o in (-0.6, 0.45)] +
                 [(b_[0] + d * 0.8, b_[1] - o, b_[2]) for d in (-0.7, 0.7) for o in (-0.6, 0.45)])
    for s in (-1, 1):
        cyl('braz2', (s * 15.4, 60.0, 27.0), 3.0, 1.6, 12, 2.5, rot=(0, s * math.pi / 2, 0))
        cyl('zelazo', (s * 16.8, 60.0, 27.0), 1.2, 1.0, 8, 0.8, rot=(0, s * math.pi / 2, 0))
        chain((s * 17.4, 60.0, 27.0), (s * 28.1, 37.6, 20.6), 4.0, 1.5)
    # the back, what who comes from the north sees: a stepped breast under the stack, hot cracks in it, round vents, and
    # the slag door with its chute
    def rear(u, z, o):
        return (u, back + o, z)
    hull('kamien_k2', [rear(s * u, z, o) for s in (-1, 1) for u, z, o in ((6.4, HZ, -0.5), (6.4, HZ, 1.7), (5.2, 30.0, -0.5), (5.2, 30.0, 1.0))])
    zs = (12.0, 15.0, 17.4, 20.6, 23.0, 26.5)
    for i in range(5):
        u0, u1 = (1.5, -1.2) if i % 2 else (-1.2, 1.5)

        def bk(u, z, o):
            return rear(u, z, 1.7 - 0.7 * (z - HZ) / 28.2 + o)
        hull('zar', [bk(u + d, z, o) for u, z in ((u0, zs[i]), (u1, zs[i + 1])) for d in (-0.3, 0.3) for o in (-0.4, 0.12)])
    for s in (-1, 1):
        for u in (9.2, 15.0):
            hull('kamien_k', [rear(s * (u + d), z, o) for d in (-1.0, 1.0) for z, o in ((HZ, -0.4), (HZ, 1.5), (30.5, -0.4), (28.5, 0.5))])
        cyl('kamien_k', rear(s * 12.1, 23.0, -0.4), 1.9, 1.0, 12, rot=(-math.pi / 2, 0, 0))
        cyl('okno', rear(s * 12.1, 23.0, 0.3), 1.25, 0.5, 12, rot=(-math.pi / 2, 0, 0))
        boxr('braz2', min(s * 5.8, s * 16.2), max(s * 5.8, s * 16.2), back - 0.3, back + 0.55, 14.6, 15.4)
        boxr('zar', s * 12.1 - 0.5, s * 12.1 + 0.5, back - 0.3, back + 0.2, 5.0, 12.0)
    boxr('czern', -3.0, 3.0, back + 1.0, back + 1.75, 4.4, 9.4)
    boxr('zar', -2.4, 2.4, back + 1.2, back + 1.9, 4.6, 7.6)
    boxr('kamien_k', -3.9, 3.9, back + 0.9, back + 2.6, 9.4, 10.6)
    for s in (-1, 1):
        boxr('kamien_k', s * 3.4 - 0.5, s * 3.4 + 0.5, back + 0.9, back + 2.4, HZ, 9.4)
    hull('kamien_k2', [(s * 2.6, y, z) for s in (-1, 1) for y, z in ((back + 1.0, 4.4), (back + 1.0, HZ - 1.8), (back + 4.2, 1.6), (back + 4.2, 0.0))])
    hull('lawa', [(s * w, y, z + d) for s in (-1, 1) for y, z, w in ((back + 1.4, 4.45, 1.5), (back + 4.2, 1.75, 1.1)) for d in (-0.3, 0.2)])
    solid((-17.0, 17.0), (FY - 0.6, back + 1.2), (HZ, 40.0))
    solid((-2.6, 2.6), (back + 1.2, back + 4.2), (-0.5, 3.4))
    LIGHTS.append(((0, 58, 9.0), 2600, (1.0, 0.45, 0.18)))
    LIGHTS.append(((0, 51, 14.0), 1400, (1.0, 0.5, 0.22)))


def aisles(rr):
    """The lean-to roofs either side of the furnace: the west one whole, the east one burnt to its rafters."""
    global G
    G = 'dach'

    def slope(sx, y0, y1, m, d0=0.0, d1=1.0, th=0.8, off=0.0):
        P = [(31.4 + (15.8 - 31.4) * t, WT + 0.6 + (21.6 - WT) * t) for t in (d0, d1)]
        hull(m, [(sx * x, y, z + dz) for x, z in P for y in (y0, y1) for dz in (off, off + th)])
    for k in range(4):              # west: overlapping courses of slate, up the slope
        slope(-1, 51.6, 71.0, 'dach' if k % 2 else 'dach2', k / 4, (k + 1) / 4 + 0.05, 0.7, 0.16 * (3 - k) * 0.6 + 0.12 * k)
    for y in (51.6, 58.0, 64.5, 70.6):
        slope(-1, y, y + 0.8, 'kamien_k2', -0.01, 1.0, 0.55, 0.85)
    slope(1, 63.5, 71.0, 'dach', 0.0, 1.0)
    slope(1, 59.6, 63.4, 'dach2', 0.5, 1.0)
    for y in (55.5, 59.0, 62.5):
        slope(1, y, y + 0.8, 'belki', 0.02 if y != 55.5 else 0.45, 1.0, 0.8, -0.8)
    beam('belki', (29.2, 49.2, 15.5), (14.8, 56.6, 22.2), 0.8, 0.8)     # slipped: the wall's end, the post, the furnace
    for sx in (-1, 1):
        for y in (52.4,):
            frus('kamien_k2', (sx * 23.0, y, HZ), (2.4, 2.4), (1.9, 1.9), 16.5, 0.4)
            frus('braz2', (sx * 23.0, y, HZ + 11.0), (2.35, 2.35), (2.3, 2.3), 0.6, 0.4)
            solid_at((sx * 23.0, y), 1.1, 1.1, (HZ, 18.0))
    G = 'tyl'
    for sx in (-1, 1):              # the back walls of the aisles
        xa, xb = sorted((sx * 16.0, sx * 30.0))
        boxr('bazalt2', xa, xb, HY1 - 2.4, HY1, HZ, WT + 0.4)
        boxr('kamien_k', xa, xb, HY1 - 0.2, HY1 + 0.5, 11.4, 12.2)
        for x in (sx * 19.6, sx * 26.4):
            boxr('kamien_k', x - 1.4, x + 1.4, HY1 - 0.2, HY1 + 0.4, 3.6, 10.2)
            boxr('okno', x - 0.6, x + 0.6, HY1 - 0.1, HY1 + 0.55, 4.4, 9.4)
        hull('kamien_k2', [(sx * 23.0 + d, HY1 + o, z) for d in (-1.1, 1.1) for z, o in ((HZ, -0.3), (HZ, 1.6), (WT, -0.3), (WT - 1, 0.6))])
        solid((xa, xb), (HY1 - 2.4, HY1 + 0.6), (HZ, WT))


def chimneys():
    global G
    G = 'kominy'
    for cx, cy, w0, w1, z0, top in ((0.0, 64.6, 8.6, 6.0, 41.0, 56.0), (-23.0, 65.0, 5.6, 4.0, 14.0, 43.0), (23.0, 65.0, 5.6, 4.0, HZ, 37.0)):
        frus('bazalt2', (cx, cy, z0), (w0, w0), (w1, w1), top - 2.0 - z0, 0.5)
        for t in (0.35, 0.72):
            z = z0 + (top - 2 - z0) * t
            w = w0 + (w1 - w0) * t + 0.45
            frus('braz2', (cx, cy, z), (w, w), (w, w), 0.8, 0.5)
        for turn in range(4):       # a hot seam up every side
            a = turn * math.pi / 2
            for ta, tb in ((0.42, 0.66), (0.79, 0.93)):
                pts = []
                for t in (ta, tb):
                    h_ = (w0 + (w1 - w0) * t) / 2
                    for u in (-0.3, 0.3):
                        for o in (-0.3, 0.12):
                            y = -h_ - o
                            pts.append((cx + u * math.cos(a) - y * math.sin(a), cy + u * math.sin(a) + y * math.cos(a), z0 + (top - 2 - z0) * t))
                hull('zar', pts)
        frus('kamien_k', (cx, cy, top - 2.0), (w1 + 0.2, w1 + 0.2), (w1 + 1.9, w1 + 1.9), 1.1, 0.6)
        frus('kamien_k2', (cx, cy, top - 0.9), (w1 + 1.9, w1 + 1.9), (w1 + 1.5, w1 + 1.5), 0.9, 0.6)
        cyl('zar', (cx, cy, top - 0.3), w1 / 2, 0.6, 8)
        LIGHTS.append(((cx, cy, top + 1.0), 400, (1.0, 0.5, 0.2)))
        SMOKE.append((cx, cy, top, w1))
    solid_at((23.0, 65.0), 2.9, 2.9, (HZ, 37.0))


SMOKE = []


def smoke():
    global G
    G = 'dym'
    for i, (cx, cy, top, w) in enumerate(SMOKE):
        rr = random.Random(40 + i)
        for k in range(4):
            s = w * 0.42 + k * 1.15
            blob('dym' if k % 2 else 'dym2', (cx + k * k * 0.8 + rr.uniform(-0.4, 0.4), cy + k * 1.0, top + 1.2 + k * 3.4),
                 (s * 1.15, s, s * 0.85), 60 + i * 10 + k, 26)


# ---------------------------------------------------------------- the great anvil, the bellows, the court's things
def bellows(c, rz, seed):
    """A giant bellows on its stand: teardrop boards, the pleated leather between them, a bronze nozzle to the fire."""
    plan = [(6.6, -3.2), (7.2, 0.0), (6.6, 3.2), (2.6, 4.7), (-3.4, 2.2), (-5.4, 0.9), (-5.4, -0.9), (-3.4, -2.2), (2.6, -4.7)]
    tilt = 0.34

    def ring(k, f, z0):        # the plan scaled k at the part f (0 .. 1) of the way from the lower board to the upper one
        return [(-5.4 + (x + 5.4) * k, y * k, z0 + 0.5 + f * (0.7 + (x + 5.4) * tilt)) for x, y in plan]
    with place(c, rz=rz):
        frus('kamien_k2', (4.4, 0, 0), (2.6, 7.4), (2.2, 6.6), 3.0, 0.4)
        frus('kamien_k2', (-3.0, 0, 0), (2.0, 3.6), (1.6, 3.0), 3.0, 0.3)
        z0 = 3.0
        hull('drewno', [(x, y, z) for x, y in plan for z in (z0, z0 + 0.55)])
        n = 6
        for i in range(n):
            A, B = ring(1.0 if i % 2 else 0.88, i / n, z0), ring(0.88 if i % 2 else 1.0, (i + 1) / n, z0)
            strip('skora' if i % 2 else 'skora2', B, A)
        up = ring(1.0, 1.0, z0)
        hull('drewno', up + [(x, y, z + 0.6) for x, y, z in up])
        for x in (-1.0, 2.4, 5.4):      # iron straps over the board
            w = 1.6 + (x + 5.4) * 0.36 if x < 2.6 else 3.9
            z = z0 + 1.7 + (x + 5.4) * tilt
            hull('zelazo', [(x + d, y, z + d * tilt + e) for d in (-0.35, 0.35) for y in (-w, w) for e in (-0.1, 0.25)])
        frus('bazalt3', (4.4, 0, z0 + 1.75 + 9.2 * tilt), (2.8, 3.2), (2.0, 2.4), 1.6, 0.5)     # the weight stone
        cyl('braz', (-5.0, 0, z0 + 0.75), 1.15, 4.8, 8, 0.5, rot=(0, -math.pi / 2, 0))
        cyl('braz2', (-5.0, 0, z0 + 0.75), 1.35, 0.7, 8, 1.3, rot=(0, -math.pi / 2, 0))
    solid_at((c[0] + 0.9 * math.cos(rz), c[1] + 0.9 * math.sin(rz)), 6.2, 4.0, (c[2], c[2] + 7.5), rz)


def forge_inside():
    global G
    G = 'kowadlo'
    ax, ay = 0.0, 43.6
    K = 0.88            # low enough for the fire's mouth to show over it from the yard
    frus('kamien_k2', (ax, ay, HZ - 0.2), (22.6, 11.6), (22.2, 11.2), 0.55, 1.6)
    frus('kamien_k', (ax, ay, HZ + 0.35), (19.4, 8.8), (19.0, 8.4), 0.45, 1.4)
    frus('braz2', (ax, ay, HZ + 0.42), (19.7, 9.1), (19.6, 9.0), 0.22, 1.4)
    z0 = HZ + 0.8
    with place((ax, ay, z0), k=K):
        # feet, waist, body, face, heel, horn
        for sx in (-1, 1):
            hull('stal', [(sx * x, y, z) for x, z in ((2.0, 0), (7.4, 0), (7.4, 0.8), (3.6, 1.9), (2.0, 1.9)) for y in (-3.5, 3.5)])
        hull('stal', [(x, y, z) for x in (-3.8, 3.8) for y in (-2.9, 2.9) for z in (0.3, 1.9)] +
             [(x, y, 3.4) for x in (-3.0, 3.0) for y in (-2.1, 2.1)])
        hull('stal', [(x, y, 3.4) for x in (-3.0, 3.0) for y in (-2.1, 2.1)] + [(x, y, 5.0) for x in (-7.0, 5.0) for y in (-3.0, 3.0)])
        hull('stal', [(x, y, z) for x in (-7.6, 5.6) for y in (-3.2, 3.2) for z in (5.0, 7.0)])
        hull('golem_m', [(x, y, z) for x in (-7.8, 5.8) for y in (-3.4, 3.4) for z in (7.0, 7.6)])
        hull('stal', [(-7.6, y, z) for y in (-2.4, 2.4) for z in (5.2, 7.2)] + [(-10.8, y, z) for y in (-1.9, 1.9) for z in (6.2, 7.2)])
        hull('stal', [(5.6, y, z) for y, z in ((-2.7, 5.0), (2.7, 5.0), (-2.7, 7.2), (2.7, 7.2))] +
             [(9.6, y, z) for y, z in ((-1.7, 6.1), (1.7, 6.1), (-1.5, 7.3), (1.5, 7.3))])
        hull('stal', [(9.6, y, z) for y, z in ((-1.7, 6.1), (1.7, 6.1), (-1.5, 7.3), (1.5, 7.3))] + [(14.2, 0, 7.5), (13.6, 0.4, 7.0), (13.6, -0.4, 7.0)])
        for s in (-1, 1):           # the makers' bronze band and chevrons on the waist's sides
            hull('braz', [(x, s * y, z) for x, z in ((-6.6, 5.4), (4.8, 5.4), (4.8, 6.4), (-6.6, 6.4)) for y in (3.0, 3.35)])
        # a giant blade on the face, white hot in the middle, its tang and tip cooling
        zf = 7.6
        hull('zelazo', [(x, y, z) for x in (-13.0, -8.2) for y in (-0.55, 0.55) for z in (zf + 0.1, zf + 0.75)])
        hull('zar', [(-8.2, y, z) for y in (-1.6, 1.6) for z in (zf - 0.1, zf + 0.7)] + [(-3.4, y, z) for y in (-1.7, 1.7) for z in (zf - 0.1, zf + 0.6)] +
             [(-8.2, 0, zf + 1.15), (-3.4, 0, zf + 1.15)])
        hull('lawa2', [(x, y, z) for x in (-3.4, 4.0) for y in (-1.7, 1.7) for z in (zf - 0.1, zf + 0.6)] + [(-3.4, 0, zf + 1.15), (4.0, 0, zf + 1.15)])
        hull('zar', [(4.0, y, z) for y in (-1.7, 1.7) for z in (zf - 0.1, zf + 0.6)] + [(4.0, 0, zf + 1.15), (12.0, 0, zf + 0.2), (12.0, 0, zf + 0.7),
                    (9.0, -1.4, zf + 0.1), (9.0, 1.4, zf + 0.1), (9.0, 0, zf + 1.0)])
    LIGHTS.append(((0, 41.5, z0 + 11.5), 900, (1.0, 0.45, 0.18)))
    solid_at((ax, ay), 11.2, 5.7, (HZ - 0.3, HZ + 0.35))
    solid_at((ax, ay), 9.6, 4.3, (HZ + 0.35, z0))
    solid_at((ax - 1.0 * K, ay), 7.6 * K, 3.3 * K, (z0, z0 + 7.6 * K))
    solid_at((ax + 8.2 * K, ay), 2.6 * K, 1.8 * K, (z0 + 5.6 * K, z0 + 7.4 * K))
    G = 'miechy'
    bellows((-20.6, 46.6, HZ), math.pi + 0.75, 1)
    bellows((20.6, 46.6, HZ), -0.75, 2)
    G = 'sprzet'
    # quench trough, ingots, a rack of cooling bars
    with place((-22.4, 38.4, HZ)):
        frus('kamien_k2', (0, 0, 0), (8.0, 4.2), (8.4, 4.6), 2.4, 0.4)
        boxr('olej', -3.6, 3.6, -1.7, 1.7, 2.2, 2.55)
        for x in (-2.6, 2.6):
            boxr('braz2', x - 0.35, x + 0.35, -2.45, 2.45, 0.8, 1.5)
    solid_at((-22.4, 38.4), 4.2, 2.3, (HZ, HZ + 2.4))
    ingots((22.4, 38.0, HZ + 0.1), 4, 3, 4, 0.2, 'braz')
    solid_at((22.4, 38.0), 2.2, 1.6, (HZ, HZ + 2.0), 0.2)
    ingots((13.6, 52.6, HZ + 0.1), 3, 3, 3, 1.2, 'zelazo')


# ---------------------------------------------------------------- crucible, runnel, moulds
def runnel(pts, zs, half=1.2, m='kamien_k', solid_h=True):
    """A stone gutter of molten iron along the points, its walls standing over the melt."""
    for (a, b_), (za, zb) in zip(zip(pts, pts[1:]), zip(zs, zs[1:])):
        a, b_ = Vector(a), Vector(b_)
        d = (b_ - a).normalized()
        n = Vector((-d.y, d.x))
        hull('kamien_k2', [(*(p + n * s * half), z) for p, zz in ((a, za), (b_, zb)) for s in (-1, 1) for z in (0.0, zz - 0.35)])
        hull('lawa', [(*(p + n * s * half * 0.55), z) for p, zz in ((a, za), (b_, zb)) for s in (-1, 1) for z in (zz - 0.5, zz - 0.12)])
        for s in (-1, 1):
            hull(m, [(*(p + n * (s * half * 0.8 + e)), z) for p, zz in ((a, za), (b_, zb)) for e in (-0.32, 0.32) for z in (zz - 0.6, zz + 0.1)])
        if solid_h:
            c = (a + b_) / 2
            solid_at((c.x, c.y), (b_ - a).length / 2 + 0.2, half, (-0.5, (za + zb) / 2 + 0.1), math.atan2(d.y, d.x))


def crucible():
    global G
    G = 'tygiel'
    PZ = 3.0
    boxr('bazalt2', 35.0, 57.0, -7.0, 9.5, 0.0, PZ - 0.5)
    boxr('kamien_k', 34.5, 57.5, -7.5, 10.0, PZ - 0.5, PZ)
    for x in (36.5, 41.0, 51.0, 55.5):          # its south face: buttresses with hot slots between
        boxr('kamien_k2', x - 0.7, x + 0.7, -7.45, -6.9, 0.0, PZ - 0.5)
    for x in (38.7, 53.3):
        boxr('zar', x - 1.2, x + 1.2, -7.15, -6.9, 0.8, 1.8)
    for k in range(4):
        boxr('kamien_k2' if k % 2 else 'kamien_k', 34.5 - 1.3 * (k + 1), 34.5 - 1.3 * k, -4.0, 6.0, 0.0, PZ - 0.6 * (k + 1))
    rr = random.Random(52)
    for i in range(5):
        for j in range(4):
            boxr(rr.choice(('plyty', 'plyty2', 'bazalt3')), 35.2 + i * 4.36, 35.2 + i * 4.36 + 4.2, -6.7 + j * 4.05, -6.7 + j * 4.05 + 3.9, PZ - 0.2, PZ + rr.uniform(0.08, 0.16))
    cxc, cyc, AZ = 46.0, 2.0, 10.4
    for sx in (-1, 1):
        x = cxc + sx * 6.4
        with place((x, cyc, PZ)):
            frus('kamien_k2', (0, 0, 0), (4.6, 5.2), (4.3, 4.8), 1.2, 0.5)
            frus('bazalt3', (0, 0, 1.2), (3.4, 4.2), (2.7, 3.0), 9.0, 0.5)
            frus('braz', (0, 0, 2.6), (3.4, 4.2), (3.35, 4.1), 0.5, 0.5)
            frus('kamien_k', (0, 0, 10.2), (2.8, 3.1), (3.8, 4.0), 1.0, 0.5)
            frus('braz2', (0, 0, 11.2), (3.0, 3.2), (1.6, 1.8), 1.0, 0.4)
        cyl('braz', (x - sx * 1.2, cyc, AZ), 1.3, 0.8, 10, rot=(0, -sx * math.pi / 2, 0))
        solid_at((x, cyc), 1.9, 2.2, (PZ, PZ + 12.0))
    beam('zelazo', (cxc - 5.4, cyc, AZ), (cxc + 5.4, cyc, AZ), 0.9, 0.9)
    with place((cxc + 8.0, cyc, AZ), ry=math.pi / 2):       # the tilting gear
        cyl('braz2', (0, 0, 0), 3.0, 0.6, 14)
        for k in range(14):
            a = 2 * math.pi * k / 14
            box('braz2', (3.2 * math.cos(a), 3.2 * math.sin(a), 0.3), (0.7, 0.6, 0.55), (0, 0, a))
        cyl('zelazo', (0, 0, 0.6), 0.9, 0.5, 8)
    tilt = 0.55
    with place((cxc, cyc, AZ), rx=tilt):
        cyl('zelazo', (0, 0, -4.2), 2.2, 1.2, 12, 3.4)
        cyl('zelazo', (0, 0, -3.0), 3.4, 6.0, 12, 4.1)
        for z, r_ in ((-2.3, 3.62), (0.9, 3.98)):
            cyl('braz', (0, 0, z), r_, 0.7, 12, r_ + 0.08)
        cyl('braz2', (0, 0, 3.0), 4.3, 0.6, 12, 4.4)
        cyl('lawa2', (0, 0, 3.2), 3.6, 0.55, 12)
        hull('braz2', [(x, y, z) for x in (-1.2, 1.2) for y, z in ((-3.9, 2.8), (-4.1, 3.6), (-5.6, 3.3), (-5.0, 2.5))])
        hull('lawa2', [(x, y, z) for x in (-0.7, 0.7) for y, z in ((-3.2, 3.3), (-3.2, 3.85), (-5.7, 3.4), (-5.7, 3.75))])
        for sx in (-1, 1):
            boxr('zelazo', min(sx * 3.4, sx * 4.8), max(sx * 3.4, sx * 4.8), -1.0, 1.0, -1.0, 1.0)
    lip = Matrix.Translation((cxc, cyc, AZ)) @ Euler((tilt, 0, 0)).to_matrix().to_4x4() @ Vector((0, -5.5, 3.45))
    basin = Vector((cxc, -5.6, PZ + 0.8))
    mid1 = lip + Vector((0, -0.7, -1.0))
    mid2 = Vector((cxc, basin.y - 0.1, (mid1.z + basin.z) / 2))
    limb('lawa2', lip + Vector((0, 0.3, 0.1)), mid1, 1.05, 0.85, 7)
    limb('lawa2', mid1 + Vector((0, 0, 0.25)), mid2, 0.85, 0.7, 7)
    limb('lawa2', mid2 + Vector((0, 0, 0.1)), basin, 0.7, 0.95, 7)
    blob('lawa2', tuple(basin + Vector((0, 0, 0.1))), (1.5, 1.2, 0.5), 5100, 9)
    LIGHTS.append(((cxc, -5.0, PZ + 5.0), 900, (1.0, 0.5, 0.2)))
    # ladle basin fed by the tower's sluice
    boxr('kamien_k', 54.0, 57.7, 2.6, 6.2, PZ, PZ + 1.2)
    boxr('lawa', 54.6, 57.8, 3.2, 5.6, PZ + 0.7, PZ + 1.35)
    # the pouring basin at the platform's edge
    boxr('kamien_k', cxc - 2.4, cxc + 2.4, -8.6, -3.6, PZ, PZ + 0.7)
    for x0, x1, y0, y1 in ((-2.6, -1.8, -8.6, -3.4), (1.8, 2.6, -8.6, -3.4), (-1.8, 1.8, -4.2, -3.4)):
        boxr('kamien_k2', cxc + x0, cxc + x1, y0, y1, PZ, PZ + 1.3)
    boxr('lawa', cxc - 1.8, cxc + 1.8, -8.5, -4.2, PZ + 0.5, PZ + 0.9)
    solid((34.5, 57.5), (-7.5, 10.0), (-0.5, PZ))
    solid_at((31.9, 1.0), 5.0, 2.9, (0.0, PZ), -math.pi / 2, 'ramp')
    solid_cyl(cxc, cyc, 3.9, PZ + 2.0, 14.5)
    G = 'formy'
    # the runnel: down from the basin past two flasks, then half way round the casting floor (weapons() ends it)
    ys = (-8.4, -11.5, -15.0, -18.6, -21.6)
    zs = (3.4, 2.7, 2.1, 1.75, 1.6)
    runnel([(cxc, y) for y in ys], zs, 1.3)
    RUN = [(EX + 19.2 * math.cos(math.radians(a)), EY + 19.2 * math.sin(math.radians(a))) for a in range(38, -106, -13)]
    runnel([(cxc, -21.6), (44.8, -24.4)] + RUN, [1.6, 1.52] + [1.45 - 0.03 * i for i in range(len(RUN))], 1.15)
    end = RUN[-1]
    cyl('kamien_k2', (end[0] - 1.0, end[1], 0), 2.1, 1.0, 10)
    cyl('lawa', (end[0] - 1.0, end[1], 0.8), 1.5, 0.35, 10)
    LIGHTS.append(((44.5, -40.0, 3.0), 300, (1.0, 0.5, 0.2)))
    LIGHTS.append(((30.0, -56.5, 3.0), 300, (1.0, 0.5, 0.2)))
    # two casting flasks: iron frames round a bed of black sand, the melt standing in the shape of an axe head and of bars
    for yy, kind in ((-11.4, 'axe'), (-18.4, 'bars')):
        x0, x1 = 29.6, 42.2
        runnel([(cxc - 1.0, yy), (x1 - 0.4, yy)], (2.6 if kind == 'axe' else 1.75, 1.7), 0.8, solid_h=False)
        boxr('kamien_k2', x0 - 0.4, x1 + 0.4, yy - 3.1, yy + 3.1, 0.0, 0.8)
        boxr('zuzel', x0 + 0.3, x1 - 0.3, yy - 2.6, yy + 2.6, 0.7, 1.0)
        for x, y, hx, hy in ((x0, yy, 0.35, 3.0), (x1, yy, 0.35, 3.0), ((x0 + x1) / 2, yy - 2.7, (x1 - x0) / 2, 0.35), ((x0 + x1) / 2, yy + 2.7, (x1 - x0) / 2, 0.35)):
            boxr('zelazo', x - hx, x + hx, y - hy, y + hy, 0.6, 1.55)
        for x in (x0, x1):
            for s in (-1, 1):
                frus('braz', (x, yy + s * 2.7, 0.7), (1.1, 1.1), (0.9, 0.9), 1.1, 0.2)
        if kind == 'axe':       # a bearded axe head, its edge west
            T = [(41.8, -0.45), (38.6, -0.55), (41.8, 0.45), (38.6, 0.55)]
            for P in (T, [(39.4, -0.9), (39.4, 0.9), (36.0, 0.8), (36.0, -0.8)], [(36.4, 0.8), (36.4, -0.8), (33.0, 1.7), (33.0, -1.9), (32.2, 0.0)],
                      [(34.0, 1.35), (31.0, 2.25), (31.2, 0.0), (33.0, 0.0)], [(34.0, -1.5), (31.0, -2.3), (31.2, 0.0), (33.0, 0.0)]):
                hull('lawa', [(x, yy + y, z) for x, y in P for z in (0.9, 1.25)])
        else:
            for j in range(4):
                x = 31.6 + j * 2.3
                hull('lawa' if j != 1 else 'skorupa', [(x + a, yy + b_, z) for a in (-0.8, 0.8) for b_ in (-1.2, 2.1) for z in (0.9, 1.25)])
            boxr('lawa', 30.8, 41.9, yy - 2.2, yy - 1.55, 0.9, 1.2)
            boxr('lawa', 40.8, 41.9, yy - 2.0, yy + 0.4, 0.9, 1.22)
        solid((x0 - 0.4, x1 + 0.4), (yy - 3.1, yy + 3.1), (-0.5, 1.3))
        LIGHTS.append(((35.0, yy, 3.0), 260, (1.0, 0.5, 0.2)))
    # cast parts cooling east of the runnel
    with place((54.0, -13.0, 0.0), rz=0.4):
        boxr('drewno', -3.2, 3.2, -2.6, -1.6, 0.0, 0.6)
        boxr('drewno', -3.2, 3.2, 1.6, 2.6, 0.0, 0.6)
        for j in range(3):
            frus('golem_m', (0, 0, 0.6 + j * 0.75), (6.0 - j * 0.9, 6.0 - j * 0.6), (5.6 - j * 0.9, 5.6 - j * 0.6), 0.75, 0.9)
    solid_at((54.0, -13.0), 3.0, 3.0, (-0.5, 2.8), 0.4)
    ingots((52.6, -21.4, 0.0), 4, 3, 3, -0.2, 'braz')
    ingots((56.6, -24.4, 0.0), 3, 3, 2, 0.6, 'zelazo')


# ---------------------------------------------------------------- the Elite's casting floor, the golem's half-made arms
def casting_floor():
    global G
    G = 'odlewnia'
    rr = random.Random(131)
    c = (EX, EY)
    cyl('fuga', (*c, 0.0), 15.0, 0.1, 28)
    # seven hot seams from the middle to the kerb; iron plates between them, two rings, their joints offset
    S = 7
    off = 0.28
    for r0, r1, k in ((4.3, 9.0, S), (9.9, 14.9, S * 2)):
        for i in range(k):
            a0, a1 = off + 2 * math.pi * i / k, off + 2 * math.pi * (i + 1) / k
            wedge(('zelazo', 'golem_m', 'zelazo')[i % 3], c, r0, r1, a0, a1, 0.0, rr.uniform(0.36, 0.44), 0.24)
            am = (a0 + a1) / 2
            if k > S:
                for da in (0.0,):
                    cyl('braz2', (c[0] + 14.0 * math.cos(am + da), c[1] + 14.0 * math.sin(am + da), 0.3), 0.34, 0.24, 6, 0.24)
    for i in range(S):
        a = off + 2 * math.pi * i / S
        for r0, r1 in ((3.9, 9.4), (9.4, 14.9)):
            hull('zar' if r0 < 5 else 'zar_c', [(c[0] + r_ * math.cos(a + s * 0.24 / r_), c[1] + r_ * math.sin(a + s * 0.24 / r_), z)
                                               for r_ in (r0, r1) for s in (-1, 1) for z in (0.02, 0.24)])
    arc_band('lawa', c, 9.15, 9.75, 0, 2 * math.pi, 0.0, 0.2, 28)
    cyl('braz2', (*c, 0.0), 4.1, 0.46, 14)
    cyl('zelazo', (*c, 0.4), 3.3, 0.2, 14)
    for i in range(7):          # a ring of hammer blows round the boss
        a = 2 * math.pi * i / 7
        box('braz', (c[0] + 2.4 * math.cos(a), c[1] + 2.4 * math.sin(a), 0.64), (1.0, 0.7, 0.16), (0, 0, a))
    cyl('zar', (*c, 0.5), 1.2, 0.3, 7)
    # the kerb, open to the yard and to the road; squat posts with bronze rings and chains on the far side
    n = 30
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        d = math.degrees((a0 + a1) / 2)
        if 88 < d < 232:
            continue
        wedge('kamien_k' if i % 2 else 'kamien_k2', c, 15.0, 16.75, a0, a1, 0.0, 0.95, 0.08)
    posts = []
    for d in (60, 34, 8, -22, -52, -82, -112):
        a = math.radians(d)
        p = (c[0] + 17.2 * math.cos(a), c[1] + 17.2 * math.sin(a))
        with place((p[0], p[1], 0.0), rz=a):
            frus('kamien_k2', (0, 0, 0), (2.3, 2.5), (1.9, 2.1), 2.6, 0.4)
            frus('braz', (0, 0, 2.6), (2.1, 2.3), (1.2, 1.4), 0.6, 0.35)
            boxr('zar', -1.18, -0.9, -0.35, 0.35, 1.1, 2.1)
        solid_cyl(p[0], p[1], 1.1, -0.5, 3.0)
        posts.append((p[0], p[1], 2.4))
    for a, b_ in zip(posts, posts[1:]):
        d = (Vector(b_) - Vector(a)).normalized() * 0.9
        chain(Vector(a) + d, Vector(b_) - d, 0.75, 1.35)
    for d0 in range(-122, 85, 23):
        a = math.radians(d0 + 11)
        solid_at((c[0] + 15.9 * math.cos(a), c[1] + 15.9 * math.sin(a)), 0.85, 3.3, (-0.5, 0.95), a)


def weapons():
    """The colossus's half-made arms round the casting floor: the helm, the hammer's head, the blade, the shield."""
    global G
    G = 'bron'
    # the helm on its block (NE), looking over the floor: the nasal, two hot eye slits, cheek plates, a crest
    with place((52.4, -28.6, 0.0), rz=-1.1):
        frus('kamien_k2', (0, 0, 0), (8.4, 8.0), (7.6, 7.2), 1.6, 0.9)
        frus('kamien_k', (0, 0, 1.6), (6.4, 6.0), (6.0, 5.6), 0.5, 0.8)
        z = 2.1
        hull('golem_m', [(sx * x, y, zz) for sx in (-1, 1) for x, y, zz in ((2.7, -2.6, z), (3.1, 0.0, z), (2.4, 3.0, z), (2.9, -2.8, z + 4.4), (3.5, 0.0, z + 4.4),
                                                                          (2.6, 3.2, z + 4.4), (1.2, -3.2, z), (1.2, -3.4, z + 4.4))])
        hull('stal', [(sx * x, y, zz) for sx in (-1, 1) for x, y, zz in ((2.9, -2.8, z + 4.4), (3.5, 0.0, z + 4.4), (2.6, 3.2, z + 4.4), (1.2, -3.4, z + 4.4),
                                                                       (2.5, -2.2, z + 6.8), (2.9, 0.1, z + 6.8), (2.1, 2.6, z + 6.8), (0.9, -0.9, z + 8.6), (0.9, 1.2, z + 8.6))])
        for sx in (-1, 1):
            for P in (((1.2, -3.5), (3.05, -2.85)), ((3.05, -2.85), (3.65, 0.0)), ((3.65, 0.0), (2.7, 3.3))):
                hull('braz', [(sx * (x + ox), y + oy, zz) for x, y in P for ox, oy in ((0.25, -0.25 if y < 1 else 0.2), (-0.3, 0.3 if y < 1 else -0.3))
                              for zz in (z + 4.0, z + 4.9)])
            hull('czern', [(sx * x, y - o, zz) for x, y in ((0.55, -3.28), (2.75, -2.65)) for o in (-0.4, 0.1) for zz in (z + 2.1, z + 3.9)])
            hull('zar', [(sx * x, y - o, zz) for x, y, za, zb in ((0.7, -3.24, 2.5, 3.2), (2.55, -2.71, 2.9, 3.6)) for o in (-0.4, 0.28) for zz in (z + za, z + zb)])
            hull('braz2', [(sx * x, y - o, zz) for x, y, za, zb in ((0.5, -3.25, 0.0, 1.5), (2.8, -2.6, -0.3, 2.1)) for o in (-0.3, 0.4) for zz in (z + za, z + zb)])
        hull('stal', [(x, y, zz) for x, y, zz in ((-1.3, -3.6, z + 5.4), (1.3, -3.6, z + 5.4), (-1.5, -3.0, z + 4.0), (1.5, -3.0, z + 4.0), (-0.7, -4.3, z + 3.9), (0.7, -4.3, z + 3.9),
                                                  (-0.35, -4.0, z + 1.0), (0.35, -4.0, z + 1.0), (-0.5, -3.2, z + 1.0), (0.5, -3.2, z + 1.0))])
        for sx in (-1, 1):          # two swept horns of bronze
            hull('braz2', [(sx * x, y, zz) for x, zz in ((3.3, z + 4.9), (3.0, z + 6.6), (5.4, z + 7.2), (5.3, z + 8.2)) for y in (-0.6, 0.7)])
            hull('braz', [(sx * x, y, zz) for x, zz in ((5.4, z + 7.2), (5.3, z + 8.2)) for y in (-0.6, 0.7)] + [(sx * 5.9, 0.0, z + 11.2)])
    solid_at((52.4, -28.6), 3.9, 3.9, (-0.5, 9.0), 0.47)
    # the axe's head (SE) stood on its beard against a block: the eye to the left, the crescent edge still hot
    with place((44.8, -58.0, 0.0), rz=math.radians(222)):
        frus('kamien_k2', (0.6, 3.4, 0), (7.6, 3.2), (6.2, 2.4), 5.0, 0.6)
        frus('kamien_k', (0.0, -0.2, 0), (9.4, 2.6), (9.0, 2.2), 0.8, 0.4)
        with place((0, 0, 0.8), rx=-0.2):
            def cheek(m, P, w0, w1=None):        # P: (x, z); thickness w0 at the eye's side, w1 at the edge's
                hull(m, [(x, sy * (w0 if x < 1 else (w0 if w1 is None else w1)), zz) for x, zz in P for sy in (-1, 1)])
            hull('zelazo', [(x, y, zz) for x, y in ((-5.4, -0.9), (-5.4, 0.9), (-4.6, 1.5), (-2.8, 1.5), (-2.0, 0.9), (-2.0, -0.9), (-2.8, -1.5), (-4.6, -1.5)) for zz in (3.2, 8.4)])
            for zz in (3.0, 7.7):
                hull('braz', [(x, y, zz + d) for x, y in ((-5.7, -1.0), (-5.7, 1.0), (-4.7, 1.8), (-2.7, 1.8), (-1.7, 1.0), (-1.7, -1.0), (-2.7, -1.8), (-4.7, -1.8)) for d in (0.0, 0.9)])
            cheek('stal', [(-2.2, 3.9), (-2.2, 7.7), (1.2, 8.2), (1.2, 3.2)], 0.8, 0.65)
            cheek('stal', [(1.1, 3.2), (1.1, 8.2), (3.6, 10.0), (3.9, 5.6), (3.4, 1.0)], 0.62, 0.45)
            cheek('stal', [(1.1, 3.4), (2.6, 0.6), (3.5, 0.2), (3.5, 3.4)], 0.62, 0.45)
            E = [(3.0, -0.2), (4.6, 1.8), (5.4, 5.2), (4.9, 8.8), (3.3, 11.4)]
            I = [(2.7, 0.7), (3.5, 2.2), (4.0, 5.2), (3.6, 8.4), (2.7, 10.2)]
            for k in range(4):
                hull('zar' if k in (1, 2) else 'zar_c', [(x, 0.0, zz) for x, zz in (E[k], E[k + 1])] + [(x, sy * 0.55, zz) for x, zz in (I[k], I[k + 1]) for sy in (-1, 1)])
    solid_at((44.8, -58.0), 5.2, 1.6, (-0.5, 9.5), math.radians(42))
    solid_at((44.8 + 2.0, -58.0 - 2.4), 3.8, 1.7, (-0.5, 5.0), math.radians(42))
    # the blade across three blocks (S): no guard, a bare tang; its point just out of the fire
    with place((24.6, -61.4, 0.0), rz=-0.035):
        for x in (-8.5, 0.5, 9.0):
            frus('kamien_k2', (x, 0, 0), (2.4, 4.2), (2.0, 3.6), 1.7, 0.3)
        z = 1.7
        hull('zelazo', [(x, y, z + d) for x in (-15.0, -10.6) for y in (-0.5, 0.5) for d in (0.15, 0.75)])
        for m, xa, xb, w0, w1 in (('golem_m', -10.6, 2.0, 1.9, 1.8), ('zar_c', 2.0, 7.0, 1.8, 1.65), ('zar', 7.0, 11.0, 1.65, 1.4)):
            hull(m, [(x, y, z + d) for x, w in ((xa, w0), (xb, w1)) for y, d in ((-w, 0.3), (w, 0.3), (-w * 0.5, 0.0), (w * 0.5, 0.0), (0, 1.0))])
        hull('zar', [(11.0, y, z + d) for y, d in ((-1.4, 0.3), (1.4, 0.3), (-0.7, 0.0), (0.7, 0.0), (0, 1.0))] + [(14.6, 0, z + 0.4)])
        hull('braz', [(x, y, z + d) for x in (-9.8, -9.0) for y, d in ((-2.0, 0.2), (2.0, 0.2), (0, 1.25))])
    solid_at((24.0, -61.4), 13.0, 1.8, (-0.5, 2.7), -0.035)
    # the shield against the wall's end by the road's west side, its face to the yard
    with place((-21.5, -57.4, 0.0), rz=math.radians(168)):
        with place((0, 0, 0.0), rx=-0.24):
            R0 = 5.4
            zc = 5.2
            hull('golem_m', [(R0 * math.cos(t), y, zc + R0 * math.sin(t)) for t in [2 * math.pi * k / 14 for k in range(14)] for y in (0.0, 0.7)])
            for k in range(14):
                t0, t1 = 2 * math.pi * k / 14, 2 * math.pi * (k + 1) / 14
                if k in (2, 3):
                    continue        # the rim not yet closed
                hull('braz', [(r_ * math.cos(t), y, zc + r_ * math.sin(t)) for t in (t0, t1) for r_ in (4.6, 5.7) for y in (-0.45, 0.9)])
            hull('braz2', [(2.4 * math.cos(t), -0.35, zc + 2.4 * math.sin(t)) for t in [2 * math.pi * k / 10 for k in range(10)]] +
                 [(1.2 * math.cos(t), -1.5, zc + 1.2 * math.sin(t)) for t in [2 * math.pi * k / 10 for k in range(10)]] +
                 [(2.4 * math.cos(t), 0.2, zc + 2.4 * math.sin(t)) for t in [2 * math.pi * k / 10 for k in range(10)]])
            for k in range(7):
                t = 2 * math.pi * k / 7
                cyl('braz', (3.5 * math.cos(t), 0.1, zc + 3.5 * math.sin(t)), 0.42, 0.5, 6, 0.3, rot=(math.pi / 2, 0, 0))
        boxr('drewno', -4.0, 4.0, -0.9, -0.2, 0.0, 0.7)
        beam('drewno', (-2.4, 4.4, 0.0), (-2.4, 2.4, 6.0), 0.7, 0.8)
        beam('drewno', (2.4, 4.4, 0.0), (2.4, 2.4, 6.0), 0.7, 0.8)
    solid_at((-21.8, -58.6), 5.4, 1.8, (-0.5, 10.0), math.radians(168))


# ---------------------------------------------------------------- the colossal golem on its work cradle
GX, GY = -44.0, -14.0


def golem():
    global G
    G = 'golem'
    rr = random.Random(61)
    rz = -1.02
    lean = -0.42
    Mw = mtx((GX, GY, 2.6), (0, lean, rz))

    def sym(m, pts, n=1):
        hull(m, [(x, s * y, z) for x, y, z in pts for s in (-1, 1)])
    with place((GX, GY, 2.6), rz=rz, ry=lean):      # +x = the chest's front, z up along the spine
        sym('golem2', [(-3.0, 4.2, 0.0), (3.0, 4.2, 0.0), (-3.4, 5.0, 1.6), (3.6, 5.0, 1.6), (-3.0, 4.6, 3.6), (3.2, 4.6, 3.6)])       # hips
        sym('golem_m', [(3.0, 1.4, 0.2), (4.0, 1.2, 0.4), (3.2, 1.9, 3.2), (4.1, 1.7, 3.0)])
        for k in range(3):          # the belly: three lapped plates
            z = 3.4 + k * 1.5
            w = 3.6 + k * 0.6
            sym('golem_m' if k % 2 else 'golem2', [(-2.4, w, z), (2.9 + k * 0.2, w, z), (3.6 + k * 0.2, w * 0.6, z), (-2.4, w + 0.4, z + 1.7),
                                                 (3.2 + k * 0.2, w + 0.4, z + 1.7), (3.9 + k * 0.2, w * 0.6, z + 1.7)])
        # the chest: a great bevelled block, seams of heat round the plates let into it
        sym('golem', [(-3.2, 5.0, 7.6), (3.2, 4.6, 7.6), (-4.0, 7.8, 11.0), (3.8, 7.4, 11.0), (-3.9, 8.0, 14.6), (3.6, 7.8, 14.6), (-2.6, 5.6, 17.0),
                      (2.4, 5.2, 17.0), (4.6, 3.0, 10.4), (4.6, 3.0, 14.4)])
        for s in (-1, 1):
            hull('golem_m', [(x, s * y, z) for x, y, z in ((4.2, 3.5, 11.0), (3.9, 6.9, 11.4), (4.2, 3.3, 15.0), (3.6, 6.9, 15.2), (5.2, 3.7, 11.4), (4.8, 6.4, 11.8),
                                                          (5.1, 3.6, 14.6), (4.5, 6.3, 14.8))])
            hull('braz', [(x, s * y, z) for x, y, z in ((3.6, 5.0, 15.2), (3.0, 7.6, 15.0), (2.9, 5.0, 16.2), (2.4, 7.4, 16.0), (4.6, 5.0, 15.6), (3.9, 7.4, 15.4))])
        # the heart: a furnace door in a bronze ring
        for k in range(12):
            a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            hull('braz', [(x, r_ * math.cos(t), 12.4 + r_ * math.sin(t)) for t in (a0, a1) for r_ in (2.0, 2.8) for x in (4.2, 5.5)])
        cyl('zar_c', (4.3, 0, 12.4), 2.0, 0.5, 10, rot=(0, math.pi / 2, 0))
        for k in range(5):
            t = 2 * math.pi * k / 5 + 0.3
            hull('zelazo', [(x, r_ * math.cos(t + d), 12.4 + r_ * math.sin(t + d)) for r_, w in ((0.5, 0.5), (2.1, 0.16)) for d in (-w, w) for x in (4.5, 5.1)])
        cyl('zar', (4.5, 0, 12.4), 0.7, 0.8, 7, rot=(0, math.pi / 2, 0))
        # shoulders: boulders under lapped, bronze-edged plates; the right one's plates still missing
        for s in (-1, 1):
            blob('golem', (0.0, s * 9.4, 13.8), (3.3, 2.9, 3.3), 6100 + (s > 0), 16)
        for k in range(3):
            o = k * 1.35
            hull('golem_m', [(x, y, z) for x, y, z in ((-3.6, 7.4 + o, 17.6 - o * 0.7), (3.6, 7.4 + o, 17.6 - o * 0.7), (-4.0, 10.2 + o, 15.8 - o * 1.2), (4.0, 10.2 + o, 15.8 - o * 1.2),
                                                       (-3.4, 7.4 + o, 16.8 - o * 0.7), (3.4, 7.4 + o, 16.8 - o * 0.7), (-3.8, 9.8 + o, 15.0 - o * 1.2), (3.8, 9.8 + o, 15.0 - o * 1.2))])
            hull('braz', [(x, y, z) for x in (-4.1, 4.1) for y, z in ((10.0 + o, 16.1 - o * 1.2), (10.6 + o, 15.6 - o * 1.2), (10.4 + o, 15.0 - o * 1.2))])
        hull('czern', [(1.3 * math.cos(t), y, 11.4 + 1.3 * math.sin(t)) for t in [math.pi * k / 4 for k in range(8)] for y in (11.2, 12.4)])
        # neck and head: a smith's helm like the furnace's, the eyes barely alight
        cyl('golem2', (0, 0, 16.4), 2.6, 2.0, 8, 2.1)
        H = 18.0
        sym('golem', [(-2.6, 2.4, H), (2.6, 2.2, H), (-3.0, 3.0, H + 3.4), (3.2, 2.8, H + 3.4), (-2.6, 2.6, H + 4.6), (2.8, 2.5, H + 4.6)])
        sym('golem_m', [(-3.4, 3.4, H + 3.9), (3.6, 3.2, H + 3.9), (-3.3, 3.3, H + 4.8), (3.5, 3.1, H + 4.8), (-2.2, 2.0, H + 6.8), (2.0, 1.9, H + 6.8), (-0.8, 0.8, H + 7.7),
                        (0.8, 0.8, H + 7.7)])
        hull('braz', [(x, y, z) for y in (-0.4, 0.4) for x, z in ((3.2, H + 4.0), (4.1, H + 4.0), (3.9, H + 5.0), (2.3, H + 7.4), (0.6, H + 8.4), (0.6, H + 7.2))])
        sym('braz2', [(3.0, 3.35, H + 3.7), (3.9, 3.2, H + 3.8), (3.0, 3.35, H + 4.6), (3.7, 3.2, H + 4.6)])
        hull('golem', [(x, y, z) for x, y, z in ((3.0, -0.5, H + 3.8), (3.0, 0.5, H + 3.8), (4.2, -0.4, H + 3.6), (4.2, 0.4, H + 3.6), (3.0, -0.8, H + 1.9), (3.0, 0.8, H + 1.9),
                                                (4.5, -0.6, H + 2.0), (4.5, 0.6, H + 2.0))])
        for s in (-1, 1):
            hull('czern', [(x, s * y, z) for y, z in ((0.8, H + 2.6), (2.4, H + 2.9), (2.4, H + 3.8), (0.8, H + 3.6)) for x in (2.6, 3.25)])
            hull('zar_c', [(x, s * y, z) for y, z in ((1.0, H + 2.9), (2.1, H + 3.1), (2.1, H + 3.55), (1.0, H + 3.4)) for x in (2.8, 3.4)])
            hull('golem_m', [(x, s * y, z) for x, y, z in ((2.8, 0.1, H + 1.8), (4.2, 0.1, H + 1.8), (2.8, 2.6, H + 0.9), (3.7, 2.6, H + 0.9), (2.8, 0.1, H + 0.9), (3.9, 0.1, H + 0.8),
                                                          (2.8, 2.9, H + 1.7), (3.5, 2.9, H + 1.7))])
            for u, L in ((0.5, 3.4), (1.6, 2.5)):       # the beard's plates
                hull('golem2' if u < 1 else 'golem_m', [(x, s * y, z) for x, y, z in ((2.4, u - 0.48, H + 1.0), (3.7, u - 0.48, H + 1.0), (2.4, u + 0.5, H + 1.0), (3.7, u + 0.5, H + 1.0),
                                                                                    (2.6, u - 0.3, H + 1.0 - L), (3.6, u - 0.3, H + 1.0 - L), (2.6, u + 0.3, H + 1.2 - L), (3.6, u + 0.3, H + 1.2 - L))])
        # the finished arm, its hand on the cradle
        limb('golem', (0.0, -10.0, 12.4), (1.2, -11.0, 6.8), 2.1, 1.8, 7)
        limb('golem', (1.0, -11.0, 7.2), (7.0, -10.6, 3.6), 1.9, 2.3, 7)
        limb('golem_m', (3.0, -10.9, 6.0), (6.6, -10.65, 3.85), 2.35, 2.75, 7)
        limb('braz', (6.0, -10.7, 4.2), (6.7, -10.65, 3.8), 2.85, 2.85, 7)
        hull('golem2', [(x, y, z) for x in (6.8, 9.6) for y in (-12.4, -8.9) for z in (1.2, 4.4)])
        for j in range(4):
            hull('golem', [(x, y, z) for y in (-12.4 + j * 0.9, -11.62 + j * 0.9) for x, z in ((9.4, 1.8), (9.4, 4.2), (11.6, 2.8), (11.9, 0.6), (10.9, 0.4))])
    # the cradle
    base = Matrix.Translation((GX, GY, 0)) @ Euler((0, 0, rz)).to_matrix().to_4x4()
    with place((GX, GY, 0.0), rz=rz):
        for s in (-1, 1):
            boxr('belki', -12.0, 12.0, s * 6.0 - 1.0, s * 6.0 + 1.0, 0.0, 1.6)
            for x in (-11.6, 11.6):
                boxr('rdza', x - 0.7, x + 0.7, s * 6.0 - 1.15, s * 6.0 + 1.15, 0.1, 1.75)
        for x in (-10.6, 8.6):
            boxr('drewno', x - 1.0, x + 1.0, -7.4, 7.4, 1.6, 2.8)
        boxr('kamien_k2', -3.5, 3.5, -5.4, 5.4, 0.0, 2.9)
        boxr('kamien_k2', 6.0, 13.5, -14.0, -8.6, 0.0, 1.5)
    for yl in (-5.0, 0.0, 5.0):
        beam('drewno', base @ Vector((-10.6, yl, 2.6)), Mw @ Vector((-3.6, yl, 11.0)), 0.9, 1.1)
    for s in (-1, 1):
        sp = Mw @ Vector((0.4, s * 12.2, 13.4 if s > 0 else 15.0))
        gp = base @ Vector((4.0, s * 17.6, 0.5))
        chain(sp, gp, 2.4, 1.5)
        frus('zelazo', (gp.x, gp.y, 0.0), (2.6, 2.6), (1.8, 1.8), 1.0, 0.4)
    solid_at((GX, GY), 12.2, 7.4, (-0.5, 2.8), rz)
    p = base @ Vector((-2.4, 0, 0))
    solid_at((p.x, p.y), 5.6, 9.6, (2.8, 14.0), rz)
    p = base @ Vector((-6.0, 0, 0))
    solid_at((p.x, p.y), 5.6, 12.0, (12.0, 24.0), rz)
    p = base @ Vector((8.6, -11.2, 0))
    solid_at((p.x, p.y), 4.8, 3.0, (-0.5, 5.6), rz)
    # the left arm on trestles, waiting: bronze-bound forearm, an open hand
    c, r2 = (-31.5, -43.0), 0.32
    with place((*c, 0.0), rz=r2):
        for x in (-6.5, 2.0):
            boxr('drewno', x - 0.9, x + 0.9, -2.8, 2.8, 0.0, 0.9)
        limb('golem', (-10.0, 0.0, 2.9), (-3.0, 0.0, 2.8), 2.2, 1.9, 7)
        hull('golem_m', [(x, y, z) for x in (-10.6, -8.0) for y, z in ((-2.5, 1.0), (2.5, 1.0), (-2.7, 3.6), (2.7, 3.6), (-1.6, 5.3), (1.6, 5.3))])
        limb('golem', (-3.4, 0.0, 2.8), (4.2, 0.0, 3.1), 1.9, 2.4, 7)
        limb('golem_m', (-1.2, 0.0, 2.9), (3.6, 0.0, 3.1), 2.3, 2.8, 7)
        limb('braz', (2.9, 0.0, 3.1), (3.8, 0.0, 3.1), 2.95, 2.95, 7)
        with place((-0.35, 0.0, 0.0)):          # the hand, set into the wrist
            hull('golem2', [(x, y, z) for x in (4.4, 7.6) for y in (-2.2, 2.2) for z in (1.3, 4.6)])
            for j in range(4):
                y = -2.2 + j * 1.13
                hull('golem', [(x, y + d, z) for d in (0.0, 0.95) for x, z in ((7.5, 2.2), (7.5, 4.4), (10.2, 4.2), (11.6, 2.6), (11.4, 1.0), (10.4, 1.2))])
            hull('golem', [(x, y, z) for x, y, z in ((4.8, 2.0, 1.6), (6.6, 2.0, 1.6), (4.8, 2.0, 3.6), (6.6, 2.0, 3.6), (7.4, 4.4, 1.0), (8.8, 3.9, 1.0), (7.4, 4.4, 2.6), (8.8, 3.9, 2.6))])
        cyl('zar_c', (-10.55, 0, 2.9), 1.1, 0.3, 7, rot=(0, -math.pi / 2, 0))
    solid_at((c[0] + 0.4 * math.cos(r2), c[1] + 0.4 * math.sin(r2)), 11.0, 2.7, (-0.5, 5.0), r2)
    # the leg on timber blocks
    c, r2 = (-56.6, -36.4), -0.3
    with place((*c, 0.0), rz=r2):
        for x in (-6.0, 5.0):
            boxr('drewno', x - 1.2, x + 1.2, -2.8, 2.8, 0.0, 1.6)
        limb('golem', (-9.0, 0.0, 4.0), (-1.0, 0.0, 3.8), 2.7, 2.2, 7)
        hull('golem_m', [(x, y, z) for x, y, z in ((-1.6, -2.4, 1.8), (-1.6, 2.4, 1.8), (1.4, -2.4, 1.8), (1.4, 2.4, 1.8), (-1.8, -2.6, 5.2), (-1.8, 2.6, 5.2), (1.6, -2.6, 5.2),
                                                  (1.6, 2.6, 5.2), (-0.6, -1.4, 7.0), (-0.6, 1.4, 7.0), (0.6, -1.4, 7.0), (0.6, 1.4, 7.0))])
        limb('golem', (1.0, 0.0, 3.8), (7.0, 0.0, 3.6), 2.0, 2.3, 7)
        limb('golem_m', (2.6, 0.0, 3.8), (6.4, 0.0, 3.65), 2.4, 2.7, 7)
        hull('golem2', [(x, y, z) for x in (7.0, 10.6) for y in (-2.6, 2.6) for z in (1.0, 5.6)] + [(12.4, y, z) for y in (-2.4, 2.4) for z in (1.0, 9.0)] +
             [(10.4, y, 8.8) for y in (-2.2, 2.2)])
        limb('braz', (-8.9, 0.0, 4.0), (-7.6, 0.0, 4.0), 2.95, 2.9, 7)
        for z in (2.2, 4.3, 6.4):       # the sole's iron treads
            hull('golem_m', [(x, y, z + d) for x in (12.2, 12.8) for y in (-1.9, 1.9) for d in (0.0, 1.0)])
        hull('braz', [(x, y, z) for x in (10.2, 12.6) for y in (-2.6, 2.6) for z in (8.3, 9.2)])
    solid_at((c[0] + 1.6 * math.cos(r2), c[1] + 1.6 * math.sin(r2)), 10.8, 2.8, (-0.5, 6.0), r2)


# ---------------------------------------------------------------- rails, ore carts, the adit
def rail_path():
    pts = []
    x = 64.0
    while x > 61.0:
        pts.append(Vector((x, -40.0, 0)))
        x -= 1.9
    for k in range(8):
        a = math.pi / 2 + (math.pi / 2) * k / 7
        pts.append(Vector((60.5 + 8.0 * math.cos(a), -48.0 + 8.0 * math.sin(a), 0)))
    y = -50.0
    while y > -62.0:
        pts.append(Vector((52.5, y, 0)))
        y -= 1.9
    return pts


def cart(c, rz, load=True, tipped=False, seed=0):
    rr = random.Random(seed)
    with place(c, rz=rz, rx=(1.45 if tipped else 0.0)):
        hull('rdza', [(x * 1.6, y * 1.6, 0.9) for x in (-1, 1) for y in (-1, 1)] + [(x * 2.0, y * 1.45, 2.8) for x in (-1, 1) for y in (-1, 1)])
        boxr('czern', -1.8, 1.8, -1.25, 1.25, 2.6, 2.9)
        for x in (-1.3, 1.3):
            hull('zelazo', [(x + dx, y * (1.48 + (z - 0.9) * 0.22), z) for dx in (-0.2, 0.2) for y in (-1, 1) for z in (0.85, 3.0)])
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl('zelazo', (sx * 1.1, sy * 1.15, 0.75), 0.6, 0.3, 8, rot=(sy * math.pi / 2, 0, 0))
        if load and not tipped:
            for k in range(6):
                rock('ruda2' if k % 3 == 0 else 'ruda', (rr.uniform(-1.2, 1.2), rr.uniform(-0.7, 0.7), 2.9), (rr.uniform(0.6, 0.9),) * 3, seed * 10 + k, 7)


def rails():
    global G
    G = 'tory'
    rr = random.Random(71)
    pts = rail_path()
    for i in range(len(pts) - 1):
        a, b_ = pts[i], pts[i + 1]
        d = (b_ - a).normalized()
        n = Vector((-d.y, d.x, 0))
        c = (a + b_) / 2
        beam('belki', c - n * 1.9 + Vector((0, 0, 0.12)), c + n * 1.9 + Vector((0, 0, 0.12)), 0.45, 0.8)
        for s in (-1, 1):
            beam('zelazo', a + n * 1.15 * s + Vector((0, 0, 0.45)), b_ + n * 1.15 * s + Vector((0, 0, 0.45)), 0.3, 0.3)
    e = pts[-1]
    boxr('kamien_k2', e.x - 2.2, e.x + 2.2, e.y - 1.8, e.y - 0.4, 0.0, 1.8)
    boxr('belki', e.x - 2.0, e.x + 2.0, e.y - 0.6, e.y - 0.1, 0.9, 1.6)
    p, q = pts[5], pts[6]
    cart(((p.x + q.x) / 2, (p.y + q.y) / 2, 0.0), math.atan2(q.y - p.y, q.x - p.x), True, False, 3)
    solid_at(((p.x + q.x) / 2, (p.y + q.y) / 2), 2.0, 1.6, (-0.5, 3.0), math.atan2(q.y - p.y, q.x - p.x))
    cart((52.5, -56.4, 0.0), math.pi / 2, True, False, 4)
    solid_at((52.5, -56.4), 2.0, 1.6, (-0.5, 3.0), math.pi / 2)
    # the adit in a basalt outcrop on the east edge
    G = 'sztolnia'
    AY = -40.0
    for k in range(7):
        rock('bazalt' if k % 2 else 'bazalt3', (69.5 + rr.uniform(-0.5, 2.5), AY - 12.0 + k * 3.9, 0.0),
             (rr.uniform(4, 5.5), rr.uniform(3, 4), rr.uniform(9, 16)), 1400 + k, 12, 0.3)
    boxr('czern', 63.6, 67.0, AY - 3.0, AY + 3.0, 0.0, 6.6)
    for s in (-1, 1):
        with place((64.0, AY + s * 4.0, 0.0)):
            frus('kamien_k2', (0, 0, 0), (4.4, 3.0), (4.0, 2.6), 1.0, 0.4)
            frus('kamien_k', (0, 0, 1.0), (3.6, 2.2), (3.2, 1.9), 6.2, 0.3)
            frus('braz2', (0, 0, 5.6), (3.5, 2.2), (3.45, 2.15), 0.5, 0.3)
            boxr('zar', -1.95, -1.4, -0.3, 0.3, 2.0, 4.8)
    hull('kamien_k', [(x, AY + s * y, z) for s in (-1, 1) for x in (61.9, 66.0) for y, z in ((5.6, 7.2), (5.6, 8.6), (3.4, 10.4))])
    mask(lambda u, v, o: (61.95 - o, AY - u, 8.9 + v * 0.8), 0.95)
    pedestal((60.0, AY + 6.6, 0.0), 3.2)
    solid((62.0, 72.0), (AY - 14.0, AY - 2.8), (-0.5, 9.0))
    solid((62.0, 72.0), (AY + 2.8, AY + 12.5), (-0.5, 9.0))
    solid((64.2, 72.0), (AY - 3.0, AY + 3.0), (-0.5, 9.0))


# ---------------------------------------------------------------- slag heaps, obsidian, ash
def heap(c, r, h, seed, glow=True, tall=True):
    """A slag heap: a cone tipped in layers, clinker on its skirt, a tongue of it still glowing."""
    rr = random.Random(seed)
    x, y = c
    n = 11
    rim = [(2 * math.pi * (k + rr.uniform(-0.2, 0.2)) / n, rr.uniform(0.86, 1.08)) for k in range(n)]

    def at(t, a, q):
        return (x + r * q * t * math.cos(a), y + r * q * t * math.sin(a), h * (1 - t) ** 0.85)
    for m, t0, t1 in (('zuzel', 1.0, 0.62), ('zuzel2', 0.64, 0.3), ('zuzel', 0.32, 0.0)):
        lo = [at(t0, a, q) for a, q in rim]
        hi = [at(t1, a + 0.12, q) for a, q in rim]
        hull(m, [(px, py, max(-0.2, pz - (0.4 if t0 == 1.0 else 0.35))) for px, py, pz in lo] + hi)
    for k in range(7):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0.75, 1.12) * r
        rock('zuzel2' if k % 2 else 'zuzel', (x + d * math.cos(a), y + d * math.sin(a), 0.1), (r * 0.17, r * 0.14, h * 0.2 + 0.3), seed * 3 + k, 8, 0.3)
    if glow:                    # the last tipping, still red between the crusts
        a = rr.uniform(3.6, 4.4)
        for i in range(5):
            t = 0.12 + i * 0.15
            px, py, pz = at(t, a + (0.16 if i % 2 else -0.12), 0.97)
            blob('zar' if i < 2 else 'zar_c', (px, py, pz - 0.05), (0.13 * r, 0.1 * r, 0.32), seed * 9 + i, 9, (0, 0, a))
    if r > 4:
        solid_at((x, y), r * 0.62, r * 0.62, (-0.5, h * 0.42))
        solid_at((x, y), r * 0.36, r * 0.36, (h * 0.42, h * 0.72))


def slag():
    global G
    G = 'zuzel'
    heap((60.5, -61.0), 6.0, 5.0, 82)
    heap((36.0, -68.0), 5.0, 3.6, 81)
    heap((-57.0, 1.6), 5.8, 4.4, 83)
    heap((46.0, 44.0), 8.5, 6.6, 84)
    heap((56.0, 57.0), 6.0, 4.0, 85, False)
    heap((0.5, 76.6), 3.8, 2.3, 86)
    rr = random.Random(87)
    for k, (x, y) in enumerate(((-64.0, -8.0), (42.0, 29.5), (54.0, 33.0), (-62.0, 29.5), (30.0, -70.0))):
        for j in range(4):
            shard('obsydian' if j % 2 else 'obsydian2', (x + rr.uniform(-2, 2), y + rr.uniform(-1.6, 1.6), -0.1), rr.uniform(1.5, 4.0), rr.uniform(0.6, 1.1),
                  1500 + k * 7 + j)
    # ash drifted against the walls' feet
    G = 'popiol'
    for k, (x, y, a, b_, h, t) in enumerate(((-26.0, -66.4, 6.5, 2.2, 1.0, 0.0), (20.0, -67.6, 4.6, 2.0, 0.9, -0.15), (-51.0, -62.6, 7.5, 2.4, 1.2, 0.0),
                                           (-65.0, -52.0, 5.5, 2.2, 1.1, 1.57), (-65.0, 48.0, 8.0, 2.4, 1.3, 1.57), (-52.0, 65.0, 6.5, 2.4, 1.2, 0.0),
                                           (37.0, 64.0, 7.0, 2.8, 1.3, 1.45), (64.0, -20.0, 6.0, 2.4, 1.1, 1.57), (-60.0, -25.0, 4.5, 2.6, 0.9, 0.4))):
        rr = random.Random(5000 + k)
        c, s = math.cos(t), math.sin(t)
        pts = []
        for i in range(12):
            q = 2 * math.pi * i / 12
            for f, z in ((1.0, -0.15), (0.62, h * 0.72), (0.2, h)):
                u, v = a * f * math.cos(q) * rr.uniform(0.92, 1.08), b_ * f * math.sin(q)
                pts.append((x + u * c - v * s, y + u * s + v * c, z))
        hull('popiol', pts)


# ---------------------------------------------------------------- the broken workshops
def ruins():
    global G
    G = 'ruiny'
    rr = random.Random(91)

    def corner(x, y, h, z0=0.0):
        frus('kamien_k2', (x, y, z0), (3.4, 3.4), (3.1, 3.1), 1.1, 0.4)
        frus('kamien_k', (x, y, z0 + 1.1), (2.6, 2.6), (2.2, 2.2), h - 1.1, 0.3)
        frus('braz2', (x, y, z0 + h - 1.0), (2.45, 2.45), (2.4, 2.4), 0.5, 0.3)
        frus('kamien_k2', (x, y, z0 + h), (2.4, 2.4), (3.0, 3.0), 0.7, 0.4)
        solid_at((x, y), 1.4, 1.4, (-0.5, h))
    # south-west: the pattern store: the colossus's finger and knuckle patterns on their shelf, a cold hearth
    ruin_wall((-62.0, -60.0), (-41.0, -60.0), 6.8, 101, 0.7, full=0.35)
    ruin_wall((-62.0, -46.5), (-62.0, -60.0), 8.0, 102, 0.5, full=0.4)
    corner(-62.0, -60.0, 9.4)
    corner(-40.4, -60.0, 5.6)
    frus('kamien_k2', (-57.0, -56.4, 0), (6.4, 3.8), (5.8, 3.4), 2.4, 0.4)
    boxr('wegiel', -59.2, -54.8, -57.6, -55.2, 2.3, 2.7)
    boxr('drewno', -52.0, -43.0, -58.4, -56.0, 1.5, 2.0)
    for x in (-51.0, -44.0):
        boxr('belki', x - 0.4, x + 0.4, -58.2, -56.2, 0.0, 1.5)
    for j in range(4):
        frus('golem2' if j % 2 else 'golem', (-50.6 + j * 2.1, -57.2, 2.0), (1.7, 1.8), (1.2, 1.3), 1.4 + 0.35 * (j % 3), 0.3)
    solid((-60.2, -53.8), (-58.4, -54.4), (-0.5, 2.6))
    solid((-52.0, -43.0), (-58.4, -56.0), (-0.5, 2.2))
    # north-west: the charcoal house by the way round the hall
    ruin_wall((-62.0, 36.0), (-42.0, 36.0), 8.2, 111, 0.6, full=0.3)
    ruin_wall((-62.0, 62.0), (-62.0, 36.0), 10.8, 112, 0.5, full=0.35)
    ruin_wall((-62.0, 62.0), (-46.0, 62.0), 10.8, 113, 0.6, full=0.4)
    corner(-62.0, 62.0, 13.6)
    corner(-62.0, 36.0, 10.0)
    corner(-41.6, 36.0, 6.4)
    for x, y, r_, h, sd in ((-53.6, 56.0, 5.6, 5.0, 171), (-56.6, 47.0, 4.4, 3.6, 172)):
        q = random.Random(sd)
        hull('wegiel', [(x + r_ * f * math.cos(2 * math.pi * i / 10) * q.uniform(0.9, 1.1), y + r_ * f * math.sin(2 * math.pi * i / 10) * q.uniform(0.9, 1.1), z)
                        for f, z in ((1.0, -0.1), (0.5, h * 0.7), (0.15, h)) for i in range(10)])
        for i in range(6):
            a = q.uniform(0, 6.28)
            rock('wegiel', (x + r_ * 1.05 * math.cos(a), y + r_ * 1.05 * math.sin(a), 0.2), (0.8, 0.7, 0.6), sd * 7 + i, 7)
        solid_at((x, y), r_ * 0.6, r_ * 0.6, (-0.5, h * 0.5))
    for k in range(7):
        rock('bazalt2' if k % 2 else 'kamien_k2', (rr.uniform(-47, -42), rr.uniform(41, 58), 0.1), (rr.uniform(0.8, 1.6),) * 2 + (rr.uniform(0.5, 1.1),), 1700 + k, 7)
    for k in range(9):          # rubble of the hall's broken east wall
        box('bazalt2' if k % 3 else 'kamien_k2', (34.6 + rr.uniform(-0.6, 3), 52 + k * 1.9, 0.6), (rr.uniform(1.6, 2.8), rr.uniform(1.2, 2.0), rr.uniform(1.0, 1.7)),
            (rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0, 3)))
    ruin_wall((62.0, -8.0), (62.0, -26.0), 6.8, 131, 0.6, 1.7, full=0.3)


# ---------------------------------------------------------------- everything of the model, in one call
def build_scene():
    entrance()
    plaza()
    channel()
    hall()
    smoke()
    forge_inside()
    crucible()
    casting_floor()
    weapons()
    golem()
    rails()
    slag()
    ruins()


# ---------------------------------------------------------------- render-only context
def context_scene():
    global G
    G = 'ctx'
    rr = random.Random(9)
    F = 1200
    # ground with a slot for the channel (inside the model) and the Fire Vein continuing west
    poly('c_ash', [(-F, -F, 0), (F, -F, 0), (F, CH_Y0 - 2.6, 0), (-F, CH_Y0 - 2.6, 0)])
    poly('c_ash', [(-F, CH_Y1 + 2.6, 0), (F, CH_Y1 + 2.6, 0), (F, F, 0), (-F, F, 0)])
    poly('c_ash', [(CH_X1, CH_Y0 - 2.6, 0), (F, CH_Y0 - 2.6, 0), (F, CH_Y1 + 2.6, 0), (CH_X1, CH_Y1 + 2.6, 0)])
    # the Fire Vein beyond the weir: lava continuing west in the same slot, rough rock banks
    poly('c_rock', [(-F, CH_Y0 - 2.6, -4.6), (CH_X0, CH_Y0 - 2.6, -4.6), (CH_X0, CH_Y1 + 2.6, -4.6), (-F, CH_Y1 + 2.6, -4.6)])
    boxr('c_lava', -F, CH_X0 - 1.0, CH_Y0 - 1.0, CH_Y1 + 1.0, -4.5, LAVA_Z - 1.4)
    x = CH_X0 - 4
    while x > -420:
        for s_ in (-1, 1):
            y = (CH_Y0 - 1.6) if s_ < 0 else (CH_Y1 + 1.6)
            rock('c_rock2' if int(x) % 2 else 'c_rock', (x, y, -1.0), (rr.uniform(4, 7), 1.8, rr.uniform(1.6, 3.2)),
                 int(-x) * 3 + (s_ > 0), 9, 0.3)
        hull('c_crust', [(x + rr.uniform(-3, 3) + dx, rr.uniform(CH_Y0 + 1, CH_Y1 - 3) + dy, LAVA_Z - 1.4 + dz)
                         for dx, dy in ((0, 0), (2.5, 0.5), (1.4, 2.0), (-0.6, 1.4)) for dz in (0, 0.2)])
        x -= 9.0
    for x in (-90.0, -150.0, -220.0, -300.0):
        LIGHTS.append(((x, (CH_Y0 + CH_Y1) / 2, 1.5), 1200, (1.0, 0.45, 0.15)))
    # surrounding basalt crags and ash drifts
    k = 0
    while k < 34:
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(95, 260)
        x, y = math.cos(a) * d * 1.1, math.sin(a) * d
        if y < -60 and abs(x) < 30:
            continue
        if abs(y - 18) < 30 and x < -60:
            continue
        rock('c_rock' if k % 2 else 'c_rock2', (x, y, 1), (rr.uniform(8, 18), rr.uniform(6, 12), rr.uniform(5, 18)),
             3100 + k, 11, flat=0.3)
        k += 1
    for k in range(26):
        a = rr.uniform(0, 2 * math.pi)
        d = rr.uniform(80, 200)
        x, y = math.cos(a) * d * 1.2, math.sin(a) * d
        if (y < -60 and abs(x) < 26) or (abs(y - 18) < 26 and x < -60):
            continue
        rock('c_ash2' if k % 2 else 'c_ash3', (x, y, -1.5), (rr.uniform(18, 40), rr.uniform(10, 20), rr.uniform(2, 5)),
             3300 + k, 12, 0.2)
    # the Forge Mountain to the north-east, far ridges, the crater's glow and plume
    for k in range(14):
        x = -1500 + k * 230 + rr.uniform(-60, 60)
        y = 1150 + rr.uniform(-150, 150)
        cyl('c_far' if k % 2 else 'c_far2', (x, y, -5), rr.uniform(180, 260), rr.uniform(110, 230), 6, 0.0,
            (0, 0, rr.uniform(0, 3)))
    cyl('c_far2', (700, 520, -5), 300, 330, 7, 30)
    cyl('c_far', (520, 760, -5), 220, 240, 6, 20)
    VX, VY = -420.0, 1500.0
    cyl('c_volc', (VX, VY, -10), 480, 380, 12, 80)
    cyl('c_lava', (VX, VY, 367), 76, 4, 12, 68)
    for k in range(4):
        a = -math.pi / 2 + (k - 1.5) * 0.3
        beam('c_lava', (VX + 74 * math.cos(a), VY + 74 * math.sin(a), 364),
             (VX + 300 * math.cos(a), VY + 300 * math.sin(a), 130), 4.0, 10.0)
    for k in range(6):
        blob('c_smoke' if k % 2 else 'c_smoke2', (VX + k * 55, VY + 40 + k * 30, 430 + k * 70),
             (80 + k * 18, 70 + k * 12, 50 + k * 8), 3400 + k, 14)
    for (fx, fy, fz, frz) in FIGS:
        with place((fx, fy, fz), rz=frz), scaled(1 / 1.22):      # (5 studs of the game's world)
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


FIGS = [(0.0, -76.0, 0.4, 0.0), (5.0, 33.6, 2.0, 0.4), (26.0, -38.5, 0.6, 2.2)]


def material(name):
    m = bpy.data.materials.get(name)
    if m:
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
    if g != 'ctx':
        out.normal_update()

        def hidden(f):
            zs_ = [v.co.z for v in f.verts]
            c = f.calc_center_median()
            if f.normal.z > -0.98:
                return False
            return max(zs_) <= 0.12 or (HZ - 0.4 <= min(zs_) and max(zs_) <= HZ + 0.06 and abs(c.x) < 32 and 30 < c.y < 72)
        bmesh.ops.delete(out, geom=[f for f in out.faces if hidden(f)], context='FACES')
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
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.55'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 4.2
    sun.data.color = (1.0, 0.62, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(66), 0, math.radians(-40)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.5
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
    shots = [
        ((0.0, -88.0, 10.0), (0.0, 10.0, 11.5), 20, 'PERSP'),          # (1) from the road, before the gate
        ((9.0, -20.0, 13.0), (32.0, -48.0, 2.0), 21, 'PERSP'),         # (2) the Elite's casting floor
        ((-7.0, 17.0, 11.0), (1.5, 50.0, 11.5), 21, 'PERSP'),           # (3) the court: the anvil before the furnace
        ((-46.0, -112.0, 96.0), (3.0, 1.0, 0.0), 31, 'PERSP'),        # (4) from above
    ]
    if arg('--cam'):
        v = [float(t) for t in arg('--cam').split(',')]
        shots = [((v[0], v[1], v[2]), (v[3], v[4], v[5]), v[6], 'PERSP')]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        look_at(cam, tgt)
        cam.data.type = kind
        if kind == 'ORTHO':
            cam.data.ortho_scale = 232.0
            cam.rotation_euler = (0, 0, 0)
        else:
            cam.data.lens = lens
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_scene()
    sc = bpy.context.scene
    model = bpy.data.collections.new('kuznia_lawy')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(BM):
        o = build_group(g, BM[g], model)
        objs.append(o)
        print('  %-18s %6d tris  %d mats' % (o.name, tris([o]), len(o.data.materials)))
    BM.clear()
    n = tris(objs)
    ref = marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)],
          [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p, _, _ in LIGHTS])
    with open(os.path.join(HERE, 'stats.txt'), 'w') as f:
        f.write('%s tris=%d bbox=%s..%s\n' % (VER, n, [round(min(v[i] for v in vs), 1) for i in range(3)],
                                             [round(max(v[i] for v in vs), 1) for i in range(3)]))
        for o in objs:
            f.write('%s %d\n' % (o.name, tris([o])))
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        build_group('ctx', BM['ctx'], ctxc)
        render_all()


main()
