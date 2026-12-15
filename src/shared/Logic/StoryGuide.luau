--!strict
-- The story guide of the first hour (owner 2026-12-10, "Dopracuj pierwszą godzinę gry"; pure). The hands-on tutorial
-- (Logic/Tutorial) drives the golden world guide only for its six steps, about five minutes; after it a new player had
-- nothing but the tracker's small glyph. Up to Config.Onboarding.guideMaxLevel the golden guide
-- (Controllers/GuidePointerController, source "story") keeps pointing at what to do next:
--   1. the tracked quest's target (QuestTrack.Target: the story, a tracked side quest or contract, through portals),
--   2. no story quest taken and the next one is open: its giver,
--   3. the story waits for a level (Quests.Main.LEVEL_SLACK) or has nothing to point at: the nearest NPC on this map
--      with a quest to hand in, else with a gold "!" (Logic/NpcMarks; none here: the town's), so the time between
--      story quests goes to the side quests instead of standing in the square.
-- Nothing above the level cap, nothing while the tutorial drives the guide (the controller's priority).
-- R01 znaczniki (owner 2026-12-15): above the cap only with the setting "full guidance" (`full`, account setting
-- `questGuideFull`); by default the led quest keeps only its diamond (GuidePointerController) after the cap.

local Config = require("../Config")
local NpcMarks = require("./NpcMarks")
local Npcs = require("../Data/Npcs")
local QuestLogic = require("./QuestLogic")
local Quests = require("../Data/Quests")

export type Target = { map: string, x: number?, z: number?, npc: string? }
export type Why = "track" | "giver" | "turnIn" | "side"
export type Pick = { target: Target, why: Why }

local StoryGuide = {}

-- Studs from a place target (no NPC) within which the player counts as there (a hunting ground is ~300 studs wide).
StoryGuide.NEAR = 120

-- Whether the story guide runs for a character of `level`.
function StoryGuide.active(level: number): boolean
	return level <= Config.Onboarding.guideMaxLevel
end

-- The next story quest's level once the story waits for one (nil: a quest is taken, the next is open or none is
-- left). The tracker says "story from level N".
function StoryGuide.waitLevel(quests: any, level: number): number?
	if type(quests) ~= "table" or quests.main ~= nil then
		return nil
	end
	local nextQuest, ready = QuestLogic.nextMain(tonumber(quests.mainDone) or 0, level)
	if not nextQuest or ready then
		return nil
	end
	return nextQuest.level - Quests.Main.LEVEL_SLACK
end

local function npcTarget(id: string): Target?
	local def = Npcs.get(id)
	return if def then { map = def.map, x = def.position.x, z = def.position.z, npc = def.id } else nil
end

-- The nearest NPC on `map` whose mark is `want` (nil: none). `x`, `z`: the player's map position.
local function nearest(
	marks: { [string]: NpcMarks.Mark },
	want: NpcMarks.Mark,
	map: string,
	x: number,
	z: number
): string?
	local best, bestD = nil, math.huge
	for id, mark in marks do
		if mark == want then
			local def = Npcs.get(id)
			if def and def.map == map then
				local d = (def.position.x - x) ^ 2 + (def.position.z - z) ^ 2
				if d < bestD or (d == bestD and best ~= nil and id < best) then
					best, bestD = id, d
				end
			end
		end
	end
	return best
end

-- What the guide points at (nil: nothing). `tracked`: QuestTrack.Target; `here`: the player's map and position.
function StoryGuide.pick(
	quests: any,
	level: number,
	class: string?,
	tracked: Target?,
	here: { map: string, x: number, z: number }?,
	full: boolean?
): Pick?
	if not (full == true or StoryGuide.active(level)) or type(quests) ~= "table" then
		return nil
	end
	if tracked then
		-- a place (a hunting ground's middle, a spot) the player already stands in: nothing to lead to while they fight
		if
			here
			and tracked.npc == nil
			and tracked.x ~= nil
			and tracked.z ~= nil
			and tracked.map == here.map
			and (tracked.x - here.x) ^ 2 + (tracked.z - here.z) ^ 2 <= StoryGuide.NEAR ^ 2
		then
			return nil
		end
		return { target = tracked, why = "track" }
	end
	if quests.main == nil then
		local nextQuest, ready = QuestLogic.nextMain(tonumber(quests.mainDone) or 0, level)
		if nextQuest and ready then
			local target = npcTarget(nextQuest.giver)
			if target then
				return { target = target, why = "giver" }
			end
		end
	end
	if not here then
		return nil
	end
	local marks = NpcMarks.all(quests, level, class)
	local turnIn = nearest(marks, "turnIn", here.map, here.x, here.z)
	if turnIn then
		local target = npcTarget(turnIn)
		return if target then { target = target, why = "turnIn" } else nil
	end
	-- side offers only while the story has nothing (a taken story quest with no world target: potion, upgrade, stats)
	if quests.main ~= nil then
		return nil
	end
	-- none here (the Meadows' farmer arc starts at the city granary): the town's, then any map's (through portals)
	local offer = nearest(marks, "available", here.map, here.x, here.z)
		or nearest(marks, "available", Config.StartingMap, 0, 0)
	if offer then
		local target = npcTarget(offer)
		return if target then { target = target, why = "side" } else nil
	end
	return nil
end

return StoryGuide
