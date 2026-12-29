--!strict
-- The one world's canvas (owner 2026-12-25: "mapa to takie powklejane lokacje"; "przy max oddaleniu nie widac all npc
-- itp tylko jedna ikonke z oznaczeniem np MIASTO, po przyblizeniu widac co raz wiecej"): one canvas in world studs (a
-- pixel a stud at zoom 1, so its zoom is the screen's pixels per stud) for every closeness. From the bottom: the
-- ground (WorldMap/Ground), the edges of the hunting grounds for the character's level, the route to the goal, the marks
-- (WorldMap/Marks). Built once and kept between openings; the window lays the marks out (Logic/WorldAtlas).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Atlas = require(script.Parent.Atlas)
local Canvas = require(script.Parent.Canvas)
local Ground = require(script.Parent.Ground)
local Marks = require(script.Parent.Marks)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WorldAtlas = require(ReplicatedStorage.Shared.Logic.WorldAtlas)
local WorldMapView = require(ReplicatedStorage.Shared.Logic.WorldMapView)

local World = {}

export type World = {
	cached: Canvas.Cached,
	ground: Ground.Api,
	marks: Marks.Api,
	-- The hunting grounds under their marks: the ones for the character's level and the highlighted one outlined.
	tint: (marks: { WorldAtlas.Mark }, level: number, highlight: string?, scale: number) -> (),
	-- The dots of a route: lines of world points, at the view's zoom.
	route: (lines: { { { number } } }, color: Color3, view: Ground.View) -> (),
}

local TINT, TINT_GOOD = 0.8, 0.88 -- transparency of a picked hunting ground's tint, and of one for the level
local DOT_STEP = 14 -- screen pixels between the dots of a route
local DOT_SIZE = 6
local DOTS = 160 -- the most dots at once

local built: World? = nil

local function layer(parent: Instance, name: string, z: number): Frame
	local f = Instance.new("Frame")
	f.Name = name
	f.Size = UDim2.fromScale(1, 1)
	f.BackgroundTransparency = 1
	f.ZIndex = z
	f.Parent = parent
	return f
end

-- The hunting grounds made for the character's level (owner 2026-12-29: "problem miałem coś znaleźć") and the one picked
-- on the map or in its card: a brass edge round the ground, the picked one tinted in the colour of its levels. (Studio
-- 2026-12-26: a tint without an edge read as the edge of a picture's tile.)
local function tints(
	parent: Frame
): (marks: { WorldAtlas.Mark }, level: number, highlight: string?, scale: number) -> ()
	local b = WorldMapView.bounds()
	local pool: { { frame: Frame, stroke: UIStroke } } = {}
	local function create(): { frame: Frame, stroke: UIStroke }
		local frame = Instance.new("Frame")
		frame.Name = "HuntingGround"
		frame.BorderSizePixel = 0
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0, 70)
		corner.Parent = frame
		local stroke = Instance.new("UIStroke")
		stroke.Color = Theme.Brass.Bright
		stroke.Parent = frame
		frame.Parent = parent
		return { frame = frame, stroke = stroke }
	end
	return function(marks, level, highlight, scale)
		local used = 0
		local best = WorldAtlas.best(level)
		local list: { WorldAtlas.Mark } = if WorldAtlas.tierAt(scale) >= 2 then marks else {}
		for _, mark in list do
			local r, lv = mark.rect, mark.lv
			local picked = mark.kind == "area" and mark.id == highlight
			if r and lv and (picked or WorldAtlas.good(mark, level)) then
				used += 1
				local slot = pool[used] or create()
				pool[used] = slot
				slot.frame.Position = UDim2.fromOffset(r[1] - b.x0, r[2] - b.z0)
				slot.frame.Size = UDim2.fromOffset(r[3] - r[1], r[4] - r[2])
				local strong = picked or mark == best
				slot.frame.BackgroundColor3 = if picked then Atlas.bandColor(lv, level) else Theme.Brass.Bright
				slot.frame.BackgroundTransparency = if picked then TINT else TINT_GOOD
				-- (sized for this zoom, as the dots of a route)
				slot.stroke.Thickness = (if strong then 4 else 2.5) / scale
				slot.stroke.Transparency = if strong then 0 else 0.2
				slot.frame.Visible = true
			end
		end
		for i = used + 1, #pool do
			pool[i].frame.Visible = false
		end
	end
end

local function routes(parent: Frame): (lines: { { { number } } }, color: Color3, view: Ground.View) -> ()
	local b = WorldMapView.bounds()
	local ink = Theme.tint(UiPalette.map.plate)
	local dots: { Frame } = {}
	return function(lines, color, view)
		local used = 0
		local hw, hh = view.w / 2 / view.scale, view.h / 2 / view.scale
		for _, line in lines do
			local points = WorldMapView.dots(
				line,
				DOT_STEP / view.scale,
				view.x - hw * 1.5, -- a little past the view: a short drag finds the route there
				view.z - hh * 1.5,
				view.x + hw * 1.5,
				view.z + hh * 1.5,
				DOTS - used
			)
			for _, p in points do
				used += 1
				local dot: Frame = dots[used]
				if not dot then
					local made = Instance.new("Frame")
					made.AnchorPoint = Vector2.new(0.5, 0.5)
					made.BorderSizePixel = 0
					local corner = Instance.new("UICorner")
					corner.CornerRadius = UDim.new(0.5, 0)
					corner.Parent = made
					local stroke = Instance.new("UIStroke")
					stroke.Color = ink
					stroke.Thickness = 1.5
					stroke.Parent = made
					made.Parent = parent
					dots[used] = made
					dot = made
				end
				-- (sized for this zoom; while the zoom moves the dots grow with the ground)
				dot.Size = UDim2.fromOffset(DOT_SIZE / view.scale, DOT_SIZE / view.scale)
				dot.Position = UDim2.fromOffset(p[1] - b.x0, p[2] - b.z0)
				dot.BackgroundColor3 = color
				dot.Visible = true
			end
		end
		for i = used + 1, #dots do
			dots[i].Visible = false
		end
	end
end

function World.get(): World
	local known = built
	if known then
		return known
	end
	local b = WorldMapView.bounds()
	local canvas = Instance.new("Frame")
	canvas.Name = `Map_{WorldMapView.WORLD}`
	canvas.Size = UDim2.fromOffset(b.w, b.h)
	canvas.BackgroundColor3 = Theme.tint(UiPalette.map.sea)
	canvas.BorderSizePixel = 0
	local layers = {
		ground = layer(canvas, "Ground", 1),
		areas = layer(canvas, "Areas", 2),
		route = layer(canvas, "Route", 3),
		marks = layer(canvas, "Marks", 4),
	}
	layers.ground.ClipsDescendants = true
	local world: World = {
		cached = {
			mapId = WorldMapView.WORLD,
			canvas = canvas,
			scale = 1,
			sketch = { size = { x = b.w, z = b.h }, shapes = {}, icons = {} },
			layers = layers,
			icons = {},
			npcIcons = {},
			painted = nil,
			sketchLayer = nil,
			clusters = {},
			clusterButtons = {},
			onCluster = nil,
			origin = Vector2.new(b.cx, b.cz),
			zoneScale = nil,
		},
		ground = Ground.new(layers.ground),
		marks = Marks.new(layers.marks, Vector2.new(b.x0, b.z0)),
		tint = tints(layers.areas),
		route = routes(layers.route),
	}
	built = world
	return world
end

-- Drops the canvas (admin /mapcache clear, a rebuilt map).
function World.clearCache()
	local world = built
	if world then
		world.ground.destroy()
		world.cached.canvas:Destroy()
		built = nil
	end
	Atlas.clearCache()
end

return World
