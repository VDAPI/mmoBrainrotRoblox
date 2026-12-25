--!strict
-- Two words in one pill, the picked half lit (the look windows, docs/zespol/kreator/okno/OKNO.md: "Strój gry | Mój
-- awatar", "Mężczyzna | Kobieta"). Each half is as wide as the longer word and its touch target as high as `Size`; the
-- drawn pill is lower and stands in the middle of it. The caller changes `Second` in OnPick.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Text = require(script.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Name: string,
	Options: { { name: string, key: string } }, -- two: the instance's name, the Locale key
	Second: UsedAs<boolean>, -- the second one is picked
	OnPick: (second: boolean) -> (),
	Position: UsedAs<UDim2>?,
	Size: Fusion.StateObject<UDim2>?, -- in pixels; nil: `Height` high and as wide as the words
	Height: UsedAs<number>?,
	Pad: UsedAs<number>?, -- beside a word, both sides together
	LayoutOrder: number?,
	ZIndex: number?,
}

local PILL, LIT = 36, 30
local PAD = 38

local function PillSwitch(scope: Scope, props: Props): Instance
	local z = props.ZIndex or 1
	local words = scope:Computed(function(use): number
		local widest = 0
		for _, option in props.Options do
			local text = Text.get(use, option.key)
			widest = math.max(widest, TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Small))
		end
		return math.ceil(widest) + (if props.Pad ~= nil then use(props.Pad) else PAD)
	end)
	local given = props.Size
	local half = scope:Computed(function(use): number
		return if given then math.min(use(words), math.floor(use(given).X.Offset / 2)) else use(words)
	end)
	local halves: { Instance } = {}
	for i, option in props.Options do
		local lit = scope:Computed(function(use): boolean
			return use(props.Second) == (i == 2)
		end)
		table.insert(
			halves,
			scope:New("TextButton")({
				Name = option.name,
				AnchorPoint = Vector2.new(if i == 1 then 1 else 0, 0),
				Position = UDim2.fromScale(0.5, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(0, use(half), 1, 0)
				end),
				BackgroundTransparency = 1,
				Text = "",
				ZIndex = z + 1,
				[OnEvent("Activated")] = function()
					props.OnPick(i == 2)
				end,
				[Children] = {
					scope:New("TextLabel")({
						Name = "Label",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.new(1, -6, 0, LIT),
						BackgroundColor3 = Theme.mix(Theme.Paper.Raised, Theme.Paper.Border, 0.3),
						BackgroundTransparency = scope:Computed(function(use): number
							return if use(lit) then 0 else 1
						end),
						Text = Text.T(scope, option.key),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = scope:Computed(function(use): Color3
							return if use(lit) then Theme.Paper.Heading else Theme.Paper.TextMuted
						end),
						TextTruncate = Enum.TextTruncate.AtEnd,
						ZIndex = z + 1,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
							scope:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Color = Theme.Accent.Top,
								Transparency = scope:Computed(function(use): number
									return if use(lit) then 0.4 else 1
								end),
							}),
						},
					}),
				},
			})
		)
	end
	return scope:New("Frame")({
		Name = props.Name,
		LayoutOrder = props.LayoutOrder,
		Position = props.Position,
		Size = given or scope:Computed(function(use): UDim2
			return UDim2.fromOffset(2 * use(half), if props.Height ~= nil then use(props.Height) else PILL)
		end),
		BackgroundTransparency = 1,
		ZIndex = z,
		[Children] = {
			scope:New("Frame")({
				Name = "Groove",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(2 * use(half), PILL)
				end),
				BackgroundColor3 = Theme.Paper.Sunken,
				ZIndex = z,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({ Color = Theme.Paper.Rule }),
				},
			}),
			halves :: any,
		},
	})
end

return PillSwitch
