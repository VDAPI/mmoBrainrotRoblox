"""Heroic champion statues, one per class, for the Champions' Square (pvp-R03).

Each statue is a hand-posed figure (unit height ~1.05 to the crown, scaled by K) built from smooth limbs and
armour lames like the kneeling iron knight of the barracks (miasto-R02 koszary, rated 100): big readable silhouette,
one dynamic gesture, class gear that reads from 40 studs. `mat` is the body material (bronze or marble), `gilt` the
accent (weapon edges, crowns, symbols). Figure faces local -Y; its right hand is on local -X.

In game: one MeshPart set per class (4 statues x 2 halls), the champion's name on the plinth plaque and the
champion's colour on the banner behind it; the class decides the statue.
"""
import math
import random
import bmesh
from mathutils import Vector, Matrix
from lib import (bm, T, R, S, I4, box, block, prism, sheet, frame, flame_drop, _paint, MAT_IDX, SHIELD)
import lib as _lib

Q = 1.7  # statues are seen up close: rounder limbs than the buildings' props


def limb(a, b, r1, r2, mat, seg=8, M=I4, smooth=True, twist=0.0):
    return _lib.limb(a, b, r1, r2, mat, seg=max(4, int(seg * Q)) if smooth else seg, M=M, smooth=smooth, twist=twist)


def ball(c, r, mat, M=I4, sc=(1, 1, 1), u=10, v=6, smooth=True):
    return _lib.ball(c, r, mat, M=M, sc=sc, u=int(u * Q), v=int(v * Q), smooth=smooth)


def cyl(c, r1, r2, h, mat, seg=12, M=I4, smooth=False, rot=None):
    return _lib.cyl(c, r1, r2, h, mat, seg=int(seg * Q) if smooth else seg, M=M, smooth=smooth, rot=rot)


def V(x, y, z):
    return Vector((x, y, z))


def robe(W, z_top, z_bot, r_top, r_bot, mat, folds=7, sway=(0.0, 0.0), stride=0.0, seg=20, rings=7, cx=0.0, cy=0.0,
         front_open=0.0):
    """Closed tube from the waist down with vertical folds that deepen to the hem; `sway` drifts the hem (wind),
    `stride` pushes the front of the hem forward (a step)."""
    rows = []
    for j in range(rings + 1):
        v = j / rings
        z = z_top + (z_bot - z_top) * v
        r = r_top + (r_bot - r_top) * (v ** 0.8)
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            f = 1.0 + (0.05 + 0.13 * v) * math.sin(a * folds + j * 0.35)
            x = cx + math.cos(a) * r * f + sway[0] * v * v
            y = cy + math.sin(a) * r * f * 0.86 + sway[1] * v * v
            if math.sin(a) < 0:  # front (-y): the stepping leg pushes the cloth forward
                y += stride * v * (-math.sin(a)) * -1.0
            ring.append(bm.verts.new(W @ V(x, y, z)))
        rows.append(ring)
    for j in range(rings):
        for i in range(seg):
            k = (i + 1) % seg
            bm.faces.new((rows[j][i], rows[j][k], rows[j + 1][k], rows[j + 1][i]))
    bm.faces.new(list(reversed(rows[0])))
    bm.faces.new(rows[-1])
    return _paint([v for r in rows for v in r], mat, smooth=True)


def cape(W, a, b, length, width, mat, wind=(0.35, 0.25), seed=0.0, n=(7, 7)):
    """Cloak hanging from the shoulder points a, b (unit coords), flowing back and to the side with the wind."""
    a, b = V(*a), V(*b)

    def P(u, v):
        base = a.lerp(b, u)
        x = base.x + (u - 0.5) * width * v * 0.9 + wind[0] * v ** 1.4
        y = base.y + 0.05 + wind[1] * v ** 1.2 + 0.035 * math.sin(u * math.pi * 6 + seed + v * 3) * (0.2 + v)
        z = base.z - length * v + 0.08 * math.sin(u * math.pi) * v * v + wind[0] * 0.25 * v * v
        return W @ V(x, y, z)

    return sheet(P, n[0], n[1], 0.022, mat)


def leg(W, hip, knee, ank, toe, mat, greave=True, boot_r=0.05):
    limb(hip, knee, 0.086, 0.056, mat, M=W, seg=10)
    ball(knee, 0.054, mat, M=W, u=10, v=5)
    d = (V(*toe) - V(*ank))
    d.z = 0
    fwd = d.normalized() if d.length > 1e-4 else V(0, -1, 0)
    ball(V(*knee) + fwd * 0.045, 0.042, mat, M=W, sc=(1.2, 0.5, 1.15), u=8, v=4)  # poleyn
    mid = V(*knee).lerp(V(*ank), 0.38)
    limb(knee, mid, 0.05, 0.058 if greave else 0.052, mat, M=W, seg=10)  # calf
    limb(mid, ank, 0.058 if greave else 0.052, 0.038, mat, M=W, seg=10)
    ball(ank, 0.04, mat, M=W, u=8, v=5)
    limb(V(*ank) + V(0, 0, -0.02), toe, boot_r, 0.034, mat, M=W, seg=8)
    cyl(V(*knee).lerp(V(*ank), 0.78) - V(0, 0, 0.03), 0.062, 0.058, 0.06, mat, seg=10, M=W, smooth=True)  # boot cuff


def arm(W, sh, el, ha, mat, gaunt=True, sleeve=None):
    limb(sh, el, 0.056, 0.042, mat, M=W, seg=10)
    ball(el, 0.043, mat, M=W, u=10, v=5)
    if sleeve:  # wide robe sleeve from the elbow, open towards the wrist
        limb(V(*el) - (V(*ha) - V(*el)) * 0.25, V(*el).lerp(V(*ha), 0.78), 0.06, sleeve, mat, M=W, seg=12)
    else:
        limb(el, V(*el).lerp(V(*ha), 0.35), 0.042, 0.047, mat, M=W, seg=10)
        limb(V(*el).lerp(V(*ha), 0.35), ha, 0.047, 0.033, mat, M=W, seg=10)
    if gaunt:
        limb(V(*el).lerp(V(*ha), 0.62), V(*el).lerp(V(*ha), 0.9), 0.046, 0.054, mat, M=W, seg=10)
    ball(ha, 0.038, mat, M=W, sc=(1.0, 0.9, 1.15), u=10, v=6)


def torso(W, pelvis, chest, mat, plate=True, lean=(0.0, 0.0)):
    p, c = V(*pelvis), V(*chest)
    limb(p + V(0, 0, 0.06), p - V(0, 0, 0.05), 0.12, 0.14, mat, M=W, seg=12)  # hips
    cyl(p + V(0, 0, 0.05), 0.128, 0.128, 0.045, mat, seg=14, M=W, smooth=True)  # belt
    limb(p + V(0, 0, 0.06), c + V(0, 0, 0.05), 0.11, 0.145, mat, M=W, seg=12)
    if plate:
        ball(c + V(0, -0.03, -0.01), 0.14, mat, M=W, sc=(1.0, 0.8, 0.95), u=12, v=6)  # breastplate
        limb(c + V(0, -0.135, -0.12), c + V(0, -0.14, 0.05), 0.012, 0.012, mat, M=W, seg=6)  # ridge
        ball(p + V(0, -0.05, 0.12), 0.115, mat, M=W, sc=(1.05, 0.8, 0.45), u=10, v=4)  # plackart


def pauldrons(W, sh_l, sh_r, mat, big=1.0, lames=3):
    for sh, s in ((sh_l, 1), (sh_r, -1)):
        sh = V(*sh)
        for k in range(lames):
            ball(sh + V(s * (0.02 + 0.022 * k), 0, 0.03 - 0.035 * k), (0.085 - 0.012 * k) * big, mat, M=W,
                 sc=(1.08, 1.05, 0.62 - 0.08 * k), u=10, v=5)


def neck_head(W, neck, head, mat, r=0.064):
    limb(neck, head, 0.05, 0.045, mat, M=W, seg=10)
    ball(head, r, mat, M=W, sc=(0.92, 0.98, 1.08), u=12, v=8)


def cowl_face(W, c, r, tilt=0.0, mat='braz'):
    """Face under a hood: a calm face (brow, nose, chin) set a little back, framed by a thick hood rim."""
    M = W @ T(*c) @ R(tilt, 'X')
    ball((0, -r * 0.72, -r * 0.12), r * 0.56, mat, M=M, sc=(0.82, 0.6, 1.05), u=12, v=8)  # face
    box((0, -r * 1.07, r * 0.12), (r * 0.7, r * 0.14, r * 0.12), mat, M)  # brow
    limb((0, -r * 1.1, r * 0.08), (0, -r * 1.2, -r * 0.3), r * 0.07, r * 0.1, mat, M=M, seg=5)  # nose
    ball((0, -r * 1.0, -r * 0.62), r * 0.18, mat, M=M, sc=(1.2, 0.8, 0.8), u=8, v=5)  # chin
    for k in range(24):  # hood rim (overlapping short segments read as one rolled edge)
        a0 = math.pi * (0.12 + 0.76 * k / 24)
        a1 = math.pi * (0.12 + 0.76 * (k + 1.6) / 24)
        p0 = (math.cos(a0) * r * 0.78, -r * 0.92, math.sin(a0) * r * 0.95 - r * 0.15)
        p1 = (math.cos(a1) * r * 0.78, -r * 0.92, math.sin(a1) * r * 0.95 - r * 0.15)
        limb(p0, p1, r * 0.16, r * 0.16, mat, M=M, seg=6)
    for s in (-1, 1):  # rim down the cheeks to the shoulders
        limb((s * r * 0.75, -r * 0.92, -r * 0.0), (s * r * 0.8, -r * 0.7, -r * 0.95), r * 0.16, r * 0.2, mat, M=M,
             seg=6)


def visor_helm(W, c, r, mat, gilt, tilt=0.0, crest=True):
    """Rounded close helm (like the barracks knight): bowl, cross-shaped dark visor slit, gilt brow band."""
    M = W @ T(*c) @ R(tilt, 'X')
    cyl((0, 0, -r * 0.95), r * 0.98, r * 1.02, r * 1.2, mat, seg=14, M=M, smooth=True)
    ball((0, 0, r * 0.25), r * 1.02, mat, M=M, sc=(1, 1.04, 0.8), u=14, v=7)
    box((0, -r * 0.98, -r * 0.05), (r * 1.3, r * 0.12, r * 0.16), 'kamien_sadza', M)  # eye slit
    box((0, -r * 0.98, -r * 0.5), (r * 0.16, r * 0.12, r * 0.75), 'kamien_sadza', M)  # breath slit
    cyl((0, 0, r * 0.12), r * 1.05, r * 1.05, r * 0.16, gilt, seg=16, M=M, smooth=True)  # brow band
    limb((0, -r * 1.02, r * 0.95), (0, -r * 1.05, -r * 0.9), r * 0.07, r * 0.07, mat, M=M, seg=5)  # ridge


def crown(W, c, r, gilt, points=7, h=0.035, tilt=0.0):
    M = W @ T(*c) @ R(tilt, 'X')
    cyl((0, 0, 0), r, r * 1.04, 0.022, gilt, seg=16, M=M, smooth=True)
    for k in range(points):
        a = 2 * math.pi * k / points
        limb((math.cos(a) * r, math.sin(a) * r, 0.02), (math.cos(a) * r * 1.06, math.sin(a) * r * 1.06, 0.02 + h),
             0.011, 0.0, gilt, seg=4, M=M, smooth=False)


def sword(W, hilt, tip, mat, gilt, blade_w=0.032, guard=0.11):
    """Long sword: blade from the hilt to the tip, crossguard, grip and pommel on the other side of the hand."""
    h, t = V(*hilt), V(*tip)
    d = (t - h).normalized()
    q = V(0, 0, 1).rotation_difference(d).to_matrix().to_4x4()
    M = W @ T(*h) @ q
    L = (t - h).length
    prism([(-blade_w, 0.04), (blade_w, 0.04), (blade_w * 0.85, L - 0.09), (0.0, L), (-blade_w * 0.85, L - 0.09)],
          0.012, mat, M)
    prism([(-0.006, 0.06), (0.006, 0.06), (0.006, L - 0.12), (-0.006, L - 0.12)], 0.016, gilt, M)
    limb(V(-guard, 0, 0.03), V(guard, 0, 0.03), 0.013, 0.013, gilt, M=M, seg=6)
    for s in (-1, 1):
        ball(V(s * guard, 0, 0.035), 0.018, gilt, M=M, u=6, v=4)
    limb(V(0, 0, 0.02), V(0, 0, -0.08), 0.014, 0.014, mat, M=M, seg=6)
    ball(V(0, 0, -0.095), 0.024, gilt, M=M, u=8, v=5)


def heater(W, c, size, rot_z, mat, field, gilt):
    M = W @ T(*c) @ R(rot_z, 'Z')
    prism([(x * size, z * size) for x, z in SHIELD], 0.03, field, M)
    sc = [(x * size * 1.08, z * size * 1.08) for x, z in SHIELD]
    prism(sc, 0.018, gilt, M @ T(0, 0.012, 0))  # gilt rim behind
    # rampant charge: a sun with rays (champion's mark)
    Mf = M @ T(0, -0.022, 0.15 * size)
    cyl((0, 0, 0), 0.3 * size, 0.3 * size, 0.014, gilt, seg=14, M=Mf @ R(90, 'X'), smooth=True)
    for k in range(10):
        a = 2 * math.pi * k / 10
        limb((math.cos(a) * 0.34 * size, 0, math.sin(a) * 0.34 * size),
             (math.cos(a) * 0.55 * size, 0, math.sin(a) * 0.55 * size), 0.035 * size, 0.0, gilt, seg=4, M=Mf,
             smooth=False)


# ----------------------------------------------------------------------------------------------- the four classes

def warrior(W, mat, gilt, field):
    """Sword raised to the sky, left foot on a broken stone, shield forward, cape streaming."""
    rockc = (0.1, -0.2, 0.0)
    for k, (dx, dy, s) in enumerate(((0, 0, 1.0), (0.06, 0.07, 0.7), (-0.07, 0.03, 0.6))):
        box((rockc[0] + dx, rockc[1] + dy, 0.05 * s), (0.18 * s, 0.16 * s, 0.11 * s), 'kamien_ciemny' if mat == 'braz'
            else mat, W, rot=(17 * k + 8, 'Z'))
    leg(W, (0.085, 0.0, 0.5), (0.11, -0.19, 0.36), (0.1, -0.2, 0.15), (0.1, -0.3, 0.12), mat)
    leg(W, (-0.085, 0.0, 0.5), (-0.11, 0.09, 0.27), (-0.12, 0.17, 0.055), (-0.13, 0.08, 0.02), mat)
    pel, che = (0, 0.0, 0.5), (0, -0.015, 0.77)
    for k, x in enumerate((-0.09, 0.0, 0.09)):  # tassets
        sheet(lambda u, v, x=x: W @ V(x + (u - 0.5) * 0.1, -0.12 - 0.05 * v, 0.53 - 0.16 * v), 2, 2, 0.01, mat)
    torso(W, pel, che, mat)
    shl, shr = (0.17, 0.0, 0.83), (-0.17, 0.0, 0.84)
    pauldrons(W, shl, shr, mat, big=1.0)
    arm(W, shr, (-0.27, -0.03, 0.99), (-0.25, -0.06, 1.16), mat)
    arm(W, shl, (0.25, -0.1, 0.69), (0.17, -0.2, 0.73), mat)
    sword(W, (-0.25, -0.065, 1.19), (-0.13, -0.13, 1.72), mat, gilt, blade_w=0.03, guard=0.1)
    heater(W, (0.19, -0.25, 0.72), 0.17, -12, mat, field, gilt)
    neck_head(W, (0, -0.01, 0.86), (0, -0.025, 0.95), mat)
    # open helm: bowl, cheek plates, gilt crown circlet and a crest of plumes swept by the wind
    visor_helm(W, (0, -0.025, 0.955), 0.07, mat, gilt, tilt=-6)
    crown(W, (0, -0.025, 1.02), 0.06, gilt, points=7, h=0.035)
    cape(W, (0.15, 0.06, 0.86), (-0.15, 0.06, 0.86), 0.78, 0.5, mat, wind=(0.32, 0.3), seed=1.0)
    ball((0.15, 0.03, 0.86), 0.025, gilt, M=W, u=8, v=4)
    ball((-0.15, 0.03, 0.86), 0.025, gilt, M=W, u=8, v=4)


def mage(W, mat, gilt, glow):
    """Staff raised high with a crystal, the other hand forward over a floating ring of runes, robe in the wind."""
    robe(W, 0.56, 0.0, 0.12, 0.26, mat, folds=8, sway=(0.12, 0.06), stride=0.08, seg=22, rings=8)
    ball((0.0, -0.12, 0.02), 0.05, mat, M=W, sc=(1, 1.6, 0.6), u=8, v=4)  # boot toe from under the hem
    pel, che = (0, 0.0, 0.56), (0, -0.01, 0.79)
    torso(W, pel, che, mat, plate=False)
    ball((0, -0.03, 0.77), 0.13, mat, M=W, sc=(1.0, 0.85, 1.0), u=12, v=6)
    # tabard band with a gilt edge down the front
    sheet(lambda u, v: W @ V((u - 0.5) * 0.11, -0.13 - 0.06 * v * v, 0.84 - 0.62 * v), 2, 5, 0.012, mat)
    sheet(lambda u, v: W @ V((u - 0.5) * 0.12, -0.142 - 0.06 * v * v, 0.62 - 0.02 * v), 2, 1, 0.01, gilt)
    shl, shr = (0.165, 0.0, 0.84), (-0.165, 0.0, 0.85)
    for sh, s in ((shl, 1), (shr, -1)):
        ball(V(*sh) + V(s * 0.015, 0, 0.0), 0.07, mat, M=W, sc=(1.1, 1.0, 0.8), u=10, v=5)
    arm(W, shr, (-0.28, -0.02, 0.99), (-0.27, -0.05, 1.18), mat, gaunt=False)
    arm(W, shl, (0.25, -0.14, 0.82), (0.2, -0.33, 0.86), mat, gaunt=False, sleeve=0.08)
    # staff: long shaft through the raised hand, gilt head with claws holding a crystal (faint glow)
    top = V(-0.24, -0.1, 1.55)
    limb(V(-0.29, -0.0, 0.5), top, 0.016, 0.019, mat, M=W, seg=8)
    for k in range(4):
        a = 2 * math.pi * k / 4 + 0.4
        limb(top, top + V(math.cos(a) * 0.05, math.sin(a) * 0.05, 0.09), 0.012, 0.006, gilt, M=W, seg=5)
    ball(top + V(0, 0, 0.1), 0.05, glow, M=W, sc=(0.8, 0.8, 1.3), u=8, v=6)
    cyl(top - V(0, 0, 0.02), 0.025, 0.03, 0.04, gilt, seg=10, M=W, smooth=True)
    # floating ring of runes over the open hand
    Mr = W @ T(0.2, -0.42, 0.9) @ R(70, 'X')
    n = 12
    for k in range(n):
        a = 2 * math.pi * k / n
        box((math.cos(a) * 0.1, math.sin(a) * 0.1, 0), (0.028, 0.012, 0.006), gilt, Mr, rot=(math.degrees(a), 'Z'))
    ball((0.2, -0.42, 0.9), 0.022, glow, M=W, u=8, v=5)
    neck_head(W, (0, -0.01, 0.88), (0, -0.03, 0.965), mat, r=0.06)
    # deep hood with a gilt circlet showing under its rim
    Hm = W @ T(0, -0.02, 0.97)
    ball((0, 0.02, 0.01), 0.09, mat, M=Hm, sc=(1.05, 1.15, 1.12), u=12, v=7)
    limb((0, 0.06, 0.06), (0.02, 0.16, -0.05), 0.05, 0.02, mat, M=Hm, seg=8)  # hood tip falling back
    cowl_face(W, (0, -0.02, 0.965), 0.085, mat=mat)
    crown(W, (0, -0.03, 1.0), 0.07, gilt, points=5, h=0.018, tilt=10)
    cape(W, (0.15, 0.05, 0.87), (-0.15, 0.05, 0.87), 0.86, 0.46, mat, wind=(0.26, 0.24), seed=2.0)


def hunter(W, mat, gilt):
    """Lunging, a longbow drawn to the cheek, quiver on the back, hooded cloak lifting behind."""
    leg(W, (0.08, 0.0, 0.48), (0.13, -0.2, 0.3), (0.14, -0.22, 0.05), (0.15, -0.32, 0.02), mat, boot_r=0.045)
    leg(W, (-0.08, 0.0, 0.48), (-0.12, 0.12, 0.26), (-0.14, 0.27, 0.06), (-0.15, 0.2, 0.01), mat, boot_r=0.045)
    pel, che = (0, 0.0, 0.48), (0.01, -0.03, 0.75)
    torso(W, pel, che, mat, plate=False)
    ball((0.01, -0.045, 0.74), 0.13, mat, M=W, sc=(1.0, 0.82, 1.0), u=12, v=6)  # leather jerkin
    robe(W, 0.53, 0.33, 0.13, 0.17, mat, folds=5, seg=16, rings=3, sway=(0.02, 0.04))  # short skirt of the jerkin
    for z in (0.62, 0.7):
        limb((-0.12, -0.11, z), (0.12, -0.11, z + 0.04), 0.008, 0.008, mat, M=W, seg=5)  # laces
    limb((0.14, -0.11, 0.84), (-0.12, -0.12, 0.52), 0.014, 0.014, mat, M=W, seg=6)  # baldric
    shl, shr = (0.16, -0.02, 0.82), (-0.16, 0.0, 0.83)
    for sh in (shl, shr):
        ball(sh, 0.06, mat, M=W, sc=(1.1, 1.0, 0.75), u=10, v=5)
    # bow arm straight forward-left, draw hand at the right cheek
    bow_h = V(0.12, -0.52, 0.93)
    arm(W, shl, (0.15, -0.28, 0.88), bow_h, mat, gaunt=False)
    arm(W, shr, (-0.22, -0.12, 0.85), (-0.06, -0.1, 0.94), mat, gaunt=False)
    # longbow: two limbs curving back from the grip, string to the draw hand
    pts = []
    for k in range(9):
        t = -1 + 2 * k / 8
        pts.append(bow_h + V(0.0, 0.1 * (t * t) - 0.02, 0.42 * t))
    for k in range(8):
        limb(pts[k], pts[k + 1], 0.016 - 0.006 * abs(-1 + 2 * k / 7), 0.014 - 0.006 * abs(-1 + 2 * (k + 1) / 7),
             mat, M=W, seg=6)
    for p in (pts[0], pts[-1]):
        ball(p, 0.016, gilt, M=W, u=6, v=4)
    cyl(bow_h - V(0, 0, 0.04), 0.022, 0.022, 0.08, gilt, seg=8, M=W, smooth=True)
    draw = V(-0.05, -0.1, 0.94)
    limb(pts[0], draw, 0.004, 0.004, gilt, M=W, seg=4)
    limb(pts[-1], draw, 0.004, 0.004, gilt, M=W, seg=4)
    limb(draw + V(0.0, 0.03, 0), bow_h + V(0.0, -0.14, 0.0), 0.006, 0.006, mat, M=W, seg=5)  # arrow
    limb(bow_h + V(0, -0.14, 0), bow_h + V(0, -0.2, 0), 0.016, 0.0, gilt, M=W, seg=4, smooth=False)  # head
    for s in (-1, 1):  # fletching
        prism([(0, 0), (0.05, 0.0), (0.06, 0.02), (0.01, 0.02)], 0.003, mat,
              W @ T(*(draw + V(0, 0.0, 0))) @ R(90 + s * 40, 'Y') @ R(90, 'Z'))
    # quiver across the back with arrows
    Mq = W @ T(-0.04, 0.13, 0.72) @ R(-28, 'Y')
    cyl((0, 0, -0.17), 0.045, 0.05, 0.34, mat, seg=10, M=Mq, smooth=True)
    cyl((0, 0, 0.16), 0.052, 0.052, 0.02, gilt, seg=10, M=Mq, smooth=True)
    for k in range(5):
        a = 2 * math.pi * k / 5
        limb((math.cos(a) * 0.025, math.sin(a) * 0.025, 0.17), (math.cos(a) * 0.03, math.sin(a) * 0.03, 0.27),
             0.006, 0.006, mat, M=Mq, seg=4)
        prism([(0, 0), (0.025, 0.02), (0.025, 0.07), (0, 0.05)], 0.004, mat,
              Mq @ T(math.cos(a) * 0.03, math.sin(a) * 0.03, 0.22) @ R(math.degrees(a), 'Z'))
    neck_head(W, (0.0, -0.02, 0.86), (-0.01, -0.04, 0.945), mat, r=0.06)
    # hood up, deep cowl, a short gilt clasp at the throat
    Hm = W @ T(-0.01, -0.03, 0.95)
    ball((0, 0.02, 0.01), 0.085, mat, M=Hm, sc=(1.05, 1.1, 1.1), u=12, v=7)
    limb((0, 0.07, 0.04), (0.03, 0.18, -0.06), 0.045, 0.018, mat, M=Hm, seg=8)
    cowl_face(W, (-0.01, -0.01, 0.95), 0.08, mat=mat)
    ball((0, -0.08, 0.87), 0.022, gilt, M=W, u=8, v=4)
    cape(W, (0.14, 0.06, 0.86), (-0.14, 0.06, 0.86), 0.62, 0.42, mat, wind=(-0.18, 0.36), seed=3.0, n=(6, 6))


def cleric(W, mat, gilt, glow):
    """A sun disc held high in the left hand, a great mace head-down in the right, long tabard and a halo."""
    robe(W, 0.52, 0.03, 0.125, 0.2, mat, folds=6, seg=20, rings=6, sway=(-0.05, 0.05), stride=0.05)
    leg(W, (0.08, 0.0, 0.5), (0.09, -0.06, 0.28), (0.09, -0.05, 0.06), (0.09, -0.15, 0.02), mat)
    leg(W, (-0.08, 0.0, 0.5), (-0.09, 0.04, 0.28), (-0.09, 0.06, 0.06), (-0.1, -0.04, 0.02), mat)
    pel, che = (0, 0.0, 0.52), (0, -0.01, 0.78)
    torso(W, pel, che, mat)
    # tabard over the plate, gilt sun on the chest
    sheet(lambda u, v: W @ V((u - 0.5) * (0.17 + 0.06 * v), -0.15 - 0.03 * v + 0.02 * math.sin(u * math.pi * 3),
                             0.86 - 0.8 * v), 3, 6, 0.012, mat)
    Ms = W @ T(0, -0.175, 0.74)
    cyl((0, 0, 0), 0.045, 0.045, 0.01, gilt, seg=14, M=Ms @ R(90, 'X'), smooth=True)
    shl, shr = (0.17, 0.0, 0.84), (-0.17, 0.0, 0.84)
    pauldrons(W, shl, shr, mat, big=1.0, lames=2)
    arm(W, shl, (0.25, -0.03, 1.0), (0.23, -0.06, 1.2), mat)
    arm(W, shr, (-0.23, -0.05, 0.66), (-0.21, -0.12, 0.5), mat)
    # great mace held head-down by the right side
    limb((-0.21, -0.12, 0.62), (-0.2, -0.16, 0.12), 0.016, 0.016, mat, M=W, seg=8)
    ball((-0.2, -0.17, 0.09), 0.055, gilt, M=W, sc=(1, 1, 1.15), u=10, v=6)
    for k in range(6):
        a = 2 * math.pi * k / 6
        box((-0.2 + math.cos(a) * 0.05, -0.17 + math.sin(a) * 0.05, 0.09), (0.05, 0.012, 0.09), gilt, W,
            rot=(math.degrees(a), 'Z'))
    # sun disc raised: a gilt disc with long and short rays and a glowing core
    C = V(0.22, -0.08, 1.33)
    Md = W @ T(*C) @ R(90, 'X') @ R(-8, 'Y')
    cyl((0, 0, -0.008), 0.08, 0.08, 0.016, gilt, seg=18, M=Md, smooth=True)
    cyl((0, 0, -0.016), 0.045, 0.045, 0.012, glow, seg=14, M=Md, smooth=True)
    for k in range(16):
        a = 2 * math.pi * k / 16
        L = 0.2 if k % 2 == 0 else 0.13
        limb((math.cos(a) * 0.085, math.sin(a) * 0.085, 0), (math.cos(a) * L, math.sin(a) * L, 0),
             0.016 if k % 2 == 0 else 0.011, 0.0, gilt, seg=4, M=Md, smooth=False)
    limb(V(0.23, -0.06, 1.2), C - V(0, 0, 0.08), 0.012, 0.012, gilt, M=W, seg=6)
    neck_head(W, (0, -0.01, 0.87), (0, -0.025, 0.955), mat, r=0.064)
    # bare head (short hair cap), circlet, halo of rays behind
    visor_helm(W, (0, -0.025, 0.955), 0.068, mat, gilt, tilt=-4)
    crown(W, (0, -0.025, 1.015), 0.058, gilt, points=9, h=0.025)
    Mh = W @ T(0, 0.08, 0.98) @ R(90, 'X')
    for k in range(20):
        a = 2 * math.pi * k / 20
        L = 0.2 if k % 2 == 0 else 0.15
        limb((math.cos(a) * 0.12, math.sin(a) * 0.12, 0), (math.cos(a) * L, math.sin(a) * L, 0), 0.008, 0.0, gilt,
             seg=3, M=Mh, smooth=False)
    cyl((0, 0, -0.004), 0.12, 0.12, 0.008, gilt, seg=24, M=Mh, smooth=True)
    cape(W, (0.16, 0.06, 0.86), (-0.16, 0.06, 0.86), 0.84, 0.48, mat, wind=(-0.1, 0.18), seed=4.0)


CLASSES = {'warrior': warrior, 'mage': mage, 'hunter': hunter, 'cleric': cleric}


def statue(kind, x, y, z, rot, K, mat, gilt, field='sztandar', glow='runa'):
    W = T(x, y, z) @ R(rot, 'Z') @ S(K, K, K)
    f = CLASSES[kind]
    if kind == 'warrior':
        f(W, mat, gilt, field)
    elif kind == 'hunter':
        f(W, mat, gilt)
    else:
        f(W, mat, gilt, glow)


def plinth(x, y, z, rot, w, h, stone='kamien_jasny', dark='kamien', trim='zloto', plaque=True, round_=False):
    """Tall ornate plinth: two steps, a die with sunk panels and a gilt name plaque, a moulded cornice.
    Returns the top height (the statue stands there)."""
    M = T(x, y, z) @ R(rot, 'Z')
    if round_:
        cyl((0, 0, 0), w * 0.78, w * 0.78, 0.6, dark, seg=16, M=M)
        cyl((0, 0, 0.6), w * 0.66, w * 0.66, 0.5, stone, seg=16, M=M)
        cyl((0, 0, 1.1), w * 0.5, w * 0.5, h - 2.2, stone, seg=16, M=M, smooth=True)
        for k in range(16):  # flutes
            a = 2 * math.pi * k / 16
            box((math.cos(a) * w * 0.5, math.sin(a) * w * 0.5, 1.1 + (h - 2.2) / 2), (0.18, 0.18, h - 2.6), dark, M,
                rot=(math.degrees(a), 'Z'))
        cyl((0, 0, h - 1.1), w * 0.5, w * 0.62, 0.45, stone, seg=16, M=M)
        cyl((0, 0, h - 0.65), w * 0.66, w * 0.66, 0.15, trim, seg=16, M=M)
        cyl((0, 0, h - 0.5), w * 0.68, w * 0.64, 0.5, stone, seg=16, M=M)
        if plaque:
            box((0, -w * 0.52, 1.1 + (h - 2.2) * 0.5), (w * 0.5, 0.12, 0.9), trim, M)
        return z + h
    box((0, 0, 0.3), (w + 1.6, w + 1.6, 0.6), dark, M)
    box((0, 0, 0.85), (w + 0.8, w + 0.8, 0.5), stone, M)
    box((0, 0, 1.1 + (h - 2.4) / 2), (w, w, h - 2.4), stone, M)
    for k in range(4):  # sunk panels with a thin gilt frame on all four faces
        Mf = M @ R(90 * k, 'Z')
        box((0, -w / 2 - 0.02, 1.1 + (h - 2.4) / 2), (w * 0.72, 0.06, (h - 2.4) * 0.7), dark, Mf)
        for zz in (1.1 + (h - 2.4) * 0.15, 1.1 + (h - 2.4) * 0.85):
            box((0, -w / 2 - 0.06, zz), (w * 0.76, 0.05, 0.08), trim, Mf)
        for s in (-1, 1):
            box((s * w * 0.38, -w / 2 - 0.06, 1.1 + (h - 2.4) / 2), (0.08, 0.05, (h - 2.4) * 0.7), trim, Mf)
    box((0, 0, h - 1.15), (w + 0.4, w + 0.4, 0.3), stone, M)
    box((0, 0, h - 0.92), (w + 0.7, w + 0.7, 0.16), trim, M)
    box((0, 0, h - 0.6), (w + 1.0, w + 1.0, 0.5), stone, M)
    box((0, 0, h - 0.2), (w + 0.7, w + 0.7, 0.3), dark, M)
    if plaque:
        box((0, -w / 2 - 0.1, 1.1 + (h - 2.4) * 0.5), (w * 0.6, 0.08, 1.0), trim, M)
        box((0, -w / 2 - 0.14, 1.1 + (h - 2.4) * 0.5), (w * 0.5, 0.04, 0.12), 'kamien_sadza', M)  # engraved line
    return z + h


# v03 (2026-12-16): the v02 figures above stay only so the v02a/v02b renders can be rebuilt; new builds use
# heroes.build_statue / heroes.build_plinth (smooth IK limbs, layered plate, patinated bronze or grey marble,
# gothic plinth with the name carved in stone).
from heroes import build_statue, build_plinth  # noqa: E402,F401
