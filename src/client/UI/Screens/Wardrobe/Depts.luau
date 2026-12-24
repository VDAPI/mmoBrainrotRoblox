--!strict
-- The wardrobe's departments (mock-up R03): tabs with an icon and a name in the wooden band on PC, a rail of icons
-- left of the board on a phone (the title band names the open one there).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Cosmetics = require(ReplicatedStorage.Shared.Data.Cosmetics)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GearLayout = require(ReplicatedStorage.Shared.Logic.GearLayout)
local Model = require(script.Parent.Model)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Wood = require(script.Parent.Parent.Parent.Wood)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Model: Model.Model,
	Layout: Fusion.StateObject<GearLayout.Wardrobe>,
}

-- the picture of a department and its glyph until the sheet is loaded
local ICONS: { [string]: { art: string, glyph: string } } = {
	look = { art = UiArt.hudIcon("wardrobe"), glyph = "❖" },
	effects = { art = UiArt.hudIcon("sk_fire"), glyph = "✽" },
	companions = { art = UiArt.hudIcon("crest_beast"), glyph = "♧" },
	marks = { art = UiArt.hudIcon("crown"), glyph = "★" },
	gestures = { art = UiArt.hudIcon("emotes"), glyph = "●" },
}
local ICON = 26
local ICON_RAIL = 36
local PAD = 15
local GAP = 4

local function Depts(scope: Scope, props: Props): Instance
	local m = props.Model
	local layout = props.Layout
	local rail = scope:Computed(function(use): boolean
		return use(layout).rail > 0
	end)
	local buttons: { Instance } = {}
	for i, group in Cosmetics.groups do
		local chosen = scope:Computed(function(use): boolean
			return use(m.group) == group.id
		end)
		local hovered = scope:Value(false)
		local label = Text.T(scope, `wardrobe.group.{group.id}`)
		local icon = ICONS[group.id]
		table.insert(
			buttons,
			scope:New("TextButton")({
				Name = group.id,
				LayoutOrder = i,
				Size = scope:Computed(function(use): UDim2
					if use(rail) then
						return UDim2.new(1, 0, 0, GearLayout.WARDROBE.railIcon)
					end
					local words = TextMeasure.width(use, use(label), Theme.Fonts.BodyBold, Theme.TextSize.Small + 1)
					local l = use(layout)
					return UDim2.fromOffset(2 * PAD + ICON + 8 + words, if use(chosen) then l.band else l.hit)
				end),
				AutoButtonColor = false,
				Text = "",
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(chosen) then Wood.Tokens.Raised else Wood.stoneFace(false, use(hovered))
				end),
				[OnEvent("MouseEnter")] = function()
					hovered:set(true)
				end,
				[OnEvent("MouseLeave")] = function()
					hovered:set(false)
				end,
				[OnEvent("Activated")] = function()
					Sounds.play("click")
					if Fusion.peek(m.group) ~= group.id or Fusion.peek(m.setsOpen) then
						m.setKind(
							if Fusion.peek(m.group) == group.id then Fusion.peek(m.kind) else Model.kindsOf(group.id)[1]
						)
					end
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = Theme.Stone.Edge,
					}),
					Wood.stoneLight(scope),
					ArtIcon(scope, {
						Key = icon.art,
						Glyph = icon.glyph,
						GlyphColor = scope:Computed(function(use): Color3
							return if use(chosen) then Wood.Tokens.Heading else Theme.Stone.TextMuted
						end),
						AnchorPoint = scope:Computed(function(use): Vector2
							return Vector2.new(if use(rail) then 0.5 else 0, 0.5)
						end),
						Position = scope:Computed(function(use): UDim2
							return if use(rail) then UDim2.fromScale(0.5, 0.5) else UDim2.new(0, PAD, 0.5, 0)
						end),
						Size = scope:Computed(function(use): UDim2
							local side = if use(rail) then ICON_RAIL else ICON
							return UDim2.fromOffset(side, side)
						end),
						Transparency = scope:Computed(function(use): number
							return if use(chosen) or use(hovered) then 0 else 0.2
						end),
						Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Large },
					}),
					scope:New("TextLabel")({
						Name = "Label",
						Position = UDim2.fromOffset(PAD + ICON + 8, 0),
						Size = UDim2.new(1, -(PAD + ICON + 8), 1, 0),
						BackgroundTransparency = 1,
						Visible = scope:Computed(function(use): boolean
							return not use(rail)
						end),
						Text = label,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small + 1,
						TextColor3 = scope:Computed(function(use): Color3
							return if use(chosen) then Wood.Tokens.Heading else Theme.Stone.TextMuted
						end),
						TextXAlignment = Enum.TextXAlignment.Left,
					}),
					-- the amber edge: over a tab, left of a rail's icon
					scope:New("Frame")({
						Name = "Mark",
						Size = scope:Computed(function(use): UDim2
							return if use(rail) then UDim2.new(0, 3, 1, 0) else UDim2.new(1, 0, 0, 3)
						end),
						BackgroundColor3 = Wood.Tokens.Amber,
						BorderSizePixel = 0,
						Visible = chosen,
						[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 2) }),
					}),
				},
			})
		)
	end
	return scope:New("Frame")({
		Name = "Depts",
		Position = scope:Computed(function(use): UDim2
			local r = use(layout).depts
			return UDim2.fromOffset(r.left, r.top)
		end),
		Size = scope:Computed(function(use): UDim2
			local r = use(layout).depts
			return UDim2.fromOffset(r.right - r.left, r.bottom - r.top)
		end),
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = scope:Computed(function(use): Enum.FillDirection
					return if use(rail) then Enum.FillDirection.Vertical else Enum.FillDirection.Horizontal
				end),
				VerticalAlignment = scope:Computed(function(use): Enum.VerticalAlignment
					return if use(rail) then Enum.VerticalAlignment.Top else Enum.VerticalAlignment.Bottom
				end),
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, GAP),
			}),
			buttons :: any,
		},
	})
end

return Depts
