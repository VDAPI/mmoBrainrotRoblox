--!strict
-- 2026-12-15 pvp_pojedynek (audit pvp_strefy P4): the duel in place, pure. A challenge puts a ring on the ground where
-- the two players stand (Config.DuelRing): this module says whether the place is good, where the ring and its banner
-- go, who is in or out of it, who may challenge whom (the "Challenges" setting) and who hears the result.
-- DuelService (server) runs it; PartyController greys out "Challenge to a duel" by `placeReason` where it already
-- knows the answer (the city, a dungeon). All positions are flat world X / Z in studs.

local Config = require("../Config")
local WorldBoss = require("./WorldBoss")
local WorldBossData = require("../Data/WorldBoss")

local DuelSpot = {}

export type Circle = { x: number, z: number, r: number }

-- What the server knows about the place of a challenge.
export type Place = {
	sameMap: boolean, -- both fighters on the same map
	biome: string?, -- the map's biome ("city", "dungeon", ...)
	zones: { string }, -- the PvP zone each fighter stands in ("green" | "yellow" | "red")
	zoneNames: { string }?, -- the zone volume names (Ristalle's sand is "zone.arena")
	distance: number?, -- the flat distance between the two fighters (nil: not checked, the client)
}

-- The challenge setting (account.settings.duels).
DuelSpot.SETTINGS = { "all", "friends", "none" }

local function ring(): typeof(Config.DuelRing)
	return Config.DuelRing
end

local function flat(ax: number, az: number, bx: number, bz: number): number
	return math.sqrt((ax - bx) ^ 2 + (az - bz) ^ 2)
end

-- Why a duel cannot start here (a Locale key), nil when the place is good. Order: the map (city, green zone, the
-- arena sand), a dungeon, then the distance between the two.
function DuelSpot.placeReason(place: Place): string?
	if not place.sameMap then
		return "duel.error.far"
	end
	if place.biome == "dungeon" then
		return "duel.error.dungeon"
	end
	if place.biome == "city" then
		return "duel.error.green"
	end
	for _, zone in place.zones do
		if zone ~= "yellow" and zone ~= "red" then
			return "duel.error.green"
		end
	end
	for _, name in (place.zoneNames or {}) :: { string } do
		if name == "zone.arena" then
			return "duel.error.green"
		end
	end
	if place.distance ~= nil and place.distance > ring().range then
		return "duel.error.far"
	end
	return nil
end

-- The ring between two fighters: its centre is the middle point, its radius Config.DuelRing.radius. Fighters within
-- `range` of each other both stand inside it (range / 2 < radius).
function DuelSpot.circle(ax: number, az: number, bx: number, bz: number): Circle
	return { x = (ax + bx) / 2, z = (az + bz) / 2, r = ring().radius }
end

-- Whether two rings come closer than Config.DuelRing.gap (or overlap).
function DuelSpot.overlaps(a: Circle, b: Circle): boolean
	return flat(a.x, a.z, b.x, b.z) < a.r + b.r + ring().gap
end

-- Why the ring cannot stand here (a Locale key), nil when it can: no ring touches a running duel's ring, nor a
-- blocked circle (the world boss's circle and vestibule; they are no-PvP places).
function DuelSpot.ringReason(c: Circle, rings: { Circle }, blocked: { Circle }?): string?
	for _, other in (blocked or {}) :: { Circle } do
		if flat(c.x, c.z, other.x, other.z) < c.r + other.r then
			return "duel.error.boss"
		end
	end
	for _, other in rings do
		if DuelSpot.overlaps(c, other) then
			return "duel.error.ringNear"
		end
	end
	return nil
end

-- The no-PvP circles of the world boss on `mapId` (its circle with the fighters' reach and its vestibule, Logic/
-- WorldBoss.pvpSafe) in world X / Z, the map placed at (offsetX, offsetZ); none on any other map. A ring never touches
-- them, whether the boss is up or not.
function DuelSpot.worldBossCircles(mapId: string, offsetX: number, offsetZ: number): { Circle }
	if mapId ~= WorldBossData.map then
		return {}
	end
	local out: { Circle } = {}
	for _, spot in WorldBossData.spots do
		table.insert(out, { x = offsetX + spot.x, z = offsetZ + spot.z, r = spot.r + WorldBossData.fighterReach })
		local x, z = WorldBoss.antechamberAt(spot)
		table.insert(out, { x = offsetX + x, z = offsetZ + z, r = WorldBossData.antechamber.r })
	end
	return out
end

-- Whether a point is inside the ring, `slack` studs past its edge still counting as inside.
function DuelSpot.inside(c: Circle, x: number, z: number, slack: number?): boolean
	return flat(c.x, c.z, x, z) <= c.r + (slack or 0)
end

-- Whether a fighter left the ring: past its edge by more than Config.DuelRing.slack, or `rise` studs above or below
-- its ground (`dy`: the fighter's height over the ring's ground, nil = not known).
function DuelSpot.left(c: Circle, x: number, z: number, dy: number?): boolean
	if dy ~= nil and math.abs(dy) > ring().rise then
		return true
	end
	return not DuelSpot.inside(c, x, z, ring().slack)
end

-- Where a bystander standing in the ring is put: on the ray from the centre through them, Config.DuelRing.push
-- studs past the edge (from the very centre: towards +X).
function DuelSpot.pushOut(c: Circle, x: number, z: number): (number, number)
	local dx, dz = x - c.x, z - c.z
	local d = math.sqrt(dx * dx + dz * dz)
	if d < 1e-3 then
		dx, dz, d = 1, 0, 1
	end
	local to = c.r + ring().push
	return c.x + dx / d * to, c.z + dz / d * to
end

-- The banner's spot on the ring's edge: square to the line between the fighters, so it never stands between them
-- (two fighters on one spot: the +Z edge).
function DuelSpot.bannerSpot(c: Circle, ax: number, az: number, bx: number, bz: number): (number, number)
	local dx, dz = bx - ax, bz - az
	local d = math.sqrt(dx * dx + dz * dz)
	local px, pz = 0, 1
	if d > 1e-3 then
		px, pz = -dz / d, dx / d
	end
	return c.x + px * c.r, c.z + pz * c.r
end

-- Whether `setting` (account.settings.duels of the challenged player) lets this challenger in.
function DuelSpot.challengeAllowed(setting: string?, isFriend: boolean, sameGuild: boolean): boolean
	if setting == "none" then
		return false
	elseif setting == "friends" then
		return isFriend or sameGuild
	end
	return true
end

-- Why the challenged player's setting refuses (a Locale key), nil = allowed.
function DuelSpot.settingReason(setting: string?, isFriend: boolean, sameGuild: boolean): string?
	if DuelSpot.challengeAllowed(setting, isFriend, sameGuild) then
		return nil
	end
	return if setting == "none" then "duel.error.closed" else "duel.error.friendsOnly"
end

-- Whether a player hears a duel's result: within Config.DuelRing.hear studs of the ring (`distance` nil: another
-- map), or a friend or guild mate of either fighter.
function DuelSpot.hears(distance: number?, friendOfEither: boolean, guildOfEither: boolean): boolean
	if friendOfEither or guildOfEither then
		return true
	end
	return distance ~= nil and distance <= ring().hear
end

return DuelSpot
