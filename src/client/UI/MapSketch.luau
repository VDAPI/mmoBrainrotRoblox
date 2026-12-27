--!strict
-- Map sketches published by the server's WorldBuilder (ReplicatedStorage.MapSketches.<mapId>, JSON):
-- { size = {x, z}, shapes = { rect | circle | line }, icons = { {t, x, z, id} } } in map-relative studs.
-- `draw` renders a sketch into a Frame of size (size.x * scale, size.z * scale); north (-Z) is up.

local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local MapSketch = {}

export type Shape = {
	t: string,
	x: number?,
	z: number?,
	w: number?,
	h: number?,
	r: number?,
	p: { number }?,
	c: string,
}
export type Icon = { t: string, x: number, z: number, id: string? }
export type Sketch = { size: { x: number, z: number }, shapes: { Shape }, icons: { Icon } }

local cache: { [string]: Sketch } = {}

-- S3 painted map (style C, docs/wyglad/STYL.md): roads in warm brown-gold with a darker casing, roofs of the style's
-- dark slate and brown with an ink edge and a light ridge, walls of the light stone; `casing` draws a darker band under
-- a line (all casings of a sketch go first, so crossing roads join), `stroke` an ink edge round a shape.
type Style = { color: string, transparency: number, casing: string?, stroke: string? }

local COLORS: { [string]: Style } = {
	path = { color = "#BE9A5C", transparency = 0.05, casing = "#4A3420" },
	water = { color = "#3A6FA8", transparency = 0.05 },
	building = { color = "#4B3A35", transparency = 0, stroke = "#1A1410" },
	plaza = { color = "#A79E86", transparency = 0.35, stroke = "#4A4438" },
	wall = { color = "#8E8C88", transparency = 0, casing = "#2A2824" },
	hill = { color = "#3E5A30", transparency = 0.55 },
	arena = { color = "#A79E86", transparency = 0.25, stroke = "#3A3834" },
	ruins = { color = "#7E7B76", transparency = 0.3, stroke = "#3A3834" },
	floor = { color = "#5A5650", transparency = 0 },
	lava = { color = "#E8541A", transparency = 0 },
	forest = { color = "#1C3226", transparency = 0.55 },
	-- Starting city (S21, TownSketch): fields outside the walls, gardens and the cemetery inside.
	field = { color = "#B49A5A", transparency = 0.25 },
	garden = { color = "#4E6E36", transparency = 0.15 },
	cemetery = { color = "#465A3A", transparency = 0.1 },
	-- Whispering Meadows (S26): marsh, Bear Ravine (floor and walls), the Old Quarry terraces, bridges and jetties.
	marsh = { color = "#3E4A30", transparency = 0.3 },
	ravine = { color = "#4E4A40", transparency = 0.05 },
	ravineWall = { color = "#2E2C2A", transparency = 0.1 },
	quarry = { color = "#7E786C", transparency = 0.15 },
	quarryMid = { color = "#6C665C", transparency = 0.1 },
	quarryDeep = { color = "#5A554C", transparency = 0.05 },
	bridge = { color = "#A87C4C", transparency = 0, casing = "#3A2818" },
	-- Duskwood (S45): the Blood Cliffs (plateau and scarp), hollows, the Elder Tree, the ritual circle.
	plateau = { color = "#5A3E36", transparency = 0.45 },
	cliff = { color = "#6E2F2A", transparency = 0 },
	basin = { color = "#2A3424", transparency = 0.35 },
	elderTree = { color = "#4A3A2C", transparency = 0 },
	ritual = { color = "#5A3A6E", transparency = 0.1 },
	-- Ashen Wastes (S46): glowing and cold cracks, dune crests, mesas and spires, the pyramid, the dry lake bed.
	crack = { color = "#3A3436", transparency = 0.2 },
	dune = { color = "#A8885A", transparency = 0.25 },
	mesa = { color = "#7A3A30", transparency = 0.2 },
	crag = { color = "#5A2A24", transparency = 0 },
	pyramid = { color = "#C8B48A", transparency = 0 },
	drylake = { color = "#D6CFC0", transparency = 0.3 },
	-- Frost Peaks (S47): sheets of ice (lakes and the frozen brook), glaciers and their moraines, crevasses, ridges
	-- and the horn, ice-and-rock spires.
	ice = { color = "#C9E8F7", transparency = 0.05 },
	glacier = { color = "#9CCDE8", transparency = 0 },
	moraine = { color = "#8A847A", transparency = 0.2 },
	crevasse = { color = "#24425E", transparency = 0 },
	ridge = { color = "#4A4E56", transparency = 0.05 },
	spire = { color = "#5E646C", transparency = 0 },
	-- Large ground patches (S20): "ground:<Material>"
	["ground:Sand"] = { color = "#C9A870", transparency = 0.2 },
	["ground:Mud"] = { color = "#4A4232", transparency = 0.25 },
	["ground:Basalt"] = { color = "#3A3436", transparency = 0.3 },
	["ground:LeafyGrass"] = { color = "#3A5230", transparency = 0.35 },
	["ground:Ground"] = { color = "#7A6A4E", transparency = 0.35 },
	["ground:Snow"] = { color = "#EEF3F7", transparency = 0.3 },
	["ground:Glacier"] = { color = "#A8D8F0", transparency = 0.2 },
	["ground:Rock"] = { color = "#5A5650", transparency = 0.3 },
}

local BACKGROUND: { [string]: string } = {
	city = "#4F6A35",
	grass = "#56743A",
	forest = "#2E3B26",
	desert = "#8E8076", -- S46: the ash plain (was sand)
	snow = "#C9D6E3",
	cave = "#1E1C1A",
	crypt = "#16141C",
	dungeon = "#1E1C1A",
	indoor = "#08080A", -- the minimap's disc under a painted cave: its picture ends in black
}

function MapSketch.background(biome: string): Color3
	return Color3.fromHex(BACKGROUND[biome] or "#3A3A3A")
end

function MapSketch.isBuilt(mapId: string): boolean
	local folder = ReplicatedStorage:FindFirstChild("MapSketches")
	return folder ~= nil and folder:FindFirstChild(mapId) ~= nil
end

function MapSketch.get(mapId: string): Sketch?
	local cached = cache[mapId]
	if cached then
		return cached
	end
	local folder = ReplicatedStorage:FindFirstChild("MapSketches")
	local value = folder and folder:FindFirstChild(mapId)
	if not value or not value:IsA("StringValue") or value.Value == "" then
		return nil
	end
	local ok, decoded = pcall(function()
		return HttpService:JSONDecode(value.Value)
	end)
	if not ok or type(decoded) ~= "table" then
		return nil
	end
	cache[mapId] = decoded :: Sketch
	return decoded :: Sketch
end

local ROOF_RIDGE = "#8A7A6A" -- the light ridge line along a roof
local CASING_PX = 1 -- casing pixels on each side of a line

local function frame(
	parent: Instance,
	kind: string,
	position: Vector2,
	size: Vector2,
	rotation: number?,
	round: boolean,
	color: string?
)
	local style = COLORS[kind] or COLORS.floor
	local f = Instance.new("Frame")
	f.Name = kind
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.Position = UDim2.fromOffset(position.X, position.Y)
	f.Size = UDim2.fromOffset(math.max(1, size.X), math.max(1, size.Y))
	f.Rotation = rotation or 0
	f.BackgroundColor3 = Color3.fromHex(color or style.color)
	f.BackgroundTransparency = if color then 0.15 else style.transparency
	f.BorderSizePixel = 0
	if round then
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0.5, 0)
		corner.Parent = f
	end
	if style.stroke and not color then
		local stroke = Instance.new("UIStroke")
		stroke.Color = Color3.fromHex(style.stroke)
		stroke.Thickness = 1
		stroke.Transparency = 0.15
		stroke.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
		stroke.Parent = f
	end
	-- a roof: a light ridge along its long side, once the roof is big enough to show one
	if kind == "building" and not color and math.min(size.X, size.Y) >= 4 then
		local ridge = Instance.new("Frame")
		ridge.Name = "ridge"
		ridge.AnchorPoint = Vector2.new(0.5, 0.5)
		ridge.Position = UDim2.fromScale(0.5, 0.5)
		ridge.Size = if size.X >= size.Y then UDim2.new(1, -2, 0, 1) else UDim2.new(0, 1, 1, -2)
		ridge.BackgroundColor3 = Color3.fromHex(ROOF_RIDGE)
		ridge.BackgroundTransparency = 0.25
		ridge.BorderSizePixel = 0
		ridge.Parent = f
	end
	f.Parent = parent
end

-- 2026-12-08: shapes of the land itself, which a relief picture of the terrain (Logic/MapRelief) already shows: over
-- a relief the sketch draws only the rest (roads, bridges, buildings, walls, fields, forests).
local LAND: { [string]: boolean } = {
	hill = true,
	floor = true,
	water = true,
	marsh = true,
	ravine = true,
	ravineWall = true,
	quarry = true,
	quarryMid = true,
	quarryDeep = true,
	lava = true,
	plateau = true,
	cliff = true,
	basin = true,
	crack = true,
	dune = true,
	mesa = true,
	crag = true,
	drylake = true,
	ice = true,
	glacier = true,
	moraine = true,
	crevasse = true,
	ridge = true,
	spire = true,
}

-- Whether a shape of kind `kind` is drawn over a relief picture (not a shape of the land).
function MapSketch.overRelief(kind: string): boolean
	return not LAND[kind] and string.sub(kind, 1, 7) ~= "ground:"
end

-- Draws the static shapes of `sketch` into `parent` (already sized size * scale); with `only`, just the shapes whose
-- kind it accepts (MapSketch.overRelief over a relief picture).
function MapSketch.draw(parent: Instance, sketch: Sketch, scale: number, only: ((kind: string) -> boolean)?)
	local half = Vector2.new(sketch.size.x / 2, sketch.size.z / 2)
	local function point(x: number, z: number): Vector2
		return (Vector2.new(x, z) + half) * scale
	end
	-- Order: hills and floors first, then water, paths, buildings and walls on top.
	local order = {
		hill = 1,
		floor = 1,
		field = 1,
		marsh = 1,
		ravineWall = 1,
		quarry = 1,
		ravine = 2,
		quarryMid = 2,
		quarryDeep = 3,
		forest = 2,
		garden = 3,
		cemetery = 3,
		water = 3,
		plaza = 4,
		path = 4,
		arena = 5,
		ruins = 5,
		bridge = 5,
		building = 6,
		wall = 7,
	}
	local shapes = {}
	for _, shape in sketch.shapes do
		if not only or only(shape.c) then
			table.insert(shapes, shape)
		end
	end
	table.sort(shapes, function(a, b)
		local oa = if string.sub(a.c, 1, 7) == "ground:" then 0 else order[a.c] or 4
		local ob = if string.sub(b.c, 1, 7) == "ground:" then 0 else order[b.c] or 4
		return oa < ob
	end)
	-- casings under the lines first (all of them, so crossing roads join over their dark bands)
	for _, shape in shapes do
		local casing = (COLORS[shape.c] or COLORS.floor).casing
		if casing and shape.t == "line" and shape.p then
			local p = shape.p
			local width = math.max(2, (shape.w or 4) * scale) + 2 * CASING_PX
			for i = 1, #p - 3, 2 do
				local a, b = point(p[i], p[i + 1]), point(p[i + 2], p[i + 3])
				local delta = b - a
				frame(
					parent,
					shape.c,
					(a + b) / 2,
					Vector2.new(delta.Magnitude + width, width),
					math.deg(math.atan2(delta.Y, delta.X)),
					false,
					casing
				)
			end
		end
	end
	for _, shape in shapes do
		if shape.t == "rect" and shape.x and shape.z and shape.w and shape.h then
			frame(
				parent,
				shape.c,
				point(shape.x, shape.z),
				Vector2.new(shape.w, shape.h) * scale,
				shape.r and -shape.r,
				false
			)
		elseif shape.t == "circle" and shape.x and shape.z and shape.r then
			local d = shape.r * 2 * scale
			frame(parent, shape.c, point(shape.x, shape.z), Vector2.new(d, d), 0, true)
		elseif shape.t == "line" and shape.p then
			local p = shape.p
			local width = math.max(2, (shape.w or 4) * scale)
			for i = 1, #p - 3, 2 do
				local a, b = point(p[i], p[i + 1]), point(p[i + 2], p[i + 3])
				local delta = b - a
				frame(
					parent,
					shape.c,
					(a + b) / 2,
					Vector2.new(delta.Magnitude + width, width),
					math.deg(math.atan2(delta.Y, delta.X)),
					false
				)
			end
		end
	end
end

-- Drops the cached sketches (admin /mapcache clear).
function MapSketch.clearCache()
	table.clear(cache)
end

-- Map-relative position -> pixel inside a drawn sketch.
function MapSketch.toPixel(sketch: Sketch, scale: number, x: number, z: number): Vector2
	return (Vector2.new(x, z) + Vector2.new(sketch.size.x / 2, sketch.size.z / 2)) * scale
end

-- Pixel inside a drawn sketch -> map-relative position (S25: map clicks).
function MapSketch.fromPixel(sketch: Sketch, scale: number, pixel: Vector2): (number, number)
	return pixel.X / scale - sketch.size.x / 2, pixel.Y / scale - sketch.size.z / 2
end

return MapSketch
