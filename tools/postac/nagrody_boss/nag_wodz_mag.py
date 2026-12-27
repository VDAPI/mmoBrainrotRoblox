"""outfit_mage_meadows, "Szaman Kopca": the shaman of Grimrok's mound. The autumn druid's robe without its leaves, all of it
painted anew (soot-dark hide, three slanting bone stripes, torn moss cloth), and a stag's skull with wide antlers on the back.
Read by nagrody_stroje.boss_sets."""

import math

import numpy as np

import barwniki as D
from nagrody import SIZE, Ornament, fbm, grid, noise, smooth, step

L = D.hex_lin
BONE, OCHRE, RUST, MOSS = "#DCCDA8", "#B9812E", "#80502E", "#4C5233"
HIDE, WORN, PALE, SOOT = "#402B1F", "#785A3C", "#A8946C", "#3E2B1D"
# the squares of the source's map (x0, y0, x1, y1): the robe with its leaves, the two front panels with their twigs
ROBE = ((0, 0, 750, 276), (0, 420, 390, 572), (0, 572, 358, 748), (384, 606, 562, 797), (768, 738, 930, 840), (603, 842, 767, 940))
PANELS = ((744, 0, 1000, 262),)
SKIRT, BODICE = (ROBE[0],), (ROBE[1], ROBE[3])
RIGHT, LEFT = ((768, 738, 930, 840), (0, 572, 358, 659)), ((603, 842, 767, 940), (0, 659, 358, 748))  # the sleeves
# a patch and the leaves as brown as the robe: told apart by place only
BROWN = ((90, 178, 240, 252), (300, 34, 350, 84), (300, 142, 344, 186), (545, 148, 588, 188), (520, 188, 550, 228), (576, 214, 612, 262),
         (138, 590, 172, 628), (138, 680, 172, 718))
LEAVES = ((963, 316, 1012, 403), (302, 746, 351, 833), (927, 740, 1018, 829), (257, 885, 348, 973), (770, 835, 955, 1009))  # on the belt


def swatch(colour, dark=0.55, light=1.25, scale=5, seed=0, rim=0.0):
    def f(w, h):
        _, v, q = grid(w, h)
        k = dark + (light - dark) * fbm(q, scale, seed, 4)
        return L(colour) * (k * (1 + rim * np.maximum(step(0.08, 0.0, v), step(0.92, 1.0, v))))[..., None]
    return f


def renew(p, layer, squares, colour, cloth=False, trim=None, rub=0.45):
    """The cloth in these squares of the atlas woven again in one colour: the folds stay, the leaves sewn on it go with their
    relief; `trim`: the colour of the green braid along the edges."""
    area = squares_of(squares) & p.pl.of(layer)
    old = D.srgb(p.old)
    r, g, b = (old[..., k] for k in range(3))
    inner = smooth(area.astype(float), 9) > 0.90
    if layer == "L2_Szata":
        braid = area & ~inner & (g > r * 0.97)
        plain = area & (r > g * 1.18) & (r < 0.60) & (g < r * 0.80)
    else:
        braid = area & ~inner & (g > r * 0.97)
        plain = area & (r > g) & (r < 0.36) & (g > r * 0.74)
    braid = smooth(braid.astype(float), 1)
    good = (smooth((plain & inner).astype(float), 3) > 0.97) & ~squares_of(BROWN)
    lum = D.lum(p.c)
    fold = np.zeros((SIZE, SIZE))
    have = np.zeros((SIZE, SIZE))
    for rad in (2, 5, 11, 24, 50):
        w = smooth(good.astype(float), rad)
        take = np.clip(w / 0.25, 0, 1) * (1 - have)
        fold += take * smooth(lum * good, rad) / np.maximum(w, 1e-6)
        have += take
    fold = fold / np.maximum(have, 1e-6)
    fold = np.clip(fold / max(fold[area].mean(), 1e-5), 0.25, 1.9) ** 1.1
    grain = 0.80 + 0.40 * fbm(p.P, 9, 3, 4)
    worn = 1 + rub * step(0.55, 0.78, fbm(p.P, 2.3, 8, 4))  # rubbed places of the hide
    p.lay(L(colour) * (fold * grain * worn)[..., None], area.astype(float))
    if cloth:
        p.m = np.where(area, 1.0, p.m)
    if trim:
        k = np.clip(D.lum(p.old) / 0.10, 0.4, 1.8)
        p.lay(L(trim) * (k * grain)[..., None], braid * area)
    p.even = np.maximum.reduce([p.even, area & (smooth((area & ~plain & inner).astype(float), 3) > 0.03), area & squares_of(BROWN)])


def squares_of(squares):
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    return np.any([(x >= a) & (x < c) & (y >= b) & (y < d) for a, b, c, d in squares], 0)


def stripes(p, layers, squares, at, slope, wide, gap, reach, colours, side=1, seed=0, thin=OCHRE, edge=None):
    """Grimrok's sign: three slanting stripes put on with a broad brush, thinner at their ends; `reach`: (x0, x1) of the stripes."""
    face = p.back if side > 0 else step(0.05, 0.35, -p.N[..., 1])
    on = p.pl.of(*layers) * squares_of(squares) * face
    mid, half = (reach[0] + reach[1]) / 2, (reach[1] - reach[0]) / 2
    for i in range(3):
        c = at - i * gap
        t = (p.x - mid - 0.06 * (i - 1)) / (half * (1 - 0.10 * i))
        d = p.z - (c + slope * (p.x - mid) + 0.05 * np.sin(p.x * 3 + i))
        rough = 0.05 * (fbm(p.P * (1, 1, 1), 6, seed + i, 4) - 0.5) * 2
        w = wide * (1 - 0.35 * np.abs(t) ** 2) + rough
        ends = step(1.04, 0.90, np.abs(t) + 0.22 * (noise(p.P * (0.4, 0.4, 7), 2, seed + 5) - 0.5))
        dry = 1 - 0.45 * step(0.60, 0.72, noise(p.P * (0.5, 0.5, 9), 2.2, seed + i + 9)) * step(0.35, 0.95, np.abs(t))
        fold = np.clip(D.lum(p.c) / np.maximum(smooth(D.lum(p.c), 40), 1e-4), 0.5, 1.5)
        k = (0.55 + 0.45 * fold) * (0.88 + 0.24 * fbm(p.P, 12, 4))
        if edge:  # an even band drawn right across, with a dark outline
            ends, dry = 1.0, 1.0
            p.lay(L(edge) * k[..., None], on * step(w / 2 + 0.052, w / 2 + 0.030, np.abs(d)))
        p.lay(L(colours[i % len(colours)]) * k[..., None], on * ends * dry * step(w / 2 + 0.018, w / 2 - 0.012, np.abs(d)))
        if thin:
            p.lay(L(thin) * k[..., None], on * ends * step(0.030, 0.015, np.abs(d + w / 2 + 0.045)))


def rag_hem(p, layers, at, rag, colour, seed=0):
    """Torn moss cloth sewn along the hem: its upper edge in teeth, a shadow over it."""
    on = p.pl.of(*layers).astype(float)
    turn = np.arctan2(p.x, p.y)
    saw = np.abs((turn * 2.6 + 1.6 * noise(p.P * (1, 1, 0.1), 1.7, seed)) % 1 - 0.5) * 2
    h = p.z - (at + rag * (saw - 0.5) * (0.35 + 1.3 * noise(p.P * (1, 1, 0.05), 2.1, seed + 7)) + 0.12 * (fbm(p.P, 5, seed) - 0.5))
    p.shade(0.45, on * step(0.13, 0.0, h) * step(-0.02, 0.0, h))
    thread = 0.40 + 1.0 * fbm(p.P * (7, 7, 0.8), 1.8, seed + 3, 4)
    p.lay(L(colour) * (thread * (0.75 + 0.5 * step(-0.5, 0.0, h)))[..., None], on * step(0.012, -0.012, h))


def scrap_iron(p):
    """Rust eating a sheet of iron: a brown rust, with the grey of the iron left in places."""
    n, fine = fbm(p.P, 3.2, 21, 4), fbm(p.P, 15, 22, 3)
    k = step(0.44, 0.60, n)[..., None]
    return (L("#80502F") * (1 - k) + L("#756C64") * k) * (0.62 + 0.76 * fine)[..., None]


def rivets(p, on, along, across, pitch, r=0.034):
    """A row of domed rivets: `along` the row and `across` it, in studs."""
    u = (along / pitch) % 1 - 0.5
    d = np.hypot(u * pitch, across)
    p.shade(0.45, on * step(r * 1.9, r * 1.1, d))
    lit = 0.85 + 0.45 * np.clip(across / r, -1, 1)
    p.lay(L("#CBB089") * lit[..., None], on * step(r * 1.15, r * 0.8, d))


def lames(p, squares, middle, edges):
    """A guard of riveted scrap on a sleeve: plates one over the other, their lower edges at `edges`, uneven."""
    on = (p.pl.of("L2_Szata") & squares_of(squares)).astype(float)
    turn = np.arctan2(p.y, middle - p.x) * 0.30  # the seam under the arm
    iron = scrap_iron(p)
    for i, z in list(enumerate(edges))[::-1]:
        h = p.z - (z + 0.05 * np.sin(turn * 5 + 2.1 * i) + 0.03 * (noise(p.P, 5, 30 + i) - 0.5))
        p.shade(0.35, on * step(-0.10, -0.01, h) * step(0.02, 0.0, h))
        p.lay(iron * (1.10 - 0.16 * i) * (0.72 + 0.45 * step(0.40, 0.0, h))[..., None], on * step(-0.008, 0.008, h))
        p.lay(L("#C08A5C"), on * step(0.0, 0.010, h) * step(0.040, 0.022, h) * 0.85)
        rivets(p, on * step(0.0, 0.02, h), turn + 0.07 * i, h - 0.095, 0.17)


def bands(p, squares, middle, at, slope, wide):
    """The sign round a sleeve: slanting bands of bone, each with a line of ochre under it."""
    on = (p.pl.of("L2_Szata") & squares_of(squares)).astype(float)
    fold = np.clip(D.lum(p.c) / np.maximum(smooth(D.lum(p.c), 24), 1e-4), 0.5, 1.4)
    k = ((0.50 + 0.50 * fold) * (0.85 + 0.30 * fbm(p.P, 12, 4)))[..., None]
    for i, z in enumerate(at):
        d = p.z - z - slope * (p.x - middle) + 0.035 * (fbm(p.P, 5, 40 + i) - 0.5)
        p.lay(L(BONE) * k, on * step(wide / 2 + 0.014, wide / 2 - 0.010, np.abs(d)))
        p.lay(L(OCHRE) * k, on * step(0.040, 0.022, np.abs(d + wide / 2 + 0.040)))


def patch(p, box):
    """A sheet of scrap riveted over the breast (x0, x1, z0, z1), its corners uneven."""
    x0, x1, z0, z1 = box
    front = step(0.05, 0.30, -p.N[..., 1]) * p.pl.of("L2_Szata") * squares_of(BODICE)
    w, h = (x1 - x0) / 2, (z1 - z0) / 2
    u, v = p.x - (x0 + x1) / 2, p.z - (z0 + z1) / 2
    e = np.minimum(w - 0.10 * v - np.abs(u), h + 0.13 * u - np.abs(v)) + 0.025 * (noise(p.P, 6, 33) - 0.5)
    p.shade(0.40, front * step(-0.07, 0.0, e))
    p.lay(scrap_iron(p), front * step(-0.006, 0.008, e))
    p.lay(L("#C08A5C"), front * step(0.0, 0.010, e) * step(0.038, 0.022, e) * 0.85)
    for su in (-1, 1):
        for sv in (-1, 0, 1):
            d = np.hypot(u - su * (w - 0.10 - 0.05 * sv * su), v - sv * (h - 0.10 + 0.07 * su))
            p.shade(0.45, front * step(0.062, 0.038, d))
            p.lay(L("#CBB089") * (1 + 6 * (v - sv * (h - 0.10 + 0.07 * su)))[..., None].clip(0.5, 1.3), front * step(0.038, 0.026, d))
    p.even = np.maximum(p.even, front * (e > -0.05))


def paint(p):
    robe = "L2_Szata"
    p.swap([robe], [("#3A2A20 #2A1F18 #43342A #241A14", "#2A211B")], g=1.0)  # the lining (the robe itself is woven anew below)
    renew(p, robe, [q for q in ROBE if q not in BODICE], HIDE, cloth=True, trim="#7A5530")
    renew(p, robe, BODICE, WORN, cloth=True, trim="#8A6A3E", rub=0.70)
    renew(p, "L1_Spodnia", PANELS, PALE, trim=RUST)
    p.swap(["L6_Buty"], [("#4A382E #5A4536 #33271F #2A201A", "#3A2C22"), ("#8A7B5C #A09273", "#8F7F5C"), ("#B08A4A #C09A50 #8A6A30", MOSS)])
    p.swap(["L5_Pas"], [("#4A5A34 #55683C #3A4A2A #6A7A4A", "#5A3E28"), ("#B07A2A #C48A3A #D09A48 #C0A060 #A8703A", BONE), ("#8E2A22 #A83428 #701C18", OCHRE),
                        ("#6A4A32 #7A5438 #54402C #3E2E22", "#5C3A26"), ("#A0522A #8A4A2A", RUST)], g=0.9)
    torn = p.pl.of("L5_Pas", "L6_Buty") & squares_of((*LEAVES, (564, 888, 599, 947)))  # the leaves on the belt: brown as the straps that hang over them
    p.lay(L("#6A4629") * (0.40 + 0.6 * fbm(p.P * (3, 3, 0.8), 6, 12, 4))[..., None], torn.astype(float))
    p.even = np.maximum(p.even, torn)
    p.shade(0.62, p.pl.of(robe) * step(0.5, -1.4, p.z) * 0.6)
    bodice = p.pl.of(robe) * squares_of(BODICE)
    p.shade(0.60, bodice * p.back)  # dark behind the pale skull
    rubbed = step(0.62, 0.15, np.hypot((p.x - 0.05) / 1.05, (p.z - 1.02) / 1.10) + 1.6 * (fbm(p.P, 3.0, 17, 4) - 0.5))
    rubbed = rubbed * bodice * step(0.05, 0.4, -p.N[..., 1])
    p.shade(1.45, rubbed)
    p.lay(L("#B79A6E") * (0.7 + 0.6 * fbm(p.P * (6, 6, 2), 3, 19, 3))[..., None], 0.70 * rubbed, cloth=True)
    patch(p, (-0.70, -0.16, 0.50, 1.04))
    lames(p, RIGHT[:1], -0.97, (1.40, 1.13, 0.87))
    lames(p, RIGHT[1:], -1.02, (0.60,))
    bands(p, LEFT, 0.97, (1.36, 1.06, 0.42), 0.22, 0.15)
    stripes(p, [robe], SKIRT, -0.12, 0.42, 0.25, 0.42, (-0.84, 0.84), (BONE,), 1, 1, OCHRE)
    stripes(p, ["L1_Spodnia"], PANELS, -0.22, 0.30, 0.15, 0.34, (-0.45, 0.45), ("#AA7629",), -1, 7, None, SOOT)
    rag_hem(p, [robe], -1.46, 0.34, MOSS, 2)


# ---------------------------------------------------------------------------------------------------------------


def skull(worn):
    o = Ornament()
    o.sharp = 60  # over the 51 degrees of a tube of seven sides: a facet left flat by itself took the light alone
    top, nose = np.array([0, 0.70, 2.00]), np.array([0, 0.95, 0.76])
    d = nose - top
    long = np.linalg.norm(d)
    d /= long
    n = np.array([0, -d[2], d[1]])  # out of the back
    X = np.array([1.0, 0, 0])
    cols = (-1.0, -0.80, -0.24, 0.0, 0.24, 0.80, 1.0)
    high = (-0.35, 0.55, 0.93, 1.0, 0.93, 0.55, -0.35)
    #         t     half  height
    rows = ((0.00, 0.22, 0.10), (0.12, 0.38, 0.23), (0.32, 0.46, 0.32), (0.54, 0.45, 0.25), (0.65, 0.27, 0.23), (0.85, 0.17, 0.19), (1.00, 0.15, 0.09))
    rows = [(t, w * 1.12, h * 1.1) for t, w, h in rows]
    at = lambda t, x, h: top + d * t * long + X * x + n * h  # noqa: E731
    pts = [[at(t, c * w, h * k) for c, k in zip(cols, high)] for t, w, h in rows]
    pts[-1] = [v - d * long * k for v, k in zip(pts[-1], (0.02, 0.0, 0.05, 0.15, 0.05, 0.0, 0.02))]  # the notch of the nose
    uv = [[(0.5 + c * w / 1.0, 1 - t) for c in cols] for t, w, _ in rows]
    for i in range(len(rows) - 1):
        for j in range(len(cols) - 1):
            q = [pts[i][j], pts[i][j + 1], pts[i + 1][j + 1], pts[i + 1][j]]
            u = [uv[i][j], uv[i][j + 1], uv[i + 1][j + 1], uv[i + 1][j]]
            if i == 2 and j in (1, 4):  # the sockets: deep holes
                c, uc = sum(q) / 4, np.mean(u, 0)
                rim = [w for a in range(4) for w in (q[a], (q[a] + q[(a + 1) % 4]) / 2)]
                urim = [w for a in range(4) for w in (np.array(u[a]), (np.array(u[a]) + u[(a + 1) % 4]) / 2)]
                hole = [c + (w - c) * (0.62 if a % 2 == 0 else 0.84) for a, w in enumerate(rim)]
                uhole = [uc + (w - uc) * (0.62 if a % 2 == 0 else 0.84) for a, w in enumerate(urim)]
                for a in range(8):
                    b = (a + 1) % 8
                    o.face([rim[a], rim[b], hole[b], hole[a]], "czaszka", [tuple(map(float, z)) for z in (urim[a], urim[b], uhole[b], uhole[a])])
                    o.face([hole[a], hole[b], c - n * 0.16], "mrok", [(0, 1), (1, 1), (0.5, 0)])
            else:
                o.face(q, "czaszka", u)
    o.face(pts[0][::-1], "czaszka", uv[0][::-1])
    o.face(pts[-1], "czaszka", uv[-1])
    # antlers: a thick wide crown, out to the sides and up, each with tines
    beam = [(0.25, 0.92, 1.90), (0.52, 1.04, 1.97), (0.90, 1.02, 2.13), (1.26, 0.90, 2.48), (1.46, 0.82, 2.90), (1.36, 0.76, 3.36)]
    tines = ((1, (0.10, 0.10, 0.42), 0.075), (2, (0.02, 0.05, 0.62), 0.080), (3, (-0.12, 0.02, 0.62), 0.072), (3, (0.42, 0.0, 0.16), 0.065), (4, (0.34, 0.0, 0.34), 0.055))
    for s in (1, -1):
        m = np.array([s, 1, 1])
        q = [np.array(v) * m for v in beam]
        o.tube(q, [0.135, 0.115, 0.115, 0.10, 0.075, 0], 8, "rog", caps=False, v0=0.0, v1=1.0)
        o.tube([q[0] + (q[1] - q[0]) * 0.02, q[0] + (q[1] - q[0]) * 0.22], [0.185, 0.165], 8, "rog", v0=0.0, v1=0.1)
        for i, to, r in tines:
            to = np.array(to) * m
            o.tube([q[i] - to * 0.05, q[i] + to * 0.55 + np.array([0.05 * s, 0, 0]), q[i] + to], [r, r * 0.72, 0], 5, "rog", caps=False, v0=0.35, v1=1.0)
        # the cords with charms
        along = lambda t: q[int(t)] + (q[int(t) + 1] - q[int(t)]) * (t % 1)  # noqa: E731,B023
        for t, drop, kind in ((2.0, 0.40, "kiel"), (2.7, 0.44, "krag")):
            a = along(t)
            o.tube([a + (0, 0, 0.13), a + (0, 0.13, 0), a - (0, -0.02, 0.13)], 0.028, 4, "lina", caps=False)
            c = a + (0.0, 0.06, -drop)
            o.tube([a - (0, -0.05, 0.10), c], 0.022, 3, "lina", caps=False)
            if kind == "kiel":
                o.tube([c + (0, 0, 0.03), c - (0, 0, 0.08), c + (-0.05 * s, 0, -0.28)], [0.045, 0.06, 0], 5, "rog", caps=True, v0=0.4, v1=1.0)
            else:
                o.slab([c + (math.sin(k) * 0.145, 0.02, -0.10 + math.cos(k) * 0.145) for k in np.arange(7) * 2 * math.pi / 7], 0.035, (0, 1, 0), "krag", "rog")
    rags(o, worn)
    harness(o, worn)
    straps(o, worn)
    return o, {"czaszka": (168, 138, bone_face), "rog": (48, 112, antler), "mrok": (8, 16, swatch("#17110D", 0.6, 1.3)), "krag": (64, 64, disc),
               "lina": (16, 48, rope), "szmata": (64, 64, rag), "rdza": (32, 32, rust), "blacha": (64, 64, plate), "rzemien": (48, 64, strap)}


def rags(o, worn):
    """Torn moss cloth hung round the neck under the skull: strips over the shoulders and down the back."""
    rng = np.random.default_rng(5)

    def along(a, t, out):
        """The point `t` studs from the neck in the direction `a` (0 = the back), lying on the robe."""
        dx, dy = math.sin(a), math.cos(a)
        x, y = 0.42 * dx, 0.05 + 0.36 * dy
        path = [np.array(worn.top(x, y, 0.0) if worn.top(x, y) is not None else (x, y, 1.8))]
        path[0][2] = min(path[0][2], 1.86)
        for _ in range(40):
            x, y = x + dx * 0.045, y + dy * 0.045
            q = worn.top(x, y)
            if q is None or q.z < path[-1][2] - 0.16:
                break
            path.append(np.array(q))
        # over the edge the cloth falls straight down
        e = path[-1]
        path += [np.array([e[0] + 0.03 * dx, e[1] + 0.03 * dy, e[2] - 0.05 * k]) for k in range(1, 40)]
        run = np.concatenate([[0], np.cumsum([np.linalg.norm(b - c) for b, c in zip(path[1:], path)])])
        q = np.array([np.interp(t, run, [v[k] for v in path]) for k in range(3)])
        hit = worn.back(q[0], q[2]) if dy > 0.25 else worn.front(q[0], q[2]) if dy < -0.25 else None
        if hit is not None and q[2] < 1.72 and abs(hit.y) < 1.0:
            q[1] = max(q[1], hit.y) if dy > 0 else min(q[1], hit.y)
        return q + np.array([dx * 0.6, dy * 0.6, 0.8]) * out
    count = 17
    for i in range(count):
        a = -math.pi + 2 * math.pi * i / count
        if abs(a) > 2.75:  # the throat stays open
            continue
        w = 2 * math.pi / count * 0.62
        m = (0.62 + 0.36 * (0.5 + 0.5 * math.cos(a))) * (0.85 + 0.3 * rng.random())
        out = 0.03
        ends = [along(a - w * 0.55, m, out), along(a + w * 0.1, m * 0.80, out), along(a + w * 0.7, m * 0.95, out)]
        v = [along(a - w, 0, out), along(a + w, 0, out), along(a + w, m * 0.55, out + 0.02), along(a - w, m * 0.55, out + 0.02)]
        u0 = rng.random() * 0.5
        o.face(v, "szmata", [(u0, 1), (u0 + 0.5, 1), (u0 + 0.5, 0.45), (u0, 0.45)])
        o.face([v[3], v[2], ends[2], ends[1], ends[0]], "szmata", [(u0, 0.45), (u0 + 0.5, 0.45), (u0 + 0.45, 0), (u0 + 0.25, 0.15), (u0 + 0.1, 0)])
    # a gorget of rusty plates from the chief's scrap, each over the edge of the next
    def on_top(a, k, lift):
        x, y = (0.40 + 0.46 * k) * math.sin(a), 0.05 + (0.33 + 0.20 * k) * math.cos(a)
        q = worn.top(x, y)
        z = q.z if q is not None else 0
        return np.array([x, y, min(max(z, 1.86 - 0.34 * k), 1.90 - 0.10 * k) + lift])
    for i in (-4, -3, -2, -1, 1, 2, 3, 4):
        a, w = i * 0.62, 0.36
        lift, k = 0.07 + 0.035 * (i % 2), 1.0 + 0.14 * (i % 2)
        v = [on_top(a - w * 0.9, 0, lift), on_top(a + w * 0.9, 0, lift), on_top(a + w, k * 0.94, lift), on_top(a + w * 0.3, k * 1.06, lift), on_top(a - w * 0.85, k * 0.90, lift)]
        uv = [(0, 1), (1, 1), (1, 0.08), (0.68, 0), (0.05, 0.14)]
        low = [q - (0, 0, 0.055) for q in v]
        o.face(v, "blacha", uv)
        o.face(low[::-1], "rdza", uv[::-1])
        for j in range(5):
            n = (j + 1) % 5
            o.face([v[n], v[j], low[j], low[n]], "rdza", [(0, 1), (1, 1), (1, 0), (0, 0)])


def straps(o, worn):
    """Torn straps of dark and light hide from the belt behind, over the druid's leaves."""
    rng = np.random.default_rng(8)
    xs = np.linspace(-0.62, 0.62, 8)
    for i, x in enumerate(xs):
        w, long = 0.105 + 0.02 * rng.random(), 0.46 + 0.20 * rng.random()
        def at(dx, z, out):
            q = worn.back(x + dx, z)
            return np.array([x + dx, (q.y if q is not None else 0.6) + out, z])  # noqa: B023
        tilt = 0.05 * (rng.random() - 0.5)
        pts = [at(-w, 0.36, 0.12), at(w, 0.36, 0.12), at(w + tilt, 0.36 - long * 0.62, 0.16), at(-w + tilt, 0.36 - long * 0.62, 0.16)]
        low = [at(-w * 0.8 + tilt, 0.36 - long * (0.95 + 0.1 * (i % 2)), 0.16), at(tilt + 0.02, 0.36 - long * 0.80, 0.16), at(w * 0.7 + tilt, 0.36 - long * (1.08 - 0.1 * (i % 2)), 0.16)]
        a, b = (0.0, 0.48) if i % 3 != 1 else (0.52, 1.0)
        u = lambda t: a + (b - a) * t  # noqa: E731,B023
        o.face(pts, "rzemien", [(u(0), 1), (u(1), 1), (u(1), 0.4), (u(0), 0.4)])
        o.face([pts[3], pts[2], low[2], low[1], low[0]], "rzemien", [(u(0), 0.4), (u(1), 0.4), (u(0.9), 0), (u(0.5), 0.15), (u(0.1), 0.16)])


def harness(o, worn):
    """Two ropes over the shoulders to a rusty ring on the breast, three teeth under it."""
    c = np.array(worn.front(0, 1.22, 0.10))
    for s in (1, -1):
        q = [np.array([0.20 * s, 0.74, 1.93])]
        q += [np.array(worn.top(0.52 * s, y, 0.15)) for y in (0.32, 0.0, -0.22)]
        q += [np.array(worn.front(0.36 * s, 1.52, 0.10)), c + (0.09 * s, 0, 0.07)]
        o.tube(q, 0.045, 5, "lina", caps=False, v1=1.0)
        t = np.array(worn.front(0.17 * s, 1.08, 0.06))
        o.tube([c + (0.10 * s, 0, -0.06), t, t + (0.05 * s, -0.02, -0.26)], [0.045, 0.06, 0], 5, "rog", v0=0.4, v1=1.0)
    o.tube([c - (0, 0, 0.10), c - (0, 0.01, 0.20), c - (0, 0, 0.50)], [0.05, 0.07, 0], 5, "rog", v0=0.4, v1=1.0)
    ring = [[c + (math.cos(k) * r, y, math.sin(k) * r) for k in np.arange(9) * 2 * math.pi / 9] for r, y in ((0.17, 0.05), (0.15, -0.04), (0.075, -0.04), (0.06, 0.03))]
    for i in range(3):
        for k in range(9):
            j = (k + 1) % 9
            o.face([ring[i][k], ring[i][j], ring[i + 1][j], ring[i + 1][k]], "rdza", [(k / 9, i / 3), ((k + 1) / 9, i / 3), ((k + 1) / 9, (i + 1) / 3), (k / 9, (i + 1) / 3)])


def bone_face(w, h):
    """The skull from the front, v up: pale bone, the nose's hollow, sutures, the three ochre stripes over the brow."""
    u, v, q = grid(w, h)
    x, t = (u - 0.5) * 1.0 / 1.12, 1 - v
    n = fbm(q * (5, 6, 1), 1.0, 2, 4)
    c = L("#ECDDB8") * (0.80 + 0.34 * n)[..., None]
    stain = np.clip(step(0.05, 0.0, t) + 0.6 * step(0.62, 0.78, n), 0, 1)
    c = c * (1 - 0.35 * stain)[..., None] + L("#B08C56") * (0.20 * stain)[..., None]
    d = t - 0.185 - 0.22 * x + 0.008 * (n - 0.5)
    row = np.clip(np.round(d / 0.080), -1, 1)
    d = np.abs(d - 0.080 * row)
    c = np.where((d < 0.028)[..., None], L("#3E2A1B"), c)  # the war paint in its brown outline
    c = np.where((d < 0.017)[..., None], L("#C48A30") * (0.85 + 0.3 * n)[..., None], c)
    socket = np.hypot((np.abs(x) - 0.234) / 0.155, (t - 0.430) / 0.120)
    c = c * (1 - 0.85 * step(1.10, 0.96, socket))[..., None]
    hole = np.hypot(x / 0.060, (t - 0.84) / 0.13)
    c = c * (1 - 0.92 * step(1.15, 0.85, hole))[..., None]
    c = np.where((np.abs(x) < 0.010)[..., None] & (t > 0.50)[..., None], c * 0.45, c)
    seam = step(0.014, 0.004, np.abs(x + 0.03 * np.sin(t * 50))) * step(0.40, 0.30, t)
    return c * (1 - 0.40 * seam)[..., None]


def antler(w, h):
    u, v, q = grid(w, h)
    ridge = fbm(q * (12, 1.6, 1), 1.0, 3, 4)
    k = 0.60 + 0.62 * ridge
    c = L("#B89A68") * (1 - step(0.0, 0.45, v))[..., None] + L("#E2D3AE") * step(0.0, 0.45, v)[..., None]
    c = c * (1 - step(0.75, 1.0, v))[..., None] + L("#F0E6CC") * step(0.75, 1.0, v)[..., None]
    return c * k[..., None]


def disc(w, h):
    """A round of bone with three stripes cut in it."""
    u, v, q = grid(w, h)
    r = np.hypot(u - 0.5, v - 0.5) * 2
    c = L("#E0D2AE") * (0.7 + 0.5 * fbm(q * (6, 6, 1), 1.0, 4))[..., None] * (1 - 0.5 * step(0.80, 1.0, r))[..., None]
    for i in range(3):
        c = np.where(((np.abs(v - 0.5 - 0.23 * (i - 1) - 0.4 * (u - 0.5)) < 0.062) & (r < 0.76))[..., None], L(SOOT), c)
    return c


def rope(w, h):
    u, v, _ = grid(w, h)
    s = np.abs(((v * 9 + u * 1.0) % 1) - 0.5) * 2
    return L("#9A7C4C") * (0.35 + 0.95 * s)[..., None]


def strap(w, h):
    """Torn hide with worn edges: left brown, right a lighter one."""
    u, v, q = grid(w, h)
    n = fbm(q * (14, 3, 1), 1.0, 9, 4)
    pale = u > 0.5
    c = np.where(pale[..., None], L("#94744A"), L("#6A4629")) * (0.45 + 0.95 * n)[..., None]
    side = np.minimum(u % 0.5, 0.5 - u % 0.5)
    return c * (0.70 + 0.45 * step(0.02, 0.09, side))[..., None] * (0.55 + 0.45 * step(1.0, 0.75, v))[..., None]


def rag(w, h):
    u, v, q = grid(w, h)
    warp, weft = 0.5 + 0.5 * np.sin(u * w * 1.6), fbm(q * (22, 3, 1), 1.0, 6, 3)
    k = (0.40 + 0.85 * weft) * (0.85 + 0.2 * warp) * (0.55 + 0.65 * step(1.0, 0.25, v))
    return L("#66703F") * k[..., None] * (1 - 0.35 * step(0.12, 0.0, v))[..., None]


def plate(w, h):
    """A plate of scrap iron: rust eating it from the edges, a lit rim, three rivets."""
    u, v, q = grid(w, h)
    n = fbm(q * (4, 4, 1), 1.0, 7, 4)
    edge = np.minimum(np.minimum(u, 1 - u), np.minimum(v, 1 - v))
    k = step(0.42, 0.60, n + 0.5 * step(0.30, 0.0, edge))[..., None]
    c = (L("#6B625B") * (1 - k) + L("#8C5A34") * k) * (0.55 + 0.9 * fbm(q * (14, 14, 1), 1.0, 2))[..., None]
    c = c * (1 + 0.9 * step(0.07, 0.02, edge))[..., None]
    for x, y in ((0.18, 0.24), (0.5, 0.17), (0.82, 0.24)):
        r = np.hypot(u - x, v - y)
        c = c * (1 - 0.6 * step(0.12, 0.07, r))[..., None]
        c = np.where((r < 0.062)[..., None], L("#B49A80") * (0.8 + 4 * (v - y))[..., None], c)
    return c


def rust(w, h):
    _, _, q = grid(w, h)
    n = fbm(q * (6, 6, 1), 1.0, 1, 4)
    return np.where((n > 0.56)[..., None], L("#5A4A42"), L("#8C5A34")) * (0.5 + 1.0 * n)[..., None]


OUTFIT = ("outfit_mage_meadows", {
    "look": "nag_wodz_mag", "name": "Szaman Kopca", "base": "druid_jesieni", "off": ["L4_Barki", "L3_Liscie"], "paint": paint, "ornament": skull,
    "gloss": {"czaszka": (0.0, 0.55), "rog": (0.0, 0.7), "mrok": (0.0, 0.95), "krag": (0.0, 0.5), "lina": (0.0, 0.9), "szmata": (0.0, 0.95), "rdza": (0.4, 0.75), "blacha": (0.4, 0.65), "rzemien": (0.0, 0.85)}})
