--!strict
-- Where a dead character comes back (S22, DESIGN §3.4). Pure: DeathService measures the death spot (inside the
-- map? under it? in water or a wall? a free spot nearby?) and this decides.
--   "city"       : the capital's spawn (chosen, or no choice in time),
--   "entrance"   : in front of the boss dungeon entrance (death in a dungeon),
--   "spawnPoint" : the nearest spawn point of the map (under or off the map, or blocked with no free spot),
--   "here"       : where the character fell (or the free spot nearby when that place is water or a wall).

local Config = require("../Config")

local Respawn = {}

-- FIX 2026-10-15: gold price of "respawn here" for a character of `level` (0 in a dungeon: that choice is the
-- entrance). DeathService charges it only when the character really comes back at the death spot.
function Respawn.hereCost(level: number, biome: string?): number
	if biome == "dungeon" then
		return 0
	end
	return math.max(Config.RespawnHereGoldMin, math.floor(math.max(1, level) * Config.RespawnHereGoldPerLevel + 0.5))
end

export type Choice = "city" | "here"
export type Place = "city" | "entrance" | "spawnPoint" | "here"

export type Spot = {
	inside: boolean, -- inside the map's footprint
	belowFloor: boolean, -- fell under the ground (void, under the terrain)
	blocked: boolean, -- the death spot itself is water or inside geometry
	freeNearby: boolean, -- a free spot exists within the search radius
}

function Respawn.place(biome: string, choice: Choice, spot: Spot): Place
	if choice == "city" then
		return "city"
	end
	if biome == "dungeon" then
		return "entrance"
	end
	if not spot.inside or spot.belowFloor then
		return "spawnPoint"
	end
	if spot.blocked and not spot.freeNearby then
		return "spawnPoint"
	end
	return "here"
end

-- Candidate offsets (studs) around a blocked death spot, nearest first, up to `radius`.
function Respawn.searchOffsets(radius: number): { { number } }
	local out = {}
	local step = 5
	local r = step
	while r <= radius do
		local count = math.max(8, math.floor(2 * math.pi * r / step))
		for i = 0, count - 1 do
			local a = i / count * math.pi * 2
			table.insert(out, { math.cos(a) * r, math.sin(a) * r })
		end
		r += step
	end
	return out
end

-- HUD R02 (hud.smierc P1, owner 2026-12-15): the place can be picked while the countdown runs; when it ends the
-- character rises at the pick (default the city), unless the choice stays open and the player has not picked yet: a
-- cleric of the group can resurrect it, or (boss test 2026-12-24) the party has comebacks left in the boss fight it fell
-- in. Then the city comes after Config.DeathChoiceTimeout.
export type CountdownEnd = "rise" | "wait"

function Respawn.staysOpen(reviverNear: boolean, returnsLeft: number?): boolean
	return reviverNear or (returnsLeft or 0) > 0
end

function Respawn.atCountdownEnd(picked: boolean, staysOpen: boolean): CountdownEnd
	if picked or not staysOpen then
		return "rise"
	end
	return "wait"
end

-- HUD R02 (hud.smierc P2): the Locale key of a death with no attacker to name (damage over time, a fall into the
-- void, an admin kill; a bleed reads "wounds", no blood on screen): "death.cause.<cause>"; any other source reads "unknown".
local CAUSES: { [string]: string } = {
	world = "fall",
	poison = "poison",
	burn = "burn",
	bleed = "wounds",
	admin = "admin",
}

function Respawn.causeKey(source: string?): string
	return `death.cause.{CAUSES[source or ""] or "unknown"}`
end

-- HUD R02: whether `source` names a death that never has an attacker (a fall into the void, an admin kill), so the
-- last monster or player who hit the character is not shown as its killer.
function Respawn.causeOnly(source: string?): boolean
	return source == "world" or source == "admin"
end

return Respawn
