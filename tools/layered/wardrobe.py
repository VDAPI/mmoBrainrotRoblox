"""Outfits of the owner's pattern sheet (owner 2026-12-12: "zrób je porządnie ... mają być na każdą profesję ze
wzorca do kupna w garderobie"): own designs in the sheet's styles and colours (gowns, robes, plate, coats, hunters'
leathers), each a layered look (tools/layered: layers bottom to top, one colour role each, fitted by cages) and a kit
of rigid pieces (tools/layered/rigid.py: capes, tails, hoods, helmets, pauldrons; the layers cut into preview pieces).

A recipe returns an Outfit: its layers ({"name", "role", "kind", "shape", "skirt"?, "weights"?}), its rigid pieces
(rigid.Piece), its swinging panels (rigid.Sway) and the preview colours of its roles.

tools/layered axes: +Z up, the figure faces -Y, its left is +X; the live block body (BlockyCharacter): torso x +-1,
y +-0.5, z 0..2 (LowerTorso 0..0.4), arms at x +-1.5 (z 0..1.95), legs at x +-0.5 (z -1.8..0.19), feet z -2..-1.7,
head z 1.94..3.14 (half 0.6).
"""

import math

import bmesh

import garments as G
import lclib as L
import rigid as R
from lclib import Vector as V

SHOULDER = 1.997
WAIST = 0.397
SOLE = -2.003
HEAD_Z = 2.537
HEAD_H = 0.6

TRUNK_F = (12, 4, 3)  # 32 points round the trunk: room for a skirt's folds
# Every layer's skin weights unless it sets its own (lclib.trunk_weights): skirts and coat tails follow the thighs from
# just under the hips and only a narrow strip down the middle is shared by both legs, so a striding leg does not pass
# through the skirt in front of it (the old (-0.75, -0.08) / 0.3 left the thighs under the LowerTorso's half).
TRUNK_WEIGHTS = {"hips": (-0.42, 0.04), "band": 0.16}
# How far past the middle plane the inner face of a trouser leg, a greave or a boot reaches, as a share of its growth:
# never on the leg's own inner face (they would flicker once the legs part), always under the next layer's.
INNER_REACH = 0.5
LIMB_N = (4, 4, 3)
LIMB_S = (4, 2, 2)  # 16 points: small plates and cuffs


class Outfit:
    def __init__(self, model, kit, colours):
        self.model = model
        self.kit = kit
        self.colours = colours  # role -> (hex, material kind) for the previews
        self.layers = []
        self.pieces = []
        self.sways = []

    def layer(self, suffix, role, shape, skirt=None, weights=None, kind="top"):
        self.layers.append({"name": f"lc_{self.model}_{suffix}", "role": role, "kind": kind, "shape": shape,
                            "skirt": skirt, "weights": {**TRUNK_WEIGHTS, **(weights or {})}})

    def piece(self, base, shape, role, attach):
        self.pieces.append(R.Piece(f"l{self.model}_{base}", shape, role, attach))

    def panel(self, base, segments, role, sway):
        """A swinging panel cut at its folds: segments = [(shape, fold point or None)] from the hinge down."""
        name = f"l{self.model}_{base}"
        if not any(s.base == sway.base for s in self.sways):
            self.sways.append(sway)
        for k, (shape, fold) in enumerate(segments):
            if shape is None:
                continue
            p = R.Piece(R.segment_name(self.kit, name, k) if len(segments) > 1 else name, shape, role, sway.attach,
                        sway=sway.base, segment=k, fold=fold)
            self.pieces.append(p)

    def sway(self, base, hinge, side, amp, folds=(), attach="UpperTorso"):
        return R.Sway(f"l{self.model}_{base}", hinge, side, amp, folds, attach)


# ---------------------------------------------------------------------------------------------------------------
# profiles and tubes


class Prof(G.Robe):
    """A garment round the trunk (G.Robe) with its own ring resolution and soft folds from `fold_top` down (their
    depth grows to `fold_amp` at the hem); `keep_front`: a flat panel across the front."""

    def __init__(self, keys, hem, zs=None, n=G.TRUNK_N, fold_amp=0.0, fold_count=8, fold_top=0.3, keep_front=0.0):
        super().__init__(keys, hem, zs)
        self.n = n
        self.fold_amp = fold_amp
        self.fold_count = fold_count
        self.fold_top = fold_top
        self.keep_front = keep_front

    def fold(self, z):
        if self.fold_amp <= 0 or z >= self.fold_top:
            return 0.0
        return self.fold_amp * L.smoothstep(self.fold_top, self.hem, z)

    def ring(self, z, grow=0.0, n=None):
        cx, cy, hx, hy, r = self.ring_at(z, grow)
        ring = L.rrect(cx, cy, z, hx, hy, r, *(n or self.n))
        a = self.fold(z)
        return L.folded(ring, a, self.fold_count, keep_front=self.keep_front) if a > 0 else ring

    def skirt(self, top=0.0):
        # the cage's skirt round the folds' crests
        return {"top": top, "hem": self.hem,
                "ring": lambda z: self.ring_at(max(z, self.hem), self.fold(max(z, self.hem)))}

    def front(self, z, grow=0.0):
        """The front's y at height z (its flat middle)."""
        _cx, cy, _hx, hy, _r = self.ring_at(z, grow)
        return cy - hy

    def back(self, z, grow=0.0):
        _cx, cy, _hx, hy, _r = self.ring_at(z, grow)
        return cy + hy


def shell(shape, prof, lining=0.14, lift=0.0, top=1.92, neck=(0.56, 0.47, 0.24), zs=None):
    """The garment's body from the hem (a lining turned in) up over the shoulders, closed in to a ring hidden in the
    head (`lift`: a shell over another one sits that much higher on the shoulders)."""
    h = prof.hem
    n = prof.n
    rings = [prof.ring(h + lining, -0.035), prof.ring(h, -0.035), prof.ring(h)]
    rings += [prof.ring(z) for z in (zs or prof.zs) if h < z <= top]
    cx, cy, hx, hy, r = prof.ring_at(top)
    rings.append(L.rrect(cx, cy, 2.0 + lift, hx - 0.01, hy - 0.01, r, *n))
    rings.append(L.rrect(cx, cy, 2.045 + lift, hx - 0.13, hy - 0.045, r, *n))
    rings.append(L.rrect(cx, cy, 2.06 + lift, neck[0], neck[1], neck[2], *n))
    shape.loft(rings, "trunk")


def girdle(shape, prof, z0, z1, lining=0.08):
    """A short shell round the trunk between z0 and z1 (a corset, faulds, a cuirass's skirt): both edges turned in."""
    zs = [z0] + [z for z in prof.zs if z0 < z < z1] + [z1]
    rings = [prof.ring(z0 + lining, -0.035), prof.ring(z0, -0.035)]
    rings += [prof.ring(z) for z in zs]
    rings += [prof.ring(z1, -0.035), prof.ring(z1 - lining, -0.035)]
    shape.loft(rings, "trunk")


class Tube:
    """A tube round a limb: centre (x, y), keys z -> (half x, half y, corner radius, dx, dy)."""

    def __init__(self, centre, keys, n=LIMB_N):
        self.c = centre
        self.keys = keys
        self.n = n

    def ring_at(self, z, grow=0.0):
        hx, hy, r, dx, dy = G.interp(self.keys, z)
        return (self.c[0] + dx, self.c[1] + dy, hx + grow, hy + grow, r + grow)

    def ring(self, z, grow=0.0, n=None):
        cx, cy, hx, hy, r = self.ring_at(z, grow)
        return L.rrect(cx, cy, z, hx, hy, r, *(n or self.n))


def tube(shape, t, zs, region, lining=0.06, turn_bottom=True, turn_top=True):
    """A tube along `zs` (bottom to top), each open end turned in by `lining`."""
    rings = []
    z0, z1 = zs[0], zs[-1]
    if turn_bottom:
        rings += [t.ring(z0 + lining, -0.03), t.ring(z0, -0.03)]
    rings += [t.ring(z) for z in zs]
    if turn_top:
        rings += [t.ring(z1, -0.03), t.ring(z1 - lining, -0.03)]
    shape.loft(rings, region)


def fan(shape, ring, region, down=True):
    """A flat cap over a ring (counter-clockwise from above): facing down (a sole) or up."""
    base = len(shape.co)
    n = len(ring)
    centre = sum(ring, V()) / n
    shape._pts(list(ring) + [centre], region)
    for i in range(n):
        a, b = base + i, base + (i + 1) % n
        f = (base + n, b, a) if down else (a, b, base + n)
        shape._face(f, ((0.98, 0.98), (0.99, 0.98), (0.99, 0.99)), True)


def leg_tag(side):
    return "legL" if side > 0 else "legR"


def arm_region(side):
    return "armL" if side > 0 else "armR"


def leg_tube(shape, side, keys, zs, lining=0.06, turn_top=True, turn_bottom=True, n=LIMB_N):
    """A trouser leg, a greave, a boot's shaft round one leg (x = +-0.5), moving with that leg only."""
    shape.with_tag(leg_tag(side))
    t = Tube((0.5 * side, 0.0), keys, n)
    tube(shape, t, zs, "trunk", lining, turn_bottom, turn_top)
    shape.with_tag(None)
    return t


def arm_tube(shape, side, keys, zs, lining=0.05, turn_top=True, turn_bottom=True, n=LIMB_N, tag=None):
    shape.with_tag(tag)
    t = Tube((1.5 * side, 0.0), keys, n)
    tube(shape, t, zs, arm_region(side), lining, turn_bottom, turn_top)
    shape.with_tag(None)
    return t


def foot(shape, side, grow=0.05, toe=0.12, top=-1.6, sole=0.035, heel=0.0, inner=False):
    """A boot's foot or a sabaton round the block foot (x = +-0.5, z -2..-1.7): a sole under it, the toe a little
    forward, up to `top` over the ankle; it turns with the foot. `inner`: the feet touch, so its inner face reaches
    only INNER_REACH of its growth past the midline, the rest of it outward."""
    cx = (0.5 + (grow * (1 - INNER_REACH) / 2 if inner else 0.0)) * side
    hx = 0.5 + (grow * (1 + INNER_REACH) / 2 if inner else grow)
    shape.with_tag("footL" if side > 0 else "footR")
    rings = []
    for z, ty, r in ((SOLE - sole, toe, 0.12), (SOLE + 0.06, toe, 0.14), (-1.86, toe * 0.8, 0.16),
                     (-1.74, toe * 0.25, 0.16), (top, 0.0, 0.16)):
        hy = 0.5 + grow + ty * 0.5 + heel * 0.5
        rings.append(L.rrect(cx, -ty * 0.5 + heel * 0.5, z, hx, hy, r, *LIMB_N))
    fan(shape, rings[0], "trunk", down=True)
    rings.append(L.rrect(cx, 0.0, top, hx - 0.03, 0.5 + grow - 0.03, 0.14, *LIMB_N))
    rings.append(L.rrect(cx, 0.0, top - 0.05, hx - 0.03, 0.5 + grow - 0.03, 0.14, *LIMB_N))
    shape.loft(rings, "trunk")
    shape.with_tag(None)


def hand_shell(shape, side, grow=0.045, top=0.42, flare=0.0, n=LIMB_N):
    """A glove or a gauntlet round the block hand (z 0..0.3) up over the wrist, its cuff flared by `flare`."""
    cx = 1.5 * side
    h = 0.5 + grow
    shape.with_tag("handL" if side > 0 else "handR")
    rings = [L.rrect(cx, 0.0, -0.035, h - 0.04, h - 0.04, 0.16, *n), L.rrect(cx, 0.0, 0.03, h, h, 0.17, *n),
             L.rrect(cx, 0.0, 0.3, h, h, 0.15, *n), L.rrect(cx, 0.0, top, h + flare, h + flare, 0.15 + flare, *n),
             L.rrect(cx, 0.0, top, h + flare - 0.03, h + flare - 0.03, 0.13 + flare, *n),
             L.rrect(cx, 0.0, top - 0.05, h + flare - 0.03, h + flare - 0.03, 0.13 + flare, *n)]
    fan(shape, rings[0], arm_region(side), down=True)
    shape.loft(rings, arm_region(side))
    shape.with_tag(None)


def front_panel(shape, prof, zs, half, grow, depth=0.02, region="trunk"):
    """A panel down the garment's flat front, its half width `half(z)` (a stomacher, a placket, a plastron)."""
    rings = []
    for z in zs:
        y_out = prof.front(z) - grow
        y_in = y_out + depth + grow * 0.8
        w = half(z)
        rings.append([V((w, y_in, z)), V((-w, y_in, z)), V((-w, y_out, z)), V((w, y_out, z))])
    G.closed_strip(shape, rings, region)


def back_panel(shape, prof, zs, half, grow, depth=0.02, region="trunk"):
    rings = []
    for z in zs:
        y_out = prof.back(z) + grow
        y_in = y_out - depth - grow * 0.8
        w = half(z)
        rings.append([V((w, y_out, z)), V((-w, y_out, z)), V((-w, y_in, z)), V((w, y_in, z))])
    G.closed_strip(shape, rings, region)


def buttons(shape, prof, zs, size=0.07, grow=0.03, x=0.0, region="trunk"):
    for z in zs:
        y = prof.front(z) - grow - size * 0.2
        shape.box(V((x, y, z)), (size, size, size * 0.5), region)


class Sleeve2:
    """A sleeve whose rings bulge outward and to the front and back but not in towards the torso: keys z -> (half
    across, half depth, corner radius, outward shift)."""

    def __init__(self, keys, cuff):
        self.keys = keys
        self.cuff = cuff

    def ring(self, side, z, grow=0.0):
        hx, hy, r, dx = G.interp(self.keys, z)
        return L.rrect(1.5 * side + dx * side, 0.0, z, hx + grow, hy + grow, r + grow, *G.ARM_N)

    def ring_at(self, side, z):
        return G.interp(self.keys, z)


def deep_lining(half, cuff, lining, wide=0.66, snug=0.64, reach=0.9):
    """The heights (top down) the turned-in cuff of a sleeve reaches inside it: a narrow sleeve keeps a short turn,
    a wide one (half size `half(z)` over `wide` at its cuff) is lined up to where it closes in on the arm (`snug`, at
    most `reach` over the cuff), so an arm swinging forward never shows the sleeve's inside (faces are one-sided)."""
    if half(cuff) < wide:
        return [cuff + lining]
    top = cuff + lining
    while top < cuff + reach and half(top + 0.05) > snug:
        top += 0.05
    return [top, (top + cuff) / 2] if top - cuff > 0.3 else [top]


def sleeve2_on(shape, side, sl, lining=0.1, zs=(0.42, 0.55, 0.75, 0.95, 1.1, 1.25, 1.38, 1.5, 1.62, 1.75, 1.86,
                                               1.95)):
    region = arm_region(side)
    cuff = sl.cuff
    zs = [z for z in zs if z > cuff + 0.04]
    inside = deep_lining(lambda z: max(sl.ring_at(side, z)[:2]), cuff, lining)
    rings = [sl.ring(side, z, -0.03) for z in inside] + [sl.ring(side, cuff, -0.03), sl.ring(side, cuff)]
    rings += [sl.ring(side, z) for z in zs]
    hx, hy, r, dx = G.interp(sl.keys, 1.99)
    cx = (1.5 + dx) * side
    rings.append(L.rrect(cx, 0.0, 2.005, hx - 0.01, hy - 0.01, r, *G.ARM_N))
    rings.append(L.rrect(cx, 0.0, 2.025, hx - 0.12, hy - 0.12, max(0.05, r - 0.08), *G.ARM_N))
    shape.loft(rings, region, cap=True)


def sleeve_on(shape, side, sl, lining=0.1, zs=None, lift=0.0):
    """A sleeve (G.Sleeve) from the cuff (lining turned in) up over the shoulder, capped (`lift`: a sleeve over
    another one caps that much higher)."""
    region = arm_region(side)
    cuff = sl.cuff
    zs = [z for z in (zs or (0.2, 0.36, 0.48, 0.62, 0.76, 0.9, 1.0, 1.08, 1.18, 1.32, 1.5, 1.68, 1.94))
          if z > cuff + 0.04]
    inside = deep_lining(lambda z: G.interp(sl.keys, z)[0], cuff, lining)
    rings = [sl.ring(side, z, -0.03) for z in inside] + [sl.ring(side, cuff, -0.03), sl.ring(side, cuff)]
    rings += [sl.ring(side, z) for z in zs]
    hs, r = G.interp(sl.keys, 1.99)
    cx = 1.5 * side
    rings.append(L.rrect(cx, 0.0, 2.005 + lift, hs - 0.01, hs - 0.01, r, *G.ARM_N))
    rings.append(L.rrect(cx, 0.0, 2.025 + lift, hs - 0.12, hs - 0.12, max(0.05, r - 0.08), *G.ARM_N))
    shape.loft(rings, region, cap=True)


# ---------------------------------------------------------------------------------------------------------------
# rigid sheets (bmesh: a surface given thickness)


def to_bm(shape):
    bm = bmesh.new()
    vs = [bm.verts.new(c) for c in shape.co]
    for f in shape.faces:
        try:
            face = bm.faces.new([vs[i] for i in f])
            face.smooth = True
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return bm


def from_bm(bm, flat=False):
    sh = L.Shape()
    bm.verts.index_update()
    sh._pts([v.co.copy() for v in bm.verts], "trunk")
    for f in bm.faces:
        sh._face(tuple(v.index for v in f.verts), tuple((0.0, 0.0) for _ in f.verts), flat or not f.smooth)
    return sh


def grid(rows, closed=False):
    """A sheet through rows of points (each row the same count), quads between consecutive rows."""
    sh = L.Shape()
    n = len(rows[0])
    base = []
    for row in rows:
        base.append(len(sh.co))
        sh._pts(list(row), "trunk")
    for j in range(len(rows) - 1):
        for i in range(n if closed else n - 1):
            a, b = base[j] + i, base[j] + (i + 1) % n
            c, d = base[j + 1] + (i + 1) % n, base[j + 1] + i
            sh._face((a, b, c, d), ((0, 0), (0, 0), (0, 0), (0, 0)))
    return sh


def solid(shape, thick, flat=False):
    """The sheet with both faces and its rims (bmesh solidify), faces outward."""
    bm = to_bm(shape)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=thick)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    out = from_bm(bm, flat)
    bm.free()
    return out


def closed(shape):
    """A closed shape's faces turned outward."""
    bm = to_bm(shape)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    out = from_bm(bm)
    bm.free()
    return out


def merge(*shapes):
    out = L.Shape()
    for s in shapes:
        out.extend(s)
    return out


def lerp(a, b, t):
    return a + (b - a) * t


# ---------------------------------------------------------------------------------------------------------------
# the garments' outline (for the rigid pieces over them)


class Outline:
    """Where the built layers reach (their trunk points, live): the rigid pieces over them keep clear of it."""

    def __init__(self, objs):
        self.pts = []
        for ob in objs:
            mw = ob.matrix_world
            for v, rg in zip(ob.data.vertices, L.regions_of(ob)):
                if rg == "trunk":
                    self.pts.append(mw @ v.co)

    def back(self, x, z, dx=0.2, dz=0.12, default=0.5):
        """How far back the garments reach round (x, z)."""
        best = None
        for p in self.pts:
            if abs(p.z - z) <= dz and abs(p.x - x) <= dx:
                best = p.y if best is None else max(best, p.y)
        return default if best is None else best

    def front(self, x, z, dx=0.2, dz=0.12, default=-0.5):
        best = None
        for p in self.pts:
            if abs(p.z - z) <= dz and abs(p.x - x) <= dx:
                best = p.y if best is None else min(best, p.y)
        return default if best is None else best

    def side(self, z, dz=0.12, default=1.0):
        """Half the garments' width at height z."""
        best = None
        for p in self.pts:
            if abs(p.z - z) <= dz:
                best = abs(p.x) if best is None else max(best, abs(p.x))
        return default if best is None else best


# ---------------------------------------------------------------------------------------------------------------
# rigid pieces


TATTERS = (0.0, 0.55, 0.15, 1.0, 0.3, 0.8, 0.05, 0.65, 0.2, 0.95, 0.4, 0.7, 0.1, 0.85, 0.25, 0.6, 0.0)


def cape(out, base, role, objs, folds=(0.3, -0.9), hem=-1.72, half_top=0.92, half_hem=1.3, gap=0.07, n_u=41,
         thick=0.024, hem_role=None, hem_band=0.14, top=2.07, collar_role=None, amp=1.0, wrap=0.22, tatter=0.0,
         lining_role=None, pleats=4, pleat=0.11, pleat_top=1.8, hem_curve=0.06):
    """A cape from the shoulders (lying on their top) down the back, just outside the garments under it (every column
    follows their outline, never tucking in going down), cut at `folds` into segments that swing
    (Data/LayeredKitSway). `hem_role`: a band along its hem; `collar_role`: a rolled collar along its top.
    2026-12-12 (owner: the cape "like cardboard on my back"): the cloth falls in `pleats` soft folds standing out up to
    `pleat` at the hem (from `pleat_top` down, never into the garments under it), the hem rises `hem_curve` to the
    sides, the sheet is thinner, and the part over the shoulders is a rigid piece of its own (`<base>top`): the panel
    swings from its hinge at the back of the shoulders only."""
    outline = Outline(objs)
    us = [-1 + 2 * i / (n_u - 1) for i in range(n_u)]
    zs = sorted({1.9, 1.6, 1.25, 0.9, 0.6, 0.3, 0.0, -0.3, -0.6, -0.9, -1.2, -1.45, hem, *folds}, reverse=True)
    # no row between the hem's raised sides and the hem
    zs = [z for z in zs if z == hem or z in folds or z >= hem + hem_curve + 0.06]
    zs = [z for z in zs if z >= hem]

    def half(z):
        return lerp(half_top + 0.05, half_hem, L.smoothstep(1.9, hem, z))

    def hem_z(i, u):
        # the hem rises to the sides; `tatter`: a ragged hem, every stretch cut its own length
        rag = tatter * TATTERS[min(len(TATTERS) - 1, int(round((u + 1) / 2 * (len(TATTERS) - 1))))]
        return hem + hem_curve * u * u - rag

    def pleat_at(i, u, z):
        # soft folds: 0 at the edges and between the folds, out to `pleat` (a little uneven) in their middles
        wave = 0.5 - 0.5 * math.cos(math.pi * pleats * (u + 1))
        uneven = 1.0 + 0.22 * math.sin(2.3 * int((u + 1) * pleats / 2) + 0.7)
        return pleat * L.smoothstep(pleat_top, hem, z) * wave * uneven

    # the depth of every column: the garments' back under it and a gap, never less than the row above (the cape
    # hangs), the edges a little forward round the sides where there is room
    depth = {}
    above = [None] * n_u
    for z in zs:
        row = []
        for i, u in enumerate(us):
            x = u * half(z)
            d = outline.back(x, z) + gap
            centre_d = outline.back(0.0, z) + gap
            d = max(d, centre_d - wrap * u * u * L.smoothstep(1.95, 1.2, z))
            if above[i] is not None and z < 1.7:
                d = max(d, above[i] - 0.02)
            row.append(d)
        # smooth across
        sm = [row[0]] + [(row[i - 1] + 2 * row[i] + row[i + 1]) / 4 for i in range(1, n_u - 1)] + [row[-1]]
        row = [max(a, b - 0.005) for a, b in zip(sm, row)]
        above = row
        depth[z] = [d + pleat_at(i, u, z) for i, (d, u) in enumerate(zip(row, us))]
    top_back = max(max(depth[zs[0]]), 0.56)

    def row_at(z):
        return [V((u * half(z), depth[z][i], hem_z(i, u) if z == hem else z)) for i, u in enumerate(us)]

    rows_top = [[V((u * half_top, 0.08, top)) for u in us], [V((u * (half_top + 0.02), 0.34, top - 0.005)) for u in us],
                [V((u * (half_top + 0.04), top_back, top - 0.07)) for u in us]]
    hinge = V((0, top_back, top - 0.04))
    sw = out.sway(base, hinge, "back", amp, folds)
    # the part over the shoulders stays on them; the panel hangs from its last row (just under the hinge)
    out.piece(base + "top", solid(grid(rows_top), thick), role, "UpperTorso")
    seg_rows = [[rows_top[-1]]]
    for z in zs:
        r = row_at(z)
        seg_rows[-1].append(r)
        if z in folds:
            seg_rows.append([r])
    shapes = []
    for k, rows in enumerate(seg_rows):
        fold = None if k == 0 else V((0, depth[folds[k - 1]][n_u // 2], folds[k - 1]))
        shapes.append((solid(grid(rows), thick), fold))
    out.panel(base, shapes, role, sw)
    if lining_role:
        # the cape's lining: a thin sheet just inside it, swinging with it (the same hinge and folds)
        lin = []
        for k, rows in enumerate(seg_rows):
            inner = [[p + V((0, -thick - 0.012, 0.0)) for p in row] for row in rows if row[0].z < top - 0.06]
            lin.append((solid(grid(inner), 0.01) if len(inner) > 1 else None, shapes[k][1]))
        out.panel(base + "lining", lin, lining_role, out.sway(base + "lining", hinge, "back", amp, folds))
    if hem_role:
        band_rows = []
        for z in (hem + hem_band, hem + hem_band * 0.5, hem):
            zz = min(zs, key=lambda q: abs(q - z))
            band_rows.append([V((u * half(z) * 1.006, depth[zz][i] + 0.016, z + hem_z(i, u) - hem))
                              for i, u in enumerate(us)])
        hem_sw = out.sway(base + "hem", hinge, "back", amp, folds)
        segs = [(None, None)] * (len(seg_rows) - 1)
        last_fold = None if len(seg_rows) == 1 else V((0, depth[folds[-1]][n_u // 2], folds[-1]))
        segs.append((solid(grid(band_rows), thick + 0.016), last_fold))
        out.panel(base + "hem", segs, hem_role, hem_sw)
    if collar_role:
        ring = [V((u * (half_top + 0.03), 0.2, top + 0.04)) for u in us]
        rows = [[p + V((0, -0.06, -0.04)) for p in ring], [p + V((0, 0.0, 0.03)) for p in ring],
                [p + V((0, 0.12, 0.0)) for p in ring], [p + V((0, 0.14, -0.08)) for p in ring]]
        out.piece(base + "collar", solid(grid(rows), 0.03), collar_role, "UpperTorso")
    return sw


def disc(centre, normal, radius, depth, seg=12):
    """A small closed disc (a clasp, a gem's setting) facing `normal`."""
    n = V(normal).normalized()
    a = n.orthogonal().normalized()
    b = n.cross(a)
    sh = L.Shape()
    ring_f = [centre + n * depth + (a * math.cos(2 * math.pi * i / seg) + b * math.sin(2 * math.pi * i / seg)) *
              radius for i in range(seg)]
    ring_b = [centre + (a * math.cos(2 * math.pi * i / seg) + b * math.sin(2 * math.pi * i / seg)) * radius * 1.05
              for i in range(seg)]
    verts = ring_b + ring_f + [centre + n * depth * 1.4, centre]
    faces = []
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((i, j, seg + j, seg + i))
        faces.append((seg + i, seg + j, 2 * seg))
        faces.append((j, i, 2 * seg + 1))
    sh.mesh(verts, faces, "trunk")
    return closed(sh)


def head_rings(zs, prof, n=(8, 4, 3)):
    """Rings round the head (centre z HEAD_Z): prof(z) -> (half x, half y, radius, y centre)."""
    out = []
    for z in zs:
        hx, hy, r, cy = prof(z)
        out.append(L.rrect(0.0, cy, z, hx, hy, r, *n))
    return out


def cut(shape, keep):
    """The faces of a shape whose centre `keep(centre)` accepts."""
    out = L.Shape()
    index = {}
    for f, uv, fl in zip(shape.faces, shape.fuv, shape.flat):
        c = sum((shape.co[i] for i in f), V()) / len(f)
        if not keep(c):
            continue
        nf = []
        for i in f:
            if i not in index:
                index[i] = len(out.co)
                out._pts([shape.co[i]], "trunk")
            nf.append(index[i])
        out._face(tuple(nf), uv, fl)
    return out


# ---------------------------------------------------------------------------------------------------------------
# the outfits


def gown_rose():
    """Rose gown (sheet: the pink gown with the violet cape): a fitted bodice with a pointed stomacher, puffed
    sleeves to the wrist, a full skirt in soft folds to the ground; ivory frills, gold piping and buttons; a violet
    cape from the shoulders with a gold hem."""
    o = Outfit("rose", "kit_lc_rose", {
        "cloth2": ("#D97A9A", "Fabric"), "cloth": ("#F3DCE0", "Fabric"), "cloth3": ("#7A3E8E", "Fabric"),
        "gold": ("#D6AE52", "Metal"), "gem": ("#F7C4D8", "Glass"), "lining": ("#774355", "Fabric")})
    hose(o, feet=True)
    keys = [
        (-1.93, (1.5, 0.95, 0.46, 0.0)),
        (-1.5, (1.44, 0.9, 0.43, 0.0)),
        (-1.0, (1.36, 0.83, 0.38, 0.0)),
        (-0.5, (1.27, 0.74, 0.31, 0.0)),
        (0.0, (1.17, 0.66, 0.22, 0.0)),
        (0.3, (1.1, 0.6, 0.15, 0.0)),
        (0.45, (1.07, 0.57, 0.12, 0.0)),
        (1.0, (1.07, 0.575, 0.12, 0.0)),
        (1.5, (1.08, 0.585, 0.12, 0.0)),
        (1.92, (1.08, 0.58, 0.12, 0.0)),
    ]
    zs = [-1.75, -1.55, -1.3, -1.05, -0.8, -0.55, -0.3, -0.1, 0.1, 0.3, 0.45, 0.7, 1.0, 1.3, 1.6, 1.8, 1.92]
    prof = Prof(keys, -1.93, zs=zs, n=TRUNK_F, fold_amp=0.055, fold_count=8, fold_top=0.3, keep_front=0.32)
    # puffed at the shoulder (out and front to back, never in over the bodice), fitted down to a frilled cuff
    sl = Sleeve2([(0.3, (0.6, 0.6, 0.15, 0.0)), (0.55, (0.565, 0.565, 0.13, 0.0)), (1.0, (0.56, 0.56, 0.13, 0.0)),
                  (1.3, (0.585, 0.585, 0.16, 0.02)), (1.48, (0.63, 0.66, 0.26, 0.06)), (1.68, (0.66, 0.68, 0.3, 0.08)),
                  (1.88, (0.63, 0.65, 0.27, 0.06)), (2.0, (0.585, 0.6, 0.2, 0.03))], 0.3)
    main = L.Shape()
    shell(main, prof)
    sleeve2_on(main, 1, sl)
    sleeve2_on(main, -1, sl)
    o.layer("gown", "cloth2", main, skirt=prof.skirt(), weights={"hand": 0.2})

    # ivory: the frill at the hem, the stomacher, the cuffs and the band under the puffs
    trim = L.Shape()
    h = prof.hem
    G.band(trim, lambda z, g: prof.ring(z, g), h, h + 0.2, 0.03, under=0.1)
    G.band(trim, lambda z, g: prof.ring(z, g), h + 0.26, h + 0.33, 0.028)

    def stomacher(z):
        return lerp(0.08, 0.36, L.smoothstep(0.32, 1.85, z))

    front_panel(trim, prof, [0.32, 0.45, 0.7, 1.0, 1.3, 1.6, 1.8, 1.9], stomacher, 0.022)
    for side in (1, -1):
        reg = arm_region(side)
        G.band(trim, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff, sl.cuff + 0.12, 0.03, reg, under=0.07)
        G.band(trim, lambda z, g, s_=side: sl.ring(s_, z, g), 1.3, 1.37, 0.03, reg)
    o.layer("trim", "cloth", trim, weights={"hand": 0.2})

    gold = L.Shape()
    G.band(gold, lambda z, g: prof.ring(z, g), 0.36, 0.43, 0.04)  # waistband
    G.band(gold, lambda z, g: prof.ring(z, g), h + 0.2, h + 0.225, 0.045)
    for side in (1, -1):
        reg = arm_region(side)
        G.band(gold, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff + 0.12, sl.cuff + 0.14, 0.045, reg)
    # piping along the stomacher's edges and buttons down it
    for sx in (1, -1):
        rings = []
        for z in (0.43, 0.7, 1.0, 1.3, 1.6, 1.9):
            w = stomacher(z) * sx
            y = prof.front(z) - 0.03
            rings.append([V((w + 0.02, y + 0.03, z)), V((w - 0.02, y + 0.03, z)), V((w - 0.02, y, z)),
                          V((w + 0.02, y, z))])
        G.closed_strip(gold, rings, "trunk")
    buttons(gold, prof, [0.62, 0.9, 1.18, 1.46, 1.74], size=0.065, grow=0.04)
    G.studs(gold, prof.ring(h + 0.115, 0.03), 4, (0.06, 0.06, 0.02), diamond=True, offset=2)
    o.layer("gold", "gold", gold, weights={"hand": 0.2})

    objs = []  # filled by build (the layers' objects) before the rigid pieces: see build_rigid
    o.rigid = lambda objs_: rose_rigid(o, objs_)
    return o


def rose_rigid(o, objs):
    cape(o, "cape", "cloth3", objs, hem=-1.7, half_top=0.9, half_hem=1.35, hem_role="gold", collar_role="gold")
    # a rose of the gown's colour at the neck's front (a brooch on the stomacher's top)
    o.piece("brooch", disc(V((0, -0.62, 1.86)), V((0, -1, 0)), 0.09, 0.05), "gem", "UpperTorso")



# ---------------------------------------------------------------------------------------------------------------
# armour


def leg_keys(keys, side):
    """Tube keys round one leg (x = +-0.5) whose inner face reaches just past the midline (the legs touch there; the
    face sits INNER_REACH of the growth past it, off the leg's own face): keys z -> (outward growth, half depth, corner
    radius, dy); the outer face grows by all of it."""
    k = INNER_REACH
    return [(z, (0.5 + g * (1 + k) / 2, hy, r, side * g * (1 - k) / 2, dy)) for z, (g, hy, r, dy) in keys]


def lame_band(shape, prof, z_top, z_bot, g_top, g_bot, lining=0.05, region="trunk"):
    """A plate band round the trunk (a fauld lame): its top tucked in at `g_top` over the profile, flaring out to its
    bottom edge at `g_bot`, the bottom edge turned in."""
    mid = (z_top + z_bot) / 2
    rings = [prof.ring(z_bot + lining, g_bot - 0.035), prof.ring(z_bot, g_bot - 0.035), prof.ring(z_bot, g_bot),
             prof.ring(mid, (g_top + g_bot) / 2 + 0.006), prof.ring(z_top, g_top), prof.ring(z_top, g_top - 0.03),
             prof.ring(z_top - 0.04, g_top - 0.03)]
    shape.loft(rings, region)


def lame_grow(lames, z):
    """The growth of the fauld lame showing at height z (lames: (z_top, z_bot, g_top, g_bot), top to bottom)."""
    g = None
    for zt, zb, gt, gb in lames:
        if zb <= z <= zt:
            g = gt + (gb - gt) * (zt - z) / (zt - zb)
    return g


def superellipse(a, b, n, phi):
    """The radius of a rounded square (half sizes a along phi = 0, b across) in direction phi."""
    c, s = max(abs(math.cos(phi)), 1e-9), max(abs(math.sin(phi)), 1e-9)
    return ((c / a) ** n + (s / b) ** n) ** (-1.0 / n)


class Dome:
    """A rounded-square cap over the shoulder (x = +-1.5): phi 0 outward, -90 to the front; theta from the top.
    Its edge comes down to the equator on the outer half and stays high on the inner half, resting on the shoulder."""

    def __init__(self, side, cz=1.86, a=0.74, b=0.84, n=4.0, c=0.34, inner=42.0, outer=92.0):
        self.side, self.cz, self.a, self.b, self.n, self.c = side, cz, a, b, n, c
        self.inner, self.outer = inner, outer
        self.cx = 1.5 * side

    def rad(self, phi):
        return superellipse(self.a, self.b, self.n, phi)

    def edge(self, phi):
        k = abs(phi)
        if k <= math.pi / 2:
            return math.radians(self.outer)
        return math.radians(lerp(self.outer, self.inner, (k - math.pi / 2) / (math.pi / 2)))

    def at(self, phi, t, scale=1.0, lift=0.0):
        th = self.edge(phi) * t
        r = self.rad(phi) * math.sin(th) * scale
        return V((self.cx + self.side * r * math.cos(phi), r * math.sin(phi), self.cz + self.c * math.cos(th) * scale
                  + lift))

    def ring_at(self, phi, rad_scale, z):
        r = self.rad(phi) * rad_scale
        return V((self.cx + self.side * r * math.cos(phi), r * math.sin(phi), z))


def pauldron(o, side, base="pauldron", role="metal", trim_role="gold", dome=None, lames=((0.05, -0.27, 0.955, 1.04),
             (-0.22, -0.5, 0.99, 1.085)), thick=0.035, cols=36, spikes=()):
    """A pauldron on the upper arm: the dome and lames hanging down its outer side (each flaring out, its top tucked
    under the one above), their gilt edges; `spikes`: (phi degrees, t, length, base radius) cones out of the dome."""
    d = dome or Dome(side)
    attach = "LeftUpperArm" if side > 0 else "RightUpperArm"
    tag = "L" if side > 0 else "R"
    phis = [-math.pi + 2 * math.pi * i / cols for i in range(cols)]
    rows = [[d.at(phi, t) for phi in phis] for t in (0.0, 0.2, 0.4, 0.58, 0.74, 0.87, 0.95, 1.0)]
    plate = solid(grid(rows, closed=True), thick)
    trim = L.Shape()
    edge_rows = [[d.at(phi, t, 1.0 + k) for phi in phis] for t, k in ((0.93, 0.012), (0.965, 0.022), (1.0, 0.022),
                                                                      (1.0, 0.0))]
    trim.extend(solid(grid(edge_rows, closed=True), 0.018))
    lphis = [math.radians(-104 + 208 * i / 18) for i in range(19)]
    for zt, zb, st, sb in lames:
        def scale(z, zt=zt, zb=zb, st=st, sb=sb):
            u = (zt - z) / (zt - zb)
            return st + (sb - st) * u + 0.04 * u * (1 - u)

        zs = [zt, zt - (zt - zb) * 0.33, zt - (zt - zb) * 0.66, zb]
        rows = [[d.ring_at(phi, scale(z), d.cz + z) for phi in lphis] for z in zs]
        plate.extend(solid(grid(rows), thick))
        band = [[d.ring_at(phi, scale(z) + k, d.cz + z) for phi in lphis]
                for z, k in ((zb + 0.06, 0.012), (zb + 0.03, 0.024), (zb, 0.024), (zb, 0.0))]
        trim.extend(solid(grid(band), 0.018))
    for phi_d, t, length, r0 in spikes:
        phi = math.radians(phi_d)
        p = d.at(phi, t)
        q = d.at(phi, t + 0.02)
        out = (p - V((d.cx, 0.0, d.cz - 0.25))).normalized()
        plate.extend(cone(p - out * 0.04, out, r0, length))
        del q
    o.piece(f"{base}{tag}", plate, role, attach)
    o.piece(f"{base}{tag}_trim", trim, trim_role, attach)


def cone(base_pt, axis, radius, length, seg=10):
    """A closed cone (a spike) from a base circle round `base_pt` along `axis`."""
    n = V(axis).normalized()
    a = n.orthogonal().normalized()
    b = n.cross(a)
    ring = [base_pt + (a * math.cos(2 * math.pi * i / seg) + b * math.sin(2 * math.pi * i / seg)) * radius
            for i in range(seg)]
    verts = ring + [base_pt + n * length, base_pt]
    faces = []
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((i, j, seg))
        faces.append((j, i, seg + 1))
    sh = L.Shape()
    sh.mesh(verts, faces, "trunk")
    return closed(sh)


def collar_rings(rings, n=(12, 4, 3)):
    """Rings of a collar or a gorget round the neck: (z, half x, half y, corner radius, y centre)."""
    return [L.rrect(0.0, cy, z, hx, hy, r, *n) for z, hx, hy, r, cy in rings]


def gorget(o, base="gorget", role="metal", trim_role="gold", lames=None, thick=0.03):
    """A plate collar lying round the neck over the shoulders' top, in overlapping lames (outermost last), a gilt
    roll along its top edge; low at the front (never over the mouth)."""
    lames = lames or (
        ((2.165, 0.75, 0.73, 0.36, 0.0), (2.14, 0.86, 0.78, 0.37, 0.0), (2.11, 0.96, 0.8, 0.37, 0.0)),
        ((2.135, 0.94, 0.79, 0.37, 0.0), (2.105, 1.05, 0.82, 0.36, 0.0), (2.04, 1.15, 0.84, 0.34, 0.0)),
    )
    plate = L.Shape()
    for lame in lames:
        plate.extend(solid(grid(collar_rings(lame), closed=True), thick))
    top = lames[0][0]
    z, hx, hy, r, cy = top
    roll = [(z - 0.02, hx + 0.005, hy + 0.005, r, cy), (z + 0.012, hx + 0.012, hy + 0.012, r, cy),
            (z + 0.02, hx + 0.04, hy + 0.04, r + 0.02, cy), (z - 0.005, hx + 0.05, hy + 0.05, r + 0.03, cy)]
    trim = solid(grid(collar_rings(roll), closed=True), 0.02)
    o.piece(base, plate, role, "UpperTorso")
    o.piece(base + "_trim", trim, trim_role, "UpperTorso")


def curved_plate(x0, x1, rows_z, y_of, cols=11, bend=0.06):
    """A sheet across x0..x1 (rows at heights rows_z): y_of(z) its front at the middle, curving back by `bend` at
    its sides."""
    rows = []
    for z in rows_z:
        row = []
        for i in range(cols):
            u = -1 + 2 * i / (cols - 1)
            x = lerp(x0, x1, (u + 1) / 2)
            row.append(V((x, y_of(z) + bend * u * u, z)))
        rows.append(row)
    return rows


def tasset(o, side, prof_front, base="tasset", role="metal", trim_role="gold", lames=None, thick=0.03):
    """Thigh plates hanging from the faulds in front of a thigh (on the upper leg: they swing with it): lames from
    the top (each tucked behind the one above), gilt along every bottom edge."""
    cx = 0.5 * side
    x0, x1 = (cx - 0.38, cx + 0.44) if side > 0 else (cx - 0.44, cx + 0.38)
    lames = lames or ((-0.16, -0.45, -0.035, -0.095), (-0.41, -0.72, -0.075, -0.13))
    plate = L.Shape()
    trim = L.Shape()
    for zt, zb, dt, db in lames:
        def y_of(z, zt=zt, zb=zb, dt=dt, db=db):
            return prof_front(z) + dt + (db - dt) * (zt - z) / (zt - zb)

        zs = [zt, (zt + zb) / 2, zb]
        plate.extend(solid(grid(curved_plate(x0, x1, zs, y_of)), thick))
        band = curved_plate(x0 - 0.004, x1 + 0.004, [zb + 0.05, zb], lambda z, y_=y_of: y_(z) - 0.016)
        trim.extend(solid(grid(band), 0.018))
    attach = "LeftUpperLeg" if side > 0 else "RightUpperLeg"
    tag = "L" if side > 0 else "R"
    o.piece(f"{base}{tag}", plate, role, attach)
    o.piece(f"{base}{tag}_trim", trim, trim_role, attach)


def knee_cop(o, side, base="poleyn", role="metal", trim_role="gold", centre=(0.0, -0.6, -0.86), radii=(0.31, 0.25, 0.1),
             thick=0.03, fan=True):
    """A knee cop (on the lower leg): a shallow cap over the knee's front, a gilt rim, a fan wing on the outer side."""
    cx = 0.5 * side + centre[0] * side
    c = V((cx, centre[1], centre[2]))
    rx, rz, depth = radii

    def at(th, ph, k=1.0):
        return c + V((rx * math.sin(th) * math.cos(ph) * k, -depth * math.cos(th) * k, rz * math.sin(th) * math.sin(ph) * k))

    phs = [2 * math.pi * i / 20 for i in range(20)]
    rows = [[at(math.radians(t), ph) for ph in phs] for t in (0, 25, 50, 70, 85, 92)]
    plate = solid(grid(rows, closed=True), thick)
    rim = [[at(math.radians(t), ph, k) for ph in phs] for t, k in ((84, 1.03), (90, 1.05), (93, 1.04))]
    trim = solid(grid(rim, closed=True), 0.016)
    if fan:
        # a small fan on the outer side of the knee
        fx = cx + side * (rx + 0.02)
        rows = []
        for z in (c.z + 0.17, c.z, c.z - 0.17):
            w = 0.17 - abs(z - c.z) * 0.35
            rows.append([V((fx + side * 0.02, c.y + 0.1 - w, z)), V((fx + side * 0.05, c.y + 0.1, z)),
                         V((fx + side * 0.02, c.y + 0.1 + w, z))])
        plate.extend(solid(grid(rows), thick))
    attach = "LeftLowerLeg" if side > 0 else "RightLowerLeg"
    tag = "L" if side > 0 else "R"
    o.piece(f"{base}{tag}", plate, role, attach)
    o.piece(f"{base}{tag}_trim", trim, trim_role, attach)


# ---------------------------------------------------------------------------------------------------------------
# plate armour


def armour_plate():
    """Knight's plate (sheet: the knights in blue, silver, crimson and gold): a quilted gambeson to mid-thigh (main
    colour) under a breastplate with a gilt ridge, three fauld lames and a sword belt; greaves, sabatons, vambraces
    and flared gauntlets; rigid: three-lame pauldrons, a lamed gorget, tassets on the thighs, knee cops with fans and a
    cape (second colour) with a gilt hem."""
    o = Outfit("plate", "kit_lc_plate", {
        "cloth2": ("#3E6FB8", "Fabric"), "cloth3": ("#22345E", "Fabric"), "metal": ("#B9C2CC", "Metal"),
        "gold": ("#D4AF5A", "Metal"), "leather": ("#4A3322", "Leather"), "lining": ("#223D65", "Fabric")})
    hose(o, feet=False)  # the thighs' inner sides show between the faulds in a stride
    # the gambeson: snug, a short skirt over the thighs that follows them (the tassets ride on the thighs)
    under = Prof([(-0.8, (1.17, 0.68, 0.22, 0.0)), (-0.4, (1.14, 0.655, 0.19, 0.0)), (0.0, (1.1, 0.62, 0.16, 0.0)),
                  (0.3, (1.08, 0.59, 0.13, 0.0)), (0.5, (1.07, 0.58, 0.12, 0.0)), (1.92, (1.07, 0.58, 0.12, 0.0))],
                 -0.8, zs=[-0.65, -0.5, -0.35, -0.2, -0.05, 0.1, 0.25, 0.4, 0.6, 1.0, 1.4, 1.78, 1.92], n=TRUNK_F)
    sl = G.Sleeve([(0.3, (0.545, 0.1)), (1.2, (0.56, 0.11)), (2.0, (0.6, 0.12))], 0.3)
    main = L.Shape()
    shell(main, under, lining=0.1)
    sleeve_on(main, 1, sl, lining=0.08)
    sleeve_on(main, -1, sl, lining=0.08)
    weights = {"hips": (-0.3, 0.12), "hand": 0.6}
    o.layer("under", "cloth2", main, skirt=under.skirt(), weights=weights)

    # the breastplate (its chest forward) and the faulds
    cuir = Prof([(0.28, (1.13, 0.645, 0.16, 0.0)), (0.6, (1.14, 0.665, 0.17, -0.012)), (1.0, (1.16, 0.7, 0.2, -0.035)),
                 (1.4, (1.17, 0.72, 0.22, -0.05)), (1.75, (1.15, 0.685, 0.2, -0.025)), (1.92, (1.13, 0.645, 0.16, 0.0))],
                0.28, zs=[0.45, 0.7, 1.0, 1.25, 1.5, 1.75, 1.92], n=TRUNK_F)
    plate = L.Shape()
    shell(plate, cuir, lining=0.06, lift=0.035)
    lames = ((0.36, 0.12, 0.04, 0.08), (0.16, -0.08, 0.07, 0.11), (-0.04, -0.28, 0.1, 0.14))
    for zt, zb, gt, gb in lames:
        lame_band(plate, under, zt, zb, gt, gb)
    o.layer("plate", "metal", plate, weights=weights)

    limbs = L.Shape()
    for side in (1, -1):
        leg_tube(limbs, side, leg_keys([(-1.74, (0.12, 0.575, 0.14, 0.0)), (-1.45, (0.13, 0.59, 0.15, 0.012)),
                                        (-1.15, (0.13, 0.595, 0.15, 0.0)), (-0.72, (0.11, 0.575, 0.14, 0.0))], side),
                 [-1.74, -1.55, -1.3, -1.05, -0.88, -0.72], lining=0.05)
        foot(limbs, side, grow=0.075, toe=0.2, top=-1.62, inner=True)
        arm_tube(limbs, side, [(0.34, (0.6, 0.6, 0.13, 0.0, 0.0)), (0.7, (0.615, 0.615, 0.135, 0.0, 0.0)),
                               (1.04, (0.63, 0.64, 0.14, 0.0, 0.02))], [0.34, 0.55, 0.8, 1.04], lining=0.05)
        hand_shell(limbs, side, grow=0.06, top=0.47, flare=0.08)
    o.layer("limbs", "metal", limbs, weights=weights)

    trim = L.Shape()
    # the breastplate's ridge, the lames' gilt edges and rivets, the greaves' and vambraces' bands, the gauntlets' cuffs
    front_panel(trim, cuir, [0.45, 0.7, 1.0, 1.25, 1.5, 1.75, 1.88], lambda z: 0.032, 0.014)
    for zt, zb, gt, gb in lames:
        G.band(trim, lambda z, g, gt=gt, gb=gb, zt=zt, zb=zb: under.ring(z, gt + (gb - gt) * (zt - z) / (zt - zb) + g),
               zb, zb + 0.045, 0.012)
    G.studs(trim, under.ring(0.3, 0.075 + 0.012), 4, (0.05, 0.05, 0.02), offset=2)
    for side in (1, -1):
        reg = arm_region(side)
        for z0, z1 in ((0.34, 0.39), (0.98, 1.04)):
            G.band(trim, lambda z, g, s_=side: Tube((1.5 * s_, 0.0), [(0.34, (0.6, 0.6, 0.13, 0.0, 0.0)),
                   (0.7, (0.615, 0.615, 0.135, 0.0, 0.0)), (1.04, (0.63, 0.64, 0.14, 0.0, 0.02))]).ring(z, g),
                   z0, z1, 0.014, reg)
        t = Tube((0.5 * side, 0.0), leg_keys([(-1.74, (0.12, 0.575, 0.14, 0.0)), (-1.45, (0.13, 0.59, 0.15, 0.012)),
                                               (-1.15, (0.13, 0.595, 0.15, 0.0)), (-0.72, (0.11, 0.575, 0.14, 0.0))],
                                              side))
        trim.with_tag(leg_tag(side))
        G.band(trim, lambda z, g, t_=t: t_.ring(z, g), -0.78, -0.72, 0.014)
        G.band(trim, lambda z, g, t_=t: t_.ring(z, g), -1.74, -1.69, 0.014)
        trim.with_tag("handL" if side > 0 else "handR")
        h = 0.5 + 0.06 + 0.08
        G.band(trim, lambda z, g, s_=side, h_=h: L.rrect(1.5 * s_, 0.0, z, h_ + g, h_ + g, 0.23 + g, *LIMB_N),
               0.42, 0.47, 0.014, reg)
        trim.with_tag(None)
    _cx, cy, _hx, hy, _r = cuir.ring_at(0.37)
    trim.box(V((0.0, cy - hy - 0.075, 0.37)), (0.2, 0.17, 0.04), "trunk")  # the belt's buckle
    o.layer("trim", "gold", trim, weights=weights)

    belt = L.Shape()
    G.band(belt, lambda z, g: cuir.ring(z, g), 0.3, 0.44, 0.04)
    o.layer("belt", "leather", belt, weights=weights)
    o.rigid = lambda objs_: plate_rigid(o, objs_, under)
    return o


def plate_rigid(o, objs, under):
    for side in (1, -1):
        # 2026-12-12 (owner: "the pauldrons are huge"): a smaller dome and two shorter lames
        dome = Dome(side, cz=1.84, a=0.63, b=0.72, c=0.28)
        pauldron(o, side, dome=dome, lames=((0.04, -0.2, 0.96, 1.03), (-0.16, -0.36, 0.99, 1.06)), cols=32)
        tasset(o, side, under.front)
        knee_cop(o, side)
    gorget(o)
    cape(o, "cape", "cloth3", objs, folds=(0.3, -0.85), hem=-1.5, half_top=0.88, half_hem=1.22, hem_role="gold",
         top=2.04, gap=0.08)



def tapered(path, radii, seg=10, cap_end=True):
    """A closed tube along `path` (points), its radius `radii` at each point (a horn, a tail): circles across the
    path's direction, the far end closed to a point."""
    sh = L.Shape()
    rings = []
    prev_a = None
    for k, p in enumerate(path):
        t = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized()
        a = (prev_a - t * prev_a.dot(t)).normalized() if prev_a is not None else t.orthogonal().normalized()
        prev_a = a
        b = t.cross(a)
        rings.append([p + (a * math.cos(2 * math.pi * i / seg) + b * math.sin(2 * math.pi * i / seg)) * radii[k]
                      for i in range(seg)])
    verts = [v for r in rings for v in r]
    faces = []
    for j in range(len(rings) - 1):
        for i in range(seg):
            a, b = j * seg + i, j * seg + (i + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    base = len(verts)
    verts.append(sum(rings[0], V()) / seg)
    for i in range(seg):
        faces.append(((i + 1) % seg, i, base))
    if cap_end:
        last = (len(rings) - 1) * seg
        verts.append(sum(rings[-1], V()) / seg)
        for i in range(seg):
            faces.append((last + i, last + (i + 1) % seg, base + 1))
    sh.mesh(verts, faces, "trunk")
    return closed(sh)


def bezier(p0, p1, p2, n):
    return [p0 * (1 - t) ** 2 + p1 * 2 * t * (1 - t) + p2 * t * t for t in (k / (n - 1) for k in range(n))]


def helm(o, base="helm", role="metal", trim_role="gold", visor_role="dark", rings=None, horns=True, crown=5):
    """A closed helm over the head (it hides the hair): its rim resting on the shoulders' top, a dark visor slit at
    the eyes, a gilt keel down its front and round its rim, horns curving out of its sides and a crown of spikes."""
    rings = rings or [(2.12, 0.67, 0.67, 0.3, 0.0), (2.2, 0.705, 0.705, 0.3, 0.0), (2.45, 0.715, 0.715, 0.3, 0.0),
                      (2.8, 0.71, 0.71, 0.3, 0.0), (3.02, 0.68, 0.68, 0.32, 0.0), (3.18, 0.6, 0.6, 0.34, 0.0),
                      (3.28, 0.44, 0.44, 0.3, 0.0), (3.33, 0.22, 0.22, 0.18, 0.0)]
    n = (8, 4, 3)
    shell_ = L.Shape()
    rs = collar_rings([(rings[0][0] + 0.06, rings[0][1] - 0.04, rings[0][2] - 0.04, rings[0][3], 0.0)], n)
    rs += collar_rings(rings, n)
    shell_.loft(rs, "trunk", cap=True)
    plate = closed(shell_)
    trim = L.Shape()
    z0 = rings[0][0]
    rim = [(z0 - 0.005, 0.69, 0.69, 0.31, 0.0), (z0 + 0.06, 0.725, 0.725, 0.31, 0.0)]
    trim.loft(collar_rings([(z0 - 0.005, 0.66, 0.66, 0.3, 0.0)] + rim + [(z0 + 0.075, 0.70, 0.70, 0.3, 0.0)], n),
              "trunk")
    trim = closed(trim)
    # the keel: a strip down the front from the crown to the visor
    keel = []
    for z in (3.2, 3.05, 2.9, 2.74):
        hx = 0.71 if z < 2.95 else (0.68 if z < 3.1 else 0.62)
        keel.append([V((0.035, -hx + 0.02, z)), V((-0.035, -hx + 0.02, z)), V((-0.035, -hx - 0.03, z)),
                     V((0.035, -hx - 0.03, z))])
    ks = L.Shape()
    G.closed_strip(ks, keel, "trunk")
    trim.extend(ks)
    visor = L.Shape()
    visor.box(V((0.0, -0.72, 2.64)), (0.86, 0.04, 0.09), "trunk")
    visor.box(V((0.0, -0.72, 2.43)), (0.06, 0.04, 0.26), "trunk")
    o.piece(base, plate, role, "Head")
    o.piece(base + "_trim", trim, trim_role, "Head")
    o.piece(base + "_visor", visor, visor_role, "Head")
    if horns:
        hs = L.Shape()
        for side in (1, -1):
            p0, p1, p2 = V((0.62 * side, 0.02, 2.92)), V((1.12 * side, 0.0, 2.98)), V((1.22 * side, -0.08, 3.55))
            path = bezier(p0, p1, p2, 9)
            hs.extend(tapered(path, [0.15, 0.145, 0.135, 0.12, 0.1, 0.08, 0.06, 0.035, 0.008]))
        o.piece(base + "_horns", hs, "ermine" if role == "bone" else "gold", "Head")
    if crown:
        cs = L.Shape()
        for k in range(crown):
            x = -0.36 + 0.72 * k / (crown - 1)
            p = V((x, 0.0, 3.25 - 0.12 * (x / 0.36) ** 2))
            ax = V((x * 0.35, 0.0, 1.0)).normalized()
            cs.extend(cone(p - ax * 0.05, ax, 0.075, 0.3 - 0.07 * abs(x) / 0.36))
        o.piece(base + "_crown", cs, role, "Head")


def fur_collar(o, base="furcollar", role="ermine", under_role="erminedark", rings=None, tufts=16, amp=0.03):
    """A thick fur roll round the shoulders (a fur mantle's collar): tufted rings from the neck out and down over the
    shoulders' edge, its underside shaded."""
    rings = rings or [(1.9, 1.08, 0.84, 0.4, 0.0), (2.02, 1.2, 0.9, 0.42, 0.0), (2.14, 1.17, 0.9, 0.44, 0.0),
                      (2.23, 1.02, 0.86, 0.42, 0.0), (2.24, 0.86, 0.8, 0.4, 0.0), (2.15, 0.76, 0.74, 0.36, 0.0),
                      (2.06, 0.74, 0.72, 0.34, 0.0)]
    rs = []
    for k, ring in enumerate(collar_rings(rings, (12, 4, 3))):
        rs.append(L.folded(ring, amp * (1.0 if 0 < k < len(rings) - 1 else 0.4), tufts, phase=0.3 * k))
    top = L.Shape()
    top.loft(rs, "trunk")
    o.piece(base, solid(top, 0.04), role, "UpperTorso")
    under = L.Shape()
    ur = collar_rings([(1.9, 1.06, 0.82, 0.4, 0.0), (1.94, 0.92, 0.76, 0.38, 0.0), (2.05, 0.76, 0.72, 0.34, 0.0)],
                      (12, 4, 3))
    under.loft(ur, "trunk")
    o.piece(base + "_under", solid(under, 0.03), under_role, "UpperTorso")


def armour_dread():
    """Dread knight (sheet: the black knight with the spiked helm, the horned warlord): blackened plate over a long
    dark skirt, a closed horned helm with a crown of spikes, spiked pauldrons, a fur collar, a ragged cape and a
    gem on the breastplate."""
    o = Outfit("dread", "kit_lc_dread", {
        "cloth2": ("#26262C", "Fabric"), "cloth3": ("#3A1014", "Fabric"), "metal": ("#3A3C44", "Metal"),
        "gold": ("#9A9EA8", "Metal"), "leather": ("#2E221A", "Leather"), "darkleather": ("#1C140F", "Leather"),
        "dark": ("#141416", "Metal"), "gem": ("#C0283A", "Glass"), "ermine": ("#4A4440", "Fabric"),
        "erminedark": ("#342F2C", "Fabric"), "lining": ("#151518", "Fabric")})
    hose(o, feet=False)
    under = Prof([(-1.2, (1.3, 0.78, 0.3, 0.0)), (-0.8, (1.24, 0.73, 0.26, 0.0)), (-0.3, (1.16, 0.67, 0.2, 0.0)),
                  (0.1, (1.1, 0.62, 0.15, 0.0)), (0.45, (1.07, 0.58, 0.12, 0.0)), (1.92, (1.07, 0.58, 0.12, 0.0))],
                 -1.2, zs=[-1.05, -0.9, -0.75, -0.6, -0.45, -0.3, -0.15, 0.0, 0.15, 0.3, 0.45, 0.8, 1.2, 1.6, 1.92],
                 n=TRUNK_F, fold_amp=0.03, fold_count=7, fold_top=-0.1, keep_front=0.4)
    sl = G.Sleeve([(0.3, (0.545, 0.1)), (1.2, (0.56, 0.11)), (2.0, (0.6, 0.12))], 0.3)
    main = L.Shape()
    shell(main, under, lining=0.12)
    sleeve_on(main, 1, sl, lining=0.08)
    sleeve_on(main, -1, sl, lining=0.08)
    weights = {"hand": 0.6}
    o.layer("under", "cloth2", main, skirt=under.skirt(), weights=weights)

    cuir = Prof([(0.24, (1.12, 0.64, 0.14, 0.0)), (0.55, (1.12, 0.66, 0.15, -0.015)), (1.0, (1.17, 0.71, 0.19, -0.04)),
                 (1.42, (1.19, 0.74, 0.21, -0.06)), (1.76, (1.16, 0.69, 0.2, -0.03)), (1.92, (1.13, 0.645, 0.16, 0.0))],
                0.24, zs=[0.4, 0.7, 1.0, 1.25, 1.5, 1.76, 1.92], n=TRUNK_F)
    plate = L.Shape()
    shell(plate, cuir, lining=0.06, lift=0.035)
    lames = ((0.32, 0.08, 0.05, 0.1), (0.12, -0.14, 0.09, 0.15))
    for zt, zb, gt, gb in lames:
        lame_band(plate, under, zt, zb, gt, gb)
    o.layer("plate", "metal", plate, weights=weights)

    limbs = L.Shape()
    greave = [(-1.74, (0.13, 0.58, 0.12, 0.0)), (-1.4, (0.14, 0.6, 0.13, 0.01)), (-1.05, (0.14, 0.6, 0.13, 0.0)),
              (-0.78, (0.12, 0.58, 0.12, 0.0))]
    vam = [(0.34, (0.6, 0.6, 0.12, 0.0, 0.0)), (0.75, (0.62, 0.62, 0.12, 0.0, 0.0)), (1.0, (0.66, 0.68, 0.14, 0.0, 0.03)),
           (1.1, (0.72, 0.74, 0.16, 0.02, 0.05))]
    for side in (1, -1):
        leg_tube(limbs, side, leg_keys(greave, side), [-1.74, -1.55, -1.3, -1.05, -0.9, -0.78], lining=0.05)
        foot(limbs, side, grow=0.08, toe=0.28, top=-1.62, inner=True)
        arm_tube(limbs, side, [(z, (k[0], k[1], k[2], k[3] * side, k[4])) for z, k in vam], [0.34, 0.6, 0.85, 1.0, 1.1],
                 lining=0.05)
        hand_shell(limbs, side, grow=0.06, top=0.48, flare=0.11)
    o.layer("limbs", "metal", limbs, weights=weights)

    trim = L.Shape()
    front_panel(trim, cuir, [0.4, 0.7, 1.0, 1.25, 1.5, 1.76, 1.88], lambda z: 0.03, 0.014)
    for zt, zb, gt, gb in lames:
        G.band(trim, lambda z, g, gt=gt, gb=gb, zt=zt, zb=zb: under.ring(z, gt + (gb - gt) * (zt - z) / (zt - zb) + g),
               zb, zb + 0.045, 0.012)
    G.band(trim, lambda z, g: cuir.ring(z, g), 0.24, 0.29, 0.014)
    for side in (1, -1):
        reg = arm_region(side)
        vt = Tube((1.5 * side, 0.0), [(z, (k[0], k[1], k[2], k[3] * side, k[4])) for z, k in vam])
        G.band(trim, lambda z, g, t_=vt: t_.ring(z, g), 1.04, 1.1, 0.014, reg)
        G.band(trim, lambda z, g, t_=vt: t_.ring(z, g), 0.34, 0.39, 0.014, reg)
        t = Tube((0.5 * side, 0.0), leg_keys(greave, side))
        trim.with_tag(leg_tag(side))
        G.band(trim, lambda z, g, t_=t: t_.ring(z, g), -1.74, -1.69, 0.014)
        trim.with_tag(None)
    o.layer("trim", "gold", trim, weights=weights)

    straps = L.Shape()
    G.band(straps, lambda z, g: cuir.ring(z, g), 0.3, 0.42, 0.04)
    # a hip belt slung low over the faulds, from the right hip down to the left
    _cx, cy, _hx, hy, _r = cuir.ring_at(0.36)
    straps.box(V((0.0, cy - hy - 0.06, 0.36)), (0.22, 0.12, 0.05), "trunk")
    o.layer("straps", "darkleather", straps, weights=weights)
    o.rigid = lambda objs_: dread_rigid(o, objs_, cuir)
    return o


def dread_rigid(o, objs, cuir):
    for side in (1, -1):
        # 2026-12-12: a size smaller (the plate's pauldrons were "huge"), the spikes a little shorter
        dome = Dome(side, cz=1.86, a=0.7, b=0.78, c=0.33)
        pauldron(o, side, dome=dome, lames=((0.04, -0.22, 0.96, 1.04), (-0.18, -0.4, 0.995, 1.08),
                                            (-0.36, -0.54, 1.03, 1.11)),
                 spikes=((-40, 0.55, 0.25, 0.065), (0, 0.62, 0.33, 0.08), (40, 0.55, 0.25, 0.065)))
    helm(o)
    fur_collar(o)
    o.piece("emblem", disc(V((0, cuir.front(1.32) - 0.03, 1.32)), V((0, -1, 0)), 0.15, 0.06), "gem", "UpperTorso")
    ring = L.Shape()
    ring.extend(disc(V((0, cuir.front(1.32) - 0.01, 1.32)), V((0, -1, 0)), 0.21, 0.04))
    o.piece("emblem_rim", ring, "gold", "UpperTorso")
    cape(o, "cape", "cloth3", objs, folds=(0.3, -0.85), hem=-1.55, half_top=0.9, half_hem=1.3, top=2.03, gap=0.09,
         tatter=0.22)



# ---------------------------------------------------------------------------------------------------------------
# robes


def fur_band(shape, ring, z0, z1, grow, region="trunk", under=0.0, tufts=22, amp=0.016):
    """A fur trim round a hem or a cuff (`ring(z, grow)`): a band standing `grow` off it, tufted."""
    def furry(z, g):
        return L.folded(ring(z, g), amp if g > grow * 0.5 else 0.0, tufts, phase=z * 7.0)

    G.band(shape, furry, z0, z1, grow, region, under)


def lapels(shape, prof, half=0.11, top=(0.5, 1.93), bottom=(0.0, 0.42), grow=0.022, depth=0.02, region="trunk"):
    """Two crossed lapel bands down the chest from the neck's sides to the waist's middle (a wrapped robe)."""
    for sx in (1, -1):
        rings = []
        steps = 7
        for k in range(steps + 1):
            t = k / steps
            z = lerp(top[1], bottom[1], t)
            x = lerp(top[0], bottom[0], t) * sx
            y_out = prof.front(z) - grow
            y_in = y_out + depth + grow * 0.8
            rings.append([V((x + half, y_in, z)), V((x - half, y_in, z)), V((x - half, y_out, z)),
                          V((x + half, y_out, z))])
        rings.reverse()
        G.closed_strip(shape, rings, region)


def strip_on(shape, prof, xs_of, zs, grow, depth=0.02, side="front", region="trunk"):
    """A strip on the robe's front (or back) between xs_of(z) = (x0, x1)."""
    rings = []
    for z in zs:
        x0, x1 = xs_of(z)
        if side == "front":
            y_out = prof.front(z) - grow
            y_in = y_out + depth + grow * 0.8
            rings.append([V((x1, y_in, z)), V((x0, y_in, z)), V((x0, y_out, z)), V((x1, y_out, z))])
        else:
            y_out = prof.back(z) + grow
            y_in = y_out - depth - grow * 0.8
            rings.append([V((x1, y_out, z)), V((x0, y_out, z)), V((x0, y_in, z)), V((x1, y_in, z))])
    G.closed_strip(shape, rings, region)


def panel_rows(prof, side, zs, half, gap, n_u=11, bow=0.04):
    """Rows of a hanging panel (a tabard, a stole's end) over the robe's front or back: just outside it at every
    height, `half(z)` wide, its sides bent back round the robe by `bow`."""
    sign = -1 if side == "front" else 1
    rows = []
    above = None
    for z in zs:
        base = prof.front(z) - gap if side == "front" else prof.back(z) + gap
        if above is not None:
            base = min(base, above + 0.01) if side == "front" else max(base, above - 0.01)
        above = base
        row = []
        for i in range(n_u):
            u = -1 + 2 * i / (n_u - 1)
            row.append(V((u * half(z), base - sign * bow * u * u, z)))
        rows.append(row)
    return rows


def tabard(o, base, role, prof, side, z_top, z_hem, half_top, half_hem, folds=(), gap=0.05, hem_role=None,
           hem_band=0.12, attach="LowerTorso", thick=0.03, amp=0.8, edge_role=None):
    """A hanging panel over the robe's front or back from z_top (its hinge) to z_hem, cut at `folds` into segments
    that swing (Data/LayeredKitSway); `hem_role`: a band along its hem; `edge_role`: thin bands down its sides."""
    zs = sorted({z_top, z_hem, *folds, *[z for z in (1.6, 1.2, 0.8, 0.4, 0.0, -0.4, -0.8, -1.2, -1.5)
                                          if z_hem < z < z_top]}, reverse=True)

    def half(z):
        return lerp(half_top, half_hem, (z_top - z) / (z_top - z_hem))

    rows = panel_rows(prof, side, zs, half, gap)
    yh = rows[0][len(rows[0]) // 2].y
    sw = o.sway(base, V((0, yh, z_top)), side, amp, folds, attach)
    segs = [[]]
    for z, r in zip(zs, rows):
        segs[-1].append(r)
        if z in folds:
            segs.append([r])
    shapes = []
    for k, rs in enumerate(segs):
        fold = None if k == 0 else V((0, rs[0][len(rs[0]) // 2].y, rs[0][0].z))
        shapes.append((solid(grid(rs), thick), fold))
    o.panel(base, shapes, role, sw)
    sign = -1 if side == "front" else 1
    for extra_role, kind in ((hem_role, "hem"), (edge_role, "edge")):
        if not extra_role:
            continue
        esegs = []
        for k, rs in enumerate(segs):
            fold = shapes[k][1]
            if kind == "hem":
                if k < len(segs) - 1:
                    esegs.append((None, None))
                    continue
                zb = rs[-1][0].z
                band = [[p + V((0, sign * 0.018, 0)) for p in panel_rows(prof, side, [z], lambda z_: half(z_) * 1.01,
                                                                          gap)[0]]
                        for z in (zb + hem_band, zb)]
                esegs.append((solid(grid(band), thick + 0.02), fold))
            else:
                sh = L.Shape()
                for end in (0, -1):
                    strip = [[r[end] + V((0, sign * 0.016, 0)), r[end + (1 if end == 0 else -1)] + V((0, sign * 0.016, 0))]
                             for r in rs]
                    sh.extend(solid(grid(strip), thick + 0.02))
                esegs.append((sh, fold))
        o.panel(base + kind, esegs, extra_role, o.sway(base + kind, V((0, yh, z_top)), side, amp, folds, attach))
    return sw


def robe_prof(hem=-1.9, width=1.42, depth=0.86, fold_amp=0.045, fold_count=9, keep_front=0.0, chest=(1.08, 0.6)):
    keys = [(hem, (width, depth, 0.36, 0.0)), (-1.2, (lerp(width, 1.24, 0.45), lerp(depth, 0.74, 0.45), 0.3, 0.0)),
            (-0.6, (lerp(width, 1.16, 0.7), lerp(depth, 0.68, 0.7), 0.24, 0.0)), (0.0, (1.14, 0.645, 0.17, 0.0)),
            (0.35, (1.1, 0.615, 0.13, 0.0)), (0.6, (chest[0], chest[1], 0.12, 0.0)), (1.92, (chest[0], chest[1], 0.12, 0.0))]
    zs = [-1.75, -1.55, -1.3, -1.05, -0.8, -0.55, -0.3, -0.1, 0.1, 0.3, 0.5, 0.8, 1.2, 1.6, 1.92]
    return Prof(keys, hem, zs=[z for z in zs if z > hem + 0.05], n=TRUNK_F, fold_amp=fold_amp, fold_count=fold_count,
                fold_top=0.15, keep_front=keep_front)


def stole_ends(o, prof, base="stole", role="ermine", spot_role=None, x=0.4, half=0.14, z_top=2.0, z_bot=0.55):
    """Two fur ends of a stole hanging down the chest from the collar (rigid on the torso), ermine tails on them."""
    sh = L.Shape()
    spots = L.Shape()
    zs = [z_top, 1.7, 1.4, 1.1, 0.8, z_bot]
    for sx in (1, -1):
        rows = []
        for z in zs:
            y = prof.front(z) - 0.05
            rows.append([V((sx * x + u * half, y + 0.02 * u * u, z)) for u in (-1, -0.5, 0, 0.5, 1)])
        sh.extend(solid(grid(rows), 0.07))
        for z in (1.45, 1.05, z_bot + 0.1):
            y = prof.front(z) - 0.05 - 0.075
            spots.box(V((sx * x, y, z)), (0.05, 0.03, 0.12), "trunk")
    o.piece(base, sh, role, "UpperTorso")
    if spot_role:
        o.piece(base + "_spots", spots, spot_role, "UpperTorso")


def robe_winter():
    """Winter robe (sheet: the ladies in blue with white fur): a long robe in soft folds with bell sleeves, a pale
    front panel and sash, gilt piping and snowflake studs; ermine (the outfit's fur colour) round the hem and the
    cuffs, an ermine collar with a stole's ends down the chest and a clasp."""
    o = Outfit("winter", "kit_lc_winter", {
        "cloth2": ("#5F97CE", "Fabric"), "cloth": ("#DCEAF6", "Fabric"), "cloth3": ("#2E5A8A", "Fabric"),
        "gold": ("#C9D6E3", "Metal"), "gem": ("#BFE6FF", "Glass"), "ermine": ("#F4F4F2", "Fabric"),
        "erminedark": ("#C9C6C0", "Fabric"), "dark": ("#2A2C30", "Metal"),
        "lining": ("#345371", "Fabric")})
    hose(o)
    prof = robe_prof(keep_front=0.36)
    sl = G.Sleeve([(0.12, (0.82, 0.26)), (0.45, (0.72, 0.2)), (0.85, (0.64, 0.15)), (1.3, (0.6, 0.12)),
                   (2.0, (0.61, 0.12))], 0.12)
    main = L.Shape()
    shell(main, prof)
    sleeve_on(main, 1, sl)
    sleeve_on(main, -1, sl)
    weights = {"hand": 0.3}
    o.layer("robe", "cloth2", main, skirt=prof.skirt(), weights=weights)

    trim = L.Shape()
    h = prof.hem

    def panel(z):
        return lerp(0.3, 0.16, L.smoothstep(h, 0.3, z)) if z < 0.3 else lerp(0.16, 0.26, L.smoothstep(0.3, 1.8, z))

    front_panel(trim, prof, [h + 0.24, -1.4, -0.9, -0.4, 0.0, 0.3, 0.7, 1.1, 1.5, 1.8, 1.9], panel, 0.022)
    G.band(trim, lambda z, g: prof.ring(z, g), 0.28, 0.46, 0.04)
    o.layer("trim", "cloth", trim, weights=weights)

    fur = L.Shape()
    fur_band(fur, lambda z, g: prof.ring(z, g), h, h + 0.26, 0.05, under=0.12)
    for side in (1, -1):
        reg = arm_region(side)
        fur_band(fur, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff, sl.cuff + 0.2, 0.05, reg, under=0.08)
    o.layer("fur", "ermine", fur, weights=weights)

    gold = L.Shape()
    for sx in (1, -1):
        strip_on(gold, prof, lambda z, sx=sx: (sx * panel(z) - 0.018, sx * panel(z) + 0.018),
                 [h + 0.26, -1.4, -0.9, -0.4, 0.0, 0.28], 0.03)
        strip_on(gold, prof, lambda z, sx=sx: (sx * panel(z) - 0.018, sx * panel(z) + 0.018),
                 [0.46, 0.7, 1.1, 1.5, 1.8, 1.9], 0.03)
    for z in (-1.3, -0.8, -0.3, 0.68, 1.0, 1.32):
        y = prof.front(z) - 0.04
        gold.box(V((0.0, y, z)), (0.1, 0.1, 0.025), "trunk", (V((0.707, 0, 0.707)), V((-0.707, 0, 0.707)),
                                                             V((0, -1, 0))))
        gold.box(V((0.0, y - 0.006, z)), (0.16, 0.025, 0.025), "trunk")
        gold.box(V((0.0, y - 0.006, z)), (0.025, 0.025, 0.16), "trunk")
    G.band(gold, lambda z, g: prof.ring(z, g), 0.455, 0.475, 0.05)
    G.band(gold, lambda z, g: prof.ring(z, g), 0.265, 0.285, 0.05)
    _cx, cy, _hx, hy, _r = prof.ring_at(0.37)
    gold.box(V((0.0, cy - hy - 0.085, 0.37)), (0.22, 0.05, 0.26), "trunk")
    o.layer("gold", "gold", gold, weights=weights)
    o.rigid = lambda objs_: winter_rigid(o, objs_, prof)
    return o


def winter_rigid(o, objs, prof):
    fur_collar(o, rings=[(1.88, 1.12, 0.86, 0.42, 0.0), (2.02, 1.26, 0.94, 0.44, 0.0), (2.16, 1.22, 0.94, 0.46, 0.0),
                         (2.26, 1.04, 0.88, 0.44, 0.0), (2.27, 0.86, 0.8, 0.4, 0.0), (2.17, 0.76, 0.74, 0.36, 0.0),
                         (2.07, 0.74, 0.72, 0.34, 0.0)], amp=0.035, tufts=18)
    stole_ends(o, prof, spot_role="dark")
    o.piece("clasp", disc(V((0, prof.front(1.95) - 0.16, 1.95)), V((0, -1, 0.3)), 0.1, 0.05), "gem", "UpperTorso")


def wizard_hat(o, base="hat", role="cloth2", band_role="cloth3", gem_role="gem", brim=1.2, height=1.35, lean=0.32):
    """A tall pointed hat (it hides the hair): a wide drooping brim, a crown bending back to its tip, a band and a
    star on its front."""
    sh = L.Shape()
    n = (8, 4, 3)
    z0 = 2.98
    # the brim: from the crown's foot out to a soft drooping edge
    rings = collar_rings([(z0 - 0.02, 0.665, 0.665, 0.3, 0.0), (z0 + 0.01, 0.8, 0.8, 0.38, 0.0),
                          (z0 + 0.0, brim * 0.82, brim * 0.82, 0.5, 0.0), (z0 - 0.08, brim, brim, 0.62, 0.0)], n)
    sh.loft(rings, "trunk")
    brim_sh = solid(sh, 0.04)
    crown = L.Shape()
    rs = []
    steps = 9
    for k in range(steps + 1):
        t = k / steps
        z = z0 + height * t
        r = 0.66 * (1 - t) ** 1.15 + 0.02
        y = lean * t ** 2.2
        rs.append(L.rrect(0.0, y, z, r, r, r * 0.55, *n))
    crown.loft(rs, "trunk", cap=True)
    o.piece(base, merge(brim_sh, closed(crown)), role, "Head")
    band = L.Shape()
    band.loft([L.rrect(0.0, 0.0, z, 0.665 - 0.07 * (z - z0) + 0.02, 0.665 - 0.07 * (z - z0) + 0.02, 0.34, *n)
               for z in (z0 + 0.03, z0 + 0.16)], "trunk")
    o.piece(base + "_band", solid(band, 0.03), band_role, "Head")
    o.piece(base + "_star", disc(V((0.0, -0.71, z0 + 0.1)), V((0, -1, 0)), 0.08, 0.04), gem_role, "Head")


def fan_collar(o, base="fancollar", role="cloth3", trim_role="gold", height=0.62, half=0.78):
    """A high standing collar behind the head (a wizard's): a curved fan from the shoulders' back, open at the front."""
    rows = []
    for z in (2.04, 2.2, 2.4, 2.04 + height):
        k = (z - 2.04) / height
        w = half + 0.12 * k
        y0 = 0.5 + 0.18 * k
        rows.append([V((w * math.sin(a), y0 - (w * 0.55) * (1 - math.cos(a)) * -1 * 0 + 0.0 - 0.0, z)) if False else
                     V((w * math.sin(a), y0 + 0.08 * k - w * 0.62 * (1 - math.cos(a)), z))
                     for a in [math.radians(-95 + 190 * i / 12) for i in range(13)]])
    o.piece(base, solid(grid(rows), 0.035), role, "UpperTorso")
    top = rows[-1]
    edge = [[p + V((0, 0, -0.04)) for p in top], [p + V((0, 0.0, 0.01)) for p in top]]
    o.piece(base + "_trim", solid(grid(edge), 0.045), trim_role, "UpperTorso")


def robe_wizard():
    """Wizard's robe (sheet: the mage in red and blue): a long robe with crossed lapels, deep bell sleeves over the
    hands, a sash belt; gilt stars along the hem and cuffs; rigid: a tall pointed hat and a high fan collar."""
    o = Outfit("wizard", "kit_lc_wizard", {
        "cloth2": ("#8E1E2A", "Fabric"), "cloth3": ("#2A3F8E", "Fabric"), "cloth": ("#2A3F8E", "Fabric"),
        "gold": ("#D9B252", "Metal"), "gem": ("#FFE38A", "Glass"), "leather": ("#3A2418", "Leather"),
        "lining": ("#4E1117", "Fabric")})
    hose(o)
    prof = robe_prof(width=1.38, depth=0.84, fold_amp=0.04, fold_count=8)
    sl = G.Sleeve([(-0.06, (0.9, 0.3)), (0.3, (0.8, 0.24)), (0.75, (0.68, 0.16)), (1.25, (0.61, 0.12)),
                   (2.0, (0.61, 0.12))], -0.06)
    main = L.Shape()
    shell(main, prof)
    sleeve_on(main, 1, sl, zs=(0.1, 0.25, 0.4, 0.55, 0.7, 0.85, 1.0, 1.15, 1.32, 1.5, 1.68, 1.94))
    sleeve_on(main, -1, sl, zs=(0.1, 0.25, 0.4, 0.55, 0.7, 0.85, 1.0, 1.15, 1.32, 1.5, 1.68, 1.94))
    weights = {"hand": 0.25}
    o.layer("robe", "cloth2", main, skirt=prof.skirt(), weights=weights)

    trim = L.Shape()
    h = prof.hem
    G.band(trim, lambda z, g: prof.ring(z, g), h, h + 0.3, 0.03, under=0.12)
    for side in (1, -1):
        reg = arm_region(side)
        G.band(trim, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff, sl.cuff + 0.24, 0.03, reg, under=0.08)
    lapels(trim, prof, half=0.14, top=(0.5, 1.95), bottom=(0.02, 0.46))
    o.layer("trim", "cloth3", trim, weights=weights)

    gold = L.Shape()
    G.band(gold, lambda z, g: prof.ring(z, g), h + 0.3, h + 0.33, 0.045)
    G.studs(gold, prof.ring(h + 0.15, 0.035, (16, 8, 3)), 3, (0.1, 0.1, 0.025), diamond=True)
    G.studs(gold, prof.ring(h + 0.15, 0.04, (16, 8, 3)), 3, (0.05, 0.14, 0.02), offset=0)
    for side in (1, -1):
        reg = arm_region(side)
        G.band(gold, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff + 0.24, sl.cuff + 0.27, 0.045, reg)
        G.studs(gold, sl.ring(side, sl.cuff + 0.12, 0.035), 4, (0.08, 0.08, 0.02), reg, offset=2, diamond=True)
    o.layer("gold", "gold", gold, weights=weights)

    belt = L.Shape()
    G.band(belt, lambda z, g: prof.ring(z, g), 0.26, 0.44, 0.05)
    _cx, cy, _hx, hy, _r = prof.ring_at(0.35)
    belt.box(V((0.0, cy - hy - 0.08, 0.35)), (0.24, 0.06, 0.24), "trunk")
    o.layer("belt", "leather", belt, weights=weights)
    o.rigid = lambda objs_: (wizard_hat(o), fan_collar(o))
    return o


def shoulder_plates(o, role="gold", trim_role="cloth", lames=((0.05, -0.2, 0.96, 1.03),)):
    for side in (1, -1):
        dome = Dome(side, cz=1.9, a=0.7, b=0.8, c=0.3)
        pauldron(o, side, base="shoulder", role=role, trim_role=trim_role, dome=dome, lames=lames)


def sun_emblem(o, centre, base="sun", role="gold", rays=8, radius=0.16, attach="UpperTorso"):
    sh = L.Shape()
    sh.extend(disc(centre, V((0, -1, 0)), radius, 0.05))
    for k in range(rays):
        a = 2 * math.pi * k / rays
        p = centre + V((math.cos(a) * radius * 1.55, -0.02, math.sin(a) * radius * 1.55))
        sh.box(p, (0.05, 0.03, 0.12), "trunk", (V((-math.sin(a), 0, math.cos(a))), V((math.cos(a), 0, math.sin(a))),
                                                 V((0, -1, 0))))
    o.piece(base, sh, role, attach)


def robe_priest():
    """Priest's robe (sheet: the clerics in white and gold, white and blue): a long white robe with bell cuffs and a
    belt; rigid: a tabard down the front and the back from the belt (swinging, gilt hem), a chest plate with a sun,
    gilt shoulder plates and a round collar."""
    o = Outfit("priest", "kit_lc_priest", {
        "cloth2": ("#EDEAE2", "Fabric"), "cloth3": ("#C9A44A", "Fabric"), "cloth": ("#D9C9A0", "Fabric"),
        "gold": ("#D6B25A", "Metal"), "gem": ("#FFF1C0", "Glass"), "leather": ("#7A5A3A", "Leather"),
        "lining": ("#82817C", "Fabric")})
    hose(o)
    prof = robe_prof(width=1.36, depth=0.82, fold_amp=0.035, fold_count=9, keep_front=0.5)
    sl = G.Sleeve([(0.16, (0.72, 0.2)), (0.45, (0.64, 0.15)), (0.9, (0.58, 0.12)), (2.0, (0.6, 0.12))], 0.16)
    main = L.Shape()
    shell(main, prof)
    sleeve_on(main, 1, sl)
    sleeve_on(main, -1, sl)
    weights = {"hand": 0.35}
    o.layer("robe", "cloth2", main, skirt=prof.skirt(), weights=weights)
    trim = L.Shape()
    h = prof.hem
    G.band(trim, lambda z, g: prof.ring(z, g), h, h + 0.22, 0.03, under=0.12)
    for side in (1, -1):
        reg = arm_region(side)
        G.band(trim, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff, sl.cuff + 0.18, 0.03, reg, under=0.08)
    G.band(trim, lambda z, g: prof.ring(z, g), 0.3, 0.46, 0.05)
    o.layer("trim", "cloth", trim, weights=weights)
    gold = L.Shape()
    G.band(gold, lambda z, g: prof.ring(z, g), h + 0.22, h + 0.245, 0.045)
    for side in (1, -1):
        reg = arm_region(side)
        G.band(gold, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff + 0.18, sl.cuff + 0.205, 0.045, reg)
    G.studs(gold, prof.ring(0.38, 0.06, (16, 8, 3)), 2, (0.09, 0.1, 0.025), offset=1)
    o.layer("gold", "gold", gold, weights=weights)
    o.rigid = lambda objs_: priest_rigid(o, objs_, prof)
    return o


def priest_rigid(o, objs, prof):
    tabard(o, "tabardf", "cloth3", prof, "front", 0.38, -1.62, 0.42, 0.5, folds=(-0.55,), gap=0.06, hem_role="gold",
           edge_role="gold")
    tabard(o, "tabardb", "cloth3", prof, "back", 0.38, -1.62, 0.44, 0.52, folds=(-0.55,), gap=0.06, hem_role="gold",
           edge_role="gold")
    # the chest part of the tabard (still) with its sun
    rows = panel_rows(prof, "front", [1.86, 1.5, 1.1, 0.7, 0.42], lambda z: lerp(0.36, 0.42, (1.86 - z) / 1.44), 0.045)
    o.piece("chest", solid(grid(rows), 0.03), "cloth3", "UpperTorso")
    sun_emblem(o, V((0.0, prof.front(1.2) - 0.1, 1.2)))
    shoulder_plates(o)
    gorget(o, role="gold", trim_role="cloth", lames=(
        ((2.15, 0.76, 0.74, 0.36, 0.0), (2.12, 0.9, 0.8, 0.38, 0.0), (2.06, 1.04, 0.84, 0.38, 0.0)),))


def hood_down(o, prof, base="hood", role="cloth2", rim_role="lining", top=2.02, tip=1.2, half=0.66, bulge=0.2):
    """A hood lying down on the upper back: a cowl from the neck hanging to a point between the shoulder blades (a
    shallow bag over the garments' back) and the rolled rim of its opening round the back of the neck."""
    zs = [top, 1.9, 1.75, 1.6, 1.45, 1.32, tip]
    rows = []
    for z in zs:
        t = (top - z) / (top - tip)
        w = half * (1 - t ** 1.6) + 0.03
        d = bulge * math.sin(math.pi * min(1.0, 0.25 + t * 0.9)) + 0.02
        yb = prof.back(z) + 0.035
        row = []
        for i in range(11):
            u = -1 + 2 * i / 10
            row.append(V((u * w, yb + d * (1 - u * u) - 0.02 * u * u, z)))
        rows.append(row)
    bag = solid(grid(rows), 0.035)
    path = [V((0.64 * math.sin(a), 0.52 * math.cos(a) + 0.06, 2.1 - 0.07 * math.cos(a)))
            for a in [math.radians(-118 + 236 * i / 18) for i in range(19)]]
    o.piece(base, bag, role, "UpperTorso")
    o.piece(base + "_rim", tapered(path, [0.1] * len(path), seg=8), rim_role, "UpperTorso")


def robe_monk():
    """Monk's robe (sheet: the monk in gold): a long wrapped robe with crossed lapels and wide sleeves, a rope belt
    with hanging ends; rigid: a hood lying down on the back."""
    o = Outfit("monk", "kit_lc_monk", {
        "cloth2": ("#C8962E", "Fabric"), "cloth3": ("#6A4A28", "Fabric"), "cloth": ("#E8C878", "Fabric"),
        "leather": ("#5A3A20", "Leather"), "lining": ("#7A5A1C", "Fabric")})
    hose(o)
    prof = robe_prof(hem=-1.82, width=1.34, depth=0.82, fold_amp=0.05, fold_count=8)
    sl = G.Sleeve([(0.1, (0.86, 0.26)), (0.45, (0.76, 0.2)), (0.9, (0.66, 0.15)), (1.3, (0.61, 0.12)),
                   (2.0, (0.61, 0.12))], 0.1)
    main = L.Shape()
    shell(main, prof)
    sleeve_on(main, 1, sl)
    sleeve_on(main, -1, sl)
    weights = {"hand": 0.3}
    o.layer("robe", "cloth2", main, skirt=prof.skirt(), weights=weights)
    trim = L.Shape()
    h = prof.hem
    lapels(trim, prof, half=0.12, top=(0.46, 1.95), bottom=(-0.05, 0.42))
    # the wrap's edge down the skirt (the overlap), the cuffs
    strip_on(trim, prof, lambda z: (-0.2, -0.08), [h + 0.02, -1.5, -1.0, -0.5, 0.0, 0.3], 0.025)
    for side in (1, -1):
        reg = arm_region(side)
        G.band(trim, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff, sl.cuff + 0.16, 0.03, reg, under=0.08)
    G.band(trim, lambda z, g: prof.ring(z, g), h, h + 0.1, 0.025, under=0.1)
    o.layer("trim", "cloth", trim, weights=weights)
    belt = L.Shape()
    G.band(belt, lambda z, g: L.folded(prof.ring(z, g), 0.012, 30), 0.3, 0.42, 0.05)
    G.band(belt, lambda z, g: L.folded(prof.ring(z, g), 0.012, 30), 0.43, 0.48, 0.05)
    _cx, cy, _hx, hy, _r = prof.ring_at(0.37)
    belt.box(V((0.32, cy - hy - 0.07, 0.38)), (0.2, 0.12, 0.2), "trunk")
    o.layer("belt", "leather", belt, weights=weights)
    o.rigid = lambda objs_: monk_rigid(o, objs_, prof)
    return o


def monk_rigid(o, objs, prof):
    hood_down(o, prof)
    # the rope's two ends hanging from the knot on the left hip (swinging)
    for k, x in enumerate((0.28, 0.4)):
        rows = panel_rows(prof, "front", [0.32, 0.0, -0.4, -0.75 - 0.12 * k], lambda z: 0.04, 0.07, n_u=3, bow=0.0)
        rows = [[p + V((x, 0, 0)) for p in r] for r in rows]
        sw = o.sway(f"rope{k}", V((x, rows[0][1].y, 0.32)), "front", 0.6, (), "LowerTorso")
        o.panel(f"rope{k}", [(solid(grid(rows), 0.05), None)], "leather", sw)


# ---------------------------------------------------------------------------------------------------------------
# hunters' leathers, the shadow's coat, the tailcoat


class Backs:
    """A garment's back as a function of height (for pieces lying on something that is not a profile)."""

    def __init__(self, back):
        self.back = back


def boot(shape, side, top=-0.78, grow=0.07, toe=0.16, cuff=0.08):
    """A tall boot: the foot (inner face at the midline) and its shaft up the shin, a folded cuff at the top."""
    foot(shape, side, grow=grow, toe=toe, top=-1.6, inner=True)
    keys = [(-1.7, (grow, 0.555, 0.13, 0.0)), (-1.2, (grow + 0.01, 0.565, 0.14, 0.01)), (top, (grow, 0.56, 0.13, 0.0))]
    leg_tube(shape, side, leg_keys(keys, side), [-1.7, -1.35, -1.05, top], lining=0.05)
    if cuff:
        ck = [(top - 0.16, (grow + cuff, 0.56 + cuff * 0.6, 0.15, 0.0)), (top + 0.02, (grow + cuff, 0.56 + cuff * 0.6, 0.15,
                                                                                      0.0))]
        leg_tube(shape, side, leg_keys(ck, side), [top - 0.16, top + 0.02], lining=0.04)


def hose(o, role="lining", grow=0.04, feet=True, foot_grow=0.045, toe=0.08):
    """Close leggings under a long robe, gown or coat, soft shoes over the feet (`feet`) and a band round the hips:
    a striding leg passes through a skirt's middle (both legs share it), and there it shows dark cloth, not the bare
    leg. Always the outfit's first layer (its inner cage is the body's)."""
    sh = L.Shape()
    for side in (1, -1):
        leg_tube(sh, side, leg_keys([(-1.68, (grow, 0.5 + grow, 0.11, 0.0)), (0.2, (grow + 0.01, 0.51 + grow, 0.11,
                                                                                     0.0))], side),
                 [-1.68, -1.3, -0.95, -0.6, -0.3, 0.0, 0.2], lining=0.04)
        if feet:
            foot(sh, side, grow=foot_grow, toe=toe, top=-1.6, inner=True)
    G.band(sh, lambda z, g: L.rrect(0.0, 0.0, z, 1.0 + g, 0.5 + g, 0.1 + g, *TRUNK_F), -0.02, 0.22, grow - 0.01)
    o.layer("hose", role, sh, weights={"hand": 0.6})


def bracer(shape, side, z0=0.32, z1=0.95, h0=0.6, h1=0.63):
    arm_tube(shape, side, [(z0, (h0, h0, 0.12, 0.0, 0.0)), (z1, (h1, h1, 0.13, 0.0, 0.0))], [z0, (z0 + z1) / 2, z1],
             lining=0.04)


def baldric(shape, prof_front, prof_back, x0=-0.62, z0=1.9, x1=0.66, z1=0.12, half=0.075, grow=0.03, depth=0.02):
    """A strap across the chest from one shoulder to the other hip, front and back."""
    for side in ("front", "back"):
        rings = []
        for k in range(8):
            t = k / 7
            z = lerp(z1, z0, t)
            x = lerp(x1, x0, t) * (1 if side == "front" else 1)
            if side == "front":
                y_out = prof_front(z) - grow
                y_in = y_out + depth + grow * 0.8
                rings.append([V((x + half, y_in, z)), V((x - half, y_in, z)), V((x - half, y_out, z)),
                              V((x + half, y_out, z))])
            else:
                y_out = prof_back(z) + grow
                y_in = y_out - depth - grow * 0.8
                rings.append([V((x + half, y_out, z)), V((x - half, y_out, z)), V((x - half, y_in, z)),
                              V((x + half, y_in, z))])
        G.closed_strip(shape, rings, "trunk")


def leathers_ranger():
    """Ranger's leathers (sheet: the green rangers): a tunic to mid-thigh over trousers, a leather jerkin laced at
    the front, bracers and tall cuffed boots, a belt with pouches and a baldric; rigid: a short cloak and its hood
    lying down on it."""
    o = Outfit("ranger", "kit_lc_ranger", {
        "cloth2": ("#4E7A3A", "Fabric"), "cloth3": ("#3A4E2A", "Fabric"), "cloth": ("#C8B48A", "Fabric"),
        "leather": ("#7A5434", "Leather"), "darkleather": ("#4A3220", "Leather"), "metal": ("#A8A090", "Metal"),
        "lining": ("#2A4420", "Fabric")})
    trousers = L.Shape()
    for side in (1, -1):
        leg_tube(trousers, side, leg_keys([(-1.66, (0.04, 0.54, 0.12, 0.0)), (-0.8, (0.05, 0.55, 0.12, 0.0)),
                                           (0.05, (0.06, 0.56, 0.12, 0.0))], side),
                 [-1.66, -1.3, -1.0, -0.8, -0.5, -0.2, 0.05], lining=0.04)
    o.layer("trousers", "cloth3", trousers, weights={"hand": 0.6, "leg_hips": (-0.12, 0.2)})

    prof = Prof([(-0.6, (1.17, 0.67, 0.2, 0.0)), (-0.2, (1.13, 0.64, 0.17, 0.0)), (0.1, (1.1, 0.62, 0.14, 0.0)),
                 (0.4, (1.08, 0.6, 0.13, 0.0)), (1.92, (1.08, 0.6, 0.13, 0.0))], -0.6,
                zs=[-0.45, -0.3, -0.15, 0.0, 0.15, 0.3, 0.45, 0.8, 1.2, 1.6, 1.92], n=TRUNK_F, fold_amp=0.025,
                fold_count=7, fold_top=0.0)
    sl = G.Sleeve([(0.3, (0.56, 0.11)), (1.2, (0.575, 0.12)), (2.0, (0.6, 0.12))], 0.3)
    tunic = L.Shape()
    shell(tunic, prof, lining=0.1, lift=0.0)
    sleeve_on(tunic, 1, sl, lining=0.08)
    sleeve_on(tunic, -1, sl, lining=0.08)
    weights = {"hips": (-0.38, 0.1), "hand": 0.6}
    o.layer("tunic", "cloth2", tunic, skirt=prof.skirt(), weights=weights)

    vest = Prof([(z, (v[0] + 0.05, v[1] + 0.05, v[2] + 0.04, v[3])) for z, v in prof.keys], -0.12,
                zs=[z for z in prof.zs if z > -0.12], n=TRUNK_F)
    leather = L.Shape()
    shell(leather, vest, lining=0.08, lift=0.035)
    for side in (1, -1):
        bracer(leather, side, 0.32, 0.98, 0.62, 0.65)
        boot(leather, side)
    o.layer("leather", "leather", leather, weights=weights)

    dark = L.Shape()
    G.band(dark, lambda z, g: vest.ring(z, g), -0.06, 0.1, 0.04)  # the belt, low on the hips
    baldric(dark, lambda z: vest.front(z), lambda z: vest.back(z))
    for k, z in enumerate((0.3, 0.55, 0.8, 1.05, 1.3, 1.55)):  # the jerkin's lacing
        y = vest.front(z) - 0.035
        dark.box(V((0.0, y, z)), (0.26, 0.03, 0.03), "trunk", (V((0.94, 0, 0.34 * (1 if k % 2 else -1))).normalized(),
                                                               V((-0.34 * (1 if k % 2 else -1), 0, 0.94)).normalized(),
                                                               V((0, -1, 0))))
    for x in (0.62, -0.55):  # pouches on the belt
        _cx, cy, _hx, hy, _r = vest.ring_at(0.0)
        dark.box(V((x, cy - hy - 0.11, -0.06)), (0.3, 0.16, 0.3), "trunk")
    for side in (1, -1):
        reg = arm_region(side)
        for z in (0.45, 0.85):
            h = lerp(0.62, 0.65, (z - 0.32) / 0.66)
            G.band(dark, lambda z_, g, s_=side, h_=h: L.rrect(1.5 * s_, 0.0, z_, h_ + g, h_ + g, 0.125 + g, *LIMB_N),
                   z, z + 0.05, 0.012, reg)
    o.layer("belt", "darkleather", dark, weights=weights)

    metal = L.Shape()
    _cx, cy, _hx, hy, _r = vest.ring_at(0.02)
    metal.box(V((0.0, cy - hy - 0.075, 0.02)), (0.2, 0.05, 0.18), "trunk")
    G.studs(metal, vest.ring(1.75, 0.02, (16, 8, 3)), 2, (0.04, 0.04, 0.02), offset=1)
    metal.box(V((-0.5, vest.front(1.62) - 0.07, 1.62)), (0.14, 0.05, 0.14), "trunk")
    o.layer("metal", "metal", metal, weights=weights)
    o.rigid = lambda objs_: ranger_rigid(o, objs_)
    return o


def ranger_rigid(o, objs):
    cape(o, "cloak", "cloth3", objs, folds=(0.6,), hem=-0.35, half_top=0.92, half_hem=1.12, gap=0.07, top=2.05,
         tatter=0.06)
    outline = Outline(objs)
    hood_down(o, Backs(lambda z: outline.back(0.0, z) + 0.07 + 0.045), role="cloth3", rim_role="lining")


def hood_up(o, base="hood", role="cloth2", rim_role="lining", peak=0.36, mask_role=None):
    """A deep hood up over the head (it hides the hair): from the shoulders round the head to a peak falling back,
    the face left open; `mask_role`: a cloth over the mouth and nose."""
    n = (8, 4, 3)
    rings = [(2.06, 0.9, 0.84, 0.42, 0.06), (2.16, 0.8, 0.8, 0.4, 0.05), (2.35, 0.75, 0.77, 0.37, 0.05),
             (2.65, 0.75, 0.78, 0.37, 0.06), (2.95, 0.72, 0.76, 0.37, 0.08), (3.18, 0.62, 0.68, 0.34, 0.12),
             (3.34, 0.44, 0.52, 0.28, 0.18), (3.44, 0.2, 0.26, 0.14, 0.3), (3.47, 0.04, 0.05, 0.03, peak + 0.1)]
    sh = L.Shape()
    sh.loft(collar_rings(rings, n), "trunk", cap=True)

    def keep(c):
        return not (c.y < -0.2 and abs(c.x) < 0.5 and 2.12 < c.z < 3.0)

    hood = solid(cut(sh, keep), 0.05)
    o.piece(base, hood, role, "Head")
    # the rim round the face, on the hood's front edge
    def front_y(z):
        return G.interp([(z_, (cy - hy,)) for z_, _hx, hy, _r, cy in rings], z)[0]

    rim = [V((0.5, front_y(2.13) - 0.01, 2.13)), V((0.5, front_y(2.35) - 0.01, 2.35))]
    rim += [V((0.5 * math.cos(math.radians(a)), front_y(2.56 + 0.44 * math.sin(math.radians(a))) - 0.01,
               2.56 + 0.44 * math.sin(math.radians(a)))) for a in range(0, 181, 15)]
    rim += [V((-0.5, front_y(2.35) - 0.01, 2.35)), V((-0.5, front_y(2.13) - 0.01, 2.13))]
    o.piece(base + "_rim", tapered(rim, [0.045] * len(rim), seg=8), rim_role, "Head")
    if mask_role:
        rows = []
        for z in (2.12, 2.25, 2.38, 2.48):
            rows.append([V((0.66 * u, -0.66 - 0.06 * (1 - u * u), z)) for u in [-1 + 2 * i / 10 for i in range(11)]])
        o.piece(base + "_mask", solid(grid(rows), 0.03), mask_role, "Head")


def coat_shade():
    """Shadow's coat (sheet: the hooded figure in black, the dark assassin): a long fitted coat to the ankles over
    dark leggings and wrapped forearms, crossed chest straps and a sash; rigid: a deep hood up with a mask over the
    mouth and a ragged shoulder cape."""
    o = Outfit("shade", "kit_lc_shade", {
        "cloth2": ("#22222A", "Fabric"), "cloth3": ("#4A3A5A", "Fabric"), "darkleather": ("#1E1812", "Leather"),
        "metal": ("#8A8A94", "Metal"), "lining": ("#121216", "Fabric"), "leather": ("#3A2C20", "Leather")})
    hose(o, feet=False)
    prof = robe_prof(hem=-1.62, width=1.3, depth=0.8, fold_amp=0.04, fold_count=6)
    sl = G.Sleeve([(0.34, (0.56, 0.11)), (1.2, (0.57, 0.12)), (2.0, (0.6, 0.12))], 0.34)
    coat = L.Shape()
    shell(coat, prof, lining=0.12)
    sleeve_on(coat, 1, sl, lining=0.08)
    sleeve_on(coat, -1, sl, lining=0.08)
    weights = {"hand": 0.5}
    o.layer("coat", "cloth2", coat, skirt=prof.skirt(), weights=weights)

    wraps = L.Shape()
    for side in (1, -1):
        reg = arm_region(side)
        for k, z in enumerate((0.3, 0.42, 0.54, 0.66, 0.78, 0.9)):
            G.band(wraps, lambda z_, g, s_=side: L.rrect(1.5 * s_, 0.0, z_, 0.6 + g, 0.6 + g, 0.13 + g, *LIMB_N), z,
                   z + 0.1, 0.02, reg)
    G.band(wraps, lambda z, g: L.folded(prof.ring(z, g), 0.015, 24), 0.24, 0.46, 0.04)  # the sash
    o.layer("wraps", "cloth3", wraps, weights=weights)

    straps = L.Shape()
    baldric(straps, lambda z: prof.front(z), lambda z: prof.back(z), x0=-0.6, z0=1.9, x1=0.6, z1=0.5, half=0.065)
    baldric(straps, lambda z: prof.front(z), lambda z: prof.back(z), x0=0.6, z0=1.9, x1=-0.6, z1=0.5, half=0.065)
    for side in (1, -1):
        foot(straps, side, grow=0.06, toe=0.12, top=-1.6, inner=True)
    o.layer("straps", "darkleather", straps, weights=weights)

    metal = L.Shape()
    metal.box(V((0.0, prof.front(1.18) - 0.06, 1.18)), (0.16, 0.05, 0.16), "trunk",
              (V((0.707, 0, 0.707)), V((-0.707, 0, 0.707)), V((0, -1, 0))))
    G.studs(metal, prof.ring(0.35, 0.05, (16, 8, 3)), 3, (0.04, 0.04, 0.02))
    o.layer("metal", "metal", metal, weights=weights)
    o.rigid = lambda objs_: shade_rigid(o, objs_)
    return o


def shade_rigid(o, objs):
    hood_up(o, role="cloth2", rim_role="lining", mask_role="cloth3")
    cape(o, "mantle", "cloth2", objs, folds=(0.9,), hem=0.25, half_top=0.95, half_hem=1.25, gap=0.07, top=2.05,
         tatter=0.2)


def coat_tails():
    """Tailcoat (sheet: the gentlemen in black suits): a white shirt, a waistcoat, trousers and boots; the coat open
    at the front over them with lapels and gilt buttons, cut at the waist; rigid: its two tails swinging behind and a
    cravat at the neck."""
    o = Outfit("tailcoat", "kit_lc_tailcoat", {
        "cloth2": ("#1E1E24", "Fabric"), "cloth3": ("#7A1E2A", "Fabric"), "cloth": ("#EEEAE2", "Fabric"),
        "lining": ("#101014", "Fabric"), "darkleather": ("#18120E", "Leather"), "gold": ("#D4B25A", "Metal")})
    shirt_p = Prof([(0.1, (1.05, 0.56, 0.11, 0.0)), (1.92, (1.05, 0.56, 0.11, 0.0))], 0.1, zs=[0.3, 0.6, 1.0, 1.4, 1.92],
                   n=TRUNK_F)
    sl_shirt = G.Sleeve([(0.26, (0.545, 0.1)), (2.0, (0.58, 0.11))], 0.26)
    shirt = L.Shape()
    shell(shirt, shirt_p, lining=0.06)
    sleeve_on(shirt, 1, sl_shirt, lining=0.06)
    sleeve_on(shirt, -1, sl_shirt, lining=0.06)
    weights = {"hand": 0.6}
    o.layer("shirt", "cloth", shirt, weights=weights)

    legs = L.Shape()
    for side in (1, -1):
        leg_tube(legs, side, leg_keys([(-1.66, (0.05, 0.545, 0.12, 0.0)), (0.2, (0.07, 0.565, 0.12, 0.0))], side),
                 [-1.66, -1.3, -0.95, -0.6, -0.3, 0.0, 0.2], lining=0.04)
    G.band(legs, lambda z, g: L.rrect(0.0, 0.0, z, 1.02 + g, 0.54 + g, 0.1 + g, *TRUNK_F), 0.02, 0.3, 0.03)
    o.layer("trousers", "lining", legs, weights={"hand": 0.6})

    vest_p = Prof([(0.2, (1.09, 0.6, 0.13, 0.0)), (1.92, (1.09, 0.6, 0.13, 0.0))], 0.2, zs=[0.4, 0.7, 1.0, 1.3, 1.6, 1.92],
                  n=TRUNK_F)
    vest = L.Shape()
    shell(vest, vest_p, lining=0.06, lift=0.035)

    def vee(c):  # the shirt shows in a V at the neck
        return not (c.y < -0.3 and abs(c.x) < lerp(0.04, 0.42, L.smoothstep(1.25, 2.0, c.z)) and c.z > 1.2)

    o.layer("vest", "cloth3", cut(vest, vee), weights=weights)

    coat_p = Prof([(0.3, (1.13, 0.64, 0.15, 0.0)), (0.6, (1.13, 0.64, 0.15, 0.0)), (1.92, (1.13, 0.64, 0.15, 0.0))], 0.3,
                  zs=[0.45, 0.6, 0.9, 1.2, 1.5, 1.75, 1.92], n=TRUNK_F)
    body = L.Shape()
    shell(body, coat_p, lining=0.06, lift=0.07)

    def opening(z):
        return lerp(0.28, 0.5, L.smoothstep(0.9, 1.95, z))

    def front_open(c):
        return not (c.y < -0.3 and abs(c.x) < opening(c.z))

    coat = cut(body, front_open)
    sl = G.Sleeve([(0.38, (0.6, 0.12)), (1.2, (0.61, 0.12)), (2.0, (0.63, 0.13))], 0.38)
    sleeve_on(coat, 1, sl, lining=0.08, lift=0.05)
    sleeve_on(coat, -1, sl, lining=0.08, lift=0.05)
    # lapels: raised bands along the opening, wider at the chest
    for sx in (1, -1):
        strip_on(coat, coat_p, lambda z, sx=sx: tuple(sorted((sx * opening(z), sx * (opening(z) + lerp(0.08, 0.2,
                 L.smoothstep(0.9, 1.7, z)))))), [0.32, 0.6, 0.9, 1.2, 1.5, 1.75, 1.95], 0.02)
    o.layer("coat", "cloth2", coat, weights=weights)

    boots = L.Shape()
    for side in (1, -1):
        boot(boots, side, top=-1.0, grow=0.07, toe=0.14, cuff=0.0)
    o.layer("boots", "darkleather", boots, weights=weights)

    gold = L.Shape()
    for sx in (1, -1):
        for z in (0.5, 0.8, 1.1):
            x = sx * (opening(z) + 0.1)
            y = coat_p.front(z) - 0.04
            gold.box(V((x, y, z)), (0.07, 0.04, 0.07), "trunk")
    for z in (0.45, 0.65, 0.85, 1.05):
        gold.box(V((0.0, vest_p.front(z) - 0.04, z)), (0.05, 0.035, 0.05), "trunk")
    # a watch chain across the waistcoat
    chain = [V((0.35 - 0.7 * t, vest_p.front(0.75) - 0.04, 0.78 - 0.12 * math.sin(math.pi * t))) for t in
             [k / 8 for k in range(9)]]
    gold.extend(tapered(chain, [0.02] * len(chain), seg=6))
    o.layer("gold", "gold", gold, weights=weights)
    o.rigid = lambda objs_: tailcoat_rigid(o, objs_, coat_p)
    return o


def tailcoat_rigid(o, objs, coat_p):
    outline = Outline(objs)
    for sx in (1, -1):
        zs = [0.45, 0.2, -0.1, -0.4, -0.7, -1.0]
        rows = []
        for z in zs:
            yb = max(outline.back(sx * 0.4, z, dx=0.4), coat_p.back(0.4) - 0.04 if z > 0.3 else 0.0) + 0.06
            w0, w1 = 0.04, lerp(0.5, 0.36, (0.45 - z) / 1.45)
            rows.append([V((sx * lerp(w0, w0 + w1, u), yb + 0.02 * u, z - (0.12 * u if z == zs[-1] else 0.0)))
                         for u in [i / 5 for i in range(6)]])
        sw = o.sway(f"tail{'L' if sx > 0 else 'R'}", V((sx * 0.3, rows[0][2].y, 0.45)), "back", 0.8, (-0.3,),
                    "LowerTorso")
        top = [r for r in rows if r[0].z >= -0.3]
        bot = [r for r in rows if r[0].z <= -0.3]
        fold = V((0, bot[0][2].y, -0.3))
        o.panel(f"tail{'L' if sx > 0 else 'R'}", [(solid(grid(top), 0.035), None), (solid(grid(bot), 0.035), fold)],
                "cloth2", sw)
    # the cravat: a knot and two falls at the neck's front
    cr = L.Shape()
    y = coat_p.front(1.9) - 0.03
    cr.box(V((0.0, y - 0.04, 1.9)), (0.18, 0.1, 0.14), "trunk")
    for sx in (1, -1):
        cr.box(V((sx * 0.06, y - 0.03, 1.66)), (0.14, 0.05, 0.36), "trunk", (V((0.97, 0, -0.24 * sx)).normalized(),
                                                                             V((0.24 * sx, 0, 0.97)).normalized(),
                                                                             V((0, -1, 0))))
    o.piece("cravat", cr, "cloth", "UpperTorso")


# ---------------------------------------------------------------------------------------------------------------
# the night lord's coat, the wanderer's robe


def epaulette(o, side, base="epaulette", role="gold", fringe=9):
    """A gilt shoulder board with a fringe of short cords round its outer edge (on the upper arm)."""
    d = Dome(side, cz=1.98, a=0.62, b=0.6, n=3.0, c=0.12, inner=60.0, outer=90.0)
    cols = 28
    phis = [-math.pi + 2 * math.pi * i / cols for i in range(cols)]
    rows = [[d.at(phi, t) for phi in phis] for t in (0.0, 0.4, 0.75, 1.0)]
    board = solid(grid(rows, closed=True), 0.04)
    for k in range(fringe):
        phi = math.radians(-80 + 160 * k / (fringe - 1))
        top = d.ring_at(phi, 1.0, d.cz - 0.01)
        path = [top, top + V((0, 0, -0.12)), top + V((0, 0, -0.24))]
        board.extend(tapered(path, [0.032, 0.03, 0.026], seg=6))
    o.piece(f"{base}{'L' if side > 0 else 'R'}", board, role, "LeftUpperArm" if side > 0 else "RightUpperArm")


def stand_collar(o, base="collar", role="cloth3", trim_role="gold", height=0.5, flare=0.22):
    """A high collar standing round the back and the sides of the neck, flaring out at its top, open at the front."""
    rows = []
    for z, k in ((2.05, 0.0), (2.2, 0.3), (2.38, 0.65), (2.05 + height, 1.0)):
        r = 0.74 + flare * k ** 1.5
        rows.append([V((r * math.sin(a) * 1.0, (r * 0.9) * math.cos(a) + 0.04, z))
                     for a in [math.radians(-125 + 250 * i / 16) for i in range(17)]])
    o.piece(base, solid(grid(rows), 0.04), role, "UpperTorso")
    top = rows[-1]
    edge = [[p + V((0, 0, -0.035)) for p in top], [p + V((0, 0, 0.012)) for p in top]]
    o.piece(base + "_trim", solid(grid(edge), 0.05), trim_role, "UpperTorso")


def coat_nightlord():
    """Night lord (sheet: the lord in black with the high red collar): a long frock coat to the ankles, closed over the
    chest with two rows of gilt buttons and split from the waist, trousers and tall boots under it, a sash, turned-back
    cuffs; rigid: a high flared collar, gilt epaulettes with fringes and a long cape lined in the second colour."""
    o = Outfit("nightlord", "kit_lc_nightlord", {
        "cloth2": ("#1C1A20", "Fabric"), "cloth3": ("#8A1424", "Fabric"), "cloth": ("#D8D4CC", "Fabric"),
        "lining": ("#100E12", "Fabric"), "darkleather": ("#16100C", "Leather"), "gold": ("#D4B25A", "Metal"),
        "gem": ("#E0384A", "Glass")})
    legs = L.Shape()
    for side in (1, -1):
        leg_tube(legs, side, leg_keys([(-1.66, (0.05, 0.545, 0.12, 0.0)), (0.2, (0.07, 0.565, 0.12, 0.0))], side),
                 [-1.66, -1.3, -0.95, -0.6, -0.3, 0.0, 0.2], lining=0.04)
    G.band(legs, lambda z, g: L.rrect(0.0, 0.0, z, 1.02 + g, 0.54 + g, 0.1 + g, *TRUNK_F), 0.02, 0.3, 0.03)
    o.layer("trousers", "lining", legs, weights={"hand": 0.6})

    prof = robe_prof(hem=-1.72, width=1.34, depth=0.82, fold_amp=0.035, fold_count=7, keep_front=0.75)
    body = L.Shape()
    shell(body, prof, lining=0.12)

    def split(z):  # the coat's front split from the waist down, widening to the hem
        return 0.0 if z > 0.3 else lerp(0.05, 0.62, L.smoothstep(0.3, prof.hem, z))

    def keep(c):
        return not (c.y < -0.3 and abs(c.x) < split(c.z) and c.z < 0.3)

    coat = cut(body, keep)
    sl = G.Sleeve([(0.34, (0.6, 0.12)), (1.2, (0.6, 0.12)), (2.0, (0.62, 0.13))], 0.34)
    sleeve_on(coat, 1, sl, lining=0.08)
    sleeve_on(coat, -1, sl, lining=0.08)
    weights = {"hand": 0.5}
    o.layer("coat", "cloth2", coat, skirt=prof.skirt(), weights=weights)

    trim = L.Shape()
    for sx in (1, -1):  # piping down the split's edges
        strip_on(trim, prof, lambda z, sx=sx: tuple(sorted((sx * split(z), sx * (split(z) + 0.06)))),
                 [prof.hem + 0.02, -1.3, -0.9, -0.5, -0.1, 0.25], 0.03)
    for side in (1, -1):
        reg = arm_region(side)
        G.band(trim, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff, sl.cuff + 0.26, 0.045, reg, under=0.08)
    G.band(trim, lambda z, g: prof.ring(z, g), 0.28, 0.44, 0.045)  # the sash
    hem = L.Shape()  # the hem's band, open across the split like the coat (whole, it spans the gap like a wire)
    G.band(hem, lambda z, g: prof.ring(z, g), prof.hem, prof.hem + 0.08, 0.03, under=0.1)
    trim.extend(cut(hem, keep))
    # the skirt's lining in the second colour: a striding leg opens the split onto the coat's inside, whose faces
    # (one-sided) would show nothing; just inside the hem's turned-in edge, cut by the same split
    lin = L.Shape()
    lin.loft([prof.ring(z, -0.045) for z in [0.36] + [z for z in reversed(prof.zs) if prof.hem + 0.06 < z < 0.36]
              + [prof.hem + 0.06]], "trunk")
    trim.extend(cut(lin, keep))
    o.layer("trim", "cloth3", trim, weights=weights)

    boots = L.Shape()
    for side in (1, -1):
        boot(boots, side, top=-0.82, grow=0.07, toe=0.16, cuff=0.07)
    o.layer("boots", "darkleather", boots, weights=weights)

    gold = L.Shape()
    for sx in (1, -1):
        for z in (0.6, 0.85, 1.1, 1.35, 1.6):
            gold.box(V((sx * 0.3, prof.front(z) - 0.04, z)), (0.075, 0.04, 0.075), "trunk")
    _cx, cy, _hx, hy, _r = prof.ring_at(0.36)
    gold.box(V((0.0, cy - hy - 0.09, 0.36)), (0.22, 0.05, 0.22), "trunk", (V((0.707, 0, 0.707)), V((-0.707, 0, 0.707)),
                                                                           V((0, -1, 0))))
    for side in (1, -1):
        reg = arm_region(side)
        G.band(gold, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff + 0.26, sl.cuff + 0.29, 0.06, reg)
    o.layer("gold", "gold", gold, weights=weights)
    o.rigid = lambda objs_: nightlord_rigid(o, objs_)
    return o


def nightlord_rigid(o, objs):
    stand_collar(o)
    for side in (1, -1):
        epaulette(o, side)
    cape(o, "cape", "cloth2", objs, folds=(0.3, -0.9), hem=-1.78, half_top=0.95, half_hem=1.4, gap=0.08, top=2.06,
         lining_role="cloth3")
    o.piece("brooch", disc(V((0, -0.72, 1.98)), V((0, -1, 0.2)), 0.1, 0.05), "gem", "UpperTorso")


def straw_hat(o, base="hat", role="leather", band_role="cloth3", radius=1.38, apex=3.58, rim=2.98):
    """A wide conical straw hat (it hides the hair): woven rings stepping out from the apex to the brim, a band."""
    sh = L.Shape()
    rings = []
    steps = 8
    for k in range(steps + 1):
        t = k / steps
        r = 0.03 + (radius - 0.03) * t
        z = apex - (apex - rim) * (t ** 0.92) + (0.012 if k % 2 else 0.0)
        rings.append(L.rrect(0.0, 0.0, z, r, r, r * 0.98, 8, 4, 3))
    sh.loft(rings, "trunk")
    hat = solid(sh, 0.035)
    band = L.Shape()
    band.loft([L.rrect(0.0, 0.0, z, 0.7 - (z - 3.18) * 1.2, 0.7 - (z - 3.18) * 1.2, 0.68 - (z - 3.18) * 1.2, 8, 4, 3)
               for z in (3.17, 3.27)], "trunk")
    o.piece(base, hat, role, "Head")
    o.piece(base + "_band", solid(band, 0.03), band_role, "Head")


def robe_wanderer():
    """Wanderer (sheet: the traveller in rust with the straw hat): a wrapped robe to the ankles with broad lapels and
    wide hanging sleeves, a broad sash tied at the back, sandals; rigid: a wide conical straw hat and the sash's bow."""
    o = Outfit("wanderer", "kit_lc_wanderer", {
        "cloth2": ("#A8482A", "Fabric"), "cloth3": ("#1E1C20", "Fabric"), "cloth": ("#E8DCC0", "Fabric"),
        "leather": ("#C8A060", "Leather"), "darkleather": ("#5A4026", "Leather"),
        "lining": ("#5C2817", "Fabric")})
    hose(o, foot_grow=0.022, toe=0.06)
    prof = robe_prof(hem=-1.78, width=1.3, depth=0.8, fold_amp=0.03, fold_count=6)
    sl = Sleeve2([(-0.15, (0.66, 0.9, 0.14, 0.0)), (0.3, (0.64, 0.88, 0.14, 0.0)), (0.9, (0.62, 0.8, 0.13, 0.0)),
                  (1.4, (0.6, 0.66, 0.12, 0.0)), (2.0, (0.6, 0.62, 0.12, 0.0))], -0.15)
    main = L.Shape()
    shell(main, prof)
    sleeve2_on(main, 1, sl, zs=(0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.62, 1.86, 1.95))
    sleeve2_on(main, -1, sl, zs=(0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.62, 1.86, 1.95))
    weights = {"hand": 0.2}
    o.layer("robe", "cloth2", main, skirt=prof.skirt(), weights=weights)

    trim = L.Shape()
    h = prof.hem
    lapels(trim, prof, half=0.16, top=(0.44, 1.95), bottom=(-0.08, 0.6))
    strip_on(trim, prof, lambda z: (-0.24, -0.1), [h + 0.02, -1.4, -0.9, -0.4, 0.0, 0.26], 0.025)
    G.band(trim, lambda z, g: prof.ring(z, g), h, h + 0.12, 0.025, under=0.1)
    for side in (1, -1):
        reg = arm_region(side)
        G.band(trim, lambda z, g, s_=side: sl.ring(s_, z, g), sl.cuff, sl.cuff + 0.1, 0.025, reg, under=0.08)
    o.layer("trim", "cloth", trim, weights=weights)

    sash = L.Shape()
    G.band(sash, lambda z, g: prof.ring(z, g), 0.24, 0.66, 0.05)
    G.band(sash, lambda z, g: prof.ring(z, g), 0.4, 0.48, 0.075)
    o.layer("sash", "cloth3", sash, weights=weights)

    feet = L.Shape()
    for side in (1, -1):
        foot(feet, side, grow=0.04, toe=0.1, top=-1.86, sole=0.06, inner=True)
    o.layer("sandals", "darkleather", feet, weights=weights)
    o.rigid = lambda objs_: wanderer_rigid(o, objs_, prof)
    return o


def wanderer_rigid(o, objs, prof):
    straw_hat(o)
    # the sash's bow at the back: two loops and two hanging ends
    bow = L.Shape()
    yb = prof.back(0.45) + 0.06
    for sx in (1, -1):
        loop = [V((sx * (0.06 + 0.3 * math.sin(math.radians(a))), yb + 0.04 + 0.08 * math.sin(math.radians(a)),
                   0.45 + 0.16 * math.cos(math.radians(a)))) for a in range(0, 361, 30)]
        bow.extend(tapered(loop, [0.06] * len(loop), seg=6))
    bow.box(V((0.0, yb + 0.03, 0.45)), (0.16, 0.12, 0.2), "trunk")
    o.piece("bow", bow, "cloth3", "LowerTorso")
    for k, sx in enumerate((1, -1)):
        rows = [[V((sx * 0.08 + u * 0.1, yb + 0.02, z)) for u in (-1, 0, 1)] for z in (0.4, 0.1, -0.25 - 0.08 * k)]
        sw = o.sway(f"sashend{k}", V((sx * 0.08, yb + 0.02, 0.4)), "back", 0.7, (), "LowerTorso")
        o.panel(f"sashend{k}", [(solid(grid(rows), 0.03), None)], "cloth3", sw)


# armour_dread and robe_monk: their outfits left the game on 2026-12-26 (Logic/RetiredOutfits), never built again
LOOKS = {"rose": gown_rose, "plate": armour_plate, "winter": robe_winter,
         "wizard": robe_wizard, "priest": robe_priest, "ranger": leathers_ranger,
         "shade": coat_shade, "tailcoat": coat_tails, "nightlord": coat_nightlord, "wanderer": robe_wanderer}
