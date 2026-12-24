--!strict
-- miasto R33 (2026-12-25, art/zespol/miasto/szyldy-ulic v1; the critic: "the streets have no shops"): a wrought bracket
-- with a carved board on the front of some townhouses, over the walkers' heads, on a timber post of the facade between
-- its windows (SPOTS, read off the models). By rule from the lots alone, APART studs between two, the same trade as far
-- away as it goes; antlers for the hunters' streets first. A kit slot "prop:shop<Kind>" on the client's near level
-- (Data/Kit.NEAR), nothing solid: a board hangs 7 studs up. Pure.

local Blueprint = require("./Blueprint")
local KitPick = require("../KitPick")
local KitSeat = require("../KitSeat")
local LotPads = require("../LotPads")
local Structures = require("./Structures")
local TownGeom = require("../TownGeom")

type Build = Structures.Build
type Ground = (x: number, z: number) -> number
-- the bracket's plate in the house model's studs, seen from the street: `x` to the right of the footprint's middle, `wall`
-- the post's face in front of it, `y` over the model's zero
type Spot = { x: number, wall: number, y: number }

local HouseSigns = {}

HouseSigns.APART = 24 -- between two signs
HouseSigns.STREET = 9 -- the farthest a front stands from its street's edge
HouseSigns.LAMP = 4.5 -- a street lamp's head keeps this far
HouseSigns.UNDER = 0.8 -- how far the house models reach under their zero (their stone foot)
HouseSigns.UNDER_PATRICIAN = 1.5

HouseSigns.SPOTS = table.freeze({
	city_townhouse_3f_lt_01 = { x = -5.35, wall = 7.6, y = 9.7 },
	city_townhouse_2f_lt_01 = { x = 5.4, wall = 8.3, y = 9.6 },
	city_townhouse_narrow_lt_01 = { x = 3.55, wall = 8.2, y = 9.7 },
	city_patrician_lt_01 = { x = -8.1, wall = 10.8, y = 9.9 },
}) :: { [string]: Spot }

-- the kinds and how far each hangs under its plate's middle (the art's WPISY.md)
HouseSigns.KINDS = table.freeze({ "Beer", "Anvil", "Herbs", "Antlers", "Bread" })
HouseSigns.DROP = table.freeze({ Beer = 2.28, Anvil = 2.42, Herbs = 2.415, Antlers = 2.44, Bread = 2.42 }) :: {
	[string]: number,
}
local HUNTERS = { lowiecka = true } :: { [string]: boolean }

-- "Beer" -> "prop:shopBeer"
function HouseSigns.key(kind: string): string
	return `prop:shop{kind}`
end

export type Sign = { lot: string, kind: string, x: number, y: number, z: number, rot: number }

function HouseSigns.place(city: any, ground: Ground): { Sign }
	local out: { Sign } = {}
	for _, lot in city.lots do
		local W, D = LotPads.footprint(lot)
		local choice = KitPick.pick(LotPads.kitKey(lot), "city", lot.x, lot.z, D, W)
		local model = choice and choice.variant.model
		local spot = model and HouseSigns.SPOTS[model]
		if not choice or not model or not spot then
			continue
		end
		local foot = choice.variant.foot :: { number }
		local scale, stretch = KitSeat.houseFit(foot, W, D, false, choice.variant.stretch)
		local r = math.rad(lot.rot)
		local c, s = math.cos(r), math.sin(r)
		local function at(lx: number, lz: number): (number, number)
			return lot.x + lx * c + lz * s, lot.z - lx * s + lz * c
		end
		-- as Doors: the front is flush with the slot's, local -Z to the street, its right (seen from there) -X
		local x, z = at(-spot.x * scale * stretch, -D / 2 - (spot.wall - foot[2] / 2) * scale)
		local street, off = nil :: any, math.huge
		for _, st in city.streets do
			local d = TownGeom.lineDist(st.pts, x, z) - st.w / 2
			if st.kind ~= "alley" and d < off then
				street, off = st, d
			end
		end
		local free = off <= HouseSigns.STREET
		for _, lamp in city.lamps do
			free = free and (lamp.x - x) ^ 2 + (lamp.z - z) ^ 2 >= HouseSigns.LAMP ^ 2
		end
		for _, sign in out do
			free = free and (sign.x - x) ^ 2 + (sign.z - z) ^ 2 >= HouseSigns.APART ^ 2
		end
		if not free then
			continue
		end
		-- the trade whose nearest sign is the farthest
		local kind, best = HouseSigns.KINDS[1], -1
		for _, k in HouseSigns.KINDS do
			local near = 1000
			for _, sign in out do
				if sign.kind == k then
					near = math.min(near, math.sqrt((sign.x - x) ^ 2 + (sign.z - z) ^ 2))
				end
			end
			if k == "Antlers" then
				near *= if HUNTERS[street.id] then 2 else 0.6
			end
			if near > best then
				kind, best = k, near
			end
		end
		-- the house stands LotPads.SEAT under its level pad (Houses.build)
		local under = if model == "city_patrician_lt_01" then HouseSigns.UNDER_PATRICIAN else HouseSigns.UNDER
		local base = ground(lot.x, lot.z) - LotPads.SEAT
		local y = base + (spot.y + under) * scale
		table.insert(out, { lot = lot.id, kind = kind, x = x, y = y, z = z, rot = lot.rot })
	end
	return out
end

function HouseSigns.all(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	for i, sign in HouseSigns.place(city, ground) do
		local bp = Blueprint.new(17000 + i)
		bp:beginProp(HouseSigns.key(sign.kind), 0, 0, 0, 1, "detail")
		bp:endKit()
		table.insert(out, {
			name = `ShopSign_{i}`,
			bp = bp,
			at = { x = sign.x, y = sign.y - HouseSigns.DROP[sign.kind], z = sign.z, rot = sign.rot },
			tag = "door",
		})
	end
	return out
end

return HouseSigns
