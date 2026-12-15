--!strict
-- Achievement notices (S151, docs/DESIGN.md §20b): AchievementDone from AchievementService. A done achievement
-- ({ id, reward }) or the catch-up of old progress ({ backfill = n }) goes into a queue shown one at a time in
-- Hud/AchievementToast (Config.Achievements.toastSeconds each, sound ui.achievement); with the setting off
-- (account.settings.achToasts) every notice is one line in the system chat instead. The server is the authority:
-- nothing here reports progress.
-- S151b: registers the achievements window (N, the game menu's tile) and opens it on an achievement (the
-- toast's "View", the tracker): AchievementController.Open(id?). Tracking goes to the server (AchievementTrack); the
-- window's first opening shows the tracking hint once (account.settings.achHint).
-- S151c: a bestiary tier ({ bestiary, tier, points }) is a notice too ("View" opens the bestiary tab on the entry:
-- focus "best:<id>"); anything earned lights the "!" (UI plan phase 1: the game menu's tile and the HUD's ≡,
-- MenuAttention.Achievements) until the window opens.
-- UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"): the notices go into
-- UI/Notify's queue as banners (one banner at a time in the band under the target, a phone's M zone one row); each
-- waits while a window is open (docs/UI-ZASADY.md §6) and does not drop while it waits.
-- Owner 2026-12-09: the window is a book of statistics (AchievementsWindow, Logic/StatsBook) and the achievements are
-- paused (Config.Achievements.paused: the server sends no notice, nothing is tracked, no hint about the star); Open(id)
-- still opens the bestiary on "best:<id>".
-- powroty/bestiariusz 2026-12-15: the bestiary's tiers send their notice while the achievements are paused: the first
-- kill "New entry: Grey Wolf", then "Grey Wolf: Weaknesses learned" (what the tier showed and the next goal under it),
-- the master tier names the family bonus. The bestiary's "Show on map" opens the world map on the creature's home.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AchData = require(ReplicatedStorage.Shared.Data.Achievements)
local BestiaryData = require(ReplicatedStorage.Shared.Data.Bestiary)
local Families = require(ReplicatedStorage.Shared.Data.Families)
local AchievementToast = require(script.Parent.Parent.UI.Screens.Hud.AchievementToast)
local AchievementsWindow = require(script.Parent.Parent.UI.Screens.AchievementsWindow)
local Config = require(ReplicatedStorage.Shared.Config)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Device = require(script.Parent.Parent.UI.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local MenuAttention = require(script.Parent.Parent.UI.MenuAttention)
local NavTarget = require(script.Parent.Parent.UI.NavTarget)
local Net = require(ReplicatedStorage.Shared.Net)
local Notify = require(script.Parent.Parent.UI.Notify)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local TitleData = require(ReplicatedStorage.Shared.Data.Titles)
local Toast = require(script.Parent.Parent.UI.Components.Toast)

local AchievementController = {
	Name = "AchievementController",
	Deps = { "UIController", "NotificationController", "SfxController", "WindowManager" },
}

local scope = Fusion.scoped(Fusion)
local NotificationController: any
local SfxController: any
local WindowManager: any
-- S151b: the achievement the window shows (the toast's "View", the tracker); nil when it opens normally
local focus = scope:Value(nil :: string?)

local MAX_QUEUE = 8
-- the notices in UI/Notify's queue, oldest first (the setting turned off takes them all out)
local pending: { Notify.Handle } = {}

local function num(value: any): number?
	return if type(value) == "number" and value == value and value > 0 and value < 1e9 then math.floor(value) else nil
end

-- The reward lines of a payload ("Title: …", "Dragon Shards: 25", …), joined.
local function rewardText(reward: any): string
	if type(reward) ~= "table" then
		return ""
	end
	local parts: { string } = {}
	local title = if type(reward.title) == "string" then TitleData.get(reward.title) else nil
	if title then
		table.insert(parts, Text.now("ach.toast.title", { name = Text.now(title.nameKey) }))
	end
	local cosmetic = if type(reward.cosmetic) == "string" then Cosmetics.get(reward.cosmetic) else nil
	if cosmetic then
		table.insert(parts, Text.now("ach.toast.cosmetic", { name = Text.now(cosmetic.nameKey) }))
	end
	local shards = num(reward.shards)
	if shards then
		table.insert(parts, Text.now("ach.toast.shards", { n = shards }))
	end
	local gold = num(reward.gold)
	if gold then
		table.insert(parts, Text.now("ach.toast.gold", { n = gold }))
	end
	return table.concat(parts, " · ")
end

-- S151c: a bestiary tier: the entry, the tier and what it revealed (powroty/bestiariusz: tier 1 is a new entry; the
-- next goal under it).
local function bestiaryView(payload: any): AchievementToast.View?
	local entry = if type(payload.bestiary) == "string" then BestiaryData.get(payload.bestiary) else nil
	local tier = num(payload.tier)
	if not entry or not tier or tier > #entry.tiers then
		return nil
	end
	local family = Families.get(entry.family)
	local name = Text.now(entry.nameKey)
	local nextGoal = entry.tiers[tier + 1]
	return {
		id = `best:{entry.id}`,
		header = Text.now("best.toast.header"),
		name = if tier == 1
			then Text.now("best.toast.new", { name = name })
			else Text.now("best.toast.tier", { name = name, tier = Text.now(`best.tier.{tier}`) }),
		meta = if nextGoal
			then Text.now("best.toast.next", { tier = Text.now(`best.tier.{tier + 1}`), n = nextGoal })
			else "",
		reward = Text.now(`best.toast.reveal{tier}`, {
			family = if family then Text.now(family.nameKey) else "",
			pct = BestiaryData.FAMILY_PCT,
		}),
	}
end

-- The texts of one notice (nil for a malformed payload).
local function viewOf(payload: any): AchievementToast.View?
	if type(payload) ~= "table" then
		return nil
	end
	if payload.bestiary ~= nil then
		return bestiaryView(payload)
	end
	local backfill = num(payload.backfill)
	if backfill then
		return {
			header = Text.now("ach.toast.header"),
			name = Text.now("ach.backfill", { n = backfill }),
			meta = "",
			reward = "",
		}
	end
	local def = if type(payload.id) == "string" then AchData.get(payload.id) else nil
	if not def then
		return nil
	end
	return {
		id = def.id,
		header = Text.now("ach.toast.header"),
		name = Text.now(`ach.{def.id}.name`),
		meta = Text.now("ach.toast.meta", { cat = Text.now(`ach.cat.{def.cat}`), points = def.points }),
		reward = rewardText(payload.reward),
	}
end

local function show(view: AchievementToast.View)
	for i = #pending, 1, -1 do
		if not pending[i].alive() then
			table.remove(pending, i)
		end
	end
	local oldest = if #pending >= MAX_QUEUE then table.remove(pending, 1) else nil
	if oldest then
		oldest.close()
	end
	local size = if Fusion.peek(Device.Touch) then AchievementToast.SIZE.touch else AchievementToast.SIZE.pc
	local handle = Notify.push({
		class = "banner",
		tone = "achievement",
		text = view.name,
		seconds = Config.Achievements.toastSeconds,
		windowWaits = true,
		wait = math.huge,
		w = size.X,
		height = function(phone: boolean): number
			return if phone then AchievementToast.PHONE_H else size.Y
		end,
		build = AchievementToast.build(view, function(id: string)
			AchievementController.Open(id)
		end),
		shown = function()
			if SfxController then
				SfxController.Ui("ui.achievement")
			end
		end,
	})
	if handle then
		table.insert(pending, handle)
	end
end

local function onDone(payload: any)
	local view = viewOf(payload)
	if not view then
		return
	end
	if not Fusion.peek(WindowManager.IsOpen("achievements")) then
		MenuAttention.Achievements:set(true)
	end
	if State.Get({ "account", "settings", "achToasts" }) == false then
		local line = if view.reward ~= "" then `{view.name} ({view.reward})` else view.name
		NotificationController.System(Text.now("ach.chat", { text = line }))
		return
	end
	show(view)
end

-- S151b: opens the achievements window, on `id` when given (its category, selected; the sheet on a phone).
-- S151c: "best:<entry id>" opens the bestiary tab on that entry.
function AchievementController.Open(id: string?)
	local known: string? = nil
	if id and string.sub(id, 1, 5) == "best:" then
		known = if BestiaryData.get(string.sub(id, 6)) then id else nil
	elseif id and AchData.get(id) then
		known = id
	end
	if known and Fusion.peek(focus) == known then
		-- the same one again (its phone sheet closed by "Back"): a change, so the window opens its sheet again
		focus:set(nil)
	end
	focus:set(known)
	WindowManager.Open("achievements")
end

function AchievementController.Init(registry)
	NotificationController = registry.Get("NotificationController")
	SfxController = registry.Get("SfxController")
	WindowManager = registry.Get("WindowManager")
	WindowManager.Register({
		id = "achievements",
		titleKey = "window.achievements.title",
		-- owner 2026-12-09: the statistics book (the tabs on the left, the page, the bestiary's creature on the right)
		size = Vector2.new(1040, 680),
		hotkey = Enum.KeyCode.N,
		build = function(s)
			return AchievementsWindow(s, {
				Focus = focus,
				-- S151c: the bestiary's model preview (from the registry: no Deps cycle)
				BuildLook = registry.Get("MonsterViewController").BuildPreview,
				-- powroty/bestiariusz: the world map on the creature's home (its card)
				ShowOnMap = function(where: any)
					NavTarget.MapFocus:set({
						map = where.map,
						x = where.x,
						z = where.z,
						zoom = 3,
						card = where.card,
					})
					WindowManager.Open("map")
				end,
			})
		end,
	})
end

function AchievementController.Start()
	Net.On("AchievementDone", onDone)
	-- S151b: a closed window forgets its focus; the first opening explains the star once
	local isOpen = WindowManager.IsOpen("achievements")
	scope:Observer(isOpen):onChange(function()
		if not Fusion.peek(isOpen) then
			focus:set(nil)
			return
		end
		MenuAttention.Achievements:set(false)
		-- owner 2026-12-09: nothing is tracked while the achievements are paused, so no hint about the star
		if not Config.Achievements.paused and State.Get({ "account", "settings", "achHint" }) ~= true then
			Toast.push(Text.now("ach.hint"), "info", 8)
			Net.Send("SetSetting", "achHint", true)
		end
	end)
	scope:Observer(State.Value({ "account", "settings", "achToasts" })):onChange(function()
		if State.Get({ "account", "settings", "achToasts" }) == false then
			for _, handle in pending do
				handle.close()
			end
			table.clear(pending)
		end
	end)
end

return AchievementController
