--!strict
-- The ground of the one world's canvas (owner 2026-12-25): the painted picture (Data/WorldPicture): the overview under
-- everything and, from the middle zoom on, only the sharper tiles the view touches, each coming in as it has loaded.
-- Without an overview (no id yet, or an image that does not load) the world is drawn from its data instead: the relief
-- or the sketch of every map at its place (UI/MapReliefState, UI/MapSketch) and the walked ways between them.

local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local Lands = require(ReplicatedStorage.Shared.Data.Lands)
local MapReliefState = require(script.Parent.Parent.Parent.MapReliefState)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local MapSketch = require(script.Parent.Parent.Parent.MapSketch)
local Theme = require(script.Parent.Parent.Parent.Theme)
local UiPalette = require(ReplicatedStorage.Shared.Data.UiPalette)
local WorldMapView = require(ReplicatedStorage.Shared.Logic.WorldMapView)
local WorldPicture = require(ReplicatedStorage.Shared.Data.WorldPicture)

local Ground = {}

export type View = { x: number, z: number, scale: number, w: number, h: number }
export type Api = {
	-- The pieces a resting view needs (the window calls it with the marks' layout).
	update: (view: View) -> (),
	destroy: () -> (),
}

local FADE = TweenInfo.new(0.2, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
local ROAD_LIGHT = Theme.tint(UiPalette.map.cluster)
local ROAD_EDGE = Theme.tint(UiPalette.map.plate)
local ROAD_WIDTH = 9 -- studs: no way is drawn thinner

local function square(parent: Instance, name: string, x: number, z: number, w: number, h: number, zIndex: number): Frame
	local b = WorldMapView.bounds()
	local f = Instance.new("Frame")
	f.Name = name
	f.Position = UDim2.fromOffset(x - b.x0, z - b.z0)
	f.Size = UDim2.fromOffset(w, h)
	f.BackgroundTransparency = 1
	f.BorderSizePixel = 0
	f.ZIndex = zIndex
	f.Parent = parent
	return f
end

-- Drawn from the data ------------------------------------------------------------------------------------------------

local function road(
	parent: Instance,
	ax: number,
	ay: number,
	bx: number,
	by: number,
	width: number,
	color: Color3,
	z: number
)
	local dx, dy = bx - ax, by - ay
	local f = Instance.new("Frame")
	f.AnchorPoint = Vector2.new(0.5, 0.5)
	f.Position = UDim2.fromOffset((ax + bx) / 2, (ay + by) / 2)
	f.Size = UDim2.fromOffset(math.sqrt(dx * dx + dy * dy) + width, width)
	f.Rotation = math.deg(math.atan2(dy, dx))
	f.BackgroundColor3 = color
	f.BorderSizePixel = 0
	f.ZIndex = z
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = f
	f.Parent = parent
end

type Land = { region: WorldMapView.Region, frame: Frame, relief: ImageLabel?, drawn: boolean }

local function drawn(parent: Frame): Api
	local b = WorldMapView.bounds()
	local holder = square(parent, "Drawn", b.x0, b.z0, b.w, b.h, 1)
	for _, land in Lands.list do
		local map = Maps.get(land.map)
		local f = square(holder, land.id, land.x - land.hx, land.z - land.hz, land.hx * 2, land.hz * 2, 1)
		f.BackgroundTransparency = 0
		f.BackgroundColor3 = MapSketch.background(if map then map.biome else "grass")
	end
	local lands: { Land } = {}
	local function sketch(land: Land)
		land.drawn = true
		local data = MapSketch.get(land.region.id)
		if data then
			local f = square(
				holder,
				`Sketch_{land.region.id}`,
				land.region.cx - data.size.x / 2,
				land.region.cz - data.size.z / 2,
				data.size.x,
				data.size.z,
				4
			)
			MapSketch.draw(f, data, 1, if land.relief then MapSketch.overRelief else nil)
		end
	end
	for _, region in WorldMapView.regions() do
		local map = Maps.get(region.id)
		local side = region.side
		local f = square(holder, region.id, region.cx - side / 2, region.cz - side / 2, side, side, 2)
		f.BackgroundTransparency = 0
		f.BackgroundColor3 = MapSketch.background(if map then map.biome else "grass")
		local relief: ImageLabel? = nil
		if MapReliefState.wanted(region.id) then
			MapReliefState.requestThumb(region.id)
			local image = Instance.new("ImageLabel")
			image.Name = "Relief"
			image.Size = UDim2.fromScale(1, 1)
			image.BackgroundTransparency = 1
			image.ScaleType = Enum.ScaleType.Stretch
			image.Visible = false
			image.Parent = f
			relief = image
		end
		local land: Land = { region = region, frame = f, relief = relief, drawn = false }
		table.insert(lands, land)
		if not relief then
			sketch(land) -- the city has no relief: its streets are its picture from afar too
		end
	end
	for _, way in WorldMapView.roads() do
		local width = math.max(ROAD_WIDTH, way.half * 0.5)
		for pass = 1, 2 do
			for i = 2, #way.pts do
				local p, q = way.pts[i - 1], way.pts[i]
				road(
					holder,
					p[1] - b.x0,
					p[2] - b.z0,
					q[1] - b.x0,
					q[2] - b.z0,
					if pass == 1 then width + 3 else width,
					if pass == 1 then ROAD_EDGE else ROAD_LIGHT,
					2 + pass
				)
			end
		end
	end
	local function repaint()
		for _, land in lands do
			local image = land.relief
			local content = if image then MapReliefState.thumb(land.region.id) else nil
			if image and content then
				image.ImageContent = content
			end
			if image then
				image.Visible = content ~= nil
			end
		end
	end
	repaint()
	local scope = Fusion.scoped(Fusion)
	scope:Observer(MapReliefState.Ready):onChange(repaint)
	return {
		update = function(view: View)
			if view.scale < WorldMapView.TILES_FROM then
				return
			end
			-- close up: the full picture of the land in the middle, the roads and buildings of those in view
			MapReliefState.request(WorldMapView.regionAt(view.x, view.z), true)
			local hw, hh = view.w / 2 / view.scale, view.h / 2 / view.scale
			for _, land in lands do
				local r = land.region
				if
					not land.drawn
					and math.abs(r.cx - view.x) < r.side / 2 + hw
					and math.abs(r.cz - view.z) < r.side / 2 + hh
				then
					sketch(land)
				end
			end
		end,
		destroy = function()
			Fusion.doCleanup(scope)
			holder:Destroy()
		end,
	}
end

-- The painted picture ------------------------------------------------------------------------------------------------

type Piece = { tile: WorldPicture.Tile, image: ImageLabel, shown: boolean, loading: RBXScriptConnection? }

local function picture(
	parent: Instance,
	name: string,
	x: number,
	z: number,
	w: number,
	h: number,
	zIndex: number
): ImageLabel
	local b = WorldMapView.bounds()
	local image = Instance.new("ImageLabel")
	image.Name = name
	image.Position = UDim2.fromOffset(x - b.x0, z - b.z0)
	image.Size = UDim2.fromOffset(w, h)
	image.BackgroundTransparency = 1
	image.ScaleType = Enum.ScaleType.Stretch
	image.ZIndex = zIndex
	image.Parent = parent
	return image
end

local function painted(parent: Frame, onFail: () -> ()): Api
	local b = WorldMapView.bounds()
	local overview = picture(parent, "Overview", b.x0, b.z0, b.w, b.h, 1)
	overview.Image = WorldPicture.overview
	local gone = false
	task.defer(function() -- `onFail` needs this ground returned first
		local failed = false
		pcall(function()
			ContentProvider:PreloadAsync({ overview }, function(_, status: Enum.AssetFetchStatus)
				failed = status ~= Enum.AssetFetchStatus.Success
			end)
		end)
		if failed and not gone then
			warn("[WorldMap] the world's picture did not load")
			onFail()
		end
	end)
	local pieces: { Piece } = {}
	local function piece(tile: WorldPicture.Tile, name: string, zIndex: number): Piece
		local image = picture(parent, name, tile.x, tile.z, tile.w, tile.h, zIndex)
		image.Visible = false
		return { tile = tile, image = image, shown = false, loading = nil }
	end
	for i, tile in WorldPicture.tiles do
		pieces[i] = piece(tile, `Tile{i}`, 2)
	end
	local city = piece(WorldPicture.city, "City", 3)
	local function show(p: Piece, on: boolean)
		if p.shown == on or p.tile.id == "" then
			return
		end
		p.shown = on
		if p.loading then
			p.loading:Disconnect()
			p.loading = nil
		end
		local image = p.image
		image.Visible = on
		if not on then
			image.Image = "" -- lets its memory go
			return
		end
		image.ImageTransparency = 1
		image.Image = p.tile.id
		local function fadeIn()
			TweenService:Create(image, FADE, { ImageTransparency = 0 }):Play()
		end
		if image.IsLoaded then
			fadeIn()
		else
			p.loading = image:GetPropertyChangedSignal("IsLoaded"):Connect(function()
				if image.IsLoaded and p.loading then
					p.loading:Disconnect()
					p.loading = nil
					fadeIn()
				end
			end)
		end
	end
	return {
		update = function(view: View)
			local tiles, cityToo = WorldMapView.tiles(view.x, view.z, view.scale, view.w, view.h)
			for i, p in pieces do
				show(p, tiles[i] == true)
			end
			show(city, cityToo)
		end,
		destroy = function()
			gone = true
			for _, p in pieces do
				show(p, false)
			end
			show(city, false)
			parent:ClearAllChildren()
		end,
	}
end

function Ground.new(parent: Frame): Api
	if WorldPicture.overview == "" then
		return drawn(parent)
	end
	local now: Api
	now = painted(parent, function()
		now.destroy()
		now = drawn(parent)
	end)
	return {
		update = function(view: View)
			now.update(view)
		end,
		destroy = function()
			now.destroy()
		end,
	}
end

return Ground
