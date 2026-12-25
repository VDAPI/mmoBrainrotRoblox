--!strict
-- Round minimap (DESIGN §23, top right), north up: the current map's sketch (paths, water, buildings),
-- the player arrow (camera heading), nearby monsters (bigger dots for elites), NPCs with their service
-- glyph, portals, dungeon gates and gathering nodes. One caption below (UI plan phase 4: the area or the map), the zone
-- colour on the ring, zoom + / − (on PC under the pointer).
-- HUD R02 (hud.minimapa P3-P5, ~85% of the mock-up): an iron medallion: one forged rim with a scale of ticks and an
-- "N" rivet (no second, zone-coloured ring), the zone as a small shield on the rim (its tooltip names it), + / − as two
-- rivets on the rim under the pointer (no dead strip beside the disc); under it the game clock (Hud/GameClock) and the
-- area plate: the name in a fixed size (cut with "…", whole in the tooltip) and the levels on a chip in the band's
-- colour. The frame keeps the zone's size (Logic/HudZones.MINIMAP_W x the minimap's height). On a phone the plate
-- steps away (the area banner names an area on entry) and the clock stays readable (its own counter-scale).
-- S22: monster areas filled stronger in the band colour relative to the player (redrawn after a level-up),
-- level ranges written on them at the closest zoom, the current area's name in its band colour.
-- S25: a click / tap opens the world map centred on the player; quest marks (! / ?) over NPCs, own map marks,
-- the guide target and, when it is out of view (or on another map), an arrow on the edge towards it (or towards
-- the portal on the way). Moving markers come from pools (no instances created while playing).
-- S78 Scout's Eye (ROZWOJ 11.5): Elites are shown MONSTER_RANGE + bonus studs away (own minimapEliteBonus hook or the
-- scoutRange of a party member nearby, Logic/ScoutRange); those beyond the disc get markers pinned to its edge.
-- Without the node (bonus 0) nothing changes. Only monsters the client has streamed in can be shown.
-- S134i: the Elite II hideouts of the map as a fixed skull (ICONS.lair) from the data, never from a monster's state.
-- S101: the world event of this map (its glyph and colour, faded during the warning) while inside the disc (like
-- the quest star, no edge marker).
-- S149b: the world boss's barrow as a fixed crown (ICONS.worldBoss) on its map; while the boss wakes, fights or has just
-- fallen (Logic/WorldBoss.markerOf) a brighter crown, or an arrow on the edge towards it when it is out of the disc.
-- S119: the owner's silhouettes on the markers and icons (UiArtState.decorate / retarget: pooled labels only change
-- properties) and the painted map instead of the drawn sketch once its picture is loaded (same frame as the world map).
-- 2026-12-08: the painted map only while it frames the map as it is (UiArt.paintedFrame); else the relief of the land
-- (UI/MapReliefState, asked for the map the character is on) under the sketch's roads and buildings once rendered.
-- Owner 2026-10-20 "Mapa": the world map's symbol language here too: every fixed symbol is a dark plate in its
-- category's shape and colour (UI/MapSymbol, Logic/MapMarkers), no text over them. Overlapping symbols are nudged
-- apart (up to MapMarkers.NUDGE_MAX), a bigger crowd shows only its most important symbol (spread at the closest
-- zoom). The level ranges at the closest zoom take a free spot or hide. The world map's filter (account setting
-- `mapHide`) hides the same categories here (monster dots always stay). Party, own marks, the quest star and the event
-- sit on round plates too.
-- Owner 2026-12-15 (minimap audit R01, P3-P6, P8): monster dots by threat (LevelBand of the monster's level against the
-- player's: grey easy, green even, orange hard, red too strong; Elites bigger, ringed red, with a skull), gold only for
-- quests (UiPalette.map). One iron rim with the compass letters (they turn with the map in the rotating mode, every
-- symbol and number stays upright) and the PvP zone as a small crest on the rim; + / - as rivets (PC under the pointer).
-- The mouse wheel over the disc zooms, the step is saved (account setting `minimapZoom`); on a phone one rivet switches
-- near / far. Monster dots reach as far as the disc shows (up to MONSTER_RANGE_MAX). A phone keeps plates at least
-- PHONE_PLATE_MIN pixels on screen and shows only the six categories of PHONE_HIDE's complement (quest, party,
-- passages, Elites, the guide target, boss / event). Hovering a symbol names it in a small bubble; a click still opens
-- the world map.
-- 2026-12-15 pvp_list_gonczy (audit pvp_strefy P3 / P7): players of the state branch `pvpMarks` (BountyService) on this
-- map: a wanted player's skull on a red plate, a foe remembered from the death card ❖; off the disc an arrow on its edge.
-- R01 znaczniki (owner 2026-12-15, docs/zespol/questy/R01/znaczniki.md P6-P7): the quest star stays on the disc's edge
-- (faded a little) while the target is out of the disc or on another map (then towards the way out, MapRoute), and the
-- led quest's hunting zone (UI/QuestZoneState) is outlined in the quest gold with "Wolf 3/8" on it.
-- S3 open world (audit R01 minimapa P1 / P2 / P7, owner 2026-12-17), only with the prototype on (Data/WorldLayout):
-- the lands of the open maps in reach live in one world layer that only moves when the region watcher changes the map
-- (no rebuild, no flash on a walk), neighbours shaded behind a dashed border and named on the edge ("Mroczny Bór →"),
-- the region's name at the top for 3 s after walking in, the walked ways as bright roads, passes as `pass` symbols,
-- the outposts of every open map; the quest star (with "320 m"), the guide, party, boss, merchant and the nearest
-- cleared outpost as edge arrows across regions, at most five (Logic/MinimapWorld). Off: everything as before.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local AreaProfileText = require(script.Parent.Parent.Parent.AreaProfileText)
local AreaProfiles = require(ReplicatedStorage.Shared.Data.AreaProfiles)
local AreaState = require(script.Parent.Parent.Parent.AreaState)
local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local CaveRooms = require(ReplicatedStorage.Shared.Logic.CaveRooms)
local CityLandmarks = require(ReplicatedStorage.Shared.Logic.CityLandmarks)
local ArtIcon = require(script.Parent.Parent.Parent.Components.ArtIcon)
local Device = require(script.Parent.Parent.Parent.Device)
local Experiment = require(ReplicatedStorage.Shared.Logic.Experiment)
local Experiments = require(ReplicatedStorage.Shared.Data.Experiments)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local GameClock = require(script.Parent.GameClock) -- HUD R02
local GatherNodes = require(ReplicatedStorage.Shared.Data.GatherNodes)
local GatherSpot = require(ReplicatedStorage.Shared.Logic.GatherSpot)
local HudCover = require(script.Parent.Parent.Parent.HudCover)
local HudStack = require(ReplicatedStorage.Shared.Logic.HudStack)
local HudZones = require(ReplicatedStorage.Shared.Logic.HudZones)
local IconState = require(script.Parent.Parent.Parent.IconState)
local MapSketch = require(script.Parent.Parent.Parent.MapSketch)
local LevelBand = require(ReplicatedStorage.Shared.Logic.LevelBand)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local MapMarks = require(ReplicatedStorage.Shared.Data.MapMarks)
local MapMarkers = require(ReplicatedStorage.Shared.Logic.MapMarkers)
local MapRelief = require(ReplicatedStorage.Shared.Logic.MapRelief)
local MapReliefState = require(script.Parent.Parent.Parent.MapReliefState)
local MapRoute = require(ReplicatedStorage.Shared.Logic.MapRoute)
local Nameplate = require(ReplicatedStorage.Shared.Logic.Nameplate)
local MapSymbol = require(script.Parent.Parent.Parent.MapSymbol)
local MinimapWorld = require(ReplicatedStorage.Shared.Logic.MinimapWorld)
local NavTarget = require(script.Parent.Parent.Parent.NavTarget)
local PhoneLayout = require(script.Parent.Parent.Parent.PhoneLayout)
local NpcMarkState = require(script.Parent.Parent.Parent.NpcMarkState)
local Net = require(ReplicatedStorage.Shared.Net)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local PathData = require(ReplicatedStorage.Shared.Data.Paths)
local Paths = require(ReplicatedStorage.Shared.Logic.Paths)
local Portals = require(ReplicatedStorage.Shared.Data.Portals)
local QuestTrack = require(script.Parent.Parent.Parent.QuestTrack)
local QuestZoneState = require(script.Parent.Parent.Parent.QuestZoneState)
local State = require(script.Parent.Parent.Parent.State)
local ScoutRange = require(ReplicatedStorage.Shared.Logic.ScoutRange)
local Text = require(script.Parent.Parent.Parent.Text)
local TextMeasure = require(script.Parent.Parent.Parent.TextMeasure)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Tooltip = require(script.Parent.Parent.Parent.Components.Tooltip)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WagonList = require(ReplicatedStorage.Shared.Logic.WagonList)
local WanderingMerchant = require(ReplicatedStorage.Shared.Logic.WanderingMerchant)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)
local WorldEvents = require(ReplicatedStorage.Shared.Logic.WorldEvents)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldPos = require(script.Parent.Parent.Parent.WorldPos)
local WorldWays = require(ReplicatedStorage.Shared.Data.WorldWays)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>
type UsedAs<T> = Fusion.UsedAs<T>

local SIZE = 188 -- HUD R02: the disc (was 220; ~85% of the mock-up)
-- HUD R02: the frame (the zone's size: Logic/HudZones.MINIMAP_W wide, the height HudStack.RIGHT_TOP counts), the
-- forged rim round the disc and the medallion's centre in the frame (right-aligned, INSET from its top-right corner)
local FRAME_W = HudZones.MINIMAP_W
local FRAME_H = HudStack.RIGHT_TOP - HudStack.MARGIN - HudStack.ICON - 2 * HudStack.GAP
local RIM = 7
local OUTER = SIZE + 2 * RIM
local INSET = 4
local CX, CY = FRAME_W - INSET - OUTER / 2, INSET + OUTER / 2
local RIM_R = SIZE / 2 + RIM / 2 -- radius of the rim's middle line (the rivets, ticks and the shield sit on it)
local TICKS = 24
local RIVET = 18 -- the "N" rivet and the zone shield
local NIT = 22 -- a zoom rivet (drawn); its button keeps the touch size
local NIT_ANGLES = { plus = 215, minus = 245 } -- degrees clockwise from north
local SHIELD_ANGLE = 45
-- the row under the medallion: the area plate right-aligned, the game clock left of it
local ROW_Y = INSET + OUTER + 6
local PLATE_W, PLATE_H = 186, 26
local CHIP_PAD = 6
local ZOOMS = { 0.25, 0.4, 0.6, 0.9 }
local ZOOM_DEFAULT = 2
local ZOOM_SEND_DELAY = 0.6 -- s: wheel steps of a moment go to the server as one SetSetting (rate limit 2/s)
-- Audit P5: monster dots as far as the disc shows, never past this (streaming radius 512, a dense hunting ground).
local MONSTER_RANGE_MAX = 440
local MONSTER_DOTS = 80
local MAX_MARKS = 8
local RING = 12 -- the iron rim, drawn over the disc's outer edge
local CULL_STEP = 24 -- pixels the map moves before the pieces off the disc are looked over again
local INNER = SIZE / 2 - RING -- the visible radius of the map inside the rim
local EDGE = INNER - 8 -- pixels from the centre where the edge arrow sits
local HINT_RADIUS = 12 -- hover: how close (pixels) the pointer must be to a symbol
-- Audit P6: on a phone the plates and the caption keep these sizes on screen (after the minimap's UIScale), and only
-- quest, party, passages, Elites, the guide target and boss / event show; the rest is in the world map.
local PHONE_PLATE_MIN = 16
local PHONE_HIDE: { [string]: boolean } =
	{ shop = true, smith = true, bank = true, npc = true, node = true, mark = true, exp = true }
local ELITE_PINS = 8 -- S78: edge markers of Elites beyond the disc (Scout's Eye)
local ELITE_STARS = 10 -- elites audit 2026-12-15: Elites in the disc as their ★ / ★★ (Logic/Nameplate.badge)
local ZONE_COLORS = {
	green = Theme.Zone.Green,
	yellow = Theme.Zone.Yellow,
	red = Theme.Zone.Red,
}
-- S136: the drawing keeps its colours (Data/UiPalette.map)
local MAP = UiPalette.map
local ICONS: { [string]: { glyph: string, color: string } } = {
	portal = { glyph = "◎", color = MAP.portal },
	-- audit R01 mapa-okno P5: the same glyph as the world map's symbol (Logic/MapMarkers)
	cave = { glyph = MapMarkers.byId.cave.glyph, color = MAP.cave },
	dungeon = { glyph = MapMarkers.byId.dungeon.glyph, color = MAP.dungeon },
	node = { glyph = MapMarkers.byId.node.glyph, color = MAP.node },
	-- owner 2026-12-15 (audit R01 zbieranie P2): ore and herb nodes have their own glyphs (the painted icon wins when
	-- loaded); a node this player gathered is greyed until it grows back (state gatherSpent, Logic/GatherSpot)
	vein = { glyph = "⌒", color = MAP.vein },
	bush = { glyph = "♧", color = MAP.bush },
	spawn = { glyph = "", color = MAP.spawn },
	lair = { glyph = MapMarkers.byId.lair.glyph, color = MAP.lair }, -- S134i: an Elite II hideout (a fixed marker, like a cave)
	worldBoss = { glyph = "◈", color = MAP.worldBoss }, -- S149b: the world boss's barrow (fixed) and the live boss
}

local PLAYER_ART = UiArt.mapIcon("player")
local PVP_WANTED_ART = UiArt.mark("skull")
local PVP_FOE_ART = UiArt.hudIcon("target")
local STROKE = 0.3 -- the glyphs' stroke (glyph)
local SYMBOL = 20 -- plate of a fixed symbol (pixels; also the spacing of the declutter)
local NODE_SYMBOL = 13
local SYMBOL_ART = 15
local NODE_ART = 10
local PLATE_SIGN = 16 -- the area plate: the picture before the name
local MARKER = 18 -- round plate of the moving markers (party, own marks, quest star, event)
local PVP_MARKS = 4 -- P3 / P7: wanted players and remembered foes shown at once
local PVP_WANTED = UiPalette.zone.red
local PVP_FOE = UiPalette.zone.yellow
-- sketch icon type -> symbol category (Logic/MapMarkers)
local SKETCH_CATEGORY: { [string]: string } = { portal = "travel", cave = "cave", dungeon = "dungeon", node = "node" }
local PRIORITY: { [string]: number } = {
	travel = 40,
	pass = 39, -- S3 open world (audit R01 minimapa P7): a pass between two regions
	outpost = 38, -- map thread: an outpost with a wagon
	cave = 40,
	worldboss = 35,
	dungeon = 30,
	lair = 30,
	room = 28, -- audit 2026-12-15: an Elite II's fixed room in a cave (★★)
	npc = 20,
	building = 18, -- owner 2026-12-17: a major city building (under the NPC at its door)
	node = 10,
}

-- S3 open world (audit R01 minimapa P1 / P2 / P7; Data/WorldLayout): the lands of the open maps in reach stay built in one world layer that only moves when
-- the region watcher changes the map, the neighbours faded behind a thin dashed border with their names on the edge,
-- the walked ways as bright roads, one budget of edge arrows (Logic/MinimapWorld).
local NEIGHBOUR_DIM = 0.55 -- transparency of the shade over a neighbour's land (1 = no shade)
local DASH_SEGMENT = 96 -- pixels of one dashed border piece (four dashes from one UIGradient)
local DASH_WIDTH = 1
local ROAD_MIN, ROAD_MAX = 4, 12 -- pixels of a walked way (its floor's width at the zoom, clamped)
local REGION_NAME_TIME = 3 -- s: the region's name at the top of the disc after walking into it
local LABEL_INSET = 12 -- pixels inside the visible radius where a neighbour's name sits
-- the four dashes of a border piece: opaque, then clear, four times
local DASHES = (function(): NumberSequence
	local points = {}
	for k = 0, 3 do
		local t = k * 0.25
		table.insert(points, NumberSequenceKeypoint.new(t, 0))
		table.insert(points, NumberSequenceKeypoint.new(t + 0.124, 0))
		table.insert(points, NumberSequenceKeypoint.new(t + 0.125, 1))
		table.insert(points, NumberSequenceKeypoint.new(t + 0.249, 1))
	end
	table.insert(points, NumberSequenceKeypoint.new(1, 1))
	return NumberSequence.new(points)
end)()

-- A fixed symbol before the declutter (owner 2026-10-20 "Mapa").
type Candidate = {
	key: string,
	category: string,
	glyph: string,
	art: string?,
	color: Color3?,
	p: Vector2,
	priority: number,
	mark: any,
	faded: boolean?,
	hint: string?, -- Locale key of its name (audit P8)
}

-- A moving marker's label on a round dark plate ringed in its colour (the world map's look).
local function onPlate(label: TextLabel, color: Color3)
	label.BackgroundColor3 = MapSymbol.PLATE_COLOR
	label.BackgroundTransparency = 0.08
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = label
	local stroke = Instance.new("UIStroke")
	stroke.Name = "Ring"
	stroke.Color = color
	stroke.Thickness = 1.5
	stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	stroke.Parent = label
	local padding = Instance.new("UIPadding")
	padding.PaddingTop = UDim.new(0, 3)
	padding.PaddingBottom = UDim.new(0, 3)
	padding.PaddingLeft = UDim.new(0, 3)
	padding.PaddingRight = UDim.new(0, 3)
	padding.Parent = label
end

local function ringOf(label: TextLabel, color: Color3)
	local ring = label:FindFirstChild("Ring") :: UIStroke?
	if ring then
		ring.Color = color
	end
end

-- Audit P3 (owner 2026-12-15, replaces W28's family colours: the family stays in the world map and the bestiary): the
-- colour of a monster's dot is its threat, from the same level bands as the hunting grounds' fill (Logic/LevelBand):
-- grey easy (10+ levels under), green even (the green and white bands), orange hard, red too strong.
local THREAT_COLORS: { [LevelBand.Band]: Color3 } = {
	grey = Theme.tint(MAP.threatEasy),
	green = Theme.tint(MAP.threatEven),
	white = Theme.tint(MAP.threatEven),
	yellow = Theme.tint(MAP.threatHard),
	red = Theme.tint(MAP.threatDeadly),
}
local DOT_OUTLINE = Theme.tint(MAP.dotOutline)
local ELITE_RIM = Theme.tint(MAP.eliteRim)
local function threatColor(model: Instance, playerLevel: number): Color3
	local monsterLevel = model:GetAttribute("Level")
	if type(monsterLevel) ~= "number" then
		return THREAT_COLORS["white" :: LevelBand.Band]
	end
	return THREAT_COLORS[LevelBand.of(monsterLevel, playerLevel)]
end

-- Rotates a vector by `degrees` the way GuiObject.Rotation turns things on screen (clockwise, y down).
local function turned(v: Vector2, degrees: number): Vector2
	local a = math.rad(degrees)
	local c, s = math.cos(a), math.sin(a)
	return Vector2.new(v.X * c - v.Y * s, v.X * s + v.Y * c)
end

local function glyph(parent: Instance, text: string, color: string, position: Vector2, size: number, z: number?)
	local label = Instance.new("TextLabel")
	label.AnchorPoint = Vector2.new(0.5, 0.5)
	label.Position = UDim2.fromOffset(position.X, position.Y)
	label.Size = UDim2.fromOffset(size, size)
	label.BackgroundTransparency = 1
	label.Text = text
	label.TextScaled = true
	label.FontFace = Theme.Fonts.BodyBold
	label.TextColor3 = Theme.tint(color)
	label.TextStrokeTransparency = STROKE
	label.ZIndex = z or 3
	label.Parent = parent
	return label
end

export type Props = {
	ShowWindow: (id: string) -> (),
	-- HUD R02: the frame's place in the HUD's layer (it stands on its own, UI/HudSlots.bind "minimap")
	Position: Fusion.UsedAs<UDim2>?,
	AnchorPoint: Fusion.UsedAs<Vector2>?,
}

local function Minimap(scope: Scope, props: Props): Instance
	local labelsCovered = scope:Value(false) -- UI plan phase 2: an open window covers the minimap
	local zone = State.Value({ "zone" })
	local mapId = State.Value({ "character", "location", "map" })
	local zoomIndex = scope:Value(ZOOM_DEFAULT)
	local scale = scope:Computed(function(use): number
		return ZOOMS[use(zoomIndex)]
	end)
	-- Audit P5: the zoom step is the account's (SetSetting "minimapZoom"); the steps of a moment are sent once.
	local savedZoom = State.Value({ "account", "settings", "minimapZoom" })
	local zoomSending = false
	local zoomToken = 0
	scope:Observer(savedZoom):onBind(function()
		local saved = Fusion.peek(savedZoom)
		if not zoomSending and type(saved) == "number" then
			zoomIndex:set(math.clamp(math.floor(saved), 1, #ZOOMS))
		end
	end)
	local function setZoom(index: number)
		index = math.clamp(index, 1, #ZOOMS)
		if index == Fusion.peek(zoomIndex) then
			return
		end
		zoomIndex:set(index)
		zoomSending = true
		zoomToken += 1
		local token = zoomToken
		task.delay(ZOOM_SEND_DELAY, function()
			if token == zoomToken then
				zoomSending = false
				Net.Send("SetSetting", "minimapZoom", index)
			end
		end)
	end
	-- Audit P6: the minimap's UIScale on a phone (nil elsewhere): plates and the caption grow to stay readable.
	local phoneScale = scope:Computed(function(use): number?
		if not use(PhoneLayout.Compact) then
			return nil
		end
		local place = use(PhoneLayout.Places).minimap
		return if place and place.scale and place.scale > 0 then place.scale else nil
	end)
	-- A size of `base` pixels at scale 1, grown on a phone to keep `least` pixels on screen.
	local function fit(base: number, least: number?): number
		local factor = Fusion.peek(phoneScale)
		return if factor then math.max(base, math.ceil((least or PHONE_PLATE_MIN) / factor)) else base
	end

	local canvas = scope:New("Frame")({
		Name = "Canvas",
		BackgroundTransparency = 1,
	}) :: Frame
	-- Rotating mode (option "minimapRotate", S14) turns this holder so the camera direction points up.
	local holder = scope:New("Frame")({
		Name = "Holder",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5),
		Size = UDim2.fromOffset(SIZE, SIZE),
		BackgroundTransparency = 1,
	}) :: Frame
	canvas.Parent = holder
	-- S3: the world layer: world studs * scale from its origin, placed for the current map; under everything else of
	-- the canvas
	local world: Frame? = nil
	do
		local layer = Instance.new("Frame")
		layer.Name = "World"
		layer.BackgroundTransparency = 1
		layer.Size = UDim2.fromOffset(0, 0)
		layer.ZIndex = 0
		layer.Visible = false
		layer.Parent = canvas
		world = layer
	end
	local rotating = State.Value({ "account", "settings", "minimapRotate" })
	local northPosition = scope:Value(UDim2.new(0.5, 0, 0.5, -RIM_R))
	-- Audit P4: the map's turn on screen (degrees, 0 = north up); the compass letters ride the rim with it.
	local mapTurn = scope:Value(0)
	local playerPixel = Vector2.zero -- the canvas pixel under the disc's centre
	local dynamic = scope:New("Frame")({
		Name = "Dynamic",
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1),
		ZIndex = 3,
		Parent = canvas,
	}) :: Frame

	-- Pools of the moving markers (S25): created once, only moved and shown / hidden.
	local questStar = glyph(dynamic, "★", MAP.quest, Vector2.zero, MARKER, 6)
	questStar.Visible = false
	onPlate(questStar, Theme.tint(MAP.quest))
	UiArtState.decorate(questStar, UiArt.mapIcon("quest"), { size = SYMBOL_ART })
	local navGlyph = glyph(dynamic, "◆", MAP.guide, Vector2.zero, 18, 7)
	navGlyph.Visible = false
	UiArtState.decorate(navGlyph, UiArt.mapIcon("guide"))
	local navArrow = glyph(dynamic, "▲", MAP.guide, Vector2.zero, 20, 8)
	navArrow.TextStrokeTransparency = 0
	navArrow.Visible = false
	local markPool: { TextLabel } = {}
	for i = 1, MAX_MARKS do
		markPool[i] = glyph(dynamic, "▲", MAP.flag, Vector2.zero, MARKER, 6)
		markPool[i].Visible = false
		onPlate(markPool[i], Theme.tint(MAP.flag))
		UiArtState.decorate(markPool[i], nil, { size = SYMBOL_ART })
	end
	-- S134d: the Invasion zone's circle (radius from the state); the disc's CanvasGroup clips it
	local eventZone = Instance.new("Frame")
	eventZone.Name = "EventZone"
	eventZone.AnchorPoint = Vector2.new(0.5, 0.5)
	eventZone.BackgroundTransparency = 0.82
	eventZone.BorderSizePixel = 0
	eventZone.ZIndex = 2
	eventZone.Visible = false
	eventZone.Parent = dynamic
	local eventZoneCorner = Instance.new("UICorner")
	eventZoneCorner.CornerRadius = UDim.new(0.5, 0)
	eventZoneCorner.Parent = eventZone
	-- R01 znaczniki: the led quest's hunting zone (an outline in the quest gold, its count on top), placed each tick
	local questZone = Instance.new("Frame")
	questZone.Name = "QuestZone"
	questZone.BackgroundColor3 = Theme.tint(MAP.quest)
	questZone.BackgroundTransparency = 0.88
	questZone.BorderSizePixel = 0
	questZone.ZIndex = 2
	questZone.Visible = false
	questZone.Parent = dynamic
	local questZoneStroke = Instance.new("UIStroke")
	questZoneStroke.Color = Theme.tint(MAP.quest)
	questZoneStroke.Thickness = 2
	questZoneStroke.Parent = questZone
	local questZoneCaption = Instance.new("TextLabel")
	questZoneCaption.Name = "Caption"
	questZoneCaption.AnchorPoint = Vector2.new(0.5, 1)
	questZoneCaption.Position = UDim2.fromScale(0.5, 0)
	questZoneCaption.Size = UDim2.fromOffset(110, 14)
	questZoneCaption.BackgroundTransparency = 1
	questZoneCaption.FontFace = Theme.Fonts.BodyBold
	questZoneCaption.TextScaled = true
	questZoneCaption.TextColor3 = Theme.tint(MAP.quest)
	questZoneCaption.TextStrokeColor3 = Theme.Shade
	questZoneCaption.TextStrokeTransparency = 0.2
	questZoneCaption.ZIndex = 3
	questZoneCaption.Parent = questZone
	local eventZoneStroke = Instance.new("UIStroke")
	eventZoneStroke.Thickness = 1.5
	eventZoneStroke.Parent = eventZone
	local eventGlyph = glyph(dynamic, MapSymbol.glyph("event"), MAP.event, Vector2.zero, MARKER + 2, 6)
	eventGlyph.Visible = false
	onPlate(eventGlyph, Theme.tint(MAP.event))
	UiArtState.decorate(eventGlyph, MapSymbol.art("event"), { size = MARKER })
	-- owner 2026-12-15: the fishing shoal (ShoalService), under the events filter
	local shoalGlyph = glyph(dynamic, "≈", MAP.fishing, Vector2.zero, MARKER + 2, 6)
	shoalGlyph.Visible = false
	onPlate(shoalGlyph, Theme.tint(MAP.fishing))
	UiArtState.decorate(shoalGlyph, UiArt.mapIcon("fishing"), { size = SYMBOL_ART })
	-- S149b: the live world boss (in the disc) and the arrow towards it (out of the disc)
	local bossGlyph = glyph(dynamic, ICONS.worldBoss.glyph, ICONS.worldBoss.color, Vector2.zero, 22, 7)
	bossGlyph.Visible = false
	UiArtState.decorate(bossGlyph, UiArt.mapIcon("worldboss"), { size = 22 })
	local bossArrow = glyph(dynamic, "▲", ICONS.worldBoss.color, Vector2.zero, 16, 8)
	bossArrow.TextStrokeTransparency = 0
	bossArrow.Visible = false
	-- S159w: the wandering merchant's caravan while a visit runs on this map (an arrow on the edge when it is off the disc)
	local merchantGlyph = glyph(dynamic, "$", WanderingMerchant.Data.look.canvas, Vector2.zero, 18, 7)
	merchantGlyph.Visible = false
	UiArtState.decorate(merchantGlyph, UiArt.service("vendors"), { size = 20 })
	local merchantArrow = glyph(dynamic, "▲", WanderingMerchant.Data.look.canvas, Vector2.zero, 14, 8)
	merchantArrow.TextStrokeTransparency = 0
	merchantArrow.Visible = false
	local partyPool: { TextLabel } = {}
	local partyArrows: { TextLabel } = {} -- S3 (P2): party members past the disc (open world only)
	for i = 1, 4 do
		partyPool[i] = glyph(dynamic, "●", MAP.party, Vector2.zero, MARKER - 2, 5)
		partyPool[i].Visible = false
		onPlate(partyPool[i], Theme.tint(MAP.party))
		UiArtState.decorate(partyPool[i], UiArt.mapIcon("party"), { size = NODE_ART + 2 })
		local arrow = glyph(dynamic, "▲", MAP.party, Vector2.zero, 14, 8)
		arrow.TextStrokeTransparency = 0
		arrow.Visible = false
		partyArrows[i] = arrow
	end
	-- S3 (P2): the nearest outpost with a wagon whose road is cleared, when it is past the disc
	local outpostArrow = glyph(dynamic, "▲", MAP.catTravel, Vector2.zero, 14, 8)
	outpostArrow.TextStrokeTransparency = 0
	outpostArrow.Visible = false
	-- S3 (P2): the quest star's distance while it sits on the edge ("320 m"), open world only
	local questDistance = Instance.new("TextLabel")
	questDistance.Name = "Distance"
	questDistance.AnchorPoint = Vector2.new(0.5, 0)
	questDistance.Position = UDim2.new(0.5, 0, 1, 1)
	questDistance.Size = UDim2.fromOffset(44, Theme.TextSize.Tiny + 2)
	questDistance.BackgroundTransparency = 1
	questDistance.FontFace = Theme.Fonts.BodyBold
	questDistance.TextSize = Theme.TextSize.Tiny
	questDistance.TextColor3 = Theme.tint(MAP.quest)
	questDistance.TextStrokeColor3 = Theme.Shade
	questDistance.TextStrokeTransparency = 0.1
	questDistance.ZIndex = 7
	questDistance.Visible = false
	questDistance.Parent = questStar
	-- S3 (P1): the neighbours' names on the disc's edge (in the disc, upright: not turned with the map) and the
	-- region's name at the top for a moment after walking into it
	local function edgeText(name: string, size: number): TextLabel
		local label = Instance.new("TextLabel")
		label.Name = name
		label.AutomaticSize = Enum.AutomaticSize.X
		label.Size = UDim2.fromOffset(0, size + 4)
		label.BackgroundColor3 = Theme.tint(MAP.plate)
		label.BackgroundTransparency = 0.3
		label.FontFace = Theme.Fonts.BodyBold
		label.TextSize = size
		label.TextColor3 = Theme.tint(MAP.label)
		label.TextStrokeColor3 = Theme.Shade
		label.TextStrokeTransparency = 0.4
		label.ZIndex = 8
		label.Visible = false
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0, 4)
		corner.Parent = label
		local padding = Instance.new("UIPadding")
		padding.PaddingLeft = UDim.new(0, 4)
		padding.PaddingRight = UDim.new(0, 4)
		padding.Parent = label
		return label
	end
	local neighbourLabels: { TextLabel } = {}
	for i = 1, MinimapWorld.MAX_LABELS do
		local label = edgeText(`Neighbour{i}`, Theme.TextSize.Tiny)
		label.TextTransparency = 0.1
		neighbourLabels[i] = label
	end
	local regionName = edgeText("RegionName", Theme.TextSize.Small)
	regionName.AnchorPoint = Vector2.new(0.5, 0)
	regionName.Position = UDim2.new(0.5, 0, 0, RING + 6)
	regionName.TextColor3 = Theme.Brass.Bright
	local regionToken = 0
	-- P3 / P7: wanted players and remembered foes (in the disc: a plate; beyond it: an arrow on the edge)
	local pvpPool: { TextLabel } = {}
	local pvpArrows: { TextLabel } = {}
	for i = 1, PVP_MARKS do
		pvpPool[i] = glyph(dynamic, "∅", PVP_WANTED, Vector2.zero, MARKER, 6)
		pvpPool[i].Visible = false
		onPlate(pvpPool[i], Theme.tint(PVP_WANTED))
		UiArtState.decorate(pvpPool[i], PVP_WANTED_ART, { size = SYMBOL_ART })
		local arrow = glyph(dynamic, "▲", PVP_WANTED, Vector2.zero, 14, 8)
		arrow.TextStrokeTransparency = 0
		arrow.Visible = false
		pvpArrows[i] = arrow
	end
	-- S78: Elites beyond the disc (Scout's Eye), nearest first.
	local elitePins: { TextLabel } = {}
	for i = 1, ELITE_PINS do
		local pin = glyph(dynamic, "▲", MAP.label, Vector2.zero, 14, 7)
		pin.TextColor3 = Theme.Brass.Bright
		pin.TextStrokeTransparency = 0.3
		pin.Visible = false
		elitePins[i] = pin
	end
	-- elites audit 2026-12-15 (one mark everywhere): an Elite is its gold ★, an Elite II its purple ★★, as on its plate
	local starPool: { TextLabel } = {}
	for i = 1, ELITE_STARS do
		local star = glyph(dynamic, "★", MAP.label, Vector2.zero, 18, 5)
		star.TextStrokeTransparency = 0
		star.Visible = false
		starPool[i] = star
	end
	-- alchemia: kociol (2026-12-15): the Tracker's Extract shows herb bushes and ore veins up for gathering nearby,
	-- brightly, with an arrow on the edge for those past the disc
	local trackPool: { TextLabel } = {}
	for i = 1, Experiments.TRACK_MAX do
		local mark = glyph(dynamic, "•", MAP.vein, Vector2.zero, 14, 5)
		mark.TextStrokeTransparency = 0.2
		mark.Visible = false
		UiArtState.decorate(mark, nil, { size = 16 })
		trackPool[i] = mark
	end
	local cauldronState = State.Value({ "character", "cauldron" })
	local dotPool: { Frame } = {}
	for i = 1, MONSTER_DOTS do
		local dot = Instance.new("Frame")
		dot.AnchorPoint = Vector2.new(0.5, 0.5)
		dot.BorderSizePixel = 0
		dot.ZIndex = 4
		dot.Visible = false
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0.5, 0)
		corner.Parent = dot
		-- W28: a dark rim so the dot reads on light and dark ground alike
		local rim = Instance.new("UIStroke")
		rim.Name = "Rim"
		rim.Color = DOT_OUTLINE
		rim.Thickness = 1.5
		rim.Transparency = 0.15
		rim.Parent = dot
		-- Audit P3: an Elite's skull (shown only on Elites)
		local skull = Instance.new("TextLabel")
		skull.Name = "Skull"
		skull.AnchorPoint = Vector2.new(0.5, 0.5)
		skull.Position = UDim2.fromScale(0.5, 0.5)
		skull.Size = UDim2.fromScale(0.85, 0.85)
		skull.BackgroundTransparency = 1
		skull.Text = "∅"
		skull.TextScaled = true
		skull.FontFace = Theme.Fonts.BodyBold
		skull.TextColor3 = Theme.tint(MAP.label)
		skull.TextStrokeTransparency = 0.4
		skull.ZIndex = 5
		skull.Visible = false
		skull.Parent = dot
		UiArtState.decorate(skull, UiArt.mark("skull"))
		dot.Parent = dynamic
		dotPool[i] = dot
	end
	-- Audit P4: what stays upright while the map turns (the fixed symbols of a drawing join in `redraw`), and P6: the
	-- moving markers' sizes at scale 1 (grown on a phone).
	local uprightPool: { GuiObject } = { questStar, navGlyph, eventGlyph, bossGlyph, merchantGlyph }
	local sized: { { label: GuiObject, base: number } } = {
		{ label = questStar, base = MARKER },
		{ label = navGlyph, base = 18 },
		{ label = eventGlyph, base = MARKER + 2 },
		{ label = bossGlyph, base = 22 },
		{ label = merchantGlyph, base = 18 },
	}
	for _, label in markPool do
		table.insert(uprightPool, label)
		table.insert(sized, { label = label :: GuiObject, base = MARKER })
	end
	for _, label in partyPool do
		table.insert(uprightPool, label)
		table.insert(sized, { label = label :: GuiObject, base = MARKER - 2 })
	end
	for _, dot in dotPool do
		table.insert(uprightPool, dot)
	end
	local dotBoost = 1 -- dots grow with the plates on a phone
	scope:Observer(phoneScale):onBind(function()
		for _, entry in sized do
			local side = fit(entry.base)
			entry.label.Size = UDim2.fromOffset(side, side)
		end
		dotBoost = fit(SYMBOL) / SYMBOL
	end)
	local uprightFixed: { GuiObject } = {} -- this drawing's symbols and level ranges
	local uprightAngle = 0 -- the counter-rotation they carry now
	-- Audit P8: what the pointer can name: this drawing's symbols and areas (canvas pixels) and the moving markers.
	type Hint = { p: Vector2, key: string?, text: string? }
	local fixedHints: { Hint } = {}
	local areaHints: { { a1: Vector2, a2: Vector2, key: string, range: string } } = {}
	local liveHints: { Hint } = {}

	local current: MapSketch.Sketch? = nil
	-- Owner 2026-10-20 "Mapa": the world map's filter (hidden categories) applies here too.
	local hideSetting = State.Value({ "account", "settings", "mapHide" })
	local hidden = scope:Computed(function(use): { [string]: boolean }
		local set = MapMarkers.hiddenSet(use(hideSetting))
		if use(phoneScale) then
			for category in PHONE_HIDE do
				set[category] = true
			end
		end
		return set
	end)
	local redrawNow: () -> ()
	local currentScale = 0
	local currentMap = ""
	local currentLevel = 0
	local paintedShown = false -- S119: whether the disc shows the painted map (repaint only when this flips)
	local reliefShown: Content? = nil -- 2026-12-08: the relief of the land it shows (redraw when this changes)
	local level = State.Value({ "character", "level" })
	-- S78: own Scout's Eye from narrow branches only (`character` changes with every HP change, as UI/GroupLuck).
	local pathState = State.Value({ "character", "path" })
	local equipment = State.Value({ "character", "equipment" })
	local classId = State.Value({ "character", "class" })
	local ownBonus = scope:Computed(function(use): number
		local class, lv = use(classId), use(level)
		if type(class) ~= "string" or type(lv) ~= "number" then
			return 0
		end
		local char = { class = class, level = lv, path = use(pathState) }
		local hooks = Paths.passiveTotals(char, Paths.weaponTypesOf(use(equipment))).hooks
		return math.floor((hooks.minimapEliteBonus or 0) + 0.5)
	end)

	-- owner 2026-12-15 (P2): spots of this player's gathered nodes (state gatherSpent, still running)
	local spentHere: { [string]: boolean } = {}
	local function readSpent()
		table.clear(spentHere)
		local list = State.Get({ "gatherSpent" })
		if type(list) ~= "table" then
			return
		end
		local now = Workspace:GetServerTimeNow()
		for spot, untilTime in list do
			if type(spot) == "string" and type(untilTime) == "number" and untilTime > now then
				spentHere[spot] = true
			end
		end
	end
	readSpent()

	-- The land of a map (S119: the painted map once loaded, same frame as the world map; 2026-12-08: only a picture of
	-- the map as it is, without one the relief of its land once rendered; else the sketch) into `parent`, sized
	-- sketch.size * s. `ask`: request the relief (only for the map the character is on: MapReliefState keeps few).
	-- Returns whether the painted map shows and the relief it shows.
	local function drawLand(
		parent: Instance,
		id: string,
		sketch: MapSketch.Sketch,
		s: number,
		ask: boolean
	): (boolean, Content?)
		local frame = UiArt.paintedFrame(id)
		local paintedKey = UiArt.map(id)
		UiArtState.ensureKey(if frame then paintedKey else nil)
		local look = if frame then UiArtState.lookNow(paintedKey) else nil
		local painted = frame ~= nil and look ~= nil
		if ask then
			MapReliefState.request(id)
		end
		local relief = if painted then nil else MapReliefState.content(id)
		if frame and look then
			local corner = MapSketch.toPixel(sketch, s, frame.x0, frame.z0)
			local image = Instance.new("ImageLabel")
			image.Name = "Painted"
			image.Position = UDim2.fromOffset(corner.X, corner.Y)
			image.Size = UDim2.fromOffset(frame.size * s, frame.size * s)
			image.BackgroundTransparency = 1
			image.ScaleType = Enum.ScaleType.Stretch
			image.ZIndex = 1
			UiArtState.apply(image, look)
			image.Parent = parent
		elseif relief then
			local x0, z0, side = MapRelief.frame(id)
			local corner = MapSketch.toPixel(sketch, s, x0, z0)
			local image = Instance.new("ImageLabel")
			image.Name = "Relief"
			image.Position = UDim2.fromOffset(corner.X, corner.Y)
			image.Size = UDim2.fromOffset(side * s, side * s)
			image.BackgroundTransparency = 1
			image.ScaleType = Enum.ScaleType.Stretch
			image.ImageContent = relief
			image.ZIndex = 1
			image.Parent = parent
			MapSketch.draw(parent, sketch, s, MapSketch.overRelief)
		else
			MapSketch.draw(parent, sketch, s)
		end
		return painted, relief
	end

	-- 2026-12-25 (lagi): the city's sketch alone is ~1800 frames and the disc shows a quarter of them; the pieces of the
	-- drawn lands (and the roads) that lie off the disc are hidden, looked over again once it has moved CULL_STEP pixels.
	type Piece = { object: Frame, x: number, y: number, r: number, shown: boolean }
	local pieces: { [Instance]: { Piece } } = {} -- by the layer they are drawn in
	local culledAt: Vector2? = nil -- the canvas pixel of the last look (nil: look at the next frame)
	-- Takes in the sketch frames right under `layer` (pictures, shades and symbols stay as they are).
	local function watchPieces(layer: Instance)
		local list: { Piece } = {}
		for _, child in layer:GetChildren() do
			if child:IsA("Frame") and child.Size.X.Scale == 0 and child.Size.X.Offset > 0 then
				local size = Vector2.new(child.Size.X.Offset, child.Size.Y.Offset)
				local at = Vector2.new(child.Position.X.Offset, child.Position.Y.Offset)
					+ size * (Vector2.new(0.5, 0.5) - child.AnchorPoint)
				table.insert(
					list,
					{ object = child, x = at.X, y = at.Y, r = size.Magnitude / 2, shown = child.Visible }
				)
			end
		end
		pieces[layer] = list
		culledAt = nil
	end
	local function cull(at: Vector2)
		local last = culledAt
		if last and (at - last).Magnitude < CULL_STEP then
			return
		end
		culledAt = at
		for layer, list in pieces do
			if not layer.Parent then
				pieces[layer] = nil
				continue
			end
			-- where the disc's centre is inside this layer
			local ox, oy = at.X, at.Y
			local object: Instance? = layer
			while object and object ~= canvas and object:IsA("GuiObject") do
				ox -= object.Position.X.Offset
				oy -= object.Position.Y.Offset
				object = object.Parent
			end
			for _, piece in list do
				local reach = SIZE / 2 + CULL_STEP + 2 + piece.r
				local dx, dy = piece.x - ox, piece.y - oy
				local shown = dx * dx + dy * dy < reach * reach
				if shown ~= piece.shown then
					piece.shown = shown
					piece.object.Visible = shown
				end
			end
		end
	end

	-- S3 (audit R01 minimapa P1 / P7): the world layer. One land per open map in reach, built at the zoom and then only
	-- moved with the layer when the map changes (no rebuild, no flash on a walk across a seam); a neighbour's land
	-- under a shade, every land framed by a thin dashed line, the walked ways on top as bright roads.
	type Land = { frame: Frame, dim: Frame, painted: boolean, relief: Content? }
	local lands: { [string]: Land } = {}
	local worldScale = 0
	local roads: Frame? = nil
	local function worldOn(id: string): boolean
		return world ~= nil and MinimapWorld.rectOf(id) ~= nil
	end
	-- a dashed line of `length` pixels from (x, y), along x (`vertical` false) or y, inside `parent`
	local function dashedLine(parent: Instance, x: number, y: number, length: number, vertical: boolean)
		local done = 0
		while done < length do
			local piece = math.min(DASH_SEGMENT, length - done)
			local line = Instance.new("Frame")
			line.Name = "Border"
			line.BorderSizePixel = 0
			line.BackgroundColor3 = Theme.tint(MAP.label)
			line.BackgroundTransparency = 0.35
			line.ZIndex = 6
			if vertical then
				line.Position = UDim2.fromOffset(x, y + done)
				line.Size = UDim2.fromOffset(DASH_WIDTH, piece)
			else
				line.Position = UDim2.fromOffset(x + done, y)
				line.Size = UDim2.fromOffset(piece, DASH_WIDTH)
			end
			local gradient = Instance.new("UIGradient")
			gradient.Transparency = DASHES
			gradient.Rotation = if vertical then 90 else 0
			gradient.Parent = line
			line.Parent = parent
			done += DASH_SEGMENT
		end
	end
	local function buildLand(id: string): boolean
		local sketch = MapSketch.get(id)
		local map = Maps.get(id)
		if not sketch or not map or not world then
			return false
		end
		local s = worldScale
		local w, h = sketch.size.x * s, sketch.size.z * s
		local land = Instance.new("Frame")
		land.Name = id
		land.Position = UDim2.fromOffset((map.offset.x - sketch.size.x / 2) * s, (map.offset.z - sketch.size.z / 2) * s)
		land.Size = UDim2.fromOffset(w, h)
		land.BackgroundColor3 = MapSketch.background(map.biome)
		land.BorderSizePixel = 0
		land.ZIndex = 1
		land.Parent = world
		local painted, relief = drawLand(land, id, sketch, s, id == currentMap)
		local dim = Instance.new("Frame")
		dim.Name = "Shade"
		dim.Size = UDim2.fromScale(1, 1)
		dim.BackgroundColor3 = Theme.Shade
		dim.BackgroundTransparency = NEIGHBOUR_DIM
		dim.BorderSizePixel = 0
		dim.ZIndex = 5
		dim.Visible = id ~= currentMap
		dim.Parent = land
		dashedLine(land, 0, 0, w, false)
		dashedLine(land, 0, h - DASH_WIDTH, w, false)
		dashedLine(land, 0, 0, h, true)
		dashedLine(land, w - DASH_WIDTH, 0, h, true)
		lands[id] = { frame = land, dim = dim, painted = painted, relief = relief }
		watchPieces(land)
		return true
	end
	-- P7: the walked ways (Data/WorldWays, no kinds yet: all of them trade roads), a dark verge under a bright floor
	local function buildRoads()
		if not world then
			return
		end
		local layer = Instance.new("Frame")
		layer.Name = "Roads"
		layer.BackgroundTransparency = 1
		layer.Size = UDim2.fromOffset(0, 0)
		layer.ZIndex = 2
		layer.Parent = world
		roads = layer
		local s = worldScale
		for _, way in WorldWays do
			local width = math.clamp(way.half * s, ROAD_MIN, ROAD_MAX)
			for pass = 1, 2 do
				local thick = if pass == 1 then width + 2 else width
				for i = 2, #way.pts do
					local a = Vector2.new(way.pts[i - 1][1], way.pts[i - 1][2]) * s
					local b = Vector2.new(way.pts[i][1], way.pts[i][2]) * s
					local delta = b - a
					local piece = Instance.new("Frame")
					piece.Name = way.id
					piece.AnchorPoint = Vector2.new(0.5, 0.5)
					piece.Position = UDim2.fromOffset((a.X + b.X) / 2, (a.Y + b.Y) / 2)
					piece.Size = UDim2.fromOffset(delta.Magnitude + thick, thick)
					piece.Rotation = math.deg(math.atan2(delta.Y, delta.X))
					piece.BorderSizePixel = 0
					piece.BackgroundColor3 = if pass == 1 then Theme.Shade else Theme.tint(MAP.npc)
					piece.BackgroundTransparency = if pass == 1 then 0.45 else 0.1
					piece.ZIndex = pass
					piece.Parent = layer
				end
			end
		end
		watchPieces(layer)
	end
	-- Places the layer for the current map, swaps the shades, builds the lands in reach of the world point (px, pz;
	-- nil: round the current map's centre) that are missing: all of them when `all`, else one a call (the tick).
	local function syncWorld(at: Vector2?, all: boolean?)
		local sketch = current
		local map = Maps.get(currentMap)
		if not world or not sketch or not map or not worldOn(currentMap) then
			return
		end
		if worldScale ~= currentScale then
			for _, land in lands do
				land.frame:Destroy()
			end
			table.clear(lands)
			if roads then
				roads:Destroy()
				roads = nil
			end
			worldScale = currentScale
		end
		if not roads then
			buildRoads()
		end
		local origin = MapSketch.toPixel(sketch, currentScale, -map.offset.x, -map.offset.z)
		local place = UDim2.fromOffset(origin.X, origin.Y)
		if world.Position ~= place then
			world.Position = place
			culledAt = nil
		end
		world.Visible = true
		for id, land in lands do
			land.dim.Visible = id ~= currentMap
		end
		local point = at or Vector2.new(map.offset.x, map.offset.z)
		local reach = INNER / currentScale + MinimapWorld.PREBUILD
		for _, id in MinimapWorld.inRange(currentMap, point.X, point.Y, reach) do
			if not lands[id] and buildLand(id) and not all then
				break
			end
		end
		MapReliefState.request(currentMap)
	end
	-- the relief or the painted picture of a built land appeared, sharpened or went: that land again
	local function refreshLands()
		for id, land in lands do
			local frame = UiArt.paintedFrame(id)
			local painted = frame ~= nil and UiArtState.lookNow(UiArt.map(id)) ~= nil
			local relief = if painted then nil else MapReliefState.content(id)
			if painted ~= land.painted or relief ~= land.relief then
				land.frame:Destroy()
				lands[id] = nil
				buildLand(id)
			end
		end
	end
	local function redraw(force: boolean?)
		local id = Fusion.peek(mapId) or ""
		local s = Fusion.peek(scale)
		local playerLevel = Fusion.peek(level) or 1
		if not force and id == currentMap and s == currentScale and playerLevel == currentLevel and current then
			return
		end
		currentLevel = playerLevel
		for _, child in canvas:GetChildren() do
			if child ~= dynamic and child ~= world then
				child:Destroy()
			end
		end
		pieces[canvas] = nil
		currentMap, currentScale = id, s
		table.clear(uprightFixed)
		table.clear(fixedHints)
		table.clear(areaHints)
		paintedShown = false
		reliefShown = nil
		current = MapSketch.get(id)
		local sketch = current
		if not sketch then
			return
		end
		canvas.Size = UDim2.fromOffset(sketch.size.x * s, sketch.size.z * s)
		if worldOn(id) then
			-- S3: the lands live in the world layer (kept between maps); only it moves and its shades swap
			local character = Players.LocalPlayer.Character
			local body = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			syncWorld(if body then Vector2.new(body.Position.X, body.Position.Z) else nil, true)
		else
			if world then
				world.Visible = false
			end
			paintedShown, reliefShown = drawLand(canvas, id, sketch, s, true)
			watchPieces(canvas)
		end
		-- Monster areas tinted by level difference (S20; S22: band of the nearest end of the range, ~30% fill,
		-- level ranges at the closest zoom), under the icons.
		local data = Areas.byMap[id]
		local closest = s >= ZOOMS[#ZOOMS]
		local phone = Fusion.peek(phoneScale) ~= nil -- no level ranges on a phone (the caption names the area)
		local hide = Fusion.peek(hidden)
		local levelLabels: { { area: Areas.Area, a1: Vector2, a2: Vector2, color: Color3 } } = {}
		for _, area in (if data and not hide.area then data.areas else {}) :: { Areas.Area } do
			local r = area.rect
			local a1 = MapSketch.toPixel(sketch, s, r[1], r[2])
			local a2 = MapSketch.toPixel(sketch, s, r[3], r[4])
			local color = Theme.tint(LevelBand.COLORS[AreaAdvice.bandOf(area, playerLevel)])
			local f = Instance.new("Frame")
			f.Name = "Area"
			f.Position = UDim2.fromOffset(a1.X + 1, a1.Y + 1)
			f.Size = UDim2.fromOffset(a2.X - a1.X - 2, a2.Y - a1.Y - 2)
			f.BackgroundColor3 = color
			f.BackgroundTransparency = 0.7
			f.BorderSizePixel = 0
			f.ZIndex = 1
			f.Parent = canvas
			table.insert(areaHints, { a1 = a1, a2 = a2, key = area.nameKey, range = `{area.lv[1]}–{area.lv[2]}` })
			if closest and not phone then
				table.insert(levelLabels, { area = area, a1 = a1, a2 = a2, color = color })
			end
		end
		-- Fixed symbols: one candidate per thing, decluttered like the world map (Logic/MapMarkers.layout).
		local marks = Fusion.peek(NpcMarkState.Marks)
		local kinds = Fusion.peek(NpcMarkState.Kinds) -- R01 znaczniki: the badge by kind and state
		local candidates: { [string]: Candidate } = {}
		local points: { MapMarkers.Point } = {}
		local function add(c: Candidate)
			if hide[c.category] then
				return
			end
			candidates[c.key] = c
			table.insert(points, { key = c.key, x = c.p.X, y = c.p.Y, priority = c.priority })
		end
		for i, icon in sketch.icons do
			local category = SKETCH_CATEGORY[icon.t]
			if category and (category ~= "node" or s >= ZOOMS[2]) then
				local family = if icon.id then string.match(icon.id, "^(%a+)_") else nil
				local hint: string? = `worldmap.cat.{category}`
				if icon.t == "portal" and icon.id then
					local target = Maps.get(icon.id)
					hint = if target then target.nameKey else hint
				elseif icon.t == "cave" then
					-- the sketch's cave has no id: the nearest cave portal of the map names it
					local best, bestDistance = nil, math.huge
					for _, portal in Portals.onMap(id) do
						local d = (portal.x - icon.x) ^ 2 + (portal.z - icon.z) ^ 2
						if portal.kind == "cave" and d < bestDistance then
							best, bestDistance = portal, d
						end
					end
					local target = best and Maps.get(best.target)
					hint = if target then target.nameKey else hint
				elseif icon.t == "dungeon" and icon.id then
					local boss = Bosses.forRegion(icon.id)
					hint = if boss then boss.nameKey else hint
				elseif icon.t == "node" and icon.id then
					local node = GatherNodes.get(icon.id)
					hint = if node then node.nameKey else hint
				end
				local spent = category == "node"
					and icon.id ~= nil
					and spentHere[GatherSpot.key(id, icon.id, icon.x, icon.z)] == true
				add({
					hint = hint,
					key = `{icon.t}:{i}`,
					category = category,
					glyph = (category == "node" and family and ICONS[family] or ICONS[icon.t] or ICONS.node).glyph,
					art = UiArt.mapIcon(icon.t, family),
					color = if spent
						then Theme.tint(MAP.node)
						elseif category == "node" then Theme.tint(
							if family == "bush" then MAP.bush elseif family == "fishing" then MAP.fishing else MAP.vein
						)
						else nil,
					p = MapSketch.toPixel(sketch, s, icon.x, icon.z),
					priority = PRIORITY[category],
					faded = spent or nil,
				})
			end
		end
		-- S134i: the Elite II hideouts from the data (the living Elites nearby get their markers as before)
		for _, lair in (if data then data.lairs or {} else {}) :: { Areas.Lair } do
			add({
				hint = lair.nameKey,
				key = `lair:{lair.id}`,
				category = "lair",
				glyph = ICONS.lair.glyph,
				art = UiArt.mapIcon("lair"),
				p = MapSketch.toPixel(sketch, s, lair.x, lair.z),
				priority = PRIORITY.lair,
			})
		end
		-- map thread (audit R01 teleporty P7): the outposts with a wagon (open world prototype), the world map's ⊕; one
		-- whose road is not cleared yet faded
		-- S3: with the open world, the outposts of every open map (the neighbours' too, as the land shows them) and
		-- the passes between regions (Logic/MinimapWorld.passes, the `pass` symbol)
		local open = worldOn(id)
		for _, markerMap in (if open then WorldLayout.PROTO_OPEN else { id }) :: { string } do
			for _, marker in WagonList.markers(markerMap, State.Get({ "character", "quests" })) do
				local mx, mz = MinimapWorld.toLocal(markerMap, marker.x, marker.z, id)
				if mx and mz then
					add({
						hint = marker.nameKey,
						key = `outpost:{marker.id}`,
						category = "outpost",
						glyph = MapMarkers.byId.outpost.glyph,
						art = MapSymbol.art("outpost"),
						p = MapSketch.toPixel(sketch, s, mx, mz),
						priority = PRIORITY.outpost,
						faded = not marker.open or nil,
					})
				end
			end
		end
		local centre = Maps.get(id)
		for _, pass in (if open and centre then MinimapWorld.passes() else {}) :: { MinimapWorld.Pass } do
			if centre then
				add({
					hint = pass.nameKey,
					key = `pass:{pass.id}`,
					category = "pass",
					glyph = MapMarkers.byId.pass.glyph,
					art = MapSymbol.art("pass"),
					p = MapSketch.toPixel(sketch, s, pass.x - centre.offset.x, pass.z - centre.offset.z),
					priority = PRIORITY.pass,
				})
			end
		end
		-- audit "Jaskinie" P1 (2026-12-15): in a cave the ★★ of the Elite IIs' fixed rooms (from the data, never whether
		-- they live) and, at the closest zoom, the rooms' names where they cover no symbol
		local cave = Areas.caves.get(id)
		local roomLabels: { CaveRooms.Room } = {}
		for _, room in (if cave and not hide.room then CaveRooms.list(cave) else {}) :: { CaveRooms.Room } do
			if room.elite2 then
				add({
					key = `room:{room.index}`,
					category = "room",
					glyph = MapMarkers.byId.room.glyph,
					art = MapSymbol.art("room"),
					p = MapSketch.toPixel(sketch, s, room.x, room.z),
					priority = PRIORITY.room,
				})
			end
			if closest then
				table.insert(roomLabels, room)
			end
		end
		for _, npc in Npcs.list do
			-- S104: NPCs the character does not see yet are left out
			if npc.map == id and not npc.decoration and not NpcMarkState.isHidden(npc.id) then
				local mark = marks[npc.id]
				add({
					hint = npc.nameKey,
					key = `npc:{npc.id}`,
					category = MapMarkers.npcCategory(npc.services :: any, mark ~= nil),
					glyph = npc.icon,
					art = UiArt.serviceOfNpc(npc),
					p = MapSketch.toPixel(sketch, s, npc.position.x, npc.position.z),
					priority = PRIORITY.npc + (if mark then 12 else 0),
					mark = mark,
				})
			end
		end
		-- owner 2026-12-17: the city's major buildings (Logic/CityLandmarks; the name on hover), also seen from the
		-- land round the city with the open world on
		for _, landmark in CityLandmarks.list() do
			if landmark.major then
				local lx, lz = MinimapWorld.toLocal(CityLandmarks.MAP, landmark.x, landmark.z, id)
				if lx and lz then
					add({
						hint = landmark.nameKey,
						key = `building:{landmark.id}`,
						category = "building",
						glyph = MapMarkers.byId.building.glyph,
						art = landmark.art,
						p = MapSketch.toPixel(sketch, s, lx, lz),
						priority = PRIORITY.building,
					})
				end
			end
		end
		-- S149b: the world boss's barrow (fixed, faded: the live boss has its own marker)
		if id == WorldBoss.Data.map then
			local arena = WorldBoss.spot()
			add({
				hint = WorldBoss.def().nameKey,
				key = "worldboss",
				category = "worldboss",
				glyph = ICONS.worldBoss.glyph,
				art = UiArt.mapIcon("worldboss"),
				p = MapSketch.toPixel(sketch, s, arena.x, arena.z),
				priority = PRIORITY.worldboss,
				faded = true,
			})
		end
		local plateSide = fit(SYMBOL)
		local nodeSide = fit(NODE_SYMBOL)
		local artGrow = plateSide / SYMBOL
		local function symbol(c: Candidate, at: Vector2)
			local small = c.category == "node"
			local side = if small then nodeSide else plateSide
			local color = c.color or MapSymbol.color(c.category)
			local holderFrame = Instance.new("Frame")
			holderFrame.Name = c.key
			holderFrame.AnchorPoint = Vector2.new(0.5, 0.5)
			holderFrame.Position = UDim2.fromOffset(at.X, at.Y)
			holderFrame.Size = UDim2.fromOffset(side, side)
			holderFrame.BackgroundTransparency = 1
			holderFrame.ZIndex = 2
			holderFrame.Rotation = uprightAngle
			holderFrame.Parent = canvas
			table.insert(uprightFixed, holderFrame)
			table.insert(fixedHints, { p = at, key = c.hint })
			local def = MapMarkers.byId[c.category]
			local plate = MapSymbol.plate(holderFrame, if def then def.shape else "round", side, color, 2)
			if c.faded then
				plate.BackgroundTransparency = 0.4
			end
			local label = glyph(holderFrame, c.glyph, MAP.npc, Vector2.new(side / 2, side / 2), side - 4, 3)
			label.TextColor3 = color
			if c.faded then
				label.TextTransparency = 0.35
			end
			UiArtState.decorate(
				label,
				c.art,
				{ tint = color, size = math.floor((if small then NODE_ART else SYMBOL_ART) * artGrow + 0.5) }
			)
			local style = NpcMarkState.styleOf(if c.mark then kinds[string.sub(c.key, 5)] else nil)
			if style then
				-- the quest mark as a badge on the plate's upper right (S25)
				local badge = glyph(
					holderFrame,
					style.text,
					MAP.quest,
					Vector2.new(side - 1, 1),
					math.floor(13 * artGrow + 0.5),
					4
				)
				badge.TextColor3 = style.color
				badge.FontFace = Theme.Fonts.Display
				badge.TextStrokeTransparency = 0
			end
		end
		local layout = MapMarkers.layout(points, 1, { size = plateSide, spread = closest })
		local obstacles: { { x: number, y: number } } = {}
		for key, at in layout.placed do
			symbol(candidates[key], Vector2.new(at.x, at.y))
			table.insert(obstacles, at)
		end
		-- a crowd shows its most important symbol at its centre (no room on the disc for a count badge)
		for _, group in layout.clusters do
			symbol(candidates[group.members[1]], Vector2.new(group.x, group.y))
			table.insert(obstacles, { x = group.x, y = group.y })
		end
		for _, room in roomLabels do
			local text = Text.now(room.nameKey)
			local w = MapMarkers.textWidth(text, Theme.TextSize.Small) + 4
			local c = MapSketch.toPixel(sketch, s, room.x, room.z)
			local half = room.r * s * 0.7
			local rect = { x0 = c.X - half, y0 = c.Y - half, x1 = c.X + half, y1 = c.Y + half }
			local spot, cx, cy = MapMarkers.placeLabel(rect, w, Theme.TextSize.Small, 1, obstacles, SYMBOL)
			if spot and cx and cy then
				local name = glyph(canvas, text, MAP.label, Vector2.new(cx, cy), 14, 2)
				name.TextScaled = false
				name.TextSize = Theme.TextSize.Small
				name.Size = UDim2.fromOffset(w, Theme.TextSize.Small + 2)
				name.TextColor3 = Theme.tint(MAP.catRoom)
				name.TextStrokeTransparency = 0.1
				table.insert(obstacles, { x = cx, y = cy })
			end
		end
		-- level ranges (closest zoom) only where they cover no symbol
		for _, entry in levelLabels do
			local text = `{entry.area.lv[1]}–{entry.area.lv[2]}`
			local w = MapMarkers.textWidth(text, Theme.TextSize.Caption) + 4
			local rect = { x0 = entry.a1.X, y0 = entry.a1.Y, x1 = entry.a2.X, y1 = entry.a2.Y }
			local spot, cx, cy = MapMarkers.placeLabel(rect, w, Theme.TextSize.Caption, 1, obstacles, plateSide)
			if spot and cx and cy then
				local levels = glyph(canvas, text, MAP.label, Vector2.new(cx, cy), 16, 2)
				levels.TextScaled = false
				levels.TextSize = Theme.TextSize.Caption
				levels.Size = UDim2.fromOffset(w, Theme.TextSize.Caption + 2)
				levels.TextColor3 = entry.color
				levels.TextStrokeTransparency = 0.1
				levels.Rotation = uprightAngle
				table.insert(uprightFixed, levels)
			end
		end
	end
	redrawNow = function()
		redraw(true)
	end
	-- owner 2026-12-15 (P2): redraw when a node of this map is gathered or grows back
	local spentSignature = ""
	scope:Observer(State.Value({ "gatherSpent" })):onChange(function()
		readSpent()
		local keys = {}
		for spot in spentHere do
			table.insert(keys, spot)
		end
		table.sort(keys)
		local signature = table.concat(keys, ",")
		if signature ~= spentSignature then
			spentSignature = signature
			redraw(true)
		end
	end)
	scope:Observer(NpcMarkState.Kinds):onChange(redrawNow) -- quest marks change categories, priorities and badges
	scope:Observer(NpcMarkState.Hidden):onChange(redrawNow)
	scope:Observer(hidden):onChange(redrawNow)

	scope:Observer(mapId):onChange(redraw)
	-- S3 (P1): walking into another region of the open world (no loading screen to name it) names it on the disc
	local lastMap = Fusion.peek(mapId)
	scope:Observer(mapId):onChange(function()
		local now, before = Fusion.peek(mapId), lastMap
		lastMap = now
		if
			type(now) ~= "string"
			or type(before) ~= "string"
			or not worldOn(now)
			or not worldOn(before)
			or not WorldPos.onFoot()
		then
			return
		end
		local map = Maps.get(now)
		if not map then
			return
		end
		regionName.Text = Text.now(map.nameKey)
		regionName.Visible = true
		regionToken += 1
		local token = regionToken
		task.delay(REGION_NAME_TIME, function()
			if token == regionToken then
				regionName.Visible = false
			end
		end)
	end)
	scope:Observer(scale):onChange(redraw)
	scope:Observer(level):onChange(redraw)
	scope:Observer(phoneScale):onChange(redrawNow)
	-- S119: redraw only when this map's painted picture appears or goes (its file loaded, /icons glyph | art);
	-- other pictures loading (portraits, banners) leave the disc alone, the decorated icons refresh themselves.
	local function repaint()
		if worldOn(currentMap) then
			refreshLands()
			return
		end
		local shown = UiArt.paintedFrame(currentMap) ~= nil and UiArtState.lookNow(UiArt.map(currentMap)) ~= nil
		if shown ~= paintedShown then
			currentMap = ""
			redraw()
		end
	end
	scope:Observer(UiArtState.Loaded):onChange(repaint)
	scope:Observer(IconState.Mode):onChange(repaint)
	-- 2026-12-08: and when this map's relief appears, sharpens or goes
	scope:Observer(MapReliefState.Ready):onChange(function()
		if worldOn(currentMap) then
			refreshLands()
			return
		end
		local content = if paintedShown then nil else MapReliefState.content(currentMap)
		if content ~= reliefShown then
			currentMap = ""
			redraw()
		end
	end)

	local arrowRotation = scope:Value(0)
	local accumulator = 0
	table.insert(
		scope,
		RunService.RenderStepped:Connect(function(dt)
			if not current then
				redraw()
			end
			local sketch = current
			local map = Maps.get(currentMap)
			local character = Players.LocalPlayer.Character
			local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if not sketch or not map or not root then
				return
			end
			local relative = root.Position - Vector3.new(map.offset.x, map.offset.y, map.offset.z)
			local pixel = MapSketch.toPixel(sketch, currentScale, relative.X, relative.Z)
			canvas.Position = UDim2.new(0.5, -pixel.X, 0.5, -pixel.Y)
			local camera = Workspace.CurrentCamera
			if camera then
				local look = camera.CFrame.LookVector
				local heading = math.deg(math.atan2(look.X, -look.Z))
				-- The arrow shows where the character faces (S19), not the camera.
				local facing = root.CFrame.LookVector
				local characterHeading = math.deg(math.atan2(facing.X, -facing.Z))
				local turn = if Fusion.peek(rotating) == true then -heading else 0
				holder.Rotation = turn
				-- (whole degrees: a figure breathing on the spot must not redraw the disc every frame)
				arrowRotation:set(math.floor(characterHeading + turn + 0.5))
				-- the compass moves in whole degrees (no rim update for a camera that barely turns)
				local rounded = math.floor(turn + 0.5)
				if rounded ~= Fusion.peek(mapTurn) then
					mapTurn:set(rounded)
					-- HUD R02: the "N" rivet runs round the rim
					local angle = math.rad(rounded)
					northPosition:set(UDim2.new(0.5, math.sin(angle) * RIM_R, 0.5, -math.cos(angle) * RIM_R))
				end
				-- symbols, numbers and skulls stay upright
				if -turn ~= uprightAngle then
					uprightAngle = -turn
					for _, object in uprightPool do
						object.Rotation = uprightAngle
					end
					for _, object in uprightFixed do
						object.Rotation = uprightAngle
					end
				end
			end
			playerPixel = pixel
			cull(pixel)
			accumulator += dt
			if accumulator < 0.4 then
				return
			end
			accumulator = 0
			table.clear(liveHints)
			local offset = Vector3.new(map.offset.x, map.offset.y, map.offset.z)
			local function at(x: number, z: number): Vector2
				return MapSketch.toPixel(sketch, currentScale, x, z)
			end
			-- S3: with the open world, a point of another open map on this canvas (nil off it: the old ways stay)
			local open = worldOn(currentMap)
			local function atMap(pointMap: string, x: number, z: number): Vector2?
				local lx, lz = MinimapWorld.toLocal(pointMap, x, z, currentMap)
				return if lx and lz then at(lx, lz) else nil
			end
			-- the way out from here towards a place no canvas shows (a cave): by the ground under the character
			local function wayOut(toMap: string, x: number?, z: number?): MapRoute.Exit?
				local from = { map = currentMap, x = relative.X, z = relative.Z }
				return MapRoute.wayOut(from, toMap, x, z, MapSketch.isBuilt)
			end
			-- S3 (P2): the edge arrows shown this tick (open world: one budget, Logic/MinimapWorld.pickArrows)
			local edgeArrows: { { key: string, kind: string, distance: number, object: GuiObject } } = {}
			local function edgeArrow(key: string, kind: string, object: GuiObject, p: Vector2)
				if open then
					local distance = (p - pixel).Magnitude / currentScale
					table.insert(edgeArrows, { key = key, kind = kind, distance = distance, object = object })
				end
			end
			if open then
				syncWorld(Vector2.new(root.Position.X, root.Position.Z))
			end
			-- Quest target (S11)
			local target = Fusion.peek(QuestTrack.Target)
			local hide = Fusion.peek(hidden)
			local showQuest = not hide.objective
				and target ~= nil
				and target.map == currentMap
				and target.x ~= nil
				and target.z ~= nil
				and Fusion.peek(QuestTrack.Tracked) == true
			-- R01 znaczniki: off the disc (or on another map: towards the way out) the star sits on the disc's edge
			local questPoint: Vector2? = nil
			local questHere = false
			if
				not hide.objective
				and target ~= nil
				and target.x ~= nil
				and target.z ~= nil
				and Fusion.peek(QuestTrack.Tracked) == true
			then
				local across = if open and not showQuest then atMap(target.map, target.x, target.z) else nil
				if showQuest then
					questPoint, questHere = at(target.x, target.z), true
				elseif across then
					questPoint, questHere = across, true -- S3: the target itself, on the next region
				else
					local exit = wayOut(target.map, target.x, target.z)
					if exit then
						questPoint = at(exit.x, exit.z)
					end
				end
			end
			questStar.Visible = questPoint ~= nil
			if questPoint then
				local direction = questPoint - pixel
				local pinned = not questHere or direction.Magnitude > EDGE
				local p = if pinned and direction.Magnitude > 0.01 then pixel + direction.Unit * EDGE else questPoint
				questStar.Position = UDim2.fromOffset(p.X, p.Y)
				UiArtState.fade(questStar, if pinned then 0.25 else 0, STROKE)
				questStar.BackgroundTransparency = if pinned then 0.3 else 0.08
				table.insert(liveHints, { p = p, key = "worldmap.cat.objective" })
				-- S3 (P2): on the edge with its distance
				questDistance.Visible = open and pinned and questHere
				if questDistance.Visible then
					local meters = MinimapWorld.meters((questPoint - pixel).Magnitude / currentScale)
					questDistance.Text = Text.now("worldmap.edge.distance", { n = meters })
					-- on the side towards the disc's centre (never cut by the rim)
					local below = (questPoint - pixel).Y < 0
					questDistance.AnchorPoint = Vector2.new(0.5, if below then 0 else 1)
					questDistance.Position = if below then UDim2.new(0.5, 0, 1, 1) else UDim2.new(0.5, 0, 0, -1)
				end
				if pinned then
					edgeArrow("quest", "quest", questStar, questPoint)
				end
			else
				questDistance.Visible = false
			end
			-- R01 znaczniki: the led quest's hunting zone on this map
			local huntZone = Fusion.peek(QuestZoneState.Zone)
			if huntZone and huntZone.map == currentMap and not hide.objective then
				local r = huntZone.rect
				local a1 = at(math.min(r[1], r[3]), math.min(r[2], r[4]))
				local a2 = at(math.max(r[1], r[3]), math.max(r[2], r[4]))
				questZone.Position = UDim2.fromOffset(a1.X, a1.Y)
				questZone.Size = UDim2.fromOffset(math.max(4, a2.X - a1.X), math.max(4, a2.Y - a1.Y))
				local caption = QuestZoneState.caption(huntZone, Text.now)
				if questZoneCaption.Text ~= caption then
					questZoneCaption.Text = caption
				end
				questZoneCaption.Rotation = uprightAngle
				questZone.Visible = true
			else
				questZone.Visible = false
			end
			-- Guide target (S25): the target itself, or an arrow on the edge when it is out of view / elsewhere.
			local nav = Fusion.peek(NavTarget.Target)
			local navPoint: Vector2? = nil
			local navAcross = false -- S3: the target on another open map, drawn where it is
			if nav then
				local across = if open and nav.map ~= currentMap then atMap(nav.map, nav.x, nav.z) else nil
				if nav.map == currentMap then
					navPoint = at(nav.x, nav.z)
				elseif across then
					navPoint, navAcross = across, true
				else
					local exit = wayOut(nav.map, nav.x, nav.z)
					if exit then
						navPoint = at(exit.x, exit.z)
					end
				end
			end
			local inView = navPoint ~= nil and (navPoint - pixel).Magnitude <= EDGE
			navGlyph.Visible = navPoint ~= nil and nav ~= nil and (nav.map == currentMap or navAcross) and inView
			navArrow.Visible = navPoint ~= nil and not navGlyph.Visible
			if navPoint then
				if navGlyph.Visible then
					navGlyph.Position = UDim2.fromOffset(navPoint.X, navPoint.Y)
					if nav then
						table.insert(liveHints, { p = navPoint, key = nav.labelKey, text = nav.label })
					end
				else
					local direction = navPoint - pixel
					if direction.Magnitude > 0.01 then
						local unit = direction.Unit
						local edge = pixel + unit * math.min(EDGE, direction.Magnitude)
						navArrow.Position = UDim2.fromOffset(edge.X, edge.Y)
						navArrow.Rotation = math.deg(math.atan2(unit.X, -unit.Y))
						edgeArrow("guide", "guide", navArrow, navPoint)
					end
				end
			end
			-- Own marks (S25)
			local marks = State.Get({ "character", "mapMarks" })
			local usedMarks = 0
			if type(marks) == "table" and not hide.mark then
				for _, mark in marks do
					if mark.map == currentMap and usedMarks < MAX_MARKS then
						usedMarks += 1
						local label = markPool[usedMarks]
						local icon = MapMarks.get(mark.icon)
						label.Text = if icon then icon.glyph else "▲"
						label.TextColor3 = if icon then Theme.tint(icon.color) else Theme.Brass.Bright
						UiArtState.retarget(label, if icon then UiArt.mark(icon.id) else nil, label.TextColor3)
						ringOf(label, label.TextColor3)
						local p = at(mark.x, mark.z)
						label.Position = UDim2.fromOffset(p.X, p.Y)
						label.Visible = true
						table.insert(liveHints, { p = p, key = if icon then icon.nameKey else "worldmap.cat.mark" })
					end
				end
			end
			for i = usedMarks + 1, MAX_MARKS do
				markPool[i].Visible = false
			end
			-- Party members (blue dots)
			local party = State.Get({ "party" })
			local usedParty = 0
			if type(party) == "table" and not hide.party then
				for _, member in party.members do
					if
						member.id ~= Players.LocalPlayer.UserId
						and (member.map == currentMap or (open and WorldLayout.isOpen(member.map)))
						and usedParty < #partyPool
					then
						usedParty += 1
						-- party positions are world studs: the same sum puts a member on the next region (S3)
						local p = at(member.x - map.offset.x, member.z - map.offset.z)
						local direction = p - pixel
						-- S3 (P2): past the disc an arrow on its edge instead (open world only)
						local away = open and direction.Magnitude > EDGE
						partyPool[usedParty].Position = UDim2.fromOffset(p.X, p.Y)
						partyPool[usedParty].Visible = not away
						local arrow = partyArrows[usedParty]
						arrow.Visible = away
						if away then
							local unit = direction.Unit
							local edge = pixel + unit * EDGE
							arrow.Position = UDim2.fromOffset(edge.X, edge.Y)
							arrow.Rotation = math.deg(math.atan2(unit.X, -unit.Y))
							edgeArrow(`party{usedParty}`, "party", arrow, p)
						else
							table.insert(liveHints, {
								p = p,
								text = if type(member.name) == "string" then member.name else nil,
								key = "worldmap.cat.party",
							})
						end
					end
				end
			end
			for i = usedParty + 1, #partyPool do
				partyPool[i].Visible = false
				partyArrows[i].Visible = false
			end
			-- P3 / P7: wanted players and remembered foes on this map
			local pvpMarks = State.Get({ "pvpMarks" })
			local usedPvp = 0
			if type(pvpMarks) == "table" then
				for _, mark in pvpMarks do
					if mark.map == currentMap and usedPvp < PVP_MARKS then
						usedPvp += 1
						local wanted = mark.kind == "wanted"
						local color = Theme.tint(if wanted then PVP_WANTED else PVP_FOE)
						local label, arrow = pvpPool[usedPvp], pvpArrows[usedPvp]
						local p = at(mark.x - map.offset.x, mark.z - map.offset.z)
						local inside = (p - pixel).Magnitude <= EDGE
						label.Text = if wanted then "∅" else "❖"
						label.TextColor3 = color
						UiArtState.retarget(label, if wanted then PVP_WANTED_ART else PVP_FOE_ART, color)
						ringOf(label, color)
						label.Position = UDim2.fromOffset(p.X, p.Y)
						label.Visible = inside
						arrow.TextColor3 = color
						arrow.Visible = not inside
						if not inside then
							local unit = (p - pixel).Unit
							local edge = pixel + unit * EDGE
							arrow.Position = UDim2.fromOffset(edge.X, edge.Y)
							arrow.Rotation = math.deg(math.atan2(unit.X, -unit.Y))
						end
					end
				end
			end
			for i = usedPvp + 1, PVP_MARKS do
				pvpPool[i].Visible = false
				pvpArrows[i].Visible = false
			end
			-- S101: the world event
			local event = State.Get({ "worldEvent" })
			local eventDef = if not hide.event
					and type(event) == "table"
					and event.map == currentMap
				then WorldEvents.kindOf(event.kind)
				else nil
			local eventPoint = if eventDef and type(event) == "table" then at(event.x, event.z) else nil
			eventGlyph.Visible = eventPoint ~= nil and (eventPoint - pixel).Magnitude <= EDGE
			local zone = if eventPoint and type(event) == "table" then tonumber(event.zone) else nil
			eventZone.Visible = zone ~= nil
			if eventDef and eventPoint and zone and type(event) == "table" then
				local size = math.max(6, (at(event.x + zone, event.z) - eventPoint).Magnitude * 2)
				local tint = Theme.tint(eventDef.color)
				eventZone.Position = UDim2.fromOffset(eventPoint.X, eventPoint.Y)
				eventZone.Size = UDim2.fromOffset(size, size)
				eventZone.BackgroundColor3 = tint
				eventZoneStroke.Color = tint
				eventZoneStroke.Transparency = if event.phase == "warn" then 0.5 else 0.1
			end
			if eventDef and eventPoint and type(event) == "table" then
				eventGlyph.Position = UDim2.fromOffset(eventPoint.X, eventPoint.Y)
				eventGlyph.Text = eventDef.glyph
				eventGlyph.TextColor3 = Theme.tint(eventDef.color)
				ringOf(eventGlyph, eventGlyph.TextColor3)
				UiArtState.retarget(eventGlyph, eventDef.art, eventGlyph.TextColor3)
				UiArtState.fade(eventGlyph, if event.phase == "warn" then 0.4 else 0, STROKE)
				if eventGlyph.Visible then
					table.insert(liveHints, { p = eventPoint, key = eventDef.nameKey })
				end
			end
			local shoal = State.Get({ "shoal" })
			local shoalPoint = if not hide.event
					and type(shoal) == "table"
					and shoal.map == currentMap
				then at(shoal.x, shoal.z)
				else nil
			shoalGlyph.Visible = shoalPoint ~= nil and (shoalPoint - pixel).Magnitude <= EDGE
			if shoalPoint then
				shoalGlyph.Position = UDim2.fromOffset(shoalPoint.X, shoalPoint.Y)
			end
			-- S149b: the world boss while it wakes, fights or has just fallen
			local boss = WorldBoss.markerOf(State.Get({ "worldBoss" }), Clock.now())
			local bossPoint = if not WorldBoss.markerLive(boss)
				then nil
				elseif boss.map == currentMap then at(boss.x, boss.z)
				elseif open then atMap(boss.map, boss.x, boss.z)
				else nil
			local bossIn = bossPoint ~= nil and (bossPoint - pixel).Magnitude <= EDGE
			bossGlyph.Visible = bossIn
			bossArrow.Visible = bossPoint ~= nil and not bossIn
			if bossPoint then
				local fade = if boss.state == "active" then 0 elseif boss.state == "warn" then 0.35 else 0.55
				if bossIn then
					bossGlyph.Position = UDim2.fromOffset(bossPoint.X, bossPoint.Y)
					UiArtState.fade(bossGlyph, fade, STROKE)
					table.insert(liveHints, { p = bossPoint, key = WorldBoss.def().nameKey })
				else
					local direction = bossPoint - pixel
					if direction.Magnitude > 0.01 then
						local unit = direction.Unit
						local edge = pixel + unit * EDGE
						bossArrow.Position = UDim2.fromOffset(edge.X, edge.Y)
						bossArrow.Rotation = math.deg(math.atan2(unit.X, -unit.Y))
						bossArrow.TextTransparency = fade
						edgeArrow("boss", "boss", bossArrow, bossPoint)
					end
				end
			end
			-- S159w: the wandering merchant
			local visit = WanderingMerchant.current(Clock.now())
			local merchantPoint = if not visit or hide.shop
				then nil
				elseif visit.spot.map == currentMap then at(visit.spot.x, visit.spot.z)
				elseif open then atMap(visit.spot.map, visit.spot.x, visit.spot.z)
				else nil
			local merchantIn = merchantPoint ~= nil and (merchantPoint - pixel).Magnitude <= EDGE
			merchantGlyph.Visible = merchantIn
			merchantArrow.Visible = merchantPoint ~= nil and not merchantIn
			if merchantPoint then
				if merchantIn then
					merchantGlyph.Position = UDim2.fromOffset(merchantPoint.X, merchantPoint.Y)
					table.insert(liveHints, { p = merchantPoint, key = "npc.wanderer.name" })
				else
					local direction = merchantPoint - pixel
					if direction.Magnitude > 0.01 then
						local unit = direction.Unit
						local edge = pixel + unit * EDGE
						merchantArrow.Position = UDim2.fromOffset(edge.X, edge.Y)
						merchantArrow.Rotation = math.deg(math.atan2(unit.X, -unit.Y))
						edgeArrow("merchant", "merchant", merchantArrow, merchantPoint)
					end
				end
			end
			-- S3 (P2): the nearest outpost with a cleared road, past the disc (its symbol shows it inside)
			local outpostPoint: Vector2? = nil
			if open and not hide.outpost then
				local quests = State.Get({ "character", "quests" })
				local best = math.huge
				for _, markerMap in WorldLayout.PROTO_OPEN do
					for _, marker in WagonList.markers(markerMap, quests) do
						local p = if marker.open then atMap(markerMap, marker.x, marker.z) else nil
						if p and (p - pixel).Magnitude < best then
							outpostPoint, best = p, (p - pixel).Magnitude
						end
					end
				end
			end
			outpostArrow.Visible = outpostPoint ~= nil and (outpostPoint - pixel).Magnitude > EDGE
			if outpostPoint and outpostArrow.Visible then
				local unit = (outpostPoint - pixel).Unit
				local edge = pixel + unit * EDGE
				outpostArrow.Position = UDim2.fromOffset(edge.X, edge.Y)
				outpostArrow.Rotation = math.deg(math.atan2(unit.X, -unit.Y))
				outpostArrow.TextColor3 = MapSymbol.color("outpost")
				edgeArrow("outpost", "outpost", outpostArrow, outpostPoint)
			end
			-- S3 (P2): at most MinimapWorld.MAX_ARROWS arrows, the more important first (open world only)
			if open and #edgeArrows > MinimapWorld.MAX_ARROWS then
				local keep = MinimapWorld.pickArrows(edgeArrows :: any)
				for _, entry in edgeArrows do
					if not keep[entry.key] then
						entry.object.Visible = false
					end
				end
			end
			-- S3 (P1): the neighbours' names on the disc's edge, towards their land (turned with the map, upright)
			local labels = if open
				then MinimapWorld.labels(currentMap, root.Position.X, root.Position.Z, INNER / currentScale)
				else {}
			for i, label in neighbourLabels do
				local entry = labels[i]
				local neighbour = if entry then Maps.get(entry.id) else nil
				label.Visible = neighbour ~= nil and not Fusion.peek(labelsCovered)
				if entry and neighbour then
					local unit = turned(Vector2.new(entry.dx, entry.dz).Unit, holder.Rotation)
					local arrow = MinimapWorld.arrowGlyph(unit.X, unit.Y)
					local name = Text.now(neighbour.nameKey)
					local at_ = Vector2.new(SIZE / 2, SIZE / 2) + unit * (INNER - LABEL_INSET)
					label.Position = UDim2.fromOffset(at_.X, at_.Y)
					if unit.X > 0.4 then
						label.AnchorPoint = Vector2.new(1, 0.5)
						label.Text = `{name} {arrow}`
					elseif unit.X < -0.4 then
						label.AnchorPoint = Vector2.new(0, 0.5)
						label.Text = `{arrow} {name}`
					else
						label.AnchorPoint = Vector2.new(0.5, if unit.Y < 0 then 0 else 1)
						label.Text = `{name} {arrow}`
					end
				end
			end
			-- alchemia: kociol (2026-12-15): the Tracker's Extract (live gathering nodes, nearest first)
			local usedTrack = 0
			local tracking =
				Experiment.isActive(Experiment.sanitize(Fusion.peek(cauldronState)), "tracker", Clock.now())
			if tracking then
				local found: { { distance: number, at: Vector2, herb: boolean } } = {}
				for _, node in CollectionService:GetTagged("GatherNode") do
					local kind = node:GetAttribute("Kind")
					local def = if type(kind) == "string" then GatherNodes.get(kind) else nil
					if
						node:IsA("Model")
						and def
						and (def.category == "herb" or def.category == "ore")
						and node:GetAttribute("Available") == true
					then
						local pivot = node:GetPivot().Position
						local distance = (pivot - root.Position).Magnitude
						if distance <= Experiments.TRACK_RANGE then
							local local_ = pivot - offset
							table.insert(
								found,
								{ distance = distance, at = at(local_.X, local_.Z), herb = def.category == "herb" }
							)
						end
					end
				end
				table.sort(found, function(a, b): boolean
					return a.distance < b.distance
				end)
				for _, entry in found do
					if usedTrack >= #trackPool then
						break
					end
					usedTrack += 1
					local mark = trackPool[usedTrack]
					local direction = entry.at - pixel
					local inside = direction.Magnitude <= EDGE
					local p = if inside or direction.Magnitude < 0.01 then entry.at else pixel + direction.Unit * EDGE
					mark.Position = UDim2.fromOffset(p.X, p.Y)
					mark.Text = if inside then (if entry.herb then ICONS.bush.glyph else ICONS.vein.glyph) else "▲"
					mark.Rotation = if inside then 0 else math.deg(math.atan2(direction.Unit.X, -direction.Unit.Y))
					mark.TextColor3 = Theme.tint(if entry.herb then MAP.bush else MAP.vein)
					UiArtState.retarget(
						mark,
						if inside then UiArt.mapIcon(if entry.herb then "herb" else "vein") else nil,
						mark.TextColor3
					)
					mark.Visible = true
				end
			end
			for i = usedTrack + 1, #trackPool do
				trackPool[i].Visible = false
			end
			-- Monsters nearby. Audit P5 (2026-12-15): as far as the disc shows at this zoom (up to MONSTER_RANGE_MAX), P3:
			-- normal ones in the colour of their threat; elites audit 2026-12-15: Elites as their gold ★ / purple ★★ (one
			-- mark everywhere), the edge arrows in the same colour; past the star pool an Elite is a big dot with a skull.
			-- S78: Elites up to that range + the Scout's Eye bonus; beyond the disc they get edge markers.
			local eliteBonus = ScoutRange.bonus(
				Fusion.peek(ownBonus),
				if type(party) == "table" then party.members else nil,
				Players.LocalPlayer.UserId,
				currentMap,
				root.Position.X,
				root.Position.Z,
				PathData.HOOK_RULES.scoutEye.shareRange
			)
			local range = math.min(MONSTER_RANGE_MAX, INNER / currentScale)
			local playerLevel = Fusion.peek(level) or 1
			local usedDots = 0
			local usedStars = 0
			local pins: { { distance: number, unit: Vector2, size: number, color: Color3 } } = {}
			local seen: { { model: Model, p: Vector2, distance: number, variant: any } } = {}
			local monsters = Workspace:FindFirstChild("Monsters")
			if monsters then
				for _, model in monsters:GetChildren() do
					if model:IsA("Model") and model:GetAttribute("Dead") ~= true then
						local pivot = model:GetPivot().Position
						local variant = model:GetAttribute("Variant")
						local elite = variant == "elite" or variant == "elite2"
						local distance = (pivot - root.Position).Magnitude
						if distance <= range + (if elite then eliteBonus else 0) then
							local local_ = pivot - offset
							local p = at(local_.X, local_.Z)
							local direction = p - pixel
							if elite and eliteBonus > 0 and direction.Magnitude > EDGE then
								table.insert(pins, {
									distance = distance,
									unit = direction.Unit,
									size = if variant == "elite2" then 17 else 14,
									color = if variant == "elite2" then Theme.Plate.Elite2 else Theme.Plate.Elite,
								})
							elseif elite and usedStars < ELITE_STARS then
								usedStars += 1
								local star = starPool[usedStars]
								local size = if variant == "elite2" then 24 else 18
								star.Text = Nameplate.badge(variant :: string) or "★"
								star.TextColor3 = if variant == "elite2" then Theme.Plate.Elite2 else Theme.Plate.Elite
								star.Position = UDim2.fromOffset(p.X, p.Y)
								star.Size = UDim2.fromOffset(if variant == "elite2" then size * 1.6 else size, size)
								star.Visible = true
							else
								table.insert(seen, { model = model, p = p, distance = distance, variant = variant })
							end
						end
					end
				end
			end
			-- Hunter A P5 (Sighting, TrophyService): Elites, Elite II and bosses a hunter of the party spots, beyond what
			-- the disc shows, as edge markers in their plate colour (bosses orange)
			local spotted = State.Get({ "huntSpotted" })
			if type(spotted) == "table" and spotted.map == currentMap and type(spotted.list) == "table" then
				for _, spot in spotted.list do
					if type(spot) ~= "table" or type(spot.x) ~= "number" or type(spot.z) ~= "number" then
						continue
					end
					local dx, dz = spot.x - root.Position.X, spot.z - root.Position.Z
					local distance = math.sqrt(dx * dx + dz * dz)
					local spotBoss = spot.kind == "boss"
					if distance <= range + (if spotBoss then 0 else eliteBonus) then
						continue -- the monster's own mark (when it is streamed in)
					end
					local direction = at(spot.x - offset.X, spot.z - offset.Z) - pixel
					if direction.Magnitude > 0 then
						table.insert(pins, {
							distance = distance,
							unit = direction.Unit,
							size = if spotBoss then 19 elseif spot.kind == "elite2" then 17 else 14,
							color = if spotBoss
								then Theme.Plate.Boss
								elseif spot.kind == "elite2" then Theme.Plate.Elite2
								else Theme.Plate.Elite,
						})
					end
				end
			end
			-- more than the pool: Elites first, then the nearest
			if #seen > MONSTER_DOTS then
				table.sort(seen, function(a, b): boolean
					local ea, eb =
						a.variant == "elite" or a.variant == "elite2", b.variant == "elite" or b.variant == "elite2"
					if ea ~= eb then
						return ea
					end
					return a.distance < b.distance
				end)
			end
			for i = 1, math.min(#seen, MONSTER_DOTS) do
				local entry = seen[i]
				local variant = entry.variant
				local elite = variant == "elite" or variant == "elite2"
				usedDots += 1
				local size = math.floor(
					(if variant == "elite2" then 20 elseif variant == "elite" then 16 else 9) * dotBoost + 0.5
				)
				local dot = dotPool[usedDots]
				dot.Position = UDim2.fromOffset(entry.p.X, entry.p.Y)
				dot.Size = UDim2.fromOffset(size, size)
				dot.BackgroundColor3 = threatColor(entry.model, playerLevel)
				local rim = dot:FindFirstChild("Rim") :: UIStroke?
				if rim then
					rim.Color = if elite then ELITE_RIM else DOT_OUTLINE
					rim.Thickness = if variant == "elite2" then 3 elseif elite then 2.5 else 1.5
				end
				local skull = dot:FindFirstChild("Skull") :: TextLabel?
				if skull then
					skull.Visible = elite
				end
				dot.Visible = true
			end
			for i = usedDots + 1, MONSTER_DOTS do
				dotPool[i].Visible = false
			end
			for i = usedStars + 1, ELITE_STARS do
				starPool[i].Visible = false
			end
			table.sort(pins, function(a, b): boolean
				return a.distance < b.distance
			end)
			for i, pin in elitePins do
				local entry = pins[i]
				pin.Visible = entry ~= nil
				if entry then
					local edge = pixel + entry.unit * EDGE
					pin.Position = UDim2.fromOffset(edge.X, edge.Y)
					pin.Size = UDim2.fromOffset(entry.size, entry.size)
					pin.TextColor3 = entry.color
					pin.Rotation = math.deg(math.atan2(entry.unit.X, -entry.unit.Y))
				end
			end
		end)
	)

	-- HUD R02: a point on the rim's middle line, `deg` clockwise from north, in the medallion's frame
	local function onRim(deg: number): UDim2
		local a = math.rad(deg)
		return UDim2.new(0.5, math.sin(a) * RIM_R, 0.5, -math.cos(a) * RIM_R)
	end

	-- UI plan phase 4: + and − show while the pointer is over the minimap (always on a touch screen)
	local hovered = scope:Value(false)
	local zoomShown = scope:Computed(function(use): boolean
		-- W29: no zoom on a phone in landscape (the map window zooms)
		if use(PhoneLayout.Compact) then
			return false
		end
		return use(Device.Touch) == true or use(hovered)
	end)

	-- HUD R02 (P3): a zoom rivet on the rim: a small iron nit with + / −, its button the touch size round it.
	local function zoomButton(text: string, delta: number, deg: number, tipKey: string): Instance
		local button = scope:New("TextButton")({
			Name = if delta > 0 then "ZoomIn" else "ZoomOut",
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = onRim(deg),
			Size = UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch),
			BackgroundTransparency = 1,
			Text = "",
			ZIndex = 12,
			Visible = zoomShown,
			[OnEvent("Activated")] = function()
				setZoom(Fusion.peek(zoomIndex) + delta)
			end,
			[Children] = scope:New("TextLabel")({
				Name = "Nit",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromOffset(NIT, NIT),
				BackgroundColor3 = Theme.Iron.Raised,
				Text = text,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.Heading,
				ZIndex = 12,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 1.5,
						Color = Theme.Brass.Frame,
					}),
				},
			}),
		})
		Tooltip.attach(scope, button :: GuiObject, Text.T(scope, tipKey))
		return button
	end

	local mapName = scope:Computed(function(use): string
		local z = use(zone)
		local map = Maps.get(use(mapId) or "")
		if type(z) == "table" and z.nameKey then
			return Text.get(use, AreaState.zoneNameKey(z, if map then map.nameKey else nil))
		end
		return if map then Text.get(use, map.nameKey) else ""
	end)
	local areaName = scope:Computed(function(use): string?
		local area = use(AreaState.Current)
		if not area then
			return nil
		end
		-- owner 2026-11-10 (UI plan package A, a HUD line at most 32 characters): the level band as one "{range}"
		local range = `{area.lv[1]}–{area.lv[2]}`
		return Text.get(use, "area.label", { name = Text.get(use, area.nameKey), range = range })
	end)
	-- HUD R02 (P5): the plate's chip: the area's levels ("12–18"), empty outside an area
	local levels = scope:Computed(function(use): string
		local area = use(AreaState.Current)
		return if area then `{area.lv[1]}–{area.lv[2]}` else ""
	end)
	local bandColor = scope:Computed(function(use): Color3
		local area = use(AreaState.Current)
		if not area then
			return Theme.Iron.Text
		end
		return Theme.readable(LevelBand.COLORS[AreaAdvice.bandOf(area, use(level) or 1)], "iron")
	end)
	-- the plate's sign: the profile of the hunting ground, or the Elite II of the cave's room
	local plateSign = scope:Computed(function(use): { key: string, glyph: string, color: Color3 }?
		local area = use(AreaState.Current)
		if area then
			local profile = AreaProfiles.get((area :: any).profile)
			return if profile
				then {
					key = UiArt.profile(profile.id),
					glyph = profile.icon,
					color = AreaProfileText.color(profile, "iron"),
				}
				else nil
		end
		local room = use(AreaState.CaveRoom)
		return if room and room.elite2
			then {
				key = MapSymbol.art("room") :: string,
				glyph = MapSymbol.glyph("room"),
				color = MapSymbol.color("room"),
			}
			else nil
	end)
	local function signRoom(use: Fusion.Use): number
		return if use(plateSign) then PLATE_SIGN + 2 else 0
	end
	local chipFont, chipSize = Theme.Fonts.BodyBold, Theme.TextSize.Tiny
	local chipW = scope:Computed(function(use): number
		local text = use(levels)
		return if text == "" then 0 else TextMeasure.width(use, text, chipFont, chipSize) + 2 * CHIP_PAD
	end)
	local plate = scope:New("Frame")({
		Name = "AreaPlate",
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.fromOffset(FRAME_W, ROW_Y),
		Size = UDim2.fromOffset(PLATE_W, PLATE_H),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = Theme.HudAlpha,
		Visible = scope:Computed(function(use): boolean
			return not use(labelsCovered) and not use(PhoneLayout.Compact)
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Brass.Line,
			}),
			-- the name: a fixed size, cut with "…" (the tooltip holds it whole), its profile's picture before it
			ArtIcon(scope, {
				Name = "Sign",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.new(0, CHIP_PAD, 0.5, 0),
				Size = UDim2.fromOffset(PLATE_SIGN, PLATE_SIGN),
				Visible = scope:Computed(function(use): boolean
					return use(plateSign) ~= nil
				end),
				Key = scope:Computed(function(use): string?
					local sign = use(plateSign)
					return if sign then sign.key else nil
				end),
				Glyph = scope:Computed(function(use): string
					local sign = use(plateSign)
					return if sign then sign.glyph else ""
				end),
				GlyphColor = scope:Computed(function(use): Color3
					local sign = use(plateSign)
					return if sign then sign.color else Theme.Iron.Heading
				end),
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Caption },
			}),
			scope:New("TextLabel")({
				Name = "MapName",
				BackgroundTransparency = 1,
				Position = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(CHIP_PAD + 2 + signRoom(use), 0)
				end),
				Size = scope:Computed(function(use): UDim2
					local chip = use(chipW)
					return UDim2.new(
						1,
						-(CHIP_PAD + 2) - signRoom(use) - (if chip > 0 then chip + 2 * 4 else CHIP_PAD),
						1,
						0
					)
				end),
				Text = scope:Computed(function(use): string
					local area = use(AreaState.Current)
					if area then
						return Text.get(use, area.nameKey)
					end
					-- audit 2026-12-15: in a cave the room the player stands in (an Elite II's room with its sign), else the cave
					local room = use(AreaState.CaveRoom)
					if room then
						return Text.get(use, room.nameKey)
					end
					return use(mapName)
				end),
				FontFace = Theme.Fonts.Display,
				TextSize = Theme.TextSize.Caption,
				TextColor3 = Theme.Iron.Heading,
				TextXAlignment = Enum.TextXAlignment.Left,
				TextTruncate = Enum.TextTruncate.AtEnd,
			}),
			-- the levels on a chip ringed in the band's colour
			scope:New("TextLabel")({
				Name = "Levels",
				AnchorPoint = Vector2.new(1, 0.5),
				Position = UDim2.new(1, -4, 0.5, 0),
				Size = scope:Computed(function(use): UDim2
					return UDim2.fromOffset(use(chipW), PLATE_H - 8)
				end),
				BackgroundColor3 = Theme.Iron.Sunken,
				Visible = scope:Computed(function(use): boolean
					return use(levels) ~= ""
				end),
				Text = levels,
				FontFace = chipFont,
				TextSize = chipSize,
				TextColor3 = bandColor,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 1,
						Color = bandColor,
						Transparency = 0.3,
					}),
				},
			}),
		},
	}) :: Frame
	Tooltip.attach(
		scope,
		plate,
		scope:Computed(function(use): string
			local room = use(AreaState.CaveRoom)
			local area = use(areaName) or (if room then Text.get(use, room.nameKey) else nil)
			local map = use(mapName)
			return if area and map ~= "" then `{map} · {area}` else area or map
		end)
	)

	-- HUD R02 (P3): the zone as a small shield on the rim (green / amber / red), its name in the tooltip
	local pvpKind = scope:Computed(function(use): string?
		local z = use(zone)
		return if type(z) == "table" and ZONE_COLORS[z.pvp] then z.pvp else nil
	end)
	local shield = scope:New("Frame")({
		Name = "ZoneShield",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = onRim(SHIELD_ANGLE),
		Size = UDim2.fromOffset(RIVET - 4, RIVET),
		BackgroundColor3 = scope:Computed(function(use): Color3
			local kind = use(pvpKind)
			return if kind then ZONE_COLORS[kind] else Theme.Iron.Heading
		end),
		Visible = scope:Computed(function(use): boolean
			return use(pvpKind) ~= nil
		end),
		ZIndex = 11,
		[Children] = {
			-- a shield: round shoulders, a pointed foot (the lower corners rounded more)
			scope:New("UICorner")({ CornerRadius = UDim.new(0.35, 0) }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = 1.5,
				Color = Theme.Shade,
			}),
			scope:New("UIGradient")({
				Rotation = 90,
				Transparency = NumberSequence.new(0, 0.25),
			}),
		},
	}) :: Frame
	Tooltip.attach(
		scope,
		shield,
		scope:Computed(function(use): string
			local kind = use(pvpKind)
			return if kind then Text.get(use, `zone.{kind}`) else ""
		end)
	)

	-- HUD R02 (P3): the scale of ticks on the rim (every third longer)
	local ticks: { Instance } = {}
	for i = 0, TICKS - 1 do
		local deg = i * 360 / TICKS
		local long = i % 3 == 0
		table.insert(
			ticks,
			scope:New("Frame")({
				Name = "Tick",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = onRim(deg),
				Size = UDim2.fromOffset(2, if long then RIM - 1 else RIM - 3),
				Rotation = deg,
				BorderSizePixel = 0,
				BackgroundColor3 = Theme.Brass.Line,
				BackgroundTransparency = if long then 0.1 else 0.45,
			})
		)
	end

	-- HUD R02: the phone's counter-scale of the clock (the minimap is drawn at 0.5-0.6 there)
	local clockScale = scope:Computed(function(use): number
		if not use(PhoneLayout.Compact) then
			return 1
		end
		local place = use(PhoneLayout.Places).minimap
		local s = if place then place.scale or 1 else 1
		return if s > 0 then 1 / s else 1
	end)
	local clock = GameClock.new(scope, {
		Hidden = labelsCovered,
		AnchorPoint = scope:Computed(function(use): Vector2
			return if use(PhoneLayout.Compact) then Vector2.new(0, 1) else Vector2.new(1, 0.5)
		end),
		Position = scope:Computed(function(use): UDim2
			if use(PhoneLayout.Compact) then
				return UDim2.fromOffset(0, FRAME_H)
			end
			return UDim2.fromOffset(FRAME_W - PLATE_W - 6, ROW_Y + PLATE_H / 2)
		end),
	})
	scope:New("UIScale")({ Scale = clockScale, Parent = clock })

	-- Audit P8: the name bubble over the symbol under the pointer (the click still opens the world map)
	local hint = scope:New("TextLabel")({
		Name = "Hint",
		Visible = false,
		AnchorPoint = Vector2.new(0.5, 1),
		AutomaticSize = Enum.AutomaticSize.X,
		Size = UDim2.fromOffset(0, Theme.TextSize.Caption + 8),
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = 0.05,
		Text = "",
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Caption,
		TextColor3 = Theme.Iron.Text,
		ZIndex = 20,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Stroke.Thin,
				Color = Theme.Brass.Line,
			}),
			scope:New("UIPadding")({
				PaddingLeft = UDim.new(0, 6),
				PaddingRight = UDim.new(0, 6),
			}),
		},
	}) :: TextLabel
	local disc: Frame -- set below
	local function hideHint()
		hint.Visible = false
	end
	local function hintAt(screen: Vector2)
		local size = disc.AbsoluteSize
		if size.X <= 0 or not current or Fusion.peek(labelsCovered) then
			hideHint()
			return
		end
		-- the pointer in the disc's pixels, then on the canvas (undo the map's turn)
		local d = (screen - disc.AbsolutePosition - size / 2) * (SIZE / size.X)
		if d.Magnitude > INNER then
			hideHint()
			return
		end
		local q = playerPixel + turned(d, -holder.Rotation)
		local best: Hint? = nil
		local bestDistance = HINT_RADIUS * fit(SYMBOL) / SYMBOL
		for _, list in { liveHints, fixedHints } do
			for _, entry in list do
				local distance = (entry.p - q).Magnitude
				if distance < bestDistance and (entry.text or entry.key) then
					best, bestDistance = entry, distance
				end
			end
		end
		local text: string? = nil
		local at = q
		if best then
			text = best.text or (if best.key then Text.now(best.key) else nil)
			at = best.p
		else
			-- over no symbol: the hunting ground under the pointer
			for _, area in areaHints do
				if q.X >= area.a1.X and q.X <= area.a2.X and q.Y >= area.a1.Y and q.Y <= area.a2.Y then
					text = Text.now("area.label", { name = Text.now(area.key), range = area.range })
					break
				end
			end
		end
		if not text or text == "" then
			hideHint()
			return
		end
		local offset = turned(at - playerPixel, holder.Rotation)
		local y = SIZE / 2 + offset.Y
		local below = y < 34 -- no room above near the disc's top
		hint.AnchorPoint = Vector2.new(0.5, if below then 0 else 1)
		hint.Position = UDim2.fromOffset(CX + offset.X, CY - SIZE / 2 + y + (if below then 14 else -14))
		hint.Text = text
		hint.Visible = true
	end

	-- merge 2026-12-16: the audit's disc (wheel zoom, symbol hints) in HUD R02's medallion (under the rim's centre)
	disc = scope:New("CanvasGroup")({
		Name = "Disc",
		AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromOffset(CX, CY),
		Size = UDim2.fromOffset(SIZE, SIZE),
		ZIndex = 2,
		BackgroundColor3 = scope:Computed(function(use): Color3
			local map = Maps.get(use(mapId) or "")
			return MapSketch.background(if map then map.biome else "grass")
		end),
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
			holder,
			neighbourLabels :: any, -- S3 (P1)
			regionName,
			-- S25: click / tap = the world map, centred on the player. Audit P5 / P8: the wheel over it zooms, the
			-- pointer over it names the symbol beneath (worked out from the drawing, so the button may stay on top).
			scope:New("TextButton")({
				Name = "OpenMap",
				Size = UDim2.fromScale(1, 1),
				BackgroundTransparency = 1,
				Text = "",
				ZIndex = 9,
				[OnEvent("Activated")] = function()
					hideHint()
					NavTarget.MapFocus:set({ zoom = 2 })
					props.ShowWindow("map")
				end,
				[OnEvent("InputChanged")] = function(input: InputObject)
					if input.UserInputType == Enum.UserInputType.MouseWheel then
						setZoom(Fusion.peek(zoomIndex) + (if input.Position.Z > 0 then 1 else -1))
					elseif input.UserInputType == Enum.UserInputType.MouseMovement then
						hintAt(Vector2.new(input.Position.X, input.Position.Y))
					end
				end,
				[OnEvent("MouseLeave")] = hideHint,
			}),
			scope:New("TextLabel")({
				Name = "Player",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromScale(0.5, 0.5),
				Size = UDim2.fromOffset(22, 22),
				BackgroundTransparency = 1,
				Text = scope:Computed(function(use): string
					local drawn = UiArtState.ready(use, PLAYER_ART) or UiArtState.waiting(use, PLAYER_ART)
					return if drawn then "" else "▲"
				end),
				TextScaled = true,
				TextColor3 = Theme.Iron.Link,
				TextStrokeTransparency = 0,
				Rotation = arrowRotation,
				ZIndex = 10,
				-- S119: the player silhouette (turns with the label) once loaded.
				[Children] = ArtIcon.Image(scope, { Key = PLAYER_ART, Tint = Theme.Iron.Link, ZIndex = 10 }),
			}),
		},
	}) :: Frame

	local root = scope:New("Frame")({
		Name = "Minimap",
		Position = props.Position,
		AnchorPoint = props.AnchorPoint,
		[OnEvent("MouseEnter")] = function()
			hovered:set(true)
		end,
		[OnEvent("MouseLeave")] = function()
			hovered:set(false)
			hideHint()
		end,
		Size = UDim2.fromOffset(FRAME_W, FRAME_H),
		BackgroundTransparency = 1,
		[Children] = {
			PhoneLayout.UIScale(scope, "minimap"), -- W29
			-- HUD R02 (P3): the forged iron rim under the disc (one ring: no zone-coloured second one), its dark outer edge
			scope:New("Frame")({
				Name = "Rim",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromOffset(CX, CY),
				Size = UDim2.fromOffset(OUTER, OUTER),
				BackgroundColor3 = Theme.Iron.Hover,
				ZIndex = 1,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
					scope:New("UIGradient")({
						Rotation = 90,
						Color = ColorSequence.new(Theme.Iron.Hover, Theme.Iron.Sunken),
					}),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = 1.5,
						Color = Theme.Shade,
					}),
					ticks :: any,
				},
			}),
			disc,
			-- HUD R02: the thin brass line where the disc meets the rim, the rivets and the shield on the rim
			scope:New("Frame")({
				Name = "Medallion",
				AnchorPoint = Vector2.new(0.5, 0.5),
				Position = UDim2.fromOffset(CX, CY),
				Size = UDim2.fromOffset(OUTER, OUTER),
				BackgroundTransparency = 1,
				ZIndex = 3,
				[Children] = {
					scope:New("Frame")({
						Name = "Hairline",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = UDim2.fromScale(0.5, 0.5),
						Size = UDim2.fromOffset(SIZE + 2, SIZE + 2),
						BackgroundTransparency = 1,
						ZIndex = 3,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
							scope:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Thickness = 1,
								Color = Theme.Brass.Frame,
								Transparency = 0.2,
							}),
						},
					}),
					scope:New("TextLabel")({
						Name = "North",
						AnchorPoint = Vector2.new(0.5, 0.5),
						Position = northPosition,
						Size = UDim2.fromOffset(RIVET, RIVET),
						BackgroundColor3 = Theme.Iron.Sunken,
						Text = "N",
						FontFace = Theme.Fonts.BodyBold,
						TextSize = Theme.TextSize.Tiny,
						TextColor3 = Theme.Iron.Heading,
						ZIndex = 11,
						[Children] = {
							scope:New("UICorner")({ CornerRadius = Theme.Corner.Round }),
							scope:New("UIStroke")({
								ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
								Thickness = 1.5,
								Color = Theme.Brass.Frame,
							}),
						},
					}),
					shield,
					zoomButton("+", 1, NIT_ANGLES.plus, "hud.minimap.zoomIn"),
					zoomButton("−", -1, NIT_ANGLES.minus, "hud.minimap.zoomOut"),
				},
			}),
			-- UI plan phase 4 (plan §3 row 12): one caption under the disc: the monster area the player stands in or,
			-- outside one, the map's or the zone's name; HUD R02: on a plate with a level chip, the clock beside it
			clock,
			plate,
			hint, -- audit P8: the name of the symbol under the pointer
		},
	}) :: Frame
	-- UI plan phase 2 (Studio audit 2026-10-31): the caption steps out of sight while an open window covers the minimap
	-- (UI/HudCover; the disc stays)
	local covered = HudCover.covered(scope, root)
	scope:Observer(covered):onBind(function()
		labelsCovered:set(Fusion.peek(covered))
		if Fusion.peek(covered) then
			hideHint()
		end
	end)
	return root
end

return Minimap
