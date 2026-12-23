"""Render scene of v4 (never exported): uklad4.py's graveyard in its real surroundings, each neighbour a plain mass at its
place from the city plan (cathedral, Lecznica, scriptorium, houses, streets). Helpers from scene.py."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix
import scene as S
import uklad4 as U

HERE = S.HERE
L2 = lambda x, z: (x - U.CX, U.CZ - z)         # game x, z -> the scene
V3 = ('brama', 'mur', 'naroznik', 'krypta', 'grob_a', 'grob_b', 'grob_c', 'grob_d', 'grob_e', 'aniol')

SHOTS = {       # camera, target, lens, exposure
    '1': ((-90, -61, 64), (5, -7, 0), 27, 1.2),
    '2': ((1.9, -36.5, 6.4), (0.6, 0, 6.6), 22, 0.75),
    '3': ((23.0, 2.0, 5.6), (45, 5.0, 6.8), 21, 0.7),
    '4': ((-9.0, -9.6, 5.8), (-29, -3.0, 5.0), 20, 0.75),
    '5': ((31.6, 12.5, 5.8), (30.6, 42, 3.4), 23, 0.75),
    '6': ((42, 104, 78), (2, 4, 0), 27, 1.2),
    '7': ((4, -5, 5.6), (22, -14, 1.5), 20, 0.6),
}


def mass(m, poly, z0, z1, top=None, mt=None, ridge=0.0):
    """Extruded footprint; top: roof height over it (hipped to a ridge along its longer side)."""
    b = bmesh.new()
    n = len(poly)
    lo, hi = [b.verts.new((*p, z0)) for p in poly], [b.verts.new((*p, z1)) for p in poly]
    for i in range(n):
        b.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    b.faces.new(hi)
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    S.mesh(b, m, 'mass')
    if top:
        c = Vector((sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n))
        e = [c + (Vector(p) - c) * 1.07 for p in poly]
        long = max(range(4), key=lambda i: (e[(i + 1) % 4] - e[i]).length)
        a = (e[(long + 1) % 4] - e[long]) / 2 * ridge
        b = bmesh.new()
        v = [b.verts.new((*p, z1)) for p in e]
        r0, r1 = b.verts.new((*(c - a), z1 + top)), b.verts.new((*(c + a), z1 + top))
        k = [v[(long + i) % 4] for i in range(4)]
        if ridge:
            for f in ((k[0], k[1], r1, r0), (k[1], k[2], r1), (k[2], k[3], r0, r1), (k[3], k[0], r0)):
                b.faces.new(f)
        else:
            for i in range(4):
                b.faces.new((k[i], k[(i + 1) % 4], r0))
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        S.mesh(b, mt, 'mass')


def rect(x0, z0, x1, z1):
    (a, b), (c, d) = L2(x0, z0), L2(x1, z1)
    a, c, b, d = min(a, c), max(a, c), min(b, d), max(b, d)
    return [(a, b), (c, b), (c, d), (a, d)]


def windows(m, poly, zs, step, w=1.3, h=3.4, skip=0.25, rr=random):
    b = bmesh.new()
    for i in range(len(poly)):
        p, q = Vector(poly[i]), Vector(poly[(i + 1) % len(poly)])
        L = (q - p).length
        u = (q - p) / L
        n = Vector((u.y, -u.x))
        k = int(L / step)
        for z in zs:
            for j in range(k):
                if rr.random() < skip:
                    continue
                c = p + u * (L * (j + 0.5) / k) + n * 0.08
                b.faces.new([b.verts.new((*(c + u * s), t)) for s, t in ((-w / 2, z), (w / 2, z), (w / 2, z + h), (-w / 2, z + h))])
    S.mesh(b, m, 'win')


def town(rr):
    stone, st2 = S.flat('cs', '#6E6A64'), S.flat('cs2', '#59564F')
    wall, slate, red = S.flat('cw', '#A89F8D'), S.flat('cr', '#333A46', 0.85), S.flat('cr2', '#6E382A', 0.85)
    glow, street = S.flat('cg', '#FFB35C', 0.5, '#FFA94A', 2.6), S.flat('street', '#6E6A66', nz=0.8, hex2='#54504C')
    # cathedral: nave with aisles, its tower at the far end, buttresses
    aisle, nave = rect(-160, -53, -96, 12), rect(-145, -57.5, -111, 12)
    mass(stone, aisle, -1, 20, 7, slate, 0.6)
    mass(stone, nave, -1, 38, 17, slate, 0.8)
    windows(glow, aisle, (6,), 9, 2.0, 9, 0.1, rr)
    windows(glow, nave, (24,), 9, 2.0, 9, 0.1, rr)
    for x in range(-156, -96, 9):
        mass(st2, rect(x - 1, -54.6, x + 1, -53), -1, 17)
    mass(stone, rect(-139, 12, -117, 40), -1, 52, 28, slate)
    windows(glow, rect(-139, 12, -117, 40), (36,), 8, 2.0, 9, 0, rr)
    # Lecznica, scriptorium
    a = rect(-162, -190, -117, -146)
    mass(wall, a, -1, 24, 15, slate, 0.45)
    mass(stone, [(x * 1.0, y) for x, y in rect(-168, -196, -109, -140)], -1, 9, 4, slate, 0.5)
    windows(glow, a, (12.5, 18), 6.5, 1.5, 3.2, 0.35, rr)
    windows(glow, rect(-168, -196, -109, -140), (3.2,), 7, 1.5, 3.4, 0.35, rr)
    a = rect(-210, -144, -197.5, -126)
    mass(wall, a, -1, 19, 11, slate, 0.4)
    windows(glow, a, (4, 12), 5, rr=rr)
    # houses, from the plan (h042 is taken away)
    for i, (x, z, w, d, rot) in enumerate(((-75.2, -144.6, 20, 22, 349), (-55.6, -116.7, 15, 22, 243), (-47.1, -130.9, 18, 20, 243), (-202, -164, 18, 20, 16), (-78, -60, 0, 0, 0))):
        if not w:
            continue
        a = math.radians(rot)
        P = []
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            lx, lz = sx * w / 2, sz * d / 2
            P.append(L2(x + lx * math.cos(a) + lz * math.sin(a), z - lx * math.sin(a) + lz * math.cos(a)))
        P = P[::-1]
        mass(wall, P, -1, 21, 12, red if i in (0, 3) else slate, 0.45)
        mass(st2, [tuple(Vector((sum(p[0] for p in P) / 4, sum(p[1] for p in P) / 4)) * -0.02 + Vector(p) * 1.02) for p in P], -1, 8)
        windows(glow, P, (11, 16.5), 4.6, 1.4, 2.8, 0.45, rr)
    for k, poly in enumerate((rect(-185, -85, -66, -75), rect(-260, -111, -185, 5), rect(-191, -58, -173, 47), rect(-168, -60, -88, -53))):
        b = bmesh.new()
        b.faces.new([b.verts.new((*p, 0.03 + 0.012 * k)) for p in poly])
        S.mesh(b, street, 'street')
    for pts, w in (([(-72, 44), (-70, -40), (-44, -100), (-18, -150)], 5), ([(-18, -150), (-60, -160), (-102, -168)], 5)):
        S.mesh(S.path_mesh([L2(*p) for p in pts], w, rr, 0.04), street, 'street')


def render(B, shots, samples, pct):
    B.reset()
    rr = random.Random(7)
    if shots[0] == 'kit':
        return S.kit_shots(B, 'v4', shots[1:], samples, pct)
    kits, lights = {}, {}
    for ver in ('v3', 'v4'):
        for name, fn, _ in B.PIECES[ver]:
            kits[name] = S.glb(os.path.join(HERE, f'{ver}_{name}.glb'))
            B.LIGHTS.clear()
            fn()
            lights[name] = list(B.LIGHTS)
    b = bmesh.new()
    b.faces.new([b.verts.new(p) for p in ((-700, -700, 0), (700, -700, 0), (700, 700, 0), (-700, 700, 0))])
    S.mesh(b, S.flat('grass', '#4E6B3E', nz=0.35, hex2='#35502F'), 'ground')
    gravel = S.flat('gravel', '#75706A', nz=1.6, hex2='#575048')
    for k, (_, pts, w) in enumerate(U.PATHS):
        S.mesh(S.path_mesh(pts, w / 2, rr, 0.03 + 0.004 * k), gravel, 'path')
    for k, c in enumerate(U.PLAZA):
        S.mesh(S.path_mesh(None, 0, rr, 0.06 + 0.004 * k, c), gravel, 'plaza')
    S.mesh(S.path_mesh([(0, -26), (0, -20)], 3.2, rr, 0.065), gravel, 'fore')
    L = U.layout()
    solid = [U.fp(i) for i in L if i[0] not in ('mur', 'naroznik', 'brama')]
    from shapely.geometry import Point, Polygon, LineString
    inner = Polygon(U.OUT).buffer(-1.2)
    bare = [LineString(p).buffer(w / 2 + 0.2, cap_style=2) for _, p, w in U.PATHS] + [Point(x, y).buffer(r + 0.2) for x, y, r in U.PLAZA] + solid
    tuft = bmesh.new()
    for _ in range(2200):
        x, y = rr.uniform(U.W, U.E), rr.uniform(U.S, U.AY)
        if not inner.contains(Point(x, y)) or any(s.contains(Point(x, y)) for s in bare):
            continue
        for k in range(3):
            a, h = rr.uniform(0, 6.28), rr.uniform(0.3, 0.75)
            p = Vector((x + rr.uniform(-0.2, 0.2), y + rr.uniform(-0.2, 0.2), -0.02))
            s = Vector((math.cos(a), math.sin(a), 0)) * 0.09
            tuft.faces.new([tuft.verts.new(v) for v in (p - s, p + s, p + Vector((rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), h)))])
    S.mesh(tuft, S.flat('tuft', '#55753F'), 'tufts')
    ym = [S.flat('y%d' % i, c) for i, c in enumerate(('#24422F', '#1F3A2A', '#33291F'))]
    for name, x, y, r, s, lean in L:
        if name == 'cis':
            S.yew(ym, x, y, 0.62 * s, rr)
            continue
        M = Matrix.Translation((x, y, -0.05 if lean != (0.0, 0.0) else 0)) @ Matrix.Rotation(math.radians(r), 4, 'Z') @ Matrix.Rotation(math.radians(lean[0]), 4, 'X') @ Matrix.Rotation(math.radians(lean[1]), 4, 'Y')
        S.put(kits[name], M @ Matrix.Diagonal((s if name == 'mur' else 1, 1, 1, 1)))
        for p, e in lights[name]:       # Roblox bloom stand-in, render only
            S.lamp('POINT', M @ Vector(p), 130 * e, (1.0, 0.66, 0.36), size=0.3)
    coat, skin = S.flat('coat', '#1E2A44'), S.flat('skin', '#B99A80')
    for x, y, yaw in ((4.6, -26.8, 0.5), (-15, 4.8, 1.2), (35.4, 6.3, 1.4), (29.0, 30, 0.2), (-21.3, -4.4, 0.8), (-20, -30, 1.5)):
        for m, parts in ((coat, (((0, 0, 1.0), (1.5, 0.8, 2.0)), ((0, 0, 2.95), (1.8, 1.0, 1.9)))), (skin, (((0, 0, 4.4), (1.0, 1.0, 1.0)),))):
            b = bmesh.new()
            for c, d in parts:
                S.rbox(b, c, d)
            S.mesh(b, m, 'npc', (x, y, 0), yaw)
    town(rr)
    peaks(rr)
    sc, cam, cd = S.setup(samples, pct, (math.radians(58), 0, math.radians(-38)), 0.55)
    for s in shots:
        loc, tgt, lens, ex = SHOTS[s]
        sc.view_settings.exposure = ex
        S.shoot(sc, cam, cd, loc, tgt, lens, os.path.join(HERE, f'v4_{s}.png') if pct == 100 else f'/tmp/cmentarz/v4_{s}.png')


def peaks(rr):
    peak, snow = S.flat('peak', '#46536E'), S.flat('snow', '#C2CCDB', 0.8)
    for k in range(20):
        a = 2 * math.pi * k / 20 + rr.uniform(-0.1, 0.1)
        dd, h = rr.uniform(420, 560), rr.uniform(130, 215)
        for m, r0, dz, cap, hh in ((peak, h * 0.8, h / 2 - 30, False, h), (snow, h * 0.25, h - 30 - h * 0.15, True, h * 0.3)):
            b = bmesh.new()
            bmesh.ops.create_cone(b, cap_ends=cap, segments=7, radius1=r0, radius2=0.0, depth=hh)
            bmesh.ops.translate(b, vec=Vector((dd * math.sin(a), dd * math.cos(a), dz)), verts=b.verts)
            S.mesh(b, m, 'peak')
