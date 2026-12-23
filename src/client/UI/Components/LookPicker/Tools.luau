--!strict
-- "Losuj" and "Cofnij" over the bottom of the preview, at its left (docs/zespol/kreator/okno/OKNO.md): a random free
-- look (Logic/CharacterLook.random) and up to 20 steps back. The attack and the half turn at the right end are the
-- preview's own (Components/LookPreview).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Button)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Model = require(script.Parent.Model)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Model: Model.Model,
	Position: Fusion.UsedAs<UDim2>, -- the tools' row (Logic/LookLayout `tools`)
	Height: Fusion.UsedAs<number>,
	Compact: Fusion.UsedAs<boolean>,
}

local function Tools(scope: Scope, props: Props): Instance
	local m = props.Model
	local function tool(order: number, key: string, onClick: () -> (), disabled: any): Instance
		return Button(scope, {
			Name = key,
			LayoutOrder = order,
			Size = scope:Computed(function(use): UDim2
				local words = TextMeasure.width(use, Text.get(use, key), Theme.Fonts.BodyBold, Theme.TextSize.Small)
				return UDim2.new(0, words + 2 * (if use(props.Compact) then 10 else 16), 1, 0)
			end),
			Variant = "secondary",
			TextSize = Theme.TextSize.Small,
			Text = Text.T(scope, key),
			Disabled = disabled,
			OnClick = onClick,
		})
	end
	return scope:New("Frame")({
		Name = "Tools",
		Position = props.Position,
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(0, use(props.Height))
		end),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		ZIndex = 5,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
			tool(1, "look.random", m.random, nil),
			tool(
				2,
				"look.undo",
				m.undo,
				scope:Computed(function(use): boolean
					return not use(m.canUndo)
				end)
			),
		},
	})
end

return Tools
