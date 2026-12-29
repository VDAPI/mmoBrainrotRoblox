"""Vaelthorn city plan B "Miasto Dwóch Brzegów" (R06, 2026-12-16; layout: docs/zespol/miasto/UKLAD.md §2 and §6):
data, terrain height function, lot generation, retaining walls and quays. extras.py adds the gardens and the
outside scenery, export.py writes src/shared/Data/Town/city.luau, src/shared/Data/Town/models.luau and the terrain
test vectors.

Coordinates: x east, z south (north = -z, top of the image). Studs, map-relative (city offset is 0,0,0).
Rotation convention (same as the game): rot in degrees, CFrame.Angles(0, rad(rot), 0); the building front is
local -Z, so front direction = (-sin(rot), -cos(rot)). rot 0 faces north, 90 west, 180 south, 270 east.

The river of the Meadows enters through the Water Gate in the north wall, fills the Mage's Pond round the Mage's Rock,
splits round the Isle of the Cloth Hall and leaves through the River Grate in the south wall. The west bank is high
(castle 30, upper town 14, lower town 5), the east bank low (market 3). Water level 0: the bridge models of
art/zespol/miasto/mosty (WPISY.md) fit the banks 1:1 (Kupiecki 4/3, Królewski 14/4, Zamkowy 14/4, Młyński 5/3,
Maga 14/22; channels 28 / 28 / 44 / 50).
"""
import json
import math
import os
import random

from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = 1200
HALF = SIZE / 2

# ---------------------------------------------------------------- walls and gates
WALL = [(-468, -40), (-445, -200), (-380, -350), (-250, -470), (-60, -478), (160, -428), (330, -335), (450, -150),
        (474, 150), (410, 280), (310, 385), (180, 455), (-20, 470), (-200, 420), (-330, 330), (-440, 190)]
WALL_POLY = Polygon(WALL)


def rot_for_front(fx, fz):
    """rot (deg) so that local -Z points along (fx, fz)."""
    return round(math.degrees(math.atan2(-fx, -fz))) % 360


def front_of(rot):
    r = math.radians(rot)
    return (-math.sin(r), -math.cos(r))


def _snap_to_wall(px, pz):
    """Nearest point of the wall line to (px, pz) and the outward unit normal of its segment."""
    best = None
    n = len(WALL)
    for i in range(n):
        (ax, az), (bx, bz) = WALL[i], WALL[(i + 1) % n]
        vx, vz = bx - ax, bz - az
        L2 = vx * vx + vz * vz
        t = max(0.15, min(0.85, ((px - ax) * vx + (pz - az) * vz) / L2))
        qx, qz = ax + vx * t, az + vz * t
        d = math.hypot(px - qx, pz - qz)
        if best is None or d < best[0]:
            L = math.sqrt(L2)
            nx, nz = vz / L, -vx / L
            if WALL_POLY.contains(Point(qx + nx * 3, qz + nz * 3)):
                nx, nz = -nx, -nz
            best = (d, qx, qz, nx, nz)
    return best[1:]


# The five gates of docs/zespol/swiat/PLAN.md §13 (map points round the city centre), snapped onto the wall. The four
# old region portals stay in the four main gates until the open world removes them (the world map still needs them);
# the Rabbit Postern has no portal.
GATE_SPECS = [
    dict(id="east", name="Brama Kupiecka", at=(470, 60), portal="city_meadows", target="meadows"),
    dict(id="north", name="Brama Wąwozu", at=(-400, -285), portal="city_duskwood", target="duskwood"),
    dict(id="west", name="Brama Wilcza", at=(-465, 45), portal="city_ashen", target="ashen"),
    dict(id="south", name="Brama Młyńska", at=(-60, 450), portal="city_frostpeak", target="frostpeak"),
    dict(id="southeast", name="Furtka Królicza", at=(350, 330), portal=None, target=None),
]
GATES = []
for _g in GATE_SPECS:
    qx, qz, nx, nz = _snap_to_wall(*_g["at"])
    g = dict(id=_g["id"], name=_g["name"], x=round(qx), z=round(qz), out=(round(nx, 3), round(nz, 3)),
             portal=_g["portal"], target=_g["target"])
    g["rot"] = rot_for_front(nx, nz)
    g["arrive"] = (round(qx - nx * 34), round(qz - nz * 34))
    GATES.append(g)
GATE = {g["id"]: g for g in GATES}

# ---------------------------------------------------------------- water
# Water level 0 (bridge models: WPISY.md). A channel is a polyline with a width (its walls at +-w/2); the pond is an
# ellipse round the Mage's Rock. `river.pts` (the main course, north outside to south outside) stays for the water
# gates of the wall and the old readers.
WATER = dict(level=0.0, bed=-6.0, bank=1.0, lakeDepth=20.0)


def ellipse(cx, cz, rx, rz, n):
    return [(round(cx + rx * math.cos(a * math.tau / n), 1), round(cz + rz * math.sin(a * math.tau / n), 1))
            for a in range(n)]


CHANNELS = [
    dict(id="inflow", pts=[(-150, -640), (-140, -474), (-122, -400), (-100, -350)], w=40),
    dict(id="north", pts=[(22, -230), (15, -150), (15, -112)], w=44),
    dict(id="westArm", pts=[(15, -112), (-30, -80), (-44, -40), (-44, 110), (-30, 150), (15, 185)], w=28),
    dict(id="eastArm", pts=[(15, -112), (64, -80), (84, -40), (84, 110), (64, 150), (15, 185)], w=28),
    dict(id="south", pts=[(15, 185), (30, 225), (38, 295), (80, 375), (128, 462), (150, 640)], w=50),
]
def value_noise(x, z, seed=7):
    """Smooth deterministic noise from sines, range about 0..1. Same formula in Luau (TerrainLayers.sineNoise)."""
    return (0.5 + 0.22 * math.sin(0.9 * x + seed * 1.3) * math.cos(0.8 * z - seed * 0.7)
            + 0.18 * math.sin(0.53 * (x + z) + seed * 2.1) + 0.1 * math.cos(1.7 * x - 1.1 * z + seed))


# 2026-12-16 (Studio, plan B: the rock stood in the pond as a walled cylinder): the pond reaches 8 studs further south,
# the Mage's Rock is a rough natural rock: a grassy top (22) round the Spire and its Circle, a grassy ledge (9) part way
# down, rough slopes (Rock where steep) to a jagged shore, a few boulders in the water (MAGE_BOULDERS).
LAKE = ellipse(-50, -280, 130, 100, 28)


def _rough(poly, amp, seed, step=9.0, outward=False):
    """The outline of `poly` pushed in and out along its normal by up to `amp` studs (smooth noise; only out when
    `outward`), a vertex every ~`step` studs, simplified (a plateau has no holes)."""
    ring = list(poly.exterior.coords)[:-1]
    if poly.exterior.is_ccw:
        ring.reverse()
    pts = []
    for i in range(len(ring)):
        (ax, az), (bx, bz) = ring[i], ring[(i + 1) % len(ring)]
        n = max(1, int(math.hypot(bx - ax, bz - az) / step))
        for k in range(n):
            pts.append((ax + (bx - ax) * k / n, az + (bz - az) * k / n))
    out = []
    for i, (x, z) in enumerate(pts):
        (px, pz), (qx, qz) = pts[i - 1], pts[(i + 1) % len(pts)]
        tx, tz = qx - px, qz - pz
        ln = math.hypot(tx, tz) or 1.0
        nx_, nz_ = -tz / ln, tx / ln  # outward for a clockwise ring
        v = value_noise(x / 23.0, z / 23.0, seed) * 2 - 1
        v += 0.5 * (value_noise(x / 7.0, z / 7.0, seed + 5) * 2 - 1)
        d = amp * (abs(v) if outward else v)
        out.append((round(x + nx_ * d, 1), round(z + nz_ * d, 1)))
    g = Polygon(out).buffer(0)
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda q: q.area)
    return Polygon(g.exterior).simplify(0.8, preserve_topology=True)


# what the top must hold: the Spire's and the Circle's grids (Data/Town/Models, MODELS below), the Mage's Bridge's east
# end and the walk between them (ROCK_PATHS)
_ROCK_CORE = unary_union([box(-118, -290, -54, -230), box(-46, -318, -10, -282), box(-121, -292, -112, -256),
                          LineString([(-119, -288), (-60, -294), (-49, -300)]).buffer(6)])
# the Mage's Bridge comes in at 14..22 (Data/Town/BridgeModels mostMaga): the top starts at its east end (x -121), its
# slopes stay under the deck (the top's edges 6.5 studs off the deck, the ledge 9 under its 14)
_BRIDGE_NOTCH = box(-200, -294, -121, -274)
ROCK_TOP_POLY = _rough(_ROCK_CORE.convex_hull.buffer(6, join_style=1), 5, 31, outward=True).difference(_BRIDGE_NOTCH)
ROCK_SHELF_POLY = _rough(ROCK_TOP_POLY.buffer(11, join_style=1), 2.5, 37)
ROCK_POLY = _rough(ROCK_TOP_POLY.buffer(16, join_style=1), 3, 43)
ROCK_TOP = [(round(x, 1), round(z, 1)) for x, z in list(ROCK_TOP_POLY.exterior.coords)[:-1]]
ROCK_SHELF = [(round(x, 1), round(z, 1)) for x, z in list(ROCK_SHELF_POLY.exterior.coords)[:-1]]
ROCK = [(round(x, 1), round(z, 1)) for x, z in list(ROCK_POLY.exterior.coords)[:-1]]
RIVER_MAIN = [(-150, -640), (-140, -474), (-122, -400), (-100, -350), (-50, -288), (22, -230), (15, -150),
              (15, -112), (-30, -80), (-44, -40), (-44, 110), (-30, 150), (15, 185), (30, 225), (38, 295), (80, 375),
              (128, 462), (150, 640)]
LAKE_POLY = Polygon(LAKE)
ROCK_POLY = Polygon(ROCK)
_CHANNEL_LINES = [(LineString(c["pts"]), c["w"] / 2) for c in CHANNELS]
WATER_POLY = unary_union([ln.buffer(h) for ln, h in _CHANNEL_LINES] + [LAKE_POLY]).difference(ROCK_POLY)


def water_metrics(x, z):
    """(e, r): e = studs past the nearest water edge (negative in the water), r = depth ratio (0 deep .. 1 edge)."""
    p = Point(x, z)
    e, r = math.inf, math.inf
    for ln, half in _CHANNEL_LINES:
        d = ln.distance(p)
        e = min(e, d - half)
        r = min(r, d / half)
    in_lake = LAKE_POLY.contains(p)
    in_rock = ROCK_POLY.contains(p)
    if in_lake and not in_rock:
        el = -min(LAKE_POLY.exterior.distance(p), ROCK_POLY.exterior.distance(p))
    elif in_rock:
        el = ROCK_POLY.exterior.distance(p)
    else:
        el = LAKE_POLY.exterior.distance(p)
    e = min(e, el)
    r = min(r, max(0.0, 1 + el / WATER["lakeDepth"]))
    return e, r


def in_water(x, z, pad=0.0):
    return water_metrics(x, z)[0] < pad


# ---------------------------------------------------------------- terrain features
INSIDE = dict(base=2.0, amp=1.2, scale=45, seed=3)
OUTSIDE = dict(fade=30, base=1.5, amp=5, scale=70, seed=7, riseFrom=520, rise=0.35)
MOAT = dict(center=13, half=7, bed=-4.5)
WALL_FOOT = 0.3  # R15 audit: how much a plateau's fall-off sinks at the outer wall's foot (height_at)


def _clean(poly, minus=None):
    """Largest simple piece of `poly` less `minus`, simplified (a plateau has no holes)."""
    g = Polygon(poly)
    if minus is not None:
        g = g.difference(minus)
    if g.geom_type != "Polygon":
        g = max(g.geoms, key=lambda q: q.area)
    g = Polygon(g.exterior).simplify(1.0, preserve_topology=True)
    return [(round(x, 1), round(z, 1)) for x, z in list(g.exterior.coords)[:-1]]


_WET = WATER_POLY.buffer(0.5)
# West bank: the upper town (14) from the north wall down the pond, the north channel and the west arm to z 128,
# the lower town (5) south-west of it. Their water side is cut by the channels: the quays stand there.
HB_RAW = [(-490, -530), (-140, -530), (-130, -470), (-122, -400), (-100, -350), (-50, -288), (22, -230), (15, -150),
          (15, -112), (-30, -80), (-44, -40), (-44, 110), (-38, 128), (-200, 128), (-200, 0), (-490, 0)]
SW_RAW = [(-490, 0), (-200, 0), (-200, 128), (-38, 128), (-25, 160), (15, 185), (30, 225), (38, 295), (80, 375),
          (128, 462), (128, 530), (-490, 530)]
ISLE_RAW = [(15, -112), (70, -60), (90, 0), (90, 110), (60, 160), (15, 190), (-30, 160), (-50, 110), (-50, -40),
            (-30, -80)]
EAST_RAW = [(84, -40), (98, -60), (270, -60), (270, 140), (200, 220), (110, 320), (40, 300), (15, 185), (64, 150),
            (84, 110)]
NE_RAW = [(22, -230), (80, -288), (130, -220), (170, -160), (150, -100), (64, -80), (15, -112), (15, -150)]
CASTLE = [(-490, -152), (-490, -250), (-300, -250), (-282, -192), (-300, -152)]
RIDGE = [(-640, -640), (640, -640), (640, -430), (360, -405), (180, -510), (-60, -550), (-260, -545), (-420, -445),
         (-640, -400)]

def _gate_pad(x, z, rot, w=36, d=36):
    r = math.radians(rot)
    c, sn = math.cos(r), math.sin(r)
    return [(round(x + lx * c + lz * sn, 1), round(z - lx * sn + lz * c, 1))
            for lx, lz in [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]]


PLATEAUS = [
    dict(id="ridge", poly=RIDGE, y=55, blend=45, edge="soft"),
    dict(id="castle", poly=CASTLE, y=30, blend=2.5, edge="cliff"),
    dict(id="upper", poly=_clean(HB_RAW, _WET.union(ROCK_POLY.buffer(3))), y=14, blend=1.5, edge="wall"),
    dict(id="lower", poly=_clean(SW_RAW, _WET), y=5, blend=24, edge="soft"),
    dict(id="isle", poly=_clean(ISLE_RAW, _WET), y=4, blend=1.5, edge="soft"),
    dict(id="market", poly=_clean(EAST_RAW, _WET), y=3, blend=30, edge="soft"),
    dict(id="northeast", poly=_clean(NE_RAW, _WET), y=4, blend=24, edge="soft"),
    dict(id="arena", poly=[(160, -345), (300, -350), (350, -285), (350, -115), (165, -115)], y=7, blend=12,
         edge="soft"),
    dict(id="hunters", poly=[(272, 205), (362, 205), (362, 300), (272, 300)], y=6, blend=40, edge="soft"),
    dict(id="rockShelf", poly=ROCK_SHELF, y=9, blend=5, edge="soft"),
    dict(id="rock", poly=ROCK_TOP, y=22, blend=8, edge="soft"),
    # R06: level ground under the gatehouses that stand off the terraces (the portal's arch, tests/portals W30)
    dict(id="gateEast", poly=_gate_pad(467, 60, 275), y=3, blend=14, edge="soft"),
    dict(id="gateSoutheast", poly=_gate_pad(356, 336, 226), y=3, blend=14, edge="soft"),
]
_plateau_polys = [(p, Polygon(p["poly"])) for p in PLATEAUS]

# Ramps: polylines of (x, z, y) with width w. Inside the band the terrain height is the polyline height at the nearest
# point. y=None means "match the terrain at that end".
RAMPS = [
    dict(id="krolewska", name="Rampa Królewska", pts=[(-264, 56, 5.0), (-198, 56, 14.0)], w=18),
    dict(id="zachodnia", name="Rampa Zachodnia", pts=[(-412, 20, 5.0), (-412, -30, 14.0)], w=12),
    dict(id="lecznicza", name="Schody Lecznicze", pts=[(-70, 152, 5.0), (-70, 124, 14.0)], w=12, stairs=True),
]


def smoothstep(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def _seg_nearest(px_, pz_, ax, az, bx, bz):
    vx, vz = bx - ax, bz - az
    L2 = vx * vx + vz * vz
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px_ - ax) * vx + (pz_ - az) * vz) / L2))
    nx_, nz_ = ax + vx * t, az + vz * t
    return math.hypot(px_ - nx_, pz_ - nz_), t


def ramp_height(x, z):
    """(height, ramp) if (x, z) is on a ramp band, else (None, None). Nearest ramp wins."""
    best = None
    for r in RAMPS:
        pts = r["pts"]
        for i in range(len(pts) - 1):
            (ax, az, ay), (bx, bz, by) = pts[i], pts[i + 1]
            d, t = _seg_nearest(x, z, ax, az, bx, bz)
            if d <= r["w"] / 2 and (best is None or d < best[0]):
                best = (d, ay + (by - ay) * t, r)
    if best is None:
        return None, None
    return best[1], best[2]


def height_at(x, z, ramps=True):
    p = Point(x, z)
    h = 0.0
    dwall = WALL_POLY.exterior.distance(p)
    inside = WALL_POLY.contains(p)
    if not inside:
        o = OUTSIDE
        rise = max(0.0, max(abs(x), abs(z)) - o["riseFrom"]) * o["rise"]
        h = max(h, smoothstep(dwall / o["fade"]) * (o["base"] + o["amp"] * value_noise(x / o["scale"], z / o["scale"],
                                                                                         o["seed"]) + rise))
    else:
        n = INSIDE
        h = max(h, n["base"] + n["amp"] * value_noise(x / n["scale"], z / n["scale"], n["seed"]))
    # R15 audit (2026-12-22): outside, a plateau's fall-off sinks by up to WALL_FOOT at the wall's foot (gone 20 out,
    # where the moat has passed): the castle hill's bank stood 25-28 high before a wall topped at 30 (TownTerrain)
    foot = 1.0 if inside else 1 - WALL_FOOT * (1 - smoothstep(dwall / 20))
    for pl, poly in _plateau_polys:
        d = poly.exterior.distance(p) if not poly.contains(p) else 0.0
        blend = pl["blend"] if inside else max(pl["blend"], OUTSIDE["fade"])
        if d <= 0:
            h = max(h, pl["y"])
        elif d < blend:
            h = max(h, pl["y"] * (1 - smoothstep(d / blend)) * foot)
    if not inside:
        m = 1 - smoothstep(abs(dwall - MOAT["center"]) / MOAT["half"])
        h = h + (MOAT["bed"] - h) * m
    if ramps:
        rh, _ = ramp_height(x, z)
        if rh is not None:
            h = rh
    e, r = water_metrics(x, z)
    brim = WATER["level"] + 0.5
    if r < 1:
        h = WATER["bed"] + (brim - WATER["bed"]) * r ** 4
    elif e < WATER["bank"]:
        t = smoothstep(e / WATER["bank"])
        h = min(h, brim + (h - brim) * t)
    return h


for _r in RAMPS:
    _r["pts"] = [(x, z, round(height_at(x, z, ramps=False), 1) if y is None else y) for x, z, y in _r["pts"]]

# ---------------------------------------------------------------- the whole Blender buildings (Data/Town/models.luau)
GEO = json.load(open(os.path.join(HERE, "models_geo.json"), encoding="utf-8"))


def model_point(m, bx, by):
    """Map point of the Blender point (bx, by) of a placed model (Logic/ModelFrame.point)."""
    r = math.radians(m["rot"])
    c, s = math.cos(r), math.sin(r)
    lx, lz = -bx, by
    return m["x"] + lx * c + lz * s, m["z"] - lx * s + lz * c


def model_rect(m, rect):
    pts = [model_point(m, x, y) for x, y in ((rect[0], rect[1]), (rect[2], rect[1]), (rect[2], rect[3]),
                                             (rect[0], rect[3]))]
    return Polygon(pts)


def model_core(m):
    return unary_union([model_rect(m, c) for c in GEO[m["model"]]["core"]])


def model_box(m):
    b = GEO[m["model"]]["box"]
    return model_rect(m, (b["min"][0], b["min"][1], b["max"][0], b["max"][1]))


def model_grid(m):
    g = GEO[m["model"]]["grid"]
    return model_rect(m, (g["x0"], g["y0"], g["x0"] + (g["nx"] - 1) * g["step"], g["y0"] + (g["ny"] - 1) * g["step"]))


# id = the special building it stands for (or its own place id); level = the plan's ground at its arrival point
# (y = level - the arrival's Blender z), `y` overrides it. `special`: the generator's fallback building (w along local
# X, d along local Z, centred on `sx`, `sz` Blender), drawn while the model is not imported.
MODELS = [
    dict(id="kuznia", model="city_greatforge_01", x=-220, z=-396, rot=180, blend=10, special=(30, 14, 0, 18),
         sign=(16, -58), note="the Forge under the Mountain at the Water Gate (UKLAD §6: at the foot of the ridge, by the inflow)"),
    dict(id="donzon", model="city_barracks_01", x=-340, z=-184, rot=180, blend=10, special=(28, 28, 0, -1),
         note="the Courtyard of the Iron Oath with its training yard on the castle hill, its stairs south to the "
              "upper town"),
    dict(id="arena", model="city_arena_01", x=260, z=-200, rot=270, blend=30, special=(80, 80, 0, 0),
         arena=dict(x=260, z=-200, exit=(275, -108)),
         note="the Ristalle on its terrace in the north-east, the fighters' gates west and east, the way out south"),
    # 2026-12-17 (owner: "Sala Chwały schowana za areną, obok niej wyglądałoby ładniej"): R07 exedra on the arena's
    # west side, its colonnade's open front south on Północna, seen from Turniejowa on the way to the Ristalle
    dict(id="placCzempionow", model="city_champions_01", x=130, z=-154, rot=180, blend=8, props=["arenaFame",
                                                                                                "tourneyFame"],
         note="the Champions' Square beside the Ristalle, its exedra open south to Północna"),
    # R07 (owner 100): the town hall with the treasury (the banker inside), the stable under the Horseshoe and the
    # pawnshop of Bertold the buyer (his old workshop had no stairs) on the Rynek's north-west corner
    dict(id="ratusz", model="city_townhall_01", x=226, z=-58, rot=180, blend=8, special=(36, 28, 0, 0),
         sign=(-20, -28.5), note="the Town Hall with the Treasury on the Rynek's north side, its arcade south"),
    # R15: Zoran (stablemaster) leaves the stable for the Wagon Station beside it (`false`: the stable's spot dropped)
    dict(id="stajnia", model="city_stable_01", x=424, z=102, rot=0, blend=8, special=(34, 22, 0, 1.5),
         sign=(-11.5, -12), npcs={"stablemaster": False},
         note="the Stable under the Horseshoe on Karczemna, its gate north to the lane"),
    dict(id="zbrojownia", model="city_pawnshop_01", x=128, z=-24, rot=180, blend=6, special=(20, 18, 0, -1),
         sign=(6, -17), note="the Pawnshop of Bertold on the Rynek's north-west corner, its porch south"),
    # 2026-12-17 (R08, owner 100): the Mill under the Wheel (miasto.mlyn vA4) on the west bank south of the Mill
    # Bridge: its wheel (Blender +X) over the river (east), its porch (Blender -Y) south to the yard; `y` puts the
    # model's river mirror (-3.4) on the city's water (0), its yard 3.5 over it (the bank of the lower town at 5)
    dict(id="mlyn", model="city_watermill_01", x=4, z=292, rot=180, blend=8, y=3.5, special=(18, 16, -1, 1),
         sign=(-11.5, -13), note="the Mill under the Wheel on the west bank by the Mill Bridge, its wheel in the river"),
    # 2026-12-17 (R09, owner 100): the Founder's Monument (miasto.pomnik vA2) in the middle of the Rynek, in place of
    # the generator's fountain (its fallback: `props` drops the "fountain" build while the model is imported). Its
    # main stairs with the fire baskets and the compass rose (Blender -Y) face west, to the spawn and the Merchants'
    # Bridge; its paving disc (top 0.05) lies on the square (3). Its own benches and lanterns: the plan's go.
    dict(id="pomnik", model="city_monument_01", x=176, z=20, rot=90, blend=6, y=3, moved=dict(x=196, z=56), props=["fountain"], noSign=True,
         note="the Founder's Monument, the fountain in the middle of the Rynek, its main stairs west to the spawn"),
    # 2026-12-22 (R12, owner 100): the guardhouse of the Town Watch (miasto.wartownia v3) by the Merchants' Gate and the
    # City Granary (miasto.spichlerz v3) in the lower town, both in place of the generator's specials (their fallback
    # while the model is not imported, the same plots); fronts (Blender -Y) south to the lane and north to the street
    dict(id="wartownia", model="city_guardhouse_01", x=432, z=10, rot=180, blend=6, special=(20, 16, 0, 0),
         note="the Guardhouse of the Town Watch inside the Merchants' Gate, its porch and bell south"),
    dict(id="spichlerz", model="city_granary_01", x=200, z=330, rot=0, blend=6, special=(24, 34, 0, 0),
         note="the City Granary in the lower town, its loading dock and hoist north to the street"),
    dict(id="karczma", model="city_tavern_01", x=300, z=100, rot=0, blend=10, special=(30, 26, 0, 2.5),
         sign=(9.5, -25), note="the Inn on its mound south of Ulica Kupiecka, its stairs on the street"),
    dict(id="apteka", model="city_alchemy_01", x=-252, z=236, rot=0, blend=10, special=(22, 20, 0, -1),
         sign=(11, -34.5), note="the House of the Alchemists in the Herbalists' Lane of the lower town"),
    dict(id="loza", model="city_archery_01", x=320, z=252, rot=90, blend=6, special=(26, 16, 15.5, -2),
         sign=(8.6, -38), note="the Hunters' Range on the hunters' hill by the Rabbit Postern, its antler gate west"),
    dict(id="wieza", model="city_magespire_01", x=-84, z=-260, rot=90, blend=8, special=(14, 14, 0, 0),
         sign=(10, -34), note="the Mage's Spire on the Mage's Rock in the pond, south of the Mage's Bridge's end "
         "(2026-12-16: the Circle behind it shows from the bridge)"),
    dict(id="krag", model="city_magecircle_01", x=-28, z=-300, rot=90, blend=6,
         sign=(8.6, -20), note="the Spire's Training Circle north-east of the Spire on the rock, a path from the bridge round the Spire"),
    dict(id="sanktuarium", model="city_sanctuary_01", x=-140, z=-168, rot=270, blend=8,
         sign=(12.5, -33), note="the Dawn Garden on the pond's south-west shore, its stairs east to the shore lane"),
    dict(id="lecznica", model="city_infirmary_01", x=-120, z=116, rot=180, blend=8,
         sign=(19.5, -19), note="the Infirmary on the edge of the upper town, its stairs down to the lower town"),
    dict(id="stol", model="city_wartable_01", x=140, z=88, rot=0, blend=6, noSign=True,
         note="the War Table on the market by the spawn, its stairs north to the spawn"),
    dict(id="plac", model="city_pathsquare_01", x=-236, z=-60, rot=180, blend=8, y=15,
         note="the Square of the Four Paths at the foot of the castle, its stairs south down to the lower town"),
    dict(id="tablica", model="city_huntboard_01", x=176, z=-36, rot=0, blend=4, y=3.6, props=["questboard"],
         moved=dict(x=163),  # owner 2026-12-27: the Huntmaster's hides stood on the way north off the Rynek
         noSign=True, note="the Board under the Antlers on the north side of the market"),
    # 2026-12-17 (owner: "Mistrz Portali Teodor powinien być na głównym dziedzińcu"; the Rynek "przestrzenny i pusty"):
    # the Ring of the Waystones with Teodor moves from the Merchants' Gate to the Rynek's east side, its stairs west
    dict(id="kamienie", model="city_waystones_01", x=234, z=16, rot=90, blend=6, moved=dict(rot=135),
         sign=(11.5, -18.5), note="the Ring of the Waystones on the Rynek north-east of the fountain, its stairs to it"),
    dict(id="hala", model="city_clothhall_01", x=20, z=-8, rot=270, blend=6, special=(58, 22, 0, 0), **{"raise": True},
         note="the Cloth Hall on the Isle, its arcade south to the market of the stalls"),
    dict(id="swiatynia", model="city_cathedral_01", x=-128, z=-12, rot=180, blend=1.5, special=(34, 60, 0, 10.75),
         # R15 audit: Anzelm on the nave floor slab, off the seam at (-5, 26) where he fell to the terrain
         sign=(17, -60), npcs={"brother_anzelm": dict(p=[-6, 26.7, 10], look=[0, 26.7])},
         note="the Cathedral of Dawn on the high bank over the Royal Bridge, its stairs south to Ulica Królewska"),
    dict(id="choragwie", model="city_guildbanners_01", x=-310, z=26, rot=180, blend=6, late=True,
         note="the Courtyard of Banners at the foot of the House of Companies, open south to Ulica Wilcza"),
    # R14: before `gildia`, so its own ground wins where the hall's slope reaches it; Varek leaves the hall (`false`)
    dict(id="gildia", model="city_guildhall_01", x=-336, z=-24, rot=180, blend=8, special=(30, 24, 0, -4.1),
         sign=(11.2, -44), signpost=True, npcs={"guildmaster": False},
         note="the House of Companies on the edge of the upper town, its stairs down to Ulica Wilcza"),
    # 2026-12-22 (R14, owner 100): the Hourglass Scriptorium (miasto.skryptorium v3) north-east of the Square of the Four
    # Paths, its front south to the square's north stairs (Master Eldwin before its door); the Courtyard of Banners
    # (miasto.choragwie v2) at the foot of the House of Companies, east of its stairs, open south to Ulica Wilcza
    # (Guildmaster Varek before its table, the hall's own spot dropped); the Well of Mist (miasto.kapliczka v3)
    # across the Rynek's walk from the Ring of the Waystones, facing it (Ignacy on its step). No generator fallback.
    # `late`: set on the finished lot plan (generate_lots does not see them, the lots in their way are dropped after),
    # so the shared lot RNG and every other house of the city stay as they were.
    dict(id="skryptorium", model="city_scriptorium_01", x=-204, z=-136, rot=180, blend=6, late=True,
         note="the Hourglass Scriptorium by the Square of the Four Paths, its door south to the square"),
    dict(id="kapliczka", model="city_oblivionshrine_01", x=234, z=70, rot=0, blend=4, late=True, moved=dict(x=241, z=77),
         note="the Well of Mist on the Rynek across the walk from the Ring of the Waystones, facing it"),
    # 2026-12-22 (R15, owner 82): the Wagon Station (miasto.stacja-wozow v3, the Wagon Gate) west of the Stable under
    # the Horseshoe, its gate north to Karczemna like the stable's; Zoran (stablemaster) on the plates before its
    # loading ramp (the model's spot, the west half: the model's +X). `late` and `post`: the lots, gardens, fillers and
    # greens stay as they were laid, the ones in its way dropped.
    dict(id="stacja", model="city_wagonstation_01", x=385, z=92, rot=0, blend=6, late=True, post=True,
         note="the Wagon Station beside the Stable under the Horseshoe, its gate north to Karczemna"),
    # 2026-12-22 (R16, owner 100): the Trial Yard of the warriors (miasto.plac-proby v5) on the level of the upper town
    # south-west of the Courtyard of the Iron Oath, its gate east, a walk (POST_STREETS) to Rycerska at the foot of the
    # Courtyard's stairs. NPC-MIEJSCA's terrace (-235, -262) holds Trakt Wawozu and its houses in plan B. No lot in its
    # way; `clip`: the gardens it touches are cut back to it, the scraps dropped.
    dict(id="placProby", model="city_trainingyard_01", x=-400, z=-104, rot=270, blend=6, late=True, post=True,
         clip=True, signpost=True, note="the Trial Yard by the Courtyard of the Iron Oath, its gate east to Rycerska"),
]
MODEL = {m["id"]: m for m in MODELS}
def settle(m):
    geo = GEO[m["model"]]
    ax, az = model_point(m, geo["arrive"][0], geo["arrive"][1])
    m["arrive"] = (ax, az)
    if "y" not in m:
        m["y"] = round(height_at(ax, az) - geo["arrive"][2], 1)
    m["core_poly"] = model_core(m)
    m["box_poly"] = model_box(m)
    m["grid_poly"] = model_grid(m)


for _m in MODELS:
    settle(_m)
MODEL_CORES = unary_union([m["core_poly"] for m in MODELS])
MODEL_GRIDS = unary_union([m["grid_poly"].buffer(m["blend"]) for m in MODELS])


def model_own(m):
    """The cells of a model's grid it shapes itself (nodes not NONE, Logic/TownModels), as one shape on the map."""
    g = GEO[m["model"]]["grid"]
    cells = []
    for j in range(g["ny"]):
        for i in range(g["nx"]):
            if g["h"][j * g["nx"] + i] > -900:
                bx, by = g["x0"] + i * g["step"], g["y0"] + j * g["step"]
                h = g["step"] / 2
                cells.append(model_rect(m, (bx - h, by - h, bx + h, by + h)))
    return unary_union(cells)


# 2026-12-16 (Studio, plan B: bare dark drops east of the Infirmary and the House of Companies): a retaining wall
# gives way only where a model shapes the ground itself (its own grid cells and 2 studs), not over its whole grid
MODEL_OWN = unary_union([model_own(m).buffer(2) for m in MODELS])

# ---------------------------------------------------------------- streets and squares
# kind: main (Cobblestone, 18), lane (Pavement, 10), alley (Ground, 5: paths). Points are polylines.
E_ARRIVE, N_ARRIVE, W_ARRIVE = GATE["east"]["arrive"], GATE["north"]["arrive"], GATE["west"]["arrive"]
S_ARRIVE, SE_ARRIVE = GATE["south"]["arrive"], GATE["southeast"]["arrive"]
STREETS = [
    # east bank
    dict(id="kupiecka", name="Ulica Kupiecka", pts=[E_ARRIVE, (340, 58), (262, 56)], w=18, kind="main"),
    dict(id="turniejowa", name="Turniejowa", pts=[(196, -40), (196, -90), (272, -114)], w=18, kind="main"),
    dict(id="mlynskaWsch", name="Ulica Młyńska", pts=[(160, 130), (120, 190), (84, 240), (70, 256)], w=18,
         kind="main"),
    dict(id="zamkowaWsch", name="Zamkowa", pts=[(110, -40), (84, -96), (48, -150)], w=10, kind="lane"),
    dict(id="polnocna", name="Północna", pts=[(84, -96), (140, -124), (196, -90)], w=10, kind="lane"),
    dict(id="lowiecka", name="Łowiecka", pts=[(262, 130), (266, 200), (268, 250)], w=10, kind="lane"),
    dict(id="spichrzowa", name="Spichrzowa", pts=[(196, 130), (200, 306)], w=10, kind="lane"),
    dict(id="nadwodna", name="Nadwodna", pts=[(120, 190), (190, 230), (266, 220)], w=10, kind="lane"),
    dict(id="bramna", name="Bramna", pts=[(340, 58), (344, -30), (380, -80)], w=10, kind="lane"),
    dict(id="karczemna", name="Karczemna", pts=[(340, 58), (350, 150), (420, 170)], w=10, kind="lane"),
    dict(id="kroliczy", name="Ścieżka Królicza", pts=[(268, 250), (290, 310), SE_ARRIVE], w=5, kind="alley"),
    # upper town
    dict(id="krolewska", name="Ulica Królewska", pts=[(-72, 56), (-130, 56), (-206, 56)], w=18, kind="main"),
    dict(id="nadbrzezna", name="Nadbrzeżna", pts=[(-72, 44), (-70, -40), (-44, -100), (-18, -150)], w=10,
         kind="lane"),
    dict(id="katedralna", name="Katedralna", pts=[(-185, -80), (-66, -80)], w=10, kind="lane"),
    dict(id="zamkowa", name="Ulica Zamkowa", pts=[(-180, 47), (-182, -58)], w=18, kind="main"),
    dict(id="wawozu", name="Trakt Wąwozu", pts=[N_ARRIVE, (-346, -296), (-300, -318), (-222, -340), (-192, -318), (-198, -284),
                                                (-202, -230), (-236, -116)], w=18, kind="main"),
    dict(id="rycerska", name="Rycerska", pts=[(-288, -60), (-320, -88), (-340, -120)], w=10, kind="lane"),
    dict(id="ogrodowa", name="Ogrodowa", pts=[(-18, -150), (-60, -160), (-102, -168)], w=10, kind="lane"),
    dict(id="kowalska", name="Kowalska", pts=[(-192, -318), (-166, -345), (-160, -368)], w=10, kind="lane"),
    # lower town
    dict(id="wilcza", name="Ulica Wilcza", pts=[(-264, 56), (-336, 50), W_ARRIVE], w=18, kind="main"),
    dict(id="gildyjna", name="Gildyjna", pts=[(-336, 50), (-336, 24)], w=10, kind="lane"),
    dict(id="zielarska", name="Zaułek Zielarzy", pts=[(-264, 56), (-262, 120), (-252, 198)], w=10, kind="lane"),
    dict(id="lecznicza", name="Lecznicza", pts=[(-70, 152), (-108, 144), (-160, 180), (-252, 198)], w=10,
         kind="lane"),
    # 2026-12-17 (R08): bends west off the Mill Bridge, past the watermill's yard (Blender -12.5 = x -8.5)
    dict(id="mlynska", name="Ulica Młyńska", pts=[(-2, 264), (-20, 278), (-40, 340), S_ARRIVE], w=18, kind="main"),
    dict(id="dolna", name="Dolna", pts=[(-40, 340), (-160, 330), (-290, 300)], w=10, kind="lane"),
    dict(id="sadowa", name="Sadowa", pts=[(-160, 180), (-160, 330)], w=10, kind="lane"),
    dict(id="podmurna", name="Podmurna", pts=[(-336, 50), (-380, 140), (-330, 250)], w=10, kind="lane"),
    dict(id="nadrzeczna", name="Nadrzeczna", pts=[(-70, 152), (-30, 230), (-2, 264)], w=10, kind="lane"),
    # the Mage's Rock (2026-12-16): paths from the Mage's Bridge to the Spire's stairs and round it to the Circle
    dict(id="sciezkaIglicy", name="Ścieżka Iglicy", pts=[(-119, -284), (-122, -272), (-119, -262)], w=5,
         kind="alley"),
    dict(id="sciezkaKregu", name="Ścieżka Kręgu", pts=[(-119, -284), (-104, -294), (-62, -295), (-49, -300)], w=5,
         kind="alley"),
    # 2026-12-17 (owner: grass before the stairs, paths that lead nowhere): short walks from each model's entrance
    # (its `arrive` point) to the nearest paved way, and the Square of Four Paths' south stairs down to Sadowa's row
    dict(id="dojscieStajni", name="Dojście", pts=[(427, 92), (427, 72)], w=6, kind="alley"),
    dict(id="dojscieMlyna", name="Dojście", pts=[(2, 307), (-10, 310), (-19, 300)], w=6, kind="alley"),
    dict(id="dojscieKarczmy", name="Dojście", pts=[(300, 75), (300, 63)], w=7, kind="alley"),
    dict(id="dojscieLozy", name="Dojście", pts=[(277, 253), (268, 250)], w=6, kind="alley"),
    dict(id="dojscieDonzonu", name="Dojście", pts=[(-340, -128), (-337, -119)], w=7, kind="alley"),
    dict(id="schodyPlacu", name="Schody Placu", pts=[(-236, 4), (-236, 41), (-268, 44)], w=7, kind="alley"),
]
STREET = {s["id"]: s for s in STREETS}
# 2026-12-22 (R16): walks to the `post` models, exported with the streets but laid after the lots, gardens, fillers and
# greens (the ones in their way cut or dropped by extras.py), so the rest of the city stays as it was
POST_STREETS = [
    dict(id="dojsciePlacuProby", name="Dojście", pts=[(-376, -104), (-360, -108), (-340, -119)], w=7, kind="alley"),
    # 2026-12-24 (the game's shots: the Western Ramp ended in a lawn): Koszarowa, from its top past the House of
    # Companies to Rycerska, with town houses (INFILL_LINES)
    dict(id="koszarowa", name="Koszarowa", pts=[(-412, -28), (-410, -54), (-398, -70), (-352, -71.5), (-311, -80)], w=6,
         kind="lane"),
]

# Bridges (generator decks until the Blender bridges come): y1 / y2 = deck height at the local -Z / +Z end (west /
# east for rot 90). Lengths, widths and abutment heights of WPISY.md (Kupiecki 18 wide by the spawn, UKLAD §6).
BRIDGES = [
    dict(id="mostKrolewski", name="Most Królewski", kind="stone", x=-44, z=56, rot=90, len=56, w=14, y1=14, y2=4),
    dict(id="mostKupiecki", name="Most Kupiecki", kind="stone", x=84, z=56, rot=90, len=44, w=18, y1=4, y2=3),
    dict(id="mostZamkowy", name="Most Zamkowy", kind="stone", x=15, z=-150, rot=90, len=66, w=12, y1=14, y2=4),
    dict(id="mostMlynski", name="Most Młyński", kind="wood", x=34, z=260, rot=96, len=72, w=16, y1=5, y2=3),
    dict(id="mostSukienniczy", name="Most Sukienniczy", kind="stone", x=74, z=-66, rot=90, len=44, w=18, y1=4,
         y2=3),
    dict(id="mostMaga", name="Most Maga", kind="stone", x=-152, z=-284, rot=90, len=66, w=14, y1=14, y2=22),
]

SQUARES = [
    dict(id="rynek", name="Rynek", poly=[(106, -40), (262, -40), (262, 130), (106, 130)], mat="Cobblestone"),
    dict(id="targ", name="Targ na Wyspie",
         poly=_clean([(-26, 42), (66, 42), (66, 120), (44, 150), (-4, 150), (-26, 120)], _WET.buffer(1)),
         mat="Cobblestone"),
    # 2026-12-16 (Studio, plan B: the Cloth Hall's arcades looked on a strip of grass with a fence): a paved quay walk
    # along both long sides of the hall, from its walls to the quays' parapets
    dict(id="bulwarZachodni", name="Bulwar Sukienniczy Zachodni",
         poly=_clean([(-40, -62), (0.5, -62), (0.5, 42), (-40, 42)], _WET.buffer(1)), mat="Cobblestone"),
    dict(id="bulwarWschodni", name="Bulwar Sukienniczy Wschodni",
         poly=_clean([(39.5, -62), (80, -62), (80, 42), (39.5, 42)], _WET.buffer(1)), mat="Cobblestone"),
    # 2026-12-17 (owner: "przy wejściu do Sukiennic nie ma wejścia, jest trawnik"; the back door led to nothing): the
    # hall's south arcade opens on paving down to the market, its north door on a paved tip of the Isle and the
    # Cloth Bridge to Zamkowa on the east bank
    dict(id="placSukienniczy", name="Plac Sukienniczy",
         poly=_clean([(-40, 26), (80, 26), (80, 46), (-40, 46)], _WET.buffer(1)), mat="Cobblestone"),
    dict(id="cyplSukienniczy", name="Cypel Sukienniczy",
         poly=_clean([(-50, -120), (90, -120), (90, -54), (-50, -54)], _WET.buffer(1)), mat="Cobblestone"),
    dict(id="placKatedralny", name="Plac Katedralny", poly=[(-160, 40), (-74, 40), (-74, 72), (-160, 72)],
         mat="Cobblestone"),
    dict(id="placCzempionow", name="Plac Czempionów",
         poly=[(213, -268), (302, -268), (296, -280), (285, -298), (246, -313), (213, -313)], mat="Cobblestone"),
    dict(id="placBramyWschodniej", name="Plac Bramy Kupieckiej",
         poly=[(400, 50), (440, 50), (440, 74), (400, 74)], mat="Cobblestone"),
    dict(id="placBramyWawozu", name="Plac Bramy Wąwozu",
         poly=[(-388, -290), (-354, -290), (-354, -258), (-388, -258)], mat="Cobblestone"),
    dict(id="placBramyWilczej", name="Plac Bramy Wilczej",
         poly=[(-436, 28), (-404, 28), (-404, 56), (-436, 56)], mat="Cobblestone"),
    dict(id="placBramyMlynskiej", name="Plac Bramy Młyńskiej",
         poly=[(-74, 404), (-42, 404), (-42, 432), (-74, 432)], mat="Cobblestone"),
]

# ---------------------------------------------------------------- special buildings (generator)
# The model-backed specials stand inside their model (MODELS `special`); the rest are the generator's.
# R12 (2026-12-22): the granary and the guardhouse are models now (MODELS `spichlerz`, `wartownia`)
SPECIALS = []
_KINDS = dict(kuznia="forge", donzon="keep", arena="arena", karczma="tavern", apteka="apothecary",
              loza="hunterLodge", wieza="mageTower", hala="marketHall", swiatynia="temple", gildia="guildHall",
              ratusz="townHall", stajnia="stable", zbrojownia="workshop", mlyn="watermill",
              wartownia="guardhouse", spichlerz="granary")
for _m in MODELS:
    sp = _m.get("special")
    if sp:
        w, d, sx, sz = sp
        cx, cz = model_point(_m, sx, sz)
        _m["specialRect"] = dict(x=round(cx, 1), z=round(cz, 1), w=w, d=d)
        SPECIALS.append(dict(id=_m["id"], kind=_KINDS[_m["id"]], name=_m["id"], x=round(cx, 1), z=round(cz, 1), w=w,
                             d=d, rot=_m["rot"]))

# Market of the Isle (R06 follow-up, 2026-12-16; the stall renders of art/zespol/miasto/stragany v03_b): the stalls stand
# dense in a herringbone south of the Cloth Hall's arcade. A main aisle runs from the arcade (x 20) south, a lane runs
# along each quay; the inner rows' counters face the main aisle, the outer rows' the lanes, every stall turned 30 deg
# north (the counters look up the aisles to the hall and the bridges). The way between the two bridges (z 56) and a
# cross passage (z 108) stay open. Kinds: Data/Kit.stallKind (bread, cloth, pottery, fish, herbs, general); the
# merchant and the backpacker keep their stalls as NPCs in front of the counter.
STALL_W, STALL_D = 10, 5
# 2026-12-17 (owner: "4 kolumny, mało miejsca, zrób 3 żeby były ścieżki"): three rows with two wide aisles, the middle
# row starts lower so a small square stays open before the Cloth Hall's arcade (x 20, z 64..83)
MARKET_AISLE = dict(x=20, half=6, z0=40, z1=134)  # kept for the hall's axis; the walkways are MARKET_WAYS
MARKET_CROSS = dict(z=113, half=3.5)  # the cross passage, both aisles to both lanes
MARKET_BRIDGES = dict(z=56, half=8)  # the way across the Isle between the Royal and the Merchants' Bridge
# the walkways of the market as segments (a, b, width), exported as city.marketWays (tests/town.spec keeps every stall
# and prop off them and walks them from the spawn)
MARKET_WAYS = [
    dict(id="aisleWest", a=(7, 64), b=(7, 134), w=12),
    dict(id="aisleEast", a=(33, 64), b=(33, 134), w=12),
    dict(id="front", a=(12, 72), b=(28, 72), w=14),  # the open square before the arcade
    dict(id="cross", a=(-14, MARKET_CROSS["z"]), b=(54, MARKET_CROSS["z"]), w=MARKET_CROSS["half"] * 2),
    dict(id="bridges", a=(-16, MARKET_BRIDGES["z"]), b=(62, MARKET_BRIDGES["z"]), w=MARKET_BRIDGES["half"] * 2),
]
_STALL_ROWS = [
    # (x of the row's middle, rots, z of its stalls); rot 300 = counter east, 60 = counter west (turned 30 deg north)
    (-6, [300], [74, 88, 102, 124, 138]),  # west row: counters east to the west aisle
    (20, [60, 300, 60], [88, 102, 124]),  # middle row: counters to both aisles in turn
    (46, [60], [74, 88, 102, 124, 138]),  # east row: counters west to the east aisle
]
_STALL_KINDS = {
    # (row, index) -> id; the merchant and the backpacker at the heads of the outer rows by the bridge way
    (0, 0): "stall_merchant", (2, 0): "stall_backpacker",
    (0, 1): "stall_bread", (0, 2): "stall_cloth", (0, 3): "stall_fish", (0, 4): "stall_herbs",
    (2, 1): "stall_pottery", (2, 2): "stall_general", (2, 3): "stall_bread_2", (2, 4): "stall_cloth_2",
    (1, 0): "stall_fish_2", (1, 1): "stall_herbs_2", (1, 2): "stall_pottery_2",
}
_STALL_COLOR = dict(merchant="#C8402E", backpacker="#2F6FB0", bread="#E0A030", cloth="#8E3E9E", pottery="#D06A2E",
                    fish="#2E9E7E", herbs="#5E8E3E", general="#A8843A")
STALLS = []
for _ri, (_rx, _rots, _zs) in enumerate(_STALL_ROWS):
    for _i, _z in enumerate(_zs):
        _id = _STALL_KINDS[(_ri, _i)]
        _kind = _id.split("_")[1]
        _st = dict(id=_id, x=_rx, z=_z, rot=_rots[_i % len(_rots)], color=_STALL_COLOR[_kind])
        if _kind in ("merchant", "backpacker"):
            _st["npc"] = _kind
        STALLS.append(_st)
STALL = {s["id"]: s for s in STALLS}
# 2026-12-24: the south-east stall stood against the Isle's quay wall (diagonal there): its back along the wall, 7 off
STALL["stall_cloth_2"].update(x=45, z=136.5, rot=46)


def stall_front(st, dist=6.0):
    """The spot `dist` studs before a stall's counter (its NPC's place) and the facing (the stall's rot)."""
    fx, fz = front_of(st["rot"])
    return (round(st["x"] + fx * dist, 1), round(st["z"] + fz * dist, 1), st["rot"])


# The market props (Logic/TownGen/Props.marketProp, Data/Kit "prop:market<Kind>"): footprint w (local X) x d (local Z)
# as Props.MARKET (tests/town.spec compares), front local -Z. On the quay sides of the lanes and in the market's
# corners, off the aisles, the cross passage, the bridge way and the stalls.
MARKET_SIZE = dict(Cart=(10.5, 4.4), Barrels=(6, 4.4), Crates=(5.7, 3.5), AppleBasket=(3.5, 2.7),
                   BasketRack=(4.5, 2.6), PriceBoard=(2.6, 1.7), Well=(10, 6), Table=(7.8, 6.3))
MARKET = [
    dict(kind="Well", x=20, z=140, rot=0),  # the market well closing the main aisle in the south
    dict(kind="AppleBasket", x=7, z=143, rot=30),  # beside the well
    dict(kind="BasketRack", x=33, z=143, rot=330),
    dict(kind="Barrels", x=-20, z=74, rot=90),  # along the west quay
    dict(kind="Crates", x=-20, z=86, rot=90),
    dict(kind="Cart", x=-20, z=98, rot=90),
    dict(kind="Crates", x=-20, z=117, rot=90),
    dict(kind="Barrels", x=60, z=74, rot=270),  # along the east quay
    dict(kind="Crates", x=60, z=86, rot=270),
    dict(kind="Table", x=59, z=98, rot=270),  # the roofed table
    dict(kind="BasketRack", x=58, z=117, rot=270),
    dict(kind="PriceBoard", x=-6, z=66.5, rot=0),  # price boards at the heads of the outer rows, by the bridge way
    dict(kind="PriceBoard", x=46, z=66.5, rot=0),
    dict(kind="AppleBasket", x=-13, z=66.5, rot=0),
]


def market_poly(m, pad=0.0):
    w, d = MARKET_SIZE[m["kind"]]
    return rect_poly(m["x"], m["z"], w + pad, d + pad, m["rot"])


# NPC spots of the plan (x, z, facing) and the building / stall they belong to. The NPCs of the whole Blender
# buildings come from the models (Data/Town applies them), the side quest givers are in Data/Town/npcExtra.
_eo = GATE["east"]["out"]
_et = (-_eo[1], _eo[0])
NPCS = {
    "merchant": stall_front(STALL["stall_merchant"]),
    "backpacker": stall_front(STALL["stall_backpacker"]),
    "guard1": (round(E_ARRIVE[0] + _et[0] * 16), round(E_ARRIVE[1] + _et[1] * 16), GATE["east"]["rot"]),
    "guard2": (round(E_ARRIVE[0] - _et[0] * 16), round(E_ARRIVE[1] - _et[1] * 16), GATE["east"]["rot"]),
}
NPC_AT = {"merchant": "stall_merchant", "backpacker": "stall_backpacker"}
# Master Eldwin (the oblivion scrolls; 2026-12-16 in the Cathedral of Dawn nave, opposite Brother Anzelm):
# 2026-12-17 (owner: the purple circle by the Mage's Spire stands empty): Eldwin, the teacher of the paths (his
# colours are the circle's violet), moves to the Training Circle, just before its rune ring, facing the way in.
# 2026-12-22 (R14): Eldwin before the Hourglass Scriptorium by the Square of the Four Paths (its model's spot)
_tx, _tz = model_point(MODEL["skryptorium"], -0.2, -9.0)
NPCS["teacher"] = (round(_tx, 1), round(_tz, 1), 180)
NPC_AT["teacher"] = "skryptorium"
# R32: turned 18 degrees north, the Cloth Hall in the middle of the first view, not the far end of the bridge
SPAWN = (130, 56, 72)  # on the market by the Merchants' Bridge, facing the Isle and the Cloth Hall

# The Forge's water wheel (R06 follow-up): against the west quay wall (rw132, top 16.5) below the forge's terrace by
# the Water Gate, its axle (local X, rot 14 = the wall's normal) into the wall, the foot 1 under the water, the top 2
# under the terrace. Props.waterWheel builds it; the wall face stands at local x -3.8.
FORGE_WHEEL = dict(x=-145.5, z=-438.6, rot=14, y=5.5, r=6.5)
# 2026-12-16 (Studio: the wheel stood far from the Forge): a wooden mill race on posts from the Forge's east wall over
# the terrace to the quay, pouring into the chute over the wheel (R22: art gospodarstwo v3; Logic/TownGen/Props forgeRace). a / b = { x, z, trough floor y }
FORGE_RACE = dict(a=(-173.5, -433.0, 20.2), b=(-146.1, -436.0, 13.8), w=2.3)

ARENA = dict(x=260, z=-200, half=40, stands=14, exit=(275, -108), duel=((235, -200), (285, -200)))
SELECT_CAMERA = dict(eye=(240, 70, 170), look=(-60, 14, -20))

# 2026-12-16: boulders in the pond round the Mage's Rock (Logic/TownGen/Props boulder): x, z, size; off the Mage's
# Bridge and the inflow
def _boulders():
    out = []
    ring = list(ROCK_POLY.exterior.coords)[:-1]
    per = ROCK_POLY.exterior.length
    rr = random.Random(9)
    for k in range(11):
        pt = ROCK_POLY.exterior.interpolate(per * (k + rr.random() * 0.5) / 11)
        c = ROCK_POLY.centroid
        dx, dz = pt.x - c.x, pt.y - c.y
        ln = math.hypot(dx, dz)
        off = rr.uniform(2.5, 6.5)
        x, z = pt.x + dx / ln * off, pt.y + dz / ln * off
        if abs(z + 284) < 12 and x < -100 or math.hypot(x + 100, z + 350) < 30 or not LAKE_POLY.buffer(-4).contains(
                Point(x, z)):
            continue
        out.append((round(x, 1), round(z, 1), round(rr.uniform(2.2, 4.2), 1)))
    return out


MAGE_BOULDERS = _boulders()

FOUNTAIN = (196, 56)  # 2026-12-25: where the ways cross (was 176, 20); R09: the Founder's Monument stands here (MODELS `pomnik`); the generator's fountain is its fallback
WELLS = [(300, 180), (-300, 110), (-200, 260), (-380, -110), (104, 292), (238, 100)]
# 2026-12-22 (R16): the well of the upper town's west stood where the Trial Yard's gate is now: exported beside its walk
# (the gardens, fillers and greens are still laid round the old place, so the rest of the city stays)
WELLS_MOVED = {(-380, -110): (-362, -131), (238, 100): (249, 92)}  # 2026-12-25: off the way to Łowiecka

# 2026-12-16 (Studio, plan B: the Rynek was a bare plain of sand before the spawn): its paving in three tones (the
# square's grey cobbles, a light walk from the Merchants' Bridge to Ulica Kupiecka and up to Turniejowa and Młyńska;
# R09: the slabs round the fountain went, the Founder's Monument brings its own paving disc), read by TownTerrain.materialAt before the squares; and its furniture (PLAZA): trees in
# stone planters, benches, a cart with barrels and crates, a well (WELLS), off the walks.
# 2026-12-24 (night tests in the game): Limestone reads as beach sand in Studio: the walks, the market and the
# cathedral's and the Champions' squares are cobbled like the rest (the walks stay listed: the furniture keeps off them).
# the walks as they were before the roundabout (2026-12-25): the houses, gardens, fillers and greens are still laid round
# them and round the Monument's old spot, so the rest of the city stays; the export takes finish()
PAVING = [
    dict(mat="Pavement", pts=[(106, 56), (262, 56)], w=12),
    dict(mat="Pavement", pts=[(196, -40), (204, -26), (204, 56), (160, 130)], w=10),
]
RONDO_PAVING = [
    # R26: the walks in the lanes' flagstones, so the square reads as ways and quarters. 2026-12-25 (the owner: "the
    # fountain in the very middle of the ways, a roundabout with clean joints"): the Monument stands on the crossing of
    # the Merchants' Bridge - Kupiecka and Turniejowa - Spichrzowa, a round of paving about it and the ways from the
    # round like spokes; the stone drawing over them is art rynek-podloga (the same ways: build.py ARMS)
    dict(mat="Pavement", pts=[(106, 56), (274, 56)], w=12),
    dict(mat="Pavement", pts=[(196, -40), (196, 130)], w=10),
    dict(mat="Pavement", pts=[(132, -8), (196, 56)], w=8),  # the pawnshop
    dict(mat="Pavement", pts=[(223, 29), (196, 56)], w=8),  # the Ring of the Waystones
    dict(mat="Pavement", pts=[(262, 130), (246, 106), (196, 56)], w=8),  # Ulica Łowiecka
    dict(mat="Pavement", pts=[(196, 56), (160, 92), (160, 130)], w=8),  # Ulica Młyńska
    dict(mat="Pavement", poly=[(round(FOUNTAIN[0] + 31 * math.cos(k * math.pi / 18), 1),
                                round(FOUNTAIN[1] + 31 * math.sin(k * math.pi / 18), 1)) for k in range(36)]),
    # R43 (the critic: "the mountain stands on a lawn like a cone"): burnt earth round the Great Forge's rock, under its
    # scree (Logic/TownSlopes.SCREE)
    dict(mat="Ground", poly=[(-268, -446), (-250, -452), (-222, -449), (-190, -453), (-172, -444), (-168, -420), (-172, -398),
                             (-166, -380), (-174, -364), (-186, -357), (-254, -357), (-266, -368), (-263, -384), (-271, -402),
                             (-265, -424)]),
]


def finish():
    """After the lots, gardens, fillers and greens are laid (export.py): the models with `moved` go to their new spots
    and the Rynek takes the walks of its roundabout."""
    PAVING[:] = RONDO_PAVING
    for m in MODELS:
        if "moved" in m:
            m.update(m.pop("moved"))
            settle(m)


# 2026-12-24 (the critic's review): cobbles right up to the gates' passages and the first steps of the big buildings,
# where the streets ended in grass or a dirt alley; exported after the paving, laid over everything (the lots and
# gardens do not know them: tests/townterrain.spec checks that no lamp, house or bench stands on them).
APPROACHES = [
    dict(mat="Cobblestone", w=w, pts=pts) for w, pts in [
        (22, [(436, 62), (466, 60)]),  # Brama Kupiecka
        (22, [(-376, -276), (-408, -288.4)]),  # Brama Wąwozu
        (22, [(-426, 40), (-459, 44.2)]),  # Brama Wilcza
        (20, [(-57, 428), (-62.5, 460)]),  # Brama Młyńska
        (9, [(268, 250), (290, 310), (332, 313), (357, 337)]),  # Furtka Królicza
        (11, [(-217.5, -331), (-216, -338)]),  # the Great Forge's stairs
        (12, [(424, 92), (424.5, 66)]),  # the stable
        (10, [(2, 307), (-10, 310), (-22, 299)]),  # the mill
        (13, [(300, 74), (300, 60)]),  # the inn
        (13, [(278, 253), (266, 249)]),  # the Hunters' Lodge
        (18, [(-310, 35), (-310.6, 48)]),  # the Company's banners
        (10, [(-204, -125), (-206, -112), (-221, -112)]),  # the scriptorium
        (14, [(385, 78), (385.5, 62)]),  # the wagon station
        (11, [(-374, -104), (-360, -108), (-340, -119)]),  # the Trial Yard
        (16, [(-199, -60), (-189, -60)]),  # the Square of Four Paths: east, north, west, south
        (16, [(-236, -97), (-236, -118)]),
        (16, [(-283, -60), (-291, -62)]),
        (12, [(-236, 4), (-236, 41), (-268, 48)]),
        (11, [(133, -132), (133, -120)]),  # the Hall of Fame
        (16, [(-182, -60), (-182, -79)]),  # Zamkowa turns into Katedralna (owner 2026-12-27: grass between them)
    ]
] + [
    dict(mat="Pavement", w=10, pts=[(-68, -80), (-59, -78)]),  # ... and Katedralna meets Nadbrzeżna
] + [
    # the arena's forecourt: from its porch to the street and east of it, where the crowd waits (clears the greens)
    dict(mat="Cobblestone", poly=[(222, -147), (304, -147), (304, -98), (292, -90), (256, -90), (244, -98), (222, -104)],
         court=True),
    # ... and an even trodden road all the way round its walls (owner 2026-12-27; it was a square under an octagon)
    dict(mat="Ground", poly=[(260 + x, -200 + z) for x, z in ((-82, -36), (-36, -82), (36, -82), (82, -36), (82, 36),
                                                             (36, 82), (-36, 82), (-82, 36))], court=True),
    # R26: the barracks' forecourt: from the foot of its stairs to Koszarowa and the Trial Yard's walk
    dict(mat="Cobblestone", poly=[(-366, -129.5), (-315, -129.5), (-315, -125.5), (-331, -117), (-338, -112), (-362, -112)],
         court=True),
    # R28: the Great Forge's yard, from its porch to the street's bend (a flat lawn before)
    dict(mat="Cobblestone", poly=[(-262, -356), (-178, -356), (-178, -342), (-206, -333), (-236, -342), (-262, -335)],
         court=True),
    # R32: cobbles to the parapet along the Rynek's river side (a strip of bright grass between the square and the wall)
    dict(mat="Cobblestone", poly=[(99.5, -41), (107, -41), (107, 48), (99.5, 48)], pavement=True),
    dict(mat="Cobblestone", poly=[(99.5, 64), (107, 64), (107, 121), (103, 121), (99.5, 112)], pavement=True),
    # R32: the paved foot of the cathedral's terrace wall, for its trees and benches
    dict(mat="Cobblestone", poly=[(-89, -52), (-80, -52), (-80, 10), (-89, 10)], court=True),
    # Kupiecka's pavements, 4 studs either side of the street between the houses' fronts
    dict(mat="Cobblestone", poly=[(262, 43), (340.4, 45), (433.7, 50), (432.3, 76), (339.6, 71), (262, 69)], pavement=True),
]
# kind: planter (a stone planter with a tree), bench (facing rot), Cart / Barrels / Crates (Data/Kit prop:market<Kind>)
PLAZA = [
    # R09: the three benches round the fountain went (on the Founder's Monument's axes, before its stairs; it has
    # eight benches of its own)
    # 2026-12-25: round the roundabout, between its ways (r 37)
    dict(kind="planter", x=210.2, z=21.8), dict(kind="planter", x=230.2, z=41.8), dict(kind="planter", x=181.8, z=21.8),
    dict(kind="planter", x=161.8, z=41.8), dict(kind="planter", x=161.8, z=70.2),
    dict(kind="planter", x=256, z=-8),
    dict(kind="Cart", x=259, z=88, rot=90), dict(kind="Barrels", x=258, z=96, rot=0),
    dict(kind="Crates", x=255, z=100, rot=0),
    # 2026-12-24 (the critic: "a bare plain"): the inn's roofed tables and hucksters' goods in the south-east quarter,
    # a carter's corner by the river in the south-west
    # (R26: the tables went, the inn's garden stands there: Logic/TownFurniture.SCENES)
    dict(kind="BasketRack", x=205, z=115, rot=30), dict(kind="PriceBoard", x=212, z=84, rot=0),
    # R44 (the critic: "the quay is bare cobbles"): the barge's load ashore by the crane, from the south-west corner
    dict(kind="Cart", x=117, z=9, rot=75),
    dict(kind="Barrels", x=110, z=3, rot=90),
    # 2026-12-24 (the critic: the arena stood in a meadow of ball bushes): its forecourt: two rows of the four classes'
    # flags to the porch with fire bowls at their ends, hucksters and benches for the crowd on the east side
    dict(kind="FlagWarrior", x=-355.5, z=-125.5), dict(kind="FlagWarrior", x=-320, z=-124.5),
    dict(kind="Brazier", x=-349, z=-125.5),
    dict(kind="FlagWarrior", x=243, z=-117), dict(kind="FlagMage", x=277, z=-117),
    dict(kind="FlagHunter", x=233, z=-117), dict(kind="FlagCleric", x=287, z=-117),
    dict(kind="Brazier", x=250, z=-119), dict(kind="Brazier", x=270, z=-119),
    dict(kind="Cart", x=296, z=-108, rot=90), dict(kind="Barrels", x=297, z=-117, rot=0),
    dict(kind="AppleBasket", x=291, z=-103, rot=20),
    dict(kind="bench", x=268, z=-93, rot=0),
    dict(kind="planter", x=298, z=-133), dict(kind="planter", x=228, z=-133),
    # R32: along the foot of the cathedral's terrace wall, between its banners
    dict(kind="planter", x=-83.5, z=-28), dict(kind="planter", x=-83.5, z=0),
    dict(kind="bench", x=-85, z=-14, rot=270),
]
# 2026-12-23 (miasto R20, art/zespol/miasto/cmentarz v5): the graveyard takes the whole free ground by the cathedral, a
# concave plot with an arm north between the houses; its gate stands in the middle of the edge on Katedralna. The lots,
# gardens, fillers and greens are laid round CEMETERY_LAID (the plot before) and the ones in its way are dropped or cut
# after (_CLIP_ZONE), so the shared RNG keeps the rest of the city.
CEMETERY_LAID = [(-172, -132), (-100, -132), (-100, -92), (-172, -92)]
CEMETERY = [(-182, -87.6), (-73, -87.6), (-73, -129.5), (-90, -129.5), (-90, -157.7), (-103.4, -157.7),
            (-103.4, -131.4), (-182, -131.4)]
# its gravel (exported with the paving; the terrain draws 4-stud columns, so a path narrower than 4 is drawn 4 wide).
# The gate stays on Katedralna's side; the grounds under the raven, the oak and at the end of the urns' walk are round.
_GRAVE_PATHS = [
    (6.4, [(-127.5, -87.6), (-127.2, -97.5), (-127.5, -108.5)]),  # the gate to the raven
    (4.4, [(-121.5, -114.5), (-113.5, -112.9), (-103.5, -112.7), (-95.5, -113.8), (-88.3, -113.7)]),  # the mausoleum
    (4, [(-133.5, -113.9), (-142.5, -114.5), (-153.5, -112.7), (-163.5, -113.5), (-173, -118.5)]),  # the crypt
    (4, [(-97.5, -114.5), (-96.7, -122.5), (-97.3, -133.5), (-96.7, -149.5)]),  # the urns' walk
    (4, [(-130.5, -100), (-137.5, -99.6), (-143.5, -100.9), (-149.5, -102.3)]),  # through the old quarter
    (4, [(-159.3, -102.1), (-165.5, -100.3), (-172.1, -102.5), (-174.7, -108.9), (-173.3, -115.5)]),  # oak to crypt
    (4, [(-124.5, -95.2), (-113.5, -95.1), (-99.5, -95.3), (-94.1, -97.3), (-93.1, -102.5), (-89.3, -104.9),
         (-85.3, -104.3), (-83.5, -101.9), (-83.5, -99.3)]),  # the tidy rows to the family's plot
]
_GRAVE_ROUNDS = [(-127.5, -114, 7), (-96.7, -151.3, 3.2), (-154.5, -103, 5.2)]
CEMETERY_PAVING = [dict(mat="Ground", pts=pts, w=w) for w, pts in _GRAVE_PATHS] + [
    dict(mat="Ground", poly=[(round(x + r * math.cos(k * math.pi / 6), 1), round(z + r * math.sin(k * math.pi / 6), 1))
                             for k in range(12)]) for x, z, r in _GRAVE_ROUNDS]

# ---------------------------------------------------------------- districts (lot styles)
DISTRICTS = [
    dict(id="castle", name="Zamek", poly=CASTLE, style="patrician"),
    dict(id="upper", name="Wysoki Brzeg", poly=HB_RAW, style="patrician"),
    dict(id="isle", name="Wyspa", poly=ISLE_RAW, style="burgher"),
    dict(id="market", name="Miasto Kupieckie", poly=[(84, -140), (300, -140), (300, 150), (84, 150)],
         style="burgher"),
    dict(id="lower", name="Dolne Miasto", poly=[(-490, 0), (-200, 0), (-200, 128), (-38, 128), (-30, 230),
                                                 (-490, 230)], style="craft"),
    dict(id="meadow", name="Łęgi", poly=[(-490, -600), (600, -600), (600, 600), (-490, 600)], style="cottage"),
]
_district_polys = [(d, Polygon(d["poly"])) for d in DISTRICTS]


def district_of(x, z):
    p = Point(x, z)
    for d, poly in _district_polys:
        if poly.contains(p):
            return d
    return DISTRICTS[-1]


# ---------------------------------------------------------------- footprint helpers
def rect_poly(x, z, w, d, rot):
    """Footprint polygon: w along local X, d along local Z, rotated by rot (deg, game convention)."""
    r = math.radians(rot)
    c, s = math.cos(r), math.sin(r)
    pts = []
    for lx, lz in [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]:
        pts.append((x + lx * c + lz * s, z - lx * s + lz * c))
    return Polygon(pts)


def street_poly(st, extra=0.0):
    return LineString(st["pts"]).buffer(st["w"] / 2 + extra, cap_style=2, join_style=2)


def door_of(b):
    fx, fz = front_of(b["rot"])
    return (b["x"] + fx * (b["d"] / 2 + 1.5), b["z"] + fz * (b["d"] / 2 + 1.5))


def bridge_poly(b, pad=0.0):
    return rect_poly(b["x"], b["z"], b["w"] + pad, b["len"] + pad, b["rot"])


BRIDGE_ZONE = unary_union([bridge_poly(b, 4) for b in BRIDGES])

# ---------------------------------------------------------------- lot generation along streets
# Sparse outskirts (R06 part budget, docs/DECYZJE.md): in the meadow district (orchards, fields and gardens inside the
# walls) only every other free plot gets a cottage; the isle, the market, the upper and the lower town stay dense.
SPARSE_SKIP = 0.6


def _blockers():
    out = []
    for st in STREETS:
        out.append(street_poly(st, 1.5))
    for sq in SQUARES:
        out.append(Polygon(sq["poly"]).buffer(1.5))
    for sp in SPECIALS:
        if sp["kind"] == "arena":
            o = ARENA["half"] + ARENA["stands"] + 4
            out.append(box(sp["x"] - o, sp["z"] - o, sp["x"] + o, sp["z"] + o))
        else:
            out.append(rect_poly(sp["x"], sp["z"], sp["w"], sp["d"], sp["rot"]).buffer(4))
    for m in MODELS:
        if m.get("late"):
            continue
        out.append(m["box_poly"].buffer(4))
        out.append(m["grid_poly"].buffer(m["blend"] + 6))
    for s in STALLS:
        out.append(Point(s["x"], s["z"]).buffer(9))
    out.append(WATER_POLY.buffer(5))
    out.append(ROCK_POLY.buffer(2))
    out.append(BRIDGE_ZONE)
    for r in RAMPS:
        out.append(LineString([(x, z) for x, z, _ in r["pts"]]).buffer(r["w"] / 2 + 4, cap_style=2))
    for pl in PLATEAUS:
        if pl["edge"] != "soft":
            out.append(Polygon(pl["poly"]).exterior.buffer(4))
    out.append(Polygon(CASTLE).buffer(10))
    for wx, wz in WELLS:
        out.append(Point(wx, wz).buffer(7))
    for k, (x, z, f) in NPCS.items():
        if NPC_AT.get(k) not in LATE_IDS:
            out.append(Point(x, z).buffer(5))
    out.append(Point(SPAWN[0], SPAWN[1]).buffer(8))
    out.append(Polygon(CEMETERY_LAID).buffer(2))
    return unary_union(out)


def generate_lots(seed=2026):
    rng = random.Random(seed)
    blocked = _blockers()
    inner = WALL_POLY.buffer(-16)
    lots, placed = [], []
    lines = []
    for st in STREETS:
        for i in range(len(st["pts"]) - 1):
            lines.append(dict(a=st["pts"][i], b=st["pts"][i + 1], half=st["w"] / 2, sides=(-1, 1), street=st["id"],
                              main=st["kind"] == "main"))
    for sq in SQUARES:
        if sq["id"] not in ("rynek", "targ", "placKatedralny"):
            continue
        poly = Polygon(sq["poly"])
        pts = sq["poly"] + [sq["poly"][0]]
        for i in range(len(pts) - 1):
            (ax, az), (bx, bz) = pts[i], pts[i + 1]
            ln = math.hypot(bx - ax, bz - az)
            if ln < 14:
                continue
            ux, uz = (bx - ax) / ln, (bz - az) / ln
            mx, mz = (ax + bx) / 2, (az + bz) / 2
            outside = 1 if not poly.contains(Point(mx - uz * 3, mz + ux * 3)) else -1
            lines.append(dict(a=(ax, az), b=(bx, bz), half=0.0, sides=(outside,), street=sq["id"], main=True,
                              square=True))
    for ln_ in lines:
        (ax, az), (bx, bz) = ln_["a"], ln_["b"]
        seg_len = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / seg_len, (bz - az) / seg_len
        for side in ln_["sides"]:
            nx, nz = -uz * side, ux * side
            t = 2.0
            while t < seg_len - 6:
                dist = district_of(ax + ux * t + nx * 20, az + uz * t + nz * 20)
                style = dist["style"]
                if ln_.get("square"):
                    style = "burgher" if style != "patrician" else style
                if style == "cottage":
                    w = rng.choice([12, 13, 14, 15, 16])
                    d = rng.choice([12, 13, 14, 15])
                elif style == "craft":
                    w = rng.choice([13, 14, 15, 16, 18])
                    d = rng.choice([15, 16, 18])
                elif style == "patrician":
                    w = rng.choice([15, 16, 18, 20])
                    d = rng.choice([18, 20, 22])
                else:
                    w = rng.choice([12, 13, 14, 15, 16, 17])
                    d = rng.choice([16, 17, 18, 20])
                if t + w > seg_len - 2:
                    break
                off = ln_["half"] + 2.0 + d / 2
                cx = round(ax + ux * (t + w / 2) + nx * off, 1)
                cz = round(az + uz * (t + w / 2) + nz * off, 1)
                rot = rot_for_front(-nx, -nz)
                poly = rect_poly(cx, cz, w, d, rot)
                ok = inner.contains(poly) and not poly.intersects(blocked)
                if ok:
                    for q in placed:
                        if poly.intersection(q).area > 0.05:
                            ok = False
                            break
                if ok:
                    hs = [height_at(px, pz) for px, pz in list(poly.exterior.coords)[:4]] + [height_at(cx, cz)]
                    if max(hs) - min(hs) > (7.0 if style == "patrician" else 5.0):
                        ok = False
                if ok and style == "cottage" and rng.random() < SPARSE_SKIP:
                    t += w + rng.choice([8, 12, 16])
                    continue
                if ok:
                    placed.append(poly)
                    if ln_.get("square"):
                        floors = rng.choice([3, 3, 3, 2])
                    elif style == "burgher":
                        floors = rng.choice([2, 2, 3, 3, 3]) if ln_["main"] else rng.choice([2, 2, 3])
                    elif style == "patrician":
                        floors = rng.choice([2, 3, 3])
                    elif style == "craft":
                        floors = rng.choice([1, 2, 2])
                    else:
                        floors = rng.choice([1, 1, 2])
                    kind = {"burgher": "townhouse", "patrician": "townhouse", "craft": "workshopHouse",
                            "cottage": "cottage"}[style]
                    lots.append(dict(id=f"h{len(lots) + 1:03d}", kind=kind, style=style, x=cx, z=cz, w=w, d=d,
                                     rot=rot, floors=floors, seed=rng.randint(1, 99999), street=ln_["street"],
                                     arcade=bool(ln_.get("square")) and ln_["street"] in ("rynek", "targ")
                                     and rng.random() < 0.5))
                    t += w + (0 if style in ("burgher", "patrician") else rng.choice([0, 2, 4, 6]))
                else:
                    t += 3
    return lots


# 2026-12-22 (R14): the `late` models drop the lots in their way after the plan is laid (box + 2, their grid)
LATE_IDS = {m["id"] for m in MODELS if m.get("late")}
_LATE_ZONE = unary_union([m["box_poly"].buffer(2) for m in MODELS if m.get("late") and not m.get("post")]
                         + [m["grid_poly"] for m in MODELS if m.get("late") and not m.get("post")])
# 2026-12-22 (R15): `post` models (late too) come after the gardens' fillers and greens as well (extras.py lays those
# without them and drops the ones in their way), so the shared filler / green RNG keeps the rest of the city
_POST_ZONE = unary_union([m["box_poly"].buffer(2) for m in MODELS if m.get("post")]
                         + [m["grid_poly"] for m in MODELS if m.get("post")])
# R16: the part of the zone where the gardens are cut back instead of dropped (`clip` models and the POST_STREETS);
# R20: the graveyard's plot too, 2 studs past its wall
_CEMETERY_ZONE = Polygon(CEMETERY).buffer(2, join_style=2)
_CLIP_ZONE = unary_union([m["box_poly"].buffer(2) for m in MODELS if m.get("clip")]
                         + [m["grid_poly"] for m in MODELS if m.get("clip")]
                         + [street_poly(st, 1.5) for st in POST_STREETS] + [_CEMETERY_ZONE])
_POST_ZONE = _POST_ZONE.union(_CLIP_ZONE)
LOTS = [l for l in generate_lots()
        if not rect_poly(l["x"], l["z"], l["w"], l["d"], l["rot"]).intersects(_LATE_ZONE)
        and not rect_poly(l["x"], l["z"], l["w"], l["d"], l["rot"]).intersects(
            _POST_ZONE.difference(_CEMETERY_ZONE))]


# 2026-12-18 (miasto R10): corner lots take the corner house (art miasto.dom-patrycjusza `city_corner_01`, its entrance
# at the foot of a round tower on the front's right corner). A lot of the town (not the cottages of the outskirts) is a
# corner lot when a main street, a lane or a square runs past one of its sides: of three points 7 studs past that
# side (at the front, a quarter in, the middle) the front one and one more stand on it. corner = "R" (the cross street
# on the right of the front, seen from the street: the lot's local -X) or "L" (local +X).
def mark_corners(lots):
    ways = {st["id"]: street_poly(st, 0) for st in STREETS if st["kind"] != "alley"}
    for sq in SQUARES:
        ways[sq["id"]] = Polygon(sq["poly"])
    for lot in lots:
        if lot["style"] == "cottage":
            continue
        r = math.radians(lot["rot"])
        c, s = math.cos(r), math.sin(r)
        for e, side in ((-1, "R"), (1, "L")):
            hits = []
            for lz in (-lot["d"] / 2 + 2, -lot["d"] / 4, 0):
                lx = e * (lot["w"] / 2 + 7)
                p = Point(lot["x"] + lx * c + lz * s, lot["z"] - lx * s + lz * c)
                hits.append(any(k != lot["street"] and poly.contains(p) for k, poly in ways.items()))
            if hits[0] and sum(hits) >= 2:
                lot["corner"] = side
                break


mark_corners(LOTS)

# 2026-12-22 (R15 audit): the corner house's roof reaches past its 14-stud footprint on the neighbour's side too. Where it went
# into the next house, that side of the corner lot is cut on the finished plan: id -> (local x side, studs); the other
# side (the crossing) and the front stay. extras.py and free.py lay the gardens, fillers and greens round LOTS_LAID (the
# lots before the cut), so the shared RNG keeps the rest of the city.
LOT_TRIM = {"h012": (-1, 1.0), "h096": (-1, 0.5)}
LOTS_LAID = [dict(l) for l in LOTS]
# R20: the house in the graveyard's way (h042) goes, the gardens stay as laid round it
LOTS = [l for l in LOTS if not rect_poly(l["x"], l["z"], l["w"], l["d"], l["rot"]).intersects(_CEMETERY_ZONE)]
for _l in LOTS:
    if _l["id"] in LOT_TRIM:
        _side, _cut = LOT_TRIM[_l["id"]]
        _r = math.radians(_l["rot"])
        _l["w"] -= _cut
        _l["x"] = round(_l["x"] - _side * _cut / 2 * math.cos(_r), 2)
        _l["z"] = round(_l["z"] + _side * _cut / 2 * math.sin(_r), 2)

# 2026-12-24 (the critic's review of the game: "the Rynek has no walls, the street behind the main gate looks like a
# village"): town houses close the Rynek's sides and Ulica Kupiecka. Laid on the finished plan with their own RNG: the
# thatched cottages on Kupiecka go, every free front of the lines below takes a burgher house, wall to wall; gardens
# are cut back round them, fillers and greens in their way dropped (_CLIP_ZONE), the rest of the city stays.
INFILL_LINES = [  # a -> b, the houses on the left of the way (x, z axes), half the street's width
    dict(street="rynek", a=(262, -40), b=(262, 130), half=0.0, side=-1),
    dict(street="rynek", a=(262, 130), b=(106, 130), half=0.0, side=-1),
    dict(street="rynek", a=(106, -40), b=(262, -40), half=0.0, side=-1),
    dict(street="kupiecka", a=(262, 56), b=(340, 58), half=9.0, side=-1),
    dict(street="kupiecka", a=(340, 58), b=(433, 63), half=9.0, side=-1),
    dict(street="kupiecka", a=(262, 56), b=(340, 58), half=9.0, side=1),
    dict(street="kupiecka", a=(340, 58), b=(433, 63), half=9.0, side=1),
    # 2026-12-24 (bare lawns round the Barracks and the Square of the Four Paths)
    dict(street="rycerska", a=(-288, -60), b=(-320, -88), half=5.0, side=1),
    dict(street="rycerska", a=(-320, -88), b=(-340, -120), half=5.0, side=1),
    dict(street="rycerska", a=(-288, -60), b=(-320, -88), half=5.0, side=-1),
    dict(street="rycerska", a=(-320, -88), b=(-340, -120), half=5.0, side=-1),
    dict(street="koszarowa", a=(-398, -70), b=(-352, -71.5), half=3.0, side=1),
    dict(street="koszarowa", a=(-398, -70), b=(-352, -71.5), half=3.0, side=-1),
    dict(street="koszarowa", a=(-412, -37), b=(-410, -54), half=4.0, side=1),
    dict(street="koszarowa", a=(-412, -37), b=(-410, -54), half=4.0, side=-1),
    # R26 (the critic: "a meadow with trees, not a street"): cottages and workshops on both sides of Dolna
    dict(street="dolna", a=(-52, 339), b=(-160, 330), half=5.0, side=1, style="village"),
    dict(street="dolna", a=(-52, 339), b=(-160, 330), half=5.0, side=-1, style="village"),
    dict(street="dolna", a=(-160, 330), b=(-290, 300), half=5.0, side=1, style="village"),
    dict(street="dolna", a=(-160, 330), b=(-290, 300), half=5.0, side=-1, style="village"),
    # R28 (the critic: "meadows with trees" inside the East Gate and south of the Rynek): the lanes get their houses
    dict(street="bramna", a=(341, 45), b=(344, -30), half=5.0, side=1, style="village", flat=2.0),
    dict(street="bramna", a=(341, 45), b=(344, -30), half=5.0, side=-1, style="village", flat=2.0),
    dict(street="bramna", a=(344, -30), b=(380, -80), half=5.0, side=1, style="village", flat=2.0),
    dict(street="bramna", a=(344, -30), b=(380, -80), half=5.0, side=-1, style="village", flat=2.0),
    dict(street="karczemna", a=(341, 72), b=(350, 150), half=5.0, side=1, style="village", flat=4.0),
    dict(street="karczemna", a=(341, 72), b=(350, 150), half=5.0, side=-1, style="village", flat=4.0),
    dict(street="karczemna", a=(350, 150), b=(420, 170), half=5.0, side=1, style="village", flat=4.0),
    dict(street="karczemna", a=(350, 150), b=(420, 170), half=5.0, side=-1, style="village", flat=4.0),
    dict(street="lowiecka", a=(262, 132), b=(266, 200), half=5.0, side=1, style="village", flat=4.0),
    dict(street="lowiecka", a=(262, 132), b=(266, 200), half=5.0, side=-1, style="village", flat=4.0),
    dict(street="lowiecka", a=(266, 200), b=(267, 232), half=5.0, side=1, style="village", flat=4.0),
    dict(street="lowiecka", a=(266, 200), b=(267, 232), half=5.0, side=-1, style="village", flat=4.0),
    dict(street="spichrzowa", a=(198, 218), b=(200, 300), half=5.0, side=1, style="village", flat=2.0),
    dict(street="spichrzowa", a=(198, 218), b=(200, 300), half=5.0, side=-1, style="village", flat=2.0),
    # R31 (the critic: "the street ends after two houses, a bare wall on its axis"): on to the Rabbit Postern
    dict(street="lowiecka", a=(269, 252), b=(290, 310), half=4.5, side=1, style="village", flat=5.0),
    dict(street="lowiecka", a=(269, 252), b=(290, 310), half=4.5, side=-1, style="village", flat=5.0),
    dict(street="lowiecka", a=(292, 312), b=(332, 315), half=4.5, side=1, style="village", flat=5.0),
    dict(street="lowiecka", a=(292, 312), b=(332, 315), half=4.5, side=-1, style="village", flat=5.0),
]
INFILL_OUT = {"h001", "h002", "h028", "h032"}


def _infill(lots):
    rng = random.Random(1224)
    blocked = [street_poly(st, 1) for st in STREETS + POST_STREETS] + [WATER_POLY.buffer(4), BRIDGE_ZONE]
    blocked += [Polygon(sq["poly"]).buffer(0.5) for sq in SQUARES]
    blocked += [m["box_poly"].buffer(1.5) for m in MODELS]
    blocked += [Polygon(a["poly"]) if "poly" in a else LineString(a["pts"]).buffer(a["w"] / 2 + 1, cap_style=2)
                for a in APPROACHES if not a.get("pavement")]
    blocked += [Point(x, z).buffer(4) for x, z in WELLS] + [Point(x, z).buffer(4) for x, z, _ in NPCS.values()]
    blocked.append(Point(325, 122).buffer(24))  # the knoll behind the inn (drawn by Logic/TownTerrain, not height_at)
    blocked.append(Point(-257, 289).buffer(5))  # the alchemists' slope over Dolna (a house there stood in the ground)
    blocked.append(Point(298, 174).buffer(17))  # the shooting range (Logic/TownFurniture.SCENES)
    blocked = unary_union(blocked)
    inner = WALL_POLY.buffer(-16)
    placed = [rect_poly(l["x"], l["z"], l["w"], l["d"], l["rot"]) for l in lots]
    out = []
    for ln_ in INFILL_LINES:
        (ax, az), (bx, bz) = ln_["a"], ln_["b"]
        ln = math.hypot(bx - ax, bz - az)
        ux, uz = (bx - ax) / ln, (bz - az) / ln
        nx, nz = -uz * ln_["side"], ux * ln_["side"]
        t = 0.0
        while t < ln - 12:
            done = False
            village = ln_.get("style") == "village"
            style = rng.choice(["cottage", "cottage", "craft"]) if village else "burgher"
            sizes = ([(15, 14), (14, 13), (12, 12)] if style == "cottage" else [(16, 16), (14, 15), (13, 15)]) if village \
                else rng.sample([(16, 18), (15, 17), (14, 17)], 3) + [(13, 16), (12, 15), (12, 13)]
            for w, d in sizes:
                # R29: the village's houses stand a little back and askew, each its own way
                back, turn = (rng.choice([0, 0.8, 1.6, 2.4]), rng.choice([-7, -4, -2, 2, 4, 7])) if village else (0, 0)
                off = ln_["half"] + (3.0 if village else 1.5) + back + d / 2
                x = round(ax + ux * (t + w / 2) + nx * off, 1)
                z = round(az + uz * (t + w / 2) + nz * off, 1)
                rot = (rot_for_front(-nx, -nz) + turn) % 360
                poly = rect_poly(x, z, w, d, rot)
                if t + w > ln or not inner.contains(poly) or poly.intersects(blocked):
                    continue
                if any(poly.intersection(q).area > 0.05 for q in placed):
                    continue
                # the ground within its pad's reach (Logic/LotPads MARGIN and a voxel), not only its corners
                hs = [height_at(px, pz) for px, pz in poly.exterior.coords] + [height_at(x, z)]
                if "flat" in ln_:
                    ring = poly.buffer(7).exterior
                    hs += [height_at(*ring.interpolate(q / 24, True).coords[0]) for q in range(24)]
                if max(hs) - min(hs) > ln_.get("flat", 4):
                    continue
                placed.append(poly)
                out.append(dict(id=f"i{len(out) + 1:03d}",
                                kind=dict(burgher="townhouse", cottage="cottage", craft="workshopHouse")[style],
                                style=style, x=x, z=z, w=w, d=d, rot=rot,
                                floors=rng.choice([1, 2] if village else [3, 3, 3, 2]), seed=rng.randrange(1, 99999), street=ln_["street"],
                                arcade=False))
                t += w + (rng.choice([5, 7, 9]) if village else 0)
                done = True
                break
            if not done:
                t += 1
    return out


LOTS = [l for l in LOTS if l["id"] not in INFILL_OUT]
INFILL = _infill(LOTS)
mark_corners(INFILL)
for _l in INFILL:  # a corner house's roof reaches past the lot on the neighbour's side (LOT_TRIM)
    if _l.get("corner"):
        _side, _r = 1 if _l["corner"] == "R" else -1, math.radians(_l["rot"])
        _l["w"] -= 1
        _l["x"] = round(_l["x"] - _side / 2 * math.cos(_r), 2)
        _l["z"] = round(_l["z"] + _side / 2 * math.sin(_r), 2)
LOTS += INFILL
_INFILL_ZONE = unary_union([rect_poly(l["x"], l["z"], l["w"] + 2, l["d"] + 2, l["rot"]) for l in INFILL])
_CLIP_ZONE = _CLIP_ZONE.union(_INFILL_ZONE).union(
    unary_union([Polygon(p["poly"]).buffer(1) for p in APPROACHES if p.get("court")]))
_POST_ZONE = _POST_ZONE.union(_CLIP_ZONE)



# ---------------------------------------------------------------- quays (miasto R11, 2026-12-22)
# The quay sets of art/zespol/miasto/nabrzeze v7 (owner 100/100; Data/Kit "prop:quay<Part>", Logic/TownGen/Quays): a
# few places along the river in the walls, never on a bridge's end, a street or by an NPC. Each set is the art's
# montage (build.py LAYOUT v7) in the set's frame: local +X along the bank, local -Z towards the water, the origin on
# the water's edge at the water level. Its parts by the bank's height: the pier (its abutment 2.15 over the water) only
# where the bank stands about 3 over it (a step down onto the abutment), the stairs (top step 4 over the water) where it
# stands 3.6..5.2 (the stairs sit bank - 4 over the water). The pier and the stairs reach far into the water (18.6 and
# 12.3): the pier only in the wide channels (40 and more). The quay wall loses its parapet along the set (the bollards
# and the crane stand on its edge) and opens where the stairs and the pier's abutment meet the bank.
QUAY_LAYOUT = dict(  # part: (x along the bank, z (-: water), turn) from the art's montage (lx = -X, lz = Y)
    pier=(-15.0, -10.0, 0), stairs=(2.0, -5.5, 0), barge=(15.0, -6.6, 90), crane=(15.0, 1.6, 0),
    bollards=(27.0, 1.4, 0))
QUAY_SPAN = dict(pier=4.9, stairs=5.1, barge=7.0, crane=2.9, bollards=5.2)  # half extents along the bank
QUAY_GAP = dict(pier=3.6, stairs=5.4)  # the quay wall opens this far either side of the part's middle
QUAY_SPECS = [
    dict(id="q1", at=(98, 14), parts=("barge", "crane", "bollards"),
         note="east arm by the Rynek, between the Cloth and the Merchants' Bridge"),
    dict(id="q2", at=(76, 322), parts=("pier", "barge", "crane", "bollards"),
         note="the wide south channel's east bank below the Mill Bridge"),
    dict(id="q3", at=(-30, -16), parts=("stairs", "barge", "bollards"),
         note="the Isle's west promenade by the Cloth Hall"),
    dict(id="q4", at=(40, -192), parts=("stairs", "barge", "crane", "bollards"),
         note="the north channel's east bank by the Castle Bridge"),
    dict(id="q5", at=(50, 378), parts=("stairs", "barge", "bollards"),
         note="the south channel's west bank"),
    # R32 (the critic: "one boat in the whole canal")
    dict(id="q6", at=(98, 92), parts=("barge",),
         note="east arm by the Rynek, south of the Merchants' Bridge"),
]


def _quay_frame(x, z):
    """The nearest point of the water's edge to (x, z) and the unit normal there towards the water."""
    from shapely.ops import nearest_points
    q = nearest_points(Point(x, z), WATER_POLY.boundary)[1]
    d = 0.5
    gx = water_metrics(q.x + d, q.y)[0] - water_metrics(q.x - d, q.y)[0]
    gz = water_metrics(q.x, q.y + d)[0] - water_metrics(q.x, q.y - d)[0]
    L = math.hypot(gx, gz)
    return q.x, q.y, -gx / L, -gz / L


def _quays():
    out = []
    for spec in QUAY_SPECS:
        qx, qz, nx, nz = _quay_frame(*spec["at"])
        rot = rot_for_front(nx, nz)
        r = math.radians(rot)
        ux, uz = math.cos(r), -math.sin(r)  # local +X
        lo = min(QUAY_LAYOUT[k][0] - QUAY_SPAN[k] for k in spec["parts"])
        hi = max(QUAY_LAYOUT[k][0] + QUAY_SPAN[k] for k in spec["parts"])
        shift = -(lo + hi) / 2
        parts = [dict(kind=k, x=round(QUAY_LAYOUT[k][0] + shift, 1), z=QUAY_LAYOUT[k][1], rot=QUAY_LAYOUT[k][2])
                 for k in spec["parts"]]
        bank = height_at(qx - nx * 5, qz - nz * 5)
        out.append(dict(id=spec["id"], x=round(qx, 1), z=round(qz, 1), rot=rot, parts=parts, half=(hi - lo) / 2,
                        bank=round(bank, 2), u=(ux, uz), n=(nx, nz), note=spec["note"]))
    return out


QUAYS = _quays()


def quay_at(px, pz, reach=6.0):
    """(top, open) for a quay wall sample on the water's edge at (px, pz) inside a quay set: open where the stairs or
    the pier's abutment meet the bank, else the wall's top without the parapet; None outside every set."""
    for q in QUAYS:
        dx, dz = px - q["x"], pz - q["z"]
        lx = dx * q["u"][0] + dz * q["u"][1]
        lz = -(dx * q["n"][0] + dz * q["n"][1])
        if abs(lx) > q["half"] + 2 or abs(lz) > reach:
            continue
        for p in q["parts"]:
            gap = QUAY_GAP.get(p["kind"])
            if gap and abs(lx - p["x"]) <= gap:
                return "open"
        return "low"
    return None


# ---------------------------------------------------------------- retaining walls, cliffs and quays (exported)
def _merge_samples(samples, kind, max_len=24.0, split_flag=False):
    """samples: list of (x, z, top, bottom, parapet) along a line at ~2 stud spacing, None = gap. `split_flag` (miasto
    R11, the quays): a new wall where the parapet starts or stops (a quay set's low edge keeps its own top)."""
    segs = []
    run = []

    def flush():
        if len(run) >= 2:
            i = 0
            while i < len(run) - 1:
                j = i
                while j + 1 < len(run) and math.hypot(run[j + 1][0] - run[i][0], run[j + 1][1] - run[i][1]) <= max_len:
                    j += 1
                if j == i:
                    j = i + 1
                part = run[i:j + 1]
                segs.append(dict(kind=kind, x1=round(part[0][0], 1), z1=round(part[0][1], 1), x2=round(part[-1][0], 1),
                                 z2=round(part[-1][1], 1), top=round(max(s[2] for s in part), 1),
                                 bottom=round(min(s[3] for s in part), 1), parapet=any(s[4] for s in part)))
                i = j
        run.clear()

    for s_ in samples:
        if s_ is None:
            flush()
        else:
            if split_flag and run and run[-1][4] != s_[4]:
                last = run[-1]
                flush()
                run.append((last[0], last[1], s_[2], s_[3], s_[4]))
            run.append(s_)
    flush()
    return segs


def _skip_wall(x, z):
    """No wall where a model shapes the ground, on a bridge's ends or by the mill's wheel."""
    p = Point(x, z)
    if MODEL_OWN.contains(p) or BRIDGE_ZONE.contains(p):
        return True
    mill = next(s for s in SPECIALS if s["id"] == "mlyn")
    return math.hypot(x - mill["x"], z - mill["z"]) < 18


def compute_retaining(off_streets=True):
    """`off_streets` (R15 audit): the ramps' side walls kept out of the streets (below); False: as they were laid before,
    for the gardens (free.py), so the shared garden RNG keeps every garden of the city."""
    walls = []
    city_inner = WALL_POLY.buffer(-5)
    for pl, poly in _plateau_polys:
        if pl["edge"] == "soft":
            continue
        pts = pl["poly"] + [pl["poly"][0]]
        for i in range(len(pts) - 1):
            (ax, az), (bx, bz) = pts[i], pts[i + 1]
            L = math.hypot(bx - ax, bz - az)
            if L < 0.5:
                continue
            ux, uz = (bx - ax) / L, (bz - az) / L
            nx_, nz_ = -uz, ux
            mx, mz = (ax + bx) / 2, (az + bz) / 2
            if poly.contains(Point(mx + nx_ * 2, mz + nz_ * 2)):
                nx_, nz_ = -nx_, -nz_
            n = max(2, int(L / 2))
            samples = []
            for k in range(n + 1):
                t = k / n * L
                px_, pz_ = ax + ux * t, az + uz * t
                ox, oz = px_ + nx_ * 3, pz_ + nz_ * 3
                if not city_inner.contains(Point(ox, oz)) or _skip_wall(px_, pz_):
                    samples.append(None)
                    continue
                # the quays stand on the water's edge (below), the rock keeps its cliff
                if pl["id"] != "rock" and water_metrics(ox, oz)[0] < 4:
                    samples.append(None)
                    continue
                on_ramp = any(ramp_height(px_ + nx_ * o, pz_ + nz_ * o)[0] is not None for o in (-2, 0, 2, 4))
                if on_ramp:
                    samples.append(None)
                    continue
                h_out = min(height_at(ox, oz), height_at(px_ + nx_ * 1.5, pz_ + nz_ * 1.5))
                drop = pl["y"] - h_out
                if drop > 1.5:
                    samples.append((px_ + nx_ * 1.25, pz_ + nz_ * 1.25, pl["y"] + (2.5 if drop > 4 else 0.3),
                                    max(h_out - 2, WATER["level"] - 1.5), drop > 4))
                else:
                    samples.append(None)
            walls += _merge_samples(samples, "retaining" if pl["edge"] == "wall" else "cliff")
    walls += compute_quays(city_inner, isle=False)
    for r in RAMPS:
        pts = r["pts"]
        # R15 audit (2026-12-22): a side wall stays out of the streets crossing or skirting the ramp (not its own): over
        # a low drop (1.6) it stops there (the Healing Stairs' foot in Lecznicza), over a higher one it stands 2.5 in,
        # on the ramp's own edge (the Royal Ramp's south wall along the Schody Placu alley)
        mid = Point(sum(p_[0] for p_ in pts) / len(pts), sum(p_[1] for p_ in pts) / len(pts))
        foreign = unary_union([street_poly(st_, 1.25) for st_ in STREETS if not street_poly(st_).contains(mid)]) \
            if off_streets else Polygon()
        for i in range(len(pts) - 1):
            (ax, az, ay), (bx, bz, by) = pts[i], pts[i + 1]
            L = math.hypot(bx - ax, bz - az)
            ux, uz = (bx - ax) / L, (bz - az) / L
            for side in (-1, 1):
                nx_, nz_ = -uz * side, ux * side
                n = max(2, int(L / 2))
                samples = []
                prev_in = None  # the last sample's offset (True: on the ramp's edge, inside)
                for k in range(n + 1):
                    t = k / n * L
                    cx, cz = ax + ux * t, az + uz * t
                    y = ay + (by - ay) * (t / L)
                    ox, oz = cx + nx_ * (r["w"] / 2 + 3), cz + nz_ * (r["w"] / 2 + 3)
                    if ramp_height(ox, oz)[0] is not None:
                        samples.append(None)
                        prev_in = None
                        continue
                    h_o = height_at(ox, oz)
                    out_ = (cx + nx_ * (r["w"] / 2 + 1.25), cz + nz_ * (r["w"] / 2 + 1.25))
                    in_ = (cx + nx_ * (r["w"] / 2 - 1.25), cz + nz_ * (r["w"] / 2 - 1.25))
                    inside = foreign.contains(Point(*out_))
                    if inside and (abs(y - h_o) <= 1.6 or foreign.contains(Point(*in_))):
                        samples.append(None)
                        prev_in = None
                        continue
                    if y - h_o > 1.2:
                        rest = (y + 2.2, h_o - 2, True)
                    elif h_o - y > 1.2:
                        rest = (h_o + (2.5 if h_o - y > 4 else 0.3), y - 1, h_o - y > 4)
                    else:
                        samples.append(None)
                        prev_in = None
                        continue
                    sx, sz = in_ if inside else out_
                    if prev_in is not None and prev_in != inside:
                        # the step between the two offsets: the old run ends here, a short cross wall, the new run
                        old_ = out_ if inside else in_
                        samples += [(old_[0], old_[1]) + rest, None, (old_[0], old_[1]) + rest, (sx, sz) + rest, None]
                    samples.append((sx, sz) + rest)
                    prev_in = inside
                walls += _merge_samples(samples, "rampSide")
    if off_streets:
        walls += compute_quays(city_inner, isle=True)
    for i, w in enumerate(walls):
        w["id"] = f"rw{i + 1:03d}"
    return walls


def compute_quays(city_inner, isle):
    """The quays (UKLAD §2: "bulwar jako mur oporowy wzdłuż wody", with a parapet): along every water edge inside the
    walls where the bank stands over the water, a stone wall on the edge (centre 1.25 into the water) up to a parapet
    2.5 over the bank. Not round the Mage's Rock (its cliff), not on the bridges' ends, not by the mill. `isle`: the holes
    of the water (2026-12-24: the Isle stood without its quay, a bare earth bank under the market), else its shores."""
    walls = []
    rings = []
    geoms = list(WATER_POLY.geoms) if hasattr(WATER_POLY, "geoms") else [WATER_POLY]
    for g in geoms:
        rings += [list(h.coords) for h in g.interiors] if isle else [list(g.exterior.coords)]
    for ring in rings:
        samples = []
        for i in range(len(ring) - 1):
            (ax, az), (bx, bz) = ring[i], ring[i + 1]
            L = math.hypot(bx - ax, bz - az)
            if L < 1e-6:
                continue
            ux, uz = (bx - ax) / L, (bz - az) / L
            n = max(1, int(L / 2))
            for k in range(n):
                t = k / n * L
                px_, pz_ = ax + ux * t, az + uz * t
                nx_, nz_ = -uz, ux
                if in_water(px_ + nx_ * 2, pz_ + nz_ * 2):
                    nx_, nz_ = -nx_, -nz_
                ox, oz = px_ + nx_ * 3, pz_ + nz_ * 3
                if not city_inner.contains(Point(ox, oz)) or _skip_wall(px_, pz_) or _skip_wall(ox, oz):
                    samples.append(None)
                    continue
                if ROCK_POLY.buffer(6).contains(Point(px_, pz_)):
                    samples.append(None)
                    continue
                h_land = height_at(ox, oz)
                # miasto R11: no parapet along a quay set, open where its stairs and its pier meet the bank
                quay = quay_at(px_, pz_)
                if quay == "open":
                    samples.append(None)
                elif h_land - WATER["level"] > 1.0:
                    low = quay == "low"
                    samples.append((px_ - nx_ * 1.25, pz_ - nz_ * 1.25, h_land + (0.3 if low else 2.5),
                                    WATER["level"] - 1.5, not low))
                else:
                    samples.append(None)
        walls += _merge_samples(samples, "retaining", split_flag=True)
    return walls


def ramp_flanks(walls):
    """miasto R19 (2026-12-23, art/zespol/miasto/zejscia v3): the ramps' balustrades and posts and the Healing Stairs'
    own cheeks (Logic/TownGen/Structures RAMPS) take the place of the computed side walls, which stood 2-5 over the
    ramps: under a balustrade the wall is now short pieces, each topped (coping 0.5 over `top`) just under the paving at
    its low end, its axis under the balustrade's inner half; the Western Ramp's cut in the terrace keeps its parapet
    from the post on 22 up. (ramp, from, to, axis past the ramp's edge, top or None, bottom or None, parapet)"""
    ramps = {r["id"]: r for r in RAMPS}
    out = [w for w in walls if w["kind"] != "rampSide"]
    for w in out:  # the terrace's walls stop inside the stairs' cheeks, not in their hedges
        for k in ("x1", "x2"):
            if abs(w["z1"] - 129.2) < 0.05 and abs(w["z2"] - 129.2) < 0.05:
                w[k] = {-77.2: -78.1, -63.2: -61.9}.get(w[k], w[k])
    for rid, runs in (
            ("krolewska", [(12, 22.7), (22.7, 33), (33, 43.3), (43.3, 53.7), (53.7, 62.8)]),
            ("zachodnia", [(9, 19.4)])):
        r = ramps[rid]
        for side in (-1, 1):
            for t0, t1 in runs:
                out.append(_flank(r, side, t0, t1, 0.35, None, 3, False))
            if rid == "zachodnia":
                out.append(_flank(r, side, 22, 32, 1.2, 16.5, 7.5, True))
                out.append(_flank(r, side, 32, 42, 1.2, 14.3, 9.8, False))
    return out


def _flank(r, side, t0, t1, off, top, bottom, parapet):
    (ax, az, ay), (bx, bz, by) = r["pts"]
    L = math.hypot(bx - ax, bz - az)
    ux, uz = (bx - ax) / L, (bz - az) / L
    d = (r["w"] / 2 + off) * side
    if top is None:
        top = ay + (by - ay) * t0 / L - 0.6
    return dict(kind="rampSide", x1=round(ax + ux * t0 - uz * d, 1), z1=round(az + uz * t0 + ux * d, 1),
                x2=round(ax + ux * t1 - uz * d, 1), z2=round(az + uz * t1 + ux * d, 1),
                top=math.floor(top * 10) / 10, bottom=bottom, parapet=parapet)


def cathedral_walls():
    """miasto R32 (2026-12-24, the critic: "the main building stands on a smooth green bank with random bushes"): the
    cathedral's hill ends at its model's grid (x -92 / -164, z -66; blend 1.5) and a terrace wall stands in front:
    (a, b, top, parapet), the tops stepping down with the front's slope."""
    out = []
    for x in (-90.75, -165.25):
        for z0, z1, top, parapet in ((-68.5, -52, 26.1, True), (-52, 9, 23.2, True), (9, 21, 20.3, False)):
            out.append(dict(kind="retaining", x1=x, z1=z0, x2=x, z2=z1, top=top, bottom=10, parapet=parapet))
    out.append(dict(kind="retaining", x1=-164, z1=-67.25, x2=-92, z2=-67.25, top=28.3, bottom=10, parapet=True))
    return out


RETAINING = ramp_flanks(compute_retaining()) + cathedral_walls()
for _i, _w in enumerate(RETAINING):
    _w["id"] = f"rw{_i + 1:03d}"
RETAINING_LAID = compute_retaining(False)  # R15: what the gardens were laid round (free.py)

if __name__ == "__main__":
    from collections import Counter
    print("wall area", round(WALL_POLY.area), "bounds", WALL_POLY.bounds)
    print("gates", [(g["id"], g["x"], g["z"], g["rot"], g["arrive"]) for g in GATES])
    print("lots", len(LOTS), Counter(l["kind"] for l in LOTS))
    print("retaining", len(RETAINING), Counter(w["kind"] for w in RETAINING))
    for m in MODELS:
        print(m["id"], m["x"], m["z"], m["rot"], "y", m["y"], "arrive", tuple(round(v, 1) for v in m["arrive"]))
    print("plateau vertices", [(p["id"], len(p["poly"])) for p in PLATEAUS])
