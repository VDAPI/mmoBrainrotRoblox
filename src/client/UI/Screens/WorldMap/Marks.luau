--!strict
-- The drawn marks of the one world's map (owner 2026-12-25): a pool of symbols (UI/MapSymbol plate, picture, small
-- badge) with their names, placed where Logic/WorldAtlas.layout says. A mark hangs at its place on the canvas, so it
-- rides with the map while it is dragged, and keeps its size on screen (a UIScale of 1 / zoom); the layout runs again
-- once the map rests. A mark keeps its slot from one layout to the next and an unused slot waits hidden: panning
-- creates nothing.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local MapMarkers = require(ReplicatedStorage.Shared.Logic.MapMarkers)
local MapSymbol = require(script.Parent.Parent.Parent.MapSymbol)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiArtState = require(script.Parent.Parent.Parent.UiArtState)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WorldAtlas = require(ReplicatedStorage.Shared.Logic.WorldAtlas)

local Marks = {}

export type Badge = { text: string, art: string?, ground: Color3, ink: Color3 }
export type Look = {
	shape: MapMarkers.Shape,
	color: Color3, -- the ring and a silhouette's tint
	ground: Color3?, -- the plate (nil: the dark one)
	glyph: string,
	ink: Color3?, -- the text on a hunting ground's plate
	art: string?,
	badge: Badge?,
	name: Color3,
	sub: Color3,
	strong: boolean, -- a land's or the city's name: a thicker outline
}

type Slot = {
	root: Frame,
	scale: UIScale,
	button: TextButton,
	plate: Frame,
	stroke: UIStroke,
	glyph: TextLabel,
	art: ImageLabel,
	badge: Frame,
	badgeText: TextLabel,
	label: TextButton,
	name: TextLabel,
	nameStroke: UIStroke,
	sub: TextLabel,
	subStroke: UIStroke,
	entry: WorldAtlas.Shown?,
	at: Vector2, -- the symbol's (or the name's) middle from the root, screen pixels
}

export type Event = "tap" | "enter" | "leave"
export type Api = {
	show: (
		shown: { WorldAtlas.Shown },
		view: WorldAtlas.View,
		lookOf: (mark: WorldAtlas.Mark, more: number) -> Look,
		touch: boolean
	) -> (),
	setZoom: (zoom: number) -> (),
	-- Canvas pixel of the middle of a shown mark's symbol, and the mark.
	pixelOf: (key: string) -> (Vector2?, WorldAtlas.Shown?),
	-- Set by the open window.
	on: ((event: Event, entry: WorldAtlas.Shown, input: InputObject?) -> ())?,
}

local INK = Theme.tint(UiPalette.map.plate)
local ART_SHARE = 0.66 -- the picture's share of its plate
local BADGE = 16
local BADGE_ART = 12
local HIT_ROOM = 6 -- screen pixels round a plate that still take the pointer
local STROKE, STROKE_STRONG = 1.9, 2.6

local function text(parent: Instance, name: string, z: number): (TextLabel, UIStroke)
	local l = Instance.new("TextLabel")
	l.Name = name
	l.AnchorPoint = Vector2.new(0.5, 0.5)
	l.BackgroundTransparency = 1
	l.FontFace = Theme.Fonts.Display
	l.ZIndex = z
	l.Active = false
	local stroke = Instance.new("UIStroke")
	stroke.Color = INK
	stroke.Transparency = 0.08
	stroke.Parent = l
	l.Parent = parent
	return l, stroke
end

local function clear(parent: Instance, name: string, z: number): TextButton
	local b = Instance.new("TextButton")
	b.Name = name
	b.AnchorPoint = Vector2.new(0.5, 0.5)
	b.BackgroundTransparency = 1
	b.AutoButtonColor = false
	b.Text = ""
	b.ZIndex = z
	b.Parent = parent
	return b
end

-- `corner`: the world point (studs) of the canvas's upper left corner; the canvas is one pixel a stud.
function Marks.new(parent: Frame, corner: Vector2): Api
	local byKey: { [string]: Slot } = {}
	local spare: { Slot } = {}
	local zoomNow = 1
	local api: Api

	local function create(): Slot
		local root = Instance.new("Frame")
		root.Name = "Mark"
		root.Size = UDim2.new()
		root.BackgroundTransparency = 1
		local scale = Instance.new("UIScale")
		scale.Scale = 1 / zoomNow
		scale.Parent = root
		local label = clear(root, "Label", 1)
		local name, nameStroke = text(label, "Name", 2)
		local sub, subStroke = text(label, "Sub", 2)
		local button = clear(root, "Symbol", 3)
		local plate, stroke = MapSymbol.plate(button, "round", 32, INK, 1)
		local glyph = Instance.new("TextLabel")
		glyph.Name = "Glyph"
		glyph.AnchorPoint = Vector2.new(0.5, 0.5)
		glyph.Position = UDim2.fromScale(0.5, 0.5)
		glyph.Size = UDim2.fromScale(1, 1)
		glyph.BackgroundTransparency = 1
		glyph.FontFace = Theme.Fonts.BodyBold
		glyph.TextSize = Theme.TextSize.Small
		glyph.ZIndex = 2
		glyph.Active = false
		glyph.Parent = button
		local badge = Instance.new("Frame")
		badge.Name = "Badge"
		badge.AnchorPoint = Vector2.new(0.5, 0.5)
		badge.Size = UDim2.fromOffset(BADGE, BADGE)
		badge.BorderSizePixel = 0
		badge.ZIndex = 3
		badge.Visible = false
		local round = Instance.new("UICorner")
		round.CornerRadius = UDim.new(0.5, 0)
		round.Parent = badge
		badge.Parent = button
		local badgeText = Instance.new("TextLabel")
		badgeText.Size = UDim2.fromScale(1, 1)
		badgeText.BackgroundTransparency = 1
		badgeText.FontFace = Theme.Fonts.Display
		badgeText.TextSize = Theme.TextSize.Tiny
		badgeText.ZIndex = 4
		badgeText.Parent = badge
		UiArtState.decorate(badgeText, nil, { size = BADGE_ART })
		root.Parent = parent
		local slot: Slot = {
			root = root,
			scale = scale,
			button = button,
			plate = plate,
			stroke = stroke,
			glyph = glyph,
			art = UiArtState.decorate(glyph, nil, { size = BADGE }),
			badge = badge,
			badgeText = badgeText,
			label = label,
			name = name,
			nameStroke = nameStroke,
			sub = sub,
			subStroke = subStroke,
			entry = nil,
			at = Vector2.zero,
		}
		for _, part in { button, label } do
			part.Activated:Connect(function(input: InputObject)
				if api.on and slot.entry then
					api.on("tap", slot.entry, input)
				end
			end)
			part.MouseEnter:Connect(function()
				if api.on and slot.entry then
					api.on("enter", slot.entry, nil)
				end
			end)
			part.MouseLeave:Connect(function()
				if api.on and slot.entry then
					api.on("leave", slot.entry, nil)
				end
			end)
		end
		return slot
	end

	local function drawSymbol(slot: Slot, size: number, pill: { w: number, text: string }?, look: Look, touch: boolean)
		local hit = if touch then math.max(size + HIT_ROOM, Theme.Size.MinTouch) else size + HIT_ROOM
		local wide = if pill then pill.w else size
		slot.button.Size = UDim2.fromOffset(math.max(hit, wide + HIT_ROOM), hit)
		MapSymbol.restyle(slot.plate, slot.stroke, look.shape, size, look.color, look.ground)
		slot.glyph.Text = look.glyph
		slot.glyph.TextColor3 = look.color
		slot.glyph.FontFace = Theme.Fonts.BodyBold
		slot.glyph.TextSize = Theme.TextSize.Small
		slot.art.Size = UDim2.fromOffset(size * ART_SHARE, size * ART_SHARE)
		if pill then
			slot.plate.Size = UDim2.fromOffset(wide, size)
			slot.glyph.Text = pill.text
			slot.glyph.FontFace = Theme.Fonts.Display -- as WorldAtlas.layout measures it
			slot.glyph.TextSize = math.floor(size * WorldAtlas.PILL_TEXT)
			UiArtState.retarget(slot.glyph, nil, look.ink or look.color)
			slot.glyph.TextColor3 = look.ink or look.color
		else
			UiArtState.retarget(slot.glyph, look.art, look.color)
		end
		local badge = look.badge
		slot.badge.Visible = badge ~= nil
		if badge then
			-- a place's in its icon's corner; a hunting ground's plate has it beside the levels, whole
			slot.badge.Position = if pill
				then UDim2.new(0.5, wide / 2 + BADGE / 2 + 2, 0.5, 0)
				else UDim2.new(0.5, wide / 2 - size * 0.08, 0.5, -size * 0.42)
			slot.badge.BackgroundColor3 = badge.ground
			slot.badgeText.Text = badge.text
			slot.badgeText.TextColor3 = badge.ink
			UiArtState.retarget(slot.badgeText, badge.art, badge.ink)
		end
	end

	local function drawName(slot: Slot, label: WorldAtlas.Label, look: Look, name: string)
		slot.label.Size = UDim2.fromOffset(label.w, label.h)
		local small = math.max(Theme.TextSize.Tiny, math.floor(label.size * 0.66)) -- as WorldAtlas.layout measures it
		local thick = if look.strong then STROKE_STRONG else STROKE
		slot.name.Text = name
		slot.name.TextSize = label.size
		slot.name.TextColor3 = look.name
		slot.name.Size = UDim2.new(1, 0, 0, label.size * 1.2)
		slot.name.Position = UDim2.new(0.5, 0, 0.5, if label.sub then -small * 0.55 - WorldAtlas.LINE / 2 else 0)
		slot.nameStroke.Thickness = thick
		slot.sub.Visible = label.sub ~= nil
		if label.sub then
			slot.sub.Text = label.sub
			slot.sub.TextSize = small
			slot.sub.TextColor3 = look.sub
			slot.sub.Size = UDim2.new(1, 0, 0, small * 1.2)
			slot.sub.Position = UDim2.new(0.5, 0, 0.5, label.size * 0.55 + WorldAtlas.LINE / 2)
			slot.subStroke.Thickness = STROKE
		end
	end

	api = {
		on = nil,
		show = function(shown, view, lookOf, touch)
			local before = byKey
			byKey = {}
			for _, entry in shown do
				local slot = before[entry.mark.key]
				if slot then
					before[entry.mark.key] = nil
					byKey[entry.mark.key] = slot
				end
			end
			for _, slot in before do
				slot.root.Visible = false
				slot.entry = nil
				table.insert(spare, slot)
			end
			for _, entry in shown do
				local mark = entry.mark
				local slot = byKey[mark.key] or table.remove(spare) or create()
				byKey[mark.key] = slot
				local label = entry.label
				local look = lookOf(mark, if entry.more then #entry.more else 0)
				-- a symbol hangs at its place, a land's name where it stands now
				local x, z = mark.x, mark.z
				if not entry.icon and label then
					x = view.x + (label.x - view.w / 2) / view.scale
					z = view.z + (label.y - view.h / 2) / view.scale
				end
				local sx = (x - view.x) * view.scale + view.w / 2
				local sy = (z - view.z) * view.scale + view.h / 2
				slot.entry = entry
				slot.root.Position = UDim2.fromOffset(x - corner.X, z - corner.Y)
				slot.scale.Scale = 1 / zoomNow
				slot.button.Visible = entry.icon ~= nil
				slot.at = Vector2.zero
				if entry.icon then
					slot.at = Vector2.new(entry.x - sx, entry.y - sy)
					slot.button.Position = UDim2.fromOffset(slot.at.X, slot.at.Y)
					drawSymbol(slot, entry.icon, entry.pill, look, touch)
				end
				slot.label.Visible = label ~= nil
				if label then
					slot.label.Position = UDim2.fromOffset(label.x - sx, label.y - sy)
					drawName(slot, label, look, label.name)
				end
				slot.root.Visible = true
			end
		end,
		setZoom = function(zoom: number)
			zoomNow = zoom
			for _, slot in byKey do
				slot.scale.Scale = 1 / zoom
			end
		end,
		pixelOf = function(key: string): (Vector2?, WorldAtlas.Shown?)
			local slot = byKey[key]
			if not slot or not slot.entry then
				return nil, nil
			end
			local p = slot.root.Position
			return Vector2.new(p.X.Offset, p.Y.Offset) + slot.at / zoomNow, slot.entry
		end,
	}
	return api
end

return Marks
