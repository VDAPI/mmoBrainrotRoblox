--!strict
-- Guilds on the client (DESIGN §19): the guild window (G), the founding window at the Guild Master, and the
-- guild chat. Guild chat is a TextChannel per guild on each server (shown as a chat tab); lines typed in it
-- are also sent to the server (GuildChatSend), which relays them to members on other servers, where they
-- arrive as GuildChatLine and are displayed in the same channel. System lines (joined, promoted, upgraded)
-- arrive the same way. Invitations use SocialController's popup.
-- 2026-12-15 (audyt-spolecznosc guild members): the message of the day as a gold line in the guild chat once after
-- entering and after every change (P6); the member menu's actions (whisper, party, the action sheet) and "Show the way"
-- to the Guild Master for the window (P3, window P3); the one-time "join a guild" hint from Config.GuildRecruit.hintLevel
-- for characters without a guild (P8).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local ActionMenu = require(script.Parent.Parent.UI.Components.ActionMenu)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.UI.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GuildBanners = require(ReplicatedStorage.Shared.Data.GuildBanners)
local GuildFound = require(script.Parent.Parent.UI.Screens.GuildFound)
local GuildWindow = require(script.Parent.Parent.UI.Screens.GuildWindow)
local Net = require(ReplicatedStorage.Shared.Net)
local NpcWindow = require(script.Parent.Parent.UI.NpcWindow)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local Toast = require(script.Parent.Parent.UI.Components.Toast)

local GuildController = {
	Name = "GuildController",
	Deps = { "WindowManager", "NotificationController", "UIController", "SocialController" },
}

local scope = Fusion.scoped(Fusion)
local WindowManager: any
local NotificationController: any
local UIController: any
local SocialController: any
local Registry: any
local tab = scope:Value("overview")

local function escape(text: string): string
	return (string.gsub(text, "[<>&]", { ["<"] = "&lt;", [">"] = "&gt;", ["&"] = "&amp;" }))
end

local function guildChannel(): TextChannel?
	local id = State.Get({ "character", "guildId" })
	if type(id) ~= "string" then
		return nil
	end
	for _, channel in TextChatService:GetDescendants() do
		if channel:IsA("TextChannel") and channel:GetAttribute("GuildId") == id then
			return channel
		end
	end
	return nil
end

local function tagPrefix(): string
	local tag = State.Get({ "guild", "tag" })
	local banner = State.Get({ "guild", "banner" })
	local emblem = if type(banner) == "table" then GuildBanners.emblem(banner.e).glyph else "" -- S159g
	return if type(tag) == "string" then `[{emblem}{tag}] ` else ""
end

-- Shows a line in the guild channel (falls back to the system channel while it does not exist yet).
local function display(text: string)
	local channel = guildChannel()
	if channel then
		channel:DisplaySystemMessage(text)
	else
		NotificationController.System(text)
	end
end

local function onLine(name: string?, textOrKey: string, args: any)
	if type(textOrKey) ~= "string" then
		return
	end
	if name then
		-- A player's line from another server (already filtered by the sender's server). Audit czat 2026-12-15: like a
		-- line of this server (the [Guild] label and the guild colour, ChatController) and dropped from an ignored player.
		local from = if type(args) == "table" then tonumber(args.u) else nil
		local ignored = State.Get({ "account", "social", "ignored" })
		if from and type(ignored) == "table" and ignored[tostring(from)] ~= nil then
			return
		end
		local color = Theme.Chat.Guild:ToHex()
		local label = `<font color="#{color}">[{escape(Text.now("chat.channel.guild"))}]</font>`
		display(
			`{label} <font color="#{Theme.Brass.Bright:ToHex()}">{escape(tagPrefix())}</font>`
				.. `<font color="#{color}"><b>{escape(tostring(name))}:</b></font> {escape(textOrKey)}`
		)
	else
		local color = Theme.Brass.Bright:ToHex()
		local text = Text.now(textOrKey, NotificationController.ResolveArgs(args))
		display(`<font color="#{color}">{escape(tagPrefix())}{text}</font>`)
	end
end

-- The action sheet of a member row (Components/ActionMenu on the modal layer).
local sheetScope: any = nil
local function closeSheet()
	local s = sheetScope
	sheetScope = nil
	if s then
		s:doCleanup()
	end
end

local function sheet(title: string, options: { any })
	closeSheet()
	local s = scope:innerScope()
	sheetScope = s
	ActionMenu(s, {
		Title = title,
		Options = options,
		CancelText = Text.now("common.cancel"),
		Close = closeSheet,
	}).Parent =
		UIController.GetLayer("Modals")
end

local actions = {
	Sheet = sheet,
	Whisper = function(userId: number, name: string)
		WindowManager.Close("guild")
		SocialController.Whisper(userId, name)
	end,
	InviteParty = function(userId: number, name: string, here: boolean)
		SocialController.InviteFriendParty(userId, name, here)
	end,
	-- AUD-postac2 (audyt postac-okno P6): a member's profile (online or the last saved state)
	Profile = function(userId: number)
		SocialController.Profile(userId)
	end,
}

-- "Show the way" of the no-guild screen: the golden guide to the Guild Master (NpcController, taken when used: it
-- depends on this controller).
local function guideToGuildmaster()
	WindowManager.Close("guild")
	Registry.Get("NpcController").GuideToNpc("guildmaster")
end

-- P6: the message of the day once after entering (the first guild state) and after every change.
local shownMotd: string? = nil
local function watchMotd()
	local guild = State.Value({ "guild" })
	scope:Observer(guild):onChange(function()
		local g = Fusion.peek(guild)
		if type(g) ~= "table" then
			shownMotd = nil
			return
		end
		local motd = if type(g.motd) == "string" then g.motd else ""
		if motd == shownMotd then
			return
		end
		local first = shownMotd == nil
		shownMotd = motd
		if motd == "" then
			return
		end
		local color = Theme.Brass.Bright:ToHex()
		local key = if first then "guild.motd.chat" else "guild.motd.changed"
		task.defer(function() -- the guild channel joins a moment after the state
			display(`<font color="#{color}">{escape(tagPrefix())}{escape(Text.now(key, { text = motd }))}</font>`)
		end)
	end)
end

-- P8: once per character, from Config.GuildRecruit.hintLevel, while it has no guild.
local function watchHint()
	local level = State.Value({ "character", "level" })
	local hinted = false
	local function check()
		if hinted or State.Get({ "session", "phase" }) ~= "playing" then
			return
		end
		if State.Get({ "character", "guildHint" }) == true or State.Get({ "character", "guildId" }) ~= nil then
			return
		end
		if (tonumber(Fusion.peek(level)) or 0) < Config.GuildRecruit.hintLevel then
			return
		end
		hinted = true
		local key = if Fusion.peek(Device.Touch) == true then "guild.hint.touch" else "guild.hint.pc"
		Toast.push(Text.now(key), "info", 10)
		Net.Send("GuildHintSeen")
	end
	scope:Observer(level):onChange(check)
	scope:Observer(State.Value({ "session", "phase" })):onChange(check)
end

function GuildController.OpenFromNpc()
	WindowManager.Close("npc")
	if State.Get({ "character", "guildId" }) then
		WindowManager.Open("guild")
	else
		WindowManager.Open("guildfound")
	end
end

function GuildController.Init(registry)
	WindowManager = registry.Get("WindowManager")
	NotificationController = registry.Get("NotificationController")
	UIController = registry.Get("UIController")
	SocialController = registry.Get("SocialController")
	Registry = registry
	WindowManager.Register({
		id = "guild",
		titleKey = "window.guild.title",
		size = WindowManager.Size("M"), -- HUD R02: was 940 x 700
		hotkey = Enum.KeyCode.G,
		build = function(s)
			return GuildWindow(s, {
				ShowModal = WindowManager.ShowModal,
				Tab = tab,
				Actions = actions,
				GuideToGuildmaster = guideToGuildmaster,
			})
		end,
	})
	WindowManager.Register({
		id = "guildfound",
		titleKey = "window.guildfound.title",
		size = NpcWindow.SIZE, -- owner 2026-12-07: one size for every NPC window
		build = function(s, close)
			return GuildFound(s, function()
				close()
				tab:set("overview")
				WindowManager.Open("guild")
			end)
		end,
	})
end

function GuildController.Start()
	Net.On("GuildChatLine", onLine)
	watchMotd()
	watchHint()

	-- Chat tabs: one per channel the player is in (general, party, guild).
	pcall(function()
		local tabs = TextChatService:FindFirstChildOfClass("ChannelTabsConfiguration")
		if tabs then
			tabs.Enabled = true
		end
	end)

	-- Relay own guild lines to members on other servers.
	TextChatService.SendingMessage:Connect(function(message: TextChatMessage)
		local channel = message.TextChannel
		if channel and channel:GetAttribute("GuildId") ~= nil and message.Text ~= "" then
			Net.Send("GuildChatSend", message.Text)
		end
	end)

	-- Losing the guild closes the guild channel as the chat target.
	scope:Observer(State.Value({ "character", "guildId" })):onChange(function()
		if State.Get({ "character", "guildId" }) == nil then
			tab:set("overview")
			local config = TextChatService:FindFirstChildOfClass("ChatInputBarConfiguration")
			local target = config and config.TargetTextChannel
			if config and target and target:GetAttribute("GuildId") ~= nil then
				local channels = TextChatService:FindFirstChild("TextChannels")
				local general = channels and channels:FindFirstChild("RBXGeneral")
				config.TargetTextChannel = if general and general:IsA("TextChannel") then general else nil
			end
		end
	end)
end

return GuildController
