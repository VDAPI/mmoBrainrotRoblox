--!strict
-- Q-nagrody (2026-12-16, docs/zespol/questy/R01/nagrody.md proposal 5; owner: the end of a chapter may hold the screen
-- for a full card of about 5 s that can be skipped): the server sends ChapterDone (Logic/StoryRewards.Card) after the
-- hand-in that ends a chapter. The card (UI/Screens/ChapterCard) waits until the hand-in's story scenes have played (a
-- queued scene in character.quests.scenes, or one on screen), the loading screen and the death screen are gone, then
-- stands Config.Quest.chapterCardSeconds over everything but the toasts and closes by itself or on "Pomiń". One card at a
-- time; a second chapter's card (an admin jump) waits for the first.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ChapterCard = require(script.Parent.Parent.UI.Screens.ChapterCard)
local Cutscenes = require(ReplicatedStorage.Shared.Logic.Cutscenes)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Net = require(ReplicatedStorage.Shared.Net)
local Scale = require(script.Parent.Parent.UI.Scale)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local State = require(script.Parent.Parent.UI.State)
local StoryRewards = require(ReplicatedStorage.Shared.Logic.StoryRewards)

local ChapterCardController = {
	Name = "ChapterCardController",
	Deps = { "UIController", "CutsceneController", "WorldController", "SfxController" },
}

-- The scenes of the hand-in reach the client with the state a moment after the event: the first look waits this long.
local SETTLE = 0.8
-- The longest wait for the scenes to finish before the card shows anyway (a scene that never starts: a dungeon).
local MAX_WAIT = 120
-- A screen narrower than this (virtual px) gets the phone's layout.
local PHONE_BELOW = 820

local UIController: any
local CutsceneController: any
local WorldController: any
local SfxController: any

local rootScope = Fusion.scoped(Fusion)
local queue: { StoryRewards.Card } = {}
local running = false
local closeCurrent: (() -> ())? = nil

local function ready(): boolean
	if State.Get({ "session", "phase" }) ~= "playing" or State.Get({ "death" }) ~= nil then
		return false
	end
	if WorldController.IsLoading() or CutsceneController.IsPlaying() then
		return false
	end
	return #Cutscenes.pending(State.Get({ "character", "quests", "scenes" })) == 0
end

-- Shows one card and returns when it is closed.
local function show(card: StoryRewards.Card)
	local scope = Fusion.scoped(Fusion)
	local closed = false
	local root: Instance? = nil
	local function close()
		if closed then
			return
		end
		closed = true
		closeCurrent = nil
		scope:doCleanup()
	end
	closeCurrent = close
	local seconds = StoryRewards.CARD_SECONDS
	root = ChapterCard(scope, {
		Card = card,
		Phone = Fusion.peek(Scale.VirtualSize).X < PHONE_BELOW,
		Seconds = seconds,
		Close = close,
	})
	if root then
		root.Parent = UIController.GetLayer("Modals")
	end
	if not SfxController.Ui("ui.quest") then
		Sounds.play("success")
	end
	local started = os.clock()
	while not closed and os.clock() - started < seconds do
		task.wait(0.1)
	end
	close()
end

local function run()
	if running then
		return
	end
	running = true
	task.wait(SETTLE)
	while #queue > 0 do
		local started = os.clock()
		while not ready() and os.clock() - started < MAX_WAIT do
			task.wait(0.25)
		end
		-- never over a scene on screen, however long it took
		while CutsceneController.IsPlaying() do
			task.wait(0.25)
		end
		local card = table.remove(queue, 1)
		if card then
			show(card)
		end
	end
	running = false
end

function ChapterCardController.Init(registry)
	UIController = registry.Get("UIController")
	CutsceneController = registry.Get("CutsceneController")
	WorldController = registry.Get("WorldController")
	SfxController = registry.Get("SfxController")
end

function ChapterCardController.Start()
	Net.On("ChapterDone", function(card: any)
		if type(card) ~= "table" or type(card.n) ~= "number" or type(card.reward) ~= "table" then
			return
		end
		table.insert(queue, card :: StoryRewards.Card)
		task.spawn(run)
	end)
	-- a new character (character select) drops what waits
	rootScope:Observer(State.Value({ "character", "id" })):onChange(function()
		table.clear(queue)
		local close = closeCurrent
		if close then
			close()
		end
	end)
end

return ChapterCardController
