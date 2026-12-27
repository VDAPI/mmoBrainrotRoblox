"""Goblin Stalker (outfit_hunter_meadows), from Grimrok: brown scrap plates, dirty linen with ochre war stripes, a heap of boar fur
and great tusks on the left shoulder, a set wolf trap on the shoulder blade, three bone stripes over the left half of the skirt.

The shoulder is the left one: the game's quiver (WeaponLooks.MOUNTS.quiver) stands behind the right one
and hides the back down to the belt, so Grimrok's mark lies below it.
Axes: +Y the back, +X the figure's left, Z up."""

import math

import numpy as np

import barwniki as D
from nagrody import Ornament, cells, fbm, grid, noise, step
from nagrody_stroje import swatch

L = D.hex_lin
BONE, OCHRE, RUST, IRON, MOSS = "#E6DCC0", "#80582A", "#5C4129", "#3A322D", "#46432A"

# the flap with the mark: its top and hem, its sides at z = -0.2 (it leans with the stripes)
FLAP = {"z0": 0.15, "z1": -0.21, "x0": 0.055, "x1": 0.845}
# the trap: its middle, half its length and width; `turn`: its outer side stands off the back, so the arm swings by in the run
TRAP = {"x": 0.51, "y": 0.605, "z": 1.29, "lean": 102, "turn": 12, "long": 0.41, "wide": 0.325}



def mark(x, z, k):
    """How far (x, z) of the flap is from the middle of the mark's stripe `k` (-1, 0, 1), across it. They lean out to the hem."""
    return (x - 0.45 - 0.265 * k + 0.38 * (z + 0.2)) * 0.935


def plates(p, layer):
    """Riveted scrap plates: uneven rows and columns round the chest, each its own rust; dark gaps, a worn lower edge."""
    on = p.pl.of(layer).astype(float)
    turn = np.arctan2(p.x, p.y) / math.pi  # 0 the back's middle, +-1 the breast
    z = p.z + 0.05 * np.sin(turn * 9) + 0.02 * (noise(p.P, 3, 4) - 0.5)
    row = np.floor((z + 0.2) / 0.47)
    v = (z + 0.2) / 0.47 - row
    col = turn * 3.5 + 0.5 * (row % 2) + 0.25 + 0.08 * (v - 0.5) * np.where(row % 2, 1, -1)
    k = np.floor(col)
    u = col - k
    who = np.abs(np.sin(row * 12.99 + k * 78.23) * 43758.5) % 1
    n = fbm(p.P, 5.0, 3, 4)
    grain = 0.7 + 0.6 * fbm(p.P, 16, 8, 3)
    old = np.clip(D.lum(p.c) / 0.075, 0.35, 1.5) ** 0.5
    t = step(0.30, 0.70, n + 0.7 * (who - 0.5))[..., None]
    c = L(IRON) * (1 - t) + L(RUST) * t
    c = c + (L("#7A5230") - c) * (0.60 * step(0.62, 0.78, fbm(p.P, 9, 12, 3)))[..., None]
    p.lay(c * (grain * old * (0.85 + 0.3 * who))[..., None], on)
    side = np.minimum(u, 1 - u) * 0.8
    edge = np.minimum(np.minimum(v, 1 - v) * 0.47, side)
    p.shade(1.7, on * step(0.075, 0.045, edge) * step(0.012, 0.03, edge) * (0.4 + 0.6 * noise(p.P, 7, 2)))
    p.lay("#120D0A", on * step(0.030, 0.014, edge))
    d = np.hypot((np.abs(u - 0.5) - 0.36) * 0.8, (np.abs(v - 0.5) - 0.32) * 0.47)
    p.lay("#17100C", on * step(0.056, 0.046, d) * 0.8)
    p.lay("#A08D78", on * step(0.036, 0.028, d))


def stripe(p, layer, at, colour, wide, rag=0.05, worn=0.55, seed=5):
    """Hand-painted stripes: `at` the distance from the stripe's middle; brushed ends, worn through in blots."""
    on = p.pl.of(layer).astype(float)
    a = step(wide + 0.012, wide - 0.012, np.abs(at) + rag * (fbm(p.P, 9, seed) - 0.5))
    a = a * step(worn - 0.27, worn - 0.17, fbm(p.P * (3, 3, 3), 4, seed + 3, 4))
    y = np.clip(D.lum(p.c) / 0.12, 0.6, 1.25)
    p.lay(L(colour) * (0.82 + 0.3 * fbm(p.P, 14, 2))[..., None] * (0.70 + 0.35 * y)[..., None], on * a)


def shirt(p, dye):
    """The breast in the jerkin's opening: a middle seam with crossed stitches, three ochre chevrons, a dark bound neck."""
    front = dye * (p.y < -0.05) * (np.abs(p.x) < 0.62) * step(0.55, 0.65, p.z)
    for k in (0, 1, 2):
        q = p.z - 1.36 - 0.155 * k - 0.42 * np.abs(p.x) + 0.03 * (fbm(p.P, 9, 30 + k) - 0.5)
        p.lay(L("#7A4E22") * (0.75 + 0.5 * fbm(p.P, 14, 2))[..., None], front * step(0.046, 0.030, np.abs(q)) * step(0.22, 0.34, fbm(p.P, 11, 31, 3)))
    p.lay("#2A1D12", front * step(0.016, 0.008, np.abs(p.x)))
    row = (p.z / 0.095) % 1 - 0.5
    for s in (1, -1):
        p.lay("#33230F", front * step(0.020, 0.012, np.abs(row * 0.095 - s * 0.55 * p.x)) * step(0.075, 0.062, np.abs(p.x)))
    p.lay(L("#3E2818") * (0.7 + 0.6 * fbm(p.P, 12, 6))[..., None], dye * (np.abs(p.x) < 0.62) * step(1.735, 1.750, p.z))


def paint(p):
    p.even[p.pl.of("Kubrak")] = 1  # stitches and tooling of the forest jerkin: under the plates nothing of them stays
    dye = p.pl.of("Kaftan")
    wool = np.clip(D.lum(p.c) / 0.028, 0.5, 1.5) ** 0.65
    # sackcloth: thick crossed threads and dirt, so the breast and the sleeves are never taken for skin
    weave = (0.5 + 0.5 * np.sin(p.z * 105)) * (0.35 + 0.65 * noise(p.P * (5, 5, 1), 3, 21)) + (0.5 + 0.5 * np.sin(np.arctan2(p.x, p.y) * 62)) * 0.5
    dirt = step(0.42, 0.68, fbm(p.P, 3.2, 17, 4))
    linen = L("#A08B66") * (wool * (0.78 + 0.44 * fbm(p.P, 6, 7, 4)) * (0.81 + 0.16 * weave) * (1 - 0.34 * dirt))[..., None]
    p.c[dye] = linen[dye]
    p.m[dye] = 1
    skirt = dye * step(-0.02, -0.10, p.z - 0.36 * (p.y > 0.0))  # the skirt's torn mossy half: green only here and in the rags
    turn = np.arctan2(p.x, p.y)
    wave = lambda k, s: np.abs((turn * k + s) % 1 - 0.5) * 2 - 0.5  # noqa: E731
    rag = p.z + 0.34 + 0.16 * wave(1.27, 0.1) + 0.34 * wave(3.02, 0.3) + 0.14 * wave(7.7, 0.2) + 0.08 * (fbm(p.P, 7, 9) - 0.5)
    rag = rag - 0.42 * step(0.0, 0.30, p.y)  # behind it is all moss: the ground of the mark
    p.even[dye & (p.z < 0.0)] = 1  # the embroidered hem
    p.lay(L(MOSS) * (0.6 + 0.8 * fbm(p.P, 9, 4, 4))[..., None] * np.clip(wool, 0.6, 1.3)[..., None], skirt * step(0.012, -0.012, rag))
    p.lay("#1E2212", skirt * step(0.035, 0.0, np.abs(rag - 0.015)) * 0.75)
    plates(p, "Kubrak")
    shirt(p, dye)
    # the skirt's back stays plain moss under the ornament's flap with Grimrok's mark; nothing on the jerkin's flaps: they share
    # their texels all round the waist, a stripe there would come out in front too. Ochre stripes on the right sleeve
    for k in (-1, 0, 1):
        q = p.z - 1.10 - 0.24 * k - 0.45 * p.y
        stripe(p, "Kaftan", np.where((p.x < -0.72) & (p.z > 0.6), q, 9), OCHRE, 0.066, 0.05, 0.50, 9 + k)
    p.swap(["Koszula"], [("#C8C0A8 #8A8470", "#8A7850")])
    p.swap(["Spodnie"], [("#3A3430 #1E1A18", "#33271E")])
    p.swap(["Karwasze"], [("#7A6A5C #4A3E36 #8E8074", "#C4B48E"), ("#2A1E18", "#3A2418"), ("#8AA070", "#8A7040")], g=1.1)  # ribs of bone
    p.swap(["Buty"], [("#A09A84 #C8C2AC", "#BDAF8C"), ("#4A3828 #2E2018 #5A4634", "#4A2C1A")])
    p.swap(["Pas"], [("#4A3020 #2E1C14 #6A4A30", "#4A2A18"), ("#C89A40 #E0B860", "#8E5A34"), ("#C8C0A8", BONE)])
    mud = p.pl.of("Buty", "Spodnie").astype(float) * step(-1.55, -2.1, p.z + 0.35 * (fbm(p.P, 5, 3) - 0.5))
    p.lay("#4E4028", mud * 0.55)


def ornament(worn):
    o = Ornament()
    o.sharp = 48
    rng = np.random.default_rng(8)
    unit = lambda q: np.array(q, float) / np.linalg.norm(q)  # noqa: E731

    # the fur: from the nape (right of it stands the quiver) a heap on the left shoulder, down on the breast
    keys = [(0.12, 0.50, 1.77, 0.0), (0.24, 0.52, 1.78, 0.12), (0.34, 0.55, 1.77, 0.19), (0.50, 0.49, 1.78, 0.25), (0.74, 0.34, 1.77, 0.29),
            (0.92, 0.02, 1.72, 0.33), (0.80, -0.32, 1.66, 0.27), (0.56, -0.54, 1.50, 0.20), (0.40, -0.62, 1.28, 0.13), (0.34, -0.62, 1.10, 0.0)]
    pts = [np.array(k[:3]) for k in keys]
    r = [k[3] for k in keys]
    o.tube(pts, [0.0, *r[1:]], 8, "futro", up=(0, 0, 1), caps=False)
    for i in range(1, 9):
        t = unit(pts[i + 1] - pts[i - 1])
        out = unit(np.cross(t, (0, 0, 1))) * (1 if np.cross(t, (0, 0, 1)) @ (pts[i] - (0, 0, pts[i][2])) > 0 else -1)
        for up in (-0.55, 0.15, 0.80, 2.2):
            for s in (-0.5, 0.0, 0.5) if up < 2 else (-0.4, 0.3):
                d = unit(out + (0, 0, up + rng.uniform(-0.15, 0.15)))
                b = pts[i] + (pts[min(i + 1, 9)] - pts[i]) * max(s, 0) + (pts[i] - pts[i - 1]) * min(s, 0) + d * r[i] * 0.80
                long = (0.22 + 0.55 * r[i]) * rng.uniform(0.8, 1.2) * (0.45 if up < 0 and i in (4, 5) else 1)  # short over the arm
                end = b + d * 0.35 * long + t * rng.uniform(-0.06, 0.06) - (0, 0, (0.95 if up < 2 else 0.35) * long) + out * (0 if up < 2 else 0.9 * long)
                if end[1] > 0.3 and np.hypot((end[0] - TRAP["x"]) / TRAP["wide"], (end[2] - TRAP["z"]) / TRAP["long"]) < 0.98:
                    continue  # it would hang over the trap's teeth
                o.leaf(b, end, t, 0.055 + 0.16 * r[i], "kosmyk", 0.05, d)

    # the rusted cap on the shoulder: two riveted lames that the tusks are bolted through
    c = np.array([0.93, 0.0, 1.50])

    def lame(a0, a1, r0, r1, tile):
        n, rows = 7, 3
        at = lambda i, k: c + np.array([math.cos(math.radians(a0 + (a1 - a0) * k / rows)) * (r0 + (r1 - r0) * k / rows) * math.cos(f(i)),  # noqa: E731
                                        math.cos(math.radians(a0 + (a1 - a0) * k / rows)) * (r0 + (r1 - r0) * k / rows) * math.sin(f(i)) * 1.08,
                                        math.sin(math.radians(a0 + (a1 - a0) * k / rows)) * (r0 + (r1 - r0) * k / rows)])
        f = lambda i: math.radians(-88 + 176 * i / n)  # noqa: E731
        for i in range(n):
            for k in range(rows):
                q = [at(i, k), at(i + 1, k), at(i + 1, k + 1), at(i, k + 1)]
                uv = [(i / n, k / rows), ((i + 1) / n, k / rows), ((i + 1) / n, (k + 1) / rows), (i / n, (k + 1) / rows)]
                nrm = np.cross(q[1] - q[0], q[2] - q[0])
                if nrm @ (q[0] - c) < 0:
                    q, uv = q[::-1], uv[::-1]
                o.both(q, tile, uv) if k == 0 else o.face(q, tile, uv)
    lame(-6, 42, 0.52, 0.46, "blacha")
    lame(26, 72, 0.53, 0.42, "blacha")

    def tusk(base, go, bend, long, thick):
        """A tusk: starts along `go`, turns towards `bend`; an iron ring at its root."""
        go, bend = unit(go), unit(bend)
        n = 6
        q = [np.array(base, float)]
        for i in range(n):
            q.append(q[-1] + unit(go * (1 - i / (n - 1)) + bend * (i / (n - 1)) * 1.0) * long / n)
        o.tube(q, [thick * w for w in (0.92, 1.0, 0.93, 0.80, 0.60, 0.34, 0.0)], 7, "kiel", caps=False, up=(0.2, 1, 0.1))
        o.tube([q[0] + unit(go) * 0.02, q[0] + unit(go) * 0.11], thick * 1.22, 7, "obrecz", up=(0.2, 1, 0.1))
    # three great ones fanned over the shoulder, two small on the back's side
    tusk((0.80, 0.20, 1.90), (0.45, 0.30, 0.7), (-0.22, 0.05, 1), 1.04, 0.155)
    tusk((1.12, 0.10, 1.82), (1, 0.15, 0.35), (0.12, 0.0, 1), 0.98, 0.155)
    tusk((1.27, 0.02, 1.56), (1, 0.05, -0.05), (0.45, 0.0, 1), 0.72, 0.125)
    tusk((1.02, -0.32, 1.80), (0.6, -0.8, 0.3), (0.10, -0.25, 1), 0.52, 0.09)

    # mossy rags hanging from the fur over the shoulder blade
    def rag(x0, x1, z0, z1, out, teeth, slant=0.0):
        n = teeth * 2
        up = [np.array(worn.back(x0 + (x1 - x0) * i / n, min(z0, 1.55), out)) for i in range(n + 1)]
        for q in up:
            q[2] = z0
        low = []
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n + slant
            z = z1 + (0.20 + 0.12 * rng.random() if i % 2 else 0.10 * rng.random())
            low.append(np.array([x, worn.back(min(x, 0.70), z, out + 0.03)[1] + 0.03 * (i % 2), z]))
        for i in range(n):
            uv = [(i / n, 1), (i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, 1)]
            o.both([up[i], up[i + 1], low[i + 1], low[i]], "szmata", [uv[0], uv[3], uv[2], uv[1]])
    rag(0.34, 0.72, 1.70, 0.34, 0.05, 3)

    # the flap from under the belt over the skirt's left half with Grimrok's three stripes. On the torso, so the stripes stay in
    # sight in the run, when the leg takes the skirt forward; it stands off the skirt for the leg that goes back and, at the side, for her hips
    n, hem = 8, FLAP["z1"]
    lie = lambda x, z: max(h[1] for h in (worn.back(min(max(x + e, 0.063), 0.79), max(z, -0.12) + 0.003) for e in (-0.05, 0, 0.05)) if h)  # noqa: E731
    rows = []
    for z, out in ((FLAP["z0"], 0.075), (-0.01, 0.13), (hem, 0.20)):
        row = []
        for i in range(n + 1):
            x = FLAP["x0"] + (FLAP["x1"] - FLAP["x0"]) * i / n - 0.38 * (z + 0.2)
            low = z + (0.035 * (i % 2) if z == hem else 0)
            row.append((np.array([x, lie(x, z) + out + 0.30 * max(x - 0.45, 0) + (z == hem) * 0.4 * max(0.40 - x, 0), low]), (i / n, (low - hem) / (FLAP["z0"] - hem))))
        rows.append(row)
    for a, b in zip(rows, rows[1:]):
        for i in range(n):
            q = [a[i], a[i + 1], b[i + 1], b[i]]
            o.both([k[0] for k in q][::-1], "znak", [k[1] for k in q][::-1])

    # the trap, set: two jaws open into a ring, three great teeth each, the pan on its cross bar between them. It leans as the quiver does
    lean = math.radians(TRAP["lean"])
    ax, az = np.array([math.cos(lean), 0, math.sin(lean)]), unit((-math.sin(lean), -math.tan(math.radians(TRAP["turn"])), math.cos(lean)))  # from hinge to hinge | across
    mid = np.array([TRAP["x"], TRAP["y"], TRAP["z"]])
    R, wide = TRAP["long"], TRAP["wide"]
    # the fur roll it is tied on fills the gap to the back; narrow, for the arm swings by outside it
    root = mid - ax * 0.03 - (0.05, 0, 0)
    root[1] = worn.back(root[0], root[2])[1] - 0.03
    o.tube([root, (root + mid) / 2 - (0.01, 0, 0), mid - (0.02, 0.05, 0)], [0.33, 0.38, 0.40], 10, "futro", 0.66, up=(1, 0, 0), caps=False)
    bed = [mid + ax * math.cos(q) * R + az * math.sin(q) * wide - (0, 0.045, 0) for q in np.arange(12) * math.pi / 6]
    o.both(bed if np.cross(bed[1] - bed[0], bed[2] - bed[0])[1] > 0 else bed[::-1], "tlo",
           [(0.5 + 0.45 * math.cos(q), 0.5 + 0.45 * math.sin(q)) for q in np.arange(12) * math.pi / 6])
    at = lambda q, s, y=0.0: mid + ax * math.cos(q) * R + az * s * (0.02 + math.sin(q) * wide) + (0, 0.02 + 0.03 * math.sin(q) + y, 0)  # noqa: E731
    for s in (1, -1):
        o.tube([at(math.radians(6 + 168 * i / 10), s) for i in range(11)], 0.088, 5, "zelazo", 0.8, up=(0, 1, 0))
        for i in range(3):
            q = math.radians(42 + 48 * i)
            b, t = at(q, s), unit(at(q + 0.1, s) - at(q - 0.1, s))
            tip = b - az * s * (0.05 + 0.20 * math.sin(q)) - ax * math.cos(q) * 0.13 + (0, 0.04, 0)
            w, f = 0.150, np.array([0, 1.0, 0])
            tri = [b + t * w - f * 0.01, b - t * w - f * 0.01, b + f * 0.060]
            for u, v in ((0, 2), (2, 1), (1, 0)):
                g = [tri[u], tri[v], tip]
                if np.cross(g[1] - g[0], g[2] - g[0]) @ ((g[0] + g[1]) / 2 - sum(tri) / 3) < 0:
                    g = [g[1], g[0], g[2]]
                o.face(g, "zab", [(0, 0), (1, 0), (0.5, 1)])
    o.tube([mid - ax * R * 0.95 - (0, 0.01, 0), mid + ax * R * 0.95 - (0, 0.01, 0)], 0.045, 4, "blacha", 0.6, up=(0, 1, 0), caps=False)
    o.tube([mid, mid + (0, 0.04, 0)], 0.10, 8, "zelazo", up=(1, 0, 0))
    for s in (1, -1):  # the hinges
        e = mid + ax * s * R
        o.tube([e - (0, 0.05, 0), e + (0, 0.11, 0)], 0.10, 6, "blacha", up=(1, 0, 0))

    def ivory(w, h):
        u, v, q = grid(w, h)
        n = fbm(q * (7, 2.5, 1), 1.0, 1, 4)
        c = L("#5A4024") * (1 - step(0, 0.32, v))[..., None] + L("#D8C9A2") * step(0, 0.32, v)[..., None]
        c = c + (L("#F2EAD2") - c) * step(0.55, 1.0, v)[..., None]
        c = c * (0.72 + 0.56 * n)[..., None]
        return c * (1 - 0.45 * step(0.04, 0.0, np.abs(noise(q * (9, 2, 1), 1.0, 6) - 0.5)) * step(0.7, 0.2, v))[..., None]

    def hide(colour, tip, seed):
        def f(w, h):
            u, v, q = grid(w, h)
            n = fbm(q * (24, 5, 1), 1.0, seed, 3)
            c = L(colour) * (0.35 + 1.3 * n)[..., None]
            k = (step(0.45, 0.95, v) * step(0.35, 0.6, n))[..., None]
            return c * (1 - k) + L(tip) * k
        return f

    def iron(w, h):  # rust with scoured patches, a worn rim, rivets along it
        u, v, q = grid(w, h)
        n = fbm(q * (5, 4, 1), 1.0, 3, 4)
        t = step(0.40, 0.62, n)[..., None]
        c = (L("#4E443C") * (1 - t) + L("#6A4A2C") * t) * (0.65 + 0.7 * fbm(q, 18, 5, 3))[..., None]
        c = c * (1 + 0.8 * step(0.10, 0.03, v))[..., None]
        d = np.hypot(((u * 7) % 1 - 0.5) / 7 * 1.6, v - 0.22)
        k = step(0.052, 0.040, d)[..., None]
        c = c * (1 - 0.7 * step(0.085, 0.06, d))[..., None]
        return c * (1 - k) + L("#A8927A") * k

    def cloth(w, h):
        u, v, q = grid(w, h)
        c = L("#343C22") * (0.45 + 0.9 * fbm(q * (4, 5, 1), 1.0, 4, 4))[..., None]
        c = c * (0.8 + 0.35 * np.sin(u * w * 1.6) * np.sin(v * h * 1.6))[..., None]
        c = c * (0.55 + 0.45 * step(0.0, 0.22, v))[..., None]
        return c * (0.6 + 0.4 * step(0.95, 0.6, v))[..., None]

    def flag(w, h):  # moss like the skirt's, the three stripes across it
        u, v, q = grid(w, h)
        z = FLAP["z1"] + (FLAP["z0"] - FLAP["z1"]) * v
        x = FLAP["x0"] + (FLAP["x1"] - FLAP["x0"]) * u - 0.38 * (z + 0.2)
        at = np.stack([x, z, z * 0], -1)
        c = L(MOSS) * (0.45 + 0.6 * fbm(at, 9, 4, 4))[..., None]
        for k in (-1, 0, 1):
            d = np.abs(mark(x, z, k) + 0.02 * (fbm(at, 9, 5 + k) - 0.5))
            c = c * (1 - 0.5 * step(0.100, 0.088, d))[..., None]
            on = (step(0.079, 0.069, d) * step(0.25, 0.33, fbm(at, 6, 12 + k, 4)))[..., None]
            c = c * (1 - on) + L("#D8C9A2") * (0.82 + 0.25 * fbm(at, 14, 2))[..., None] * on
        return c * (0.6 + 0.4 * step(1.0, 0.85, v))[..., None] * (0.35 + 0.65 * step(0.10, 0.17, v))[..., None]

    def tooth(w, h):
        u, v, q = grid(w, h)
        k = step(0.05, 0.55, v)[..., None]
        return (L("#8A744E") * (1 - k) + L(BONE) * k) * (0.75 + 0.5 * fbm(q, 9, 2, 3))[..., None]

    def hoop(w, h):  # dark iron, a little ochre rust in few blots
        u, v, q = grid(w, h)
        n = fbm(q * (3, 9, 1), 1.0, 9, 4)
        t = step(np.quantile(n, 0.80), np.quantile(n, 0.92), n)[..., None]
        return (L("#6A5A4C") * (1 - t) + L("#80582A") * t) * (0.75 + 0.5 * fbm(q * (1, 2.5, 1), 12, 5, 3))[..., None]

    def dark(w, h):
        u, v, q = grid(w, h)
        return L("#241E1A") * (0.7 + 0.6 * fbm(q, 9, 7, 3))[..., None]
    return o, {"tlo": (24, 24, dark), "futro": (48, 128, hide("#3A291C", "#80633F", 3)), "kosmyk": (28, 48, hide("#523A26", "#BFA274", 5)), "kiel": (48, 96, ivory),
               "blacha": (128, 48, iron), "obrecz": (32, 12, swatch("#4A3E34", 0.6, 1.4, 6, 1, rim=0.5)), "szmata": (80, 96, cloth), "znak": (104, 56, flag),
               "zelazo": (24, 64, hoop), "zab": (24, 40, tooth)}


OUTFIT = ("outfit_hunter_meadows", {
    "look": "nag_wodz_lowca", "name": "Goblini Tropiciel", "base": "straznik_lasu", "off": ["Peleryna", "Kolczan"], "paint": paint, "ornament": ornament,
    "gloss": {"kiel": (0.0, 0.42), "blacha": (0.45, 0.6), "obrecz": (0.5, 0.55), "zelazo": (0.35, 0.5), "zab": (0.0, 0.42), "szmata": (0.0, 0.95), "znak": (0.0, 0.95), "tlo": (0.0, 0.95),
              "kosmyk": (0.0, 0.95)},
})
