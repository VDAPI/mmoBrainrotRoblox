--!strict
-- One choice of the look picker as a picture: a head with the hairstyle, a beard, a strip of brows, a silhouette
-- (docs/zespol/kreator/okno/OKNO.md, "Miniatury"). The picture is a few flat layers cut from the sheets of
-- Data/LookTiles, the tinted ones in the picked skin, hair or paint colour, so a new colour repaints every tile at
-- once and nothing is drawn in 3D. Until the sheets are uploaded the tile says the choice's name.
-- (Components/LookTile is another thing: a tile of the wardrobe's shelf.)

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ClassLooks = require(ReplicatedStorage.Shared.Data.ClassLooks)
local CurrencyIcon = require(script.Parent.Parent.CurrencyIcon)
local Format = require(ReplicatedStorage.Shared.Util.Format)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local LookTileArt = require(ReplicatedStorage.Shared.Logic.LookTileArt)
local Model = require(script.Parent.Model)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Tooltip)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local VfxTextures = require(ReplicatedStorage.Shared.Data.VfxTextures)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type UsedAs<T> = Fusion.UsedAs<T>
type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Model: Model.Model,
	Field: string,
	Id: string,
	Position: UsedAs<UDim2>,
	Size: Fusion.StateObject<UDim2>, -- in pixels
	Disabled: UsedAs<boolean>?,
	Caption: boolean?, -- the name stays at the foot of the picture (the outfits)
}

-- Which field and list a layer's tint comes from.
local TINTS: { [string]: { field: string, list: { any } } } = {
	skin = { field = "skin", list = ClassLooks.SKINS },
	hair = { field = "hairColor", list = ClassLooks.HAIR_COLORS },
	paint = { field = "paintColor", list = ClassLooks.PAINT_COLORS },
}
local CHIP = 24 -- the price's plate
local GEM = 15
local CAPTION = 30

local function tintOf(use: Fusion.Use, m: Model.Model, kind: string?): Color3
	local source = if kind then TINTS[kind] else nil
	if not source then
		return Theme.Plain
	end
	local id = m.value(use, source.field)
	for _, entry in source.list do
		if entry.id == id then
			local c = Theme.tint(entry.color)
			local out = LookTileArt.tint(kind, { c.R, c.G, c.B })
			return Color3.new(out[1], out[2], out[3])
		end
	end
	return Theme.Plain
end

local function Tile(scope: Scope, props: Props): Instance
	local m, field, id = props.Model, props.Field, props.Id
	local selected = scope:Computed(function(use): boolean
		return m.value(use, field) == id
	end)
	local hovered = scope:Value(false)
	local off = scope:Computed(function(use): boolean
		return props.Disabled ~= nil and use(props.Disabled) == true
	end)
	local lock = scope:Computed(function(use)
		return m.lockOf(use, field, id)
	end)
	local name = scope:Computed(function(use): string
		return m.nameOf(use, field, id)
	end)

	-- (the page is built again for the other sex)
	local layers, focus = LookTileArt.layers(id, Fusion.peek(m.sex))
	-- the picture shows once all of it is there
	local drawn = scope:Computed(function(use): boolean
		if not layers then
			return false
		end
		for _, layer in layers do
			if not UiArtState.sheet(use, layer.sheet) then
				return false
			end
		end
		return true
	end)
	local captioned = scope:Computed(function(use): boolean
		return props.Caption == true and use(drawn)
	end)
	local pictures: { Instance } = {}
	for i, layer in (layers or {}) :: { LookTileArt.Layer } do
		local part = scope:Computed(function(use): { number }
			local size = use(props.Size)
			return { LookTileArt.crop(layer, size.X.Offset, size.Y.Offset, focus) }
		end)
		table.insert(
			pictures,
			scope:New("ImageLabel")({
				Name = `Layer{i}`,
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Visible = drawn,
				Image = scope:Computed(function(use): string
					return UiArtState.sheet(use, layer.sheet) or ""
				end),
				ImageRectOffset = scope:Computed(function(use): Vector2
					local r = use(part)
					return Vector2.new(r[1], r[2])
				end),
				ImageRectSize = scope:Computed(function(use): Vector2
					local r = use(part)
					return Vector2.new(r[3], r[4])
				end),
				ImageColor3 = scope:Computed(function(use): Color3
					return tintOf(use, m, layer.tint)
				end),
				ImageTransparency = scope:Computed(function(use): number
					return if use(off) then 0.5 else 0
				end),
				ZIndex = 1 + i,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			})
		)
	end

	local price = scope:Computed(function(use): string
		local def = use(lock)
		return if def then Format.number(m.priceOf(use, def)) else ""
	end)
	local glow = VfxTextures.get("glow")
	local tile = scope:New("TextButton")({
		Name = id,
		Position = props.Position,
		Size = props.Size,
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = scope:Computed(function(use): Color3
			if use(selected) then
				return Theme.mix(Theme.Paper.Raised, Theme.Paper.Border, 0.4)
			end
			return if use(hovered) then Theme.mix(Theme.Paper.Raised, Theme.Paper.Border, 0.2) else Theme.Paper.Raised
		end),
		ClipsDescendants = true,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			if not Fusion.peek(off) then
				Model.press(m, field, id)
			end
		end,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = scope:Computed(function(use): number
					return if use(selected) then Theme.Stroke.Thick else Theme.Stroke.Thin
				end),
				Color = scope:Computed(function(use): Color3
					return if use(selected) then Theme.Accent.Top else Theme.Paper.Rule
				end),
			}),
			-- the light behind the head
			scope:New("ImageLabel")({
				Name = "Glow",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.42),
				Size = UDim2.fromScale(1.5, 1.4),
				BackgroundTransparency = 1,
				Image = if glow then glow.id else "",
				ImageColor3 = Theme.Paper.Border,
				ImageTransparency = scope:Computed(function(use): number
					return if use(selected) then 0.25 else 0.5
				end),
				ZIndex = 1,
			}),
			pictures :: any,
			scope:New("TextLabel")({
				Name = "Label",
				Position = scope:Computed(function(use): UDim2
					return if use(captioned) then UDim2.new(0, 4, 1, -CAPTION) else UDim2.fromOffset(4, 2)
				end),
				Size = scope:Computed(function(use): UDim2
					if use(captioned) then
						return UDim2.new(1, -8, 0, CAPTION)
					end
					return UDim2.new(1, -8, 1, if use(lock) then -(CHIP + 4) else -4)
				end),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return props.Caption == true or not use(drawn)
				end),
				Text = name,
				TextWrapped = true,
				FontFace = Theme.Fonts.BodyMedium,
				TextSize = scope:Computed(function(use): number
					-- the longest word stays whole on a narrow tile
					local longest = ""
					for word in string.gmatch(use(name), "%S+") do
						if #word > #longest then
							longest = word
						end
					end
					local room = use(props.Size).X.Offset - 8
					return TextMeasure.fitSize(
						use,
						longest,
						Theme.Fonts.BodyMedium,
						Theme.TextSize.Small,
						Theme.TextSize.Tiny,
						room
					)
				end),
				TextTruncate = Enum.TextTruncate.AtEnd,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(off)
						then Theme.Paper.TextMuted
						elseif use(selected) then Theme.Paper.Heading
						else Theme.Paper.Text
				end),
				ZIndex = 8,
			}),
			-- the shade under the caption
			scope:New("Frame")({
				Name = "Foot",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(1, 0, 0, CAPTION),
				BackgroundColor3 = Theme.Paper.Sunken,
				BackgroundTransparency = 0.12,
				Visible = captioned,
				ZIndex = 7,
				[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			}),
			-- a paid choice the account does not own
			scope:New("Frame")({
				Name = "Price",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 3, 1, -3),
				Size = scope:Computed(function(use): UDim2
					local words = TextMeasure.width(use, use(price), Theme.Fonts.BodyBold, Theme.TextSize.Caption)
					return UDim2.fromOffset(5 + GEM + 3 + words + 6, CHIP)
				end),
				BackgroundColor3 = Theme.Shade,
				BackgroundTransparency = 0.15,
				Visible = scope:Computed(function(use): boolean
					return use(lock) ~= nil
				end),
				ZIndex = 9,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					CurrencyIcon(scope, {
						Currency = "dragon",
						AnchorPoint = Vector2.new(0, 0.5),
						Position = UDim2.new(0, 5, 0.5, 0),
						Size = UDim2.fromOffset(GEM, GEM),
						ZIndex = 9,
					}),
					scope:New("TextLabel")({
						Position = UDim2.fromOffset(5 + GEM + 3, 0),
						Size = UDim2.new(1, -(5 + GEM + 3), 1, 0),
						BackgroundTransparency = 1,
						Text = price,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Caption,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
						ZIndex = 9,
					}),
				},
			}),
		},
	}) :: GuiObject
	Tooltip.attach(scope, tile, name)
	return tile
end

return Tile
