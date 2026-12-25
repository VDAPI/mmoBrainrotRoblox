--!strict
-- A tile of the wardrobe's shelf (mock-up R03, docs/zespol/postac/OKNO.md): a clear picture on its thing's colour, a
-- small sign of its state in the corner (★ in use, ✓ owned, a lock for one to be won; nothing for one for sale) and a
-- bar with the name on one line and the state under it: "In use", "Owned", "◆ 1300", "◆ 1050 −30%" or where it is won.
-- Without a picture (its sheet waits for the upload) the thing's sign stands in a round badge on its colour; a dye is a
-- disc of its colour.
-- The tile keeps its instances while its thing stays on the shelf: everything in it follows `Item`.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.ArtIcon)
local CurrencyIcon = require(script.Parent.CurrencyIcon)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Sounds = require(script.Parent.Parent.Sounds)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local UiArtState = require(script.Parent.Parent.UiArtState)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

local WORN = UiArt.hudIcon("star") -- the sign of the thing in use

export type Sign = "worn" | "owned" | "locked"

export type Look = {
	name: string,
	line: string, -- the state's words ("" with a price)
	lineColor: "worn" | "owned" | "plain",
	sign: Sign?,
	price: number?,
	percent: number?, -- the offer of the week: 30 for −30%
	art: string?,
	artScale: number?, -- a sign instead of a picture (the lock of a closed set): its part of the picture's room
	icon: string, -- the glyph without a picture
	color: string, -- hex
	dim: boolean?, -- grey: owned, but not for this character
	swatch: boolean?, -- without a picture: a plain disc of the colour (a dye), no glyph
}

export type Props = {
	Look: UsedAs<Look?>,
	Selected: UsedAs<boolean>,
	Position: UsedAs<UDim2>?,
	LayoutOrder: UsedAs<number>?,
	Size: UsedAs<UDim2>,
	Picture: UsedAs<number>, -- the picture's height; the bar takes the rest
	Width: UsedAs<number>, -- the tile's width (the name's room)
	OnClick: () -> (),
	Name: string?,
}

local SIGN = 26
local NAME, NAME_MIN = 17, 15
local BADGE = 78 -- the round badge of a tile without a picture
local BLANK: Look = { name = "", line = "", lineColor = "plain", icon = "", color = UiPalette.neutral.swatch }

local LINE_COLOR: { [string]: Color3 } = {
	worn = Theme.Accent.Top,
	owned = Theme.Paper.Success,
	plain = Theme.Paper.Label,
}

local function LookTile(scope: Scope, props: Props): Instance
	local hovered = scope:Value(false)
	local look = scope:Computed(function(use): Look
		return use(props.Look) or BLANK
	end)
	local function of<T>(pick: (look: Look) -> T): Fusion.Computed<T>
		return scope:Computed(function(use): T
			return pick(use(look))
		end)
	end
	local pictured = scope:Computed(function(use): boolean
		return UiArtState.ready(use, use(look).art)
	end)
	local locked = of(function(l): boolean
		return l.sign == "locked"
	end)
	local tint = of(function(l): Color3
		local color = Theme.tint(l.color)
		return if l.dim then Theme.mix(color, Theme.Paper.Sunken, 0.7) else color
	end)
	local room = scope:Computed(function(use): number
		local width: number = use(props.Width)
		return width - 6
	end)
	local priceText = of(function(l): string
		return if l.price then Format.number(l.price) else ""
	end)

	-- the line under the name: the price or the state's words
	local words = scope:Computed(function(use): string
		return if use(look).price then use(priceText) else use(look).line
	end)
	local wordSize = scope:Computed(function(use): number
		return TextMeasure.fitSize(
			use,
			use(words),
			Theme.Fonts.BodyBold,
			Theme.TextSize.Caption + 1,
			Theme.TextSize.Tiny,
			use(room) + TextMeasure.SLACK
		)
	end)

	return scope:New("TextButton")({
		Name = props.Name or "LookTile",
		Position = props.Position,
		LayoutOrder = props.LayoutOrder,
		Size = props.Size,
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if use(props.Selected) then Theme.Paper.Selected else Theme.Paper.Sunken
		end),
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
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = scope:Computed(function(use): Color3
					return if use(props.Selected)
						then Theme.Accent.Top
						elseif use(hovered) then Theme.Brass.Frame
						else Theme.Paper.Rule
				end),
				Thickness = scope:Computed(function(use): number
					return if use(props.Selected) then Theme.Stroke.Thick else Theme.Stroke.Thin
				end),
			}),
			scope:New("Frame")({
				Name = "Picture",
				Size = scope:Computed(function(use): UDim2
					return UDim2.new(1, 0, 0, use(props.Picture))
				end),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return Theme.mix(use(tint), Theme.Paper.Border, 0.35)
				end),
				ClipsDescendants = true,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					-- the colour falls off to the board's navy at the bottom
					scope:New("UIGradient")({
						Rotation = 90,
						Color = ColorSequence.new(Theme.Plain, Theme.mix(Theme.Plain, Theme.Paper.Sunken, 0.78)),
					}),
					ArtIcon.Image(scope, {
						Key = of(function(l): string?
							return l.art
						end),
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = of(function(l): UDim2
							local scale = l.artScale
							return if scale then UDim2.fromScale(scale, scale) else UDim2.new(1, -8, 1, -4)
						end),
						ImageColor = scope:Computed(function(use): Color3?
							return if use(look).dim
								then Theme.mix(Theme.Plain, Theme.Shade, 0.6)
								elseif use(locked) then Theme.mix(Theme.Plain, Theme.Shade, 0.25)
								else nil
						end),
					}),
					scope:New("TextLabel")({
						Name = "Badge",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromOffset(BADGE, BADGE),
						Visible = scope:Computed(function(use): boolean
							return not use(pictured)
						end),
						BackgroundColor3 = scope:Computed(function(use): Color3
							return if use(look).swatch then use(tint) else Theme.mix(use(tint), Theme.Paper.Sunken, 0.7)
						end),
						Text = of(function(l): string
							return if l.swatch then "" else l.icon
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Title,
						TextColor3 = scope:Computed(function(use): Color3
							return Theme.mix(use(tint), Theme.Plain, if use(locked) then 0.4 else 0.7)
						end),
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
							scope:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Color = Theme.Brass.Frame,
								Thickness = Theme.Stroke.Normal,
								Transparency = 0.25,
							}),
						},
					}),
				},
			}),
			scope:New("Frame")({
				Name = "Sign",
				Position = UDim2.fromOffset(5, 5),
				Size = UDim2.fromOffset(SIGN, SIGN),
				Visible = of(function(l): boolean
					return l.sign ~= nil
				end),
				BackgroundColor3 = of(function(l): Color3
					return if l.sign == "owned" then Theme.Paper.Success else Theme.Paper.Sunken
				end),
				ZIndex = 3,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({
						Color = of(function(l): Color3
							return if l.sign == "worn" then Theme.Accent.Top else Theme.Shade
						end),
						Thickness = scope:Computed(function(use): number
							return if use(look).sign == "worn" then Theme.Stroke.Normal else Theme.Stroke.Thin
						end),
					}),
					ArtIcon.Image(scope, {
						-- the padlock, or the star of the one in use
						Key = scope:Computed(function(use): string?
							return if use(locked) then UiArt.hud("lock") else WORN
						end),
						Tint = scope:Computed(function(use): Color3?
							return if use(locked) then Theme.Paper.Label else nil
						end),
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromOffset(16, 16),
						Visible = scope:Computed(function(use): boolean
							return use(look).sign ~= "owned"
						end),
					}),
					scope:New("TextLabel")({
						Size = UDim2.fromScale(1, 1),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							local sign = use(look).sign
							if sign == "locked" then
								return if UiArtState.ready(use, UiArt.hud("lock")) then "" else "■"
							end
							if sign == "worn" then
								return if UiArtState.ready(use, WORN) then "" else "★"
							end
							return "✓"
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = of(function(l): Color3
							return if l.sign == "owned"
								then Theme.Shade
								elseif l.sign == "worn" then Theme.Accent.Top
								else Theme.Paper.Label
						end),
					}),
				},
			}),
			scope:New("Frame")({
				Name = "Bar",
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(0, use(props.Picture))
				end),
				Size = scope:Computed(function(use): UDim2
					local picture: number = use(props.Picture)
					return UDim2.new(1, 0, 1, -picture)
				end),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("TextLabel")({
						Name = "TileName",
						AnchorPoint = Vector2.new(0.5, 1),
						Position = UDim2.fromScale(0.5, 0.52),
						Size = scope:Computed(function(use): UDim2
							return UDim2.fromOffset(use(room), 20)
						end),
						BackgroundTransparency = 1,
						Text = of(function(l): string
							return l.name
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = scope:Computed(function(use): number
							return TextMeasure.fitSize(
								use,
								use(look).name,
								Theme.Fonts.BodyBold,
								NAME,
								NAME_MIN,
								use(room) + TextMeasure.SLACK
							)
						end),
						TextColor3 = Theme.Paper.Text,
					}),
					scope:New("Frame")({
						Name = "State",
						Position = UDim2.fromScale(0, 0.52),
						Size = UDim2.new(1, 0, 0, 19),
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								HorizontalAlignment = Enum.HorizontalAlignment.Center,
								VerticalAlignment = Enum.VerticalAlignment.Center,
								SortOrder = Enum.SortOrder.LayoutOrder,
								Padding = UDim.new(0, 5),
							}),
							CurrencyIcon(scope, {
								Currency = "dragon",
								LayoutOrder = 1,
								Size = scope:Computed(function(use): UDim2
									return if use(look).price then UDim2.fromOffset(16, 16) else UDim2.new()
								end),
							}),
							scope:New("TextLabel")({
								Name = "Words",
								LayoutOrder = 2,
								Size = scope:Computed(function(use): UDim2
									local width =
										TextMeasure.width(use, use(words), Theme.Fonts.BodyBold, use(wordSize))
									return UDim2.new(0, math.min(use(room), width), 1, 0)
								end),
								BackgroundTransparency = 1,
								Text = words,
								FontFace = Theme.Fonts.BodyBold,
								TextSize = wordSize,
								TextColor3 = of(function(l): Color3
									return if l.price then Theme.Paper.Link else LINE_COLOR[l.lineColor]
								end),
							}),
							scope:New("TextLabel")({
								Name = "Percent",
								LayoutOrder = 3,
								Visible = of(function(l): boolean
									return l.percent ~= nil
								end),
								Size = UDim2.fromOffset(44, 18),
								BackgroundColor3 = Theme.Wood.Danger,
								Text = of(function(l): string
									return if l.percent then `−{l.percent}%` else ""
								end),
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Caption,
								TextColor3 = Theme.Wood.DangerText,
								[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }),
							}),
						},
					}),
				},
			}),
		},
	})
end

return LookTile
