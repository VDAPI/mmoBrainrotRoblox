--!strict
-- Destination picker of the Stone of Travel (the old Map Stone; visited maps). Owner 2026-12-15 (audit R01 teleporty
-- P2): the dungeon stones are gone, a boss dungeon is the place "Przed lochem" of its cave (Logic/StonePlaces DUNGEON).
-- Kept a list module of its own (maps -> places, FoldRow) so the future travel window ("Wóz" / "Kamienie" tabs) can
-- host it as its stones tab.
-- Owner 2026-11-01 (Logic/TeleportStone): the Map Stone lists the places of TeleportStone.mapPlaces (region maps, caves,
-- crypts, the capital; never boss dungeons or server-mode maps); an unset Everlasting Map or Dungeon Stone (`Sets`)
-- asks before the choice sets it for good.
-- Owner 2026-12-09 ("not to a map, but to a concrete place on it", Logic/StonePlaces): a map opens its places (monster
-- areas with their levels and monsters, cave mouths, people; the capital's square and buildings; a cave's entrance);
-- a map with one place goes there at once. The Everlasting Map Stone also offers "here, where you stand" (the server
-- measures the spot); one set to a map before the places came (`Map`) lists only that map's places. A place in a
-- monster area above the character's level stays locked, as in the portals' window.
-- Owner 2026-12-09 ("żeby była sama nazwa, a to w opcji rozwijanej, wtedy będzie czytelniej, np. po kliknięciu"): a
-- map is a row of its name ("tu jesteś" at its right) that opens its places; a place (and a boss dungeon, and "here")
-- is a row of its name too (Components/FoldRow). A click folds out what is there, the levels in the band colour, the
-- monsters, the hunting ground's EXP and drops with its (i), a cave's mouth, a person's trade, and the button that goes:
-- "Teleportuj", or "Ustaw tutaj" for an Everlasting stone that this choice sets (asked first). One row is open at a time
-- (`Open`).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local AreaProfileText = require(script.Parent.Parent.AreaProfileText)
local AreaProfiles = require(ReplicatedStorage.Shared.Data.AreaProfiles)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local BossScaling = require(ReplicatedStorage.Shared.Logic.BossScaling)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Button = require(script.Parent.Parent.Components.Button)
local FoldRow = require(script.Parent.Parent.Components.FoldRow)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local InfoTip = require(script.Parent.Parent.Components.InfoTip)
local LevelBand = require(ReplicatedStorage.Shared.Logic.LevelBand)
local Locale = require(ReplicatedStorage.Shared.Util.Locale)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Monsters = require(ReplicatedStorage.Shared.Data.Monsters)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local StonePlaces = require(ReplicatedStorage.Shared.Logic.StonePlaces)
local TeleportStone = require(ReplicatedStorage.Shared.Logic.TeleportStone)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

export type Props = {
	Index: Fusion.UsedAs<number?>,
	-- owner 2026-11-01: the Everlasting Stone of Travel: the choice sets it for good, asked first
	Sets: Fusion.UsedAs<boolean>?,
	-- owner 2026-12-09: the map whose places are shown (nil = the list of maps); the opener resets it for every stone
	Shown: Fusion.Value<string?>,
	-- owner 2026-12-09: an Everlasting Map Stone set to a map before the places came: only that map's places
	Map: Fusion.UsedAs<string?>?,
	-- owner 2026-12-09: the row whose details and button are folded out (nil: names only); the opener resets it
	Open: Fusion.Value<string?>,
	ShowModal: ((any) -> ())?,
	Close: () -> (),
}

-- A line of an open row: Small text (rich when `rich`), and the (i) of `info` at its right when given.
type Line = { text: string, color: Color3?, bold: boolean?, rich: boolean?, info: string? }

-- One row of the list: a section header, a map (`nav`: a click opens its places) or a choice that folds out (`key`:
-- its lines and its button).
type Row = {
	header: string?,
	title: string,
	nav: boolean?,
	note: string?, -- a map's caption at its right ("tu jesteś")
	key: string?,
	stripe: Color3?, -- the level band of a monster area
	lines: { Line }?,
	locked: boolean?,
	pick: (() -> ())?,
}

local HEADER = 30
local NOTE_W = 120
local ARROW_ROOM = 34
local INFO_ROOM = 30
local GO_W = 180

local SECTION: { [string]: string } = {
	area = "teleport.section.area",
	cave = "teleport.section.cave",
	npc = "teleport.section.npc",
	watch = "teleport.section.watch", -- owner 2026-12-17: the field watch towers (Data/FieldWatch)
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

-- The level band of a range for a player (white inside it, else the band of its nearer end), as AreaAdvice.bandOf.
local function bandOf(min: number, max: number, level: number): LevelBand.Band
	if level < min then
		return LevelBand.of(min, level)
	elseif level > max then
		return LevelBand.of(max, level)
	end
	return "white"
end

-- "Poziomy 8–14" in the band colour, then the tag ("od poz. X" when locked).
local function levelsLine(T: Translate, min: number, max: number, level: number, lockAt: number?): Line
	local hex = Theme.readableHex(LevelBand.COLORS[bandOf(min, max, level)], "paper")
	local text = `<b><font color="{hex}">{T("portal.choose.levels", { min = min, max = max })}</font></b>`
	if lockAt then
		text ..= `   {T("portal.choose.fromLevel", { level = lockAt })}`
	end
	return { text = text, rich = true, color = Theme.Paper.TextMuted }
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

local function lineView(s: Scope, order: number, line: Line): Instance
	local info = line.info
	if not info then
		return FoldRow.line(s, order, line.text, line.color, line.bold, line.rich)
	end
	return s:New("Frame")({
		Name = "Line",
		LayoutOrder = order,
		Size = UDim2.fromScale(1, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		[Children] = {
			FoldRow.line(s, 0, line.text, line.color, line.bold, line.rich, INFO_ROOM),
			InfoTip.new(s, {
				Name = "Info",
				Text = info,
				AnchorPoint = Vector2.new(1, 0),
				Position = UDim2.fromScale(1, 0),
			}),
		},
	})
end

-- A map: its name, the caption at its right, the arrow of a list that opens; a click opens its places.
local function mapView(s: Scope, order: number, row: Row): Instance
	local hover = s:Value(false)
	local note = row.note
	local reserve = ARROW_ROOM + (if note then NOTE_W else 0) + 14
	return s:New("TextButton")({
		Name = "Map",
		LayoutOrder = order,
		Size = UDim2.new(1, 0, 0, Theme.Size.RowHeight),
		AutoButtonColor = false,
		Text = "",
		BackgroundColor3 = s:Computed(function(use): Color3
			return if use(hover) then Theme.Paper.Hover else Theme.Paper.Raised
		end),
		[OnEvent("MouseEnter")] = function()
			hover:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hover:set(false)
		end,
		[OnEvent("Activated")] = function()
			if row.pick then
				Sounds.play("click")
				row.pick()
			end
		end,
		[Children] = {
			s:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = s:Computed(function(use): Color3
					return if use(hover) then Theme.Brass.Frame else Theme.Paper.Rule
				end),
			}),
			s:New("TextLabel")({
				Name = "Title",
				Position = UDim2.fromOffset(14, 0),
				Size = UDim2.new(1, -reserve, 1, 0),
				BackgroundTransparency = 1,
				Text = row.title,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Body,
				TextColor3 = Theme.Paper.Text,
			}),
			if note
				then s:New("TextLabel")({
					Name = "Note",
					AnchorPoint = Vector2.new(1, 0),
					Position = UDim2.new(1, -ARROW_ROOM, 0, 0),
					Size = UDim2.new(0, NOTE_W, 1, 0),
					BackgroundTransparency = 1,
					Text = note,
					TextXAlignment = Enum.TextXAlignment.Right,
					TextTruncate = Enum.TextTruncate.AtEnd,
					FontFace = Theme.Fonts.Body,
					TextSize = Theme.TextSize.Small,
					TextColor3 = Theme.Paper.TextMuted,
				})
				else nil :: any,
			-- the places open in the window: the arrow of a list that opens (Components/Section's, folded)
			s:New("TextLabel")({
				Name = "Arrow",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -10, 0.5, 0),
				Size = UDim2.fromOffset(20, 20),
				BackgroundTransparency = 1,
				Text = "▲",
				Rotation = 90,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Paper.TextMuted,
			}),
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
				NetCall.fail(err)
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
			key = StonePlaces.HERE,
			title = T("teleport.hereRow"),
			lines = if name then { { text = StonePlaces.render(name, T) } } else {},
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

	local function placeRows(use: Fusion.Use, T: Translate, mapId: string, playerLevel: number, list: { Row })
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
			local lockAt = if locked then place.lock else nil
			local lines: { Line } = {}
			local row: Row = {
				key = place.id,
				title = T(place.nameKey),
				locked = locked,
				lines = lines,
				pick = function()
					choose(mapId, place.id, fullLabel(mapId, place.id, nil))
				end,
			}
			if place.kind == "area" then
				local area = Areas.areaById(place.ref)
				if area then
					row.stripe = Theme.tint(LevelBand.COLORS[AreaAdvice.bandOf(area, playerLevel)])
					table.insert(lines, levelsLine(T, area.lv[1], area.lv[2], playerLevel, lockAt))
					table.insert(lines, { text = T("portal.choose.monsters", { list = kindsText(T, area.kinds) }) })
					-- the hunting ground's EXP and drops, as in the portals' window, what it feels like behind the (i)
					local profile = AreaProfiles.get(area.profile)
					if profile then
						local tag = AreaProfileText.tag(use, profile)
						table.insert(lines, {
							text = `{tag} · {AreaProfileText.mults(use, profile)}`,
							color = AreaProfileText.color(profile),
							bold = true,
							info = `{tag}: {T(profile.descKey)}`,
						})
					end
				end
			elseif place.kind == "cave" then
				local cave = Maps.get(place.ref)
				if cave then
					table.insert(lines, levelsLine(T, cave.minLevel, cave.maxLevel, playerLevel, lockAt))
				end
				table.insert(lines, { text = T("teleport.place.caveDetail") })
			elseif place.kind == "dungeon" then
				-- the level the dungeon's boss lets in (as the old Dungeon Stone's list said)
				for _, boss in Bosses.list do
					if boss.region == place.ref then
						table.insert(lines, {
							text = T("tooltip.requiresLevel", { level = BossScaling.requiredLevel(boss.level) }),
						})
						break
					end
				end
			elseif place.kind == "npc" then
				local roleKey = `npc.{place.ref}.role`
				if Locale.has(roleKey) then
					table.insert(lines, { text = T(roleKey) })
				end
			end
			-- a person (or a place with nothing more to say) in a monster area above the character's level: why its button
			-- is off
			if lockAt and (place.kind == "npc" or #lines == 0) then
				table.insert(lines, { text = T("portal.choose.fromLevel", { level = lockAt }) })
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

	-- A choice that folds out: its lines, then its button ("Teleportuj", or "Ustaw tutaj" when the choice sets the
	-- stone; off on a locked place).
	local function foldView(s: Scope, order: number, row: Row, goText: string): Instance
		local key = row.key or row.title
		return FoldRow.new(s, {
			Name = "Choice",
			LayoutOrder = order,
			Title = row.title,
			Locked = row.locked,
			Stripe = row.stripe,
			Open = s:Computed(function(use): boolean
				return use(props.Open) == key
			end),
			OnToggle = function()
				props.Open:set(if Fusion.peek(props.Open) == key then nil else key)
			end,
			Build = function(b: Scope): { Instance }
				local out: { Instance } = {}
				local lines: { Line } = row.lines or {}
				for i, line in lines do
					table.insert(out, lineView(b, i, line))
				end
				table.insert(
					out,
					b:New("Frame")({
						Name = "Buttons",
						LayoutOrder = 100,
						Size = UDim2.new(1, 0, 0, Theme.Size.ButtonHeightSmall + 4),
						BackgroundTransparency = 1,
						[Children] = Button(b, {
							Name = "Go",
							Position = UDim2.fromOffset(0, 4),
							Size = UDim2.fromOffset(GO_W, Theme.Size.ButtonHeightSmall),
							Variant = "primary",
							Text = goText,
							Disabled = row.locked == true or row.pick == nil,
							OnClick = row.pick,
						}),
					})
				)
				return out
			end,
		})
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
		if shown == nil then
			-- the maps (S127: arena_pit saved by an older build stays off the list, as boss dungeons)
			local maps: { Row } = {}
			for _, mapId in TeleportStone.mapPlaces(use(visited)) do
				local map = Maps.get(mapId) :: Maps.MapDef
				table.insert(maps, {
					nav = true,
					title = T(map.nameKey),
					note = if mapId == here then T("teleport.here") else nil,
					pick = function()
						local one = only(mapId)
						if one then
							choose(mapId, one.id, fullLabel(mapId, one.id, nil))
						else
							props.Open:set(nil)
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
								props.Open:set(nil)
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
			placeRows(use, T, shown, playerLevel, list)
		end
		local goText = T(if everlasting then "teleport.setHere" else "teleport.go")
		local out: { Instance } = {}
		if top then
			table.insert(out, top)
		end
		for i, row in list do
			if row.header then
				table.insert(
					out,
					s:New("TextLabel")({
						Name = "Section",
						LayoutOrder = i,
						Size = UDim2.new(1, 0, 0, HEADER),
						BackgroundTransparency = 1,
						Text = row.header,
						TextXAlignment = Enum.TextXAlignment.Left,
						TextYAlignment = Enum.TextYAlignment.Bottom,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Small,
						TextColor3 = Theme.Paper.Label,
					})
				)
			elseif row.nav then
				table.insert(out, mapView(s, i, row))
			else
				table.insert(out, foldView(s, i, row, goText))
			end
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
			ScrollBarImageColor3 = Theme.Paper.Label,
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
