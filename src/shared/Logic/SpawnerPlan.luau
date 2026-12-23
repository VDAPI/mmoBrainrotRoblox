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
local Maps = require("../Data/Maps")
local Monsters = require("../Data/Monsters")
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
		elseif e.patrol and e.area and e.area.packs then
			n = e.area.packs.size[2]
		elseif e.pack then
			n = e.pack.size.max
		elseif e.area then
			local profile = AreaProfiles.get(e.area.profile)
			n = topKey(data.sizes or if profile then profile.sizeWeights else AreaSpawns.GROUP_SIZE_WEIGHTS)
		elseif e.cave then
			n = topKey(AreaSpawns.GROUP_SIZE_WEIGHTS)
		end
	end
	if e.leader then
		n = math.max(n, Combat.packLeader.followers) + 1
	end
	return math.max(n, data.count, 1)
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

local function add(a: Point, b: Point): Point
	return { x = a.x + b.x, y = a.y + b.y, z = a.z + b.z }
end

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
			local at = if area then homed[area.id] or 0 else 0
			if not area or at >= 2 or not e.indexed or e.patrol or e.data.role ~= nil or e.data.post then
				continue
			end
			homed[area.id] = at + 1
			local camp = WorldModels.camp(area.id)
			local upper = camp and camp.upper
			if not camp or (at == 1 and not upper) then
				continue
			end
			local plaza = if at == 1 and upper then { upper.x, upper.z, upper.r } else camp.plazas[1]
			local data = table.clone(e.data)
			data.post = true
			data.kind = camp.kind
			if at == 1 then
				data.under = true -- off the map's height function: MonsterService stands them on the floor under the point
			end
			data.monster = camp.kind
			data.members = nil
			data.radius = math.max(2, plaza[3] - 2)
			data.position = {
				x = plaza[1],
				y = if at == 1 and upper
					then upper.y
					else MapTerrain.height(mapId, plaza[1], plaza[2]) or data.position.y,
				z = plaza[2],
			}
			e.data = data
			e.kinds = { camp.kind }
			e.origin = add(offset, data.position)
		end
	end
	for _, e in out do
		e.maxSize = maxSizeOf(e)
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
