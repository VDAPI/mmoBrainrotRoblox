"""Krucze Pole v03 (swiat.krucze-pole): the Crows' Field as a blighted farm, a closed place with heights.

A sunken lane between dry-stone walls runs under two dead thorns into a threshing yard. Terraces of burnt grain stand 5-9
studs over it: the broken-backed barn to the north, a gutted tower mill on its knoll to the south. Ahead a colossal black
oak grips a carved crag; past it, over the Elite's ring of flattened grain, a 48-stud scarecrow stoops in a mantle of crow
feathers, small ones bowing to it. No crows (they are the monsters), no crossed timbers, nothing hanging.

Units: 1 Blender unit = 1 stud; the origin and frame of v02 (Data/WorldModels crow_field, rot 0). The heights are this
file's `gz`; the terrain (Data/Lands/CrowGround, `v03_teren.json`) is let down just under the model's soil. The solids are
written beside it (`v03_kolizja.json`, read by tools/kit/world_models.py). The way in comes from -X.

    /tmp/bpyenv/bin/python build_v03.py [--ver v03] [--out DIR]
"""
import json
import math
import os
import random
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build as B  # noqa: E402
import build_v02 as V  # noqa: E402

place, scaled, tri, quadf, poly, box, beam, limb, cyl, rock, blob, hull, tube, rings = (
    B.place, B.scaled, B.tri, B.quadf, B.poly, B.box, B.beam, B.limb, B.cyl, B.rock, B.blob, B.hull, B.tube, B.rings)
lerp, smooth = B.lerp, B.smooth
VER = B.arg('--ver', 'v03')
TAU = 2 * math.pi

NEW = {
    # soil: trodden and pale where one fights (dark crows stand out), burnt and dark under the grain
    'udept': '#92816A', 'udept2': '#887760', 'udept3': '#9A8972', 'gleba': '#5A4D40', 'gleba2': '#4A4037', 'gleba3': '#665645', 'spekana': '#3C342E',
    'sucha': '#7C7550', 'sucha2': '#6D6A48', 'sucha3': '#8A7F58', 'skraj': '#66754A', 'zbocze': '#66593F',
    # burnt grain, dead straw
    'zwegl': '#332E2D', 'zwegl2': '#4C4038', 'zwegl3': '#6B573E', 'niedopal': '#A9864C', 'sloma': '#A48A54', 'sloma2': '#8A7449', 'sloma3': '#6E5B3F',
    # the oak
    'kora': '#473F43', 'kora2': '#332D32', 'kora3': '#5A5054', 'drzazga': '#A98C68', 'dziupla': '#141013',
    # carved rock
    'skala': '#686A72', 'skala2': '#4F5159', 'skala3': '#85868A', 'skala4': '#3E4047', 'mech': '#5C6340',
    # dry-stone walls, the mill
    'mur': '#8A8276', 'mur2': '#6F685F', 'mur3': '#A0978A', 'mur_c': '#37322E', 'mur_m': '#6A6B50', 'sadza': '#4C4642', 'cierniak': '#35312C', 'cierniak2': '#443D34', 'cierniak3': '#514A38', 'bloto': '#40372F', 'plyta': '#8D867B', 'plyta2': '#79736A',
    'gont': '#453E48', 'gont2': '#574D55', 'belka': '#42352B', 'deska': '#75624D', 'deska2': '#8A745B', 'deska3': '#5B4B3C',
    'cien': '#1B1716', 'zelazo': '#4B4745', 'rdza': '#5F4335', 'lina': '#9A8459', 'plotno': '#8C8371',
    'p_plaszcz': '#3F3B45', 'p_plaszcz2': '#312E38', 'p_wino': '#5A3640', 'p_rdza': '#74452F', 'worek': '#B09A74', 'worek2': '#94805D', 'szew': '#231B18',
    'pioro': '#20212E', 'pioro2': '#343A52', 'pioro3': '#4B5673', 'slad': '#51453A', 'ciern': '#3F3734', 'ciern2': '#544A44',
}
for d in (B.PAL, B.ALLPAL):
    d.update(NEW)
B.ROUGH.update({'pioro': 0.45, 'pioro2': 0.4, 'pioro3': 0.4, 'zelazo': 0.55, 'rdza': 0.7})
B.METAL.update({'zelazo': 0.5})

R = random.Random(303)
COL = []        # solids: ['bar', a, b, half, [z0, z1]] (no longer than a -> b) | ['cyl', c, r, [z0, z1]]
KEEP = [(80, 82, 9)]       # x, y, r: what herds walk round (first: the generator's abandoned cart, Logic/LandCrows)


def solid_seg(a, b, half, z0, z1):
    COL.append(['bar', [round(a[0], 2), round(a[1], 2)], [round(b[0], 2), round(b[1], 2)], round(half, 2), [round(z0, 1), round(z1, 1)]])


def solid_cyl(x, y, r, z0, z1):
    COL.append(['cyl', [round(x, 2), round(y, 2)], round(r, 2), [round(z0, 1), round(z1, 1)]])


# ---------------------------------------------------------------- the plan
YARD, ARENA = (-28.0, 3.0, 27.0), (58.0, -50.0, 26.0)
POSTS = [(-68.0, 76.0, 16.0), (92.0, 47.0, 15.0), (-80.0, -70.0, 14.0)]    # boars, bandits, boars
SPOTS = [YARD, ARENA] + POSTS
TOR, TORZ, TORR = (46.0, 24.0), 15.0, 27.0
MILL, MILLZ = (-3.0, -67.0), 11.0
BARN, BARNZ = (-13.0, 63.0), 8.0
GIANT, GIANTZ = (95.0, -64.0), 8.0
LANE = [(-122, -1.5), (-97, -1.5), (-72, -0.5), (-50, 1)]
WALL = 'w'
ROAD = [(-135, -160), (-126, -102), (-108, 24), (-81, 160)]      # the map's own road past the lane's mouth (millvale road 12)
# plateaus: level, corners counter-clockwise, per edge (from corner i to i + 1): how it falls
PLATEAUS = [
    (7.0, [(-97, -15), (-104, -40), (-102, -78), (-88, -102), (-40, -112), (8, -104), (24, -84), (27, -64), (19, -49), (4, -40), (-11, -34.5), (-26, -31.5), (-40, -28.5), (-50, -22.5), (-57, -15.5)],
     [22, 26, 26, 24, 24, 20, 13, 11, 9, WALL, WALL, WALL, WALL, WALL, WALL]),
    (MILLZ, [(-22, -62), (-20, -80), (-4, -88), (13, -80), (15, -62), (6, -50), (-12, -49)], [9, 9, 9, 9, 8, 6, 6]),
    (8.0, [(-97, 12), (-58, 13), (-51, 22), (-42, 31), (-28, 35), (-13, 35.5), (1, 37), (11, 46), (14, 62), (8, 86), (-12, 102), (-52, 110), (-86, 100), (-96, 68), (-100, 36)],
     [WALL, WALL, WALL, WALL, WALL, WALL, WALL, 12, 13, 20, 24, 24, 26, 26, 22]),
    # the rampart round the Elite's ring
    (8.0, [(37, -73), (43, -98), (72, -110), (110, -96), (126, -66), (118, -32), (90, -30), (88.5, -46), (85.5, -61), (76, -73.5), (64, -80), (50, -79)],
     [12, 22, 24, 24, 24, 16, WALL, WALL, WALL, WALL, WALL, WALL]),
    (4.0, [(76, 6), (112, 2), (134, 26), (134, 68), (112, 94), (70, 90), (62, 66), (74, 44)], [14, 20, 24, 24, 24, 18, 13, 12]),
]
# cuts through the edges: points (x, y, z), half width
RAMPS = [
    ([(-34, -9, 0.0), (-45, -16, 0.5), (-66, -44, 7.0)], 9.5),
    ([(-38, 14, 0.0), (-48, 23, 0.7), (-64, 57, 8.0)], 9.5),
]


def seg_dt(x, y, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = min(1.0, max(0.0, ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(x - a[0] - t * dx, y - a[1] - t * dy), t


def inside(P, x, y):
    c = False
    for i in range(len(P)):
        (x0, y0), (x1, y1) = P[i - 1], P[i]
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            c = not c
    return c


def rim_at(x, y):
    """0 in the middle of the place, 1 at its ragged outline."""
    a = math.atan2((y + 2) / 112.0, (x - 14) / 124.0)
    q = 1 + 0.035 * math.sin(3 * a + 1) + 0.03 * math.sin(7 * a) + 0.02 * math.sin(13 * a + 2)
    r = (abs((x - 14) / 124.0) ** 3 + abs((y + 2) / 112.0) ** 3) ** (1 / 3) / q
    return max(r, 1.13 - road_d(x, y) / 40)


def road_d(x, y):
    return min(seg_dt(x, y, a, b)[0] for a, b in zip(ROAD, ROAD[1:]))


def ramp_near(x, y):
    best = (99.0, 0.0, 1.0)
    for P, half in RAMPS:
        for a, b in zip(P, P[1:]):
            d, t = seg_dt(x, y, a, b)
            if d - half < best[0]:
                best = (d - half, lerp(a[2], b[2], t), half)
    return best


def gz(x, y, terrain=False):
    """The ground's height. terrain: the drops at the walls stand 4 studs behind their faces, so the drawn slope (one voxel
    wide) stays inside them."""
    w = 1 - smooth(0.74, 1.0, rim_at(x, y))
    h = ORG_H(x, y) if w < 1 else 0.0
    h = h * (1 - w) + 0.5 * w * (V.noise(x, y, 19, 4) - 0.5) * smooth(0, 14, spot_d(x, y))
    for lev, P, E in PLATEAUS:
        if inside(P, x, y):
            t = 1.0
            for i, e in enumerate(E):
                d, _ = seg_dt(x, y, P[i], P[(i + 1) % len(P)])
                t = min(t, (1.0 if d > (4.0 if terrain else 0.25) else 0.0) if e == WALL else smooth(0, 1, d / e))
            t *= 1 - smooth(0.82, 1.02, max(rim_at(x, y), 1.25 - road_d(x, y) / 40))
            h = lerp(h, lev + 0.7 * (V.noise(x, y, 15, 9) - 0.5) * smooth(0, 10, spot_d(x, y)), t)
    d, z, _ = ramp_near(x, y)
    if d < 7:
        h = lerp(z, h, smooth(0, 7, d))
    return h


def spot_d(x, y):
    return min(math.hypot(x - a, y - b) - r for a, b, r in SPOTS)


ORG_H = V.H
SHEET = None


def soil(x, y):
    """The model's own soil at (x, y) (its mesh once built)."""
    if SHEET is not None:
        hit = SHEET.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)))[0]
        if hit is not None:
            return hit.z
    return gz(x, y)


# ---------------------------------------------------------------- the ground
FIELDS = [  # corners, turn of the rows: burnt grain
    ([(-96, -20), (-64, -21), (-56, -40), (-30, -38), (-28, -92), (-62, -104), (-92, -92), (-100, -60)], 0.32),
    ([(-96, 18), (-62, 18), (-58, 40), (-46, 44), (-42, 96), (-60, 104), (-90, 94), (-100, 60)], -0.4),
    ([(78, 10), (112, 6), (130, 30), (128, 66), (108, 90), (74, 84), (68, 66), (78, 40)], 1.2),
    ([(44, -84), (64, -86), (84, -80), (92, -92), (76, -106), (48, -98)], 0.15),
    ([(14, 66), (40, 62), (62, 72), (58, 96), (20, 100), (10, 88)], 0.1),
]
TRACKS = [([(-3, -8), (18, -21), (38, -36)], 8.0), ([(66, -26), (78, -8), (84, 14), (90, 34)], 5.0), ([(-63, 56), (-66, 66)], 7.0), ([(-66, -44), (-74, -58)], 7.0),
          ([(-46, 72), (-34, 80), (-12, 84)], 4.0)]


def pale(x, y):
    """How far from the trodden ground (negative: on it)."""
    d = spot_d(x, y)
    for P, w in TRACKS + [(LANE, 11.0)]:
        for a, b in zip(P, P[1:]):
            d = min(d, seg_dt(x, y, a, b)[0] - w)
    return min(d, ramp_near(x, y)[0] + 1.5)


def field_at(x, y):
    return next((k for k, (P, _) in enumerate(FIELDS) if inside(P, x, y)), None)


def wall_runs():
    """The walls' faces: (a, b, top, low) pieces of about 5.5 studs, with the ground on their right (outside) low."""
    out = []
    for lev, P, E in PLATEAUS:
        chain = []
        n = len(P)
        for i, e in enumerate(E):
            if e != WALL:
                continue
            a, b = Vector(P[i]), Vector(P[(i + 1) % n])
            m = max(1, round((b - a).length / 5.5))
            for k in range(m):
                p, q = a.lerp(b, k / m), a.lerp(b, (k + 1) / m)
                chain.append((p, q, lev))
        out.append(chain)
    return out


def ground():
    global SHEET
    pts, line = [], []
    for chain in wall_runs():
        for p, q, lev in chain:
            d = (q - p).normalized()
            nrm = Vector((-d.y, d.x))       # inwards (counter-clockwise corners)
            for s in (0, 0.5):
                c = p.lerp(q, s)
                line.append(c)
                pts += [c - nrm * 0.1, c + nrm * 0.6]
    rr = random.Random(8)
    step = 8.1
    for j in range(-17, 18):
        for i in range(-17, 20):
            x, y = (i + 0.5 * (j % 2)) * step + rr.uniform(-1.7, 1.7), j * step * 0.9 + rr.uniform(-1.6, 1.6)
            if rim_at(x, y) < 1.06 and all((c.x - x) ** 2 + (c.y - y) ** 2 > 12 for c in line):
                pts.append(Vector((x, y)))
    vs, _, faces, *_ = delaunay_2d_cdt([Vector(p) for p in pts], [], [], 0, 1e-4)
    Z = []
    for v in vs:
        r = rim_at(v.x, v.y)
        Z.append(gz(v.x, v.y) + (0.03 if r < 0.97 else -0.55))
    B.G = 'ziemia'
    T3 = []
    for f in faces:
        p = [Vector((vs[i].x, vs[i].y, Z[i])) for i in f]
        c = (p[0] + p[1] + p[2]) / 3
        if max((p[i] - p[i - 1]).xy.length for i in range(3)) > 18 or min(rim_at(q.x, q.y) for q in p) > 0.97:
            continue
        n = (p[1] - p[0]).cross(p[2] - p[0])
        if n.z < 0:
            p = [p[0], p[2], p[1]]
            n = -n
        n.normalize()
        k, q = V.noise(c.x, c.y, 10, 21), V.noise(c.x, c.y, 5, 22)
        d, r = pale(c.x, c.y), rim_at(c.x, c.y)
        fd = field_at(c.x, c.y)
        if n.z < 0.35:
            m = 'spekana'
        elif d < -3 + 4 * (q - 0.5):
            m = 'udept3' if k > 0.66 else 'udept' if q > 0.36 else 'udept2'
        elif d < 3.5 + 6 * (q - 0.5):
            m = 'udept2' if k > 0.45 else 'gleba3'
        elif r > 0.93:
            m = 'skraj' if k > 0.3 else 'sucha2'
        elif n.z < 0.88:
            m = 'zbocze' if k > 0.45 else 'gleba3'
        elif fd is not None:
            m = 'gleba2' if k > 0.6 else 'gleba' if q > 0.4 else 'spekana' if k < 0.25 else 'gleba2'
        else:
            m = ('sucha' if k > 0.55 else 'sucha2') if q > 0.3 else 'sucha3' if k > 0.5 else 'gleba3'
        tri(m, *p)
        T3.append(p)
    flat = [v for t in T3 for v in t]
    SHEET = BVHTree.FromPolygons(flat, [(i, i + 1, i + 2) for i in range(0, len(flat), 3)])


def behind_wall(x, y):
    """Within the stones of a wall or the solid earth behind it."""
    for p, q in STAND:
        d = q - p
        L = d.length
        d /= L
        u, v = (x - p.x) * d.x + (y - p.y) * d.y, -(x - p.x) * d.y + (y - p.y) * d.x
        if -0.6 < u < L + 0.6 and -0.8 < v < 6.4:
            return True
    return False


STAND = []      # the walls' pieces that stand (their ends)


def terrain():
    """The drawn ground (4-stud nodes) just under the soil's mesh; past it the ground itself."""
    st, x0, y0, nx, ny = 4, -188, -148, 95, 75
    z = [[0.0] * nx for _ in range(ny)]
    on = [[False] * nx for _ in range(ny)]
    for j in range(ny):
        for i in range(nx):
            x, y = x0 + i * st, y0 + j * st
            g = gz(x, y, True)
            hit = SHEET.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)))[0]
            on[j][i] = hit is not None and rim_at(x, y) < 0.965
            z[j][i] = (min(g, hit.z) if behind_wall(x, y) else hit.z) - 0.12 if on[j][i] else g
    low = [row[:] for row in z]
    for _ in range(14):
        for j in range(ny - 1):
            for i in range(nx - 1):
                four = ((j, i), (j, i + 1), (j + 1, i), (j + 1, i + 1))
                if not all(on[a][b] for a, b in four):
                    continue
                q = [z[a][b] for a, b in four]
                steep = max(q) - min(q) > 2.6
                over = 0.0
                for u in (0.1, 0.35, 0.65, 0.9):
                    for v in (0.1, 0.35, 0.65, 0.9):
                        hit = SHEET.ray_cast(Vector((x0 + (i + u) * st, y0 + (j + v) * st, 60)), Vector((0, 0, -1)))[0]
                        if steep and behind_wall(x0 + (i + u) * st, y0 + (j + v) * st):
                            continue
                        if hit is not None and (steep or hit.z > min(q) - 1):
                            over = max(over, (q[0] * (1 - u) + q[1] * u) * (1 - v) + (q[2] * (1 - u) + q[3] * u) * v - hit.z)
                if over > -0.05:
                    for a, b in four:
                        if not steep or z[a][b] > min(q) + 0.8:
                            z[a][b] = max(low[a][b] - (2.6 if steep else 0.25), z[a][b] - (over + 0.06) * 0.5)
    poke = {}
    for j in range(ny - 1):
        for i in range(nx - 1):
            for u, v in ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75), (0.5, 0.5)):
                x, y = x0 + (i + u) * st, y0 + (j + v) * st
                hit = SHEET.ray_cast(Vector((x, y, 60)), Vector((0, 0, -1)))[0]
                if hit is not None and rim_at(x, y) < 0.95 and not behind_wall(x, y):
                    over = (z[j][i] * (1 - u) + z[j][i + 1] * u) * (1 - v) + (z[j + 1][i] * (1 - u) + z[j + 1][i + 1] * u) * v - hit.z
                    if over > 0.02:
                        poke[round(x), round(y)] = round(over, 1)
    print('TERRAIN THROUGH THE SOIL', len(poke), sorted(poke.items(), key=lambda k: -k[1])[:14])
    # (a node on the model's (x, y) is the land's (-x, y): the rows run from the largest model x)
    H = [[round(z[j][nx - 1 - i] + 0.28, 1) for i in range(nx)] for j in range(ny)]
    with open(os.path.join(B.OUT, VER + '_teren.json'), 'w') as fh:
        json.dump({'x': -(x0 + (nx - 1) * st), 'z': y0, 'step': st, 'nx': nx, 'heights': [v for r in H for v in r],
                   'model': {'x': x0, 'y': y0, 'z': [[round(v, 2) for v in r] for r in z]}}, fh)
    return z, st, x0, y0


def footing(H, st, x0, y0):
    """Low boxes where the soil lies well over the drawn ground beside the walls (the terrain's slope is wider than theirs), so
    nobody wades in it. H: the terrain's heights by row and column."""
    walls_ = list(COL)

    def carried(x, y):
        """The top of what stands solid at (x, y)."""
        top = -99.0
        for k, *c in walls_:
            if k == 'cyl':
                on = math.hypot(x - c[0][0], y - c[0][1]) < c[1]
            else:
                (ax, ay), (bx, by), half = c[:3]
                L = math.hypot(bx - ax, by - ay)
                u, v = ((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / L, ((y - ay) * (bx - ax) - (x - ax) * (by - ay)) / L
                on = -0.2 < u < L + 0.2 and abs(v) < half
            if on:
                top = max(top, c[-1][1])
        return top
    s, n = 1.25, 0
    near = [((p + q) / 2) for p, q in STAND]
    for j in range(-90, 90):
        row = []
        for i in range(-100, 108):
            x, y = (i + 0.5) * s, (j + 0.5) * s
            top = None
            if rim_at(x, y) < 0.95 and any((c.x - x) ** 2 + (c.y - y) ** 2 < 625 for c in near):
                u, v = (x - x0) / st, (y - y0) / st
                a, b = int(u), int(v)
                u, v = u - a, v - b
                g = (H[b][a] * (1 - u) + H[b][a + 1] * u) * (1 - v) + (H[b + 1][a] * (1 - u) + H[b + 1][a + 1] * u) * v
                g = max(g, carried(x, y))
                z = min(soil(x + dx, y + dy) for dx in (-0.4, 0, 0.4) for dy in (-0.4, 0, 0.4))
                if soil(x, y) - g > 0.9 and z > g + 0.4:
                    top = round(z * 2) / 2
            row.append((x, top, y))
        i = 0
        while i < len(row):
            x, top, y = row[i]
            k = i
            while top is not None and k + 1 < len(row) and row[k + 1][1] == top:
                k += 1
            if top is not None:
                solid_seg((x - s / 2, y), (row[k][0] + s / 2, y), s / 2, top - 3, top)
                n += 1
            i = k + 1
    print('FOOTING', n)


# ---------------------------------------------------------------- dry-stone walls
def stone(m, c, s, rot, rr, j=0.12, skip=(), roll=0.0):
    """A squared field stone: six faces, its corners knocked about."""
    M = Matrix.Translation(Vector(c)) @ Matrix.Rotation(rot, 4, 'Z') @ Matrix.Rotation(roll, 4, 'Y')
    v = [M @ Vector((sx * s[0] / 2 * (1 - rr.uniform(0, j)), sy * s[1] / 2 * (1 - rr.uniform(0, j)), sz * s[2] / 2 * (1 - rr.uniform(0, j))))
         for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for k, f in enumerate(B.CUBE_F):
        if k not in skip:
            quadf(m, *[v[i] for i in f])


def walls():
    rr = random.Random(17)
    for w, chain in enumerate(wall_runs()):
        B.G = 'mur_%d' % w
        fallen = 0
        for k, (p, q, lev) in enumerate(chain):
            c = (p + q) / 2
            if ramp_near(c.x, c.y)[0] < 1.0:
                continue
            d = (q - p).normalized()
            nrm = Vector((-d.y, d.x))
            L = (q - p).length
            rot = math.atan2(d.y, d.x)
            f0 = min(gz(*(p - nrm * 1.5)), gz(*(q - nrm * 1.5))) - 0.3
            t0, t1 = gz(*(p + nrm * 1.2)), gz(*(q + nrm * 1.2))
            top = (t0 + t1) / 2
            if top - f0 < 1.2:
                continue
            STAND.append((p, q))
            # the dark earth core behind the stones, a turf lip behind the coping
            a, b = p - nrm * 0.2, q - nrm * 0.2
            quadf('mur_c', (a.x, a.y, f0), (b.x, b.y, f0), (b.x, b.y, top + 0.2), (a.x, a.y, top + 0.2))
            broken = rr.random() < 0.13 and k - fallen > 3
            n = max(1, round((top - f0) / 2.3))
            h = (top - f0) / n
            for r in range(n - (1 if broken else 0)):
                u = -L / 2 - (0.9 if r % 2 else 0)
                while u < L / 2 - 0.4:
                    l = min(rr.uniform(1.9, 4.9), L / 2 + 0.6 - u)
                    o = c + d * (u + l / 2) - nrm * (0.35 + (n - r) * 0.13 + rr.uniform(-0.22, 0.22))
                    stone(rr.choice(('mur', 'mur2', 'mur', 'mur3', 'mur2', 'mur2', 'mur_m')), (o.x, o.y, f0 + (r + 0.5) * h + rr.uniform(-0.12, 0.12)), (l - 0.1, 1.9, h * rr.uniform(1.0, 1.16)), rot + rr.uniform(-0.11, 0.11), rr, 0.24, (4,), rr.uniform(-0.09, 0.09))
                    u += l
            if broken:
                fallen = k
                for i in range(5):
                    o = c + d * rr.uniform(-2.5, 2.5) - nrm * rr.uniform(1.6, 4.2)
                    s = rr.uniform(0.8, 1.7)
                    stone(rr.choice(('mur', 'mur2', 'mur3')), (o.x, o.y, gz(o.x, o.y) + s * 0.3), (s * 1.5, s, s * 0.9), rr.uniform(0, 3), rr, 0.25)
            else:
                u = -L / 2
                while u < L / 2 - 0.5:
                    l = min(rr.uniform(1.6, 3.4), L / 2 + 0.3 - u)
                    o = c + d * (u + l / 2) + nrm * rr.uniform(0.0, 0.3)
                    stone('mur3' if rr.random() < 0.35 else 'plyta2', (o.x, o.y, top + 0.55 + rr.uniform(-0.1, 0.15)), (l - 0.1, 2.5, 1.0 + rr.uniform(-0.15, 0.6)), rot + rr.uniform(-0.16, 0.16), rr, 0.22, (0,), rr.uniform(-0.12, 0.12))
                    u += l
            o0, o1 = p + nrm * 2.9, q + nrm * 2.9
            solid_seg(o0, o1, 3.6, f0 - 1, top + 0.1)
            if not broken:
                solid_seg(p + nrm * 0.1, q + nrm * 0.1, 1.2, top, top + 1.1)
        for p, q, lev in chain[1::3]:
            c = (p + q) / 2
            if ramp_near(c.x, c.y)[0] > 1:
                d = (q - p).normalized()
                KEEP.append((c.x - d.y * 2.5, c.y + d.x * 2.5, 9))


# ---------------------------------------------------------------- the crag: three tiers of split blocks, the way up
A0, A1 = math.radians(330), math.radians(196)      # the path's foot and its end before the hollow (clockwise)


def way_at(t):
    a = lerp(A0, A1, t)
    r = lerp(27.0, 15.5, smooth(0, 1, t) * 0.5 + t * 0.5)
    return TOR[0] + r * math.cos(a), TOR[1] + r * math.sin(a), lerp(-0.1, TORZ, min(1, t / 0.93)), r


def tor():
    rr = random.Random(5)
    B.G = 'skala'
    cx, cy = TOR
    tiers = [(-1.2, 5.6, 25.2, 1.9), (1.6, 10.8, 20.4, 1.5), (6.4, TORZ, 15.6, 1.2)]
    for q, (z0, z1, rad, bat) in enumerate(tiers):
        n = (15, 12, 9)[q]
        cut = [i / n * TAU + rr.uniform(-0.09, 0.09) for i in range(n)]
        blocks = []
        for i in range(n):
            a, b = cut[i], cut[(i + 1) % n] + (TAU if i == n - 1 else 0)
            r = rad + rr.uniform(-2.0, 2.6)
            top = z1 + (rr.uniform(-2.6, 2.2) if q < 2 else rr.uniform(-0.25, 0.05))
            for k in range(5):      # behind the way: the rock steps back
                aa = lerp(a, b, k / 4) % TAU
                t = (A0 - aa) / (A0 - A1)
                if -0.03 <= t <= 1.03:
                    x, y, z, rw = way_at(min(1, max(0, t)))
                    if top > z + 0.3:
                        r = min(r, rw - 3.7)
            blocks.append((a, b, r, top, rr.randrange(3)))
        P = lambda a, r, z: Vector((cx + r * math.cos(a), cy + r * math.sin(a), z))  # noqa: E731
        ring = []
        for a, b, r, top, c in blocks:
            g = lerp(z0, top, rr.uniform(0.42, 0.62))     # the split bed
            prof = [(r + bat, z0), (r + bat * 0.45, g - 0.35), (r - 0.5, g), (r + bat * 0.3, g + 0.4), (r - 0.1, top - 0.8), (r - 1.1, top), (min(r - 2, tiers[q][2] - 7), top + 0.35)]
            if rr.random() < 0.55:      # a whole block: no bed across it
                prof[1], prof[2], prof[3] = (r + bat * 0.7, g - 1.0), (r + bat * 0.4, g), (r + bat * 0.15, g + 0.9)
                c += 3
            sl, tl = rr.uniform(-0.9, 0.9), rr.uniform(-0.8, 0.8) if q < 2 else 0.0        # it leans, its bed dips
            ring.append(([P(a + 0.012, pr + sl, pz + tl * (k > 0)) for k, (pr, pz) in enumerate(prof)], c))
            ring.append(([P(b - 0.012, pr - sl, pz - tl * (k > 0)) for k, (pr, pz) in enumerate(prof)], c))
        for i in range(len(ring)):
            (L0, c), (L1, _) = ring[i], ring[(i + 1) % len(ring)]
            for k in range(6):
                if i % 2:
                    m = 'skala4'
                else:
                    w = c % 3
                    m = (('skala', 'skala2', 'skala')[w], ('skala', 'skala2', 'skala')[w], 'skala4' if c < 3 else 'skala2', ('skala3', 'skala', 'skala')[w], 'skala3', 'mech' if (w + q) % 3 == 0 else 'skala3')[k]
                quadf(m, L0[k], L1[k], L1[k + 1], L0[k + 1])
    cyl('skala4', (cx, cy, -1), 18.5, 6, 9, 17)     # the dark heart behind the joints
    cyl('skala4', (cx, cy, 4.9), 15.5, 6, 9, 13.5)
    cyl('skala', (cx, cy, TORZ - 3), 12.5, 3.0, 11, 12.0)
    # the way: worn slabs between rough kerbs, its outer face down to the field
    B.G = 'sciezka_skala'
    n = 22
    S = []
    for i in range(n + 1):
        x, y, z, r = way_at(i / n)
        u = Vector((x - cx, y - cy, 0)).normalized()
        c = Vector((x, y, z))
        j = rr.uniform(-0.35, 0.35)
        foot = -1.2
        S.append((c - u * 4.6 + Vector((0, 0, 0.5)), c - u * 3.0, c + u * (3.0 + j * 0.5), c + u * (3.7 + j) - Vector((0, 0, 0.6)),
                  Vector((*(c + u * (4.4 + j + 0.12 * max(0, z))).xy, lerp(z - 1, foot, 0.5))), Vector((*(c + u * (4.9 + j + 0.2 * max(0, z))).xy, foot))))
    for i in range(n):
        a, b = S[i], S[i + 1]
        cols = ('skala2', 'udept2' if i % 3 else 'plyta', 'skala3', 'skala' if i % 3 else 'skala2', 'skala2' if i % 2 else 'skala')
        for k in range(5):
            quadf(cols[k], a[k], b[k], b[k + 1], a[k + 1])
    a = S[-1]
    for k in range(1, 5):
        tri('skala2', a[k], Vector((*a[0].xy, -1.2)), a[k + 1])
    way = [way_at(i / 8)[:3] for i in range(9)]
    for i in range(3, 22, 3):       # kerb stones
        x, y, z, r = way_at((i + 0.5) / n)
        u = Vector((x - cx, y - cy, 0)).normalized()
        o = Vector((x, y, z)) + u * 3.6
        rock(('skala', 'skala3')[i % 2], (o.x, o.y, o.z + 0.2), (1.2, 1.0, 1.0), 60 + i, 8, 0.4)
    # fallen blocks round the foot
    for k in range(13):
        a = k / 13 * TAU + rr.uniform(-0.2, 0.2)
        if min(abs(a - (A0 - 0.05)), abs(a - A0)) < 0.45 or 3.3 < a < 5.0:
            continue
        r = rr.uniform(28.0, 31.0)
        x, y = cx + r * math.cos(a), cy + r * math.sin(a)
        s = rr.uniform(1.2, 2.8)
        if spot_d(x, y) > s + 1:
            stone(('skala', 'skala2', 'skala3')[k % 3], (x, y, soil(x, y) + s * 0.4), (s * 1.6, s * 1.2, s * 1.2), rr.uniform(0, 3), rr, 0.3)
            solid_cyl(x, y, s * 0.75, soil(x, y) - 1, soil(x, y) + s)
    solid_cyl(cx, cy, 14.5, -1, TORZ - 0.2)     # its hollow heart
    KEEP.append((cx, cy, 32))
    return way


# ---------------------------------------------------------------- the oak
def bez(P, t):
    P = [Vector(p) for p in P]
    while len(P) > 1:
        P = [a.lerp(b, t) for a, b in zip(P, P[1:])]
    return P[0]


def bough(p, d, L, r, n, rr, mats, lift=0.35, hook=0.5):
    """A crooked limb from p along d: returns its points and radii."""
    d = Vector(d).normalized()
    if n == 2:      # a twig: a bare spike of three faces
        t, o = Vector(p) + (d + Vector((0, 0, lift * 0.4))).normalized() * L, d.orthogonal().normalized()
        q = [Vector(p) + Matrix.Rotation(k * TAU / 3, 3, d) @ o * r for k in range(3)]
        for k in range(3):
            tri(mats[k % len(mats)], q[k], q[(k + 1) % 3], t)
        return None, None
    P, rad = [Vector(p)], [r]
    cur = d.copy()
    for i in range(n):
        side = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.6, 0.8) + lift * (1 - i / n) - hook * (i / n) ** 2))
        cur = (cur + side * 0.42).normalized()
        P.append(P[-1] + cur * (L / n) * rr.uniform(0.85, 1.15))
        rad.append(r * (1 - (i + 1) / n) ** 0.85 + 0.12)
    m = lambda i, j: mats[(i * 2 + j) % len(mats)]  # noqa: E731
    tube(m, P, rad, 7 if r > 2.4 else 5 if r > 1.1 else 4 if r > 0.55 else 3, tip=True, wob=0.09, seed=rr.randrange(999))
    return P, rad


OAKN = []       # the crown's arms (points, radii): the nests sit on them


def oak():
    rr = random.Random(12)
    cx, cy = TOR
    bark = ('kora', 'kora2', 'kora', 'kora3')
    B.G = 'dab_pien'
    z = TORZ
    P = [(cx, cy, z - 1.5), (cx + 0.3, cy, z + 3), (cx + 0.4, cy + 0.4, z + 9), (cx - 0.6, cy + 0.8, z + 16), (cx - 2.6, cy + 0.6, z + 23), (cx - 3.4, cy + 0.2, z + 28)]
    ns = 18
    tube(lambda i, j: 'kora2' if j % 2 else ('kora' if (j // 2 + i) % 3 else 'kora3'), P, [11.2, 8.6, 6.9, 6.3, 7.2, 5.0], ns, wob=0.03, seed=3,
         flute=lambda a, i: 1.0 + (0.11 if round(a / TAU * ns) % 2 == 0 else -0.10) + 0.05 * math.sin(3 * a))
    # roots gripping the rock, down to the field
    B.G = 'dab_korzenie'
    for k, (a, far, w) in enumerate(((3.05, 28, 2.6), (2.35, 27.5, 2.2), (1.6, 27, 2.0), (0.85, 28, 2.4), (0.1, 27, 1.9), (-0.45, 27, 2.0), (3.75, 19.5, 1.9), (4.5, 16.5, 1.6))):
        u = lambda ang, r, zz: (cx + r * math.cos(ang), cy + r * math.sin(ang), zz)  # noqa: E731
        j = rr.uniform(-0.12, 0.12)
        if far > 20:
            Q = [u(a, 7, z + 4.0), u(a + j, 12, z + 1.6), u(a + j * 2, 16.8, z - 1.6), u(a + j * 2, 20.4, 9.2), u(a - j, 23.4, 5.4), u(a - j * 2, far - 0.6, 1.2), u(a - j * 2, far + 5, -0.8)]
            tube(lambda i, q: bark[(i + q) % 4], Q, [w * 1.3, w * 1.1, w, w * 0.85, w * 0.8, w * 0.6, 0.2], 6, tip=True, wob=0.1, seed=k)
        else:
            Q = [u(a, 7, z + 4.0), u(a + j, 11, z + 1.4), u(a + j, far - 2, z - 0.2), u(a, far, z - 2.5)]
            tube(lambda i, q: bark[(i + q) % 4], Q, [w * 1.2, w, w * 0.7, 0.2], 5, tip=True, wob=0.1, seed=k)
    # the crown: great arms like claws, swept over the yard
    c0 = Vector(P[4])
    arms = [((-1.0, -0.22, 0.30), 58, 4.0), ((-0.62, 0.9, 0.36), 50, 3.5), ((-0.25, -1.0, 0.40), 50, 3.5), ((0.6, 0.75, 0.5), 46, 3.3), ((1.0, -0.4, 0.42), 48, 3.4), ((-0.25, 0.05, 1.3), 46, 3.7)]
    for k, (d, L, r) in enumerate(arms):
        B.G = 'dab_konary'
        d = Vector(d).normalized()
        s = c0 + Vector((d.x * 2.6, d.y * 2.6, rr.uniform(-2, 3)))
        Q, rad = bough(s, d, L, r, 6, rr, bark, 0.5, 0.55)
        OAKN.append((Q, rad))
        for i in range(1, 6):
            for w in range(1 + (i in (1, 3))):
                B.G = 'dab_galezie'
                dd = (Q[i + 1] - Q[i]).normalized() if i < 6 else d
                sd = dd.cross(Vector((0, 0, 1))).normalized() * (1 if (i + w) % 2 else -1)
                e = (dd * 0.7 + sd * rr.uniform(0.7, 1.1) + Vector((0, 0, rr.uniform(-0.1, 0.8)))).normalized()
                l2 = L * rr.uniform(0.26, 0.42) * (1.15 - i * 0.1)
                Q2, r2 = bough(Q[i], e, l2, rad[i] * 0.6, 4, rr, bark, 0.3, 0.9)
                for t in (2, 3) if i % 2 else (2,):
                    e2 = ((Q2[t + 1] - Q2[t]).normalized() + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.4, 0.8)))).normalized()
                    bough(Q2[t], e2, l2 * rr.uniform(0.35, 0.55), max(0.2, r2[t] * 0.6), 2, rr, ('kora2', 'kora'), 0.2, 0.5)
    # a torn arm on the right, pale splinters
    B.G = 'dab_konary'
    e = Vector((cx + 8.5, cy - 8.0, z + 15))
    tube(lambda i, q: bark[(i + q) % 4], [(cx + 2.5, cy - 3, z + 12), (cx + 6, cy - 5.8, z + 13), e], [3.0, 2.5, 2.2], 7, wob=0.08, seed=9)
    for k in range(6):
        a = k * 1.05
        o = e + Vector((0.9 * math.cos(a), 0.6, 0.9 * math.sin(a)))
        limb('drzazga', o, o + Vector((1.0, -1.0, 0.1)).normalized() * rr.uniform(2, 4.2) + Vector((0, 0, math.sin(a) * 0.6)), 0.7, 0, 3)
    # the hollow over the path's end: a tall dark mouth in a swollen lip, trinkets glinting in it
    B.G = 'dziupla'
    a = A1 + 0.05
    with place((cx + 0.4, cy + 0.4, z), rz=a + math.pi / 2):       # local -Y looks out along a
        n = 12
        lip = lambda k, s, y: Vector((s * 2.9 * math.sin(k / n * TAU) * (1.0 - 0.28 * math.cos(k / n * TAU)), y, 7.6 - s * 5.4 * math.cos(k / n * TAU) * -1))  # noqa: E731
        In, Mid, Out = [lip(k, 0.86, -7.9) for k in range(n)], [lip(k, 1.12, -8.9) for k in range(n)], [lip(k, 1.5, -6.2) for k in range(n)]
        for k in range(n):
            q = (k + 1) % n
            tri('dziupla', (0, -6.4, 7.6), In[q], In[k])
            quadf('kora3' if k % 2 else 'kora', In[k], In[q], Mid[q], Mid[k])
            quadf('kora2' if k % 3 else 'kora', Mid[k], Mid[q], Out[q], Out[k])
        for k in range(5):
            limb('drzazga' if k % 2 else 'kora3', (-1.6 + 0.8 * k, -8.2, 12.3 - abs(k - 2) * 0.7), (-1.4 + 0.75 * k, -8.6, 10.2 - (k % 2) * 0.9), 0.4, 0, 3)
        B.G = 'blyskotki'
        cyl('zloto', (0, -8.1, 2.2), 1.7, 1.0, 8, 0.6)
        for k in range(7):
            B.coin((-1.8 + 0.6 * k, -8.9 - 0.3 * (k % 2), 2.7 + 0.2 * (k % 3)), 0.5, (0.8, 0.3 * k, k))
        B.goblet((1.1, -8.8, 2.9), 1.0, (0.5, 0.3, 1), 'srebro')
        B.crown((-0.6, -8.7, 3.4), 1.1, (0.3, 0.2, 0))
        blob('klejnot', (0.5, -9.1, 3.1), (0.45, 0.45, 0.6), 3, 7)
        LIGHTS.append(tuple(B.XF @ Vector((0, -10.5, 6))))


LIGHTS = []


# ---------------------------------------------------------------- nests, feathers, tracks
def nest(c, r, seed, eggs=0, sticks=16, tilt=0.0):
    rr = random.Random(seed)
    n = 9
    with place(c, rz=rr.uniform(0, 6), rx=tilt):
        rg = lambda k, z, j=0.0: [Vector((r * k * (1 + rr.uniform(-j, j)) * math.cos(TAU * i / n), r * k * (1 + rr.uniform(-j, j)) * math.sin(TAU * i / n), z * r + r * rr.uniform(-j, j))) for i in range(n)]  # noqa: E731
        L = [rg(0.82, -0.18), rg(1.12, 0.16, 0.05), rg(1.02, 0.5, 0.06), rg(0.74, 0.46, 0.03), rg(0.5, 0.14)]
        rings(lambda i, j: 'dziupla' if i == 3 and j % 3 else ('patyk', 'patyk3', 'patyk2')[(i + j) % 3], L, True, False)
        poly('sloma3', L[-1])
        for k in range(sticks):
            a = k * 2.4
            z = r * rr.uniform(0.02, 0.5)
            q = r * rr.uniform(0.95, 1.1)
            o = Vector((q * math.cos(a), q * math.sin(a), z))
            d = Vector((-math.sin(a), math.cos(a), rr.uniform(-0.35, 0.45))) + Vector((math.cos(a), math.sin(a), 0)) * rr.uniform(-0.2, 0.7)
            l = r * rr.uniform(0.5, 0.95)
            limb(('patyk', 'patyk2', 'patyk3')[k % 3], o - d * l * 0.6, o + d * l, 0.06 * r + 0.08, 0.04, 3)
        for k in range(eggs):
            a = k * 2.2 + 0.5
            blob('jajo', (0.27 * r * math.cos(a), 0.27 * r * math.sin(a), 0.3 * r), (0.19 * r, 0.19 * r, 0.27 * r), k, 10, (0.5, 0.2, a))


def feather(p, d, up, L, seed, m=('pioro', 'pioro2'), back=False):
    """A giant crow feather from its quill p along d, its vane bent towards `up`. One sheet: the game draws both
    sides of it (tools/studio/sort_imports.luau)."""
    rr = random.Random(seed)
    d = Vector(d).normalized()
    up = (Vector(up) - d * Vector(up).dot(d)).normalized()
    s = d.cross(up)
    n = 5
    C = [Vector(p) + d * L * t + up * L * 0.16 * t * t for t in [i / n for i in range(n + 1)]]
    W = [0.0, 0.075, 0.125, 0.13, 0.1, 0.0]
    th = up * (0.012 * L)
    for i in range(n):
        for q, sg in enumerate((1, -1)):
            k = 1.0 if q else 0.72
            cut = 0.7 if (i + seed + q) % 4 == 0 else 1.0       # a notch torn in the vane
            a, b = C[i], C[i + 1]
            a1 = a + s * sg * W[i] * L * k + d * L * 0.045 * (i > 0)
            b1 = b + s * sg * W[i + 1] * L * k * cut + d * L * 0.045 * (i < n - 1)
            mm = m[1] if (i + q) % 2 else m[0]
            F = (a, b, b1, a1) if sg < 0 else (a, a1, b1, b)
            if i == 0:
                T = (a, b, b1) if sg < 0 else (a, b1, b)
                tri(mm, *[v + th for v in T])
                if back:
                    tri(m[0], *[v - th for v in reversed(T)])
            else:
                quadf(mm, *[v + th for v in F])
                if back:
                    quadf(m[0], *[v - th for v in reversed(F)])
    limb('pioro3', Vector(p) - d * L * 0.12, C[3], 0.018 * L, 0.008 * L, 3)


def track_print(x, y, a, s=1.0):
    """A crow's three-toed print pressed in the pale dust."""
    z = soil(x, y) + 0.05
    for k, (da, l) in enumerate(((0, 1.7), (0.55, 1.4), (-0.55, 1.4), (math.pi, 1.0))):
        d = Vector((math.cos(a + da), math.sin(a + da), 0))
        w = Vector((-d.y, d.x, 0)) * 0.24 * s
        o = Vector((x, y, z))
        t = o + d * l * s
        quadf('slad', o - w * 0.6, o + d * l * 0.6 * s - w, t, o + d * l * 0.6 * s + w)


def flock_signs():
    # the yard: an old round threshing floor, its flags sunk and broken, the flock's prints over it
    B.G = 'klepisko'
    rr = random.Random(44)
    cx, cy, _ = YARD
    def slab(a0, a1, r0, r1):
        n = 1
        k = rr.uniform(0.0, 0.05)
        ins, out = [], []
        for i in range(n + 1):
            a = lerp(a0, a1, i / n)
            ins.append(Vector((cx + r0 * math.cos(a), cy + r0 * math.sin(a), 0)))
            out.append(Vector((cx + r1 * math.cos(a), cy + r1 * math.sin(a), 0)))
        L = out + ins[::-1]
        m = rr.choice(('plyta', 'plyta2', 'plyta', 'mur3'))
        top = [Vector((v.x, v.y, soil(v.x, v.y) + 0.1 + k)) for v in L]
        c = sum(top, Vector()) / len(top)
        poly(m, [c.lerp(v, 0.965) for v in top])
        for i in range(len(L)):
            a, b = L[i], L[(i + 1) % len(L)]
            quadf('mur2', Vector((a.x, a.y, top[i].z - 0.4)), Vector((b.x, b.y, top[(i + 1) % len(L)].z - 0.4)), c.lerp(top[(i + 1) % len(L)], 0.965), c.lerp(top[i], 0.965))
    slab_n = ((0.6, 3.6, 5), (3.8, 7.4, 9), (7.7, 11.4, 14), (11.7, 15.4, 19))
    for q, (r0, r1, n) in enumerate(slab_n):
        for i in range(n):
            if rr.random() < (0.05, 0.12, 0.2, 0.42)[q]:
                continue
            g = 0.09 / r1
            slab(TAU * i / n + g + q * 0.3, TAU * (i + 1) / n - g + q * 0.3, r0, r1)
    B.G = 'slady'
    for k in range(9):
        t = k / 8
        track_print(lerp(-88, -48, t) + rr.uniform(-1, 1), -1 + 3.2 * (k % 2 * 2 - 1) + rr.uniform(-0.6, 0.6), rr.uniform(-0.3, 0.3), 1.25)
    for k in range(8):
        a = rr.uniform(0, TAU)
        r = rr.uniform(17, 24)
        track_print(cx + r * math.cos(a), cy + r * math.sin(a), rr.uniform(0, 6), 1.2)
    for k in range(9):
        a = k * 0.7
        track_print(ARENA[0] + (6 + k * 1.7) * math.cos(a), ARENA[1] + (6 + k * 1.7) * math.sin(a), a + 1.8, 1.9)
    # nests on the ground at the yard's edge, in the barn's lee, on the crag
    B.G = 'gniazda'
    for k, (x, y, r, e) in enumerate(((-14, -26.5, 4.2, 3), (3.5, 28.5, 5.2, 3), (-33, 40, 3.6, 2), (84, 66, 4.0, 2), (91, -40, 3.8, 0))):
        nest((x, y, soil(x, y) + 0.3), r, 50 + k, e, 8)
        solid_cyl(x, y, r * 0.95, soil(x, y) - 1, soil(x, y) + r * 0.45)
        KEEP.append((x, y, r + 3))
    for k, (q, i, r) in enumerate(((0, 3, 5.2), (1, 3, 4.4), (2, 3, 4.8), (4, 3, 4.4), (5, 3, 5.8), (0, 5, 3.0))):
        Q, rad = OAKN[q]
        nest(Q[i] + Vector((0, 0, rad[i] * 0.4)), r, 80 + k, 0, 7, 0.06)
    # feathers as long as a man, stuck in the banks or fallen
    B.G = 'piora'
    for k, (x, y, dx, dy, dz, L) in enumerate((
            (-91, 10.8, 0.5, -0.2, 1.4, 11), (-70, -14.0, 0.7, 0.5, 1.5, 9), (-46, -22, -0.3, 0.9, 1.3, 9), (-1, 25, -0.8, -0.3, 1.2, 11), (6.5, 31.5, 0.2, -0.7, 1.6, 8.5),
            (12, -34, -0.5, 0.6, 1.5, 10), (37, -73.5, 0.2, 0.7, 1.5, 11), (86, -46.5, -0.9, 0.1, 1.2, 12), (70, -78.5, -0.4, 0.9, 1.4, 10), (106, 48, -0.7, -0.4, 1.4, 9), (-88, -60, 0.7, 0.2, 1.5, 9))):
        feather((x, y, soil(x, y) + L * 0.05), (dx, dy, dz), (dx, dy, -0.4), L, k)
    for k, (x, y, a, L) in enumerate(((-40, 14, 0.4, 6.5), (-16, -8, 2.2, 5.5), (-62, 4, 1.0, 6), (18, -18, 2.8, 6.5), (46, -38, 0.6, 7), (70, -56, 2.0, 6.5), (-72, 68, 0.3, 6), (88, 52, 1.4, 5.5))):
        feather((x, y, soil(x, y) + 0.32), (math.cos(a), math.sin(a), 0.0), (0, 0, 1), L, 30 + k, ('pioro', 'pioro2'), False)


# ---------------------------------------------------------------- the gutted tower mill
def mill():
    rr = random.Random(71)
    B.G = 'wiatrak_mur'
    cx, cy = MILL
    face = math.radians(124)        # the sails look at the lane's end and the yard
    rad = lambda z: 11.2 - 0.082 * z  # noqa: E731
    jag = lambda a: 33.5 - 10.5 * max(0, math.cos(a - face - 2.1)) ** 1.5 + 1.3 * math.sin(5 * a)  # noqa: E731
    n = 11
    z = -2.5
    row = 0
    with place((cx, cy, MILLZ)):
        while z < 34:
            h = (2.7, 3.7, 3.1, 3.9)[row % 4] if z > 0 else 4.0
            cut = [(i + 0.5 * (row % 2) + rr.uniform(-0.24, 0.24)) / n * TAU for i in range(n)]
            for i in range(n):
                a0, a1 = cut[i] + 0.012, (cut[i + 1] if i < n - 1 else cut[0] + TAU) - 0.012
                am = (a0 + a1) / 2
                if z + h * 0.6 > jag(am):
                    continue
                if 4 < z < 30 and rr.random() < 0.05:
                    continue
                k = rr.uniform(-0.35, 0.4)
                r0, r1 = rad(z) + k + rr.uniform(-0.15, 0.2), rad(z + h) + k + rr.uniform(-0.15, 0.2)
                if z < 0:
                    r0 += 1.0
                    r1 += 0.7
                m = rr.choice(('mur', 'mur2', 'mur', 'mur3', 'mur2', 'mur_m')) if z < 22 else rr.choice(('mur2', 'mur2', 'sadza', 'mur'))
                P = lambda a, r, zz: Vector((r * math.cos(a), r * math.sin(a), zz))  # noqa: E731
                g = 0.02
                f = [P(a0, r0, z + g), P(am, r0 * 1.02, z + g), P(a1, r0, z + g), P(a1, r1, z + h - g), P(am, r1 * 1.02, z + h - g), P(a0, r1, z + h - g)]
                b = [P(a0, r0 - 1.6, z + g), P(a1, r0 - 1.6, z + g), P(a1, r1 - 1.6, z + h - g), P(a0, r1 - 1.6, z + h - g)]
                quadf(m, f[0], f[1], f[4], f[5])
                quadf(m, f[1], f[2], f[3], f[4])
                if z + h * 1.6 > min(jag(a0), jag(a1), jag(am)):
                    quadf('mur3' if m != 'mur2' else 'mur', f[5], f[4], b[2], b[3])
                    tri('mur', f[4], f[3], b[2])
                poly('mur_c', [b[0], b[1], f[2], f[1], f[0]])
                quadf('mur2', f[0], f[5], b[3], b[0])
                quadf('mur2', f[2], b[1], b[2], f[3])
            z += h
            row += 1
        # the soot-black core, a hand inside the stones, open at the top
        m = 16
        A = [(math.cos(TAU * i / m), math.sin(TAU * i / m), TAU * i / m) for i in range(m)]
        for i in range(m):
            (c0, s0, a), (c1, s1, b) = A[i], A[(i + 1) % m]
            r0, r1 = rad(0) - 0.35, rad(30) - 0.35
            za, zb = jag(a) - 1.8, jag(b) - 1.8
            quadf('mur_c', (r0 * c0, r0 * s0, -1), (r0 * c1, r0 * s1, -1), (r1 * c1, r1 * s1, zb), (r1 * c0, r1 * s0, za))
            quadf('cien', ((r1 - 1.4) * c1, (r1 - 1.4) * s1, 15), ((r1 - 1.4) * c0, (r1 - 1.4) * s0, 15), ((r1 - 1.4) * c0, (r1 - 1.4) * s0, za), ((r1 - 1.4) * c1, (r1 - 1.4) * s1, zb))
            quadf('mur2', (r1 * c0, r1 * s0, za), (r1 * c1, r1 * s1, zb), ((r1 - 1.4) * c1, (r1 - 1.4) * s1, zb), ((r1 - 1.4) * c0, (r1 - 1.4) * s0, za))
        cyl('deska3', (0, 0, 16), rad(20) - 1.5, 0.6, 10)
        for k in range(3):
            limb('belka', (-6 + 5 * k, -7.5, 21 + k), (-5 + 5 * k, 7.5, 19 + 2.5 * k), 0.5, 0.45, 4)
        # the cap: rafters bent over the far side, half its shingles gone, slumped into the breach
        B.G = 'wiatrak_dach'
        with place((0, 0, 33.2), rz=face + math.pi / 2), place((0, 1.5, 0), rx=-0.27, ry=0.13):
            q = 10
            apex = Vector((0, 2.0, 11.5))
            E = [Vector((10.3 * math.cos(TAU * i / q), 10.3 * math.sin(TAU * i / q), 0)) for i in range(q)]
            for i in range(q):
                limb('belka', E[i] * 0.97, apex, 0.42, 0.3, 4)
                a, b = E[i], E[(i + 1) % q]
                if i not in (0, 9, 6):
                    beam('belka', a, b, 0.7, 0.8)
                if i in (0, 9, 6):
                    continue
                for t in range(4):
                    if (i * 3 + t * 5) % 9 == 0 or (t == 3 and i % 2):
                        continue
                    lo, hi = t / 4 - 0.02, (t + 1.12) / 4
                    out = ((a + b) / 2).normalized() * 0.45 + Vector((0, 0, 0.3))
                    s0 = 1.06 if t == 0 else 1.0
                    F = [a.lerp(apex, lo) * s0, b.lerp(apex, lo) * s0, b.lerp(apex, min(hi, 0.99)), a.lerp(apex, min(hi, 0.99))]
                    F = [v + out * (0.12 * (t % 2)) for v in F]      # (a course's back never in the plane of the next)
                    hull(('gont', 'gont2')[(i + t) % 2], [v + out * 0.35 for v in F[2:]] + [v + out * 1.25 for v in F[:2]] + [v + out * 0.05 for v in F])
        # the shaft and what is left of the sails: one whole, one snapped, never two in line
        B.G = 'wiatrak_skrzydla'
        with place((0, 0, 27), rz=face + math.pi / 2), place((0, -10.6, 0), rx=0.10):
            limb('belka', (0, 7, 0), (0, -4.2, 0), 1.0, 0.85, 7)
            cyl('zelazo', (0, -3.0, 0), 1.6, 1.8, 8, rot=(math.pi / 2, 0, 0))
            sail(math.radians(38), 25, 0, rr)
            sail(math.radians(163), 9.5, 1, rr)
            limb('belka', (0, -4, 0), (-3.1, -4.1, -4.6), 0.5, 0.35, 4)
            limb('drzazga', (-3.0, -4.1, -4.4), (-3.9, -4.1, -6.0), 0.34, 0, 3)
        # the doorway, boarded; a slit of a window over it
        B.G = 'wiatrak_drzwi'
        for az, zz, w, h in ((face - 0.55, 0.0, 5.2, 8.6), (face + 0.35, 14.0, 2.6, 4.2), (face - 1.5, 13.0, 2.6, 4.2)):
            with place((0, 0, zz), rz=az + math.pi / 2):
                y = -(rad(zz + 2) + 0.35)
                box('cien', (0, y + 0.55, h / 2), (w, 1.4, h))
                for s in (-1, 1):
                    stone('mur3', (s * (w / 2 + 0.5), y + 0.3, h / 2), (1.2, 1.9, h + 0.2), 0, rr)
                stone('mur3', (0, y + 0.2, h + 0.7), (w + 3.0, 2.2, 1.5), 0, rr)
                stone('plyta2', (0, y - 0.3, -0.25), (w + 1.6, 2.6, 0.7), 0, rr)
                if zz == 0:
                    for i in range(4):
                        box(('deska', 'deska2', 'deska3')[i % 3], (-1.95 + 1.3 * i, y - 0.3, h * 0.47 - 0.4 * (i % 2)), (1.18, 0.35, h * (0.92 - 0.1 * (i % 2))), (0, 0.03 * (i - 1.5), 0))
                    beam('belka', (-2.5, y - 0.6, 2.2), (2.6, y - 0.6, 3.4), 0.35, 0.8)
                    beam('belka', (-2.6, y - 0.6, 6.2), (2.4, y - 0.6, 5.7), 0.35, 0.8)
    solid_cyl(cx, cy, 11.6, 0, MILLZ + 24)
    solid_cyl(cx, cy, 10.0, MILLZ + 24, MILLZ + 42)
    KEEP.append((cx, cy, 20))
    # millstones: one against the knoll, one flat in the grass; a slab of the cap by the wall
    B.G = 'wiatrak_kamienie'
    for x, y, rot, r in ((13.2, -56.5, (1.15, 0, 0.9), 3.6), (-18.5, -57.0, (0.09, 0.05, 0), 3.6)):
        z = soil(x, y)
        up = rot[0] > 1
        with place((x, y, z + (2.7 if up else 0.35)), rx=rot[0], rz=rot[2]):
            q = 12
            ro = [(r * math.cos(TAU * i / q), r * math.sin(TAU * i / q)) for i in range(q)]
            ri = [(0.8 * math.cos(TAU * i / q), 0.8 * math.sin(TAU * i / q)) for i in range(q)]
            for i in range(q):
                j = (i + 1) % q
                quadf('mur' if i % 2 else 'mur3', (*ri[i], 0.55), (*ro[i], 0.55), (*ro[j], 0.55), (*ri[j], 0.55))
                quadf('mur2', (*ro[i], -0.55), (*ro[j], -0.55), (*ro[j], 0.55), (*ro[i], 0.55))
                quadf('mur2', (*ro[i], -0.55), (*ri[i], -0.55), (*ri[j], -0.55), (*ro[j], -0.55))
                quadf('cien', (*ri[i], 0.55), (*ri[j], 0.55), (*ri[j], -0.55), (*ri[i], -0.55))
        solid_cyl(x, y, r * (0.6 if up else 0.95), z - 1, z + (5.5 if up else 0.9))


def sail(a, L, broken, rr):
    """A lattice sail from the hub at the angle a (from the vertical), in the plane x, z."""
    d, s = Vector((math.sin(a), 0, math.cos(a))), Vector((math.cos(a), 0, -math.sin(a)))
    o = Vector((0, -4.0, 0))
    limb('belka', o, o + d * L, 0.62, 0.3, 4)
    if broken:
        for k in range(3):
            limb('drzazga', o + d * (L - 0.6) + s * (0.25 * (k - 1)), o + d * (L + 1.6 + 0.6 * k) + s * (0.5 * (k - 1)), 0.26, 0, 3)
    n = max(2, round(L / 2.9))
    w = 4.4
    for k in range(1, n):
        t = k / n
        if (k * 7) % 5 == 0 and not broken:
            continue
        p = o + d * L * t
        limb('deska', p - s * 0.4, p + s * w * rr.uniform(0.85, 1.03), 0.24, 0.2, 4)
    limb('deska3', o + d * L * (0.9 / n) + s * w, o + d * L * (0.98 - 1 / n) + s * w, 0.22, 0.2, 4)
    if not broken:       # rags of sailcloth
        for t0, t1, u0, u1, dr in ((0.12, 0.42, 0.05, 1.0, 0.5), (0.45, 0.62, 0.05, 0.6, 0.2), (0.64, 0.86, 0.1, 1.0, 0.9)):
            A = [o + d * L * t0 + s * w * u0, o + d * L * t1 + s * w * u0, o + d * L * t1 + s * w * u1 - d * dr, o + d * L * (t0 + 0.05) + s * w * u1]
            A = [v + Vector((0, -0.3, 0)) for v in A]
            quadf('plotno', A[0], A[3], A[2], A[1])
            quadf('plotno', *[v + Vector((0, 0.08, 0)) for v in A])


# ---------------------------------------------------------------- the broken-backed barn
def barn():
    rr = random.Random(90)
    x0, x1, D = -22.0, 22.0, 12.0
    ridge = lambda x: 25.0 - 1.2 * smooth(-22, 0, x) - 7.5 * smooth(-2, 10, x) - 12.5 * smooth(8, 22, x)  # noqa: E731
    eave = lambda x: 10.5 - 0.6 * smooth(-22, 0, x) - 4.0 * smooth(0, 11, x) - 5.0 * smooth(9, 22, x)  # noqa: E731
    over = lambda x: 2.0 + 3.0 * smooth(2, 20, x)  # noqa: E731
    turn = 0.14
    with place((*BARN, BARNZ), rz=turn):
        F = lambda x, y, z: Vector((x, y, z))  # noqa: E731
        # footing of field stones
        B.G = 'stodola_mur'
        for sy in (-1, 1):
            q = x0
            while q < x1 - 1:
                l = rr.uniform(3.0, 5.0)
                if not (sy < 0 and -15.5 < q + l / 2 < -3.5):
                    stone(rr.choice(('mur', 'mur2', 'mur3')), (q + l / 2, sy * D, 0.5), (l - 0.15, 2.0, rr.uniform(2.2, 3.2)), rr.uniform(-0.04, 0.04), rr)
                q += l
        for k in range(6):
            stone(rr.choice(('mur', 'mur2', 'mur3')), (x0, -D + 2 + k * 4, 0.5), (2.0, 3.8, rr.uniform(2.4, 3.2)), 0, rr)
        # the dark inside: walls and roof show it through every hole
        B.G = 'stodola_cien'
        X = [x0 + 0.7, -10, 0, 7, 13, 19]
        L = [[F(x, -D + 0.9, -0.5), F(x, D - 0.9, -0.5), F(x, D - 0.9, max(0.3, eave(x) - 0.9)), F(x, 0, max(0.5, ridge(x) - 1.7)), F(x, -D + 0.9, max(0.3, eave(x) - 0.9))] for x in X]
        rings('cien', L, True, True)
        # frames: posts, rafters, collars; the last two gone over
        B.G = 'stodola_belki'
        for k, x in enumerate((-22, -13.4, -4.6, 4, 12, 20)):
            lean = 0.0 if k < 3 else (0.6, 2.4, 4.5)[k - 3]
            for sy in (-1, 1):
                e = F(x, sy * D, eave(x))
                box('belka', (x + lean * 0.4, sy * (D + 0.15), eave(x) / 2), (1.0, 1.0, eave(x) + 0.6), (0, math.atan2(lean, max(2, eave(x))) * 0.8, 0))
                limb('belka', e + Vector((0, sy * over(x), -over(x) * 0.8)) * 0.9 + e * 0.0, F(x, 0, ridge(x) + 0.1), 0.42, 0.36, 4)
                if k < 4:
                    beam('belka', (x + 0.1, sy * (D + 0.1), eave(x) - 3.6), (x + 4.0, sy * (D + 0.1), eave(x) - 0.3), 0.5, 0.6)
        for a, b in ((-22.6, -4), (-4, 5), (5, 13), (13, 23)):
            limb('belka', (a, 0, ridge(a) + 0.4), (b, 0, ridge(b) + 0.4), 0.55, 0.55, 5)
            for sy in (-1, 1):
                beam('belka', (a, sy * (D + 0.1), eave(a)), (b, sy * (D + 0.1), eave(b)), 0.7, 0.8)
        # wall boards, upright, many lost
        B.G = 'stodola_deski'
        for sy in (-1, 1):
            q = x0 + 0.8
            while q < 15:
                w = rr.uniform(1.5, 2.1)
                door = sy < 0 and -15.2 < q + w / 2 < -3.8
                if not door and rr.random() > 0.16:
                    h = eave(q) - 0.3 - (rr.uniform(1.5, 5) if rr.random() < 0.22 else 0)
                    if h > 1.5:
                        box(rr.choice(('deska', 'deska2', 'deska3', 'deska')), (q + w / 2, sy * (D + rr.uniform(-0.1, 0.1)), h / 2 + 0.6), (w - 0.14, 0.4, h), (0, rr.uniform(-0.02, 0.02), 0))
                q += w
        box('belka', (-9.5, -D - 0.2, 10.0), (13.2, 0.9, 1.0))
        for x in (-15.6, -3.4):
            box('belka', (x, -D - 0.2, 5), (0.9, 0.9, 10.4))
        # the west gable
        q = -D
        while q < D - 0.5:
            w = rr.uniform(1.6, 2.2)
            c = q + w / 2
            top = eave(x0) + (1 - abs(c) / D) * (ridge(x0) - eave(x0)) - 0.6
            lo = 1.2
            if abs(c) < 2.4:
                lo = 15.5
                top -= 1
            if rr.random() > 0.08:
                box(rr.choice(('deska', 'deska2', 'deska3')), (x0 - 0.2, c, (lo + top) / 2 - (1.5 if rr.random() < 0.15 else 0)), (0.4, w - 0.12, top - lo), (rr.uniform(-0.03, 0.03), 0, 0))
            q += w
        box('deska3', (x0 - 0.3, 0, 6.5), (0.35, 4.6, 11.5))
        for z in (9.8, 14.6):
            beam('belka', (x0 - 0.4, -D + 0.6 + (z - 9.8) * 0.8, z), (x0 - 0.4, D - 0.6 - (z - 9.8) * 0.8, z), 0.5, 0.8)
        # the door leaf, off its upper hinge
        with place((-15.2, -D - 0.7, 0.2), rz=-0.55), place((0, 0, 0), ry=0.09):
            for i in range(4):
                box(('deska2', 'deska')[i % 2], (0.7 + i * 1.4, 0, 4.4), (1.28, 0.35, 8.8 - 0.5 * (i % 2)))
            beam('belka', (0.2, -0.3, 1.4), (5.6, -0.3, 1.4), 0.3, 0.7)
            beam('belka', (0.2, -0.3, 7.2), (5.6, -0.3, 7.2), 0.3, 0.7)
            beam('belka', (0.5, -0.3, 1.8), (5.3, -0.3, 6.8), 0.3, 0.6)
        # roof: courses of old thatch and shingle, holes over the bare rafters, the east half slid down
        B.G = 'stodola_dach'
        cols = [x0 - 1.6 + (x1 - x0 + 3.4) * i / 11 for i in range(12)]
        for sy in (-1, 1):
            def pt(x, u, lift):
                r, e = F(x, 0, ridge(x) + 0.5), F(x, sy * (D + over(x)), eave(x) - 0.8 * over(x))
                e.z = max(e.z, 0.4)
                nrm = Vector((0, sy * (r.z - e.z), D + over(x))).normalized()
                return r.lerp(e, u) + nrm * lift
            for i in range(11):
                for t in range(4):
                    hole = rr.random() < 0.13 + 0.13 * (i in (5, 6, 7)) + (0.25 if (i, t) in ((2, 2), (3, 2), (8, 1)) else 0)
                    if hole:
                        continue
                    a, b = cols[i] + 0.05, cols[i + 1] - 0.05
                    u0, u1 = t / 4, (t + 1.15) / 4 + rr.uniform(-0.03, 0.03)
                    f, g = 0.35 + rr.uniform(0, 0.12), 0.8 + rr.uniform(0, 0.25)
                    m = ('strzecha2', 'strzecha', 'strzecha2', 'strzecha')[t] if rr.random() < 0.8 else 'strzecha3'
                    hull(m, [pt(a, u0, f), pt(b, u0, f), pt(b, u1, g), pt(a, u1, g), pt(a, u0, f - 0.3), pt(b, u0, f - 0.3), pt(b, u1, g - 0.65), pt(a, u1, g - 0.65)])
        # straw spilling from the door, a nest in it, a fork
        B.G = 'stodola_siano'
        for k, (x, y, r, h) in enumerate(((-9.8, -D + 0.5, 5.4, 7.0), (-8.0, -D - 3.6, 4.6, 2.6), (-12.4, -D - 5.5, 2.6, 1.2))):
            straw_heap(x, y, r, h, k + 4)
    for a, b, h in ((x0, -2.0, 21.0), (-2.0, 8.0, 15.0), (8.0, 15.0, 8.0), (15.0, 24.0, 3.5)):
        c, s = math.cos(turn), math.sin(turn)
        A, C = (BARN[0] + a * c, BARN[1] + a * s), (BARN[0] + b * c, BARN[1] + b * s)
        solid_seg(A, C, D + 0.8 + (2.4 if a > 0 else 0), BARNZ - 1.5, BARNZ + h * 0.6)
        solid_seg(A, C, D * 0.5, BARNZ + h * 0.6, BARNZ + h)
    for x, y, r in ((-24, 58, 15), (-12, 62, 16), (0, 64, 16), (9, 66, 14)):
        KEEP.append((x, y, r))
    B.G = 'stodola_siano'


def straw_heap(x, y, r, h, seed):
    rr = random.Random(seed)
    n = 9
    lean = rr.uniform(0, TAU)
    L = []
    J = [(rr.uniform(0.86, 1.12), rr.uniform(-0.045, 0.045)) for _ in range(n)]
    for q, zz in ((1.0, -0.12), (1.16, 0.10), (0.88, 0.40), (1.0, 0.40), (0.60, 0.70), (0.70, 0.70), (0.10, 1.04)):
        o = 0.16 * r * zz
        L.append([(x + o * math.cos(lean) + r * q * J[i][0] * math.cos(TAU * i / n), y + o * math.sin(lean) + r * q * J[i][0] * math.sin(TAU * i / n), h * (zz + J[i][1])) for i in range(n)])
    rings(lambda i, j: 'sloma3' if i in (2, 4) else ('sloma2', 'sloma3', 'sloma2', 'sloma')[(i + j * 3 + seed) % 4], L, False, True)
    for k in range(5):
        a = rr.uniform(0, TAU)
        d = r * rr.uniform(0.7, 1.15)
        p = Vector((x + d * math.cos(a), y + d * math.sin(a), 0.3 + h * 0.35 * rr.random()))
        limb('sloma', p, p + Vector((math.cos(a), math.sin(a), rr.uniform(-0.1, 0.6))) * rr.uniform(1.2, 2.2), 0.12, 0, 3)


# ---------------------------------------------------------------- the colossal scarecrow
def giant():
    rr = random.Random(66)
    n = 16
    x, y = GIANT
    face = math.atan2(ARENA[1] - y + 14, ARENA[0] - x)
    with place((x, y, GIANTZ - 0.3), rz=face + math.pi / 2, rx=0.05, ry=-0.045):        # local -Y looks over the ring
        def rg(rx, ry, z, cx=0.0, cy=0.0, j=0.0, fold=0.12):
            return [Vector((cx + rx * (1 + (fold if i % 2 else -fold)) * math.cos(TAU * i / n), cy + ry * (1 + (fold if i % 2 else -fold)) * math.sin(TAU * i / n), z + rr.uniform(-j, j))) for i in range(n)]
        # stakes and the straw it is stuffed with
        B.G = 'olbrzym_slup'
        for a, b in (((-6.5, 2, -1), (-1.5, 1, 15)), ((6.8, 3, -1), (1.8, 1, 15)), ((1.0, -7.0, -1), (0.4, -1, 15)), ((0, 7.5, -1), (0, 2.0, 15))):
            limb('belka', a, b, 1.25, 0.9, 6)
        for k in range(8):       # stones wedging them
            a = k * 0.8
            stone(('mur', 'mur2', 'mur3')[k % 3], (8.3 * math.cos(a), 8.0 * math.sin(a), 0.6), (2.8, 2.2, 2.0), a, rr, 0.25)
        B.G = 'olbrzym_sloma'
        rings(lambda i, j: ('sloma2', 'sloma3', 'sloma', 'sloma3')[(j + i) % 4], [rg(6.6, 5.4, 3.2, 0, 0, 1.2, 0.2), rg(5.6, 4.6, 9), rg(4.6, 3.8, 15)], False, False)
        for k in range(13):
            a = k * TAU / 13
            limb(('sloma', 'sloma2')[k % 2], (5.4 * math.cos(a), 4.5 * math.sin(a), 6), (7.0 * math.cos(a), 6.0 * math.sin(a), rr.uniform(0.6, 2.6)), 0.5, 0, 3)
        # the coat: deep folds, a torn hem, patches; stooping forward
        B.G = 'olbrzym_plaszcz'
        coat = [rg(8.8, 7.2, 7.4, 0, 0.2, 1.7, 0.15), rg(7.4, 6.0, 13, 0, 0, 0, 0.13), rg(6.0, 4.9, 20, 0, -0.6, 0, 0.09), rg(6.5, 5.0, 26, 0, -2.0, 0, 0.1), rg(7.6, 5.0, 31.5, 0.3, -4.0, 0, 0.07), rg(5.4, 4.0, 35, 0.4, -5.6, 0, 0.04), rg(2.4, 2.2, 36.6, 0.4, -6.6, 0, 0)]
        patch = {(0, 11): 'p_wino', (1, 12): 'p_wino', (1, 9): 'p_rdza', (2, 13): 'p_rdza', (3, 10): 'p_wino', (2, 7): 'plotno', (0, 5): 'p_rdza', (1, 2): 'p_wino', (3, 14): 'plotno', (0, 14): 'plotno'}
        rings(lambda i, j: patch.get((i, j), 'p_plaszcz' if j % 2 else 'p_plaszcz2'), coat, False, True)
        inner = [Vector((v.x * 0.78, v.y * 0.78, v.z + 0.3)) for v in coat[0]]       # (clear of the coat, which narrows upwards)
        for j in range(n):
            quadf('szew', coat[0][(j + 1) % n], coat[0][j], inner[j] + Vector((0, 0, 4)), inner[(j + 1) % n] + Vector((0, 0, 4)))
        # the front torn open, straw bulging out
        blob('sloma2', (-0.4, -6.4, 22.5), (2.0, 1.8, 3.6), 4, 14, (0.2, 0, 0))
        for k in range(8):
            limb('sloma', (-0.4 + 0.5 * math.cos(k), -7.6, 21 + 0.5 * k), (-0.6 + 2.4 * math.cos(k * 1.3), -9.2, 19.2 + 0.7 * k), 0.28, 0, 3)
        # the rope round it, its ends trailing
        B.G = 'olbrzym_lina'
        for zz, k in ((19.0, 1.10), (20.3, 1.08)):
            c = [Vector((k * 6.1 * math.cos(TAU * i / 10), k * 5.0 * math.sin(TAU * i / 10) - 0.6, zz + 0.4 * math.sin(i))) for i in range(10)]
            for i in range(10):
                limb('lina', c[i], c[(i + 1) % 10], 0.42, 0.42, 4)
        tube('lina', [(3.0, -5.7, 19.2), (3.8, -6.6, 15.5), (3.4, -6.9, 11.5)], [0.42, 0.36, 0.3], 4, cap0=True)
        # the mantle: crow feathers over the shoulders
        B.G = 'olbrzym_piora'
        for row, (m, rx, ry, z0, L) in enumerate(((15, 7.6, 5.6, 32.0, 11.5), (11, 5.8, 4.3, 34.8, 8.5))):
            for k in range(m):
                a = TAU * (k + 0.5 * row) / m
                p = Vector((0.3 + rx * math.cos(a), -4.3 - row + ry * math.sin(a), z0))
                o = Vector((math.cos(a) * 0.45, math.sin(a) * 0.4, -1.0))
                feather(p, o, (math.cos(a), math.sin(a), 0.3), L * rr.uniform(0.85, 1.15), k + 40 * row, ('pioro', 'pioro2') if (k + row) % 3 else ('pioro2', 'pioro3'), False)
        # arms: the left hangs, its twig claws at the wall; the right is bent, a reaper's sickle low in its grip
        B.G = 'olbrzym_rece'
        for P, w in (([(7.0, -4.6, 32.0), (11.8, -6.4, 25.0), (13.0, -9.5, 16.5), (12.4, -12.0, 11.5)], 2.7), ([(-6.6, -4.8, 32.0), (-13.0, -7.2, 27.0), (-13.4, -14.0, 22.5), (-10.4, -18.0, 21.0)], 2.7)):
            tube(lambda i, j: 'p_plaszcz' if (i + j) % 2 else 'p_plaszcz2', P, [w, w * 0.95, w * 1.05, w * 1.35], 8, wob=0.08, seed=6)
            e, d = Vector(P[-1]), (Vector(P[-1]) - Vector(P[-2])).normalized()
            for k in range(8):
                v = Vector((math.cos(k * 0.8), math.sin(k * 0.8), 0.3 * math.sin(k)))
                limb(('sloma', 'sloma2')[k % 2], e + v * 1.2 - d * 0.6, e + v * 2.8 + d * rr.uniform(1.0, 2.6), 0.4, 0, 3)
            hand = e + d * 2.4
            limb('ciern2', e - d, hand, 1.0, 0.8, 6)
            left = P[0][0] > 0
            for k in range(4):
                sd = Vector((0.75 * (k - 1.5), 0.35 * (k - 1.5), 0))
                if left:
                    q = [hand, hand + d * 2.4 + sd * 1.3, hand + d * 4.6 + sd * 1.5 + Vector((0, -1.2, 0)), hand + d * 6.6 + sd * 1.0 + Vector((0, 0.6, 0))]
                else:
                    q = [hand, hand + d * 1.8 + sd * 0.9 + Vector((0, 0, 0.9)), hand + d * 2.6 + sd * 0.8 + Vector((0, 0, -0.9)), hand + d * 1.0 + sd * 0.6 + Vector((0, 0, -1.9))]
                tube('ciern' if k % 2 else 'ciern2', q, [0.62, 0.5, 0.36, 0.05], 5, tip=True, wob=0.1, seed=k)
            if not left:
                B.G = 'olbrzym_sierp'
                g = hand + d * 1.7
                limb('belka', g + Vector((-3.6, 0.8, 2.4)), g + Vector((3.0, -0.8, -1.8)), 0.6, 0.55, 6)
                c = g + Vector((3.0, -0.8, -1.8))
                ax, az = Vector((0.88, -0.3, -0.35)).normalized(), Vector((0.12, -0.45, -0.88)).normalized()
                N = 9
                A, C2 = [], []
                for i in range(N + 1):
                    t = i / N
                    a = math.radians(lerp(200, -35, t))
                    ce = c + ax * 6.4 + az * 2.6
                    A.append(ce + ax * 6.9 * math.cos(a) + az * 6.9 * math.sin(a))
                    k = 1 - 0.27 * math.sin(math.pi * min(1, t * 1.02)) - 0.02
                    C2.append(ce + ax * 6.9 * k * math.cos(a) + az * 6.9 * k * math.sin(a))
                nn = ax.cross(az) * 0.2
                for i in range(N):
                    quadf('rdza' if i % 3 == 1 else 'zelazo', A[i] + nn, C2[i], C2[i + 1], A[i + 1] + nn)
                    quadf('rdza' if i % 3 == 2 else 'zelazo', A[i] - nn, A[i + 1] - nn, C2[i + 1], C2[i])
                    quadf('srebro', A[i] - nn, A[i] + nn, A[i + 1] + nn, A[i + 1] - nn)
        # the head: a sack, hollow eyes with embers in them, a mouth ripped and sewn
        B.G = 'olbrzym_glowa'
        with place((0.6, -9.6, 40.2), rx=0.30, ry=0.13, rz=0.06):
            hd = [[(s * r * math.cos(TAU * i / 12) * (1 + 0.05 * (i % 2)), s * r * 0.92 * math.sin(TAU * i / 12) * (1 + 0.05 * (i % 2)), zz) for i in range(12)] for r, zz, s in ((1.9, -5.6, 1), (3.2, -4.6, 1), (4.5, -2.2, 1), (4.7, 0.9, 1), (4.0, 3.6, 1), (2.0, 5.2, 1))]
            rings(lambda i, j: 'worek2' if (i * 5 + j * 3) % 7 < 2 else 'worek', hd, True, True)
            for sx in (-1, 1):
                w, h, zz = 1.35, 1.7 - 0.25 * sx, 0.7 - 0.25 * sx
                E = [Vector((sx * 1.95 + w * math.cos(a), -4.35 + 0.16 * abs(math.cos(a) * w + sx * 1.95) ** 1.3 * 0.55, zz + h * math.sin(a) + sx * math.cos(a) * 0.55)) for a in [k * TAU / 8 for k in range(8)]]
                c = Vector((sx * 1.95, -4.35, zz))
                for k in range(8):
                    tri('dziupla', c + Vector((0, -0.25, 0)), E[k] + Vector((0, -0.45, 0)), E[(k + 1) % 8] + Vector((0, -0.45, 0)))
                    a, b = E[k], E[(k + 1) % 8]
                    o = lambda v: c + (v - c) * 1.3 + Vector((0, 0.35, 0))  # noqa: E731
                    quadf('szew' if k % 2 else 'worek2', a + Vector((0, -0.45, 0)), o(a), o(b), b + Vector((0, -0.45, 0)))
                blob('ogien', (sx * 1.95, -4.75, zz - 0.1), (0.42, 0.25, 0.42), 3, 8)
            fy = lambda x, z: -4.62 + 0.115 * x * x + 0.42 * max(0, -1.6 - z)  # noqa: E731
            up = [(-3.5, -3.1), (-2.3, -1.9), (-1.2, -2.2), (0, -1.5), (1.2, -2.2), (2.3, -1.7), (3.5, -2.9)]
            lo = [(-3.5, -3.1), (-2.4, -3.1), (-1.2, -3.9), (0, -3.4), (1.2, -4.0), (2.4, -3.0), (3.5, -2.9)]
            for k in range(6):
                q = [(x, fy(x, z), z) for x, z in (lo[k], lo[k + 1], up[k + 1], up[k])]
                quadf('dziupla', *q)
            for k in (1, 2, 4, 5):
                (xa, za), (xb, zb) = up[k], lo[k]
                beam('lina', (xa, fy(xa, za) - 0.12, za + 0.55), (xb + 0.2, fy(xb, zb) - 0.12, zb - 0.5), 0.2, 0.26)
            for zz, r in ((-5.0, 2.7),):
                c = [Vector((r * math.cos(TAU * i / 8), r * 0.92 * math.sin(TAU * i / 8), zz)) for i in range(8)]
                for i in range(8):
                    limb('lina', c[i], c[(i + 1) % 8], 0.36, 0.36, 4)
            # the hat: a wide brim gnawed and drooping, a crown bent over
            B.G = 'olbrzym_kapelusz'
            with place((0, 0.2, 3.5), rx=-0.10, ry=-0.12):
                q = 14
                br = [Vector(((10.6 + rr.uniform(-1.9, 0.8)) * math.cos(TAU * i / q), (9.8 + rr.uniform(-1.9, 0.8)) * math.sin(TAU * i / q), -1.5 + rr.uniform(-1.5, 0.6) - 0.9 * math.cos(TAU * i / q * 2))) for i in range(q)]
                r1 = [Vector((4.6 * math.cos(TAU * i / q), 4.5 * math.sin(TAU * i / q), 0.7)) for i in range(q)]
                r0 = [v * 0.95 + Vector((0, 0, -0.9)) for v in r1]
                r2 = [Vector((4.1 * math.cos(TAU * i / q), 4.0 * math.sin(TAU * i / q), 2.3)) for i in range(q)]
                r3 = [Vector((0.7 + 3.7 * math.cos(TAU * i / q), 0.6 + 3.4 * math.sin(TAU * i / q), 5.0 - 0.5 * math.cos(TAU * i / q))) for i in range(q)]
                r4 = [Vector((1.6 + 2.6 * math.cos(TAU * i / q), 1.0 + 2.3 * math.sin(TAU * i / q), 6.4 - 1.0 * math.cos(TAU * i / q))) for i in range(q)]
                hat = ('kapelusz', 'kapelusz2')
                rings(lambda i, j: hat[(j // 2) % 2], [r0, br], False, False)
                for i in range(q):
                    j = (i + 1) % q
                    quadf('kapelusz' if i % 3 else 'kapelusz2', br[i], br[j], r1[j], r1[i])
                rings(lambda i, j: 'p_wino' if i == 0 else hat[(i + j) % 2], [r1, r2, r3, r4], False, False, Vector((0.7, 0.6, 5.0)))
                feather((-3.6, -2.6, 1.6), (-0.7, 0.3, 1.2), (-1, 0, -0.2), 9, 77, ('pioro2', 'pioro3'))
            B.G = 'gniazda'
            nest((-5.6, 1.4, 3.4), 2.7, 99, 0, 10)
    solid_cyl(x, y, 8.4, GIANTZ - 1, GIANTZ + 9)
    solid_cyl(x, y, 6.5, GIANTZ + 9, GIANTZ + 34)
    KEEP.append((x, y, 14))
    # the small ones, bowing to it round the ring
    for k, (a, d, s, coat, hat, bow) in enumerate(((112, 29.5, 1.9, 'p_wino', 'kapelusz2', 0.62), (40, 30, 1.8, 'p_plaszcz', 'kapelusz2', 0.55), (208, 30, 1.85, 'p_rdza', 'kapelusz', 0.6))):
        px, py = ARENA[0] + d * math.cos(math.radians(a)), ARENA[1] + d * math.sin(math.radians(a))
        B.G = 'strachy_male'
        mini(px, py, math.degrees(math.atan2(y - py, x - px)) + 90, s, coat, hat, bow, 40 + k)
        solid_cyl(px, py, 1.3 * s, soil(px, py) - 1, soil(px, py) + 4.4 * s)
        KEEP.append((px, py, 5))


def mini(x, y, face, s, coat, hat, bow, seed):
    """v02's scarecrow, bent low from its post."""
    keep = V.H
    z = soil(x, y)
    V.H = lambda *_: 0.0
    with place((x, y, z - 0.35 * s), rz=math.radians(face)), place((0, 0, 0), rx=bow):
        V.scarecrow(0, 0, 0, s, coat, hat, 4 if seed % 2 else -5, 1 if seed % 2 else -1, seed)
    V.H = keep


# ---------------------------------------------------------------- dead thorns over the lane, dead trees
def thorn(x, y, lean, s, seed, arch=0.0, h=15.0, n=7):
    """A crooked dead thorn leaning towards `lean`; arch: how far its crown reaches out."""
    rr = random.Random(seed)
    z = soil(x, y)
    u = Vector((math.cos(lean), math.sin(lean), 0))
    P = [Vector((x, y, z - 1)) - u * 0.6, Vector((x, y, z + h * 0.28 * s)) - u * 1.4 * s, Vector((x, y, z + h * 0.62 * s)) + u * (0.2 + arch * 0.2) * s, Vector((x, y, z + h * 0.92 * s)) + u * (2 + arch * 0.55) * s, Vector((x, y, z + (h + 1.5) * s)) + u * (4 + arch) * s]
    mats = ('ciern', 'ciern2', 'ciern')
    tube(lambda i, j: mats[(i + j) % 3], P, [2.3 * s, 1.55 * s, 1.35 * s, 0.85 * s, 0.15], 7, tip=True, wob=0.12, seed=seed)
    for k in range(4):
        a = lean + 0.6 + k * 1.57
        o = Vector((x, y, z + 1.2 * s))
        tube('ciern', [o, o + Vector((math.cos(a) * 2.2 * s, math.sin(a) * 2.2 * s, -0.9 * s)), o + Vector((math.cos(a) * 4.4 * s, math.sin(a) * 4.4 * s, -2.2 * s))], [1.0 * s, 0.6 * s, 0.1], 4, tip=True, seed=k)
    for k in range(n):
        t = 0.42 + 0.53 * k / n
        o = bez(P, t)
        sd = Vector((-u.y, u.x, 0)) * (1 if k % 2 else -1)
        d = u * rr.uniform(0.2, 0.9) + sd * rr.uniform(0.4, 1.0) + Vector((0, 0, rr.uniform(0.2, 0.9)))
        Q, r = bough(o, d, rr.uniform(6, 9.5) * s, 0.62 * s, 3, rr, mats, 0.4, 0.8)
        for i in (1, 2) if n > 5 else (1,):
            e = ((Q[i + 1] - Q[i]).normalized() + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.3, 0.9)))).normalized()
            bough(Q[i], e, rr.uniform(2.6, 4.4) * s, 0.26 * s, 2, rr, ('ciern', 'ciern2'), 0.2, 0.5)
    solid_cyl(x, y, 1.9 * s, z - 1, z + h * 0.7 * s)
    KEEP.append((x, y, 6))


def trees():
    B.G = 'ciernie'
    thorn(-82, 17.5, -math.pi / 2 + 0.12, 1.32, 4, 9, 15.5)
    thorn(-78, -20.5, math.pi / 2 + 0.1, 1.3, 7, 9, 13.5)
    B.G = 'drzewa'
    for k, (x, y, s, a) in enumerate(((-93, 50, 1.0, 0.5), (16, 74, 1.1, 2.5), (126, -18, 1.1, 3.4), (34, -92, 1.15, 1.0), (-24, 93, 0.9, 5))):
        thorn(x, y, a, s * 1.15, 20 + k, 1.5, 15, 4)


# ---------------------------------------------------------------- what the farm left
def farm():
    # gate piers at the lane's mouth
    B.G = 'slupy'
    rr = random.Random(2)
    for x, y, ln, n in ((-99, 13.2, 0.04, 5), (-99.5, -16.2, -0.07, 4)):
        z = soil(x, y) - 0.8
        with place((x, y, z), rx=ln, ry=ln * 0.7):
            q = 0.0
            for k in range(n):
                h = rr.uniform(2.0, 2.5)
                w = 5.2 - 0.42 * k
                stone(('mur', 'mur2', 'mur3')[k % 3], (rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), q + h / 2), (w, w, h - 0.06), rr.uniform(-0.1, 0.1), rr, 0.1)
                q += h
            stone('plyta', (0, 0, q + 0.35), (5.0, 5.0, 0.8), 0.06, rr, 0.08)
            B.lantern((0, 0, q + 0.7), 1.7)
            LIGHTS.append(tuple(B.XF @ Vector((0, 0, q + 2.2))))
        solid_cyl(x, y, 2.7, z, z + 11)
        KEEP.append((x, y, 6))
    # a gate leaf fallen flat at the lane's side
    B.G = 'brama'
    gx, gy = -88, -10.4
    with place((gx, gy, soil(gx, gy) + 0.45), rz=0.2, rx=0.12):
        for k in range(5):
            box(('deska', 'deska2', 'deska3')[k % 3], (0, -2.6 + 1.3 * k, 0.05 * (k % 2)), (10.5, 0.85, 0.32))
        for x in (-4.4, 4.2):
            box('belka', (x, 0, 0.36), (0.8, 6.4, 0.34))
        beam('belka', (-4.0, -2.4, 0.4), (3.8, 2.4, 0.4), 0.3, 0.7)
    # a plough stopped in its furrow, a harrow by the ring
    B.G = 'narzedzia'
    x, y, a = -52.0, -64.0, 0.32
    with place((x, y, soil(x, y) + 0.5), rz=a, ry=0.12), scaled(1.55):
        tube('belka', [(-4.6, 0, 1.3), (-1.0, 0, 2.2), (2.2, 0, 1.5), (4.0, 0, 0.6)], [0.34, 0.4, 0.42, 0.36], 6, cap0=True, seed=2)
        for sy in (-1, 1):
            tube('deska', [(2.0, sy * 0.2, 1.4), (4.2, sy * 0.8, 2.9), (7.0, sy * 1.2, 4.3)], [0.28, 0.25, 0.2], 5, seed=3)
        hull('rdza', [(0.2, 0, 1.9), (2.6, 0.1, 1.5), (-1.6, 0, -0.5), (2.2, 1.3, -0.4), (2.7, 0.9, 1.4), (0.2, 0.5, -0.4)])
        B.wheel((-4.4, 0.75, 0.7), 1.3, (1.57, 0, 0.1))
    c, s = math.cos(a), math.sin(a)
    solid_seg((x - 6 * c, y - 6 * s), (x + 9 * c, y + 9 * s), 1.3, soil(x, y) - 1, soil(x, y) + 3.4)
    KEEP.append((x, y, 8))
    x, y = 31.0, -67.0
    with place((x, y, soil(x, y) + 0.9), rz=0.9, rx=0.22):
        for k in range(4):
            box('belka', (0, -3 + 2 * k, 0), (8.0, 0.6, 0.6))
            for q in range(5):
                limb('rdza', (-3.4 + 1.7 * q, -3 + 2 * k, 0.2), (-3.3 + 1.7 * q, -3 + 2 * k, -1.3), 0.2, 0.03, 3)
        for q in (-3.2, 3.2):
            box('deska3', (q, 0, 0.5), (0.6, 7.4, 0.4))
    solid_cyl(x, y, 3.6, soil(x, y) - 1, soil(x, y) + 1.9)
    # sodden ricks
    B.G = 'stogi'
    for k, (x, y, r, h) in enumerate(((-37, 50, 4.4, 6.2), (-44, -88, 4.6, 6.4), (30, 88, 4.6, 6.2), (0.5, -36.5, 3.4, 4.2))):
        with place((0, 0, soil(x, y))):
            straw_heap(x, y, r, h, k + 30)
        solid_cyl(x, y, r * 0.95, soil(x, y) - 1, soil(x, y) + h * 0.72)
        KEEP.append((x, y, r + 3))
    # rail fences, broken, along the terraces
    B.G = 'ploty'
    old, V.H = V.H, soil
    for k, (P, gone, down) in enumerate((([(-98, 28), (-99, 42)], (1,), ()), ([(-98, -28), (-101, -52)], (1,), (2,)),
                                         ([(108, -40), (112, -56), (112, -76)], (2,), (3,)))):
        V.fence_h(P, 60 + k, gone, down)
        q = V.resample(P, 7.0)
        for i, (a, b) in enumerate(zip(q, q[1:])):
            if i not in gone and i not in down:
                z = (soil(*a) + soil(*b)) / 2
                solid_seg(a, b, 0.4, z - 1.2, z + 3.6)
    V.H = old
    # lanterns on stones: by the way up the crag, at the ring, on the bandits' ground
    B.G = 'latarnie'
    for x, y in ((66, 4), (28, -56), (79, 58)):
        z = soil(x, y)
        stone('mur', (x, y, z + 0.9), (3.0, 2.8, 2.4), 0.4, rr, 0.2)
        stone('mur3', (x + 0.1, y, z + 2.5), (2.4, 2.2, 1.0), 0.1, rr, 0.15)
        B.lantern((x, y, z + 3.0), 1.4)
        LIGHTS.append((x, y, z + 4.4))
        solid_cyl(x, y, 1.6, z - 1, z + 4.4)
        KEEP.append((x, y, 4))
    # burnt hedges closing the field's far sides, thorns sticking out of them
    B.G = 'zywoploty'
    for a0, a1 in ((52, 82), (88, 124), (-10, 26), (-62, -22), (-116, -72)):
        P = []
        for k in range(5):
            a = math.radians(lerp(a0, a1, k / 4))
            d = 60.0
            while rim_at(14 + d * math.cos(a), -2 + d * math.sin(a)) < 0.9:
                d += 1
            P.append((14 + d * math.cos(a), -2 + d * math.sin(a)))
        Q = V.resample(P, 7.4)
        for i, (x, y) in enumerate(Q):
            x, y, z, k = x + rr.uniform(-0.8, 0.8), y + rr.uniform(-0.8, 0.8), soil(x, y), rr.uniform(0.85, 1.35)
            rock(('cierniak', 'cierniak2', 'cierniak3')[rr.randrange(3)], (x, y, z + 2.0 * k), (5.2 * k, 3.4 * k, 3.3 * k), rr.randrange(9999), 9, 0.6)
            for q in range(2):
                a = rr.uniform(0, TAU)
                limb('ciern2', (x, y, z + 2.5 * k), (x + 3.4 * math.cos(a), y + 3.4 * math.sin(a), z + rr.uniform(5.5, 8.5) * k), 0.3, 0, 3)
        for a, b in zip(P, P[1:]):
            z = (soil(*a) + soil(*b)) / 2
            solid_seg(a, b, 2.4, z - 2, z + 4.4)
            for t in (0.15, 0.5, 0.85):
                KEEP.append((lerp(a[0], b[0], t), lerp(a[1], b[1], t), 6))
    # where the boars root: churned mud, clods; the bandits' cold hearth, sacks and a lean-to of the barn's boards
    B.G = 'slady_dzikow'
    for px, py, pr in (POSTS[0], POSTS[2]):
        for q in range(4):
            a = q * 1.7 + 0.4
            wx, wy = px + 0.62 * pr * math.cos(a), py + 0.62 * pr * math.sin(a)
            L = [(wx + 3.4 * rr.uniform(0.75, 1.2) * math.cos(TAU * i / 8), wy + 2.4 * rr.uniform(0.75, 1.2) * math.sin(TAU * i / 8)) for i in range(8)]
            c = Vector((wx, wy, soil(wx, wy) + 0.12))
            for i in range(8):
                p, w = L[i], L[(i + 1) % 8]
                tri('bloto', c, (*p, soil(*p) + 0.1), (*w, soil(*w) + 0.1))
            for i in range(4):
                b = a + 0.6 + i * 0.6
                rock('gleba2' if i % 2 else 'gleba', (wx + 3.7 * math.cos(b), wy + 2.8 * math.sin(b), soil(wx, wy) + 0.1), (1.1, 0.8, 0.65), 5 * q + i, 6, 0.4)
    B.G = 'oboz_zbojow'
    bx, by, br = POSTS[1]
    x, y = bx + 1, by - 2
    for i in range(8):
        a = i * TAU / 8
        rock(('mur', 'mur2')[i % 2], (x + 2.3 * math.cos(a), y + 2.3 * math.sin(a), soil(x, y) + 0.15), (0.75, 0.6, 0.5), i, 7, 0.4)
    cyl('zwegl', (x, y, soil(x, y) - 0.3), 1.9, 0.5, 8, 1.2)
    for i in range(3):
        limb('zwegl', (x + 1.5 * math.cos(i * 2.1), y + 1.5 * math.sin(i * 2.1), soil(x, y) + 0.3), (x - 0.6 * math.cos(i * 2.1 + 0.6), y - 0.6 * math.sin(i * 2.1 + 0.6), soil(x, y) + 0.9), 0.3, 0.25, 4)
    x, y = bx + 17.6, by + 9.6
    with place((x, y, soil(x, y)), rz=math.atan2(by - y, bx - x) + math.pi / 2):
        for i in (-1, 1):
            limb('belka', (4.8 * i, -3, -0.5), (4.5 * i, -2.6, 7.4), 0.4, 0.34, 5)
            beam('belka', (4.6 * i, -3.4, 7.4), (4.9 * i, 5.0, 0.4), 0.4, 0.5)
        limb('belka', (-5.4, -2.7, 7.5), (5.6, -2.7, 7.2), 0.36, 0.36, 5)
        for i in range(8):
            if i != 5:
                beam(('deska', 'deska2', 'deska3')[i % 3], (-4.6 + 1.32 * i, -3.9, 8.0), (-4.7 + 1.34 * i, 4.6 + 0.6 * (i % 3), 0.5), 0.26, 1.22)
        box('p_wino', (-1.8, 0.2, 0.45), (3.0, 6.2, 0.6), (0, 0, 0.1))
        blob('worek', (-1.8, 2.6, 1.0), (1.2, 0.8, 0.6), 3, 10)
        blob('worek2', (2.4, 0.6, 1.0), (1.3, 1.1, 1.2), 5, 11)
        blob('worek', (3.4, -1.0, 0.8), (1.1, 1.0, 1.0), 8, 11)
    solid_cyl(x, y, 4.6, soil(x, y) - 1, soil(x, y) + 5)
    KEEP.append((x, y, 7))
    # field stones
    B.G = 'kamienie'
    k = 0
    while k < 22:
        x, y = rr.uniform(-105, 132), rr.uniform(-104, 104)
        if rim_at(x, y) > 0.95 or pale(x, y) < 2 or any(math.hypot(x - a, y - b) < r * 0.8 for a, b, r in KEEP):
            continue
        r = rr.uniform(0.5, 1.4)
        rock(('skala', 'mur2', 'mur')[k % 3], (x, y, soil(x, y) + 0.15 * r), (r, r * 0.8, r * 0.75), 900 + k, 7, 0.4)
        k += 1


# ---------------------------------------------------------------- the plants: burnt grain, low; the ring's swirl
def tuft(x, y, h, rr, a0=None):
    """Burnt stubble: four blades leaning with the wind, a straw one here and there."""
    a0 = rr.uniform(0, 3.1) if a0 is None else a0
    wind = 0.5 + 0.9 * V.noise(x, y, 30, 12)
    lx, ly = 0.55 * math.cos(wind), 0.55 * math.sin(wind)
    for k in range(4):
        a = a0 + k * 0.8 + rr.uniform(-0.2, 0.2)
        c, s = math.cos(a), math.sin(a)
        w = rr.uniform(0.24, 0.42)
        ox, oy, hh = x + rr.uniform(-0.75, 0.75), y + rr.uniform(-0.75, 0.75), h * rr.uniform(0.7, 1.15)
        z = soil(ox, oy)
        t = Vector((ox + lx * hh + rr.uniform(-0.3, 0.3), oy + ly * hh + rr.uniform(-0.3, 0.3), z + hh))
        tri(('zwegl', 'zwegl2', 'zwegl3', 'zwegl', 'zwegl2', 'niedopal')[rr.randrange(6)], (ox - c * w, oy - s * w, z - 0.2), (ox + c * w, oy + s * w, z - 0.2), t)


def plants():
    rr = random.Random(500)
    for k, (P, turn) in enumerate(FIELDS):
        cx, cy = sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P)
        c, s = math.cos(turn), math.sin(turn)
        for i in range(-16, 17):
            v = i * 3.7
            run = []
            for j in range(-33, 34):
                u = j * 2.05
                w = v + 1.5 * math.sin(u * 0.06 + k)
                x, y = cx + u * c - w * s, cy + u * s + w * c
                ok = inside(P, x, y) and pale(x, y) > 1.2 and rim_at(x, y) < 0.94 and all(math.hypot(x - a, y - b) > r * 0.72 for a, b, r in KEEP) and abs(gz(x + 1.5, y) - gz(x - 1.5, y)) + abs(gz(x, y + 1.5) - gz(x, y - 1.5)) < 2.2
                if ok:
                    if j % 4 == 0:
                        run.append((x, y))
                    if rr.random() < 0.95 * smooth(0.10, 0.34, V.noise(x, y, 14, 70)):
                        B.G = 'pole_%d' % k
                        tuft(x + rr.uniform(-0.4, 0.4), y + rr.uniform(-0.4, 0.4), rr.uniform(1.05, 1.65), rr)
                if (not ok or j == 33) and run:
                    if len(run) > 1:
                        B.G = 'pole_bruzdy'
                        ridge('gleba3' if i % 2 else 'gleba', run, 2.3, 0.4, rr)
                    run = []
    # the ring's edge: grain laid flat in one great turn
    B.G = 'pole_krag'
    cx, cy, r0 = ARENA
    for q, r in enumerate((16.2, 18.8, 21.4, 24.0)):
        n = int(TAU * r / 3.1)
        for i in range(n):
            a = TAU * i / n + rr.uniform(-0.05, 0.05)
            x, y = cx + r * math.cos(a), cy + r * math.sin(a)
            if V.noise(x, y, 7, 33) < 0.3 or seg_dt(x, y, (18, -21), (44, -40))[0] < 8:
                continue
            d = Vector((-math.sin(a), math.cos(a), 0)) + Vector((math.cos(a), math.sin(a), 0)) * rr.uniform(-0.15, 0.25)
            w = Vector((-d.y, d.x, 0)) * rr.uniform(0.5, 0.8)
            o = Vector((x, y, soil(x, y) + 0.06))
            e = o + d * rr.uniform(3.8, 5.0)
            e.z = soil(e.x, e.y) + 0.12
            m = o.lerp(e, 0.45)
            m.z += rr.uniform(0.3, 0.5)
            quadf(('zwegl2', 'zwegl3', 'sloma3', 'zwegl', 'niedopal')[rr.randrange(5)], o - w * 0.4, m - w, e, m + w)
    # dead grass at the feet of walls, crag, barn and mill, where nobody fights
    B.G = 'trawy'
    k = 0
    while k < 260:
        a, b, r = rr.choice(KEEP)
        t = rr.uniform(0, TAU)
        d = r * rr.uniform(0.55, 1.05)
        x, y = a + d * math.cos(t), b + d * math.sin(t)
        k += 1
        if pale(x, y) < 1 or rim_at(x, y) > 0.97 or math.hypot(x - TOR[0], y - TOR[1]) < 29 or math.hypot(x - MILL[0], y - MILL[1]) < 12.5 or abs(gz(x + 1, y) - gz(x - 1, y)) + abs(gz(x, y + 1) - gz(x, y - 1)) > 2:
            continue
        z = soil(x, y)
        for q in range(3):
            aa = rr.uniform(0, 3.1)
            tri(('sucha', 'sucha3', 'sloma3')[q], (x - 0.35 * math.cos(aa), y - 0.35 * math.sin(aa), z - 0.2), (x + 0.35 * math.cos(aa), y + 0.35 * math.sin(aa), z - 0.2), (x + rr.uniform(-0.9, 0.9), y + rr.uniform(-0.9, 0.9), z + rr.uniform(1.0, 1.8)))


def ridge(m, P, w, h, rr):
    L, C, Q = [], [], []
    n = len(P)
    for i, (x, y) in enumerate(P):
        a, b = P[max(0, i - 1)], P[min(n - 1, i + 1)]
        d = Vector((b[0] - a[0], b[1] - a[1], 0)).normalized()
        s = Vector((-d.y, d.x, 0)) * (w / 2 * rr.uniform(0.85, 1.15))
        z = soil(x, y) + 0.06
        L.append(Vector((x, y, z - 0.12)) + s)
        Q.append(Vector((x, y, z - 0.12)) - s)
        C.append(Vector((x, y, z + (0.02 if i in (0, n - 1) else h * rr.uniform(0.8, 1.2)))))
    for i in range(n - 1):
        quadf(m, L[i], C[i], C[i + 1], L[i + 1])
        quadf(m, C[i], Q[i], Q[i + 1], C[i + 1])


# ---------------------------------------------------------------- build
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ground()
    walls()
    drawn = terrain()
    way = tor()
    oak()
    mill()
    barn()
    giant()
    flock_signs()
    trees()
    farm()
    plants()
    footing(*drawn)
    sc = bpy.context.scene
    model = bpy.data.collections.new('krucze_pole')
    sc.collection.children.link(model)
    objs = []
    for g in sorted(B.BM):
        o = B.build_group(g, B.BM[g], model)
        objs.append(o)
        print('  %-24s %6d' % (o.name, B.tris([o])))
    B.BM.clear()
    bpy.context.view_layer.update()
    # what grows hides no monster (the owner, 2026-12-25)
    tall, *where = max(((o.matrix_world @ v.co).z - soil(*(o.matrix_world @ v.co).xy), o.name, *(o.matrix_world @ v.co).xy) for o in objs if o.name.startswith(('krucze_pole_', 'krucze_trawy'))
               for v in o.data.vertices if rim_at(*(o.matrix_world @ v.co).xy) < 0.95
               and not behind_wall(*(o.matrix_world @ v.co).xy))      # (a blade may lean out over a wall's edge)
    print('TALLEST PLANT', round(tall, 2), where)
    assert tall < 2.4, 'plants over a monster'       # (at most 1.9 from the foot; a slope falls away under a leaning tip)
    grain = [o for o in objs if o.name.startswith(('krucze_pole_', 'krucze_trawy'))]
    print('TRIS', B.tris(objs), 'grain', B.tris(grain), 'largest', max(B.tris([o]) for o in objs))
    ref = B.marker(model)
    bpy.context.view_layer.update()
    vs = [(o.matrix_world @ v.co) for o in objs for v in o.data.vertices]
    print('BBOX', [round(min(v[i] for v in vs), 1) for i in range(3)], [round(max(v[i] for v in vs), 1) for i in range(3)])
    print('LIGHTS', [tuple(round(c, 1) for c in p) for p in LIGHTS])
    with open(os.path.join(B.OUT, VER + '_kolizja.json'), 'w') as fh:
        json.dump({'solids': COL, 'way': [[round(c, 2) for c in p] for p in way], 'half': 2.7, 'keep': [[round(c, 1) for c in k] for k in KEEP],
                   'lights': [[round(c, 1) for c in p] for p in LIGHTS]}, fh, separators=(',', ':'))
    for o in objs + [ref]:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=os.path.join(B.OUT, VER + '.glb'), use_selection=True, export_yup=True, export_apply=True,
                              export_format='GLB', export_materials='EXPORT')


if __name__ == '__main__':
    main()
