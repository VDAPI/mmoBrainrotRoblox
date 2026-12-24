--!strict
-- Ground menu of the world map (S25): opened by a double click / long press on the map. "Idź do" (audit R01 P2: one
-- button, any map; it was "Walk here" and "Guide here") and "Place a mark ▶" with the six icons of Data/MapMarks. It lives in the
-- canvas at the clicked point and is counter-scaled, so it keeps its size at every zoom.
-- Audit R01 P8 (owner 2026-12-15): the picker lists each mark as its icon and short name ("Cel", "Elita"…), and the
-- window's "Mark" button opens the menu with the picker alone (`open(..., true)`).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local MapMarks = require(ReplicatedStorage.Shared.Data.MapMarks)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Point = { map: string, x: number, z: number }

export type Props = {
	Touch: Fusion.UsedAs<boolean>,
	Scale: Fusion.UsedAs<number>, -- 1 / zoom
	OnHere: Fusion.UsedAs<boolean>, -- the shown map is the player's map (unused since "Idź do" goes anywhere)
	OnWalk: (point: Point) -> (),
	OnGuide: (point: Point) -> (), -- unused since 2026-12-15 (one "Idź do")
	OnMark: (point: Point, icon: string) -> (),
	Consume: () -> (), -- tells the window a button took this press
}

export type Api = {
	frame: Frame,
	open: (pixel: Vector2, point: Point, zoom: number, marksOnly: boolean?) -> (),
	hide: () -> (),
}

local GroundMenu = {}

function GroundMenu.new(scope: Scope, props: Props): Api
	local point: Point? = nil
	local icons = scope:Value(false)
	local marksOnly = scope:Value(false) -- opened by the window's "Mark" button: the picker alone
	local frame = scope:New("Frame")({
		Name = "GroundMenu",
		Size = UDim2.fromOffset(200, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundColor3 = Theme.Paper.Surface,
		BackgroundTransparency = 0.03,
		ZIndex = 45,
		Visible = false,
		[Children] = {
			scope:New("UIScale")({ Scale = props.Scale }),
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 6),
				PaddingBottom = UDim.new(0, 6),
				PaddingLeft = UDim.new(0, 6),
				PaddingRight = UDim.new(0, 6),
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
		},
	}) :: Frame

	local function hide()
		frame.Visible = false
		point = nil
		icons:set(false)
		marksOnly:set(false)
	end

	-- Runs `action` with the menu's point after closing the menu.
	local function take(action: (p: Point) -> ()): () -> ()
		return function()
			props.Consume()
			local p = point
			hide()
			if p then
				action(p)
			end
		end
	end

	local function button(order: number, key: string, onClick: () -> (), visible: Fusion.UsedAs<boolean>?): Instance
		return scope:New("TextButton")({
			LayoutOrder = order,
			Size = scope:Computed(function(use): UDim2
				return UDim2.new(1, 0, 0, if use(props.Touch) then 46 else 34)
			end),
			BackgroundColor3 = Theme.Paper.Raised,
			Visible = visible,
			Text = Text.T(scope, key),
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Text,
			ZIndex = 46,
			[OnEvent("Activated")] = onClick,
			[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
		})
	end

	-- audit R01 P2 (2026-12-15): one "Idź do" on every map (the walk goes through the portals on the way)
	local notOnly = scope:Computed(function(use): boolean
		return not use(marksOnly)
	end)
	button(1, "nav.goTo", take(props.OnWalk), notOnly).Parent = frame
	button(3, "worldmap.menu.mark", function()
		props.Consume()
		icons:set(not Fusion.peek(icons))
	end, notOnly).Parent =
		frame

	-- One row per mark: its icon (silhouette once loaded, else the glyph) and its short name.
	local iconButtons: { Instance } = {}
	for i, icon in MapMarks.list do
		local tint = Theme.readable(icon.color, "paper", 3)
		table.insert(
			iconButtons,
			scope:New("TextButton")({
				Name = icon.id,
				LayoutOrder = i,
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, if use(props.Touch) then 42 else 32)
				end),
				BackgroundColor3 = Theme.Paper.Raised,
				Text = "",
				ZIndex = 47,
				[OnEvent("Activated")] = take(function(p: Point)
					props.OnMark(p, icon.id)
				end),
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("TextLabel")({
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.new(0, 18, 0.5, 0),
						Size = UDim2.fromOffset(28, 28),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local key = UiArt.mark(icon.id)
							return if UiArtState.ready(use, key) or UiArtState.waiting(use, key) then "" else icon.glyph
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Body,
						TextColor3 = tint,
						ZIndex = 48,
					}),
					-- S119: the mark's silhouette in its colour once loaded.
					ArtIcon.Image(scope, {
						Key = UiArt.mark(icon.id),
						Tint = tint,
						Size = UDim2.fromOffset(22, 22),
						Position = UDim2.new(0, 18, 0.5, 0),
						AnchorPoint = Vector2.new(0.5, 0.5),
						ZIndex = 48,
					}),
					scope:New("TextLabel")({
						Position = UDim2.fromOffset(36, 0),
						Size = UDim2.new(1, -40, 1, 0),
						BackgroundTransparency = 1,
						Text = Text.T(scope, icon.nameKey),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						ZIndex = 48,
					}),
				},
			})
		)
	end
	scope:New("Frame")({
		Parent = frame,
		LayoutOrder = 4,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		Visible = scope:Computed(function(use): boolean
			return use(icons) or use(marksOnly)
		end),
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
			iconButtons :: any,
		},
	})

	local function open(pixel: Vector2, at: Point, zoom: number, only: boolean?)
		point = at
		icons:set(false)
		marksOnly:set(only == true)
		frame.Position = UDim2.fromOffset(pixel.X + 6 / zoom, pixel.Y + 6 / zoom)
		frame.Visible = true
	end

	return { frame = frame, open = open, hide = hide }
end

return GroundMenu
