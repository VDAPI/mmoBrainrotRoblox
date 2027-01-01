--!strict
-- Side panels of the world map window: the map list (S22: region -> map -> caves in the band colour of the
-- player's level, its levels in a column on the right, the areas of the selected map under it), the band legend with
-- "Show only recommended" (S22), the filter panel (owner 2026-10-20 "Mapa": one chip per symbol category with its
-- symbol and count, All / None, collapsible; it replaced the S25 service chips and the layer toggles) and the bottom
-- bar (zoom, "Centre on me"). S101: the world event's glyph after its map and its hunting ground.
-- UI review 4 (2027-01-01): the legend is a line of the filter panel (the chips already name the signs).
-- Owner 2026-12-15 (audit R01 mapa-okno P5, P6): nine filter chips instead of seventeen (Logic/MapMarkers.FILTERS) and
-- a symbol legend: the nine symbols as on the map (shape and sign = kind) and the five level colours (colour = level),
-- the words behind the legend's (i).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local AreaProfileText = require(script.Parent.Parent.Parent.AreaProfileText)
local AreaProfiles = require(ReplicatedStorage.Shared.Data.AreaProfiles)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Canvas = require(script.Parent.Canvas)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Device = require(script.Parent.Parent.Parent.Device)
local InfoTip = require(script.Parent.Parent.Parent.Components.InfoTip)
local LevelBand = require(ReplicatedStorage.Shared.Logic.LevelBand)
local MapMarkers = require(ReplicatedStorage.Shared.Logic.MapMarkers)
local MapSymbol = require(script.Parent.Parent.Parent.MapSymbol)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)
local WorldEvents = require(ReplicatedStorage.Shared.Logic.WorldEvents)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local Panels = {}

local REGIONS = {
	{ "city" },
	{ "meadows", "meadows_hideout", "meadows_burrow", "meadows_cave" },
	{ "duskwood", "duskwood_den", "duskwood_barrow", "duskwood_cave" },
	{ "ashen", "ashen_mine", "ashen_lair", "ashen_cave" },
	{ "frostpeak", "frostpeak_grotto", "frostpeak_hold", "frostpeak_cave" },
	{ "coast" }, -- Wybrzeże Mgieł (no caves yet)
}

export type ListProps = {
	Selected: Fusion.UsedAs<string>, -- the map in view: its areas are listed under it
	OnMap: (id: string) -> (),
	MapId: Fusion.UsedAs<string?>,
	Level: Fusion.UsedAs<number?>,
	Highlight: Fusion.UsedAs<string?>,
	OnArea: (area: Areas.Area) -> (),
}

-- A small picture at the right end of a list row (rich text holds none).
type Sign = { key: string, glyph: string, color: Color3 }
local SIGN = 18

-- S101: the world event's sign when the event is on `mapId` (and on `areaId`, when given).
local function eventSign(event: any, mapId: string, areaId: string?): Sign?
	if type(event) ~= "table" or event.map ~= mapId or (areaId ~= nil and event.area ~= areaId) then
		return nil
	end
	local def = WorldEvents.kindOf(event.kind)
	return if def then { key = def.art, glyph = def.glyph, color = Theme.readable(def.color, "paper") } else nil
end

-- S149b: the world boss's sign on its map's row while it wakes, fights or has just fallen.
local function bossSign(branch: any, mapId: string): Sign?
	if type(branch) ~= "table" or branch.map ~= mapId then
		return nil
	end
	local marker = WorldBoss.markerOf(branch, 0)
	if not WorldBoss.markerLive(marker) then
		return nil
	end
	return {
		key = UiArt.mapIcon("worldboss"),
		glyph = MapSymbol.glyph("worldboss"),
		color = Theme.readable(UiPalette.map.worldBoss, "paper", 3),
	}
end

-- The children of a list row that show `signsOf` at its right end; the row's text ends before them. Only the signs that
-- stand now are built (most rows have none or one).
local function signs(scope: Scope, left: number, signsOf: (use: Fusion.Use) -> { Sign }): { Instance }
	local list = scope:Computed(signsOf)
	return {
		scope:New("UIPadding")({
			PaddingLeft = UDim.new(0, left),
			PaddingRight = scope:Computed(function(use): UDim
				return UDim.new(0, 4 + #use(list) * (SIGN + 2))
			end),
		}) :: any,
		scope:New("Frame")({
			Name = "Signs",
			AnchorPoint = Vector2.new(0, 0.5),
			Position = UDim2.new(1, 2, 0.5, 0),
			Size = UDim2.fromOffset(0, SIGN),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 2),
				}) :: any,
				scope:Computed(function(use, s: Scope): { Instance }
					local out: { Instance } = {}
					for i, sign in use(list) do
						table.insert(
							out,
							ArtIcon(s, {
								LayoutOrder = i,
								Key = sign.key,
								Glyph = sign.glyph,
								GlyphColor = sign.color,
								Size = UDim2.fromOffset(SIGN, SIGN),
								Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
							})
						)
					end
					return out
				end) :: any,
			} :: any,
		}) :: any,
	}
end

local LEVELS = 52 -- the levels' column of the list

-- A list row's name and, in one column on the right, its levels in the colour of the character's level: a long name
-- is cut, its levels never are.
local function placeRow(
	scope: Scope,
	nameKey: string,
	levels: { number }?,
	level: Fusion.UsedAs<number?>,
	heading: boolean
): { Instance }
	local font = if heading then Theme.Fonts.BodyBold else Theme.Fonts.Body
	local textSize = if heading then Theme.TextSize.Body else Theme.TextSize.Small
	local out: { Instance } = {
		scope:New("TextLabel")({
			Name = "PlaceName",
			Size = UDim2.new(1, if levels then -LEVELS else 0, 1, 0),
			BackgroundTransparency = 1,
			Text = Text.T(scope, nameKey),
			FontFace = font,
			TextSize = textSize,
			TextColor3 = Theme.Paper.Text,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextTruncate = Enum.TextTruncate.AtEnd,
		}),
	}
	if levels then
		local range = { lv = levels } :: any
		table.insert(
			out,
			scope:New("TextLabel")({
				Name = "PlaceLevels",
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
				Size = UDim2.new(0, LEVELS, 1, 0),
				BackgroundTransparency = 1,
				Text = `{levels[1]}–{levels[2]}`,
				FontFace = font,
				TextSize = textSize,
				TextColor3 = scope:Computed(function(use): Color3
					local band = AreaAdvice.bandOf(range, use(level) or 1)
					return Theme.readable((LevelBand.COLORS :: any)[band], "paper")
				end),
				TextXAlignment = Enum.TextXAlignment.Right,
			})
		)
	end
	return out
end

-- Rows of the map list.
function Panels.mapList(scope: Scope, props: ListProps): { Instance }
	local worldEvent = State.Value({ "worldEvent" })
	local worldBoss = State.Value({ "worldBoss" }) -- S149b
	local rows = {}
	local order = 0
	for _, region in REGIONS do
		for i, id in region do
			local map = Maps.get(id)
			if map then
				order += 1
				table.insert(
					rows,
					scope:New("TextButton")({
						LayoutOrder = order,
						Size = UDim2.new(1, -8, 0, if i == 1 then 34 else 28),
						AutoButtonColor = false,
						BackgroundColor3 = scope:Computed(function(use): Color3
							return if use(props.Selected) == id then Theme.Paper.Hover else Theme.Paper.Raised
						end),
						BackgroundTransparency = if i == 1 then 0.1 else 0.4,
						Text = "",
						[OnEvent("Activated")] = function()
							props.OnMap(id)
						end,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) :: any,
							placeRow(
								scope,
								if id == "city" then "worldmap.jump.city" else map.nameKey, -- as its tab
								if id == "city" then nil else { map.minLevel, map.maxLevel },
								props.Level,
								i == 1
							) :: any,
							signs(scope, if i == 1 then 8 else 20, function(use): { Sign }
								local out: { Sign } = {}
								if use(props.MapId) == id then
									table.insert(
										out,
										{ key = UiArt.mapIcon("player"), glyph = "▲", color = Theme.Paper.Link }
									)
								end
								local event = eventSign(use(worldEvent), id)
								if event then
									table.insert(out, event)
								end
								local boss = bossSign(use(worldBoss), id)
								if boss then
									table.insert(out, boss)
								end
								return out
							end) :: any,
						} :: any,
					})
				)
				for _, area in AreaAdvice.sorted(id) do
					order += 1
					table.insert(
						rows,
						scope:New("TextButton")({
							LayoutOrder = order,
							Visible = scope:Computed(function(use): boolean
								return use(props.Selected) == id
							end),
							Size = UDim2.new(1, -8, 0, 24),
							AutoButtonColor = false,
							BackgroundColor3 = scope:Computed(function(use): Color3
								return if use(props.Highlight) == area.id
									then Theme.Paper.Hover
									else Theme.Paper.Surface
							end),
							BackgroundTransparency = 0.2,
							Text = "",
							[OnEvent("Activated")] = function()
								props.OnArea(area)
							end,
							[Children] = {
								scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) :: any,
								placeRow(scope, area.nameKey, area.lv, props.Level, false) :: any,
								signs(scope, 32, function(use): { Sign }
									local out: { Sign } = {}
									if use(props.Selected) ~= id then
										return out -- the row is hidden
									end
									local level = use(props.Level) or 1
									if AreaAdvice.isRecommended(area, level) then
										table.insert(out, {
											key = UiArt.mapIcon("recommended"),
											glyph = "★",
											color = Theme.readable(
												LevelBand.COLORS[AreaAdvice.bandOf(area, level)],
												"paper"
											),
										})
									end
									local profile = AreaProfiles.get(area.profile)
									if profile then
										table.insert(out, {
											key = UiArt.profile(profile.id),
											glyph = profile.icon,
											color = AreaProfileText.color(profile),
										})
									end
									local event = eventSign(use(worldEvent), id, area.id)
									if event then
										table.insert(out, event)
									end
									return out
								end) :: any,
							} :: any,
						})
					)
				end
			end
		end
	end
	return rows
end

-- A symbol as the map draws it (UI/MapSymbol): the dark plate in its shape ringed in its colour, the atlas silhouette
-- (the glyph until it loads). `on` false dims it (a hidden filter).
local function badge(
	scope: Scope,
	category: MapMarkers.Category,
	side: number,
	z: number,
	on: Fusion.UsedAs<boolean>?,
	order: number?
): Instance
	local color = Canvas.categoryColor(category.id)
	local function dim(use: Fusion.Use, shown: number, hidden: number): number
		return if on == nil or use(on) then shown else hidden
	end
	return scope:New("Frame")({
		Name = "Symbol",
		LayoutOrder = order,
		Size = UDim2.fromOffset(side, side),
		BackgroundTransparency = 1,
		ZIndex = z,
		[Children] = {
			scope:New("Frame")({
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = if category.shape == "diamond"
					then UDim2.fromOffset(math.floor(side * 0.72), math.floor(side * 0.72))
					else UDim2.fromOffset(side - 2, side - 2),
				Rotation = if category.shape == "diamond" then 45 else 0,
				BackgroundColor3 = MapSymbol.PLATE_COLOR,
				BackgroundTransparency = scope:Computed(function(use): number
					return dim(use, 0.05, 0.5)
				end),
				ZIndex = z,
				[Children] = {
					scope:New("UICorner")({
						CornerRadius = if category.shape == "round"
							then UDim.new(0.5, 0)
							else UDim.new(0, math.max(2, math.floor(side / 6))),
					}),
					scope:New("UIStroke")({
						Color = color,
						Thickness = if side >= 24 then 2 else 1.5,
						Transparency = scope:Computed(function(use): number
							return dim(use, 0, 0.6)
						end),
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					}),
				},
			}),
			ArtIcon(scope, {
				Key = MapSymbol.art(category.id),
				Glyph = category.glyph,
				GlyphColor = color,
				Transparency = scope:Computed(function(use): number
					return dim(use, 0, 0.6)
				end),
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromOffset(math.floor(side * 0.62), math.floor(side * 0.62)),
				ZIndex = z + 1,
				Label = {
					FontFace = Theme.Fonts.BodyBold,
					TextSize = if side >= 24 then Theme.TextSize.Caption else Theme.TextSize.Caption - 3,
				},
			}),
		},
	})
end

export type FilterProps = {
	Position: UDim2,
	RightGap: Fusion.UsedAs<number>, -- space kept free on the right (an open card) on desktop
	LegendRow: Fusion.UsedAs<boolean>, -- the one world's map (a cave has no hunting grounds)
	OnlyRecommended: Fusion.Value<boolean>,
	Level: Fusion.UsedAs<number?>,
	Hidden: Fusion.Value<{ [string]: boolean }>, -- hidden categories (Logic/MapMarkers)
	Counts: Fusion.UsedAs<{ [string]: number }>, -- symbols per category on the shown map
	Open: Fusion.UsedAs<boolean>, -- Section "mapFilterPanel" (Data/Folds/World), kept on the account
	SetOpen: (open: boolean) -> (),
	Labels: Fusion.Value<boolean>, -- names under the symbols where they fit (owner's session 2026-10-21)
	LabelsSwitch: Fusion.UsedAs<boolean>, -- off the one world, whose map names its places by itself
	Touch: Fusion.UsedAs<boolean>,
}

-- The legend under the chips (S22; owner 2026-12-29: a hunting ground for the level, as WorldMap/Marks draws it): the
-- five level colours from easy to dangerous, a ground for your level, the three profiles, the
-- rest in the words behind the (i).
local function legendRow(
	scope: Scope,
	props: FilterProps,
	visible: Fusion.UsedAs<boolean>,
	inStrip: boolean -- a phone: one line at the end of the sliding strip
): Instance
	local function word(order: number, key: string): Instance
		return scope:New("TextLabel")({
			LayoutOrder = order,
			AutomaticSize = Enum.AutomaticSize.X,
			Size = UDim2.fromOffset(0, 24),
			BackgroundTransparency = 1,
			Text = Text.T(scope, key),
			FontFace = Theme.Fonts.Body,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Text,
			ZIndex = 22,
		})
	end
	local swatches: { Instance } = {}
	for i, band in { "grey", "green", "white", "yellow", "red" } do
		table.insert(
			swatches,
			scope:New("Frame")({
				LayoutOrder = i,
				Size = UDim2.fromOffset(18, 12),
				BackgroundColor3 = Theme.tint((LevelBand.COLORS :: any)[band]),
				ZIndex = 22,
				[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
			})
		)
	end
	local function row(order: number, gap: number, children: { any }): Instance
		return scope:New("Frame")({
			LayoutOrder = order,
			AutomaticSize = Enum.AutomaticSize.X,
			Size = UDim2.fromOffset(0, 24),
			BackgroundTransparency = 1,
			ZIndex = 21,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, gap),
				}) :: any,
				children :: any,
			} :: any,
		})
	end
	local profiles: { Instance } = {}
	for i, id in AreaProfiles.order do
		local profile = AreaProfiles.get(id) :: AreaProfiles.Profile
		table.insert(
			profiles,
			row(i, 4, {
				ArtIcon(scope, {
					LayoutOrder = 1,
					Key = UiArt.profile(profile.id),
					Glyph = profile.icon,
					GlyphColor = AreaProfileText.color(profile),
					Size = UDim2.fromOffset(SIGN, SIGN),
					ZIndex = 22,
					Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
				}),
				word(2, profile.nameKey),
			})
		)
	end
	return scope:New("Frame")({
		Name = "Legend",
		LayoutOrder = if inStrip then 100 else 3,
		Visible = visible,
		Size = if inStrip then UDim2.fromOffset(0, Theme.Size.MinTouch) else UDim2.fromScale(1, 0),
		AutomaticSize = if inStrip then Enum.AutomaticSize.X else Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		ZIndex = 21,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				Wraps = not inStrip,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 16),
			}) :: any,
			row(1, 6, {
				word(0, "worldmap.band.green"),
				row(1, 3, swatches),
				word(2, "worldmap.band.red"),
			}),
			row(2, 8, {
				scope:New("TextLabel")({
					LayoutOrder = 1,
					Size = UDim2.fromOffset(52, 20),
					BackgroundColor3 = Theme.tint((LevelBand.COLORS :: any).white),
					Text = scope:Computed(function(use): string
						local level = use(props.Level) or 1
						return `{math.max(1, level - 2)}–{level + 2}`
					end),
					FontFace = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Caption,
					TextColor3 = Theme.tint(UiPalette.map.plate),
					ZIndex = 22,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = UDim.new(0, 4) }) :: any,
						scope:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Color = Theme.Brass.Bright,
							Thickness = 2,
						}) :: any,
					} :: any,
				}),
				word(2, "worldmap.legend.mine"),
				InfoTip.new(scope, { LayoutOrder = 3, Text = Text.T(scope, "worldmap.legend.info"), ZIndex = 22 }),
			}),
			scope:New("Frame")({
				LayoutOrder = 3,
				AutomaticSize = Enum.AutomaticSize.X,
				Size = UDim2.fromOffset(0, 24),
				BackgroundTransparency = 1,
				ZIndex = 21,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 12),
					}) :: any,
					profiles :: any,
				} :: any,
			}),
		} :: any,
	})
end

-- Owner 2026-10-20 "Mapa": the filter panel over the lower left of the map. A header (Filters ▼, how many filters
-- show, All, None) and, while open, one chip per filter present on the shown map (owner 2026-12-15: nine, each a few
-- symbol categories): its symbol (the map's shape and
-- colour), name and count; a tap hides or shows the category. Collapsible (closed by default on touch); the hidden
-- set is saved on the account by the window. Owner 2026-12-07 ("filtry da się zwijać"): the fold is the account's
-- (Section.state "mapFilters"), and folded the panel is the header button alone (no full-width bar over the map).
function Panels.filters(scope: Scope, props: FilterProps): Instance
	local strip = Fusion.peek(props.Touch) == true -- the phone layout (chosen when the window opens)
	local function height(use: Fusion.Use): number
		return if use(props.Touch) then Theme.Size.MinTouch else 34
	end
	local function textSize(use: Fusion.Use): number
		return if use(props.Touch) then Theme.TextSize.Body else Theme.TextSize.Small
	end
	-- symbols per filter on the shown map (owner 2026-12-15: nine filters, Logic/MapMarkers.FILTERS)
	local counts = scope:Computed(function(use): { [string]: number }
		return MapMarkers.filterCounts(use(props.Counts))
	end)
	local present = scope:Computed(function(use): { string }
		local n = use(counts)
		local out = {}
		for _, filter in MapMarkers.FILTERS do
			if (n[filter.id] or 0) > 0 then
				table.insert(out, filter.id)
			end
		end
		return out
	end)
	local function headerButton(
		order: number,
		text: Fusion.UsedAs<string>,
		onClick: () -> (),
		visible: Fusion.UsedAs<boolean>,
		lit: Fusion.UsedAs<boolean>? -- a switch that is on: in gold
	): Instance
		return scope:New("TextButton")({
			LayoutOrder = order,
			Visible = visible,
			AutomaticSize = Enum.AutomaticSize.X,
			Size = scope:Computed(function(use): UDim2
				return UDim2.fromOffset(0, height(use))
			end),
			AutoButtonColor = true,
			BackgroundColor3 = Theme.Paper.Raised,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = scope:Computed(textSize),
			TextColor3 = scope:Computed(function(use): Color3
				return if use(lit) then Theme.Paper.Heading else Theme.Paper.Text
			end),
			ZIndex = 21,
			[OnEvent("Activated")] = onClick,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 12), PaddingRight = UDim.new(0, 12) }),
				scope:New("UIStroke")({
					Color = scope:Computed(function(use): Color3
						return if use(lit) then Theme.Brass.Bright else Theme.Paper.Rule
					end),
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				}),
			},
		})
	end
	local legendShown = scope:Computed(function(use): boolean
		return use(props.Open) == true and use(props.LegendRow) == true
	end)
	local allOn = scope:Computed(function(use): boolean
		local hidden = use(props.Hidden)
		for _, id in use(present) do
			if MapMarkers.filterHidden(hidden, id) then
				return false
			end
		end
		return true
	end)
	local function mineSwitch(order: number, visible: Fusion.UsedAs<boolean>): Instance
		return headerButton(
			order,
			scope:Computed(function(use): string
				local sign = if use(props.OnlyRecommended) then "▣" else "□"
				return `{sign} {Text.get(use, "worldmap.onlyRecommended")}`
			end),
			function()
				props.OnlyRecommended:set(not Fusion.peek(props.OnlyRecommended))
			end,
			visible,
			props.OnlyRecommended
		)
	end
	local chips: { Instance } = {}
	for i, filter in MapMarkers.FILTERS do
		local face = MapMarkers.face(filter.id)
		local color = Canvas.categoryColor(face.id)
		local on = scope:Computed(function(use): boolean
			return not MapMarkers.filterHidden(use(props.Hidden), filter.id)
		end)
		table.insert(
			chips,
			scope:New("TextButton")({
				Name = filter.id,
				LayoutOrder = i,
				Visible = scope:Computed(function(use): boolean
					return (use(counts)[filter.id] or 0) > 0
				end),
				AutomaticSize = Enum.AutomaticSize.X,
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(0, height(use))
				end),
				AutoButtonColor = false,
				-- on: filled with its colour; off: an empty outline
				BackgroundColor3 = Theme.Paper.Raised:Lerp(color, 0.28),
				BackgroundTransparency = scope:Computed(function(use): number
					return if use(on) then 0 else 1
				end),
				Text = "",
				ZIndex = 21,
				[OnEvent("Activated")] = function()
					props.Hidden:set(MapMarkers.toggle(Fusion.peek(props.Hidden), filter.id))
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					-- tighter on a phone: the seven stand in one row, so the map over them keeps its height
					scope:New("UIPadding")({
						PaddingLeft = UDim.new(0, 5),
						PaddingRight = scope:Computed(function(use): UDim
							return UDim.new(0, if use(props.Touch) then 7 else 12)
						end),
					}),
					scope:New("UIStroke")({
						Color = scope:Computed(function(use): Color3
							return if use(on) then color else Theme.Paper.Rule
						end),
						Thickness = scope:Computed(function(use): number
							return if use(on) then 2 else 1
						end),
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					}),
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 5),
					}),
					-- the filter's symbol as on the map: a dark plate in its shape with the coloured ring and sign
					badge(scope, face, if Fusion.peek(props.Touch) then 22 else 26, 22, on, 1),
					scope:New("TextLabel")({
						LayoutOrder = 2,
						AutomaticSize = Enum.AutomaticSize.X,
						Size = UDim2.fromScale(0, 1),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							return Text.get(use, `worldmap.cat.{filter.id}`)
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = scope:Computed(function(use): Color3
							return if use(on) then Theme.Paper.Text else Theme.Paper.TextMuted
						end),
						ZIndex = 22,
					}),
				},
			})
		)
	end
	-- folded: the button's left edge under the legend's
	local pad = scope:Computed(function(use): UDim
		return UDim.new(0, if use(props.Open) then 6 else 2)
	end)
	return scope:New("Frame")({
		Name = "Filters",
		AnchorPoint = Vector2.new(0, 1),
		Position = props.Position,
		Size = scope:Computed(function(use): UDim2
			if not use(props.Open) then
				return UDim2.fromOffset(0, 0) -- folded: as wide as the header button
			end
			return UDim2.new(
				1,
				-(props.Position.X.Offset + (if use(props.Touch) then 20 else use(props.RightGap))),
				0,
				0
			)
		end),
		AutomaticSize = scope:Computed(function(use): Enum.AutomaticSize
			return if use(props.Open) then Enum.AutomaticSize.Y else Enum.AutomaticSize.XY
		end),
		BackgroundColor3 = Theme.Paper.Surface,
		-- folded only the button shows, in its own frame
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(props.Open) then 0.03 else 1
		end),
		ZIndex = 20,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule, Enabled = props.Open }),
			scope:New("UIPadding")({
				PaddingTop = pad,
				PaddingBottom = pad,
				PaddingLeft = pad,
				PaddingRight = pad,
			}),
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
			scope:New("Frame")({
				Name = "Header",
				-- a phone's own button folds the panel and the switch stands with the legend: only a cave's map has a row here
				Visible = scope:Computed(function(use): boolean
					return not use(props.Touch) or not use(props.LegendRow)
				end),
				LayoutOrder = 1,
				Size = scope:Computed(function(use): UDim2
					return if use(props.Open) then UDim2.fromScale(1, 0) else UDim2.fromOffset(0, 0)
				end),
				AutomaticSize = scope:Computed(function(use): Enum.AutomaticSize
					return if use(props.Open) then Enum.AutomaticSize.Y else Enum.AutomaticSize.XY
				end),
				BackgroundTransparency = 1,
				ZIndex = 21,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						Wraps = props.Open, -- folded: one button, the frame takes its width
						SortOrder = Enum.SortOrder.LayoutOrder,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						Padding = UDim.new(0, 6),
					}),
					headerButton(
						1,
						scope:Computed(function(use): string
							local ids = use(present)
							local hidden = use(props.Hidden)
							local shown = 0
							for _, id in ids do
								if not MapMarkers.filterHidden(hidden, id) then
									shown += 1
								end
							end
							-- owner 2026-12-09: ▼ / ▶ are Builder Sans' own (the small triangles drew Roblox's logo)
							local arrow = if use(props.Open) then "▼" else "▶"
							local title = `{Text.get(use, "worldmap.filter.title")} {arrow}`
							if shown == #ids then
								return title -- nothing hidden: nothing to count
							end
							return `{title}   {Text.get(use, "worldmap.filter.shown", { shown = shown, total = #ids })}`
						end),
						function()
							props.SetOpen(not Fusion.peek(props.Open))
						end,
						-- a phone opens and folds it by the map's own button
						scope:Computed(function(use): boolean
							return not use(props.Touch)
						end)
					),
					headerButton(
						2,
						scope:Computed(function(use): string
							return `{if use(allOn) then "▣" else "□"} {Text.get(use, "worldmap.filter.all")}`
						end),
						function()
							props.Hidden:set(MapMarkers.setAll(not Fusion.peek(allOn)))
						end,
						props.Open,
						allOn
					),
					headerButton(
						4,
						scope:Computed(function(use): string
							return `{if use(props.Labels) then "▣" else "□"} {Text.get(use, "worldmap.layer.labels")}`
						end),
						function()
							props.Labels:set(not Fusion.peek(props.Labels))
						end,
						scope:Computed(function(use): boolean
							return use(props.Open) == true and use(props.LabelsSwitch) == true
						end)
					),
					(if strip then {} else mineSwitch(5, legendShown)) :: any,
				},
			}),
				-- a phone: one sliding line (the level switch, the filters, the legend), so the map keeps its height
			(
					if strip
						then scope:New("ScrollingFrame")({
							Name = "Chips",
							LayoutOrder = 2,
							Visible = props.Open,
							Size = UDim2.new(1, 0, 0, Theme.Size.MinTouch + 10),
							CanvasSize = UDim2.new(),
							AutomaticCanvasSize = Enum.AutomaticSize.X,
							ScrollingDirection = Enum.ScrollingDirection.X,
							ScrollBarThickness = 3,
							ScrollBarImageColor3 = Theme.Brass.Frame,
							BackgroundTransparency = 1,
							BorderSizePixel = 0,
							ZIndex = 21,
							[Children] = {
								-- room for the outlines, which the strip would cut
								scope:New("UIPadding")({
									PaddingTop = UDim.new(0, 2),
									PaddingLeft = UDim.new(0, 2),
									PaddingRight = UDim.new(0, 8),
								}) :: any,
								scope:New("UIListLayout")({
									FillDirection = Enum.FillDirection.Horizontal,
									SortOrder = Enum.SortOrder.LayoutOrder,
									Padding = UDim.new(0, 6),
								}) :: any,
								mineSwitch(0, legendShown) :: any,
								chips :: any,
								legendRow(scope, props, legendShown, true) :: any,
							} :: any,
						})
						else scope:New("Frame")({
							Name = "Chips",
							LayoutOrder = 2,
							Visible = props.Open,
							Size = UDim2.fromScale(1, 0),
							AutomaticSize = Enum.AutomaticSize.Y,
							BackgroundTransparency = 1,
							ZIndex = 21,
							[Children] = {
								scope:New("UIListLayout")({
									FillDirection = Enum.FillDirection.Horizontal,
									Wraps = true,
									SortOrder = Enum.SortOrder.LayoutOrder,
									Padding = UDim.new(0, 5),
								}),
								chips :: any,
							},
						})
				) :: any,
			(if strip then {} else legendRow(scope, props, legendShown, false)) :: any,
		},
	})
end

export type BarProps = {
	Position: UDim2,
	Size: UDim2,
	ZoomBy: (delta: number) -> (),
	Centre: Instance,
	Levels: Instance, -- the closeness buttons, right of + − (UI review 2: one group)
	Mark: Instance,
}

-- Bottom bar: zoom buttons, "Where am I" (the layer toggles became the filter panel's chips).
function Panels.bar(scope: Scope, props: BarProps): Instance
	local function smallButton(order: number, text: string, onClick: () -> ()): Instance
		return scope:New("TextButton")({
			LayoutOrder = order,
			Size = UDim2.fromOffset(34, 34),
			BackgroundColor3 = Theme.Paper.Raised,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Text,
			[OnEvent("Activated")] = onClick,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Thickness = Theme.Stroke.Thin,
					Color = Theme.Brass.Line,
				}),
			},
		})
	end
	return scope:New("Frame")({
		Name = "Legend",
		AnchorPoint = Vector2.new(0, 1),
		Position = props.Position,
		Size = props.Size,
		BackgroundTransparency = 1,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				SortOrder = Enum.SortOrder.LayoutOrder,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				Padding = UDim.new(0, 6),
			}),
			-- a tablet's zoom; a mouse has its wheel (one zoom control less beside the levels)
			(if Fusion.peek(Device.Touch)
				then {
					smallButton(6, "+", function()
						props.ZoomBy(1)
					end),
					smallButton(7, "−", function()
						props.ZoomBy(-1)
					end),
				}
				else {}) :: any,
			props.Levels, -- LayoutOrder 8
			props.Centre, -- 9
			props.Mark, -- LayoutOrder 10
		},
	})
end

return Panels
