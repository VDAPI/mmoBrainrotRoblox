--!strict
-- World map (M), DESIGN §23. Owner 2026-12-25: one map of the whole world for every closeness (WorldMap/World): from
-- far the city and the lands' names, closer the villages, hunting grounds and bosses, closest the buildings, NPCs and
-- gathering (Logic/WorldAtlas); places not found yet are not drawn, but the led quest's goal always is. Caves and
-- dungeons keep their own drawing (WorldMap/Canvas), opened from the map list, a card or by standing in one.
-- The wheel and the pinch zoom at the pointer without steps, + − and the level buttons (World / Region / Nearby / Me)
-- beside the view, dragging pans.
-- S25: every icon is clickable. PC: hover = a small hint, click = a pinned card (WorldMap/DetailCard + WorldMap/Cards)
-- that stays until ×, a click on empty ground or another icon; the selected icon gets a pulsing gold ring. Touch: tap =
-- the card as a bottom sheet; dragging the map keeps it. Cards have a 3D preview (WorldMap/Preview) and actions (Go to,
-- Centre, Show map, Profile, Remove). A double click / long press on the ground opens a menu: Go to, Place a mark (own
-- marks, Data/MapMarks). Search (WorldMap/Search), quest marks (! / ?) on NPC icons, party members, own marks, the
-- guide's target and the way to the goal (WorldMap/Route).
-- Performance: a canvas is built once and kept, the zoom is a UIScale, panning moves one frame (the marks hang on it).
-- The marks are laid out when the map rests, at most every LAYOUT_EVERY seconds while it moves, out of a pool; per
-- frame only the player, party, quest and guide markers move.
-- Owner 2026-10-20 "Mapa": the filter panel (Panels.filters: a chip per category with its count, All / None,
-- collapsible). The hidden categories are saved on the account (setting `mapHide`, sent a moment after the last change).
-- Audit R01 (owner 2026-12-15): P7 party members and the quest goal outside the view get an arrow on the view's
-- edge with the distance, on another map a chip "→ map" (WorldMap/Edges). P8 a "Mark" button next to the zoom: the
-- next tap on the map opens the picker of named marks (Data/MapMarks); a mark's name shows on hover. P4 phone (touch
-- when the window opens): the map fills the window, the map list and search are a drawer behind icons at the top,
-- the filters open from a top icon, zoom + − ◎ and the mark button sit small on the right.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local AreaAdvice = require(ReplicatedStorage.Shared.Logic.AreaAdvice)
local Areas = require(ReplicatedStorage.Shared.Data.Areas)
local Atlas = require(script.Atlas)
local ArtIcon = require(script.Parent.Parent.Components.ArtIcon)
local Bosses = require(ReplicatedStorage.Shared.Data.Bosses)
local Canvas = require(script.Canvas)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Config = require(ReplicatedStorage.Shared.Config)
local Cards = require(script.Cards)
local DetailCard = require(script.DetailCard)
local Edges = require(script.Edges)
local Device = require(script.Parent.Parent.Device)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Gestures = require(script.Gestures)
local GroundMenu = require(script.GroundMenu)
local IconState = require(script.Parent.Parent.IconState)
local Lands = require(ReplicatedStorage.Shared.Data.Lands)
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
local Route = require(script.Route)
local Scale = require(script.Parent.Parent.Scale)
local Section = require(script.Parent.Parent.Components.Section)
local Search = require(script.Search)
local Sounds = require(script.Parent.Parent.Sounds)
local State = require(script.Parent.Parent.State)
local Text = require(script.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Theme)
local TouchPad = require(script.Parent.Parent.Components.TouchPad)
local TextMeasure = require(script.Parent.Parent.TextMeasure)
local Toast = require(script.Parent.Parent.Components.Toast)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local Tooltip = require(script.Parent.Parent.Components.Tooltip)
local UiArtState = require(script.Parent.Parent.UiArtState)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local World = require(script.World)
local WorldAtlas = require(ReplicatedStorage.Shared.Logic.WorldAtlas)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldMapView = require(ReplicatedStorage.Shared.Logic.WorldMapView)

local Children, OnEvent = Fusion.Children, Fusion.OnEvent

type Scope = Fusion.Scope<typeof(Fusion)>

local LIST_WIDTH = 230
local LEGEND_WIDTH = Panels.LEGEND_WIDTH
local WHEEL = 1.25 -- one wheel notch zooms this many times
local BUTTON = 1.6 -- + and −
local EASE = 14 -- how fast the zoom reaches the wheel's goal (per second)
local LAYOUT_REST = 0.1 -- seconds after the last move before the marks are laid out
local LAYOUT_EVERY = 0.3 -- and at most this often while the map moves
local CLOSE = 0.9 -- pixels per stud of "Nearby"
local STEPS = { 0.3, WorldMapView.OPEN, 0.55, CLOSE } -- the zoom steps others ask for (NavTarget.MapFocus.zoom)
local WALKED = 24 -- pixels the character moves on screen before the marks make room for it again
local LIVE_REFRESH = 2 -- seconds between refreshes of live cards (party, timers)
local SAVE_DELAY = 1.5 -- seconds after the last filter change before the setting is sent
local MENU_SIZE = Vector2.new(200, 300) -- about the ground menu's size with the picker (unscaled px), kept in the view
local MENU_SHORT = 160 -- its height without the picker
local SIDE = 40 -- phone: the small zoom / mark buttons on the right
local WORLD = WorldMapView.WORLD
local ROW = 44 -- S3, PC: the row of region buttons over the map
local PANELS = { Levels = true, TopIcons = true, SideButtons = true, Bands = true, Filters = true, Card = true } -- over the view
local GUIDE_COLOR = Theme.tint(UiPalette.map.guide)
local SEA = Theme.tint(UiPalette.map.sea)
local JUMPS = { "city", "meadows", "coast", "duskwood", "ashen", "frostpeak" } -- S3: the region buttons, by level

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

-- The canvas that shows a map: the one world's for an open map, a map's own for a cave or a dungeon.
local function canvasOf(id: string): string
	return if WorldLayout.isOpen(id) then WORLD else id
end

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
	local selected = scope:Value(canvasOf(Fusion.peek(mapId) or "city")) -- the shown canvas: WORLD or a cave's map id
	local regionNow = scope:Value(Fusion.peek(mapId) or "city") -- the land in the middle of the world's view
	local tierNow = scope:Value(2) -- its closeness (Logic/WorldAtlas.tierAt)
	local zoom = WorldMapView.OPEN -- the canvas's scale now: on the world, screen pixels per stud
	local center = Vector2.zero -- canvas pixel in the view's middle
	-- the wheel's zoom on its way: where it goes and the pointer it keeps in place (pixels from the view's middle)
	local zoomGoal, zoomPointer = zoom, Vector2.zero
	local layoutDue = true -- the marks have to be laid out again
	local lastMove, lastLayout = -math.huge, -math.huge
	local settleAt = math.huge -- one more layout once the names' true widths are in (UI/TextMeasure)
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
		return if not phone and use(selected) == WORLD and use(legendOpen) then LEGEND_WIDTH + 20 else 0
	end)
	local viewBottom = scope:Computed(function(use): number
		return if not phone and use(filterOpen) then use(filterHeight) + 10 else 0
	end)
	local labels = scope:Value(false) -- the Labels switch (names under the symbols where they fit), off by default
	local staticCounts = scope:Value({} :: { [string]: number }) -- symbols per category on the shown map (Canvas)
	local partyState = State.Value({ "party" })
	local worldEvent = State.Value({ "worldEvent" })

	local current: Canvas.Cached? = nil
	local world: World.World? = nil -- while the one world is shown
	local shownMarks: { WorldAtlas.Mark } = {} -- its marks for this character (WorldMap/Atlas)
	local stack: { Selection } = {}
	local gestures: Gestures.Api
	local hoverEntry: Selection? = nil
	local route: Route.Api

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
		BackgroundColor3 = scope:Computed(function(use): Color3
			return if use(selected) == WORLD then SEA else Theme.Paper.Sunken
		end),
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

	-- The view's size in unscaled pixels (the window's UIScale taken out).
	local function viewSize(): Vector2
		return view.AbsoluteSize / math.max(0.1, Fusion.peek(Scale.Value))
	end

	-- The player on the shown canvas, nil while it does not show their map.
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

	-- What a symbol of a cave's or dungeon's canvas selects.
	local function selectionOf(mapOf: string, icon: Canvas.Icon): Selection
		if icon.kind == "node" then
			return { kind = "node", id = icon.id, extra = { map = mapOf, x = icon.x, z = icon.z } }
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

	-- The view ------------------------------------------------------------------------------------------------
	local function zoomLimits(): (number, number)
		if world then
			local size = viewSize()
			return WorldMapView.farthest(size.X, size.Y, phone), WorldMapView.CLOSEST
		end
		return Canvas.ZOOMS[1], Canvas.ZOOMS[#Canvas.ZOOMS]
	end

	-- Puts the canvas where `center` and `zoom` say.
	local drawnZoom = 0
	local function place()
		if not current then
			return
		end
		local size = viewSize()
		if zoom ~= drawnZoom then
			drawnZoom = zoom
			uiScale.Scale = zoom
			overlay.setZoom(zoom)
			Canvas.setZoom(current, zoom)
			if world then
				world.marks.setZoom(zoom)
			end
			placeRing()
		end
		current.canvas.Position = UDim2.fromOffset(size.X / 2 - center.X * zoom, size.Y / 2 - center.Y * zoom)
	end

	-- Moves the view's middle to a canvas pixel at a zoom, both kept in their limits.
	local function setView(at: Vector2, nextZoom: number)
		if not current then
			return
		end
		local near, far = zoomLimits()
		zoom = math.clamp(nextZoom, near, math.max(near, far))
		local size = viewSize()
		local canvas = current.canvas.Size
		local w, h = canvas.X.Offset, canvas.Y.Offset
		local x, y = WorldMapView.clampMiddle(
			at.X,
			at.Y,
			zoom,
			math.max(size.X, 1),
			math.max(size.Y, 1),
			{ x0 = 0, z0 = 0, x1 = w, z1 = h, cx = w / 2, cz = h / 2, w = w, h = h }
		)
		center = Vector2.new(x, y)
		lastMove = os.clock()
		layoutDue = true
		place()
	end

	-- The same at once and for good: whatever zoom was on its way stops.
	local function jumpView(at: Vector2, nextZoom: number)
		setView(at, nextZoom)
		zoomGoal = zoom
	end

	-- What the marks show for the character now.
	local function atlasContext(): Atlas.Context
		local target = Fusion.peek(QuestTrack.Target)
		local tracked = target ~= nil and Fusion.peek(QuestTrack.Tracked) == true
		return {
			level = Fusion.peek(level) or 1,
			hidden = Fusion.peek(hidden),
			onlyRecommended = Fusion.peek(onlyRecommended),
			profiles = Fusion.peek(showProfiles),
			goal = if tracked
					and target
					and target.x
					and target.z
				then { map = target.map, x = target.x, z = target.z }
				else nil,
			bossLive = WorldBoss.markerLive(WorldBoss.markerOf(State.Get({ "worldBoss" }), Clock.now())),
		}
	end

	-- Places on screen the marks keep off: the live markers and the quest zone's caption.
	local function takenBoxes(size: Vector2): { { x0: number, y0: number, x1: number, y1: number } }
		local out = {}
		for _, block in overlay.blocks() do
			local p = (block.at - center) * zoom + size / 2
			table.insert(out, {
				x0 = p.X - block.w / 2,
				y0 = p.Y - block.h / 2,
				x1 = p.X + block.w / 2,
				y1 = p.Y + block.h / 2,
			})
		end
		local at, said = nil :: Vector2?, nil :: string?
		if current then
			at, said = Canvas.zoneCaption(current)
		end
		if at and said then
			local p = (at - center) * zoom + size / 2
			local half = TextMeasure.width(Fusion.peek :: any, said, Theme.Fonts.BodyBold, Theme.TextSize.Body) / 2 + 4
			table.insert(out, { x0 = p.X - half, y0 = p.Y - 4 * zoom - 22, x1 = p.X + half, y1 = p.Y })
		end
		return out
	end

	-- The window's own buttons and panels over the view (in it, or beside it in the window): no name goes under them.
	local function panelBoxes(): { WorldAtlas.Box }
		local out: { WorldAtlas.Box } = {}
		local s = math.max(0.1, Fusion.peek(Scale.Value))
		for _, parent in { view, view.Parent } :: { any } do
			for _, part in parent:GetChildren() do
				if part:IsA("GuiObject") and part ~= view and PANELS[part.Name] and part.Visible then
					local at, size = (part.AbsolutePosition - view.AbsolutePosition) / s, part.AbsoluteSize / s
					table.insert(out, { x0 = at.X, y0 = at.Y, x1 = at.X + size.X, y1 = at.Y + size.Y })
				end
			end
		end
		return out
	end

	-- Lays out what the shown canvas has at this zoom.
	local function applyLayout()
		layoutDue = false
		lastLayout = os.clock()
		if not current then
			return
		end
		if not world then
			Canvas.applyLayout(current, zoom, Fusion.peek(hidden), Fusion.peek(touch), Fusion.peek(labels))
			placeRing()
			return
		end
		local size = viewSize()
		if size.X < 1 or size.Y < 1 then
			return
		end
		local x, z = Canvas.worldOf(current, center)
		local bounds = { x = x or 0, z = z or 0, scale = zoom, w = size.X, h = size.Y }
		local ctx = atlasContext()
		local tier = WorldAtlas.tierAt(zoom)
		local shown = WorldAtlas.layout(shownMarks, {
			scale = zoom,
			x = bounds.x,
			z = bounds.z,
			w = size.X,
			h = size.Y,
			level = ctx.level,
			panels = panelBoxes(),
			width = function(text: string, textSize: number): number
				return TextMeasure.width(Fusion.peek :: any, text, Theme.Fonts.Display, textSize)
			end,
		}, Atlas.nameOf, takenBoxes(size))
		world.marks.show(shown, {
			scale = zoom,
			x = bounds.x,
			z = bounds.z,
			w = size.X,
			h = size.Y,
		}, function(mark, more)
			return Atlas.look(mark, more, ctx, tier == 1)
		end, Fusion.peek(touch) == true)
		world.ground.update(bounds)
		world.tint(shownMarks, ctx.level, Fusion.peek(highlight), zoom)
		local guided = Fusion.peek(NavTarget.Target) ~= nil
		world.route(route.lines(), if guided then GUIDE_COLOR else Theme.Mark.Story, bounds)
		tierNow:set(tier)
		regionNow:set(WorldMapView.regionAt(bounds.x, bounds.z))
		placeRing()
	end

	-- The character's marks changed (places found, filters, quests, language): built again, then laid out.
	local function refreshAtlas()
		if world then
			local list, counted = Atlas.list(atlasContext())
			shownMarks = list
			staticCounts:set(counted)
			settleAt = os.clock() + 0.5
		end
		layoutDue = true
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
		if not current or entry.kind == "party" or entry.kind == "mark" then
			return nil -- party members and own marks: the ring follows the live marker (Overlay.step)
		end
		if world then
			return (world.marks.pixelOf(Atlas.keyOf(entry)))
		end
		if entry.kind == "node" and type(entry.extra) == "table" and entry.extra.map == current.mapId then
			return Canvas.toPixel(current, entry.extra.x, entry.extra.z)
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

	-- Shows the canvas of a map.
	local function showMap(map: string)
		local canvasId = canvasOf(map)
		if Fusion.peek(selected) ~= canvasId then
			selected:set(canvasId)
		end
	end

	-- Puts a point of a map in the middle, at least as close as `step` (nil: as close as now).
	local function centerOn(map: string, x: number, z: number, step: number?)
		showMap(map)
		local at = if current then Canvas.project(current, map, x, z) else nil
		if at then
			local want = if not step
				then zoom
				elseif world then STEPS[math.clamp(step, 1, #STEPS)]
				else Canvas.step(step)
			jumpView(at, math.max(zoom, want))
		end
	end

	-- A piece of the world (studs) in the whole view, a little room round it.
	local function showGround(x0: number, z0: number, x1: number, z1: number)
		showMap("city")
		if current then
			local size = viewSize()
			local fit = WorldMapView.fit((x1 - x0) * 1.08, (z1 - z0) * 1.08, size.X, size.Y)
			jumpView(Canvas.worldPixel(current, (x0 + x1) / 2, (z0 + z1) / 2), math.max(fit, WorldAtlas.TIERS[2]))
		end
	end

	local function jumpTo(id: string)
		local region = WorldMapView.region(id)
		if region then
			local half = region.side / 2
			showGround(region.cx - half, region.cz - half, region.cx + half, region.cz + half)
		else
			showMap(id)
		end
	end

	-- Zooms `factor` times closer, keeping what is under the pointer (`at`: pixels from the view's middle) in place.
	local function zoomBy(factor: number, at: Vector2?)
		local near, far = zoomLimits()
		zoomGoal = math.clamp(zoomGoal * factor, near, math.max(near, far))
		zoomPointer = at or Vector2.zero
		overlay.hideHint()
	end

	-- A screen position as pixels from the view's middle.
	local function fromMiddle(position: Vector2): Vector2
		return (position - view.AbsolutePosition) / math.max(0.1, Fusion.peek(Scale.Value)) - viewSize() / 2
	end

	-- The level buttons.
	local function showWorld()
		showMap("city")
		if current then
			local size = current.canvas.Size
			jumpView(if phone then center else Vector2.new(size.X.Offset / 2, size.Y.Offset / 2), 0)
		end
	end
	-- The hunting grounds for the character's level, with the character when it is near enough.
	local function showMine()
		showMap("city")
		local me = if current then myPixel() else nil
		local x, z = nil, nil
		if current and me then
			x, z = Canvas.worldOf(current, me)
		end
		local size = viewSize()
		local r = WorldAtlas.goodGround(Fusion.peek(level) or 1, x, z, size.X, size.Y)
		if r then
			showGround(r[1], r[2], r[3], r[4])
		end
	end
	local function showNearby()
		if not world and Fusion.peek(selected) ~= canvasOf(Fusion.peek(mapId) or "city") then
			showMap("city")
		end
		jumpView(myPixel() or center, if world then CLOSE else Canvas.step(3))
	end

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
			showMap = jumpTo,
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

	local menuScale = scope:Value(1)
	local menu = GroundMenu.new(scope, {
		Touch = touch,
		Scale = menuScale,
		OnWalk = function(point)
			local target = pointTarget(point)
			if target then
				context().walk(target)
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
		local mapOf, x, z = current.mapId, 0, 0
		if world then
			-- a point of the world belongs to the land under it: the sea and the mountains between are no place
			local wx, wz = Canvas.worldOf(current, pixel)
			if not wx or not wz then
				return
			end
			local land = Lands.at(wx, wz)
			local region = WorldMapView.region(if land then land.map else WorldMapView.regionAt(wx, wz))
			if not region then
				return
			end
			mapOf, x, z = region.id, wx - region.cx, wz - region.cz
			if not land and (math.abs(x) > region.hx or math.abs(z) > region.hz) then
				return
			end
		else
			x, z = MapSketch.fromPixel(current.sketch, current.scale, pixel)
			local map = Maps.get(mapOf)
			if not map or math.abs(x) > map.size.x / 2 or math.abs(z) > map.size.z / 2 then
				return
			end
		end
		local half = viewSize() / (2 * zoom)
		local c = center
		local size = Vector2.new(MENU_SIZE.X, if marksOnly then MENU_SIZE.Y else MENU_SHORT) / zoom
		local at = Vector2.new(
			math.clamp(pixel.X, c.X - half.X, math.max(c.X - half.X, c.X + half.X - size.X)),
			math.clamp(pixel.Y, c.Y - half.Y, math.max(c.Y - half.Y, c.Y + half.Y - size.Y))
		)
		menuScale:set(1 / zoom)
		menu.open(at, { map = mapOf, x = x, z = z }, zoom, marksOnly)
		overlay.hideHint()
		Sounds.play("click")
	end

	-- Hover hint (PC) -------------------------------------------------------------------------------------------
	-- Several symbols in one: how many, the names of the first three, "Click to zoom in".
	local function clusterHint(names: { string }): (string, string?)
		local first = table.move(names, 1, math.min(3, #names), 1, {})
		if #names > 3 then
			table.insert(first, "…")
		end
		return Text.now("worldmap.cluster.title", { count = #names }),
			`{table.concat(first, ", ")}\n{Text.now("worldmap.cluster.hint")}`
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
		local index = 1
		for i, step in Canvas.ZOOMS do
			if step <= zoom + 1e-3 then
				index = i
			end
		end
		index = MapMarkers.splitZoom(points, Canvas.ZOOMS, index, hitSize())
		jumpView(Vector2.new(cluster.x, cluster.y), Canvas.ZOOMS[index])
	end

	-- A click on an NPC with others folded into it: closer, and at the closest zoom one after another.
	local groupTurn = 0
	local function openGroup(entry: WorldAtlas.Shown)
		local list = { entry.mark, table.unpack(entry.more or {}) }
		if zoomGoal < WorldMapView.CLOSEST * 0.95 then
			local at = if current then Canvas.worldPixel(current, entry.mark.x, entry.mark.z) else nil
			if at then
				jumpView(at, zoom * BUTTON)
			end
			return
		end
		groupTurn = groupTurn % #list + 1
		local pick = Atlas.selection(list[groupTurn])
		selectCard(pick.kind, pick.id, pick.extra)
	end
	local function showHint(entry: Selection?, pixel: Vector2?)
		hoverEntry = entry
		if not entry or not pixel or Fusion.peek(touch) then
			overlay.hideHint()
			return
		end
		local title, sub
		if entry.kind == "cluster" then
			local names = {}
			for _, icon in (entry.extra :: Canvas.Cluster).members do
				table.insert(names, if icon.name ~= "" then icon.name else icon.id)
			end
			title, sub = clusterHint(names)
		elseif entry.kind == "group" then
			local group = entry.extra :: WorldAtlas.Shown
			local names = { (Atlas.nameOf(group.mark)) }
			for _, mark in (group.more or {}) :: { WorldAtlas.Mark } do
				table.insert(names, (Atlas.nameOf(mark)))
			end
			title, sub = clusterHint(names)
		elseif entry.kind == "place" then
			title, sub = Atlas.nameOf(entry.extra :: any)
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
		overlay.showHint(title, sub, pixel, zoom)
	end

	-- Gestures (drag, zoom, taps, double tap / long press -> ground menu).
	local pinchZoom, pinchAt = zoom, Vector2.zero -- the zoom at the pinch's start and the canvas pixel it holds
	gestures = Gestures.new(scope, {
		View = view,
		Canvas = function(): Canvas.Cached?
			return current
		end,
		Pan = function(delta: Vector2)
			overlay.hideHint()
			jumpView(center - delta, zoom)
		end,
		Zoom = function(notches: number, at: Vector2)
			hideMenu()
			zoomBy(WHEEL ^ notches, fromMiddle(at))
		end,
		PinchStart = function(at: Vector2)
			hideMenu()
			pinchZoom = zoom
			pinchAt = center + fromMiddle(at) / zoom
		end,
		PinchSet = function(factor: number, at: Vector2)
			local near, far = zoomLimits()
			local want = math.clamp(pinchZoom * factor, near, math.max(near, far))
			jumpView(pinchAt - fromMiddle(at) / want, want)
		end,
		Select = function(entry: Selection)
			hideMenu()
			Sounds.play("click")
			if entry.kind == "place" then
				-- a land's name, the city's crown: that ground from closer by
				overlay.hideHint()
				local rect = (entry.extra :: WorldAtlas.Mark).rect
				if rect then
					showGround(rect[1], rect[2], rect[3], rect[4])
				else
					jumpTo((entry.extra :: WorldAtlas.Mark).map)
				end
				return
			elseif entry.kind == "cluster" then
				overlay.hideHint()
				openCluster(entry.extra :: any)
				return
			elseif entry.kind == "group" then
				overlay.hideHint()
				openGroup(entry.extra :: any)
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

	-- One set of connections for the symbols of the shown map.
	local connections: { RBXScriptConnection } = {}
	local wiredCanvas: Canvas.Cached? = nil
	local wiredWorld: World.World? = nil
	local function unwire()
		for _, connection in connections do
			connection:Disconnect()
		end
		table.clear(connections)
		if wiredCanvas then
			wiredCanvas.onCluster = nil
			wiredCanvas = nil
		end
		if wiredWorld then
			wiredWorld.marks.on = nil
			wiredWorld = nil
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
		-- The marks of the one world are pooled: which one a symbol stands for is told at the event.
		local shownWorld = world
		if shownWorld then
			wiredWorld = shownWorld
			local hoverKey: string? = nil
			shownWorld.marks.on = function(event, entry, input)
				local key = entry.mark.key
				local picked: Selection = if entry.more
					then { kind = "group", id = key, extra = entry }
					else Atlas.selection(entry.mark)
				if event == "tap" and input then
					gestures.buttonTap(input, picked)
				elseif event == "enter" then
					hoverKey = key
					showHint(picked, (shownWorld.marks.pixelOf(key)))
				elseif event == "leave" and hoverKey == key then
					hoverKey = nil
					showHint(nil, nil)
				end
			end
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
		layoutDue = true -- the lands' names step off its caption
	end

	-- The way to the guide's target, else to the led quest's goal.
	local function followRoute()
		local target = Fusion.peek(NavTarget.Target)
		local to: Route.Place? = nil
		if target then
			to = { map = target.map, x = target.x, z = target.z }
		elseif not Fusion.peek(hidden).objective then
			to = atlasContext().goal
		end
		local here = Maps.get(Fusion.peek(mapId) or "")
		local position = myPosition()
		local from: Route.Place? = if here and position
			then { map = here.id, x = position.X - here.offset.x, z = position.Z - here.offset.z }
			else nil
		route.follow(from, if world then to else nil, Fusion.peek(level) or 1)
	end
	route = Route.new(scope :: any, function()
		layoutDue = true
	end)

	local function show(id: string)
		if current then
			current.canvas.Parent = nil
		end
		hideMenu()
		showHint(nil, nil)
		world = if id == WORLD then World.get() else nil
		current = if world then world.cached else Canvas.get(id)
		emptyLabel.Visible = current == nil
		if not current then
			unwire()
			return
		end
		local cached = current
		if world then
			-- S22: the recommended ground of the land the character is in is outlined
			local here = Fusion.peek(mapId) or ""
			local best = if Areas.byMap[here] then AreaAdvice.best(Fusion.peek(level) or 1, here) else nil
			highlight:set(if best then best.id else nil)
			refreshAtlas()
		else
			Canvas.applyMarks(cached, Fusion.peek(NpcMarkState.Marks))
			applyNames(cached)
			staticCounts:set(Canvas.counts(cached))
		end
		applyZone(cached)
		uiScale.Parent = cached.canvas
		dynamic.Parent = cached.canvas
		cached.canvas.Parent = holder
		drawnZoom = 0 -- the new canvas's symbols take the zoom
		local size = cached.canvas.Size
		local middle = if world
			then Canvas.worldPixel(cached, 0, 0) -- the city
			else Vector2.new(size.X.Offset / 2, size.Y.Offset / 2)
		local me = myPixel()
		local best = if world then WorldAtlas.best(Fusion.peek(level) or 1) else nil
		local r = if best then best.rect else nil
		local at, near = me or middle, if world then WorldMapView.OPEN else Canvas.step(1)
		if r then
			-- owner 2026-12-29: it opens with the character and the hunting ground to go to in one view, when they fit
			local a, b = Canvas.worldPixel(cached, r[1], r[2]), Canvas.worldPixel(cached, r[3], r[4])
			local from, to = at:Min(a), at:Max(b)
			local screen = viewSize()
			local fit = WorldMapView.fit((to.X - from.X) * 1.15, (to.Y - from.Y) * 1.15, screen.X, screen.Y)
			if fit >= WorldAtlas.TIERS[2] then
				at, near = (from + to) / 2, math.min(near, fit)
			end
		end
		jumpView(at, near)
		refreshMarks()
		followRoute()
		wire()
		applyLayout() -- also the ring: the pinned card stays, but its ring belongs to the old map
	end

	scope:Observer(selected):onBind(function()
		drawerOpen:set(false)
		markMode:set(false)
		show(Fusion.peek(selected))
	end)
	local function relayout()
		layoutDue = true
	end
	scope:Observer(touch):onChange(relayout)
	scope:Observer(labels):onChange(relayout)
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
		refreshAtlas()
		refreshMarks()
		followRoute()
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
	for _, value in
		{
			level,
			onlyRecommended,
			showProfiles,
			UiArtState.Loaded,
			IconState.Mode,
			State.Value({ "character", "foundPlaces" }),
			State.Value({ "character", "quests" }), -- a wagon quest handed in opens its outpost
		} :: { any }
	do
		scope:Observer(value):onChange(refreshAtlas)
	end
	scope:Observer(highlight):onChange(relayout)
	for _, value in { QuestTrack.Target, QuestTrack.Tracked, NavTarget.Target, mapId } :: { any } do
		scope:Observer(value):onChange(function()
			refreshAtlas()
			followRoute()
		end)
	end
	scope:Observer(Text.Lang):onChange(function()
		refreshAtlas()
		if current then
			applyNames(current)
		end
		if #stack > 0 then
			renderCard(true)
		end
	end)
	scope:Observer(NpcMarkState.Kinds):onChange(function() -- R01 znaczniki: kinds change with the marks (and alone)
		if current and not world then
			Canvas.applyMarks(current, Fusion.peek(NpcMarkState.Marks))
			staticCounts:set(Canvas.counts(current))
		end
		refreshAtlas()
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
	table.insert(
		scope,
		view:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
			jumpView(center, zoom) -- the limits follow the size
		end)
	)

	-- The map the list opens on: the land in the middle of the view, or the cave shown.
	local listed = scope:Computed(function(use): string
		local id = use(selected)
		return if id == WORLD then use(regionNow) else id
	end)

	-- Area rows in the list: zoom in on the area, outline it and open its card.
	local function focusArea(area: Areas.Area)
		drawerOpen:set(false)
		local map = Fusion.peek(listed)
		local cx, cz = AreaAdvice.centre(area)
		centerOn(map, cx, cz, 3)
		highlight:set(area.id)
		selectCard("area", area.id, { map = map })
	end

	-- Requests from outside (minimap click, search, the HUD): centre / open a card.
	local function applyFocus(focus: NavTarget.Focus?)
		if not focus then
			return
		end
		NavTarget.MapFocus:set(nil)
		local map = focus.map or Fusion.peek(mapId) or "city"
		showMap(map)
		local at = if current and focus.x and focus.z then Canvas.project(current, map, focus.x, focus.z) else nil
		if not at and map == Fusion.peek(mapId) then
			at = myPixel()
		end
		if at then
			local step = focus.zoom
			local want = if not step
				then zoom
				elseif world then STEPS[math.clamp(step, 1, #STEPS)]
				else Canvas.step(step)
			jumpView(at, if step == 0 then 0 else want) -- 0: the whole world
		elseif not focus.x then
			jumpTo(map)
		end
		if focus.card then
			selectCard(focus.card.kind, focus.card.id, (focus.card :: any).extra)
		end
	end
	applyFocus(Fusion.peek(NavTarget.MapFocus))
	-- deferred: it clears the request, which inside the observer would run the observer again (Fusion's infinite loop)
	local open = true
	table.insert(scope, function()
		open = false
	end)
	scope:Observer(NavTarget.MapFocus):onChange(function()
		task.defer(function()
			if open then
				applyFocus(Fusion.peek(NavTarget.MapFocus))
			end
		end)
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
		local canvasId = use(selected)
		local party = use(partyState)
		if type(party) == "table" and type(party.members) == "table" then
			for _, member in party.members do
				if member.id ~= Players.LocalPlayer.UserId and canvasOf(member.map or "") == canvasId then
					out.party = (out.party or 0) + 1
				end
			end
		end
		local marks = use(marksState)
		if type(marks) == "table" then
			for _, mark in marks do
				if type(mark) == "table" and canvasOf(mark.map) == canvasId then
					out.mark = (out.mark or 0) + 1
				end
			end
		end
		local target = use(QuestTrack.Target)
		if target and canvasOf(target.map) == canvasId and target.x and use(QuestTrack.Tracked) == true then
			out.objective = 1
		end
		local event = use(worldEvent)
		if type(event) == "table" and canvasOf(event.map) == canvasId then
			out.event = 1
		end
		return out
	end)

	local function zoomStep(delta: number)
		zoomBy(BUTTON ^ delta)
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
	local bossWasLive = atlasContext().bossLive
	local laidAt = Vector2.zero -- the character's canvas pixel at the last layout
	table.insert(
		scope,
		RunService.RenderStepped:Connect(function(dt)
			if not current then
				return
			end
			-- the wheel's zoom on its way
			if math.abs(math.log(zoomGoal / zoom)) > 1e-3 then
				local part = 1 - math.exp(-EASE * dt)
				local next = zoom * math.exp(math.log(zoomGoal / zoom) * part)
				if math.abs(math.log(zoomGoal / next)) < 4e-3 then
					next = zoomGoal
				end
				local x, y = WorldMapView.zoomAt(center.X, center.Y, zoom, next, zoomPointer.X, zoomPointer.Y)
				setView(Vector2.new(x, y), next)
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
			edges.step(edgeTargets(current), center, zoom, viewSize())
			local now = os.clock()
			if now >= settleAt or (me and (me - laidAt).Magnitude * zoom > WALKED) then
				settleAt = math.huge
				layoutDue = true
			end
			if layoutDue and (now - lastMove >= LAYOUT_REST or now - lastLayout >= LAYOUT_EVERY) then
				laidAt = me or laidAt
				applyLayout()
			end
			liveClock += dt
			if liveClock >= LIVE_REFRESH then
				liveClock = 0
				followRoute()
				local live = atlasContext().bossLive
				if live ~= bossWasLive then
					bossWasLive = live
					refreshAtlas()
				end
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
		LabelsSwitch = scope:Computed(function(use): boolean
			return use(selected) ~= WORLD
		end),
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
	else
		-- right of an open legend, as the map itself
		scope:Observer(viewLeft):onBind(function()
			filters.Position = UDim2.new(0, listWidth + 8 + Fusion.peek(viewLeft), 1, -56)
		end)
	end

	local function centreOnMe()
		showMap(Fusion.peek(mapId) or "city")
		local me = myPixel()
		if me then
			jumpView(me, zoom)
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
		Color = scope:Computed(function(use): Color3
			return if use(markMode) then Theme.Brass.Bright else Theme.Brass.Line
		end),
		Thickness = scope:Computed(function(use): number
			return if use(markMode) then Theme.Stroke.Normal else Theme.Stroke.Thin
		end),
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
				ScrollBarImageColor3 = Theme.Brass.Frame,
				Visible = scope:Computed(function(use): boolean
					return not use(search.active)
				end),
				[Children] = {
					scope:New("UIListLayout")({ SortOrder = Enum.SortOrder.LayoutOrder, Padding = UDim.new(0, 3) }),
					Panels.mapList(scope, {
						Selected = listed,
						OnMap = function(id: string)
							drawerOpen:set(false)
							jumpTo(id)
						end,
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

	-- S3: the level buttons (World / Region / Nearby) on the view's side; the active level is lit.
	-- UI review 2: they stand with + and −: in the bar under the map on PC, at the map's bottom left on a phone.
	local levels: Instance
	do
		local function levelButton(
			order: number,
			text: Fusion.UsedAs<string>,
			which: number?, -- lit at this closeness of the world (Logic/WorldAtlas.tierAt)
			onClick: () -> (),
			room: number?, -- wider by this much
			segment: boolean? -- a part of the switch: only the lit one has its own frame
		)
			local active = scope:Computed(function(use): boolean
				return which ~= nil and use(selected) == WORLD and use(tierNow) == which
			end)
			return scope:New("TextButton")({
				Name = `Level{order}`,
				LayoutOrder = order,
				Size = if phone
					then UDim2.fromOffset(100 + (room or 0), Theme.Size.MinTouch)
					else UDim2.fromOffset(88 + (room or 0), 34),
				BackgroundColor3 = scope:Computed(function(use): Color3
					return if use(active) then Theme.Iron.Raised else Theme.Iron.Surface
				end),
				BackgroundTransparency = scope:Computed(function(use): number
					return if segment and not use(active) then 1 else 0.08
				end),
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
						Color = scope:Computed(function(use): Color3
							return if use(active) then Theme.Brass.Bright else Theme.Brass.Line
						end),
						Thickness = scope:Computed(function(use): number
							return if use(active) then Theme.Stroke.Normal else Theme.Stroke.Thin
						end),
						Enabled = scope:Computed(function(use): boolean
							return not segment or use(active)
						end),
					}),
					scope:New("UIPadding")({ PaddingLeft = UDim.new(0, 10), PaddingRight = UDim.new(0, 10) }) :: any,
				} :: any,
			})
		end
		local steps: { { key: string, go: () -> () } } = {
			{ key = "worldmap.level.world", go = showWorld },
			{
				key = "worldmap.level.region",
				go = function()
					jumpTo(Fusion.peek(regionNow))
				end,
			},
			{ key = "worldmap.level.local", go = showNearby },
		}
		local buttons: { Instance } = {}
		if phone then
			-- UI review 2: one button that names the level shown; a tap goes to the next one (three covered the map)
			local function shownStep(use: Fusion.Use): number
				return if use(selected) == WORLD then math.clamp(use(tierNow), 1, #steps) else #steps
			end
			table.insert(
				buttons,
				levelButton(
					1,
					scope:Computed(function(use): string
						return `{Text.get(use, steps[shownStep(use)].key)} ›`
					end),
					nil,
					function()
						steps[shownStep(Fusion.peek) % #steps + 1].go()
					end
				)
			)
		else
			-- one gapless switch of the three closenesses
			local segments: { Instance } = {}
			for i, step in steps do
				table.insert(segments, levelButton(i, Text.T(scope, step.key), i, step.go, nil, true))
			end
			table.insert(
				buttons,
				scope:New("Frame")({
					Name = "Switch",
					LayoutOrder = 1,
					Size = UDim2.fromOffset(#steps * 88, 34),
					BackgroundColor3 = Theme.Iron.Surface,
					BackgroundTransparency = 0.08,
					ZIndex = 25,
					[Children] = {
						scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) :: any,
						scope:New("UIStroke")({
							ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
							Color = Theme.Brass.Line,
							Thickness = Theme.Stroke.Thin,
						}) :: any,
						scope:New("UIListLayout")({
							FillDirection = Enum.FillDirection.Horizontal,
							SortOrder = Enum.SortOrder.LayoutOrder,
						}) :: any,
						segments :: any,
					} :: any,
				})
			)
		end
		-- owner 2026-12-29: one press to where the character should hunt now
		table.insert(buttons, levelButton(#steps + 1, Text.T(scope, "worldmap.level.mine"), nil, showMine, 16))
		levels = scope:New("Frame")({
			Name = "Levels",
			LayoutOrder = 8,
			Parent = if phone then view else nil,
			-- a phone: the map's bottom left in one row (over the side buttons' column they covered marks), right of an
			-- open legend and gone under the open filters, which stand there
			AnchorPoint = if phone then Vector2.new(0, 1) else Vector2.zero,
			Position = if phone
				then scope:Computed(function(use): UDim2
					local shift = if use(selected) == WORLD and use(legendOpen) then LEGEND_WIDTH + 8 else 0
					return UDim2.new(0, 8 + shift, 1, -8)
				end)
				else UDim2.new(),
			Visible = if phone
				then scope:Computed(function(use): boolean
					return not use(filterOpen)
				end)
				else true,
			Size = UDim2.new(),
			AutomaticSize = Enum.AutomaticSize.XY,
			BackgroundTransparency = 1,
			ZIndex = 26,
			[Children] = {
				scope:New("UIListLayout")({
					FillDirection = Enum.FillDirection.Horizontal,
					SortOrder = Enum.SortOrder.LayoutOrder,
					Padding = UDim.new(0, if phone then 6 else 18),
				}),
				-- PC: apart from + and −
				scope:New("UIPadding")({ PaddingLeft = UDim.new(0, if phone then 0 else 12) }),
				buttons :: any,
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
						local name = Text.get(use, `worldmap.jump.{id}`)
						return if id == "city" then name else `{name} {map.minLevel}–{map.maxLevel}`
					end),
					scope:Computed(function(use): boolean
						return use(selected) == WORLD and use(regionNow) == id
					end),
					function()
						Sounds.play("click")
						drawerOpen:set(false)
						jumpTo(id)
					end
				)
			)
		end
		-- the jumps on the left, the search and the list of maps at the right end
		table.insert(
			buttons,
			scope:New("Frame")({
				Name = "Gap",
				LayoutOrder = #JUMPS + 1,
				Size = UDim2.fromOffset(0, 1),
				BackgroundTransparency = 1,
				[Children] = scope:New("UIFlexItem")({ FlexMode = Enum.UIFlexMode.Grow }),
			})
		)
		table.insert(
			buttons,
			rowButton(#JUMPS + 2, Text.T(scope, "worldmap.world.search"), false, function()
				toggleDrawer(true)
			end)
		)
		table.insert(
			buttons,
			rowButton(
				#JUMPS + 3,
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

	local onWorld = scope:Computed(function(use): boolean
		return use(selected) == WORLD
	end)
	if not phone then
		-- P8: the Mark button: its flag, the word in the tooltip (as on the phone)
		local markButton = scope:New("TextButton")({
			Name = "MarkButton",
			LayoutOrder = 10,
			Size = UDim2.fromOffset(34, 34),
			BackgroundColor3 = markOnColor,
			Text = "",
			[OnEvent("Activated")] = toggleMarkMode,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }) :: any,
				markStroke :: any,
				ArtIcon(scope, {
					Key = UiArt.mark("flag"),
					Glyph = "▲",
					GlyphColor = Theme.Paper.Text,
					AnchorPoint = Vector2.new(0.5, 0.5),
					Position = UDim2.fromScale(0.5, 0.5),
					Size = UDim2.fromScale(0.66, 0.66),
					ZIndex = 2,
				}) :: any,
			} :: any,
		})
		Tooltip.attach(scope, markButton :: GuiObject, Text.T(scope, "worldmap.mark.button"))
		local out: { any } = {
			left :: Instance,
			view,
			Panels.bands(scope, {
				Position = UDim2.fromOffset(listWidth + 10, 10 + rowHeight),
				Below = 10 + rowHeight + 54, -- the bar under the map stays free
				Visible = onWorld,
				Level = level,
				OnlyRecommended = onlyRecommended,
				ShowProfiles = showProfiles,
			}),
			filters,
			card.frame,
			Panels.bar(scope, {
				Position = UDim2.new(0, listWidth, 1, 0),
				Size = UDim2.new(1, -listWidth, 0, 40),
				ZoomBy = zoomStep,
				CentreOnMe = centreOnMe,
				Levels = levels,
				Mark = markButton,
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
		local function tapped()
			gestures.consume()
			onClick()
		end
		local button = scope:New("TextButton")({
			LayoutOrder = order,
			Size = UDim2.fromOffset(SIDE, SIDE),
			BackgroundColor3 = if order == 4 then markOnColor else Theme.Iron.Surface,
			BackgroundTransparency = 0.1,
			Text = text,
			FontFace = Theme.Fonts.BodyBold,
			TextSize = Theme.TextSize.Large,
			TextColor3 = Theme.Iron.Text,
			ZIndex = 26,
			[OnEvent("Activated")] = tapped,
			[Children] = {
				scope:New("UICorner")({ CornerRadius = Theme.Corner.Small }),
				-- the Mark button brings its own stroke
				(if order == 4
					then {}
					else scope:New("UIStroke")({
						ApplyStrokeMode = Enum.ApplyStrokeMode.Border,
						Thickness = Theme.Stroke.Thin,
						Color = Theme.Brass.Line,
					})) :: any,
				(extra or {}) :: any,
			},
		})
		TouchPad.attach(scope, button, tapped)
		return button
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
				zoomStep(1)
			end),
			side(2, "−", function()
				zoomStep(-1)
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
			Below = 16,
			Visible = onWorld,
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
	World.clearCache()
	Search.clearCache()
end

return setmetatable(WorldMap, {
	__call = function(_, scope: Scope, close: (() -> ())?): Fusion.Child
		return WorldMapWindow(scope, close)
	end,
}) :: any
