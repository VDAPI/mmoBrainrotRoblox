--!strict
-- 2026-12-15 arena_ranking_wdr (audit arena_ranking P2): the crest of an arena tier, drawn from Frames (no picture):
-- Logic/TierCrest's shield in three layers (a dark outline, a light rim, the tier's colour from Data/UiPalette.league)
-- with a shine on top and the tier's bold numeral (Bronze I .. Grandmaster V). Used by the arena window, the Rankings'
-- arena column, the match offer and the "End of season" card. `Tier` nil hides it.
--   TierCrest(scope, { Tier, Height, LayoutOrder?, Position?, AnchorPoint?, ZIndex? }) -> Frame (Height * 0.84 wide)

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Logic = require(ReplicatedStorage.Shared.Logic.TierCrest)
local Theme = require(script.Parent.Parent.Theme)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	Tier: UsedAs<string?>,
	Height: number,
	LayoutOrder: UsedAs<number>?,
	Position: UsedAs<UDim2>?,
	AnchorPoint: UsedAs<Vector2>?,
	ZIndex: number?,
	Name: string?,
}

local INK = Theme.Wood.edge -- the outline and the numeral
local WHITE = Theme.Plain

local function base(tier: string?): Color3
	local hex = if tier then (UiPalette.league :: { [string]: string })[tier] else nil
	return if hex then Theme.tint(hex) else Theme.Paper.TextMuted
end

-- One layer of the shield in one colour (three Frames: the cap, the body and the turned square).
local function shield(scope: Scope, shape: Logic.Shape, color: UsedAs<Color3>, z: number): { Instance }
	return {
		scope:New("Frame")({
			Position = UDim2.fromOffset(shape.cap.x, shape.cap.y),
			Size = UDim2.fromOffset(shape.cap.w, shape.cap.h),
			BackgroundColor3 = color,
			BorderSizePixel = 0,
			ZIndex = z,
			[Children] = { scope:New("UICorner")({ CornerRadius = UDim.new(0, shape.radius) }) },
		}),
		scope:New("Frame")({
			Position = UDim2.fromOffset(shape.body.x, shape.body.y),
			Size = UDim2.fromOffset(shape.body.w, shape.body.h),
			BackgroundColor3 = color,
			BorderSizePixel = 0,
			ZIndex = z,
		}),
		scope:New("Frame")({
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromOffset(shape.point.cx, shape.point.cy),
			Size = UDim2.fromOffset(shape.point.side, shape.point.side),
			Rotation = 45,
			BackgroundColor3 = color,
			BorderSizePixel = 0,
			ZIndex = z,
		}),
	}
end

local function TierCrest(scope: Scope, props: Props): Frame
	local l = Logic.layers(props.Height)
	local z = props.ZIndex or 1
	local fill = scope:Computed(function(use): Color3
		return base(use(props.Tier))
	end)
	local rim = scope:Computed(function(use): Color3
		return Theme.mix(use(fill), WHITE, 0.45)
	end)
	local children: { any } = {}
	for _, part in shield(scope, l.outline, INK, z) do
		table.insert(children, part)
	end
	for _, part in shield(scope, l.rim, rim, z + 1) do
		table.insert(children, part)
	end
	for _, part in shield(scope, l.fill, fill, z + 2) do
		table.insert(children, part)
	end
	-- the shine: the upper part of the fill a little lighter, fading down
	table.insert(
		children,
		scope:New("Frame")({
			Position = UDim2.fromOffset(l.shine.x, l.shine.y),
			Size = UDim2.fromOffset(l.shine.w, l.shine.h),
			BackgroundColor3 = WHITE,
			BackgroundTransparency = 0.55,
			BorderSizePixel = 0,
			ZIndex = z + 3,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = UDim.new(0, l.fill.radius) }),
				scope:New("UIGradient")({
					Rotation = 90,
					Transparency = NumberSequence.new({
						NumberSequenceKeypoint.new(0, 0.2),
						NumberSequenceKeypoint.new(1, 1),
					}),
				}),
			},
		})
	)
	table.insert(
		children,
		scope:New("TextLabel")({
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.44),
			Size = UDim2.fromScale(0.8, 0.5),
			BackgroundTransparency = 1,
			Text = scope:Computed(function(use): string
				local tier = use(props.Tier)
				return if tier then Logic.numeral(tier) else ""
			end),
			FontFace = Theme.Fonts.Display,
			TextScaled = true,
			TextColor3 = INK,
			TextStrokeColor3 = WHITE,
			TextStrokeTransparency = 0.7,
			ZIndex = z + 4,
		})
	)
	return scope:New("Frame")({
		Name = props.Name or "TierCrest",
		LayoutOrder = props.LayoutOrder,
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		Size = UDim2.fromOffset(math.ceil(l.width), props.Height),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(props.Tier) ~= nil
		end),
		[Children] = children,
	}) :: Frame
end

return TierCrest
