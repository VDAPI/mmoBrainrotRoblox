--!strict
-- Where a group of a hunting ground comes back (owner 2026-12-23: a group must not always return to the same place,
-- and a ground has places where clearly more monsters stand). Pure (Lune): MonsterService checks the ground and the
-- players' view, randomness only through Logic/Rng.
--
--   * crowd: every hunting ground has one crowd at a time: a circle where up to `CROWD.groups` groups gather closer
--     together, the rest of the ground stands looser. Its middle is mostly the way in of the ground's monster camp
--     (the seat of its monsters), else anywhere in the area, and moves every CROWD.seconds. The groups in it still
--     stand CROWD.gap apart (more than a shout for help carries, Data/Temperaments), so a fight pulls one of them,
--   * `apart` (2026-12-24, owner: hitting one wolf brought its whole camp): how far two groups have to stand so that a
--     fight on the ground of one leaves the other alone, from what they are (`Shape`: the ring its members stand on,
--     Logic/GroupSpots, the studs they rush a player from and the studs a shout for help carries); a caller puts it
--     beside each taken place, and it holds in the crowd, outside it and at every step of the loosening. `pull` = the
--     groups one fight brings, for the tests and tools/pull_size,
--   * `spot`: the place of a roaming group: in the crowd or loose, off the living groups, off the area's arrival
--     point and away from where the group stood last; the rules loosen step by step before a caller has to fall back
--     to the generated point,
--   * `seat`: whether a camp's own group takes its seat this time or walks out into the ground.

local AreaArrival = require("./AreaArrival")
local AreaSpawns = require("./AreaSpawns")
local AreaTypes = require("../Data/Areas/Types")
local Combat = require("../Data/Combat")
local GroupSpots = require("./GroupSpots")
local MonsterMind = require("./MonsterMind")
local Monsters = require("../Data/Monsters")
local Rng = require("./Rng")
local Temperaments = require("../Data/Temperaments")
local WorldModels = require("./WorldModels")

local SpawnPlaces = {}

SpawnPlaces.CROWD = table.freeze({
	radius = 58, -- studs of the circle, at least
	spread = 2.2, -- the circle is this many times the distance its groups keep, when that is more (large bodies)
	gap = 24, -- least distance between two groups in it
	-- most groups in it. 2026-12-24: 5 -> 7, with the groups divided into packs of 3-4 (Combat.pullLimit): as many
	-- monsters as before, not more (the frame rate at the wolves' camp)
	groups = 7,
	share = 0.8, -- chance that a group goes there while it has room
	atCamp = 0.6, -- chance that a new crowd gathers at the monster camp
	seconds = table.freeze({ min = 240, max = 420 }), -- how long it stays in one place
})
SpawnPlaces.LOOSE_GAP = AreaSpawns.MIN_GROUP_DISTANCE * 0.75
SpawnPlaces.MOVE = 45 -- a group comes back at least this far from its last place
SpawnPlaces.SEAT = 0.75 -- chance that a camp's group (a pack at its home) takes its seat

-- `r` = its circle (nil: CROWD.radius); `always` = every group asking goes there while it has room (a camp's own packs)
export type Crowd = { x: number, z: number, untilAt: number, camp: boolean, r: number?, always: boolean? }
-- What a group is to its neighbours: studs from its middle to its farthest member's place (`reach`: with that member's
-- stroll), studs a member rushes at a player from, studs its shout for help carries (0: it calls nobody).
export type Shape = { radius: number, reach: number, aggro: number, help: number }
type Size = { x: number, z: number }

local function near(x: number, z: number, px: number, pz: number, r: number): boolean
	return (x - px) ^ 2 + (z - pz) ^ 2 < r * r
end

local function arrivalClear(area: AreaTypes.Area, x: number, z: number): boolean
	local a = area.arrive
	return a == nil or not near(x, z, a.x, a.z, AreaArrival.GROUP_CLEARANCE)
end

-- The shape of a group of up to `n` members of `kinds` at level `level` at most (`variant` of every member; `leader`: an
-- Elite of any of the kinds leads it; `aggro`: a wider watch, an ambush's).
function SpawnPlaces.shape(
	kinds: { string },
	n: number,
	level: number,
	variant: string?,
	leader: boolean?,
	aggro: number?
): Shape
	local v = variant or "normal"
	local largest, rush, help = 0, aggro or 0, 0
	for _, kind in kinds do
		local def = Monsters.get(kind)
		if not def then
			continue
		end
		largest = math.max(largest, GroupSpots.body(kind, v), if leader then GroupSpots.body(kind, "elite") else 0)
		for _, w in { v, if leader then "elite" else v } do
			local base = (Combat.variants :: any)[w].aggroRange
			rush = math.max(rush, MonsterMind.aggroRange(kind, def.family, level, w, base))
		end
		help = math.max(help, Temperaments.of(kind, def.family).help or 0)
	end
	local radius = GroupSpots.radius(n, GroupSpots.spacing(largest))
	return { radius = radius, reach = radius + GroupSpots.WANDER, aggro = rush, help = help }
end

-- Whether a fight with `a`, the player standing on its ground, brings `b` whose middle is `d` studs from its middle.
local function chains(a: Shape, b: Shape, d: number): boolean
	return d < a.radius + b.aggro + b.reach or (a.help > 0 and d < a.help + a.reach)
end

-- Least studs between the middles of two groups so that a fight with either leaves the other alone.
function SpawnPlaces.apart(a: Shape, b: Shape): number
	local function one(p: Shape, q: Shape): number
		return math.max(p.radius + q.aggro + q.reach, if p.help > 0 then p.help + p.reach else 0)
	end
	return math.max(one(a, b), one(b, a), SpawnPlaces.CROWD.gap)
end

export type Standing = { x: number, z: number, shape: Shape, partner: number? }

-- The indexes of the groups a fight with group `i` brings (itself first): its partner across the road, the ones near
-- enough to see the player on its ground, the nearest one its shout reaches.
function SpawnPlaces.pull(groups: { Standing }, i: number): { number }
	local a = groups[i]
	local out = { i }
	if a.partner then
		table.insert(out, a.partner)
	end
	for k, b in groups do
		if not table.find(out, k) and chains(a.shape, b.shape, math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2)) then
			table.insert(out, k)
		end
	end
	return out
end

-- The crowd of an area at time `now`: `old` while it lasts, else a fresh one (nil when no ground was found).
function SpawnPlaces.crowd(
	def: AreaTypes.MapAreas,
	area: AreaTypes.Area,
	size: Size,
	rng: Rng.Rng,
	now: number,
	old: Crowd?,
	gap: number? -- the distance its groups keep (`apart`); the circle grows with it
): Crowd?
	if old and now < old.untilAt then
		return old
	end
	local rules = SpawnPlaces.CROWD
	local untilAt = now + rng:float(rules.seconds.min, rules.seconds.max)
	local r = math.max(rules.radius, (gap or 0) * rules.spread)
	local camps = WorldModels.camps(area.id)
	local camp = camps[1]
	if camp and rng:chance(rules.atCamp) then
		if #camps > 1 then
			camp = rng:pick(camps) -- 2026-12-25: a ground with several seats (Data/Areas/Absorbed)
		end
		return { x = camp.door[1], z = camp.door[2], untilAt = untilAt, camp = true, r = r }
	end
	local x, z = AreaSpawns.randomSpot(def, area, size, rng, {}, 0, 40)
	if not x or not z then
		return nil
	end
	return { x = x, z = z, untilAt = untilAt, camp = false, r = r }
end

-- How many of the points stand in the crowd.
function SpawnPlaces.inCrowd(crowd: Crowd, taken: { { number } }): number
	local n = 0
	for _, p in taken do
		if near(p[1], p[2], crowd.x, crowd.z, crowd.r or SpawnPlaces.CROWD.radius) then
			n += 1
		end
	end
	return n
end

-- A place for a roaming group (map-relative x, z), nil when the ground has no room: `taken` = the living groups' places
-- (each with the distance to keep from it, `apart`), `last` = where the group stood before.
function SpawnPlaces.spot(
	def: AreaTypes.MapAreas,
	area: AreaTypes.Area,
	size: Size,
	rng: Rng.Rng,
	taken: { { number } },
	crowd: Crowd?,
	last: { number }?
): (number?, number?)
	local rules = SpawnPlaces.CROWD
	local function moved(x: number, z: number): boolean
		return last == nil or not near(x, z, last[1], last[2], SpawnPlaces.MOVE)
	end
	local r = if crowd then crowd.r or rules.radius else rules.radius
	if
		crowd
		and SpawnPlaces.inCrowd(crowd, taken) < rules.groups
		and rng:chance(if crowd.always then 1 else rules.share)
	then
		local rect = area.rect
		local box = {
			math.max(rect[1], crowd.x - r),
			math.max(rect[2], crowd.z - r),
			math.min(rect[3], crowd.x + r),
			math.min(rect[4], crowd.z + r),
		}
		for _ = 1, 24 do
			local x, z = AreaSpawns.randomSpot(def, area, size, rng, taken, rules.gap, 1, box)
			if x and z and near(x, z, crowd.x, crowd.z, r) and moved(x, z) and arrivalClear(area, x, z) then
				return x, z
			end
		end
	end
	-- loose: first outside the crowd and well apart, then anywhere as close as in a crowd, last even near its old place
	for _, step in { { SpawnPlaces.LOOSE_GAP, 1, 24 }, { rules.gap, 1, 24 }, { rules.gap, 0, 24 } } do
		for _ = 1, step[3] do
			local x, z = AreaSpawns.randomSpot(def, area, size, rng, taken, step[1], 1)
			if
				x
				and z
				and arrivalClear(area, x, z)
				and (step[2] == 0 or moved(x, z))
				and (step[1] == rules.gap or not crowd or not near(x, z, crowd.x, crowd.z, r))
			then
				return x, z
			end
		end
	end
	return nil, nil
end

-- 2027-01-02: a place for a roaming group within `r` studs of (px, pz), the player whose nearness woke it, by the loose
-- rules of `spot`. Rolled over the whole ground, most groups a player woke came back out of his reach, fell asleep and
-- were woken again, and the field round him stayed empty.
function SpawnPlaces.nearby(
	def: AreaTypes.MapAreas,
	area: AreaTypes.Area,
	size: Size,
	rng: Rng.Rng,
	taken: { { number } },
	last: { number }?,
	px: number,
	pz: number,
	r: number
): (number?, number?)
	local box = { px - r, pz - r, px + r, pz + r }
	for _, gap in { SpawnPlaces.LOOSE_GAP, SpawnPlaces.CROWD.gap } do
		for _ = 1, 24 do
			local x, z = AreaSpawns.randomSpot(def, area, size, rng, taken, gap, 1, box)
			if
				x
				and z
				and near(x, z, px, pz, r)
				and arrivalClear(area, x, z)
				and (last == nil or not near(x, z, last[1], last[2], SpawnPlaces.MOVE))
			then
				return x, z
			end
		end
	end
	return nil, nil
end

-- Whether a camp's group takes its seat this time.
function SpawnPlaces.seat(rng: Rng.Rng): boolean
	return rng:chance(SpawnPlaces.SEAT)
end

return SpawnPlaces
