--!strict
-- The numbers behind the boss gates' show (Data/BossGates): how much dread a player feels at a distance from the door
-- (0 far away .. 1 at the door, smooth both ends), mixing a value between its far and near ends, when the boss's roar
-- comes next, and the arrival flight's camera at a moment (height, distance and turn round the arena's centre, eased).
-- Pure (Controllers/BossGateController, Controllers/BossIntroController).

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
