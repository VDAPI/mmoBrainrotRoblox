"""Derived layers on top of plan.py: gardens (fill empty blocks), ramp lanterns, outside scenery."""
import math
import random

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

import plan as P
from free import free_space

rng = random.Random(77)

# ---------------------------------------------------------------- gardens
NEAR = [  # (x, z, radius, kind) - first match wins
    (424, 104, 70, "paddock"),         # stable and wagon station
    (432, 10, 40, "trainingYard"),     # guardhouse
    (-252, 236, 70, "herbs"),          # house of the alchemists
    (-120, 116, 55, "herbs"),          # infirmary
    (-140, -168, 50, "herbs"),         # dawn garden
    (-340, -200, 90, "formal"),        # castle
    (-220, -396, 70, "yard"),          # forge
    (4, 300, 45, "yard"),              # mill
    (200, 330, 50, "yard"),            # granary
    (300, 100, 45, "yard"),            # inn
]
MIX = {
    "patrician": [("formal", 4), ("orchard", 2), ("herbs", 2), ("vineyard", 1)],
    "craft": [("yard", 5), ("vegetables", 3), ("orchard", 2)],
    "burgher": [("backGarden", 5), ("yard", 2), ("orchard", 3)],
    # R06: the outskirts inside the walls are orchards, fields and pasture (sparse building, docs/DECYZJE.md)
    # (meadows mostly: the client's detail budget, tests/towngen; orchards and fields in clumps)
    "cottage": [("meadow", 7), ("orchard", 2), ("vegetables", 1), ("pasture", 1)],
}


def pick(mix, r):
    tot = sum(w for _, w in mix)
    v = r.random() * tot
    for k, w in mix:
        v -= w
        if v <= 0:
            return k
    return mix[-1][0]


def _fit(kind, poly):
    """R06: the 34-stud garden cells of the outskirts are mostly full; herbs and pasture outgrow the garden's detail
    budget there (tests/towngen 120): an orchard / a meadow instead. A big vineyard outgrows the fine budget."""
    if poly.area > 440 and kind == "herbs":
        return "orchard"
    if poly.area > 500 and kind == "pasture":
        return "meadow"
    if poly.area > 750 and kind == "orchard":
        return "meadow"
    if poly.area > 450 and kind == "vineyard":
        return "orchard"
    return kind


def kind_for(poly, r):
    return _fit(_kind_for(poly, r), poly)


def _kind_for(poly, r):
    c = poly.representative_point()
    xs = [c.x] + [x for x, _ in list(poly.exterior.coords)[:12]]
    zs = [c.y] + [z for _, z in list(poly.exterior.coords)[:12]]
    hs = [P.height_at(x, z) for x, z in zip(xs, zs)]
    if max(hs) - min(hs) > 4.5:
        return "meadow"
    for x, z, rad, k in NEAR:
        if math.hypot(c.x - x, c.y - z) < rad:
            return k
    d = P.district_of(c.x, c.y)
    return pick(MIX[d["style"]], r)


def gardens(cell=34, min_area=160):
    # R14 (2026-12-22): laid as before the `late` models (the shared seed RNG keeps every other garden), then the
    # gardens in their way are dropped (their ids stay unused)
    fs = free_space(late=False)
    out = []
    span = range(-int(P.HALF), int(P.HALF), cell)
    for gx in span:
        for gz in span:
            cellp = box(gx, gz, gx + cell, gz + cell)
            g = fs.intersection(cellp)
            if g.is_empty:
                continue
            geoms = list(g.geoms) if hasattr(g, "geoms") else [g]
            for piece in geoms:
                if piece.geom_type != "Polygon" or piece.area < min_area:
                    continue
                piece = piece.simplify(1.5, preserve_topology=True).buffer(-0.75, join_style=2)
                if piece.is_empty or piece.geom_type != "Polygon" or piece.area < min_area:
                    continue
                pts = [(round(x, 1), round(z, 1)) for x, z in list(piece.exterior.coords)[:-1]]
                if len(pts) > 14:
                    piece = piece.simplify(3, preserve_topology=True)
                    pts = [(round(x, 1), round(z, 1)) for x, z in list(piece.exterior.coords)[:-1]]
                out.append(dict(poly=pts, area=round(piece.area), seed=rng.randint(1, 99999), _p=piece))
    for i, gd in enumerate(out):
        gd["id"] = f"g{i + 1:03d}"
        gd["kind"] = kind_for(gd["_p"], random.Random(gd["seed"]))
    ty = sorted([g for g in out if g["kind"] == "trainingYard"], key=lambda g: g["_p"].centroid.distance(Point(432, 10)))
    for g in ty[2:]:
        g["kind"] = "orchard"
    return [g for g in out if not g["_p"].intersects(P._LATE_ZONE)]


GARDENS = gardens()


# ---------------------------------------------------------------- ramp lanterns
# W28: the street lamps come from src/shared/Logic/TownLamps.luau (lune run tools/town_lamps.luau writes them into
# city.luau after an export); the plan keeps only the lights at the ramp ends. miasto R19: each is the fire basket of one
# of the ramp's own posts (Logic/TownGen/Structures RAMPS, rampFlames): (ramp, up the run, past the edge, side).
RAMP_FLAMES = [("krolewska", 2, 0.9, 1), ("krolewska", 64, 0.9, -1), ("zachodnia", 2, 0.9, 1),
               ("zachodnia", 48, 0.9, -1), ("lecznicza", 0.1, 0.95, 1), ("lecznicza", 28.3, 0.95, -1)]


def lamps():
    res = []
    ramps = {r["id"]: r for r in P.RAMPS}
    for rid, t, off, side in RAMP_FLAMES:
        r = ramps[rid]
        (ax, az, _), (bx, bz, _) = r["pts"]
        L = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / L, (bz - az) / L
        d = (r["w"] / 2 + off) * side
        res.append(dict(x=round(ax + ux * t - uz * d, 1), z=round(az + uz * t + ux * d, 1), kind="rampLantern",
                        ramp=rid))
    for i, l in enumerate(res):
        l["id"] = f"l{i + 1:03d}"
    return res


LAMPS = lamps()

# ---------------------------------------------------------------- outside the walls (scenery, not walkable)
ROADS_OUT = []
for g in P.GATES:
    ox, oz = g["out"]
    sx, sz = g["x"] + ox * 6, g["z"] + oz * 6
    ex, ez = g["x"] + ox * 110, g["z"] + oz * 110
    mx, mz = (sx + ex) / 2 + oz * 14, (sz + ez) / 2 - ox * 14
    ROADS_OUT.append(dict(gate=g["id"], pts=[(round(sx), round(sz)), (round(mx), round(mz)), (round(ex), round(ez))],
                          w=12 if g["portal"] else 6,
                          bridge=dict(x=round(g["x"] + ox * P.MOAT["center"], 1),
                                      z=round(g["z"] + oz * P.MOAT["center"], 1), rot=g["rot"],
                                      len=P.MOAT["half"] * 2 + 8, w=14 if g["portal"] else 8)))
road_zone = unary_union([LineString(r["pts"]).buffer(r["w"] / 2 + 6) for r in ROADS_OUT])
# 2026-12-23 (miasto R21, mosty-zwodzone v3): the road runs on along its drawbridge's axis to ROAD_AXIS studs past its middle
# before it turns off (after road_zone, so the fields' RNG keeps the outside as it was; Data/WorldWays has the same points)
# (the east road turns off at 16, the foot of the ramp: the hay strip and the watch's cart stand close to it)
ROAD_AXIS = 20
for r in ROADS_OUT:
    b, a = r["bridge"], math.radians(r["bridge"]["rot"])
    axis = 16 if r["gate"] == "east" else ROAD_AXIS
    r["pts"].insert(1, (round(b["x"] - math.sin(a) * axis, 1), round(b["z"] - math.cos(a) * axis, 1)))
# R06: the map is 1200 wide; the forest band starts further out (its trees per stud stay those of the 800 map)
FOREST_START = 560
outer_zone = box(-FOREST_START, -FOREST_START, FOREST_START, FOREST_START).difference(
    P.WALL_POLY.buffer(P.MOAT["center"] + P.MOAT["half"] + 6))
outer_zone = outer_zone.difference(P.WATER_POLY.buffer(P.WATER["bank"] + 6)).difference(road_zone)

WINDMILL = dict(x=420, z=-330, rot=225)
FARMS = [dict(x=520, z=250, rot=200), dict(x=-535, z=-250, rot=40), dict(x=300, z=500, rot=180),
         dict(x=-430, z=420, rot=135)]
WATCHTOWER_RUIN = dict(x=-330, z=-470)


def fields():
    """Fields in a ring round the walls (R06: 25..120 studs out, every other cell left as pasture, not on the
    northern ridge): the outside's shell parts stay near the 800 map's."""
    out = []
    fr = random.Random(5)
    crops = ["wheat", "barley", "ploughed", "fallow", "cabbage", "flax"]
    cell = 48
    ring = P.WALL_POLY.buffer(120).difference(P.WALL_POLY.buffer(P.MOAT["center"] + P.MOAT["half"] + 6))
    keep = outer_zone.intersection(ring)
    for spec in [WINDMILL] + FARMS:
        keep = keep.difference(Point(spec["x"], spec["z"]).buffer(22))
    for gx in range(-int(P.HALF), int(P.HALF), cell):
        for gz in range(-int(P.HALF), int(P.HALF), cell):
            off = (gz // cell) % 2 * cell / 2
            cellp = box(gx + off, gz, gx + off + cell, gz + cell)
            g = keep.intersection(cellp)
            for piece in (list(g.geoms) if hasattr(g, "geoms") else [g]):
                if piece.is_empty or piece.geom_type != "Polygon" or piece.area < 600:
                    continue
                c = piece.representative_point()
                if P.height_at(c.x, c.y) > 14 or fr.random() < 0.5:
                    continue
                piece = piece.buffer(-1.5, join_style=2).simplify(2)
                if piece.is_empty or piece.geom_type != "Polygon":
                    continue
                out.append(dict(poly=[(round(x), round(z)) for x, z in list(piece.exterior.coords)[:-1]],
                                crop=fr.choice(crops), rows=fr.choice([0, 90]) + fr.randint(-12, 12),
                                seed=fr.randint(1, 99999)))
    for i, f in enumerate(out):
        f["id"] = f"f{i + 1:03d}"
    return out


FIELDS = fields()

if __name__ == "__main__":
    from collections import Counter
    print("gardens", len(GARDENS), Counter(g["kind"] for g in GARDENS), "area", sum(g["area"] for g in GARDENS))
    print("lamps", len(LAMPS))
    print("fields", len(FIELDS), Counter(f["crop"] for f in FIELDS))
    print("roads out", [(r["gate"], r["pts"]) for r in ROADS_OUT])


# ---------------------------------------------------------------- fillers (miasto R10, 2026-12-18)
# The little scenes of art/zespol/miasto/zapelniacze v3 (Data/Kit "prop:fill<Kind>", Logic/TownGen/Fillers), owner:
# "Tylko żeby były w sensownych miejscach". Each stands inside a garden (never on a street, a square's paving, a
# bridge, the water, a model's core, by an NPC, a lamp or a well), its 12 x 12 patch FILL_R round its middle on ground
# that varies at most FILL_SLOPE under it (Logic/LotPads levels what is left), and only where it means something:
#   garden (vegetable patch, scarecrow) and henhouse: beside a cottage of the outskirts,
#   woodpile and workshop (open-air carpentry): beside a craftsman's house,
#   washing (lines): in a back yard behind a house with another house near,
#   well: in a yard among houses, far from the city's wells,
#   hayCart: near the stable or a gate, dovecote: in the outskirts' meadows and orchards near a cottage.
# Deterministic (the plan's seed); the gardens they stand in keep their own planting off them (`clear`).
FILL_R = 6.5
FILL_SLOPE = 1.2
FILL_REACH = 6 * math.sqrt(2)  # the patch's corners (KitSeat.FILL 6), whatever its turn: the middle keeps this off
FILL_GAP = 22  # between any two fillers' middles
FILL_SAME = 70  # between two of a kind
FILL_KINDS = [  # (kind, the most, the garden kinds it may stand in)
    ("hayCart", 3, ("paddock", "yard", "meadow", "pasture")),
    ("well", 3, ("yard", "backGarden", "meadow")),
    ("workshop", 4, ("yard", "meadow", "backGarden", "orchard")),
    ("woodpile", 5, ("yard", "meadow", "backGarden", "orchard")),
    ("washing", 6, ("backGarden", "yard", "meadow", "orchard")),
    ("garden", 6, ("meadow", "pasture", "orchard", "backGarden")),
    ("henhouse", 5, ("meadow", "pasture", "orchard", "yard")),
    ("dovecote", 4, ("meadow", "pasture", "orchard")),
]
FILL_CLEAR = 9  # a garden's own trees, bushes and benches keep this far from a filler's middle


def _lot_foot(l):
    """The most a lot's house model covers (Logic/LotPads.footprint)."""
    det = l["style"] in ("craft", "cottage")
    w = l["w"] - (0.6 if det else 0.3)
    return P.rect_poly(l["x"], l["z"], w, max(w, l["d"] - 0.6), l["rot"])


def _city_points(pattern):
    import os
    import re
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "src", "shared", "Data", "Town",
                        pattern)
    text = open(path, encoding="utf-8").read()
    return text, re


def _avoid():
    """Where a filler's middle may not stand besides the gardens' edges (the patch's corners reach FILL_REACH): the
    houses' models, the plan's lamps and the hand-placed NPC spots (Data/Town/npcExtra), the wells, the models, the
    gates, the streets, the paving and the water."""
    occ = [_lot_foot(l).buffer(FILL_REACH + 0.5) for l in P.LOTS_LAID]
    text, re = _city_points("city.luau")
    for m in re.finditer(r'kind = "(post|rampLantern)", x = ([-\d.]+), z = ([-\d.]+)', text):
        occ.append(Point(float(m.group(2)), float(m.group(3))).buffer(FILL_REACH + 1.5))
    text, re = _city_points("npcExtra.luau")
    for m in re.finditer(r"x = ([-\d.]+), z = ([-\d.]+)", text):
        occ.append(Point(float(m.group(1)), float(m.group(2))).buffer(FILL_REACH + 3.5))
    for wx, wz in P.WELLS:
        occ.append(Point(wx, wz).buffer(14))
    for m in P.MODELS:
        if m.get("post"):
            continue  # R15: laid after the fillers (FILLERS drops the ones in its way)
        occ.append(m["core_poly"].buffer(FILL_REACH + 0.5))
        occ.append(m["box_poly"].buffer(2))
        occ.append(m["grid_poly"].buffer(m["blend"] + 2))  # the model's own ground (not in height_at)
    for g in P.GATES:
        occ.append(Point(g["x"], g["z"]).buffer(30))
    for st in P.STREETS:
        occ.append(P.street_poly(st, FILL_REACH + 0.5))
    for v in P.PAVING:
        if "pts" in v:
            occ.append(LineString(v["pts"]).buffer(v["w"] / 2 + FILL_REACH + 0.5))
    occ.append(P.WATER_POLY.buffer(P.WATER["bank"] + FILL_REACH))
    return unary_union(occ)


def _flat(x, z):
    hs = [P.height_at(x, z)]
    for k in range(8):
        a = k * math.pi / 4
        for r in (FILL_R / 2, FILL_R):
            hs.append(P.height_at(x + math.cos(a) * r, z + math.sin(a) * r))
    return max(hs) - min(hs) <= FILL_SLOPE


def _streets_line():
    return unary_union([LineString(st["pts"]).buffer(st["w"] / 2) for st in P.STREETS] +
                       [Polygon(sq["poly"]) for sq in P.SQUARES])


def fillers():
    fr = random.Random(1018)
    avoid = _avoid()
    ways = _streets_line()
    stable = P.MODEL["stajnia"]
    gates = [Point(*g["arrive"]) for g in P.GATES]
    lots = [(l, _lot_foot(l)) for l in P.LOTS_LAID]
    cands = []
    for gd in GARDENS:
        inner = gd["_p"].buffer(-FILL_R)
        if inner.is_empty:
            continue
        inner = inner.difference(avoid)
        if inner.is_empty:
            continue
        x0, z0, x1, z1 = inner.bounds
        x = math.floor(x0 / 3) * 3
        while x <= x1:
            z = math.floor(z0 / 3) * 3
            while z <= z1:
                pt = Point(x, z)
                if inner.contains(pt) and P.WALL_POLY.buffer(-20).contains(pt) and _flat(x, z):
                    near = sorted((foot.distance(pt), l) for l, foot in lots if foot.distance(pt) < 40)
                    cands.append(dict(x=x, z=z, garden=gd, pt=pt, near=near,
                                      district=P.district_of(x, z)["style"]))
                z += 3
            x += 3
    chosen = []

    def dist_kind(c, style, most):
        for d, l in c["near"]:
            if l["style"] == style and d <= most:
                return d
        return None

    def behind(c):
        """A back yard: behind the nearest house (on its back side) with another house within 24 studs."""
        if len(c["near"]) < 2 or c["near"][1][0] > 24:
            return None
        d, l = c["near"][0]
        r = math.radians(l["rot"])
        fx, fz = -math.sin(r), -math.cos(r)
        if (c["x"] - l["x"]) * fx + (c["z"] - l["z"]) * fz > -l["d"] / 2:
            return None
        return d

    def town(c):
        """Among the town's houses (a burgher's or a patrician's within 30 studs): no farmyard scenes there."""
        return any(d < 30 and l["style"] in ("burgher", "patrician") for d, l in c["near"])

    def score(kind, c):
        if kind in ("garden", "henhouse", "dovecote") and town(c):
            return None
        if kind == "garden" or kind == "henhouse":
            d = dist_kind(c, "cottage", 18 if kind == "garden" else 24)
            return d
        if kind in ("woodpile", "workshop"):
            return dist_kind(c, "craft", 14)
        if kind == "washing":
            d = behind(c)
            return None if d is None or d > 14 else d
        if kind == "well":
            if not c["near"] or c["near"][0][0] > 16 or len(c["near"]) < 2:
                return None
            if min(math.hypot(c["x"] - wx, c["z"] - wz) for wx, wz in P.WELLS) < 45:
                return None
            return c["near"][0][0]
        if kind == "hayCart":
            d = min([math.hypot(c["x"] - stable["x"], c["z"] - stable["z"])] + [g.distance(c["pt"]) for g in gates])
            return d if d <= 70 else None
        if kind == "dovecote":
            if c["district"] != "cottage":
                return None
            return dist_kind(c, "cottage", 40)
        return None

    for kind, most, gardens in FILL_KINDS:
        ranked = []
        for c in cands:
            if c["garden"]["kind"] not in gardens:
                continue
            s = score(kind, c)
            if s is not None:
                ranked.append((s + fr.random() * 4, c))
        ranked.sort(key=lambda t: t[0])
        n = 0
        for _, c in ranked:
            if n >= most:
                break
            ok = all(math.hypot(c["x"] - f["x"], c["z"] - f["z"]) >= (FILL_SAME if f["kind"] == kind else FILL_GAP)
                     for f in chosen)
            if not ok:
                continue
            # the front (local -Z) to the nearest street or square, the way players see it
            p1, p2 = nearest_points(c["pt"], ways)
            dx, dz = p2.x - c["x"], p2.y - c["z"]
            rot = round(P.rot_for_front(dx, dz) / 5) * 5 % 360 if math.hypot(dx, dz) > 0.1 else 0
            chosen.append(dict(kind=kind, x=float(c["x"]), z=float(c["z"]), rot=rot, garden=c["garden"]["id"]))
            n += 1
    chosen.sort(key=lambda f: (f["x"], f["z"]))
    for i, f in enumerate(chosen):
        f["id"] = f"fill{i + 1:02d}"
    for gd in GARDENS:
        cl = [[f["x"], f["z"], FILL_CLEAR] for f in chosen if f["garden"] == gd["id"]]
        gd["clear"] = cl or None
    return chosen


from shapely.ops import nearest_points  # noqa: E402

FILLERS = fillers()


# ---------------------------------------------------------------- the stairs up the town wall (miasto R11, 2026-12-22)
# art/zespol/miasto/baszta-schody v4 (owner 100/100; Data/Kit "wall:stairs" / "wall:guard", Logic/TownGen/Structures
# wallStairs): a few switchback stairs with their turret up to the wall's walk and a few timber guard posts, all
# against the wall's inner face (the model's wall face, Blender +Y, on it; the front to the city). A site stands on a
# straight run of the wall away from its towers, gates and the river, on ground within WALL_LEVEL under the wall's
# highest ground there (the wall's walk is 16.6 over that, the stairs' top landing 16.5 over their foot), off the
# houses, streets, squares, models, water, fillers and quays. Each stairs gets a guard post on its turret's side where
# that fits; the sites keep WALL_APART along the wall from each other.
WALL_FACE = 3.0  # the wall's inner face off its centre line (Structures.WALL_THICK / 2)
WALL_SITES = dict(stairs=dict(half=15.6, depth=16.4, front=4.0), guard=dict(half=7.5, depth=11.2, front=2.0))
WALL_LEVEL = 1.0
WALL_APART = 110
WALL_STAIRS_MOST = 5
WALL_GUARDS_MOST = 4


def _wall_runs():
    """The wall's straight runs as Structures.walls draws them: (a, b, u, n_in, towers at a / b) with local -Z out."""
    n = len(P.WALL)
    tower = []
    for i, c in enumerate(P.WALL):
        tower.append(all(math.hypot(g["x"] - c[0], g["z"] - c[1]) >= 30 for g in P.GATES))
    runs = []
    for i in range(n):
        a, b = P.WALL[i], P.WALL[(i + 1) % n]
        ta, tb = tower[i], tower[(i + 1) % n]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ux, uz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
        mx, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
        if P.WALL_POLY.contains(Point(mx + uz * 8, mz - ux * 8)):
            a, b, ta, tb = b, a, tb, ta
            ux, uz = -ux, -uz
        runs.append(dict(a=a, b=b, L=L, u=(ux, uz), n=(-uz, ux), rot=round(math.degrees(math.atan2(-uz, ux)), 3)))
    return runs


def _wall_rect(run, t, kind):
    """The site's footprint (with its front's clearance) at `t` along the run."""
    s = WALL_SITES[kind]
    (ax, az), (ux, uz), (nx, nz) = run["a"], run["u"], run["n"]
    cx, cz = ax + ux * t, az + uz * t
    pts = []
    for along, inn in ((-s["half"], WALL_FACE), (s["half"], WALL_FACE), (s["half"], WALL_FACE + s["depth"] + s["front"]),
                       (-s["half"], WALL_FACE + s["depth"] + s["front"])):
        pts.append((cx + ux * along + nx * inn, cz + uz * along + nz * inn))
    return Polygon(pts), cx, cz


def _wall_ok(run, t, kind, avoid):
    s = WALL_SITES[kind]
    (ax, az), (ux, uz), (nx, nz) = run["a"], run["u"], run["n"]
    if t - s["half"] < 24 or t + s["half"] > run["L"] - 24:  # the corner towers (radius 7.5) and the turns
        return None
    rect, cx, cz = _wall_rect(run, t, kind)
    if rect.intersects(avoid):
        return None
    # the wall's highest ground over the run round the site, and the ground under the footprint
    wall_h = max(P.height_at(ax + ux * k, az + uz * k) for k in range(int(t - 26), int(t + 27), 2))
    wall_lo = min(P.height_at(ax + ux * k, az + uz * k) for k in range(int(t - 26), int(t + 27), 2))
    if wall_h - wall_lo > WALL_LEVEL:
        return None
    hs = []
    for along in range(int(-s["half"]), int(s["half"]) + 1, 2):
        for inn in range(int(WALL_FACE), int(WALL_FACE + s["depth"]) + 1, 2):
            hs.append(P.height_at(cx + ux * along + nx * inn, cz + uz * along + nz * inn))
    if max(hs) > wall_h + 0.2 or min(hs) < wall_h - WALL_LEVEL:
        return None
    return wall_h - min(hs)


def wall_sites():
    from free import occupied
    avoid = occupied()
    for g in P.GATES:
        avoid = avoid.union(Point(g["x"], g["z"]).buffer(48))
    for f in FILLERS:
        avoid = avoid.union(Point(f["x"], f["z"]).buffer(9))
    for q in P.QUAYS:
        avoid = avoid.union(Point(q["x"], q["z"]).buffer(q["half"] + 10))
    avoid = avoid.union(P.WATER_POLY.buffer(12))
    runs = _wall_runs()
    cands = []
    for ri, run in enumerate(runs):
        t = 0.0
        while t <= run["L"]:
            sc = _wall_ok(run, t, "stairs", avoid)
            if sc is not None:
                cands.append((sc, ri, t))
            t += 2.0
    cands.sort()
    chosen = []

    def pos(ri, t):
        run = runs[ri]
        return run["a"][0] + run["u"][0] * t, run["a"][1] + run["u"][1] * t

    for sc, ri, t in cands:
        if len([c for c in chosen if c["kind"] == "stairs"]) >= WALL_STAIRS_MOST:
            break
        x, z = pos(ri, t)
        if any(math.hypot(x - c["x"], z - c["z"]) < WALL_APART for c in chosen):
            continue
        chosen.append(dict(kind="stairs", x=x, z=z, run=ri, t=t))
        # its guard post on the turret's side (+X), 3 studs past the turret's end wall
        tg = t + WALL_SITES["stairs"]["half"] + 3 + WALL_SITES["guard"]["half"]
        if _wall_ok(runs[ri], tg, "guard", avoid) is not None:
            gx, gz = pos(ri, tg)
            chosen.append(dict(kind="guard", x=gx, z=gz, run=ri, t=tg))
    # more guard posts on their own along the rest of the wall
    gc = []
    for ri, run in enumerate(runs):
        t = 0.0
        while t <= run["L"]:
            sc = _wall_ok(run, t, "guard", avoid)
            if sc is not None:
                gc.append((sc, ri, t))
            t += 2.0
    gc.sort()
    for sc, ri, t in gc:
        if len([c for c in chosen if c["kind"] == "guard"]) >= WALL_GUARDS_MOST:
            break
        x, z = pos(ri, t)
        if any(math.hypot(x - c["x"], z - c["z"]) < (WALL_APART if c["kind"] == "guard" else 60) for c in chosen):
            continue
        chosen.append(dict(kind="guard", x=x, z=z, run=ri, t=t))
    out = []
    for c in chosen:
        run = runs[c["run"]]
        out.append(dict(kind=c["kind"], x=round(c["x"], 2), z=round(c["z"], 2), rot=run["rot"]))
    out.sort(key=lambda c: (c["kind"], c["x"], c["z"]))
    for i, c in enumerate(out):
        c["id"] = f"ws{i + 1:02d}"
    return out


WALL_STAIRS = wall_sites()


# ---------------------------------------------------------------- the gardens' greens (miasto R11, 2026-12-22)
# art/zespol/miasto/ogrody v5 (owner 100/100; Data/Kit "prop:green<Kind>", Logic/TownGen/Greens): owner "tylko
# w sensownych miejscach". On the bare yards behind the houses and the empty corners under the wall, inside a garden,
# off the streets, squares, water, models, houses, NPCs, wells, fillers, quays and the wall's stairs, on level ground:
#   hedge: rows of 8-stud modules along a garden's edge that faces a street (the yard's boundary), in the town,
#   pergola, flowerbed, appletree: behind and beside the townhouses (a burgher's or a patrician's house near),
#   beds, compost: by the cottages of the outskirts (compost by a craftsman's house too).
# Each green's ground (its sod plate) has a radius (GREEN_R); the garden's own planting keeps off it (`clear`).
GREEN_R = dict(pergola=4.8, flowerbed=3.8, appletree=4.3, beds=5.6, compost=3.9)
GREEN_KINDS = [  # (kind, the most, garden kinds, styles of the house near, the farthest it stands from it)
    ("pergola", 5, ("backGarden", "formal", "herbs", "yard"), ("burgher", "patrician"), 16),
    ("flowerbed", 7, ("backGarden", "formal", "herbs", "yard"), ("burgher", "patrician"), 18),
    ("appletree", 8, ("backGarden", "orchard", "formal", "herbs", "yard"), ("burgher", "patrician"), 20),
    ("beds", 7, ("meadow", "pasture", "orchard", "vegetables", "backGarden", "yard"), ("cottage",), 18),
    ("compost", 6, ("meadow", "pasture", "orchard", "vegetables", "yard", "backGarden"), ("cottage", "craft"), 14),
]
GREEN_SAME = 55  # two of a kind
GREEN_SLOPE = 0.8
HEDGE = 8.0  # one module's length
HEDGE_HALF = 2.5  # its sod's half depth
HEDGE_ROWS = 14
HEDGE_GARDENS = ("backGarden", "formal", "herbs", "yard", "orchard", "vegetables")


def _green_avoid():
    occ = [_lot_foot(l).buffer(1.0) for l in P.LOTS_LAID]
    text, re = _city_points("npcExtra.luau")
    for m in re.finditer(r"x = ([-\d.]+), z = ([-\d.]+)", text):
        occ.append(Point(float(m.group(1)), float(m.group(2))).buffer(5))
    for x, z, _ in P.NPCS.values():
        occ.append(Point(x, z).buffer(5))
    for wx, wz in P.WELLS:
        occ.append(Point(wx, wz).buffer(6))
    for m in P.MODELS:
        if m.get("post"):
            continue  # R15: laid after the greens (GREENS drops the ones in its way)
        occ.append(m["core_poly"].buffer(1))
        occ.append(m["box_poly"].buffer(2))
        occ.append(m["grid_poly"].buffer(m["blend"] + 2))  # the model's own ground (not in height_at)
    for g in P.GATES:
        occ.append(Point(g["x"], g["z"]).buffer(30))
    for st in P.STREETS:
        occ.append(P.street_poly(st, 1.5))
    for sq in P.SQUARES:
        occ.append(Polygon(sq["poly"]).buffer(1.5))
    for v in P.PAVING:
        if "pts" in v:
            occ.append(LineString(v["pts"]).buffer(v["w"] / 2 + 1.5))
    occ.append(P.WATER_POLY.buffer(P.WATER["bank"] + 2))
    for f in FILLERS:
        occ.append(Point(f["x"], f["z"]).buffer(FILL_REACH + 0.5))
    for q in P.QUAYS:
        occ.append(Point(q["x"], q["z"]).buffer(q["half"] + 8))
    runs = _wall_runs()
    for w in WALL_STAIRS:
        run = min(runs, key=lambda r_: abs(r_["rot"] - w["rot"]) + LineString([r_["a"], r_["b"]]).distance(
            Point(w["x"], w["z"])))
        t = (w["x"] - run["a"][0]) * run["u"][0] + (w["z"] - run["a"][1]) * run["u"][1]
        occ.append(_wall_rect(run, t, w["kind"])[0].buffer(1.5))
    return unary_union(occ)


def _level(x, z, r):
    hs = [P.height_at(x, z)]
    for k in range(8):
        a = k * math.pi / 4
        for rr in (r / 2, r):
            hs.append(P.height_at(x + math.cos(a) * rr, z + math.sin(a) * rr))
    return max(hs) - min(hs) <= GREEN_SLOPE


def greens():
    fr = random.Random(1122)
    avoid = _green_avoid()
    ways = _streets_line()
    lots = [(l, _lot_foot(l)) for l in P.LOTS_LAID]
    inner_wall = P.WALL_POLY.buffer(-12)
    chosen = []

    def front_rot(x, z):
        p1, p2 = nearest_points(Point(x, z), ways)
        dx, dz = p2.x - x, p2.y - z
        return round(P.rot_for_front(dx, dz) / 5) * 5 % 360 if math.hypot(dx, dz) > 0.1 else 0

    def apart(x, z, r, kind):
        for c in chosen:
            d = math.hypot(x - c["x"], z - c["z"])
            if d < r + c["_r"] + 2 or (c["kind"] == kind and d < GREEN_SAME):
                return False
        return True

    # hedges first: the long straight edges of the town's yards that face a street
    rows = []
    for gd in GARDENS:
        if gd["kind"] not in HEDGE_GARDENS:
            continue
        poly = gd["_p"]
        c = poly.representative_point()
        if P.district_of(c.x, c.y)["style"] not in ("burgher", "patrician", "craft"):
            continue
        pts = list(poly.exterior.coords)
        for i in range(len(pts) - 1):
            (ax, az), (bx, bz) = pts[i], pts[i + 1]
            L = math.hypot(bx - ax, bz - az)
            n = min(4, int((L - 4) // HEDGE))
            if n < 2:
                continue
            ux, uz = (bx - ax) / L, (bz - az) / L
            nx, nz = -uz, ux  # into the garden?
            mx, mz = (ax + bx) / 2, (az + bz) / 2
            if not poly.contains(Point(mx + nx * 3, mz + nz * 3)):
                nx, nz = -nx, -nz
            if ways.distance(Point(mx - nx * 2, mz - nz * 2)) > 10:
                continue  # an edge that does not face a street
            cx, cz = mx + nx * (HEDGE_HALF + 0.3), mz + nz * (HEDGE_HALF + 0.3)
            mods = [(cx + ux * HEDGE * (k - (n - 1) / 2), cz + uz * HEDGE * (k - (n - 1) / 2)) for k in range(n)]
            row = LineString([(mods[0][0] - ux * 4, mods[0][1] - uz * 4), (mods[-1][0] + ux * 4, mods[-1][1] + uz * 4)])
            if not poly.buffer(0.5).contains(row.buffer(HEDGE_HALF, cap_style=2)):
                continue
            if row.buffer(HEDGE_HALF + 0.5, cap_style=2).intersects(avoid) or not inner_wall.contains(row):
                continue
            hs = [P.height_at(x, z) for x, z in mods] + [P.height_at(x + ux * 4, z + uz * 4) for x, z in mods] + \
                 [P.height_at(x - ux * 4, z - uz * 4) for x, z in mods]
            if max(hs) - min(hs) > 1.2:
                continue
            rows.append((-n * HEDGE + fr.random(), dict(kind="hedge", x=cx, z=cz, n=n, garden=gd["id"],
                                                         rot=round(P.rot_for_front(-nx, -nz)) % 360, _r=n * 4,
                                                         _mods=mods)))
    rows.sort(key=lambda t: t[0])
    per_garden = {}
    for _, row in rows:
        if len([c for c in chosen if c["kind"] == "hedge"]) >= HEDGE_ROWS:
            break
        if per_garden.get(row["garden"], 0) >= 2:
            continue
        if any(math.hypot(row["x"] - c["x"], row["z"] - c["z"]) < 36 for c in chosen):
            continue
        chosen.append(row)
        per_garden[row["garden"]] = per_garden.get(row["garden"], 0) + 1
    hedge_zone = unary_union([LineString(c["_mods"]).buffer(HEDGE_HALF + 4.5, cap_style=1) for c in chosen]) \
        if chosen else None
    for kind, most, gkinds, styles, far in GREEN_KINDS:
        r = GREEN_R[kind]
        ranked = []
        for gd in GARDENS:
            if gd["kind"] not in gkinds:
                continue
            inner = gd["_p"].buffer(-r)
            if inner.is_empty:
                continue
            inner = inner.difference(avoid.buffer(r))
            if hedge_zone is not None:
                inner = inner.difference(hedge_zone.buffer(r - 2))
            if inner.is_empty:
                continue
            x0, z0, x1, z1 = inner.bounds
            x = math.floor(x0 / 3) * 3
            while x <= x1:
                z = math.floor(z0 / 3) * 3
                while z <= z1:
                    pt = Point(x, z)
                    if inner.contains(pt) and inner_wall.contains(pt):
                        near = [foot.distance(pt) for l, foot in lots if l["style"] in styles]
                        d = min(near) if near else 1e9
                        town = any(foot.distance(pt) < 26 and l["style"] in ("burgher", "patrician")
                                   for l, foot in lots)
                        if d <= far and not (styles == ("cottage",) and town) and _level(x, z, r):
                            ranked.append((d + fr.random() * 4, x, z, gd))
                    z += 3
                x += 3
        ranked.sort(key=lambda t: t[0])
        n = 0
        for _, x, z, gd in ranked:
            if n >= most:
                break
            if not apart(x, z, r, kind):
                continue
            chosen.append(dict(kind=kind, x=float(x), z=float(z), rot=front_rot(x, z), garden=gd["id"], _r=r))
            n += 1
    chosen.sort(key=lambda c: (c["kind"], c["x"], c["z"]))
    for i, c in enumerate(chosen):
        c["id"] = f"gr{i + 1:02d}"
        c["x"], c["z"] = round(c["x"], 1), round(c["z"], 1)
    # the gardens keep their own planting off the greens (Logic/TownGen/Gardens `clear`)
    for gd in GARDENS:
        cl = list(gd.get("clear") or [])
        for c in chosen:
            if c["kind"] == "hedge":
                for mx, mz in c["_mods"]:
                    if gd["_p"].distance(Point(mx, mz)) < 8:
                        cl.append([round(mx, 1), round(mz, 1), 6.5])
            elif gd["_p"].distance(Point(c["x"], c["z"])) < c["_r"] + 4:
                cl.append([c["x"], c["z"], round(c["_r"] + 3.5, 1)])  # a yard's pieces reach 3 off their point
        for w in WALL_STAIRS:
            r_ = 13 if w["kind"] == "stairs" else 9
            if gd["_p"].distance(Point(w["x"], w["z"])) < r_ + 20:
                # three circles along the site, from the wall's face into the city
                rr = math.radians(w["rot"])
                ux, uz, nx, nz = math.cos(rr), -math.sin(rr), math.sin(rr), math.cos(rr)
                half = WALL_SITES[w["kind"]]["half"]
                for along in ((-half * 0.6, 0, half * 0.6) if w["kind"] == "stairs" else (-half * 0.4, half * 0.4)):
                    inn = WALL_FACE + WALL_SITES[w["kind"]]["depth"] / 2
                    cx, cz = w["x"] + ux * along + nx * inn, w["z"] + uz * along + nz * inn
                    if gd["_p"].distance(Point(cx, cz)) < r_:
                        cl.append([round(cx, 1), round(cz, 1), r_])
        gd["clear"] = cl or None
    return chosen


GREENS = greens()

CLIP_MIN, CLIP_WIDE = 150, 8  # R16: the smallest garden a cut leaves, and how wide it must be somewhere
# 2026-12-22 (R15): the `post` models (plan._POST_ZONE) come last: the gardens, fillers and greens in their way are
# dropped (their ids stay unused), every other one stays where the shared RNG laid it
if not P._POST_ZONE.is_empty:
    _post_avoid = P._POST_ZONE.buffer(1)
    # R16: a garden in the way of a `clip` model or its walk is cut back to it (its largest piece, id, kind and seed kept)
    # when enough of it is left: no bare grass round the Trial Yard
    for _g in GARDENS:
        if not _g["_p"].intersects(P._CLIP_ZONE):
            continue
        _left = _g["_p"].difference(P._CLIP_ZONE.buffer(1, join_style=2))
        _left = _left.buffer(-1.5, join_style=2).buffer(1.5, join_style=2)  # no slivers along the yard
        _left = max(_left.geoms, key=lambda q: q.area) if hasattr(_left, "geoms") else _left
        _left = Polygon(_left.exterior).simplify(1).buffer(0) if not _left.is_empty else _left
        if _left.area >= CLIP_MIN and not _left.buffer(-CLIP_WIDE / 2).is_empty and not _left.intersects(P._POST_ZONE):
            _pts = [(round(x, 1), round(z, 1)) for x, z in list(_left.exterior.coords)[:-1]]
            _g.update(poly=_pts, area=round(_left.area), _p=_left)
    GARDENS = [g for g in GARDENS if not g["_p"].intersects(P._POST_ZONE)]
    _kept = {g["id"] for g in GARDENS}
    FILLERS = [f for f in FILLERS if f["garden"] in _kept and Point(f["x"], f["z"]).distance(_post_avoid) > FILL_REACH]
    GREENS = [g for g in GREENS if g["garden"] in _kept and not (LineString(g["_mods"]).buffer(HEDGE_HALF + 4) if g["kind"] == "hedge"
                                        else Point(g["x"], g["z"]).buffer(g["_r"])).intersects(_post_avoid)]


# ---------------------------------------------------------------- the lawns round the big models (2026-12-24)
# The game's shots: the Square of the Four Paths and the House of Companies stood on bare grass, because free.py keeps
# the gardens off a model's whole box. What the model itself leaves free of its box (its paving, stairs, ways and signs
# apart) gets gardens of its own: orchards and flower meadows, laid last with their own seeds (nothing else moves).
LAWN_CELL, LAWN_MIN = 30, 170


def lawns():
    zone = unary_union([m["box_poly"] for m in P.MODELS if m["id"] in ("plac", "gildia")])
    keep = [Point(-236, -60).buffer(33)]
    for m in P.MODELS:
        keep.append(m["core_poly"].buffer(4))
        if m["id"] not in ("plac", "gildia"):
            keep.append(m["box_poly"].buffer(1.5))
        keep.append(Point(*m["arrive"][:2]).buffer(5))
    keep += [P.street_poly(st, 2) for st in P.STREETS + P.POST_STREETS]
    keep += [Polygon(a["poly"]).buffer(1.5) if "poly" in a else LineString(a["pts"]).buffer(a["w"] / 2 + 1.5)
             for a in P.APPROACHES + P.PAVING if "poly" in a or "pts" in a]
    keep += [P.rect_poly(l["x"], l["z"], l["w"], l["d"], l["rot"]).buffer(2.5) for l in P.LOTS]
    keep += [LineString([(w["x1"], w["z1"]), (w["x2"], w["z2"])]).buffer(3) for w in P.RETAINING]
    keep += [Point(x, z).buffer(5) for x, z, _ in P.NPCS.values()] + [Point(x, z).buffer(5) for x, z in P.WELLS]
    keep += [g["_p"].buffer(1) for g in GARDENS]
    free = zone.difference(unary_union(keep)).buffer(-1.5, join_style=2).buffer(1.5, join_style=2)
    out = []
    x0, z0, x1, z1 = zone.bounds
    x = x0
    while x < x1:
        z = z0
        while z < z1:
            g = free.intersection(box(x, z, x + LAWN_CELL, z + LAWN_CELL))
            for piece in (g.geoms if hasattr(g, "geoms") else [g]):
                if piece.geom_type != "Polygon" or piece.area < LAWN_MIN:
                    continue
                piece = Polygon(piece.exterior).simplify(1.5).buffer(-0.75, join_style=2)
                if piece.geom_type != "Polygon" or piece.area < LAWN_MIN or piece.buffer(-4).is_empty:
                    continue
                i = len(out)
                out.append(dict(poly=[(round(a, 1), round(b, 1)) for a, b in list(piece.exterior.coords)[:-1]],
                                area=round(piece.area), seed=2412 + i * 37, _p=piece, id=f"g9{i + 1:02d}",
                                kind=("orchard", "meadow")[i % 2] if piece.area < 700 else "meadow"))
            z += LAWN_CELL
        x += LAWN_CELL
    return out


GARDENS += lawns()

# ---------------------------------------------------------------- the cathedral's banks (miasto R31, 2026-12-24)
# The formal garden's hedges climbed the bank under the cathedral and left it a bare green slope: the gardens at its foot
# end where the ground rises (last, nothing else moves) and Logic/TownSlopes puts boulders and bushes on the bank.
BANKS = [box(-95, -60, -82.8, 72), box(-126, -69.6, -82.8, -56)]
for _g in GARDENS:
    _poly = Polygon(_g["poly"]).buffer(0)
    _rest = _poly
    for _b in BANKS:
        _rest = _rest.difference(_b)
    if _rest.area < _poly.area - 1:
        _rest = max(_rest.geoms, key=lambda q: q.area) if hasattr(_rest, "geoms") else _rest
        _g["poly"] = [(round(a, 1), round(b, 1)) for a, b in list(_rest.exterior.coords)[:-1]]
        _g["area"], _g["_p"] = round(_rest.area), _rest
        if _g["kind"] == "formal":  # too narrow now for a garden with a walk and benches
            _g["kind"] = "herbs"
# R32: the slivers of fenced garden at the foot of the terrace wall (plan.py cathedral_walls) go: trees and benches stand
# there; dropped by place, after everything that is laid by the gardens
_FOOT = box(-160, -74, -76, 30)
GARDENS = [g for g in GARDENS if not (Point(sum(p[0] for p in g["poly"]) / len(g["poly"]),
                                            sum(p[1] for p in g["poly"]) / len(g["poly"])).within(_FOOT))]
_ids = {g["id"] for g in GARDENS}
FILLERS = [f for f in FILLERS if f["garden"] in _ids]
GREENS = [g for g in GREENS if g["garden"] in _ids]
