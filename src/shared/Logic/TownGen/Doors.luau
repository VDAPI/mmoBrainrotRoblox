--!strict
-- miasto R31 (2026-12-24, art/zespol/miasto/przy-drzwiach v3; the critic: "nothing stands by the houses' doors"): one small
-- set (a bench, firewood, pots, a barrel, crates) against the front wall of a house, where its model leaves the wall
-- free (SPOTS, read off the models). By rule from the lots alone, after everything else: a set yields to the lamps,
-- signs, NPCs, furniture, other buildings and the roadway. A kit slot "prop:door<Kind>" on the client's near level
-- (Data/Kit.NEAR), its solid box the generator's (Kit.KEEP_PIECES). Pure.
-- miasto R35 (2026-12-25, art/zespol/miasto/towary v2; the critic: "few goods on Kupiecka"): on a main street the
-- merchants' goods stand there instead (WARES).

local Blueprint = require("./Blueprint")
local Furniture = require("./Furniture")
local KitPick = require("../KitPick")
local KitSeat = require("../KitSeat")
local LotPads = require("../LotPads")
local Parts = require("./Parts")
local Rng = require("../Rng")
local Structures = require("./Structures")
local Town = require("../../Data/Town")
local TownGeom = require("../TownGeom")
local TownSigns = require("../TownSigns")
local TownTerrain = require("../TownTerrain")

type Build = Structures.Build
type Ground = (x: number, z: number) -> number
-- `x` the set's middle and `wall` the wall's face in the house model's studs off its footprint's middle, seen from the
-- street: x to the right, the wall in front of the middle; `kinds` what fits there
type Spot = { x: number, wall: number, kinds: { string } }

local Doors = {}

Doors.CHANCE = 0.85 -- of a free spot getting a set
Doors.BACK = 1.1 -- the wall's plane behind a set's pivot (the art's)
Doors.R = 2.6
Doors.GOODS = { kupiecka = 1, mlynskaWsch = 1, turniejowa = 1 } :: { [string]: number } -- the share with goods; OTHER
Doors.OTHER = 0.5 -- on the other main streets
Doors.MAIN = 8 -- the farthest a set with goods stands from its main street's edge
Doors.LEVEL = 0.6 -- the most the ground varies under a set

local LOW = { "bench", "crates", "pots" } -- under a window
local WARES = { "cloth", "veg", "pottery", "spices" } -- on the main streets
local ALL = { "bench", "crates", "pots", "barrel", "wood" }
Doors.SPOTS = table.freeze({
	city_cottage_03 = { { x = 0.42, wall = 5.66, kinds = ALL } },
	city_patrician_lt_01 = {
		{ x = -5.4, wall = 10.3, kinds = LOW },
		{ x = 5.4, wall = 10.3, kinds = LOW },
	},
	city_townhouse_3f_lt_01 = { { x = 2.5, wall = 7.85, kinds = LOW } },
	city_townhouse_2f_lt_01 = { { x = -2.5, wall = 8.45, kinds = LOW } },
	city_townhouse_narrow_lt_01 = { { x = 1.95, wall = 7.44, kinds = LOW } },
}) :: { [string]: { Spot } }

-- the solid boxes, in the art's frame as its WPISY.md lists them (TownGen/Furniture SCENES)
local BOXES: { [string]: { { number } } } = {
	bench = { { 0, 0.4, 0.78, 4.3, 1.4, 1.56 } },
	wood = { { 0, 0.15, 0.8, 4.3, 1.8, 1.6 } },
	pots = { { -0.55, 0.3, 0.75, 2.9, 1.4, 1.5 } },
	barrel = { { 0, 0.15, 1.1, 3.4, 1.8, 2.2 } },
	crates = { { -1.15, 0.05, 0.75, 2.05, 2.1, 1.5 } },
	cloth = { { 0, 0.2, 0.85, 4.4, 1.7, 1.7 } },
	veg = { { 0, 0.1, 0.75, 4.4, 1.7, 1.5 } },
	pottery = { { 0, 0.15, 0.8, 4.4, 1.8, 1.6 } },
	spices = { { 0, 0.1, 0.6, 4.4, 1.8, 1.2 } },
}

-- "bench" -> "prop:doorBench", "cloth" -> "prop:waresCloth"
function Doors.key(kind: string): string
	return (if table.find(WARES, kind) then "prop:wares" else "prop:door")
		.. string.upper(string.sub(kind, 1, 1))
		.. string.sub(kind, 2)
end

export type Set = { lot: string, kind: string, x: number, z: number, rot: number }

function Doors.place(city: any, ground: Ground): { Set }
	local points: { { number } } = {} -- { x, z, distance to keep }
	for _, spot in Town.allNpcSpots() do
		table.insert(points, { spot.x, spot.z, 4.5 })
	end
	for _, sign in TownSigns.list() do
		table.insert(points, { sign.x, sign.z, 3.5 })
	end
	for _, lamp in city.lamps do
		table.insert(points, { lamp.x, lamp.z, 3.4 })
	end
	for _, w in city.wells do
		table.insert(points, { w[1], w[2], 6 })
	end
	for _, p in city.furniture do
		table.insert(points, { p.x, p.z, Furniture.KINDS[p.kind].r + 3 })
	end
	local out: { Set } = {}
	local last = ""
	local sold = 0
	for _, lot in city.lots do
		local W, D = LotPads.footprint(lot)
		local choice = KitPick.pick(LotPads.kitKey(lot), "city", lot.x, lot.z, D, W)
		local spots = choice and Doors.SPOTS[choice.variant.model]
		if not choice or not spots then
			continue
		end
		local foot = choice.variant.foot :: { number }
		local scale, stretch = KitSeat.houseFit(foot, W, D, false, choice.variant.stretch)
		local r = math.rad(lot.rot)
		local c, s = math.cos(r), math.sin(r)
		local function at(lx: number, lz: number): (number, number)
			return lot.x + lx * c + lz * s, lot.z - lx * s + lz * c
		end
		local rng = Rng.new(Rng.seedOf(`door:{lot.id}`))
		for _, spot in spots do
			local kinds, goods = spot.kinds, false
			-- the front is flush with the slot's (KitSeat.houseFit), local -Z to the street, its right (seen from there) -X
			local lx = -spot.x * scale * stretch
			local lz = -D / 2 - (spot.wall - foot[2] / 2) * scale - Doors.BACK
			local x, z = at(lx, lz)
			for _, street in city.streets do
				if street.kind == "main" and TownGeom.lineDist(street.pts, x, z) <= street.w / 2 + Doors.MAIN then
					goods = goods or Rng.chance(rng, Doors.GOODS[street.id] or Doors.OTHER)
				end
			end
			-- the goods in turn, so no two neighbours sell the same
			kinds = if goods then WARES else kinds
			local kind = if goods then WARES[sold % #WARES + 1] else kinds[Rng.int(rng, 1, #kinds)]
			if kind == last then
				kind = kinds[table.find(kinds, kind) :: number % #kinds + 1]
			end
			local go = Rng.chance(rng, if goods then 1 else Doors.CHANCE)
			local free = go
			for _, p in points do
				free = free and (x - p[1]) ^ 2 + (z - p[2]) ^ 2 >= p[3] ^ 2
			end
			local low, high = math.huge, -math.huge
			for _, dx in { -2.2, 0, 2.2 } do
				local px, pz = at(lx + dx, lz - 1)
				for _, street in city.streets do
					free = free and TownGeom.lineDist(street.pts, px, pz) >= street.w / 2 - 0.6
				end
				free = free and not TownTerrain.rampAt(px, pz)
				for _, other in city.lots do
					if other ~= lot and (other.x - px) ^ 2 + (other.z - pz) ^ 2 < 900 then
						free = free
							and not TownGeom.inPoly(
								TownGeom.rect(other.x, other.z, other.w, other.d, other.rot),
								px,
								pz
							)
					end
				end
				for _, dz in { -1, 1 } do
					local gx, gz = at(lx + dx, lz + dz)
					local h = ground(gx, gz)
					low, high = math.min(low, h), math.max(high, h)
				end
			end
			if free and high - low <= Doors.LEVEL then
				last = kind
				sold += if goods then 1 else 0
				table.insert(out, { lot = lot.id, kind = kind, x = x, z = z, rot = lot.rot })
				table.insert(points, { x, z, 5 })
			end
		end
	end
	return out
end

function Doors.all(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	for i, set in Doors.place(city, ground) do
		local bp = Blueprint.new(16000 + i)
		bp:beginProp(Doors.key(set.kind), 0, 0, 0, 1, "detail")
		for _, b in BOXES[set.kind] do
			bp:box(b[4], b[6], b[5], -b[1], b[3], b[2], Parts.o({ c = "#56402F", m = "Wood" }, "shell", { q = true }))
		end
		bp:endKit()
		table.insert(out, {
			name = `Door_{i}`,
			bp = bp,
			at = { x = set.x, y = KitSeat.seat(ground, set.x, set.z, 2), z = set.z, rot = set.rot },
			tag = "door",
		})
	end
	return out
end

return Doors
