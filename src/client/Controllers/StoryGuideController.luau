--!strict
-- The story guide of the first hour (owner 2026-12-10; rules in Logic/StoryGuide). Once the hands-on tutorial is done
-- or skipped, up to Config.Onboarding.guideMaxLevel, the golden world guide (GuidePointerController, source "story",
-- below the tutorial's own) keeps leading: the tracked quest's target, the next story quest's giver, and while the story
-- waits for a level the nearest NPC with a quest to hand in, then the side arcs (a side quest in progress through
-- QuestText.sideTarget, the next quest of a started arc, a new arc) and only then the contracts. The player's "hide the
-- arrow" of the tracker (QuestTrack.Tracked false) turns it off too. Checked every TICK; off outside the world servers
-- and while not playing. start-R02 (P8): what it leads to goes to UI/StoryGuideState for the tracker's waiting line.
-- 2026-12-15 (audit R01 nawigacja P1, owner: one trail): the guide only suggests this target to the one trail on the
-- ground (NavController.Suggest through GuidePointerController), and only while the player has no target of their own.
-- R01 znaczniki (owner 2026-12-15): past guideMaxLevel the trail goes on only with the setting "Full guidance"
-- (account setting `questGuideFull`, off by default: the led quest's diamond alone, GuidePointerController). Entering
-- the led quest's hunting zone (UI/QuestZoneState) says "In the zone: Wolf 3/8" once (a toast).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local QuestText = require(script.Parent.Parent.UI.QuestText)
local QuestTrack = require(script.Parent.Parent.UI.QuestTrack)
local QuestZone = require(ReplicatedStorage.Shared.Logic.QuestZone)
local QuestZoneState = require(script.Parent.Parent.UI.QuestZoneState)
local ServerModeView = require(script.Parent.Parent.UI.ServerModeView)
local State = require(script.Parent.Parent.UI.State)
local StoryGuideState = require(script.Parent.Parent.UI.StoryGuideState)
local Text = require(script.Parent.Parent.UI.Text)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local StoryGuide = require(ReplicatedStorage.Shared.Logic.StoryGuide)
local Tutorial = require(ReplicatedStorage.Shared.Logic.Tutorial)

local StoryGuideController = {
	Name = "StoryGuideController",
	Deps = { "GuidePointerController", "QuestController" },
}

local GuidePointerController: any

local TICK = 0.5

local level = 1

-- QuestText.sideTarget for the guide (the same place the tracker leads a tracked side quest to)
local function sideTarget(quest: any, entry: any): StoryGuide.Target?
	local t = QuestText.sideTarget(quest, entry, level, State.Get({ "character", "quests" }))
	return if t then { map = t.map, x = t.x, z = t.z, npc = t.npc, via = t.via } else nil
end

local function spec(): (any, StoryGuide.Pick?)
	if State.Get({ "session", "phase" }) ~= "playing" or not ServerModeView.isWorld() then
		return nil, nil
	end
	level = tonumber(State.Get({ "character", "level" })) or 1
	local full = State.Get({ "account", "settings", "questGuideFull" }) == true
	if
		not (full or StoryGuide.active(level))
		or not Fusion.peek(QuestTrack.Tracked)
		or not Fusion.peek(QuestTrack.Guiding)
	then
		return nil, nil
	end
	local raw = State.Get({ "character", "tutorial" })
	if raw ~= nil then
		-- the tutorial leads (TutorialController), except on a step with no place of its own (use a skill, put the weapon
		-- on) while a story quest is taken: the quest's way shows then (a tester 2026-12-27: Mira walked behind them and
		-- nothing said where to go)
		local tutorial = Tutorial.sanitize(raw)
		local quests = State.Get({ "character", "quests" })
		local taken = type(quests) == "table" and quests.main ~= nil
		if not tutorial.done and (not taken or Tutorial.guide(Tutorial.current(tutorial), taken) ~= nil) then
			return nil, nil
		end
	end
	local map = State.Get({ "character", "location", "map" })
	local x, z = QuestText.mapPosition()
	local here = if type(map) == "string" and x and z then { map = map, x = x, z = z } else nil
	local class = State.Get({ "character", "class" })
	local pick = StoryGuide.pick(
		State.Get({ "character", "quests" }),
		level,
		if type(class) == "string" then class else nil,
		Fusion.peek(QuestTrack.Target),
		here,
		sideTarget,
		full
	)
	if not pick then
		return nil, nil
	end
	local t = pick.target
	return { map = t.map, x = t.x, z = t.z, npc = t.npc, via = t.via }, pick
end

-- Publishes what the guide leads to (only on a change: the tracker rebuilds on every set).
local function publish(pick: StoryGuide.Pick?)
	local now = Fusion.peek(StoryGuideState.Lead)
	local why = if pick then pick.why else nil
	local quest = if pick then pick.quest else nil
	local npc = if pick then pick.target.npc else nil
	if (now and now.why) == why and (now and now.quest) == quest and (now and now.npc) == npc then
		return
	end
	StoryGuideState.Lead:set(if pick then { why = pick.why, quest = quest, npc = npc } else nil)
end

-- R01 znaczniki: the zone the player stood in at the last tick (its key), so entering says it once.
local inZone: string? = nil

-- Returns whether the player stands in the zone (a value for pcall's sake).
local function zoneTick(): boolean
	local zone = Fusion.peek(QuestZoneState.Zone)
	local map = State.Get({ "character", "location", "map" })
	local x, z = QuestText.mapPosition()
	local inside = State.Get({ "session", "phase" }) == "playing"
		and QuestZone.inside(zone, if type(map) == "string" then map else nil, x, z)
	if not inside or not zone then
		inZone = nil
		return false
	end
	if inZone ~= zone.key then
		inZone = zone.key
		if zone.have < zone.need then
			Toast.push(Text.now("quest.zone.enter", { what = QuestZoneState.caption(zone, Text.now) }), "info", 4)
		end
	end
	return true
end

function StoryGuideController.Init(registry)
	GuidePointerController = registry.Get("GuidePointerController")
end

function StoryGuideController.Start()
	task.spawn(function()
		while true do
			local ok, result, pick = pcall(spec)
			GuidePointerController.Set("story", if ok then result else nil)
			publish(if ok then pick else nil)
			local zoneOk, err = pcall(zoneTick)
			if not zoneOk then
				warn("[StoryGuide] " .. tostring(err))
			end
			task.wait(TICK)
		end
	end)
end

return StoryGuideController
