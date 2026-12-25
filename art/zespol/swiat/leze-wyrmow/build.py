"""Leże Lodowych Wyrmów v03 (swiat.leze-wyrmow): the seat of the frost wyrms and the dragonspawn (frostpeak_wyrmspire, 94-100).

The clean old skeleton of a gigantic wyrm lies curled round a sunken bowl of snow between crags of warm grey rock and
blue ice. The Bone Trail runs under its rib cage (the west gate, 40 wide, 36 high) into the bowl (the wyrms' plaza, floor
3.6 under the plateau); from the ribs the neck climbs over the northern way (to the Rite Circle, which stays the game's
own) on to the great ledge, where the horned skull looks down on whoever comes in; the tail lies along the southern crags.
East under the ledge the brood's inner bowl (the elite's place) with nests of glowing eggs and burrow mouths (closed
niches); south the dragonspawn's terrace of dressed stone: the obelisk to the wyrms at its old place, bowls of cold fire,
navy and gold banners with the invented wyrm's eye, two pylons with stone wyrm heads. A third way out: a cleft south-east.

Sibling of art/zespol/swiat/iglica-wyrmow (v02): the same colours, vertebrae, skull and sigil (helpers copied from it).

Units: 1 Blender unit = 1 stud, Z up (the GLB is Y up), final size. Origin = the main plaza's middle at the PLATEAU's level
(the bowl's floor is z = -3.6, a flat of the terrain). The way in comes from -Y. In the game: at = (650, -484), rot = 90:
x = 650 + by, z = -484 + bx (+X = south, +Y = east).

    /tmp/bpyenv/bin/python build.py [--no-render] [--samples 24] [--shots 1234] [--pct 50] [--scratch DIR]
prints the free circles and the widths of the ways measured on the model's triangles (measure()).
"""
import bpy, bmesh, math, os, sys, random, heapq
import numpy as np
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]


def arg(name, default=None):
    return ARGS[ARGS.index(name) + 1] if name in ARGS else default


VER = arg('--ver', 'v03')
RENDER = '--no-render' not in ARGS
SHOTS = arg('--shots', '12345')
PCT = int(arg('--pct', '100'))
SAMPLES = int(arg('--samples', '24'))
OUT = arg('--scratch', HERE)
REF = 'world_wyrm_lair_01'
PREFIX = 'WyrmLair_'
R = random.Random(94100)
TAU = math.tau
Z = Vector((0, 0, 1))
AT = (650.0, -484.0)                    # the game's place of the origin (rot 90)


# ---------------------------------------------------------------- geometry store: group -> material -> [verts, faces]
class Acc:
    def __init__(self):
        self.groups = {}
        self.g = 'misc'

    def add(self, verts, faces, mat):
        parts = self.groups.setdefault(self.g, {})
        for fi, f in enumerate(faces):
            pts = [Vector(verts[i]) for i in f]
            n = newell(pts)
            c = sum(pts, Vector()) / len(pts)
            m = mat(fi, n, c) if callable(mat) else mat
            vs, fs = parts.setdefault(m, [[], []])
            base = len(vs)
            vs.extend(pts)
            fs.append(list(range(base, base + len(pts))))


MODEL = Acc()
TLO = Acc()


def group(g):
    MODEL.g = g


def newell(pts):
    n = Vector((0, 0, 0))
    for i, a in enumerate(pts):
        b = pts[(i + 1) % len(pts)]
        n.x += (a.y - b.y) * (a.z + b.z)
        n.y += (a.z - b.z) * (a.x + b.x)
        n.z += (a.x - b.x) * (a.y + b.y)
    return n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))


def orient_out(verts, faces, center):
    out = []
    for f in faces:
        pts = [verts[i] for i in f]
        c = sum(pts, Vector()) / len(pts)
        if newell(pts).dot(c - center) < 0:
            f = list(reversed(f))
        out.append(f)
    return out


def loft(rings, closed=True):
    """rings: lista pierścieni (ta sama liczba wierzchołków, CCW wokół osi kierunku)."""
    verts, faces = [], []
    n = len(rings[0])
    for r in rings:
        verts.extend(r)
    for j in range(len(rings) - 1):
        for i in range(n if closed else n - 1):
            a = j * n + i
            b = j * n + (i + 1) % n
            faces.append([a, b, b + n, a + n])
    return verts, faces


def frame(T):
    T = T.normalized()
    up = Vector((0, 0, 1)) if abs(T.z) < 0.95 else Vector((1, 0, 0))
    N = up.cross(T).normalized()
    B = T.cross(N).normalized()
    return T, N, B


def tube(path, radii, sides=6, flat=(1.0, 1.0), tip=True, roll=0.0):
    """Rura wzdłuż ścieżki; promień radii[j]; ostatni punkt = szpic gdy tip."""
    rings = []
    m = len(path) - (1 if tip else 0)
    for j in range(m):
        T = (path[min(j + 1, len(path) - 1)] - path[max(j - 1, 0)])
        T, N, B = frame(T)
        ring = []
        for i in range(sides):
            a = TAU * i / sides + roll
            ring.append(path[j] + radii[j] * (math.cos(a) * flat[0] * N + math.sin(a) * flat[1] * B))
        rings.append(ring)
    verts, faces = loft(rings)
    if tip:
        t = len(verts)
        verts.append(path[-1])
        base = (m - 1) * sides
        for i in range(sides):
            faces.append([base + i, base + (i + 1) % sides, t])
    # orientacja: od osi ścieżki na zewnątrz
    out = []
    for f in faces:
        pts = [verts[i] for i in f]
        c = sum(pts, Vector()) / len(pts)
        jj = min(f) // sides
        ref = path[min(jj, len(path) - 1)]
        refn = path[min(jj + 1, len(path) - 1)]
        mid = (ref + refn) / 2
        if newell(pts).dot(c - mid) < 0:
            f = list(reversed(f))
        out.append(f)
    return verts, out


def box(center, size, rot_z=0.0, tilt=(0.0, 0.0), taper=1.0):
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    vs = []
    for z in (-sz, sz):
        k = taper if z > 0 else 1.0
        for x, y in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
            vs.append(Vector((x * k, y * k, z)))
    out = []
    for v in vs:
        # pochylenie i obrót
        x, y, z = v
        cx, sxn = math.cos(tilt[0]), math.sin(tilt[0])
        y, z = y * cx - z * sxn, y * sxn + z * cx
        cy, syn = math.cos(tilt[1]), math.sin(tilt[1])
        x, z = x * cy + z * syn, -x * syn + z * cy
        c, s = math.cos(rot_z), math.sin(rot_z)
        x, y = x * c - y * s, x * s + y * c
        out.append(Vector((x, y, z)) + Vector(center))
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    return out, orient_out(out, faces, Vector(center))


def ellipsoid(center, rad, nu=10, nv=7):
    vs = [Vector(center) + Vector((0, 0, -rad[2]))]
    for j in range(1, nv):
        ph = math.pi * j / nv - math.pi / 2
        for i in range(nu):
            a = TAU * i / nu
            vs.append(Vector(center) + Vector((math.cos(ph) * math.cos(a) * rad[0],
                                               math.cos(ph) * math.sin(a) * rad[1],
                                               math.sin(ph) * rad[2])))
    vs.append(Vector(center) + Vector((0, 0, rad[2])))
    top = len(vs) - 1
    faces = []
    for i in range(nu):
        faces.append([0, 1 + (i + 1) % nu, 1 + i])
    for j in range(nv - 2):
        for i in range(nu):
            a = 1 + j * nu + i
            b = 1 + j * nu + (i + 1) % nu
            faces.append([a, b, b + nu, a + nu])
    base = 1 + (nv - 2) * nu
    for i in range(nu):
        faces.append([base + i, base + (i + 1) % nu, top])
    return vs, orient_out(vs, faces, Vector(center))


def hull(points):
    """Wypukła bryła z punktów (czaszka, kręgi, kamienie)."""
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(p)) for p in points]
    bmesh.ops.convex_hull(bm, input=vs)
    used = {}
    verts, faces = [], []
    for f in bm.faces:
        idx = []
        for v in f.verts:
            if v not in used:
                used[v] = len(verts)
                verts.append(v.co.copy())
            idx.append(used[v])
        faces.append(idx)
    bm.free()
    c = sum(verts, Vector()) / len(verts)
    return verts, orient_out(verts, faces, c)


def beam(a, b, w, h, up=None):
    """Prostopadłościan od a do b (belka, deska, poręcz)."""
    a, b = Vector(a), Vector(b)
    T = (b - a).normalized()
    up = up or Z
    S = T.cross(up)
    if S.length < 1e-4:
        S = T.cross(Vector((1, 0, 0)))
    S.normalize()
    U = S.cross(T).normalized()
    vs = []
    for p in (a, b):
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            vs.append(p + S * sx * w / 2 + U * sy * h / 2)
    faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    return vs, orient_out(vs, faces, (a + b) / 2)


SIGIL = [
    # łuki oka
    [(0, 1.0)] + [(-0.62 * math.sin(math.pi * k / 6), 1.0 - 2.0 * k / 6) for k in range(1, 6)] + [(0, -1.0)],
    [(0, 1.0)] + [(0.62 * math.sin(math.pi * k / 6), 1.0 - 2.0 * k / 6) for k in range(1, 6)] + [(0, -1.0)],
    [(0, 0.55), (0, -0.55)],                       # źrenica
    [(-0.3, 0.86), (-0.62, 1.15), (-0.95, 1.2)],   # rogi
    [(0.3, 0.86), (0.62, 1.15), (0.95, 1.2)],
    [(-0.22, -0.98), (-0.62, -1.42)],              # trzy pazury
    [(0, -1.08), (0, -1.55)],
    [(0.22, -0.98), (0.62, -1.42)],
    [(-0.78, 0.32), (-1.08, 0.0), (-0.78, -0.32)],  # skrzydła
    [(0.78, 0.32), (1.08, 0.0), (0.78, -0.32)],
]


def sigil(center, normal, up, scale, width=0.16, depth=0.35, mat='lod_blask'):
    n = normal.normalized()
    u = (up - n * up.dot(n)).normalized()
    w = u.cross(n)
    no = 0
    for stroke in SIGIL:
        for (x0, y0), (x1, y1) in zip(stroke, stroke[1:]):
            no += 1                                            # every stroke a hair higher: their faces never lie in one plane
            p0 = center + (x0 * w + y0 * u) * scale
            p1 = center + (x1 * w + y1 * u) * scale
            d = (p1 - p0)
            L = d.length + width * scale
            mid = (p0 + p1) / 2
            dn = d.normalized()
            side = n.cross(dn).normalized() * width * scale / 2
            along = dn * L / 2
            vs = []
            for dd in (0, depth * scale):
                for sa, ss in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    vs.append(mid + along * sa + side * ss + n * (dd * (1 + .030 * (no % 7)) - 0.05 * scale))
            faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
            MODEL.add(vs, orient_out(vs, faces, mid + n * depth * scale * 0.4), mat)


def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


MATDEF = {  # nazwa: (kolor, chropowatość, emisja, siła, metal[, alfa])
    'skala': ('#7B726A', 0.9, None, 0, 0),          # ciepły granit
    'skala_ciemna': ('#6A625B', 0.92, None, 0, 0),
    'snieg': ('#E2E8F0', 0.7, None, 0, 0),
    'kosc': ('#D8CBAA', 0.7, None, 0, 0),           # kość wyrma (kość słoniowa)
    'kosc_ciemna': ('#A39374', 0.75, None, 0, 0),
    'lod': ('#8ECDE8', 0.12, '#62BDEB', 0.9, 0, 0.6),   # błony skrzydeł, sople (półprzezroczysty)
    'lod_blask': ('#9FE6FF', 0.12, '#5CCBFF', 4.5, 0),   # oczy, kryształy, sigil kamienia
    'bruk': ('#6F675F', 0.9, None, 0, 0),
    'kamien': ('#968D81', 0.85, None, 0, 0),
    'drewno': ('#3E2B1E', 0.85, None, 0, 0),
    'drewno_jasne': ('#6E4F35', 0.8, None, 0, 0),
    'zelazo': ('#2A292B', 0.55, None, 0, 0.7),
    'ogien': ('#FFB35C', 0.5, '#FF9C3A', 16.0, 0),
    'lampa': ('#FFC977', 0.4, '#FFB052', 10.0, 0),
    'plotno': ('#1E2A44', 0.9, None, 0, 0),
    'jajo': ('#CFE1E8', 0.45, '#A6DDF2', 0.35, 0),
    'luska': ('#4D7C93', 0.35, None, 0, 0.35),
    'gniazdo': ('#5A4330', 0.95, None, 0, 0),
    # tło
    't_snieg': ('#D3DDEA', 0.75, None, 0, 0),
    't_skala': ('#4E545B', 0.9, None, 0, 0),
    't_daleka_skala': ('#5D6A86', 0.95, None, 0, 0),
    't_daleki_snieg': ('#AEBBD3', 0.9, None, 0, 0),
    't_sosna': ('#203C2A', 0.9, None, 0, 0),
    't_postac': ('#1A1C23', 0.8, None, 0, 0),
    't_peleryna': ('#6B1F24', 0.8, None, 0, 0),
}


def make_mat(name):
    col, rough, em, es, metal, *al = MATDEF[name]
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*lin(col), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if em:
        b.inputs['Emission Color'].default_value = (*lin(em), 1)
        b.inputs['Emission Strength'].default_value = es
    if al:
        b.inputs['Alpha'].default_value = al[0]
        try:
            m.surface_render_method = 'BLENDED'
        except Exception:
            pass
    m.diffuse_color = (*lin(col), al[0] if al else 1)
    return m


MATDEF.update({
    'zloto': ('#C9A24A', 0.4, None, 0, 0.5),         # trims of the banners, the obelisk's cap
    'mrok': ('#14161C', 1.0, None, 0, 0),            # the burrows' dark
    'lod_skalny': ('#7FB9D6', 0.25, '#3E8FBE', 0.12, 0),   # blue ice in the crags (opaque)
    'jajo': ('#BFE4F2', 0.35, '#6CC4EC', 0.22, 0),
    'udeptany': ('#A3B4CB', 0.85, None, 0, 0),       # trodden snow, tracks
    't_box': ('#5F8FB0', 0.6, None, 0, 0),
    't_droga': ('#A9B2BF', 0.9, None, 0, 0),
})
MATDEF.update({
    'lod_jasny': ('#A9D6E8', 0.25, '#5FB4DC', 0.10, 0),     # paler ice (the falls, the foot)
    'oko': ('#5CC8F5', 0.3, '#2E9FE0', 2.6, 0),              # the skull's slit eyes
    'galaz': ('#75593F', 0.95, None, 0, 0),                 # the nests' paler branches
    'skorka': ('#9FB6BE', 0.55, None, 0, 0),                # the shed skin
})
LIGHTS = []
WARM, COLD = (1.0, 0.66, 0.34), (0.40, 0.80, 1.0)

# ---------------------------------------------------------------- the ground (the game's terrain + the proposed flats)
TER = np.genfromtxt(os.path.join(HERE, 'teren_v01.csv'), delimiter=',')      # x 200..1000, z -1000..-150, 8-stud grid
PLATEAU = 67.6
BOWL = -3.6
FLATS = [(-5.0, 7.0, 37.0, 18.0), (7.0, 73.0, 27.0, 14.0)]     # x, y, r, blend: floors at BOWL (Data/Terrain flats)
LEVEL = [(-38.0, -90.0, 20.0, 14.0), (62.0, 2.0, 30.0, 14.0)]  # flats at the plateau's own level


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ter(x, y):
    gx, gz = AT[0] + y, AT[1] + x
    u = max(0.0, min(TER.shape[1] - 1.001, (gx - 200) / 8))
    v = max(0.0, min(TER.shape[0] - 1.001, (gz + 1000) / 8))
    i, j = int(u), int(v)
    fu, fv = u - i, v - j
    h = (TER[j, i] * (1 - fu) + TER[j, i + 1] * fu) * (1 - fv) + (TER[j + 1, i] * (1 - fu) + TER[j + 1, i + 1] * fu) * fv
    return h - PLATEAU


def ground(x, y):
    h = ter(x, y)
    for lst, to in ((LEVEL, 0.0), (FLATS, BOWL)):
        for fx, fy, r, b in lst:
            d = math.hypot(x - fx, y - fy)
            if d < r + b:
                w = 1.0 if d <= r else 1 - smooth((d - r) / b)
                h = h + (to - h) * w
    return h


# ---------------------------------------------------------------- materials by the face
def hashf(c, k=0.0):
    return (math.sin(c.x * 12.9898 + c.y * 78.233 + c.z * 37.719 + k) * 43758.5453) % 1.0


def bone_mat(fi, n, c):
    if n.z > 0.80:
        return 'snieg'
    if n.z < -0.35:
        return 'kosc_ciemna'
    return 'kosc'


def bone_bare(fi, n, c):
    return 'kosc_ciemna' if n.z < -0.35 else 'kosc'


def rock_mat(fi, n, c):
    if n.z > 0.56:
        return 'snieg'
    if n.z > 0.42 and noise.noise(Vector((c.x / 22, c.y / 22, c.z / 40 + 4))) > 0.15:
        return 'snieg'
    b = noise.noise(Vector((c.x / 15, c.y / 15, c.z / 70)))
    return 'skala_ciemna' if b < -0.06 else 'skala'


def stone_mat(fi, n, c):
    return 'snieg' if n.z > 0.8 and hashf(c) > 0.35 else 'kamien'


# ---------------------------------------------------------------- crags
def crag(cx, cy, h, r, seed, sx=1.0, sy=1.0, rot=0.0, lean=(0, 0), top=0.0, foot=-9.0, n=16, shards=5, spread=1.0):
    """A crag: a fluted body narrowing in uneven steps (snow on every shoulder) to a peak, or to a flat top of the share
    `top` of its foot; `shards` broken-off blades stand against it."""
    rr = random.Random(seed)
    flute = [rr.uniform(0.80, 1.12) * (1.0 if i % 2 else 0.90) for i in range(n)]
    cr, sr = math.cos(rot), math.sin(rot)
    off = [rr.uniform(-1, 1) for i in range(n)]
    off = [(off[i - 1] + 1.6 * off[i]) / 2 * h * 0.085 for i in range(n)]       # the shoulders climb and fall round it
    lev = [(0.0, 1.0), (0.09, 0.93), (0.19, 0.90), (0.225, 0.80), (0.36, 0.77), (0.50, 0.72), (0.535, 0.60), (0.66, 0.56), (0.77, 0.50), (0.805, 0.37), (0.92, 0.29), (1.0, 0.15)]
    if top:
        lev = [(0.0, 1.0), (0.14, 0.94), (0.30, 0.88), (0.34, 0.80), (0.62, 0.76), (0.67, 0.68), (0.93, 0.66), (1.0, 0.55)]
        lev = [(t, 1 - (1 - q) * (1 - top) / 0.45) for t, q in lev]
    rings = []
    chis = rr.uniform(0, TAU)                                   # the way its broken top slants
    for k, (t, q) in enumerate(lev):
        z = foot + (h - foot) * t
        ring = []
        for i in range(n):
            a = TAU * i / n + 0.10 * math.sin(3 * t + seed)
            f = flute[i] * (1 + rr.uniform(-0.07, 0.07)) * r * q
            x, y = f * math.cos(a) * sx, f * math.sin(a) * sy
            jz = 0 if k == 0 else rr.uniform(-1, 1) * (h * 0.028 if not (top and k >= len(lev) - 2) else 0.8)
            jz += off[i] * (0 if k == 0 else math.sin(math.pi * min(1, t * 1.08)) ** .5 if not (top and t > .8) else .25)
            if not top and t > .8:
                jz = jz * .6 + math.cos(a - chis) * h * (.07 if t < 1 else .055)
            ring.append(Vector((cx + x * cr - y * sr + lean[0] * t, cy + x * sr + y * cr + lean[1] * t, z + jz)))
        rings.append(ring)
    v, f = loft(rings)
    b = (len(rings) - 1) * n
    c = sum(rings[-1], Vector()) / n
    t = len(v)
    v.append(Vector((c.x, c.y, c.z + (h * .02 if not top else 1.0))))
    f += [[b + i, b + (i + 1) % n, t] for i in range(n)]
    MODEL.add(v, f, rock_mat)
    for k in range(shards):
        a = TAU * (k + rr.uniform(0.1, 0.7)) / shards + rot
        d = r * 0.74 * spread
        hh = h * rr.uniform(0.30, 0.62)
        bb = r * rr.uniform(0.28, 0.40)
        ox, oy = d * math.cos(a) * sx, d * math.sin(a) * sy
        px, py = cx + ox * cr - oy * sr, cy + ox * sr + oy * cr
        blade((px, py, foot), hh - foot, bb, a, rr, rock_mat if k % 5 != 3 else 'lod_skalny')


def blade(p, L, w, a, rr, mat):
    """A broken blade of rock or ice: a leaning six-sided prism with a slanting top."""
    px, py, pz = p
    lx, ly = -math.cos(a) * L * 0.10, -math.sin(a) * L * 0.10
    pts = []
    for i in range(6):
        b = TAU * i / 6 + rr.uniform(-.25, .25)
        q = w * rr.uniform(0.85, 1.12)
        pts.append((px + q * math.cos(b), py + q * math.sin(b), pz))
        q *= 0.62
        pts.append((px + lx + q * math.cos(b), py + ly + q * math.sin(b), pz + L * (0.80 + 0.13 * math.cos(b - a + math.pi))))
    pts.append((px + lx * 1.5 - math.cos(a) * w * .3, py + ly * 1.5 - math.sin(a) * w * .3, pz + L))
    MODEL.add(*hull(pts), mat)


def ice(p, L, w, d=(0, 0, 1), mat='lod_skalny'):
    """An ice crystal: a six-sided spindle."""
    p, d = Vector(p), Vector(d).normalized()
    _, N, B = frame(d)
    pts = []
    for q, t in ((0.75, 0.0), (1.0, 0.45), (0.8, 0.72)):
        for i in range(5):
            a = TAU * i / 5
            pts.append(p + d * L * t + (N * math.cos(a) + B * math.sin(a)) * w * q)
    pts.append(p + d * L)
    MODEL.add(*hull(pts), mat)


def ice_bush(x, y, s, seed, glow=1):
    rr = random.Random(seed)
    z = ground(x, y) - 1
    for k in range(4):
        a = TAU * k / 4 + rr.uniform(-.3, .3)
        t = 0.0 if k == 0 else rr.uniform(0.35, 0.65)
        ice((x + math.cos(a) * s * 1.2 * bool(k), y + math.sin(a) * s * 1.2 * bool(k), z), s * (6.5 if k == 0 else rr.uniform(3.0, 4.8)), s * 1.05,
            (math.cos(a) * t, math.sin(a) * t, 1), 'lod_blask' if k == 1 and glow else 'lod_skalny')


def rock(x, y, s, seed, z=None, mat=rock_mat, flat=0.8):
    rr = random.Random(seed)
    z = ground(x, y) if z is None else z
    pts = []
    for i in range(13):
        a = i * 2.4 + rr.uniform(-.3, .3)
        q = -1 + 2 * (i + .5) / 13
        k = math.sqrt(1 - q * q)
        pts.append((x + math.cos(a) * k * s * rr.uniform(.8, 1.15), y + math.sin(a) * k * s * rr.uniform(.8, 1.15), z + s * 0.35 + q * s * flat))
    MODEL.add(*hull(pts), mat)


def drift(x, y, L, W, h, rz):
    """A low bank of snow: every corner of it is laid on the ground under it, the rim sunk into the snow (no floating ends)."""
    c, s = math.cos(rz), math.sin(rz)
    n = 11
    rings = []
    for q, t in ((1.0, None), (.66, .62), (.28, 1.0)):
        ring = []
        for i in range(n):
            a = TAU * i / n
            k = q * (1 + 0.12 * math.sin(i * 2.1 + x))
            px, py = L * k * math.cos(a), W * k * math.sin(a) + (W * .1 if t else 0)
            wx, wy = x + px * c - py * s, y + px * s + py * c
            ring.append(Vector((wx, wy, ground(wx, wy) + (-1.6 if t is None else h * t))))
        rings.append(ring)
    v, f = loft(rings)
    f.append([2 * n + i for i in range(n)])
    f.append([i for i in range(n)][::-1])
    MODEL.add(v, f, 'snieg')


# Great masses of rock: broad stepped blocks one on another, every top a ledge under a thick cap of snow.
CHUNKS = []


def chunk(cx, cy, rx, ry, z0, z1, rot=0.0, seed=0, tilt=(0, 0), top=0.80, n=11, cap=2.2, lean=(0, 0)):
    """One block: a buttressed uneven body with narrow broken ledges, `tilt` = the slope of its top (dz/dx, dz/dy)."""
    CHUNKS.append((MODEL.g, cx, cy, rx, ry, z0, z1, top))
    rr = random.Random(seed * 7 + 3)
    H = z1 - z0
    # buttresses and clefts: the plan is a star of blunt corners, never a round tower
    f_ = [(1.09, .90, 1.02, .84)[(i + seed) % 4 if i < n - 1 else 2] * rr.uniform(.94, 1.06) for i in range(n)]
    an = [TAU * (i + rr.uniform(-.30, .30)) / n for i in range(n)]
    cr, sr = math.cos(rot), math.sin(rot)
    dz_ = [rr.uniform(-1, 1) * min(3.6, H * .07) for i in range(n)]        # the broken upper edge
    levels = [rr.uniform(.36, .52)] if H < 58 else [rr.uniform(.26, .36), rr.uniform(.60, .70)]

    def ring(q, t, jit, end=0.0, dz=0.0, st=None, q2=None):
        out = []
        for i in range(n):
            k = (q if q2 is None else q2[i]) * (1 + (f_[i] - 1) * (1 - .25 * t)) * (1 + rr.uniform(-jit, jit))
            x, y = rx * k * math.cos(an[i]), ry * k * math.sin(an[i])
            X, Y = x * cr - y * sr, x * sr + y * cr
            z = z0 + H * (t + (st[i] if st else 0)) + (tilt[0] * X + tilt[1] * Y + dz_[i]) * end + dz
            out.append(Vector((cx + X + lean[0] * t, cy + Y + lean[1] * t, z)))
        return out
    q = 1.04
    R_ = [ring(q, 0, 0)]
    slope = (1.04 - top) / (len(levels) + 1)
    for m in levels:
        st = [rr.uniform(-.09, .09) for i in range(n)]
        inn = [q - slope * .30 - rr.choice((.02, .10, .15)) for i in range(n)]
        R_.append(ring(q - slope * .30, m, .02, 0, 0, st))
        R_.append(ring(0, m, .01, 0, 1.3, st, inn))
        q -= slope
    R_ += [ring(top + .02, .93, .02, .9), ring(top - .07, 1.0, 0, 1)]
    v, f = loft(R_)
    b = (len(R_) - 1) * n
    f += [[b + i for i in range(n)]]
    MODEL.add(v, f, rock_mat)
    if cap:
        lob = [top + rr.choice((-.13, -.05, .0, .0)) for i in range(n)]    # the snow keeps back from some corners
        lip = [rr.uniform(-1.6, -.2) for i in range(n)]
        C = [ring(0, 1.0, 0, 1, -.6, None, lob), ring(0, 1.0, 0, 1, cap * .45, None, [k - .02 for k in lob]), ring(0, 1.0, 0, 1, cap, None, [k * .72 for k in lob])]
        for i in range(n):
            C[0][i].z += lip[i] * (lob[i] >= top)
        v, f = loft(C)
        f += [[2 * n + i for i in range(n)]]
        MODEL.add(v, f, 'snieg')


def peak(cx, cy, rx, ry, z0, z1, rot=0.0, seed=0, n=9, way=0.0):
    """The one sharp head of a mass: a broken slanting horn with snow on its shoulders."""
    rr = random.Random(seed)
    f_ = [rr.uniform(.82, 1.12) for i in range(n)]
    cr, sr = math.cos(rot), math.sin(rot)
    H = z1 - z0
    R_ = []
    for t, q in ((0, .80), (.34, .88), (.40, .70), (.70, .52), (.75, .40), (.96, .20)):
        ring = []
        for i in range(n):
            a = TAU * i / n
            k = f_[i] * q * rr.uniform(.93, 1.07)
            x, y = rx * k * math.cos(a), ry * k * math.sin(a)
            ring.append(Vector((cx + x * cr - y * sr + math.cos(way) * H * .10 * t, cy + x * sr + y * cr + math.sin(way) * H * .10 * t, z0 + H * (t + (math.sin(a * 2 + seed) * .05 + math.cos(a - way) * .05) * bool(t)))))
        R_.append(ring)
    v, f = loft(R_)
    b = 5 * n
    f += [[b + i for i in range(n)], list(range(n))[::-1]]
    MODEL.add(v, f, rock_mat)


# --- a ray against what stands already (to seat ice and icicles on it)
def bvh(*groups_):
    from mathutils.bvhtree import BVHTree
    V, F = [], []
    for g in groups_:
        for m, (vs, fs) in MODEL.groups.get(g, {}).items():
            b = len(V)
            V += vs
            F += [[i + b for i in f] for f in fs]
    return BVHTree.FromPolygons(V, F)


def hang(tree, x, y, z, L, w, sink=.6, mat='lod_skalny', reach=14):
    """An icicle whose root is sunk into whatever is above the point; none when nothing is there."""
    h = tree.ray_cast(Vector((x, y, z)), Z, reach)
    if h[0] is None:
        return
    p = h[0] + Z * sink
    v, f = tube([p, p - Z * L * .45, p - Z * L], [w, w * .62], 5)
    MODEL.add(v, f, mat)


def icefall(tree, x, y, face, width, z_top, seed, cols=4, foot=1.0):
    """A stepped frozen fall: overlapping columns, each breaking twice or three times over a bulging lip hung with icicles and
    standing further out under it; the heads come out of the rock, the feet spread. (x, y) = the foot of the wall, `face` = its look."""
    rr = random.Random(seed)
    d = Vector((math.cos(face), math.sin(face), 0))
    w = Vector((-d.y, d.x, 0))
    gz = ground(x, y)
    H = z_top - gz
    order = sorted(range(cols), key=lambda k: abs(k - (cols - 1) / 2))
    for c in range(cols):
        o = (c - (cols - 1) / 2) * width / cols * .92 + rr.uniform(-.4, .4)
        n_ = order.index(c)
        top = z_top - (n_ * .13 + rr.uniform(0, .06)) * H
        r = width / cols * (.86 - .05 * n_) * rr.uniform(.92, 1.08)
        tiers = [top] + [z for z in (gz + H * (.60 + rr.uniform(-.06, .06)), gz + H * (.30 + rr.uniform(-.06, .06))) if z < top - H * .16]
        marks = []                                             # (height, radius, how far out, is it a lip)
        for k, z in enumerate(tiers):
            e = (tiers + [gz - 1.2])[k + 1]
            marks += [(z + r * .55, .62, k * .42 - .25, 0), (z, 1.16, k * .42 + .12, 1), (z - min(r * 1.0, (z - e) * .3), .80, k * .42, 0)]
        marks += [(gz + 3.0, 1.0, len(tiers) * .42 - .25, 0), (gz - 1.2, 1.55 * foot, len(tiers) * .42 - .1, 0)]
        P = []
        for z, q, out_, lip in marks:
            h = tree.ray_cast(Vector((x, y, min(z, top - 1))) + w * o + d * 13, -d, 43)
            if h[0] is not None:
                P.append([Vector((h[0].x, h[0].y, z)), q, out_, lip])
        if len(P) < 4:
            continue
        for k in range(1, len(P)):                             # it only ever comes outwards on the way down
            a, b = P[k - 1][0].dot(d), P[k][0].dot(d)
            if b < a:
                P[k][0] = P[k][0] + d * (a - b) * .8
        P[0][0] = P[0][0] - d * r * 1.1                        # the head is sunk in the rock
        rings = [[p + d * out_ * r + w * math.cos(a) * r * q + d * math.sin(a) * r * q * .95 + Z * (rr.uniform(-.35, .35) if k else 0) for a in [TAU * i / 5 + .31 for i in range(5)]]
                 for k, (p, q, out_, lip) in enumerate(P)]
        v, f = loft(rings)
        f += [list(range(5))[::-1]]
        mid = [sum(q, Vector()) / 5 for q in rings]
        out = []
        for g in f:
            C = sum((v[i] for i in g), Vector()) / len(g)
            j = min(g) // 5
            ref = mid[1] if len(g) == 5 else (mid[j] + mid[j + 1]) / 2
            out.append(g if newell([v[i] for i in g]).dot(C - ref) > 0 else g[::-1])
        MODEL.add(v, out, lambda fi, nn, q, c=c: 'lod_jasny' if nn.z > .35 or c % 2 else 'lod_skalny')
        for k, (p, q, out_, lip) in enumerate(P):
            if lip:                                            # icicles, their roots inside the lip
                for a in ((.5, 2.2) if k < 3 else (1.0 + rr.uniform(-.5, .5),)):
                    e = mid[k] + (w * math.cos(a) + d * math.sin(a)) * r * q * .80 - Z * r * .42
                    L = rr.uniform(1.5, 2.8) * r
                    MODEL.add(*tube([e, e - Z * L * .5, e - Z * L], [r * .30, r * .19], 4), 'lod_jasny')
        if n_ in (0, 2):                                       # a vein of light down the front, from lip to lip
            k0 = 2 if n_ == 0 else 5
            line = [rings[k][1].lerp(rings[k][0], .35 + .3 * (k % 2)) + d * .06 for k in range(k0, min(k0 + 3, len(rings) - 1))]
            for a, b in zip(line, line[1:]):
                MODEL.add(*beam(a, b, .34, .34, d), 'lod_blask')
    # the foot: a low spread shield of ice on the snow
    p = Vector((x, y, 0))
    h = tree.ray_cast(Vector((x, y, gz + 2)) + d * 30, -d, 60)
    if h[0] is not None:
        p = h[0]
    pts = []
    for i in range(9):
        a = math.pi * (i / 8 - .5)
        q = p + d * math.cos(a) * width * .52 + w * math.sin(a) * width * .82 + d * .5
        pts.append((q.x, q.y, ground(q.x, q.y) - .5))
        q = p + d * math.cos(a) * width * .30 + w * math.sin(a) * width * .60
        pts.append((q.x, q.y, ground(q.x, q.y) + 1.0 + .5 * (i % 2)))
    MODEL.add(*hull(pts), 'lod_jasny')


def shelf(tree, x, y, face, z, L, D, seed):
    """A ledge breaking out of a wall high over the floor: a wedge of rock rooted in it, a thick bank of snow on it, icicles."""
    rr = random.Random(seed)
    d = Vector((math.cos(face), math.sin(face), 0))
    w = Vector((-d.y, d.x, 0))
    h = tree.ray_cast(Vector((x, y, z)) + d * 25, -d, 70)
    if h[0] is None:
        print('  !!! no wall for the shelf', x, y, z)
        return
    p = h[0]
    e = [rr.uniform(.7, 1.1) for i in range(4)]
    MODEL.add(*hull([p + w * a * L / 2 + d * b + Z * c for a, b, c in ((-1, -5, 0), (1, -5, .8), (-.85, D * e[0], -.5), (.1, D * e[1] * 1.15, 0), (.8, D * e[2], .6),
                                                                      (-.7, D * e[0] * .8, -3), (.6, D * e[2] * .8, -2.6), (-.8, -5, -5), (.7, -5, -6.5), (.2, 0, -5.5 * e[3]))]), lambda fi, n, c: 'skala_ciemna' if n.z < -.3 else 'skala')
    MODEL.add(*hull([p + w * a * L / 2 + d * b + Z * c for a, b, c in ((-.95, -5, -.3), (.95, -5, .5), (-.8, D * e[0] * .9, -.8), (.1, D * e[1] * 1.08, -.3), (.76, D * e[2] * .93, .2),
                                                                      (-.8, -5, 3.0), (.8, -5, 3.6), (-.6, D * e[0] * .55, 1.2), (.1, D * e[1] * .6, 1.7), (.6, D * e[2] * .6, 1.9))]), 'snieg')


def crags():
    # SOUTH: a long shelf the tail lies on, two broad heads behind it, falling away eastwards
    group('turnie_pd')
    chunk(103, -40, 15, 16, -16, 45.5, 0, 1, (0, -.02), .84)
    chunk(103, -13, 14, 16, -16, 43.0, .1, 2, (0, -.16), .84)
    chunk(103, 16, 14, 15, -16, 31.5, -.1, 3, (0, -.50), .84)
    chunk(105, 48, 15, 15, -16, 17, .3, 4, (.1, -.35), .80)
    chunk(112, -24, 14, 22, -16, 74, .05, 5, (.10, .22), .76, 12)
    peak(112, -25, 11, 15, 60, 104, .1, 6, 9, -1.2)
    chunk(113, 14, 13, 15, -16, 57, .2, 7, (.05, -.35), .74)
    chunk(111, 41, 11, 12, -16, 32, .5, 8, (.0, -.4), .76)
    # NORTH: one broad low table, wide snow, two steps to the bowl
    group('turnie_pn')
    chunk(-88, 112, 24, 18, -9, 62, .1, 11, (-.06, .05), .82, 13)
    chunk(-56, 116, 21, 15, -9, 47, -.1, 12, (.16, .05), .82, 12)
    chunk(-74, 121, 17, 12, 40, 77, .2, 13, (.22, 0), .74)
    chunk(-33, 118, 14, 12, -9, 27, .2, 14, (-.2, .1), .80)
    chunk(-57, 103, 11, 8, -9, 15, .1, 15, (0, .15), .80, 9)
    # EAST: the tallest, over the hero cave
    group('turnie_wsch')
    chunk(-16, 118, 12.5, 14, -9, 48, .2, 21, (.35, 0), .80)
    chunk(33.5, 119, 13, 15, -9, 64, -.1, 22, (-.2, 0), .80)
    chunk(8, 124, 25, 11, 25, 82, .05, 23, (.16, .05), .80, 13)
    chunk(3, 126, 13, 9.5, 74, 101, .1, 24, (.35, 0), .72)
    peak(19, 125, 16, 9.5, 70, 134, .1, 25, 10, 2.8)
    chunk(55, 119, 14, 13, -9, 37, .2, 26, (-.35, 0), .80)
    chunk(73, 116, 10, 10, -9, 17, .4, 27, (-.25, 0), .78)
    chunk(47, 108, 7, 6, -9, 10, .1, 28, (0, .2), .78, 8)
    group('turnie_brama')
    chunk(20, -92, 21, 18, -9, 45.6, 0, 31, (0, 0), .84, 12)       # the tail lies on these
    chunk(57, -69, 17, 15, -9, 46.5, .4, 32, (0, 0), .84, 12)
    chunk(78, -55, 12, 12, -9, 45, .2, 33, (0, 0), .84, 9)
    chunk(45, -100, 18, 15, -9, 42, .1, 34, (.12, -.1), .78, 12)
    peak(45, -101, 13, 10.5, 31, 73, .1, 40, 9, .4)
    chunk(27, -111, 10, 8, -9, 22, .4, 35, (.3, 0), .78, 8)
    chunk(-90, -76, 18, 16, -9, 42, .1, 36, (0, -.2), .80, 12)
    peak(-90, -77, 13, 11.5, 31, 79, .4, 37, 9, 2.6)
    chunk(-95, -100, 11, 10, -9, 22, .2, 38, (-.1, .3), .78, 9)
    chunk(-2, -112, 9, 8, -9, 17, .1, 39, (.25, 0), .74, 8)
    # THE LEDGE: three steps down towards the gate, so the open jaw rests on the lowest one's edge with clear air in the mouth
    group('polka_czaszki')
    chunk(-79, 55, 40, 37, -10, 33, .2, 41, (-.10, 0), .88, 15)
    chunk(-73, 60, 33, 33, 20, 61.0, .28, 42, (-.05, .06), .90, 14)
    chunk(-62.5, 44.5, 13, 15, 50, 74.2, .31, 46, (-.23, .71), .88, 11, 1.4)      # the step the jaw lies on: its top has the slope of the jaw's underside
    chunk(-76, 80, 24, 24, 45, 77, .28, 43, (0, .05), .86, 12)
    chunk(-80, 90, 17, 15, 60, 97.0, .28, 44, (0, 0), .84, 9)
    chunk(-112, 56, 16, 19, -9, 90, .1, 45, (-.1, .12), .80)


# ---------------------------------------------------------------- v03: the broken outer walls (the side the road sees)
def spike(p, L, w, rr):
    """A small icicle: three thin faces, its root inside the ledge over it."""
    a0 = rr.uniform(0, TAU)
    v = [p + Vector((math.cos(a0 + TAU * i / 3) * w, math.sin(a0 + TAU * i / 3) * w, .5)) for i in range(3)] + [p - Z * L]
    MODEL.add(v, orient_out(v, [[0, 1, 3], [1, 2, 3], [2, 0, 3]], p - Z * L * .2), 'lod_jasny')


def wall_at(tree, p, d, back=9.0, reach=17.0):
    h = tree.ray_cast(p + d * back, -d, reach)
    return None if h[0] is None else h[0]


def stratum(tree, p, d, L, D, T, rr, ice_=True):
    """A hard layer standing out of the wall: its back follows the wall, its edge is broken, snow lies on it, icicles under it."""
    w = Vector((-d.y, d.x, 0))
    m = max(3, int(L / 5.0) + 1)
    rows = []
    for i in range(m):
        t = (i / (m - 1) - .5) * L
        q = p + w * t + Z * (STRATA * w.x * t)
        a, b = wall_at(tree, q, d), wall_at(tree, q - Z * T, d)
        if a is None or b is None or abs((a - p).dot(d)) > 5.5 or abs((b - a).dot(d)) > 4:
            if len(rows) > 2:
                break
            rows = []
            continue
        end = i in (0, m - 1)
        out_ = D * (rr.uniform(.25, .5) if end else rr.choice((.55, .8, 1.0, 1.25)))
        rows.append((a, b, out_, T * rr.uniform(.7, 1.15)))
    if len(rows) < 3:
        return 0
    v, f, sv, sf, drop, sdrop = [], [], [], [], set(), set()
    for a, b, o, t in rows:
        v += [a - d * 1.6, a + d * o, a + d * o * rr.uniform(.72, 1.0) - Z * t * .5, b - d * .9 - Z * (t - T)]
        k = rr.uniform(.35, .75) + o * .12
        sv += [a - d * 1.6 + Z * k * 1.9, a + d * o * rr.uniform(.5, .72) + Z * k, a + d * (o + .12) - Z * rr.uniform(.15, .6), a - d * 1.6 - Z * .3]
    n = len(rows)
    for i in range(n - 1):
        A, B = 4 * i, 4 * i + 4
        for k in range(4):
            q = [A + k, A + (k + 1) % 4, B + (k + 1) % 4, B + k]
            if k in (0, 3):
                drop.add(len(f))
            if k in (2, 3):
                sdrop.add(len(sf))
            f.append(q)
            sf.append(list(q))
    f += [[0, 1, 2, 3], [4 * n - 4, 4 * n - 3, 4 * n - 2, 4 * n - 1]]
    sf += [[0, 1, 2, 3], [4 * n - 4, 4 * n - 3, 4 * n - 2, 4 * n - 1]]
    add_closed(v, f, drop, lambda fi, nn, c: 'skala_ciemna' if nn.z < -.25 else 'skala')
    add_closed(sv, sf, sdrop, 'snieg')
    if ice_:
        from mathutils.bvhtree import BVHTree
        body = BVHTree.FromPolygons(v, f)
        for a, b, o, t in rows[1:-1] if n > 2 else rows:
            for k in range(rr.choice((0, 1, 2, 3))):
                e = a + d * o * rr.uniform(.30, .75) + w * rr.uniform(-1.5, 1.5)
                h = body.ray_cast(e - Z * 14, Z, 16)           # its root in the ledge's underside
                if h[0] is not None:
                    spike(h[0], rr.uniform(1.6, 5.4), rr.uniform(.28, .5), rr)
    return 1


def add_closed(v, faces, drop, mat):
    """A closed body turned outwards by its own topology, then without its faces `drop` (they lie in the wall or the snow)."""
    bm = bmesh.new()
    vs = [bm.verts.new(p) for p in v]
    bm.verts.index_update()
    fs = [bm.faces.new([vs[i] for i in f]) for f in faces]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    out = [[q.index for q in f.verts] for f in fs]
    if bm.calc_volume(signed=True) < 0:
        out = [f[::-1] for f in out]
    bm.free()
    MODEL.add(v, [f for i, f in enumerate(out) if i not in drop], mat)


def plate(tree, p, d, W, H, D, rr):
    """A slab of rock half split off the wall: an uneven five- or six-sided plate, thin at its foot; the gaps between two of
    them are the wall's cracks."""
    w = Vector((-d.y, d.x, 0))
    cut = rr.uniform(.18, .42)
    prof = [(-.5, -.5 + rr.uniform(0, .12)), (.5, -.5 + rr.uniform(0, .18)), (.5, .5 - cut * rr.random()), (.5 - cut, .5), (-.5 + cut * rr.random(), .5 - .1 * rr.random()), (-.5, .5 - cut)]
    front, back = [], []
    for a, b in prof:
        q = p + w * a * W + Z * b * H
        h = wall_at(tree, q, d)
        if h is None or abs((h - p).dot(d)) > 3.6:
            return 0
        front.append(h + d * D * (.45 + .55 * (b + .5)) * rr.uniform(.8, 1.2))
        back.append(h - d * 1.2)
    n = len(prof)
    v = front + back
    f = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    v.append(sum(front, Vector()) / n + d * D * .28)           # the front as a fan round a point a little out: never one flat pane
    f += [[i, (i + 1) % n, 2 * n] for i in range(n)] + [[n + i for i in range(n)]]
    tone = rr.random() < .45
    add_closed(v, f, {2 * n}, lambda fi, nn, q: 'snieg' if nn.z > .5 else 'skala_ciemna' if tone != (fi % 5 == 0) else 'skala')
    return 1


def crack(tree, p, d, H, rr):
    """A dark jagged cleft down the wall, wide in its middle."""
    w = Vector((-d.y, d.x, 0))
    n = 5
    t = 0.0
    L, C = [], []
    for i in range(n):
        q = p + w * t + Z * H * (.5 - i / (n - 1))
        h = wall_at(tree, q, d)
        if h is None or abs((h - p).dot(d)) > 3.2:
            return 0
        k = (.06, .32, .52, .30, .05)[i] * rr.uniform(.8, 1.2)
        L.append(h - w * k + d * .10)
        C.append(h + w * k + d * .10)
        t += rr.choice((-1, 1)) * rr.uniform(.8, 1.9)
    v = [x for q in zip(L, C) for x in q]
    f = [[2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2] for i in range(n - 1)]
    MODEL.add(v, [g if newell([v[i] for i in g]).dot(d) > 0 else g[::-1] for g in f], 'mrok')
    return 1


STRATA = .07                                                   # the layers' dip along x: one for the whole massif


def broken_walls():
    """Layers, split slabs and clefts on every face the road and the plateau in front of the gate see (never on the ways)."""
    rr = random.Random(303)
    tree = bvh('turnie_pn', 'turnie_wsch', 'turnie_pd', 'turnie_brama', 'polka_czaszki')
    looks = {'turnie_brama': 1.0, 'turnie_pd': .8, 'turnie_pn': .45, 'polka_czaszki': .75}
    got = {'stratum': 0, 'plate': 0, 'crack': 0}
    done = []

    def free(p, r):
        return all((p - q).length > r + s for q, s in done)
    for g, cx, cy, rx, ry, z0, z1, top in list(CHUNKS):
        if g not in looks or z1 - max(z0, 0) < 12:
            continue
        south = g == 'turnie_pd'
        for kind, share in (('stratum', .85), ('plate', 2.1), ('crack', .45)):
            area = (rx + ry) * (z1 - max(0, z0)) / 230
            for k in range(round(area * share * looks[g] * 3.2)):
                a = rr.uniform(-math.pi / 2 - 1.35, -math.pi / 2 + 1.35) if not south else rr.uniform(-math.pi / 2 - .9, .5)
                d = Vector((math.cos(a), math.sin(a), 0))
                lo = max(3.0, z0 + 3)
                z = rr.uniform(lo, z1 - 6)
                R_ = max(rx, ry) + 9
                o = Vector((cx, cy, z)) + d * R_
                if kind == 'stratum':                          # on the massif's common layers
                    lay = 12.5
                    base = STRATA * (cx + d.x * rx)
                    o.z = z = round((z - base) / lay) * lay + base + 2.5
                    if not lo <= z <= z1 - 6:
                        continue
                h = tree.ray_cast(o, -d, R_)
                if h[0] is None:
                    continue
                n_ = Vector((h[1].x, h[1].y, 0))
                if n_.length < .75 or n_.normalized().dot(d) < .55:
                    continue
                n_.normalize()
                p = h[0]
                # nothing may stand before it (a neighbour) nor the wall look into the way in or the plaza
                if tree.ray_cast(p + n_ * 1.0, n_, 14)[0] is not None:
                    continue
                q = p + n_ * 5
                if p.z < 18 and (abs(q.x + 38) < 27 or not south and q.y > -50):
                    continue
                if kind == 'stratum':
                    L = rr.uniform(11, 21)
                    if not free(p, L * .34):
                        continue
                    ok = stratum(tree, p, n_, L, rr.uniform(1.4, 3.6), rr.uniform(2.6, 6.4), rr)
                    r = L * .30
                elif kind == 'plate':
                    W, H = rr.uniform(4.5, 8.5), rr.uniform(6, 13)
                    if not free(p, W * .5):
                        continue
                    ok = plate(tree, p, n_, W, H, rr.uniform(.7, 1.9), rr)
                    r = W * .42
                else:
                    if not free(p, 2.4):
                        continue
                    ok = crack(tree, p, n_, rr.uniform(7, 15), rr)
                    r = 2.2
                if ok:
                    done.append((p, r))
                    got[kind] += 1
    print('BROKEN WALLS', got)


# ---------------------------------------------------------------- the wyrm
LEDGE = 87.0
AX = Vector((0.24, 0.97, 0)).normalized()                       # the gate's axis (the Bone Trail's direction)
TAIL = [(64, 60, -2.0), (76, 53, 6), (89, 40, 20), (93, 14, 38), (92, -14, 47), (83, -44, 50), (58, -68, 51), (22, -92, 50), (-8, -104, 49), (-34, -100, 46.5),
        (-43.5, -80, 44), (-39, -62, 45.5), (-34.5, -45, 47), (-34, -30, 50), (-49, -14, 59), (-72, 0, 71), (-93, 18, 84), (-108, 42, 95), (-110, 68, 100), (-100, 89, 104),
        (-85, 91, 109), (-74, 80, 110)]
SKULL_BASE = Vector((-70, 67, 108.0))
SKULL_DIR = Vector((0.30, -0.93, -0.22)).normalized()
SK = 1.42


def catmull(P, per=14):
    P = [Vector(p) for p in P]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        a, b, c, d = P[i - 1:i + 3]
        for k in range(per):
            t = k / per
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(P[-2])
    return out


def vertebra(P, T, rad, spike, trans=1.7, mat=None, kind='full', step=None):
    """A waisted body as long as the step (no sky between them), a spine on it (full / broken / missing / snow / ice), two side horns."""
    mat = mat or bone_mat
    S = T.cross(Z).normalized()
    U = S.cross(T).normalized()
    L = (step or rad * 1.86) * .93
    n = 6 if rad > 2.2 else 5
    rings = [[P + T * e * L / 2 + (S * math.cos(a) + U * math.sin(a)) * rad * q for a in [TAU * i / n + .3 for i in range(n)]] for e, q in ((-1, .90), (0.05, .74), (1, 1.0))]
    v, f = loft(rings)
    f += [list(range(n)), [2 * n + i for i in range(n)]]
    MODEL.add(v, orient_out(v, f, P), mat)
    b = P + U * rad * .45
    if kind != 'missing':
        k = spike * (.50 if kind == 'broken' else 1)
        tip = P + U * rad * k - T * rad * (.45 if kind == 'broken' else 1.0)
        w_ = .24 if kind == 'broken' else .08
        base = [b + T * L * .34 + S * rad * .30, b + T * L * .34 - S * rad * .30, b - T * L * .36 + S * rad * .26, b - T * L * .36 - S * rad * .26]
        top = [tip + S * rad * w_, tip - S * rad * w_]
        if kind == 'broken':
            top += [tip + T * rad * .5 + U * rad * .35 + S * rad * .1, tip + T * rad * .5 + U * rad * .35 - S * rad * .1]
        MODEL.add(*hull(base + top), bone_bare)
        if kind == 'snow':                                       # snow lodged behind the spine's root
            MODEL.add(*hull([b + U * rad * .1 + T * L * .5 + S * rad * q * .72 for q in (-1, 1)] + [b + U * rad * .1 - T * L * .1 + S * rad * q * .75 for q in (-1, 1)] + [b + U * rad * .95 + T * rad * .1 + S * rad * q * .2 for q in (-1, 1)]), 'snieg')
        if kind == 'ice':
            m = b.lerp(tip, .45)
            for q in (-1, 1):
                p = m + S * q * rad * .16
                MODEL.add(*tube([p, p + S * q * rad * .12 - Z * rad * .8, p + S * q * rad * .12 - Z * rad * 1.7], [rad * .20, rad * .13], 4), 'lod_skalny')
    if trans:
        for s in (-1, 1):
            MODEL.add(*hull([P + S * s * rad * .6 + U * rad * .35 + T * q * rad * .35 for q in (-1, 1)] + [P + S * s * rad * .6 - U * rad * .25 + T * q * rad * .35 for q in (-1, 1)]
                            + [P + S * s * rad * trans - T * rad * .5 + U * rad * q for q in (0.05, .3)]), mat)


def spine_rad(u):
    """Radius along the spine, u = 0 at the tail's tip, 1 at the skull; the chest is the thickest."""
    chest = math.exp(-((u - 0.60) / 0.20) ** 2)
    return 0.9 + 2.2 * min(1, u / 0.45) + 1.1 * chest


HANG = []


def wyrm():
    path = catmull(TAIL)
    d = [0.0]
    for a, b in zip(path, path[1:]):
        d.append(d[-1] + (b - a).length)
    tot = d[-1]

    def at(s):
        s = max(0, min(tot - 1e-3, s))
        k = np.searchsorted(d, s, side='right') - 1
        k = min(int(k), len(path) - 2)
        return path[k].lerp(path[k + 1], (s - d[k]) / max(1e-6, d[k + 1] - d[k]))
    s = 5.0
    group('ogon')
    MODEL.add(*tube([at(5.5), at(2.5), at(0.0) - Vector((3, -4, -1.0))], [0.95, 0.7], 5), bone_bare)
    V = []
    while s < tot:
        u = s / tot
        rad = spine_rad(u)
        P = at(s)
        T = (at(s + 1) - at(s - 1)).normalized()
        V.append((P, T, rad, u))
        s += rad * (1.86 if u > .3 else 2.25) + 0.35
    # which vertebrae carry the great ribs: those over the Bone Trail
    chest = [i for i, (P, T, rad, u) in enumerate(V) if P.x < -28 and -76.5 < P.y < -30 and T.y > 0.5]
    for i, (P, T, rad, u) in enumerate(V):
        inch = i in chest
        group('ogon' if i < chest[0] - 1 else 'klatka' if i <= chest[-1] else 'szyja')
        kind = {3: 'broken', 7: 'missing', 10: 'broken', 5: 'snow', 12: 'ice', 1: 'snow'}.get((i * 5 + i // 13) % 14, 'full')
        st = min((V[i + 1][0] - P).length, 9.0) if i + 1 < len(V) else rad * 1.9
        vertebra(P, T, rad, (2.1 + 1.1 * min(1, u * 1.6) + (0.5 if inch else 0)) * (.82 + .36 * hashf(P)), (1.4 + .5 * hashf(P, 3)) if u > 0.28 and i % 7 != 4 else 0, None, kind, st)
        if i + 1 < len(V):                                     # the dark disc / ice core that fills every joint
            q = V[i + 1]
            m, ax = (P + T * st * .465 + q[0] - q[1] * st * .465) / 2, (q[0] - P).normalized()
            v, f = tube([m - ax * st * .13, m + ax * st * .13], [rad * .80, rad * .80], 6, tip=False)
            MODEL.add(v, f, 'lod_skalny' if i % 5 == 2 else 'kosc_ciemna')
        S = T.cross(Z).normalized()
        if not inch and u > 0.24 and i % 3 == 0:
            # short floating ribs of the neck and the tail's root
            L = (9 if u < 0.6 else 12) * (0.6 + 0.4 * math.sin(i * 1.7) ** 2) * min(1, (u - .15) * 4)
            for q in (-1, 1):
                pts = [P + S * q * rad * .5, P + S * q * (rad + 2.6) - Z * 1.6 - T * 1, P + S * q * (rad + 3.4) - Z * L * .55 - T * 2.2, P + S * q * (rad + 2.0) - Z * L - T * 3.4]
                MODEL.add(*tube(pts, [0.95, 0.85, 0.6], 5), bone_bare)
    ribs = chest[:6] if len(chest) < 7 else [chest[round(k * (len(chest) - 1) / 5)] for k in range(6)]
    print('VERTEBRAE', len(V), 'RIB PAIRS', len(ribs), 'LENGTH', round(tot))
    for k, i in enumerate(ribs):
        P, T, rad, u = V[i]
        S = T.cross(Z).normalized()
        w = 0.93 + 0.09 * math.sin(math.pi * (k + 0.6) / len(ribs))
        for q in (-1, 1):
            for o in range(1):
                foot = P + S * q * 21.5 * w
                H = P.z - (ground(foot.x, foot.y) - 2.0)
                prof = [(2.6, 0.02), (10, -0.045), (18.5, 0.04), (24.8, 0.24), (26.2, 0.48), (24.6, 0.74), (21.4, 0.95), (20.3, 1.03)]
                if k == 1 and q == 1:                          # one old break: the lower end leans in the snow beside it
                    prof = prof[:5]
                pts = [P + S * q * a * w - Z * H * b - T * (2.5 * b) for a, b in prof]
                rads = [2.5, 2.5, 2.35, 2.2, 2.05, 1.9, 1.7, 1.5][:len(pts)]
                group('zebra')
                v, f = tube(pts, rads, 6, (0.75, 1.15), tip=False)
                f = f + [list(range(6))[::-1], list(range(len(v) - 6, len(v)))]
                MODEL.add(v, orient_ends(v, f), bone_mat)
                if len(prof) < 8:
                    ice(pts[-1] + Vector((0, 0, .8)), 5, 1.2, (0, 0, -1), 'lod_skalny')
                    c = P + S * q * 29 * w
                    g = ground(c.x, c.y)
                    pts = [Vector((c.x + 2, c.y - 8, g + 0.6)), Vector((c.x + 4.5, c.y, g + 3.4)), Vector((c.x + 5.0, c.y + 9, g + 4.0)), Vector((c.x + 3, c.y + 17, g - .5))]
                    v, f = tube(pts, [1.9, 2.0, 1.9, 1.5], 6, tip=False)
                    MODEL.add(v, orient_ends(v, f + [list(range(6))[::-1], list(range(len(v) - 6, len(v)))]), bone_mat)
                else:
                    a = math.atan2(S.y * q, S.x * q)
                    e = pts[-1]
                    drift(e.x + S.x * q * 2.0, e.y + S.y * q * 2.0, 5.0, 3.2, 1.7, a + 1.57)
                if k % 2 == 0:
                    HANG.append((pts[2].lerp(pts[1], .3) - Z * 9, 5 + 2 * (k % 3), 0.8))
                    HANG.append((pts[1] - Z * 9, 4, 0.7))


def orient_ends(v, faces):
    """Turn the two cap faces of a tube outwards."""
    out = []
    m = sum((Vector(p) for p in v), Vector()) / len(v)
    for f in faces:
        if len(f) > 4:
            pts = [Vector(v[i]) for i in f]
            c = sum(pts, Vector()) / len(pts)
            first = min(f) == 0
            ref = (sum((Vector(v[i]) for i in (range(6, 12) if first else range(len(v) - 12, len(v) - 6))), Vector()) / 6)
            if newell(pts).dot(c - ref) < 0:
                f = f[::-1]
        out.append(f)
    return out


def skull():
    """The skull of the Wyrm Spire's sibling, over 90 studs long with its horns, jaws open, ice burning in the sockets."""
    group('czaszka')
    D = SKULL_DIR
    S = D.cross(Z).normalized()
    U = S.cross(D).normalized()

    def W(x, f, u):
        return SKULL_BASE + (S * x + D * f + U * u) * SK

    def sym(pts, mat=bone_mat):
        MODEL.add(*hull([W(*p) for p in pts] + [W(-p[0], p[1], p[2]) for p in pts]), mat)

    def both(pts, mat=bone_mat):
        for s in (1, -1):
            MODEL.add(*hull([W(s * x, f, u) for x, f, u in pts]), mat)
    sym([(11, -7, -6), (11, -7, 8), (13.5, 5, -7), (12.0, 6, 12), (10, 14, -6), (8.5, 14, 10), (0, 2, 15), (4, -10, 10), (4, -10, -5)])
    # the snout: the upper jaw, a ridge along it, nostrils
    sym([(9.6, 12, -6), (6.4, 12, 7.4), (8.6, 34, -5.5), (5.0, 34, 5.4), (6.4, 49, -4.6), (4.2, 49, 3.6), (3, 57, -3.6), (2, 57, 1)])
    sym([(1.6, 10, 9.6), (1.6, 48, 4.2), (0, 10, 13.4), (0, 30, 9.0), (0, 48, 6.0), (2.2, 10, 7), (2.2, 48, 2)])
    both([(1.5, 48.5, 4.0), (4.0, 48.5, 2.9), (1.7, 53.5, 3.1), (3.5, 53.5, 2.0), (2.5, 51, 1.0)], 'mrok')
    # sockets: a dark hollow, the ice's fire, a heavy brow, the cheekbone below
    both([(8.2, 12.5, -2.6), (8.2, 12.5, 7.4), (6.6, 26, -2.4), (6.0, 26, 5.6), (11.4, 13.5, -1.4), (11.0, 13.5, 6.4), (8.9, 25, -1.2), (8.5, 25, 4.6)], 'mrok')
    # the eyes: narrow slits of ice deep under the brow, slanting down to the snout
    both([(11.0, 14.6, 4.0), (11.0, 14.6, 3.3), (11.15, 17.6, 4.3), (11.1, 17.6, 1.7), (10.45, 20.6, 3.0), (10.4, 20.6, .7), (9.75, 23.6, .9), (9.75, 23.6, .3), (9.0, 15, 3.5), (8.0, 23, .8)], 'oko')
    for s in (1, -1):
        LIGHTS.append((W(s * 15, 24, 1), 700, COLD, 16))
    both([(4, 9, 13), (14.6, 8, 11), (15.2, 20, 8.2), (11, 28, 6.4), (5, 27, 8), (6, 9, 7.6), (15, 9, 6.6), (14.4, 20, 5.8), (9, 27.5, 5)])
    both([(12, 7, -1), (14.6, 14, -1.2), (13.2, 26, -2.0), (9.5, 33, -3), (11, 7, -6.5), (13.2, 15, -5.6), (11.6, 27, -5.6), (8.8, 33, -5.6)])
    for s in (1, -1):
        for hp, rr in (([(8.5, -3, 10), (13, -14, 19), (21, -25, 24), (30, -33, 24), (37, -37, 18), (40, -37, 10)], [4.6, 4.0, 3.2, 2.3, 1.4]),
                       ([(5, 4, 13), (7, -4, 21), (10, -15, 27), (14, -26, 29)], [2.6, 2.1, 1.3]),
                       ([(12, 2, -1), (19, -8, 1), (26, -16, -2), (30, -20, -8)], [2.6, 2.0, 1.2])):
            MODEL.add(*tube([W(s * a, b, c) for a, b, c in hp], rr, 6), bone_mat)
        for k in range(9):
            fz = 17 + k * 4.5
            hw = 10.2 - (fz - 14) / 43 * 7.0
            L = (6.0, 8.8, 6.2, 5.2, 6.6, 4.6, 5.8, 7.4, 4.4)[k]
            t = W(s * (hw - .9), min(fz, 51.8), -4.6 + (k > 7) * 1.2)
            MODEL.add(*tube([t, t - U * L * SK + D * 1.0], [1.25], 4), 'kosc')
    for f_, h in ((-3, 5), (3, 7), (9.5, 5.5), (16, 3.6)):
        MODEL.add(*hull([W(1.5, f_ - 2, 11.5), W(-1.5, f_ - 2, 11.5), W(1.4, f_ + 2, 10.5), W(-1.4, f_ + 2, 10.5), W(0, f_ - 4.5, 12.5 + h)]), bone_mat)
    MODEL.add(*hull([W(2, 43, 4), W(-2, 43, 4), W(1.6, 48, 3), W(-1.6, 48, 3), W(0, 41, 11)]), bone_mat)
    # the lower jaw, wide open, hinged at the back
    hinge, ang = W(0, 4, -7), math.radians(24)

    def J(x, f, u):
        p = W(x, f, u) - hinge
        a, b = p.dot(D), p.dot(U)
        return hinge + S * p.dot(S) + D * (a * math.cos(ang) + b * math.sin(ang)) + U * (-a * math.sin(ang) + b * math.cos(ang))
    for s in (1, -1):
        MODEL.add(*hull([J(s * x, f, u) for x, f, u in ((11, 1, -4), (11, 3, -11), (9.2, 28, -7), (9, 28, -11.4), (4.8, 51, -6.5), (4.6, 51, -10), (8, 2, -6), (6.6, 28, -7.4), (2.4, 51, -7))]), bone_mat)
        MODEL.add(*hull([J(s * x, f, u) for x, f, u in ((11.6, -4, 2), (9, -4, 2), (11.8, 6, 3.5), (9, 6, 3.5), (11.4, -2, -10), (8.6, -2, -10), (11.2, 9, -8), (8.4, 9, -8))]), bone_mat)
        for k in range(8):
            fz = 17 + k * 4.5
            hw = 9.4 - (fz - 4) / 48 * 5.2
            b = J(s * (hw - .8), fz, -7.4)
            up = (J(0, fz, 0) - J(0, fz, -6.8)).normalized()
            MODEL.add(*tube([b, b + up * (4.8, 6.6, 5.0, 4.0, 5.2, 4.2, 6.0, 4.6)[k]], [1.05], 4), 'kosc')
    MODEL.add(*hull([J(x, f, u) for x, f, u in ((4.8, 49, -6.4), (-4.8, 49, -6.4), (4.6, 49, -10), (-4.6, 49, -10), (2, 55, -7), (-2, 55, -7), (0, 54, -9.4))]), bone_mat)
    print('JAW', [tuple(round(c, 1) for c in J(x, f, -11.3)) for x, f in ((0, 4), (0, 14), (0, 28), (0, 40), (0, 51), (9, 28), (-9, 28))])
    tree = bvh('czaszka')
    for f_, x in ((20, 1), (27, -1), (34, 1), (42, -1), (47, 1)):       # icicles rooted in the jaw's underside
        x *= 9.4 - (f_ - 4) / 48 * 5.0
        p = J(x, f_, -11.4)
        hang(tree, p.x, p.y, p.z - 6, 4 + (f_ % 5), .75, .7)


# ---------------------------------------------------------------- nests, eggs, scales, burrows
def egg(c, s, tilt, seed):
    v, f = ellipsoid(c, (2.0 * s, 2.0 * s, 2.9 * s), nu=8, nv=6)
    c = Vector(c)
    tx, ty = tilt
    v = [Vector((p.x + (p.z - c.z) * tx, p.y + (p.z - c.z) * ty, p.z)) for p in v]
    MODEL.add(v, f, lambda fi, n, q: 'lod_blask' if q.z < c.z - 1.75 * s else 'jajo')


def scale(x, y, s, a, tilt=0.0, z=None):
    """One shed scale: a curved shield of six corners with a keel."""
    z = ground(x, y) if z is None else z
    pts = []
    for px, py in ((-1, -.35), (-.75, .45), (0, 1), (.75, .45), (1, -.35), (0, -.9)):
        u, v = px * s, py * s * 1.25
        w = v * math.cos(tilt)
        h = v * math.sin(tilt) + s * .9 * math.sin(tilt)
        for t in (0, .22):
            pts.append((x + u * math.cos(a) - w * math.sin(a), y + u * math.sin(a) + w * math.cos(a), z - .25 + h + (t and .5)))
    pts.append((x, y, z + .62 * s * .5 + s * .9 * math.sin(tilt)))
    MODEL.add(*hull(pts), 'luska')


def nest(x, y, r, eggs, seed):
    """A wyrm's nest: a ring of trodden snow, old bones and branches, a bed of scales, eggs glowing with ice."""
    rr = random.Random(seed)
    z = ground(x, y)
    n = 12
    ring = [[(r * k * (1 + .06 * math.sin(3 * TAU * i / n + seed)), TAU * i / n, h) for i in range(n)] for k, h in ((1.0, -1.0), (.93, .75), (.80, 1.55), (.64, .5), (.60, -.4))]
    v, f = loft([[Vector((x + a * math.cos(b), y + a * math.sin(b), z + h)) for a, b, h in q] for q in ring])
    MODEL.add(v, f, lambda fi, nn, c: 'gniazdo' if fi // n in (1, 2) else 'snieg')
    v, f = ellipsoid((x, y, z - .3), (r * .66, r * .66, 1.0), nu=10, nv=4)
    MODEL.add(v, f, 'gniazdo')
    # v03: a woven rim of many thin bent branches in three courses, a few forked ends and bleached ribs among them
    for lay, (cnt, q0, h0) in enumerate(((13, .90, .85), (14, .82, 1.6), (12, .75, 2.2))):
        for i in range(cnt):
            a = TAU * (i + .33 * lay) / cnt + rr.uniform(-.12, .12)
            q = r * q0
            t = Vector((-math.sin(a), math.cos(a), 0)) * rr.choice((-1, 1, 1))
            out_ = Vector((math.cos(a), math.sin(a), 0))
            L = r * rr.uniform(.62, 1.0)
            w = rr.uniform(.17, .30)
            bone = (i * 5 + lay) % 11 == 0
            p = Vector((x + math.cos(a) * q, y + math.sin(a) * q, z + h0 + rr.uniform(-.2, .2)))
            sag = L * L / 8 / q                                # it follows the ring
            pts = [p - t * L * .5 - out_ * (sag * .9 + rr.uniform(0, .4)) - Z * .25, p + out_ * rr.uniform(.0, .3), p + t * L * .5 - out_ * sag * rr.uniform(.2, .8) + Z * rr.uniform(-.1, .5),
                   p + t * L * .80 + out_ * rr.uniform(-.6, 1.4) + Z * rr.uniform(.1, 1.5)]
            MODEL.add(*tube(pts, [w * .8, w * 1.1, w * .8], 3, roll=rr.uniform(0, 2)), 'kosc' if bone else 'gniazdo' if (i + lay) % 3 else 'galaz')
            if i % 4 == 1:                                     # a side shoot
                MODEL.add(*tube([pts[2] - t * .4, pts[2] + t * 1.1 + out_ * 1.0 + Z * rr.uniform(.4, 1.1)], [w * .6], 3), 'galaz')
    for i in range(7):
        a = TAU * i / 7 + seed
        scale(x + math.cos(a) * r * .50, y + math.sin(a) * r * .50, 1.5, a, .35, z + .5)
    for i in range(eggs):
        a = TAU * i / eggs + seed * .7
        q = r * (.33 if eggs < 5 else .42)
        s = r / 9 * rr.uniform(.72, 1.0) * (1.08 if eggs < 5 else 1)
        egg((x + math.cos(a) * q, y + math.sin(a) * q, z + 3.3 * s), s, (.12 * math.cos(a), .12 * math.sin(a)), seed + i)
    LIGHTS.append(((x, y, z + 9), 1000, COLD, 24))


def burrow(x, y, face, s, seed, eyes=False):
    """A burrow's mouth: a porch of leaning rocks out of the crag, inside dark and closed 7 studs in. face = the way it looks."""
    z = ground(x, y)
    d = Vector((math.cos(face), math.sin(face), 0))
    w = Vector((-d.y, d.x, 0))
    P = Vector((x, y, z))
    rr = random.Random(seed)
    arch = [(7.2, -2), (7.4, 4), (6.2, 8.6), (3.4, 11.6), (0, 12.6), (-3.4, 11.6), (-6.2, 8.6), (-7.4, 4), (-7.2, -2)]
    inner = [[P + w * a * s * k + Z * b * s * k + d * e for a, b in arch] for e, k in ((0.6, 1.0), (-7.0, .80))]
    v, f = loft(inner, closed=False)
    c = P + Z * 5 * s - d * 3
    f = [q if newell([v[i] for i in q]).dot(c - sum((v[i] for i in q), Vector()) / 4) > 0 else q[::-1] for q in f]
    MODEL.add(v, f, 'mrok')
    back = inner[1]
    MODEL.add(back, [list(range(len(back)))] if newell(back).dot(d) > 0 else [list(range(len(back)))[::-1]], 'mrok')
    for i in range(len(arch) - 1):                             # the frame: leaning blocks round the arch
        (a0, b0), (a1, b1) = arch[i], arch[i + 1]
        o = 1.5 + rr.uniform(-.12, .25)
        pts = [P + w * a * s * k + Z * (b * s * k if b > 0 else b) + d * e for a, b in ((a0, b0), (a1, b1)) for k, e in ((1.0, 1.6 + rr.uniform(0, 1.0)), (o, .4), (o, -9.0), (1.0, -9.0))]
        MODEL.add(*hull(pts), rock_mat)
    MODEL.add(*hull([P + w * a * s * 1.35 + Z * b * s * 1.15 + d * e for a, b in arch for e in (-7.3, -8.6)] + [P + Z * 7 * s - d * 13]), rock_mat)
    tree = bvh('nory')
    for a, L in ((-3.8, 2.6), (-1.6, 4.0), (1.0, 3.0), (3.4, 3.6)):
        q = P + w * a * s + Z * 6 * s + d * .9
        hang(tree, q.x, q.y, q.z, L * s, .5 * s, .5)
    if eyes:
        for q in (-1, 1):
            e = P + w * q * 1.7 + Z * 5.2 * s - d * 4.6
            h = tree.ray_cast(e, -d, 12)                       # the eyes sit on the back of the dark
            e = h[0] - d * .1 if h[0] is not None else e
            MODEL.add(*hull([e + w * q * a + Z * b + d * t for a, b in ((-1.0, -.35), (1.0, .35), (.2, .5), (-.2, -.5)) for t in (0, .3)]), 'lod_blask')


def hero_cave(x, y, seed):
    """The brood mother's cave behind the elite's plaza: 27 wide, 26 high, 17 deep, lit cold from inside. It looks along -Y."""
    rr = random.Random(seed)
    z = ground(x, y)
    P = Vector((x, y, z))
    arch = [(13.6, -3), (14.4, 7), (12.6, 15), (8.2, 21.5), (1.5, 25), (-5.5, 23), (-11, 17), (-14.2, 8), (-13.4, -3)]
    deep = [(0.0, 1.0), (6.0, .93), (11.5, .97), (17.5, .70)]
    rings = []
    for e, k in deep:
        rings.append([P + Vector((a * k + rr.uniform(-.7, .7) * bool(e), e + rr.uniform(-.8, .8) * bool(e), b * (k if b > 0 else 1))) for a, b in arch])
    v, f = loft(rings, closed=False)
    f += [[27 + i for i in range(9)]]
    c = P + Vector((0, 7, 9))
    f = [q if newell([v[i] for i in q]).dot(c - sum((v[i] for i in q), Vector()) / len(q)) > 0 else q[::-1] for q in f]
    MODEL.add(v, f, lambda fi, n, q: 'mrok' if fi == len(f) - 1 else ('lod_skalny' if hashf(q, 2.0) > .62 else 'skala_ciemna'))
    for i in range(len(arch) - 1):                             # the mouth: huge uneven blocks
        (a0, b0), (a1, b1) = arch[i], arch[i + 1]
        o = 1.42 + rr.uniform(-.10, .16)
        fr = 2.0 + rr.uniform(0, 2.4)
        pts = [P + Vector((a * k, -e, b * k if b > 0 else b - 3)) for a, b in ((a0, b0), (a1, b1)) for k, e in ((1.0, fr), (o, fr * .4), (o, -9.0), (1.0, -9.0))]
        MODEL.add(*hull(pts), rock_mat)
    # snow on the brow
    MODEL.add(*hull([P + Vector((a, b, c)) for a, b, c in ((-12, -1, 27), (12, -1, 29), (-12, 8, 27), (12, 8, 29), (-9, -2.6, 29), (8, -2.8, 31.5), (-9, 7, 31), (9, 7, 33.5), (0, -3.2, 32.4))]), 'snieg')
    tree = bvh('nory')
    for a, L, w in ((-9.5, 5, .9), (-7, 8.5, 1.2), (-4.2, 5.5, .9), (-1.0, 9.5, 1.3), (2.2, 6, 1.0), (5.2, 8, 1.15), (8.2, 5, .9)):
        q = P + Vector((a, -1.3, 13))
        hang(tree, q.x, q.y, q.z, L, w, .9, reach=20)
    # inside: columns of ice along the walls, a glowing cluster at the back, frozen floor
    for a, e, h, w in ((-10.6, 5, 9, 1.7), (-9.4, 10, 13, 2.0), (10.4, 6, 12, 1.9), (9.0, 11.5, 8, 1.7)):
        ice((x + a, y + e, ground(x + a, y + e) - 1.2), h, w, (-a * .012, 0, 1), 'lod_skalny')
    for a, e, h, w, t in ((-2.5, 14.0, 12, 1.7, -.10), (1.4, 14.6, 15.5, 2.0, .04), (4.6, 13.6, 9, 1.4, .22), (-5.4, 13.6, 7, 1.2, -.3)):
        ice((x + a, y + e, ground(x + a, y + e) - 1), h, w, (t, -.10, 1), 'lod_blask' if a in (1.4, -5.4) else 'lod_jasny')
    LIGHTS.append(((x, y + 8.5, z + 11), 2300, COLD, 40))
    LIGHTS.append(((x, y - 3, z + 7), 500, COLD, 30))


def big_bones(x, y, a, n, r, gap, seed):
    """An older wyrm's ribs standing out of the snow along a wall, its spine half sunk between them."""
    rr = random.Random(seed)
    d = Vector((math.cos(a), math.sin(a), 0))
    w = Vector((-d.y, d.x, 0))
    for k in range(n):
        p = Vector((x, y, 0)) + d * gap * k + w * math.sin(k * .7) * .8
        q = 1 - .55 * abs(k / (n - 1) - .35)
        g = ground(p.x, p.y)
        for s in (-1, 1):
            h = r * 1.75 * q * (.45 if (k + (s > 0)) % 4 == 3 else 1)
            full = h > r * .95
            prof = [(1.02, -1.5), (1.12, h * .40), (.92, h * .78), (.45, h * 1.02)] if full else [(1.02, -1.5), (1.10, h * .55), (1.06, h)]
            g1 = min(g, ground(*(p + w * s * r * q * 1.02).xy))
            P = [p + w * s * r * q * u + Z * ((g1 if zz < 0 else g) + zz) + d * (zz * .10) for u, zz in prof]
            b = max(.55, r * .15 * q)
            if full:
                MODEL.add(*tube(P, [b * 1.1, b, b * .8], 5), bone_bare)
            else:
                v, f = tube(P, [b * 1.1, b, b * .9], 6, tip=False)
                MODEL.add(v, orient_ends(v, f + [list(range(6)), list(range(len(v) - 6, len(v)))]), bone_bare)
        if k < n - 1:
            c = p + d * gap * .5
            vertebra(Vector((c.x, c.y, ground(c.x, c.y) + .1)), d, r * .30 * q + .3, 2.0, 0, bone_mat, 'broken' if k % 3 == 1 else 'full', gap * .7)


def old_skull(x, y, a, s):
    """A lesser wyrm's skull lying on its jaw in the snow, one horn snapped."""
    d = Vector((math.cos(a), math.sin(a), 0))
    w = Vector((-d.y, d.x, 0))
    z = ground(x, y) - .7 * s
    pit = (ground(x + d.x * 10 * s, y + d.y * 10 * s) - ground(x, y)) / (10 * s) - .05      # it lies on the slope, the snout in the snow

    def Q(u, f, h):
        return Vector((x, y, z)) + (w * u + d * f + Z * (h + .06 * u + pit * f)) * s

    def sy(pts, mat=bone_mat):
        MODEL.add(*hull([Q(*p) for p in pts] + [Q(-p[0], p[1], p[2]) for p in pts]), mat)
    sy([(3.0, -3, 0), (3.2, -2.5, 4.2), (3.5, 1.4, 0), (3.0, 1.2, 5.0), (1.2, -4, 4.4), (0, 0, 5.8)])
    sy([(2.8, 1, 0), (2.0, 1, 4.2), (2.3, 7, 0), (1.5, 7, 2.9), (1.4, 11, .3), (.8, 11, 1.8)])
    sy([(1.4, 1.0, 5.6), (3.7, .8, 4.8), (3.4, 3.8, 3.9), (1.2, 4.4, 4.4), (3.6, .8, 3.9), (3.2, 3.6, 3.3)])
    for q in (-1, 1):
        MODEL.add(*hull([Q(q * u, f, h) for u, f, h in ((2.0, 1.4, 1.6), (3.25, 1.5, 1.7), (3.15, 1.5, 3.7), (2.0, 1.5, 3.8), (2.9, 4.1, 1.8), (2.6, 4.1, 3.1), (1.6, 4.4, 2.4))]), 'mrok')
        for k in range(4):
            t = Q(q * (2.35 - k * .28), 4 + k * 1.9, .6)
            MODEL.add(*tube([t, t - Z * 1.1 * s + w * q * .5 * s], [.42 * s], 4), 'kosc')
        hp = [Q(q * 2.4, -2, 4.6), Q(q * 4.4, -5, 6.6), Q(q * 6.4, -8.5, 6.2), Q(q * 7.4, -11, 3.2)]
        if q > 0:
            MODEL.add(*tube(hp, [1.2 * s, 1.0 * s, .7 * s], 6), bone_mat)
        else:
            v, f = tube(hp[:2], [1.2 * s, 1.0 * s], 6, tip=False)
            MODEL.add(v, orient_out(v, f + [list(range(6)), list(range(6, 12))], (hp[0] + hp[1]) / 2), bone_mat)


def shed_skin(path, r0, seed):
    """A wyrm's cast skin along the foot of a wall: a sagging ringed sleeve of pale scales, torn open at the neck."""
    rr = random.Random(seed)
    pts = catmull([(x, y, 0) for x, y in path], 5)
    n = 8
    rings = []
    m = len(pts)
    for i, p in enumerate(pts):
        T = (pts[min(i + 1, m - 1)] - pts[max(i - 1, 0)]).normalized()
        S = Vector((T.y, -T.x, 0))
        t = i / (m - 1)
        r = r0 * (1 - .80 * t ** 1.4) * (1.12 if i % 2 else .86)
        h = r * (.95 + .22 * math.sin(i * 1.3 + seed))              # it has sagged unevenly
        ring = []
        for k in range(n):
            a = TAU * k / n + .39
            q = p + S * math.cos(a) * r
            ring.append(Vector((q.x, q.y, ground(q.x, q.y) + max(-.5, h * .55 + math.sin(a) * h * .78 - (.25 * h if k == 2 and i % 4 == 1 else 0)))))
        rings.append(ring)
    v, f = loft(rings)
    out = []
    mid = [sum(q, Vector()) / n for q in rings]
    for g in f:
        j = min(g) // n
        C = sum((v[i] for i in g), Vector()) / 4
        out.append(g if newell([v[i] for i in g]).dot(C - (mid[j] + mid[j + 1]) / 2) > 0 else g[::-1])
    MODEL.add(v, out, lambda fi, nn, c: 'luska' if (nn.z > .55 and (fi // n) % 2) else 'skorka')
    e = rings[-1]
    MODEL.add(e, [list(range(n))] if newell(e).dot(pts[-1] - pts[-2]) > 0 else [list(range(n))[::-1]], 'skorka')
    # the torn mouth: a dark throat inside a ragged collar
    T = (pts[0] - pts[1]).normalized()
    o = [q + T * (.3 + 1.6 * (k % 2)) + (q - mid[0]) * .16 for k, q in enumerate(rings[0])]
    v = rings[0] + o
    f = [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)]
    f = [g if newell([v[i] for i in g]).dot(sum((v[i] for i in g), Vector()) / 4 - mid[0]) > 0 else g[::-1] for g in f]
    MODEL.add(v, f + [g[::-1] for g in f], 'skorka')
    MODEL.add(rings[0], [list(range(n))] if newell(rings[0]).dot(T) > 0 else [list(range(n))[::-1]], 'mrok')


def ice_pool(x, y, rx, ry, a, seed, veins=3):
    """A flat pane of blue ice in the trodden snow (0.4 over the ground) with cracks of light: floor, no obstacle."""
    rr = random.Random(seed)
    n = 13
    c, s = math.cos(a), math.sin(a)

    def G(u, v, h=.40):
        X, Y = x + u * c - v * s, y + u * s + v * c
        return Vector((X, Y, ground(X, Y) + h))
    k = [rr.uniform(.72, 1.15) for i in range(n)]
    rim = [G(rx * k[i] * math.cos(TAU * i / n), ry * k[i] * math.sin(TAU * i / n)) for i in range(n)]
    o = [G(rx * k[i] * 1.16 * math.cos(TAU * i / n), ry * k[i] * 1.20 * math.sin(TAU * i / n), -.10) for i in range(n)]
    MODEL.add([G(0, 0)] + rim, [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)], lambda fi, nn, q: 'lod_jasny' if fi % 5 == 1 else 'lod_skalny')
    MODEL.add(rim + o, [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)], 'udeptany')
    main_ = [(rx * t, ry * rr.uniform(-.34, .34)) for t in (-.72, -.38, -.06, .30, .66)]
    lines = [main_] + [[main_[k], (main_[k][0] + rx * .20, main_[k][1] + ry * sg * .36), (main_[k][0] + rx * .26, main_[k][1] + ry * sg * .58)] for k, sg in ((1, 1), (3, -1))[:veins - 2]]
    for P in lines:
        for (u0, v0), (u1, v1) in zip(P, P[1:]):
            q = Vector((u1 - u0, v1 - v0)).normalized() * .16
            f = [G(u0 + q.y, v0 - q.x, .45), G(u1 + q.y * .5, v1 - q.x * .5, .45), G(u1 - q.y * .5, v1 + q.x * .5, .45), G(u0 - q.y, v0 + q.x, .45)]
            MODEL.add(f, [[0, 1, 2, 3] if newell(f).z > 0 else [3, 2, 1, 0]], 'lod_blask')


def hump(x, y, L, W, h, a):
    """A wind ridge of snow, under 1 stud: walked over."""
    drift(x, y, L, W, h, a)


def gouged(x, y, s, face, seed):
    """A rock a wyrm sharpens its claws on: a tall slab with three deep blue-lit grooves."""
    z = ground(x, y) - 1.5
    d = Vector((math.cos(face), math.sin(face), 0))
    w = Vector((-d.y, d.x, 0))
    P = Vector((x, y, z))
    rr = random.Random(seed)
    pts = [P + w * a * s + d * b * s + Z * h * s for a, b, h in ((-3, 1.7, 0), (3, 1.7, 0), (3.2, -1.9, 0), (-3.2, -1.9, 0), (-2.8, 1.4, 6.2), (2.7, 1.4, 6.8), (2.4, -1.4, 8.2), (-2.0, -1.4, 7.4), (.4, 0, 9.4))]
    MODEL.add(*hull(pts), rock_mat)
    for k in (-1, 0, 1):
        a = P + d * 1.62 * s + w * (k * 1.35 + .9) * s + Z * (6.0 + .4 * k) * s
        b = P + d * 1.78 * s + w * (k * 1.35 - .7) * s + Z * (2.0 + .3 * k) * s
        MODEL.add(*hull([a + w * .12 * s, a - w * .12 * s + Z * .3, (a + b) / 2 + w * .34 * s, (a + b) / 2 - w * .34 * s, b + w * .1 * s, b - w * .1 * s, (a + b) / 2 - d * .5]), 'lod_blask' if k == 0 else 'lod_skalny')
    for k in range(3):
        rock(x + d.x * 5 * s + w.x * (k - 1) * 3 * s, y + d.y * 5 * s + w.y * (k - 1) * 3 * s, .7 + .3 * rr.random(), seed + k)


def lair():
    group('gniazda')
    nest(-33, 83, 9.6, 5, 3)
    nest(27, -49, 8.4, 4, 5)
    nest(47, 51, 8.6, 3, 7)
    group('nory')
    hero_cave(8, 107, 1)
    burrow(-41, 38, -.35, 1.05, 2)
    burrow(84, 48, math.pi + .15, .85, 3)
    burrow(9, -70, math.pi / 2 + .25, .95, 4, True)
    tree = bvh('zebra', 'klatka')
    group('sople_bramy')
    for p, L, w in HANG:
        hang(tree, p.x, p.y, p.z, L, w, .6, reach=16)
    group('drapane')
    gouged(36, 36.5, 1.15, math.pi - .5, 1)
    gouged(-34, 104, .9, -1.2, 2)
    gouged(-62, -45, 1.0, .9, 3)
    group('stare_kosci')
    big_bones(-29, 48, 1.66, 4, 7.0, 5.8, 1)
    big_bones(-3, -43, .04, 4, 6.0, 5.6, 5)
    old_skull(47, 96, -2.55, 1.75)
    big_bones(56, 101, .02, 4, 5.4, 5.6, 2)
    group('zrzucona_skora')
    shed_skin([(-16, -62), (0, -57), (16, -60), (32, -64), (43, -54), (44, -42)], 5.6, 2)
    group('lodowe_plyty')
    for i, (x, y, rx, ry, a) in enumerate(((7, 84, 13, 8, .1), (-6, 8, 12, 8, .5), (24, -14, 7, 4.5, 1.2), (-26, -14, 7, 4, -.5), (22, 62, 6, 4, .4), (-14, 34, 6, 4, 1.0))):
        ice_pool(x, y, rx, ry, a, 20 + i, 5 if i < 2 else 3)
    group('fale_sniegu')
    for x, y, L, W, h, a in ((14, 20, 9, 2.6, .8, .5), (-20, 22, 8, 2.4, .8, -.4), (8, -22, 9, 2.6, .8, .2), (-22, 46, 8, 2.4, .8, .9), (24, 78, 8, 2.4, .8, 1.2), (-12, 70, 8, 2.4, .8, .3), (16, 44, 7, 2.2, .8, -.2)):
        hump(x, y, L, W, h, a)
    group('lodospady')
    tree = bvh('turnie_pn', 'turnie_wsch', 'turnie_pd', 'turnie_brama', 'polka_czaszki')
    icefall(tree, 34, 104, -math.pi / 2, 11, 60, 1, 5)
    icefall(tree, -51, 100, -math.pi / 2 + .1, 12, 45, 2, 5)
    icefall(tree, -48, 30, -.75, 9, 57, 3, 4)
    icefall(tree, 64, -84, -1.2, 10, 44, 5, 4)
    icefall(tree, 88, -12, math.pi, 9, 41, 6, 4)
    icefall(tree, -72, -62, .5, 8, 39, 7, 4)
    for p in ((34, 92, 22), (-50, 88, 20), (-40, 22, 22), (80, -12, 22), (8, 92, 34)):      # the falls' own cold light on the walls
        LIGHTS.append((p, 2600, COLD, 40))
    group('polki_scian')
    for i, (x, y, fc, z, L, D) in enumerate(((10, 100, -1.57, 47, 15, 4.5), (-14, 100, -1.4, 31, 12, 4), (52, 100, -1.6, 25, 13, 4.5), (-60, 96, -1.4, 26, 14, 5), (-88, 92, -1.2, 36, 17, 5), (-34, 100, -1.5, 16.5, 9, 3.5),
                                             (86, 14, 3.14, 21, 13, 4), (86, -30, 3.0, 27, 14, 4.5), (86, -44, 2.9, 16, 9, 3.5), (-44, 62, -.1, 24, 15, 5), (-40, 74, .1, 42, 12, 4), (-58, 24, -1.1, 25, 15, 5),
                                             (24, -72, 1.6, 27, 15, 4.5), (50, -56, 1.9, 24, 12, 4), (-74, -70, .2, 26, 13, 4.5))):
        shelf(tree, x, y, fc, z, L, D, i)
    group('luski')
    rr = random.Random(9)
    for x, y, m in ((-33, 83, 5), (27, -49, 4), (47, 51, 4), (-40, 28, 5), (5, 98, 5), (-44, -34, 3), (62, 92, 4), (-68, -84, 2)):
        for k in range(m):
            a = rr.uniform(0, TAU)
            d_ = rr.uniform(9, 14) if m != 5 or y != 98 else rr.uniform(2, 9)
            scale(x + d_ * math.cos(a), y + min(d_ * math.sin(a), 9), rr.uniform(1.1, 2.1), rr.uniform(0, TAU), rr.choice((0, 0, .12)))
    for x, y, a, s in ((34, 96, .1, 3.2), (-22, 101, -.4, 2.8), (30, -62, 3.0, 2.8)):      # big ones leaning on the rock
        scale(x, y, s, a, 1.1)
    group('krysztaly')
    for i, (x, y, s) in enumerate(((-24, 97, 1.5), (22, 103, 1.7), (78, 60, 1.4), (-45, 24, 1.2), (14, -67, 1.6), (-68, -84, 1.7), (-72, -47, 1.3), (-8, -98, 1.5), (68, 104, 1.8), (46, -57, 1.4), (-58, 6, 1.5))):
        ice_bush(x, y, s, 70 + i)
        if i % 2 == 0:
            LIGHTS.append(((x, y, ground(x, y) + 6), 700, COLD, 18))
    group('zaspy')
    for x, y, L, W, h, a in ((-40, 62, 13, 6, 3.2, 1.3), (22, 101, 12, 5, 2.6, 0), (-14, 103, 9, 4, 2.4, .1), (75, 38, 8, 5, 3, 1.4), (6, -68, 9, 5, 2.6, .3), (44, -60, 9, 5, 3, .8),
                             (-74, -46, 9, 5, 2.6, .2), (-101, -78, 10, 7, 4, 1.4), (8, -114, 16, 7, 4, .1), (48, -90, 14, 7, 5, .7), (-106, 4, 9, 5, 3, .1), (88, 65, 9, 4, 2.6, .2), (56, 101, 10, 4.5, 2.6, .1)):
        drift(x, y, L, W, h, a)
    group('glazy')
    for i, (x, y, s) in enumerate(((-52, 26, 4.2), (-56, 12, 3.0), (-28, 100, 3.4), (20, 99, 2.6), (82, 64, 3.6), (94, 68, 3.6), (50, 104, 3.2), (78, 108, 5.0), (10, -64, 3.6), (40, -50, 3.0), (-66, -50, 3.4),
                                   (-70, -92, 4.4), (-104, -84, 5.0), (-14, -100, 4.4), (-18, -112, 3.0), (36, -110, 5.5), (72, -84, 5.0), (-62, -100, 2.4), (-88, 2, 3.4), (-100, -110, 3.0), (104, 68, 4))):
        rock(x, y, s, 90 + i)
    # the herd's traces: trodden ways between the plazas (flat, 0.3 over the ground; under the gate the road itself)
    group('slady')
    trod([(-29, -36), (-18, -18), (0, 6), (4, 34), (6, 62), (6, 88)], 5.0)
    trod([(-18, -14), (-42, -18), (-64, -21)], 3.2)
    trod([(8, 66), (34, 80), (62, 84), (96, 82)], 3.2)
    trod([(4, 0), (22, 1), (34, 1)], 3.4)


def trod(pts, w):
    P = [Vector((x, y, 0)) for x, y in pts]
    q = []
    for a, b in zip(P, P[1:]):
        m = max(1, int((b - a).length / 4))
        q += [a.lerp(b, i / m) for i in range(m)]
    q.append(P[-1])
    # smooth, sway
    for _ in range(3):
        q = [q[0]] + [(q[i - 1] + q[i] * 2 + q[i + 1]) / 4 for i in range(1, len(q) - 1)] + [q[-1]]
    L, C = [], []
    for i, p in enumerate(q):
        T = (q[min(i + 1, len(q) - 1)] - q[max(i - 1, 0)]).normalized()
        S = Vector((T.y, -T.x, 0))
        k = w * (1 + .22 * math.sin(i * 1.9)) * (0.35 if i in (0, len(q) - 1) else 1)
        for o in (-1, 1):
            e = p + S * o * k + S * math.sin(i * .8) * 1.0
            (L if o < 0 else C).append(Vector((e.x, e.y, ground(e.x, e.y) + .16)))
    v = []
    for a, b in zip(L, C):
        m = (a + b) / 2
        v += [a, Vector((m.x, m.y, ground(m.x, m.y) + .34)), b]
    f = [[i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3] for i in range(len(L) - 1) for k in (0, 1)]
    f = [g if newell([v[i] for i in g]).z > 0 else g[::-1] for g in f]
    MODEL.add(v, f, 'udeptany')


# ---------------------------------------------------------------- the dragonspawn's terrace
TZ = 0.7                                                       # its floor (the plateau is 0, the bowl -3.6)


def block(x0, x1, y0, y1, z0, z1, mat='kamien', c=.18, rz=0.0):
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cr, sr = math.cos(rz), math.sin(rz)
    pts = []
    for z, k in ((z0, 0), (z1 - c, 0), (z1, c)):
        for x in (x0 + k, x1 - k):
            for y in (y0 + k, y1 - k):
                pts.append((cx + (x - cx) * cr - (y - cy) * sr, cy + (x - cx) * sr + (y - cy) * cr, z))
    MODEL.add(*hull(pts), mat)


def cold_bowl(x, y, z, s=1.0):
    v, f = box((x, y, z + 2.2 * s), (3.0 * s, 3.0 * s, 4.4 * s), taper=.72)
    MODEL.add(v, f, 'kamien')
    block(x - 1.7 * s, x + 1.7 * s, y - 1.7 * s, y + 1.7 * s, z - .3, z + .9 * s)
    MODEL.add(*ellipsoid((x, y, z + 5.2 * s), (2.5 * s, 2.5 * s, 1.2 * s), 8, 4), 'zelazo')
    for k in range(4):
        a = TAU * k / 4 + .5
        q = 0 if k == 0 else 1.1 * s
        p = Vector((x + math.cos(a) * q, y + math.sin(a) * q, z + 5.6 * s))
        MODEL.add(*tube([p, p + Z * 1.6 * s, p + Z * (4.6 if k == 0 else 2.8) * s + Vector((.2, .1, 0))], [.9 * s, .75 * s], 5), 'lod_blask')
    LIGHTS.append(((x, y, z + 9 * s), 2600 * s, COLD, 32))


def lantern(x, y, z=None, h=5.6):
    """A squat stone post with a warm lantern standing on it."""
    z = ground(x, y) if z is None else z
    v, f = box((x, y, z + h / 2 - .6), (1.9, 1.9, h + 1.2), .3 * x, taper=.75)
    MODEL.add(v, f, 'kamien')
    block(x - 1.05, x + 1.05, y - 1.05, y + 1.05, z + h - .1, z + h + .45, 'zelazo', .1)
    v, f = box((x, y, z + h + 1.45), (1.35, 1.35, 2.0))
    MODEL.add(v, f, 'lampa')
    MODEL.add(*hull([(x + a * 1.2, y + b * 1.2, z + h + 2.45) for a in (-1, 1) for b in (-1, 1)] + [(x + a * .35, y + b * .35, z + h + 3.5) for a in (-1, 1) for b in (-1, 1)]), 'zelazo')
    LIGHTS.append(((x, y, z + h + 1.6), 1500, WARM, 24))


def banner_stone(x, y, h, face, seed, w=9.0):
    """A dressed slab with the navy and gold banner lying flat on it (no pole, no beam)."""
    z = min(ground(x, y), TZ) - 1.5
    d = Vector((math.cos(face), math.sin(face), 0))
    s = Vector((-d.y, d.x, 0))
    P = Vector((x, y, 0))

    def q(a, b, c):
        return P + s * a + d * b + Z * c
    k = w / 2
    MODEL.add(*hull([q(a * (k + .8), b, z) for a in (-1, 1) for b in (-2, 2)] + [q(a * (k + .2), b * .8, h - 3.6) for a in (-1, 1) for b in (-2, 2)] + [q(a, b * .7, h) for a in (-1.6, 1.6) for b in (-2, 2)]), stone_mat)
    f0 = lambda c: 2.02 + (1.62 - 2.02) * (c - z) / (h - 3.6 - z)
    top, bot = h - 4.4, 5.2
    cw = k - 1.0
    prof = [(-cw, bot - 1.6), (-cw * .5, bot + .2), (0, bot - 2.8), (cw * .5, bot + .2), (cw, bot - 1.6)]
    for i in range(4):
        (a0, b0), (a1, b1) = prof[i], prof[i + 1]
        w0, w1 = (.28 if i % 2 else .6), (.6 if i % 2 else .28)
        v = [q(a0, f0(b0) + w0, b0), q(a1, f0(b1) + w1, b1), q(a1, f0(top) + w1 * .6, top), q(a0, f0(top) + w0 * .6, top)]
        fc = [0, 1, 2, 3] if newell(v).dot(d) > 0 else [3, 2, 1, 0]
        MODEL.add(v, [fc], 'plotno')
    # gold: a top hem, two stripes down the sides, the sigil
    for a0, a1, b0, b1 in ((-cw - .15, cw + .15, top - .7, top + .5), (-cw, -cw + .5, bot - 1.2, top), (cw - .5, cw, bot - 1.2, top)):
        MODEL.add(*hull([q(a, f0(b) + e, b) for a in (a0, a1) for b in (b0, b1) for e in (-.25, .78)]), 'zloto')
    m = (top + bot) / 2 + 1.0
    sigil(q(0, f0(m) + .30, m), d, Z, cw * .72, .2, .20, 'zloto')


def wyrm_pylon(x, y, h, face):
    """A squared pillar with a stone wyrm's head looking down the steps (as the Spire's gate)."""
    z = -5.0
    w = 6.4
    k = 0
    while z < h - .5:
        e = min(h, z + (6.0, 5.4, 6.4)[k % 3])
        block(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z - .1, e, 'kamien', .3)
        z = e
        w -= .35
        k += 1
    block(x - w / 2 - .9, x + w / 2 + .9, y - w / 2 - .9, y + w / 2 + .9, h - .5, h + 1.6, stone_mat, .3)
    d = Vector((math.cos(face), math.sin(face), 0))
    s = Vector((-d.y, d.x, 0))
    P = Vector((x, y, h + 1.2))

    def H(a, b, c):
        return P + (s * a + d * b + Z * c) * 1.35
    MODEL.add(*hull([H(q * a, b, c) for q in (-1, 1) for a, b, c in ((2.4, -2.6, 0), (2.2, -2.6, 4.2), (2.3, 1.2, 4.0), (1.5, 6.4, .6), (1.1, 6.4, 2.6), (2.2, 1.5, .2))]), stone_mat)
    for q in (-1, 1):
        MODEL.add(*tube([H(q * 1.6, -1.6, 3.8), H(q * 2.6, -4.6, 6.6), H(q * 2.9, -7.4, 7.4)], [1.0, .7], 5), 'kamien')
        MODEL.add(*ellipsoid(H(q * 1.8, 2.0, 2.9), (.8, .8, .65), 6, 4), 'lod_blask')


def terrace():
    group('taras')
    rr = random.Random(77)
    # the core, the floor of worn flags, three steps down into the bowl
    block(40.5, 88, -27, 31, -8, TZ - .35, 'bruk', .1)
    x = 41.0
    row = 0
    while x < 87:
        d = (5.6, 7.0, 6.2)[row % 3]
        y = -26.6 - (row % 2) * 2.5
        while y < 30.6:
            L = rr.uniform(6.0, 9.0)
            a, b = max(y, -26.6), min(y + L, 30.6)
            if b - a > 1.2:
                block(x + .12, min(x + d, 87.6) - .12, a + .12, b - .12, TZ - .6, TZ + rr.uniform(-.06, .06), 'kamien' if rr.random() < .6 else 'bruk', .12)
            y += L
        x += d
        row += 1
    for k in range(3):                                         # treads 2.4 deep, rises of 1.1
        z = TZ - 1.08 * (k + 1)
        y = -21.0 - k * .6
        while y < 24.5:
            L = rr.uniform(8, 12)
            block(40.6 - 2.5 * (k + 1), 40.9 - 2.5 * k, y + .08, min(y + L, 25 + k * .6) - .08, -6.5, z, 'kamien' if (k + int(y)) % 3 else 'bruk', .15)
            y += L
    # low walls north and south, broken; snow on them
    for x0, x1, y, h in ((47, 58, -28.4, 4.2), (58.3, 66, -28.4, 3.0), (72, 80, -28.4, 3.8), (47, 60, 32.0, 4.0), (60.3, 70, 32.0, 2.6)):
        block(x0, x1, y - 1.5, y + 1.5, -5, h, 'kamien', .3)
        block(x0 + .3, x1 - .3, y - 1.3, y + 1.3, h - .2, h + .6, 'snieg', .35)
    group('obelisk')
    # the dragonspawn's obelisk to the wyrms, where the game's own stood (54, 0)
    block(50.4, 57.6, -3.6, 3.6, TZ - .4, TZ + 1.4, 'bruk', .3)
    block(51.2, 56.8, -2.8, 2.8, TZ + 1.3, TZ + 2.8, 'kamien', .3)
    MODEL.add(*hull([(54 + a * q, b * q, z) for a in (-1, 1) for b in (-1, 1) for q, z in ((2.1, TZ + 2.6), (1.35, 27))]), 'skala_ciemna')
    MODEL.add(*hull([(54 + a * 1.55, b * 1.55, z) for a in (-1, 1) for b in (-1, 1) for z in (26.6, 27.6)] + [(54, 0, 32)]), 'zloto')
    block(52.1, 55.9, -1.9, 1.9, 9.0, 9.9, 'zloto', .1)
    for s in (-1, 1):
        sigil(Vector((54 + s * 1.72, 0, 17)), Vector((s, 0, .03)), Z, 1.35, .22, .22)
    LIGHTS.append(((60, 0, 16), 900, COLD, 20))
    group('znaki_smoczych')
    for y, h in ((-19.5, 30), (2, 46), (23.5, 30)):
        banner_stone(84.6, y, h, math.pi, int(y), 9.6 if h < 40 else 12.5)
    wyrm_pylon(42.8, -30.5, 21, math.pi)
    wyrm_pylon(42.8, 34.5, 21, math.pi)
    for x, y in ((46.5, -21), (46.5, 25), (80.5, -9), (80.5, 13)):
        cold_bowl(x, y, TZ)
    # offerings of scales laid in a row before the middle banner
    block(59.5, 65.5, -25.6, -22.6, TZ - .1, TZ + 1.6, 'kamien', .25)
    for k in range(3):
        scale(60.8 + k * 1.7, -24.1, 1.0, .2 + k * .2, .1, TZ + 1.7)
    group('latarnie')
    for x, y in ((-19, -101), (-61, -84), (-60, -30), (-47, 4), (27, 1 - 26), (27, 31), (64, 62), (57, 102)):
        lantern(x, y)
    # the way stone at the road: the wyrm's eye in ice
    group('kamien_drogowy')
    p = Vector((-60, -100, ground(-60, -100)))
    v, f = box(p + Z * 5.4, (5.2, 2.6, 13), .35, taper=.68)
    MODEL.add(v, f, stone_mat)
    n = Vector((math.sin(.35), -math.cos(.35), 0.13))
    sigil(p + Z * 7.4 + Vector((n.x, n.y, 0)) * 1.12, n, Z, 1.35, .2, .3)


# ---------------------------------------------------------------- the measurement (numpy, on the triangles)
CIRCLES = {'plac glowny (stado wyrmow)': ((-5, 7), 30), 'plac elity (wewnetrzna niecka)': ((7, 73), 22), 'miejsce zadania wyrmBones (560, -522)': ((-38, -90), 14),
           'przy obelisku, za nim (kotwica 651.7, -425.3)': ((70, 2), 0)}
ENDS = {'zachod: Kosciany Szlak pod zebrami': ((-42, -125), (-2, 0)), 'polnoc: do Kregu Obrzedu': ((-76, -10), (-2, 0)), 'poludniowy wschod: rozpadlina': ((108, 84), (-2, 0)),
        'plac -> elita': ((-2, 0), (6, 76)), 'plac -> taras smoczych (schody)': ((-2, 0), (36, 1))}
RITE = (-90.0, -22.0)


def measure(objs):
    pts = []
    for o in objs:
        if o.name.endswith('slady'):
            continue
        me = o.data
        co = np.array([o.matrix_world @ v.co for v in me.vertices])
        for p in me.polygons:
            vi = list(p.vertices)
            for k in range(1, len(vi) - 1):
                a, b, c = co[vi[0]], co[vi[k]], co[vi[k + 1]]
                m = max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b))
                n = max(1, int(math.ceil(m / .7)))
                i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
                q = i + j <= n
                u, w = (i[q] / n)[:, None], (j[q] / n)[:, None]
                pts.append(a + u * (b - a) + w * (c - a))
    P = np.concatenate(pts)
    g = np.array([ground(x, y) for x, y in P[:, :2]])
    floor = np.where((P[:, 0] > 32.5) & (P[:, 0] < 88) & (P[:, 1] > -27) & (P[:, 1] < 31), np.maximum(g, np.clip(TZ - (40.8 - P[:, 0]) * .44, BOWL, TZ)), g)
    h = P[:, 2] - floor
    out = {}
    for label, lo, hi in (('do 16 st.', 1.0, 16.0),):
        Q = P[(h > lo) & (h < hi)][:, :2]
        Q = np.unique(np.round(Q * 2) / 2, axis=0)
        print('MEASURE obstacles', label, len(Q))
        for nm, ((x, y), need) in CIRCLES.items():
            r = float(np.min(np.hypot(Q[:, 0] - x, Q[:, 1] - y)))
            out[nm] = r
            print('  CIRCLE %-48s (%5.1f, %5.1f) free r = %.1f %s' % (nm, x, y, r, '' if r >= need else '  !!! need %s' % need))
        # distance field on a 1-stud grid: the largest circles round each middle, the widest ways
        X = np.arange(-125, 126)
        Y = np.arange(-135, 146)
        D = np.full((len(X), len(Y)), 60.0)
        for i, x in enumerate(X):
            near = Q[np.abs(Q[:, 0] - x) < 60]
            D[i] = np.min(np.hypot(near[:, 0][None] - x, near[:, 1][None] - Y[:, None]), axis=1)
        for nm, ((x, y), _) in list(CIRCLES.items()):
            i0, j0 = int(x + 125), int(y + 135)
            w = D[max(0, i0 - 10):i0 + 11, max(0, j0 - 10):j0 + 11]
            i, j = np.unravel_index(np.argmax(w), w.shape)
            print('    best within 10: r = %.1f at (%d, %d)' % (w.max(), X[max(0, i0 - 10) + i], Y[max(0, j0 - 10) + j]))
        for nm, (a, b) in ENDS.items():
            s, t = (int(a[0] + 125), int(a[1] + 135)), (int(b[0] + 125), int(b[1] + 135))
            best = {s: D[s]}
            hp = [(-D[s], s)]
            seen = set()
            while hp:
                d, c = heapq.heappop(hp)
                if c in seen:
                    continue
                seen.add(c)
                if c == t:
                    break
                for u in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                    q = (c[0] + u[0], c[1] + u[1])
                    if 0 <= q[0] < len(X) and 0 <= q[1] < len(Y) and q not in seen:
                        e = min(-d, D[q])
                        if e > best.get(q, -1):
                            best[q] = e
                            heapq.heappush(hp, (-e, q))
            out[nm] = 2 * best.get(t, 0)
            print('  WAY %-40s narrowest %.1f' % (nm, 2 * best.get(t, 0)))
        r = float(np.min(np.hypot(Q[:, 0] - RITE[0], Q[:, 1] - RITE[1])))
        print('  RITE CIRCLE stays free to r = %.1f' % r)
        # slope of the floor along the ways
        s = 0
        for a, b in (((-39, -92), (-31, -44)), ((-31, -44), (-2, 0)), ((-2, 0), (6, 76)), ((-20, -14), (-76, -21)), ((6, 76), (108, 84))):
            for k in range(60):
                p, q = [np.array(a) + (np.array(b) - np.array(a)) * t / 60 for t in (k, k + 1)]
                s = max(s, abs(ground(*q) - ground(*p)) / float(np.hypot(*(q - p))))
        print('  STEEPEST floor on the ways: %.1f deg' % math.degrees(math.atan(s)))
    return out


def setup_world():
    sc = bpy.context.scene
    w = bpy.data.worlds.new('zmierzch')
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    nt = w.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    # Generated dla świata = kierunek; Z w [-1,1] → mapujemy
    mp = nt.nodes.new('ShaderNodeMapRange')
    mp.inputs['From Min'].default_value = -0.15
    mp.inputs['From Max'].default_value = 1.0
    nt.links.new(sep.outputs['Z'], mp.inputs['Value'])
    nt.links.new(mp.outputs['Result'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (*lin('#C98A72'), 1)
    cr.elements[1].position = 1.0
    cr.elements[1].color = (*lin('#141C33'), 1)
    e = cr.elements.new(0.22)
    e.color = (*lin('#7C7FA6'), 1)
    e2 = cr.elements.new(0.5)
    e2.color = (*lin('#34416A'), 1)
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.0
    nt.links.new(bg.outputs[0], out.inputs[0])

    sun = bpy.data.lights.new('slonce', 'SUN')
    sun.energy = 2.6
    sun.color = (1.0, 0.67, 0.47)
    sun.angle = math.radians(3)
    so = bpy.data.objects.new('slonce', sun)
    so.rotation_euler = (math.radians(76), 0, math.radians(-40))
    sc.collection.objects.link(so)
    fill = bpy.data.lights.new('niebo', 'SUN')
    fill.energy = 0.9
    fill.color = (0.55, 0.65, 1.0)
    fo = bpy.data.objects.new('niebo', fill)
    fo.rotation_euler = (math.radians(35), 0, math.radians(150))
    sc.collection.objects.link(fo)


def setup_render():
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.render.resolution_percentage = 100
    try:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    sc.view_settings.exposure = 0.25
    # mgła odległości przez wolumen świata byłaby droga – zamiast tego glare + mgła w kompozytorze
    try:
        sc.render.use_compositing = True
        sc.render.compositor_device = 'CPU'
        vl = sc.view_layers[0]
        vl.use_pass_mist = True
        sc.world.mist_settings.start = 300
        sc.world.mist_settings.depth = 2800
        sc.world.mist_settings.falloff = 'QUADRATIC'
        ng = bpy.data.node_groups.new('komp', 'CompositorNodeTree')
        sc.compositing_node_group = ng
        rl = ng.nodes.new('CompositorNodeRLayers')
        mix = ng.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA'
        mix.inputs['B'].default_value = (*lin('#5A6890'), 1)
        lt = ng.nodes.new('ShaderNodeMath')
        lt.operation = 'LESS_THAN'
        lt.inputs[1].default_value = 0.995          # niebo (mist=1) zostaje bez mgły
        ng.links.new(rl.outputs['Mist'], lt.inputs[0])
        mul = ng.nodes.new('ShaderNodeMath')
        mul.operation = 'MULTIPLY'
        ng.links.new(rl.outputs['Mist'], mul.inputs[0])
        ng.links.new(lt.outputs[0], mul.inputs[1])
        mul2 = ng.nodes.new('ShaderNodeMath')
        mul2.operation = 'MULTIPLY'
        mul2.inputs[1].default_value = 0.75
        ng.links.new(mul.outputs[0], mul2.inputs[0])
        ng.links.new(mul2.outputs[0], mix.inputs['Factor'])
        ng.links.new(rl.outputs['Image'], mix.inputs['A'])
        gl = ng.nodes.new('CompositorNodeGlare')
        ng.links.new(mix.outputs['Result'], gl.inputs['Image'])
        for k, v in (('Threshold', 1.6), ('Strength', 0.55), ('Size', 0.6)):
            if k in gl.inputs:
                gl.inputs[k].default_value = v
        try:
            gl.inputs['Type'].default_value = 'Bloom'
        except Exception:
            try:
                gl.glare_type = 'BLOOM'
            except Exception:
                pass
        ng.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        go = ng.nodes.new('NodeGroupOutput')
        ng.links.new(gl.outputs['Image'], go.inputs[0])
        print('kompozytor OK')
    except Exception as ex:
        print('kompozytor pominięty:', ex)


def camera(name, loc, target, lens):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 1
    cd.clip_end = 8000
    co = bpy.data.objects.new(name, cd)
    co.location = loc
    d = Vector(target) - Vector(loc)
    co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    bpy.context.scene.collection.objects.link(co)
    return co


def render(cam, path):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


def realize(acc, coll, prefix, recentre=True):
    objs = []
    for g, parts in sorted(acc.groups.items()):
        me = bpy.data.meshes.new(prefix + g)
        V, F, M = [], [], []
        mats = sorted(parts)
        for k, m in enumerate(mats):
            vs, fs = parts[m]
            b = len(V)
            V += [tuple(v) for v in vs]
            F += [[i + b for i in f] for f in fs]
            M += [k] * len(fs)
        o0 = Vector((0, 0, 0))
        if recentre:
            a = np.array(V)
            o0 = Vector(((a[:, 0].min() + a[:, 0].max()) / 2, (a[:, 1].min() + a[:, 1].max()) / 2, a[:, 2].min()))
            V = [tuple(Vector(v) - o0) for v in V]
        me.from_pydata(V, [], F)
        for m in mats:
            me.materials.append(bpy.data.materials.get(m) or make_mat(m))
        me.polygons.foreach_set('material_index', M)
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(prefix + g, me)
        ob.location = o0
        coll.objects.link(ob)
        objs.append(ob)
    bpy.context.view_layer.update()
    return objs


def cull(objs):
    """What no eye can reach leaves the file: triangles wholly inside another solid piece or deep under the snow. The game's
    collision is read from the whole model (tools/kit/world_models.py runs build_model()), not from this one."""
    from mathutils.bvhtree import BVHTree
    solid = ('turnie_', 'polka_czaszki', 'polki_scian', 'zebra', 'glazy', 'zaspy', 'taras', 'obelisk', 'czaszka', 'ogon', 'szyja', 'klatka', 'znaki_smoczych', 'lodospady')
    S = []
    for oi, o in enumerate(objs):
        if not o.name[len(PREFIX):].startswith(solid):
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if len(e.link_faces) == 1], sides=0)
        seen = set()
        for f0 in bm.faces:
            if f0 in seen:
                continue
            st, isl = [f0], []
            seen.add(f0)
            while st:
                f = st.pop()
                isl.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g not in seen:
                            seen.add(g)
                            st.append(g)
            if any(len(e.link_faces) != 2 for f in isl for e in f.edges):
                continue
            vs = [v.co.copy() for f in isl for v in f.verts]
            n, fs = 0, []
            for f in isl:
                fs.append(list(range(n, n + len(f.verts))))
                n += len(f.verts)
            a = np.array(vs)
            S.append((a.min(0), a.max(0), BVHTree.FromPolygons(vs, fs)))
        bm.free()
    lo, hi = np.array([s_[0] for s_ in S]), np.array([s_[1] for s_ in S])
    dirs = (Vector((.31, .17, .935)).normalized(), Vector((-.74, .52, -.43)).normalized())

    def inside(tree, p):
        for d in dirs:
            n, q = 0, p
            while n < 40:
                h = tree.ray_cast(q, d)
                if h[0] is None:
                    break
                n += 1
                q = h[0] + d * 1e-3
            if n % 2 == 0:
                return False
        return True
    total = 0
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        kill = []
        for f in bm.faces:
            a, b, c = [o.matrix_world @ v.co for v in f.verts]
            nn = (b - a).cross(c - a)
            if nn.length < 1e-6:
                kill.append(f)
                continue
            nn.normalize()
            m = max(2, min(14, int(math.ceil(max((b - a).length, (c - a).length, (c - b).length) / 1.6))))
            pts = [a + (b - a) * (i / m) + (c - a) * (j / m) + nn * .06 for i in range(m + 1) for j in range(m + 1 - i)]
            left = [p for p in pts if p.z > ground(p.x, p.y) - 1.5]
            if left:
                p0 = np.array(left)
                near = np.nonzero(np.all((lo <= p0.max(0)) & (hi >= p0.min(0)), axis=1))[0]
                for k in near:
                    left = [p for p in left if not inside(S[k][2], p)]
                    if not left:
                        break
                    if len(left) == len(pts) and k == near[-1]:
                        break
            if not left:
                kill.append(f)
        total += len(kill)
        if kill:
            print('  CULL %-24s %5d of %5d' % (o.name, len(kill), len(bm.faces)))
            bmesh.ops.delete(bm, geom=kill, context='FACES')
            bm.to_mesh(o.data)
        bm.free()
    print('CULLED', total)


# the game takes the lair in two files at one origin (each under 32 000 triangles): the rock, the snow and the ice; the bones and the works
BONES = ('czaszka', 'zebra', 'klatka', 'szyja', 'ogon', 'sople_bramy', 'stare_kosci', 'zrzucona_skora', 'gniazda', 'taras', 'obelisk', 'znaki_smoczych', 'latarnie', 'kamien_drogowy')
REF_B = 'world_wyrm_lair_bones_01'


def tri_count(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)


def islands(objs):
    """Closed islands turned inside out (their signed volume is negative): none may stay, the game culls back faces."""
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        seen, bad, opened = set(), 0, 0
        for f0 in bm.faces:
            if f0 in seen:
                continue
            st, isl = [f0], []
            seen.add(f0)
            while st:
                f = st.pop()
                isl.append(f)
                for e in f.edges:
                    for g in e.link_faces:
                        if g not in seen:
                            seen.add(g)
                            st.append(g)
            if any(len(e.link_faces) == 1 for f in isl for e in f.edges):
                opened += 1
            m = isl[0].calc_center_median()
            if sum((f.verts[0].co - m).dot((f.verts[1].co - m).cross(f.verts[2].co - m)) for f in isl) < -1e-3:
                bad += 1
        print('  NORMALS', o.name, 'inside out', bad, 'open', opened)
        bm.free()


def seated(objs):
    """Every separate piece must reach the ground: through the ground itself, or through pieces that cut into one another."""
    from mathutils.bvhtree import BVHTree
    P = []
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        seen = set()
        for f0 in bm.faces:
            if f0 in seen:
                continue
            st, isl = [f0], []
            seen.add(f0)
            while st:
                f = st.pop()
                isl.append(f)
                for v in f.verts:
                    for g in v.link_faces:
                        if g not in seen:
                            seen.add(g)
                            st.append(g)
            vs = [v.co.copy() for f in isl for v in f.verts]
            t = BVHTree.FromPolygons(vs, [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(isl))])
            a = np.array(vs)
            P.append((o.name, a.min(0), a.max(0), t, any(v.z < ground(v.x, v.y) + .02 for v in vs)))
        bm.free()
    lo, hi = np.array([p[1] for p in P]), np.array([p[2] for p in P])
    done = {i for i, p in enumerate(P) if p[4]}
    st = list(done)
    while st:
        i = st.pop()
        for j in np.nonzero(np.all((lo <= hi[i] + .05) & (hi >= lo[i] - .05), axis=1))[0]:
            if j not in done and P[i][3].overlap(P[j][3]):
                done.add(j)
                st.append(j)
    bad = [i for i in range(len(P)) if i not in done]
    print('SEATED pieces', len(P), 'floating', len(bad))
    for i in bad:
        print('  FLOATS', P[i][0], P[i][1].round(1), P[i][2].round(1))


# ---------------------------------------------------------------- the renders' scene (never exported)
def human(x, y, z=None, a=0.0, s=1.0):
    z = ground(x, y) if z is None else z
    TLO.g = 'postac'
    p = Vector((x, y, z))
    for off, size, m in (((0, 0, 1.15), (1.15, .6, 2.3), 't_postac'), ((0, 0, 3.15), (1.7, .9, 1.9), 't_peleryna'), ((0, 0, 4.55), (.9, .9, .9), 't_postac')):
        v, f = box(p + Vector(off), size, a)
        TLO.add(v, f, m)


def wyrm_box(x, y, a, z=None):
    """A frost wyrm's room: a body about 12 long, head and tail as wedges."""
    z = ground(x, y) if z is None else z
    TLO.g = 'wyrmy'
    c, s = math.cos(a), math.sin(a)

    def T(px, py, pz):
        return Vector((x + px * c - py * s, y + px * s + py * c, z + pz))
    for pts in ([(-4, -1.8, .6), (-4, 1.8, .6), (3, -2, .6), (3, 2, .6), (-4, -1.2, 4), (-4, 1.2, 4), (3, -1.4, 4.8), (3, 1.4, 4.8)],
                [(2.6, -1, 3), (2.6, 1, 3), (2.6, -.8, 5.4), (2.6, .8, 5.4), (6, -.9, 5), (6, .9, 5), (6, 0, 7), (7.4, 0, 5.2)],
                [(-4, -1.1, 1), (-4, 1.1, 1), (-4, 0, 3.2), (-8, 0, .5)],
                [(1, 1.4, 4.4), (-2.5, 1.2, 4.2), (-2, 6.5, 7.6), (.4, 5.8, 7.8)], [(1, -1.4, 4.4), (-2.5, -1.2, 4.2), (-2, -6.5, 7.6), (.4, -5.8, 7.8)]):
        TLO.add(*hull([T(*p) for p in pts]), 't_box')


def backdrop():
    TLO.g = 'teren'
    ys = np.concatenate([np.arange(-450, -150, 10), np.arange(-150, 150, 5), np.arange(150, 351, 10)])
    xs = np.concatenate([np.arange(-516, -130, 10), np.arange(-130, 130, 5), np.arange(130, 335, 10)])
    v = [Vector((x, y, ground(x, y))) for x in xs for y in ys]
    n = len(ys)
    f = [[i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1] for i in range(len(xs) - 1) for j in range(n - 1)]

    def mat(fi, nn, c):
        gx, gz = AT[0] + c.y, AT[1] + c.x
        for (x0, z0, x1, z1) in ((290, -560, 420, -540), (420, -540, 540, -522), (540, -522, 612, -503)):
            t = max(0, min(1, ((gx - x0) * (x1 - x0) + (gz - z0) * (z1 - z0)) / ((x1 - x0) ** 2 + (z1 - z0) ** 2)))
            if math.hypot(gx - x0 - t * (x1 - x0), gz - z0 - t * (z1 - z0)) < 4.5:
                return 't_droga'
        return 't_snieg' if nn.z > .5 else 't_skala'
    TLO.add(v, f, mat)
    TLO.g = 'daleko'
    rr = random.Random(5)
    for k in range(26):                                        # far peaks all round
        a = TAU * k / 26 + rr.uniform(-.1, .1)
        d = rr.uniform(1100, 1700)
        x, y, br, h = d * math.cos(a), d * math.sin(a), rr.uniform(260, 420), rr.uniform(260, 520)
        rings = [[Vector((x + br * q * math.cos(TAU * i / 9) * rr.uniform(.8, 1.2), y + br * q * math.sin(TAU * i / 9) * rr.uniform(.8, 1.2), -120 + h * t)) for i in range(9)] for q, t in ((1, 0), (.62, .34), (.3, .68))]
        v, f = loft(rings)
        v.append(Vector((x, y, h - 120)))
        f += [[18 + i, 18 + (i + 1) % 9, 27] for i in range(9)]
        TLO.add(v, f, lambda fi, n, c: 't_daleki_snieg' if n.z > .55 or c.z > 150 else 't_daleka_skala')
    s = 2400
    TLO.add([Vector((-s, -s, -60)), Vector((s, -s, -60)), Vector((s, s, -60)), Vector((-s, s, -60))], [[0, 1, 2, 3]], 't_daleki_snieg')


def build_model():
    crags()
    wyrm()
    skull()
    lair()
    terrace()
    group('polamane_sciany')
    broken_walls()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    build_model()
    coll = bpy.data.collections.new('WyrmLair')
    sc.collection.children.link(coll)
    objs = realize(MODEL, coll, PREFIX)
    if '--normals' in ARGS:
        islands(objs)
    if '--seated' in ARGS:
        seated(objs)
    if '--no-cull' not in ARGS:
        cull(objs)
    P = np.array([o.matrix_world @ v.co for o in objs for v in o.data.vertices])
    mats = sorted({m.name for o in objs for m in o.data.materials})
    big = 0
    for o in objs:
        t = tri_count([o])
        big = max(big, t)
        q = np.array([o.matrix_world @ v.co for v in o.data.vertices])
        print('  %-26s %5d tris %d mats  min %s max %s' % (o.name, t, len(o.data.materials), q.min(0).round(), q.max(0).round()))
    line = 'tris=%d objects=%d biggest=%d materials=%d bbox x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f' % (tri_count(objs), len(objs), big, len(mats), P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max())
    print('TOTAL', line, mats)
    parts = [[o for o in objs if (o.name[len(PREFIX):] in BONES) == b] for b in (False, True)]
    print('PARTS a (rock) %d, b (bones) %d' % tuple(tri_count(p) for p in parts))
    if big >= 5000:
        print('!!! a mesh over 5000')
    if '--no-measure' not in ARGS:
        measure(objs)
    print('LIGHTS', len(LIGHTS), [(tuple(round(c, 1) for c in p), 'warm' if col is WARM else 'cold', rng) for p, e, col, rng in LIGHTS])
    refs = []
    for name in (REF, REF_B):
        v, f = box((0, 0, 0), (1, 1, 1))
        me = bpy.data.meshes.new(name + '__ref')
        me.from_pydata([tuple(q) for q in v], [], f)
        me.materials.append(bpy.data.materials.get('kamien'))
        ref = bpy.data.objects.new(name + '__ref', me)
        ref.hide_render = True
        coll.objects.link(ref)
        refs.append(ref)
    if '--scratch' not in ARGS:
        for tag, part, ref in (('_a', parts[0], refs[0]), ('_b', parts[1], refs[1])):
            bpy.ops.object.select_all(action='DESELECT')
            for o in part + [ref]:
                o.select_set(True)
            bpy.context.view_layer.objects.active = part[0]
            glb = os.path.join(HERE, VER + tag + '.glb')
            bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True, export_apply=False)
            print('GLB', tag, tri_count(part), os.path.getsize(glb))
        open(os.path.join(HERE, 'stats.txt'), 'w').write('%s %s\na (rock) %d, b (bones and works) %d\n' % (VER, line, tri_count(parts[0]), tri_count(parts[1])) + ''.join('%s %d\n' % (o.name, tri_count([o])) for o in objs))
    if not RENDER:
        return
    backdrop()
    for x, y in ((-43, -150), (-34, -96), (-30, -52), (-12, -28), (30, 66), (62, -9), (-70, -19)):
        human(x, y, TZ if x == 62 else None, x)
    tl = bpy.data.collections.new('Tlo')
    sc.collection.children.link(tl)
    realize(TLO, tl, 'Tlo_', False)
    setup_world()
    for p, e, col, rng in LIGHTS:
        L = bpy.data.lights.new('swiatlo', 'POINT')
        L.energy, L.color, L.shadow_soft_size = e * 1.6, col, 1.2
        lo = bpy.data.objects.new('swiatlo', L)
        lo.location = p
        sc.collection.objects.link(lo)
    bpy.data.lights['niebo'].energy = 1.5
    setup_render()
    sc.render.threads = 1
    sc.render.resolution_percentage = PCT
    sc.world.mist_settings.start, sc.world.mist_settings.depth = 260, 2600
    eye = lambda x, y, h=5.2: (x, y, ground(x, y) + h)
    cams = {'1': ((14, -262, 52), (-10, 0, 47), 27), '2': (eye(26, -20), (-18, 60, 33), 15), '3': ((-30, -190, 215), (0, 14, 6), 27),
            '4': (eye(10, 12), (72, 1, 17), 19), '5': (eye(17.5, -37), (27.5, -50, .5), 21),
            '6': (eye(-46, -232), (-34, 0, 52), 27), '7': ((0, 5, 420), (0, 5.1, 0), 45), '8': (eye(6, 58), (8, 108, 12), 18), '9': (eye(-4, 40), (-60, 90, 30), 16),
            'a': (eye(0, 20), (30, -60, 12), 18), 'b': ((-20, -40, 60), (-66, 50, 82), 24), 'c': (eye(-14, 44), (60, 70, 10), 18), 'd': ((40, -20, 100), (-66, 30, 85), 40),
            'i': ((40, 90, 92), (-62, 34, 72), 40), 'j': ((-150, -40, 80), (-62, 34, 76), 40), 'e': (eye(30, 72), (35, 104, 32), 26), 'f': (eye(60, -140), (62, -84, 28), 26), 'g': (eye(-30, 10), (-52, 34, 30), 24), 'h': ((-60, -230, 30), (-52, 20, 85), 50)}
    for k in SHOTS:
        loc, tgt, lens = cams[k]
        render(camera('k' + k, loc, tgt, lens), os.path.join(OUT, '%s_%s.png' % (VER, k)))


main()
