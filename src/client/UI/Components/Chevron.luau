--!strict
-- HUD R02 kontrolki (art/zespol/hud/kontrolki, "Znaki strzałek"): the one fold arrow of the family A controls. Roblox
-- draws no ▸, so the arrow is the brass chevron of the HUD frames atlas (UiArt.hudFrame("chevron"), drawn pointing
-- right), turned 0° while folded and 90° while open. While the sheet has no uploaded id it falls back to Builder Sans'
-- ▲ turned the same way (90° folded, 180° open), as Section and Hud/PanelHeader drew it before.
--
--   Chevron(scope, { Open = isOpen, Size = 16, Color = Theme.Paper.TextMuted,
--       AnchorPoint = Vector2.new(1, 0.5), Position = UDim2.new(1, -10, 0.5, 0) })

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	Open: UsedAs<boolean>,
	Size: number?, -- the square's side (default 16)
	Color: UsedAs<Color3>?, -- the fallback glyph's colour (the atlas art keeps its brass)
	Transparency: UsedAs<number>?,
	AnchorPoint: Vector2?,
	Position: UsedAs<UDim2>?,
	LayoutOrder: number?,
	Name: string?,
}

local function Chevron(scope: Scope, props: Props): Instance
	local side = props.Size or 16
	local open = props.Open
	local id, region = UiArt.regionArt(UiArt.hudFrame("chevron"))
	if id and region then
		return scope:New("ImageLabel")({
			Name = props.Name or "Chevron",
			LayoutOrder = props.LayoutOrder,
			AnchorPoint = props.AnchorPoint,
			Position = props.Position,
			Size = UDim2.fromOffset(side, side),
			BackgroundTransparency = 1,
			Image = id,
			ImageRectOffset = Vector2.new(region.x, region.y),
			ImageRectSize = Vector2.new(region.w, region.h),
			ImageTransparency = props.Transparency,
			Rotation = scope:Computed(function(use): number
				return if use(open) then 90 else 0
			end),
		})
	end
	return scope:New("TextLabel")({
		Name = props.Name or "Chevron",
		LayoutOrder = props.LayoutOrder,
		AnchorPoint = props.AnchorPoint,
		Position = props.Position,
		Size = UDim2.fromOffset(side, side),
		BackgroundTransparency = 1,
		Text = "▲",
		Rotation = scope:Computed(function(use): number
			return if use(open) then 180 else 90
		end),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = math.max(Theme.TextSize.Tiny, math.floor(side * 0.75)),
		TextColor3 = props.Color or Theme.Paper.TextMuted,
		TextTransparency = props.Transparency,
	})
end

return Chevron
