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

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local Log = require(ReplicatedStorage.Shared.Util.Log)

local log = Log.new("ChatService")

local ChatService = {
	Name = "ChatService",
}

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
end

return ChatService
