"""Collision boxes of the v3 boulders: a tilted box per stone (two where its top is broken aslant), fitted to its walkable top.
    python3 collide.py      -> kolizja_v3.txt: the boxes at model scale 1 in the slot's axes (Kit filler: turn 180), origin = the
water level; CFrame.Angles order; and how far the drawn stone stands over / under the boxes and over today's ball."""
import math, os, random
import build as B
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
STEP, DEPTH = 0.2, 5.0
C = Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0)))      # Blender -> the slot, the model turned 180 (Kit filler)


def tree(faces):
    V, F = [], []
    for f in faces:
        F.append(range(len(V), len(V) + len(f[2])))
        V += f[2]
    return BVHTree.FromPolygons(V, [list(f) for f in F])


def tops(t):
    out = {}
    for i in range(-25, 26):
        for j in range(-25, 26):
            h = t.ray_cast(Vector((i * STEP, j * STEP, 9)), Vector((0, 0, -1)))[0]
            if h and h.z > 0.25:
                out[i, j] = h.z
    return out


def rot(p):
    return Matrix.Rotation(p[5], 3, 'Z') @ Matrix.Rotation(p[6], 3, 'X') @ Matrix.Rotation(p[7], 3, 'Y')


def boxtop(p, R, x, y):
    """height of the box's upper surface over (x, y), None off it; p = top centre xyz, half x, half y, 3 angles, depth"""
    lo, hi = -99.0, 99.0
    d = R.transposed() @ Vector((0, 0, 1))
    o = R.transposed() @ Vector((x - p[0], y - p[1], -p[2]))
    for a, b, l, h in ((o.x, d.x, -p[3], p[3]), (o.y, d.y, -p[4], p[4]), (o.z, d.z, -p[8], 0)):
        if abs(b) < 1e-9:
            if not l <= a <= h:
                return None
            continue
        s, e = sorted(((l - a) / b, (h - a) / b))
        lo, hi = max(lo, s), min(hi, e)
    return hi if hi > lo else None


def cost(p, T):
    """p = one or two boxes, 9 numbers each"""
    H, c = {}, 0.0
    for b in (p[k:k + 9] for k in range(0, len(p), 9)):
        if min(b[3], b[4]) < 0.4:
            return 1e9
        R, r = rot(b), b[3] + b[4] + 1
        for i in range(int((b[0] - r) / STEP), int((b[0] + r) / STEP) + 1):
            for j in range(int((b[1] - r) / STEP), int((b[1] + r) / STEP) + 1):
                h = boxtop(b, R, i * STEP, j * STEP)
                if h and h > H.get((i, j), 0.0):
                    H[i, j] = h
    for k, h in H.items():
        if k not in T and h > 0.25:
            c += 0.35 * min(h, 1.5) ** 1.5        # an invisible ledge
    for k, z in T.items():
        e = z - H.get(k, 0)
        c += (1.6 * min(e, 1.2) if e > 0 else -1.2 * e) ** 2 * 2
    return c


def fit(T, start, r):
    p, best = start, cost(start, T)
    s = [0.4, 0.4, 0.3, 0.3, 0.3, 0.2, 0.15, 0.15, 0] * (len(p) // 9)
    n = 1500 * (len(p) // 9) ** 2
    for k in range(n):
        f = math.exp(-4.5 * k / n) + 0.03
        q = [a + r.gauss(0, b * f) * (r.random() < 0.4) for a, b in zip(p, s)]
        c = cost(q, T)
        if c < best:
            p, best = q, c
    return p


def main():
    B.VER, out, r = 'v3', [], random.Random(1)
    for n in ('glaz_a', 'glaz_b', 'glaz_c'):
        g = B.V3[n]()
        P = []
        for solid, faces, _ in g.rocks:
            t = tops(tree(faces))
            area = lambda f: sum((a - f[2][0]).cross(b - f[2][0]).length / 2 for a, b in zip(f[2][1:], f[2][2:])) * f[1].z
            up = sorted((f for f in faces if not f[0] and f[1].z > 0.5), key=area, reverse=True)
            up = up[:2] if n == 'glaz_a' and not P else [None]
            zmin = min(q.z for f in faces for q in f[2])
            S = []
            for f in up:
                W = {k: z for k, z in tops(tree([f])).items() if k in t and abs(t[k] - z) < 0.01} if f else t
                f = f or max((f for f in faces if not f[0]), key=area)
                c = sum(f[2], Vector()) / len(f[2])
                yaw = max((b - a for a, b in zip(f[2], f[2][1:] + f[2][:1])), key=lambda e: e.length)
                h = (len(W) * STEP * STEP) ** 0.5 / 2
                x, y = (sum(k[i] for k in W) / len(W) * STEP for i in (0, 1))
                S += [x, y, c.z, h, h, math.atan2(yaw.y, yaw.x), 0.0, 0.0, min(DEPTH, c.z - zmin) if zmin > -1 else DEPTH]
            S = min((fit(t, S, r) for _ in range(4)), key=lambda p: cost(p, t))
            P += [S[k:k + 9] for k in range(0, len(S), 9)]
        T = tops(tree([f for _, fs, _ in g.rocks for f in fs]))
        rs = [rot(p) for p in P]
        ball = lambda x, y, top=1.95, bed=-3: bed + (top - bed) * math.sqrt(max(0, 1 - (x / 3.15) ** 2 - (y / 2.55) ** 2))
        inner = [k for k in T if all((k[0] + a, k[1] + b) in T for a in (-2, 0, 2) for b in (-2, 0, 2))]
        I = sorted(T[k] - max(boxtop(p, R, k[0] * STEP, k[1] * STEP) or 0 for p, R in zip(P, rs)) for k in inner)
        O = sorted(T[k] - ball(k[0] * STEP, k[1] * STEP) for k in inner)
        q = lambda L, f: L[int(f * (len(L) - 1))]
        out.append(f'{n}: stone over the boxes, 0.4 in from its edge: median {q(I, .5):.2f}, 5%..95% {q(I, .05):.2f}..{q(I, .95):.2f}, worst {I[0]:.2f}..{I[-1]:.2f}; over today\'s ball median {q(O, .5):.2f}, 95% {q(O, .95):.2f}')
        for p, R in zip(P, rs):
            c = R @ Vector((0, 0, -p[8] / 2)) + Vector(p[:3])
            M = C @ R @ C.transposed()
            c = C @ c
            ry = math.asin(M[0][2])
            rx, rz = math.atan2(-M[1][2], M[2][2]), math.atan2(-M[0][1], M[0][0])
            out.append('\t{ %s },' % ', '.join(f'{x:.2f}'.rstrip('0').rstrip('.') for x in (2 * p[3], p[8], 2 * p[4], *c)) .replace(' },', '') + ''.join(f', {math.degrees(a):.0f}' for a in (rx, ry, rz)) + ' },')
    out = [o.replace(' },, ', ', ') for o in out]
    open(os.path.join(HERE, 'kolizja_v3.txt'), 'w').write('\n'.join(out) + '\n')
    print('\n'.join(out))


main()
