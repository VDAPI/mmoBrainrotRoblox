--!strict
-- The hunting grounds as the homes of their monsters (docs/zespol/swiat/PLAN.md §10-§11, owner 2026-12-15; open
-- world layout only, Data/WorldLayout): every Ashen area gets 7-8 HOMES in its faction's style, each a free middle
-- where a pack rests (Logic/AshenPatrol, MonsterService) ringed by its set dressing, and a patrol loop through them.
--
--   * Ash Orcs: a war-drum yard behind a spiked palisade arc, a forge pit with anvils and bellows, a trophy yard of
--     captured weapons and shields on racks (no blood), banners with the orcs' own crossed-tusks sign,
--   * salamanders: basking pools of lava in basalt rims, clutches of scorched eggs, warm slabs,
--   * hyenas: a dug den under a mound, gnawed bones, a picked carcass; vultures: dead trunks with nests, feathers,
--   * golems: half-buried colossal heads and hands with glowing eyes, standing rune stones, golem fragments,
--   * imps: charcoal nests with embers, fumaroles, a small lava pool,
--   * scorpions: burrows in sand drifts with old bones; tomb dwellers: tomb entrances in the sand, sarcophagi, urns,
--   * wyverns: rock spires with nests and eggs on top; basilisks: petrified figures among boulders.
--
-- Pure and deterministic. The planner keeps every prop inside its area, off the roads, off the base generator's
-- clearings (buildings, spawn points, respawns, NPCs, crossings, passes), trees, gathering nodes, lava and water,
-- out of every home's middle, on gentle ground, and each area under a part budget (BUDGET). Nothing here adds life
-- points or sketch shapes, and no base Build moves (AshenGen appends these Builds last, only with the layout on).

local AreaSpawns = require("../AreaSpawns")
local AreaTypes = require("../../Data/Areas/Types")
local Env = require("./Env")
local Kit = require("../WorldGen/Kit")
local MapTerrain = require("../MapTerrain")
local AshenPatrol = require("../AshenPatrol")
local Props = require("./Props")
local RegionTerrain = require("../RegionTerrain")
local Rng = require("../Rng")
local WorldModels = require("../WorldModels")
local Steps = require("../Steps")

local o = Kit.o

local Grounds = {}

type Build = Kit.Build
type BP = Kit.BP
type Home = AshenPatrol.Home

export type Point = { x: number, z: number }

Grounds.CORE = 9 -- free middle of a home (the pack stands there; no dressing)
Grounds.RING = 22 -- outer reach of a home's dressing
Grounds.HOME_GAP = 90 -- least distance between two homes
Grounds.ROAD_GAP = 22 -- a home's middle from a road's edge
Grounds.LAVA_GAP = 26 -- a home's middle from lava
Grounds.EDGE = 910 -- |x|, |z| of a home (inside the square less the groups' own edge, AreaSpawns.EDGE)
Grounds.CANDIDATES = 700 -- points tried per area
-- Part budget of one area's dressing (all levels) and of its server shell (tests/ashengrounds.spec).
-- 2026-12-25: 560 and 50 while the grounds were half as large; the pieces near one camera stay as they were.
Grounds.BUDGET = { parts = 1000, shell = 84 }

-- Homes of every area, in the order they are placed (the first homes get the best ground): theme and leading kind. The
-- ground's camps (Logic/WorldModels.camps) stand for as many of the first ones.
Grounds.THEMES = {
	ashen_flats = {
		{ "basking", "salamander" },
		{ "vultureRoost", "ashVulture" },
		{ "hyenaDen", "wasteHyena" },
		{ "vultureRoost", "ashVulture" },
		{ "basking", "salamander" },
		{ "hyenaDen", "wasteHyena" },
		{ "hyenaDen", "wasteHyena" },
		{ "basking", "salamander" },
	},
	ashen_warcamp = {
		{ "drumYard", "ashOrc" },
		{ "forgePit", "ashOrc" },
		{ "trophyYard", "ashOrc" },
		{ "vultureRoost", "ashVulture" },
		{ "drumYard", "ashOrc" },
		{ "vultureRoost", "ashVulture" },
		{ "forgePit", "ashOrc" },
	},
	ashen_golemfields = {
		{ "golemStatue", "fireGolem" },
		{ "impNest", "fireImp" },
		{ "runeCircle", "fireGolem" },
		{ "burrows", "desertScorpion" },
		{ "golemStatue", "fireGolem" },
		{ "impNest", "fireImp" },
		{ "impNest", "fireImp" },
		{ "golemStatue", "fireGolem" },
	},
	ashen_dunes = {
		{ "burrows", "desertScorpion" },
		{ "tombEntrance", "desertMummy" },
		{ "burrows", "desertScorpion" },
		{ "sarcophagi", "desertMummy" },
		{ "burrows", "desertScorpion" },
		{ "tombEntrance", "desertMummy" },
		{ "burrows", "desertScorpion" },
		{ "tombEntrance", "desertMummy" },
	},
	ashen_crags = {
		{ "wyvernSpire", "wyvern" },
		{ "basiliskLair", "basilisk" },
		{ "wyvernSpire", "wyvern" },
		{ "wyvernSpire", "wyvern" },
		{ "basiliskLair", "basilisk" },
		{ "wyvernSpire", "wyvern" },
		{ "basiliskLair", "basilisk" },
	},
} :: { [string]: { { string } } }

local STAKE = { c = "#3A2E26", m = "Wood" }
local ORC_RED = { c = "#B5462B", m = "Fabric" }
local TWIGS = { c = "#3A2E24", m = "Wood" }
local EGG_SCORCHED = { c = "#2A2220", m = "Slate" }
local EGG_WYVERN = { c = "#C9B79A", m = "SmoothPlastic" }
local SAND_DRIFT = { c = "#C8A878", m = "Sand" }
local FEATHER = { c = "#3A3432", m = "Fabric" }
local RUNE = Props.EMBER

local function ember(lod: string?, tag: string?): any
	return { c = Props.EMBER, m = "Neon", lod = lod or "detail", col = false, q = false, tag = tag, jitter = 0 }
end

local function lavaGlow(): any
	return { c = Props.LAVA, m = "Neon", lod = "detail", col = false, q = false, t = 0.2, tag = "ember", jitter = 0 }
end

-- Geometry helpers ---------------------------------------------------------------------------------------------

local function inCircles(circles: { AreaTypes.Circle }, x: number, z: number, extra: number): boolean
	for _, c in circles do
		if (x - c.x) ^ 2 + (z - c.z) ^ 2 < (c.r + extra) ^ 2 then
			return true
		end
	end
	return false
end

local function near(points: { Point }, x: number, z: number, d: number): boolean
	for _, p in points do
		if (x - p.x) ^ 2 + (z - p.z) ^ 2 < d * d then
			return true
		end
	end
	return false
end

local function inRect(rect: { number }, x: number, z: number, inset: number): boolean
	return x >= rect[1] + inset and x <= rect[3] - inset and z >= rect[2] + inset and z <= rect[4] - inset
end

local reservedCache: { [any]: { AreaTypes.Circle } } = {}
local function reserved(e: Env.Env): { AreaTypes.Circle }
	local list = reservedCache[e.areas]
	if not list then
		list = AreaSpawns.reservedCircles(e.areas)
		reservedCache[e.areas] = list
	end
	return list
end

local function caveCircles(e: Env.Env, r: number): { AreaTypes.Circle }
	local out = {}
	for _, c in e.areas.caves do
		table.insert(out, { x = c.x, z = c.z, r = r })
	end
	return out
end

-- What the planner keeps away from besides the Env clearings: trees, gathering nodes, the generated spawn points.
export type Keep = { trees: { Point }, nodes: { Point }, spawns: { Point } }

-- Homes -----------------------------------------------------------------------------------------------------------

-- Whether (x, z) can be the middle of a home of `area`: inside the area and the spawn frame, the same ground as an area
-- group (off roads, water, buildings, caves, hideouts, on dry gentle ground), far from lava, off the generator's
-- clearings and trees with its whole middle, away from the area's arrival.
function Grounds.homeOk(e: Env.Env, area: AreaTypes.Area, keep: Keep, x: number, z: number): boolean
	local T = e.T
	if not inRect(area.rect, x, z, Grounds.RING + 8) or math.abs(x) > Grounds.EDGE or math.abs(z) > Grounds.EDGE then
		return false
	end
	local a = area.arrive
	if a and (x - a.x) ^ 2 + (z - a.z) ^ 2 < 40 * 40 then
		return false
	end
	if
		inCircles(e.areas.lakes, x, z, Grounds.RING + 8)
		or inCircles(e.areas.avoid, x, z, Grounds.CORE + 4)
		or inCircles(caveCircles(e, AreaSpawns.CAVE_CLEARANCE + 10), x, z, 0)
		or inCircles(reserved(e), x, z, Grounds.CORE)
		or AreaSpawns.nearRoad(e.areas.roads, x, z, Grounds.ROAD_GAP)
	then
		return false
	end
	if near(keep.trees, x, z, Grounds.CORE + 3) or not Env.isClear(e, x, z, Grounds.CORE) then
		return false
	end
	-- R11: its dressing 14 studs off the places players stand on (the NPCs' places, the quest anchors; the lava forge's
	-- camp moved the Golem Fields' homes next to Dragan's claim among the basalt columns)
	for _, spot in (e.areas.npcSpots or {}) :: { [string]: AreaTypes.NpcSpot } do
		if (x - spot.x) ^ 2 + (z - spot.z) ^ 2 < (Grounds.RING + 14) ^ 2 then
			return false
		end
	end
	for _, q in (e.areas.questAnchors or {}) :: { any } do
		if (x - q.x) ^ 2 + (z - q.z) ^ 2 < (Grounds.RING + 14) ^ 2 then
			return false
		end
	end
	if not T.inside(x, z, 30) or T.rockAt(x, z) or T.lavaDistance(x, z) < Grounds.LAVA_GAP then
		return false
	end
	-- 2026-12-17 (one world): off the slopes of a walked pass's corridor (Logic/PassTerrain), where no loop reaches
	local _, info = T.sample(x, z)
	if (info.pass or 0) > 0.05 then
		return false
	end
	return MapTerrain.walkable(e.areas.map, x, z, AreaSpawns.CLIFF_CLEARANCE)
end

-- The homes of every area with themes, in data order: valid points sampled over the area (seeded by its id), the
-- first one nearest the area's landmark side of the sample, each next the valid point farthest from the homes
-- already placed (at least HOME_GAP), up to the area's theme list.
-- R08: an area whose monster camp stands (Data/WorldModels camp, the warcamp's orcs) has the camp's plaza for its first
-- home (theme "camp": the model is its dressing; its patrol stop the point before the camp's gate), the other homes
-- round it as before. 2026-12-25: a ground with several seats (Data/Areas/Absorbed) has every camp for a home first.
function Grounds.homes(e: Env.Env, keep: Keep): { Home }
	local out: { Home } = {}
	for _, area in e.areas.areas do
		local themes = Grounds.THEMES[area.id]
		if not themes then
			continue
		end
		local camps = WorldModels.camps(area.id)
		for i, camp in camps do
			local plaza = camp.plazas[1]
			table.insert(out, {
				id = `{area.id}_home_{i}`,
				area = area.id,
				theme = "camp",
				kind = camp.kind,
				x = plaza[1],
				z = plaza[2],
				r = plaza[3],
				door = { camp.door[1], camp.door[2] },
			})
		end
		local rng = Rng.new(Rng.seedOf(`grounds:{area.id}`))
		local valid: { Point } = {}
		local r = area.rect
		for _ = 1, Grounds.CANDIDATES do
			Steps.pause()
			local x = math.floor(rng:float(r[1], r[3]) + 0.5)
			local z = math.floor(rng:float(r[2], r[4]) + 0.5)
			if Grounds.homeOk(e, area, keep, x, z) then
				table.insert(valid, { x = x, z = z })
			end
		end
		local placed: { Point } = {}
		for _, camp in camps do
			table.insert(placed, { x = camp.plazas[1][1], z = camp.plazas[1][2] })
		end
		for i, theme in themes do
			if i <= #camps then
				continue
			end
			local best: Point? = nil
			local bestD = -math.huge
			for _, p in valid do
				local d = math.huge
				for _, q in placed do
					d = math.min(d, math.sqrt((p.x - q.x) ^ 2 + (p.z - q.z) ^ 2))
				end
				for _, h in out do
					d = math.min(d, math.sqrt((p.x - h.x) ^ 2 + (p.z - h.z) ^ 2))
				end
				if #placed == 0 then
					-- the first home: the valid point nearest the area's middle (a camp in the heart of its ground)
					d = -math.sqrt((p.x - (r[1] + r[3]) / 2) ^ 2 + (p.z - (r[2] + r[4]) / 2) ^ 2)
					local nearest = math.huge
					for _, h in out do
						nearest = math.min(nearest, math.sqrt((p.x - h.x) ^ 2 + (p.z - h.z) ^ 2))
					end
					if nearest < Grounds.HOME_GAP then
						continue
					end
				elseif d < Grounds.HOME_GAP then
					continue
				end
				if d > bestD then
					best, bestD = p, d
				end
			end
			if not best then
				break
			end
			local p = best :: Point
			table.insert(placed, p)
			table.insert(out, {
				id = `{area.id}_home_{i}`,
				area = area.id,
				theme = theme[1],
				kind = theme[2],
				x = p.x,
				z = p.z,
				r = Grounds.CORE,
			})
		end
	end
	return out
end

-- Patrol loops ----------------------------------------------------------------------------------------------------

-- Ground a patrol walks: inside the map, dry and gentle (no lava, water or cliffs; one slope sample of 3 studs, a
-- leg samples every 6), off rocks, buildings, lakes and hideouts.
function Grounds.walkOk(e: Env.Env, x: number, z: number): boolean
	local T = e.T
	return math.abs(x) < 960
		and math.abs(z) < 960
		and not inCircles(e.areas.avoid, x, z, -6)
		and not inCircles(e.areas.lakes, x, z, 6)
		and not inCircles(reserved(e), x, z, 0)
		and T.inside(x, z, 20)
		and not T.rockAt(x, z)
		and not T.isWater(x, z)
		and T.slope(x, z, 3) < T.WALKABLE_SLOPE
		and T.lavaDistance(x, z) > RegionTerrain.LAVA_CLEARANCE
end

-- One loop per area with two or more homes: through a stop by every home, 14 studs from its middle toward the homes'
-- common middle (the patrol halts at the camp's edge, not in it).
function Grounds.routes(e: Env.Env, homes: { Home }): { AshenPatrol.Route }
	local out: { AshenPatrol.Route } = {}
	local memo: { [number]: boolean } = {}
	for _, area in e.areas.areas do
		local own: { Home } = {}
		for _, h in homes do
			if h.area == area.id then
				table.insert(own, h)
			end
		end
		if #own < 2 then
			continue
		end
		local cx, cz = 0, 0
		for _, h in own do
			cx += h.x / #own
			cz += h.z / #own
		end
		local stops: { { number } } = {}
		for _, h in own do
			local door = h.door
			if door then
				-- R08: a camp's stop before its gate (its walls keep the loop out)
				table.insert(stops, { door[1], door[2] })
				continue
			end
			local dx, dz = cx - h.x, cz - h.z
			local d = math.max(1, math.sqrt(dx * dx + dz * dz))
			table.insert(stops, { h.x + dx / d * 14, h.z + dz / d * 14 })
		end
		local route = AshenPatrol.loop(area.id, stops, function(x: number, z: number): boolean
			-- memoised on a 4-stud lattice (the legs and the grid search ask the same ground many times)
			local k = math.floor(x / 4 + 0.5) * 4096 + math.floor(z / 4 + 0.5)
			local v = memo[k]
			if v == nil then
				v = Grounds.walkOk(e, x, z)
				memo[k] = v
			end
			return v
		end)
		if route then
			table.insert(out, route)
		end
	end
	return out
end

-- Props ---------------------------------------------------------------------------------------------------------

-- A ground-relative y of a local point of a prop Build.
type Draw = (e: Env.Env, b: Build) -> ()

local function rockLump(e: Env.Env, b: Build, lx: number, lz: number, s: number, sw: Kit.Swatch, lod: string?)
	Kit.rock(b.bp, lx, Kit.gy(e.ctx, b, lx, lz) - 0.4, lz, s, sw, (lod or "detail") :: any)
end

-- Ash Orcs --

local function orcBanner(bp: BP, x: number, y: number, z: number, h: number)
	bp:box(0.4, h, 0.4, x, y + h / 2, z, o(STAKE, "detail", { col = false }))
	bp:box(0.2, 0.3, 3.2, x, y + h - 0.2, z + 1.4, o(STAKE, "fine"))
	bp:box(0.15, 4.4, 2.8, x, y + h - 2.6, z + 1.5, o(ORC_RED, "detail", { col = false, tag = "flag" }))
	-- the orcs' own sign: two crossed tusks (an invented mark, no real symbol)
	for _, side in { -1, 1 } do
		bp:rbox(0.12, 2.6, 0.35, x - 0.12, y + h - 2.6, z + 1.5, side * 32, 0, 0, o(Kit.bone, "fine"))
	end
end

-- A short arc of sharpened stakes (the palisade round an orc yard), its middle on the frame's origin, facing -Z.
local function palisadeArc(e: Env.Env, b: Build)
	local bp = b.bp
	for k = -3, 3 do
		local lx = k * 1.6
		local lz = math.abs(k) * 0.35
		local gy = Kit.gy(e.ctx, b, lx, lz)
		local h = 7 + bp.rng:float(-0.6, 0.8)
		bp:add("cyl", h, 1.3, 1.3, lx, gy + h / 2 - 0.8, lz, 0, 0, 90, o(STAKE, "detail", { col = false }))
		bp:add("wedge", 1.2, 1.4, 1.2, lx, gy + h - 0.2, lz, 0, 0, 0, o(STAKE, "fine"))
	end
	bp:box(11.4, 4, 1.2, 0, Kit.gy(e.ctx, b, 0, 0) + 1.6, 0.7, o(STAKE, "shell", { q = false, t = 1 }))
	-- a rope lashing and a cross brace
	bp:box(11, 0.3, 0.3, 0, Kit.gy(e.ctx, b, 0, 0) + 3.2, -0.2, o(Kit.rope, "fine"))
	bp:beam(-4.8, 1.2, 0.8, 4.8, 3.6, 0.8, 0.4, o(STAKE, "fine"))
end

local function warDrum(e: Env.Env, b: Build)
	local bp = b.bp
	bp:box(6, 1, 5, 0, 0.2, 0, o(Props.basalt, "shell", { q = false }))
	bp:add("cyl", 4, 4.6, 4.6, 0, 3.4, 0, 90, 0, 0, o(Kit.hide, "detail", { col = false }))
	for _, side in { -1, 1 } do
		bp:add("cyl", 0.3, 4.9, 4.9, 0, 3.4, side * 2, 90, 0, 0, o(Kit.bone, "detail", { col = false }))
		bp:rbox(0.3, 3.2, 0.3, side * 2.6, 2.6, -2.4, 30, 0, side * 20, o(Kit.bone, "fine"))
	end
	for k = 0, 3 do
		local a = k * math.pi / 2
		bp:box(0.2, 0.2, 4.2, math.cos(a) * 2.3, 3.4 + math.sin(a) * 2.3, 0, o(Kit.rope, "fine"))
	end
	orcBanner(bp, 3.6, Kit.gy(e.ctx, b, 3.6, 2), 2, 9)
end

local function brazier(_e: Env.Env, b: Build)
	local bp = b.bp
	bp:box(0.5, 3.6, 0.5, 0, 1.6, 0, o(Props.ironDark, "shell", { q = false }))
	bp:add("cyl", 1, 2, 2, 0, 3.8, 0, 0, 0, 90, o(Props.ironDark, "detail", { col = false }))
	Kit.brazierFlame(bp, 0, 4.2, 0, 1.4, Kit.FIRE)
	for k = 0, 2 do
		bp:rbox(
			0.3,
			2.4,
			0.3,
			math.cos(k * 2.1) * 0.8,
			1,
			math.sin(k * 2.1) * 0.8,
			0,
			k * 120,
			18,
			o(Props.ironDark, "fine")
		)
	end
end

local function forgePit(e: Env.Env, b: Build)
	local bp = b.bp
	-- a ring of basalt round a pit of glowing coal
	for k = 0, 7 do
		local a = k * math.pi / 4
		local lx, lz = math.cos(a) * 2.6, math.sin(a) * 2.6
		bp:rbox(
			1.4,
			0.9,
			1.1,
			lx,
			Kit.gy(e.ctx, b, lx, lz) + 0.3,
			lz,
			0,
			math.deg(-a),
			0,
			o(Props.basalt, "detail", {
				col = false,
			})
		)
	end
	bp:add("cyl", 0.8, 3.8, 3.8, 0, 0.1, 0, 0, 0, 90, o(Kit.charred, "shell", { q = false }))
	bp:add("ball", 3.2, 0.6, 3.2, 0, 0.45, 0, 0, 0, 0, ember("detail", "forge"))
	bp:light(0, 2.4, 0, Props.EMBER, 20, 1.4, "fire")
	-- bellows of hide on a frame
	bp:rbox(1.6, 0.8, 2.6, 3.8, 0.8, 0.6, 0, 20, 8, o(Kit.hide, "detail", { col = false }))
	bp:beam(3.2, 0.9, -0.5, 1.8, 0.5, -0.2, 0.3, o(Props.ironDark, "fine"))
end

local function anvil(e: Env.Env, b: Build)
	local bp = b.bp
	bp:add("cyl", 1.6, 1.8, 1.8, 0, 0.6, 0, 0, 0, 90, o(Kit.charred, "detail", { col = false }))
	bp:box(2.6, 0.8, 1.1, 0, 1.8, 0, o(Props.ironDark, "shell", { q = false }))
	bp:add("wedge", 0.9, 0.7, 1.1, 1.75, 1.8, 0, 0, 90, 0, o(Props.ironDark, "detail", { col = false }))
	bp:rbox(0.25, 1.4, 0.25, -0.6, 2.4, 0.2, 0, 0, 70, o(Kit.timber, "fine")) -- a hammer laid on it
	bp:box(0.8, 0.5, 0.6, -1.3, 2.4, 0.2, o(Props.ironDark, "fine"))
	-- a quench barrel and a heap of scrap
	bp:add(
		"cyl",
		1.8,
		1.6,
		1.6,
		2.4,
		Kit.gy(e.ctx, b, 2.4, 1.6) + 0.8,
		1.6,
		0,
		0,
		90,
		o(Kit.planks, "detail", {
			col = false,
		})
	)
	for k = 0, 3 do
		local lx, lz = -2.6 + k * 0.5, 1.8 + (k % 2) * 0.6
		bp:rbox(
			1.6,
			0.5,
			1.1,
			lx,
			Kit.gy(e.ctx, b, lx, lz) + 0.3 + k * 0.15,
			lz,
			k * 20,
			k * 50,
			k * 15,
			o(Props.ironDark, "fine")
		)
	end
end

-- A rack of captured weapons and shields (orc trophies; no blood): two posts, a bar, axes, spears, round shields.
local function trophyRack(e: Env.Env, b: Build)
	local bp = b.bp
	for _, lx in { -2.6, 2.6 } do
		bp:box(0.4, 4.2, 0.4, lx, Kit.gy(e.ctx, b, lx, 0) + 1.8, 0, o(STAKE, "detail", { col = false }))
	end
	bp:box(6, 0.3, 0.3, 0, 3.6, 0, o(STAKE, "detail", { col = false }))
	for k = 0, 3 do
		local lx = -2.1 + k * 1.4
		if k % 2 == 0 then
			bp:rbox(0.2, 3.4, 0.2, lx, 2.2, -0.3, 0, 0, 8, o(Kit.timber, "fine")) -- spear shaft
			bp:add("wedge", 0.15, 0.8, 0.4, lx + 0.25, 4.1, -0.3, 0, 90, 8, o(Props.ironDark, "fine"))
		else
			bp:rbox(0.2, 2.6, 0.2, lx, 2.4, -0.3, 0, 0, -6, o(Kit.timber, "fine")) -- axe haft
			bp:rbox(0.15, 1.2, 1.3, lx, 3.4, -0.5, 0, 0, -6, o(Props.ironDark, "fine"))
		end
	end
	-- round shields hung on the bar and leaning at the foot
	for k, lx in { -1.4, 1.4 } do
		bp:add("cyl", 0.25, 1.8, 1.8, lx, 2.7, 0.3, 0, 90, 0, o(if k == 1 then Kit.planks else Props.ironDark, "fine"))
	end
	bp:rbox(0.25, 1.9, 1.9, -3.4, Kit.gy(e.ctx, b, -3.4, -0.6) + 0.9, -0.6, -18, 90, 0, o(Props.rustCloth, "fine"))
	bp:add("cyl", 0.25, 1.6, 1.6, 3.4, Kit.gy(e.ctx, b, 3.4, -0.4) + 0.8, -0.4, 14, 90, 0, o(Kit.planks, "fine"))
	bp:box(6.4, 2.2, 0.8, 0, 1.1, 0, o(STAKE, "shell", { q = false, t = 1 }))
end

local function weaponHeap(e: Env.Env, b: Build)
	local bp = b.bp
	for k = 0, 5 do
		local lx, lz = bp.rng:float(-1.6, 1.6), bp.rng:float(-1.2, 1.2)
		bp:rbox(0.2, 2.6, 0.2, lx, Kit.gy(e.ctx, b, lx, lz) + 0.25, lz, 85, k * 37, 0, o(Kit.timber, "fine"))
	end
	for k = 0, 2 do
		local lx, lz = -1 + k, bp.rng:float(-0.8, 0.8)
		bp:add(
			"cyl",
			0.25,
			1.7,
			1.7,
			lx,
			Kit.gy(e.ctx, b, lx, lz) + 0.25,
			lz,
			0,
			k * 40,
			80,
			o(if k == 1 then Props.ironDark else Kit.planks, "fine")
		)
	end
	bp:rbox(2.6, 1.2, 1.8, 0, Kit.gy(e.ctx, b, 0, 0) + 0.4, 0, 0, 20, 0, o(Kit.planks, "detail", { col = false }))
end

local function orcTent(e: Env.Env, b: Build)
	local bp = b.bp
	local gy = Kit.gy(e.ctx, b, 0, 0)
	for _, side in { -1, 1 } do
		bp:rbox(4.6, 0.25, 6, side * 1.7, gy + 2.2, 0, 0, 0, side * 52, o(Props.orcHide, "detail", { col = false }))
	end
	bp:box(0.4, 0.4, 6.4, 0, gy + 4, 0, o(STAKE, "detail", { col = false }))
	bp:box(4.4, 3.6, 5.6, 0, gy + 1.6, 0, o(Props.orcHide, "shell", { q = false, t = 1 }))
	Kit.skull(bp, 0, gy + 4.1, -3.3, 0.8, 0)
end

-- Salamanders --

local function lavaPool(e: Env.Env, b: Build)
	local bp = b.bp
	for k = 0, 9 do
		local a = k * math.pi / 5
		local lx, lz = math.cos(a) * 3.4, math.sin(a) * 2.8
		bp:rbox(
			1.6,
			0.8,
			1.2,
			lx,
			Kit.gy(e.ctx, b, lx, lz) + 0.2,
			lz,
			bp.rng:float(-8, 8),
			math.deg(-a),
			0,
			o(Props.basalt, "detail", { col = false })
		)
	end
	bp:add("cyl", 0.5, 6.2, 5, 0, 0.05, 0, 0, 0, 90, o(Props.soot, "shell", { q = false }))
	bp:add("cyl", 0.2, 5.4, 4.4, 0, 0.35, 0, 0, 0, 90, lavaGlow())
	bp:add("ball", 1.6, 0.4, 1.2, 1, 0.5, 0.6, 0, 30, 0, o(Props.basalt, "fine")) -- a crust floating on it
	bp:light(0, 2, 0, Props.LAVA, 16, 1.2, "fire")
end

local function scorchedEggs(e: Env.Env, b: Build)
	local bp = b.bp
	bp:add(
		"cyl",
		0.3,
		4.4,
		4.4,
		0,
		Kit.gy(e.ctx, b, 0, 0) + 0.05,
		0,
		0,
		0,
		90,
		o(Props.ashDark, "detail", {
			col = false,
		})
	)
	for k = 1, 5 do
		local a = k * 2 * math.pi / 5 + bp.rng:float(-0.2, 0.2)
		local d = if k == 5 then 0 else 1.1
		local lx, lz = math.cos(a) * d, math.sin(a) * d
		local gy = Kit.gy(e.ctx, b, lx, lz)
		bp:add(
			"ball",
			1.1,
			1.5,
			1.1,
			lx,
			gy + 0.6,
			lz,
			bp.rng:float(-15, 15),
			0,
			bp.rng:float(-15, 15),
			o(EGG_SCORCHED, "detail", { col = false })
		)
		if k % 2 == 1 then
			-- glowing cracks in the shell
			bp:box(0.08, 0.9, 0.12, lx + 0.5, gy + 0.7, lz, ember("fine"))
		end
	end
	-- a hatched shell
	bp:add("ball", 1.1, 0.7, 1.1, 2.2, Kit.gy(e.ctx, b, 2.2, -0.6) + 0.25, -0.6, 180, 0, 20, o(EGG_SCORCHED, "fine"))
end

local function baskingSlab(e: Env.Env, b: Build)
	local bp = b.bp
	bp:rbox(
		6,
		1.2,
		4.2,
		0,
		Kit.gy(e.ctx, b, 0, 0) + 0.2,
		0,
		bp.rng:float(-4, 4),
		0,
		bp.rng:float(-4, 4),
		o(Props.basalt, "shell", { q = false })
	)
	bp:box(4.6, 0.08, 0.2, 0.4, Kit.gy(e.ctx, b, 0, 0) + 0.85, 0.4, ember("fine"))
	Props.scorch(bp, -1, Kit.gy(e.ctx, b, 0, 0) + 0.82, 1.2, 2.4, 0.1)
end

-- Hyenas and vultures --

local function denMound(e: Env.Env, b: Build)
	local bp = b.bp
	local gy = Kit.gy(e.ctx, b, 0, 0)
	bp:add("ball", 9, 4.4, 7, 0, gy - 0.4, 1.2, 0, 0, 0, o(Props.ash, "shell", { q = false }))
	bp:add("ball", 3.2, 2.4, 1.2, 0, gy + 0.8, -2.2, 0, 0, 0, o(Kit.dark, "detail", { col = false }))
	for k = 0, 4 do
		local a = math.pi + (k - 2) * 0.35
		local lx, lz = math.cos(a) * 1 + (k - 2) * 1.2, -3.4 - math.abs(k - 2) * 0.3
		bp:add("ball", 1.8, 0.6, 1.2, lx, Kit.gy(e.ctx, b, lx, lz) + 0.1, lz, 0, k * 30, 0, o(Props.ashDark, "fine"))
	end
	Kit.bones(bp, 2.8, Kit.gy(e.ctx, b, 2.8, -3.6), -3.6, 3)
end

local function gnawedBones(e: Env.Env, b: Build)
	Kit.bones(b.bp, 0, 0, 0, 5, function(lx: number, lz: number): number
		return Kit.gy(e.ctx, b, lx, lz)
	end)
end

local function carcass(e: Env.Env, b: Build)
	Props.carcass(b.bp, 0, Kit.gy(e.ctx, b, 0, 0) - 0.2, 0, b.bp.rng:float(0, 360))
end

local function roostTrunk(_e: Env.Env, b: Build)
	local bp = b.bp
	local h = 11 + bp.rng:float(0, 3)
	bp:rbox(1.2, h, 1.2, 0, h / 2 - 0.5, 0, 4, 0, 6, o(Kit.charred, "shell", { q = false }))
	for k, a in { 30, 150, 260 } do
		local y = h * (0.55 + k * 0.1)
		bp:beam(
			0,
			y,
			0,
			math.cos(math.rad(a)) * 3.2,
			y + 1.6,
			math.sin(math.rad(a)) * 3.2,
			0.4,
			o(Kit.charred, "detail", {
				col = false,
			})
		)
	end
	-- a nest of twigs in the fork, with a feather hanging off it
	local top = h - 0.8
	bp:add("cyl", 0.9, 3.6, 3.6, 0.3, top, 0.4, 0, 0, 90, o(TWIGS, "detail", { col = false }))
	for k = 0, 5 do
		local a = k * math.pi / 3
		bp:beam(
			math.cos(a) * 1.4,
			top + 0.2,
			math.sin(a) * 1.4,
			math.cos(a + 0.8) * 2,
			top + 0.8,
			math.sin(a + 0.8) * 2,
			0.2,
			o(TWIGS, "fine")
		)
	end
	bp:rbox(0.08, 1.2, 0.4, 1.6, top - 0.6, 0.6, 0, 30, 20, o(FEATHER, "fine"))
end

local function feathers(e: Env.Env, b: Build)
	local bp = b.bp
	for k = 1, 6 do
		local lx, lz = bp.rng:float(-2, 2), bp.rng:float(-2, 2)
		bp:rbox(0.08, 0.4, 1.4, lx, Kit.gy(e.ctx, b, lx, lz) + 0.1, lz, 80, k * 50, 0, o(FEATHER, "fine"))
	end
	Kit.bones(bp, 0, Kit.gy(e.ctx, b, 0, 0), 0, 2)
end

-- Golems and imps --

-- A colossal stone head half sunk into the ash, tilted, eyes still glowing.
local function golemHead(e: Env.Env, b: Build)
	local bp = b.bp
	local gy = Kit.gy(e.ctx, b, 0, 0)
	bp:push(0, gy - 2.2, 0, -14, 0, 10)
	bp:box(7, 7, 6.4, 0, 3, 0, o(Props.basalt, "shell", { q = false }))
	bp:box(7.6, 1.2, 7, 0, 6.9, 0, o(Props.ashDark, "detail", { col = false })) -- brow plate
	bp:box(2.4, 2.6, 1, 0, 3.6, -3.5, o(Props.basalt, "detail", { col = false })) -- nose ridge
	for _, side in { -1, 1 } do
		bp:box(1.6, 0.5, 0.2, side * 1.9, 5.2, -3.25, ember("detail", "glow"))
		bp:rbox(0.15, 1.8, 0.12, side * 3.2, 3, -3.22, 0, 0, side * 20, ember("fine", "glow")) -- runes on the cheeks
	end
	bp:box(4, 0.4, 0.3, 0, 1.6, -3.3, o(Kit.dark, "fine")) -- mouth slit
	bp:pop()
	bp:light(0, gy + 4, -4, RUNE, 14, 0.8, "fire")
	rockLump(e, b, 4.6, 2.4, 1.6, Props.ashDark, "detail")
end

-- A colossal stone hand reaching out of the ground: palm, four fingers and a thumb.
local function golemHand(e: Env.Env, b: Build)
	local bp = b.bp
	local gy = Kit.gy(e.ctx, b, 0, 0)
	bp:rbox(4.4, 3, 3, 0, gy + 0.6, 0, 0, 0, 12, o(Props.basalt, "shell", { q = false }))
	for k = 0, 3 do
		local lx = -1.6 + k * 1.05
		local h = 3.6 + (if k == 1 or k == 2 then 0.8 else 0)
		bp:rbox(
			0.9,
			h,
			0.9,
			lx,
			gy + 1.6 + h / 2,
			-0.3 + k * 0.1,
			-18 + k * 4,
			0,
			8,
			o(Props.basalt, "detail", { col = false })
		)
		bp:box(0.15, 0.8, 0.1, lx, gy + 2.6, -0.8, ember("fine", "glow"))
	end
	bp:rbox(0.9, 2.8, 0.9, 2.6, gy + 2, 0.4, 0, 0, -40, o(Props.basalt, "detail", { col = false }))
end

local function runeStone(e: Env.Env, b: Build)
	local bp = b.bp
	local h = 5 + bp.rng:float(0, 2)
	local gy = Kit.gy(e.ctx, b, 0, 0)
	bp:rbox(
		2,
		h,
		1.2,
		0,
		gy + h / 2 - 0.6,
		0,
		bp.rng:float(-6, 6),
		0,
		bp.rng:float(-6, 6),
		o(Props.basalt, "shell", {
			q = false,
		})
	)
	-- glowing angular runes on the face (invented golem script)
	for k = 0, 2 do
		bp:rbox(
			0.18,
			0.9,
			0.1,
			-0.3 + (k % 2) * 0.6,
			gy + 1.4 + k * 1.2,
			-0.62,
			0,
			0,
			if k % 2 == 0 then 25 else -25,
			ember("fine", "glow")
		)
	end
	bp:box(0.9, 0.15, 0.1, 0, gy + h - 1.6, -0.62, ember("fine", "glow"))
end

local function golemShards(e: Env.Env, b: Build)
	local bp = b.bp
	for k = 1, 4 do
		local lx, lz = bp.rng:float(-2.4, 2.4), bp.rng:float(-2, 2)
		local s = bp.rng:float(1.2, 2.2)
		bp:rbox(
			s,
			s * 0.8,
			s,
			lx,
			Kit.gy(e.ctx, b, lx, lz) + s * 0.25,
			lz,
			bp.rng:float(-20, 20),
			k * 40,
			bp.rng:float(-20, 20),
			o(Props.basalt, "detail", { col = false })
		)
		if k == 1 then
			bp:box(0.15, s * 0.6, 0.1, lx, Kit.gy(e.ctx, b, lx, lz) + s * 0.4, lz - s / 2 - 0.02, ember("fine", "glow"))
		end
	end
end

local function charcoalNest(e: Env.Env, b: Build)
	local bp = b.bp
	local gy = Kit.gy(e.ctx, b, 0, 0)
	bp:add("cyl", 1, 5.6, 5.6, 0, gy + 0.2, 0, 0, 0, 90, o(Kit.charred, "shell", { q = false }))
	for k = 0, 7 do
		local a = k * math.pi / 4
		bp:beam(
			math.cos(a) * 2.2,
			gy + 0.5,
			math.sin(a) * 2.2,
			math.cos(a + 0.9) * 2.9,
			gy + 1.3,
			math.sin(a + 0.9) * 2.9,
			0.35,
			o(Kit.charred, "detail", { col = false })
		)
	end
	Props.embers(bp, 0, gy + 0.5, 0, 1.4, true)
end

local function fumarole(e: Env.Env, b: Build)
	local bp = b.bp
	local gy = Kit.gy(e.ctx, b, 0, 0)
	bp:add("cyl", 3.6, 2.8, 2.8, 0, gy + 1.4, 0, 0, 0, 90, o(Props.basalt, "shell", { q = false }))
	bp:add("cyl", 1.6, 1.8, 1.8, 0, gy + 3.8, 0, 0, 0, 90, o(Props.soot, "detail", { col = false }))
	bp:box(1, 0.3, 1, 0, gy + 4.7, 0, ember("detail", "vent"))
	Props.embers(bp, 2.4, Kit.gy(e.ctx, b, 2.4, 1), 1, 0.8)
end

-- Scorpions and the tombs --

local function burrows(e: Env.Env, b: Build)
	local bp = b.bp
	Props.burrow(bp, 0, Kit.gy(e.ctx, b, 0, 0), 0)
	bp:add(
		"ball",
		6,
		1.6,
		4,
		-1.6,
		Kit.gy(e.ctx, b, -1.6, 2.6) - 0.4,
		2.6,
		0,
		20,
		0,
		o(SAND_DRIFT, "detail", {
			col = false,
		})
	)
end

local function oldBones(e: Env.Env, b: Build)
	local bp = b.bp
	-- the ribs of something big, bleached, half in the sand
	for k = -2, 2 do
		bp:rbox(
			0.5,
			5,
			0.5,
			k * 1.4,
			Kit.gy(e.ctx, b, k * 1.4, 0) + 1.6,
			0,
			0,
			0,
			24 + math.abs(k) * 4,
			o(Kit.oldBone, "detail", {
				col = false,
			})
		)
	end
	bp:box(7, 0.7, 0.7, 0, Kit.gy(e.ctx, b, 0, 1.4) + 0.3, 1.4, o(Kit.oldBone, "detail", { col = false }))
	Kit.bones(bp, 2.6, Kit.gy(e.ctx, b, 2.6, -2), -2, 2)
end

-- A tomb entrance set into a sand mound: jambs, lintel, a dark door, steps down, two urns.
local function tombEntrance(e: Env.Env, b: Build)
	local bp = b.bp
	local gy = Kit.gy(e.ctx, b, 0, 0)
	bp:add("ball", 12, 6, 9, 0, gy - 1, 3.4, 0, 0, 0, o(SAND_DRIFT, "shell", { q = false }))
	for _, side in { -1, 1 } do
		bp:box(1.4, 6, 1.6, side * 2.4, gy + 2.6, -0.6, o(Props.sandstone, "shell", { q = false }))
		Props.urn(bp, side * 4, Kit.gy(e.ctx, b, side * 4, -2.2), -2.2)
	end
	bp:box(6.4, 1.2, 2, 0, gy + 6, -0.6, o(Props.paleStone, "detail", { col = false }))
	bp:box(3.4, 4.6, 0.4, 0, gy + 2.2, 0.2, o(Kit.dark, "detail", { col = false }))
	for k = 0, 2 do
		bp:box(4.2, 0.4, 1, 0, gy - 0.1 - k * 0.3, -1.6 - k, o(Props.sandstone, "detail", { col = false }))
	end
	bp:box(1.4, 0.3, 0.1, 0, gy + 6, -1.62, o(Props.gold, "fine")) -- a sun disc over the door (the tomb builders' mark)
end

local function sarcophagus(e: Env.Env, b: Build)
	Props.sarcophagus(b.bp, 0, Kit.gy(e.ctx, b, 0, 0) - 0.3, 0, b.bp.rng:float(-15, 15), b.bp.rng:chance(0.5))
end

local function urns(e: Env.Env, b: Build)
	local bp = b.bp
	for k = 0, 3 do
		local lx, lz = -1.5 + k, (k % 2) * 0.8
		Props.urn(bp, lx, Kit.gy(e.ctx, b, lx, lz), lz)
	end
	bp:rbox(0.08, 1.6, 1.8, 0.4, Kit.gy(e.ctx, b, 0.4, -1) + 0.1, -1, 80, 30, 0, o(Props.linen, "fine"))
end

local function brokenColumn(e: Env.Env, b: Build)
	Props.column(b.bp, 0, Kit.gy(e.ctx, b, 0, 0), 0, 9, Props.sandstone, true)
end

-- Wyverns and basilisks --

-- A rock spire (stacked, twisting blocks) with a nest and eggs on its top.
local function wyvernSpire(e: Env.Env, b: Build)
	local bp = b.bp
	local h = 0
	local sw = if e.T.themeAt(b.at.x, b.at.z) == "crags" then Props.rust else Props.basalt
	for k = 0, 3 do
		local s = 5.6 - k * 0.9
		local seg = 4.4
		bp:rbox(
			s,
			seg,
			s * 0.9,
			bp.rng:float(-0.4, 0.4),
			h + seg / 2 - 0.8,
			bp.rng:float(-0.4, 0.4),
			0,
			k * 23,
			bp.rng:float(-4, 4),
			o(sw, if k < 2 then "shell" else "detail", { q = false, col = k < 2 })
		)
		h += seg - 0.6
	end
	local top = h - 0.4
	bp:add("cyl", 1, 5.4, 5.4, 0, top, 0, 0, 0, 90, o(TWIGS, "detail", { col = false }))
	for k = 0, 7 do
		local a = k * math.pi / 4
		bp:beam(
			math.cos(a) * 2.2,
			top + 0.3,
			math.sin(a) * 2.2,
			math.cos(a + 0.9) * 2.9,
			top + 1.1,
			math.sin(a + 0.9) * 2.9,
			0.25,
			o(TWIGS, "fine")
		)
	end
	for k = 1, 3 do
		bp:add(
			"ball",
			1,
			1.4,
			1,
			(k - 2) * 1.1,
			top + 1.1,
			(k % 2) * 0.6,
			0,
			0,
			0,
			o(EGG_WYVERN, "detail", { col = false })
		)
	end
	-- shed scales and bones at the foot
	for k = 1, 3 do
		local lx, lz = 3.6 + k * 0.6, -1 + k
		bp:rbox(0.9, 0.08, 1.2, lx, Kit.gy(e.ctx, b, lx, lz) + 0.05, lz, 0, k * 40, 0, o(Props.scale, "fine"))
	end
	Kit.bones(bp, -3.6, Kit.gy(e.ctx, b, -3.6, 2), 2, 2)
end

local function petrified(e: Env.Env, b: Build)
	local bp = b.bp
	if bp.rng:chance(0.3) then
		Props.ox(bp, 0, Kit.gy(e.ctx, b, 0, 0) - 0.3, 0, bp.rng:float(0, 360), Props.petrified, "detail")
	else
		Props.person(bp, 0, Kit.gy(e.ctx, b, 0, 0) - 0.2, 0, bp.rng:float(0, 360), bp.rng:float(0, 1), Props.petrified)
	end
end

local function boulders(e: Env.Env, b: Build)
	rockLump(e, b, 0, 0, 3.2, Props.rust, "shell")
	rockLump(e, b, 2.6, 1.2, 1.4, Props.rust)
	rockLump(e, b, -2, 1.6, 1.1, Props.rust)
	-- a shed basilisk skin draped between them
	b.bp:rbox(3.4, 0.1, 1.2, 0.8, Kit.gy(e.ctx, b, 0.8, -2) + 0.2, -2, 0, 20, 6, o(Props.petrified, "fine"))
end

-- Themes: props on a ring round the home (angle in radians from the home's own turn, distance, footprint radius).
type Item = { draw: Draw, a: number, d: number, r: number, name: string }

local function item(name: string, draw: Draw, a: number, d: number, r: number): Item
	return { name = name, draw = draw, a = a, d = d, r = r }
end

local THEME_ITEMS: { [string]: { Item } } = {
	basking = {
		item("LavaPool", lavaPool, 0, 14, 4),
		item("ScorchedEggs", scorchedEggs, 2.1, 12, 3),
		item("BaskingSlab", baskingSlab, 4.2, 14, 4),
		item("ScorchedEggs", scorchedEggs, 3.2, 13, 3),
		item("BaskingSlab", baskingSlab, 1.1, 16, 4),
	},
	hyenaDen = {
		item("DenMound", denMound, 0, 15, 6),
		item("GnawedBones", gnawedBones, 1.8, 12, 3),
		item("Carcass", carcass, 3.3, 14, 4),
		item("GnawedBones", gnawedBones, 4.6, 12, 3),
	},
	vultureRoost = {
		item("RoostTrunk", roostTrunk, 0, 14, 3),
		item("RoostTrunk", roostTrunk, 2.4, 15, 3),
		item("Carcass", carcass, 1.2, 12, 4),
		item("Feathers", feathers, 3.8, 12, 3),
		item("Feathers", feathers, 5, 13, 3),
	},
	drumYard = {
		item("WarDrum", warDrum, 0, 14, 4),
		item("PalisadeArc", palisadeArc, 1.6, 18, 6),
		item("PalisadeArc", palisadeArc, 4.7, 18, 6),
		item("Brazier", brazier, 3.1, 13, 2),
		item("OrcTent", orcTent, 2.4, 17, 4),
	},
	forgePit = {
		item("ForgePit", forgePit, 0, 13, 4),
		item("Anvil", anvil, 1.3, 12, 3),
		item("WeaponHeap", weaponHeap, 2.7, 13, 3),
		item("PalisadeArc", palisadeArc, 4.2, 18, 6),
		item("Anvil", anvil, 5.4, 13, 3),
	},
	trophyYard = {
		item("TrophyRack", trophyRack, 0, 14, 4),
		item("TrophyRack", trophyRack, 2.1, 14, 4),
		item("WeaponHeap", weaponHeap, 1.05, 13, 3),
		item("PalisadeArc", palisadeArc, 3.6, 18, 6),
		item("Brazier", brazier, 4.9, 12, 2),
	},
	golemStatue = {
		item("GolemHead", golemHead, 0, 15, 5),
		item("GolemHand", golemHand, 2.3, 14, 4),
		item("RuneStone", runeStone, 3.6, 13, 2),
		item("RuneStone", runeStone, 4.8, 13, 2),
		item("GolemShards", golemShards, 1.2, 13, 3),
	},
	runeCircle = {
		item("RuneStone", runeStone, 0, 13, 2),
		item("RuneStone", runeStone, 1.05, 13, 2),
		item("RuneStone", runeStone, 2.1, 13, 2),
		item("RuneStone", runeStone, 3.15, 13, 2),
		item("RuneStone", runeStone, 4.2, 13, 2),
		item("RuneStone", runeStone, 5.25, 13, 2),
		item("GolemShards", golemShards, 0.5, 17, 3),
		item("GolemShards", golemShards, 3.7, 17, 3),
	},
	impNest = {
		item("CharcoalNest", charcoalNest, 0, 13, 3),
		item("Fumarole", fumarole, 1.6, 14, 3),
		item("LavaPool", lavaPool, 3.2, 14, 4),
		item("Fumarole", fumarole, 4.6, 13, 3),
		item("CharcoalNest", charcoalNest, 5.6, 15, 3),
	},
	burrows = {
		item("Burrow", burrows, 0, 13, 4),
		item("Burrow", burrows, 2.1, 13, 4),
		item("Burrow", burrows, 4.2, 13, 4),
		item("OldBones", oldBones, 1.05, 16, 4),
		item("GnawedBones", gnawedBones, 3.15, 12, 3),
	},
	tombEntrance = {
		item("TombEntrance", tombEntrance, 0, 16, 6),
		item("Sarcophagus", sarcophagus, 1.9, 13, 4),
		item("Urns", urns, 4.4, 12, 2),
		item("BrokenColumn", brokenColumn, 3.2, 14, 4),
	},
	sarcophagi = {
		item("Sarcophagus", sarcophagus, 0, 13, 4),
		item("Sarcophagus", sarcophagus, 1.3, 13, 4),
		item("Sarcophagus", sarcophagus, 2.6, 13, 4),
		item("Urns", urns, 3.9, 12, 2),
		item("BrokenColumn", brokenColumn, 5.1, 15, 4),
	},
	wyvernSpire = {
		item("WyvernSpire", wyvernSpire, 0, 15, 4),
		item("WyvernSpire", wyvernSpire, 3, 16, 4),
		item("Boulders", boulders, 1.5, 14, 4),
		item("GnawedBones", gnawedBones, 4.5, 12, 3),
	},
	basiliskLair = {
		item("Petrified", petrified, 0, 13, 3),
		item("Petrified", petrified, 1.2, 14, 3),
		item("Boulders", boulders, 2.5, 15, 4),
		item("Petrified", petrified, 3.8, 13, 3),
		item("Boulders", boulders, 5, 15, 4),
	},
}

Grounds.THEME_ITEMS = THEME_ITEMS

-- Whether a prop of footprint `r` can stand at (x, z) for a home of `area` (see the header).
function Grounds.propOk(
	e: Env.Env,
	area: AreaTypes.Area,
	homes: { Home },
	keep: Keep,
	taken: { AreaTypes.Circle },
	x: number,
	z: number,
	r: number
): boolean
	local T = e.T
	if not inRect(area.rect, x, z, r + 2) or not T.inside(x, z, r + 6) then
		return false
	end
	if AreaSpawns.nearRoad(e.areas.roads, x, z, r + 4) or T.roadDistance(x, z) < r + 4 then
		return false
	end
	if not Env.isClear(e, x, z, r) or inCircles(taken, x, z, r) then
		return false
	end
	if inCircles(e.areas.lakes, x, z, r + 4) or inCircles(e.areas.avoid, x, z, r) then
		return false
	end
	if inCircles(reserved(e), x, z, r) then
		return false
	end
	for _, h in homes do
		if (x - h.x) ^ 2 + (z - h.z) ^ 2 < (h.r + r) ^ 2 then
			return false
		end
	end
	if near(keep.trees, x, z, r + 3) or near(keep.nodes, x, z, r + 4) or near(keep.spawns, x, z, r + 9) then
		return false
	end
	if not Env.safe(e, x, z, r + 12) or T.rockAt(x, z) then
		return false
	end
	for _, d in { { 0, 0 }, { r, 0 }, { -r, 0 }, { 0, r }, { 0, -r } } do
		if T.slope(x + d[1], z + d[2], 2) > 0.5 then
			return false
		end
	end
	return true
end

local function partsOf(b: Build): (number, number)
	local all, shell = #b.bp.pieces, 0
	for _, p in b.bp.pieces do
		if p.lod == "shell" then
			shell += 1
		end
	end
	return all, shell
end

-- The set dressing of every home, in home order: each prop on its ring spot or a nudged one (angle +-0.25, distance
-- +-3), facing the home's middle; a prop that fits nowhere, or would break its area's BUDGET, is left out.
function Grounds.dress(e: Env.Env, homes: { Home }, keep: Keep): { Build }
	local out: { Build } = {}
	local taken: { AreaTypes.Circle } = {}
	local used: { [string]: { parts: number, shell: number } } = {}
	local areaById: { [string]: AreaTypes.Area } = {}
	for _, area in e.areas.areas do
		areaById[area.id] = area
	end
	for _, home in homes do
		local area = areaById[home.area]
		local items = THEME_ITEMS[home.theme]
		if not area or not items then
			continue
		end
		local budget = used[area.id] or { parts = 0, shell = 0 }
		used[area.id] = budget
		local turn = (Rng.seedOf(home.id) % 628) / 100
		for i, it in items do
			local spot: { number }? = nil
			for _, nudge in { { 0, 0 }, { 0.25, 0 }, { -0.25, 0 }, { 0, 3 }, { 0, -3 }, { 0.4, 2 }, { -0.4, 2 } } do
				local a = turn + it.a + nudge[1]
				local d = it.d + nudge[2]
				local x = math.floor((home.x + math.cos(a) * d) * 10 + 0.5) / 10
				local z = math.floor((home.z + math.sin(a) * d) * 10 + 0.5) / 10
				if Grounds.propOk(e, area, homes, keep, taken, x, z, it.r) then
					spot = { x, z }
					break
				end
			end
			if not spot then
				continue
			end
			local x, z = spot[1], spot[2]
			local rot = math.deg(math.atan2(-(home.x - x), -(home.z - z)))
			local b = Kit.build(e.ctx, `Ground_{home.id}_{i}_{it.name}`, "ground", x, z, rot)
			it.draw(e, b)
			local all, shell = partsOf(b)
			if budget.parts + all > Grounds.BUDGET.parts or budget.shell + shell > Grounds.BUDGET.shell then
				continue
			end
			budget.parts += all
			budget.shell += shell
			table.insert(taken, { x = x, z = z, r = it.r })
			table.insert(out, b)
		end
	end
	return out
end

return Grounds
