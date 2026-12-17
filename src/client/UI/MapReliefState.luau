--!strict
-- Relief pictures of the maps for the world map and the minimap (2026-12-08, owner: "mapa jest nadal kwadratowa na
-- podglądzie M"). A map whose terrain the client can read (Logic/MapRelief: the Meadows and the shaped regions) and
-- that has no painted picture of its current shape (Logic/UiArt.paintedFrame) gets a picture of its land, rendered
-- here in slices of a few milliseconds per frame, then shown from an EditableImage (moved into plain DataModel
-- content when the engine allows, which frees the editable-memory budget). Until it is ready, or where the device
-- refuses an EditableImage, the views keep the sketch.
-- One job runs at a time: the last map asked for first (the minimap asks for the map the character is on, the world
-- map for the map it shows, `urgent` = a bigger slice while the window waits). A picture starts at SIZES[1] pixels per
-- side; on a device that rendered it fast (under SHARPEN[k] seconds of work per pixel) it is redrawn at the next size
-- in the background and swapped in when done (a phone keeps the first, a PC goes on to 1024: crisp at the closest
-- zooms). At most KEEP maps keep a picture (the least recently asked one goes first, never the one asked for last).
-- `Ready` changes whenever a picture appears, sharpens or goes: the views redraw from `content`.
-- S3 (open world map, audit R01 mapa-okno P1): small pictures (THUMB pixels a side) of every region for the world
-- view and the dimmed neighbours round a region, kept apart from the KEEP big ones (never evicted: a few of 64 KB) and
-- drawn only while no big picture waits; `thumb` gives the big picture where there is one.

local AssetService = game:GetService("AssetService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Fusion = require(ReplicatedStorage.Packages.Fusion)
local MapRelief = require(ReplicatedStorage.Shared.Logic.MapRelief)
local UiArt = require(ReplicatedStorage.Shared.Logic.UiArt)
local FrameProbe = require(script.Parent.Parent.Util.FrameProbe)

local scope = Fusion.scoped(Fusion)

local MapReliefState = {}

MapReliefState.SIZES = { 256, 512, 1024 } -- pixels per side, first to sharpest (256: about 8 studs a pixel)
MapReliefState.SHARPEN = { 25e-6, 15e-6 } -- seconds of work per pixel of size k under which size k + 1 is drawn
MapReliefState.SLICE = 0.002 -- seconds of work per frame
MapReliefState.URGENT_SLICE = 0.008 -- while the world map waits for the picture
MapReliefState.KEEP = 3 -- maps that keep a picture

MapReliefState.THUMB = 128 -- S3: pixels a side of a region's small picture (the world view)

MapReliefState.Ready = scope:Value(0)

type Entry = {
	mapId: string,
	asked: number, -- os.clock() of the last request (eviction order)
	urgent: boolean,
	job: MapRelief.Job?, -- the picture being drawn
	work: number, -- seconds spent on `job`
	side: number, -- pixels per side of the picture shown (0: none yet)
	image: EditableImage?, -- the picture while it is an EditableImage
	content: Content?, -- what the views show
	failed: boolean, -- the device refused an EditableImage: sketch only
}

local entries: { [string]: Entry } = {}
-- S3: the small pictures (no sharpening, no eviction)
type Thumb = { mapId: string, job: MapRelief.Job?, content: Content?, failed: boolean }
local thumbs: { [string]: Thumb } = {}
local connection: RBXScriptConnection? = nil

local function bump()
	MapReliefState.Ready:set(Fusion.peek(MapReliefState.Ready) + 1)
end

-- Whether `mapId` should get a relief: a terrain to read and no painted picture of the map as it is.
function MapReliefState.wanted(mapId: string): boolean
	return MapRelief.has(mapId) and UiArt.paintedFrame(mapId) == nil
end

-- The picture to show for `mapId`, nil until one is ready.
function MapReliefState.content(mapId: string): Content?
	local entry = entries[mapId]
	return if entry then entry.content else nil
end

-- Drops the picture of `mapId` (eviction).
local function drop(entry: Entry)
	entries[entry.mapId] = nil
	if entry.image then
		entry.image:Destroy()
	end
	entry.image, entry.content, entry.job = nil, nil, nil
end

local function evict()
	local kept = {}
	for _, entry in entries do
		if entry.content then
			table.insert(kept, entry)
		end
	end
	if #kept <= MapReliefState.KEEP then
		return
	end
	table.sort(kept, function(a, b)
		return a.asked > b.asked
	end)
	for i = MapReliefState.KEEP + 1, #kept do
		drop(kept[i])
	end
	bump()
end

-- Shows a finished job's bytes: an EditableImage, then (if the engine takes it) plain content in its place.
local function publish(entry: Entry, job: MapRelief.Job)
	local ok, image = pcall(function()
		return AssetService:CreateEditableImage({ Size = Vector2.new(job.size, job.size) })
	end)
	if not ok or not image then
		-- over the device's editable budget (or no Mesh / Image APIs): keep a smaller picture if there is one
		if entry.side == 0 then
			entry.failed = true
		end
		return
	end
	local editable = image :: EditableImage
	editable:WritePixelsBuffer(Vector2.zero, Vector2.new(job.size, job.size), job.pixels)
	local old = entry.image
	entry.image = editable
	entry.content = Content.fromObject(editable)
	entry.side = job.size
	if old then
		old:Destroy()
	end
	bump()
	evict()
	task.spawn(function()
		local moved, result, content = pcall(function()
			return AssetService:CreateDataModelContentAsync(Content.fromObject(editable))
		end)
		if moved and result == Enum.CreateContentResult.Success and content and entry.image == editable then
			entry.content = content :: Content
			entry.image = nil
			editable:Destroy()
			bump()
		end
	end)
end

-- The entry to work on: the last one asked for with a job to do.
local function nextEntry(): Entry?
	local best: Entry? = nil
	for _, entry in entries do
		if entry.job and not entry.failed and (best == nil or entry.asked > (best :: Entry).asked) then
			best = entry
		end
	end
	return best
end

-- S3: shows a finished small picture (an EditableImage, then plain content where the engine takes it).
local function publishThumb(thumb: Thumb, job: MapRelief.Job)
	local ok, image = pcall(function()
		return AssetService:CreateEditableImage({ Size = Vector2.new(job.size, job.size) })
	end)
	if not ok or not image then
		thumb.failed = true
		return
	end
	local editable = image :: EditableImage
	editable:WritePixelsBuffer(Vector2.zero, Vector2.new(job.size, job.size), job.pixels)
	thumb.content = Content.fromObject(editable)
	bump()
	task.spawn(function()
		local moved, result, content = pcall(function()
			return AssetService:CreateDataModelContentAsync(Content.fromObject(editable))
		end)
		if moved and result == Enum.CreateContentResult.Success and content then
			thumb.content = content :: Content
			editable:Destroy()
			bump()
		end
	end)
end

-- S3: one slice of a small picture's work; false when none waits.
local function stepThumb(): boolean
	for _, thumb in thumbs do
		local job = thumb.job
		if job and not thumb.failed then
			local ok, done = pcall(MapRelief.step, job, os.clock() + MapReliefState.URGENT_SLICE)
			if not ok then
				warn(`[MapRelief] {thumb.mapId} (small): {done}`)
				thumb.job = nil
				thumb.failed = true
			elseif done then
				thumb.job = nil
				publishThumb(thumb, job)
			end
			return true
		end
	end
	return false
end

local function onFrame()
	local entry = nextEntry()
	if not entry then
		if stepThumb() then
			return
		end
		if connection then
			connection:Disconnect()
			connection = nil
		end
		return
	end
	local job = entry.job :: MapRelief.Job
	local started = os.clock()
	local slice = if entry.urgent and entry.side == 0 then MapReliefState.URGENT_SLICE else MapReliefState.SLICE
	local ok, done = pcall(MapRelief.step, job, started + slice)
	entry.work += os.clock() - started
	if not ok then
		-- a terrain that cannot be read here: the sketch stays, once (no error every frame)
		warn(`[MapRelief] {entry.mapId}: {done}`)
		entry.job = nil
		entry.failed = entry.side == 0
		return
	end
	if not done then
		return
	end
	entry.job = nil
	entry.urgent = false
	local probe = FrameProbe.start()
	publish(entry, job)
	FrameProbe.stop("MapRelief.publish", probe)
	local k = table.find(MapReliefState.SIZES, job.size)
	local limit = if k then MapReliefState.SHARPEN[k] else nil
	if limit and not entry.failed and entry.side == job.size and entry.work / (job.size * job.size) < limit then
		entry.job = MapRelief.new(entry.mapId, MapReliefState.SIZES[(k :: number) + 1])
		entry.work = 0
	end
end

-- Asks for the relief of `mapId` (a map that does not want one is ignored). `urgent`: the world map waits for it.
function MapReliefState.request(mapId: string, urgent: boolean?)
	if not MapReliefState.wanted(mapId) then
		return
	end
	local entry = entries[mapId]
	if not entry then
		entry = {
			mapId = mapId,
			asked = 0,
			urgent = false,
			job = MapRelief.new(mapId, MapReliefState.SIZES[1]),
			work = 0,
			side = 0,
			image = nil,
			content = nil,
			failed = false,
		}
		entries[mapId] = entry
	end
	local e = entry :: Entry
	e.asked = os.clock()
	e.urgent = e.urgent or urgent == true
	if e.job and not e.failed and not connection then
		connection = RunService.Heartbeat:Connect(onFrame)
	end
end

-- S3: asks for the small picture of `mapId` (the world view; a map that does not want a relief is ignored).
function MapReliefState.requestThumb(mapId: string)
	if thumbs[mapId] or not MapReliefState.wanted(mapId) then
		return
	end
	thumbs[mapId] = { mapId = mapId, job = MapRelief.new(mapId, MapReliefState.THUMB), content = nil, failed = false }
	if not connection then
		connection = RunService.Heartbeat:Connect(onFrame)
	end
end

-- S3: the picture to show small for `mapId`: the big one when there is one, else the small one, nil until ready.
function MapReliefState.thumb(mapId: string): Content?
	local big = MapReliefState.content(mapId)
	if big then
		return big
	end
	local thumb = thumbs[mapId]
	return if thumb then thumb.content else nil
end

return MapReliefState
