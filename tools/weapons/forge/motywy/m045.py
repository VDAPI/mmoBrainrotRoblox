"""Tier 45, the vampire lord's crypt in Duskwood: black steel, bright silver, bat wings with red membranes, rubies, gothic points."""
import math

import numpy as np

from geo import *
from mats import *

TIER = 45
MATS = {
    "czern": metal("#2b2a31", lo="#060608", wear="#8f8b88", engrave=0.45, scale=0.6, hammer=0.3, rough=0.42),
    "zebro": metal("#56514f", lo="#141213", wear="#c9c0b4", hammer=0.45, rough=0.38),
    "srebro": metal("#c2c3ca", lo="#5b5d68", wear="#ffffff", edge="#ffffff", hammer=0.25, rough=0.26),
    "stal": metal("#696b75", lo="#212229", wear="#b9bac4", edge="#e8e8ee", hammer=0.3, rough=0.3),
    "jasny": metal("#c2b8a6", lo="#4a433a", wear="#fff4dc", engrave=0.3, scale=0.5, rough=0.32),
    "skora": leather("#1d1b1f", lo="#050506", wear="#3f3a3d", wrap=0.13),
    "czerwona": leather("#780f17", lo="#220306", wear="#a8323a", wrap=0.13),
    "hebel": leather("#2b292d", lo="#0a090b", wear="#6f6a6c"),
    "blona": leather("#76121a", lo="#260508", wear="#b03a3c", grain=0.3, rough=0.6),
    "mrok": leather("#38343a", lo="#0d0c0f", wear="#8d8586", grain=0.3, rough=0.55),
    "rubin": gem("#cf0f1e", lo="#5a030c", core="#ff6a62", veins=0.2),
    "zar": gem("#ff2038", lo="#d00a20", core="#ff8274", veins=0.6),
    "krag": gem("#c20d1c", lo="#3a0208", core="#ff4c40", veins=1.0, scale=0.7),
    "kartki": paper("#cbb98f", lo="#6f5a38"),
    "wstega": cloth("#8a121c", lo="#2f0509", wear="#d2494c"),
    "ciecwa": leather("#a32a30", lo="#5a0d12", grain=0.1),
}


# ------------------------------------------------------------------------------------------------ parts

def quad(a, c, b, n, end=1.0):
    a, c, b = (np.array(q[:2], float) for q in (a, c, b))
    return [(1 - t) ** 2 * a + 2 * t * (1 - t) * c + t * t * b for t in [end * i / (n - 1) for i in range(n)]]


def flat3(P):
    return [v3(q[0], q[1], 0) for q in P]


def scallop(a, b, to, sag, n=6):
    """The hollow hem of a membrane from a to b, drawn up towards `to`: points between them."""
    a, b, to = (np.array(q[:2], float) for q in (a, b, to))
    m = (a + b) / 2
    return quad(a, m + (to - m) * 2 * sag, b, n)[1:-1]


@shared
def wing(S, W, tips, R, mem="blona", bon="zebro", r=0.035, sag=0.3, bow=0.13, t=0.012, hook=0.14, strips=0, n=5, arch=0.12):
    """A bat's wing in the XY plane: arm from the shoulder S to the wrist W, a finger to each tip (the first leads), the
    membrane hollow between the tips and tied to the body at R."""
    S, W, R = (np.array(q, float) for q in (S, W, R))
    T = [np.array(q, float) for q in tips]

    def bent(a, b, k):
        d = b - a
        p = np.array([-d[1], d[0]])
        if p @ ((a + b) / 2 - R) < 0:
            p = -p
        return (a + b) / 2 + p * k
    armc = bent(S, W, arch)
    fc = [bent(W, q, bow * (1 - 0.6 * i / max(1, len(T) - 1))) for i, q in enumerate(T)]
    pts = quad(S, armc, W, 4) + quad(W, fc[0], T[0], 6)[1:]
    for a, b in zip(T, T[1:]):
        pts += scallop(a, b, W, sag) + [b]
    pts += scallop(T[-1], R, W, sag * 0.8) + [R]
    d = W - R
    d = d / np.linalg.norm(d)
    side = (T[0] - W) / np.linalg.norm(T[0] - W)
    return join(
        plate(poly([tuple(p) for p in pts]), t, mem, bevel=0, strips=strips),
        *[sweep(flat3(quad(W, c, q, n, 1.07)), lambda s, k=(1 if i == 0 else 0.8): r * k * (1 - s) ** 0.6, bon, sides=5, e=0.6) for i, (c, q) in enumerate(zip(fc, T))],
        sweep(flat3(quad(S, armc, W, 5)), lambda s: r * (1.35 - 0.25 * s), bon, sides=6, e=0.7),
        horn([(*(W - d * r * 0.6), 0), (*(W + d * hook * 0.6), 0), (*(W + d * hook + side * hook * 0.5), 0)], r * 1.35, bon, sides=5, n=5) if hook else None,
    )


@shared
def web(top, feet, heads, mem="blona", bon="zebro", r=0.02, sag=0.3, t=0.01):
    """A membrane hung from a path `top` (points) down to its feet, a rib from top[heads[i]] to each foot; its hem hollow."""
    P = [np.array(q[:2], float) for q in top]
    F = [np.array(q, float) for q in feet]
    H = [P[i] for i in heads]
    pts = list(P)
    chain_ = [P[-1]] + F[::-1] + [P[0]]
    hs = [P[-1]] + H[::-1] + [P[0]]
    for i in range(len(chain_) - 1):
        pts += scallop(chain_[i], chain_[i + 1], (hs[i] + hs[i + 1]) / 2, sag)
        if i < len(chain_) - 2:
            pts.append(chain_[i + 1])
    return join(plate(poly([tuple(p) for p in pts]), t, mem, bevel=0),
                *[sweep(flat3([h, h + (f - h) * 0.55 + (f - h)[::-1] * v2(-0.06, 0.06), h + (f - h) * 1.06]), lambda s: r * (1 - s) ** 0.55, bon, sides=5, e=0.6)
                  for h, f in zip(H, F)])


def v2(a, b):
    return np.array([a, b], float)


@shared
def grip(a, b, r=0.1, mat="skora"):
    return sweep(line((0, a, 0), (0, b, 0), 4), r, mat, sides=10, caps=(False, False))


@shared
def knot(r, s=1.0, thorns=4):
    """A gothic node round a haft of radius r: a sharp-edged ring with thorns."""
    return join(turned([(r * 0.9, -0.09 * s), (r + 0.018, -0.07 * s), (r + 0.022, -0.02 * s), (r + 0.055 * s, 0), (r + 0.022, 0.02 * s), (r + 0.018, 0.07 * s), (r * 0.9, 0.09 * s)],
                       "zebro", sides=9, e=0.75),
                ring(horn([(r, -0.01, 0), (r + 0.06 * s, 0.01, 0), (r + 0.1 * s, 0.07 * s, 0)], 0.03 * s, "zebro", sides=4, n=4), thorns) if thorns else None)


@shared
def lozenge(w, h, d=0.05, sides=4, rim=0.035, mat="rubin", frame="zebro"):
    """A pointed ruby in a gothic frame on the XY plane, looking at +Z."""
    o = [(w * math.cos(TAU * i / 4), h * math.sin(TAU * i / 4)) for i in range(4)]
    g = lambda k, e: poly([q for i in range(4) for q in ((o[i][0] * (1 + e / w if i % 2 == 0 else 1), o[i][1] * (1 + e * 1.5 / h if i % 2 else 1)),
                                                         ((o[i][0] + o[(i + 1) % 4][0]) * k, (o[i][1] + o[(i + 1) % 4][1]) * k))])
    stone = turned([(1.0, -0.4), (1.0, 0.1), (0.55, 0.8), (0, 1.0)], mat, sides=6 if sides == 6 else 4, smooth=False, e=0.6).turn(x=90).scale(w * 0.98, h * 0.98, d)
    shrink(stone, (w + h) / 2)
    return join(plate(g(0.62 if sides == 6 else 0.52, rim), d * 0.55, frame, bevel=rim * 0.6, back=False), stone)


def shrink(m, k):
    """A piece turned at the size of one stud and scaled down takes its real size on the atlas."""
    m.UV = [[(u * k, v * k) for u, v in q] for q in m.UV]
    return m


def twosided(m, z):
    m = m.move(0, 0, z)
    return join(m, m.copy().turn(y=180))


@shared
def pommel(s=1.0, mat="zebro"):
    """A long ruby held in four hooked thorns under a sharp collar, ending in a point 0.33 s below. Origin where the grip ends."""
    return join(
        turned([(0.095, 0.06), (0.11, 0.045), (0.15 * s, 0.0), (0.09 * s, -0.03 * s), (0.05, -0.05 * s)], mat, sides=8, e=0.8),
        crystal(0.088 * s, 0.25 * s, "rubin", at=(0, -0.13 * s, 0), sides=6, cut=0.5),
        ring(horn([(0.1 * s, -0.01, 0), (0.135 * s, -0.09 * s, 0), (0.07 * s, -0.19 * s, 0), (0.0, -0.27 * s, 0)], 0.03 * s, mat, sides=5, n=6, power=0.3), 4),
        ring(horn([(0.12 * s, -0.01 * s, 0), (0.17 * s, -0.05 * s, 0), (0.2 * s, -0.14 * s, 0)], 0.026 * s, mat, sides=4, n=4), 4, start=45),
        turned([(0, 0), (0.05 * s, -0.02 * s), (0.065 * s, -0.06 * s), (0.045 * s, -0.095 * s), (0, -0.12 * s)], mat, sides=5, at=(0, -0.21 * s, 0)),
    )


@shared
def coil(a, b, r, turns, mat="czerwona", w=0.045, start=0.0):
    """A strap wound openly round a haft."""
    return sweep(spiral(a, b, r + 0.004, turns, int(abs(turns) * 8) + 2, start), w, mat, sides=4, flat=0.4, up=(1, 0, 0), phase=45)


@shared
def tube(a, b, r, mat, r2=None, n=4):
    return sweep(line((0, a, 0), (0, b, 0), n), r if r2 is None else (lambda t: r + (r2 - r) * t), mat, sides=9)


def thorn(a, b, r, mat="zebro", bend=0.2):
    """A thorn from a to b in the XY plane."""
    a, b = v2(*a), v2(*b)
    d = b - a
    return horn([(*a, 0), (*((a + b) / 2 + v2(-d[1], d[0]) * bend), 0), (*b, 0)], r, mat, sides=5, n=5)


@shared
def socket(r, h, mat="zebro"):
    """A flaring gothic capital on a haft from y=0 to h."""
    return turned([(r, 0), (r + 0.05, 0.03), (r + 0.015, h * 0.3), (r + 0.03, h * 0.6), (r + 0.09, h * 0.9), (r + 0.05, h)], mat, sides=8, e=0.8)


def ruby_orb(r, y, sides=14, rings=10, mat="rubin"):
    return ball(r, mat, at=(0, y, 0), sides=sides, rings=rings)


# ------------------------------------------------------------------------------------------------ one hand

def sword1h():
    st = [(0.5, -0.13, 0.13, 0.06), (0.74, -0.15, 0.15, 0.06), (0.98, -0.25, 0.25, 0.05), (1.0, -0.145, 0.145, 0.058), (1.7, -0.125, 0.125, 0.052),
          (2.3, -0.14, 0.14, 0.046), (2.55, -0.125, 0.125, 0.04), (3.12, 0, 0, 0.008)]
    return join(
        grip(-0.36, 0.38), pommel(1.15).move(0, -0.33, 0), knot(0.1, 0.8, 0).move(0, 0.36, 0),
        plate(poly([(0, 0.34), (0.1, 0.42), (0.2, 0.5), (0.1, 0.58), (0.05, 0.86), (0, 1.02), (-0.05, 0.86), (-0.1, 0.58), (-0.2, 0.5), (-0.1, 0.42)]), 0.1, "czern", bevel=0.05, edge="zebro"),
        mirror(wing((0.08, 0.52), (0.44, 0.78), ((1.0, 0.46), (0.76, 0.26), (0.5, 0.24)), (0.12, 0.42), mem="mrok", r=0.038, sag=0.36)),
        blade(st, "srebro", bevel=0.55, fuller=0.55, fuller_mat="stal"),
    )


def saber_stations():
    st = []
    for i in range(16):
        s = i / 15
        y = 0.42 + 2.62 * s
        c = -0.02 + 0.36 * math.sin(s * 2.3) - 0.72 * s ** 1.9
        w = 0.125 + 0.05 * math.sin(math.pi * min(1, s / 0.85)) if s < 0.8 else 0.145 * ((1 - s) / 0.2) ** 0.8
        st.append((y, c - w, c + w, 0.052 * (1 - 0.6 * s)))
    # the barb on the back, a wing's thumb
    a = st[11]
    st[11] = (a[0] + 0.08, a[1] - 0.16, a[2] - 0.01, a[3])
    return st


def inlay(st, ya, yb, off, w, mat="blona", n=7):
    """An enamel flame set in both faces of a blade, `off` across it in shares of its half width."""
    ys = [q[0] for q in st]
    top, low = [], []
    for i in range(n):
        s = i / (n - 1)
        y = ya + (yb - ya) * s
        a, b = (float(np.interp(y, ys, [q[k] for q in st])) for k in (1, 2))
        c = (a + b) / 2 + off * (b - a) / 2
        h = w * math.sin(math.pi * s) ** 0.7
        top.append((c - h, y)), low.append((c + h, y))
    t = max(float(np.interp(y, ys, [q[3] for q in st])) for y in (ya, yb))
    return plate(poly(top + low[::-1]), t + 0.005, mat, bevel=0.008)


def saber1h():
    st = saber_stations()
    return join(
        grip(-0.34, 0.34), coil(-0.3, 0.3, 0.1, 3, w=0.03), pommel(1.1).move(0, -0.32, 0),
        knot(0.1, 0.9, 0).move(0, 0.36, 0),
        blade(st, "srebro", single=True, bevel=0.6),
        inlay(st, 0.5, 1.05, -0.2, 0.05), inlay(st, 1.1, 1.5, -0.3, 0.025), inlay(st, 2.25, 2.9, -0.15, 0.04),
        plate(poly([(-0.13, 0.36), (0.16, 0.36), (0.2, 0.44), (0.1, 0.52), (0.06, 0.74), (0, 0.56), (-0.1, 0.52), (-0.17, 0.44)]), 0.095, "czern", bevel=0.04, edge="zebro"),
        # the knuckle bow, thorny as a wing's leading edge
        sweep(curve([(0.12, 0.42, 0), (0.42, 0.32, 0), (0.5, 0.02, 0), (0.36, -0.28, 0), (0.08, -0.38, 0)], 12), lambda t: 0.032 + 0.018 * abs(t - 0.5) * 2, "zebro", sides=6),
        thorn((0.42, 0.28), (0.62, 0.42), 0.04), thorn((0.49, 0.06), (0.62, 0.0), 0.03), thorn((0.38, -0.24), (0.5, -0.36), 0.034),
        horn([(-0.08, 0.44, 0), (-0.32, 0.42, 0), (-0.46, 0.54, 0), (-0.44, 0.68, 0)], 0.055, "zebro", sides=6),
        thorn((-0.28, 0.42), (-0.34, 0.28), 0.03),
    )


def batblade(edge, root, ribs, t=0.055, bevel=0.1):
    """An axe blade like a bat's wing: a silver crescent whose cheek is a scalloped membrane of steel between dark ribs.
    edge = (top tip, mid control, lower tip), root = (upper, lower) on the haft, ribs = shares along the edge."""
    a, c, b = edge
    ctrl = tuple(2 * np.array(c) - (np.array(a) + np.array(b)) / 2)
    out = quad(a, ctrl, b, 15)
    ictrl = np.array(ctrl) * 0.3 + (np.array(a) + np.array(b)) / 2 * 0.7
    inn = quad(a, ictrl, b, 11)[1:-1]
    cres = poly([tuple(p) for p in out + inn[::-1]])
    hits = [quad(a, ictrl, b, 101)[int(100 * s)] for s in ribs]
    ru, rl = np.array(root[0]), np.array(root[1])
    m = (ru + rl) / 2
    pts = [tuple(ru)] + [tuple(p) for p in scallop(ru, hits[0], m, 0.18)] + [tuple(p) for p in quad(a, ictrl, b, 41)[int(40 * ribs[0]):int(40 * ribs[-1]) + 1]]
    foot = m + (hits[-1] - m) * 0.62 + (rl - ru) * 0.35
    pts += [tuple(p) for p in scallop(hits[-1], foot, m, 0.16)] + [tuple(foot)] + [tuple(p) for p in scallop(foot, rl, m, 0.2)] + [tuple(rl)]
    return join(
        plate(cres, t, "srebro", bevel=bevel, edge="srebro"),
        plate(poly(pts), t * 0.45, "stal", bevel=0.02, sharp=False, rim=t * 0.25),
        *[sweep(flat3(quad(m, (m + h) / 2 + (ru - rl) * 0.12, h, 5, 1.12)), lambda s: 0.046 * (1 - s) ** 0.6 + 0.002, "zebro", sides=5, e=0.6) for h in hits],
        sweep(flat3(quad(m, (m + foot) / 2 + (ru - rl) * 0.1, foot, 5, 1.12)), lambda s: 0.042 * (1 - s) ** 0.6, "zebro", sides=5, e=0.6),
    )


def axe1h():
    return join(
        tube(-0.3, 1.9, 0.088, "skora", n=9), coil(0.5, 1.05, 0.09, 2), pommel(1.1).move(0, -0.28, 0),
        knot(0.09).move(0, 0.42, 0), knot(0.09).move(0, 1.1, 0),
        turned([(0.09, 0), (0.14, 0.04), (0.11, 0.16), (0.13, 0.5), (0.16, 0.6), (0.09, 0.72), (0.04, 0.78), (0, 0.9)], "czern", at=(0, 1.22, 0), sides=8),
        batblade(((0.42, 0.62), (0.92, 0.06), (0.8, -0.72)), ((0.05, 0.2), (0.05, -0.2)), (0.2, 0.5, 0.78)).move(0.03, 1.62, 0),
        # the thumb of the wing for a beak, with thorns down the back
        plate(poly([(0.02, 1.98), (-0.2, 2.08), (-0.4, 2.12), (-0.62, 2.02), (-0.46, 2.02), (-0.36, 1.97), (-0.38, 1.88), (-0.27, 1.9), (-0.2, 1.82), (-0.24, 1.72), (-0.14, 1.72),
                    (-0.1, 1.6), (0.02, 1.6)]), 0.06, "zebro", bevel=0.045).move(0, -0.16, 0),
        twosided(lozenge(0.1, 0.17, 0.07), 0.12).move(0, 1.62, 0),
    )


def mace1h():
    pts = [(0.06, -0.02), (0.16, 0.1), (0.4, 0.06)]
    pts += [tuple(p) for p in scallop((0.4, 0.06), (0.6, 0.4), (0.1, 0.3), 0.16)] + [(0.6, 0.4)]
    pts += [tuple(p) for p in scallop((0.6, 0.4), (0.52, 0.8), (0.1, 0.5), 0.16)] + [(0.52, 0.8)]
    pts += [tuple(p) for p in scallop((0.52, 0.8), (0.26, 0.98), (0.1, 0.6), 0.16)] + [(0.26, 0.98), (0.14, 0.78), (0.06, 0.7)]
    one = join(plate(poly(pts), 0.032, "srebro", bevel=0.045),
               *[sweep(flat3(quad((0.1, 0.2 + 0.12 * i), (q[0] * 0.55, q[1] * 0.75 + 0.14), q, 4, 1.03)), lambda s: 0.055 * (1 - s) ** 0.6, "zebro", sides=4, e=0.5)
                 for i, q in enumerate(((0.4, 0.06), (0.6, 0.4), (0.52, 0.8)))])
    return join(
        tube(-0.3, 1.4, 0.088, "skora", n=8), pommel(1.15).move(0, -0.28, 0),
        knot(0.09).move(0, 0.44, 0), knot(0.09).move(0, 0.82, 0),
        socket(0.09, 0.3).move(0, 0.98, 0),
        ring(lozenge(0.035, 0.07, 0.03, rim=0.015).turn(y=90).move(0.11, 1.1, 0), 4),
        turned([(0.12, 0), (0.15, 0.2), (0.14, 0.6), (0.17, 0.72), (0.12, 0.8)], "czern", at=(0, 1.22, 0), sides=8),
        ring(one.move(0.03, 1.14, 0), 6),
        crystal(0.17, 0.42, "rubin", at=(0, 1.98, 0), sides=6, cut=0.55),
        ring(horn([(0.14, 1.84, 0), (0.22, 1.98, 0), (0.13, 2.16, 0)], 0.04, "zebro", sides=5, n=6), 6, start=30),
    )


def flail1h():
    c = v3(0.52, 1.44, 0)
    top = curve([(0, 0.98, 0), (0.02, 1.46, 0), (0.17, 1.92, 0), (0.42, 2.0, 0), (0.52, 1.76, 0)], 14)
    dirs = [(0, -1, 0)] + [(math.cos(math.radians(b)) * math.cos(math.radians(a)), math.sin(math.radians(b)), math.cos(math.radians(b)) * math.sin(math.radians(a)))
                           for b, n, o in ((-38, 4, 45), (8, 6, 0), (48, 4, 30)) for a in [360 * i / n + o for i in range(n)]]
    sp = join(turned([(0.075, -0.02), (0.07, 0.025), (0.045, 0.035)], "zebro", sides=6), spike(0.048, 0.24, "srebro", sides=5, base=0.02))
    gems = [(math.cos(math.radians(a)) * 0.95, 0.3, math.sin(math.radians(a)) * 0.95) for a in (75, 255)]
    return join(
        grip(-0.27, 0.44), coil(-0.25, 0.4, 0.1, 2.9, w=0.035), pommel(0.88).move(0, -0.25, 0),
        knot(0.1, 0.9, 0).move(0, 0.44, 0),
        socket(0.09, 0.34).move(0, 0.5, 0),
        turned([(0.13, 0), (0.09, 0.08), (0, 0.14)], "zebro", at=(0, 0.84, 0), sides=8),
        twosided(lozenge(0.075, 0.14, 0.05), 0.1).move(0, 0.64, 0),
        mirror(wing((0.06, 0.66), (0.3, 0.86), ((0.56, 0.54), (0.41, 0.42), (0.26, 0.45)), (0.09, 0.54), r=0.032, sag=0.32)),
        torus(0.06, 0.024, "zebro", at=(0, 1.0, 0), axis="z", n=9, sides=5),
        chain(top, "czern", link=0.135, r=0.027),
        ball(0.29, "srebro", at=c, sides=12, rings=8),
        torus(0.292, 0.028, "zebro", at=c, axis="y", n=16, sides=5),
        turned([(0.17, 0), (0.15, 0.06), (0.07, 0.1), (0.05, 0.16)], "zebro", at=c + v3(0, 0.24, 0), sides=8),
        copies(sp, [lambda m, d=d: m.point(d, c + v3(*d) * 0.275, up=(0.1, 0.3, 1)) for d in dirs]),
        copies(ball(0.055, "rubin", sides=6, rings=4), [lambda m, d=d: m.move(*(c + v3(*d) * 0.27)) for d in gems]),
    )


def scepter():
    return join(
        grip(-0.29, 0.34, 0.09, "czerwona"),
        tube(0.3, 1.14, 0.066, "srebro"), pommel(0.9).move(0, -0.27, 0),
        knot(0.088, 0.9).move(0, 0.36, 0), knot(0.066).move(0, 0.72, 0),
        socket(0.07, 0.3).move(0, 0.9, 0),
        crystal(0.175, 0.56, "rubin", at=(0, 1.44, 0), sides=7, cut=0.6),
        ring(horn([(0.1, 1.15, 0), (0.21, 1.3, 0), (0.19, 1.54, 0), (0.05, 1.73, 0)], 0.034, "zebro", sides=5, n=8, power=0.35), 4, start=45),
        turned([(0.05, 0), (0.07, 0.04), (0.03, 0.09), (0.035, 0.12), (0, 0.3)], "zebro", at=(0, 1.66, 0), sides=6),
        mirror(wing((0.09, 1.16), (0.33, 1.68), ((0.66, 1.52), (0.61, 1.25), (0.45, 1.08), (0.27, 1.03)), (0.1, 1.09), r=0.032, sag=0.3)),
    )


def wand():
    two = [sweep(spiral(0.5, 1.1, lambda t: 0.055 - 0.015 * t, 1.75, 16, start=a), 0.034, "zebro", sides=5) for a in (0, 180)]
    return join(
        grip(-0.27, 0.3, 0.09), pommel(0.75).move(0, -0.25, 0), knot(0.09, 0.8, 0).move(0, 0.3, 0),
        turned([(0.085, 0), (0.12, 0.05), (0.09, 0.14), (0.05, 0.2)], "zebro", at=(0, 0.34, 0), sides=8),
        twosided(lozenge(0.07, 0.11, 0.05), 0.075).move(0, 0.42, 0),
        mirror(wing((0.05, 0.42), (0.26, 0.62), ((0.55, 0.3), (0.4, 0.2), (0.24, 0.25)), (0.08, 0.34), mem="mrok", r=0.027, sag=0.34)),
        tube(0.48, 1.12, 0.026, "czern"), *two,
        socket(0.04, 0.12).move(0, 1.0, 0),
        turned([(0, -0.12), (0.075, 0.0), (0.09, 0.1), (0.05, 0.24), (0, 0.36)], "rubin", at=(0, 1.18, 0), sides=6, smooth=False),
        mirror(horn([(0.05, 1.08, 0), (0.15, 1.16, 0), (0.16, 1.3, 0), (0.24, 1.4, 0)], 0.036, "zebro", sides=5, n=7)),
        ring(horn([(0.05, 1.08, 0), (0.11, 1.16, 0), (0.08, 1.3, 0)], 0.028, "zebro", sides=5, n=5), 2, start=90),
        mirror(thorn((0.14, 1.24), (0.21, 1.18), 0.02)),
    )


# ------------------------------------------------------------------------------------------------ two hands

def sword2h():
    st = [(1.14, -0.17, 0.17, 0.07), (1.5, -0.2, 0.2, 0.07), (1.62, -0.29, 0.29, 0.062), (1.66, -0.19, 0.19, 0.066), (2.4, -0.19, 0.19, 0.06), (2.52, -0.27, 0.27, 0.052),
          (2.56, -0.18, 0.18, 0.056), (3.2, -0.18, 0.18, 0.05), (3.32, -0.25, 0.25, 0.044), (3.36, -0.17, 0.17, 0.046), (3.7, -0.16, 0.16, 0.042), (4.2, 0, 0, 0.008)]
    return join(
        grip(-0.72, 1.02, 0.1), pommel(1.35).move(0, -0.68, 0), knot(0.1, 0.9, 0).move(0, 0.42, 0), knot(0.1, 0.9, 0).move(0, 1.0, 0),
        blade(st, "srebro", bevel=0.5, fuller=0.45, fuller_mat="stal"),
        # the red line down the blade
        plate(tooth([(0, 1.5), (0, 2.5), (0, 3.5), (0, 3.8)], [0.06, 0.05, 0.035, 0.004]), 0.04, "rubin", bevel=0.01),
        *[plate(poly([(0, y - 0.13), (0.045, y), (0, y + 0.13), (-0.045, y)]), 0.066, "rubin", bevel=0.03) for y in (2.54, 3.34)],
        plate(poly([(0, 0.92), (0.12, 1.02), (0.27, 1.14), (0.13, 1.26), (0.09, 1.5), (0.0, 1.36), (-0.09, 1.5), (-0.13, 1.26), (-0.27, 1.14), (-0.12, 1.02)]), 0.115, "czern", bevel=0.055, edge="zebro"),
        twosided(lozenge(0.1, 0.16, 0.06), 0.1).move(0, 1.14, 0),
        mirror(join(
            wing((0.12, 1.16), (0.68, 1.42), ((1.3, 1.02), (1.06, 0.74), (0.78, 0.78), (0.5, 0.86)), (0.16, 1.06), r=0.046, sag=0.3, hook=0.2),
            thorn((0.36, 1.33), (0.4, 1.5), 0.035))),
    )


def axe2h():
    return join(
        tube(-0.72, 2.95, 0.092, "skora", n=9), coil(0.55, 1.75, 0.092, 3.6, w=0.05), pommel(1.35).move(0, -0.68, 0),
        knot(0.092).move(0, 0.48, 0), knot(0.092).move(0, 1.84, 0), knot(0.092, 1.1).move(0, 2.2, 0),
        turned([(0.1, 0), (0.16, 0.05), (0.13, 0.2), (0.17, 0.4), (0.16, 0.6), (0.1, 0.7), (0.07, 0.76), (0.08, 0.84), (0.04, 0.95), (0, 1.25)], "czern", at=(0, 2.32, 0), sides=8),
        mirror(join(
            batblade(((0.5, 0.62), (1.02, -0.02), (0.72, -0.98)), ((0.06, 0.24), (0.06, -0.2)), (0.16, 0.42, 0.7), t=0.065, bevel=0.13).move(0.04, 2.72, 0),
            thorn((0.1, 3.0), (0.32, 3.2), 0.05, bend=-0.2))),
        twosided(lozenge(0.13, 0.21, 0.08), 0.14).move(0, 2.72, 0),
    )


def hammer2h():
    h = 2.98
    oct_ = lambda r, k=0.42: [(r, r * k), (r * k, r), (-r * k, r), (-r, r * k), (-r, -r * k), (-r * k, -r), (r * k, -r), (r, -r * k)]
    drum = lambda prof, mat: sweep([v3(x, h, 0) for x, _ in prof], lambda t, p=prof: p[int(round(t * (len(p) - 1)))][1], mat, section=oct_(1.0), up=(0, 1, 0), smooth=False, e=0.8)
    return join(
        tube(-0.62, 2.9, 0.092, "skora", n=9), coil(1.12, 2.2, 0.092, 3.2, w=0.05), pommel(1.4).move(0, -0.58, 0),
        knot(0.092).move(0, 0.48, 0), knot(0.092).move(0, 1.1, 0), knot(0.092, 1.2).move(0, 2.24, 0),
        socket(0.092, 0.34).move(0, 2.36, 0),
        drum([(-0.42, 0.24), (-0.36, 0.3), (0.42, 0.3), (0.48, 0.26)], "srebro"),
        drum([(0.44, 0.25), (0.58, 0.25)], "czern"),
        drum([(0.56, 0.3), (0.6, 0.37), (0.8, 0.37), (0.85, 0.32)], "srebro"),
        *[drum([(x - 0.05, 0.29), (x - 0.04, 0.335), (x + 0.04, 0.335), (x + 0.05, 0.29)], "zebro") for x in (-0.3, 0.32)],
        twosided(lozenge(0.15, 0.2, 0.08, sides=6, rim=0.05), 0.31).move(0.01, h, 0),
        turned([(0.12, 0), (0.09, 0.08), (0.05, 0.12), (0.06, 0.16), (0, 0.4)], "zebro", at=(0.0, h + 0.28, 0), sides=6),
        # one wing thrown up behind the head, another under its face
        turned([(0.24, 0), (0.18, 0.08), (0.1, 0.12)], "czern", at=(-0.4, h, 0), axis=(-1, 0, 0), sides=8),
        wing((-0.36, h + 0.08), (-0.72, h + 0.5), ((-1.42, h + 0.16), (-1.24, h - 0.16), (-0.98, h - 0.32), (-0.7, h - 0.36)), (-0.4, h - 0.18), r=0.05, sag=0.28, hook=0.2),
        wing((0.12, h - 0.42), (0.6, h - 0.5), ((0.98, h - 1.02), (0.68, h - 1.0), (0.42, h - 0.86)), (0.12, h - 0.62), r=0.04, sag=0.28, hook=0.16),
        sweep(line((0.52, h - 0.24, 0), (0.6, h - 0.5, 0), 3), 0.04, "zebro", sides=5),
    )


def spear2h():
    return join(
        tube(-1.75, 2.9, 0.08, "czern", n=8), grip(-0.42, 0.42, 0.092), sweep(line((0, 0.62, 0), (0, 1.2, 0), 3), 0.09, "czerwona", sides=9),
        coil(1.35, 2.3, 0.08, 3, w=0.035), coil(-1.4, -0.55, 0.08, 2.6, w=0.035),
        knot(0.082).move(0, 0.52, 0), knot(0.082, 0.9, 0).move(0, 1.27, 0), knot(0.082).move(0, 2.38, 0), knot(0.082).move(0, -1.5, 0), knot(0.082, 0.9, 0).move(0, -0.5, 0),
        turned([(0.08, 0), (0.1, -0.05), (0.07, -0.14), (0.045, -0.2), (0.035, -0.32), (0.06, -0.36), (0.035, -0.41), (0, -0.44)], "zebro", at=(0, -1.7, 0), sides=6),
        ring(thorn((0.07, -1.76), (0.17, -1.66), 0.028), 4),
        socket(0.08, 0.32).move(0, 2.6, 0),
        blade([(2.86, -0.06, 0.06, 0.07), (3.02, -0.1, 0.1, 0.07), (3.16, -0.3, 0.3, 0.06), (3.2, -0.23, 0.23, 0.062), (3.45, -0.2, 0.2, 0.055), (3.75, -0.12, 0.12, 0.04), (4.14, 0, 0, 0.008)],
              "srebro", bevel=0.7),
        plate(poly([(0, 3.02), (0.035, 3.2), (0, 3.58), (-0.035, 3.2)]), 0.07, "rubin", bevel=0.03),
        twosided(lozenge(0.08, 0.15, 0.06), 0.09).move(0, 2.86, 0),
        mirror(wing((0.06, 2.88), (0.44, 3.08), ((0.78, 2.56), (0.52, 2.44), (0.27, 2.56)), (0.08, 2.76), r=0.034, sag=0.3, hook=0.13)),
    )


def staff():
    """The orb between two silver wings."""
    y = 3.26
    return join(
        tube(-1.95, 2.8, 0.088, "skora", n=9), coil(0.7, 2.2, 0.088, 5, w=0.045), coil(-1.55, -0.6, 0.088, 3, w=0.045), pommel(1.15).move(0, -1.92, 0),
        knot(0.09).move(0, 0.6, 0), knot(0.09).move(0, -0.6, 0), knot(0.09).move(0, 2.28, 0), knot(0.09).move(0, -1.62, 0),
        socket(0.09, 0.36).move(0, 2.5, 0),
        ring(thorn((0.12, 2.76), (0.3, 2.86), 0.04), 4, start=45),
        ruby_orb(0.28, y),
        turned([(0.1, 0), (0.18, 0.08), (0.2, 0.16), (0.13, 0.17)], "zebro", at=(0, 2.86, 0), sides=8),
        ring(horn([(0.16, 2.96, 0), (0.29, 3.12, 0), (0.29, 3.34, 0), (0.2, 3.5, 0)], 0.045, "zebro", sides=5, n=7), 4, start=45),
        turned([(0.09, 0), (0.05, 0.07), (0.025, 0.1), (0, 0.24)], "zebro", at=(0, y + 0.22, 0), sides=6),
        mirror(join(
            wing((0.14, 2.9), (0.46, 3.72), ((1.18, 3.4), (1.02, 2.94), (0.7, 2.78)), (0.34, 2.98), mem="srebro", r=0.045, sag=0.34, hook=0.2),
        )),
    )


def runestaff():
    """A pale shaft under dark coils; red dragonish wings raised round a burning orb."""
    y = 3.2
    rune = join(plate(poly([(0, -0.14), (0.028, 0), (0, 0.14), (-0.028, 0)]), 0.02, "zar", bevel=0.012, back=False),
                *[plate(tooth([(0, 0.05 * s), (0.055, 0.11 * s)], [0.02, 0.006]), 0.015, "zar", bevel=0, back=False) for s in (1, -1)]).turn(y=90)
    return join(
        tube(-2.0, 2.75, 0.082, "srebro", n=9), grip(-0.5, 0.5, 0.095),
        sweep(spiral(0.6, 2.5, 0.084, 3.6, 34), 0.032, "czern", sides=5), sweep(spiral(-1.75, -0.6, 0.084, 2.4, 22), 0.032, "czern", sides=5),
        ring(copies(rune, [dict(move=(0.08, q, 0)) for q in (0.82, 1.35, 1.88, -0.85, -1.4)]), 2, start=20),
        knot(0.09).move(0, 0.56, 0), knot(0.09).move(0, -0.56, 0), pommel(1.2, "czern").move(0, -1.95, 0),
        ring(horn([(0.09, -1.8, 0), (0.2, -1.95, 0), (0.2, -2.15, 0), (0.1, -2.3, 0)], 0.04, "czern", sides=5, n=6), 3),
        socket(0.085, 0.34, "czern").move(0, 2.4, 0),
        twosided(lozenge(0.06, 0.13, 0.05), 0.1).move(0, 2.58, 0),
        ruby_orb(0.24, y, mat="krag"),
        ring(thorn((0.22, y), (0.36, y), 0.045), 2, start=90),
        ring(horn([(0.1, 2.72, 0), (0.26, 2.95, 0), (0.29, 3.2, 0), (0.17, 3.44, 0)], 0.045, "czern", sides=5, n=7), 2, start=90),
        crystal(0.055, 0.34, "zar", at=(0, y + 0.36, 0), sides=5),
        # arms rise beside the orb like horns, the membranes hang outside them
        mirror(join(
            horn([(0.06, 2.72, 0), (0.34, 2.94, 0), (0.42, 3.3, 0), (0.3, 3.66, 0), (0.42, 3.9, 0)], 0.075, "czern", sides=6, n=12, power=0.55),
            wing((0.36, 2.96), (0.5, 3.68), ((1.1, 3.5), (1.02, 3.08), (0.82, 2.78), (0.56, 2.66)), (0.2, 2.82), bon="czern", r=0.042, sag=0.27, hook=0.18),
            thorn((0.4, 3.36), (0.52, 3.5), 0.03))),
    )


def holystaff():
    """A black sun with silver rays over folded red wings; it looks forwards (+X)."""
    y = 3.0
    ray = plate(poly([(-0.045, 0.27), (0.045, 0.27), (0.028, 0.44), (0, 0.72), (-0.028, 0.44)]), 0.035, "jasny", bevel=0.03)
    thin = spike(0.026, 0.28, "zebro", sides=4).move(0, 0.27, 0)
    sun = join(
        torus(0.27, 0.055, "jasny", axis="z", n=20, sides=6), torus(0.27, 0.03, "zebro", axis="z", n=20, sides=5).move(0, 0, 0.05),
        ball(0.215, "rubin", sides=14, rings=8).scale(1, 1, 0.7),
        ring(ray, 8, axis="z"), ring(thin, 16, axis="z", start=11.25),
        ring(thorn((0.05, 0.4), (0.12, 0.5), 0.018, "jasny"), 8, axis="z"),
    )
    hang = wing((0.06, 2.3), (0.38, 2.42), ((0.62, 1.42), (0.42, 1.5), (0.24, 1.7)), (0.08, 2.0), r=0.036, sag=0.24, bow=0.16, hook=0.14)
    return join(
        tube(-1.85, 2.4, 0.082, "jasny", n=9), grip(-0.5, 0.5, 0.094),
        coil(0.6, 1.5, 0.082, 2.6, "czern", w=0.03), coil(-1.6, -0.6, 0.082, 2.6, "czern", w=0.03),
        knot(0.09).move(0, 0.56, 0), knot(0.09).move(0, -0.56, 0), knot(0.085).move(0, 1.58, 0), pommel(1.15, "jasny").move(0, -1.8, 0),
        socket(0.085, 0.34, "jasny").move(0, 2.02, 0), socket(0.07, 0.26, "jasny").move(0, 2.34, 0),
        ring(thorn((0.1, 2.52), (0.27, 2.62), 0.035, "jasny"), 4, start=45),
        join(sun.move(0, y, 0), mirror(hang)).turn(y=90),
    )


# ------------------------------------------------------------------------------------------------ bows

SHORT = [(0, 0.3, 0), (0.1, 0.52, 0), (0.1, 0.9, 0), (-0.1, 1.28, 0), (-0.42, 1.5, 0), (-0.52, 1.52, 0)]
BOW = [(0, 0.3, 0), (0.05, 0.5, 0), (-0.05, 0.95, 0), (-0.09, 1.4, 0), (-0.3, 1.74, 0), (-0.62, 2.0, 0)]
LONG = [(0, 0.3, 0), (0.07, 0.6, 0), (0.0, 1.05, 0), (0.04, 1.5, 0), (0.02, 1.86, 0), (-0.24, 2.26, 0), (-0.62, 2.5, 0)]


def string(x, y, hook=None):
    return strand([(x, -y, 0), (x, y, 0)], 0.012, "ciecwa")


def shortbow():
    P = curve(SHORT, 15)
    T = [tuple(p[:2]) for p in P]
    one = join(
        sweep(P, lambda t: 0.095 - 0.045 * t, "srebro", sides=8, flat=0.6, up=(0, 0, 1)),
        socket(0.085, 0.26).move(0, 0.26, 0),
        web(tuple(T[4:14]), ((-0.4, 0.86), (-0.44, 1.12), (-0.46, 1.34)), (2, 5, 7), r=0.024, sag=0.24),
        thorn((0.06, 0.62), (-0.32, 0.6), 0.055, "srebro", bend=-0.12),
        thorn((0.09, 0.98), (0.24, 1.2), 0.05, "srebro", bend=-0.1),
        # the crescent at the end
        horn([(-0.5, 1.5, 0), (-0.42, 1.62, 0), (-0.24, 1.72, 0)], 0.052, "srebro", sides=6, n=6),
        horn([(-0.48, 1.52, 0), (-0.62, 1.44, 0), (-0.7, 1.28, 0)], 0.052, "srebro", sides=6, n=6),
        knot(0.055, 0.6, 0).turn(z=70).move(-0.4, 1.49, 0),
    )
    return join(grip(-0.3, 0.3, 0.1), mirror(one, "y"), string(-0.53, 1.5), twosided(lozenge(0.055, 0.11, 0.05), 0.085).move(0.02, 0.42, 0))


def bow():
    P = curve(BOW, 15)
    T = [tuple(p[:2]) for p in P]
    one = join(
        sweep(P, [0.095, 0.1, 0.085, 0.08, 0.075, 0.05, 0.022], "srebro", sides=8, flat=0.55, up=(0, 0, 1)),
        turned([(0.1, 0), (0.135, 0.04), (0.11, 0.12), (0.12, 0.3), (0.05, 0.42)], "czern", at=(0.02, 0.28, 0), sides=8),
        # two blades of bone on the back, like a wing's thumbs
        plate(poly([(0.02, 0.62), (0.13, 0.76), (0.2, 1.0), (0.06, 0.96), (-0.05, 1.12)]), 0.05, "srebro", bevel=0.045),
        plate(poly([(-0.08, 1.24), (0.02, 1.38), (0.12, 1.7), (-0.03, 1.62), (-0.22, 1.74), (-0.16, 1.4)]), 0.055, "srebro", bevel=0.05),
        web(tuple(T[8:14]), ((-0.38, 1.4), (-0.48, 1.62)), (1, 3), r=0.02, sag=0.24),
        horn([(-0.6, 1.98, 0), (-0.66, 2.06, 0), (-0.64, 2.16, 0)], 0.03, "zebro", sides=5, n=5),
        knot(0.035, 0.55, 0).turn(z=48).move(-0.52, 1.93, 0),
        thorn((0.1, 0.36), (0.24, 0.3), 0.034),
    )
    return join(grip(-0.3, 0.3, 0.1, "czerwona"), mirror(one, "y"), string(-0.62, 1.99),
                twosided(lozenge(0.055, 0.08, 0.05), 0.105).move(0.02, 0.42, 0))


def longbow():
    P = curve(LONG, 18)
    N = [v3(math.cos(a), 0, math.sin(a)) * 0.042 for a in [TAU * 1.6 * i / 13 for i in range(14)]]
    twin = [sweep([p + n * s * min(1, (i + 1) / 3) for i, (p, n) in enumerate(zip(P[:14], N))], lambda t: 0.058 - 0.014 * t, m, sides=6) for s, m in ((1, "srebro"), (-1, "zebro"))]
    top = tuple(tuple(p[:2]) for p in curve([(0.0, 1.8), (-0.05, 2.06), (-0.26, 2.3), (-0.62, 2.5)], 9))
    one = join(
        *twin,
        socket(0.09, 0.3, "czern").move(0, 0.26, 0),
        horn([(0.04, 0.56, 0), (0.2, 0.7, 0), (0.24, 0.9, 0)], 0.05, "zebro", sides=5, n=6), thorn((0.0, 0.6), (-0.16, 0.74), 0.035),
        # the wing at the end of the limb
        sweep([v3(*p, 0) for p in top], lambda t: 0.06 - 0.03 * t, "srebro", sides=7),
        web(top, ((-0.2, 1.62), (-0.42, 1.76), (-0.56, 2.04)), (1, 3, 5), r=0.026, sag=0.24),
        horn([(-0.02, 1.86, 0), (0.12, 2.0, 0), (0.18, 2.2, 0)], 0.055, "srebro", sides=6, n=6),
        thorn((-0.2, 2.26), (-0.16, 2.44), 0.036, "srebro"),
        horn([(-0.58, 2.47, 0), (-0.68, 2.54, 0), (-0.7, 2.66, 0)], 0.038, "zebro", sides=5, n=5),
        crystal(0.035, 0.13, "rubin", at=(-0.62, 2.5, 0), sides=5),
    )
    return join(grip(-0.3, 0.3, 0.1), coil(-0.28, 0.28, 0.1, 2, w=0.03), mirror(one, "y"), string(-0.63, 2.46),
                twosided(lozenge(0.05, 0.1, 0.05), 0.085).move(0.02, 0.4, 0))


# ------------------------------------------------------------------------------------------------ crossbows (+Y forwards, +X up, the prod across Z)

def lay(m):
    """What was drawn in the XY plane (x = sideways, y = forwards) laid flat across a crossbow, its painted (+Z) face up."""
    return m.turn(y=90)


def gothic_stock(butt, long_):
    """Black stock with silver ribs, the butt flaring to a gothic plate."""
    y0 = -0.66 * butt

    def flare(V):
        V[:, 2] *= 1 + 0.35 * np.clip((-0.27 - V[:, 1]) / (-0.27 - y0), 0, 1.15) ** 1.3
        return V
    side = poly([(0.08, long_), (-0.13, long_ - 0.04), (-0.15, 0.62), (-0.1, 0.34), (-0.1, -0.24), (-0.16, -0.32), (-0.34 * butt, y0 + 0.02), (0.1 * butt, y0 - 0.02), (0.08, -0.22), (0.08, 0.1)])
    b = butt
    door = poly([(0.0, 0.1 * b), (0.1, 0.13 * b), (0.19, 0.22 * b), (0.13, 0.06 * b), (0.115, -0.14 * b), (0.13, -0.34 * b), (0.19, -0.47 * b), (0.09, -0.41 * b), (0, -0.44 * b),
                 (-0.09, -0.41 * b), (-0.19, -0.47 * b), (-0.13, -0.34 * b), (-0.115, -0.14 * b), (-0.13, 0.06 * b), (-0.19, 0.22 * b), (-0.1, 0.13 * b)])
    # drawn as seen from behind (x = across, y = up), then stood up facing the archer
    end = join(plate(door.difference(door.buffer(-0.035)), 0.04, "zebro", bevel=0.014, sharp=False, rim=0.024),
               lozenge(0.035, 0.1 * b, 0.03, rim=0.02).move(0, -0.13 * b, 0.0))
    end.V = np.stack([end.V[:, 1], y0 - 0.045 - end.V[:, 2], end.V[:, 0]], 1)
    end.flip()
    # ribs over the comb, meeting in points as in a vault
    vault = mirror(join(
        sweep([v3(0.075, y0 + 0.02, 0.075), v3(0.09, (y0 - 0.3) / 2, 0.02), v3(0.1, -0.25, 0.0)], 0.022, "zebro", sides=5),
        sweep([v3(0.09, -0.24, 0.06), v3(0.06, (y0 - 0.3) / 2, 0.105), v3(0.07, y0 + 0.02, 0.02)], 0.018, "zebro", sides=5)), "z")
    return join(
        plate(side, 0.1, "czern", bevel=0.035, sharp=False, rim=0.07),
        sweep(line((-0.02, -0.25, 0), (-0.02, 0.27, 0), 3), 0.112, "skora", sides=9),
        # the end of the butt: a thorny doorway round a dark niche with a ruby
        plate(poly([(-0.36 * butt, y0 - 0.02), (0.12 * butt, y0 - 0.05), (0.1 * butt, y0 + 0.08), (0.0, y0 + 0.03), (-0.12 * butt, y0 + 0.15), (-0.24 * butt, y0 + 0.05), (-0.33 * butt, y0 + 0.1)]),
              0.118, "czern", bevel=0.02, sharp=False, rim=0.1),
        end,
        # ribs running forwards over the wrist of the stock
        mirror(join(
            sweep([v3(-0.28 * butt, y0 + 0.08, 0.1), v3(-0.13, -0.36, 0.105), v3(0.02, -0.28, 0.105), v3(0.07, -0.2, 0.09)], 0.022, "zebro", sides=5),
            sweep([v3(0.09 * butt, y0 + 0.06, 0.1), v3(0.03, -0.44, 0.105), v3(-0.1, -0.3, 0.1)], 0.02, "zebro", sides=5),
            sweep([v3(-0.1, 0.34, 0.1), v3(0.0, 0.5, 0.105), v3(-0.12, 0.72, 0.105), v3(-0.02, 0.95, 0.105)], 0.02, "zebro", sides=5)), "z"),
        knot(0.115, 0.7, 0).move(-0.02, 0.3, 0), knot(0.115, 0.7, 0).move(-0.02, -0.27, 0),
        vault, horn([(-0.1, 0.46, 0), (-0.26, 0.4, 0), (-0.3, 0.26, 0)], 0.034, "zebro", n=6, sides=5),
    ).warp(flare)


def crossbow():
    top = tuple(tuple(p[:2]) for p in curve([(0.05, 1.3), (0.36, 1.42), (0.66, 1.34), (0.92, 1.14), (1.06, 0.8)], 13))
    bone_ = lambda t: 0.07 - 0.062 * t ** 2
    half = join(
        sweep([v3(*p, 0) for p in top], bone_, "srebro", sides=7, flat=0.7),
        web(top[1:11], ((0.24, 1.02), (0.46, 0.96), (0.68, 0.92)), (1, 4, 7), r=0.026, sag=0.24, t=0.014),
        plate(poly([(0.28, 1.36), (0.42, 1.42), (0.5, 1.66), (0.52, 1.44), (0.64, 1.34), (0.5, 1.33)]), 0.045, "srebro", bevel=0.035),
        plate(poly([(0.72, 1.28), (0.86, 1.24), (1.04, 1.42), (0.98, 1.18), (0.96, 1.04), (0.86, 1.12)]), 0.04, "srebro", bevel=0.035),
        thorn((1.02, 0.92), (1.16, 0.96), 0.028, "srebro"),
    )
    return join(
        gothic_stock(1.0, 1.36),
        lay(mirror(half)).move(0.03, 0, 0),
        # a rail like a nave: dark, two silver sills
        plate(poly([(0.075, 0.3), (0.12, 0.3), (0.12, 1.42), (0.075, 1.42)]), 0.05, "czern", bevel=0.01, sharp=False, rim=0.04),
        mirror(sweep(line((0.11, 0.4, 0.055), (0.11, 1.46, 0.055), 2), 0.022, "zebro", sides=5), "z"),
        plate(poly([(-0.16, 1.22), (0.12, 1.2), (0.13, 1.47), (-0.12, 1.51)]), 0.125, "zebro", bevel=0.035, sharp=False, rim=0.11),
        copies(horn([(0, 0, 0), (0.0, 0.14, 0.02), (0, 0.24, 0.1)], 0.045, "zebro", sides=5, n=5), [lambda c: c.move(0.05, 1.46, 0.05), lambda c: c.scale(1, 1, -1).move(0.05, 1.46, -0.05)]),
        spike(0.045, 0.16, "zebro", sides=5).move(-0.03, 1.48, 0),
        strand([(0.13, 0.86, 1.05), (0.13, 0.58, 0.0), (0.13, 0.86, -1.05)], 0.012, "ciecwa"),
        turned([(0.02, 0), (0.02, 0.75), (0.05, 0.8), (0, 0.98)], "srebro", at=(0.14, 0.58, 0), sides=5),
        lozenge(0.075, 0.13, 0.05, sides=6).turn(y=90).move(0.12, 0.42, 0),
        mirror(lozenge(0.04, 0.07, 0.03, rim=0.02).move(-0.12, -0.55, 0.1), "z"),
    )


def heavycrossbow():
    k = 1.22
    top = tuple(tuple(p[:2]) for p in curve([(0.05, 1.62), (0.4, 1.66), (0.76, 1.5), (1.04, 1.2), (1.2, 0.86)], 13))
    half = join(
        sweep([v3(*p, 0) for p in top], lambda t: 0.075 - 0.045 * t, "zebro", sides=7, flat=0.7),
        # steel membranes, red ones showing behind them
        web(top[0:12], ((0.22, 1.2), (0.54, 1.14), (0.86, 1.02)), (1, 4, 8), mem="srebro", r=0.034, sag=0.3, t=0.02),
        web(top[2:12], ((0.42, 1.0), (0.72, 0.94), (0.98, 0.86)), (2, 5, 8), r=0.0201, sag=0.2, t=0.012).move(0, 0, -0.035),
        thorn((0.4, 1.66), (0.52, 1.86), 0.045), thorn((0.78, 1.48), (0.98, 1.6), 0.04),
        horn([(1.17, 0.92, 0), (1.26, 0.8, 0), (1.24, 0.6, 0)], 0.045, "srebro", sides=5, n=6), horn([(1.17, 0.92, 0), (1.3, 0.98, 0), (1.36, 1.12, 0)], 0.045, "srebro", sides=5, n=6),
    )
    wheel = join(
        turned([(0.17, -0.05), (0.19, 0), (0.17, 0.05), (0.1, 0.055), (0.08, 0.1), (0, 0.1)], "zebro", axis=(0, 0, 1), sides=12),
        ring(spike(0.03, 0.07, "zebro", sides=4).move(0, 0.17, 0), 10, axis="z"),
        ball(0.06, "rubin", at=(0, 0, 0.1), sides=8, rings=5),
        sweep([v3(0, -0.02, 0.09), v3(-0.08, -0.12, 0.17), v3(-0.2, -0.2, 0.18), v3(-0.22, -0.21, 0.24)], 0.024, "zebro", sides=5),
        sweep(line((-0.22, -0.21, 0.22), (-0.22, -0.21, 0.46), 3), 0.042, "czerwona", sides=7), ball(0.05, "zebro", at=(-0.22, -0.21, 0.47), sides=6, rings=4),
    )
    return join(
        gothic_stock(1.27, 1.7),
        lay(mirror(half)).move(0.02, 0, 0),
        # twin barrels of silver bars along the stock
        plate(poly([(0.075, 0.4), (0.15, 0.4), (0.15, 1.74), (0.075, 1.74)]), 0.06, "czern", bevel=0.012, sharp=False, rim=0.045),
        mirror(join(sweep(line((0.13, 0.36, 0.085), (0.13, 1.86, 0.085), 2), 0.032, "stal", sides=6), spike(0.036, 0.14, "stal", sides=6).move(0.13, 1.84, 0.085)), "z"),
        plate(poly([(-0.18, 1.46), (0.16, 1.44), (0.17, 1.76), (-0.14, 1.78)]), 0.125, "zebro", bevel=0.04, sharp=False, rim=0.12),
        plate(poly([(-0.2, 0.52), (0.18, 0.5), (0.2, 0.72), (0.12, 0.86), (-0.16, 0.86)]), 0.155, "zebro", bevel=0.035, sharp=False, rim=0.12),
        wheel.move(0.02, 0.68, 0.19), turned([(0.13, 0), (0.12, 0.05), (0.05, 0.08), (0, 0.08)], "zebro", at=(0.02, 0.68, -0.14), axis=(0, 0, -1), sides=10),
        strand([(0.17, 0.9, 1.2), (0.17, 0.74, 0.0), (0.17, 0.9, -1.2)], 0.015, "ciecwa"),
        turned([(0.025, 0), (0.025, 0.95), (0.065, 1.0), (0, 1.24)], "srebro", at=(0.19, 0.72, 0), sides=5),
        lozenge(0.06, 0.1, 0.05).turn(y=90).move(0.15, 1.62, 0),
        mirror(lozenge(0.05, 0.1, 0.035, rim=0.025).move(-0.12, -0.68, 0.1), "z"),
    )


# ------------------------------------------------------------------------------------------------ the other hand

def shield():
    """A heater with a hollow top, bright silver, and a black bat holding a ruby."""
    half = [(0, 0.86)] + [tuple(p) for p in quad((0, 0.86), (0.36, 0.78), (0.8, 1.02), 7)][1:] + [tuple(p) for p in quad((0.8, 1.02), (0.94, -0.42), (0, -1.16), 12)][1:]
    out = poly(half + [(-x, y) for x, y in half[-2:0:-1]])

    def ridge(V):
        f = V[:, 2] > 0
        V[f, 2] += 0.13 * np.maximum(0, 1 - np.abs(V[f, 0]) / 0.85)
        return V
    inner, mid = out.buffer(-0.085, join_style=2), out.buffer(-0.13, join_style=2)
    bat = [(0, -0.72), (0.045, -0.4), (0.1, -0.3), (0.16, -0.36), (0.17, -0.18)]
    bat += [tuple(p) for p in scallop((0.17, -0.18), (0.4, -0.34), (0.25, 0.3), 0.4)] + [(0.4, -0.34)]
    bat += [tuple(p) for p in scallop((0.4, -0.34), (0.6, -0.06), (0.3, 0.35), 0.34)] + [(0.6, -0.06)]
    bat += [tuple(p) for p in scallop((0.6, -0.06), (0.72, 0.34), (0.3, 0.4), 0.27)] + [(0.72, 0.34)]
    bat += [tuple(p) for p in quad((0.72, 0.34), (0.68, 0.66), (0.42, 0.6), 5)][1:] + [(0.36, 0.78), (0.32, 0.55)]
    bat += [tuple(p) for p in quad((0.32, 0.55), (0.2, 0.42), (0.14, 0.22), 4)][1:] + [(0.1, 0.34), (0.06, 0.26), (0, 0.5)]
    emblem = poly(bat + [(-x, y) for x, y in bat[-2:0:-1]])
    ribs = [sweep([v3(*q, 0.02) for q in quad((0.37, 0.58), c, t, 5, 1.03)], lambda s: 0.026 * (1 - s) ** 0.5, "zebro", sides=5, e=0.6)
            for c, t in (((0.62, 0.62), (0.72, 0.34)), ((0.54, 0.34), (0.6, -0.06)), ((0.38, 0.2), (0.4, -0.34)))]
    ribs.append(sweep([v3(*q, 0.02) for q in quad((0.06, 0.02), (0.18, 0.4), (0.37, 0.58), 5)], 0.03, "zebro", sides=5, e=0.6))
    face = join(
        plate(out.difference(inner), 0.085, "czern", bevel=0.026, sharp=False, rim=0.06, strips=2),
        plate(inner.buffer(0.01), 0.045, "blona", bevel=0, strips=2),
        plate(mid, 0.062, "srebro", bevel=0.03, sharp=False, rim=0.045, strips=2),
        plate(emblem, 0.085, "mrok", bevel=0.022, sharp=False, rim=0.06, strips=2, back=False),
        mirror(join(*ribs).move(0, 0, 0.075)),
        # points and rivets of the rim
        plate(poly([(0, 1.02), (0.09, 0.86), (0.05, 0.7), (0, 0.6), (-0.05, 0.7), (-0.09, 0.86)]), 0.1, "zebro", bevel=0.045, strips=2),
        plate(poly([(0, -1.26), (0.1, -1.0), (0.05, -0.86), (0, -0.78), (-0.05, -0.86), (-0.1, -1.0)]), 0.1, "zebro", bevel=0.045, strips=2),
        mirror(plate(poly([(0.87, 1.09), (0.855, 0.86), (0.78, 0.74), (0.74, 0.88), (0.6, 0.94), (0.72, 1.02)]), 0.105, "zebro", bevel=0.04)),
        mirror(copies(thorn((0, 0), (0.13, 0.03), 0.045), [dict(turn=(0, 0, a), move=(x, y, 0.05)) for x, y, a in ((0.79, 0.45, 0), (0.68, -0.12, -14), (0.42, -0.66, -30))])),
    ).warp(ridge)
    return join(face, lozenge(0.11, 0.24, 0.1, rim=0.045).move(0, 0.03, 0.2)).turn(y=90)


def quiver():
    R = lambda t: 0.27 + 0.05 * t
    k = 0.8
    rad = lambda y: R((y + 1.2) / 1.9)
    body = sweep(line((0, -1.2, 0), (0, 0.7, 0), 6), R, "hebel", sides=14, flat=k, up=(1, 0, 0), caps=(True, False))

    def wrap(m, off):
        """What was drawn on the XY plane wrapped round the +Z flank."""
        def f(V):
            r = np.array([rad(y) for y in V[:, 1]]) + off + V[:, 2]
            a = V[:, 0] / 0.3
            return np.stack([np.sin(a) * r * k, V[:, 1], np.cos(a) * r], 1)
        return m.warp(f)
    arrow = join(sweep(line((0, 0.4, 0), (0, 1.16, 0), 2), 0.018, "czern", sides=5), spike(0.026, 0.08, "zebro", sides=5).move(0, 1.15, 0),
                 ring(plate(poly([(0.0, 0.7), (0.085, 0.78), (0.09, 1.04), (0.07, 1.12), (0.0, 1.06)]), 0.008, "wstega", bevel=0), 3))
    spots = [(0, 0, 0.0), (0.12, 0.1, -0.08), (-0.13, 0.09, -0.04), (0.1, -0.13, -0.02), (-0.12, -0.12, -0.1), (0.0, 0.21, -0.06), (0.02, -0.22, -0.05)]
    tracery = []
    for y in (-0.92, -0.42):
        tracery += [((-0.3, y), (0, y + 0.3)), ((0.3, y), (0, y + 0.3)), ((0, y + 0.3), (0, y + 0.5))]
    trac = join(*[sweep([v3(*(v2(*a) + (v2(*b) - v2(*a)) * s), 0) for s in (0, 0.25, 0.5, 0.75, 1)], 0.02, "zebro", sides=4) for a, b in tracery],
                *[plate(star(4, 0.1, 0.035), 0.022, "zebro", bevel=0.02).move(0, y, 0) for y in (-0.62, -0.12)])
    drape = wing((0.0, 0.42), (-0.3, 0.5), ((-0.62, -0.1), (-0.38, -0.2), (-0.14, -0.06)), (0.02, 0.2), r=0.024, sag=0.26, hook=0.07, strips=7)
    drape2 = wing((0.0, 0.42), (0.3, 0.5), ((0.62, -0.1), (0.38, -0.2), (0.14, -0.06)), (-0.02, 0.2), r=0.024, sag=0.26, hook=0.07, strips=7)
    lip = lambda y, h, q: turned([(rad(y) - 0.01, 0), (rad(y) + 0.045, 0.02), (rad(y) + 0.03, h / 2), (rad(y) + 0.055, h - 0.03), (rad(y) + 0.02, h), (rad(y) - 0.03, h - 0.02)], q, at=(0, y, 0), sides=14).scale(k, 1, 1)
    return join(
        body, plate(disc(0.29, 12), 0.01, "hebel", bevel=0).turn(x=90).scale(k, 1, 1).move(0, 0.6, 0),
        lip(0.58, 0.16, "srebro"), lip(-1.24, 0.13, "srebro"),
        ring(plate(poly([(0, 0.47), (0.05, 0.56), (0.07, 0.62), (-0.07, 0.62), (-0.05, 0.56)]), 0.02, "zebro", bevel=0.015).move(0, 0, 0.32), 10).scale(k, 1, 1),
        ring(plate(poly([(0, -0.94), (0.05, -1.04), (0.08, -1.12), (-0.08, -1.12), (-0.05, -1.04)]), 0.02, "zebro", bevel=0.015).move(0, 0, 0.285), 8, start=22.5).scale(k, 1, 1),
        wrap(join(drape, drape2), 0.03), wrap(trac, 0.004),
        lozenge(0.07, 0.13, 0.05).move(0, 0.38, rad(0.38) + 0.03),
        # the carrying strap, close to the other flank
        ribbon(curve([(0, 0.4, -0.3), (0, 0.26, -0.44), (0, -0.2, -0.48), (0, -0.62, -0.4), (0, -0.8, -0.26)], 10), 0.06, "czerwona", t=0.02, side=(1, 0, 0)),
        *[torus(0.05, 0.016, "zebro", at=(0, y, z), axis="y", n=8, sides=4).scale(1.4, 1, 0.8, at=(0, y, z)) for y, z in ((0.2, -0.45), (-0.45, -0.45))],
        copies(arrow, [dict(move=(x, h, z)) for x, z, h in spots]),
    )


def tome():
    W, H, D = 0.42, 0.53, 0.14
    cover = plate(box(-W, -H, W, H), 0.03, "czern", bevel=0.015, sharp=False, rim=0.02)
    corner = plate(poly([(W + 0.01, H + 0.01), (W - 0.26, H + 0.01)] + [tuple(p) for p in scallop((W - 0.26, H + 0.01), (W - 0.17, H - 0.15), (W, H), 0.12)] + [(W - 0.17, H - 0.17)]
                        + [tuple(p) for p in scallop((W - 0.17, H - 0.17), (W + 0.01, H - 0.28), (W, H), 0.12)] + [(W + 0.01, H - 0.28)]), 0.02, "czern", bevel=0.014, sharp=False, rim=0.01)
    cross = plate(poly([(0, 0.42), (0.03, 0.34), (0.018, 0.27), (0.05, 0.22), (0.03, 0.19), (0.1, 0.13), (0.12, 0.05), (0.2, 0.0), (0.12, -0.05), (0.1, -0.13), (0.03, -0.19), (0.05, -0.22),
                        (0.018, -0.27), (0.03, -0.34), (0, -0.42)] + [(-x, y) for x, y in ((0.03, -0.34), (0.018, -0.27), (0.05, -0.22), (0.03, -0.19), (0.1, -0.13), (0.12, -0.05), (0.2, 0.0), (0.12, 0.05),
                                                                                           (0.1, 0.13), (0.03, 0.19), (0.05, 0.22), (0.018, 0.27), (0.03, 0.34))]), 0.026, "czern", bevel=0.014, sharp=False, rim=0.012)
    # the strap: a red wing folded over the fore edge
    hem = [(0.16, H), (0.42, H), (W + 0.03, H - 0.04), (W + 0.03, -H + 0.12), (0.2, -H)]
    for a, b in (((0.2, -H), (0.17, -0.25)), ((0.17, -0.25), (0.2, -0.03)), ((0.2, -0.03), (0.1, 0.2)), ((0.1, 0.2), (0.16, H))):
        hem += [tuple(p) for p in scallop(a, b, (0.5, (a[1] + b[1]) / 2), 0.14)] + [b]
    strap = join(
        plate(poly(hem[:-1]), 0.018, "blona", bevel=0.01, sharp=False, rim=0.01),
        *[sweep([v3(W, 0.02, 0.012), v3((W + x) / 2, (y + 0.02) / 2 + 0.05, 0.02), v3(x, y, 0.008)], lambda t: 0.016 * (1 - t) ** 0.4, "mrok", sides=4) for x, y in ((0.2, -H + 0.02), (0.17, -0.25), (0.1, 0.2), (0.16, H - 0.02))],
    )
    f = D + 0.03
    return join(
        cover.move(0, 0, D), cover.copy().move(0, 0, -2 * D),
        plate(box(-W + 0.07, -H + 0.04, W - 0.03, H - 0.04), D + 0.042, "srebro", bevel=0.012, sharp=False, rim=D + 0.034),
        plate(box(-W + 0.03, -H + 0.025, W - 0.02, H - 0.025), D - 0.028, "kartki", bevel=0),
        sweep(line((-W, -H, 0), (-W, H, 0), 3), D + 0.03, "blona", sides=10, flat=1),
        copies(band(D + 0.03, 0, 0.08, "zebro", sides=10), [dict(move=(-W, y, 0)) for y in (-0.49, -0.17, 0.17, 0.49)]),
        mirror(corner.move(0, 0, f + 0.014), "y").copy(twin=False),
        mirror(corner.copy().scale(-1, 1, 1), "y"),
        mirror(corner.copy().move(0, 0, -2 * f - 0.028), "y"),
        cross.move(-0.06, 0, f + 0.02),
        shrink(turned([(1.0, -0.4), (1.0, 0.1), (0.6, 0.8), (0, 1.0)], "rubin", sides=8, smooth=False, e=0.6), 0.1).turn(x=90).scale(0.066, 0.105, 0.05).move(-0.06, 0, f + 0.045),
        copies(ball(0.02, "rubin", sides=6, rings=4), [dict(move=(-0.06, y, f + 0.045)) for y in (0.27, -0.27)]),
        strap.move(0, 0, f + 0.022),
        plate(box(W - 0.06, -0.09, W + 0.05, 0.09), D + 0.055, "blona", bevel=0.015, sharp=False, rim=D + 0.04),
        lozenge(0.05, 0.07, 0.04, rim=0.045).move(W - 0.12, 0, f + 0.045),
    )


def orb():
    y = 0.07
    foot = [(0, -0.44), (0.07, -0.36), (0.2, -0.43), (0.13, -0.3), (0.05, -0.24), (0.035, -0.14), (0, -0.05)]
    base = join(
        turned([(0, -0.4), (0.22, -0.4), (0.2, -0.36), (0.1, -0.3), (0.075, -0.24), (0.12, -0.17), (0.17, -0.12), (0.1, -0.12)], "czern", sides=10),
        # gothic leaves standing round the foot, their points on the orb
        ring(plate(poly(foot + [(-x, y_) for x, y_ in foot[-2:0:-1]]), 0.03, "czern", bevel=0.026, edge="zebro").warp(
            lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] + 0.13 + 2.6 * np.abs(V[:, 1] + 0.22) ** 1.7 * np.where(V[:, 1] > -0.22, 1.6, 1) - 0.9 * V[:, 0] ** 2], 1)), 5),
        ring(horn([(0.09, -0.26, 0), (0.2, -0.2, 0), (0.29, -0.06, 0), (0.27, 0.09, 0)], 0.034, "zebro", sides=5, n=6), 5, start=36),
        ring(horn([(0.14, -0.34, 0), (0.26, -0.33, 0), (0.33, -0.41, 0), (0.42, -0.39, 0)], 0.036, "zebro", sides=5, n=6, power=0.6), 5, start=36),
    )
    side = wing((0.14, -0.24), (0.38, 0.32), ((0.55, -0.04), (0.47, -0.25), (0.32, -0.3)), (0.17, -0.26), r=0.03, sag=0.2, hook=0, bow=0.16, strips=5, arch=0.34)
    side = join(side, horn([(0.37, 0.28, 0), (0.31, 0.39, 0), (0.19, 0.42, 0), (0.11, 0.35, 0)], 0.042, "zebro", sides=5, n=8), thorn((0.4, 0.22), (0.5, 0.3), 0.022), thorn((0.37, 0.34), (0.44, 0.43), 0.022))
    side.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] - 0.5 * np.maximum(0, V[:, 0] - 0.2) ** 2 * 1.4 + 0.02], 1))
    front = join(base, mirror(side), lozenge(0.045, 0.085, 0.03, rim=0.025).move(0, -0.23, 0.165))
    return join(front.turn(y=90), ball(0.255, "krag", at=(0, y, 0), sides=18, rings=12))


def arch_(w, h, n=5):
    """A pointed gothic window w wide, h high, standing on (0, 0)."""
    s = h - w * 0.95
    r = [(w / 2, 0), (w / 2, s)] + [tuple(p) for p in quad((w / 2, s), (w / 2, s + w * 0.6), (0, h), n)][1:]
    return poly(r + [(-x, y) for x, y in r[-2::-1]])


def relic():
    """A lantern like a chapel, a ruby burning in it, a bat's wings folded at its sides."""
    y0, y1, w = -0.36, 0.22, 0.19
    wall = plate(box(-w, y0, w, y1).difference(affinity.translate(arch_(0.25, 0.46), 0, y0 + 0.05)), 0.018, "stal", bevel=0.012, edge="srebro", sharp=False, rim=0.01)
    tower = join(
        ring(wall.move(0, 0, w), 4),
        ring(turned([(0.03, y0 - 0.02), (0.03, y1), (0.045, y1 + 0.02), (0.022, y1 + 0.05), (0, y1 + 0.16)], "zebro", sides=5, at=(w, 0, w)), 4),
        plate(box(-0.13, y0 + 0.02, 0.13, y1), 0.13, "blona", bevel=0),
        ring(crystal(0.075, 0.36, "rubin", at=(0, y0 + 0.24, 0), sides=6).scale(1, 1, 0.6).move(0, 0, 0.155), 4),
        ring(sweep([v3(-0.1, y0 + 0.05, 0.2), v3(0, y0 + 0.14, 0.215), v3(0.1, y0 + 0.05, 0.2)], 0.011, "zebro", sides=4), 4),
        plate(box(-0.235, -0.235, 0.235, 0.235), 0.03, "stal", bevel=0.02, sharp=False, rim=0.018).turn(x=90).move(0, y0 - 0.01, 0),
        plate(box(-0.225, -0.225, 0.225, 0.225), 0.022, "stal", bevel=0.015, sharp=False, rim=0.012).turn(x=90).move(0, y1 + 0.01, 0),
        # the roof: a ribbed dome with a red lining, a spire, pinnacles
        turned([(0.2, 0), (0.19, 0.08), (0.13, 0.17), (0.05, 0.23)], "blona", at=(0, y1 + 0.02, 0), sides=8, phase=22.5),
        ring(sweep(curve([(0.215, y1 + 0.02, 0), (0.205, y1 + 0.1, 0), (0.14, y1 + 0.19, 0), (0.04, y1 + 0.25, 0)], 6), 0.018, "zebro", sides=4), 8, start=0),
        turned([(0.06, 0), (0.07, 0.03), (0.035, 0.06), (0.04, 0.09), (0.02, 0.13), (0, 0.25)], "zebro", at=(0, y1 + 0.22, 0), sides=6),
        ring(lozenge(0.025, 0.045, 0.02, rim=0.014).turn(x=-20).move(0, y1 + 0.1, 0.195), 4),
        ring(horn([(0.2, y0 - 0.02, 0.0), (0.27, y0 - 0.07, 0), (0.3, y0 - 0.17, 0), (0.37, y0 - 0.17, 0)], 0.04, "zebro", sides=5, n=6, power=0.4), 4, start=45),
    )
    side = wing((0.2, 0.14), (0.32, 0.36), ((0.66, -0.02), (0.56, -0.28), (0.4, -0.34)), (0.22, -0.16), r=0.026, sag=0.24, hook=0.1, bow=0.14)
    side.warp(lambda V: np.stack([V[:, 0], V[:, 1], V[:, 2] - 0.4 * np.maximum(0, V[:, 0] - 0.2) ** 2], 1))
    return join(tower, mirror(join(side, sweep(line((0.18, 0.08, 0), (0.26, 0.16, 0), 2), 0.03, "zebro", sides=5)))).turn(y=90)


# ------------------------------------------------------------------------------------------------ ornaments of rarity

def spur_():
    """A finger of a bat's wing: a knuckle, then a long hooked point."""
    return sweep(curve([(0, 0, 0), (-0.1, 0.34, 0), (-0.06, 0.62, 0), (0.12, 0.86, 0), (0.34, 1, 0)], 6), [0.1, 0.07, 0.105, 0.06, 0.04, 0], "zebro", sides=5, flat=0.8, e=0.6)


def noble_():
    """A panel of a bat's wing: a silver finger, a red membrane with a hollow hem, a second finger."""
    a = [v2(0, 0), v2(-0.09, 0.45), v2(0, 0.8), v2(0.24, 1.0)]
    b = v2(0.5, 0.62)
    hem = scallop(a[-1], b, (0, 0.1), 0.2, 4) + [b] + scallop(b, (0.16, 0.06), (0.0, 0.5), 0.1, 3)
    return join(
        plate(poly([tuple(p) for p in a + hem] + [(0.16, 0.06)]), 0.016, "blona", bevel=0),
        sweep(flat3(a), [0.085, 0.07, 0.055, 0], "srebro", sides=4, e=0.6),
        sweep(flat3([v2(0.0, 0.1), v2(0.56, 0.66)]), [0.05, 0], "srebro", sides=3, e=0.6, caps=(False, False)),
    )


MOTIF = dict(spur=spur_, noble=noble_, trim="zebro", gem="rubin", glow="zar", cloth="wstega")
SPOTS = {
    "sword1h": dict(blade=[(1.0, -0.145, 0.145, 0.058), (1.7, -0.125, 0.125, 0.052), (2.3, -0.14, 0.14, 0.046), (2.55, -0.125, 0.125, 0.04), (3.12, 0, 0, 0.008)], guard=0.5, r=0.1, neck=0.33, guard_t=0.1),
    "saber1h": dict(blade=saber_stations(), guard=0.44, r=0.1, neck=0.33, guard_t=0.09),
    "sword2h": dict(blade=[(1.66, -0.19, 0.19, 0.066), (2.4, -0.19, 0.19, 0.06), (3.2, -0.18, 0.18, 0.05), (3.7, -0.16, 0.16, 0.042), (4.2, 0, 0, 0.008)], guard=1.14, r=0.1, neck=0.96, guard_t=0.14),
    "axe1h": dict(centre=(0, 1.62, 0), socket=1.28, r=0.1), "mace1h": dict(socket=1.1, r=0.1), "flail1h": dict(socket=0.86, r=0.1, centre=(0.52, 1.44, 0), R=0.44),
    "scepter": dict(socket=1.0, r=0.08), "wand": dict(socket=1.0, r=0.075), "axe2h": dict(centre=(0, 2.72, 0), socket=2.3, r=0.1, hands=1.0),
    "hammer2h": dict(centre=(0.01, 2.98, 0), socket=2.45, r=0.1, hands=1.0), "spear2h": dict(socket=2.62, r=0.09, hands=1.0), "staff": dict(socket=2.55, r=0.1, hands=0.65),
    "runestaff": dict(socket=2.45, r=0.1, hands=0.65), "holystaff": dict(socket=2.3, r=0.095, hands=0.65, wings=90),
    "shortbow": dict(limb=curve(SHORT, 15), r=0.09, string=(-0.53, 1.5)), "bow": dict(limb=curve(BOW, 15), r=0.095, string=(-0.62, 2.0)),
    "longbow": dict(limb=curve(LONG, 18), r=0.1, string=(-0.63, 2.46)),
    "crossbow": dict(front=1.54, tip=(0.03, 1.1, 1.03), top=0.12, butt=0.15), "heavycrossbow": dict(front=1.85, tip=(0.02, 1.11, 1.17), top=0.16, side=0.125, butt=0.155),
    "orb": dict(rim=-0.36, sink=0.85), "relic": dict(rim=-0.37, sink=0.8),
}
