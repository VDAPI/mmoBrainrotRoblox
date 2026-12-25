--!strict
-- Dangers of the mountain shortcuts (open world S5, PLAN §12; numbers and places: Data/WayDangers). Pure (Lune):
--   * `spawners`: the guard groups and elites of every shortcut standing on a map's part of it, as Data/Spawns
--     records (map-relative positions on the pass's floor; Data/Spawns adds them with the open world layout on),
--   * `zones`: the falling-rock stretches (world studs) and `zoneAt` / `pick` for RockfallService: which zone a
--     player stands in, and where on its floor the next rock lands.
-- Both empty with the layout off (`on` nil = the running place, false in Lune).

local AreaSpawns = require("./AreaSpawns")
local PassTerrain = require("./PassTerrain")
local Rng = require("./Rng")
local TerrainLayers = require("./TerrainLayers")
local WorldSeam = require("./WorldSeam")
local SpawnTypes = require("../Data/Spawns/Types")
local WayDangers = require("../Data/WayDangers")
local WorldLayout = require("../Data/WorldLayout")
local Pace = require("../Util/Pace")

local PassDangers = {}

PassDangers.RADIUS = 4 -- studs round its point a guard group's members stand in
PassDangers.ZONE_HEIGHT = 16 -- a player this far over or under the zone's floor is not in it

export type Zone = {
	id: string,
	way: string,
	pass: PassTerrain.Pass,
	s0: number, -- way positions (studs along the way) of the stretch
	s1: number,
}

local function use(on: boolean?): boolean
	return if on == nil then true else on
end

-- The pass of a shortcut with dangers, nil when either map is not open under the layout.
local function passOf(wayId: string, _on: boolean): PassTerrain.Pass?
	local pass = PassTerrain.get(wayId)
	if not pass then
		return nil
	end
	if not WorldLayout.isOpen(pass.way.from) or not WorldLayout.isOpen(pass.way.to) then
		return nil
	end
	return pass
end

-- World point (x, y, z) on the pass's floor at way position `s`, `off` studs right of the way.
function PassDangers.floorPoint(pass: PassTerrain.Pass, s: number, off: number): (number, number, number)
	local x, z, dx, dz = TerrainLayers.pointAt(pass.line, s)
	local px, pz = x - dz * off, z + dx * off
	return px, pass.height(px, pz), pz
end

-- The map (of the way's two) whose square holds the world point; past both squares the nearer one's.
local function mapAt(pass: PassTerrain.Pass, x: number, z: number, on: boolean): string
	local best, bestD = pass.way.from, math.huge
	for _, id in { pass.way.from, pass.way.to } do
		local sq = WorldSeam.square(id, on)
		if sq then
			local d = math.max(math.abs(x - sq.x) - sq.hx, math.abs(z - sq.z) - sq.hz)
			if d < bestD then
				best, bestD = id, d
			end
		end
	end
	return best
end

local function sortedWays(): { string }
	local ids: { string } = {}
	for id in WayDangers.ways do
		table.insert(ids, id)
	end
	table.sort(ids)
	return ids
end

-- The guard spawners of every shortcut that stand on `mapId`'s part of it (Data/Spawns records, map-relative).
function PassDangers.spawners(mapId: string, on: boolean?): { SpawnTypes.Spawner }
	local out: { SpawnTypes.Spawner } = {}
	local layout = use(on)
	if not layout then
		return out
	end
	local offset = WorldLayout.offset(mapId)
	if not offset then
		return out
	end
	for _, wayId in sortedWays() do
		local danger = WayDangers.ways[wayId]
		local pass = passOf(wayId, layout)
		if not pass then
			continue
		end
		for i, guard in danger.guards do
			local x, y, z = PassDangers.floorPoint(pass, pass.at(guard.at), guard.off)
			if mapAt(pass, x, z, layout) ~= mapId then
				continue
			end
			local members: { string } = {}
			for k = 1, guard.count do
				table.insert(members, guard.kinds[(k - 1) % #guard.kinds + 1])
			end
			local range = AreaSpawns.levelRange(danger.level, members)
			local respawn = if guard.elite then danger.eliteRespawn else danger.respawn
			table.insert(out, {
				id = `{wayId}_guard_{i}`,
				monster = members[1],
				members = members,
				variant = if guard.elite then "elite" else "normal",
				level = { min = range.min, max = range.max },
				position = {
					x = math.floor(x - offset.x + 0.5),
					y = math.floor(y + 0.5),
					z = math.floor(z - offset.z + 0.5),
				},
				radius = PassDangers.RADIUS,
				count = #members,
				respawn = { min = respawn[1], max = respawn[2] },
				post = true,
			})
		end
	end
	return out
end

local zoneCache: { [boolean]: { Zone } } = {}
-- The falling-rock zones of every shortcut under the layout.
function PassDangers.zones(on: boolean?): { Zone }
	local layout = use(on)
	local cached = zoneCache[layout]
	if cached then
		return cached
	end
	local out: { Zone } = {}
	if layout then
		for _, wayId in sortedWays() do
			local pass = passOf(wayId, layout)
			if pass then
				for i, r in WayDangers.ways[wayId].rockfalls do
					table.insert(out, {
						id = `{wayId}_rocks_{i}`,
						way = wayId,
						pass = pass,
						s0 = pass.at(r.from),
						s1 = pass.at(r.to),
					})
				end
			end
		end
	end
	zoneCache[layout] = out
	return out
end

-- The zone the world point stands in (on the floor of its stretch, within ZONE_HEIGHT of it), or nil.
function PassDangers.zoneAt(x: number, y: number, z: number, on: boolean?): Zone?
	for _, zone in PassDangers.zones(on) do
		local pass = zone.pass
		local b = pass.box
		if x >= b.x1 and x <= b.x2 and z >= b.z1 and z <= b.z2 then
			local d, s = pass.near(x, z)
			if s >= zone.s0 and s <= zone.s1 and d <= pass.halfAt(s) + 2 then
				if math.abs(y - pass.floorAt(s)) <= PassDangers.ZONE_HEIGHT then
					return zone
				end
			end
		end
	end
	return nil
end

-- Where the next rock of a zone lands near a target at world (x, z): within `spread` studs of it, kept on the floor
-- of the stretch. Returns the world point on the ground.
function PassDangers.pick(zone: Zone, x: number, z: number, spread: number, rng: Rng.Rng): (number, number, number)
	local pass = zone.pass
	local d, s = pass.near(x, z)
	local side = pass.sideAt(x, z)
	local lat = side * d + rng:float(-spread, spread)
	s = math.clamp(s + rng:float(-spread, spread), zone.s0, zone.s1)
	local half = pass.halfAt(s) - 1
	return PassDangers.floorPoint(pass, s, math.clamp(lat, -half, half))
end

Pace.tick()

return PassDangers
