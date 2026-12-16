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
    fs = free_space()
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
    return out


GARDENS = gardens()


# ---------------------------------------------------------------- ramp lanterns
# W28: the street lamps come from src/shared/Logic/TownLamps.luau (lune run tools/town_lamps.luau writes them into
# city.luau after an export); the plan keeps only the lanterns at the ramp ends.
def lamps():
    res = []
    for r in P.RAMPS:
        pts = r["pts"]
        for (ax, az, ay), (bx, bz, by) in ((pts[0], pts[1]), (pts[-1], pts[-2])):
            L = math.hypot(bx - ax, bz - az)
            ux, uz = (bx - ax) / L, (bz - az) / L
            side = r["w"] / 2 + 1.6
            # R06: the upper end's lantern stands past the ramp's end, on the terrace (beside the ramp's top the
            # ground falls off the retaining wall)
            inset = 3 if ay <= by else -3
            x, z = ax + ux * inset - uz * side, az + uz * inset + ux * side
            res.append(dict(x=round(x, 1), z=round(z, 1), kind="rampLantern", ramp=r["id"]))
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
# R06: the map is 1200 wide; the forest band starts further out (its trees per stud stay those of the 800 map)
FOREST_START = 560
outer_zone = box(-FOREST_START, -FOREST_START, FOREST_START, FOREST_START).difference(
    P.WALL_POLY.buffer(P.MOAT["center"] + P.MOAT["half"] + 6))
outer_zone = outer_zone.difference(P.WATER_POLY.buffer(P.WATER["bank"] + 6)).difference(road_zone)

WINDMILL = dict(x=420, z=-330, rot=225)
FARMS = [dict(x=520, z=250, rot=200), dict(x=-520, z=-250, rot=40), dict(x=300, z=500, rot=180),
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
