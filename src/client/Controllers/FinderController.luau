--!strict
-- Audit 2026-12-15 (party finder): the board's messages outside the party window.
--   * FinderNotice: a new listing for the player's level and class (the server sends it at most once per
--     Config.PartyFinder.notifyEvery, never with the setting finderChat off): one line in the system chat and the "!"
--     on the party button (UI/FinderNav.Badge), cleared when the party window opens.
--   * FinderRequest: a join request to a leader who accepts by hand: a prompt with ✓ / × (FinderAnswer).
--   * FinderJoined: somebody joined from the board: a prompt with the class, name and level, ✓ to close and × to kick
--     (PartyKick), with a sound.
-- It also lets UI/FinderNav open the party window.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Classes = require(ReplicatedStorage.Shared.Data.Classes)
local FinderNav = require(script.Parent.Parent.UI.FinderNav)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.UI.NetCall)
local Prompt = require(script.Parent.Parent.UI.Components.Prompt)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local Text = require(script.Parent.Parent.UI.Text)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local FinderController = {
	Name = "FinderController",
	Deps = { "WindowManager", "NotificationController" },
}

local WindowManager: any
local NotificationController: any

local scope = Fusion.scoped(Fusion)

-- How long the "joined" prompt (with its kick) stays.
local JOINED_SECONDS = 15

local function className(use: Fusion.Use, classId: any): string
	local class = Classes.get(tostring(classId))
	return if class then Text.get(use, class.nameKey) else tostring(classId)
end

local function onNotice(data: any)
	if type(data) ~= "table" or type(data.nameKey) ~= "string" then
		return
	end
	local line = Text.now(if data.far == true then "finder.notice.far" else "finder.notice", {
		target = Text.now(data.nameKey),
		min = tonumber(data.min) or 1,
		max = tonumber(data.max) or 1,
		name = tostring(data.name or "?"),
	})
	NotificationController.System(line)
	FinderNav.Badge:set(true)
end

local function onRequest(requestId: any, name: any, classId: any, level: any, seconds: any)
	if type(requestId) ~= "number" then
		return
	end
	Sounds.play("open")
	Prompt.push({
		class = "invite",
		art = UiArt.hudIcon("party"),
		icon = "∴",
		seconds = tonumber(seconds) or 30,
		line = function(use: Fusion.Use, left: number): string
			return Text.get(use, "finder.request", {
				name = tostring(name),
				class = className(use, classId),
				level = tonumber(level) or 1,
				seconds = left,
			})
		end,
		accept = function()
			task.spawn(NetCall.invoke, "FinderAnswer", requestId, true)
		end,
		decline = function()
			task.spawn(NetCall.invoke, "FinderAnswer", requestId, false)
		end,
	})
end

local function onJoined(userId: any, name: any, classId: any, level: any)
	if type(userId) ~= "number" then
		return
	end
	Sounds.play("invite")
	Prompt.push({
		class = "invite",
		art = UiArt.hudIcon("party"),
		icon = "∴",
		seconds = JOINED_SECONDS,
		line = function(use: Fusion.Use, _left: number): string
			return Text.get(use, "finder.joinedLine", {
				name = tostring(name),
				class = className(use, classId),
				level = tonumber(level) or 1,
			})
		end,
		accept = function() end,
		decline = function()
			task.spawn(NetCall.invoke, "PartyKick", userId)
		end,
	})
end

function FinderController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	NotificationController = registry.Get("NotificationController")
	FinderNav.setOpener(function()
		WindowManager.Close("map") -- a map card's "Find a party"
		WindowManager.Open("party")
	end)
end

function FinderController.Start()
	Net.On("FinderNotice", onNotice)
	Net.On("FinderRequest", onRequest)
	Net.On("FinderJoined", onJoined)
	local open = WindowManager.IsOpen("party")
	scope:Observer(open):onChange(function()
		if Fusion.peek(open) then
			FinderNav.Badge:set(false)
		end
	end)
end

return FinderController
