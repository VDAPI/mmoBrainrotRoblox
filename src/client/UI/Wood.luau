--!strict
-- Owner 2026-12-09 (his plan "zrobić w stylu drewnianej tablicy", a quest journal from another game for reference: a
-- wooden frame, tabs on top and on the left in the colour of stone, a brown background inside, white text): the pieces
-- of that look, drawn from instances (no image assets, nothing to upload):
--   grain    the planks: bands of three wood shades across the frame (a UIGradient), with thin seams between planks
--   board    the dark-brown inside, sunk into the wood (a dark inset line, a lit bevel round it)
--   studs    brass rivets in the frame's corners
--   plaque   the title on a dark plaque with a light stone edge, centred on the title band
--   close    the red × with a light edge (the whole 44 x 44 target clicks, the face is a little smaller)
--   stone    a stone face for tabs, section bars and plain buttons: a lighter top, a lit top edge, a dark outline
-- Components/Window and Components/Modal draw the frame, Components/Tabs, SideTabs, Section and Button the stone.
-- Colours: Theme.Wood and Theme.Stone (Data/UiPalette wood / stone, contrast-tested in tests/uipalette.spec).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Sounds)
local Theme = require(script.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

local Wood = {}

local W = Theme.Wood
local S = Theme.Stone

-- The planks' grain, top to bottom: the light, base and dark shades in uneven bands (a plank every ~12% of the
-- height, its own shade drifting inside it), so a frame reads as boards laid across, not as a flat brown.
local GRAIN_STOPS: { { number } } = {
	-- { position, mix of base -> light (positive) or base -> dark (negative) }
	{ 0, 0.35 },
	{ 0.05, 0.1 },
	{ 0.11, -0.25 },
	{ 0.12, 0.3 },
	{ 0.2, 0 },
	{ 0.26, -0.35 },
	{ 0.27, 0.2 },
	{ 0.36, 0.45 },
	{ 0.44, -0.2 },
	{ 0.45, 0.25 },
	{ 0.55, 0 },
	{ 0.61, -0.3 },
	{ 0.62, 0.35 },
	{ 0.7, 0.1 },
	{ 0.78, -0.25 },
	{ 0.79, 0.3 },
	{ 0.88, 0.05 },
	{ 0.94, -0.35 },
	{ 0.95, 0.2 },
	{ 1, -0.1 },
}

local function shade(t: number): Color3
	if t >= 0 then
		return Theme.mix(W.Base, W.Light, t)
	end
	return Theme.mix(W.Base, W.Dark, -t)
end

local GRAIN = (function(): ColorSequence
	local points = {}
	for _, stop in GRAIN_STOPS do
		table.insert(points, ColorSequenceKeypoint.new(stop[1], shade(stop[2])))
	end
	return ColorSequence.new(points)
end)()

-- The vertical light of a stone face: lighter at the top.
local STONE = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.22))

-- Insets of the board in the frame: the wood shows this much round it (PC, phone). Inside a window's padding
-- (Logic/WindowFrame.PADDING 22 / PADDING_COMPACT 14), so the content keeps its place.
Wood.INSET = 8
Wood.INSET_COMPACT = 5
-- The studs in the frame's corners.
local STUD = 8
local STUD_COMPACT = 6

-- The planks' grain on the frame it is parented to (the frame's BackgroundColor3 should be Theme.Plain-white for the
-- gradient to show its own colours; Window and Modal set Theme.Wood.Base and multiply it lightly instead).
function Wood.grain(scope: Scope): Instance
	return scope:New("UIGradient")({
		Name = "Grain",
		Rotation = 90,
		Color = GRAIN,
	})
end

-- Thin dark seams between planks across the whole frame (the board covers them inside; they show on the wood round
-- it), at these fractions of the height.
function Wood.seams(scope: Scope, zIndex: number?): { Instance }
	local out = {}
	for _, at in { 0.12, 0.27, 0.45, 0.62, 0.79, 0.95 } do
		table.insert(
			out,
			scope:New("Frame")({
				Name = "Seam",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.fromScale(0, at),
				Size = UDim2.new(1, 0, 0, 1),
				BackgroundColor3 = W.Seam,
				BackgroundTransparency = 0.35,
				BorderSizePixel = 0,
				ZIndex = zIndex,
			})
		)
	end
	return out
end

-- Brass rivets in the four corners of the frame, `inset` from its edges (the middle of the wood round the board).
function Wood.studs(scope: Scope, compact: Fusion.UsedAs<boolean>, zIndex: number?): { Instance }
	local out = {}
	for _, corner in { Vector2.new(0, 0), Vector2.new(1, 0), Vector2.new(0, 1), Vector2.new(1, 1) } do
		table.insert(
			out,
			scope:New("Frame")({
				Name = "Stud",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = scope:Computed(function(use): UDim2
					local inset = (if use(compact) then Wood.INSET_COMPACT else Wood.INSET) / 2
					local x = if corner.X == 0 then inset else -inset
					local y = if corner.Y == 0 then inset else -inset
					return UDim2.new(corner.X, x, corner.Y, y)
				end),
				Size = scope:Computed(function(use): UDim2
					local size = if use(compact) then STUD_COMPACT else STUD
					return UDim2.fromOffset(size, size)
				end),
				BackgroundColor3 = W.Stud,
				BorderSizePixel = 0,
				ZIndex = zIndex,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({ Thickness = Theme.Stroke.Thin, Color = W.StudEdge }),
					scope:New("UIGradient")({ Rotation = 45, Color = STONE }),
				},
			})
		)
	end
	return out
end

export type BoardProps = {
	Top: UsedAs<number>, -- from the frame's top (the title band's height)
	Inset: UsedAs<number>, -- the wood round the board's sides
	Bottom: UsedAs<number>, -- the wood under it (a footer band is taller)
	Corner: UsedAs<UDim>?,
	Color: Color3?, -- default Theme.Paper.Surface (the admin overlay's iron window passes its iron)
	ZIndex: number?,
}

-- The dark-brown board sunk into the frame: Theme.Paper.Surface with a dark inset line and a lit bevel outside it.
function Wood.board(scope: Scope, props: BoardProps): Instance
	return scope:New("Frame")({
		Name = "Board",
		Position = scope:Computed(function(use): UDim2
			local inset: number, top: number = use(props.Inset), use(props.Top)
			return UDim2.fromOffset(inset, top)
		end),
		Size = scope:Computed(function(use): UDim2
			local inset: number, top: number, bottom: number = use(props.Inset), use(props.Top), use(props.Bottom)
			return UDim2.new(1, -2 * inset, 1, -(top + bottom))
		end),
		BackgroundColor3 = props.Color or Theme.Paper.Surface,
		BorderSizePixel = 0,
		ZIndex = props.ZIndex,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = props.Corner or Theme.Corner.Small }),
			-- the dark line where the board meets the wood
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = W.Inset,
			}),
			-- the lit edge of the wood round it
			scope:New("Frame")({
				Name = "Bevel",
				BackgroundTransparency = 1,
				Position = UDim2.fromOffset(-3, -3),
				Size = UDim2.new(1, 6, 1, 6),
				ZIndex = props.ZIndex,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = W.Bevel,
						Transparency = 0.45,
					}),
				},
			}),
		},
	})
end

export type ShelfProps = {
	Height: UsedAs<number>, -- from the frame's bottom up to the board
	Corner: UsedAs<UDim>?, -- the frame's corner
	ZIndex: number?,
}

-- One plank: lit along its top, darker at its bottom edge.
local PLANK = ColorSequence.new({
	ColorSequenceKeypoint.new(0, shade(0.3)),
	ColorSequenceKeypoint.new(0.2, shade(0.12)),
	ColorSequenceKeypoint.new(0.8, shade(-0.05)),
	ColorSequenceKeypoint.new(1, shade(-0.3)),
})

-- Owner 2026-12-09 ("Ruszaj" hung over the frame's bottom plank): the band under a window's board is one plank, so its
-- footer's buttons stand on wood with no seam or grain edge behind them. Put it under the board (a lower ZIndex or an
-- earlier sibling) so the board's edge stays on top.
function Wood.shelf(scope: Scope, props: ShelfProps): Instance
	return scope:New("Frame")({
		Name = "Shelf",
		AnchorPoint = Vector2.new(0, 1),
		Position = UDim2.fromScale(0, 1),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, use(props.Height))
		end),
		BackgroundColor3 = Theme.Plain,
		BorderSizePixel = 0,
		ZIndex = props.ZIndex,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = props.Corner or Theme.Corner.Small }),
			scope:New("UIGradient")({ Rotation = 90, Color = PLANK }),
		},
	})
end

export type PlaqueProps = {
	Text: UsedAs<string>,
	TextSize: UsedAs<number>,
	Height: UsedAs<number>, -- the plaque's height (the title band less a margin)
	MaxWidth: UsedAs<number>, -- the room the title may take, clear of the × and the band's other buttons on both sides
	ZIndex: number?,
}

-- Padding inside the plaque on each side of the title.
local PLAQUE_PAD = 18
local PLAQUE_MIN = 140

-- The title on a dark plaque with a light stone edge, centred on its parent (the title band). As wide as its one line
-- of text, at most MaxWidth ('…' at the end past that), at least PLAQUE_MIN: the list centres a short title on it
-- (owner 2026-12-09: "Dokąd?" stood at the plaque's left end).
function Wood.plaque(scope: Scope, props: PlaqueProps): Instance
	local maxWidth = scope:Computed(function(use): number
		return math.max(PLAQUE_MIN, use(props.MaxWidth))
	end)
	return scope:New("Frame")({
		Name = "Plaque",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(0, use(props.Height))
		end),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = W.Plaque,
		BorderSizePixel = 0,
		ZIndex = props.ZIndex,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Normal,
				Color = W.PlaqueEdge,
			}),
			scope:New("UIGradient")({ Rotation = 90, Color = STONE }),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, PLAQUE_PAD),
				PaddingRight = UDim.new(0, PLAQUE_PAD),
			}),
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
			}),
			scope:New("UISizeConstraint")({
				MinSize = Vector2.new(PLAQUE_MIN, 0),
				MaxSize = scope:Computed(function(use): Vector2
					return Vector2.new(use(maxWidth), math.huge)
				end),
			}),
			scope:New("TextLabel")({
				Name = "Title",
				Size = UDim2.fromScale(0, 1),
				AutomaticSize = Enum.AutomaticSize.X,
				BackgroundTransparency = 1,
				Text = props.Text,
				FontFace = Theme.Fonts.Display,
				TextSize = props.TextSize,
				TextColor3 = W.PlaqueText,
				TextWrapped = false,
				TextTruncate = Enum.TextTruncate.AtEnd,
				ZIndex = props.ZIndex,
				[Children] = scope:New("UISizeConstraint")({
					MaxSize = scope:Computed(function(use): Vector2
						return Vector2.new(math.max(0, use(maxWidth) - 2 * PLAQUE_PAD), math.huge)
					end),
				}),
			}),
		},
	})
end

export type CloseProps = {
	Size: UsedAs<UDim2>, -- the whole target (Logic/WindowFrame's ×: 44 x 44, a phone's 52 x 44)
	OnClick: () -> (),
	LayoutOrder: number?,
	Visible: UsedAs<boolean>?,
	ZIndex: number?,
}

-- How much smaller than its target the red face of the × is on each side.
local CLOSE_MARGIN = 4

-- The red × with a light edge; the whole target clicks.
function Wood.close(scope: Scope, props: CloseProps): Instance
	local hovered = scope:Value(false)
	return scope:New("TextButton")({
		Name = "Close",
		LayoutOrder = props.LayoutOrder,
		Visible = props.Visible,
		Size = props.Size,
		AutoButtonColor = false,
		BackgroundTransparency = 1,
		Text = "",
		ZIndex = props.ZIndex,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			props.OnClick()
		end,
		[Children] = scope:New("TextLabel")({
			Name = "Face",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.new(1, -2 * CLOSE_MARGIN, 1, -2 * CLOSE_MARGIN),
			BackgroundColor3 = scope:Computed(function(use): Color3
				return if use(hovered) then W.CloseHover else W.Close
			end),
			-- "×" (Latin-1): Builder Sans has no "✕", which drew Roblox's missing-glyph logo here (owner 2026-12-09)
			Text = "×",
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Title,
			TextColor3 = W.CloseText,
			ZIndex = props.ZIndex,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Normal,
					Color = W.CloseEdge,
				}),
				scope:New("UIGradient")({ Rotation = 90, Color = STONE }),
			},
		}),
	})
end

-- The light of a stone face (a lighter top): parent it to a tab, a section bar or a plain button.
function Wood.stoneLight(scope: Scope): Instance
	return scope:New("UIGradient")({
		Name = "StoneLight",
		Rotation = 90,
		Color = STONE,
	})
end

-- A stone face's lit top edge (decorative), inside its top, `inset` from its sides.
function Wood.bevel(scope: Scope, visible: UsedAs<boolean>?, zIndex: number?): Instance
	return scope:New("Frame")({
		Name = "Bevel",
		Visible = visible,
		Position = UDim2.fromOffset(3, 1),
		Size = UDim2.new(1, -6, 0, 1),
		BackgroundColor3 = S.Bevel,
		BackgroundTransparency = 0.25,
		BorderSizePixel = 0,
		ZIndex = zIndex,
	})
end

-- A stone face's colour: the chosen one lighter, a hovered one a step lighter, the rest the plain face.
function Wood.stoneFace(selected: boolean, hovered: boolean): Color3
	if selected then
		return S.Selected
	end
	return if hovered then S.Hover else S.Face
end

return Wood
