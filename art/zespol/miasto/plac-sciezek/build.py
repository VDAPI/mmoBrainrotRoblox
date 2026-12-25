"""miasto.plac-sciezek v1: "Plac Czterech Sciezek", the hub of the upper town at the top of the Great Stairs.

A round paved plaza (radius 30) on a terrace of the upper town. In the middle an octagonal fountain: a wide basin,
an upper bowl whose rim spills a thin curtain of water, and on a square plinth in the bowl four bronze statues of the
classes standing back to back on the corners of a diamond plinth: the knight (crested helm, heater shield), the
huntress (hood, long bow), the mage (pointed hood, staff with an orb) and the priestess (veil, bowl). Each faces "her"
exit and points the way with a long outstretched arm; a bronze jug at each statue's feet pours an arc of water into
the basin, where a flat stone compass rose points to the exits. Bronze in two tones with verdigris in the recesses.
v2 (critic v1): statues spread apart, no central pillar / lantern / gold ring, one light over the water. Four light stone paths
with dark borders run from the basin to the four exits; at the start of each path a dark disc with the class emblem
in gold (sword, bow, four-point star, water drop: no religious symbols). Exits: the Great Stairs down to the south
(two flights of ten steps with a landing), short flights down to the east and west, a flight up to the north terrace.
The ground is not flat: the north side is held by a stepped retaining wall (the hill rises behind it), the south half
ends in a parapet over a 4-5 stud drop, stairs and walls follow the slope, rocks at their feet. Eight stone benches,
four small trees in round planters, flower boxes on the north wall, nine street lanterns and four bollard lanterns
(same models as miasto.latarnia v01), and a wooden signpost with four arrow boards at the top of the stairs.

v3 (R25, after the review in the game): a closed mortar disc under the whole paving, straight class-coloured lanes from
the statues through the stairs to the four approaches, approaches on solid beds with kerbs, masonry cheek walls and
plugs beside every flight, statues 14 studs tall in pale stone with verdigris cloaks and bronze attributes (bow, censer
and book, slanted sword and shield, staff with a glowing orb), windings set explicitly (no recalc on open shells).

v4 (R25, critic v3 = 3.8): the disc is cut straight behind the sills (its round edge stuck out over the first tread as a
dark strip), narrow shallow joints on the approaches, the knight raises a guardless broadsword clear of the crowd, a
30% larger censer at arm's length, boots for the huntress, a cooler green lane in small slabs, light 1 at z 17.

v5 (R30, fourth review of the town): the statues' plinth is 35% taller (statues up by 2.63 with it, same size): two
octagonal steps in the upper bowl, a shaft with the class emblems, a three-course cornice; four iron fire bowls on
corbels at its corners between the statues; the slab at the foot of the Great Stairs is a flush threshold now.

v6 (R34, critic 3.4: small from the street): statues 1.5 times bigger (21 studs) in paler stone, the plinth's top at
15.6 (was 10.13) with a cornice flaring over the upper bowl, cloaks wrapped round the bodies so the four stand close
without touching, bigger fire bowls; only the two southern bowls carry a light. Everything outside the basin's inner
edge is v5 to the vertex (check_v06.py).

Local frame (Blender, Z up; the GLB is Y up, Blender -Y becomes glTF +Z): plaza centre at the origin, paving z = 0.
Exits: south (-Y) Great Stairs -> Hunter / rynek; east (+X) -> Priestess / Sanktuarium; north (+Y) -> Knight /
koszary; west (-X) -> Mage / Iglica. One mesh per Roblox material: object names `<part>__<RobloxMaterial>`.

python3 art/zespol/miasto/plac-sciezek/build.py [--no-render] [--shots 1,2,13,14] [--samples 32] [--res 1280x720] [--out DIR]
"""
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lantern_lib as LL  # noqa: E402

VER = 'v07b'  # R45: the signpost clear of the lantern, no green slabs in the copings and steps
argv = sys.argv[1:]
RENDER = '--no-render' not in argv
SHOTS = [16, 17]
SAMPLES = 16
RES = (1120, 630)
OUT = HERE  # renders; checks go to --out
SHOT_NO = {16: 1, 17: 2}  # from the paving, from the street 95 studs away
if '--out' in argv:
    OUT = argv[argv.index('--out') + 1]
if '--shots' in argv:
    SHOTS = [int(s) for s in argv[argv.index('--shots') + 1].split(',')]
if '--samples' in argv:
    SAMPLES = int(argv[argv.index('--samples') + 1])
if '--res' in argv:
    RES = tuple(int(v) for v in argv[argv.index('--res') + 1].split('x'))

# ------------------------------------------------------------------------------------------------------- materials
# name: (hex sRGB, roughness, metallic, emission strength, Roblox material, alpha). Palette: docs/wyglad/STYL.md.
MATS = {
    'fuga': ('#3F3D3A', 0.97, 0.0, 0, 'Slate', 1),
    'kamien': ('#8E8C88', 0.92, 0.0, 0, 'Slate', 1),
    'kamien_ciemny': ('#5E5C59', 0.94, 0.0, 0, 'Slate', 1),
    'kamien_jasny': ('#A7A49D', 0.9, 0.0, 0, 'Slate', 1),
    'plyty': ('#7E7B76', 0.92, 0.0, 0, 'Slate', 1),
    'plyty_jasne': ('#8C8982', 0.9, 0.0, 0, 'Slate', 1),
    'drewno': ('#3B2A1F', 0.88, 0.0, 0, 'Wood', 1),
    'drewno_jasne': ('#8A6E4E', 0.88, 0.0, 0, 'Wood', 1),  # the signpost's boards, dark emblems on them
    'metal': ('#1E1E22', 0.5, 0.6, 0, 'SmoothPlastic', 1),
    'zloto': ('#C9A050', 0.4, 0.85, 0, 'SmoothPlastic', 1),
    'posag': ('#C0BCB2', 0.88, 0.0, 0, 'Slate', 1),  # v6: 15% lighter than kamien_jasny, the lightest wall stone
    'braz': ('#B08D55', 0.45, 0.3, 0, 'Metal', 1),  # rubbed bronze: the class attributes, helm, belts, jugs
    'patyna': ('#6F9180', 0.88, 0.0, 0, 'Slate', 1),  # verdigris: cloaks, hoods, shield field
    'woda': ('#17585F', 0.06, 0.0, 0, 'Glass', 1),
    'woda_spad': ('#A9D2D4', 0.25, 0.0, 0, 'Glass', 0.32),
    'okna': ('#FFB35C', 0.6, 0.0, 1.25, 'Neon', 1),
    'mech': ('#3F5B33', 1.0, 0.0, 0, 'Grass', 1),
    'trawa': ('#557A45', 1.0, 0.0, 0, 'Grass', 1),
    'ziemia': ('#5F5242', 1.0, 0.0, 0, 'Ground', 1),
    'skala': ('#5C6168', 0.95, 0.0, 0, 'Rock', 1),
    'liscie': ('#3F6136', 1.0, 0.0, 0, 'Grass', 1),
    'sciezka_czerwona': ('#8F5A53', 0.92, 0.0, 0, 'Slate', 1),  # lanes: warrior, mage, hunter, priestess
    'sciezka_blekitna': ('#58718F', 0.92, 0.0, 0, 'Slate', 1),
    'sciezka_zielona': ('#5A7568', 0.92, 0.0, 0, 'Slate', 1),
    'sciezka_zlota': ('#A88E55', 0.92, 0.0, 0, 'Slate', 1),
    'kwiaty_r': ('#B5524A', 0.9, 0.0, 0, 'SmoothPlastic', 1),
    'kwiaty_z': ('#D9B44A', 0.9, 0.0, 0, 'SmoothPlastic', 1),
}
MAT_IDX = {n: i for i, n in enumerate(MATS)}
bm = bmesh.new()
FIX = bm.faces.layers.int.new('fix')  # 1 = winding set by the builder, not recalculated
LIGHTS = []  # (position, energy, label): the six PointLights of the place


def _faces(vs):
    return {f for v in vs for f in v.link_faces}


def _paint(verts, mat, smooth=False):
    i = MAT_IDX[mat]
    for f in {f for v in verts for f in v.link_faces}:
        f.material_index = i
        f.smooth = smooth
    return verts


def out(f, d, mat=None):
    """Turn face f towards d and keep that winding."""
    f.normal_update()
    if f.normal.dot(Vector(d)) < 0:
        f.normal_flip()
    f[FIX] = 1
    if mat:
        f.material_index = MAT_IDX[mat]
        f.smooth = False
    return f


def shell(fs):
    """Fix the winding of an (open) convex piece: every face away from the piece's middle."""
    vs = {v for f in fs for v in f.verts}
    c = sum((v.co for v in vs), Vector()) / len(vs)
    for f in fs:
        out(f, f.calc_center_median() - c)


def T(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def R(deg, axis):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def S(x, y, z):
    m = Matrix.Identity(4)
    m[0][0], m[1][1], m[2][2] = x, y, z
    return m


I4 = Matrix.Identity(4)


def V(x, y, z):
    return Vector((x, y, z))


def box(c, s, mat, M=I4, rotz=0.0):
    m = M @ T(*c) @ R(rotz, 'Z') @ S(*s)
    return _paint(bmesh.ops.create_cube(bm, size=1.0, matrix=m)['verts'], mat)


def block(M, u0, u1, z0, z1, y0, y1, mat, bottom=False, sides=True, top=True, back=False):
    """Box in frame M (x along, y outwards, z up); front = y1, the back (y0) face only when asked for."""
    p = [M @ Vector(v) for v in ((u0, y0, z0), (u1, y0, z0), (u1, y1, z0), (u0, y1, z0),
                                 (u0, y0, z1), (u1, y0, z1), (u1, y1, z1), (u0, y1, z1))]
    v = [bm.verts.new(q) for q in p]
    fs = [(v[3], v[2], v[6], v[7])]
    if top:
        fs.append((v[4], v[7], v[6], v[5]))
    if sides:
        fs += [(v[0], v[3], v[7], v[4]), (v[2], v[1], v[5], v[6])]
    if bottom:
        fs.append((v[0], v[1], v[2], v[3]))
    if back:
        fs.append((v[0], v[1], v[5], v[4]))
    c = sum(p, Vector()) / 8
    for f in fs:
        f = bm.faces.new(f)
        out(f, f.calc_center_median() - c)
    return _paint(v, mat)


def cyl(c, r1, r2, h, mat, seg=12, M=I4, smooth=False, rotx=0.0):
    m = M @ T(*c) @ R(rotx, 'X') @ T(0, 0, h / 2)
    vs = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h,
                               matrix=m)['verts']
    return _paint(vs, mat, smooth)


def limb(a, b, r1, r2, mat, seg=8, M=I4, smooth=True, caps=True):
    a, b = Vector(a), Vector(b)
    d = b - a
    q = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    m = M @ T(*((a + b) / 2)) @ q
    vs = bmesh.ops.create_cone(bm, cap_ends=caps, cap_tris=False, segments=seg, radius1=r1, radius2=r2,
                               depth=d.length, matrix=m)['verts']
    if not caps:
        a, b = M @ a, M @ b
        d = (b - a).normalized()
        for f in _faces(vs):
            c = f.calc_center_median() - a
            out(f, c - d * c.dot(d))
    return _paint(vs, mat, smooth)


def ball(c, r, mat, M=I4, sc=(1, 1, 1), u=8, v=5, smooth=True):
    m = M @ T(*c) @ S(*sc)
    return _paint(bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r, matrix=m)['verts'], mat, smooth)


def loft(rings, mat, M=I4, n=12, smooth=True):
    """Closed body through elliptic rings (x, y, z, rx, ry[, fold]); fold = pleat depth, every other vertex."""
    vs = []
    for g in rings:
        amp = g[5] if len(g) > 5 else 0.0
        ring = []
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            k = 1 + amp * (1 if i % 2 else -1)
            ring.append(bm.verts.new(M @ Vector((g[0] + g[3] * k * math.cos(a), g[1] + g[4] * k * math.sin(a), g[2]))))
        vs.append(ring)
    for r0, r1 in zip(vs, vs[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bm.faces.new(vs[0][::-1])
    bm.faces.new(vs[-1])
    return _paint([v for r in vs for v in r], mat, smooth)


def slab8(o, ax, side, u0, u1, w0, w1, ztop, h, mat, bottom=False, sides=True):
    """Slab in plan (u along ax, w along side) from the origin o whose top follows ztop(x, y), h thick."""
    top = []
    for u, w in ((u0, w0), (u1, w0), (u1, w1), (u0, w1)):
        p = o + ax * u + side * w
        top.append(Vector((p.x, p.y, ztop(p.x, p.y))))
    a = [bm.verts.new(p) for p in top]
    fs = [bm.faces.new(a)]
    out(fs[0], (0, 0, 1), mat)
    if sides:
        b = [bm.verts.new(p - Vector((0, 0, h))) for p in top]
        c = sum(top, Vector()) / 4 - Vector((0, 0, h / 2))
        qs = [(a[i], b[i], b[(i + 1) % 4], a[(i + 1) % 4]) for i in range(4)] + ([tuple(b)] if bottom else [])
        for q in qs:
            f = bm.faces.new(q)
            out(f, f.calc_center_median() - c, mat)


def rock(c, r, mat, sc=(1, 1, 1), seed=0):
    rr = random.Random(seed)
    m = T(*c) @ R(rr.uniform(0, 360), 'Z') @ S(*sc)
    vs = bmesh.ops.create_icosphere(bm, subdivisions=0, radius=r, matrix=m)['verts']
    for v in vs:
        v.co += Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.6, 0.6))) * r * 0.2
    return _paint(vs, mat)


def prism(pts, depth, mat, M=I4, y0=None):
    """2D outline (x, z) extruded along local Y."""
    ya = -depth / 2 if y0 is None else y0
    yb = ya + depth
    fa = [bm.verts.new(M @ Vector((x, ya, z))) for x, z in pts]
    fb = [bm.verts.new(M @ Vector((x, yb, z))) for x, z in pts]
    bm.faces.new(fa)
    bm.faces.new(list(reversed(fb)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fa[i], fb[i], fb[j], fa[j]))
    return _paint(fa + fb, mat)


def sheet(P, nu, nv, th, mat, smooth=True):
    """Closed cloth slab: P(u, v) -> Vector on the front surface, thickness `th` along the surface normal."""
    eps = 1e-3
    front, back = [], []
    for j in range(nv + 1):
        for i in range(nu + 1):
            u, v = i / nu, j / nv
            p = P(u, v)
            du = P(min(u + eps, 1), v) - P(max(u - eps, 0), v)
            dv = P(u, min(v + eps, 1)) - P(u, max(v - eps, 0))
            n = du.cross(dv).normalized()
            front.append(bm.verts.new(p))
            back.append(bm.verts.new(p + n * th * H))
    idx = lambda i, j: j * (nu + 1) + i
    for j in range(nv):
        for i in range(nu):
            a, b, c, d = idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)
            bm.faces.new((front[a], front[b], front[c], front[d]))
            bm.faces.new((back[d], back[c], back[b], back[a]))
    rim = [idx(i, 0) for i in range(nu)] + [idx(nu, j) for j in range(nv)] + \
          [idx(i, nv) for i in range(nu, 0, -1)] + [idx(0, j) for j in range(nv, 0, -1)]
    for k in range(len(rim)):
        a, b = rim[k], rim[(k + 1) % len(rim)]
        bm.faces.new((front[a], back[a], back[b], front[b]))
    return _paint(front + back, mat, smooth)


def frame(origin, t, n):
    """Local x along t, local y along n (horizontal), z up."""
    t, n = Vector(t).normalized(), Vector(n).normalized()
    m = Matrix.Identity(4)
    for r in range(3):
        m[r][0], m[r][1], m[r][2], m[r][3] = t[r], n[r], (0, 0, 1)[r], origin[r]
    return m


def polar(r, deg, z=0.0):
    a = math.radians(deg)
    return Vector((r * math.cos(a), r * math.sin(a), z))


# ------------------------------------------------------------------------------------------------- lantern kits
KITMAP = {'metal__SmoothPlastic': 'metal', 'szklo__Neon': 'okna', 'kamien__Slate': 'kamien',
          'kamien_ciemny__Slate': 'kamien_ciemny', 'kamien_jasny__Slate': 'kamien_jasny'}


class Kit:
    def __init__(self):
        self.bms = {}

    def bm(self, key):
        if key not in self.bms:
            self.bms[key] = bmesh.new()
        return self.bms[key]


def mk(fn, mat, *a, smooth=False, **kw):
    """Run a lantern_lib geometry function on the main bmesh and paint what it added."""
    n0 = len(bm.verts)
    fn(bm, *a, **kw)
    bm.verts.ensure_lookup_table()
    return _paint([bm.verts[i] for i in range(n0, len(bm.verts))], mat, smooth)


def merge_kit(kit, M):
    for key, b in kit.bms.items():
        bmesh.ops.remove_doubles(b, verts=b.verts, dist=0.0005)
        bmesh.ops.transform(b, matrix=M, verts=b.verts)
        for f in b.faces:
            f.material_index = MAT_IDX[KITMAP[key]]
            f.smooth = False
        me = bpy.data.meshes.new('tmp')
        b.to_mesh(me)
        b.free()
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)


def street_lantern(x, y, z, arm_deg, light=None):
    """miasto.latarnia variant a; arm_deg = world direction of the arm. light = PointLight energy or None (Neon)."""
    kit = Kit()
    lp = LL.build_a(kit)
    M = T(x, y, z) @ R(arm_deg, 'Z')
    merge_kit(kit, M)
    if light:
        LIGHTS.append((M @ lp, light, 'latarnia'))


def bollard(x, y, z, rot=0.0, light=None):
    kit = Kit()
    lp = LL.build_b(kit)
    M = T(x, y, z) @ R(rot, 'Z')
    merge_kit(kit, M)
    if light:
        LIGHTS.append((M @ lp, light, 'slupek'))


# ------------------------------------------------------------------------------------------------------- ground
R0 = 30.0  # plaza edge
EXITS = {'S': (-90.0, 14.0), 'E': (0.0, 10.0), 'N': (90.0, 10.0), 'W': (180.0, 10.0)}  # direction, clear width


def _sstep(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def gout(x, y):
    """Terrain outside the plaza: the hill rises to the north (+4.5 at the wall), falls to the south (-4.5 at the
    parapet, about -10 at the foot of the Great Stairs), east and west sit about two studs below the paving."""
    r = max(math.hypot(x, y), 1e-6)
    s = y / r
    if s >= 0:
        base = -2.0 + 6.5 * s ** 0.8
        k = 0.03 + 0.1 * s
    else:
        base = -2.0 + 2.5 * s
        k = -0.03 + 0.16 * s
    z = base + k * (r - R0)
    z += 0.6 * math.sin(x * 0.13 + 0.4) * math.cos(y * 0.11) * _sstep(R0 + 2, R0 + 10, r)
    # v3: east and west the ground eases to the upper town's level (tools/kit/town_models.py plac_ground, PLAC_SITE)
    w = _sstep(34.0, 52.0, r) * (1 - _sstep(9.0, 20.0, abs(y)))
    return z + (-0.5 - z) * w


def ang_dist(a, b):
    return abs((a - b + 180) % 360 - 180)


def in_exit(deg, r=R0, pad=0.0):
    for d, w in EXITS.values():
        half = math.degrees(math.asin(min(1.0, (w / 2 + 1.2 + pad) / r)))
        if ang_dist(deg, d) < half:
            return True
    return False


def wall_ring():
    """64 chords around the plaza: retaining wall (north, the hill is higher) or outer wall + parapet (south)."""
    N = 64
    rng = random.Random(11)
    for k in range(N):
        a0, a1 = 360.0 * k / N, 360.0 * (k + 1) / N
        am = (a0 + a1) / 2
        if in_exit(am):
            continue
        t = gout(*polar(R0 + 0.8, am)[:2])
        p0, p1 = polar(R0, a0), polar(R0, a1)
        L = (p1 - p0).length
        tan = (p1 - p0).normalized()
        inward = -polar(1, am)
        if t > 0.6:  # retaining wall faces the plaza; coping stepped in half studs
            top = math.ceil(t * 2) / 2 + 0.4
            M = frame(p0, tan, inward)
            block(M, -0.05, L + 0.05, -0.3, top, -1.2, -0.08, 'fuga', sides=False, top=False, back=True)
            z = 0.0
            row = 0
            while z < top - 0.3:
                h = min(1.25, top - z)
                cuts = [0.0, L] if row % 2 else [0.0, L * rng.uniform(0.4, 0.6), L]
                for u0, u1 in zip(cuts, cuts[1:]):
                    if u1 - u0 < 0.4:
                        continue
                    m = rng.choice(('kamien', 'kamien', 'kamien_ciemny', 'kamien_jasny'))
                    d = rng.uniform(0.0, 0.08)
                    block(M, u0 + 0.09, u1 - 0.09, z + 0.09, z + h - 0.09, -0.6, d, m, sides=False)
                z += h
                row += 1
            block(M, -0.12, L + 0.12, top, top + 0.4, -1.4, 0.3, 'kamien' if rng.random() < 0.18 else 'kamien_jasny',
                  bottom=True, back=True)
            if t > 2.5 and k % 2 == 0:  # flower box on the coping
                fb = M @ Vector((L / 2, -0.5, top + 0.4))
                box((fb.x, fb.y, fb.z + 0.35), (2.2, 0.8, 0.7), 'drewno', rotz=am + 90)
                for j in range(4):
                    q = fb + tan * (-0.8 + 0.55 * j)
                    box((q.x, q.y, q.z + 0.85), (0.5, 0.55, 0.42), 'kwiaty_r' if (j + k) % 3 else 'kwiaty_z',
                        rotz=am + 25 * j)
        else:  # outer face down to the slope, parapet on the plaza edge
            bot = t - 1.0
            M = frame(p0 + polar(0.35, am), tan, -inward)
            block(M, -0.05, L + 0.05, bot, 0.0, -1.0, -0.08, 'fuga', sides=False, top=False)
            z = t - 0.5  # the facing starts just under the ground, the core goes deeper
            row = 0
            while z < -0.2:
                h = min(1.2, -z)
                cuts = [0.0, L] if row % 2 else [0.0, L * rng.uniform(0.4, 0.6), L]
                for u0, u1 in zip(cuts, cuts[1:]):
                    if u1 - u0 < 0.4:
                        continue
                    m = rng.choice(('kamien', 'kamien_ciemny', 'kamien_ciemny', 'kamien'))
                    block(M, u0 + 0.09, u1 - 0.09, z + 0.09, z + h - 0.09, -0.6, rng.uniform(0, 0.08), m,
                          sides=False, top=False)
                z += h
                row += 1
            pm = 'kamien_ciemny' if k % 4 == 0 else 'kamien'
            Mp = frame(polar(R0 + 0.05, am), tan, -inward)
            last = in_exit(am - 360 / N) or in_exit(am + 360 / N)  # open end by a flight
            block(Mp, -L / 2 - 0.03, L / 2 + 0.03, -0.1, 1.1, -0.45, 0.45, pm, sides=last, top=False, back=True)
            block(Mp, -L / 2 - 0.06, L / 2 + 0.06, 1.1, 1.36, -0.63, 0.63,
                  'kamien' if rng.random() < 0.12 else 'kamien_jasny', sides=last, back=True)
            if k in (39, 56):  # piers with bollard lanterns on the south-west and south-east diagonals
                c = polar(R0 + 0.05, am, 0.8)
                box(c, (1.5, 1.5, 1.6), 'kamien_ciemny', rotz=am + 90)
                bollard(c.x, c.y, 1.6, am)
            if t < -3.0 and k % 5 == 0:  # rocks at the foot of the wall
                for j in range(2):
                    rp = polar(R0 + 1.8 + j * 1.4, am + (j - 0.5) * 3)
                    rock((rp.x, rp.y, gout(rp.x, rp.y) + 0.2), 1.0 + 0.4 * j, 'skala', sc=(1.3, 1.0, 0.7),
                         seed=k * 7 + j)


LANE = 3.1  # half width of the straight lanes to the exits
LANE_MAT = {'hunter': 'sciezka_zielona', 'cleric': 'sciezka_zlota', 'warrior': 'sciezka_czerwona',
            'mage': 'sciezka_blekitna'}
EXIT_MAT = {-90.0: 'sciezka_zielona', 0.0: 'sciezka_zlota', 90.0: 'sciezka_czerwona', 180.0: 'sciezka_blekitna'}


def clip(poly, n, d):
    """Convex polygon cut to the half plane p.n >= d (x, y)."""
    res = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        a, b = p.x * n.x + p.y * n.y - d, q.x * n.x + q.y * n.y - d
        if a >= 0:
            res.append(p)
        if (a < 0) != (b < 0):
            res.append(p.lerp(q, a / (a - b)))
    return res


def area(poly):
    return abs(sum(p.x * q.y - q.x * p.y for p, q in zip(poly, poly[1:] + poly[:1]))) / 2


def paving():
    """Slabs (top 0.07..0.13) over a closed mortar disc (top -0.08, 1.4 deep, out under the walls); a straight lane to
    every exit: a class-coloured band between light slabs and dark borders, ending in a stone sill at the stairs."""
    rng = random.Random(5)
    rim = [polar(R0 + 0.25, 360 * i / 64) for i in range(64)]
    for d in (-90.0, 0.0, 180.0):  # straight behind the sills: a round edge would lie on the first tread
        rim = clip(rim, -polar(1, d), -(R0 - 0.8))
    n = len(rim)
    a = [bm.verts.new((p.x, p.y, -0.08)) for p in rim]
    b = [bm.verts.new((p.x, p.y, -1.5)) for p in rim]
    out(bm.faces.new(a), (0, 0, 1), 'fuga')
    out(bm.faces.new(b), (0, 0, -1), 'fuga')
    for i in range(n):
        j = (i + 1) % n
        out(bm.faces.new((a[i], a[j], b[j], b[i])), (rim[i] + rim[j]) / 2, 'fuga')
    r = 11.4
    w = 1.9
    while r < R0 - 0.2:
        r1 = min(r + w, R0 - 0.1)
        rm = (r + r1) / 2
        cnt = max(12, round(2 * math.pi * rm / 2.5))
        off = rng.uniform(0, 360)
        for i in range(cnt):
            a0 = off + 360 * i / cnt
            a1 = off + 360 * (i + 1) / cnt
            m = rng.choice(('plyty', 'plyty', 'plyty_jasne', 'kamien'))
            g = 0.09
            ga = math.degrees(g / rm)
            z = rng.uniform(0.07, 0.13)
            q = [polar(r + g, a0 + ga, z), polar(r + g, a1 - ga, z), polar(r1 - g, a1 - ga, z),
                 polar(r1 - g, a0 + ga, z)]
            pieces = [q]
            for d, _ in EXITS.values():  # the lane cuts the ring
                if ang_dist((a0 + a1) / 2, d) > 40:
                    continue
                sd = polar(1, d + 90)
                pieces = [clip(q, sd, LANE + 0.09), clip(q, -sd, LANE + 0.09)]
            for q in pieces:
                if len(q) > 2 and area(q) > 0.4:
                    out(bm.faces.new([bm.verts.new(p) for p in q]), (0, 0, 1), m)
        r = r1
    for d, wx in EXITS.values():
        ax, sd = polar(1, d), polar(1, d + 90)
        O = Vector((0, 0, 0))
        end = 27.35 if d == 90.0 else 28.7
        rows = 6
        st = (end - 11.25) / rows
        for i in range(rows):
            u0, u1 = 11.25 + st * i + 0.08, 11.25 + st * (i + 1) - 0.08
            z = rng.uniform(0.09, 0.14)
            top = lambda x, y: z
            for w0, w1, m in ((-LANE, -2.55, 'kamien_ciemny'), (2.55, LANE, 'kamien_ciemny'),
                              (-2.4, -1.5, 'kamien_jasny'), (1.5, 2.4, 'kamien_jasny')):
                slab8(O, ax, sd, u0, u1, w0, w1, top, 0, m, sides=False)
            if d == -90.0:  # small setts: the wide green slabs looked like a lawn
                for j in range(2):
                    v0, v1 = u0 + (st / 2) * j, u0 + (st / 2) * (j + 1) - 0.16 + 0.04
                    cs = (-1.35, -0.45, 0.45, 1.35) if j else (-1.35, 0.0, 1.35)
                    for w0, w1 in zip(cs, cs[1:]):
                        zz = rng.uniform(0.09, 0.14)
                        slab8(O, ax, sd, v0, v1, w0 + (0.04 if w0 > -1.3 else 0), w1 - (0.04 if w1 < 1.3 else 0),
                              lambda x, y: zz, 0, EXIT_MAT[d], sides=False)
            elif i % 2:
                slab8(O, ax, sd, u0, u1, -1.35, 1.35, top, 0, EXIT_MAT[d], sides=False)
            else:
                slab8(O, ax, sd, u0, u1, -1.35, -0.08, top, 0, EXIT_MAT[d], sides=False)
                slab8(O, ax, sd, u0, u1, 0.08, 1.35, top, 0, EXIT_MAT[d], sides=False)
        if d != 90.0:  # sill over the round edge of the disc, straight to the first tread
            M = frame(O, ax, sd)
            h = wx / 2
            block(M, 28.72, R0 - 0.3, -3.0, 0.02, -h, h, 'kamien', back=True)
            for w0, w1, m in ((-h, -LANE - 0.04, 'kamien'), (-LANE + 0.04, -1.4, 'kamien_jasny'),
                              (-1.32, 1.32, EXIT_MAT[d]), (1.4, LANE - 0.04, 'kamien_jasny'),
                              (LANE + 0.04, h, 'kamien')):
                block(M, 28.78, R0 - 0.28, -0.2, 0.17, w0, w1, m, back=True)


def terrain():
    """Polar skirt from the wall (r 30) to r 52 following gout; holes for the flights."""
    rs = [R0, 38.0, 52.0]
    N = 64
    rng = random.Random(9)
    grid = [[None] * N for _ in rs]
    for i, r in enumerate(rs):
        for k in range(N):
            a = 360.0 * k / N
            p = polar(r, a)
            z = gout(p.x, p.y)
            if i == 0:
                z = gout(*polar(R0 + 0.8, a + 180.0 / N)[:2]) + (0.35 if z > 0.6 else -0.6)
            if 0 < i < len(rs) - 1 and p.y < 20 and in_exit(a, r, pad=1.5):
                z -= 1.6  # under the solid beds of the approaches
            grid[i][k] = bm.verts.new((p.x, p.y, z))
    for i in range(len(rs) - 1):
        for k in range(N):
            j = (k + 1) % N
            am = 360.0 * (k + 0.5) / N
            rm = (rs[i] + rs[i + 1]) / 2
            c = polar(rm, am)
            if rm < 37.0 and c.y > 20 and in_exit(am, rm, pad=-0.6):  # the north flight climbs through the hill
                continue
            f = bm.faces.new((grid[i][k], grid[i][j], grid[i + 1][j], grid[i + 1][k]))
            # the skirt is part of `skala`: the game hides it (Data/Town hide), it only keeps the box and the renders
            out(f, (0, 0, 1), 'skala')
    # a few boulders on the slopes
    for k in range(3):
        a = rng.uniform(0, 360)
        if in_exit(a, 40, pad=2):
            continue
        p = polar(rng.uniform(34, 49), a)
        if abs(p.x) < 11 and p.y < -20:
            continue
        rock((p.x, p.y, gout(p.x, p.y) + 0.1), rng.uniform(0.8, 1.6), 'skala', sc=(1.3, 1.0, 0.65), seed=k + 40)


def cheek(M, xa, xb, bot, top, yy, s, k, rng, gz):
    """One step of a cheek wall: a closed mortar core faced with stone blocks (courses on one grid of heights) outside,
    a plain dressed face to the treads, a coping slab in two."""
    y_in, y_out = yy - s * 0.6, yy + s * 0.5
    block(M, xa - 0.02, xb + 0.02, bot, top, y_in, y_out, 'fuga', back=True)
    block(M, xa + 0.04, xb - 0.04, top - 2.6, top - 0.04, yy, yy - s * 0.66, 'kamien', sides=False, top=False)
    H_ = 1.15
    c = math.floor((gz - 0.9) / H_)  # nothing under the ground but the core
    while c * H_ < top - 0.25:
        za, zb = max(bot, c * H_), min(top, (c + 1) * H_)
        if zb - za > 0.3:
            xm = xa + (xb - xa) * (0.62 if c % 2 else 0.36)
            for ua, ub in ((xa, xm), (xm, xb)):
                block(M, ua + 0.06, ub - 0.06, za + 0.06, zb - 0.06, yy, yy + s * rng.uniform(0.6, 0.7),
                      rng.choice(('kamien', 'kamien', 'kamien_ciemny', 'kamien_jasny')), sides=False, top=False)
        c += 1
    block(M, xa - 0.08, xb + 0.08, top, top + 0.28, yy - 0.8, yy + 0.8, 'kamien_jasny' if k % 4 else 'kamien',
          back=True)


def flight(deg, width, z0, z1, r0, r1, cheek_rail=True, landing_end=False):
    """Straight flight along direction deg from radius r0 (height z0) to r1 (z1). Cheek walls on both sides.
    Returns the frame (x along the flight, y across)."""
    ax = polar(1, deg)
    M = frame(Vector((0, 0, 0)), ax, polar(1, deg + 90))
    n = max(2, round(abs(z1 - z0) / 0.5))
    rise = (z1 - z0) / n
    run = (r1 - r0) / n
    up = z1 > z0
    rng = random.Random(int(deg * 7 + r0))
    for i in range(n):
        top = z0 + rise * (i + 1)
        xa, xb = r0 + run * i, r0 + run * (i + 1)
        if up:
            xb = r1 + 0.5 if i == n - 1 else xb + 0.02
        block(M, xa, xb, min(z0, z1) - 3.0, top, -width / 2, width / 2, 'kamien_jasny' if i % 2 else 'kamien')
    for j in range(0, n, 2):  # stepped cheek walls, one step per two treads
        xa, xb = r0 + run * j, r0 + run * min(j + 2, n)
        top = z0 + rise * (min(j + 2, n) if up else j + 1)
        for s in (-1, 1):
            yy = s * (width / 2 + 0.6)
            p = M @ Vector(((xa + xb) / 2, yy, 0))
            gz = gout(p.x, p.y)
            ch_top = max(top + (1.0 if cheek_rail else 0.3), gz + 0.4)
            cheek(M, xa, xb, min(gz, min(z0, z1)) - 2.2, ch_top, yy, s, j // 2, rng, gz)
            if not up and rng.random() < 0.2:
                q = M @ Vector(((xa + xb) / 2, yy + s * 1.2, 0))
                rock((q.x, q.y, gout(q.x, q.y)), 0.8, 'skala', sc=(1.2, 1.0, 0.7), seed=j * 13 + int(deg))
    return M


def approach(deg, width, r0, rows, step, segs, zfun):
    """Paved approach beyond a flight on a solid mortar bed (sides 2.6 deep into the ground) between stone kerbs. The
    bed is one closed piece per `segs` rows: the game cuts the east and north approach short by whole pieces."""
    rng = random.Random(int(deg) + 3)
    ax, side = polar(1, deg), polar(1, deg + 90)
    O = Vector((0, 0, 0))
    h = width / 2
    # level across (the ground tilts there: the uphill kerb rises with it), linear along each piece of the bed
    knots = [r0]
    for cnt in segs:
        knots.append(knots[-1] + cnt * step)

    def axis(x, y):
        u = min(max(x * ax.x + y * ax.y, knots[0]), knots[-1])
        for a, b in zip(knots, knots[1:]):
            if u <= b + 1e-4:
                za, zb = (zfun(ax.x * k, ax.y * k) for k in (a, b))
                return za + (zb - za) * (u - a) / (b - a)

    bed = lambda x, y: axis(x, y) + 0.22
    top = lambda x, y: axis(x, y) + 0.32

    def kerb(x, y):
        u, w = x * ax.x + y * ax.y, x * side.x + y * side.y
        p = ax * u + side * math.copysign(h + 1.2, w)
        return max(axis(x, y) + 0.5, min(zfun(p.x, p.y) + 0.25, axis(x, y) + 1.8))

    i0 = 0
    for k, cnt in enumerate(segs):
        u0, u1 = r0 + i0 * step, r0 + (i0 + cnt) * step
        slab8(O, ax, side, u0, u1, -h, h, bed, 2.6, 'fuga', bottom=True)
        for s in (-1, 1):
            for j in range(cnt // 2 or 1):
                a, b = u0 + (u1 - u0) * j / (cnt // 2 or 1), u0 + (u1 - u0) * (j + 1) / (cnt // 2 or 1)
                slab8(O, ax, side, a + 0.03, b - 0.03, min(s * h, s * (h + 0.7)), max(s * h, s * (h + 0.7)), kerb, 2.9,
                      ('kamien_ciemny', 'kamien')[(j + k) % 2], bottom=True)
        i0 += cnt
    assert i0 == rows
    for i in range(rows):
        cols = [-h, -1.4, 1.4, h] if i % 2 else [-h, -(h + 1.4) / 2 - 0.3, -1.4, 1.4, (h + 1.4) / 2 + 0.3, h]
        for w0, w1 in zip(cols, cols[1:]):
            mid = w0 > -1.5 and w1 < 1.5
            slab8(O, ax, side, r0 + i * step + 0.035, r0 + (i + 1) * step - 0.035, w0 + 0.035, w1 - 0.035, top, 0.2,
                  EXIT_MAT[deg] if mid else rng.choice(('plyty', 'plyty_jasne', 'kamien')))


def apron(M, u0, u1, h, z):
    """v5: threshold at the foot of the Great Stairs, one low riser under the last tread, level with the street. Its
    edge is one course of solid stone 2.7 deep: no bed in sight, nothing juts out."""
    rng = random.Random(33)
    e = 1.1
    block(M, u0, u1 - 0.3, z - 1.2, z - 0.06, -h + 0.3, h - 0.3, 'fuga', sides=False, back=False)
    n = 6
    for i in range(n):  # front course
        a, b = -h + 2 * h * i / n, -h + 2 * h * (i + 1) / n
        block(M, u1 - e, u1, z - 2.7, z, a + (0.03 if i else 0), b - (0.03 if i < n - 1 else 0),
              ('kamien', 'kamien_jasny')[i % 2], back=True)
    for s in (-1, 1):  # sides
        w0, w1 = sorted((s * h, s * (h - e)))
        um = u0 + (u1 - e - u0) * 0.52
        for k, (a, b) in enumerate(((u0, um), (um + 0.05, u1 - e - 0.05))):
            block(M, a, b, z - 2.7, z, w0, w1, ('kamien_jasny', 'kamien')[k], back=True)
    rows = 3
    st = (u1 - e - u0) / rows
    hi = h - e - 0.06
    for i in range(rows):
        cols = [-hi, -4.0, -1.4, 1.4, 4.0, hi] if i % 2 else [-hi, -3.2, -1.4, 1.4, 3.2, hi]
        for w0, w1 in zip(cols, cols[1:]):
            mid = -1.5 < w0 and w1 < 1.5
            block(M, u0 + i * st + 0.03, u0 + (i + 1) * st - 0.03, z - 0.2, z, w0 + 0.03, w1 - 0.03,
                  'sciezka_zielona' if mid else rng.choice(('plyty', 'plyty_jasne', 'kamien')), back=True)


def exits():
    # Great Stairs, south: 10 steps, landing, 10 steps (z 0 -> -5 -> -10)
    flight(-90, 14.0, 0.0, -5.0, R0 - 0.4, R0 + 11.6)
    M = frame(Vector((0, 0, 0)), polar(1, -90), polar(1, 0))
    rng = random.Random(21)
    block(M, R0 + 11.6, R0 + 16.4, -8.0, -5.1, -7.0, 7.0, 'fuga', back=True, bottom=True)
    block(M, R0 + 16.38, R0 + 16.61, -8.0, -5.09, -7.0, 7.0, 'kamien', top=False)  # the riser of the landing edge
    for i in range(3):
        cols = [-7, -4.2, -1.4, 1.4, 4.2, 7] if i % 2 else [-7, -3.4, -1.4, 1.4, 3.4, 7]
        for j, (w0, w1) in enumerate(zip(cols, cols[1:])):
            block(M, R0 + 11.62 + i * 1.66, R0 + 11.62 + (i + 1) * 1.66 - (0.07 if i < 2 else -0.03), -5.3, -5.0, w0 + 0.035, w1 - 0.035,
                  'sciezka_zielona' if j == 2 else ('plyty', 'plyty_jasne', 'kamien')[(i + j) % 3], back=True)
    for s in (-1, 1):
        yy = s * 7.6
        for k in range(2):
            cheek(M, R0 + 11.6 + 2.5 * k, R0 + 14.1 + 2.5 * k, -11.0, -4.0, yy, s, k + 1, rng, -8.5)
        c = M @ Vector((R0 + 14.1, yy, 0))
        box((c.x, c.y, -3.0), (1.5, 1.5, 1.5), 'kamien_ciemny')
        bollard(c.x, c.y, -2.25)
    flight(-90, 14.0, -5.0, -10.0, R0 + 16.6, R0 + 28.6)
    apron(M, R0 + 28.6, R0 + 35.0, 7.7, -10.3)
    # east and west: down to the terrain; north: up to the hill terrace
    for d in (0.0, 180.0):
        g = gout(*polar(R0 + 5.5, d)[:2]) + 0.3
        flight(d, 10.0, 0.0, g, R0 - 0.4, R0 + 5.0)
        approach(d, 10.0, R0 + 5.0, 10, 1.3, (3, 3, 4), gout)
    g = gout(*polar(R0 + 6.5, 90)[:2]) + 0.3
    flight(90, 10.0, 0.0, g, R0 - 2.6, R0 + 5.5, cheek_rail=False)
    approach(90.0, 10.0, R0 + 6.0, 12, 1.2, (2, 5, 5), gout)
    # plugs between the round wall and the straight cheeks
    for d, w in EXITS.values():
        M = frame(Vector((0, 0, 0)), polar(1, d), polar(1, d + 90))
        for s in (-1, 1):
            a, b = sorted((s * (w / 2 + 0.05), s * (w / 2 + 2.3)))
            p = M @ Vector((R0 + 0.8, s * (w / 2 + 1.5), 0))
            gz = gout(p.x, p.y)
            x0 = math.sqrt(R0 ** 2 - (w / 2 + 2.3) ** 2) - 0.35
            tp = gz + 0.5 if d == 90.0 else 0.1
            block(M, x0, R0 + 0.75, min(gz, 0) - 2.5, tp, a, b, 'kamien', back=True, bottom=True)


# ------------------------------------------------------------------------------------------------------ emblems

def emblem_polys(kind):
    """Class emblems as 2D outlines in [-1, 1] (x, z). No religious symbols: the priestess has a water drop."""
    if kind == 'warrior':  # heater shield split by a slanted band (no sword: its guard makes a cross)
        o = [Vector(p) for p in ((-0.8, 0.95), (-0.8, 0.05), (-0.5, -0.55), (0.0, -1.0), (0.5, -0.55), (0.8, 0.05),
                                 (0.8, 0.95))]
        n = Vector((0.5, 0.866))
        return [[tuple(p) for p in clip(o, n, 0.16)], [tuple(p) for p in clip(o, -n, 0.12)]]
    if kind == 'hunter':  # bow and arrow
        bow = []
        for i in range(9):
            a = math.radians(-65 + 130 * i / 8)
            bow.append((-0.55 + math.cos(a) * 1.0, math.sin(a) * 1.0))
        for i in range(8, -1, -1):
            a = math.radians(-62 + 124 * i / 8)
            bow.append((-0.55 + math.cos(a) * 0.8, math.sin(a) * 0.86))
        arrow = [(-0.6, -0.06), (0.62, -0.06), (0.62, -0.2), (1.0, 0.0), (0.62, 0.2), (0.62, 0.06), (-0.6, 0.06)]
        return [bow, arrow]
    if kind == 'mage':  # eight-point star
        pts = []
        for i in range(16):
            a = math.radians(90 + 22.5 * i)
            r = (1.0 if i % 4 == 0 else 0.8) if i % 2 == 0 else 0.42
            pts.append((math.cos(a) * r, math.sin(a) * r))
        return [pts]
    pts = []  # priestess: a water drop (no religious symbols)
    for i in range(13):
        a = math.radians(-90 + 360 * i / 13)
        pts.append((math.cos(a) * 0.62, -0.28 + math.sin(a) * 0.62))
    pts = [p for p in pts if p[1] < 0.15] + [(0.0, 1.0)]
    pts.sort(key=lambda q: math.atan2(q[1] + 0.28, q[0]))
    return [pts]


def emblem(kind, M, size, depth=0.08, mat='zloto'):
    for poly in emblem_polys(kind):
        prism([(x * size, z * size) for x, z in poly], depth, mat, M)


# ------------------------------------------------------------------------------------------------------- statues

H = 21.0  # statue height (studs), v6: 14 * 1.5
PED_R = 6.1  # statue pedestal centre distance from the fountain axis
PED_TOP = 15.6  # v5: 10.13
CLASSES = [  # facing (deg) = its exit, side of the attribute arm (local x), kind
    ('hunter', -90.0, 1),
    ('cleric', 0.0, 1),
    ('warrior', 90.0, -1),
    ('mage', 180.0, 1),
]
PARTS = {}  # name -> vertices: the pieces the check tests against each other


def verts_from(old):
    # not by index: bmesh reuses the slots of deleted vertices
    return [v for v in bm.verts if v not in old]


def cloak(W, z_top, z_end, w0, w1, y0=0.085, th=0.016, folds=7, nu=6, nv=4, mat='patyna'):
    def P(u, v):
        x = (u - 0.5) * (w0 + (w1 - w0) * v)
        z = z_top - (z_top - z_end) * v
        y = y0 + 0.07 * v + 0.022 * math.sin(u * math.pi * folds) * (0.25 + v)
        y += 0.04 * math.sin(v * math.pi) * (1 - abs(u - 0.5) * 2)
        y -= 0.09 * v * (2 * u - 1) ** 2  # v6: the sides wrap forwards, clear of the neighbours
        return W @ Vector((x, y, z))
    sheet(P, nu, nv, th, mat)


def statue(kind, face_deg, a):
    """v3: pale stone figures, verdigris cloaks and hoods, bronze attributes held away from the body on side `a`, so
    each class reads by its outline from 60 studs. Units of H, local front -Y."""
    base = polar(PED_R, face_deg, PED_TOP)
    W = T(*base) @ R(face_deg + 90.0, 'Z') @ S(H, H, H)
    ST, BR, PA = 'posag', 'braz', 'patyna'
    robe = kind in ('mage', 'cleric')
    sw = 0.9 if kind in ('hunter', 'cleric') else 1.0

    def arm(sh, el, ha, r=0.036, mat=ST, sleeve=False):
        ball(sh, r * 1.35, mat, M=W, u=7, v=4)
        limb(sh, el, r * 1.15, r, mat, M=W, seg=7, caps=False)
        ball(el, r * 1.12, mat, M=W, u=6, v=3)
        if sleeve:  # wide sleeve hanging from the forearm
            limb(el, Vector(el).lerp(Vector(ha), 0.8) + V(0, 0, -0.02), r * 1.05, 0.066, mat, M=W, seg=10)
        limb(el, ha, r * 0.95, 0.024, ST if sleeve else mat, M=W, seg=7, caps=False)
        ball(ha, 0.032, ST, M=W, sc=(1, 1, 1.1), u=6, v=4)

    def head(yaw=0.0, beard=False):
        F = W @ R(yaw, 'Z')
        limb((0, 0, 0.8), (0, -0.004, 0.88), 0.042, 0.034, ST, M=F, seg=8)
        loft([(0, -0.03, 0.858, 0.018, 0.02), (0, -0.018, 0.872, 0.036, 0.042), (0, -0.01, 0.9, 0.046, 0.054),
              (0, -0.008, 0.935, 0.05, 0.058), (0, 0.0, 0.965, 0.04, 0.046), (0, 0.004, 0.98, 0.016, 0.02)], ST, F, n=8)
        prism([(-0.062, 0.93), (-0.08, 0.898), (-0.055, 0.896)], 0.016, ST, F @ R(90, 'Z'))  # nose
        box((0, -0.06, 0.934), (0.072, 0.02, 0.012), ST, M=F)  # brow
        for s in (-1, 1):
            box((s * 0.02, -0.0605, 0.921), (0.02, 0.008, 0.01), 'fuga', M=F)  # eye shadow
        box((0, -0.06, 0.88), (0.03, 0.012, 0.006), 'kamien', M=F)  # mouth
        return F

    def hood(F, peak):
        """Open-faced hood: a rim round the face, the bag behind it, a drape on the shoulders."""
        loft([(0, 0.01, 0.775, 0.15 * sw, 0.1), (0, 0.012, 0.82, 0.115 * sw, 0.085), (0, 0.02, 0.862, 0.064, 0.06)],
             PA, W, n=10)
        rim = []
        for i in range(7):
            t = math.radians(-125 + 250 * i / 6)
            rim.append((0.066 * math.sin(t), -0.036 - 0.012 * math.cos(t), 0.915 + 0.075 * math.cos(t)))
        for p, q in zip(rim, rim[1:]):
            limb(p, q, 0.018, 0.018, PA, M=F, seg=4)
        ball((0, 0.03, 0.925), 0.073, PA, M=F, sc=(1.0, 0.9, 1.08), u=8, v=5)
        for p, q, r0, r1 in peak:
            limb(p, q, r0, r1, PA, M=F, seg=8)

    if robe:  # pleated robe to the ground
        k = 0.153 if kind == 'mage' else 0.147
        loft([(0, 0.01, 0.0, k, k * 0.95, 0.09), (0, 0.008, 0.03, k * 0.97, k * 0.92, 0.09),
              (0, 0.004, 0.25, 0.125, 0.112, 0.07), (0, 0, 0.45, 0.1, 0.085, 0.04), (0, 0, 0.585, 0.08, 0.064, 0.0)],
             ST, W, n=16, smooth=False)
    else:
        for s in (-1, 1):
            fwd = -0.05 if s == a else 0.03
            hip, knee, ank = V(s * 0.05, 0, 0.5), V(s * 0.072, fwd * 0.7 - 0.012, 0.28), V(s * 0.082, fwd, 0.05)
            limb(hip, knee, 0.06, 0.044, ST, M=W, seg=8, caps=False)
            leg = BR if kind == 'warrior' else PA  # greaves / knee boots
            limb(knee, ank, 0.045, 0.032, leg, M=W, seg=8, caps=False)
            ball(knee + V(0, -0.012, 0), 0.044, leg, M=W, u=6, v=4)
            ball(ank + V(0, -0.035, -0.022), 0.038, leg, M=W, sc=(0.85, 1.75, 0.75), u=7, v=4)
            if kind == 'hunter':  # turned-down cuff under the knee
                limb(knee.lerp(ank, 0.3), knee + V(0, 0, 0.012), 0.05, 0.061, PA, M=W, seg=8, smooth=False)
        # tunic / fauld with pleats
        z = 0.33 if kind == 'hunter' else 0.39
        loft([(0, 0, z, 0.135, 0.11, 0.07), (0, 0, 0.48, 0.108, 0.088, 0.04), (0, 0, 0.585, 0.08, 0.064)], ST, W, n=14,
             smooth=False)
    # torso in one piece, belt
    loft([(0, 0, 0.56, 0.082 * sw, 0.066), (0, 0, 0.62, 0.08 * sw, 0.064), (0, -0.008, 0.71, 0.108 * sw, 0.082),
          (0, -0.004, 0.77, 0.122 * sw, 0.076), (0, 0, 0.812, 0.09 * sw, 0.056), (0, 0, 0.835, 0.04, 0.038)], ST, W, n=10)
    loft([(0, 0, 0.555, 0.092, 0.076), (0, 0, 0.592, 0.09, 0.074)], BR, W, n=10, smooth=False)
    box((0, -0.076, 0.573), (0.045, 0.014, 0.045), BR, M=W)

    sa, so = V(a * 0.125 * sw, 0, 0.785), V(-a * 0.125 * sw, 0, 0.785)
    if kind == 'warrior':
        F = head()
        # breastplate, pauldrons, open helm with cheek guards and a tall crest
        loft([(0, -0.012, 0.615, 0.086, 0.07), (0, -0.018, 0.7, 0.116, 0.088), (0, -0.012, 0.77, 0.118, 0.08),
              (0, -0.004, 0.8, 0.07, 0.056)], BR, W, n=10)
        loft([(0, 0.006, 0.935, 0.062, 0.07), (0, 0.006, 0.965, 0.058, 0.066), (0, 0.006, 0.995, 0.036, 0.042),
              (0, 0.006, 1.008, 0.01, 0.012)], BR, F, n=12)
        limb((0, 0.03, 0.95), (0, 0.045, 0.85), 0.055, 0.062, BR, M=F, seg=9)
        for s in (-1, 1):
            box((s * 0.052, -0.022, 0.895), (0.012, 0.05, 0.085), BR, M=F)
            ball(V(s * 0.145, 0, 0.8), 0.068, BR, M=W, sc=(1.1, 1.15, 0.75), u=8, v=4)
        crest = [(-0.05, 0.99), (-0.05, 1.05), (-0.01, 1.095), (0.05, 1.1), (0.11, 1.06), (0.14, 0.98), (0.135, 0.87),
                 (0.1, 0.9), (0.08, 0.97), (0.03, 1.0)]
        prism(crest, 0.05, PA, F @ R(90, 'Z'))
        # broadsword raised slantwise over the crowd; a round knob instead of a guard (never a cross)
        ha = V(a * 0.27, -0.25, 0.87)
        ax = V(a * 0.4, -0.3, 0.9).normalized()
        arm(sa, V(a * 0.27, -0.08, 0.69), ha)
        xv = V(0, 1, 0).cross(ax).normalized()
        yv = ax.cross(xv)
        Q = Matrix.Identity(4)
        for r in range(3):
            Q[r][0], Q[r][1], Q[r][2], Q[r][3] = xv[r], yv[r], ax[r], ha[r]
        K = W @ Q @ R(-a * 25.0, 'Z')
        prism([(-0.03, 0.05), (-0.046, 0.12), (-0.05, 0.36), (0.0, 0.47), (0.05, 0.36), (0.046, 0.12), (0.03, 0.05)],
              0.02, ST, K)
        prism([(-0.013, 0.05), (-0.013, 0.36), (0.013, 0.36), (0.013, 0.05)], 0.03, BR, K)  # rib
        limb((0, 0, -0.075), (0, 0, 0.05), 0.014, 0.014, PA, M=K, seg=6)
        ball((0, 0, 0.05), 0.036, BR, M=K, sc=(1, 1, 0.6), u=6, v=4)
        ball((0, 0, -0.085), 0.026, BR, M=K, u=6, v=4)
        # heater shield on the other arm, a ridge down its middle
        hs = V(-a * 0.2, -0.12, 0.6)
        arm(so, V(-a * 0.2, 0.0, 0.65), hs)
        Ms = W @ T(-a * 0.225, -0.155, 0.56) @ R(-a * 24.0, 'Z') @ R(-a * 6.0, 'Y')
        heater = [(-0.135, 0.2), (0.0, 0.225), (0.135, 0.2), (0.135, 0.02), (0.09, -0.12), (0.0, -0.225), (-0.09, -0.12),
                  (-0.135, 0.02)]
        prism(heater, 0.03, BR, Ms, y0=0.0)
        prism([(x * 0.82, z * 0.84) for x, z in heater], 0.014, PA, Ms, y0=-0.012)
        for z in (0.05, -0.05):  # two chevrons
            prism([(-0.1, z), (0, z + 0.07), (0.1, z), (0.1, z - 0.035), (0, z + 0.035), (-0.1, z - 0.035)], 0.012, 'zloto',
                  Ms, y0=-0.022)
        cloak(W, 0.8, 0.06, 0.25, 0.36, y0=0.085, nv=3)
    elif kind == 'hunter':
        F = head(yaw=a * 25.0)
        hood(F, [((0, 0.05, 0.95), (0, 0.12, 0.93), 0.056, 0.03), ((0, 0.12, 0.93), (0, 0.17, 0.86), 0.03, 0.006)])
        # bow held out at arm's length, upright, its belly turned to the exit
        ha = V(a * 0.37, -0.16, 0.73)
        arm(sa, V(a * 0.255, -0.05, 0.75), ha)
        limb(V(a * 0.29, -0.085, 0.744), V(a * 0.35, -0.142, 0.733), 0.037, 0.031, BR, M=W, seg=8)  # bracer
        dh = V(a * 0.92, -0.39, 0).normalized()
        pts = []
        for i in range(11):
            t = i / 5 - 1
            back = 0.15 * t * t - (0.09 * (abs(t) - 0.72) if abs(t) > 0.72 else 0) - 0.02
            pts.append(ha - dh * back + V(0, 0, 0.46 * t))
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            r = lambda k: 0.021 - 0.011 * abs(k / 5 - 1)
            limb(p, q, r(i), r(i + 1), BR, M=W, seg=5, caps=i in (0, 9))
        limb(ha + V(0, 0, -0.055), ha + V(0, 0, 0.055), 0.026, 0.026, PA, M=W, seg=6)
        limb(pts[0], pts[-1], 0.0055, 0.0055, 'posag', M=W, seg=3)  # string
        # an arrow in the lowered other hand, slanted
        hb = V(-a * 0.225, -0.1, 0.53)
        arm(so, V(-a * 0.205, 0.025, 0.65), hb)
        e0, e1 = hb + V(a * 0.05, 0.09, 0.16), hb + V(-a * 0.09, -0.14, -0.3)
        limb(e0, e1, 0.009, 0.009, BR, M=W, seg=4)
        limb(e1, e1 + (e1 - e0).normalized() * 0.055, 0.02, 0.002, BR, M=W, seg=4)
        limb(e0, e0.lerp(e1, 0.16), 0.024, 0.014, PA, M=W, seg=4)
        q0, q1 = V(a * 0.06, 0.12, 0.52), V(-a * 0.1, 0.135, 0.86)
        limb(q0, q1, 0.036, 0.046, BR, M=W, seg=9)
        for j in range(4):
            p = q1 + V((j - 1.5) * 0.02, 0.012 * (j % 2), 0)
            e = p + (q1 - q0).normalized() * (0.09 + 0.02 * (j % 2))
            limb(p, e, 0.006, 0.006, ST, M=W, seg=3)
            box(e, (0.012, 0.03, 0.045), PA, M=W)
        cloak(W, 0.8, 0.3, 0.22, 0.3, y0=0.085, nv=3)
    elif kind == 'mage':
        F = head()
        hood(F, [((0, 0.035, 0.955), (0, 0.06, 1.07), 0.064, 0.034), ((0, 0.06, 1.07), (0, 0.13, 1.15), 0.034, 0.004)])
        loft([(0, -0.1, 0.67, 0.006, 0.006), (0, -0.098, 0.75, 0.026, 0.018), (0, -0.075, 0.83, 0.04, 0.026),
              (0, -0.045, 0.888, 0.04, 0.026)], ST, W, n=8, smooth=False)  # beard
        # staff leaning outwards, a glowing orb in a crown of prongs
        foot, top = V(a * 0.162, -0.08, -0.0125), V(a * 0.315, -0.165, 1.2)
        u = (top - foot).normalized()
        ha = foot + u * 0.72
        arm(sa, V(a * 0.215, -0.02, 0.65), ha, sleeve=True)
        limb(foot, top, 0.016, 0.02, BR, M=W, seg=7)
        ball(foot + u * 0.02, 0.026, BR, M=W, u=6, v=4)
        ball(top, 0.034, BR, M=W, u=8, v=5)
        o = top + u * 0.095
        ball(o, 0.07, 'okna', M=W, u=10, v=6)
        for j in range(4):
            b = math.radians(90 * j + 45)
            r = V(math.cos(b), math.sin(b), 0)
            m = o + r * 0.09
            limb(top, m, 0.013, 0.013, BR, M=W, seg=5)
            limb(m, o + r * 0.05 + V(0, 0, 0.115), 0.013, 0.004, BR, M=W, seg=5)
        # the other hand raised, palm to the exit
        hb = V(-a * 0.235, -0.165, 0.8)
        arm(so, V(-a * 0.2, -0.05, 0.64), hb, sleeve=True)
        for j in range(4):
            limb(hb, hb + V((j - 1.5) * 0.022, -0.012, 0.062), 0.0095, 0.006, ST, M=W, seg=4)
        limb((0, -0.082, 0.56), (0, -0.138, 0.03), 0.024, 0.03, PA, M=W, seg=6)  # stole down the front
        cloak(W, 0.8, 0.02, 0.24, 0.38, y0=0.09, nv=3)
    else:
        F = head()
        hood(F, [])
        # censer on three chains from the outstretched hand: an ember band between bowl and pierced lid
        ha = V(a * 0.4, -0.21, 0.83)
        arm(sa, V(a * 0.26, -0.07, 0.7), ha, sleeve=True)
        c, q = ha + V(0, 0, -0.38), 1.35
        cup = lambda *g: [(c.x, c.y, c.z + z * q, k * q, k * q) for z, k in g]
        loft(cup((-0.085, 0.034), (-0.07, 0.018), (-0.045, 0.055), (0, 0.074), (0.012, 0.074)), BR, W, n=10)
        cyl((c.x, c.y, c.z + 0.01 * q), 0.06 * q, 0.056 * q, 0.04 * q, 'okna', seg=10, M=W)
        loft(cup((0.046, 0.07), (0.075, 0.056), (0.105, 0.026), (0.135, 0.006)), BR, W, n=10)
        for j in range(3):
            b = math.radians(120 * j + 30)
            e = c + V(math.cos(b), math.sin(b), 0) * 0.074 * q
            limb(e, ha, 0.0095, 0.008, BR, M=W, seg=4)
            limb(e, e + V(0, 0, 0.05 * q), 0.01, 0.01, BR, M=W, seg=4)
        # a clasped book held against the chest
        hb = V(-a * 0.05, -0.15, 0.665)
        arm(so, V(-a * 0.185, -0.05, 0.63), hb, sleeve=True)
        Mb = W @ T(-a * 0.02, -0.125, 0.7) @ R(-a * 14.0, 'Y')
        box((0, 0, 0), (0.125, 0.036, 0.165), ST, M=Mb)
        for y in (-0.021, 0.021):
            box((0, y, 0), (0.138, 0.01, 0.18), BR, M=Mb)
        box((0, -0.028, 0), (0.07, 0.008, 0.1), PA, M=Mb)
        limb((0, -0.08, 0.55), (0, -0.133, 0.03), 0.024, 0.03, PA, M=W, seg=6)
        cloak(W, 0.81, 0.03, 0.23, 0.36, y0=0.09, nv=3)


# ------------------------------------------------------------------------------------------------------ fountain

def wind_rose():
    """Flat compass rose inlaid in the lower basin around the column, just at the water level: four long points to the
    exits, four short to the diagonals, each point split into a light and a dark half; bronze tips."""
    z0, z1 = 0.88, 0.99
    for k in range(8):
        a = 90 * (k // 2) + (45 if k % 2 else 0)
        rl, w = (9.3, 0.95) if k % 2 == 0 else (6.4, 0.6)
        for side, mat in ((1, 'kamien_jasny'), (-1, 'kamien_ciemny')):
            M = T(0, 0, z1) @ R(a, 'Z')
            prism([(3.3, 0.0), (rl - 0.9, 0.0), (3.3 + 0.9, side * w)], z1 - z0, mat, M @ R(-90, 'X'), y0=0.0)
        tip = polar(rl - 0.45, a, z0)
        M = T(tip.x, tip.y, z1 + 0.02) @ R(a, 'Z') @ R(-90, 'X')
        prism([(-0.45, -0.22), (0.45, 0.0), (-0.45, 0.22)], z1 - z0 + 0.02, 'braz', M, y0=0.0)
    cyl((0, 0, z0), 3.75, 3.75, z1 - z0, 'kamien_ciemny', seg=16)


def jug_stream(face):
    """Bronze jug lying in the front of a statue's pedestal; its water arcs over the upper bowl into the basin."""
    a = face
    M = T(*polar(6.7, a, 6.15)) @ R(a + 90, 'Z')  # local -Y = outwards; jug lies on the upper step
    limb((0, 0.35, 0), (0, -0.2, 0), 0.32, 0.34, 'braz', M=M, seg=10)  # body
    ball((0, -0.05, 0), 0.42, 'braz', M=M, sc=(1, 0.9, 1), u=8, v=5)
    limb((0, -0.4, 0.0), (0, -0.75, 0.05), 0.22, 0.17, 'braz', M=M, seg=8)  # neck
    cyl((0, -0.75, 0.05), 0.24, 0.26, 0.1, 'braz', seg=8, M=M, rotx=90)  # lip
    pts = []
    for i in range(6):
        t = i / 5
        r = 7.4 + 1.8 * t
        z = 6.15 + 0.5 * t - 5.7 * t * t
        pts.append(polar(r, a, z))
    for i, (q0, q1) in enumerate(zip(pts, pts[1:])):
        limb(q0, q1, 0.2 + 0.024 * i, 0.224 + 0.024 * i, 'woda_spad', seg=6, smooth=True, caps=False)
    p = pts[-1]
    cyl((p.x, p.y, 0.93), 0.8, 0.5, 0.12, 'woda_spad', seg=10, smooth=True)  # splash


OCT = 1 / math.cos(math.radians(22.5))  # apothem -> corner radius
BOWL_R, BOWL_Z = 10.0, 15.0  # fire bowls: distance from the axis (on the diagonals), foot


def fire_bowl(deg):
    """Iron bowl on a stone corbel of the plinth: riveted rim, four claws, a flame of five faceted tongues."""
    M = T(*polar(BOWL_R, deg, 0)) @ R(deg - 90, 'Z')  # local +Y = outwards
    # corbel: outline (outwards, z) extruded across
    C = M @ Matrix(((0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
    prism([(-4.2, 9.6), (-3.4, 10.0), (-0.9, 13.1), (0.75, 13.9), (0.75, 14.5), (-4.2, 14.5)], 1.3, 'kamien', C)
    prism([(-3.1, 14.5), (0.95, 14.5), (0.95, BOWL_Z), (-3.1, BOWL_Z)], 2.1, 'kamien_jasny', C)
    old = set(bm.verts)
    LL.lathe(bm, [(0.62, BOWL_Z), (0.62, BOWL_Z + 0.14), (0.24, BOWL_Z + 0.28), (0.24, BOWL_Z + 0.5),
                  (0.75, BOWL_Z + 0.66), (1.12, BOWL_Z + 1.02), (1.2, BOWL_Z + 1.22), (1.32, BOWL_Z + 1.22),
                  (1.32, BOWL_Z + 1.42), (1.08, BOWL_Z + 1.42), (0.9, BOWL_Z + 1.14)], n=8, cap0=True, cap1=True)
    vs = verts_from(old)
    bmesh.ops.transform(bm, matrix=T(*polar(BOWL_R, deg, 0)), verts=vs)
    _paint(vs, 'metal')
    for j in range(4):  # claws on the rim
        c = polar(1.24, 90 * j + 45, BOWL_Z + 1.36)
        limb(c, c + polar(0.16, 90 * j + 45, 0.48), 0.1, 0.02, 'metal', seg=4, M=M, smooth=False)
    rng = random.Random(int(deg))
    z = BOWL_Z + 1.12
    for j in range(5):
        a = 90 * j + rng.uniform(-18, 18)
        c = polar(0.0 if j == 4 else 0.52, a, z)
        h = 2.9 if j == 4 else rng.uniform(1.5, 2.1)
        w = 0.68 if j == 4 else 0.5
        lean = polar(rng.uniform(0.05, 0.16), a + 90 if j < 4 else rng.uniform(0, 360))
        loft([(c.x, c.y, z, w * 0.75, w * 0.75), (c.x + lean.x * 0.4, c.y + lean.y * 0.4, z + h * 0.32, w, w),
              (c.x + lean.x * 1.6, c.y + lean.y * 1.6, z + h * 0.68, w * 0.5, w * 0.5),
              (c.x + lean.x * 0.8, c.y + lean.y * 0.8, z + h, 0.03, 0.03)], 'okna', M, n=5, smooth=False)
    # v6: bowl and flame 1.2 times bigger, scaled from the foot
    c = Vector(polar(BOWL_R, deg, BOWL_Z))
    for v in verts_from(old):
        v.co = c + (v.co - c) * 1.2
    # one light per southern bowl (seven lights in all): just outside the flame, so it reaches both figures from below
    if deg > 180:
        LIGHTS.append((polar(BOWL_R + 3.6, deg, 20.0), 2300, 'misa ognia'))


def plinth():
    """v5: octagon (faces to the exits and to the diagonals) 35% taller than the old diamond: two steps in the bowl, a
    shaft with a panel and the class emblem over each jug, a cornice in three courses."""
    def ring(prof, mat):
        # profile (apothem to the exits, apothem to the diagonals, z)
        rows = []
        for a, d, z in prof:
            t = d * math.sqrt(2) - a
            pts = [(a, -t), (a, t), (t, a), (-t, a), (-a, t), (-a, -t), (-t, -a), (t, -a)]
            rows.append([bm.verts.new((x, y, z)) for x, y in pts])
        fs = []
        for p, q in zip(rows, rows[1:]):
            for k in range(8):
                fs.append(bm.faces.new((p[k], p[(k + 1) % 8], q[(k + 1) % 8], q[k])))
        for f in fs:
            c = f.calc_center_median()
            f.normal_update()
            n = f.normal
            out(f, (c.x, c.y, 0) if abs(n.z) < 0.95 else (0, 0, 1 if f.verts[0].co.z > 0 and rows[0][0].co.z < c.z else -1), mat)
        top = bm.faces.new(rows[-1])
        out(top, (0, 0, 1), mat)
        bot = bm.faces.new(rows[0])
        out(bot, (0, 0, -1), mat)
    ring([(6.95, 6.9, 4.2), (6.95, 6.9, 5.08), (6.85, 6.8, 5.16)], 'kamien_ciemny')  # wet lower step
    ring([(6.6, 6.5, 5.1), (6.6, 6.5, 5.7), (6.5, 6.4, 5.78)], 'kamien')
    ring([(6.35, 6.2, 5.7), (6.35, 6.2, 6.1), (6.1, 5.95, 6.4), (6.1, 5.95, 11.75)], 'kamien_jasny')
    ring([(6.5, 6.35, 11.6), (6.5, 6.35, 12.1), (7.6, 7.2, 13.1)], 'kamien')  # the flare that carries the figures
    ring([(7.9, 7.45, 13.05), (7.9, 7.45, 13.55), (9.05, 8.2, 14.4)], 'kamien')
    ring([(9.3, 8.4, 14.35), (9.3, 8.4, 14.8)], 'kamien_ciemny')
    ring([(9.75, 8.75, 14.78), (9.75, 8.75, 15.15), (9.6, 8.6, 15.3)], 'kamien_jasny')
    for kind, face, _ in CLASSES:
        p = polar(PED_R, face)
        cyl((p.x, p.y, (15.25 + PED_TOP) / 2), 3.6, 3.5, PED_TOP - 15.25, 'kamien_ciemny', seg=14)
        M = T(*polar(6.1, face, 9.1)) @ R(face + 90, 'Z') @ S(1.4, 1, 1.75)  # local -Y = outwards
        prism([(-1.75, -1.12), (1.75, -1.12), (1.75, 1.12), (-1.75, 1.12)], 0.3, 'kamien', M, y0=-0.1)
        prism([(-1.5, -0.95), (1.5, -0.95), (1.5, 0.95), (-1.5, 0.95)], 0.3, 'kamien_ciemny', M, y0=-0.14)
        M = T(*polar(6.1, face, 9.1)) @ R(face + 90, 'Z')
        emblem(kind, M @ T(0, -0.16, 0), 1.4, 0.14)
        jug_stream(face)
    for k in range(4):
        old = set(bm.verts)
        fire_bowl(45 + 90 * k)
        PARTS['bowl%d' % (45 + 90 * k)] = verts_from(old)


def fountain():
    # basin: octagonal wall in two tones with recessed panels, light coping in blocks, water
    for k in range(8):
        a0, a1 = 45 * k + 22.5, 45 * (k + 1) + 22.5
        p0, p1 = polar(11.0 / math.cos(math.radians(22.5)), a0), polar(11.0 / math.cos(math.radians(22.5)), a1)
        am = (a0 + a1) / 2
        M = frame(p0, p1 - p0, polar(1, am))
        L = (p1 - p0).length
        block(M, 0, L, -0.3, 1.25, -1.0, 0.0, 'kamien', sides=False, top=False, back=True)
        block(M, 0.5, L - 0.5, 0.25, 1.0, -0.1, 0.06, 'kamien_ciemny', sides=True)  # raised panel frame
        block(M, 0.75, L - 0.75, 0.42, 0.83, -0.1, 0.0, 'kamien', sides=False, top=False)
        # coping in two, mitred at the corners (no overlapping tops)
        t, C = math.tan(math.radians(22.5)), M @ T(0, 0, 1.25) @ R(90, 'X')  # outline (along, inwards)
        prism([(-0.25 * t, -0.25), (L / 2 - 0.05, -0.25), (L / 2 - 0.05, 1.25), (1.25 * t + 0.03, 1.25), (0.03, 0.0)],
              0.35, 'kamien_jasny', C, y0=0.0)
        prism([(L / 2 + 0.05, -0.25), (L + 0.25 * t, -0.25), (L - 0.03, 0.0), (L - 1.25 * t - 0.03, 1.25),
               (L / 2 + 0.05, 1.25)], 0.35, 'kamien_jasny' if k % 3 else 'kamien', C, y0=0.0)
    n = 8
    rw = 9.9 / math.cos(math.radians(22.5))
    c = bm.verts.new((0, 0, 0.95))
    ring = [bm.verts.new(polar(rw, 45 * i + 22.5, 0.95)) for i in range(n)]
    for i in range(n):
        bm.faces.new((c, ring[i], ring[(i + 1) % n]))
    for f in _faces([c]):
        out(f, (0, 0, 1), 'woda')
    wind_rose()
    # central column and upper bowl (no spill curtain: the water comes from the four jugs)
    mk(LL.lathe, 'kamien', [(4.2, 0.9), (4.2, 1.3), (3.8, 1.6), (3.7, 3.4), (4.2, 3.6), (5.6, 4.0), (7.3, 4.3),
                            (7.7, 4.6), (7.35, 4.7)], n=8, rot=math.radians(22.5), cap0=False, cap1=False)
    ring_w = [bm.verts.new(polar(7.4, 45 * i + 22.5, 4.55)) for i in range(8)]
    c = bm.verts.new((0, 0, 4.55))
    for i in range(8):
        bm.faces.new((c, ring_w[i], ring_w[(i + 1) % 8]))
    for f in _faces([c]):
        out(f, (0, 0, 1), 'woda')
    plinth()
    # path discs with gold emblems at the foot of the basin, in front of each statue
    for kind, face, _ in CLASSES:
        p = polar(13.8, face, 0.0)
        cyl((p.x, p.y, 0.0), 1.75, 1.75, 0.19, 'kamien_ciemny', seg=12)
        cyl((p.x, p.y, 0.0), 1.4, 1.4, 0.23, 'kamien_jasny', seg=12)
        M = T(p.x, p.y, 0.24) @ R(face - 90, 'Z') @ R(90, 'X')
        emblem(kind, M, 1.05, 0.08)


# ------------------------------------------------------------------------------------------------------ furniture

def bench(c, deg):
    M = frame(Vector(c), polar(1, deg + 90), polar(1, deg))
    for u in (-1.6, 1.6):
        block(M, u - 0.35, u + 0.35, 0.0, 1.5, -0.55, 0.55, 'kamien_ciemny', back=True)
    block(M, -2.3, 2.3, 1.5, 1.85, -0.75, 0.75, 'kamien_jasny', back=True)


def tree(c):
    cyl((c[0], c[1], 0.0), 2.1, 2.2, 1.55, 'kamien_jasny', seg=8)
    cyl((c[0], c[1], 1.5), 1.85, 1.85, 0.1, 'ziemia', seg=8)
    rng = random.Random(int(c[0] * 10 + c[1]))
    limb((c[0], c[1], 1.4), (c[0] + 0.3, c[1], 6.5), 0.35, 0.2, 'drewno', seg=6, smooth=False)
    for j, (dx, dy, dz, r) in enumerate(((0, 0, 7.6, 2.4), (1.2, 0.6, 6.6, 1.7), (-1.1, -0.5, 6.4, 1.8))):
        ball((c[0] + dx, c[1] + dy, dz), r * rng.uniform(0.9, 1.1), 'liscie', u=6, v=4, smooth=False)


def signpost(x, y):
    limb((x, y, 0), (x, y, 9.4), 0.32, 0.27, 'drewno', seg=6, smooth=False)
    box((x, y, 0.4), (1.1, 1.1, 0.8), 'kamien_ciemny')
    ball((x, y, 9.55), 0.36, 'metal', u=6, v=4, smooth=False)
    for k, (kind, face, _) in enumerate(CLASSES):
        z = 8.4 - 1.4 * k
        M = T(x, y, z) @ R(face, 'Z')
        prism([(0.3, -0.6), (3.6, -0.6), (4.5, 0.0), (3.6, 0.6), (0.3, 0.6)], 0.24, 'drewno_jasne', M)
        s = -1 if math.cos(math.radians(face)) >= 0 else 1  # emblem on the face seen from the stairs
        emblem(kind, M @ T(2.1, s * 0.15, 0), 0.48, 0.06, 'metal')


def furniture():
    for a in (45, 135, 225, 315):
        for off in (-13, 13):
            p = polar(19.0, a + off)
            bench(p, a + off + 180)
        tree(polar(24.5, a))
    signpost(14.2, -23.0)
    # lanterns: six PointLights (light over the water + five lanterns), the rest Neon only
    for s in (-1, 1):
        street_lantern(s * 8.8, -29.0, 0.0, 0.0 if s < 0 else 180.0, light=1600)
    # v2: east / west exits get cheaper bollard lanterns (triangles go to the statues)
    bollard(28.6, 7.0, 0.0, light=1100)
    bollard(-28.6, -7.0, 0.0, light=1100)
    street_lantern(-7.2, 28.2, 0.0, 0.0, light=1600)


def build():
    paving()
    fountain()
    for kind, face, side in CLASSES:
        old = set(bm.verts)
        statue(kind, face, side)
        PARTS[kind] = verts_from(old)
    wall_ring()
    exits()
    terrain()
    furniture()


# ------------------------------------------------------------------------------------------------------ export

def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexlin(h):
    h = h.lstrip('#')
    return [lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)] + [1.0]


def make_material(name, hexc, rough, metal, emit, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    col = hexlin(hexc)
    p.inputs['Base Color'].default_value = col
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = col
        p.inputs['Emission Strength'].default_value = emit
    if alpha < 1.0:
        p.inputs['Alpha'].default_value = alpha
    m.diffuse_color = col
    return m


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if not f[FIX]])
    sc = bpy.context.scene
    col = bpy.data.collections.new('plac_sciezek')
    sc.collection.children.link(col)
    tris = 0
    objs = []
    for i, name in enumerate(MATS):
        b2 = bm.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index != i], context='FACES')
        if not b2.faces:
            b2.free()
            continue
        for f in b2.faces:
            f.material_index = 0
        hx, ro, mt, em, rbx, al = MATS[name]
        oname = '%s__%s' % (name, rbx)
        me = bpy.data.meshes.new(oname)
        b2.to_mesh(me)
        b2.free()
        me.materials.append(make_material('plac_' + name, hx, ro, mt, em, al))
        ob = bpy.data.objects.new(oname, me)
        col.objects.link(ob)
        objs.append(ob)
        n = sum(len(p.vertices) - 2 for p in me.polygons)
        tris += n
        print('  %-28s %6d' % (oname, n))
    allv = [ob.data.vertices for ob in objs]
    lo = Vector([min(min(v.co[a] for v in vs) for vs in allv) for a in range(3)])
    hi = Vector([max(max(v.co[a] for v in vs) for vs in allv) for a in range(3)])
    print('TRIS', tris, 'MESHES', len(objs), 'BOUNDS', tuple(round(c, 1) for c in lo), tuple(round(c, 1) for c in hi))
    for p, e, lab in LIGHTS:
        print('LIGHT', lab, tuple(round(c, 2) for c in p))
    print('LIGHTS', len(LIGHTS))
    glb = os.path.join(OUT, VER + '.glb')
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb), 'bytes', round(time.time() - t0, 1), 's')
    if RENDER:
        render(sc)


# ------------------------------------------------------------------------------------------------------ render

def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def haze_material(name, hexc, rough=0.95, dist=420.0, haze='#3A4A6A', haze_strength=1.0, emit=0.0):
    m = make_material(name, hexc, rough, 0, emit)
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    out = nt.nodes['Material Output']
    camd = nt.nodes.new('ShaderNodeCameraData')
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = -1.0 / dist
    ex = nt.nodes.new('ShaderNodeMath')
    ex.operation = 'EXPONENT'
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = hexlin(haze)
    em.inputs['Strength'].default_value = haze_strength
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(camd.outputs['View Distance'], mul.inputs[0])
    nt.links.new(mul.outputs[0], ex.inputs[0])
    nt.links.new(ex.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], mix.inputs[0])
    nt.links.new(p.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return m


def scenery(sc):
    """Render only: the rest of the upper town (simple houses with lit windows on the slopes, lower town to the
    south), grass, pines, snowy peaks."""
    objs = []

    def obj(name, bmx, mat):
        me = bpy.data.meshes.new(name)
        bmx.to_mesh(me)
        bmx.free()
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        objs.append(o)
        return o

    def far(x, y):
        z = gout(x, y)
        d = math.hypot(x, y)
        z += 6.0 * _sstep(120.0, 260.0, d) * math.sin(x * 0.017 + 0.6) * math.cos(y * 0.015)
        if y < -56.0 or (y < -48.0 and abs(x) < 9):  # the lower town's street, as in the game (tools/kit/town_models.py plac_ground)
            z = z + (-10.45 - z) * (1 - _sstep(130.0, 220.0, d))
        return z

    g = bmesh.new()
    rs = [51.5 + 6 * i * (1 + i * 0.08) for i in range(40)]
    N = 96
    vv = [[g.verts.new((*polar(r, 360 * k / N)[:2], far(*polar(r, 360 * k / N)[:2]) - 0.05)) for k in range(N)]
          for r in rs]
    for i in range(len(rs) - 1):
        for k in range(N):
            j = (k + 1) % N
            g.faces.new((vv[i][k], vv[i][j], vv[i + 1][j], vv[i + 1][k]))
    # under the Great Stairs and its apron
    bmesh.ops.create_grid(g, x_segments=1, y_segments=1, size=1, matrix=T(0, -48, -10.45) @ S(12, 18, 1))
    obj('terrain', g, haze_material('grass', '#3F5B36', 1.0, dist=900.0))
    st = bmesh.new()  # the street from the stairs and the terrace walls beside them (render only)
    bmesh.ops.create_grid(st, x_segments=1, y_segments=1, size=1, matrix=T(0, -90, -10.38) @ S(8, 26, 1))
    obj('street', st, haze_material('street', '#6B6862', 0.95, dist=900.0))
    tw = bmesh.new()
    for s_ in (-1, 1):
        bmesh.ops.create_cube(tw, size=1, matrix=T(s_ * 36, -61, -6) @ S(50, 2, 12))
        bmesh.ops.create_cube(tw, size=1, matrix=T(s_ * 36, -61, 0.2) @ S(50.6, 2.8, 0.6))
    obj('terrace', tw, haze_material('terrace', '#7E7B76', 0.95, dist=900.0))
    r = random.Random(4)
    # houses of the town around the plaza
    walls, roofs, wins, stone = bmesh.new(), bmesh.new(), bmesh.new(), bmesh.new()
    placed = []
    for k in range(150):
        a = r.uniform(0, 360)
        d = r.uniform(85, 260)
        if ang_dist(a, -90) < 14 and d < 130:
            continue
        x, y = polar(d, a)[:2]
        if any((x - px) ** 2 + (y - py) ** 2 < 15 ** 2 for px, py in placed):
            continue
        placed.append((x, y))
        z = far(x, y)
        w, dp, hh = r.uniform(9, 14), r.uniform(8, 11), r.uniform(7, 11)
        rot = math.degrees(math.atan2(-y, -x)) + r.choice((0, 90)) + r.uniform(-12, 12)
        M = T(x, y, z) @ R(rot, 'Z')
        bmesh.ops.create_cube(stone, size=1, matrix=M @ T(0, 0, 0.5) @ S(w + 0.4, dp + 0.4, 5))
        bmesh.ops.create_cube(walls, size=1, matrix=M @ T(0, 0, 3 + hh / 2) @ S(w, dp, hh))
        rh = dp * 0.75
        pts = [(-dp / 2 - 1.4, 0), (dp / 2 + 1.4, 0), (0, rh)]
        fa = [roofs.verts.new(M @ Vector((-w / 2 - 1, py_, 3 + hh + pz))) for py_, pz in pts]
        fb = [roofs.verts.new(M @ Vector((w / 2 + 1, py_, 3 + hh + pz))) for py_, pz in pts]
        roofs.faces.new(fa)
        roofs.faces.new(list(reversed(fb)))
        for i in range(3):
            j = (i + 1) % 3
            roofs.faces.new((fa[i], fb[i], fb[j], fa[j]))
        for side in (-1, 1):
            for fl in range(int(hh // 6) + 1):
                for c in (-w / 4, w / 4):
                    if r.random() < 0.6:
                        bmesh.ops.create_cube(wins, size=1, matrix=M @ T(c, side * (dp / 2 + 0.05), 5.5 + fl * 6)
                                              @ S(1.8, 0.2, 2.6))
    obj('houses', walls, haze_material('tynk', '#CFC7B6', 0.95, dist=500.0))
    obj('roofs', roofs, haze_material('dach', '#343B47', 0.8, dist=500.0))
    obj('plinths', stone, haze_material('stone', '#5E5C59', 0.95, dist=500.0))
    wm = make_material('win', '#FFB35C', 0.6, 0, 5.0)
    obj('windows', wins, wm)
    # tall grass on the slopes
    tg = [bmesh.new(), bmesh.new()]
    for k in range(2400):
        a = r.uniform(0, 360)
        d = 31.5 + r.expovariate(1 / 26.0)
        x, y = polar(d, a)[:2]
        if d > 160 or in_exit(a, d, pad=1.5) or (abs(x) < 10 and y < -20) or y < -58 or \
                any((x - px) ** 2 + (y - py) ** 2 < 8 ** 2 for px, py in placed):
            continue
        z = far(x, y)
        b = tg[k % 2]
        for _ in range(4):
            p = Vector((x + r.uniform(-0.7, 0.7), y + r.uniform(-0.7, 0.7), z - 0.2))
            h = r.uniform(1.2, 2.6)
            la = r.uniform(0, 2 * math.pi)
            tip = p + Vector((math.cos(la) * h * 0.3, math.sin(la) * h * 0.3, h))
            dv = tip - p
            q = Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_matrix().to_4x4()
            bmesh.ops.create_cone(b, cap_ends=False, segments=3, radius1=0.16, radius2=0.0, depth=dv.length,
                                  matrix=T(*((p + tip) / 2)) @ q)
    obj('tallgrass0', tg[0], haze_material('tg0', '#4C6B3A', 1.0, dist=700.0))
    obj('tallgrass1', tg[1], haze_material('tg1', '#5E7A45', 1.0, dist=700.0))
    pine_mats = [haze_material('pine%d' % k, c, 1.0, dist=900.0) for k, c in enumerate(('#24442F', '#203C2A', '#2B4C35'))]
    pines = [bmesh.new() for _ in range(3)]
    for k in range(170):
        a = r.uniform(0, 360)
        d = r.uniform(80, 420)
        x, y = polar(d, a)[:2]
        if any((x - px) ** 2 + (y - py) ** 2 < 10 ** 2 for px, py in placed):
            continue
        h = r.uniform(12, 22) * (1 + (d - 80) / 300)
        zg = far(x, y)
        b = pines[k % 3]
        bmesh.ops.create_cone(b, cap_ends=True, segments=7, radius1=h * 0.27, radius2=0, depth=h,
                              matrix=T(x, y, zg + h / 2 + 2))
    for k in range(3):
        obj('pines%d' % k, pines[k], pine_mats[k])
    rock_m = haze_material('peak', '#4E545B', 0.95, dist=1400.0)
    snow_m = haze_material('snow', '#DCE5F0', 0.8, dist=2600.0, haze='#6A7BA0')
    pk, sn = bmesh.new(), bmesh.new()
    for (x, y, h, rr) in ((-700, 900, 420, 260), (-260, 1050, 560, 280), (250, 950, 470, 250), (720, 1000, 520, 280),
                          (1100, 500, 380, 240), (-1150, 450, 360, 250), (40, 1500, 640, 360), (-900, -900, 450, 300),
                          (800, -1000, 520, 300), (1300, -300, 420, 260), (-1300, -200, 480, 280), (0, -1500, 600, 340)):
        rq = random.Random(int(x) + int(y))
        m = T(x, y, -30) @ R(rq.uniform(0, 60), 'Z')
        res = bmesh.ops.create_cone(pk, cap_ends=True, segments=9, radius1=rr, radius2=0, depth=h, matrix=m @ T(0, 0, h / 2))
        for v in res['verts']:
            if v.co.z > -25:
                v.co += Vector((rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-1, 1) * rr * 0.12, rq.uniform(-0.08, 0.04) * h))
        f = 0.42
        bmesh.ops.create_cone(sn, cap_ends=True, segments=9, radius1=rr * f * 1.03, radius2=0, depth=h * f,
                              matrix=m @ T(0, 0, h * (1 - f) + h * f / 2 + 0.5))
    obj('peaks', pk, rock_m)
    obj('snow', sn, snow_m)
    return objs


def skirt_grass():
    """Render only: the skirt is `skala` (hidden in the game, where the terrain is grass)."""
    ob = bpy.data.objects['skala__Rock']
    ob.data.materials.append(haze_material('grass_skirt', '#3F5B36', 1.0, dist=900.0))
    for p in ob.data.polygons:
        if p.area > 4.0:
            p.material_index = 1


def render(sc):
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = 'FIXED'
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = RES
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.8
    skirt_grass()
    scenery(sc)
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 1.3
    sun_d.angle = math.radians(2.0)
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    elev, azim = math.radians(9), math.radians(-150)
    dvec = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
    fill = bpy.data.lights.new('fill', 'SUN')
    fill.energy = 0.25
    fill.color = (0.62, 0.7, 0.9)
    fo = bpy.data.objects.new('fill', fill)
    sc.collection.objects.link(fo)
    fo.rotation_euler = (math.radians(40), 0, math.radians(20))
    for k, (p, e, lab) in enumerate(LIGHTS):
        ld = bpy.data.lights.new('pl%d' % k, 'POINT')
        ld.energy = e
        ld.color = (1.0, 186 / 255, 110 / 255)
        ld.shadow_soft_size = 0.4
        lo = bpy.data.objects.new('pl%d' % k, ld)
        lo.location = p
        sc.collection.objects.link(lo)
    world = bpy.data.worlds.new('sky')
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes['Background']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = hexlin('#2A3550')
    cr.elements[1].position = 0.5
    cr.elements[1].color = hexlin('#1A2236')
    e = cr.elements.new(0.02)
    e.color = hexlin('#4A5A7E')
    e2 = cr.elements.new(0.12)
    e2.color = hexlin('#2E3B5A')
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.6
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = {
        1: ((-3.0, -44.0, 1.2), (0.0, 0.0, 10.5), 24),  # on the landing of the Great Stairs, player's eyes
        2: ((40.0, -62.0, 44.0), (0.5, -8.0, 3.0), 29),  # game camera, ~35 deg down, from above the stairs
        17: ((0.0, -95.0, -4.4), (0.0, -20.0, 5.5), 24),  # from the street, 95 studs from the monument, eyes at 6
        18: ((-14.0, -24.0, 6.0), (-0.3, 0.0, 16.6), 24),  # huntress and mage over the fire bowls
        19: ((9.5, -72.0, -5.5), (2.0, -58.0, -9.8), 26),  # threshold at the foot of the stairs
        20: ((11.0, 28.0, 6.0), (0.0, 0.0, 22.0), 15),  # knight and priestess over the fire bowls
        21: ((0.0, -21.0, 6.0), (0.0, 0.0, 8.0), 30),  # plinth close up
        16: ((-4.5, -30.0, 6.0), (0.0, 0.0, 20.5), 15),  # mage and huntress from the paving
        15: ((0.5, -62.0, -4.0), (0.0, -20.0, 0.0), 24),  # checks: foot of the Great Stairs
        5: ((58.0, -26.0, 14.0), (32.0, 0.0, -1.0), 28),  # east exit
        6: ((15.0, 26.5, 6.0), (0.5, 0.0, 13.0), 27),  # knight and priestess
        10: ((47.0, 0.5, 6.0), (0.0, 0.0, 14.0), 45),  # the four fronts from about 47 studs
        11: ((0.5, 47.0, 11.0), (0.0, 0.0, 14.0), 45),
        12: ((-47.0, -0.5, 6.0), (0.0, 0.0, 14.0), 45),
        13: ((2.0, 60.0, gout(2.0, 60.0) + 5.5), (0.0, 0.0, 13.0), 42),  # knight from the north approach, 60 studs
        14: ((60.0, -2.0, gout(60.0, -2.0) + 5.5), (0.0, 0.0, 13.0), 42),  # priestess from the east approach
        7: ((0.0, 0.0, 95.0), (0.0, 0.1, 0.0), 32),  # plan
        8: ((-22.0, -58.0, 6.0), (-6.0, -42.0, -5.0), 26),  # cheek walls from the slope
        9: ((-9.0, 14.0, 13.0), (0.0, 33.0, 2.0), 24),  # north exit
    }
    for k in SHOTS:
        loc, tgt, lens = shots[k]
        cam.location = Vector(loc)
        cam_d.lens = lens
        cam_d.clip_end = 4000
        look_at(cam, tgt)
        sc.render.filepath = os.path.join(OUT, '%s_%d.jpg' % (VER, SHOT_NO.get(k, k)))
        sc.render.image_settings.file_format = 'JPEG'
        sc.render.image_settings.quality = 90
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER', k, round(time.time() - t, 1), 's')


if __name__ == '__main__':
    main()
