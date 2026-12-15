"""miasto.koszary v1: "Dziedziniec Zelaznej Przysiegi", the Warrior's place in Vaelthorn (next to the Donzon).

A U-shaped stone barracks (2 storeys, steep slate roofs, crenellated corner towers, red banners with an iron shield)
around a courtyard whose axis holds a 25-stud kneeling bronze knight leaning on a sword driven into the plinth. On the
courtyard: a sand sparring ring, training dummies, weapon racks with shields, a war drum, two fire baskets, and the
Warrior vendor's counter under an arcade by the gate. Behind the statue a light stone pavilion with a rose window
gives the dark bronze a clean backdrop. Plaza 60 x 50 studs, 1 stud = 1 Blender unit, gate towards -Y, Z up in
Blender (the GLB is Y up: Blender -Y becomes glTF +Z, see WPISY.md).

python3 art/zespol/miasto/koszary/build.py [--no-render] [--shots 1,2,3] [--samples 32]

Writes v01.glb and v01_1..3.png next to this file. One mesh, colour + roughness materials only (emission for fire and
warm windows), fixed random seed, so a rebuild gives the same model.
"""
import bpy, bmesh, sys, os, math, random, time
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
VER = 'v01'
argv = sys.argv[1:]
RENDER = '--no-render' not in argv
SHOTS = [1, 2, 3]
SAMPLES = 32
if '--shots' in argv:
    SHOTS = [int(s) for s in argv[argv.index('--shots') + 1].split(',')]
if '--samples' in argv:
    SAMPLES = int(argv[argv.index('--samples') + 1])

rng = random.Random(7)

# ------------------------------------------------------------------------------------------------------- materials
# name: (hex sRGB, roughness, metallic, emission strength)
MATS = {
    'stone': ('#8A8070', 0.92, 0.0, 0),
    'stone_light': ('#B9AE96', 0.88, 0.0, 0),
    'stone_dark': ('#6E665A', 0.95, 0.0, 0),
    'stone_floor': ('#7C7468', 0.9, 0.0, 0),
    'stone_path': ('#A39983', 0.85, 0.0, 0),
    'slate': ('#3E4652', 0.7, 0.0, 0),
    'slate_dark': ('#30363F', 0.75, 0.0, 0),
    'wood': ('#4A3426', 0.85, 0.0, 0),
    'wood_light': ('#6B4E36', 0.8, 0.0, 0),
    'iron': ('#3A3C40', 0.5, 0.85, 0),
    'banner': ('#C8402E', 0.8, 0.0, 0),
    'banner_dark': ('#8E2A1F', 0.85, 0.0, 0),
    'bronze': ('#4A3524', 0.42, 0.9, 0),
    'patina': ('#4D6B5C', 0.7, 0.2, 0),
    'bronze_gold': ('#A8823F', 0.32, 0.95, 0),
    'opening': ('#16130F', 1.0, 0.0, 0),
    'window_warm': ('#FFB35A', 0.6, 0.0, 2.2),
    'sand': ('#C9B48A', 1.0, 0.0, 0),
    'straw': ('#C6A35A', 0.95, 0.0, 0),
    'cloth': ('#9C8B6C', 0.95, 0.0, 0),
    'hide': ('#D8C6A2', 0.8, 0.0, 0),
    'moss': ('#4F6A2E', 1.0, 0.0, 0),
    'coal': ('#FF5A1E', 0.9, 0.0, 6.0),
    'fire': ('#FFA040', 0.9, 0.0, 9.0),
}
MAT_IDX = {n: i for i, n in enumerate(MATS)}

bm = bmesh.new()


def _faces_of(verts):
    return {f for v in verts for f in v.link_faces}


def _paint(verts, mat, smooth=False):
    i = MAT_IDX[mat]
    for f in _faces_of(verts):
        f.material_index = i
        f.smooth = smooth
    return verts


def T(x=0.0, y=0.0, z=0.0):
    return Matrix.Translation((x, y, z))


def R(deg, axis):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def S(x, y, z):
    m = Matrix.Identity(4)
    m[0][0], m[1][1], m[2][2] = x, y, z
    return m


I4 = Matrix.Identity(4)


def box(c, s, mat, M=I4, rot=None, bevel=0.0):
    """Box centred at `c` with size `s` (local to M), optionally turned (rot = (deg, axis)) about its centre."""
    m = M @ T(*c)
    if rot:
        for deg, ax in (rot if isinstance(rot[0], tuple) else [rot]):
            m = m @ R(deg, ax)
    m = m @ S(*s)
    vs = bmesh.ops.create_cube(bm, size=1.0, matrix=m)['verts']
    if bevel > 0:
        es = list({e for v in vs for e in v.link_edges})
        res = bmesh.ops.bevel(bm, geom=vs + es, offset=bevel, segments=1, affect='EDGES', profile=0.5)
        fs = set(res.get('faces', []))
        alive = [v for v in vs if v.is_valid] + list(res.get('verts', []))
        fs |= {f for v in alive for f in v.link_faces}
        vs = list({v for f in fs for v in f.verts})
    return _paint(vs, mat)


def cyl(c, r1, r2, h, mat, seg=12, M=I4, smooth=False, rot=None):
    """Cone/cylinder standing on z=c.z (bottom radius r1, top r2, height h)."""
    m = M @ T(*c)
    if rot:
        m = m @ R(*rot)
    m = m @ T(0, 0, h / 2)
    vs = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2, depth=h,
                               matrix=m)['verts']
    return _paint(vs, mat, smooth)


def limb(a, b, r1, r2, mat, seg=8, M=I4, smooth=True, twist=0.0):
    """Tapered cylinder from point a (radius r1) to b (radius r2)."""
    a, b = Vector(a), Vector(b)
    d = b - a
    q = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    m = M @ T(*((a + b) / 2)) @ q @ R(twist, 'Z')
    vs = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r1, radius2=r2,
                               depth=d.length, matrix=m)['verts']
    return _paint(vs, mat, smooth)


def ball(c, r, mat, M=I4, sc=(1, 1, 1), u=10, v=6, smooth=True):
    m = M @ T(*c) @ S(*sc)
    vs = bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r, matrix=m)['verts']
    return _paint(vs, mat, smooth)


def prism(pts, depth, mat, M=I4, y0=None, smooth=False, back=True):
    """2D outline `pts` in local XZ extruded along local Y (centred on y=0, or from y0 to y0+depth)."""
    ya = -depth / 2 if y0 is None else y0
    yb = ya + depth
    fa = [bm.verts.new(M @ Vector((x, ya, z))) for x, z in pts]
    fb = [bm.verts.new(M @ Vector((x, yb, z))) for x, z in pts]
    if back:  # the cap at ya; skipped where it lies flat on a wall
        bm.faces.new(fa)
    bm.faces.new(list(reversed(fb)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((fa[i], fb[i], fb[j], fa[j]))
    return _paint(fa + fb, mat, smooth)


def arch_pts(w, spring, ring, seg=8, square_top=None):
    """Outline of an arch frame around an opening `w` wide with its springline at `spring`."""
    ri, ro = w / 2, w / 2 + ring
    pts = [(-ro, 0.0)]
    if square_top is not None:
        pts += [(-ro, square_top), (ro, square_top)]
    else:
        pts += [(ro * math.cos(math.pi - math.pi * k / seg), spring + ro * math.sin(math.pi - math.pi * k / seg))
                for k in range(seg + 1)]
    pts += [(ro, 0.0), (ri, 0.0)]
    pts += [(ri * math.cos(math.pi * k / seg), spring + ri * math.sin(math.pi * k / seg)) for k in range(seg + 1)]
    pts += [(-ri, 0.0)]
    return pts


def opening_pts(w, spring, seg=8):
    r = w / 2
    return [(r, 0.0)] + [(r * math.cos(math.pi * k / seg), spring + r * math.sin(math.pi * k / seg))
                         for k in range(seg + 1)] + [(-r, 0.0)]


def sheet(P, nu, nv, th, mat, smooth=True):
    """Closed cloth slab: P(u, v) -> Vector on the front surface, thickness `th` towards the back normal."""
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
            back.append(bm.verts.new(p + n * th))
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
    """Facade frame: local x along the wall (t), local y outwards (n), z up; origin on the wall surface."""
    t, n = Vector(t).normalized(), Vector(n).normalized()
    m = Matrix.Identity(4)
    for r in range(3):
        m[r][0], m[r][1], m[r][2], m[r][3] = t[r], n[r], (0, 0, 1)[r], origin[r]
    return m


# ------------------------------------------------------------------------------------------------------ emblem


SHIELD = [(-1.0, 1.0), (1.0, 1.0), (1.0, 0.15), (0.75, -0.5), (0.0, -1.15), (-0.75, -0.5), (-1.0, 0.15)]


def shield_emblem(M, size, mat_face='iron', mat_rim=None, depth=0.18):
    """Heater shield (the Warrior's sign) in local XZ, front towards local -Y."""
    prism([(x * size, z * size) for x, z in SHIELD], depth, mat_face, M)
    # a raised cross-bar and pale make it read as a coat of arms, not a blob
    box((0, -depth * 0.6, 0.1 * size), (1.6 * size, depth * 0.4, 0.28 * size), mat_rim or 'stone_light', M)
    box((0, -depth * 0.6, -0.05 * size), (0.28 * size, depth * 0.4, 1.7 * size), mat_rim or 'stone_light', M)


def banner(top, t, n, w, h, seed=0.0, tail=True):
    """Red hanging banner from an iron rod at `top` (centre), facing n, with a swallowtail and an iron shield."""
    t, n = Vector(t).normalized(), Vector(n).normalized()
    top = Vector(top)
    up = Vector((0, 0, 1))

    def P(u, v):
        x = (u - 0.5) * w
        z = -v * h
        if tail and v > 0.86:  # swallowtail: the middle comes up
            k = (v - 0.86) / 0.14
            z += (1 - abs(u - 0.5) * 2) * k * 0.12 * h
        wave = math.sin(u * math.pi * 2 + seed) * 0.12 * w * (0.3 + v) + math.sin(v * 5 + seed) * 0.05 * w
        return top + t * x + n * (0.15 + wave * 0.5) + up * z

    sheet(P, 4, 8, 0.12, 'banner')
    limb(top - t * (w / 2 + 0.6) + n * 0.15, top + t * (w / 2 + 0.6) + n * 0.15, 0.13, 0.13, 'iron', seg=6)
    for s in (-1, 1):
        ball(top + t * s * (w / 2 + 0.7) + n * 0.15, 0.25, 'iron', u=6, v=4)
    # emblem on the cloth, a little in front (follows the wave at the middle roughly)
    c = P(0.5, 0.42)
    M = frame(c + n * 0.25, -t, -n)
    shield_emblem(M, w * 0.26, 'iron', 'bronze_gold', depth=0.16)


# ------------------------------------------------------------------------------------------------------ buildings

H1, H2 = 9.0, 17.0  # first floor line, eaves


def window(M, u, sill, w, h, warm=False, depth=0.5):
    """Arched window: dark (or warm lit) recess, light stone frame, sill."""
    m = M @ T(u, 0, sill)
    spring = h - w / 2
    prism(opening_pts(w, spring, seg=4), 0.12, 'window_warm' if warm else 'opening', m, y0=0.0, back=False)
    prism(arch_pts(w, spring, 0.45, seg=4), depth, 'stone_light', m, y0=0.0, back=False)
    box((0, depth * 0.6, -0.25), (w + 1.4, depth * 1.2, 0.5), 'stone_light', m)


def door(M, u, w=4.6, h=8.0, depth=0.7):
    m = M @ T(u, 0, 0)
    spring = h - w / 2
    prism(opening_pts(w, spring), 0.25, 'wood', m, y0=0.0, back=False)
    for k in (-1, 1):  # iron straps
        box((0, 0.3, spring * (0.5 + 0.3 * k)), (w * 0.9, 0.1, 0.25), 'iron', m)
    prism(arch_pts(w, spring, 0.7, seg=8), depth, 'stone_light', m, y0=0.0, back=False)
    box((0, 0.9, 0.12), (w + 2.4, 1.8, 0.24), 'stone_light', m)  # step


def wall_details(M, length, height, blocks=10, seed=0):
    """Base course, string course, quoins, a few protruding darker ashlar blocks and soot/moss at the foot."""
    box((length / 2, 0.25, 0.9), (length, 0.5, 1.8), 'stone_dark', M)
    box((length / 2, 0.22, H1), (length + 0.2, 0.45, 0.6), 'stone_light', M)
    box((length / 2, 0.3, height - 0.35), (length + 0.4, 0.6, 0.7), 'stone_light', M)
    r = random.Random(seed)
    for u in (0.0, length):
        for k in range(int((height - 2.0) / 3.2)):
            wq = 2.2 if k % 2 == 0 else 1.3
            box((u + (wq / 2 if u == 0 else -wq / 2), 0.12, 2.0 + k * 3.2 + 1.5), (wq, 0.24, 2.9), 'stone_light', M)
    for _ in range(blocks):
        u = r.uniform(2.0, length - 2.0)
        z = r.uniform(2.4, height - 1.5)
        box((u, 0.08, z), (r.choice((1.6, 2.2, 2.8)), 0.16, r.choice((1.0, 1.2))),
            r.choice(('stone_dark', 'stone_light', 'stone_dark')), M)
    for _ in range(max(1, blocks // 4)):  # moss creeping up from the base course
        u = r.uniform(1.0, length - 2.0)
        box((u, 0.55, 1.95), (r.uniform(1.0, 2.5), 0.16, 0.35), 'moss', M)


def facade(origin, t, n, length, height, wins, doors=(), warm=(), blocks=10, seed=0, simple=False):
    """`wins`: list of positions along the wall; each gets a ground and an upper window unless a door is there."""
    M = frame(origin, t, n)
    wall_details(M, length, height, blocks if not simple else blocks // 2, seed)
    for i, u in enumerate(wins):
        if u in doors:
            door(M, u)
        elif not simple:
            window(M, u, 2.6, 2.2, 4.6, warm=(i, 0) in warm)
        else:  # street side: barred slit on the ground floor
            box((u, 0.06, 4.6), (0.9, 0.12, 2.6), 'opening', M)
            box((u, 0.2, 3.2), (1.8, 0.4, 0.4), 'stone_light', M)
        window(M, u, H1 + 2.0, 2.2, 4.4, warm=(i, 1) in warm)
    return M


def wing(x0, x1, y0, y1, h=H2):
    box(((x0 + x1) / 2, (y0 + y1) / 2, h / 2), (x1 - x0, y1 - y0, h), 'stone')


def gable_roof(a, b, half, rise, eave_z, mat_rows=('slate', 'slate_dark'), over=1.2, end_gables=(True, True)):
    """Steep gable roof along the line a->b (2D), `half` = half-span incl. overhang. Slate in overlapping courses."""
    a, b = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
    t = (b - a).normalized()
    n = Vector((-t.y, t.x, 0))
    L = (b - a).length + 2 * over
    mid = (a + b) / 2
    slope = math.atan2(rise, half)
    run = math.hypot(half, rise)
    rows = 6
    for side in (-1, 1):
        for k in range(rows):
            # course k from the eave up; each a tilted slab that overlaps the next
            f0, f1 = k / rows, (k + 1.25) / rows
            fc = (f0 + min(f1, 1.0)) / 2
            dist = half * (1 - fc)
            z = eave_z + rise * fc + 0.35
            c = mid + n * side * dist + Vector((0, 0, z))
            ang = math.atan2(t.y, t.x)
            mm = T(*c) @ R(math.degrees(ang), 'Z') @ R(-side * math.degrees(slope), 'X')
            box((0, 0, 0), (L, run * (min(f1, 1.0) - f0) + 0.05, 0.45), mat_rows[k % 2], mm)
    # ridge cap
    ang = math.atan2(t.y, t.x)
    box((0, 0, 0), (L + 0.3, 1.0, 0.9), 'slate_dark', T(*(mid + Vector((0, 0, eave_z + rise + 0.45)))) @ R(math.degrees(ang), 'Z'))
    # stone gables at the ends (triangles under the roof)
    for e, p in enumerate((a, b)):
        if not end_gables[e]:
            continue
        g = half - over
        M = frame(p, n, t * (-1 if e == 0 else 1))
        prism([(-g, eave_z), (g, eave_z), (0, eave_z + rise * (g / half))], 0.8, 'stone', M, y0=-0.8)
        # coping stones along the gable edge
        for s in (-1, 1):
            limb(Vector((s * (g + 0.5), 0.0, eave_z)), Vector((0, 0.0, eave_z + rise * (g / half) + 0.6)), 0.45, 0.45,
                 'stone_light', seg=4, M=M @ T(0, -0.2, 0), smooth=False)


def merlons(M, length, z, w=1.6, gap=1.3, h=1.8, d=1.4):
    k = int((length + gap) // (w + gap))
    span = k * w + (k - 1) * gap
    u0 = (length - span) / 2 + w / 2
    for i in range(k):
        box((u0 + i * (w + gap), 0, z + h / 2), (w, d, h), 'stone_light', M)


def tower(cx, cy, r=5.0, h=21.0):
    cyl((cx, cy, 0), r + 0.9, r, 3.0, 'stone_dark', seg=14)
    cyl((cx, cy, 3.0), r, r * 0.97, h - 3.0, 'stone', seg=14)
    cyl((cx, cy, 9.0), r + 0.2, r + 0.2, 0.6, 'stone_light', seg=14)
    # corbelled parapet
    cyl((cx, cy, h - 0.6), r * 0.97, r + 0.9, 1.4, 'stone_light', seg=14)
    cyl((cx, cy, h + 0.8), r + 0.9, r + 0.9, 1.2, 'stone', seg=14)
    for k in range(10):
        a = 2 * math.pi * k / 10
        m = T(cx + math.cos(a) * (r + 0.4), cy + math.sin(a) * (r + 0.4), h + 2.0) @ R(math.degrees(a) + 90, 'Z')
        box((0, 0, 0.9), (1.9, 1.1, 1.8), 'stone_light', m)
    # arrow slits facing out (-Y and sides)
    for a_deg, z in ((-90, 6.5), (-90, 13.5), (-140, 10.0), (-40, 10.0), (180 if cx < 0 else 0, 13.0)):
        a = math.radians(a_deg)
        p = Vector((cx + math.cos(a) * (r - 0.05), cy + math.sin(a) * (r - 0.05), z))
        m = T(*p) @ R(a_deg + 90, 'Z')
        box((0, 0, 0), (0.6, 0.4, 2.6), 'opening', m)
        box((0, -0.05, 1.5), (1.4, 0.5, 0.4), 'stone_light', m)
    # flag pole with a long pennant
    limb((cx, cy, h + 2.0), (cx, cy, h + 12.0), 0.2, 0.14, 'iron', seg=6)
    ball((cx, cy, h + 12.1), 0.35, 'bronze_gold', u=6, v=4)
    s = -1 if cx < 0 else 1

    def P(u, v):
        x = u * 7.0
        return Vector((cx + s * 0.2 + s * x, cy + math.sin(u * 5 + v) * 0.6 * u, h + 11.6 - v * (2.6 - 1.6 * u) - u * 0.8))

    sheet(P, 8, 2, 0.1, 'banner')


# ------------------------------------------------------------------------------------------------------ statue

K = 19.0  # metres of a 1.8 m knight -> studs (kneeling height ~26, the crest ~27)


def statue(ox, oy, oz):
    W = T(ox, oy, oz) @ S(K, K, K)
    B, G = 'bronze', 'bronze_gold'
    # down leg (left, knee on the plinth) and raised leg (right)
    limb((-0.12, 0.04, 0.54), (-0.13, 0.07, 0.08), 0.095, 0.072, B, M=W)
    ball((-0.13, 0.06, 0.08), 0.078, B, M=W)
    limb((-0.13, 0.08, 0.07), (-0.13, 0.44, 0.10), 0.068, 0.05, B, M=W)
    limb((-0.13, 0.44, 0.12), (-0.13, 0.58, 0.02), 0.055, 0.036, B, M=W, seg=6)
    limb((0.12, 0.0, 0.54), (0.15, -0.40, 0.50), 0.10, 0.075, B, M=W)
    ball((0.15, -0.41, 0.50), 0.08, B, M=W)
    ball((0.15, -0.44, 0.50), 0.05, G, M=W, sc=(1, 0.6, 1), u=8, v=4)  # knee cop rosette
    limb((0.15, -0.40, 0.48), (0.15, -0.37, 0.09), 0.072, 0.052, B, M=W)
    limb((0.15, -0.34, 0.07), (0.15, -0.58, 0.035), 0.06, 0.04, B, M=W, seg=6)
    # tassets (skirt of plates) and belt
    limb((0, 0.02, 0.80), (0, 0.02, 0.42), 0.17, 0.25, B, M=W, seg=12)
    limb((0, 0.02, 0.80), (0, 0.02, 0.74), 0.175, 0.175, G, M=W, seg=12)
    # tabard flap between the legs, a cloth fold reads well from the gate
    sheet(lambda u, v: W @ Vector(((u - 0.5) * 0.2, -0.18 - 0.06 * v - 0.03 * math.sin(u * math.pi), 0.74 - 0.5 * v)),
          3, 4, 0.02, B)
    # torso: breastplate leaning slightly forward
    limb((0, 0.02, 0.76), (0, -0.03, 1.04), 0.16, 0.22, B, M=W, seg=12)
    ball((0, -0.04, 0.95), 0.2, B, M=W, sc=(1.0, 0.78, 0.85), u=12, v=7)
    limb((0, -0.17, 0.80), (0, -0.20, 1.00), 0.02, 0.02, G, M=W, seg=4)  # ridge of the breastplate
    # pauldrons: big, layered, the silhouette's shoulders
    for s in (-1, 1):
        ball((s * 0.25, -0.03, 1.06), 0.135, B, M=W, sc=(1.1, 1.0, 0.75), u=10, v=6)
        ball((s * 0.27, -0.03, 1.0), 0.135, B, M=W, sc=(1.05, 0.95, 0.55), u=10, v=5)
        ball((s * 0.30, -0.03, 1.13), 0.06, G, M=W, sc=(1, 1, 0.5), u=6, v=4)
    # arms down to the hands on the pommel
    for s in (-1, 1):
        sh, el, ha = Vector((s * 0.24, -0.05, 1.0)), Vector((s * 0.27, -0.28, 0.80)), Vector((s * 0.05, -0.47, 0.93))
        limb(sh, el, 0.075, 0.06, B, M=W)
        ball(el, 0.065, B, M=W)
        limb(el, ha, 0.06, 0.05, B, M=W)
        limb(el + (ha - el) * 0.62, el + (ha - el) * 0.9, 0.065, 0.075, B, M=W, seg=8)  # gauntlet cuff
        ball(ha, 0.06, B, M=W, sc=(1.0, 1.2, 0.95), u=8, v=5)
    # the sword: blade driven into the plinth, crossguard, grip, wheel pommel (all gilded edges)
    blade = [(-0.045, 0.8), (0.045, 0.8), (0.035, -0.15), (0.0, -0.3), (-0.035, -0.15)]
    prism(blade, 0.025, B, W @ T(0, -0.48, 0))
    box((0, -0.48, 0.30), (0.012, 0.035, 0.85), G, W)  # fuller
    box((0, -0.48, 0.81), (0.46, 0.05, 0.045), G, W)
    for s in (-1, 1):
        limb((s * 0.23, -0.48, 0.81), (s * 0.27, -0.48, 0.75), 0.028, 0.02, G, M=W, seg=6)
    limb((0, -0.48, 0.83), (0, -0.48, 0.98), 0.024, 0.024, B, M=W, seg=6)
    cyl((0, 0, 0), 0.055, 0.055, 0.035, G, seg=10, M=W @ T(0, -0.48, 1.01) @ R(90, 'X') @ T(0, 0, -0.0175), smooth=True)
    # neck, gorget and the bowed great helm with a tall crest
    limb((0, -0.04, 1.02), (0, -0.06, 1.12), 0.1, 0.075, B, M=W, seg=10)
    Hm = W @ T(0, -0.06, 1.1) @ R(18, 'X')
    cyl((0, 0, 0.0), 0.128, 0.132, 0.25, B, seg=12, M=Hm, smooth=True)
    ball((0, 0, 0.25), 0.132, B, M=Hm, sc=(1, 1, 0.5), u=12, v=5)
    box((0, -0.128, 0.16), (0.19, 0.02, 0.028), 'opening', Hm)  # eye slit
    box((0, -0.134, 0.12), (0.022, 0.012, 0.2), G, Hm)  # nasal cross
    box((0, -0.132, 0.175), (0.22, 0.012, 0.02), G, Hm)
    crest = [(-0.13, 0.0), (-0.08, 0.06), (0.02, 0.10), (0.14, 0.09), (0.22, 0.03), (0.24, -0.05), (0.12, 0.0),
             (-0.02, -0.01)]
    prism([(y, z) for y, z in crest], 0.035, B, Hm @ T(0, 0, 0.29) @ R(90, 'Z'))
    # cape from the shoulders down the back, pooling on the plinth (big readable mass behind the knight)

    def cape(u, v):
        x = (u - 0.5) * (0.48 + 0.62 * v)
        y = 0.10 + 0.52 * v ** 1.6 + 0.05 * math.sin(u * math.pi * 5) * v
        z = 1.08 - 1.06 * v + (0.06 * v * v if v > 0.8 else 0)
        return W @ Vector((x, y + 0.06 * math.sin(v * math.pi) * (1 - abs(u - 0.5)), max(z, 0.015)))

    sheet(cape, 10, 9, 0.35, B)


def patina():
    """Patina where rain runs over bronze: upward-facing faces of the statue turn green."""
    b, g = MAT_IDX['bronze'], MAT_IDX['patina']
    for f in bm.faces:
        if f.material_index == b and f.normal.z > 0.72:
            f.material_index = g


# ------------------------------------------------------------------------------------------------------ props


def dummy(x, y, rot=0.0):
    M = T(x, y, 0) @ R(rot, 'Z')
    cyl((0, 0, 0), 0.9, 0.9, 0.4, 'stone_dark', seg=8, M=M)
    limb((0, 0, 0.3), (0, 0, 7.2), 0.28, 0.24, 'wood', seg=6, M=M)
    limb((-2.4, 0, 4.9), (2.4, 0, 4.7), 0.2, 0.2, 'wood', seg=6, M=M)
    limb((0, 0, 2.6), (0, 0, 5.4), 0.95, 1.05, 'straw', seg=8, M=M)
    for z in (3.1, 4.8):
        cyl((0, 0, z), 1.08, 1.08, 0.25, 'wood_light', seg=8, M=M)
    ball((0, 0, 6.3), 0.85, 'cloth', M=M, u=8, v=5)
    box((0, -0.05, 4.3), (1.8, 2.3, 1.6), 'cloth', M)  # sack vest
    for s in (-1, 1):  # straw ends of the arms
        cyl((s * 2.4, 0, 4.8), 0.32, 0.5, 0.6, 'straw', seg=6, M=M @ T(s * 2.4, 0, 4.8) @ R(s * 90, 'Y') @ T(-s * 2.4, 0, -4.8))
    # old wooden shield tied to one arm
    m = M @ T(-2.0, -0.4, 4.2)
    cyl((0, 0, 0), 1.0, 1.0, 0.18, 'wood_light', seg=10, M=m @ R(90, 'X'))
    ball((0, -0.2, 0), 0.25, 'iron', M=m, u=6, v=4)


def round_shield(M, r=1.3, red=True):
    m = M @ R(90, 'X')
    cyl((0, 0, -0.1), r, r, 0.2, 'banner' if red else 'wood_light', seg=10, M=m)
    cyl((0, 0, -0.14), r + 0.1, r + 0.1, 0.12, 'iron', seg=10, M=m)
    ball((0, -0.12, 0), r * 0.25, 'iron', M=M, sc=(1, 0.6, 1), u=6, v=3)
    box((0, -0.12, 0), (0.25, 0.08, 2 * r * 0.95), 'iron', M)


def weapon_rack(x, y, rot=0.0, n=5):
    M = T(x, y, 0) @ R(rot, 'Z')
    L = 7.0
    for s in (-1, 1):
        limb((s * L / 2, -0.8, 0), (s * L / 2, 0, 4.6), 0.18, 0.16, 'wood', seg=6, M=M)
        limb((s * L / 2, 0.8, 0), (s * L / 2, 0, 4.6), 0.18, 0.16, 'wood', seg=6, M=M)
    box((0, 0, 4.3), (L + 0.6, 0.35, 0.35), 'wood', M)
    box((0, -0.35, 1.0), (L + 0.6, 0.3, 0.3), 'wood', M)
    for i in range(n):
        u = -L / 2 + 0.9 + i * (L - 1.8) / (n - 1)
        kind = i % 3
        if kind == 0:  # spear
            limb((u, -0.5, 0.1), (u + 0.1, 0.1, 6.4), 0.09, 0.09, 'wood_light', seg=5, M=M)
            limb((u + 0.1, 0.1, 6.4), (u + 0.12, 0.15, 7.6), 0.18, 0.0, 'iron', seg=4, M=M, smooth=False)
        elif kind == 1:  # sword
            prism([(-0.13, 0.4), (0.13, 0.4), (0.13, 4.0), (0.0, 4.4), (-0.13, 4.0)], 0.06, 'iron', M @ T(u, -0.45, 0) @ R(-8, 'X'))
            box((u, -0.45, 0.4), (0.9, 0.18, 0.18), 'iron', M)
            limb((u, -0.45, 0.4), (u, -0.6, -0.4), 0.08, 0.08, 'wood', seg=5, M=M)
        else:  # axe
            limb((u, -0.5, 0.1), (u + 0.1, 0.1, 5.0), 0.1, 0.1, 'wood_light', seg=5, M=M)
            prism([(0, 0), (1.1, 0.5), (1.2, -0.9), (0, -0.4)], 0.12, 'iron', M @ T(u + 0.1, 0.05, 4.7))
    for i, s in enumerate((-1, 1)):  # shields leaning on the rack ends
        round_shield(M @ T(s * (L / 2 - 1.5), -1.0, 1.4) @ R(-15, 'X'), 1.3, red=(i == 0))


def war_drum(x, y):
    M = T(x, y, 0)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        limb((math.cos(a) * 2.2, math.sin(a) * 2.2, 0), (math.cos(a) * 1.6, math.sin(a) * 1.6, 2.4), 0.16, 0.14, 'wood', seg=5, M=M)
    cyl((0, 0, 2.2), 2.1, 2.3, 3.0, 'wood_light', seg=14, M=M)
    cyl((0, 0, 5.2), 2.32, 2.32, 0.08, 'hide', seg=14, M=M)
    for z in (2.2, 5.0):
        cyl((0, 0, z), 2.4, 2.4, 0.3, 'banner', seg=14, M=M)
    for k in range(10):  # cord zigzag
        a0 = 2 * math.pi * k / 10
        a1 = 2 * math.pi * (k + 0.5) / 10
        limb((math.cos(a0) * 2.42, math.sin(a0) * 2.42, 2.5), (math.cos(a1) * 2.38, math.sin(a1) * 2.38, 5.0), 0.05, 0.05,
             'cloth', seg=3, M=M, smooth=False)
    for s in (-1, 1):  # mallets on the skin
        limb((s * 0.6, -0.4, 5.35), (s * 1.6, -2.4, 5.6), 0.08, 0.08, 'wood', seg=5, M=M)
        ball((s * 0.55, -0.3, 5.42), 0.3, 'hide', M=M, u=6, v=4)


def fire_basket(x, y, h=4.2):
    M = T(x, y, 0)
    cyl((0, 0, 0), 1.2, 1.0, 0.5, 'stone_dark', seg=8, M=M)
    for k in range(3):
        a = 2 * math.pi * k / 3
        limb((math.cos(a) * 1.0, math.sin(a) * 1.0, 0.5), (math.cos(a) * 0.4, math.sin(a) * 0.4, h - 1.3), 0.12, 0.1, 'iron', seg=5, M=M)
    cyl((0, 0, h - 1.4), 0.6, 1.6, 1.4, 'iron', seg=10, M=M)
    cyl((0, 0, h - 0.1), 1.65, 1.65, 0.18, 'iron', seg=10, M=M)
    cyl((0, 0, h - 0.4), 1.4, 1.2, 0.45, 'coal', seg=10, M=M)
    r = random.Random(int(x * 10 + y))
    for k in range(6):
        a = 2 * math.pi * k / 6 + r.uniform(-0.3, 0.3)
        d = r.uniform(0.2, 0.9)
        hh = r.uniform(1.4, 2.8) * (1.3 if d < 0.5 else 1.0)
        cyl((math.cos(a) * d, math.sin(a) * d, h - 0.1), 0.55, 0.0, hh, 'fire', seg=5, M=M)


def counter_and_arcade(x_wall=22.0, y0=-18.0, y1=-4.0):
    """Lean-to arcade on the inner face of the east wing with the Warrior vendor's counter."""
    xc = 16.6
    cols = [y0 + 0.8 + i * (y1 - y0 - 1.6) / 3 for i in range(4)]
    for yc in cols:
        box((xc, yc, 0.3), (1.9, 1.9, 0.6), 'stone_dark', bevel=0.1)
        cyl((xc, yc, 0.6), 0.65, 0.58, 6.4, 'stone_light', seg=10, smooth=True)
        box((xc, yc, 7.2), (1.7, 1.7, 0.7), 'stone_light')
    M = frame(Vector((xc, 0, 0)), (0, 1, 0), (-1, 0, 0))
    for i in range(3):
        a, b = cols[i], cols[i + 1]
        w = b - a - 1.7
        prism(arch_pts(w, 7.55 - 0.0, 0.0001 + 0.5, seg=8, square_top=7.55 + w / 2 + 1.2), 1.5,
              'stone_light', M @ T((a + b) / 2, -0.75 + 0.75, 0) @ T(0, 0, 0), y0=-0.75)
    box((xc, (y0 + y1) / 2, 7.55 + (cols[1] - cols[0] - 1.7) / 2 + 1.5), (1.7, y1 - y0, 0.6), 'stone_light')
    # lean-to slate roof
    z0 = 7.55 + (cols[1] - cols[0] - 1.7) / 2 + 1.8
    slope = math.degrees(math.atan2(3.0, x_wall - xc))
    run = math.hypot(x_wall - xc + 1.2, 3.0)
    for k in range(3):
        c = Vector((xc - 0.6 + (x_wall - xc + 1.2) * (k + 0.5) / 3, (y0 + y1) / 2, z0 + 3.0 * (k + 0.5) / 3 + 0.2))
        box((0, 0, 0), (run / 3 + 0.4, y1 - y0 + 1.6, 0.4), ('slate', 'slate_dark')[k % 2], T(*c) @ R(-slope, 'Y'))
    # counter
    box((19.0, (y0 + y1) / 2, 1.8), (1.6, 9.0, 3.6), 'wood', bevel=0.08)
    box((18.85, (y0 + y1) / 2, 3.7), (2.2, 9.6, 0.3), 'wood_light')
    for k in range(4):
        box((18.15, (y0 + y1) / 2 - 3.6 + k * 2.4, 1.8), (0.25, 0.25, 3.4), 'iron')
    # red cloth on the counter with the shield
    box((18.05, (y0 + y1) / 2, 2.8), (0.08, 4.0, 1.8), 'banner')
    shield_emblem(frame(Vector((17.98, (y0 + y1) / 2, 2.8)), (0, 1, 0), (-1, 0, 0)) @ R(0, 'Z'), 0.6, 'iron', 'bronze_gold', 0.1)
    # goods: a helmet, a sword on the counter, shields on the wall behind
    ball((18.8, (y0 + y1) / 2 + 2.5, 4.3), 0.6, 'iron', sc=(1, 1, 0.85), u=8, v=5)
    prism([(-0.15, 0), (0.15, 0), (0.15, 3.0), (0, 3.4), (-0.15, 3.0)], 0.06, 'iron',
          T(18.7, (y0 + y1) / 2 - 3.0, 3.9) @ R(90, 'X') @ R(90, 'Z'))
    W = frame(Vector((x_wall, 0, 0)), (0, -1, 0), (-1, 0, 0))
    for k, (u, z) in enumerate(((y0 + 3, 5.0), (y0 + 7, 6.0), (y0 + 11, 5.0))):
        round_shield(frame(Vector((x_wall - 0.3, u, z)), (0, -1, 0), (-1, 0, 0)) @ R(180, 'Z'), 1.1, red=(k != 1))
    for k in range(3):  # barrels and a crate by the counter
        cyl((20.5, y1 - 1.0 - k * 1.9, 0), 0.8, 0.8, 2.2, 'wood_light', seg=10)
        cyl((20.5, y1 - 1.0 - k * 1.9, 0.4), 0.85, 0.85, 0.2, 'iron', seg=10)
        cyl((20.5, y1 - 1.0 - k * 1.9, 1.6), 0.85, 0.85, 0.2, 'iron', seg=10)
    box((20.6, y0 + 1.6, 0.9), (1.8, 1.8, 1.8), 'wood', bevel=0.06)
    # hanging sign on an iron bracket from the gate-side column
    yc = cols[0]
    limb((xc, yc, 6.6), (xc - 2.8, yc, 6.6), 0.1, 0.1, 'iron', seg=5)
    limb((xc - 0.4, yc, 5.6), (xc - 2.0, yc, 6.6), 0.07, 0.07, 'iron', seg=4)
    box((xc - 2.0, yc, 4.9), (2.4, 0.2, 2.2), 'wood', bevel=0.05)
    shield_emblem(frame(Vector((xc - 2.0, yc - 0.12, 4.9)), (1, 0, 0), (0, -1, 0)), 0.7, 'banner', 'iron', 0.1)
    shield_emblem(frame(Vector((xc - 2.0, yc + 0.12, 4.9)), (-1, 0, 0), (0, 1, 0)), 0.7, 'banner', 'iron', 0.1)


# ------------------------------------------------------------------------------------------------------ layout


def build():
    # foundation + courtyard paving
    box((0, 0, -0.5), (62, 52, 1.0), 'stone_dark')
    cx0, cx1, cy0, cy1 = -22.0, 22.0, -25.0, 17.0
    r = random.Random(3)
    step = 5.0
    y = cy0
    row = 0
    while y < cy1 - 0.1:
        x = cx0 + (step / 2 if row % 2 else 0)
        while x < cx1 - 0.1:
            w = min(step, cx1 - x)
            mx, my = x + w / 2, y + step / 2
            in_ring = math.hypot(mx + 10, my + 12) < 7.0
            in_plinth = abs(mx) < 9.5 and my > -10
            on_path = abs(mx) < 3.0
            if not in_ring and not in_plinth:
                mat = 'stone_path' if on_path else r.choice(('stone_floor', 'stone_floor', 'stone', 'stone_dark'))
                box((mx, my, 0.06 + r.uniform(-0.02, 0.03)), (w - 0.18, step - 0.18, 0.14), mat)
            x += w
        y += step
        row += 1
    # buildings
    wing(-30, 30, 17, 25)
    wing(-30, -22, -21, 17)
    wing(22, 30, -21, 17)
    # pavilion behind the statue: light stone, tall gable with a rose window = backdrop for the bronze
    box((0, 21.0, 9.0), (18.0, 10.0, 18.0), 'stone_light')
    # courtyard facades
    facade(Vector((-22, 17, 0)), (-1, 0, 0), (0, -1, 0), 8, H2, [4.0], seed=1)  # NW stub of the back wing
    facade(Vector((-9, 16, 0)), (-1, 0, 0), (0, -1, 0), 13, H2, [3.5, 9.5], doors=(9.5,), warm={(0, 0)}, seed=2)
    facade(Vector((22, 17, 0)), (-1, 0, 0), (0, -1, 0), 8, H2, [4.0], seed=3)
    facade(Vector((22, 17, 0)), (0, -1, 0), (-1, 0, 0), 38, H2, [4.5, 25.0, 31.0], doors=(), warm={(0, 0), (1, 1)},
           blocks=12, seed=4)
    facade(Vector((-22, -21, 0)), (0, 1, 0), (1, 0, 0), 38, H2, [6.0, 12.5, 19.0, 25.5, 32.0], doors=(19.0,),
           warm={(1, 0), (3, 1), (4, 0)}, blocks=14, seed=5)
    # outer facades (simpler; the streets see them)
    facade(Vector((-30, 25, 0)), (0, -1, 0), (-1, 0, 0), 46, H2, [9.0, 23.0, 37.0], warm={(1, 0)}, blocks=6,
           seed=6, simple=True)
    facade(Vector((30, -21, 0)), (0, 1, 0), (1, 0, 0), 46, H2, [9.0, 23.0, 37.0], warm={(2, 1)}, blocks=6,
           seed=7, simple=True)
    facade(Vector((30, 25, 0)), (-1, 0, 0), (0, 1, 0), 60, H2, [7.0, 18.0, 42.0, 53.0], blocks=6,
           seed=8, simple=True)
    # pavilion front: big door, tall windows, the rose window, string courses
    PM = frame(Vector((9, 16, 0)), (-1, 0, 0), (0, -1, 0))
    box((9, -0.25, 1.0), (18.4, 0.5, 2.0), 'stone', PM)
    box((9, -0.25, H1), (18.4, 0.5, 0.6), 'stone', PM)
    for u in (0.4, 17.6):  # pilasters
        box((u, 0.4, 9.0), (1.4, 0.8, 18.0), 'stone', PM)
    for u in (3.5, 14.5):
        window(PM, u, H1 + 1.8, 2.4, 5.6, warm=False)
    box((9, 0.4, 18.0), (19.0, 0.8, 0.9), 'stone', PM)
    # gable of the pavilion (above 18) and its roof along Y; it stays below the statue's shoulders
    gable_roof((0, 15.0), (0, 27.0), 10.2, 7.5, 18.0, over=1.0)
    rose = T(0, 15.2, 21.6) @ R(90, 'X')
    cyl((0, 0, -0.4), 2.7, 2.7, 0.6, 'stone', seg=16, M=rose)
    cyl((0, 0, -0.5), 2.2, 2.2, 0.6, 'window_warm', seg=16, M=rose)
    for k in range(6):
        box((0, 0, 0), (4.4, 0.3, 0.3), 'stone', rose @ R(30 * k, 'Z') @ T(0, 0, -0.55) @ R(90, 'X') @ R(90, 'X'))
    cyl((0, 0, -0.65), 0.7, 0.7, 0.4, 'stone', seg=8, M=rose)
    # roofs
    gable_roof((-30, 21), (30, 21), 5.6, 7.5, H2, over=1.0)
    gable_roof((-26, -18), (-26, 21), 5.6, 7.5, H2, over=0.6, end_gables=(False, False))
    gable_roof((26, -18), (26, 21), 5.6, 7.5, H2, over=0.6, end_gables=(False, False))
    # chimneys
    for (x, y) in ((-18, 23.5), (18, 23.5), (-27.5, 0), (27.5, 6)):
        box((x, y, H2 + 6.5), (1.8, 1.8, 6.0), 'stone_dark')
        box((x, y, H2 + 9.6), (2.3, 2.3, 0.5), 'stone')
    # eaves banners on the courtyard: two huge ones framing the statue + one per side wing
    banner((-12.5, 15.6, 16.0), (1, 0, 0), (0, -1, 0), 3.4, 12.5, seed=0.3)
    banner((12.5, 15.6, 16.0), (1, 0, 0), (0, -1, 0), 3.4, 12.5, seed=1.7)
    banner((-21.5, -2.0, 15.5), (0, 1, 0), (1, 0, 0), 2.8, 9.0, seed=2.5)
    banner((21.5, 4.0, 15.5), (0, -1, 0), (-1, 0, 0), 2.8, 9.0, seed=0.9)
    # corner towers and the gate wall
    tower(-26, -22)
    tower(26, -22)
    GM = frame(Vector((0, -23.0, 0)), (1, 0, 0), (0, -1, 0))
    for s in (-1, 1):
        x0 = s * 8.5
        x1 = s * 21.5
        box(((x0 + x1) / 2, -23.0, 3.5), (abs(x1 - x0), 2.0, 7.0), 'stone')
        box(((x0 + x1) / 2, -24.1, 0.8), (abs(x1 - x0), 0.4, 1.6), 'stone_dark')
        box(((x0 + x1) / 2, -23.0, 7.2), (abs(x1 - x0) + 0.2, 2.4, 0.5), 'stone_light')
        merlons(frame(Vector((min(x0, x1), -23.0, 0)), (1, 0, 0), (0, -1, 0)), abs(x1 - x0), 7.45, d=1.0)
        # shields hung on the outside of the wall
        for k in range(3):
            xs = x0 + (x1 - x0) * (k + 0.5) / 3
            round_shield(frame(Vector((xs, -24.2, 4.3)), (1, 0, 0), (0, 1, 0)), 1.0, red=(k % 2 == 0))
    # gate: square frame with an arch, battlements, a big iron shield with crossed swords over it
    prism(arch_pts(11.0, 8.5, 2.2, seg=10, square_top=17.0), 3.2, 'stone', GM, y0=-1.6)
    prism(arch_pts(11.0, 8.5, 0.7, seg=10), 0.6, 'stone_light', GM, y0=1.6)
    for s in (-1, 1):
        box((s * 6.6, -23.0, 0.9), (2.4, 3.6, 1.8), 'stone_dark')
        box((s * 7.2, -24.4, 8.5), (1.2, 0.6, 17.0), 'stone_light')
    box((0, -23.0, 17.2), (16.2, 3.6, 0.6), 'stone_light')
    merlons(frame(Vector((-8.1, -23.0, 0)), (1, 0, 0), (0, -1, 0)), 16.2, 17.5, d=1.2)
    SM = frame(Vector((0, -24.75, 13.6)), (1, 0, 0), (0, 1, 0))  # local -y = outwards
    for s in (-1, 1):  # crossed swords behind the shield
        prism([(-0.25, -4.6), (0.25, -4.6), (0.25, 3.6), (0, 4.4), (-0.25, 3.6)], 0.2, 'iron',
              SM @ T(0, 0.15, 0) @ R(s * 38, 'Y'))
        box((0, 0, 0), (1.8, 0.3, 0.35), 'bronze_gold', SM @ R(s * 38, 'Y') @ T(0, 0.15, -3.3))
    shield_emblem(SM @ T(0, -0.1, 0), 2.2, 'banner', 'iron', depth=0.4)
    prism([(x * 2.45, z * 2.45) for x, z in SHIELD], 0.3, 'iron', SM @ T(0, 0.15, 0))
    # gate banners on the outside
    banner((-9.6, -24.9, 15.6), (1, 0, 0), (0, -1, 0), 2.6, 9.5, seed=3.1)
    banner((9.6, -24.9, 15.6), (1, 0, 0), (0, -1, 0), 2.6, 9.5, seed=4.2)
    # plinth of the statue: stairs, two stepped blocks, a cornice, a bronze plaque
    box((0, 5.0, 0.7), (19.0, 25.0, 1.4), 'stone_dark', bevel=0.12)
    box((0, 5.0, 3.65), (16.6, 22.6, 4.5), 'stone_light', bevel=0.12)
    box((0, 5.3, 6.35), (17.4, 23.4, 0.9), 'stone', bevel=0.08)
    for k in range(3):  # stairs to the front of the plinth
        box((0, -8.0 - 0.9 * k, 0.7 * (3 - k) / 3), (8.0, 0.9, 1.4 * (3 - k) / 3), "stone_path")
    PL = frame(Vector((0, -6.32, 3.7)), (1, 0, 0), (0, -1, 0))
    box((0, 0.02, 0), (7.0, 0.12, 1.6), 'bronze', PL)
    box((0, 0.06, 0), (6.4, 0.08, 1.1), 'bronze_gold', PL)
    # broken flagstones around the blade (it was driven in hard)
    for k in range(7):
        a = 2 * math.pi * k / 7 + 0.3
        box((math.cos(a) * 1.5, -4.12 + math.sin(a) * 1.6, 6.82), (1.4, 0.9, 0.12), 'stone_dark',
            rot=((math.degrees(a), 'Z'), (8, 'X')))
    statue(0.0, 5.0, 6.8)
    patina()
    # sand sparring ring with a curb of stones and two posts with a rope
    cyl((-10, -12, 0), 6.4, 6.3, 0.18, 'sand', seg=20)
    for k in range(16):
        a = 2 * math.pi * k / 16
        box((-10 + math.cos(a) * 6.8, -12 + math.sin(a) * 6.8, 0.25), (2.6, 0.9, 0.5), 'stone_light',
            rot=(math.degrees(a) + 90, 'Z'))
    for k in range(6):
        a = 2 * math.pi * k / 6 + 0.25
        p = Vector((-10 + math.cos(a) * 7.4, -12 + math.sin(a) * 7.4, 0))
        limb(p, p + Vector((0, 0, 3.2)), 0.22, 0.2, 'wood', seg=6)
        a2 = 2 * math.pi * (k + 1) / 6 + 0.25
        q = Vector((-10 + math.cos(a2) * 7.4, -12 + math.sin(a2) * 7.4, 0))
        if k != 1:  # gap = entrance of the ring
            limb(p + Vector((0, 0, 2.7)), (p + q) / 2 + Vector((0, 0, 2.2)), 0.07, 0.07, 'cloth', seg=4)
            limb((p + q) / 2 + Vector((0, 0, 2.2)), q + Vector((0, 0, 2.7)), 0.07, 0.07, 'cloth', seg=4)
    # training swords stuck in the sand
    for (x, y, a) in ((-12.0, -10.0, 10), (-7.5, -14.0, -14)):
        prism([(-0.15, -0.6), (0.15, -0.6), (0.15, 2.4), (-0.15, 2.4)], 0.12, 'wood_light', T(x, y, 0) @ R(a, 'Y'))
        box((0, 0, 0), (1.0, 0.2, 0.2), 'wood', T(x, y, 0) @ R(a, 'Y') @ T(0, 0, 2.4))
    # dummies, racks, drum, fire baskets
    dummy(-16.0, -1.0, 20)
    dummy(-12.5, 4.5, -15)
    dummy(-17.0, 9.5, 35)
    weapon_rack(-20.6, -13.0, -90)
    weapon_rack(-20.6, 12.0, -90, n=4)
    weapon_rack(13.0, 14.6, 180, n=4)
    war_drum(13.0, 1.0)
    fire_basket(-10.0, -8.6)
    fire_basket(10.0, -8.6)
    counter_and_arcade()
    # wall shields along the west wing over the racks
    for k, y in enumerate((-15.5, -10.5, 9.5, 14.5)):
        round_shield(frame(Vector((-21.75, y, 6.4)), (0, 1, 0), (1, 0, 0)) @ R(180, 'Z'), 1.15, red=(k % 2 == 0))


# ------------------------------------------------------------------------------------------------------ scene


def lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def make_material(name, hexc, rough, metal, emit):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes.get('Principled BSDF')
    h = hexc.lstrip('#')
    col = [lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)] + [1.0]
    p.inputs['Base Color'].default_value = col
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    if emit:
        p.inputs['Emission Color'].default_value = col
        p.inputs['Emission Strength'].default_value = emit
    m.diffuse_color = col
    return m


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('miasto_koszary')
    bm.to_mesh(me)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    used = sorted({p.material_index for p in me.polygons})
    for n, (hx, ro, mt, em) in MATS.items():
        me.materials.append(make_material('koszary_' + n, hx, ro, mt, em))
    ob = bpy.data.objects.new('miasto_koszary', me)
    sc = bpy.context.scene
    sc.collection.objects.link(ob)
    xs = [v.co for v in me.vertices]
    lo = Vector((min(v.x for v in xs), min(v.y for v in xs), min(v.z for v in xs)))
    hi = Vector((max(v.x for v in xs), max(v.y for v in xs), max(v.z for v in xs)))
    print('TRIS', tris, 'MATS', len(used), 'BOUNDS', tuple(round(c, 1) for c in lo), tuple(round(c, 1) for c in hi))
    # drop unused material slots before export
    glb = os.path.join(HERE, VER + '.glb')
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.gltf(filepath=glb, export_format='GLB', use_selection=True, export_yup=True,
                              export_apply=True, export_materials='EXPORT')
    print('GLB', glb, os.path.getsize(glb), 'bytes', round(time.time() - t0, 1), 's')
    if RENDER:
        render(sc, ob)


def look_at(cam, target):
    d = Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def render(sc, ob):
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
    sc.render.threads = os.cpu_count() or 4
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = 'Standard'  # painted colours as they are (closer to the game)
    # ground around the plaza (cobbles) so the model does not float
    gm = bpy.data.meshes.new('ground')
    gb = bmesh.new()
    bmesh.ops.create_grid(gb, x_segments=1, y_segments=1, size=400)
    gb.to_mesh(gm)
    g = bpy.data.objects.new('ground', gm)
    gm.materials.append(make_material('ground', '#6F675C', 0.95, 0, 0))
    g.location.z = -0.05
    sc.collection.objects.link(g)
    # afternoon sun from the front-left, sky
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 3.6
    sun_d.angle = math.radians(1.5)
    sun_d.color = (1.0, 0.93, 0.82)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    elev, azim = math.radians(34), math.radians(-128)  # azimuth of the direction the light comes from
    dvec = Vector((math.cos(elev) * math.cos(azim), math.cos(elev) * math.sin(azim), math.sin(elev)))
    sun.rotation_euler = (-dvec).to_track_quat('-Z', 'Y').to_euler()
    world = bpy.data.worlds.new('sky')
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes['Background']
    sky = nt.nodes.new('ShaderNodeTexSky')
    sky.sky_type = 'MULTIPLE_SCATTERING' if 'MULTIPLE_SCATTERING' in [e.identifier for e in sky.bl_rna.properties['sky_type'].enum_items] else 'HOSEK_WILKIE'
    try:
        sky.sun_elevation = elev
        sky.sun_rotation = azim + math.pi / 2
        sky.sun_disc = False
    except Exception:
        pass
    nt.links.new(sky.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.09
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    shots = {
        1: ((-30.0, -66.0, 5.5), (0.0, 2.0, 14.5), 26),  # 3/4 from player eye height outside the gate
        2: ((-62.0, -92.0, 72.0), (0.0, 0.0, 6.0), 30),  # game camera, ~35 deg down, further out
        3: ((-80.0, -135.0, 20.0), (0.0, 0.0, 15.0), 35),  # silhouette on a light background
    }
    for k in SHOTS:
        loc, tgt, lens = shots[k]
        cam.location = Vector(loc)
        cam_d.lens = lens
        cam_d.clip_end = 1000
        look_at(cam, tgt)
        sil = k == 3
        if sil:
            dark = make_material('sil', '#1E1E22', 1.0, 0, 0)
            sc.view_layers[0].material_override = dark
            g.hide_render = True
            nt.links.new(nt.nodes.new('ShaderNodeRGB').outputs[0], bg.inputs['Color'])
            for n in nt.nodes:
                if n.bl_idname == 'ShaderNodeRGB':
                    n.outputs[0].default_value = (0.92, 0.92, 0.9, 1)
            bg.inputs['Strength'].default_value = 1.0
            sun_d.energy = 0.0
        sc.render.filepath = os.path.join(HERE, '%s_%d.png' % (VER, k))
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER', k, round(time.time() - t, 1), 's')


main()
