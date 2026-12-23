--!strict
-- Builds the world at server start (ARCHITECTURE §8): every map with buildMode "generated" and a module in
-- World/Layouts is built into Workspace.World.<mapId> plus Roblox terrain. The layouts use World/Build
-- (terrain, zones, spawn points, sketch) and World/Prefabs (placeholder props). Collected per map:
--   * portals (registry for TravelService), gathering node placements (GatherService),
--   * a sketch (paths, water, buildings, icons) published as JSON in ReplicatedStorage.MapSketches.<mapId>
--     for the minimap and the world map.
-- `rebuild(mapId)` clears the map's terrain region and builds it again (admin /rebuild).
--
-- S45: maps with `buildLate = true` in Data/Maps (the shaped regions: Duskwood, later S46/S47; caves and dungeons
-- may join when the start grows) are skipped by `build()` and built by `buildLate()` after every service started
-- (WorldService.Start), with a pause after every ~10 ms of work (ctx.pace). Until a map is done, `built[id]` is
-- false and its MapSketches.<id> missing: portals show "Soon", TravelService refuses, a character saved there
-- waits (WorldService.WaitBuilt). `MapBuilt` fires (mapId) after every map built in the background or rebuilt;
-- GatherService places that map's nodes on it.

local HttpService = game:GetService("HttpService")
local ServerStorage = game:GetService("ServerStorage")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Stats = game:GetService("Stats")
local Workspace = game:GetService("Workspace")

local Build = require(script.Parent.Build)
local FieldWatchPosts = require(script.Parent.FieldWatchPosts)
local FillerWriter = require(script.Parent.FillerWriter)
local LandWriter = require(script.Parent.LandWriter)
local PassWriter = require(script.Parent.PassWriter)
local TunnelWriter = require(script.Parent.TunnelWriter)
local WorldModelWriter = require(script.Parent.WorldModelWriter)
local TerrainWriter = require(script.Parent.TerrainWriter)
local Config = require(ReplicatedStorage.Shared.Config)
local Log = require(ReplicatedStorage.Shared.Util.Log)
local MapLooks = require(ReplicatedStorage.Shared.Data.MapLooks)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local Signal = require(ReplicatedStorage.Packages.Signal)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldPerf = require(ReplicatedStorage.Shared.Logic.WorldPerf)

local log = Log.new("WorldBuilder")

local WorldBuilder = {}

export type Placement = { map: string, kind: string, x: number, z: number }
export type Portal = { id: string, map: string, target: string, position: Vector3, arrive: { x: number, z: number }? }

WorldBuilder.FLOOR_TOP = 0
WorldBuilder.built = {} :: { [string]: boolean }
WorldBuilder.placements = {} :: { Placement }
WorldBuilder.portals = {} :: { [string]: Portal }
WorldBuilder.partCounts = {} :: { [string]: number } -- parts per built map (/perf, S20)
WorldBuilder.late = {} :: { string } -- S45: maps waiting for the background build, in build order
WorldBuilder.lateSeconds = {} :: { [string]: number } -- S45: wall-clock seconds of each background build
WorldBuilder.MapBuilt = Signal.new() -- S45: (mapId) after a background build or a rebuild
-- 2026-12-08: the longest stretch a paced build ran without a pause, and the map it was in. Logged after the startup
-- build; a live server kills the script past its limit (about 10 s there, often twice as slow as Studio).
WorldBuilder.longestRun = { seconds = 0, map = "" }
-- Open world S1 measurement (Logic/WorldPerf, docs/zespol/swiat/S1-POMIAR.md): per-map wall seconds and terrain work
-- seconds of the last build, and the times of the startup and background builds, for one "[S1 pomiar]" log line.
WorldBuilder.mapSeconds = {} :: { [string]: number }
WorldBuilder.mapTerrain = {} :: { [string]: number }
WorldBuilder.timing = { started = 0, startup = 0, late = 0, ready = 0 }

-- Work slice of a background build before it yields a frame.
local SLICE = 0.010
local STARTUP_SLICE = 0.25 -- the startup build may hog the server longer per frame: nobody is playing yet
local LONG_RUN = 2 -- seconds without a pause that earn a warning in the log (a live server is about twice as slow)
local building = "" -- the map being built (for longestRun)

local function layoutModule(mapId: string): ModuleScript?
	local folder = script.Parent:FindFirstChild("Layouts")
	local module = folder and folder:FindFirstChild(mapId)
	return if module and module:IsA("ModuleScript") then module else nil
end

local function sketchFolder(): Folder
	local folder = ReplicatedStorage:FindFirstChild("MapSketches")
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "MapSketches"
		folder.Parent = ReplicatedStorage
	end
	return folder :: Folder
end

local function round(n: number): number
	return math.floor(n + 0.5)
end

-- Compacts the sketch (whole studs) and publishes it.
local function publishSketch(ctx: Build.Context)
	local shapes = {}
	for _, shape in ctx.sketch.shapes do
		local s = table.clone(shape) :: any
		for key, value in s do
			if type(value) == "number" then
				s[key] = round(value)
			end
		end
		if s.p then
			local points = {}
			for i, v in s.p do
				points[i] = round(v)
			end
			s.p = points
		end
		table.insert(shapes, s)
	end
	-- Trees as forest patches (S20): 80-stud cells with 3+ trees become one circle each.
	local cells: { [string]: { number } } = {}
	for _, tree in ctx.trees do
		local key = `{math.floor(tree[1] / 80)}:{math.floor(tree[2] / 80)}`
		local cell = cells[key] or { 0, 0, 0 }
		cell[1] += tree[1]
		cell[2] += tree[2]
		cell[3] += 1
		cells[key] = cell
	end
	for _, cell in cells do
		if cell[3] >= 3 then
			table.insert(shapes, {
				t = "circle",
				x = round(cell[1] / cell[3]),
				z = round(cell[2] / cell[3]),
				r = round(math.min(60, 22 + cell[3] * 4)),
				c = "forest",
			})
		end
	end
	local icons = {}
	for _, icon in ctx.sketch.icons do
		table.insert(icons, { t = icon.t, x = round(icon.x), z = round(icon.z), id = icon.id })
	end
	for _, node in ctx.nodes do
		table.insert(icons, { t = "node", x = round(node.x), z = round(node.z), id = node.kind })
	end
	local value = sketchFolder():FindFirstChild(ctx.map.id) :: StringValue?
	if not value then
		local created = Instance.new("StringValue")
		created.Name = ctx.map.id
		created.Parent = sketchFolder()
		value = created
	end
	assert(value, "sketch value missing")
	value.Value = HttpService:JSONEncode({ size = ctx.map.size, shapes = shapes, icons = icons })
end

local function collect(ctx: Build.Context, nodes: boolean)
	if nodes then
		for _, node in ctx.nodes do
			table.insert(WorldBuilder.placements, { map = ctx.map.id, kind = node.kind, x = node.x, z = node.z })
		end
	end
	for _, model in ctx.folder:GetChildren() do
		if model:IsA("Model") then
			local id = model:GetAttribute("PortalId")
			local target = model:GetAttribute("TargetMap")
			if type(id) == "string" and type(target) == "string" and model.PrimaryPart then
				local ax, az = model:GetAttribute("ArriveX"), model:GetAttribute("ArriveZ")
				WorldBuilder.portals[id] = {
					id = id,
					map = ctx.map.id,
					target = target,
					position = model.PrimaryPart.Position,
					arrive = if type(ax) == "number" and type(az) == "number" then { x = ax, z = az } else nil,
				}
			end
		end
	end
end

local function buildMap(map: Maps.MapDef, root: Instance, nodes: boolean, pace: (() -> ())?): boolean
	local module = layoutModule(map.id)
	if map.buildMode ~= "generated" or not module then
		return false
	end
	local started = os.clock()
	local terrainBefore = TerrainWriter.totals.seconds
	building = map.id
	local ctx = Build.new(map, root)
	ctx.pace = pace
	local layout = (require :: any)(module) :: (Build.Context) -> ()
	local ok, err = pcall(function()
		layout(ctx)
	end)
	if not ok then
		log:error("layout %s failed: %s", map.id, tostring(err))
		return false
	end
	collect(ctx, nodes)
	publishSketch(ctx)
	WorldBuilder.built[map.id] = true
	local seconds = os.clock() - started
	log:info("built %s in %.2f s (%d parts, %d nodes)", map.id, seconds, ctx.parts, #ctx.nodes)
	WorldBuilder.partCounts[map.id] = ctx.parts
	WorldBuilder.mapSeconds[map.id] = seconds
	WorldBuilder.mapTerrain[map.id] = TerrainWriter.totals.seconds - terrainBefore
	local limit = map.maxParts or Config.MaxPartsPerMap
	if ctx.parts > limit then
		log:warn("map %s has %d parts (limit %d)", map.id, ctx.parts, limit)
	end
	return true
end

local function clearTerrain(map: Maps.MapDef)
	-- open world S1: a map of the continuous world clears only its own square (its neighbours' edges touch it; the
	-- writer rewrites the margin it owns)
	local pad = if WorldLayout.isOpen(map.id) then 0 else 400
	local size = Vector3.new(map.size.x + pad, 400, map.size.z + pad)
	local centre = Vector3.new(map.offset.x, map.offset.y + 120, map.offset.z)
	Workspace.Terrain:FillBlock(CFrame.new(centre), size, Enum.Material.Air)
end

-- Removes a Baseplate left in the place file (S21): the default 2048 x 16 x 2048 plate with its top at y = 0
-- would cover the city's river and moat (water at -1.5) and every valley below 0. Anything else the game
-- does not create is left alone, except other huge flat slabs lying near y = 0 (a renamed baseplate).
local function removeBaseplate()
	for _, child in Workspace:GetChildren() do
		local slab = child:IsA("BasePart")
			and child.Size.X >= 500
			and child.Size.Z >= 500
			and child.Size.Y <= 40
			and math.abs(child.Position.Y + child.Size.Y / 2) < 4
		if child:IsA("BasePart") and (child.Name == "Baseplate" or slab) then
			log:warn("removed %s (%s) from Workspace: it would cover the city terrain", child.Name, child.ClassName)
			child:Destroy()
		end
	end
end

-- 2026-12-09 (owner: floating on invisible things in the city): work folders left in Workspace by imports (named
-- "_...", e.g. _StareImporty: old outfit sources whose invisible RootParts collide over the city's centre) go to
-- ServerStorage at start, so nothing the game does not build stands in the world.
local function stashWorkFolders()
	for _, child in Workspace:GetChildren() do
		if child:IsA("Folder") and string.sub(child.Name, 1, 1) == "_" then
			log:warn("moved %s from Workspace to ServerStorage: an import work folder", child.Name)
			child.Parent = ServerStorage
		end
	end
end

-- Pacer of a build: yields a frame once `slice` seconds (default SLICE) of work passed since the last pause.
local function pacer(slice: number?): () -> ()
	local limit = slice or SLICE
	local last = os.clock()
	return function()
		local run = os.clock() - last
		if run >= limit then
			if run > WorldBuilder.longestRun.seconds then
				WorldBuilder.longestRun = { seconds = run, map = building }
			end
			task.wait()
			last = os.clock()
		end
	end
end

-- Whether a map belongs on a server of `mode` (S127): world servers build every map without `serverModes`; an arena
-- or tournament server builds only the maps that list its mode (arena_pit).
local function forMode(map: Maps.MapDef, mode: string): boolean
	if mode == "world" then
		return map.serverModes == nil
	end
	return map.serverModes ~= nil and table.find(map.serverModes, mode) ~= nil
end

-- Open world S1 measurement: one "[S1 pomiar]" line once every map stands (Logic/WorldPerf.startupLine). Reads only
-- what the builds recorded and the engine's memory counters; changes nothing.
local MEMORY_TAGS = { "TerrainVoxels", "PhysicsParts", "PhysicsCollision", "Instances", "LuaHeap" }

local function logSummary(mode: string)
	local maps: { WorldPerf.MapRow } = {}
	for id, seconds in WorldBuilder.mapSeconds do
		table.insert(maps, {
			id = id,
			seconds = seconds,
			parts = WorldBuilder.partCounts[id] or 0,
			terrain = WorldBuilder.mapTerrain[id] or 0,
			late = WorldBuilder.lateSeconds[id] ~= nil,
		})
	end
	local memory: number? = nil
	pcall(function()
		memory = Stats:GetTotalMemoryUsageMb()
	end)
	local tags = {}
	for _, name in MEMORY_TAGS do
		local ok, mb = pcall(function(): number
			return Stats:GetMemoryUsageMbForTag((Enum.DeveloperMemoryTag :: any)[name])
		end)
		if ok and type(mb) == "number" then
			table.insert(tags, { name = name, mb = mb })
		end
	end
	local t = WorldBuilder.timing
	print(WorldPerf.startupLine({ -- the line starts with WorldPerf.PREFIX
		proto = true, -- owner 2026-12-17: the one world is the only layout
		mode = mode,
		startup = t.startup,
		late = t.late,
		ready = t.ready,
		terrain = TerrainWriter.totals.seconds,
		blocks = TerrainWriter.totals.blocks,
		longest = WorldBuilder.longestRun,
		memory = memory,
		tags = tags,
		maps = maps,
	}))
end

-- Builds every map into Workspace.World (idempotent: rebuilds if already present).
-- Live servers kill a script that runs without yielding for too long ("Script timeout: exhausted allowed
-- execution time", first publish 2026-10-14), so the startup build pauses for a frame every STARTUP_SLICE seconds.
-- S127: `mode` (Arena/ServerMode, default "world") picks the maps; servers of another mode build no late maps.
function WorldBuilder.build(mode: string?): Folder
	local serverMode = mode or "world"
	removeBaseplate()
	stashWorkFolders()
	local existing = Workspace:FindFirstChild("World")
	if existing then
		existing:Destroy()
	end
	-- terrain colours shared by every map (Data/MapLooks; the client tints a map's own on entering it)
	for name, color in MapLooks.TERRAIN_COLORS do
		Workspace.Terrain:SetMaterialColor((Enum.Material :: any)[name], Color3.fromHex(color))
	end
	local root = Instance.new("Folder")
	root.Name = "World"
	root.Parent = Workspace
	local started = os.clock()
	WorldBuilder.timing.started = started
	local ids = {}
	for id in Maps.byId do
		table.insert(ids, id)
	end
	table.sort(ids)
	table.clear(WorldBuilder.late)
	local pace = pacer(STARTUP_SLICE)
	local count = 0
	for _, id in ids do
		local map = Maps.get(id)
		if not map or not forMode(map, serverMode) then
			continue
		end
		if map.buildLate and layoutModule(id) and serverMode == "world" then
			table.insert(WorldBuilder.late, id)
		else
			if buildMap(map, root, true, pace) then
				count += 1
			end
			pace()
		end
	end
	log:info(
		"world built for mode %s: %d maps in %.2f s (%d maps left for the background)",
		serverMode,
		count,
		os.clock() - started,
		#WorldBuilder.late
	)
	WorldBuilder.timing.startup = os.clock() - started
	local run = WorldBuilder.longestRun
	if run.seconds > LONG_RUN then
		log:warn("longest run without a pause: %.2f s in %s (split that step with ctx.pace)", run.seconds, run.map)
	else
		log:info("longest run without a pause: %.2f s in %s", run.seconds, run.map)
	end
	if serverMode ~= "world" then
		WorldBuilder.timing.ready = os.clock() - started
		logSummary(serverMode) -- no background build on this server (WorldService.Start)
	end
	return root
end

-- Builds the maps left by `build()` one after another, yielding between slices of work (S45). Called once from
-- WorldService.Start; returns when every late map is built.
function WorldBuilder.buildLate()
	local root = Workspace:FindFirstChild("World")
	if not root then
		return
	end
	local lateStarted = os.clock()
	-- open world S2: the filler mountains between the maps' squares and their walls (World/FillerWriter). First: they
	-- keep every column that is not theirs, so the passes and the late maps write their own ground over them after
	do
		local started = os.clock()
		building = "filler"
		local ok, err = pcall(FillerWriter.writeAll, root, pacer())
		if ok then
			WorldBuilder.lateSeconds.filler = os.clock() - started
		else
			log:error("open world filler failed: %s", tostring(err))
		end
	end
	-- open world S1: the walked passes' strips between the maps, their walls, the city edge's gaps
	-- (World/PassWriter; the strips need no map but the city's folder for the edge)
	if WorldBuilder.built.city then
		local started = os.clock()
		building = "passes"
		local ok, err = pcall(PassWriter.writeAll, root, pacer())
		if ok then
			WorldBuilder.lateSeconds.passes = os.clock() - started
		else
			log:error("open world passes failed: %s", tostring(err))
		end
	end
	-- open world S4: the lands a map owns outside its square (World/LandWriter; Mill Vale behind the city's west and
	-- south gates), after the filler and the passes so their ground wins over the filler's margin
	do
		local started = os.clock()
		building = "lands"
		local ok, err = pcall(LandWriter.writeAll, root, pacer())
		if ok then
			WorldBuilder.lateSeconds.lands = os.clock() - started
		else
			log:error("open world lands failed: %s", tostring(err))
		end
	end
	for _, id in table.clone(WorldBuilder.late) do
		local map = Maps.get(id)
		if map and not WorldBuilder.built[id] then
			local started = os.clock()
			if buildMap(map, root, true, pacer()) then
				local seconds = os.clock() - started
				WorldBuilder.lateSeconds[id] = seconds
				log:info("background %s built in %.2f s", id, seconds)
				WorldBuilder.MapBuilt:Fire(id)
			end
		end
	end
	table.clear(WorldBuilder.late)
	-- open world S5: the tunnel ways cut through what the maps and the filler wrote (World/TunnelWriter), so last
	do
		local started = os.clock()
		building = "tunnels"
		local ok, err = pcall(TunnelWriter.writeAll, root, pacer())
		if ok then
			WorldBuilder.lateSeconds.tunnels = os.clock() - started
		else
			log:error("open world tunnels failed: %s", tostring(err))
		end
	end
	-- open world: the landmark models of the regions and passes (World/WorldModelWriter) once every terrain stands
	do
		building = "models"
		local ok, err = pcall(WorldModelWriter.writeAll, root, pacer())
		if not ok then
			log:error("open world models failed: %s", tostring(err))
		end
	end
	-- owner 2026-12-17 (PLAN §14 "Straż pól"): the field watch towers' placeholders where the Blender tower does not
	-- stand yet (World/FieldWatchPosts; silent on any failure)
	pcall(FieldWatchPosts.build, root)
	WorldBuilder.timing.late = os.clock() - lateStarted
	WorldBuilder.timing.ready = os.clock() - WorldBuilder.timing.started
	WorldBuilder.auditInvisible(root)
	logSummary("world")
end

-- 2026-12-09 (owner: floating on invisible things): the invisible parts that collide, by name, except the intended
-- ones (map edge walls, a portal's unseen pillars, a sign's post and board, a kit model's kept hidden pieces,
-- Logic/KitCollision). Run once every map stands; a warning in the Output names what to look at.
-- 2026-12-16 (Studio, plan B): the collision pieces of the whole Blender buildings and bridges ("Collide" in
-- TownModelCollision_*, Util/TownModels) and the gates' barriers ("Barrier", Logic/TownGen/Structures) are intended too.
local INTENDED_INVISIBLE: { [string]: boolean } = {
	Boundary = true,
	Pillar = true,
	Lintel = true,
	Post = true,
	Board = true,
	Collide = true,
	Barrier = true,
	BridgeRail = true,
}

function WorldBuilder.auditInvisible(root: Instance): { [string]: number }
	local found: { [string]: number } = {}
	local seen = 0
	for _, d in root:GetDescendants() do
		seen += 1
		if seen % 5000 == 0 then
			task.wait()
		end
		if
			d:IsA("BasePart")
			and d.CanCollide
			and d.Transparency >= 0.95
			and not INTENDED_INVISIBLE[d.Name]
			and d:GetAttribute("KitHidden") ~= true
		then
			found[d.Name] = (found[d.Name] or 0) + 1
		end
	end
	local names = {}
	for name, n in found do
		table.insert(names, `{name} x{n}`)
	end
	if #names > 0 then
		table.sort(names)
		log:warn("invisible parts that collide (players can stand on them): %s", table.concat(names, ", "))
	end
	return found
end

-- Rebuilds one map in place (admin). Gathering nodes and NPCs are owned by their services and stay.
function WorldBuilder.rebuild(mapId: string): boolean
	local map = Maps.get(mapId)
	local root = Workspace:FindFirstChild("World")
	if not map or not root then
		return false
	end
	local old = root:FindFirstChild(mapId)
	if old then
		old:Destroy()
	end
	clearTerrain(map)
	local portals = {}
	for id, portal in WorldBuilder.portals do
		if portal.map ~= mapId then
			portals[id] = portal
		end
	end
	WorldBuilder.portals = portals
	-- Gathering node models are owned by GatherService and stay in place.
	local ok = buildMap(map, root, false)
	if ok and PassWriter.touches(mapId) then
		-- open world S1: the cleared square reached into a pass's strip; the city's edge wall stands uncut again
		local done, err = pcall(PassWriter.writeAll, root, pacer())
		if not done then
			log:error("open world passes failed after rebuilding %s: %s", mapId, tostring(err))
		end
	end
	if ok and LandWriter.touches(mapId) then
		-- open world S4: the cleared square reached into a land (World/LandWriter)
		local done, err = pcall(LandWriter.writeAll, root, pacer())
		if not done then
			log:error("open world lands failed after rebuilding %s: %s", mapId, tostring(err))
		end
	end
	if ok and TunnelWriter.touches(mapId) then
		-- open world S5: the map's terrain and walls came back whole over its tunnels
		local done, err = pcall(TunnelWriter.writeAll, root, pacer())
		if not done then
			log:error("open world tunnels failed after rebuilding %s: %s", mapId, tostring(err))
		end
	end
	if ok then
		-- the landmark models' pads came back as the map's own ground (their base heights are kept)
		local done, err = pcall(WorldModelWriter.writeAll, root, pacer())
		if not done then
			log:error("open world models failed after rebuilding %s: %s", mapId, tostring(err))
		end
	end
	if ok then
		WorldBuilder.MapBuilt:Fire(mapId)
	end
	return ok
end

return WorldBuilder
