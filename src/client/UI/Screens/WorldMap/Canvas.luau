--!strict
-- The canvas of a map off the one world (caves, dungeons, the arena; S20, S25), built once per map and cached: the
-- painted picture of the map or its sketch, and the symbols: ways out, dungeon gates, cave rooms, NPCs (with the quest
-- mark) and gathering nodes. The one world has its own canvas (WorldMap/World), with the same `Cached` face: the
-- functions at the end (`project`, `worldOf`, `toPixel`, `applyZone`) work on both.
-- Owner 2026-10-20 "Mapa": every symbol is a dark plate with a ring and glyph in its category's colour and shape
-- (Logic/MapMarkers) that keeps one screen size at every zoom (a UIScale of 1 / zoom); the name shows on hover (PC)
-- and the card on a click / tap (WorldMap/init). `applyLayout` places the symbols for the zoom and the filter:
-- overlapping ones are nudged apart, crowds fold into a cluster badge with a count (a click zooms in), and at the
-- closest zoom everything is spread. The "Labels" switch puts names under the symbols where they touch nothing; a
-- cave's rooms (audit 2026-12-15) are always named.
-- The window wires one set of connections for the shown map (WorldMap/init); cluster badges are pooled here and call
-- the window's `cached.onCluster`.
-- S119: symbols get the owner's silhouettes (UiArtState.decorate, glyph colour) once the map atlas is loaded; a map with
-- a painted picture (Logic/UiArt.map, frame from the wiki SVG viewBox) shows it instead of the sketch once loaded.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local CaveRooms = require(ReplicatedStorage.Shared.Logic.CaveRooms)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local IconState = require(script.Parent.Parent.Parent.IconState)
local MapMarkers = require(ReplicatedStorage.Shared.Logic.MapMarkers)
local MapSketch = require(script.Parent.Parent.Parent.MapSketch)
local MapSymbol = require(script.Parent.Parent.Parent.MapSymbol)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local NpcMarks = require(ReplicatedStorage.Shared.Logic.NpcMarks)
local NpcMarkState = require(script.Parent.Parent.Parent.NpcMarkState)
local Npcs = require(ReplicatedStorage.Shared.Data.Npcs)
local Portals = require(ReplicatedStorage.Shared.Data.Portals)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldMapView = require(ReplicatedStorage.Shared.Logic.WorldMapView)

local Canvas = {}

Canvas.SIZE = 760 -- base canvas size in pixels (zoom 1)
Canvas.ZOOMS = { 0.45, 0.7, 1, 1.6, 2.5, 4 }
Canvas.BASE = 3 -- index of zoom 1: where a map opens; the wheel moves freely between the first and the last
Canvas.DETAIL_ZOOM = 1.6 -- gathering nodes from this zoom
Canvas.HIT = 40 -- symbol hit area (and spacing) in screen pixels at every zoom (UI scale 1), PC
Canvas.HIT_TOUCH = 46 -- the same on touch (>= 44 px tap targets)
Canvas.PLATE = 34 -- the dark plate of a symbol
local NODE_PLATE = 24
local CLUSTER_PLATE = 40
local ART = 22 -- silhouette size on a plate
local NODE_ART = 16

-- Zoom of a step counted from the opening zoom (1 = zoom 1, 4 = the closest); the HUD, quests and search ask for
-- steps (NavTarget.MapFocus.zoom).
function Canvas.step(step: number): number
	return Canvas.ZOOMS[math.clamp(Canvas.BASE + step - 1, 1, #Canvas.ZOOMS)]
end

export type IconKind = "npc" | "portal" | "cave" | "dungeon" | "node" | "room"

export type Icon = {
	kind: IconKind,
	id: string, -- NPC id, portal id, cave map id, dungeon region, node kind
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
	nameKey: string?, -- audit 2026-12-15: a cave room's name (its caption, always shown)
}

export type Cluster = { x: number, y: number, members: { Icon } }

-- A canvas the window shows: `canvas` pixels are `scale` a stud, round the map-relative origin in its middle.
export type Cached = {
	mapId: string,
	canvas: Frame,
	scale: number,
	sketch: MapSketch.Sketch,
	layers: { [string]: Frame },
	icons: { Icon },
	npcIcons: { [string]: Icon },
	painted: ImageLabel?, -- S119
	sketchLayer: Frame?, -- the drawn terrain (nil when the painted map replaced it at build time)
	clusters: { Cluster }, -- shown cluster badges (index = pooled button)
	clusterButtons: { TextButton },
	-- set by the open window: "tap" | "enter" | "leave" on the cluster badge `index`
	onCluster: ((event: string, index: number, input: InputObject?) -> ())?,
	origin: Vector2?, -- the one world's canvas: the world point (studs) of its middle
	zoneScale: UIScale?, -- the quest zone's caption keeps its size on screen
}

local PRIORITY: { [IconKind]: number } = {
	portal = 40,
	cave = 40,
	dungeon = 30,
	room = 22,
	npc = 20,
	node = 10,
}
local MAP = UiPalette.map
local PLATE_COLOR = Theme.tint(MAP.plate)
local CLUSTER_COLOR = Theme.tint(MAP.cluster)
local NODE_COLORS: { [string]: string } = { vein = MAP.vein, bush = MAP.bush, fishing = MAP.fishing }

local cache: { [string]: Cached } = {}
local artScope = Fusion.scoped(Fusion)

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
end

-- Symbols per category on this map (NPCs the character sees, areas), for the filter chips.
function Canvas.counts(cached: Cached): { [string]: number }
	local out: { [string]: number } = {}
	for _, entry in cached.icons do
		if not entry.hidden then
			out[entry.category] = (out[entry.category] or 0) + 1
		end
	end
	return out
end

-- Names of the symbols (the window passes the hover hint's title; refreshed on a language change).
function Canvas.applyNames(cached: Cached, nameOf: (entry: Icon) -> string)
	for _, entry in cached.icons do
		entry.name = nameOf(entry)
		if entry.caption then
			entry.caption.Text = entry.name
		end
	end
end

-- Every symbol and badge keeps its size on screen at a zoom (cheap: while the zoom moves; the places come with
-- `applyLayout` once it rests).
function Canvas.setZoom(cached: Cached, zoom: number)
	for _, entry in cached.icons do
		entry.scale.Scale = 1 / zoom
	end
	for i in cached.clusters do
		local scale = cached.clusterButtons[i]:FindFirstChildOfClass("UIScale")
		if scale then
			scale.Scale = 1 / zoom
		end
	end
	if cached.zoneScale then
		cached.zoneScale.Scale = 1 / zoom
	end
end

-- Places everything for a zoom and a filter (hidden categories): symbol visibility and nudged positions, cluster
-- badges and names. Cheap (a few dozen symbols); runs once a zoom rests and on filter, quest mark and map changes.
function Canvas.applyLayout(
	cached: Cached,
	zoom: number,
	hidden: { [string]: boolean },
	touch: boolean,
	labels: boolean?
)
	local hit = if touch then Canvas.HIT_TOUCH else Canvas.HIT
	local detail = zoom >= Canvas.DETAIL_ZOOM - 1e-3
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
	local layout = MapMarkers.layout(points, zoom, { size = hit, spread = zoom >= Canvas.ZOOMS[#Canvas.ZOOMS] - 1e-3 })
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
			if (labels or entry.kind == "room") and entry.button.Visible and entry.caption.Text ~= "" then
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
end

-- S119: painted picture or sketch, by the load state of the picture (the sketch is drawn late only if the picture
-- disappears again: /icons glyph after a build with the picture).
local function paint(cached: Cached)
	local image = cached.painted
	local look = if image then UiArtState.lookNow(UiArt.map(cached.mapId)) else nil
	if image then
		if look then
			UiArtState.apply(image, look)
		end
		image.Visible = look ~= nil
	end
	if not look and not cached.sketchLayer then
		local terrain = cached.canvas:FindFirstChild("Terrain") :: Frame
		local sketchLayer = layer(terrain, "Sketch", 1)
		MapSketch.draw(sketchLayer, cached.sketch, cached.scale)
		cached.sketchLayer = sketchLayer
	end
	if cached.sketchLayer then
		cached.sketchLayer.Visible = look == nil
	end
end

local function paintAll()
	for _, cached in cache do
		paint(cached)
	end
end
artScope:Observer(UiArtState.Loaded):onChange(paintAll)
artScope:Observer(IconState.Mode):onChange(paintAll)

-- Canvas pixel of a world point on the one world's canvas.
function Canvas.worldPixel(cached: Cached, wx: number, wz: number): Vector2
	local origin = cached.origin or Vector2.zero
	return Canvas.toPixel(cached, wx - origin.X, wz - origin.Y)
end

-- Where a point of `mapId` (map-relative studs) lies on the canvas: its own map's, or any open map's on the one
-- world's; nil where it cannot be drawn.
function Canvas.project(cached: Cached, mapId: string?, x: number, z: number): Vector2?
	if mapId == nil then
		return nil
	end
	if mapId == cached.mapId then
		return Canvas.toPixel(cached, x, z)
	end
	if not cached.origin or not WorldLayout.isOpen(mapId) then
		return nil
	end
	local wx, wz = WorldMapView.toWorld(mapId, x, z)
	if not wx or not wz then
		return nil
	end
	return Canvas.worldPixel(cached, wx, wz)
end

-- Canvas pixel (zoom 1) -> world studs, on the one world's canvas; nil elsewhere.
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
	if existing then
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
	-- S119: the painted map (if the owner made one) instead of the drawn terrain, only a picture of the map as it is
	local frame = UiArt.paintedFrame(mapId)
	local paintedKey = UiArt.map(mapId)
	local painted: ImageLabel? = nil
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
		layers = layers,
		icons = {},
		npcIcons = {},
		painted = painted,
		sketchLayer = nil,
		clusters = {},
		clusterButtons = {},
		onCluster = nil,
	}
	paint(cached)
	portalIcons(cached, layers)
	roomIcons(cached, layers) -- audit 2026-12-15
	npcIcons(cached, layers)
	nodeIcons(cached, layers)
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
	local r = if zone then zone.rect else { 0, 0, 0, 0 }
	local a1 = if zone then Canvas.project(cached, zone.map, math.min(r[1], r[3]), math.min(r[2], r[4])) else nil
	local a2 = if zone then Canvas.project(cached, zone.map, math.max(r[1], r[3]), math.max(r[2], r[4])) else nil
	if not a1 or not a2 then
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
		local labelScale = Instance.new("UIScale")
		labelScale.Parent = label
		cached.zoneScale = labelScale
		label.Parent = created
		created.Parent = layerFrame
		frame = created
	end
	local f = frame :: Frame
	f.Position = UDim2.fromOffset(a1.X, a1.Y)
	f.Size = UDim2.fromOffset(math.max(4, a2.X - a1.X), math.max(4, a2.Y - a1.Y))
	local label = f:FindFirstChild("Caption") :: TextLabel?
	if label then
		label.Text = caption or ""
	end
	f.Visible = true
end

-- Where the quest zone's caption stands (the canvas pixel of its bottom middle) and its text; nil without one.
function Canvas.zoneCaption(cached: Cached): (Vector2?, string?)
	local frame = cached.layers.areas:FindFirstChild("QuestZone") :: Frame?
	local label = frame and frame:FindFirstChild("Caption") :: TextLabel?
	if not frame or not label or not frame.Visible or label.Text == "" then
		return nil, nil
	end
	return Vector2.new(frame.Position.X.Offset + frame.Size.X.Offset / 2, frame.Position.Y.Offset), label.Text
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
