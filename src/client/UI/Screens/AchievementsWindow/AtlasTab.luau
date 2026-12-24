--!strict
-- The Fish Atlas tab of the statistics book (owner 2026-12-16, round lowienie-R02, Logic/FishAtlas): a head with the
-- species count (one bar segment per spot), the legends and the spot titles; then every spot as a folding section
-- (name, level, water, its title, caught / all) with the species' tiles (a caught one: icon, name in its rarity colour,
-- the record's stars; an unknown one: "???", a legend "shoal") and the spot's finds. A tile opens the fish's card on the
-- right (a phone: a sheet over the window): where it lives, how many were caught, the record, the value and the size of
-- three stars. The window computes no rule of its own.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Button = require(script.Parent.Parent.Parent.Components.Button)
local CatchCard = require(script.Parent.Parent.CatchCard)
local Context = require(script.Parent.Context)
local FishAtlas = require(ReplicatedStorage.Shared.Logic.FishAtlas)
local FishAtlasData = require(ReplicatedStorage.Shared.Data.FishAtlas)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local ItemIcon = require(script.Parent.Parent.Parent.Components.ItemIcon)
local ItemText = require(script.Parent.Parent.Parent.ItemText)
local Items = require(ReplicatedStorage.Shared.Data.Items)
local LeadIcon = require(script.Parent.Parent.Parent.Components.LeadIcon)
local Sounds = require(script.Parent.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local WorldLayout = require(ReplicatedStorage.Shared.Logic.WorldLayout)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Atlas = {
	data: Fusion.Computed<FishAtlas.Atlas>,
	fish: Fusion.Value<string?>, -- the chosen species
	sheet: Fusion.Value<boolean>, -- phone: the fish's sheet is open
}

local AtlasTab = {}
AtlasTab.TAB = "fish"
AtlasTab.GLYPH = "≈"
local CHIP_ART = 18

local B = WorldLayout.STATS_BOOK
local GAP = 6
local BACK = 44
local HEAD = 64
local SPOT = 40
local FINDS = 34
local LINE = Theme.TextSize.Small + 2
local NAME_MIN = 12
local LEGEND = Theme.FishBoard.Legend

local function nameKey(id: string): string
	return `item.{id}.name`
end

local function colorOf(id: string): Color3
	local def = Items.get(id)
	local rarity = if def then (def :: any).rarity else nil
	if (rarity or 1) >= 5 then
		return LEGEND
	end
	return ItemText.rarityColor(rarity)
end

function AtlasTab.state(scope: Scope): Atlas
	local raw = State.Value({ "character", "fishAtlas" })
	return {
		data = scope:Computed(function(use): FishAtlas.Atlas
			local atlas = use(raw)
			return if type(atlas) == "table" then atlas :: any else {}
		end),
		fish = scope:Value(nil :: string?),
		sheet = scope:Value(false),
	}
end

local function visible(scope: Scope, ctx: Context.Ctx): Fusion.Computed<boolean>
	return scope:Computed(function(use): boolean
		return use(ctx.tab) == AtlasTab.TAB
	end)
end

local function label(s: Scope, props: { [any]: any }): Instance
	local base: { [any]: any } = {
		BackgroundTransparency = 1,
		FontFace = Theme.Fonts.BodyMedium,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Paper.Text,
		TextXAlignment = Enum.TextXAlignment.Left,
		TextTruncate = Enum.TextTruncate.AtEnd,
	}
	for k, v in props do
		base[k] = v
	end
	return s:New("TextLabel")(base)
end

-- `art`: a picture before the text (UiArt key).
local function chip(
	s: Scope,
	order: number,
	text: Fusion.UsedAs<string>,
	color: Fusion.UsedAs<Color3>?,
	art: string?,
	dim: Fusion.UsedAs<number>?
): Instance
	local out = s:New("TextLabel")({
		LayoutOrder = order,
		AutomaticSize = Enum.AutomaticSize.X,
		Size = UDim2.fromOffset(0, 24),
		BackgroundColor3 = Theme.Paper.Sunken,
		Text = text,
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Small,
		TextColor3 = color or Theme.Paper.Label,
		TextXAlignment = Enum.TextXAlignment.Left,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Paper.Rule,
			}),
			s:New("UIPadding")({
				PaddingLeft = UDim.new(0, if art then 8 + CHIP_ART + 4 else 8),
				PaddingRight = UDim.new(0, 8),
			}),
		},
	})
	return if art
		then LeadIcon(s, out, { Key = art, Glyph = "★", Color = color, Side = CHIP_ART, Dim = dim })
		else out
end

-- The head: "Fish atlas 9 / 17 species", one bar segment per spot, legends and titles.
local function head(s: Scope, atlas: Atlas, phone: boolean): Instance
	local totals = s:Computed(function(use)
		return FishAtlas.totals(use(atlas.data))
	end)
	local segments: { Instance } = {
		s:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			Padding = UDim.new(0, 4),
			SortOrder = Enum.SortOrder.LayoutOrder,
		}),
	}
	local count = #FishAtlasData.SPOTS
	for i, spotId in FishAtlasData.SPOTS do
		local view = s:Computed(function(use)
			return FishAtlas.spot(use(atlas.data), spotId)
		end)
		table.insert(
			segments,
			s:New("Frame")({
				LayoutOrder = i,
				Size = UDim2.new(1 / count, -4, 1, 0),
				BackgroundColor3 = Theme.Resource.Track,
				BorderSizePixel = 0,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					s:New("Frame")({
						Size = s:Computed(function(use): UDim2
							local v = use(view)
							local pct = if v and #v.species > 0 then v.caught / #v.species else 0
							return UDim2.fromScale(pct, 1)
						end),
						BackgroundColor3 = Theme.Brass.Bright,
						BorderSizePixel = 0,
						[Children] = { s:New("UICorner")({ CornerRadius = Theme.Corner.Round }) },
					}),
				},
			})
		)
	end
	return s:New("Frame")({
		Name = "Head",
		LayoutOrder = 0,
		Size = UDim2.new(1, 0, 0, if phone then HEAD + 28 else HEAD),
		BackgroundColor3 = Theme.Paper.Raised,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIPadding")({
				PaddingTop = UDim.new(0, 8),
				PaddingBottom = UDim.new(0, 8),
				PaddingLeft = UDim.new(0, 10),
				PaddingRight = UDim.new(0, 10),
			}),
			label(s, {
				Name = "Count",
				Size = UDim2.new(if phone then 1 else 0.5, 0, 0, 26),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Heading,
				Text = s:Computed(function(use): string
					local t = use(totals)
					return Text.get(use, "atlas.count", { caught = t.caught, total = t.total })
				end),
			}),
			s:New("Frame")({
				Name = "Bar",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.fromScale(0, 1),
				Size = UDim2.new(if phone then 1 else 0.5, 0, 0, 8),
				BackgroundTransparency = 1,
				[Children] = segments,
			}),
			s:New("Frame")({
				Name = "Chips",
				AnchorPoint = Vector2.new(1, 0),
				Position = if phone then UDim2.new(1, 0, 0, 30) else UDim2.fromScale(1, 0),
				Size = UDim2.new(if phone then 1 else 0.5, 0, 0, 24),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						HorizontalAlignment = if phone
							then Enum.HorizontalAlignment.Left
							else Enum.HorizontalAlignment.Right,
						Padding = UDim.new(0, GAP),
						SortOrder = Enum.SortOrder.LayoutOrder,
					}),
					chip(
						s,
						1,
						s:Computed(function(use): string
							local t = use(totals)
							return Text.get(use, "atlas.legends", { n = t.legends, max = t.legendsTotal })
						end),
						LEGEND
					),
					chip(
						s,
						2,
						s:Computed(function(use): string
							local t = use(totals)
							return Text.get(use, "atlas.titles", { n = t.titles, max = t.titlesTotal })
						end)
					),
				},
			}),
		},
	})
end

-- One species' tile.
local function tile(s: Scope, atlas: Atlas, id: string, legend: boolean, order: number, touch: boolean): Instance
	local hovered = s:Value(false)
	local known = s:Computed(function(use): boolean
		return FishAtlas.has(use(atlas.data), id)
	end)
	local selected = s:Computed(function(use): boolean
		return use(atlas.fish) == id
	end)
	local w, h = 84, 96
	return s:New("TextButton")({
		Name = id,
		LayoutOrder = order,
		Size = UDim2.fromOffset(w, h),
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = s:Computed(function(use): Color3
			if use(selected) then
				return Theme.Paper.Selected
			end
			return if use(hovered) then Theme.Paper.Hover else Theme.Paper.Raised
		end),
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
		end,
		[OnEvent("Activated")] = function()
			Sounds.play("click")
			atlas.fish:set(id)
			if touch then
				atlas.sheet:set(true)
			end
		end,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = s:Computed(function(use): number
					return if use(selected) or legend then Theme.Stroke.Normal else Theme.Stroke.Thin
				end),
				Color = s:Computed(function(use): Color3
					if use(selected) then
						return Theme.Brass.Bright
					end
					return if legend then LEGEND else Theme.Paper.Border
				end),
			}),
			s:New("Frame")({
				Name = "Medallion",
				AnchorPoint = Vector2.new(0.5, 0),
				Position = UDim2.new(0.5, 0, 0, 6),
				Size = UDim2.fromOffset(44, 44),
				BackgroundColor3 = Theme.Paper.Sunken,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					ItemIcon(s, {
						Def = s:Computed(function(use): Items.ItemDef?
							return if use(known) then Items.get(id) else nil
						end),
						Size = UDim2.fromOffset(36, 36),
						Position = UDim2.fromScale(0.5, 0.5),
						AnchorPoint = Vector2.new(0.5, 0.5),
						Visible = known,
					}),
					label(s, {
						Size = UDim2.fromScale(1, 1),
						Visible = s:Computed(function(use): boolean
							return not use(known)
						end),
						Text = "?",
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Title,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Center,
					}),
				},
			}),
			label(s, {
				Name = "Name",
				Position = UDim2.fromOffset(4, 54),
				Size = UDim2.new(1, -8, 0, LINE * 2),
				TextWrapped = true,
				TextScaled = true,
				TextTruncate = Enum.TextTruncate.None,
				TextXAlignment = Enum.TextXAlignment.Center,
				TextYAlignment = Enum.TextYAlignment.Top,
				FontFace = Theme.Fonts.BodyBold,
				Text = s:Computed(function(use): string
					return if use(known) then Text.get(use, nameKey(id)) else "???"
				end),
				TextColor3 = s:Computed(function(use): Color3
					return if use(known) then colorOf(id) else Theme.Paper.TextMuted
				end),
				[Children] = {
					s:New("UITextSizeConstraint")({ MaxTextSize = Theme.TextSize.Small, MinTextSize = NAME_MIN }),
				},
			}),
			label(s, {
				Name = "Stars",
				AnchorPoint = Vector2.new(0, 1),
				Position = UDim2.new(0, 4, 1, -4),
				Size = UDim2.new(1, -8, 0, LINE),
				TextXAlignment = Enum.TextXAlignment.Center,
				TextColor3 = s:Computed(function(use): Color3
					return if use(known) then Theme.Brass.Bright else Theme.Paper.TextMuted
				end),
				Text = s:Computed(function(use): string
					local data = use(atlas.data)
					if not FishAtlas.has(data, id) then
						return if legend then Text.get(use, "atlas.shoal") else ""
					end
					local entry = data[id]
					return CatchCard.stars(FishAtlas.stars(id, entry and entry.kg))
				end),
			}),
		},
	})
end

local function findsRow(s: Scope, view: FishAtlas.SpotView, order: number): Instance?
	if #view.finds == 0 then
		return nil
	end
	local kids: { any } = {
		s:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			VerticalAlignment = Enum.VerticalAlignment.Center,
			Padding = UDim.new(0, GAP),
			SortOrder = Enum.SortOrder.LayoutOrder,
		}),
		s:New("UIPadding")({ PaddingLeft = UDim.new(0, 8), PaddingRight = UDim.new(0, 8) }),
		label(s, {
			LayoutOrder = 0,
			AutomaticSize = Enum.AutomaticSize.X,
			Size = UDim2.fromOffset(0, 24),
			FontFace = Theme.Fonts.BodyBold,
			TextColor3 = Theme.Paper.Label,
			Text = Text.T(s, "atlas.finds"),
		}),
	}
	for i, id in view.finds do
		table.insert(
			kids,
			chip(
				s,
				i,
				s:Computed(function(use): string
					return Text.get(use, nameKey(id))
				end),
				Theme.Paper.Text
			)
		)
	end
	return s:New("Frame")({
		Name = "Finds",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, FINDS),
		BackgroundColor3 = Theme.Paper.Sunken,
		ClipsDescendants = true,
		[Children] = kids,
	})
end

-- One spot: its folding header, the tiles and the finds.
local function spotSection(s: Scope, atlas: Atlas, spotId: string, order: number, touch: boolean): Instance?
	local first = FishAtlas.spot(Fusion.peek(atlas.data), spotId)
	if not first then
		return nil
	end
	local view = s:Computed(function(use): FishAtlas.SpotView
		return FishAtlas.spot(use(atlas.data), spotId) or first
	end)
	local open = s:Value(not first.done)
	local tiles: { any } = {
		s:New("UIGridLayout")({
			CellSize = UDim2.fromOffset(84, 96),
			CellPadding = UDim2.fromOffset(GAP, GAP),
			SortOrder = Enum.SortOrder.LayoutOrder,
		}),
	}
	for i, id in first.species do
		table.insert(tiles, tile(s, atlas, id, id == first.legend, i, touch))
	end
	local titleKey = if first.title then `title.{first.title}` else nil
	return s:New("Frame")({
		Name = spotId,
		LayoutOrder = order,
		AutomaticSize = Enum.AutomaticSize.Y,
		Size = UDim2.fromScale(1, 0),
		BackgroundTransparency = 1,
		[Children] = {
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, GAP) }),
			s:New("TextButton")({
				Name = "Header",
				LayoutOrder = 0,
				Size = UDim2.new(1, 0, 0, SPOT),
				AutoButtonColor = false,
				Text = "",
				BackgroundColor3 = Theme.Paper.Raised,
				[OnEvent("Activated")] = function()
					Sounds.play("click")
					open:set(not Fusion.peek(open))
				end,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = s:Computed(function(use): Color3
							return if use(view).done then Theme.Brass.Bright else Theme.Paper.Rule
						end),
					}),
					s:New("Frame")({
						Name = "Left",
						Size = UDim2.new(1, -90, 1, 0),
						BackgroundTransparency = 1,
						ClipsDescendants = true,
						[Children] = {
							s:New("UIListLayout")({
								FillDirection = Enum.FillDirection.Horizontal,
								VerticalAlignment = Enum.VerticalAlignment.Center,
								Padding = UDim.new(0, GAP),
								SortOrder = Enum.SortOrder.LayoutOrder,
							}),
							s:New("UIPadding")({ PaddingLeft = UDim.new(0, 10) }),
							label(s, {
								LayoutOrder = 1,
								AutomaticSize = Enum.AutomaticSize.X,
								Size = UDim2.fromOffset(0, 24),
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Body,
								TextColor3 = Theme.Paper.Heading,
								Text = s:Computed(function(use): string
									local mark = if use(open) then "▼" else "▶"
									return `{mark}  {Text.get(use, `gather.fishing_{spotId}`)}`
								end),
							}),
							chip(
								s,
								2,
								s:Computed(function(use): string
									return Text.get(use, "atlas.level", { level = first.level })
								end)
							),
							chip(s, 3, Text.T(s, `atlas.water.{first.water}`), Theme.Paper.Link),
							(if titleKey
								then chip(
									s,
									4,
									s:Computed(function(use): string
										local name = Text.get(use, titleKey)
										return if use(view).done then `{name} ✓` else name
									end),
									s:Computed(function(use): Color3
										return if use(view).done then Theme.Brass.Bright else Theme.Paper.TextMuted
									end),
									UiArt.hudIcon("title"),
									s:Computed(function(use): number
										return if use(view).done then 0 else 0.4
									end)
								)
								else nil) :: any,
						} :: any,
					}),
					label(s, {
						Name = "Count",
						AnchorPoint = Vector2.new(1, 0.5),
						Position = UDim2.new(1, -10, 0.5, 0),
						Size = UDim2.fromOffset(76, 24),
						FontFace = Theme.Fonts.BodyBold,
						TextXAlignment = Enum.TextXAlignment.Right,
						TextColor3 = s:Computed(function(use): Color3
							return if use(view).done then Theme.Brass.Bright else Theme.Paper.Label
						end),
						Text = s:Computed(function(use): string
							local v = use(view)
							return `{v.caught}/{#v.species}`
						end),
					}),
				},
			}),
			s:New("Frame")({
				Name = "Tiles",
				LayoutOrder = 1,
				AutomaticSize = Enum.AutomaticSize.Y,
				Size = UDim2.fromScale(1, 0),
				BackgroundTransparency = 1,
				Visible = open,
				[Children] = tiles,
			}),
			(function(): Instance?
				local row = findsRow(s, first, 2)
				if row then
					(row :: any).Visible = open
				end
				return row
			end)() :: any,
		},
	})
end

function AtlasTab.list(scope: Scope, ctx: Context.Ctx, atlas: Atlas, device: WorldLayout.Device): Instance
	local phone = device == "phone"
	local touch = device ~= "pc"
	local kids: { any } = {
		scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, B.gap) }),
		scope:New("UIPadding")({
			PaddingTop = UDim.new(0, Theme.Stroke.Normal),
			PaddingBottom = UDim.new(0, Theme.Stroke.Normal),
			PaddingLeft = UDim.new(0, Theme.Stroke.Normal),
			PaddingRight = UDim.new(0, B.scroll - 6),
		}),
		head(scope, atlas, phone),
	}
	for i, spotId in FishAtlasData.SPOTS do
		local section = spotSection(scope, atlas, spotId, i, touch)
		if section then
			table.insert(kids, section)
		end
	end
	return scope:New("ScrollingFrame")({
		Name = "Atlas",
		Size = UDim2.fromScale(1, 1),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 6,
		ScrollBarImageColor3 = Theme.Paper.Label,
		Visible = visible(scope, ctx),
		[Children] = kids,
	})
end

-- One "label ... value" row of the fish's card.
local function row(s: Scope, order: number, key: string, value: Fusion.UsedAs<string>): Instance
	return s:New("Frame")({
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, 30),
		BackgroundTransparency = 1,
		[Children] = {
			label(s, {
				Size = UDim2.fromScale(0.45, 1),
				TextColor3 = Theme.Paper.TextMuted,
				Text = Text.T(s, key),
			}),
			label(s, {
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.fromScale(0.55, 1),
				FontFace = Theme.Fonts.BodyBold,
				TextXAlignment = Enum.TextXAlignment.Right,
				Text = value,
			}),
		},
	})
end

-- The chosen fish's card (the panel and the phone's sheet).
local function details(s: Scope, atlas: Atlas, top: number): Instance
	local chosen = s:Computed(function(use): string?
		return use(atlas.fish)
	end)
	local known = s:Computed(function(use): boolean
		local id = use(chosen)
		return id ~= nil and FishAtlas.has(use(atlas.data), id)
	end)
	local function entryOf(use: Fusion.Use): FishAtlas.Entry?
		local id = use(chosen)
		return if id then use(atlas.data)[id] else nil
	end
	return s:New("ScrollingFrame")({
		Name = "Details",
		Position = UDim2.fromOffset(0, top),
		Size = UDim2.new(1, 0, 1, -top),
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		BorderSizePixel = 0,
		ScrollBarThickness = 4,
		ScrollBarImageColor3 = Theme.Paper.Label,
		[Children] = {
			s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 4) }),
			label(s, {
				Name = "Hint",
				LayoutOrder = 0,
				Size = UDim2.new(1, 0, 0, LINE * 3),
				TextWrapped = true,
				TextColor3 = Theme.Paper.TextMuted,
				Visible = s:Computed(function(use): boolean
					return use(chosen) == nil
				end),
				Text = Text.T(s, "atlas.pick"),
			}),
			s:New("Frame")({
				Name = "Medallion",
				LayoutOrder = 1,
				Size = UDim2.new(1, 0, 0, 96),
				BackgroundColor3 = Theme.Paper.Sunken,
				Visible = s:Computed(function(use): boolean
					return use(chosen) ~= nil
				end),
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					ItemIcon(s, {
						Def = s:Computed(function(use): Items.ItemDef?
							local id = use(chosen)
							return if id and use(known) then Items.get(id) else nil
						end),
						Size = UDim2.fromOffset(72, 72),
						Position = UDim2.fromScale(0.5, 0.5),
						AnchorPoint = Vector2.new(0.5, 0.5),
						Visible = known,
					}),
					label(s, {
						Size = UDim2.fromScale(1, 1),
						Visible = s:Computed(function(use): boolean
							return not use(known)
						end),
						Text = "?",
						FontFace = Theme.Fonts.Display,
						TextSize = Theme.TextSize.Title,
						TextColor3 = Theme.Paper.TextMuted,
						TextXAlignment = Enum.TextXAlignment.Center,
					}),
				},
			}),
			label(s, {
				Name = "Title",
				LayoutOrder = 2,
				Size = UDim2.new(1, 0, 0, 30),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Body + 2,
				Visible = s:Computed(function(use): boolean
					return use(chosen) ~= nil
				end),
				Text = s:Computed(function(use): string
					local id = use(chosen)
					if not id then
						return ""
					end
					return if use(known) then Text.get(use, nameKey(id)) else "???"
				end),
				TextColor3 = s:Computed(function(use): Color3
					local id = use(chosen)
					return if id and use(known) then colorOf(id) else Theme.Paper.TextMuted
				end),
			}),
			label(s, {
				Name = "Homes",
				LayoutOrder = 3,
				Size = UDim2.new(1, 0, 0, LINE * 2),
				TextWrapped = true,
				TextTruncate = Enum.TextTruncate.None,
				TextColor3 = Theme.Paper.Label,
				Visible = s:Computed(function(use): boolean
					return use(chosen) ~= nil
				end),
				Text = s:Computed(function(use): string
					local id = use(chosen)
					if not id then
						return ""
					end
					local names = {}
					for _, spotId in FishAtlas.homes(id) do
						table.insert(names, Text.get(use, `gather.fishing_{spotId}`))
					end
					return table.concat(names, " · ")
				end),
			}),
			label(s, {
				Name = "Desc",
				LayoutOrder = 4,
				AutomaticSize = Enum.AutomaticSize.Y,
				Size = UDim2.fromScale(1, 0),
				TextWrapped = true,
				TextTruncate = Enum.TextTruncate.None,
				TextColor3 = Theme.Paper.TextMuted,
				Visible = known,
				Text = s:Computed(function(use): string
					local id = use(chosen)
					return if id and use(known) then Text.get(use, `item.{id}.desc`) else ""
				end),
			}),
			s:New("Frame")({
				Name = "Rows",
				LayoutOrder = 5,
				AutomaticSize = Enum.AutomaticSize.Y,
				Size = UDim2.fromScale(1, 0),
				BackgroundColor3 = Theme.Paper.Sunken,
				Visible = known,
				[Children] = {
					s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					s:New("UIPadding")({
						PaddingTop = UDim.new(0, 4),
						PaddingBottom = UDim.new(0, 4),
						PaddingLeft = UDim.new(0, 8),
						PaddingRight = UDim.new(0, 8),
					}),
					s:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder }),
					row(
						s,
						1,
						"atlas.caught",
						s:Computed(function(use): string
							local entry = entryOf(use)
							return tostring(if entry then entry.n else 0)
						end)
					),
					row(
						s,
						2,
						"atlas.record",
						s:Computed(function(use): string
							local entry = entryOf(use)
							local id = use(chosen)
							if not entry or not entry.kg or not id then
								return "—"
							end
							return `{CatchCard.kgText(use, entry.kg)} kg {CatchCard.stars(FishAtlas.stars(id, entry.kg))}`
						end)
					),
					row(
						s,
						3,
						"atlas.value",
						s:Computed(function(use): string
							local id = use(chosen)
							local def = if id then Items.get(id) else nil
							local price = if def then (def :: any).price or 0 else 0
							return Text.get(use, "fish.card.value", { gold = price })
						end)
					),
					row(
						s,
						4,
						"atlas.size",
						s:Computed(function(use): string
							local id = use(chosen)
							local size = if id then FishAtlasData.SIZES[id] else nil
							if not size then
								return "—"
							end
							local kg = size.min + (size.max - size.min) * FishAtlasData.STAR3
							return Text.get(use, "atlas.sizeLine", { kg = CatchCard.kgText(use, kg) })
						end)
					),
				},
			}),
			label(s, {
				Name = "Where",
				LayoutOrder = 6,
				AutomaticSize = Enum.AutomaticSize.Y,
				Size = UDim2.fromScale(1, 0),
				TextWrapped = true,
				TextTruncate = Enum.TextTruncate.None,
				TextColor3 = Theme.Paper.TextMuted,
				Visible = s:Computed(function(use): boolean
					return use(chosen) ~= nil and not use(known)
				end),
				Text = Text.T(s, "atlas.unknown"),
			}),
		},
	})
end

function AtlasTab.panel(scope: Scope, ctx: Context.Ctx, atlas: Atlas, width: number): Instance
	return scope:New("Frame")({
		Name = "AtlasDetails",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromScale(1, 0),
		Size = UDim2.new(0, width, 1, 0),
		BackgroundColor3 = Theme.Paper.Raised,
		Visible = visible(scope, ctx),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Paper.Border,
			}),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, Theme.Padding.Medium),
				PaddingBottom = UDim.new(0, Theme.Padding.Medium),
				PaddingLeft = UDim.new(0, Theme.Padding.Medium),
				PaddingRight = UDim.new(0, Theme.Padding.Medium),
			}),
			details(scope, atlas, 0),
		},
	})
end

-- A phone: the fish's card as a sheet over the window (Back on top).
function AtlasTab.sheet(scope: Scope, ctx: Context.Ctx, atlas: Atlas): Instance
	return scope:New("TextButton")({
		Name = "AtlasSheet",
		Size = UDim2.fromScale(1, 1),
		AutoButtonColor = false,
		BackgroundColor3 = Theme.Paper.Surface,
		Text = "",
		ZIndex = 10,
		Visible = scope:Computed(function(use): boolean
			return use(ctx.tab) == AtlasTab.TAB and use(atlas.sheet) and use(atlas.fish) ~= nil
		end),
		[OnEvent("Activated")] = function() end,
		[Children] = {
			Button(scope, {
				Size = UDim2.fromOffset(BACK + 72, BACK),
				Variant = "secondary",
				TextSize = Theme.TextSize.Small,
				Text = scope:Computed(function(use): string
					return `← {Text.get(use, "ach.back")}`
				end),
				OnClick = function()
					atlas.sheet:set(false)
				end,
			}),
			details(scope, atlas, BACK + GAP),
		},
	})
end

return AtlasTab
