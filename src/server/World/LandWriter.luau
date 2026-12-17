--!strict
-- Open world S4 (Data/WorldLayout `VaelOpenWorld`): writes the lands (Data/Lands) — squares of ground a map owns
-- outside its own square (Mill Vale: the Meadows' land south of the city, behind Brama Wilcza and Brama Młyńska):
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
local Prefabs = require(script.Parent.Prefabs)
local TerrainWriter = require(script.Parent.TerrainWriter)

local Shared = ReplicatedStorage.Shared
local BlueprintBuild = require(Shared.Util.BlueprintBuild)
local KitAssets = require(Shared.Util.KitAssets)
local LandGen = require(Shared.Logic.LandGen)
local LandTerrain = require(Shared.Logic.LandTerrain)
local Lands = require(Shared.Data.Lands)
local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Rng = require(Shared.Logic.Rng)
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
	local blocks = TerrainWriter.write(ctx.origin, L.half, L.voxels, L.MATERIALS, {
		bottom = -24,
		top = 48,
		margin = 64,
		topOf = L.blockTop,
		pace = pace,
		clip = WorldSeam.blockClip(land.id),
	})
	pace()
	local rim = L.T.rim
	if rim then
		Build.rimWalls(ctx, WorldSeam.clipWalls(land.id, rim.walls()))
	end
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
		for _, b in gen.builds do
			local lods = if b.tag == "trees" then { shell = true } else { shell = true, detail = true }
			local result = BlueprintBuild.build(b :: any, ctx.origin, lods, folderFor(b.tag), nil, kit)
			parts += result.parts
			pace()
		end
		for _, sign in gen.signs do
			Prefabs.signpost(ctx, sign.x, sign.z, sign.rot, sign.nameKey)
		end
		local h = L.half
		Build.zone(ctx, "yellow", land.nameKey, -h, -h, h, h)
		for _, zone in gen.zones do
			local r = zone.rect
			Build.zone(ctx, "yellow", zone.nameKey, r[1], r[2], r[3], r[4])
		end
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

-- Writes every active land under `root` (Workspace.World). Returns the number of terrain blocks written.
function LandWriter.writeAll(root: Instance, pace: (() -> ())?): number
	local step = pace or function() end
	local total = 0
	for _, land in Lands.active() do
		local started = os.clock()
		local blocks, parts = writeLand(land, root, step)
		total += blocks
		log:info("%s: %d terrain blocks, %d parts in %.2f s", land.id, blocks, parts, os.clock() - started)
	end
	return total
end

return LandWriter
