--!strict
-- Layout steps of a shaped region (S45), the World/Layouts/meadows recipe for any map with a Data/Terrain/<map>
-- (Logic/RegionTerrain) and a generator (Logic/WorldGen):
--   * terrain written by World/TerrainWriter with the shape's writer limits, the border mountains (Build.border),
--   * ctx.height / ctx.wet from the height function (props, nodes and NPCs read the ground from it),
--   * the "shell" level of every generated Build in <Name>/<tag> folders, big trees for the map's forest patches,
--   * cave entrances (portal, sign, icon; the generator dresses the mouths), signposts
--     where roads enter the areas (road lanterns come from the generator), the map's name sign,
--   * gathering nodes from the generator, quest anchors, the sketch (terrain shapes and buildings of the generator),
--   * World/BuildStats and the Output lines "[<Name>] terrain …", "[<Name>] shell …", "[<Name>] parts=… ms=…".
-- In a background build (ctx.pace) every long loop pauses when its time slice is used up.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Build = require(script.Parent.Build)
local BuildClock = require(script.Parent.BuildClock)
local BuildStats = require(script.Parent.BuildStats)
local Prefabs = require(script.Parent.Prefabs)
local TerrainWriter = require(script.Parent.TerrainWriter)

local Shared = ReplicatedStorage.Shared
local Areas = require(Shared.Data.Areas)
local BuiltEdge = require(Shared.Logic.BuiltEdge)
local CaveTunnel = require(Shared.Logic.CaveTunnel)
local BlueprintBuild = require(Shared.Util.BlueprintBuild)
local KitAssets = require(Shared.Util.KitAssets)
local Log = require(Shared.Util.Log)
local RegionTerrain = require(Shared.Logic.RegionTerrain)
local SignSpots = require(Shared.Logic.SignSpots)
local TownModels = require(Shared.Util.TownModels)
local WorldGen = require(Shared.Logic.WorldGen)
local WorldLayout = require(Shared.Data.WorldLayout)
local WorldSeam = require(Shared.Logic.WorldSeam)

local RegionLayout = {}

export type Options = {
	name: string, -- folder and log name ("Duskwood")
	border: Enum.Material, -- mountains past the edge
	borderHeight: number,
	signColor: string?, -- colour of the generic area landmarks (Prefabs.areaFeatures)
	-- Wybrzeże Mgieł: the rim's walls leave the open neighbours' squares and lands alone (WorldSeam.clipWalls): its north
	-- edge is Mill Vale's south edge, whose own walls hold the seam
	clipWalls: boolean?,
}

-- The few columns this map's margin shares with a map later in the alphabet that stands already: that map's own ground
-- again (Logic/BuiltEdge.shared), so the world is the same whichever of them was built first.
local function giveBack(ctx: Build.Context)
	for _, id in WorldLayout.PROTO_OPEN do
		local T = RegionTerrain.get(id)
		local at = WorldLayout.offset(id)
		if id <= ctx.map.id or not (ctx.built and ctx.built[id]) or not T or not at then
			continue
		end
		local writer = T.shape.writer
		for _, b in BuiltEdge.shared(ctx.map.id, id) do
			TerrainWriter.writeRect(
				Vector3.new(at.x, ctx.origin.Y, at.z),
				b.x1 - at.x,
				b.z1 - at.z,
				b.x2 - at.x,
				b.z2 - at.z,
				T.voxels,
				T.MATERIALS,
				{
					bottom = writer.bottom,
					top = if T.rim
						then math.max(writer.top, T.blockTop(b.bx, b.bz, TerrainWriter.BLOCK))
						else writer.top,
				}
			)
		end
	end
end

function RegionLayout.build(ctx: Build.Context, options: Options)
	local started = BuildClock.now()
	local mapId = ctx.map.id
	local log = Log.new(options.name)
	local T = assert(RegionTerrain.get(mapId), `no shaped terrain for {mapId}`)
	-- 2026-12-08: a map with a free edge (Logic/MapRim) writes the square holding its land and its mountains
	local half = if T.rim then T.HALF else ctx.map.size.x / 2
	local gen = assert(WorldGen.get(mapId), `no generator for {mapId}`)
	local areas = Areas.square[mapId]
	local pace = ctx.pace or function() end
	local stats: BuildStats.Stats =
		{ parts = 0, ms = 0, terrainMs = 0, writeMs = 0, blocks = 0, shellMs = 0, builds = 0, nodes = 0 }
	BuildStats[mapId] = stats

	-- Terrain (written block by block; a background build pauses between blocks).
	local t0 = BuildClock.now()
	local writer = T.shape.writer
	local blocks, writing = TerrainWriter.write(ctx.origin, half, T.voxels, T.MATERIALS, {
		bottom = writer.bottom,
		top = writer.top,
		margin = writer.margin,
		pace = ctx.pace,
		topOf = if T.rim then T.blockTop else nil,
		-- open world S1: the margin over an open neighbour's square stays the neighbour's (nil when the prototype is off)
		clip = WorldSeam.blockClip(mapId),
	})
	giveBack(ctx)
	stats.terrainMs = (BuildClock.now() - t0) * 1000
	stats.writeMs = writing * 1000
	stats.blocks = blocks
	log:info("terrain: %d blocks in %.2f s (WriteVoxels %.2f s)", blocks, BuildClock.now() - t0, writing)
	-- 2026-12-08 (owner: walk into a cave, the portal in a hall inside): the passages and halls behind the cave mouths
	local tunnels = CaveTunnel.onMap(mapId)
	for _, tunnel in tunnels do
		Build.tunnel(ctx, tunnel, T.tunnelFloors[tunnel.id] or T.height(tunnel.mouth.x, tunnel.mouth.z))
	end
	local rim = T.rim
	if rim then
		-- 2026-12-08: the cliffs and mountains of the free edge are terrain; invisible walls follow them (over the
		-- caves' passages they stand on the rock over the roof)
		-- open world S1 prototype: where a walked pass cuts its canyon through the rim, the pass's own walls stand
		-- (World/PassWriter) and the rim's walls across its corridor go (Logic/PassTerrain)
		local segments = rim.walls()
		if T.passCut then
			segments = T.passCut(segments)
		end
		if options.clipWalls then
			segments = WorldSeam.clipWalls(mapId, segments)
		end
		Build.rimWalls(ctx, segments, Build.tunnelWallBottom(tunnels, T.tunnelFloors))
	else
		Build.border(ctx, options.border, options.borderHeight)
	end
	ctx.height = T.height
	-- S46: lava and glowing cracks count as wet (signposts and lanterns keep off them)
	ctx.wet = function(x: number, z: number): boolean
		return T.isWater(x, z) or T.streamDistance(x, z) < 5 or T.lavaDistance(x, z) < 6
	end
	pace()

	-- Shells of every Build, grouped by tag.
	t0 = BuildClock.now()
	local root = Instance.new("Folder")
	root.Name = options.name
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
	local builds = TownModels.skipWorld(mapId, gen.all()) -- R05: not under a present world model
	pace()
	local shell = 0
	local lights = 0
	local kit = KitAssets.resolver(mapId) -- W02: asset kit models for trees, rocks and bushes
	for _, build in builds do
		local result = BlueprintBuild.build(build :: any, ctx.origin, { shell = true }, folderFor(build.tag), nil, kit)
		shell += result.parts
		lights += #build.bp.lights
		pace()
	end
	ctx.parts += shell
	local trees = gen.trees()
	for _, tree in trees do
		table.insert(ctx.trees, { tree.x, tree.z })
	end
	stats.shellMs = (BuildClock.now() - t0) * 1000
	stats.builds = #builds
	stats.trees = #trees
	stats.lights = lights
	log:info("shell: %d builds, %d parts, %d trees in %.2f s", #builds, shell, #trees, BuildClock.now() - t0)

	-- Cave entrances, signposts, the map's name sign (owner 2026-12-17: no region portal arches, the world is walked).
	Prefabs.caveEntrances(ctx, areas, nil, { mouth = false })
	Prefabs.areaFeatures(ctx, areas, options.signColor)
	local sign = SignSpots.nameSign(mapId) -- the map's name sign by its entrance (Logic/SignSpots)
	if sign then
		Prefabs.signpost(ctx, sign.x, sign.z, sign.rot, `map.{mapId}.name`, ctx.map.minLevel, ctx.map.maxLevel)
	end
	pace()

	-- Gathering nodes by the areas' character, quest anchors.
	local nodes = gen.nodes()
	for _, node in nodes do
		Build.node(ctx, node.kind, node.x, node.z)
	end
	stats.nodes = #nodes
	for _, anchor in (areas.questAnchors or {}) :: { Areas.QuestAnchor } do
		Build.questAnchor(ctx, anchor.id, anchor.x, anchor.z, anchor.y)
	end

	-- Sketch: the cliffs and mountains of the free edge as broad bands past it, then the generator's terrain shapes
	-- and buildings.
	if rim then
		for _, band in { { 50, 100 }, { 140, 100 }, { 230, 100 }, { 320, 100 } } do
			for _, line in rim.contour(band[1], 16) do
				Build.sketchLine(ctx, line, band[2], "ravineWall")
			end
		end
		rim.forget()
	end
	for _, shape in gen.sketch() do
		table.insert(ctx.sketch.shapes, shape :: any)
	end

	stats.parts = ctx.parts
	stats.ms = (BuildClock.now() - started) * 1000
	log:info(
		"parts=%d ms=%d (terrain %d ms, shell %d ms, %d nodes)",
		ctx.parts,
		stats.ms,
		stats.terrainMs,
		stats.shellMs,
		stats.nodes
	)
end

-- Respawn markers from the shape data (Data/Terrain/<map> respawns).
function RegionLayout.respawns(ctx: Build.Context)
	local T = assert(RegionTerrain.get(ctx.map.id))
	for _, r in T.shape.respawns do
		Build.spawnPoint(ctx, r.x, r.z, r.lookX, r.lookZ)
	end
end

return RegionLayout
