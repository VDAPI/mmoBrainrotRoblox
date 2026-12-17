--!strict
-- Whispering Meadows (1–20, yellow), rebuilt in S26. Everything comes from data and pure generators:
--   * terrain: Logic/MeadowsTerrain (hills, the Wolf Hills ridge, the Whispering Brook and its forest tributary,
--     Toad Pond and its marsh, Bear Ravine with the waterfall, the Old Quarry terraces, flattened roads and building
--     places) written by World/TerrainWriter; 2026-12-08 the cliffs and mountains of the free edge (Logic/MapRim)
--     are terrain too, with invisible walls along them (Build.rimWalls),
--   * buildings, camps, bridges, rocks and trees: the "shell" level of every Logic/MeadowsGen Build (the client adds
--     "detail" and "fine" near the camera, TownDetailController), in Meadows/<tag> folders,
--   * portals (Data/Portals), cave mouths (Data/Areas), signposts (Prefabs.areaFeatures; the road lanterns are
--     MeadowsGen's since 2026-12-08), gathering nodes by the areas' character (MeadowsGen.nodes), quest anchors for
--     S27 (Data/Areas questAnchors), zones, respawn points and the map sketch (streams, lakes, ravine, quarry,
--     bridges, buildings, fields, forests).
-- Output: "[Meadows] terrain ...", "[Meadows] shell ...", "[Meadows] parts=… ms=…" (S26 budget: server parts).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Build = require(script.Parent.Parent.Build)
local BuildStats = require(script.Parent.Parent.BuildStats)
local Prefabs = require(script.Parent.Parent.Prefabs)
local TerrainWriter = require(script.Parent.Parent.TerrainWriter)

local Shared = ReplicatedStorage.Shared
local Areas = require(Shared.Data.Areas)
local BlueprintBuild = require(Shared.Util.BlueprintBuild)
local CaveTunnel = require(Shared.Logic.CaveTunnel)
local KitAssets = require(Shared.Util.KitAssets)
local Log = require(Shared.Util.Log)
local MeadowsGen = require(Shared.Logic.MeadowsGen)
local MeadowsTerrain = require(Shared.Logic.MeadowsTerrain)
local SignSpots = require(Shared.Logic.SignSpots)
local TerrainShape = require(Shared.Data.Terrain.meadows)
local WorldLayout = require(Shared.Data.WorldLayout)
local WorldSeam = require(Shared.Logic.WorldSeam)

local log = Log.new("Meadows")

local AREAS = Areas.byMap.meadows

local function sketch(ctx: Build.Context)
	-- 2026-12-08: the cliffs and mountains of the edge (Logic/MapRim) as broad bands past it
	for _, band in { { 50, 100 }, { 140, 100 }, { 230, 100 }, { 320, 100 } } do
		for _, line in MeadowsTerrain.rim.contour(band[1], 16) do
			Build.sketchLine(ctx, line, band[2], "ravineWall")
		end
	end
	-- terrain first (drawn under everything by MapSketch's order)
	local m = TerrainShape.marsh
	for _, c in { { 0, 0, 0.75 }, { -0.35, 0.3, 0.45 }, { 0.3, -0.25, 0.45 }, { 0.35, 0.35, 0.4 } } do
		table.insert(ctx.sketch.shapes, {
			t = "circle",
			x = m.x + c[1] * m.rx,
			z = m.z + c[2] * m.rz,
			r = (m.rx + m.rz) / 2 * c[3],
			c = "marsh",
		})
	end
	local ravine = TerrainShape.ravine
	for i = 1, #ravine.pts - 1 do
		local a, b = ravine.pts[i], ravine.pts[i + 1]
		Build.sketchLine(ctx, { a.x, a.z, b.x, b.z }, a.half + b.half + 2 * ravine.wall, "ravineWall")
		Build.sketchLine(ctx, { a.x, a.z, b.x, b.z }, a.half + b.half, "ravine")
	end
	local last = ravine.pts[#ravine.pts]
	table.insert(
		ctx.sketch.shapes,
		{ t = "circle", x = last.x, z = last.z, r = last.half + ravine.wall, c = "ravineWall" }
	)
	table.insert(ctx.sketch.shapes, { t = "circle", x = last.x, z = last.z, r = last.half, c = "ravine" })
	for _, lake in AREAS.lakes do
		table.insert(ctx.sketch.shapes, { t = "circle", x = lake.x, z = lake.z, r = lake.r, c = "water" })
	end
	for _, stream in (AREAS.streams or {}) :: { Areas.Stream } do
		local p = stream.points
		for i = 1, #p - 3, 2 do
			local k = (i + 1) // 2
			local w = ((stream.widths[k] or 8) + (stream.widths[k + 1] or 8)) / 2
			Build.sketchLine(ctx, { p[i], p[i + 1], p[i + 2], p[i + 3] }, w, "water")
		end
	end
	for _, road in AREAS.roads do
		Build.sketchLine(ctx, road.points, road.width, "path")
	end
	for _, ramp in TerrainShape.ramps do
		local pts = {}
		for _, q in ramp.pts do
			table.insert(pts, q[1])
			table.insert(pts, q[2])
		end
		Build.sketchLine(ctx, pts, ramp.w, "path")
	end
	-- buildings, camps, fields, the quarry, bridges (MeadowsGen)
	for _, shape in MeadowsGen.sketch() do
		table.insert(ctx.sketch.shapes, shape :: any)
	end
end

return function(ctx: Build.Context)
	local started = os.clock()
	local half = MeadowsTerrain.HALF
	-- numbers of this build (admin /meadowsstats)
	local stats: BuildStats.Stats =
		{ parts = 0, ms = 0, terrainMs = 0, writeMs = 0, blocks = 0, shellMs = 0, builds = 0, nodes = 0 }
	BuildStats[ctx.map.id] = stats

	-- Terrain. Owner 2026-12-08 (live server: "Script timeout: exhausted allowed execution time" in the Meadows
	-- terrain, 1156 blocks without a pause): the write pauses a frame whenever the build's time slice is used
	-- (ctx.pace from WorldBuilder.build, as RegionLayout does).
	local pace = ctx.pace or function() end
	local t0 = os.clock()
	local blocks, writing = TerrainWriter.write(ctx.origin, half, MeadowsTerrain.voxels, MeadowsTerrain.MATERIALS, {
		bottom = -24,
		top = 48,
		margin = 64,
		topOf = MeadowsTerrain.blockTop,
		pace = ctx.pace,
		-- open world S1: the west margin over the city's square stays the city's (nil when the prototype is off)
		clip = WorldSeam.blockClip("meadows"),
	})
	pace()
	stats.terrainMs = (os.clock() - t0) * 1000
	stats.writeMs = writing * 1000
	stats.blocks = blocks
	log:info("terrain: %d blocks in %.2f s (WriteVoxels %.2f s)", blocks, os.clock() - t0, writing)
	-- 2026-12-08: the cliffs and mountains of the edge are terrain (Logic/MapRim); invisible walls follow them
	-- 2026-12-08 (owner: walk into a cave, the portal in a hall inside): the passages and halls behind the cave mouths;
	-- the walls over them stand on the rock over the roof
	local tunnels = CaveTunnel.onMap("meadows")
	for _, tunnel in tunnels do
		Build.tunnel(
			ctx,
			tunnel,
			MeadowsTerrain.tunnelFloors[tunnel.id] or MeadowsTerrain.height(tunnel.mouth.x, tunnel.mouth.z)
		)
		pace()
	end
	-- open world S1: the west canyon runs on into the city's square, its walls stop at the seam (Logic/WorldSeam)
	Build.rimWalls(
		ctx,
		WorldSeam.clipWalls("meadows", MeadowsTerrain.rim.walls()),
		Build.tunnelWallBottom(tunnels, MeadowsTerrain.tunnelFloors)
	)
	ctx.height = MeadowsTerrain.height
	ctx.wet = function(x: number, z: number): boolean
		return MeadowsTerrain.isWater(x, z) or MeadowsTerrain.streamDistance(x, z) < 5
	end

	-- Shells of every Build, grouped by tag (home, camp, trees, bridge, ...).
	t0 = os.clock()
	local root = Instance.new("Folder")
	root.Name = "Meadows"
	root.Parent = ctx.folder
	local folders: { [string]: Folder } = {}
	local function folderFor(tag: string): Folder
		local folder = folders[tag]
		if not folder then
			local created = Instance.new("Folder")
			created.Name = tag
			created.Parent = root
			folders[tag] = created
			folder = created
		end
		return folder :: Folder
	end
	local builds = MeadowsGen.all()
	pace()
	local shell = 0
	local kit = KitAssets.resolver(ctx.map.id) -- W02: asset kit models for trees, rocks and bushes
	for _, build in builds do
		local result = BlueprintBuild.build(build :: any, ctx.origin, { shell = true }, folderFor(build.tag), nil, kit)
		shell += result.parts
		pace()
	end
	ctx.parts += shell
	for _, tree in MeadowsGen.trees() do
		table.insert(ctx.trees, { tree.x, tree.z })
	end
	stats.shellMs = (os.clock() - t0) * 1000
	stats.builds = #builds
	log:info("shell: %d builds, %d parts in %.2f s", #builds, shell, os.clock() - t0)

	-- Portals, cave mouths and signposts (the road lanterns are MeadowsGen builds); the map's name sign by the gate.
	if not WorldLayout.portalOff("meadows_city") then
		Prefabs.portalFrom(ctx, "meadows_city") -- open world S1: the west canyon walks on to the city's east gate
	end
	if not WorldLayout.portalOff("meadows_duskwood") then
		Prefabs.portalFrom(ctx, "meadows_duskwood") -- open world S2: Duskwood is walked to through the city's gorge
	end
	Prefabs.caveEntrances(ctx, AREAS)
	Prefabs.areaFeatures(ctx, AREAS)
	local sign = assert(SignSpots.nameSign("meadows"), "meadows name sign") -- Logic/SignSpots
	Prefabs.signpost(ctx, sign.x, sign.z, sign.rot, "map.meadows.name", ctx.map.minLevel, ctx.map.maxLevel)

	-- Gathering nodes by the areas' character (fishing spots, herbs, ores).
	local nodes = MeadowsGen.nodes()
	for _, node in nodes do
		Build.node(ctx, node.kind, node.x, node.z)
	end
	stats.nodes = #nodes

	-- Quest objects for S27 (invisible, tagged QuestAnchor).
	for _, anchor in (AREAS.questAnchors or {}) :: { Areas.QuestAnchor } do
		Build.questAnchor(ctx, anchor.id, anchor.x, anchor.z, anchor.y)
	end

	-- Zones (smallest wins): whole map, then the sub-zones.
	local hz = ctx.map.size.z / 2
	Build.zone(ctx, "yellow", "zone.meadows.fields", -half, -hz, half, hz)
	Build.zone(ctx, "yellow", "zone.meadows.forest", -330, -hz, 230, -60)
	Build.zone(ctx, "yellow", "zone.meadows.road", -100, 60, half, hz)
	Build.zone(ctx, "yellow", "zone.meadows.goblins", 400, -hz, half, -120)
	Build.zone(ctx, "yellow", "zone.meadows.lake", -720, 380, -330, 760)

	Build.spawnPoint(ctx, -700, 30, 0, 0)
	Build.spawnPoint(ctx, -60, -250, 0, 0)
	Build.spawnPoint(ctx, 120, 300, 300, 400)
	Build.spawnPoint(ctx, 395, -150, 560, -120)
	Build.spawnPoint(ctx, 680, 322, 745, 330)

	sketch(ctx)

	stats.parts = ctx.parts
	stats.ms = (os.clock() - started) * 1000
	log:info(
		"parts=%d ms=%d (terrain %d ms, shell %d ms, %d nodes)",
		ctx.parts,
		stats.ms,
		stats.terrainMs,
		stats.shellMs,
		stats.nodes
	)
end
