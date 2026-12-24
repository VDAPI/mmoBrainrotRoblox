--!strict
-- Where a group of a hunting ground comes back (owner 2026-12-23: a group must not always return to the same place,
-- and a ground has places where clearly more monsters stand). Pure (Lune): MonsterService checks the ground and the
-- players' view, randomness only through Logic/Rng.
--
--   * crowd: every hunting ground has one crowd at a time: a circle where up to `CROWD.groups` groups gather closer
--     together, the rest of the ground stands looser. Its middle is mostly the way in of the ground's monster camp
--     (the seat of its monsters), else anywhere in the area, and moves every CROWD.seconds. The groups in it still
--     stand CROWD.gap apart (more than a shout for help carries, Data/Temperaments), so a fight pulls one of them,
--   * `spot`: the place of a roaming group: in the crowd or loose, off the living groups, off the area's arrival
--     point and away from where the group stood last; the rules loosen step by step before a caller has to fall back
--     to the generated point,
--   * `seat`: whether a camp's own group takes its seat this time or walks out into the ground.

local AreaArrival = require("./AreaArrival")
local AreaSpawns = require("./AreaSpawns")
local AreaTypes = require("../Data/Areas/Types")
local Rng = require("./Rng")
local WorldModels = require("./WorldModels")

local SpawnPlaces = {}

SpawnPlaces.CROWD = table.freeze({
	radius = 58, -- studs of the circle
	gap = 24, -- least distance between two groups in it
	groups = 5, -- most groups in it
	share = 0.8, -- chance that a group goes there while it has room
	atCamp = 0.6, -- chance that a new crowd gathers at the monster camp
	seconds = table.freeze({ min = 240, max = 420 }), -- how long it stays in one place
})
SpawnPlaces.LOOSE_GAP = AreaSpawns.MIN_GROUP_DISTANCE * 0.75
SpawnPlaces.MOVE = 45 -- a group comes back at least this far from its last place
SpawnPlaces.SEAT = 0.75 -- chance that a camp's group (a pack at its home) takes its seat

export type Crowd = { x: number, z: number, untilAt: number, camp: boolean }
type Size = { x: number, z: number }

local function near(x: number, z: number, px: number, pz: number, r: number): boolean
	return (x - px) ^ 2 + (z - pz) ^ 2 < r * r
end

local function arrivalClear(area: AreaTypes.Area, x: number, z: number): boolean
	local a = area.arrive
	return a == nil or not near(x, z, a.x, a.z, AreaArrival.GROUP_CLEARANCE)
end

-- The crowd of an area at time `now`: `old` while it lasts, else a fresh one (nil when no ground was found).
function SpawnPlaces.crowd(
	def: AreaTypes.MapAreas,
	area: AreaTypes.Area,
	size: Size,
	rng: Rng.Rng,
	now: number,
	old: Crowd?
): Crowd?
	if old and now < old.untilAt then
		return old
	end
	local rules = SpawnPlaces.CROWD
	local untilAt = now + rng:float(rules.seconds.min, rules.seconds.max)
	local camp = WorldModels.camp(area.id)
	if camp and rng:chance(rules.atCamp) then
		return { x = camp.door[1], z = camp.door[2], untilAt = untilAt, camp = true }
	end
	local x, z = AreaSpawns.randomSpot(def, area, size, rng, {}, 0, 40)
	if not x or not z then
		return nil
	end
	return { x = x, z = z, untilAt = untilAt, camp = false }
end

-- How many of the points stand in the crowd.
function SpawnPlaces.inCrowd(crowd: Crowd, taken: { { number } }): number
	local n = 0
	for _, p in taken do
		if near(p[1], p[2], crowd.x, crowd.z, SpawnPlaces.CROWD.radius) then
			n += 1
		end
	end
	return n
end

-- A place for a roaming group (map-relative x, z), nil when the ground has no room: `taken` = the living groups' places,
-- `last` = where the group stood before.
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
	if crowd and SpawnPlaces.inCrowd(crowd, taken) < rules.groups and rng:chance(rules.share) then
		local r = rules.radius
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
				and (step[1] == rules.gap or not crowd or not near(x, z, crowd.x, crowd.z, rules.radius))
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
