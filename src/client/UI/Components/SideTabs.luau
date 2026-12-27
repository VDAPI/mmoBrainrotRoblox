--!strict
-- Vertical tab list (S23, dev panel): one button per tab in a scrolling column; the selected tab is
-- highlighted with a brass bar. Rows are 44 px high (touch). S135: roles of its `Surface`.
-- UI plan 2026-11-10 (package C): a row is Theme.Size.TabHeight, its label one line ('…' at its end); the column
-- scrolls when the rows do not fit.
-- Owner 2026-12-09 (the wooden board, UI/Wood): stone rows like the tabs on top, the chosen one lighter with white
-- text and a brass bar at its left end.
-- HUD R02 F0b-1 (art/zespol/hud/okno): the chosen row is the board's navy with an amber left edge and the heading
-- colour, the others stone; a row may carry a counter (`count`, an amber pill at its right end; 0 / nil: none). The
-- label is one line measured to the room left of the counter.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Sounds)
local Theme = require(script.Parent.Parent.Theme)
local Wood = require(script.Parent.Parent.Wood)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

export type Tab = {
	id: string,
	label: Fusion.UsedAs<string>,
	count: Fusion.UsedAs<number?>?, -- HUD R02: the amber counter (0 / nil: none)
	art: string?, -- 2026-12-24: a picture before the label (Logic/UiArt key)
	glyph: string?, -- its plain fallback (default "◆")
}

export type Props = {
	Tabs: { Tab },
	Selected: Fusion.Value<string>,
	Size: Fusion.UsedAs<UDim2>?,
	Position: Fusion.UsedAs<UDim2>?,
	Surface: Theme.SurfaceName?, -- S135 (default "paper")
}

-- Room around the rows for their edge (a scrolling frame clips what stands past its sides).
local EDGE = Theme.Stroke.Normal
-- HUD R02: the chosen row's amber left edge; the label's padding at the left and right.
local EDGE_LEFT = 3
local PAD_LEFT = 14
-- A row's picture: its side and the gap to the label.
local ART = 22
local ART_GAP = 6

local function SideTabs(scope: Fusion.Scope<typeof(Fusion)>, props: Props): Instance
	local rows = {}
	for i, tab in props.Tabs do
		local selected = scope:Computed(function(use): boolean
			return use(props.Selected) == tab.id
		end)
		local hovered = scope:Value(false)
		local count = tab.count
		local art = tab.art
		local left = if art then PAD_LEFT + ART + ART_GAP else PAD_LEFT
		local countText = scope:Computed(function(use): string
			return Wood.countText(if count ~= nil then use(count) else nil)
		end)
		local badgeRoom = scope:Computed(function(use): number
			local w = Wood.badgeWidth(use, use(countText))
			return if w > 0 then w + Wood.BADGE_GAP else 0
		end)
		table.insert(
			rows,
			scope:New("TextButton")({
				Name = tab.id,
				LayoutOrder = i,
				Size = UDim2.new(1, 0, 0, Theme.Size.TabHeight),
				AutoButtonColor = false,
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(selected) then Wood.Tokens.Raised else Wood.stoneFace(false, use(hovered))
				end),
				Text = tab.label,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(selected) then Wood.Tokens.Heading else Theme.Stone.TextMuted
				end),
				TextXAlignment = Enum.TextXAlignment.Left,
				TextWrapped = false,
				TextTruncate = Enum.TextTruncate.AtEnd,
				[OnEvent("MouseEnter")] = function()
					hovered:set(true)
				end,
				[OnEvent("MouseLeave")] = function()
					hovered:set(false)
				end,
				[OnEvent("Activated")] = function()
					if Fusion.peek(props.Selected) ~= tab.id then
						Sounds.play("click")
						props.Selected:set(tab.id)
					end
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, left),
						PaddingRight = scope:Computed(function(use): UDim
							return UDim.new(0, Theme.Padding.Small + use(badgeRoom))
						end),
					}),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = Theme.Stone.Edge,
					}),
					Wood.stoneLight(scope),
					Wood.bevel(
						scope,
						scope:Computed(function(use): boolean
							return not use(selected)
						end)
					),
					-- HUD R02: the chosen row's amber left edge, the whole height
					scope:New("Frame")({
						Name = "Bar",
						Position = UDim2.fromOffset(-left, 0),
						Size = UDim2.new(0, EDGE_LEFT, 1, 0),
						BackgroundColor3 = Wood.Tokens.Amber,
						BorderSizePixel = 0,
						Visible = selected,
					}),
					if art
						then ArtIcon(scope, {
							Name = "RowArt",
							Key = art,
							Glyph = tab.glyph or "◆",
							GlyphColor = Wood.Tokens.Heading,
							AnchorPoint = Vector2.new(0, 0.5),
							Position = UDim2.new(0, -(ART + ART_GAP), 0.5, 0),
							Size = UDim2.fromOffset(ART, ART),
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
						}) :: any
						else nil,
					Wood.badge(scope, {
						Text = countText,
						AnchorPoint = Vector2.new(1, 0.5),
						Position = scope:Computed(function(use): UDim2
							return UDim2.new(1, use(badgeRoom), 0.5, 0)
						end),
					}),
				},
			})
		)
	end
	return scope:New("ScrollingFrame")({
		Name = "SideTabs",
		Size = props.Size or UDim2.new(0, 170, 1, 0),
		Position = props.Position,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 4,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
			-- the rows' edges stay inside the scrolling frame, which would cut them at its sides (2026-12-09)
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, EDGE),
				PaddingBottom = UDim.new(0, EDGE),
				PaddingLeft = UDim.new(0, EDGE),
				PaddingRight = UDim.new(0, EDGE),
			}),
			rows :: any,
		},
	})
end

return SideTabs
