--!strict
-- The welcome queue (powroty/logowanie 2026-12-15, audit "powroty" b5/b6): what greets a player entering the world, one
-- thing at a time and never over the loading screen, a cutscene or the tutorial:
--   1. the day's reward card (LoginRewardController.ShowCard), when a field of the calendar waits;
--   2. the welcome card of a returning player (ReturningController.ShowWelcome: 3+ days away);
--   3. the "What has changed" letter, on its own only after 7+ days away (ReturningController.LetterDue).
-- At most one thing opens on its own at a time; the next waits until the one before is gone (its card closed or
-- folded, the window closed). The rest only lights "!" (the ☆, the menu tiles).
-- Ready = the session plays on a world server, the loading screen is gone (the player's VaelUiReady, ScreenController)
-- and the world is loaded (WorldController.IsLoading), the character stands in it, no cutscene plays, the character's
-- tutorial is over (Logic/Tutorial.current), no modal is up and no window is open, then SETTLE seconds more.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ServerModeView = require(script.Parent.Parent.UI.ServerModeView)
local State = require(script.Parent.Parent.UI.State)
local Tutorial = require(ReplicatedStorage.Shared.Logic.Tutorial)

local EntryController = {
	Name = "EntryController",
	Deps = {
		"WindowManager",
		"CutsceneController",
		"WorldController",
		"LoginRewardController",
		"ReturningController",
	},
}

local WindowManager: any
local CutsceneController: any
local WorldController: any
local LoginRewardController: any
local ReturningController: any

local SETTLE = 1 -- seconds of a free screen before the first thing shows
local RETRY = 0.5 -- seconds between checks while something is in the way

local scope = Fusion.scoped(Fusion)
local running = false

-- The screen is free for a greeting now.
local function ready(): boolean
	if State.Get({ "session", "phase" }) ~= "playing" or not ServerModeView.isWorld() then
		return false
	end
	local player = Players.LocalPlayer
	if player:GetAttribute("VaelUiReady") ~= true or WorldController.IsLoading() then
		return false
	end
	local character = player.Character
	if character == nil or character:FindFirstChild("HumanoidRootPart") == nil then
		return false
	end
	if CutsceneController.IsPlaying() or State.Get({ "death" }) ~= nil then
		return false
	end
	local tutorial = State.Get({ "character", "tutorial" })
	if tutorial ~= nil and Tutorial.current(Tutorial.sanitize(tutorial)) ~= nil then
		return false -- S155b: the tutorial comes first
	end
	return not WindowManager.HasModal() and not WindowManager.AnyOpen()
end

-- Something of the queue waits.
local function due(): boolean
	return LoginRewardController.CardDue() or ReturningController.WelcomeDue() or ReturningController.LetterDue()
end

-- Waits until the screen has been free for SETTLE seconds (false: the session left the world meanwhile).
local function waitReady(): boolean
	local since: number? = nil
	while true do
		if State.Get({ "session", "phase" }) ~= "playing" then
			return false
		end
		if ready() then
			since = since or os.clock()
			if os.clock() - (since :: number) >= SETTLE then
				return true
			end
		else
			since = nil
		end
		task.wait(RETRY)
	end
end

-- Waits until a shown card is gone.
local function waitGone(handle: any)
	while handle and handle.alive() do
		task.wait(RETRY)
	end
end

local function run()
	if running or not due() then
		return
	end
	running = true
	task.spawn(function()
		if waitReady() and LoginRewardController.CardDue() then
			waitGone(LoginRewardController.ShowCard())
		end
		if waitReady() and ReturningController.WelcomeDue() then
			waitGone(ReturningController.ShowWelcome())
		end
		if waitReady() and ReturningController.LetterDue() then
			ReturningController.OpenLetter()
		end
		running = false
	end)
end

-- Whether a greeting waits to show (the tutorial's hint never runs together with one: the tutorial goes first anyway).
function EntryController.Pending(): boolean
	return running
end

function EntryController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	CutsceneController = registry.Get("CutsceneController")
	WorldController = registry.Get("WorldController")
	LoginRewardController = registry.Get("LoginRewardController")
	ReturningController = registry.Get("ReturningController")
end

function EntryController.Start()
	scope:Observer(State.Value({ "session", "phase" })):onBind(run)
	scope:Observer(State.Value({ "account", "login" })):onBind(run)
	scope:Observer(State.Value({ "account", "returning" })):onBind(run)
	scope:Observer(State.Value({ "character", "tutorial" })):onChange(run) -- finished or skipped
end

return EntryController
