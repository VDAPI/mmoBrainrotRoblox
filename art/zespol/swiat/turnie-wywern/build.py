"""Turnie Wywern (swiat.turnie-wywern): the wyvern crags of Spalone Pustkowia (lvl 45-70), v02.

A cluster of tall dark basalt crags built from bundles of hexagonal columns (organ-pipe basalt, up to ~50 studs) round a
raised central basalt mesa (top 16 studs above the base, ~44 x 34 studs of open ash). Lava seeps glow between the
columns at every crag foot, glowing cracks run out over the ash, sulphur-crusted smoke vents steam on the base and on
the mesa. Huge wyvern nests of charred branches and bones sit on the crag tops, on ledges and on the mesa (the brood
nest with giant scaly eggs, some cracked open, one with a glowing hatching crack). At the foot: the scorched remains of
an adventurers' camp (burnt collapsed tents, scattered shields, a dead campfire, a dropped pack, bedrolls; no blood),
prey skeletons, ash drifts and fallen column chunks. A winding ledge path on basalt-column supports climbs from the base
along the mesa's front and left side up onto the mesa. Wide open ash at the base (front, -Y) and on the mesa for the
wyverns that dive from the crags.

v02 (2026-12-24, after the critics): the way up the mesa is a causeway of broken basalt columns in steps, its edges ragged
columns standing from the ground; the mesa's wall closed all round; nests woven of withies, green speckled eggs; the
Elite's place dressed at its rim: a great skeleton with scorched ribs, a horned skull, clawed column stumps, burnt ground
and gouges; no thing of the art inside the two free circles. Shared pieces: ../skalnik.py.

Units: 1 Blender unit = 1 stud. Origin = centre of the base floor (ground level z = 0). The approach / ramp foot faces
-Y (Blender) = -Z in the game. Blender Z up, the GLB is Y up.
Separate objects, one per element (wywerny_<element>), each with its own material slots, object origin = bottom
centre; plus the 1-stud marker cube `world_wyvern_crags_01__ref` at the scene origin.

    /tmp/bpyenv/bin/python build.py [--ver v01] [--no-render] [--samples 24] [--threads 1] [--shots 1234] [--pct 100]

Writes <ver>.glb, <ver>_{1,2,3}.png (+ <ver>_4.png top-down plan for the montage); montage.py builds the montage.
Ground, road, far ridges, the volcano, dead trees, smoke, the wyvern silhouettes in the sky and the 5-stud figures are
render-only.
"""
import math
import os
import random
import sys

import bpy  # noqa: E402
import bmesh
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from skalnik import Kit  # noqa: E402

VER = arg('--ver', 'v02')
SAMPLES = int(arg('--samples', '24'))
RENDER = '--no-render' not in argv

PAL = {
    # basalt: near-black blue-grey columns in three tones, a warm rust tone near the lava, slag
    'bazalt': '#3A373F', 'bazalt2': '#49454F', 'bazalt3': '#2D2B32', 'bazalt_r': '#553A32', 'zuzel': '#1A1716',
    # ash: pale dust on column tops and drifts, the trodden path, the mesa top
    'popiol': '#8E8780', 'popiol2': '#6E6862', 'sciezka': '#7C736A', 'spalone': '#594F48', 'spalone2': '#443C38', 'rysa': '#1B1819', 'siarka': '#A89448',
    # lava glow
    'lawa': '#FF5A14', 'zar': '#FF8A2A',
    # nests: charred branches, charcoal, singed straw lining
    'galaz': '#3A2E26', 'galaz2': '#56443A', 'galaz3': '#1E1916', 'slomka': '#6E5A40', 'slomka2': '#8C7550',
    # bones, horn, eggs (grey-green shell, dark speckles, the dark inside of hatched shells)
    'kosc': '#D6C8AA', 'kosc2': '#B0A184', 'rog': '#4A3E34', 'oczodol': '#16110E',
    'jajo': '#8F8F72', 'jajo_l': '#3B2C24', 'jajo_w': '#1C2422', 'luska': '#4C4A3E',
    # the adventurers' camp: canvas (whole / scorched), poles, iron, shields in the colours of the realm's guilds
    'plotno': '#A8987A', 'plotno_s': '#3C3430', 'drewno': '#5A4030', 'wegiel': '#1A1614', 'metal': '#3A3A40',
    'stal': '#A0A4AC', 'skora': '#7A5636', 'tarcza_n': '#2E4A7A', 'tarcza_z': '#3E6A3A', 'tarcza_b': '#D6CDB6',
    'tarcza_r': '#8A3A28', 'zloto': '#C09040', 'lina': '#6E5A44', 'koc': '#5A6A4A',
}
EMIT = {'lawa': 3.0, 'zar': 2.6}
ROUGH = {'metal': 0.5, 'stal': 0.35, 'zloto': 0.35, 'jajo': 0.55, 'jajo_l': 0.5, 'bazalt': 0.8, 'bazalt2': 0.78}
METAL = {'metal': 0.55, 'stal': 0.8, 'zloto': 0.75}
CTX = {'c_ash': '#4E4C52', 'c_ash2': '#5A5550', 'c_ashhi': '#76716E', 'c_road': '#68605A', 'c_crack': '#221E1C',
       'c_lava': '#FF6A1F', 'c_dead': '#221C19', 'c_far': '#463E54', 'c_far2': '#382F44', 'c_volc': '#2A2427',
       'c_rock': '#35333A', 'c_man': '#3C4560', 'c_man2': '#7A4A2E', 'c_smoke': '#5A5058', 'c_smoke2': '#8A8088',
       'c_wyv': '#1E1618', 'c_wyv2': '#4A2620'}
ALLPAL = dict(PAL, **CTX, ref='#FF00FF')

GROUP = 'rekwizyty'
BM = {}
LIGHTS = []   # (position, watts, colour)
SMOKE = []    # (position, seed, size, kind): render-only puffs; in the game a Smoke / ParticleEmitter at the same spot


SMOOTH = {'jajo'}


def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def bm(m):
    g = 'ctx' if m.startswith('c_') else GROUP
    BM.setdefault(g, {})
    if m not in BM[g]:
        BM[g][m] = bmesh.new()
    return BM[g][m]


K = Kit(bm)


def merge(src, m):
    b = bm(m)
    mp = {v: b.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        try:
            b.faces.new([mp[v] for v in f.verts])
        except ValueError:
            pass
    src.free()


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(m, c, s, rot=(0, 0, 0)):
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    v = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
         (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    M = mtx(c, rot)
    b = bm(m)
    vs = [b.verts.new(M @ Vector(p)) for p in v]
    for f in CUBE_F:
        b.faces.new([vs[i] for i in f])


def boxr(m, x0, x1, y0, y1, z0, z1, rot=(0, 0, 0)):
    box(m, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), rot)


def hull(m, pts, M=None):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    try:
        r = bmesh.ops.convex_hull(b, input=vs)
    except Exception:
        b.free()
        return
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    merge(b, m)


def pole(m, a, b_, r, n=3, r2=None, roll=0.0):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation(a) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    r2 = r if r2 is None else r2
    pts = []
    for i in range(n):
        an = 2 * math.pi * (i + 0.5) / n
        pts.append((r * math.cos(an), r * math.sin(an), 0))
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


def tube(m, pts, radii, n=5, cap=True):
    """A tapering curved tube (bone, horn) through pts; ends in a point when the last radius is 0."""
    b = bm(m)
    rings = []
    pts = [Vector(p) for p in pts]
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
        u = d.cross(ref).normalized()
        v = d.cross(u).normalized()
        r = radii[i]
        if r <= 0.001:
            rings.append([b.verts.new(p)])
        else:
            rings.append([b.verts.new(p + (u * math.cos(2 * math.pi * k / n) + v * math.sin(2 * math.pi * k / n)) * r)
                          for k in range(n)])
    for ra, rb in zip(rings, rings[1:]):
        if len(rb) == 1:
            for k in range(n):
                b.faces.new([ra[k], ra[(k + 1) % n], rb[0]])
        else:
            for k in range(n):
                b.faces.new([ra[k], ra[(k + 1) % n], rb[(k + 1) % n], rb[k]])
    if cap and len(rings[0]) > 1:
        b.faces.new(list(reversed(rings[0])))
    if cap and len(rings[-1]) > 1:
        b.faces.new(rings[-1])


def prism(m, pts2, depth, M):
    """A flat shape from a 2D outline in the local XZ plane, depth along local Y (centred)."""
    b = bmesh.new()
    vs = [b.verts.new((x, -depth / 2, z)) for x, z in pts2]
    f = b.faces.new(vs)
    r = bmesh.ops.extrude_face_region(b, geom=[f])
    nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
    bmesh.ops.translate(b, verts=nv, vec=(0, depth, 0))
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    merge(b, m)


def rock(m, c, s, seed, n=12, flat=0.0, rz=None, rot=None):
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
    hull(m, pts, mtx(c, rot or (0, 0, rr.uniform(0, 6.28) if rz is None else rz)))


# ---------------------------------------------------------------- small story props


def bone(a, b_, r, m='kosc'):
    a, b_ = Vector(a), Vector(b_)
    d = (b_ - a)
    tube(m, [a + d * 0.06, a + d * 0.5, b_ - d * 0.06], [r * 0.85, r * 0.7, r * 0.85], 4)
    for p in (a, b_):
        rock(m, p, (r * 1.6, r * 1.6, r * 1.4), int(p.x * 13 + p.y * 7) & 0xffff, 7)


def skull(c, yaw, s=1.0, horns=True):
    """A horned mountain-goat skull (prey of the harpies): cranium, snout, dark sockets, curled horns."""
    R = Euler((0, 0, yaw)).to_matrix()
    C = Vector(c)
    P = lambda x, y, z: C + R @ Vector((x * s, y * s, z * s))
    hull('kosc', [P(x, y, z) for x in (-0.55, 0.55) for y in (-0.35, 0.45) for z in (0.0, 0.85)]
         + [P(0, 0.05, 1.05), P(0, 0.6, 0.5)])
    hull('kosc', [P(x, y, z) for x in (-0.28, 0.28) for y in (-0.35, -1.45) for z in (0.05, 0.5)] + [P(0, -1.5, 0.25)])
    for sx in (-1, 1):
        hull('oczodol', [P(sx * 0.46 + dx, -0.38 + dy, 0.55 + dz) for dx in (-0.13, 0.13) for dy in (-0.05, 0.12)
                         for dz in (-0.11, 0.11)])
    if horns:
        for sx in (-1, 1):
            pts = [P(sx * 0.35, 0.25, 0.85), P(sx * 0.9, 0.7, 1.25), P(sx * 1.35, 1.05, 0.9), P(sx * 1.3, 0.75, 0.35),
                   P(sx * 1.05, 0.35, 0.3)]
            tube('rog', pts, [0.24 * s, 0.2 * s, 0.15 * s, 0.09 * s, 0.0], 5)


def ribcage(c, yaw, L, seed, s=1.0):
    """A large prey skeleton lying on its side in the snow: spine, arched ribs, skull, scattered leg bones."""
    rr = random.Random(seed)
    R = Euler((0, 0, yaw)).to_matrix()
    C = Vector(c)
    P = lambda x, y, z: C + R @ Vector((x, y, z))
    sp = [P(-L / 2 + L * i / 6, 0, 2.0 * s + 0.6 * math.sin(math.pi * i / 6) * s) for i in range(7)]
    tube('kosc', sp, [0.4 * s] * 7, 5)
    for i in range(1, 6):
        q = sp[i]
        for side in (-1, 1):
            if side == 1 and i == 4:
                continue     # one broken rib
            h = q.z - C.z
            ribs = [q, q + R @ Vector((0.2, side * 1.3 * s, h * 0.1)), q + R @ Vector((0.4, side * 1.9 * s, -h * 0.45)),
                    q + R @ Vector((0.5, side * 1.6 * s, -h * 0.95))]
            tube('kosc', ribs, [0.22 * s, 0.2 * s, 0.17 * s, 0.12 * s], 4)
        # vertebra spikes
        pole('kosc2', q, q + Vector((0, 0, 0.9 * s)), 0.16 * s, 3, 0.04)
    skull(P(-L / 2 - 1.6 * s, 0.4, 0.05), yaw + math.pi / 2 + 0.3, 1.25 * s)
    for k in range(4):
        a = P(rr.uniform(-L / 2, L / 2), rr.choice((-1, 1)) * rr.uniform(2.6, 4.2) * s, 0.25)
        an = rr.uniform(0, 6.28)
        bone(a, a + Vector((math.cos(an), math.sin(an), 0.05)) * rr.uniform(2.2, 3.2) * s, 0.2 * s)


def bone_pile(c, n, seed, spread=1.6):
    rr = random.Random(seed)
    x, y, z = c
    for k in range(n):
        a = Vector((x + rr.uniform(-spread, spread), y + rr.uniform(-spread, spread), z + 0.2 + 0.15 * (k % 3)))
        an = rr.uniform(0, 6.28)
        bone(a, a + Vector((math.cos(an), math.sin(an), rr.uniform(-0.1, 0.25))) * rr.uniform(1.2, 2.4),
             rr.uniform(0.13, 0.2), 'kosc' if k % 3 else 'kosc2')
    if n >= 4:
        skull((x + rr.uniform(-0.5, 0.5), y + rr.uniform(-0.5, 0.5), z + 0.1), rr.uniform(0, 6.28), 0.8, rr.random() > 0.4)


def rag(top, yaw, w, h, m, seed, tilt=0.15):
    """A torn strip of cloth hanging from top (centre of its upper edge), jagged lower edge."""
    rr = random.Random(seed)
    n = 4
    pts = [(-w / 2, 0.0), (w / 2, 0.0)]
    for i in range(n, -1, -1):
        x = -w / 2 + w * i / n
        pts.append((x, -h * rr.uniform(0.55, 1.0) if i % 2 == 0 else -h * rr.uniform(0.3, 0.6)))
    pts = [pts[0], pts[1]] + pts[2:]
    M = mtx(top, (tilt, 0, yaw))
    # outline must be simple; order: top-left, top-right, then the jagged bottom right->left
    prism(m, [pts[0]] + [pts[1]] + pts[2:], 0.06, M)




def beam(m, a, b_, t, w=None, roll=0.0):
    a, b_ = Vector(a), Vector(b_)
    d = b_ - a
    q = d.to_track_quat('Z', 'Y')
    M = Matrix.Translation((a + b_) / 2) @ q.to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z')
    w = w or t
    L = d.length
    hull(m, [(sx * w / 2, sy * t / 2, sz * L / 2) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)], M)


def frame(o, ex, ez):
    """A matrix whose local X = ex, local Z = ez (made orthogonal), local Y = their normal, origin o."""
    ex = Vector(ex).normalized()
    ez = Vector(ez)
    ez = (ez - ex * ez.dot(ex)).normalized()
    ey = ez.cross(ex)
    M = Matrix(((ex.x, ey.x, ez.x, o[0]), (ex.y, ey.y, ez.y, o[1]), (ex.z, ey.z, ez.z, o[2]), (0, 0, 0, 1)))
    return M


# ---------------------------------------------------------------- basalt columns
def hexcol(m, x, y, z0, h, r, rot, lean=(0.0, 0.0), tilt=(0.0, 0.0), rtop=None, sink=0.6):
    """One hexagonal basalt column (6 sides): base at z0 (sunk a little), top at z0 + h moved by lean, the top cut
    tilted (broken columns). Returns the top centre."""
    rtop = r if rtop is None else rtop
    tx, ty = x + lean[0], y + lean[1]
    pts = []
    for k in range(6):
        a = rot + math.pi / 3 * k
        c, s = math.cos(a), math.sin(a)
        pts.append((x + r * c, y + r * s, z0 - sink))
        pts.append((tx + rtop * c, ty + rtop * s, z0 + h + tilt[0] * rtop * c + tilt[1] * rtop * s))
    hull(m, pts)
    return Vector((tx, ty, z0 + h))


def ashcap(x, y, z, r, rot, t=0.32, m='popiol'):
    hull(m, [(x + r * math.cos(rot + math.pi / 3 * k), y + r * math.sin(rot + math.pi / 3 * k), zz)
             for k in range(6) for zz in (z - 0.05, z + t)])


def hexring(x, y, z, r, rot, tilt=(0.0, 0.0)):
    return [(x + r * math.cos(rot + math.pi / 3 * k), y + r * math.sin(rot + math.pi / 3 * k),
             z + tilt[0] * r * math.cos(rot + math.pi / 3 * k) + tilt[1] * r * math.sin(rot + math.pi / 3 * k))
            for k in range(6)]


def stacked(x, y, z0, h, r, rot, lean, rr, m, cap=False, tilt=(0.0, 0.0), hide=0.0, top=None, worn=0.0):
    """A tall column split into drums (the joints of real basalt), each drum a bit narrower and of another tone. Open
    below (`hide`: the foot of it stands inside its neighbours and is left out). `cap`: ash lies on its top; `worn`: the
    top's edge broken off by so much."""
    segs = []
    left = h
    while left > 0:
        s = left if left < 20 else rr.uniform(11.0, 17.0)
        if left - s < 4:
            s = left
        segs.append(s)
        left -= s
    z = z0
    cx, cy = x, y
    rr_ = r
    for i, s in enumerate(segs):
        last = i == len(segs) - 1
        lx, ly = lean[0] * s / h, lean[1] * s / h
        if last or z + s > z0 + hide:
            a = max(z - (0.6 if i == 0 else 0.0), z0 + hide) if hide else z - (0.6 if i == 0 else 0.0)
            t = max(0.0, (a - z) / s)
            tone = m if i % 2 == 0 else ('bazalt2' if m != 'bazalt2' else 'bazalt')
            tl = tilt if last else (0.0, 0.0)
            rings = [hexring(cx + lx * t, cy + ly * t, a, rr_ * (1 - 0.015 * t), rot)]
            r1 = rr_ * 0.985
            if last and worn:
                rings.append(hexring(cx + lx, cy + ly, z + s - worn, r1, rot, tl))
                r1 -= worn * 0.8
            rings.append(hexring(cx + lx, cy + ly, z + s, r1, rot, tl))
            K.loft(tone, rings, top=((top or ('popiol' if cap else tone)) if last else None))
        cx, cy, z = cx + lx, cy + ly, z + s
        rr_ *= 0.955 if s > 6 else 0.98
    return Vector((cx, cy, z))


def crack(p, a, L, seed, w=0.55, z=0.0):
    """A glowing lava crack in the ash: one jagged split, wide in the middle and pinched at its ends, with a side branch,
    between low broken lips of slag."""
    rr = random.Random(seed)

    def split(p, a, L, w, n):
        pts = [Vector((p[0], p[1], 0))]
        for k in range(n):
            a2 = a + (0.65 if k % 2 else -0.65) * rr.uniform(0.5, 1.2)
            pts.append(pts[-1] + Vector((math.cos(a2), math.sin(a2), 0)) * L / n * rr.uniform(0.7, 1.3))
        lo, hi, lo2, hi2 = [], [], [], []
        for k, q in enumerate(pts):
            d = (pts[min(k + 1, n)] - pts[max(k - 1, 0)]).normalized()
            sd = Vector((-d.y, d.x, 0))
            ww = w * (0.12 + math.sin(math.pi * (k + 0.3) / (n + 0.6))) * rr.uniform(0.7, 1.15)
            lo.append(q - sd * ww + Vector((0, 0, z + 0.13)))
            hi.append(q + sd * ww + Vector((0, 0, z + 0.13)))
            o = ww + rr.uniform(0.35, 0.8)
            lo2.append(q - sd * o + Vector((0, 0, z - 0.12)))
            hi2.append(q + sd * o + Vector((0, 0, z - 0.12)))
        for k in range(n):
            up = Vector((0, 0, rr.uniform(0.05, 0.16)))
            K.face('lawa', [lo[k], lo[k + 1], hi[k + 1], hi[k]])
            for e, f, sg in ((lo, lo2, 1), (hi, hi2, -1)):
                m0, m1 = e[k] + up, e[k + 1] + up
                for q in ([f[k], f[k + 1], m1, m0], [m0, m1, e[k + 1], e[k]]):
                    K.face('zuzel', q if sg > 0 else list(reversed(q)))
        return pts, a
    n = max(4, int(L / 1.9))
    pts, a = split(p, a, L, w * 0.75, n)
    if L > 7:
        split(pts[n // 2], a + rr.choice((-0.9, 0.9)), L * 0.4, w * 0.45, 3)


def seep(x, y, R, z=0.0, rr=None):
    """Molten glow under a crag: a flat emissive disc that shows only in the seams between the foot columns."""
    rr = rr or random.Random(int(x * 7 + y * 13))
    hull('lawa', [(x + R * math.cos(t) * rr.uniform(0.92, 1.04), y + R * math.sin(t) * rr.uniform(0.92, 1.04), zz)
                  for t in [2 * math.pi * k / 7 for k in range(7)] for zz in (z + 0.02, z + 0.12)])


def drift(c, rx, ry, h, seed, rz=None, m='popiol'):
    rock(m, c, (rx, ry, h), seed, 12, flat=0.05, rz=rz)


# the two circles where the fights are (Data/WorldModels camp: the plaza, the Elite's place): nothing stands in them
FREE = [(29.0, -40.5, 15.6), (-4.0, -40.8, 20.0)]


def free(x, y, r=0.0):
    return any(math.hypot(x - a, y - b) < q + r for a, b, q in FREE)


def crag(name, x, y, H, R, seed, z0=0.0, lean=(0.0, 0.0), flat=0.0, rc=2.0, asp=1.0, cracks=3):
    """A basalt crag: a bundle of hexagonal columns on a hex grid, tallest in the middle, falling off to the edge,
    joints every 8-13 studs, some tops broken at a slant, ash on the flat tops; lava glowing in the seams at the foot,
    cracks running out over the ash, fallen column drums and ash drifts round it. flat = radius of a level top for a
    nest. Returns the top centre."""
    global GROUP
    GROUP = name
    rr = random.Random(seed * 37 + 5)
    rot = rr.uniform(0, math.pi / 3)
    s = rc * 1.70
    a1 = Vector((math.cos(rot + math.pi / 6), math.sin(rot + math.pi / 6))) * s
    a2 = Vector((math.cos(rot + math.pi / 2), math.sin(rot + math.pi / 2))) * s
    ea = rr.uniform(0, math.pi)
    n = int(R / s) + 2
    top = Vector((x + lean[0], y + lean[1], z0 + H))
    sa = rr.uniform(0, 6.28)
    sh_c = Vector((math.cos(sa), math.sin(sa))) * R * 0.55
    sh_h = rr.uniform(0.5, 0.72)
    skew = rr.uniform(0.0, 0.18)
    skew_dir = sa + math.pi + rr.uniform(-0.8, 0.8)
    cols = {}
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            p = a1 * i + a2 * j
            u = p.x * math.cos(ea) + p.y * math.sin(ea)
            v = -p.x * math.sin(ea) + p.y * math.cos(ea)
            d = math.hypot(u, v / asp)
            if d > R + rr.uniform(-0.6, 0.6):
                continue
            ang = math.atan2(p.y, p.x)
            # main spire (level top of radius flat, steep fall to the skirt), a shoulder on one side, a lean of the
            # whole top towards skew_dir: an asymmetric crag, not a chimney
            dm = max(0.0, d - flat) / max(1.0, R - flat)
            fm = 1.0 - 0.9 * min(1.0, dm) ** 1.15
            ds = (p - sh_c).length / (R * 0.55)
            fs = sh_h * (1.0 - 0.75 * min(1.0, ds) ** 1.2)
            f = max(fm, fs) * (1.0 + skew * math.cos(ang - skew_dir) * min(1.0, d / R))
            if i == 0 and j == 0:
                h = H
            elif d < flat:
                h = H * rr.uniform(0.975, 0.995)
            elif d < flat + s * 1.1 and p.y > 0.5 and rr.random() < 0.5 and H > 25:
                h = H + rr.uniform(1.2, 3.0)                         # fangs behind the nest
            else:
                h = H * min(0.97, f) * rr.uniform(0.8, 1.04)
                h = round(h / 2.5) * 2.5 + rr.uniform(-0.4, 0.4)    # terraces
            h = max(h, 2.2)
            r = rc * rr.uniform(0.93, 1.02)
            broken = d >= flat and rr.random() < 0.3 and h < H * 0.92
            tilt = (rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6)) if broken else (0.0, 0.0)
            if h < H * 0.35 and z0 < 0.5:
                m = rr.choice(('bazalt_r', 'bazalt3', 'bazalt'))
            else:
                m = rr.choice(('bazalt', 'bazalt', 'bazalt2', 'bazalt3'))
            cap = d >= flat and rr.random() < 0.22
            cols[(i, j)] = (p, h, r, rot + rr.uniform(-0.05, 0.05), m, cap, tilt)
    for (i, j), (p, h, r, ro, m, cap, tilt) in cols.items():
        # what stands inside the ring of its neighbours is not drawn
        hide = min(cols[q][1] if q in cols else 0.0 for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1), (i + 1, j - 1),
                                                              (i - 1, j + 1))) - 2.0
        stacked(x + p.x, y + p.y, z0, h, r, ro, (lean[0] * h / H, lean[1] * h / H), rr, m, cap=cap, tilt=tilt,
                hide=max(0.0, hide), worn=0.22 if h < 10 else 0.0)
    if z0 < 0.5:
        for k in range(cracks):
            a = ea + 2 * math.pi * (k + rr.uniform(0.1, 0.8)) / cracks
            px, py = x + (R - 0.6) * math.cos(a), y + (R - 0.6) * math.sin(a)
            seep(px, py, rr.uniform(1.4, 2.2), 0.0, rr)
            crack((x + (R + 0.6) * math.cos(a), y + (R + 0.6) * math.sin(a)), a, rr.uniform(5, 9), seed * 11 + k)
            if k < 2:
                LIGHTS.append((Vector((x + (R + 1.5) * math.cos(a), y + (R + 1.5) * math.sin(a), 1.0)), 90.0, (1.0, 0.38, 0.1)))
        # fallen drums and broken stumps round the foot
        for k in range(int(R * 0.5)):
            a = rr.uniform(0, 6.28)
            d = R + rr.uniform(0.8, 4.0)
            px, py = x + d * math.cos(a), y + d * math.sin(a)
            if free(px, py, 3.0):
                continue
            if rr.random() < 0.55:
                L = rr.uniform(3, 6)
                b = rr.uniform(0, 6.28)
                rr_ = rc * rr.uniform(0.85, 1.0)
                pole(rr.choice(('bazalt', 'bazalt2', 'bazalt3')), (px, py, rr_ * 0.75),
                     (px + L * math.cos(b), py + L * math.sin(b), rr_ * 0.75 + rr.uniform(-0.4, 0.8)), rr_, 6,
                     roll=rr.uniform(0, 1))
            else:
                hh = rr.uniform(1.2, 3.5)
                hexcol(rr.choice(('bazalt', 'bazalt_r')), px, py, 0.0, hh, rc * rr.uniform(0.85, 1.0), rot,
                       tilt=(rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5)))
        for k in range(2):
            a = rr.uniform(0, 6.28)
            drift((x + (R + 1.5) * math.cos(a), y + (R + 1.5) * math.sin(a), 0.0), R * 0.55, R * 0.32, 1.2,
                  seed * 5 + k, a, 'popiol2')
    return top


def ledge(name, c, yaw, L, D, seed):
    """A shelf of short hex columns sticking out of a crag face (local +Y = out), ash on top. Returns its top centre."""
    global GROUP
    GROUP = name
    rr = random.Random(seed)
    x, y, z = c
    R = Euler((0, 0, yaw)).to_matrix()
    P = lambda u, v, w: tuple(Vector((x, y, z)) + R @ Vector((u, v, w)))
    pts = [P(u, v, w) for u in (-L / 2, L / 2) for v in (-2.0, D) for w in (0.0, -1.2)]
    pts += [P(rr.uniform(-L / 3, L / 3), D * 0.2 - 2.0, -4.0), P(0, -2.5, -5.5)]
    hull('bazalt2', pts)
    hull('popiol', [P(u, v, 0.0) for u in (-L / 2 + 0.1, L / 2 - 0.1) for v in (-1.0, D - 0.1)]
         + [P(u, v, 0.3) for u in (-L / 2 + 0.5, L / 2 - 0.5) for v in (-0.6, D - 0.5)])
    # broken column ends under the lip
    for k in range(3):
        u = -L / 2 + L * (k + 0.5) / 3
        p = P(u, D - 0.9, -1.2)
        hexcol('bazalt3', p[0], p[1], p[2] - rr.uniform(1.5, 3.5), rr.uniform(1.0, 3.0), 0.9, yaw, sink=0.0,
               tilt=(rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6)))
    return P(0, D * 0.4, 0.3)


# ---------------------------------------------------------------- small story props
def scale_(c, yaw, L, m='luska'):
    """A shed wyvern scale: a flat pointed plate lying in the ash."""
    w = L * 0.45
    M = mtx(c, (0, 0, yaw))
    hull(m, [(0, 0, 0), (L * 0.25, w, 0), (L, 0, 0), (L * 0.25, -w, 0), (L * 0.3, 0, 0.12)], M)


def round_shield(c, r, rot, m, scorch=False):
    cyl(m, c, r, 0.16, 10, rot=rot)
    cyl('metal', c, r * 1.04, 0.1, 10, rot=rot)
    M = mtx(c, rot)
    cyl('stal', tuple(M @ Vector((0, 0, 0.14))), r * 0.25, 0.14, 6, r * 0.12, rot=rot)
    if scorch:
        M2 = M @ Matrix.Translation((r * 0.3, -r * 0.2, 0.17))
        prism('wegiel', [(-r * 0.4, 0), (0, r * 0.35), (r * 0.5, r * 0.1), (r * 0.3, -r * 0.4), (-r * 0.2, -r * 0.35)],
              0.03, M2 @ Matrix.Rotation(math.pi / 2, 4, 'X'))


def kite_shield(c, s, rot, m, m2='tarcza_b'):
    M = mtx(c, rot) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    out = [(-0.9 * s, 1.0 * s), (0.9 * s, 1.0 * s), (0.85 * s, 0.1 * s), (0.4 * s, -0.9 * s), (0.0, -1.5 * s),
           (-0.4 * s, -0.9 * s), (-0.85 * s, 0.1 * s)]
    prism(m, out, 0.16, M)
    prism(m2, [(-0.18 * s, 0.9 * s), (0.18 * s, 0.9 * s), (0.18 * s, -1.2 * s), (-0.18 * s, -1.2 * s)], 0.22, M)


def helmet(c, s, rot):
    cyl('metal', c, 0.75 * s, 0.75 * s, 8, 0.45 * s, rot=rot)
    M = mtx(c, rot)
    cyl('stal', tuple(M @ Vector((0, 0, 0.7 * s))), 0.45 * s, 0.22 * s, 8, 0.0, rot=rot)
    cyl('metal', c, 0.85 * s, 0.08 * s, 8, rot=rot)


# ---------------------------------------------------------------- the nest
def nest(name, c, r, seed, eggs=(), bones=2, loot=0, under=1.0, egg_s=1.0, strands=4):
    """A wyvern nest: a wall of charred withies woven in and out round a dished bed of singed straw, branch ends sticking
    out (a few tips still glow), great bones worked into the wall; speckled eggs lying in the straw, stolen gear."""
    global GROUP
    GROUP = name
    rr = random.Random(seed)
    x, y, z = c
    print('NEST %s (%.1f, %.1f, %.1f) r %.1f eggs %s' % (name, x, y, z, r, ','.join(eggs) or '-'))
    th = 0.27 * (r / 5) ** 0.5 + 0.08
    n = 10
    A = [2 * math.pi * k / n for k in range(n)]
    K.loft('galaz3', [[(x + r * 0.45 * math.cos(a), y + r * 0.45 * math.sin(a), z - 0.9 * under) for a in A],
                      [(x + r * 0.93 * math.cos(a), y + r * 0.93 * math.sin(a), z + 0.35) for a in A],
                      [(x + r * 0.9 * math.cos(a), y + r * 0.9 * math.sin(a), z + r * 0.2) for a in A]], bottom=under > 0.3)
    K.lining('slomka', 'slomka2', c, r, seed + 5, 0.5, int(r * 1.6))
    wall = r * 0.30
    K.weave(c, r, wall, seed, ('galaz3', 'galaz', 'galaz', 'galaz2'), strands, th * (1 if r > 7 else 1.2), 2.3 if r > 7 else 3.2)
    # branch ends out of the wall, forked; a few charred tips still glow
    for k in range(int(r * 1.5)):
        a = 2 * math.pi * (k + rr.uniform(0, 0.7)) / int(r * 1.5)
        base = Vector((x + r * 0.82 * math.cos(a), y + r * 0.82 * math.sin(a), z + rr.uniform(0.4, wall)))
        d = Vector((math.cos(a + rr.uniform(-0.8, 0.8)), math.sin(a + rr.uniform(-0.8, 0.8)), rr.uniform(-0.1, 0.8))).normalized()
        L = rr.uniform(2.0, 3.8) * (r / 5) ** 0.4
        bend = Vector((rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3), rr.uniform(0.1, 0.4)))
        glow = k % 5 == 0
        K.tube(rr.choice(('galaz3', 'galaz', 'galaz2')), [base, base + d * L * 0.55, base + d * L * (0.88 if glow else 1.0) + bend],
               [th * 0.8, th * 0.6, th * (0.34 if glow else 0.15)], 3)
        if glow:
            q = base + d * L * 0.88 + bend
            K.tube('zar', [q - d * 0.05, q + d * 0.45], [th * 0.42, 0.02], 3)
        elif k % 3 == 1:
            f0 = base + d * L * 0.5
            K.tube('galaz2', [f0, f0 + (d + Vector((-d.y, d.x, 0.7))).normalized() * L * 0.4], [th * 0.45, 0.02], 3)
    # ribs worked into the wall, standing over its edge
    for k in range(bones):
        a = 2 * math.pi * k / max(1, bones) + rr.uniform(-0.4, 0.4) + 0.9
        t = Vector((-math.sin(a), math.cos(a), 0))
        o = Vector((math.cos(a), math.sin(a), 0))
        p = Vector((x, y, z)) + o * r * 0.98
        K.tube('kosc', [p + Vector((0, 0, 0.3)), p + o * 0.5 + t * 0.5 + Vector((0, 0, wall * 0.9)),
                        p + t * 1.4 - o * 0.1 + Vector((0, 0, wall * 1.7)), p + t * 2.2 - o * 0.9 + Vector((0, 0, wall * 2.1))],
               [0.27, 0.26, 0.19, 0.04], 4, 'kosc2', 1)
    m = len(eggs)
    for k, kind in enumerate(eggs):
        a = 2 * math.pi * k / max(1, m) + 0.5
        d = 0.0 if m == 1 else r * (0.27 if m < 4 else 0.42)
        if m > 4 and k == m - 1:
            d = 0.0
        eh = rr.uniform(3.0, 3.5) * min(1.2, r / 5) * egg_s
        p = (x + d * math.cos(a), y + d * math.sin(a), z + 0.42)
        big = r > 7
        mid = K.egg(p, eh, seed * 11 + k, lie=0.25 if kind == 'hatched' else rr.uniform(0.45, 1.25), yaw=a + rr.uniform(1.0, 2.2),
                    kind=kind, seg=10 if big else 8, spots=34 if big else 10)
        if kind == 'hatching':
            LIGHTS.append((mid + Vector((0, 0, eh * 0.5)), 35.0, (1.0, 0.5, 0.15)))
    for k in range(loot):
        a = 3.9 + k * 1.3 + rr.uniform(-0.3, 0.3)
        p = (x + r * 0.72 * math.cos(a), y + r * 0.72 * math.sin(a), z + wall * 0.75)
        if (seed + k) % 2:
            round_shield(p, 1.1, (1.0, 0.0, a + math.pi / 2), ('tarcza_n', 'tarcza_z', 'tarcza_r')[k % 3], scorch=True)
        else:
            helmet((p[0], p[1], z + 0.9), 0.9, (0.6, 0.3, a))


# ---------------------------------------------------------------- the mesa and the ledge path
PCX, PCY = 0.0, 16.0
PA, PB = 22.0, 17.0          # top half-axes (superellipse p=4)
PTOP = 16.0
RAMP = [(40.0, -25.0, 0.0), (18.0, -18.5, 3.8), (-6.0, -16.0, 7.4), (-25.0, -12.0, 10.4), (-33.0, -2.0, 12.8),
        (-33.0, 9.0, 15.2), (-23.0, 14.0, PTOP)]
RAMP_W = 6.6


def sup(a, b, t, p=4.0):
    c, s = math.cos(t), math.sin(t)
    return (a * math.copysign(abs(c) ** (2 / p), c), b * math.copysign(abs(s) ** (2 / p), s))


def near_ramp(x, y, d, zmax=None):
    for (x0, y0, z0), (x1, y1, z1) in zip(RAMP, RAMP[1:]):
        vx, vy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((x - x0) * vx + (y - y0) * vy) / (vx * vx + vy * vy)))
        if math.hypot(x - x0 - vx * t, y - y0 - vy * t) < d:
            return True
    return False


def way(x, y):
    """the ramp's path under a point: distance to it, its height there, the side (+ towards the mesa), the way along"""
    best = None
    for (x0, y0, z0), (x1, y1, z1) in zip(RAMP, RAMP[1:]):
        vx, vy = x1 - x0, y1 - y0
        L = math.hypot(vx, vy)
        t = max(0.0, min(1.0, ((x - x0) * vx + (y - y0) * vy) / (L * L)))
        px, py = x0 + vx * t, y0 + vy * t
        d = math.hypot(x - px, y - py)
        if best is None or d < best[0]:
            nx, ny = -vy / L, vx / L
            side = 1 if nx * (PCX - (x0 + x1) / 2) + ny * (PCY - (y0 + y1) / 2) > 0 else -1
            best = (d, z0 + (z1 - z0) * t, math.copysign(1, (x - px) * nx + (y - py) * ny) * side, (vx / L, vy / L), (x - x0) * vx / L + (y - y0) * vy / L)
    return best


def inside_mesa(x, y, a=PA, b=PB):
    return (abs(x - PCX) / a) ** 4 + (abs(y - PCY) / b) ** 4 < 1


def around(a, b, step, off=0.0):
    """points an even `step` apart round the mesa's outline of half-axes a, b"""
    pts = [sup(a, b, 2 * math.pi * k / 720) for k in range(721)]
    ls = [0.0]
    for p, q in zip(pts, pts[1:]):
        ls.append(ls[-1] + math.dist(p, q))
    n = round(ls[-1] / step)
    out, k = [], 0
    for i in range(n):
        want = ls[-1] * (i + off) / n
        while ls[k + 1] < want:
            k += 1
        f = (want - ls[k]) / (ls[k + 1] - ls[k])
        out.append((PCX + pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f, PCY + pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f))
    return out


def plateau():
    """The central basalt mesa: a core closed all round by a tight row of hexagonal columns, stepped rows and stumps
    before it, the top of ash with the column ends showing through in patches, burnt and clawed round the nest."""
    global GROUP
    GROUP = 'plaskowyz'
    rr = random.Random(41)
    N = 22
    ring = lambda a, b, z: [(PCX + px, PCY + py, z) for px, py in (sup(a, b, 2 * math.pi * (i + 0.5) / N) for i in range(N))]
    K.loft('bazalt3', [ring(24.0, 19.0, -0.6), ring(22.6, 17.6, PTOP - 0.5)])
    K.loft('popiol2', [ring(22.6, 17.6, PTOP - 0.5), ring(21.4, 16.4, PTOP)], top='popiol2')
    rot = 0.25
    # the wall: columns side by side, no gap; their tops a broken rim, low at the ramp's arrival
    for x, y in around(23.4, 18.4, 3.55):
        d, z, side, _, _ = way(x, y)
        h = PTOP + rr.choice((-1.6, -0.7, -0.25, 0.1, 0.5, 1.0)) + rr.uniform(-0.15, 0.15)
        if d < 8.5 and z > 13.0:
            h = PTOP - rr.uniform(0.15, 0.3)
        r = rr.uniform(2.1, 2.35)
        stacked(x, y, 0.0, h, r, rot + rr.uniform(-0.05, 0.05), (0, 0), rr, rr.choice(('bazalt', 'bazalt2', 'bazalt3')),
                cap=rr.random() < 0.45, worn=0.25, hide=max(0.0, z - 3.0) if d < RAMP_W / 2 + 3.5 else 0.0)
    for (a, b, hmin, hmax, rc, step, keep) in ((27.0, 22.0, 0.40, 0.80, 2.15, 3.8, 0.92), (30.4, 25.4, 0.12, 0.36, 2.0, 4.0, 0.5)):
        for x, y in around(a, b, step, 0.5):
            if way(x, y)[0] < RAMP_W / 2 + 4.2 or rr.random() > keep:
                continue
            h = PTOP * rr.uniform(hmin, hmax)
            tilt = (rr.uniform(-0.4, 0.4), rr.uniform(-0.4, 0.4)) if rr.random() < 0.3 else (0.0, 0.0)
            stacked(x, y, 0.0, h, rc * rr.uniform(0.94, 1.05), rot + rr.uniform(-0.05, 0.05), (0, 0), rr,
                    rr.choice(('bazalt', 'bazalt2', 'bazalt3') if hmin > 0.3 else ('bazalt_r', 'bazalt', 'bazalt3')),
                    cap=rr.random() < 0.5 and tilt == (0.0, 0.0), tilt=tilt, worn=0.22)
    # the column ends showing through the ash
    s = 2.0 * 1.72
    for (cx, cy, nn) in ((-13.0, 3.5, 6), (11.0, 3.5, 6), (-15.5, 25.0, 5), (15.0, 17.0, 5)):
        cells = [(0, 0)]
        while len(cells) < nn:
            i, j = rr.choice(cells)
            di, dj = rr.choice(((1, 0), (-1, 0), (0, 1), (0, -1), (1, -1), (-1, 1)))
            if (i + di, j + dj) not in cells:
                cells.append((i + di, j + dj))
        for i, j in cells:
            px = cx + s * (i * math.cos(rot + math.pi / 6) + j * math.cos(rot + math.pi / 2))
            py = cy + s * (i * math.sin(rot + math.pi / 6) + j * math.sin(rot + math.pi / 2))
            if not inside_mesa(px, py, 20.5, 15.5):
                continue
            z = PTOP + rr.uniform(0.1, 0.4)
            K.loft(rr.choice(('bazalt2', 'bazalt')), [hexring(px, py, PTOP - 0.2, 1.95, rot), hexring(px, py, z, 1.72, rot)],
                   top=rr.choice(('bazalt2', 'bazalt')))
    # burnt ground and gouges where the mother lands, before her nest
    K.scorch((3.0, 9.5, PTOP), 4.4, 801, 'spalone', 'spalone2', 1.35, 0.5)
    K.claws((-5.5, 6.5, PTOP), 1.2, 6.0, 802, 'spalone2', 'popiol2', 4, 1.0)
    K.claws((9.5, 12.5, PTOP), 2.0, 5.0, 803, 'spalone2', 'popiol2', 3, 1.0)
    # ash blown against the back edge, fallen drums
    for k, (x, y) in enumerate(((-16, 30.0), (3, 31.0), (18, 28), (19.5, 9))):
        drift((x, y, PTOP - 0.1), 3.2, 1.9, 0.9, 700 + k)
    for k, (x, y, s_) in enumerate(((-19, 20, 1.5), (18.5, 21.5, 1.4), (7, 30.5, 1.4))):
        pole('bazalt', (x, y, PTOP + s_ * 0.72), (x + 3.2, y + 1.0, PTOP + s_ * 0.72), s_, 6, roll=0.52)


def ramp():
    """The way up: a causeway of broken basalt columns. Hexagonal column ends side by side in steps of 0.6 along the path
    (the collision is the smooth wedge through their middles), every joint open as a groove; the outer edge ragged, some
    columns broken off lower, some standing over the edge, all of them from the ground up; between the path and the mesa
    rubble columns closing the gap. Ash trodden into the middle, burnt-out torch posts."""
    global GROUP
    GROUP = 'rampa'
    rr = random.Random(55)
    W = RAMP_W / 2
    rot, rc = 0.25, 1.9
    s = rc * math.sqrt(3)
    a1 = Vector((math.cos(rot + math.pi / 6), math.sin(rot + math.pi / 6))) * s
    a2 = Vector((math.cos(rot + math.pi / 2), math.sin(rot + math.pi / 2))) * s
    cells = {}
    for i in range(-40, 41):
        for j in range(-40, 41):
            p = a1 * i + a2 * j
            d, z, side, _, _ = way(p.x, p.y)
            inner = side > 0
            if d > W + (6.5 if inner else 3.6) or z < 0.25 and d > W + 0.6:
                continue
            if inside_mesa(p.x, p.y, 23.0, 18.0) and d > W * 0.8:
                continue
            if d <= W + 0.35:
                if z < 0.32:
                    continue
                h, kind = max(0.6, round(z / 0.6) * 0.6) + rr.uniform(-0.05, 0.07), 'walk'
                if inside_mesa(p.x, p.y, 20.0, 15.0):
                    continue
                h = min(h, PTOP + 0.1)
            elif inner:
                h, kind = z + rr.choice((-0.5, -0.3, 0.2, 0.7)), 'fill'
                if z > 13.5:
                    h = min(h, PTOP - 0.1)
            elif d <= W + 2.0:
                if free(p.x, p.y, 0.6):
                    continue
                # the brink: broken lower, level or standing up as a kerb
                h, kind = z + rr.choice((-1.6, -0.9, -0.5, 0.35, 0.8, 1.25)), 'edge'
            else:
                if rr.random() < 0.6 or free(p.x, p.y, 0.8):
                    continue
                h, kind = z * rr.uniform(0.3, 0.72), 'edge'
            if h < 0.45:
                continue
            cells[(i, j)] = (p, h, kind, z)
    for (i, j), (p, h, kind, z) in cells.items():
        near = [cells[q][1] if q in cells else 0.0 for q in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1), (i + 1, j - 1), (i - 1, j + 1))]
        low = min(near)
        r = rc * rr.uniform(0.97, 1.03)
        ro = rot + rr.uniform(-0.04, 0.04)
        tilt = (rr.uniform(-0.035, 0.035), rr.uniform(-0.035, 0.035)) if kind == 'walk' else (rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2)) \
            if rr.random() < 0.5 else (0.0, 0.0)
        tone = rr.choice(('bazalt', 'bazalt2', 'bazalt3', 'bazalt') if h > 2.5 or kind == 'walk' else ('bazalt_r', 'bazalt', 'bazalt3'))
        top = rr.choice(('sciezka', 'sciezka', 'sciezka', 'popiol2', 'popiol2')) if kind == 'walk' else ('popiol2' if rr.random() < 0.12 else tone)
        foot = max(-0.6, low - 0.9) if low > 0.5 else -0.6
        if h - foot > 7 and kind == 'edge':
            stacked(p.x, p.y, 0.0, h, r, ro, (0, 0), rr, tone, tilt=tilt, top=top, worn=0.25, hide=max(0.0, foot))
            continue
        rings = [hexring(p.x, p.y, foot, r, ro), hexring(p.x, p.y, h - 0.24, r * 0.985, ro, tilt), hexring(p.x, p.y, h, r * 0.87, ro, tilt)]
        if kind != 'edge' or h < 1.6:
            rings = [rings[0], hexring(p.x, p.y, h, r * 0.9, ro, tilt)]
        K.loft(tone, rings, top=top)
    # loose blocks and drums at the foot of the causeway
    for k, (x, y, a, r) in enumerate(((31.0, -29.5, 0.4, 1.1), (4.5, -23.8, 2.6, 1.3), (-15.5, -22.0, 0.2, 1.4), (-31.5, -15.5, 1.1, 1.5),
                                      (-40.8, -5.0, 1.7, 1.4), (45.6, -23.0, 1.2, 1.0))):
        L = 2.2 + r
        d = Vector((math.cos(a), math.sin(a), 0)) * L
        pole(('bazalt', 'bazalt_r', 'bazalt3')[k % 3], Vector((x, y, r * 0.72)) - d / 2, Vector((x, y, r * 0.8)) + d / 2, r, 6, roll=0.52)
    # burnt-out torch posts, each wedged in a kerb column of the outer edge
    for i, t in ((0, 0.75), (2, 0.35), (4, 0.4)):
        a, b = Vector(RAMP[i]), Vector(RAMP[i + 1])
        q = a.lerp(b, t)
        best = min((c for c in cells.values() if c[2] == 'edge' and c[1] > c[3] - 0.7), key=lambda c: (c[0] - Vector((q.x, q.y))).length)
        torch_post((best[0].x, best[0].y, best[1]), 300 + i)
    p = Vector(RAMP[2]).lerp(Vector(RAMP[3]), 0.35)
    round_shield((p.x, p.y + 0.6, p.z + 0.42), 1.1, (0.12, 0.05, 0.4), 'tarcza_z', scorch=True)


def torch_post(c, seed):
    """A burnt-out torch post: a charred stake with a blackened head and a rag tied round it."""
    rr = random.Random(seed)
    x, y, z = c
    h = rr.uniform(3.4, 4.2)
    pole('drewno', (x, y, z - 0.4), (x + 0.15, y, z + h), 0.16, 4, 0.12)
    cyl('wegiel', (x + 0.15, y, z + h - 0.6), 0.3, 0.9, 5, 0.36)
    rag((x + 0.1, y, z + h - 0.9), rr.uniform(0, 6), 0.45, 1.3, 'plotno_s', seed, tilt=0.05)


# ---------------------------------------------------------------- smoke vents
def vent(name, c, s, seed):
    """A fumarole: a low cone of slag with a sulphur crust, glowing in the throat; smoke rises from it."""
    global GROUP
    GROUP = name
    rr = random.Random(seed)
    x, y, z = c
    pts = []
    for k in range(9):
        a = 2 * math.pi * k / 9
        pts.append((x + 2.6 * s * math.cos(a) * rr.uniform(0.9, 1.1), y + 2.6 * s * math.sin(a) * rr.uniform(0.9, 1.1), z - 0.3))
        pts.append((x + 1.0 * s * math.cos(a + 0.3), y + 1.0 * s * math.sin(a + 0.3), z + 1.5 * s * rr.uniform(0.85, 1.1)))
    hull('bazalt3', pts)
    hull('lawa', [(x + 0.75 * s * math.cos(a), y + 0.75 * s * math.sin(a), z + 1.45 * s + dz)
                  for a in [2 * math.pi * k / 7 for k in range(7)] for dz in (0.0, 0.08)])
    for k in range(4):
        a = rr.uniform(0, 6.28)
        rock('siarka', (x + 1.3 * s * math.cos(a), y + 1.3 * s * math.sin(a), z + 1.05 * s), (0.7 * s, 0.45 * s, 0.35 * s),
             seed * 3 + k, 8)
    SMOKE.append(((x, y, z + 1.5 * s), seed, 0.9 * s, 'c_smoke2'))
    LIGHTS.append((Vector((x, y, z + 2.2 * s)), 60.0 * s, (1.0, 0.45, 0.12)))


# ---------------------------------------------------------------- the burnt adventurers' camp
def tent(c, yaw, L, W, H, burnt, seed):
    """An A-frame tent, collapsed at the back: poles, a ridge pole dropping to the ground, canvas sides with a burnt,
    jagged hem (one side mostly burnt away when burnt=True)."""
    rr = random.Random(seed)
    R = Euler((0, 0, yaw)).to_matrix()
    C = Vector((c[0], c[1], 0.0))
    P = lambda u, v, w: C + R @ Vector((u, v, w))
    front = P(0, -L / 2, H)
    back = P(0, L / 2, H * 0.35)
    for v, hh in ((-L / 2, H), (L / 2, H * 0.35)):
        for su in (-1, 1):
            pole('wegiel' if burnt else 'drewno', P(su * W / 2, v, 0.0), P(0, v, hh + 0.25), 0.13, 4)
    pole('wegiel', front + R @ Vector((0, -0.4, 0.1)), back + R @ Vector((0, 0.6, -0.2)), 0.12, 4)
    for su in (-1, 1):
        if burnt and su == 1:
            # only a scrap of canvas hangs from the ridge
            ex, ez = back - front, P(su * W / 2, -L / 2, 0.0) - front
            M = frame(front, ex, ez)
            prism('plotno_s', [(0.0, 0.0), (L * 0.45, 0.0), (L * 0.4, H * 0.5), (L * 0.22, H * 0.3), (0.05, H * 0.6)],
                  0.06, M)
            continue
        ex = back - front
        ez = P(su * W / 2, -L / 2, 0.0) - front
        M = frame(front, ex, ez)
        sl = ez.length
        Lr = ex.length
        out = [(0.0, 0.0), (Lr, 0.0)]
        n = 6
        for k in range(n, -1, -1):
            u = Lr * k / n
            depth = sl * (1 - 0.65 * u / Lr) * (rr.uniform(0.45, 0.8) if burnt or k % 2 else rr.uniform(0.85, 1.0))
            out.append((u, depth))
        prism('plotno' if not burnt else 'plotno_s', out, 0.07, M)
        # the burnt hem: a dark band along the lower edge
        hem = [(p[0], p[1] - 0.35) for p in out[2:]]
        prism('plotno_s', [(p[0], p[1]) for p in out[2:]][::-1] + hem, 0.09, M)
    # scorch on the ground
    hull('wegiel', [(C.x + (W * 0.9 + 1.0) * math.cos(a) * rr.uniform(0.8, 1.1), C.y + (L * 0.6 + 1.0) * math.sin(a), zz)
                    for a in [2 * math.pi * k / 9 for k in range(9)] for zz in (0.01, 0.05)])


def camp():
    global GROUP
    GROUP = 'oboz'
    rr = random.Random(91)
    cx, cy = -30.0, -33.0
    tent((cx - 2.0, cy + 4.0), 0.35, 6.5, 4.8, 3.6, False, 1)
    tent((cx + 6.5, cy + 6.5), -0.25, 6.0, 4.4, 3.3, True, 2)
    # the dead campfire: stone ring, charred logs, ash
    fx, fy = cx + 3.5, cy - 1.5
    for k in range(8):
        a = 2 * math.pi * k / 8
        rock('bazalt2', (fx + 1.7 * math.cos(a), fy + 1.7 * math.sin(a), 0.25), (0.55, 0.45, 0.4), 1200 + k, 7)
    hull('popiol', [(fx + 1.3 * math.cos(a), fy + 1.3 * math.sin(a), 0.0) for a in [k * 0.9 for k in range(7)]]
         + [(fx, fy, 0.35)])
    for k in range(3):
        a = k * 1.05 + 0.3
        beam('wegiel', (fx - 1.1 * math.cos(a), fy - 1.1 * math.sin(a), 0.35), (fx + 1.1 * math.cos(a), fy + 1.1 * math.sin(a), 0.5), 0.32)
    # bedrolls, a pack, a broken chest with spilled coins
    for k, (x, y, a) in enumerate(((cx - 4.5, cy - 2.0, 0.4), (cx + 9.0, cy + 0.5, -0.9))):
        pole('koc', (x, y, 0.38), (x + 2.6 * math.cos(a), y + 2.6 * math.sin(a), 0.38), 0.4, 6)
    box('skora', (cx + 0.5, cy - 4.5, 0.6), (1.1, 0.7, 1.3), (0.2, 0, 0.5))
    pole('koc', (cx + 0.0, cy - 4.7, 1.35), (cx + 1.1, cy - 4.2, 1.35), 0.3, 6)
    chx, chy = cx + 3.0, cy - 11.0
    box('drewno', (chx, chy, 0.55), (2.0, 1.2, 1.1), (0, 0, 0.3))
    box('drewno', (chx - 0.3, chy + 0.9, 1.3), (2.0, 0.15, 1.1), (1.2, 0, 0.3))
    for su in (-0.7, 0.7):
        box('metal', (chx + su * math.cos(0.3), chy + su * math.sin(0.3), 0.55), (0.14, 1.26, 1.14), (0, 0, 0.3))
    for k in range(5):
        a = rr.uniform(-1.2, 0.6)
        d = rr.uniform(1.0, 2.6)
        cyl('zloto', (chx + d * math.cos(a), chy + d * math.sin(a) - 0.6, 0.02), 0.25, 0.07, 6,
            rot=(rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), 0))
    # scattered shields (no blood): round, kite, one leaning on a rock, one face-down
    round_shield((cx - 6.0, cy + 9.0, 0.25), 1.3, (0.15, -0.1, 0.4), 'tarcza_n', scorch=True)
    round_shield((cx + 14.0, cy + 3.0, 0.25), 1.2, (-0.1, 0.12, 0.0), 'tarcza_r')
    kite_shield((cx + 4.0, cy - 7.0, 0.2), 1.1, (-1.45, 0.0, 0.9), 'tarcza_z')
    kite_shield((cx - 8.5, cy + 2.0, 1.4), 1.1, (-0.35, 0.0, 1.8), 'tarcza_n')
    rock('bazalt', (cx - 9.6, cy + 2.6, 0.6), (1.4, 1.1, 1.2), 1250, 9)
    round_shield((cx + 1.5, cy + 12.5, 0.25), 1.25, (0.1, 0.0, 2.0), 'tarcza_b', scorch=True)
    # a sword stuck in the ash, a broken spear, a helmet, a lantern post knocked askew
    # (lying: a sword stuck upright by its point reads as a cross)
    sx, sy = cx + 5.5, cy - 4.5
    beam('stal', (sx, sy, 0.16), (sx + 2.3, sy + 1.2, 0.2), 0.08, 0.3)
    beam('metal', (sx - 0.24, sy + 0.46, 0.2), (sx + 0.24, sy - 0.46, 0.2), 0.16)
    beam('skora', (sx, sy, 0.18), (sx - 0.75, sy - 0.4, 0.2), 0.16)
    pole('drewno', (cx - 3.0, cy - 7.0, 0.15), (cx + 0.6, cy - 8.2, 0.15), 0.09, 4)
    pole('drewno', (cx + 1.2, cy - 8.5, 0.15), (cx + 3.4, cy - 9.2, 0.25), 0.09, 4)
    pole('stal', (cx + 3.4, cy - 9.2, 0.25), (cx + 4.2, cy - 9.45, 0.28), 0.18, 4, 0.0)
    helmet((cx - 1.0, cy + 10.0, 0.3), 0.85, (1.4, 0.0, 0.8))
    pole('drewno', (cx - 6.0, cy - 5.5, 0.0), (cx - 6.9, cy - 5.0, 3.8), 0.14, 4)
    box('metal', (cx - 6.6, cy - 5.6, 3.25), (0.55, 0.55, 0.7), (0.2, -0.25, 0))
    # scales and claw marks: the wyverns came down here
    for k in range(7):
        a = rr.uniform(0, 6.28)
        d = rr.uniform(3, 11)
        scale_((cx - 1 + d * math.cos(a), cy + 1 + d * math.sin(a), 0.03), rr.uniform(0, 6.28), rr.uniform(0.9, 1.4))
    K.claws((cx + 9.5, cy + 1.6, 0.0), -0.9, 6.5, 811, 'spalone2', 'popiol2', 4, 1.0)


def stumps(items, seed):
    """A group of broken columns standing side by side on the ground: (x, y, height) each, clawed and scorched"""
    rr = random.Random(seed)
    for k, (x, y, h) in enumerate(items):
        tilt = (rr.uniform(-0.45, 0.45), rr.uniform(-0.45, 0.45)) if k % 3 else (0.0, 0.0)
        stacked(x, y, 0.0, h, rr.uniform(1.8, 2.1), 0.25 + rr.uniform(-0.06, 0.06), (rr.uniform(-0.3, 0.3), rr.uniform(-0.3, 0.3)), rr,
                ('bazalt', 'bazalt3', 'bazalt2', 'bazalt_r')[k % 4], cap=tilt == (0.0, 0.0), tilt=tilt, worn=0.25)


def base_props():
    global GROUP
    GROUP = 'kosci'
    # the Elite's place (-4, -40.8, r 18.4) and the plaza (29, -40.5, r 14) stay free; the things stand on their rims
    K.ribs((-12.5, -64.4, 0.0), 0.22, 13.0, 6.4, 61, pairs=7, broken=(2,))
    K.drake_skull((-0.4, -63.2, 0.0), 2.2, 1.75)
    K.ribs((41.5, -63.0, 0.0), 1.95, 12.0, 7.4, 62, pairs=6, broken=(1,))
    K.drake_skull((42.2, -53.6, 0.0), -0.9, 1.35)
    bone_pile((-42.0, -20.0, 0.0), 4, 65)
    GROUP = 'rekwizyty'
    rr = random.Random(77)
    s = 3.35
    stumps([(-29.5, -51.0, 5.2), (-29.5 + s * 0.97, -51.0 - s * 0.6, 3.4), (-29.5 + s * 0.05, -51.0 - s * 1.05, 6.8), (-33.2, -52.6, 2.4),
            (-25.6, -55.9, 1.5)], 821)
    stumps([(54.0, -57.5, 17.5), (54.0 + s * 0.97, -57.5 - s * 0.6, 12.5), (54.0 + s * 0.05, -57.5 - s * 1.05, 14.5),
            (54.0 + s * 0.92, -57.5 + s * 0.45, 9.5), (54.0 - s * 0.05, -57.5 + s * 1.02, 6.8), (54.0 - s * 0.95, -57.5 + s * 0.55, 3.6),
            (54.0 - s * 0.92, -57.5 - s * 0.5, 8.6), (54.0 - s * 0.9, -57.5 - s * 1.5, 3.0), (54.0 - s * 1.9, -57.5, 1.8)], 822)
    pole('bazalt_r', (-24.0, -58.5, 0.9), (-21.6, -55.8, 1.0), 1.25, 6, roll=0.52)
    # burnt ground and gouges of the fight, flat under the feet
    for k in range(16):
        cx, cy, q = ((-9.0, -46.0, 5.0), (9.5, -36.5, 3.6), (33.0, -44.0, 4.4), (-2.5, -55.5, 3.6))[k % 4]
        a, d = rr.uniform(0, 6.28), q * rr.uniform(0.35, 1.15)
        w = rr.uniform(0.3, 0.6)
        rock(rr.choice(('bazalt3', 'rysa', 'bazalt_r')), (cx + d * math.cos(a), cy + d * math.sin(a), w * 0.3), (w * 1.2, w, w * 0.8), 860 + k, 7)
    K.scorch((-9.0, -46.0, 0.0), 5.4, 831, 'spalone', 'spalone2', 1.5, 0.3)
    K.scorch((9.5, -36.5, 0.0), 3.6, 832, 'spalone', None, 1.4, -0.5)
    K.scorch((33.0, -44.0, 0.0), 4.2, 833, 'spalone', 'spalone2', 1.3, 1.1)
    K.scorch((-2.5, -55.5, 0.0), 3.4, 834, 'spalone', None, 1.5, 0.1)
    for k, (x, y, a, L, n) in enumerate(((3.0, -45.5, 0.55, 8.0, 4), (-14.0, -36.0, -0.5, 6.5, 3), (24.0, -36.5, 2.3, 7.0, 4),
                                         (36.5, -36.5, 0.9, 5.5, 3), (-3.5, -51.5, 0.1, 6.0, 3))):
        K.claws((x, y, 0.0), a, L, 840 + k, 'spalone2', 'popiol2', n, 1.05)
    # shed scales over the base and the mesa (they fall when the wyverns dive)
    for k in range(22):
        if k < 15:
            x, y, z = rr.uniform(-38, 40), rr.uniform(-52, -27), 0.03
        else:
            t = rr.uniform(0, 6.28)
            px, py = sup(18, 13, t)
            x, y, z = px * rr.uniform(0, 1), PCY + py * rr.uniform(0, 1), PTOP + 0.03
        scale_((x, y, z), rr.uniform(0, 6.28), rr.uniform(0.9, 1.5))
    # ash drifts along the edges of the base (the middle stays open)
    for k, (x, y, a) in enumerate(((-44, -50, 0.3), (-62, -26, 1.2), (64, -26, 1.8), (-36, -56, 0.5))):
        drift((x, y, 0.0), rr.uniform(4, 6), rr.uniform(2.2, 3.0), rr.uniform(0.8, 1.2), 1400 + k, a, 'popiol2')
    # a few long glowing cracks across the open base (they lead the eye to the ramp)
    crack((-12.0, -40.0), 0.25, 14, 1501, 0.5)
    crack((14.0, -48.0), 1.9, 12, 1502, 0.45)
    LIGHTS.append((Vector((-6.0, -38.0, 1.0)), 160.0, (1.0, 0.4, 0.1)))


# ---------------------------------------------------------------- the whole layout
def layout():
    plateau()
    ramp()
    camp()
    base_props()
    vent('komin_1', (12.5, -26.6, 0.0), 0.9, 1601)
    vent('komin_2', (47.5, -45.4, 0.0), 1.0, 1602)
    vent('komin_3', (-44.0, -4.0, 0.0), 1.1, 1603)
    vent('komin_4', (-13.0, 28.0, PTOP), 0.8, 1604)
    vent('komin_5', (46.0, 24.0, 0.0), 0.9, 1605)
    # crags: (name, x, y, H, R, seed, kwargs)
    t1 = crag('turnia_1', 2.0, 53.0, 50.0, 13.0, 1, lean=(0.0, -3.5), flat=4.6, rc=2.5, asp=0.8)   # the tallest, behind the mesa
    t2 = crag('turnia_2', -39.0, 43.0, 40.0, 11.0, 2, lean=(3.0, -1.0), flat=4.4, rc=2.4)
    t3 = crag('turnia_3', 42.0, 43.0, 44.0, 11.5, 3, lean=(-3.0, -1.5), flat=4.4, rc=2.4)
    t4 = crag('turnia_4', -55.0, 2.0, 32.0, 9.5, 4, lean=(2.5, 0.0), flat=4.0, asp=0.75, rc=2.3)
    t5 = crag('turnia_5', 55.0, 8.0, 36.0, 10.0, 5, lean=(-2.5, 0.0), flat=4.0, asp=0.8, rc=2.3)
    t6 = crag('turnia_6', -52.0, -39.0, 26.0, 8.0, 6, lean=(2.0, 2.0), flat=3.8, rc=2.2)
    t7 = crag('turnia_7', 54.0, -39.0, 30.0, 8.5, 7, lean=(-2.0, 2.0), flat=3.9, rc=2.2)
    crag('turnia_8', -19.0, 55.5, 30.0, 8.0, 8, flat=0.0, rc=2.1, lean=(1.0, -1.5))
    crag('turnia_9', 23.0, 58.0, 34.0, 8.0, 9, flat=0.0, rc=2.1, lean=(-1.0, -1.5))
    t10 = crag('turnia_10', 15.0, 27.0, 18.0, 5.0, 10, z0=PTOP - 0.4, flat=2.6, rc=1.9)            # on the mesa
    crag('turnia_11', -61.0, -18.0, 14.0, 4.6, 11, rc=1.8, cracks=2)
    crag('turnia_12', 63.0, -18.0, 16.0, 4.8, 12, rc=1.8, cracks=2)
    crag('turnia_13', -46.0, 22.0, 20.0, 5.2, 13, rc=1.9, cracks=2)
    # ledges with nests
    l1 = ledge('polka_1', (32.0, 38.0, 24.0), math.radians(215), 6.5, 4.5, 21)
    l2 = ledge('polka_2', (-30.5, 37.0, 20.0), math.radians(145), 6.0, 4.0, 22)
    l3 = ledge('polka_3', (49.5, 4.0, 19.0), math.radians(95), 5.5, 3.6, 23)
    # nests: the brood nest on the mesa, crag tops, ledges
    nest('gniazdo_legowe', (-4.0, 22.0, PTOP), 8.0, 101, eggs=('whole', 'hatching', 'whole', 'hatched', 'whole'),
         bones=5, loot=2, under=0.2, egg_s=1.35, strands=6)
    nest('gniazdo_turnia_1', t1 - Vector((0, 0, 0.6)), 6.0, 102, eggs=('whole',), bones=3, loot=1)
    nest('gniazdo_turnia_2', t2 - Vector((0, 0, 0.6)), 5.2, 103, eggs=('whole',), bones=2)
    nest('gniazdo_turnia_3', t3 - Vector((0, 0, 0.6)), 5.4, 104, eggs=('hatching',), bones=3, loot=1)
    nest('gniazdo_turnia_4', t4 - Vector((0, 0, 0.6)), 4.4, 105, bones=2, loot=1)
    nest('gniazdo_turnia_5', t5 - Vector((0, 0, 0.6)), 4.8, 106, eggs=('hatched',), bones=2)
    nest('gniazdo_turnia_7', t7 - Vector((0, 0, 0.6)), 4.4, 107, eggs=('whole',), bones=2)
    nest('gniazdo_turnia_10', t10 - Vector((0, 0, 0.6)), 4.0, 108, bones=2, loot=1)
    nest('gniazdo_polka_1', l1, 3.2, 109, eggs=('whole',), bones=1, under=0.4, strands=3)
    nest('gniazdo_polka_3', l3, 3.0, 110, bones=1, loot=1, under=0.4, strands=3)
    nest('gniazdo_turnia_6', t6 - Vector((0, 0, 0.6)), 3.6, 111, bones=1, strands=3)
    return dict(t1=t1, t2=t2, t3=t3, t4=t4, t5=t5, t6=t6, t7=t7, t10=t10, l1=l1, l2=l2, l3=l3)


# ---------------------------------------------------------------- render-only context
def wyvern(c, yaw, pitch, span, seed, flap=0.3, bank=0.0):
    """A wyvern silhouette (render only): body, long neck and horned head, bat wings with finger spars and scalloped
    membrane, long tail with a spade tip."""
    M = mtx(c, (pitch, bank, yaw))
    P = lambda x, y, z: M @ Vector((x, y, z))
    s = span / 12.0
    hull('c_wyv', [P(dx * s, dy * s, dz * s) for dx in (-0.6, 0.6) for dy in (-1.4, 1.2) for dz in (-0.5, 0.5)]
         + [P(0, 1.8 * s, 0.1 * s), P(0, -2.0 * s, 0.0)])
    tube('c_wyv', [P(0, 1.2 * s, 0.2 * s), P(0, 2.4 * s, 0.6 * s), P(0, 3.4 * s, 0.7 * s)], [0.42 * s, 0.32 * s, 0.26 * s], 5, cap=False)
    hull('c_wyv2', [P(dx * s, 3.3 * s + dy * s, 0.6 * s + dz * s) for dx in (-0.3, 0.3) for dy in (0.0, 1.1) for dz in (-0.25, 0.3)]
         + [P(0, 4.6 * s, 0.45 * s)])
    for sx in (-1, 1):
        pole('c_wyv2', P(sx * 0.2 * s, 3.4 * s, 0.85 * s), P(sx * 0.5 * s, 2.6 * s, 1.4 * s), 0.08 * s, 3, 0.0)
    tube('c_wyv', [P(0, -1.9 * s, 0.0), P(0, -3.4 * s, -0.2 * s), P(0, -5.0 * s, 0.2 * s), P(0, -6.4 * s, 0.6 * s)],
         [0.4 * s, 0.26 * s, 0.16 * s, 0.08 * s], 5, cap=False)
    hull('c_wyv2', [P(0, -6.3 * s, 0.6 * s), P(0.6 * s, -6.9 * s, 0.6 * s), P(-0.6 * s, -6.9 * s, 0.6 * s),
                    P(0, -7.8 * s, 0.6 * s), P(0, -6.9 * s, 0.75 * s)])
    for side in (-1, 1):
        def wz(wx):
            return (min(wx, 2.6) * flap - max(0.0, wx - 2.6) * 0.3) * s
        edge = [(0.4, 1.0), (2.6, 1.5), (4.0, 1.3), (6.0, 0.4)]
        trail = [(5.0, -0.8), (4.9, -1.6), (3.8, -0.9), (3.4, -2.0), (2.6, -1.0), (1.8, -1.9), (1.0, -1.2), (0.4, -1.0)]
        out = edge + trail
        b = bm('c_wyv2')
        f1 = [b.verts.new(P(side * wx * s, wy * s, wz(wx))) for wx, wy in out]
        f2 = [b.verts.new(P(side * wx * s, wy * s, wz(wx) - 0.06)) for wx, wy in out]
        b.faces.new(f1 if side > 0 else list(reversed(f1)))
        b.faces.new(list(reversed(f2)) if side > 0 else f2)
        for fx, fy in ((4.9, -1.6), (3.4, -2.0), (1.8, -1.9), (6.0, 0.4)):
            pole('c_wyv', P(side * 2.6 * s, 1.5 * s, wz(2.6) + 0.05), P(side * fx * s, fy * s, wz(fx) + 0.05), 0.1 * s, 3, 0.04 * s)
        pole('c_wyv', P(side * 0.4 * s, 1.0 * s, 0.2 * s), P(side * 2.6 * s, 1.5 * s, wz(2.6) + 0.05), 0.16 * s, 3, 0.1 * s)


def figure(fx, fy, z0, yaw=0.0):
    R = Euler((0, 0, yaw)).to_matrix()
    C = Vector((fx, fy, z0))

    def bx(m, x0, x1, y0, y1, z_0, z_1):
        hull(m, [C + R @ Vector((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z_0, z_1)])
    bx('c_man', -0.55, -0.05, -0.3, 0.3, 0, 2.2)
    bx('c_man', 0.05, 0.55, -0.3, 0.3, 0, 2.2)
    bx('c_man2', -0.65, 0.65, -0.38, 0.38, 2.2, 4.0)
    bx('c_man2', -1.0, -0.68, -0.3, 0.3, 2.0, 3.9)
    bx('c_man2', 0.68, 1.0, -0.3, 0.3, 2.0, 3.9)
    bx('c_man', -0.4, 0.4, -0.4, 0.4, 4.0, 5.0)


def smoke_puffs():
    for c, seed, s, kind in SMOKE:
        rr = random.Random(seed + 900)
        p = Vector(c)
        for k in range(7):
            p = p + Vector((0.6 * k + rr.uniform(-0.3, 0.3), 0.3 * k + rr.uniform(-0.3, 0.3), 1.8 + 0.25 * k)) * s
            r_ = (1.0 + 0.45 * k) * s
            for j in range(2 if k > 1 else 1):
                q = p + Vector((rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6), rr.uniform(-0.3, 0.3))) * r_
                rock(kind, tuple(q), (r_ * rr.uniform(0.8, 1.1), r_ * rr.uniform(0.8, 1.1), r_ * 0.8), seed * 31 + k * 7 + j, 40)


def context_scene():
    global GROUP
    GROUP = 'ctx'
    rr = random.Random(7)
    boxr('c_ash', -1200, 1200, -1200, 1200, -1.0, -0.02)
    # the road (pale trodden ash) from -Y to the ramp foot
    pts = [(10, -420), (16, -160), (24, -90), (32, -55), (38, -32), (41, -27)]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d = Vector((x1 - x0, y1 - y0, 0)).normalized()
        sd = Vector((-d.y, d.x, 0)) * 3.8
        hull('c_road', [Vector((x0, y0, z)) + sd * s for s in (-1, 1) for z in (-0.02, 0.01)]
             + [Vector((x1, y1, z)) + sd * s for s in (-1, 1) for z in (-0.02, 0.01)])
    for k in range(110):
        x = rr.uniform(-200, 200)
        y = rr.uniform(-240, 200)
        if abs(x) < 72 and -58 < y < 70:
            continue
        p = Vector((x, y, 0.0))
        for j in range(rr.randint(2, 4)):
            a = rr.uniform(0, 6.28)
            q = p + Vector((math.cos(a), math.sin(a), 0)) * rr.uniform(3, 9)
            beam('c_lava' if k % 4 == 0 else 'c_crack', p, q, 0.06, rr.uniform(0.18, 0.35))
            p = q
    for k in range(50):
        x = rr.uniform(-200, 200)
        y = rr.uniform(-240, 200)
        if (abs(x) < 76 and -62 < y < 74) or abs(x - 25) < 14 and y < -40:
            continue
        if k % 2:
            h = rr.uniform(6, 13)
            base = Vector((x, y, -0.3))
            top = base + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), h))
            beam('c_dead', base, top, 0.8, 0.8)
            for j in range(rr.randint(2, 3)):
                p = base.lerp(top, rr.uniform(0.45, 0.85))
                a = rr.uniform(0, 6.28)
                beam('c_dead', p, p + Vector((math.cos(a) * 3, math.sin(a) * 3, rr.uniform(1.5, 3))), 0.35)
        else:
            s = rr.uniform(1.5, 5.0)
            rock('c_rock', (x, y, s * 0.2), (s * 1.3, s, s * 0.9), 4000 + k, 10)
    for k in range(50):
        x = rr.uniform(-160, 160)
        y = rr.uniform(-220, 140)
        r_ = rr.uniform(3, 7)
        if abs(x) < 70 and -56 < y < 70:
            continue
        rock('c_ashhi' if k % 2 else 'c_ash2', (x, y, -0.25), (r_ * 1.6, r_, 0.45), 5000 + k, 14)
    # far ridges and the volcano behind (+Y), more ridges behind the camera
    for k in range(10):
        x = -700 + k * 150 + rr.uniform(-30, 30)
        rock('c_far' if k % 2 else 'c_far2', (x * 2.0, 1500 + rr.uniform(-100, 100), 0), (rr.uniform(260, 360), 180, rr.uniform(140, 300)), 2100 + k, 16, flat=0.05)
    for k in range(6):
        x = -600 + k * 240
        rock('c_far2', (x, -900, 0), (rr.uniform(150, 200), 90, rr.uniform(60, 110)), 2200 + k, 16, flat=0.05)
    vx, vy, k_ = -500.0, 1400.0, 1.9
    pts = []
    for i in range(18):
        a = 2 * math.pi * i / 18
        pts.append((vx + k_ * 260 * math.cos(a) * rr.uniform(0.9, 1.1), vy + k_ * 200 * math.sin(a), -5))
        pts.append((vx + k_ * 120 * math.cos(a) * rr.uniform(0.8, 1.1), vy + k_ * 95 * math.sin(a), k_ * rr.uniform(70, 110)))
        pts.append((vx + k_ * 44 * math.cos(a), vy + k_ * 36 * math.sin(a), k_ * rr.uniform(165, 185)))
    hull('c_volc', pts)
    cyl('c_lava', (vx, vy, k_ * 168), k_ * 34, 3, 12, k_ * 34)
    SMOKE.append(((vx, vy, k_ * 175), 77, 30.0, 'c_smoke'))
    smoke_puffs()
    # wyverns circling the crags, one diving at the mesa, one perched shape on the ramp side
    for k, (c, yaw, pitch, span, bank) in enumerate((((-12.0, 44.0, 62.0), 0.9, 0.1, 13.0, 0.3),
                                                      ((30.0, 26.0, 54.0), 2.5, -0.1, 12.0, -0.4),
                                                      ((-34.0, 14.0, 48.0), -0.7, 0.15, 11.0, 0.5),
                                                      ((2.0, 6.0, 34.0), 2.8, -0.55, 12.0, 0.1),
                                                      ((48.0, -18.0, 40.0), 1.9, 0.0, 10.0, -0.3),
                                                      ((-20.0, -22.0, 22.0), 2.4, -0.45, 12.0, 0.2))):
        wyvern(c, yaw, pitch, span, 4000 + k, flap=0.28 if k % 2 else -0.08, bank=bank)
    figure(37.5, -27.5, 0.0, 0.4)
    figure(-7.0, 12.0, PTOP, 0.5)
    figure(-4.0, -38.0, 0.0, -0.2)


# ---------------------------------------------------------------- materials, objects, export, render
def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    c = lin(ALLPAL[name])
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = ROUGH.get(name, 0.88)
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
                nf.smooth = mname in SMOOTH
            except ValueError:
                pass
        b.free()
    xs = [v.co.x for v in out.verts]
    ys = [v.co.y for v in out.verts]
    zs = [v.co.z for v in out.verts]
    org = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, max(0.0, min(zs)))) if g != 'ctx' else Vector()
    bmesh.ops.translate(out, verts=out.verts, vec=-org)
    name = ('wywerny_' if g != 'ctx' else 'ctx_') + g
    me = bpy.data.meshes.new(name)
    out.to_mesh(me)
    out.free()
    for mname in mats:
        me.materials.append(material(mname))
    ob = bpy.data.objects.new(name, me)
    ob.location = org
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
    ramp_ = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp_.inputs[0])
    nt.links.new(ramp_.outputs[0], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs[0])
    cr = ramp_.color_ramp
    stops = [(0.0, '#D8805A'), (0.05, '#B07A84'), (0.16, '#5A5C8C'), (0.4, '#2E3462'), (1.0, '#161A36')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        e = cr.elements.new(pos)
        e.color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = 1.5


def tweak_materials():
    # render only: lava glows from inside (AgX turns lit orange white otherwise)
    for nm, st in (('lawa', 3.4), ('zar', 3.0), ('c_lava', 2.6)):
        fm = bpy.data.materials.get(nm)
        if not fm:
            continue
        pn = fm.node_tree.nodes.get('Principled BSDF')
        pn.inputs['Base Color'].default_value = (0.05, 0.01, 0.0, 1)
        pn.inputs['Emission Color'].default_value = (*lin(ALLPAL[nm]), 1)
        pn.inputs['Emission Strength'].default_value = st
    for nm, a in (('c_smoke2', 0.45), ('c_smoke', 0.5)):
        mm = bpy.data.materials.get(nm)
        if not mm:
            continue
        nt = mm.node_tree
        pb = nt.nodes.get('Principled BSDF')
        tr = nt.nodes.new('ShaderNodeBsdfTransparent')
        mix = nt.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = a
        nt.links.new(pb.outputs[0], mix.inputs[1])
        nt.links.new(tr.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], nt.nodes.get('Material Output').inputs['Surface'])


def render_all():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = int(arg('--threads', '1'))
    sc.render.resolution_percentage = int(arg('--pct', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exp', '0.4'))
    setup_world()
    tweak_materials()
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
    sun.data.energy = 2.4
    sun.data.color = (1.0, 0.62, 0.42)
    sun.data.angle = 0.05
    sun.rotation_euler = Euler((math.radians(68), 0, math.radians(-40)), 'XYZ')
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'SUN'))
    fill.data.energy = 1.2
    fill.data.color = (0.55, 0.62, 1.0)
    fill.rotation_euler = Euler((math.radians(42), 0, math.radians(150)), 'XYZ')
    sc.collection.objects.link(fill)
    for i, (p, wgt, col) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pt%d' % i, 'POINT')
        L.energy = wgt
        L.color = col
        L.shadow_soft_size = 0.8
        o = bpy.data.objects.new('pt%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = [
        ((14.0, -128.0, 20.0), (2.0, 10.0, 19.0), 24, 'PERSP'),            # (1) approach along the road
        ((104.0, -104.0, 88.0), (0.0, 4.0, 12.0), 27, 'PERSP'),            # (2) 3/4 game camera from above
        ((5.0, 2.0, PTOP + 4.8), (-6.0, 30.0, PTOP + 8.5), 18, 'PERSP'),  # (3) player eye on the mesa
        ((0.0, 6.0, 300.0), (0.0, 6.0, 0.0), 150.0, 'ORTHO'),               # (4) top-down plan for the montage
    ]
    only = [int(c) for c in arg('--shots', '1234')]
    for i, (loc, tgt, lens, kind) in enumerate(shots, 1):
        if i not in only:
            continue
        cam.location = loc
        if kind == 'ORTHO':
            cam.data.type = 'ORTHO'
            cam.data.ortho_scale = lens
            cam.rotation_euler = (0, 0, 0)
            sc.render.resolution_x, sc.render.resolution_y = 800, 800
        else:
            cam.data.type = 'PERSP'
            cam.data.lens = lens
            look_at(cam, tgt)
            sc.render.resolution_x, sc.render.resolution_y = 1280, 800
        cam.data.clip_end = 4000
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, i))
        bpy.ops.render.render(write_still=True)
        print('RENDER', sc.render.filepath)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    layout()
    sc = bpy.context.scene
    model = bpy.data.collections.new('turnie_wywern')
    sc.collection.children.link(model)
    objs = [build_group(g, BM[g], model) for g in sorted(BM) if g != 'ctx']
    bpy.context.view_layer.update()
    n = tris(objs)
    vs = [o.matrix_world @ v.co for o in objs for v in o.data.vertices]
    bb0 = [round(min(v[i] for v in vs), 1) for i in range(3)]
    bb1 = [round(max(v[i] for v in vs), 1) for i in range(3)]
    print('TRIS', n, 'OBJECTS', len(objs), 'BBOX', bb0, bb1, 'LIGHTS', len(LIGHTS))
    print('PER_OBJ', sorted(((tris([o]), o.name) for o in objs), reverse=True))
    with open(os.path.join(HERE, 'stats.txt'), 'w') as fh:
        fh.write('tris=%d objects=%d bbox=%s..%s size=%.1fx%.1fx%.1f lights=%d\n' % (
            n, len(objs), bb0, bb1, bb1[0] - bb0[0], bb1[1] - bb0[1], bb1[2] - bb0[2], len(LIGHTS)))
        for p, wgt, col in LIGHTS:
            fh.write('light %.1f %.1f %.1f %.0f\n' % (p.x, p.y, p.z, wgt))
    me = bpy.data.meshes.new('world_wyvern_crags_01__ref')
    b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    b.to_mesh(me)
    b.free()
    me.materials.append(material('ref'))
    ref = bpy.data.objects.new('world_wyvern_crags_01__ref', me)
    model.objects.link(ref)
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.export_scene.gltf(filepath=glb, use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb))
    if RENDER:
        ref.hide_render = True
        context_scene()
        ctxc = bpy.data.collections.new('scena')
        sc.collection.children.link(ctxc)
        o = build_group('ctx', BM['ctx'], ctxc)
        sm = [i for i, mm in enumerate(o.data.materials) if mm.name.startswith('c_smoke')]
        for pg in o.data.polygons:
            if pg.material_index in sm:
                pg.use_smooth = True
        render_all()


main()
