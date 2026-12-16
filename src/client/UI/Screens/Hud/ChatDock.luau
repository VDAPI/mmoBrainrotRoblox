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

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)

type Scope = Fusion.Scope<typeof(Fusion)>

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

-- Turns Roblox's chat window on (touch) or off (PC, our panel) for the life of `scope`. `_bar` (the HUD's action bar)
-- stays in the signature: the panel stands at its zone place by itself.
local function ChatDock(scope: Scope, _bar: GuiObject)
	local alive = true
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
			window.VerticalAlignment = Enum.VerticalAlignment.Top
			window.WidthScale = 1
			window.HeightScale = 1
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
