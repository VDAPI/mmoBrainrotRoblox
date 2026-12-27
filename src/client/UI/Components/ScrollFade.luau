--!strict
-- The soft lower edge of a scrolling area (UI review 2, 2026-12-27: a line cut in half at the edge read as a fault):
-- a short fade into the board's colour over the bottom of `scroll`, shown while there is more below.
--
--   ScrollFade(s, scroll, { Color = Theme.Paper.Surface, Position = bottomEdge, Size = width x HEIGHT })

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)

type UsedAs<T> = Fusion.UsedAs<T>

export type Props = {
	Color: Color3, -- the board under the scroll
	Position: UsedAs<UDim2>, -- the scroll's lower left corner, in the shared parent
	Width: UDim, -- without the scroll bar
}

local HEIGHT = 28

local function ScrollFade(scope: Fusion.Scope<typeof(Fusion)>, target: Instance, props: Props): Instance
	local scroll = target :: ScrollingFrame
	local more = scope:Value(false)
	local function read()
		local left = scroll.AbsoluteCanvasSize.Y - scroll.AbsoluteWindowSize.Y - scroll.CanvasPosition.Y
		more:set(left > 6)
	end
	for _, name in { "AbsoluteCanvasSize", "AbsoluteWindowSize", "CanvasPosition" } do
		table.insert(scope, scroll:GetPropertyChangedSignal(name):Connect(read))
	end
	return scope:New("Frame")({
		Name = "ScrollFade",
		AnchorPoint = Vector2.new(0, 1),
		Position = props.Position,
		Size = UDim2.new(props.Width, UDim.new(0, HEIGHT)),
		BackgroundColor3 = props.Color,
		BorderSizePixel = 0,
		Visible = more,
		ZIndex = 4,
		[Fusion.Children] = scope:New("UIGradient")({ Rotation = 90, Transparency = NumberSequence.new(1, 0) }),
	})
end

return ScrollFade
