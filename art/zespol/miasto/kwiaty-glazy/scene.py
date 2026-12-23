"""Render scenes of miasto.kwiaty-glazy (never exported), Cycles; helpers from miasto.drzewa-miejskie.
    python3 scene.py <v1|v2> <1,2,3 | model names> [samples] [percent]      BF=1: back faces in magenta (to /tmp/kwi)
1 a meadow by the houses, 30 clumps; 2 the pond's low shore, boulders, reeds, lilies, the Mage's Rock behind; 3 every model."""
import bpy, bmesh, importlib.util, math, os, random, sys
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
OUT = '/tmp/kwi'
sys.path.insert(0, os.path.join(ART, 'drzewa-miejskie'))
spec = importlib.util.spec_from_file_location('drz_scene', os.path.join(ART, 'drzewa-miejskie', 'scene.py'))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)
flat, mesh, put, quad = D.flat, D.mesh, D.put, D.quad
FLOWERS = ('biale', 'zolte', 'fiolet', 'maki', 'klosy')
GRASS = ('#4C693C', '#3A5530')


def grain(parts):
    """Slate's grain on the stones, a stand-in for Roblox's material"""
    for me, _ in parts:
        for m in me.materials:
            if '__Slate' in me.name and not m.get('g'):
                m['g'] = 1
                nt = m.node_tree
                p = nt.nodes['Principled BSDF']
                c = p.inputs['Base Color'].default_value[:3]
                tc, n, r, b = (nt.nodes.new('ShaderNode' + k) for k in ('TexCoord', 'TexNoise', 'ValToRGB', 'Bump'))
                n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = 1.6, 6
                e = r.color_ramp.elements
                e[0].position, e[0].color = 0.32, (*(x * 0.72 for x in c), 1)
                e[1].position, e[1].color = 0.7, (*(x * 1.18 for x in c), 1)
                b.inputs['Strength'].default_value, b.inputs['Distance'].default_value = 0.4, 0.12
                for a, z in ((tc.outputs['Object'], n.inputs['Vector']), (n.outputs['Fac'], r.inputs['Fac']), (r.outputs['Color'], p.inputs['Base Color']),
                             (n.outputs['Fac'], b.inputs['Height']), (b.outputs['Normal'], p.inputs['Normal'])):
                    nt.links.new(a, z)
    return parts


def models(ver, names):
    return {n: grain(D.glb(os.path.join(HERE, f'{ver}_{n}.glb'))['kwi_' + n]) for n in names}


def ground(x0, x1, y0, y1, h, m, step=1.5):
    b = bmesh.new()
    nx, ny = int((x1 - x0) / step), int((y1 - y0) / step)
    g = [[b.verts.new((x, y, h(x, y))) for y in (y0 + (y1 - y0) * j / ny for j in range(ny + 1))] for x in (x0 + (x1 - x0) * i / nx for i in range(nx + 1))]
    for i in range(nx):
        for j in range(ny):
            b.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1])).smooth = True
    mesh(b, m, 'ground')


def turf(rr, spots, h):
    """the terrain's own short grass"""
    b = bmesh.new()
    for x, y in spots:
        for _ in range(3):
            p = Vector((x + rr.uniform(-0.25, 0.25), y + rr.uniform(-0.25, 0.25), 0))
            p.z = h(p.x, p.y) - 0.03
            a = rr.uniform(0, 6.28)
            s = Vector((math.cos(a), math.sin(a), 0)) * 0.06
            b.faces.new([b.verts.new(v) for v in (p - s, p + s, p + Vector((rr.uniform(-0.15, 0.15), rr.uniform(-0.15, 0.15), rr.uniform(0.2, 0.42))))])
    mesh(b, flat('turf', '#4A673A'), 'turf')


def water(x0, x1, y0, y1, z=0.0):
    m = flat('water', '#1B5058', 0.09)
    nt = m.node_tree
    nn, bp, tc = nt.nodes.new('ShaderNodeTexNoise'), nt.nodes.new('ShaderNodeBump'), nt.nodes.new('ShaderNodeTexCoord')
    nn.inputs['Scale'].default_value, nn.inputs['Detail'].default_value = 0.7, 3
    bp.inputs['Strength'].default_value, bp.inputs['Distance'].default_value = 0.25, 0.22
    nt.links.new(tc.outputs['Object'], nn.inputs['Vector'])
    nt.links.new(nn.outputs['Fac'], bp.inputs['Height'])
    nt.links.new(bp.outputs['Normal'], nt.nodes['Principled BSDF'].inputs['Normal'])
    quad(x0, x1, y0, y1, z, m)


def scene1(ver, rr):
    K, T, H = models(ver, FLOWERS), {n: D.glb(os.path.join(ART, 'drzewa-miejskie', f'v3_{n}.glb'))['drz_' + n] for n in ('dab_b', 'brzoza', 'jablon_b', 'krzak_a', 'krzak_b')}, D.houses()
    h = lambda x, y: 0.35 * noise.noise(Vector((x * 0.09, y * 0.09, 3))) - (0.0 if y > -40 else 0)
    g = flat('grass', GRASS[0], nz=0.3, hex2=GRASS[1])
    quad(-400, 400, 60, 500, -0.3, g)
    ground(-70, 70, -45, 62, h, g)
    path = lambda x: 3.6 * math.sin(x * 0.07) - 1.5
    b = bmesh.new()
    prev = None
    for i in range(121):
        x = -60 + i
        cur = [b.verts.new((x, path(x) + d + rr.uniform(-0.25, 0.25), h(x, path(x) + d) + 0.05)) for d in (-1.7, 1.7)]
        if prev:
            b.faces.new((prev[0], cur[0], cur[1], prev[1]))
        prev = cur
    mesh(b, flat('path', '#6A5E4E', nz=1.2, hex2='#4C4337'), 'path')
    for n, x, y, r in (('city_cottage_02', -17, 27, 8), ('city_townhouse_2f', 4, 31, -3), ('city_cottage_02', 24, 27, -10), ('city_townhouse_3f', -42, 32, 6), ('city_workshop_02', 47, 32, -8)):
        put(H[n], x, y, r)
        D.warm(x + 1.5, y - 11.5, 6.5, 120)
    for n, x, y, r, s in (('dab_b', -28, 13, 0, 1), ('jablon_b', 12.5, 15, 30, 1), ('brzoza', 34, 12, 60, 1), ('krzak_a', -8, 13.5, 0, 1), ('krzak_b', 15, 9.5, 40, 0.9), ('krzak_a', -21, 9, 100, 0.8), ('dab_b', -4, 52, 0, 1.2), ('brzoza', 18, 50, 0, 1.2)):
        put(T[n], x, y, r, s, -0.1)
    pts, tries = [], 0      # clumps in loose drifts, as the meadow scatter with one key per spot
    drift = [('biale', -4, -8.5), ('fiolet', 2.6, -9.5), ('maki', -9, -6.5), ('zolte', 4.5, 6), ('klosy', -1, -12), ('maki', 1.5, 8), ('biale', -9.5, 6), ('klosy', 9, -5.5), ('fiolet', -14, -8)]
    while len(pts) < 30 and tries < 4000:
        n, cx, cy = drift[(len(pts) + tries // 60) % len(drift)]
        tries += 1
        a, q = rr.uniform(0, 6.28), 3.6 * math.sqrt(rr.random())
        x, y = cx + q * math.cos(a), cy + q * math.sin(a)
        if abs(y - path(x)) > 2.5 and all((x - u) ** 2 + (y - v) ** 2 > 2.3 for _, u, v in pts):
            pts.append((n if rr.random() < 0.8 else rr.choice(FLOWERS), x, y))
    for n, x, y in pts:
        put(K[n], x, y, rr.uniform(0, 360), rr.uniform(0.85, 1.12), h(x, y))
    print('clumps', len(pts))
    turf(rr, [(x, y) for x, y in ((rr.uniform(-30, 26), rr.uniform(-18, 22)) for _ in range(5200)) if abs(y - path(x)) > 1.8], h)
    D.person(4.2, path(4.2) + 0.3, 1.9, 0.1)
    D.peaks(rr)
    S = D.setup(SAMPLES, PCT, (math.radians(56), 0, math.radians(-42)), 0.66)
    D.shoot(S, (2.0, -18.6, 5.2), (-2.6, 2, 2.0), 24, f'{DST}/{ver}_1.png')


def cliff(rr, cx, cy, rx, ry, z0, z1):
    """the Mage's Rock as the terrain draws it: a sheer broken wall, a coping, a green top"""
    n = 72
    rows = (z0, 0.6, 4.5, 9, z1)
    mats = [flat('ck%d' % i, c, nz=0.35, hex2=d) for i, (c, d) in enumerate((('#46423D', '#34322E'), ('#69645D', '#4C4842'), ('#757068', '#5B564F')))]
    P = []
    for i, z in enumerate(rows):
        P.append([Vector((cx + (rx + (i < 2) * 0.8 + rr.uniform(-1.5, 1.5) * (0 < i < 4)) * math.cos(a), cy + (ry + (i < 2) * 0.8 + rr.uniform(-1.5, 1.5) * (0 < i < 4)) * math.sin(a), z + rr.uniform(-1, 1) * (1 < i < 4))) for a in (2 * math.pi * (k + 0.5 * (i % 2)) / n for k in range(n))])
    bms = [bmesh.new() for _ in mats]
    for i, (p, q) in enumerate(zip(P, P[1:])):
        for k in range(n):
            m = (k + 1) % n
            ts = ((p[k], p[m], q[k]), (p[m], q[m], q[k])) if i % 2 == 0 else ((p[k], p[m], q[m]), (p[k], q[m], q[k]))
            for t in ts:
                b = bms[0 if i == 0 else rr.choice((1, 2, 2))]
                b.faces.new([b.verts.new(v) for v in t])
    for b, m in zip(bms, mats):
        mesh(b, m, 'cliff')
    b = bmesh.new()
    b.faces.new([b.verts.new(v - UPZ * 0.4) for v in P[-1]])
    mesh(b, flat('top', '#46633A'), 'top')
    b = bmesh.new()
    for k in range(n):
        p, q = P[-1][k], P[-1][(k + 1) % n]
        o = Vector((p.x - cx, p.y - cy, 0)).normalized() * 0.7
        w = [p + o, q + o, q - o, p - o]
        lo, hi = [b.verts.new(v - UPZ * 0.5) for v in w], [b.verts.new(v + UPZ * 1.4) for v in w]
        for f in ((lo[0], lo[1], hi[1], hi[0]), (hi[0], hi[1], hi[2], hi[3]), (lo[2], lo[3], hi[3], hi[2])):
            b.faces.new(f)
    mesh(b, flat('cope', '#8A867F', nz=0.6, hex2='#65625D'), 'cope')


UPZ = Vector((0, 0, 1))


def scene2(ver, rr):
    """x along the shore, the pond to +Y; the shore 2.6 high as the pond's north bank (z -380)."""
    names = ('glaz_a', 'glaz_b', 'glaz_c', 'trzciny', 'lilie') + FLOWERS
    K = models(ver, names)
    T = {n: D.glb(os.path.join(ART, 'drzewa-miejskie', f'v3_{n}.glb'))['drz_' + n] for n in ('wierzba', 'krzak_a', 'brzoza')}
    edge = lambda x: 1.2 * math.sin(x * 0.13) + 0.5 * math.sin(x * 0.41)

    def h(x, y):
        e = y - edge(x)
        t = max(0, min(1, (e + 3.2) / 3.4))
        return (2.4 + 0.2 * noise.noise(Vector((x * 0.1, y * 0.1, 0)))) * (1 - t * t * (3 - 2 * t)) - max(0, e) * 0.75 - 0.0
    ground(-80, 80, -45, 8, h, flat('grass', GRASS[0], nz=0.3, hex2=GRASS[1]), 1.0)
    b = bmesh.new()         # wet earth at the brink
    for i in range(160):
        x = -80 + i
        P = [(u, edge(u) + d, h(u, edge(u) + d) + 0.04) for u, d in ((x, -1.1 + 0.3 * math.sin(x * 1.7)), (x + 1, -1.1 + 0.3 * math.sin((x + 1) * 1.7)), (x + 1, 0.8), (x, 0.8))]
        b.faces.new([b.verts.new(p) for p in P])
    mesh(b, flat('mud', '#51463A', nz=0.8, hex2='#3A332B'), 'mud')
    water(-500, 500, -4, 500)
    cliff(rr, 6, 66, 62, 38, -3, 14)
    ig = '/tmp/kwi/iglica.glb'
    if os.path.exists(ig):
        P = [p for v in D.glb(ig).values() for p in v]
        put(P, -10, 68, 20, 1, 13.6)
    D.warm(-10, 44, 20, 1500)
    for n, x, y, r, s in (('glaz_a', -3.4, 9.6, 10, 1.1), ('glaz_b', 9.5, 14.5, -20, 1.2), ('glaz_c', -14.5, 13.5, 20, 1.0), ('glaz_a', 21, 9.5, 150, 0.85), ('glaz_b', -27, 22, 60, 1.33), ('glaz_c', 3.5, 22.5, 200, 0.95), ('glaz_b', 27, 25, 100, 1.0)):
        put(K[n], x, y, r, s)
    for x, e, r, s in ((-11.0, 1.5, 0, 1), (-8.4, 1.9, 130, 0.85), (6.4, 1.4, 60, 1.05), (9.2, 1.9, 200, 0.88), (12.4, 1.5, 300, 1), (-21, 1.5, 20, 1), (-24, 2.0, 100, 1.1), (25, 1.4, 20, 1)):
        put(K['trzciny'], x, edge(x) + e, r, s)
    for x, y, r, s in ((1.6, 5.4, 0, 1), (4.6, 8.4, 100, 0.9), (-7.6, 6.6, 210, 1), (15.5, 6.0, 40, 1), (-17, 5.6, 0, 1)):
        put(K['lilie'], x, y, r, s, 0.03)
    for x, e, r in ((16, -5.5, 0), (-17.5, -5.5, 0)):
        put(T['wierzba' if x < 0 else 'krzak_a'], x, edge(x) + e, r, 1, 2.1)
    for i in range(16):
        x, e = rr.uniform(-9, 14), rr.uniform(-5.2, -3.2)
        put(K[FLOWERS[i % 5]], x, edge(x) + e, rr.uniform(0, 360), rr.uniform(0.85, 1.1), h(x, edge(x) + e))
    turf(rr, [(x, edge(x) + rr.uniform(-9, -1.6)) for x in (rr.uniform(-22, 22) for _ in range(2300))], h)
    D.person(-5.6, edge(-5.6) - 1.6, 0.4, h(-5.6, edge(-5.6) - 1.6))
    D.peaks(rr)
    S = D.setup(SAMPLES, PCT, (math.radians(55), 0, math.radians(-30)), 0.66)
    D.shoot(S, (3.2, -11.5, 6.9), (-1.2, 12, 3.9), 21, f'{DST}/{ver}_2.png')


def scene3(ver, rr):
    K = models(ver, FLOWERS + ('glaz_a', 'glaz_b', 'glaz_c', 'trzciny', 'lilie'))
    g = flat('grass', GRASS[0], nz=0.3, hex2=GRASS[1])
    quad(-300, 300, -300, -2.6, 0.25, g)
    quad(-300, 300, 30, 500, 0.25, g)
    b = bmesh.new()
    D.rbox(b, (0, -2.5, -0.5), (600, 0.5, 1.6))
    mesh(b, flat('kerb', '#7E7B76', nz=0.7, hex2='#5E5C59'), 'kerb')
    water(-300, 300, -2.6, 30)
    for i, n in enumerate(FLOWERS):
        put(K[n], -4.0 + 3.35 * i, -13.0, 0, 1, 0.25)
    for n, x, y in (('glaz_a', -11.8, 3), ('glaz_b', -1.4, 3), ('glaz_c', 7.0, 3), ('trzciny', 13.2, 2.6), ('lilie', 17.4, 0.6)):
        put(K[n], x, y, 0, 1, 0.03 if n == 'lilie' else 0)
    D.person(-4.9, -3.6, -0.3, 0.25)
    D.peaks(rr)
    S = D.setup(SAMPLES, PCT, (math.radians(52), 0, math.radians(-38)), 0.66)
    D.shoot(S, (2.6, -29.0, 12.0), (2.8, 0, -0.6), 31, f'{DST}/{ver}_3.png')


def close(ver, n):
    K = models(ver, (n,))
    wet = n not in FLOWERS
    (water(-300, 300, -300, 300) if wet else quad(-300, 300, -300, 300, 0, flat('grass', GRASS[0], nz=0.3, hex2=GRASS[1])))
    d = 7.5 if wet else 2.4
    for j, r in enumerate((0, 120, 240)):
        put(K[n], (j - 1) * d, 0, r)
    S = D.setup(SAMPLES, PCT, (math.radians(52), 0, math.radians(-38)), 0.66)
    D.shoot(S, (0, -21, 9) if wet else (0, -7, 3.2), (0, 0, 0.9) if wet else (0, 0, 0.55), 32, f'{OUT}/kit_{ver}_{n}.png')


if __name__ == '__main__':
    ver, shots = sys.argv[1], sys.argv[2].split(',')
    SAMPLES, PCT = D.SAMPLES, D.PCT = [int(sys.argv[i]) if len(sys.argv) > i else x for i, x in ((3, 24), (4, 100))]
    DST = HERE if PCT == 100 else OUT
    os.makedirs(OUT, exist_ok=True)
    for s in shots:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        globals()['scene' + s](ver, random.Random(7)) if s in '123' else close(ver, s)
