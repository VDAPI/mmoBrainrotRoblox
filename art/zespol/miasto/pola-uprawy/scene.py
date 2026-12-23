"""Render scenes of miasto.pola-uprawy (never exported), Cycles; helpers from miasto.drzewa-miejskie.
    python3 scene.py <v1|v2> <1,2,3 | a model's name> [samples] [percent]
1 a player's eye on the field road, the city gate ahead; 2 the patchwork from the wall; 3 every model + inside the grain.
Modules are placed as the game would: turned and pitched along the strip, stretched to its share, no shear."""
import bpy, bmesh, importlib.util, math, os, random, sys
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
OUT = '/tmp/upr'
sys.path.insert(0, os.path.join(ART, 'drzewa-miejskie'))
spec = importlib.util.spec_from_file_location('drz_scene', os.path.join(ART, 'drzewa-miejskie', 'scene.py'))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)
flat, mesh, put, quad = D.flat, D.mesh, D.put, D.quad
CROPS = {'wheat': (2.4, '#C49C48', '#DDB860'), 'rye': (2.9, '#AE9560', '#C9B07A'), 'barley': (2.0, '#CDB974', '#E2D08E'), 'oats': (2.1, '#A3A058', '#B9B46C')}
LAN3 = {'wheat': '#9E7D3A', 'rye': '#8B774D', 'barley': '#A4945D', 'oats': '#828046'}       # v3: the stalks 20% darker than CROPS.c
GRASS = ('#4C693C', '#3A5530')


def shade(name, hexc, scale=2.2, leaf=False, both=False):
    """Colour with a grain (stand-in for Roblox's Grass / Ground) and Roblox's culling: a back face is not drawn, unless `both` (MeshPart.DoubleSided)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    p.inputs['Roughness'].default_value, p.inputs['Specular IOR Level'].default_value = 1, 0
    c = D.srgb(hexc)
    N = lambda k: nt.nodes.new('ShaderNode' + k)
    tc, n, r, gm, tr, mi = N('TexCoord'), N('TexNoise'), N('ValToRGB'), N('NewGeometry'), N('BsdfTransparent'), N('MixShader')
    n.inputs['Scale'].default_value, n.inputs['Detail'].default_value = scale, 6
    e = r.color_ramp.elements
    e[0].position, e[0].color = 0.36, (*(x * 0.8 for x in c), 1)
    e[1].position, e[1].color = 0.66, (*(min(1, x * 1.1) for x in c), 1)
    lit = p.outputs[0]
    if leaf:        # Roblox lights a blade by its (upturned) normal; Cycles blacks out the side facing away from the sun
        lu, mu, ge = N('BsdfTranslucent'), N('MixShader'), N('NewGeometry')
        mu.inputs[0].default_value = 0.45
        nt.links.new(ge.outputs['True Normal'], lu.inputs['Normal'])
        for k in (0, 1):
            e[k].color = (*(min(1, x * 1.25) for x in e[k].color[:3]), 1)
        nt.links.new(r.outputs['Color'], lu.inputs['Color']), nt.links.new(lit, mu.inputs[1]), nt.links.new(lu.outputs[0], mu.inputs[2])
        lit = mu.outputs[0]
    for a, z in ((tc.outputs['Object'], n.inputs['Vector']), (n.outputs['Fac'], r.inputs['Fac']), (r.outputs['Color'], p.inputs['Base Color']),
                 (gm.outputs['Backfacing'], mi.inputs[0]), (lit, mi.inputs[1]), (tr.outputs[0], mi.inputs[2]), (mi.outputs[0], nt.nodes['Material Output'].inputs['Surface'])):
        nt.links.new(a, z)
    if both:
        for l in list(mi.inputs[0].links):
            nt.links.remove(l)
        mi.inputs[0].default_value = 0
    return m


def models(ver):
    """{(crop, 'a' | 'b') or model: parts}"""
    K = {}
    for n in ('zboze_a', 'zboze_b', 'mlode', 'mendel', 'bela', 'bruzdy'):
        parts = D.glb(os.path.join(HERE, f'{ver}_{n}.glb'))['upr_' + n]
        if n.startswith('zboze'):
            for crop, (h, c, top) in CROPS.items():
                c = LAN3[crop] if ver == 'v3' else c
                q = []
                for me, m in parts:
                    me = me.copy()
                    k = f'{crop}_{"t" if "klosy" in me.name else "c"}'
                    me.materials.clear()
                    me.materials.append(bpy.data.materials.get(k) or shade(k, top if 'klosy' in me.name else c, leaf='klosy' in me.name, both=ver == 'v3'))
                    q.append((me, m))
                K[crop, n[-1]] = q
            continue
        for me, m in parts:
            c = me.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value[:3]
            hexc = '#' + ''.join('%02X' % round(255 * (x * 12.92 if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055)) for x in c)
            me.materials.clear()
            me.materials.append(shade(n + hexc, hexc, 1.6, n == 'mlode'))
        K[n] = parts
    return K


def place(parts, M):
    for me, m in parts:
        o = bpy.data.objects.new('i', me)
        o.matrix_world = M @ m
        bpy.context.scene.collection.objects.link(o)


def strip(K, rr, h, crop, x, y, deg, l, w=11.5):
    """A strip of `crop` centred at (x, y), its length along `deg`."""
    a = math.radians(deg)
    u = Vector((math.cos(a), math.sin(a), 0))
    v = Vector((-u.y, u.x, 0))
    at = lambda t, q=0: Vector((x, y, 0)) + u * t + v * q
    if crop in ('stubble', 'hay', 'ploughed'):
        b = bmesh.new()
        N = max(2, int(l / 4))
        P = [[b.verts.new((p.x, p.y, h(p.x, p.y) + 0.06)) for p in (at(-l / 2 + l * i / N, q) for q in (-w / 2, 0, w / 2))] for i in range(N + 1)]
        for i in range(N):
            for j in (0, 1):
                b.faces.new((P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]))
        c = {'stubble': ('#A98F56', '#8A7446'), 'hay': ('#6E7A42', '#55683A'), 'ploughed': ('#503E2D', '#3F3124')}[crop]
        mesh(b, bpy.data.materials.get('g' + crop) or flat('g' + crop, c[0], nz=1.2, hex2=c[1]), 'strip')
    if crop == 'stubble':
        t, k = -l / 2 + 3, 0
        while t < l / 2 - 3:
            for q in (-w / 4, w / 4):
                p = at(t + (k % 2) * 3.2, q)
                put(K['mendel'], p.x, p.y, rr.uniform(0, 360), rr.uniform(0.95, 1.08), h(p.x, p.y))
            t, k = t + 6.5, k + 1
        return
    if crop == 'hay':
        t = -l / 2 + rr.uniform(4, 9)
        while t < l / 2 - 4:
            p = at(t, rr.uniform(-w / 2 + 2.5, w / 2 - 2.5))
            put(K['bela'], p.x, p.y, rr.uniform(0, 180), 1, h(p.x, p.y) - 0.05)
            t += rr.uniform(9, 14)
        return
    n = math.ceil(l / 20 - 0.01)
    turn = rr.random() < 0.5        # the whole strip one way, so its ears bend one way
    for k in range(n):
        p, q = at(-l / 2 + l * k / n), at(-l / 2 + l * (k + 1) / n)
        p.z, q.z = (sum(h(*(e + v * s).xy) for s in (-5, 0, 5)) / 3 for e in (p, q))
        X = (q - p).normalized()
        if turn:
            X = -X
        Y = Vector((0, 0, 1)).cross(X).normalized()
        Z = X.cross(Y)
        kind = crop if crop in CROPS else None
        s = Matrix.Diagonal(((q - p).length / 20, 1, CROPS[crop][0] / 2.4 if kind else 1, 1))
        R = Matrix((X, Y, Z)).transposed().to_4x4()
        parts = K[crop, rr.choice('ab')] if kind else K[{'green': 'mlode', 'ploughed': 'bruzdy'}[crop]]
        place(parts, Matrix.Translation((p + q) / 2) @ R @ s)


def ground(x0, x1, y0, y1, h, m, step):
    b = bmesh.new()
    nx, ny = int((x1 - x0) / step), int((y1 - y0) / step)
    g = [[b.verts.new((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, h(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny))) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            b.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1])).smooth = True
    return mesh(b, m, 'ground')


def turf(rr, spots, h):
    b = bmesh.new()
    for x, y in spots:
        for _ in range(3):
            p = Vector((x + rr.uniform(-0.3, 0.3), y + rr.uniform(-0.3, 0.3), 0))
            p.z = h(p.x, p.y) - 0.03
            a = rr.uniform(0, 6.28)
            s = Vector((math.cos(a), math.sin(a), 0)) * 0.07
            b.faces.new([b.verts.new(v) for v in (p - s, p + s, p + Vector((rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), rr.uniform(0.3, 0.8))))])
    mesh(b, flat('turf', '#4A673A'), 'turf')


def boxes(L, m, bevel=0):
    b = bmesh.new()
    for c, s in L:
        D.rbox(b, c, s)
    return mesh(b, m, 'box')


def city(rr, y, gate, z=0.0, half=170, stand=False):
    """The town wall along x at y (front -Y): plain blocks with merlons, the merchants' gate, towers, roofs behind."""
    st = flat('wall', '#77736C', nz=0.25, hex2='#56534E')
    dark = flat('wall2', '#4F4C48', nz=0.5, hex2='#3B3936')
    B, C = [], []
    for s in (-1, 1):
        a = 13 if gate else 0
        B.append(((s * (a + half) / 2, y + 3, z + 8.5), (half - a, 6, 23)))
        C.append(((s * (a + half) / 2, y + 2.8, z + 0.2), (half - a, 7, 5)))
        x = a + 2
        while x < half:
            B.append(((s * x, y + 0.6, z + 21.4), (2.6, 1.3, 3)))
            x += 4.6
    boxes(B, st), boxes(C, dark)
    tower = D.glb(os.path.join(ART, 'baszty', 'v3_a.glb'))
    for x in (-78, 78, -150, 150):
        for P in tower.values():
            put(P, x, y + 2, 0, 1, z)
    if gate:
        for P in D.glb(os.path.join(ART, 'brama-kupiecka', 'v3.glb')).values():
            put(P, 0, y + 4, 0, 1, z)
        for x, e in ((-6, 500), (6, 500)):
            D.warm(x, y - 13, z + 9, e)
    H = D.houses()
    if gate:
        put(H['city_townhouse_3f'], 3, y + 62, 0, 1.1, z)
        quad(-13, 13, y - 9, y + 70, z + 0.12, flat('street', '#7A756F', nz=1.6, hex2='#5C5752'))
    for i in range(13):
        x = -120 + i * 20 + rr.uniform(-3, 3)
        if abs(x) > 12:
            put(H[rr.choice(('city_townhouse_3f', 'city_townhouse_2f', 'city_townhouse_narrow'))], x, y + 26 + (i % 2) * 14, rr.uniform(-6, 6), 1.1, z + 6 + (i % 3) * 3)


def scene1(ver, rr):
    K = models(ver)
    h = lambda x, y: (1.1 * noise.noise(Vector((x * 0.022, y * 0.022, 1.7))) + 0.25 * noise.noise(Vector((x * 0.09, y * 0.09, 3)))) * min(1, abs(x) / 9 + 0.35)
    g = flat('grass', GRASS[0], nz=0.3, hex2=GRASS[1])
    ground(-220, 220, -60, 180, h, g, 3)
    road = lambda y: 1.6 * math.sin(y * 0.045)
    b = bmesh.new()
    prev = None
    for i in range(210):
        y = -60 + i
        cur = [b.verts.new((road(y) + d + rr.uniform(-0.25, 0.25) * (abs(d) > 3), y, h(road(y) + d, y) + 0.05 + 0.08 * (abs(d) < 1))) for d in (-3.9, -1.9, 0, 1.9, 3.9)]
        if prev:
            for k in range(4):
                b.faces.new((prev[k], prev[k + 1], cur[k + 1], cur[k]))
        prev = cur
    mesh(b, flat('road', '#6A5E4E', nz=0.7, hex2='#4C4337'), 'road')
    for crop, x, y0, y1 in (('wheat', -12.5, -40, 40), ('rye', -12.5, 46, 130), ('barley', -25.5, -40, 60), ('green', -25.5, 66, 130), ('oats', -38.5, -20, 100), ('wheat', -51.5, -10, 110), ('stubble', -64.5, 0, 110), ('rye', -78, 0, 110),
                            ('barley', 12.5, -40, 12), ('stubble', 12.5, 18, 58), ('oats', 12.5, 64, 130), ('rye', 25.5, -40, 60), ('ploughed', 25.5, 66, 130), ('wheat', 38.5, -10, 110), ('hay', 51.5, 0, 110), ('oats', 64.5, 0, 110), ('wheat', 78, 0, 110)):
        strip(K, rr, h, crop, x, (y0 + y1) / 2, 90, y1 - y0)
    turf(rr, [(x, y) for x, y in ((road(y) + s * rr.uniform(3.7, 6.6), y) for y, s in ((rr.uniform(-36, 60), rr.choice((-1, 1))) for _ in range(1500)))], h)
    city(rr, 140, True)
    D.person(road(6) - 1.4, 6, 0.1, h(0, 6))
    D.person(-12.2, 9, 0.9, h(-12.2, 9), '#5A3A30')
    D.peaks(rr)
    S = D.setup(SAMPLES, PCT, (math.radians(58), 0, math.radians(-52)), 0.7)
    D.shoot(S, (road(-17) + 1.3, -17, 6.0 + h(1, -17)), (-1.6, 30, 5.0), 24, f'{DST}/{ver}_1.png')


def scene2(ver, rr):
    """From the wall walk (z 24) over the fields, which fall away and rise again."""
    K = models(ver)
    h = lambda x, y: 5.5 * noise.noise(Vector((x * 0.0075, y * 0.0075, 5.1))) + 0.5 * noise.noise(Vector((x * 0.03, y * 0.03, 3))) + max(0, y - 150) ** 1.5 * 0.006
    ground(-420, 420, -20, 420, h, flat('grass', GRASS[0], nz=0.12, hex2=GRASS[1]), 6)
    seq = ['wheat', 'rye', 'green', 'barley', 'oats', 'stubble', 'wheat', 'ploughed', 'barley', 'rye', 'oats', 'hay', 'wheat', 'green', 'rye', 'barley', 'stubble', 'oats']
    k = 0
    #       centre, direction of the strips, how many, length
    for cx, cy, deg, n, l in ((-52, 66, 82, 7, 70), (34, 60, 4, 5, 78), (112, 72, 78, 6, 80), (-150, 80, 14, 6, 80), (-66, 158, 8, 6, 100), (42, 146, 86, 8, 84), (150, 170, 10, 7, 90), (-160, 180, 84, 7, 80), (-20, 236, 84, 9, 60), (92, 236, 6, 5, 90)):
        a = math.radians(deg + 90)
        for i in range(n):
            q = (i - (n - 1) / 2) * 13
            strip(K, rr, h, seq[k % len(seq)], cx + math.cos(a) * q, cy + math.sin(a) * q, deg, l + rr.uniform(-6, 6))
            k += 1
        k += 1
    T = {n: D.glb(os.path.join(ART, 'drzewa-miejskie', f'v3_{n}.glb'))['drz_' + n] for n in ('dab_a', 'dab_b', 'krzak_a')}
    for x, y in [(-6, 100), (-2, 88), (-101, 60), (-98, 108), (76, 108), (72, 24), (-10, 194), (100, 128), (-118, 130), (6, 262), (190, 118)] + [(rr.uniform(-300, 300), rr.uniform(290, 400)) for _ in range(90)]:
        put(T[rr.choice(('dab_a', 'dab_b'))], x, y, rr.uniform(0, 360), rr.uniform(1, 1.4), h(x, y) - 0.2)
    H = D.houses()
    for x, y, r in ((74, 108, 20), (88, 116, -25), (62, 116, 60), (-108, 122, 30), (-122, 114, -10)):
        put(H['city_cottage_02'], x, y, r, 1, h(x, y) - 0.2)
        D.warm(x, y - 11, h(x, y) + 5, 350)
    st = flat('wall', '#77736C', nz=0.5, hex2='#56534E')
    boxes([((x, 1.2, 25.3), (2.7, 1.5, 3.2)) for x in (-13.8, -9.2, -4.6, 4.6, 9.2, 13.8)] + [((0, 1.2, 23), (40, 1.7, 1.8)), ((0, 1.2, 10), (400, 2, 24))], st)
    D.peaks(rr)
    S = D.setup(SAMPLES, PCT, (math.radians(56), 0, math.radians(-60)), 0.7)
    D.shoot(S, (0.6, -4.5, 29.0), (4, 100, 0), 22, f'{DST}/{ver}_2.png')


def scene3(ver, rr):
    K = models(ver)
    h = lambda x, y: 0.0
    ground(-300, 300, -300, 500, h, flat('grass', GRASS[0], nz=0.3, hex2=GRASS[1]), 20)
    if ver == 'v3':
        quad(12, 34, -7, 7, 0.05, flat('soil', '#6B543D', nz=1.2, hex2='#584532'))
    for (key, x, y, r) in ((('wheat', 'a'), -23, 0, 0), (('wheat', 'b'), -23, 20, 0), ('mlode', 0, 0, 0), ('bruzdy', 23, 0, 0)):
        place(K[key], Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(r), 4, 'Z'))
    for i, (n, r) in enumerate((('mendel', 0), ('mendel', 130), ('bela', 35), ('bela', 100))):
        put(K[n], -8 + 5.0 * i, -11.5, r)
    D.person(-11.8, -11.0, 0.2)
    D.peaks(rr)
    S = D.setup(SAMPLES, PCT, (math.radians(52), 0, math.radians(-38)), 0.7)
    S[0].render.resolution_y = 430
    D.shoot(S, (0, -44, 21), (0, 2.5, 0.2), 25, f'{OUT}/{ver}_3a.png')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    K = models(ver)
    h = lambda x, y: 0.5 * noise.noise(Vector((x * 0.03, y * 0.03, 3)))
    ground(-300, 300, -300, 500, h, flat('grass', GRASS[0], nz=0.3, hex2=GRASS[1]), 6)
    for i, c in enumerate(('oats', 'wheat', 'rye', 'barley', 'wheat', 'oats') if ver == 'v3' else ('oats', 'rye', 'wheat', 'barley', 'rye', 'oats')):
        strip(K, rr, h, c, (i - 2) * 13, 10, 90, 100)
    D.person(1.6, 13, 0.3, h(1, 13))
    D.peaks(rr)
    S = D.setup(SAMPLES, PCT, (math.radians(56), 0, math.radians(-45)), 0.7)
    S[0].render.resolution_y = 370
    D.shoot(S, (-0.6, -3, 4.7 if ver == 'v3' else 5.0), (0.3, 8, 2.9), 20, f'{OUT}/{ver}_3b.png')
    from PIL import Image
    a, b = (Image.open(f'{OUT}/{ver}_3{s}.png').convert('RGB') for s in 'ab')
    c = Image.new('RGB', (a.width, a.height + b.height))
    c.paste(a, (0, 0)), c.paste(b, (0, a.height))
    c.save(f'{DST}/{ver}_3.png')


def close(ver, n):
    K = models(ver)
    ground(-300, 300, -300, 300, lambda x, y: 0, flat('grass', GRASS[0], nz=0.3, hex2=GRASS[1]), 20)
    small = n in ('mendel', 'bela')
    for j, r in enumerate((0, 120, 240)):
        if small:
            put(K[n], (j - 1) * 4, 0, r)
    if not small:
        place(K[('wheat', n[-1])] if 'zboze' in n else K[n], Matrix.Identity(4))
    S = D.setup(SAMPLES, PCT, (math.radians(52), 0, math.radians(-38)), 0.7)
    D.shoot(S, (0, -13, 5) if small else (7, -19, 9), (0, 0, 1.1), 36 if small else 30, f'{OUT}/kit_{ver}_{n}.png')


if __name__ == '__main__':
    ver, shots = sys.argv[1], sys.argv[2].split(',')
    SAMPLES, PCT = D.SAMPLES, D.PCT = [int(sys.argv[i]) if len(sys.argv) > i else x for i, x in ((3, 24), (4, 100))]
    DST = HERE if PCT == 100 else OUT
    os.makedirs(OUT, exist_ok=True)
    for s in shots:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        globals()['scene' + s](ver, random.Random(7)) if s in '123' else close(ver, s)
