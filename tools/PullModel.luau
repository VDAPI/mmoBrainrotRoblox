--!strict
-- The groups of a map standing as the server places them (Services/MonsterService: a camp's group in its seat or out,
-- the rest by Logic/SpawnPlaces), and what a hit on each brings. Used by tools/pull_size.luau and
-- tests/spawnplaces.spec.luau.

local Areas = require("../src/shared/Data/Areas")
local GroundSpawns = require("../src/shared/Logic/GroundSpawns")
local Maps = require("../src/shared/Data/Maps")
local Rng = require("../src/shared/Logic/Rng")
local SpawnPlaces = require("../src/shared/Logic/SpawnPlaces")
local SpawnerPlan = require("../src/shared/Logic/SpawnerPlan")
local Spawns = require("../src/shared/Data/Spawns")

local PullModel = {}

export type Entry = SpawnerPlan.Entry
export type Group = { e: Entry, x: number, z: number, up: boolean, shape: SpawnPlaces.Shape, partner: number? }
export type Row = {
	groups: number,
	members: number,
	largest: number,
	most: number,
	sum: number,
	hits: number,
	failed: number,
	who: string,
	walking: { number },
}

local plans: { [string]: { Entry } } = {}
function PullModel.plan(mapId: string): { Entry }
	local plan = plans[mapId] or SpawnerPlan.map(mapId, Spawns.byMap[mapId])
	plans[mapId] = plan
	return plan
end

-- Whether the group keeps moving (a loop, a patrol, a herd): it stands nowhere, so it has no fixed neighbours.
function PullModel.walks(e: Entry): boolean
	return e.data.route ~= nil
		or e.herdRoute ~= nil
		or e.pack ~= nil
		or (e.patrol ~= nil and (e.patrol :: any).route ~= nil)
end

-- One round of places for every standing group of the map; `failed[area id]` counts the groups with no room.
function PullModel.place(mapId: string, rng: Rng.Rng, failed: { [string]: number }): { Group }
	local def, size = Areas.byMap[mapId] :: any, (Maps.get(mapId) :: any).size
	local out: { Group } = {}
	local byId: { [string]: number } = {}
	local crowds: { [string]: SpawnPlaces.Crowd } = {}
	local late: { Entry } = {}
	local function stand(e: Entry, x: number, z: number)
		table.insert(out, { e = e, x = x, z = z, up = e.data.under == true, shape = e.shape :: SpawnPlaces.Shape })
		byId[e.data.id] = #out
	end
	for _, e in PullModel.plan(mapId) do
		if e.data.lair or not e.data.areaId or PullModel.walks(e) then
			continue
		end
		local p = e.data.position
		if e.data.post and (e.data.partner or e.variant ~= "normal" or e.data.under or SpawnPlaces.seat(rng)) then
			stand(e, p.x, p.z)
		else
			table.insert(late, e)
		end
	end
	rng:shuffle(late)
	for _, e in late do
		local shape = e.shape :: SpawnPlaces.Shape
		local own = SpawnPlaces.apart(shape, shape)
		local taken: { { number } } = {}
		for _, g in out do
			table.insert(taken, { g.x, g.z, SpawnPlaces.apart(shape, g.shape) })
		end
		for _, o in late do
			if o ~= e and o.data.post and byId[o.data.id] == nil then
				table.insert(taken, {
					o.data.position.x,
					o.data.position.z,
					SpawnPlaces.apart(shape, o.shape :: SpawnPlaces.Shape),
				})
			end
		end
		local home = nil
		if e.patrol and SpawnPlaces.seat(rng) then
			for _, h in e.homes or {} do
				local free = true
				for _, t in taken do
					free = free and (t[1] - h.x) ^ 2 + (t[2] - h.z) ^ 2 >= t[3] ^ 2
				end
				if free then
					home = h
					break
				end
			end
		end
		if home then
			stand(e, home.x, home.z)
			continue
		end
		local crowd: SpawnPlaces.Crowd?
		local near = e.data.near
		if near then
			crowd = {
				x = near[1],
				z = near[2],
				untilAt = math.huge,
				camp = true,
				r = math.max(SpawnPlaces.CROWD.radius, own * SpawnPlaces.CROWD.spread),
				always = true,
			}
		else
			crowd = SpawnPlaces.crowd(def, e.area, size, rng, 0, crowds[e.area.id], own)
			crowds[e.area.id] = crowd :: any
		end
		local x, z = SpawnPlaces.spot(def, e.area, size, rng, taken, crowd, nil)
		if x and z then
			stand(e, x, z)
		else
			failed[e.area.id] = (failed[e.area.id] or 0) + 1
		end
	end
	for _, g in out do
		g.partner = if g.e.data.partner then byId[g.e.data.partner] else nil
	end
	return out
end

-- Per hunting ground: its groups, the largest one and the pulls of `rounds` rounds of places.
function PullModel.run(mapId: string, rounds: number): { [string]: Row }
	local rows: { [string]: Row } = {}
	for _, area in (Areas.byMap[mapId] :: any).areas do
		rows[area.id] = {
			groups = 0,
			members = 0,
			largest = 0,
			most = 0,
			sum = 0,
			hits = 0,
			failed = 0,
			who = "",
			walking = {},
		}
	end
	for _, e in PullModel.plan(mapId) do
		local row = if e.data.areaId then rows[e.data.areaId] else nil
		if not row or e.data.lair or e.variant ~= "normal" then
			continue
		end
		row.groups += 1
		local sizes = SpawnerPlan.sizesOf(e)
		row.members += (if sizes
			then GroundSpawns.meanSize(sizes)
			elseif e.data.herd then (e.data.herd.size[1] + e.data.herd.size[2]) / 2
			else e.maxSize) + (if e.leader then 1 else 0)
		row.largest = math.max(row.largest, e.maxSize)
		if PullModel.walks(e) then
			table.insert(row.walking, e.maxSize)
		end
	end
	local rng = Rng.new(Rng.seedOf(`pull:{mapId}`))
	for _ = 1, rounds do
		local failed: { [string]: number } = {}
		local groups = PullModel.place(mapId, rng, failed)
		for id, n in failed do
			rows[id].failed += n
		end
		for i, g in groups do
			local row = rows[g.e.data.areaId :: string]
			if not row or g.e.variant ~= "normal" then
				continue
			end
			local n = 0
			local ids = {}
			for _, k in SpawnPlaces.pull(groups, i) do
				if groups[k].up == g.up then -- the hold's upper court lies over the ground
					n += groups[k].e.maxSize
					table.insert(ids, groups[k].e.data.id)
				end
			end
			row.hits += 1
			row.sum += n
			if n > row.most then
				row.most = n
				row.who = table.concat(ids, " + ")
			end
		end
	end
	return rows
end

return PullModel
