--!strict
-- Open world S4 (Data/WorldLayout): writes the lands (Data/Lands) — rectangles of ground a map owns
-- outside its own square (the Meadows' Mill Vale, Owcze Pastwiska and Podgórze round the city):
--   * the terrain (Logic/LandTerrain: the land's own shape blended into the neighbour's edge at every seam), clipped
--     where a written map's square owns the column (WorldSeam.blockClip),
--   * the invisible walls along its free edge (the rim's cliffs, Logic/MapRim),
--   * the shell and the detail of every Build of Logic/LandGen (a land has no client detail controller yet; the tree
--     tiles keep only their shell), the name signs, the zones (MapId of the owning map) and the respawn points,
--     in Workspace.World.Land_<id>.
-- Called by WorldBuilder.buildLate after the filler and the passes (the filler keeps the land's columns, the land
-- writes its own ground over the filler's margin), with a pause whenever the time slice is used. Does nothing with
-- the prototype off.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Build = require(script.Parent.Build)
local BuildClock = require(script.Parent.BuildClock)
local Prefabs = require(script.Parent.Prefabs)
local TerrainWriter = require(script.Parent.TerrainWriter)

local Shared = ReplicatedStorage.Shared
local BlueprintBuild = require(Shared.Util.BlueprintBuild)
local KitAssets = require(Shared.Util.KitAssets)
local LandGen = require(Shared.Logic.LandGen)
local LandTerrain = require(Shared.Logic.LandTerrain)
local Areas = require(Shared.Data.Areas)
local Lands = require(Shared.Data.Lands)
local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Rng = require(Shared.Logic.Rng)
local TownModels = require(Shared.Util.TownModels)
local WorldSeam = require(Shared.Logic.WorldSeam)

local log = Log.new("LandWriter")

local LandWriter = {}

local function context(land: Lands.Land, root: Instance, L: LandTerrain.Land): Build.Context?
	local map = Maps.get(land.map)
	if not map then
		return nil
	end
	local name = `Land_{land.id}`
	local old = root:FindFirstChild(name)
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = name
	folder.Parent = root
	local decor = Instance.new("Folder")
	decor.Name = "Decor"
	decor.Parent = folder
	return {
		map = map,
		origin = Vector3.new(land.x, 0, land.z),
		folder = folder,
		decor = decor,
		rng = Rng.new(#land.id * 7919),
		rayFrom = 160,
		sketch = { shapes = {}, icons = {} },
		nodes = {},
		parts = 0,
		trees = {},
		height = L.height,
		wet = L.isWater,
	}
end

-- Writes one land. Returns its terrain blocks and parts.
local function writeLand(land: Lands.Land, root: Instance, pace: () -> ()): (number, number)
	local L = LandTerrain.get(land.id)
	if not L then
		return 0, 0
	end
	local ctx = context(land, root, L)
	if not ctx then
		return 0, 0
	end
	ctx.pace = pace
	-- owner 2026-12-17: a land is a rectangle; the writer walks the square of its longer side and every block is cut
	-- to the rectangle plus the margin exactly (Logic/WorldFiller.written counts no overshoot), then off the
	-- neighbours' squares (WorldSeam.blockClip)
	local MARGIN = 64
	local mx, mz = L.hx + MARGIN, L.hz + MARGIN
	local seamClip = WorldSeam.blockClip(land.id)
	local function clip(x0: number, z0: number, side: number): (number?, number, number, number)
		local x1, z1, x2, z2 = x0, z0, x0 + side, z0 + side
		if seamClip then
			local a1, b1, a2, b2 = seamClip(x0, z0, side)
			if a1 == nil then
				return nil, 0, 0, 0
			end
			x1, z1, x2, z2 = a1, b1, a2, b2
		end
		x1, z1, x2, z2 = math.max(x1, -mx), math.max(z1, -mz), math.min(x2, mx), math.min(z2, mz)
		if x2 <= x1 or z2 <= z1 then
			return nil, 0, 0, 0
		end
		return x1, z1, x2, z2
	end
	local blocks = TerrainWriter.write(ctx.origin, math.max(L.hx, L.hz), L.voxels, L.MATERIALS, {
		bottom = -24,
		top = 48,
		margin = MARGIN,
		topOf = L.blockTop,
		pace = pace,
		clip = clip,
	})
	pace()
	local rim = L.T.rim
	if rim then
		Build.rimWalls(ctx, WorldSeam.clipWalls(land.id, rim.walls()))
	end
	Build.rimWalls(ctx, Lands.closingWalls(land.id))
	local gen = LandGen.get(land.id)
	pace()
	local parts = 0
	if gen then
		local folders: { [string]: Folder } = {}
		local function folderFor(tag: string): Folder
			local folder = folders[tag]
			if not folder then
				local created = Instance.new("Folder")
				created.Name = tag
				created.Parent = ctx.folder
				folders[tag] = created
				folder = created
			end
			return folder :: Folder
		end
		local kit = KitAssets.resolver(land.map, L.worldHeight)
		-- 2026-12-23: not the Builds an imported world model on this land stands for (the mill village)
		for _, b in TownModels.skipWorld(land.map, gen.builds, land.id) do
			local lods = if b.tag == "trees" then { shell = true } else { shell = true, detail = true }
			local result = BlueprintBuild.build(b :: any, ctx.origin, lods, folderFor(b.tag), nil, kit)
			parts += result.parts
			pace()
		end
		for _, sign in gen.signs do
			Prefabs.signpost(ctx, sign.x, sign.z, sign.rot, sign.nameKey)
		end
		Build.zone(ctx, "yellow", land.nameKey, -L.hx, -L.hz, L.hx, L.hz)
		for _, zone in gen.zones do
			local r = zone.rect
			Build.zone(ctx, "yellow", zone.nameKey, r[1], r[2], r[3], r[4])
		end
	end
	-- 2026-12-25: the land's hunting grounds: the signs where its roads enter them, a landmark for one without its own
	-- (World/Prefabs.areaFeatures, land-relative like every Build here), its quest objects
	local own = LandTerrain.data(land.id).areas :: Areas.MapAreas
	ctx.wet = function(x: number, z: number): boolean
		return L.isWater(x, z) or L.T.streamDistance(x, z) < 5
	end
	Prefabs.areaFeatures(ctx, own)
	for _, anchor in (own.questAnchors or {}) :: { Areas.QuestAnchor } do
		Build.questAnchor(ctx, anchor.id, anchor.x, anchor.z, anchor.y)
	end
	for _, p in LandTerrain.data(land.id).shape.respawns or {} do
		Build.spawnPoint(ctx, p.x, p.z, p.lookX, p.lookZ)
	end
	return blocks, parts
end

-- Whether a rebuild of `mapId` must write the lands again (its cleared square, grown by 200 studs, reaches into a
-- land it owns or touches).
function LandWriter.touches(mapId: string): boolean
	for _, land in Lands.active() do
		if land.map == mapId then
			return true
		end
		local L = LandTerrain.get(land.id)
		local seams: { LandTerrain.Seam } = if L then L.seams else {}
		for _, seam in seams do
			if seam.map == mapId then
				return true
			end
		end
	end
	return false
end

-- Writes one land under `root` (Workspace.World). Returns the number of terrain blocks written.
function LandWriter.write(land: Lands.Land, root: Instance, pace: (() -> ())?): number
	local started = BuildClock.now()
	local blocks, parts = writeLand(land, root, pace or function() end)
	log:info("%s: %d terrain blocks, %d parts in %.2f s", land.id, blocks, parts, BuildClock.now() - started)
	return blocks
end

-- Writes every active land under `root` (Workspace.World). Returns the number of terrain blocks written.
function LandWriter.writeAll(root: Instance, pace: (() -> ())?): number
	local total = 0
	for _, land in Lands.active() do
		total += LandWriter.write(land, root, pace)
	end
	return total
end

return LandWriter
