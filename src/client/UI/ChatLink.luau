--!strict
-- Items shown in the chat (audit czat R01 P3, owner 2026-12-15: Shift+click on PC, "Show in chat" in the item menu on
-- touch). `show` asks the server (ChatService, ChatShowItem) to show one of the player's own items, by its uid, in the
-- channel the chat writes to; the server checks the item and the channel and sends every listener the item
-- (ChatItemLine). A chat line cannot be clicked, so ChatController keeps the last Config.Chat.linkRecent shown items
-- here for the 🔍 window (Screens/ChatShown) with their full tooltips.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local Config = require(ReplicatedStorage.Shared.Config)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local NetCall = require(script.Parent.NetCall)
local Types = require(ReplicatedStorage.Shared.Types)

export type Shown = { item: Types.ItemInstance, name: string, at: number }

local ChatLink = {}

local scope = Fusion.scoped(Fusion)

-- Newest first, at most Config.Chat.linkRecent.
ChatLink.Recent = scope:Value({} :: { Shown })
-- Opens the 🔍 window (ChatController sets it; Hud/ChatDock's button calls it).
ChatLink.OpenShown = nil :: (() -> ())?
-- os.clock() of the newest shown item (the 🔍 button on touch shows for a while after it).
ChatLink.LastAt = scope:Value(0)

-- The channel the chat writes to, as the server names it: "general", "trade", "party", "guild" or "whisper:<userId>"
-- (the client renames the tabs, so the instance name is not shared).
function ChatLink.targetKey(): string
	local config = TextChatService:FindFirstChildOfClass("ChatInputBarConfiguration")
	local channel = config and config.TargetTextChannel
	if not channel then
		return "general"
	end
	local kind = channel:GetAttribute("VaelthornChannel")
	if kind == "whisper" then
		local a, b = channel:GetAttribute("WhisperA"), channel:GetAttribute("WhisperB")
		local other = if a == Players.LocalPlayer.UserId then b else a
		return if type(other) == "number" then `whisper:{other}` else "general"
	elseif kind == "trade" or kind == "party" or kind == "guild" then
		return kind
	end
	return "general"
end

-- Shows the item `uid` (backpack or worn) in the current channel; the server refuses with a toast.
function ChatLink.show(uid: string)
	local key = ChatLink.targetKey()
	task.spawn(NetCall.invoke, "ChatShowItem", uid, key)
end

function ChatLink.push(entry: Shown)
	local list = { entry }
	for _, old in Fusion.peek(ChatLink.Recent) do
		if #list >= Config.Chat.linkRecent then
			break
		end
		table.insert(list, old)
	end
	ChatLink.Recent:set(list)
	ChatLink.LastAt:set(os.clock())
end

return ChatLink
