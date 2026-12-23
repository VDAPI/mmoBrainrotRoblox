"""Renders of miasto.pola-granice (never exported). python3 scene.py v1 1,2,3,<model>,sil [samples] [percent]
1 field path between hedge and wall; 2 scarecrow in the corn; 3 all models; <model> three turns; sil scarecrow from afar.
Helpers from miasto.drzewa-miejskie; the corn is that of pola-uprawy when its folder is there (else simple tufts)."""
import bpy, bmesh, importlib.util, math, os, random, sys
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path[0] = os.path.join(ART, 'drzewa-miejskie')
import scene as S
OUT = '/tmp/gra'
os.makedirs(OUT, exist_ok=True)
NAMES = ('zywoplot_a', 'zywoplot_b', 'murek_a', 'murek_b', 'strach', 'przelaz', 'furtka')
CORN = next((p for p in (os.path.join(ART, 'pola-uprawy'), '/home/user/wt/pola-uprawy/art/zespol/miasto/pola-uprawy') if os.path.exists(p + '/v1_zboze_a.glb')), None)


def parts(ver):
    return {n: S.glb(os.path.join(HERE, f'{ver}_{n}.glb'))['gra_' + n] for n in NAMES}


def hill(x, y):
    return 0.5 * math.sin(x * 0.055 + 0.8) + 0.7 * math.sin(y * 0.045 + 0.5) + 0.25 * math.sin(x * 0.11 - y * 0.07)


def ground(f, m, size=260, step=4, mask=None, dz=0.0):
    b = bmesh.new()
    n = int(size * 2 / step)
    vs = {}
    P = lambda i, j: vs.setdefault((i, j), b.verts.new((-size + i * step, -size + j * step, f(-size + i * step, -size + j * step) + dz)))
    for i in range(n):
        for j in range(n):
            b.faces.new([P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)])
    S.mesh(b, m, 'g')


def run(ps, a, b, f, seq, w=1.0):
    """modules along a line a -> b that follow the ground: pitch and stretch as the game does"""
    L = math.dist(a, b)
    n = max(1, math.ceil(L / 24))
    for k in range(n):
        p = [Vector((a[0] + (b[0] - a[0]) * t / n, a[1] + (b[1] - a[1]) * t / n, 0)) for t in (k, k + 1)]
        for q in p:
            q.z = f(q.x, q.y)
        d = p[1] - p[0]
        X = d.normalized()
        Y = Vector((0, 0, 1)).cross(X).normalized()
        R = Matrix((X, Y, X.cross(Y))).transposed().to_4x4()
        A = Matrix.Translation((p[0] + p[1]) / 2) @ R @ Matrix.Diagonal((d.length / 24, w, 1, 1))
        for me, m in ps[seq[k % len(seq)]]:
            o = bpy.data.objects.new('i', me)
            o.matrix_world = A @ m
            bpy.context.scene.collection.objects.link(o)


def corn(rects, f, colors=('#C49C48', '#DDB860')):
    """corn over (x0, x1, y0, y1) with strips along y"""
    if not CORN:
        return
    M = [[p for q in S.glb(f'{CORN}/v1_zboze_{v}.glb').values() for p in q] for v in 'ab']
    for ps in M:
        for me, _ in ps:
            nm = me.name.lower()
            c = colors[1] if any(k in nm for k in ('klos', 'top')) else colors[0]
            me.materials[0] = S.flat('corn', c)
    i = 0
    for x0, x1, y0, y1 in rects:
        x = x0 + 5.75
        while x < x1:
            y = y0 + 10
            while y < y1:
                z0, z1 = f(x, y - 10), f(x, y + 10)
                A = Matrix.Translation((x, y, (z0 + z1) / 2)) @ Matrix.Rotation(math.atan2(z1 - z0, 20), 4, 'X') @ Matrix.Rotation(math.pi / 2, 4, 'Z')
                for me, m in M[i % 2]:
                    o = bpy.data.objects.new('c', me)
                    o.matrix_world = A @ m
                    bpy.context.scene.collection.objects.link(o)
                y += 20
                i += 1
            x += 11.5


def town(y, f):
    """the wall and gate of the town far off: plain blocks, warm windows"""
    st, dk, rf, ne = S.flat('ts', '#77746E', nz=0.3, hex2='#5C5A56'), S.flat('td', '#22201F'), S.flat('tr', '#343B47'), S.flat('tn', '#FFB35C', emit='#FFB35C', es=1.7)
    b = bmesh.new()
    S.rbox(b, (0, y, 8), (420, 5, 26))
    for k in range(-52, 52):
        S.rbox(b, (k * 4, y - 1.5, 22), (2.2, 1.4, 2.4))
    for x in (-150, -84, 62, 130):
        S.rbox(b, (x, y - 3, 13), (16, 14, 36))
    for x in (-13, 13):
        S.rbox(b, (x, y - 4, 15), (13, 15, 44))
    S.rbox(b, (0, y - 1, 16), (16, 8, 30))
    S.mesh(b, st, 'w')
    b = bmesh.new()
    S.rbox(b, (0, y - 5.2, 5), (9, 1, 14))
    S.mesh(b, dk, 'gate')
    for x, z, r in ((-150, 31, 12), (-84, 31, 12), (62, 31, 12), (130, 31, 12), (-13, 37, 10.5), (13, 37, 10.5)):
        b = bmesh.new()
        bmesh.ops.create_cone(b, cap_ends=False, segments=4, radius1=r, radius2=0, depth=16)
        S.mesh(b, rf, 'roof', (x, y - 3.5, z + 8), math.pi / 4)
    b = bmesh.new()
    for x, z in ((-15, 24), (-11, 24), (11, 24), (15, 24), (-13, 31), (13, 31), (0, 22), (-84, 22), (62, 24), (-150, 20), (130, 21)):
        S.rbox(b, (x, y - 11.6 if abs(x) > 5 else y - 5.3, z), (1.4, 0.4, 2.6))
    for x in (-60, -44, -30, 33, 48, 88, 104, -112):
        S.rbox(b, (x, y + 8, 27 + (x % 5)), (1.5, 0.5, 2.2))
    S.mesh(b, ne, 'win')
    b = bmesh.new()
    for x in (-60, -44, -30, 33, 48, 88, 104, -112):
        S.rbox(b, (x, y + 14, 24), (13, 11, 14))
    S.mesh(b, S.flat('tyn', '#A79F8E'), 'h')
    for x in (-60, -44, -30, 33, 48, 88, 104, -112):
        b = bmesh.new()
        bmesh.ops.create_cone(b, cap_ends=False, segments=4, radius1=11, radius2=0, depth=13)
        S.mesh(b, S.flat('rr', '#6A3B31'), 'hr', (x, y + 14, 37), math.pi / 4)


def tufts(rr, rects, n, f):
    b = bmesh.new()
    for _ in range(n):
        x0, x1, y0, y1 = rr.choice(rects)
        x, y = rr.uniform(x0, x1), rr.uniform(y0, y1)
        for k in range(4):
            a, h = rr.uniform(0, 6.28), rr.uniform(0.35, 0.95)
            p = Vector((x + rr.uniform(-0.25, 0.25), y + rr.uniform(-0.25, 0.25), f(x, y) - 0.05))
            s = Vector((math.cos(a), math.sin(a), 0)) * 0.09
            b.faces.new([b.verts.new(v) for v in (p - s, p + s, p + Vector((rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25), h)))])
    S.mesh(b, S.flat('tuft', '#54703E'), 'tufts')


def path(f, x0, x1, y0, y1):
    for a, b, c, dz in ((x0, x1, '#6B5A45', 0.05), (x0 + 1.0, x0 + 2.1, '#574836', 0.075), (x1 - 2.1, x1 - 1.0, '#574836', 0.075)):
        bm = bmesh.new()
        ys = [y0 + k * 2 for k in range(int((y1 - y0) / 2) + 1)]
        L = [[bm.verts.new((x + 0.35 * math.sin(y * 0.23 + x), y, max(f(x, y), f((x0 + x1) / 2, y)) + dz)) for x in (a, (a + b) / 2, b)] for y in ys]
        for p, q in zip(L, L[1:]):
            for i in range(2):
                bm.faces.new((p[i], p[i + 1], q[i + 1], q[i]))
        S.mesh(bm, S.flat('path', c, nz=1.2, hex2='#4C3F31'), 'path')


def at(ps, x, y, yaw, f, s=1.0):
    S.put(ps, x, y, yaw, s, f(x, y))


def scene1(ver, rr):
    T = parts(ver)
    ground(hill, S.grass())
    path(hill, -3.6, 3.6, -40, 140)
    run(T, (-7.2, -46), (-7.2, 26), hill, ('zywoplot_a', 'zywoplot_b'))
    at(T['furtka'], -7.2, 29.6, 90, hill)
    run(T, (-7.2, 33), (-7.2, 130), hill, ('zywoplot_b', 'zywoplot_a'))
    run(T, (6.9, -46), (6.9, 122), hill, ('murek_b', 'murek_a'))
    at(T['przelaz'], 6.9, 2.5, 90, hill)
    at(T['strach'], 17, 21, -28, hill)
    corn([(10, 45, -40, 100)], hill)
    corn([(-46, -10.5, -40, 100)], hill, ('#AE9560', '#C9B07A'))
    tufts(rr, [(-5.6, -3.9, -30, 90), (3.9, 5.6, -30, 90), (8.2, 9.8, -30, 60)], 1500, hill)
    S.person(1.2, 24, 3.0, hill(1.2, 24))
    town(175, hill)
    S.peaks(rr)
    K = S.setup(SAMPLES, PCT, (math.radians(56), 0, math.radians(-42)), 0.66)
    S.shoot(K, (-0.8, -15, 5.3 + hill(0, -15)), (1.5, 30, 2.6), 21, f'{DST}/{ver}_1.png')


def scene2(ver, rr):
    T = parts(ver)
    ground(hill, S.flat('soil', '#7A6A44', nz=0.6, hex2='#5A4B33'))
    corn([(-46, -3.4, -10, 90), (3.4, 40, -10, 90), (-3.4, 3.4, 8, 88)], hill)
    at(T['strach'], 0, 0, -14 if ver != 'v2' else -30, hill)
    run(T, (-60, 50), (60, 50), hill, ('zywoplot_a', 'zywoplot_b'))
    rr2 = random.Random(3)
    b = bmesh.new()
    for _ in range(420):       # corn round its foot
        x, y = rr2.uniform(-4, 4), rr2.uniform(-6, 8)
        if x * x + y * y < 3.2 or (abs(x) < 2.4 and y < 0):
            continue
        a, h = rr2.uniform(0, 3.14), rr2.uniform(1.4, 2.3)
        p, s = Vector((x, y, hill(x, y) - 0.1)), Vector((math.cos(a), math.sin(a), 0)) * 0.09
        b.faces.new([b.verts.new(v) for v in (p - s, p + s, p + Vector((rr2.uniform(-0.3, 0.3), rr2.uniform(-0.3, 0.3), h)))])
    S.mesh(b, S.flat('stalk', '#CDA552'), 'stalks')
    town(170, hill)
    S.peaks(rr)
    K = S.setup(SAMPLES, PCT, (math.radians(62), 0, math.radians(-38)), 0.6)
    S.shoot(K, (-3.4, -11.5, 4.6 + hill(0, -11)), (0.3, 0, 3.7 + hill(0, 0)), 30, f'{DST}/{ver}_2.png')


def scene3(ver, rr):
    T = parts(ver)
    fl = lambda x, y: 0.0
    ground(fl, S.grass(), 600, 40)
    run(T, (-26, 16), (22, 16), fl, ('zywoplot_a', 'zywoplot_b'))
    run(T, (-26, 5.5), (22, 5.5), fl, ('murek_a', 'murek_b'))
    at(T['strach'], -21, -5, 15, fl)
    at(T['strach'], -14, -5, 190, fl)
    at(T['furtka'], -4.5, -5, 12, fl)
    run(T, (5, -4), (29, -4), fl, ('murek_b',))
    at(T['przelaz'], 11.5, -4, -8, fl)
    S.person(3.2, -6, 0.3)
    S.peaks(rr)
    K = S.setup(SAMPLES, PCT, (math.radians(50), 0, math.radians(-36)), 0.66)
    S.shoot(K, (-1.5, -32, 11.5), (-1.8, 3, 1.6), 23.5, f'{DST}/{ver}_3.png')


def scene3near(ver, rr):
    """v3: camera at half the distance; the scarecrow's back and the stile from the road"""
    T = parts(ver)
    fl = lambda x, y: 0.0
    ground(fl, S.grass(), 600, 40)
    run(T, (-26, 6), (22, 6), fl, ('zywoplot_a', 'zywoplot_b'))
    run(T, (4.4, 0), (28.4, 0), fl, ('murek_b',))
    at(T['przelaz'], 8.7, 0, -6, fl)
    at(T['strach'], -9.6, -2.2, 14, fl)
    at(T['strach'], -5.3, -3.0, 176, fl)
    at(T['furtka'], -0.4, 0.4, 8, fl)
    S.person(3.9, -1.2, 0.3)
    S.peaks(rr)
    K = S.setup(SAMPLES, PCT, (math.radians(50), 0, math.radians(-36)), 0.66)
    S.shoot(K, (-0.7, -17.5, 6.0), (-0.7, 1, 2.3), 23.5, f'{DST}/{ver}_3.png')


def scenesil(ver, rr):
    """readability from afar: 5 turns of the scarecrow 45 studs away against the evening sky"""
    T = parts(ver)
    fl = lambda x, y: 0.0
    ground(fl, S.grass(), 600, 40)
    for i, a in enumerate((0, 50, 110, 180, 270)):
        at(T['strach'], -14 + 7 * i, 0, a, fl)
    K = S.setup(SAMPLES, PCT, (math.radians(55), 0, math.radians(-38)), 0.6)
    S.shoot(K, (0, -45, 3.0), (0, 0, 3.2), 40, f'{OUT}/{ver}_sil.png')


def close(ver, n):
    T = parts(ver)
    fl = lambda x, y: 0.0
    ground(fl, S.grass(), 600, 40)
    long = n[:3] in ('zyw', 'mur')
    for j, a in enumerate((0, 180) if long else (15, 140, 260)):
        at(T[n], 0 if long else -7 + 7 * j, -9 * (j - 0.5) if long else 0, a, fl)
    K = S.setup(SAMPLES, PCT, (math.radians(52), 0, math.radians(-38)), 0.66)
    S.shoot(K, (-6, -26, 9) if long else (0, -20, 6), (0, 0, 1) if long else (0, 0, 2.8), 28 if long else 30, f'{OUT}/{ver}_{n}.png')


if __name__ == '__main__':
    ver, shots = sys.argv[1], sys.argv[2].split(',')
    S.SAMPLES = SAMPLES = int(sys.argv[3]) if len(sys.argv) > 3 else 28
    S.PCT = PCT = int(sys.argv[4]) if len(sys.argv) > 4 else 100
    DST = HERE if PCT == 100 else OUT
    for s in shots:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        if s in ('1', '2', '3', 'sil'):
            globals()['scene3near' if s == '3' and ver == 'v3' else 'scene' + s](ver, random.Random(7))
        else:
            close(ver, s)
