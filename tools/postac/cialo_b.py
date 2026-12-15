"""Body variant B "stylised slim" (postac.cialo_b, v3): an own R15 body for the game's outfits.

Owner 2026-12-15: the block body is "za bardzo kwadratowa, boxy"; not a realistic human (looks bad on Roblox), just
slimmer. A figure like the ones of good stylised fantasy games: no muscles, no fingers (a mitten hand with a thumb
lump), no anatomy. The head is the template block head unchanged (the game's faces and hair are made for it), on a
round neck that goes 0.16 up into it.

v3 against v2 (critic 3.6): the sleeve's dome is lower and 15% narrower, its top ends on the torso's shoulder line
(v2: 0.10 above it, a puff sleeve), the shoulder pivot 0.03 further in (x 0.95); the shin 0.10 longer (ankle -1.95, soles at GROUND -2.223: height 5.36, ~4.5
heads); forearm and calf 8% thicker; a light triangle (chest 1.65 / waist 1.24 = 1.33, v2 1.26; shoulders 1.69);
body C's boot (a sole with a lip, a heel, an arch, a toe, a shaft with a turned-down cuff) instead of the flat
slipper; every loft's faces point outward (Mesh.orient; v2's limbs and LowerTorso were inside out, and Roblox draws
one side of a face) and the sleeve and trouser hems are closed inside, so nothing is see-through; the renders use
one-sided materials (back faces transparent) to show it. Under 3000 triangles without the head (v3_pomiary.json).

The base clothes are own shells, not colour bands: a T-shirt (the torso's surface, a hem lip over the trousers, short
sleeves with a hem that turns in), knee-length trousers (hem just under the knee, so the knee turns inside it) and
boots. Joint ends are domes centred on the pivot (a bent joint turns a ball inside a ball); at the elbow both parts
run straight 0.05 past the pivot before the dome, so the joint ring has flat normals on both sides and shows no seam.

API (outfit modellers import it as the base body):

    import cialo_b
    body = cialo_b.build(templates)   # adds to the current scene (lclib.clear() first if you want it empty)
    body.parts["LeftUpperArm"]        # 15 R15 parts (Roblox names), each skinned rigidly to its bone
    body.arm                          # the armature, bones named like lclib.BONES, heads at the new joints
    body.joints["LeftElbow"]          # Motor6D pivots (world Vector), Roblox joint names
    body.att["LeftGrip_Att"]          # attachment points (world Vector)
    body.pose("walk")                 # "rest" / "walk" / "reach" / "sit" (lclib.set_pose)

`body` is an lclib.Body (`.geo` = `.parts`, `.bones`, `.joint()`), so lclib functions that take a body and need only
its armature and parts (set_pose, render_preview) work with it. It has no layered-clothing cage yet (`.cage` None).

CLI: /tmp/bpyenv/bin/python -I tools/postac/cialo_b.py --templates DIR --out DIR
     [--version v3] [--no-render] writes cialo_b_v3.glb (body + armature, skinned; materials skin, shirt, trousers,
     boot, sole), v3_pomiary.json (triangles, height, shoulders, widths, signed volumes), v3_widoki.png (rest + walk
     rows) and v3_chod_zblizenie.png (walk, 3/4, side, back, from below); renders draw one side of every face.

Blender axes like lclib: +Z up, the figure faces -Y, its left is +X; 1 unit = 1 stud.
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "layered"))

import bpy  # noqa: E402,I001 (first: bpy as a module brings bmesh and mathutils)
from mathutils import Vector  # noqa: E402

import lclib  # noqa: E402

GROUND = -2.223  # soles: the hip stays where the block's is, the legs 0.22 longer (block soles -2.003; v3 shin +0.1)
SKIN, SHIRT, TROUSERS, SHOE, SOLE = "#D9B596", "#35505E", "#5E5848", "#3E2A1E", "#211A15"
SLEEVE_HEM = 1.06  # the short sleeve's hem (z)
ELBOW_R = 0.185  # the elbow ring (upper arm side; the forearm's is 0.003 wider); v3 0.178 -> 0.185 (forearm +8%)
FOREARM, CALF = 1.08, 1.08  # v3: forearm and calf 8% thicker than v2 (the hand read as a stick from 35 studs)
SLEEVE_R = 0.19  # v3: the sleeve's half width (v2 0.224, -15%)
SLEEVE_DROP = 0.10  # v3: the sleeve dome's centre under the shoulder pivot (its top 0.05 under the shoulder line)
SHOULDER_SHEAR = 1.2  # the sleeve's dome leans in by this much per unit of height above the shoulder pivot
JOINT_EXT = 0.05  # straight piece past a joint ring before the dome (flat normals at the joint)

# Motor6D pivots (studs). Left side; the right side mirrors x.
JOINTS = {
    "Root": (0.0, 0.0, 0.0),
    "Waist": (0.0, 0.0, 0.46),
    "Neck": (0.0, 0.0, 1.86),
    "LeftShoulder": (0.95, 0.0, 1.37),  # v3: 0.03 in (v2 0.98): no bump past the shoulders
    "LeftElbow": (0.96, 0.0, 0.80),
    "LeftWrist": (0.96, 0.0, 0.08),
    "LeftHip": (0.34, 0.0, -0.03),
    "LeftKnee": (0.34, 0.0, -1.02),
    "LeftAnkle": (0.34, 0.0, -1.95),  # v3: shin +0.10 (v2 -1.85)
}
for _k in list(JOINTS):
    if _k.startswith("Left"):
        x, y, z = JOINTS[_k]
        JOINTS["Right" + _k[4:]] = (-x, y, z)

# bone -> the joint at its head (the one joining it to its parent)
BONE_JOINT = {
    "Root": "Root", "HumanoidRootNode": "Root", "LowerTorso": "Root", "UpperTorso": "Waist", "Head": "Neck",
    "LeftUpperArm": "LeftShoulder", "LeftLowerArm": "LeftElbow", "LeftHand": "LeftWrist",
    "RightUpperArm": "RightShoulder", "RightLowerArm": "RightElbow", "RightHand": "RightWrist",
    "LeftUpperLeg": "LeftHip", "LeftLowerLeg": "LeftKnee", "LeftFoot": "LeftAnkle",
    "RightUpperLeg": "RightHip", "RightLowerLeg": "RightKnee", "RightFoot": "RightAnkle",
}


# ---------------------------------------------------------------------------------------------------------------
# rings and lofts


def ring(c, u, v, a, b, n, count):
    """`count` points round a superellipse (half sizes a along u, b along v, exponent n: 2 = ellipse, higher = squarer)
    centred at c; the same parameter steps for every ring, so rings of different sizes loft into one another."""
    pts = []
    for i in range(count):
        t = 2 * math.pi * i / count + math.pi / count
        ct, st = math.cos(t), math.sin(t)
        x = math.copysign(abs(ct) ** (2.0 / n), ct) * a
        y = math.copysign(abs(st) ** (2.0 / n), st) * b
        pts.append(c + u * x + v * y)
    return pts


class Mesh:
    """Points and faces of one part, with a material slot per face (0 skin, 1 shirt, 2 trousers, 3 boot, 4 sole)."""

    def __init__(self):
        self.co, self.faces, self.mat = [], [], []

    def loft(self, rings, mat, cap0=None, cap1=None):
        """Quads between the rings; cap0/cap1 = (pole point, slot) close the first/last ring with a fan.
        Returns the index of the first ring's first point (ring j starts at base + j * len(ring))."""
        n = len(rings[0])
        f0 = len(self.faces)
        base = []
        for r in rings:
            base.append(len(self.co))
            self.co.extend(r)
        mats = mat if isinstance(mat, list) else [mat] * (len(rings) - 1)
        for j in range(len(rings) - 1):
            for i in range(n):
                a, b = base[j] + i, base[j] + (i + 1) % n
                self.faces.append((a, b, base[j + 1] + (i + 1) % n, base[j + 1] + i))
                self.mat.append(mats[j])
        for cap, j, flip in ((cap0, 0, True), (cap1, len(rings) - 1, False)):
            if cap is None:
                continue
            pole, slot = cap
            pi = len(self.co)
            self.co.append(pole)
            for i in range(n):
                a, b = base[j] + i, base[j] + (i + 1) % n
                self.faces.append((b, a, pi) if flip else (a, b, pi))
                self.mat.append(slot)
        self.orient(f0)
        return base[0]

    def orient(self, f0):
        """v3: the faces from f0 on (one loft) turn outward. Roblox draws one side of a face only, and a ring order
        that runs downward (every limb) gave inward faces in v2. The sign of the loft's volume, taken round its own
        centre, says which way its faces point; a closed or nearly closed loft is all one way."""
        faces = self.faces[f0:]
        idx = sorted({i for f in faces for i in f})
        c = sum((self.co[i] for i in idx), Vector()) / len(idx)
        vol = 0.0
        for f in faces:
            p = [self.co[i] - c for i in f]
            for k in range(1, len(p) - 1):
                vol += p[0].dot(p[k].cross(p[k + 1]))
        if vol < 0:
            self.faces[f0:] = [tuple(reversed(f)) for f in faces]

    def add(self, other):
        base = len(self.co)
        self.co.extend(other.co)
        self.faces.extend(tuple(base + i for i in f) for f in other.faces)
        self.mat.extend(other.mat)

    def tris(self):
        return sum(len(f) - 2 for f in self.faces)


def limb(m, axis_pts, prof, u, v, count, dome0, dome1, mats, nd=2, nd1=None, open1=False, ext0=0.0, ext1=0.0):
    """A tube along the polyline of centres `axis_pts` (one per profile entry); prof = [(a, b, n)].
    dome0/dome1 = (centre, radius) or None: a dome of nd rings closing the first/last ring towards a pole at
    centre +- axis * radius (centred on the joint pivot: a ball end). `mats` = slot per profile segment
    (len(prof)-1). open1: the last ring stays open (a sleeve or trouser hem that turns in).
    ext0/ext1: the tube goes on straight this far past the first/last ring before its dome starts (the dome keeps
    its pole). A joint ring with a straight piece on both sides has normals square to the axis, and the joint's other
    part has the same ring, so the two parts shade as one surface: no ring at the elbow or the knee."""
    nd1 = nd if nd1 is None else nd1
    axis0 = (axis_pts[1] - axis_pts[0]).normalized()
    axis1 = (axis_pts[-1] - axis_pts[-2]).normalized()
    pts, prof = list(axis_pts), list(prof)
    if ext0:
        pts.insert(0, pts[0] - axis0 * ext0)
        prof.insert(0, prof[0])
        mats = [mats[0]] + list(mats)
    if ext1:
        pts.append(pts[-1] + axis1 * ext1)
        prof.append(prof[-1])
        mats = list(mats) + [mats[-1]]
    pre, post, rings = [], [], []
    if dome0:
        c, r = dome0
        c, r = c - axis0 * ext0, r - ext0
        a, b, n = prof[0]
        for k in range(nd, 0, -1):
            th = math.pi / 2 * k / (nd + 1)
            s = math.cos(th)
            pre.append(ring(c - axis0 * (r * math.sin(th)), u, v, a * s, b * s, max(2.0, n - 0.3 * k), count))
        dome0 = (c, r)
    for p, (a, b, n) in zip(pts, prof):
        rings.append(ring(p, u, v, a, b, n, count))
    if dome1:
        c, r = dome1
        c, r = c + axis1 * ext1, r - ext1
        a, b, n = prof[-1]
        for k in range(1, nd1 + 1):
            th = math.pi / 2 * k / (nd1 + 1)
            s = math.cos(th)
            post.append(ring(c + axis1 * (r * math.sin(th)), u, v, a * s, b * s, max(2.0, n - 0.3 * k), count))
        dome1 = (c, r)
    allr = pre + rings + post
    m_pre = [mats[0]] * len(pre)
    m_post = [mats[-1]] * len(post)
    cap0 = (dome0[0] - axis0 * dome0[1], mats[0]) if dome0 else (sum(rings[0], Vector()) / count, mats[0])
    if open1:
        # v3: the hem's inner lip is closed by a flat disk (round its centre, hidden round the arm or the shin that
        # goes through it): with one-sided faces an open tube is see-through from below
        cap1 = (sum(allr[-1], Vector()) / count, mats[-1])
    else:
        cap1 = (dome1[0] + axis1 * dome1[1], mats[-1]) if dome1 else (sum(rings[-1], Vector()) / count, mats[-1])
    m.loft(allr, m_pre + list(mats) + m_post, cap0=cap0, cap1=cap1)


X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def J(name):
    return Vector(JOINTS[name])


def down(c, zs, dx=None, dy=None):
    """Centres straight down from joint c at the heights zs (optional small x / y offsets per entry)."""
    dx = dx or [0.0] * len(zs)
    dy = dy or [0.0] * len(zs)
    return [Vector((c.x + ox, c.y + oy, z)) for z, ox, oy in zip(zs, dx, dy)]


# ---------------------------------------------------------------------------------------------------------------
# the parts (left side built, right side mirrored)


def upper_torso():
    """The shirt is the torso's surface: a hem lip at the waist that turns in over the trousers, the chest 1.6 wide,
    shoulders 1.69 that slope down into the arm (the arm's top sits under this slope), a collar flare, and the neck
    as one surface up into the head."""
    m = Mesh()
    # (z, half width, half depth, centre y, exponent)
    prof = [
        (0.37, 0.615, 0.345, 0.00, 2.3),  # hem turned in (over the trousers, hidden)
        (0.41, 0.668, 0.388, 0.00, 2.4),  # shirt hem: a lip over the trousers
        (0.62, 0.622, 0.372, 0.00, 2.3),  # waist 1.24 (v2 1.27)
        (0.95, 0.715, 0.398, -0.012, 2.35),  # v3: the chest widens higher up (a light triangle, from C)
        (1.26, 0.825, 0.412, -0.02, 2.35),  # chest 1.65 (v2 1.60): chest / waist 1.33 (v2 1.26)
        (1.47, 0.845, 0.392, -0.01, 2.35),  # shoulders 1.69 (v2 1.67)
        (1.625, 0.760, 0.350, 0.00, 2.3),  # the shoulder slope, on into the sleeve's top
        (1.745, 0.590, 0.292, 0.01, 2.2),
        (1.84, 0.420, 0.250, 0.01, 2.1),  # collar
        (1.90, 0.262, 0.222, 0.01, 2.0),  # neck: no dent under the head
        (2.10, 0.245, 0.215, 0.01, 2.0),  # neck top, 0.16 into the head (its bottom is at 1.936)
    ]
    count = 16
    rings = [ring(Vector((0, cy, z)), X, Y, a, b, n, count) for z, a, b, cy, n in prof]
    mats = [1] * 8 + [0] * 2
    m.loft(rings, mats, cap0=(Vector((0, 0, 0.36)), 1), cap1=(Vector((0, 0.01, 2.12)), 0))
    return m


def lower_torso():
    """Trousers: the hips and seat, the top hidden under the shirt."""
    m = Mesh()
    prof = [
        (0.60, 0.585, 0.330, 2.2),
        (0.42, 0.635, 0.365, 2.4),
        (0.22, 0.660, 0.385, 2.5),
        (0.04, 0.655, 0.382, 2.5),
        (-0.11, 0.565, 0.345, 2.3),
    ]
    count = 16
    rings = [ring(Vector((0, 0, z)), X, Y, a, b, n, count) for z, a, b, n in prof]
    m.loft(rings, 2, cap0=(Vector((0, 0, 0.62)), 2), cap1=(Vector((0, 0, -0.22)), 2))
    return m


ARM_N, LEG_N = 12, 12


def upper_arm():
    """A short sleeve (an own shell with a hem that turns in) over a slim skin arm; the sleeve's top is a low dome on
    the shoulder pivot that stays under the torso's shoulder slope."""
    m = Mesh()
    s, e = J("LeftShoulder"), J("LeftElbow")
    # the sleeve: a low dome (0.20 high, v1 0.265) 0.224 wide (v1 0.272), sheared in towards the neck so its top
    # runs on from the torso's shoulder slope (a deltoid line, not a ball beside the torso)
    # v3: the dome is 0.15 high on a centre 0.10 under the pivot (v2 0.20 on the pivot), sheared in 1.2 per unit, so
    # its top ends 0.05 under the torso's shoulder line (z 1.47) and its outer side runs into the torso: no puff sleeve
    sc = s - Vector((0, 0, SLEEVE_DROP))
    r = SLEEVE_R
    zs = [sc.z, s.z - 0.20, SLEEVE_HEM, SLEEVE_HEM + 0.035]
    # the hem opens a little (0.205) and turns in to 0.192, just over the skin arm: a readable hem ledge
    prof = [(r, r - 0.004, 2.2), (r - 0.001, r - 0.005, 2.2), (0.205, 0.201, 2.2), (0.192, 0.188, 2.1)]
    limb(m, down(s, zs), prof, X, Y, ARM_N, (sc, 0.15), None, [1, 1, 1], open1=True)
    for i, p in enumerate(m.co):
        if p.z > sc.z:
            m.co[i] = Vector((p.x - SHOULDER_SHEAR * (p.z - sc.z), p.y, p.z))
    # the skin arm from inside the sleeve to the elbow; its elbow ring = the forearm's elbow ring
    zs = [SLEEVE_HEM + 0.08, (SLEEVE_HEM + e.z) / 2, e.z]
    prof = [(0.188, 0.183, 2.1), (0.186, 0.182, 2.1), (ELBOW_R, ELBOW_R - 0.004, 2.1)]
    # centred on the sleeve's axis at the top (the shoulder is 0.01 further in than the elbow): v3's slimmer sleeve
    # leaves no room for that offset
    dx = s.x - e.x
    limb(m, down(e, zs, (dx, dx / 2, 0.0)), prof, X, Y, ARM_N, None, (e, ELBOW_R), [0, 0], nd1=2, ext1=JOINT_EXT)
    return m


def lower_arm():
    m = Mesh()
    e, w = J("LeftElbow"), J("LeftWrist")
    zs = [e.z, e.z - 0.18, (e.z + w.z) / 2 - 0.05, w.z]
    # the elbow ring a hair wider than the upper arm's: the forearm's short straight piece past the pivot lies over
    # the upper arm's, so the visible join is one smooth ring step of 0.003
    r = ELBOW_R + 0.003
    f = FOREARM
    prof = [(r, r - 0.004, 2.1), (0.181 * f, 0.175 * f, 2.1), (0.160 * f, 0.150 * f, 2.1), (0.138 * f, 0.128 * f, 2.1)]
    limb(m, down(e, zs), prof, X, Y, ARM_N, (e, ELBOW_R), (w, 0.14), [0, 0, 0], nd=1, nd1=1, ext0=JOINT_EXT)
    return m


def hand():
    """A mitten: flat (thin across x, wide along y), palm towards the body, a thumb lump in front."""
    m = Mesh()
    w = J("LeftWrist")
    zs = [w.z + 0.02, w.z - 0.10, w.z - 0.22, w.z - 0.33]
    pts = down(w, zs, (0, 0.005, 0.01, 0.0), (0, -0.01, -0.015, -0.015))
    prof = [(0.130, 0.150, 2.2), (0.122, 0.198, 2.6), (0.118, 0.204, 2.6), (0.108, 0.180, 2.4)]
    limb(m, pts, prof, X, Y, 10, (w, 0.13), (pts[-1], 0.10), [0, 0, 0], nd=1, nd1=2)  # nd: inside the forearm
    # thumb: from the palm side, angled down and forward
    t0 = Vector((w.x - 0.05, -0.13, w.z - 0.08))
    t1 = Vector((w.x - 0.09, -0.21, w.z - 0.20))
    d = (t1 - t0).normalized()
    u = X.cross(d).normalized()
    v = d.cross(u).normalized()
    m2 = Mesh()
    rings = [ring(t0, u, v, 0.060, 0.066, 2.0, 6), ring(t1, u, v, 0.056, 0.060, 2.0, 6)]
    m2.loft(rings, 0, cap0=(t0 - d * 0.04, 0), cap1=(t1 + d * 0.06, 0))
    m.add(m2)
    return m


def upper_leg():
    """Knee-length trousers: an own shell from the hip ball to a hem just under the knee that turns in round the
    shin, so the knee joint sits inside the hem."""
    m = Mesh()
    h, k = J("LeftHip"), J("LeftKnee")
    zs = [h.z, h.z - 0.40, k.z + 0.22, k.z - 0.07, k.z - 0.035]
    prof = [(0.305, 0.305, 2.2), (0.296, 0.296, 2.2), (0.276, 0.276, 2.2), (0.272, 0.272, 2.2),
            (0.232, 0.232, 2.1)]
    limb(m, down(h, zs, (0, 0.004, 0.0, 0.0, 0.0)), prof, X, Y, LEG_N, (h, 0.30), None, [2, 2, 2, 2], open1=True)
    return m


def lower_leg():
    m = Mesh()
    k, a = J("LeftKnee"), J("LeftAnkle")
    # v3: 0.10 longer (the ankle at -1.95) and the calf 8% thicker; the knee ring stays inside the trousers' hem
    c = CALF
    zs = [k.z, k.z - 0.26, k.z - 0.58, a.z + 0.12, a.z]
    prof = [(0.228, 0.228, 2.1), (0.238 * c, 0.248 * c, 2.1), (0.200 * c, 0.205 * c, 2.1), (0.180 * c, 0.182 * c, 2.0),
            (0.178 * c, 0.178 * c, 2.0)]
    limb(m, down(k, zs, None, (0.0, 0.02, 0.012, 0.004, 0.0)), prof, X, Y, LEG_N, (k, 0.228), (a, 0.19),
         [0, 0, 0, 0], nd=1, nd1=1)  # the ankle dome is inside the boot
    return m


# v3: the boot of body C (tools/postac/cialo_c.py v2) instead of v2's flat slipper. Lengthwise from the heel (+y) to
# the toe (-y): (y, bottom, sole top, top, half width), z from GROUND.
BOOT_SECTIONS = [
    (0.255, 0.015, 0.125, 0.27, 0.15),
    (0.215, 0.0, 0.13, 0.40, 0.205),
    (0.03, 0.0, 0.13, 0.40, 0.215),
    (-0.06, 0.045, 0.085, 0.34, 0.21),  # the arch between heel and tread
    (-0.25, 0.0, 0.06, 0.265, 0.238),
    (-0.50, 0.012, 0.068, 0.20, 0.212),
    (-0.60, 0.035, 0.085, 0.165, 0.15),
]
BOOT_TIP = (-0.645, 0.065)  # (y, z) of the toe's pole


def boot_section(cx, cy, zb, zs, zt, w):
    """13 points round a boot's cross-section (x across, z up): a flat sole with a lip (a little wider than the upper,
    so it reads as a sole), the upper rounded to the instep."""
    right = [
        (0.84 * w, zb),
        (w, zb + min(0.02, (zs - zb) * 0.4)),
        (w, zs),
        (0.9 * w, zs + 0.012),
        (0.93 * w, zs + 0.5 * (zt - zs)),
        (0.62 * w, zt - 0.12 * (zt - zs)),
    ]
    pts = list(right) + [(0.0, zt)] + [(-x, z) for x, z in reversed(right)]
    return [Vector((cx + x, cy, z)) for x, z in pts]


def is_sole(c):
    """A boot face that belongs to the sole (dark slot 4): under the lip line, higher under the heel."""
    a = J("LeftAnkle")
    under_heel = c.y - a.y > -0.01
    return c.z < GROUND + (0.128 if under_heel else 0.064)


def foot():
    """A boot (from body C): a sole with a lip, a heel block and an arch, a toe, a shaft round the ankle with a
    turned-down cuff. The shin's ankle dome goes down into the shaft."""
    m = Mesh()
    a = J("LeftAnkle")
    g = GROUND
    cx = a.x + 0.01
    rings = [boot_section(cx, a.y + y, g + zb, g + zs, g + zt, w) for y, zb, zs, zt, w in BOOT_SECTIONS]
    m.loft(rings, 3, cap0=(Vector((cx, a.y + 0.275, g + 0.13)), 3),
           cap1=(Vector((cx, a.y + BOOT_TIP[0], g + BOOT_TIP[1])), 3))
    # the shaft and its turned-down cuff, round the ankle (a decagon whose flats clear the 12-sided shin inside)
    sc = Vector((a.x, a.y + 0.025, 0))
    prof = [
        (g + 0.22, 0.215, 0.23),
        (a.z + 0.12, 0.250, 0.256),
        (a.z + 0.135, 0.280, 0.286),  # the cuff, turned down
        (a.z + 0.235, 0.287, 0.292),
        (a.z + 0.275, 0.252, 0.257),
    ]
    sh = [ring(Vector((sc.x, sc.y, z)), X, Y, hx, hy, 2.0, 10) for z, hx, hy in prof]
    m2 = Mesh()
    m2.loft(sh, 3, cap0=(Vector((sc.x, sc.y, g + 0.20)), 3), cap1=(Vector((sc.x, sc.y, a.z + 0.25)), 3))
    m.add(m2)
    for i, f in enumerate(m.faces):
        if is_sole(sum((m.co[j] for j in f), Vector()) / len(f)):
            m.mat[i] = 4
    return m


BUILDERS = {
    "UpperTorso": upper_torso, "LowerTorso": lower_torso,
    "LeftUpperArm": upper_arm, "LeftLowerArm": lower_arm, "LeftHand": hand,
    "LeftUpperLeg": upper_leg, "LeftLowerLeg": lower_leg, "LeftFoot": foot,
}


def mirrored(m):
    out = Mesh()
    out.co = [Vector((-p.x, p.y, p.z)) for p in m.co]
    out.faces = [tuple(reversed(f)) for f in m.faces]
    out.mat = list(m.mat)
    return out


# ---------------------------------------------------------------------------------------------------------------
# materials, objects, armature


def material(name, hexc, rough=0.8):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*lclib.hex_rgb(hexc), 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    mat.diffuse_color = (*lclib.hex_rgb(hexc), 1.0)
    return mat


def base_materials():
    return [material("B_Skin", SKIN, 0.6), material("B_Shirt", SHIRT, 0.9), material("B_Trousers", TROUSERS, 0.9),
            material("B_Shoe", SHOE, 0.55), material("B_Sole", SOLE, 0.55)]


def to_object(name, m, mats):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(c) for c in m.co], [], m.faces)
    me.update()
    for mt in mats:
        me.materials.append(mt)
    for poly, slot in zip(me.polygons, m.mat):
        poly.material_index = slot
        poly.use_smooth = True
    # plain smooth normals: the joint rings are flat by construction (limb's ext0/ext1), no custom normals
    return lclib.link(bpy.data.objects.new(name, me))


def head_from_template(templates):
    """The block head mesh, unchanged, from BlockyCharacter.fbx (world space)."""
    new = lclib.import_fbx(os.path.join(templates, lclib.BLOCKY))
    src = next(o for o in new if o.type == "MESH" and o.name == "Head_Geo")
    me = lclib.baked_mesh(src, "Body_Head")
    lclib.remove(new)
    return me


ATT = {
    # name: (part, offset from that part's joint or a fixed point)
    "Root_Att": Vector((0, 0, 0)),
    "WaistCenter_Att": Vector((0, 0, 0.30)), "WaistFront_Att": Vector((0, -0.39, 0.30)),
    "WaistBack_Att": Vector((0, 0.39, 0.30)),
    "BodyFront_Att": Vector((0, -0.44, 1.28)), "BodyBack_Att": Vector((0, 0.40, 1.28)),
    "Neck_Att": Vector((0, 0, 1.86)),
    "LeftCollar_Att": Vector((0.55, 0, 1.78)), "RightCollar_Att": Vector((-0.55, 0, 1.78)),
    "LeftShoulder_Att": Vector((0.88, 0, 1.50)), "RightShoulder_Att": Vector((-0.88, 0, 1.50)),
    "LeftGrip_Att": Vector((0.96, -0.01, -0.16)), "RightGrip_Att": Vector((-0.96, -0.01, -0.16)),
    "LeftFoot_Att": Vector((0.34, -0.12, GROUND)), "RightFoot_Att": Vector((-0.34, -0.12, GROUND)),
}


class BodyB(lclib.Body):
    """lclib.Body plus `.parts` (= `.geo`), `.joints`, `.att`, `.pose(name)`."""

    def __init__(self):
        super().__init__()
        self.parts = self.geo
        self.joints = {}
        self.tris = {}

    def pose(self, name):
        lclib.set_pose(self, name)


def build(templates):
    """Builds body B in the current scene; returns a BodyB."""
    body = BodyB()
    body.joints = {k: Vector(v) for k, v in JOINTS.items()}
    # bones: heads at the pivots, tails up (like the block body's bones), z axis -Y
    for bname, _ in lclib.BONES:
        h = body.joints[BONE_JOINT[bname]]
        body.bones[bname] = (h, h + Vector((0, 0, 0.5)), Vector((0, -1, 0)))
    body.arm = lclib.build_armature(body.bones, "Armature_B")
    mats = base_materials()
    for part in lclib.PARTS:
        if part == "Head":
            me = head_from_template(templates)
            me.materials.clear()
            me.materials.append(mats[0])
            for p in me.polygons:
                p.material_index = 0
            ob = lclib.link(bpy.data.objects.new("Body_Head", me))
            body.tris[part] = sum(len(p.vertices) - 2 for p in me.polygons)
        else:
            left = BUILDERS.get(part) or BUILDERS["Left" + part[5:]]
            m = left()
            if part.startswith("Right"):
                m = mirrored(m)
            ob = to_object("Body_" + part, m, mats)
            body.tris[part] = m.tris()
        lclib.skin_whole(ob, body.arm, part)
        body.geo[part] = ob
        lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
        hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
        body.part_boxes[part] = (lo, hi)
    body.att = dict(ATT)
    return body


# ---------------------------------------------------------------------------------------------------------------
# measurements and previews


def measure(geo):
    """Height, depth, the torso's shoulders, the width with the arms (all of it) and the width across the sleeves at
    the torso's shoulder line (the z of the torso's widest ring), in studs."""
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for ob in geo.values():
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            lo = Vector([min(a, b) for a, b in zip(lo, p)])
            hi = Vector([max(a, b) for a, b in zip(hi, p)])
    torso = [geo["UpperTorso"].matrix_world @ v.co for v in geo["UpperTorso"].data.vertices]
    top = max(torso, key=lambda p: abs(p.x))
    sleeves = []
    for k in ("LeftUpperArm", "RightUpperArm"):
        ob = geo[k]
        sleeves += [abs((ob.matrix_world @ v.co).x) for v in ob.data.vertices
                    if abs((ob.matrix_world @ v.co).z - top.z) < 0.04]
    # the shoulder outline: the sleeves within 0.12 under the shoulder line (where a puff sleeve would show), and the
    # widest sleeve anywhere (the arm's own width, hanging)
    top_band, widest = [], []
    for k in ("LeftUpperArm", "RightUpperArm"):
        ob = geo[k]
        for v in ob.data.vertices:
            p = ob.matrix_world @ v.co
            widest.append(abs(p.x))
            if p.z >= top.z - 0.12:
                top_band.append(abs(p.x))
    above = 0.0
    for k in ("LeftUpperArm", "RightUpperArm"):
        ob = geo[k]
        above = max(above, max((ob.matrix_world @ v.co).z for v in ob.data.vertices) - top.z)
    hz = [(geo["Head"].matrix_world @ v.co).z for v in geo["Head"].data.vertices]
    return {"heads": (hi.z - lo.z) / (max(hz) - min(hz)), "height": hi.z - lo.z, "width": hi.x - lo.x, "depth": hi.y - lo.y, "shoulders": 2 * abs(top.x),
            "shoulder_z": top.z, "sleeves_at_shoulder_line": 2 * max(sleeves + [abs(top.x)]),
            "sleeve_above_shoulder_line": above, "sleeves_under_shoulder_line": 2 * max(top_band + [abs(top.x)]),
            "sleeves_widest": 2 * max(widest)}


def volumes(geo):
    """Signed volume per part (positive: the faces point outward)."""
    out = {}
    for k, ob in geo.items():
        me = ob.data
        vol = 0.0
        for p in me.polygons:
            vs = [me.vertices[i].co for i in p.vertices]
            for i in range(1, len(vs) - 1):
                vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6
        out[k] = vol
    return out


def one_sided(geo):
    """The preview materials with back faces transparent (as Roblox draws a mesh): a face that points inward shows
    as a hole."""
    for ob in geo.values():
        me = ob.data
        for i, m in enumerate(me.materials):
            name = m.name + "_1s"
            mat = bpy.data.materials.get(name)
            if mat is None:
                c = m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value
                mat = lclib.preview_material(name, tuple(c)[:3])
                bsdf = mat.node_tree.nodes["Principled BSDF"]
                bsdf.inputs["Roughness"].default_value = m.node_tree.nodes["Principled BSDF"].inputs[
                    "Roughness"].default_value
            me.materials[i] = mat


def setup_scene(res):
    """The lclib preview look: grey-blue world, one sun, orthographic camera (scale 6.4, centre z 0.55)."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2
    sc.render.resolution_x, sc.render.resolution_y = res
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.55, 0.6, 0.68, 1)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.7
    sc.world = world
    sun = lclib.link(bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")))
    sun.data.energy = 3.2
    sun.rotation_euler = (math.radians(52), 0, math.radians(-35))
    cam = lclib.link(bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 6.4
    sc.camera = cam
    return cam


def shoot(cam, view, path, tilt=0.18, centre_z=0.55):
    sc = bpy.context.scene
    yaw = math.radians(lclib.VIEWS[view][0])
    d = Vector((math.sin(yaw), -math.cos(yaw), tilt)).normalized()
    cam.location = Vector((0, 0, centre_z)) + d * 12
    cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    from PIL import Image

    im = Image.open(path).convert("RGB")
    os.remove(path)
    return im


def sheet(rows, path, labels=None):
    from PIL import Image, ImageDraw

    w, h = rows[0][0].size
    out = Image.new("RGB", (w * max(len(r) for r in rows), h * len(rows)), (40, 40, 40))
    for j, row in enumerate(rows):
        for i, im in enumerate(row):
            out.paste(im, (i * w, j * h))
    if labels:
        d = ImageDraw.Draw(out)
        for (i, j), text in labels.items():
            d.text((i * w + 8, j * h + 6), text, fill=(25, 30, 40))
    out.save(path)
    return path


def main():
    import argparse
    import json

    ap = argparse.ArgumentParser()
    ap.add_argument("--templates", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--version", default="v3")
    ap.add_argument("--no-render", action="store_true")
    args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else None)
    os.makedirs(args.out, exist_ok=True)
    templates = args.templates.rstrip("/") + "/"
    V = args.version

    lclib.clear()
    body = build(templates)
    mb = measure(body.geo)
    vols = volumes(body.geo)
    total = sum(body.tris.values())
    print("B: sleeves 0.12 under the shoulder line %.3f, widest %.3f" % (mb["sleeves_under_shoulder_line"],
                                                                     mb["sleeves_widest"]))
    print("B: height %.3f  shoulders(torso) %.3f  sleeves at the shoulder line %.3f (sleeve above it %.3f)  "
          "width(arms) %.3f  depth %.3f" % (mb["height"], mb["shoulders"], mb["sleeves_at_shoulder_line"],
                                            mb["sleeve_above_shoulder_line"], mb["width"], mb["depth"]))
    print("B: triangles %d (head %d, 14 new parts %d)" % (total, body.tris["Head"], total - body.tris["Head"]))
    print("B: per part", body.tris)
    print("B: volumes", {k: round(v, 4) for k, v in vols.items()})
    bad = [k for k, v in vols.items() if v <= 0]
    if bad:
        raise SystemExit("inward faces in %s" % bad)
    glb = os.path.join(args.out, "cialo_b_%s.glb" % V)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in list(body.geo.values()) + [body.arm]:
        ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=True, export_animations=False)
    print("GLB %s %.0f KB" % (glb, os.path.getsize(glb) / 1024))
    rest = {k: v for k, v in body.tris.items() if k != "Head"}
    with open(os.path.join(args.out, V + "_pomiary.json"), "w", encoding="utf-8") as f:
        json.dump({
            "wersja": V,
            "trojkaty_na_czesc": body.tris,
            "trojkaty_bez_glowy": sum(rest.values()),
            "trojkaty_glowa": body.tris["Head"],
            "trojkaty_razem": total,
            "limit_bez_glowy": 3000,
            "wzrost": round(mb["height"], 3),
            "wzrost_w_glowach": round(mb["heads"], 2),
            "klatka_do_talii": round(0.825 / 0.622, 3),  # the chest / waist rings of upper_torso
            "barki_tulow": round(mb["shoulders"], 3),
            "szerokosc_z_rekawami_na_linii_barku": round(mb["sleeves_at_shoulder_line"], 3),
            "rekaw_ponad_linie_barku": round(mb["sleeve_above_shoulder_line"], 3),
            "szerokosc_z_rekawami_0_12_pod_linia_barku": round(mb["sleeves_under_shoulder_line"], 3),
            "szerokosc_rekawow_najszersza": round(mb["sleeves_widest"], 3),
            "szerokosc_z_rekami": round(mb["width"], 3),
            "glebokosc": round(mb["depth"], 3),
            "v2_dla_porownania": {"wzrost": 5.259, "szerokosc_z_rekawami_na_linii_barku": 2.165,
                                  "rekaw_ponad_linie_barku": 0.10, "klatka_do_talii": round(0.800 / 0.635, 3),
                                  "szerokosc_z_rekami": 2.398, "trojkaty_bez_glowy": 2840},
            "objetosc_czesci_dodatnia": {k: round(v, 4) for k, v in vols.items()},
            "podeszwa_z": GROUND,
            "stawy": {k: list(v) for k, v in JOINTS.items()},
        }, f, ensure_ascii=False, indent=1)
    if args.no_render:
        return

    one_sided(body.geo)  # the renders draw one side of every face, like Roblox
    cam = setup_scene((300, 440))
    views = ("front", "three", "side", "back")
    rows = []
    for pose in ("rest", "walk"):
        body.pose(pose)
        rows.append([shoot(cam, v, os.path.join(args.out, "_t.png")) for v in views])
    body.pose("rest")
    sheet(rows, os.path.join(args.out, V + "_widoki.png"))
    # walk close-up: the joints in the walk from 3/4, the side, the back and from below (into the hems), larger
    body.pose("walk")
    cam.data.ortho_scale = 4.9
    sc = bpy.context.scene
    sc.render.resolution_x, sc.render.resolution_y = 360, 500
    t = os.path.join(args.out, "_t.png")
    close = [shoot(cam, v, t, centre_z=-0.05) for v in ("three", "side", "back")]
    close.append(shoot(cam, "three", t, tilt=-0.55, centre_z=-0.05))
    sheet([close], os.path.join(args.out, V + "_chod_zblizenie.png"))
    body.pose("rest")


if __name__ == "__main__":
    main()
