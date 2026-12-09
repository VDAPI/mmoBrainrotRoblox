--!strict
-- Destination picker for the Map Stone (visited maps) and the generic Dungeon Stone (boss dungeons).
-- Owner 2026-11-01 (Logic/TeleportStone): the Map Stone lists the places of TeleportStone.mapPlaces (region maps, caves,
-- crypts, the capital; never boss dungeons or server-mode maps); an unset Everlasting Map or Dungeon Stone (`Sets`)
-- asks before the choice sets it for good.
-- Owner 2026-12-09 ("not to a map, but to a concrete place on it", Logic/StonePlaces): a map opens its places (monster
-- areas with their levels and monsters, cave mouths, people; the capital's square and buildings; a cave's entrance);
-- a map with one place goes there at once. The Everlasting Map Stone also offers "here, where you stand" (the server
-- measures the spot); one set to a map before the places came (`Map`) lists only that map's places. A place in a
-- monster area above the character's level stays locked, as in the portals' window.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local BossScaling = require(ReplicatedStorage.Shared.Logic.BossScaling)
local Button = require(script.Parent.Parent.Components.Button)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local LevelBand = require(ReplicatedStorage.Shared.Logic.LevelBand)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local Net = require(ReplicatedStorage.Shared.Net)
local Recipes = require(ReplicatedStorage.Shared.Data.Recipes)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local StonePlaces = require(ReplicatedStorage.Shared.Logic.StonePlaces)
local TeleportStone = require(ReplicatedStorage.Shared.Logic.TeleportStone)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Index: Fusion.UsedAs<number?>,
	Kind: Fusion.UsedAs<string>, -- "map" | "dungeon"
	-- owner 2026-11-01: the Everlasting Map or Dungeon Stone: the choice sets it for good, asked first
	Sets: Fusion.UsedAs<boolean>?,
	-- owner 2026-12-09: the map whose places are shown (nil = the list of maps); the opener resets it for every stone
	Shown: Fusion.Value<string?>,
	-- owner 2026-12-09: an Everlasting Map Stone set to a map before the places came: only that map's places
	Map: Fusion.UsedAs<string?>?,
	ShowModal: ((any) -> ())?,
	Close: () -> (),
}

-- One line of the list: a section header, or a choice (a map, a place, a dungeon).
type Row = {
	header: string?,
	title: string,
	detail: string?,
	right: string?,
	rightColor: Color3?,
	locked: boolean?,
	pick: (() -> ())?,
}

local ROW = 46 -- a choice of one line
local ROW_TWO = 60 -- a choice with its detail line
local HEADER = 30
local RIGHT_W = 120

local SECTION: { [string]: string } = {
	area = "teleport.section.area",
	cave = "teleport.section.cave",
	npc = "teleport.section.npc",
}

type Translate = (key: string, args: { [string]: any }?) -> string

local function kindsText(T: Translate, kinds: { string }): string
	local names = {}
	for _, kind in kinds do
		local def = Monsters.get(kind)
		if def then
			table.insert(names, T(def.nameKeys.normal))
		end
	end
	return table.concat(names, " · ")
end

-- The map-relative point the player stands on, when on `mapId`.
local function standing(mapId: string): StonePlaces.Spot?
	local character = Players.LocalPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local map = Maps.get(mapId)
	if not root or not map then
		return nil
	end
	local p = root.Position
	return StonePlaces.spot(p.X - map.offset.x, p.Y - map.offset.y, p.Z - map.offset.z, 0)
end

local function rowView(s: Scope, order: number, row: Row): Instance
	if row.header then
		return s:New("TextLabel")({
			Name = "Section",
			LayoutOrder = order,
			Size = UDim2.new(1, 0, 0, HEADER),
			BackgroundTransparency = 1,
			Text = row.header,
			TextXAlignment = Enum.TextXAlignment.Left,
			TextYAlignment = Enum.TextYAlignment.Bottom,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = Theme.Paper.Label,
		})
	end
	local enabled = row.pick ~= nil and row.locked ~= true
	local hover = s:Value(false)
	local twoLines = row.detail ~= nil and row.detail ~= ""
	local reserve = if row.right then RIGHT_W + 18 else 18
	return s:New("TextButton")({
		Name = "Choice",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, if twoLines then ROW_TWO else ROW),
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = s:Computed(function(use): Color3
			return if use(hover) and enabled then Theme.Paper.Hover else Theme.Paper.Raised
		end),
		BackgroundTransparency = if row.locked then 0.45 else 0,
		[OnEvent("MouseEnter")] = function()
			hover:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hover:set(false)
		end,
		[OnEvent("Activated")] = function()
			if enabled and row.pick then
				row.pick()
			elseif row.locked then
				Sounds.play("error")
			end
		end,
		[Children] = {
			s:New("UICorner")({ CornerRadius = UDim.new(0, 6) }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = 1,
				Color = s:Computed(function(use): Color3
					return if use(hover) and enabled then Theme.Brass.Frame else Theme.Paper.Rule
				end),
			}),
			s:New("TextLabel")({
				Name = "Title",
				Position = UDim2.fromOffset(14, if twoLines then 7 else 0),
				Size = UDim2.new(1, -reserve, if twoLines then 0 else 1, if twoLines then 24 else 0),
				BackgroundTransparency = 1,
				Text = (if row.locked then "🔒 " else "") .. row.title,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = if row.locked then Theme.Paper.TextMuted else Theme.Paper.Text,
			}),
			if twoLines
				then s:New("TextLabel")({
					Name = "Detail",
					Position = UDim2.fromOffset(14, 33),
					Size = UDim2.new(1, -28, 0, 20),
					BackgroundTransparency = 1,
					Text = row.detail,
					TextXAlignment = Enum.TextXAlignment.Left,
					TextTruncate = Enum.TextTruncate.AtEnd,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
				})
				else nil :: any,
			if row.right
				then s:New("TextLabel")({
					Name = "Right",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -12, 0, if twoLines then 5 else 0),
					Size = UDim2.new(0, RIGHT_W, if twoLines then 0 else 1, if twoLines then 28 else 0),
					BackgroundTransparency = 1,
					Text = row.right,
					TextXAlignment = Enum.TextXAlignment.Right,
					TextTruncate = Enum.TextTruncate.AtEnd,
					FontFace = Theme.Fonts.Display,
					TextSize = Theme.TextSize.Large,
					TextColor3 = row.rightColor or Theme.Paper.Heading,
				})
				else nil :: any,
		},
	})
end

local function StonePicker(scope: Scope, props: Props): Fusion.Child
	local visited = State.Value({ "character", "visitedMaps" })
	local currentMap = State.Value({ "character", "location", "map" })
	local level = State.Value({ "character", "level" })

	local function sets(): boolean
		return props.Sets ~= nil and Fusion.peek(props.Sets) == true
	end

	-- Sends the choice; an Everlasting stone not set yet asks first (`label` = the full name of the place).
	local function choose(target: string, placeId: string?, label: string)
		local index = Fusion.peek(props.Index)
		if not index then
			return
		end
		if sets() and props.ShowModal then
			props.ShowModal({
				Title = Text.now("teleport.setTitle"),
				Message = Text.now("teleport.setConfirm", { map = label }),
				ConfirmText = Text.now("teleport.setYes"),
				CancelText = Text.now("common.cancel"),
				OnConfirm = function(): (boolean, string?)
					local ok, err = Net.Invoke("UseMapStone", index, target, placeId)
					if ok then
						props.Close()
					end
					return ok, if ok then nil else Text.now(err or "error.internal")
				end,
			})
			return
		end
		task.spawn(function()
			local ok, err = Net.Invoke("UseMapStone", index, target, placeId)
			if ok then
				Sounds.play("click")
				props.Close()
			else
				Sounds.play("error")
				Toast.push(Text.now(err or "error.internal"), "error")
			end
		end)
	end

	-- The full name of a place for the confirmation ("<map> · <place>"), in the language of the moment.
	local function fullLabel(mapId: string, placeId: string, spot: StonePlaces.Spot?): string
		local text = StonePlaces.fullName(mapId, placeId, spot)
		return if text then StonePlaces.render(text, Text.now) else mapId
	end

	-- "Here, where you stand" (the Everlasting Map Stone on a map it may be set to): the server measures the spot.
	local function hereRow(T: Translate, mapId: string): Row
		local spot = standing(mapId)
		local name = StonePlaces.fullName(mapId, StonePlaces.HERE, spot)
		return {
			title = `📍 {T("teleport.hereRow")}`,
			detail = if name then StonePlaces.render(name, T) else nil,
			pick = function()
				choose(mapId, StonePlaces.HERE, fullLabel(mapId, StonePlaces.HERE, standing(mapId)))
			end,
		}
	end

	-- The one place of a map that has only that one (no list needed), else nil.
	local function only(mapId: string): StonePlaces.Place?
		local places = StonePlaces.list(mapId)
		local here = sets() and Fusion.peek(currentMap) == mapId
		if #places == 1 and not here then
			return places[1]
		end
		return nil
	end

	local function placeRows(T: Translate, mapId: string, playerLevel: number, list: { Row })
		local places = StonePlaces.list(mapId)
		local kinds: { [string]: boolean } = {}
		local count = 0
		for _, place in places do
			if not kinds[place.kind] then
				kinds[place.kind] = true
				count += 1
			end
		end
		local people: { Row } = {}
		local lastKind: string? = nil
		for _, place in places do
			if count > 1 and place.kind ~= lastKind and place.kind ~= "npc" and SECTION[place.kind] then
				table.insert(list, { header = T(SECTION[place.kind]), title = "" })
			end
			lastKind = place.kind
			local locked = StonePlaces.locked(place, playerLevel)
			local row: Row = {
				title = T(place.nameKey),
				locked = locked,
				pick = function()
					choose(mapId, place.id, fullLabel(mapId, place.id, nil))
				end,
			}
			if place.kind == "area" then
				local area = Areas.areaById(place.ref)
				if area then
					local hex = LevelBand.COLORS[AreaAdvice.bandOf(area, playerLevel)]
					row.right = `{area.lv[1]}–{area.lv[2]}`
					row.rightColor = Theme.readable(hex, "paper")
					row.detail = kindsText(T, area.kinds)
				end
			elseif place.kind == "cave" then
				local cave = Maps.get(place.ref)
				row.detail = T("teleport.place.caveDetail")
				row.right = if cave then `{cave.minLevel}–{cave.maxLevel}` else nil
			elseif place.kind == "npc" then
				local roleKey = `npc.{place.ref}.role`
				row.detail = if Locale.has(roleKey) then T(roleKey) else nil
			end
			if locked and place.lock then
				row.detail = T("portal.choose.fromLevel", { level = place.lock })
			end
			if place.kind == "npc" then
				table.insert(people, row)
			else
				table.insert(list, row)
			end
		end
		if #people > 0 then
			table.sort(people, function(a, b)
				return a.title < b.title
			end)
			if count > 1 then
				table.insert(list, { header = T(SECTION.npc), title = "" })
			end
			for _, row in people do
				table.insert(list, row)
			end
		end
	end

	local rows = scope:Computed(function(use, s: Scope): { Instance }
		local function T(key: string, args: { [string]: any }?): string
			return Text.get(use, key, args)
		end
		local list: { Row } = {}
		local here = use(currentMap)
		local seen = use(visited)
		local playerLevel = use(level) or 1
		local fixed = if props.Map then use(props.Map) else nil
		local shown = fixed or use(props.Shown)
		local everlasting = props.Sets ~= nil and use(props.Sets) == true
		local top: Instance? = nil
		if use(props.Kind) == "dungeon" then
			for _, dungeon in Recipes.dungeons do
				local label = T(`dungeon.{dungeon.region}`)
				table.insert(list, {
					title = label,
					detail = T("tooltip.requiresLevel", { level = BossScaling.requiredLevel(dungeon.level) }),
					pick = function()
						choose(dungeon.region, nil, label)
					end,
				})
			end
		elseif shown == nil then
			-- the maps (S127: arena_pit saved by an older build stays off the list, as boss dungeons)
			local maps: { Row } = {}
			for _, mapId in TeleportStone.mapPlaces(use(visited)) do
				local map = Maps.get(mapId) :: Maps.MapDef
				table.insert(maps, {
					title = T(map.nameKey),
					detail = if mapId == here then T("teleport.here") else nil,
					right = `{map.minLevel}–{map.maxLevel}`,
					pick = function()
						local one = only(mapId)
						if one then
							choose(mapId, one.id, fullLabel(mapId, one.id, nil))
						else
							props.Shown:set(mapId)
						end
					end,
				})
			end
			table.sort(maps, function(a, b)
				return a.title < b.title
			end)
			if everlasting and type(here) == "string" and TeleportStone.isMapPlace(here, seen) then
				table.insert(list, hereRow(T, here))
			end
			for _, row in maps do
				table.insert(list, row)
			end
		else
			-- the places of one map
			local map = Maps.get(shown)
			local title = if map then T(map.nameKey) else shown
			if fixed then
				top = s:New("TextLabel")({
					Name = "PickPlace",
					LayoutOrder = 0,
					Size = UDim2.fromScale(1, 0),
					AutomaticSize = Enum.AutomaticSize.Y,
					BackgroundTransparency = 1,
					Text = T("teleport.pickPlace", { map = title }),
					TextWrapped = true,
					TextXAlignment = Enum.TextXAlignment.Left,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
				})
			else
				top = s:New("Frame")({
					Name = "Back",
					LayoutOrder = 0,
					Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeightSmall),
					BackgroundTransparency = 1,
					[Children] = {
						Button(s, {
							Name = "BackToMaps",
							Size = UDim2.fromOffset(200, Theme.Size.ButtonHeightSmall),
							Variant = "secondary",
							Text = T("teleport.backToMaps"),
							OnClick = function()
								props.Shown:set(nil)
							end,
						}),
						s:New("TextLabel")({
							Name = "MapName",
							Position = UDim2.fromOffset(214, 0),
							Size = UDim2.new(1, -214, 1, 0),
							BackgroundTransparency = 1,
							Text = title,
							TextXAlignment = Enum.TextXAlignment.Left,
							TextTruncate = Enum.TextTruncate.AtEnd,
							FontFace = Theme.Fonts.Display,
							TextSize = Theme.TextSize.Large,
							TextColor3 = Theme.Paper.Heading,
						}),
					},
				})
			end
			if everlasting and here == shown then
				table.insert(list, hereRow(T, shown))
			end
			placeRows(T, shown, playerLevel, list)
		end
		local out: { Instance } = {}
		if top then
			table.insert(out, top)
		end
		for i, row in list do
			table.insert(out, rowView(s, i, row))
		end
		if #list == 0 then
			table.insert(
				out,
				s:New("TextLabel")({
					LayoutOrder = 1,
					Size = UDim2.new(1, 0, 0, 40),
					BackgroundTransparency = 1,
					Text = T("teleport.noMaps"),
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Body,
					TextColor3 = Theme.Paper.TextMuted,
				})
			)
		end
		return out
	end)

	return {
		scope:New("ScrollingFrame")({
			Size = UDim2.fromScale(1, 1),
			CanvasSize = UDim2.new(),
			AutomaticCanvasSize = Enum.AutomaticSize.Y,
			BackgroundTransparency = 1,
			BorderSizePixel = 0,
			ScrollBarThickness = 6,
			[Children] = {
				scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 8) }),
				scope:New("UIPadding")({
					PaddingRight = UDim.new(0, 10),
					PaddingLeft = UDim.new(0, Theme.Stroke.Room),
					PaddingTop = UDim.new(0, Theme.Stroke.Room),
				}),
				rows :: any,
			},
		}),
	}
end

return StonePicker
