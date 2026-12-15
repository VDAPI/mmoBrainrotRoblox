--!strict
-- R01 znaczniki (owner 2026-12-15, docs/zespol/questy/R01/znaczniki.md P6): the hunting zone of the LED quest
-- ("Prowadź", Logic/QuestFocus). When the first open objective of the led quest is a kill or collect objective in a
-- monster area (its own `area`, a hunting contract's area, or for a kill without an area the area with that monster
-- at the character's level, AreaAdvice.forKind like UI/QuestText.target), the zone is that whole area: the minimap and
-- the world map outline it, the world diamond rests inside it and "In the zone: Wolf 3/8" shows on entering. Caves,
-- Elites in caves, bosses and every other objective type have no zone (their target stays a point). Pure (Lune).

local AreaAdvice = require("./AreaAdvice")
local Areas = require("../Data/Areas")
local Contracts = require("./Contracts")
local Monsters = require("../Data/Monsters")
local QuestFocus = require("./QuestFocus")
local QuestLogic = require("./QuestLogic")
local Quests = require("../Data/Quests")
local SideQuests = require("./SideQuests")

export type Zone = {
	map: string,
	area: string, -- Data/Areas id
	rect: { number }, -- { x1, z1, x2, z2 } map-relative
	nameKey: string, -- what is hunted there: the monster's name, else the area's
	have: number,
	need: number,
	key: string, -- the led quest's key (QuestFocus) and the objective: a new zone when either changes
}

local QuestZone = {}

local function zoneOf(objectives: { any }, progress: { number }, level: number, key: string, fallback: string?): Zone?
	for i, objective in objectives do
		local have = tonumber(progress[i]) or 0
		if have < objective.n then
			if objective.type ~= "kill" and objective.type ~= "collect" then
				return nil
			end
			if objective.variant == "elite" or objective.variant == "elite2" then
				return nil -- an Elite waits in its cave (a point)
			end
			local area, mapId = Areas.areaById(objective.area or fallback or "")
			if not area and objective.area == nil and objective.monster then
				area, mapId = AreaAdvice.forKind(objective.monster, level)
			end
			if not area or not mapId then
				return nil
			end
			local monster = if objective.monster then Monsters.get(objective.monster) else nil
			return {
				map = mapId,
				area = area.id,
				rect = area.rect,
				nameKey = if monster then monster.nameKeys.normal else area.nameKey,
				have = have,
				need = objective.n,
				key = `{key}#{i}`,
			}
		end
	end
	return nil
end

-- The zone of the quest `leadKey` (a QuestFocus key: "main", "side:<id>", "contract", "contract:<id>") for the
-- character's `quests` and `level`, nil when its current objective is not a hunt in an area.
function QuestZone.of(quests: any, leadKey: string?, level: number): Zone?
	if type(quests) ~= "table" then
		return nil
	end
	local key = leadKey or QuestFocus.MAIN
	local ref = QuestFocus.parse(key)
	if not ref or ref.kind == "main" then
		local main = quests.main
		local quest = if type(main) == "table" then Quests.Main.get(main.id) else nil
		if not quest or type(main) ~= "table" then
			return nil
		end
		return zoneOf(quest.objectives, main.progress or {}, level, QuestFocus.MAIN)
	elseif ref.kind == "side" then
		local quest = Quests.npcQuest(ref.id or "")
		local entry = SideQuests.activeOf(quests)[ref.id or ""]
		if not quest or type(entry) ~= "table" then
			return nil
		end
		local progress: { number } = if type(entry.progress) == "table" then entry.progress else {}
		return zoneOf(quest.objectives, progress, level, key)
	end
	-- a hunting contract: the named one, else the first unfinished active one
	for _, taken in Contracts.activeList(Contracts.stateOf(quests)) do
		if
			(ref.id == nil and not Contracts.isTakenComplete(taken))
			or (ref.id ~= nil and taken.contract.id == ref.id)
		then
			return zoneOf(taken.contract.objectives, taken.entry.progress, level, key, taken.contract.area)
		end
	end
	return nil
end

-- Whether the map-relative point (x, z) of `map` lies in the zone.
function QuestZone.inside(zone: Zone?, map: string?, x: number?, z: number?): boolean
	if not zone or map ~= zone.map or not x or not z then
		return false
	end
	local r = zone.rect
	return x >= math.min(r[1], r[3]) and x <= math.max(r[1], r[3]) and z >= math.min(r[2], r[4]) and z <= math.max(
		r[2],
		r[4]
	)
end

return QuestZone
