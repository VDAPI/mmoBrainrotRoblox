--!strict
-- Banner shown when the player enters another map or PvP zone (DESIGN §3.3): area name + zone line in
-- the zone colour ("Safe zone" / "PvP by consent" / "PvP zone"). S22: on region maps the map name (the area
-- banner names the place). S149b: entering the fighters' circle of a living world boss shows the barrow's name and
-- "no PvP while the boss lives" (Logic/WorldBoss.zoneNote: the zone itself stays yellow).
-- UI plan package B (owner 2026-11-10: "too much text, things covering each other, nothing folds"): the banner is one
-- of UI/Notify's banners (the banner's place in the band under the target, a phone's M zone), 3.5 s; a newer zone's
-- banner takes the older one's place at once. The HUD still mounts this (an empty folder): it watches the zone.
-- HUD R02 komunikaty P4 (one entry banner; audit problem 4: the zone's and the area's banners came one after the other,
-- 6.5 s of text): this module owns the entry banner and watches both the zone and the monster area (AreaState.Banner;
-- Hud/AreaBanner is an empty folder now). The banner is a line without a box (the VOICE volume): the place's name in
-- the display face with a dark outline and a shadow (readable on snow), gold rules either side, and under it the area's
-- levels ("Lv 34–39" in the level band's colour) and the zone's chip. A new map waits ENTRY_WAIT for the area's banner,
-- so entering a hunting ground from a road shows one banner; a zone change on the same map with the same name shows the
-- chip alone; an area entered while the map's banner shows replaces it. Messages are not HUD elements of the player's
-- layout (Logic/HudLayout): UI/Notify places them in the band.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local AreaState = require(script.Parent.Parent.Parent.AreaState)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local LevelBand = require(ReplicatedStorage.Shared.Logic.LevelBand)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Notify = require(script.Parent.Parent.Parent.Notify)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local TopBand = require(ReplicatedStorage.Shared.Logic.TopBand)
local Types = require(ReplicatedStorage.Shared.Types)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)

local Children = Fusion.Children

type Scope = Fusion.Scope<typeof(Fusion)>

-- How long a new map's banner waits for the monster area's (AreaController checks the area every step).
local ENTRY_WAIT = 0.4
-- The chip alone stays this long (the zone's full name, nothing else to read).
local CHIP_SECONDS = 2.5
local CHIP_W = 280
-- The display line's size on PC, the sub line's, the chip's text, its sides and height, the gold rules.
local NAME_SIZE = Theme.TextSize.Large + 4
local SUB_SIZE = Theme.TextSize.Small
local CHIP_SIZE = Theme.TextSize.Tiny
local CHIP_PAD = 10
local CHIP_H = 22
local RULE_W = 72
local RULE_GAP = 14

-- S136: the zone colours as text on iron (Data/UiPalette.zoneText)
local ZONE_COLORS: { [string]: Color3 } = {
	green = Theme.ZoneText.Green,
	yellow = Theme.ZoneText.Yellow,
	red = Theme.ZoneText.Red,
}

-- What the banner says: the name (nil: the chip alone), the levels under it (an area), the zone's chip, or a note
-- (S149b) in place of the levels and the chip.
type Say = {
	name: string?,
	levels: string?,
	levelColor: Color3?,
	warn: string?, -- 2026-12-25: a party hunting ground's warning ("For a party of 2-4")
	chip: string,
	chipColor: Color3,
	note: string?,
}

type Outlined = {
	Name: string,
	LayoutOrder: number?,
	Size: any,
	Text: string,
	FontFace: Font,
	TextSize: number,
	TextColor3: Color3,
}

-- A label with a dark outline and a soft shadow under it (no box behind it: readable on snow and in the dark).
local function outlined(s: Scope, props: Outlined): Instance
	local function label(name: string, offset: number, color: Color3, alpha: number, stroke: boolean): Instance
		return s:New("TextLabel")({
			Name = name,
			Position = UDim2.fromOffset(offset, offset),
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			Text = props.Text,
			FontFace = props.FontFace,
			TextSize = props.TextSize,
			TextColor3 = color,
			TextTransparency = alpha,
			TextStrokeColor3 = Theme.Shade,
			TextStrokeTransparency = if stroke then 0.1 else 1,
			TextTruncate = Enum.TextTruncate.AtEnd,
			ZIndex = if stroke then 2 else 1,
			[Children] = if stroke
				then s:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual,
					Color = Theme.Shade,
					Thickness = 1.5,
					Transparency = 0.15,
				}) :: any
				else nil,
		})
	end
	return s:New("Frame")({
		Name = props.Name,
		LayoutOrder = props.LayoutOrder or 0,
		Size = props.Size,
		BackgroundTransparency = 1,
		[Children] = {
			label("Shadow", 2, Theme.Shade, 0.45, false),
			label("Text", 0, props.TextColor3, 0, true),
		},
	})
end

-- The zone's chip: its name in the zone's colour on a dark pill with the colour's rim.
local function chip(s: Scope, order: number, text: string, color: Color3, size: number, height: number): Instance
	return s:New("Frame")({
		Name = "Chip",
		LayoutOrder = order,
		Size = s:Computed(function(use): UDim2
			return UDim2.fromOffset(TextMeasure.width(use, text, Theme.Fonts.BodyBold, size) + 2 * CHIP_PAD, height)
		end),
		BackgroundColor3 = Theme.Iron.Sunken,
		BackgroundTransparency = 0.15,
		[Children] = {
			s:New("UICorner")({ CornerRadius = UDim.new(1, 0) }),
			s:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Color = color,
				Thickness = Theme.Stroke.Normal,
			}),
			s:New("TextLabel")({
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Text = text,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = size,
				TextColor3 = color,
			}),
		},
	})
end

-- A gold rule fading out away from the name (`left`: the left one).
local function rule(s: Scope, left: boolean, nameWidth: Fusion.Computed<number>, y: number): Instance
	return s:New("Frame")({
		Name = if left then "RuleLeft" else "RuleRight",
		AnchorPoint = Vector2.new(if left then 1 else 0, 0.5),
		Position = s:Computed(function(use): UDim2
			local half = use(nameWidth) / 2 + RULE_GAP
			return UDim2.new(0.5, if left then -half else half, 0, y)
		end),
		Size = UDim2.fromOffset(RULE_W, 2),
		BorderSizePixel = 0,
		BackgroundColor3 = Theme.Brass.Bright,
		[Children] = s:New("UIGradient")({
			Transparency = NumberSequence.new(if left then 1 else 0.1, if left then 0.1 else 1),
		}),
	})
end

-- The width of a one-line label's frame for `text` (TextMeasure: never cut although it fits).
local function widthOf(s: Scope, text: string, font: Font, size: number, height: number): Fusion.Computed<UDim2>
	return s:Computed(function(use): UDim2
		return UDim2.fromOffset(TextMeasure.width(use, text, font, size), height)
	end)
end

-- The banner's look in the place UI/Notify gives it.
local function look(say: Say): (Scope, Notify.Live) -> Instance
	return function(s: Scope, live: Notify.Live): Instance
		if say.name == nil then
			-- the chip alone: the zone's whole name
			return s:New("Frame")({
				Name = "ZoneBanner",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				[Children] = {
					s:New("UIListLayout")({
						HorizontalAlignment = Enum.HorizontalAlignment.Center,
						VerticalAlignment = Enum.VerticalAlignment.Center,
					}),
					chip(s, 1, say.chip, say.chipColor, SUB_SIZE, TopBand.ENTRY.chip - 4),
				},
			})
		end
		local name = say.name :: string
		local nameSize = if live.phone then Theme.TextSize.Body else NAME_SIZE
		local nameH = nameSize + 6
		local nameWidth = s:Computed(function(use): number
			return TextMeasure.width(use, name, Theme.Fonts.Display, nameSize)
		end)
		local row: { Instance } = {
			s:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Center,
				VerticalAlignment = Enum.VerticalAlignment.Center,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, Theme.Padding.Small),
			}),
		}
		if say.note then
			local note = say.note :: string
			table.insert(
				row,
				outlined(s, {
					Name = "Note",
					LayoutOrder = 1,
					Size = widthOf(s, note, Theme.Fonts.BodyBold, SUB_SIZE, CHIP_H),
					Text = note,
					FontFace = Theme.Fonts.BodyBold,
					TextSize = SUB_SIZE,
					TextColor3 = say.chipColor,
				})
			)
		else
			if say.levels then
				local levels = say.levels :: string
				table.insert(
					row,
					outlined(s, {
						Name = "Levels",
						LayoutOrder = 1,
						Size = widthOf(s, levels, Theme.Fonts.BodyBold, SUB_SIZE, CHIP_H),
						Text = levels,
						FontFace = Theme.Fonts.BodyBold,
						TextSize = SUB_SIZE,
						TextColor3 = say.levelColor or Theme.Iron.Text,
					})
				)
			end
			if say.warn then
				table.insert(row, chip(s, 2, say.warn, Theme.ZoneText.Red, CHIP_SIZE, CHIP_H - 2))
			end
			table.insert(row, chip(s, 3, say.chip, say.chipColor, CHIP_SIZE, CHIP_H - 2))
		end
		local parts: { Instance } = {
			outlined(s, {
				Name = "AreaName",
				Size = UDim2.new(1, 0, 0, nameH),
				Text = name,
				FontFace = Theme.Fonts.Display,
				TextSize = nameSize,
				TextColor3 = Theme.Iron.Heading,
			}),
			s:New("Frame")({
				Name = "Sub",
				Position = UDim2.fromOffset(0, nameH + 2),
				Size = UDim2.new(1, 0, 0, CHIP_H),
				BackgroundTransparency = 1,
				[Children] = row,
			}),
		}
		if not live.phone then
			table.insert(parts, rule(s, true, nameWidth, nameH / 2 + 2))
			table.insert(parts, rule(s, false, nameWidth, nameH / 2 + 2))
		end
		return s:New("Frame")({
			Name = "ZoneBanner",
			Size = UDim2.fromScale(1, 1),
			BackgroundTransparency = 1,
			[Children] = parts,
		})
	end
end

local function ZoneBanner(scope: Scope): Instance
	local zoneValue = State.Value({ "zone" })
	local lastKey = ""
	local lastMap: string? = nil
	local lastName: string? = nil
	local lastNote: string? = nil
	local handle: Notify.Handle? = nil
	local zoneAt = -math.huge -- when the zone last changed
	local areaAt = -math.huge -- when the last area banner came
	table.insert(scope, function()
		if handle then
			handle.close()
		end
	end)

	local function zoneChip(zone: Types.ZoneState?): (string, Color3)
		local pvp = if zone then zone.pvp else "green"
		return Text.now(`hud.entry.zone.{pvp}`), ZONE_COLORS[pvp] or Theme.Brass.Bright
	end

	local function push(say: Say, text: string)
		if handle then
			handle.close()
		end
		local chipOnly = say.name == nil
		handle = Notify.push({
			class = "banner",
			tone = "entry",
			text = text,
			seconds = if chipOnly then CHIP_SECONDS else nil,
			w = if chipOnly then CHIP_W else TopBand.ENTRY.w,
			height = function(phone: boolean): number
				return if phone then Theme.Size.HudLine elseif chipOnly then TopBand.ENTRY.chip else TopBand.ENTRY.h
			end,
			build = look(say),
		})
	end

	local function placeName(zone: Types.ZoneState): string
		local map = Maps.get(zone.map)
		return Text.now(AreaState.zoneNameKey(zone, if map then map.nameKey else nil))
	end

	-- a new map or place name: the name and the chip; the same place in another zone: the chip alone (its full name)
	local function showZone(zone: Types.ZoneState, whole: boolean)
		local chipText, chipColor = zoneChip(zone)
		if whole then
			local name = placeName(zone)
			push({ name = name, chip = chipText, chipColor = chipColor }, `{name}|{chipText}`)
		else
			local line = Text.now(`zone.{zone.pvp}`)
			push({ chip = line, chipColor = chipColor }, line)
		end
	end

	scope:Observer(zoneValue):onBind(function()
		local zone = Fusion.peek(zoneValue) :: Types.ZoneState?
		if not zone then
			lastKey = ""
			return
		end
		local name = placeName(zone)
		local key = `{zone.map}|{zone.pvp}|{name}`
		if key == lastKey then
			return
		end
		lastKey = key
		local newMap = zone.map ~= lastMap
		local whole = newMap or name ~= lastName
		lastMap, lastName = zone.map, name
		zoneAt = os.clock()
		if not newMap then
			showZone(zone, whole)
			return
		end
		-- a new map: the area's banner, if it comes within ENTRY_WAIT, says it all (with the chip)
		local at = zoneAt
		task.delay(ENTRY_WAIT, function()
			if areaAt >= at or zoneAt ~= at then
				return
			end
			local current = Fusion.peek(zoneValue) :: Types.ZoneState?
			if current then
				showZone(current, true)
			end
		end)
	end)

	scope:Observer(AreaState.Banner):onChange(function()
		local banner = Fusion.peek(AreaState.Banner)
		if not banner then
			return
		end
		areaAt = os.clock()
		local area = banner.area
		local range = `{area.lv[1]}–{area.lv[2]}`
		local band = LevelBand.of(math.floor((area.lv[1] + area.lv[2]) / 2), State.Get({ "character", "level" }) or 1)
		local chipText, chipColor = zoneChip(Fusion.peek(zoneValue) :: Types.ZoneState?)
		local name = Text.now(area.nameKey)
		push({
			name = name,
			levels = Text.now("hud.entry.levels", { range = range }),
			levelColor = Theme.readable((LevelBand.COLORS :: any)[band], "iron"),
			warn = if area.party then Text.now("area.party.warn", area.party) else nil,
			chip = chipText,
			chipColor = chipColor,
		}, `{name}|{range}`)
	end)

	local noteClock = 0
	table.insert(
		scope,
		RunService.Heartbeat:Connect(function(dt)
			noteClock += dt
			if noteClock < 0.5 then
				return
			end
			noteClock = 0
			local zone = Fusion.peek(zoneValue) :: Types.ZoneState?
			local map = if zone then Maps.get(zone.map) else nil
			local character = Players.LocalPlayer.Character
			local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			local key: string? = nil
			if zone and map and root then
				key = WorldBoss.zoneNote(
					State.Get({ "worldBoss" }),
					zone.map,
					root.Position.X - map.offset.x,
					root.Position.Z - map.offset.z
				)
			end
			if key == lastNote then
				return
			end
			lastNote = key
			if not key or not zone then
				return
			end
			-- S149b: the barrow's name and the note (green: no PvP while the boss lives)
			local name = Text.now(WorldBoss.spot().nameKey)
			local note = Text.now(key)
			push({ name = name, chip = "", chipColor = Theme.ZoneText.Green, note = note }, `{name}|{note}`)
		end)
	)

	return scope:New("Folder")({ Name = "ZoneBanner" })
end

return ZoneBanner
