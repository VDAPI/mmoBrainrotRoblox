--!strict
-- Owner 2026-12-09 (his plan "zrobić w stylu drewnianej tablicy"), HUD R02 F0b-1 (art/zespol/hud/okno, family A
-- "dark oak with brass"; owner 2026-12-15: every R01 recommendation taken, everything ~80-85% of the mock-ups): the
-- pieces of a window's frame, shared by Components/Window, Modal, Tabs, SideTabs, Section and the popovers.
--   frame    the wooden frame: one 9-slice picture from the hudframes atlas (Logic/UiArt) once it is uploaded, until
--            then drawn here: planks across the title band and the footer band (grain, seams, a lit top edge),
--            vertical stiles down both sides, brass corner fittings and brass rivets at the middle of the sides
--   board    the navy board sunk into the frame (a dark inner line, a thin brass rim round it, a shadow under its top)
--   rule     the brass line across the title band behind the plaque
--   plaque   the title on a navy ribbon in a brass band with cut ends and two amber gems (a 9-slice picture once
--            uploaded)
--   close    the red × in a brass ring (the whole 44 x 44 target clicks, the face is smaller)
--   corners  forged L corners for popovers (tooltip, (i)), in the colour their caller passes (an item's rarity)
--   badge    an amber counter pill (tabs)
--   stone    a stone face for unchosen tabs and plain buttons: a lighter top, a lit top edge, a dark outline
-- Colours: Theme.Wood / Theme.Stone / Theme.Paper (Data/UiPalette). The family A tones that UiPalette does not carry
-- yet (brass ramp, navy plaque, amber) are Wood.Tokens below.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Sounds)
local TextMeasure = require(script.Parent.TextMeasure)
local Theme = require(script.Parent.Theme)
local UiArtState = require(script.Parent.UiArtState)
local WindowFrame = require(ReplicatedStorage.Shared.Logic.WindowFrame)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

local Wood = {}

local W = Theme.Wood
local S = Theme.Stone

-- Family A tones of the frame (art/zespol/hud/_kit/kit.css, okno/okno.css), each from a Theme role (Data/UiPalette
-- brass / accent / paper; the plaque reuses the navy of the item tooltip). The interface keeps no colour literal.
local INK = Theme.Shade
Wood.Tokens = table.freeze({
	BrassHi = Theme.Brass.Light, -- brass ramp: light, middle, dark
	BrassMid = Theme.Brass.Frame,
	BrassLo = Theme.Brass.Dark,
	BrassEdge = Theme.mix(Theme.Wood.Edge, INK, 0.4), -- the dark line round a brass piece
	PlaqueTop = Theme.ItemTip.Header, -- navy ribbon of the title plaque, top to bottom
	Plaque = Theme.ItemTip.Surface,
	PlaqueLow = Theme.mix(Theme.ItemTip.Surface, INK, 0.45),
	PlaqueText = Theme.Iron.Text,
	Amber = Theme.Accent.Top, -- the chosen tab's edge, counters, gems (kit --accent2)
	AmberDeep = Theme.Accent.Base, -- kit --accent
	AmberText = Theme.Accent.Text, -- text on amber
	Raised = Theme.Paper.Raised, -- the chosen tab: the board's lighter navy
	Heading = Theme.Paper.Heading, -- the chosen tab's label
	Label = Theme.Paper.Label, -- a section's engraved title
	Danger = Theme.Wood.CloseHover, -- a danger dialog's frame glow
	DangerEdge = Theme.Wood.Danger,
	Ink = INK,
})
local T = Wood.Tokens

-- Wood tones (F0a moves Theme.Wood to the dark oak #3E2C1F / #57402C / #24180F).
local WOOD_BASE = Theme.Wood.Base
local WOOD_LIGHT = Theme.Wood.Light
local WOOD_DARK = Theme.Wood.Dark

local function shade(t: number): Color3
	if t >= 0 then
		return WOOD_BASE:Lerp(WOOD_LIGHT, t)
	end
	return WOOD_BASE:Lerp(WOOD_DARK, -t)
end

-- Grain along a plank: a few streaks of the light and dark shades at uneven places (one pattern per seed, so planks
-- next to each other differ). At most 20 keypoints (a ColorSequence limit).
-- stylua: ignore
local GRAIN_SEEDS: { { { number } } } = {
	{ { 0, 0.15 }, { 0.08, -0.2 }, { 0.17, 0.25 }, { 0.3, 0 }, { 0.38, -0.35 }, { 0.41, 0.1 }, { 0.55, 0.3 }, { 0.66, -0.1 }, { 0.74, 0.2 }, { 0.86, -0.3 }, { 0.9, 0.05 }, { 1, 0.2 } },
	{ { 0, -0.1 }, { 0.1, 0.3 }, { 0.22, -0.05 }, { 0.27, -0.4 }, { 0.33, 0.15 }, { 0.48, 0.05 }, { 0.6, 0.35 }, { 0.69, -0.2 }, { 0.8, 0.1 }, { 0.93, -0.25 }, { 1, 0.1 } },
	{ { 0, 0.25 }, { 0.12, 0 }, { 0.2, -0.3 }, { 0.24, 0.2 }, { 0.4, 0.4 }, { 0.52, -0.15 }, { 0.58, 0.1 }, { 0.71, -0.35 }, { 0.75, 0.15 }, { 0.88, 0.3 }, { 1, -0.15 } },
}

local GRAINS: { ColorSequence } = {}
for _, seed in GRAIN_SEEDS do
	local points = {}
	for _, stop in seed do
		table.insert(points, ColorSequenceKeypoint.new(stop[1], shade(stop[2])))
	end
	table.insert(GRAINS, ColorSequence.new(points))
end

-- Across a stile (its grain runs down it): lit at its outer edge, dark at its inner one.
local STILE = ColorSequence.new({
	ColorSequenceKeypoint.new(0, shade(0.45)),
	ColorSequenceKeypoint.new(0.45, shade(0)),
	ColorSequenceKeypoint.new(1, shade(-0.6)),
})

-- Across a post between two boards: lit in its middle.
local POST = ColorSequence.new({
	ColorSequenceKeypoint.new(0, shade(-0.7)),
	ColorSequenceKeypoint.new(0.4, shade(0.35)),
	ColorSequenceKeypoint.new(1, shade(-0.7)),
})

local BRASS = ColorSequence.new({
	ColorSequenceKeypoint.new(0, T.BrassHi),
	ColorSequenceKeypoint.new(0.45, T.BrassMid),
	ColorSequenceKeypoint.new(1, T.BrassLo),
})

local PLAQUE = ColorSequence.new({
	ColorSequenceKeypoint.new(0, T.PlaqueTop),
	ColorSequenceKeypoint.new(0.6, T.Plaque),
	ColorSequenceKeypoint.new(1, T.PlaqueLow),
})

-- The vertical light of a stone face: lighter at the top.
local STONE = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.22))

-- The frame's background: it shows in the seams between planks (set it on the frame's root).
Wood.SEAM = Theme.mix(W.Seam, INK, 0.3)

-- Insets of the board in the frame: the wood shows this much round it (PC, phone). Inside a window's padding
-- (Logic/WindowFrame.PADDING 22 / PADDING_COMPACT 14), so the content keeps its place; thin, the content keeps room.
Wood.INSET = 8
Wood.INSET_COMPACT = 5

-- A plank's height in the title and footer bands (the mock-up's 24 at ~85%, in virtual pixels of 1080p).
local PLANK = 26
-- Corner fittings: arm length and thickness (PC, phone); rivets.
local ARM, ARM_COMPACT = 26, 14
local ARM_THICK, ARM_THICK_COMPACT = 7, 4
local RIVET, RIVET_COMPACT = 10, 6

-- ------------------------------------------------------------------------------------------------ atlas pictures

-- Frame pieces of the hudframes atlas (F0c, Logic/UiArt keys). A key that is not in the registry or not uploaded yet
-- leaves the piece drawn by code. `slice` = the 9-slice margin as a share of the picture's side, `size` the picture's
-- side when the registry reports none (a single picture), `edge` the margin drawn, in virtual pixels.
export type ArtSpec = { key: string, slice: Vector2, size: Vector2, edge: number }
Wood.ART = table.freeze({
	frame = {
		key = "hudframes/window", -- R02 ikony: the F0c name (was window_frame, a key the atlas never had)
		slice = Vector2.new(72 / 256, 72 / 256),
		size = Vector2.new(256, 256),
		edge = 26,
	} :: ArtSpec,
	corner = { key = "hudframes/corner", slice = Vector2.zero, size = Vector2.new(64, 64), edge = 0 } :: ArtSpec,
})

-- The look of a piece while its picture is loaded (nil: draw it by code).
local function artLook(scope: Scope, spec: ArtSpec): Fusion.Computed<UiArtState.Look?>
	return scope:Computed(function(use): UiArtState.Look?
		return UiArtState.look(use, spec.key)
	end)
end

-- One (9-slice) ImageLabel of a piece, hidden while the piece is drawn by code. `extra` adds properties.
local function artImage(
	scope: Scope,
	spec: ArtSpec,
	look: Fusion.Computed<UiArtState.Look?>,
	zIndex: number?,
	edge: UsedAs<number>?,
	extra: { [any]: any }?
): Instance
	local properties: { [any]: any } = {
		Name = "Art",
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		ZIndex = zIndex,
		Visible = scope:Computed(function(use): boolean
			return use(look) ~= nil
		end),
		Image = scope:Computed(function(use): string
			local l = use(look)
			return if l then l.image else ""
		end),
		ImageRectOffset = scope:Computed(function(use): Vector2
			local l = use(look)
			return if l then l.offset else Vector2.zero
		end),
		ImageRectSize = scope:Computed(function(use): Vector2
			local l = use(look)
			return if l then l.size else Vector2.zero
		end),
		ScaleType = if spec.slice == Vector2.zero then Enum.ScaleType.Stretch else Enum.ScaleType.Slice,
	}
	if spec.slice ~= Vector2.zero then
		properties.SliceCenter = scope:Computed(function(use): Rect
			local l = use(look)
			local size = if l and l.size.X > 0 then l.size else spec.size
			local m = Vector2.new(size.X * spec.slice.X, size.Y * spec.slice.Y)
			return Rect.new(m.X, m.Y, size.X - m.X, size.Y - m.Y)
		end)
		properties.SliceScale = scope:Computed(function(use): number
			local l = use(look)
			local size = if l and l.size.X > 0 then l.size else spec.size
			local margin = math.max(size.X * spec.slice.X, size.Y * spec.slice.Y, 1)
			local shown = if edge ~= nil then use(edge) else spec.edge
			return shown / margin
		end)
	end
	if extra then
		for key, value in extra do
			properties[key] = value
		end
	end
	return scope:New("ImageLabel")(properties)
end

-- ------------------------------------------------------------------------------------------------ brass

-- The brass ramp on a piece (light top, dark bottom); `rotation` turns it back for a rotated piece.
function Wood.brass(scope: Scope, rotation: number?): Instance
	return scope:New("UIGradient")({ Name = "Brass", Rotation = 90 + (rotation or 0), Color = BRASS })
end

export type RivetProps = {
	Position: UsedAs<UDim2>,
	Size: UsedAs<number>,
	ZIndex: number?,
	Visible: UsedAs<boolean>?,
}

-- A round brass rivet centred on `Position`.
function Wood.rivet(scope: Scope, props: RivetProps): Instance
	return scope:New("Frame")({
		Name = "Rivet",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = props.Position,
		Size = scope:Computed(function(use): UDim2
			local d = use(props.Size)
			return UDim2.fromOffset(d, d)
		end),
		Visible = props.Visible,
		BackgroundColor3 = Theme.Plain,
		BorderSizePixel = 0,
		ZIndex = props.ZIndex,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({ Thickness = Theme.Stroke.Thin, Color = T.BrassEdge }),
			scope:New("UIGradient")({ Rotation = 45, Color = BRASS }),
		},
	})
end

-- ------------------------------------------------------------------------------------------------ frame

-- One plank across a band: grain along it, a lit line on its top, a shadow at its bottom edge.
local function plank(scope: Scope, index: number, count: number, zIndex: number?): Instance
	return scope:New("Frame")({
		Name = "Plank",
		Position = UDim2.fromScale(0, (index - 1) / count),
		-- 1 px less: the seam between planks is the frame's dark background (Wood.SEAM) showing through
		Size = UDim2.new(1, 0, 1 / count, if index < count then -1 else 0),
		BackgroundColor3 = Theme.Plain,
		BorderSizePixel = 0,
		ZIndex = zIndex,
		[Children] = {
			scope:New("UIGradient")({ Color = GRAINS[(index - 1) % #GRAINS + 1] }),
			scope:New("Frame")({
				Name = "Lit",
				Size = UDim2.new(1, 0, 0, 1),
				BackgroundColor3 = T.BrassHi,
				BackgroundTransparency = 0.82,
				BorderSizePixel = 0,
				ZIndex = zIndex,
			}),
			scope:New("Frame")({
				Name = "Shadow",
				Size = UDim2.fromScale(1, 1),
				BackgroundColor3 = T.Ink,
				BorderSizePixel = 0,
				ZIndex = zIndex,
				[Children] = scope:New("UIGradient")({
					Rotation = 90,
					Transparency = NumberSequence.new({
						NumberSequenceKeypoint.new(0, 1),
						NumberSequenceKeypoint.new(0.6, 0.85),
						NumberSequenceKeypoint.new(1, 0.45),
					}),
				}),
			}),
		},
	})
end

-- A band of planks `height` high (as many planks as fit PLANK, at least one).
local function band(scope: Scope, name: string, height: UsedAs<number>, bottom: boolean, zIndex: number?): Instance
	return scope:New("Frame")({
		Name = name,
		AnchorPoint = Vector2.new(0, if bottom then 1 else 0),
		Position = UDim2.fromScale(0, if bottom then 1 else 0),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, 0, 0, use(height))
		end),
		BackgroundTransparency = 1,
		ZIndex = zIndex,
		[Children] = scope:Computed(function(use, inner: Scope): any
			local h: number = use(height)
			local count = math.max(1, math.floor(h / PLANK + 0.5))
			local out = {}
			for i = 1, count do
				table.insert(out, plank(inner, i, count, zIndex))
			end
			return out
		end) :: any,
	})
end

-- A vertical stile down one side, `width` wide.
local function stile(scope: Scope, right: boolean, width: UsedAs<number>, zIndex: number?): Instance
	return scope:New("Frame")({
		Name = if right then "StileRight" else "StileLeft",
		AnchorPoint = Vector2.new(if right then 1 else 0, 0),
		Position = UDim2.fromScale(if right then 1 else 0, 0),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(0, use(width), 1, 0)
		end),
		BackgroundColor3 = Theme.Plain,
		BorderSizePixel = 0,
		ZIndex = zIndex,
		[Children] = scope:New("UIGradient")({ Color = STILE, Rotation = if right then 180 else 0 }),
	})
end

-- One brass L fitting in a corner (`corner` = (0|1, 0|1)): two arms along the edges and a rivet where they meet.
local function fitting(
	scope: Scope,
	corner: Vector2,
	compact: UsedAs<boolean>,
	visible: UsedAs<boolean>,
	zIndex: number?
): Instance
	local arm = scope:Computed(function(use): number
		return if use(compact) then ARM_COMPACT else ARM
	end)
	local thick = scope:Computed(function(use): number
		return if use(compact) then ARM_THICK_COMPACT else ARM_THICK
	end)
	local function piece(horizontal: boolean): Instance
		return scope:New("Frame")({
			Name = if horizontal then "ArmH" else "ArmV",
			AnchorPoint = corner,
			Position = UDim2.fromScale(corner.X, corner.Y),
			Size = scope:Computed(function(use): UDim2
				local a: number, t: number = use(arm), use(thick)
				return if horizontal then UDim2.fromOffset(a, t) else UDim2.fromOffset(t, a)
			end),
			BackgroundColor3 = Theme.Plain,
			BorderSizePixel = 0,
			ZIndex = zIndex,
			[Children] = {
				scope:New("UIStroke")({ Thickness = Theme.Stroke.Thin, Color = T.BrassEdge }),
				Wood.brass(scope),
			},
		})
	end
	return scope:New("Frame")({
		Name = "Fitting",
		AnchorPoint = corner,
		-- 2 px past the frame's edge, as forged metal wrapped round it
		Position = UDim2.new(corner.X, if corner.X == 0 then -2 else 2, corner.Y, if corner.Y == 0 then -2 else 2),
		Size = scope:Computed(function(use): UDim2
			local a = use(arm)
			return UDim2.fromOffset(a, a)
		end),
		BackgroundTransparency = 1,
		Visible = visible,
		ZIndex = zIndex,
		[Children] = {
			piece(true),
			piece(false),
			Wood.rivet(scope, {
				Position = scope:Computed(function(use): UDim2
					local t = use(thick)
					local x = if corner.X == 0 then t else -t
					local y = if corner.Y == 0 then t else -t
					return UDim2.new(corner.X, x, corner.Y, y)
				end),
				Size = scope:Computed(function(use): number
					return if use(compact) then RIVET_COMPACT else RIVET
				end),
				ZIndex = zIndex,
			}),
		},
	})
end

export type FrameProps = {
	Header: UsedAs<number>, -- the title band's height (planks across it)
	Bottom: UsedAs<number>, -- the band under the board (a footer's band is taller)
	Inset: UsedAs<number>, -- the stiles' width (the wood beside the board)
	Compact: UsedAs<boolean>, -- a phone: smaller fittings and rivets
	ZIndex: number?, -- the wood (under the board)
	FittingZIndex: number?, -- the fittings and rivets (over the board's edge, under the title band's buttons)
	Drawn: boolean?, -- always the planks drawn here: the picture has one board in its middle (a window with two)
}

-- The wooden frame of a window or a dialog, as children of its root (whose background, Wood.SEAM, shows in the
-- seams): the atlas picture once uploaded, else planks, stiles, fittings and rivets drawn here. Thin: the board covers
-- all but the bands and Inset.
function Wood.frame(scope: Scope, props: FrameProps): { Instance }
	local look = if props.Drawn
		then scope:Computed(function(_use): UiArtState.Look?
			return nil
		end)
		else artLook(scope, Wood.ART.frame)
	local drawn = scope:Computed(function(use): boolean
		return use(look) == nil
	end)
	local z = props.ZIndex
	local fz = props.FittingZIndex or z
	local rivetSize = scope:Computed(function(use): number
		return if use(props.Compact) then RIVET_COMPACT else RIVET
	end)
	local function midRivet(side: Vector2): Instance
		return Wood.rivet(scope, {
			Visible = drawn,
			ZIndex = fz,
			Size = rivetSize,
			Position = scope:Computed(function(use): UDim2
				local inset: number = use(props.Inset)
				if side.Y == 1 then
					return UDim2.new(0.5, 0, 1, -inset / 2 - 1)
				end
				return UDim2.new(side.X, if side.X == 0 then inset / 2 else -inset / 2, 0.5, 0)
			end),
		})
	end
	-- UI review 2 (2026-12-27): the picture has a bright line round its inner edge, which ran under the × and the title
	-- band's buttons and ended in a stub beside the board: a dark line covers it, the board's own rim is the brass one.
	local edgeWood = scope:Computed(function(use): number
		return if use(props.Compact) then WindowFrame.WOOD_COMPACT else WindowFrame.WOOD
	end)
	local innerEdge = scope:New("Frame")({
		Name = "InnerEdge",
		Position = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(use(edgeWood), use(edgeWood))
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, -2 * use(edgeWood), 1, -2 * use(edgeWood))
		end),
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return not use(drawn)
		end),
		ZIndex = z,
		Interactable = false,
		[Children] = scope:New("UIStroke")({
			ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
			Thickness = Theme.Stroke.Normal,
			Color = T.BrassEdge,
		}),
	})
	local out: { Instance } = {
		artImage(
			scope,
			Wood.ART.frame,
			look,
			z,
			scope:Computed(function(use): number
				return if use(props.Compact) then Wood.ART.frame.edge / 2 else Wood.ART.frame.edge
			end)
		),
		scope:New("Frame")({
			Name = "Wood",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			Visible = drawn,
			ZIndex = z,
			[Children] = {
				band(scope, "TopBand", props.Header, false, z),
				band(scope, "BottomBand", props.Bottom, true, z),
				stile(scope, false, props.Inset, z),
				stile(scope, true, props.Inset, z),
			},
		}),
		innerEdge,
		midRivet(Vector2.new(0, 0)),
		midRivet(Vector2.new(1, 0)),
		midRivet(Vector2.new(0, 1)),
	}
	for _, corner in { Vector2.new(0, 0), Vector2.new(1, 0), Vector2.new(0, 1), Vector2.new(1, 1) } do
		table.insert(out, fitting(scope, corner, props.Compact, drawn, fz))
	end
	return out
end

-- An upright of the frame between two boards, over the planks (a child of the window's root).
function Wood.post(scope: Scope, position: UsedAs<UDim2>, size: UsedAs<UDim2>, zIndex: number?): Instance
	return scope:New("Frame")({
		Name = "Post",
		Position = position,
		Size = size,
		BackgroundColor3 = Theme.Plain,
		BorderSizePixel = 0,
		ZIndex = zIndex,
		[Children] = scope:New("UIGradient")({ Color = POST }),
	})
end

-- ------------------------------------------------------------------------------------------------ board

-- The thin brass rim round a board, outside its dark inner line (a child of the board).
function Wood.rim(scope: Scope, zIndex: number?): Instance
	return scope:New("Frame")({
		Name = "Rim",
		BackgroundTransparency = 1,
		Position = UDim2.fromOffset(-2, -2),
		Size = UDim2.new(1, 4, 1, 4),
		ZIndex = zIndex,
		Interactable = false,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = T.BrassMid,
				Transparency = 0.15,
			}),
		},
	})
end

-- The shadow the frame casts on the board under its top edge (a child of the board).
function Wood.boardShadow(scope: Scope, zIndex: number?): Instance
	return scope:New("Frame")({
		Name = "Shadow",
		Size = UDim2.new(1, 0, 0, 12),
		BackgroundColor3 = T.Ink,
		BorderSizePixel = 0,
		ZIndex = zIndex,
		Interactable = false,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIGradient")({
				Rotation = 90,
				Transparency = NumberSequence.new(0.45, 1),
			}),
		},
	})
end

export type BoardProps = {
	Top: UsedAs<number>, -- from the frame's top (the title band's height)
	Inset: UsedAs<number>, -- the wood round the board's sides
	Bottom: UsedAs<number>, -- the wood under it (a footer band is taller)
	Left: UsedAs<number>?, -- more wood left of it than Inset (a rail of icons)
	Shade: Instance?, -- a UIGradient over its colour
	Corner: UsedAs<UDim>?,
	Color: Color3?, -- default Theme.Paper.Surface (the admin overlay's iron window passes its iron)
	ZIndex: number?,
	Name: string?,
	Flat: boolean?, -- the window's one inner field: square, without its own dark line, rim and shadow
	-- where it stands and its size instead of the insets above (a window with two boards)
	At: UsedAs<UDim2>?,
	Size: UsedAs<UDim2>?,
}

-- The board sunk into the frame: Theme.Paper.Surface (the navy board, F0a) with a dark inner line, a brass rim and
-- the frame's shadow under its top.
function Wood.board(scope: Scope, props: BoardProps): Instance
	return scope:New("Frame")({
		Name = props.Name or "Board",
		Position = props.At or scope:Computed(function(use): UDim2
			local inset: number, top: number = use(props.Inset), use(props.Top)
			return UDim2.fromOffset(inset + (use(props.Left) or 0), top)
		end),
		Size = props.Size or scope:Computed(function(use): UDim2
			local inset: number, top: number, bottom: number = use(props.Inset), use(props.Top), use(props.Bottom)
			return UDim2.new(1, -2 * inset - (use(props.Left) or 0), 1, -(top + bottom))
		end),
		BackgroundColor3 = props.Color or Theme.Paper.Surface,
		BorderSizePixel = 0,
		ZIndex = props.ZIndex,
		[Children] = {
			props.Shade :: any,
			(if props.Flat
				then {}
				else {
					scope:New("UICorner")({ CornerRadius = props.Corner or Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = T.Ink,
					}),
					Wood.rim(scope, props.ZIndex),
					Wood.boardShadow(scope, props.ZIndex),
				}) :: any,
		},
	})
end

-- ------------------------------------------------------------------------------------------------ title band

export type RuleProps = {
	Side: UsedAs<number>, -- room kept free at each end (the buttons in the band's corners)
	ZIndex: number?,
}

-- The brass line across the middle of the title band, fading out at both ends (decorative; the plaque covers its
-- middle).
function Wood.rule(scope: Scope, props: RuleProps): Instance
	return scope:New("Frame")({
		Name = "Rule",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(1, -2 * use(props.Side), 0, Theme.Stroke.Normal)
		end),
		BackgroundColor3 = T.BrassMid,
		BorderSizePixel = 0,
		ZIndex = props.ZIndex,
		Interactable = false,
		[Children] = scope:New("UIGradient")({
			Transparency = NumberSequence.new({
				NumberSequenceKeypoint.new(0, 1),
				NumberSequenceKeypoint.new(0.18, 0.4),
				NumberSequenceKeypoint.new(0.82, 0.4),
				NumberSequenceKeypoint.new(1, 1),
			}),
		}),
	})
end

export type PlaqueProps = {
	Text: UsedAs<string>,
	TextSize: UsedAs<number>,
	Height: UsedAs<number>, -- the plaque's height (the title band less a margin)
	MaxWidth: UsedAs<number>, -- the room the title may take, clear of the band's buttons on both sides
	ZIndex: number?,
}

-- Padding inside the ribbon on each side of the title: the cut end, a gem, a gap.
local PLAQUE_PAD = 30
local PLAQUE_MIN = 140
-- The ribbon picture inside its 256 x 64 atlas region: its opaque box, and the pointed end of each side.
local RIBBON_KEY = "hudframes/ribbon"
local RIBBON_BOX = { x = 4, y = 6, w = 248, h = 52 }
local RIBBON_TIP = 40
local TITLE_LIFT = 1 -- the display font sits low in its line: the title a pixel up, accents and tails both on the navy
local GEM = 7
local BRASS_EDGE = 2 -- the brass band round the navy ribbon

-- A ribbon shape (`width` from tip to tip, `height`): a rectangle with a turned square on each end, centred in its
-- parent. `brass` = the brass ramp, else the navy ramp (each turned back on the diamonds, so the light stays on top).
local function ribbon(
	scope: Scope,
	name: string,
	width: Fusion.Computed<number>,
	height: Fusion.Computed<number>,
	brass: boolean,
	visible: UsedAs<boolean>,
	zIndex: number?
): Instance
	local function gradient(rotation: number): Instance
		return scope:New("UIGradient")({ Rotation = 90 + rotation, Color = if brass then BRASS else PLAQUE })
	end
	local function tip(right: boolean): Instance
		return scope:New("Frame")({
			Name = if right then "TipRight" else "TipLeft",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = scope:Computed(function(use): UDim2
				local half = (use(width) - use(height)) / 2
				return UDim2.new(0.5, if right then half else -half, 0.5, 0)
			end),
			-- a square whose diagonal is the ribbon's height, turned 45°
			Size = scope:Computed(function(use): UDim2
				local side = use(height) / math.sqrt(2)
				return UDim2.fromOffset(side, side)
			end),
			Rotation = 45,
			BackgroundColor3 = Theme.Plain,
			BorderSizePixel = 0,
			ZIndex = zIndex,
			[Children] = gradient(-45),
		})
	end
	return scope:New("Frame")({
		Name = name,
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(use(width), use(height))
		end),
		BackgroundTransparency = 1,
		Visible = visible,
		ZIndex = zIndex,
		[Children] = {
			tip(false),
			tip(true),
			scope:New("Frame")({
				Name = "Middle",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(math.max(0, use(width) - use(height)), use(height))
				end),
				BackgroundColor3 = Theme.Plain,
				BorderSizePixel = 0,
				ZIndex = zIndex,
				[Children] = gradient(0),
			}),
		},
	})
end

-- The ribbon picture in three stretched pieces (end, middle, end), the whole height of the plaque. Not a 9-slice: with
-- no margin at the top and bottom Roblox drew only the picture's upper half, so the brass edge ran through the title
-- (owner 2026-12-25).
local function ribbonArt(
	scope: Scope,
	look: Fusion.Computed<UiArtState.Look?>,
	height: UsedAs<number>,
	zIndex: number?
): { Instance }
	local tipWidth = scope:Computed(function(use): number
		local h: number = use(height)
		return math.round(h * RIBBON_TIP / RIBBON_BOX.h)
	end)
	local function piece(name: string, anchor: number, x: number, w: number, size: UsedAs<UDim2>): Instance
		return scope:New("ImageLabel")({
			Name = name,
			AnchorPoint = Vector2.new(anchor, 0),
			Position = UDim2.fromScale(anchor, 0),
			Size = size,
			BackgroundTransparency = 1,
			ZIndex = zIndex,
			Visible = scope:Computed(function(use): boolean
				return use(look) ~= nil
			end),
			Image = scope:Computed(function(use): string
				local l = use(look)
				return if l then l.image else ""
			end),
			ImageRectOffset = scope:Computed(function(use): Vector2
				local l = use(look)
				return if l then l.offset + Vector2.new(RIBBON_BOX.x + x, RIBBON_BOX.y) else Vector2.zero
			end),
			ImageRectSize = Vector2.new(w, RIBBON_BOX.h),
			ScaleType = Enum.ScaleType.Stretch,
		})
	end
	local tipSize = scope:Computed(function(use): UDim2
		return UDim2.new(0, use(tipWidth), 1, 0)
	end)
	return {
		-- a pixel under each end, so that rounding under the UI scale leaves no seam
		piece(
			"ArtMiddle",
			0.5,
			RIBBON_TIP,
			RIBBON_BOX.w - 2 * RIBBON_TIP,
			scope:Computed(function(use): UDim2
				return UDim2.new(1, -2 * (use(tipWidth) - 1), 1, 0)
			end)
		),
		piece("ArtLeft", 0, 0, RIBBON_TIP, tipSize),
		piece("ArtRight", 1, RIBBON_BOX.w - RIBBON_TIP, RIBBON_TIP, tipSize),
	}
end

-- The title on a navy ribbon in a brass band with cut ends, centred on its parent (the title band). As wide as its
-- one line of text (UI/TextMeasure, not AutomaticSize, which under the UI scale cut a title to "…"), at least
-- PLAQUE_MIN; a title wider than MaxWidth shrinks its text (down to MIN_TEXT) instead of ending in "…". Two amber gems
-- beside the title. The hudframes ribbon picture (with rivets of its own) replaces the drawn ribbon and gems.
local MIN_TEXT = 15 -- Theme.TextSize.Caption
function Wood.plaque(scope: Scope, props: PlaqueProps): Instance
	local look = scope:Computed(function(use): UiArtState.Look?
		return UiArtState.look(use, RIBBON_KEY)
	end)
	local drawn = scope:Computed(function(use): boolean
		return use(look) == nil
	end)
	local maxWidth = scope:Computed(function(use): number
		return math.max(PLAQUE_MIN, use(props.MaxWidth))
	end)
	local textSize = scope:Computed(function(use): number
		local size = use(props.TextSize)
		return TextMeasure.fitSize(
			use,
			use(props.Text),
			Theme.Fonts.Display,
			size,
			MIN_TEXT,
			use(maxWidth) - 2 * PLAQUE_PAD
		)
	end)
	local textWidth = scope:Computed(function(use): number
		return TextMeasure.width(use, use(props.Text), Theme.Fonts.Display, use(textSize))
	end)
	local width = scope:Computed(function(use): number
		return math.clamp(use(textWidth) + 2 * PLAQUE_PAD, PLAQUE_MIN, use(maxWidth))
	end)
	local height = scope:Computed(function(use): number
		return use(props.Height)
	end)
	local innerWidth = scope:Computed(function(use): number
		return use(width) - 2 * BRASS_EDGE * math.sqrt(2)
	end)
	local innerHeight = scope:Computed(function(use): number
		return use(height) - 2 * BRASS_EDGE
	end)
	local function gem(right: boolean): Instance
		return scope:New("Frame")({
			Name = "Gem",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = scope:Computed(function(use): UDim2
				local x = math.min(use(textWidth) / 2 + 10, use(width) / 2 - use(height) / 2)
				return UDim2.new(0.5, if right then x else -x, 0.5, 0)
			end),
			Size = UDim2.fromOffset(GEM, GEM),
			BackgroundColor3 = T.Amber,
			BorderSizePixel = 0,
			Visible = drawn,
			ZIndex = props.ZIndex,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
				scope:New("UIStroke")({ Thickness = Theme.Stroke.Thin, Color = T.AmberText }),
			},
		})
	end
	return scope:New("Frame")({
		Name = "Plaque",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(use(width), use(height))
		end),
		BackgroundTransparency = 1,
		ZIndex = props.ZIndex,
		[Children] = {
			ribbonArt(scope, look, height, props.ZIndex) :: any,
			ribbon(scope, "Band", width, height, true, drawn, props.ZIndex),
			ribbon(scope, "Ribbon", innerWidth, innerHeight, false, drawn, props.ZIndex),
			gem(false),
			gem(true),
			scope:New("TextLabel")({
				Name = "Title",
				Position = UDim2.fromOffset(0, -TITLE_LIFT),
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Text = props.Text,
				FontFace = Theme.Fonts.Display,
				TextSize = textSize,
				TextColor3 = T.PlaqueText,
				TextStrokeColor3 = T.Ink,
				TextStrokeTransparency = 0.6,
				TextWrapped = false,
				TextXAlignment = Enum.TextXAlignment.Center,
				ZIndex = props.ZIndex,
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

-- How much smaller than its target the red face of the × is on each side (44 -> a 34 face in a 2 px brass ring).
local CLOSE_MARGIN = 5

-- The red × in a brass ring; the whole target clicks.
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
			-- square in its target (a phone's wider target keeps a square face)
			Size = UDim2.new(1, -2 * CLOSE_MARGIN, 1, -2 * CLOSE_MARGIN),
			BackgroundColor3 = scope:Computed(function(use): Color3
				return if use(hovered) then W.CloseHover else W.Close
			end),
			-- "×" (Latin-1): Builder Sans has no "✕", which drew Roblox's missing-glyph logo here (owner 2026-12-09)
			Text = "×",
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Large,
			TextColor3 = W.CloseText,
			TextStrokeColor3 = T.Ink,
			TextStrokeTransparency = 0.5,
			ZIndex = props.ZIndex,
			[Children] = {
				scope:New("UIAspectRatioConstraint")({ AspectRatio = 1 }),
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Normal,
					Color = T.BrassMid,
				}),
				scope:New("UIGradient")({ Rotation = 90, Color = STONE }),
			},
		}),
	})
end

-- ------------------------------------------------------------------------------------------------ popovers

export type CornersProps = {
	Color: UsedAs<Color3>, -- the frame's colour (an item's rarity, brass by default)
	Arm: number?, -- arm length (default 10)
	Thickness: number?, -- arm thickness (default 3)
	ZIndex: number?,
}

-- The four corners in reading order, and the turn of the corner picture (drawn as the top-left one) for each.
local CORNERS: { { at: Vector2, turn: number } } = {
	{ at = Vector2.new(0, 0), turn = 0 },
	{ at = Vector2.new(1, 0), turn = 90 },
	{ at = Vector2.new(1, 1), turn = 180 },
	{ at = Vector2.new(0, 1), turn = 270 },
}

-- Forged L corners for a popover: four of them, as children of a frame exactly over the popover (each 2 px past its
-- corner). The hudframes corner picture replaces them once uploaded (tinted with Color).
function Wood.corners(scope: Scope, props: CornersProps): { Instance }
	local look = artLook(scope, Wood.ART.corner)
	local drawn = scope:Computed(function(use): boolean
		return use(look) == nil
	end)
	local arm = props.Arm or 10
	local thick = props.Thickness or 3
	local out = {}
	for _, spec in CORNERS do
		local corner = spec.at
		local function piece(horizontal: boolean): Instance
			return scope:New("Frame")({
				Name = if horizontal then "ArmH" else "ArmV",
				AnchorPoint = corner,
				Position = UDim2.fromScale(corner.X, corner.Y),
				Size = if horizontal then UDim2.fromOffset(arm, thick) else UDim2.fromOffset(thick, arm),
				BackgroundColor3 = props.Color,
				BorderSizePixel = 0,
				ZIndex = props.ZIndex,
				[Children] = scope:New("UIStroke")({ Thickness = Theme.Stroke.Thin, Color = T.Ink }),
			})
		end
		local dx = if corner.X == 1 then 2 else -2
		local dy = if corner.Y == 1 then 2 else -2
		table.insert(
			out,
			scope:New("Frame")({
				Name = "Corner",
				AnchorPoint = corner,
				Position = UDim2.new(corner.X, dx, corner.Y, dy),
				Size = UDim2.fromOffset(arm, arm),
				BackgroundTransparency = 1,
				ZIndex = props.ZIndex,
				[Children] = {
					scope:New("Frame")({
						Name = "Drawn",
						Size = UDim2.fromScale(1, 1),
						BackgroundTransparency = 1,
						Visible = drawn,
						ZIndex = props.ZIndex,
						[Children] = { piece(true), piece(false) },
					}),
					artImage(scope, Wood.ART.corner, look, props.ZIndex, nil, {
						ImageColor3 = props.Color,
						Rotation = spec.turn,
					}),
				},
			})
		)
	end
	return out
end

-- ------------------------------------------------------------------------------------------------ stone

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

-- ------------------------------------------------------------------------------------------------ counters

-- The text of a counter badge ("" hides it; past 99 "99+").
function Wood.countText(count: number?): string
	if count == nil or count <= 0 then
		return ""
	end
	return if count > 99 then "99+" else tostring(math.floor(count))
end

Wood.BADGE_HEIGHT = 22
Wood.BADGE_TEXT = 15 -- Theme.TextSize.Caption: >= 12 px at 1080p
Wood.BADGE_GAP = 6 -- between a label and its badge
local BADGE_PAD = 6

-- The width of a counter badge with this text (0 when hidden).
function Wood.badgeWidth(use: Fusion.Use, text: string): number
	if text == "" then
		return 0
	end
	local w = TextMeasure.width(use, text, Theme.Fonts.BodyBold, Wood.BADGE_TEXT)
	return math.max(Wood.BADGE_HEIGHT, w + 2 * BADGE_PAD)
end

export type BadgeProps = {
	Text: Fusion.Computed<string>,
	Position: UsedAs<UDim2>?,
	AnchorPoint: Vector2?,
	LayoutOrder: number?,
	ZIndex: number?,
}

-- An amber pill with a number (a tab's counter: things waiting there).
function Wood.badge(scope: Scope, props: BadgeProps): Instance
	return scope:New("TextLabel")({
		Name = "Count",
		LayoutOrder = props.LayoutOrder,
		AnchorPoint = props.AnchorPoint,
		Position = props.Position,
		Visible = scope:Computed(function(use): boolean
			return use(props.Text) ~= ""
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(Wood.badgeWidth(use, use(props.Text)), Wood.BADGE_HEIGHT)
		end),
		BackgroundColor3 = T.Amber,
		BorderSizePixel = 0,
		Text = props.Text,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Wood.BADGE_TEXT,
		TextColor3 = T.AmberText,
		TextWrapped = false,
		ZIndex = props.ZIndex,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = T.Ink,
			}),
		},
	})
end

return Wood
