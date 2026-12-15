--!strict
-- Audit lochy-R01 (P2, owner 2026-12-15): a dungeon boss's bad-luck bar: "Bad luck 7/15", a thin bar in the
-- Legendary colour filling towards the certain Legendary, and an (i) with the rule (the details stay under it,
-- docs/UI-ZASADY.md). Used by the reward card and the dungeon window.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Bar = require(script.Parent.Bar)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.InfoTip)
local Rarities = require(ReplicatedStorage.Shared.Data.Rarities)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)

local Children = Fusion.Children

export type Props = {
	Value: Fusion.UsedAs<number>, -- kills without a Legendary
	Max: Fusion.UsedAs<number>, -- the kill that is a certain Legendary
	LayoutOrder: Fusion.UsedAs<number>?,
	Visible: Fusion.UsedAs<boolean>?,
}

local function PityBar(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local legendary = Rarities.get(Rarities.LEGENDARY)
	local label = scope:Computed(function(use): string
		return Text.get(use, "pity.bar", { n = use(props.Value), max = use(props.Max) })
	end)
	local info = scope:Computed(function(use): string
		return Text.get(use, "pity.info", { max = use(props.Max) })
	end)
	return scope:New("Frame")({
		Name = "PityBar",
		LayoutOrder = props.LayoutOrder,
		Visible = props.Visible,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 6),
			}),
			scope:New("TextLabel")({
				LayoutOrder = 1,
				Size = UDim2.new(),
				AutomaticSize = Enum.AutomaticSize.XY,
				BackgroundTransparency = 1,
				Text = label,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
			}),
			Bar(scope, {
				Value = props.Value,
				Max = props.Max,
				Color = legendary.color,
				Size = UDim2.fromOffset(110, 8),
				LayoutOrder = 2,
				Name = "Fill",
			}),
			InfoTip.new(scope, { Text = info, LayoutOrder = 3 }),
		},
	})
end

return PityBar
