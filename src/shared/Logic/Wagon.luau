--!strict
-- Open world S2: the rules of the outposts' wagons (Data/Outposts), shared by the server (WagonService) and the client's
-- wagon list (UI/Screens/WagonWindow; the map thread's travel window later). Pure: no Roblox API.
--   Wagon.get(id) / Wagon.atNpc(npcId)          the outpost (by its id / by its wagoner)
--   Wagon.unlocked(outpost, quests)             open for the character: no quest, or its wagon quest handed in
--   Wagon.worldPoint(outpost)                   the wagoner's place in world studs
--   Wagon.distance(a, b) / Wagon.price(a, b)    flat world distance between two outposts and its fare
--   Wagon.nearestOn(mapId, quests, x, z)        the open outpost of a map nearest a map-relative point, or nil
--   Wagon.priceFor(distance)                    the fare of a distance (Data/Outposts.PRICE, 10-60 gold)
--   Wagon.check(from, to, quests, gold)         (ok, errorKey?, price): may the character ride from `from` to `to`
--   Wagon.offers(from, quests, gold)            every other outpost with its fare and whether it can be taken now

local Maps = require("../Data/Maps")
local Outposts = require("../Data/Outposts")
local SideQuests = require("./SideQuests")
local WorldRegions = require("./WorldRegions")

export type Offer = {
	id: string,
	map: string,
	nameKey: string,
	price: number,
	open: boolean, -- the destination is unlocked for the character
	ok: boolean, -- the ride can be taken now
	err: string?, -- why not (a locale key)
}

local Wagon = {}

function Wagon.get(id: string): Outposts.Outpost?
	return Outposts.byId[id]
end

function Wagon.atNpc(npcId: string): Outposts.Outpost?
	return Outposts.byNpc[npcId]
end

-- Open for the character with these quests (character.quests): the city stable always, the others once their wagon
-- quest is handed in (character.quests.side.done). Reaching the outpost alone opens nothing.
function Wagon.unlocked(outpost: Outposts.Outpost, quests: any): boolean
	local quest = outpost.quest
	return quest == nil or SideQuests.isDone(quests, quest)
end

function Wagon.worldPoint(outpost: Outposts.Outpost): { x: number, z: number }?
	local origin = Maps.origin(outpost.map)
	if not origin then
		return nil
	end
	return { x = origin.x + outpost.spot.x, z = origin.z + outpost.spot.z }
end

function Wagon.distance(fromId: string, toId: string): number?
	local a, b = Outposts.byId[fromId], Outposts.byId[toId]
	local pa = a and Wagon.worldPoint(a)
	local pb = b and Wagon.worldPoint(b)
	if not pa or not pb then
		return nil
	end
	local dx, dz = pa.x - pb.x, pa.z - pb.z
	return math.sqrt(dx * dx + dz * dz)
end

-- The outpost open for the character on `mapId` whose wagoner is nearest the map-relative point (x, z), or nil: a map may
-- have several (the Meadows: the merchant post, the Fisher's Haven and the Mill Village). Only the outposts on the
-- point's own ground (Logic/WorldRegions.groundOf): Mill Vale's wagon is no walk from the Meadows' square, the city lies
-- between them.
function Wagon.nearestOn(mapId: string, quests: any, x: number, z: number): Outposts.Outpost?
	local best: Outposts.Outpost?, bestD = nil, math.huge
	local ground = WorldRegions.groundOf(mapId, x, z)
	for _, outpost in Outposts.list do
		if
			outpost.map == mapId
			and Wagon.unlocked(outpost, quests)
			and WorldRegions.groundOf(mapId, outpost.spot.x, outpost.spot.z) == ground
		then
			local d = (outpost.spot.x - x) ^ 2 + (outpost.spot.z - z) ^ 2
			if d < bestD then
				best, bestD = outpost, d
			end
		end
	end
	return best
end

function Wagon.priceFor(distance: number): number
	local p = Outposts.PRICE
	local t = math.clamp((distance - p.near) / (p.far - p.near), 0, 1)
	return math.floor(p.min + (p.max - p.min) * t + 0.5)
end

function Wagon.price(fromId: string, toId: string): number?
	local d = Wagon.distance(fromId, toId)
	return if d then Wagon.priceFor(d) else nil
end

-- May a character with `quests` and `gold` ride from the outpost `fromId` (where they stand) to `toId`? The fare too.
-- Errors: wagon.error.unknown (no such outpost), wagon.error.same, wagon.error.closedHere (this outpost's wagon is not
-- open for the character yet), wagon.error.locked (the destination is not), shop.error.gold.
function Wagon.check(fromId: string, toId: string, quests: any, gold: number): (boolean, string?, number)
	local from, to = Outposts.byId[fromId], Outposts.byId[toId]
	if not from or not to then
		return false, "wagon.error.unknown", 0
	end
	if fromId == toId then
		return false, "wagon.error.same", 0
	end
	local price = Wagon.price(fromId, toId) or Outposts.PRICE.max
	if not Wagon.unlocked(from, quests) then
		return false, "wagon.error.closedHere", price
	end
	if not Wagon.unlocked(to, quests) then
		return false, "wagon.error.locked", price
	end
	if gold < price then
		return false, "shop.error.gold", price
	end
	return true, nil, price
end

-- Every outpost but `fromId`, in Data/Outposts order, with the fare and whether the ride can be taken now.
function Wagon.offers(fromId: string, quests: any, gold: number): { Offer }
	local out: { Offer } = {}
	for _, outpost in Outposts.list do
		if outpost.id == fromId then
			continue
		end
		local ok, err, price = Wagon.check(fromId, outpost.id, quests, gold)
		table.insert(out, {
			id = outpost.id,
			map = outpost.map,
			nameKey = outpost.nameKey,
			price = price,
			open = Wagon.unlocked(outpost, quests),
			ok = ok,
			err = err,
		})
	end
	return out
end

return table.freeze(Wagon)
