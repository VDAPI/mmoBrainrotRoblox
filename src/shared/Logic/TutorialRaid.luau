--!strict
-- start-R02 (audit "pierwsza godzina" P1/P2, owner 2026-12-15): the goblin raid on the market, the first fight of a new
-- character within its first two minutes (Data/Tutorial.RAID). Pure: how many goblin thieves a character should have
-- now and where they stand. The server (TutorialService with server/TutorialRaid) spawns and removes them.
--   wanted   the arrival quest's kills still missing, or one straggler while the tutorial waits for its attack or
--            skill step (a player who killed all three with basic attacks still has a target for the skill in the
--            city); none outside the city
--   spots    free points of the city plan (TownPlaces.freeNear) round the raid's centre, spread on a ring

local Quests = require("../Data/Quests")
local TownPlaces = require("./TownPlaces")
local Tutorial = require("./Tutorial")
local TutorialData = require("../Data/Tutorial")

local TutorialRaid = {}

-- The story quest whose kill objective (on the raid's area, Data/Tutorial.RAID.area) the raid fills, and the map it
-- happens on.
TutorialRaid.QUEST = "arrival"
TutorialRaid.MAP = TutorialData.RAID.map

-- The index of the arrival quest's raid objective (a kill in the raid's area), nil when the data has none.
function TutorialRaid.objective(): number?
	local quest = Quests.Main.get(TutorialRaid.QUEST)
	if not quest then
		return nil
	end
	for i, objective in quest.objectives do
		if objective.type == "kill" and objective.area == TutorialData.RAID.area then
			return i
		end
	end
	return nil
end

-- How many raid goblins a character on `map` with the `quests` branch and tutorial `state` should have alive now.
function TutorialRaid.wanted(map: string?, quests: any, state: Tutorial.State?): number
	if map ~= TutorialRaid.MAP then
		return 0
	end
	local main = if type(quests) == "table" then quests.main else nil
	local index = TutorialRaid.objective()
	if type(main) == "table" and main.id == TutorialRaid.QUEST and index then
		local quest = Quests.Main.get(TutorialRaid.QUEST) :: any
		local need = quest.objectives[index].n
		local have = if type(main.progress) == "table" then tonumber(main.progress[index]) or 0 else 0
		if have < need then
			return math.min(TutorialData.RAID.count, need - have)
		end
	end
	local step = if state then Tutorial.current(state) else nil
	if step and (step.id == "attack" or step.id == "skill") and type(main) == "table" then
		return 1 -- the quest is taken (the raid's own step is past): a target for the step still waiting
	end
	return 0
end

local cache: { { number } }? = nil

-- Up to RAID.count free points round the raid's centre (map-relative studs), at least 4 studs apart; computed once.
function TutorialRaid.spots(): { { number } }
	if cache then
		return cache
	end
	local raid = TutorialData.RAID
	local out: { { number } } = {}
	local function far(x: number, z: number): boolean
		for _, p in out do
			if (p[1] - x) ^ 2 + (p[2] - z) ^ 2 < 16 then
				return false
			end
		end
		return true
	end
	for i = 0, raid.count - 1 do
		local a = i / raid.count * math.pi * 2 + 0.4
		local x, z = TownPlaces.freeNear(raid.x + math.cos(a) * raid.spread, raid.z + math.sin(a) * raid.spread, 24)
		if x and z and far(x, z) then
			table.insert(out, { x, z })
		end
	end
	-- a crowded ring: the nearest free points further out, still apart
	local tries = 0
	while #out < raid.count and tries < 16 do
		tries += 1
		local a = tries * 2.4
		local r = raid.spread + tries * 3
		local x, z = TownPlaces.freeNear(raid.x + math.cos(a) * r, raid.z + math.sin(a) * r, 24)
		if x and z and far(x, z) then
			table.insert(out, { x, z })
		end
	end
	cache = out
	return out
end

return TutorialRaid
