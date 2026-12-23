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
