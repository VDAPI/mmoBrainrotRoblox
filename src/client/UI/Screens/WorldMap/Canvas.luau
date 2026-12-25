--!strict
-- Static layer of one map in the world map window (S20, reworked in S25), built once per map and cached:
-- the sketch (terrain, roads, water, buildings), monster areas (buttons with a name and level plate) and the
-- symbols: NPCs (with the quest mark), portals, cave mouths, dungeon gates (Data/Portals), Elite II hideouts, the world
-- boss's barrow and gathering nodes (from the sketch).
-- Owner 2026-10-20 "Mapa" (labels overlapped): no text stays on the map. Every symbol is a dark plate with a ring and
-- glyph in its category's colour and shape (Logic/MapMarkers: round = people, diamond = ways, square = danger) that
-- keeps one screen size at every zoom (a UIScale of 1 / zoom); the name shows on hover (PC) and the card on a click /
-- tap (WorldMap/init). `applyLayout` places the symbols for the zoom and the filter: overlapping ones are nudged apart,
-- crowds fold into a cluster badge with a count (a click zooms in), and at the closest zoom everything is spread.
-- Area plates show the levels (with the Labels switch also the name) on a free spot inside their area, or hide.
-- The "Labels" switch (owner's session 2026-10-21, kept in the merge) puts names under the symbols, but only those that
-- touch no other name or symbol (most important first), so even then no text overlaps.
-- The window wires one set of connections for the shown map (WorldMap/init); cluster badges are pooled here and call
-- the window's `cached.onCluster`.
-- S119: symbols get the owner's silhouettes (UiArtState.decorate, glyph colour) once the map atlas is loaded; a map with
-- a painted picture (Logic/UiArt.map, frame from the wiki SVG viewBox) shows it instead of the sketch's terrain once
-- loaded (the sketch is not drawn when the picture is already there; otherwise it hides when the picture arrives).
-- S134i: Elite II hideouts, S149b: the world boss's barrow (WorldMap/Overlay adds the boss's live state).
-- Owner 2026-12-07 ("oznaczenie expowisk", "da się bardziej oddalać"): an EXP spot marker per monster area (category
-- "exp", Data/Areas: the area's centre) with its level range always under it where it fits ("Lv 12–15", band colour
-- of the player's level); while the markers show, the areas' own level plates stay hidden (no double text). Two
-- farther zooms (ZOOMS before BASE) fit a whole region map on a phone; symbols keep their screen size.
-- 2026-12-08 (owner: "mapa jest nadal kwadratowa na podglądzie M"): a painted picture shows only while it frames the
-- map as it is (UiArt.paintedFrame); a map without one whose terrain the client reads gets a relief of its land
-- (UI/MapReliefState) once rendered, with only the sketch's roads, buildings and the like over it (the sketch's own
-- land shapes stay under it for the moments before, in the "Ground" layer).
-- S3 open world (audit R01 mapa-okno P1, P3, P9; Logic/WorldMapView): with the open world on there is one more
-- canvas, the world (`Canvas.get(WorldMapView.WORLD)`): every open region at its world place (its small relief, or
-- its sketch), the walked ways as light roads, the passes with their level and a lock, the wagon outposts, a name
-- plate per region (name and levels, a click opens the region) and the fog over regions not reached yet. A region's
-- own canvas gets its neighbours round its edges, dimmed, with their roads and names. `Canvas.project` draws a point
-- of any open map on any canvas that shares the world (the overlay's player, party, quest goal and marks).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local AreaProfileText = require(script.Parent.Parent.Parent.AreaProfileText)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local CaveRooms = require(ReplicatedStorage.Shared.Logic.CaveRooms)
local CityLandmarks = require(ReplicatedStorage.Shared.Logic.CityLandmarks)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local IconState = require(script.Parent.Parent.Parent.IconState)
local LevelBand = require(ReplicatedStorage.Shared.Logic.LevelBand)
local MapMarkers = require(ReplicatedStorage.Shared.Logic.MapMarkers)
local MapRelief = require(ReplicatedStorage.Shared.Logic.MapRelief)
local MapReliefState = require(script.Parent.Parent.Parent.MapReliefState)
local MapSketch = require(script.Parent.Parent.Parent.MapSketch)
local MapSymbol = require(script.Parent.Parent.Parent.MapSymbol)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local NpcMarks = require(ReplicatedStorage.Shared.Logic.NpcMarks)
local NpcMarkState = require(script.Parent.Parent.Parent.NpcMarkState)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local Portals = require(ReplicatedStorage.Shared.Data.Portals)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WagonList = require(ReplicatedStorage.Shared.Logic.WagonList)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldMapView = require(ReplicatedStorage.Shared.Logic.WorldMapView)

local Canvas = {}

Canvas.SIZE = 760 -- base canvas size in pixels (zoom 1)
Canvas.ZOOMS = { 0.45, 0.7, 1, 1.6, 2.5, 4 }
Canvas.BASE = 3 -- index of zoom 1: where the window opens; the indices before it only zoom farther out
Canvas.DETAIL_ZOOM = Canvas.BASE + 1 -- gathering nodes from this zoom index
Canvas.HIT = 40 -- symbol hit area (and spacing) in screen pixels at every zoom (UI scale 1), PC
Canvas.HIT_TOUCH = 46 -- the same on touch (>= 44 px tap targets)
Canvas.PLATE = 34 -- the dark plate of a symbol
Canvas.WORLD_SIZE = 1100 -- S3: the world canvas's longer side in pixels (zoom 1)
Canvas.WORLD_TOP = Canvas.BASE -- S3: the world's closest zoom index; zooming in past it opens the region
local NODE_PLATE = 24
local CLUSTER_PLATE = 40
local ART = 22 -- silhouette size on a plate
local NODE_ART = 16

-- Zoom index of a step counted from the opening zoom (1 = zoom 1, 4 = the closest); the HUD, quests and search ask
-- for steps (NavTarget.MapFocus.zoom), so the farther zooms never shift what they mean.
function Canvas.step(step: number): number
	return math.clamp(Canvas.BASE + step - 1, 1, #Canvas.ZOOMS)
end

export type IconKind =
	"npc"
	| "portal"
	| "outpost"
	| "cave"
	| "dungeon"
	| "node"
	| "lair"
	| "worldboss"
	| "exp"
	| "room"
	| "pass"
	| "building"

export type Icon = {
	kind: IconKind,
	id: string, -- NPC id, portal id, cave map id, dungeon region, node kind, hideout id (S134i)
	x: number,
	z: number,
	pixel: Vector2, -- canvas pixel at zoom 1 (the true place)
	shown: Vector2, -- canvas pixel where the symbol is drawn now (nudged by the layout)
	button: TextButton,
	glyph: TextLabel,
	plate: Frame,
	stroke: UIStroke,
	scale: UIScale,
	mark: TextLabel?,
	caption: TextLabel?, -- the name under the symbol (only with the Labels switch)
	name: string, -- set by Canvas.applyNames
	color: Color3,
	category: string, -- Logic/MapMarkers category (NPCs: by services, "quest" while marked)
	base: number, -- importance without quest marks
	priority: number,
	target: string?, -- portals: map they lead to
	hidden: boolean?, -- S104: an NPC the character does not see yet (NpcMarkState.Hidden)
	services: { string }?, -- NPCs
	art: string?,
	area: Areas.Area?, -- EXP spots: the monster area (its card opens on a click)
	mapId: string?, -- the area's map, on a canvas of another one (the world)
	nameKey: string?, -- audit 2026-12-15: a cave room's name (its caption, always shown)
	always: boolean?, -- owner 2026-12-17: an important building whose name shows without the Labels switch
}

export type AreaEntry = {
	frame: TextButton,
	area: Areas.Area,
	stroke: UIStroke,
	pill: Frame,
	pillScale: UIScale,
	name: TextLabel,
	levels: TextLabel,
	profile: ImageLabel, -- the hunting ground profile's picture before the name
	profilePad: UIPadding,
	star: ImageLabel, -- S119: "recommended" badge in the area's corner (the ★ leaves the name while it shows)
	nameWidth: number, -- estimated screen width of the name line (set by refresh)
}

export type Cluster = { x: number, y: number, members: { Icon } }

-- S3: a region on the world canvas (its land, picture, fog and name plate).
export type RegionEntry = {
	id: string,
	land: Frame,
	relief: ImageLabel?,
	fog: Frame,
	button: TextButton, -- the name plate (a click opens the region)
	name: TextLabel,
	sub: TextLabel,
	scale: UIScale,
}

-- S3: a neighbour region round a region's canvas (dimmed picture and its name).
export type NeighbourEntry = { id: string, relief: ImageLabel?, label: TextLabel, scale: UIScale }

export type Cached = {
	mapId: string,
	canvas: Frame,
	scale: number,
	sketch: MapSketch.Sketch,
	areas: { AreaEntry },
	layers: { [string]: Frame },
	icons: { Icon },
	npcIcons: { [string]: Icon },
	painted: ImageLabel?, -- S119
	sketchLayer: Frame?, -- S119: the drawn terrain (nil when the painted map replaced it at build time); with a relief
	-- only the shapes drawn over it, the land's own shapes in `groundLayer`
	relief: ImageLabel?, -- 2026-12-08: the relief of the land (UI/MapReliefState), shown once rendered
	groundLayer: Frame?, -- 2026-12-08: the sketch's land shapes, hidden under a shown relief
	clusters: { Cluster }, -- shown cluster badges (index = pooled button)
	clusterButtons: { TextButton },
	-- set by the open window: "tap" | "enter" | "leave" on the cluster badge `index`
	onCluster: ((event: string, index: number, input: InputObject?) -> ())?,
	-- S3 open world: the world canvas, the world point (studs) of the canvas's map-relative origin (nil with the open
	-- world off or on a map outside it), the world's region plates and a region's neighbours
	world: boolean?,
	origin: Vector2?,
	regions: { RegionEntry }?,
	neighbours: { NeighbourEntry }?,
}

local PRIORITY: { [IconKind]: number } = {
	portal = 40,
	outpost = 38,
	cave = 40,
	worldboss = 35,
	dungeon = 30,
	lair = 30,
	exp = 25,
	room = 22,
	pass = 39,
	building = 18, -- owner 2026-12-17 (major ones +6: over the NPC at their door)
	npc = 20,
	node = 10,
}
local MAP = UiPalette.map
local PLATE_COLOR = Theme.tint(MAP.plate)
local CLUSTER_COLOR = Theme.tint(MAP.cluster)
local NODE_COLORS: { [string]: string } = { vein = MAP.vein, bush = MAP.bush, fishing = MAP.fishing }

local cache: { [string]: Cached } = {}
local artScope = Fusion.scoped(Fusion)
local paint: (cached: Cached) -> ()
local paintWorld: (cached: Cached) -> () -- S3
local refreshWorld: (cached: Cached, level: number) -> () -- S3

local function layer(parent: Instance, name: string, z: number): Frame
	local f = Instance.new("Frame")
	f.Name = name
	f.Size = UDim2.fromScale(1, 1)
	f.BackgroundTransparency = 1
	f.ZIndex = z
	f.Parent = parent
	return f
end

-- Colour of a category and the dark ringed plate of a symbol (UI/MapSymbol, shared with the minimap).
Canvas.categoryColor = MapSymbol.color
Canvas.plate = MapSymbol.plate

local PROFILE_ART = Theme.TextSize.Caption + 2 -- the profile's picture on an area's name

local function glyphLabel(parent: Instance, value: string, color: Color3, size: number, z: number): TextLabel
	local l = Instance.new("TextLabel")
	l.Name = "Glyph"
	l.AnchorPoint = Vector2.new(0.5, 0.5)
	l.Position = UDim2.fromScale(0.5, 0.5)
	l.Size = UDim2.fromOffset(size + 8, size + 6)
	l.BackgroundTransparency = 1
	l.Text = value
	l.TextSize = size
	l.FontFace = Theme.Fonts.BodyBold
	l.TextColor3 = color
	l.TextStrokeTransparency = 0.4
	l.ZIndex = z
	l.Active = false
	l.Parent = parent
	return l
end

-- One symbol: a transparent button (the hit area, constant on screen) holding the plate, the glyph and a quest mark.
local function icon(
	cached: Cached,
	parent: Frame,
	kind: IconKind,
	id: string,
	x: number,
	z: number,
	glyph: string,
	category: string,
	art: string?, -- S119: interface picture key (silhouette tinted with the category colour)
	color: Color3?
): Icon
	local pixel = MapSketch.toPixel(cached.sketch, cached.scale, x, z)
	local tint = color or Canvas.categoryColor(category)
	local small = kind == "node"
	local button = Instance.new("TextButton")
	button.Name = `{kind}:{id}`
	button.AnchorPoint = Vector2.new(0.5, 0.5)
	button.Position = UDim2.fromOffset(pixel.X, pixel.Y)
	button.Size = UDim2.fromOffset(Canvas.HIT, Canvas.HIT)
	button.BackgroundTransparency = 1
	button.AutoButtonColor = false
	button.Text = ""
	button.ZIndex = parent.ZIndex + 1
	button.Parent = parent
	local scale = Instance.new("UIScale")
	scale.Parent = button
	local def = MapMarkers.byId[category]
	local plate, stroke = Canvas.plate(
		button,
		if def then def.shape else "round",
		if small then NODE_PLATE else Canvas.PLATE,
		tint,
		parent.ZIndex + 1
	)
	if small then
		stroke.Thickness = 1.5
	end
	local label = glyphLabel(
		button,
		glyph,
		tint,
		if small then Theme.TextSize.Caption else Theme.TextSize.Body,
		parent.ZIndex + 2
	)
	if art then
		UiArtState.decorate(label, art, { tint = tint, size = if small then NODE_ART else ART })
	end
	local caption: TextLabel? = nil
	if not small then
		local c = Instance.new("TextLabel")
		c.Name = "Caption"
		c.AnchorPoint = Vector2.new(0.5, 0)
		c.Position = UDim2.new(0.5, 0, 0.5, Canvas.PLATE / 2 + 2)
		c.AutomaticSize = Enum.AutomaticSize.X
		c.Size = UDim2.fromOffset(0, Theme.TextSize.Caption + 6)
		c.BackgroundColor3 = PLATE_COLOR
		c.BackgroundTransparency = 0.2
		c.FontFace = Theme.Fonts.BodyBold
		c.TextSize = Theme.TextSize.Caption
		c.TextColor3 = tint
		c.ZIndex = parent.ZIndex + 3
		c.Visible = false
		local padding = Instance.new("UIPadding")
		padding.PaddingLeft = UDim.new(0, 5)
		padding.PaddingRight = UDim.new(0, 5)
		padding.Parent = c
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0, 4)
		corner.Parent = c
		c.Parent = button
		caption = c
	end
	local entry: Icon = {
		kind = kind,
		id = id,
		x = x,
		z = z,
		pixel = pixel,
		shown = pixel,
		button = button,
		glyph = label,
		plate = plate,
		stroke = stroke,
		scale = scale,
		mark = nil,
		caption = caption,
		name = "",
		color = tint,
		category = category,
		base = PRIORITY[kind],
		priority = PRIORITY[kind],
		target = nil,
		art = art,
	}
	table.insert(cached.icons, entry)
	return entry
end

local function portalIcons(cached: Cached, layers: { [string]: Frame })
	for _, portal in Portals.onMap(cached.mapId) do
		local target = Maps.get(portal.target)
		if not target then
			continue
		end
		if portal.kind == "cave" then
			local entry = icon(
				cached,
				layers.icons,
				"cave",
				portal.target,
				portal.x,
				portal.z,
				MapSymbol.glyph("cave"),
				"cave",
				UiArt.mapIcon("cave")
			)
			entry.target = portal.target
		elseif portal.kind == "dungeon" then
			local region = string.match(portal.target, "^dungeon_(.+)$") or ""
			local entry = icon(
				cached,
				layers.icons,
				"dungeon",
				region,
				portal.x,
				portal.z,
				MapSymbol.glyph("dungeon"),
				"dungeon",
				UiArt.mapIcon("dungeon")
			)
			entry.target = portal.target
		else
			local entry = icon(
				cached,
				layers.icons,
				"portal",
				portal.id,
				portal.x,
				portal.z,
				MapSymbol.glyph("travel"),
				"travel",
				UiArt.mapIcon("portal")
			)
			entry.target = portal.target
		end
	end
end

-- Map thread (audit R01 teleporty P7): the outposts with a wagon (open world prototype only, Logic/WagonList.markers);
-- one whose road is not cleared yet is dimmed (Canvas.applyMarks keeps it current with the character's quests).
local OUTPOST_DIM = 0.55

local function outpostTint(open: boolean): Color3
	local color = Canvas.categoryColor("outpost")
	return if open then color else Theme.mix(color, Theme.Paper.TextMuted, OUTPOST_DIM)
end

-- The outposts of a canvas in its map-relative studs: its own map's, or every open map's on the world canvas (S3).
local function outpostMarkers(cached: Cached, quests: any): { WagonList.Marker }
	if not cached.world then
		return WagonList.markers(cached.mapId, quests)
	end
	local out: { WagonList.Marker } = {}
	local origin = cached.origin or Vector2.zero
	for _, region in WorldMapView.regions() do
		for _, marker in WagonList.markers(region.id, quests) do
			local wx, wz = WorldMapView.toWorld(region.id, marker.x, marker.z)
			if wx and wz then
				table.insert(out, {
					id = marker.id,
					nameKey = marker.nameKey,
					x = wx - origin.X,
					z = wz - origin.Y,
					open = marker.open,
				})
			end
		end
	end
	return out
end

local function outpostIcons(cached: Cached, layers: { [string]: Frame })
	for _, marker in outpostMarkers(cached, State.Get({ "character", "quests" })) do
		local entry = icon(
			cached,
			layers.icons,
			"outpost",
			marker.id,
			marker.x,
			marker.z,
			MapSymbol.glyph("outpost"),
			"outpost",
			MapSymbol.art("outpost"),
			outpostTint(marker.open)
		)
		entry.nameKey = marker.nameKey
	end
end

local function recolorOutposts(cached: Cached)
	local quests = State.Get({ "character", "quests" })
	for _, entry in cached.icons do
		if entry.kind ~= "outpost" then
			continue
		end
		local open = false
		for _, marker in outpostMarkers(cached, quests) do
			if marker.id == entry.id then
				open = marker.open
			end
		end
		local color = outpostTint(open)
		if color ~= entry.color then
			entry.color = color
			entry.stroke.Color = color
			entry.glyph.TextColor3 = color
			if entry.caption then
				entry.caption.TextColor3 = color
			end
		end
	end
end

-- S134i: the Elite II hideouts of the map (Data/Areas lairs), from the data alone (never whether the Elite II lives).
local function lairIcons(cached: Cached, layers: { [string]: Frame })
	local data = Areas.byMap[cached.mapId]
	for _, lair in (if data then data.lairs or {} else {}) :: { Areas.Lair } do
		icon(
			cached,
			layers.icons,
			"lair",
			lair.id,
			lair.x,
			lair.z,
			MapSymbol.glyph("lair"),
			"lair",
			UiArt.mapIcon("lair")
		)
	end
end

-- S149b: the world boss's barrow on its map; the live state (warning, fight, the time of the next one) is drawn over it
-- by WorldMap/Overlay.
local function worldBossIcon(cached: Cached, layers: { [string]: Frame })
	if cached.mapId ~= WorldBoss.Data.map then
		return
	end
	local spot = WorldBoss.spot()
	icon(
		cached,
		layers.icons,
		"worldboss",
		spot.id,
		spot.x,
		spot.z,
		MapSymbol.glyph("worldboss"),
		"worldboss",
		UiArt.mapIcon("worldboss")
	)
end

-- Owner 2026-12-07: an EXP spot per monster area of the map (Data/Areas), at the area's centre; colour, glyph and the
-- level caption come from Canvas.refresh (the band follows the player's level). Owner 2026-12-09: the glyph is ◆ (★ when
-- recommended), symbols Roblox's fonts draw (the earlier four-pointed star drew Roblox's logo).
-- 2026-12-25: the world canvas shows those of the lands round the city (Data/Lands), which lie off their map's own canvas.
local function expIcons(cached: Cached, layers: { [string]: Frame })
	local function add(area: Areas.Area, x: number, z: number): Icon
		local entry =
			icon(cached, layers.icons, "exp", area.id, x, z, MapSymbol.glyph("exp"), "exp", MapSymbol.art("exp"))
		entry.area = area
		return entry
	end
	if cached.world then
		local origin = cached.origin or Vector2.zero
		for _, region in WorldMapView.regions() do
			local data = Areas.byMap[region.id]
			for _, area in (if data then data.areas else {}) :: { Areas.Area } do
				local x, z = AreaAdvice.centre(area)
				local wx, wz = WorldMapView.toWorld(region.id, x, z)
				if area.land and wx and wz then
					add(area, wx - origin.X, wz - origin.Y).mapId = region.id
				end
			end
		end
		return
	end
	local data = Areas.byMap[cached.mapId]
	for _, area in (if data then data.areas else {}) :: { Areas.Area } do
		add(area, AreaAdvice.centre(area))
	end
end

-- Owner 2026-12-17: the city's important buildings (Logic/CityLandmarks) with their names; the major ones (town hall,
-- cloth hall, cathedral...) name themselves at every zoom, the others with the Labels switch. A click opens the card.
local function buildingIcons(cached: Cached, layers: { [string]: Frame })
	if cached.world then
		return
	end
	for _, landmark in CityLandmarks.onMap(cached.mapId) do
		local entry = icon(
			cached,
			layers.icons,
			"building",
			landmark.id,
			landmark.x,
			landmark.z,
			MapSymbol.glyph("building"),
			"building",
			landmark.art
		)
		entry.nameKey = landmark.nameKey
		if landmark.major then
			entry.always = true
			entry.base, entry.priority = entry.base + 6, entry.priority + 6
		end
	end
end

-- Audit "Jaskinie" P1 (owner 2026-12-15): the rooms of a cave with their names under them (always, like the EXP
-- spots' levels) and ★★ on the plate of an Elite II's fixed room (Logic/CaveRooms: from the data, never whether it
-- lives); the other rooms show only their name (no plate). A click opens the cave's card.
local function roomIcons(cached: Cached, layers: { [string]: Frame })
	local cave = Areas.caves.get(cached.mapId)
	if not cave then
		return
	end
	for _, room in CaveRooms.list(cave) do
		local entry = icon(
			cached,
			layers.icons,
			"room",
			`{cave.id}:{room.index}`,
			room.x,
			room.z,
			if room.elite2 then "★★" else "",
			"room",
			if room.elite2 then MapSymbol.art("room") else nil
		)
		entry.nameKey = room.nameKey
		if not room.elite2 then
			entry.plate.Visible = false
			entry.base, entry.priority = entry.base - 2, entry.priority - 2
		end
	end
end

local function npcIcons(cached: Cached, layers: { [string]: Frame })
	for _, npc in Npcs.list do
		if npc.map == cached.mapId and not npc.decoration then
			local entry = icon(
				cached,
				layers.npcs,
				"npc",
				npc.id,
				npc.position.x,
				npc.position.z,
				npc.icon,
				MapMarkers.npcCategory(npc.services :: any),
				UiArt.serviceOfNpc(npc)
			)
			entry.services = npc.services :: any
			-- the quest mark (! / ?) as a small badge on the plate's upper right
			local mark = Instance.new("TextLabel")
			mark.Name = "Mark"
			mark.AnchorPoint = Vector2.new(0.5, 0.5)
			mark.Position = UDim2.new(0.5, Canvas.PLATE / 2 - 3, 0.5, -Canvas.PLATE / 2 + 3)
			mark.Size = UDim2.fromOffset(20, 20)
			mark.BackgroundColor3 = PLATE_COLOR
			mark.Text = ""
			mark.TextSize = Theme.TextSize.Small
			mark.FontFace = Theme.Fonts.Display
			mark.TextColor3 = Theme.Brass.Bright
			mark.ZIndex = entry.button.ZIndex + 3
			mark.Visible = false
			local corner = Instance.new("UICorner")
			corner.CornerRadius = UDim.new(0.5, 0)
			corner.Parent = mark
			mark.Parent = entry.button
			entry.mark = mark
			cached.npcIcons[npc.id] = entry
		end
	end
end

local function nodeIcons(cached: Cached, layers: { [string]: Frame })
	for _, item in cached.sketch.icons do
		if item.t == "node" and item.id then
			local family = string.match(item.id, "^(%a+)_") or "vein"
			local color = Theme.tint(NODE_COLORS[family] or MAP.node)
			icon(
				cached,
				layers.nodes,
				"node",
				item.id,
				item.x,
				item.z,
				MapSymbol.glyph("node"),
				"node",
				UiArt.mapIcon("node", family),
				color
			)
		end
	end
end

local function areaFrames(cached: Cached, layers: { [string]: Frame })
	local data = Areas.byMap[cached.mapId]
	for _, area in (if data then data.areas else {}) :: { Areas.Area } do
		local r = area.rect
		local a = MapSketch.toPixel(cached.sketch, cached.scale, r[1], r[2])
		local b = MapSketch.toPixel(cached.sketch, cached.scale, r[3], r[4])
		local f = Instance.new("TextButton")
		f.Name = area.id
		f.AutoButtonColor = false
		f.Text = ""
		f.Position = UDim2.fromOffset(a.X + 3, a.Y + 3)
		f.Size = UDim2.fromOffset(b.X - a.X - 6, b.Y - a.Y - 6)
		f.BackgroundTransparency = 0.55
		f.BorderSizePixel = 0
		f.ZIndex = 2
		local stroke = Instance.new("UIStroke")
		stroke.Thickness = 2
		stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		stroke.Parent = f
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0, 8)
		corner.Parent = f
		f.Parent = layers.areas
		local pill = Instance.new("Frame")
		pill.Name = "Pill"
		pill.AnchorPoint = Vector2.new(0.5, 0.5)
		pill.Position = UDim2.fromScale(0.5, 0.5)
		pill.AutomaticSize = Enum.AutomaticSize.XY
		pill.Size = UDim2.fromOffset(0, 0)
		pill.BackgroundColor3 = PLATE_COLOR
		pill.BackgroundTransparency = 0.15
		pill.ZIndex = 3
		local pillScale = Instance.new("UIScale")
		pillScale.Parent = pill
		local pillCorner = Instance.new("UICorner")
		pillCorner.CornerRadius = UDim.new(0, 6)
		pillCorner.Parent = pill
		local padding = Instance.new("UIPadding")
		padding.PaddingLeft = UDim.new(0, 6)
		padding.PaddingRight = UDim.new(0, 6)
		padding.PaddingTop = UDim.new(0, 2)
		padding.PaddingBottom = UDim.new(0, 2)
		padding.Parent = pill
		local list = Instance.new("UIListLayout")
		list.HorizontalAlignment = Enum.HorizontalAlignment.Center
		list.SortOrder = Enum.SortOrder.LayoutOrder
		list.Parent = pill
		local function line(order: number, size: number, font: Font): TextLabel
			local l = Instance.new("TextLabel")
			l.LayoutOrder = order
			l.AutomaticSize = Enum.AutomaticSize.X
			l.Size = UDim2.fromOffset(0, size + 2)
			l.BackgroundTransparency = 1
			l.FontFace = font
			l.TextSize = size
			l.TextStrokeTransparency = 0.5
			l.ZIndex = 4
			l.Parent = pill
			return l
		end
		local name = line(1, Theme.TextSize.Caption, Theme.Fonts.BodyBold)
		name.RichText = true -- S33: the profile icon in its colour
		local profilePad = Instance.new("UIPadding")
		profilePad.Parent = name
		local profile = Instance.new("ImageLabel")
		profile.Name = "Profile"
		profile.AnchorPoint = Vector2.new(0, 0.5)
		profile.Position = UDim2.new(0, -(PROFILE_ART + 3), 0.5, 0)
		profile.Size = UDim2.fromOffset(PROFILE_ART, PROFILE_ART)
		profile.BackgroundTransparency = 1
		profile.ZIndex = 4
		profile.Visible = false
		profile.Parent = name
		local levels = line(2, Theme.TextSize.Small, Theme.Fonts.Display)
		pill.Parent = f
		local star = Instance.new("ImageLabel")
		star.Name = "Recommended"
		star.AnchorPoint = Vector2.new(1, 0)
		star.Position = UDim2.new(1, -4, 0, 4)
		star.Size = UDim2.fromOffset(18, 18)
		star.BackgroundTransparency = 1
		star.ImageColor3 = Theme.Brass.Bright
		star.ZIndex = 4
		star.Visible = false
		star.Parent = f
		table.insert(cached.areas, {
			frame = f,
			area = area,
			stroke = stroke,
			pill = pill,
			pillScale = pillScale,
			name = name,
			levels = levels,
			profile = profile,
			profilePad = profilePad,
			star = star,
			nameWidth = 0,
		})
	end
end

-- One pooled cluster badge (a ringed plate with the count); its events go to the window through `cached.onCluster`.
local function clusterButton(cached: Cached, index: number): TextButton
	local existing = cached.clusterButtons[index]
	if existing then
		return existing
	end
	local parent = cached.layers.clusters
	local button = Instance.new("TextButton")
	button.Name = `cluster:{index}`
	button.AnchorPoint = Vector2.new(0.5, 0.5)
	button.Size = UDim2.fromOffset(Canvas.HIT, Canvas.HIT)
	button.BackgroundTransparency = 1
	button.AutoButtonColor = false
	button.Text = ""
	button.ZIndex = parent.ZIndex + 1
	button.Visible = false
	button.Parent = parent
	local scale = Instance.new("UIScale")
	scale.Parent = button
	local _, stroke = Canvas.plate(button, "round", CLUSTER_PLATE, CLUSTER_COLOR, parent.ZIndex + 1)
	stroke.Thickness = 3
	local count = glyphLabel(button, "", Theme.Plain, Theme.TextSize.Body, parent.ZIndex + 2)
	count.Name = "Count"
	count.FontFace = Theme.Fonts.Display
	button.Activated:Connect(function(input: InputObject)
		local handler = cached.onCluster
		if handler then
			handler("tap", index, input)
		end
	end)
	button.MouseEnter:Connect(function()
		local handler = cached.onCluster
		if handler then
			handler("enter", index, nil)
		end
	end)
	button.MouseLeave:Connect(function()
		local handler = cached.onCluster
		if handler then
			handler("leave", index, nil)
		end
	end)
	cached.clusterButtons[index] = button
	return button
end

-- Quest marks on the NPC symbols: the badge, the importance and the category (a marked NPC is a "quest" one).
function Canvas.applyMarks(cached: Cached, marks: { [string]: NpcMarks.Mark })
	local kinds = Fusion.peek(NpcMarkState.Kinds)
	for npcId, entry in cached.npcIcons do
		entry.hidden = NpcMarkState.isHidden(npcId) -- S104 (applyLayout hides the symbol)
		local mark: any = marks[npcId]
		-- R01 znaczniki: the badge in the state's colour by the quest's kind (green to hand in, UI/NpcMarkState)
		local style = NpcMarkState.styleOf(kinds[npcId])
		if entry.mark then
			entry.mark.Visible = style ~= nil
			if style then
				entry.mark.Text = style.text
				entry.mark.TextColor3 = style.color
			end
		end
		entry.priority = entry.base + NpcMarks.priority(mark) * 12
		local category = MapMarkers.npcCategory(entry.services or {}, mark ~= nil)
		if category ~= entry.category then
			entry.category = category
			entry.color = Canvas.categoryColor(category)
			entry.stroke.Color = entry.color
			entry.glyph.TextColor3 = entry.color
			if entry.caption then
				entry.caption.TextColor3 = entry.color
			end
			UiArtState.retarget(entry.glyph, entry.art, entry.color)
		end
	end
	recolorOutposts(cached) -- a wagon quest handed in opens its outpost
end

-- Symbols per category on this map (NPCs the character sees, areas), for the filter chips.
function Canvas.counts(cached: Cached): { [string]: number }
	local out: { [string]: number } = {}
	for _, entry in cached.icons do
		if not entry.hidden then
			out[entry.category] = (out[entry.category] or 0) + 1
		end
	end
	if #cached.areas > 0 then
		out.area = #cached.areas
	end
	return out
end

-- Names of the symbols (the window passes the hover hint's title; refreshed on a language change).
function Canvas.applyNames(cached: Cached, nameOf: (entry: Icon) -> string)
	for _, entry in cached.icons do
		entry.name = nameOf(entry)
		-- an EXP spot's and a pass's caption is its levels (Canvas.refresh)
		if entry.caption and entry.kind ~= "exp" and entry.kind ~= "pass" then
			entry.caption.Text = entry.name
		end
	end
end

-- Places everything for a zoom and a filter (hidden categories): symbol visibility and nudged positions, cluster
-- badges, the constant screen size of symbols and plates, and the area plates' spots. Cheap (a few hundred symbols at
-- most); runs on zoom, filter, quest mark and map changes, never per frame.
function Canvas.applyLayout(
	cached: Cached,
	zoomIndex: number,
	hidden: { [string]: boolean },
	touch: boolean,
	labels: boolean?
)
	local zoom = Canvas.ZOOMS[zoomIndex]
	local hit = if touch then Canvas.HIT_TOUCH else Canvas.HIT
	-- S3: the region plates and the neighbours' names keep one screen size
	for _, entry in (cached.regions or {}) :: { RegionEntry } do
		entry.scale.Scale = 1 / zoom
	end
	for _, entry in (cached.neighbours or {}) :: { NeighbourEntry } do
		entry.scale.Scale = 1 / zoom
	end
	local detail = zoomIndex >= Canvas.DETAIL_ZOOM
	cached.layers.areas.Visible = not hidden.area
	local points: { MapMarkers.Point } = {}
	local byKey: { [string]: Icon } = {}
	for _, entry in cached.icons do
		local visible = not entry.hidden and not hidden[entry.category] and (entry.kind ~= "node" or detail)
		entry.button.Visible = false
		entry.button.Size = UDim2.fromOffset(hit, hit)
		entry.scale.Scale = 1 / zoom
		if visible then
			local key = entry.button.Name
			byKey[key] = entry
			table.insert(points, { key = key, x = entry.pixel.X, y = entry.pixel.Y, priority = entry.priority })
		end
	end
	local layout = MapMarkers.layout(points, zoom, { size = hit, spread = zoomIndex >= #Canvas.ZOOMS })
	local obstacles: { { x: number, y: number } } = {}
	for key, at in layout.placed do
		local entry = byKey[key]
		entry.shown = Vector2.new(at.x, at.y)
		entry.button.Position = UDim2.fromOffset(at.x, at.y)
		entry.button.Visible = true
		table.insert(obstacles, at)
	end
	table.clear(cached.clusters)
	for i, group in layout.clusters do
		local members: { Icon } = {}
		for _, key in group.members do
			local entry = byKey[key]
			entry.shown = Vector2.new(group.x, group.y)
			table.insert(members, entry)
		end
		cached.clusters[i] = { x = group.x, y = group.y, members = members }
		local button = clusterButton(cached, i)
		button.Position = UDim2.fromOffset(group.x, group.y)
		button.Size = UDim2.fromOffset(hit, hit)
		local scale = button:FindFirstChildOfClass("UIScale")
		if scale then
			scale.Scale = 1 / zoom
		end
		local plate = button:FindFirstChild("Plate")
		local stroke = plate and plate:FindFirstChildOfClass("UIStroke")
		if stroke then
			stroke.Color = members[1].color -- the ring of the most important symbol inside
		end
		local count = button:FindFirstChild("Count") :: TextLabel?
		if count then
			count.Text = tostring(#members)
		end
		button.Visible = true
		table.insert(obstacles, { x = group.x, y = group.y })
	end
	for i = #layout.clusters + 1, #cached.clusterButtons do
		cached.clusterButtons[i].Visible = false
	end
	-- Labels switch: a name under a placed symbol only where it touches no other name or symbol (screen pixels).
	local taken: { { x0: number, y0: number, x1: number, y1: number } } = {}
	local named: { Icon } = {}
	for _, entry in cached.icons do
		if entry.caption then
			entry.caption.Visible = false
			-- EXP spots show their levels without the switch
			if
				(labels or entry.always or entry.kind == "exp" or entry.kind == "room" or entry.kind == "pass")
				and entry.button.Visible
				and entry.caption.Text ~= ""
			then
				table.insert(named, entry)
			end
		end
	end
	table.sort(named, function(a, b)
		if a.priority ~= b.priority then
			return a.priority > b.priority
		end
		return a.button.Name < b.button.Name
	end)
	local captionH = Theme.TextSize.Caption + 6
	for _, entry in named do
		local caption = entry.caption :: TextLabel
		local w = MapMarkers.textWidth(caption.Text, Theme.TextSize.Caption) + 10
		local cx, top = entry.shown.X * zoom, entry.shown.Y * zoom + Canvas.PLATE / 2 + 2
		local box = { x0 = cx - w / 2, y0 = top, x1 = cx + w / 2, y1 = top + captionH }
		local free = true
		for _, other in taken do
			if box.x0 < other.x1 and box.x1 > other.x0 and box.y0 < other.y1 and box.y1 > other.y0 then
				free = false
				break
			end
		end
		if free then
			for _, o in obstacles do
				local ox, oy = o.x * zoom, o.y * zoom
				local half = hit / 2
				local own = math.abs(o.x - entry.shown.X) < 1e-3 and math.abs(o.y - entry.shown.Y) < 1e-3
				if
					not own
					and box.x0 < ox + half
					and box.x1 > ox - half
					and box.y0 < oy + half
					and box.y1 > oy - half
				then
					free = false
					break
				end
			end
		end
		if free then
			table.insert(taken, box)
			caption.Visible = true
		end
	end
	-- Area plates: name and levels, else the levels alone, else nothing (room comes with the zoom).
	local nameSize, levelSize = Theme.TextSize.Caption, Theme.TextSize.Small
	for _, entry in cached.areas do
		local f = entry.frame
		local x0, y0 = f.Position.X.Offset, f.Position.Y.Offset
		local rect = { x0 = x0, y0 = y0, x1 = x0 + f.Size.X.Offset, y1 = y0 + f.Size.Y.Offset }
		local levelsWidth = MapMarkers.textWidth(entry.levels.Text, levelSize) + 14
		local fullW = math.max(entry.nameWidth, levelsWidth) + 14
		local fullH = nameSize + levelSize + 10
		-- the owner's view (2026-10-21): the levels alone; the name too only with the Labels switch
		local spot, cx, cy = nil, nil, nil
		if labels then
			spot, cx, cy = MapMarkers.placeLabel(rect, fullW, fullH, zoom, obstacles, hit)
		end
		local withName = spot ~= nil
		-- the levels alone only while the EXP spots (which carry them) are hidden
		if not spot and hidden.exp then
			spot, cx, cy = MapMarkers.placeLabel(rect, levelsWidth, levelSize + 8, zoom, obstacles, hit)
		end
		entry.pill.Visible = spot ~= nil
		entry.name.Visible = withName
		entry.pillScale.Scale = 1 / zoom
		if spot and cx and cy then
			entry.pill.Position = UDim2.fromOffset(cx - x0, cy - y0)
		end
	end
end

-- `profiles` (S33): hunting ground profile icons before the area names.
export type View = { onlyRecommended: boolean, highlight: string?, profiles: boolean? }

-- Localized plate texts and area colours (cheap: a few dozen objects), refreshed on language / level / view
-- change (S22: band of the nearest end of the range, "★" on recommended areas, dimmed others when only the
-- recommended ones are wanted, a gold outline on the highlighted area). The plates' spots come from applyLayout.
function Canvas.refresh(cached: Cached, level: number, view: View)
	if cached.world or cached.neighbours then
		refreshWorld(cached, level) -- S3
	end
	for _, entry in cached.areas do
		local area = entry.area
		local color = Theme.tint(LevelBand.COLORS[AreaAdvice.bandOf(area, level)])
		local recommended = AreaAdvice.isRecommended(area, level)
		local dim = view.onlyRecommended and not recommended
		local highlighted = view.highlight == area.id
		entry.frame.BackgroundColor3 = color
		entry.frame.BackgroundTransparency = if dim then 0.9 else 0.55
		entry.stroke.Color = if highlighted then Theme.Brass.Bright else color:Lerp(Theme.Shade, 0.45)
		entry.stroke.Thickness = if highlighted then 4 else 2
		entry.stroke.Transparency = if dim then 0.7 else 0
		entry.pill.BackgroundTransparency = if dim then 0.75 else 0.15
		-- the profile's picture left of the name, its sign in the name when the picture is not there
		local withProfile = view.profiles ~= false and area.profile ~= nil
		local profileKey = if withProfile then UiArt.profile(area.profile :: string) else nil
		local profileLook = UiArtState.lookNow(profileKey)
		entry.profile.Visible = profileLook ~= nil
		entry.profilePad.PaddingLeft = UDim.new(0, if profileLook then PROFILE_ART + 3 else 0)
		if profileLook then
			UiArtState.apply(entry.profile, profileLook)
			entry.profile.ImageTransparency = if dim then 0.6 else 0
		end
		local icon = if withProfile and not profileLook then AreaProfileText.iconRich(area.profile, nil, "iron") else ""
		local starLook = if recommended then UiArtState.lookNow(UiArt.mapIcon("recommended")) else nil
		entry.star.Visible = starLook ~= nil
		if starLook then
			UiArtState.apply(entry.star, starLook)
			entry.star.ImageTransparency = if dim then 0.6 else 0
		end
		local plain = Text.now(area.nameKey)
		entry.name.Text = (if icon ~= "" then icon .. " " else "")
			.. (if recommended and not starLook then "★ " else "")
			.. AreaProfileText.escape(plain)
		entry.nameWidth = MapMarkers.textWidth(plain, Theme.TextSize.Caption)
			+ (if profileLook then PROFILE_ART + 3 elseif icon ~= "" then Theme.TextSize.Caption + 4 else 0)
			+ (if recommended and not starLook then Theme.TextSize.Caption else 0)
		entry.name.TextColor3 = color
		entry.name.TextTransparency = if dim then 0.6 else 0
		entry.levels.Text = `{area.lv[1]}–{area.lv[2]}`
		entry.levels.TextColor3 = color
		entry.levels.TextTransparency = if dim then 0.6 else 0
	end
	-- EXP spots: the band colour, a thicker ring when recommended, the level caption, dimmed like the areas.
	for _, entry in cached.icons do
		local area = entry.area
		if entry.kind ~= "exp" or not area then
			continue
		end
		local color = Theme.tint(LevelBand.COLORS[AreaAdvice.bandOf(area, level)])
		local recommended = AreaAdvice.isRecommended(area, level)
		local dim = view.onlyRecommended and not recommended
		entry.color = color
		entry.stroke.Color = color
		entry.stroke.Thickness = if recommended then 3.5 else 2
		entry.stroke.Transparency = if dim then 0.6 else 0
		entry.plate.BackgroundTransparency = if dim then 0.6 else 0.08
		entry.glyph.Text = if recommended then "★" else "◆"
		entry.glyph.TextColor3 = color
		UiArtState.retarget(
			entry.glyph,
			if recommended then UiArt.mapIcon("recommended") else MapSymbol.art("exp"),
			color
		)
		UiArtState.fade(entry.glyph, if dim then 0.6 else 0, 0.4)
		local caption = entry.caption
		if caption then
			caption.Text = Text.now("worldmap.exp.lv", { min = area.lv[1], max = area.lv[2] })
			caption.TextColor3 = color
			caption.TextTransparency = if dim then 0.6 else 0
		end
	end
end

-- Draws the sketch under the symbols: everything in one layer, or (a map with a relief) the land's shapes in "Ground"
-- and the rest over them in "Sketch".
local function drawSketch(cached: Cached)
	local terrain = cached.canvas:FindFirstChild("Terrain") :: Frame
	if cached.relief then
		local ground = layer(terrain, "Ground", 1)
		MapSketch.draw(ground, cached.sketch, cached.scale, function(kind: string): boolean
			return not MapSketch.overRelief(kind)
		end)
		cached.groundLayer = ground
	end
	local sketchLayer = layer(terrain, "Sketch", 1)
	MapSketch.draw(sketchLayer, cached.sketch, cached.scale, if cached.relief then MapSketch.overRelief else nil)
	cached.sketchLayer = sketchLayer
end

-- S119: painted picture or sketch, by the load state of the picture (the sketch is drawn late only if the picture
-- disappears again: /icons glyph after a build with the picture). 2026-12-08: without a picture, the relief once
-- rendered, under the sketch's roads and buildings.
function paint(cached: Cached)
	local image = cached.painted
	local look = if image then UiArtState.lookNow(UiArt.map(cached.mapId)) else nil
	if image then
		if look then
			UiArtState.apply(image, look)
		end
		image.Visible = look ~= nil
	end
	local relief = cached.relief
	local content = if relief and not look then MapReliefState.content(cached.mapId) else nil
	if relief then
		if content then
			relief.ImageContent = content
		end
		relief.Visible = content ~= nil
	end
	if not look and not cached.sketchLayer and not cached.world then
		drawSketch(cached)
	end
	if cached.sketchLayer then
		cached.sketchLayer.Visible = look == nil
	end
	if cached.groundLayer then
		cached.groundLayer.Visible = look == nil and content == nil
	end
	paintWorld(cached) -- S3
end

local function paintAll()
	for _, cached in cache do
		paint(cached)
	end
end
artScope:Observer(UiArtState.Loaded):onChange(paintAll)
artScope:Observer(IconState.Mode):onChange(paintAll)
artScope:Observer(MapReliefState.Ready):onChange(paintAll)

-- S3 open world (Logic/WorldMapView) -------------------------------------------------------------------------------
-- the dark ground between the regions ("cold dusk": the plate's dark with a touch of night blue)
local WORLD_GROUND = Theme.mix(Theme.tint(MAP.plate), Theme.tint(MAP.party), 0.14)
local ROAD_LIGHT = Theme.tint(MAP.cluster) -- P9: a walked way, thick and light, over a dark edge
local ROAD_EDGE = Theme.tint(MAP.plate)
local ROAD_WIDTH = 7 -- studs: never thinner than this on the canvas (the way's floor is wider at close zooms)
local FOG_COLOR = Theme.tint(MAP.worldBossCaption) -- pale icy mist
local FOG_ALPHA = 0.42 -- transparency of the fog over an unreached region
local NEIGHBOUR_DIM = 0.5 -- transparency of the shade over a neighbour region round a region's canvas
local LOCKED_COLOR = Theme.tint(MAP.event) -- a pass over the character's level

-- One straight piece of a road (a rotated bar between two canvas pixels).
local function bar(parent: Instance, a: Vector2, b: Vector2, width: number, color: Color3, z: number)
	local d = b - a
	local f = Instance.new("Frame")
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.Position = UDim2.fromOffset((a.X + b.X) / 2, (a.Y + b.Y) / 2)
	f.Size = UDim2.fromOffset(d.Magnitude + width, width)
	f.Rotation = math.deg(math.atan2(d.Y, d.X))
	f.BackgroundColor3 = color
	f.BorderSizePixel = 0
	f.ZIndex = z
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = f
	f.Parent = parent
end

-- Canvas pixel of a world point on a canvas that shares the world.
local function worldPixel(cached: Cached, wx: number, wz: number): Vector2
	local origin = cached.origin or Vector2.zero
	return Canvas.toPixel(cached, wx - origin.X, wz - origin.Y)
end

-- The walked ways as roads: a dark edge under a light middle, never thinner than ROAD_WIDTH studs on screen.
local function drawRoads(cached: Cached, parent: Instance, z: number)
	for _, road in WorldMapView.roads() do
		local width = math.max(ROAD_WIDTH, road.half * 0.5) * cached.scale
		local pts: { Vector2 } = {}
		for _, p in road.pts do
			table.insert(pts, worldPixel(cached, p[1], p[2]))
		end
		for i = 2, #pts do
			bar(parent, pts[i - 1], pts[i], width + 3, ROAD_EDGE, z)
		end
		for i = 2, #pts do
			bar(parent, pts[i - 1], pts[i], width, ROAD_LIGHT, z + 1)
		end
	end
end

-- A region's picture (its small relief, under it the biome's colour), or its sketch without the buildings where the
-- map has no relief (the city). `parent` is a frame over the region's sketch square.
local function regionPicture(cached: Cached, region: WorldMapView.Region, parent: Frame): ImageLabel?
	local map = Maps.get(region.id)
	parent.BackgroundColor3 = if map then MapSketch.background(map.biome) else WORLD_GROUND
	parent.BackgroundTransparency = 0
	if MapReliefState.wanted(region.id) then
		MapReliefState.requestThumb(region.id)
		local image = Instance.new("ImageLabel")
		image.Name = "Relief"
		image.Size = UDim2.fromScale(1, 1)
		image.BackgroundTransparency = 1
		image.ScaleType = Enum.ScaleType.Stretch
		image.ZIndex = parent.ZIndex
		image.Visible = false
		image.Parent = parent
		return image
	end
	local sketch = MapSketch.get(region.id)
	if sketch then
		local holder = Instance.new("Frame")
		holder.Name = "Sketch"
		holder.BackgroundTransparency = 1
		holder.AnchorPoint = Vector2.new(0.5, 0.5)
		holder.Position = UDim2.fromScale(0.5, 0.5)
		holder.Size = UDim2.fromOffset(sketch.size.x * cached.scale, sketch.size.z * cached.scale)
		holder.ZIndex = parent.ZIndex
		holder.Parent = parent
		MapSketch.draw(holder, sketch, cached.scale, function(kind: string): boolean
			return kind ~= "building"
		end)
	end
	return nil
end

-- A frame over a region's sketch square on a canvas that shares the world.
local function squareFrame(
	cached: Cached,
	region: WorldMapView.Region,
	parent: Instance,
	name: string,
	z: number
): Frame
	local corner = worldPixel(cached, region.cx - region.side / 2, region.cz - region.side / 2)
	local f = Instance.new("Frame")
	f.Name = name
	f.Position = UDim2.fromOffset(corner.X, corner.Y)
	f.Size = UDim2.fromOffset(region.side * cached.scale, region.side * cached.scale)
	f.BackgroundTransparency = 1
	f.BorderSizePixel = 0
	f.ZIndex = z
	f.ClipsDescendants = true
	f.Parent = parent
	return f
end

local function textLabel(parent: Instance, name: string, font: Font, size: number, z: number): TextLabel
	local l = Instance.new("TextLabel")
	l.Name = name
	l.BackgroundTransparency = 1
	l.FontFace = font
	l.TextSize = size
	l.TextColor3 = Theme.Paper.Text
	l.TextStrokeColor3 = Theme.Shade
	l.TextStrokeTransparency = 0.2
	l.ZIndex = z
	l.Active = false
	l.Parent = parent
	return l
end

-- P9: the passes, their level under them (Canvas.refresh adds the lock).
local function passIcons(cached: Cached, layers: { [string]: Frame })
	local origin = cached.origin or Vector2.zero
	for _, pass in WorldMapView.passes() do
		local entry = icon(
			cached,
			layers.icons,
			"pass",
			pass.id,
			pass.x - origin.X,
			pass.z - origin.Y,
			MapSymbol.glyph("pass"),
			"pass",
			MapSymbol.art("pass")
		)
		entry.nameKey = `worldmap.pass.{pass.id}`
	end
end

-- The world canvas (built once).
local function buildWorld(): Cached?
	local started = os.clock()
	local b = WorldMapView.bounds()
	local sketch: MapSketch.Sketch = { size = { x = b.w, z = b.h }, shapes = {}, icons = {} }
	local scale = Canvas.WORLD_SIZE / math.max(b.w, b.h, 1)
	local canvas = Instance.new("Frame")
	canvas.Name = `Map_{WorldMapView.WORLD}`
	canvas.Size = UDim2.fromOffset(b.w * scale, b.h * scale)
	canvas.BackgroundColor3 = WORLD_GROUND
	canvas.BorderSizePixel = 0
	local layers = {
		terrain = layer(canvas, "Terrain", 1),
		fog = layer(canvas, "Fog", 2), -- P3: under the roads (the roads stay clear through the fog)
		roads = layer(canvas, "Roads", 3),
		areas = layer(canvas, "Areas", 5),
		names = layer(canvas, "Names", 6),
		nodes = layer(canvas, "Nodes", 7),
		icons = layer(canvas, "Icons", 7),
		npcs = layer(canvas, "Npcs", 7),
		clusters = layer(canvas, "Clusters", 8),
	}
	local cached: Cached = {
		mapId = WorldMapView.WORLD,
		canvas = canvas,
		scale = scale,
		sketch = sketch,
		areas = {},
		layers = layers,
		icons = {},
		npcIcons = {},
		painted = nil,
		sketchLayer = nil,
		relief = nil,
		groundLayer = nil,
		clusters = {},
		clusterButtons = {},
		onCluster = nil,
		world = true,
		origin = Vector2.new(b.cx, b.cz),
		regions = {},
		neighbours = nil,
	}
	for _, region in WorldMapView.regions() do
		local land = squareFrame(cached, region, layers.terrain, `Land_{region.id}`, 1)
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0, 10)
		corner.Parent = land
		local relief = regionPicture(cached, region, land)
		local fog = squareFrame(cached, region, layers.fog, `Fog_{region.id}`, 2)
		fog.BackgroundColor3 = FOG_COLOR
		fog.BackgroundTransparency = FOG_ALPHA
		fog.Visible = false
		local fogCorner = Instance.new("UICorner")
		fogCorner.CornerRadius = UDim.new(0, 10)
		fogCorner.Parent = fog
		local fogStroke = Instance.new("UIStroke")
		fogStroke.Color = FOG_COLOR
		fogStroke.Thickness = 2
		fogStroke.Parent = fog
		-- the name plate: a button (opens the region) with the name and the levels, one screen size at every zoom
		local at = worldPixel(cached, region.cx, region.cz)
		local button = Instance.new("TextButton")
		button.Name = `Region_{region.id}`
		button.AnchorPoint = Vector2.new(0.5, 0.5)
		button.Position = UDim2.fromOffset(at.X, at.Y)
		button.Size = UDim2.fromOffset(240, 60)
		button.BackgroundTransparency = 1
		button.AutoButtonColor = false
		button.Text = ""
		button.ZIndex = 6
		button.Parent = layers.names
		local plateScale = Instance.new("UIScale")
		plateScale.Parent = button
		local name = textLabel(button, "Name", Theme.Fonts.Display, Theme.TextSize.Large, 7)
		name.Size = UDim2.new(1, 0, 0, 30)
		local sub = textLabel(button, "Sub", Theme.Fonts.BodyBold, Theme.TextSize.Small, 7)
		sub.Position = UDim2.fromOffset(0, 32)
		sub.Size = UDim2.new(1, 0, 0, 22)
		table.insert(cached.regions :: { RegionEntry }, {
			id = region.id,
			land = land,
			relief = relief,
			fog = fog,
			button = button,
			name = name,
			sub = sub,
			scale = plateScale,
		})
	end
	drawRoads(cached, layers.roads, 3)
	passIcons(cached, layers)
	outpostIcons(cached, layers)
	expIcons(cached, layers)
	paint(cached)
	print(
		`[WorldMap] world: static layer built in {math.floor((os.clock() - started) * 1000)} ms, {#canvas:GetDescendants()} objects`
	)
	return cached
end

-- The neighbours round a region's canvas (open world): their pictures dimmed, their roads and names.
local function buildNeighbours(cached: Cached)
	local here = WorldMapView.region(cached.mapId)
	if not here then
		return
	end
	cached.origin = Vector2.new(here.cx, here.cz)
	local back = layer(cached.canvas, "Neighbours", 0)
	local list: { NeighbourEntry } = {}
	for _, region in WorldMapView.regions() do
		if region.id == cached.mapId then
			continue
		end
		local frame = squareFrame(cached, region, back, `Near_{region.id}`, 0)
		local relief = regionPicture(cached, region, frame)
		local shade = Instance.new("Frame")
		shade.Name = "Shade"
		shade.Size = UDim2.fromScale(1, 1)
		shade.BackgroundColor3 = Theme.Shade
		shade.BackgroundTransparency = NEIGHBOUR_DIM
		shade.BorderSizePixel = 0
		shade.ZIndex = 0
		shade.Parent = frame
		local wx, wz = WorldMapView.labelSpot(cached.mapId, region.id)
		local at = worldPixel(cached, wx, wz)
		local label = textLabel(back, `Name_{region.id}`, Theme.Fonts.Display, Theme.TextSize.Body, 0)
		label.AnchorPoint = Vector2.new(0.5, 0.5)
		label.Position = UDim2.fromOffset(at.X, at.Y)
		label.Size = UDim2.fromOffset(240, 26)
		label.TextTransparency = 0.25
		local labelScale = Instance.new("UIScale")
		labelScale.Parent = label
		table.insert(list, { id = region.id, relief = relief, label = label, scale = labelScale })
	end
	-- the roads past the region's own square (its own part lies under its terrain layer)
	drawRoads(cached, back, 0)
	cached.neighbours = list
end

-- S3: small pictures of the world's regions and a region's neighbours, once rendered.
function paintWorld(cached: Cached)
	for _, entry in (cached.regions or {}) :: { RegionEntry } do
		local relief = entry.relief
		if relief then
			local content = MapReliefState.thumb(entry.id)
			if content then
				relief.ImageContent = content
			end
			relief.Visible = content ~= nil
		end
	end
	for _, entry in (cached.neighbours or {}) :: { NeighbourEntry } do
		local relief = entry.relief
		if relief then
			local content = MapReliefState.thumb(entry.id)
			if content then
				relief.ImageContent = content
			end
			relief.Visible = content ~= nil
		end
	end
end

-- S3: the world's region plates (names, levels in the band colour, fog) for the character now.
function refreshWorld(cached: Cached, level: number)
	local visited = State.Get({ "character", "visitedMaps" })
	local here = State.Get({ "character", "location", "map" })
	for _, entry in (cached.regions or {}) :: { RegionEntry } do
		local region = WorldMapView.region(entry.id)
		if not region then
			continue
		end
		local fogged = WorldMapView.fogged(entry.id, if type(visited) == "table" then visited else nil, here, level)
		entry.fog.Visible = fogged
		entry.name.Text = Text.now(region.nameKey)
		local band =
			Theme.tint(LevelBand.COLORS[AreaAdvice.bandOf({ lv = { region.minLevel, region.maxLevel } } :: any, level)])
		local levels = Text.now("worldmap.exp.lv", { min = region.minLevel, max = region.maxLevel })
		entry.sub.Text = if fogged then Text.now("worldmap.world.fog", { levels = levels }) else levels
		entry.sub.TextColor3 = if fogged then FOG_COLOR else band
		entry.name.TextTransparency = if fogged then 0.15 else 0
	end
	for _, entry in (cached.neighbours or {}) :: { NeighbourEntry } do
		local region = WorldMapView.region(entry.id)
		if region then
			entry.label.Text = Text.now(region.nameKey)
		end
	end
	-- P9: a pass's level, with the lock while the character is under it
	for _, entry in cached.icons do
		if entry.kind ~= "pass" then
			continue
		end
		for _, pass in WorldMapView.passes() do
			if pass.id == entry.id then
				local locked = WorldMapView.locked(pass, level)
				local color = if locked then LOCKED_COLOR else Canvas.categoryColor("pass")
				entry.color = color
				entry.stroke.Color = color
				entry.glyph.TextColor3 = color
				if entry.caption then
					entry.caption.Text = Text.now(
						if locked then "worldmap.pass.locked" else "worldmap.pass.from",
						{ level = pass.level }
					)
					entry.caption.TextColor3 = color
				end
			end
		end
	end
end

-- Draws a point of `mapId` (map-relative studs) on the canvas: its own map always, any open map on a canvas that
-- shares the world (S3); nil where it cannot be drawn.
function Canvas.project(cached: Cached, mapId: string?, x: number, z: number): Vector2?
	if mapId == nil then
		return nil
	end
	if mapId == cached.mapId then
		return Canvas.toPixel(cached, x, z)
	end
	if not cached.origin or not WorldMapView.shares(cached.mapId, mapId) then
		return nil
	end
	local wx, wz = WorldMapView.toWorld(mapId, x, z)
	if not wx or not wz then
		return nil
	end
	return worldPixel(cached, wx, wz)
end

-- Canvas pixel (zoom 1) -> world studs, on a canvas that shares the world (S3); nil elsewhere.
function Canvas.worldOf(cached: Cached, pixel: Vector2): (number?, number?)
	if not cached.origin then
		return nil, nil
	end
	local origin = cached.origin :: Vector2
	local x, z = MapSketch.fromPixel(cached.sketch, cached.scale, pixel)
	return x + origin.X, z + origin.Y
end

-- Static layer of a map (cached), or nil when the map has no sketch yet.
function Canvas.get(mapId: string): Cached?
	local existing = cache[mapId]
	if mapId == WorldMapView.WORLD then
		if existing then
			return existing
		end
		local built = buildWorld()
		if built then
			cache[mapId] = built
		end
		return built
	end
	if existing then
		if existing.relief then
			MapReliefState.request(mapId, true) -- a dropped picture is drawn again
		end
		return existing
	end
	local map = Maps.get(mapId)
	local sketch = MapSketch.get(mapId)
	if not map or not sketch then
		return nil
	end
	local started = os.clock()
	local scale = Canvas.SIZE / math.max(sketch.size.x, sketch.size.z)
	local canvas = Instance.new("Frame")
	canvas.Name = `Map_{mapId}`
	canvas.Size = UDim2.fromOffset(sketch.size.x * scale, sketch.size.z * scale)
	canvas.BackgroundColor3 = MapSketch.background(map.biome)
	canvas.BorderSizePixel = 0
	local terrain = layer(canvas, "Terrain", 1)
	terrain.ClipsDescendants = true
	-- S119: the painted map (if the owner made one) instead of the drawn terrain; 2026-12-08: only a picture of the map
	-- as it is, else the relief of its land (rendered in the background, the sketch until then).
	local frame = UiArt.paintedFrame(mapId)
	local paintedKey = UiArt.map(mapId)
	local painted: ImageLabel? = nil
	local relief: ImageLabel? = nil
	if not frame and MapReliefState.wanted(mapId) then
		MapReliefState.request(mapId, true)
		local x0, z0, side = MapRelief.frame(mapId)
		local corner = MapSketch.toPixel(sketch, scale, x0, z0)
		local image = Instance.new("ImageLabel")
		image.Name = "Relief"
		image.Position = UDim2.fromOffset(corner.X, corner.Y)
		image.Size = UDim2.fromOffset(side * scale, side * scale)
		image.BackgroundTransparency = 1
		image.ScaleType = Enum.ScaleType.Stretch
		image.ZIndex = 1
		image.Visible = false
		image.Parent = terrain
		relief = image
	end
	if frame then
		UiArtState.ensureKey(paintedKey)
		local corner = MapSketch.toPixel(sketch, scale, frame.x0, frame.z0)
		local image = Instance.new("ImageLabel")
		image.Name = "Painted"
		image.Position = UDim2.fromOffset(corner.X, corner.Y)
		image.Size = UDim2.fromOffset(frame.size * scale, frame.size * scale)
		image.BackgroundTransparency = 1
		image.ScaleType = Enum.ScaleType.Stretch
		image.ZIndex = 1
		image.Visible = false
		image.Parent = terrain
		painted = image
	end
	local layers = {
		areas = layer(canvas, "Areas", 2),
		nodes = layer(canvas, "Nodes", 4),
		icons = layer(canvas, "Icons", 5),
		npcs = layer(canvas, "Npcs", 5),
		clusters = layer(canvas, "Clusters", 6),
	}
	local cached: Cached = {
		mapId = mapId,
		canvas = canvas,
		scale = scale,
		sketch = sketch,
		areas = {},
		layers = layers,
		icons = {},
		npcIcons = {},
		painted = painted,
		sketchLayer = nil,
		relief = relief,
		groundLayer = nil,
		clusters = {},
		clusterButtons = {},
		onCluster = nil,
	}
	paint(cached)
	areaFrames(cached, layers)
	portalIcons(cached, layers)
	outpostIcons(cached, layers) -- map thread: the wagon outposts
	lairIcons(cached, layers) -- S134i
	worldBossIcon(cached, layers) -- S149b
	expIcons(cached, layers) -- owner 2026-12-07
	roomIcons(cached, layers) -- audit 2026-12-15
	buildingIcons(cached, layers) -- owner 2026-12-17
	npcIcons(cached, layers)
	nodeIcons(cached, layers)
	if WorldLayout.isOpen(mapId) then
		buildNeighbours(cached) -- S3
		paint(cached)
	end
	local count = #canvas:GetDescendants()
	print(`[WorldMap] {mapId}: static layer built in {math.floor((os.clock() - started) * 1000)} ms, {count} objects`)
	cache[mapId] = cached
	return cached
end

-- R01 znaczniki (owner 2026-12-15, znaczniki.md P6): the led quest's hunting zone outlined in the quest gold with its
-- count ("Wolf 3/8") over it, in the areas layer; `zone` nil (or on another map) hides it.
function Canvas.applyZone(cached: Cached, zone: { map: string, rect: { number } }?, caption: string?)
	local layerFrame = cached.layers.areas
	local frame = layerFrame:FindFirstChild("QuestZone") :: Frame?
	if not zone or zone.map ~= cached.mapId then
		if frame then
			frame.Visible = false
		end
		return
	end
	local gold = Theme.Mark.Story
	if not frame then
		local created = Instance.new("Frame")
		created.Name = "QuestZone"
		created.BackgroundColor3 = gold
		created.BackgroundTransparency = 0.86
		created.BorderSizePixel = 0
		created.ZIndex = 3
		local stroke = Instance.new("UIStroke")
		stroke.Color = gold
		stroke.Thickness = 3
		stroke.Parent = created
		local label = Instance.new("TextLabel")
		label.Name = "Caption"
		label.AnchorPoint = Vector2.new(0.5, 1)
		label.Position = UDim2.new(0.5, 0, 0, -4)
		label.Size = UDim2.fromOffset(200, 22)
		label.BackgroundTransparency = 1
		label.FontFace = Theme.Fonts.BodyBold
		label.TextSize = Theme.TextSize.Body
		label.TextColor3 = gold
		label.TextStrokeColor3 = Theme.Shade
		label.TextStrokeTransparency = 0.15
		label.ZIndex = 4
		label.Parent = created
		created.Parent = layerFrame
		frame = created
	end
	local f = frame :: Frame
	local r = zone.rect
	local a1 = Canvas.toPixel(cached, math.min(r[1], r[3]), math.min(r[2], r[4]))
	local a2 = Canvas.toPixel(cached, math.max(r[1], r[3]), math.max(r[2], r[4]))
	f.Position = UDim2.fromOffset(a1.X, a1.Y)
	f.Size = UDim2.fromOffset(math.max(4, a2.X - a1.X), math.max(4, a2.Y - a1.Y))
	local label = f:FindFirstChild("Caption") :: TextLabel?
	if label then
		label.Text = caption or ""
	end
	f.Visible = true
end

-- Map-relative position -> canvas pixel (zoom 1).
function Canvas.toPixel(cached: Cached, x: number, z: number): Vector2
	return MapSketch.toPixel(cached.sketch, cached.scale, x, z)
end

-- Drops the cached static layers (admin /mapcache clear, a rebuilt map).
function Canvas.clearCache()
	for id, cached in cache do
		cached.canvas:Destroy()
		cache[id] = nil
	end
	MapSketch.clearCache()
end

return Canvas
