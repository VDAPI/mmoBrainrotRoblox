--!strict
-- World events (S101, docs/DESIGN-15.md §4): pure rules WorldEventService runs. The event window (audit R01 P2: the
-- fixed starts are Logic/EventCalendar), the region (weighted by players), the hunting ground (median level of the players there), the
-- kind, the Elite II scale by players, the Invasion zone (S134d: spawn points, population, refill, phases), the champion's route, the contribution (damage, healing, shields,
-- intercepted damage), the reward threshold, the reward and the chest. The HUD reads `progressOf`.
-- Points are map-relative (like Data/Spawns); every random choice goes through the given Rng.

local Areas = require("../Data/Areas")
local Contribution = require("./Contribution")
local Data = require("../Data/WorldEvents")
local Exp = require("./Exp")
local ItemRoll = require("./ItemRoll")
local Loot = require("./Loot")
local LootTables = require("../Data/LootTables")
local MonsterAbilities = require("../Data/MonsterAbilities")
local Monsters = require("../Data/Monsters")
local MonsterStats = require("./MonsterStats")
local Rng = require("./Rng")
local Spawns = require("../Data/Spawns")
local AreaAdvice = require("./AreaAdvice")
local AreaSpawns = require("./AreaSpawns")

type Area = Areas.Area

export type KindId = Data.KindId
export type KindDef = Data.KindDef
export type Point = { x: number, z: number }
export type Contribution = Contribution.Contribution -- S149: the shared rule (Logic/Contribution)
export type Reward = { exp: number, gold: number, chest: boolean }

-- What every client sees (the state branch `worldEvent`, WorldEventService). Times are server times
-- (Workspace:GetServerTimeNow), x / z map-relative, `boss` the name key of the commander / champion, `hp` 0-1.
export type Public = {
	id: string,
	kind: KindId,
	phase: "warn" | "active",
	map: string,
	area: string,
	level: number,
	x: number,
	z: number,
	startsAt: number,
	endsAt: number,
	-- S134d: the Invasion zone (radius in studs, the map / minimap circle), the intensity phase (`stage`: `phase` is
	-- warn / active), when it began, the kills it needs to end early and the kills so far, the live monsters, the
	-- population target and all kills
	zone: number?,
	stage: number?,
	stages: number?,
	stageAt: number?,
	quota: number?,
	got: number?,
	alive: number?,
	size: number?,
	kills: number?,
	boss: string?,
	hp: number?,
}

local WorldEvents = {}

WorldEvents.Data = Data

-- The shared fields of a kind, or nil for an unknown id.
function WorldEvents.kindOf(kind: string): KindDef?
	local def = (Data.kinds :: any)[kind]
	return if def then def :: KindDef else nil
end

function WorldEvents.isRegion(mapId: string): boolean
	return table.find(Data.regions, mapId) ~= nil
end

-- Schedule (B1) ---------------------------------------------------------------------------------------------

-- S129: how long a world event starting now may last at most (the warning when announced, then the longest kind):
-- WorldEventService checks [now, now + window) against Logic/Schedule.blocking (the Blood Moon).
function WorldEvents.window(warn: boolean): number
	local longest = 0
	for _, id in Data.order do
		local def = WorldEvents.kindOf(id)
		if def then
			longest = math.max(longest, def.duration)
		end
	end
	return (if warn then Data.schedule.warn else 0) + longest
end

-- Region, hunting ground and kind (B2) ----------------------------------------------------------------------

-- An open region weighted by its players (`counts` map id -> players); nil when nobody is in one. Iterates the
-- regions in data order, so the same Rng gives the same region.
function WorldEvents.pickRegion(counts: { [string]: number }, rng: Rng.Rng): string?
	local total = 0
	for _, id in Data.regions do
		local n = counts[id] or 0
		if n > 0 then
			total += n
		end
	end
	if total <= 0 then
		return nil
	end
	local roll = rng:next() * total
	local last: string? = nil
	for _, id in Data.regions do
		local n = counts[id] or 0
		if n > 0 then
			last = id
			roll -= n
			if roll < 0 then
				return id
			end
		end
	end
	return last
end

-- Median of the levels (the lower middle one for an even count, never scaling up); 1 for none.
function WorldEvents.medianLevel(levels: { number }): number
	if #levels == 0 then
		return 1
	end
	local sorted = table.clone(levels)
	table.sort(sorted)
	return sorted[math.floor((#sorted + 1) / 2)]
end

-- Kinds of the ground that can lead an event as an Elite II: known, not passive, with elites and an ability.
function WorldEvents.hostKinds(area: Area): { string }
	local out = {}
	for _, id in area.kinds do
		local def = Monsters.get(id)
		if def and not def.passive and def.elites and def.ability ~= nil then
			table.insert(out, id)
		end
	end
	return out
end

-- Kinds that come in the waves (no passive ones: a rabbit does not invade).
function WorldEvents.waveKinds(area: Area): { string }
	local out = {}
	for _, id in area.kinds do
		local def = Monsters.get(id)
		if def and not def.passive then
			table.insert(out, id)
		end
	end
	return out
end

-- Kinds of the ground with an Elite variant (the Elites of the waves, WorldEvents.elitesOf).
function WorldEvents.eliteKinds(area: Area): { string }
	local out = {}
	for _, id in area.kinds do
		local def = Monsters.get(id)
		if def and not def.passive and def.elites then
			table.insert(out, id)
		end
	end
	return out
end

-- Spawner points of every hunting ground, sorted by spawner id (built once). 2026-12-23: none in the clearance of an
-- Elite II hideout: in a monster camp's model the camp's own group stands beside it, an event keeps away.
local pointsByArea: { [string]: { Point } }? = nil

local function nearHideout(circles: { { x: number, z: number, r: number } }, at: { x: number, z: number }): boolean
	for _, c in circles do
		if (at.x - c.x) ^ 2 + (at.z - c.z) ^ 2 < c.r * c.r then
			return true
		end
	end
	return false
end

local function areaPoints(areaId: string): { Point }
	if not pointsByArea then
		local byArea: { [string]: { { id: string, x: number, z: number } } } = {}
		for _, mapId in Data.regions do
			local spawners: { Spawns.Spawner } = Spawns.byMap[mapId] or {}
			local map = Areas.byMap[mapId]
			local hideouts = if map then AreaSpawns.lairCircles(map) else {}
			for _, spawner in spawners do
				local id = spawner.areaId
				if id and not nearHideout(hideouts, spawner.position) then
					local list = byArea[id] or {}
					byArea[id] = list
					table.insert(list, { id = spawner.id, x = spawner.position.x, z = spawner.position.z })
				end
			end
		end
		local built: { [string]: { Point } } = {}
		for id, list in byArea do
			table.sort(list, function(a, b): boolean
				return a.id < b.id
			end)
			local points: { Point } = {}
			for _, entry in list do
				table.insert(points, { x = entry.x, z = entry.z })
			end
			built[id] = points
		end
		pointsByArea = built
	end
	return (pointsByArea :: { [string]: { Point } })[areaId] or {}
end

-- Spawner points of a hunting ground on its map (map-relative), sorted by spawner id.
function WorldEvents.spawnPoints(mapId: string, areaId: string): { Point }
	local _, areaMap = Areas.areaById(areaId)
	if areaMap ~= mapId then
		return {}
	end
	local out = {}
	for _, p in areaPoints(areaId) do
		table.insert(out, { x = p.x, z = p.z })
	end
	return out
end

-- Whether a hunting ground can host an event: a commander / champion kind and at least 2 spawner points.
function WorldEvents.canHost(area: Area): boolean
	return #WorldEvents.hostKinds(area) > 0 and #areaPoints(area.id) >= 2
end

local function fits(area: Area, level: number): boolean
	local w = Data.levelWindow
	return area.lv[1] - w <= level and level <= area.lv[2] + w
end

local function areasOf(mapId: string): { Area }
	local data = Areas.byMap[mapId]
	return if data then data.areas else {}
end

-- The hunting ground of an event on `mapId` for `level`: one of the hosting grounds whose range (with the window)
-- holds the level, not `exclude` while another remains, equal chances; else the hosting ground whose range middle
-- is nearest (the first in data order on a tie); nil on a map without any.
function WorldEvents.pickArea(mapId: string, level: number, rng: Rng.Rng, exclude: string?): Area?
	local hosts: { Area } = {}
	for _, area in areasOf(mapId) do
		if WorldEvents.canHost(area) then
			table.insert(hosts, area)
		end
	end
	if #hosts == 0 then
		return nil
	end
	local candidates: { Area } = {}
	for _, area in hosts do
		if fits(area, level) then
			table.insert(candidates, area)
		end
	end
	if #candidates > 1 and exclude then
		local kept = {}
		for _, area in candidates do
			if area.id ~= exclude then
				table.insert(kept, area)
			end
		end
		candidates = kept
	end
	if #candidates > 0 then
		return rng:pick(candidates)
	end
	local best: Area? = nil
	local bestScore = math.huge
	for _, area in hosts do
		local score = math.abs((area.lv[1] + area.lv[2]) / 2 - level)
		if score < bestScore then
			best, bestScore = area, score
		end
	end
	return best
end

-- A kind by the weights, in `order`.
function WorldEvents.pickKind(rng: Rng.Rng): KindId
	local total = 0
	for _, id in Data.order do
		local def = WorldEvents.kindOf(id)
		total += if def then def.weight else 0
	end
	local roll = rng:next() * total
	for _, id in Data.order do
		local def = WorldEvents.kindOf(id)
		if def then
			roll -= def.weight
			if roll < 0 then
				return def.id
			end
		end
	end
	return (Data.order[#Data.order] :: any) :: KindId
end

-- Level of the event (reward, waves, commander before the Elite II levels): the players' level within the ground.
function WorldEvents.eventLevel(area: Area, level: number): number
	return math.clamp(math.floor(level), area.lv[1], area.lv[2])
end

-- Points and route (B3) -------------------------------------------------------------------------------------

local function dist2(a: Point, b: Point): number
	local dx, dz = a.x - b.x, a.z - b.z
	return dx * dx + dz * dz
end

-- Centre of an event: the spawner point nearest the middle of the ground's rectangle (always on good ground; the
-- middle itself may be a lake or a road).
function WorldEvents.centre(mapId: string, area: Area): Point
	local cx, cz = AreaAdvice.centre(area)
	local mid = { x = cx, z = cz }
	local best: Point? = nil
	local bestD = math.huge
	for _, p in WorldEvents.spawnPoints(mapId, area.id) do
		local d = dist2(p, mid)
		if d < bestD then
			best, bestD = p, d
		end
	end
	return best or mid
end

-- The champion's route (a loop): spawner points of the event ground and of up to `nearbyAreas - 1` other fitting
-- grounds of the map (nearest by their middle), `routePoints` of them spread evenly over those grounds (random
-- within a ground), ordered from the centre by nearest neighbour (the lower index on a tie).
function WorldEvents.route(mapId: string, area: Area, level: number, rng: Rng.Rng): { Point }
	local def = Data.kinds.champion
	local centre = WorldEvents.centre(mapId, area)
	local cx, cz = AreaAdvice.centre(area)
	local others: { { area: Area, d: number, index: number } } = {}
	for index, other in areasOf(mapId) do
		if other.id ~= area.id and WorldEvents.canHost(other) and fits(other, level) then
			local ox, oz = AreaAdvice.centre(other)
			table.insert(others, { area = other, d = (ox - cx) ^ 2 + (oz - cz) ^ 2, index = index })
		end
	end
	table.sort(others, function(a, b): boolean
		if a.d ~= b.d then
			return a.d < b.d
		end
		return a.index < b.index
	end)
	local grounds: { { Point } } = {}
	local own: { Point } = {}
	for _, p in WorldEvents.spawnPoints(mapId, area.id) do
		if not (p.x == centre.x and p.z == centre.z) then
			table.insert(own, p)
		end
	end
	table.insert(grounds, own)
	for i = 1, math.min(#others, def.nearbyAreas - 1) do
		table.insert(grounds, WorldEvents.spawnPoints(mapId, others[i].area.id))
	end
	-- Spread the picks over the grounds: round robin from the event ground, random within each ground.
	for _, list in grounds do
		rng:shuffle(list)
	end
	local picked: { Point } = {}
	local wanted = def.routePoints - 1
	local taken = table.create(#grounds, 0)
	local progress = true
	while #picked < wanted and progress do
		progress = false
		for g, list in grounds do
			if #picked >= wanted then
				break
			end
			if taken[g] < #list then
				taken[g] += 1
				progress = true
				-- (two groups of a ground may share a point: once on the route)
				local p, again = list[taken[g]], false
				for _, q in picked do
					again = again or dist2(p, q) == 0
				end
				if not again then
					table.insert(picked, p)
				end
			end
		end
	end
	-- Order: nearest neighbour from the centre.
	local route: { Point } = { centre }
	local remaining = picked
	local at = centre
	while #remaining > 0 do
		local bestI, bestD = 1, math.huge
		for i, p in remaining do
			local d = dist2(at, p)
			if d < bestD then
				bestI, bestD = i, d
			end
		end
		at = table.remove(remaining, bestI) :: Point
		table.insert(route, at)
	end
	return route
end

-- Invasion zone (S134d) ------------------------------------------------------------------------------------

-- The live population of the zone for `players` in its radius (at least one counted).
function WorldEvents.population(players: number): number
	local p = Data.kinds.invasion.population
	return math.min(p.max, p.base + p.perPlayer * math.max(1, math.floor(players)))
end

-- Live Elites of the population in phase `phase` (Data elitesPerPhase; none past the list).
function WorldEvents.elitesOf(phase: number): number
	return Data.kinds.invasion.elitesPerPhase[phase] or 0
end

-- Whether phase `phase` brings the Elite II of the ground (elite2Phase).
function WorldEvents.hasPhaseElite2(phase: number): boolean
	return phase == Data.kinds.invasion.elite2Phase
end

-- Kills a phase needs to end before phaseEvery (phaseKills x the population).
function WorldEvents.quota(players: number): number
	return math.ceil(Data.kinds.invasion.phaseKills * WorldEvents.population(players))
end

-- The commander's latest second (the last phase's start when every phase runs to phaseEvery).
function WorldEvents.commanderLatest(): number
	local def = Data.kinds.invasion
	return (def.phases - 1) * def.phaseEvery
end

-- Whether phase `phase` (begun `since` s ago, `kills` of `quota` killed in it) is over: never the last phase (the
-- commander's), always after phaseEvery, else after minPhase with the quota met and nothing `holding` it (the
-- phase's Elite II alive).
function WorldEvents.phaseDone(phase: number, since: number, kills: number, quota: number, holding: boolean): boolean
	local def = Data.kinds.invasion
	if phase >= def.phases then
		return false
	end
	if since >= def.phaseEvery then
		return true
	end
	return since >= def.minPhase and kills >= quota and not holding
end

export type Refill = { normals: number, elites: number }

-- What one refill tick spawns: up to the population of `players` (Elites first, up to the phase's live Elites),
-- at most refillBatch and at most `free` (the server's monster budget left; nil = no limit).
function WorldEvents.refill(alive: number, aliveElites: number, players: number, phase: number, free: number?): Refill
	local def = Data.kinds.invasion
	local target = WorldEvents.population(players)
	local room = math.max(0, math.min(target - alive, def.refillBatch, if free then math.max(0, free) else math.huge))
	local elites = math.clamp(math.min(WorldEvents.elitesOf(phase), target) - aliveElites, 0, room)
	return { normals = room - elites, elites = elites }
end

-- Spawn points of the zone as offsets from its centre: `points` spread evenly over the ring from `core` to
-- radius - edge (a sunflower spiral turned at random, each point jittered a little); the server drops the ones on
-- bad ground.
function WorldEvents.zonePoints(rng: Rng.Rng): { Point }
	local z = Data.kinds.invasion.zone
	local inner, outer = z.core, z.radius - z.edge
	local turn = rng:float(0, math.pi * 2)
	local golden = math.pi * (3 - math.sqrt(5))
	local out: { Point } = {}
	for i = 1, z.points do
		-- equal areas: r^2 evenly between inner^2 and outer^2
		local u = (i - 0.5) / z.points
		local r = math.sqrt(inner * inner + u * (outer * outer - inner * inner))
		local a = turn + i * golden + rng:float(-0.15, 0.15)
		r = math.clamp(r + rng:float(-2, 2), inner, outer)
		table.insert(out, { x = math.cos(a) * r, z = math.sin(a) * r })
	end
	return out
end

-- A spawn point (index into `points`) at least `clear` from every player (`players` positions, the same frame),
-- at random among those; none clear = the one farthest from the nearest player. nil for no points.
function WorldEvents.pickSpawn(points: { Point }, players: { Point }, rng: Rng.Rng): number?
	if #points == 0 then
		return nil
	end
	local clear2 = Data.kinds.invasion.zone.clear ^ 2
	local free: { number } = {}
	local best, bestD = 1, -1
	for i, p in points do
		local nearest = math.huge
		for _, q in players do
			nearest = math.min(nearest, dist2(p, q))
		end
		if nearest >= clear2 then
			table.insert(free, i)
		end
		if nearest > bestD then
			best, bestD = i, nearest
		end
	end
	if #free > 0 then
		return free[rng:int(1, #free)]
	end
	return best
end

-- S160: what a zone monster knows about one player when it looks for a target.
export type ZoneCandidate = {
	dist: number, -- flat studs from the monster
	fromHome: number, -- flat studs from the monster's own spot (its hard leash)
	fromCentre: number, -- flat studs from the zone's centre
	attackers: number, -- zone monsters already fighting this player
}

-- S160 (owner 2026-10-21: everyone inside the Invasion zone gets attacked): the candidate a zone monster goes for, or
-- nil. Only players inside the circle (radius), within `aggro` of the monster and within its hard leash `leash` of its
-- spot (no chase it would give up at once); the lowest dist + spread x attackers wins (ties: the first), so the zone's
-- monsters share out the players instead of all piling on the nearest one.
function WorldEvents.zoneTarget(candidates: { ZoneCandidate }, leash: number): number?
	local z = Data.kinds.invasion.zone
	local best: number? = nil
	local bestScore = math.huge
	for i, c in candidates do
		if c.fromCentre <= z.radius and c.dist <= z.aggro and c.fromHome <= leash then
			local score = c.dist + z.spread * math.max(0, c.attackers)
			if score < bestScore then
				best, bestScore = i, score
			end
		end
	end
	return best
end

-- Hard leash of a zone monster from its own spot `fromCentre` studs off the centre: it never chases past
-- radius + margin from the centre (and never less than the soft leash).
function WorldEvents.hardLeash(fromCentre: number): number
	local z = Data.kinds.invasion.zone
	return math.max(z.leash, z.radius + z.margin - fromCentre)
end

-- S134c: the kinds the Elite II of elite2Phase may be: the ground's host kinds other than the commander's, or all of
-- them when the ground has only the commander's.
function WorldEvents.phaseElite2Kinds(area: Area, commanderKind: string?): { string }
	local hosts = WorldEvents.hostKinds(area)
	local others = {}
	for _, id in hosts do
		if id ~= commanderKind then
			table.insert(others, id)
		end
	end
	return if #others > 0 then others else hosts
end

-- S134c: the commander's blows on top of its own ability, in priority order (Data commanderAbilities).
function WorldEvents.commanderAbilities(): { MonsterAbilities.Ability }
	local out = {}
	for _, id in Data.kinds.invasion.commanderAbilities do
		local ability = MonsterAbilities.get(id)
		assert(ability, `WorldEvents: unknown commander ability {id}`)
		table.insert(out, ability)
	end
	return out
end

-- Stat multipliers of the commander / champion by the players near it when it spawns.
function WorldEvents.scaleOf(which: "commander" | "champion", players: number): MonsterStats.Mods
	local t = Data.scale[which]
	local hpIndex = math.clamp(math.floor(players), 1, #t.hp)
	local atkIndex = math.clamp(math.floor(players), 1, #t.atk)
	return { hpMul = t.hp[hpIndex], atkMul = t.atk[atkIndex] }
end

-- Contribution and reward (B4) ------------------------------------------------------------------------------

-- S149: the contribution rule lives in Logic/Contribution (shared with the world boss); these keep their S101 results.
function WorldEvents.emptyContribution(): Contribution
	return Contribution.empty()
end

-- Points of a contribution: damage, healing, shields and intercepted damage count alike (DESIGN-15 §4).
function WorldEvents.points(c: Contribution): number
	return Contribution.points(c, Data.share)
end

-- Points needed for the reward: share.min of all points, or hpEquivalent normal monsters of the event level,
-- whichever is lower; nobody fought (total 0) = never.
function WorldEvents.threshold(total: number, level: number): number
	return Contribution.threshold(total, Data.share.hpEquivalent * MonsterStats.baseHp(level), Data.share)
end

-- Whether a participant gets the event reward: enough points and not more than maxLevelAbove over the event.
function WorldEvents.eligible(points: number, total: number, eventLevel: number, charLevel: number): boolean
	return Contribution.eligible(points, total, Data.share.hpEquivalent * MonsterStats.baseHp(eventLevel), Data.share)
		and charLevel <= eventLevel + Data.share.maxLevelAbove
end

-- Audit R01 P4: whether the event's warning and start concern a character (its banners and the panel off the event's
-- map): from notice.below levels under the event up to maxLevelAbove over it, where the reward still comes.
function WorldEvents.concerns(eventLevel: number, charLevel: number): boolean
	return charLevel >= eventLevel - Data.notice.below and charLevel <= eventLevel + Data.share.maxLevelAbove
end

-- The event reward of a character: EXP (no quest budget multiplier: events stand outside it, DESIGN-15 §4) with
-- the level difference rule, gold, and the chest on a victory. On a defeat failMul of both and no chest.
function WorldEvents.reward(eventLevel: number, charLevel: number, success: boolean): Reward
	local r = Data.reward
	local mul = if success then 1 else r.failMul
	local exp = r.expKills * Exp.monsterExp(eventLevel, "normal") * Exp.levelDiffMultiplier(charLevel, eventLevel) * mul
	local gold = r.goldKills * MonsterStats.gold(eventLevel, "normal", 0.5) * mul
	return { exp = math.floor(exp + 0.5), gold = math.floor(gold + 0.5), chest = success }
end

-- The chest item: drop level from the lower of the two levels, a boss-slot item (classBias for the class), then
-- the rarity (the S100 order: dropLevel -> pickItem -> weighted). nil when no item exists for the level.
function WorldEvents.rollChest(eventLevel: number, charLevel: number, classId: string?, rng: Rng.Rng): Loot.ItemDrop?
	local chest = Data.reward.chest
	local ilvl = ItemRoll.dropLevel(math.max(1, math.min(charLevel, eventLevel)), rng)
	local defId = Loot.pickItem(LootTables.bossSlots, ilvl, chest.classBias, classId, rng)
	if not defId then
		return nil
	end
	local rarity = rng:weighted(chest.rarity :: { [number]: number })
	-- owner 2026-12-11: no Legendary chest armour from a chest (craft only)
	return Loot.keepDroppable(
		{ defId = defId, ilvl = ilvl, rarity = rarity, forClass = classId },
		LootTables.bossSlots,
		classId,
		rng
	)
end

-- Client state (B5) -----------------------------------------------------------------------------------------

-- Progress 0-1 for the HUD bar: an Invasion by its phases (each by its kills or its time, whichever is further;
-- `now` = server time, nil = kills only) until the commander comes, then the commander's HP; the champion by its HP.
function WorldEvents.progressOf(p: Public, now: number?): number
	if p.boss ~= nil then
		return math.clamp(1 - (p.hp or 1), 0, 1)
	end
	if p.kind ~= "invasion" then
		return 0
	end
	local stages = p.stages or 0
	local stage = p.stage or 0
	if stages <= 0 or stage <= 0 then
		return 0
	end
	local quota = p.quota or 0
	local done = if quota > 0 then math.clamp((p.got or 0) / quota, 0, 1) else 0
	if now and p.stageAt then
		done = math.max(done, math.clamp((now - p.stageAt) / Data.kinds.invasion.phaseEvery, 0, 1))
	end
	return math.clamp((stage - 1 + done) / stages, 0, 1)
end

return WorldEvents
