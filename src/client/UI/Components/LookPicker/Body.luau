--!strict
-- The three sliders under the silhouettes (docs/zespol/kreator/okno/OKNO.md, "Sylwetka"): height, build and the head
-- (Logic/CharacterLook.BODY_SLIDERS). The build moves the width and the depth together; a look saved with other notches
-- keeps them until its slider moves. One drag is one step of "Cofnij".

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local BodyLooks = require(ReplicatedStorage.Shared.Data.BodyLooks)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local LookLayout = require(ReplicatedStorage.Shared.Logic.LookLayout)
local Model = require(script.Parent.Model)
local RectPlace = require(script.Parent.Parent.Parent.RectPlace)
local Slider = require(script.Parent.Parent.Slider)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Model: Model.Model,
	Page: Fusion.StateObject<LookLayout.Page>,
}

local END = 14 -- the knob's half stays on the board

local function Body(scope: Scope, props: Props): { Instance }
	local m = props.Model
	local steps = BodyLooks.BODY_STEPS
	-- the tracks start in one line, after the longest name
	local label = scope:Computed(function(use): number
		local widest = 0
		for _, key in CharacterLook.BODY_SLIDERS do
			local words = Text.get(use, `look.row.body.{key}`)
			widest = math.max(widest, TextMeasure.width(use, words, Theme.Fonts.BodyBold, Theme.TextSize.Small))
		end
		return widest + 22
	end)
	local out: { Instance } = {}
	for i, key in CharacterLook.BODY_SLIDERS do
		local at, extent = RectPlace.new(scope, function(use)
			return use(props.Page).sliders[i]
		end)
		table.insert(
			out,
			scope:New("Frame")({
				Name = `Slider_{key}`,
				Position = at,
				Size = extent,
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("TextLabel")({
						Name = "Label",
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(0, use(label), 1, 0)
						end),
						BackgroundTransparency = 1,
						Text = Text.T(scope, `look.row.body.{key}`),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Label,
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					Slider(scope, {
						Position = scope:Computed(function(use): UDim2
							return UDim2.fromOffset(use(label), 0)
						end),
						Size = scope:Computed(function(use): UDim2
							return UDim2.new(1, -(use(label) + END), 1, 0)
						end),
						Value = scope:Computed(function(use): number
							return CharacterLook.bodySlider(CharacterLook.normalize(use(m.look)).body, key)
						end),
						Min = -steps,
						Max = steps,
						Mid = 0,
						Disabled = m.bodyLocked,
						OnChange = function(value: number)
							local body = CharacterLook.normalize(Fusion.peek(m.look)).body
							m.body(CharacterLook.withBodySlider(body, key, value), key)
						end,
						OnRelease = m.release,
					}),
				},
			})
		)
	end
	return out
end

return Body
