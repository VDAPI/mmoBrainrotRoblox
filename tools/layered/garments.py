"""Garment recipes for tools/layered (owner 2026-12-11): each look is a stack of layers, one colour role each, built
round the block body with lclib's rings. A recipe returns its layers bottom to top:
    [{"name", "role", "kind": "top" | "bottom", "shape": lclib.Shape, "skirt": {...} | None}]
"""

import lclib as L


def interp(keys, z):
    """Linear interpolation of tuples keyed by z (keys sorted by z)."""
    if z <= keys[0][0]:
        return keys[0][1]
    for (z0, a), (z1, b) in zip(keys, keys[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            return tuple(x + (y - x) * t for x, y in zip(a, b))
    return keys[-1][1]


# rings: front/back segments, side segments, corner segments
TRUNK_N = (8, 4, 3)
ARM_N = (4, 4, 3)


class Robe:
    """A robe or coat round the trunk: a profile (z -> half width, half depth, corner radius, depth centre), from the
    hem up to the shoulders, closed over the shoulders round the head."""

    def __init__(self, keys, hem, zs=None):
        self.keys = keys
        self.hem = hem
        self.zs = zs or [z for z in ROBE_Z if z > hem + 0.05]

    def ring_at(self, z, grow=0.0):
        hx, hy, r, cy = interp(self.keys, z)
        return (0.0, cy, hx + grow, hy + grow, r + grow)

    def ring(self, z, grow=0.0, n=TRUNK_N):
        cx, cy, hx, hy, r = self.ring_at(z, grow)
        return L.rrect(cx, cy, z, hx, hy, r, *n)

    def skirt(self):
        return {"top": 0.0, "hem": self.hem, "ring": lambda z: self.ring_at(max(z, self.hem))}


# (the straight chest needs few rings: every layer stays under Roblox's 4k triangles for layered clothing)
ROBE_Z = [-1.72, -1.58, -1.45, -1.3, -1.15, -1.0, -0.88, -0.76, -0.62, -0.48, -0.34, -0.2, -0.08, 0.04, 0.16, 0.3, 0.45,
          0.62, 1.0, 1.4, 1.78, 1.92]


def trunk_shell(shape, robe, lining=0.14, yoke=True, lift=0.0):
    """The robe's body: a lining turned in at the hem, the outside up to the shoulders, the shoulders closed in to a
    ring hidden in the head (`lift`: a shell over another one sits that much higher on the shoulders)."""
    h = robe.hem
    rings = [robe.ring(h + lining, -0.035), robe.ring(h, -0.035), robe.ring(h)]
    rings += [robe.ring(z) for z in robe.zs]
    if yoke:
        cx, cy, hx, hy, r = robe.ring_at(1.92)
        rings.append(L.rrect(cx, cy, 2.0 + lift, hx - 0.01, hy - 0.01, r, *TRUNK_N))
        rings.append(L.rrect(cx, cy, 2.045 + lift, hx - 0.13, hy - 0.045, r, *TRUNK_N))
        rings.append(L.rrect(cx, cy, 2.06 + lift, 0.56, 0.47, 0.24, *TRUNK_N))
    shape.loft(rings, "trunk")


class Sleeve:
    """A sleeve round the hanging arm (x = +-1.5): keys z -> (half size, corner radius), the cuff's height."""

    def __init__(self, keys, cuff):
        self.keys = keys
        self.cuff = cuff

    def ring(self, side, z, grow=0.0):
        hs, r = interp(self.keys, z)
        return L.rrect(1.5 * side, 0.0, z, hs + grow, hs + grow, r + grow, *ARM_N)


def sleeve(shape, side, sl, lining=0.1):
    """The sleeve from the cuff (lining turned in) up over the shoulder, capped."""
    region = "armL" if side > 0 else "armR"
    cuff = sl.cuff
    zs = [z for z in (0.2, 0.36, 0.48, 0.62, 0.76, 0.9, 1.0, 1.08, 1.18, 1.32, 1.5, 1.68, 1.94) if z > cuff + 0.04]
    rings = [sl.ring(side, cuff + lining, -0.03), sl.ring(side, cuff, -0.03), sl.ring(side, cuff)]
    rings += [sl.ring(side, z) for z in zs]
    hs, r = interp(sl.keys, 1.99)
    cx = 1.5 * side
    rings.append(L.rrect(cx, 0.0, 2.005, hs - 0.01, hs - 0.01, r, *ARM_N))
    rings.append(L.rrect(cx, 0.0, 2.025, hs - 0.12, hs - 0.12, max(0.05, r - 0.08), *ARM_N))
    shape.loft(rings, region, cap=True)


def band(shape, ring, z0, z1, grow, region="trunk", under=0.0):
    """A band round a robe or a sleeve (`ring(z, grow)`) from z0 to z1 standing `grow` off it, its edges turned in
    onto the surface (`under` > 0: the bottom edge wraps under a hem by that much)."""
    if under > 0:
        rings = [ring(z0 + under, -0.035), ring(z0, -0.035), ring(z0, grow), ring(z1, grow), ring(z1, grow * 0.15)]
    else:
        rings = [ring(z0, grow * 0.15), ring(z0, grow), ring(z1, grow), ring(z1, grow * 0.15)]
    shape.loft(rings, region)


def quad_ring(x0, x1, ya, yb, z):
    """The 4 corners of a thin strip's cross-section, counter-clockwise from above."""
    lo, hi = min(ya, yb), max(ya, yb)
    return [L.Vector((x1, hi, z)), L.Vector((x0, hi, z)), L.Vector((x0, lo, z)), L.Vector((x1, lo, z))]


def closed_strip(shape, rings, region):
    """A thin closed strip: 4-point rings (counter-clockwise from above, bottom to top), capped at both ends."""
    shape.loft(rings, region)
    for ring_, up in ((rings[0], False), (rings[-1], True)):
        base = len(shape.co)
        shape.co.extend(ring_)
        shape.region.extend([region] * 4)
        f = (base, base + 1, base + 2, base + 3) if up else (base + 3, base + 2, base + 1, base)
        shape.faces.append(f)
        shape.fuv.append(((0.99, 0.99), (0.995, 0.99), (0.995, 0.995), (0.99, 0.995)))


def front_strip(shape, robe, x0, x1, zs, grow, region="trunk", depth=0.02):
    """A strip down the robe's flat front (a placket, a tabard's edge)."""
    rings = []
    for z in zs:
        _cx, cy, _hx, hy, _r = robe.ring_at(z)
        y_out = cy - hy - grow
        y_in = cy - hy - grow + depth + grow * 0.8
        rings.append([
            L.Vector((x1, y_in, z)),
            L.Vector((x0, y_in, z)),
            L.Vector((x0, y_out, z)),
            L.Vector((x1, y_out, z)),
        ])
    closed_strip(shape, rings, region)


def studs(shape, ring_pts, every, size, region="trunk", offset=0, lift=0.012, diamond=False):
    """Small plates (runes, studs, suns) on a ring of points: every `every`-th point, facing out from the ring
    (`diamond`: turned 45 degrees)."""
    n = len(ring_pts)
    centre = sum(ring_pts, L.Vector()) / n
    for k in range(offset, n, every):
        p = ring_pts[k]
        t = (ring_pts[(k + 1) % n] - ring_pts[k - 1]).normalized()
        out = (p - centre)
        out.z = 0
        out = (out - t * out.dot(t)).normalized()
        up = L.Vector((0, 0, 1))
        right = up.cross(out).normalized()
        if right.cross(up).dot(out) < 0:
            right = -right
        if diamond:
            right, up = (right + up).normalized(), (up - right).normalized()
        shape.box(p + out * (size[2] / 2 + lift - 0.005), size, region, (right, up, out))


# ---------------------------------------------------------------------------------------------------------------
# looks


def mage_robe():
    """kit_mage's robe: the robe (main colour), its trims and sash (trim colour), gold pipes and runes."""
    # the old rigid robe's outline on the game's body (tools/layered/kitview.py): the kit pieces the robe keeps were
    # made for it (the mantle over the shoulders, the tabards hanging just in front of the skirt, the book and the
    # vials at the hips), so the robe keeps it: a little under the tabards' inner faces (y -0.87 to -0.90), the hem
    # where the tabards end, just over the ground
    robe = Robe(
        [
            (-1.86, (1.42, 0.84, 0.36, 0.0)),
            (-1.5, (1.38, 0.83, 0.33, 0.0)),
            (-1.2, (1.33, 0.81, 0.3, 0.0)),
            (-0.6, (1.26, 0.76, 0.24, 0.0)),
            (-0.15, (1.19, 0.7, 0.18, 0.0)),
            (0.3, (1.14, 0.655, 0.14, 0.0)),
            (0.6, (1.12, 0.64, 0.13, 0.0)),
            (1.92, (1.12, 0.64, 0.13, 0.0)),
        ],
        hem=-1.86,
    )
    # wide bell sleeves to the hands (the old ones reached z 0.03), under the shoulder pads (half 0.71)
    sl = Sleeve([(0.14, (0.8, 0.25)), (0.45, (0.73, 0.2)), (0.8, (0.67, 0.16)), (1.2, (0.63, 0.13)),
                 (2.0, (0.62, 0.13))], 0.14)
    main = L.Shape()
    trunk_shell(main, robe)
    sleeve(main, 1, sl)
    sleeve(main, -1, sl)

    trim = L.Shape()
    h = robe.hem
    band(trim, lambda z, g: robe.ring(z, 0.0 + g), h, h + 0.22, 0.03, under=0.12)
    band(trim, lambda z, g: robe.ring(z, 0.0 + g), 0.02, 0.3, 0.04)  # sash, where the old one was (vials hang on it)
    front_strip(trim, robe, -0.1, 0.1, [h + 0.22] + [z for z in robe.zs if h + 0.22 < z < 0.02] + [0.02], 0.025)
    front_strip(trim, robe, -0.1, 0.1, [0.3] + [z for z in robe.zs if 0.3 < z < 1.92] + [1.96], 0.025)
    for side in (1, -1):
        region = "armL" if side > 0 else "armR"
        band(trim, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff, sl.cuff + 0.16, 0.03, region, under=0.08)
    # the sash's tail on the left hip, down to the knee
    tail = []
    for z in (-0.86, -0.6, -0.34, -0.1, 0.06):
        cx, cy, hx, hy, r = robe.ring_at(z)
        y = cy - hy - 0.045
        tail.append([L.Vector((0.62, y + 0.05, z)), L.Vector((0.4, y + 0.05, z)), L.Vector((0.4, y, z)),
                     L.Vector((0.62, y, z))])
    closed_strip(trim, tail, "trunk")

    gold = L.Shape()
    band(gold, lambda z, g: robe.ring(z, g), h + 0.22, h + 0.25, 0.05)
    band(gold, lambda z, g: robe.ring(z, g), 0.3, 0.325, 0.055)
    band(gold, lambda z, g: robe.ring(z, g), -0.005, 0.02, 0.055)
    for side in (1, -1):
        region = "armL" if side > 0 else "armR"
        band(gold, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff + 0.16, sl.cuff + 0.19, 0.05, region)
    studs(gold, robe.ring(h + 0.11, 0.03, (16, 8, 3)), 3, (0.085, 0.085, 0.025))
    for side in (1, -1):
        region = "armL" if side > 0 else "armR"
        studs(gold, sl.ring(side, sl.cuff + 0.08, 0.03), 4, (0.06, 0.06, 0.02), region, offset=2)

    skirt = robe.skirt()
    weights = {"hand": 0.3}
    return [
        {"name": "lc_mage_robe", "role": "cloth2", "kind": "top", "shape": main, "skirt": skirt, "weights": weights},
        {"name": "lc_mage_robe_trim", "role": "cloth", "kind": "top", "shape": trim, "weights": weights},
        {"name": "lc_mage_robe_gold", "role": "gold", "kind": "top", "shape": gold, "weights": weights},
    ]


def cleric_robe():
    """kit_cleric's robe: the white robe with wide bell sleeves (main colour), the hem, cuffs and corded belt (trim
    colour), gold pipes, suns and studs."""
    # the old rigid robe's outline (see mage_robe), a little behind the stole's hanging ends (inner faces y -0.76
    # down to the knees, -0.82 below) and the belt where the old one was (z 0.01..0.44)
    robe = Robe(
        [
            (-1.88, (1.46, 0.86, 0.38, 0.0)),
            (-1.6, (1.42, 0.82, 0.35, 0.0)),
            (-1.42, (1.39, 0.785, 0.33, 0.0)),
            (-1.26, (1.37, 0.74, 0.31, 0.0)),
            (-1.0, (1.34, 0.725, 0.28, 0.0)),
            (-0.5, (1.27, 0.7, 0.22, 0.0)),
            (-0.1, (1.18, 0.67, 0.17, 0.0)),
            (0.3, (1.14, 0.655, 0.14, 0.0)),
            (0.6, (1.12, 0.64, 0.13, 0.0)),
            (1.92, (1.12, 0.64, 0.13, 0.0)),
        ],
        hem=-1.88,
    )
    # bell sleeves over the hands like the old ones (to z -0.13; here just over the hands' bottom)
    sl = Sleeve([(0.06, (0.86, 0.28)), (0.4, (0.78, 0.22)), (0.8, (0.68, 0.16)), (1.2, (0.63, 0.13)),
                 (2.0, (0.62, 0.13))], 0.06)
    main = L.Shape()
    trunk_shell(main, robe)
    sleeve(main, 1, sl)
    sleeve(main, -1, sl)

    h = robe.hem
    trim = L.Shape()
    band(trim, lambda z, g: robe.ring(z, g), h, h + 0.28, 0.03, under=0.12)
    band(trim, lambda z, g: robe.ring(z, g), 0.05, 0.4, 0.045)  # belt
    for side in (1, -1):
        region = "armL" if side > 0 else "armR"
        band(trim, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff, sl.cuff + 0.2, 0.03, region, under=0.08)
    # two cords from the belt's knot down the front to the knees, the knot on them (beside the stole's right end, x
    # -0.55..-0.22, where the old ones hung)
    for x0, low in ((-0.77, -1.08), (-0.62, -0.94)):
        cord = []
        for z in (low, -0.7, -0.45, -0.2, 0.05, 0.16):
            cx, cy, hx, hy, r = robe.ring_at(z)
            y = cy - hy - 0.05
            cord.append([L.Vector((x0 + 0.05, y + 0.04, z)), L.Vector((x0, y + 0.04, z)), L.Vector((x0, y, z)),
                         L.Vector((x0 + 0.05, y, z))])
        closed_strip(trim, cord, "trunk")
    _cx, cy, _hx, hy, _r = robe.ring_at(0.2)
    trim.box(L.Vector((-0.67, cy - hy - 0.09, 0.15)), (0.24, 0.16, 0.12), "trunk")

    gold = L.Shape()
    band(gold, lambda z, g: robe.ring(z, g), h + 0.04, h + 0.065, 0.05)
    band(gold, lambda z, g: robe.ring(z, g), h + 0.25, h + 0.275, 0.05)
    for side in (1, -1):
        region = "armL" if side > 0 else "armR"
        band(gold, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff + 0.17, sl.cuff + 0.195, 0.05, region)
        studs(gold, sl.ring(side, sl.cuff + 0.09, 0.03), 3, (0.05, 0.05, 0.02), region, offset=1)
    studs(gold, robe.ring(h + 0.155, 0.03, (16, 8, 3)), 4, (0.1, 0.1, 0.025), diamond=True)
    studs(gold, robe.ring(0.225, 0.045, (16, 8, 3)), 4, (0.045, 0.045, 0.02), offset=2)

    weights = {"hand": 0.3}
    return [
        {"name": "lc_cleric_robe", "role": "cloth2", "kind": "top", "shape": main, "skirt": robe.skirt(),
         "weights": weights},
        {"name": "lc_cleric_robe_trim", "role": "cloth", "kind": "top", "shape": trim, "weights": weights},
        {"name": "lc_cleric_robe_gold", "role": "gold", "kind": "top", "shape": gold, "weights": weights},
    ]


def hunter_coat():
    """kit_hunter's coat: the tunic to mid-thigh with fitted sleeves (main colour), the leather jerkin and tasset
    flaps (leather), belt and laces (dark leather), studs and the buckle (metal)."""
    # to the upper thigh, just over the rigid boots' cuffs (their tops at z -0.48) and round the rigid trousers (half
    # 1.09 x 0.59 on the thighs); the jerkin where the old one was (1.19 x 0.70), under the capelet
    robe = Robe(
        [
            (-0.42, (1.16, 0.66, 0.2, 0.0)),
            (-0.2, (1.13, 0.645, 0.17, 0.0)),
            (0.1, (1.11, 0.63, 0.14, 0.0)),
            (0.4, (1.1, 0.625, 0.13, 0.0)),
            (1.92, (1.1, 0.625, 0.13, 0.0)),
        ],
        hem=-0.42,
    )
    sl = Sleeve([(0.34, (0.57, 0.12)), (1.2, (0.58, 0.12)), (2.0, (0.6, 0.12))], 0.34)
    main = L.Shape()
    trunk_shell(main, robe, lining=0.1)
    sleeve(main, 1, sl, lining=0.08)
    sleeve(main, -1, sl, lining=0.08)

    # the jerkin: a leather vest over the tunic, waist to shoulders
    vest = Robe([(z, (v[0] + 0.045, v[1] + 0.045, v[2] + 0.04, v[3])) for z, v in robe.keys], hem=-0.06,
                zs=[z for z in ROBE_Z if -0.06 < z])
    leather = L.Shape()
    trunk_shell(leather, vest, lining=0.08, lift=0.035)
    # tasset flaps front and back, waist to the coat's hem
    for sign in (-1, 1):
        flap = []
        for z in (-0.45, -0.32, -0.2, -0.06, 0.06):
            cx, cy, hx, hy, r = robe.ring_at(z)
            y_in = cy + sign * (hy + 0.03)
            flap.append(quad_ring(-0.55, 0.55, y_in, y_in + 0.04 * sign, z))
        closed_strip(leather, flap, "trunk")

    dark = L.Shape()
    band(dark, lambda z, g: vest.ring(z, g), 0.02, 0.24, 0.05)  # belt over the jerkin's waist
    front_strip(dark, vest, -0.05, 0.05, [0.3] + [z for z in vest.zs if 0.3 < z < 1.85] + [1.88], 0.02)
    for k, z in enumerate((0.5, 0.75, 1.0, 1.25, 1.5)):
        _cx, cy, _hx, hy, _r = vest.ring_at(z)
        dark.box(L.Vector((0.0, cy - hy - 0.035, z)), (0.3, 0.035, 0.025), "trunk")

    metal = L.Shape()
    _cx, cy, _hx, hy, _r = vest.ring_at(0.13)
    metal.box(L.Vector((0.0, cy - hy - 0.085, 0.13)), (0.26, 0.2, 0.04), "trunk")  # buckle
    studs(metal, vest.ring(0.13, 0.05, (16, 8, 3)), 3, (0.045, 0.045, 0.02), offset=1)
    studs(metal, vest.ring(0.0, 0.0, (16, 8, 3)), 4, (0.04, 0.04, 0.02), offset=2)
    # the short skirt follows the thighs (the rigid trousers under it turn with them) instead of the hips
    weights = {"hips": (-0.38, 0.1)}
    return [
        {"name": "lc_hunter_coat", "role": "cloth2", "kind": "top", "shape": main, "skirt": robe.skirt(),
         "weights": weights},
        {"name": "lc_hunter_coat_leather", "role": "leather", "kind": "top", "shape": leather, "weights": weights},
        {"name": "lc_hunter_coat_belt", "role": "darkleather", "kind": "top", "shape": dark, "weights": weights},
        {"name": "lc_hunter_coat_metal", "role": "metal", "kind": "top", "shape": metal, "weights": weights},
    ]


LOOKS = {"mage_robe": mage_robe, "cleric_robe": cleric_robe, "hunter_coat": hunter_coat}
