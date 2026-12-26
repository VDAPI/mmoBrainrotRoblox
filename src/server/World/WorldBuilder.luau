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
-- (WorldService.Start) in slices of work with a frame between them (ctx.pace; 2026-12-24: the pure generators and the
-- terrain blocks pause inside too, Logic/Steps; slices and order Logic/BuildPace). Until a map is done, `built[id]` is
-- false and its MapSketches.<id> missing: portals show "Soon", TravelService refuses, a character saved there
-- waits (WorldService.WaitBuilt). `MapBuilt` fires (mapId) after every map built in the background or rebuilt;
-- GatherService places that map's nodes on it.

local HttpService = game:GetService("HttpService")
local ServerStorage = game:GetService("ServerStorage")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Players = game:GetService("Players")
local Stats = game:GetService("Stats")
local Workspace = game:GetService("Workspace")

local Build = require(script.Parent.Build)
local BuildClock = require(script.Parent.BuildClock)
local BuildGuard = require(script.Parent.BuildGuard)
local FieldWatchPosts = require(script.Parent.FieldWatchPosts)
local FillerWriter = require(script.Parent.FillerWriter)
local LandWriter = require(script.Parent.LandWriter)
local PassWriter = require(script.Parent.PassWriter)
local TunnelWriter = require(script.Parent.TunnelWriter)
local WorldModelWriter = require(script.Parent.WorldModelWriter)
local TerrainWriter = require(script.Parent.TerrainWriter)
local BuildPace = require(ReplicatedStorage.Shared.Logic.BuildPace)
local Config = require(ReplicatedStorage.Shared.Config)
local Lands = require(ReplicatedStorage.Shared.Data.Lands)
local Log = require(ReplicatedStorage.Shared.Util.Log)
local MapLooks = require(ReplicatedStorage.Shared.Data.MapLooks)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local RegionTerrain = require(ReplicatedStorage.Shared.Logic.RegionTerrain)
local Signal = require(ReplicatedStorage.Packages.Signal)
local Steps = require(ReplicatedStorage.Shared.Logic.Steps)
local TunnelWay = require(ReplicatedStorage.Shared.Logic.TunnelWay)
local WorldGen = require(ReplicatedStorage.Shared.Logic.WorldGen)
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
WorldBuilder.landBuilt = {} :: { [string]: boolean } -- 2026-12-26: the lands (Data/Lands) whose ground stands
WorldBuilder.wanted = {} :: { [string]: boolean } -- 2026-12-26: maps to build before the merely near (WorldService.Want)
WorldBuilder.waiting = {} :: { [string]: number } -- characters waiting to stand on a late map (WorldService.WaitBuilt)
WorldBuilder.MapBuilt = Signal.new() -- S45: (mapId) after a background build or a rebuild
-- 2026-12-08: the longest stretch a paced build ran without a pause, and the map it was in. Logged after the startup
-- build; a live server kills the script past its limit (about 10 s there, often twice as slow as Studio).
WorldBuilder.longestRun = { seconds = 0, map = "" }
-- Open world S1 measurement (Logic/WorldPerf, docs/zespol/swiat/S1-POMIAR.md): per map the work of its last build apart
-- from its waiting for frames, and the times of the startup and background builds, for one "[S1 pomiar]" log line.
WorldBuilder.mapWork = {} :: { [string]: WorldPerf.Work }
WorldBuilder.timing = { started = 0, startup = 0, late = 0, lateWork = 0, ready = 0 }

local BUILD = Config.WorldBuild
local LONG_RUN = 2 -- seconds without a pause that earn a warning in the log (a live server is about twice as slow)
local building = "" -- the step being built (for longestRun)
local stepLongest = 0 -- its longest run
local busy = false -- the background build or a rebuild runs: one build at a time (the writers share their tables)

-- Starts measuring a step; the function it gives back returns what the step cost.
local function newMeter(name: string): () -> WorldPerf.Work
	building, stepLongest = name, 0
	local work, waited, pauses = BuildClock.now(), BuildClock.waited, BuildClock.pauses
	local terrain = table.clone(TerrainWriter.totals)
	return function(): WorldPerf.Work
		local t = TerrainWriter.totals
		return {
			work = BuildClock.now() - work,
			waited = BuildClock.waited - waited,
			pauses = BuildClock.pauses - pauses,
			longest = stepLongest,
			terrain = t.seconds - terrain.seconds,
			write = t.write - terrain.write,
			blocks = t.blocks - terrain.blocks,
		}
	end
end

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
	local meter = newMeter(map.id)
	local ctx = Build.new(map, root)
	-- the whole layout runs in steps (Logic/Steps): its own ctx.pace calls and every Steps.pause under it give the turn
	-- back here, where `pace` waits a frame once the slice is used
	ctx.pace = if pace then Steps.pause else nil
	ctx.built = WorldBuilder.built
	local layout = (require :: any)(module) :: (Build.Context) -> ()
	local ok, err = pcall(function()
		Steps.run(function(): any
			layout(ctx)
			collect(ctx, nodes)
			publishSketch(ctx)
			return nil
		end, pace)
	end)
	if not ok then
		log:error("layout %s failed: %s", map.id, tostring(err))
		return false
	end
	WorldBuilder.built[map.id] = true
	local w = meter()
	log:info("built %s in %.2f s of work (%d parts, %d nodes)", map.id, w.work, ctx.parts, #ctx.nodes)
	WorldBuilder.partCounts[map.id] = ctx.parts
	WorldBuilder.mapWork[map.id] = w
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

-- How many players stand in the world, and where.
local function playing(): (number, { BuildPace.Point })
	local points: { BuildPace.Point } = {}
	for _, player in Players:GetPlayers() do
		local model = player.Character
		local rootPart = model and model:FindFirstChild("HumanoidRootPart")
		if rootPart and rootPart:IsA("BasePart") then
			table.insert(points, { x = rootPart.Position.X, z = rootPart.Position.Z })
		end
	end
	return #points, points
end

-- The slice of the background build at this moment (Logic/BuildPace.mode).
local function lateSlice(): number
	local count, points = playing()
	local near = false
	for _, p in points do
		near = near or BuildGuard.near(p.x, p.z, BUILD.near)
	end
	return BUILD.slice[BuildPace.mode(count, next(WorldBuilder.waiting) ~= nil, near)]
end

-- How many of the background build's maps stand.
local function builtLate(): number
	local count = 0
	for _, id in WorldBuilder.late do
		count += if WorldBuilder.built[id] then 1 else 0
	end
	return count
end

-- Pacer of a build: waits for the next frame once `slice` seconds of work passed since the last wait (none given: the
-- background build's, asked again twice a second).
local ASK = 0.5
local function pacer(slice: number?): () -> ()
	local limit = slice or lateSlice()
	local asked = os.clock()
	local last = asked
	local told = asked
	return function()
		local run = os.clock() - last
		if run >= limit then
			stepLongest = math.max(stepLongest, run)
			if run > WorldBuilder.longestRun.seconds then
				WorldBuilder.longestRun = { seconds = run, map = building }
			end
			BuildClock.rest(if slice then 1 else BuildPace.rest(run, limit, BUILD.maxRest))
			last = os.clock()
			if not slice and last - asked > ASK then
				asked = last
				limit = lateSlice()
			end
			-- 2026-12-26: a long step says it is still at work (a quiet log was once taken for a build that hung)
			if not slice and last - told > BUILD.tell then
				told = last
				log:info(
					"background build at work: %s, %d terrain blocks in %.0f s of terrain work so far, %d maps to come",
					building,
					TerrainWriter.totals.blocks,
					TerrainWriter.totals.seconds,
					#WorldBuilder.late - builtLate()
				)
			end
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
	for id, w in WorldBuilder.mapWork do
		table.insert(maps, {
			id = id,
			seconds = w.work,
			waited = w.waited,
			parts = WorldBuilder.partCounts[id] or 0,
			terrain = w.terrain,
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
		lateWork = t.lateWork,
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
-- execution time", first publish 2026-10-14), so the startup build pauses for a frame every Config.WorldBuild.slice.startup seconds.
-- S127: `mode` (Arena/ServerMode, default "world") picks the maps; servers of another mode build no late maps.
-- 2026-12-25: the terrain's own grass must stay short, or it hides the monsters and the mounts. The setting lives in the
-- place file, out of the scripts' reach, so its loss is said aloud.
local function checkGrass()
	local ok, length = pcall(function(): any
		return (Workspace.Terrain :: any).GrassLength
	end)
	if ok and type(length) == "number" and length > Config.GrassLengthMax then
		warn(
			`[WorldBuilder] Workspace.Terrain.GrassLength is {length}: tall grass hides monsters and mounts. Set it to 0.2 in Studio (Explorer > Workspace > Terrain) and save the place.`
		)
	end
end

function WorldBuilder.build(mode: string?): Folder
	local serverMode = mode or "world"
	checkGrass()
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
	local pace = pacer(BUILD.slice.startup)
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
	if #WorldBuilder.late > 0 then
		-- MonsterService asks these generators for their packs' routes when it starts: worked out here in steps, not in
		-- one long stretch there
		building = "packs"
		for _, id in WorldBuilder.late do
			local gen = WorldGen.get(id)
			local plan = gen and gen.packPlan
			if plan then
				Steps.run(plan :: () -> any, pace)
			end
		end
		building = "guard"
		local standing = {}
		for _, id in WorldLayout.PROTO_OPEN do
			if WorldBuilder.built[id] then
				table.insert(standing, id)
			end
		end
		BuildGuard.raise(root, standing, WorldBuilder.late, pace)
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

-- The ground (world studs) the build of a late map writes: its square, or the wider one with its mountains, and the
-- margin past it (World/RegionLayout).
local LAND_MARGIN = 64 -- past a land's rectangle (World/LandWriter)
local function writtenGround(id: string): BuildPace.Rect
	local at, map = Maps.origin(id), Maps.get(id)
	assert(at and map, id)
	local T = RegionTerrain.get(id)
	local half = math.max(map.size.x, map.size.z) / 2
	if T then
		half = math.max(half, if T.rim then T.HALF else 0) + T.shape.writer.margin
	end
	return { x1 = at.x - half, z1 = at.z - half, x2 = at.x + half, z2 = at.z + half }
end

-- Builds the maps left by `build()` one after another, yielding between slices of work (S45; the slices and the maps'
-- order: Logic/BuildPace, Config.WorldBuild). Called once from WorldService.Start; returns when every late map is built.
function WorldBuilder.buildLate()
	local root = Workspace:FindFirstChild("World")
	if not root then
		return
	end
	busy = true
	local lateStarted = os.clock()
	local lateWorkStarted = BuildClock.now()
	WorldBuilder.longestRun = { seconds = 0, map = "" } -- (the startup build logged its own)
	local pace = pacer()
	-- one step of the background build: its work apart from its waiting in the log; true when it did not fail
	local function step(name: string, body: () -> ()): boolean
		local meter = newMeter(name)
		local ok, err = pcall(function()
			Steps.run(function(): any
				body()
				return nil
			end, pace)
		end)
		if ok then
			local w = meter()
			WorldBuilder.lateSeconds[name] = (WorldBuilder.lateSeconds[name] or 0) + w.work + w.waited
			log:info("background %s", WorldPerf.workLine(name, w))
		else
			log:error("open world %s failed: %s", name, tostring(err))
		end
		return ok
	end
	-- open world S2: the filler mountains between the maps' squares and their walls (World/FillerWriter). First: they
	-- keep every column that is not theirs, so the passes and the late maps write their own ground over them after
	step("filler", function()
		FillerWriter.writeAll(root, Steps.pause)
	end)
	-- open world S1: the walked passes' strips between the maps, their walls, the city edge's gaps
	-- (World/PassWriter; the strips need no map but the city's folder for the edge)
	if WorldBuilder.built.city then
		step("passes", function()
			PassWriter.writeAll(root, Steps.pause)
		end)
	end
	local rects: { [string]: BuildPace.Rect } = {}
	for _, id in WorldBuilder.late do
		local at, map = Maps.origin(id), Maps.get(id)
		if at and map then
			local hx, hz = map.size.x / 2, map.size.z / 2
			rects[id] = { x1 = at.x - hx, z1 = at.z - hz, x2 = at.x + hx, z2 = at.z + hz }
		end
	end
	-- open world S4: the lands a map owns outside its square (World/LandWriter; Mill Vale behind the city's west and
	-- south gates), after the filler and the passes so their ground wins over the filler's margin. 2026-12-26: a late
	-- map's lands come with that map (before, every land of the world came first and nobody got anywhere for minutes)
	local left = table.clone(WorldBuilder.late)
	local function writeLand(land: Lands.Land)
		local ok = step("lands", function()
			LandWriter.write(land, root, Steps.pause)
		end)
		WorldBuilder.landBuilt[land.id] = ok
	end
	local homeLands: { Lands.Land } = {}
	for _, land in Lands.active() do
		if not table.find(left, land.map) then
			table.insert(homeLands, land)
		end
	end
	-- the late map somebody waits for, else the one a player wants or stands nearest to, with its lands
	local function buildNext()
		local _, points = playing()
		local id = BuildPace.next(left, rects, WorldBuilder.waiting, points, { x = 0, z = 0 }, WorldBuilder.wanted)
			or left[1]
		table.remove(left, table.find(left, id) or 1)
		local map = Maps.get(id)
		if not map or WorldBuilder.built[id] then
			return
		end
		for _, land in Lands.active() do
			if land.map == id then
				writeLand(land)
			end
		end
		local meter = newMeter(id)
		if buildMap(map, root, true, pace) then
			local w = meter()
			WorldBuilder.lateSeconds[id] = w.work + w.waited
			log:info("background %s", WorldPerf.workLine(id, w))
			BuildGuard.open(id)
			WorldBuilder.MapBuilt:Fire(id)
		end
	end
	while #homeLands > 0 do
		local index = 1
		for i, land in homeLands do
			if (WorldBuilder.waiting[land.id] or 0) > (WorldBuilder.waiting[homeLands[index].id] or 0) then
				index = i
			end
		end
		local mapFirst = false -- a character at the loading screen comes before the ground past the gates
		if (WorldBuilder.waiting[homeLands[index].id] or 0) == 0 then
			for _, id in left do
				mapFirst = mapFirst or (WorldBuilder.waiting[id] or 0) > 0
			end
		end
		if mapFirst then
			buildNext()
		else
			writeLand(table.remove(homeLands, index) :: Lands.Land)
		end
	end
	BuildGuard.open(BuildGuard.STANDING) -- the ground past the city's gates stands
	-- open world: the landmark models of the regions and passes (World/WorldModelWriter), each once the ground round it is
	-- done: the maps still to come and the tunnels write over what stood there before them
	local models = WorldModelWriter.start(root)
	local function near(): { BuildPace.Point }
		local _, points = playing()
		return if #points > 0 then points else { { x = 0, z = 0 } }
	end
	local function placeModels(unbuilt: { BuildPace.Rect }, go: ((distance: number) -> boolean)?)
		if models.left == 0 or not WorldModelWriter.ready(models, unbuilt, near(), go) then
			return
		end
		step("models", function()
			WorldModelWriter.run(root, models, unbuilt, near, go, Steps.pause)
		end)
	end
	local tunnelGround = TunnelWay.grounds()
	while #left > 0 do
		-- the models a player is nearer to than to the next map come before it, unless somebody waits for a map
		local unbuilt = table.clone(tunnelGround)
		for _, id in left do
			table.insert(unbuilt, writtenGround(id))
			for _, land in Lands.active() do
				if land.map == id then
					local hx, hz = land.hx + LAND_MARGIN, land.hz + LAND_MARGIN
					table.insert(unbuilt, { x1 = land.x - hx, z1 = land.z - hz, x2 = land.x + hx, z2 = land.z + hz })
				end
			end
		end
		placeModels(unbuilt, function(distance: number): boolean
			if next(WorldBuilder.waiting) ~= nil then
				return false
			end
			for _, p in near() do
				for _, id in left do
					local rect = rects[id]
					if rect and BuildPace.distance(p, rect) < distance then
						return false
					end
				end
			end
			return true
		end)
		buildNext()
	end
	table.clear(WorldBuilder.late)
	-- open world S5: the tunnel ways cut through what the maps and the filler wrote (World/TunnelWriter), so last
	step("tunnels", function()
		TunnelWriter.writeAll(root, Steps.pause)
	end)
	-- the rest of the models: every terrain stands
	placeModels({})
	log:info("%d world models placed", models.count)
	-- owner 2026-12-17 (PLAN §14 "Straż pól"): the field watch towers' placeholders where the Blender tower does not
	-- stand yet (World/FieldWatchPosts; silent on any failure)
	pcall(FieldWatchPosts.build, root)
	busy = false
	WorldBuilder.timing.late = os.clock() - lateStarted
	WorldBuilder.timing.lateWork = BuildClock.now() - lateWorkStarted
	WorldBuilder.timing.ready = os.clock() - WorldBuilder.timing.started
	local run = WorldBuilder.longestRun
	if run.seconds > BUILD.longRun then
		log:warn(
			"background build: longest run without a pause %.0f ms in %s (split that step: Logic/Steps.pause)",
			run.seconds * 1000,
			run.map
		)
	end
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

-- Builds a map again in place, then what its cleared square reached into.
local function rebuildNow(map: Maps.MapDef, root: Instance): boolean
	local mapId = map.id
	local old = root:FindFirstChild(mapId)
	if old then
		old:Destroy()
	end
	clearTerrain(map)
	local function again(name: string, write: (Instance, (() -> ())?) -> number): (boolean, any)
		building = name
		return pcall(Steps.run, function(): any
			return write(root, Steps.pause)
		end, pacer(BUILD.slice.rebuild))
	end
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
		local done, err = again("passes", PassWriter.writeAll)
		if not done then
			log:error("open world passes failed after rebuilding %s: %s", mapId, tostring(err))
		end
	end
	if ok and LandWriter.touches(mapId) then
		-- open world S4: the cleared square reached into a land (World/LandWriter)
		local done, err = again("lands", LandWriter.writeAll)
		if not done then
			log:error("open world lands failed after rebuilding %s: %s", mapId, tostring(err))
		end
	end
	if ok and TunnelWriter.touches(mapId) then
		-- open world S5: the map's terrain and walls came back whole over its tunnels
		local done, err = again("tunnels", TunnelWriter.writeAll)
		if not done then
			log:error("open world tunnels failed after rebuilding %s: %s", mapId, tostring(err))
		end
	end
	if ok then
		-- the landmark models' pads came back as the map's own ground (their base heights are kept)
		local done, err = again("models", WorldModelWriter.writeAll)
		if not done then
			log:error("open world models failed after rebuilding %s: %s", mapId, tostring(err))
		end
	end
	if ok then
		WorldBuilder.MapBuilt:Fire(mapId)
	end
	return ok
end

-- Rebuilds one map in place (admin). Gathering nodes and NPCs are owned by their services and stay.
-- 2026-12-24: false while the background build runs (both would write through the same tables, and it is coming anyway).
function WorldBuilder.rebuild(mapId: string): boolean
	local map = Maps.get(mapId)
	local root = Workspace:FindFirstChild("World")
	if not map or not root then
		return false
	end
	if busy then
		log:warn("rebuild of %s refused: another build is running (%s)", mapId, building)
		return false
	end
	busy = true
	local ok, result = pcall(rebuildNow, map, root)
	busy = false
	if not ok then
		log:error("rebuild of %s failed: %s", mapId, tostring(result))
	end
	return ok and result == true
end

return WorldBuilder
