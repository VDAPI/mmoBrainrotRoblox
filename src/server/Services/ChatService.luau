--!strict
-- Chat channels (DESIGN §23, S13). Roblox already provides General (RBXGeneral), system lines (RBXSystem)
-- and whispers (/w name, RBXWhisper). This adds the server-wide Trade channel; party (S09) and guild (S12)
-- channels are made by their services. Channel tabs are switched on so every channel is one click away;
-- colours and name prefixes are applied on the client (ChatController). Filtering and flood protection are
-- TextChatService's own.
-- HUD R02 czat (P8): the PC draws its own chat panel (UI/Screens/Hud/ChatPanel) over the same TextChatService
-- channels: TextChannel:SendAsync sends, Roblox filters and delivers, Roblox's report flow sees every line. The
-- server only tells the client whether this user may chat at all (player attribute "ChatAllowed",
-- TextChatService:CanUserChatAsync: Roblox's privacy and age settings), so the panel shows a closed input instead
-- of an input whose lines would never arrive.
-- Audit czat R01 P3 (owner 2026-12-15): ChatShowItem shows one of the player's own items (backpack or worn, by uid) in
-- a channel the player is in ("general", "trade", "party", "guild", "whisper:<userId>"). The line carries no player
-- text: every listener but those who ignore the player gets (channel, userId, character name, item copy) as
-- ChatItemLine and draws "<name> shows: [item]" from the item id (ChatController). One shown item per
-- Config.Chat.linkSeconds per player.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local Config = require(ReplicatedStorage.Shared.Config)
local Log = require(ReplicatedStorage.Shared.Util.Log)
local Net = require(ReplicatedStorage.Shared.Net)
local Social = require(ReplicatedStorage.Shared.Logic.Social)

local log = Log.new("ChatService")

local ChatService = {
	Name = "ChatService",
	Deps = { "PlayerStateService" },
}

local PlayerStateService: any

local trade: TextChannel? = nil

-- Asks Roblox whether this user may chat (privacy settings). Yields; an error leaves the attribute unset (the
-- client then keeps its input, and TextChatService still refuses what it must).
local function checkAllowed(player: Player)
	local ok, allowed = pcall(function(): boolean
		return TextChatService:CanUserChatAsync(player.UserId)
	end)
	if ok and player.Parent == Players then
		player:SetAttribute("ChatAllowed", allowed == true)
	elseif not ok then
		log:warn("could not ask whether %s may chat: %s", player.Name, tostring(allowed))
	end
end

local function join(player: Player)
	task.spawn(checkAllowed, player)
	local channel = trade
	if channel then
		task.spawn(function()
			local ok, err = pcall(function()
				channel:AddUserAsync(player.UserId)
			end)
			if not ok then
				log:warn("could not add %s to the trade channel: %s", player.Name, tostring(err))
			end
		end)
	end
end

-- Shown items (P3) ---------------------------------------------------------------------------------------------------

local lastShown: { [Player]: number } = {}

local function sourceOf(channel: TextChannel, userId: number): TextSource?
	for _, child in channel:GetChildren() do
		if child:IsA("TextSource") and child.UserId == userId then
			return child
		end
	end
	return nil
end

-- The channel named by `key` that `player` is in (and may write to), nil otherwise.
local function channelFor(player: Player, key: string): TextChannel?
	local found: TextChannel? = nil
	if key == "general" then
		local channels = TextChatService:FindFirstChild("TextChannels")
		local channel = channels and channels:FindFirstChild("RBXGeneral")
		found = if channel and channel:IsA("TextChannel") then channel else nil
	else
		local kind, other = string.match(key, "^(%a+):?(%d*)$")
		if kind ~= "trade" and kind ~= "party" and kind ~= "guild" and kind ~= "whisper" then
			return nil
		end
		local otherId = tonumber(other)
		if kind == "whisper" and not otherId then
			return nil
		end
		for _, channel in TextChatService:GetDescendants() do
			if
				channel:IsA("TextChannel")
				and channel:GetAttribute("VaelthornChannel") == kind
				and sourceOf(channel, player.UserId) ~= nil
			then
				if kind ~= "whisper" then
					found = channel
					break
				end
				local a, b = channel:GetAttribute("WhisperA"), channel:GetAttribute("WhisperB")
				local low, high = math.min(player.UserId, otherId :: number), math.max(player.UserId, otherId :: number)
				if a == low and b == high then
					found = channel
					break
				end
			end
		end
	end
	local channel = found
	if not channel then
		return nil
	end
	local source = sourceOf(channel, player.UserId)
	return if source and source.CanSend then channel else nil
end

local function ownItem(player: Player, uid: string): any
	local character = PlayerStateService.GetCharacter(player)
	if not character then
		return nil
	end
	for _, list in { character.inventory, character.equipment } do
		for _, item in list or {} do
			if type(item) == "table" and item.uid == uid then
				return item
			end
		end
	end
	return nil
end

local function copy(value: any): any
	if type(value) ~= "table" then
		return value
	end
	local out = {}
	for k, v in value do
		out[k] = copy(v)
	end
	return out
end

local function showItem(player: Player, uid: string, key: string): (boolean, string?)
	local character = PlayerStateService.GetCharacter(player)
	if not character then
		return false, "error.wrongPhase"
	end
	local now = os.clock()
	if now - (lastShown[player] or -math.huge) < Config.Chat.linkSeconds then
		return false, "chat.link.wait"
	end
	local item = ownItem(player, uid)
	if not item then
		return false, "error.badRequest"
	end
	local channel = channelFor(player, key)
	if not channel then
		return false, "chat.link.noChannel"
	end
	lastShown[player] = now
	local snapshot = copy(item)
	snapshot.uid = `chat:{player.UserId}:{uid}` -- never one of the listener's own items
	for _, child in channel:GetChildren() do
		local listener = if child:IsA("TextSource") then Players:GetPlayerByUserId(child.UserId) else nil
		if listener then
			local social = PlayerStateService.Get(listener, { "account", "social" })
			if not Social.isIgnored(if type(social) == "table" then social else nil, player.UserId) then
				Net.Fire(listener, "ChatItemLine", channel, player.UserId, character.name, snapshot)
			end
		end
	end
	return true, nil
end

function ChatService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
end

function ChatService.Start()
	pcall(function()
		local tabs = TextChatService:FindFirstChildOfClass("ChannelTabsConfiguration")
		if tabs then
			tabs.Enabled = true
		end
	end)
	local channel = Instance.new("TextChannel")
	channel.Name = "⚖ Trade"
	channel:SetAttribute("VaelthornChannel", "trade")
	channel.Parent = TextChatService
	trade = channel
	for _, player in Players:GetPlayers() do
		join(player)
	end
	Players.PlayerAdded:Connect(join)
	Players.PlayerRemoving:Connect(function(player)
		lastShown[player] = nil
	end)
	Net.Handle("ChatShowItem", showItem)
end

return ChatService
