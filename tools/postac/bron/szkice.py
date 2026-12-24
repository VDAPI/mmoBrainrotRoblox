"""The second direction of every effect, only as a sketch on a sword (never in the game): meshes in the weapon's frame."""
import math

from bronie import loft, tube


def spike(a, b, r, sides=5):
    return tube([a, [(a[i] * 0.6 + b[i] * 0.4) for i in range(3)], b], [r * 0.7, r, 0.004], sides)


def ciern(long):
    """The Thorn as a bramble: two ice stems wound round the blade, thorns out, gold sap inside."""
    out = []
    for s in (0, math.pi):
        pts = [((0.3 - 0.13 * k / 30) * math.cos(s + k * 0.42), 0.35 + (long + 0.1) * k / 30, (0.3 - 0.13 * k / 30) * math.sin(s + k * 0.42)) for k in range(31)]
        out.append((tube(pts, [0.075 - 0.0018 * k for k in range(31)], 6), "#4F8EF0", 0))
        for k in range(2, 30, 3):
            p = pts[k]
            d = (math.cos(s + k * 0.42), 0.6, math.sin(s + k * 0.42))
            out.append((spike(p, [p[i] + d[i] * 0.34 for i in range(3)], 0.06), "#BFE0FF" if k % 2 else "#F0B23C", k % 2 == 0))
    return out


def platek(long):
    """The Ice Edge as one great snowflake that turns round the guard like a saw."""
    out, y, R = [], 0.55, 1.15
    for k in range(6):
        a = math.tau * k / 6 + 0.2
        c, s = math.cos(a), math.sin(a)

        def p(r, t):
            return (c * r - s * t, y, s * r + c * t)
        out.append((tube([p(0.12, 0), p(R * 0.8, 0), p(R, 0)], [0.05, 0.045, 0.004], 4), "#9BDCF7", 0))
        for r, n in ((0.45, 0.24), (0.72, 0.3)):
            for q in (1, -1):
                out.append((tube([p(r, 0), p(r + n * 0.75, q * n)], [0.04, 0.006], 4), "#DDF2FF", 0))
    ring = [[(math.cos(t) * r, y + h, math.sin(t) * r) for t in (math.tau * j / 6 + 0.2 for j in range(6))] for r, h in ((0.3, -0.03), (0.36, 0), (0.3, 0.03), (0.24, 0), (0.3, -0.03))]
    out.append((loft(ring, False), "#7FD6FF", 1))
    return out


def promienie(long):
    """The Holy Weapon as a half sun of gilded rays behind the guard."""
    out = []
    for k in range(9):
        a = math.radians(-80 + 20 * k)
        n = 1.35 if k % 2 == 0 else 0.95
        d = (0.12, math.cos(a), math.sin(a))
        p = [0.1, 0.5 + d[1] * 0.35, d[2] * 0.35]
        out.append((spike(p, [p[i] + d[i] * n for i in range(3)], 0.075, 4), "#FFF0C0" if k % 2 == 0 else "#E8B24A", k % 2 == 0))
    out.append((tube([(0.1, 0.5 + 0.35 * math.cos(math.radians(a)), 0.35 * math.sin(math.radians(a))) for a in range(-90, 91, 18)], 0.055, 6), "#B8842F", 0))
    return out


ALL = {"weapon_thorn_head": ciern, "weapon_s2_iceedge": platek, "weapon_holy": promienie}
