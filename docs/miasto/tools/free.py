import plan as P
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union


def occupied(late=True):
    """late=False: without the R14 `late` models and their NPCs (the gardens are laid before them, plan.LATE_IDS)."""
    occ = []
    for l in P.LOTS_LAID:
        occ.append(P.rect_poly(l["x"], l["z"], l["w"], l["d"], l["rot"]).buffer(2.5))
    for sp in P.SPECIALS:
        if sp["kind"] == "arena":
            o = P.ARENA["half"] + P.ARENA["stands"] + 4
            occ.append(box(sp["x"] - o, sp["z"] - o, sp["x"] + o, sp["z"] + o))
        else:
            occ.append(P.rect_poly(sp["x"], sp["z"], sp["w"], sp["d"], sp["rot"]).buffer(5))
    for m in P.MODELS:
        if m.get("late") and not late:
            continue
        # the model's ground grid is its own (its terraces, its garden)
        occ.append(m["grid_poly"].buffer(3))
        occ.append(m["box_poly"].buffer(3))
    for st in P.STREETS:
        occ.append(P.street_poly(st, 1.5))
    for sq in P.SQUARES:
        # the Hall of Fame boards and plinths on the Champions' Square keep 4 studs from any garden
        occ.append(Polygon(sq["poly"]).buffer(6 if sq["id"] == "placCzempionow" else 1))
    for r in P.RAMPS:
        occ.append(LineString([(x, z) for x, z, _ in r["pts"]]).buffer(r["w"] / 2 + 3, cap_style=2))
    for w in P.RETAINING_LAID:  # R15: the walls before the audit's ramp fix (the gardens stay as they were)
        occ.append(LineString([(w["x1"], w["z1"]), (w["x2"], w["z2"])]).buffer(3))
    occ.append(P.WATER_POLY.buffer(P.WATER["bank"] + 2))
    occ.append(P.ROCK_POLY.buffer(2))
    occ.append(P.BRIDGE_ZONE)
    occ.append(Polygon(P.CEMETERY_LAID).buffer(2))
    for s in P.STALLS:
        occ.append(Point(s["x"], s["z"]).buffer(8))
    for m in P.MARKET:
        occ.append(P.market_poly(m, 4))
    for wx, wz in P.WELLS:
        occ.append(Point(wx, wz).buffer(6))
    for k, (x, z, f) in P.NPCS.items():
        if late or P.NPC_AT.get(k) not in P.LATE_IDS:
            occ.append(Point(x, z).buffer(6))
    occ.append(Point(P.SPAWN[0], P.SPAWN[1]).buffer(10))
    # R06: the gate passage (the gatehouse, its field and the walk in to the arrive point) stays open
    for g in P.GATES:
        occ.append(LineString([(g["x"], g["z"]), tuple(g["arrive"])]).buffer(18))
    return unary_union(occ)


def free_space(late=True):
    inner = P.WALL_POLY.buffer(-9)
    return inner.difference(occupied(late))
