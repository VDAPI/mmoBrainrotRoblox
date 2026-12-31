--!strict
-- Side panels of the world map window: the map list (S22: region -> map -> caves in the band colour of the
-- player's level, the PvP zone as a dot, the areas of the selected map under it), the band legend with
-- "Show only recommended" (S22), the filter panel (owner 2026-10-20 "Mapa": one chip per symbol category with its
-- symbol and count, All / None, collapsible; it replaced the S25 service chips and the layer toggles) and the bottom
-- bar (zoom, "Centre on me"). S101: the world event's glyph after its map and its hunting ground.
-- Owner 2026-11-10 (UI plan E): the band legend is a Section (mapLegendPanel, saved on the account); folded it is one
-- "Legenda" line. Owner 2026-12-09: it starts folded on every device (it was open on PC).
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
local IconLabel = require(script.Parent.Parent.Parent.Components.IconLabel)
local LevelBand = require(ReplicatedStorage.Shared.Logic.LevelBand)
local MapMarkers = require(ReplicatedStorage.Shared.Logic.MapMarkers)
local MapSymbol = require(script.Parent.Parent.Parent.MapSymbol)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Section = require(script.Parent.Parent.Parent.Components.Section)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)
local WorldEvents = require(ReplicatedStorage.Shared.Logic.WorldEvents)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local Panels = {}

local ZONE_COLORS = {
	green = Theme.Paper.Success,
	yellow = Theme.Paper.Warning,
	red = Theme.Paper.Danger,
}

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
				local zoneHex = (ZONE_COLORS[map.zone] or Theme.Paper.Text):ToHex()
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
						RichText = true,
						Text = scope:Computed(function(use): string
							local levels = if id == "city" then "" else ` · {map.minLevel}–{map.maxLevel}`
							local indent = if i == 1 then "" else "   "
							return `{indent}<font color="#{zoneHex}">●</font> {Text.get(use, map.nameKey)}{levels}`
						end),
						FontFace = if i == 1 then Theme.Fonts.BodyBold else Theme.Fonts.Body,
						TextSize = if i == 1 then Theme.TextSize.Body else Theme.TextSize.Small,
						TextColor3 = scope:Computed(function(use): Color3
							if id == "city" then
								return Theme.Paper.Text
							end
							local range = { lv = { map.minLevel, map.maxLevel } } :: any
							return Theme.readable(
								LevelBand.COLORS[AreaAdvice.bandOf(range, use(props.Level) or 1)],
								"paper"
							)
						end),
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						[OnEvent("Activated")] = function()
							props.OnMap(id)
						end,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) :: any,
							signs(scope, 8, function(use): { Sign }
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
							Text = scope:Computed(function(use): string
								return `      {Text.get(use, area.nameKey)} · {area.lv[1]}–{area.lv[2]}`
							end),
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = scope:Computed(function(use): Color3
								return Theme.readable(
									LevelBand.COLORS[AreaAdvice.bandOf(area, use(props.Level) or 1)],
									"paper"
								)
							end),
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
							[OnEvent("Activated")] = function()
								props.OnArea(area)
							end,
							[Children] = {
								scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) :: any,
								signs(scope, 0, function(use): { Sign }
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

Panels.LEGEND_WIDTH = 196 -- the band legend's width (the map view keeps a column this wide free while it is open)

export type BandProps = {
	Below: number, -- how much of the window's height the open legend leaves free
	Position: UDim2,
	Visible: Fusion.UsedAs<boolean>, -- the one world's map (a cave has no hunting grounds)
	Level: Fusion.UsedAs<number?>,
	OnlyRecommended: Fusion.Value<boolean>,
	ShowProfiles: Fusion.Value<boolean>, -- S33
}

-- Legend (S22, owner 2026-12-15 P6): your level; the nine filters' symbols with their names (shape and sign = kind);
-- the five level colours from easy to dangerous (colour = level); the band names and what the shapes mean behind the
-- (i); "Show only recommended". Only on the one world's map (the window keeps a column free for it there).
-- S33: the three hunting ground profiles (icon, name) and a switch for their icons on the map.
function Panels.bands(scope: Scope, props: BandProps): Instance
	local function caption(order: number, key: string): Instance
		return scope:New("TextLabel")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, 18),
			BackgroundTransparency = 1,
			Text = Text.T(scope, key),
			FontFace = Theme.Fonts.BodyMedium,
			TextSize = Theme.TextSize.Caption,
			TextColor3 = Theme.Paper.TextMuted,
			TextXAlignment = Enum.TextXAlignment.Left,
			ZIndex = 21,
		})
	end
	local rows: { Instance } = { caption(1, "worldmap.legend.kind") }
	for i, filter in MapMarkers.FILTERS do
		table.insert(
			rows,
			scope:New("Frame")({
				LayoutOrder = 1 + i,
				Size = UDim2.new(1, 0, 0, 22),
				BackgroundTransparency = 1,
				ZIndex = 21,
				[Children] = {
					scope:New("UIListLayout")({
						FillDirection = Enum.FillDirection.Horizontal,
						VerticalAlignment = Enum.VerticalAlignment.Center,
						SortOrder = Enum.SortOrder.LayoutOrder,
						Padding = UDim.new(0, 6),
					}),
					badge(scope, MapMarkers.face(filter.id), 20, 22, nil, 1),
					scope:New("TextLabel")({
						LayoutOrder = 2,
						Size = UDim2.new(1, -26, 1, 0),
						BackgroundTransparency = 1,
						Text = Text.T(scope, `worldmap.cat.{filter.id}`),
						FontFace = Theme.Fonts.Body,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Text,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextTruncate = Enum.TextTruncate.AtEnd,
						ZIndex = 22,
					}),
				},
			})
		)
	end
	-- colour = level: five swatches from easy to dangerous, the two ends named under them
	local swatches: { Instance } = {
		scope:New("UIListLayout")({
			FillDirection = Enum.FillDirection.Horizontal,
			SortOrder = Enum.SortOrder.LayoutOrder,
			Padding = UDim.new(0, 4),
		}),
	}
	for i, band in { "grey", "green", "white", "yellow", "red" } do
		table.insert(
			swatches,
			scope:New("Frame")({
				LayoutOrder = i,
				Size = UDim2.new(0.2, -4, 1, 0),
				BackgroundColor3 = Theme.tint((LevelBand.COLORS :: any)[band]),
				ZIndex = 22,
				[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0, 3) }),
			})
		)
	end
	table.insert(rows, caption(20, "worldmap.legend.level"))
	-- owner 2026-12-29: a hunting ground for the level, as the map draws it (WorldMap/Marks)
	table.insert(
		rows,
		scope:New("Frame")({
			LayoutOrder = 23,
			Size = UDim2.new(1, 0, 0, 26),
			BackgroundTransparency = 1,
			ZIndex = 21,
			[Children] = {
				scope:New("TextLabel")({
					Position = UDim2.fromOffset(2, 3),
					Size = UDim2.fromOffset(40, 20),
					BackgroundColor3 = Theme.tint((LevelBand.COLORS :: any).white),
					Text = "5–8",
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
				scope:New("TextLabel")({
					Position = UDim2.fromOffset(50, 0),
					Size = UDim2.new(1, -50, 1, 0),
					BackgroundTransparency = 1,
					Text = Text.T(scope, "worldmap.legend.mine"),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
					ZIndex = 22,
				}),
			} :: any,
		})
	)
	table.insert(
		rows,
		scope:New("Frame")({
			LayoutOrder = 21,
			Size = UDim2.new(1, 0, 0, 12),
			BackgroundTransparency = 1,
			ZIndex = 21,
			[Children] = swatches,
		})
	)
	local function bandEnd(band: string, align: Enum.TextXAlignment): Instance
		return scope:New("TextLabel")({
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			Text = Text.T(scope, `worldmap.band.{band}`),
			FontFace = Theme.Fonts.Body,
			TextSize = Theme.TextSize.Caption,
			TextColor3 = Theme.Paper.TextMuted,
			TextXAlignment = align,
			ZIndex = 22,
		})
	end
	table.insert(
		rows,
		scope:New("Frame")({
			LayoutOrder = 22,
			Size = UDim2.new(1, 0, 0, 16),
			BackgroundTransparency = 1,
			ZIndex = 21,
			[Children] = {
				bandEnd("green", Enum.TextXAlignment.Left),
				bandEnd("red", Enum.TextXAlignment.Right),
			},
		})
	)
	local onlyRecommended = props.OnlyRecommended
	local showProfiles = props.ShowProfiles
	for i, id in AreaProfiles.order do
		local profile = AreaProfiles.get(id) :: AreaProfiles.Profile
		table.insert(
			rows,
			IconLabel(scope, {
				LayoutOrder = 30 + i,
				Size = UDim2.new(1, 0, 0, 20),
				Visible = showProfiles,
				Key = UiArt.profile(profile.id),
				Glyph = profile.icon,
				Text = Text.T(scope, profile.nameKey),
				Font = Theme.Fonts.BodyMedium,
				Color = AreaProfileText.color(profile),
				ZIndex = 22,
			})
		)
	end
	local function switch(order: number, value: Fusion.Value<boolean>, key: string): Instance
		return scope:New("TextButton")({
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, 28),
			AutoButtonColor = false,
			BackgroundColor3 = scope:Computed(function(use): Color3
				return if use(value) then Theme.Paper.Hover else Theme.Paper.Raised
			end),
			-- owner 2026-12-09: □ / ▣ (the CJK fallback font draws both and tints them; the ballot box drew Roblox's logo)
			Text = scope:Computed(function(use): string
				return `{if use(value) then "▣" else "□"} {Text.get(use, key)}`
			end),
			FontFace = Theme.Fonts.BodyMedium,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Text,
			ZIndex = 21,
			[OnEvent("Activated")] = function()
				value:set(not Fusion.peek(value))
			end,
			[Children] = scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
		})
	end
	table.insert(rows, switch(25, onlyRecommended, "worldmap.onlyRecommended"))
	table.insert(rows, switch(30, showProfiles, "worldmap.showProfiles"))
	local open = Section.Open("mapLegendPanel")
	local title = Text.T(scope, "worldmap.legend")
	return scope:New("Frame")({
		Name = "Bands",
		Position = props.Position,
		-- open: down to `Below`, scrolling what does not fit; folded: as wide as its title and the "i" (Section's header:
		-- the diamond 18, two gaps of 6, 4 on both sides)
		Size = scope:Computed(function(use): UDim2
			if use(open) then
				return UDim2.new(0, Panels.LEGEND_WIDTH, 1, -props.Below)
			end
			local onTouch = use(Device.Touch)
			local text = TextMeasure.width(use, use(title), Theme.Fonts.Display, Theme.TextSize.Small)
			return UDim2.fromOffset(
				2 * 8 + 2 * 4 + 18 + 2 * 6 + text + (if onTouch then 26 else 20),
				2 * 6 + (if onTouch then Theme.Size.MinTouch else Theme.Size.SectionHeader)
			)
		end),
		BackgroundColor3 = Theme.Paper.Surface,
		BackgroundTransparency = 0.12,
		ZIndex = 20,
		Visible = props.Visible,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule }),
			scope:New("UIPadding")({
				PaddingTop = UDim.new(0, 6),
				PaddingBottom = UDim.new(0, 6),
				PaddingLeft = UDim.new(0, 8),
				PaddingRight = UDim.new(0, 8),
			}),
			scope:New("ScrollingFrame")({
				Name = "Scroll",
				Size = UDim2.fromScale(1, 1),
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				ScrollingDirection = Enum.ScrollingDirection.Y,
				ScrollingEnabled = open,
				ScrollBarThickness = scope:Computed(function(use): number
					return if use(open) then 4 else 0
				end),
				ScrollBarImageColor3 = Theme.Brass.Frame,
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				ZIndex = 20,
				[Children] = {
					scope:New("UIPadding")({
						PaddingRight = scope:Computed(function(use): UDim
							return UDim.new(0, if use(open) then 8 else 0)
						end),
					}) :: any,
					Section.new(scope, {
						Id = "mapLegendPanel",
						Title = title,
						Info = Text.T(scope, "worldmap.legend.info"),
						Padding = 3,
						Children = {
							scope:New("TextLabel")({
								LayoutOrder = 0,
								Size = UDim2.new(1, 0, 0, 20),
								BackgroundTransparency = 1,
								Text = scope:Computed(function(use): string
									return Text.get(use, "worldmap.yourLevel", { level = use(props.Level) or 1 })
								end),
								FontFace = Theme.Fonts.BodyBold,
								TextSize = Theme.TextSize.Small,
								TextColor3 = Theme.Paper.Heading,
								TextXAlignment = Enum.TextXAlignment.Left,
								ZIndex = 21,
							}),
							rows :: any,
						},
					}) :: any,
				} :: any,
			}),
		},
	})
end

export type FilterProps = {
	Position: UDim2,
	RightGap: number, -- space kept free on the right (the card) on desktop
	Hidden: Fusion.Value<{ [string]: boolean }>, -- hidden categories (Logic/MapMarkers)
	Counts: Fusion.UsedAs<{ [string]: number }>, -- symbols per category on the shown map
	Open: Fusion.UsedAs<boolean>, -- Section "mapFilterPanel" (Data/Folds/World), kept on the account
	SetOpen: (open: boolean) -> (),
	Labels: Fusion.Value<boolean>, -- names under the symbols where they fit (owner's session 2026-10-21)
	LabelsSwitch: Fusion.UsedAs<boolean>, -- off the one world, whose map names its places by itself
	Touch: Fusion.UsedAs<boolean>,
}

-- Owner 2026-10-20 "Mapa": the filter panel over the lower left of the map. A header (Filters ▼, how many filters
-- show, All, None) and, while open, one chip per filter present on the shown map (owner 2026-12-15: nine, each a few
-- symbol categories): its symbol (the map's shape and
-- colour), name and count; a tap hides or shows the category. Collapsible (closed by default on touch); the hidden
-- set is saved on the account by the window. Owner 2026-12-07 ("filtry da się zwijać"): the fold is the account's
-- (Section.state "mapFilters"), and folded the panel is the header button alone (no full-width bar over the map).
function Panels.filters(scope: Scope, props: FilterProps): Instance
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
		visible: Fusion.UsedAs<boolean>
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
			TextColor3 = Theme.Paper.Text,
			ZIndex = 21,
			[OnEvent("Activated")] = onClick,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 12), PaddingRight = UDim.new(0, 12) }),
				scope:New("UIStroke")({ Color = Theme.Paper.Rule, ApplyStrokeMode = Enum.ApplyStrokeMode.Border }),
			},
		})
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
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(on) then Theme.Paper.Raised else Theme.Paper.Sunken
				end),
				BackgroundTransparency = scope:Computed(function(use): number
					return if use(on) then 0 else 0.35
				end),
				Text = "",
				ZIndex = 21,
				[OnEvent("Activated")] = function()
					props.Hidden:set(MapMarkers.toggle(Fusion.peek(props.Hidden), filter.id))
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 5), PaddingRight = UDim.new(0, 12) }),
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
						Padding = UDim.new(0, 6),
					}),
					-- the filter's symbol as on the map: a dark plate in its shape with the coloured ring and sign
					badge(scope, face, 26, 22, on, 1),
					scope:New("TextLabel")({
						LayoutOrder = 2,
						AutomaticSize = Enum.AutomaticSize.X,
						Size = UDim2.fromScale(0, 1),
						BackgroundTransparency = 1,
						Text = scope:Computed(function(use): string
							return `{Text.get(use, `worldmap.cat.{filter.id}`)}  {use(counts)[filter.id] or 0}`
						end),
						FontFace = Theme.Fonts.BodyBold,
						TextSize = scope:Computed(textSize),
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
			return UDim2.new(1, -(props.Position.X.Offset + (if use(props.Touch) then 20 else props.RightGap)), 0, 0)
		end),
		AutomaticSize = scope:Computed(function(use): Enum.AutomaticSize
			return if use(props.Open) then Enum.AutomaticSize.Y else Enum.AutomaticSize.XY
		end),
		BackgroundColor3 = Theme.Paper.Surface,
		-- folded only the button shows, in its own frame
		BackgroundTransparency = scope:Computed(function(use): number
			return if use(props.Open) then 0.12 else 1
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
						true
					),
					headerButton(2, Text.T(scope, "worldmap.filter.all"), function()
						props.Hidden:set(MapMarkers.setAll(true))
					end, props.Open),
					headerButton(3, Text.T(scope, "worldmap.filter.none"), function()
						props.Hidden:set(MapMarkers.setAll(false))
					end, props.Open),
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
				},
			}),
			scope:New("Frame")({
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
						Padding = UDim.new(0, 6),
					}),
					chips :: any,
				},
			}),
		},
	})
end

export type BarProps = {
	Position: UDim2,
	Size: UDim2,
	ZoomBy: (delta: number) -> (),
	CentreOnMe: () -> (),
	Levels: Instance, -- the closeness buttons, right of + − (UI review 2: one group)
	Mark: Instance,
}

-- Bottom bar: zoom buttons, "Centre on me" (the layer toggles became the filter panel's chips).
function Panels.bar(scope: Scope, props: BarProps): Instance
	local function smallButton(order: number, text: string, onClick: () -> (), icon: Instance?): Instance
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
				icon :: any,
			},
		})
	end
	local centre = smallButton(
		9,
		"",
		props.CentreOnMe,
		ArtIcon(scope, {
			Key = UiArt.hudIcon("target"),
			Glyph = "◎",
			GlyphColor = Theme.Paper.Text,
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.fromScale(0.66, 0.66),
			ZIndex = 2,
		})
	)
	Tooltip.attach(scope, centre :: GuiObject, Text.T(scope, "worldmap.center"))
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
			centre,
			props.Mark, -- LayoutOrder 10
		},
	})
end

return Panels
