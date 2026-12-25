--!strict
-- World map (M), DESIGN §23. S20/S22: a list of maps on the left (region -> map -> caves, coloured by the level
-- band, areas of the selected map under it) and the detailed map on the right (WorldMap/Canvas: the sketch,
-- monster areas, portals, caves, dungeons, NPCs, nodes), zoom with the wheel / pinch / buttons, drag to pan,
-- "Centre on me", the filter panel, the band legend and "Show only recommended".
-- S25 (interactive map): every icon is clickable. PC: hover = a small hint, click = a pinned card
-- (WorldMap/DetailCard + WorldMap/Cards) that stays until ×, a click on empty ground or another icon; the
-- selected icon gets a pulsing gold ring. Touch: tap = the card as a bottom sheet; dragging the map keeps it.
-- Cards have a 3D preview (WorldMap/Preview) and actions: Guide (NavController draws a path, the HUD shows the
-- distance), Walk (the character walks there itself), Centre, Show map, Profile, Remove. A double click / long
-- press on the ground opens a menu: Walk here, Guide here, Place a mark (own marks, Data/MapMarks). Search
-- (WorldMap/Search) over the list, quest marks (! / ?) over NPC icons,
-- party members, own marks and the guide target on the map.
-- Performance: the static layer of every map is built once and cached (Canvas), zoom is a UIScale, panning
-- moves one frame; per frame only the player, party, quest and guide markers move. No Instance.new in
-- RenderStepped; one set of connections for the shown map, dropped on map change and on close.
-- Owner 2026-10-20 "Mapa": symbols only (no captions on the map; the name on hover, everything on the card), nudged
-- apart or folded into cluster badges (a click zooms in to where they split, Logic/MapMarkers.splitZoom), and the
-- filter panel (Panels.filters: a chip per category with its count, All / None, collapsible) instead of the layer
-- toggles and service chips. The hidden categories are saved on the account (setting `mapHide`, sent a moment after
-- the last change).
-- Audit R01 (owner 2026-12-15): P7 party members and the quest goal outside the view get an arrow on the view's
-- edge with the distance, on another map a chip "→ map" (WorldMap/Edges). P8 a "Mark" button next to the zoom: the
-- next tap on the map opens the picker of named marks (Data/MapMarks); a mark's name shows on hover. P4 phone (touch
-- when the window opens): the map fills the window, the map list and search are a drawer behind icons at the top,
-- the filters open from a top icon, zoom + − ◎ and the mark button sit small on the right.
-- S3 open world (audit R01 mapa-okno P1, P3, P9; owner 2026-12-17; Logic/WorldMapView): with the open world on the
-- window shows one world at three levels, World (WorldMap/Canvas world canvas: regions, roads, passes, outposts, fog),
-- Region (a region's canvas with its neighbours dimmed round it) and Nearby (its closer zooms). The wheel, the pinch
-- and + − go on across the levels (past a region's farthest zoom into the world, past the world's closest one into
-- the region under the view's middle), the level buttons (World / Region / Nearby / ◎ Me) sit on the view's side, and
-- on PC a row of region buttons and Search / Maps over the map replaces the map list column (the list, with caves
-- and dungeons, opens as a drawer). The player, party, quest goal and marks of any open map draw on every open
-- canvas (Canvas.project). Off: the window is the same as before.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Canvas = require(script.Canvas)
local Config = require(ReplicatedStorage.Shared.Config)
local Cards = require(script.Cards)
local DetailCard = require(script.DetailCard)
local Edges = require(script.Edges)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Gestures = require(script.Gestures)
local GroundMenu = require(script.GroundMenu)
local IconState = require(script.Parent.Parent.IconState)
local MapMarkers = require(ReplicatedStorage.Shared.Logic.MapMarkers)
local MapSearch = require(ReplicatedStorage.Shared.Logic.MapSearch)
local MapSketch = require(script.Parent.Parent.MapSketch)
local MapMarks = require(ReplicatedStorage.Shared.Data.MapMarks)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local NavTarget = require(script.Parent.Parent.NavTarget)
local Net = require(ReplicatedStorage.Shared.Net)
local NetCall = require(script.Parent.Parent.NetCall)
local NpcMarkState = require(script.Parent.Parent.NpcMarkState)
local Panels = require(script.Panels)
local QuestTrack = require(script.Parent.Parent.QuestTrack)
local QuestZoneState = require(script.Parent.Parent.QuestZoneState)
local Overlay = require(script.Overlay)
local Preview = require(script.Preview)
local Scale = require(script.Parent.Parent.Scale)
local Section = require(script.Parent.Parent.Components.Section)
local Search = require(script.Search)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local Toast = require(script.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.UiArtState)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldMapView = require(ReplicatedStorage.Shared.Logic.WorldMapView)
local WorldRegions = require(ReplicatedStorage.Shared.Logic.WorldRegions)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local LIST_WIDTH = 230
local LEGEND_WIDTH = Panels.LEGEND_WIDTH
local ZOOMS = Canvas.ZOOMS
local LIVE_REFRESH = 2 -- seconds between refreshes of live cards (party, timers)
local SAVE_DELAY = 1.5 -- seconds after the last filter change before the setting is sent
local MENU_SIZE = Vector2.new(200, 300) -- about the ground menu's size with the picker (unscaled px), kept in the view
local MENU_SHORT = 160 -- its height without the picker
local SIDE = 40 -- phone: the small zoom / mark buttons on the right
local WORLD = WorldMapView.WORLD
local ROW = 44 -- S3, PC: the row of region buttons over the map
local JUMPS = { "meadows", "duskwood", "ashen", "frostpeak", "coast" } -- S3: the region buttons (city: a click on the world)

-- Services handed in by WorldController.
export type Services = {
	Guide: (target: NavTarget.Target) -> (),
	Walk: (target: NavTarget.Target) -> boolean,
	Resolve: (mapId: string, x: number, z: number) -> (number?, number?),
	OpenProfile: (userId: number) -> (),
	BuildLook: Preview.BuildLook?,
}

local services: Services? = nil

type Selection = { kind: string, id: string, extra: any? }

type ButtonSign = { key: string, glyph: string }

-- The side padding of a text button, with room for its sign (a picture; `glyph` when it did not load) before the text.
local SIGN = 20
local function signedPadding(scope: Scope, side: number, sign: ButtonSign?, color: Color3): { Instance }
	local out: { Instance } = {
		scope:New("UIPadding")({
			PaddingLeft = UDim.new(0, side + (if sign then SIGN + 4 else 0)),
			PaddingRight = UDim.new(0, side),
		}),
	}
	if sign then
		table.insert(
			out,
			ArtIcon(scope, {
				Name = "Sign",
				Key = sign.key,
				Glyph = sign.glyph,
				GlyphColor = color,
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.new(0, -(SIGN + 4), 0.5, 0),
				Size = UDim2.fromOffset(SIGN, SIGN),
				ZIndex = 27,
				Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Small },
			})
		)
	end
	return out
end

local function WorldMapWindow(scope: Scope, closeWindow: (() -> ())?): Fusion.Child
	local mapId = State.Value({ "character", "location", "map" })
	local level = State.Value({ "character", "level" })
	local classId = State.Value({ "character", "class" })
	local marksState = State.Value({ "character", "mapMarks" })
	local touch = Device.Touch
	-- P4: the phone layout is chosen when the window opens (touch input then).
	local phone = Fusion.peek(touch) == true
	local listWidth = 0 -- S3: no map list column left of the view (the one world)
	local rowHeight = if not phone then ROW else 0 -- S3: the region row over the map (PC)
	local drawerOpen = scope:Value(false) -- phone: the map list / search drawer
	local markMode = scope:Value(false) -- P8: the next tap on the map picks a mark's spot
	local selected = scope:Value(Fusion.peek(mapId) or "city")
	local zoomIndex = scope:Value(Canvas.BASE)
	local center = scope:Value(Vector2.new(Canvas.SIZE / 2, Canvas.SIZE / 2)) -- canvas pixel in the view middle
	local onlyRecommended = scope:Value(false)
	local showProfiles = scope:Value(true) -- S33: hunting ground profile icons on the areas
	local highlight = scope:Value(nil :: string?)
	-- Hidden symbol categories (Logic/MapMarkers), from the account setting. Owner 2026-12-07 ("filtry da się
	-- zwijać"): the panel's fold is the account's (Section "mapFilterPanel", folded by default: owner 2026-12-09).
	local hidden = scope:Value(MapMarkers.hiddenSet(State.Get({ "account", "settings", "mapHide" })))
	local filterOpen, setFilterOpen = Section.state(scope, "mapFilterPanel")
	-- Owner 2026-12-08 ("filtry legenda zasłaniają mapę"): an open legend takes a column left of the map and open
	-- filters a strip under it, so neither covers the drawing; folded they stay small buttons over its corners.
	local legendOpen = Section.state(scope, "mapLegendPanel")
	local filterHeight = scope:Value(0)
	-- On the phone the legend and the filters open over the map (drawers) instead.
	local viewLeft = scope:Computed(function(use): number
		return if not phone and Areas.byMap[use(selected)] ~= nil and use(legendOpen) then LEGEND_WIDTH + 20 else 0
	end)
	local viewBottom = scope:Computed(function(use): number
		return if not phone and use(filterOpen) then use(filterHeight) + 10 else 0
	end)
	local labels = scope:Value(false) -- the Labels switch (names under the symbols where they fit), off by default
	local staticCounts = scope:Value({} :: { [string]: number }) -- symbols per category on the shown map (Canvas)
	local partyState = State.Value({ "party" })
	local worldEvent = State.Value({ "worldEvent" })

	local current: Canvas.Cached? = nil
	local stack: { Selection } = {}
	local gestures: Gestures.Api
	local hoverEntry: Selection? = nil

	-- Map view -----------------------------------------------------------------------------------------------
	local view = scope:New("Frame")({
		Name = "View",
		Position = scope:Computed(function(use): UDim2
			return UDim2.fromOffset(listWidth + use(viewLeft), rowHeight)
		end),
		Size = scope:Computed(function(use): UDim2
			return UDim2.new(
				1,
				-(listWidth + use(viewLeft)),
				1,
				-(if phone then 0 else 48) - use(viewBottom) - rowHeight
			)
		end),
		BackgroundColor3 = Theme.Paper.Sunken,
		ClipsDescendants = true,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			-- S136: the brass frame around the map drawing
			scope:New("UIStroke")({
				ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
				Thickness = Theme.Size.FrameOuter,
				Color = Theme.Brass.Frame,
			}),
		},
	}) :: Frame
	local holder = scope:New("Frame")({
		Name = "Holder",
		Parent = view,
		BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1),
	}) :: Frame
	local uiScale = Instance.new("UIScale")
	local overlay = Overlay.new(scope)
	local dynamic = overlay.frame
	local ring = overlay.ring
	local partyMarkers = overlay.partyMarkers
	local partyIds = overlay.partyIds
	local markButtons = overlay.markButtons
	table.insert(scope, uiScale)

	local emptyLabel = scope:New("TextLabel")({
		Parent = view,
		Size = UDim2.fromScale(1, 1),
		BackgroundTransparency = 1,
		Visible = false,
		Text = Text.T(scope, "worldmap.soon"),
		FontFace = Theme.Fonts.Display,
		TextSize = Theme.TextSize.Title,
		TextColor3 = Theme.Paper.Text,
	}) :: TextLabel

	-- Cached canvases outlive the window: detach them before the window is destroyed.
	table.insert(scope, function()
		if current then
			current.canvas.Parent = nil
			uiScale.Parent = nil
			dynamic.Parent = nil
		end
	end)

	local function zoom(): number
		return ZOOMS[Fusion.peek(zoomIndex)]
	end

	-- The view's size in unscaled pixels (the window's UIScale taken out).
	local function viewSize(): Vector2
		return view.AbsoluteSize / math.max(0.1, Fusion.peek(Scale.Value))
	end

	-- Canvas pixel of a map-relative point on the shown map.
	local function pixelOf(x: number, z: number): Vector2?
		return if current then Canvas.toPixel(current, x, z) else nil
	end

	-- S3: the player on the shown canvas: on its own map, or on any open canvas while on an open map.
	local function myPixel(): Vector2?
		local map = Maps.get(Fusion.peek(mapId) or "")
		local character = Players.LocalPlayer.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not current or not map or not root then
			return nil
		end
		local relative = root.Position - Vector3.new(map.offset.x, map.offset.y, map.offset.z)
		return Canvas.project(current, map.id, relative.X, relative.Z)
	end

	local function myPosition(): Vector3?
		local character = Players.LocalPlayer.Character
		local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
		return if root then root.Position else nil
	end

	local function hitSize(): number
		return if Fusion.peek(touch) then Canvas.HIT_TOUCH else Canvas.HIT
	end

	-- What a symbol selects: an EXP spot opens its monster area's card.
	local function selectionOf(mapOf: string, icon: Canvas.Icon): Selection
		if icon.kind == "node" then
			return { kind = "node", id = icon.id, extra = { map = mapOf, x = icon.x, z = icon.z } }
		elseif icon.kind == "exp" then
			return { kind = "area", id = icon.id, extra = { map = icon.mapId or mapOf } }
		elseif icon.kind == "room" then
			return { kind = "cave", id = mapOf } -- audit 2026-12-15: a cave room opens the cave's card
		end
		return { kind = icon.kind, id = icon.id }
	end

	local placeRing: () -> ()
	local function applyNames(cached: Canvas.Cached)
		Canvas.applyNames(cached, function(entry: Canvas.Icon): string
			if entry.nameKey then
				return Text.now(entry.nameKey)
			end
			local selection = selectionOf(cached.mapId, entry)
			return (Cards.hint(selection.kind, selection.id, Fusion.peek(level) or 1, selection.extra))
		end)
	end
	local function applyLayout()
		if not current then
			return
		end
		Canvas.applyLayout(
			current,
			Fusion.peek(zoomIndex),
			Fusion.peek(hidden),
			Fusion.peek(touch),
			Fusion.peek(labels)
		)
		overlay.setZoom(zoom())
		placeRing()
	end

	local function place()
		if not current then
			return
		end
		local z = zoom()
		uiScale.Scale = z
		local size = viewSize()
		local c = Fusion.peek(center)
		current.canvas.Position = UDim2.fromOffset(size.X / 2 - c.X * z, size.Y / 2 - c.Y * z)
	end

	-- Cards ---------------------------------------------------------------------------------------------------
	local card: DetailCard.Api
	local renderCard: (keepScroll: boolean?) -> ()
	local selectCard: (kind: string, id: string, extra: any?, push: boolean?) -> ()

	local function closeCard()
		table.clear(stack)
		card.show(nil)
		ring.Visible = false
	end

	-- Where a selection sits on the shown map (for the ring), or nil.
	local function selectionPixel(entry: Selection): Vector2?
		if not current then
			return nil
		end
		if entry.kind == "area" then
			for _, area in current.areas do
				if area.area.id == entry.id then
					return nil -- areas get their gold outline instead
				end
			end
			return nil
		end
		if entry.kind == "party" or entry.kind == "mark" then
			return nil -- follows the dynamic marker (RenderStepped)
		end
		if entry.kind == "node" and type(entry.extra) == "table" and entry.extra.map == current.mapId then
			return pixelOf(entry.extra.x, entry.extra.z)
		end
		local iconKind = if entry.kind == "boss" then "dungeon" else entry.kind
		for _, icon in current.icons do
			if icon.kind == iconKind and icon.id == entry.id then
				return icon.shown
			end
		end
		return nil
	end

	-- The selection ring over the first card's symbol where the layout drew it.
	placeRing = function()
		local first = stack[1]
		local p = if first then selectionPixel(first) else nil
		ring.Visible = p ~= nil
		if p then
			ring.Position = UDim2.fromOffset(p.X, p.Y)
		end
	end

	-- 2026-12-22: a place in a land of the map (Mill Vale, behind the city) is off the map's own canvas: on the world's.
	local function centerOn(map: string, x: number, z: number, zoomTo: number?)
		if WorldMapView.offCanvas(map, x, z) and Canvas.get(WORLD) then
			if Fusion.peek(selected) ~= WORLD then
				selected:set(WORLD)
			end
			zoomIndex:set(Canvas.WORLD_TOP)
			local at = if current then Canvas.project(current, map, x, z) else nil
			if at then
				center:set(at)
			end
			return
		end
		if Fusion.peek(selected) ~= map then
			selected:set(map)
		end
		if zoomTo then
			zoomIndex:set(math.max(Fusion.peek(zoomIndex), Canvas.step(zoomTo)))
		end
		local p = pixelOf(x, z)
		if p then
			center:set(p)
		end
	end

	-- S3 open world: the levels -------------------------------------------------------------------------------------
	-- Canvas pixel of a world point on the shown canvas (open canvases only).
	local function worldPixel(wx: number, wz: number): Vector2?
		local origin = current and current.origin
		return if current and origin then Canvas.toPixel(current, wx - origin.X, wz - origin.Y) else nil
	end

	-- The world point under the view's middle (open canvases), else the player's.
	local function middleWorld(): (number?, number?)
		local wx, wz = nil, nil
		if current then
			wx, wz = Canvas.worldOf(current, Fusion.peek(center))
		end
		if not wx then
			local p = myPosition()
			if p and WorldLayout.isOpen(Fusion.peek(mapId) or "") then
				wx, wz = p.X, p.Z
			end
		end
		return wx, wz
	end

	-- Pixels on screen per stud of the shown canvas now.
	local function pxPerStud(): number
		return if current then current.scale * zoom() else 1
	end

	-- The closest zoom (up to `hi`) at which a whole canvas fits the view.
	local function fitIndex(cached: Canvas.Cached, hi: number): number
		local size = viewSize()
		return WorldMapView.fitZoom(ZOOMS, cached.canvas.Size.X.Offset, cached.canvas.Size.Y.Offset, size.X, size.Y, hi)
	end

	-- Opens a region's canvas at a zoom, on a world point (nil: the canvas's middle).
	local function enterRegion(id: string, index: number, wx: number?, wz: number?)
		if Fusion.peek(selected) ~= id then
			selected:set(id)
		end
		zoomIndex:set(math.clamp(index, 1, #ZOOMS))
		local p = if wx and wz then worldPixel(wx, wz) else nil
		if p then
			center:set(p)
		elseif current then
			center:set(Vector2.new(current.canvas.Size.X.Offset / 2, current.canvas.Size.Y.Offset / 2))
		end
	end

	-- Opens the world canvas at a zoom, on a world point (nil: the world's middle).
	local function enterWorld(index: number, wx: number?, wz: number?)
		if not Canvas.get(WORLD) then
			return
		end
		if Fusion.peek(selected) ~= WORLD then
			selected:set(WORLD)
		end
		zoomIndex:set(math.clamp(index, 1, Canvas.WORLD_TOP))
		local p = if wx and wz then worldPixel(wx, wz) else nil
		if p then
			center:set(p)
		elseif current then
			center:set(Vector2.new(current.canvas.Size.X.Offset / 2, current.canvas.Size.Y.Offset / 2))
		end
	end

	-- One zoom step (wheel, pinch, + −): in the open world it goes on across the levels (Logic/WorldMapView.pickZoom
	-- keeps the studs per pixel close), elsewhere it stays on the canvas as before.
	local function stepZoom(delta: number)
		local index = Fusion.peek(zoomIndex) + delta
		if current and current.origin then
			if current.world and delta > 0 and index > Canvas.WORLD_TOP then
				local wx, wz = middleWorld()
				if wx and wz then
					local id = WorldMapView.regionAt(wx, wz)
					local target = Canvas.get(id)
					if target then
						enterRegion(id, WorldMapView.pickZoom(ZOOMS, target.scale, pxPerStud(), 1), wx, wz)
						return
					end
				end
			elseif not current.world and delta < 0 and index < 1 then
				local wx, wz = middleWorld()
				local world = Canvas.get(WORLD)
				if world then
					enterWorld(WorldMapView.pickZoom(ZOOMS, world.scale, pxPerStud(), -1, 1, Canvas.WORLD_TOP), wx, wz)
					return
				end
			end
		end
		zoomIndex:set(math.clamp(index, 1, #ZOOMS))
	end

	-- The level buttons.
	local function showWorld()
		local world = Canvas.get(WORLD)
		if not world then
			return
		end
		local index = fitIndex(world, Canvas.WORLD_TOP)
		local size = viewSize()
		local fits = world.canvas.Size.X.Offset * ZOOMS[index] <= size.X
			and world.canvas.Size.Y.Offset * ZOOMS[index] <= size.Y
		if fits then
			enterWorld(index)
		else
			local wx, wz = middleWorld()
			enterWorld(index, wx, wz)
		end
	end
	local function showRegion(close: boolean)
		if current and current.world then
			local wx, wz = middleWorld()
			if not wx or not wz then
				return
			end
			local id = WorldMapView.regionAt(wx, wz)
			local target = Canvas.get(id)
			if not target then
				return
			end
			if close then
				enterRegion(id, Canvas.step(3), wx, wz)
			else
				enterRegion(id, fitIndex(target, Canvas.BASE))
			end
			return
		end
		if not current then
			return
		end
		if close then
			zoomIndex:set(math.max(Fusion.peek(zoomIndex), Canvas.step(3)))
			if Fusion.peek(selected) == Fusion.peek(mapId) then
				local me = myPixel()
				if me then
					center:set(me)
				end
			end
		else
			enterRegion(current.mapId, fitIndex(current, Canvas.BASE))
		end
	end
	local function jumpTo(id: string)
		local target = Canvas.get(id)
		if target then
			enterRegion(id, fitIndex(target, Canvas.BASE))
		end
	end
	local levelNow = scope:Computed(function(use): WorldMapView.Level
		return WorldMapView.levelOf(use(selected), use(zoomIndex), Canvas.BASE)
	end)

	local function context(): Cards.Context
		local svc = services
		return {
			here = Fusion.peek(mapId),
			position = myPosition(),
			level = Fusion.peek(level) or 1,
			class = Fusion.peek(classId) or "Warrior",
			guide = function(target: NavTarget.Target)
				if svc then
					svc.Guide(target)
					Sounds.play("click")
					Toast.push(
						Text.now("nav.started", {
							name = if target.label
								then target.label
								elseif target.labelKey then Text.now(target.labelKey)
								else "",
						}),
						"info",
						3
					)
				end
			end,
			walk = function(target: NavTarget.Target)
				if svc and svc.Walk(target) then
					Sounds.play("click")
					if State.Get({ "account", "settings", "mapCloseOnWalk" }) ~= false and closeWindow then
						closeWindow()
					end
				end
			end,
			center = function(map: string, x: number, z: number)
				centerOn(map, x, z, 3)
			end,
			showMap = function(map: string)
				selected:set(map)
			end,
			open = function(kind: string, id: string, extra: any?)
				selectCard(kind, id, extra, true)
			end,
			back = if #stack > 1
				then function()
					table.remove(stack)
					renderCard()
				end
				else nil,
			openProfile = function(userId: number)
				if svc then
					svc.OpenProfile(userId)
				end
			end,
			removeMark = function(index: number)
				task.spawn(function()
					local ok, err = Net.Invoke("MapMarkRemove", index)
					if ok then
						Toast.push(Text.now("worldmap.mark.removed"), "info", 2)
						closeCard()
					else
						Toast.push(Text.now(err or "error.internal"), "error")
					end
				end)
			end,
			refresh = function()
				renderCard(true)
			end,
		}
	end

	renderCard = function(keepScroll: boolean?)
		local top = stack[#stack]
		if not top then
			card.show(nil)
			ring.Visible = false
			return
		end
		local spec = Cards.build(context(), top.kind, top.id, top.extra)
		if not spec then
			closeCard()
			return
		end
		card.show(spec, keepScroll)
		local p = selectionPixel(stack[1])
		ring.Visible = p ~= nil
		if p then
			ring.Position = UDim2.fromOffset(p.X, p.Y)
		end
	end

	selectCard = function(kind: string, id: string, extra: any?, push: boolean?)
		if not push then
			table.clear(stack)
		end
		-- Re-selecting the same sub-card (variant switch) replaces it instead of stacking.
		local top = stack[#stack]
		if push and top and top.kind == kind and top.id == id then
			stack[#stack] = { kind = kind, id = id, extra = extra }
		else
			table.insert(stack, { kind = kind, id = id, extra = extra })
		end
		if kind == "area" then
			highlight:set(id)
		end
		overlay.hideHint()
		renderCard()
	end

	card = DetailCard.new(scope, {
		Touch = touch,
		BuildLook = if services then services.BuildLook else nil,
		OnClose = closeCard,
	})

	-- Ground menu (double click / long press) ------------------------------------------------------------------
	local function pointTarget(point: GroundMenu.Point): NavTarget.Target?
		local x, z = point.x, point.z
		if services then
			local rx, rz = services.Resolve(point.map, x, z)
			if not rx or not rz then
				Toast.push(Text.now("nav.unreachable"), "warning", 3)
				return nil
			end
			x, z = rx, rz
		end
		return { map = point.map, x = x, z = z, kind = "point", label = Text.now("worldmap.menu.point") }
	end

	local menu = GroundMenu.new(scope, {
		Touch = touch,
		Scale = scope:Computed(function(use): number
			return 1 / ZOOMS[use(zoomIndex)]
		end),
		OnHere = scope:Computed(function(use): boolean
			return use(selected) == use(mapId)
		end),
		OnWalk = function(point)
			local target = pointTarget(point)
			if target then
				context().walk(target)
			end
		end,
		OnGuide = function(point)
			local target = pointTarget(point)
			if target then
				context().guide(target)
			end
		end,
		OnMark = function(point, icon)
			task.spawn(function()
				local ok, err = Net.Invoke("MapMarkAdd", point.map, point.x, point.z, icon)
				if ok then
					Sounds.play("click")
					Toast.push(Text.now("worldmap.mark.added"), "success", 2)
				else
					NetCall.fail(err)
				end
			end)
		end,
		Consume = function()
			gestures.consume()
		end,
	})
	menu.frame.Parent = dynamic
	local hideMenu = menu.hide

	-- `marksOnly` (P8, the Mark button): the picker of named marks alone. The menu is kept inside the view.
	local function openMenu(pixel: Vector2, marksOnly: boolean?)
		if not current then
			return
		end
		if current.world then
			-- S3: on the world, the ground menu's place is a region's: open the region there (the Mark button stays on)
			local wx, wz = Canvas.worldOf(current, pixel)
			if wx and wz then
				local id = WorldMapView.regionAt(wx, wz)
				local target = Canvas.get(id)
				if target then
					enterRegion(
						id,
						math.max(Canvas.BASE, WorldMapView.pickZoom(ZOOMS, target.scale, pxPerStud(), 1)),
						wx,
						wz
					)
				end
				if marksOnly then
					markMode:set(true) -- after the region opened (a new map turns it off)
				end
			end
			return
		end
		local x, z = MapSketch.fromPixel(current.sketch, current.scale, pixel)
		local map = Maps.get(current.mapId)
		if not map then
			return
		end
		local outside = math.abs(x) > map.size.x / 2 or math.abs(z) > map.size.z / 2
		if outside and not WorldRegions.belongs(map.id, map.offset.x + x, map.offset.z + z) then
			return -- (2026-12-25: a land of the map, Data/Lands, is its ground too)
		end
		local zm = zoom()
		local half = viewSize() / (2 * zm)
		local c = Fusion.peek(center)
		local size = Vector2.new(MENU_SIZE.X, if marksOnly then MENU_SIZE.Y else MENU_SHORT) / zm
		local at = Vector2.new(
			math.clamp(pixel.X, c.X - half.X, math.max(c.X - half.X, c.X + half.X - size.X)),
			math.clamp(pixel.Y, c.Y - half.Y, math.max(c.Y - half.Y, c.Y + half.Y - size.Y))
		)
		menu.open(at, { map = current.mapId, x = x, z = z }, zm, marksOnly)
		overlay.hideHint()
		Sounds.play("click")
	end

	-- Hover hint (PC) -------------------------------------------------------------------------------------------
	-- A cluster: how many places, the names of the first three, "Click to zoom in".
	local function clusterHint(cluster: any): (string, string?)
		local members: { Canvas.Icon } = if type(cluster) == "table" then cluster.members else {}
		local names = {}
		for i, icon in members do
			if i > 3 then
				table.insert(names, "…")
				break
			end
			table.insert(names, if icon.name ~= "" then icon.name else icon.id)
		end
		return Text.now("worldmap.cluster.title", { count = #members }),
			`{table.concat(names, ", ")}\n{Text.now("worldmap.cluster.hint")}`
	end

	-- A click on a cluster badge: zoom in on it to the zoom where its symbols split.
	local function openCluster(cluster: Canvas.Cluster)
		local points: { MapMarkers.Point } = {}
		for _, icon in cluster.members do
			table.insert(
				points,
				{ key = icon.button.Name, x = icon.pixel.X, y = icon.pixel.Y, priority = icon.priority }
			)
		end
		local index = MapMarkers.splitZoom(points, ZOOMS, Fusion.peek(zoomIndex), hitSize())
		center:set(Vector2.new(cluster.x, cluster.y))
		zoomIndex:set(index)
	end
	local function showHint(entry: Selection?, pixel: Vector2?)
		hoverEntry = entry
		if not entry or not pixel or Fusion.peek(touch) then
			overlay.hideHint()
			return
		end
		local title, sub
		if entry.kind == "cluster" then
			title, sub = clusterHint(entry.extra)
		elseif entry.kind == "mark" then
			-- P8: the mark's short name, and where it is
			local marks = Fusion.peek(marksState)
			local mark = if type(marks) == "table" then marks[tonumber(entry.id) or 0] else nil
			if type(mark) ~= "table" then
				overlay.hideHint()
				return
			end
			local icon = MapMarks.get(mark.icon)
			title, sub = if icon then Text.now(icon.nameKey) else "", Cards.markName(mark)
		else
			title, sub = Cards.hint(entry.kind, entry.id, Fusion.peek(level) or 1, entry.extra)
		end
		overlay.showHint(title, sub, pixel, zoom())
	end

	-- Gestures (drag, zoom, taps, double tap / long press -> ground menu).
	local pinchSteps = 0
	gestures = Gestures.new(scope, {
		View = view,
		Canvas = function(): Canvas.Cached?
			return current
		end,
		Pan = function(delta: Vector2)
			-- owner 2026-10-20: the map does not slide away for ever: the view's middle stays over the drawn map
			local want = Fusion.peek(center) - delta
			local canvas = current and current.canvas
			if canvas then
				want = Vector2.new(
					math.clamp(want.X, 0, canvas.Size.X.Offset),
					math.clamp(want.Y, 0, canvas.Size.Y.Offset)
				)
			end
			center:set(want)
		end,
		Zoom = stepZoom,
		-- S3: the pinch in steps from its start, so it goes on across the levels like the wheel
		PinchStart = function(): number
			pinchSteps = 0
			return 0
		end,
		PinchSet = function(steps: number)
			if steps ~= pinchSteps then
				local delta = steps - pinchSteps
				pinchSteps = steps
				stepZoom(delta)
			end
		end,
		Select = function(entry: Selection)
			hideMenu()
			Sounds.play("click")
			if entry.kind == "region" then
				overlay.hideHint()
				jumpTo(entry.id) -- S3: a region's name plate on the world
				return
			end
			if entry.kind == "cluster" then
				overlay.hideHint()
				openCluster(entry.extra :: any)
				return
			end
			selectCard(entry.kind, entry.id, entry.extra)
		end,
		Ground = function()
			hideMenu()
			drawerOpen:set(false)
			if card.isOpen() then
				closeCard()
			end
		end,
		Menu = openMenu,
		Place = function(pixel: Vector2): boolean
			if not Fusion.peek(markMode) then
				return false
			end
			markMode:set(false)
			hideMenu()
			openMenu(pixel, true)
			return true
		end,
	})

	-- One set of connections for the icons and areas of the shown map.
	local connections: { RBXScriptConnection } = {}
	local wiredCanvas: Canvas.Cached? = nil
	local function unwire()
		for _, connection in connections do
			connection:Disconnect()
		end
		table.clear(connections)
		if wiredCanvas then
			wiredCanvas.onCluster = nil
			wiredCanvas = nil
		end
	end
	local function wire()
		unwire()
		if not current then
			return
		end
		local cached = current
		wiredCanvas = cached
		local function hook(button: GuiButton, entry: Selection, pixel: () -> Vector2?)
			table.insert(
				connections,
				button.Activated:Connect(function(input: InputObject)
					gestures.buttonTap(input, entry)
				end)
			)
			table.insert(
				connections,
				button.MouseEnter:Connect(function()
					showHint(entry, pixel())
				end)
			)
			table.insert(
				connections,
				button.MouseLeave:Connect(function()
					if hoverEntry == entry then
						showHint(nil, nil)
					end
				end)
			)
		end
		for _, icon in cached.icons do
			local entry = selectionOf(cached.mapId, icon)
			hook(icon.button, entry, function()
				return icon.shown
			end)
		end
		-- S3: the regions' name plates on the world (a click opens the region)
		for _, region in (cached.regions or {}) :: { Canvas.RegionEntry } do
			hook(region.button, { kind = "region", id = region.id }, function()
				return Vector2.new(region.button.Position.X.Offset, region.button.Position.Y.Offset)
			end)
		end
		-- Cluster badges are pooled in the canvas; the current cluster of a badge is read at the event.
		local clusterEntry: Selection? = nil
		cached.onCluster = function(event: string, index: number, input: InputObject?)
			local cluster = cached.clusters[index]
			if not cluster then
				return
			end
			if event == "tap" and input then
				gestures.buttonTap(input, { kind = "cluster", id = tostring(index), extra = cluster })
			elseif event == "enter" then
				clusterEntry = { kind = "cluster", id = tostring(index), extra = cluster }
				showHint(clusterEntry, Vector2.new(cluster.x, cluster.y))
			elseif hoverEntry ~= nil and hoverEntry == clusterEntry then
				showHint(nil, nil)
			end
		end
		for _, area in cached.areas do
			local entry: Selection = { kind = "area", id = area.area.id, extra = { map = cached.mapId } }
			hook(area.frame, entry, function()
				local x, z = AreaAdvice.centre(area.area)
				return pixelOf(x, z)
			end)
		end
		for i, button in partyMarkers do
			table.insert(
				connections,
				button.Activated:Connect(function(input: InputObject)
					local userId = partyIds[i]
					if userId then
						gestures.buttonTap(input, { kind = "party", id = tostring(userId) })
					end
				end)
			)
		end
		for _, button in markButtons do
			table.insert(
				connections,
				button.Activated:Connect(function(input: InputObject)
					local index = button:GetAttribute("Index")
					if type(index) == "number" then
						gestures.buttonTap(input, { kind = "mark", id = tostring(index) })
					end
				end)
			)
			-- P8: the mark's name on hover
			local markEntry: Selection? = nil
			table.insert(
				connections,
				button.MouseEnter:Connect(function()
					local index = button:GetAttribute("Index")
					if type(index) == "number" then
						markEntry = { kind = "mark", id = tostring(index) }
						showHint(markEntry, Vector2.new(button.Position.X.Offset, button.Position.Y.Offset))
					end
				end)
			)
			table.insert(
				connections,
				button.MouseLeave:Connect(function()
					if markEntry ~= nil and hoverEntry == markEntry then
						showHint(nil, nil)
					end
				end)
			)
		end
	end
	table.insert(scope, unwire)

	local function refreshMarks()
		overlay.refreshMarks(current, Fusion.peek(marksState), Fusion.peek(hidden))
	end

	-- R01 znaczniki: the led quest's hunting zone on the drawing (Canvas.applyZone)
	local function applyZone(cached: Canvas.Cached)
		local zone = Fusion.peek(QuestZoneState.Zone)
		local shown = if Fusion.peek(hidden).objective then nil else zone
		Canvas.applyZone(cached, shown, if shown then QuestZoneState.caption(shown, Text.now) else nil)
	end

	local function show(id: string)
		if current then
			current.canvas.Parent = nil
		end
		hideMenu()
		showHint(nil, nil)
		current = Canvas.get(id)
		emptyLabel.Visible = current == nil
		if not current then
			unwire()
			return
		end
		local cached = current
		-- S22: open on the player (their own map) with the recommended area outlined.
		local playerLevel = Fusion.peek(level) or 1
		local best = if Areas.byMap[id] then AreaAdvice.best(playerLevel, id) else nil
		highlight:set(if best then best.id else nil)
		Canvas.refresh(cached, playerLevel, {
			onlyRecommended = Fusion.peek(onlyRecommended),
			highlight = Fusion.peek(highlight),
			profiles = Fusion.peek(showProfiles),
		})
		Canvas.applyMarks(cached, Fusion.peek(NpcMarkState.Marks))
		applyZone(cached)
		applyNames(cached)
		staticCounts:set(Canvas.counts(cached))
		uiScale.Parent = cached.canvas
		dynamic.Parent = cached.canvas
		cached.canvas.Parent = holder
		center:set(Vector2.new(cached.canvas.Size.X.Offset / 2, cached.canvas.Size.Y.Offset / 2))
		if id == Fusion.peek(mapId) then
			local me = myPixel()
			if me then
				center:set(me)
			end
		end
		applyLayout() -- also the ring: the pinned card stays, but its ring belongs to the old map
		refreshMarks()
		wire()
		place()
	end

	scope:Observer(selected):onBind(function()
		drawerOpen:set(false)
		markMode:set(false)
		show(Fusion.peek(selected))
	end)
	scope:Observer(zoomIndex):onChange(function()
		overlay.hideHint()
		applyLayout()
		place()
		hideMenu()
	end)
	scope:Observer(center):onChange(place)
	scope:Observer(touch):onChange(applyLayout)
	scope:Observer(labels):onChange(applyLayout)
	-- Filters: relayout now, save the hidden categories a moment after the last change.
	local saveToken = 0
	local unsaved = false
	local function saveFilters()
		if unsaved then
			unsaved = false
			Net.Send("SetSetting", "mapHide", MapMarkers.hiddenList(Fusion.peek(hidden)))
		end
	end
	scope:Observer(hidden):onChange(function()
		overlay.hideHint()
		applyLayout()
		refreshMarks()
		if current then
			applyZone(current)
		end
		unsaved = true
		saveToken += 1
		local mine = saveToken
		task.delay(SAVE_DELAY, function()
			if mine == saveToken then
				saveFilters()
			end
		end)
	end)
	table.insert(scope, saveFilters) -- closing the window right after a change still saves it
	local function refreshView()
		if current then
			Canvas.refresh(current, Fusion.peek(level) or 1, {
				onlyRecommended = Fusion.peek(onlyRecommended),
				highlight = Fusion.peek(highlight),
				profiles = Fusion.peek(showProfiles),
			})
		end
	end
	scope:Observer(level):onChange(refreshView)
	do
		-- S3: the fog follows the regions reached and the map the character stands on
		scope:Observer(State.Value({ "character", "visitedMaps" })):onChange(refreshView)
		scope:Observer(mapId):onChange(refreshView)
	end
	scope:Observer(Text.Lang):onChange(function()
		refreshView()
		if current then
			applyNames(current)
			applyLayout()
		end
		if #stack > 0 then
			renderCard(true)
		end
	end)
	scope:Observer(onlyRecommended):onChange(refreshView)
	scope:Observer(UiArtState.Loaded):onChange(refreshView) -- S119: the "recommended" badge
	scope:Observer(IconState.Mode):onChange(refreshView)
	scope:Observer(showProfiles):onChange(refreshView)
	scope:Observer(highlight):onChange(refreshView)
	scope:Observer(NpcMarkState.Kinds):onChange(function() -- R01 znaczniki: kinds change with the marks (and alone)
		if current then
			Canvas.applyMarks(current, Fusion.peek(NpcMarkState.Marks))
			staticCounts:set(Canvas.counts(current))
			applyLayout()
		end
	end)
	scope:Observer(QuestZoneState.Zone):onChange(function()
		if current then
			applyZone(current)
		end
	end)
	scope:Observer(marksState):onChange(function()
		refreshMarks()
		local top = stack[#stack]
		if top and top.kind == "mark" then
			renderCard(true)
		end
	end)
	table.insert(scope, view:GetPropertyChangedSignal("AbsoluteSize"):Connect(place))

	-- Area rows in the list: zoom in on the area, outline it and open its card.
	local function focusArea(area: Areas.Area)
		drawerOpen:set(false)
		if not current then
			return
		end
		local cx, cz = AreaAdvice.centre(area)
		highlight:set(area.id)
		zoomIndex:set(math.max(Fusion.peek(zoomIndex), Canvas.step(2)))
		local p = pixelOf(cx, cz)
		if p then
			center:set(p)
		end
		selectCard("area", area.id, { map = current.mapId })
	end

	-- Requests from outside (minimap click, search, the HUD): centre / open a card.
	local function applyFocus(focus: NavTarget.Focus?)
		if not focus then
			return
		end
		NavTarget.MapFocus:set(nil)
		local map = focus.map or Fusion.peek(mapId) or "city"
		if focus.x and focus.z and WorldMapView.offCanvas(map, focus.x, focus.z) then
			centerOn(map, focus.x, focus.z)
			if focus.card then
				selectCard(focus.card.kind, focus.card.id, (focus.card :: any).extra)
			end
			return
		end
		if Fusion.peek(selected) ~= map then
			selected:set(map)
		end
		if focus.zoom then
			zoomIndex:set(Canvas.step(focus.zoom))
		end
		if focus.x and focus.z then
			local p = pixelOf(focus.x, focus.z)
			if p then
				center:set(p)
			end
		elseif map == Fusion.peek(mapId) then
			local me = myPixel()
			if me then
				center:set(me)
			end
		end
		if focus.card then
			selectCard(focus.card.kind, focus.card.id, (focus.card :: any).extra)
		end
	end
	scope:Observer(NavTarget.MapFocus):onBind(function()
		applyFocus(Fusion.peek(NavTarget.MapFocus))
	end)

	-- Search results: switch the map, zoom to the thing, open its card.
	local function onSearch(result: MapSearch.Result)
		drawerOpen:set(false)
		local kind = result.kind
		local extra: any = nil
		local cardKind, cardId = kind, result.id
		if kind == "area" or kind == "node" then
			extra = { map = result.map, x = result.x, z = result.z }
		elseif kind == "map" then
			cardKind = ""
		elseif kind == "cave" then
			cardKind = "cave"
		elseif kind == "boss" then
			local boss = Bosses.get(result.id)
			if boss then
				cardKind, cardId = "dungeon", boss.region
			end
		end
		applyFocus({
			map = result.map,
			x = result.x,
			z = result.z,
			zoom = if kind == "map" or kind == "cave" then 1 else 3,
			card = if cardKind ~= "" then { kind = cardKind, id = cardId, extra = extra } :: any else nil,
		})
	end
	local search = Search.new(scope, { OnPick = onSearch, Touch = touch })

	-- Chip counts: the symbols of the shown map plus the live markers on it (party, own marks, quest target, event).
	local counts = scope:Computed(function(use): { [string]: number }
		local out = table.clone(use(staticCounts))
		local map = use(selected)
		local party = use(partyState)
		if type(party) == "table" and type(party.members) == "table" then
			for _, member in party.members do
				if member.id ~= Players.LocalPlayer.UserId and member.map == map then
					out.party = (out.party or 0) + 1
				end
			end
		end
		local marks = use(marksState)
		if type(marks) == "table" then
			for _, mark in marks do
				if type(mark) == "table" and mark.map == map then
					out.mark = (out.mark or 0) + 1
				end
			end
		end
		local target = use(QuestTrack.Target)
		if target and target.map == map and target.x and use(QuestTrack.Tracked) == true then
			out.objective = 1
		end
		local event = use(worldEvent)
		if type(event) == "table" and event.map == map then
			out.event = 1
		end
		return out
	end)

	local function zoomBy(delta: number)
		stepZoom(delta) -- S3: across the levels in the open world
	end

	-- P7: party members and the quest goal outside the view (arrows) or on another map (chips).
	local edges = Edges.new(scope, {
		View = view,
		Top = if phone then Theme.Size.MinTouch + 16 else 10,
		OnPick = function(map: string, x: number, z: number)
			Sounds.play("click")
			centerOn(map, x, z)
		end,
		Consume = function()
			gestures.consume()
		end,
	})
	local partyColor = Theme.tint(UiPalette.map.party)
	local function edgeTargets(cached: Canvas.Cached): { Edges.Target }
		local out: { Edges.Target } = {}
		local hiddenNow = Fusion.peek(hidden)
		-- S3: the player's distance on any canvas that shares their map (the world, an open region)
		local here = Canvas.project(cached, Fusion.peek(mapId), 0, 0) ~= nil
		local position = if here then myPosition() else nil
		local function add(entry: Edges.Target, map: Maps.MapDef, worldX: number, worldZ: number)
			local at = Canvas.project(cached, entry.map, entry.x, entry.z)
			if at then
				entry.pixel = at
				if position then
					entry.distance = math.sqrt((position.X - worldX) ^ 2 + (position.Z - worldZ) ^ 2)
				end
			else
				entry.away = Text.now(map.nameKey)
			end
			table.insert(out, entry)
		end
		local target = Fusion.peek(QuestTrack.Target)
		if
			not hiddenNow.objective
			and target
			and type(target.map) == "string"
			and target.x
			and target.z
			and Fusion.peek(QuestTrack.Tracked) == true
		then
			local map = Maps.get(target.map)
			if map then
				add({
					glyph = "★",
					art = UiArt.mapIcon("quest"),
					color = Theme.Mark.Story, -- R01 znaczniki: the one quest gold
					name = Text.now("worldmap.edge.quest"),
					map = map.id,
					x = target.x,
					z = target.z,
				}, map, map.offset.x + target.x, map.offset.z + target.z)
			end
		end
		local party = State.Get({ "party" })
		if not hiddenNow.party and type(party) == "table" and type(party.members) == "table" then
			for _, member in party.members do
				local map = if type(member.map) == "string" then Maps.get(member.map) else nil
				if member.id ~= Players.LocalPlayer.UserId and map then
					add({
						glyph = "●",
						art = UiArt.mapIcon("party"),
						color = partyColor,
						name = tostring(member.name or ""),
						map = map.id,
						x = member.x - map.offset.x,
						z = member.z - map.offset.z,
					}, map, member.x, member.z)
				end
			end
		end
		return out
	end

	-- Moving markers (positions only) and the live card refresh.
	local liveClock = 0
	table.insert(
		scope,
		RunService.RenderStepped:Connect(function(dt)
			if not current then
				return
			end
			local me = myPixel()
			local heading: number? = nil
			local character = Players.LocalPlayer.Character
			local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if me and root then
				local look = root.CFrame.LookVector
				heading = math.deg(math.atan2(look.X, -look.Z))
			end
			overlay.step(current, me, heading, Fusion.peek(hidden), stack[1])
			edges.step(edgeTargets(current), Fusion.peek(center), zoom(), viewSize())
			liveClock += dt
			if liveClock >= LIVE_REFRESH then
				liveClock = 0
				local top = stack[#stack]
				-- S149b: the world boss card counts down and follows the fight's HP
				if
					top
					and (top.kind == "party" or top.kind == "cave" or top.kind == "dungeon" or top.kind == "worldboss")
				then
					renderCard(true)
				end
			end
		end)
	)

	local filters = Panels.filters(scope, {
		Position = if phone then UDim2.new(0, 8, 1, -8) else UDim2.new(0, listWidth + 8, 1, -56),
		RightGap = DetailCard.WIDTH + 30,
		Hidden = hidden,
		Counts = counts,
		Open = filterOpen,
		SetOpen = setFilterOpen,
		Labels = labels,
		Touch = touch,
	}) :: Frame
	filterHeight:set(filters.AbsoluteSize.Y)
	table.insert(
		scope,
		filters:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
			filterHeight:set(filters.AbsoluteSize.Y)
		end)
	)
	if phone then
		-- P4: on the phone the filter panel is a drawer opened from the top icon (its own header folds it again)
		filters.ZIndex = 32
		scope:Observer(filterOpen):onBind(function()
			filters.Visible = Fusion.peek(filterOpen) == true
		end)
	end

	local function centreOnMe()
		-- S3: an open canvas that shows the player stays (the world, a neighbour region)
		local shown = current ~= nil and current.origin ~= nil and myPixel() ~= nil
		if not shown and Fusion.peek(selected) ~= Fusion.peek(mapId) then
			selected:set(Fusion.peek(mapId) or "city")
		end
		local me = myPixel()
		if me then
			center:set(me)
		end
	end

	-- P8: the Mark button. On: the next tap on the map opens the picker there; a second press cancels.
	local function toggleMarkMode()
		Sounds.play("click")
		local marks = Fusion.peek(marksState)
		if not Fusion.peek(markMode) and type(marks) == "table" and #marks >= Config.Nav.maxMarks then
			Toast.push(Text.now("worldmap.mark.full"), "warning", 3)
			return
		end
		hideMenu()
		if not Fusion.peek(markMode) then
			closeCard() -- the phone's card sheet would cover the map
		end
		markMode:set(not Fusion.peek(markMode))
	end
	local markOnColor = scope:Computed(function(use): Color3
		return if use(markMode) then Theme.Paper.Hover else Theme.Paper.Raised
	end)
	local markStroke = scope:New("UIStroke")({
		ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
		Color = Theme.Brass.Bright,
		Thickness = 2,
		Enabled = markMode,
	})
	-- "Where should the mark go?" at the bottom of the map while the button is on.
	scope:New("TextLabel")({
		Name = "MarkMode",
		Parent = view,
		AnchorPoint = Vector2.new(0.5, 1),
		Position = UDim2.new(0.5, 0, 1, -10),
		Size = UDim2.fromOffset(0, 32),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundColor3 = Theme.Iron.Surface,
		BackgroundTransparency = 0.1,
		Visible = markMode,
		Text = Text.T(scope, "worldmap.mark.mode"),
		FontFace = Theme.Fonts.BodyBold,
		TextSize = Theme.TextSize.Small,
		TextColor3 = Theme.Brass.Bright,
		ZIndex = 30,
		[Children] = {
			scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
			scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 14), PaddingRight = UDim.new(0, 14) }),
		},
	})

	-- The search box and the map list: a drawer over the map (below).
	local left = scope:New("Frame")({
		Name = "Left",
		Size = UDim2.new(0, LIST_WIDTH, 1, 0),
		BackgroundTransparency = 1,
		[Children] = {
			search.box,
			scope:New("ScrollingFrame")({
				Name = "MapList",
				Position = UDim2.fromOffset(0, 50),
				Size = UDim2.new(1, 0, 1, -50),
				BackgroundTransparency = 1,
				BorderSizePixel = 0,
				CanvasSize = UDim2.new(),
				AutomaticCanvasSize = Enum.AutomaticSize.Y,
				ScrollBarThickness = 5,
				ScrollBarImageColor3 = Theme.Paper.Rule,
				Visible = scope:Computed(function(use): boolean
					return not use(search.active)
				end),
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 3) }),
					Panels.mapList(scope, {
						Selected = selected,
						MapId = mapId,
						Level = level,
						Highlight = highlight,
						OnArea = focusArea,
					}) :: any,
				},
			}),
			search.results,
		},
	}) :: Frame

	-- The map list as a drawer over the map (P4 phone; S3 PC too: the one world).
	local queryBox = (search.box :: Instance):FindFirstChild("Query", true) :: TextBox?
	do
		left.Size = if phone
			then UDim2.new(0, LIST_WIDTH + 16, 1, 0)
			else UDim2.new(0, LIST_WIDTH + 16, 1, -(rowHeight + 64))
		left.Position = UDim2.fromOffset(if phone then 0 else 8, rowHeight + (if phone then 0 else 6))
		left.BackgroundColor3 = Theme.Paper.Surface
		left.BackgroundTransparency = 0.02
		left.ZIndex = 40
		left.Active = true
		scope:Observer(drawerOpen):onBind(function()
			left.Visible = Fusion.peek(drawerOpen) == true
		end)
		scope:New("UIPadding")({
			Parent = left,
			PaddingTop = UDim.new(0, 8),
			PaddingLeft = UDim.new(0, 8),
			PaddingBottom = UDim.new(0, 8),
		})
		scope:New("UIStroke")({ Parent = left, Color = Theme.Paper.Rule })
	end
	local function toggleDrawer(focus: boolean)
		Sounds.play("click")
		local open = not Fusion.peek(drawerOpen) or focus
		drawerOpen:set(open)
		if open and focus and queryBox then
			queryBox:CaptureFocus()
		end
	end

	-- S3: the level buttons (World / Region / Nearby / Me with its sign) on the view's side; the active level is lit.
	do
		local function levelButton(
			order: number,
			text: Fusion.UsedAs<string>,
			which: string?,
			onClick: () -> (),
			sign: ButtonSign?
		)
			local active = scope:Computed(function(use): boolean
				return which ~= nil and use(levelNow) == which
			end)
			return scope:New("TextButton")({
				Name = `Level{order}`,
				LayoutOrder = order,
				Size = if phone then UDim2.fromOffset(0, Theme.Size.MinTouch) else UDim2.fromOffset(112, 34),
				AutomaticSize = if phone then Enum.AutomaticSize.X else Enum.AutomaticSize.None,
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(active) then Theme.Iron.Raised else Theme.Iron.Surface
				end),
				BackgroundTransparency = 0.08,
				Text = text,
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = scope:Computed(function(use): Color3
					return if use(active) then Theme.Brass.Bright else Theme.Iron.Text
				end),
				ZIndex = 26,
				[OnEvent("Activated")] = function()
					gestures.consume()
					Sounds.play("click")
					onClick()
				end,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
					scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Color = Theme.Brass.Bright,
						Thickness = 2,
						Enabled = active,
					}),
					signedPadding(scope, 10, sign, Theme.Iron.Text) :: any,
				} :: any,
			})
		end
		scope:New("Frame")({
			Name = "Levels",
			Parent = view,
			AnchorPoint = if phone then Vector2.new(0, 0.5) else Vector2.new(1, 0),
			Position = if phone then UDim2.new(0, 8, 0.5, 0) else UDim2.new(1, -8, 0, 8),
			Size = UDim2.new(),
			AutomaticSize = Enum.AutomaticSize.XY,
			BackgroundTransparency = 1,
			ZIndex = 26,
			[Children] = {
				scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
				levelButton(1, Text.T(scope, "worldmap.level.world"), "world", showWorld),
				levelButton(2, Text.T(scope, "worldmap.level.region"), "region", function()
					showRegion(false)
				end),
				levelButton(3, Text.T(scope, "worldmap.level.local"), "local", function()
					showRegion(true)
				end),
				levelButton(
					4,
					Text.T(scope, "worldmap.level.me"),
					nil,
					centreOnMe,
					{ key = UiArt.hudIcon("target"), glyph = "◎" }
				),
			},
		})
	end

	-- S3, PC: the region buttons (a jump to the region), Search and Maps (the drawer with caves and dungeons).
	local function rowButton(order: number, text: Fusion.UsedAs<string>, lit: Fusion.UsedAs<boolean>, onClick: () -> ())
		return scope:New("TextButton")({
			LayoutOrder = order,
			Size = UDim2.fromOffset(0, ROW - 10),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundColor3 = Theme.Iron.Surface,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Small,
			TextColor3 = scope:Computed(function(use): Color3
				return if use(lit) then Theme.Brass.Bright else Theme.Iron.Text
			end),
			[OnEvent("Activated")] = onClick,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				scope:New("UIStroke")({
					ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
					Color = scope:Computed(function(use): Color3
						return if use(lit) then Theme.Brass.Bright else Theme.Brass.Line
					end),
					Thickness = scope:Computed(function(use): number
						return if use(lit) then 2 else 1
					end),
				}),
				scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 12), PaddingRight = UDim.new(0, 12) }),
			},
		})
	end
	local regionRow: Instance? = nil
	if not phone then
		local buttons: { Instance } = {}
		for i, id in JUMPS do
			local map = Maps.get(id)
			if not map then
				continue
			end
			table.insert(
				buttons,
				rowButton(
					i,
					scope:Computed(function(use): string
						return `{Text.get(use, `worldmap.jump.{id}`)} {map.minLevel}–{map.maxLevel}`
					end),
					scope:Computed(function(use): boolean
						return use(selected) == id
					end),
					function()
						Sounds.play("click")
						drawerOpen:set(false)
						jumpTo(id)
					end
				)
			)
		end
		table.insert(
			buttons,
			rowButton(#JUMPS + 1, Text.T(scope, "worldmap.world.search"), false, function()
				toggleDrawer(true)
			end)
		)
		table.insert(
			buttons,
			rowButton(
				#JUMPS + 2,
				scope:Computed(function(use): string
					return `≡ {Text.get(use, "worldmap.phone.maps")}`
				end),
				drawerOpen,
				function()
					toggleDrawer(false)
				end
			)
		)
		regionRow = scope:New("Frame")({
			Name = "RegionRow",
			Size = UDim2.new(1, 0, 0, ROW - 6),
			BackgroundTransparency = 1,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					VerticalAlignment = Enum.VerticalAlignment.Center,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, 8),
				}),
				buttons :: any,
			},
		})
	end

	if not phone then
		local out: { any } = {
			left :: Instance,
			view,
			Panels.bands(scope, {
				Position = UDim2.fromOffset(listWidth + 10, 10 + rowHeight),
				Selected = selected,
				Level = level,
				OnlyRecommended = onlyRecommended,
				ShowProfiles = showProfiles,
			}),
			filters,
			card.frame,
			Panels.bar(scope, {
				Position = UDim2.new(0, listWidth, 1, 0),
				Size = UDim2.new(1, -listWidth, 0, 40),
				ZoomBy = zoomBy,
				CentreOnMe = centreOnMe,
			}),
			-- P8: the Mark button right of the bar's + − "Centre on me" (34 + 34 + 140 px and the gaps)
			scope:New("TextButton")({
				Name = "MarkButton",
				AnchorPoint = Vector2.new(0, 0.5),
				Position = UDim2.new(0, listWidth + 226, 1, -20),
				Size = UDim2.fromOffset(140, 34),
				BackgroundColor3 = markOnColor,
				Text = Text.T(scope, "worldmap.mark.button"),
				FontFace = Theme.Fonts.BodyBold,
				TextSize = Theme.TextSize.Small,
				TextColor3 = Theme.Paper.Text,
				[OnEvent("Activated")] = toggleMarkMode,
				[Children] = {
					scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) :: any,
					markStroke :: any,
					signedPadding(scope, 10, { key = UiArt.mark("flag"), glyph = "▲" }, Theme.Paper.Text) :: any,
				} :: any,
			}),
		}
		if regionRow then
			table.insert(out, regionRow) -- S3
		end
		return out
	end

	-- Phone (P4) ---------------------------------------------------------------------------------------------------

	local function iconButton(order: number, props: { [any]: any }): Instance
		local base: { [any]: any } = {
			LayoutOrder = order,
			Size = UDim2.fromOffset(Theme.Size.MinTouch, Theme.Size.MinTouch),
			AutomaticSize = Enum.AutomaticSize.X,
			BackgroundColor3 = Theme.Iron.Surface,
			BackgroundTransparency = 0.1,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Body,
			TextColor3 = Theme.Iron.Text,
			ZIndex = 26,
		}
		for key, value in props do
			base[key] = value
		end
		local children = base[Children] or {}
		base[Children] = {
			scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
			scope:New("UIStroke")({ ApplyStrokeMode = Enum.ApplyStrokeMode.Border, Color = Theme.Brass.Line }),
			children,
		}
		return scope:New("TextButton")(base :: any)
	end
	-- Top right of the map: search, the map list, the filters.
	scope:New("Frame")({
		Name = "TopIcons",
		Parent = view,
		AnchorPoint = Vector2.new(1, 0),
		Position = UDim2.new(1, -8, 0, 8),
		Size = UDim2.fromOffset(0, Theme.Size.MinTouch),
		AutomaticSize = Enum.AutomaticSize.X,
		BackgroundTransparency = 1,
		ZIndex = 26,
		[Children] = {
			scope:New("UIListLayout")({
				FillDirection = Enum.FillDirection.Horizontal,
				HorizontalAlignment = Enum.HorizontalAlignment.Right,
				SortOrder = Enum.SortOrder.LayoutOrder,
				Padding = UDim.new(0, 6),
			}),
			iconButton(1, {
				Name = "SearchIcon",
				Text = "",
				[OnEvent("Activated")] = function()
					gestures.consume()
					toggleDrawer(true)
				end,
				-- a drawn lens, as in the search box (the fonts have none)
				[Children] = scope:New("Frame")({
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.fromOffset(18, 18),
					BackgroundTransparency = 1,
					ZIndex = 27,
					[Children] = {
						scope:New("Frame")({
							Position = UDim2.fromOffset(1, 1),
							Size = UDim2.fromOffset(11, 11),
							BackgroundTransparency = 1,
							ZIndex = 27,
							[Children] = {
								scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
								scope:New("UIStroke")({ Color = Theme.Iron.Text, Thickness = 2 }),
							},
						}),
						scope:New("Frame")({
							AnchorPoint = Vector2.new(0.5, 0.5),
							Position = UDim2.fromOffset(14, 14),
							Size = UDim2.fromOffset(3, 8),
							Rotation = -45,
							BackgroundColor3 = Theme.Iron.Text,
							BorderSizePixel = 0,
							ZIndex = 27,
							[Children] = scope:New("UICorner")({ CornerRadius = UDim.new(0.5, 0) }),
						}),
					},
				}),
			}),
			iconButton(2, {
				Name = "MapsIcon",
				Text = Text.T(scope, "worldmap.phone.maps"),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(drawerOpen) then Theme.Iron.Raised else Theme.Iron.Surface
				end),
				[OnEvent("Activated")] = function()
					gestures.consume()
					toggleDrawer(false)
				end,
				[Children] = signedPadding(scope, 10, { key = UiArt.hudIcon("map"), glyph = "≡" }, Theme.Iron.Text),
			}),
			iconButton(3, {
				Name = "FiltersIcon",
				Text = Text.T(scope, "worldmap.filter.title"),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(filterOpen) then Theme.Iron.Raised else Theme.Iron.Surface
				end),
				[OnEvent("Activated")] = function()
					gestures.consume()
					Sounds.play("click")
					drawerOpen:set(false)
					setFilterOpen(not Fusion.peek(filterOpen))
				end,
				[Children] = scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 10), PaddingRight = UDim.new(0, 10) }),
			}),
		},
	})

	-- Right edge, small: + −, "centre on me" and the Mark button.
	local function sideIcon(key: string, glyph: string): Instance
		return ArtIcon(scope, {
			Key = key,
			Glyph = glyph,
			GlyphColor = Theme.Iron.Text,
			AnchorPoint = Vector2.new(0.5, 0.5),
			Position = UDim2.fromScale(0.5, 0.5),
			Size = UDim2.fromScale(0.66, 0.66),
			ZIndex = 27,
			Label = { FontFace = Theme.Fonts.BodyBold, TextSize = Theme.TextSize.Large },
		})
	end
	local function side(order: number, text: Fusion.UsedAs<string>, onClick: () -> (), extra: { any }?): Instance
		return scope:New("TextButton")({
			LayoutOrder = order,
			Size = UDim2.fromOffset(SIDE, SIDE),
			BackgroundColor3 = if order == 4 then markOnColor else Theme.Iron.Surface,
			BackgroundTransparency = 0.1,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Large,
			TextColor3 = Theme.Iron.Text,
			ZIndex = 26,
			[OnEvent("Activated")] = function()
				gestures.consume()
				onClick()
			end,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				(extra or {}) :: any,
			},
		})
	end
	scope:New("Frame")({
		Name = "SideButtons",
		Parent = view,
		AnchorPoint = Vector2.new(1, 0.5),
		Position = UDim2.new(1, -8, 0.5, 0),
		Size = UDim2.fromOffset(SIDE, 0),
		AutomaticSize = Enum.AutomaticSize.Y,
		BackgroundTransparency = 1,
		ZIndex = 26,
		[Children] = {
			scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 6) }),
			side(1, "+", function()
				zoomBy(1)
			end),
			side(2, "−", function()
				zoomBy(-1)
			end),
			side(3, "", centreOnMe, { sideIcon(UiArt.hudIcon("target"), "◎") }),
			side(4, "", toggleMarkMode, { markStroke, sideIcon(UiArt.mark("flag"), "▲") }),
		},
	})

	return {
		view :: Instance,
		left,
		Panels.bands(scope, {
			Position = UDim2.fromOffset(8, 8),
			Selected = selected,
			Level = level,
			OnlyRecommended = onlyRecommended,
			ShowProfiles = showProfiles,
		}),
		filters,
		card.frame,
	}
end

local WorldMap = {}

-- WorldController hands in the guide, the walk, the profile window and the look builder (S25).
function WorldMap.setServices(value: Services)
	services = value
end

-- Drops the cached static layers and search indexes (admin /mapcache clear, a rebuilt map).
function WorldMap.clearCache()
	Canvas.clearCache()
	Search.clearCache()
end

return setmetatable(WorldMap, {
	__call = function(_, scope: Scope, close: (() -> ())?): Fusion.Child
		return WorldMapWindow(scope, close)
	end,
}) :: any
