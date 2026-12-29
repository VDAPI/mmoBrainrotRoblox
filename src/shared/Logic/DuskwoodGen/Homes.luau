--!strict
-- exp-bor (2026-12-17, docs/zespol/swiat/PLAN.md §10-§12, owner: "every hunting ground is the HOME of its monsters"):
-- open world only (DuskwoodGen builds it when its terrain is the open world's, Logic/RegionTerrain `open`). Every
-- Duskwood hunting ground gets small scenes spread over the ground where its groups live, in its faction's style, on
-- top of the landmarks the other modules build at its sites:
--
--   * Werewolf Thicket: dens in rock heaps, bone heaps (antlers and ribs, no blood), a howling rock, clawed trunks,
--   * Bear Hollow: torn wild hives with honey on stumps, beds of flattened ferns with fish bones, rubbed trunks, torn
--     berry bushes,
--   * Haunted Ruins: broken walls with a fallen arch, ghost lights on broken columns, toppled tombs, ghoul pits,
--   * Heart of the Forest: rotten stumps with glowing fungi, rings of glowing mushrooms, upturned roots, ghoul pits,
--   * Cultist Village: altars, banners and ritual rings marked with the cult's OWN sign (`sigil`: an open ring, a
--     bar through its gap and three dots under it; invented, no real religious symbol), tents, serpent nests,
--   * Misty Crossroads (2026-12-25: with the village's ground, its scenes spread from the barrow to the cliffs): the
--     cult's waymark banners, serpent nests, ghost lights, cairns with violet rags,
--   * Troll Swamp: troll huts on stilts in the shallows, fish drying racks, heaps of fish bones, serpent nests,
--   * Witch Marsh: shelves of glowing vials, cauldrons, herb racks and cages with the witches' failed experiments (a
--     man with a rabbit's head, a toad with antlers),
--   * Blood Cliffs: dead trees with bats, rocks streaked with guano, drained white bones, cairns with charms.
--
-- `plan` is pure and deterministic: each scene inside its area's rect, on dry gentle ground (a stilt hut may stand in
-- the swamp's shallows), off the roads, streams and lakes, off the generated group points, the sites, caves, hideouts
-- and story places, clear of every earlier build and of the other scenes. `all` draws the plan under a part budget per
-- area (BUDGET: every piece, and the server's shell parts apart) and registers the footprints, so the trees keep off.
-- No blood or wounds anywhere (PLAN §10).

local AreaSpawns = require("../AreaSpawns")
local AreaTypes = require("../../Data/Areas/Types")
local Env = require("./Env")
local Kit = require("../WorldGen/Kit")
local Maps = require("../../Data/Maps")
local Props = require("./Props")
local Rng = require("../Rng")
local Steps = require("../Steps")

local o = Kit.o

local Homes = {}

type Build = Kit.Build
type BP = Kit.BP
type Ground = (lx: number, lz: number) -> number

export type Placement = { area: string, kind: string, x: number, z: number, rot: number, r: number, n: number }

-- Part budget of one hunting ground: every piece the client builds near the camera, and the shell parts the server
-- builds. 2026-12-25: the grounds that grew to about twice their size (LARGE) have twice the scenes and the budget for
-- them, so the pieces near one camera stay as they were.
Homes.BUDGET = table.freeze({ pieces = 340, shell = 16 })
Homes.LARGE_BUDGET = table.freeze({ pieces = 640, shell = 26 })
Homes.LARGE = table.freeze({
	duskwood_werethicket = true,
	duskwood_ruins = true,
	duskwood_cultvillage = true,
	duskwood_swamp = true,
} :: { [string]: boolean })

function Homes.budget(areaId: string): { pieces: number, shell: number }
	return if Homes.LARGE[areaId] then Homes.LARGE_BUDGET else Homes.BUDGET
end

-- Footprint radius (studs) of every scene kind: the planner keeps this ring clear and the trees keep off it.
Homes.RADIUS = table.freeze({
	wolfDen = 9,
	boneHeap = 5,
	howlRock = 6,
	clawTrunk = 4,
	honeyStump = 5,
	bearBed = 7,
	scratchTrunk = 4,
	berryTorn = 4,
	brokenWall = 9,
	ghostLight = 4,
	toppledTomb = 5,
	ghoulPit = 5,
	rotStump = 7,
	sporeRing = 6,
	uprooted = 7,
	cultAltar = 6,
	bannerPole = 3,
	ritualRing = 7,
	cultTent = 7,
	serpentNest = 4,
	cairn = 4,
	stiltHut = 8,
	fishRack = 5,
	fishBones = 4,
	vialShelf = 4,
	cauldron = 4,
	cageRabbit = 4,
	cageToad = 4,
	herbRack = 4,
	batTree = 5,
	guanoRock = 5,
	drainedBones = 4,
	charmCairn = 4,
} :: { [string]: number })

-- Scenes of every hunting ground (kind, count), drawn in this order (the budget drops the last ones first). A third
-- value `true`: spread over the whole ground though its other scenes gather in a settlement (CLUSTER).
Homes.RECIPES = table.freeze({
	duskwood_werethicket = {
		{ "wolfDen", 5 },
		{ "howlRock", 2 },
		{ "boneHeap", 6 },
		{ "clawTrunk", 6 },
		{ "bearBed", 2 },
		{ "berryTorn", 3 },
	},
	duskwood_bearhollow = { { "honeyStump", 3 }, { "bearBed", 3 }, { "scratchTrunk", 3 }, { "berryTorn", 2 } },
	duskwood_ruins = {
		{ "brokenWall", 6 },
		{ "ghostLight", 7 },
		{ "toppledTomb", 4 },
		{ "ghoulPit", 3 },
		{ "uprooted", 1 },
	},
	duskwood_heart = {
		{ "rotStump", 3 },
		{ "sporeRing", 4 },
		{ "uprooted", 2 },
		{ "ghoulPit", 2 },
	},
	duskwood_thicketedge = {
		{ "wolfDen", 2 },
		{ "howlRock", 1 },
		{ "boneHeap", 2 },
		{ "clawTrunk", 3 },
		{ "bearBed", 1 },
		{ "berryTorn", 1 },
	},
	duskwood_cultvillage = {
		{ "cultAltar", 2 },
		{ "ritualRing", 2 },
		{ "bannerPole", 4 },
		{ "cultTent", 2 },
		{ "serpentNest", 2 },
		{ "ghostLight", 4, true },
		{ "cairn", 4, true },
		{ "serpentNest", 3, true },
		{ "bannerPole", 3, true },
		{ "uprooted", 2, true },
		{ "cultTent", 1, true },
	},
	duskwood_swamp = {
		{ "stiltHut", 4 },
		{ "fishRack", 4 },
		{ "fishBones", 5 },
		{ "serpentNest", 4 },
		{ "charmCairn", 3 },
		{ "uprooted", 2 },
	},
	duskwood_witchmarsh = {
		{ "cageRabbit", 1 },
		{ "cageToad", 1 },
		{ "vialShelf", 2 },
		{ "cauldron", 2 },
		{ "herbRack", 3 },
		{ "charmCairn", 2 },
	},
	duskwood_bloodcliffs = { { "batTree", 3 }, { "guanoRock", 2 }, { "drainedBones", 3 }, { "charmCairn", 2 } },
} :: { [string]: { { any } } })

-- Grounds whose scenes gather round their landmark site (a settlement, not scattered huts): site name, radius.
Homes.CLUSTER = table.freeze({
	duskwood_witchmarsh = { site = "witchHut", r = 150 },
	duskwood_cultvillage = { site = "cultVillage", r = 200 },
} :: { [string]: { site: string, r: number } })

-- Kinds that may stand in the marsh's shallows (on stilts) instead of on dry ground.
local WADES: { [string]: boolean } = { stiltHut = true }
local SHALLOW = 2.5 -- deepest water under a wading scene (studs)
local GROUP_GAP = 12 -- studs between a scene's ring and a generated group point
local STORY_GAP = 8 -- ... and a story NPC place or quest anchor
local CAVE_GAP = 40 -- ... and a cave mouth
local SCENE_GAP = 8 -- ... and another scene's ring
local MAX_SLOPE = 0.5

-- Swatches of this pass
local EARTH = { c = "#3A3128", m = "Ground" }
local HONEY = { c = "#D99A2B", m = "SmoothPlastic" }
local COMB = { c = "#B9822E", m = "Wood" }
local FERN = { c = "#3E5A2E", m = "Grass" }
local BERRY = { c = "#3A1E3E", m = "SmoothPlastic" }
local IVY = { c = "#2F4A2A", m = "Grass" }
local BLACK_WOOD = { c = "#2A2326", m = "Wood" }
local TENT = { c = "#2E2434", m = "Fabric" }
local REED = { c = "#8A7E52", m = "Grass" }
local EGG = { c = "#CFC7A8", m = "SmoothPlastic" }
local SKIN = { c = "#6A7A4E", m = "Fabric" }
local FISH = { c = "#7C8A8C", m = "SmoothPlastic" }
local HERB = { c = "#5A6E3A", m = "Grass" }
local GLASS = { c = "#BFD8D0", m = "Glass" }
local GUANO = { c = "#D8D4C8", m = "SmoothPlastic" }
local RABBIT = { c = "#B8AFA2", m = "Fabric" }
local TOAD = { c = "#4E6238", m = "SmoothPlastic" }
local VIOLET_GLOW = "#B060FF"

local function glow(color: string, lod: any?): any
	return { c = color, m = "Neon", lod = lod or "fine", col = false, jitter = 0 }
end

-- The cult's own sign (invented, PLAN §12: no real religious symbol): an open ring with its gap at the top, a short
-- bar down through the gap to the ring's middle and three dots in a row under the ring. Drawn upright in the frame's
-- X/Y plane at (x, y, z), `s` studs across, facing -Z; `flat` lays it on the ground (X/Z plane) instead.
local function sigil(bp: BP, x: number, y: number, z: number, s: number, flat: boolean?)
	if flat then
		bp:push(x, y, z, -90, 0, 0)
	else
		bp:push(x, y, z, 0, 0, 0)
	end
	local r = s * 0.4
	local t = math.max(0.12, s * 0.07)
	for k = 1, 7 do
		local a1 = math.rad(115 + (k - 1) * 44.3)
		local a2 = math.rad(115 + k * 44.3)
		bp:beam(math.cos(a1) * r, math.sin(a1) * r, 0, math.cos(a2) * r, math.sin(a2) * r, 0, t, glow(VIOLET_GLOW))
	end
	bp:box(t, r * 1.1, t, 0, r * 0.45, 0, glow(VIOLET_GLOW))
	for k = -1, 1 do
		bp:box(t * 1.6, t * 1.6, t, k * r * 0.45, -r * 1.35, 0, glow(VIOLET_GLOW))
	end
	bp:pop()
end

-- Werewolf Thicket ------------------------------------------------------------------------------------------------

local function wolfDen(bp: BP, g: Ground, rng: Rng.Rng)
	Kit.rock(bp, -3.5, g(-3.5, 1) - 0.8, 1, 5.5, Kit.mossyStone, "shell")
	Kit.rock(bp, 3.5, g(3.5, 1.5) - 0.8, 1.5, 5, Kit.mossyStone, "shell")
	bp:box(7, 2.2, 6, 0, g(0, 2) + 3.8, 2, o(Kit.mossyStone, "detail", { col = false }))
	bp:add("ball", 4.6, 3.6, 2.4, 0, g(0, -1) + 0.9, -1, 0, 0, 0, o(Kit.dark, "detail", { col = false }))
	Kit.bones(bp, -2, g(-2, -5), -5, 4, g)
	Kit.bones(bp, 3, g(3, -6), -6, 3, g)
	for k = 0, 3 do
		local lx, lz = -1 + (k % 2) * 1.8, -7 - k * 2.4
		Props.paw(bp, lx, g(lx, lz), lz, 180 + rng:float(-15, 15))
	end
	Props.fur(bp, -4.5, g(-4.5, -2) + 0.6, -2)
	Props.fur(bp, 4.2, g(4.2, -2.5) + 0.6, -2.5)
end

local function boneHeap(bp: BP, g: Ground, rng: Rng.Rng)
	Kit.bones(bp, 0, g(0, 0), 0, 6, g)
	-- antlers: a beam with three tines
	for side = -1, 1, 2 do
		local x = side * 1.4
		local y = g(x, 1) + 0.3
		bp:beam(x, y, 1, x + side * 1.2, y + 1.6, 1.6, 0.25, o(Kit.oldBone, "detail", { col = false }))
		for k = 1, 3 do
			local f = k / 3.5
			bp:beam(
				x + side * 1.2 * f,
				y + 1.6 * f,
				1 + 0.6 * f,
				x + side * (1.2 * f + 0.5),
				y + 1.6 * f + 0.9,
				1 + 0.6 * f - 0.4,
				0.14,
				o(Kit.oldBone, "fine")
			)
		end
	end
	-- a rib cage of a stag, picked clean
	local ry = g(-1.5, -2)
	for k = 0, 4 do
		bp:rbox(0.18, 1.6, 0.18, -2.4 + k * 0.45, ry + 0.6, -2, 0, 0, 28, o(Kit.bone, "fine"))
	end
	bp:rbox(2.4, 0.25, 0.25, -1.5, ry + 0.15, -2, 0, rng:float(-10, 10), 0, o(Kit.bone, "detail", { col = false }))
end

local function howlRock(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	bp:beginKit("rock", 0, y - 0.6, 0, 4.4, "shell")
	bp:rbox(8, 4.4, 6, 0, y + 1.4, 0, rng:float(-4, 4), rng:float(0, 30), 6, o(Kit.mossyStone, "shell", { q = false }))
	bp:endKit()
	bp:box(5, 0.3, 3.6, 0.4, y + 3.75, 0, o(Kit.moss, "fine", { col = false }))
	for k = 0, 3 do
		Props.paw(bp, -1.5 + k, y + 3.6, -1 + (k % 2), 90)
	end
	Props.fur(bp, 2.6, y + 3.9, 1.2)
	for k = 0, 5 do
		local a = k * math.pi / 3
		local lx, lz = math.cos(a) * 5.2, math.sin(a) * 5.2
		Props.paw(bp, lx, g(lx, lz), lz, math.deg(-a))
	end
end

local function clawTrunk(bp: BP, g: Ground, rng: Rng.Rng)
	Props.clawedStump(bp, 0, g(0, 0), 0, rng:float(4, 6), rng:float(0, 360))
	Props.fur(bp, 1.4, g(1.4, -0.8) + 1.4, -0.8)
	Props.paw(bp, 0, g(0, -2.6), -2.6, 180, true)
end

-- Bear Hollow -----------------------------------------------------------------------------------------------------

local function honeyStump(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	bp:add("cyl", 3.2, 2.6, 2.6, 0, y + 1.4, 0, 0, 0, 90, o(Kit.darkBark, "shell", { q = false }))
	bp:box(2.2, 0.15, 2.2, 0, y + 3.05, 0, o(Kit.bark, "fine"))
	-- the torn wild hive, split open on the stump, combs spilled with honey
	bp:add("ball", 2, 1.6, 1.8, 0.3, y + 3.7, 0.2, 0, rng:float(0, 90), 0, o(COMB, "detail", { col = false }))
	for k = 0, 3 do
		local a = k * 1.7
		local lx, lz = math.cos(a) * 2.4, math.sin(a) * 2.4
		bp:rbox(1.4, 0.3, 1, lx, g(lx, lz) + 0.15, lz, 0, math.deg(a), 12, o(COMB, "fine"))
		bp:rbox(0.9, 0.1, 0.7, lx, g(lx, lz) + 0.33, lz, 0, math.deg(a), 12, o(HONEY, "fine"))
	end
	bp:box(0.25, 1.4, 0.25, 1.25, y + 2.4, 0, o(HONEY, "fine"))
	Props.paw(bp, -1, g(-1, -3), -3, 160, true)
	Props.clawedStump(bp, -3.4, g(-3.4, 1.5), 1.5, 2, 40)
end

local function bearBed(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	bp:add("cyl", 0.3, 7, 9, 0, y + 0.1, 0, 0, rng:float(0, 180), 90, o(FERN, "detail", { col = false }))
	for k = 0, 7 do
		local a = k * math.pi / 4
		local lx, lz = math.cos(a) * 4.6, math.sin(a) * 4.6
		bp:beam(lx, g(lx, lz) + 0.1, lz, lx * 1.25, g(lx, lz) + 0.9, lz * 1.25, 0.25, o(Kit.darkBark, "fine"))
	end
	-- fish bones by the bed
	for k = 1, 3 do
		local lx, lz = 5 + k * 0.9, -2 + k
		local gy = g(lx, lz)
		bp:rbox(1.4, 0.1, 0.2, lx, gy + 0.08, lz, 0, k * 50, 0, o(Kit.oldBone, "fine"))
		for f = -1, 1 do
			bp:rbox(0.06, 0.06, 0.5, lx + f * 0.3, gy + 0.1, lz, 0, k * 50, 0, o(Kit.oldBone, "fine"))
		end
	end
	Props.fur(bp, -2, y + 0.5, 1.5)
end

local function scratchTrunk(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	bp:add("cyl", 9, 2.2, 2.2, 0, y + 4.4, 0, 0, 0, 90, o(Kit.bark, "detail", { col = false }))
	bp:push(0, 0, 0, 0, rng:float(0, 360), 0)
	Kit.claws(bp, 0, y + 4.5, -1.12, 1.3)
	Kit.claws(bp, 0.6, y + 6, -1.0, 1)
	bp:pop()
	Props.fur(bp, 1.2, y + 3.4, 0.6)
	Props.paw(bp, 0, g(0, -3), -3, 180, true)
end

local function berryTorn(bp: BP, g: Ground, rng: Rng.Rng)
	for k = 0, 2 do
		local a = k * 2.1
		local lx, lz = math.cos(a) * 1.8, math.sin(a) * 1.8
		bp:add("ball", 3, 1.4, 3, lx, g(lx, lz) + 0.4, lz, 0, 0, 0, o(FERN, "detail", { col = false }))
	end
	for _k = 0, 7 do
		local a = rng:float(0, math.pi * 2)
		local d = rng:float(1.5, 3.6)
		local lx, lz = math.cos(a) * d, math.sin(a) * d
		bp:add("ball", 0.35, 0.35, 0.35, lx, g(lx, lz) + 0.18, lz, 0, 0, 0, o(BERRY, "fine"))
	end
	bp:beam(2.4, g(2.4, 0.5) + 0.1, 0.5, 3.6, g(3.6, 1) + 0.5, 1, 0.2, o(Kit.darkBark, "fine"))
	Props.paw(bp, -2.6, g(-2.6, -1.4), -1.4, 200, true)
end

-- Haunted Ruins ---------------------------------------------------------------------------------------------------

local function brokenWall(bp: BP, g: Ground, rng: Rng.Rng)
	local y = math.min(g(-5, 0), g(5, 0)) - 0.6
	local h1, h2 = rng:float(6, 8), rng:float(3.5, 5)
	bp:box(4.5, h1, 1.4, -4.2, y + h1 / 2, 0, o(Kit.mossyStone, "shell", { q = false }))
	bp:box(4, h2, 1.4, 4.4, y + h2 / 2, 0, o(Kit.mossyStone, "shell", { q = false }))
	-- the fallen arch: a lintel leaning from the high pier to the ground
	bp:rbox(7, 1.2, 1.3, 0.2, y + h1 * 0.55, -1.8, 0, 8, -36, o(Kit.stone, "detail", { col = false }))
	for k = 0, 2 do
		local lx = -4.2 + (k - 1) * 1.3
		bp:box(1.2, 0.2, 0.25, lx, y + h1 - 0.6 - k * 1.7, -0.78, o(IVY, "fine"))
	end
	bp:box(0.25, h1 * 0.8, 1.6, -6.5, y + h1 * 0.45, 0, o(IVY, "fine", { col = false }))
	for _k = 0, 3 do
		local lx, lz = rng:float(-6, 6), rng:float(-4, -1.5)
		Kit.rock(bp, lx, g(lx, lz) - 0.1, lz, rng:float(0.8, 1.4), Kit.mossyStone, "detail")
	end
end

local function ghostLight(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	local h = rng:float(2.4, 4)
	bp:add("cyl", h, 1.6, 1.6, 0, y + h / 2 - 0.3, 0, 0, 0, 90, o(Kit.mossyStone, "detail", { col = false }))
	bp:box(2, 0.4, 2, 0, y + h - 0.1, 0, o(Kit.stone, "fine"))
	bp:add("ball", 1.1, 1.1, 1.1, 0, y + h + 2.2, 0, 0, 0, 0, {
		c = Kit.COLD,
		m = "Neon",
		lod = "detail",
		col = false,
		tag = "lamp",
		jitter = 0,
		fxColor = Kit.COLD,
		t = 0.25,
	})
	bp:light(0, y + h + 2.2, 0, Kit.COLD, 14, 0.8, "lamp")
	bp:mark("wisp", 0, y + h + 3, 0, 5)
	for k = 0, 2 do
		local a = k * 2.2
		local lx, lz = math.cos(a) * 2.4, math.sin(a) * 2.4
		Kit.rock(bp, lx, g(lx, lz) - 0.1, lz, 0.8, Kit.mossyStone, "fine")
	end
end

local function toppledTomb(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	bp:box(3, 2.2, 6, 0, y + 0.9, 0, o(Kit.stone, "shell", { q = false }))
	bp:box(3.2, 0.3, 6.2, 0, y + 2.05, 0, o(Kit.mossyStone, "fine"))
	-- the lid pushed off, lying askew against the side
	bp:rbox(
		3.4,
		0.6,
		6.4,
		2.6,
		g(2.6, 0.6) + 0.9,
		0.6,
		0,
		rng:float(8, 20),
		32,
		o(Kit.stone, "detail", { col = false })
	)
	bp:box(2.2, 0.1, 5, 0, y + 2.06, 0, o(Kit.dark, "fine"))
	bp:push(0, 0, 0, 0, 90, 0)
	Kit.claws(bp, 0, y + 1, -1.52, 0.6)
	bp:pop()
	Kit.bones(bp, -2.6, g(-2.6, -3), -3, 3, g)
end

local function ghoulPit(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	bp:add("ball", 3.6, 1.2, 3.6, 0, y - 0.3, 0, 0, 0, 0, o(Kit.dark, "detail", { col = false }))
	for k = 0, 2 do
		local a = k * 2.1 + rng:float(0, 0.5)
		local lx, lz = math.cos(a) * 3.2, math.sin(a) * 3.2
		bp:add("ball", 3, 1.6, 2.4, lx, g(lx, lz) + 0.2, lz, 0, math.deg(a), 0, o(EARTH, "detail", { col = false }))
	end
	Kit.bones(bp, 2.2, g(2.2, -2.4), -2.4, 3, g)
	for k = 0, 2 do
		local lx, lz = -2 - k * 0.9, -3 - k * 1.4
		bp:rbox(0.9, 0.08, 0.3, lx, g(lx, lz) + 0.05, lz, 0, 20, 0, o(Kit.dark, "fine"))
	end
end

-- Heart of the Forest ---------------------------------------------------------------------------------------------

local function rotStump(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	bp:add("cyl", 5, 6, 6, 0, y + 2, 0, 0, 0, 90, o(Kit.deadBark, "shell", { q = false }))
	bp:add("cyl", 0.6, 4.4, 4.4, 0, y + 4.6, 0, 0, 0, 90, o(Kit.dark, "fine"))
	for k = 0, 4 do
		local a = k * math.pi * 2 / 5 + rng:float(0, 0.3)
		bp:beam(
			math.cos(a) * 2.6,
			y + 0.8,
			math.sin(a) * 2.6,
			math.cos(a) * 5.2,
			g(math.cos(a) * 5.2, math.sin(a) * 5.2) - 0.2,
			math.sin(a) * 5.2,
			0.9,
			o(Kit.deadBark, "detail", { col = false })
		)
	end
	for k = 0, 5 do
		local a = k * 1.05
		local hy = y + 1.2 + (k % 3) * 1.1
		bp:add("cyl", 0.3, 1.4, 1.4, math.cos(a) * 3.05, hy, math.sin(a) * 3.05, 0, 0, 90, glow(Kit.GREEN))
	end
	bp:mark("spores", 0, y + 5, 0, 5)
end

local function sporeRing(bp: BP, g: Ground, rng: Rng.Rng)
	for k = 0, 6 do
		local a = k * math.pi * 2 / 7 + rng:float(-0.15, 0.15)
		local d = 4.2
		local lx, lz = math.cos(a) * d, math.sin(a) * d
		local gy = g(lx, lz)
		local h = rng:float(0.8, 1.6)
		bp:add("cyl", h, 0.35, 0.35, lx, gy + h / 2, lz, 0, 0, 90, o({ c = "#CFC4A8", m = "SmoothPlastic" }, "fine"))
		bp:add("ball", 1.3, 0.55, 1.3, lx, gy + h, lz, 0, 0, 0, {
			c = "#7CE0B0",
			m = "Neon",
			lod = "detail",
			col = false,
			jitter = 0,
			tag = "lamp",
			fxColor = "#7CE0B0",
		})
	end
	bp:add("cyl", 0.15, 7, 7, 0, g(0, 0) + 0.05, 0, 0, 0, 90, o({ c = "#2E3A26", m = "Grass" }, "fine"))
	bp:mark("spores", 0, g(0, 0) + 2, 0, 4)
end

local function uprooted(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 2)
	bp:push(0, y - 1.6, 2, 0, rng:float(-20, 20), 0)
	bp:add("cyl", 2.4, 10, 10, 0, 4.2, 0, 0, 90, 0, o(EARTH, "shell", { q = false }))
	for k = 0, 7 do
		local a = k * math.pi / 4
		bp:beam(
			math.cos(a) * 2,
			4.2 + math.sin(a) * 2,
			-1.3,
			math.cos(a) * 5.6,
			4.2 + math.sin(a) * 5.6,
			-2.2,
			0.45,
			o(Kit.darkBark, "detail", { col = false })
		)
	end
	bp:pop()
	bp:add("ball", 7, 1.4, 5, 0, g(0, -3.5) - 0.4, -3.5, 0, 0, 0, o(EARTH, "detail", { col = false }))
	-- the furrow the ent dragged its roots along
	for k = 1, 3 do
		local lz = -6 - k * 2.2
		bp:rbox(1.4, 0.3, 2.4, 0, g(0, lz) + 0.05, lz, 0, 0, 0, o(EARTH, "fine"))
	end
end

-- Cultist Village / Crossroads ----------------------------------------------------------------------------------

local function cultAltar(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	bp:box(4.4, 2.4, 2.4, 0, y + 0.9, 0, o({ c = "#3A3640", m = "Slate" }, "shell", { q = true }))
	bp:box(4.8, 0.3, 2.8, 0, y + 2.2, 0, o({ c = "#2A2630", m = "Slate" }, "detail", { col = false }))
	sigil(bp, 0, y + 1, -1.22, 1.6)
	-- black wax run down from the candles, ash, a bowl of coins (no blood, bor.md A4)
	for k = 0, 2 do
		Kit.candle(bp, -1.6 + k * 1.6, y + 2.35, 0.4, 0.5 + (k % 2) * 0.5, VIOLET_GLOW)
		bp:box(0.3, 0.8, 0.08, -1.6 + k * 1.6, y + 1.8, -1.22, o({ c = "#141218", m = "SmoothPlastic" }, "fine"))
	end
	bp:add("cyl", 0.5, 1.4, 1.4, 1.8, y + 2.6, -0.5, 0, 0, 90, o({ c = "#6A5A3A", m = "Metal" }, "fine"))
	Props.coins(bp, 1.8, y + 2.8, -0.5, 3)
	-- the cult's sign scratched into the ground before the altar
	sigil(bp, 0, g(0, -3.4) + 0.06, -3.4, 2.6, true)
	Props.ragPole(bp, -3, g(-3, 1.4), 1.4, 5, Kit.violet)
	Props.ragPole(bp, 3, g(3, 1.4), 1.4, 5, Kit.violet)
	bp:mark("spores", 0, y + 3, 0, 3)
	local _ = rng
end

local function bannerPole(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	local h = rng:float(9, 11)
	bp:box(0.6, h, 0.6, 0, y + h / 2 - 0.4, 0, o(BLACK_WOOD, "shell", { q = false }))
	bp:box(3.6, 0.35, 0.35, 0, y + h - 0.8, 0, o(BLACK_WOOD, "detail", { col = false }))
	bp:box(3.2, 5, 0.12, 0, y + h - 3.5, -0.3, o(Kit.violet, "detail", { col = false, tag = "flag" }))
	sigil(bp, 0, y + h - 3.2, -0.4, 2.2)
	for side = -1, 1, 2 do
		bp:box(0.3, 0.9, 0.12, side * 1.2, y + h - 6.4, -0.3, o(Kit.violet, "fine", { tag = "flag" }))
	end
	Kit.skull(bp, 0, y + h + 0.05, 0, 0.9, 180)
	Kit.rock(bp, 0.9, y - 0.2, 0.6, 0.9, Kit.darkStone, "fine")
	Kit.rock(bp, -0.8, y - 0.2, -0.5, 0.8, Kit.darkStone, "fine")
end

local function ritualRing(bp: BP, g: Ground, rng: Rng.Rng)
	for k = 0, 7 do
		local a = k * math.pi / 4
		local lx, lz = math.cos(a) * 5.4, math.sin(a) * 5.4
		local gy = g(lx, lz)
		local h = 2.4 + (k % 2) * 0.8
		bp:box(0.5, h, 0.5, lx, gy + h / 2 - 0.3, lz, o(BLACK_WOOD, "detail", { col = false }))
		Kit.candle(bp, lx, gy + h - 0.3, lz, 0.5, VIOLET_GLOW)
	end
	local y = g(0, 0)
	bp:add("cyl", 0.12, 8, 8, 0, y + 0.04, 0, 0, 0, 90, o({ c = "#1E1A1E", m = "Slate" }, "fine"))
	sigil(bp, 0, y + 0.1, 0, 4.4, true)
	bp:add("ball", 1.6, 0.3, 1.2, 2.6, y + 0.1, 1.4, 0, 0, 0, o({ c = "#5A5650", m = "Slate" }, "fine"))
	bp:light(0, y + 1.5, 0, VIOLET_GLOW, 12, 0.6, "lamp")
	local _ = rng
end

local function cultTent(bp: BP, g: Ground, rng: Rng.Rng)
	local y = math.min(g(-3, 0), g(3, 0), g(0, -3), g(0, 3)) - 0.3
	-- an A-frame of black cloth over a ridge pole, open towards -Z
	for side = -1, 1, 2 do
		bp:rbox(0.25, 5.4, 7, side * 1.9, y + 2.3, 0, 0, 0, side * 34, o(TENT, "shell", { q = false }))
	end
	bp:box(0.4, 0.4, 7.4, 0, y + 4.6, 0, o(BLACK_WOOD, "detail", { col = false }))
	bp:box(5.4, 0.2, 0.2, 0, y + 0.4, -3.6, o(Kit.violet, "fine"))
	bp:box(3.4, 4, 0.2, 0, y + 2, 3.4, o(TENT, "detail", { col = false }))
	Props.bedroll(bp, 0, y + 0.3, 0.5, 0)
	Props.crate(bp, 3.6, g(3.6, -3), -3, 1.6, rng:float(0, 40), "detail")
	Props.sack(bp, -3.4, g(-3.4, -2.6), -2.6, true)
	sigil(bp, 0, y + 3.4, 3.25, 1.6)
end

local function serpentNest(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	for k = 0, 7 do
		local a = k * math.pi / 4
		bp:beam(
			math.cos(a) * 1.6,
			y + 0.1,
			math.sin(a) * 1.6,
			math.cos(a) * 2.2,
			y + 1.1,
			math.sin(a) * 2.2,
			0.2,
			o(REED, "fine")
		)
	end
	bp:add("cyl", 0.5, 3.4, 3.4, 0, y + 0.2, 0, 0, 0, 90, o(REED, "detail", { col = false }))
	for k = 0, 4 do
		local a = k * 1.25
		bp:add("ball", 0.7, 0.9, 0.7, math.cos(a) * 0.8, y + 0.7, math.sin(a) * 0.8, 0, 0, 0, o(EGG, "fine"))
	end
	-- a shed skin coiled by the nest
	for k = 0, 5 do
		local a = k * 0.9
		local d = 2.6 + k * 0.2
		local lx, lz = math.cos(a) * d, math.sin(a) * d
		bp:rbox(1.3, 0.12, 0.45, lx, g(lx, lz) + 0.06, lz, 0, -math.deg(a), 0, o(SKIN, "fine"))
	end
	local _ = rng
end

local function cairn(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	local s = 2.4
	for k = 0, 3 do
		bp:rbox(
			s,
			0.9,
			s * 0.8,
			0,
			y + 0.45 + k * 0.85,
			0,
			0,
			rng:float(0, 90),
			rng:float(-5, 5),
			o(Kit.mossyStone, if k == 0 then "shell" else "detail", { col = k == 0, q = false })
		)
		s *= 0.78
	end
	Props.ragPole(bp, 0.6, y + 3.4, 0.2, 2, Kit.violet)
	sigil(bp, 0, y + 1.2, -1.05, 0.9)
end

-- Troll Swamp -----------------------------------------------------------------------------------------------------

local function stiltHut(bp: BP, g: Ground, rng: Rng.Rng)
	local floor = math.max(g(-3, -3), g(3, -3), g(-3, 3), g(3, 3), g(0, 0)) + 3.4
	for _, c in { { -3, -3 }, { 3, -3 }, { -3, 3 }, { 3, 3 } } do
		local gy = g(c[1], c[2])
		bp:box(
			0.8,
			floor - gy + 0.6,
			0.8,
			c[1],
			(floor + gy) / 2 - 0.3,
			c[2],
			o(Kit.darkBark, "detail", { col = false })
		)
	end
	bp:box(8, 0.6, 8, 0, floor, 0, o(Kit.greyPlanks, "shell", { q = true }))
	Props.domeHut(bp, 0, floor + 0.3, 0.6, rng:float(-20, 20), 3.4)
	-- the ladder down to the mud
	local ly = g(0, -5.4)
	bp:beam(-0.7, ly, -5.4, -0.7, floor, -4, 0.25, o(Kit.darkBark, "detail", { col = false }))
	bp:beam(0.7, ly, -5.4, 0.7, floor, -4, 0.25, o(Kit.darkBark, "detail", { col = false }))
	for k = 1, 3 do
		local f = k / 4
		bp:box(1.6, 0.2, 0.2, 0, ly + (floor - ly) * f, -5.4 + 1.4 * f, o(Kit.darkBark, "fine"))
	end
	Kit.bones(bp, 3, floor + 0.3, -3, 2)
	Props.trollPrint(bp, 1.6, g(1.6, -6.4), -6.4, 180)
end

local function fishRack(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	Props.rack(bp, 0, y, 0, 0, FISH, 5)
	Props.rack(bp, 0, g(0, 2), 2, 0, FISH, 4)
	for k = 1, 3 do
		local lx, lz = -2 + k * 1.2, -1.6
		local gy = g(lx, lz)
		bp:rbox(1.2, 0.1, 0.2, lx, gy + 0.08, lz, 0, k * 60, 0, o(Kit.oldBone, "fine"))
	end
	Props.trollPrint(bp, 2.6, g(2.6, -3), -3, rng:float(150, 210))
end

local function fishBones(bp: BP, g: Ground, rng: Rng.Rng)
	for k = 1, 7 do
		local a = rng:float(0, math.pi * 2)
		local d = rng:float(0, 2.4)
		local lx, lz = math.cos(a) * d, math.sin(a) * d
		local gy = g(lx, lz)
		bp:rbox(1.4, 0.1, 0.2, lx, gy + 0.08, lz, 0, rng:float(0, 180), 0, o(Kit.oldBone, "fine"))
		if k <= 3 then
			bp:add("ball", 0.5, 0.4, 0.45, lx + 0.8, gy + 0.15, lz, 0, 0, 0, o(Kit.oldBone, "fine"))
		end
	end
	bp:add("ball", 3, 0.5, 2.4, 0, g(0, 0) + 0.1, 0, 0, 0, 0, o(Kit.oldBone, "detail", { col = false }))
	Props.trollPrint(bp, -2.4, g(-2.4, 1.6), 1.6, rng:float(0, 360))
end

-- Witch Marsh -----------------------------------------------------------------------------------------------------

local VIAL_COLORS = { Kit.GREEN, VIOLET_GLOW, "#FFB35C", "#7FB8FF", "#E070C0" }

local function vialShelf(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	for side = -1, 1, 2 do
		bp:box(0.4, 5, 1.2, side * 2, y + 2.3, 0, o(Kit.darkBark, "detail", { col = false }))
	end
	for row = 0, 1 do
		local sy = y + 1.4 + row * 1.9
		bp:box(4.4, 0.25, 1.2, 0, sy, 0, o(Kit.planks, "detail", { col = false }))
		for k = 0, 4 do
			local c = VIAL_COLORS[(k + row * 2) % #VIAL_COLORS + 1]
			local h = rng:float(0.6, 1.1)
			local lx = -1.6 + k * 0.8
			bp:add("cyl", h, 0.42, 0.42, lx, sy + 0.12 + h / 2, -0.1, 0, 0, 90, o(GLASS, "fine", { t = 0.4 }))
			bp:add("cyl", h * 0.6, 0.32, 0.32, lx, sy + 0.12 + h * 0.3, -0.1, 0, 0, 90, glow(c))
		end
	end
	bp:box(4.6, 0.3, 1.4, 0, y + 4.9, 0, o(Kit.darkBark, "detail", { col = false }))
	Kit.skull(bp, 1.4, y + 5.05, 0, 0.8, 180)
	Kit.candle(bp, -1.4, y + 5.05, 0, 0.6, Kit.GREEN)
	-- a dropped, broken vial with its glow spilled on the ground
	bp:add("ball", 1.6, 0.06, 1.2, 0.6, g(0.6, -1.8) + 0.04, -1.8, 0, 0, 0, glow(Kit.GREEN))
end

local function cauldron(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	Props.cauldron(bp, 0, y, 0, 2.6, Kit.GREEN, Kit.FIRE)
	for k = 0, 3 do
		local a = k * 1.4 + rng:float(0, 0.3)
		bp:rbox(
			2.4,
			0.5,
			0.5,
			math.cos(a) * 2.2,
			y + 0.25,
			math.sin(a) * 2.2,
			0,
			math.deg(-a),
			0,
			o(Kit.darkBark, "fine")
		)
	end
	Props.skullCandle(bp, -2.8, g(-2.8, 1.6), 1.6, 3, Kit.GREEN)
	Props.doll(bp, 2.6, g(2.6, 1.8), 1.8)
end

local function herbRack(bp: BP, g: Ground, rng: Rng.Rng)
	Props.rack(bp, 0, g(0, 0), 0, rng:float(-15, 15), HERB, 6)
	Props.charm(bp, -2.6, g(-2.6, 0) + 4.3, 0, true)
	Props.charm(bp, 2.6, g(2.6, 0) + 4.3, 0, false)
end

-- An iron cage on a plank floor (shell), its door bent open on one side; the witches' failed experiment inside.
local function cage(bp: BP, g: Ground)
	local y = math.max(g(-1.6, -1.6), g(1.6, 1.6), g(0, 0))
	bp:box(4, 0.4, 4, 0, y + 0.2, 0, o(Kit.greyPlanks, "shell", { q = true }))
	bp:box(4, 0.3, 4, 0, y + 5.4, 0, o(Kit.iron, "detail", { col = false }))
	for k = 0, 11 do
		local side = k // 3
		local f = (k % 3 + 1) / 4 * 4 - 2
		local lx = if side == 0 then f elseif side == 1 then 1.9 elseif side == 2 then -f else -1.9
		local lz = if side == 0 then -1.9 elseif side == 1 then f elseif side == 2 then 1.9 else -f
		if not (side == 0 and k % 3 == 1) then -- the bent-open gap
			bp:box(0.18, 5, 0.18, lx, y + 2.9, lz, o(Kit.iron, "detail", { col = false }))
		end
	end
	bp:rbox(0.18, 4.6, 0.18, 0.4, y + 2.6, -2.5, 24, 0, 0, o(Kit.iron, "fine"))
	return y + 0.4
end

local function cageRabbit(bp: BP, g: Ground, rng: Rng.Rng)
	local y = cage(bp, g)
	-- a man in rags with a hare's head, sitting hunched in the corner (whimsical and sad, no wound)
	bp:push(0.4, y, 0.5, 0, rng:float(150, 210), 0)
	bp:box(1.4, 1.6, 0.9, 0, 1.4, 0, o(Kit.rag, "detail", { col = false }))
	for side = -1, 1, 2 do
		bp:rbox(0.45, 1.5, 0.45, side * 0.95, 1.2, -0.2, 20, 0, side * 8, o(Kit.rag, "fine"))
		bp:rbox(0.5, 0.45, 1.6, side * 0.4, 0.25, -0.6, 0, 0, 0, o(Kit.rag, "fine"))
	end
	bp:add("ball", 1.2, 1.1, 1.3, 0, 2.75, -0.1, 0, 0, 0, o(RABBIT, "detail", { col = false }))
	bp:add("ball", 0.6, 0.5, 0.5, 0, 2.6, -0.7, 0, 0, 0, o(RABBIT, "fine"))
	for side = -1, 1, 2 do
		bp:rbox(0.35, 1.8, 0.2, side * 0.3, 3.95, 0, -12, 0, side * 10, o(RABBIT, "fine"))
		bp:rbox(0.18, 1.3, 0.05, side * 0.3, 3.95, -0.12, -12, 0, side * 10, o({ c = "#C9A0A0", m = "Fabric" }, "fine"))
		bp:box(0.16, 0.16, 0.08, side * 0.32, 2.9, -0.72, o(Kit.dark, "fine"))
	end
	bp:pop()
	Kit.candle(bp, -1.4, y, -1.3, 0.5, Kit.GREEN)
end

local function cageToad(bp: BP, g: Ground, rng: Rng.Rng)
	local y = cage(bp, g)
	-- a toad the size of a dog with a stag's antlers
	bp:push(0, y, 0.2, 0, rng:float(0, 360), 0)
	bp:add("ball", 2.4, 1.5, 2.2, 0, 0.75, 0, 0, 0, 0, o(TOAD, "detail", { col = false }))
	bp:add("ball", 1.6, 1.1, 1.3, 0, 1.2, -0.9, 0, 0, 0, o(TOAD, "detail", { col = false }))
	for side = -1, 1, 2 do
		bp:add(
			"ball",
			0.4,
			0.4,
			0.4,
			side * 0.5,
			1.75,
			-1.35,
			0,
			0,
			0,
			o({ c = "#C8B04A", m = "SmoothPlastic" }, "fine")
		)
		bp:beam(side * 0.4, 1.7, -0.7, side * 1.3, 3, -0.4, 0.18, o(Kit.oldBone, "fine"))
		bp:beam(side * 0.9, 2.4, -0.55, side * 0.7, 3.2, -0.9, 0.12, o(Kit.oldBone, "fine"))
		bp:rbox(0.6, 0.4, 1.4, side * 1.1, 0.2, 0.2, 0, side * 20, 0, o(TOAD, "fine"))
	end
	bp:pop()
	Kit.candle(bp, 1.4, y, -1.3, 0.5, Kit.GREEN)
end

-- Blood Cliffs ----------------------------------------------------------------------------------------------------

local function batTree(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	local h = rng:float(9, 12)
	bp:add("cyl", h, 1.4, 1.4, 0, y + h / 2 - 0.3, 0, 0, 0, 90, o(Kit.blackBark, "shell", { q = false }))
	for k = 0, 3 do
		local a = k * 1.6 + rng:float(0, 0.4)
		local by = y + h * (0.55 + k * 0.1)
		local ex, ez = math.cos(a) * 4, math.sin(a) * 4
		bp:beam(0, by, 0, ex, by + 1.6, ez, 0.4, o(Kit.blackBark, "detail", { col = false }))
		-- bats hanging under the branch (dark, folded)
		for f = 1, 2 do
			local t = f / 3
			bp:rbox(0.35, 0.8, 0.25, ex * t, by + 1.6 * t - 0.6, ez * t, 0, 0, 180, o(Kit.dark, "fine"))
		end
	end
	bp:mark("batRoost", 0, y + h * 0.8, 0, 3)
	bp:add("cyl", 0.08, 3.6, 3.6, 0, y + 0.04, 0, 0, 0, 90, o(GUANO, "fine"))
end

local function guanoRock(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	Kit.rock(bp, 0, y - 0.6, 0, 5, Kit.redRock, "shell")
	for k = 0, 3 do
		local a = k * 1.4 + rng:float(0, 0.4)
		bp:rbox(0.4, 2.4, 0.1, math.cos(a) * 2.9, y + 1.6, math.sin(a) * 2.9, 0, -math.deg(a) + 90, 0, o(GUANO, "fine"))
	end
	bp:mark("bats", 0, y + 6, 0, 4)
end

local function drainedBones(bp: BP, g: Ground, rng: Rng.Rng)
	Kit.bones(bp, 0, g(0, 0), 0, 5, g)
	-- a deer's white skull with short antlers
	local y = g(1.6, 1.2)
	bp:add("ball", 0.8, 0.6, 1.4, 1.6, y + 0.3, 1.2, 0, rng:float(0, 360), 0, o(Kit.bone, "fine"))
	bp:beam(1.4, y + 0.5, 1.2, 0.9, y + 1.5, 1.4, 0.12, o(Kit.bone, "fine"))
	bp:beam(1.8, y + 0.5, 1.2, 2.3, y + 1.5, 1.4, 0.12, o(Kit.bone, "fine"))
end

local function charmCairn(bp: BP, g: Ground, rng: Rng.Rng)
	local y = g(0, 0)
	local s = 2.2
	for k = 0, 2 do
		bp:rbox(
			s,
			0.9,
			s * 0.8,
			0,
			y + 0.45 + k * 0.85,
			0,
			0,
			rng:float(0, 90),
			0,
			o(Kit.redRockDark, if k == 0 then "shell" else "detail", { col = k == 0, q = false })
		)
		s *= 0.75
	end
	bp:box(0.25, 3, 0.25, 0.3, y + 3.6, 0, o(Kit.darkBark, "detail", { col = false }))
	Props.charm(bp, 0.3, y + 5, 0.3, true)
	Props.charm(bp, 0.3, y + 5, -0.3, false)
end

local DRAW: { [string]: (bp: BP, g: Ground, rng: Rng.Rng) -> () } = {
	wolfDen = wolfDen,
	boneHeap = boneHeap,
	howlRock = howlRock,
	clawTrunk = clawTrunk,
	honeyStump = honeyStump,
	bearBed = bearBed,
	scratchTrunk = scratchTrunk,
	berryTorn = berryTorn,
	brokenWall = brokenWall,
	ghostLight = ghostLight,
	toppledTomb = toppledTomb,
	ghoulPit = ghoulPit,
	rotStump = rotStump,
	sporeRing = sporeRing,
	uprooted = uprooted,
	cultAltar = cultAltar,
	bannerPole = bannerPole,
	ritualRing = ritualRing,
	cultTent = cultTent,
	serpentNest = serpentNest,
	cairn = cairn,
	stiltHut = stiltHut,
	fishRack = fishRack,
	fishBones = fishBones,
	vialShelf = vialShelf,
	cauldron = cauldron,
	cageRabbit = cageRabbit,
	cageToad = cageToad,
	herbRack = herbRack,
	batTree = batTree,
	guanoRock = guanoRock,
	drainedBones = drainedBones,
	charmCairn = charmCairn,
}
Homes.KINDS = DRAW

-- Planner ---------------------------------------------------------------------------------------------------------

local function near(list: { { number } }, x: number, z: number, d: number): boolean
	for _, p in list do
		if (x - p[1]) ^ 2 + (z - p[2]) ^ 2 < d * d then
			return true
		end
	end
	return false
end

local function inCircles(list: { AreaTypes.Circle }, x: number, z: number, extra: number): boolean
	for _, c in list do
		if (x - c.x) ^ 2 + (z - c.z) ^ 2 < (c.r + extra) ^ 2 then
			return true
		end
	end
	return false
end

-- Points scenes keep off: the generated group points (the server rolls fresh places in the same areas; scenes mostly
-- do not collide, so they never take a place away), the story NPC places and quest anchors, the cave mouths.
local function keepOff(e: Env.Env): ({ { number } }, { { number } }, { { number } })
	local map = Maps.get("duskwood")
	local groups: { { number } } = e.groups or {}
	if not e.groups then
		for _, s in AreaSpawns.region(e.areas, if map then map.size else { x = 1600, z = 1600 }) do
			table.insert(groups, { s.position.x, s.position.z })
		end
	end
	local story: { { number } } = {}
	for _, spot in (e.areas.npcSpots or {}) :: { [string]: AreaTypes.NpcSpot } do
		table.insert(story, { spot.x, spot.z })
	end
	for _, a in (e.areas.questAnchors or {}) :: { AreaTypes.QuestAnchor } do
		table.insert(story, { a.x, a.z })
	end
	local caves: { { number } } = {}
	for _, c in e.areas.caves do
		table.insert(caves, { c.x, c.z })
	end
	return groups, story, caves
end

-- Whether a scene of radius `r` (wading or not) may stand at (x, z) of the area `rect`.
local function spotOk(
	e: Env.Env,
	rect: { number },
	kind: string,
	x: number,
	z: number,
	r: number,
	off: { { { number } } },
	taken: { Placement }
): boolean
	local T = e.T
	if x < rect[1] + r + 4 or x > rect[3] - r - 4 or z < rect[2] + r + 4 or z > rect[4] - r - 4 then
		return false
	end
	if not T.inside(x, z, r + 20) then
		return false
	end
	for _, p in taken do
		if (x - p.x) ^ 2 + (z - p.z) ^ 2 < (r + p.r + SCENE_GAP) ^ 2 then
			return false
		end
	end
	if near(off[1], x, z, r + GROUP_GAP) or near(off[2], x, z, r + STORY_GAP) or near(off[3], x, z, r + CAVE_GAP) then
		return false
	end
	if AreaSpawns.nearRoad(e.areas.roads, x, z, r + 6) or AreaSpawns.nearStream(e.areas.streams, x, z, r + 6) then
		return false
	end
	if inCircles(e.areas.lakes, x, z, r + 8) or inCircles(e.areas.avoid, x, z, r) then
		return false
	end
	if AreaSpawns.reservedAt(e.areas, x, z, r) then
		return false
	end
	if not Env.isClear(e, x, z, r) or not Env.decorClear(e, x, z, r) then
		return false
	end
	if T.slope(x, z, 3) > MAX_SLOPE then
		return false
	end
	if WADES[kind] then
		-- in the swamp's shallows or on its shore: never in a lake, never deeper than SHALLOW
		local water = T.water(x, z)
		if water and water - T.height(x, z) > SHALLOW then
			return false
		end
		return T.marshWeight(x, z) > 0.2
	end
	return T.walkable(x, z) and T.dryAround(x, z, r + 2)
end

-- The scenes of every hunting ground (deterministic: a generator seeded by the area id), each `r` studs round.
function Homes.plan(e: Env.Env): { Placement }
	local groups, story, caves = keepOff(e)
	local off = { groups, story, caves }
	local out: { Placement } = {}
	for _, area in e.areas.areas do
		local recipe = (Homes.RECIPES :: any)[area.id] :: { { any } }?
		if not recipe then
			continue
		end
		local rng = Rng.new(Rng.seedOf(`homes#{area.id}`))
		local rect = area.rect
		local cluster = Homes.CLUSTER[area.id]
		local hub = if cluster then e.sites[cluster.site] else nil
		local n = 0
		for _, step in recipe do
			local kind: string, count: number = step[1], step[2]
			local r = Homes.RADIUS[kind]
			local made, tries = 0, 0
			while made < count and tries < count * 400 do
				tries += 1
				Steps.pause()
				-- whole studs, as the scene stands (2026-12-25: rounded after the checks, one stood on a slope)
				local x = math.floor(rng:float(rect[1], rect[3]) + 0.5)
				local z = math.floor(rng:float(rect[2], rect[4]) + 0.5)
				local close = step[3]
					or not (hub and cluster)
					or (x - hub.x) ^ 2 + (z - hub.z) ^ 2 < cluster.r * cluster.r
				if close and spotOk(e, rect, kind, x, z, r, off, out) then
					made += 1
					n += 1
					table.insert(out, {
						area = area.id,
						kind = kind,
						x = x,
						z = z,
						rot = math.floor(rng:float(0, 360)),
						r = r,
						n = n,
					})
				end
			end
		end
	end
	return out
end

-- Draws one placement into a Build (name Home_<area>_<n>_<kind>, tag "hunthome").
function Homes.build(e: Env.Env, p: Placement): Build
	local ctx = e.ctx
	local b = Kit.build(ctx, `Home_{string.sub(p.area, 10)}_{p.n}_{p.kind}`, "hunthome", p.x, p.z, p.rot)
	local g: Ground = function(lx: number, lz: number): number
		return Kit.gy(ctx, b, lx, lz)
	end
	DRAW[p.kind](b.bp, g, Rng.new(Rng.seedOf(b.name)))
	return b
end

-- Plans, draws and adds the scenes to `out` within each area's BUDGET (a scene that would pass it is left out) and
-- registers their footprints as clearings. Returns the pieces and shell parts drawn per area.
function Homes.all(e: Env.Env, out: { Build }): { [string]: { pieces: number, shell: number, scenes: number } }
	local used: { [string]: { pieces: number, shell: number, scenes: number } } = {}
	for _, p in Homes.plan(e) do
		local u = used[p.area] or { pieces = 0, shell = 0, scenes = 0 }
		used[p.area] = u
		local b = Homes.build(e, p)
		local pieces, shell = #b.bp.pieces, b.bp.shell
		local budget = Homes.budget(p.area)
		if u.pieces + pieces <= budget.pieces and u.shell + shell <= budget.shell then
			u.pieces += pieces
			u.shell += shell
			u.scenes += 1
			Env.clear(e, p.x, p.z, p.r)
			table.insert(out, b) -- its marks (bats, wisps, spores) come to life with the generator's Kit.lifeOfMarks
		end
	end
	return used
end

return Homes
