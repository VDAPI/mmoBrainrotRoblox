"""Komnata Grimroka (bossy.sala-grimrok): the hall of Grimrok, the Goblin Warlord (level 20, the first boss).

Goblins built a throne hall out of everything they robbed on the trade road. The signature is the Beast Throne: a
crouching monster of broken merchant wagons, a battering ram, guard shields, wheels and a stolen town bell, with a
giant bear skull for a head (embers in its eyes and maw), a mane of captured spears and the seat between its ribs.
Behind it a palisade hung with looted shields and banners; round the walls timber walkways and towers; east and west
the war drum galleries.

Units: 1 = 1 stud. Origin = the fight's centre, game (0, 0, -10). Blender (x, y, z) -> game (x, z, -10 - y).
-Y = south (the entry). Repeated pieces are prototypes whose front looks at -Y, placed by PLACE (written to
uklad.json); the GLB holds every mesh once, at its first place.

    python3 build.py [--ver v2] [--no-render] [--samples 24] [--res 100] [--shots 1234] [--cam x,y,z,tx,ty,tz,lens]
"""
import json
import math
import os
import random
import sys

import bpy  # first: it brings bmesh and mathutils
import bmesh
from mathutils import Euler, Matrix, Vector

argv = sys.argv[1:]


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


HERE = os.path.dirname(os.path.abspath(__file__))
VER = arg('--ver', 'v2a')
PREFIX = 'grimrok_'
TAU = 2 * math.pi

# colour, Roblox material
PAL = {
    'drewno': ('#6A4E36', 'Wood'), 'drewno2': ('#553D2B', 'Wood'), 'drewno3': ('#7D6146', 'WoodPlanks'),
    'belki': ('#38291F', 'Wood'), 'kosc': ('#CDBF9F', 'Limestone'), 'kosc2': ('#A39474', 'Limestone'),
    'pustka': ('#17110E', 'SmoothPlastic'), 'zelazo': ('#44454C', 'Metal'), 'rdza': ('#74492F', 'CorrodedMetal'),
    'stal': ('#5A616A', 'Metal'), 'braz': ('#8A6733', 'Metal'), 'patyna': ('#5F7A6C', 'CorrodedMetal'),
    'lina': ('#93794F', 'Fabric'), 'futro': ('#4B382B', 'Fabric'), 'futro2': ('#6B5644', 'Fabric'),
    'skora': ('#9C8362', 'Fabric'), 'rudy': ('#4D261A', 'Fabric'), 'ochra': ('#66502C', 'Fabric'),
    'zielen': ('#343D2C', 'Fabric'), 'granat': ('#222E46', 'Fabric'), 'plotno': ('#554D3F', 'Fabric'),
    'szron': ('#7FA6BF', 'Fabric'), 'szron2': ('#B9CBD6', 'Fabric'), 'zloto': ('#C9A050', 'Metal'),
    'kamien': ('#565A60', 'Slate'), 'kamien2': ('#44484F', 'Slate'), 'ziemia': ('#3B332B', 'Ground'),
    'popiol': ('#5A5148', 'Ground'),
    'zar': ('#FF6A1E', 'Neon'), 'ogien': ('#FF9A3C', 'Neon'), 'plomien': ('#FFC26A', 'Neon'),
    'runa': ('#6FB8FF', 'Neon'),
}
CTX = {'t_podloga': '#39322B', 't_skala': '#454C57', 't_skala2': '#3E4450', 't_gracz': '#8FA0BC', 't_boss': '#6E8A4E',
       't_boss2': '#7A6048', 't_oko': '#FFD060'}
EMIT = {'zar': 5.0, 'ogien': 3.2, 'plomien': 5.0, 'runa': 4.0, 't_oko': 3.0}
METAL = {'zelazo': 0.5, 'stal': 0.55, 'braz': 0.6, 'zloto': 0.6, 'rdza': 0.2}

# Each material of a mesh is one MeshPart in Roblox, so pieces placed many times keep at most four of them.
_W = {'drewno3': 'drewno', 'belki': 'drewno2'}
MERGE = {
    'pomost': {**_W, 'zelazo': 'drewno2', 'kosc2': 'plotno', 'stal': 'plotno'},
    'wieza': _W, 'wieza_niska': _W, 'wieza_ruina': _W,
    'totem': {**_W, 'lina': 'rudy', 'ochra': 'rudy', 'kosc2': 'kosc'},
    'kosz_ognia': {'drewno': 'belki', 'drewno2': 'belki', 'drewno3': 'belki', 'zar': 'ogien', 'rdza': 'zelazo'},
    'beben': {'drewno3': 'drewno', 'drewno2': 'belki', 'lina': 'skora'},
    'galeria': {**_W, 'lina': 'drewno2', 'zelazo': 'drewno2', 'kosc2': 'kosc'},
    'lup_skrzynie': {**_W, 'rdza': 'zelazo', 'lina': 'plotno', 'skora': 'plotno'},
    'lup_woz': {**_W, 'rdza': 'zelazo'},
    'tron_cialo': {'drewno3': 'drewno', 'belki': 'drewno2', 'futro': 'futro2'},
    'tron_grzywa': {'drewno3': 'drewno2', 'belki': 'drewno2', 'futro': 'futro2', 'rdza': 'stal', 'zielen': 'plotno', 'ochra': 'plotno'},
    'tron_ozdoby': {'drewno3': 'drewno', 'belki': 'drewno2', 'zielen': 'rudy', 'rdza': 'zelazo'},
    'tron_siedzisko': {'drewno3': 'drewno', 'drewno2': 'belki', 'futro': 'futro2'},
    'podest': {'belki': 'drewno2'},
    'sciana_e': _W, 'sciana_w': _W,
    'sztandary': {'granat': 'szron', 'lina': 'belki'},
    'stojak': {**_W, 'kamien2': 'kamien'},
    'kly_wejscia': {'belki': 'rudy'},
    'belki_stropu': {},
}

# ------------------------------------------------------------------------------------------- geometry store
BM = {}
G = 'x'
XF = Matrix.Identity(4)
FIRE = []


def mtx(c, rot=(0, 0, 0)):
    return Matrix.Translation(Vector(c)) @ Euler(rot, 'XYZ').to_matrix().to_4x4()


class at:
    """with at(c, rx, ry, rz): build in a local frame."""

    def __init__(self, c=(0, 0, 0), rx=0.0, ry=0.0, rz=0.0, M=None):
        self.M = M if M is not None else mtx(c, (rx, ry, rz))

    def __enter__(self):
        global XF
        self.old = XF
        XF = XF @ self.M

    def __exit__(self, *a):
        global XF
        XF = self.old


def store(m):
    m = MERGE.get(G, {}).get(m, m)
    return BM.setdefault(G, {}).setdefault(m, bmesh.new())


def mesh(m, verts, faces):
    b = store(m)
    vs = [b.verts.new(XF @ Vector(v)) for v in verts]
    for f in faces:
        b.faces.new([vs[i] for i in f])


def hull(m, pts, M=None):
    b = bmesh.new()
    vs = [b.verts.new(Vector(p) if M is None else M @ Vector(p)) for p in pts]
    r = bmesh.ops.convex_hull(b, input=vs)
    junk = list({g for g in r['geom_interior'] + r['geom_unused'] if isinstance(g, bmesh.types.BMVert)})
    if junk:
        bmesh.ops.delete(b, geom=junk, context='VERTS')
    bmesh.ops.dissolve_limit(b, angle_limit=0.01, verts=b.verts, edges=b.edges)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    b.verts.index_update()
    mesh(m, [v.co.copy() for v in b.verts], [[v.index for v in f.verts] for f in b.faces])
    b.free()


def box(m, c, s, rot=(0, 0, 0)):
    x, y, z = s[0] / 2, s[1] / 2, s[2] / 2
    M = mtx(c, rot)
    v = [M @ Vector(p) for p in ((-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
                                 (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z))]
    mesh(m, v, [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])


def along(a, b):
    a, b = Vector(a), Vector(b)
    d = b - a
    return Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(), d.length


def beam(m, a, b, t, w=None, roll=0.0):
    M, L = along(a, b)
    with at(M=M @ Matrix.Rotation(roll, 4, 'Z')):
        box(m, (0, 0, L / 2), (w or t, t, L))


def log(m, a, b, r1, r2=None, n=6, end=None, tip=0.0):
    """Round timber a -> b; tip > 0 sharpens the far end; end = colour of the sawn faces."""
    r2 = r1 if r2 is None else r2
    M, L = along(a, b)
    v = [(r * math.cos(TAU * (i + .5) / n), r * math.sin(TAU * (i + .5) / n), z)
         for r, z in ((r1, 0), (r2, L)) for i in range(n)]
    side = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    with at(M=M):
        if tip:
            mesh(m, v, side + [tuple(reversed(range(n)))])
            top = [(r2 * math.cos(TAU * (i + .5) / n), r2 * math.sin(TAU * (i + .5) / n), L) for i in range(n)]
            mesh(end or m, top + [(0, 0, L + tip)], [(i, (i + 1) % n, n) for i in range(n)])
        elif end:
            mesh(m, v, side)
            mesh(end, v, [tuple(reversed(range(n))), tuple(range(n, 2 * n))])
        else:
            mesh(m, v, side + [tuple(reversed(range(n))), tuple(range(n, 2 * n))])


def tube(m, pts, radii, n=6, flat=1.0):
    """Lofted tube through pts (tusks, ribs, horns); radius 0 at an end = a point."""
    P = [Vector(p) for p in pts]
    v, rings = [], []
    ref = Vector((0.13, 0.31, 0.94)).normalized()
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        a = d.cross(ref)
        if a.length < 0.05:
            a = d.cross(Vector((1, 0, 0)))
        a.normalize()
        b = d.cross(a)
        r = radii[i]
        if r < 1e-3:
            rings.append([len(v)])
            v.append(p)
        else:
            rings.append(list(range(len(v), len(v) + n)))
            v += [p + a * r * math.cos(TAU * k / n) + b * r * flat * math.sin(TAU * k / n) for k in range(n)]
    f = []
    for A, B in zip(rings, rings[1:]):
        for k in range(n):
            j = (k + 1) % n
            if len(A) == 1:
                f.append((A[0], B[j], B[k]))
            elif len(B) == 1:
                f.append((A[k], A[j], B[0]))
            else:
                f.append((A[k], A[j], B[j], B[k]))
    if len(rings[0]) > 1:
        f.append(tuple(reversed(rings[0])))
    if len(rings[-1]) > 1:
        f.append(tuple(rings[-1]))
    mesh(m, v, f)


def arc3(a, b, c, k=6):
    """Quadratic curve a -> c pulled towards b."""
    a, b, c = Vector(a), Vector(b), Vector(c)
    return [a * (1 - t) ** 2 + b * 2 * t * (1 - t) + c * t * t for t in (i / k for i in range(k + 1))]


def cyl(m, c, r, h, n=8, r2=None, rot=(0, 0, 0), cap=None):
    r2 = r if r2 is None else r2
    v = [(rr * math.cos(TAU * (i + .5) / n), rr * math.sin(TAU * (i + .5) / n), z)
         for rr, z in ((r, 0), (r2, h)) for i in range(n)]
    side = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    with at(M=mtx(c, rot)):
        mesh(m, v, side + [tuple(reversed(range(n)))] + ([] if cap else [tuple(range(n, 2 * n))]))
        if cap:
            mesh(cap, v[n:], [tuple(range(n))])


def lathe(m, prof, n=12, close=True):
    v = [(r * math.cos(TAU * i / n), r * math.sin(TAU * i / n), z) for r, z in prof for i in range(n)]
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i)
         for k in range(len(prof) - 1) for i in range(n)]
    if close:
        f.append(tuple(range((len(prof) - 1) * n, len(prof) * n)))
    mesh(m, v, f)


def rock(m, c, s, seed, n=11):
    rr = random.Random(seed)
    pts = []
    for _ in range(n):
        z = rr.uniform(-1, 1)
        a = rr.uniform(0, TAU)
        q = math.sqrt(1 - z * z)
        k = rr.uniform(.75, 1)
        pts.append((q * math.cos(a) * k * s[0], q * math.sin(a) * k * s[1], z * k * s[2]))
    hull(m, pts, mtx(c, (0, 0, rr.uniform(0, 6))))


# ------------------------------------------------------------------------------------------- goblin vocabulary
WOODS = ('drewno', 'drewno2', 'drewno3')


def flame(c, s=1.0, seed=0):
    rr = random.Random(seed)
    x, y, z = c
    for k, (r, h, m) in enumerate(((1.0, 3.4, 'ogien'), (0.62, 2.5, 'plomien'), (0.62, 2.2, 'ogien'))):
        a = rr.uniform(0, TAU)
        d = 0 if k < 2 else 0.75
        px, py = x + math.cos(a) * d * s, y + math.sin(a) * d * s - (0.35 * s if k == 1 else 0)
        lx, ly = rr.uniform(-.3, .3) * s, rr.uniform(-.3, .3) * s
        tube(m, [(px, py, z - .1), (px, py, z + h * .28 * s), (px + lx, py + ly, z + h * .62 * s),
                 (px + lx * .4, py + ly * .4, z + h * s)], [r * .55 * s, r * s, r * .5 * s, 0], 4)


def wheel(M, r=4.0, w=0.8, spokes=8, broken=0, m='drewno2', n=11):
    """Wagon wheel in the local XZ plane, front -Y; `broken` rim pieces are missing."""
    with at(M=M):
        for i in range(n):
            if i < broken:
                continue
            a0, a1 = TAU * i / n, TAU * (i + 1) / n
            v = [(rr * math.cos(a), y, rr * math.sin(a)) for a in (a0, a1) for rr in (r * .84, r) for y in (-w / 2, w / 2)]
            f = [(0, 4, 6, 2), (1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3)]
            if broken and i in (broken, n - 1):
                f.append((0, 2, 3, 1) if i == broken else (4, 5, 7, 6))
            mesh(m, v, f)
        for i in range(spokes):
            a = TAU * (i + .5) / spokes
            if a / TAU * n < broken - .3:
                continue
            beam('drewno3', (math.cos(a) * r * .15, 0, math.sin(a) * r * .15),
                 (math.cos(a) * r * .87, 0, math.sin(a) * r * .87), w * .5, w * .62)
        cyl('zelazo', (0, w * .75, 0), r * .2, w * 1.7, 5, r * .15, (math.pi / 2, 0, 0))


KITE = [(-1, .95), (-.5, 1.1), (.5, 1.1), (1, .95), (.95, .1), (.6, -.65), (0, -1.25), (-.6, -.65), (-.95, .1)]


def shield(M, kind, s, field, sign='kosc2', rim='zelazo'):
    """Looted shield, face to -Y. kind: 'k' kite (guards), 'o' round (goblins, mercenaries), 't' tall plank."""
    with at(M=M):
        if kind == 'o':
            n = 9
            o = [(math.cos(TAU * i / n) * s, math.sin(TAU * i / n) * s) for i in range(n)]
        elif kind == 'k':
            o = [(x * s * .88, z * s * .95) for x, z in KITE]
        else:
            o = [(-.72 * s, -1.15 * s), (.72 * s, -1.2 * s), (.72 * s, 1.0 * s), (.3 * s, 1.2 * s), (-.3 * s, 1.1 * s),
                 (-.72 * s, 1.15 * s)]
        area = sum(o[i][0] * o[(i + 1) % len(o)][1] - o[(i + 1) % len(o)][0] * o[i][1] for i in range(len(o)))
        if area < 0:
            o = o[::-1]
        n = len(o)
        inn = [(x * .84, z * .84) for x, z in o]
        v = [(x, 0.0, z) for x, z in o] + [(x, -.1 * s, z) for x, z in o] + [(x, -.13 * s, z) for x, z in inn]
        mesh(rim, v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] +
             [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)])
        face = [(x, -.13 * s, z) for x, z in inn] + [(0, -.27 * s, 0)]
        mesh(field, face, [(i, (i + 1) % n, n) for i in range(n)])
        if sign == 'pas':       # diagonal stripe
            hull('ochra', [(x * s, y * s, z * s) for x, z in ((-.62, -.3), (-.62, -.02), (.62, .3), (.62, .58))
                           for y in (-.12, -.27)])
        elif sign == 'umbo':
            cyl('zelazo', (0, -.2 * s, 0), .3 * s, .22 * s, 5, .12 * s, (math.pi / 2, 0, 0))
        elif sign == 'slad':    # goblin claw mark: three slashes
            for k in (-1, 0, 1):
                hull('kosc2', [((k * .28 + dx) * s, y * s, z * s) for dx, z in ((-.05, .5), (.09, .5), (-.2, -.45))
                               for y in (-.2, -.3)])


NSH = [0]


def rand_shield(M, s, rr):
    """Dirty looted shields; every third one is plain wood or steel."""
    NSH[0] += 1
    q = rr.random()
    if NSH[0] % 3 == 0:
        field, sign = rr.choice((('drewno', 'umbo'), ('stal', ''), ('drewno2', 'umbo'), ('stal', 'umbo')))
    else:
        field, sign = rr.choice((('granat', 'pas'), ('granat', ''), ('rudy', 'slad'), ('rudy', 'umbo'), ('drewno2', 'slad')))
    kind = 'k' if q < .42 else 'o' if q < .82 else 't'
    shield(M, kind, s * (.98 if kind == 'o' else 1), field, sign, 'zelazo' if kind != 't' else 'belki')


def banner(M, w, h, m, hem, seed=0, sign=None, tail=0.16):
    """Cloth in the local XZ plane, hung from z = 0 down, front -Y; torn hem. The rod ends flush: no cross shape."""
    rr = random.Random(seed)
    nu, nv = 4, 5
    with at(M=M):
        v = []
        for j in range(nv + 1):
            for i in range(nu + 1):
                u, t = i / nu, j / nv
                z = -t * h
                if j == nv:
                    z += h * (rr.uniform(.12, .3) if i % 2 else rr.uniform(-.1, .1))
                y = math.sin(u * 5.5 + seed) * .07 * w * (.4 + t) + math.sin(t * 5 + seed) * .05 * w
                v.append(((u - .5) * w * (1 - .1 * t), y - .25, z))
        k = nu + 1
        for j in range(nv):
            q = [v[j * k + i] for i in range(k)] + [v[(j + 1) * k + i] for i in range(k)]
            b = [(x, y + .22, z) for x, y, z in q]
            f = [(i, k + i, k + i + 1, i + 1) for i in range(nu)]
            g = [(2 * k + a, 2 * k + d, 2 * k + c, 2 * k + b_) for a, b_, c, d in f]
            mesh(hem if j in (0, nv - 1) else m, q + b, f + g)
        log('belki', (-w / 2 - .4, 0, .15), (w / 2 + .4, 0, .15), .28, n=5)
        if sign:
            c = v[2 * k + 2]
            with at((0, c[1] - .85, -h * .42)):
                (claws if sign == 'slad' else skull_mark)('kosc2', w * .3)


def claws(m, s):
    """Four slashes raked across the cloth (XZ plane, facing -Y)."""
    for k in range(4):
        x = (k - 1.5) * .52
        q = .18 * abs(k - 1.4)
        mesh(m, [(p * s, 0, z * s) for p, z in ((x + .34, 1.15 - q), (x + .52, 1.05 - q), (x + .12, -.1), (x - .42, -1.2 + q),
                                               (x - .14, .0))], [(0, 4, 3, 2, 1)])


def skull_mark(m, s):
    """A crude painted beast skull: brow, two sockets left open, a split muzzle."""
    for sx in (-1, 1):
        for p in (((0, 1.0), (0, .45), (.95, .75), (.8, 1.15)), ((0, .45), (0, -.15), (.3, -.1), (.28, .5)),
                  ((.95, .75), (.72, .7), (.74, -.05), (1.05, .2)), ((.0, -.15), (.1, -1.2), (.5, -1.05), (.74, -.05))):
            q = [(sx * x * s, 0, z * s) for x, z in p]
            mesh(m, q, [(0, 1, 2, 3) if sx > 0 else (3, 2, 1, 0)])


def paw(m, s):
    """Bear paw print (Grimrok's mark) on the XZ plane, facing -Y."""
    def blob(x, z, rx, rz, n=7):
        mesh(m, [(x + rx * math.cos(TAU * i / n), 0, z + rz * math.sin(TAU * i / n)) for i in range(n)],
             [tuple(range(n))])
    blob(0, -.25 * s, .62 * s, .48 * s, 8)
    for k in range(4):
        x = (k - 1.5) * .42 * s
        blob(x, (.52 - abs(k - 1.5) * .13) * s, .16 * s, .24 * s, 6)


def lash(c, r, ax, w=0.9, m='lina', n=7):
    """Rope lashing: a short collar round a post along axis `ax`."""
    M, _ = along((0, 0, 0), ax)
    with at(M=Matrix.Translation(Vector(c)) @ M):
        cyl(m, (0, 0, -w / 2), r, w, n)


def crate(c, s, rz=0.0, seed=0):
    m = WOODS[seed % 3]
    with at(c, rz=rz):
        box(m, (0, 0, s / 2), (s * .92, s * .92, s * .94))
        for sx in (-1, 1):
            for sy in (-1, 1):
                box('belki', (sx * s * .44, sy * s * .44, s / 2), (s * .16, s * .16, s))
        for z in (.08, .92):
            box('belki', (0, 0, z * s), (s * .96, s * .96, s * .14))


def barrel(c, r, h, rot=(0, 0, 0), m='drewno'):
    with at(M=mtx(c, rot)):
        lathe(m, [(r * .8, 0), (r, h * .5), (r * .8, h)], 7)
        for z in (.2, .72):
            cyl('rdza', (0, 0, z * h), r * 1.0, h * .09, 7)


def wagon(M, L=16.0, W=9.0, H=4.5, seed=0, hoops=0, holes=.12):
    """Wagon box: floor z = 0, length along local Y, open at the top (+Z)."""
    rr = random.Random(seed)
    with at(M=M):
        n = int(W / 1.75)
        for i in range(n):                                             # floor boards
            if rr.random() < holes:
                continue
            x = -W / 2 + W * (i + .5) / n
            box(rr.choice(WOODS), (x, rr.uniform(-.7, .7), 0), (W / n - .16, L + rr.uniform(-1.4, .8), .5))
        for y in (-.36, 0, .36):
            box('belki', (0, y * L, -.55), (W + .8, .8, .8))
        for s in (-1, 1):                                              # sides
            for k in range(3):
                if rr.random() < holes:
                    continue
                box(rr.choice(WOODS), (s * (W / 2 + .1 * k), rr.uniform(-.6, .6), .9 + k * H / 3),
                    (.45, L * rr.uniform(.88, 1.03), H / 3 - .16), (0, s * .08, rr.uniform(-.02, .02)))
            for y in (-.4, 0, .4):
                box('belki', (s * (W / 2 + .5), y * L, H / 2), (.5, .8, H + .8), (0, s * .08, 0))
        for k in range(hoops):                                         # bare canvas hoops
            y = L * (-.35 + .7 * k / max(1, hoops - 1))
            p = [(W / 2 * math.cos(a) * 1.02, y, H + W * .52 * math.sin(a)) for a in (math.pi * i / 6 for i in range(7))]
            tube('drewno3', p, [.28] * 7, 4)


# ------------------------------------------------------------------------------------------- the bear skull
def bear_skull():
    """Giant bear skull, face to -Y, origin at the back of the head. Huge dark sockets, a small triangular nose hole."""
    US = (0, .08, .18, .28, .36, .42, .48, .53, .58, .63, .69, .78, .88, .95, 1)
    NU, NT = len(US) - 1, 24

    def lerp(tab, u):
        for (a, x), (b, y) in zip(tab, tab[1:]):
            if u <= b:
                t = (u - a) / (b - a)
                t = t * t * (3 - 2 * t)
                return x + (y - x) * t
        return tab[-1][1]
    HW = [(0, 2.6), (.12, 4.8), (.34, 6.0), (.5, 5.7), (.62, 4.0), (.75, 2.9), (.9, 2.6), (1, 1.7)]
    TOP = [(0, 3.4), (.15, 6.6), (.34, 7.9), (.46, 7.5), (.6, 4.1), (.78, 3.2), (.94, 2.8), (1, 2.2)]
    BOT = [(0, -1.0), (.2, -2.0), (.5, -2.2), (.8, -2.0), (1, -1.4)]
    L = 18.0
    pits = [Vector((s * 3.3, -9.6, 4.4)) for s in (-1, 1)]
    v = []
    for u in US:
        w, zt, zb = lerp(HW, u), lerp(TOP, u), lerp(BOT, u)
        for j in range(NT):
            a = TAU * (j + .5) / NT
            ca, sa = math.cos(a), math.sin(a)
            x = w * math.copysign(abs(ca) ** .85, ca)
            zc = 0.6
            z = zc + ((zt - zc) if sa > 0 else (zc - zb)) * math.copysign(abs(sa) ** .8, sa)
            if sa > .8:                                               # sagittal crest and the dip between the brows
                z += .8 * (sa - .8) / .2 * (1 if u < .4 else -.4 if u < .62 else 0)
            p = Vector((x, -u * L, z))
            for c in pits:
                d = Vector(((p.x - c.x) / 2.9, (p.y - c.y) / 4.0, (p.z - c.z) / 3.2)).length
                if d < 1:
                    p = p + (Vector((c.x * .45, -5.0, 2.4)) - p) * .62 * (1 - d ** 3)
            v.append(p)
    f = []
    for i in range(NU):
        for j in range(NT):
            k = (j + 1) % NT
            q = (i * NT + j, i * NT + k, (i + 1) * NT + k, (i + 1) * NT + j)
            f.append(q)
    f.append(tuple(reversed(range(NT))))
    f.append(tuple(range(NU * NT, NU * NT + NT)))
    mesh('kosc', v, f)
    # nose hole: a small upright triangle on the blunt muzzle, split by a thin bone
    hull('pustka', [(x, y, z) for y in (-18.12, -16.5) for x, z in ((-.88, -.35), (.88, -.35), (.42, 1.1), (-.42, 1.1), (0, 1.75))])
    beam('kosc2', (0, -18.2, -.4), (0, -18.2, .7), .22)
    # eye sockets: a slanted bone rim (the brow sinks towards the nose), black inside, one small ember deep down
    EYE = [(-1.75, -1.1), (-1.75, -.2), (.2, .9), (1.65, 1.35), (2.25, .3), (2.0, -1.0), (.8, -2.0), (-.9, -1.95)]
    for s in (-1, 1):
        with at((s * 3.2, -10.9, 4.4), rx=math.radians(-22), rz=math.radians(s * 27)):
            n = len(EYE)
            rim = lambda k, y, up=0: [(s * x * k, y - (up if i in (1, 2, 3) else 0), z * k + ({1: .5, 2: .6, 3: .1}.get(i, 0) if k > 1.1 else 0)) for i, (x, z) in enumerate(EYE)]
            v = rim(1.55, 3.4) + rim(1.24, -.35, 1.5) + rim(1.0, -.1, 1.3) + rim(.9, 1.5)
            mesh('kosc', v, [(q * n + i, q * n + (i + 1) % n, q * n + n + (i + 1) % n, q * n + n + i)
                             for q in range(2) for i in range(n)])
            mesh('pustka', v[2 * n:], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(range(n, 2 * n))])
            rock('zar', (s * .1, 1.0, -.1), (.5, .4, .5), 5, 8)
    for s in (-1, 1):
        tube('kosc', [(s * 5.2, -4.4, .9), (s * 7.5, -7.0, .7), (s * 7.4, -10.2, .5), (s * 5.4, -12.4, .2),
                      (s * 3.0, -13.2, -.3)], [1.0, 1.15, 1.2, 1.05, .7], 5)      # cheekbones
        tube('kosc2', [(s * 2.1, -16.0, -1.0), (s * 2.7, -16.9, -3.7), (s * 2.4, -16.2, -6.7)], [.85, .56, 0], 5)
        for k in range(4):
            cyl('kosc2', (s * (2.7 + k * .3), -13.8 + k * 1.8, -1.6), .7, 1.4, 4, .15, (math.pi, 0, 0))
        for x in (.45, 1.25):
            cyl('kosc2', (s * x, -17.4, -1.2), .4, 1.2, 4, .12, (math.pi, 0, 0))
    # lower jaw: open, tilted down, wide
    with at((0, -3.6, -2.4), rx=math.radians(22)):
        for s in (-1, 1):
            tube('kosc', [(s * 5.9, .4, 2.4), (s * 6.1, -1.2, -1.6), (s * 5.3, -6.4, -2.2), (s * 3.7, -11.2, -1.9),
                          (0, -13.4, -1.5)], [.8, 1.5, 1.35, 1.25, 1.3], 6)
            tube('kosc2', [(s * 2.9, -12.2, -1.1), (s * 3.4, -12.9, .9), (s * 3.1, -12.4, 2.8)], [.75, .5, 0], 5)
            for k in range(4):
                cyl('kosc2', (s * (3.9 + k * .4), -10.2 + k * 1.8, -1.1), .62, 1.25, 4, .15)
            for x in (.7, 1.8):
                cyl('kosc2', (s * x, -13.3 + x * .25, -.8), .42, 1.1, 4, .12)
    rock('zar', (0, -5.5, -2.9), (2.2, 2.8, .7), 12, 10)                       # the ember bed in the maw


# ------------------------------------------------------------------------------------------- the Beast Throne
TY = 106.0      # throne on the hall axis (game z -116)
TS = 1.3        # the throne's scale
DZ = 4.0        # dais


def throne():
    global G
    rr = random.Random(20)
    G = 'tron_cialo'
    # torso: two wagons on their tails, leaning together over the seat, a third one behind as the spine
    wagon(mtx((-6.6, 5.0, 11.5), (math.radians(82), math.radians(9), 0)), 23, 10, 5, 31, holes=.08)
    wagon(mtx((6.6, 5.0, 11.5), (math.radians(82), math.radians(-9), 0)), 23, 10, 5, 32, holes=.08)
    # shoulders: wagon halves lying across
    for s in (-1, 1):
        wagon(mtx((s * 14.0, 3.4, 15.0), (math.radians(14), math.radians(s * 24), math.radians(90 + s * 10))), 12, 9.5,
              4.6, 34 + s, holes=.15)
        log('belki', (s * 3, 6, 25), (s * 21, 3, 15.5), 1.1, .9, 6, 'drewno3')
        # hips: a wagon wreck at each side
        wagon(mtx((s * 16.5, 7.0, 5.4), (math.radians(-8), math.radians(s * 62), math.radians(s * 14))), 13, 9, 4,
              44 + s, holes=.25)
    # broken boards sticking out of the heap
    for k in range(18):
        s = -1 if k % 2 else 1
        a = rr.uniform(.25, 1.35)
        p = Vector((s * rr.uniform(9, 17), rr.uniform(1, 8), rr.uniform(1, 17)))
        q = p + Vector((s * math.cos(a) * rr.uniform(6, 11), rr.uniform(-4, 0), math.sin(a) * rr.uniform(4, 9)))
        beam(rr.choice(WOODS), p, q, .4, rr.uniform(1.0, 1.7), rr.uniform(-.5, .5))

    G = 'tron_cialo'
    for s in (-1, 1):
        sh, el, wr = Vector((s * 15.5, -1.5, 18.5)), Vector((s * 20.5, -5.5, 9.6)), Vector((s * 15.8, -14.6, 3.6))
        for k in range(4):                                                      # upper arm: a lashed bundle of shafts
            a = TAU * k / 4 + .5
            o = Vector((math.cos(a) * 1.25, math.sin(a) * 1.25, 0))
            log(WOODS[k % 3], sh + o + Vector((0, 0, rr.uniform(0, 1.6))), el + o * .9 - Vector((0, 0, .8)), 1.35, 1.2, 6,
                'drewno3')
        d = (el - sh)
        for t in (.3, .72):
            lash(sh + d * t, 2.9, d, 1.2)
        log('drewno2', el + (el - wr).normalized() * 3.4, wr, 2.5, 2.3, 8, 'drewno3')   # forearm: the battering ram
        d = wr - el
        for t in (-.1, .32, .78):
            lash(el + d * t, 2.75, d, .9, 'zelazo', 8)
        rock('futro', el + Vector((0, 0, 1.2)), (3.6, 3.4, 2.8), 60 + s, 11)            # fur at the elbow
        with at(wr, rz=math.radians(-s * 12)):                                          # the paw
            if s > 0:                                                                   # the ram's iron head
                M, _ = along((0, 0, 0), wr - el)
                with at(M=M):
                    lathe('zelazo', [(2.75, -1.0), (3.0, .6), (2.2, 2.4), (1.2, 3.2)], 8)
            rock('futro2', (0, .6, -.3), (4.1, 3.8, 3.0), 70 + s, 12)
            for k in range(4):
                x = (k - 1.5) * 1.9
                tube('kosc', [(x, -2.2, .2), (x * 1.12, -4.6, .3), (x * 1.18, -6.2, -1.3), (x * 1.2, -6.6, -3.3)],
                     [.95, .85, .6, 0], 5)

    G = 'tron_cialo'
    # spine and ribs round the seat
    for k in range(5):
        z = 9.5 + k * 3.6
        rock('kosc2', (0, 2.0 - k * .1, z), (2.0, 1.5, 1.5), 80 + k, 12)
    for k in range(4):
        z = 9.2 + k * 4.2
        w = (9.8, 11.4, 11.6, 9.8)[k]
        for s in (-1, 1):
            p = [(s * 1.0, 1.6, z + .8), (s * w * .55, 1.0, z + 2.6), (s * w * .95, -2.0, z + 1.6),
                 (s * w, -5.6, z - 1.0), (s * w * .74, -8.2, z - 2.9), (s * w * .52, -8.8, z - 3.6)]
            tube('kosc' if k % 2 else 'kosc2', p, [1.0, 1.0, .95, .85, .65, .3], 5, .8)
    # neck: logs from the torso to the skull
    for s in (-1, 1):
        log('belki', (s * 2.4, 5.5, 18), (s * 1.8, 1.0, 31.5), 1.5, 1.2, 6)
    log('drewno2', (0, 6.5, 16), (0, 2.6, 34), 1.8, 1.4, 6)
    for z in (22, 26):
        lash((0, 5.0 - (z - 20) * .12, z), 4.4, (0, -.25, 1), 1.1)

    G = 'tron_czaszka'
    with at((0, 4.2, 31.0), rx=math.radians(24)):
        bear_skull()

    G = 'tron_grzywa'
    # mane: captured spears, pikes and wagon shafts in a fan behind the skull
    n = 19
    for k in range(n):
        a = math.radians(-6 + 192 * k / (n - 1))
        L = (27 if k % 2 else 22.5) + rr.uniform(-1.4, 1.4) + 2.0 * (abs(math.cos(a)) > .7)
        L = min(L, 19.5 / max(.2, math.sin(a)) if math.sin(a) > .5 else L)
        c = Vector((0, 6.0, 23))
        d = Vector((math.cos(a), rr.uniform(.02, .16), math.sin(a)))
        log(WOODS[k % 3] if k % 3 else 'belki', c + d * 6, c + d * L, .5, .36, 4)
        M, _ = along(c + d * L, c + d * (L + 1))
        with at(M=M @ Matrix.Rotation(rr.uniform(-.3, .3), 4, 'Z')):
            w = .95 if k % 2 else 1.3
            h = 4.6 if k % 2 else 3.4
            mesh('stal' if k % 4 else 'rdza', [(0, 0, -.4), (w, 0, h * .3), (0, .34, h * .3), (-w, 0, h * .3),
                                               (0, -.34, h * .3), (0, 0, h)],
                 [(0, 2, 1), (0, 3, 2), (0, 4, 3), (0, 1, 4), (1, 2, 5), (2, 3, 5), (3, 4, 5), (4, 1, 5)])
        if k % 4 == 1:                                                             # a rag tied under the head
            q = c + d * (L - 2.2)
            t = Vector((-d.z, 0, d.x)) * (1 if a < math.pi / 2 else -1)
            m = ('rudy', 'ochra', 'zielen')[k % 3]
            mesh(m, [q, q - d * 3, q - t * 4.2 - d * 2.7 - Vector((0, 0, 1.4)), q - Vector((0, .15, 0)),
                     q - d * 3 - Vector((0, .15, 0)), q - t * 4.2 - d * 2.7 - Vector((0, .15, 1.4))],
                 [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])
    # fur collar under the skull
    for k in range(9):
        a = math.radians(-20 + 220 * k / 8)
        x, z = math.cos(a) * 7.4, math.sin(a) * 5.0
        hull('futro' if k % 2 else 'futro2', [(x * .55, 3.0, 25 + z * .5), (x * .6, 6.0, 25 + z * .6),
                                              (x - 2.0, 4.6, 24.5 + z), (x + 2.0, 4.6, 24.5 + z),
                                              (x * 1.55, 3.4, 23.5 + z * 1.5)])

    G = 'tron_ozdoby'
    # viewer's left shoulder: a great wheel; right shoulder: the stolen town bell
    wheel(mtx((-19.0, -3.2, 19.4), (math.radians(-10), math.radians(12), math.radians(-14))), 7.2, 1.3, 9, 0, n=14)
    wheel(mtx((23.5, -1.0, 5.6), (math.radians(-14), math.radians(20), math.radians(24))), 5.2, 1.0, 8, 3)
    wheel(mtx((-24.0, .5, 4.6), (math.radians(-16), 0, math.radians(-20))), 4.6, 1.0, 8, 0, 'drewno')
    with at((18.8, -2.4, 16.8), ry=math.radians(20), rx=math.radians(10)):
        lathe('braz', [(6.2, -.2), (6.3, .5), (5.2, 1.9), (4.4, 4.4), (4.0, 6.8), (3.2, 8.3), (1.6, 9.0)], 12)
        lathe('patyna', [(4.62, 3.6), (4.72, 3.8), (4.56, 4.6), (4.3, 4.6)], 12, False)
        lathe('patyna', [(5.75, 1.2), (5.85, 1.4), (5.5, 1.9), (5.1, 1.9)], 12, False)
        cyl('pustka', (0, 0, -.25), 5.6, .1, 12)
        tube('braz', arc3((-1.3, 0, 8.7), (0, 0, 13.4), (1.3, 0, 8.7), 5), [.5] * 6, 5)
        hull('pustka', [(-.2, -6.0, .1), (.25, -6.0, .1), (.9, -5.05, 2.0), (.3, -4.55, 4.4), (.45, -4.9, 2.2),
                        (-.1, -6.45, .3)])                                                    # a crack
    # shields as scales over the shoulders, flanks and arms
    for s in (-1, 1):
        for x, y, z, sz, rx, ry, rz in ((9.6, -1.2, 25.2, 3.0, -.45, .35, .25), (12.8, -4.4, 11.8, 2.9, -.3, .1, .2),
                                        (13.6, -1.8, 5.2, 3.1, -.35, -.1, .15), (6.4, -.6, 21.6, 2.5, -.2, .2, .1),
                                        (20.4, -4.6, 13.6, 2.6, -.4, .15, .5)):
            rand_shield(mtx((s * x, y, z), (rx, s * ry, s * rz)), sz, rr)

    G = 'tron_siedzisko'
    crate((-5.8, -3.6, 0), 5.0, .12, 1)
    crate((5.8, -3.2, 0), 5.0, -.1, 2)
    box('belki', (0, -2.2, 2.4), (9.6, 7.0, 4.8))
    box('drewno3', (0, -2.6, 5.2), (12.4, 8.6, 1.0))
    for s in (-1, 1):                                                          # arm rests: iron-bound chests, boar tusks
        box('drewno2', (s * 6.6, -3.0, 7.4), (2.8, 7.4, 3.4))
        for y in (-5.4, -.8):
            box('zelazo', (s * 6.6, y, 7.45), (3.0, .7, 3.6))
        tube('kosc', [(s * 6.6, -6.4, 7.6), (s * 7.3, -9.0, 7.9), (s * 8.6, -10.4, 10.2), (s * 8.4, -9.8, 12.6)],
             [.9, .8, .55, 0], 5)
    hull('futro2', [(x, y, z) for x in (-4.6, 4.6) for y, z in ((-6.9, 5.8), (1.4, 5.8), (1.2, 6.9), (-6.2, 6.7))])
    for k in range(5):                                                         # the pelt over the front edge
        x = (k - 2) * 1.8
        hull('futro' if k % 2 else 'futro2', [(x - 1.1, -6.6, 6.7), (x + 1.1, -6.6, 6.7), (x - 1.0, -7.3, 5.6),
                                              (x + 1.0, -7.3, 5.6), (x, -7.6, 2.4 + (k % 2) * 1.2), (x, -6.8, 4)])
    shield(mtx((0, .2, 13.2), (-.12, 0, 0)), 'k', 5.4, 'rudy', '', 'zelazo')     # back rest: a great pavise raked by claws
    with at((0, -1.75, 13.6), rx=-.12):
        claws('kosc', 2.3)
    # tribute at the foot of the throne: small open chest, coins, helmets
    for k, (x, y) in enumerate(((-9.6, -9.2), (9.4, -8.6))):
        with at((x, y, 0), rz=.3 - k * .6):
            box('drewno2', (0, 0, 1.0), (4, 2.6, 2.0))
            box('zelazo', (0, 0, 1.0), (.8, 2.7, 2.1))
            hull('zloto', [(-1.8, -1.1, 2), (1.8, -1.1, 2), (1.8, 1.1, 2), (-1.8, 1.1, 2), (-.5, 0, 2.9), (.7, .2, 2.8)])
            box('drewno3', (0, 1.6, 3.0), (4, .5, 2.4), (-.35, 0, 0))
    for k in range(5):
        cyl('zloto', (rr.uniform(-8, 8), rr.uniform(-13, -9.5), 0), .5, .16, 6)
    rock('zloto', (-10.6, -11.6, .1), (2.0, 1.4, .8), 9, 10)


def dais():
    global G
    G = 'podest'
    rr = random.Random(4)
    # log retaining wall round the terrace (game: an ellipse 35 x 25 at (0, -116)), open at the plank stairs
    n = 40
    R = 20.5
    for k in range(n + 1):
        a = math.radians(-90 + 28 + (360 - 56) * k / n)
        if math.sin(a) > .55:
            continue                                                            # hidden behind the throne
        x, y = R * math.cos(a) * 1.72, R * math.sin(a) * 1.2
        log(WOODS[k % 3], (x, y, -4.2), (x, y, rr.uniform(.1, .9)), 1.55, 1.45, 6, 'drewno3')
    # stairs of wagon boards between two trunks
    for k in range(4):
        for j in range(5):
            x = (j - 2) * 3.9 + rr.uniform(-.1, .1)
            box(WOODS[(k + j) % 3], (x, -25.6 + k * 1.9, -3.5 + k * .95), (3.75, 2.3, .9), (0, 0, rr.uniform(-.03, .03)))
    for s in (-1, 1):
        log('belki', (s * 10.6, -27.0, -3.6), (s * 10.6, -18.2, .8), 1.25, 1.25, 6, 'drewno3')
        log('drewno2', (s * 10.8, -26.4, -4.2), (s * 11.8, -27.0, 4.0), .9, .7, 6, tip=2.0)
    # board floor before the throne
    for j in range(9):
        x = (j - 4) * 2.55
        box(WOODS[(j * 2) % 3], (x, -13.4 + rr.uniform(-.5, .5), .08), (2.4, 10.0, .3), (0, 0, rr.uniform(-.02, .02)))


# ------------------------------------------------------------------------------------------- shield wall, banners
WC, WR = Vector((0, 92, 0)), 42.0


def shield_wall():
    global G
    rr = random.Random(77)
    n = 40
    for side, g in ((1, 'sciana_e'), (-1, 'sciana_w')):
        G = g
        for k in range(n + 1):
            a = -8 + 196 * k / n
            if (a <= 90) != (side > 0):
                continue
            t = math.radians(a)
            x, y = WR * math.cos(t), 92 + WR * math.sin(t)
            h = 21 + 4.5 * math.sin(k * 1.9) + rr.uniform(-1.5, 1.5)
            log(WOODS[k % 3], (x, y, -.5), (x * 1.0, y, h), 1.9, 1.65, 5, None, 3.2)
        for z in (6.0, 15.0):                                                    # rails
            q = [(math.radians(a)) for a in ((-8, 16, 40, 64, 90) if side > 0 else (90, 116, 140, 164, 188))]
            for a, b in zip(q, q[1:]):
                beam('belki', ((WR - 1.7) * math.cos(a), 92 + (WR - 1.7) * math.sin(a), z),
                     ((WR - 1.7) * math.cos(b), 92 + (WR - 1.7) * math.sin(b), z), 1.1, 1.0)
        for row, (z, s) in enumerate(((5.0, 3.1), (11.2, 3.2), (17.3, 2.9))):
            m = 11
            for k in range(m):
                a = -5 + 95 * (k + (.5 if row % 2 else 0)) / m
                if a > 74:                                                       # behind the throne
                    continue
                if side < 0:
                    a = 180 - a
                t = math.radians(a)
                r = WR - 2.6
                M = mtx((r * math.cos(t), 92 + r * math.sin(t), z + rr.uniform(-.6, .6)),
                        (rr.uniform(-.12, .02), rr.uniform(-.22, .22), t - math.pi / 2))
                rand_shield(M, s * rr.uniform(.92, 1.1), rr)


def banners():
    global G
    G = 'sztandary'
    # six hang over the palisade; the frost-blue one is the gift of the lord from the north
    row = [(7, 'rudy', 'belki', 17.5), (24, 'szron', 'szron2', 17.5), (42, 'plotno', 'belki', 13),
           (138, 'rudy', 'belki', 15), (156, 'plotno', 'belki', 19), (173, 'rudy', 'belki', 14)]
    for k, (a, m, hem, drop) in enumerate(row):
        t = math.radians(a)
        r = WR + .6
        x, y = r * math.cos(t), 92 + r * math.sin(t)
        top = 41 - 2.0 * abs(math.cos(t))
        for s in (-1, 1):                                                        # two leaning poles carry the rod
            px, py = x - math.sin(t) * s * 3.6, y + math.cos(t) * s * 3.6
            log('belki', (px + math.cos(t) * .8, py + math.sin(t) * .8, 14), (px, py, top + .1), .5, .4, 5)
        banner(mtx((x - math.cos(t) * .7, y - math.sin(t) * .7, top), (0, 0, t - math.pi / 2)), 8.6, drop, m, hem, k * 1.7,
               None if m == 'szron' else ('slad', '', 'czaszka', 'slad', 'czaszka', 'slad')[k])
        if m == 'szron':
            with at((x - math.cos(t) * 1.6, y - math.sin(t) * 1.6, top - 8), rz=t - math.pi / 2):   # a pale mountain peak
                mesh('szron2', [(-2.4, 0, -2), (2.4, 0, -2), (.4, 0, 2.6)], [(0, 1, 2)])
                mesh('granat', [(-.5, -.05, 1.0), (.95, -.05, 1.0), (.4, -.05, 2.6)], [(0, 1, 2)])


# ------------------------------------------------------------------------------------------- repeated pieces
def drum():
    """War drum r 5, axis along Y, skin to -Y, on a cradle; bottom z = 0."""
    global G
    G = 'beben'
    with at((0, 0, 7.0), rx=math.radians(-12)):
        n = 12
        v = [(r * math.cos(TAU * i / n), y, r * math.sin(TAU * i / n))
             for r, y in ((5.0, -3.6), (5.9, -1.2), (5.9, 1.4), (5.0, 3.6)) for i in range(n)]
        for i in range(n):
            j = (i + 1) % n
            mesh(WOODS[i % 2], [v[k * n + q] for k in range(4) for q in (i, j)],
                 [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 7, 6)])
        for y, r in ((-3.9, 5.35), (3.3, 5.3)):
            v = [(rr_ * math.cos(TAU * i / n), yy, rr_ * math.sin(TAU * i / n)) for rr_, yy in
                 ((r, y), (r, y + .9), (4.7, y), (4.7, y + .9)) for i in range(n)]
            mesh('rdza', v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] +
                 [(2 * n + i, 2 * n + (i + 1) % n, (i + 1) % n, i) for i in range(n)])
        mesh('skora', [(4.8 * math.cos(TAU * i / n), -3.75, 4.8 * math.sin(TAU * i / n)) for i in range(n)],
             [tuple(range(n))])
        for i in range(5):                                                       # rope zigzag
            a, b = TAU * i / 5, TAU * (i + .5) / 5
            for p, q in ((a, b), (b, a + TAU / 5)):
                s = 1 if p == a else -1
                beam('lina', (6.0 * math.cos(p), -2.8 * s, 6.0 * math.sin(p)), (6.0 * math.cos(q), 2.8 * s, 6.0 * math.sin(q)),
                     .3)
    for s in (-1, 1):
        beam('belki', (s * 5.4, -2.0, 0), (s * 3.6, -2.0, 4.2), 1.0)
        beam('belki', (s * 5.4, 2.0, 0), (s * 3.6, 2.0, 3.4), 1.0)
        box('belki', (s * 5.2, 0, .5), (1.4, 7.6, 1.0))
    G = 'beben_lapa'                                                             # the paw: only on the two middle drums
    with at((0, 0, 7.0), rx=math.radians(-12)):
        with at((0, -3.85, 0)):
            paw('rudy', 3.0)


def gallery():
    """Drum gallery on the +12 ledge; origin on the hall floor under the ledge's front edge (game x = -+85.5)."""
    global G
    G = 'galeria'
    rr = random.Random(8)
    for k in range(15):                                                          # palisade facing of the ledge
        x = (k - 7) * 2.75
        y = 1.0 + (x / 19) ** 2 * 3.0
        h = 13.4 + rr.uniform(-.9, .9) + (2.4 if k in (0, 14) else 0)
        log(WOODS[k % 3], (x, y, -.5), (x, y, h), 1.5, 1.4, 6, 'drewno3', 0 if 2 < k < 12 else 2.2)
    beam('belki', (-12, .1, 9.8), (12, .1, 9.8), 1.1)
    for k in range(9):                                                           # jump boards over the edge
        x = (k - 4) * 2.7
        box(WOODS[k % 3], (x, 3.4 + rr.uniform(-.8, .4), 13.6), (2.5, 9.0, .5), (0, 0, rr.uniform(-.03, .03)))
    for s in (-1, 1):                                                            # mammoth tusks frame the drums
        tube('kosc', [(s * 19.5, 5.0, 11.5), (s * 23.5, 3.0, 19.0), (s * 23.0, 1.0, 27.0), (s * 18.0, -.5, 33.5),
                      (s * 11.5, -.8, 36.5)], [2.0, 1.8, 1.45, .95, 0], 6)
        lash((s * 20.6, 4.6, 13.8), 2.5, (s * .5, -.25, 1), 1.4)
        shield(mtx((s * 8.4, -.6, 8.0 - s * .7), (-.05, s * .1, 0)), 'o' if s > 0 else 't', 3.0, 'rudy' if s > 0 else 'drewno', 'umbo')
    shield(mtx((0, -.7, 7.6)), 'o', 3.9, 'drewno2', 'slad')


def rag(c, w, h, m, seed=0, rz=0.0):
    """A torn strip of cloth nailed under an edge: jagged hem, double sided."""
    rr = random.Random(seed)
    n = 5
    with at(c, rz=rz):
        top = [(w * i / n, 0, rr.uniform(-.2, .1)) for i in range(n + 1)]
        low = [(w * i / n + rr.uniform(-.2, .2), rr.uniform(-.35, .1), -h * (rr.uniform(.75, 1.05) if i % 2 else rr.uniform(.35, .65)))
               for i in range(n + 1)]
        v = top + low
        k = len(v)
        f = [(i, n + 1 + i, n + 2 + i, i + 1) for i in range(n)]
        mesh(m, v + [(x, y + .16, z) for x, y, z in v], f + [tuple(k + q for q in reversed(t)) for t in f])


def walkway():
    """Timber walkway 21 long, deck at +12, 6 deep; origin on the floor under its middle."""
    global G
    G = 'pomost'
    rr = random.Random(15)
    for k in range(8):
        x = -10.5 + 21 * (k + .5) / 8
        box(WOODS[(k * 2 + 1) % 3], (x, rr.uniform(-.35, .35), 12), (2.45, 6.6, .55), (0, 0, rr.uniform(-.03, .03)))
    for y in (-2.4, 2.4):
        log('belki', (-10.9, y, 11.2), (10.9, y, 11.2), .6, n=5)
    for x in (-9.6, 0, 9.6):
        log('drewno2', (x, -2.6, -.4), (x, -2.4, 11.2 if x == 0 else 16.4), .75, .6, 6, 'drewno3')
        log('belki', (x, 2.6, -.4), (x, 2.4, 11.2), .7, .6, 5)
    for x in (-9.6, 0):                                                          # braces lean one way only
        beam('drewno', (x + .4, -2.7, 1.2), (x + 8.8, -2.6, 10.6), .6, .9)
    beam('drewno3', (-10.2, -3.0, 15.4), (10.2, -3.0, 14.9), .35, 1.1)
    shield(mtx((4.4, -3.4, 13.4), (-.06, .1, 0)), 'o', 2.3, 'drewno2', 'umbo')
    rag((-7.4, -3.2, 11.6), 4.6, 6.8, 'plotno', 3)


def tower(low=False):
    """Scaffold tower: decks at +12 and +24, ladders, a wagon tilt for a roof; 15 wide, 9 deep. low: one deck, 8 lower."""
    global G
    G = 'wieza_niska' if low else 'wieza'
    rr = random.Random(23)
    dz = -8.0 if low else 0.0
    for sx in (-1, 1):
        for sy in (-1, 1):
            log('drewno2' if sx * sy > 0 else 'drewno', (sx * 7.4, sy * 4.2, -.4),
                (sx * 6.4, sy * 3.6, (31 if sy > 0 else 27) + dz), 1.0, .75, 6)
            if sy < 0:
                for z in (11.4,) if low else (11.4, 23.4):
                    lash((sx * (7.4 - z * .033), sy * (4.2 - z * .02), z), 1.35, (0, 0, 1), 1.3, 'drewno2', 6)
    for z, w in ((12, 15.0),) if low else ((12, 15.0), (24, 14.2)):
        for k in range(6):
            x = -w / 2 + w * (k + .5) / 6
            if z == 24 and k == 1:
                continue                                                         # the ladder hatch
            box(WOODS[(k + int(z)) % 3], (x, rr.uniform(-.3, .3), z), (w / 6 - .12, 9.6, .55), (0, 0, rr.uniform(-.03, .03)))
        for y in (-3.9, 3.9):
            log('belki', (-w / 2 - 1.2, y, z - .8), (w / 2 + 1.2, y, z - .8), .65, n=4)
    beam('drewno', (-7.2, -4.4, 1.0), (6.6, -4.2, 11), .65, 1.0)
    if not low:
        beam('drewno3', (-6.8, -4.3, 13.0), (6.4, -4.1, 23), .6, 1.0)
    beam('drewno3', (-7.2, -4.4, 27.0 + dz * 1.5), (7.2, -4.4, 26.4 + dz * 1.4), .35, 1.1)
    for a, b in (((3.0, -6.8, 0), (4.0, -4.7, 13.8)),) + (() if low else (((-5.6, -5.6, 12.2), (-4.7, -4.0, 26.2)),)):
        ladder(a, b, 6)
    tilt(28.6 + dz, (5, 0), 5, True)
    shield(mtx((3.4, -4.9, 25.2) if not low else (-3.4, -4.9, 15.4), (-.06, 0, 0)), 'k', 2.4, 'rudy' if low else 'drewno2', '',
           'drewno2')
    rag((-6.6, -4.9, 11.6), 5.4, 7.5, 'plotno', 8)


def ladder(a, b, n=7):
    a, b = Vector(a), Vector(b)
    for s in (-1, 1):
        o = Vector((s * 1.1, 0, 0))
        beam('drewno3', a + o, b + o, .4)
    for k in range(n):
        p = a + (b - a) * ((k + .7) / (n + .4))
        beam('drewno', p - Vector((1.2, 0, 0)), p + Vector((1.2, 0, 0)), .32)


def tilt(z0, hole, nseg=5, patched=False, missing=()):
    """A wagon canvas over bent hoops, one torn hole."""
    ring = lambda y, dr: [((8.4 + dr) * math.cos(math.pi * i / nseg), y + .25 * math.sin(i * 2.3),
                           z0 + (6.2 + dr) * math.sin(math.pi * i / nseg)) for i in range(nseg + 1)]
    ys = (-6.4, -.6, 5.6)
    for i in range(nseg):
        for j in range(2):
            if (i, j) == hole or (i, j) in missing:
                continue
            m = 'rudy' if patched and (i, j) == (1, 0) else 'plotno'
            A, B, C, D = ring(ys[j], 0), ring(ys[j + 1], 0), ring(ys[j], -.3), ring(ys[j + 1], -.3)
            mesh(m, [A[i], A[i + 1], B[i + 1], B[i], C[i], C[i + 1], D[i + 1], D[i]],
                 [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1)])
    for y in (-6.4, 5.4):
        tube('drewno2', ring(y, .1), [.45] * (nseg + 1), 4)


def ruin():
    """The fourth tower gave way: two snapped posts at the wall, a deck slid to the ground, the tilt flat on the heap."""
    global G
    G = 'wieza_ruina'
    rr = random.Random(31)
    for a, b, tip in (((-7.4, 4.2, -.4), (-2.6, 4.6, 21), 2.6), ((7.4, 4.2, -.4), (8.4, 4.6, 8.5), 2.6),
                      ((-7.4, -4.2, -.4), (-7.1, -3.9, 9.6), .9), ((6.9, -3.6, -.4), (6.8, -3.9, 2.6), 1.8)):
        log('drewno2', a, b, 1.05, .9, 6, None, tip)                              # snapped to a splinter
    with at((-6.6, 0, 11.8), ry=math.radians(35)):                               # the first deck still holds at the left posts
        for k in range(8):
            if k == 5:
                continue
            box(WOODS[k % 2], (1.1 + k * 2.25, rr.uniform(-.5, .5), 0), (2.1, 9.6 - (k == 6) * 3, .55),
                (0, 0, rr.uniform(-.04, .04)))
        for y in (-3.6, 3.6):
            log('drewno2', (0, y, -.8), (18.6, y, -.8), .65, n=4)
    with at((4.6, -4.2, -.6), rx=-.2, ry=-.24, rz=.3):                           # the crushed tilt lies on its foot
        with at(M=Matrix.Diagonal((.86, .62, .8, 1))):
            tilt(0, (3, 0), 5, True, ((4, 1),))
    for k in range(6):                                                           # broken boards, all fallen one way
        x, y = -10 + k * 1.7, rr.uniform(-6.6, -4.4)
        a = rr.uniform(-.35, .35)
        L = rr.uniform(4.5, 8.5)
        beam(WOODS[k % 3], (x, y, .3), (x + math.cos(a) * L, y + math.sin(a) * L * .5, rr.uniform(.6, 3.4)), .45, 1.3, .2)
    shield(mtx((-5.0, -7.4, 1.9), (-.55, .3, .25)), 'k', 2.4, 'rudy', '', 'drewno2')


def skull_small(c, s, kind, tilt=.15):
    """Animal skull, face to -Y. kind: 'dzik' tusks, 'jelen' antlers, 'wilk', 'baran' curled horns."""
    with at(M=mtx(c, (tilt, 0, 0)) @ Matrix.Scale(s, 4)):
        hull('kosc', [(-.75, .3, 1.0), (.75, .3, 1.0), (-.95, -.5, .75), (.95, -.5, .75), (-.95, -.5, .0), (.95, -.5, .0),
                      (-.6, .4, -.2), (.6, .4, -.2), (0, .2, 1.25), (0, -.6, 1.05)])
        hull('kosc2' if kind == 'dzik' else 'kosc', [(-.6, -.45, .8), (.6, -.45, .8), (-.6, -.4, -.35), (.6, -.4, -.35),
                                                     (-.36, -1.55, .15), (.36, -1.55, .15), (-.4, -1.6, -.4), (.4, -1.6, -.4)])
        for sx in (-1, 1):
            hull('pustka', [(sx * .2, -.8, .36), (sx * .86, -.5, .84), (sx * .9, -.54, .14), (sx * .34, -1.0, .18),
                            (sx * .5, -.3, .4)])
        mesh('pustka', [(-.2, -1.625, -.16), (.2, -1.625, -.16), (0, -1.585, .13)], [(0, 1, 2)])
        for sx in (-1, 1):
            if kind == 'dzik':
                tube('kosc', [(sx * .4, -1.3, -.3), (sx * .85, -1.7, -.1), (sx * .95, -1.7, .6)], [.24, .18, 0], 4)
            elif kind == 'baran':
                p = [(sx * (.6 + .5 * t / 2.2 + .35 * math.sin(t * .7)), .1 - .75 * math.sin(t), .45 + .85 * math.cos(t))
                     for t in (0, 1.2, 2.4, 3.6, 4.5)]
                tube('kosc2', p, [.42, .42, .34, .2, 0], 4)
            elif kind == 'jelen':
                tube('kosc2', [(sx * .4, .1, 1.0), (sx * 1.5, .4, 1.5), (sx * 2.7, .2, 1.9), (sx * 3.5, -.2, 2.9),
                               (sx * 3.4, -.5, 4.0)], [.28, .28, .25, .18, 0], 4)
                for q, h in ((1.25, 1.6), (2.1, 1.9), (2.9, 1.5)):
                    tube('kosc2', [(sx * q, .3, 1.4 + (q - 1.2) * .3), (sx * (q + .1), -.2, 1.6 + h)], [.22, 0], 3)


def totem():
    """War totem on the ring of 56: only the post collides; no fire (the telegraphs must win inside 60 studs)."""
    global G
    G = 'totem'
    log('drewno2', (0, 0, -.5), (0, 0, 11.6), 1.05, .85, 6)
    for k in range(3):                                                           # wedges driven round the foot
        a = TAU * k / 3 + .6
        beam('drewno2', (math.cos(a) * 2.2, math.sin(a) * 2.2, -.3), (math.cos(a) * .7, math.sin(a) * .7, 2.4), .7, .9)
    cyl('rudy', (0, 0, 2.6), 1.14, 1.1, 6)
    skull_small((0, -.9, 4.7), 1.35, 'dzik')
    lash((0, 0, 6.9), 1.2, (0, 0, 1), .8, n=5)
    skull_small((0, -.85, 7.6), 1.35, 'baran')
    lash((0, 0, 9.6), 1.15, (0, 0, 1), .7, n=5)
    skull_small((0, -.3, 10.9), 1.65, 'jelen', .2)
    for s in (-1, 1):
        mesh('rudy' if s > 0 else 'ochra', [(s * .8, -.9, 6.8), (s * 1.9, -.8, 6.7), (s * 1.6, -1.0, 3.4),
                                            (s * .8, -.7, 6.8), (s * 1.9, -.6, 6.7), (s * 1.6, -.8, 3.4)],
             [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)])


def basket():
    """Fire cauldron on three trunks (r 3.2, rim at 7.5). One PointLight each."""
    global G
    G = 'kosz_ognia'
    for k in range(3):
        a = TAU * k / 3 + math.pi / 2
        log(WOODS[k], (math.cos(a) * 3.9, math.sin(a) * 3.9, -.3), (math.cos(a) * 2.3, math.sin(a) * 2.3, 8.6), .62, .5, 5,
            'drewno3')
    lathe('zelazo', [(.8, 3.6), (2.6, 4.7), (3.2, 7.2), (3.5, 7.9), (2.8, 7.6)], 9)
    cyl('zar', (0, 0, 7.0), 2.85, .45, 9)
    for k in range(3):
        a = TAU * k / 3 + .3
        log('belki', (math.cos(a) * 2.4, math.sin(a) * 2.4, 7.4), (-math.cos(a) * .5, -math.sin(a) * .5, 9.0), .4, .34, 4)
    flame((0, 0, 7.5), 1.75, 3)


def long_ropes():
    """The only two ropes left: torn rags between the throne's mane and the nearest banner poles (all above z 28)."""
    global G
    G = 'sztandary'
    for s, sag, ks in ((1, 2.6, (0, 1, 3, 4)), (-1, 4.2, (1, 2, 4))):
        A, B = Vector((s * 41.8, 100.8, 38.6)), Vector((s * 20, 112.5, 47))
        pt = lambda t: A + (B - A) * t - Vector((0, 0, 4 * sag * t * (1 - t)))
        tube('lina', [pt(i / 8) for i in range(9)], [.3] * 9, 3)
        for k in ks:
            a, b = pt((k + .2) / 5), pt((k + .85) / 5)
            q = [a, b, b - Vector((s * .2, .3, 3.2 + k % 2)), a + (b - a) * .62 - Vector((0, .5, 2.4)),
                 a + (b - a) * .3 - Vector((0, .3, 6.4 - (k % 3))), a - Vector((0, .2, 2.6))]
            o = Vector((0, .14, 0))
            mesh(('rudy', 'plotno')[(k + (s > 0)) % 2], q + [p + o for p in q], [(5, 4, 3, 2, 1, 0), (6, 7, 8, 9, 10, 11)])


def roof_beams():
    """Three rough trunks jammed wall to wall under the vault (z 42-50, the ends run into rock). Nothing hangs from them."""
    global G
    G = 'belki_stropu'
    # the ends sit in rock at radius 104, over the gallery mouths (their roof is at 40)
    for y0, z0, y1, z1, r, sp in ((-56, 43.0, -47, 46.0, 2.1, 12), (-37, 47.5, 35, 45.5, 2.4, -9), (20, 44.5, 30, 49.5, 2.5, 14)):
        A, B = Vector((-math.sqrt(104 ** 2 - y0 * y0), y0, z0)), Vector((math.sqrt(104 ** 2 - y1 * y1), y1, z1))
        d = (B - A).normalized()
        M = A + (B - A) * (.5 + sp / 100)
        o = Vector((0, r * .95, .3))                                             # two trunks side by side, lashed
        log('drewno2', A - o, M + d * 8 - o, r * 1.1, r * .85, 7, 'drewno')
        log('drewno2', B + o, M - d * 8 + o, r * 1.0, r * .85, 7, 'drewno')
        R, _ = along((0, 0, 0), d)
        for t in (-5, 5):
            with at(M=Matrix.Translation(M + d * t) @ R):
                n = 10                                                           # a flat oval collar, tight round both
                ax = R.to_3x3().inverted() @ Vector((0, 1, 0))
                q = math.atan2(ax.y, ax.x)
                v = []
                for z in (-.9, .9):
                    for i in range(n):
                        t_ = TAU * i / n
                        x, y = r * 2.0 * math.cos(t_), r * 1.12 * math.sin(t_)
                        v.append((x * math.cos(q) - y * math.sin(q), x * math.sin(q) + y * math.cos(q), z))
                mesh('lina', v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] +
                     [tuple(reversed(range(n))), tuple(range(n, 2 * n))])


def loot():
    global G
    rr = random.Random(41)
    G = 'lup_skrzynie'
    crate((-5.2, 1.2, 0), 5.0, .2, 0)
    crate((.4, 1.6, 0), 4.2, -.15, 1)
    crate((-3.4, 1.4, 5.0), 3.6, .5, 2)
    barrel((5.4, 1.2, 0), 2.1, 5.0)
    barrel((6.4, -2.6, 1.7), 1.7, 4.4, (math.pi / 2, 0, .5), 'drewno3')
    for k, (x, y, s) in enumerate(((-1.6, -2.4, 1.9), (1.4, -2.0, 1.6), (-8.6, -.8, 1.8))):
        rock('plotno' if k != 1 else 'skora', (x, y, s * .65), (s, s * .85, s * .95), 300 + k, 10)
    shield(mtx((2.2, -1.1, 2.4), (-.35, .2, .2)), 'k', 2.6, 'drewno2', '')
    rock('zloto', (4.2, -3.6, 0), (2.0, 1.5, .8), 33, 11)
    G = 'lup_woz'
    wagon(mtx((0, 1.2, 3.2), (math.radians(9), math.radians(13), math.radians(84))), 15, 8, 3.8, 91, 3, .1)
    wheel(mtx((-4.6, -3.6, 3.1), (-.1, 0, .06)), 3.4, .8, 7, 0)
    wheel(mtx((6.8, -5.4, .7), (math.radians(80), .1, .3)), 3.4, .8, 7, 4)
    barrel((1.4, -4.6, 1.5), 1.5, 3.8, (math.pi / 2, 0, 1.1))
    beam('drewno2', (7, 2.6, 2.6), (13, .6, .3), .7)
    rock('plotno', (-9.8, -.6, 1.2), (1.9, 1.6, 1.7), 304, 13)


def rack():
    """Grimrok's axe rack (empty while he fights) on a dwarven stone with one glowing rune: the second secret."""
    global G
    G = 'stojak'
    hull('kamien', [(x, y, z) for x, y, z in ((-3.4, -1.5, 0), (3.4, -1.5, 0), (3.4, 1.5, 0), (-3.4, 1.5, 0), (-3.0, -1.1, 3.0),
                                              (3.0, -1.1, 3.0), (3.0, 1.1, 3.0), (-3.0, 1.1, 3.0))])
    box('kamien2', (0, 0, 3.2), (6.6, 2.8, .5))
    with at((0, -1.42, 1.55), rx=-.13):                                      # rune: a post with two rising strokes
        beam('runa', (-.35, 0, -1.0), (-.35, 0, 1.1), .16, .3)
        beam('runa', (-.35, 0, .95), (.75, 0, .35), .16, .3)
        beam('runa', (-.35, 0, .2), (.75, 0, -.4), .16, .3)
    for s in (-1, 1):
        log('drewno2', (s * 2.3, 0, 3.2), (s * 3.0, .4, 10.6), .6, .5, 6, 'drewno3')
        tube('zelazo', [(s * 2.8, 0, 8.4), (s * 2.8, -1.6, 8.0), (s * 2.8, -2.0, 9.2)], [.35, .3, .2], 5)
    beam('drewno3', (-2.7, .7, 6.4), (2.7, .7, 6.4), .5, 1.4)


def tusks():
    """Entry frame on the hall side: a pair of tusks beside the lane (|x| > 15)."""
    global G
    G = 'kly_wejscia'
    for s in (-1, 1):
        tube('kosc', [(s * 18.5, 0, -1), (s * 22.5, .5, 9), (s * 22.0, 1, 19), (s * 17.5, 1.4, 27.5), (s * 11.0, 1.8, 32.5)],
             [2.3, 2.1, 1.7, 1.1, 0], 7)
        for k in range(4):
            a = TAU * k / 4
            rock('kamien', (s * 18.7 + math.cos(a) * 2.3, math.sin(a) * 2.3, .5), (1.7, 1.6, 1.5), 230 + k, 9)
        lash((s * 21.0, .2, 6.0), 2.5, (s * .35, 0, 1), 1.6)
        with at((s * 21.0, -2.0, 6.4)):
            banner(mtx((0, 0, 0)), 2.6, 5.0, 'rudy', 'belki', 1)


def floor_marks():
    """Everything here is <= 0.1 thick: a board lane from the entry and a worn ring of ash at 50-52."""
    global G
    G = 'posadzka'
    rr = random.Random(5)
    y = -76.0
    k = 0
    while y < 72:
        L = rr.uniform(2.2, 3.0)
        if abs(y) > 50 and rr.random() > .16:                                    # the middle of the arena is bare earth
            w = rr.uniform(9, 12.5)
            x = rr.uniform(-.8, .8)
            box(('drewno2', 'belki', 'drewno2')[k % 3], (x, y, .0), (w, L - .35, .16), (0, 0, rr.uniform(-.05, .05)))
        y += L
        k += 1
    n = 48
    for i in range(n):
        if i % 12 == 0 or rr.random() < .12:
            continue
        a0, a1 = TAU * (i + .08) / n, TAU * (i + .92) / n
        r0, r1 = 50.4 + rr.uniform(-.3, .3), 52.2 + rr.uniform(-.4, .4)
        mesh('popiol', [(r * math.cos(a), r * math.sin(a), .07) for r, a in ((r0, a0), (r1, a0), (r1, a1), (r0, a1))],
             [(0, 1, 2, 3)])


# ------------------------------------------------------------------------------------------- placement
def ring(r, deg, z=0.0, turn=0.0):
    a = math.radians(deg)
    return (r * math.cos(a), r * math.sin(a), z, deg - 90 + turn)


ONCE = {g: (0, 0, 0, 0) for g in ('sciana_e', 'sciana_w', 'sztandary', 'posadzka', 'belki_stropu')}
for _g in ('tron_cialo', 'tron_czaszka', 'tron_grzywa', 'tron_ozdoby', 'tron_siedzisko', 'podest'):
    ONCE[_g] = (0, TY, DZ, 0)
PLACE = {g: [p] for g, p in ONCE.items()}
PLACE.update({
    'galeria': [(84.5, 0, 0, -90), (-84.5, 0, 0, 90)],
    'beben': [(s * x, y, 12, s * (-90 + t)) for s in (-1, 1) for x, y, t in ((92.5, 0, 0), (98, 14.4, 16), (98, -14.4, -16))],
    'beben_lapa': [(s * 92.5, 0, 12, s * -90) for s in (-1, 1)],
    'pomost': [ring(85.5, a) for a in (20.5, 159.5, 49.5, -20.5, -159.5, -49.5, -130.5)],
    'wieza': [ring(85.5, a) for a in (35, -35)],
    'wieza_niska': [ring(85.5, -145)],
    'wieza_ruina': [ring(86, 145)],
    'totem': [ring(56, 36 * i + {2: -13, 3: 13, 7: -6, 8: 6}.get(i, 0), 0, (7, -12, 4, -5, 15, -9, 11, -4, 6, -14)[i]) for i in range(10)],
    'kosz_ognia': [(31, 78, 0, 0), (-31, 78, 0, 0)] + [ring(78, a) for a in (24.5, 159, -24.5, -152)] +
                  [(95.5, 23.5, 12, 0), (-95.5, 23.5, 12, 0)],
    'lup_skrzynie': [ring(81.6, 47), ring(81.6, -140), ring(81.6, -60), ring(85, 118)],
    'lup_woz': [ring(83, 134), ring(83, -46), ring(85, 63), ring(83, -118)],
    'stojak': [(32, 90, 0, 22)],
    'kly_wejscia': [(0, -76, 0, 180)],
})
# Roblox PointLights: position, colour, watts for Cycles, game range
WARM = (1.0, .50, .18)
LIGHTS = [((p[0], p[1] - (0 if i > 1 else 0), p[2] + 12.5), WARM, 34000 if i < 2 else 15000, 60 if i < 2 else 44)
          for i, p in enumerate(PLACE['kosz_ognia'])]
LIGHTS += [((0, 96, 34), (1.0, .40, .12), 6000, 30), ((0, 129, 56), (.45, .65, 1.0), 42000, 60)]


# ------------------------------------------------------------------------------------------- TLO: terrain, figures
ROOMS = [(0, 0, 90), (0, 92, 46), (0, -82, 20), (97, 0, 29), (-97, 0, 29)]


def reach(a):
    d = Vector((math.cos(a), math.sin(a)))
    best = 0
    for x, y, r in ROOMS:
        c = Vector((x, y))
        t = d.dot(c)
        q = r * r - (c - d * t).length_squared
        if q > 0:
            best = max(best, t + math.sqrt(q))
    return best


def terrain():
    global G
    from mathutils import noise
    N = 200
    fl = lambda x, y: (12.0 if math.hypot(abs(x) - 107, abs(y) - 9 if abs(y) > 9 else 0) < 20 else 0) + \
        (4 * min(1, max(0, (25.0 - math.hypot(x * .69, y - TY)) / (6 if abs(x) < 11 else 1.5))))
    G = 't_podloga'
    rs = [i / 40 for i in range(41)]
    v, f = [], []
    for i in range(N):
        a = TAU * i / N
        R = reach(a) + 2.5
        for t in rs:
            x, y = R * t * math.cos(a), R * t * math.sin(a)
            z = fl(x, y) - .06
            if R * t > 76 and z < .1:
                z += max(0, (t - .95)) * 40 * (.5 + .5 * noise.noise((x * .1, y * .1, 3)))
            v.append((x, y, z))
    k = len(rs)
    for i in range(N):
        j = (i + 1) % N
        for q in range(k - 1):
            f.append((i * k + q, i * k + q + 1, j * k + q + 1, j * k + q))
    mesh('t_podloga', v, f)
    G = 't_sciana'
    v, f = [], []
    hs = [-2, 3, 8, 13, 18, 23, 28, 33, 38]
    for i in range(N):
        a = TAU * i / N
        R = reach(a) + 1.0
        for z in hs:
            q = Vector((math.cos(a) * 5, math.sin(a) * 5, z * .11))
            d = 3.4 * noise.noise(q * 1.1) + 2.4 * noise.noise(q * 2.9 + Vector((7, 1, 3)))
            rr_ = R + 2.2 + d + 2.0 * math.sin(math.pi * max(0, z) / 40)
            v.append((rr_ * math.cos(a), rr_ * math.sin(a), z))
    k = len(hs)
    lo, hi = [], []
    for i in range(N):
        j = (i + 1) % N
        for q in range(k - 1):
            (lo if noise.noise((i * .23, q * .9, 1)) < .05 else hi).append((i * k + q, j * k + q, j * k + q + 1, i * k + q + 1))
    mesh('t_skala', v, lo)
    mesh('t_skala2', v, hi)
    G = 't_strop'
    v2, f = [], []
    ts = [1 - q / 14 for q in range(15)]
    for i in range(N):
        e = Vector(v[i * k + k - 1])
        R = math.hypot(e.x, e.y)
        a = math.atan2(e.y, e.x)
        for q, t in enumerate(ts):
            z = 38 + 18 * math.sqrt(max(0, 1 - t ** 4))
            if q:
                z += 2.2 * noise.noise((R * t * math.cos(a) * .07, R * t * math.sin(a) * .07, 5))
            z += 17 * max(0, 1 - (math.hypot(R * t * math.cos(a), R * t * math.sin(a) - 110) / 32) ** 2)   # smoke chimney
            v2.append((R * t * math.cos(a), R * t * math.sin(a), z))
    m = len(ts)
    for i in range(N):
        j = (i + 1) % N
        for q in range(m - 1):
            f.append((i * m + q, j * m + q, j * m + q + 1, i * m + q + 1))
    mesh('t_skala2', v2, f)
    rr = random.Random(9)
    for i in range(46):                                                          # stalactites outside 80 studs
        a = rr.uniform(0, TAU)
        r = rr.uniform(83, max(84, reach(a) - 4))
        if abs(math.cos(a) * r) < 30 and math.sin(a) > 0:
            continue
        L = rr.uniform(6, 13)
        cyl('t_skala', (r * math.cos(a), r * math.sin(a), 52), rr.uniform(1.6, 3), L + 4, 6, .2, (math.pi, 0, 0))


def figures():
    global G
    G = 't_gracz'
    for k, (x, y, rz) in enumerate(((3.4, -22, 0), (-8, -14, -.2), (11, -9, .2))):
        with at((x, y, 0), rz=rz):
            for s in (-1, 1):
                box('t_gracz', (s * .5, 0, 1.1), (.85, .8, 2.2))
                box('t_gracz', (s * 1.35, 0, 3.1), (.7, .7, 2.1))
            box('t_gracz', (0, 0, 3.2), (1.9, 1.0, 2.1))
            box('t_gracz', (0, 0, 4.9), (1.1, 1.1, 1.2))
    for g, c, sit in (('t_boss_tron', (0, TY - 4.0, DZ + 8.4), True), ('t_boss_arena', (0, 0, 0), False)):
        G = g
        with at(c):
            z = 0 if sit else 5.2
            for s in (-1, 1):
                if sit:
                    log('t_boss2', (s * 1.8, 0, 1.2), (s * 2.6, -5.2, 1.0), 1.4, 1.2, 7)
                    log('t_boss', (s * 2.6, -5.2, 1.2), (s * 2.8, -5.8, -4.2), 1.2, 1.0, 7)
                    log('t_boss', (s * 3.4, -.3, 6.4), (s * 5.4, -1.6, 3.4), 1.2, 1.0, 7)
                    log('t_boss', (s * 5.4, -1.6, 3.4), (s * 6.4, -5.0, 3.4), 1.0, .9, 7)
                else:
                    log('t_boss', (s * 1.9, 0, 5.6), (s * 2.6, -.4, .2), 1.4, 1.1, 7)
                    log('t_boss', (s * 3.4, 0, 11.2), (s * 5.6, -1.2, 6.4), 1.3, 1.0, 7)
            hull('t_boss2', [(x, y, z + h) for x, y, h in ((-2.4, -1.4, 0), (2.4, -1.4, 0), (-2.4, 1.4, 0), (2.4, 1.4, 0), (-3.6, -1.5, 5.6),
                                                          (3.6, -1.5, 5.6), (-3.4, 1.6, 6), (3.4, 1.6, 6))])
            rock('t_boss', (0, -.8, z + 7.4), (1.9, 1.8, 1.7), 3, 16)
            for s in (-1, 1):
                hull('t_boss', [(s * 1.4, -.6, z + 7.9), (s * 1.4, -.6, z + 7.0), (s * 1.5, 0, z + 7.4), (s * 4.0, .3, z + 8.6)])
                box('t_oko', (s * .7, -2.35, z + 7.5), (.42, .2, .26))
            if not sit:
                log('drewno2', (6.0, -3.2, 3.6), (5.2, .6, 12), .35, .3, 6)
                hull('stal', [(5.0, .8, 12.4), (5.6, 0, 9), (7.6, 1.6, 13), (8.6, .4, 9.6), (8.2, .8, 11.4), (5.4, 1.2, 9)])
    G = 't_gobliny'
    for x, y, z in ((84.5, 6.5, 13.8), (-84.5, -6.5, 13.8), (86, -7, 13.8), (*ring(85, 34)[:2], 24.3), 
                    (*ring(85.5, 52)[:2], 12.3), (*ring(85, 157)[:2], 12.3)):
        with at((x, y, z), rz=math.atan2(y, x) - math.pi / 2):
            for s in (-1, 1):
                box('t_boss2', (s * .5, 0, .8), (.6, .7, 1.6))
                hull('t_boss', [(s * .5, 0, 3.9), (s * .5, 0, 3.4), (s * 1.9, .1, 4.1), (s * .5, .4, 3.7)])
            box('t_boss2', (0, 0, 2.3), (1.7, 1.0, 1.6))
            rock('t_boss', (0, -.1, 3.7), (.85, .85, .75), 2, 14)


# ------------------------------------------------------------------------------------------- Blender objects
def lin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4)
    return out


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    c = (*lin(CTX.get(name) or PAL[name][0]), 1)
    p.inputs['Base Color'].default_value = c
    p.inputs['Roughness'].default_value = .5 if name in METAL else .92
    p.inputs['Metallic'].default_value = METAL.get(name, 0)
    if name in EMIT:
        p.inputs['Emission Color'].default_value = c
        p.inputs['Emission Strength'].default_value = EMIT[name] * .45
        p.inputs['Base Color'].default_value = (0, 0, 0, 1)
    return m


def to_mesh(g):
    out = bmesh.new()
    mats = sorted(BM[g])
    for mi, mn in enumerate(mats):
        b = BM[g][mn]
        mp = {v: out.verts.new(v.co) for v in b.verts}
        for f in b.faces:
            out.faces.new([mp[v] for v in f.verts]).material_index = mi
        b.free()
    me = bpy.data.meshes.new(PREFIX + g if not g.startswith('t_') else 'TLO_' + g[2:])
    # hulls and tubes may wind either way: make every closed island face outwards
    bmesh.ops.recalc_face_normals(out, faces=[f for f in out.faces if all(not e.is_boundary for e in f.edges)])
    out.to_mesh(me)
    out.free()
    for mn in mats:
        me.materials.append(material(mn))
    return me


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def render_look():
    """Render only: Roblox materials have a grain, plain colours do not; add noise and cool distance haze."""
    for m in bpy.data.materials:
        nt = m.node_tree
        p = nt.nodes['Principled BSDF']
        if m.name in EMIT:
            continue
        col = p.inputs['Base Color'].default_value[:]
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        nz = nt.nodes.new('ShaderNodeTexNoise')
        sc_ = nt.nodes.new('ShaderNodeVectorMath')
        sc_.operation = 'MULTIPLY'
        rockish = m.name.startswith('t_skala') or m.name == 't_podloga'
        sc_.inputs[1].default_value = (.16, .16, .22) if rockish else (.9, .9, .35)
        nz.inputs['Detail'].default_value = 5
        nz.inputs['Roughness'].default_value = .65
        nt.links.new(geo.outputs['Position'], sc_.inputs[0])
        nt.links.new(sc_.outputs[0], nz.inputs['Vector'])
        r = nt.nodes.new('ShaderNodeValToRGB')
        k0, k1 = (.6, 1.3)
        r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = .32, .7
        r.color_ramp.elements[0].color = (*[c * k0 for c in col[:3]], 1)
        r.color_ramp.elements[1].color = (*[min(1, c * k1) for c in col[:3]], 1)
        nt.links.new(nz.outputs[0], r.inputs[0])
        nt.links.new(r.outputs[0], p.inputs['Base Color'])
        out = nt.nodes['Material Output']
        cam = nt.nodes.new('ShaderNodeCameraData')
        mr = nt.nodes.new('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 70, 520
        mr.inputs['To Max'].default_value = .5
        em = nt.nodes.new('ShaderNodeEmission')
        em.inputs['Color'].default_value = (*lin('#2E3C58'), 1)
        em.inputs['Strength'].default_value = .45
        mx = nt.nodes.new('ShaderNodeMixShader')
        nt.links.new(cam.outputs['View Distance'], mr.inputs[0])
        nt.links.new(mr.outputs[0], mx.inputs[0])
        nt.links.new(p.outputs[0], mx.inputs[1])
        nt.links.new(em.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs['Surface'])


SHOTS = {
    '1': ((0, -72, 14), (0, 62, 19), 24, 'tron'),       # the player's eye at the entry: game (0, 14, 62)
    '2': ((4, -51, 20), (0, 20, 11), 20, 'arena'),         # fight camera, 30 studs behind the player
    '3': ((-92, -118, 118), (6, 14, 4), 24, 'arena'),     # half flight, ceiling and roof beams hidden
    '4': ((-7, 42, 13), (0, 100, 25), 21, 'tron'),        # the Beast Throne
    '5': ((-6, -20, 15), (-90, 4, 18), 23, 'arena'),     # a drum gallery and the walkways
}


def render(sc):
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = int(arg('--samples', '28'))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.sample_clamp_indirect = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720
    sc.render.resolution_percentage = int(arg('--res', '100'))
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = float(arg('--exposure', '0.8'))
    w = bpy.data.worlds.new('w')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*lin('#5A76A8'), 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = float(arg('--ambient', '0.75'))   # = Roblox Ambient
    nt = w.node_tree
    lp, bg2, mx = (nt.nodes.new('ShaderNode' + t) for t in ('LightPath', 'Background', 'MixShader'))
    bg2.inputs[0].default_value = (*lin('#10141D'), 1)
    nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
    nt.links.new(nt.nodes['Background'].outputs[0], mx.inputs[1])
    nt.links.new(bg2.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes['World Output'].inputs[0])
    for i, (p, col, e, _) in enumerate(LIGHTS):
        L = bpy.data.lights.new('pl%d' % i, 'POINT')
        L.energy, L.color, L.shadow_soft_size = e, col, 1.6
        o = bpy.data.objects.new('pl%d' % i, L)
        o.location = p
        sc.collection.objects.link(o)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.clip_end = 2000
    O = bpy.data.objects
    for n in ('TLO_strop', 'TLO_sciana', 'TLO_podloga'):                # the ambient light passes the rock
        O[n].visible_diffuse = O[n].visible_shadow = False
    shots = {k: SHOTS[k] for k in arg('--shots', '12345')}
    if arg('--cam'):
        q = [float(t) for t in arg('--cam').split(',')]
        shots = {'x': (q[:3], q[3:6], q[6], arg('--boss', 'tron'))}
    for k, (loc, tgt, lens, boss) in shots.items():
        cam.location = loc
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        O['TLO_strop'].hide_render = O[PREFIX + 'belki_stropu'].hide_render = k == '3' or '--no-roof' in argv
        O['TLO_boss_tron'].hide_render = boss != 'tron'
        O['TLO_boss_arena'].hide_render = boss != 'arena'
        sc.render.filepath = os.path.join(arg('--out', HERE), '%s_%s.png' % (VER, k))
        bpy.ops.render.render(write_still=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for f in (throne, dais, shield_wall, banners, gallery, drum, walkway, tower, lambda: tower(True), ruin, totem, basket,
              long_ropes, roof_beams, loot, rack, tusks,
              floor_marks, terrain, figures):
        f()
    sc = bpy.context.scene
    col, tlo = bpy.data.collections.new('SALA'), bpy.data.collections.new('TLO')
    sc.collection.children.link(col)
    sc.collection.children.link(tlo)
    first, uniq, placed, parts, uparts, lines = [], 0, 0, 0, 0, []
    for g in BM:
        k = TS if g.startswith('tron_') else {'totem': 1.2, 'beben': 1.15, 'beben_lapa': 1.15}.get(g, 1)
        for b in BM[g].values():
            bmesh.ops.scale(b, verts=b.verts, vec=(k, k, k))
    for g in list(BM):
        me = to_mesh(g)
        if g.startswith('t_'):
            tlo.objects.link(bpy.data.objects.new(me.name, me))
            continue
        for i, (x, y, z, rz) in enumerate(PLACE[g]):
            ob = bpy.data.objects.new(me.name if i == 0 else '%s_%02d' % (me.name, i + 1), me)
            ob.location = (x, y, z)
            ob.rotation_euler = (0, 0, math.radians(rz))
            col.objects.link(ob)
            if i == 0:
                first.append(ob)
        t = tris(me)
        uniq += t
        placed += t * len(PLACE[g])
        uparts += len(me.materials)
        parts += len(me.materials) * len(PLACE[g])
        if len(PLACE[g]) > 1 and len(me.materials) > (5 if g == 'lup_skrzynie' else 4):
            print('ZA DUZO MATERIALOW', g, len(me.materials))
        lines.append('%-26s %5d tris x %2d  %s' % (me.name, t, len(PLACE[g]), ' '.join(m.name for m in me.materials)))
        assert t <= 5000, (g, t)
    lines.append('SUMA siatki=%d tris=%d wstawione=%d czesci_unikalne=%d czesci_scena=%d swiatla=%d' % (len(first), uniq, placed, uparts, parts, len(LIGHTS)))
    print('\n'.join(lines))
    bpy.context.view_layer.update()
    # contract check: nothing between 0.1 and 35 inside 50 studs (the roof beams are higher), the entry lane free
    bad = set()
    for ob in col.objects:
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            r = math.hypot(p.x, p.y)
            if (r < 50 and .1 < p.z < 35) or (p.y < 0 and p.y > -90 and abs(p.x) < 14 and .1 < p.z < 28):
                bad.add(ob.name)
            if 58.5 < r < 74 and .1 < p.z < 35 and p.y < 72:
                bad.add(ob.name + ' (74)')
    print('KONTRAKT', 'ok' if not bad else sorted(bad))
    if VER and '--no-export' not in argv:
        open(os.path.join(HERE, 'stats.txt'), 'w').write('\n'.join(lines) + '\nKONTRAKT %s\n' % (sorted(bad) or 'ok'))
        lay = {PREFIX + g: [{'x': round(x, 2), 'y': z, 'z': round(-10 - y, 2), 'yaw': round(rz, 1)} for x, y, z, rz in ps]
               for g, ps in PLACE.items()}
        lay['PointLight'] = [{'x': round(p[0], 2), 'y': p[2], 'z': round(-10 - p[1], 2), 'range': rg,
                              'color': [round(255 * min(1, c ** (1 / 2.2))) for c in cl]} for p, cl, _, rg in LIGHTS]
        json.dump(lay, open(os.path.join(HERE, 'uklad.json'), 'w'), indent=1)
        for o in first:
            o.select_set(True)
        bpy.context.view_layer.objects.active = first[0]
        bpy.ops.export_scene.gltf(filepath=os.path.join(HERE, VER + '.glb'), use_selection=True, export_yup=True,
                                  export_format='GLB', export_materials='EXPORT')
    if '--no-render' not in argv:
        render_look()
        render(sc)


main()
