--!strict
-- Action sheet (S29): a titled list of buttons over a dimmed backdrop, e.g. the item menu opened by holding a
-- slot on touch ("Equip / Unequip / Sell ..."). Tapping the backdrop or "Cancel" closes it; an option closes
-- it and then runs.
-- HUD R02 modal (P6, art/zespol/hud/modal "menu przedmiotu przy slocie"): the sheet is the windows' wood family (the
-- navy board in a brass hairline, UI/Wood) and, optionally, stands next to what opened it (`Anchor`, a GuiObject:
-- Logic/Popover.place beside the slot, inside the screen, never over the slot) instead of the screen's centre; an item
-- menu's header shows the item (`ItemId`: its icon) with its name in the rarity's colour (`Rarity`). "Cancel" only on a
-- touch screen (the mouse clicks beside the menu). Rows ButtonHeight on touch, ButtonHeightSmall (40) on PC. A menu
-- opened without the new props looks as before, in the centre.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Button)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemIcon = require(script.Parent.ItemIcon)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local Popover = require(ReplicatedStorage.Shared.Logic.Popover)
local RarityFrame = require(script.Parent.RarityFrame)
local Scale = require(script.Parent.Parent.Scale)
local Theme = require(script.Parent.Parent.Theme)
local Wood = require(script.Parent.Parent.Wood)

local Children, OnEvent, Out = Fusion.Children, Fusion.OnEvent, Fusion.Out

export type Option = {
	label: string,
	variant: ("primary" | "secondary" | "danger")?,
	run: () -> (),
}

export type Props = {
	Title: string,
	Options: { Option },
	CancelText: string,
	Close: () -> (),
	-- HUD R02 (optional):
	Anchor: GuiObject?, -- what opened the menu (a slot): the menu stands beside it
	ItemId: string?, -- an item menu: the item's icon in the header
	Rarity: number?, -- its rarity: the name's colour
}

local WIDTH = 340
local WIDTH_PC = 280
local ICON = 36 -- the header's item icon
local HEADER = 40

local function ActionMenu(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local touch = Fusion.peek(Device.Touch) == true
	local row = if touch then Theme.Size.ButtonHeight else Theme.Size.ButtonHeightSmall
	local width = if touch then WIDTH else WIDTH_PC
	local buttons = {}
	for index, option in props.Options do
		table.insert(
			buttons,
			Button(scope, {
				LayoutOrder = index,
				Text = option.label,
				Variant = (option.variant or "secondary") :: any,
				Size = UDim2.new(1, 0, 0, row),
				TextSize = if touch then nil else Theme.TextSize.Small,
				OnClick = function()
					props.Close()
					option.run()
				end,
			})
		)
	end
	if touch then
		table.insert(
			buttons,
			Button(scope, {
				LayoutOrder = #props.Options + 1,
				Text = props.CancelText,
				Variant = "ghost",
				Size = UDim2.new(1, 0, 0, row),
				OnClick = props.Close,
			})
		)
	end

	local def = if props.ItemId then Items.get(props.ItemId) else nil
	local titleColor = if props.Rarity then RarityFrame.color(props.Rarity) else Theme.Paper.Heading
	local header: Instance = scope:New("Frame")({
		Name = "Header",
		LayoutOrder = 0,
		Size = UDim2.new(1, 0, 0, if def then math.max(HEADER, ICON) else 32),
		BackgroundTransparency = 1,
		[Children] = {
			(if def
				then scope:New("Frame")({
					Name = "Icon",
					AnchorPoint = Vector2.new(0, 0.5),
					Position = UDim2.fromScale(0, 0.5),
					Size = UDim2.fromOffset(ICON, ICON),
					BackgroundColor3 = Theme.Paper.Sunken,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
						scope:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Color = titleColor,
							Thickness = Theme.Stroke.Normal,
						}),
						ItemIcon(
							scope,
							{ Def = def, Size = UDim2.new(1, -6, 1, -6), Position = UDim2.fromOffset(3, 3) }
						),
					},
				})
				else nil) :: any,
			scope:New("TextLabel")({
				Name = "Title",
				Position = UDim2.fromOffset(if def then ICON + 10 else 0, 0),
				Size = UDim2.new(1, if def then -(ICON + 10) else 0, 1, 0),
				BackgroundTransparency = 1,
				Text = props.Title,
				TextWrapped = true,
				FontFace = Theme.Fonts.Display,
				TextSize = if def then Theme.TextSize.Body else Theme.TextSize.Large,
				TextColor3 = titleColor,
				TextXAlignment = if def then Enum.TextXAlignment.Left else Enum.TextXAlignment.Center,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
		},
	})

	-- Beside the anchor (Logic/Popover.place in the layer's virtual pixels), else in the centre.
	local measured = scope:Value(Vector2.zero)
	-- the layer's corner and size (the menu's backdrop covers its layer; GUI space -> the layer, UI/Scale.toLayer)
	local origin = scope:Value(Vector2.zero)
	local area = scope:Value(Vector2.zero)
	local anchor = props.Anchor
	local position = scope:Computed(function(use): UDim2
		local size: Vector2 = use(measured)
		if not anchor or anchor.Parent == nil or size.X <= 0 then
			return UDim2.fromScale(0.5, 0.5)
		end
		local k = Scale.get()
		local at = (anchor.AbsolutePosition - use(origin)) / k
		local extent = anchor.AbsoluteSize / k
		local screen: Vector2 = use(area) / k
		local rect = Popover.place(
			{ left = at.X, top = at.Y, right = at.X + extent.X, bottom = at.Y + extent.Y },
			{ w = size.X / k, h = size.Y / k },
			{ left = 0, top = 0, right = screen.X, bottom = screen.Y },
			{ prefer = "right" }
		)
		return UDim2.fromOffset(rect.left + size.X / k / 2, rect.top + size.Y / k / 2)
	end)

	return scope:New("TextButton")({
		Name = "ActionMenu",
		Size = UDim2.fromScale(1, 1),
		AutoButtonColor = false,
		BackgroundColor3 = Theme.Shade,
		BackgroundTransparency = if anchor then 0.8 else 0.45,
		Text = "",
		ZIndex = 50,
		[OnEvent("Activated")] = props.Close,
		[Out("AbsolutePosition")] = origin,
		[Out("AbsoluteSize")] = area,
		[Children] = {
			scope:New("Frame")({
				Name = "Sheet",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = position,
				Size = UDim2.fromOffset(width, 0),
				AutomaticSize = Enum.AutomaticSize.Y,
				-- HUD R02: the navy board of the windows in a brass hairline (UI/Wood)
				BackgroundColor3 = Theme.Paper.Surface,
				Active = true,
				ZIndex = 51,
				[Out("AbsoluteSize")] = measured,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Size.FrameOuter,
						Color = Wood.Tokens.BrassMid,
					}),
					scope:New("UIPadding")({
						PaddingTop = UDim.new(0, Theme.Padding.Medium),
						PaddingBottom = UDim.new(0, Theme.Padding.Medium),
						PaddingLeft = UDim.new(0, Theme.Padding.Medium),
						PaddingRight = UDim.new(0, Theme.Padding.Medium),
					}),
					scope:New("UIListLayout")({
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, Theme.Padding.Small),
					}),
					header,
					buttons :: any,
				},
			}),
		},
	})
end

return ActionMenu
