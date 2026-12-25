--!strict
-- Every monster group the world server runs (S6 density, docs/zespol/swiat/PLAN.md §11): the spawners of Data/Spawns
-- expanded the way MonsterService has always done at start (moved here from MonsterService.Init, so the tests and the
-- budget measure the same groups the server runs):
--   * an area of a map whose generator plans pack homes (Logic/AshenPatrol) runs those packs in place of its roaming
--     groups (the area's first generated group lends them its record);
--   * every area / cave group without its own ground rules (`role`) gets AreaSpawns.extraGroups copies;
--   * on a map of the open world (Data/WorldLayout) a hunting ground with Data/HuntPacks gets its moving packs;
--   * R08: on a map of the open world a hunting ground whose monster camp stands (Data/WorldModels camp) keeps its
--     first group at home: a post in the camp's plaza led by the camp's kind (Duskwood's trolls and cultists; the
--     Meadows' grounds place their camp group themselves, Data/MeadowsGrounds, Ashen's packs Logic/AshenGen/Grounds).
--     A camp with an upper floor (camp.upper: the giants' hold) keeps the area's second group there too.
--   * 2026-12-24 (owner: hitting one wolf of a camp brought six): a group of a hunting ground larger than
--     Combat.pullLimit stands divided (`divide`) into packs of at most that many, each its own group (its own fight,
--     respawn and place): the first keeps the group's seat, loop or road, the others roam, a camp's beside it. The
--     ground's members stay as many (or a few less). Whole stay: the Frost Peaks' walking packs (level 70 and up),
--     hideouts, caves, tunnels and passes.
-- Plain data (no Roblox types): positions are { x, y, z } world tables; MonsterService turns them into its runtime.
-- `maxSize` = the most members a group can bring in one spawn (its leader Elite included): what the budget
-- (Logic/MonsterBudget) reserves for a group that has not spawned yet.

local AreaProfiles = require("../Data/AreaProfiles")
local AreaSpawns = require("./AreaSpawns")
local AshenPatrol = require("./AshenPatrol")
local Areas = require("../Data/Areas")
local Combat = require("../Data/Combat")
local FrostPacks = require("./FrostPacks")
local GroundSpawns = require("./GroundSpawns")
local HuntPacks = require("../Data/HuntPacks")
local MapTerrain = require("./MapTerrain")
local MeadowsGrounds = require("../Data/MeadowsGrounds")
local Maps = require("../Data/Maps")
local Monsters = require("../Data/Monsters")
local Rng = require("./Rng")
local SpawnPlaces = require("./SpawnPlaces")
local SpawnTypes = require("../Data/Spawns/Types")
local WorldGen = require("./WorldGen")
local WorldLayout = require("../Data/WorldLayout")
local WorldModels = require("./WorldModels")

type Spawner = SpawnTypes.Spawner

local SpawnerPlan = {}

export type Point = { x: number, y: number, z: number }

export type Entry = {
	data: Spawner,
	mapId: string,
	offset: Point,
	origin: Point,
	kinds: { string },
	variant: "normal" | "elite" | "elite2",
	size: { x: number, z: number },
	leader: boolean?,
	area: any?,
	areas: any?,
	cave: any?,
	pack: HuntPacks.Pack?,
	patrol: AshenPatrol.Spec?,
	homes: { AshenPatrol.Home }?, -- the homes of the pack's hunting ground (a home pack rolls one each spawn)
	walk: GroundSpawns.Walk?,
	herdRoute: FrostPacks.Route?,
	herdWalk: FrostPacks.State?,
	indexed: boolean?, -- found by its id (an ambush finds its partner): the map's own spawners
	maxSize: number,
	-- 2026-12-24: what the group is to its neighbours (Logic/SpawnPlaces.apart); nil in no plan
	shape: SpawnPlaces.Shape?,
}

-- The largest key with a positive weight.
local function topKey(weights: { [number]: number }?): number
	local top = 0
	if weights then
		for k, w in weights do
			if w > 0 and k > top then
				top = k
			end
		end
	end
	return top
end

-- The most members one spawn of `e` can bring (pack leader and followers included).
local function maxSizeOf(e: Entry): number
	local data = e.data
	local n = data.count
	if data.variant == "normal" and data.lair == nil then
		if data.herd and e.herdRoute then
			n = data.herd.size[2] or data.herd.size[1]
		elseif data.sizes then
			n = topKey(data.sizes)
		elseif e.patrol and e.area and e.area.packs then
			n = e.area.packs.size[2]
		elseif e.pack then
			n = e.pack.size.max
		elseif e.area then
			local profile = AreaProfiles.get(e.area.profile)
			n = topKey(if profile then profile.sizeWeights else AreaSpawns.GROUP_SIZE_WEIGHTS)
		elseif e.cave then
			n = topKey(AreaSpawns.GROUP_SIZE_WEIGHTS)
		end
	end
	if e.leader then
		n = math.max(n, Combat.packLeader.followers) + 1
	end
	return math.max(n, data.count, 1)
end

local function add(a: Point, b: Point): Point
	return { x = a.x + b.x, y = a.y + b.y, z = a.z + b.z }
end

-- The size weights an entry's group rolls (nil: a fixed count, or a group that is never divided).
local function sizesOf(e: Entry): { [number]: number }?
	local data = e.data
	if data.variant ~= "normal" or data.lair or data.herd or not e.area then
		return nil
	end
	local function even(min: number, max: number): { [number]: number }
		local out = {}
		for n = min, max do
			out[n] = 1
		end
		return out
	end
	if data.sizes then
		return data.sizes
	elseif e.patrol and e.area.packs then
		return even(e.area.packs.size[1], e.area.packs.size[2])
	elseif e.pack then
		return even(e.pack.size.min, e.pack.size.max)
	end
	local profile = AreaProfiles.get(e.area.profile)
	return if profile then profile.sizeWeights else AreaSpawns.GROUP_SIZE_WEIGHTS
end
SpawnerPlan.sizesOf = sizesOf

-- The most monsters one ordinary group of `area` may hold, its leading Elite included (Combat.pullLimit).
function SpawnerPlan.limit(area: { lv: { number } }): number
	local rules = Combat.pullLimit
	return if area.lv[2] <= rules.lowTo then rules.low else rules.high
end

-- Size weights of the mean `mean`: the two whole sizes beside it.
local function around(mean: number): { [number]: number }
	local low = math.floor(mean + 1e-6)
	local part = mean - low
	if part < 0.01 then
		return { [low] = 1 }
	end
	return { [low] = 1 - part, [low + 1] = part }
end

-- The size weights of the packs a group of size weights `sizes` stands in, none larger than `limit` (`first`: the most
-- of the first pack, fewer when an Elite or an ambush across the road fights with it). Together they bring as many as
-- the group did on average, or a little less. One entry: the group stays whole.
function SpawnerPlan.divide(sizes: { [number]: number }, limit: number, first: number?): { { [number]: number } }
	local mean = GroundSpawns.meanSize(sizes)
	local own = first or limit
	if topKey(sizes) <= own then
		return { sizes }
	end
	local out: { { [number]: number } } = {}
	local rest = mean
	if own < limit or mean <= own then
		-- the first pack: the group's own sizes up to its limit
		local capped: { [number]: number } = {}
		for n, w in sizes do
			local k = math.min(n, own)
			capped[k] = (capped[k] or 0) + w
		end
		table.insert(out, capped)
		rest -= GroundSpawns.meanSize(capped)
	end
	if rest >= 1 then
		local count = math.max(1, math.ceil(rest / limit - 0.05))
		for _ = 1, count do
			table.insert(out, around(math.min(limit, rest / count)))
		end
	end
	return out
end

-- `out` with every group of a hunting ground divided into its packs (see the head of this file).
local function dividePacks(out: { Entry }, size: { x: number, z: number }): { Entry }
	local list: { Entry } = {}
	local taken: { { number } } = {}
	for _, e in out do
		table.insert(taken, { e.data.position.x, e.data.position.z })
	end
	for _, e in out do
		local sizes = sizesOf(e)
		if not sizes or not e.area then
			table.insert(list, e)
			continue
		end
		local limit = SpawnerPlan.limit(e.area)
		-- an ambush: two on one side of the road, the rest of a pull on the other
		local first: number? = nil
		if e.leader then
			first = limit - 1
		elseif e.data.partner then
			first = if e.data.side == 1 then math.ceil(limit / 2) else math.floor(limit / 2)
		end
		local parts = SpawnerPlan.divide(sizes, limit, first)
		if #parts == 1 and parts[1] == sizes then
			table.insert(list, e)
			continue
		end
		for n, weights in parts do
			local data = table.clone(e.data)
			local copy = table.clone(e)
			copy.data = data
			data.sizes = weights
			data.members = nil
			data.count = math.floor(GroundSpawns.meanSize(weights) + 0.5)
			if n > 1 then
				data.id = `{e.data.id}_s{n}`
				if data.post and not data.partner then
					local camp: WorldModels.Camp? = nil -- (2026-12-25: the seat it sat in, of a ground with several)
					local best = math.huge
					for _, c in WorldModels.camps(e.area.id) do
						local plaza = c.plazas[1]
						local d = (plaza[1] - data.position.x) ^ 2 + (plaza[2] - data.position.z) ^ 2
						if d < best then
							camp, best = c, d
						end
					end
					data.near = if camp then { camp.door[1], camp.door[2] } else { data.position.x, data.position.z }
				end
				data.post, data.partner, data.side, data.route, data.under = nil, nil, nil, nil, nil
				if data.role then
					data.role = "roam"
				end
				data.radius = 6
				copy.leader, copy.indexed, copy.walk, copy.pack = nil, nil, nil, nil
				-- a patrol's other half keeps to the homes
				local spec, homes = copy.patrol, copy.homes
				if spec and spec.route and homes and #homes > 0 then
					copy.patrol = { id = data.id, area = spec.area, home = homes[(#list % #homes) + 1], start = 1 }
				end
				-- its own point, the fallback of its places and what the server's budget sorts it by until it stands
				local rng = Rng.new(Rng.seedOf(data.id))
				local x, z = AreaSpawns.randomSpot(
					e.areas :: any,
					e.area,
					size,
					rng,
					taken,
					AreaSpawns.MIN_GROUP_DISTANCE * 0.75,
					60
				)
				if x and z then
					data.position = {
						x = math.floor(x + 0.5),
						y = math.floor((MapTerrain.height(e.mapId, x, z) or data.position.y) + 0.5),
						z = math.floor(z + 0.5),
					}
					copy.origin = add(e.offset, data.position)
					table.insert(taken, { x, z })
				end
			end
			copy.kinds = table.create(data.count, data.kind or data.monster)
			table.insert(list, copy)
		end
	end
	return list
end

-- What the group is to its neighbours (Logic/SpawnPlaces.apart), with the most members it can bring.
local function shapeOf(e: Entry): SpawnPlaces.Shape?
	local data = e.data
	local kinds = if data.kind
		then { data.kind }
		elseif data.herd then data.herd.kinds
		elseif e.area then e.area.kinds
		elseif data.members then data.members
		else { data.monster }
	return SpawnPlaces.shape(
		kinds,
		e.maxSize,
		if e.area then e.area.lv[2] else data.level.max,
		e.variant,
		e.leader,
		if data.partner then MeadowsGrounds.AMBUSH.aggro else nil
	)
end

local function packPoint(mapId: string, spec: AshenPatrol.Spec, fallbackY: number): Point
	local x, z
	if spec.route then
		local p = spec.route.points[spec.start] or spec.route.points[1]
		x, z = p[1], p[2]
	else
		local home = spec.home :: AshenPatrol.Home
		x, z = home.x, home.z
	end
	return { x = x, y = MapTerrain.height(mapId, x, z) or fallbackY, z = z }
end
SpawnerPlan.packPoint = packPoint

-- The groups of one map (`list` = its Data/Spawns spawners), in the order the server has always run them.
function SpawnerPlan.map(mapId: string, list: { Spawner }, warn: ((string) -> ())?): { Entry }
	local out: { Entry } = {}
	local map = Maps.get(mapId)
	if not map then
		if warn then
			warn(`spawns for unknown map {mapId}`)
		end
		return out
	end
	local areaDefs = Areas.byMap[mapId]
	local areaById: { [string]: any } = {}
	if areaDefs then
		for _, area in areaDefs.areas do
			areaById[area.id] = area
		end
	end
	local offset: Point = { x = map.offset.x, y = map.offset.y, z = map.offset.z }
	local led: { [string]: boolean } = {} -- P4: the areas whose pack leader group is chosen
	-- 2026-12-17 (PLAN §10-§11): an area with `packs` whose generator plans homes runs its packs (Logic/AshenPatrol) in
	-- place of its roaming groups (and of their extra copies)
	local packSpecs: { [string]: { AshenPatrol.Spec } } = {}
	local generator = WorldGen.get(mapId)
	if areaDefs and generator and generator.packPlan then
		local plan = generator.packPlan()
		for _, area in areaDefs.areas do
			local specs = AshenPatrol.specs(area, plan)
			if #specs > 0 then
				packSpecs[area.id] = specs
			end
		end
	end
	local packed: { [string]: boolean } = {}
	for _, data in list do
		if not Monsters.get(data.monster) then
			if warn then
				warn(`spawner {data.id} uses unknown monster {data.monster}`)
			end
			continue
		end
		-- open world: a herd (`herdRoute`) is no roaming area group (no fresh place, no copies, no leader)
		local area = if data.lair == nil
				and data.variant == "normal"
				and data.areaId
				and data.herdRoute == nil
			then areaById[data.areaId]
			else nil
		local specs = if area then packSpecs[area.id] else nil
		if area and specs then
			if not packed[area.id] then
				packed[area.id] = true
				local homes: { AshenPatrol.Home } = {}
				for _, spec in specs do
					if spec.home and not table.find(homes, spec.home) then
						table.insert(homes, spec.home)
					end
				end
				for i, spec in specs do
					-- the area's first generated group lends its record (area, levels, respawn) to every pack
					local copy = table.clone(data)
					local home = spec.home
					copy.id = spec.id
					copy.monster = if home and home.kind then home.kind else data.monster
					copy.members = nil
					copy.radius = AshenPatrol.PACK_RADIUS
					copy.count = math.floor((area.packs.size[1] + area.packs.size[2]) / 2 + 0.5)
					local leads = i == 1 and area.lv[1] >= Combat.packLeader.fromLevel
					local e: Entry = {
						leader = if leads then true else nil,
						offset = offset,
						kinds = { copy.monster },
						variant = "normal",
						area = area,
						areas = areaDefs,
						size = map.size,
						data = copy,
						mapId = mapId,
						origin = add(offset, packPoint(mapId, spec, data.position.y)),
						patrol = spec,
						homes = homes,
						maxSize = 0,
					}
					table.insert(out, e)
				end
			end
			continue
		end
		local cave = Areas.caves.byId[mapId]
		local roams = data.lair == nil
			and data.variant == "normal"
			and data.herdRoute == nil
			and (area ~= nil or cave ~= nil)
		-- P4: the first group of every hunting ground from Combat.packLeader.fromLevel on leads with an Elite
		local leads = area ~= nil and not led[area.id] and area.lv[1] >= Combat.packLeader.fromLevel
		if leads and area then
			led[area.id] = true
		end
		local e: Entry = {
			leader = if leads then true else nil,
			offset = offset,
			kinds = data.members or { data.monster },
			variant = data.variant :: any,
			area = area,
			areas = if area then areaDefs else nil,
			cave = if roams and area == nil and cave and #cave.normal > 0 then cave else nil,
			size = map.size,
			data = data,
			mapId = mapId,
			origin = add(offset, data.position),
			-- open world: a pack starts at the first waypoint of its loop
			walk = if data.route and #data.route >= 2 then GroundSpawns.startWalk(data.route) else nil,
			herdRoute = if data.herdRoute then FrostPacks.fromPoints(data.herdRoute) else nil,
			herdWalk = if data.herdRoute then { s = 0, wait = 0 } else nil,
			indexed = true,
			maxSize = 0,
		}
		table.insert(out, e)
	end
	-- 2026-12-09 (owner: too few monsters): extra groups per area / cave (AreaSpawns.extraGroups), copies of its
	-- generated groups; they roll their own place, size and members each spawn like every group there
	local byArea: { [string]: { Entry } } = {}
	local order: { string } = {}
	for i = #out, 1, -1 do
		local e = out[i]
		-- open world: a hunting ground with its own rules owns its count (data.role), no copies
		if (e.area or e.cave) and e.data.role == nil and not e.patrol then
			local key = e.data.areaId or mapId
			if not byArea[key] then
				byArea[key] = {}
				table.insert(order, key)
			end
			table.insert(byArea[key], 1, e)
		end
	end
	table.sort(order)
	for _, key in order do
		local group = byArea[key]
		for n = 1, AreaSpawns.extraGroups(#group) do
			local source = group[(n - 1) % #group + 1]
			local data = table.clone(source.data)
			data.id = `{source.data.id}_x{n}`
			local copy = table.clone(source)
			copy.data = data
			copy.leader = nil -- P4: one pack leader per area (the extra groups follow none)
			copy.kinds = data.members or { data.monster }
			copy.indexed = nil
			table.insert(out, copy)
		end
		-- exp-bor (2026-12-17, PLAN §10-§11): on a map of the open world every hunting ground with a pack
		-- (Data/HuntPacks) gets its moving packs, copies of its first group that roll their own size and loop
		local pack = HuntPacks.get(key)
		local source = group[1]
		if pack and source.area and WorldLayout.isOpen(mapId) then
			for n = 1, pack.packs do
				local data = table.clone(source.data)
				data.id = `{key}_pack{n}`
				data.count = pack.size.max
				local copy = table.clone(source)
				copy.data = data
				copy.leader = nil
				copy.pack = pack
				copy.kinds = data.members or { data.monster }
				copy.indexed = nil
				table.insert(out, copy)
			end
		end
	end
	-- R08 (PLAN §10-§11): the camp's group, the area's first own group (no copies follow it: they were taken above)
	-- 2026-12-23: and the area's second own group on the camp's upper floor, when it has one (camp.upper)
	if WorldLayout.isOpen(mapId) then
		local homed: { [string]: number } = {}
		for _, e in out do
			local area = e.area
			if not area or not e.indexed or e.patrol or e.data.role ~= nil or e.data.post then
				continue
			end
			-- 2026-12-25: a ground with more seats (Data/Areas/Absorbed) keeps one group more at home in each of them: the
			-- `at`th place of every camp's plaza and upper floor in turn
			local left = homed[area.id] or 0
			local camp: WorldModels.Camp? = nil
			local upper = nil
			for _, c in WorldModels.camps(area.id) do
				local places = if c.upper then 2 else 1
				if left < places then
					camp, upper = c, if left == 1 then c.upper else nil
					break
				end
				left -= places
			end
			if not camp then
				continue
			end
			homed[area.id] = (homed[area.id] or 0) + 1
			local plaza = if upper then { upper.x, upper.z, upper.r } else camp.plazas[1]
			local data = table.clone(e.data)
			data.post = true
			local kind = if upper then upper.kind else camp.kind
			data.kind = kind
			if upper then
				data.under = true -- off the map's height function: MonsterService stands them on the floor under the point
			end
			data.monster = kind
			data.members = nil
			data.radius = math.max(2, plaza[3] - 2)
			data.position = {
				x = plaza[1],
				y = if upper then upper.y else MapTerrain.height(mapId, plaza[1], plaza[2]) or data.position.y,
				z = plaza[2],
			}
			e.data = data
			e.kinds = { kind }
			e.origin = add(offset, data.position)
		end
	end
	if areaDefs then
		out = dividePacks(out, map.size)
	end
	for _, e in out do
		e.maxSize = maxSizeOf(e)
		e.shape = shapeOf(e)
	end
	return out
end

-- Every group of every map of `byMap` (Data/Spawns.byMap), map by map in its pairs order.
function SpawnerPlan.all(byMap: { [string]: { Spawner } }, warn: ((string) -> ())?): { Entry }
	local out: { Entry } = {}
	for mapId, list in byMap do
		for _, e in SpawnerPlan.map(mapId, list, warn) do
			table.insert(out, e)
		end
	end
	return out
end

return SpawnerPlan
