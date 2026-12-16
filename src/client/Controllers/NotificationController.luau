--!strict
-- Server notifications: "Toast" (key, args?, kind?) -> toast stack; "SystemMessage" (key, args?) -> the
-- chat's system channel (admin replies); "Announce" (key, args?) -> golden banner + system chat.
-- UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"): every one of them
-- goes through UI/Notify's one queue (Components/Toast, Components/Announcement); another server's announcement
-- (a key ending in "Global", AnnounceService.Global) waits up to 30 s in combat, then drops (owner question 5). It also
-- hands UI/Notify the player's attack (TargetController, read only) for its combat signal.
-- UI plan package B, texts: a toast is one short line; when its key has a ".info" text (contract.ready.info), that
-- text, with the same arguments, waits behind the toast's "i" (Components/Toast).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local ItemText = require(script.Parent.Parent.UI.ItemText)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Net = require(ReplicatedStorage.Shared.Net)
local LevelUpCard = require(script.Parent.Parent.UI.LevelUpCard)
local Sfx = require(ReplicatedStorage.Shared.Data.Sfx)
local Sounds = require(script.Parent.Parent.UI.Sounds)
local Text = require(script.Parent.Parent.UI.Text)
local Announcement = require(script.Parent.Parent.UI.Components.Announcement)
local EventLog = require(script.Parent.Parent.UI.EventLog)
local Notify = require(script.Parent.Parent.UI.Notify)
local Toast = require(script.Parent.Parent.UI.Components.Toast)

local NotificationController = {
	Name = "NotificationController",
	Deps = { "UIController" },
}

local KINDS = { info = true, success = true, warning = true, error = true }

-- Player-provided values (names) must not inject rich text tags. Values starting with "@" are localization keys,
-- "#item:<id>:<up>" are item names; S99: a table { key, args? } is a localized text with its own arguments
-- (the hunting contract title).
local function escapeArgs(args: any): { [string]: any }?
	if type(args) ~= "table" then
		return nil
	end
	local out = {}
	for key, value in args do
		if type(value) == "string" then
			if string.sub(value, 1, 1) == "@" then
				-- "@monster.wolf.normal" = a localization key, translated in the viewer's language.
				value = Text.now(string.sub(value, 2))
			elseif string.sub(value, 1, 6) == "#item:" then
				-- "#item:<id>:<up>" = an item name (generated names need the item definition).
				value = ItemText.resolveArg(value) or value
			else
				value = string.gsub(value, "[<>&]", { ["<"] = "&lt;", [">"] = "&gt;", ["&"] = "&amp;" })
			end
		elseif type(value) == "table" and type(value.key) == "string" then
			value = Text.now(value.key, escapeArgs(value.args))
		end
		out[key] = value
	end
	return out
end

function NotificationController.ResolveArgs(args: any): { [string]: any }?
	return escapeArgs(args)
end

local systemChannel: TextChannel? = nil

local function getSystemChannel(): TextChannel?
	if systemChannel and systemChannel.Parent then
		return systemChannel
	end
	local channels = TextChatService:FindFirstChild("TextChannels")
	local channel = channels and channels:FindFirstChild("RBXSystem")
	systemChannel = if channel and channel:IsA("TextChannel") then channel else nil
	return systemChannel
end

function NotificationController.Show(key: string, args: { [string]: any }?, kind: Toast.Kind?)
	Toast.push(Text.now(key, args), kind)
end

function NotificationController.System(text: string)
	local channel = getSystemChannel()
	if channel then
		channel:DisplaySystemMessage(text)
	else
		Toast.push(text, "info")
	end
end

local Registry: any

function NotificationController.Init(registry)
	Registry = registry
end

function NotificationController.Start()
	-- the combat signal's second half: the player strikes a target (TargetController requires the toasts, so the UI
	-- reads it through this check)
	Notify.SetAttackCheck(function(): boolean
		local target = Registry and Registry.Get("TargetController")
		return target ~= nil and target.IsAttacking() == true
	end)
	Net.On("Toast", function(key: string, args: any, kind: any)
		local safeKind: Toast.Kind = if type(kind) == "string" and KINDS[kind] then kind :: Toast.Kind else "info"
		local resolved = escapeArgs(args)
		-- start-R02: the level's gift lands on the level-up card (UI/LevelUpCard) instead of its own toast
		if type(key) == "string" and LevelUpCard.absorb(key, resolved) then
			return
		end
		local info = if type(key) == "string" and Locale.has(key .. ".info")
			then Text.now(key .. ".info", resolved)
			else nil
		Toast.push(Text.now(key, resolved), safeKind, nil, info)
		local sound = if type(key) == "string" then Sfx.TOAST_EVENTS[key] else nil
		if sound then
			Sounds.play(sound) -- audit R01 P2: "gathered" (gather.got)
		end
	end)
	Net.On("SystemMessage", function(key: string, args: any)
		NotificationController.System(Text.now(key, escapeArgs(args)))
	end)
	-- Server-wide announcements (legendary drops, +7..+9 upgrades): golden banner + system chat; a mythic drop
	-- (loot.announceMythic*, S30) gets the stronger red banner; S129: so do the Blood Moon announcements (bloodmoon.*);
	-- owner 2026-10-20: the world boss's (worldboss.*) are red and stay 15 s (Logic/NoticeQueue.bannerTone, SECONDS).
	Net.On("Announce", function(key: string, args: any)
		if type(key) ~= "string" then
			return
		end
		local text = Text.now(key, escapeArgs(args))
		-- UI plan phase 2 (Studio 2026-10-31: the same announcement in the banner and in the chat): the banner only
		Announcement.push(text, nil, nil, { key = key, crossServer = string.sub(key, -6) == "Global" })
		-- audit R01 P4: the world's events are kept for the Timers panel's (i) too
		EventLog.add(key, text, os.time())
	end)
end

return NotificationController
