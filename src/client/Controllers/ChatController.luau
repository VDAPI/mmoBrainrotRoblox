--!strict
-- Chat look (DESIGN §23, S13): every line gets its channel colour and label (General, Trade, Party, Guild,
-- Whisper), the speaker's character name instead of the Roblox name, the guild tag and the VIP star
-- (S14, player attribute "Vip"). System lines without their own colour are drawn in gold.
-- Channels: RBXGeneral (server), Trade (ChatService), party (PartyService), guild (GuildService),
-- whispers: S133 private channels per pair by character name (SocialService, "/w <character name>").
-- S17: the tab labels of the trade and party channels are renamed locally to the player's language (the
-- server names are "⚖ Trade" and "VaelthornParty_<id>"); the tab follows TextChannel.Name.
-- Audit czat R01 (owner 2026-12-15):
--   P1 commands /o /h /p /g /r /ign (Logic/ChatCommand), made here on the client (Triggered fires only for the local
--      player): with text they send it to that channel (TextChatService filters it) and make it the target, alone they
--      only switch; /r is the last whisper that came in, /ign the ignore of the player menu (SocialController).
--   P3 shown items: ChatItemLine from ChatService puts "Ala shows: [Name]" in the rarity colour into its channel and
--      keeps the item for the 🔍 window (UI/ChatLink, Screens/ChatShown).
--   P4/P5 the chat in the HUD's iron: window, input bar, tabs and speech bubbles take Theme.Iron and the game's
--      font; bubbles dark with warm text, Config.Chat.bubbleMax over a head, Config.Chat.bubbleDistance far; the
--      settings chatBubbles (bubbles on / off) and chatBig (larger text).
--   P6 on a phone the window is see-through and closes after a sent line (its place: Hud/ChatDock).
-- The chat frame cosmetic (S123) is gone (owner 2026-12-12; code removed 2026-12-15).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")
local TextChatService = game:GetService("TextChatService")

local ChatCommand = require(ReplicatedStorage.Shared.Logic.ChatCommand)
local ChatLink = require(script.Parent.Parent.UI.ChatLink)
local ChatShown = require(script.Parent.Parent.UI.Screens.ChatShown)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.UI.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemText = require(script.Parent.Parent.UI.ItemText)
local Net = require(ReplicatedStorage.Shared.Net)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local Toast = require(script.Parent.Parent.UI.Components.Toast)

local ChatController = {
	Name = "ChatController",
	Deps = { "WindowManager" },
}

local Registry: any

-- S136: channel colours from Data/UiPalette.chat (contrast-tested on the chat window, UiPalette.chat.window)
local COLORS: { [string]: Color3 } = {
	general = Theme.Iron.Text,
	trade = Theme.Chat.Trade,
	party = Theme.Chat.Party,
	guild = Theme.Chat.Guild,
	whisper = Theme.Chat.Whisper,
	system = Theme.Brass.Bright,
}

-- Text sizes of the chat (normal, settings.chatBig).
local TEXT_SIZE = 15
local TEXT_SIZE_BIG = 19

local function escape(text: string): string
	return (string.gsub(text, "[<>&]", { ["<"] = "&lt;", [">"] = "&gt;", ["&"] = "&amp;" }))
end

local function kindOf(channel: TextChannel?): string?
	if not channel then
		return nil
	end
	local tagged = channel:GetAttribute("VaelthornChannel")
	if type(tagged) == "string" then
		return tagged
	end
	if channel.Name == "RBXGeneral" then
		return "general"
	elseif channel.Name == "RBXSystem" then
		return "system"
	elseif string.sub(channel.Name, 1, 10) == "RBXWhisper" then
		return "whisper"
	end
	return nil
end

local function isIgnored(userId: number): boolean
	local ignored = State.Get({ "account", "social", "ignored" })
	return type(ignored) == "table" and ignored[tostring(userId)] ~= nil
end

local function nameOf(player: Player?): string
	local model = player and player.Character
	local charName = model and model:GetAttribute("CharName")
	return if type(charName) == "string" then charName else (if player then player.DisplayName else "?")
end

-- The "[Channel] " label of a line in a channel of `kind` ("" in the general channel).
local function label(kind: string?): string
	if not kind or kind == "general" or kind == "system" then
		return ""
	end
	local color = COLORS[kind] or Theme.Iron.Text
	return `<font color="#{color:ToHex()}">[{Text.now(`chat.channel.{kind}`)}]</font> `
end

-- P1: the last whisper channel a line from someone else came in (the target of /r).
local lastWhisper: TextChannel? = nil

local function onIncoming(message: TextChatMessage): TextChatMessageProperties?
	local properties = Instance.new("TextChatMessageProperties")
	local kind = kindOf(message.TextChannel)
	local source = message.TextSource
	-- S133: the server does not deliver lines of an ignored player (SocialService); a line that still arrives is blanked
	if source and isIgnored(source.UserId) then
		properties.Text = ""
		properties.PrefixText = ""
		return properties
	end
	if source then
		if kind == "whisper" and source.UserId ~= Players.LocalPlayer.UserId then
			lastWhisper = message.TextChannel
		end
		local player = Players:GetPlayerByUserId(source.UserId)
		local model = player and player.Character
		local tag = model and model:GetAttribute("GuildTag")
		local color = COLORS[kind or "general"] or Theme.Iron.Text
		local parts = {}
		local channelLabel = label(kind)
		if channelLabel ~= "" then
			table.insert(parts, (string.sub(channelLabel, 1, -2)))
		end
		if type(tag) == "string" and tag ~= "" then
			table.insert(parts, `<font color="#{Theme.Brass.Bright:ToHex()}">[{escape(tag)}]</font>`)
		end
		if player and player:GetAttribute("Vip") == true then
			table.insert(parts, `<font color="#{Theme.Brass.Bright:ToHex()}">★</font>`)
		end
		table.insert(parts, `<font color="#{color:ToHex()}"><b>{escape(nameOf(player))}:</b></font>`)
		properties.PrefixText = table.concat(parts, " ")
	elseif kind == "system" or kind == nil then
		if not string.find(message.Text, "<font", 1, true) then
			properties.Text = `<font color="#{COLORS.system:ToHex()}">{message.Text}</font>`
		end
	end
	return properties
end

local TAB_ICONS: { [string]: string } = { trade = "⚖", party = "👥" }

local function relabel(channel: Instance)
	if not channel:IsA("TextChannel") then
		return
	end
	local kind = channel:GetAttribute("VaelthornChannel")
	-- S133: a whisper tab carries the other player's character name
	if kind == "whisper" then
		local a, b = channel:GetAttribute("WhisperA"), channel:GetAttribute("WhisperB")
		local other = if a == Players.LocalPlayer.UserId then b else a
		local player = if type(other) == "number" then Players:GetPlayerByUserId(other) else nil
		if player then
			local name = nameOf(player)
			pcall(function()
				channel.Name = `✉ {name}`
			end)
		end
		return
	end
	local icon = if type(kind) == "string" then TAB_ICONS[kind] else nil
	if icon then
		pcall(function()
			channel.Name = `{icon} {Text.now(`chat.channel.{kind}`)}`
		end)
	end
end

-- P1: channels ------------------------------------------------------------------------------------------------------

local function hasMe(channel: TextChannel): boolean
	local me = Players.LocalPlayer.UserId
	for _, source in channel:GetChildren() do
		if source:IsA("TextSource") and source.UserId == me then
			return true
		end
	end
	return false
end

local function general(): TextChannel?
	local channels = TextChatService:FindFirstChild("TextChannels")
	local channel = channels and channels:FindFirstChild("RBXGeneral")
	return if channel and channel:IsA("TextChannel") then channel else nil
end

-- The channel of `kind` ("trade", "party", "guild") this player is in.
local function channelOf(kind: string): TextChannel?
	for _, channel in TextChatService:GetDescendants() do
		if channel:IsA("TextChannel") and channel:GetAttribute("VaelthornChannel") == kind and hasMe(channel) then
			return channel
		end
	end
	return nil
end

local MISSING: { [string]: string } = {
	party = "chat.cmd.noParty",
	guild = "chat.cmd.noGuild",
	reply = "chat.cmd.noReply",
	trade = "error.internal",
	general = "error.internal",
}

local function runCommand(message: string)
	local parsed = ChatCommand.parse(message)
	if not parsed then
		return
	end
	if parsed.action == "ignore" then
		if parsed.text == "" then
			Toast.push(Text.now("chat.cmd.ignoreUsage"), "info")
		else
			Registry.Get("SocialController").IgnoreByName(parsed.text)
		end
		return
	end
	local channel: TextChannel? = nil
	if parsed.action == "general" then
		channel = general()
	elseif parsed.action == "reply" then
		local last = lastWhisper
		channel = if last and last.Parent and hasMe(last) then last else nil
	else
		channel = channelOf(parsed.action)
	end
	if not channel then
		Toast.push(Text.now(MISSING[parsed.action] or "error.internal"), "info")
		return
	end
	local target = channel :: TextChannel
	local config = TextChatService:FindFirstChildOfClass("ChatInputBarConfiguration")
	if config then
		config.TargetTextChannel = target
	end
	if parsed.text ~= "" then
		local text = parsed.text
		task.spawn(function()
			pcall(function()
				target:SendAsync(text)
			end)
		end)
	end
end

local function makeCommands()
	for action, aliases in ChatCommand.ALIASES do
		local command = Instance.new("TextChatCommand")
		command.Name = `VaelthornCmd_{action}`
		command.PrimaryAlias = `/{aliases[1]}`
		command.SecondaryAlias = `/{aliases[2]}`
		command.Triggered:Connect(function(source: TextSource, message: string)
			if source.UserId == Players.LocalPlayer.UserId then
				runCommand(message)
			end
		end)
		command.Parent = TextChatService
	end
end

-- P3: shown items ---------------------------------------------------------------------------------------------------

local function onItemLine(channel: any, userId: any, name: any, item: any)
	if typeof(channel) ~= "Instance" or not channel:IsA("TextChannel") then
		return
	end
	if type(userId) ~= "number" or type(name) ~= "string" or type(item) ~= "table" or type(item.id) ~= "string" then
		return
	end
	if isIgnored(userId) then
		return
	end
	local kind = kindOf(channel)
	local color = COLORS[kind or "general"] or Theme.Iron.Text
	local who = `<font color="#{color:ToHex()}"><b>{escape(name)}</b></font>`
	local link = ItemText.chatLink(ItemText.name(item.id, item.up, item.el), item.rarity)
	local ok = pcall(function()
		(channel :: TextChannel):DisplaySystemMessage(
			label(kind) .. Text.now("chat.link.line", { name = who, item = link })
		)
	end)
	if ok then
		ChatLink.push({ item = item, name = name, at = os.clock() })
	end
end

-- P4/P5: the look ---------------------------------------------------------------------------------------------------

local function set(object: Instance?, property: string, value: any)
	if object then
		pcall(function()
			(object :: any)[property] = value
		end)
	end
end

local function applyLook()
	local big = State.Get({ "account", "settings", "chatBig" }) == true
	local size = if big then TEXT_SIZE_BIG else TEXT_SIZE
	local touch = Fusion.peek(Device.Touch) == true
	local window = TextChatService:FindFirstChildOfClass("ChatWindowConfiguration")
	set(window, "BackgroundColor3", Theme.Chat.Window)
	set(window, "BackgroundTransparency", if touch then 0.45 else 0.3)
	set(window, "TextColor3", Theme.Iron.Text)
	set(window, "TextStrokeTransparency", 1)
	set(window, "FontFace", Theme.Fonts.Body)
	set(window, "TextSize", size)
	local input = TextChatService:FindFirstChildOfClass("ChatInputBarConfiguration")
	set(input, "BackgroundColor3", Theme.Iron.Surface)
	set(input, "BackgroundTransparency", 0.15)
	set(input, "TextColor3", Theme.Iron.Text)
	set(input, "PlaceholderColor3", Theme.Iron.TextMuted)
	set(input, "TextStrokeTransparency", 1)
	set(input, "FontFace", Theme.Fonts.Body)
	set(input, "TextSize", size)
	local tabs = TextChatService:FindFirstChildOfClass("ChannelTabsConfiguration")
	set(tabs, "BackgroundColor3", Theme.Iron.Surface)
	set(tabs, "BackgroundTransparency", 0.15)
	set(tabs, "HoverBackgroundColor3", Theme.Iron.Hover)
	set(tabs, "TextColor3", Theme.Iron.TextMuted)
	set(tabs, "SelectedTabTextColor3", Theme.Brass.Bright)
	set(tabs, "TextStrokeTransparency", 1)
	set(tabs, "FontFace", Theme.Fonts.BodyBold)
	set(tabs, "TextSize", size)
	local bubbles = TextChatService:FindFirstChildOfClass("BubbleChatConfiguration")
	set(bubbles, "Enabled", State.Get({ "account", "settings", "chatBubbles" }) ~= false)
	set(bubbles, "BackgroundColor3", Theme.Iron.Surface)
	set(bubbles, "BackgroundTransparency", 0.1)
	set(bubbles, "TextColor3", Theme.Iron.Text)
	set(bubbles, "FontFace", Theme.Fonts.Body)
	set(bubbles, "TextSize", size + 1)
	set(bubbles, "MaxBubbles", Config.Chat.bubbleMax)
	set(bubbles, "MaxDistance", Config.Chat.bubbleDistance)
	set(bubbles, "MinimizeDistance", Config.Chat.bubbleDistance * 0.6)
	set(bubbles, "TailVisible", true)
end

function ChatController.Init(registry)
	Registry = registry
	registry.Get("WindowManager").Register({
		id = "chatshown",
		titleKey = "chat.shown.title",
		size = Vector2.new(460, 420),
		build = function(s)
			return ChatShown(s)
		end,
	})
	ChatLink.OpenShown = ChatController.OpenShown
end

function ChatController.OpenShown()
	Registry.Get("WindowManager").Open("chatshown")
end

function ChatController.Start()
	TextChatService.OnIncomingMessage = onIncoming
	for _, child in TextChatService:GetChildren() do
		relabel(child)
	end
	TextChatService.ChildAdded:Connect(function(child)
		-- Attributes arrive with the instance; wait a frame so the tab is created first.
		task.defer(relabel, child)
	end)
	local scope = Fusion.scoped(Fusion)
	scope:Observer(Text.Lang):onChange(function()
		for _, child in TextChatService:GetChildren() do
			relabel(child)
		end
	end)
	makeCommands()
	-- P6: on a phone the open chat covers the game; it closes after a sent line (SetCore may be refused: then it stays)
	TextChatService.SendingMessage:Connect(function()
		if Fusion.peek(Device.Touch) == true then
			pcall(function()
				StarterGui:SetCore("ChatActive", false)
			end)
		end
	end)
	Net.On("ChatItemLine", onItemLine)
	applyLook()
	scope:Observer(State.Value({ "account", "settings", "chatBubbles" })):onChange(applyLook)
	scope:Observer(State.Value({ "account", "settings", "chatBig" })):onChange(applyLook)
	scope:Observer(Device.Touch):onChange(applyLook)
end

return ChatController
