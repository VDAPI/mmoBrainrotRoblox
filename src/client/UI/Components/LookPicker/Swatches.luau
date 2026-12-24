--!strict
-- A row of colours of the look picker (hair, eyes, skin, paint): round swatches in a touch target each, the picked one
-- in an amber ring, a paid one the account does not own with a small lock. The hair colours the hairstyle does not
-- offer are dimmed and say so (hair fixes 2026-10-31). The swatches stand where the section of Logic/LookLayout puts
-- them; the caller gives the frame they lie in.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.ArtIcon)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local LookLayout = require(ReplicatedStorage.Shared.Logic.LookLayout)
local Model = require(script.Parent.Model)
local RectPlace = require(script.Parent.Parent.Parent.RectPlace)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Model: Model.Model,
	Section: (use: Fusion.Use) -> LookLayout.Section, -- in the coordinates of the frame the swatches lie in
}

local DISC, DISC_NARROW = 36, 32 -- the drawn circle, in a cell of 54 and of 42
local LOCK = 18

local function Swatches(scope: Scope, props: Props): { Instance }
	local m = props.Model
	local field = props.Section(Fusion.peek :: any).field
	local out: { Instance } = {}
	for i, entry in m.list(Fusion.peek :: any, field) do
		local id = entry.id
		local selected = scope:Computed(function(use): boolean
			return m.value(use, field) == id
		end)
		local available = scope:Computed(function(use): boolean
			return m.offered(use, field, id)
		end)
		local at, extent = RectPlace.new(scope, function(use)
			return LookLayout.cell(props.Section(use), i)
		end)
		local cell = scope:New("TextButton")({
			Name = id,
			Position = at,
			Size = extent,
			BackgroundTransparency = 1,
			Text = "",
			[OnEvent("Activated")] = function()
				Model.press(m, field, id)
			end,
			[Children] = {
				scope:New("Frame")({
					Name = "Disc",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = scope:Computed(function(use): UDim2
						local side = if use(extent).X.Offset < 48 then DISC_NARROW else DISC
						return UDim2.fromOffset(side, side)
					end),
					BackgroundColor3 = Theme.tint(entry.color :: string),
					BackgroundTransparency = scope:Computed(function(use): number
						return if use(available) then 0 else 0.75
					end),
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
						scope:New("UIStroke")({
							Thickness = scope:Computed(function(use): number
								return if use(selected) then Theme.Stroke.Thick + 1 else Theme.Stroke.Normal
							end),
							Color = scope:Computed(function(use): Color3
								return if use(selected) then Theme.Accent.Top else Theme.Paper.Border
							end),
							Transparency = scope:Computed(function(use): number
								return if use(available) or use(selected) then 0 else 0.6
							end),
						}),
						-- the light from the upper left
						scope:New("UIGradient")({
							Rotation = 55,
							Color = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Shade, 0.22)),
						}),
					},
				}),
				scope:New("Frame")({
					Name = "Lock",
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.new(0.5, 13, 0.5, 13),
					Size = UDim2.fromOffset(LOCK, LOCK),
					BackgroundColor3 = Theme.Shade,
					Visible = scope:Computed(function(use): boolean
						return m.lockOf(use, field, id) ~= nil
					end),
					ZIndex = 2,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
						ArtIcon(scope, {
							Key = UiArt.hud("lock"),
							Glyph = "■",
							Tint = Theme.Paper.Text,
							GlyphColor = Theme.Paper.Text,
							AnchorPoint = Vector2.new(0.5, 0.5),
							Position = UDim2.fromScale(0.5, 0.5),
							Size = UDim2.fromOffset(12, 12),
							ZIndex = 2,
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Tiny },
						}) :: any,
					},
				}),
			},
		}) :: GuiObject
		Tooltip.attach(
			scope,
			cell,
			scope:Computed(function(use): string
				local name = m.nameOf(use, field, id)
				return if use(available) then name else `{name} ({Text.get(use, "look.hairColor.notOffered")})`
			end)
		)
		table.insert(out, cell)
	end
	return out
end

return Swatches
