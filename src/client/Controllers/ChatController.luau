--!strict
-- Chat look (DESIGN §23, S13): every line gets its channel colour and label (General, Trade, Party, Guild,
-- Whisper), the speaker's character name instead of the Roblox name, the guild tag and the VIP star
-- (S14, player attribute "Vip"). System lines without their own colour are drawn in gold.
-- Channels: RBXGeneral (server), Trade (ChatService), party (PartyService), guild (GuildService),
-- whispers: S133 private channels per pair by character name (SocialService, "/w <character name>").
-- S17: the tab labels of the trade and party channels are renamed locally to the player's language (the
-- server names are "⚖ Trade" and "VaelthornParty_<id>"); the tab follows TextChannel.Name.
-- The chat frame cosmetics (S123) were removed by the owner on 2026-12-12: no glyphs around names, default bubbles.
-- HUD R02 czat (P8, owner 2026-12-15): on a PC the chat is our own panel (UI/Screens/Hud/ChatPanel) and this
-- controller is its transport, never a transport of its own:
--   * receive: TextChatService.MessageReceived (lines Roblox already filtered and chose to deliver to this user;
--     ignored players are not delivered by SocialService and blanked here) -> ChatPanel.push;
--   * send: TextChannel:SendAsync on the channel the input points at (ChatInputBarConfiguration.TargetTextChannel,
--     which the party, guild and whisper code already set), so Roblox filters, flood-checks and logs every line for
--     its report flow; slash commands go the same way, where TextChatService runs its TextChatCommands (/w, /e,
--     admin) as from its own input bar; Logic/ChatChannels parses channel switches (/g, /p, /t, /s) and /r;
--   * a line Roblox refuses (filter, flood, privacy) comes back as a local system line, the own copy is dropped;
--   * Enter or "/" opens the panel's input on a PC (Roblox's input bar, which owned these keys, is off there:
--     Hud/ChatDock).
-- A touch screen keeps Roblox's window (Hud/ChatDock) with the look below (OnIncomingMessage).
-- Audit czat R01 (owner 2026-12-15; merged with the panel 2026-12-16):
--   P1 commands /o /h /p /g /r /ign (Logic/ChatCommand): TextChatCommands made here for Roblox's input bar (touch;
--      Triggered fires only for the local player); the PC panel reads the channel ones through Logic/ChatChannels and
--      "/ign" through ChatCommand before anything is sent; /ign is the ignore of the player menu (SocialController).
--   P3 shown items: ChatItemLine from ChatService puts "Ala shows: [Name]" in the rarity colour into its channel (the
--      panel takes it as a system line) and keeps the item for the 🔍 window (UI/ChatLink, Screens/ChatShown).
--   P4/P5 Roblox's window, input bar, tabs and speech bubbles take Theme.Iron and the game's font; bubbles dark with
--      warm text, Config.Chat.bubbleMax over a head, Config.Chat.bubbleDistance far; the settings chatBubbles and
--      chatBig (larger text).
--   P6 on a phone the window is see-through and closes after a sent line (its place: Hud/ChatDock).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")
local TextChatService = game:GetService("TextChatService")
local UserInputService = game:GetService("UserInputService")

local ChatChannels = require(ReplicatedStorage.Shared.Logic.ChatChannels)
local ChatCommand = require(ReplicatedStorage.Shared.Logic.ChatCommand)
local ChatLink = require(script.Parent.Parent.UI.ChatLink)
local ChatPanel = require(script.Parent.Parent.UI.Screens.Hud.ChatPanel)
local ChatShown = require(script.Parent.Parent.UI.Screens.ChatShown)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.UI.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemText = require(script.Parent.Parent.UI.ItemText)
local Keybinds = require(script.Parent.Parent.UI.Keybinds)
local Net = require(ReplicatedStorage.Shared.Net)
local State = require(script.Parent.Parent.UI.State)
local Text = require(script.Parent.Parent.UI.Text)
local Theme = require(script.Parent.Parent.UI.Theme)
local Toast = require(script.Parent.Parent.UI.Components.Toast)

local ChatController = {
	Name = "ChatController",
	Deps = { "WindowManager" },
}

type Kind = ChatChannels.Kind

local WindowManager: any = nil
local Registry: any = nil

-- S136: channel colours from Data/UiPalette.chat (contrast-tested on the Roblox chat window)
local COLORS = ChatPanel.COLORS
-- s: an own line still "on its way" after this long is dropped (Roblox never answered for it)
local PENDING_TIMEOUT = 15

local escape = ChatChannels.escape

local lastWhisper: string? = nil -- the name "/r" answers (the last player who whispered to us)
local whisperChannel: TextChannel? = nil -- the last whisper conversation (Tab steps to it)
local localSeq = 0
-- P1: the last whisper channel a line from someone else came in (the target of "/r" typed in Roblox's input bar)
local lastWhisperChannel: TextChannel? = nil

-- Text sizes of Roblox's chat (normal, settings.chatBig).
local TEXT_SIZE = 15
local TEXT_SIZE_BIG = 19

local function kindOf(channel: TextChannel?): Kind?
	if not channel then
		return nil
	end
	return ChatChannels.kindOf(channel.Name, channel:GetAttribute("VaelthornChannel"))
end

local function isIgnored(userId: number): boolean
	local ignored = State.Get({ "account", "social", "ignored" })
	return type(ignored) == "table" and ignored[tostring(userId)] ~= nil
end

-- The character name of a player (the Roblox display name before the character loads).
local function nameOf(player: Player?): string
	if not player then
		return "?"
	end
	local model = player.Character
	local charName = model and model:GetAttribute("CharName")
	return if type(charName) == "string" then charName else player.DisplayName
end

-- The other player of a whisper channel (S133 attributes WhisperA / WhisperB).
local function whisperOther(channel: TextChannel): Player?
	local a, b = channel:GetAttribute("WhisperA"), channel:GetAttribute("WhisperB")
	local other = if a == Players.LocalPlayer.UserId then b else a
	return if type(other) == "number" then Players:GetPlayerByUserId(other) else nil
end

-- The coloured prefix of a player's line: [channel] [tag] ★ Name:
local function prefixOf(kind: Kind?, player: Player?): string
	local model = player and player.Character
	local tag = model and model:GetAttribute("GuildTag")
	local color = COLORS[kind or "general"] or Theme.Iron.Text
	local parts = {}
	if kind and kind ~= "general" then
		table.insert(parts, `<font color="#{color:ToHex()}">[{escape(Text.now(`chat.channel.{kind}`))}]</font>`)
	end
	if type(tag) == "string" and tag ~= "" then
		table.insert(parts, `<font color="#{Theme.Brass.Bright:ToHex()}">[{escape(tag)}]</font>`)
	end
	if player and player:GetAttribute("Vip") == true then
		table.insert(parts, `<font color="#{Theme.Brass.Bright:ToHex()}">★</font>`)
	end
	table.insert(parts, `<font color="#{color:ToHex()}"><b>{escape(nameOf(player))}:</b></font>`)
	return table.concat(parts, " ")
end

-- Roblox's window (a touch screen): the same prefix through OnIncomingMessage.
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
			lastWhisperChannel = message.TextChannel
		end
		properties.PrefixText = prefixOf(kind, Players:GetPlayerByUserId(source.UserId))
	elseif kind == "system" or kind == nil then
		if not string.find(message.Text, "<font", 1, true) then
			properties.Text = `<font color="#{COLORS.system:ToHex()}">{message.Text}</font>`
		end
	end
	return properties
end

local function freshId(prefix: string): string
	localSeq += 1
	return `{prefix}_{localSeq}`
end

-- The panel's line of a message (nil: nothing to show).
local function lineOf(message: TextChatMessage, pending: boolean): ChatChannels.Line?
	local channel = message.TextChannel
	local channelKind = kindOf(channel) or "system"
	local source = message.TextSource
	local id = message.MessageId
	if source then
		if isIgnored(source.UserId) or message.Text == "" then
			return nil
		end
		local player = Players:GetPlayerByUserId(source.UserId)
		local body = ChatChannels.safe(message.Text)
		local prefix: string
		if channelKind == "whisper" and channel then
			local mine = source.UserId == Players.LocalPlayer.UserId
			local other = if mine then whisperOther(channel) else player
			local name = nameOf(other)
			local key = if mine then "chat.whisper.to" else "chat.whisper.from"
			prefix = `<font color="#{COLORS.whisper:ToHex()}"><b>{escape(Text.now(key, { name = name }))}</b></font>`
			if not mine and other then
				lastWhisper = name
				lastWhisperChannel = channel
			end
		else
			prefix = prefixOf(channelKind, player)
		end
		return {
			id = if id ~= "" then id else freshId("out"),
			kind = channelKind,
			channel = if channel then channel.Name else "",
			speaker = nameOf(player),
			userId = source.UserId,
			text = `{prefix} {body}`,
			at = os.clock(),
			system = false,
			pending = pending,
		}
	end
	-- a line without a speaker: this game's own system lines (rich text from our code, never a player's text; a guild
	-- line from another server was filtered by the sender's server, GuildController)
	local text = message.Text
	if text == "" then
		return nil
	end
	if not string.find(text, "<font", 1, true) then
		text = `<font color="#{COLORS.system:ToHex()}"><i>{text}</i></font>`
	end
	return {
		id = if id ~= "" then id else freshId("sys"),
		kind = "system",
		channel = if channel then channel.Name else "RBXSystem",
		speaker = nil,
		userId = nil,
		text = text,
		at = os.clock(),
		system = true,
	}
end

-- Channels and the input's target --------------------------------------------------------------------------------

local function isMember(channel: TextChannel): boolean
	local me = Players.LocalPlayer.UserId
	for _, child in channel:GetChildren() do
		if child:IsA("TextSource") and child.UserId == me then
			return true
		end
	end
	return false
end

local function channels(): { TextChannel }
	local list = {}
	for _, item in TextChatService:GetDescendants() do
		if item:IsA("TextChannel") then
			table.insert(list, item)
		end
	end
	return list
end

local function general(): TextChannel?
	local folder = TextChatService:FindFirstChild("TextChannels")
	local channel = folder and folder:FindFirstChild("RBXGeneral")
	return if channel and channel:IsA("TextChannel") then channel else nil
end

-- The channel of `kind` this player writes in (a whisper: the last conversation).
local function channelFor(kind: Kind): TextChannel?
	if kind == "general" then
		return general()
	end
	if kind == "whisper" then
		local w = whisperChannel
		if w and w.Parent and isMember(w) then
			return w
		end
	end
	for _, channel in channels() do
		if kindOf(channel) == kind and isMember(channel) then
			return channel
		end
	end
	return nil
end

local function inputConfig(): ChatInputBarConfiguration?
	return TextChatService:FindFirstChildOfClass("ChatInputBarConfiguration")
end

-- The model's channel list, kinds and target from the TextChannels as they are now.
local function refresh()
	local present: { [string]: boolean } = {}
	local kinds: { [string]: Kind } = {}
	for _, channel in channels() do
		local kind = kindOf(channel)
		if kind then
			kinds[channel.Name] = kind
			if kind ~= "system" and kind ~= "general" and isMember(channel) then
				present[kind] = true
			end
		end
	end
	ChatPanel.Present:set(present)
	ChatPanel.ChannelKinds:set(kinds)
	local config = inputConfig()
	local target = config and config.TargetTextChannel
	if target and (target.Parent == nil or not isMember(target)) then
		target = nil
	end
	local kind = kindOf(target) or "general"
	if kind == "system" then
		kind = "general"
	end
	if kind == "whisper" and target then
		whisperChannel = target
		local other = whisperOther(target)
		ChatPanel.TargetName:set(if other then nameOf(other) else nil)
	else
		ChatPanel.TargetName:set(nil)
	end
	ChatPanel.Target:set(kind)
end

local function setTarget(kind: Kind)
	local channel = channelFor(kind)
	if not channel then
		ChatPanel.system(Text.now("chat.error.noChannel", { channel = Text.now(`chat.channel.{kind}`) }))
		return
	end
	local config = inputConfig()
	if config then
		config.TargetTextChannel = channel
	end
	refresh()
end

-- Sending ----------------------------------------------------------------------------------------------------------

local STATUS_KEYS: { [string]: string } = {
	TextFilterFailed = "chat.status.filter",
	Floodchecked = "chat.status.flood",
	InvalidPrivacySettings = "chat.status.privacy",
	InvalidTextChannelPermissions = "chat.status.channel",
	MessageTooLong = "chat.status.long",
}

-- Drops an own line that is still on its way after PENDING_TIMEOUT.
local function expire(id: string)
	task.delay(PENDING_TIMEOUT, function()
		for _, line in Fusion.peek(ChatPanel.Lines) do
			if line.id == id and line.pending then
				ChatPanel.remove(id)
				return
			end
		end
	end)
end

local function send(channel: TextChannel, text: string)
	task.spawn(function()
		local ok, result = pcall(function(): TextChatMessage
			return channel:SendAsync(text)
		end)
		if not ok then
			ChatPanel.system(Text.now("chat.status.unknown"))
			return
		end
		local message = result :: TextChatMessage
		local status = message.Status
		if status == Enum.TextChatMessageStatus.Success then
			return
		end
		if status == Enum.TextChatMessageStatus.Sending then
			if message.MessageId ~= "" then
				expire(message.MessageId)
			end
			return
		end
		if message.MessageId ~= "" then
			ChatPanel.remove(message.MessageId)
		end
		ChatPanel.system(Text.now(STATUS_KEYS[status.Name] or "chat.status.unknown"))
	end)
end

local function submit(raw: string)
	if Players.LocalPlayer:GetAttribute("ChatAllowed") == false then
		ChatPanel.system(Text.now("chat.input.disabled"))
		return
	end
	-- audit czat P1: "/ign <name>" (Logic/ChatCommand) is the player menu's ignore, never a sent line
	local own = ChatCommand.parse(raw)
	if own and own.action == "ignore" then
		if own.text == "" then
			ChatPanel.system(Text.now("chat.cmd.ignoreUsage"))
		else
			Registry.Get("SocialController").IgnoreByName(own.text)
		end
		return
	end
	local command = ChatChannels.parse(raw, lastWhisper)
	if command.action == "none" then
		return
	elseif command.action == "switch" then
		setTarget(command.kind)
		return
	elseif command.action == "reply" then
		ChatPanel.system(Text.now("chat.error.noReply"))
		return
	end
	local config = inputConfig()
	local current = config and config.TargetTextChannel
	if current and (current.Parent == nil or kindOf(current) == "system" or not isMember(current)) then
		current = nil
	end
	if command.action == "roblox" then
		-- TextChatService runs its TextChatCommands on this text (/w, /e, admin), as from Roblox's own input bar
		local channel = current or general()
		if channel then
			send(channel, command.text)
		end
		return
	end
	local channel: TextChannel? = nil
	if command.kind then
		channel = channelFor(command.kind)
		if not channel then
			ChatPanel.system(Text.now("chat.error.noChannel", { channel = Text.now(`chat.channel.{command.kind}`) }))
			return
		end
	else
		channel = current or general()
	end
	if channel then
		send(channel, command.text)
	end
end

-- P1: channels ------------------------------------------------------------------------------------------------------

-- The channel of `kind` ("trade", "party", "guild") this player is in.
local function channelOf(kind: string): TextChannel?
	for _, channel in TextChatService:GetDescendants() do
		if channel:IsA("TextChannel") and channel:GetAttribute("VaelthornChannel") == kind and isMember(channel) then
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
		local last = lastWhisperChannel
		channel = if last and last.Parent and isMember(last) then last else nil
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

-- The "[Channel] " label of a line in a channel of `kind` ("" in the general channel).
local function label(kind: string?): string
	if not kind or kind == "general" or kind == "system" then
		return ""
	end
	local color = COLORS[kind] or Theme.Iron.Text
	return `<font color="#{color:ToHex()}">[{Text.now(`chat.channel.{kind}`)}]</font> `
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

-- Roblox's window: tab labels -------------------------------------------------------------------------------------

local TAB_ICONS: { [string]: string } = { trade = "⚖", party = "👥" }

local function relabel(channel: Instance)
	if not channel:IsA("TextChannel") then
		return
	end
	local kind = channel:GetAttribute("VaelthornChannel")
	-- S133: a whisper tab carries the other player's character name
	if kind == "whisper" then
		local player = whisperOther(channel)
		if player then
			pcall(function()
				channel.Name = `✉ {nameOf(player)}`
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

function ChatController.Init(registry)
	Registry = registry
	WindowManager = registry.Get("WindowManager")
	WindowManager.Register({
		id = "chatshown",
		titleKey = "chat.shown.title",
		size = WindowManager.Size("S"), -- HUD R02 merge: was 460 x 420 (main, the shown item)
		build = function(s)
			return ChatShown(s)
		end,
	})
	ChatLink.OpenShown = ChatController.OpenShown
end

function ChatController.OpenShown()
	WindowManager.Open("chatshown")
end

function ChatController.Start()
	TextChatService.OnIncomingMessage = onIncoming

	ChatPanel.SetHandlers({
		Submit = submit,
		SetTarget = setTarget,
	})

	-- the panel's lines: own lines show dimmed while they travel, the delivered copy replaces them (same MessageId)
	TextChatService.SendingMessage:Connect(function(message: TextChatMessage)
		if string.sub(message.Text, 1, 1) == "/" then
			return -- a command: TextChatService handles it, no line
		end
		local line = lineOf(message, true)
		if line then
			ChatPanel.push(line)
		end
	end)
	TextChatService.MessageReceived:Connect(function(message: TextChatMessage)
		local line = lineOf(message, false)
		if line then
			ChatPanel.push(line)
		end
	end)

	-- whether Roblox lets this user chat (ChatService)
	local me = Players.LocalPlayer
	local function allowed()
		ChatPanel.Allowed:set(me:GetAttribute("ChatAllowed") ~= false)
	end
	allowed()
	me:GetAttributeChangedSignal("ChatAllowed"):Connect(allowed)

	-- channels the player is in and the input's target (party, guild and whisper code set TargetTextChannel)
	local queued = false
	local function later()
		if queued then
			return
		end
		queued = true
		task.delay(0.2, function()
			queued = false
			refresh()
		end)
	end
	TextChatService.DescendantAdded:Connect(function(item)
		if item:IsA("TextChannel") or item:IsA("TextSource") then
			later()
		end
		-- Attributes arrive with the instance; wait a frame so the tab is created first.
		if item:IsA("TextChannel") then
			task.defer(relabel, item)
		end
	end)
	TextChatService.DescendantRemoving:Connect(function(item)
		if item:IsA("TextChannel") or item:IsA("TextSource") then
			later()
		end
	end)
	local config = inputConfig()
	if config then
		config:GetPropertyChangedSignal("TargetTextChannel"):Connect(later)
	end
	refresh()

	for _, child in TextChatService:GetDescendants() do
		relabel(child)
	end
	local scope = Fusion.scoped(Fusion)
	scope:Observer(Text.Lang):onChange(function()
		for _, child in TextChatService:GetDescendants() do
			relabel(child)
		end
		later()
	end)

	-- audit czat R01: the game's commands in Roblox's input bar, a phone's window closing after a sent line, the shown
	-- items, the iron look and the chat settings
	makeCommands()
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

	-- Enter or "/" opens the panel's input; Tab (Shift+Tab back) in the input steps the channel
	UserInputService.InputBegan:Connect(function(input: InputObject, processed: boolean)
		if input.UserInputType ~= Enum.UserInputType.Keyboard or not Fusion.peek(ChatPanel.Active) then
			return
		end
		if Fusion.peek(Keybinds.Capturing) ~= nil then
			return
		end
		local key = input.KeyCode
		local typing = UserInputService:GetFocusedTextBox()
		if typing then
			if key == Enum.KeyCode.Tab and typing:FindFirstAncestor("ChatPanel") then
				local back = UserInputService:IsKeyDown(Enum.KeyCode.LeftShift)
					or UserInputService:IsKeyDown(Enum.KeyCode.RightShift)
				local dir = if back then -1 else 1
				setTarget(ChatChannels.cycle(Fusion.peek(ChatPanel.Target) :: any, Fusion.peek(ChatPanel.Present), dir))
			end
			return
		end
		if processed then
			return
		end
		if key == Enum.KeyCode.Return or key == Enum.KeyCode.KeypadEnter then
			-- Enter confirms the area picker while it is open (WorldController)
			if WindowManager and Fusion.peek(WindowManager.IsOpen("areapicker")) then
				return
			end
			ChatPanel.Focus("")
		elseif key == Enum.KeyCode.Slash then
			ChatPanel.Focus("/")
		end
	end)
end

return ChatController
