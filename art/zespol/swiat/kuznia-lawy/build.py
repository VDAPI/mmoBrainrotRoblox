"""Kuźnia przy Lawie v01 (swiat.kuznia-lawy): the Lava Forge of Spalone Pustkowia (lvl 45-70), a hunting ground.

An ancient dwarven forge built over a stone-lined lava channel (the Fire Vein), now overrun by fire golems and ash
creatures. North of the channel the monumental forge hall on its plinth: basalt walls with dwarven pilasters and a
corbelled gate, the east half of the roof burnt open to the charred rafters, three chimney stacks venting smoke.
Inside a huge anvil on a stepped dais with a glowing bar on it, the great hearth under its stone hood, giant
bellows, a quench trough, ingots and a giant hammer. The channel runs east-west across the site, fed in the east by
a tall sluice tower (a lava reservoir on top, a lava fall through a bronze sluice gate). From the tower a stone
raised stone sluice carries lava to the ladle basin on the crucible gantry: a bronze crucible tilting between two trunnion pillars (no beam
over it), pouring into a stone runnel that feeds three casting moulds (ingots, golem finger bars, a shoulder disc).
A wide stone bridge crosses the channel from the forecourt to the hall's porch. West of the forecourt a colossal
stone-and-iron golem torso reclines on a timber work cradle, chained down, inactive (dark rune grooves, a faint
ember core); its head, an arm and a leg lie on blocks around it. South-east ore carts on rails run from a dwarven
adit to a slag dump; heaps of slag and obsidian; broken workshop walls south-west and north-west; the paved
forecourt with a bronze ring inlay is left open for the monsters.

Units: 1 Blender unit = 1 stud. Origin = centre of the forecourt at ground level; the approach road comes from -Y
(game +Z). Blender Z up, the GLB is Y up. One object per element group (kuznia_<group>), each with its own material
slots, object origin = bottom centre; the 1-stud marker cube `world_lava_forge_01__ref` sits at the scene origin.
The lava channel is sunk below 0 (lava at -2.0, bed -4.0): terrain must leave the strip x -66..62, y 11..25.4 open
(see WPISY.md).

    /tmp/bpyenv/bin/python build.py --ver v01 [--no-render] [--samples 24] [--shots 1234]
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
    'ruda2': '#A86A3A', 'wegiel': '#1E1A19',
    # timber, leather
    'drewno': '#5A4434', 'belki': '#33261E', 'skora': '#6A4632', 'skora2': '#52372A',
    # golem
    'golem': '#6E6A64', 'golem2': '#585550', 'golem_m': '#46494F', 'runa_c': '#2A2422',
    # smoke
    'dym': '#4A4448', 'dym2': '#5C5458',
}
EMIT = {'lawa': 1.35, 'lawa2': 2.1, 'zar': 2.4, 'zar_c': 0.7, 'okno': 2.2, 'ogien': 2.6, 'plomien': 2.2}
ROUGH = {'obsydian': 0.15, 'obsydian2': 0.2, 'braz': 0.45, 'braz2': 0.5, 'zelazo': 0.6, 'golem_m': 0.55,
         'olej': 0.1, 'skora': 0.7}
METAL = {'braz': 0.6, 'braz2': 0.5, 'zelazo': 0.4, 'golem_m': 0.3}
CTX = {'c_ash': '#6E6862', 'c_ash2': '#5E5954', 'c_ash3': '#7C766F', 'c_rock': '#2E2C32', 'c_rock2': '#3C3940',
       'c_far': '#3A3446', 'c_far2': '#2E2A3A', 'c_volc': '#2A2426', 'c_lava': '#FF6A1F', 'c_smoke': '#3A353B',
       'c_smoke2': '#463F45', 'c_man': '#3C4560', 'c_crust': '#241A18'}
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


# ---------------------------------------------------------------- forecourt paving, road, ring inlay
def plaza():
    global G
    G = 'dziedziniec'
    rr = random.Random(11)
    cx, cy, rx, ry = 0.0, -12.0, 28.0, 24.0
    n = 28
    loop = [(cx + rx * 1.04 * math.cos(2 * math.pi * i / n), cy + ry * 1.04 * math.sin(2 * math.pi * i / n), 0.06)
            for i in range(n)]
    poly('fuga', loop)
    st = 4.3
    for i in range(-7, 8):
        for j in range(-6, 7):
            x, y = cx + i * st + (j % 2) * st / 2, cy + j * st
            e = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
            if e > 1.0:
                continue
            ring = math.hypot(x - cx, y - cy) < 11.5
            if not ring and rr.random() < 0.07:
                continue
            top = 0.3 if ring else rr.uniform(0.2, 0.34)
            tilt = (0, 0, 0) if ring else (rr.uniform(-0.03, 0.03), rr.uniform(-0.03, 0.03), rr.uniform(-0.04, 0.04))
            s = st - 0.32
            if not ring and e > 0.8 and rr.random() < 0.35:   # broken edge slabs
                s *= rr.uniform(0.5, 0.8)
            box('plyty' if rr.random() < 0.6 else 'plyty2', (x, y, top / 2 + 0.03), (s, s, top), tilt)
    # bronze ring inlay with tick marks (a dwarven casting floor, no symbol)
    for r_, w in ((9.2, 0.55), (5.6, 0.4)):
        m = 24
        for k in range(m):
            a0, a1 = 2 * math.pi * k / m, 2 * math.pi * (k + 1) / m
            hull('braz2' if k % 5 == 2 else 'braz', [(cx + (r_ + dr) * math.cos(a), cy + (r_ + dr) * math.sin(a), z)
                                                      for a in (a0, a1) for dr in (-w / 2, w / 2) for z in (0.3, 0.38)])
    for k in range(12):
        a = 2 * math.pi * (k + 0.5) / 12
        hull('braz', [(cx + rr_ * math.cos(a + da), cy + rr_ * math.sin(a + da), z) for rr_ in (6.2, 8.6)
                      for da in (-0.035, 0.035) for z in (0.3, 0.37)])
    cyl('bazalt3', (cx, cy, 0.3), 2.2, 0.5, 8, 1.9)
    cyl('zar_c', (cx, cy, 0.8), 1.2, 0.05, 8)
    # glowing cracks through the paving
    for k, (x, y, a, L) in enumerate(((-15, -22, 0.4, 9), (12, -4, 2.2, 8), (17, -26, 1.2, 7), (-10, 2, 2.8, 6))):
        p = Vector((x, y, 0.18))
        for s in range(4):
            a += rr.uniform(-0.7, 0.7)
            q = p + Vector((math.cos(a), math.sin(a), 0)) * L / 4
            beam('zar_c', p, q, 0.12, 0.35)
            p = q
    # approach road: worn slabs from the south edge to the forecourt
    for j in range(0, 9):
        y = -66 + j * 4.0
        for i in (-1, 0, 1):
            if rr.random() < 0.1:
                continue
            w = rr.uniform(2.6, 3.4)
            box('plyty2' if (i + j) % 2 else 'plyty', (i * 3.4 + rr.uniform(-0.2, 0.2), y + rr.uniform(-0.3, 0.3),
                                                       0.12), (w, 3.5, 0.24), (0, 0, rr.uniform(-0.06, 0.06)))
    # kerb stones along the road
    for j in range(0, 9):
        y = -66 + j * 4.0
        for sx in (-1, 1):
            if rr.random() < 0.3:
                continue
            rock('kamien_k2', (sx * rr.uniform(5.6, 6.4), y, 0.2), (0.9, 1.4, 0.6), 500 + j * 2 + (sx > 0), 8, 0.3)
    # entry pylons with fire bowls
    for sx in (-1, 1):
        brazier((sx * 8.0, -38.0, 0.0), 4.2)


# ---------------------------------------------------------------- the lava channel, sluice tower, bridge
def channel():
    global G
    G = 'kanal'
    rr = random.Random(21)
    x0, x1 = CH_X0, CH_X1
    # bed and inner walls
    boxr('bazalt', x0, x1, CH_Y0 - 0.2, CH_Y1 + 0.2, -4.4, -3.8)
    for y0, y1 in ((CH_Y0 - 2.2, CH_Y0), (CH_Y1, CH_Y1 + 2.2)):
        boxr('bazalt2', x0, x1, y0, y1, -4.2, -0.05)
    # lava surface with bright flow lines and dark crust floes
    boxr('lawa', x0, x1 + 0.5, CH_Y0, CH_Y1, LAVA_Z - 0.6, LAVA_Z)
    for k in range(14):
        y = rr.uniform(CH_Y0 + 1.2, CH_Y1 - 1.2)
        xa = rr.uniform(x0, x1 - 18)
        beam('lawa2', (xa, y, LAVA_Z + 0.02), (xa + rr.uniform(8, 18), y + rr.uniform(-1, 1), LAVA_Z + 0.02), 0.05,
             rr.uniform(0.4, 0.9))
    for k in range(46):
        x = rr.uniform(x0 + 2, x1 - 2)
        y = rr.uniform(CH_Y0 + 0.8, CH_Y1 - 0.8)
        s = rr.uniform(0.7, 2.0)
        pts = [(x + s * rr.uniform(0.7, 1.3) * math.cos(a), y + s * rr.uniform(0.5, 1.0) * math.sin(a), LAVA_Z + dz)
               for a in (0.3, 1.5, 2.7, 3.9, 5.1) for dz in (0.03, 0.18)]
        hull('skorupa', pts)
    # coping stones on both banks (dwarven blocks with a few missing / shifted)
    x = x0
    while x < x1 - 0.5:
        L = rr.uniform(2.6, 3.6)
        for y0, y1 in ((CH_Y0 - 2.6, CH_Y0 + 0.25), (CH_Y1 - 0.25, CH_Y1 + 2.6)):
            if -8 < x < 8 or rr.random() < 0.06:
                continue
            kk = rr.random()
            box('kamien_k' if kk < 0.7 else 'kamien_k2', ((x + min(x + L, x1)) / 2, (y0 + y1) / 2, 0.3),
                (min(x + L, x1) - x - 0.15, y1 - y0, 0.7), (0, 0, rr.uniform(-0.02, 0.02)))
        x += L
    # obsidian splashed on the banks
    for k in range(18):
        side = 1 if k % 2 else -1
        x = rr.uniform(x0 + 4, x1 - 10)
        if -12 < x < 12:
            continue
        y = (CH_Y1 + 3.6) if side > 0 else (CH_Y0 - 3.6)
        y += side * rr.uniform(0, 2.5)
        for j in range(rr.randint(2, 4)):
            shard('obsydian' if j % 2 else 'obsydian2', (x + rr.uniform(-1.2, 1.2), y + rr.uniform(-1, 1), 0.2),
                  rr.uniform(1.0, 2.8), rr.uniform(0.4, 0.8), 700 + k * 7 + j)
    # west end: a low weir and two end posts
    boxr('kamien_k2', x0 - 0.8, x0 + 1.2, CH_Y0, CH_Y1, -4.0, LAVA_Z - 0.4)
    beam('lawa2', (x0 + 1.4, (CH_Y0 + CH_Y1) / 2, LAVA_Z + 0.02), (x0 - 1.6, (CH_Y0 + CH_Y1) / 2, LAVA_Z - 1.6), 0.4, 7.0)
    for y in (CH_Y0 - 1.4, CH_Y1 + 1.4):
        boxr('kamien_k', x0 - 1.6, x0 + 1.4, y - 1.5, y + 1.5, 0.0, 3.2)
        boxr('kamien_k2', x0 - 1.9, x0 + 1.7, y - 1.8, y + 1.8, 3.2, 3.8)
        cyl('braz', (x0, y, 3.8), 1.0, 0.8, 6, 0.6)

    # ---- east sluice tower: lava reservoir on top, a fall through the bronze sluice gate
    G = 'sluza'
    tx0, tx1, ty0, ty1 = 62.0, 69.0, 6.0, 30.0
    boxr('bazalt2', tx0, tx1, ty0, ty1, -4.2, 18.0)
    boxr('kamien_k', tx0 - 0.6, tx1 + 0.6, ty0 - 0.6, ty1 + 0.6, 0.0, 1.6)        # plinth band
    boxr('kamien_k', tx0 - 0.5, tx1 + 0.5, ty0 - 0.5, ty1 + 0.5, 18.0, 19.2)      # cornice
    for y in (ty0 + 0.5, ty1 - 1.5):
        boxr('kamien_k', tx0 - 0.4, tx1 + 0.4, y - 0.5, y + 1.0, 19.2, 22.5)        # corner turrets
        boxr('kamien_k2', tx0 - 0.7, tx1 + 0.7, y - 0.8, y + 1.3, 22.5, 23.2)
    # reservoir rim and lava surface
    boxr('lawa', tx0 + 0.9, tx1 - 0.9, ty0 + 2.5, ty1 - 2.5, 18.6, 19.0)
    for k in range(6):
        y = ty0 + 4 + k * 3.3
        hull('skorupa', [(tx0 + 2 + rr.uniform(-0.6, 0.6) + dx, y + dy, 19.0 + dz) for dx, dy in
                         ((0, 0), (1.6, 0.4), (1.0, 1.4), (-0.4, 1.0)) for dz in (0.02, 0.12)])
    # pilaster strips on the west face (vertical only, no cross bars)
    for y in (ty0 + 3.5, ty1 - 3.5):
        boxr('kamien_k2', tx0 - 0.6, tx0, y - 1.0, y + 1.0, 1.6, 18.0)
    # outlet, sluice gate in its guides, the lava fall
    yc = (CH_Y0 + CH_Y1) / 2
    boxr('czern', tx0 - 0.1, tx0 + 0.5, yc - 3.0, yc + 3.0, 2.5, 6.5)
    boxr('kamien_k', tx0 - 0.9, tx0, yc - 3.6, yc + 3.6, 6.5, 7.4)
    for s in (-1, 1):
        boxr('zelazo', tx0 - 0.7, tx0, yc + s * 3.3 - 0.35, yc + s * 3.3 + 0.35, 2.5, 12.5)
    boxr('braz', tx0 - 0.55, tx0 - 0.15, yc - 3.0, yc + 3.0, 7.6, 11.4)
    for z in (8.4, 10.4):
        boxr('braz2', tx0 - 0.7, tx0 - 0.5, yc - 2.9, yc + 2.9, z, z + 0.4)
    beam('lawa2', (tx0 + 0.2, yc, 3.6), (tx0 - 2.2, yc, LAVA_Z + 0.4), 1.0, 5.4)
    beam('lawa', (tx0 - 0.4, yc, 2.6), (tx0 - 3.4, yc, LAVA_Z + 0.2), 0.6, 6.4)
    for k in range(5):
        blob('skorupa', (tx0 - 3 - k * 1.3, yc + rr.uniform(-3, 3), LAVA_Z + 0.1), (1.0, 0.8, 0.3), 800 + k, 8)
    # rock mass behind the tower
    for k in range(7):
        rock('bazalt' if k % 2 else 'bazalt3', (tx1 + 2.5 + rr.uniform(0, 3), ty0 - 2 + k * 4.4, 0.0),
             (rr.uniform(3.5, 5.5), rr.uniform(3, 4.5), rr.uniform(7, 15)), 900 + k, 11, 0.3)
    # low outlet on the south face and a raised stone sluice to the ladle basin on the crucible gantry
    boxr('czern', 63.4, 66.6, ty0 - 0.1, ty0 + 0.4, 2.6, 5.4)
    boxr('kamien_k', 63.0, 67.0, ty0 - 0.6, ty0, 5.4, 6.2)
    boxr('kamien_k', 63.4, 66.6, ty0 - 1.6, ty0, 2.2, 2.9)
    hull('lawa', [(x, y, z) for x in (63.8, 66.2) for y in (ty0 + 0.2, ty0 - 1.5) for z in (2.9, 3.1)])
    seg = [(65.0, 4.3, 3.0), (57.4, 4.3, 3.6)]
    (xa, ya, za), (xb, yb, zb) = seg
    hull('kamien_k', [(x, ya + sy * 1.3, z) for x in (xa, xb) for sy in (-1, 1) for z in (0.0, 3.4)])
    hull('lawa', [(x, ya + sy * 0.5, z) for x in (xa, xb) for sy in (-1, 1) for z in (3.2, 3.45)])
    boxr('kamien_k2', 60.2, 62.2, ya - 1.6, ya + 1.6, 0.0, 3.6)

    # ---- the bridge: deck over a low segmental arch, parapets with gaps, fire bowls at the corners
    G = 'most'
    bx = 7.5
    yc = (CH_Y0 + CH_Y1) / 2
    hs = 5.0
    N = 10
    for i in range(N):
        ya, yb = CH_Y0 + (CH_Y1 - CH_Y0) * i / N, CH_Y0 + (CH_Y1 - CH_Y0) * (i + 1) / N

        def za(y):
            t = (y - yc) / hs
            return LAVA_Z + 2.9 * math.sqrt(max(0.0, 1 - t * t)) + 0.2

        hull('bazalt3', [(sx * bx, y, z) for sx in (-1, 1) for y, zz in ((ya, za(ya)), (yb, za(yb))) for z in (zz, 1.0)])
        for sx in (-1, 1):
            hull('kamien_k', [(sx * (bx + dx), y, z) for dx in (-0.1, 0.35) for y, zz in ((ya, za(ya)), (yb, za(yb)))
                              for z in (zz, zz + 0.9)])
    for y0, y1 in ((CH_Y0 - 3.0, CH_Y0), (CH_Y1, CH_Y1 + 2.4)):
        boxr('bazalt3', -bx, bx, y0, y1, -4.0, 1.0)
    boxr('kamien_k2', -bx - 0.3, bx + 0.3, CH_Y0 - 3.0, CH_Y1 + 2.4, 1.0, 1.8)
    # deck paving
    for j in range(7):
        y = CH_Y0 - 2.6 + j * 2.25
        for i in range(3):
            box('plyty' if (i + j) % 2 else 'plyty2', (-4.4 + i * 4.4, y + 0.9, 1.9), (4.2, 2.1, 0.2))
    # ramp down to the forecourt
    hull('bazalt3', [(sx * bx, y, z) for sx in (-1, 1) for y, z in ((CH_Y0 - 3.0, 1.8), (CH_Y0 - 3.0, 0.0),
                                                                   (CH_Y0 - 9.5, 0.0))])
    hull('plyty2', [(sx * (bx - 0.6), y, z) for sx in (-1, 1) for y, z in ((CH_Y0 - 3.0, 1.85), (CH_Y0 - 9.4, 0.12))
                    for dz in (0,)] + [(sx * (bx - 0.6), CH_Y0 - 3.0, 1.6) for sx in (-1, 1)])
    for sx in (-1, 1):
        hull('kamien_k2', [(sx * (bx + dx), y, z) for dx in (-0.6, 0.3) for y, z in ((CH_Y0 - 3.0, 2.6),
                                                                                    (CH_Y0 - 9.5, 0.6))] +
             [(sx * (bx + dx), y, 0.0) for dx in (-0.6, 0.3) for y in (CH_Y0 - 3.0, CH_Y0 - 9.5)])
    # parapets (one broken gap on the east side)
    for sx in (-1, 1):
        for y0, y1 in ((CH_Y0 - 3.0, 14.8), (14.8, 19.0), (19.0, CH_Y1 + 2.4)):
            if sx > 0 and y0 == 14.8:
                for k in range(3):
                    rock('kamien_k2', (bx + 1.2 + k * 0.9, 15 + k * 1.3, -1.6 + k * 0.4), (0.8, 0.7, 0.5), 950 + k, 8)
                continue
            boxr('kamien_k2', sx * bx - 0.65, sx * bx + 0.3, y0 + 0.05, y1 - 0.05, 1.8, 2.9)
            boxr('kamien_k', sx * bx - 0.8, sx * bx + 0.45, y0 + 0.05, y1 - 0.05, 2.9, 3.3)
    for sx in (-1, 1):
        brazier((sx * (bx + 1.4), CH_Y0 - 4.6, 0.0), 3.6)


# ---------------------------------------------------------------- the forge hall
HX0, HX1, HY0, HY1 = -30.0, 30.0, 32.0, 70.0
HZ = 1.8          # hall floor (plinth top)
WT = 22.0         # wall top
RZ = 30.0         # ridge


def hall():
    global G
    G = 'hala'
    rr = random.Random(31)
    # plinth with a stone band and steps, the porch joining the bridge
    boxr('bazalt2', HX0 - 3, HX1 + 3, HY0 - 3, HY1 + 3, 0.0, 1.2)
    boxr('kamien_k', HX0 - 2.4, HX1 + 2.4, HY0 - 2.4, HY1 + 2.4, 1.2, HZ)
    boxr('kamien_k', -16, 16, CH_Y1 + 2.4, HY0 - 2.4, 0.0, HZ)
    for k, (dz, dx) in enumerate(((0.6, 2.4), (1.2, 1.2))):
        for sx in (-1, 1):
            boxr('kamien_k2', min(sx * 16, sx * (16 + dx)), max(sx * 16, sx * (16 + dx)), CH_Y1 + 2.4, HY0 - 2.4,
                 0.0, dz)
    boxr('plyty2', HX0, HX1, HY0, HY1, HZ, HZ + 0.1)
    # front wall with the corbelled gate
    for x0, x1 in ((HX0, -9.0), (9.0, HX1)):
        boxr('bazalt', x0, x1, HY0, HY0 + 3, HZ, WT)
    boxr('kamien_k', -10.0, 10.0, HY0 - 0.5, HY0 + 3, 17.0, 19.6)       # lintel
    boxr('bazalt', -9.0, 9.0, HY0, HY0 + 3, 19.6, WT)
    for sx in (-1, 1):
        boxr('kamien_k', sx * 9.0 - (1.4 if sx > 0 else 0), sx * 9.0 + (1.4 if sx < 0 else 0), HY0 - 0.3, HY0 + 3,
             15.0, 17.0)
        boxr('kamien_k', sx * 7.6 - (1.2 if sx > 0 else 0), sx * 7.6 + (1.2 if sx < 0 else 0), HY0 - 0.2, HY0 + 3,
             16.0, 17.0)
        ja, jb = (-9.9, -9.0) if sx < 0 else (9.0, 9.9)
        boxr('kamien_k2', ja, jb, HY0 - 0.4, HY0 + 3.2, HZ, 15.0)     # door jambs
    # bronze anvil emblem over the gate (an anvil, nothing else)
    with place((0, HY0 - 0.55, 20.4)):
        boxr('braz', -1.2, 1.2, -0.15, 0.15, 0.0, 0.5)
        boxr('braz', -0.6, 0.6, -0.15, 0.15, 0.5, 1.0)
        hull('braz', [(x, y, z) for y in (-0.15, 0.15) for x, z in ((-1.8, 1.0), (1.2, 1.0), (-1.8, 1.6), (1.2, 1.6),
                                                                  (2.6, 1.45))])
    # dwarven chevron frieze (zigzag) on the string course
    for k in range(-13, 13):
        if -6 <= k <= 5:
            continue
        x = k * 2.2 + 1.1
        beam('kamien_k2', (x - 1.1, HY0 - 0.35, 18.0), (x, HY0 - 0.35, 18.9), 0.4, 0.5)
        beam('kamien_k2', (x, HY0 - 0.35, 18.9), (x + 1.1, HY0 - 0.35, 18.0), 0.4, 0.5)
    for x0, x1 in ((HX0, -9.9), (9.9, HX1)):
        boxr('kamien_k', x0, x1, HY0 - 0.5, HY0 + 0.2, 8.0, 8.8)
    boxr('kamien_k', HX0, -10, HY0 - 0.5, HY0 + 0.2, 17.0, 17.8)
    boxr('kamien_k', 10, HX1, HY0 - 0.5, HY0 + 0.2, 17.0, 17.8)
    # pilasters on the facade, corner towers with stepped tops
    for sx in (-1, 1):
        boxr('kamien_k2', sx * 14.5 - 1.3, sx * 14.5 + 1.3, HY0 - 1.6, HY0, HZ, WT + 0.6)
        boxr('kamien_k', sx * 14.5 - 1.6, sx * 14.5 + 1.6, HY0 - 1.9, HY0 + 0.2, WT + 0.6, WT + 1.3)
        cx = sx * (HX1 + 0.5)
        boxr('bazalt3', cx - 2.6, cx + 2.6, HY0 - 2.0, HY0 + 3.6, HZ, WT + 4.0)
        boxr('kamien_k', cx - 3.0, cx + 3.0, HY0 - 2.4, HY0 + 4.0, WT + 4.0, WT + 5.0)
        boxr('kamien_k2', cx - 2.0, cx + 2.0, HY0 - 1.4, HY0 + 3.0, WT + 5.0, WT + 7.0)
        boxr('kamien_k', cx - 2.4, cx + 2.4, HY0 - 1.8, HY0 + 3.4, WT + 7.0, WT + 7.6)
        boxr('kamien_k', cx - 3.0, cx + 3.0, HY0 - 2.4, HY0 + 4.0, HZ, HZ + 1.4)
        # glowing slit windows on the facade (no bars)
        for x in (sx * 21.5, sx * 25.5):
            boxr('okno', x - 0.6, x + 0.6, HY0 - 0.12, HY0 + 0.3, 10.0, 15.5)
            boxr('kamien_k', x - 1.0, x + 1.0, HY0 - 0.6, HY0 + 0.2, 9.4, 10.0)
    # front gable with a round glowing vent
    for y0, y1 in ((HY0, HY0 + 3), (HY1 - 3, HY1)):
        hull('bazalt', [(x, y, z) for y in (y0, y1) for x, z in ((HX0 - 0.5, WT), (HX1 + 0.5, WT), (0, RZ))])
        hull('kamien_k', [(x, y, z) for y in (y0 - 0.5, y1 + 0.5) for x, z in
                          ((HX0 - 1.2, WT - 0.2), (0, RZ + 0.5), (HX0 - 1.2, WT + 0.6), (0, RZ + 1.3))])
        hull('kamien_k', [(x, y, z) for y in (y0 - 0.5, y1 + 0.5) for x, z in
                          ((HX1 + 1.2, WT - 0.2), (0, RZ + 0.5), (HX1 + 1.2, WT + 0.6), (0, RZ + 1.3))])
    cyl('kamien_k', (0, HY0 - 0.4, 24.8), 2.2, 0.6, 12, rot=(math.pi / 2, 0, 0))
    cyl('okno', (0, HY0 - 0.55, 24.8), 1.5, 0.2, 12, rot=(math.pi / 2, 0, 0))
    # west wall (intact) with glowing slits, back wall
    boxr('bazalt', HX0, HX0 + 3, HY0 + 3, HY1 - 3, HZ, WT)
    boxr('bazalt', HX0, HX1, HY1 - 3, HY1, HZ, WT)
    for y in (40.0, 47.5, 55.0, 62.5):
        boxr('okno', HX0 - 0.12, HX0 + 0.3, y - 0.6, y + 0.6, 9.0, 14.5)
        boxr('kamien_k', HX0 - 0.6, HX0 + 0.2, y - 1.0, y + 1.0, 8.4, 9.0)
        boxr('kamien_k2', HX0 - 1.2, HX0, y + 2.4, y + 4.4, HZ, WT - 0.5)    # buttress strip
    boxr('kamien_k', HX0 - 0.5, HX0 + 0.2, HY0, HY1, 8.0, 8.8)
    # east wall: intact at the front, broken down towards the back, rubble outside
    boxr('bazalt', HX1 - 3, HX1, HY0 + 3, 47.0, HZ, WT)
    boxr('kamien_k', HX1 - 0.2, HX1 + 0.5, HY0, 47.0, 8.0, 8.8)
    for y in (40.0,):
        boxr('okno', HX1 - 0.3, HX1 + 0.12, y - 0.6, y + 0.6, 9.0, 14.5)
    wall('bazalt', (HX1 - 1.5, 47.0), (HX1 - 1.5, HY1 - 3), 3.0, 15.0, 33, z0=HZ, broken=0.75, step=2.6)
    for k in range(16):
        rock('bazalt2' if k % 3 else 'kamien_k2', (HX1 + rr.uniform(1, 8), rr.uniform(47, 69), 0.0),
             (rr.uniform(1.0, 2.6), rr.uniform(1.0, 2.2), rr.uniform(0.8, 2.0)), 1000 + k, 8)
    for k in range(5):
        box('bazalt', (HX1 + rr.uniform(2, 9), rr.uniform(48, 68), 0.9), (2.8, 2.0, 1.8),
            (rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4), rr.uniform(0, 3)))
    # wall-top merlons (intact parts)
    for x in range(-27, -9, 3):
        boxr('kamien_k2', x, x + 1.6, HY0 - 0.3, HY0 + 1.2, WT, WT + 1.0)
    for y in range(36, 66, 3):
        boxr('kamien_k2', HX0 - 0.3, HX0 + 1.2, y, y + 1.6, WT, WT + 1.0)

    # ---- roof: west slope intact, east slope burnt open to the charred rafters
    G = 'dach'
    def slope(x_eave, y0, y1, m, th=0.9, off=0.0):
        hull(m, [(x, y, z + dz) for y in (y0, y1) for x, z in ((x_eave, WT - 0.4), (0.0, RZ)) for dz in (off, off + th)])

    for k, (y0, y1) in enumerate(((HY0 - 1.2, 45.0), (45.0, 58.0), (58.0, HY1 + 1.2))):
        slope(HX0 - 1.6, y0, y1, 'dach' if k % 2 == 0 else 'dach2')
    for k in range(5):
        t = (k + 0.5) / 5
        x = (HX0 - 1.6) * (1 - t)
        z = (WT - 0.4) * (1 - t) + RZ * t + 0.9
        beam('bazalt3', (x, HY0 - 1.2, z + 0.15), (x, HY1 + 1.2, z + 0.15), 0.3, 0.5)
    slope(HX1 + 1.6, HY0 - 1.2, 43.0, 'dach')
    # broken edge of the intact east part: a few loose slabs
    for k in range(4):
        y = 43.0 + k * 0.6
        t0 = rr.uniform(0.1, 0.6)
        x = (HX1 + 1.6) * (1 - t0)
        z = (WT - 0.4) * (1 - t0) + RZ * t0
        box('dach2', (x, y + 1.0, z + 0.2), (rr.uniform(3, 6), 2.2, 0.8), (0, -0.27 + rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2)))
    boxr('kamien_k', -0.9, 0.9, HY0 - 1.2, 43.4, RZ + 0.4, RZ + 1.4)
    beam('belki', (0, 43.4, RZ - 0.2), (0, HY1 - 1.0, RZ - 0.2), 1.0, 1.1)  # bare charred ridge beam
    for y in range(46, 69, 4):
        if y in (54,):
            continue
        L = 1.0 if y not in (50, 62) else rr.uniform(0.45, 0.7)
        p0 = Vector((0.9, y, RZ - 0.1))
        p1 = Vector((HX1 - 1.0, y, WT + 0.2))
        beam('belki', p0, p0 + (p1 - p0) * L, 0.8, 0.7)
    # a fallen rafter and burnt slabs on the hall floor
    beam('belki', (12.0, 53.5, HZ + 0.4), (24.0, 56.5, 7.0), 0.8, 0.7)
    for k in range(6):
        box('dach2', (rr.uniform(14, 25), rr.uniform(48, 66), HZ + 0.4), (rr.uniform(2, 3.5), rr.uniform(1.5, 2.5), 0.6),
            (rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0, 3)))
    # chimney stacks with corbelled crowns and bronze bands
    G = 'kominy'
    for cx, w0, w1, top in ((0.0, 7.0, 5.2, 50.0), (-19.0, 4.6, 3.6, 41.0), (19.0, 4.6, 3.6, 39.0)):
        y0 = HY1 - 3.0 - (w0 - 3.0)
        hull('bazalt', [(cx + sx * w / 2, yc + sy * w / 2, z) for (w, z) in ((w0, HZ), (w1, top - 2.0))
                        for sx in (-1, 1) for sy in (-1, 1) for yc in ((HY1 - w0 / 2 + 0.6),)])
        yc = HY1 - w0 / 2 + 0.6
        for z, m in ((top - 2.0, 'kamien_k'), (top - 1.0, 'kamien_k2')):
            boxr(m, cx - w1 / 2 - 0.7, cx + w1 / 2 + 0.7, yc - w1 / 2 - 0.7, yc + w1 / 2 + 0.7, z, z + 1.0)
        for zb in (RZ + 3.0, top - 6.0):
            ww = w0 + (w1 - w0) * (zb - HZ) / (top - 2.0 - HZ) + 0.4
            boxr('braz2', cx - ww / 2, cx + ww / 2, yc - ww / 2, yc + ww / 2, zb, zb + 0.8)
        boxr('zar', cx - w1 / 2 + 0.6, cx + w1 / 2 - 0.6, yc - w1 / 2 + 0.6, yc + w1 / 2 - 0.6, top - 0.4, top + 0.05)
        LIGHTS.append(((cx, yc, top + 1.0), 400, (1.0, 0.5, 0.2)))
        SMOKE.append((cx, yc, top, w1))


SMOKE = []


def smoke():
    global G
    G = 'dym'
    for i, (cx, cy, top, w) in enumerate(SMOKE):
        rr = random.Random(40 + i)
        for k in range(6):
            s = w * 0.55 + k * 1.25
            blob('dym' if k % 2 else 'dym2', (cx + k * k * 0.55 + rr.uniform(-0.5, 0.5), cy + k * 0.9,
                                              top + 2.0 + k * 3.6), (s * 1.1, s, s * 0.8), 60 + i * 10 + k, 30)


# ---------------------------------------------------------------- inside: anvil, hearth, bellows, trough
def forge_inside():
    global G
    G = 'kowadlo'
    rr = random.Random(41)
    # stepped dais
    boxr('bazalt2', -10, 10, 39.5, 52.5, HZ, HZ + 1.0)
    boxr('kamien_k', -8, 8, 41.0, 51.0, HZ + 1.0, HZ + 1.8)
    z0 = HZ + 1.8
    with place((0, 46, z0)):
        hull('zelazo', [(x, y, z) for x, y, z in ((-5, -3.2, 0), (5, -3.2, 0), (-5, 3.2, 0), (5, 3.2, 0),
                                                 (-4.2, -2.6, 1.4), (4.2, -2.6, 1.4), (-4.2, 2.6, 1.4), (4.2, 2.6, 1.4))])
        hull('zelazo', [(x, y, z) for x in (-3.4, 3.4) for y in (-1.8, 1.8) for z in (1.4, 4.4)] +
             [(x, y, 4.9) for x in (-4.6, 3.8) for y in (-2.2, 2.2)])
        hull('zelazo', [(x, y, z) for x in (-6.0, 4.2) for y in (-2.5, 2.5) for z in (4.9, 7.3)])
        hull('zelazo', [(4.2, sy * 2.4, z) for sy in (-1, 1) for z in (5.2, 7.3)] + [(10.5, 0, 7.0), (9.8, 0, 6.6)])
        hull('zelazo', [(x, y, z) for x in (-7.6, -6.0) for y in (-1.8, 1.8) for z in (6.2, 7.3)])
        boxr('rdza', -6.0, 4.2, -2.55, 2.55, 7.25, 7.4)
        boxr('czern', -5.2, -4.4, -0.4, 0.4, 7.35, 7.45)
        # a red-hot golem finger bar on the face
        hull('zar', [(x, y, z) for x in (-3.5, 2.8) for y in (-0.7, 0.7) for z in (7.4, 8.4)])
        hull('zar', [(x, y, z) for x in (2.8, 4.0) for y in (-0.5, 0.5) for z in (7.4, 8.1)])
    LIGHTS.append(((0, 44.5, z0 + 9.5), 700, (1.0, 0.45, 0.18)))
    # the giant hammer resting head-down against the dais
    boxr('zelazo', -12.8, -9.6, 46.0, 48.4, HZ, HZ + 2.2)
    beam('drewno', (-11.2, 47.2, HZ + 2.0), (-9.4, 47.2, HZ + 11.0), 0.7, 0.7)
    # hearth and its stone hood (the hood joins the central stack)
    boxr('kamien_k', -9, 9, 57.0, HY1 - 3, HZ, HZ + 3.2)
    boxr('zar', -8.2, 8.2, 57.8, HY1 - 3.6, HZ + 3.2, HZ + 3.5)
    for k in range(10):
        rock('wegiel', (rr.uniform(-7, 7), rr.uniform(58.5, 65.5), HZ + 3.4), (rr.uniform(0.6, 1.2),) * 2 + (0.6,),
             1100 + k, 7)
    for x in (-4.5, 0.0, 4.5):
        flame((x, 61.5, HZ + 3.4), 1.6)
    hull('kamien_k2', [(sx * 9.5, y, 10.0) for sx in (-1, 1) for y in (56.0, HY1 - 3)] +
         [(sx * 3.8, y, WT) for sx in (-1, 1) for y in (61.5, HY1 - 3)])
    boxr('braz2', -9.8, 9.8, 55.7, HY1 - 3, 9.4, 10.2)
    for sx in (-1, 1):
        boxr('kamien_k', sx * 9.2 - 0.6, sx * 9.2 + 0.6, 56.3, 57.5, HZ, 9.4)
    LIGHTS.append(((0, 60, HZ + 6.0), 1600, (1.0, 0.45, 0.18)))
    LIGHTS.append(((0, 38, 12.0), 1400, (1.0, 0.55, 0.28)))
    # giant bellows east of the hearth: boards, pleated leather, bronze nozzle into the hearth, weight stone
    with place((17.5, 61.5, HZ)):
        plan = [(6.5, -4.5), (6.5, 4.5), (-4.5, 1.6), (-4.5, -1.6)]
        hull('drewno', [(x, y, z) for x, y in plan for z in (0.6, 1.2)])
        top = [(x, y, 1.6 + (x + 4.5) * 0.42) for x, y in plan]
        hull('drewno', top + [(x, y, z + 0.6) for x, y, z in top])
        for k, f in enumerate((0.33, 0.66)):
            ring = [(x * 1.06, y * 1.12, 1.2 + (z - 1.2) * f) for x, y, z in top]
            hull('skora' if k else 'skora2', [(x * 0.96, y * 0.96, 1.2) for x, y in plan] + ring)
        hull('skora2', [(x * 1.06, y * 1.12, 1.2 + (z - 1.2) * 0.66) for x, y, z in top] + [(x * 0.96, y * 0.96, z) for x, y, z in top])
        for x in (-1.5, 3.5):
            hull('zelazo', [(x + dx, y, 1.6 + (x + dx + 4.5) * 0.42 + dz) for dx in (-0.3, 0.3) for y in (-4.2, 4.2)
                            for dz in (0.55, 0.75)])
        rock('bazalt3', (4.0, 0.0, 1.6 + 8.5 * 0.42 + 0.4), (1.6, 1.8, 1.0), 1200, 9)
        cyl('braz', (-4.4, 0, 1.5), 0.9, 4.0, 8, 0.45, rot=(0, -math.pi / 2, 0))
        boxr('kamien_k2', -1.0, 1.0, -1.0, 1.0, 0.0, 0.6)
        boxr('kamien_k2', 4.0, 6.0, -3.0, 3.0, 0.0, 0.6)
    # quench trough (dark oil), ingots, chains from the walls to the hood
    boxr('kamien_k2', -20.5, -12.5, 42.0, 47.0, HZ, HZ + 2.4)
    boxr('olej', -19.8, -13.2, 42.7, 46.3, HZ + 2.0, HZ + 2.2)
    ingots((16.0, 40.0, HZ), 4, 3, 4, 0.3, 'braz')
    ingots((-20.0, 59.0, HZ), 3, 3, 3, 1.2, 'zelazo')
    ingots((21.0, 46.0, HZ), 3, 2, 2, 2.0, 'rdza')
    chain((HX0 + 3.0, 50.0, 19.0), (-4.0, 59.0, 16.0), 3.0)
    chain((HX1 - 3.0, 42.0, 19.5), (4.0, 59.0, 16.5), 3.5)
    chain((HX0 + 3.0, 38.0, 18.0), (HX0 + 3.0, 62.0, 18.0), 6.0)


# ---------------------------------------------------------------- crucible gantry, runnel and moulds
def crucible():
    global G
    G = 'tygiel'
    rr = random.Random(51)
    PZ = 3.0
    boxr('bazalt2', 35.0, 57.0, -7.0, 9.5, 0.0, PZ - 0.4)
    boxr('kamien_k', 34.6, 57.4, -7.4, 9.9, PZ - 0.4, PZ)
    for k in range(4):      # steps up from the forecourt
        boxr('kamien_k2' if k % 2 else 'kamien_k', 35.0 - 1.2 * (k + 1), 35.0 - 1.2 * k, -4.0, 6.0, 0.0, PZ - 0.6 * (k + 1) + 0.0)
    boxr('plyty', 35.4, 56.6, -6.6, 9.1, PZ, PZ + 0.1)
    # trunnion pillars (no beam across the top)
    cxc, cyc, AZ = 46.0, 2.0, 10.0
    for sx in (-1, 1):
        x = cxc + sx * 6.0
        boxr('kamien_k2', x - 1.9, x + 1.9, cyc - 1.9, cyc + 1.9, PZ, PZ + 1.2)
        boxr('bazalt3', x - 1.4, x + 1.4, cyc - 1.4, cyc + 1.4, PZ + 1.2, 13.4)
        boxr('kamien_k', x - 1.7, x + 1.7, cyc - 1.7, cyc + 1.7, 13.0, 14.0)
        boxr('braz2', x - 1.2, x + 1.2, cyc - 1.2, cyc + 1.2, 14.0, 14.6)
        cyl('braz', (x - sx * 1.4, cyc, AZ), 1.1, 0.5, 8, rot=(0, sx * math.pi / 2, 0))   # bearings
    beam('zelazo', (cxc - 5.0, cyc, AZ), (cxc + 5.0, cyc, AZ), 0.8, 0.8)                  # axle (mid height)
    # tilting gear on the east pillar
    with place((cxc + 7.55, cyc, AZ), ry=math.pi / 2):
        cyl('braz2', (0, 0, 0), 3.0, 0.5, 14)
        for k in range(14):
            a = 2 * math.pi * k / 14
            box('braz2', (3.2 * math.cos(a), 3.2 * math.sin(a), 0.25), (0.6, 0.5, 0.5), (0, 0, a))
        cyl('zelazo', (0, 0, 0.5), 0.8, 0.4, 8)
    # the crucible, tilted south, pouring
    tilt = 0.55
    with place((cxc, cyc, AZ), rx=tilt):
        cyl('zelazo', (0, 0, -3.6), 2.6, 1.0, 10, 3.3)
        cyl('zelazo', (0, 0, -2.6), 3.3, 5.4, 10, 3.7)
        for z in (-1.8, 1.2):
            cyl('braz', (0, 0, z), 3.55, 0.6, 10, 3.65 + (z + 1.8) * 0.074)
        cyl('braz2', (0, 0, 2.8), 3.75, 0.5, 10, 3.9)
        cyl('lawa2', (0, 0, 2.7), 3.2, 0.35, 10)
        hull('braz2', [(x, y, z) for x in (-1.0, 1.0) for y, z in ((-3.6, 2.6), (-3.8, 3.3), (-5.0, 3.0), (-4.6, 2.3))])
        for sx in (-1, 1):
            boxr('zelazo', min(sx * 3.3, sx * 4.7), max(sx * 3.3, sx * 4.7), -0.9, 0.9, -0.9, 0.9)
    lip = Matrix.Translation((cxc, cyc, AZ)) @ Euler((tilt, 0, 0)).to_matrix().to_4x4() @ Vector((0, -4.8, 3.0))
    basin = Vector((cxc, -5.2, PZ + 0.7))
    mid1 = lip + Vector((0, -0.9, -0.9))
    mid2 = Vector((cxc, basin.y + 0.15, (mid1.z + basin.z) / 2))
    limb('lawa2', lip, mid1, 0.95, 0.75, 6)
    limb('lawa2', mid1, mid2, 0.75, 0.6, 6)
    limb('lawa2', mid2, basin, 0.6, 0.7, 6)
    blob('lawa', tuple(basin + Vector((0, 0, 0.1))), (1.2, 1.0, 0.35), 5100, 8)
    # ladle basin fed by the sluice from the tower
    boxr('kamien_k', 54.0, 57.6, 2.6, 6.8, PZ, PZ + 1.2)
    boxr('lawa', 54.5, 57.1, 3.1, 6.3, PZ + 0.9, PZ + 1.1)
    cyl('rdza', (55.8, 7.8, PZ), 1.5, 1.2, 8, 1.3)
    beam('rdza', (55.8, 7.8, PZ + 1.2), (54.6, 9.0, PZ + 3.0), 0.3, 0.3)
    LIGHTS.append(((cxc, -3.0, PZ + 4.0), 900, (1.0, 0.5, 0.2)))
    # pouring basin at the platform edge
    boxr('kamien_k', cxc - 2.2, cxc + 2.2, -8.4, -3.8, PZ, PZ + 1.0)
    boxr('lawa', cxc - 1.6, cxc + 1.6, -7.8, -4.4, PZ + 0.6, PZ + 0.85)
    # runnel going south on a low wall, three branches to the moulds
    G = 'formy'
    y0, y1 = -8.4, -28.0
    seg = 7
    for i in range(seg):
        ya = y0 + (y1 - y0) * i / seg
        yb = y0 + (y1 - y0) * (i + 1) / seg
        za = PZ + 0.6 - 2.2 * i / seg
        zb = PZ + 0.6 - 2.2 * (i + 1) / seg
        hull('kamien_k', [(cxc + sx * 1.3, y, z) for sx in (-1, 1) for y, zz in ((ya, za), (yb, zb)) for z in (0.0, zz)])
        hull('lawa', [(cxc + sx * 0.55, y, z) for sx in (-1, 1) for y, zz in ((ya, za), (yb, zb)) for z in (zz - 0.2, zz + 0.04)])
    boxr('kamien_k2', cxc - 1.8, cxc + 1.8, y1 - 1.8, y1 + 0.2, 0.0, 1.6)
    moulds = ((-11.5, 'ingots'), (-18.5, 'fingers'), (-25.5, 'disc'))
    for k, (yy, kind) in enumerate(moulds):
        # branch trough
        t = (y0 - yy) / (y0 - y1)
        zt = PZ + 0.6 - 2.2 * t
        hull('kamien_k', [(x, yy + sy * 0.9, z) for x, zz in ((cxc - 1.2, zt), (41.6, 1.2)) for sy in (-1, 1)
                          for z in (0.0, zz)])
        hull('lawa', [(x, yy + sy * 0.38, z) for x, zz in ((cxc - 1.2, zt), (41.6, 1.2)) for sy in (-1, 1)
                      for z in (zz - 0.15, zz + 0.03)])
        # mould bed
        boxr('bazalt3', 29.5, 41.6, yy - 2.8, yy + 2.8, 0.0, 1.1)
        boxr('kamien_k2', 29.1, 42.0, yy - 3.2, yy + 3.2, 0.0, 0.4)
        if kind == 'ingots':
            for j in range(5):
                x = 31.4 + j * 2.3
                boxr('lawa' if j < 3 else 'skorupa', x - 0.8, x + 0.8, yy - 2.0, yy + 2.0, 1.0, 1.15)
        elif kind == 'fingers':
            for j, L in enumerate((9.5, 8.0, 6.5)):
                y = yy - 1.6 + j * 1.6
                boxr('lawa' if j != 2 else 'skorupa', 40.6 - L, 40.6, y - 0.55, y + 0.55, 1.0, 1.15)
                boxr('lawa', 40.6 - L - 0.6, 40.6 - L, y - 0.35, y + 0.35, 1.0, 1.15)
        else:
            cyl('lawa', (34.5, yy, 1.0), 2.4, 0.15, 12)
            cyl('skorupa', (34.5, yy, 1.12), 1.2, 0.08, 8)
            boxr('lawa', 37.0, 41.0, yy - 0.4, yy + 0.4, 1.0, 1.15)
        LIGHTS.append(((34.0, yy, 3.0), 260, (1.0, 0.5, 0.2)))
    # cast parts cooling east of the runnel
    with place((53.0, -13.0, 0.0), rz=0.4):
        for j in range(3):
            hull('golem_m', [(x, y, z) for x in (-0.3 + j * 1.2, 0.3 + j * 1.2) for y, z in ((-2.4, 0), (2.4, 0),
                                                                                             (-2.0, 4.2), (2.0, 4.2))],
                 mtx((0, 0, 0), (0, -0.35, 0)))
    ingots((53.0, -22.0, 0.0), 4, 3, 3, -0.2, 'braz')
    ingots((57.0, -26.0, 0.0), 3, 3, 2, 0.6, 'zelazo')
    for k in range(3):
        cyl('golem2', (50.0 + k * 3.2, -31.0 + k * 0.8, 0.0), 1.3, 2.4, 8, 1.2)


# ---------------------------------------------------------------- the colossal golem on its work cradle
GX, GY = -44.0, -14.0


def golem():
    global G
    G = 'golem'
    rr = random.Random(61)
    rz = -1.1
    lean = -0.5
    Mw = mtx((GX, GY, 2.6), (0, lean, rz))
    # torso in its own frame: +x = chest front, z up along the spine
    with place((GX, GY, 2.6), rz=rz, ry=lean):
        hull('golem2', [(x, y, z) for x in (-3.0, 3.0) for y in (-4.8, 4.8) for z in (0.0, 3.4)])
        hull('golem2', [(x, y, z) for x in (-2.6, 2.8) for y in (-4.2, 4.2) for z in (3.0, 7.0)])
        hull('golem', [(x, y, z) for x, y, z in ((-3.0, -5.6, 6.4), (3.4, -5.4, 6.4), (-3.0, 5.6, 6.4), (3.4, 5.4, 6.4),
                                                (-3.6, -8.0, 12.5), (4.0, -7.8, 12.5), (-3.6, 8.0, 12.5), (4.0, 7.8, 12.5),
                                                (-3.2, -8.4, 15.0), (3.2, -8.4, 15.0), (-3.2, 8.4, 15.0),
                                                (3.2, 8.4, 15.0), (-2.4, -5.2, 16.6), (2.2, -5.2, 16.6),
                                                (-2.4, 5.2, 16.6), (2.2, 5.2, 16.6))])
        # two iron pectoral plates (a gap between them, no seams across)
        for sy in (-1, 1):
            hull('golem_m', [(x, sy * y, z) for x, y, z in ((3.3, 0.7, 9.0), (4.3, 0.7, 9.4), (3.3, 6.6, 9.4),
                                                           (4.2, 6.4, 9.8), (3.4, 0.7, 14.4), (4.4, 0.7, 14.2),
                                                           (3.0, 7.4, 14.6), (3.9, 7.2, 14.4))])
        # horizontal belly bands
        for z, w in ((4.2, 4.4), (5.8, 4.6)):
            hull('golem_m', [(x, y, zz) for y in (-w, w) for x in (2.6, 3.2) for zz in (z, z + 0.8)])
        # dormant core under the plates: a dark socket with a faint ember
        cyl('czern', (3.6, 0, 7.8), 1.5, 0.4, 8, rot=(0, math.pi / 2, 0))
        cyl('zar_c', (3.8, 0, 7.8), 0.9, 0.4, 8, rot=(0, math.pi / 2, 0))
        # dark rune grooves on the plates (angular chevrons, unlit)
        for sy in (-1, 1):
            for k in range(3):
                y = sy * (2.0 + k * 1.6)
                beam('runa_c', (4.35, y - 0.55, 11.2), (4.45, y, 11.9), 0.14, 0.25)
                beam('runa_c', (4.45, y, 11.9), (4.35, y + 0.55, 11.2), 0.14, 0.25)
        # rounded shoulders with layered iron pauldrons; the left arm socket is empty
        for sy in (-1, 1):
            blob('golem', (0.0, sy * 9.0, 13.6), (3.3, 2.8, 3.3), 6100 + (sy > 0), 14)
            hull('golem_m', [(x, sy * y, z) for x, y, z in ((-3.4, 7.0, 16.2), (3.4, 7.0, 16.2), (-3.6, 11.6, 15.0),
                                                           (3.6, 11.6, 15.0), (-3.2, 12.2, 12.6), (3.2, 12.2, 12.6),
                                                           (-2.8, 8.2, 17.6), (2.8, 8.2, 17.6))])
            hull('golem2', [(x, sy * y, z) for x, y, z in ((-2.6, 10.6, 12.0), (2.6, 10.6, 12.0), (-2.4, 12.6, 11.0),
                                                          (2.4, 12.6, 11.0), (-2.4, 11.8, 9.6), (2.4, 11.8, 9.6))])
        cyl('czern', (0.0, 11.9, 9.6), 1.4, 0.3, 8, rot=(-math.pi / 2, 0, 0))
        # neck and head (dark eye slits with a faint ember, inactive)
        cyl('golem2', (0, 0, 16.2), 2.3, 1.8, 8, 2.0)
        hull('golem', [(x, y, z) for x, y, z in ((-2.6, -2.8, 17.6), (2.8, -2.6, 17.6), (-2.6, 2.8, 17.6), (2.8, 2.6, 17.6),
                                                (-2.8, -3.0, 21.0), (3.2, -2.8, 21.0), (-2.8, 3.0, 21.0), (3.2, 2.8, 21.0),
                                                (-2.2, -2.4, 22.6), (2.4, -2.2, 22.6), (-2.2, 2.4, 22.6), (2.4, 2.2, 22.6))])
        hull('golem_m', [(x, y, z) for x in (3.0, 3.8) for y in (-3.0, 3.0) for z in (20.6, 21.6)])     # brow
        for sy in (-1, 1):
            boxr('czern', 3.0, 3.4, sy * 1.3 - 0.75, sy * 1.3 + 0.75, 19.6, 20.4)
            boxr('zar_c', 3.2, 3.45, sy * 1.3 - 0.35, sy * 1.3 + 0.35, 19.8, 20.2)
        hull('golem2', [(x, y, z) for x in (1.0, 3.3) for y in (-1.9, 1.9) for z in (17.4, 18.9)])       # jaw
        hull('golem_m', [(x, y, z) for x, z in ((-2.6, 21.6), (1.6, 22.2), (-1.6, 23.4), (1.0, 23.2)) for y in (-0.7, 0.7)])
        # right arm still attached: hanging along the side, forearm resting forward on the cradle
        limb('golem', (0.0, -9.4, 12.0), (1.0, -10.4, 6.5), 2.1, 1.8, 7)
        cyl('golem_m', (0.8, -10.2, 8.6), 2.2, 1.0, 7, rot=(0.12, 0, 0))
        limb('golem', (1.0, -10.4, 6.5), (7.0, -10.6, 3.0), 1.8, 1.6, 7)
        hull('golem2', [(x, y, z) for x in (6.6, 9.8) for y in (-12.0, -9.0) for z in (1.4, 4.4)])
        for j in range(3):
            boxr('golem', 9.8, 11.0, -11.8 + j * 1.0, -11.0 + j * 1.0, 1.4, 3.6)
    # the cradle: sledge baulks, end beams, parallel back props, a stone block under the pelvis
    with place((GX, GY, 0.0), rz=rz):
        for sy in (-1, 1):
            boxr('belki', -12.0, 12.0, sy * 6.0 - 1.0, sy * 6.0 + 1.0, 0.0, 1.6)
            boxr('rdza', -12.2, -10.8, sy * 6.0 - 1.1, sy * 6.0 + 1.1, 0.2, 1.7)
            boxr('rdza', 10.8, 12.2, sy * 6.0 - 1.1, sy * 6.0 + 1.1, 0.2, 1.7)
        for x in (-11.0, 9.0):
            boxr('drewno', x - 1.0, x + 1.0, -7.0, 7.0, 1.6, 2.8)
        boxr('kamien_k2', -3.5, 3.5, -5.2, 5.2, 0.0, 2.6)
        boxr('drewno', 5.0, 12.0, -13.0, -8.5, 0.0, 1.4)        # block under the resting forearm
    for yl in (-5.0, 0.0, 5.0):
        top = Mw @ Vector((-3.4, yl, 11.0))
        foot = Matrix.Translation((GX, GY, 0)) @ Euler((0, 0, rz)).to_matrix().to_4x4() @ Vector((-11.0, yl, 2.6))
        beam('drewno', foot, top, 0.9, 1.0)
    # chains from the pauldrons down to iron ground rings
    for sy in (-1, 1):
        sp = Mw @ Vector((0.0, sy * 11.4, 13.8))
        gp = Matrix.Translation((GX, GY, 0)) @ Euler((0, 0, rz)).to_matrix().to_4x4() @ Vector((3.0, sy * 16.0, 0.4))
        chain(sp, gp, 2.2, 1.1)
        cyl('zelazo', tuple(gp - Vector((0, 0, 0.4))), 0.9, 0.5, 6, 0.7)
    # the left arm lying on the ground: upper arm, forearm, a great fist with knuckles
    with place((-29.0, -34.0, 0.0), rz=0.35):
        limb('golem', (-9.0, 0.0, 1.8), (-2.0, 0.6, 1.8), 2.0, 1.8, 7)
        hull('golem_m', [(x, y, z) for x in (-9.6, -7.2) for y in (-2.4, 2.4) for z in (0.0, 4.0)])
        limb('golem', (-2.0, 0.6, 1.8), (5.0, 2.4, 1.6), 1.8, 1.6, 7)
        cyl('golem_m', (1.6, 1.4, 0.0), 2.0, 1.0, 7)
        hull('golem2', [(x, y, z) for x in (5.0, 9.0) for y in (0.2, 5.0) for z in (0.0, 3.6)])
        for j in range(4):
            boxr('golem', 9.0, 10.6, 0.4 + j * 1.15, 1.4 + j * 1.15, 0.0, 3.0)
        boxr('golem', 6.0, 8.4, 5.0, 6.4, 0.0, 2.0)
        for x in (-6.5, 2.5):
            boxr('drewno', x - 0.8, x + 0.8, -2.0, 2.6, 0.0, 0.3)
    chain((-40.0, -40.0, 0.3), (-31.0, -33.0, 3.7), 0.8, 1.1)
    # a leg on timber blocks: thigh, knee plate, shin, foot
    with place((-55.0, -38.0, 0.0), rz=-0.3):
        for x in (-6.0, 0.0, 6.0):
            boxr('drewno', x - 1.2, x + 1.2, -2.6, 2.6, 0.0, 1.6)
        limb('golem', (-9.0, 0.0, 3.8), (-1.0, 0.0, 3.6), 2.6, 2.2, 7)
        cyl('golem_m', (-1.0, 0.0, 1.3), 2.6, 2.0, 7, rot=(0, 0, 0))
        limb('golem', (0.0, 0.0, 3.6), (7.0, 0.0, 3.3), 2.1, 1.8, 7)
        hull('golem2', [(x, y, z) for x in (7.0, 11.5) for y in (-2.6, 2.6) for z in (1.6, 5.2)] +
             [(12.5, y, 1.6) for y in (-2.0, 2.0)])
        hull('golem_m', [(x, y, z) for x in (-8.6, -5.0) for y in (-2.8, 2.8) for z in (1.4, 6.0)])
    # cradle scrap: loose iron plates, a ramp of planks to the chest
    for k in range(4):
        box('golem_m', (GX + rr.uniform(-12, -4), GY + rr.uniform(-12, 12) * 0.9, 0.3),
            (rr.uniform(2, 3.5), rr.uniform(1.5, 2.6), 0.4), (rr.uniform(-0.2, 0.2), 0, rr.uniform(0, 3)))


# ---------------------------------------------------------------- rails, ore carts, the adit
def rail_path():
    pts = []
    x = 64.0
    while x > 36.0:
        pts.append(Vector((x, -36.0, 0)))
        x -= 1.6
    for k in range(13):
        a = math.pi / 2 + (math.pi / 2) * k / 12
        pts.append(Vector((36.0 + 12.0 * math.cos(a), -48.0 + 12.0 * math.sin(a), 0)))
    y = -49.6
    while y > -58.0:
        pts.append(Vector((24.0, y, 0)))
        y -= 1.6
    return pts


def cart(c, rz, load=True, tipped=False, seed=0):
    rr = random.Random(seed)
    rot = (0, 0, rz) if not tipped else (1.6, 0, rz)
    with place(c, rz=rz, rx=(1.45 if tipped else 0.0)):
        hull('rdza', [(x * s, y * s, z) for x, y, z in ((1.0, 1.0, 0.9), (1.0, -1.0, 0.9), (-1.0, 1.0, 0.9),
                                                       (-1.0, -1.0, 0.9)) for s in (1.6, 1.6)] +
             [(x * 2.0, y * 1.45, 2.8) for x in (-1, 1) for y in (-1, 1)])
        boxr('czern', -1.8, 1.8, -1.25, 1.25, 2.6, 2.75)
        for x in (-1.3, 1.3):
            hull('zelazo', [(x + dx, y * (1.48 + (z - 0.9) * 0.22), z) for dx in (-0.2, 0.2) for y in (-1, 1)
                            for z in (0.85, 2.9)])
        for sx in (-1, 1):
            for sy in (-1, 1):
                cyl('zelazo', (sx * 1.1, sy * 1.15, 0.75), 0.6, 0.3, 8, rot=(sy * math.pi / 2, 0, 0))
        if load and not tipped:
            for k in range(6):
                rock('ruda2' if k % 3 == 0 else 'ruda', (rr.uniform(-1.2, 1.2), rr.uniform(-0.7, 0.7), 2.7),
                     (rr.uniform(0.6, 0.9),) * 3, seed * 10 + k, 7)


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
        if i % 1 == 0:
            beam('belki', c - n * 1.9 + Vector((0, 0, 0.15)), c + n * 1.9 + Vector((0, 0, 0.15)), 0.3, 0.7)
        for s in (-1, 1):
            beam('zelazo', a + n * 1.15 * s + Vector((0, 0, 0.45)), b_ + n * 1.15 * s + Vector((0, 0, 0.45)), 0.25, 0.3)
    # buffer stop at the dump end
    e = pts[-1]
    boxr('kamien_k2', e.x - 2.2, e.x + 2.2, e.y - 1.8, e.y - 0.4, 0.0, 1.6)
    boxr('belki', e.x - 2.0, e.x + 2.0, e.y - 0.6, e.y - 0.1, 0.9, 1.5)
    # carts: two loaded on the line, one tipped into the slag at the end
    cart((54.0, -36.0, 0.0), 0.0, True, False, 3)
    cart((44.0, -36.0, 0.0), 0.0, True, False, 4)
    cart((20.5, -61.0, 0.2), 0.6, False, True, 5)
    for k in range(7):
        rock('ruda2' if k % 2 else 'ruda', (19.0 + rr.uniform(-3, 3), -63.0 + rr.uniform(-2, 2), 0.2),
             (rr.uniform(0.5, 1.0),) * 3, 1300 + k, 7)
    # the adit in a basalt outcrop on the east edge
    G = 'sztolnia'
    for k in range(8):
        rock('bazalt' if k % 2 else 'bazalt3', (69.0 + rr.uniform(-1, 3), -48.0 + k * 3.4, 0.0),
             (rr.uniform(4, 6), rr.uniform(3, 4), rr.uniform(8, 15)), 1400 + k, 11, 0.3)
    boxr('czern', 63.0, 67.0, -39.0, -33.0, 0.0, 7.0)
    for sy in (-1, 1):
        boxr('kamien_k', 62.4, 66.0, -36.0 + sy * 3.8 - 1.0, -36.0 + sy * 3.8 + 1.0, 0.0, 7.6)
    boxr('kamien_k', 62.0, 66.4, -41.2, -30.8, 7.6, 9.2)
    boxr('kamien_k2', 62.4, 66.0, -40.0, -32.0, 9.2, 10.4)
    boxr('braz', 61.9, 62.1, -37.6, -34.4, 8.0, 8.8)
    brazier((60.0, -42.0, 0.0), 3.2)


# ---------------------------------------------------------------- slag heaps and obsidian
def heap(c, r, h, seed, glow=True):
    rr = random.Random(seed)
    x, y, z = c
    rock('zuzel', (x, y, z), (r, r * 0.85, h), seed, 12, 0.15)
    for k in range(5):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0.5, 1.0) * r
        rock('zuzel2' if k % 2 else 'zuzel', (x + d * math.cos(a), y + d * math.sin(a), z),
             (r * 0.35, r * 0.3, h * 0.45), seed * 3 + k, 9, 0.3)
    for k in range(4):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(0.3, 0.9) * r
        shard('obsydian' if k % 2 else 'obsydian2', (x + d * math.cos(a), y + d * math.sin(a), z + h * (1 - d / r) * 0.6),
              rr.uniform(1.5, 3.0), rr.uniform(0.5, 0.9), seed * 5 + k)
    if glow:
        for k in range(3):
            a = rr.uniform(0, 6.28)
            d = rr.uniform(0.3, 0.8) * r
            blob('zar_c', (x + d * math.cos(a), y + d * math.sin(a), z + h * (1 - d / r) * 0.75), (0.8, 0.6, 0.4),
                 seed + k, 6)


def slag():
    global G
    G = 'zuzel'
    heap((36.0, -61.0, 0.0), 7.0, 4.5, 81)
    heap((46.0, -54.0, 0.0), 5.0, 3.0, 82)
    heap((-54.0, 4.0, 0.0), 6.5, 3.8, 83)
    heap((48.0, 48.0, 0.0), 9.0, 5.5, 84)
    heap((58.0, 60.0, 0.0), 5.5, 3.5, 85, False)
    heap((-16.0, -56.0, 0.0), 4.0, 2.2, 86, False)
    rr = random.Random(87)
    for k, (x, y) in enumerate(((-62.0, -8.0), (40.0, 22.0), (-20.0, 28.0), (54.0, 30.0), (-62.0, 30.0))):
        for j in range(4):
            shard('obsydian' if j % 2 else 'obsydian2', (x + rr.uniform(-2, 2), y + rr.uniform(-2, 2), 0.2),
                  rr.uniform(1.5, 4.0), rr.uniform(0.6, 1.1), 1500 + k * 7 + j)


# ---------------------------------------------------------------- broken workshop walls
def ruins():
    global G
    G = 'ruiny'
    rr = random.Random(91)
    # south-west workshop: four broken walls, door gap to the forecourt, a cold hearth and workbench
    wall('bazalt2', (-62.0, -60.0), (-40.0, -60.0), 1.8, 6.0, 101, broken=0.8, step=2.6)
    wall('bazalt2', (-62.0, -60.0), (-62.0, -44.0), 1.8, 7.5, 102, broken=0.6, step=2.6)
    wall('bazalt2', (-62.0, -44.0), (-50.0, -44.0), 1.8, 7.0, 103, broken=0.7, step=2.6)
    wall('bazalt2', (-40.0, -60.0), (-40.0, -54.0), 1.8, 5.0, 104, broken=0.6, step=2.4)
    wall('bazalt2', (-40.0, -49.0), (-40.0, -45.0), 1.8, 4.0, 105, broken=0.5, step=2.0)
    for p in ((-62.0, -60.0), (-62.0, -44.0), (-40.0, -60.0)):
        boxr('kamien_k', p[0] - 1.4, p[0] + 1.4, p[1] - 1.4, p[1] + 1.4, 0.0, 8.2 if p[1] == -44.0 else 6.8)
    boxr('kamien_k2', -60.0, -54.0, -58.0, -55.0, 0.0, 2.6)
    boxr('wegiel', -59.4, -54.6, -57.4, -55.6, 2.6, 2.8)
    boxr('kamien_k', -52.0, -46.0, -52.5, -50.5, 0.0, 2.2)
    ingots((-49.0, -51.5, 2.2), 2, 2, 2, 0.2, 'rdza', 0.6)
    for k in range(10):
        rock('bazalt2' if k % 2 else 'kamien_k2', (rr.uniform(-61, -41), rr.uniform(-59, -45), 0.0),
             (rr.uniform(0.8, 1.6),) * 2 + (rr.uniform(0.5, 1.2),), 1600 + k, 7)
    # north-west workshop beside the hall (a shell of walls, one tall gable corner)
    wall('bazalt2', (-62.0, 36.0), (-40.0, 36.0), 1.8, 9.0, 111, broken=0.7, step=2.8)
    wall('bazalt2', (-62.0, 36.0), (-62.0, 62.0), 1.8, 11.0, 112, broken=0.55, step=2.8)
    wall('bazalt2', (-62.0, 62.0), (-44.0, 62.0), 1.8, 12.0, 113, broken=0.5, step=2.8)
    boxr('kamien_k', -63.4, -60.6, 60.6, 63.4, 0.0, 13.5)
    boxr('kamien_k', -63.4, -60.6, 34.6, 37.4, 0.0, 9.5)
    boxr('kamien_k2', -58.0, -50.0, 52.0, 58.0, 0.0, 2.8)        # old hearth
    boxr('wegiel', -57.4, -50.6, 52.6, 57.4, 2.8, 3.0)
    for k in range(10):
        rock('bazalt2' if k % 2 else 'kamien_k2', (rr.uniform(-60, -40), rr.uniform(38, 60), 0.0),
             (rr.uniform(0.8, 1.8),) * 2 + (rr.uniform(0.5, 1.2),), 1700 + k, 7)
    # outer forecourt walls along the south edge, broken, on both sides of the road
    wall('bazalt2', (-34.0, -64.0), (-9.0, -64.0), 1.6, 4.5, 121, broken=0.8, step=2.5)
    wall('bazalt2', (9.0, -64.0), (16.0, -64.0), 1.6, 4.5, 122, broken=0.6, step=2.5)
    for sx in (-1, 1):
        boxr('kamien_k', sx * 9.0 - 1.4, sx * 9.0 + 1.4, -65.4, -62.6, 0.0, 6.5)
        boxr('kamien_k2', sx * 9.0 - 1.7, sx * 9.0 + 1.7, -65.7, -62.3, 6.5, 7.1)
    # east wall stub between the moulds and the rails
    wall('bazalt2', (62.0, -6.0), (62.0, -26.0), 1.6, 6.0, 131, broken=0.75, step=2.5)
    # braziers at the hall gate
    for sx in (-1, 1):
        brazier((sx * 12.5, HY0 - 4.2, HZ), 3.6)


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
        with place((fx, fy, fz), rz=frz):
            boxr('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
            boxr('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
            boxr('c_man', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
            boxr('c_man', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
            boxr('c_man', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
            box('c_man', (0, 0, 4.5), (0.8, 0.8, 1.0))


FIGS = [(-4.0, -20.0, 0.3, 0.3), (2.5, 16.0, 2.0, 2.9), (-27.0, -17.0, 0.0, 2.2)]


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
    sc.view_settings.exposure = float(arg('--exposure', '0.35'))
    setup_world()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.6
    sun.data.color = (1.0, 0.62, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(66), 0, math.radians(-40)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 0.9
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
        ((-84.0, -98.0, 74.0), (4.0, 8.0, 4.0), 26, 'PERSP'),       # (1) 3/4 game camera from the south-west
        ((100.0, -86.0, 60.0), (-6.0, 12.0, 4.0), 24, 'PERSP'),       # (2) from the south-east over the rails and crucible
        ((2.0, -57.0, 5.6), (-2.0, 30.0, 12.0), 20, 'PERSP'),          # (3) player eye on the approach road
        ((5.0, 6.0, 300.0), (5.0, 6.0001, 0.0), 0, 'ORTHO'),          # (4) top-down footprint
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
    plaza()
    channel()
    hall()
    smoke()
    forge_inside()
    crucible()
    golem()
    rails()
    slag()
    ruins()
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
