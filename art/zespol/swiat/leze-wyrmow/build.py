"""Leże Lodowych Wyrmów v01 (swiat.leze-wyrmow): the seat of the frost wyrms and the dragonspawn (frostpeak_wyrmspire, 94-100).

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


VER = arg('--ver', 'v01')
RENDER = '--no-render' not in ARGS
SHOTS = arg('--shots', '1234')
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
    for stroke in SIGIL:
        for (x0, y0), (x1, y1) in zip(stroke, stroke[1:]):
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
                    vs.append(mid + along * sa + side * ss + n * (dd - 0.05 * scale))
            faces = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
            MODEL.add(vs, orient_out(vs, faces, mid + n * depth * scale * 0.4), mat)


def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


MATDEF = {  # nazwa: (kolor, chropowatość, emisja, siła, metal[, alfa])
    'skala': ('#7B726A', 0.9, None, 0, 0),          # ciepły granit
    'skala_ciemna': ('#5C554F', 0.92, None, 0, 0),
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
    'udeptany': ('#BCC8D8', 0.85, None, 0, 0),       # trodden snow, tracks
    't_box': ('#5F8FB0', 0.6, None, 0, 0),
    't_droga': ('#A9B2BF', 0.9, None, 0, 0),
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
    for k in range(5):
        a = TAU * k / 5 + rr.uniform(-.3, .3)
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
    """A low bank of snow against the rocks."""
    z = ground(x, y) - 1.2
    pts = []
    for i in range(12):
        a = TAU * i / 12
        k = 1 + 0.12 * math.sin(i * 2.1 + x)
        pts.append((L * math.cos(a) * k, W * math.sin(a) * k, 0))
        pts.append((L * .62 * math.cos(a) * k, W * .6 * math.sin(a) * k + W * .1, (h + 1.2) * .72))
    pts += [(-L * .25, W * .1, h + 1.2), (L * .2, W * .15, h + 1.0)]
    c, s = math.cos(rz), math.sin(rz)
    MODEL.add(*hull([(x + px * c - py * s, y + px * s + py * c, z + pz) for px, py, pz in pts]), 'snieg')


SOUTH = [(95, -46, 78, 17), (108, -15, 98, 19), (108, 21, 86, 18), (101, 50, 66, 15), (106, 4, 54, 15), (106, 37, 48, 13)]
NORTH = [(-100, 101, 110, 20), (-64, 112, 92, 19), (-29, 117, 76, 15), (-46, 117, 56, 13)]
EAST = [(3, 120, 86, 16), (34, 119, 102, 17), (64, 118, 60, 13), (-14, 121, 48, 12), (19, 123, 54, 12), (50, 121, 48, 12)]


def crags():
    group('turnie_pd')
    for i, (x, y, h, r) in enumerate(SOUTH):
        crag(x, y, h, r, 11 + i, 1.0, 1.15, 0, (3, 0), foot=-16 if x > 90 else -10)
    group('turnie_pn')
    for i, (x, y, h, r) in enumerate(NORTH):
        crag(x, y, h, r, 31 + i, 1.1, 1.0, 0.3 * i, (-3, 2))
    group('turnie_wsch')
    for i, (x, y, h, r) in enumerate(EAST):
        crag(x, y, h, r, 41 + i, 1.05, 0.98, 0, (0, 3))
    group('turnie_brama')
    crag(20, -91, 46, 22, 51, 1.15, 0.95, 0.0, top=0.42)        # the tail lies on these two
    crag(58, -68, 47, 17, 52, 1.1, 1.0, 0.5, top=0.42)
    crag(75, -58, 45, 12, 57, 1.0, 1.0, 0.2, top=0.42, shards=3)
    crag(42, -100, 66, 14, 56, 1.0, 1.0, 0, (0, -3))
    crag(-86, -68, 72, 17, 53, 1.0, 1.05, 0, (-2, -3))
    crag(-94, -98, 34, 11, 54, 1.0, 1.0, 0, (0, -3), shards=3)
    crag(-2, -112, 24, 9, 55, 1.0, 1.0, 0, shards=2)
    group('polka_czaszki')
    crag(-78, 55, LEDGE, 40, 61, 1.0, 0.95, 0.2, top=0.72, n=20, shards=8, spread=1.12)
    crag(-114, 40, 98, 15, 62, 1.0, 1.0, 0, (-4, 3), shards=3)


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


def vertebra(P, T, rad, spike, trans=1.7, mat=None):
    mat = mat or bone_mat
    S = T.cross(Z).normalized()
    U = S.cross(T).normalized()
    L = rad * 1.3
    pts = []
    for e, q in ((-1, 0.76), (-0.2, 0.86), (1, 1.0)):
        for i in range(6):
            a = TAU * i / 6 + 0.3
            pts.append(P + T * e * L / 2 + (S * math.cos(a) + U * math.sin(a)) * rad * q)
    MODEL.add(*hull(pts), mat)
    b = P + U * rad * 0.7
    tip = P + U * rad * spike - T * rad * 1.0
    pts = [b + T * L * .35 + S * rad * .28, b + T * L * .35 - S * rad * .28, b - T * L * .35 + S * rad * .28, b - T * L * .35 - S * rad * .28,
           tip + S * rad * .1, tip - S * rad * .1]
    MODEL.add(*hull(pts), mat)
    if trans:
        for s in (-1, 1):
            MODEL.add(*hull([P + S * s * rad * .6 + U * rad * .35 + T * q * rad * .35 for q in (-1, 1)] + [P + S * s * rad * .6 - U * rad * .25 + T * q * rad * .35 for q in (-1, 1)]
                            + [P + S * s * rad * trans - T * rad * .5 + U * rad * q for q in (0.05, .3)]), mat)


def spine_rad(u):
    """Radius along the spine, u = 0 at the tail's tip, 1 at the skull; the chest is the thickest."""
    chest = math.exp(-((u - 0.60) / 0.20) ** 2)
    return 0.9 + 2.2 * min(1, u / 0.45) + 1.1 * chest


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
        s += rad * 1.86 + 0.35
    # which vertebrae carry the great ribs: those over the Bone Trail
    chest = [i for i, (P, T, rad, u) in enumerate(V) if P.x < -28 and -76.5 < P.y < -30 and T.y > 0.5]
    for i, (P, T, rad, u) in enumerate(V):
        inch = i in chest
        group('ogon' if i < chest[0] - 1 else 'klatka' if i <= chest[-1] else 'szyja')
        vertebra(P, T, rad, 2.1 + 1.1 * min(1, u * 1.6) + (0.5 if inch else 0), 1.7 if u > 0.1 else 0)
        S = T.cross(Z).normalized()
        if not inch and u > 0.22 and i % 2 == 0:
            # short floating ribs of the neck and the tail's root
            L = (9 if u < 0.6 else 12) * (0.6 + 0.4 * math.sin(i * 1.7) ** 2) * min(1, (u - .15) * 4)
            for q in (-1, 1):
                pts = [P + S * q * rad * .8, P + S * q * (rad + 2.6) - Z * 1.6 - T * 1, P + S * q * (rad + 3.4) - Z * L * .55 - T * 2.2, P + S * q * (rad + 2.0) - Z * L - T * 3.4]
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
                    ice(pts[-1] + Vector((0, 0, -1.5)), 5, 1.2, (0, 0, -1), 'lod_skalny')
                    c = P + S * q * 29 * w
                    g = ground(c.x, c.y)
                    pts = [Vector((c.x + 2, c.y - 8, g + 0.6)), Vector((c.x + 4.5, c.y, g + 3.4)), Vector((c.x + 5.0, c.y + 9, g + 4.0)), Vector((c.x + 3, c.y + 17, g - .5))]
                    v, f = tube(pts, [1.9, 2.0, 1.9, 1.5], 6, tip=False)
                    MODEL.add(v, orient_ends(v, f + [list(range(6))[::-1], list(range(len(v) - 6, len(v)))]), bone_mat)
                else:
                    a = math.atan2(S.y * q, S.x * q)
                    e = pts[-1]
                    drift(e.x + S.x * q * 2.0, e.y + S.y * q * 2.0, 5.6, 4.2, 1.7, a + 1.57)
                if k % 2 == 0:
                    ice(pts[2] - Z * 1.5, 5 + 2 * (k % 3), 0.8, (0, 0, -1), 'lod_skalny')
                    ice(pts[1] - Z * 1.6 + T * .4, 4, 0.7, (0, 0, -1), 'lod_skalny')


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
    both([(8.6, 12.5, -2.6), (8.6, 12.5, 7.4), (8.0, 25, -2.4), (7.4, 25, 5.6), (11.6, 13.5, -1.4), (11.2, 13.5, 6.4), (10.0, 24, -1.2), (9.6, 24, 4.6)], 'mrok')
    for s in (1, -1):
        v, f = ellipsoid(W(s * 10.6, 18.5, 2.6), (3.2, 3.2, 2.6), nu=8, nv=5)
        MODEL.add(v, f, 'lod_blask')
        LIGHTS.append((W(s * 17, 22, 2), 3600, COLD, 30))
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
            t = W(s * (hw - .9), fz, -4.6)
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
            b = J(s * (hw - .8), fz, -7.0)
            up = (J(0, fz, 0) - J(0, fz, -6.8)).normalized()
            MODEL.add(*tube([b, b + up * (4.8, 6.6, 5.0, 4.0, 5.2, 4.2, 6.0, 4.6)[k]], [1.05], 4), 'kosc')
    MODEL.add(*hull([J(x, f, u) for x, f, u in ((4.8, 49, -6.4), (-4.8, 49, -6.4), (4.6, 49, -10), (-4.6, 49, -10), (2, 55, -7), (-2, 55, -7), (0, 54, -9.4))]), bone_mat)
    for f_, x in ((22, 6), (30, -6.5), (38, 5), (45, -4)):
        ice(J(x, f_, -10.6), 4 + (f_ % 5), .75, (0, 0, -1), 'lod_skalny')


# ---------------------------------------------------------------- nests, eggs, scales, burrows
def egg(c, s, tilt, seed):
    v, f = ellipsoid(c, (2.0 * s, 2.0 * s, 2.9 * s), nu=9, nv=7)
    c = Vector(c)
    tx, ty = tilt
    v = [Vector((p.x + (p.z - c.z) * tx, p.y + (p.z - c.z) * ty, p.z)) for p in v]
    MODEL.add(v, f, lambda fi, n, q: 'lod_blask' if hashf(q, seed) > 0.87 else 'jajo')


def scale(x, y, s, a, tilt=0.0, z=None):
    """One shed scale: a curved shield of six corners with a keel."""
    z = ground(x, y) if z is None else z
    pts = []
    for px, py in ((-1, -.35), (-.75, .45), (0, 1), (.75, .45), (1, -.35), (0, -.9)):
        u, v = px * s, py * s * 1.25
        w = v * math.cos(tilt)
        h = v * math.sin(tilt) + s * .9 * math.sin(tilt)
        for t in (0, .22):
            pts.append((x + u * math.cos(a) - w * math.sin(a), y + u * math.sin(a) + w * math.cos(a), z + .05 + h + t))
    pts.append((x, y, z + .62 * s * .5 + s * .9 * math.sin(tilt)))
    MODEL.add(*hull(pts), 'luska')


def nest(x, y, r, eggs, seed):
    """A wyrm's nest: a ring of trodden snow, old bones and branches, a bed of scales, eggs glowing with ice."""
    rr = random.Random(seed)
    z = ground(x, y)
    n = 12
    ring = [[(r * k * (1 + .06 * math.sin(3 * TAU * i / n + seed)), TAU * i / n, h) for i in range(n)] for k, h in ((1.0, -1.0), (.93, .75), (.80, 1.55), (.64, .5), (.60, -.4))]
    v, f = loft([[Vector((x + a * math.cos(b), y + a * math.sin(b), z + h)) for a, b, h in q] for q in ring])
    MODEL.add(v, f, 'snieg')
    v, f = ellipsoid((x, y, z - .3), (r * .66, r * .66, 1.0), nu=10, nv=4)
    MODEL.add(v, f, 'gniazdo')
    for lay in (0, 1):
        for i in range(13):
            a = TAU * i / 13 + lay * .24 + rr.uniform(-.1, .1)
            q = r * (.80 - lay * .06)
            p = Vector((x + math.cos(a) * q, y + math.sin(a) * q, z + 1.35 + lay * .75))
            t = Vector((-math.sin(a), math.cos(a), rr.uniform(-.16, .16)))
            L = r * rr.uniform(.55, .8)
            MODEL.add(*tube([p - t * L / 2, p + Vector((math.cos(a), math.sin(a), 0)) * .5, p + t * L / 2], [.42, .5, .3], 4, tip=False), 'gniazdo' if (i + lay) % 4 else 'kosc')
    for i in range(7):
        a = TAU * i / 7 + seed
        scale(x + math.cos(a) * r * .50, y + math.sin(a) * r * .50, 1.5, a, .35, z + .5)
    for i in range(eggs):
        a = TAU * i / eggs + seed * .7
        q = r * (.27 if eggs < 5 else .37)
        s = r / 9 * rr.uniform(.80, 1.02) * (1.12 if eggs < 5 else 1)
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
    for a, L in ((-3.8, 2.6), (-1.6, 4.0), (1.0, 3.0), (3.4, 3.6)):
        ice(P + w * a * s + Z * (12.2 - abs(a) * .42) * s + d * 1.4, L * s, .55 * s, (0, 0, -1), 'lod_skalny')
    if eyes:
        for q in (-1, 1):
            e = P + w * q * 1.7 + Z * 5.2 * s - d * 4.6
            MODEL.add(*hull([e + w * q * a + Z * b + d * t for a, b in ((-1.0, -.35), (1.0, .35), (.2, .5), (-.2, -.5)) for t in (0, .3)]), 'lod_blask')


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
    burrow(5, 105.5, -math.pi / 2 - .05, 1.10, 1, True)
    burrow(-41, 38, -.35, 1.05, 2)
    burrow(84, 48, math.pi + .15, .85, 3)
    burrow(9, -70, math.pi / 2 + .25, .95, 4, True)
    group('drapane')
    gouged(36, 36.5, 1.15, math.pi - .5, 1)
    gouged(-34, 104, .9, -1.2, 2)
    gouged(-62, -45, 1.0, .9, 3)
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
    for i, (x, y, s) in enumerate(((-24, 97, 1.5), (22, 103, 1.7), (78, 60, 1.4), (-45, 24, 1.2), (14, -67, 1.6), (-68, -84, 1.7), (-72, -47, 1.3), (-8, -98, 1.5), (68, 104, 1.8), (46, -57, 1.4), (-97, 14, 1.6))):
        ice_bush(x, y, s, 70 + i)
        if i % 2 == 0:
            LIGHTS.append(((x, y, ground(x, y) + 6), 700, COLD, 18))
    group('zaspy')
    for x, y, L, W, h, a in ((-40, 62, 13, 6, 3.2, 1.3), (22, 101, 12, 5, 2.6, 0), (-14, 103, 9, 4, 2.4, .1), (75, 38, 8, 5, 3, 1.4), (6, -68, 9, 5, 2.6, .3), (44, -60, 9, 5, 3, .8),
                             (-74, -46, 9, 5, 2.6, .2), (-101, -78, 10, 7, 4, 1.4), (8, -114, 16, 7, 4, .1), (48, -90, 14, 7, 5, .7), (-104, 12, 11, 6, 4, .1), (88, 65, 9, 4, 2.6, .2), (56, 101, 10, 4.5, 2.6, .1)):
        drift(x, y, L, W, h, a)
    group('glazy')
    for i, (x, y, s) in enumerate(((-52, 26, 4.2), (-56, 12, 3.0), (-28, 100, 3.4), (20, 99, 2.6), (82, 64, 3.6), (94, 68, 3.6), (50, 104, 3.2), (78, 108, 5.0), (10, -64, 3.6), (40, -50, 3.0), (-66, -50, 3.4),
                                   (-70, -92, 4.4), (-104, -84, 5.0), (-14, -100, 4.4), (-18, -112, 3.0), (36, -110, 5.5), (72, -84, 5.0), (-62, -100, 2.4), (-88, 2, 3.4), (-100, -110, 3.0), (104, 68, 4))):
        rock(x, y, s, 90 + i)
    # the herd's traces: trodden ways between the plazas (flat, 0.1 over the ground)
    group('slady')
    trod([(-39, -92), (-37, -70), (-31, -44), (-18, -18), (0, 6), (4, 34), (6, 62), (6, 88)], 5.0)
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
            (L if o < 0 else C).append(Vector((e.x, e.y, ground(e.x, e.y) + .07)))
    v = []
    for a, b in zip(L, C):
        m = (a + b) / 2
        v += [a, Vector((m.x, m.y, ground(m.x, m.y) + .09)), b]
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
        MODEL.add(*hull([q(a, f0(b) + e, b) for a in (a0, a1) for b in (b0, b1) for e in (.2, .78)]), 'zloto')
    m = (top + bot) / 2 + 1.0
    sigil(q(0, f0(m) + .62, m), d, Z, cw * .72, .2, .16, 'zloto')


def wyrm_pylon(x, y, h, face):
    """A squared pillar with a stone wyrm's head looking down the steps (as the Spire's gate)."""
    z = -5.0
    w = 6.4
    k = 0
    while z < h - .5:
        e = min(h, z + (6.0, 5.4, 6.4)[k % 3])
        block(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z + .12, e, 'kamien', .3)
        z = e
        w -= .35
        k += 1
    block(x - w / 2 - .9, x + w / 2 + .9, y - w / 2 - .9, y + w / 2 + .9, h, h + 1.6, stone_mat, .3)
    d = Vector((math.cos(face), math.sin(face), 0))
    s = Vector((-d.y, d.x, 0))
    P = Vector((x, y, h + 1.6))

    def H(a, b, c):
        return P + (s * a + d * b + Z * c) * 1.35
    MODEL.add(*hull([H(q * a, b, c) for q in (-1, 1) for a, b, c in ((2.4, -2.6, 0), (2.2, -2.6, 4.2), (2.3, 1.2, 4.0), (1.5, 6.4, .6), (1.1, 6.4, 2.6), (2.2, 1.5, .2))]), stone_mat)
    for q in (-1, 1):
        MODEL.add(*tube([H(q * 1.6, -1.6, 3.8), H(q * 2.6, -4.6, 6.6), H(q * 2.9, -7.4, 7.4)], [1.0, .7], 5), 'kamien')
        MODEL.add(*ellipsoid(H(q * 2.0, 2.3, 3.0), (.8, .8, .65), 6, 4), 'lod_blask')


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
    for y, h in ((-19.5, 27), (2, 32), (23.5, 27)):
        banner_stone(84.6, y, h, math.pi, int(y), 9.6)
    wyrm_pylon(42.8, -30.5, 17, math.pi)
    wyrm_pylon(42.8, 34.5, 17, math.pi)
    for x, y in ((46.5, -21), (46.5, 25), (80.5, -9), (80.5, 13)):
        cold_bowl(x, y, TZ)
    # offerings of scales laid in a row before the middle banner
    block(59.5, 65.5, -25.6, -22.6, TZ - .1, TZ + 1.6, 'kamien', .25)
    for k in range(3):
        scale(60.8 + k * 1.7, -24.1, 1.0, .2 + k * .2, .1, TZ + 1.6)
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
    # the game's own Rite Circle, only as a mark of its place
    TLO.g = 'obrzed'
    for k in range(6):
        a = TAU * (k + .5) / 6
        v, f = box((RITE[0] + 9 * math.cos(a), RITE[1] + 9 * math.sin(a), ground(*RITE) + 4), (1.6, 2.4, 9), a)
        TLO.add(v, f, 't_box')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    crags()
    wyrm()
    skull()
    lair()
    terrace()
    coll = bpy.data.collections.new('WyrmLair')
    sc.collection.children.link(coll)
    objs = realize(MODEL, coll, PREFIX)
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
    if '--normals' in ARGS:
        islands(objs)
    if big >= 5000:
        print('!!! a mesh over 5000')
    if '--no-measure' not in ARGS:
        measure(objs)
    print('LIGHTS', len(LIGHTS), [(tuple(round(c, 1) for c in p), 'warm' if col is WARM else 'cold', rng) for p, e, col, rng in LIGHTS])
    v, f = box((0, 0, 0), (1, 1, 1))
    me = bpy.data.meshes.new(REF + '__ref')
    me.from_pydata([tuple(q) for q in v], [], f)
    me.materials.append(bpy.data.materials.get('kamien'))
    ref = bpy.data.objects.new(REF + '__ref', me)
    coll.objects.link(ref)
    if '--scratch' not in ARGS:
        bpy.ops.object.select_all(action='DESELECT')
        for o in objs + [ref]:
            o.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        glb = os.path.join(HERE, VER + '.glb')
        bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True, export_apply=False)
        open(os.path.join(HERE, 'stats.txt'), 'w').write('%s %s\n' % (VER, line) + ''.join('%s %d\n' % (o.name, tri_count([o])) for o in objs))
        print('GLB', os.path.getsize(glb))
    ref.hide_render = True
    if not RENDER:
        return
    backdrop()
    for x, y in ((-43, -150), (-34, -96), (-30, -52), (-12, -28), (30, 66), (62, -9), (-70, -19)):
        human(x, y, TZ if x == 62 else None, x)
    for x, y, a in ((10, 14, -2.2), (-18, 12, -1.4), (6, -14, 2.6), (8, 80, -1.7), (-6, 62, -.9)):
        wyrm_box(x, y, a)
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
    cams = {'1': ((14, -262, 52), (-10, 0, 47), 27), '2': ((28, -14, ground(28, -14) + 7), (-22, 42, 34), 15), '3': ((-30, -190, 215), (0, 14, 6), 27),
            '4': ((-46, -232, ground(-46, -232) + 5.4), (-34, 0, 52), 27), '5': ((14, -10, 2.5), (80, 6, 17), 20), '6': ((30, 30, 8), (-60, 20, 50), 16), '7': ((0, 0, 420), (0, 0.1, 0), 40),
            '8': ((-12, 68, 3), (-36, 86, 1), 22), '9': ((28, 40, 3), (0, 100, 12), 18)}
    for k in SHOTS:
        loc, tgt, lens = cams[k]
        render(camera('k' + k, loc, tgt, lens), os.path.join(OUT, '%s_%s.png' % (VER, k)))


main()
