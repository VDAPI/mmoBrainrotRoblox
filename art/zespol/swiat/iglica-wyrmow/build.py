# Iglica Wyrmów (Lodowe Szczyty) – punkt orientacyjny krainy, lvl 70–100.
# Proceduralnie i powtarzalnie: /tmp/bpyenv/bin/python build.py [--no-render] [--ver v01]
# 1 jednostka = 1 stud. Blender Z w górę, GLB eksportowany Y w górę. Środek podstawy w (0,0,0),
# półka bazowa na wysokości 40, cokół sięga do -40 (do wkopania w teren).
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = sys.argv[1:]
VER = ARGS[ARGS.index('--ver') + 1] if '--ver' in ARGS else 'v01'
RENDER = '--no-render' not in ARGS
CAMS = [int(c) for c in ARGS[ARGS.index('--cams') + 1].split(',')] if '--cams' in ARGS else [1, 2, 3]
PCT = int(ARGS[ARGS.index('--pct') + 1]) if '--pct' in ARGS else 100
SAMPLES = 28
R = random.Random(70100)
TAU = math.tau

# ---------------------------------------------------------------- akumulatory geometrii (po materiale)
class Acc:
    def __init__(self):
        self.parts = {}            # mat -> [verts, faces]

    def add(self, verts, faces, mat):
        """mat: str albo funkcja(face_idx, normal, center) -> str"""
        for fi, f in enumerate(faces):
            pts = [verts[i] for i in f]
            n = newell(pts)
            c = sum(pts, Vector()) / len(pts)
            m = mat(fi, n, c) if callable(mat) else mat
            vs, fs = self.parts.setdefault(m, [[], []])
            base = len(vs)
            vs.extend(pts)
            fs.append(list(range(base, base + len(pts))))

MODEL = Acc()   # eksportowane
TLO = Acc()     # tło do renderów (nie idzie do GLB)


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


def polar(r, a, z):
    return Vector((r * math.cos(a), r * math.sin(a), z))


# ---------------------------------------------------------------- wymiary iglicy
Z0, ZT = 40.0, 300.0      # półka bazowa, wierzchołek skały (lód sięga wyżej)
LOBES = 5
NR = 30


def twist(z):
    t = max(0.0, (z - Z0) / (ZT - Z0))
    return 1.55 * math.pi * t + 0.35 * math.pi * t * t


def spire_r(z):
    t = min(1.0, max(0.0, (z - Z0) / (ZT - Z0)))
    base = 37.0 * (1 - t) ** 0.95
    bulge = 1 + 0.09 * math.sin(t * math.pi * 3.0 + 0.4)
    return base * bulge + 1.2 * (1 - t)


def lobe(a, z):
    return 1 + 0.30 * math.cos(LOBES * (a - twist(z)))


def surf_r(a, z):
    n = noise.noise(Vector((math.cos(a) * 1.7, math.sin(a) * 1.7, z / 26.0)))
    return spire_r(z) * (lobe(a, z) + 0.10 * n)


def is_band(z):
    return noise.noise(Vector((0.3, 0.7, z / 22.0))) > 0.18


def rock_mat(snow_t=0.55, band=True):
    def f(fi, n, c):
        if n.z > snow_t:
            return 'snieg'
        if band and is_band(c.z):
            return 'skala_jasna'
        return 'skala'
    return f


# ---------------------------------------------------------------- cokół + iglica (jeden loft od dołu do szpicu)
def build_spire():
    rings = []
    # cokół: (z, promień) od dołu; stopień na z=20 tworzy niższy taras
    plinth = [(-40, 112), (-12, 104), (8, 97), (20, 92), (23, 80), (35, 77), (40, 74)]
    for k, (z, rr) in enumerate(plinth):
        ring = []
        for i in range(NR):
            a = TAU * i / NR
            lo = noise.noise(Vector((math.cos(a) * 1.1, math.sin(a) * 1.1, 2.0)))       # duże płaty skały
            hi = noise.noise(Vector((math.cos(a) * 3.1, math.sin(a) * 3.1, z / 25 + 5)))
            if z == 40:
                rr2, dz = rr + lo * 6 + hi * 2, 0.0
            elif z == 20:   # niższy taras: wysokość pływa, czasem znika
                rr2, dz = rr + lo * 12 + hi * 3, lo * 7
            elif z == 23:
                rr2, dz = rr + lo * 5 + hi * 2, lo * 7 + 2
            else:
                rr2, dz = rr + lo * 14 + hi * 7, hi * 5
            ring.append(polar(rr2, a, z + dz))
        rings.append(ring)
    zs = []
    z = Z0
    while z < ZT - 4:
        zs.append(z)
        z += 5.0 if z < 230 else 4.0
    for z in zs:
        rings.append([polar(surf_r(TAU * i / NR, z), TAU * i / NR, z) for i in range(NR)])
    verts, faces = loft(rings)
    tip = len(verts)
    verts.append(Vector((0.6, -0.4, ZT)))
    base = (len(rings) - 1) * NR
    for i in range(NR):
        faces.append([base + i, base + (i + 1) % NR, tip])
    MODEL.add(verts, faces, rock_mat())


def build_veins():
    """Świecące żyły lodu w bruzdach między płatami – skręcają razem z iglicą."""
    for k in range(LOBES):
        path, radii = [], []
        z = 46.0
        while z <= 262:
            a = twist(z) + (2 * k + 1) * math.pi / LOBES
            r = surf_r(a, z)
            path.append(polar(r + 0.4, a, z))
            t = (z - 46) / (262 - 46)
            radii.append((0.6 + 2.0 * spire_r(z) / 37.0) * math.sin(math.pi * min(1, t * 1.15)) ** 0.5 + 0.05)
            z += 6.0
        v, f = tube(path, radii, sides=4, flat=(0.8, 1.0), tip=False, roll=math.pi / 4)
        MODEL.add(v, f, 'lod_blask')


def build_crown():
    """Korona z lodowych kłów nad skalnym szpicem – świeci, widać ją z przełęczy."""
    shards = [  # (kąt, wys. podstawy, długość, promień, pochylenie)
        (0.0, 262, 74, 7.0, 0.05), (0.9, 252, 46, 5.5, 0.38), (2.2, 248, 40, 5.0, 0.45),
        (3.4, 256, 52, 5.5, 0.30), (4.5, 246, 36, 4.6, 0.50), (5.5, 258, 44, 5.0, 0.34),
        (1.6, 270, 30, 3.6, 0.55), (4.0, 272, 28, 3.4, 0.6),
    ]
    for a, zb, L, rad, tilt in shards:
        r0 = spire_r(zb) * 0.55
        b = polar(r0, a, zb)
        d = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)))
        path = [b - d * 8, b, b + d * L * 0.55, b + d * L]
        v, f = tube(path, [rad * 0.9, rad, rad * 0.62], sides=5, tip=True, roll=a)
        MODEL.add(v, f, 'lod_blask')


def build_ribs():
    """Wielkie żebra-sople wyrastające z iglicy jak żebra smoka."""
    tiers = [(118, 6, 46, 58, 5.2, 0.3), (196, 5, 34, 46, 4.0, 1.0)]
    for z0, cnt, L, rise, rad, off in tiers:
        for i in range(cnt):
            a0 = off + TAU * i / cnt + R.uniform(-0.12, 0.12)
            r0 = spire_r(z0) * 0.8
            path, radii = [], []
            steps = 12
            for s in range(steps + 1):
                u = s / steps
                a = a0 + 0.28 * u
                rr = r0 + L * u
                zz = z0 - 7 * math.sin(math.pi * u * 0.8) + rise * u ** 2.2
                path.append(polar(rr, a, zz))
                radii.append(rad * (1 - u) ** 0.75 + 0.15)
            v, f = tube(path, radii[:-1] + [0], sides=6, tip=True)
            MODEL.add(v, f, 'lod')
            # sople pod żebrem
            for s in (3, 5, 7):
                p = path[s] - Vector((0, 0, radii[s] * 0.8))
                icicle(p, R.uniform(5, 11) * (1 - s / 14), radii[s] * 0.45)


def icicle(top, length, rad, acc=None, sides=5):
    path = [top + Vector((0, 0, 0.6)), top - Vector((0, 0, length * 0.35)), top - Vector((0, 0, length))]
    v, f = tube(path, [rad, rad * 0.7], sides=sides, tip=True, roll=R.uniform(0, 1))
    (acc or MODEL).add(v, f, 'lod')


# ---------------------------------------------------------------- spiralna ścieżka
PATH_A0 = math.radians(-100)
PATH_TURNS = 2.4 * math.pi
PATH_Z1 = 150.0


def path_at(u):
    z = Z0 + (PATH_Z1 - Z0) * u
    a = PATH_A0 + PATH_TURNS * u
    r = spire_r(z)
    return z, a, r * 0.66, r * 1.30 + 13.0


def build_path():
    N = 96
    rings = []
    for j in range(N + 1):
        u = j / N
        z, a, ri, ro = path_at(u)
        lift = 0.25 if j > 0 else 0.0
        mid = ri + (ro - ri) * 0.38
        under = 11 if j > 2 else 3 + j * 2.5
        rings.append([polar(ri, a, z + lift), polar(ro, a, z + lift + 0.3),
                      polar(ro - 0.6, a, z - 3.2), polar(mid, a, z - under)])
    verts, faces = loft(rings)
    # zamknięcie końców
    n = 4
    faces.append([0, 1, 2, 3])
    faces.append([N * n + 0, N * n + 1, N * n + 2, N * n + 3])
    # orientacja zamknięć: ścieżka idzie CCW, początek patrzy „do tyłu”
    t0 = (rings[1][0] - rings[0][0]).normalized()
    t1 = (rings[-1][0] - rings[-2][0]).normalized()
    for idx, want in ((-2, -t0), (-1, t1)):
        pts = [verts[i] for i in faces[idx]]
        if newell(pts).dot(want) < 0:
            faces[idx] = list(reversed(faces[idx]))

    def m(fi, nrm, c):
        if nrm.z > 0.6:
            return 'snieg'
        return 'skala_jasna' if fi % 4 == 1 else 'skala'
    MODEL.add(verts, faces, m)

    # krawężnik z kamieni, sople pod krawędzią, latarnie-żagwie
    for j in range(2, N, 3):
        u = j / N
        z, a, ri, ro = path_at(u)
        if j % 18 == 8:
            brazier(polar(ro - 2.4, a, z + 0.3), a)
            continue
        h = R.uniform(1.8, 3.0)
        v, f = box(polar(ro - 1.0, a, z + h / 2), (2.0, R.uniform(2.2, 3.6), h), rot_z=a + R.uniform(-0.2, 0.2),
                   tilt=(R.uniform(-0.12, 0.12), R.uniform(-0.12, 0.12)), taper=0.8)
        MODEL.add(v, f, rock_mat(0.7, band=False))
        if j % 2 == 0:
            icicle(polar(ro - 0.8, a + 0.02, z - 3.0), R.uniform(3, 8), R.uniform(0.6, 1.0))


def brazier(pos, a, big=1.0):
    """Kamienny słup z żelazną misą i ciepłym ogniem (kierunek C: ciepłe światła na chłodnej scenie)."""
    s = big
    v, f = box(pos + Vector((0, 0, 2.6 * s)), (2.4 * s, 2.4 * s, 5.2 * s), rot_z=a, taper=0.82)
    MODEL.add(v, f, 'skala_jasna')
    bowl = ellipsoid(pos + Vector((0, 0, 5.6 * s)), (1.9 * s, 1.9 * s, 0.9 * s), nu=8, nv=4)
    MODEL.add(*bowl, 'zelazo')
    fl = [pos + Vector((0, 0, 5.8 * s)), pos + Vector((0, 0, 7.0 * s)), pos + Vector((0.2, 0.1, 9.2 * s))]
    v, f = tube(fl, [1.4 * s, 0.9 * s], sides=5, tip=True, roll=a)
    MODEL.add(v, f, 'ogien')


# ---------------------------------------------------------------- gniazda
def scale_plate(center, normal_dir, up_dir, size):
    """Wielka łuska wyrma: zaokrąglona tarcza z grzbietem."""
    n = normal_dir.normalized()
    u = up_dir - n * up_dir.dot(n)
    u.normalize()
    w = u.cross(n)
    outline = [(0, -2.4), (1.6, -1.3), (2.0, 0.5), (1.2, 2.2), (0, 2.9), (-1.2, 2.2), (-2.0, 0.5), (-1.6, -1.3)]
    vs = [center + (x * w + y * u) * size for x, y in outline]
    top = center + n * 0.7 * size + u * 0.3 * size
    bot = center - n * 0.25 * size
    vs += [top, bot]
    t, b = len(vs) - 2, len(vs) - 1
    faces = []
    for i in range(8):
        faces.append([i, (i + 1) % 8, t])
        faces.append([(i + 1) % 8, i, b])
    c = center + n * 0.2 * size
    return vs, orient_out(vs, faces, c)


def build_nest(z, a, size, eggs=3, lamp=False):
    r = spire_r(z)
    rin, rout = r * 0.5, r * 1.3 + size * 1.9
    c = (rin + rout) / 2
    ha, hb = (rout - rin) / 2, size * 0.95
    rad = Vector((math.cos(a), math.sin(a), 0))
    tan = Vector((-math.sin(a), math.cos(a), 0))
    K = 14

    def ring(zz, k, shift=0.0, jitter=1.0):
        out = []
        for i in range(K):
            t = TAU * i / K
            nn = noise.noise(Vector((math.cos(t) * 2, math.sin(t) * 2, zz / 9 + a)))
            rr = k * (1 + 0.09 * nn * jitter)
            p = rad * (c + shift + math.cos(t) * ha * rr) + tan * (math.sin(t) * hb * rr)
            out.append(Vector((p.x, p.y, zz + nn * 0.6 * jitter)))
        return out
    rings = [ring(z - 22, 0.18, ha * 0.35, 2), ring(z - 12, 0.62, ha * 0.15, 2), ring(z - 3.5, 0.98, 0, 1.4),
             ring(z, 1.0, 0, 1.0)]
    verts, faces = loft(rings)
    top_c = len(verts)
    verts.append(rad * c + Vector((0, 0, z)))
    bot_c = len(verts)
    verts.append(rad * (c + ha * 0.4) + Vector((0, 0, z - 28)))
    base = 3 * K
    for i in range(K):
        faces.append([base + i, base + (i + 1) % K, top_c])
        faces.append([(i + 1) % K, i, bot_c])
    MODEL.add(verts, faces, rock_mat(0.55, band=False))
    # sople pod półką
    for i in range(0, K, 2):
        t = TAU * i / K
        if math.cos(t) < -0.2:
            continue
        p = rad * (c + math.cos(t) * ha * 0.9) + tan * (math.sin(t) * hb * 0.9)
        icicle(Vector((p.x, p.y, z - 4)), R.uniform(6, 14), R.uniform(1.0, 1.8))
    # gniazdo: krąg łusek + jaja
    nc = rad * (c + ha * 0.32) + Vector((0, 0, z))
    nring = 16
    for i in range(nring):
        t = TAU * i / nring + R.uniform(-0.08, 0.08)
        d = Vector((math.cos(t), math.sin(t), 0))
        p = nc + d * size * 0.38 + Vector((0, 0, 1.8))
        n = (-d * R.uniform(0.6, 0.95) + Vector((0, 0, 0.6))).normalized()   # łuska patrzy do środka: misa
        v, f = scale_plate(p, n, Vector((0, 0, 1)) + d * 0.5 + Vector((-d.y, d.x, 0)) * R.uniform(-.4, .4),
                           size * 0.095 * R.uniform(0.85, 1.2))
        MODEL.add(v, f, 'luska')
    # drugi, niższy krąg łusek do środka
    for i in range(9):
        t = TAU * (i + 0.5) / 9
        d = Vector((math.cos(t), math.sin(t), 0))
        p = nc + d * size * 0.30 + Vector((0, 0, 0.4))
        n = (-d * 0.3 + Vector((0, 0, 0.95))).normalized()
        v, f = scale_plate(p, n, d, size * 0.09)
        MODEL.add(v, f, 'luska')
    for e in range(eggs):
        t = TAU * e / max(1, eggs) + a
        p = nc + Vector((math.cos(t), math.sin(t), 0)) * (size * 0.13 if eggs > 1 else 0) + Vector((0, 0, 3.4))
        v, f = ellipsoid(p, (2.8, 2.8, 4.0), nu=10, nv=7)
        MODEL.add(v, f, 'jajo')
    # luźne łuski obok gniazda
    for i in range(4):
        t = R.uniform(0, TAU)
        p = nc + Vector((math.cos(t), math.sin(t), 0)) * size * R.uniform(0.62, 0.8) + Vector((0, 0, 0.35))
        v, f = scale_plate(p, Vector((R.uniform(-.2, .2), R.uniform(-.2, .2), 1)), Vector((math.cos(t), math.sin(t), 0)),
                           size * 0.065)
        MODEL.add(v, f, 'luska')
    if lamp:   # półka przy końcu ścieżki: żagiew i kamień z sigilem dla gracza
        brazier(rad * (c + ha * 0.62) + tan * (hb * 0.62) + Vector((0, 0, z)), a, big=1.1)
        brazier(rad * (c + ha * 0.62) - tan * (hb * 0.62) + Vector((0, 0, z)), a, big=1.1)
        mp = rad * (c + ha * 0.86) - tan * (hb * 0.3) + Vector((0, 0, z))
        monolith(Vector((mp.x, mp.y, z)), a, h=13)
    return nc


# ---------------------------------------------------------------- sigile (wymyślone, smocze „oko wyrma”)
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


def sigil(center, normal, up, scale, width=0.16, depth=0.35):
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
            MODEL.add(vs, orient_out(vs, faces, mid + n * depth * scale * 0.4), 'lod_blask')


def monolith(pos, a, h=19.0):
    """Stojący kamień z sigilem, twarzą na zewnątrz."""
    rad = Vector((math.cos(a), math.sin(a), 0))
    tan = Vector((-math.sin(a), math.cos(a), 0))
    W, D = 7.5, 3.4
    vs = []
    for z, k in ((0, 1.0), (h * 0.82, 0.92), (h, 0.0)):
        for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            kk = max(k, 0.25) if z == h else k
            px = pos + tan * x * W / 2 * kk + rad * y * D / 2 * (k if z < h else 0.6)
            vs.append(Vector((px.x, px.y, pos.z + z - 2)))
    faces = [[0, 3, 2, 1]]
    for j in range(2):
        for i in range(4):
            a0, b0 = j * 4 + i, j * 4 + (i + 1) % 4
            faces.append([a0, b0, b0 + 4, a0 + 4])
    faces.append([8, 9, 10, 11])
    MODEL.add(vs, orient_out(vs, faces, pos + Vector((0, 0, h * 0.4))), rock_mat(0.75, band=False))
    sigil(pos + rad * (D / 2 + 0.02) + Vector((0, 0, h * 0.5 - 1)), rad, Vector((0, 0, 1)), 2.3)


def build_base_props():
    # dwa monolity bramy na początku ścieżki + żagwie
    z, a, ri, ro = path_at(0.0)
    for da in (-0.21, 0.2):
        aa = a + da
        monolith(polar(ro + 2.5, aa, Z0), aa)
    brazier(polar(ro + 6, a - 0.12, Z0), a, big=1.3)
    brazier(polar(ro + 6, a + 0.11, Z0), a, big=1.3)
    # krąg monolitów na półce bazowej
    for aa in (0.55, 1.65, 2.75, 3.85):
        monolith(polar(66, aa, Z0), aa, h=R.uniform(15, 21))
    # wielki sigil na tarczy wykutej w iglicy (od strony przełęczy)
    za, aa = 82.0, math.radians(-82)
    rr = spire_r(za) * 1.12
    rad = Vector((math.cos(aa), math.sin(aa), 0))
    tan = Vector((-math.sin(aa), math.cos(aa), 0))
    c = polar(rr, aa, za)
    vs = []
    for dz, k in ((-20, 0.75), (-12, 1.0), (12, 1.0), (22, 0.55)):
        for x, d in ((-1, -9), (1, -9), (1, 2.2), (-1, 2.2)):
            p = c + tan * x * 13 * k + rad * d
            vs.append(Vector((p.x, p.y, za + dz)))
    faces = [[0, 3, 2, 1], [12, 13, 14, 15]]
    for j in range(3):
        for i in range(4):
            a0, b0 = j * 4 + i, j * 4 + (i + 1) % 4
            faces.append([a0, b0, b0 + 4, a0 + 4])
    MODEL.add(vs, orient_out(vs, faces, c - rad * 3), rock_mat(0.6, band=False))
    sigil(c + rad * 2.25 + Vector((0, 0, 0.5)), rad, Vector((0, 0, 1)), 8.5, width=0.13, depth=0.25)
    # kryształy lodu i łuski na półce bazowej
    for i in range(7):
        aa = R.uniform(0, TAU)
        if abs(((aa - PATH_A0 + math.pi) % TAU) - math.pi) < 0.5:
            continue
        p = polar(R.uniform(58, 70), aa, Z0 - 1)
        for k in range(3):
            d = Vector((R.uniform(-.5, .5), R.uniform(-.5, .5), 1)).normalized()
            L = R.uniform(6, 14)
            v, f = tube([p - d * 2, p, p + d * L * 0.6, p + d * L], [R.uniform(1.2, 2.2)] * 3, sides=5)
            MODEL.add(v, f, 'lod')
    for i in range(16):   # głazy u stóp cokołu – łamią okrągły zarys
        aa = TAU * i / 16 + R.uniform(-0.15, 0.15)
        rr = R.uniform(92, 108)
        sz = R.uniform(10, 20)
        v, f = box(polar(rr, aa, R.uniform(-6, 8)), (sz, sz * R.uniform(0.7, 1.2), sz * R.uniform(0.8, 1.6)),
                   rot_z=R.uniform(0, TAU), tilt=(R.uniform(-.3, .3), R.uniform(-.3, .3)), taper=R.uniform(0.5, 0.8))
        MODEL.add(v, f, rock_mat(0.6, band=False))
    for i in range(10):
        aa = R.uniform(0, TAU)
        p = polar(R.uniform(52, 72), aa, Z0 + 0.3)
        v, f = scale_plate(p, Vector((R.uniform(-.3, .3), R.uniform(-.3, .3), 1)), Vector((math.cos(aa), math.sin(aa), 0)),
                           R.uniform(0.9, 1.3))
        MODEL.add(v, f, 'luska')


# ---------------------------------------------------------------- materiały
def lin(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


MATDEF = {  # nazwa: (kolor, chropowatość, emisja, siła, metal)
    'skala': ('#434954', 0.9, None, 0, 0),
    'skala_jasna': ('#5E6672', 0.88, None, 0, 0),
    'snieg': ('#DCE5F0', 0.7, None, 0, 0),
    'lod': ('#A9DDF0', 0.18, '#6CC8F2', 0.7, 0),
    'lod_blask': ('#8FE3FF', 0.12, '#56C8FF', 5.0, 0),
    'luska': ('#3D7390', 0.32, None, 0, 0.35),
    'jajo': ('#CCD8E2', 0.45, '#9FD8F5', 0.25, 0),
    'ogien': ('#FFB35C', 0.5, '#FF9C3A', 16.0, 0),
    'zelazo': ('#2A292B', 0.55, None, 0, 0.7),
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
    col, rough, em, es, metal = MATDEF[name]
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
    m.diffuse_color = (*lin(col), 1)
    return m


def realize(acc, coll, prefix, smooth=('jajo',)):
    objs = []
    for mname, (vs, fs) in sorted(acc.parts.items()):
        me = bpy.data.meshes.new(prefix + mname)
        me.from_pydata([tuple(v) for v in vs], [], fs)
        me.update()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(bpy.data.materials.get(mname) or make_mat(mname))
        for p in me.polygons:
            p.use_smooth = mname in smooth
        ob = bpy.data.objects.new(prefix + mname, me)
        coll.objects.link(ob)
        objs.append(ob)
    return objs


def tri_count(objs):
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs)


# ---------------------------------------------------------------- tło do renderów
def terrain_h(x, y):
    d = math.hypot(x, y)
    h = 14 * noise.noise(Vector((x / 260, y / 260, 3.1))) + 6 * noise.noise(Vector((x / 90, y / 90, 1.3)))
    t = min(1.0, max(0.0, (d - 120) / 520))
    h -= 150 * (1 - (1 - t) ** 2.2)        # iglica stoi na stromej turni, przełęcz leży niżej
    h += 140 * t * (1 - t) ** 2 * noise.noise(Vector((x / 120, y / 120, 7.7)))   # żebra skalne na zboczu
    h += 0.0004 * max(0, abs(x) - 200) ** 2 * (1 if y < 0 else 0.5)   # zbocza przełęczy
    if d < 112:
        h = min(h, -2)
    return h


def build_backdrop():
    # teren: przełęcz opada w stronę kamery (−Y)
    S, G = 3400, 84
    verts, faces = [], []
    for j in range(G + 1):
        for i in range(G + 1):
            x = -S / 2 + S * i / G
            y = -S / 2 + S * j / G + 500
            verts.append(Vector((x, y, terrain_h(x, y))))
    for j in range(G):
        for i in range(G):
            a = j * (G + 1) + i
            faces.append([a, a + 1, a + G + 2, a + G + 1])
    TLO.add(verts, faces, lambda fi, n, c: 't_snieg' if n.z > 0.62 else 't_skala')
    # szczyty
    peaks = [(-520, 520, 300, 330), (480, 650, 360, 300), (-1100, 1300, 470, 520), (950, 1450, 430, 480),
             (-150, 1700, 380, 600), (1500, 700, 330, 420), (-1600, 600, 290, 420), (330, 1150, 280, 300),
             (-620, -620, 160, 230), (640, -560, 190, 240), (-900, -100, 260, 330), (950, 50, 250, 320)]
    for k, (px, py, h, br) in enumerate(peaks):
        far = py > 900
        rings = []
        NRp = 16
        levels = [0, 0.3, 0.55, 0.75, 0.9]
        for L in levels:
            ring = []
            for i in range(NRp):
                a = TAU * i / NRp
                n = noise.noise(Vector((math.cos(a) * 2 + k, math.sin(a) * 2, L * 3)))
                rr = br * (1 - L) ** 1.1 * (1 + 0.28 * n)
                ring.append(Vector((px + rr * math.cos(a), py + rr * math.sin(a), -190 + h * L + n * 12)))
            rings.append(ring)
        v, f = loft(rings)
        t = len(v)
        v.append(Vector((px + R.uniform(-20, 20), py, h - 190)))
        base = (len(levels) - 1) * NRp
        for i in range(NRp):
            f.append([base + i, base + (i + 1) % NRp, t])
        sn, sk = ('t_daleki_snieg', 't_daleka_skala') if far else ('t_snieg', 't_skala')
        TLO.add(v, f, lambda fi, n, c, sn=sn, sk=sk, h=h: sn if (n.z > 0.42 or c.z > h * 0.62 - 190) else sk)
    # skalne wychodnie na zboczu turni
    for i in range(60):
        a = R.uniform(0, TAU)
        d = R.uniform(150, 520)
        x, y = d * math.cos(a), d * math.sin(a)
        sz = R.uniform(10, 30)
        v, f = box((x, y, terrain_h(x, y) + sz * 0.1), (sz, sz * R.uniform(0.6, 1.3), sz * R.uniform(0.6, 1.4)),
                   rot_z=R.uniform(0, TAU), tilt=(R.uniform(-.4, .4), R.uniform(-.4, .4)), taper=R.uniform(0.3, 0.6))
        TLO.add(v, f, lambda fi, n, c: 't_snieg' if n.z > 0.5 else 't_skala')
    # sosny przy przełęczy
    for i in range(70):
        x = R.uniform(-700, 700)
        y = R.uniform(-1000, -420)
        if abs(x - 140) < 45 or math.hypot(x, y) < 160:
            continue
        hgt = R.uniform(16, 30)
        zb = terrain_h(x, y) - 2
        for t, (rr, z0, z1) in enumerate([(5.5, 0.15, 0.55), (4.2, 0.4, 0.8), (2.8, 0.65, 1.0)]):
            v, f = tube([Vector((x, y, zb + hgt * z0)), Vector((x, y, zb + hgt * z1))], [rr * hgt / 24], sides=6,
                        tip=True)
            TLO.add(v, f, lambda fi, n, c: 't_snieg' if n.z > 0.55 else 't_sosna')


TLO_H = Acc()


def human(pos, face_a):
    """Sylwetka człowieka 5 studów (skala)."""
    fw = Vector((math.cos(face_a), math.sin(face_a), 0))
    parts = [((0, 0, 1.15), (1.15, 0.6, 2.3)), ((0, 0, 3.15), (1.5, 0.8, 1.9))]
    for off, size in parts:
        v, f = box(pos + Vector(off), size, rot_z=face_a + math.pi / 2)
        TLO_H.add(v, f, 't_postac')
    v, f = ellipsoid(pos + Vector((0, 0, 4.5)), (0.45, 0.45, 0.5), nu=8, nv=5)
    TLO_H.add(v, f, 't_postac')
    v, f = box(pos - fw * 0.45 + Vector((0, 0, 2.5)), (1.6, 0.18, 3.4), rot_z=face_a + math.pi / 2, taper=0.8)
    TLO_H.add(v, f, 't_peleryna')


# ---------------------------------------------------------------- scena, światło, kamery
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
    sun.energy = 2.2
    sun.color = (1.0, 0.67, 0.47)
    sun.angle = math.radians(3)
    so = bpy.data.objects.new('slonce', sun)
    so.rotation_euler = (math.radians(80), 0, math.radians(-128))
    sc.collection.objects.link(so)
    fill = bpy.data.lights.new('niebo', 'SUN')
    fill.energy = 0.55
    fill.color = (0.55, 0.65, 1.0)
    fo = bpy.data.objects.new('niebo', fill)
    fo.rotation_euler = (math.radians(35), 0, math.radians(150))
    sc.collection.objects.link(fo)


def add_point_lights(coll):
    """Światła punktowe tylko do renderu: ognie i blask lodu."""
    for o in coll.objects:
        if o.name.endswith('ogien'):
            me = o.data
            # środki płomieni = skupiska wierzchołków
            pts = [o.matrix_world @ v.co for v in me.vertices]
            clusters = []
            for p in pts:
                for c in clusters:
                    if (c[0] / c[1] - p).length < 4:
                        c[0] += p
                        c[1] += 1
                        break
                else:
                    clusters.append([p.copy(), 1])
            for c in clusters:
                L = bpy.data.lights.new('zar', 'POINT')
                L.energy = 9000
                L.color = (1.0, 0.62, 0.3)
                L.shadow_soft_size = 1.5
                lo = bpy.data.objects.new('zar', L)
                lo.location = c[0] / c[1] + Vector((0, 0, 1.0))
                bpy.context.scene.collection.objects.link(lo)
    for z, e in ((300, 260000), (150, 60000)):
        L = bpy.data.lights.new('lodblask', 'POINT')
        L.energy = e
        L.color = (0.45, 0.78, 1.0)
        L.shadow_soft_size = 10
        lo = bpy.data.objects.new('lodblask', L)
        lo.location = (0, -10, z)
        bpy.context.scene.collection.objects.link(lo)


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


# ---------------------------------------------------------------- główny przebieg
def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    build_spire()
    build_veins()
    build_crown()
    build_ribs()
    build_path()
    nest1 = build_nest(PATH_Z1 + 0.2, PATH_A0 + PATH_TURNS + 0.36, 26, eggs=3, lamp=True)
    build_nest(212, math.radians(118), 22, eggs=2)
    build_nest(96, math.radians(64), 20, eggs=1)
    build_base_props()

    coll = bpy.data.collections.new('Iglica_Wyrmow')
    sc.collection.children.link(coll)
    objs = realize(MODEL, coll, 'Iglica_')
    tris = tri_count(objs)
    bb = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    zmax = max(v.z for v in bb)
    print(f'TRIS {tris}  ZMAX {zmax:.1f}  obiekty {len(objs)}')
    for o in objs:
        print('  ', o.name, tri_count([o]))

    os.makedirs(HERE, exist_ok=True)
    glb = os.path.join(HERE, f'{VER}.glb')
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True)
    with open(os.path.join(HERE, 'stats.txt'), 'w') as fh:
        fh.write(f'{VER} tris={tris} zmax={zmax:.1f}\n')
        for o in objs:
            fh.write(f'{o.name} {tri_count([o])}\n')
    if not RENDER:
        return

    tlo = bpy.data.collections.new('Tlo')
    sc.collection.children.link(tlo)
    z, a, ri, ro = path_at(1.0)
    build_backdrop()
    realize(TLO, tlo, 'Tlo_')
    setup_world()
    add_point_lights(coll)
    setup_render()

    cx, cy = 170, -980
    c1 = camera('daleko', (cx, cy, terrain_h(cx, cy) + 9), (0, 0, 150), 44)
    c2 = camera('trzy_czwarte', (330, -300, 205), (0, 0, 150), 25)
    na = PATH_A0 + PATH_TURNS + 0.36
    rad = Vector((math.cos(na), math.sin(na), 0))
    tan = Vector((-math.sin(na), math.cos(na), 0))
    cl = nest1 + rad * 44 + tan * 26 + Vector((0, 0, 26))
    dh = Vector(((cl - nest1).x, (cl - nest1).y, 0)).normalized()
    hp = nest1 + dh * 17
    hp.z = PATH_Z1 + 0.4
    human(hp, math.atan2(-dh.y, -dh.x))
    realize(TLO_H, tlo, 'Tlo_czlowiek_')
    c3 = camera('gniazdo', tuple(cl), tuple((nest1 + hp) / 2 + Vector((0, 0, 2))), 32)
    sc.render.resolution_percentage = PCT
    for i, cam in enumerate((c1, c2, c3), 1):
        if i in CAMS:
            render(cam, os.path.join(HERE, f'{VER}_{i}.png' if PCT == 100 else f'prev_{i}.png'))


main()
