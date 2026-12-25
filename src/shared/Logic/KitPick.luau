--!strict
-- W02: which model of the asset kit (Data/Kit) stands in a kit slot of a Blueprint (Logic/TownGen/Blueprint
-- beginKit), at what scale and turned how far. Pure and deterministic: the choice depends only on the slot's key, the
-- map's biome and the slot's world position, so the server (shell) and every client (detail) pick the same model
-- without sending anything, and a map looks the same after every server start. Uses no shared random numbers.

local Kit = require("../Data/Kit")

local KitPick = {}

export type Choice = {
	variant: Kit.Variant,
	fit: "height" | "width",
	-- the model's height (or widest side) in studs: Data/Kit size x the slot's scale x the variant's extra scale
	size: number,
	yaw: number, -- degrees around the vertical axis
	sink: number, -- fraction of the model's height below the slot's foot
	colors: { [string]: string }?, -- the variant's `colors`, or the one of its `paints` for this place
}

-- the smallest a town tree shrinks to by a wall (of its variant's own least scale)
KitPick.SHRINK = 0.6

-- Stable hash of a key and a point in [0, 1). Points closer than a quarter stud share it.
function KitPick.hash(key: string, x: number, z: number, salt: number?): number
	-- MINSTD steps (products stay below 2^53, so Luau and Lune agree exactly)
	local M = 2147483647
	local h = 1
	local function mix(v: number)
		h = (h * 48271 + v % M) % M
		h = (h * 48271) % M
	end
	for i = 1, #key do
		mix(string.byte(key, i))
	end
	mix(math.floor(x * 4))
	mix(math.floor(z * 4))
	mix(salt or 0)
	return (h % 1000003) / 1000003
end

-- The paints run in slanted stripes over the ground, about a house wide, so neighbours along a street get different
-- ones, mostly across it too (slopes found by trying: 6 pairs alike of the 119 nearest, a hash left 17).
KitPick.PAINT_X, KitPick.PAINT_Z = 0.075, -0.085

-- The colours of `variant` standing at (x, z): its `paints` shared out by the place, the same on server and clients.
function KitPick.paint(variant: Kit.Variant, x: number, z: number): { [string]: string }?
	local paints = variant.paints
	if not paints or #paints == 0 then
		return variant.colors
	end
	return paints[1 + math.floor(x * KitPick.PAINT_X + z * KitPick.PAINT_Z) % #paints]
end

-- The variants of a slot key on a biome (its own list, else the key's default list), or nil: no model, the
-- generator's pieces stay.
function KitPick.variants(key: string, biome: string): { Kit.Variant }?
	local entry = Kit.slots[key]
	if not entry then
		return nil
	end
	local list = (entry :: any)[biome] or (entry :: any).default
	if not list or #list == 0 then
		return nil
	end
	return list
end

-- The model, size and turn of a slot `key` of generator scale `s` standing at world (x, z) on `biome`. 2026-12-18
-- (miasto R10): `front`, the slot's length (a house's front), leaves out the variants made for narrower fronts
-- (Data/Kit `maxFront`), unless none is left. 2026-12-23 (miasto R21): `room`, the studs from a slot inside the city's
-- walls to the nearest building, takes the entry's `town` list and leaves out the variants whose crown would reach
-- into the wall (`reach`, `minRoom`); the narrowest one shrinks to the room where none fits.
function KitPick.pick(
	key: string,
	biome: string,
	x: number,
	z: number,
	s: number,
	front: number?,
	room: number?
): Choice?
	local entry = Kit.slots[key]
	local list: { Kit.Variant }? = if room
			and entry
			and (entry :: any).town
		then (entry :: any).town :: { Kit.Variant }
		else KitPick.variants(key, biome)
	if not list or not entry then
		return nil
	end
	if room then
		local fits: { Kit.Variant } = {}
		local narrow = list[1]
		for _, v in list do
			if (v.minRoom or 0) <= room and (v.reach or 0) * v.scale[2] * s <= room then
				table.insert(fits, v)
			end
			if (v.reach or 0) * v.scale[2] < (narrow.reach or 0) * narrow.scale[2] then
				narrow = v
			end
		end
		list = if #fits > 0 then fits else { narrow }
	end
	if front then
		local fits: { Kit.Variant } = {}
		for _, v in list do
			if v.maxFront == nil or front <= v.maxFront then
				table.insert(fits, v)
			end
		end
		if #fits > 0 then
			list = fits
		end
	end
	local total = 0
	for _, v in list do
		total += v.weight
	end
	local roll = KitPick.hash(key, x, z, 1) * total
	local chosen = list[#list]
	for _, v in list do
		roll -= v.weight
		if roll < 0 then
			chosen = v
			break
		end
	end
	local t = KitPick.hash(key, x, z, 2)
	local extra = chosen.scale[1] + (chosen.scale[2] - chosen.scale[1]) * t
	if room and chosen.reach then
		extra = math.min(extra, math.max(room / (chosen.reach * s), chosen.scale[1] * KitPick.SHRINK))
	end
	local yaw = if chosen.yaw then KitPick.hash(key, x, z, 3) * 360 else chosen.turn or 0
	return {
		variant = chosen,
		fit = entry.fit,
		size = entry.size * s * extra,
		yaw = yaw,
		sink = chosen.sink or 0,
		colors = KitPick.paint(chosen, x, z),
	}
end

return KitPick
