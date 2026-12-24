--!strict
-- miasto R13 (2026-12-22, art/zespol/miasto/meble-ulic v3, owner 100/100): the street furniture (Data/Town
-- `furniture`, placed by Logic/TownFurniture through tools/town_furniture.luau): signposts at the crossings by the
-- gates and squares, wells on the squares without one, troughs by the gates and the stable, benches with their backs
-- to a square's edge, poster columns round the Rynek, rain barrels against a house's side wall, peddlers' carts by the
-- markets. One Build per piece, its model one kit slot "prop:street<Kind>" (Data/Kit, 1:1, the pivot the middle of
-- its base on the ground, front local -Z) on the client's detail level, seated on its own ground. The generator's
-- pieces are only the solid bodies (a curb, a post, a trough, a cart's box): shell boxes that collide unseen under
-- the model (Kit.KEEP_PIECES "prop:street") and stand in while it is not imported. The signpost's and the cart's
-- lanterns (Neon in the model) get a light (WPISY v3). Pure.

local Blueprint = require("./Blueprint")
local KitSeat = require("../KitSeat")
local Parts = require("./Parts")
local Structures = require("./Structures")

type Build = Structures.Build
type Ground = (x: number, z: number) -> number

local o = Parts.o

local Furniture = {}

-- Each kind's ground footprint in the slot's frame (x0, x1, z0, z1; the art's Blender x turned to -x, its y kept, front
-- local -Z) and the radius it keeps from other things (its whole box, the signpost's boards included).
export type Spec = { box: { number }, r: number, model: string }
Furniture.KINDS = table.freeze({
	signpost = { box = { -1.4, 1.4, -1.4, 1.4 }, r = 3.2, model = "city_street_signpost_01" },
	well = { box = { -3.1, 3.03, -2.91, 2.82 }, r = 3.4, model = "city_street_well_01" },
	trough = { box = { -3.63, 3.6, -1.9, 2.11 }, r = 3.8, model = "city_street_trough_01" },
	bench = { box = { -3.38, 3.29, -1.01, 1.56 }, r = 3.5, model = "city_street_bench_01" },
	postercolumn = { box = { -1.95, 1.95, -1.95, 1.95 }, r = 2.4, model = "city_street_postercolumn_01" },
	rainbarrels = { box = { -3.48, 2.73, -1.77, 1.22 }, r = 3.5, model = "city_street_rainbarrels_01" },
	peddlercart = { box = { -2.05, 2.05, -3.11, 1.56 }, r = 3.4, model = "city_street_peddlercart_01" },
	-- miasto R26 (2026-12-24, art/zespol/miasto/rynek-zycie v2 and przedpola v2): the scenes on the Rynek and before the
	-- Great Forge, the arena and the Hunters' Lodge, at the plan's own spots (TownFurniture.SCENES)
	innGarden = { box = { -11.44, 11.44, -7.12, 7.18 }, r = 12, model = "city_rynek_garden_01" },
	herald = { box = { -6.41, 6.41, -4.02, 4.18 }, r = 7, model = "city_rynek_herald_01" },
	wagon = { box = { -7.86, 6.99, -4.62, 4.75 }, r = 8, model = "city_rynek_wagon_01" },
	fruitStall = { box = { -6.26, 6.18, -3.84, 4.08 }, r = 6.8, model = "city_rynek_fruit_01" },
	-- miasto R28 (art/zespol/miasto/rynek-zycie2 v2): the minstrel's stage, the flower shop, the cider cart
	bard = { box = { -8.17, 8.24, -6.33, 6.89 }, r = 8.8, model = "city_rynek_bard_01" },
	flowerShop = { box = { -6.85, 6.86, -4.07, 4.15 }, r = 7.4, model = "city_rynek_flowers_01" },
	ciderWagon = { box = { -7.54, 7.43, -5.56, 5.35 }, r = 8.2, model = "city_rynek_cider_01" },
	forgeYard = { box = { -9.27, 9.3, -6.14, 6.72 }, r = 10, model = "city_yard_forge_01" },
	oreYard = { box = { -5.17, 5.25, -4.25, 4.3 }, r = 6, model = "city_yard_ore_01" },
	archeryRange = { box = { -7.38, 7.45, -12.2, 12.28 }, r = 12.5, model = "city_yard_archery_01" },
	ticketBooth = { box = { -7.23, 7.12, -4.68, 5.29 }, r = 7.5, model = "city_yard_arena_01" },
	-- miasto R31 (art/zespol/miasto/rynek-zycie3 and nabrzeze-arena v3)
	puppetBooth = { box = { -3.99, 4.4, -4.08, 4.73 }, r = 5.6, model = "city_rynek_puppet_01" },
	oldLinden = { box = { -5.11, 5.66, -5.42, 5.44 }, r = 6.4, model = "city_rynek_linden_01" },
	baker = { box = { -5.51, 5.55, -4.34, 3.75 }, r = 6.7, model = "city_rynek_baker_01" },
	quayMarket = { box = { -5.95, 5.96, -2.01, 2.85 }, r = 6.4, model = "city_quay_market_01" },
	arenaStall = { box = { -5.98, 5.9, -3.89, 3.97 }, r = 7.1, model = "city_arena_stall_01" },
	arenaShields = { box = { -4.5, 4.52, -1.19, 0.98 }, r = 4.7, model = "city_arena_shields_01" },
}) :: { [string]: Spec }

local STONE = { c = "#7E7A72", m = "Slate" }
local WOOD = { c = "#56402F", m = "Wood" }
local PLASTER = { c = "#B9AE97", m = "SmoothPlastic" }
local LANTERN = "#FFBA6E"

-- "well" -> "prop:streetWell"
function Furniture.key(kind: string): string
	return "prop:street" .. string.upper(string.sub(kind, 1, 1)) .. string.sub(kind, 2)
end

-- The radius of the ground a piece is seated on (its footprint's farthest corner).
function Furniture.seatR(kind: string): number
	local b = Furniture.KINDS[kind].box
	return math.max(math.abs(b[1]), math.abs(b[2]), math.abs(b[3]), math.abs(b[4]))
end

local function solid(bp: any, sx: number, sy: number, sz: number, x: number, y: number, z: number, look: any)
	bp:box(sx, sy, sz, x, y, z, o(look, "shell", { q = true }))
end

local function upright(bp: any, h: number, d: number, x: number, y: number, z: number, look: any)
	bp:add("cyl", h, d, d, x, y, z, 0, 0, 90, o(look, "shell", { q = true }))
end

-- a lantern's glow (the model's Neon takes its colour, Util/BlueprintBuild) and its light
local function lantern(bp: any, x: number, y: number, z: number, range: number, brightness: number)
	bp:box(0.4, 0.5, 0.4, x, y, z, { c = "#FFD08A", m = "Neon", lod = "detail", t = 0.2, tag = "lamp" })
	bp:light(x, y, z, LANTERN, range, brightness, "lamp")
end

-- miasto R26: the scenes' solid bodies and lights, in the art's own frame as its WPISY.md lists them (Blender x, y off the
-- pivot, z up; the slot's half turn puts (x, y) on local (-x, y)): boxes { x, y, z, sx, sy, sz, turn about z },
-- lights { x, y, z, range, brightness }.
type Scene = { boxes: { { number } }, lights: { { number } } }
local SCENES: { [string]: Scene } = {
	puppetBooth = {
		boxes = {
			{ 0, 2.55, 4.5, 5, 3.5, 9, 0 },
			{ 0, 0.45, 3.35, 5.4, 0.9, 0.3, 0 }, -- the playboard
			{ -2, -1.15, 0.5, 3, 1.15, 1, 9 },
			{ 2.1, -1.35, 0.5, 3, 1.15, 1, -10 },
			{ -0.1, -3.45, 0.53, 3.6, 1.15, 1.05, 2 },
			{ -3.45, 0.55, 0.52, 1.6, 1.6, 1.04, 17 },
		},
		lights = { { 0, -0.4, 5.4, 14, 1 } },
	},
	oldLinden = {
		boxes = {
			-- the ring bench out of three slabs, the planter, the trunk
			{ -0.7, 0.95, 0.78, 7.8, 3.6, 1.55, 0 },
			{ -0.7, 0.95, 0.78, 3.6, 7.8, 1.55, 0 },
			{ -0.7, 0.95, 0.78, 6, 6, 1.55, 0 },
			{ -0.7, 0.95, 1.18, 5.6, 3.4, 2.35, 0 },
			{ -0.7, 0.95, 1.18, 3.4, 5.6, 2.35, 0 },
			{ -0.6, 0.95, 5, 1.9, 1.9, 6, 0 },
			{ 2.85, -3.75, 1.32, 2, 2, 2.63, 0 },
			{ 4.5, -3.3, 0.78, 1, 1, 1.55, 0 },
			{ 2.45, -4.85, 0.78, 1, 1, 1.55, 0 },
		},
		lights = { { 0, -1.6, 6.4, 18, 1 } },
	},
	baker = {
		boxes = {
			{ -3, 1.2, 1.15, 4.6, 4.6, 2.3, 0 },
			{ -3, 1.2, 3.3, 3.6, 3.6, 2, 0 },
			{ -3, -1.3, 2.15, 3, 1.2, 0.3, 0 }, -- the oven's shelf
			{ -3, 1.95, 5.6, 1.5, 1.5, 2.6, 0 },
			{ 2.35, 3.1, 3.2, 5.9, 1.2, 6.4, 0 },
			{ 2.35, -2.05, 1.5, 4.9, 1.5, 3, 0 },
			{ -0.45, -1.95, 3.4, 0.5, 0.5, 6.8, 0 },
			{ 5.15, -1.95, 3.4, 0.5, 0.5, 6.8, 0 },
			{ 4.6, -3.45, 0.85, 1.5, 1.4, 1.7, 0 },
			{ 3.35, -3.5, 0.65, 1.5, 1.5, 1.3, 0 },
			{ 0.15, -3.45, 0.55, 1.4, 1.4, 1.1, 0 },
		},
		lights = { { -3, -2.3, 3.4, 14, 1.2 }, { 3, -1, 5, 14, 0.9 } },
	},
	quayMarket = {
		boxes = {
			-- the net on its piles in two runs, the counter
			{ -3.7, 1.75, 2.35, 3.8, 0.7, 4.7, 10 },
			{ -0.5, 2.2, 2.35, 3.8, 0.7, 4.7, 3 },
			{ 2.05, -0.95, 1.38, 4.4, 1.9, 2.76, 0 },
			-- the crates with the oars, the cask, the basket of fish, the coil
			{ 5.05, 0.2, 1.55, 1.7, 2.2, 3.1, 0 },
			{ 3.35, 1.55, 1.25, 1.8, 1.8, 2.5, 0 },
			{ -4.35, -0.6, 0.55, 1.6, 1.6, 1.1, 0 },
			{ -1.55, -0.75, 0.4, 1.8, 1.8, 0.8, 0 },
		},
		lights = { { -2.2, 1.5, 5.4, 16, 1 } },
	},
	arenaStall = {
		boxes = {
			{ -2.12, -0.85, 1.5, 6, 1.5, 3, 0 },
			{ -2.12, 2.5, 3.2, 6.8, 0.4, 6.4, 0 },
			{ -5.45, -0.9, 3.5, 0.5, 0.5, 7, 0 },
			{ 1.2, -0.9, 3.5, 0.5, 0.5, 7, 0 },
			{ -5.45, 2.55, 4.25, 0.5, 0.5, 8.5, 0 },
			{ 1.2, 2.55, 4.25, 0.5, 0.5, 8.5, 0 },
			-- the cask of swords, the betting board, the benches, the stores behind
			{ 2.2, -1.75, 1.25, 1.8, 1.8, 2.5, 0 },
			{ 4.22, 0.5, 2.9, 3, 0.5, 5.8, -9 },
			{ -4.2, -3.1, 0.75, 3, 1.15, 1.5, 8 },
			{ 4.2, -2.95, 0.75, 3, 1.15, 1.5, -6 },
			{ -2.4, 3.3, 0.7, 5.4, 1.2, 1.4, 0 },
		},
		lights = { { -2.1, -2.1, 4.8, 18, 1 } },
	},
	arenaShields = {
		boxes = {
			{ 0, 0, 2.05, 6.6, 1.5, 4.1, 0 },
			{ -3.8, 0, 1.5, 1.4, 1.7, 3, 0 },
			{ 3.8, 0, 1.5, 1.4, 1.7, 3, 0 },
		},
		lights = { { -3.8, -0.8, 4.8, 14, 1 }, { 3.8, -0.8, 4.8, 14, 1 } },
	},
	innGarden = {
		boxes = {
			{ -5, -6.5, 1.1, 11.6, 1.2, 2.2, 0 },
			{ 7.65, -6.5, 1.1, 6.6, 1.2, 2.2, 0 },
			{ 0, 6.5, 1.1, 22, 0.6, 2.2, 0 },
			{ -10.8, 0, 1.1, 0.6, 13, 2.2, 0 },
			{ 10.8, 0, 1.1, 0.6, 13, 2.2, 0 },
			{ -10.2, -5.3, 4.4, 0.6, 0.6, 8.8, 0 },
			{ -10.2, 5.3, 4.4, 0.6, 0.6, 8.8, 0 },
			{ -0.6, -5.3, 4.4, 0.6, 0.6, 8.8, 0 },
			{ -0.6, 5.3, 4.4, 0.6, 0.6, 8.8, 0 },
			{ 10.2, -5.3, 4.4, 0.6, 0.6, 8.8, 0 },
			{ 10.2, 5.3, 4.4, 0.6, 0.6, 8.8, 0 },
			{ -5.5, -2.55, 1.45, 6, 2.3, 2.9, 2 },
			{ -4.6, 2.75, 1.45, 5.6, 2.3, 2.9, -2 },
			{ 4.6, 3.2, 1.45, 5.6, 2.3, 2.9, 3 },
			{ 7, -2.75, 1.45, 5.2, 2.3, 2.9, 93 },
			{ -9, 3.3, 1.5, 2, 2.6, 3, 0 },
		},
		lights = { { 1.5, 0, 6.6, 20, 1.1 } },
	},
	herald = {
		boxes = {
			{ 0, 0.98, 1.05, 10, 5.95, 2.1, 0 },
			{ 0, -2.9, 0.26, 3.6, 2.2, 0.53, 0 },
			{ 0, -2.56, 0.53, 3.6, 1.52, 1.05, 0 },
			{ 0, -2.22, 0.79, 3.6, 0.84, 1.58, 0 },
			{ -4.35, 0.35, 5.85, 0.8, 0.8, 7.5, 0 },
			{ 4.35, 0.35, 5.85, 0.8, 0.8, 7.5, 0 },
			{ -4.35, 3.45, 5.85, 0.8, 0.8, 7.5, 0 },
			{ 4.35, 3.45, 5.85, 0.8, 0.8, 7.5, 0 },
			{ 0, 3.4, 3.15, 8.7, 0.5, 2.1, 0 },
			{ -2.75, -0.8, 3.5, 1.9, 1.3, 2.8, 0 },
			{ 2.85, -0.55, 3.6, 2.4, 2.4, 3, 0 },
			{ -5.5, -3.15, 2.2, 1.6, 1.6, 4.4, 0 },
			{ 5.5, -3.15, 2.2, 1.6, 1.6, 4.4, 0 },
		},
		lights = { { 0, -3.15, 4.9, 20, 1.2 } },
	},
	wagon = {
		boxes = {
			{ -0.7, 2.35, 3.8, 8.4, 4.6, 7.6, 0 },
			{ -6, 2.35, 0.6, 2.2, 2.2, 1.2, 0 },
			{ -1.7, -2.85, 1.45, 3.8, 2.8, 2.9, 0 },
			{ -5.3, -1.8, 1.25, 3.2, 3.6, 2.5, 0 },
			{ -5.6, -3.7, 0.8, 2.6, 1.8, 1.6, 0 },
			{ 2.35, -2.9, 2.6, 2.6, 2, 5.2, 0 },
			{ 6.7, -0.75, 1.7, 2.3, 2.1, 3.4, 3 },
			{ 6.6, -3.2, 1, 1.8, 1.7, 2, -6 },
		},
		lights = {},
	},
	fruitStall = {
		boxes = {
			{ -1.07, -2.05, 0.9, 7.1, 1.4, 1.8, 0 },
			{ -1.07, -0.65, 1.35, 7.1, 1.4, 2.7, 0 },
			{ -1.07, 0.75, 1.8, 7.1, 1.5, 3.6, 0 },
			{ 0, 3.2, 2.25, 9.5, 0.5, 4.5, 0 },
			{ -4.75, -2, 3.8, 0.6, 0.6, 7.6, 0 },
			{ 4.75, -2, 3.8, 0.6, 0.6, 7.6, 0 },
			{ 4.15, 0.8, 1.6, 3, 1.6, 3.2, 0 },
			{ 4.4, -1.9, 0.8, 3, 3.2, 1.6, 0 },
			{ -5.2, -1.6, 0.8, 1.6, 4.2, 1.6, 0 },
		},
		lights = { { 0, -3.2, 5.6, 16, 1 } },
	},
	bard = {
		boxes = {
			{ 0, 1.75, 0.55, 8.6, 3.6, 1.1, 0 },
			{ 0, 1.75, 0.55, 3.6, 8.6, 1.1, 0 },
			{ 0, 1.75, 0.55, 6.2, 6.2, 1.1, 0 },
			{ 0, -2.98, 0.28, 3.4, 1, 0.56, 0 },
			{ -2.72, -0.97, 4.7, 0.6, 0.6, 7.2, 0 },
			{ 2.72, -0.97, 4.7, 0.6, 0.6, 7.2, 0 },
			{ -2.72, 4.47, 4.7, 0.6, 0.6, 7.2, 0 },
			{ 2.72, 4.47, 4.7, 0.6, 0.6, 7.2, 0 },
			{ 2, 0.75, 1.95, 1.9, 1.9, 1.7, 0 },
			{ -7.09, -1.12, 0.74, 3.4, 1.15, 1.48, -68 },
			{ -3.83, -4.88, 0.74, 3.4, 1.15, 1.48, -30 },
			{ 3.83, -4.88, 0.74, 3.5, 1.15, 1.48, 30 },
			{ 7.09, -1.12, 0.74, 3.3, 1.15, 1.48, 68 },
		},
		lights = { { 0, -1.9, 5.4, 18, 1 } },
	},
	flowerShop = {
		boxes = {
			{ -1.6, -0.25, 0.43, 7.6, 1.4, 0.85, 0 },
			{ -1.6, 1.15, 0.9, 7.6, 1.4, 1.8, 0 },
			{ -1.6, 2.55, 1.38, 7.6, 1.4, 2.75, 0 },
			{ -1.6, 3.55, 2.05, 8.7, 0.4, 4.1, 0 },
			{ -5.95, -1.55, 3.6, 0.5, 0.5, 7.2, 0 },
			{ 2.75, -1.55, 3.6, 0.5, 0.5, 7.2, 0 },
			{ -5.95, 3.55, 4.65, 0.5, 0.5, 9.3, 0 },
			{ 2.75, 3.55, 4.65, 0.5, 0.5, 9.3, 0 },
			{ -5.7, -2.95, 1, 1.4, 1.4, 2, 0 },
			{ 4.94, -1.15, 1.3, 3.3, 3.2, 2.6, 112 },
			{ -2, -3, 0.35, 2, 1.4, 0.7, 11 },
		},
		lights = { { -1.6, -2.6, 5.2, 16, 1 } },
	},
	ciderWagon = {
		boxes = {
			{ -0.7, 2.35, 3.35, 7.6, 4.4, 6.7, 0 },
			{ -5.6, 2.35, 0.7, 2.3, 2, 1.4, 0 },
			{ -0.7, -0.6, 1.53, 6.2, 1.5, 3.05, 0 },
			{ -4.95, -1.75, 3.7, 0.5, 0.5, 7.4, 0 },
			{ 3.55, -1.75, 3.7, 0.5, 0.5, 7.4, 0 },
			{ -4.95, 4.85, 4.65, 0.5, 0.5, 9.3, 0 },
			{ 3.55, 4.85, 4.65, 0.5, 0.5, 9.3, 0 },
			{ -6.05, -3.2, 1.6, 2.2, 2.2, 3.2, 0 },
			{ 3, -3.5, 1.6, 2.2, 2.2, 3.2, 0 },
			{ 6, -1.6, 1.6, 2.2, 2.2, 3.2, 0 },
			{ -2.5, -4.84, 0.75, 3.1, 1.15, 1.5, 6 },
			{ 5.7, -4.8, 0.75, 3.5, 1.15, 1.5, -6 },
			{ 5.75, 2.2, 1.5, 3.6, 1.9, 3, 0 },
			{ -6.5, 0.45, 0.7, 1.8, 1.6, 1.4, 7 },
		},
		lights = { { 1.45, -1, 4.2, 16, 1 } },
	},
	forgeYard = {
		boxes = {
			{ -4.95, 3.1, 1.3, 7.2, 4.8, 2.6, 0 },
			{ -8.3, 0.9, 2.85, 0.5, 0.5, 5.7, 0 },
			{ -1.6, 0.9, 2.85, 0.5, 0.5, 5.7, 0 },
			{ 1.9, 3.7, 0.7, 3.4, 3, 1.4, 0 },
			{ 6.24, 3.62, 1.1, 4.3, 3.7, 2.2, -7 },
			{ 4.2, -2.76, 2.1, 4, 2.8, 4.2, 8 },
			{ 8.46, -2.15, 0.95, 1.3, 3.3, 1.9, 8 },
			{ -3, -2.2, 1.52, 2.2, 2, 3.05, -10 },
			{ -6.6, -2.7, 0.9, 4.3, 2.1, 1.8, 17 },
		},
		lights = { { -1.6, 0.32, 4.45, 14, 0.8 }, { 1.8, 2.7, 1.6, 12, 1.1 } },
	},
	oreYard = {
		boxes = {
			{ -1.9, 1.05, 0.8, 4.6, 4, 1.6, 0 },
			{ -1.9, 1.05, 2.4, 2.4, 2.2, 1.6, 0 },
			{ -1.97, 3.3, 1.75, 5.6, 0.7, 3.5, 0 },
			{ -4.3, 1.85, 1.35, 0.6, 2.8, 2.7, 0 },
			{ 0.18, -2.62, 1.1, 3.6, 2.1, 2.2, 11 },
			{ 3, 2.84, 1.8, 4.2, 1.7, 3.6, -17 },
			{ 3.9, -0.05, 0.85, 1.8, 1.7, 1.7, 7 },
			{ 3.9, -2, 0.75, 1.8, 1.6, 1.5, 17 },
		},
		lights = { { 4.64, 2.27, 4.1, 13, 0.8 } },
	},
	archeryRange = {
		boxes = {
			{ -6.45, 1.7, 0.75, 0.4, 13.8, 1.5, 0 },
			{ -2.15, 1.7, 0.75, 0.4, 13.8, 1.5, 0 },
			{ 2.15, 1.7, 0.75, 0.4, 13.8, 1.5, 0 },
			{ 6.45, 1.7, 0.75, 0.4, 13.8, 1.5, 0 },
			{ -6.95, -6.1, 3, 0.6, 0.6, 6, 0 },
			{ 6.95, -6.1, 3, 0.6, 0.6, 6, 0 },
			{ -5.5, -8.4, 2.1, 1.9, 4.3, 4.2, -3 },
			{ 5.5, -8.4, 2.1, 1.9, 4.3, 4.2, 3 },
			{ 4.4, -11.2, 0.75, 3.5, 0.9, 1.5, 0 },
			{ 0, 9.95, 2.7, 13.6, 3, 5.4, 0 },
		},
		lights = { { 0, -6.1, 4.97, 20, 1 } },
	},
	ticketBooth = {
		boxes = {
			{ -3.15, 2.2, 3.45, 6, 4.4, 6.9, 0 },
			{ -3.15, -0.2, 1.5, 4.1, 1, 3, 0 },
			{ 3.15, -0.75, 1.45, 5.4, 0.5, 2.9, 0 },
			{ -2.2, -3.55, 1.45, 8.5, 0.5, 2.9, 0 },
			{ -6.2, -2.4, 1.45, 0.5, 2.8, 2.9, 0 },
			{ 5.55, -2.15, 1.45, 0.5, 3.3, 2.9, 0 },
			{ 2, 1.95, 1.9, 2.2, 2.2, 3.8, 0 },
			{ 4.4, 3.3, 5.5, 1.4, 1.4, 11, 0 },
			{ 6, 1.1, 4.35, 1.4, 1.4, 8.7, 0 },
		},
		lights = { { 1, -1, 4.6, 18, 1.1 } },
	},
}

-- One piece with its foot at height `y` in the middle of `bp`'s frame (2026-12-23: the city's wells, the Rynek's bench,
-- Logic/TownGen/Props).
function Furniture.draw(bp: any, kind: string, y: number)
	bp:beginProp(Furniture.key(kind), 0, y, 0, 1, "detail")
	if kind == "signpost" then
		-- the stone foot and the post up to the lantern (art v3: the lantern at (-0.07, 8.85, 0.05))
		solid(bp, 1.6, 0.8, 1.6, 0, y + 0.4, 0, STONE)
		solid(bp, 0.5, 8.2, 0.5, 0, y + 4.5, 0, WOOD)
		lantern(bp, -0.07, y + 8.85, 0.05, 17, 0.9)
	elseif kind == "well" then
		upright(bp, 2.4, 5.2, 0, y + 1.2, 0, STONE)
		-- the stand-in's winch and roof
		for _, s in { -1, 1 } do
			bp:box(0.4, 6, 0.4, s * 2.8, y + 3, 0, o(WOOD, "detail"))
			bp:rbox(6.2, 0.3, 2.8, 0, y + 6.2, s * 1.15, s * 32, 0, 0, o(WOOD, "detail"))
		end
		bp:add("cyl", 5.2, 0.5, 0.5, 0, y + 4.4, 0, 0, 0, 0, o(WOOD, "detail"))
	elseif kind == "trough" then
		solid(bp, 5.6, 1.6, 1.8, 0, y + 0.8, 0, WOOD)
	elseif kind == "bench" then
		solid(bp, 6, 1.2, 1.1, 0, y + 0.6, -0.3, STONE)
		solid(bp, 6.4, 2.2, 0.7, 0, y + 1.1, 1.0, STONE)
	elseif kind == "postercolumn" then
		upright(bp, 6.5, 3.0, 0, y + 3.25, 0, PLASTER)
	elseif kind == "rainbarrels" then
		solid(bp, 5.4, 2.4, 2.4, -0.3, y + 1.2, -0.1, WOOD)
	elseif kind == "peddlercart" then
		-- the box on its two wheels (art v3: the lantern on its post at (-1.2, 3.02, 1.27))
		solid(bp, 3.2, 2.4, 2.4, 0, y + 1.2, 0, WOOD)
		lantern(bp, -1.2, y + 3.02, 1.27, 12, 0.7)
	end
	local scene = SCENES[kind]
	if scene then
		for _, b in scene.boxes do
			bp:rbox(b[4], b[6], b[5], -b[1], y + b[3], b[2], 0, b[7], 0, o(WOOD, "shell", { q = true }))
		end
		for _, l in scene.lights do
			-- (the model's own Neon glows; a light between two flames stands for both)
			bp:light(-l[1], y + l[3], l[2], LANTERN, l[4], l[5], "lamp")
		end
	end
	bp:endKit()
end

function Furniture.build(f: any, i: number, ground: Ground): Build
	local bp = Blueprint.new(15000 + i)
	Furniture.draw(bp, f.kind, KitSeat.seat(ground, f.x, f.z, Furniture.seatR(f.kind)))
	return { name = `Furniture_{f.id}`, bp = bp, at = { x = f.x, y = 0, z = f.z, rot = f.rot }, tag = "furniture" }
end

function Furniture.all(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	for i, f in city.furniture or {} do
		table.insert(out, Furniture.build(f, i, ground))
	end
	return out
end

return Furniture
