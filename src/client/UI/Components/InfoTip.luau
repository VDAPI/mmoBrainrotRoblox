--!strict
-- Shared "i" info button (2026-10-21, owner: too many detailed descriptions make the game hard to read). A window shows
-- one short line and puts the long text (rules, formulas, sources, lore) behind a small round "i" next to it.
-- PC: pointing at the "i" shows the popover, a click pins it (a second click or a click outside closes it). Touch: a
-- tap toggles it, a tap outside closes it. The touch target is at least Theme.Size.MinTouch, the drawn circle stays
-- small. The popover is one panel for the whole game in the Tooltip layer (InfoTip.mount from UIController), so a
-- ScrollingFrame never clips it. Text and title may be rich text and Fusion states (they update while it is open).
-- Owner 2026-11-10 ("things covering each other"), UI package C: the popover stands where Logic/Popover puts it (under
-- the "i", above it without room, beside it after that), inside the safe area 8 from its edges and clear of Roblox's
-- top bar (Tooltip.SafeArea; it could reach under the bar); a text longer than MAX_LINES lines scrolls in it.
--
-- HUD R02 F0b-1 (art/zespol/hud/dymki, one family of popovers): the popover is the navy tooltip panel with a 2 px frame
-- and forged corners (UI/Wood.corners) in brass, or in an item's rarity colour (`Rarity`, Data/Rarities id). A
-- window's title band shows the same popover from a (?) (`Glyph = "?"`, `Ring`: a navy disc in a brass ring).
--
--   InfoTip.new(scope, { Text = Text.T(scope, "craft.info.long"), Title = ..., Surface = "paper", LayoutOrder = 2 })
--
-- Recipe "short line + (i)": docs/JAK-DODAC.md.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Device = require(script.Parent.Parent.Device)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Popover = require(ReplicatedStorage.Shared.Logic.Popover)
local Scale = require(script.Parent.Parent.Scale)
local Theme = require(script.Parent.Parent.Theme)
local TipText = require(ReplicatedStorage.Shared.Logic.TipText)
local Tooltip = require(script.Parent.Tooltip)
local TouchPad = require(script.Parent.TouchPad)
local Wood = require(script.Parent.Parent.Wood)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Text: UsedAs<string>, -- the detailed text (rich text allowed)
	Title: UsedAs<string>?, -- optional bold first line of the popover
	Surface: Theme.SurfaceName?, -- what the "i" stands on: "paper" (default, windows) or "iron" (HUD, tooltips)
	Size: number?, -- drawn diameter on PC in virtual pixels (default 20; touch draws it TOUCH_EXTRA larger)
	LayoutOrder: UsedAs<number>?,
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	Visible: UsedAs<boolean>?,
	ZIndex: number?,
	Name: string?,
	-- HUD R02 (optional):
	Glyph: string?, -- the letter on the disc (default "i"; a window's help "?")
	Ring: boolean?, -- a navy disc in a brass ring with a light letter (a window's title band), not the quiet small one
	Rarity: UsedAs<number?>?, -- the popover's frame and corners in this rarity's colour (Data/Rarities id)
}

local DEFAULT_SIZE = 20
local TOUCH_EXTRA = 6 -- touch draws the circle a little larger
local PC_HIT_EXTRA = 8 -- PC: the pointer area is this much larger than the circle
local MAX_WIDTH = Theme.Size.InfoTipWidth
-- Up to this many lines show at once, a longer text scrolls (a line of Small text with its spacing).
local MAX_LINES = 8
local LINE = Theme.TextSize.Small + 4
local MAX_HEIGHT = MAX_LINES * LINE + 2 * Theme.Padding.Small
local Z = 220 -- above the item tooltip (200) and its details panel (210)

local InfoTip = {}

local moduleScope = Fusion.scoped(Fusion)
local shownText = moduleScope:Value(nil :: string?)
local shownTitle = moduleScope:Value(nil :: string?)
local shownRarity = moduleScope:Value(nil :: number?)
local anchorAt = moduleScope:Value(Vector2.zero) -- virtual top left of the open "i" in the layer
local anchorSize = moduleScope:Value(Vector2.zero)
local owner: GuiObject? = nil
local pinned = false
local layerRoot: GuiObject? = nil
local panel: GuiObject? = nil
local follow: RBXScriptConnection? = nil

local function place(object: GuiObject)
	local root = layerRoot
	anchorAt:set(
		if root then Scale.toLayer(object.AbsolutePosition, root) else Scale.toVirtual(object.AbsolutePosition)
	)
	anchorSize:set(Scale.toVirtual(object.AbsoluteSize))
end

local function close()
	owner = nil
	pinned = false
	if follow then
		follow:Disconnect()
		follow = nil
	end
	shownText:set(nil)
	shownTitle:set(nil)
	shownRarity:set(nil)
end

-- Closes whatever popover is open (e.g. a window that hides its content).
function InfoTip.close()
	close()
end

-- True while the popover belongs to `object` (the hit area of an InfoTip).
function InfoTip.isOpen(object: GuiObject): boolean
	return owner == object
end

local function open(object: GuiObject, text: string, title: string?, pin: boolean, rarity: number?)
	if owner ~= object then
		close()
		owner = object
		-- the popover follows its "i" while the list under it scrolls
		follow = object:GetPropertyChangedSignal("AbsolutePosition"):Connect(function()
			if owner == object then
				place(object)
			end
		end)
	end
	pinned = pin
	place(object)
	shownTitle:set(if title ~= "" then title else nil)
	shownRarity:set(rarity)
	shownText:set(text)
end

-- The "i" itself: a frame of the drawn size (fits a row of text) with a larger transparent hit area centred on it.
function InfoTip.new(scope: Scope, props: Props): Instance
	local text = scope:Computed(function(use): string
		return use(props.Text)
	end)
	local title = scope:Computed(function(use): string
		return if props.Title then use(props.Title) else ""
	end)
	local rarityProp = props.Rarity
	local function rarityNow(): number?
		return if rarityProp ~= nil then Fusion.peek(rarityProp) else nil
	end
	local hovered = scope:Value(false)
	local isOpen = scope:Value(false)
	local size = props.Size or DEFAULT_SIZE
	local drawn = scope:Computed(function(use): number
		return if use(Device.Touch) then size + TOUCH_EXTRA else size
	end)
	-- UI review 2 (2026-12-27): a quiet navy disc with a thin brass line and a brass letter; the full brass disc drew the
	-- eye before the text it explains (up to eight of them in one window)
	-- HUD R02: `Ring` = a thicker brass ring with a light letter (the (?) of a window's title band)
	local ring = props.Ring == true
	local base = Wood.Tokens.Plaque
	local letter = if ring then Wood.Tokens.PlaqueText else Theme.Brass.Bright

	local hit: GuiObject
	hit = scope:New("TextButton")({
		Name = "Hit",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = scope:Computed(function(use): UDim2
			local d = use(drawn)
			local side = if use(Device.Touch) then math.max(TouchPad.side(use), d) else d + PC_HIT_EXTRA
			return UDim2.fromOffset(side, side)
		end),
		BackgroundTransparency = 1,
		Text = "",
		AutoButtonColor = false,
		ZIndex = (props.ZIndex or 1) + 1,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
			if UserInputService.MouseEnabled and not Fusion.peek(Device.Touch) and not (pinned and owner == hit) then
				open(hit, Fusion.peek(text), Fusion.peek(title), false, rarityNow())
			end
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
			if owner == hit and not pinned then
				close()
			end
		end,
		[OnEvent("Activated")] = function()
			if owner == hit and pinned then
				close()
			else
				open(hit, Fusion.peek(text), Fusion.peek(title), true, rarityNow())
			end
		end,
	}) :: any

	-- The open state of this "i" (drawn darker while its popover is open).
	local function sync()
		isOpen:set(owner == hit)
	end
	scope:Observer(shownText):onChange(sync)
	-- A text / title state that changes while the popover is open updates it.
	scope:Observer(text):onChange(function()
		if owner == hit then
			shownText:set(Fusion.peek(text))
		end
	end)
	scope:Observer(title):onChange(function()
		if owner == hit then
			local value = Fusion.peek(title)
			shownTitle:set(if value ~= "" then value else nil)
		end
	end)
	table.insert(scope, function()
		if owner == hit then
			close()
		end
	end)

	return scope:New("Frame")({
		Name = props.Name or "InfoTip",
		LayoutOrder = props.LayoutOrder,
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		Visible = props.Visible,
		ZIndex = props.ZIndex,
		Size = scope:Computed(function(use): UDim2
			local d = use(drawn)
			return UDim2.fromOffset(d, d)
		end),
		BackgroundColor3 = scope:Computed(function(use): Color3
			if use(isOpen) then
				return Theme.mix(base, Theme.Brass.Frame, 0.45)
			elseif use(hovered) then
				return Theme.mix(base, Theme.Brass.Frame, 0.25)
			end
			return base
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = if ring then Theme.Stroke.Normal else Theme.Stroke.Thin,
				Color = Wood.Tokens.BrassMid,
				Transparency = if ring then 0 else 0.3,
			}),
			scope:New("TextLabel")({
				Name = "Letter",
				BackgroundTransparency = 1,
				Size = UDim2.fromScale(1, 1),
				Text = props.Glyph or "i",
				FontFace = Theme.Fonts.Display,
				TextSize = scope:Computed(function(use): number
					if ring then
						return if use(Device.Touch) then Theme.TextSize.Large else Theme.TextSize.Body
					end
					return if use(Device.Touch) then Theme.TextSize.Body else Theme.TextSize.Small
				end),
				TextColor3 = letter,
				ZIndex = props.ZIndex,
			}),
			hit,
		},
	})
end

-- Builds the popover inside `parent` (the Tooltip layer root, UIController) and closes it on a tap / click outside.
function InfoTip.mount(scope: Scope, parent: Instance)
	layerRoot = if parent:IsA("GuiObject") then parent else nil
	local textSize = scope:Value(Vector2.zero)
	-- the text's own size, the box's (at most MAX_HEIGHT, the rest scrolls) in virtual pixels
	local own = scope:Computed(function(use): Vector2
		return use(textSize) / use(Scale.Value)
	end)
	local boxSize = scope:Computed(function(use): Vector2
		local size = use(own)
		return Vector2.new(size.X, math.min(size.Y, MAX_HEIGHT))
	end)
	local shown = scope:Computed(function(use): string
		local body = TipText.safeRich(use(shownText) or "")
		local heading = use(shownTitle)
		if heading then
			return `<font color="{Theme.hex(Theme.Iron.Heading)}"><b>{TipText.safeRich(heading)}</b></font>\n{body}`
		end
		return body
	end)
	local function padding(): Instance
		return scope:New("UIPadding")({
			PaddingTop = UDim.new(0, Theme.Padding.Small),
			PaddingBottom = UDim.new(0, Theme.Padding.Small),
			PaddingLeft = UDim.new(0, 12),
			PaddingRight = UDim.new(0, 12),
		})
	end
	-- Owner 2026-12-08 (POPRAWKI1 #3, the text ran down letter by letter in a sliver): a wrapped label with automatic
	-- width inside the ScrollingFrame wrapped at the canvas width, 0, and the box took its width from that label. The
	-- text is measured by an invisible twin in the layer itself (the whole screen wide, capped at MAX_WIDTH), and the
	-- label in the box gets the measured size outright.
	scope:New("TextLabel")({
		Name = "InfoTipMeasure",
		Parent = parent,
		BackgroundTransparency = 1,
		TextTransparency = 1,
		Position = UDim2.fromOffset(-4000, -4000),
		AutomaticSize = Enum.AutomaticSize.XY,
		Size = UDim2.fromOffset(0, 0),
		Text = shown,
		RichText = true,
		TextWrapped = true,
		TextXAlignment = Enum.TextXAlignment.Left,
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = Theme.TextSize.Small,
		Interactable = false,
		[Out("AbsoluteSize")] = textSize,
		[Children] = {
			padding(),
			scope:New("UISizeConstraint")({ MaxSize = Vector2.new(MAX_WIDTH, math.huge) }),
		},
	})
	local boxPosition = scope:Computed(function(use): UDim2
		local at: Vector2 = use(anchorAt)
		local size: Vector2 = use(anchorSize)
		local fit = use(boxSize)
		local rect = Popover.place(
			{ left = at.X, top = at.Y, right = at.X + size.X, bottom = at.Y + size.Y },
			{ w = fit.X, h = fit.Y },
			use(Tooltip.SafeArea)
		)
		return UDim2.fromOffset(rect.left, rect.top)
	end)
	local visible = scope:Computed(function(use): boolean
		return use(shownText) ~= nil
	end)
	-- HUD R02: the frame in brass, or in the rarity's colour of the item it explains
	local frameColor = scope:Computed(function(use): Color3
		local rarity = use(shownRarity)
		return if rarity then Theme.tint(Rarities.get(rarity).hex) else Wood.Tokens.BrassMid
	end)
	local box = scope:New("ScrollingFrame")({
		Name = "InfoTip",
		Parent = parent,
		ZIndex = Z,
		Visible = visible,
		Size = scope:Computed(function(use): UDim2
			local size = use(boxSize)
			return UDim2.fromOffset(size.X, size.Y)
		end),
		Position = boxPosition,
		CanvasSize = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(0, use(own).Y)
		end),
		ScrollingDirection = Enum.ScrollingDirection.Y,
		ScrollBarThickness = 4,
		ScrollBarImageColor3 = Theme.Iron.TextMuted,
		BorderSizePixel = 0,
		-- HUD R02: one family of popovers, the navy of the item tooltip (Theme.ItemTip)
		BackgroundColor3 = Theme.ItemTip.Surface,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = frameColor,
				Thickness = Theme.Stroke.Normal,
			}),
			scope:New("TextLabel")({
				Name = "Text",
				BackgroundTransparency = 1,
				Size = scope:Computed(function(use): UDim2
					local size = use(own)
					return UDim2.fromOffset(size.X, size.Y)
				end),
				Text = shown,
				RichText = true,
				TextWrapped = true,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextYAlignment = Enum.TextYAlignment.Top,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Iron.Text,
				ZIndex = Z,
				[Children] = padding(),
			}),
		},
	}) :: ScrollingFrame
	-- the forged corners over the box (a sibling: the scrolling box would clip them)
	scope:New("Frame")({
		Name = "InfoTipCorners",
		Parent = parent,
		BackgroundTransparency = 1,
		Interactable = false,
		ZIndex = Z + 1,
		Visible = visible,
		Position = boxPosition,
		Size = scope:Computed(function(use): UDim2
			local size = use(boxSize)
			return UDim2.fromOffset(size.X, size.Y)
		end),
		[Children] = Wood.corners(scope, { Color = frameColor, ZIndex = Z + 1 }),
	})
	-- every new text starts at its top
	scope:Observer(shownText):onChange(function()
		box.CanvasPosition = Vector2.zero
	end)
	panel = box

	-- A tap / click anywhere but the popover and its "i" closes a pinned popover (deferred: a tap on another "i" opens
	-- that one on release).
	table.insert(
		scope,
		UserInputService.InputBegan:Connect(function(input: InputObject)
			local kind = input.UserInputType
			if kind ~= Enum.UserInputType.MouseButton1 and kind ~= Enum.UserInputType.Touch then
				return
			end
			local current = owner
			if not current or not pinned then
				return
			end
			local point = Vector2.new(input.Position.X, input.Position.Y)
			task.defer(function()
				if owner ~= current then
					return
				end
				local playerGui = Players.LocalPlayer:FindFirstChildOfClass("PlayerGui")
				if not playerGui then
					return
				end
				for _, object in playerGui:GetGuiObjectsAtPosition(point.X, point.Y) do
					if object == current or object == panel or (panel and object:IsDescendantOf(panel)) then
						return
					end
				end
				close()
			end)
		end)
	)
	table.insert(scope, close)
end

return InfoTip
