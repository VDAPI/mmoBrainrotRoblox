--!strict
-- Where Roblox's chat window stands (TextChatService ChatWindowConfiguration, ChatInputBarConfiguration,
-- ChannelTabsConfiguration).
-- UI plan phase 1 (owner 2026-10-31) and package A (owner 2026-11-10) moved Roblox's window to the lower left corner of
-- a PC, narrowed to the action bar and shortened under the bark slot (Logic/HudStack.chatWidthScale,
-- chatHeightScale; Logic/HudZones.chat keeps that estimate as zone place `chatEstimate`).
-- HUD R02 czat (P8, owner 2026-12-15): a PC draws our own chat panel at that place (Hud/ChatPanel), so Roblox's
-- window, input bar and tabs are off there (the bubbles over heads stay); TextChatService still carries, filters and
-- logs every line. A touch screen keeps Roblox's window in Roblox's own place (top left, opened from the top bar): the
-- thumbstick takes the lower left corner there. The switch follows Device.Touch both ways (a tablet with a keyboard).
-- Another script that turns Roblox's window back on while the panel shows (a server's ChannelTabsConfiguration) is
-- turned off again on a PC. A film (FilmController) turns the configurations off and back to these values. When the
-- HUD goes away (the character select) Roblox's window comes back.
-- HUD R02 uklad-2 removed Logic/HudStack.chatWidthScale / chatHeightScale (no Roblox window on a PC to size); the
-- panel's room is HudZones' `chat` zone.
-- Audit czat R01 (owner 2026-12-15): P6 on a touch screen the open chat stood over the portrait and the health and
-- mana bars; it stands in the middle of the left edge now, CHAT_TOUCH_HEIGHT of Roblox's height, see-through
-- (ChatController). P3 the 🔍 button at the window's top right opens the items last shown in the chat
-- (Screens/ChatShown); on touch it shows Config.Chat.linkTouchSeconds after the last one (the window is closed there
-- most of the time).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local ChatLink = require(script.Parent.Parent.Parent.ChatLink)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local IconButton = require(script.Parent.Parent.Parent.Components.IconButton)
local Scale = require(script.Parent.Parent.Parent.Scale)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

type Scope = Fusion.Scope<typeof(Fusion)>

local CHAT_TOUCH_HEIGHT = 0.55
local SHOWN_BUTTON = 44 -- px, the touch minimum
local SHOWN_GAP = 6

-- The 🔍 button by the chat window, parented to the HUD layer's Root once `bar` is in it.
local function shownButton(scope: Scope, bar: GuiObject, window: ChatWindowConfiguration): () -> ()
	local fresh = scope:Value(false) -- touch: an item was shown less than linkTouchSeconds ago
	scope:Observer(ChatLink.LastAt):onChange(function()
		fresh:set(true)
		local at = Fusion.peek(ChatLink.LastAt)
		task.delay(Config.Chat.linkTouchSeconds, function()
			if Fusion.peek(ChatLink.LastAt) == at then
				fresh:set(false)
			end
		end)
	end)
	local position = scope:Value(UDim2.new())
	local button = IconButton(scope, {
		Name = "ChatShown",
		Icon = "⊙",
		ArtKey = UiArt.hudIcon("search"), -- R02b: no colour emoji
		Size = UDim2.fromOffset(SHOWN_BUTTON, SHOWN_BUTTON),
		Position = position,
		Visible = scope:Computed(function(use): boolean
			-- merge 2026-12-16: touch only (a PC has the panel, Roblox's window is off there)
			return #use(ChatLink.Recent) > 0 and use(Device.Touch) == true and use(fresh)
		end),
		OnClick = function()
			local open = ChatLink.OpenShown
			if open then
				open()
			end
		end,
	})
	local function root(): GuiObject?
		local node: Instance? = bar.Parent
		while node do
			if node.Name == "Root" and node:IsA("GuiObject") then
				return node
			end
			node = node.Parent
		end
		return nil
	end
	return function()
		local layer = root()
		if not layer then
			return
		end
		if button.Parent ~= layer then
			button.Parent = layer
		end
		local corner = Vector2.new(window.AbsolutePosition.X + window.AbsoluteSize.X, window.AbsolutePosition.Y)
		local at = Scale.toLayer(corner, layer)
		position:set(UDim2.fromOffset(math.floor(at.X + SHOWN_GAP), math.floor(at.Y)))
	end
end

local CLASSES = { "ChatWindowConfiguration", "ChatInputBarConfiguration", "ChannelTabsConfiguration" }

local function configs(): { any }
	local list = {}
	for _, className in CLASSES do
		local config = TextChatService:FindFirstChildOfClass(className)
		if config then
			table.insert(list, config)
		end
	end
	return list
end

-- Turns Roblox's chat window on (touch) or off (PC, our panel) for the life of `scope`. `bar` (the HUD's action bar)
-- finds the HUD layer for the 🔍 button; the panel stands at its zone place by itself.
local function ChatDock(scope: Scope, bar: GuiObject)
	local alive = true
	local window0 = TextChatService:FindFirstChildOfClass("ChatWindowConfiguration")
	local placeShown = if window0 then shownButton(scope, bar, window0) else nil
	if window0 and placeShown then
		for _, property in { "AbsolutePosition", "AbsoluteSize" } do
			table.insert(scope, window0:GetPropertyChangedSignal(property):Connect(placeShown))
		end
	end
	local function touch(): boolean
		return Fusion.peek(Device.Touch) == true
	end
	local function apply()
		local on = touch()
		for _, config in configs() do
			pcall(function()
				config.Enabled = on
			end)
		end
		local window = TextChatService:FindFirstChildOfClass("ChatWindowConfiguration")
		if on and window then
			window.HorizontalAlignment = Enum.HorizontalAlignment.Left
			window.VerticalAlignment = Enum.VerticalAlignment.Center
			window.WidthScale = 1
			window.HeightScale = CHAT_TOUCH_HEIGHT
		end
		if placeShown then
			task.defer(placeShown)
		end
	end
	for _, config in configs() do
		table.insert(
			scope,
			config:GetPropertyChangedSignal("Enabled"):Connect(function()
				-- on a PC Roblox's window stays off (our panel shows); on touch nothing is forced back on
				if alive and not touch() and config.Enabled == true then
					config.Enabled = false
				end
			end)
		)
	end
	scope:Observer(Device.Touch):onChange(apply)
	apply()
	table.insert(scope, function()
		alive = false
		for _, config in configs() do
			pcall(function()
				config.Enabled = true
			end)
		end
	end)
end

return ChatDock
