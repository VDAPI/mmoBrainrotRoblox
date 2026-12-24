"""Stand-ins for the owner's weapon models (they live only in the place): the length and grip of Data/WeaponLooks.assets,
shapes after the item icons. In the weapon's frame (Data/WeaponFx): +Y to the tip, +X the edge. Meshes: (points, faces, colour,
metal)."""
import math

STEEL, IRON, WOOD, LEATHER, BRASS, DARK = "#A9B0BA", "#5F646E", "#5B4330", "#3E2B20", "#A88445", "#33363D"


def loft(rings, close=True):
    n, v, f = len(rings[0]), [], []
    for r in rings:
        v += r
    for k in range(len(rings) - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            f.append((a, b, b + n, a + n))
    if close:
        f += [tuple(range(n))[::-1], tuple(range(len(v) - n, len(v)))]
    return v, f


def tube(points, radius, sides=8, flat=1.0):
    """Round the polyline `points`; `radius` a number or one a point."""
    rings = []
    for k, p in enumerate(points):
        a, b = points[max(0, k - 1)], points[min(len(points) - 1, k + 1)]
        d = [b[i] - a[i] for i in range(3)]
        n = math.sqrt(sum(c * c for c in d)) or 1
        d = [c / n for c in d]
        h = (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)
        u = (d[1] * h[2] - d[2] * h[1], d[2] * h[0] - d[0] * h[2], d[0] * h[1] - d[1] * h[0])
        m = math.sqrt(sum(c * c for c in u))
        u = [c / m for c in u]
        w = (d[1] * u[2] - d[2] * u[1], d[2] * u[0] - d[0] * u[2], d[0] * u[1] - d[1] * u[0])
        r = radius[k] if isinstance(radius, (list, tuple)) else radius
        rings.append([tuple(p[i] + r * (u[i] * math.cos(t) + flat * w[i] * math.sin(t)) for i in range(3))
                      for t in (math.tau * j / sides for j in range(sides))])
    return loft(rings)


def blade(rows):
    """(y, back edge x, front edge x, half thickness): a double-bevelled blade."""
    return loft([[(b, y, 0), ((a + b) / 2, y, t), (a, y, 0), ((a + b) / 2, y, -t)] for y, a, b, t in rows])


def straight(a, b, r, sides=8):
    return tube([(0, a, 0), (0, b, 0)], r, sides)


def sword(lo, hi, w):
    out = [(straight(lo + 0.12, 0.34, 0.075), LEATHER, 0), (tube([(0, lo, 0), (0, lo + 0.08, 0), (0, lo + 0.2, 0)], [0.05, 0.15, 0.06]), BRASS, 1)]
    out.append((tube([(-w * 3.1, 0.52, 0), (-w * 2.2, 0.4, 0), (0, 0.38, 0), (w * 2.2, 0.4, 0), (w * 3.1, 0.52, 0)], [0.04, 0.07, 0.09, 0.07, 0.04]), BRASS, 1))
    out.append((blade([(0.42, -w, w, 0.05), (hi * 0.55, -w * 0.86, w * 0.86, 0.045), (hi * 0.86, -w * 0.7, w * 0.7, 0.035), (hi, -0.01, 0.01, 0.005)]), STEEL, 1))
    out.append((blade([(0.45, -w * 0.25, w * 0.25, 0.062), (hi * 0.7, -w * 0.16, w * 0.16, 0.05)]), IRON, 1))
    return out


def axe(lo, hi, big):
    s = big
    out = [(straight(lo, hi - 0.05, 0.075 + 0.02 * s), WOOD, 0), (straight(lo + 0.05, 0.4, 0.095 + 0.02 * s), LEATHER, 0)]
    c = hi - 0.5 * s
    ed = [(-0.62, 0.42), (-0.36, 0.72), (0, 0.84), (0.34, 0.78), (0.6, 0.56)]
    rings = [[(0.05, c + y * 0.35 * s, 0.09), (0.05, c + y * 0.35 * s, -0.09), (x * s * 0.8, c + y * 0.8 * s, -0.045), (x * s * 0.8, c + y * 0.8 * s, 0.045)] for y, x in ed]
    out.append((loft(rings), IRON, 1))
    rings = [[(x * s * 0.78, c + y * 0.78 * s, 0.05), (x * s * 0.78, c + y * 0.78 * s, -0.05), (x * s, c + y * s, -0.004), (x * s, c + y * s, 0.004)] for y, x in ed]
    out.append((loft(rings), STEEL, 1))
    out.append((tube([(-0.05, c, 0), (-0.32 * s, c + 0.03, 0), (-0.52 * s, c - 0.2 * s, 0)], [0.13 * s, 0.09 * s, 0.01]), IRON, 1))
    out.append((straight(c - 0.2 * s, c + 0.24 * s, 0.13 + 0.03 * s), DARK, 1))
    return out


def hammer(lo, hi):
    c = hi - 0.42
    return [(straight(lo, hi - 0.05, 0.1), WOOD, 0), (straight(lo + 0.05, 0.6, 0.12), LEATHER, 0),
            (loft([[(x, c + y, z) for y, z in ((-h, -h), (h, -h), (h, h), (-h, h))] for x, h in ((-0.75, 0.3), (-0.62, 0.42), (-0.35, 0.34), (0.35, 0.34), (0.62, 0.42), (0.75, 0.3))]), IRON, 1),
            (loft([[(x, c + y, z) for y, z in ((-.38, -.38), (.38, -.38), (.38, .38), (-.38, .38))] for x in (-0.12, 0.12)]), BRASS, 1)]


def staff(lo, hi):
    n = 9
    wob = [(0.04 * math.sin(k * 1.7), lo + (hi - 0.75 - lo) * k / n, 0.04 * math.cos(k * 1.3)) for k in range(n + 1)]
    out = [(tube(wob, 0.085), WOOD, 0), (straight(-0.3, 0.35, 0.115), LEATHER, 0), (straight(hi - 0.95, hi - 0.72, [0.12, 0.17]), BRASS, 1)]
    for k in range(4):
        a = math.tau * k / 4 + 0.4
        c, s = math.cos(a), math.sin(a)
        out.append((tube([(0.1 * c, hi - 0.8, 0.1 * s), (0.4 * c, hi - 0.5, 0.4 * s), (0.36 * c, hi - 0.18, 0.36 * s), (0.16 * c, hi, 0.16 * s)], [0.07, 0.065, 0.05, 0.012], 6), IRON, 1))
    ball = [[(r * math.cos(t), hi - 0.42 + y, r * math.sin(t)) for t in (math.tau * j / 10 for j in range(10))]
            for y, r in ((-0.22, 0.03), (-0.14, 0.17), (0, 0.22), (0.14, 0.17), (0.22, 0.03))]
    out.append((loft(ball), "#4C7FA8", 0))
    return out


def bow(lo, hi):
    out = [(straight(-0.36, 0.36, 0.1), LEATHER, 0)]
    for s in (1, -1):
        L = hi
        pts = [(0.0, 0.3 * s, 0), (0.05, 0.4 * L * s, 0), (-0.05, 0.65 * L * s, 0), (-0.25, 0.87 * L * s, 0), (-0.22, L * s, 0)]
        out.append((tube(pts, [0.1, 0.09, 0.075, 0.055, 0.02], 8, 0.8), WOOD, 0))
        out.append((tube([(-0.12, 0.74 * L * s, 0), (-0.24, 0.88 * L * s, 0), (-0.16, L * 1.0 * s, 0)], [0.075, 0.075, 0.01], 6), BRASS, 1))
    out.append((tube([(-0.25, -0.9 * hi, 0), (-0.25, 0.9 * hi, 0)], 0.012, 4), "#D8D2C0", 0))
    return out


def crossbow(lo, hi, z):
    out = [(loft([[(a, y, -w), (b, y, -w), (b, y, w), (a, y, w)] for y, a, b, w in ((lo, -0.3, 0.02, 0.1), (lo + 0.4, -0.2, 0.06, 0.09), (0.2, -0.08, 0.1, 0.1), (hi - 0.05, -0.06, 0.1, 0.09))]), WOOD, 0)]
    out.append((tube([(0.03, hi - 0.42, -z), (0.03, hi - 0.2, -z * 0.7), (0.03, hi - 0.08, 0), (0.03, hi - 0.2, z * 0.7), (0.03, hi - 0.42, z)], [0.03, 0.06, 0.085, 0.06, 0.03], 6), IRON, 1))
    out.append((tube([(0.08, hi - 0.42, -z), (0.13, 0.25, 0), (0.08, hi - 0.42, z)], 0.012, 4), "#D8D2C0", 0))
    out.append((tube([(0.14, 0.2, 0), (0.14, hi + 0.05, 0)], 0.03, 6), STEEL, 1))
    out.append((straight(hi - 0.25, hi - 0.02, 0.13), DARK, 1))
    return out


def make(kind, length, grip):
    lo, hi = -grip * length, (1 - grip) * length
    if kind in ("sword1h", "saber1h", "dagger"):
        return sword(lo, hi, 0.13 if kind != "dagger" else 0.09)
    if kind == "sword2h":
        return sword(lo, hi, 0.2)
    if kind == "spear2h":
        return [(straight(lo, hi - 0.8, 0.075), WOOD, 0), (straight(hi - 1.05, hi - 0.75, 0.11), BRASS, 1),
                (blade([(hi - 0.85, -0.06, 0.06, 0.05), (hi - 0.62, -0.22, 0.22, 0.05), (hi, -0.01, 0.01, 0.005)]), STEEL, 1)]
    if kind in ("axe1h", "axe2h"):
        return axe(lo, hi, 0.72 if kind == "axe1h" else 1.12)
    if kind in ("hammer2h", "mace1h"):
        return hammer(lo, hi)
    if "staff" in kind:
        return staff(lo, hi)
    if "crossbow" in kind:
        return crossbow(lo, hi, 0.95 if kind == "crossbow" else 1.2)
    return bow(lo, hi)
