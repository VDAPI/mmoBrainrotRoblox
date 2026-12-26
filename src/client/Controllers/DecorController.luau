--!strict
-- Client-only small decorations (S20, DESIGN §3.7): grass tufts, flowers, pebbles, mushrooms, ferns, reeds
-- by the water, fallen leaves; in caves stalactites, small crystals, webs and bones. Generated per chunk
-- (Config.DecorChunk studs) from the map id + chunk seed, so every client sees the same; only chunks within
-- the "World detail" radius exist. Parts come from a pool: unloading a chunk returns them instead of
-- destroying. The server never creates or replicates any of this.
-- S26: on maps whose areas name a decoration theme (Data/Areas `decor`) every item takes the theme of the area
-- under a randomly shifted point, so neighbouring themes mix over ~40 studs: meadow (flowers, tall grass), hills
-- (pebbles, dry tufts, bones, wool), marsh (reeds, cattails, lily pads on the water, mud), forest (ferns,
-- mushrooms, leaves, twigs), field (dry ears, stones), road, quarry (gravel, chips, planks), goblin (bones, hide
-- scraps) and ravine (moss, stones). On the Meadows shores come from the height function (Logic/MeadowsTerrain).
-- S45: Duskwood's themes (thicket, hollow, ruins, rot, cult, mist, bog, witch, cliffs) and, on every shaped region,
-- the theme and shores from its terrain (Logic/RegionTerrain).
-- S46: the Ashen Wastes' themes (ash, saltflat, warcamp, lavafield, burnt, dunes, crags, royalroad, necropolis): no
-- flowers or green grass there; nothing lies on lava.
-- S48: caves on the engine (Data/CaveShapes): the floor from Logic/CaveTerrain (no liquids, no rock), the theme
-- from the room's `decor` (moss, web, den, junk, smugglers, pen, diggings); tunnels take the biome's mix.
-- S47: the Frost Peaks' themes (snowforest, snowfield, harpyrocks, giants, icelake, tundra, dragontemple, icefort,
-- wyrmpeak); frozen reeds and ice shards on the shores of the frozen lakes' ice.
-- W29: the graphics level (Logic/GraphicsLevel) keeps a share of each chunk's tries (low half) and low quality caps
-- the radius at the "low" World detail.
-- 2026-12-25 (owner: tall grass hid the mounts and the monsters): on the hunting grounds, in the camps and along the roads
-- (Logic/LowCover) everything over 0.9 studs takes a low look of its own ("low_<key>", lowKey): reeds and ears a clump
-- of short blades, taller tufts shorter ones; as many as before, no ray more.
-- Night perf pass: one chunk every 1/8 s in place of two every 1/4 s (the same chunks per second, half the work in
-- any one frame: a chunk is up to 44 raycasts plus the terrain theme lookups).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local AreaSpawns = require(ReplicatedStorage.Shared.Logic.AreaSpawns)
local CaveTerrain = require(ReplicatedStorage.Shared.Logic.CaveTerrain)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local Config = require(ReplicatedStorage.Shared.Config)
local GraphicsLevel = require(ReplicatedStorage.Shared.Logic.GraphicsLevel)
local Lands = require(ReplicatedStorage.Shared.Data.Lands)
local LandTerrain = require(ReplicatedStorage.Shared.Logic.LandTerrain)
local LowCover = require(ReplicatedStorage.Shared.Logic.LowCover)
local FrameProbe = require(script.Parent.Parent.Util.FrameProbe)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Portals = require(ReplicatedStorage.Shared.Data.Portals)
local MeadowsTerrain = require(ReplicatedStorage.Shared.Logic.MeadowsTerrain)
local RegionTerrain = require(ReplicatedStorage.Shared.Logic.RegionTerrain)
local State = require(script.Parent.Parent.UI.State)
local TerrainLayers = require(ReplicatedStorage.Shared.Logic.TerrainLayers)
local TownTerrain = require(ReplicatedStorage.Shared.Logic.TownTerrain)
local WorldPos = require(script.Parent.Parent.UI.WorldPos)

local DecorController = {
	Name = "DecorController",
}

type Template = {
	size: Vector3,
	color: Color3,
	material: Enum.Material,
	shape: Enum.PartType?,
	transparency: number?,
	lift: number, -- height above the ground of the part centre (negative: hanging from a ceiling)
	tilt: boolean?, -- random tilt (leaves, ferns)
	blades: number?, -- 2026-12-24: a clump of this many parts, fanned out from one root and of uneven height
	blooms: number?, -- 2026-12-25: a flower of this many small heads, each on its own stem (`stem`) and at its own height
	onGrass: boolean?, -- 2026-12-25: a clump that stands in the terrain's own grass too (the low reeds)
	grows: boolean?, -- 2026-12-24: only on green ground (GREEN), never on the sand and stone beside paths
	water: boolean?, -- only near water
	onWater: boolean?, -- S26: floats on the water surface (lily pads)
	ceiling: boolean?, -- hangs from the ceiling (caves)
	patch: Patch?, -- 2026-12-26: a whole patch of parts of other templates round the point (the lands' flowers and reeds)
}
type Patch = {
	of: { string }, -- the templates its parts are drawn from
	count: number,
	radius: number,
	stem: boolean?, -- each part is a flower's head: a stem and a leaf go under it
}

local function rgb(hex: string): Color3
	return Color3.fromHex(hex)
end

local T: { [string]: Template } = {
	-- S45: Duskwood (roots, skulls, glowing mushrooms, candles, violet rags, serpent sheds, berries, fur, ivy, thorns)
	root = {
		size = Vector3.new(4, 0.6, 0.6),
		color = rgb("#3A2E24"),
		material = Enum.Material.Wood,
		lift = 0.15,
		tilt = true,
	},
	skull = {
		size = Vector3.new(0.9, 0.8, 1),
		color = rgb("#D8D0BA"),
		material = Enum.Material.SmoothPlastic,
		shape = Enum.PartType.Ball,
		lift = 0.3,
	},
	glowShroom = {
		size = Vector3.new(0.7, 0.4, 0.7),
		color = rgb("#7CFFC0"),
		material = Enum.Material.Neon,
		shape = Enum.PartType.Ball,
		lift = 0.35,
	},
	candle = {
		size = Vector3.new(0.3, 0.8, 0.3),
		color = rgb("#E8DCC0"),
		material = Enum.Material.Neon,
		lift = 0.4,
	},
	violetRag = {
		size = Vector3.new(1.2, 0.08, 0.9),
		color = rgb("#4A2A5E"),
		material = Enum.Material.Fabric,
		lift = 0.06,
		tilt = true,
	},
	shed = {
		size = Vector3.new(2.4, 0.12, 0.6),
		color = rgb("#CFC8A8"),
		material = Enum.Material.SmoothPlastic,
		transparency = 0.3,
		lift = 0.08,
		tilt = true,
		water = true,
	},
	berries = {
		size = Vector3.one * 0.45,
		color = rgb("#A3222A"),
		material = Enum.Material.SmoothPlastic,
		shape = Enum.PartType.Ball,
		lift = 0.35,
	},
	fur = {
		size = Vector3.new(0.9, 0.4, 0.7),
		color = rgb("#6E6A64"),
		material = Enum.Material.Fabric,
		shape = Enum.PartType.Ball,
		lift = 0.2,
	},
	ivy = {
		size = Vector3.new(1.6, 0.1, 1.6),
		color = rgb("#2E4426"),
		material = Enum.Material.LeafyGrass,
		lift = 0.06,
		tilt = true,
	},
	thorn = {
		size = Vector3.new(0.15, 1.6, 0.15),
		color = rgb("#3A2A26"),
		material = Enum.Material.Wood,
		lift = 0.6,
		tilt = true,
	},
	redChip = {
		size = Vector3.new(0.9, 0.35, 0.7),
		color = rgb("#6E2F2A"),
		material = Enum.Material.Sandstone,
		lift = 0.1,
		tilt = true,
	},
	-- owner 2026-10-20: the grass hid the small monsters (tufts 1.1 / 1.2 -> 0.7 / 0.8 tall)
	-- 2026-12-24: clumps of thin wedges, pointed like blades (they were upright blocks: green cubes wherever the ground
	-- grows no grass of its own; one wedge alone read as a splinter)
	tuft = {
		size = Vector3.new(0.08, 1, 0.26),
		color = rgb("#5C8A3A"),
		material = Enum.Material.Grass,
		shape = Enum.PartType.Wedge,
		lift = 0.35,
		blades = 5,
		grows = true,
	},
	tuftDark = {
		size = Vector3.new(0.08, 1.1, 0.28),
		color = rgb("#34502A"),
		material = Enum.Material.Grass,
		shape = Enum.PartType.Wedge,
		lift = 0.4,
		blades = 5,
		grows = true,
	},
	tuftDry = {
		size = Vector3.new(0.08, 1.1, 0.24),
		color = rgb("#B8A060"),
		material = Enum.Material.Grass,
		shape = Enum.PartType.Wedge,
		lift = 0.4,
		blades = 4,
	},
	-- 2026-12-25 (miasto R38): the flowers were single balls of 0.6 lying on the lawn, like coloured eggs
	stem = {
		size = Vector3.new(0.06, 0.8, 0.12),
		color = rgb("#4F7A36"),
		material = Enum.Material.Grass,
		shape = Enum.PartType.Wedge,
		lift = 0.4,
	},
	-- 2026-12-25: rimed blades for the snow (the straw-coloured and brown bits read as litter on it)
	frostTuft = {
		size = Vector3.new(0.08, 1.1, 0.24),
		color = rgb("#B9C6CC"),
		material = Enum.Material.Grass,
		shape = Enum.PartType.Wedge,
		lift = 0.4,
		blades = 4,
	},
	flowerY = {
		size = Vector3.one * 0.26,
		color = rgb("#F2E8A0"),
		material = Enum.Material.SmoothPlastic,
		shape = Enum.PartType.Ball,
		lift = 0.6,
		blooms = 3,
		grows = true,
	},
	flowerP = {
		size = Vector3.one * 0.26,
		color = rgb("#E8A0C9"),
		material = Enum.Material.SmoothPlastic,
		shape = Enum.PartType.Ball,
		lift = 0.6,
		blooms = 3,
		grows = true,
	},
	flowerB = {
		size = Vector3.one * 0.26,
		color = rgb("#8FB8F0"),
		material = Enum.Material.SmoothPlastic,
		shape = Enum.PartType.Ball,
		lift = 0.6,
		blooms = 3,
		grows = true,
	},
	pebble = {
		size = Vector3.new(1, 0.5, 0.8),
		color = rgb("#8A8478"),
		material = Enum.Material.Slate,
		shape = Enum.PartType.Ball,
		lift = 0.1,
	},
	pebbleSnow = {
		size = Vector3.new(1, 0.5, 0.8),
		color = rgb("#A8B8C8"),
		material = Enum.Material.Slate,
		shape = Enum.PartType.Ball,
		lift = 0.1,
	},
	pebbleRed = {
		size = Vector3.new(1, 0.5, 0.8),
		color = rgb("#7A4A3A"),
		material = Enum.Material.Basalt,
		shape = Enum.PartType.Ball,
		lift = 0.1,
	},
	mushroom = {
		size = Vector3.new(0.8, 0.5, 0.8),
		color = rgb("#B8423A"),
		material = Enum.Material.SmoothPlastic,
		shape = Enum.PartType.Ball,
		lift = 0.5,
	},
	fern = {
		size = Vector3.new(1.8, 0.15, 0.7),
		color = rgb("#3F6B2E"),
		material = Enum.Material.Grass,
		lift = 0.4,
		tilt = true,
	},
	leaf = {
		size = Vector3.new(0.9, 0.08, 0.9),
		color = rgb("#A0602A"),
		material = Enum.Material.SmoothPlastic,
		lift = 0.05,
		tilt = true,
	},
	reed = {
		size = Vector3.new(0.2, 3, 0.2),
		color = rgb("#7A8A4A"),
		material = Enum.Material.Grass,
		lift = 1.4,
		water = true,
	},
	bone = {
		size = Vector3.new(1.4, 0.25, 0.25),
		color = rgb("#E8E2D0"),
		material = Enum.Material.SmoothPlastic,
		lift = 0.12,
		tilt = true,
	},
	stalactite = {
		size = Vector3.new(0.8, 3.2, 0.8),
		color = rgb("#5A5650"),
		material = Enum.Material.Slate,
		lift = -1.6,
		ceiling = true,
	},
	crystal = {
		size = Vector3.new(0.5, 1.4, 0.5),
		color = rgb("#9FE0FF"),
		material = Enum.Material.Neon,
		lift = 0.6,
		tilt = true,
	},
	-- S26: area themes
	flowerW = {
		size = Vector3.one * 0.26,
		color = rgb("#EEEADA"),
		material = Enum.Material.SmoothPlastic,
		shape = Enum.PartType.Ball,
		lift = 0.6,
		blooms = 3,
		grows = true,
	},
	tallGrass = {
		size = Vector3.new(0.09, 1.3, 0.3), -- owner 2026-10-20: 2.2 -> 1.3 (hid the monsters)
		color = rgb("#6E9A44"),
		material = Enum.Material.Grass,
		lift = 0.5,
		shape = Enum.PartType.Wedge,
		blades = 6,
		grows = true,
	},
	lily = {
		size = Vector3.new(1.7, 0.08, 1.5),
		color = rgb("#4E7A36"),
		material = Enum.Material.SmoothPlastic,
		lift = 0.05,
		onWater = true,
	},
	lilyFlower = {
		size = Vector3.one * 0.5,
		color = rgb("#F2E6EE"),
		material = Enum.Material.SmoothPlastic,
		shape = Enum.PartType.Ball,
		lift = 0.2,
		onWater = true,
	},
	cattail = {
		size = Vector3.new(0.25, 3.6, 0.25),
		color = rgb("#6E7A3E"),
		material = Enum.Material.Grass,
		lift = 1.7,
		water = true,
		tilt = true,
	},
	mudClump = {
		size = Vector3.new(1.4, 0.4, 1.1),
		color = rgb("#3F3A2E"),
		material = Enum.Material.Mud,
		shape = Enum.PartType.Ball,
		lift = 0.05,
	},
	dryEar = {
		size = Vector3.new(0.3, 1.8, 0.3),
		color = rgb("#B8A060"),
		material = Enum.Material.Grass,
		lift = 0.8,
		tilt = true,
	},
	stone = {
		size = Vector3.new(1.6, 0.9, 1.3),
		color = rgb("#7A766E"),
		material = Enum.Material.Slate,
		lift = 0.25,
		tilt = true,
	},
	gravel = {
		size = Vector3.new(2.2, 0.25, 1.8),
		color = rgb("#8E887C"),
		material = Enum.Material.Pebble,
		lift = 0.05,
		tilt = true,
	},
	chip = {
		size = Vector3.new(0.8, 0.5, 0.6),
		color = rgb("#6E6A64"),
		material = Enum.Material.Slate,
		lift = 0.2,
		tilt = true,
	},
	plank = {
		size = Vector3.new(3, 0.2, 0.7),
		color = rgb("#6B5038"),
		material = Enum.Material.WoodPlanks,
		lift = 0.1,
		tilt = true,
	},
	hide = {
		size = Vector3.new(1.6, 0.08, 1.2),
		color = rgb("#7A5A3E"),
		material = Enum.Material.Fabric,
		lift = 0.05,
		tilt = true,
	},
	moss = {
		size = Vector3.new(2, 0.2, 1.6),
		color = rgb("#4F6B35"),
		material = Enum.Material.LeafyGrass,
		shape = Enum.PartType.Ball,
		lift = 0.05,
	},
	wool = {
		size = Vector3.new(0.9, 0.5, 0.8),
		color = rgb("#E2DCCC"),
		material = Enum.Material.Fabric,
		shape = Enum.PartType.Ball,
		lift = 0.2,
	},
	twig = {
		size = Vector3.new(2, 0.15, 0.15),
		color = rgb("#4A3A2C"),
		material = Enum.Material.Wood,
		lift = 0.08,
		tilt = true,
	},
	feather = {
		size = Vector3.new(0.9, 0.05, 0.25),
		color = rgb("#1A1A1E"),
		material = Enum.Material.SmoothPlastic,
		lift = 0.05,
		tilt = true,
	},
	-- review 2026-10-21: a flat web square read as floating paper in the caves, so no mix uses it any more
	web = {
		size = Vector3.new(3, 3, 0.05),
		color = rgb("#E8E8F0"),
		material = Enum.Material.SmoothPlastic,
		transparency = 0.7,
		lift = 2.5,
		tilt = true,
	},
}

-- Weighted templates and items per chunk by biome.
local BIOMES: { [string]: { count: number, mix: { { string | number } } } } = {
	-- S21: the starting city; only on grass (never on paving), sparse inside the walls, denser outside.
	city = {
		count = 30,
		mix = {
			{ "tuft", 10 },
			{ "tuftDark", 4 },
			{ "flowerY", 2 },
			{ "flowerP", 2 },
			{ "flowerB", 1 },
			{ "pebble", 3 },
			{ "fern", 1 },
		},
	},
	grass = {
		count = 34,
		mix = {
			{ "tuft", 10 },
			{ "flowerY", 3 },
			{ "flowerP", 3 },
			{ "flowerB", 2 },
			{ "pebble", 3 },
			{ "mushroom", 1 },
			{ "fern", 2 },
			{ "reed", 3 },
		},
	},
	forest = {
		count = 30,
		mix = { { "tuftDark", 8 }, { "fern", 6 }, { "mushroom", 3 }, { "leaf", 6 }, { "pebble", 2 }, { "reed", 2 } },
	},
	desert = { count = 16, mix = { { "tuftDry", 6 }, { "pebbleRed", 6 }, { "bone", 2 } } },
	snow = { count = 18, mix = { { "pebbleSnow", 6 }, { "frostTuft", 3 }, { "crystal", 1 } } },
	cave = { count = 14, mix = { { "stalactite", 5 }, { "pebble", 4 }, { "crystal", 2 }, { "bone", 2 } } },
	crypt = {
		count = 14,
		mix = { { "stalactite", 3 }, { "pebble", 3 }, { "bone", 4 }, { "crystal", 1 } },
	},
}

-- S48: boss chambers on the cave engine get the cave's small things too (the others have no floor function).
BIOMES.dungeon = BIOMES.cave

-- S46: the Ashen Wastes (ash heaps, charred twigs, basalt and obsidian, salt plates, mud flakes, broken weapons,
-- rusty scrap, rags, slag, glowing coals, charred planks, potsherds, scorched bricks, sand ripples, carapaces, wyvern
-- scales, slab and statue chips, coins, linen strips, turquoise pebbles).
local function item(size: Vector3, color: string, material: Enum.Material, lift: number, tilt: boolean?): Template
	return { size = size, color = rgb(color), material = material, lift = lift, tilt = tilt }
end
T.ashHeap = item(Vector3.new(2.2, 0.5, 1.8), "#8A8480", Enum.Material.Slate, 0.1)
T.charTwig = item(Vector3.new(2.2, 0.18, 0.18), "#1F1B19", Enum.Material.Wood, 0.08, true)
T.basaltPebble = item(Vector3.new(0.9, 0.5, 0.7), "#2E2A2C", Enum.Material.Basalt, 0.15, true)
T.obsidian = item(Vector3.new(0.9, 0.7, 0.4), "#16141C", Enum.Material.Glass, 0.25, true)
T.saltPlate = item(Vector3.new(1.8, 0.12, 1.4), "#E2DACB", Enum.Material.SmoothPlastic, 0.05, true)
T.mudFlake = item(Vector3.new(1.4, 0.15, 1.1), "#7A6A4E", Enum.Material.Ground, 0.06, true)
T.palmLeaf = item(Vector3.new(3.4, 0.08, 0.7), "#7A6A50", Enum.Material.Grass, 0.05, true)
T.brokenArrow = item(Vector3.new(2, 0.1, 0.1), "#4A3A2C", Enum.Material.Wood, 0.06, true)
T.spear = item(Vector3.new(4.2, 0.15, 0.15), "#3A2E24", Enum.Material.Wood, 0.08, true)
T.scrap = item(Vector3.new(1.2, 0.3, 0.9), "#6A3A26", Enum.Material.CorrodedMetal, 0.12, true)
T.rag = item(Vector3.new(1.4, 0.06, 1), "#6B5048", Enum.Material.Fabric, 0.04, true)
T.slag = item(Vector3.new(1, 0.5, 0.8), "#3A2E2A", Enum.Material.Basalt, 0.2, true)
T.coal = {
	size = Vector3.new(0.35, 0.25, 0.35),
	color = rgb("#FF6A1A"),
	material = Enum.Material.Neon,
	lift = 0.1,
}
T.sulphur = item(Vector3.new(1.6, 0.08, 1.2), "#D8C04A", Enum.Material.Sand, 0.04)
T.charPlank = item(Vector3.new(3, 0.2, 0.6), "#24201C", Enum.Material.WoodPlanks, 0.1, true)
T.sherd = item(Vector3.new(0.6, 0.12, 0.5), "#9A5A3A", Enum.Material.SmoothPlastic, 0.06, true)
T.brick = item(Vector3.new(1, 0.5, 0.5), "#4A3A34", Enum.Material.Brick, 0.2, true)
T.soot = item(Vector3.new(2.4, 0.04, 1.8), "#1A1716", Enum.Material.Slate, 0.02)
T.ripple = item(Vector3.new(4, 0.12, 0.6), "#B89A6A", Enum.Material.Sand, 0.02)
T.carapace = item(Vector3.new(1.2, 0.35, 1.6), "#C29A5B", Enum.Material.SmoothPlastic, 0.15, true)
T.scale = item(Vector3.new(0.6, 0.06, 0.5), "#8A3A2A", Enum.Material.SmoothPlastic, 0.04, true)
T.scorch = item(Vector3.new(1.2, 0.6, 1), "#2A2420", Enum.Material.Slate, 0.2, true)
T.slabChip = item(Vector3.new(1.6, 0.4, 1.2), "#7A7468", Enum.Material.Slate, 0.15, true)
T.statueChip = item(Vector3.new(1.2, 1, 1), "#8A8680", Enum.Material.Slate, 0.4, true)
T.coin = item(Vector3.new(0.5, 0.08, 0.5), "#C9A45C", Enum.Material.Metal, 0.04)
T.linen = item(Vector3.new(1.6, 0.04, 0.4), "#D8C9A0", Enum.Material.Fabric, 0.03, true)
T.turquoise = {
	size = Vector3.new(0.35, 0.3, 0.35),
	color = rgb("#6BE0FF"),
	material = Enum.Material.Neon,
	lift = 0.12,
}

-- S47: the Frost Peaks (snow lumps, ice shards, pine cones and twigs, frozen reeds on the shores of the ice, scales
-- of the dragonspawn and the wyrms, tufts of fur, footprints, broken shafts, ice spikes).
T.snowLump = item(Vector3.new(1.6, 0.7, 1.3), "#EEF3F7", Enum.Material.Snow, 0.2, true)
T.iceShard = {
	size = Vector3.new(0.6, 1.4, 0.5),
	color = rgb("#BFE6F7"),
	material = Enum.Material.Ice,
	lift = 0.5,
	tilt = true,
	transparency = 0.2,
}
T.pineCone = item(Vector3.new(0.4, 0.6, 0.4), "#4A3424", Enum.Material.Wood, 0.2, true)
T.pineTwig = item(Vector3.new(1.8, 0.16, 0.16), "#2E3A2A", Enum.Material.Grass, 0.06, true)
T.frozenReed = {
	size = Vector3.new(0.18, 3, 0.18),
	color = rgb("#B8B49A"),
	material = Enum.Material.Grass,
	lift = 1.2,
	tilt = true,
	water = true,
}
T.scaleNavy = item(Vector3.new(0.6, 0.06, 0.5), "#3A4A6B", Enum.Material.SmoothPlastic, 0.04, true)
T.scaleIce = item(Vector3.new(0.7, 0.06, 0.6), "#7FD4FF", Enum.Material.SmoothPlastic, 0.04, true)
T.furBrown = item(Vector3.new(0.8, 0.4, 0.6), "#7A6A5A", Enum.Material.Fabric, 0.15, true)
T.furPale = item(Vector3.new(0.8, 0.4, 0.6), "#C8DDEB", Enum.Material.Fabric, 0.15, true)
T.track = item(Vector3.new(1.2, 0.05, 1.8), "#AFC0CC", Enum.Material.Snow, 0.02)
T.shaft = item(Vector3.new(3.4, 0.16, 0.16), "#4A3E34", Enum.Material.Wood, 0.08, true)
T.iceSpike = {
	size = Vector3.new(0.7, 2.6, 0.7),
	color = rgb("#BFE6F7"),
	material = Enum.Material.Ice,
	lift = 1,
	tilt = true,
	transparency = 0.15,
}
T.frostStone = item(Vector3.new(1.2, 0.7, 1), "#8E9CA8", Enum.Material.Slate, 0.2, true)

-- Area themes (S26, Data/Areas `decor`): items per chunk and the mix.
local THEMES: { [string]: { count: number, mix: { { string | number } } } } = {
	meadow = {
		count = 44,
		mix = {
			{ "tuft", 8 },
			{ "tallGrass", 2 },
			{ "flowerY", 4 },
			{ "flowerP", 4 },
			{ "flowerB", 3 },
			{ "flowerW", 3 },
			{ "pebble", 1 },
		},
	},
	hills = {
		count = 34,
		mix = {
			{ "tuft", 6 },
			{ "tuftDry", 4 },
			{ "pebble", 5 },
			{ "stone", 3 },
			{ "bone", 1 },
			{ "wool", 1 },
			{ "flowerB", 1 },
		},
	},
	marsh = {
		count = 40,
		mix = {
			{ "reed", 8 },
			{ "cattail", 5 },
			{ "tuftDark", 5 },
			{ "mudClump", 4 },
			{ "lily", 7 },
			{ "lilyFlower", 2 },
			{ "twig", 1 },
		},
	},
	forest = {
		count = 40,
		mix = {
			{ "fern", 7 },
			{ "mushroom", 4 },
			{ "leaf", 6 },
			{ "tuftDark", 5 },
			{ "twig", 3 },
			{ "moss", 2 },
			{ "feather", 1 },
		},
	},
	field = {
		count = 36,
		mix = { { "dryEar", 10 }, { "tuftDry", 6 }, { "stone", 2 }, { "pebble", 2 }, { "feather", 2 } },
	},
	road = {
		count = 30,
		mix = {
			{ "tuft", 8 },
			{ "tallGrass", 2 },
			{ "flowerY", 2 },
			{ "flowerP", 1 },
			{ "pebble", 3 },
			{ "tuftDry", 2 },
		},
	},
	quarry = {
		count = 28,
		mix = { { "gravel", 7 }, { "chip", 6 }, { "pebble", 4 }, { "plank", 2 }, { "tuftDry", 2 } },
	},
	goblin = {
		count = 28,
		mix = { { "bone", 5 }, { "hide", 3 }, { "tuftDry", 4 }, { "twig", 3 }, { "pebble", 2 }, { "mudClump", 1 } },
	},
	ravine = {
		count = 32,
		mix = { { "moss", 6 }, { "stone", 4 }, { "fern", 3 }, { "pebble", 4 }, { "tuftDark", 3 }, { "reed", 2 } },
	},
}
-- S45: Duskwood's areas.
THEMES.thicket = {
	count = 40,
	mix = {
		{ "fern", 6 },
		{ "root", 5 },
		{ "tuftDark", 5 },
		{ "leaf", 5 },
		{ "moss", 3 },
		{ "thorn", 3 },
		{ "fur", 1 },
		{ "bone", 1 },
	},
}
THEMES.hollow = {
	count = 40,
	mix = { { "fern", 8 }, { "moss", 5 }, { "root", 5 }, { "berries", 3 }, { "stone", 3 }, { "twig", 3 }, { "fur", 1 } },
}
THEMES.ruins = {
	count = 34,
	mix = {
		{ "ivy", 6 },
		{ "stone", 4 },
		{ "tuftDark", 4 },
		{ "skull", 2 },
		{ "bone", 2 },
		{ "leaf", 3 },
	},
}
THEMES.rot = {
	count = 38,
	mix = {
		{ "glowShroom", 5 },
		{ "mushroom", 4 },
		{ "root", 5 },
		{ "mudClump", 4 },
		{ "moss", 4 },
		{ "bone", 2 },
		{ "leaf", 3 },
	},
}
THEMES.cult = {
	count = 28,
	mix = {
		{ "tuftDry", 5 },
		{ "violetRag", 3 },
		{ "candle", 2 },
		{ "bone", 2 },
		{ "twig", 3 },
		{ "pebble", 3 },
		{ "shed", 2 },
	},
}
THEMES.mist = {
	count = 34,
	mix = {
		{ "tuftDark", 6 },
		{ "reed", 4 },
		{ "shed", 3 },
		{ "leaf", 4 },
		{ "stone", 2 },
		{ "violetRag", 1 },
		{ "fern", 3 },
	},
}
THEMES.bog = {
	count = 40,
	mix = {
		{ "reed", 8 },
		{ "cattail", 5 },
		{ "mudClump", 6 },
		{ "lily", 5 },
		{ "root", 3 },
		{ "shed", 2 },
		{ "bone", 1 },
		{ "tuftDark", 4 },
	},
}
THEMES.witch = {
	count = 38,
	mix = {
		{ "reed", 6 },
		{ "glowShroom", 4 },
		{ "candle", 2 },
		{ "skull", 2 },
		{ "mudClump", 4 },
		{ "lily", 4 },
		{ "tuftDark", 4 },
		{ "twig", 3 },
	},
}
THEMES.cliffs = {
	count = 30,
	mix = { { "redChip", 7 }, { "thorn", 4 }, { "pebbleRed", 4 }, { "bone", 3 }, { "tuftDry", 4 } },
}

-- S46: the Ashen Wastes' areas.
THEMES.ash = {
	count = 26,
	mix = { { "ashHeap", 5 }, { "charTwig", 5 }, { "basaltPebble", 5 }, { "bone", 2 }, { "tuftDry", 2 }, { "soot", 2 } },
}
THEMES.saltflat = {
	count = 26,
	mix = { { "saltPlate", 7 }, { "mudFlake", 6 }, { "bone", 3 }, { "palmLeaf", 3 }, { "tuftDry", 1 } },
}
THEMES.warcamp = {
	count = 28,
	mix = { { "bone", 5 }, { "brokenArrow", 4 }, { "spear", 2 }, { "scrap", 4 }, { "rag", 3 }, { "ashHeap", 2 } },
}
THEMES.lavafield = {
	count = 26,
	mix = { { "obsidian", 6 }, { "slag", 5 }, { "coal", 3 }, { "sulphur", 3 }, { "basaltPebble", 5 } },
}
THEMES.burnt = {
	count = 30,
	mix = { { "charPlank", 6 }, { "sherd", 5 }, { "brick", 5 }, { "soot", 3 }, { "ashHeap", 3 }, { "coal", 1 } },
}
THEMES.dunes = {
	count = 22,
	mix = { { "ripple", 8 }, { "carapace", 3 }, { "tuftDry", 3 }, { "sherd", 2 } },
}
THEMES.crags = {
	count = 26,
	mix = { { "redChip", 6 }, { "scale", 4 }, { "bone", 3 }, { "scorch", 4 }, { "pebbleRed", 4 } },
}
THEMES.royalroad = {
	count = 24,
	mix = { { "slabChip", 6 }, { "statueChip", 3 }, { "coin", 1 }, { "ashHeap", 3 }, { "tuftDry", 2 } },
}
THEMES.necropolis = {
	count = 22,
	mix = { { "sherd", 5 }, { "linen", 4 }, { "ripple", 4 }, { "pebble", 3 }, { "turquoise", 1 } },
}

-- S47: the Frost Peaks' areas (no flowers or green grass).
THEMES.snowforest = {
	count = 30,
	mix = {
		{ "snowLump", 6 },
		{ "pineCone", 4 },
		{ "pineTwig", 5 },
		{ "track", 3 },
		{ "furPale", 1 },
		{ "frozenReed", 2 },
	},
}
THEMES.snowfield = {
	count = 24,
	mix = { { "snowLump", 6 }, { "frostStone", 5 }, { "pebbleSnow", 5 }, { "track", 2 } },
}
THEMES.harpyrocks = {
	count = 24,
	mix = { { "feather", 6 }, { "frostStone", 5 }, { "bone", 3 }, { "snowLump", 3 }, { "frozenReed", 2 } },
}
THEMES.giants = {
	count = 24,
	mix = { { "stone", 5 }, { "bone", 4 }, { "pebbleSnow", 5 }, { "snowLump", 3 }, { "furBrown", 1 } },
}
THEMES.icelake = {
	count = 24,
	mix = { { "iceShard", 5 }, { "frozenReed", 6 }, { "snowLump", 5 }, { "furBrown", 1 } },
}
THEMES.tundra = {
	count = 22,
	mix = { { "frostTuft", 6 }, { "pebbleSnow", 4 }, { "bone", 2 }, { "furBrown", 1 }, { "snowLump", 6 } },
}
THEMES.dragontemple = {
	count = 24,
	mix = { { "slabChip", 6 }, { "scaleNavy", 4 }, { "coin", 1 }, { "snowLump", 3 }, { "iceShard", 2 } },
}
THEMES.icefort = {
	count = 24,
	mix = { { "stone", 5 }, { "iceShard", 5 }, { "shaft", 3 }, { "snowLump", 3 }, { "track", 2 } },
}
THEMES.wyrmpeak = {
	count = 22,
	mix = { { "iceSpike", 5 }, { "scaleIce", 4 }, { "bone", 3 }, { "snowLump", 4 } },
}

-- S48: the rooms of the caves on the engine.
T.straw = item(Vector3.new(2, 0.2, 1.4), "#B89A55", Enum.Material.Grass, 0.08, true)
T.ropeBit = item(Vector3.new(1.2, 0.3, 1.2), "#8A7A58", Enum.Material.Fabric, 0.12)
T.stub =
	{ size = Vector3.new(0.3, 0.6, 0.3), color = rgb("#E8E0C8"), material = Enum.Material.SmoothPlastic, lift = 0.3 }
T.scrapBit = item(Vector3.new(1.2, 0.3, 0.8), "#6A5A48", Enum.Material.CorrodedMetal, 0.12, true)
T.furTuft = item(Vector3.new(0.8, 0.4, 0.6), "#5A4A3A", Enum.Material.Fabric, 0.15, true)
THEMES.moss = {
	count = 30,
	mix = { { "moss", 8 }, { "mushroom", 5 }, { "pebble", 5 }, { "stalactite", 3 }, { "crystal", 1 } },
}
THEMES.web = {
	count = 26,
	mix = { { "bone", 5 }, { "pebble", 4 }, { "stalactite", 4 } },
}
THEMES.den = {
	count = 24,
	mix = { { "bone", 6 }, { "furTuft", 4 }, { "twig", 5 }, { "moss", 4 }, { "pebble", 3 } },
}
THEMES.junk = {
	count = 26,
	mix = { { "scrapBit", 5 }, { "plank", 4 }, { "bone", 3 }, { "straw", 3 }, { "pebble", 4 }, { "stub", 1 } },
}
THEMES.smugglers = {
	count = 24,
	mix = { { "ropeBit", 4 }, { "plank", 4 }, { "stub", 2 }, { "pebble", 5 }, { "chip", 3 }, { "stalactite", 2 } },
}
THEMES.pen = {
	count = 24,
	mix = { { "straw", 7 }, { "mudClump", 5 }, { "bone", 3 }, { "twig", 3 } },
}
THEMES.diggings = {
	count = 26,
	mix = { { "gravel", 7 }, { "chip", 5 }, { "plank", 3 }, { "pebble", 4 } },
}

-- 2026-12-24 (screenshots of the game): under the ground the bright litter read as white scraps of paper on the dark
-- floors, the stalactites as plain blocks under the ceiling: neon crystals and candles lying about give way to pebbles, bones and stubs are old and dull.
T.oldBone = item(Vector3.new(1.4, 0.25, 0.25), "#7D7462", Enum.Material.Slate, 0.12, true)
-- (R05: the red caps read as drops of blood on the dark floors: brown ones)
T.brownCap = {
	size = Vector3.new(0.8, 0.5, 0.8),
	color = rgb("#6B5236"),
	material = Enum.Material.Sand,
	shape = Enum.PartType.Ball,
	lift = 0.2,
}
local UNDER_SWAP: { [string]: string } = {
	mushroom = "brownCap",
	crystal = "pebble",
	stalactite = "pebble",
	candle = "pebble",
	stub = "pebble",
	bone = "oldBone",
	skull = "oldBone",
}

-- 2026-12-24 (second look): even so pebbles, chips and planks lay on the dark floors like strewn coins: UNDER_KEEP of
-- them stays, each in its colour no brighter than UNDER_BRIGHT.
local UNDER_KEEP = 0.4
local UNDER_BRIGHT = 0.3
local function underKey(key: string): string
	key = UNDER_SWAP[key] or key
	local under = "under_" .. key
	if not T[under] then
		local template = table.clone(T[key])
		local h, s, v = template.color:ToHSV()
		template.color = Color3.fromHSV(h, s, math.min(v, UNDER_BRIGHT))
		T[under] = template
	end
	return under
end

-- 2026-12-25 (laki-wyglad): drifts of field flowers on the lands round the city. Where a slow noise is high, half the
-- grass bits become flowers, a few colours to a drift. 2026-12-26 (seen in the game: nothing showed): a chunk has one try
-- for every 370 square studs, so a drift of single flowers is a flower every 25 studs. Each is a patch now, of whole small
-- flowers (heads alone read as pink balls on the grass), their tops under Logic/LowCover's 0.9 studs, and the banks of the
-- lands' water grow patches of reeds and cattails the same way: a few thin stalks at the very edge, tall also where
-- monsters stand (cut low nobody saw them; they hide nothing).
local DRIFT = { scale = 62, seed = 733, from = 0.62, share = 0.8 }
local DRIFT_KEYS = { "driftY", "driftP", "driftB" }
local function driftHead(hex: string): Template
	return {
		size = Vector3.new(0.62, 0.28, 0.62),
		color = rgb(hex),
		material = Enum.Material.SmoothPlastic,
		lift = 0.74,
	}
end
T.headY = driftHead("#F2DC7A")
T.headP = driftHead("#E08ABB")
T.headB = driftHead("#7FA8EC")
T.headW = driftHead("#F4F1E6")
local function drift(of: { string }): Template
	local template = table.clone(T.headW)
	template.grows = true
	template.patch = { of = of, count = 6, radius = 3.2, stem = true }
	return template
end
T.driftY = drift({ "headY", "headY", "headW" })
T.driftP = drift({ "headP", "headP", "headW" })
T.driftB = drift({ "headB", "headB", "headW" })

local function reedBlade(hex: string): Template
	return {
		size = Vector3.new(0.12, 2.8, 0.3),
		color = rgb(hex),
		material = Enum.Material.Grass,
		shape = Enum.PartType.Wedge,
		lift = 1.3,
	}
end
T.flowerLeaf = {
	size = Vector3.new(0.1, 0.55, 0.26),
	color = rgb("#5E8A3C"),
	material = Enum.Material.Grass,
	shape = Enum.PartType.Wedge,
	lift = 0.3,
}
T.cattailHead = {
	size = Vector3.new(0.24, 0.7, 0.24),
	color = rgb("#5A3A22"),
	material = Enum.Material.SmoothPlastic,
	lift = 2.5,
}
T.cattailStalk = {
	size = Vector3.new(0.09, 2.4, 0.09),
	color = rgb("#7A8A4A"),
	material = Enum.Material.SmoothPlastic,
	lift = 1.2,
}
T.bladeA = reedBlade("#7A8A4A")
T.bladeB = reedBlade("#96995A")
T.reedBank = table.clone(T.bladeA)
T.reedBank.water = true
T.reedBank.patch = { of = { "bladeA", "bladeA", "bladeB", "cattailHead" }, count = 10, radius = 1.9 }

local function driftKey(key: string, x: number, z: number, rng: Random): string
	local template = T[key]
	if not (template.blades or template.blooms) or template.water then
		return key
	end
	if TerrainLayers.fbm(x, z, DRIFT.scale, DRIFT.seed, 2) < DRIFT.from or rng:NextNumber() > DRIFT.share then
		return key
	end
	local hue = math.floor(TerrainLayers.fbm(x, z, 260, DRIFT.seed + 1, 1) * 3 * 0.999) + 1
	return DRIFT_KEYS[math.clamp(hue, 1, #DRIFT_KEYS)]
end

-- 2026-12-25: the low look of a template (Logic/LowCover.decor), the key itself when it is low already.
local lowKeys: { [string]: string } = {}
local function lowKey(key: string): string
	local known = lowKeys[key]
	if known then
		return known
	end
	local template = T[key]
	local size = template.size
	local out = key
	if not template.ceiling and not template.blooms and not template.patch then
		local stalk = template.material == Enum.Material.Grass and math.max(size.X, size.Z) < size.Y / 3
		local low = LowCover.decor(size.Y, template.lift, math.max(size.X, size.Z), template.blades, stalk)
		if low then
			local copy = table.clone(template)
			copy.lift = low.lift
			if low.blades then
				copy.size = Vector3.new(0.09, low.height, low.width)
				copy.shape = Enum.PartType.Wedge
				copy.blades = low.blades
				copy.onGrass = template.blades == nil
				copy.tilt = nil
			else
				local k = low.width / math.max(size.X, size.Z)
				copy.size = Vector3.new(size.X * k, low.height, size.Z * k)
			end
			out = "low_" .. key
			T[out] = copy
		end
	end
	lowKeys[key] = out
	return out
end

local THEME_MAX = 44
local BANK_TRIES = 1.5
local THEME_JITTER = 40

-- 2026-12-25: whether the terrain's own grass is cut short (Terrain.GrassLength, set in Studio; scripts only read it)
local shortGrass: boolean? = nil
local function grassShort(): boolean
	local known = shortGrass
	if known == nil then
		local ok, length = pcall(function(): any
			return (Workspace.Terrain :: any).GrassLength
		end)
		known = ok and type(length) == "number" and length <= Config.GrassLengthMax
		shortGrass = known
	end
	return known == true
end

-- Share of the city biome's items kept inside the walls (the streets are busy; outside it grows freely).
local CITY_INSIDE_SHARE = 0.4

-- Terrain where `grows` items stand. The clumps of blades (`blades`) skip Grass: the terrain's own waist-high grass
-- hides them there.
local GREEN: { [Enum.Material]: boolean } = {
	[Enum.Material.Grass] = true,
	[Enum.Material.LeafyGrass] = true,
}

local folder: Folder
local pool: { [string]: { BasePart } } = {}
local chunks: { [string]: { BasePart } } = {}
local builtQuality: any = nil
local frameTime = 0

local function acquire(key: string): BasePart
	local list = pool[key]
	local part = list and table.remove(list)
	if part then
		return part
	end
	local template = T[key]
	local p = Instance.new("Part")
	p.Name = key
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Size = template.size
	p.Color = template.color
	p.Material = template.material
	p.Transparency = template.transparency or 0
	local shape = template.shape
	local size = template.size
	if shape == Enum.PartType.Ball and (math.abs(size.X - size.Y) > 0.01 or math.abs(size.X - size.Z) > 0.01) then
		-- W28: a Ball part is always a sphere (Roblox makes its size uniform): the flat moss pads, pebbles and mud
		-- clumps stood up as round green and grey balls; an ellipsoid is a Block with a Sphere mesh
		-- (Util/BlueprintBuild does the same)
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = p
	elseif shape then
		p.Shape = shape
	end
	return p
end

local function release(part: BasePart)
	part.Parent = nil
	local list = pool[part.Name]
	if not list then
		list = {}
		pool[part.Name] = list
	end
	table.insert(list, part)
end

local function seedOf(text: string): number
	local seed = 17
	for i = 1, #text do
		seed = (seed * 31 + string.byte(text, i)) % 2147483647
	end
	return seed
end

local function pick(mix: { { string | number } }, rng: Random): string
	local total = 0
	for _, entry in mix do
		total += entry[2] :: number
	end
	local roll = rng:NextNumber() * total
	for _, entry in mix do
		roll -= entry[2] :: number
		if roll <= 0 then
			return entry[1] :: string
		end
	end
	return mix[1][1] :: string
end

local rayParams = RaycastParams.new()
rayParams.FilterType = Enum.RaycastFilterType.Include
rayParams.FilterDescendantsInstances = { Workspace.Terrain }
rayParams.IgnoreWater = false

-- Inside a cave room (caves only have decorations in their rooms).
local function inRoom(rooms: { any }?, x: number, z: number): boolean
	if not rooms then
		return true
	end
	for _, room in rooms do
		if (x - room.x) ^ 2 + (z - room.z) ^ 2 < (room.r * 0.9) ^ 2 then
			return true
		end
	end
	return false
end

local function nearWater(lakes: { any }?, x: number, z: number): boolean
	for _, lake in (lakes or {}) :: { any } do
		local d = math.sqrt((x - lake.x) ^ 2 + (z - lake.z) ^ 2)
		if d > lake.r - 4 and d < lake.r + 10 then
			return true
		end
	end
	return false
end

-- 2026-12-25: the ground of the map's land (Data/Lands) under a map-relative point with the point land-relative, nil on
-- the map's own square.
local function landAt(map: Maps.MapDef, x: number, z: number): (LandTerrain.Land?, number, number)
	local wx, wz = map.offset.x + x, map.offset.z + z
	local land = Lands.at(wx, wz)
	if not land or land.map ~= map.id then
		return nil, 0, 0
	end
	return LandTerrain.get(land.id), wx - land.x, wz - land.z
end

-- Decoration theme at a point (S26): the `decor` of the area under the point shifted by up to THEME_JITTER studs,
-- else (outside every area) the Meadows' surface theme, else nil (the map's biome).
local function themeAt(map: Maps.MapDef, areas: any, x: number, z: number, rng: Random): string?
	if not areas then
		return nil
	end
	local jx = x + (rng:NextNumber() - 0.5) * 2 * THEME_JITTER
	local jz = z + (rng:NextNumber() - 0.5) * 2 * THEME_JITTER
	local area = Areas.areaAt(map.id, jx, jz)
	if area and area.land then
		return area.decor
	end
	local ground, lx, lz = landAt(map, x, z)
	if ground then
		local theme = ground.T.themeAt(lx, lz)
		if THEMES[theme] then
			return theme
		elseif theme == "woods" or theme == "copse" then
			return "forest"
		end
		-- (a theme without its own plants: the region's; a meadow only on the Meadows' lands)
		return if map.id == "meadows" then "meadow" else ground.T.shape.defaultTheme
	end
	if area and area.decor then
		-- the toad mire is a marsh only around the water; its drier edges look like a meadow
		if area.decor == "marsh" and map.id == "meadows" and MeadowsTerrain.marshWeight(x, z) < 0.35 then
			return "meadow"
		end
		return area.decor
	end
	if map.id == "meadows" then
		local theme = MeadowsTerrain.themeAt(x, z)
		return if THEMES[theme] then theme elseif theme == "wet" then "meadow" else nil
	end
	-- S45: shaped regions: the surface theme of their terrain
	local region = RegionTerrain.get(map.id)
	if region then
		local theme = region.themeAt(x, z)
		return if THEMES[theme] then theme else nil
	end
	return nil
end

-- Shore of a stream, a lake or a marsh pool on the Meadows (from the height function); other maps: lake circles.
local function shore(map: Maps.MapDef, areas: any, x: number, z: number): boolean
	local ground, lx, lz = landAt(map, x, z)
	if ground then
		local sd, ld = ground.T.streamDistance(lx, lz), ground.T.lakeDistance(lx, lz)
		return (sd > -0.5 and sd < 5) or (ld > -1.5 and ld < 6) or ground.T.marshWeight(lx, lz) > 0.55
	end
	if map.id == "meadows" then
		local sd = MeadowsTerrain.streamDistance(x, z)
		local ld = MeadowsTerrain.lakeDistance(x, z)
		return (sd > -0.5 and sd < 5) or (ld > -1.5 and ld < 6) or MeadowsTerrain.marshWeight(x, z) > 0.55
	end
	local region = RegionTerrain.get(map.id)
	if region then
		local sd = region.streamDistance(x, z)
		local ld = region.lakeDistance(x, z)
		if (sd > -0.5 and sd < 5) or (ld > -1.5 and ld < 6) or region.marshWeight(x, z) > 0.4 then
			return true
		end
		-- S47: the snowy shore of a sheet of ice (frozen lakes; the `lakes` circles are only ice holes there)
		if region.shape.frozenLakes and region.ice(x, z) == nil then
			for _, o in { { 6, 0 }, { -6, 0 }, { 0, 6 }, { 0, -6 } } do
				if region.ice(x + o[1], z + o[2]) ~= nil then
					return true
				end
			end
		end
		return false
	end
	return areas ~= nil and nearWater(areas.lakes, x, z)
end

-- W31 (Studio review: a pebble lay in a portal's opening): nothing within this many studs of a portal, gate or exit
-- (the painted arch's real footprint, 21 x 16.5 with its base slab, reaches 13.3 from its middle; Studio: tall grass
-- leaning over the base step at the Smugglers' Hideout, so tufts keep 2.7 studs off its corners; the terrain's own
-- decoration grass keeps off them too, Logic/TerrainLayers.clearPortals)
local PORTAL_KEEP = 16

local function nearPortal(portals: { Portals.Portal }, x: number, z: number): boolean
	for _, p in portals do
		if (x - p.x) ^ 2 + (z - p.z) ^ 2 < PORTAL_KEEP * PORTAL_KEEP then
			return true
		end
	end
	return false
end

local function buildChunk(map: Maps.MapDef, cx: number, cz: number): { BasePart }
	local parts: { BasePart } = {}
	local portals = Portals.onMap(map.id)
	local biome = BIOMES[map.biome]
	if not biome or (map.biome == "dungeon" and not CaveTerrain.has(map.id)) then
		return parts
	end
	local themed = Areas.byMap[map.id] ~= nil and Areas.byMap[map.id].areas[1].decor ~= nil
	local rng = Random.new(seedOf(`{map.id}:{cx}:{cz}`))
	local size = Config.DecorChunk
	local areas = Areas.byMap[map.id]
	local cave = Areas.caves.get(map.id)
	local rooms = if cave then AreaSpawns.caveRooms(cave) else nil
	local inCave = map.biome == "cave" or map.biome == "crypt"
	local origin = Vector3.new(map.offset.x, map.offset.y, map.offset.z)
	-- S48: caves on the engine
	local engine = CaveTerrain.get(map.id)
	-- W29: the graphics level keeps the first share of the tries (a subset of the same layout)
	local tries = GraphicsLevel.decorTries(
		State.Get({ "account", "settings", "quality" }),
		if themed or engine then THEME_MAX else biome.count
	)
	-- 2026-12-26: more tries for the lands' banks alone (a brook is 2 % of the ground, so the others hardly meet one)
	local banks = if map.biome == "grass" then math.floor(tries * BANK_TRIES) else 0
	for i = 1, tries + banks do
		local x = cx * size + rng:NextNumber() * size
		local z = cz * size + rng:NextNumber() * size
		if i > tries and not (areas and landAt(map, x, z) and shore(map, areas, x, z)) then
			continue
		end
		local mix = biome.mix
		if themed then
			local theme = THEMES[themeAt(map, areas, x, z, rng) or ""]
			if theme then
				if rng:NextNumber() * THEME_MAX > theme.count then
					continue
				end
				mix = theme.mix
			elseif rng:NextNumber() * THEME_MAX > biome.count then
				continue
			end
		end
		local floorY: number? = nil
		if engine then
			local c = engine.column(x, z)
			if not c.open or c.liquid then
				continue
			end
			floorY = c.floor
			local index = c.room
			local decor = if index then engine.rooms[index].decor else nil
			local theme = THEMES[decor or ""]
			if theme then
				if rng:NextNumber() * THEME_MAX > theme.count then
					continue
				end
				mix = theme.mix
			end
		end
		local key = pick(mix, rng)
		if inCave or map.biome == "dungeon" then
			if rng:NextNumber() > UNDER_KEEP then
				continue
			end
			key = underKey(key)
		end
		local land, lx, lz = landAt(map, x, z)
		local low = if land then LowCover.at(land.land.id, lx, lz) else LowCover.at(map.id, x, z)
		if land and map.biome == "grass" then
			key = if areas and shore(map, areas, x, z) then "reedBank" else driftKey(key, lx, lz, rng)
		end
		if low then
			key = lowKey(key)
		end
		local template = T[key]
		if not land and (math.abs(x) > map.size.x / 2 - 4 or math.abs(z) > map.size.z / 2 - 4) then
			continue
		end
		if nearPortal(portals, x, z) then
			continue
		end
		if inCave and not engine and not inRoom(rooms, x, z) then
			continue
		end
		if areas then
			if template.water and not shore(map, areas, x, z) then
				continue
			end
			if AreaSpawns.nearRoad(Areas.groundAt(areas, x, z).roads, x, z, 1) then
				continue
			end
		elseif template.water then
			continue
		end
		local inCity = map.biome == "city"
		local insideWalls = inCity and TownTerrain.insideWalls(x, z)
		if insideWalls and (rng:NextNumber() > CITY_INSIDE_SHARE or not TownTerrain.isOpen(x, z, 1)) then
			continue
		end
		-- W28: nothing grows on the Ristalle or its paved forecourt
		if inCity and TownTerrain.inArena(x, z, TownTerrain.ARENA_MARGIN) then
			continue
		end
		local from = origin + Vector3.new(x, if floorY then floorY + 3 elseif inCave then 4 else 120, z)
		local hit = Workspace:Raycast(from, Vector3.new(0, -200, 0), rayParams)
		if not hit or (hit.Material == Enum.Material.Water) ~= (template.onWater == true) then
			continue
		end
		-- S46: nothing lies on lava
		if hit.Material == Enum.Material.CrackedLava then
			continue
		end
		-- 2026-12-24: the patch of snow round the frosted wolf in the summer Meadows stays bare
		if map.biome == "grass" and hit.Material == Enum.Material.Snow then
			continue
		end
		if template.grows and not GREEN[hit.Material] then
			continue
		end
		if template.blades and hit.Material == Enum.Material.Grass and not template.onGrass then
			continue
		end
		if inCity and hit.Material ~= Enum.Material.Grass and hit.Material ~= Enum.Material.LeafyGrass then
			continue
		end
		local position = hit.Position
		if template.ceiling then
			local up = Workspace:Raycast(hit.Position + Vector3.new(0, 1, 0), Vector3.new(0, 60, 0), rayParams)
			if not up then
				continue
			end
			position = up.Position
		end
		local yaw = rng:NextNumber() * math.pi * 2
		local patch = template.patch
		if patch then
			-- the parts follow the slope under the point; each turned and leaning its own way
			local normal = hit.Normal
			for _ = 1, patch.count do
				local a = rng:NextNumber() * math.pi * 2
				local d = math.sqrt(rng:NextNumber()) * patch.radius
				local dx, dz = math.cos(a) * d, math.sin(a) * d
				local dy = -(normal.X * dx + normal.Z * dz) / math.max(normal.Y, 0.5)
				local of = patch.of[rng:NextInteger(1, #patch.of)]
				local part = acquire(of)
				-- how much deeper than its full height it stands
				local sunk = rng:NextNumber() * T[of].lift * 0.3
				local root = CFrame.new(position + Vector3.new(dx, dy - sunk, dz))
					* CFrame.Angles(0, rng:NextNumber() * math.pi * 2, 0)
					* CFrame.Angles(-rng:NextNumber() * 0.2, 0, 0)
				part.CFrame = root * CFrame.new(0, T[of].lift, 0)
				part.Parent = folder
				table.insert(parts, part)
				local under: { string } = if patch.stem
					then { "stem", "flowerLeaf" }
					elseif of == "cattailHead" then { "cattailStalk" }
					else {}
				for _, piece in under do
					local extra = acquire(piece)
					local y = if piece == "stem" then T[of].lift - T.stem.size.Y / 2 else T[piece].lift
					extra.CFrame = root * CFrame.new(0, y, 0)
					if piece == "flowerLeaf" then
						extra.CFrame *= CFrame.new(0, 0, -0.14) * CFrame.Angles(-0.5, 0, 0)
					end
					extra.Parent = folder
					table.insert(parts, extra)
				end
			end
			continue
		end
		local blades = template.blades
		if blades then
			-- each blade leans outward from the root; the pooled parts keep their size, a lower one stands deeper
			for k = 1, blades do
				local out = rng:NextNumber()
				local blade = acquire(key)
				blade.CFrame = CFrame.new(position)
					* CFrame.Angles(0, yaw + (k + out * 0.5) / blades * math.pi * 2, 0)
					* CFrame.new(0, -0.05, -0.08)
					* CFrame.Angles(-0.12 - out * 0.45, 0, 0)
					* CFrame.new(0, template.size.Y / 2 - rng:NextNumber() * 0.4 * math.min(template.size.Y, 1), 0)
				blade.Parent = folder
				table.insert(parts, blade)
			end
			continue
		end
		local blooms = template.blooms
		if blooms then
			-- the heads lean apart from one root; in the terrain's own tall grass they stand higher and need no stems;
			-- 2026-12-25: low where monsters stand, and in the terrain's grass once it is short (Terrain.GrassLength)
			local inGrass = hit.Material == Enum.Material.Grass
			local short = low or grassShort()
			local base = if not short
				then template.lift + (if inGrass then 0.35 else 0)
				elseif inGrass then 0.3
				else 0.45
			for k = 1, blooms do
				local lean = 0.15 + rng:NextNumber() * 0.3
				local root = CFrame.new(position)
					* CFrame.Angles(0, yaw + k / blooms * math.pi * 2, 0)
					* CFrame.Angles(-lean, 0, 0)
				local high = base + rng:NextNumber() * 0.25
				local head = acquire(key)
				head.CFrame = root * CFrame.new(0, high, 0)
				head.Parent = folder
				table.insert(parts, head)
				if not inGrass then
					local stem = acquire("stem")
					stem.CFrame = root * CFrame.new(0, high - T.stem.size.Y / 2, 0)
					stem.Parent = folder
					table.insert(parts, stem)
				end
			end
			continue
		end
		local cframe = CFrame.new(position + Vector3.new(0, template.lift, 0)) * CFrame.Angles(0, yaw, 0)
		if template.tilt then
			cframe *= CFrame.Angles((rng:NextNumber() - 0.5) * 0.6, 0, (rng:NextNumber() - 0.5) * 0.6)
		end
		local part = acquire(key)
		part.CFrame = cframe
		part.Parent = folder
		table.insert(parts, part)
	end
	return parts
end

local function unloadAll()
	for key, parts in chunks do
		for _, part in parts do
			release(part)
		end
		chunks[key] = nil
	end
end

-- "World detail" radius, capped by the graphics level (W29: low quality = the "low" radius).
local function radius(): number
	local level = GraphicsLevel.detail(
		State.Get({ "account", "settings", "quality" }),
		State.Get({ "account", "settings", "decor" })
	)
	return (Config.DecorRadius :: any)[level] or Config.DecorRadius.mid
end

-- Loads up to `budget` missing chunks around the player and unloads far ones. Open world S1 (UI/WorldPos.Near): the
-- maps near the seam all keep their chunks (keyed "<map>|cx:cz"), so walking across a way neither clears the map left
-- behind nor waits for the new one; with the prototype off Near is the current map alone, and a map change releases
-- the old map's chunks at once, as before.
local function update(budget: number)
	local mapId = State.Get({ "character", "location", "map" })
	local map = type(mapId) == "string" and Maps.get(mapId) or nil
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not map or not root then
		return
	end
	-- W29: a new graphics level changes the density: the chunks are built again
	local quality = State.Get({ "account", "settings", "quality" })
	if quality ~= builtQuality then
		unloadAll()
		builtQuality = quality
	end
	local shown: { Maps.MapDef } = { map }
	for _, id in WorldPos.get().near do
		local near = Maps.get(id)
		if near and near.id ~= map.id then
			table.insert(shown, near)
		end
	end
	local size = Config.DecorChunk
	local reach = radius()
	local wanted: { [string]: { any } } = {}
	for _, m in shown do
		local px, pz = root.Position.X - m.offset.x, root.Position.Z - m.offset.z
		local hx, hz = m.size.x / 2, m.size.z / 2
		local minX, maxX = math.floor((px - reach) / size), math.floor((px + reach) / size)
		local minZ, maxZ = math.floor((pz - reach) / size), math.floor((pz + reach) / size)
		for cx = minX, maxX do
			for cz = minZ, maxZ do
				local mx, mz = (cx + 0.5) * size, (cz + 0.5) * size
				local inside = m == map or (math.abs(mx) <= hx + size and math.abs(mz) <= hz + size)
				if inside and (mx - px) ^ 2 + (mz - pz) ^ 2 <= (reach + size * 0.7) ^ 2 then
					wanted[`{m.id}|{cx}:{cz}`] = { m, cx, cz, (mx - px) ^ 2 + (mz - pz) ^ 2 }
				end
			end
		end
	end
	for key, parts in chunks do
		if not wanted[key] then
			for _, part in parts do
				release(part)
			end
			chunks[key] = nil
		end
	end
	-- Nearest missing chunks first.
	local missing = {}
	for key, c in wanted do
		if not chunks[key] then
			table.insert(missing, { key = key, map = c[1], cx = c[2], cz = c[3], d = c[4] })
		end
	end
	table.sort(missing, function(a, b)
		return a.d < b.d
	end)
	for i = 1, math.min(budget, #missing) do
		local c = missing[i]
		chunks[c.key] = buildChunk(c.map, c.cx, c.cz)
	end
end

-- Active chunks and pooled parts (admin /perf on the client).
function DecorController.Stats(): (number, number, number)
	local active, parts = 0, 0
	for _, list in chunks do
		active += 1
		parts += #list
	end
	return active, parts, frameTime
end

function DecorController.Init()
	folder = Instance.new("Folder")
	folder.Name = "Vaelthorn_ClientDecor"
	folder.Parent = Workspace
end

function DecorController.Start()
	local accumulator = 0
	RunService.Heartbeat:Connect(function(dt: number)
		frameTime = frameTime * 0.9 + dt * 0.1
		accumulator += dt
		if accumulator < 0.125 then
			return
		end
		accumulator = 0
		local probe = FrameProbe.start()
		local ok, err = pcall(function()
			update(1)
		end)
		if not ok then
			warn(`[DecorController] {err}`)
		end
		FrameProbe.stop("Decor.update", probe)
	end)
end

return DecorController
