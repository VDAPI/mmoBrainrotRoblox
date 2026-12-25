"""Ornaments of rarity: the richer an item, the more its silhouette grows. An ornament is one mesh laid over the plain model.

Common wears nothing. Every higher rarity keeps what the lower one has and adds to it:
  2 unique     fittings, gems, an inlay
  3 heroic     the theme's spurs (claws, thorns, feathers...) at guard, head or rim, and raised runes
  4 legendary  wings of spurs, a crown, hanging ribbons
  5 mythic     a broken halo and shards floating round the working end

A theme gives MOTIF = dict(spur=function -> a spur one stud long along +Y hooked towards +X, noble=the same in a precious material
(the two highest rarities), trim=material of fittings, gem=, glow=,
cloth=material of ribbons or None) and SPOTS = {type: dict(...)}:
  blades            blade=[(y, x left, x right, half thickness), ...], guard=y, r=radius of the grip's end
  heads on a haft   socket=y where the head begins, r=radius of the haft
  bows              limb=[points of the upper limb], r=its radius
  crossbows         front=y of the muzzle, tip=(x, y, z) of the prod's end
Where the measured values do not fit: low=y of the pommel's end (without hanging charms), cheek=half thickness of a head,
wings=degrees about the haft, wing_y / wing_out=where the wings of a staff or mace start, rim=y of the ring on round things.
The rest is measured on the mesh. Nothing may enter the hand's zone (|y| < 0.34 round the grip).
"""
import math

import numpy as np

from geo import *

BLADES = {"sword1h", "saber1h", "sword2h"}
BOWS = {"shortbow", "bow", "longbow"}
CROSSBOWS = {"crossbow", "heavycrossbow"}
LEVELS = (2, 3, 4, 5)
MAX_TRIS = 3600


class Kit:
    """The theme's parts in the sizes asked for: every kind is painted once and copied."""

    def __init__(self, motif):
        self.m = motif
        self.seen = {}

    # parts are built a stud big and worn small: their charts are cut to the size they are seen at, or they would eat the atlas
    SHARE = dict(gem=0.3, collar=0.36, rune=0.35, shard=0.45, spur=0.6, noble=0.8, ribbon=0.7)

    def _one(self, key, make):
        first = key not in self.seen
        if first:
            q = self.SHARE.get(key, 0.8)
            m = make()
            m.UV = [[(u * q, v * q) for u, v in f] for f in m.UV]
            self.seen[key] = m
        return self.seen[key].copy(twin=not first)

    def spur(self, l, fat=1.0):
        return self._one("spur", self.m["spur"]).scale(l * fat, l, l * fat)

    def noble(self, l, fat=1.0):
        """The spur of the two highest rarities, in the theme's precious material."""
        if "noble" not in self.m:
            return self.spur(l, fat)
        return self._one("noble", self.m["noble"]).scale(l * fat, l, l * fat)

    def gem(self, r, flat=0.6):
        """A cut stone in its setting, lying on the XY plane, looking at +Z."""
        def make():
            return join(turned([(1.0, 0), (0.72, 0.42), (0, 0.6)], self.m["gem"], sides=6, smooth=False, e=0.6),
                        turned([(1.36, -0.25), (1.34, 0.1), (0.98, 0.1)], self.m["trim"], sides=7, e=0.7)).turn(x=90)
        return self._one("gem", make).scale(r, r, r * flat / 0.6)

    def rune(self, h):
        """A glowing lozenge with two barbs on the XY plane, h tall."""
        def make():
            a = plate(poly([(0, -0.5), (0.16, 0), (0, 0.5), (-0.16, 0)]), 0.09, self.m["glow"], bevel=0.08, back=False)
            b = plate(poly([(0.12, 0.12), (0.34, 0.36), (0.26, 0.06)]), 0.07, self.m["glow"], bevel=0.04, back=False)
            return join(a, b, b.copy().turn(z=180))
        return self._one("rune", make).scale(h, h, h * 0.6)

    def shard(self, h):
        return self._one("shard", lambda: turned([(0, -0.5), (0.17, -0.08), (0.13, 0.16), (0, 0.5)], self.m["glow"], sides=4, smooth=False, e=0.5)).scale(h)

    def grown(self, h, lean=0.0):
        """A shard rooted at the origin, growing along +Y and leaning towards +X: it always touches what it stands on."""
        return self.shard(h).move(0, 0.36 * h, 0).turn(z=-lean)

    def collar(self, r, y, h):
        def make():
            return turned([(0.86, -0.5), (1.18, -0.44), (1.3, 0), (1.18, 0.44), (0.86, 0.5)], self.m["trim"], sides=9, e=0.75)
        return self._one("collar", make).scale(r, h, r).move(0, y, 0)

    def halo(self, R, thick=0.03, parts=3, gap=24, shard=0.0):
        """A broken ring round the Y axis, its pieces ending in points; shards that tall bridge the breaks."""
        def make():
            a = 360 / parts - gap
            return sweep(arc((0, 0, 0), 1, 0, a, 9, "xz"), lambda t: 0.16 * math.sin(math.pi * min(1, max(0, t))) ** 0.5 + 0.004, self.m["glow"], sides=4, flat=0.45,
                         up=(0, 1, 0), smooth=False, e=0.5)
        one = self._one(f"halo{parts}", make)
        k = thick / 0.16
        # thinner or thicker without changing the ring's radius
        ang = np.arctan2(one.V[:, 2], one.V[:, 0])
        rad = np.hypot(one.V[:, 0], one.V[:, 2])
        q = R + (rad - 1) * k
        one.V = np.stack([q * np.cos(ang), one.V[:, 1] * k, q * np.sin(ang)], 1)
        if shard:
            q = math.radians(360 / parts - gap / 2)
            one = join(one, self.shard(shard).move(R * math.cos(q), 0, R * math.sin(q)))
        return ring(one, parts)

    def ribbon(self, l, w=0.055):
        cloth_ = self.m.get("cloth")
        if not cloth_:
            return None

        def make():
            return ribbon(curve([(0, 0, 0), (0.1, -0.3, 0.05), (0.02, -0.65, -0.05), (0.14, -1, 0.02)], 8), 0.11, cloth_, t=0.02, fray=0.25)
        return self._one("ribbon", make).scale(w / 0.11, l, w / 0.11)

    def fan(self, n, l, a0, a1, fall=0.62, step=0.07, fat=1.0):
        """A wing of n spurs in the XY plane: the first (longest) leans a0 degrees from +Y towards +X, the last a1."""
        out = []
        for i in range(n):
            s = i / max(1, n - 1)
            k = l * (1 - (1 - fall) * s)
            out.append(self.noble(k, fat).turn(z=-(a0 + (a1 - a0) * s)).move(step * s * 0.6 * n / 3, -step * n * s * 0.5, 0.004 * (i % 2)))
        return join(*out)


def both(m):
    """On both faces (+-Z)."""
    return join(m, m.copy().turn(y=180))


def top_at(m, x, z):
    """The highest point of the mesh on the vertical through (x, z), None beside it."""
    best = None
    for f in m.F:
        a = m.V[f[0]]
        for i in range(1, len(f) - 1):
            b, c = m.V[f[i]], m.V[f[i + 1]]
            d = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
            if abs(d) < 1e-9:
                continue
            u = ((x - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (z - a[2])) / d
            v = ((b[0] - a[0]) * (z - a[2]) - (x - a[0]) * (b[2] - a[2])) / d
            if u >= 0 and v >= 0 and u + v <= 1:
                y = a[1] + u * (b[1] - a[1]) + v * (c[1] - a[1])
                best = y if best is None else max(best, y)
    return best


def measured(kind, m, given):
    """SPOTS of an item with everything that can be read off its mesh."""
    s = dict(given)
    lo, hi = m.box()
    s["lo"], s["hi"] = v3(lo[0], given.get("low", lo[1]), lo[2]), hi
    # the foot of a haft: where its middle is and, when it runs to a point, how high it is thick enough for a setting
    low = s["lo"][1]
    end = m.V[(m.V[:, 1] > low - 0.02) & (m.V[:, 1] < low + 0.05)]
    s["foot"] = end[:, (0, 2)].mean(0) if len(end) else np.zeros(2)
    s["point"] = None
    if "low" not in given and len(end) and np.ptp(end[:, (0, 2)], axis=0).max() < 0.09:
        far = np.linalg.norm(m.V[:, (0, 2)] - s["foot"], axis=1)
        thick = m.V[(far > 0.8 * s.get("r", 0.1)) & (m.V[:, 1] < low + 0.6), 1]
        s["point"] = float(thick.min()) if len(thick) else low + 0.15
    if "socket" in s:
        V = m.V[m.V[:, 1] > s["socket"] + 0.02]
        s["hlo"], s["hhi"] = V.min(0), V.max(0)

        def crown(x, z):
            """How high the head reaches above a point (rays, so that big flat faces count too)."""
            t = [top_at(m, x + i, z + j) for i in (-0.03, 0.03) for j in (-0.03, 0.03)]
            t = [q for q in t if q is not None]
            return max(t) if t else float(V[np.argmin(np.hypot(V[:, 0] - x, V[:, 2] - z)), 1])
        s["crown"] = crown
    return s


def work(kind, m, given):
    """Where effects belong (Data/WeaponModels `work`): both ends of the working part and its width along X."""
    s = measured(kind, m, given)
    lo, hi = s["lo"], s["hi"]
    if "blade" in s:
        st = s["blade"]
        a, b = st[0], st[-1]
        ends = ((a[1] + a[2]) / 2, a[0], 0), ((b[1] + b[2]) / 2, b[0], 0)
        width = max(q[2] - q[1] for q in st)
    elif "socket" in s:
        a, b = s["hlo"], s["hhi"]
        c = (a + b) / 2
        ends = (c[0], a[1], c[2]), (c[0], b[1], c[2])
        width = b[0] - a[0]
    elif "limb" in s:
        # tip to tip, horns beyond the last station of the limb included
        p = s["limb"][-1]
        y = max(p[1], min(hi[1], -lo[1]))
        ends = (p[0], -y, 0), (p[0], y, 0)
        width = 4 * s["r"]
    elif "front" in s:
        # a crossbow works with its prod, not with the stock: from one end of it to the other
        x, y, z = s["tip"]
        prod = m.V[(np.abs(m.V[:, 2]) > 0.35 * z) & (m.V[:, 1] > 0.4 * s["front"]), 0]
        ends = (x, y, -z), (x, y, z)
        width = float(np.ptp(prod)) if len(prod) else 0.3
    else:
        c = (lo + hi) / 2
        ends = (c[0], lo[1], c[2]), (c[0], hi[1], c[2])
        width = hi[0] - lo[0]
    return {"from": [round(float(q), 2) for q in ends[0]], "to": [round(float(q), 2) for q in ends[1]], "width": round(float(width), 2)}


# ------------------------------------------------------------------------------------------------ the four steps by kind

def foot(k, s, size):
    """The stone at the end of a haft; a pointed end gets a ring of small ones above the point instead."""
    x, z = s["foot"]
    if s["point"] is None:
        return k.gem(size).turn(x=90).move(x, s["lo"][1] + 0.01, z)
    r = s.get("r", 0.1)
    return join(k.collar(r, s["point"] + 0.03, 0.06), ring(k.gem(size * 0.6).turn(y=90).move(r * 1.2, s["point"] + 0.03, 0), 4, start=45)).move(x, 0, z)


def blade_steps(k, kind, s):
    st = s["blade"]
    ys = [q[0] for q in st]
    y0, y1 = ys[0], ys[-1]
    L = y1 - y0
    big = 1.35 if kind == "sword2h" else 1.0

    def at(y):
        return [float(np.interp(y, ys, [q[i] for q in st])) for i in (1, 2, 3)]
    g = s["guard"]
    r = s["r"]
    low = s["lo"][1]
    zg = s.get("guard_t", 0.12)

    def on_blade(y, piece, up=0.0):
        a, b, t = at(y)
        return both(piece.move(0, 0, t + up)).move((a + b) / 2, y, 0)

    def side(y, piece, out=0.0):
        """On the sharp edge or edges: +X, and -X mirrored."""
        a, b, _ = at(y)
        c = piece.copy()
        c.V[:, 0] *= -1
        return join(piece.move(b - out, y, 0), c.flip().move(a + out, y, 0))
    a, b, t = at(y0 + 0.2 * L)
    w = (b - a) / 2
    two = [
        both(k.gem(0.11 * big).move(0, 0, zg)).move(0, g, 0),
        k.collar(r * 1.08, s.get("neck", g - 0.14 * big), 0.12), k.collar(r * 1.08, low + 0.34 * big, 0.11),
        foot(k, s, 0.095 * big),
        # a langet: a pointed fitting running up the blade
        on_blade(y0 + 0.14 * L, plate(poly([(-w * 0.8, -0.13 * L), (w * 0.8, -0.13 * L), (w * 0.5, 0.0), (0, 0.16 * L), (-w * 0.5, 0.0)]).difference(
            poly([(-w * 0.3, -0.02 * L), (w * 0.3, -0.02 * L), (0, 0.09 * L)])), 0.028, k.m["trim"], bevel=0.012, back=False), -0.012),
        on_blade(y0 + 0.075 * L, k.gem(0.07 * big), 0.012),
    ]
    three = [
        mirror(join(k.spur(0.54 * big).turn(z=-38), k.spur(0.4 * big).turn(z=-74)).move(0.14 * big, g + 0.03, 0.0)),
        *[on_blade(y0 + f * L, k.rune(0.17 * big), -0.004) for f in (0.34, 0.47, 0.6)],
    ]
    four = [
        mirror(k.fan(3, 0.92 * big, 30, 92, 0.52, fat=1.15).move(0.2 * big, g + 0.02, 0.0)),
        side(y0 + 0.17 * L, k.noble(0.32 * big).turn(z=-38), 0.03), side(y0 + 0.27 * L, k.noble(0.24 * big).turn(z=-32), 0.03),
        k.ribbon(0.62 * big), k.ribbon(0.5 * big).turn(y=130) if k.m.get("cloth") else None,
    ]
    for q in four[-2:]:
        if q is not None:
            q.move(0, low + 0.08, 0)
    five = [
        k.halo(0.46 * big, 0.034 * big).turn(x=90).move(0, g + 0.32 * big, 0),
        *[side(y0 + f * L, k.grown(h * big, 34), 0.02) for f, h in ((0.36, 0.42), (0.49, 0.36), (0.61, 0.3), (0.72, 0.24))],
        *[on_blade(y0 + f * L, k.rune(0.13 * big), -0.004) for f in (0.7, 0.79)],
    ]
    return two, three, four, five


def head_steps(k, kind, s):
    """Axes, maces, hammers, flails, scepters, wands, spears and staffs."""
    a, b = s["hlo"], s["hhi"]
    c = s.get("centre")
    c = np.array(c, float) if c else (a + b) / 2
    y, r = s["socket"], s["r"]
    H = b[1] - a[1]
    big = {"wand": 0.55, "scepter": 0.8, "flail1h": 0.8, "axe1h": 0.9, "mace1h": 0.9}.get(kind, 1.2)
    long_ = kind in ("staff", "runestaff", "holystaff", "spear2h")
    low = s["lo"][1]
    R = s.get("R", max(0.3, min(b[2] - a[2], b[0] - a[0]) / 2))
    rs = r + 0.02
    two = [
        k.collar(rs * 1.1, y - 0.03 * big, 0.14 * big), k.collar(rs * 1.1, y - 0.34 * big, 0.11 * big),
        ring(k.gem(0.08 * big + 0.02).turn(y=90).move(rs * 1.2, y - 0.175 * big, 0), 4, start=0 if long_ else 45),
        k.collar(rs * 1.06, low + 0.24 * big, 0.11), foot(k, s, 0.09 * big),
    ]
    three = [ring(k.spur(0.55 * big).turn(z=-58).move(rs, y - 0.05 * big, 0), 4, start=45)]
    room = y - 0.4 * big - s.get("hands", 0.42)
    n = max(0, min(4, int(room / (0.26 * big))))
    three += [ring(k.rune(0.18 * big).turn(y=90).move(r * 0.97, y - (0.5 + 0.26 * i) * big, 0), 2, start=90 * (i % 2)) for i in range(n)]
    four = [
        ring(k.noble(0.55 * big).turn(z=-125).move(rs, y - 0.1 * big, 0), 4, start=0),
        *[k.ribbon(l * big, 0.06 * big + 0.01).turn(y=t).move(0, y - 0.24 * big, 0) for l, t in ((0.75, 20), (0.6, 200)) if k.m.get("cloth")],
    ]
    top = float(b[1])
    if kind in ("axe1h", "axe2h", "hammer2h"):
        # a crest over the head
        four += [both(k.fan(3, 0.6 * big, 12, 62, 0.6).move(0.03, top - 0.18 * big, 0.0)) if kind != "axe1h"
                 else join(k.fan(3, 0.6 * big, 4, -64, 0.65).move(-0.03, top - 0.2 * big, 0))]
        four += [both(k.gem(0.13 * big).move(float(np.clip(c[0], -0.1, 0.2)), c[1], s.get("cheek", (b[2] - a[2]) / 2 - 0.01)))]
    elif kind == "spear2h":
        # low and wide: the spearhead itself stays free
        four += [mirror(k.fan(3, 0.66, 52, 108, 0.6).move(0.06, s.get("wing_y", a[1] + 0.06), 0))]
    elif kind == "flail1h":
        four += [ring(k.spur(0.42).turn(z=-90).move(R * 0.6, c[1], 0), 6, start=30).move(c[0], 0, c[2])]
    else:
        # wings opening beside the head
        four += [ring(k.fan(3, s.get('wing_size', 1.0) * big, 40, 92, 0.55, fat=1.15).move(s.get('wing_out', R * 0.75), s.get('wing_y', a[1] + 0.12 * H), 0), 2, start=s.get("wings", 0))]
    halo = R * 1.28 + 0.06
    if kind in ("axe1h", "axe2h", "hammer2h"):
        halo = min(0.55 * big, halo + 0.2)
    five = [
        k.halo(halo, 0.036 * big + 0.008, shard=0.34 * big).turn(x=14, z=10).move(c[0] if kind not in ("axe1h", "hammer2h") else 0, c[1] if kind not in ("axe1h", "axe2h", "hammer2h") else y + 0.08, c[2]),
        # a crown of shards standing on the top of the head
        *[k.grown(h * big, t).move(x + 0.05 * big * np.sign(t), s["crown"](x + 0.05 * big * np.sign(t), z) - 0.02, z)
          for x, z in [s.get("crown_at", (c[0] if kind == "flail1h" else 0.0, c[2]))] for h, t in ((0.46, 0), (0.34, 34), (0.34, -34)) if kind != "spear2h"],
        k.halo(rs * 2.3, 0.02 * big + 0.006, 3).turn(x=-10).move(0, y - 0.62 * big, 0) if room > 0.4 * big else None,
    ]
    return two, three, four, five


def bow_steps(k, kind, s):
    P = [np.asarray(q, float) for q in s["limb"]]
    r = s["r"]
    al = np.concatenate([[0], np.cumsum([np.linalg.norm(q - p) for p, q in zip(P, P[1:])])])
    big = {"shortbow": 0.82, "bow": 1.0, "longbow": 1.15}[kind]

    def at(t):
        q = t * al[-1]
        p = np.array([np.interp(q, al, [v[i] for v in P]) for i in range(3)])
        d = np.array([np.interp(min(al[-1], q + 0.05), al, [v[i] for v in P]) for i in range(3)]) - np.array(
            [np.interp(max(0, q - 0.05), al, [v[i] for v in P]) for i in range(3)])
        return p, math.degrees(math.atan2(-d[0], d[1]))

    def on(t, piece, out=0.0):
        """piece: +Y runs up the limb, +X away from the archer."""
        p, a = at(t)
        return piece.move(out, 0, 0).turn(z=a).move(*p)
    two = [
        *[on(t, k.collar(r * 1.22, 0, 0.12 * big)) for t in (0.14, 0.38, 0.62)],
        on(0.07, k.gem(0.09 * big).turn(y=90), r * 1.1), on(0.9, k.gem(0.06 * big).turn(y=90), r * 0.75),
    ]
    three = [
        on(0.24, k.spur(0.46 * big).turn(z=-50), r * 0.6), on(0.4, k.spur(0.36 * big).turn(z=-46), r * 0.5),
        *[on(t, both(k.rune(0.15 * big).move(0, 0, r * 0.52))) for t in (0.3, 0.44, 0.55)],
    ]
    four = [
        on(0.12, k.fan(3, 0.85 * big, 26, 84, 0.52, fat=1.1), r * 0.3), on(0.84, k.fan(3, 0.42 * big, 16, 66, 0.62), 0.0),
    ]
    five = [
        *[on(t, k.grown(h * big, 48), r * 0.4) for t, h in ((0.48, 0.44), (0.6, 0.38), (0.71, 0.32), (0.81, 0.26))],
        on(0.98, k.halo(0.17 * big, 0.02)),
    ]
    q = [[mirror(join(*x), "y")] for x in (two, three, four, five)]
    if k.m.get("cloth"):
        q[2].append(k.ribbon(0.55 * big).move(*(at(0.1)[0] * v3(1, -1, 1))))
    string = s.get("string", (P[-1][0], P[-1][1]))
    if string:
        x, y = string
        q[3].append(strand([(x, -y * 0.95, 0), (x, y * 0.95, 0)], 0.02, k.m["glow"]))
    return q


def crossbow_steps(k, kind, s):
    f = s["front"]
    tx, ty, tz = s["tip"]
    big = 1.2 if kind == "heavycrossbow" else 0.96
    z = s.get("side", 0.13 * big)
    butt = s["lo"][1]

    def limb(t, piece):
        """On the prod's right half, t = 0 middle .. 1 end; mirrored to the left."""
        p = v3(tx, f - 0.12 * big + (ty - f + 0.12 * big) * t ** 2, tz * t)
        return mirror(piece.move(*p), "z")
    two = [
        k.gem(0.1 * big).turn(y=90).move(s["hi"][0] - 0.02 if "top" not in s else s["top"], f - 0.12, 0),
        mirror(k.gem(0.1 * big).move(-0.02, f - 0.15 * big, z), "z"),
        limb(0.42, k.collar(0.1 * big, 0, 0.1 * big).turn(x=80)), limb(0.8, k.collar(0.078 * big, 0, 0.08 * big).turn(x=64)),
        mirror(k.gem(0.08 * big).move(-0.1 * big, butt + 0.12 * big, s.get("butt", 0.11 * big)), "z"),
    ]
    out = lambda l, a: k.spur(l).turn(y=-90).turn(x=a)
    three = [
        limb(0.5, out(0.46 * big, 24)), limb(0.72, out(0.36 * big, 34)),
        *[mirror(k.rune(0.15 * big).move(-0.03 * big, y * big, z * 0.82), "z") for y in (0.45, 0.65, 0.85)],
    ]
    four = [
        limb(0.25, k.fan(3, 0.8 * big, 10, 76, 0.55, fat=1.1).turn(y=-90)),
        k.fan(3, 0.42 * big, 10, 70, 0.65).move(0.1 * big, f - 0.05, 0),
        mirror(k.ribbon(0.5 * big).turn(x=0).move(-0.1 * big, f - 0.3 * big, z), "z") if k.m.get("cloth") else None,
    ]
    five = [
        k.halo(0.3 * big, 0.03).move(0.05, f + 0.16 * big, 0), k.halo(0.2 * big, 0.022).move(0.05, f + 0.36 * big, 0),
        limb(0.38, k.grown(0.42 * big)), limb(0.62, k.grown(0.36 * big).turn(x=16)), limb(0.88, k.grown(0.3 * big).turn(x=30)),
    ]
    return two, three, four, five


def shield_steps(k, kind, s, m):
    """Built looking along the face (+Z here), then turned to +X as the shield."""
    from shapely.geometry import LineString as Line
    from shapely.geometry import MultiPoint
    from shapely.geometry import Point
    V = m.V
    flat = np.stack([-V[:, 2], V[:, 1]], 1)
    hull = MultiPoint(s["outline"] if "outline" in s else flat[V[:, 0] < s.get("rim_x", 0.1)]).convex_hull
    cx, cy = s.get("middle", (0.0, float((s["lo"][1] + s["hi"][1]) / 2)))

    def rim(a):
        d = v3(math.cos(math.radians(a)), math.sin(math.radians(a)))
        q = Line([(cx, cy), (cx + 5 * d[0], cy + 5 * d[1])]).intersection(hull.exterior)
        q = q if q.geom_type == "Point" else list(getattr(q, "geoms", [Point(cx, cy)]))[-1]
        return Point(cx, cy).distance(q)

    def face(x, y):
        near = V[np.hypot(flat[:, 0] - x, flat[:, 1] - y) < 0.16]
        return float(near[:, 0].max()) if len(near) else 0.08

    def at(a, piece, share=None, out=0.0, z=None):
        """piece's +Y points away from the middle; share = where between the middle and the rim."""
        R = rim(a) * (share or 1) + out
        x, y = cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))
        return piece.turn(z=a - 90).move(x, y, face(x, y) if z is None else z)
    diag = s.get("corners", (45, 135, 225, 315))
    two = [
        *[at(a, k.gem(0.12), 0.84) for a in diag], *[at(a, k.gem(0.08), 0.88) for a in (0, 90, 180, 270)],
    ]
    three = [
        *[at(a + d, k.spur(0.4).scale(g, 1, 1) if g > 0 else mirror_only(k.spur(0.4)), 0.95, z=0.02) for a in diag for d, g in ((5, -1), (-5, 1))],
        *[at(a, k.rune(0.2), 0.63) for a in (22, 67, 112, 157, 202, 247, 292, 337)],
    ]
    wing = lambda n, l: join(k.fan(n, l, 8, 66, 0.55), mirror_only(k.fan(n, l, 8, 66, 0.55)))
    four = [
        at(90, wing(3, 0.72), 0.93, z=0.03), at(270, wing(2, 0.5), 0.95, z=0.03),
        at(24, wing(3, 0.55), 0.95, z=0.03), at(156, wing(3, 0.55), 0.95, z=0.03),
    ]
    R = max(rim(a) for a in range(0, 360, 15))
    wide, tall = (rim(0) + rim(180)) / 2, (rim(90) + rim(270)) / 2
    five = [
        k.halo(1.0, 0.045, 4, 30, shard=0.3).turn(x=90).turn(z=30).scale(wide * 1.1, tall * 1.04, 1).move(cx, cy, 0.1),
        *[at(a, k.grown(h), 0.95, z=0.05) for a, h in ((52, 0.4), (68, 0.46), (112, 0.46), (128, 0.4), (212, 0.36), (236, 0.42), (304, 0.42), (328, 0.36))],
        k.halo(R * 0.42, 0.026).turn(x=90).move(cx, cy, face(cx, cy) + 0.05),
    ]
    return [[join(*x).turn(y=90)] for x in (two, three, four, five)]


def mirror_only(m):
    m.V[:, 0] *= -1
    return m.flip()


def round_steps(k, kind, s, m):
    """Quiver, orb and relic: things with an axis."""
    V = m.V
    lo, hi = s["lo"], s["hi"]
    H = hi[1] - lo[1]
    y = s.get("rim", {"quiver": 0.7, "orb": -0.2, "relic": 0.02}[kind])
    ry = V[np.abs(V[:, 1] - y) < 0.08]
    sink = s.get("sink", 0.88)
    rx, rz = (float(np.quantile(np.abs(ry[:, 0]), sink)), float(np.quantile(np.abs(ry[:, 2]), sink))) if len(ry) else (0.25, 0.25)

    def radii(h):
        """Half widths at the height h: a quiver narrows to its foot, its lower ornaments must follow."""
        if kind != "quiver" or h > y - 0.2:
            return rx, rz
        q = V[np.abs(V[:, 1] - h) < 0.12]
        if len(q) < 6:
            return rx, rz
        return min(rx, float(np.quantile(np.abs(q[:, 0]), sink))), min(rz, float(np.quantile(np.abs(q[:, 2]), sink)))
    big = {"quiver": 0.8, "orb": 0.5, "relic": 0.5}[kind]
    # the quiver lies on the back: only its flanks and front may grow
    sides = (90, 270) if kind == "quiver" else (0, 72, 144, 216, 288)

    def at(a, piece, out=0.0, y_=y):
        """piece's +X points away from the axis (a = 90 is -Z)."""
        c, q = abs(math.cos(math.radians(a))), abs(math.sin(math.radians(a)))
        x, z = radii(y_)
        return piece.move(x * z / max(1e-6, math.hypot(z * c, x * q)) + out, y_, 0).turn(y=a)
    two = [at(a, k.gem(0.14 * big).turn(y=90)) for a in sides]
    three = [at(a, k.spur(0.42 * big).turn(z=-42), -0.02, y + 0.06 * big) for a in (*sides, *((60, 120, 240, 300) if kind == "quiver" else ()))]
    if kind == "quiver":
        two += [at(a, k.gem(0.1).turn(y=90), -0.05, -1.0) for a in (90, 270)]
        three += [at(a, k.rune(0.24).turn(y=90), -0.02, q) for a in (90, 270) for q in (0.3, 0.02, -0.6)]
        four = [at(a, k.fan(3, 0.9, 14, 74, 0.52, fat=1.1), -0.04, y - 0.05) for a in (90, 270)] + [
            at(a, k.ribbon(0.8), 0.0, y - 0.1) for a in (75, 285) if k.m.get("cloth")]
        four += [at(a, k.spur(0.45).turn(z=-140), -0.06, -1.0) for a in (90, 270)]
        five = [k.halo(0.52, 0.036).move(0, y + 0.22, 0), *[at(a, k.grown(0.42, 44), -0.05, q) for a in (90, 270) for q in (0.2, -0.2, -0.6)]]
    else:
        three += [at(a + 36, k.rune(0.2 * big).turn(y=90), 0.0, y - 0.02) for a in sides]
        four = [at(a + 36, k.fan(2, 0.95 * big, 8, 48, 0.7), -0.02, y) for a in sides]
        top = float(hi[1])
        top_near = top_at(m, 0.004, 0.003) or top
        R = max(rx, rz, 0.3 if kind == "orb" else 0.2) * 1.45
        five = [k.halo(R, 0.026, shard=0.26).turn(x=18).move(0, y + 0.45 * (top - y), 0), k.halo(R * 1.2, 0.02).turn(x=-24, z=12).move(0, y + 0.55 * (top - y), 0),
                ring(k.grown(0.24, 30).move(0.05, top_near - 0.03, 0), 4, start=45), k.grown(0.36).move(0, top_near - 0.02, 0)]
    return two, three, four, five


def tome_steps(k, kind, s, m):
    lo, hi = s["lo"], s["hi"]
    W, H, z = s.get("w", 0.42), s.get("h", 0.53), s.get("face", 0.19)
    corners = [(x, y) for x in (-1, 1) for y in (-1, 1)]
    two = [both(join(*[k.gem(0.075).move(x * (W - 0.08), y * (H - 0.08), z) for x, y in corners])),
           *[k.gem(0.06).turn(y=-90).move(-W - s.get("spine", z - 0.02), y, 0) for y in (-0.26, 0.26)]]
    three = [*[k.spur(0.24).turn(z=-45 - (0 if x * y > 0 else 0)).scale(x, y, 1).move(x * (W - 0.04), y * (H - 0.04), 0.15 * q) for x, y in corners for q in (-1, 1)],
             both(join(k.rune(0.13).move(0, H - 0.1, z - 0.02), k.rune(0.13).move(0, -H + 0.1, z - 0.02)))]
    four = [*[k.fan(3, 0.5, 24, 82, 0.6).scale(x, 1, 1).move(x * (W - 0.02), H - 0.12, 0) for x in (-1, 1)],
            k.ribbon(0.5).move(0.12, -H + 0.04, 0) if k.m.get("cloth") else None]
    five = [k.halo(0.76, 0.036, shard=0.24).turn(x=90).move(0, 0, 0), *[k.grown(0.34 - 0.06 * abs(x), 16 * x).move(x * 0.2, H - 0.03, 0) for x in (-1, 0, 1)],
            *[k.grown(0.24, 62 * x).move(x * (W - 0.02), y, 0) for x in (-1, 1) for y in (-0.2, 0.2)]]
    return two, three, four, five


def dress(kind, m, theme):
    """{rarity: Mesh} for a finished plain model."""
    if not hasattr(theme, "KIT"):
        theme.KIT = Kit(theme.MOTIF)
    k = theme.KIT
    given = theme.SPOTS.get(kind, {})
    kind = given.get("kind", kind)  # a stand-in may be dressed as another type (laki.py)
    s = measured(kind, m, given)
    if "bend" in given:
        s["foot"] = np.zeros(2)
    if kind in BLADES:
        steps = blade_steps(k, kind, s)
    elif kind in BOWS:
        steps = bow_steps(k, kind, s)
    elif kind in CROSSBOWS:
        steps = crossbow_steps(k, kind, s)
    elif kind == "shield":
        steps = shield_steps(k, kind, s, m)
    elif kind == "tome":
        steps = tome_steps(k, kind, s, m)
    elif "socket" in s:
        steps = head_steps(k, kind, s)
    else:
        steps = round_steps(k, kind, s, m)
    out, have = {}, None
    for level, new in zip(LEVELS, steps):
        add = join(*new)
        if "bend" in given:
            add.V = given["bend"](add.V)
        have = add if have is None else join(have.copy(), add)
        out[level] = have
    return out
