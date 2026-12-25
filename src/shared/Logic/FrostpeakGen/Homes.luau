--!strict
-- Homes of the Frost Peaks' monsters (open world prototype, docs/zespol/swiat/PLAN.md §10, owner 2026-12-15: "every
-- hunting ground looks and works like the home of its monsters"): the set dressing of every hunting ground, in its
-- monsters' own style, on top of the landmarks the generator already builds:
--   valley     ice wolves and snow leopards: dens dug into snow mounds, gnawed bones and antlers, scent stones with
--              claw marks, the leopards' flat-topped perches,
--   slopes     yeti: caves under rock lintels with a bone hoard and a pile of frozen fish at the mouth, heaps of
--              hoarded bones, frozen fish piles, heaps of throwing snowballs,
--   harpyrocks harpies: nests of twigs on rock pillars full of eggs and shiny junk, ground hoards of stolen shiny
--              things (goblets, coins, a climber's axe and rope), feather drifts with torn packs,
--   pass       frost giants: giant-size stone chairs and tables (a bowl, a mug, a gnawed bone), huge cairns with a rune,
--              standing giant statues, giant clubs leaning on rocks,
--   lake       ice elementals: crystal clusters and rings of ice shards round a glowing core; the mammoths' shed tusks,
--   tundra     mammoths: herd paths of big round prints along the herds' routes, shed tusks with a skull, rubbing
--              stones with tufts of fur, a mammoth skeleton (bones only); the giants' huge spears stuck in the snow,
--   temple     dragonspawn and frozen knights: slabs and floor circles of an invented draconic sigil (a broken ring,
--              three claw strokes, a diamond eye; no real religious symbol), cult banners, scale offerings, frozen
--              knights' armour,
--   icewatch   frozen knights: ruined wall stretches with crenellations and fallen blocks, the order's frozen banners,
--              stake barricades, frozen weapon racks; elemental rings,
--   wyrmspire  frost wyrms: nests of snow ridges with eggs, shed scales and skin, rocks gouged by claws, the
--              dragonspawn's sigil slabs.
-- Nothing with blood (bones, fur and feathers only).
--
-- `Homes.plan(env, builds, on)` is the pure planner: with the layout off it plans nothing; on, every piece of a
-- hunting ground's list stands inside its area (AREA_MARGIN), off the roads (ROAD_GAP), off every spawn point (the
-- generated groups, the hideouts and the packs' rest points, SPAWN_GAP), the NPC places and quest anchors, the cave
-- mouths, the ice, water and crevasses, on gentle ground (no more than FLAT_RISE between the lowest and highest
-- ground under it), clear of every solid piece the generator already built (trees included) and of each other; an
-- area stops placing once its BUDGET of parts (shell and all) would be passed. Dens and nests stand near the packs'
-- homes (Logic/FrostPacks), the herd paths along the herds' routes. FrostpeakGen.all adds the Builds (named Home_*) and
-- the life points after everything else, so nothing earlier moves. Pure (Lune).

local AreaSpawns = require("../AreaSpawns")
local Env = require("./Env")
local FrostPacks = require("../FrostPacks")
local Kit = require("../WorldGen/Kit")
local Maps = require("../../Data/Maps")
local Packs = require("../../Data/Packs")
local Props = require("./Props")
local Rng = require("../Rng")
local WorldBossArena = require("../WorldGen/WorldBossArena")
local WorldModels = require("../WorldModels")
local Steps = require("../Steps")

local o = Kit.o

local Homes = {}

type Build = Kit.Build
type BP = Kit.BP

export type Spot = { area: string, kind: string, x: number, z: number, rot: number, r: number, name: string }
export type Parts = { shell: number, detail: number, fine: number, lights: number }
export type Plan = {
	builds: { Build },
	spots: { Spot },
	life: { Kit.Life },
	parts: { [string]: Parts }, -- per area id
}

-- Part budget of one hunting ground (server shell, every level together, lights).
Homes.BUDGET = table.freeze({ shell = 30, total = 320, lights = 3 })
-- 2026-12-25: the grounds that grew to about twice their size (LARGE) have twice the scenes and the budget for them, so
-- the pieces near one camera stay as they were.
Homes.LARGE_BUDGET = table.freeze({ shell = 54, total = 620, lights = 5 })
Homes.LARGE = table.freeze({
	frostpeak_valley = true,
	frostpeak_pass = true,
	frostpeak_lake = true,
	frostpeak_icewatch = true,
	frostpeak_slopes = true,
	frostpeak_harpyrocks = true,
} :: { [string]: boolean })

function Homes.budget(areaId: string): { shell: number, total: number, lights: number }
	return if Homes.LARGE[areaId] then Homes.LARGE_BUDGET else Homes.BUDGET
end
Homes.AREA_MARGIN = 4 -- a piece's footprint stays this far inside its area's rect
Homes.ROAD_GAP = 4 -- studs between a footprint and a road's edge
Homes.SPAWN_GAP = 10 -- studs between a footprint and a spawn point (a group stands in a circle of 5-8)
Homes.SPOT_GAP = 6 -- studs between a footprint and an NPC place, a quest anchor, an arrival or a respawn point
Homes.CAVE_GAP = 30 -- studs between a footprint and a cave mouth
Homes.FLAT_RISE = 2.5 -- the most the ground may rise under a footprint
Homes.TRIES = 90 -- candidate places per piece

local SNOW = Props.snow
local DARK = { c = "#0E1116", m = "SmoothPlastic" }
local FISH = { c = "#7F98A8", m = "SmoothPlastic" }
local EGG = { c = "#D8DCC8", m = "SmoothPlastic" }
local WYRM_EGG = { c = "#CFE4EE", m = "SmoothPlastic" }
local GLASS = { c = "#CFE8F0", m = "Glass" }
local SIGIL = { c = Props.ICEFIRE, m = "Neon" }

-- Builders ---------------------------------------------------------------------------------------------------------
-- Each draws one piece of set dressing into a Build standing on the ground at its spot (front = local -Z). `g(lx, lz)`
-- is the ground under a local point, relative to the Build's frame.

type Ground = (lx: number, lz: number) -> number
type Builder = (bp: BP, g: Ground) -> ()

local function disc(bp: BP, x: number, y: number, z: number, d: number, sw: Kit.Swatch, lod: any?)
	bp:add("cyl", 0.12, d, d, x, y + 0.04, z, 0, 0, 90, o(sw, lod or "fine", { col = false }))
end

-- The invented draconic sigil, flat on the -Z face of a frame (or on the floor with `floor`): a ring broken in three
-- places, three claw strokes through it, a diamond eye in the middle.
local function sigil(bp: BP, x: number, y: number, z: number, s: number, floor: boolean?)
	if floor then
		bp:push(x, y + 0.05, z, -90, 0, 0)
	else
		bp:push(x, y, z, 0, 0, 0)
	end
	for k = 0, 8 do
		if k % 3 ~= 2 then
			local a = k * 2 * math.pi / 9
			bp:rbox(
				0.9 * s,
				0.22 * s,
				0.08,
				math.cos(a) * 1.4 * s,
				math.sin(a) * 1.4 * s,
				0,
				0,
				0,
				math.deg(a) + 90,
				o(SIGIL, "fine", { col = false, jitter = 0 })
			)
		end
	end
	for k = -1, 1 do
		bp:rbox(0.18 * s, 3 * s, 0.08, k * 0.6 * s, 0, -0.02, 0, 0, 18, o(SIGIL, "fine", { col = false, jitter = 0 }))
	end
	bp:rbox(0.6 * s, 0.6 * s, 0.1, 0, 0, -0.04, 0, 0, 45, o(SIGIL, "detail", { col = false, jitter = 0 }))
	bp:pop()
end

local function wolfDen(bp: BP, g: Ground)
	local y = g(0, 1.5)
	bp:add("ball", 10, 5, 9, 0, y + 0.4, 1.5, 0, 0, 0, o(SNOW, "shell", { q = false }))
	bp:add("ball", 3.6, 2.8, 2.4, 0, g(0, -2.6) + 0.9, -2.6, 0, 0, 0, o(DARK, "detail", { col = false }))
	for _, side in { -1, 1 } do
		Kit.rock(bp, side * 3, g(side * 3, -2.4) - 0.3, -2.4, 1.4, Props.frostStone, "detail")
	end
	disc(bp, 0, g(0, -6), -6, 7, Props.trackColor)
	Kit.bones(bp, 1.2, g(1.2, -5.5), -5.5, 3, g)
	Props.fur(bp, -2.2, g(-2.2, -3.4) + 0.8, -3.4, Props.wolfFur)
	Props.fur(bp, 2.6, g(2.6, -1) + 1.4, -1, Props.wolfFur)
	Props.tracks(bp, g, 0, -8, 0, 5, 1.2, 1.8)
end

local function gnawedBones(bp: BP, g: Ground)
	Kit.bones(bp, 0, g(0, 0), 0, 5, g)
	-- an antlered deer skull
	local y = g(-1.4, 0.8)
	Kit.skull(bp, -1.4, y - 0.05, 0.8, 1.1, 200)
	for _, side in { -1, 1 } do
		bp:beam(-1.4 + side * 0.3, y + 0.9, 0.9, -1.4 + side * 1.4, y + 2.2, 1.3, 0.18, o(Kit.oldBone, "fine"))
		bp:beam(-1.4 + side * 1.4, y + 2.2, 1.3, -1.4 + side * 1.6, y + 2.9, 0.6, 0.14, o(Kit.oldBone, "fine"))
	end
end

local function markingStone(bp: BP, g: Ground)
	local y = g(0, 0)
	Kit.rock(bp, 0, y - 0.3, 0, 2.6, Props.frostStone, "shell")
	Kit.claws(bp, 0, y + 1.3, -1.45, 0.8)
	Props.snowCap(bp, 0, y + 1.9, 0, 2.2, 2, "fine")
	Props.fur(bp, 1.4, y + 0.6, -1, Props.wolfFur)
	Props.tracks(bp, g, 0.5, -2.5, 20, 4, 1.2, 1.8)
end

local function leopardPerch(bp: BP, g: Ground)
	local y = g(0, 0)
	Props.boulder(bp, 0, y, 0, 3.8)
	bp:rbox(4.6, 0.6, 3.6, 0, y + 2.9, 0.2, 0, 15, 4, o(Props.paleStone, "detail", { col = false }))
	Props.fur(bp, 1.6, y + 3.3, 0.4, Props.leopardFur)
	Props.fur(bp, -2.6, y + 1, -1.2, Props.leopardFur)
	Kit.bones(bp, 2.8, g(2.8, -3), -3, 2, g)
end

local function fishPile(bp: BP, g: Ground, x: number?, z: number?)
	local cx, cz = x or 0, z or 0
	local y = g(cx, cz)
	disc(bp, cx, y, cz, 3.6, Props.ice, "detail")
	local rng = bp.rng
	for k = 1, 7 do
		local a = k * 0.9
		local d = if k == 1 then 0 else 0.9
		local fx, fz = cx + math.cos(a) * d, cz + math.sin(a) * d
		local fy = y + 0.25 + (if k == 1 then 0.4 else 0)
		bp:add(
			"ball",
			1.6,
			0.45,
			0.6,
			fx,
			fy,
			fz,
			0,
			math.deg(a) + rng:float(-30, 30),
			0,
			o(FISH, if k <= 2 then "detail" else "fine", { col = false })
		)
		bp:rbox(
			0.1,
			0.5,
			0.5,
			fx + math.cos(a) * 0.9,
			fy,
			fz - math.sin(a) * 0.9,
			45,
			math.deg(a),
			0,
			o(FISH, "fine", { col = false })
		)
	end
	Props.snowCap(bp, cx, y + 0.8, cz, 1.6, 1.4, "fine")
end

local function boneHoard(bp: BP, g: Ground)
	local y = g(0, 0)
	local rng = bp.rng
	for k = 1, 6 do
		local a = k * 1.1
		bp:rbox(
			rng:float(4, 6),
			0.6,
			0.6,
			math.cos(a) * 0.8,
			y + 0.3 + k * 0.18,
			math.sin(a) * 0.8,
			0,
			math.deg(a) * 1.7,
			rng:float(-10, 10),
			o(Kit.oldBone, if k <= 2 then "detail" else "fine", { col = false })
		)
	end
	Kit.skull(bp, 1.2, y + 0.9, -1, 1.6, 190)
	Kit.skull(bp, -1.5, g(-1.5, 1.2), 1.2, 1.3, 40)
	-- a rib cage arching over the heap
	for k = -1, 1 do
		bp:beam(k * 0.9 - 1.6, y + 0.1, -0.6, k * 0.9 - 1.2, y + 2.2, 0.5, 0.25, o(Kit.bone, "fine"))
		bp:beam(k * 0.9 - 1.2, y + 2.2, 0.5, k * 0.9 - 0.8, y + 0.1, 1.6, 0.25, o(Kit.bone, "fine"))
	end
end

local function snowballHeap(bp: BP, g: Ground)
	local y = g(0, 0)
	bp:add("ball", 2.4, 2.2, 2.4, 0, y + 0.9, 0, 0, 0, 0, o(SNOW, "shell", { q = false }))
	for k = 0, 4 do
		local a = k * 2 * math.pi / 5
		bp:add(
			"ball",
			1.6,
			1.5,
			1.6,
			math.cos(a) * 1.6,
			g(math.cos(a) * 1.6, math.sin(a) * 1.6) + 0.6,
			math.sin(a) * 1.6,
			0,
			0,
			0,
			o(SNOW, "detail", { col = false })
		)
	end
	bp:add("ball", 1.4, 1.3, 1.4, 0, y + 2.4, 0, 0, 0, 0, o(SNOW, "detail", { col = false }))
	Kit.rock(bp, 2.6, g(2.6, 1) - 0.2, 1, 0.9, Props.frostStone, "detail")
	Props.tracks(bp, g, -1, -2.2, 160, 3, 2.4, 3)
end

local function yetiCave(bp: BP, g: Ground)
	local y = math.min(g(-4, 0), g(4, 0), g(0, 0))
	for _, side in { -1, 1 } do
		Kit.rock(bp, side * 4.2, y - 0.8, 0.6, 5, Props.frostStone, "shell")
	end
	bp:rbox(13, 3, 6.5, 0, y + 6.6, 0.8, 0, 0, 3, o(Props.frostStone, "shell", { q = false }))
	bp:box(6, 5.4, 1, 0, y + 2.6, 2.8, o(DARK, "detail", { col = false }))
	Props.icicles(bp, 0, y + 5.1, -2.5, 9, 7, 1.6, "fine")
	Props.snowCap(bp, 0, y + 8.1, 0.8, 12, 6, "detail")
	Kit.bones(bp, -4.5, g(-4.5, -4.5), -4.5, 4, g)
	fishPile(bp, g, 4.6, -4.4)
	Props.tracks(bp, g, 0, -4, 0, 5, 2.4, 3)
	Props.fur(bp, 3.2, y + 3, -1.6, Props.yetiFur)
end

local function harpyNest(bp: BP, g: Ground)
	local y = g(0, 0)
	Kit.rock(bp, 0, y - 0.6, 0, 5, Props.frostStone, "shell")
	Kit.rock(bp, 0.4, y + 2.6, 0.2, 4, Props.frostStone, "shell")
	Kit.rock(bp, 0, y + 5.4, 0, 3.4, Props.frostStone, "detail")
	local top = y + 8
	for k = 0, 9 do
		local a = k * 2 * math.pi / 10
		bp:rbox(
			3.4,
			0.35,
			0.35,
			math.cos(a) * 1.9,
			top + (k % 2) * 0.3,
			math.sin(a) * 1.9,
			0,
			90 - math.deg(a),
			(k % 3 - 1) * 8,
			o(Kit.deadBark, if k < 4 then "detail" else "fine", { col = false })
		)
	end
	disc(bp, 0, top - 0.2, 0, 3.4, Kit.straw, "detail")
	for k = 0, 2 do
		local a = k * 2.1
		bp:add(
			"ball",
			0.9,
			1.2,
			0.9,
			math.cos(a) * 0.7,
			top + 0.5,
			math.sin(a) * 0.7,
			0,
			0,
			10,
			o(EGG, "fine", { col = false })
		)
	end
	-- the shiny junk: coins, a helmet, a mirror shard
	for k = 1, 4 do
		bp:add(
			"cyl",
			0.12,
			0.6,
			0.6,
			1.4 - k * 0.4,
			top + 0.25,
			-1.3,
			0,
			0,
			90 + k * 12,
			o(Props.gold, "fine", { col = false })
		)
	end
	bp:add("ball", 1.2, 0.8, 1.3, -1.2, top + 0.45, 0.9, 0, 30, 0, o(Props.iron, "fine", { col = false }))
	bp:rbox(0.9, 1.2, 0.08, 1.3, top + 0.7, 0.8, 10, 40, 20, o(GLASS, "fine", { col = false }))
	bp:rbox(0.12, 1.4, 0.5, -1.8, top + 0.6, -0.6, 20, 30, 0, o(Props.harpyFeather, "fine", { col = false }))
end

local function shinyHoard(bp: BP, g: Ground)
	local y = g(0, 0)
	-- a goblet on its side, coins, a broken lantern, a climber's coiled rope and ice axe
	bp:add("cyl", 1, 0.8, 0.8, -0.8, y + 0.4, 0.2, 0, 30, 0, o(Props.gold, "detail", { col = false }))
	bp:add("ball", 0.9, 0.7, 0.9, -1.4, y + 0.45, 0.4, 0, 0, 0, o(Props.gold, "fine", { col = false }))
	for k = 1, 6 do
		bp:add(
			"cyl",
			0.1,
			0.55,
			0.55,
			0.3 + (k % 3) * 0.45,
			g(0.3, 0) + 0.06 + k * 0.03,
			-0.6 + (k // 3) * 0.5,
			0,
			0,
			90,
			o(Props.gold, "fine", { col = false })
		)
	end
	bp:rbox(0.8, 1.2, 0.8, 1.4, y + 0.4, 1, 70, 20, 0, o(Props.iron, "fine", { col = false }))
	bp:add("cyl", 0.4, 1.8, 1.8, -0.4, g(-0.4, -1.6) + 0.2, -1.6, 0, 0, 90, o(Kit.rope, "fine", { col = false }))
	bp:beam(1.6, y + 0.15, -1.6, 0.2, y + 0.4, -2.6, 0.18, o(Props.frozenWood, "fine"))
	bp:rbox(0.9, 0.2, 0.3, 0.2, y + 0.45, -2.6, 0, 30, 0, o(Props.iron, "fine", { col = false }))
	Kit.rock(bp, 1.8, g(1.8, -0.4) - 0.3, -0.4, 1, Props.frostStone, "detail")
end

local function featherDrift(bp: BP, g: Ground)
	local rng = bp.rng
	for k = 1, 8 do
		local a, d = k * 0.8, rng:float(0.4, 2.2)
		local fx, fz = math.cos(a) * d, math.sin(a) * d
		bp:rbox(
			0.1,
			1.6,
			0.5,
			fx,
			g(fx, fz) + 0.5,
			fz,
			rng:float(-25, 25),
			math.deg(a),
			rng:float(-25, 25),
			o(Props.harpyFeather, if k <= 2 then "detail" else "fine", { col = false })
		)
	end
	local y = g(1.4, 1)
	bp:rbox(1.6, 1.1, 1, 1.4, y + 0.4, 1, 0, 25, 12, o(Props.hide, "detail", { col = false }))
	bp:rbox(1.4, 0.1, 0.9, 1.6, y + 1, 0.3, 40, 25, 0, o(Props.hide, "fine", { col = false }))
	Props.snowCap(bp, 1.4, y + 0.95, 1, 1.4, 0.8, "fine")
end

local function giantChair(bp: BP, g: Ground)
	local y = math.min(g(-3, -2.5), g(3, -2.5), g(-3, 2.5), g(3, 2.5))
	bp:rbox(7.5, 1.2, 6.5, 0, y + 5.4, 0, 0, 0, 0, o(Props.frostStone, "shell", { q = false }))
	bp:box(7.5, 8, 1.2, 0, y + 9.4, 2.7, o(Props.frostStone, "shell", { q = false }))
	for _, p in { { -3, -2.5 }, { 3, -2.5 }, { -3, 2.5 }, { 3, 2.5 } } do
		bp:box(1.5, 5, 1.5, p[1], y + 2.5, p[2], o(Props.darkStone, "detail", { col = false }))
	end
	bp:rbox(5, 0.3, 4.4, 0.4, y + 6.1, -0.4, 0, 10, 0, o(Props.mammothFur, "detail", { col = false }))
	Props.snowCap(bp, 0, y + 13.4, 2.7, 7, 1.2, "fine")
	Props.snowCap(bp, 0, y + 6, 0, 3, 3, "fine")
	bp:box(1.2, 2, 0.1, 0, y + 9.6, 2.05, o({ c = Props.RUNE, m = "Neon" }, "fine", { col = false, jitter = 0 }))
end

local function giantTable(bp: BP, g: Ground)
	local y = math.min(g(-4, 0), g(4, 0))
	for _, side in { -1, 1 } do
		Kit.rock(bp, side * 4.4, y - 0.4, 0, 3.6, Props.frostStone, "shell")
	end
	local top = y + 4.6
	bp:rbox(13, 1.2, 7, 0, top, 0, 0, 0, 1.5, o(Props.paleStone, "shell", { q = false }))
	-- a giant bowl, a giant mug, a gnawed mammoth bone, a spoon
	bp:add("cyl", 1.6, 4, 4, -3, top + 1.4, 0.6, 0, 0, 90, o(Props.oldWood, "detail", { col = false }))
	bp:add("cyl", 0.3, 3.4, 3.4, -3, top + 2.1, 0.6, 0, 0, 90, o(DARK, "fine", { col = false }))
	bp:add("cyl", 2.6, 1.9, 1.9, 2.8, top + 1.9, 1.4, 0, 0, 90, o(Props.oldWood, "detail", { col = false }))
	bp:rbox(0.4, 1.6, 1, 4, top + 2, 1.4, 0, 0, 0, o(Props.oldWood, "fine", { col = false }))
	bp:rbox(5, 0.8, 0.8, 1, top + 1, -1.6, 0, 20, 0, o(Kit.oldBone, "detail", { col = false }))
	for _, e in { -1, 1 } do
		bp:add(
			"ball",
			1.4,
			1.2,
			1.4,
			1 + e * 2.4,
			top + 1,
			-1.6 - e * 0.85,
			0,
			0,
			0,
			o(Kit.oldBone, "fine", { col = false })
		)
	end
	bp:beam(-1, top + 0.7, -2.6, 1.6, top + 0.7, -3, 0.3, o(Props.frozenWood, "fine"))
	Props.snowCap(bp, 0, top + 0.6, 2.4, 10, 2, "fine")
end

local function giantCairn(bp: BP, g: Ground)
	local y = g(0, 0)
	local h = y
	for k = 0, 5 do
		local s = 4.4 - k * 0.6
		Kit.rock(
			bp,
			(k % 2) * 0.4 - 0.2,
			h - 0.4,
			(k % 3 - 1) * 0.3,
			s,
			Props.frostStone,
			if k < 3 then "shell" else "detail"
		)
		h += s * 0.62
	end
	bp:box(1, 1.6, 0.1, 0, y + 1.6, -2.6, o({ c = Props.RUNE, m = "Neon" }, "fine", { col = false, jitter = 0 }))
	Props.snowCap(bp, 0, h + 0.2, 0, 1.8, 1.8, "fine")
end

local function giantStatue(bp: BP, g: Ground)
	local y = math.min(g(-2.5, -2.5), g(2.5, -2.5), g(-2.5, 2.5), g(2.5, 2.5))
	local st = Props.frostStone
	bp:box(6, 1.6, 6, 0, y + 0.4, 0, o(Props.darkStone, "shell", { q = false }))
	for _, side in { -1, 1 } do
		bp:box(1.6, 5, 1.8, side * 1.2, y + 3.7, 0, o(st, "detail", { col = false }))
	end
	bp:box(4.4, 5.6, 2.6, 0, y + 9, 0, o(st, "shell", { q = false }))
	bp:box(1.4, 1.2, 1.4, 0, y + 12.4, 0, o(st, "detail", { col = false }))
	bp:add("ball", 2.4, 2.8, 2.4, 0, y + 14.2, 0, 0, 0, 0, o(st, "detail", { col = false }))
	for _, side in { -1, 1 } do
		bp:rbox(1.3, 5.4, 1.3, side * 2.9, y + 8.8, -0.2, 8, 0, side * 6, o(st, "detail", { col = false }))
	end
	-- the stone hammer held down before it, the beard
	bp:box(0.8, 8, 0.8, 0, y + 5.4, -2.2, o(st, "detail", { col = false }))
	bp:box(3, 2, 2, 0, y + 1.8, -2.2, o(Props.darkStone, "detail", { col = false }))
	bp:rbox(1.8, 2.4, 0.6, 0, y + 12.6, -1.2, -10, 0, 0, o(Props.paleStone, "fine", { col = false }))
	Props.snowCap(bp, 0, y + 15.4, 0, 1.8, 1.8, "fine")
	Props.snowCap(bp, 0, y + 11.9, 0, 4.4, 2.6, "fine")
end

local function giantClub(bp: BP, g: Ground)
	local y = g(1.6, 0)
	Kit.rock(bp, 1.8, y - 0.4, 0.4, 3, Props.frostStone, "shell")
	local gx = -3
	local gy = g(gx, 0)
	bp:beam(gx, gy + 0.6, 0, 1.2, y + 3.6, 0, 1.4, o(Props.oldWood, "detail", { col = false }))
	bp:add("ball", 3, 2.6, 2.6, gx, gy + 1.1, 0, 0, 0, 0, o(Props.oldWood, "detail", { col = false }))
	for k = 0, 3 do
		local a = k * math.pi / 2
		bp:rbox(
			0.5,
			0.9,
			0.5,
			gx + math.cos(a) * 1.3,
			gy + 1.2 + math.sin(a) * 1.2,
			0,
			0,
			0,
			math.deg(a),
			o(Props.iron, "fine", { col = false })
		)
	end
	bp:rbox(2, 0.4, 0.4, 0.6, y + 3.4, 0, 0, 0, 20, o(Kit.rope, "fine", { col = false }))
end

local function crystalCluster(bp: BP, g: Ground)
	Props.crystals(bp, 0, g(0, 0), 0, 0.8, "detail", false)
	disc(bp, 0, g(0, 0), 0, 6, Props.rime)
end

local function elementalRing(bp: BP, g: Ground)
	for k = 0, 6 do
		local a = k * 2 * math.pi / 7
		local x, z = math.cos(a) * 4, math.sin(a) * 4
		bp:rbox(
			1,
			4.2,
			1,
			x,
			g(x, z) + 1.6,
			z,
			0,
			-math.deg(a),
			16,
			o(Props.ice, if k < 3 then "shell" else "detail", { col = k < 3, q = false, t = 0.3 })
		)
	end
	local y = g(0, 0)
	disc(bp, 0, y, 0, 9, Props.rime, "detail")
	bp:add("ball", 1.4, 1.4, 1.4, 0, y + 1.8, 0, 0, 0, 0, {
		c = "#9FE0FF",
		m = "Neon",
		lod = "detail",
		col = false,
		tag = "glow",
		jitter = 0,
		fxColor = Props.CRYSTAL,
	})
	bp:light(0, y + 2.4, 0, Props.CRYSTAL, 14, 0.9, "crystal")
end

local function tusk(bp: BP, x: number, y: number, z: number, yaw: number, s: number, lod: any)
	bp:push(x, y, z, 0, yaw, 0)
	bp:beam(0, 0.3, 0, 2.6 * s, 0.6 * s, 0, 0.6 * s, o(Props.tusk, lod, { col = false }))
	bp:beam(2.6 * s, 0.6 * s, 0, 4.4 * s, 1.6 * s, -0.6 * s, 0.5 * s, o(Props.tusk, lod, { col = false }))
	bp:beam(4.4 * s, 1.6 * s, -0.6 * s, 5.2 * s, 3 * s, -1.6 * s, 0.4 * s, o(Props.tusk, "fine", { col = false }))
	bp:pop()
end

local function tuskPile(bp: BP, g: Ground)
	local y = g(0, 0)
	tusk(bp, -2.6, y, -0.4, 0, 1, "detail")
	tusk(bp, 2.6, y, 0.4, 180, 1, "detail")
	tusk(bp, -1, y, 1.8, 60, 0.8, "fine")
	tusk(bp, 1.2, y, -2, 240, 0.8, "fine")
	bp:add("ball", 3, 2.4, 3.4, 0, y + 1, 0, 0, 20, 0, o(Kit.oldBone, "shell", { q = false }))
	for _, side in { -1, 1 } do
		bp:box(0.7, 0.6, 0.2, side * 0.7, y + 1.4, -1.65, o(DARK, "fine", { col = false }))
	end
	Props.snowCap(bp, 0, y + 2.1, 0.4, 2, 2, "fine")
end

local function mammothBones(bp: BP, g: Ground)
	Props.mammothSkeleton(bp, g, 0, 0, 0.7, 0, "detail")
end

local function rubbingStone(bp: BP, g: Ground)
	local y = g(0, 0)
	Kit.rock(bp, 0, y - 0.5, 0, 4.6, Props.frostStone, "shell")
	bp:rbox(5.6, 1.2, 0.2, 0, y + 1.8, -2.6, 0, 0, 3, o(Props.paleStone, "fine", { col = false }))
	for k = 1, 4 do
		Props.fur(bp, -2.4 + k * 1.1, y + 1 + (k % 2) * 0.9, -2.7, Props.mammothFur)
	end
	disc(bp, 0, y, -1, 12, Props.trackColor)
	Props.snowCap(bp, 0, y + 3.3, 0, 4.4, 3.6, "fine")
end

local function giantSpear(bp: BP, g: Ground)
	local y = g(0, 0)
	bp:beam(0, y - 1, 0, 3.4, y + 10, 1.4, 0.7, o(Props.oldWood, "detail", { col = false }))
	bp:add("wedge", 0.5, 2.6, 1.4, 3.7, y + 11.2, 1.5, 0, 0, -17, o(Props.iron, "detail", { col = false }))
	bp:box(0.1, 2, 0.6, 3.3, y + 9, 1.9, { c = "#2F4A7A", m = "Fabric", lod = "fine", col = false, tag = "flag" })
	bp:add("ball", 3, 1.2, 3, 0, y + 0.1, 0, 0, 0, 0, o(SNOW, "shell", { q = false }))
end

local function sigilStone(bp: BP, g: Ground)
	local y = g(0, 0)
	bp:rbox(3.2, 5.2, 0.9, 0, y + 2.3, 0, -3, 0, 0, o(Props.darkStone, "shell", { q = false }))
	sigil(bp, 0, y + 3, -0.5, 0.7)
	Kit.rock(bp, -1.6, g(-1.6, 0.6) - 0.3, 0.6, 1, Props.frostStone, "detail")
	Kit.rock(bp, 1.7, g(1.7, 0.3) - 0.3, 0.3, 0.8, Props.frostStone, "detail")
	Props.snowCap(bp, 0, y + 4.9, 0, 3.2, 0.9, "fine")
end

local function sigilCircle(bp: BP, g: Ground)
	for k = 0, 7 do
		local a = k * math.pi / 4
		local x, z = math.cos(a) * 5.6, math.sin(a) * 5.6
		Kit.rock(bp, x, g(x, z) - 0.3, z, 1.1, Props.darkStone, if k % 2 == 0 then "shell" else "detail")
	end
	local y = g(0, 0)
	disc(bp, 0, y, 0, 9, Props.rime, "detail")
	sigil(bp, 0, y + 0.02, 0, 2, true)
	Props.brazier(bp, 0, y, 3.4, Props.ICEFIRE, "detail")
end

local function cultBanner(bp: BP, g: Ground)
	local y = g(0, 0)
	Props.banner(bp, 0, y, 0, 9, Props.cultBlue, Props.gold, false, "detail")
	sigil(bp, 1.6, y + 6.2, -0.2, 0.45)
	Kit.rock(bp, 0, y - 0.3, 0, 1.2, Props.frostStone, "shell")
end

local function scaleOffering(bp: BP, g: Ground)
	local y = g(0, 0)
	bp:box(1.8, 1.6, 1.8, 0, y + 0.6, 0, o(Props.darkStone, "shell", { q = false }))
	bp:add("cyl", 0.6, 2.6, 2.6, 0, y + 1.6, 0, 0, 0, 90, o(Props.darkStone, "detail", { col = false }))
	for k = 0, 5 do
		local a = k * 1.05
		bp:rbox(
			0.7,
			0.12,
			0.5,
			math.cos(a) * 0.7,
			y + 2,
			math.sin(a) * 0.7,
			10,
			math.deg(a),
			0,
			o(Props.dragonScale, "fine", { col = false })
		)
	end
	for k = 1, 3 do
		bp:add("cyl", 0.1, 0.5, 0.5, -0.4 + k * 0.3, y + 2.05, 0.4, 0, 0, 90, o(Props.gold, "fine", { col = false }))
	end
	sigil(bp, 0, y + 0.8, -0.95, 0.3)
end

local function knightArmour(bp: BP, g: Ground)
	local y = g(0, 0)
	bp:rbox(1.8, 0.9, 1.4, -0.6, y + 0.3, 0, 70, 30, 0, o(Props.iron, "detail", { col = false }))
	bp:add("ball", 1, 1, 1.1, 0.9, y + 0.4, 0.5, 0, 50, 20, o(Props.iron, "detail", { col = false }))
	bp:rbox(0.3, 4, 0.12, 0.2, y + 1.6, -1, 0, 0, 8, o(Props.iron, "detail", { col = false }))
	bp:rbox(1.4, 0.25, 0.25, 0.4, y + 2.9, -1, 0, 0, 8, o(Props.gold, "fine", { col = false }))
	bp:rbox(1.2, 0.1, 1, -0.6, y + 0.1, 1, 0, 30, 0, o(Props.orderDark, "fine", { col = false }))
	bp:rbox(3.4, 1, 2.6, 0, y + 0.3, 0, 0, 20, 0, o(Props.ice, "detail", { col = false, t = 0.5 }))
end

local function ruinedWall(bp: BP, g: Ground)
	local y = math.min(g(-6, 0), g(0, 0), g(6, 0))
	local st = Props.paleStone
	bp:box(5, 7, 2, -4.5, y + 3, 0, o(st, "shell", { q = false }))
	bp:box(4, 4.6, 2, 0, y + 1.8, 0, o(Props.frostStone, "shell", { q = false }))
	bp:box(4, 2.6, 2, 4.4, y + 0.8, 0, o(st, "shell", { q = false }))
	for k = 0, 1 do
		bp:box(1.2, 1.4, 2.1, -6.3 + k * 2.4, y + 7.2, 0, o(st, "detail", { col = false }))
	end
	for k, p in { { 1.6, -2.6 }, { 4, -3.4 }, { 6.6, -1.4 } } do
		bp:rbox(1.8, 1.2, 1.4, p[1], g(p[1], p[2]) + 0.4, p[2], k * 8, k * 40, k * 6, o(st, "detail", { col = false }))
	end
	Props.icicles(bp, -4.5, y + 6.4, -1.05, 4, 4, 1.2, "fine")
	Props.snowCap(bp, -4.5, y + 6.6, 0, 5, 2, "fine")
	Props.snowCap(bp, 0, y + 4.2, 0, 4, 2, "fine")
	bp:rbox(0.15, 2.6, 1.6, -2, y + 4, -1.05, 0, 0, 0, o(Props.orderDark, "fine", { col = false }))
end

local function watchBanner(bp: BP, g: Ground)
	local y = g(0, 0)
	Props.banner(bp, 0, y, 0, 10, Props.orderDark, Props.orderPale, true, "detail")
	Kit.rock(bp, 0, y - 0.3, 0, 1.3, Props.frostStone, "shell")
end

local function barricade(bp: BP, g: Ground)
	local y = math.min(g(-5, 0), g(5, 0))
	bp:add("cyl", 11, 1.1, 1.1, 0, y + 1.2, 0, 0, 0, 0, o(Props.oldWood, "shell", { q = false }))
	for k = -2, 2 do
		local x = k * 2.3
		local gy = g(x, 0)
		bp:beam(x - 0.2, gy, 1.6, x + 0.2, gy + 3, -1.6, 0.35, o(Props.oldWood, "detail"))
		bp:beam(
			x + 0.2,
			gy,
			-1.6,
			x - 0.2,
			gy + 3,
			1.6,
			0.35,
			o(Props.oldWood, if k % 2 == 0 then "detail" else "fine")
		)
	end
	Props.snowCap(bp, 0, y + 1.8, 0, 10, 1, "fine")
	Props.icicles(bp, 0, y + 0.6, -0.6, 8, 5, 0.8, "fine")
end

local function weaponRack(bp: BP, g: Ground)
	local y = g(0, 0)
	for _, side in { -1, 1 } do
		bp:box(0.4, 3.4, 0.4, side * 1.6, y + 1.5, 0, o(Props.frozenWood, "shell", { q = false }))
	end
	bp:box(3.8, 0.35, 0.35, 0, y + 2.9, 0, o(Props.frozenWood, "detail", { col = false }))
	for k = 1, 4 do
		local x = -1.6 + k * 0.65
		bp:beam(x, y, -0.7, x, y + 3.8, 0.1, 0.16, o(Props.frozenWood, "fine"))
		bp:add("wedge", 0.16, 0.7, 0.3, x, y + 4.1, 0.15, 12, 0, 0, o(Props.iron, "fine", { col = false }))
	end
	bp:add("cyl", 0.3, 2.2, 2.2, 1.4, g(1.4, -1.4) + 0.2, -1.4, 0, 0, 80, o(Props.orderPale, "detail", { col = false }))
	Props.snowCap(bp, 0, y + 3.1, 0, 3.8, 0.6, "fine")
	Props.icicles(bp, 0, y + 2.7, -0.2, 3.4, 4, 0.7, "fine")
end

local function wyrmNest(bp: BP, g: Ground)
	for k = 0, 7 do
		local a = k * math.pi / 4
		local x, z = math.cos(a) * 4.8, math.sin(a) * 4.8
		bp:rbox(
			4,
			1.6,
			1.6,
			x,
			g(x, z) + 0.4,
			z,
			0,
			90 - math.deg(a),
			0,
			o(SNOW, if k % 2 == 0 then "shell" else "detail", { q = false, col = k % 2 == 0 })
		)
	end
	local y = g(0, 0)
	disc(bp, 0, y - 0.1, 0, 8, Props.ice, "detail")
	for k = 0, 2 do
		local a = k * 2.1 + 0.4
		local x, z = math.cos(a) * 1.3, math.sin(a) * 1.3
		bp:add("ball", 1.8, 2.4, 1.8, x, y + 1, z, 0, 0, 8, o(WYRM_EGG, "detail", { col = false }))
		bp:add("ball", 0.5, 0.5, 0.2, x, y + 1.4, z - 0.85, 0, 0, 0, o(Props.wyrmScale, "fine", { col = false }))
	end
	for k = 1, 4 do
		bp:rbox(0.8, 0.12, 0.6, -2.6 + k, y + 0.1, 2.6, 0, k * 40, 0, o(Props.wyrmScale, "fine", { col = false }))
	end
end

local function shedScales(bp: BP, g: Ground)
	local rng = bp.rng
	for k = 1, 9 do
		local a, d = k * 0.7, rng:float(0.3, 2.4)
		local x, z = math.cos(a) * d, math.sin(a) * d
		bp:rbox(
			0.9,
			0.12,
			0.7,
			x,
			g(x, z) + 0.08,
			z,
			rng:float(-15, 15),
			rng:float(0, 180),
			0,
			o(Props.wyrmScale, if k <= 2 then "detail" else "fine", { col = false })
		)
	end
	-- a strip of shed skin, half translucent
	for k = 0, 3 do
		local x = -2.4 + k * 1.6
		bp:rbox(
			1.8,
			0.1,
			1.2 - k * 0.15,
			x,
			g(x, -1.6) + 0.12,
			-1.6,
			0,
			k * 12,
			4,
			o({ c = "#BFE6F7", m = "Glass" }, "detail", { col = false, t = 0.4 })
		)
	end
end

local function clawGouge(bp: BP, g: Ground)
	local y = g(0, 0)
	Kit.rock(bp, 0, y - 0.4, 0, 3.6, Props.darkStone, "shell")
	for k = -1, 1 do
		bp:rbox(0.35, 2.6, 0.2, k * 0.7, y + 1.4, -2.05, 0, 0, 20, o(DARK, "fine", { col = false }))
	end
	for k = 0, 2 do
		local a = k * 2 + 1
		local x, z = math.cos(a) * 3, math.sin(a) * 3
		bp:rbox(0.6, 1.8, 0.6, x, g(x, z) + 0.6, z, 20, math.deg(a), 0, o(Props.ice, "fine", { col = false, t = 0.3 }))
	end
	Props.snowCap(bp, 0, y + 2.2, 0, 3, 2.4, "fine")
end

-- Kinds: footprint radius, builder, life point (kind, local height) and the light count the builder adds.
type KindDef = { r: number, build: Builder, life: string?, lifeY: number? }
local KINDS: { [string]: KindDef } = {
	wolfDen = { r = 8, build = wolfDen },
	gnawedBones = { r = 3, build = gnawedBones },
	markingStone = { r = 3, build = markingStone },
	leopardPerch = { r = 5, build = leopardPerch },
	yetiCave = { r = 9, build = yetiCave },
	boneHoard = { r = 4, build = boneHoard },
	fishPile = { r = 3, build = fishPile },
	snowballHeap = { r = 4, build = snowballHeap },
	harpyNest = { r = 5, build = harpyNest, life = "harpyGlint", lifeY = 9 },
	shinyHoard = { r = 3, build = shinyHoard },
	featherDrift = { r = 3, build = featherDrift },
	giantChair = { r = 6, build = giantChair },
	giantTable = { r = 8, build = giantTable },
	giantCairn = { r = 4, build = giantCairn },
	giantStatue = { r = 5, build = giantStatue },
	giantClub = { r = 5, build = giantClub },
	crystalCluster = { r = 4, build = crystalCluster },
	elementalRing = { r = 6, build = elementalRing },
	tuskPile = { r = 6, build = tuskPile },
	mammothBones = { r = 9, build = mammothBones },
	rubbingStone = { r = 6, build = rubbingStone },
	giantSpear = { r = 4, build = giantSpear },
	sigilStone = { r = 3, build = sigilStone },
	sigilCircle = { r = 7, build = sigilCircle },
	cultBanner = { r = 4, build = cultBanner },
	scaleOffering = { r = 2, build = scaleOffering },
	knightArmour = { r = 3, build = knightArmour },
	ruinedWall = { r = 8, build = ruinedWall },
	watchBanner = { r = 4, build = watchBanner },
	barricade = { r = 6, build = barricade },
	weaponRack = { r = 3, build = weaponRack },
	wyrmNest = { r = 7, build = wyrmNest },
	shedScales = { r = 3, build = shedScales },
	clawGouge = { r = 4, build = clawGouge },
}
Homes.KINDS = KINDS

-- What every hunting ground holds, in placing order (the most telling first, so a full budget drops the small
-- things). `near = "pack"`: within `d` studs of its packs' homes (in turn); nil = anywhere in the area.
export type Entry = { kind: string, n: number, near: string?, d: { number }? }
local PACK = "pack"
local THEMES: { [string]: { Entry } } = {
	frostpeak_valley = {
		{ kind = "wolfDen", n = 5, near = PACK, d = { 14, 45 } },
		{ kind = "leopardPerch", n = 4 },
		{ kind = "gnawedBones", n = 8, near = PACK, d = { 10, 60 } },
		{ kind = "markingStone", n = 7 },
	},
	-- 2026-12-25: both on Szronowa Dzicz (Data/Lands/rimewilds), three times as large
	frostpeak_slopes = {
		{ kind = "yetiCave", n = 4, near = PACK, d = { 14, 40 } },
		{ kind = "boneHoard", n = 5, near = PACK, d = { 10, 50 } },
		{ kind = "fishPile", n = 4, near = PACK, d = { 10, 50 } },
		{ kind = "leopardPerch", n = 4 },
		{ kind = "snowballHeap", n = 5 },
	},
	frostpeak_harpyrocks = {
		{ kind = "harpyNest", n = 8, near = PACK, d = { 12, 50 } },
		{ kind = "shinyHoard", n = 5 },
		{ kind = "featherDrift", n = 7 },
	},
	-- 2026-12-25: with the tundra (herd bones, tusks, rubbing stones) and the temple (sigils, banners, offerings)
	frostpeak_pass = {
		{ kind = "giantTable", n = 2, near = PACK, d = { 14, 50 } },
		{ kind = "mammothBones", n = 1 },
		{ kind = "giantChair", n = 2, near = PACK, d = { 14, 50 } },
		{ kind = "tuskPile", n = 3, near = PACK, d = { 12, 60 } },
		{ kind = "giantStatue", n = 2 },
		{ kind = "rubbingStone", n = 4, near = PACK, d = { 12, 60 } },
		{ kind = "giantCairn", n = 5 },
		{ kind = "giantSpear", n = 4 },
		{ kind = "giantClub", n = 3 },
	},
	frostpeak_lake = {
		{ kind = "elementalRing", n = 4, near = PACK, d = { 12, 45 } },
		{ kind = "crystalCluster", n = 7 },
		{ kind = "tuskPile", n = 4 },
	},
	frostpeak_icewatch = {
		{ kind = "ruinedWall", n = 3 },
		{ kind = "sigilCircle", n = 1, near = PACK, d = { 12, 40 } },
		{ kind = "watchBanner", n = 3, near = PACK, d = { 10, 45 } },
		{ kind = "cultBanner", n = 3, near = PACK, d = { 10, 45 } },
		{ kind = "barricade", n = 2 },
		{ kind = "sigilStone", n = 4 },
		{ kind = "weaponRack", n = 2 },
		{ kind = "scaleOffering", n = 2 },
		{ kind = "knightArmour", n = 2 },
		{ kind = "elementalRing", n = 1, near = PACK, d = { 12, 45 } },
	},
	frostpeak_wyrmspire = {
		-- (the nests: in the Frost Wyrms' Lair, Data/WorldModels wyrm_lair)
		{ kind = "clawGouge", n = 3 },
		{ kind = "shedScales", n = 3 },
		{ kind = "sigilStone", n = 2 },
	},
}
Homes.THEMES = THEMES

-- Solid footprint of what stands already: every shell or detail piece taller than a decal, as an oriented box on a
-- grid of CELL studs (a candidate is checked against the boxes of the cells its circle touches).
local CELL = 16
type Box = { c: { number }, u: { { number } }, h: { number } }
type Grid = { [number]: { Box } }

local function key(cx: number, cz: number): number
	return (cx + 512) * 1024 + (cz + 512)
end

local function addBox(grid: Grid, box: Box)
	local reach = math.sqrt(box.h[1] ^ 2 + box.h[2] ^ 2 + box.h[3] ^ 2)
	for cx = math.floor((box.c[1] - reach) / CELL), math.floor((box.c[1] + reach) / CELL) do
		for cz = math.floor((box.c[3] - reach) / CELL), math.floor((box.c[3] + reach) / CELL) do
			local k = key(cx, cz)
			local list = grid[k]
			if not list then
				list = {}
				grid[k] = list
			end
			table.insert(list, box)
		end
	end
end

local function boxesOf(grid: Grid, b: Build)
	Steps.pause()
	local r = math.rad(b.at.rot)
	local c, s = math.cos(r), math.sin(r)
	-- the build's yaw: local (x, z) -> world (x c + z s, -x s + z c)
	local function turn(v: { number }): { number }
		return { v[1] * c + v[3] * s, v[2], -v[1] * s + v[3] * c }
	end
	for _, piece in b.bp.pieces do
		if piece.lod == "fine" then
			continue
		end
		local m = piece.r
		local axes = { { m[1], m[4], m[7] }, { m[2], m[5], m[8] }, { m[3], m[6], m[9] } }
		local tall = 0
		for i = 1, 3 do
			tall = math.max(tall, math.abs(axes[i][2]) * piece.size[i])
		end
		if tall < 0.3 then
			continue -- a decal on the ground (a print, a disc)
		end
		local wx, wz = Kit.toWorld(b.at.x, b.at.z, b.at.rot, piece.p[1], piece.p[3])
		addBox(grid, {
			c = { wx, b.at.y + piece.p[2], wz },
			u = { turn(axes[1]), turn(axes[2]), turn(axes[3]) },
			h = { piece.size[1] / 2, piece.size[2] / 2, piece.size[3] / 2 },
		})
	end
end

-- Whether a circle (x, z, r) is clear of every box of the grid (the flat distance from its centre to the box, taken
-- at the box's centre height).
local function gridClear(grid: Grid, x: number, z: number, r: number): boolean
	for cx = math.floor((x - r) / CELL), math.floor((x + r) / CELL) do
		for cz = math.floor((z - r) / CELL), math.floor((z + r) / CELL) do
			for _, box in (grid[key(cx, cz)] or {}) :: { Box } do
				local vx, vz = x - box.c[1], z - box.c[3]
				local px, pz = box.c[1], box.c[3]
				for i = 1, 3 do
					local u = box.u[i]
					local t = math.clamp(vx * u[1] + vz * u[3], -box.h[i], box.h[i])
					px += u[1] * t
					pz += u[3] * t
				end
				if (x - px) ^ 2 + (z - pz) ^ 2 < r * r then
					return false
				end
			end
		end
	end
	return true
end

local function countParts(b: Build): Parts
	local p = { shell = 0, detail = 0, fine = 0, lights = #b.bp.lights }
	for _, piece in b.bp.pieces do
		p[piece.lod] += 1
	end
	return p
end

-- Points a footprint keeps off: every spawn point of the map (generated groups, hideouts, the packs' rest points
-- under the given layout) and the NPC places, quest anchors, arrivals and respawn points.
local function pointsOff(env: Env.Env, on: boolean): ({ { number } }, { { number } })
	local spawns: { { number } } = env.spawns or {}
	local map = Maps.get("frostpeak")
	local size = if map then map.size else { x = 1600, z = 1600 }
	if not env.spawns then
		for _, s in AreaSpawns.region(env.areas, size) do
			table.insert(spawns, { s.position.x, s.position.z })
		end
		for _, s in AreaSpawns.lairs(env.areas) do
			table.insert(spawns, { s.position.x, s.position.z })
		end
	end
	local data = if env.spawns then nil else Packs.byMap.frostpeak
	if on and data then
		for _, s in FrostPacks.spawners(env.areas, data, size) do
			for _, p in (s.herdRoute or {}) :: { { number } } do
				table.insert(spawns, { p[1], p[2] })
			end
		end
	end
	local spots: { { number } } = {}
	for _, s in (env.areas.npcSpots or {}) :: { [string]: any } do
		table.insert(spots, { s.x, s.z })
	end
	for _, a in (env.areas.questAnchors or {}) :: { any } do
		table.insert(spots, { a.x, a.z })
	end
	for _, area in env.areas.areas do
		if area.arrive then
			table.insert(spots, { area.arrive.x, area.arrive.z })
		end
	end
	return spawns, spots
end

local function farFrom(points: { { number } }, x: number, z: number, d: number): boolean
	for _, p in points do
		if (x - p[1]) ^ 2 + (z - p[2]) ^ 2 < d * d then
			return false
		end
	end
	return true
end

-- The homes of the packs of every area (Logic/FrostPacks, the same plan as Data/Spawns' pack spawners).
local function packHomes(env: Env.Env): { [string]: { { number } } }
	if env.packHomes then
		return env.packHomes
	end
	local out: { [string]: { { number } } } = {}
	local data = Packs.byMap.frostpeak
	local map = Maps.get("frostpeak")
	if not data then
		return out
	end
	for _, r in FrostPacks.routes(env.areas, data, if map then map.size else { x = 1600, z = 1600 }) do
		local list = out[r.area.id] or {}
		out[r.area.id] = list
		table.insert(list, r.route.home)
	end
	return out
end

-- Every rule a footprint (x, z, r) of an area obeys, but the budget and the other homes (Homes.plan checks those).
function Homes.fits(
	env: Env.Env,
	grid: Grid,
	spawns: { { number } },
	spots: { { number } },
	rect: { number },
	x: number,
	z: number,
	r: number
): boolean
	local T = env.T
	local m = r + Homes.AREA_MARGIN
	if x < rect[1] + m or x > rect[3] - m or z < rect[2] + m or z > rect[4] - m then
		return false
	end
	if not T.inside(x, z, r + 4) or AreaSpawns.nearRoad(env.areas.roads, x, z, r + Homes.ROAD_GAP) then
		return false
	end
	if not farFrom(spawns, x, z, r + Homes.SPAWN_GAP) or not farFrom(spots, x, z, r + Homes.SPOT_GAP) then
		return false
	end
	for _, c in env.areas.caves do
		if (x - c.x) ^ 2 + (z - c.z) ^ 2 < (r + Homes.CAVE_GAP) ^ 2 then
			return false
		end
	end
	if AreaSpawns.reservedAt(env.areas, x, z, r) then
		return false
	end
	if not Env.safe(env, x, z, r + 2) or T.glacierAt(x, z) or T.mountainAt(x, z) then
		return false
	end
	for _, p in { { 0, 0 }, { r, 0 }, { -r, 0 }, { 0, r }, { 0, -r } } do
		if not Env.safe(env, x + p[1], z + p[2], 2) or T.isWater(x + p[1], z + p[2]) then
			return false
		end
	end
	local lo, hi = Kit.range(env.ctx, x, z, r * 2, r * 2, 0)
	if hi - lo > Homes.FLAT_RISE then
		return false
	end
	-- R09: off the monster camps' models (Data/WorldModels: the Harpies' Rocks are their own home)
	for _, c in env.models or WorldModels.campClearings("frostpeak") do
		if (x - c[1]) ^ 2 + (z - c[2]) ^ 2 < (r + c[3]) ^ 2 then
			return false
		end
	end
	-- 2026-12-23: off the world boss's barrow
	for _, c in (if env.models then {} else WorldBossArena.clearings("frostpeak")) :: { any } do
		if (x - c.x) ^ 2 + (z - c.z) ^ 2 < (r + c.r) ^ 2 then
			return false
		end
	end
	return gridClear(grid, x, z, r)
end

-- The herd paths of the tundra: big round prints along the mammoth herds' routes (decals: no footprint), off roads,
-- with what is left of their ground's budget.
Homes.HERD_STEP = 9 -- studs between two pairs of prints
local function herdPaths(env: Env.Env, plan: Plan)
	local out, spots = plan.builds, plan.spots
	local data = Packs.byMap.frostpeak
	local map = Maps.get("frostpeak")
	if not data or env.spawns then
		return -- (a land's env: no mammoths walk there)
	end
	for _, r in FrostPacks.routes(env.areas, data, if map then map.size else { x = 1600, z = 1600 }) do
		if r.area.id ~= "frostpeak_pass" or r.pack.kinds[1] ~= "iceMammoth" or #r.route.points < 2 then
			continue
		end
		local parts = plan.parts[r.area.id]
		if not parts then
			continue
		end
		local first = r.route.points[1]
		local b = Kit.build(env.ctx, `Home_HerdPath_{r.id}`, "traces", first[1], first[2], 0)
		local step = Homes.HERD_STEP
		local n = math.floor(r.route.length / step)
		for i = 0, n - 1 do
			Steps.pause()
			if parts.shell + parts.detail + parts.fine + 2 > Homes.budget(r.area.id).total then
				break
			end
			local x, z = FrostPacks.at(r.route, i * step)
			if AreaSpawns.nearRoad(env.areas.roads, x, z, 2) or not Env.safe(env, x, z, 2) then
				continue
			end
			for _, side in { -1.8, 1.8 } do
				local px, pz = x + side * 0.7, z + side * 0.4
				local lx, lz = px - b.at.x, pz - b.at.z
				b.bp:add(
					"cyl",
					0.08,
					2.2,
					2.2,
					lx,
					env.ctx.ground(px, pz) - b.at.y + 0.05,
					lz,
					0,
					0,
					90,
					o(Props.trackColor, "fine", { col = false })
				)
				parts.fine += 1
			end
		end
		if #b.bp.pieces > 0 then
			table.insert(out, b)
			local spot: Spot = {
				area = r.area.id,
				kind = "herdPath",
				x = first[1],
				z = first[2],
				rot = 0,
				r = 0,
				name = b.name,
			}
			table.insert(spots, spot)
		end
	end
end

-- Off the footprints of the homes placed before (the grid holds solid pieces only: a home of decals has none in it).
local function apart(homes: { Spot }, x: number, z: number, r: number): boolean
	for _, s in homes do
		if (x - s.x) ^ 2 + (z - s.z) ^ 2 < (r + s.r) ^ 2 then
			return false
		end
	end
	return true
end

-- The plan (see the header). `builds` = every Build the generator made before (their solid pieces are kept clear).
function Homes.plan(env: Env.Env, builds: { Build }, on: boolean): Plan
	local plan: Plan = { builds = {}, spots = {}, life = {}, parts = {} }
	if not on then
		return plan
	end
	local grid: Grid = {}
	for _, b in builds do
		boxesOf(grid, b :: any)
	end
	local spawns, spots = pointsOff(env, on)
	local homes = packHomes(env)
	for _, area in env.areas.areas do
		local theme = THEMES[area.id]
		if not theme then
			continue
		end
		local parts: Parts = { shell = 0, detail = 0, fine = 0, lights = 0 }
		plan.parts[area.id] = parts
		local rng = Rng.new(Rng.seedOf(`{area.id}#homes`))
		local count = 0
		local full = false
		for _, entry in theme do
			local def = KINDS[entry.kind]
			local anchors = if entry.near == PACK then homes[area.id] or {} else {}
			for i = 1, entry.n do
				if full then
					break
				end
				local placed = false
				for _ = 1, Homes.TRIES do
					Steps.pause()
					local x, z
					if #anchors > 0 then
						local a = anchors[(i - 1) % #anchors + 1]
						local d = entry.d or { 10, 40 }
						local ang = rng:float(0, math.pi * 2)
						local dist = rng:float(d[1], d[2])
						x, z = a[1] + math.cos(ang) * dist, a[2] + math.sin(ang) * dist
					else
						x, z = rng:float(area.rect[1], area.rect[3]), rng:float(area.rect[2], area.rect[4])
					end
					local rot = rng:float(0, 360)
					if
						apart(plan.spots, x, z, def.r) and Homes.fits(env, grid, spawns, spots, area.rect, x, z, def.r)
					then
						-- face the nearest pack home (a den's mouth towards its pack's ground), else the random turn
						local best = math.huge
						for _, h in (homes[area.id] or {}) :: { { number } } do
							local dd = (h[1] - x) ^ 2 + (h[2] - z) ^ 2
							if dd < best and dd > 1 then
								best = dd
								rot = math.deg(math.atan2(-(h[1] - x), -(h[2] - z)))
							end
						end
						count += 1
						local name = `Home_{entry.kind}_{area.id}_{count}`
						local b = Kit.build(env.ctx, name, "home", x, z, rot)
						local ctx = env.ctx
						def.build(b.bp, function(lx: number, lz: number): number
							return Kit.gy(ctx, b, lx, lz)
						end)
						local p = countParts(b)
						local total = parts.shell + parts.detail + parts.fine + p.shell + p.detail + p.fine
						local budget = Homes.budget(area.id)
						if
							parts.shell + p.shell > budget.shell
							or total > budget.total
							or parts.lights + p.lights > budget.lights
						then
							count -= 1
							full = true
							break
						end
						parts.shell += p.shell
						parts.detail += p.detail
						parts.fine += p.fine
						parts.lights += p.lights
						table.insert(plan.builds, b)
						table.insert(plan.spots, {
							area = area.id,
							kind = entry.kind,
							x = x,
							z = z,
							rot = rot,
							r = def.r,
							name = name,
						})
						local life = def.life
						if life then
							local wx, wy, wz = Kit.worldOf(b, 0, def.lifeY or 0, 0)
							table.insert(plan.life, { kind = life, x = wx, y = wy, z = wz })
						end
						boxesOf(grid, b)
						placed = true
						break
					end
				end
				if not placed then
					continue -- no room for this one: the next of the list may still fit
				end
			end
		end
	end
	herdPaths(env, plan)
	return plan
end

return Homes
