"""Shared kit parts (owner 2026-12-08: "the outfits are nice though they glitch too, not all are nice"): pieces
modelled here that replace weak pieces of the Blender class kits (Data/ClassKits.PATCH), in the face kit's style:
fur in clumps like the hair (a dark under layer, the fur, a few light tips) instead of a solid collar up to the mouth.

One GLB, art/kits/kit_parts.glb, imported like a kit to ReplicatedStorage.Assets.ClassLooks.kit_parts: the markers
kit_parts__ref / __up / __fwd at the root (Util/MarkerFrame), pieces `<group>-<part>` where they sit on the block figure
(Data/ClassKits.REST); tools/kits/kit_parts.json lists each piece's part and colour role (python3 tools/kits/gen_kits.py
-> Data/ClassKitPieces).

    python tools/kits/parts_kit.py --out DIR --src KITS_SRC     (pip install bpy==5.3.1)
        -> DIR/kit_parts.glb, tools/kits/kit_parts.json
    python tools/kits/fitting.py --glb DIR/kit_parts.glb --kit kit_parts --only fur_wolf --out DIR     (preview)

KITS_SRC = the class kits' GLBs (art/kits_src on the branch rc/stroje-zrodla): the fold groups (tools/kits/fold_parts.py,
the long panels cut where they bend) are made from them; --no-folds leaves the fold groups out (every kit's panels
then swing as one board again).

Kit frame (Blender): +X the character's right, +Y forward (Roblox -Z), +Z up, the root at the origin; the UpperTorso
2 x 1 x 1.6 centred at z 0.45 (its top at 1.25), the head's centre at 1.85 (tools/faces/headgeo.py's head).
"""

import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "faces"))
import headgeo as hg  # noqa: E402
from headgeo import Mesh, lerp, smooth  # noqa: E402

KIT = "kit_parts"
PIECES = {}  # name -> (Mesh, role, attach)

# the block body (kit frame)
TORSO_C = (0.0, 0.0, 0.45)
TORSO_H = (1.0, 0.5, 0.8)
TORSO_R = 0.1  # rounding of the chest pieces' edges over the block torso
TOP = TORSO_C[2] + TORSO_H[2]  # 1.25
HEAD_C = (0.0, 0.0, 1.85)
# how far the kits' tunics and jerkins stand off the block torso (the fur lies on them): their boxes reach 1.36 on top
# (0.11 over the body), +-0.64 in front and behind (0.14) and +-1.11 at the sides (Studio, kits_boxes 2026-12-09)
SHELL = 0.125
ARM_X = 1.04  # no clump runs past this over the shoulder (the upper arm swings under it; the pads cover the rest)

# Roles (Data/ClassKits.ROLES): the fur, its darker under layer, its light tips.
FUR, FUR_DARK, FUR_LIGHT = "fur", "furdark", "furlight"


def put(name, mesh, role, attach="UpperTorso"):
    if name in PIECES:
        PIECES[name][0].extend(mesh)
    else:
        PIECES[name] = (mesh, role, attach)


# ---------------------------------------------------------------------------------------------------------------
# vectors and the body's surface


def add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / n, a[1] / n, a[2] / n)


def mix(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def box_sdf(p, c, h, r):
    """Signed distance from a box (centre c, half sizes h) with edges rounded by r (negative inside)."""
    q = [abs(p[i] - c[i]) - (h[i] - r) for i in range(3)]
    out = math.sqrt(sum(max(v, 0.0) ** 2 for v in q))
    return out + min(max(q), 0.0) - r


def rb_box(lo, hi):
    """A box given in the kit frame's Roblox axes (min, max; as kits_boxes.json) as Blender (lo, hi)."""
    a = (lo[0], -hi[2], lo[1])
    b = (hi[0], -lo[2], hi[1])
    return a, b


def in_box(p, box, pad=0.0):
    lo, hi = box
    return all(lo[i] - pad <= p[i] <= hi[i] + pad for i in range(3))


class Body:
    """A surface the fur lies on: a rounded box (the torso; an upper arm with its pauldron)."""

    def __init__(self, c, h, r):
        self.c, self.h, self.r = c, h, r

    def sdf(self, p):
        return box_sdf(p, self.c, self.h, self.r)

    def normal(self, p, e=1e-4):
        return norm(tuple((self.sdf(add(p, d, e)) - self.sdf(add(p, d, -e))) for d in ((1, 0, 0), (0, 1, 0),
                                                                                       (0, 0, 1))))

    def onto(self, p, off):
        """p moved onto the surface `off` studs off the body."""
        for _ in range(6):
            d = self.sdf(p) - off
            if abs(d) < 1e-5:
                break
            p = add(p, self.normal(p), -d)
        return p


TORSO = Body(TORSO_C, TORSO_H, TORSO_R)


def torso_sdf(p):
    return TORSO.sdf(p)


def torso_normal(p):
    return TORSO.normal(p)


def onto(p, off):
    return TORSO.onto(p, off)


def head_clear(p, margin):
    """p pushed out of the head (headgeo's rounded cylinder about HEAD_C) to `margin` off its surface."""
    import hair_kit

    local = sub(p, HEAD_C)
    q, n, dist = hair_kit.nearest(local)
    if dist >= margin:
        return p
    return add(add(q, n, margin), HEAD_C)


def walk(start, heading, length, off, step=0.015, sag=0.0, stop=None, body=TORSO):
    """A path `length` studs long over the body's surface `off` studs out, from `start` towards `heading` (a straight
    line over the surface: over the shoulder's edge it turns down the chest or the back); `sag` bends it down a little
    every step (the weight of the fur); `stop(p)` ends it early."""
    p = body.onto(start, off)
    d = norm(heading)
    pts = [p]
    for _ in range(max(1, int(length / step))):
        n = body.normal(p)
        d = norm(sub(d, tuple(c * dot(d, n) for c in n)))
        if sag:
            d = norm(add(d, (0, 0, -sag)))
            d = norm(sub(d, tuple(c * dot(d, n) for c in n)))
        q = body.onto(add(p, d, step), off)
        if stop and stop(q):
            break
        pts.append(q)
        p = q
    return pts


def resample(pts, n):
    """n points evenly along the polyline."""
    acc = [0.0]
    for a, b in zip(pts, pts[1:]):
        acc.append(acc[-1] + math.dist(a, b))
    total = acc[-1] or 1.0
    out, j = [], 0
    for k in range(n):
        s = total * k / (n - 1)
        while j < len(acc) - 2 and acc[j + 1] < s:
            j += 1
        span = (acc[j + 1] - acc[j]) or 1.0
        out.append(mix(pts[j], pts[j + 1], (s - acc[j]) / span))
    return out


# ---------------------------------------------------------------------------------------------------------------
# a clump of fur


def clump_mesh(path, ups, width, depth, root=0.7, belly=0.4, tip=0.2, ring=8, lobes=3, lobe_depth=0.16, curl=0.0,
               keep=1.8, twist=0.0):
    """A clump along `path` (its depth along `ups`): swells from `root` of `width` to full by `belly` of its length,
    stays broad (`keep` > 1 holds it longer) and ends in a point; `curl` lifts the tip off the surface."""
    import face_kit as fk

    if curl:
        n = len(path)
        path = [add(p, ups[k], curl * smooth(max(0.0, (k / (n - 1) - 0.5) / 0.5)) ** 1.5) for k, p in enumerate(path)]

    def w(t):
        if t < belly:
            k = lerp(root, 1.0, smooth(t / belly))
        else:
            k = lerp(1.0, tip, smooth((t - belly) / (1 - belly)) ** keep)
        return width * k

    def d(t):
        return depth * (0.45 + 0.55 * w(t) / width)

    return fk.loft_up(path, w, d, ups, ring=ring, lobes=lobes, lobe_depth=lobe_depth, shape=2.0, twist=twist)


def on_surface(path_pts, lift, body=TORSO):
    """The points lifted `lift(t)` off the body's surface they lie on, with the surface normals as their ups."""
    out, ups = [], []
    n = len(path_pts)
    for k, p in enumerate(path_pts):
        t = k / (n - 1)
        nrm = body.normal(p)
        out.append(add(p, nrm, lift(t)))
        ups.append(nrm)
    return out, ups


# ---------------------------------------------------------------------------------------------------------------
# the wolf pelt (kit_hunter_fur): a mantle over the shoulders and down the back, open at the throat


def neck_start(phi, r=0.6, front_clip=0.36):
    """Where a clump at azimuth `phi` (0 = forward, pi/2 = the character's right) starts round the neck."""
    x, y = r * math.sin(phi), r * math.cos(phi)
    y = max(-0.44, min(front_clip, y))
    return (x, y, TOP + 0.02)


def mantle_length(phi, front, shoulder, back):
    """Clump length by azimuth: `front` at the chest's sides, `shoulder` over the shoulders, `back` down the back."""
    a = abs(math.atan2(math.sin(phi), math.cos(phi)))  # 0 front .. pi back
    if a < math.pi / 2:
        return lerp(front, shoulder, smooth((a - 0.45) / (math.pi / 2 - 0.45)))
    return lerp(shoulder, back, smooth((a - math.pi / 2) / (math.pi / 2)) ** 0.8)


def over_arm(p):
    return abs(p[0]) > ARM_X or (abs(p[0]) > TORSO_H[0] - 0.05 and p[2] < TOP - 0.02)


def sheet(paths, inner, outer, body=TORSO):
    """A closed shell through `paths` (rows of points side by side, each from the root to the hem): its outer face
    `outer(t)` and its inner face `inner(t)` studs off the body (t along the row)."""
    m = Mesh()
    rows = len(paths)
    n = len(paths[0])
    top, bot = [], []
    for row in paths:
        a, b = [], []
        for k, p in enumerate(row):
            t = k / (n - 1)
            nrm = body.normal(p)
            a.append(m.add(add(p, nrm, outer(t))))
            b.append(m.add(add(p, nrm, inner(t))))
        top.append(a)
        bot.append(b)
    for i in range(rows - 1):
        for k in range(n - 1):
            m.face(top[i][k], top[i][k + 1], top[i + 1][k + 1], top[i + 1][k])
            m.face(bot[i][k], bot[i + 1][k], bot[i + 1][k + 1], bot[i][k + 1])
    for i in range(rows - 1):  # the root's edge and the hem
        m.face(top[i][0], top[i + 1][0], bot[i + 1][0], bot[i][0])
        m.face(top[i][-1], bot[i][-1], bot[i + 1][-1], top[i + 1][-1])
    for k in range(n - 1):  # the two ends
        m.face(top[0][k], bot[0][k], bot[0][k + 1], top[0][k + 1])
        m.face(top[-1][k], top[-1][k + 1], bot[-1][k + 1], bot[-1][k])
    return hg.outward(m)  # which way round depends on the order of `paths`


def arc(path):
    acc = [0.0]
    for a, b in zip(path, path[1:]):
        acc.append(acc[-1] + math.dist(a, b))
    return acc


def segment(path, acc, s0, s1, n):
    """n points of the polyline between arc lengths s0 and s1."""
    out, j = [], 0
    for k in range(n):
        s = s0 + (s1 - s0) * k / (n - 1)
        while j < len(acc) - 2 and acc[j + 1] < s:
            j += 1
        span = (acc[j + 1] - acc[j]) or 1.0
        out.append(mix(path[j], path[j + 1], max(0.0, min(1.0, (s - acc[j]) / span))))
    return out


def face_cap(p):
    """The highest a clump's centre line may run at p: low under the chin (the face's decals are drawn on a sheet before
    the head, so fur that rises there shows the mouth on it; Studio review 2026-12-09), a little higher beside the
    jaw, free behind the head."""
    front = smooth((p[1] - 0.1) / 0.25)
    centre = 1.0 - smooth((abs(p[0]) - 0.45) / 0.3)
    return 1.95 - front * (0.52 * centre + 0.4 * (1.0 - centre))


def capped(pts, cap, room):
    """The points lowered under `cap(p) - room`."""
    if not cap:
        return pts
    return [(p[0], p[1], min(p[2], cap(p) - room)) for p in pts]


def shingle(paths, body, base, rnd, clump=0.36, overlap=0.4, width=0.14, depth=0.11, rise=0.03, light=0.12,
            dark=0.1, curl=0.04, shaggy=1.0, min_len=0.12, split=None, cap=None):
    """Fur laid like roof tiles along `paths` (side by side, each from the root to the hem over `body`): rows of
    clumps from the hem up to the root, every row `clump` long starting `overlap` of a clump above the one below,
    staggered by half a path; the rows nearer the root lie higher (`rise` each) and cover the roots of the ones below.
    `base(t)` is the height of the shell under the fur at t along a path. Returns the meshes by (role, `split(centre)`)
    (some clumps a shade darker or lighter: `dark`, `light` shares; `split` sorts clumps into pieces)."""
    j = lambda a: (rnd.random() - 0.5) * 2 * a  # noqa: E731
    out = {}
    accs = [arc(p) for p in paths]
    for i in range(len(paths)):
        for odd in (0, 1):
            if odd and i == len(paths) - 1:
                continue
            path = paths[i] if not odd else [mix(a, b, 0.5) for a, b in zip(paths[i], paths[i + 1])]
            acc = accs[i] if not odd else arc(path)
            total = acc[-1]
            if total < min_len:
                continue
            row = 0
            end = total - (0.0 if not odd else clump * overlap * 0.5)
            while end > min_len * 0.5:
                length = min(end, clump * (0.85 + j(0.15) * shaggy))
                s0 = max(0.0, end - length)
                if end - s0 >= min_len:
                    pts = segment(path, acc, s0, end, 9)
                    lift_root = base(s0 / total) + depth * 0.55 + rise * row
                    lift_tip = base(end / total) + depth * 0.35 + rise * row
                    lifted, ups = on_surface(pts, lambda t, a=lift_root, b=lift_tip: lerp(a, b, t), body)
                    lifted = capped(lifted, cap, depth * 0.75 + width * 0.6)
                    roll = rnd.random()
                    hem = 1.0 if row == 0 else 0.6 if row == 1 else 0.3  # sun on the outer rows
                    role = FUR_LIGHT if roll < light * hem * 1.6 else FUR_DARK if roll > 1 - dark * (1.6 - hem) else FUR
                    w = width * (0.88 + j(0.16))
                    key = (role, split(lifted[len(lifted) // 2]) if split else "")
                    out.setdefault(key, Mesh()).extend(
                        clump_mesh(lifted, ups, w, depth * (0.85 + j(0.12)), root=0.8, belly=0.45, tip=0.22, keep=1.7,
                                   ring=7, curl=curl * shaggy + j(0.012), twist=j(0.05)))
                row += 1
                end = s0 + length * overlap
                if s0 <= 0.0:
                    break
    return out


def pelt(gid, seed, open_front=22.0, lengths=(0.72, 0.62, 1.0), count=28, ruff=0.24, shaggy=1.0, bulk=0.07,
         avoid=(), width=0.15, depth=0.11, clump=0.36, light=0.12):
    """A fur mantle over the shoulders: a dark shell, thick at the neck and thin at the hem, and over it the fur laid
    like roof tiles from the hem up to the neck (Logic: shingle), a ruff round the back of the neck. `open_front`
    degrees each side of the throat stay bare, `lengths` = how far it falls over the chest, the shoulders and the back,
    `bulk` = how much higher it stands over the shoulders, `avoid` = boxes (Blender lo, hi) of the kit's own pieces it
    stops short of (a quiver on the back, its arrows)."""
    rnd = random.Random(seed)
    j = lambda a: (rnd.random() - 0.5) * 2 * a  # noqa: E731
    lo, hi = math.radians(open_front), 2 * math.pi - math.radians(open_front)

    def blocked(p):
        return over_arm(p) or any(in_box(p, b, 0.1) for b in avoid)

    def shoulder(phi):
        return abs(math.sin(phi)) ** 3  # 1 over the shoulders, 0 at the chest and the back

    # the drape paths round the neck, from the neck to the hem
    paths, phis = [], []
    n = count
    for i in range(n):
        phi = lo + (hi - lo) * i / (n - 1)
        L = mantle_length(phi, *lengths) * (0.92 + j(0.08) * shaggy)
        path = walk(neck_start(phi, r=0.56), (math.sin(phi), math.cos(phi), 0.03), L, SHELL, sag=0.03, stop=blocked)
        if len(path) < 2:
            path = path * 2
        paths.append(resample(path, 14))
        phis.append(phi)

    def base(t, phi=0.0):
        return lerp(0.13, 0.035, smooth(t)) + bulk * shoulder(phi) * (1 - t)

    # the shell: thick round the neck, thin at the hem, a little short of the fur's hem
    shell_rows = [resample(segment(p, arc(p), 0.0, arc(p)[-1] * 0.9, 14), 14) for p in paths]
    shell = sheet(shell_rows, lambda t: 0.004, lambda t: base(t))
    shell.verts = [v if v[2] <= face_cap(v) - 0.03 else (v[0], v[1], max(face_cap(v) - 0.03, TOP + SHELL * 0.5))
                   for v in shell.verts]
    put(f"{gid}-pelt_dark", shell, FUR_DARK)

    # the front half and the two sides of the back are pieces of their own (the importer's triangle budget)
    meshes = shingle(paths, TORSO, base, rnd, clump=clump, width=width, depth=depth, shaggy=shaggy, light=light,
                     split=lambda c: "front" if c[1] > 0 else "back" if c[0] < 0 else "back2", cap=face_cap)
    for (role, half), m in meshes.items():
        tag = {FUR: "", FUR_DARK: "_dark", FUR_LIGHT: "_light"}[role]
        put(f"{gid}-{half}{tag}", m, role)

    # the ruff: clumps rising behind and beside the neck and falling outwards (never in front of the face)
    m = Mesh()
    n_ruff = 17
    for i in range(n_ruff):
        phi = math.radians(lerp(80, 280, (i + 0.5) / n_ruff)) + j(0.03)
        a = abs(math.atan2(math.sin(phi), math.cos(phi)))  # pi/2 at the side, pi behind
        rise = ruff * lerp(0.4, 1.0, smooth((a - math.pi / 2) / (math.pi / 2))) * (0.9 + j(0.12))
        sx, sy = math.sin(phi), math.cos(phi)
        base_p = head_clear((0.6 * sx, 0.6 * sy, TOP + 0.08), 0.05)
        up = head_clear((0.66 * sx, 0.66 * sy, TOP + 0.08 + rise), 0.07)
        out = (0.84 * sx, 0.84 * sy, TOP + 0.08 + rise * 0.6)
        fall = (1.0 * sx, 1.0 * sy, TOP + 0.06 + rise * 0.1)
        pts = hair_spline([base_p, up, out, fall], 12)
        pts = [p if torso_sdf(p) > SHELL + 0.06 else onto(p, SHELL + 0.06) for p in pts]
        pts = [head_clear(p, 0.05) for p in pts]
        if any(in_box(p, b, 0.08) for p in pts for b in avoid):
            continue
        ups = [norm((p[0] - HEAD_C[0], p[1] - HEAD_C[1], 0.3)) for p in pts]
        m.extend(clump_mesh(pts, ups, width * 1.2 * (0.9 + j(0.12)), depth * 1.25, root=0.85, belly=0.4,
                            tip=0.25, curl=0.03))
    put(f"{gid}-ruff", m, FUR)


def hair_spline(points, n):
    import hair_kit

    return hair_kit.spline(points, n)


def arm_pads(gid, seed, side, top=1.33, outer=2.27, inner=0.84, depth=0.69, low=0.92, count=7, width=0.16,
             fur_depth=0.1, clump=0.4):
    """Fur over the shoulder: fur laid like roof tiles (shingle) from the top of an upper arm's pauldron (its box: x
    `inner`..`outer`, top `top`, z +-`depth`, Roblox axes) out over its edges and down the arm's outer side to `low`.
    Worn on the upper arm, so it swings with the arm. `side` 1 = the right arm, -1 = the left."""
    rnd = random.Random(seed + (1 if side > 0 else 2))
    j = lambda a: (rnd.random() - 0.5) * 2 * a  # noqa: E731
    cx = side * (inner + outer) / 2
    hx = (outer - inner) / 2
    body = Body((cx, 0.0, (top + 0.11) / 2), (hx, depth, (top - 0.11) / 2), 0.16)
    part = "RightUpperArm" if side > 0 else "LeftUpperArm"
    hub = (side * (inner + 0.3), 0.0, top + 0.05)
    paths = []
    for i in range(count):
        # from the shoulder's front, round its outer side, to its back
        a = math.radians(lerp(-70, 70, i / (count - 1)) + j(3))
        heading = (side * math.cos(a), math.sin(a), 0.0)
        start = add(hub, (0.0, 0.16 * math.sin(a), 0.0))
        L = (hx * 2 + (top - low)) * lerp(1.0, 0.7, abs(math.sin(a)) ** 1.5) * (0.92 + j(0.06))
        path = walk(start, heading, L, 0.03, sag=0.05, body=body,
                    stop=lambda p: p[2] < low or side * p[0] < inner + 0.1)
        if len(path) < 2:
            path = path * 2
        paths.append(resample(path, 12))
    if side < 0:
        paths.reverse()  # side by side in one order round the shoulder

    def base(t):
        return lerp(0.08, 0.03, t)

    put(f"{gid}-pad_dark_{'R' if side > 0 else 'L'}", sheet(paths, lambda t: 0.004, base, body), FUR_DARK, part)
    meshes = shingle(paths, body, base, rnd, clump=clump, width=width, depth=fur_depth, light=0.22, dark=0.18,
                     overlap=0.3)
    suffix = "R" if side > 0 else "L"
    for (role, _), m in meshes.items():
        tag = {FUR: "", FUR_DARK: "dark", FUR_LIGHT: "light"}[role]
        if tag == "dark":
            PIECES[f"{gid}-pad_dark_{suffix}"][0].extend(m)
        else:
            put(f"{gid}-pad{'_' + tag if tag else ''}_{suffix}", m, role, part)


def thong(gid, y, half, z, toggle=True, cord_role="darkleather", toggle_role="wood"):
    """A cord across the open throat of a mantle, from one side of its opening to the other (Roblox height `y`,
    `half` = half the span, `z` = Roblox z in front of the chest), sagging a little, with a toggle in the middle."""
    import face_kit as fk

    m = Mesh()
    yb, zb = y, -z  # Blender z = Roblox y, Blender y = -Roblox z
    for s0 in (-1, 1):
        pts = hair_spline([(s0 * half, zb, yb + 0.02), (s0 * half * 0.55, zb + 0.015, yb - 0.035),
                           (s0 * 0.07, zb + 0.02, yb - 0.05)], 12)
        ups = [(0.0, 1.0, 0.0)] * len(pts)
        m.extend(fk.loft_up(pts, 0.022, 0.016, ups, ring=6, twist=1.5))
    put(f"{gid}-thong", m, cord_role)
    if toggle:
        t = Mesh()
        pts = [(-0.11, zb + 0.035, yb - 0.05), (0.0, zb + 0.045, yb - 0.055), (0.11, zb + 0.035, yb - 0.05)]
        pts = hair_spline(pts, 8)
        ups = [(0.0, 1.0, 0.0)] * len(pts)
        t.extend(fk.loft_up(pts, lambda k: 0.03 * (0.75 + 0.25 * math.sin(math.pi * k)), 0.028, ups, ring=8))
        put(f"{gid}-toggle", t, toggle_role)


# the hunter's wolf pelt over kit_hunter_fur: its quiver and arrows on the back stay free (kits_boxes 2026-12-09)
WOLF_AVOID = (
    rb_box((-0.48, -0.59, 0.69), (0.76, 1.31, 1.21)),  # hf_quiver
    rb_box((-0.59, 1.12, 0.77), (-0.12, 1.77, 1.13)),  # hf_arrow1..5, hf_fletch1..5
)


def wolf():
    pelt("fur_wolf", seed=11, avoid=WOLF_AVOID)
    for side in (1, -1):
        arm_pads("fur_wolf", 11, side)
    thong("fur_wolf", y=1.06, half=0.3, z=-0.9)


def berserk():
    """The berserker's bear fur over kit_warrior_berserk: bigger and shaggier, its chest short of the leather harness
    (its top at 1.19), its own arm pads (wb_furpad) kept."""
    pelt("fur_berserk", seed=23, open_front=24.0, lengths=(0.34, 0.72, 1.15), count=30, ruff=0.3, shaggy=1.4,
         bulk=0.1, width=0.17, depth=0.13, clump=0.42, light=0.1)
    thong("fur_berserk", y=1.25, half=0.3, z=-0.92, toggle_role="dark")


def mail():
    """The fur collar of kit_warrior_mail (it was a flat, even band, Studio review 2026-12-09): a short ring of fur round
    the neck over the mail's shoulders, short over the chest (the tabard's top at 1.21), down to the spaulders' inner
    edge (x 0.84) at the sides, a little longer down the back; low under the chin like the others."""
    pelt("fur_mail", seed=37, open_front=12.0, lengths=(0.42, 0.46, 0.62), count=26, ruff=0.28, shaggy=1.1,
         bulk=0.09, width=0.17, depth=0.13, clump=0.36, light=0.14)


def tube_along(path, radius, ring=8):
    """A round tube of `radius` along an open polyline (a rolled hem), its ends closed."""
    m = Mesh()
    n = len(path)
    rings = []
    for k, p in enumerate(path):
        t = norm(sub(path[min(n - 1, k + 1)], path[max(0, k - 1)]))
        a = norm((-t[1], t[0], 0.0)) if abs(t[2]) < 0.95 else (1.0, 0.0, 0.0)
        b = norm((t[1] * a[2] - t[2] * a[1], t[2] * a[0] - t[0] * a[2], t[0] * a[1] - t[1] * a[0]))
        r = radius(k / (n - 1)) if callable(radius) else radius
        rings.append([m.add(add(add(p, a, r * math.cos(2 * math.pi * i / ring)), b, r * math.sin(2 * math.pi * i / ring)))
                      for i in range(ring)])
    for r0, r1 in zip(rings, rings[1:]):
        for i in range(ring):
            j = (i + 1) % ring
            m.face(r0[i], r0[j], r1[j], r1[i])
    for ends, flip in ((rings[0], True), (rings[-1], False)):
        c = m.add(tuple(sum(m.verts[i][k] for i in ends) / ring for k in range(3)))
        for i in range(ring):
            j = (i + 1) % ring
            m.face(c, ends[j], ends[i]) if flip else m.face(c, ends[i], ends[j])
    return m


# ---------------------------------------------------------------------------------------------------------------
# robes that part like trousers in the walk (Studio review 2026-12-09): every robe kit models its skirt as tubes round
# each leg (the kit scripts' flap(): a superellipse ring, n 3, about x +-0.5, half sizes growing to the hem, shifted out
# a little at the bottom, solidified 0.035 outwards), so a stride opens the robe between the legs, and standing the two
# tubes meet in a dark crease down the middle. The robe core fills it: the skirt's middle on the LowerTorso (it stays
# put while the legs swing through it), a flat-fronted superellipse just inside the tubes, so that standing only the
# crease fills, and in the walk it shows where the legs part. Its hem band, piping and underskirt line up with the
# legs'. Measured on the kits' GLBs (Studio session, kits_boxes 2026-12-09): (Roblox y, tube half size, tube centre x).

CLERIC_SKIRT = {  # kit_cleric and its variants (oracle, warden), pilgrim, templar, npc_dress, npc_monk
    "body": [(-0.61, 0.700, 0.500), (-0.70, 0.705, 0.505), (-0.85, 0.715, 0.515), (-1.00, 0.730, 0.520),
             (-1.15, 0.740, 0.520), (-1.30, 0.750, 0.530), (-1.45, 0.765, 0.535), (-1.60, 0.775, 0.545),
             (-1.75, 0.790, 0.550), (-1.90, 0.805, 0.555), (-2.05, 0.825, 0.505), (-2.20, 0.845, 0.515),
             (-2.35, 0.860, 0.520), (-2.50, 0.875, 0.525), (-2.65, 0.890, 0.530), (-2.80, 0.905, 0.535),
             (-2.95, 0.925, 0.545), (-3.10, 0.940, 0.550), (-3.25, 0.955, 0.555), (-3.40, 0.960, 0.560)],
    "hem": (-3.29, -3.47, 1.00, 0.98, 0.53),  # top, bottom, half width, half depth, centre x
    "pipe": (-3.20, 0.04),  # the gold piping's height and its band's height
    "under": (-3.46, -3.54, 0.95, 0.95, 0.56),
    "knee": ((-1.99, 0.79, 0.555), (-1.93, 0.785, 0.50)),  # the thigh tube's bottom, the shin tube's top
}
MAGE_SKIRT = {  # kit_mage and its variants (druid, warlock), arcane, scholar, npc_shaman
    "body": [(-0.61, 0.700, 0.500), (-0.70, 0.705, 0.505), (-0.85, 0.710, 0.510), (-1.00, 0.725, 0.515),
             (-1.15, 0.730, 0.520), (-1.30, 0.745, 0.525), (-1.45, 0.750, 0.530), (-1.60, 0.765, 0.535),
             (-1.75, 0.770, 0.540), (-1.90, 0.785, 0.545), (-2.05, 0.805, 0.505), (-2.20, 0.820, 0.510),
             (-2.35, 0.835, 0.515), (-2.50, 0.850, 0.520), (-2.65, 0.865, 0.525), (-2.80, 0.880, 0.530),
             (-2.95, 0.893, 0.537), (-3.10, 0.906, 0.543), (-3.25, 0.920, 0.550)],
    "hem": (-3.25, -3.35, 0.93, 0.91, 0.53),
    "pipe": (-3.08, 0.04),
    "under": (-3.33, -3.42, 0.91, 0.91, 0.56),
    "knee": ((-1.99, 0.77, 0.545), (-1.93, 0.765, 0.50)),
}
CORE_IN = 0.03  # the core's front and back this far inside the tubes' (fills the crease, stays off the tubes)
CORE_SIDE = 0.08  # its sides this far inside the tubes' outer sides
CORE_N = 4.0  # its section: a superellipse flatter than the tubes' (n 3) across the front


def superellipse(cy, ax, az, cz, n_pts, n=CORE_N):
    """n_pts points (Blender x, y at height cz) round a superellipse about (0, cy) with half sizes ax (across) and az
    (front to back), starting at the front, the faces of the tube they make looking out."""
    pts = []
    for i in range(n_pts):
        t = 2 * math.pi * i / n_pts
        s, c = math.sin(t), math.cos(t)
        pts.append((ax * math.copysign(abs(s) ** (2 / n), s), cy + az * math.copysign(abs(c) ** (2 / n), c), cz))
    return pts


def tube(rings, close_top=False, inner=None):
    """Quads between consecutive closed rings (top to bottom, the same count each, outward faces); `inner` rings (bottom
    to top) become the inside wall, joined under the last ring and over the first (a band's thickness); `close_top`
    fans the first ring shut."""
    m = Mesh()
    n = len(rings[0])
    idx = [[m.add(p) for p in ring] for ring in rings]

    def band(r0, r1):
        for i in range(n):
            j = (i + 1) % n
            m.face(r0[i], r0[j], r1[j], r1[i])

    for r0, r1 in zip(idx, idx[1:]):
        band(r0, r1)
    if inner:
        inn = [[m.add(p) for p in ring] for ring in inner]
        band(idx[-1], inn[0])
        for r0, r1 in zip(inn, inn[1:]):
            band(r0, r1)
        band(inn[-1], idx[0])  # the top lip back to the outside
    if close_top:
        top = rings[0]
        c = m.add((sum(p[0] for p in top) / n, sum(p[1] for p in top) / n, top[0][2]))
        for i in range(n):
            m.face(c, idx[0][(i + 1) % n], idx[0][i])
    return m


FOOT_LOW = -3.45  # the block foot's sole (Data/ClassKits.REST)


def disc(cx, ax, az, y, down=True, low=None, flat=0.86):
    """A flat superellipse (n 3, a leg tube's section) about (cx, 0) at Roblox height y, facing down or up; `low`
    sinks its middle (out to `flat` of its size) to that height: a shallow bowl round a foot that reaches lower."""
    m = Mesh()
    rim = [m.add((cx + p[0], p[1], y)) for p in superellipse(0.0, ax, az, y, 48, n=3.0)]
    if low is None:
        ring, mid = rim, y
    else:
        ring = [m.add((cx + p[0], p[1], low)) for p in superellipse(0.0, ax * flat, az * flat, low, 48, n=3.0)]
        mid = low
        for i in range(len(rim)):
            j = (i + 1) % len(rim)
            m.face(ring[i], rim[i], rim[j], ring[j]) if down else m.face(ring[i], ring[j], rim[j], rim[i])
    centre = m.add((cx, 0.0, mid))
    for i in range(len(ring)):
        j = (i + 1) % len(ring)
        m.face(centre, ring[i], ring[j]) if down else m.face(centre, ring[j], ring[i])
    return m


def body_at(skirt, y):
    """The tubes' half size and centre x at Roblox height y (the measured rows, interpolated, clamped)."""
    rows = skirt["body"]
    if y >= rows[0][0]:
        return rows[0][1:]
    for (y0, a0, c0), (y1, a1, c1) in zip(rows, rows[1:]):
        if y1 <= y <= y0:
            t = (y0 - y) / (y0 - y1)
            return lerp(a0, a1, t), lerp(c0, c1, t)
    return rows[-1][1:]


def band_rings(y0, y1, ax, az, n_pts, inset=0.012, steps=3):
    """A band's rings: its outside from y0 down to y1, then (bottom to top) its inside `inset` in, up to y0."""
    out = [superellipse(0.0, ax, az, lerp(y0, y1, k / steps), n_pts) for k in range(steps + 1)]
    inn = [superellipse(0.0, ax - inset, az - inset, lerp(y1, y0, k / steps), n_pts) for k in range(steps + 1)]
    return out, inn


def robe_core(gid, skirt, body_role="cloth2", hem_role="cloth", pipe_role="gold", under_role="cloth3", n_pts=72):
    """The robe core of a kit whose skirt is `skirt` (CLERIC_SKIRT, MAGE_SKIRT), in the kit's colour roles (the leg
    pieces': the skirt cloth2, its hem cloth, the piping gold, the underskirt cloth3); pipe_role None = no piping."""
    hem_top, hem_low, hax, haz, hc = skirt["hem"]
    top = skirt["body"][0][0]
    # the body: from under the belt to inside the hem band
    rings = []
    y = top
    while y > hem_top - 0.06:
        a, c = body_at(skirt, y)
        rings.append(superellipse(0.0, c + a - CORE_SIDE, a - CORE_IN, y, n_pts))
        y -= 0.075
    put(f"{gid}-core", tube(rings, close_top=True), body_role, "LowerTorso")
    # the hem band, a little proud of the body like the legs' bands
    out, inn = band_rings(hem_top, hem_low, hc + hax - CORE_SIDE, haz - CORE_IN, n_pts)
    put(f"{gid}-hem", tube(out, inner=inn), hem_role, "LowerTorso")
    # the underskirt peeking under the hem
    u_top, u_low, uax, uaz, uc = skirt["under"]
    out, inn = band_rings(u_top + 0.02, u_low, uc + uax - CORE_SIDE, uaz - CORE_IN, n_pts, inset=0.02)
    put(f"{gid}-under", tube(out, inner=inn), under_role, "LowerTorso")
    # caps in the leg tubes' open ends (the robe's lining): a stride lifts a tube's hem and bends the knee open, and
    # the leg would show inside a hollow pipe. Standing they are inside the tubes or under the ground.
    (ky, ka, kc), (sy, sa, sc) = skirt["knee"]
    for side, S in ((1, "R"), (-1, "L")):
        leg = "Right" if side > 0 else "Left"
        rim = u_low + 0.012
        put(f"{gid}-cap_{S}", disc(side * uc, uax - 0.02, uaz - 0.02, rim, down=True,
                                   low=FOOT_LOW - 0.012 if rim > FOOT_LOW - 0.012 else None), "lining", leg + "LowerLeg")
        put(f"{gid}-knee_{S}", disc(side * kc, ka, ka, ky, down=True), "lining", leg + "UpperLeg")
        put(f"{gid}-shin_{S}", disc(side * sc, sa, sa, sy, down=False), "lining", leg + "LowerLeg")
    # the piping: a thin band on the body, in line with the legs' rings
    if pipe_role:
        py, ph = skirt["pipe"]
        a, c = body_at(skirt, py)
        out, inn = band_rings(py + ph / 2, py - ph / 2, c + a - CORE_SIDE + 0.008, a - CORE_IN + 0.008, n_pts,
                              inset=0.016, steps=1)
        put(f"{gid}-pipe", tube(out, inner=inn), pipe_role, "LowerTorso")


def robe_cleric():
    robe_core("robe_cleric", CLERIC_SKIRT)


def robe_plain():
    """npc_dress and npc_monk: the cleric's skirt without the gold piping."""
    robe_core("robe_plain", CLERIC_SKIRT, pipe_role=None)


def robe_mage():
    robe_core("robe_mage", MAGE_SKIRT)


# ---------------------------------------------------------------------------------------------------------------
# the pilgrim's shoulder cape and thrown-back hood (Studio review 2026-12-09: the kit's mantle rose round the lower head
# like a plate the head sat on, 4.5 studs wide and flat; its hood was one flat board on the back). Measured on
# kit_cleric_pilgrim (Studio session, round 7): tunic x +-1.14, z +-0.66, top 1.37; the old mantle x +-2.26, y 0.78..1.64
# (and FIT drop .09), up to 0.56 x 0.46 round the head at its top; hood y 0.36..1.61 at z 0.97..1.23; the satchel strap
# rises to y 1.59 over the right shoulder (squashed under the new cape by ClassKits.FIT); shoulder pads y 1.01..1.37
# (hidden: the cape covers them). Coordinates below are Roblox's kit frame (x right, y up, z back), `rb` turns them.


def rb(x, y, z):
    """Roblox kit frame (x right, y up, z back) -> Blender (x right, y forward, z up)."""
    return (x, -z, y)


def se(u, n):
    return math.copysign(abs(u) ** (2 / n), u)


class Cape:
    """A cape round the neck: superellipse sections (n `n`) along a profile from the neck ring (s 0) over the shoulders
    down to the hem (s 1): `top` from the neck ring (A half width, B half depth, Y height) to where the shoulders round
    off, a quarter-ellipse `roll` down to the wall, the `wall` to the hem. `back_drop` lets the back hang lower, `dip`
    lowers the neck ring in front, `fold` (amplitude, waves round) ripples the wall more towards the hem."""

    def __init__(self, neck, shoulder, wall_top, hem, n=2.6, back_drop=0.08, dip=0.035, fold=(0.04, 11), seed=3):
        self.n, self.back_drop, self.dip = n, back_drop, dip
        rnd = random.Random(seed)
        self.fold_amp, self.fold_k = fold
        self.phase = (rnd.uniform(0, 2 * math.pi), rnd.uniform(0, 2 * math.pi))
        pts = []  # (A, B, Y) along the profile, dense
        for k in range(41):
            pts.append(tuple(lerp(neck[i], shoulder[i], k / 40) for i in range(3)))
        for k in range(1, 41):
            ph = math.pi / 2 * k / 40
            pts.append((lerp(shoulder[0], wall_top[0], math.sin(ph)), lerp(shoulder[1], wall_top[1], math.sin(ph)),
                        lerp(wall_top[2], shoulder[2], math.cos(ph))))
        for k in range(1, 41):
            pts.append(tuple(lerp(wall_top[i], hem[i], k / 40) for i in range(3)))
        # arc length in the (radius, height) plane, the radius taken as the mean of A and B
        acc = [0.0]
        for p, q in zip(pts, pts[1:]):
            acc.append(acc[-1] + math.hypot((q[0] + q[1] - p[0] - p[1]) / 2, q[2] - p[2]))
        self.prof = [(a / acc[-1], *p) for a, p in zip(acc, pts)]
        self.s_wall = next(t for t, *_ in self.prof if _[2] <= wall_top[2] + 1e-9)
        self.hem_y = hem[2]

    def at(self, s):
        """(A, B, Y) at profile parameter s; past 1 the wall goes on straight down."""
        prof = self.prof
        if s >= 1.0:
            (s0, a0, b0, y0), (s1, a1, b1, y1) = prof[-2], prof[-1]
            return a1, b1, y1 - (y0 - y1) / (s1 - s0) * (s - 1.0)
        lo, hi = 0, len(prof) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if prof[mid][0] <= s:
                lo = mid
            else:
                hi = mid
        (s0, *p0), (s1, *p1) = prof[lo], prof[hi]
        t = (s - s0) / (s1 - s0) if s1 > s0 else 0.0
        return tuple(lerp(p0[i], p1[i], t) for i in range(3))

    def raw(self, s, th):
        """The surface point (Roblox axes) at profile s and angle th (0 in front, pi/2 at +x)."""
        a, b, y = self.at(s)
        down = smooth(max(0.0, min(1.0, (s - self.s_wall) / max(1e-6, 1.0 - self.s_wall))))
        wave = (0.65 * math.sin(self.fold_k * th + self.phase[0])
                + 0.35 * math.sin((self.fold_k + 6) * th + self.phase[1]))
        f = 1.0 + self.fold_amp * down * wave
        x = a * f * se(math.sin(th), self.n)
        z = -b * f * se(math.cos(th), self.n)
        y -= self.back_drop * down * (1 - math.cos(th)) / 2  # the back hangs lower than the front
        y += 0.03 * down ** 2 * wave  # the hem rises a little on every fold
        y -= self.dip * max(0.0, math.cos(th)) ** 2 * (1 - smooth(min(1.0, s / 0.12)))  # the neck ring dips in front
        return (x, y, z)

    def normal(self, s, th):
        e = 1e-4
        p0, p1 = self.raw(s, th - e), self.raw(s, th + e)
        q0, q1 = self.raw(max(0.0, s - e), th), self.raw(s + e, th)
        dt = sub(p1, p0)
        ds = sub(q1, q0)
        # Roblox axes: the angle runs clockwise round the down direction, the profile runs down/out: dt x ds is out
        return norm((dt[1] * ds[2] - dt[2] * ds[1], dt[2] * ds[0] - dt[0] * ds[2], dt[0] * ds[1] - dt[1] * ds[0]))

    def point(self, s, th, off=0.0):
        p = self.raw(s, th)
        return add(p, self.normal(s, th), off) if off else p

    def s_at_height(self, y):
        """The profile parameter on the wall where the (front, unfolded) height is y."""
        lo, hi = self.s_wall, 1.3
        for _ in range(50):
            mid = (lo + hi) / 2
            if self.at(mid)[2] > y:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2

    def theta_at_x(self, s, x, back=True):
        """The angle on the back (or front) half where the unfolded section reaches x."""
        a = self.at(s)[0]
        u = max(-1.0, min(1.0, x / a))
        sn = math.copysign(abs(u) ** (self.n / 2), u)
        th = math.asin(max(-1.0, min(1.0, sn)))
        return math.pi - th if back else th


def rings_mesh(rings, closed_ring=True):
    """Quads between rows of points (Blender axes; rows in order, the same count each); `closed_ring` joins each row's
    last point to its first. Which side looks out follows hg's rule: check it with hg.outward / the audit."""
    m = Mesh()
    idx = [[m.add(p) for p in row] for row in rings]
    n = len(rings[0])
    for r0, r1 in zip(idx, idx[1:]):
        for i in range(n if closed_ring else n - 1):
            j = (i + 1) % n
            m.face(r0[i], r0[j], r1[j], r1[i])
    return m


def shell(top, bot):
    """A closed slab between two grids of the same shape (rows x columns, Blender axes), turned to look out."""
    m = Mesh()
    t = [[m.add(p) for p in row] for row in top]
    b = [[m.add(p) for p in row] for row in bot]
    rows, cols = len(top), len(top[0])
    for i in range(rows - 1):
        for k in range(cols - 1):
            m.face(t[i][k], t[i][k + 1], t[i + 1][k + 1], t[i + 1][k])
            m.face(b[i][k], b[i + 1][k], b[i + 1][k + 1], b[i][k + 1])
    for i in range(rows - 1):
        m.face(t[i][0], t[i + 1][0], b[i + 1][0], b[i][0])
        m.face(t[i][-1], b[i][-1], b[i + 1][-1], t[i + 1][-1])
    for k in range(cols - 1):
        m.face(t[0][k], b[0][k], b[0][k + 1], t[0][k + 1])
        m.face(t[-1][k], t[-1][k + 1], b[-1][k + 1], b[-1][k])
    return hg.outward(m)


def dome(c, nrm, r, h, seg=14, rows=4):
    """A low dome (a stud, a button, a clasp's boss) of radius r and height h on the point c (Roblox axes), facing nrm,
    with a flat back."""
    nrm = norm(nrm)
    helper = (0.0, 1.0, 0.0) if abs(nrm[1]) < 0.9 else (1.0, 0.0, 0.0)
    u = norm((helper[1] * nrm[2] - helper[2] * nrm[1], helper[2] * nrm[0] - helper[0] * nrm[2],
              helper[0] * nrm[1] - helper[1] * nrm[0]))
    v = (nrm[1] * u[2] - nrm[2] * u[1], nrm[2] * u[0] - nrm[0] * u[2], nrm[0] * u[1] - nrm[1] * u[0])
    m = Mesh()
    ring_ids = []
    for j in range(rows):
        ph = (math.pi / 2) * j / rows
        rr, hh = r * math.cos(ph), h * math.sin(ph)
        ring_ids.append([m.add(rb(*add(add(add(c, u, rr * math.cos(2 * math.pi * i / seg)), v,
                                           rr * math.sin(2 * math.pi * i / seg)), nrm, hh))) for i in range(seg)])
    apex = m.add(rb(*add(c, nrm, h)))
    base = m.add(rb(*c))
    for r0, r1 in zip(ring_ids, ring_ids[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            m.face(r0[i], r0[j], r1[j], r1[i])
    for i in range(seg):
        j = (i + 1) % seg
        m.face(ring_ids[-1][i], ring_ids[-1][j], apex)
        m.face(ring_ids[0][j], ring_ids[0][i], base)
    return hg.outward(m)


# a bell to the elbows; flat over the shoulders out to the arms' outer faces (x 2), so that its rounded edge (n 3.5)
# clears the arms' top corners (x 2, z +-0.5, y 1.245); the back's hem just over the bedroll (y 0.23)
PILGRIM_CAPE = dict(neck=(0.66, 0.60, 1.44), shoulder=(2.0, 0.72, 1.38), wall_top=(2.24, 0.9, 0.98),
                    hem=(2.38, 1.02, 0.35), n=3.5, back_drop=0.05, fold=(0.06, 9))


def mantle_pilgrim(gid="mantle_pilgrim", n_th=88):
    """The pilgrim's cape (cloth3, as the kit's mantle) with its lining, hem band and gold studs, a front placket with
    buttons and a clasp at the throat, and the hood thrown back over it: a rolled rim round the back of the neck and the
    hood lying on the cape's back with a few soft folds, its point just past the hem."""
    cape = Cape(**PILGRIM_CAPE)
    ths = [2 * math.pi * i / n_th for i in range(n_th)]
    s_band = cape.s_at_height(cape.hem_y + 0.075)
    # the cape: denser over the shoulders' roll, where it bends
    s_out = [0.0, 0.03, 0.07, 0.12, 0.17, 0.22, 0.27, 0.31, 0.35, 0.39, 0.43, 0.47, 0.51, 0.55, 0.59]
    s_out = [s for s in s_out if s < cape.s_wall - 0.01] + [cape.s_wall + (s_band - cape.s_wall) * k / 9
                                                             for k in range(10)] + [1.0]
    put(f"{gid}-cape", rings_mesh([[rb(*cape.point(s, th)) for th in ths] for s in s_out]), "cloth3")
    # the lining: the same shape 0.035 in, looking at the body (rows from the hem up)
    s_in = [0.0, 0.08, 0.18, 0.3, 0.42, 0.52, cape.s_wall, (cape.s_wall + 1) / 2, 1.0]
    put(f"{gid}-lining", rings_mesh([[rb(*cape.point(s, th, -0.035)) for th in ths] for s in reversed(s_in)]),
        "lining")
    # the hem band: 0.075 up the outside, under the edge, up the inside
    band_s = [s_band + (1.0 - s_band) * k / 3 for k in range(4)]
    outer = [[rb(*cape.point(s, th, 0.012)) for th in ths] for s in band_s] + \
            [[rb(*add(cape.point(1.0, th, 0.012), (0.0, -0.022, 0.0))) for th in ths]]
    inner = [[rb(*add(cape.point(1.0, th, -0.047), (0.0, -0.022, 0.0))) for th in ths]] + \
            [[rb(*cape.point(s, th, -0.047)) for th in ths] for s in reversed(band_s)]
    rings = [[rb(*cape.point(s, th)) for th in ths] for s in band_s]
    del rings
    put(f"{gid}-trim", tube(outer, inner=inner), "cloth")
    # gold: studs round the band (not on the placket), buttons down the placket, the clasp at the throat
    gold = Mesh()
    s_mid = (s_band + 1.0) / 2
    for k in range(20):
        th = 2 * math.pi * (k + 0.5) / 20
        gold.extend(dome(cape.point(s_mid, th, 0.03), cape.normal(s_mid, th), 0.034, 0.022, seg=10, rows=3))
    for y in (0.98, 0.8, 0.62, 0.44):
        s = cape.s_at_height(y)
        gold.extend(dome(cape.point(s, 0.0, 0.032), cape.normal(s, 0.0), 0.04, 0.028, seg=12, rows=3))
    s_cl = 0.1
    chain = []
    for side in (-1, 1):
        th = side * 0.2
        gold.extend(dome(cape.point(s_cl, th, 0.012), cape.normal(s_cl, th), 0.075, 0.03, seg=16, rows=4))
    for k in range(9):
        t = k / 8
        th = lerp(-0.2, 0.2, t)
        p = cape.point(s_cl, th, 0.035)
        chain.append(rb(*add(p, (0.0, -0.05 * math.sin(math.pi * t), 0.0))))
    gold.extend(tube_along(chain, 0.012, ring=6))
    put(f"{gid}-gold", gold, "gold")
    # the placket: a strip down the front from the clasp to the band
    rows = [cape.s_at_height(y) for y in (1.0, 0.85, 0.7, 0.55, 0.42)] + [s_band]
    rows = [0.1, 0.16, 0.22] + [s for s in rows if s > 0.22]
    cols = [-0.07, -0.035, 0.0, 0.035, 0.07]

    def grid(off):
        return [[rb(*cape.point(s, cape.theta_at_x(s, x, back=False), off)) for x in cols] for s in rows]

    put(f"{gid}-placket", shell(grid(0.018), grid(0.004)), "cloth")
    hood_back(gid, cape)


def hood_back(gid, cape, n_u=30):
    """The hood thrown back: its rolled rim round the back of the neck from side to side, on the cape's top, and the
    hood lying down the cape's back (over its shoulders' roll and wall) to a rounded point just past the hem."""
    rnd = random.Random(11)
    # the rim: just outside the neck ring, on the cape, from one side round the back to the other
    a0, b0, y0 = cape.at(0.0)
    path = []
    for i in range(29):
        ph = math.radians(lerp(-84.0, 84.0, i / 28))  # 0 = straight back
        th = math.pi + ph
        x, z = (a0 + 0.07) * se(math.sin(th), cape.n), -(b0 + 0.07) * se(math.cos(th), cape.n)
        path.append(rb(x, y0 + 0.05 + 0.015 * math.cos(ph) ** 2, z))
    put(f"{gid}-rim", tube_along(path, lambda t: 0.06 + 0.025 * math.sin(math.pi * t) ** 0.7, ring=10), "cloth")
    # the hood: rows from under the rim down the back; each a lens across it, flat on the cape, bulging out
    # rows evenly spaced along the back itself (the profile's s runs fast there: the back's share of the top is short)
    s0, s1 = 0.02, cape.s_at_height(0.5)
    dense = [lerp(s0, s1, k / 400) for k in range(401)]
    acc = [0.0]
    for a, b in zip(dense, dense[1:]):
        acc.append(acc[-1] + math.dist(cape.raw(a, math.pi), cape.raw(b, math.pi)))

    def s_along(v):
        goal = v * acc[-1]
        k = next((i for i, d in enumerate(acc) if d >= goal), len(acc) - 1)
        if k == 0:
            return dense[0]
        t = (goal - acc[k - 1]) / max(1e-9, acc[k] - acc[k - 1])
        return lerp(dense[k - 1], dense[k], t)

    w_prof = [(0.0, 0.6), (0.2, 0.76), (0.48, 0.7), (0.72, 0.48), (0.89, 0.24), (1.0, 0.03)]
    d_prof = [(0.0, 0.06), (0.12, 0.16), (0.3, 0.22), (0.5, 0.19), (0.72, 0.12), (0.9, 0.06), (1.0, 0.02)]

    def prof(tab, v):
        for (v0, a), (v1, b) in zip(tab, tab[1:]):
            if v0 <= v <= v1:
                return lerp(a, b, smooth((v - v0) / (v1 - v0)))
        return tab[-1][1]

    folds = [(rnd.uniform(-0.75, 0.75), rnd.uniform(0.12, 0.2), rnd.uniform(0.35, 0.8)) for _ in range(4)]
    rows = []
    for k in range(25):
        v = k / 24
        s = s_along(v)
        w, d = prof(w_prof, v), prof(d_prof, v)
        outer, inner = [], []
        for i in range(n_u):
            u = lerp(1.0, -1.0, i / (n_u - 1))  # the outside from +x to -x
            th = cape.theta_at_x(s, w * u)
            fold = 1.0 + sum(a * math.exp(-((u - c) / wid) ** 2) for c, wid, a in folds) * 0.35 * smooth(v / 0.25)
            bulge = d * (1 - u * u) ** 0.55 * fold
            outer.append(cape.point(s, th, 0.016 + bulge))
        for i in range(1, n_u - 1):
            u = lerp(-1.0, 1.0, i / (n_u - 1))  # back along the cape from -x to +x
            inner.append(cape.point(s, cape.theta_at_x(s, w * u), 0.01))
        rows.append([rb(*p) for p in outer + inner])
    put(f"{gid}-hood", rings_mesh(rows), "cloth2")


# ---------------------------------------------------------------------------------------------------------------
# the scholar's stole and scroll case (Studio review 2026-12-09): the kit's stole was two flat boards hanging 0.15 in
# front of the tunic (x +-0.5, z -0.81..-0.84, y 1.1..-0.28) through the brooch and the pocket, and its scroll case
# crossed its own strap on the back (an X). Measured on kit_mage_scholar (round 7): tunic front z -0.66 (n 6), the wrap
# trim and its studs out to z -0.74, the gown open in front (|x| < 0.74) with its back at z 0.79, the yoke over the
# shoulders (y 1.18..1.42, its front opening x +-0.49..0.29), brooch x -0.52..-0.24 y 0.91..1.19, lens chain x
# -0.63..-0.37 at z -0.78.., pocket x 0.44..0.76 at z -0.76.., the satchel strap from the right shoulder to the left hip.


def band_along(ctrl, n=80, thick=0.018, convex=0.006):
    """A cloth band along control points (Roblox axes) [(point, normal its face looks along, width)], resampled to n
    rows: a closed slab, its face `convex` studs fuller in the middle. Returns (mesh, rows of (point, across, normal,
    width)) for things laid on it."""
    pts = resample([c[0] for c in ctrl], n)
    acc = [0.0]
    for a, b in zip(ctrl, ctrl[1:]):
        acc.append(acc[-1] + math.dist(a[0], b[0]))
    rows = []
    for k, p in enumerate(pts):
        goal = acc[-1] * k / (n - 1)
        j = min(len(ctrl) - 2, next((i for i in range(len(acc) - 1) if acc[i + 1] >= goal), len(ctrl) - 2))
        t = (goal - acc[j]) / max(1e-9, acc[j + 1] - acc[j])
        nrm = norm(mix(ctrl[j][1], ctrl[j + 1][1], smooth(t)))
        w = lerp(ctrl[j][2], ctrl[j + 1][2], smooth(t))
        tan = norm(sub(pts[min(n - 1, k + 1)], pts[max(0, k - 1)]))
        across = norm((nrm[1] * tan[2] - nrm[2] * tan[1], nrm[2] * tan[0] - nrm[0] * tan[2],
                       nrm[0] * tan[1] - nrm[1] * tan[0]))
        nrm = norm((tan[1] * across[2] - tan[2] * across[1], tan[2] * across[0] - tan[0] * across[2],
                    tan[0] * across[1] - tan[1] * across[0]))
        rows.append((p, across, nrm, w))
    us = [-1.0, -0.5, 0.0, 0.5, 1.0]
    top = [[rb(*add(add(p, a, w / 2 * u), nr, convex * (1 - u * u))) for u in us] for p, a, nr, w in rows]
    bot = [[rb(*add(add(p, a, w / 2 * u), nr, -thick)) for u in us] for p, a, nr, w in rows]
    return shell(top, bot), rows


def star(c, nrm, r, inner=0.5, depth=0.012, points=6, up=(0.0, 1.0, 0.0)):
    """A flat star (Roblox axes) on the point c, facing nrm, one point towards `up`."""
    nrm = norm(nrm)
    u = norm(sub(up, tuple(nrm[i] * dot(up, nrm) for i in range(3))))
    v = (nrm[1] * u[2] - nrm[2] * u[1], nrm[2] * u[0] - nrm[0] * u[2], nrm[0] * u[1] - nrm[1] * u[0])
    m = Mesh()
    ring_f, ring_b = [], []
    for i in range(points * 2):
        a = math.pi * i / points
        rr = r if i % 2 == 0 else r * inner
        q = add(add(c, u, rr * math.cos(a)), v, rr * math.sin(a))
        ring_f.append(m.add(rb(*add(q, nrm, depth))))
        ring_b.append(m.add(rb(*q)))
    cf, cb = m.add(rb(*add(c, nrm, depth * 1.6))), m.add(rb(*c))
    k = len(ring_f)
    for i in range(k):
        j = (i + 1) % k
        m.face(ring_f[i], ring_f[j], cf)
        m.face(ring_b[j], ring_b[i], cb)
        m.face(ring_f[j], ring_f[i], ring_b[i], ring_b[j])
    return hg.outward(m)


def cylinder(a, b, r, seg=18, caps=True):
    """A closed cylinder from a to b (Roblox axes)."""
    d = norm(sub(b, a))
    helper = (0.0, 0.0, 1.0) if abs(d[2]) < 0.9 else (1.0, 0.0, 0.0)
    u = norm((helper[1] * d[2] - helper[2] * d[1], helper[2] * d[0] - helper[0] * d[2], helper[0] * d[1] - helper[1] * d[0]))
    v = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
    m = Mesh()
    rings = []
    for end in (a, b):
        rings.append([m.add(rb(*add(add(end, u, r * math.cos(2 * math.pi * i / seg)), v,
                                     r * math.sin(2 * math.pi * i / seg)))) for i in range(seg)])
    for i in range(seg):
        j = (i + 1) % seg
        m.face(rings[0][i], rings[0][j], rings[1][j], rings[1][i])
    if caps:
        ca, cb = m.add(rb(*a)), m.add(rb(*b))
        for i in range(seg):
            j = (i + 1) % seg
            m.face(ca, rings[0][j], rings[0][i])
            m.face(cb, rings[1][i], rings[1][j])
    return hg.outward(m)


def stole_scholar(gid="stole_scholar"):
    """A stole round the back of the neck, over the shoulders beside it and down the chest, lying on the tunic just
    over the wrap trim's studs, between the lens chain and the pocket; gold piping on its edges, a star on each end and
    a gold fringe; and the scroll case upright on the left of the back, clear of the satchel strap, held by two
    bands."""
    half = [  # the right half from the back of the neck to the end: (point, face normal, width)
        ((0.0, 1.355, 0.6), (0.0, 0.55, 0.85), 0.15),
        ((0.36, 1.375, 0.535), (0.25, 0.65, 0.7), 0.15),
        ((0.635, 1.385, 0.23), (0.35, 0.9, 0.2), 0.15),
        ((0.68, 1.39, -0.1), (0.3, 0.95, -0.1), 0.155),
        ((0.57, 1.35, -0.45), (0.15, 0.75, -0.65), 0.17),
        ((0.43, 1.2, -0.69), (0.05, 0.35, -0.94), 0.19),
        ((0.36, 1.0, -0.757), (0.0, 0.05, -1.0), 0.2),
        ((0.34, 0.6, -0.76), (0.0, 0.0, -1.0), 0.205),
        ((0.335, 0.0, -0.762), (0.0, 0.0, -1.0), 0.215),
        ((0.335, -0.3, -0.764), (0.0, 0.0, -1.0), 0.225),
    ]
    left = [((-p[0], p[1], p[2]), (-q[0], q[1], q[2]), w) for p, q, w in reversed(half[1:])]
    band, rows = band_along(left + half, n=150)
    put(f"{gid}-stole", band, "cloth")
    edge = Mesh()
    for side in (-1.0, 1.0):
        pts = [rb(*add(add(p, a, (w / 2 + 0.004) * side), nr, -0.009)) for p, a, nr, w in rows]
        edge.extend(tube_along(pts, 0.011, ring=6))
    put(f"{gid}-edge", edge, "gold")
    stars = Mesh()
    for sx in (-1, 1):
        stars.extend(star((sx * 0.336, 0.28, -0.775), (0.0, 0.0, -1.0), 0.085, inner=0.45, depth=0.012))
    put(f"{gid}-stars", stars, "gold")
    for sx, S in ((-1, "L"), (1, "R")):
        fr = Mesh()
        top = (sx * 0.335, -0.3, -0.772)
        fr.extend(cylinder(add(top, (0.0, 0.02, 0.0)), add(top, (0.0, -0.05, 0.0)), 0.06, seg=14))
        for k in range(5):
            dx = (k - 2) * 0.034
            pts = [rb(top[0] + dx * (1 + 0.25 * t), -0.33 - 0.2 * t, top[2] - 0.004 - 0.01 * math.sin(math.pi * t))
                   for t in (j / 6 for j in range(7))]
            fr.extend(tube_along(pts, 0.01, ring=5))
        put(f"{gid}-tassel_{S}", fr, "gold")
    # the scroll case, upright on the left of the back (the gown's back at z 0.785), its top under the yoke
    d = norm((0.2, 1.0, 0.0))
    c = (-0.44, 0.66, 0.905)
    a, b = add(c, d, -0.42), add(c, d, 0.42)
    put(f"{gid}-case", cylinder(a, b, 0.11, seg=20), "darkleather")
    caps = Mesh()
    for end, sgn in ((a, -1), (b, 1)):
        caps.extend(cylinder(add(end, d, -0.045 * sgn), add(end, d, 0.035 * sgn), 0.125, seg=20))
    put(f"{gid}-case_caps", caps, "gold")
    bands = Mesh()
    for t in (-0.2, 0.2):
        q = add(c, d, t)
        bands.extend(cylinder(add(q, d, -0.03), add(q, d, 0.03), 0.118, seg=20))
    put(f"{gid}-case_bands", bands, "leather")
    # the strap it hangs by: from the upper band up the back to under the yoke's edge
    q = add(c, d, 0.2)
    sling = [add(q, (0.0, 0.0, 0.118)), add(add(q, d, 0.2), (0.0, 0.0, 0.112)), add(b, (0.03, 0.02, 0.10)),
             (-0.33, 1.22, 0.83), (-0.32, 1.3, 0.76)]
    put(f"{gid}-case_strap", tube_along([rb(*p) for p in resample(sling, 14)], 0.02, ring=6), "leather")


# ---------------------------------------------------------------------------------------------------------------
# the warlock's tatters (Studio round 8, 2026-12-09: the kit's ten hip strips were flat sticks 0.16 wide, rigid on the
# LowerTorso, half inside the bell sleeves, the forward leg's skirt tube passing through them in a stride; the book and
# the vials sat on them). Ragged strips instead on each thigh's robe tube (MAGE_SKIRT), moving with the leg like the
# tube: two layers (cloth3 over cloth2), from under the sash (y -0.69) round the front, the outer side and the back to
# above the knee, each strip narrowing down to one to three torn tails. Measured on kit_mage_warlock (round 8): sash
# x +-1.2 y -0.74..-0.46; tabard_f x +-0.45 z -0.87..-0.99; chains front y -0.97..-0.58; the book (left) and the vials
# (right) at the hip's side y -1.12..-0.47 (moved out 0.08 over the strips, ClassKits.FIT); the cape behind (z >= 0.77).


def tube_point(side, phi, y, lift=0.0):
    """A point on a thigh's robe tube (MAGE_SKIRT, superellipse n 3 round (side * c, 0)) at angle phi (0 at the front,
    pi/2 on the outer side, pi at the back) and Roblox height y, `lift` out along the section's normal."""
    a, c = body_at(MAGE_SKIRT, y)

    def raw(p):
        return (side * (c + a * se(math.sin(p), 3.0)), y, -a * se(math.cos(p), 3.0))

    p = raw(phi)
    if lift:
        e = 2e-3
        p0, p1 = raw(phi - e), raw(phi + e)
        tx, tz = p1[0] - p0[0], p1[2] - p0[2]
        nx, nz = tz, -tx  # perpendicular in the section's plane; the one looking away from the tube's axis
        if nx * (p[0] - side * c) + nz * p[2] < 0:
            nx, nz = -nx, -nz
        k = math.hypot(nx, nz) or 1.0
        p = (p[0] + nx / k * lift, y, p[2] + nz / k * lift)
    return p


TATTER_TOP = -0.69  # under the sash (its bottom edge at -0.74)
TATTER_ROWS = [0.0, 0.06, 0.14, 0.24, 0.35, 0.46, 0.57, 0.67, 0.76, 0.84, 0.91, 0.96, 1.0]


def tatter_strip(side, phi0, phi1, y_end, tails, rnd, lift, flare, thick, notch=0.24, taper=0.22, billow=0.012):
    """One torn strip on a thigh's tube across phi0..phi1 (at the top), down to its tails' tips at about y_end: a
    closed slab `thick` thick lying `lift` off the tube (tucked in at the top, standing off `flare` more at the tips),
    narrowing down by `taper`, its bottom cut into `tails` points with notches `notch` deep, a little fuller in the
    middle (`billow`) and its tails turned aside a little."""
    cols = 3 * tails + 1
    us = [i / (cols - 1) for i in range(cols)]
    ends = [y_end + rnd.uniform(-0.07, 0.07) for _ in range(tails)]  # each tail its own length
    twist = rnd.uniform(-0.06, 0.06)  # the tips turned aside
    wob = [rnd.uniform(-0.012, 0.012) for _ in range(len(TATTER_ROWS))]  # the side edges not quite straight
    jit = [rnd.uniform(-0.02, 0.02) for _ in range(cols)]

    def bottom(i, u):
        k = min(tails - 1, int(u * tails))
        h = abs(math.sin(math.pi * tails * u))
        cut = notch * (1 - h ** 1.4)
        if i in (0, cols - 1):
            cut = notch * 1.1
        return ends[k] + cut + jit[i] * (0.4 + h)

    mid = (phi0 + phi1) / 2
    top_g, bot_g = [], []
    for r, v in enumerate(TATTER_ROWS):
        row_t, row_b = [], []
        for i, u in enumerate(us):
            narrow = 1 - taper * v
            phi = mid + (u - 0.5) * (phi1 - phi0) * narrow + twist * v * v
            if i in (0, cols - 1):
                phi += wob[r] * (1 if i == 0 else -1)
            yb = bottom(i, u)
            y = TATTER_TOP + v * (yb - TATTER_TOP)
            tuck = smooth(v / 0.16)  # comes out from under the sash
            off = lift * tuck - 0.006 * (1 - tuck) + flare * v * v + billow * (0.4 + v) * math.sin(math.pi * u)
            t = thick * (0.45 + 0.55 * tuck)
            row_t.append(rb(*tube_point(side, phi, y, off + t / 2)))
            row_b.append(rb(*tube_point(side, phi, y, off - t / 2)))
        top_g.append(row_t)
        bot_g.append(row_b)
    return shell(top_g, bot_g)


# per strip of each leg (top angles from the front over the outer side to the back): its tails' length and count;
# the front ones shorter (a walking thigh's front), the outer side's and the back's longer, all above the knee (-1.95)
TATTER_OUTER = [(-0.18, 0.34, -1.56, 2), (0.28, 0.76, -1.70, 1), (0.70, 1.16, -1.66, 2), (1.10, 1.58, -1.84, 1),
                (1.52, 2.00, -1.78, 2), (1.94, 2.42, -1.88, 1), (2.36, 2.84, -1.80, 2), (2.78, 3.26, -1.74, 1)]
TATTER_UNDER = [(0.04, 0.54, -1.78, 1), (0.48, 0.96, -1.86, 2), (0.90, 1.36, -1.90, 1), (1.30, 1.80, -1.86, 2),
                (1.74, 2.20, -1.92, 1), (2.14, 2.62, -1.88, 2), (2.56, 3.04, -1.90, 1)]


def tatters_warlock(gid="tatters_warlock"):
    for side, S, leg, seed in ((1, "R", "RightUpperLeg", 11), (-1, "L", "LeftUpperLeg", 23)):
        rnd = random.Random(seed)
        under = Mesh()
        for k, (p0, p1, y_end, tails) in enumerate(TATTER_UNDER):
            under.extend(tatter_strip(side, p0, p1, y_end + rnd.uniform(-0.04, 0.02), tails, rnd,
                                      lift=0.022 + 0.005 * (k % 2), flare=0.03, thick=0.012, notch=0.3, taper=0.26,
                                      billow=0.006))
        put(f"{gid}-under_{S}", under, "cloth2", leg)
        outer = Mesh()
        for k, (p0, p1, y_end, tails) in enumerate(TATTER_OUTER):
            # every other strip a little further out: where neighbours overlap at the top one lies on the other
            outer.extend(tatter_strip(side, p0, p1, y_end + rnd.uniform(-0.06, 0.04), tails, rnd,
                                      lift=0.046 + 0.007 * (k % 2), flare=0.05, thick=0.014, notch=0.42, taper=0.34))
        put(f"{gid}-outer_{S}", outer, "cloth3", leg)


# ---------------------------------------------------------------------------------------------------------------
# the kit


GROUPS = {
    # the hunter's wolf pelt: a mantle over the shoulders and down the back, open at the throat
    "fur_wolf": wolf,
    # the berserker's bear fur
    "fur_berserk": berserk,
    # the chainmail warrior's fur collar
    "fur_mail": mail,
    # robe cores: the middle of a skirt the kits model round each leg (the cleric's, without its piping, the mage's)
    "robe_cleric": robe_cleric,
    "robe_plain": robe_plain,
    "robe_mage": robe_mage,
    # the pilgrim's shoulder cape with the hood thrown back over it (instead of the mantle and the hood board)
    "mantle_pilgrim": mantle_pilgrim,
    # the scholar's stole lying on the chest (instead of two boards) and the scroll case off its strap's X
    "stole_scholar": stole_scholar,
    # the warlock's torn strips on the thighs' robe tubes (instead of ten flat sticks on the hips)
    "tatters_warlock": tatters_warlock,
}


FOLDS = {}  # name -> (y, z): the fold a segment below a fold swings round (tools/kits/fold_parts.py)


def build(only=None, src=None):
    PIECES.clear()
    FOLDS.clear()
    for gid, make in GROUPS.items():
        if only is None or gid in only:
            make()
    if src:
        import fold_parts

        for name, (m, role, attach, fold) in fold_parts.fold_pieces(src).items():
            if only is None or name.split("-")[0] in only:
                PIECES[name] = (m, role, attach)
                if fold:
                    FOLDS[name] = fold


# ---------------------------------------------------------------------------------------------------------------
# Blender


MAX_PIECE_TRIS = 8500  # tools/faces/face_blend.py: the importer thins a mesh past it


def export(out_dir, src=None):
    import bpy

    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "faces"))
    import face_blend as fb

    fb.clear()
    build(src=src)
    over = [f"{n} {sum(len(f) - 2 for f in m.faces)}" for n, (m, _r, _a) in PIECES.items()
            if sum(len(f) - 2 for f in m.faces) > MAX_PIECE_TRIS]
    if over:
        raise SystemExit("pieces over the triangle budget (split them): " + ", ".join(over))
    inward = [f"{n} {hg.inward_parts(m)}" for n, (m, _r, _a) in PIECES.items() if hg.inward_parts(m)]
    if inward:
        raise SystemExit("pieces with closed parts looking inwards (Roblox shows them hollow): " + ", ".join(inward))
    for name, (m, role, attach) in PIECES.items():
        ob = fb.mesh_object(name, m, True)
        ob.data.materials.append(fb.material(f"role_{role}", (0.5, 0.45, 0.4)))
    for suffix, loc, size in (("__ref", (0, 0, 0), 1.0), ("__up", (0, 0, 2), 0.1), ("__fwd", (0, 2, 0), 0.1)):
        bpy.ops.mesh.primitive_cube_add(size=size, location=loc)
        ob = bpy.context.active_object
        ob.name = f"{KIT}{suffix}"
        ob.data.name = ob.name
    for ob in bpy.context.scene.objects:
        ob.select_set(True)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"{KIT}.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_materials="NONE", export_normals=True)
    info = {name: {"attach": attach, "role": role} for name, (m, role, attach) in PIECES.items()}
    for name, fold in FOLDS.items():
        info[name]["fold"] = [round(fold[0], 4), round(fold[1], 4)]
    with open(os.path.join(HERE, f"{KIT}.json"), "w") as f:
        json.dump(info, f, indent=1, sort_keys=True)
    tris = sum(sum(len(f) - 2 for f in m.faces) for m, _r, _a in PIECES.values())
    print("exported", path, len(PIECES), "pieces", tris, "triangles")


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    out = args[args.index("--out") + 1] if "--out" in args else os.path.join(HERE, "out")
    src = args[args.index("--src") + 1] if "--src" in args else os.path.join(os.path.dirname(os.path.dirname(HERE)),
                                                                             "art", "kits_src")
    if "--no-folds" in args:
        src = None
    elif not os.path.isdir(src):
        raise SystemExit(f"{src} missing: the class kits' GLBs for the fold groups are on the branch rc/stroje-zrodla "
                         "(git fetch origin rc/stroje-zrodla && git archive FETCH_HEAD art/kits_src | tar -x -C DIR, "
                         "then --src DIR/art/kits_src), or --no-folds to leave the fold groups out")
    export(out, src)
