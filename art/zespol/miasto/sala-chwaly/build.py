"""miasto.sala-chwaly v1: the Champions' Square / Hall of Fame beside the Arena (owner: "the monuments and the hall
of fame with the rankings are very cramped; make the board nicer, set the statues wider apart").

Same game concept as pvp.plac v04 (World/ChampionSquare, Data/Town/Types TownModelFame): EIGHT plinths (west 4 = the
arena brackets' 1v1 champions, east 4 = the tournament's, bracket order 1..4 from the entrance back), each with a
carved plaque spot on its front and the class statue (Assets.Kit.city.city_champion_<class>, separate models) on its
top, and TWO 12 x 6 writing fields facing -Y (1v1 on the front, 3v3 on the back). Only the building changed:

  A "Exedra": an open half-round colonnade (r 22.5) round a paved square; the eight plinths stand 9 studs apart on
    a ring (r 17.5) in front of it, each with a banner in a class colour behind; the Champions' Fire in a bronze
    bowl on a three-step dais in the middle with bronze lines in the floor; a raised attic with the crossed-swords
    trophy and four class pennants at the back; the two boards are free-standing stone aediculae (pediment, slate
    roof, bronze frame, hall emblem, lanterns, class pennants) flanking the forecourt.
  B "Triumph": an avenue of plinths (two rows 24 apart, 7.8 along) from four class banner masts at the entrance to
    a triumphal arch; the Fire on its dais before the arch's gate; the boards sit in the arch's two wings under
    slate canopies with lanterns, readable from both faces (the gate lets players through to the back side).

1 stud = 1 Blender unit, Z up, front (the approach) = -Y. One mesh per material `<colour key>__<Roblox material>`.
Writes vA.glb / vB.glb, vA.json / vB.json (the game spots) and renders v{A,B}_{1,2,3}.png next to this file.

python3 art/zespol/miasto/sala-chwaly/build.py --variant A|A2|A3|B [--no-render] [--no-glb] [--samples 40]
    [--shots 1,2,3] (A2/A3: shots 1-5; A3 also 2b, the tournament board with a mock ranking, render only)
"""
import bpy, bmesh, sys, os, math, random, time, json
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import kit  # noqa: E402  art/zespol/kit.py (the Arena's and the barracks' stone language)
from kit import T, R, S, I4, box, cyl, limb, prism, sheet, frame, flame_drop, voussoir_arch  # noqa: E402

argv = sys.argv[1:]
VAR = (argv[argv.index('--variant') + 1] if '--variant' in argv else 'A').upper()
RENDER = '--no-render' not in argv
GLB = '--no-glb' not in argv
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 40
SHOTS = [(int(s) if s.isdigit() else s) for s in argv[argv.index('--shots') + 1].split(',')] if '--shots' in argv \
    else [1, 2, 3]
OUT = os.path.join(HERE, 'v' + VAR)
A2 = VAR in ('A2', 'A3')  # A + the critic's fixes (round 7): new Fire, dressed outer wall, wider entrance, banner signs
A3 = VAR == 'A3'  # A2 + round 8: gilt wreaths, niches and plaques on the back wall, lanterns off the sightlines

# extra materials for this square (same table shape as kit.MATS)
kit.MATS.update({
    'braz_posag': ('#6B5032', 0.5, 0.75, 0, 'Metal'),  # warm statue bronze (statues' posag_bronze family)
    'tablica': ('#2B2622', 0.9, 0.0, 0, 'Slate'),  # the boards' dark writing stone (World/ChampionSquare STONE)
    'ogien_jasny': ('#FFD08A', 0.9, 0.0, 2.6, 'Neon'),
    'zywoplot': ('#2B4C35', 1.0, 0.0, 0, 'LeafyGrass'),
    'kl_mag': ('#7A6CFF', 0.95, 0.0, 0, 'Fabric'),
    'kl_lowca': ('#5FAF4A', 0.95, 0.0, 0, 'Fabric'),
    'kl_woj': ('#C8402E', 0.95, 0.0, 0, 'Fabric'),
    'kl_kap': ('#FFD27A', 0.95, 0.0, 0, 'Fabric'),
    # A2's Fire: only the smallest inner tongue is Neon; the outer two are plain orange (lit by the Fire's light)
    'ogien_zew': ('#FF8A3C', 0.85, 0.0, 0, 'SmoothPlastic'),
    'ogien_sr': ('#FFB04E', 0.85, 0.0, 0, 'SmoothPlastic'),
    'zar_ciemny': ('#8E2414', 0.9, 0.0, 0.5, 'Neon'),  # the dark-red ember ring on the bowl's rim
    'kamien_boniowany': ('#6A6864', 0.93, 0.0, 0, 'Slate'),  # A3: the back wall's rusticated panels
})
kit.MAT_IDX.clear()
kit.MAT_IDX.update({n: i for i, n in enumerate(kit.MATS)})
MATS = kit.MATS
CLASS_MAT = {'Warrior': 'kl_woj', 'Hunter': 'kl_lowca', 'Mage': 'kl_mag', 'Cleric': 'kl_kap'}

Z0 = 0.8  # the square's floor (the street around is 0)
LIGHTS = []  # (x, y, z, range, brightness, kind) -- the game's point lights (<= 6)
LAYOUT = {'variant': VAR, 'floor': Z0, 'plinths': [], 'boards': [], 'lights': LIGHTS, 'npc': None}
BLOCKERS = []  # (x, y, radius): no floor slabs under these


def bm():
    return kit.bm


# ------------------------------------------------------------------------------------------------ helpers

def prism_up(pts, z0, z1, mat):
    """Convex or concave outline `pts` (x, y) extruded from z0 to z1 (closed)."""
    a = [bm().verts.new((x, y, z0)) for x, y in pts]
    b = [bm().verts.new((x, y, z1)) for x, y in pts]
    bm().faces.new(list(reversed(a)))
    bm().faces.new(b)
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm().faces.new((a[i], a[j], b[j], b[i]))
    return kit._paint(a + b, mat)


def ring(cx, cy, r0, r1, a0, a1, zb0, zt0, mat, seg=None, zb1=None, zt1=None, bottom=True):
    """Closed annulus sector (angles in degrees). Inner edge from zb0 to zt0, outer from zb1 to zt1 (sloped roofs).
    bottom=False leaves out the underside (A3: rings resting on another ring or on a floor)."""
    zb1 = zb0 if zb1 is None else zb1
    zt1 = zt0 if zt1 is None else zt1
    if seg is None:
        seg = max(2, int(abs(a1 - a0) / 8))
    full = abs(abs(a1 - a0) - 360) < 1e-6
    rows = []
    for k in range(seg + (0 if full else 1)):
        a = math.radians(a0 + (a1 - a0) * k / seg)
        c, s = math.cos(a), math.sin(a)
        rows.append([bm().verts.new((cx + c * r, cy + s * r, z)) for r, z in
                     ((r0, zb0), (r1, zb1), (r1, zt1), (r0, zt0))])
    n = len(rows)
    for k in range(n if full else n - 1):
        p, q = rows[k], rows[(k + 1) % n]
        for i in ((0, 1, 2, 3) if bottom else (1, 2, 3)):
            j = (i + 1) % 4
            bm().faces.new((p[i], q[i], q[j], p[j]))
    if not full:
        bm().faces.new(rows[0])
        bm().faces.new(list(reversed(rows[-1])))
    return kit._paint([v for r in rows for v in r], mat)


def polar(c, r, deg, z=0.0):
    a = math.radians(deg)
    return (c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, z)


def drop_caps(verts, bottom=True, top=False):
    """Remove a cylinder's hidden end caps (the ngon whose verts all sit at its lowest / highest z)."""
    zs = [v.co.z for v in verts]
    for want, z in ((bottom, min(zs)), (top, max(zs))):
        if not want:
            continue
        for f in {f for v in verts for f in v.link_faces}:
            if len(f.verts) > 4 and all(abs(v.co.z - z) < 1e-4 for v in f.verts):
                bm().faces.remove(f)


def column(x, y, z0, h, r=0.55, mat='kamien_jasny', seg=8):
    """Tuscan column: square plinth, torus band, tapering shaft, echinus, abacus. A3: the caps hidden inside the
    stack (base, shaft and echinus undersides, the shaft's top) are left out."""
    box((x, y, z0 + 0.2), (r * 2.7, r * 2.7, 0.4), 'kamien')
    vs = cyl((x, y, z0 + 0.4), r + 0.22, r + 0.08, 0.32, mat, seg=seg)
    if A3:
        drop_caps(vs)
    vs = cyl((x, y, z0 + 0.72), r, r * 0.84, h - 1.6, mat, seg=seg, smooth=True)
    if A3:
        drop_caps(vs, top=True)
    vs = cyl((x, y, z0 + h - 0.88), r * 0.84, r + 0.3, 0.5, mat, seg=seg)
    if A3:
        drop_caps(vs)
    box((x, y, z0 + h - 0.19), (r * 2.9, r * 2.9, 0.38), 'kamien')


def disc_y(c, r, th, mat, seg=12, M=I4):
    """A disc facing local -Y (medallions on walls), centre c, thickness th towards -Y."""
    cyl((c[0], c[1], c[2]), r, r, th, mat, seg=seg, M=M, rot=(90, 'X'))


def swords(M, size, mat='zloto'):
    """Two crossed swords in local XZ (front -Y)."""
    for s in (-1, 1):
        m = M @ R(s * 38, 'Y')
        box((0, 0, 0), (0.16 * size, 0.12, 2.3 * size), mat, m)  # blade
        box((0, 0, -0.95 * size), (0.75 * size, 0.14, 0.14 * size), mat, m)  # cross-guard
        box((0, 0, -1.2 * size), (0.14 * size, 0.14, 0.45 * size), 'braz_posag', m)  # grip
        box((0, 0, -1.47 * size), (0.26 * size, 0.16, 0.18 * size), mat, m)  # pommel


def wreath(M, r, mat='zloto', n=7, th=0.22):
    """A laurel wreath in local XZ (front -Y), open at the top: two branches of slim leaves on a thin stem.
    A3: broad leaves lying along the branch (only 15 deg out), overlapping, on a visible stem: reads as a ring of
    gold from afar instead of a spiky star."""
    if A3:
        big = r > 1.2  # the attic's crown: leaf pairs on a stem; the small emblems: single leaves, no stem
        for s in (-1, 1):
            prev = None
            for k in range(n + 1 if big else 0):  # the stem: an arc of thin limbs
                a = math.radians(-90 + s * (8 + 152 * k / n))
                q = M @ Vector((math.cos(a) * r * 0.97, 0, math.sin(a) * r * 0.97))
                if prev is not None:
                    limb(prev, q, 0.06 * r, 0.06 * r, mat, seg=3, smooth=False)
                prev = q
            for k in range(n):
                a = math.radians(-90 + s * (14 + 146 * k / (n - 1)))
                x, z = math.cos(a) * r, math.sin(a) * r
                for side in ((-1, 1) if big else (0,)):  # a leaf pair: one leaning out, one in
                    rr = r * (1 + side * 0.1)
                    prism([(-0.3 * r, 0), (-0.08 * r, 0.13 * r), (0.3 * r, 0), (-0.08 * r, -0.13 * r)], th, mat,
                          M @ T(math.cos(a) * rr, 0, math.sin(a) * rr) @
                          R(-math.degrees(a) - 90 * s + side * s * 15, 'Y'))
        box((0, 0, -r), (0.26 * r, th + 0.04, 0.26 * r), mat, M, rot=(45, 'Y'))
        return
    for s in (-1, 1):
        for k in range(n):
            a = math.radians(-90 + s * (12 + 150 * k / (n - 1)))
            x, z = math.cos(a) * r, math.sin(a) * r
            tang = math.degrees(math.atan2(math.cos(a), -math.sin(a))) * s
            prism([(-0.36 * r, 0), (0, 0.11 * r), (0.36 * r, 0), (0, -0.11 * r)], 0.22, mat,
                  M @ T(x, 0, z) @ R(-math.degrees(a) - 90 + s * 35, 'Y'))
    box((0, 0, -r), (0.22 * r, 0.14, 0.22 * r), mat, M, rot=(45, 'Y'))


def emblem_arena(M, r=1.0):
    """The arena's hall emblem: a bronze round shield with gilt crossed swords (front -Y)."""
    disc_y((0, 0.0, 0), r, 0.18, 'braz_posag', seg=12, M=M)
    disc_y((0, -0.18, 0), r * 0.35, 0.1, 'zloto', seg=8, M=M)
    swords(M @ T(0, -0.3, 0.05 * r), r * 0.9)


def emblem_tourney(M, r=1.0):
    """The tournament's emblem: a gilt laurel wreath round a small bronze crown (front -Y)."""
    disc_y((0, 0.0, 0), r, 0.12, 'braz_posag', seg=12, M=M)
    wreath(M @ T(0, -0.2, 0), r * 0.78)
    m = M @ T(0, -0.22, 0)
    box((0, 0, -0.15 * r), (0.8 * r, 0.14, 0.25 * r), 'zloto', m)
    for k in range(3):
        box(((k - 1) * 0.32 * r, 0, 0.12 * r), (0.14 * r, 0.14, 0.32 * r), 'zloto', m)


def class_sign(M, cls, s):
    """Small gilt class sign in local XZ (front -Y): crystal, arrow (A2: a bow with a nocked arrow), sword (A2: two
    crossed swords, never a single sword with a cross-guard, which reads as a cross), rayed ring."""
    g = 'zloto'
    if A2 and cls == 'Hunter':
        pts = []
        for k in range(7):  # the bow's stave, bulging to -x, its string straight at x = 0.15 s
            z = (-1 + 2 * k / 6) * 1.0 * s
            pts.append(Vector((-0.55 * s * (1 - (z / s) ** 2) + 0.15 * s, 0, z)))
        for a, b in zip(pts[:-1], pts[1:]):
            limb(M @ a, M @ b, 0.08 * s, 0.08 * s, g, seg=4, smooth=False)
        box((0.15 * s, 0, 0), (0.05 * s, 0.08, 2.0 * s), g, M)  # string
        box((0.05 * s, 0, 0), (1.3 * s, 0.1, 0.1 * s), g, M)  # arrow shaft
        prism([(0.7 * s, 0.24 * s), (1.12 * s, 0), (0.7 * s, -0.24 * s)], 0.1, g, M)  # arrowhead
        for d in (-1, 1):
            box((-0.52 * s, 0, d * 0.1 * s), (0.3 * s, 0.1, 0.07 * s), g, M, rot=(d * 25, 'Y'))
        return
    if A2 and cls == 'Warrior':
        swords(M, 0.6 * s)
        return
    if cls == 'Mage':
        prism([(0, 1.1 * s), (0.55 * s, 0), (0, -1.1 * s), (-0.55 * s, 0)], 0.1, g, M)
    elif cls == 'Hunter':
        box((0, 0, -0.2 * s), (0.14 * s, 0.1, 1.6 * s), g, M)
        prism([(-0.5 * s, 0.45 * s), (0, 1.15 * s), (0.5 * s, 0.45 * s)], 0.1, g, M)
        for d in (-1, 1):
            box((d * 0.22 * s, 0, -0.85 * s), (0.12 * s, 0.1, 0.45 * s), g, M, rot=(d * 30, 'Y'))
    elif cls == 'Warrior':
        box((0, 0, 0.15 * s), (0.2 * s, 0.1, 1.7 * s), g, M)
        box((0, 0, -0.55 * s), (0.9 * s, 0.1, 0.16 * s), g, M)
        box((0, 0, -0.9 * s), (0.16 * s, 0.1, 0.5 * s), g, M)
    else:
        cyl((0, 0, 0), 0.5 * s, 0.5 * s, 0.1, g, seg=10, M=M, rot=(90, 'X'))
        for k in range(8):
            a = 360 * k / 8
            box((0, 0, 0), (0.12 * s, 0.1, 0.35 * s), g, M @ R(a, 'Y') @ T(0, 0, 0.82 * s))


def class_banner(top, t, n, w, h, cls, seed=0.0):
    """Hanging banner in the class colour, gilt top band, bronze rod with gilt knobs, pointed hem, class sign.
    `top` the rod's centre, t along the rod, n towards the viewer."""
    t, n = Vector(t).normalized(), Vector(n).normalized()
    top = Vector(top)
    up = Vector((0, 0, 1))
    mat = CLASS_MAT[cls]

    def P(u, v):
        x = (u - 0.5) * w
        z = -v * h
        if v > 0.82:
            k = (v - 0.82) / 0.18
            z -= (1 - abs(u - 0.5) * 2) * k * 0.16 * h
        wave = math.sin(u * math.pi * 2 + seed) * 0.06 * w * (0.3 + v)
        return top + t * x + n * (0.12 + wave) + up * z

    sheet(lambda u, v: P(u, 0.08 + v * 0.92), 2, 4, 0.1, mat)
    sheet(lambda u, v: P(u, v * 0.08) + n * 0.02, 2, 1, 0.08, 'zloto')
    limb(top - t * (w / 2 + 0.35) + n * 0.12, top + t * (w / 2 + 0.35) + n * 0.12, 0.09, 0.09, 'braz_posag', seg=6)
    for s in (-1, 1):
        box(top + t * s * (w / 2 + 0.42) + n * 0.12, (0.26, 0.26, 0.26), 'zloto')
    c = P(0.5, 0.42)
    class_sign(frame(c + n * 0.2, -t, -n), cls, w * 0.16)


def pennant(base, h, cls, flip=1.0, seed=0.0):
    """A bronze flagpole with a long swallow-tailed pennant flying along +x*flip."""
    x, y, z = base
    limb((x, y, z), (x, y, z + h), 0.11, 0.08, 'braz_posag', seg=6)
    box((x, y, z + h + 0.18), (0.3, 0.3, 0.3), 'zloto', rot=(45, 'Z'))
    L, W = 3.6, 1.1

    def P(u, v):
        xx = u * L * flip
        zz = -v * W * (1 - 0.45 * u)
        if u > 0.75:
            zz += (1 - abs(v - 0.5) * 2) * (u - 0.75) * 4 * 0.0
        yy = math.sin(u * 4 + seed) * 0.22 * u
        return Vector((x + xx, y + yy, z + h - 0.15 + zz))

    sheet(P, 4, 1, 0.07, CLASS_MAT[cls])


def hang_lantern(wall, out, z, light=None):
    """Iron arm from a wall point `wall` (x, y, z_arm) out along `out`, a hexagonal lantern hanging at height z."""
    out = Vector(out).normalized()
    a = Vector(wall)
    tip = a + out * 1.5
    limb(a, tip, 0.09, 0.07, 'metal', seg=4, smooth=False)
    limb(a - Vector((0, 0, 0.9)), a + out * 0.9, 0.06, 0.06, 'metal', seg=4, smooth=False)  # brace
    limb(tip, Vector((tip.x, tip.y, z + 0.75)), 0.04, 0.04, 'metal', seg=3, smooth=False)
    cyl((tip.x, tip.y, z - 0.5), 0.36, 0.3, 0.12, 'metal', seg=6)
    cyl((tip.x, tip.y, z - 0.38), 0.3, 0.3, 0.72, 'okna', seg=6)
    cyl((tip.x, tip.y, z + 0.34), 0.42, 0.06, 0.45, 'metal', seg=6)
    box((tip.x, tip.y, z - 0.62), (0.14, 0.14, 0.14), 'metal')
    if light:
        LIGHTS.append(light)
    return tip


def bench(x, y, rot):
    """Stone bench with a wooden seat (2.2 long side faces local -Y)."""
    M = T(x, y, Z0) @ R(rot, 'Z')
    for s in (-1, 1):
        box((s * 1.6, 0, 0.45), (0.5, 1.2, 0.9), 'kamien', M)
    box((0, 0, 0.98), (4.0, 1.3, 0.18), 'drewno', M)
    box((0, 0.5, 1.7), (4.0, 0.16, 0.9), 'drewno', M)
    for s in (-1, 1):
        box((s * 1.6, 0.55, 1.4), (0.3, 0.3, 1.0), 'kamien', M)
    BLOCKERS.append((x, y, 1.6))


def hedge(x0, y0, x1, y1, h=1.3, w=1.1, seed=0):
    """Low clipped hedge along a straight line on a stone kerb."""
    L = math.hypot(x1 - x0, y1 - y0)
    yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
    M = T((x0 + x1) / 2, (y0 + y1) / 2, Z0) @ R(yaw, 'Z')
    box((0, 0, 0.2), (L + 0.3, w + 0.4, 0.4), 'kamien_ciemny', M)
    r = random.Random(seed)
    n = max(1, int(L / 2.6))
    for k in range(n):
        u = -L / 2 + L * (k + 0.5) / n
        hh = h * r.uniform(0.9, 1.08)
        box((u, 0, 0.4 + hh / 2), (L / n + 0.12, w * r.uniform(0.92, 1.05), hh), 'zywoplot', M)
    for k in range(int(L / 1.2)):
        BLOCKERS.append(((x0 + (x1 - x0) * (k + 0.5) / int(L / 1.2)), y0 + (y1 - y0) * (k + 0.5) / int(L / 1.2), 1.0))


# ------------------------------------------------------------------------------------------------ the parts

PLINTH_TOP = 5.34  # above the floor
PLAQUE_Z = 3.85


def plinth(px, py, rot, hall, idx):
    """Tall plinth (die 3 x 3.4), front -Y turned by `rot`; carved plaque spot on the front in a bronze frame,
    the hall emblem in bronze on the back. Returns the game's plinth entry."""
    M = T(px, py, Z0) @ R(rot, 'Z')
    box((0, 0, 0.2), (4.4, 4.4, 0.4), 'kamien_ciemny', M)
    box((0, 0, 0.7), (3.9, 3.9, 0.6), 'kamien', M)
    box((0, 0, 1.12), (3.45, 3.45, 0.24), 'kamien_jasny', M)
    box((0, 0, 2.94), (3.0, 3.0, 3.4), 'marmur_ciemny', M)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box((sx * 1.42, sy * 1.42, 2.94), (0.42, 0.42, 3.4), 'kamien_jasny', M)
    box((0, 0, 4.84), (3.7, 3.7, 0.4), 'kamien_jasny', M)
    box((0, 0, 5.19), (3.35, 3.35, 0.3), 'kamien', M)
    # bronze frame round the plaque spot (the game's 1.9 x 0.9 carved plaque sits inside, 0.05 off the face)
    qw, qh = 1.9, 0.9
    fy = -1.5 - 0.07
    box((0, fy, PLAQUE_Z + qh / 2 + 0.07), (qw + 0.28, 0.14, 0.14), 'braz_posag', M)
    box((0, fy, PLAQUE_Z - qh / 2 - 0.07), (qw + 0.28, 0.14, 0.14), 'braz_posag', M)
    for s in (-1, 1):
        box((s * (qw / 2 + 0.07), fy, PLAQUE_Z), (0.14, 0.14, qh), 'braz_posag', M)
    # laurel sprig under the cornice on the front, the hall emblem on the back
    box((0, -1.52, 4.45), (1.6, 0.1, 0.12), 'zloto', M)
    em = M @ T(0, 1.5, 3.4) @ R(180, 'Z')
    (emblem_arena if hall == 'arena' else emblem_tourney)(em, 0.7)
    plaque = M @ Vector((0, -1.55, PLAQUE_Z))
    BLOCKERS.append((px, py, 1.4))
    e = {'hall': hall, 'index': idx, 'p': [round(px, 2), round(py, 2), Z0], 'rot': round(rot, 1),
         'top': round(Z0 + PLINTH_TOP, 2), 'w': 3.0,
         'plaque': {'p': [round(plaque.x, 2), round(plaque.y, 2), round(plaque.z, 2)], 'w': qw, 'h': qh}}
    LAYOUT['plinths'].append(e)
    return e


FIELD_W, FIELD_H, FIELD_D = 12.0, 6.0, 1.24
FIELD_Z = 5.6  # the writing field's centre above the floor


def board_core(cx, cy, hall, depth=1.6, strip=None):
    """The writing field: dark stone slab (under the game's 12 x 6 part), bronze frame with gilt corner rosettes
    on both faces. Records the board."""
    zc = Z0 + FIELD_Z
    box((cx, cy, zc), (FIELD_W + 0.2, 1.0, FIELD_H + 0.2), 'tablica')
    hw, hh = FIELD_W / 2, FIELD_H / 2
    t = 0.38
    box((cx, cy, zc + hh + t / 2), (FIELD_W + 2 * t, depth, t), 'braz_posag')
    box((cx, cy, zc - hh - t / 2), (FIELD_W + 2 * t, depth, t), 'braz_posag')
    for s in (-1, 1):
        box((cx + s * (hw + t / 2), cy, zc), (t, depth, FIELD_H), 'braz_posag')
    for sx in (-1, 1):
        for sz in (-1, 1):
            box((cx + sx * (hw + t / 2), cy, zc + sz * (hh + t / 2)), (0.56, depth + 0.16, 0.56), 'zloto',
                rot=(45, 'Y'))
    # a gilt title strip above the field on both faces (`strip` = (face half-depth, z))
    if strip:
        for sy in (-1, 1):
            box((cx, cy + sy * (strip[0] + 0.04), strip[1]), (5.6, 0.08, 0.5), 'zloto')
    LAYOUT['boards'].append({'hall': hall, 'p': [round(cx, 2), round(cy, 2), round(zc, 2)], 'w': FIELD_W,
                             'h': FIELD_H, 'd': FIELD_D})


def board_aedicule(cx, cy, hall, classes, slim=False):
    """A: free-standing aedicula: stepped base, two banded piers, the field in its bronze frame, a dentilled lintel,
    a pediment with the hall emblem front and back under a slate roof, gilt acroteria, two class pennants, and two
    lanterns on iron arms at the front (lit; one point light) and two at the back (one light)."""
    z = Z0
    # A2 (slim): base 16 instead of 18.4, narrower piers hugging the frame, so the entrance between the two
    # aediculae is wider and the first plinths show from the street
    bw = 16.0 if slim else 18.4
    pw = 1.5 if slim else 2.9  # the piers' foot / cap width (x); the shaft is 0.6 narrower
    px = FIELD_W / 2 + 0.38 + (pw / 2 if slim else 1.15)
    hw2 = px + pw / 2  # the piers' outer half-width
    box((cx, cy, z + 0.2), (bw, 4.6, 0.4), 'kamien_ciemny')
    box((cx, cy, z + 0.65), (bw - 1.0, 3.8, 0.5), 'kamien')
    for s in (-1, 1):
        x = cx + s * px
        box((x, cy, z + 1.55), (pw, 3.1, 1.3), 'kamien')
        box((x, cy, z + 5.95), (pw - 0.6, 2.5, 7.5), 'kamien_jasny')
        for zz in (2.6, 9.0):
            box((x, cy, z + zz), (pw - 0.48, 2.62, 0.3), 'braz_posag')
        box((x, cy, z + 5.8), (0.5 if slim else 1.3, 2.62, 4.6), 'kamien')  # darker panel in the lighter pier
        box((x, cy, z + 10.05), (pw, 3.1, 0.7), 'kamien')
    box((cx, cy, z + 1.55), (FIELD_W + 0.8, 1.7, 1.3), 'kamien')  # apron under the field
    box((cx, cy, z + 2.12), (FIELD_W + 0.8, 1.8, 0.16), 'braz_posag')
    board_core(cx, cy, hall, strip=(1.1, z + 9.6))
    # lintel and dentils
    box((cx, cy, z + 9.73), (2 * hw2 + (0.4 if slim else -0.6), 2.2, 1.5), 'kamien_jasny')
    dh = (hw2 - 1.0) if slim else 8.0  # dentil run half-length
    nd = 11 if slim else 12
    for sy in (-1, 1):
        for k in range(nd):
            u = -dh + 2 * dh * (k + 0.5) / nd
            box((cx + u, cy + sy * 1.25, z + 10.2), (0.55, 0.3, 0.4), 'kamien')
    ew = hw2 + 0.35 if slim else 9.3  # cornice half-width
    box((cx, cy, z + 10.65), (2 * ew, 3.6, 0.5), 'kamien_jasny')  # cornice
    # pediment (tympanum) and the slate roof with raking cornices
    zt = z + 10.9
    pe = ew - 0.4  # pediment half-width (8.9 in A)
    ph = 2.9 * pe / 8.9 if slim else 2.9
    prism([(-pe, zt), (pe, zt), (0, zt + ph)], 3.0, 'kamien', T(cx, cy, 0))
    slope = math.degrees(math.atan2(ph, pe))
    L = math.hypot(pe, ph) + 0.9
    for s in (-1, 1):
        mx = cx + s * pe / 2
        mz = zt + ph / 2 + 0.32
        dd = (0.06 if s > 0 else 0.0) if A3 else 0.0  # A3: the two halves' faces no longer coplanar at the ridge
        box((mx, cy, mz), (L, 4.6 - dd, 0.34), 'dach', rot=(s * slope, 'Y'))
        box((mx, cy, mz - 0.28), (L, 3.5 - dd, 0.28), 'kamien_jasny', rot=(s * slope, 'Y'))
        for f in (0.25, 0.5, 0.75):  # shingle courses parallel to the ridge
            box((cx + s * pe * f, cy, zt + ph * (1 - f) + 0.52), (0.16, 4.5, 0.1), 'dach_listwy',
                rot=(s * slope, 'Y'))
    box((cx, cy, zt + ph + 0.52), (0.42, 4.8, 0.32), 'braz_posag')  # ridge cap
    for sy in (-1, 1):
        em = T(cx, cy + sy * 1.5, zt + 1.15) @ R(0 if sy < 0 else 180, 'Z')
        (emblem_arena if hall == 'arena' else emblem_tourney)(em, 0.95)
    # acroteria
    box((cx, cy, zt + ph + 1.0), (0.5, 0.5, 0.9), 'zloto', rot=(45, 'Z'))
    for s in (-1, 1):
        box((cx + s * (pe + 0.3), cy, zt + 0.45), (0.6, 0.6, 0.9), 'zloto')
    # class pennants on the corner acroteria
    for s, cls in zip((-1, 1), classes):
        pennant((cx + s * (pe + 0.3), cy, zt + 0.9), 4.2, cls, flip=1 if A3 else s, seed=0.6 if A3 else s)
    # lanterns: on iron arms out of the piers, two at the front and two at the back
    for sy in (-1, 1):
        if A3:
            # one lantern per face, on the OUTER pier's outer side (x ~ +-23.8): the inner piers' arms hid the
            # heads of statues arena 1 / tourney 1 from the arrive point
            o = 1 if cx > 0 else -1
            hang_lantern((cx + o * hw2, cy + sy * 0.85, z + 9.3), (o, 0, 0), z + 8.0)
        else:
            for s in (-1, 1):
                hang_lantern((cx + s * px, cy + sy * 1.25, z + 9.3), (0, sy, 0), z + 8.0)
        LIGHTS.append((round(cx, 2), round(cy + sy * 3.2, 2), round(z + 8.4, 2), 16, 1.3, 'board'))
    BLOCKERS.append((cx, cy, 2.6))
    for s in (-1, 1):
        for k in range(4 if not slim else 3):
            BLOCKERS.append((cx + s * (2.3 + k * 2.2), cy, 2.6))


def champions_fire(cx, cy, dais=(4.8, 4.0, 3.2)):
    """The Champions' Fire: a bronze bowl with a gilt rim on a stone drum and a three-step dais."""
    z = Z0
    for k, (r, m) in enumerate(zip(dais, ('kamien_ciemny', 'kamien', 'kamien_jasny'))):
        cyl((cx, cy, z + 0.4 * k), r, r, 0.4, m, seg=28)
    z += 1.2
    cyl((cx, cy, z), 1.75, 1.55, 0.35, 'kamien', seg=8)
    cyl((cx, cy, z + 0.35), 1.45, 1.3, 1.5, 'kamien_jasny', seg=8)
    cyl((cx, cy, z + 0.95), 1.43, 1.43, 0.22, 'braz_posag', seg=8)
    cyl((cx, cy, z + 1.85), 1.65, 1.65, 0.3, 'kamien', seg=8)
    z += 2.15
    cyl((cx, cy, z), 0.95, 0.55, 0.5, 'braz_posag', seg=12)
    cyl((cx, cy, z + 0.5), 0.5, 0.45, 0.8, 'braz_posag', seg=12)
    kit.ball((cx, cy, z + 1.35), 0.62, 'zloto', sc=(1, 1, 0.6), u=10, v=5)
    cyl((cx, cy, z + 1.55), 0.55, 1.1, 0.4, 'braz_posag', seg=14)
    cyl((cx, cy, z + 1.95), 1.1, 2.7, 1.35, 'braz_posag', seg=18, smooth=True)
    cyl((cx, cy, z + 3.3), 2.95, 2.95, 0.28, 'zloto', seg=18)
    if A2:  # a dark coal bed and a dark-red ember ring on the rim instead of the glowing disc
        cyl((cx, cy, z + 3.2), 2.55, 2.55, 0.3, 'kamien_sadza', seg=14)
        ring(cx, cy, 1.95, 2.6, 0, 360, z + 3.5, z + 3.68, 'zar_ciemny', seg=18)
    else:
        cyl((cx, cy, z + 3.2), 2.55, 2.55, 0.3, 'zar', seg=14)
    for k in range(4):  # bronze straps from the stem to the rim, gilt bosses
        a = math.radians(45 + 90 * k)
        c, s = math.cos(a), math.sin(a)
        limb((cx + c * 0.6, cy + s * 0.6, z + 0.6), (cx + c * 2.85, cy + s * 2.85, z + 3.3), 0.13, 0.11, 'braz_posag',
             seg=4, smooth=False)
        kit.ball((cx + c * 2.2, cy + s * 2.2, z + 2.7), 0.28, 'zloto', u=6, v=4)
    r = random.Random(7)
    zf = z + 3.35
    if A2:
        # three nested twisted cones (a flame read from 30-40 studs): orange outside, Neon only in the smallest
        twisted_cone((cx, cy, zf), 1.75, 3.8, 'ogien_zew', twist=150, seed=1)
        twisted_cone((cx + 0.15, cy - 0.1, zf + 0.05), 1.2, 3.0, 'ogien_sr', twist=-170, seed=2)
        twisted_cone((cx, cy - 0.05, zf + 0.1), 0.72, 2.2, 'ogien_jasny', twist=200, seed=3)
        LIGHTS.append((round(cx, 2), round(cy, 2), round(zf + 3.0, 2), 40, 3.0, 'fire'))
        BLOCKERS.append((cx, cy, dais[0] + 0.3))
        return zf
    flame_drop((cx, cy, zf), 1.5, 4.2, 'ogien', lean=(0.25, 0.1), u=9, v=6)
    flame_drop((cx, cy, zf + 0.6), 0.75, 2.4, 'ogien_jasny', lean=(0.1, 0.0), u=7, v=5)
    for k in range(5):
        a = 2 * math.pi * k / 5 + r.uniform(-0.3, 0.3)
        d = r.uniform(1.3, 1.8)
        flame_drop((cx + math.cos(a) * d, cy + math.sin(a) * d, zf - 0.05), r.uniform(0.5, 0.7), r.uniform(1.6, 2.6),
                   'ogien', lean=(math.cos(a) * 0.35, math.sin(a) * 0.35), u=6, v=4)
    LIGHTS.append((round(cx, 2), round(cy, 2), round(zf + 3.0, 2), 40, 3.0, 'fire'))
    BLOCKERS.append((cx, cy, dais[0] + 0.3))
    return zf


def twisted_cone(c, r, h, mat, twist=150.0, seg=5, rings=4, seed=0):
    """A star-section cone (seg tongues) twisting by `twist` degrees from base to tip, the tip pulled a little off
    the axis: one flame tongue cluster. Closed (base cap + tip)."""
    rr = random.Random(seed)
    lean = (rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25))
    rows = []
    for i in range(rings):
        t = i / rings
        rad = r * (1 - t) ** 0.85
        a0 = twist * t
        row = []
        for k in range(seg * 2):
            a = math.radians(a0 + 180.0 * k / seg)
            rk = rad * (1.0 if k % 2 == 0 else 0.55)
            row.append(bm().verts.new((c[0] + math.cos(a) * rk + lean[0] * t * t, c[1] + math.sin(a) * rk +
                                       lean[1] * t * t, c[2] + h * t)))
        rows.append(row)
    tip = bm().verts.new((c[0] + lean[0], c[1] + lean[1], c[2] + h))
    n = seg * 2
    bm().faces.new(list(reversed(rows[0])))
    for a, b in zip(rows[:-1], rows[1:]):
        for k in range(n):
            j = (k + 1) % n
            bm().faces.new((a[k], a[j], b[j], b[k]))
    for k in range(n):
        bm().faces.new((rows[-1][k], rows[-1][(k + 1) % n], tip))
    return kit._paint([v for row in rows for v in row] + [tip], mat)


def slab_grid(region, tones, size=2.9, gap=0.16, seed=1, z=Z0, th=0.12):
    """Running-bond slabs; `region(x, y)` True where a slab may go (tested on its four corners)."""
    r = random.Random(seed)
    pitch = size + gap
    row = 0
    y = -24.0
    while y < 24.0:
        x = -30.0 + (pitch / 2 if row % 2 else 0)
        while x < 30.0:
            cs = [(x + dx, y + dy) for dx in (-size / 2, size / 2) for dy in (-size / 2, size / 2)]
            ok = all(region(a, b) for a, b in cs) and not any(
                math.hypot(x - bx, y - by) < br + size * 0.5 for bx, by, br in BLOCKERS)
            if ok:
                q = r.random()
                m = tones[0] if q < 0.55 else (tones[1] if q < 0.85 else tones[2])
                box((x, y, z + th / 2 + r.uniform(-0.02, 0.02)), (size, size, th), m)
            x += pitch
        y += pitch
        row += 1


def slab_rings(cx, cy, r0, r1, width=1.7, seg_len=2.6, gap=0.14, seed=2, tones=('plyty', 'plyty_jasne')):
    r = random.Random(seed)
    k = 0
    rr = r0
    while rr + width <= r1 + 1e-6:
        rm = rr + width / 2
        n = max(8, int(2 * math.pi * rm / seg_len))
        off = r.uniform(0, 360 / n)
        for i in range(n):
            a0 = off + 360 * i / n + math.degrees(gap / 2 / rm)
            a1 = off + 360 * (i + 1) / n - math.degrees(gap / 2 / rm)
            m = tones[(k + (1 if r.random() < 0.15 else 0)) % 2]
            ring(cx, cy, rr + gap / 2, rr + width - gap / 2, a0, a1, Z0, Z0 + 0.12 + r.uniform(-0.02, 0.02), m, seg=2)
        rr += width
        k += 1


def floor_lines(cx, cy, r0, r1, n=8):
    """Bronze lines radiating from the Fire, a bronze ring at their ends."""
    for k in range(n):
        a = 360 * k / n + 22.5
        p = polar((cx, cy), (r0 + r1) / 2, a, Z0 + 0.16)
        box(p, (r1 - r0, 0.32, 0.1), 'braz_posag', rot=(a, 'Z'))
    ring(cx, cy, r1, r1 + 0.4, 0, 360, Z0, Z0 + 0.17, 'braz_posag', seg=48)


def platform(pts, steps_edges):
    """The square's raised floor (0.8 over the street) and its two steps along the given edges
    ((x0, y0, x1, y1, outward normal (nx, ny)))."""
    prism_up(pts, 0.0, Z0, 'kamien_ciemny')
    for e, (x0, y0, x1, y1, (nx, ny)) in enumerate(steps_edges):  # two 0.27 risers
        L = math.hypot(x1 - x0, y1 - y0)
        yaw = math.degrees(math.atan2(y1 - y0, x1 - x0))
        cxm, cym = (x0 + x1) / 2, (y0 + y1) / 2
        if A3 and e > 0:
            # the side runs: start where the front run's same riser ends, so no two treads overlap at the corners
            # (A2's coincident treads rendered as black squares); the far end keeps A2's overhang
            ux, uy = (x1 - x0) / L, (y1 - y0) / L
            for k, (zc, hz, m) in enumerate(((0.265, 0.53, 'kamien'), (0.135, 0.27, 'kamien_jasny'))):
                o = 0.4 + 0.8 * k
                a0 = -0.8 * k if uy > 0 else -0.8 * (k + 1)
                a1 = L + (0.8 * (k + 1) if uy > 0 else 0.8 * k)
                mid = (a0 + a1) / 2
                box((x0 + ux * mid + nx * o, y0 + uy * mid + ny * o, zc), (a1 - a0, 0.8, hz), m, rot=(yaw, 'Z'))
            continue
        box((cxm + nx * 0.4, cym + ny * 0.4, 0.265), (L + 1.6, 0.8, 0.53), 'kamien', rot=(yaw, 'Z'))
        box((cxm + nx * 1.2, cym + ny * 1.2, 0.135), (L + 3.2, 0.8, 0.27), 'kamien_jasny', rot=(yaw, 'Z'))


# ------------------------------------------------------------------------------------------------ A: exedra

CA = (0.0, -2.5)  # the exedra's centre (and the Fire's)
R_PL = 17.5  # the plinths' ring
R_COL = 22.5  # the columns
R_WALL = (24.3, 25.2)  # the back wall
A_PL_W = (200.0, 170.5, 141.0, 111.5)  # arena 1..4, from the entrance back
A_PL_E = (-20.0, 9.5, 39.0, 68.5)  # tournament 1..4
COL_A0, COL_A1 = -12.0, 192.0
ORDER = {'arena': ('Warrior', 'Hunter', 'Mage', 'Cleric'), 'tourney': ('Cleric', 'Mage', 'Hunter', 'Warrior')}


BOARD_A2 = (15.8, -17.6)  # A2: the aediculae's centres (base 16 x 4.6: inner edges at x = +-7.8)


WALL_CLASSES = ('Warrior', 'Hunter', 'Mage', 'Cleric')


def back_panel(cx, cy, r1, a, k):
    """A3: one bay of the back wall's street face. Even bays: a 0.4-deep niche (a stone surround standing 0.4 off the
    wall, a sill and a keystone) holding a 3 x 4 bronze plaque with a class shield in the class colour and its gilt
    sign; odd bays: a lighter panel with horizontal rustication every 2 studs."""
    if k % 2:
        z = 2.2
        while z < 9.8:
            z1 = min(z + 1.82, 9.9)
            ring(cx, cy, r1, r1 + 0.14, a - 8.4, a + 8.4, z, z1, 'kamien_boniowany', seg=1)
            z += 2.0
        return
    ar = math.radians(a)
    nrm = Vector((math.cos(ar), math.sin(ar), 0))
    t = Vector((math.sin(ar), -math.cos(ar), 0))  # local x: left to right for a viewer outside the wall
    o = Vector((cx, cy, 0)) + nrm * r1
    M = frame(o, t, nrm)  # local y: out of the wall
    zc, w, h, d = 6.0, 3.6, 4.6, 0.4
    box((0, d / 2, zc + h / 2 + 0.35), (w + 1.4, d, 0.7), 'kamien_jasny', M)  # lintel
    box((0, d / 2 + 0.05, zc + h / 2 + 0.55), (0.6, d + 0.1, 0.9), 'kamien', M)  # keystone
    box((0, d / 2 + 0.05, zc - h / 2 - 0.25), (w + 1.8, d + 0.1, 0.5), 'kamien_jasny', M)  # sill
    for s in (-1, 1):
        box((s * (w / 2 + 0.35), d / 2, zc), (0.7, d, h), 'kamien_jasny', M)  # jambs
    box((0, 0.06, zc), (w + 0.1, 0.12, h + 0.1), 'kamien_sadza', M)  # the niche's shadowed back
    box((0, 0.2, zc), (3.0, 0.16, 4.0), 'braz_posag', M)  # the bronze plaque
    cls = WALL_CLASSES[k // 2]
    # the shield relief in the class colour, a gilt rim and the class sign
    sh = [(-1.0, 1.25), (1.0, 1.25), (1.0, 0.0), (0.55, -0.85), (0.0, -1.25), (-0.55, -0.85), (-1.0, 0.0)]
    prism(sh, 0.14, CLASS_MAT[cls], M @ T(0, 0.35, zc + 0.15) @ R(180, 'Z'))
    box((0, 0.36, zc + 0.15 + 1.31), (2.2, 0.16, 0.14), 'zloto', M)
    class_sign(M @ T(0, 0.45, zc + 0.25) @ R(180, 'Z'), cls, 0.55)
    box((0, 0.3, zc - 1.6), (2.2, 0.08, 0.3), 'zloto', M)  # the name strip


def outer_wall(cx, cy, zs, zr1):
    """A2: the back wall's street face: a 1.2 plinth of darker stone with a moss line, pilasters on every second
    column's axis (24 deg) with bases and capitals, and a bronze band at z ~ 11 running between them."""
    r1 = R_WALL[1]
    a0, a1 = COL_A0 - 2, COL_A1 + 2
    ring(cx, cy, r1, r1 + 0.5, a0, a1, 0.0, 1.2, 'kamien_ciemny', seg=26)
    ring(cx, cy, r1 + 0.5, r1 + 0.62, a0, a1, 1.08, 1.2, 'kamien', seg=26)  # the plinth's top moulding
    ring(cx, cy, r1 + 0.5, r1 + 0.58, a0, a1, 0.0, 0.35, 'mech', seg=18)  # moss along the foot
    ring(cx, cy, r1, r1 + 0.16, a0, a1, 10.8, 11.25, 'braz_posag', seg=26)
    ring(cx, cy, r1, r1 + 0.1, a0, a1, zr1 - 1.5, zr1 - 1.1, 'kamien_sadza', seg=18)  # soot / wet streak under the cornice
    for k in range(8):  # a slightly raised darker panel in every bay between the pilasters
        a = COL_A0 + 24.0 * k + 12.0
        if A3:
            back_panel(cx, cy, r1, a, k)
            continue
        ring(cx, cy, r1, r1 + 0.12, a - 8.6, a + 8.6, 2.2, 9.9, 'kamien_ciemny', seg=2)
    for k in range(9):
        a = COL_A0 + 24.0 * k
        da = math.degrees(1.25 / r1)
        ring(cx, cy, r1, r1 + 0.55, a - da, a + da, 1.2, zr1 - 0.6, 'kamien_jasny', seg=1)
        ring(cx, cy, r1, r1 + 0.75, a - da * 1.3, a + da * 1.3, 1.2, 1.9, 'kamien', seg=1)  # base
        ring(cx, cy, r1, r1 + 0.8, a - da * 1.35, a + da * 1.35, zr1 - 0.6, zr1 + 0.3, 'kamien', seg=1)  # capital


def build_a():
    cx, cy = CA
    rp = R_WALL[1]
    pts = [(-rp, -20.4), (rp, -20.4), (rp, cy)]
    for k in range(1, 24):
        pts.append(polar(CA, rp, 180 * k / 24)[:2])
    pts.append((-rp, cy))
    platform(pts, [(-rp, -20.4, rp, -20.4, (0, -1)), (rp, -20.4, rp, cy, (1, 0)), (-rp, cy, -rp, -20.4, (-1, 0))])
    # the steps' corners: blocks under the side steps' ends are covered by the front ones (same tread heights)

    # stylobate, columns, entablature, lean-to roof, back wall, end piers
    zs = Z0 + 0.8
    ring(cx, cy, R_COL - 1.2, rp, COL_A0 - 3, COL_A1 + 3, Z0, Z0 + 0.4, 'kamien', seg=34)
    ring(cx, cy, R_COL - 0.8, rp, COL_A0 - 3, COL_A1 + 3, Z0 + 0.4, zs, 'kamien_jasny', seg=34, bottom=not A3)
    hcol = 8.2
    n = 17
    for k in range(n + 1):
        a = COL_A0 + (COL_A1 - COL_A0) * k / n
        x, y, _ = polar(CA, R_COL, a)
        column(x, y, zs, hcol)
    ze = zs + hcol
    ring(cx, cy, R_COL - 0.85, R_COL + 0.85, COL_A0 - 1.5, COL_A1 + 1.5, ze, ze + 0.8, 'kamien_jasny', seg=34)
    ring(cx, cy, R_COL - 0.75, R_COL + 0.75, COL_A0 - 1.5, COL_A1 + 1.5, ze + 0.8, ze + 1.6, 'kamien', seg=34,
         bottom=not A3)
    ring(cx, cy, R_COL - 1.15, R_COL + 1.0, COL_A0 - 2, COL_A1 + 2, ze + 1.6, ze + 2.0, 'kamien_jasny', seg=34)
    zr0, zr1 = ze + 2.0, ze + 3.4
    ring(cx, cy, R_COL - 1.4, rp + 0.4, COL_A0 - 2.5, COL_A1 + 2.5, zr0 - 0.05, zr0 + 0.3, 'dach', seg=34,
         zb1=zr1 - 0.05, zt1=zr1 + 0.3)
    for k in range(1, 3):  # shingle courses on the slope
        f = k / 3
        rr = R_COL - 1.4 + (rp + 0.4 - R_COL + 1.4) * f
        zz = zr0 + (zr1 - zr0) * f + 0.3
        ring(cx, cy, rr - 0.08, rr + 0.08, COL_A0 - 2.5, COL_A1 + 2.5, zz, zz + 0.1, 'dach_listwy', seg=22)
    ring(cx, cy, R_WALL[0], R_WALL[1], COL_A0 - 2, COL_A1 + 2, zs, zr1 + 0.3, 'kamien', seg=34, bottom=not A3)
    ring(cx, cy, R_WALL[0] - 0.2, R_WALL[1] + 0.2, COL_A0 - 2.5, COL_A1 + 2.5, zr1 + 0.3, zr1 + 0.8, 'kamien_jasny',
         seg=34)
    ring(cx, cy, R_WALL[0] - 0.9, R_WALL[0], COL_A0, COL_A1, zs, zs + 0.85, 'kamien_jasny', seg=26,
         bottom=not A3)  # stone bench
    if A2:
        outer_wall(cx, cy, zs, zr1)
    else:
        ring(cx, cy, R_WALL[1], R_WALL[1] + 0.15, COL_A0 - 2, COL_A1 + 2, 0.0, 1.2, 'mech', seg=34)  # moss at the foot
    for k in range(n):  # pilasters on the wall's inner face opposite the bays' middles, darker bases
        a = COL_A0 + (COL_A1 - COL_A0) * (k + 0.5) / n
        ring(cx, cy, R_WALL[0] - 0.3, R_WALL[0], a - 1.3, a + 1.3, zs + 0.85, zr1, 'kamien_jasny', seg=1)
    for a in (COL_A0 - 4.5, COL_A1 + 4.5):  # end piers
        x, y, _ = polar(CA, (R_COL + rp) / 2 - 0.3, a)
        box((x, y, zs + (zr1 + 0.8 - zs) / 2), (rp - R_COL + 2.6, 2.6, zr1 + 0.8 - zs), 'kamien', rot=(a, 'Z'))
        box((x, y, zr1 + 1.0), (rp - R_COL + 3.0, 3.0, 0.4), 'kamien_jasny', rot=(a, 'Z'))
        xo, yo, _ = polar(CA, R_COL - 1.2, a)
        box((xo, yo, zr1 + 1.75), (0.7, 0.7, 1.1), 'zloto', rot=(a + 45, 'Z'))
    # the central attic with the trophy and the four class pennants
    ay = cy + R_COL + 0.3
    box((0, ay + 0.2, zr0 + 2.6), (13.0, 3.6, 5.2), 'kamien')
    box((0, ay + 0.2, zr0 + 0.3), (13.6, 4.2, 0.6), 'kamien_jasny')
    box((0, ay + 0.2, zr0 + 5.4), (13.8, 4.2, 0.5), 'kamien_jasny')
    if A2:
        # B's crown instead of the trophy: a gilt wreath round crossed swords on a pedestal, two-faced, so the back
        # wall gets a mark on the skyline from the street behind; bronze title plates on both faces of the attic
        for sy in (-1, 1):
            yy = ay + 0.2 + sy * 1.82
            box((0, yy, zr0 + 2.6), (8.0, 0.1, 3.0), 'braz_posag')
            box((0, yy + sy * 0.05, zr0 + 2.6), (7.4, 0.1, 2.4), 'kamien_ciemny')
            for s in (-1, 1):
                box((s * 5.6, yy, zr0 + 2.6), (0.9, 0.3, 4.2), 'kamien_jasny')
        box((0, ay + 0.2, zr0 + 6.15), (4.4, 2.6, 1.0), 'kamien_jasny')
        tm = T(0, ay + 0.2, zr0 + 8.8)
        disc_y((0, 0.15, 0), 0.6, 0.3, 'braz_posag', seg=8, M=tm)
        if A3:  # one thick two-faced wreath (A2's two coincident copies rendered black)
            wreath(tm @ T(0, 0.15, 0), 1.9, n=6, th=0.36)
        else:
            wreath(tm @ T(0, 0.15, 0), 1.9, n=6)
            wreath(tm @ T(0, 0.15, 0) @ R(180, 'Z'), 1.9, n=6)
        swords(tm, 1.5)
        pxs = (-5.8, -4.0, 4.0, 5.8)
    else:
        box((0, ay - 1.62, zr0 + 2.6), (8.0, 0.1, 3.4), 'kamien_ciemny')
        emblem_arena(T(0, ay - 1.7, zr0 + 2.75), 1.55)
        for s in (-1, 1):
            box((s * 5.6, ay - 1.65, zr0 + 2.6), (0.9, 0.3, 4.2), 'kamien_jasny')
        pxs = (-5.4, -1.8, 1.8, 5.4)
    for k, cls in enumerate(('Warrior', 'Hunter', 'Mage', 'Cleric')):
        if A3:  # all pennants fly to +X (one wind): two pairs, front pole taller, back one lower, on both ends
            px = (-6.3, -6.3, 3.6, 3.6)[k]
            py = ay + 0.2 + (-1.3, 1.3, -1.3, 1.3)[k]
            pennant((px, py, zr0 + 5.65), (4.8, 3.5, 4.8, 3.5)[k], cls, flip=1, seed=0.6)
            continue
        pennant((pxs[k], ay + 0.2, zr0 + 5.65), 4.6, cls, flip=-1 if k < 2 else 1, seed=k)
    # the plinths, each with a banner in a class colour hung from the architrave behind it
    for hall, angs in (('arena', A_PL_W), ('tourney', A_PL_E)):
        for i, a in enumerate(angs):
            x, y, _ = polar(CA, R_PL, a)
            plinth(x, y, a - 90.0, hall, i + 1)
            cls = ORDER[hall][i]
            if COL_A0 + 3 <= a <= COL_A1 - 3:
                top = Vector(polar(CA, R_COL - 0.95, a, ze + 0.2))
                t = Vector((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
                nrm = -Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
                class_banner(top, t, nrm, 2.5, 5.0, cls, seed=a)
            else:
                # the outermost plinths stand before the colonnade's ends: their banners hang on poles
                b = Vector(polar(CA, R_PL + 2.6, a, Z0))
                limb(b, b + Vector((0, 0, 9.0)), 0.12, 0.1, 'braz_posag', seg=6)
                box(b + Vector((0, 0, 9.2)), (0.3, 0.3, 0.3), 'zloto', rot=(45, 'Z'))
                t = Vector((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
                nrm = -Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
                limb(b + Vector((0, 0, 8.4)) - t * 1.5, b + Vector((0, 0, 8.4)) + t * 1.5, 0.08, 0.08, 'braz_posag',
                     seg=6)
                class_banner(b + Vector((0, 0, 8.4)) + nrm * 0.0, t, nrm, 2.5, 5.0, cls, seed=a)
                BLOCKERS.append((b.x, b.y, 0.6))
    # the Fire and its floor
    champions_fire(cx, cy)
    floor_lines(cx, cy, 5.0, 13.4)
    slab_rings(cx, cy, 4.9, 13.4)
    # the two boards flanking the forecourt (arena west, tournament east)
    bx, by = (BOARD_A2 if A2 else (14.6, -16.4))
    board_aedicule(-bx, by, 'arena', ('Warrior', 'Hunter'), slim=A2)
    board_aedicule(bx, by, 'tourney', ('Mage', 'Cleric'), slim=A2)
    # benches facing the Fire, hedges along the forecourt's sides
    for a in (160.0, 20.0, 236.0, 304.0):
        x, y, _ = polar(CA, 10.6, a)
        bench(x, y, a - 90)
    for s in (-1, 1):
        hedge(s * 19.4, -12.3, s * 24.6, -12.3, seed=2 + s)  # between the colonnade's ends and the boards
        x = s * 3.9  # stone planters with clipped shrubs at the entrance
        cyl((x, -19.2, Z0), 1.1, 1.25, 0.9, 'kamien', seg=10)
        cyl((x, -19.2, Z0 + 0.9), 1.3, 1.3, 0.18, 'kamien_jasny', seg=10)
        if A3:  # a clipped six-sided cone instead of the cartoony ball
            cyl((x, -19.2, Z0 + 1.08), 0.95, 0.12, 2.6, 'zywoplot', seg=6)
        else:
            kit.ball((x, -19.2, Z0 + 1.9), 1.05, 'zywoplot', u=8, v=5)
        BLOCKERS.append((x, -19.2, 0.4))

    def region(x, y):
        d = math.hypot(x - cx, y - cy)
        if y < -20.3 or abs(x) > rp - 0.1:
            return False
        if y > cy and d > rp - 0.1:
            return False
        if d < 13.9:
            return False
        a = math.degrees(math.atan2(y - cy, x - cx))
        if d > R_COL - 1.3 and (y > cy or abs(a) < 15 or abs(a) > 165):
            return False
        return True

    slab_grid(region, ('plyty', 'plyty_jasne', 'kamien'), size=3.3 if A2 else 2.9)
    LAYOUT['npc'] = {'p': [0.0, -9.6, Z0], 'face': [0.0, -1.0], 'note': 'herald before the Fire, facing the entrance'}
    LAYOUT['sign'] = [0.0, -21.6, 0.0]
    LAYOUT['arrive'] = [0.0, -23.5, 0.0]


# ------------------------------------------------------------------------------------------------ B: triumph

AY0, AY1 = 13.0, 17.0  # the arch's front and back faces
B_PL_Y = (-18.2, -10.4, -2.6, 5.2)
B_PL_X = 10.0
FIRE_B = (0.0, 4.0)


def arched_wall(x0, x1, zs, zt, y0, y1, mat, seg=10):
    """The wall over a round arch (opening x0..x1, springing at zs) up to zt: wedge pieces from the arch's curve to
    the rectangle (exact corners)."""
    r = (x1 - x0) / 2
    xc = (x0 + x1) / 2
    hw, hh = r, zt - zs
    ac = math.degrees(math.atan2(hh, hw))
    angs = sorted(set([180.0 * k / seg for k in range(seg + 1)] + [ac, 180 - ac]))

    def rect(a):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        t = min(hw / abs(c) if abs(c) > 1e-9 else 1e9, hh / abs(s) if abs(s) > 1e-9 else 1e9)
        return (xc + c * t, zs + s * t)

    for a0, a1 in zip(angs[:-1], angs[1:]):
        p0 = (xc + math.cos(math.radians(a0)) * r, zs + math.sin(math.radians(a0)) * r)
        p1 = (xc + math.cos(math.radians(a1)) * r, zs + math.sin(math.radians(a1)) * r)
        q0, q1 = rect(a0), rect(a1)
        prism([p0, p1, q1, q0], y1 - y0, mat, T(0, y0, 0), y0=0.0)


def build_b():
    W = 30.0
    platform([(-W, -20.4), (W, -20.4), (W, 20.4), (-W, 20.4)],
             [(-W, -20.4, W, -20.4, (0, -1)), (W, -20.4, W, 20.4, (1, 0)), (-W, 20.4, -W, -20.4, (-1, 0)),
              (W, 20.4, -W, 20.4, (0, 1))])
    yc = (AY0 + AY1) / 2
    dep = AY1 - AY0
    # ---- central gate: piers, arched wall, giant columns, entablature, attic
    gw, zsp = 5.0, Z0 + 8.6
    zt = Z0 + 17.2
    for s in (-1, 1):
        box((s * 6.8, yc, (Z0 + zt) / 2), (3.6, dep, zt - Z0), 'kamien')
        box((s * 6.8, yc, Z0 + 0.6), (4.0, dep + 0.4, 1.2), 'kamien_ciemny')
        box((s * 5.25, yc, zsp - 0.25), (0.6, dep + 0.3, 0.5), 'kamien_jasny')  # impost
        for sy, yy in ((-1, AY0 - 0.75), (1, AY1 + 0.75)):
            box((s * 6.8, yy, Z0 + 1.0), (2.1, 1.5, 2.0), 'kamien')  # column pedestal
            column(s * 6.8, yy, Z0 + 2.0, zt - Z0 - 2.0, r=0.72, mat='kamien_jasny', seg=12)
    arched_wall(-gw, gw, zsp, zt, AY0, AY1, 'kamien', seg=12)
    for y0, nv in ((AY0, (0, -1, 0)), (AY1, (0, 1, 0))):
        M = frame((0, y0, Z0), (1, 0, 0), nv)
        voussoir_arch(M, 2 * gw, zsp - Z0, ring=1.1, n=11, depth=0.35)
    box((0, yc, zt + 0.45), (19.4, dep + 3.9, 0.9), 'kamien_jasny')  # entablature over the columns
    box((0, yc, zt + 1.15), (18.6, dep + 2.8, 0.5), 'kamien')
    box((0, yc, zt + 3.4), (17.6, dep + 0.8, 4.0), 'kamien')  # attic
    box((0, yc, zt + 5.6), (18.4, dep + 1.6, 0.5), 'kamien_jasny')
    for sy, yy in ((-1, AY0 - 0.42), (1, AY1 + 0.42)):
        box((0, yy, zt + 3.4), (9.0, 0.1, 2.6), 'braz_posag')  # blank bronze title plate
        box((0, yy + sy * 0.05, zt + 3.4), (8.4, 0.1, 2.0), 'kamien_ciemny')
        for s in (-1, 1):
            box((s * 6.6, yy, zt + 3.4), (1.2, 0.3, 3.6), 'kamien_jasny')
    # the champions' trophy on top: a wreath with crossed swords on a pedestal, gilt
    box((0, yc, zt + 6.35), (4.4, 2.6, 1.0), 'kamien_jasny')
    tm = T(0, yc, zt + 9.0)
    disc_y((0, 0.15, 0), 0.6, 0.3, 'braz_posag', seg=8, M=tm)
    wreath(tm @ T(0, 0.15, 0), 1.9)
    wreath(tm @ T(0, 0.15, 0) @ R(180, 'Z'), 1.9)
    swords(tm @ T(0, 0.0, 0), 1.5)
    for s in (-1, 1):  # bronze urns on the attic's corners
        cyl((s * 8.0, yc, zt + 5.85), 0.6, 0.9, 0.9, 'braz_posag', seg=10)
        cyl((s * 8.0, yc, zt + 6.75), 0.9, 0.5, 0.6, 'braz_posag', seg=10)
        box((s * 8.0, yc, zt + 7.5), (0.3, 0.3, 0.9), 'zloto')
    # lantern under the gate's crown
    limb((0, yc, zsp + gw - 0.1), (0, yc, zsp + gw - 1.9), 0.05, 0.05, 'metal', seg=3)
    cyl((0, yc, zsp + gw - 3.2), 0.5, 0.45, 0.16, 'metal', seg=6)
    cyl((0, yc, zsp + gw - 3.04), 0.44, 0.44, 0.95, 'okna', seg=6)
    cyl((0, yc, zsp + gw - 2.1), 0.6, 0.08, 0.6, 'metal', seg=6)
    LIGHTS.append((0.0, yc, round(zsp + gw - 2.6, 2), 18, 1.4, 'gate'))
    # ---- wings with the boards
    ww0, ww1 = 8.6, 26.4
    bx = (ww0 + ww1) / 2 + 0.0
    zw = Z0 + 12.6
    wd = 3.0
    for s, hall, classes in ((-1, 'arena', ('Warrior', 'Hunter')), (1, 'tourney', ('Mage', 'Cleric'))):
        cx = s * bx
        o0, o1 = cx - FIELD_W / 2 - 0.5, cx + FIELD_W / 2 + 0.5
        zb0, zb1 = Z0 + FIELD_Z - FIELD_H / 2 - 0.5, Z0 + FIELD_Z + FIELD_H / 2 + 0.5
        a, b = sorted((s * ww0, s * ww1))
        box(((a + b) / 2, yc, (Z0 + zb0) / 2), (b - a, wd, zb0 - Z0), 'kamien')
        box(((a + b) / 2, yc, (zb1 + zw) / 2), (b - a, wd, zw - zb1), 'kamien')
        for u0, u1 in ((a, min(o0, o1)), (max(o0, o1), b)):
            box(((u0 + u1) / 2, yc, (zb0 + zb1) / 2), (u1 - u0, wd, zb1 - zb0), 'kamien')
        board_core(cx, yc, hall, depth=wd + 0.3, strip=(wd / 2, zb1 + 0.4))
        box(((a + b) / 2, yc, Z0 + 0.5), (b - a + 0.4, wd + 0.6, 1.0), 'kamien_ciemny')  # plinth course
        box(((a + b) / 2, yc, zw + 0.3), (b - a + 0.6, wd + 1.4, 0.6), 'kamien_jasny')  # cornice
        box(((a + b) / 2, yc, zw + 1.0), (b - a, wd + 0.4, 0.8), 'kamien')  # parapet
        # end pier with the hall emblem and an urn
        pe = s * (ww1 + 1.8)
        box((pe, yc, Z0 + 7.2), (3.6, wd + 1.6, 14.4), 'kamien')
        box((pe, yc, Z0 + 0.6), (4.0, wd + 2.0, 1.2), 'kamien_ciemny')
        box((pe, yc, Z0 + 14.6), (4.2, wd + 2.2, 0.6), 'kamien_jasny')
        for zz in (Z0 + 3.4, Z0 + 11.2):
            box((pe, yc, zz), (3.7, wd + 1.7, 0.3), 'braz_posag')
        for sy, yy in ((-1, AY0 - 0.8 + 0.0), (1, AY1 + 0.8)):
            em = T(pe, yc + sy * (wd / 2 + 0.8), Z0 + 8.4) @ R(0 if sy < 0 else 180, 'Z')
            (emblem_arena if hall == 'arena' else emblem_tourney)(em, 1.15)
        cyl((pe, yc, Z0 + 14.9), 0.7, 1.0, 1.0, 'braz_posag', seg=10)
        cyl((pe, yc, Z0 + 15.9), 1.0, 0.55, 0.7, 'braz_posag', seg=10)
        pennant((pe, yc, Z0 + 16.6), 4.4, classes[0 if s < 0 else 1], flip=s, seed=s)
        # canopies over the board on both faces, on bronze consoles, lanterns at the front and back ends
        for sy, yf in ((-1, AY0 - 0.0), (1, AY1)):
            yfo = yc + sy * (wd / 2)
            zc0 = zb1 + 0.9
            L = FIELD_W + 3.0
            box((cx, yfo + sy * 1.05, zc0 + 0.28), (L, 2.3, 0.3), 'dach', rot=(sy * -16, 'X'))
            box((cx, yfo + sy * 2.15, zc0 - 0.05), (L, 0.2, 0.45), 'kamien_jasny')
            for k in range(3):
                yo = 0.4 + k * 0.6
                box((cx, yfo + sy * yo, zc0 + 0.28 + 0.16 + (1.05 - yo) * 0.287 + 0.03), (L, 0.1, 0.08), 'dach_listwy')
            for u in (-L / 2 + 0.8, 0.0, L / 2 - 0.8):
                limb((cx + u, yfo, zc0 - 1.1), (cx + u, yfo + sy * 1.9, zc0 - 0.1), 0.12, 0.1, 'braz_posag', seg=4,
                     smooth=False)
            for s2 in (-1, 1):
                hang_lantern((cx + s2 * (FIELD_W / 2 + 1.2), yfo, zb1 - 0.3), (0, sy, 0), zb1 - 1.7)
            LIGHTS.append((round(cx, 2), round(yfo + sy * 3.0, 2), round(zb1 - 1.0, 2), 16, 1.3, 'board'))
        BLOCKERS.append((cx, yc, 0.1))
    # ---- the Fire before the gate, the avenue's plinths, banner masts, benches, hedges
    champions_fire(FIRE_B[0], FIRE_B[1], dais=(4.4, 3.6, 2.8))
    floor_lines(FIRE_B[0], FIRE_B[1], 4.6, 7.4)
    slab_rings(FIRE_B[0], FIRE_B[1], 4.5, 7.9, width=1.7)
    for hall, s in (('arena', -1), ('tourney', 1)):
        for i, y in enumerate(B_PL_Y):
            rot = -75.0 if s > 0 else 75.0  # front towards the avenue, turned a little to the approach
            plinth(s * B_PL_X, y, rot, hall, i + 1)
    for k, (x, cls) in enumerate(((-5.4, 'Warrior'), (-3.0, 'Hunter'), (3.0, 'Mage'), (5.4, 'Cleric'))):
        b = Vector((x, -19.4, Z0))
        box(b + Vector((0, 0, 0.35)), (1.0, 1.0, 0.7), 'kamien')
        limb(b, b + Vector((0, 0, 11.0)), 0.13, 0.1, 'braz_posag', seg=6)
        box(b + Vector((0, 0, 11.2)), (0.34, 0.34, 0.34), 'zloto', rot=(45, 'Z'))
        limb(b + Vector((-1.4, 0, 10.4)), b + Vector((1.4, 0, 10.4)), 0.08, 0.08, 'braz_posag', seg=6)
        class_banner(b + Vector((0, -0.1, 10.4)), (1, 0, 0), (0, -1, 0), 2.2, 6.0, cls, seed=k)
        BLOCKERS.append((x, -19.4, 0.8))
    for s in (-1, 1):
        for y in (-14.3, -6.5, 1.3):
            bench(s * 14.8, y, -90.0 * s)
        hedge(s * 16.9, -19.6, s * 16.9, 3.6, seed=3 + s)
        for y in (-19.0, -6.0):  # planters with clipped shrubs on the outer walks
            x = s * 24.0
            cyl((x, y, Z0), 1.1, 1.25, 0.9, 'kamien', seg=10)
            cyl((x, y, Z0 + 0.9), 1.3, 1.3, 0.18, 'kamien_jasny', seg=10)
            kit.ball((x, y, Z0 + 1.9), 1.05, 'zywoplot', u=8, v=5)
            BLOCKERS.append((x, y, 0.4))

    def region(x, y):
        if abs(x) > W - 0.1 or abs(y) > 20.3:
            return False
        if AY0 - 0.4 < y < AY1 + 0.4 and abs(x) < W:
            return False
        if math.hypot(x - FIRE_B[0], y - FIRE_B[1]) < 8.3:
            return False
        return True

    # the avenue: lighter slabs between bronze-edged kerbs, darker beyond
    for s in (-1, 1):
        box((s * 4.75, -12.0, Z0 + 0.09), (0.5, 16.8, 0.18), 'kamien_jasny')
    slab_grid(lambda x, y: region(x, y) and abs(x) < 4.4 and y < -3.6, ('plyty_jasne', 'plyty_jasne', 'kamien_jasny'),
              seed=4)
    slab_grid(lambda x, y: region(x, y) and not (abs(x) < 5.1 and y < -3.6), ('plyty', 'plyty_jasne', 'kamien'),
              seed=5)
    LAYOUT['npc'] = {'p': [0.0, -8.0, Z0], 'face': [0.0, -1.0], 'note': 'herald on the avenue, facing the entrance'}
    LAYOUT['sign'] = [8.5, -21.6, 0.0]
    LAYOUT['arrive'] = [0.0, -23.5, 0.0]


# ------------------------------------------------------------------------------------------------ scene, export

STATUE_DIR = os.environ.get('STATUES', '/tmp/plac')


def place_statues(col):
    """For the renders only: the class statues (separate game models) on the plinths, like World/ChampionSquare."""
    n = 0
    for e in LAYOUT['plinths']:
        cls = ORDER[e['hall']][e['index'] - 1]
        path = os.path.join(STATUE_DIR, 'city_champion_%s.glb' % cls.lower())
        if not os.path.exists(path):
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        new = [o for o in bpy.data.objects if o not in before]
        root = bpy.data.objects.new('statue_%s_%d' % (e['hall'], e['index']), None)
        col.objects.link(root)
        for o in new:
            if o.name.endswith('__ref') or '__ref' in o.name:
                bpy.data.objects.remove(o)
                continue
            if o.parent is None:
                o.parent = root
        for o in root.children:
            key = o.name.split('__')[0]
            hexc = {'posag_bronze': '#5A4430', 'posag_gilt': '#C9A050', 'posag_shadow': '#120D09'}.get(key)
            if hexc and o.type == 'MESH':
                o.data.materials.clear()
                o.data.materials.append(kit.make_material('st_' + key, hexc, 0.45, 0.8, 0))
        root.location = (e['p'][0], e['p'][1], e['top'])
        root.rotation_euler = (0, 0, math.radians(e['rot']))
        n += 1
    return n


def scenery(sc):
    """Street, grass, a few dark houses' blocks and distant peaks (style C dusk), only for the renders."""
    def obj(name, bmx, mat):
        me = bpy.data.meshes.new(name)
        bmx.to_mesh(me)
        bmx.free()
        me.materials.append(mat)
        o = bpy.data.objects.new(name, me)
        sc.collection.objects.link(o)
        return o

    g = bmesh.new()
    bmesh.ops.create_grid(g, x_segments=1, y_segments=1, size=600, matrix=T(0, 0, -0.02))
    obj('grass', g, kit.haze_material('grass', '#3F5636', 1.0, dist=700.0, haze='#3A4A6A'))
    r = random.Random(3)
    g = bmesh.new()
    for j in range(-26, 8):
        for i in range(-24, 25):
            x = i * 2.4 + (1.2 if j % 2 else 0) + r.uniform(-0.15, 0.15)
            y = -22.5 + j * 2.0
            if y > -21.0 and abs(x) < 26 and y < 23:
                continue
            if abs(x) > 34 and y < -36:
                continue
            bmesh.ops.create_cube(g, size=1.0, matrix=T(x, y, 0.02) @ S(2.1, 1.75, 0.16))
    obj('street', g, kit.haze_material('cobbles', '#6E6B66', 0.9))
    hm = kit.haze_material('house', '#5A5650', 0.95, dist=500.0, haze='#33405E')
    rm = kit.haze_material('roof', '#343B47', 0.8, dist=500.0, haze='#33405E')
    h, rf = bmesh.new(), bmesh.new()
    for (x, y, w, d, hh) in ((-48, 6, 14, 12, 12), (-46, 28, 12, 14, 14), (46, 4, 14, 12, 11), (48, 26, 12, 12, 13),
                             (-20, 42, 16, 10, 12), (18, 44, 18, 10, 14), (-52, -20, 12, 14, 10),
                             (52, -18, 12, 14, 12)):
        bmesh.ops.create_cube(h, size=1.0, matrix=T(x, y, hh / 2) @ S(w, d, hh))
        res = bmesh.ops.create_cone(rf, cap_ends=True, segments=4, radius1=max(w, d) * 0.78, radius2=0, depth=7,
                                    matrix=T(x, y, hh + 3.5) @ R(45, 'Z') @ S(w / max(w, d), d / max(w, d), 1))
    obj('houses', h, hm)
    obj('roofs', rf, rm)
    pk, sn = bmesh.new(), bmesh.new()
    for (x, y, hh, rr) in ((-500, 700, 330, 210), (-120, 820, 420, 230), (260, 760, 360, 200), (620, 640, 300, 200),
                           (40, 1100, 480, 280)):
        m = T(x, y, 0)
        bmesh.ops.create_cone(pk, cap_ends=True, segments=7, radius1=rr, radius2=0, depth=hh, matrix=m @ T(0, 0, hh / 2))
        f = 0.4
        bmesh.ops.create_cone(sn, cap_ends=True, segments=7, radius1=rr * f * 1.03, radius2=0, depth=hh * f,
                              matrix=m @ T(0, 0, hh * (1 - f) + hh * f / 2 + 0.5))
    obj('peaks', pk, kit.haze_material('peak', '#4E545B', 0.95, dist=1400.0, haze='#3A4A6A'))
    obj('snow', sn, kit.haze_material('snow', '#DCE5F0', 0.8, dist=2600.0, haze='#6A7BA0'))


MOCK = {
    'tourney': ('TURNIEJ  1v1', [('Warrior', 'Borowiec', 2184), ('Mage', 'Ilsa Mroczna', 2051), ('Hunter', 'Kestrel', 1977),
                                 ('Cleric', 'Brat Orest', 1902), ('Mage', 'Wierzba', 1840), ('Warrior', 'Gromisz', 1795),
                                 ('Hunter', 'Szara Sowa', 1733), ('Cleric', 'Lena z Brodu', 1688)]),
    'arena': ('ARENA  1v1', [('Hunter', 'Kestrel', 1650), ('Warrior', 'Borowiec', 1612), ('Cleric', 'Brat Orest', 1580),
                             ('Mage', 'Wierzba', 1544), ('Warrior', 'Radosz', 1502), ('Mage', 'Ilsa Mroczna', 1470),
                             ('Hunter', 'Jarzębina', 1431), ('Cleric', 'Miłowit', 1399)]),
}


def ranking_overlay(sc):
    """Render only (never in the GLB): a mock ranking drawn on each board's front field, to show how the board reads
    with the game's text on it: a title, then 8 rows of rank, class icon, name and score, thin bronze rules."""
    cream = kit.make_material('rk_cream', '#E9DDBF', 0.6, 0.0, 0.35)
    gold = kit.make_material('rk_gold', '#F0C060', 0.4, 0.3, 0.8)
    rule = kit.make_material('rk_rule', '#7A5A36', 0.6, 0.5, 0.0)
    icm = {c: kit.make_material('rk_' + c, MATS[m][0], 0.6, 0.0, 0.6) for c, m in CLASS_MAT.items()}
    shape = {'Warrior': (4, 45.0), 'Mage': (4, 0.0), 'Hunter': (3, 90.0), 'Cleric': (12, 0.0)}

    def text(body, x, y, z, size, mat, align='LEFT'):
        cu = bpy.data.curves.new('rk_t', 'FONT')
        cu.body = body
        cu.size = size
        cu.align_x = align
        cu.align_y = 'CENTER'
        cu.extrude = 0.01
        o = bpy.data.objects.new('rk_t', cu)
        o.data.materials.append(mat)
        o.location = (x, y, z)
        o.rotation_euler = (math.radians(90), 0, 0)
        sc.collection.objects.link(o)

    def mesh(name, fn, mat):
        g = bmesh.new()
        fn(g)
        me = bpy.data.meshes.new(name)
        g.to_mesh(me)
        g.free()
        me.materials.append(mat)
        sc.collection.objects.link(bpy.data.objects.new(name, me))

    for bd in LAYOUT['boards']:
        title, rows = MOCK[bd['hall']]
        cx, cy, zc = bd['p']
        y = cy - 0.52
        x0, x1 = cx - FIELD_W / 2 + 0.45, cx + FIELD_W / 2 - 0.45
        ztop = zc + FIELD_H / 2
        text(title, cx, y, ztop - 0.5, 0.62, gold, 'CENTER')
        mesh('rk_rule', lambda g: bmesh.ops.create_cube(g, size=1.0, matrix=T(cx, y + 0.02, ztop - 0.95) @
                                                         S(FIELD_W - 0.9, 0.04, 0.06)), gold)
        for i, (cls, name, score) in enumerate(rows):
            z = ztop - 1.42 - i * 0.6
            m = gold if i < 3 else cream
            text('%d.' % (i + 1), x0 + 0.55, y, z, 0.42, m, 'RIGHT')
            n, rot = shape[cls]
            mesh('rk_ic', lambda g, n=n, rot=rot, z=z: bmesh.ops.create_cone(
                g, cap_ends=True, segments=n, radius1=0.22, radius2=0.22, depth=0.04,
                matrix=T(x0 + 1.0, y, z) @ R(90, 'X') @ R(rot, 'Z')), icm[cls])
            text(name, x0 + 1.45, y, z, 0.42, m)
            text(str(score), x1, y, z, 0.42, m, 'RIGHT')
            if i < 7:
                mesh('rk_rule', lambda g, z=z: bmesh.ops.create_cube(g, size=1.0, matrix=T(cx, y + 0.02, z - 0.3) @
                                                                     S(FIELD_W - 0.9, 0.03, 0.025)), rule)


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
    sc.render.resolution_x, sc.render.resolution_y = 1280, 800
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.2
    scenery(sc)
    moon_d = bpy.data.lights.new('moon', 'SUN')
    moon_d.energy = 0.6
    moon_d.color = (0.62, 0.72, 1.0)
    moon = bpy.data.objects.new('moon', moon_d)
    sc.collection.objects.link(moon)
    moon.rotation_euler = (math.radians(48), 0, math.radians(-35))
    sun_d = bpy.data.lights.new('sun', 'SUN')
    sun_d.energy = 0.25
    sun_d.color = (1.0, 170 / 255, 120 / 255)
    sun = bpy.data.objects.new('sun', sun_d)
    sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(80), 0, math.radians(150))
    for k, (x, y, z, rng, br, kind) in enumerate(LIGHTS):
        ld = bpy.data.lights.new('l%d' % k, 'POINT')
        ld.energy = {'fire': 5000, 'board': 1400, 'gate': 1200}[kind]
        ld.color = (1.0, 0.66, 0.38) if kind == 'fire' else (1.0, 0.73, 0.45)
        ld.shadow_soft_size = 1.2 if kind == 'fire' else 0.5
        lo = bpy.data.objects.new('l%d' % k, ld)
        lo.location = (x, y, z)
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
    cr.elements[0].color = kit.hexlin('#2A3550')
    cr.elements[1].position = 0.5
    cr.elements[1].color = kit.hexlin('#1A2236')
    cr.elements.new(0.02).color = kit.hexlin('#4A5A7E')
    cr.elements.new(0.12).color = kit.hexlin('#2E3B5A')
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 1.6
    cam_d = bpy.data.cameras.new('cam')
    cam = bpy.data.objects.new('cam', cam_d)
    sc.collection.objects.link(cam)
    sc.camera = cam
    if A2:
        shots = {
            1: ((-36.0, -52.0, 40.0), (0.0, 0.0, 3.0), 24),  # overview 3/4 from above
            2: ((-1.0, -34.0, 6.5), (12.5, -17.6, 7.4), 28),  # the tournament board from the street
            3: ((-3.0, -9.5, 5.6), (-14.0, 6.0, 9.5), 22),  # the arena's statues from beside the Fire
            4: ((-14.0, 54.0, 7.0), (0.0, 12.0, 10.0), 24),  # the back wall from the street behind
            5: ((0.0, -30.0, 4.5), (0.0, 0.0, 6.0), 26),  # the arrive point at eye height (check)
        }
    elif VAR == 'A':
        shots = {
            1: ((-36.0, -52.0, 40.0), (0.0, 0.0, 3.0), 24),  # overview 3/4 from above
            2: ((-1.0, -33.0, 6.5), (11.5, -16.4, 7.4), 28),  # the tournament board from the street
            3: ((-3.0, -9.5, 5.6), (-14.0, 6.0, 9.5), 22),  # the arena's statues from beside the Fire
        }
    else:
        shots = {
            1: ((-42.0, -50.0, 30.0), (0.0, 0.0, 5.0), 24),
            2: ((23.0, -9.0, 7.0), (15.5, 14.0, 7.2), 24),  # the tournament wing's board from the outer walk
            3: ((1.5, -25.0, 5.6), (-9.0, -6.0, 8.5), 24),  # up the avenue along the arena's statues
        }
    if A3:
        shots['2b'] = shots[2]  # the tournament board with a mock ranking (render only)
    for k in SHOTS:
        loc, tgt, lens = shots[k]
        if k == '2b':
            ranking_overlay(sc)
        back = A2 and k == 4  # the street behind the wall: no stand-in houses in the way, the moon on that side
        for nm in ('houses', 'roofs'):
            bpy.data.objects[nm].hide_render = back
        moon.rotation_euler = (math.radians(48), 0, math.radians(145 if back else -35))
        cam.location = Vector(loc)
        cam_d.lens = lens
        cam_d.clip_end = 4000
        kit.look_at(cam, tgt)
        sc.render.filepath = '%s_%s.png' % (OUT, k)
        t = time.time()
        bpy.ops.render.render(write_still=True)
        print('RENDER', k, round(time.time() - t, 1), 's', flush=True)


def sightlines(b):
    """From the `arrive` point at a player's eye height (z 4.5): is the Fire and each plinth's statue / top seen?
    A target counts as seen when a straight ray reaches it unblocked (tested at three heights)."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromBMesh(b)
    eye = Vector((LAYOUT['arrive'][0], LAYOUT['arrive'][1], 4.5))
    out = {}

    def clear(p, slack):
        d = Vector(p) - eye
        hit = tree.ray_cast(eye, d.normalized(), d.length)
        return hit[0] is None or (hit[3] is not None and hit[3] > d.length - slack)

    fx, fy = CA
    out['fire'] = [clear((fx, fy, z), 1.2) for z in (6.0, 7.5, 9.0)]
    for e in LAYOUT['plinths']:
        x, y, _ = e['p']
        zs = (e['top'] - 0.3, e['top'] + 2.0, e['top'] + 5.0) + ((e['top'] + 8.0,) if A3 else ())  # A3: + the head
        out['%s%d' % (e['hall'], e['index'])] = [clear((x, y, z), 2.4) for z in zs]
    print('ARRIVE VIEW', out, flush=True)
    return out


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    random.seed(11)
    build_a() if VAR in ('A', 'A2', 'A3') else build_b()
    b = kit.bm
    bmesh.ops.recalc_face_normals(b, faces=b.faces)
    if A2:  # drop hidden bottoms: down-facing faces lying on the street (z 0) or on the square's floor (Z0)
        dead = [f for f in b.faces if f.normal.z < -0.99 and
                all(abs(v.co.z) < 0.03 or abs(v.co.z - Z0) < 0.03 for v in f.verts)]
        bmesh.ops.delete(b, geom=dead, context='FACES_ONLY')
        print('HIDDEN BOTTOMS REMOVED', len(dead), flush=True)
    bmesh.ops.triangulate(b, faces=b.faces, quad_method='BEAUTY', ngon_method='BEAUTY')
    sc = bpy.context.scene
    col = bpy.data.collections.new('square')
    sc.collection.children.link(col)
    tris = 0
    objs = []
    lo = [1e9] * 3
    hi = [-1e9] * 3
    for i, name in enumerate(MATS):
        b2 = b.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index != i], context='FACES')
        if not b2.faces:
            b2.free()
            continue
        for f in b2.faces:
            f.material_index = 0
        hx, ro, mt, em, rbx = MATS[name]
        oname = '%s__%s' % (name, rbx)
        me = bpy.data.meshes.new(oname)
        b2.to_mesh(me)
        b2.free()
        me.materials.append(kit.make_material(name, hx, ro, mt, em))
        ob = bpy.data.objects.new(oname, me)
        col.objects.link(ob)
        objs.append(ob)
        n = len(me.polygons)
        tris += n
        for v in me.vertices:
            for k in range(3):
                lo[k] = min(lo[k], v.co[k])
                hi[k] = max(hi[k], v.co[k])
        print('  %-28s %6d' % (oname, n))
    if VAR.startswith('A'):
        LAYOUT['arrive_view'] = sightlines(b)
    LAYOUT['tris'] = tris
    LAYOUT['box'] = {'min': [round(v, 2) for v in lo], 'max': [round(v, 2) for v in hi]}
    LAYOUT['colors'] = {n: MATS[n][0] for n in MATS}
    print('TRIS', tris, 'MESHES', len(objs), 'BOX', LAYOUT['box'], 'LIGHTS', len(LIGHTS), flush=True)
    with open(OUT + '.json', 'w') as f:
        json.dump(LAYOUT, f, indent=1)
    if GLB:
        bpy.ops.object.select_all(action='DESELECT')
        for ob in objs:
            ob.select_set(True)
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.export_scene.gltf(filepath=OUT + '.glb', export_format='GLB', use_selection=True, export_yup=True,
                                  export_apply=True, export_materials='EXPORT')
    print('BUILD', round(time.time() - t0, 1), 's', flush=True)
    if RENDER:
        print('STATUES', place_statues(col), flush=True)
        render(sc)


main()
