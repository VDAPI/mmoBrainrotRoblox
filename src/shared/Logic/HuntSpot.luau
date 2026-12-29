--!strict
-- Where the way of a hunting step leads (owner 2026-12-29: "the first quest led me to rabbits where there are none"; it
-- was the middle of the hunting ground). Close enough to see monsters: a living one of the wanted kind (`pick`, over
-- UI/QuestAim's list); from afar: the seat of that kind on its ground (`seat`: a post of Data/Spawns, else the plaza
-- of the kind's camp model). Pure (Lune).

local Spawns = require("../Data/Spawns")
local WorldModels = require("./WorldModels")

export type Candidate = { id: string, distance: number }

local HuntSpot = {}

HuntSpot.STICK = 45 -- studs another monster must be nearer by before the way turns to it
HuntSpot.REST = 60 -- studs from a living target at which the diamond rests inside the hunting zone

-- The candidate to lead to: the one led to already (`current`) until another is nearer by STICK, else the nearest.
function HuntSpot.pick(candidates: { Candidate }, current: string?): string?
	local best: Candidate?, held: Candidate? = nil, nil
	for _, c in candidates do
		if not best or c.distance < (best :: Candidate).distance then
			best = c
		end
		if c.id == current then
			held = c
		end
	end
	if held and best and held.distance <= best.distance + HuntSpot.STICK then
		return held.id
	end
	return if best then best.id else nil
end

-- The map-relative place where `kind` is at home on the ground `areaId` (nil: it only roams there).
function HuntSpot.seat(mapId: string, areaId: string, kind: string): (number?, number?)
	local spawners: { Spawns.Spawner } = Spawns.byMap[mapId] or {}
	for _, spawner in spawners do
		if spawner.areaId == areaId and spawner.post and spawner.kind == kind and spawner.partner == nil then
			return spawner.position.x, spawner.position.z
		end
	end
	for _, camp in WorldModels.camps(areaId) do
		if camp.kind == kind and camp.plazas[1] then
			return camp.plazas[1][1], camp.plazas[1][2]
		end
	end
	return nil, nil
end

return table.freeze(HuntSpot)
