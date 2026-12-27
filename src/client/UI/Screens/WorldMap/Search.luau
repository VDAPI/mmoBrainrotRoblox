--!strict
-- Search box of the world map (S25): a text field over the map list ("Search…", the system keyboard on touch)
-- and up to 12 results from Logic/MapSearch under it; a click (or Enter for the first result) hands the result
-- to the window, which switches the map, zooms to the thing and opens its card. The index is built once per
-- language; gathering nodes come from the map sketches the client already has. S104: NPCs the character does not
-- see yet (NpcMarkState.Hidden) are dropped from the results, not from the cached index.
-- Owner 2026-10-20 "Mapa": bigger text and rows; each result shows its symbol as on the map (category colour on a
-- dark plate with a ring, Logic/MapMarkers) so the list and the map read alike.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Canvas = require(script.Parent.Canvas)
local CityLandmarks = require(ReplicatedStorage.Shared.Logic.CityLandmarks)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GatherNodes = require(ReplicatedStorage.Shared.Data.GatherNodes)
local MapMarkers = require(ReplicatedStorage.Shared.Logic.MapMarkers)
local MapSearch = require(ReplicatedStorage.Shared.Logic.MapSearch)
local MapSketch = require(script.Parent.Parent.Parent.MapSketch)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local NpcMarkState = require(script.Parent.Parent.Parent.NpcMarkState)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WorldAtlas = require(ReplicatedStorage.Shared.Logic.WorldAtlas)

local Children, OnEvent, OnChange = Fusion.Children, Fusion.OnEvent, Fusion.OnChange

type Scope = Fusion.Scope<typeof(Fusion)>

local Search = {}

-- Glyphs of the result kinds while their pictures are not loaded. Owner 2026-12-09: only symbols the game's fonts
-- draw (Builder Sans, the CJK subset), never the colour emoji; Roblox draws its logo in place of any other.
local KIND_ICONS: { [string]: string } = {
	npc = "○",
	map = "□",
	cave = "∩",
	area = "⇔",
	monster = "◆",
	boss = "∅",
	node = "●",
	lair = "❖", -- S134i
	worldboss = "◈", -- S149b
	building = "■", -- owner 2026-12-17
}

-- S119: pictures of the result kinds.
local KIND_ART: { [string]: string } = {
	map = UiArt.hudIcon("map"),
	cave = UiArt.mapIcon("cave"),
	area = UiArt.mapIcon("area"),
	monster = UiArt.mapIcon("monster"),
	boss = UiArt.mapIcon("boss"),
	lair = UiArt.mapIcon("lair"), -- S134i
	worldboss = UiArt.mapIcon("worldboss"), -- S149b
}

-- An NPC takes its service's picture and a building its own (as on the map); gathering results take the silhouette of
-- their category (as Cards.node), never the vein for all.
local function resultArt(result: MapSearch.Result): string?
	if result.kind == "npc" then
		return UiArt.serviceOfNpc(Npcs.get(result.id) or { services = {} } :: any)
	elseif result.kind == "building" then
		local landmark = CityLandmarks.get(result.id)
		return if landmark then landmark.art else nil
	elseif result.kind ~= "node" then
		return KIND_ART[result.kind]
	end
	local kind = GatherNodes.get(result.id)
	if not kind then
		return nil
	end
	return UiArt.mapIcon(
		if kind.category == "fishing" then "fishing" elseif kind.category == "herb" then "herb" else "vein"
	)
end

-- Category of a result (its symbol's colour and shape on the map).
local function resultCategory(result: MapSearch.Result): MapMarkers.Category
	local id = if result.kind == "npc"
		then MapMarkers.npcCategory((Npcs.get(result.id) or { services = {} } :: any).services)
		else MapMarkers.kindCategory(result.kind)
	return MapMarkers.byId[id] or MapMarkers.CATEGORIES[1]
end

local indexes: { [string]: MapSearch.Index } = {}

-- One entry per gathering node kind and map (its first node), from the sketches already published.
local function nodeEntries(): { MapSearch.Entry }
	local out: { MapSearch.Entry } = {}
	local ids = {}
	for id, map in Maps.byId do
		if map.serverModes == nil then -- S127: no arena server maps
			table.insert(ids, id)
		end
	end
	table.sort(ids)
	for _, mapId in ids do
		local sketch = if MapSketch.isBuilt(mapId) then MapSketch.get(mapId) else nil
		local seen: { [string]: boolean } = {}
		for _, icon in (if sketch then sketch.icons else {}) :: { MapSketch.Icon } do
			local kind = if icon.t == "node" and icon.id then GatherNodes.get(icon.id) else nil
			if kind and not seen[kind.id] then
				seen[kind.id] = true
				table.insert(out, {
					kind = "node",
					id = kind.id,
					map = mapId,
					x = icon.x,
					z = icon.z,
					labelKey = kind.nameKey,
					texts = { Text.now(kind.nameKey) },
				})
			end
		end
	end
	return out
end

function Search.index(): MapSearch.Index
	local lang = Fusion.peek(Text.Lang)
	local existing = indexes[lang]
	if existing then
		return existing
	end
	local started = os.clock()
	local index = MapSearch.build(function(key: string): string
		return Text.now(key)
	end, nodeEntries())
	indexes[lang] = index
	print(
		`[WorldMap] search index ({lang}): {#index.entries} entries in {math.floor((os.clock() - started) * 1000)} ms`
	)
	return index
end

function Search.clearCache()
	table.clear(indexes)
end

export type Props = {
	OnPick: (result: MapSearch.Result) -> (),
	Touch: Fusion.Value<boolean>,
}

export type Api = { box: Instance, results: Instance, active: Fusion.Computed<boolean> }

function Search.new(scope: Scope, props: Props): Api
	local query = scope:Value("")
	local results = scope:Computed(function(use): { MapSearch.Result }
		local text = use(query)
		use(Text.Lang)
		local hidden = use(NpcMarkState.Hidden)
		local found = use(State.Value({ "character", "foundPlaces" })) or {} :: any
		if string.match(text, "^%s*$") then
			return {}
		end
		local out: { MapSearch.Result } = {}
		for _, result in MapSearch.search(Search.index(), text, math.huge) do
			if #out >= MapSearch.LIMIT then
				break
			elseif
				not (result.kind == "npc" and hidden[result.id])
				and WorldAtlas.shows(result.kind, result.id, result.map, result.x, result.z, found)
			then
				table.insert(out, result)
			end
		end
		return out
	end)
	local active = scope:Computed(function(use): boolean
		return not string.match(use(query), "^%s*$")
	end)
	local box: TextBox

	local function pick(result: MapSearch.Result?)
		if not result then
			return
		end
		props.OnPick(result)
	end

	local field = scope:New("Frame")({
		Name = "Search",
		Size = UDim2.new(1, -8, 0, 44),
		BackgroundColor3 = Theme.Paper.Sunken,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ Color = Theme.Paper.Rule }),
			-- owner 2026-12-09: a drawn lens, a ring and a handle (the fonts have no lens symbol, Roblox drew its logo)
			scope:New("Frame")({
				Name = "Lens",
				Position = UDim2.fromOffset(9, 13),
				Size = UDim2.fromOffset(18, 18),
				BackgroundTransparency = 1,
				[Children] = {
					scope:New("Frame")({
						Name = "Ring",
						Position = UDim2.fromOffset(2, 2),
						Size = UDim2.fromOffset(10, 10),
						BackgroundTransparency = 1,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
							scope:New("UIStroke")({ Color = Theme.Paper.Heading, Thickness = 2 }),
						},
					}),
					scope:New("Frame")({
						Name = "Handle",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromOffset(14, 14),
						Size = UDim2.fromOffset(3, 7),
						Rotation = -45,
						BackgroundColor3 = Theme.Paper.Heading,
						BorderSizePixel = 0,
						[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
					}),
				},
			}),
			(function(): TextBox
				box = scope:New("TextBox")({
					Name = "Query",
					Position = UDim2.fromOffset(32, 0),
					Size = UDim2.new(1, -72, 1, 0),
					BackgroundTransparency = 1,
					ClearTextOnFocus = false,
					Text = "",
					PlaceholderText = Text.T(scope, "worldmap.search.placeholder"),
					PlaceholderColor3 = Theme.Paper.TextMuted,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.Text,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
					[OnChange("Text")] = function(value: string)
						if #value > 40 then
							box.Text = string.sub(value, 1, 40)
							return
						end
						query:set(value)
					end,
					[OnEvent("FocusLost")] = function(enterPressed: boolean)
						if enterPressed then
							pick(Fusion.peek(results)[1])
						end
					end,
				}) :: TextBox
				return box
			end)(),
			scope:New("TextButton")({
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -2, 0.5, 0),
				Size = UDim2.fromOffset(36, 36),
				BackgroundTransparency = 1,
				Visible = active,
				Text = "×",
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Large,
				TextColor3 = Theme.Paper.TextMuted,
				[OnEvent("Activated")] = function()
					box.Text = ""
					query:set("")
				end,
			}),
		},
	})

	local list = scope:New("ScrollingFrame")({
		Name = "Results",
		Position = UDim2.fromOffset(0, 50),
		Size = UDim2.new(1, 0, 1, -50),
		BackgroundColor3 = Theme.Paper.Surface,
		BackgroundTransparency = 0.05,
		BorderSizePixel = 0,
		ZIndex = 5,
		Visible = active,
		CanvasSize = UDim2.new(),
		AutomaticCanvasSize = Enum.AutomaticSize.Y,
		ScrollBarThickness = 5,
		ScrollBarImageColor3 = Theme.Brass.Frame,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 3) }),
			scope:New("TextLabel")({
				LayoutOrder = 0,
				Size = UDim2.new(1, -8, 0, 30),
				BackgroundTransparency = 1,
				Visible = scope:Computed(function(use): boolean
					return use(active) and #use(results) == 0
				end),
				Text = Text.T(scope, "worldmap.search.none"),
				FontFace = Theme.Fonts.Body,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.TextMuted,
				ZIndex = 6,
			}),
			scope:ForValues(results, function(use, s: Scope, result: MapSearch.Result): Instance
				local map = Maps.get(result.map)
				local category = resultCategory(result)
				local color = Canvas.categoryColor(category.id)
				return s:New("TextButton")({
					Size = s:Computed(function(inner): UDim2
						return UDim2.new(1, -8, 0, if inner(props.Touch) then 58 else 52)
					end),
					BackgroundColor3 = Theme.Paper.Raised,
					AutoButtonColor = true,
					Text = "",
					ZIndex = 6,
					[OnEvent("Activated")] = function()
						pick(result)
					end,
					[Children] = {
						s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
						-- the result's symbol as on the map: a dark plate in the category's shape, ringed in its colour
						s:New("Frame")({
							AnchorPoint = Vector2.new(0.5, 0.5),
							Position = UDim2.new(0, 23, 0.5, 0),
							Size = if category.shape == "diamond"
								then UDim2.fromOffset(26, 26)
								else UDim2.fromOffset(34, 34),
							Rotation = if category.shape == "diamond" then 45 else 0,
							BackgroundColor3 = Theme.tint(UiPalette.map.plate),
							ZIndex = 7,
							[Children] = {
								s:New("UICorner")({
									CornerRadius = if category.shape == "round"
										then UDim.new(0.5, 0)
										else UDim.new(0, 6),
								}),
								s:New("UIStroke")({ Color = color, Thickness = 2 }),
							},
						}),
						ArtIcon(s, {
							Key = resultArt(result), -- S119
							Glyph = KIND_ICONS[result.kind] or "•",
							GlyphColor = color,
							Position = UDim2.fromOffset(9, 0),
							Size = UDim2.new(0, 28, 1, 0),
							ImageScale = 0.6,
							ZIndex = 8,
							Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Body },
						}),
						s:New("TextLabel")({
							Position = UDim2.fromOffset(48, 4),
							Size = UDim2.new(1, -52, 0.55, 0),
							BackgroundTransparency = 1,
							Text = Text.get(use, result.labelKey),
							FontFace = Theme.Fonts.BodyBold,
							TextSize = Theme.TextSize.Body,
							TextColor3 = Theme.Paper.Text,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
							ZIndex = 7,
						}),
						s:New("TextLabel")({
							Position = UDim2.new(0, 48, 0.55, 0),
							Size = UDim2.new(1, -52, 0.4, 0),
							BackgroundTransparency = 1,
							Text = `{Text.get(use, `worldmap.search.kind.{result.kind}`)} · {if map
								then Text.get(use, map.nameKey)
								else result.map}`,
							FontFace = Theme.Fonts.Body,
							TextSize = Theme.TextSize.Small,
							TextColor3 = Theme.Paper.TextMuted,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
							ZIndex = 7,
						}),
					},
				})
			end) :: any,
		},
	})

	return { box = field, results = list, active = active }
end

return Search
