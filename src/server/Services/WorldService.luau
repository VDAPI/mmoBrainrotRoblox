--!strict
-- Builds the world at startup and answers spawn/bounds questions about maps.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CameraClear = require(ReplicatedStorage.Shared.Logic.CameraClear)
local Lands = require(ReplicatedStorage.Shared.Data.Lands)
local Maps = require(ReplicatedStorage.Shared.Data.Maps)
local MapTerrain = require(ReplicatedStorage.Shared.Logic.MapTerrain)
local Respawn = require(ReplicatedStorage.Shared.Logic.Respawn)
local Town = require(ReplicatedStorage.Shared.Data.Town)
local TownTerrain = require(ReplicatedStorage.Shared.Logic.TownTerrain)
local WorldLayout = require(ReplicatedStorage.Shared.Data.WorldLayout)
local WorldRegions = require(ReplicatedStorage.Shared.Logic.WorldRegions)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)
local BuildGuard = require(script.Parent.Parent.World.BuildGuard)
local WorldBuilder = require(script.Parent.Parent.World.WorldBuilder)

local WorldService = {
	Name = "WorldService",
}

local function mapOrigin(map: Maps.MapDef): Vector3
	return Vector3.new(map.offset.x, map.offset.y, map.offset.z)
end

-- True when the position lies inside the map's footprint and above its floor.
function WorldService.IsInsideMap(mapId: string, position: Vector3): boolean
	local map = Maps.get(mapId)
	if not map then
		return false
	end
	local local_ = position - mapOrigin(map)
	return math.abs(local_.X) <= map.size.x / 2
		and math.abs(local_.Z) <= map.size.z / 2
		and local_.Y > -40
		and local_.Y < 500
end

-- The one world (Data/WorldLayout): IsInsideMap, or on a walked way or a land of this map (Logic/WorldRegions: the
-- gorge between the city and Duskwood lies outside both squares).
function WorldService.IsInsideRegion(mapId: string, position: Vector3): boolean
	if WorldService.IsInsideMap(mapId, position) then
		return true
	end
	local map = Maps.get(mapId)
	if not map or not WorldRegions.belongs(mapId, position.X, position.Z) then
		return false
	end
	local y = position.Y - map.offset.y
	return y > -40 and y < 500
end

function WorldService.GetSpawnCFrame(mapId: string): CFrame
	-- S127: an unknown map falls back to the home map of the server (the capital; the pit on an arena server)
	local map = Maps.get(mapId) or Maps.get(ServerMode.homeMap()) or Maps.get("city")
	assert(map, "WorldService: city map missing")
	local ground = WorldService.GroundCFrame(map.id, map.spawn.x, map.spawn.z).Position
	if map.id == "city" then
		-- Studio review 2026-10-31: the plan's way (through the fountain to the stairs), like the city's SpawnPoint
		return CFrame.new(ground) * CFrame.Angles(0, math.rad(Town.city.spawn.facing), 0)
	end
	-- Face the map centre.
	return CFrame.lookAt(ground, Vector3.new(map.offset.x, ground.Y, map.offset.z + 0.001))
end

-- Where to place a character returning to a saved location (falls back to the map spawn). Saved inside a
-- dungeon -> in front of that dungeon's entrance; on a map that is not built -> the capital.
function WorldService.ResolveLocation(mapId: string, x: number, y: number, z: number): CFrame
	local map = Maps.get(mapId)
	if map and map.biome == "dungeon" then
		for _, cave in Maps.byId do
			if cave.dungeonEntrance and cave.dungeonRegion and `dungeon_{cave.dungeonRegion}` == mapId then
				local e = cave.dungeonEntrance
				return CFrame.new(mapOrigin(cave) + Vector3.new(e.x - 20, e.y + 4, e.z))
			end
		end
	end
	if not map or not WorldService.IsBuilt(mapId) then
		return WorldService.GetSpawnCFrame(ServerMode.homeMap())
	end
	local position = Vector3.new(x, y, z)
	if (x ~= 0 or y ~= 0 or z ~= 0) and not WorldRegions.savedOnMap(mapId, x, z) then
		-- owner 2026-12-17 (the one world is the only layout): a spot saved under the old portal layout (the regions
		-- 4000 studs apart) is not on its map any more: the map's arrival point (Logic/WorldRegions.savedOnMap)
		return WorldService.GetSpawnCFrame(mapId)
	end
	if (x ~= 0 or y ~= 0 or z ~= 0) and WorldService.IsInsideMap(mapId, position) then
		if mapId == "city" then
			-- S21: a position saved in the old city may now be inside a house or under the terrain.
			local lx, lz = x - map.offset.x, z - map.offset.z
			local ground = map.offset.y + TownTerrain.heightAt(lx, lz)
			if TownTerrain.isOpen(lx, lz) and y >= ground - 2 then
				return CFrame.new(x, math.max(y, ground + 3), z)
			end
			return WorldService.GetSpawnCFrame(mapId)
		end
		-- S26: on a reshaped map an old position may now be under a hill: stand on the ground there.
		local lx, lz = x - map.offset.x, z - map.offset.z
		local planned = MapTerrain.height(mapId, lx, lz)
		if planned then
			local ground = map.offset.y + planned
			return CFrame.new(x, math.max(y, ground + 3), z)
		end
		return CFrame.new(position + Vector3.new(0, 3, 0))
	end
	if (x ~= 0 or y ~= 0 or z ~= 0) and WorldService.IsInsideRegion(mapId, position) then
		-- Open world S1: saved on a walked way past the map's square (the gorge): the floor under the spot, else the
		-- map's spawn (the way's terrain may have changed since)
		local floor = WorldService.FloorUnder(mapId, position + Vector3.new(0, 40, 0), 120)
		if floor and WorldService.CanStand(mapId, floor) then
			return CFrame.new(floor + Vector3.new(0, 4, 0))
		end
	end
	return WorldService.GetSpawnCFrame(mapId)
end

-- Underground maps keep a short ray that starts under their roof.
local LOW_RAY_BIOMES = { cave = true, crypt = true, dungeon = true }

local function raycastDown(from: Vector3, length: number, include: { Instance }): RaycastResult?
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = include
	params.IgnoreWater = true
	return workspace:Raycast(from, Vector3.new(0, -length, 0), params)
end

-- Standing CFrame on the ground at a map-relative point. Underground maps: one short ray (terrain and map
-- geometry) starting 16 studs up, under the roof. Outdoors (S21: the city's castle hill is at y 20 and the
-- hills past its walls reach ~55): the terrain surface from high above first, then map geometry from 16 studs
-- over that surface (bridges, floors), so tree crowns and roofs never catch the ray. In the city a miss falls
-- back to the plan's height (TownTerrain; S26: every map with a height function, Logic/MapTerrain).
function WorldService.GroundCFrame(mapId: string, x: number, z: number): CFrame
	local map = Maps.get(mapId)
	if not map then
		return WorldService.GetSpawnCFrame("city")
	end
	local origin = mapOrigin(map)
	local world = workspace:FindFirstChild("World")
	local everything: { Instance } = if world then { workspace.Terrain, world } else { workspace.Terrain }
	local y: number
	if LOW_RAY_BIOMES[map.biome] then
		-- S48: on the cave engine the ray starts just over the floor (rooms are not flat any more)
		local floor = MapTerrain.height(mapId, x, z)
		local hit = raycastDown(origin + Vector3.new(x, if floor then floor + 6 else 16, z), 80, everything)
		y = if hit then hit.Position.Y else origin.Y
	else
		local ground = raycastDown(origin + Vector3.new(x, 200, z), 400, { workspace.Terrain })
		y = if ground then ground.Position.Y else origin.Y + (MapTerrain.height(mapId, x, z) or 0)
		local top = raycastDown(Vector3.new(origin.X + x, y + 16, origin.Z + z), 40, everything)
		if top then
			y = top.Position.Y
		end
	end
	return CFrame.new(Vector3.new(origin.X + x, y + 4, origin.Z + z)) * CFrame.Angles(0, math.atan2(x, z), 0)
end

-- S29: ground and free spots for placing figures ----------------------------------------------------------

-- Character column: feet to the top of the head (with a margin), and the body box checked for walls.
local HEADROOM = 6.5
local BODY = Vector3.new(2, 4.5, 2)
-- Geometry surfaces within STEP_UP over the terrain count as floor (porch, stairs, a square's paving, a bridge
-- deck low over the bank); the ray starts there, so roofs and awnings higher up never catch it.
local STEP_UP = 7
-- How far a ray hit may lie under the plan height (voxel rounding of the smooth terrain on slopes).
local FLOOR_SLACK = 0.5
local SEARCH_RADIUS = 30

-- Terrain plus this map's own geometry, its lands' too (World/LandWriter `Land_<id>`): no NPCs (World.Npcs), gathering
-- nodes, monsters or characters.
local function mapGeometry(mapId: string): { Instance }
	local list: { Instance } = { workspace.Terrain }
	local world = workspace:FindFirstChild("World")
	if world then
		local folder = world:FindFirstChild(mapId)
		if folder then
			table.insert(list, folder)
		end
		for _, land in Lands.active() do
			local built = if land.map == mapId then world:FindFirstChild(`Land_{land.id}`) else nil
			if built then
				table.insert(list, built)
			end
		end
	end
	return list
end

local function castDown(from: Vector3, length: number, include: { Instance }, water: boolean): RaycastResult?
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = include
	params.IgnoreWater = not water
	params.RespectCanCollide = true
	return workspace:Raycast(from, Vector3.new(0, -length, 0), params)
end

-- Studio review 2026-10-31 (the first view in a roof): `at` (a standing CFrame on `mapId`) turned to the facing
-- nearest its own whose start view is clear (Logic/CameraClear.pick): the Roblox camera's first line behind the
-- head and the view ahead hit nothing collidable of the map. A saved spot always faced north, and the city's kit
-- houses keep only invisible collision, which the Roblox camera does not see. At most 2 x CameraClear.COUNT rays.
function WorldService.OpenFacing(mapId: string, at: CFrame): CFrame
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = mapGeometry(mapId)
	params.IgnoreWater = true
	params.RespectCanCollide = true
	local head = at.Position + Vector3.new(0, CameraClear.HEAD, 0)
	local look = at.LookVector
	local yaw = CameraClear.pick(CameraClear.yawOf(look.X, look.Z), function(candidate: number): (number, number)
		local bx, by, bz = CameraClear.behind(candidate, CameraClear.START_PITCH)
		local back = workspace:Raycast(head, Vector3.new(bx, by, bz) * CameraClear.REACH, params)
		local r = math.rad(candidate)
		local ahead = workspace:Raycast(head, Vector3.new(-math.sin(r), 0, -math.cos(r)) * CameraClear.FRONT, params)
		return if back then back.Distance else CameraClear.REACH, if ahead then ahead.Distance else CameraClear.FRONT
	end)
	return CFrame.new(at.Position) * CFrame.Angles(0, math.rad(yaw), 0)
end

-- World point where a figure's feet rest at a map-relative (x, z): the top surface of the terrain or of the
-- map's own collidable geometry no higher than STEP_UP over the terrain. Ignores NPCs and characters.
-- `fromY` (map-relative) overrides where the ray starts (NpcService: just over the plan height).
function WorldService.FloorAt(mapId: string, x: number, z: number, fromY: number?): Vector3
	local map = Maps.get(mapId)
	if not map then
		return WorldService.GetSpawnCFrame("city").Position - Vector3.new(0, 4, 0)
	end
	local origin = mapOrigin(map)
	local geometry = mapGeometry(mapId)
	if LOW_RAY_BIOMES[map.biome] then
		local floor = MapTerrain.height(mapId, x, z)
		local hit =
			castDown(origin + Vector3.new(x, fromY or (if floor then floor + 6 else 16), z), 80, geometry, false)
		return Vector3.new(origin.X + x, if hit then hit.Position.Y else origin.Y, origin.Z + z)
	end
	local start: number
	if fromY then
		start = origin.Y + fromY
	else
		local ground = castDown(origin + Vector3.new(x, 200, z), 400, { workspace.Terrain }, false)
		local y = if ground then ground.Position.Y else origin.Y + (MapTerrain.height(mapId, x, z) or 0)
		start = y + STEP_UP
	end
	local top = castDown(Vector3.new(origin.X + x, start, origin.Z + z), STEP_UP + 40, geometry, false)
	-- FIX 2026-10-14: on a map with a plan height the floor is never under the plan. Terrain written in this frame
	-- (the city, built in WorldService.Init just before NpcService.Start) does not take rays yet: the ray missed
	-- and the fallback `start - STEP_UP` put every city NPC 1 stud under the ground.
	local planned = MapTerrain.height(mapId, x, z)
	local y: number
	if planned then
		local plan = origin.Y + planned
		y = if top then math.max(top.Position.Y, plan - FLOOR_SLACK) else plan
	else
		y = if top then top.Position.Y else start - STEP_UP
	end
	return Vector3.new(origin.X + x, y, origin.Z + z)
end

-- Whether a character fits with its feet at `feet`: no water there, nothing collidable in the body or over
-- the head (to HEADROOM). NPCs count as obstacles here (a character must not land inside one).
local function standable(mapId: string, feet: Vector3): boolean
	local wet = castDown(feet + Vector3.new(0, 2, 0), 4, { workspace.Terrain }, true)
	if wet and wet.Material == Enum.Material.Water then
		return false
	end
	local world = workspace:FindFirstChild("World")
	local include = mapGeometry(mapId)
	local npcs = world and world:FindFirstChild("Npcs")
	if npcs then
		table.insert(include, npcs)
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = include
	params.IgnoreWater = true
	params.RespectCanCollide = true
	if workspace:Raycast(feet + Vector3.new(0, 0.2, 0), Vector3.new(0, HEADROOM, 0), params) then
		return false
	end
	-- Spatial queries never return Terrain: only the map's parts and the NPCs.
	local parts = table.clone(include)
	table.remove(parts, 1)
	local overlap = OverlapParams.new()
	overlap.FilterType = Enum.RaycastFilterType.Include
	overlap.FilterDescendantsInstances = parts
	overlap.RespectCanCollide = true
	local body = CFrame.new(feet + Vector3.new(0, 0.4 + BODY.Y / 2, 0))
	return #workspace:GetPartBoundsInBox(body, BODY, overlap) == 0
end

-- S29: the one "can a character stand here" check for teleports (/tp, /town tp, /npc, the dev panel). Tries the
-- map-relative (x, z), then rings around it (Logic/Respawn.searchOffsets) up to `radius`; returns the standing
-- CFrame (4 studs over the feet, like GroundCFrame) and whether it is a checked free spot. With no free spot:
-- the floor at (x, z) and false.
function WorldService.SafeSpot(mapId: string, x: number, z: number, radius: number?): (CFrame, boolean)
	local map = Maps.get(mapId)
	if not map then
		return WorldService.GetSpawnCFrame("city"), false
	end
	local first = WorldService.FloorAt(mapId, x, z)
	local candidates = { { 0, 0 } }
	for _, offset in Respawn.searchOffsets(radius or SEARCH_RADIUS) do
		table.insert(candidates, offset)
	end
	for _, offset in candidates do
		local px, pz = x + offset[1], z + offset[2]
		local feet = if offset[1] == 0 and offset[2] == 0 then first else WorldService.FloorAt(mapId, px, pz)
		if WorldService.IsInsideRegion(mapId, feet) and math.abs(feet.Y - first.Y) < 12 and standable(mapId, feet) then
			return CFrame.new(feet + Vector3.new(0, 4, 0)) * CFrame.Angles(0, math.atan2(px, pz), 0), true
		end
	end
	return CFrame.new(first + Vector3.new(0, 4, 0)), false
end

-- Owner 2026-12-09 (the Map Stone's own spot): the floor right under a world point, at most `depth` studs down: the
-- terrain or the map's own collidable geometry (never characters, NPCs, mounts or water), or nil.
function WorldService.FloorUnder(mapId: string, from: Vector3, depth: number): Vector3?
	local hit = castDown(from, depth, mapGeometry(mapId), false)
	return if hit then hit.Position else nil
end

-- Whether a character fits with its feet at `feet` (a world point): dry, nothing in the body or over the head.
function WorldService.CanStand(mapId: string, feet: Vector3): boolean
	return standable(mapId, feet)
end

-- SafeSpot turned to face a world point (an NPC, a building).
function WorldService.SafeSpotFacing(mapId: string, x: number, z: number, look: Vector3): (CFrame, boolean)
	local at, ok = WorldService.SafeSpot(mapId, x, z)
	local p = at.Position
	local flat = Vector3.new(look.X, p.Y, look.Z)
	if (flat - p).Magnitude < 0.1 then
		return at, ok
	end
	return CFrame.lookAt(p, flat), ok
end

function WorldService.IsBuilt(mapId: string): boolean
	return WorldBuilder.built[mapId] == true
end

-- S45: fires (mapId) when a map finished building in the background or was rebuilt.
WorldService.MapBuilt = WorldBuilder.MapBuilt

-- Whether a map is still waiting for (or in) its background build.
function WorldService.IsBuilding(mapId: string): boolean
	return table.find(WorldBuilder.late, mapId) ~= nil and not WorldService.IsBuilt(mapId)
end

-- 2026-12-22: whether the ground under a map-relative point still waits for the background build: its map, or the land
-- of the map it lies on (Data/Lands: written after the start, World/LandWriter, while the map itself is built).
function WorldService.IsBuildingAt(mapId: string, x: number, z: number): boolean
	local map = Maps.get(mapId)
	local land = if map and WorldLayout.isOpen(mapId) then Lands.at(map.offset.x + x, map.offset.z + z) else nil
	if land and land.map == mapId and not WorldBuilder.landBuilt[land.id] then
		return true
	end
	return WorldService.IsBuilding(mapId)
end

-- A character waits to stand on `mapId` (or, by its id, on a land of a map that stands): the build takes it next.
local function waits(key: string, more: number)
	local left = (WorldBuilder.waiting[key] or 0) + more
	WorldBuilder.waiting[key] = (if left > 0 then left else nil) :: any
end

-- 2026-12-26: somebody will walk into `mapId` next (a player in one of its caves): it is built before the merely near.
function WorldService.Want(mapId: string)
	if WorldService.IsBuilding(mapId) then
		WorldBuilder.wanted[mapId] = true
	end
end

-- 2027-01-02: why nobody can be taken to `mapId` (or to that point of it) yet, nil when they can. Ground the server is
-- still building after its start says so (the land read as not released yet), and is built before the merely near.
function WorldService.Closed(mapId: string, x: number?, z: number?): string?
	if WorldService.IsBuilding(mapId) or (x and z and WorldService.IsBuildingAt(mapId, x, z)) then
		WorldService.Want(mapId)
		return "portal.building"
	end
	return if WorldService.IsBuilt(mapId) then nil else "portal.closed"
end

-- WaitBuilt for that ground (`character` as there).
function WorldService.WaitBuiltAt(mapId: string, x: number, z: number, timeout: number, character: boolean?): boolean
	local deadline = os.clock() + timeout
	local key: string? = nil
	if character and WorldService.IsBuildingAt(mapId, x, z) then
		local map = Maps.get(mapId)
		local land = if map then Lands.at(map.offset.x + x, map.offset.z + z) else nil
		key = if land and not WorldService.IsBuilding(mapId) then land.id else mapId
		waits(key :: string, 1)
	end
	while WorldService.IsBuildingAt(mapId, x, z) and os.clock() < deadline do
		task.wait(0.25)
	end
	if key then
		waits(key, -1)
	end
	return WorldService.IsBuilt(mapId) and not WorldService.IsBuildingAt(mapId, x, z)
end

-- S45: waits (yields) until a map built in the background is ready, at most `timeout` seconds. True when built.
-- Maps that are not waiting for the background build answer at once.
-- `character` (2026-12-24): a player's character waits to stand there: the build takes that map next and works in bigger
-- slices meanwhile (Logic/BuildPace); the services' own waits (NPCs, letter boxes) change nothing.
function WorldService.WaitBuilt(mapId: string, timeout: number, character: boolean?): boolean
	local deadline = os.clock() + timeout
	if character then
		waits(mapId, 1)
	end
	while WorldService.IsBuilding(mapId) and os.clock() < deadline do
		task.wait(0.25)
	end
	if character then
		waits(mapId, -1)
	end
	return WorldService.IsBuilt(mapId)
end

-- 2026-12-24: whether a world point is within `reach` studs of a wall that closes ground still being built
-- (World/BuildGuard).
function WorldService.ByUnbuilt(position: Vector3, reach: number): boolean
	return BuildGuard.near(position.X, position.Z, reach)
end

-- Seconds the background build of a map took (nil: built at start or not yet).
function WorldService.BackgroundSeconds(mapId: string): number?
	return WorldBuilder.lateSeconds[mapId]
end

-- Gathering node placements collected from the layouts: { { map, kind, x, z } }.
function WorldService.GetNodePlacements(): { WorldBuilder.Placement }
	return WorldBuilder.placements
end

-- Parts per built map (S20, /perf).
function WorldService.PartCounts(): { [string]: number }
	return WorldBuilder.partCounts
end

-- Portal registry: id -> { map, target, position, arrive? }.
function WorldService.GetPortal(id: string): WorldBuilder.Portal?
	return WorldBuilder.portals[id]
end

function WorldService.Rebuild(mapId: string): boolean
	return WorldBuilder.rebuild(mapId)
end

function WorldService.Init()
	-- S127: an arena or tournament server builds only its maps (Data/Maps.serverModes: arena_pit)
	WorldBuilder.build(ServerMode.get())
end

-- S45: the shaped regions (Data/Maps buildLate) are built after every service started, in the background.
function WorldService.Start()
	if ServerMode.isWorld() then
		task.spawn(WorldBuilder.buildLate)
	end
end

return WorldService
