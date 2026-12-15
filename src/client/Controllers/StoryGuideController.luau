--!strict
-- The story guide of the first hour (owner 2026-12-10; rules in Logic/StoryGuide). Once the hands-on tutorial is done
-- or skipped, up to Config.Onboarding.guideMaxLevel, the golden world guide (GuidePointerController, source "story",
-- below the tutorial's own) keeps leading: the tracked quest's target, the next story quest's giver, and while the story
-- waits for a level the nearest NPC with a quest to hand in or a gold "!". The player's "hide the arrow" of the tracker
-- (QuestTrack.Tracked false) turns it off too. Checked every TICK; off outside the world servers and while not playing.
-- 2026-12-15 (audit R01 nawigacja P1, owner: one trail): the guide only suggests this target to the one trail on the
-- ground (NavController.Suggest through GuidePointerController), and only while the player has no target of their own.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local QuestText = require(script.Parent.Parent.UI.QuestText)
local QuestTrack = require(script.Parent.Parent.UI.QuestTrack)
local ServerModeView = require(script.Parent.Parent.UI.ServerModeView)
local State = require(script.Parent.Parent.UI.State)
local StoryGuide = require(ReplicatedStorage.Shared.Logic.StoryGuide)
local Tutorial = require(ReplicatedStorage.Shared.Logic.Tutorial)

local StoryGuideController = {
	Name = "StoryGuideController",
	Deps = { "GuidePointerController", "QuestController" },
}

local GuidePointerController: any

local TICK = 0.5

local function spec(): any
	if State.Get({ "session", "phase" }) ~= "playing" or not ServerModeView.isWorld() then
		return nil
	end
	local level = tonumber(State.Get({ "character", "level" })) or 1
	if not StoryGuide.active(level) or not Fusion.peek(QuestTrack.Tracked) then
		return nil
	end
	local raw = State.Get({ "character", "tutorial" })
	if raw ~= nil and not Tutorial.sanitize(raw).done then
		return nil -- the tutorial leads (TutorialController)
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
		here
	)
	if not pick then
		return nil
	end
	local t = pick.target
	return { map = t.map, x = t.x, z = t.z, npc = t.npc }
end

function StoryGuideController.Init(registry)
	GuidePointerController = registry.Get("GuidePointerController")
end

function StoryGuideController.Start()
	task.spawn(function()
		while true do
			local ok, result = pcall(spec)
			GuidePointerController.Set("story", if ok then result else nil)
			task.wait(TICK)
		end
	end)
end

return StoryGuideController
