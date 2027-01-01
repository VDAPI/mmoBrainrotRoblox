--!strict
-- Moving layer of the world map (S20, S25), parented into the shown map's canvas: the player arrow, the quest
-- star, the guide target, party members and own marks (buttons, clickable), the pulsing gold ring of the
-- selection and the hover hint. Everything is created once per window; per frame only positions change
-- (`step`). Hit areas keep Canvas.HIT pixels at every zoom and the hint is counter-scaled. S101: the world event's
-- glyph (a label, not a button) with its time to the start / end under it. S101b: a target with a `place` (the hint
-- of a dialogue answer) shows the place's name under the star.
-- S119: player, quest, guide, party and own marks get the owner's silhouettes (UiArtState.decorate) once loaded.
-- S149b: the world boss over its barrow (the barrow is a mark of the world's map, WorldMap/Atlas): the countdown while
-- it wakes, a pulsing ring and an HP bar while it fights, a cross for the marker's linger after the kill or the leave.
-- Owner 2026-12-25: `blocks` tells the marks' layout which places on screen these markers take.
-- S159w: the wandering merchant's caravan on its spot with the time he stays, faded with "in 4:12" before he comes.
-- Owner 2026-10-20 "Mapa": every marker keeps one screen size at every zoom (a UIScale of 1 / zoom, offsets under a
-- marker divided by the zoom); party members, own marks, the quest target and the world event sit on the same dark
-- ringed plates as the Canvas symbols, and their filter chips (Logic/MapMarkers "party", "mark", "objective",
-- "event") hide them. The hint is bigger (body text).
-- 2026-12-15 pvp_list_gonczy (audit pvp_strefy P3 / P7): players of the state branch `pvpMarks` (BountyService) on the
-- shown map: a wanted player's skull with "name · ◉ reward" under it, a foe remembered from the death card ❖ and name.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Canvas = require(script.Parent.Canvas)
local MapMarkers = require(ReplicatedStorage.Shared.Logic.MapMarkers)
local Clock = require(ReplicatedStorage.Shared.Util.Clock)
local Fusion = require(ReplicatedStorage.Packages.Fusion)
local MapSymbol = require(script.Parent.Parent.Parent.MapSymbol)
local MapMarks = require(ReplicatedStorage.Shared.Data.MapMarks)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local NavTarget = require(script.Parent.Parent.Parent.NavTarget)
local QuestTrack = require(script.Parent.Parent.Parent.QuestTrack)
local State = require(script.Parent.Parent.Parent.State)
local Text = require(script.Parent.Parent.Parent.Text)
local Theme = require(script.Parent.Parent.Parent.Theme)
local Time = require(ReplicatedStorage.Shared.Logic.Time)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WanderingMerchant = require(ReplicatedStorage.Shared.Logic.WanderingMerchant)
local WorldBoss = require(ReplicatedStorage.Shared.Logic.WorldBoss)
local WorldEvents = require(ReplicatedStorage.Shared.Logic.WorldEvents)

type Scope = Fusion.Scope<typeof(Fusion)>

local Overlay = {}

local PARTY = 4
local MARKS = 8
local PLAYER_PLATE = 34
local MARKER_PLATE = 30 -- party, own marks, quest target, world event
local MARKER_ART = 18
local PVP_MARKS = 4 -- P3 / P7: wanted players and remembered foes
local PVP_WANTED = Theme.tint(UiPalette.zone.red)
local PVP_FOE = Theme.tint(UiPalette.zone.yellow)
local PVP_WANTED_ART = UiArt.mark("skull")
local PVP_FOE_ART = UiArt.hudIcon("target")
local STROKE = 0.25 -- the glyphs' stroke (label)

-- UIScales of every marker of the open window (1 / zoom keeps them one size on screen).
type Scales = { UIScale }

local function counter(scales: Scales, object: GuiObject)
	local scale = Instance.new("UIScale")
	scale.Parent = object
	table.insert(scales, scale)
end

local function label(parent: Instance, text: string, color: Color3, size: number, z: number): TextLabel
	local l = Instance.new("TextLabel")
	l.AnchorPoint = Vector2.new(0.5, 0.5)
	l.Size = UDim2.fromOffset(size + 10, size + 6)
	l.BackgroundTransparency = 1
	l.Text = text
	l.TextSize = size
	l.FontFace = Theme.Fonts.BodyBold
	l.TextColor3 = color
	l.TextStrokeTransparency = STROKE
	l.ZIndex = z
	l.Parent = parent
	return l
end

-- A clickable marker (party member, own mark): a transparent hit button with a ringed plate and the glyph.
local function marker(
	scales: Scales,
	parent: Instance,
	text: string,
	color: Color3,
	size: number,
	z: number,
	category: string
): TextButton
	local b = Instance.new("TextButton")
	b.AnchorPoint = Vector2.new(0.5, 0.5)
	b.Size = UDim2.fromOffset(Canvas.HIT, Canvas.HIT)
	b.BackgroundTransparency = 1
	b.AutoButtonColor = false
	b.Text = ""
	b.ZIndex = z
	b.Visible = false
	b.Parent = parent
	counter(scales, b)
	local def = MapMarkers.byId[category]
	Canvas.plate(b, if def then def.shape else "round", MARKER_PLATE, color, z + 1)
	local glyph = label(b, text, color, size, z + 2)
	glyph.Name = "Glyph"
	glyph.Position = UDim2.fromScale(0.5, 0.5)
	return b
end

-- A marker that is not a button (quest target, world event): a frame holding a ringed plate and the glyph.
local function plated(
	scales: Scales,
	parent: Instance,
	text: string,
	color: Color3,
	size: number,
	z: number
): (Frame, TextLabel, UIStroke)
	local f = Instance.new("Frame")
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.Size = UDim2.fromOffset(MARKER_PLATE, MARKER_PLATE)
	f.BackgroundTransparency = 1
	f.ZIndex = z
	f.Visible = false
	f.Parent = parent
	counter(scales, f)
	local _, stroke = Canvas.plate(f, "round", MARKER_PLATE, color, z)
	local glyph = label(f, text, color, size, z + 1)
	glyph.Name = "Glyph"
	glyph.Position = UDim2.fromScale(0.5, 0.5)
	return f, glyph, stroke
end

export type Selection = { kind: string, id: string, extra: any? }

export type Api = {
	frame: Frame,
	ring: Frame,
	hint: Frame,
	partyMarkers: { TextButton },
	partyIds: { number? },
	markButtons: { TextButton },
	setZoom: (zoom: number) -> (),
	showHint: (title: string, sub: string?, pixel: Vector2, zoom: number) -> (),
	hideHint: () -> (),
	-- What the shown markers cover: a canvas pixel in the middle and a size on screen.
	blocks: () -> { { at: Vector2, w: number, h: number } },
	refreshMarks: (cached: Canvas.Cached?, marks: any, hidden: { [string]: boolean }) -> (),
	step: (
		cached: Canvas.Cached,
		me: Vector2?,
		heading: number?,
		hidden: { [string]: boolean },
		selection: Selection?
	) -> (),
}

function Overlay.new(scope: Scope): Api
	local frame = Instance.new("Frame")
	frame.Name = "Dynamic"
	frame.Size = UDim2.fromScale(1, 1)
	frame.BackgroundTransparency = 1
	frame.ZIndex = 8
	table.insert(scope, frame)
	local scales: Scales = {}
	local zoomNow = 1

	-- "where am I" is the map's first question: the arrow on a dark disc in a bright ring, over roofs and water alike
	local playerPlate = Instance.new("Frame")
	playerPlate.Name = "PlayerPlate"
	playerPlate.AnchorPoint = Vector2.new(0.5, 0.5)
	playerPlate.Size = UDim2.fromOffset(PLAYER_PLATE, PLAYER_PLATE)
	playerPlate.BackgroundColor3 = Theme.tint(UiPalette.map.plate)
	playerPlate.BackgroundTransparency = 0.1
	playerPlate.ZIndex = 12
	playerPlate.Visible = false
	playerPlate.Parent = frame
	local plateCorner = Instance.new("UICorner")
	plateCorner.CornerRadius = UDim.new(0.5, 0)
	plateCorner.Parent = playerPlate
	local plateStroke = Instance.new("UIStroke")
	plateStroke.Thickness = 2
	plateStroke.Color = Theme.Brass.Bright
	plateStroke.Parent = playerPlate
	counter(scales, playerPlate)
	local player = label(frame, "▲", Theme.Iron.Link, Theme.TextSize.Large, 13)
	counter(scales, player)
	local quest, questGlyph = plated(scales, frame, "★", Theme.Brass.Bright, Theme.TextSize.Body, 11)
	-- S101b: the name of a hinted place under the star
	local questPlace = label(frame, "", Theme.Iron.Text, Theme.TextSize.Caption, 11)
	questPlace.Size = UDim2.fromOffset(180, 18)
	questPlace.Visible = false
	counter(scales, questPlace)
	local nav = label(frame, "◆", Theme.tint(UiPalette.map.guide), Theme.TextSize.Body, 11)
	counter(scales, nav)
	UiArtState.decorate(player, UiArt.mapIcon("player"), { size = 26 })
	UiArtState.decorate(questGlyph, UiArt.mapIcon("quest"), { size = MARKER_ART })
	UiArtState.decorate(nav, UiArt.mapIcon("guide"), { size = 20 })
	-- S101: the world event on this map (warning: faded) and its time to the start / end.
	-- S134d: the Invasion zone's circle under the marker (radius from the state, `zone` studs)
	local eventZone = Instance.new("Frame")
	eventZone.Name = "WorldEventZone"
	eventZone.AnchorPoint = Vector2.new(0.5, 0.5)
	eventZone.BackgroundTransparency = 0.8
	eventZone.BorderSizePixel = 0
	eventZone.ZIndex = 10
	eventZone.Visible = false
	eventZone.Parent = frame
	local eventZoneCorner = Instance.new("UICorner")
	eventZoneCorner.CornerRadius = UDim.new(0.5, 0)
	eventZoneCorner.Parent = eventZone
	local eventZoneStroke = Instance.new("UIStroke")
	eventZoneStroke.Thickness = 2
	eventZoneStroke.Parent = eventZone
	local eventMarker, eventGlyph, eventStroke =
		plated(scales, frame, MapSymbol.glyph("event"), Theme.Brass.Bright, Theme.TextSize.Body, 11)
	UiArtState.decorate(eventGlyph, MapSymbol.art("event"), { size = MARKER_ART + 4 })
	local eventTime = label(frame, "", Theme.Iron.Text, Theme.TextSize.Caption, 11)
	eventTime.Size = UDim2.fromOffset(70, 18)
	eventTime.Visible = false
	counter(scales, eventTime)
	local eventClock = 0
	-- owner 2026-12-15: the fishing shoal (ShoalService) over its spot, under the events filter
	local shoalMarker, shoalGlyph =
		plated(scales, frame, "≈", Theme.tint(UiPalette.map.fishing), Theme.TextSize.Body, 11)
	UiArtState.decorate(shoalGlyph, UiArt.mapIcon("fishing"), { size = MARKER_ART })
	local shoalTime = label(frame, "", Theme.Iron.Text, Theme.TextSize.Caption, 11)
	shoalTime.Size = UDim2.fromOffset(70, 18)
	shoalTime.Visible = false
	counter(scales, shoalTime)
	-- S149b: the world boss over its barrow
	local bossColor = Theme.tint(UiPalette.map.worldBoss)
	-- owner 2026-12-09: × (Builder Sans' own, a smaller sign than the heavy cross the fonts lack, hence the size)
	local bossCross = label(frame, "×", Theme.Iron.Danger, Theme.TextSize.Large + 8, 13)
	bossCross.Visible = false
	counter(scales, bossCross)
	local bossCaption = label(frame, "", Theme.Iron.Text, Theme.TextSize.Caption, 11)
	bossCaption.Size = UDim2.fromOffset(160, 18)
	bossCaption.Visible = false
	counter(scales, bossCaption)
	local bossRing = Instance.new("Frame")
	bossRing.Name = "WorldBossRing"
	bossRing.AnchorPoint = Vector2.new(0.5, 0.5)
	bossRing.Size = UDim2.fromOffset(46, 46)
	bossRing.BackgroundTransparency = 1
	bossRing.ZIndex = 11
	bossRing.Visible = false
	bossRing.Parent = frame
	counter(scales, bossRing)
	local bossRingCorner = Instance.new("UICorner")
	bossRingCorner.CornerRadius = UDim.new(0.5, 0)
	bossRingCorner.Parent = bossRing
	local bossRingStroke = Instance.new("UIStroke")
	bossRingStroke.Color = bossColor
	bossRingStroke.Thickness = 2.5
	bossRingStroke.Parent = bossRing
	local bossPulse = TweenService:Create(
		bossRingStroke,
		TweenInfo.new(0.6, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
		{ Transparency = 0.8, Thickness = 1 }
	)
	bossPulse:Play()
	table.insert(scope, bossPulse)
	local bossBar = Instance.new("Frame")
	bossBar.Name = "WorldBossHp"
	bossBar.AnchorPoint = Vector2.new(0.5, 0.5)
	bossBar.Size = UDim2.fromOffset(40, 5)
	bossBar.BackgroundColor3 = Theme.Resource.Track
	bossBar.BorderSizePixel = 0
	bossBar.ZIndex = 11
	bossBar.Visible = false
	bossBar.Parent = frame
	counter(scales, bossBar)
	local bossFill = Instance.new("Frame")
	bossFill.BackgroundColor3 = Theme.Resource.Hp
	bossFill.BorderSizePixel = 0
	bossFill.Size = UDim2.fromScale(1, 1)
	bossFill.ZIndex = 12
	bossFill.Parent = bossBar
	local bossClock = 0
	-- S159w: the wandering merchant's caravan (bright while he trades, faded in the last 10 min before he comes) and
	-- his time under it
	local merchantMarker, merchantSign, merchantRing =
		plated(scales, frame, "$", Theme.tint(WanderingMerchant.Data.look.canvas), Theme.TextSize.Body, 11)
	UiArtState.decorate(merchantSign, UiArt.service("vendors"), { size = 20 })
	local merchantCaption = label(frame, "", Theme.Iron.Text, Theme.TextSize.Small, 11)
	merchantCaption.Size = UDim2.fromOffset(160, 22)
	merchantCaption.Visible = false
	counter(scales, merchantCaption)
	-- on a dark plate as wide as its text: it stands over the city's roofs
	merchantCaption.BackgroundColor3 = Theme.tint(UiPalette.map.plate)
	merchantCaption.BackgroundTransparency = 0.12
	local merchantCorner = Instance.new("UICorner")
	merchantCorner.CornerRadius = Theme.Corner.Small
	merchantCorner.Parent = merchantCaption
	local merchantClock = 0
	local partyMarkers: { TextButton } = {}
	local partyIds: { number? } = {}
	for i = 1, PARTY do
		partyMarkers[i] =
			marker(scales, frame, "●", Theme.tint(UiPalette.map.party), Theme.TextSize.Body, 10, "party")
		UiArtState.decorate(
			partyMarkers[i]:FindFirstChild("Glyph") :: TextLabel,
			UiArt.mapIcon("party"),
			{ size = MARKER_ART }
		)
	end
	-- P3 / P7: wanted players and remembered foes (labels, not buttons) with their caption
	type PvpMarker = { frame: Frame, glyph: TextLabel, stroke: UIStroke, caption: TextLabel }
	local pvpMarkers: { PvpMarker } = {}
	for i = 1, PVP_MARKS do
		local f, g, stroke = plated(scales, frame, "∅", PVP_WANTED, Theme.TextSize.Body, 11)
		UiArtState.decorate(g, PVP_WANTED_ART, { size = MARKER_ART + 2 })
		local caption = label(frame, "", Theme.Iron.Text, Theme.TextSize.Caption, 11)
		caption.Size = UDim2.fromOffset(200, 18)
		caption.Visible = false
		counter(scales, caption)
		pvpMarkers[i] = { frame = f, glyph = g, stroke = stroke, caption = caption }
	end
	local markButtons: { TextButton } = {}
	for i = 1, MARKS do
		markButtons[i] = marker(scales, frame, "▲", Theme.Brass.Bright, Theme.TextSize.Body, 10, "mark")
		UiArtState.decorate(markButtons[i]:FindFirstChild("Glyph") :: TextLabel, nil, { size = MARKER_ART })
	end

	-- Selection ring: one looping tween, no per-frame work.
	local ring = Instance.new("Frame")
	ring.Name = "Selection"
	ring.AnchorPoint = Vector2.new(0.5, 0.5)
	ring.Size = UDim2.fromOffset(48, 48)
	ring.BackgroundTransparency = 1
	ring.ZIndex = 9
	ring.Visible = false
	ring.Parent = frame
	counter(scales, ring)
	local ringCorner = Instance.new("UICorner")
	ringCorner.CornerRadius = UDim.new(0.5, 0)
	ringCorner.Parent = ring
	local ringStroke = Instance.new("UIStroke")
	ringStroke.Color = Theme.Brass.Bright
	ringStroke.Thickness = 2.5
	ringStroke.Parent = ring
	local pulse = TweenService:Create(
		ringStroke,
		TweenInfo.new(0.7, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true),
		{ Transparency = 0.75, Thickness = 1.2 }
	)
	pulse:Play()
	table.insert(scope, pulse)

	-- Hover hint (PC), above the hovered thing.
	local hint = Instance.new("Frame")
	hint.Name = "Hint"
	hint.AnchorPoint = Vector2.new(0.5, 1)
	hint.AutomaticSize = Enum.AutomaticSize.XY
	hint.Size = UDim2.fromOffset(0, 0)
	hint.BackgroundColor3 = Theme.Iron.Surface
	hint.BackgroundTransparency = 0
	hint.ZIndex = 40
	hint.Visible = false
	hint.Parent = frame
	local hintScale = Instance.new("UIScale")
	hintScale.Parent = hint
	local hintCorner = Instance.new("UICorner")
	hintCorner.CornerRadius = Theme.Corner.Small
	hintCorner.Parent = hint
	local hintStroke = Instance.new("UIStroke")
	hintStroke.Color = Theme.Brass.Line
	hintStroke.Parent = hint
	local hintPadding = Instance.new("UIPadding")
	hintPadding.PaddingLeft = UDim.new(0, 8)
	hintPadding.PaddingRight = UDim.new(0, 8)
	hintPadding.PaddingTop = UDim.new(0, 4)
	hintPadding.PaddingBottom = UDim.new(0, 4)
	hintPadding.Parent = hint
	local hintList = Instance.new("UIListLayout")
	hintList.SortOrder = Enum.SortOrder.LayoutOrder
	hintList.Parent = hint
	local function hintLine(order: number, size: number, color: Color3): TextLabel
		local l = Instance.new("TextLabel")
		l.LayoutOrder = order
		l.AutomaticSize = Enum.AutomaticSize.XY
		l.Size = UDim2.fromOffset(0, 0)
		l.BackgroundTransparency = 1
		l.FontFace = if order == 1 then Theme.Fonts.BodyBold else Theme.Fonts.Body
		l.TextSize = size
		l.TextColor3 = color
		l.ZIndex = 41
		l.Parent = hint
		return l
	end
	local hintTitle = hintLine(1, Theme.TextSize.Body, Theme.Brass.Bright)
	local hintSub = hintLine(2, Theme.TextSize.Small, Theme.Iron.Text)
	hintPadding.PaddingLeft = UDim.new(0, 10)
	hintPadding.PaddingRight = UDim.new(0, 10)
	hintPadding.PaddingTop = UDim.new(0, 6)
	hintPadding.PaddingBottom = UDim.new(0, 6)
	hintList.Padding = UDim.new(0, 2)

	-- every marker of the layer with its room on screen (the marks' layout keeps off them)
	local rooms: { { object: GuiObject, w: number, h: number } } = {}
	local function room(object: GuiObject, w: number, h: number)
		table.insert(rooms, { object = object, w = w, h = h })
	end
	room(player, PLAYER_PLATE + 6, PLAYER_PLATE + 6)
	room(quest, MARKER_PLATE + 6, MARKER_PLATE + 10)
	room(nav, MARKER_PLATE, MARKER_PLATE)
	room(eventMarker, MARKER_PLATE, MARKER_PLATE)
	room(shoalMarker, MARKER_PLATE, MARKER_PLATE)
	room(merchantMarker, MARKER_PLATE, MARKER_PLATE)
	for _, caption in { questPlace, eventTime, shoalTime, merchantCaption, bossCaption } do
		room(caption, caption.Size.X.Offset, caption.Size.Y.Offset)
	end
	for _, m in partyMarkers do
		room(m, MARKER_PLATE, MARKER_PLATE)
	end
	for _, m in markButtons do
		room(m, MARKER_PLATE, MARKER_PLATE)
	end
	for _, m in pvpMarkers do
		room(m.frame, MARKER_PLATE, MARKER_PLATE)
		room(m.caption, m.caption.Size.X.Offset, m.caption.Size.Y.Offset)
	end

	local api: Api
	api = {
		frame = frame,
		ring = ring,
		hint = hint,
		partyMarkers = partyMarkers,
		partyIds = partyIds,
		markButtons = markButtons,
		setZoom = function(zoom: number)
			zoomNow = zoom
			for _, scale in scales do
				scale.Scale = 1 / zoom
			end
			hintScale.Scale = 1 / zoom
		end,
		showHint = function(title: string, sub: string?, pixel: Vector2, zoom: number)
			hintTitle.Text = title
			hintSub.Text = sub or ""
			hintSub.Visible = sub ~= nil and sub ~= ""
			hint.Position = UDim2.fromOffset(pixel.X, pixel.Y - (Canvas.PLATE / 2 + 6) / zoom)
			hint.Visible = true
		end,
		hideHint = function()
			hint.Visible = false
		end,
		blocks = function(): { { at: Vector2, w: number, h: number } }
			local out: { { at: Vector2, w: number, h: number } } = {}
			for _, entry in rooms do
				if entry.object.Visible then
					local p = entry.object.Position
					table.insert(out, { at = Vector2.new(p.X.Offset, p.Y.Offset), w = entry.w, h = entry.h })
				end
			end
			return out
		end,
		-- Own marks of the shown map (≤ 8 buttons, repositioned when the marks or the map change).
		refreshMarks = function(cached: Canvas.Cached?, marks: any, hidden: { [string]: boolean })
			local used = 0
			if cached and type(marks) == "table" and not hidden.mark then
				for index, mark in marks do
					local p = Canvas.project(cached, mark.map, mark.x, mark.z) -- S3: any map sharing the canvas
					if p and used < #markButtons then
						used += 1
						local button = markButtons[used]
						local icon = MapMarks.get(mark.icon)
						local glyph = button:FindFirstChild("Glyph") :: TextLabel
						glyph.Text = if icon then icon.glyph else "▲"
						glyph.TextColor3 = if icon then Theme.tint(icon.color) else Theme.Brass.Bright
						UiArtState.retarget(glyph, if icon then UiArt.mark(icon.id) else nil, glyph.TextColor3)
						local plate = button:FindFirstChild("Plate")
						local stroke = plate and plate:FindFirstChildOfClass("UIStroke")
						if stroke then
							stroke.Color = glyph.TextColor3
						end
						button.Position = UDim2.fromOffset(p.X, p.Y)
						button:SetAttribute("Index", index)
						button.Visible = true
					end
				end
			end
			for i = used + 1, #markButtons do
				markButtons[i].Visible = false
				markButtons[i]:SetAttribute("Index", nil)
			end
		end,
		-- Positions of the moving markers; the ring follows a selected party member or mark.
		step = function(
			cached: Canvas.Cached,
			me: Vector2?,
			heading: number?,
			hidden: { [string]: boolean },
			selection: Selection?
		)
			local z = zoomNow
			player.Visible = me ~= nil
			playerPlate.Visible = me ~= nil
			if me then
				player.Position = UDim2.fromOffset(me.X, me.Y)
				playerPlate.Position = player.Position
				if heading then
					player.Rotation = heading
				end
			end
			local target = Fusion.peek(QuestTrack.Target)
			local questAt = if not hidden.objective
					and target ~= nil
					and target.x ~= nil
					and target.z ~= nil
					and Fusion.peek(QuestTrack.Tracked) == true
				then Canvas.project(cached, target.map, target.x, target.z)
				else nil
			local questOn = questAt ~= nil
			quest.Visible = questOn
			questPlace.Visible = questOn and target ~= nil and target.place ~= nil
			if questAt and target then
				local p = questAt
				quest.Position = UDim2.fromOffset(p.X, p.Y)
				if target.place then
					questPlace.Position = UDim2.fromOffset(p.X, p.Y + 26 / z)
					questPlace.Text = Text.now(target.place)
				end
			end
			local event = State.Get({ "worldEvent" })
			local eventAt = if not hidden.event and type(event) == "table"
				then Canvas.project(cached, event.map, event.x, event.z)
				else nil
			local eventDef = if eventAt and type(event) == "table" then WorldEvents.kindOf(event.kind) else nil
			eventMarker.Visible = eventDef ~= nil
			eventTime.Visible = eventDef ~= nil
			local zone = if eventDef and type(event) == "table" then tonumber(event.zone) else nil
			eventZone.Visible = zone ~= nil
			if eventDef and eventAt and type(event) == "table" then
				local p = eventAt
				if zone then
					local edge = Canvas.project(cached, event.map, event.x + zone, event.z) or p
					local size = math.max(8, (edge - p).Magnitude * 2)
					local tint = Theme.tint(eventDef.color)
					eventZone.Position = UDim2.fromOffset(p.X, p.Y)
					eventZone.Size = UDim2.fromOffset(size, size)
					eventZone.BackgroundColor3 = tint
					eventZoneStroke.Color = tint
					eventZoneStroke.Transparency = if event.phase == "warn" then 0.5 else 0.1
				end
				eventMarker.Position = UDim2.fromOffset(p.X, p.Y)
				eventGlyph.Text = eventDef.glyph
				eventGlyph.TextColor3 = Theme.tint(eventDef.color)
				UiArtState.retarget(eventGlyph, eventDef.art, eventGlyph.TextColor3)
				UiArtState.fade(eventGlyph, if event.phase == "warn" then 0.4 else 0, STROKE)
				eventStroke.Color = eventGlyph.TextColor3
				eventTime.Position = UDim2.fromOffset(p.X, p.Y + 26 / z)
				local clock = os.clock()
				if clock - eventClock >= 0.5 then
					eventClock = clock
					local t = Workspace:GetServerTimeNow()
					eventTime.Text = Time.format((if event.phase == "warn" then event.startsAt else event.endsAt) - t)
				end
			end
			local shoal = State.Get({ "shoal" })
			local shoalAt = if not hidden.event and type(shoal) == "table"
				then Canvas.project(cached, shoal.map, shoal.x, shoal.z)
				else nil
			local shoalOn = shoalAt ~= nil
			shoalMarker.Visible = shoalOn
			shoalTime.Visible = shoalOn
			if shoalAt and type(shoal) == "table" then
				local p = shoalAt
				shoalMarker.Position = UDim2.fromOffset(p.X, p.Y)
				shoalTime.Position = UDim2.fromOffset(p.X, p.Y + 26 / z)
				shoalTime.Text = Time.format(shoal.endsAt - Workspace:GetServerTimeNow())
			end
			-- S149b: the world boss's live state over its barrow
			local boss = WorldBoss.markerOf(State.Get({ "worldBoss" }), Clock.now())
			local bossAt = Canvas.project(cached, boss.map, boss.x, boss.z)
			local bossHere = bossAt ~= nil
			local live = bossHere and not hidden.worldboss and WorldBoss.markerLive(boss)
			bossCross.Visible = live and (boss.state == "slain" or boss.state == "left")
			bossRing.Visible = live and boss.state == "active"
			bossBar.Visible = live and boss.state == "active"
			bossCaption.Visible = live
			if bossAt and live then
				local p = bossAt
				bossCross.Position = UDim2.fromOffset(p.X, p.Y)
				bossRing.Position = UDim2.fromOffset(p.X, p.Y)
				bossBar.Position = UDim2.fromOffset(p.X, p.Y + 22 / z)
				bossFill.Size = UDim2.fromScale(math.clamp(boss.hp or 1, 0, 1), 1)
				-- under the barrow's plate (and the HP bar while it fights)
				bossCaption.Position = UDim2.fromOffset(p.X, p.Y + (if boss.state == "active" then 34 else 28) / z)
				local clock = os.clock()
				if clock - bossClock >= 0.5 then
					bossClock = clock
					local t = Clock.now()
					if boss.state == "warn" then
						bossCaption.Text =
							Text.now("worldboss.map.soon", { time = Time.format(Time.remaining(boss.at or t, t)) })
					elseif boss.state == "active" then
						bossCaption.Text = Time.format(Time.remaining(boss.at or t, t))
					else
						bossCaption.Text =
							Text.now(if boss.state == "slain" then "worldboss.card.slain" else "worldboss.card.left")
					end
				end
			end
			-- S159w: the wandering merchant (Logic/WanderingMerchant: the same visit on every server and client)
			local now = Clock.now()
			local visit = WanderingMerchant.shown(now)
			local soon = WanderingMerchant.Data.schedule.warn[1]
			local trading = now >= visit.startsAt
			-- his caravan is a shop: the "shop" filter chip hides it too
			local merchantAt = if not hidden.shop and (trading or visit.startsAt - now <= soon)
				then Canvas.project(cached, visit.spot.map, visit.spot.x, visit.spot.z)
				else nil
			local merchantHere = merchantAt ~= nil
			merchantMarker.Visible = merchantHere
			merchantCaption.Visible = merchantHere
			if merchantAt then
				local p = merchantAt
				merchantMarker.Position = UDim2.fromOffset(p.X, p.Y)
				UiArtState.fade(merchantSign, if trading then 0 else 0.4, STROKE)
				merchantRing.Transparency = if trading then 0 else 0.4
				merchantCaption.Position = UDim2.fromOffset(p.X, p.Y + 28 / zoomNow)
				local clock = os.clock()
				if clock - merchantClock >= 0.5 then
					merchantClock = clock
					merchantCaption.Text = if trading
						then Text.now("wanderer.map.here", { min = math.max(1, math.ceil((visit.endsAt - now) / 60)) })
						else Text.now(
							"wanderer.map.soon",
							{ time = Time.format(math.max(0, visit.startsAt - now)) }
						)
					merchantCaption.Size =
						UDim2.fromOffset(MapMarkers.textWidth(merchantCaption.Text, Theme.TextSize.Small) + 16, 22)
				end
			end
			local guide = Fusion.peek(NavTarget.Target)
			local guideAt = if guide then Canvas.project(cached, guide.map, guide.x, guide.z) else nil
			nav.Visible = guideAt ~= nil
			if guideAt then
				local p = guideAt
				nav.Position = UDim2.fromOffset(p.X, p.Y - 22 / z)
			end
			local party = State.Get({ "party" })
			local shown = 0
			-- S3: members on any map sharing the canvas (member.x / z are world studs)
			if type(party) == "table" and not hidden.party then
				for _, member in party.members do
					local memberMap = if type(member.map) == "string" then Maps.get(member.map) else nil
					local p = if memberMap
							and member.id ~= Players.LocalPlayer.UserId
							and shown < PARTY
						then Canvas.project(
							cached,
							memberMap.id,
							member.x - memberMap.offset.x,
							member.z - memberMap.offset.z
						)
						else nil
					if p then
						shown += 1
						partyMarkers[shown].Position = UDim2.fromOffset(p.X, p.Y)
						partyIds[shown] = member.id
						if selection and selection.kind == "party" and selection.id == tostring(member.id) then
							ring.Visible = true
							ring.Position = UDim2.fromOffset(p.X, p.Y)
						end
					end
				end
			end
			for i, dot in partyMarkers do
				dot.Visible = i <= shown
				if i > shown then
					partyIds[i] = nil
				end
			end
			-- P3 / P7: wanted players and remembered foes on the shown map
			local pvpMarks = State.Get({ "pvpMarks" })
			local usedPvp = 0
			if type(pvpMarks) == "table" then
				for _, mark in pvpMarks do
					local markMap = if type(mark.map) == "string" then Maps.get(mark.map) else nil
					local p = if markMap and usedPvp < PVP_MARKS
						then Canvas.project(cached, markMap.id, mark.x - markMap.offset.x, mark.z - markMap.offset.z)
						else nil
					if p then
						usedPvp += 1
						local m = pvpMarkers[usedPvp]
						local wanted = mark.kind == "wanted"
						local color = if wanted then PVP_WANTED else PVP_FOE
						m.frame.Position = UDim2.fromOffset(p.X, p.Y)
						m.glyph.Text = if wanted then "∅" else "❖"
						m.glyph.TextColor3 = color
						UiArtState.retarget(m.glyph, if wanted then PVP_WANTED_ART else PVP_FOE_ART, color)
						m.stroke.Color = color
						m.caption.Position = UDim2.fromOffset(p.X, p.Y + 26 / z)
						m.caption.Text = if wanted and (mark.reward or 0) > 0
							then Text.now("bounty.map.wanted", { name = mark.name, gold = mark.reward })
							else mark.name
						m.frame.Visible = true
						m.caption.Visible = true
					end
				end
			end
			for i = usedPvp + 1, PVP_MARKS do
				pvpMarkers[i].frame.Visible = false
				pvpMarkers[i].caption.Visible = false
			end
			if selection and selection.kind == "mark" then
				for _, button in markButtons do
					if button.Visible and tostring(button:GetAttribute("Index")) == selection.id then
						ring.Visible = true
						ring.Position = button.Position
					end
				end
			end
		end,
	}
	return api
end

return Overlay
