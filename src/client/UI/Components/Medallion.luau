--!strict
-- HUD R02 hud.cel (P1, P3): the round iron medallion of a target frame and the boss bar: a slate disc in a ring in the
-- rank's colour (iron, gold Elite, purple-stoned Elite II, orange boss, red hostile player, grey over the level cap),
-- the picture inside (a boss portrait, a class emblem; UiArt keys) or, until one is uploaded, the name's initial as a
-- cream crest letter (Components/ArtIcon's glyph), the level on a small plaque hanging on the bottom rim and an
-- optional gem on top (Elite II).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)

local Children = Fusion.Children

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Size: UsedAs<number>, -- the disc's side in px (the ring is drawn on its edge)
	Ring: UsedAs<Color3>,
	Thickness: number?, -- the ring (default 3)
	Key: UsedAs<string?>, -- the picture (Logic/UiArt), nil: the initial only
	Glyph: UsedAs<string>, -- the initial shown until the picture loads
	Level: UsedAs<string?>?, -- the plaque's text ("38"), nil: no plaque
	Gem: UsedAs<Color3?>?, -- a small gem on top (Elite II)
	Glow: UsedAs<Color3?>?, -- a soft outer ring (Elite, a boss in rage)
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	ZIndex: number?,
	Name: string?,
	Visible: UsedAs<boolean>?,
}

local PLAQUE_H = 15
local PLAQUE_PAD = 6

local function Medallion(scope: Scope, props: Props): Instance
	local z = props.ZIndex or 1
	local thickness = props.Thickness or Theme.Stroke.Thick
	local side = scope:Computed(function(use): UDim2
		local n: number = use(props.Size)
		return UDim2.fromOffset(n, n)
	end)
	local glyphSize = scope:Computed(function(use): number
		local n: number = use(props.Size)
		return math.max(Theme.TextSize.Tiny, math.floor(n * 0.42))
	end)
	return scope:New("Frame")({
		Name = props.Name or "Medallion",
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		Size = side,
		BackgroundColor3 = Theme.Iron.Sunken,
		ZIndex = z,
		Visible = props.Visible,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = thickness,
				Color = props.Ring,
			}),
			scope:New("UIGradient")({
				Rotation = 90,
				Color = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.35)),
			}),
			-- the soft outer ring (a second, wider, faint stroke on a disc of the same size)
			scope:New("Frame")({
				Name = "Glow",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.new(1, 2 * thickness + 4, 1, 2 * thickness + 4),
				BackgroundTransparency = 1,
				ZIndex = z,
				Visible = scope:Computed(function(use): boolean
					return props.Glow ~= nil and use(props.Glow :: any) ~= nil
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({
						Thickness = 3,
						Transparency = 0.55,
						Color = scope:Computed(function(use): Color3
							return (if props.Glow ~= nil then use(props.Glow :: any) else nil) or Theme.Glow.Lamp
						end),
					}),
				},
			}),
			ArtIcon(scope, {
				Key = props.Key,
				Glyph = props.Glyph,
				GlyphColor = Theme.Plate.Normal,
				Tint = Theme.Plate.Normal,
				Corner = Theme.Corner.Round,
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.new(1, -2 * thickness, 1, -2 * thickness),
				ZIndex = z + 1,
				Label = {
					FontFace = Theme.Fonts.Display,
					TextSize = glyphSize,
				},
			}),
			scope:New("Frame")({
				Name = "Gem",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0),
				Size = UDim2.fromOffset(10, 10),
				Rotation = 45,
				ZIndex = z + 2,
				BackgroundColor3 = scope:Computed(function(use): Color3
					return (if props.Gem ~= nil then use(props.Gem :: any) else nil) or Theme.Plate.Elite2
				end),
				Visible = scope:Computed(function(use): boolean
					return props.Gem ~= nil and use(props.Gem :: any) ~= nil
				end),
				[Children] = scope:New("UIStroke")({ Color = Theme.Brass.Light, Thickness = 1 }),
			}),
			scope:New("TextLabel")({
				Name = "Level",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 1),
				Size = scope:Computed(function(use): UDim2
					local text = if props.Level ~= nil then use(props.Level :: any) or "" else ""
					local w = TextMeasure.width(use, text, Theme.Fonts.BodyBold, Theme.TextSize.Tiny)
					return UDim2.fromOffset(math.max(24, w + 2 * PLAQUE_PAD), PLAQUE_H)
				end),
				Visible = scope:Computed(function(use): boolean
					local text = if props.Level ~= nil then use(props.Level :: any) else nil
					return text ~= nil and text ~= ""
				end),
				BackgroundColor3 = Theme.Iron.Surface,
				Text = scope:Computed(function(use): string
					return if props.Level ~= nil then use(props.Level :: any) or "" else ""
				end),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Tiny,
				TextColor3 = Theme.Iron.Text,
				ZIndex = z + 2,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 1,
						Color = props.Ring,
					}),
				},
			}),
		},
	})
end

return Medallion
