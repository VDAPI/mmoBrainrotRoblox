--!strict
-- UI plan phase 1 (owner 2026-10-31; DESIGN §23 "lower left: chat"): the Roblox chat window stood in its default place,
-- the top left corner over the portrait. On PC it moves to the lower left corner (TextChatService
-- ChatWindowConfiguration alignment) and narrows as much as it must to end left of the action bar, measured where both
-- really stand (Logic/HudStack.chatWidthScale). A touch screen keeps Roblox's own place (top left, opened from the top
-- bar): the thumbstick takes the lower left corner there.
-- Owner 2026-11-10 ("things covering each other"; UI plan package A): the place stays (owner 2026-10-31), but on a
-- short PC screen the window, as tall as Roblox makes it, reached the party rows and the NPC bark's slot under them
-- (Logic/HudZones.barkSlot). It shortens as much as it must to keep its top HudStack.CHAT_GAP under that slot, down to
-- half its height (Logic/HudStack.chatHeightScale; Logic/HudZones.chat is the same rule in tests/hudzones.spec). The
-- slot is measured from the action bar, which stands at its zone's bottom (Logic/HudZones `actionBar`).
-- Audit czat R01 (owner 2026-12-15): P6 on a touch screen the open chat stood over the portrait and the health and
-- mana bars; it stands in the middle of the left edge now, CHAT_TOUCH_HEIGHT of Roblox's height, see-through
-- (ChatController). P3 the 🔍 button at the window's top right opens the items last shown in the chat
-- (Screens/ChatShown); it shows once an item was shown, on touch only Config.Chat.linkTouchSeconds after the last one
-- (the chat window is closed there most of the time).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local ChatLink = require(script.Parent.Parent.Parent.ChatLink)
local Config = require(ReplicatedStorage.Shared.Config)
local Device = require(script.Parent.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local IconButton = require(script.Parent.Parent.Parent.Components.IconButton)
local HudSlots = require(script.Parent.Parent.Parent.HudSlots)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local Scale = require(script.Parent.Parent.Parent.Scale)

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
		Icon = "🔍",
		Size = UDim2.fromOffset(SHOWN_BUTTON, SHOWN_BUTTON),
		Position = position,
		Visible = scope:Computed(function(use): boolean
			return #use(ChatLink.Recent) > 0 and (use(Device.Touch) ~= true or use(fresh))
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

-- Keeps the chat window clear of `bar` (the HUD's action bar) for the life of `scope`.
local function ChatDock(scope: Scope, bar: GuiObject)
	local window = TextChatService:FindFirstChildOfClass("ChatWindowConfiguration")
	if not window then
		return -- the legacy chat: nothing to place
	end
	local placeShown = shownButton(scope, bar, window)
	local function fit()
		window.HorizontalAlignment = Enum.HorizontalAlignment.Left
		placeShown()
		if Fusion.peek(Device.Touch) == true then
			window.VerticalAlignment = Enum.VerticalAlignment.Center
			window.WidthScale = 1
			window.HeightScale = CHAT_TOUCH_HEIGHT
			return
		end
		window.VerticalAlignment = Enum.VerticalAlignment.Bottom
		local scale = HudStack.chatWidthScale(
			window.AbsolutePosition.X,
			window.AbsoluteSize.X,
			window.WidthScale,
			bar.AbsolutePosition.X
		)
		if math.abs(scale - window.WidthScale) > 0.01 then
			window.WidthScale = scale
		end
		-- the bark slot's bottom in screen pixels, from the bar's bottom (both in the HUD's layer)
		local zones = Fusion.peek(HudSlots.Zones)
		local bark = zones.bark
		local k = Scale.get()
		if not bark or k <= 0 then
			return
		end
		local ceiling = bar.AbsolutePosition.Y + bar.AbsoluteSize.Y - (zones.actionBar.bottom - bark.bottom) * k
		local height =
			HudStack.chatHeightScale(window.AbsolutePosition.Y, window.AbsoluteSize.Y, window.HeightScale, ceiling)
		if math.abs(height - window.HeightScale) > 0.01 then
			window.HeightScale = height
		end
	end
	for _, item in { bar :: Instance, window :: Instance } do
		for _, property in { "AbsolutePosition", "AbsoluteSize" } do
			table.insert(scope, item:GetPropertyChangedSignal(property):Connect(fit))
		end
	end
	scope:Observer(Device.Touch):onChange(fit)
	scope:Observer(HudSlots.Zones):onChange(fit) -- the party grew or shrank: the bark slot moved
	task.defer(fit)
end

return ChatDock
