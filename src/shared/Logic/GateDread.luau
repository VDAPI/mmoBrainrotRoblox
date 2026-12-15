--!strict
-- The numbers behind the boss gates' show (Data/BossGates): how much dread a player feels at a distance from the door
-- (0 far away .. 1 at the door, smooth both ends), mixing a value between its far and near ends, when the boss's roar
-- comes next, and the arrival flight's camera at a moment (height, distance and turn round the arena's centre, eased).
-- Pure (Controllers/BossGateController, Controllers/BossIntroController). Since lochy R01 also the gate's mood from
-- today's attempts and the plate over the door.

local GateDread = {}

local function smooth(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * (3 - 2 * u)
end
GateDread.smooth = smooth

-- Ease in and out, softer than smooth at the ends (a camera that starts and lands gently).
function GateDread.ease(u: number): number
	u = math.clamp(u, 0, 1)
	return u * u * u * (u * (u * 6 - 15) + 10)
end

-- The dread at `distance` studs from the door: 0 at `far` and beyond, 1 at `near` and closer.
function GateDread.level(distance: number, near: number, far: number): number
	if far <= near then
		return if distance <= near then 1 else 0
	end
	return smooth((far - distance) / (far - near))
end

-- `far` at dread 0, `near` at dread 1.
function GateDread.mix(far: number, near: number, dread: number): number
	return far + (near - far) * math.clamp(dread, 0, 1)
end

-- A slow breathing (0..1) at time `t` with a period of `seconds`, sharper as the dread grows (a heartbeat close by).
function GateDread.pulse(t: number, seconds: number, dread: number): number
	local s = (math.sin(t * 2 * math.pi / math.max(0.1, seconds)) + 1) / 2
	local sharp = 1 + 3 * math.clamp(dread, 0, 1)
	return s ^ sharp
end

-- Seconds to the next roar through the door, `roll` in 0..1 (Logic/Rng outside), between `every[1]` and `every[2]`,
-- shorter when the dread is high.
function GateDread.nextRoar(every: { number }, dread: number, roll: number): number
	local span = every[1] + (every[2] - every[1]) * math.clamp(roll, 0, 1)
	return span * (1 - 0.35 * math.clamp(dread, 0, 1))
end

export type Shot = { height: number, distance: number, turn: number }

-- The arrival flight's camera at `u` (0..1 of the flight): height over the arena's floor, distance from its centre and
-- the turn (degrees) round it from the side the players stand on; eased so it starts and lands softly.
-- `from` and `to` = { height, distance }.
function GateDread.shot(u: number, from: { number }, to: { number }, turn: number): Shot
	local k = GateDread.ease(u)
	return {
		height = from[1] + (to[1] - from[1]) * k,
		distance = from[2] + (to[2] - from[2]) * k,
		turn = turn * k,
	}
end

-- What the arrival scene can do with `left` seconds before the boss rises: "full" (the camera flies), "short" (the
-- summoning and the title, the camera stays with the player) or "late" (only the burst and the title).
function GateDread.plan(left: number, minFlight: number, first: boolean): "full" | "short" | "late"
	if left <= 0.3 then
		return "late"
	end
	if first and left >= minFlight then
		return "full"
	end
	return "short"
end

-- Lochy R01 (owner 2026-12-15, audit "bramy" P1): what the gate knows of today's attempts. "ready" = attempts left and
-- the boss not beaten today, "beaten" = beaten today with attempts left (the gate goes quiet: no roar, no heartbeat),
-- "spent" = every attempt of today used (the gate sleeps: dim runes and light, no roar, no drone).
export type GateMood = "ready" | "beaten" | "spent"

function GateDread.mood(runs: number, kills: number, limit: number): GateMood
	local mood: GateMood = if runs >= limit then "spent" elseif kills > 0 then "beaten" else "ready"
	return mood
end

-- The one-line plate over the door: a localisation key and its arguments. `canEnter` = the character's level is high
-- enough ("⚔ ready" on a ready gate).
function GateDread.plate(
	mood: GateMood,
	runs: number,
	kills: number,
	limit: number,
	level: number,
	canEnter: boolean
): (string, { [string]: any })
	local args = { n = math.min(runs, limit), limit = limit, level = level }
	if mood == "spent" then
		return if kills > 0 then "bossGate.plate.spentBeaten" else "bossGate.plate.spent", args
	end
	if mood == "beaten" then
		return "bossGate.plate.beaten", args
	end
	return if canEnter then "bossGate.plate.ready" else "bossGate.plate.level", args
end

-- The arrival scene's cards (audit "bramy" P2/P3): the first fight with a boss gets the camera's flight, the letterbox
-- bars while it flies and the big title card; every later one the summoning, the burst and a small card at the top.
-- `first` = the character never fought this boss (character.bossSeen, set by the server).
function GateDread.arrival(first: boolean): { flight: boolean, bars: boolean, big: boolean }
	return { flight = first, bars = first, big = first }
end

-- The name and the epithet of a boss from its full name ("Grimrok, Wódz Goblinów" -> "Grimrok", "Wódz Goblinów").
function GateDread.splitName(full: string): (string, string?)
	local at = string.find(full, ", ", 1, true)
	if not at then
		return full, nil
	end
	local name = string.sub(full, 1, at - 1)
	local epithet = string.sub(full, at + 2)
	return name, if epithet ~= "" then epithet else nil
end

return GateDread
