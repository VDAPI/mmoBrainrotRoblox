"""swiat.chaty-trolli v03: Wioska Trolli na Bagnie (Trolle Bagno, Mroczny Bor, lvl 32-40).

v03 (2026-12-26, critique 82: "cosy, six copies of one hut, the totem's gaps, a bare Elite's bank"): the layout, the
chief's hall with its horned skull, the cauldron and the boardwalks stay. New: six huts of six kinds (B the crooked hat
tower, C round a dead tree, D the hide tent, E under a giant turtle's shell, F the scrap shack, G half sunk), the great
totem of stones and antlers, heavy uneven boardwalks, the gate of two tusks, the Elite's place (the chief's seat in a
beast's skull, the ring of tusks, trophies), the mud of the plazas as the model's own ground, traps, chimes, roots.

1 stud = 1 Blender unit, Z up, front -Y. Water = z 0 (the swamp's terrain water; Data/WorldModels `holes` bring it in
under the huts). In the game the place stands at scale 1.45: a player is 3.45 high here.
One mesh per (part, colour): `<Part>_<Colour>__<RobloxMaterial>`. SOLIDS: what stops or carries a body, written while the
parts are built (tools/kit/world_models.py reads it); LIGHTS and SMOKE the same.

/tmp/bpyenv/bin/python art/zespol/swiat/chaty-trolli/build.py [--no-render] [--out v03]     (pictures: pokaz.py)
"""
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv
OUTN = argv[argv.index('--out') + 1] if '--out' in argv else 'v03'
OUT = os.path.join(HERE, OUTN)

# name: (hex sRGB, roughness, emission, Roblox material, mesh suffix)
MATS = {
    'kora': ('#66503F', 0.92, 0, 'Wood', 'Kora'),          # bark logs
    'kora2': ('#4D3C31', 0.94, 0, 'Wood', 'Kora2'),        # darker logs
    'kora3': ('#85633E', 0.92, 0, 'Wood', 'Kora3'),        # yellowish bark: the huts' walls, apart from the mud
    'kora4': ('#704C3A', 0.92, 0, 'Wood', 'Kora4'),        # reddish bark, the same
    'szary': ('#7B7265', 0.94, 0, 'Wood', 'Szary'),        # weathered grey wood, driftwood, the dead tree
    'czolo': ('#B08C5E', 0.85, 0, 'Wood', 'Czolo'),        # cut log ends
    'belki': ('#3B2D26', 0.92, 0, 'Wood', 'Belki'),        # joists, braces
    'kladka': ('#836748', 0.9, 0, 'WoodPlanks', 'Kladka'), # split logs and planks of the boardwalks
    'pal': ('#46382B', 0.95, 0, 'Wood', 'Pal'),            # stilts
    'spod': ('#2E2520', 0.97, 0, 'Wood', 'Spod'),          # roof undersides, dark insides
    'skora': ('#A98458', 0.95, 0, 'Leather', 'Skora'),     # hides
    'skora2': ('#7F5D40', 0.95, 0, 'Leather', 'Skora2'),
    'skora3': ('#5E4636', 0.95, 0, 'Leather', 'Skora3'),
    'rzemien': ('#CDB88C', 0.95, 0, 'Fabric', 'Rzemien'),  # lacing, rope
    'szmata': ('#7E3B2B', 0.95, 0, 'Fabric', 'Szmata'),    # faded red cloth and paint: the trolls' own colour
    'mech': ('#55682F', 1.0, 0, 'Grass', 'Mech'),          # moss
    'mech2': ('#6E7C3A', 1.0, 0, 'Grass', 'Mech2'),        # lighter moss
    'strzecha': ('#77683F', 1.0, 0, 'Grass', 'Strzecha'),  # rotten thatch
    'strzecha2': ('#5C5233', 1.0, 0, 'Grass', 'Strzecha2'),
    'bloto': ('#64523E', 1.0, 0, 'Mud', 'Bloto'),          # trampled mud
    'bloto2': ('#43372B', 1.0, 0, 'Mud', 'Bloto2'),        # wet mud banks
    'kaluza': ('#2A3330', 0.4, 0, 'SmoothPlastic', 'Kaluza'),  # standing water in the mud
    'kamien': ('#827D72', 0.93, 0, 'Slate', 'Kamien'),
    'kamien2': ('#5E5B55', 0.95, 0, 'Slate', 'Kamien2'),
    'kosc': ('#D2C39C', 0.8, 0, 'SmoothPlastic', 'Kosc'),
    'kosc2': ('#AD966B', 0.85, 0, 'SmoothPlastic', 'Kosc2'),   # antler, old bone
    'skorupa': ('#7E6A34', 0.7, 0, 'Slate', 'Skorupa'),    # the giant turtle's shell
    'skorupa2': ('#5A5A32', 0.7, 0, 'Slate', 'Skorupa2'),
    'muszla': ('#C7A08A', 0.6, 0, 'SmoothPlastic', 'Muszla'),  # sea and river shells
    'oczodol': ('#211C19', 1.0, 0, 'SmoothPlastic', 'Oczodol'),
    'ryba': ('#B49A62', 0.55, 0, 'SmoothPlastic', 'Ryba'),
    'ryba_g': ('#3C5644', 0.6, 0, 'SmoothPlastic', 'RybaG'),
    'pletwa': ('#8A7E62', 0.8, 0, 'SmoothPlastic', 'Pletwa'),
    'metal': ('#2B2B30', 0.5, 0, 'Metal', 'Metal'),
    'rdza': ('#7A4A30', 0.7, 0, 'CorrodedMetal', 'Rdza'),  # scrap: shields, hoops
    'zloto': ('#D9A640', 0.35, 0, 'Metal', 'Zloto'),       # the hoard
    'gulasz': ('#7A5426', 0.7, 0.12, 'SmoothPlastic', 'Gulasz'),
    'wiklina': ('#9C8154', 0.95, 0, 'Fabric', 'Wiklina'),
    'wiklina2': ('#6E5836', 0.95, 0, 'Fabric', 'Wiklina2'),
    'lisc': ('#4E7038', 0.9, 0, 'Grass', 'Lisc'),          # lilies, reeds
    'ogien': ('#FFB050', 0.6, 1.4, 'Neon', 'Ogien'),
    'plomien': ('#FF6A14', 0.6, 1.3, 'Neon', 'Plomien'),
    'zar': ('#FF5A1A', 0.8, 1.2, 'Neon', 'Zar'),
    'wnetrze': ('#E8853A', 0.9, 0.7, 'Neon', 'Wnetrze'),
    'grzyb': ('#48DCC4', 0.6, 1.1, 'Neon', 'Grzyb'),
    'grzyb_c': ('#17302D', 0.9, 0, 'SmoothPlastic', 'GrzybCien'),  # their glow at the end of the sunken hut
    'grzyb_n': ('#C9D6C4', 0.8, 0, 'SmoothPlastic', 'GrzybNoga'),
}

GEO = {}       # (part, mat) -> bmesh
RNG = random.Random(20261226)
V = Vector
LIGHTS = []    # (pos, colour kind 'fire' | 'lamp' | 'cold', game range, brightness)
SMOKE = []     # smoke-hole positions
FIRES = []     # the game's own flames
SOLIDS = []    # ('cyl', (x, y), r, (z0, z1)) | ('box' | 'ramp', (x0, x1), (y0, y1), (z0, z1), yaw degrees)
Z = V((0, 0, 1))
MX = [Matrix.Identity(4)]
TAU = 2 * math.pi


class at:
    """Everything built inside `with at(...)` stands in this frame: moved, turned (`yaw`, degrees), leaning (`lean`: degrees
    about x and y), pushed over (`shear`: studs sideways a stud up)."""
    def __init__(self, x, y, z, yaw=0.0, lean=(0.0, 0.0), shear=(0.0, 0.0), scale=1.0):
        s = Matrix.Identity(4)
        s[0][2], s[1][2] = shear
        self.m = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(yaw), 4, 'Z') \
            @ Matrix.Rotation(math.radians(lean[0]), 4, 'X') @ Matrix.Rotation(math.radians(lean[1]), 4, 'Y') \
            @ s @ Matrix.Diagonal((scale, scale, scale, 1))

    def __enter__(self):
        MX.append(MX[-1] @ self.m)

    def __exit__(self, *a):
        MX.pop()


def world(p):
    return MX[-1] @ V(p)


def yaw_now():
    x = MX[-1].to_3x3() @ V((1, 0, 0))
    return math.degrees(math.atan2(x.y, x.x))


def sbox(x, y, hx, hy, z0, z1, yaw=0.0):
    a, b = world((x, y, z0)), world((x, y, z1))
    cx, cy = (a.x + b.x) / 2, (a.y + b.y) / 2
    SOLIDS.append(('box', (cx - hx, cx + hx), (cy - hy, cy + hy), (a.z, b.z), yaw + yaw_now()))


def scyl(x, y, r, z0, z1):
    a, b = world((x, y, z0)), world((x, y, z1))
    SOLIDS.append(('cyl', (round((a.x + b.x) / 2, 2), round((a.y + b.y) / 2, 2)), round(r, 2), (round(a.z, 1), round(b.z, 1))))


def sway(a, b, half):
    """The walked slab from a to b (their z: the top)."""
    a, b = world(a), world(b)
    if a.z > b.z:
        a, b = b, a
    L = math.hypot(b.x - a.x, b.y - a.y)
    yaw = math.degrees(math.atan2(b.y - a.y, b.x - a.x)) - 90
    cx, cy = (a.x + b.x) / 2, (a.y + b.y) / 2
    if b.z - a.z < 0.25:
        SOLIDS.append(('box', (cx - half, cx + half), (cy - L / 2, cy + L / 2), (b.z - 1.0, b.z), yaw))
    else:
        SOLIDS.append(('ramp', (cx - half, cx + half), (cy - L / 2, cy + L / 2), (a.z, b.z), yaw))


def light(p, kind='lamp', rng=18, bright=1.2):
    LIGHTS.append((world(p), kind, rng, bright))


def poly(part, mat, pts):
    b = G(part, mat)
    m = MX[-1]
    try:
        b.faces.new([b.verts.new(m @ V(p)) for p in pts])
    except ValueError:
        pass


def face(part, mat, pts, to):
    """A face turned to look along `to`."""
    pts = [V(p) for p in pts]
    n = V((0, 0, 0))
    for i in range(1, len(pts) - 1):
        n += (pts[i] - pts[0]).cross(pts[i + 1] - pts[0])
    poly(part, mat, pts if n.dot(V(to)) >= 0 else pts[::-1])


def both(part, mat, pts, back=None):
    """A thin thing seen from both sides: two faces a hair apart."""
    pts = [V(p) for p in pts]
    n = (pts[1] - pts[0]).cross(pts[2] - pts[0]).normalized() * 0.03
    poly(part, mat, [p + n for p in pts])
    poly(part, back or mat, [p - n for p in pts][::-1])


def emit(part, src, matfn):
    """Copy faces of a temp bmesh into GEO, material picked per face."""
    src.normal_update()
    for f in src.faces:
        poly(part, matfn(f), [v.co.copy() for v in f.verts])
    src.free()


def G(part, mat):
    k = (part, mat)
    if k not in GEO:
        GEO[k] = bmesh.new()
    return GEO[k]


def log(part, a, b, r, mat='kora', end='czolo', n=6, r2=None, seg=1, bend=0.0, jit=0.1, caps=True, rng=None):
    """Crude round log a->b with light cut ends; optional bend (sagging/crooked) and radius jitter."""
    rng = rng or RNG
    n = min(n, 4) if r < 0.46 else min(n, 5) if r < 1.0 and mat != 'zloto' else n
    a, b = V(a), V(b)
    x, y, z, L = frame(a, b)
    r2 = r if r2 is None else r2
    bd = (y * rng.uniform(-1, 1) + z * rng.uniform(-1, 1)).normalized() if bend else V((0, 0, 0))
    ph = rng.uniform(0, 1)
    rings = []
    for i in range(seg + 1):
        t = i / seg
        c = a.lerp(b, t) + bd * bend * math.sin(math.pi * t)
        rr = r + (r2 - r) * t
        ring = []
        for k in range(n):
            an = 2 * math.pi * (k + ph) / n
            q = rr * (1 + rng.uniform(-jit, jit))
            ring.append(c + y * (q * math.cos(an)) + z * (q * math.sin(an)))
        rings.append(ring)
    for i in range(seg):
        for k in range(n):
            k2 = (k + 1) % n
            poly(part, mat, [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
    if caps:
        poly(part, end, list(reversed(rings[0])))
        poly(part, end, rings[-1])
    return rings


def tube(part, mat, P, rfun, n=5, end=None):
    """Tube along polyline P (curved bones, antlers, ropes). rfun(t) -> radius."""
    n = min(n, 4) if max(rfun(0), rfun(0.5)) < 0.4 else n
    P = [V(p) for p in P]
    rings = []
    prev_y = None
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        up = Z if abs(d.z) < 0.9 else V((1, 0, 0))
        y = up.cross(d).normalized() if prev_y is None else (prev_y - d * prev_y.dot(d)).normalized()
        prev_y = y
        z = d.cross(y)
        r = rfun(i / (len(P) - 1))
        rings.append([p + y * (r * math.cos(2 * math.pi * k / n)) + z * (r * math.sin(2 * math.pi * k / n))
                      for k in range(n)])
    point = rfun(1) < 0.15   # (a thin end runs to a point)
    for i in range(len(P) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            if point and i == len(P) - 2:
                poly(part, mat, [rings[i][k], rings[i][k2], P[-1]])
            else:
                poly(part, mat, [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
    poly(part, end or mat, list(reversed(rings[0])))
    if not point:
        poly(part, end or mat, rings[-1])


def box(part, mat, c, s, rot=(0, 0, 0)):
    b = bmesh.new()
    M = Matrix.Translation(V(c)) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') \
        @ Matrix.Rotation(rot[0], 4, 'X') @ Matrix.Diagonal((s[0], s[1], s[2], 1))
    bmesh.ops.create_cube(b, size=1.0, matrix=M)
    emit(part, b, lambda f: mat)


def rock(part, c, s, seed, top='mech', side='kamien', sub=1, nz=0.55, rot=0.0):
    rr = random.Random(seed)
    b = bmesh.new()
    bmesh.ops.create_icosphere(b, subdivisions=sub, radius=1.0)
    for v in b.verts:
        v.co *= rr.uniform(0.82, 1.12)
        if v.co.z < -0.5:
            v.co.z = -0.5 - (v.co.z + 0.5) * 0.3
    M = Matrix.Translation(V(c)) @ Matrix.Rotation(rot or rr.uniform(0, 6.28), 4, 'Z') @ Matrix.Diagonal((*s, 1))
    bmesh.ops.transform(b, matrix=M, verts=b.verts)
    emit(part, b, lambda f: top if (top and f.normal.z > nz) else side)


def lathe(part, prof, c, n, matfn, scale=(1, 1, 1), rot=None):
    """Surface of revolution; prof = [(r, z)], matfn(i) -> material for band i."""
    M = Matrix.Translation(V(c)) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*scale, 1))
    rings = []
    for r, zz in prof:
        rings.append([M @ V((r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), zz))
                      for k in range(n)])
    for i in range(len(prof) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            poly(part, matfn(i), [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
    return rings


def fish(part, top, L, yaw, seed):
    """Big fish hung by the gills, head up: deep body (dark back, pale belly), forked tail at the bottom, dorsal fin."""
    d = V((math.cos(yaw), math.sin(yaw), 0))   # dorsal direction (fish hangs with its back to one side)
    s = V((-d.y, d.x, 0))
    # (radius, height, dorsal offset): blunt head at the top, deep belly, thin tail stalk
    prof = [(0.0, 0.0, 0.0), (0.62, -0.12, 0.0), (1.0, -0.34, 0.05), (0.8, -0.58, 0.04), (0.22, -0.8, 0.0)]
    n = 5
    rings = []
    for r, zz, off in prof:
        rings.append([top + V((0, 0, zz * L)) + d * (off * L + r * L * 0.27 * math.cos(2 * math.pi * k / n))
                      + s * (r * L * 0.1 * math.sin(2 * math.pi * k / n)) for k in range(n)])
    for i in range(len(prof) - 1):
        for k in range(n):
            k2 = (k + 1) % n
            back = math.cos(2 * math.pi * (k + 0.5) / n) > 0.3
            poly(part, 'ryba_g' if back else 'ryba', [rings[i + 1][k], rings[i + 1][k2], rings[i][k2], rings[i][k]])
    poly(part, 'ryba', list(reversed(rings[-1])))
    # forked tail
    t0 = top + V((0, 0, -0.78 * L))
    tail = [t0, t0 + d * 0.3 * L + V((0, 0, -0.32 * L)), t0 + V((0, 0, -0.16 * L)), t0 - d * 0.3 * L + V((0, 0, -0.32 * L))]
    poly(part, 'pletwa', tail)
    poly(part, 'pletwa', tail[::-1])
    # dorsal fin
    m = top + V((0, 0, -0.3 * L)) + d * 0.2 * L
    fin = [m, m + d * 0.16 * L + V((0, 0, -0.05 * L)), m + V((0, 0, -0.3 * L))]
    poly(part, 'pletwa', fin)
    poly(part, 'pletwa', fin[::-1])
    tube(part, 'rzemien', [top + V((0, 0, -0.05 * L)), top + V((0, 0, 0.9))], lambda t: 0.07, n=3)


def antler(part, base, out, up, size, seed):
    rr = random.Random(seed)
    out, up = V(out).normalized(), V(up).normalized()
    P = []
    for k in range(7):
        t = k / 6
        P.append(base + out * (size * (0.95 * t)) + up * (size * (0.9 * math.sin(t * 1.9))))
    tube(part, 'kosc2', P, lambda t: size * (0.11 * (1 - t) + 0.035), n=5 if size > 5 else 4)
    for k, t in enumerate((0.25, 0.5, 0.72, 0.9) if size > 7 else (0.3, 0.65)):
        i = t * 6
        p = P[int(i)].lerp(P[min(int(i) + 1, 6)], i - int(i))
        tip = p + up * size * rr.uniform(0.35, 0.55) + out * size * rr.uniform(-0.1, 0.18)
        tube(part, 'kosc2', [p, p.lerp(tip, 0.5) + out * size * 0.05, tip], lambda t: size * (0.06 * (1 - t) + 0.02), n=4 if size > 7 else 3)
    return P


def fungus(part, c, n, seed, scale=1.0, lit=True, spread=(1.2, 1.2)):
    rr = random.Random(seed)
    c = V(c)
    for k in range(n):
        p = c + V((rr.uniform(-spread[0], spread[0]), rr.uniform(-spread[1], spread[1]), 0)) * scale
        h = rr.uniform(0.6, 1.8) * scale
        log(part, p - V((0, 0, 0.8)), p + V((0, 0, h)), 0.16 * scale, mat='grzyb_n', end='grzyb_n', n=4, rng=rr)
        lathe(part, [(0.05, 0.0), (0.8 * scale * rr.uniform(0.8, 1.2), 0.15), (0.01, 0.6 * scale)],
              p + V((0, 0, h - 0.1)), 5, lambda i: 'grzyb')
    if lit:
        light(c + V((0, 0, 1.5 * scale)), 'cold', 12, 0.8)


def canoe(part, c, yaw, L=13.0, Wd=3.2, Hd=1.8):
    c = V(c)
    f = V((math.cos(yaw), math.sin(yaw), 0))
    s = V((-f.y, f.x, 0))
    nu, nv = 8, 5
    outer, inner = [], []
    for i in range(nu + 1):
        u = -1 + 2 * i / nu
        w = Wd / 2 * (math.sqrt(max(0.0, 1 - u ** 4)) * 0.85 + 0.15)
        h = Hd * (0.75 + 0.25 * u * u)
        ro, ri = [], []
        for j in range(nv + 1):
            a = math.pi * j / nv
            ro.append(c + f * (u * L / 2) + s * (math.cos(a) * w) + V((0, 0, -math.sin(a) * h + 0.25 * u * u)))
            ri.append(c + f * (u * L / 2 * 0.92) + s * (math.cos(a) * w * 0.78) +
                      V((0, 0, -math.sin(a) * h * 0.7 + 0.25 * u * u)))
        outer.append(ro)
        inner.append(ri)
    for i in range(nu):
        for j in range(nv):
            poly(part, 'kora2', [outer[i][j], outer[i + 1][j], outer[i + 1][j + 1], outer[i][j + 1]])
            poly(part, 'czolo', [inner[i][j], inner[i + 1][j], inner[i + 1][j + 1], inner[i][j + 1]][::-1])
    for i in range(nu):
        for j in (0, nv):
            f4 = [outer[i][j], outer[i + 1][j], inner[i + 1][j], inner[i][j]]
            poly(part, 'kora', f4[::-1] if j == 0 else f4)
    for i in (0, nu):
        # a closed stem: the board outside, inside, and its top edge
        d = 1 if i == 0 else -1
        poly(part, 'kora', outer[i][::d])
        poly(part, 'czolo', inner[i][::-d])
        poly(part, 'kora', [outer[i][0], inner[i][0], inner[i][nv], outer[i][nv]][::-d])
    # paddle lying across
    tube(part, 'kladka', [c - f * 3.0 + s * 1.0 + V((0, 0, 0.1)), c + f * 2.4 - s * 0.6 + V((0, 0, 0.2))],
         lambda t: 0.16, n=4)
    box(part, 'kladka', c + f * 3.2 - s * 0.75 + V((0, 0, 0.2)), (2.0, 0.9, 0.15), (0, 0, yaw - 0.1))


def eel_trap(part, mouth, axis, L, seed):
    """Woven funnel basket (wicker cone with darker hoops)."""
    rr = random.Random(seed)
    mouth = V(mouth)
    axis = V(axis).normalized()
    end = mouth + axis * L
    log(part, mouth, end, 1.2, mat='wiklina', end='wiklina2', r2=0.35, n=7, seg=2, jit=0.03, rng=rr)
    for t in (0.0, 0.5):
        p = mouth.lerp(end, t)
        r = 1.2 + (0.35 - 1.2) * t
        log(part, p - axis * 0.12, p + axis * 0.12, r + 0.1, mat='wiklina2', end='wiklina2', n=7, jit=0.0, rng=rr)


def hexlin(h):
    h = h.lstrip('#')
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (*out, 1.0)


def make_mat(name, hx, rough, emis=0.0, alpha=1.0, metal=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value = hexlin(hx)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emis:
        p.inputs['Emission Color'].default_value = hexlin(hx)
        p.inputs['Emission Strength'].default_value = emis
    if alpha < 1:
        p.inputs['Alpha'].default_value = alpha
    return m


def objects(col):
    mats = {n: make_mat('ct_' + n, v[0], v[1], v[2], metal=0.5 if n == 'metal' else 0.0) for n, v in MATS.items()}
    objs, tris, rows = [], 0, []
    for (part, mat), b in sorted(GEO.items()):
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
        name = '%s_%s__%s' % (part, MATS[mat][4], MATS[mat][3])
        me = bpy.data.meshes.new(name)
        b.to_mesh(me)
        me.materials.append(mats[mat])
        for p in me.polygons:
            p.use_smooth = False
        ob = bpy.data.objects.new(name, me)
        col.objects.link(ob)
        objs.append(ob)
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        tris += n
        rows.append((part, n))
    agg = {}
    for part, n in rows:
        agg[part] = agg.get(part, 0) + n
    for part, n in sorted(agg.items(), key=lambda r: -r[1]):
        print('  %-26s %6d' % (part, n))
    xs = [v.co.x for ob in objs for v in ob.data.vertices]
    ys = [v.co.y for ob in objs for v in ob.data.vertices]
    zs = [v.co.z for ob in objs for v in ob.data.vertices]
    print('TRIS', tris, 'MESHES', len(objs), 'X', round(min(xs)), round(max(xs)), 'Y', round(min(ys)), round(max(ys)),
          'Z', round(min(zs)), round(max(zs)), flush=True)
    return objs, mats


def frame(a, b):
    d = b - a
    L = d.length
    x = d / L
    up = Z if abs(x.z) < 0.95 else V((1, 0, 0))
    y = up.cross(x).normalized()
    z = x.cross(y)
    return x, y, z, L


# ------------------------------------------------------------------------------------------------- layout
MUD = 1.45                    # the top of the trodden mud (the terrain's pads lie 0.45 under it)
A_C, A_W, A_D, A_F = V((0.0, 30.0, 0)), 24.0, 15.0, 6.0      # the chief's hall (north)
B_C, B_R, B_F = V((-38.0, 6.0, 0)), 8.6, 8.4                 # the crooked hat tower (west)
C_C, C_R, C_F = V((40.0, -3.0, 0)), 8.6, 5.8                 # the hut round the dead tree (east)
D_C, D_R, D_F = V((-30.0, 33.0, 0)), 8.4, 5.0                # the hide tent (north-west)
E_C, E_R, E_F = V((34.0, 30.0, 0)), 9.0, 6.8                 # the hut under the turtle's shell (north-east)
F_C, F_R, F_F = V((-42.0, -20.0, 0)), 7.4, 5.0               # the scrap shack (south-west)
G_C, G_F = V((38.0, -33.0, 0)), 1.1                          # the sunken hut (south-east)
CAUL = V((-2.0, -4.0, MUD))
PLAZA = (-0.5, -37.6, 16.5)
ELITE = (-31.8, -45.2, 12.9)
TOTEM = V((-14.6, -13.6, MUD))


# ------------------------------------------------------------------------------------------------- small shapes
def tusk(part, base, out, h, curl, r, mat='kosc', n=5, seg=6, solid=0.0):
    """A great tusk: up from `base`, bowing towards `out` and back in at the tip (`curl` studs)."""
    base, out = V(base), V((out[0], out[1], 0)).normalized()
    P = [base + V((0, 0, h * math.sin(t * 1.45) / math.sin(1.45))) + out * (curl * (math.sin(t * math.pi * 0.95) - 0.9 * t * t))
         for t in [i / seg for i in range(seg + 1)]]
    tube(part, mat, P, lambda t: r * (1 - t) ** 0.7 + 0.05, n=n)
    if solid:
        scyl(base.x, base.y, solid, base.z - 1, base.z + h * 0.7)
    return P


def disc(part, c, to, r, seed, mat='rdza', boss='metal', n=9, dent=0.08):
    """A round shield (or a barrel's lid) lying against something, its face towards `to`."""
    rr = random.Random(seed)
    q = V(to).to_track_quat('Z', 'Y').to_matrix().to_4x4()
    M = Matrix.Translation(V(c)) @ q
    ring = lambda rad, z: [M @ V((rad * (1 + rr.uniform(-dent, dent)) * math.cos(TAU * k / n),
                                  rad * (1 + rr.uniform(-dent, dent)) * math.sin(TAU * k / n), z)) for k in range(n)]
    a, b, c2, d = ring(r, -0.15), ring(r, 0.12), ring(r * 0.8, 0.2), ring(r * 0.28, 0.42)
    for lo, hi, m in ((a, b, 'metal' if boss else mat), (b, c2, boss or mat), (c2, d, mat)):
        for k in range(n):
            k2 = (k + 1) % n
            poly(part, m, [lo[k], lo[k2], hi[k2], hi[k]])
    poly(part, boss or mat, d)


def patch(part, c, to, w, h, mat, seed, th=0.3, stitch=True, n=7):
    """A ragged hide nailed on a wall: a flat cushion with a rim, its back in the wall."""
    rr = random.Random(seed)
    to = V(to).normalized()
    up = Z if abs(to.z) < 0.9 else V((0, 1, 0))
    s = up.cross(to).normalized()
    u = to.cross(s)
    c = V(c)
    pts = []
    for k in range(n):
        a = TAU * (k + 0.5) / n
        f = rr.uniform(0.82, 1.18)
        pts.append(c + s * (w / 2 * f * math.copysign(abs(math.cos(a)) ** 0.7, math.cos(a)))
                   + u * (h / 2 * f * math.copysign(abs(math.sin(a)) ** 0.7, math.sin(a))))
    top = [p + to * (th * rr.uniform(0.6, 1.2)) for p in pts]
    mid = c + to * th * 1.5
    for k in range(n):
        k2 = (k + 1) % n
        poly(part, mat, [top[k], top[k2], mid])
        poly(part, mat, [pts[k] - to * 0.4, pts[k2] - to * 0.4, top[k2], top[k]])
    if stitch:
        for k in range(0, n, 2):
            p = pts[k].lerp(c, 0.06) + to * th * 0.9
            tube(part, 'rzemien', [p.lerp(c, 0.12) + to * 0.12, p + (p - c).normalized() * 0.55], lambda t: 0.1, n=3)


def boulder(part, c, s, seed, mat='kamien', top='mech', n=9, yaw=0.0, tilt=(0.0, 0.0), face_z=0.62):
    """A fat stone with a flat bed top and bottom, so another one sits on it without a gap."""
    rr = random.Random(seed)
    with at(c[0], c[1], c[2], yaw, tilt):
        prof = ((-1.0, 0.62), (-0.62, 0.92), (0.0, 1.0), (0.55, 0.9), (1.0, 0.6))
        rings = []
        off = [rr.uniform(0.9, 1.1) for _ in range(n)]
        for z, r in prof:
            rings.append([V((s[0] * r * off[k] * rr.uniform(0.95, 1.05) * math.cos(TAU * k / n),
                             s[1] * r * off[k] * rr.uniform(0.95, 1.05) * math.sin(TAU * k / n),
                             s[2] * (z + (rr.uniform(-0.06, 0.06) if abs(z) < 1 else 0)))) for k in range(n)])
        for i in range(len(prof) - 1):
            for k in range(n):
                k2 = (k + 1) % n
                poly(part, top if top and i == 3 and rr.random() < face_z else mat,
                     [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
        poly(part, mat, rings[0][::-1])
        poly(part, top or mat, rings[-1])


def root(part, a, b, high, r, seed, mat='szary', n=4):
    """A gnarled root from a over a knee down to b (its end under the ground)."""
    rr = random.Random(seed)
    a, b = V(a), V(b)
    s = (b - a).cross(Z)
    s = s.normalized() if s.length > 0.01 else V((1, 0, 0))
    P = [a.lerp(b, t) + Z * (high * math.sin(math.pi * min(1, t * 1.15)) if t < 0.87 else 0) + s * rr.uniform(-0.5, 0.5) * (0 < t < 1)
         for t in (0, 0.25, 0.5, 0.75, 1)]
    tube(part, mat, P, lambda t: r * (1 - 0.6 * t), n=n)


def chime(part, top, drop, seed, strands=4):
    """Bone wind chimes: a hoop on a cord, strings of bones and shells under it."""
    rr = random.Random(seed)
    top = V(top)
    h = top - Z * drop
    tube(part, 'rzemien', [top + Z * 0.15, h + V((0, 0, 0.8))], lambda t: 0.09, n=3)
    R = 0.9
    lathe(part, [(R - 0.16, 0.0), (R, -0.13), (R, 0.13), (R - 0.16, 0.0)], h, 6, lambda i: 'kora2')
    for k in range(2):
        tube(part, 'rzemien', [h + V((0, 0, 0.85)), h + V((R * (1 - 2 * k), 0, 0))], lambda t: 0.07, n=3)
    for k in range(strands - 1):
        a = TAU * k / (strands - 1) + 0.5
        p = h + V((R * 0.9 * math.cos(a), R * 0.9 * math.sin(a), 0))
        L = rr.uniform(1.8, 3.0)
        tube(part, 'rzemien', [p, p - Z * L], lambda t: 0.06, n=3)
        box(part, 'kosc', p - Z * (0.45 * L), (0.3, 0.3, 0.95), (rr.uniform(-0.2, 0.2), rr.uniform(-0.2, 0.2), rr.uniform(0, 3)))
        box(part, 'muszla' if k % 2 else 'kosc2', p - Z * (L + 0.1), (0.62, 0.2, 0.62), (0, 0.785, rr.uniform(0, 3)))


def reeds(c, n, seed, high=3.4):
    rr = random.Random(seed)
    for k in range(n):
        a = rr.uniform(0, TAU)
        d = rr.uniform(0.2, 1.3)
        p = V(c) + V((d * math.cos(a), d * math.sin(a), 0))
        h = high * rr.uniform(0.6, 1.0)
        lean = V((rr.uniform(-0.8, 0.8), rr.uniform(-0.8, 0.8), 0))
        s = V((math.cos(a * 3), math.sin(a * 3), 0)) * 0.2
        both('Rosliny', 'lisc' if k % 3 else 'mech2', [p - s - Z, p + s - Z, p + lean * 0.5 + s * 0.8 + Z * h * 0.6, p + lean + Z * h])
        if k % 4 == 0:
            q = p + lean * 0.4 + Z * h * 0.98
            tube('Rosliny', 'lisc', [p - Z, q], lambda t: 0.07, n=3)
            log('Rosliny', q - Z * 0.25, q + Z * 0.7, 0.2, mat='skora3', end='skora3', n=4, rng=rr)


def lily(x, y, r, seed):
    rr = random.Random(seed)
    a0 = rr.uniform(0, 6)
    pts = [V((x + r * math.cos(a0 + 5.6 * k / 7), y + r * math.sin(a0 + 5.6 * k / 7), 0.12 + rr.uniform(0, 0.05))) for k in range(8)]
    poly('Rosliny', 'mech2' if seed % 3 == 0 else 'lisc', [V((x, y, 0.1))] + pts)


def beast_skull(part, c, yaw, s, tusks=None, horns=None, eyes=None, tilt=0.0):
    """A giant beast's skull (long dead, clean), looking along -y of its own frame; `tusks`: (length, curl), `horns`: spread;
    `tilt`: degrees the snout is raised."""
    with at(c[0], c[1], c[2], yaw, lean=(-tilt, 0), scale=s):
        # (y, half width, z top, z bottom)
        prof = ((1.5, 0.75, 1.0, -0.4), (1.0, 1.45, 1.7, -0.7), (0.1, 1.75, 1.95, -0.8), (-0.8, 1.5, 1.5, -0.8),
                (-1.5, 0.95, 0.75, -0.75), (-2.4, 0.85, 0.35, -0.8), (-3.2, 0.7, 0.1, -0.85))
        rings = []
        for y, w, zt, zb in prof:
            m = (zt + zb) / 2
            if y == -3.2:
                b = lambda z: y + 0.55 * (z - zb) / (zt - zb)
                z1 = m + (zt - m) * 0.65
                rings.append([V((sx * w * u, b(z), z)) for sx, us in ((1, ((0.6, zb), (1, m - 0.1), (0.85, z1), (0.35, zt))),
                                                                       (-1, ((0.35, zt), (0.85, z1), (1, m - 0.1), (0.6, zb)))) for u, z in us])
                continue
            rings.append([V((w * 0.6, y, zb)), V((w, y, m - 0.1)), V((w * 0.85, y, m + (zt - m) * 0.65)), V((w * 0.35, y, zt)),
                          V((-w * 0.35, y, zt)), V((-w * 0.85, y, m + (zt - m) * 0.65)), V((-w, y, m - 0.1)), V((-w * 0.6, y, zb))])
        for i in range(len(prof) - 1):
            for k in range(8):
                k2 = (k + 1) % 8
                poly(part, 'kosc2' if k == 7 or (i + k) % 5 == 0 else 'kosc', [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
        poly(part, 'kosc2', rings[0][::-1])
        # the snout's end: bone, cut back towards the top, with the two holes of the nose sunk in it
        y, w, zt, zb = prof[-1]
        m = (zt + zb) / 2
        for sx in (-1, 1):
            q = lambda u, z: V((sx * w * u, y + 0.55 * (z - zb) / (zt - zb), z))
            O = [q(0, zt), q(0.35, zt), q(0.85, m + (zt - m) * 0.65), q(1.0, m - 0.1), q(0.6, zb), q(0, zb)]
            I = [q(0.1, zt - 0.09), q(0.34, zt - 0.13), q(0.72, m + 0.06), q(0.6, m - 0.16), q(0.1, m - 0.1)]
            to, deep = V((0, -1, 0.55)), V((0, 0.4, -0.1))
            for f in ([O[0], O[1], I[1], I[0]], [O[1], O[2], I[2], I[1]], [O[2], O[3], I[3], I[2]], [O[3], O[4], I[3]],
                      [O[4], O[5], I[4], I[3]], [O[5], O[0], I[0], I[4]]):
                face(part, 'kosc', f, to)
            mid = sum(I, V()) / 5
            for k in range(5):
                a, b = I[k], I[(k + 1) % 5]
                face(part, 'kosc2', [a, b, b + deep, a + deep], mid - (a + b) / 2)
            face(part, 'oczodol', [p + deep for p in I], to)
        for sx in (-1, 1):
            # the socket: a dark hollow in the front of the brow, a heavy ridge over it, a cheekbone under it
            c0 = V((sx * 1.02, -1.18, 0.62))
            to = V((sx * 0.55, -0.8, 0.35)).normalized()
            s1 = Z.cross(to).normalized()
            u1 = to.cross(s1)
            ring = [c0 + to * 0.16 + s1 * (0.5 * math.cos(TAU * k / 6)) + u1 * (0.42 * math.sin(TAU * k / 6)) for k in range(6)]
            back = [p - to * 0.5 for p in ring]
            poly(part, 'oczodol', ring)
            for k in range(6):
                poly(part, 'kosc2', [back[k], back[(k + 1) % 6], ring[(k + 1) % 6], ring[k]])
            if eyes:
                box(part, eyes, c0 + to * 0.2, (0.24, 0.24, 0.24), (0.4, 0.3, 0.2))
            tube(part, 'kosc', [c0 + V((-sx * 0.5, -0.15, 0.5)), c0 + V((sx * 0.1, 0.0, 0.66)), c0 + V((sx * 0.7, 0.5, 0.3))],
                 lambda t: 0.27 - 0.08 * t, n=4)
            tube(part, 'kosc', [c0 + V((-sx * 0.25, -0.8, -0.62)), c0 + V((sx * 0.35, 0.1, -0.6)), c0 + V((sx * 0.6, 0.9, -0.35))],
                 lambda t: 0.22, n=4)
            for k in range(4):
                y = -3.05 + k * 0.42
                box(part, 'kosc', (sx * 0.52, y, -0.98), (0.2, 0.26, 0.42))
            if tusks:
                L, curl = tusks
                P = [V((sx * (0.72 + curl * math.sin(t * 2.2)), -2.5 - L * 0.75 * math.sin(t * 1.9), -0.55 + L * (0.62 * t * t - 0.22 * t)))
                     for t in [i / 7 for i in range(8)]]
                tube(part, 'kosc', P, lambda t: 0.36 * (1 - t) ** 0.6 + 0.04, n=6)
            if horns:
                P = [V((sx * (1.3 + horns * 1.05 * t), 0.35 - 0.8 * t * t, 1.0 + 1.5 * math.sin(t * 2.0) - 1.0 * t + 1.5 * t ** 3))
                     for t in [i / 6 for i in range(7)]]
                tube(part, 'kosc2', P, lambda t: 0.52 * (1 - t) ** 0.8 + 0.05, n=6)


# ------------------------------------------------------------------------------------------------- the mud
def mud_pad(name, c, rx, ry, seed, top, n=26, dent=0.13, cyls=()):
    """Trodden mud lying over the terrain's own pad: a flat top, a wet rim going down under the ground."""
    pts = []
    for k in range(n):
        a = TAU * k / n
        f = 1 + dent * noise.noise(V((math.cos(a) * 1.7, math.sin(a) * 1.7, seed))) * 1.6
        pts.append((rx * f * math.cos(a), ry * f * math.sin(a)))
    ring = lambda s, z: [V((c[0] + x * s, c[1] + y * s, z)) for x, y in pts]
    r2, r1, r0 = ring(1.0, top), ring(1.045, top - 0.3), ring(1.2, -1.6)
    for k in range(n):
        k2 = (k + 1) % n
        poly(name, 'bloto2', [r0[k], r0[k2], r1[k2], r1[k]])
        poly(name, 'bloto2', [r1[k], r1[k2], r2[k2], r2[k]])
        poly(name, 'bloto', [r2[k], r2[k2], V((c[0], c[1], top))])
    for x, y, r in cyls:
        SOLIDS.append(('cyl', (x, y), r, (-1.6, top)))


def puddle(x, y, rx, ry, seed, z, mat='kaluza', yaw=0.0, n=9):
    rr = random.Random(seed)
    with at(x, y, z, yaw):
        pts = [V((rx * rr.uniform(0.75, 1.15) * math.cos(TAU * k / n), ry * rr.uniform(0.75, 1.15) * math.sin(TAU * k / n), 0.1)) for k in range(n)]
        out = [V((p.x * 1.16, p.y * 1.16, 0.05)) for p in pts]
        poly('Kaluze', mat, pts)
        if mat == 'kaluza':
            for k in range(n):
                k2 = (k + 1) % n
                poly('Kaluze', 'bloto2', [V((out[k].x * 1.12, out[k].y * 1.12, -0.1)), V((out[k2].x * 1.12, out[k2].y * 1.12, -0.1)),
                                          out[k2] + Z * 0.13, out[k] + Z * 0.13])
                poly('Kaluze', 'bloto2', [out[k] + Z * 0.13, out[k2] + Z * 0.13, pts[k2], pts[k]])


def footprint(x, y, yaw, z, s=1.0):
    """A troll's print: a sole and three toes, pressed dark into the mud."""
    with at(x, y, z + 0.07, yaw, scale=s):
        poly('Kaluze', 'bloto2', [V((0.55 * math.cos(TAU * k / 7), 0.95 * math.sin(TAU * k / 7), 0)) for k in range(7)])
        for k in (-1, 0, 1):
            poly('Kaluze', 'bloto2', [V((k * 0.52 + 0.25 * math.cos(TAU * j / 5), 1.35 - 0.12 * abs(k) + 0.34 * math.sin(TAU * j / 5), 0))
                                      for j in range(5)])


def ground():
    mud_pad('Wyspa', (0.0, -3.0), 25.0, 16.5, 1.0, MUD, n=30, cyls=((-11, -3, 13.5), (0, -3, 16.0), (11, -3, 13.5)))
    mud_pad('Wyspa', (PLAZA[0], -38.6), 19.5, 18.2, 2.0, MUD - 0.06, cyls=((PLAZA[0], -38.6, 18.2), (8.6, -50.0, 7.0), (-8.6, -50.0, 7.0)))
    mud_pad('Wyspa', (-33.6, -45.8), 17.6, 15.6, 5.0, MUD - 0.12, cyls=((-33.6, -45.8, 16.2),))
    mud_pad('Wyspa', (0.0, -58.5), 10.6, 6.5, 7.0, MUD - 0.18, n=16, cyls=((-4.5, -58.5, 6.0), (4.5, -58.5, 6.0)))
    p, i, e = MUD - 0.06, MUD, MUD - 0.12
    for k, (x, y, rx, ry, z, yaw) in enumerate(((11.4, -40.5, 3.0, 1.7, p, 70), 
                                                (-8.4, -45.5, 1.8, 1.2, p, 40), (-26.5, -40.0, 2.3, 1.4, e, 15), 
                                                (11, -11.5, 2.2, 1.3, i, 30), (-19.0, -3.0, 1.9, 1.3, i, 80))):
        puddle(x, y, rx, ry, 40 + k, z, yaw=yaw)
    for k, (x, y, yaw) in enumerate(((-9, -36, 75), (-12.6, -37.8, 80), (-16, -38.2, 95), (-20.2, -40.2, 85), (-23.4, -43.2, 100),
                                     (-27.4, -44.2, 95), (8, -34, -30), (9.6, -31, -20), (-10.5, -21, 15), (-9.0, -17.4, 8))):
        footprint(x, y, yaw, (MUD if y > -21 else p) if x > -20 else e, 0.95)


# ------------------------------------------------------------------------------------------------- boardwalks
def boardwalk(part, pts, w, seed, post=7.5, solid=True, sunk=False, tall=0.4, broken=()):
    """A trolls' boardwalk along pts (their z: the walked top): whole trunks, split logs and planks of every thickness across
    two stringers, posts leaning in the bog. `sunk`: laid in the mud, no posts. `broken`: shares of the way with a log gone."""
    rr = random.Random(seed)
    pts = [V(p) for p in pts]
    for a, b in zip(pts[:-1], pts[1:]):
        L = V((b.x - a.x, b.y - a.y, 0)).length
        f = V((b.x - a.x, b.y - a.y, 0)) / L
        s = V((-f.y, f.x, 0))
        d = 0.0
        while d < L - 0.2:
            kind = rr.random()
            r = rr.uniform(0.5, 0.92) if kind < 0.66 else rr.uniform(0.75, 1.15)
            t = (d + r) / L
            d += 2 * r * 0.96 + rr.uniform(0.0, 0.14)
            if t > 1.02 or any(abs(t - q) < 0.03 for q in broken):
                continue
            p = a.lerp(b, t) + Z * rr.uniform(-0.16, 0.06)
            ss = (s + f * rr.uniform(-0.11, 0.11)).normalized()
            o0, o1 = w / 2 + rr.uniform(-0.6, 1.1), w / 2 + rr.uniform(-0.6, 1.1)
            tip = Z * rr.uniform(-0.12, 0.12)
            if kind < 0.66:
                q = p - Z * r * 0.94
                log(part, q - ss * o0 - tip, q + ss * o1 + tip, r, mat=rr.choice(('kora', 'kora2', 'kladka', 'szary', 'kora')), n=6 if r > 0.84 else 5,
                    jit=0.07, r2=r * rr.uniform(0.8, 1.05), rng=rr)
            else:   # a split half-log, its flat side up
                h = rr.uniform(0.45, 0.7)
                for (y0, y1) in ((-o0, o1),):
                    e0, e1 = p + ss * y0 - tip, p + ss * y1 + tip
                    fl = f * r * 0.97
                    m = rr.choice(('kladka', 'kladka', 'szary'))
                    A = [e0 - fl, e0 + fl, e1 + fl, e1 - fl]
                    B = [e0 - fl * 0.6 - Z * h, e0 + fl * 0.6 - Z * h, e1 + fl * 0.6 - Z * h, e1 - fl * 0.6 - Z * h]
                    face(part, m, A, (0, 0, 1))
                    face(part, 'kora2', B, (0, 0, -1))
                    face(part, 'kora2', [A[1], A[2], B[2], B[1]], f)
                    face(part, 'kora2', [A[0], A[3], B[3], B[0]], -f)
                    face(part, 'czolo', [A[0], A[1], B[1], B[0]], -ss)
                    face(part, 'czolo', [A[2], A[3], B[3], B[2]], ss)
        if solid:
            sway(a, b, w / 2 + 0.1)
        if sunk:
            continue
        for sg in (-1, 1):
            o = s * sg * (w / 2 - 0.9) - Z * 1.25
            log(part, a + o - f * 0.5, b + o + f * 0.5, 0.62, mat='belki', n=4, rng=rr)
        m = max(1, round(L / post))
        for i in range(m + 1):
            if i == m and b is not pts[-1]:
                continue
            p = a.lerp(b, i / m)
            for sg in (-1, 1):
                q = p + s * sg * (w / 2 + 0.35)
                up = rr.uniform(1.6, 3.6) if rr.random() < tall else -0.5
                r = rr.uniform(0.62, 0.95)
                lean = V((rr.uniform(-0.6, 0.6), rr.uniform(-0.6, 0.6), 0))
                log(part, V((q.x, q.y, -3.0)) - lean, q + Z * up + lean * 0.4, r, mat='pal', n=5, r2=r * 0.85, jit=0.12, rng=rr)
                if up > 0:
                    if solid:
                        scyl(q.x, q.y, 0.7, p.z - 0.5, p.z + up)
                    c = q + Z * up * 0.55 + lean * 0.2
                    lathe(part, [(r * 1.12, -0.35), (r * 1.2, 0), (r * 1.12, 0.35)], c, 6, lambda i: 'rzemien')
                    if rr.random() < 0.4:
                        rock(part, q + Z * (up + 0.35) + lean * 0.4, (0.8, 0.7, 0.55), int(q.x * 13 + q.y), top=None, side='kosc', sub=0)


def deck_pt(c, r, zf, toward):
    d = V((toward[0] - c.x, toward[1] - c.y, 0)).normalized()
    p = V((c.x, c.y, zf)) + d * (r + 1.0)
    return (p.x, p.y, p.z)


def build_walkways():
    # the trunk road through the plaza, laid in the mud, and up onto the island
    boardwalk('Kladka_Wejscie', [(0.0, -58.5, MUD + 0.3), (-0.7, -40.0, MUD + 0.36), (-0.9, -17.5, MUD + 0.34)], 9.0, 11, sunk=True)
    # raised over the water: west to the scrap shack, east to the sunken hut
    boardwalk('Kladka_F', [(-15.5, -28.0, MUD + 0.1), (-24.5, -26.6, 2.9), deck_pt(F_C, F_R, F_F, (-24, -26))], 6.6, 16)
    boardwalk('Kladka_G', [(14.8, -44.5, MUD + 0.1), (20.5, -43.4, 2.4), (30.6, -38.2, 0.9)], 6.6, 17, broken=(0.62,))
    boardwalk('Kladka_FB', [deck_pt(F_C, F_R, F_F, (-40, 0)), (-40.8, -7.0, 5.8), deck_pt(B_C, B_R, B_F, (-41, -10))], 6.0, 18, post=5.5)
    boardwalk('Kladka_A', [(0.0, 9.5, MUD + 0.1), (0.0, 16.6, A_F)], 8.4, 12, post=5.0)
    boardwalk('Kladka_C', [(20.0, -5.0, MUD + 0.1), (25.0, -4.2, 3.2), deck_pt(C_C, C_R, C_F, (0, -3))], 6.8, 13, post=5.0)
    boardwalk('Kladka_AE', [(8.2, 18.4, A_F), (17.0, 17.2, A_F + 0.2), deck_pt(E_C, E_R, E_F, (15, 16))], 6.0, 14)
    boardwalk('Kladka_EC', [deck_pt(E_C, E_R, E_F, (39, 0)), deck_pt(C_C, C_R, C_F, (36, 30))], 6.0, 19)
    boardwalk('Kladka_B', [deck_pt(B_C, B_R, B_F, (0, -1)), (-20.4, 1.0, MUD + 0.1)], 6.2, 15, post=4.5)
    boardwalk('Kladka_BD', [deck_pt(B_C, B_R, B_F, (-30, 33)), deck_pt(D_C, D_R, D_F, (-38, 6))], 6.0, 20)
    boardwalk('Kladka_D', [deck_pt(D_C, D_R, D_F, (-18, 15)), (-20.0, 15.8, 3.6), (-15.5, 8.4, MUD + 0.1)], 6.4, 21, post=5.0)


def torch(base, h, seed, solid=True):
    rr = random.Random(seed)
    base = V(base)
    top = base + V((rr.uniform(-0.5, 0.5), rr.uniform(-0.5, 0.5), h))
    log('Pochodnie', base - Z, top, 0.5, mat='kora2', n=5, r2=0.36, rng=rr)
    lathe('Pochodnie', [(0.3, -0.5), (0.85, 0.5), (0.7, 0.55)], top, 5, lambda i: 'rdza')
    tube('Pochodnie', 'plomien', [top + Z * 0.3, top + V((0.1, 0, 1.3)), top + V((0.25, 0.1, 2.5))], lambda t: 0.7 * (1 - t) + 0.03, n=5)
    tube('Pochodnie', 'ogien', [top + V((0.1, -0.3, 0.4)), top + V((0.05, -0.35, 1.5))], lambda t: 0.4 * (1 - t) + 0.02, n=4)
    light(top + Z * 1.4, 'fire', 18, 1.3)
    if solid:
        scyl(base.x, base.y, 0.55, base.z - 0.5, base.z + h)


def build_torches():
    for k, (x, y, z, h) in enumerate(((-11.6, -52.0, MUD, 4.6), (11.6, -52.0, MUD, 4.8), (-7.2, 17.0, A_F, 4.4), (17.0, -24.5, 0.4, 5.6),
                                      (-20.4, -21.6, 0.6, 5.4), (-30.8, -0.4, B_F, 4.2), (32.6, -8.8, C_F, 4.0), (-20.9, 30.7, D_F, 4.0),
                                      (30.7, 21.0, E_F, 4.0), (-33.3, -19.4, F_F, 3.8))):
        torch((x, y, z), h, 600 + k)


# ------------------------------------------------------------------------------------------------- parts of the huts
def stilt(part, x, y, top, seed, r=1.05, depth=-3.0):
    """A fat crooked trunk from the bog up to a floor (world heights), moss round it at the water."""
    rr = random.Random(seed)
    a = V((x + rr.uniform(-1.3, 1.3), y + rr.uniform(-1.3, 1.3), depth))
    b = V((x, y, top))
    log(part, a, b, r * 1.15, mat='pal', end='czolo', n=5, r2=r * 0.9, seg=2, bend=0.5, jit=0.12, rng=rr)
    m = a.lerp(b, (0.1 - depth) / (top - depth))
    lathe(part, [(r * 1.5, -0.3), (r * 1.0, 1.3)], m, 6, lambda i: 'mech')
    scyl(m.x, m.y, 1.0, -2.0, top)


def platform(part, r, seed, n=9, rim=0.7):
    """A ragged round floor of a hut in its own frame (the top at 0): a deck, fat rim logs, joists."""
    rr = random.Random(seed)
    P = [V((r * rr.uniform(0.97, 1.1) * math.cos(TAU * (k + 0.5) / n), r * rr.uniform(0.97, 1.1) * math.sin(TAU * (k + 0.5) / n), 0)) for k in range(n)]
    poly(part, 'kladka', P)
    poly(part, 'belki', [p - Z * 0.8 for p in P][::-1])
    for k in range(n):
        a, b = P[k], P[(k + 1) % n]
        d = (b - a).normalized()
        log(part, a - d * rr.uniform(0.3, 1.2) - Z * 0.5, b + d * rr.uniform(0.3, 1.2) - Z * 0.5, rim * rr.uniform(0.85, 1.2),
            mat=rr.choice(('kora', 'kora2', 'szary')), n=6, rng=rr)
    for a in (0.4, 1.5, 2.5):
        d = V((math.cos(a), math.sin(a), 0)) * (r - 0.4)
        log(part, -d - Z * 1.35, d - Z * 1.35, 0.6, mat='belki', n=4, rng=rr)


def doorway(part, y0, w, h, seed, glow='wnetrze', depth=2.6, posts='kora2', curtain='skora', lamp=True):
    """A door in the frame's -y side at y = -y0: crooked posts, a lintel, a dark recess with the fire's glow at its end and
    a hide drawn half across."""
    rr = random.Random(seed)
    x = w / 2
    a, b = -y0 - 0.2, -y0 + depth
    face(part, glow, [V((-x, b, 0)), V((x, b, 0)), V((x, b, h)), V((-x, b, h))], (0, -1, 0))
    for sx in (-1, 1):
        face(part, 'spod', [V((sx * x, a, 0)), V((sx * x, b, 0)), V((sx * x, b, h)), V((sx * x, a, h))], (-sx, 0, 0))
        log(part, (sx * (x + 0.35) + rr.uniform(-0.3, 0.3), a - 0.3, -0.5), (sx * (x + 0.25) + rr.uniform(-0.3, 0.3), a - 0.35, h + 1.2), 0.85,
            mat=posts, n=6, r2=0.7, rng=rr)
    face(part, 'spod', [V((-x, a, h)), V((x, a, h)), V((x, b, h)), V((-x, b, h))], (0, 0, -1))
    log(part, (-x - 1.9, a - 0.5, h + 0.5 + rr.uniform(-0.4, 0.4)), (x + 1.8, a - 0.5, h + 0.5 + rr.uniform(-0.4, 0.4)), 0.95, mat='kora', n=6, rng=rr)
    if lamp:
        light((0, a - 1.0, h * 0.55), 'lamp', 20, 1.0)
    if curtain:
        sg = rr.choice((-1, 1))
        G4 = []
        for j in range(4):
            zz = h - 0.1 - j * (h - 0.9) / 3
            half = 0.62
            G4.append([V((sg * (x - w * half * i / 3), a - 0.55 - 0.3 * (i % 2), zz + (rr.uniform(-0.5, 0.2) if j == 3 else 0))) for i in range(4)])
        for j in range(3):
            for i in range(3):
                q = [G4[j][i], G4[j][i + 1], G4[j + 1][i + 1], G4[j + 1][i]]
                face(part, curtain, q, (0, -1, 0))
                face(part, 'skora3', [p + V((0, 0.12, 0)) for p in q], (0, 1, 0))


def stakes(part, r, h, door_w, seed, r_top=None, rad=0.8, mats=('kora4', 'kora2', 'kora4', 'szary'), skip=(), jit=1.0):
    """A wall of stakes round the frame's middle, the door open at -y; a dark lining behind the chinks."""
    rr = random.Random(seed)
    r_top = r_top or r
    n = int(TAU * r / (rad * 1.9))
    off = lambda a: abs(math.atan2(math.sin(a + math.pi / 2), math.cos(a + math.pi / 2)))
    for k in range(n):
        a = TAU * (k + 0.5) / n
        if off(a) * r < door_w / 2 + 0.7:
            continue
        d = V((math.cos(a), math.sin(a), 0))
        log(part, d * r - Z * 0.5, d * r_top + Z * (h + rr.uniform(-0.3, jit)), rad * rr.uniform(0.88, 1.2), mat=rr.choice(mats), n=5,
            r2=rad * rr.uniform(0.75, 1.0), rng=rr)
    m = 14
    for k in range(m):
        a0, a1 = TAU * k / m, TAU * (k + 1) / m
        if off((a0 + a1) / 2) * r < door_w / 2 + 0.6:
            continue
        q0, q1 = r - 0.45, r_top - 0.45
        poly(part, 'spod', [V((q0 * math.cos(a0), q0 * math.sin(a0), 0)), V((q0 * math.cos(a1), q0 * math.sin(a1), 0)),
                            V((q1 * math.cos(a1), q1 * math.sin(a1), h)), V((q1 * math.cos(a0), q1 * math.sin(a0), h))])


def round_patch(part, r, a, z, w, h, mat, seed, stitch=True):
    d = V((math.cos(a), math.sin(a), 0))
    patch(part, d * r + Z * z, d, w, h, mat, seed, th=0.45, stitch=stitch)


def tier(part, mat, lo, r0, hi, r1, seed, n=14, th=0.8, rag=0.7, sq=1.0, under=None):
    """One course of a round roof: a ragged skirt from the ring `hi` (radius r1) down and out to `lo` (r0), its thick lip and
    its underside."""
    rr = random.Random(seed)
    lo, hi = V(lo), V(hi)
    A, B, C2 = [], [], []
    for k in range(n):
        a = TAU * (k + 0.5 * (seed % 2)) / n
        c, s = math.cos(a), math.sin(a) * sq
        j = rr.uniform(-rag, rag * 0.6)
        A.append(lo + V(((r0 + j) * c, (r0 + j) * s, rr.uniform(-0.35, 0.25) - j * 0.35)))
        B.append(hi + V((r1 * c, r1 * s, 0)))
        C2.append(A[-1] + V((-0.35 * c, -0.35 * s, -th)))
    for k in range(n):
        k2 = (k + 1) % n
        poly(part, mat if (k * 7 + seed) % 5 else ('mech2' if mat == 'mech' else 'mech'), [A[k], A[k2], B[k2], B[k]])
        poly(part, 'strzecha2' if mat != 'strzecha2' else 'spod', [C2[k], C2[k2], A[k2], A[k]])
    if under:
        r, z = under
        I = [V((lo.x, lo.y, 0)) + V((r * math.cos(TAU * (k + 0.5 * (seed % 2)) / n), r * sq * math.sin(TAU * (k + 0.5 * (seed % 2)) / n), z)) for k in range(n)]
        for k in range(n):
            k2 = (k + 1) % n
            poly(part, 'spod', [I[k], I[k2], C2[k2], C2[k]])
    return A


def gable_roof(part, x0, x1, ridge_y, z_r, front, back, seed, sag=1.0, nx=7, courses=3, mats=('mech', 'strzecha', 'strzecha2'), th=0.9, moss=10, skew=0.0):
    """A sagging roof with its ridge along x at (ridge_y, z_r); `front`, `back`: (y, z) of the eaves. Thick ragged courses."""
    rr = random.Random(seed)
    ridge = lambda u: z_r - sag * math.sin(math.pi * u) + skew * (u - 0.5)
    for side, (ye, ze) in ((-1, front), (1, back)):
        def pt(u, t, up=0.0):
            x = x0 + (x1 - x0) * u
            zz = ridge(u) * t + (ze - sag * 0.55 * math.sin(math.pi * u) + skew * (u - 0.5)) * (1 - t)
            return V((x, ye + (ridge_y - ye) * t, zz + up - 0.35 * math.sin(math.pi * t)))
        for c in range(courses):
            lip = th if c == 0 else th * 2.3   # (an upper course's lip reaches down into the one under it: no gap)
            t0, t1 = c / courses, min(1.0, (c + 1.12) / courses)
            lo = [pt(i / nx, max(0, t0 + rr.uniform(-0.05, 0.05) * (c > 0)), th) + V((rr.uniform(-0.5, 0.5) if i in (0, nx) else 0,
                  side * rr.uniform(-0.2, 0.75), rr.uniform(-0.4, 0.05))) for i in range(nx + 1)]
            hi = [pt(i / nx, t1, 0.0 if c < courses - 1 else th * 0.6) for i in range(nx + 1)]
            for i in range(nx):
                m = mats[(c + (rr.random() < 0.3)) % len(mats)]
                face(part, m, [lo[i], lo[i + 1], hi[i + 1], hi[i]], (0, side * 0.5, 1))
                face(part, 'strzecha2' if m != 'strzecha2' else 'spod', [lo[i], lo[i + 1], lo[i + 1] - Z * lip, lo[i] - Z * lip], (0, side, 0))
            for i, sx in ((0, -1), (nx, 1)):
                face(part, 'strzecha2', [lo[i], hi[i], hi[i] - Z * th, lo[i] - Z * lip], (sx, 0, 0))
            if c == 0:
                for i in range(nx):
                    face(part, 'spod', [lo[i] - Z * th, lo[i + 1] - Z * th, pt((i + 1) / nx, 1.0, -0.5), pt(i / nx, 1.0, -0.5)], (0, side * 0.5, -1))
        for k in range(moss // 2):   # cushions of moss
            q = pt(rr.uniform(0.08, 0.92), rr.uniform(0.12, 0.9), th * 0.55)
            rock(part, q, (rr.uniform(0.9, 1.9), rr.uniform(0.8, 1.5), rr.uniform(0.4, 0.7)), seed * 31 + k + side, top=None,
                 side=rr.choice(('mech2', 'mech')), sub=0)
    P = [V((x0 - 0.9 + (x1 - x0 + 1.8) * t, ridge_y, ridge(t) + th * 0.75)) for t in [i / 5 for i in range(6)]]
    tube(part, 'kora2', P, lambda t: 0.72, n=6, end='czolo')
    return ridge


def smoke(p):
    SMOKE.append(world(p))


# ------------------------------------------------------------------------------------------------- the chief's hall (A)
def hall():
    W, D, zf = A_W, A_D, A_F
    rr = random.Random(41)
    N = 'Chata_A'
    for i, x in enumerate((-11, -4, 4, 11)):
        for j, y in enumerate((-7, 0.5, 7)):
            if j == 1:
                continue
            stilt(N, A_C.x + x, A_C.y + y, zf - 1.2, 500 + i * 3 + j, r=1.2)
    for x in (-7.0, 7.0):
        stilt(N, A_C.x + x, A_C.y - 12.0, zf - 1.0, 520 + int(x))
    with at(A_C.x, A_C.y, zf):
        x0, x1, y0, y1 = -W / 2, W / 2, -D / 2, D / 2
        for y in (y0 + 0.5, 0, y1 - 0.5):
            log(N, (x0 - 1.8, y, -1.4), (x1 + 1.8, y, -1.4), 0.7, mat='belki', n=4, rng=rr)
        for x in (-7, 7):
            log(N, (x, y0 - 6.4, -1.3), (x, y0, -1.3), 0.7, mat='belki', n=4, rng=rr)
        box(N, 'belki', (0, 0, -0.6), (W + 2, D + 2, 0.8))
        x = -8.4   # the porch of split trunks, all uneven
        while x < 8.2:
            w = rr.uniform(1.2, 2.2)
            log(N, (x + w / 2, y0 - 6.3 - rr.uniform(0, 1.2), -w * 0.42), (x + w / 2, y0 + 0.2, -w * 0.42), w / 2, mat=rr.choice(('kladka', 'kora', 'szary')),
                n=5, jit=0.05, rng=rr)
            x += w * 0.97
        # walls of whole trunks, each its own girth, the ends jutting out
        z, k, top = 0.0, 0, 11.4
        while z < top:
            r = rr.uniform(0.85, 1.25)
            z += r
            for y, front in ((y0, True), (y1, False)):
                a, b = x0 - rr.uniform(1.0, 2.6), x1 + rr.uniform(1.0, 2.6)
                segs = [(a, -3.2), (3.2, b)] if front and z < 10.2 else [(a, b)]
                if front and 5.0 < z < 8.4:
                    segs = [(a, -3.2), (3.2, 6.6), (9.4, b)]
                for s0, s1 in segs:
                    log(N, (s0, y, z), (s1, y, z), r, mat=rr.choice(('kora3', 'kora2', 'kora3', 'szary')), n=5, jit=0.06, rng=rr)
            for x in (x0, x1):
                log(N, (x, y0 - rr.uniform(0.9, 2.0), z + r * 0.8), (x, y1 + rr.uniform(0.9, 2.0), z + r * 0.8), r, mat=rr.choice(('kora3', 'kora2')), n=5,
                    jit=0.06, rng=rr)
            z += r * 0.88
            k += 1
        zt = z
        # the gables: a lining and shortening trunks before it
        for sx, x in ((-1, x0), (1, x1)):
            face(N, 'spod', [V((x, y0, zt - 1)), V((x, y1, zt - 1)), V((x, 0, zt + 8.6))], (sx, 0, 0))
            zz = zt
            while zz < zt + 7.4:
                half = (D / 2 + 0.2) * (1 - (zz - zt) / 9.0)
                log(N, (x, -half, zz), (x, half, zz), 0.85, mat=rr.choice(('kora3', 'kora2')), n=5, rng=rr)
                zz += 1.55
        # the smoky window
        face(N, 'wnetrze', [V((6.4, y0 + 0.7, 4.4)), V((9.6, y0 + 0.7, 4.4)), V((9.6, y0 + 0.7, 9.0)), V((6.4, y0 + 0.7, 9.0))], (0, -1, 0))
        for x in (6.6, 8.0, 9.4):
            log(N, (x + rr.uniform(-0.2, 0.2), y0 - 0.5, 4.3), (x + rr.uniform(-0.2, 0.2), y0 - 0.4, 9.0), 0.24, mat='kosc2', end='kosc2', n=4, rng=rr)
        doorway(N, -y0 + 0.4, 6.2, 10.0, 42, depth=3.0)
        patch(N, (-8.0, y0 - 1.0, 6.4), (0, -1, 0), 5.6, 6.4, 'skora', 43)
        disc(N, (-5.2, y0 - 1.3, 3.0), (0.15, -1, 0.15), 1.7, 44)
        patch(N, (x1 + 1.1, 1.5, 6), (1, 0, 0), 6, 5, 'skora2', 45)
        patch(N, (x0 - 1.1, -2, 6.5), (-1, 0, 0), 5.5, 5.5, 'skora2', 46)
        # two great tusks standing at the door, their tips under the eaves; the beast's skull over it, on two beams out of the
        # thatch, roped back to the ridge
        for sx in (-1, 1):
            tusk(N, (sx * 5.0, y0 - 1.9, -0.2), (sx, -0.35), 10.0, 2.4, 0.95, seg=7, solid=0.9)
        gable_roof(N, x0 - 4.4, x1 + 4.4, 0.0, zt + 9.6, (y0 - 4.6, zt - 1.6), (y1 + 4.2, zt - 1.6), 47, sag=2.3, nx=8, moss=14)
        beast_skull(N, (0, y0 - 5.4, zt + 2.4), 0, 1.75, horns=3.1)
        for sx in (-1, 1):
            log(N, (sx * 1.25, y0 + 0.6, zt + 0.95), (sx * 1.0, y0 - 8.4, zt + 0.5), 0.62, mat='szary', n=5, jit=0.04, rng=random.Random(4100 + sx))
            tube(N, 'rzemien', [(sx * 2.3, y0 - 4.6, zt + 4.6), (sx * 3.0, y0 - 1.0, zt + 5.6), (sx * 3.8, -0.4, zt + 8.6)], lambda t: 0.2, n=4)
        log(N, (-2.6, y0 - 6.3, zt + 0.95), (2.6, y0 - 6.3, zt + 0.95), 0.42, mat='kora2', n=5, jit=0.04, rng=random.Random(4103))
        for sx in (-1, 1):   # tusks at the ridge's ends, bowed out like horns
            with at(sx * (x1 + 4.2), 0, zt + 9.4):
                tusk(N, (0, 0, -0.4), (sx, 0), 6.0, 2.0, 0.6, mat='kosc2', n=5, seg=5)
        # the smoke hole under a slab of bark
        for a in (0.4, 2.0, 3.5, 5.1):
            log(N, (-5 + 1.4 * math.cos(a), 1.3 * math.sin(a), zt + 7.0), (-5 + 1.5 * math.cos(a), 1.4 * math.sin(a), zt + 11.0), 0.28, n=4, rng=rr)
        tier(N, 'mech', (-5, 0, zt + 10.4), 2.7, (-5, 0, zt + 12.0), 0.4, 48, n=7, th=0.5, rag=0.4, under=(0.3, zt + 10.8))
        smoke((-5, 0, zt + 11.4))
        for k, x in enumerate((9.8,)):
            chime(N, (x, y0 - 4.3, zt - 1.4), 1.6, 49 + k)
        sbox(0, 0, W / 2 + 1.2, D / 2 + 1.0, -0.4, 21.0)
        sbox(0, 0, W / 2 + 1.4, D / 2 + 1.4, -1.1, 0.0)
        sbox(0, y0 - 3.2, 8.5, 3.5, -1.1, 0.0)


# ------------------------------------------------------------------------------------------------- the crooked hat tower (B)
def hat_tower():
    N, r, zf = 'Chata_B', B_R, B_F
    for k in range(6):
        a = TAU * k / 6 + 0.25
        stilt(N, B_C.x + r * 0.82 * math.cos(a), B_C.y + r * 0.82 * math.sin(a), zf - 1.2, 200 + k, r=1.15)
    for k in (0, 2, 4):
        a, b = TAU * k / 6 + 0.25, TAU * (k + 1) / 6 + 0.25
        log(N, (B_C.x + r * 0.84 * math.cos(a), B_C.y + r * 0.84 * math.sin(a), 1.0), (B_C.x + r * 0.84 * math.cos(b), B_C.y + r * 0.84 * math.sin(b), zf - 2.4),
            0.45, mat='belki', n=5)
    with at(B_C.x, B_C.y, zf, 78.0):
        platform(N, r + 1.5, 201)
        scyl(0, 0, r + 1.5, -1.0, 0.0)
    # the tower leans out towards the village
    with at(B_C.x, B_C.y, zf, 78.0, lean=(3.5, 4.0)):
        stakes(N, r, 11.0, 5.6, 202, r_top=r * 0.84, jit=1.6)
        doorway(N, r + 0.3, 5.2, 8.6, 203, posts='kosc2')
        for a, z, w, h, m in ((0.5, 5.0, 5.0, 6.0, 'skora'), (1.7, 6.5, 4.5, 5.0, 'skora2'), (2.7, 4.0, 5.5, 5.0, 'skora3'), (3.6, 7.0, 4.0, 4.0, 'skora')):
            round_patch(N, r * 0.93 + 0.6, a, z, w, h, m, int(a * 100))
        disc(N, (-(r + 0.4) * 0.76, -(r + 0.4) * 0.6, 6.2), (-0.78, -0.6, 0.1), 1.8, 205, mat='szmata', boss='rdza')
        # belts of rope and a crooked balcony ring under the roof
        for z, rad in ((3.0, r + 0.75), (9.2, r * 0.88 + 0.8)):
            P = [V((rad * math.cos(a), rad * math.sin(a), z + 0.25 * math.sin(a * 3))) for a in [-1.05 + 5.24 * i / 12 for i in range(13)]]
            tube(N, 'rzemien', P, lambda t: 0.2, n=4)
        # the hat: five ragged courses bending over to a drooping tip
        cs = ((0, 0, 9.8), (0.2, -0.5, 13.4), (0.7, -1.7, 17.0), (1.6, -4.0, 20.6), (2.9, -7.2, 23.4), (4.4, -10.8, 24.6))
        rs = (12.6, 9.4, 6.9, 4.7, 2.9)
        for i, m in enumerate(('mech', 'strzecha', 'mech', 'strzecha2', 'mech')):
            tier(N, m, cs[i], rs[i], (cs[i + 1][0], cs[i + 1][1], cs[i + 1][2] + 0.5), rs[i + 1] * 0.72 if i < 4 else 0.35, 210 + i,
                 n=(15, 13, 11, 9, 7)[i], th=1.0, rag=1.0 - 0.15 * i, under=(r * 0.8, 10.6) if i == 0 else (rs[i] * 0.55, cs[i][2] + 0.6))
        tube(N, 'strzecha2', [V(cs[5]) + V((-0.3, 0.8, 0.1)), V((4.9, -12.6, 24.0)), V((5.3, -13.6, 22.2))], lambda t: 0.62 * (1 - t) + 0.14, n=5)
        chime(N, (5.3, -13.6, 22.4), 1.4, 214, strands=3)
        for k in range(8):   # a fringe of tusks under the eaves
            a = TAU * (k + 0.5) / 9 + 0.3
            p = V((11.4 * math.cos(a), 11.4 * math.sin(a), 9.6))
            tube(N, 'kosc', [p + Z * 0.4, p + V((0.4 * math.cos(a), 0.4 * math.sin(a), -1.4)), p + V((-0.2 * math.cos(a), -0.2 * math.sin(a), -2.8))],
                 lambda t: 0.36 * (1 - t) + 0.05, n=4)
        for k, a in enumerate((0.9, 2.3, 5.3)):   # poles sticking through the thatch
            d = V((math.cos(a), math.sin(a), 0))
            log(N, d * 6.0 + Z * 12.4, d * 13.6 + Z * 8.4, 0.42, mat='kora2', n=5)
        # the smoke comes out of the side of the hat by a clay pipe
        log(N, (-3.2, 2.0, 15.0), (-5.4, 3.2, 20.4), 0.95, mat='kamien2', end='oczodol', n=7, r2=0.8)
        smoke((-5.4, 3.2, 21.0))
        scyl(0, 0, r + 0.4, 0.0, 11.0)
        scyl(1, 0, 9.0, 11.0, 17.0)


# ------------------------------------------------------------------------------------------------- the hut round the dead tree (C)
def tree_hut():
    N, r, zf = 'Chata_C', C_R, C_F
    rr = random.Random(300)
    for k in range(6):
        a = TAU * k / 6 + 0.5
        if k in (1, 2):
            continue
        stilt(N, C_C.x + r * 0.85 * math.cos(a), C_C.y + r * 0.85 * math.sin(a), zf - 1.2, 300 + k, r=1.1)
    # the tree: a huge dead trunk out of the bog, through the floor and the roof
    T0 = V((C_C.x + 2.2, C_C.y + 1.4, 0))
    trunk = [T0 + V(p) for p in ((0.6, 0.4, -3.2), (0.3, 0.2, 1.0), (0, 0, 6), (-0.6, 0.3, 12), (-0.2, 0.8, 18), (1.0, 0.6, 24), (0.6, -0.4, 30), (-1.2, -1.0, 35), (-2.6, -0.8, 39))]
    rad = (5.0, 3.9, 3.3, 3.0, 2.7, 2.2, 1.6, 0.9, 0.2)
    tube(N, 'szary', trunk, lambda t: rad[round(t * 8)], n=8)
    for k in range(7):
        a = TAU * k / 7 + 0.2
        d = V((math.cos(a), math.sin(a), 0))
        root(N, T0 + d * 2.4 + Z * rr.uniform(2.4, 4.4), T0 + d * rr.uniform(8.5, 11.5) - Z * 2.2, 0.9, 1.25, 310 + k)
    limbs = []
    for k, (i, a, L, up) in enumerate(((4, 3.4, 11, 5.5), (5, 0.4, 11, 4.0), (5, 5.2, 9, 5.5), (6, 2.0, 8.5, 4.5), (6, 3.9, 7, 5.0), (7, 0.9, 5.5, 4.0))):
        d = V((math.cos(a), math.sin(a), 0))
        s = V((-d.y, d.x, 0))
        p = trunk[i] - d * 0.8
        P = [p, p + d * L * 0.35 + Z * up * 0.3 + s * 0.8, p + d * L * 0.65 + Z * up * 0.35 - s * 0.7, p + d * L * 0.85 + Z * up * 0.8 - s * 0.2, p + d * L + Z * up * 1.25 + s * 0.5]
        tube(N, 'szary', P, lambda t: rad[i] * 0.5 * (1 - t) + 0.12, n=4)
        limbs.append(P)
        for j, (q, sg) in enumerate(((2, 1), (3, -1))):
            tube(N, 'szary', [P[q], P[q] + s * sg * 1.4 + d * 0.9 + Z * 0.8, P[q] + s * sg * 2.6 + d * 1.6 + Z * 2.6], lambda t: 0.34 * (1 - t) + 0.06, n=3)
    chime(N, limbs[0][2] - Z * 0.3, 2.4, 320)
    chime(N, limbs[0][3] - Z * 0.2, 3.4, 321)
    with at(C_C.x, C_C.y, zf, -90.0):
        platform(N, r + 1.4, 323)
        scyl(0, 0, r + 1.4, -1.0, 0.0)
        stakes(N, r, 8.6, 5.6, 324, rad=0.95, mats=('kora2', 'szary', 'kora3', 'skora3'), jit=0.6)
        doorway(N, r + 0.4, 5.4, 8.2, 325)
        for a, z, w, h, m in ((0.3, 4.6, 5.0, 5.5, 'skora2'), (2.8, 4.2, 5.0, 5.0, 'skora'), (4.0, 5.2, 3.6, 4.5, 'skora3')):
            round_patch(N, r + 0.6, a, z, w, h, m, 326 + int(a * 10))
        for k, (a, z) in enumerate(((5.5, 5.4), (5.75, 3.0))):
            disc(N, ((r + 1.2) * math.cos(a), (r + 1.2) * math.sin(a), z), (math.cos(a), math.sin(a), 0.1), 1.35, 330 + k, mat='muszla', boss=None)
        # the roof: slabs of bark from the trunk out over the walls, every one at its own height
        cx, cy = -1.4, 2.2   # the trunk in this frame
        for k in range(10):
            a, w = TAU * k / 10, 0.4
            up = 0.75 * (k % 2) + rr.uniform(-0.3, 0.4)
            out = r + rr.uniform(2.6, 4.6)
            c0, c1 = V((math.cos(a - w), math.sin(a - w), 0)), V((math.cos(a + w), math.sin(a + w), 0))
            top0, top1 = V((cx, cy, 14.4 + up)) + c0 * 2.6, V((cx, cy, 14.4 + up)) + c1 * 2.6
            lo0, lo1 = c0 * out + Z * (7.4 + up), c1 * (out + rr.uniform(-1, 1)) + Z * (7.2 + up)
            up0, up1 = top0 + (lo0 - top0) * 0.5 + Z * 0.7, top1 + (lo1 - top1) * 0.5 + Z * 0.7
            m = ('mech', 'kora2', 'mech2', 'strzecha2', 'kora')[k % 5]
            n = (c0 + c1) + Z * 1.2
            t = Z * 0.8
            for q in ([lo0, lo1, up1, up0], [up0, up1, top1, top0]):
                face(N, m, q, n)
                face(N, 'spod', [p - t for p in q], -n)
            face(N, 'kora2', [lo0, lo1, lo1 - t, lo0 - t], c0 + c1)
            for pa, pb, pc, sg in ((lo0, up0, top0, -1), (lo1, up1, top1, 1)):
                side = V((-math.sin(a), math.cos(a), 0)) * sg
                face(N, 'kora2', [pa, pb, pb - t, pa - t], side)
                face(N, 'kora2', [pb, pc, pc - t, pb - t], side)
        for k in range(6):
            a = TAU * k / 6 + 0.3
            rock(N, V((8.0 * math.cos(a), 8.0 * math.sin(a), 11.0)), (1.8, 1.4, 0.8), 340 + k, top=None, side='mech2', sub=0)
        scyl(0, 0, r + 0.5, 0.0, 9.0)
        scyl(0, 0, 8.0, 9.0, 13.0)
    # a lookout's basket on the trunk, high up
    with at(trunk[5].x - 0.2, trunk[5].y, 22.6, lean=(5, -4)):
        lathe(N, [(1.6, -1.6), (3.6, -0.4), (3.9, 1.6), (3.5, 1.6), (3.2, 0.1), (1.8, 0.0)], (0, 0, 0), 9, lambda i: ('wiklina2', 'wiklina', 'kora2', 'wiklina2', 'kladka')[i])
        for k in range(3):
            a = TAU * k / 3 + 0.8
            log(N, (3.4 * math.cos(a), 3.4 * math.sin(a), 1.0), (3.2 * math.cos(a), 3.2 * math.sin(a), 6.4), 0.25, n=4)
        tier(N, 'skora2', (0, 0, 6.0), 4.8, (0.4, 0, 8.6), 1.8, 345, n=9, th=0.35, rag=0.7, under=(1.6, 7.6))
    scyl(T0.x, T0.y, 3.0, 15.0, 30.0)
    smoke((C_C.x - 5.0, C_C.y - 3.0, zf + 13.5))
    log(N, (C_C.x - 4.0, C_C.y - 3.0, zf + 9.0), (C_C.x - 5.0, C_C.y - 3.0, zf + 13.2), 0.8, mat='kamien2', end='oczodol', n=7)


# ------------------------------------------------------------------------------------------------- the hide tent (D)
def hide_tent():
    N, r, zf = 'Chata_D', D_R, D_F
    rr = random.Random(400)
    for k in range(6):
        a = TAU * k / 6
        stilt(N, D_C.x + r * 0.85 * math.cos(a), D_C.y + r * 0.85 * math.sin(a), zf - 1.2, 400 + k)
    with at(D_C.x, D_C.y, zf, 36.0):
        platform(N, r + 1.5, 401)
        scyl(0, 0, r + 1.5, -1.0, 0.0)
    with at(D_C.x, D_C.y, zf, 36.0, lean=(-4, 5)):
        n = 10
        apex = V((0.6, 0.6, 14.2))
        # the hides between the poles, hanging in, three rows; the two panels of the door stay open below
        def pt(k, j):
            a = TAU * k / n - math.pi / 2
            t = j / 3
            base = V((r * math.cos(a), r * math.sin(a), 0))
            p = base.lerp(apex, 0.93 * t)
            return p
        def mid(k, j):   # half way between two poles, hanging in
            p = (pt(k, j) + pt(k + 1, j)) / 2
            d = V((p.x, p.y, 0))
            return p - d * (0.10 * (1 - abs(j / 3 - 0.45)))
        for k in range(n):
            for j in range(3):
                if j < 2 and k in (0, n - 1):
                    continue
                m = ('skora', 'skora2', 'skora', 'skora3', 'skora2', 'skora')[(k * 5 + j * 2) % 6]
                m = 'mech' if j == 1 and k % 4 == 1 else m
                q = [(pt(k, j), mid(k, j), mid(k, j + 1), pt(k, j + 1)), (mid(k, j), pt(k + 1, j), pt(k + 1, j + 1), mid(k, j + 1))]
                for f in q:
                    face(N, m, f, V((f[0].x, f[0].y, 1)))
                if j == 2 and k in (0, n - 1):   # (the canopy over the door: seen from below too)
                    for f in q:
                        face(N, 'skora3', [v - Z * 0.12 for v in f], -V((f[0].x, f[0].y, 1)))
            if k not in (0,):   # seams laced over the poles
                P = [pt(k, j) + V((pt(k, j).x, pt(k, j).y, 0)).normalized() * 0.3 for j in range(4)]
                tube(N, 'rzemien', [P[0], P[1], P[2], P[3]], lambda t: 0.16, n=3)
        for k in range(n):   # the poles, out through the top like a crown, some of them tusks
            a = TAU * k / n - math.pi / 2
            if k == 0:
                continue
            b = V((r * 1.02 * math.cos(a), r * 1.02 * math.sin(a), -0.4))
            d = (apex - b)
            log(N, b - d * 0.02, b + d * rr.uniform(1.2, 1.42), 0.42, mat='kosc2' if k % 3 == 0 else 'kora2', end='kosc' if k % 3 == 0 else 'czolo', n=5, r2=0.24, rng=rr)
        doorway(N, r * 0.72, 5.0, 8.0, 402, depth=1.8, posts='kosc2', curtain='skora2')
        yd = -r * 0.72 - 0.25   # the front beside the door and over it, closed with hides
        for sx in (-1, 1):
            e0, e1 = pt(1 if sx > 0 else n - 1, 0), pt(1 if sx > 0 else n - 1, 2)
            face(N, 'skora2', [V((sx * 2.7, yd, 0)), e0, e1, V((sx * 2.7, yd, 8.6))], (0, -1, 0))
        face(N, 'skora3', [V((-2.7, yd, 7.6)), V((2.7, yd, 7.6)), pt(1, 2), pt(0, 2), pt(n - 1, 2)], (0, -1, 0))
        for sx in (-1, 1):   # the porch: hides on two leaning tusks
            tusk(N, (sx * 4.6, -r - 0.2, -0.2), (sx * 0.6, -1), 9.0, 1.6, 0.6, mat='kosc', n=5, seg=5)
            q = [V((sx * 4.5, -r - 0.8, 7.2)), V((0, -r - 1.6, 6.8 + 1.6)), pt(0, 2) + V((0, -0.2, 0.3)), pt(1 if sx > 0 else n - 1, 2) + V((sx * 0.3, -0.3, 0.3))]
            face(N, 'skora', q, (0, -0.4, 1))
            face(N, 'skora3', [v - Z * 0.12 for v in q], (0, 0.4, -1))
        for k in range(12):   # what holds the hides down: stones, shells
            a = TAU * (k + 0.5) / 12 - math.pi / 2
            if k in (0, 11):
                continue
            rock(N, (r * 1.03 * math.cos(a), r * 1.03 * math.sin(a), 0.3), (1.1, 0.9, 0.75), 420 + k, top=None, side=('kamien', 'muszla', 'kamien2')[k % 3], sub=0)
        disc(N, (6.6, 1.6, 4.0), (0.85, 0.2, 0.5), 1.9, 430, mat='rdza')
        patch(N, (-5.0, 2.8, 4.9), (-0.8, 0.45, 0.5), 4.2, 3.6, 'szmata', 431)
        chime(N, (0.0, -r - 1.5, 8.4), 1.2, 432, strands=3)
        smoke(apex + Z * 2)
        scyl(0, 0, r * 0.93, 0.0, 5.0)
        scyl(0, 0, r * 0.6, 5.0, 12.0)


# ------------------------------------------------------------------------------------------------- under the turtle's shell (E)
def shell_hut():
    N, r, zf = 'Chata_E', E_R, E_F
    rr = random.Random(450)
    for k in range(6):
        a = TAU * k / 6 + 0.4
        stilt(N, E_C.x + r * 0.82 * math.cos(a), E_C.y + r * 0.82 * math.sin(a), zf - 1.2, 450 + k, r=1.2)
    with at(E_C.x, E_C.y, zf, -53.0):
        platform(N, r + 1.2, 451)
        scyl(0, 0, r + 1.2, -1.0, 0.0)
        # low wattle walls between ribs
        for j in range(4):
            z = 0.2 + j * 1.8
            P = [V(((r - 0.2) * (1 + 0.03 * (i % 2) * (-1) ** j) * math.cos(a), (r - 0.2) * (1 + 0.03 * (i % 2) * (-1) ** j) * math.sin(a), z))
                 for i, a in enumerate([-1.2 + 5.54 * i / 16 for i in range(17)])]
            for i in range(16):
                q = [P[i], P[i + 1], P[i + 1] + Z * 1.75, P[i] + Z * 1.75]
                poly(N, 'wiklina' if (i + j) % 2 else 'wiklina2', q)
        for k in range(9):
            a = -1.12 + 5.38 * k / 8
            d = V((math.cos(a), math.sin(a), 0))
            tube(N, 'kosc', [d * (r + 0.5) - Z * 0.5, d * (r + 1.0) + Z * 3.4, d * (r - 0.2) + Z * 7.8], lambda t: 0.62 - 0.2 * t, n=5)
        doorway(N, r + 0.1, 5.4, 7.6, 452, posts='kosc2', curtain='skora3')
        scyl(0, 0, r + 0.5, 0.0, 7.6)
        round_patch(N, r + 0.3, 0.9, 3.4, 4.6, 4.4, 'skora', 453)
        round_patch(N, r + 0.3, 3.6, 3.6, 4.2, 4.6, 'skora2', 454)
        # the shell, tipped a little back, its horny plates raised over the dark seams
        with at(0, 0.6, 7.0, 0, lean=(-7, 5)):
            rx, ry, h = 11.4, 12.4, 9.0
            S = lambda a, t: V((rx * math.cos(t) * math.cos(a), ry * math.cos(t) * math.sin(a), h * math.sin(t)))
            m = 16
            lat = (0.0, 0.42, 0.86, 1.25)
            for i in range(3):
                for k in range(m):
                    a0, a1 = TAU * k / m, TAU * (k + 1) / m
                    poly(N, 'oczodol', [S(a0, lat[i]), S(a1, lat[i]), S(a1, lat[i + 1]), S(a0, lat[i + 1])])
            def plate(cs, up, mat, seed):
                c = sum(cs, V()) / len(cs)
                nn = V((c.x / rx ** 2, c.y / ry ** 2, c.z / h ** 2)).normalized()
                q = [p.lerp(c, 0.07) for p in cs]
                w = [p.lerp(c, 0.34) + nn * up for p in cs]
                for k in range(len(cs)):
                    k2 = (k + 1) % len(cs)
                    poly(N, mat, [q[k] - nn * 0.25, q[k2] - nn * 0.25, w[k2], w[k]])
                poly(N, 'mech' if seed % 4 == 1 else mat, w)
            for i, (cnt, off) in enumerate(((13, 0.0), (9, 0.3), (5, 0.1))):
                lo, hi = lat[i] + 0.05, lat[i + 1]
                for k in range(cnt):
                    a0, a1 = TAU * k / cnt + off, TAU * (k + 1) / cnt + off
                    am = (a0 + a1) / 2
                    plate([S(a0, lo), S(am, lo - 0.03), S(a1, lo), S(a1, hi), S(am, hi + 0.05), S(a0, hi)], 1.05, ('skorupa', 'skorupa2', 'skorupa')[(k + i) % 3], k * 3 + i)
            plate([S(TAU * k / 6, 1.2) for k in range(6)], 1.2, 'skorupa', 0)
            # the rim: a row of thick scutes turned up, the belly side dark
            for k in range(14):
                a0, a1 = TAU * k / 14 + 0.02, TAU * (k + 1) / 14 - 0.02
                p0, p1 = S(a0, 0.02), S(a1, 0.02)
                o0, o1 = p0 * 1.17 + Z * (-0.2 + 0.5 * (k % 2)), p1 * 1.17 + Z * (-0.2 + 0.5 * (k % 2))
                t = Z * 0.9
                mt = 'skorupa2' if k % 3 else 'skorupa'
                out = p0 + p1
                face(N, mt, [p0 + t, p1 + t, o1 + t * 0.6, o0 + t * 0.6], (0, 0, 1))
                face(N, 'spod', [p0 - t * 0.4, p1 - t * 0.4, o1, o0], (0, 0, -1))
                face(N, mt, [o0, o1, o1 + t * 0.6, o0 + t * 0.6], out)
                s = V((-out.y, out.x, 0))
                face(N, mt, [p0 - t * 0.4, o0, o0 + t * 0.6, p0 + t], -s)
                face(N, mt, [p1 - t * 0.4, o1, o1 + t * 0.6, p1 + t], s)
            poly(N, 'spod', [S(TAU * k / m, 0.0) * 1.0 for k in range(m)][::-1])
        # the turtle's own skull over the door
        with at(0, -r - 3.4, 8.4, lean=(-14, 0), scale=1.25):
            lathe(N, [(0.6, -2.0), (1.5, -1.0), (1.75, 0.3), (1.3, 1.5), (0.55, 2.1), (0.01, 2.2)], (0, 0, 0), 8, lambda i: 'kosc' if i % 2 else 'kosc2', scale=(1, 0.85, 1),
                  rot=Matrix.Rotation(math.radians(90), 4, 'X'))
            for sx in (-1, 1):
                rock(N, (sx * 1.15, -0.9, 0.55), (0.42, 0.5, 0.42), 460 + sx, top=None, side='oczodol', sub=0)
        log(N, (0, -r - 4.0, 7.6), (0, -r + 2.0, 8.2), 0.6, mat='kora2', n=5)
        log(N, (4.0, 4.4, 12.0), (4.8, 5.4, 18.2), 0.8, mat='kamien2', end='oczodol', n=7)
        smoke((4.8, 5.4, 18.8))
        scyl(0, 0.6, 9.5, 7.6, 14.0)


# ------------------------------------------------------------------------------------------------- the scrap shack (F)
def hull(part, c, yaw, L, W, H, lean):
    """An old dugout turned keel up."""
    with at(c[0], c[1], c[2], yaw, lean):
        n, m = 6, 5
        R = []
        for i in range(n + 1):
            u = -1 + 2 * i / n
            w = W / 2 * (max(0, 1 - u ** 4) ** 0.5 * 0.85 + 0.12)
            h = H * (0.72 + 0.28 * (1 - u * u))
            R.append([V((u * L / 2, w * math.cos(math.pi * j / m), h * math.sin(math.pi * j / m) - 0.2 * u * u)) for j in range(m + 1)])
        for i in range(n):
            for j in range(m):
                q = [R[i][j], R[i + 1][j], R[i + 1][j + 1], R[i][j + 1]]
                poly(part, 'szary' if (i + j) % 4 else 'mech', q[::-1])
                poly(part, 'spod', [v - Z * 0.12 for v in q])
        for i in (0, n):
            both(part, 'kora2', R[i])


def scrap_shack():
    N, zf = 'Chata_F', F_F
    rr = random.Random(500)
    for k, (x, y) in enumerate(((-6, -5), (6, -5), (6, 5), (-6, 5), (0, -6))):
        c, s = math.cos(math.radians(64)), math.sin(math.radians(64))
        stilt(N, F_C.x + x * c - y * s, F_C.y + x * s + y * c, zf - 1.2, 505 + k)
    with at(F_C.x, F_C.y, zf, 64.0):
        platform(N, F_R + 1.7, 501, n=8)
        scyl(0, 0, F_R + 1.7, -1.0, 0.0)
    with at(F_C.x, F_C.y, zf, 64.0, shear=(0.13, -0.05)):
        X, Y, H = 6.2, 5.2, 9.0
        doorway(N, Y + 0.35, 4.6, 7.8, 502, depth=2.2, curtain='szmata')
        # walls of whatever the river brought: planks of every breadth, none of them straight
        for (ax, ay, bx, by, to) in ((-X, -Y, X, -Y, (0, -1)), (X, -Y, X, Y, (1, 0)), (X, Y, -X, Y, (0, 1)), (-X, Y, -X, -Y, (-1, 0))):
            a, b = V((ax, ay, 0)), V((bx, by, 0))
            L = (b - a).length
            f = (b - a) / L
            o = V((to[0], to[1], 0))
            if to == (0, -1):
                for s0, s1 in ((a, a + f * (X - 2.4)), (b - f * (X - 2.4), b)):
                    face(N, 'spod', [s0, s1, s1 + Z * H, s0 + Z * H], o)
            else:
                face(N, 'spod', [a, b, b + Z * H, a + Z * H], o)
            d = 0.0
            while d < L - 0.3:
                w = min(rr.uniform(1.1, 2.4), L - d)
                p = a + f * (d + w / 2)
                d += w
                if to == (0, -1) and abs(p.x) < 2.6 + w / 2:
                    continue
                h = H + rr.uniform(-1.2, 0.8)
                box(N, rr.choice(('kladka', 'szary', 'kora2', 'kora4', 'szary', 'szmata')), p + o * rr.uniform(0.15, 0.4) + Z * (h / 2 - 0.4), (w * 0.96, 0.4, h + 0.6),
                    (0, rr.uniform(-0.035, 0.035), math.atan2(f.y, f.x)))
        for sx in (-1, 1):
            for sy in (-1, 1):
                log(N, (sx * X, sy * Y, -0.6), (sx * X + rr.uniform(-0.3, 0.3), sy * Y, H + rr.uniform(0.6, 1.8)), 0.8, mat='kora2', n=6, rng=rr)
        for x, y, z, to, w, h, m in ((X + 0.5, 1.2, 4.4, (1, 0, 0), 5.0, 4.8, 'skora'), (-X - 0.5, -1.0, 5.0, (-1, 0, 0), 5.4, 5.0, 'skora2'), (-1.0, Y + 0.5, 5.0, (0, 1, 0), 5.5, 4.4, 'skora3')):
            patch(N, (x, y, z), to, w, h, m, 510 + int(z * 10 + x))
        disc(N, (4.6, -Y - 0.75, 4.6), (0.05, -1, 0.05), 1.7, 515)
        disc(N, (-4.6, -Y - 0.75, 3.2), (-0.05, -1, 0.1), 1.45, 516, mat='szmata', boss='rdza')
        disc(N, (X + 0.8, -3.4, 5.6), (1, 0, 0.1), 1.5, 517, mat='metal', boss='rdza')
        disc(N, (-X - 0.8, 3.2, 4.0), (-1, 0, 0.1), 1.6, 518)
        # the roof: one long slope to the back, one short, everything sinking in the middle
        gable_roof(N, -X - 2.8, X + 2.8, -1.6, H + 6.6, (-Y - 3.0, H - 0.2), (Y + 3.4, H - 2.0), 519, sag=1.5, nx=6, courses=3, mats=('strzecha2', 'mech', 'strzecha'), moss=10, skew=1.6)
        for sx in (-1, 1):
            face(N, 'kora2', [V((sx * X, -Y, H - 1)), V((sx * X, Y, H - 1)), V((sx * X, -1.6, H + 5.6))], (sx, 0, 0))
        hull(N, (0.2, -Y - 3.4, 8.5), 4, 13.0, 4.4, 1.7, (14, 3))
        for sx in (-1, 1):
            log(N, (sx * 4.8, -Y - 4.4, -7.6), (sx * 4.6, -Y - 4.0, 8.7), 0.55, mat='szary', n=5, rng=rr)
        log(N, (3.0, 1.0, H + 2.0), (3.4, 1.2, H + 8.2), 0.75, mat='rdza', end='oczodol', n=7, rng=rr)
        smoke((3.4, 1.2, H + 8.8))
        sbox(0.6, 0, X + 0.6, Y + 0.6, 0.0, H + 3.0)
    # two props against the lean, their feet in the bog
    for k, y in enumerate((-2.5, 3.0)):
        with at(F_C.x, F_C.y, 0, 64.0):
            log(N, (12.8, y, -2.6), (7.4, y * 0.9, zf + 7.4), 0.6, mat='szary', n=5, rng=rr)


# ------------------------------------------------------------------------------------------------- the sunken hut (G)
def sunken_hut():
    N = 'Chata_G'
    rr = random.Random(550)
    with at(G_C.x, G_C.y, G_F, -66.0, lean=(-11.0, 17.0)):
        X, Y = 6.6, 5.6
        z, sill = -3.6, 0.0
        while z < 8.2:
            r = rr.uniform(0.7, 1.0)
            z += r
            sill = z + r * 0.9 if z <= 0 else sill
            last = z + r * 0.88 >= 8.2   # (the top trunks end under the thatch)
            for y in (-Y, Y):
                a, b = -X - rr.uniform(0.6, 1.8), X + rr.uniform(0.6, 1.8)
                for s0, s1 in ([(a, -2.6), (2.6, b)] if y < 0 and 0 < z < 7.8 else [(a, b)]):
                    log(N, (s0, y, z), (s1, y, z), r, mat=rr.choice(('kora2', 'szary', 'kora3')), n=5, jit=0.08, rng=rr)
            for x in (-X, X):
                e0, e1 = Y + rr.uniform(0.6, 1.4), Y + rr.uniform(0.6, 1.4)
                log(N, (x, -min(e0, 4.4) if last else -e0, z + r * 0.8), (x, min(e1, 4.4) if last else e1, z + r * 0.8), r, mat=rr.choice(('kora2', 'szary')), n=5, rng=rr)
            z += r * 0.88
        face(N, 'spod', [V((-X, -Y + 2.6, 0)), V((X, -Y + 2.6, 0)), V((X, Y, 0)), V((-X, Y, 0))], (0, 0, 1))
        doorway(N, Y + 0.3, 5.0, 7.6, 551, glow='grzyb_c', depth=2.4, curtain='skora3', lamp=False)
        light((0, -Y - 1.0, 3.6), 'cold', 16, 1.0)
        for x_, s_ in ((0.5, 0.75), (2.3, 1.05)):   # rooted in the sill, apart
            fungus(N, (x_, -Y - 0.1, sill), 1, 559, s_, lit=False, spread=(0.05, 0.1))
        for sx in (-1, 1):
            face(N, 'kora2', [V((sx * X, -Y, z - 0.6)), V((sx * X, Y, z - 0.6)), V((sx * X, 0, z + 4.2))], (sx, 0, 0))
            for q in range(3):
                h = 4.5 - 1.95 * q
                log(N, (sx * (X + 0.2), -h, z + q * 1.5), (sx * (X + 0.2), h, z + q * 1.5), 0.72, mat='szary', n=5, rng=rr)
        gable_roof(N, -X - 2.6, X + 2.6, 0.0, z + 5.6, (-Y - 3.0, z - 1.2), (Y + 3.0, z - 1.2), 552, sag=1.9, nx=6, courses=3, mats=('mech', 'mech2', 'strzecha2'), moss=14)
        patch(N, (-4.7, -Y - 0.9, 4.0), (0, -1, 0), 3.4, 4.4, 'skora2', 553)
        patch(N, (-X - 0.9, 0.5, 4.0), (-1, 0, 0), 4.6, 4.4, 'skora3', 554)
        disc(N, (4.9, -Y - 1.1, 4.4), (0, -1, 0.1), 1.5, 555)
        # a hole in the thatch, ribs showing; fungus grows round it
        for x_, y_, z_, s_ in ((-3.9, -1.0, 0.35, 1.1), (-2.6, -1.3, 0.3, 0.6), (3.0, -1.0, 0.7, 0.8), (4.3, -1.2, 0.7, 1.15), (3.9, -0.4, 1.0, 0.5)):   # two uneven clumps
            fungus(N, (x_, -Y + y_, z + z_), 1, 556, s_, lit=False, spread=(0.05, 0.05))
    c, s = math.cos(math.radians(-66)), math.sin(math.radians(-66))
    SOLIDS.append(('box', (G_C.x - 7.6, G_C.x + 7.6), (G_C.y - 6.4, G_C.y + 6.4), (-3.0, 12.0), -66.0))
    for k, (x, y) in enumerate(((44.5, -27.0), (30.6, -29.0), (45.5, -38.5))):   # stilts it slid off
        log(N, (x, y, -3), (x + rr.uniform(-1.6, 1.6), y + rr.uniform(-1.6, 1.6), 4.0 + 1.6 * k), 1.0, mat='pal', n=6, r2=0.85, seg=2, bend=0.5, rng=rr)
    for k, (a, b) in enumerate((((29.6, -31.5, 1.0), (24.5, -28.5, -1.6)), ((33.0, -42.6, 0.6), (29.5, -46.8, -1.6)), ((46.8, -34, 1.2), (51.0, -36.5, -1.6)))):
        root(N, a, b, 1.6, 0.7, 560 + k)


# ------------------------------------------------------------------------------------------------- the great totem
def troll_face(part, c, yaw, s, w, y, seed, eyes='grzyb'):
    """A crude troll's face hammered into a stone: a brow, a lump of a nose, a slit of a mouth, two tusks. `y`: the stone's face."""
    with at(c[0], c[1], c[2], yaw, scale=s):
        for sx in (-1, 1):
            rock(part, (sx * w * 0.36, y - 0.1, 0.95), (w * 0.4, 0.95, 0.5), seed + sx, top='mech', side='kamien', sub=0, rot=0.2 * sx)
            box(part, 'oczodol', (sx * w * 0.34, y - 0.12, 0.28), (w * 0.34, 1.0, 0.72), (0, 0.12 * sx, 0.12 * sx))
            box(part, eyes, (sx * w * 0.33, y - 0.62, 0.26), (0.42, 0.24, 0.3), (0.2, 0.5, 0))
            rock(part, (sx * w * 0.52, y + 0.15, -0.55), (w * 0.24, 0.9, 0.62), seed + 4 + sx, top=None, side='kamien', sub=0, rot=0.3)
        rock(part, (0, y - 0.65, -0.25), (0.9, 1.2, 1.05), seed + 8, top=None, side='kamien', sub=0, rot=0.4)
        box(part, 'oczodol', (0, y - 0.12, -1.5), (w * 0.95, 1.0, 0.42), (0, 0.05, 0))
        for sx in (-1, 1):
            tube(part, 'kosc', [(sx * w * 0.36, y - 0.2, -1.75), (sx * w * 0.42, y - 1.15, -1.2), (sx * w * 0.44, y - 1.25, -0.1), (sx * w * 0.38, y - 1.0, 0.75)],
                 lambda t: 0.36 * (1 - t) + 0.05, n=5)


def build_totem():
    """Fat flat-bedded stones, each pressed a third into the one under it, climbing askew; faces, moss, straps; a crown of giant
    antlers. The village's landmark: over every roof."""
    N = 'Totem'
    c = TOTEM
    # (dx, dy, height of its middle, half sizes, turn, tilt)
    S = ((0.0, 0.0, 2.2, (5.0, 4.6, 3.4), 0, (0, 0)), (1.0, 0.1, 6.8, (4.0, 3.7, 2.7), 20, (3, 7)), (2.4, 0.3, 10.9, (4.3, 4.0, 2.5), 50, (-2, -3)),
         (1.5, 0.5, 14.8, (3.3, 3.1, 2.5), 75, (4, -10)), (-0.5, 0.6, 18.5, (3.6, 3.4, 2.5), 10, (0, -8)), (-1.9, 0.4, 22.1, (2.6, 2.5, 2.2), 40, (2, -4)),
         (-1.7, 0.2, 25.1, (2.9, 2.7, 1.8), 60, (0, 6)))
    P = []
    for k, (dx, dy, z, s, yaw, tilt) in enumerate(S):
        p = c + V((dx, dy, z))
        boulder(N, p, s, 700 + k, mat='kamien' if k % 2 == 0 else 'kamien2', n=10, yaw=yaw, tilt=tilt, face_z=0.6)
        P.append(p)
    # the packing between them: a ring of small stones and moss wedged in every joint
    for k in range(6):
        j = (P[k] + P[k + 1]) / 2 + Z * (S[k][3][2] - S[k + 1][3][2]) / 2
        r = min(S[k][3][0], S[k + 1][3][0]) * 0.80
        for i in range(4):
            a = TAU * i / 4 + k * 0.7
            rock(N, j + V((r * math.cos(a), r * math.sin(a), 0)), (1.15, 1.0, 0.62), 720 + k * 7 + i, top=None, side='mech' if (i + k) % 3 == 0 else ('kamien2' if i % 2 else 'kamien'), sub=0)
    yaw = 14.0
    troll_face(N, P[0] + Z * 0.5, yaw, 1.55, 3.6, -2.75, 740)
    troll_face(N, P[2] + Z * 0.1, yaw - 26, 1.15, 3.4, -3.25, 760)
    troll_face(N, P[4] + Z * 0.1, yaw + 12, 1.0, 3.0, -3.0, 780)
    # straps of hide and rope
    for k, dz in ((1, 0.2), (3, 0.3), (5, 0.0)):
        s = S[k][3]
        Q = [P[k] + V((s[0] * 1.07 * math.cos(a), s[1] * 1.07 * math.sin(a), dz + 0.35 * math.sin(a * 2 + k))) for a in [TAU * i / 10 for i in range(11)]]
        tube(N, 'rzemien', Q, lambda t: 0.3, n=3)
        tube(N, 'szmata', [q - Z * 0.75 for q in Q], lambda t: 0.36, n=3)
    # antlers: wedged into the joints, larger up; the crown of two giants' antlers
    top = P[6] + Z * 0.9
    ay = math.radians(yaw)
    ex, ey = V((math.cos(ay), math.sin(ay), 0)), V((-math.sin(ay), math.cos(ay), 0))
    tips = []
    for sg in (-1, 1):
        A = antler(N, top + ex * sg * 1.0, ex * sg + V((0, 0, 0.15)) + ey * -0.1, Z + ex * sg * 0.12, 12.5, 790 + sg)
        tips.append(A[4])
        antler(N, top + ex * sg * 0.6 + ey * 0.8, ex * sg * 0.6 + ey * 0.8 + V((0, 0, 0.3)), Z, 7.5, 794 + sg)
        antler(N, P[3] + ex * sg * 2.4, ex * sg + ey * -0.25 + V((0, 0, 0.1)), Z, 6.6, 797 + sg)
        antler(N, P[1] + ex * sg * 3.2, ex * sg + ey * -0.35, Z, 5.0, 800 + sg)
    chime(N, tips[1] - Z * 0.4, 2.8, 805, strands=3)
    chime(N, tips[0] - Z * 0.4, 3.6, 806, strands=3)
    fungus('Grzyby', c + V((4.6, -3.8, 0.0)), 4, 74)
    fungus('Grzyby', c + V((-4.6, -2.4, 0.0)), 3, 75)
    # offerings at its feet
    for k, (dx, dy) in enumerate(((2.6, -6.0), (-1.8, -5.9))):
        rock(N, c + V((dx, dy, 0.25)), (0.7, 0.55, 0.5), 810 + k, top=None, side=('kosc', 'muszla', 'zloto')[k], sub=0)
    scyl(c.x, c.y, 5.3, 0.0, 9.0)
    scyl(c.x + 1, c.y, 4.2, 9.0, 27.0)


# ------------------------------------------------------------------------------------------------- the cauldron
def build_cauldron():
    N, c = 'Kociol', CAUL
    rr = random.Random(9)
    puddle(c.x, c.y, 7.6, 7.2, 8, MUD - 0.02, mat='bloto2', n=14)
    for k in range(9):
        a = TAU * k / 9 + 0.2
        rock(N, (c.x + 6.0 * math.cos(a), c.y + 6.0 * math.sin(a), c.z + 0.3), (rr.uniform(1.0, 1.7), 1.1, rr.uniform(0.7, 1.2)), 300 + k, top=None,
             side='kamien2' if k % 3 else 'kamien', sub=0)
    for k in range(4):
        a = TAU * k / 4 + 0.4
        rock(N, (c.x + 3.4 * math.cos(a), c.y + 3.4 * math.sin(a), c.z + 0.9), (1.5, 1.4, 1.7), 320 + k, top=None, side='kamien2', sub=0)
    for k in range(5):
        a = TAU * k / 5 + 0.7
        log(N, (c.x + 5.0 * math.cos(a), c.y + 5.0 * math.sin(a), c.z + 0.4), (c.x + 0.8 * math.cos(a), c.y + 0.8 * math.sin(a), c.z + 1.1),
            rr.uniform(0.4, 0.65), mat='kora2', n=5, rng=rr)
    for k in range(6):
        a, r = rr.uniform(0, TAU), rr.uniform(1.2, 3.6)
        rock(N, (c.x + r * math.cos(a), c.y + r * math.sin(a), c.z + 0.35), (0.7, 0.6, 0.4), 340 + k, top=None, side='zar', sub=0)
    for k in range(6):
        a = TAU * k / 6 + 0.05
        r, h = 3.9 + rr.uniform(-0.4, 0.4), rr.uniform(2.2, 3.6)
        b = V((c.x + r * math.cos(a), c.y + r * math.sin(a), c.z + 0.6))
        t2 = b + V((0.6 * math.cos(a), 0.6 * math.sin(a), h))
        tube(N, 'plomien', [b, b.lerp(t2, 0.5) + Z * 0.2, t2], lambda t: 0.95 * (1 - t) + 0.02, n=5)
        i = b - V((math.cos(a), math.sin(a), 0)) * -0.35
        tube(N, 'ogien', [i, i + V((0.2 * math.cos(a), 0.2 * math.sin(a), h * 0.55))], lambda t: 0.55 * (1 - t) + 0.02, n=4)
    for k in range(7):                                    # low tongues between them, a bed of embers under the pot
        a = TAU * k / 7 + 0.5
        r, h = 2.9 + rr.uniform(-0.7, 0.9), rr.uniform(1.1, 1.9)
        b = V((c.x + r * math.cos(a), c.y + r * math.sin(a), c.z + 0.5))
        tube(N, 'ogien' if k % 2 else 'plomien', [b, b + V((0.25 * math.cos(a + 1), 0.25 * math.sin(a + 1), h))], lambda t: 0.6 * (1 - t) + 0.02, n=4)
    light(c + Z * 9.0, 'fire', 40, 2.0)
    light(c + V((7.5, -7.0, 3.6)), 'fire', 28, 1.0)
    light(c + V((-7.5, 6.0, 3.6)), 'fire', 28, 1.0)
    FIRES.append((c.x, c.y, c.z + 1.0))
    # the pot: fat, dented, patched, a little askew
    with at(c.x, c.y, c.z + 2.2, 0, lean=(2.5, -3.5)):
        prof = [(0.01, 0.0), (2.8, 0.25), (4.4, 1.4), (5.1, 3.1), (4.8, 4.7), (5.5, 5.0), (5.5, 5.7), (4.6, 5.7), (4.4, 4.9)]
        lathe(N, prof, (0, 0, 0), 14, lambda i: 'rdza' if i == 5 else 'metal')
        lathe(N, [(4.42, 4.8), (0.01, 4.95)], (0, 0, 0), 14, lambda i: 'gulasz')
        for k in range(3):
            a = TAU * k / 3 + 0.9
            log(N, (2.6 * math.cos(a), 2.6 * math.sin(a), 0.4), (3.0 * math.cos(a), 3.0 * math.sin(a), -1.2), 0.55, mat='metal', end='metal', n=5)
        for s in (-1, 1):
            tube(N, 'metal', [V((s * (4.8 + 1.4 * math.sin(t * math.pi)), 1.4 * math.cos(t * math.pi), 4.4)) for t in [i / 5 for i in range(6)]], lambda t: 0.25, n=4)
        patch(N, (0.8, -5.0, 2.9), (0.16, -1, -0.1), 2.2, 1.8, 'rdza', 361, th=0.12, stitch=False, n=6)
        patch(N, (-4.4, -2.4, 3.3), (-0.88, -0.48, -0.05), 1.7, 1.5, 'rdza', 362, th=0.12, stitch=False, n=5)
        for k in range(4):
            a, r = rr.uniform(0, TAU), rr.uniform(0.5, 3.4)
            rock(N, (r * math.cos(a), r * math.sin(a), 4.95), (0.55, 0.45, 0.3), 370 + k, top=None, side=('gulasz', 'kosc2', 'mech2')[k % 3], sub=0)
        tube(N, 'kosc', [(1.0, -0.5, 3.0), (4.0, -2.0, 8.5), (5.4, -2.7, 11.0)], lambda t: 0.36, n=5)
        rock(N, (5.5, -2.75, 11.3), (0.8, 0.7, 0.6), 380, top=None, side='kosc', sub=0)
    scyl(c.x, c.y, 6.4, 1.0, 4.0)
    scyl(c.x, c.y, 5.3, 4.0, 8.0)
    # seats round the fire, no two alike: trunks, a split log on stones, a flat stone, a beast's knuckle bone
    for k, (a, L, kind) in enumerate(((0.75, 3.6, 0), (2.25, 2.8, 1), (3.1, 2.2, 2), (4.05, 3.4, 0), (5.35, 2.6, 1), (6.05, 2.0, 3))):
        cc = V((c.x + 10.9 * math.cos(a), c.y + 10.9 * math.sin(a), c.z))
        tg = V((-math.sin(a), math.cos(a), 0))
        r2 = random.Random(70 + k)
        if kind == 0:
            log(N, cc - tg * L + Z * 0.85, cc + tg * L + Z * 0.95, 1.1, mat='kora', n=7, r2=0.9, rng=r2)
            log(N, cc + tg * L * 0.3 + Z * 1.2, cc + tg * L * 0.3 + V((math.cos(a), math.sin(a), 0)) * 1.7 + Z * 2.5, 0.35, mat='kora', n=4, rng=r2)
        elif kind == 1:
            for sg in (-1, 1):
                rock(N, cc + tg * sg * L * 0.6 + Z * 0.4, (1.0, 0.9, 0.9), 80 + k * 3 + sg, top=None, side='kamien2', sub=0)
            box(N, 'kladka', cc + Z * 1.45, (2 * L, 1.9, 0.6), (0.03, 0.04, math.atan2(tg.y, tg.x)))
        elif kind == 2:
            boulder(N, cc + Z * 0.7, (1.7, 2.3, 1.1), 90 + k, mat='kamien', top='mech', n=8, face_z=0.5)
        else:
            tube(N, 'kosc', [cc - tg * L + Z * 0.8, cc + Z * 0.8, cc + tg * L + Z * 0.8], lambda t: 0.62, n=6)
            for sg in (-1, 1):
                for dz in (-0.35, 0.55):
                    rock(N, cc + tg * sg * L + Z * (0.8 + dz) , (0.85, 0.8, 0.7), 95 + sg + int(dz * 10), top=None, side='kosc', sub=0)
        sbox(cc.x, cc.y, L if kind != 2 else 2.0, 1.0, 0.8, MUD + 1.75, math.degrees(math.atan2(tg.y, tg.x)))


# ------------------------------------------------------------------------------------------------- the gate of tusks
def build_gate():
    N = 'Brama'
    for sx in (-1, 1):
        x, y = sx * 10.8, -54.6
        P = [V((x + sx * (2.6 * math.sin(t * 2.3) - 7.2 * t ** 2.2), y - 0.6 * math.sin(t * 3), -1.0 + (19.6 if sx < 0 else 17.8) * math.sin(t * 1.5))) for t in [i / 9 for i in range(10)]]
        tube(N, 'kosc', P, lambda t: 1.55 * (1 - t) ** 0.65 + 0.06, n=7)
        for i, m in ((2, 'rzemien'), (4, 'szmata'), (5, 'rzemien')):   # wound with rope and red rags
            d = (P[i + 1] - P[i]).normalized()
            r = 1.55 * (1 - i / 9) ** 0.65 + 0.06
            log(N, P[i] - d * 0.45, P[i] + d * 0.45, r * 1.13, mat=m, end=m, n=7, jit=0.04)
        for k in range(4):
            a = TAU * k / 4 + 0.3
            rock(N, (x + 1.9 * math.cos(a), y + 1.9 * math.sin(a), MUD + 0.2), (1.35, 1.2, 1.1), 1200 + k + 9 * sx, top='mech', side='kamien2' if k % 2 else 'kamien', sub=0, nz=0.8)
        chime(N, P[8] + V((0, 0, -0.2)), 3.0, 1220 + sx)   # the hoop clear of the sloping tusk
        scyl(x, y, 2.3, 0.0, 3.0)
        scyl(P[2].x, P[2].y, 1.6, 3.0, 11.0)


# ------------------------------------------------------------------------------------------------- the Elite's place
def build_elite():
    """The chief's fighting ground on the bank: his seat in a giant beast's skull on a dais of slabs, a ring of tusks round the
    outer half, his trophies, two fire bowls, a drum."""
    N = 'Tron'
    ex, ey, er = ELITE
    rr = random.Random(1300)
    ang = math.radians(205)
    d = V((math.cos(ang), math.sin(ang), 0))
    c = V((ex, ey, 0)) + d * 18.4
    yaw = math.degrees(math.atan2(-d.y, -d.x)) + 90     # the seat's -y towards the ring's middle
    top = MUD - 0.12
    with at(c.x, c.y, top, yaw):
        # the dais: three great slabs
        boulder(N, (0, 0.6, 0.35), (5.6, 4.6, 1.0), 1301, mat='kamien2', top='kamien', n=11, face_z=1.0)
        boulder(N, (0.2, 1.2, 1.6), (4.4, 3.5, 0.75), 1302, mat='kamien', top='kamien2', n=10, yaw=30, face_z=1.0)
        # the seat, broad enough for a troll chief: a slab of split trunk on two fat stumps, a hide over it hanging down its
        # front, arms of tree trunks, a back of five broad planks
        for sx in (-1, 1):
            log(N, (sx * 2.0, 0.5, 1.0), (sx * 2.0, 0.5, 4.2), 1.35, mat='kora2', n=7, r2=1.25, rng=rr)
            log(N, (sx * 3.5, -1.9, 6.3), (sx * 3.5, 3.4, 6.6), 0.68, mat='kora3', n=6, rng=rr)          # the arm
            log(N, (sx * 3.5, -1.2, 0.6), (sx * 3.5, -1.2, 6.2), 0.55, mat='kora4', n=5, rng=rr)         # its post
            rock(N, (sx * 3.5, -2.0, 6.5), (0.95, 0.85, 0.85), 1330 + sx, top=None, side='kosc2', sub=0)  # a knuckle bone on its end
        box(N, 'kladka', (0, 0.7, 4.35), (6.4, 4.6, 0.7), (0.0, 0.015, 0))
        for k, (w, h, m) in enumerate(((1.35, 9.4, 'kora4'), (1.5, 10.4, 'szary'), (1.6, 10.9, 'kora3'), (1.5, 10.2, 'szary'), (1.35, 9.6, 'kora4'))):
            box(N, m, ((k - 2) * 1.5, 3.0 + 0.12 * (k % 2), 1.6 + h / 2 - 0.6), (w * 0.97, 0.55, h - 1.0), (-0.03, 0.02 * (k - 2), 0))
        # the hide: over the seat, down its front to the dais in three uneven tongues, thick enough to be seen from the side
        H = [(-2.5, 4.0), (-1.5, 2.45), (-0.55, 3.1), (0.4, 2.2), (1.4, 3.0), (2.45, 2.7), (2.5, 4.0)]
        yf, yb, zs = -1.78, 2.6, 4.84
        face(N, 'skora', [V((-2.5, yb, zs)), V((2.4, yb, zs)), V((2.5, yf, zs)), V((-2.5, yf, zs))], Z)
        for sx in (-1, 1):
            face(N, 'skora3', [V((sx * 2.5, yb, zs)), V((sx * 2.5, yf, zs)), V((sx * 2.5, yf, zs - 0.2)), V((sx * 2.5, yb, zs - 0.2))], (sx, 0, 0))
        for k in range(len(H) - 1):
            (xa, za), (xb, zb) = H[k], H[k + 1]
            q = [V((xa, yf - 0.1 * (k % 2), za)), V((xb, yf - 0.1 * ((k + 1) % 2), zb)), V((xb, yf, zs)), V((xa, yf, zs))]
            face(N, 'skora', q, (0, -1, 0))
            face(N, 'skora3', [v + V((0, 0.16, 0)) for v in q], (0, 1, 0))
        # a second hide on the back
        patch(N, (0, 2.68, 7.6), (0, -1, 0.03), 3.6, 4.2, 'skora2', 1303, th=0.22, stitch=False)
        # over it all the skull of a giant beast on two leaning posts, its snout raised: a seated chief has 8 studs over the seat
        beast_skull(N, (0, 5.4, 12.6), 0, 2.5, tusks=(3.6, 1.5), horns=1.9, tilt=9.0)
        for sx in (-1, 1):
            log(N, (sx * 3.0, 5.0, -0.6), (sx * 1.7, 5.6, 11.6), 0.85, mat='kora2', n=6, rng=rr)
            tusk(N, (sx * 5.0, 3.6, -0.5), (sx, 0.2), 11.2, 2.0, 0.7, n=5, seg=6)
            # the fire bowls
            boulder(N, (sx * 7.4, -1.0, 0.6), (1.4, 1.3, 1.3), 1306 + sx, mat='kamien', n=8)
            lathe(N, [(0.6, 1.6), (1.7, 2.4), (1.9, 3.1), (1.5, 3.05), (0.01, 2.7)], (sx * 7.4, -1.0, 0), 9, lambda i: 'rdza' if i < 2 else 'zar' if i == 3 else 'metal')
            for q in range(3):
                b = V((sx * 7.4 + 0.6 * math.cos(q * 2.1), -1.0 + 0.6 * math.sin(q * 2.1), 2.8))
                tube(N, 'plomien', [b, b + V((0.1, 0, 1.0)), b + V((0.15, 0.1, 2.1 + 0.5 * (q == 0)))], lambda t: 0.62 * (1 - t) + 0.03, n=5)
            tube(N, 'ogien', [(sx * 7.4, -1.7, 2.8), (sx * 7.4, -1.6, 4.2)], lambda t: 0.45 * (1 - t) + 0.02, n=4)
            light((sx * 7.4, -1.0, 5.0), 'fire', 24, 1.5)
            FIRES.append(tuple(world((sx * 7.4, -1.0, 2.9))))
            scyl(sx * 7.4, -1.0, 1.7, 0.0, 3.0)
        # skulls and a cup on the steps, the chief's club against the seat
        rock(N, (-3.3, -1.7, 1.45), (0.8, 0.7, 0.65), 1310, top=None, side='kosc', sub=0)
        rock(N, (3.6, -1.6, 1.6), (0.7, 0.8, 0.6), 1311, top=None, side='kosc2', sub=0)
        log(N, (5.3, -2.0, -0.1), (4.5, 0.0, 6.2), 0.25, mat='kora2', r2=0.85, n=6, rng=rr)
        for q in range(5):
            a = TAU * q / 5
            tube(N, 'kosc', [V((4.55 + 0.6 * math.cos(a), -0.15 + 0.4 * math.sin(a), 5.7)), V((4.55 + 1.35 * math.cos(a), -0.15 + 0.9 * math.sin(a), 6.0))], lambda t: 0.2 * (1 - t) + 0.03, n=3)
        sbox(0, 1.0, 4.9, 4.2, -0.5, 1.3)
        sbox(0, 0.9, 4.1, 2.7, 1.3, 4.9)
        sbox(0, 4.0, 4.1, 1.7, 1.3, 14.0)
    # the ring: great tusks leaning out round the outer half
    M = 'Krag_klow'
    for k, (deg, r, h) in enumerate(((127, 16.4, 8.0), (158, 17.4, 11.5), (171, 17.6, 9.5), (256, 17.2, 11.5), (269, 16.6, 10.0), (283, 16.0, 8.5), (298, 15.8, 6.5))):
        a = math.radians(deg)
        o = V((math.cos(a), math.sin(a), 0))
        p = V((ex, ey, 0)) + o * r
        tusk(M, (p.x, p.y, 0.6), o, h, 2.6, 1.0, n=6, seg=6, mat='kosc' if k % 3 else 'kosc2')
        for q in range(2):
            b = TAU * q / 2 + k
            rock(M, (p.x + 1.2 * math.cos(b), p.y + 1.2 * math.sin(b), top + 0.1), (0.95, 0.85, 0.75), 1320 + k * 3 + q, top='mech', side='kamien2' if q else 'kamien', sub=0, nz=0.8)
        log(M, (p.x + o.x * 0.75, p.y + o.y * 0.75, 0.6 + h * 0.32), (p.x + o.x * 1.05, p.y + o.y * 1.05, 0.6 + h * 0.42), 0.95, mat='szmata' if k % 2 else 'rzemien', end='rzemien', n=6, jit=0.03)
        scyl(p.x, p.y, 1.2, 0.0, h * 0.7)
    # trophies: a claw-scarred trunk hung with skulls and antlers, a heap of the beaten's shields
    M = 'Trofea'
    a = math.radians(147)
    p = V((ex, ey, 0)) + V((math.cos(a), math.sin(a), 0)) * 17.6
    log(M, (p.x, p.y, -0.6), (p.x - 0.8, p.y + 0.4, 10.4), 1.15, mat='szary', n=7, r2=0.8, seg=2, bend=0.4, rng=rr)
    beast_skull(M, (p.x + 0.2, p.y + 0.1, 8.0), 90 - 30, 0.75, horns=1.6)
    for z in (6.5, 7.1):   # what holds the skull to the trunk
        lathe(M, [(1.16, -0.2), (1.26, 0.0), (1.16, 0.2)], (p.x - 0.5, p.y + 0.25, z), 7, lambda i: 'rzemien')
    for sg, z in ((1, 10.2), (-1, 9.6)):
        antler(M, V((p.x - 0.7, p.y + 0.3 + sg * 0.4, z)), V((0.1, sg, 0.2)), Z, 4.6, 1352 + sg)
    scyl(p.x, p.y, 1.3, 0.0, 10.0)
    a = math.radians(243)
    p = V((ex, ey, 0)) + V((math.cos(a), math.sin(a), 0)) * 17.4
    for k, (dx, dy, z, tx, r, m) in enumerate(((0, 0, 1.5, 0.35, 1.7, 'rdza'), (1.9, -1.0, 1.4, 0.5, 1.5, 'szmata'), (-1.4, 1.4, 1.3, 0.55, 1.4, 'metal'), (0.6, -1.9, 1.3, 0.3, 1.35, 'rdza'))):
        disc(M, (p.x + dx * 0.9, p.y + dy * 0.9, top + z), (0.62, 0.72, tx), r, 1360 + k, mat=m, boss='metal' if m != 'metal' else 'rdza')
    rock(M, (p.x - 0.8, p.y - 1.0, top + 0.4), (2.4, 2.0, 1.4), 1365, top='mech', side='kamien2', sub=1)
    scyl(p.x - 0.4, p.y - 0.5, 2.3, 0.0, 3.0)
    # the drum by the way in
    q = V((ex, ey, 0)) + V((math.cos(math.radians(112)), math.sin(math.radians(112)), 0)) * 16.4
    with at(q.x, q.y, top, 20, lean=(10, 0)):
        lathe(M, [(1.4, -0.3), (2.1, 1.5), (2.0, 3.0), (2.15, 3.2), (0.01, 3.3)], (0, 0, 0), 10, lambda i: ('kora', 'kora2', 'rzemien', 'skora')[i])
        for k in range(5):
            a = TAU * k / 5
            tube(M, 'rzemien', [V((2.1 * math.cos(a), 2.1 * math.sin(a), 3.0)), V((2.2 * math.cos(a + 0.5), 2.2 * math.sin(a + 0.5), 1.5))], lambda t: 0.1, n=3)
        for sg in (-1, 1):
            log(M, (sg * 0.7, -0.6, 3.4), (sg * 1.5, 0.9, 3.55), 0.16, mat='kosc', end='kosc', n=4, r2=0.3)
    scyl(q.x, q.y, 2.0, 0.0, 4.2)
    edge_of_ring(top)
    # flat stones set in the mud: the ring itself
    for k in range(18):
        a = TAU * k / 18 + rr.uniform(-0.08, 0.08)
        if math.radians(-48) < math.atan2(math.sin(a), math.cos(a)) < math.radians(75):
            if k % 2:
                continue
        x, y = ex + (er + 0.4) * math.cos(a), ey + (er + 0.4) * math.sin(a)
        rock('Krag_klow', (x, y, top - 0.16), (1.3, 0.95, 0.42), 1380 + k, top=None, side='kamien2' if k % 3 else 'kamien', sub=0)


def edge_of_ring(top):
    """The rim of the Elite's ring, 10 to 16 studs out: trampled planks, claw marks, broken weapons, a few bones. All of it
    flat enough to walk over (no solids), the middle bare."""
    N = 'Krag_brzeg'
    ex, ey, er = ELITE
    rr = random.Random(1390)
    def spot(deg, r, turn=0.0):
        a = math.radians(deg)
        return at(ex + r * math.cos(a), ey + r * math.sin(a), top, deg + 90 + turn)
    # planks trodden into the mud, split and askew
    for deg, r, n in ((133, 14.2, 3), (216, 13.0, 3), (262, 13.6, 3), (313, 14.6, 4)):
        with spot(deg, r, rr.uniform(-14, 14)):
            for k in range(n):
                L, w = rr.uniform(3.0, 5.4), rr.uniform(0.8, 1.15)
                box(N, ('kladka', 'szary', 'kora3')[(k + n) % 3], (rr.uniform(-0.9, 0.9), (k - (n - 1) / 2) * 1.25, 0.1),
                    (L, w, 0.3), (rr.uniform(-0.05, 0.05), rr.uniform(-0.045, 0.045), rr.uniform(-0.16, 0.16)))
    # claw marks: four gouges side by side, broad where the claw struck, running out to a point
    for deg, r, turn in ((118, 11.4, 50), (153, 12.0, -30), (195, 11.2, 20), (240, 11.6, 70), (285, 11.8, -20)):
        with spot(deg, r, turn):
            for k in range(4):
                x, L, w = (k - 1.5) * 0.62, 3.4 - 0.5 * abs(k - 1.4), 0.17
                poly(N, 'bloto2', [V((x - w, -L / 2 + 0.2 * k, 0.07)), V((x + w, -L / 2 + 0.2 * k, 0.07)), V((x + w * 1.1 + 0.25, 0.2 * k, 0.07)),
                                   V((x + 0.7, L / 2 + 0.2 * k, 0.07)), V((x - w + 0.25, 0.2 * k, 0.07))])
    # a snapped spear, its head a stride away
    with spot(172, 13.8, 12):
        log(N, (-3.4, 0, 0.16), (0.4, 0.2, 0.3), 0.17, mat='kora3', n=4, rng=rr)
        log(N, (0.9, 0.7, 0.24), (3.0, 1.5, 0.16), 0.16, mat='kora3', n=4, rng=rr)
        for f, to in (([(2.8, 1.1, 0.2), (3.2, 1.9, 0.2), (3.3, 1.6, 0.42)], Z), ([(2.8, 1.1, 0.2), (3.3, 1.6, 0.42), (4.7, 2.15, 0.16)], Z),
                      ([(3.2, 1.9, 0.2), (3.3, 1.6, 0.42), (4.7, 2.15, 0.16)], Z)):
            face(N, 'metal', f, to)
    # an axe without half its haft, its blade in the mud
    with spot(294, 12.3, -12):
        log(N, (-2.6, 0, 0.16), (0.9, 0.0, 0.42), 0.2, mat='kora4', n=4, rng=rr)
        for up, m in ((1, 'metal'), (-1, 'metal')):
            face(N, m, [V((0.2, 0.2, 0.42 + 0.12 * up)), V((1.1, 0.2, 0.42 + 0.12 * up)), V((1.7, 1.8, 0.3)), V((0.7, 2.15, 0.3)), V((-0.4, 1.8, 0.3))], (0, 0, up))
        for q in ([(0.2, 0.2), (-0.4, 1.8)], [(1.1, 0.2), (1.7, 1.8)]):
            (xa, ya), (xb, yb) = q
            face(N, 'rdza', [V((xa, ya, 0.54)), V((xa, ya, 0.30)), V((xb, yb, 0.3))], (xa - 0.65, 0, 0))
    # half a shield, a cudgel with its head split off
    with spot(97, 13.0, 200):
        P = [V((1.7 * math.cos(math.pi * k / 6), 1.7 * math.sin(math.pi * k / 6), 0.32)) for k in range(7)]
        jag = [V((-0.9, 0.35, 0.32)), V((-0.2, -0.3, 0.36)), V((0.6, 0.3, 0.34))]
        face(N, 'rdza', P + jag, Z)
        for k in range(6):
            face(N, 'metal', [P[k], P[k + 1], P[k + 1] * 1.06 - Z * 0.4, P[k] * 1.06 - Z * 0.4], P[k] + P[k + 1])
        for a, b in zip([P[6]] + jag, jag + [P[0]]):
            face(N, 'kora2', [a, b, b - Z * 0.4, a - Z * 0.4], (0, -1, 0))
    # a few old bones
    for deg, r, L in ((139, 11.3, 1.5), (232, 13.4, 1.5), (277, 12.0, 1.4)):
        with spot(deg, r, rr.uniform(0, 180)):
            log(N, (-L, 0, 0.22), (L, 0.1, 0.24), 0.2, mat='kosc2', end='kosc2', n=4, rng=rr)
            for sg in (-1, 1):
                rock(N, (sg * L, 0.05, 0.24), (0.4, 0.42, 0.3), 1395 + sg + int(deg), top=None, side='kosc', sub=0)


# ------------------------------------------------------------------------------------------------- props
def fish_rack(N, x, y, z, yaw, L, H, seed, nfish):
    """Two crooked tripods, three poles across at three heights, big fish by the gills."""
    rr = random.Random(seed)
    with at(x, y, z, yaw):
        tops = []
        for e in (-1, 1):
            t = V((e * L / 2, 0, H + rr.uniform(-0.3, 0.6)))
            for k in range(3):
                a = TAU * k / 3 + (0.5 if e > 0 else 2.0)
                f = V((e * L / 2 + 1.7 * math.cos(a), 1.7 * math.sin(a), -2.0))
                log(N, f, f + (t - f) * 1.16, 0.34, mat=rr.choice(('kora2', 'szary')), n=5, r2=0.26, rng=rr)
            tops.append(t)
        for dz, dy, r in ((-0.3, 0.0, 0.3), (-H * 0.42, 0.75, 0.24), (-H * 0.42, -0.75, 0.24)):
            log(N, tops[0] + V((-1.4, dy, dz)), tops[1] + V((1.3, dy, dz)), r, mat='kora', n=5, seg=2, bend=0.35, rng=rr)
        for k in range(nfish):
            t = (k + 0.5) / nfish
            fish(N, tops[0].lerp(tops[1], t) + V((0, 0, -1.0)), rr.uniform(3.6, 4.6) * H / 7.5, rr.uniform(-0.3, 0.3) + (math.pi if k % 2 else 0), seed * 10 + k)
        for k in range(nfish - 2):
            t = (k + 0.7) / (nfish - 1.4)
            sg = -1 if k % 2 else 1
            fish(N, tops[0].lerp(tops[1], t) + V((0, sg * 0.75, -H * 0.42 - 0.8)), rr.uniform(2.2, 3.0), rr.uniform(-0.5, 0.5), seed * 10 + 50 + k)
        sbox(0, 0, L / 2 + 1.2, 1.4, -0.4, H)


def build_bones():
    """The ribs of a giant beast sunk in the pool beside the plaza, its skull on the bank."""
    N = 'Kosci'
    c, yaw = V((24.0, -22.0, 0)), -0.12
    f = V((math.cos(yaw), math.sin(yaw), 0))
    s = V((-f.y, f.x, 0))
    sp = [c + f * (k * 2.7 - 8) + Z * (8.4 - 0.11 * (k - 2.5) ** 2 - 0.25 * k) for k in range(7)]
    for k, p in enumerate(sp):
        rock(N, p, (1.95, 1.0, 0.95), 800 + k, top=None, side='kosc2' if k % 2 else 'kosc', sub=0, rot=yaw + 0.01)
        tube(N, 'kosc', [p + Z * 0.5, p + Z * 2.0 - f * 0.5], lambda t: 0.42 - 0.25 * t, n=4)
    for k, p in enumerate(sp[:6]):
        for sg in (-1, 1):
            if (k, sg) in ((4, 1),):
                continue
            w = 4.6 - 0.22 * (k - 2) ** 2 + (0.5 if sg < 0 else 0)
            cut = 0.55 if (k, sg) in ((1, -1),) else 1.0
            P = [p + s * sg * (w * math.sin(t * cut * 2.55)) - Z * (10.0 * (t * cut) ** 1.5) - f * 0.7 * t for t in [i / 5 for i in range(6)]]
            tube(N, 'kosc' if k % 2 else 'kosc2', P, lambda t: 0.55 - 0.28 * t, n=4)
    tube(N, 'mech', [sp[1] + Z * 0.9, sp[2] + Z * 1.05, sp[3] + Z * 0.95], lambda t: 0.75, n=5)
    beast_skull(N, (14.9, -21.2, 2.9), -72, 1.45, tusks=(2.8, 1.0))
    SOLIDS.append(('box', (13.4, 17.6), (-23.2, -19.2), (0.0, 5.0), 0.0))
    SOLIDS.append(('box', (16.4, 32.4), (-23.6, -20.8), (5.4, 9.0), math.degrees(yaw)))
    for k in (0, 2, 4):
        for sg in (-1, 1):
            q = sp[k] + s * sg * 4.2
            scyl(q.x, q.y, 0.7, -1.5, 5.0)


def cage(N, x, y, z, yaw, s, seed):
    """A wicker crab pot: hoops and ribs, a dark throat."""
    rr = random.Random(seed)
    with at(x, y, z, yaw, lean=(rr.uniform(-6, 6), rr.uniform(-6, 6)), scale=s):
        lathe(N, [(1.35, 0.0), (1.5, 0.7), (1.3, 1.5), (0.7, 2.0), (0.45, 1.9), (0.4, 1.0)], (0, 0, 0), 8, lambda i: ('wiklina2', 'wiklina', 'wiklina2', 'wiklina', 'oczodol')[i])
        for r, zz in ((1.6, 0.35), (1.55, 1.05)):
            lathe(N, [(r - 0.12, -0.12), (r, 0.0), (r - 0.12, 0.12)], (0, 0, zz), 8, lambda i: 'kora2')


def build_props():
    fish_rack('Suszarnia', 18.3, -27.6, 0.5, -74, 6.0, 7.0, 31, 4)
    fish_rack('Suszarnia', 15.6, 7.6, MUD, -36, 6.0, 7.4, 32, 4)
    # the hoard by the plaza: a nest of ribs full of what travellers lost
    N = 'Lup'
    h = V((10.4, -20.0, MUD - 0.02))
    rr = random.Random(21)
    rock(N, h + V((0.3, 0.2, 0.35)), (2.6, 2.1, 1.2), 22, top='zloto', side='zloto', sub=1)
    box(N, 'kora2', h + V((-1.3, 0.9, 1.3)), (2.2, 1.5, 1.3), (0.15, 0.1, 0.5))
    box(N, 'rdza', h + V((-1.3, 0.9, 1.3)), (2.3, 0.35, 1.4), (0.15, 0.1, 0.5))
    box(N, 'kladka', h + V((1.7, -0.6, 1.2)), (1.4, 1.4, 1.4), (0.3, 0.25, 0.9))
    disc(N, h + V((0.2, -1.9, 1.2)), (0.1, -1, 0.65), 1.25, 23, mat='szmata', boss='zloto')
    lathe(N, [(0.8, 0), (0.85, 0.5), (0.5, 1.0), (0.05, 1.25)], h + V((1.2, 1.3, 1.5)), 7, lambda i: 'metal', rot=Matrix.Rotation(0.5, 4, 'X'))
    tube(N, 'metal', [h + V((-0.2, 0.2, 1.0)), h + V((-0.8, 0.9, 4.2))], lambda t: 0.16, n=4)
    tube(N, 'zloto', [h + V((-1.2, 0.35, 3.3)), h + V((-0.25, 1.05, 3.5))], lambda t: 0.14, n=4)
    for k in range(5):
        a = TAU * k / 5 + 0.9
        o = V((math.cos(a), math.sin(a), 0))
        tube(N, 'kosc', [h + o * 2.2 - Z * 0.4, h + o * 3.2 + Z * 1.0, h + o * 2.9 + Z * 2.6], lambda t: 0.32 * (1 - t) + 0.08, n=4)
    for k in range(4):
        a = rr.uniform(0, TAU)
        rock(N, h + V((2.6 * math.cos(a), 2.4 * math.sin(a), 0.0)), (0.36, 0.34, 0.2), 24 + k, top=None, side='zloto', sub=0)
    scyl(h.x, h.y, 2.7, 0.0, 3.6)
    # the spit: a whole giant fish over the coals
    N = 'Rozen'
    with at(13.6, -4.6, MUD, 62):
        for k in range(7):
            a = TAU * k / 7
            rock(N, (2.7 * math.cos(a), 2.7 * math.sin(a), 0.2), (0.95, 0.8, 0.65), 1100 + k, top=None, side='kamien2', sub=0)
        for k in range(4):
            a = TAU * k / 4 + 0.3
            log(N, (2.0 * math.cos(a), 2.0 * math.sin(a), 0.3), (0.4 * math.cos(a), 0.4 * math.sin(a), 0.9), 0.38, mat='kora2', n=5, rng=rr)
            b = V((0.7 * math.cos(a + 0.7), 0.7 * math.sin(a + 0.7), 0.4))
            tube(N, 'plomien', [b, b + Z * 1.0, b + V((0.2, 0.1, 1.9))], lambda t: 0.6 * (1 - t) + 0.03, n=5)
        light((0, 0, 3.0), 'fire', 22, 1.2)
        FIRES.append(tuple(world((0, 0, 0.6))))
        for sg in (-1, 1):
            tusk(N, (sg * 3.9, 0, -0.6), (sg, 0), 5.4, 0.5, 0.45, mat='kosc2', n=5, seg=4)
        log(N, (-5.0, 0, 4.2), (5.0, 0, 4.2), 0.24, mat='belki', n=4, rng=rr)
        L, head = 6.2, V((3.0, 0, 4.2))
        rings = [[head + V((-t * L, r * L * 0.12 * math.sin(TAU * k / 6), r * L * 0.25 * math.cos(TAU * k / 6))) for k in range(6)]
                 for r, t in ((0.02, 0.0), (0.62, 0.12), (1.0, 0.34), (0.8, 0.58), (0.22, 0.8))]
        for i in range(4):
            for k in range(6):
                k2 = (k + 1) % 6
                q = [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]]
                m = sum(q, V()) / 4
                face(N, 'ryba_g' if k in (0, 5) else 'ryba', q, V((0, m.y, m.z - 4.2)))
        t0 = head - V((0.8 * L, 0, 0))
        both(N, 'pletwa', [t0, t0 + V((-0.3 * L, 0, 0.28 * L)), t0 - V((0.15 * L, 0, 0)), t0 + V((-0.3 * L, 0, -0.28 * L))])
        sbox(0, 0, 4.2, 2.6, 0.0, 4.4)
    # a dugout drawn up at the gate's pool, eel traps and crab pots along the water, a net on stakes
    canoe('Lodz', (17.4, -51.8, 1.25), 1.0, L=12.0, Wd=3.6, Hd=2.0)
    SOLIDS.append(('box', (11.8, 23.0), (-53.5, -50.1), (-1.2, 1.5), math.degrees(1.0)))
    for k, (m, ax) in enumerate((((20.6, -37.4, 0.7), (0.9, 0.5, -0.2)), ((33.6, 12.4, 0.3), (0.9, 0.2, -0.25)), ((-13.5, 12.6, 0.9), (-0.7, 0.7, -0.22)))):
        eel_trap('Wiersze', m, ax, 4.6, 90 + k)
    for k, (x, y, z, s) in enumerate(((19.2, -33.6, 0.4, 1.0), (17.8, -36.6, 0.8, 0.85), (-18.6, 7.2, 1.0, 1.1))):
        cage('Wiersze', x, y, z, 40 * k, s, 95 + k)
    # the frame of a stretched hide by the hall's ramp
    N = 'Skora_rama'
    with at(-11.6, 11.0, MUD, 24, lean=(-8, 0)):
        for sx in (-2.9, 2.9):
            log(N, (sx, 0, -0.8), (sx * 0.92, 0.2, 7.6), 0.36, mat='szary', n=5, rng=rr)
        for z in (0.9, 6.7):
            log(N, (-3.7, 0.05, z), (3.7, 0.15, z + 0.3), 0.3, mat='kora2', n=5, rng=rr)
        H = [V(p) for p in ((-2.1, 0.1, 1.7), (-0.2, 0.15, 1.4), (2.0, 0.1, 1.8), (2.3, 0.1, 4.2), (1.9, 0.1, 6.2), (0.0, 0.15, 5.8), (-1.9, 0.1, 6.1), (-2.4, 0.1, 4.0))]
        m = V((0, 0.35, 4.0))
        for k in range(8):
            both(N, 'skora', [H[k], H[(k + 1) % 8], m], 'skora2')
        for p in H:
            tube(N, 'rzemien', [p, p + (p - m).normalized() * 0.95], lambda t: 0.06, n=3)
        sbox(0, 0, 3.4, 0.7, 0, 7.4)
    # snares for the careless: jaws of tusks in a hoop, set at the wood's side of the plaza
    for k, (x, y) in enumerate(((-13.8, -23.2),)):
        N = 'Wnyki'
        with at(x, y, MUD - 0.05, 40 * k):
            lathe(N, [(1.75, 0.0), (1.85, 0.3), (1.5, 0.3), (1.45, 0.0)], (0, 0, 0), 10, lambda i: 'rdza')
            for q in range(10):
                a = TAU * q / 10
                o = V((math.cos(a), math.sin(a), 0))
                tube(N, 'kosc', [o * 1.65 + Z * 0.2, o * 1.75 + Z * 1.0, o * 1.3 + Z * 1.7], lambda t: 0.2 * (1 - t) + 0.03, n=3)
            rock(N, (0, 0, 0.1), (0.55, 0.5, 0.25), 1400 + k, top=None, side='rdza', sub=0)
    # roots and drowned wood along the banks, reeds, lilies
    N = 'Korzenie'
    for k, (a, b, hi, r) in enumerate((((-24.6, -19.6, 0.8), (-29.0, -14.6, -1.8), 1.8, 0.8), ((-25.5, 3.5, 0.9), (-30.5, 7.0, -1.8), 1.5, 0.7), ((22.6, 4.2, 0.9), (28.0, 7.4, -1.8), 2.2, 0.9),
                                       ((20.6, 8.6, 0.8), (22.6, 13.8, -1.8), 1.6, 0.7), ((-9.0, 12.4, 1.0), (-8.6, 18.0, -1.8), 1.7, 0.75), ((8.6, 12.2, 1.0), (11.8, 17.2, -1.8), 1.9, 0.8),
                                       ((20.6, -13.2, 0.8), (25.8, -11.0, -1.8), 1.7, 0.8), ((-17.4, -54.6, 0.9), (-17.2, -60.4, -1.8), 1.4, 0.7),
                                       ((-49.0, -38.0, 0.8), (-54.0, -34.4, -1.8), 1.6, 0.8), ((-20.0, -8.8, 0.9), (-27.0, -8.0, -1.8), 1.8, 0.8))):
        root(N, a, b, hi, r, 1450 + k)
        if k % 3 == 0:
            root(N, V(a) + V((0.7, -0.5, 0.1)), V(b) + V((2.6, 1.8, 0)), hi * 0.7, r * 0.7, 1480 + k, n=4)
    for k, (x, y, yaw) in enumerate(((-27.0, 16.6, 25), (28.0, -11.6, 100), (-29.0, -11.0, 160))):
        with at(x, y, -0.3, yaw, lean=(0, -7)):
            log(N, (-4.2, 0, 0), (4.4, 0.5, 0.2), 0.95, mat='szary', n=6, r2=0.6, seg=2, bend=0.6, rng=rr)
            log(N, (1.4, 0.2, 0.4), (2.8, 1.9, 2.6), 0.4, mat='szary', n=5, r2=0.12, rng=rr)
    for k, (x, y, n) in enumerate(((-26.6, 10.6, 7), (-24.0, -17.0, 6), (26.5, 1.5, 7), (23.6, 15.0, 7), (-20.0, 20.4, 6), (20.0, -15.6, 6), (31.0, -14.6, 7), (28.4, -26.8, 6), (-15.8, -60.2, 7), (17.4, -56.8, 7),
                                   (-51.0, -28.0, 6), (24.6, -45.6, 5))):
        reeds((x, y, -0.4), n, 1500 + k, 4.2)
    # (each on open water, by the walk audit's dump: none on the mud, none under it)
    for k, x, y in ((0, -26.4, 12.6), (1, -33.0, -12.0), (2, -29.8, -14.2), (3, 27.0, 4.6), (4, 30.4, 9.6), (5, 26.0, 8.4), (6, 24.2,
                            -18.8), (7, 30.6, -19.0), (8, 29.4, -23.4), (9, 21.6, -47.6), (10, 25.6, -55.0), (11, -13.4, -63.4), (12, -11.4, -66.0),
                            (13, 18.0, -56.6), (14, 15.6, 22.4), (15, -14.8, 22.0), (16, 35.4, 14.6), (17, 33.0, -25.0), (18, -38.4, 17.6), (19,
                            -47.8, -11.6), (20, 21.2, 20.4), (21, -20.6, 23.4), (22, 36.6, -20.6)):
        lily(x, y, 0.9 + 0.5 * ((k * 7) % 5) / 4, k)
    fungus('Grzyby', (-25.0, 0.6, MUD - 0.7), 4, 120)
    fungus('Grzyby', (16.6, 15.0, 0.4), 3, 121, 0.9)
    fungus('Grzyby', (18.6, -40.6, MUD - 0.3), 3, 122, 0.9)
    # a stone or two in the rim of the mud, tufts of bog grass
    for k in range(16):
        a = TAU * k / 16 + rr.uniform(-0.1, 0.1)
        x, y = 24.6 * math.cos(a), -3 + 16.4 * math.sin(a)
        if (abs(x) < 7 and y < -8) or (abs(x) < 6 and y > 6) or (x > 17 and -9 < y < -1) or (x < -17 and -3 < y < 4) or (-19 < x < -12 and y > 4) or (7 < x < 14 and y < -15):
            continue
        rock('Rosliny', (x, y, MUD - 0.4), (rr.uniform(1.0, 2.0), rr.uniform(0.9, 1.6), rr.uniform(0.6, 1.1)), 1600 + k, top='mech', side='mech2' if k % 3 else 'kamien2', sub=0, nz=0.7)


def build_all():
    ground()
    build_walkways()
    hall()
    hat_tower()
    tree_hut()
    hide_tent()
    shell_hut()
    scrap_shack()
    sunken_hut()
    build_totem()
    build_cauldron()
    build_gate()
    build_elite()
    build_bones()
    build_props()
    build_torches()


def cull_unseen(far=26.0, rays=44):
    """Faces nobody can see from anywhere (inside a wall, a joint, a lining, under the mud) go: from points just over each
    face a ray must get `far` studs away. A face met from its front is no cover (the game draws no backs)."""
    from mathutils.bvhtree import BVHTree
    pts, pol = [], []
    for b in GEO.values():
        for f in b.faces:
            pol.append(list(range(len(pts), len(pts) + len(f.verts))))
            pts += [v.co.copy() for v in f.verts]
    g = len(pts)   # the swamp's bed: nothing is seen under it
    pts += [V((-200, -200, -1.7)), V((200, -200, -1.7)), V((200, 200, -1.7)), V((-200, 200, -1.7))]
    pol.append([g + 3, g + 2, g + 1, g])
    tree = BVHTree.FromPolygons(pts, pol)
    dirs = []
    for i in range(rays * 2):
        z = 1 - 2 * (i + 0.5) / (rays * 2)
        a = i * 2.39996
        dirs.append(V((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z)))

    def seen(f):
        n = f.normal
        c = f.calc_center_median()
        if c.z < -1.75:
            return False
        for p in [c] + [v.co.lerp(c, 0.12) for v in f.verts] + [((v.co + w.co) / 2).lerp(c, 0.06) for v, w in zip(f.verts, list(f.verts)[1:])]:
            for d in dirs:
                if d.dot(n) < 0.05 or p.z + far * d.z < -0.6:   # (nobody looks out of the water)
                    continue
                q, left = p + n * 0.012, far
                for _ in range(12):
                    h, hn, _, dist = tree.ray_cast(q, d, left)
                    if h is None:
                        return True
                    if hn.dot(d) > 0:
                        break
                    left -= dist + 0.004
                    q = h + d * 0.004
                    if left <= 0:
                        return True
        return False
    gone = 0
    for b in GEO.values():
        b.normal_update()
        dead = [f for f in b.faces if not seen(f)]
        gone += sum(len(f.verts) - 2 for f in dead)
        bmesh.ops.delete(b, geom=dead, context='FACES')
    print('UNSEEN', gone, 'triangles out', flush=True)


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build_all()
    if '--fast' not in argv:
        cull_unseen()
    col = bpy.data.collections.new('ChatyTrolli')
    bpy.context.scene.collection.children.link(col)
    objs, _ = objects(col)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=OUT + '.glb', export_format='GLB', use_selection=True, export_yup=True, export_apply=True,
                              export_materials='EXPORT')
    print('GLB', OUT + '.glb', os.path.getsize(OUT + '.glb'), 'solids', len(SOLIDS), 'lights', len(LIGHTS), round(time.time() - t0, 1), 's', flush=True)


main()
