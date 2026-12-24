--!strict
-- What the respawn times do to a hunting ground: `lune run tools/spawn_sim.luau [map]`. Every ground of the open world
-- (Logic/SpawnerPlan's groups, their places rolled by Logic/SpawnPlaces) is hunted for an hour by 1, 3 and 6 players who
-- always walk to the nearest living group; a line per ground: members killed per player and hour with the respawns of
-- 2026-12-09 (`old`, seconds by profile) and today's, the share of the ground's members alive, the seconds walked between
-- fights, and how the places come out: groups that found no fresh place, studs between two places of one group, groups
-- standing in the crowd. A model for comparing numbers, not a promise (one fight = FIGHT s a member).

local process = require("@lune/process")

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local GroundSpawns = require("../src/shared/Logic/GroundSpawns")
local AreaProfiles = require("../src/shared/Data/AreaProfiles")
local Maps = require("../src/shared/Data/Maps")
local Rng = require("../src/shared/Logic/Rng")
local SpawnPlaces = require("../src/shared/Logic/SpawnPlaces")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")

local FIGHT, SPEED, REST = 5, 16, 2
local HOUR = 3600
local OLD = { exp = 14, loot = 33, gold = 23, none = 23 }

type Group = { size: number, x: number, z: number, at: number?, alive: boolean, last: { number }?, taken: boolean? }

local function sizeOf(e: any, area: any): number
	local data = e.data
	if data.herd then
		return (data.herd.size[1] + (data.herd.size[2] or data.herd.size[1])) / 2
	elseif e.patrol and area.packs then
		return (area.packs.size[1] + area.packs.size[2]) / 2
	elseif e.pack then
		return (e.pack.size.min + e.pack.size.max) / 2
	end
	local profile = AreaProfiles.get(area.profile)
	return GroundSpawns.meanSize(data.sizes or if profile then profile.sizeWeights else AreaSpawns.GROUP_SIZE_WEIGHTS)
end

local function run(def: any, area: any, sizes: { number }, players: number, respawn: number, fresh: boolean)
	local rng = Rng.new(Rng.seedOf(`sim:{area.id}:{players}`))
	local size = Maps.get(def.map :: string) :: any
	local crowd: any = nil
	local groups: { Group } = {}
	local stat = {
		kills = 0,
		walk = 0,
		fights = 0,
		alive = 0,
		samples = 0,
		failed = 0,
		rolls = 0,
		moved = 0,
		moves = 0,
		crowded = 0,
	}
	local function place(g: Group, now: number)
		local taken = {}
		for _, o in groups do
			if o ~= g and o.alive then
				table.insert(taken, { o.x, o.z })
			end
		end
		local x, z
		if fresh then
			crowd = SpawnPlaces.crowd(def, area, size.size, rng, now, crowd)
			x, z = SpawnPlaces.spot(def, area, size.size, rng, taken, crowd, g.last)
		else
			x, z = AreaSpawns.randomSpot(def, area, size.size, rng, taken, AreaSpawns.MIN_GROUP_DISTANCE * 0.75, 20)
		end
		stat.rolls += 1
		if x and z then
			if g.last then
				stat.moved += math.sqrt((x - g.last[1]) ^ 2 + (z - g.last[2]) ^ 2)
				stat.moves += 1
			end
			g.x, g.z = x, z
		else
			stat.failed += 1
		end
		g.last = { g.x, g.z }
		g.alive, g.at, g.taken = true, nil, nil
	end
	for _, n in sizes do
		local r = area.rect
		local g: Group = { size = n, x = (r[1] + r[3]) / 2, z = (r[2] + r[4]) / 2, alive = false }
		place(g, 0)
		table.insert(groups, g)
	end
	local hunters = {}
	for i = 1, players do
		local g = groups[(i - 1) % #groups + 1]
		table.insert(hunters, { x = g.x, z = g.z, free = 0, on = nil :: Group? })
	end
	for now = 1, HOUR do
		for _, g in groups do
			if g.at and now >= g.at then
				place(g, now)
			end
		end
		for _, h in hunters do
			if now < h.free then
				continue
			end
			local done = h.on
			if done then
				h.on = nil
				done.alive, done.at = false, now + respawn
				stat.kills += done.size
			end
			local best, far = nil :: Group?, math.huge
			for _, g in groups do
				if g.alive and not g.taken then
					local d = math.sqrt((g.x - h.x) ^ 2 + (g.z - h.z) ^ 2)
					if d < far then
						best, far = g, d
					end
				end
			end
			if best then
				best.taken = true
				h.on, h.x, h.z = best, best.x, best.z
				h.free = now + far / SPEED + best.size * FIGHT + REST
				stat.walk += far / SPEED
				stat.fights += 1
			else
				stat.walk += 1
			end
		end
		if now % 10 == 0 then
			local all, live, inside = 0, 0, 0
			for _, g in groups do
				all += g.size
				if g.alive then
					live += g.size
					if crowd and (g.x - crowd.x) ^ 2 + (g.z - crowd.z) ^ 2 < SpawnPlaces.CROWD.radius ^ 2 then
						inside += 1
					end
				end
			end
			stat.alive += live / all
			stat.crowded += inside
			stat.samples += 1
		end
	end
	return {
		kills = stat.kills / players,
		alive = stat.alive / stat.samples,
		walk = stat.walk / math.max(1, stat.fights),
		failed = stat.failed / stat.rolls,
		moved = stat.moved / math.max(1, stat.moves),
		crowded = stat.crowded / stat.samples,
	}
end

local total = { [1] = { 0, 0 }, [3] = { 0, 0 }, [6] = { 0, 0 } }
print("ground | groups members | players: old->new kills/h (%), alive | walk s | no place, moved, crowd")
for mapId, def in Areas.byMap do
	if process.args[1] and process.args[1] ~= mapId then
		continue
	end
	local plan = SpawnerPlan.map(mapId, Spawns.byMap[mapId])
	for _, area in (def :: any).areas do
		local sizes, members = {}, 0
		for _, e in plan do
			if e.data.areaId == area.id and e.variant == "normal" and not e.data.lair then
				local n = sizeOf(e, area)
				table.insert(sizes, n)
				members += n
			end
		end
		if #sizes == 0 then
			continue
		end
		local line = string.format("%-24s %2d %3d", area.id, #sizes, members)
		local last
		for _, players in { 1, 3, 6 } do
			local old = run(def, area, sizes, players, OLD[area.profile or "none"], false)
			local new = run(def, area, sizes, players, AreaSpawns.RESPAWN.min, true)
			total[players][1] += old.kills
			total[players][2] += new.kills
			line ..= string.format(
				" | %dp %d->%d (%+d%%) %d%%",
				players,
				old.kills,
				new.kills,
				(new.kills / old.kills - 1) * 100,
				new.alive * 100
			)
			last = if players == 1 then { old, new } else last
		end
		local o, n = last[1], last[2]
		print(
			line
				.. string.format(
					" | %.1f->%.1f | %d%%->%d%%, %d->%d, %.1f",
					o.walk,
					n.walk,
					o.failed * 100,
					n.failed * 100,
					o.moved,
					n.moved,
					n.crowded
				)
		)
	end
end
for _, players in { 1, 3, 6 } do
	print(string.format("%d players: %+.0f%%", players, (total[players][2] / total[players][1] - 1) * 100))
end
