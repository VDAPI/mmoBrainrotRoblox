--!strict
-- The Fish Atlas (owner 2026-12-16, round lowienie-R02; Data/FishAtlas): species are the fish of Data/Fish (17, of
-- them 4 legendary), a catch rolls kilograms and stars, the character's `fishAtlas` keeps per species the count `n`
-- and the record `kg`. A spot is complete when every species it holds has been caught anywhere. Pure: the server
-- (FishingService) writes it, the UI (catch card, AchievementsWindow/AtlasTab) reads it.

local Data = require("../Data/FishAtlas")
local Fish = require("../Data/Fish")
local GatherNodes = require("../Data/GatherNodes")
local Rng = require("./Rng")

export type Entry = { n: number, kg: number? }
export type Atlas = { [string]: Entry }
export type Record = { new: boolean, record: boolean, previous: number? }
export type SpotView = {
	id: string,
	water: Fish.Water,
	level: number,
	species: { string }, -- every fish of the spot (everyone's, the deep ones, the legend last)
	deep: { [string]: boolean }, -- fish only a rod that reaches the water catches
	legend: string,
	caught: number,
	done: boolean,
	title: string?,
	finds: { string }, -- plain finds (no chests)
}

local FishAtlas = {}

local function spotList(spot: Fish.Spot): ({ string }, { [string]: boolean })
	local out, deep, seen = {}, {}, {}
	local function add(id: string, isDeep: boolean)
		if not seen[id] then
			seen[id] = true
			table.insert(out, id)
			if isDeep then
				deep[id] = true
			end
		end
	end
	for _, fish in spot.fish do
		add(fish.id, false)
	end
	local deepList: { Fish.FishEntry } = spot.deep or {}
	for _, fish in deepList do
		add(fish.id, true)
	end
	add(spot.legendary.id, true)
	return out, deep
end

-- Every species once, in the atlas's spot order.
function FishAtlas.species(): { string }
	local out, seen = {}, {}
	for _, spotId in Data.SPOTS do
		local spot = Fish.get(spotId)
		if spot then
			for _, id in (spotList(spot)) do
				if not seen[id] then
					seen[id] = true
					table.insert(out, id)
				end
			end
		end
	end
	return out
end

-- The legendary species (rarity 5 legends of the spots).
function FishAtlas.legends(): { string }
	local out, seen = {}, {}
	for _, spotId in Data.SPOTS do
		local spot = Fish.get(spotId)
		if spot and not seen[spot.legendary.id] then
			seen[spot.legendary.id] = true
			table.insert(out, spot.legendary.id)
		end
	end
	return out
end

function FishAtlas.has(atlas: Atlas?, id: string): boolean
	local entry = atlas and atlas[id]
	return entry ~= nil and (entry.n or 0) > 0
end

-- Kilograms of a fresh catch (nil for a fish without a size).
function FishAtlas.rollKg(rng: Rng.Rng, id: string): number?
	local size = Data.SIZES[id]
	if not size then
		return nil
	end
	local kg = size.min + (size.max - size.min) * rng:next() ^ Data.SIZE_SKEW
	return math.floor(kg * 10 + 0.5) / 10
end

-- 1..3 stars by the place of `kg` in the species' range (0 without a size).
function FishAtlas.stars(id: string, kg: number?): number
	local size = Data.SIZES[id]
	if not size or not kg then
		return 0
	end
	local place = if size.max > size.min then (kg - size.min) / (size.max - size.min) else 1
	return if place >= Data.STAR3 then 3 elseif place >= Data.STAR2 then 2 else 1
end

-- The atlas after a catch (a new table; the input is not changed) and whether it was a new species or a record.
function FishAtlas.record(atlas: Atlas?, id: string, kg: number?): (Atlas, Record)
	local out: Atlas = if atlas then table.clone(atlas) else {}
	local old = out[id]
	local previous = old and old.kg
	local isNew = old == nil or (old.n or 0) <= 0
	local isRecord = not isNew and kg ~= nil and (previous == nil or kg > previous)
	local best = if kg and (previous == nil or kg > previous) then kg else previous
	out[id] = { n = (if old then old.n or 0 else 0) + 1, kg = best }
	return out, { new = isNew, record = isRecord, previous = if isRecord then previous else nil }
end

-- One spot of the atlas for the window.
function FishAtlas.spot(atlas: Atlas?, spotId: string): SpotView?
	local spot = Fish.get(spotId)
	if not spot then
		return nil
	end
	local species, deep = spotList(spot)
	local caught = 0
	for _, id in species do
		if FishAtlas.has(atlas, id) then
			caught += 1
		end
	end
	local finds = {}
	for _, find in spot.finds do
		if not find.chest then
			table.insert(finds, find.id)
		end
	end
	local node = GatherNodes.get(`fishing_{spotId}`)
	return {
		id = spotId,
		water = spot.water,
		level = if node then node.level else 1,
		species = species,
		deep = deep,
		legend = spot.legendary.id,
		caught = caught,
		done = caught >= #species,
		title = Data.TITLES[spotId],
		finds = finds,
	}
end

-- Every spot in the atlas's order.
function FishAtlas.spots(atlas: Atlas?): { SpotView }
	local out = {}
	for _, id in Data.SPOTS do
		local view = FishAtlas.spot(atlas, id)
		if view then
			table.insert(out, view)
		end
	end
	return out
end

function FishAtlas.spotDone(atlas: Atlas?, spotId: string): boolean
	local view = FishAtlas.spot(atlas, spotId)
	return view ~= nil and view.done
end

-- Counts for the atlas's head: species caught / all, legends caught / all, titles unlocked / all.
function FishAtlas.totals(atlas: Atlas?): {
	caught: number,
	total: number,
	legends: number,
	legendsTotal: number,
	titles: number,
	titlesTotal: number,
}
	local all, legends = FishAtlas.species(), FishAtlas.legends()
	local caught, legendCaught, titles = 0, 0, 0
	for _, id in all do
		if FishAtlas.has(atlas, id) then
			caught += 1
		end
	end
	for _, id in legends do
		if FishAtlas.has(atlas, id) then
			legendCaught += 1
		end
	end
	for _, id in Data.SPOTS do
		if FishAtlas.spotDone(atlas, id) then
			titles += 1
		end
	end
	return {
		caught = caught,
		total = #all,
		legends = legendCaught,
		legendsTotal = #legends,
		titles = titles,
		titlesTotal = #Data.SPOTS,
	}
end

-- The spots a species lives in (atlas order).
function FishAtlas.homes(id: string): { string }
	local out = {}
	for _, spotId in Data.SPOTS do
		local spot = Fish.get(spotId)
		if spot then
			local list = spotList(spot)
			if table.find(list, id) then
				table.insert(out, spotId)
			end
		end
	end
	return out
end

return FishAtlas
