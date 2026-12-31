--!strict
-- The story guide of the first hour (owner 2026-12-10, "Dopracuj pierwszą godzinę gry"; pure). The hands-on tutorial
-- (Logic/Tutorial) drives the golden world guide only for its six steps, about five minutes; after it a new player had
-- nothing but the tracker's small glyph. Up to Config.Onboarding.guideMaxLevel the golden guide
-- (Controllers/GuidePointerController, source "story") keeps pointing at what to do next:
--   1. the tracked quest's target (QuestTrack.Target: the story, a tracked side quest or contract, through portals),
--   2. no story quest taken and the next one is open: its giver,
--   3. the nearest NPC on this map with something to hand in (Logic/NpcMarks "turnIn"),
--   4. the story waits for a level (Quests.Main.LEVEL_SLACK) or is done: the side arcs, contracts last
--      (start-R02, audit "pierwsza godzina" P1: the gold "!" of the hunting contract stood over the nearest scout on
--      every level, so the arrow sent players to "kill 10 wolves" instead of the arcs' stories):
--        a. a side quest in progress (its target, `sideTarget` from the client, else its turn-in NPC when done),
--        b. the next quest of an arc the player started,
--        c. a new arc for the player's level (the first quest nearest the level, grey offers last),
--        d. only then the nearest gold "!" on this map, else in town (contracts, boards, boss quests).
-- start-R02 (P2): the cap is level 20, the end of chapter I (the cave at 16 and Grimrok's dungeon at 18 are where a
-- player gets lost; at 18-20 it leads on to the chapter II quest). Nothing above the cap, nothing while the tutorial
-- drives the guide (the controller's priority).
-- R01 znaczniki (owner 2026-12-15): above the cap only with the setting "full guidance" (`full`, account setting
-- `questGuideFull`); by default the led quest keeps only its diamond (GuidePointerController) after the cap.

local Config = require("../Config")
local Exp = require("./Exp")
local NpcMarks = require("./NpcMarks")
local NpcVisibility = require("./NpcVisibility")
local Npcs = require("../Data/Npcs")
local QuestLogic = require("./QuestLogic")
local Quests = require("../Data/Quests")
local SideQuests = require("./SideQuests")

export type Target = { map: string, x: number?, z: number?, npc: string?, via: { { x: number, z: number } }? }
-- "side": a side quest in progress, "arc": the next quest of a started arc, "arcNew": the first quest of a new arc,
-- "offer": the nearest other gold "!" (contracts last)
export type Why = "track" | "giver" | "turnIn" | "side" | "arc" | "arcNew" | "offer"
-- `quest`: the side quest the arrow leads to (the tracker names it), nil for the other kinds
export type Pick = { target: Target, why: Why, quest: string? }
-- Where an active side quest points (the client's QuestText.sideTarget: anchors, areas, escorts); nil: none.
export type SideTargetFn = (quest: Quests.SideQuest, entry: any) -> Target?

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

local function sideOrder(a: Quests.SideQuest, b: Quests.SideQuest): boolean
	if a.level ~= b.level then
		return a.level < b.level
	end
	return a.id < b.id
end

-- a. The first side quest in progress (lowest level) with a place to lead to.
local function inProgress(quests: any, sideTarget: SideTargetFn?): Pick?
	local list: { Quests.SideQuest } = {}
	local active = SideQuests.activeOf(quests)
	for id, entry in active do
		local quest = if type(entry) == "table" then Quests.npcQuest(id) else nil
		if quest then
			table.insert(list, quest)
		end
	end
	table.sort(list, sideOrder)
	for _, quest in list do
		local entry = active[quest.id]
		local target = if sideTarget then sideTarget(quest, entry) else nil
		if not target and SideQuests.isComplete(entry, quest) then
			target = npcTarget(quest.turnIn)
		end
		if target then
			return { target = target, why = "side", quest = quest.id }
		end
	end
	return nil
end

-- b. / c. The side quests the character may take now, at a visible giver: the next ones of started arcs (an arc with a
-- quest done or in progress) and the first ones of new arcs (boss quests are offers of step d).
local function arcOffers(quests: any, level: number): ({ Quests.SideQuest }, { Quests.SideQuest })
	local started: { [string]: boolean } = {}
	for _, quest in Quests.Side.list do
		if SideQuests.isDone(quests, quest.id) or SideQuests.isActive(quests, quest.id) then
			started[quest.arc] = true
		end
	end
	local hidden = NpcVisibility.hiddenIds(quests)
	local next, fresh = {}, {}
	for _, quest in Quests.Side.list do
		if not hidden[quest.giver] and SideQuests.canAccept(quests, level, quest) then
			table.insert(if started[quest.arc] then next else fresh, quest)
		end
	end
	return next, fresh
end

-- The best of `list` for a character of `level`: gold offers before grey ones, then the nearest level (`byGap`) or
-- the lowest level, then the id.
local function best(list: { Quests.SideQuest }, level: number, byGap: boolean): Quests.SideQuest?
	local out: Quests.SideQuest? = nil
	local function key(q: Quests.SideQuest): (number, number)
		local low = if NpcMarks.isLow(q.level, level) then 1 else 0
		return low, if byGap then math.abs(q.level - level) else q.level
	end
	for _, quest in list do
		if out == nil then
			out = quest
		else
			local l1, g1 = key(quest)
			local l2, g2 = key(out)
			if l1 < l2 or (l1 == l2 and g1 < g2) or (l1 == l2 and g1 == g2 and sideOrder(quest, out)) then
				out = quest
			end
		end
	end
	return out
end

-- start-R02 (P8): the share 0..1 of the EXP still missing from the start of `level` (with `exp` of it) to the start of
-- `waitLevel`; 0 when it is reached. The tracker says "story from lv. 8 · 40% to go".
function StoryGuide.waitMissing(level: number, exp: number, waitLevel: number): number
	if waitLevel <= level then
		return 0
	end
	local total = 0
	for l = level, waitLevel - 1 do
		total += Exp.expToNext(l)
	end
	if total <= 0 then
		return 0
	end
	return math.clamp((total - math.max(0, exp)) / total, 0, 1)
end

-- What the guide points at (nil: nothing). `tracked`: QuestTrack.Target; `here`: the player's map and position;
-- `sideTarget`: where an active side quest points (the client passes QuestText.sideTarget; without it the turn-in NPC of
-- a finished one).
function StoryGuide.pick(
	quests: any,
	level: number,
	class: string?,
	tracked: Target?,
	here: { map: string, x: number, z: number }?,
	sideTarget: SideTargetFn?,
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
	-- side work only while the story has nothing (a taken story quest with no world target: potion, upgrade, stats)
	if quests.main ~= nil then
		return nil
	end
	local going = inProgress(quests, sideTarget)
	if going then
		return going
	end
	local nextOnes, freshOnes = arcOffers(quests, level)
	for _, step in
		{ { list = nextOnes, why = "arc", byGap = false }, { list = freshOnes, why = "arcNew", byGap = true } }
	do
		local quest = best(step.list, level, step.byGap)
		local target = if quest then npcTarget(quest.giver) else nil
		if quest and target then
			return { target = target, why = step.why :: Why, quest = quest.id }
		end
	end
	-- none left: the other gold "!" (contracts, boards, boss quests), this map's, then the town's
	local offer = nearest(marks, "available", here.map, here.x, here.z)
		or nearest(marks, "available", Config.StartingMap, 0, 0)
	if offer then
		local target = npcTarget(offer)
		return if target then { target = target, why = "offer" } else nil
	end
	return nil
end

return StoryGuide
