--!strict
-- S155b: new features on a level up (Logic/Unlocks).
-- start-R02 (audit "start_systemy" P1/P4/P5, "start_godzina" P6; owner 2026-12-15): a level up that crosses an
-- entry's level puts a "Nowe!" card in the queue (Logic/NoticeQueue `unlock`: it waits out a fight and stands 15 s),
-- with its icon, one line and "Pokaż", which opens its window or the world map on its place (the first dungeon, the
-- world boss's barrow); the warning before the paid rank refunds is the same card in the warning colour. An entry
-- with a `mark` lights the "!" of its HUD view, saved on the account, until its window is first opened
-- (UI/MenuAttention). Fishing has no level: its card comes once with the first rod in the backpack. The first opening
-- of ~13 windows (Logic/FirstTime.WINDOWS) shows one sentence about it, once per account (the S151b achHint pattern),
-- not while the tutorial runs; UI review 2: on PC over the window, where it covers nothing, gone with the window (a
-- touch screen's windows cover the screen: no hint there). It also hands the level-up card (UI/LevelUpCard) its window opener.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Device = require(script.Parent.Parent.UI.Device)
local FirstTime = require(ReplicatedStorage.Shared.Logic.FirstTime)
local FirstTimeState = require(script.Parent.Parent.UI.FirstTimeState)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local HudReveal = require(ReplicatedStorage.Shared.Logic.HudReveal)
local LevelUpCard = require(script.Parent.Parent.UI.LevelUpCard)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local MenuAttention = require(script.Parent.Parent.UI.MenuAttention)
local NavTarget = require(script.Parent.Parent.UI.NavTarget)
local Net = require(ReplicatedStorage.Shared.Net)
local Notify = require(script.Parent.Parent.UI.Notify)
local Portals = require(ReplicatedStorage.Shared.Data.Portals)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local Toast = require(script.Parent.Parent.UI.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Unlocks = require(ReplicatedStorage.Shared.Logic.Unlocks)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)

local Players = game:GetService("Players")

local UnlockController = {
	Name = "UnlockController",
	Deps = { "WindowManager" },
}

local WindowManager: any
local scope = Fusion.scoped(Fusion)

-- Seconds the first-opening sentence of a window stays.
local HINT_SECONDS = 8

function UnlockController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	LevelUpCard.SetOpen(function(id: string)
		WindowManager.Open(id)
	end)
end

-- What "Pokaż" of an entry does.
local function show(e: Unlocks.Entry)
	if e.show == "window" and e.window then
		WindowManager.Open(e.window)
	elseif e.show == "dungeon" then
		local boss = Unlocks.FIRST_DUNGEON
		local gate = boss and Portals.get(`dungeon_{boss.region}`)
		if boss and gate then
			NavTarget.MapFocus:set({
				map = gate.map,
				x = gate.x,
				z = gate.z,
				zoom = 3,
				card = { kind = "dungeon", id = boss.region },
			})
		end
		WindowManager.Open("map")
	elseif e.show == "worldboss" then
		local spot = WorldBoss.spot()
		NavTarget.MapFocus:set({
			map = WorldBoss.Data.map,
			x = spot.x,
			z = spot.z,
			zoom = 3,
			card = { kind = "worldboss", id = spot.id },
		})
		WindowManager.Open("map")
	end
end

-- The "Nowe!" card of an entry (the warning's own title and colour).
local function card(e: Unlocks.Entry)
	local args = { level = if e.warn then e.level + 1 else e.level, advice = Unlocks.dungeonAdvice() }
	local touchKey = `{e.textKey}.touch`
	local useTouch = Locale.has(touchKey) and Fusion.peek(Device.Touch) == true
	Notify.card({
		class = "unlock",
		title = if e.warn
			then Text.now("unlock.warnTitle", { name = Text.now(e.nameKey) })
			else Text.now(`{e.textKey}.title`),
		art = if e.art then UiArt.hudIcon(e.art) else nil,
		glyph = e.icon,
		line = Text.now(if useTouch then touchKey else e.textKey, args),
		accent = if e.warn then Theme.Iron.Warning else Theme.Brass.Bright,
		action = if e.show
			then {
				text = Text.now("unlock.show"),
				run = function()
					show(e)
				end,
			}
			else nil,
	})
end

local function inBackpack(itemId: string): boolean
	local inventory = State.Get({ "character", "inventory" })
	if type(inventory) ~= "table" then
		return false
	end
	for _, item in inventory do
		if type(item) == "table" and item.id == itemId then
			return true
		end
	end
	return false
end

local function tutorialDone(): boolean
	return HudReveal.stage(State.Get({ "character", "tutorial" })) == "full"
end

function UnlockController.Start()
	-- opening a newly unlocked window takes its "!" away (the marks are HUD view ids, their windows' ids)
	local marked: { [string]: boolean } = {}
	for _, entry in Unlocks.LIST do
		local mark = entry.mark
		if mark and not marked[mark] then
			marked[mark] = true
			local open = WindowManager.IsOpen(entry.window or mark)
			scope:Observer(open):onChange(function()
				if Fusion.peek(open) then
					MenuAttention.clear(mark)
				end
			end)
		end
	end
	-- the first opening of a window: one sentence, once per account
	for _, id in FirstTime.WINDOWS do
		local open = WindowManager.IsOpen(id)
		local key = FirstTime.hintKey(id)
		local hint: { close: () -> () }? = nil
		scope:Observer(open):onChange(function()
			if hint then
				hint.close()
				hint = nil
			end
			if
				Fusion.peek(open)
				and tutorialDone()
				and Fusion.peek(Device.Touch) ~= true
				and not FirstTimeState.Seen.has(key)
			then
				hint = Toast.hint(Text.now(`hint.{key}`), HINT_SECONDS, function()
					FirstTimeState.Seen.set(key, true)
				end)
			end
		end)
	end
	Net.On("LevelUp", function(player: Player, level: number, _stat: number, _path: number?, from: number?)
		if player ~= Players.LocalPlayer or type(level) ~= "number" then
			return
		end
		local before = if type(from) == "number" then from else level - 1
		for _, entry in Unlocks.crossed(before, level) do
			card(entry)
			if entry.mark then
				MenuAttention.mark(entry.mark)
			end
		end
	end)
	-- fishing: the first rod in the backpack
	local function checkItems()
		if State.Get({ "session", "phase" }) ~= "playing" or type(State.Get({ "account", "settings" })) ~= "table" then
			return
		end
		for _, entry in Unlocks.LIST do
			local item = entry.item
			local key = `unlock.{entry.id}`
			if item and not FirstTimeState.Seen.has(key) and inBackpack(item) then
				FirstTimeState.Seen.set(key, true)
				card(entry)
			end
		end
	end
	scope:Observer(State.Value({ "character", "inventory" })):onChange(checkItems)
end

return UnlockController
