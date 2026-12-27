--!strict
-- An item slot that toggles selection on click (selling, dismantling, picking an item to upgrade / unbind).
-- Shows the normal item visuals and tooltip, plus the selection when selected.
-- R02 (hud.sloty #7, family A): the selection no longer covers the rarity frame: it is ItemSlot's own selected look,
-- the ring OUTSIDE the slot (Theme.RarityFrame.Ring out, RingWidth thick, Theme.Slot.Selected) and a brass check
-- badge in the top-right corner. Grids of these slots keep
-- at least Theme.RarityFrame.Gap between slots and Ring of padding inside a scrolling list.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemSlot = require(script.Parent.ItemSlot)
local RarityGeometry = require(ReplicatedStorage.Shared.Logic.RarityFrame)
local Sounds = require(script.Parent.Parent.Sounds)
local Theme = require(script.Parent.Parent.Theme)
local TooltipModel = require(ReplicatedStorage.Shared.Logic.TooltipModel)
local Types = require(ReplicatedStorage.Shared.Types)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Id: string, -- unique per list, e.g. "sell:5"
	Item: UsedAs<Types.ItemInstance?>,
	Selected: UsedAs<boolean>,
	OnToggle: () -> (),
	Size: number?,
	LayoutOrder: UsedAs<number>?,
	Visible: UsedAs<boolean>?,
	TooltipCtx: (TooltipModel.Ctx | () -> TooltipModel.Ctx?)?, -- see ItemSlot
	IsNew: UsedAs<boolean>?, -- R02: ItemSlot's marks (UI/SlotMarks)
	Better: UsedAs<boolean>?,
}

-- The selected look over a slot `size` px: the ring outside it and the check badge (top-right, over the "new" corner).
local function check(scope: Scope, size: number, visible: UsedAs<boolean>): Instance
	local out = RarityGeometry.ring(size)
	local badge = math.max(16, math.floor(size * 0.3))
	return scope:New("Frame")({
		Name = "Selected",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = visible,
		ZIndex = 6,
		[Children] = {
			scope:New("Frame")({
				Name = "Ring",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.new(1, 2 * out, 1, 2 * out),
				BackgroundTransparency = 1,
				ZIndex = 6,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0, Theme.Corner.Small.Offset + out) }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						BorderStrokePosition = Enum.BorderStrokePosition.Inner,
						Thickness = Theme.RarityFrame.RingWidth,
						Color = Theme.Slot.Selected,
					}),
				},
			}),
			-- a faint warm veil: the slot reads "picked" in a grid of many without hiding the icon
			scope:New("Frame")({
				Name = "Veil",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = Theme.Brass.Bright,
				BackgroundTransparency = 0.82,
				ZIndex = 6,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			}),
			scope:New("TextLabel")({
				Name = "Check",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.new(1, -math.floor(badge / 2) + 3, 0, math.floor(badge / 2) - 3),
				Size = UDim2.fromOffset(badge, badge),
				BackgroundColor3 = Theme.Iron.Surface,
				Text = "✓",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Brass.Bright,
				ZIndex = 7,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIStroke")({ Color = Theme.Brass.Bright, Thickness = 1 }),
				},
			}),
		},
	})
end

local function SelectableSlot(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local size = props.Size or 64
	local slot = ItemSlot(scope, {
		SlotId = `view:{props.Id}`,
		Item = props.Item,
		Size = size,
		LayoutOrder = props.LayoutOrder,
		Visible = props.Visible,
		TooltipCtx = props.TooltipCtx,
		IsNew = props.IsNew,
		Better = props.Better,
	})
	scope:New("TextButton")({
		Name = "Toggle",
		Parent = slot,
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Text = "",
		ZIndex = 10,
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			props.OnToggle()
		end,
		[Children] = check(scope, size, props.Selected),
	})
	return slot
end

return SelectableSlot
