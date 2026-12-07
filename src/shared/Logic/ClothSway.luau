--!strict
-- Owner 2026-12-07: the swing of the hanging pieces of a class kit (Data/ClassKits.SWAY) from the character's motion.
-- Pure: speeds in the character's frame (forward = -Z), angles in radians; Controllers/ClothController applies them.

local Config = require("../Config")

local ClothSway = {}

local C = Config.Cloth

-- Target (pitch, roll) of a piece: pitch < 0 swings the bottom backwards (around the torso's X axis), roll tilts it
-- sideways. `forward`, `right` and `up` are the root's velocity in its own frame (studs/s), `t` the clock, `phase` a
-- per-piece offset.
function ClothSway.target(
	side: string,
	amp: number,
	forward: number,
	right: number,
	up: number,
	t: number,
	phase: number
): (number, number)
	local run = math.clamp(forward / C.runSpeed, -0.4, 1)
	local fall = math.clamp(-up / C.fallSpeed, 0, 1)
	local share = if side == "front" then C.front else 1
	local speed = math.clamp(math.sqrt(forward * forward + right * right) / C.runSpeed, 0, 1)
	local flutter = math.sin(t * C.flutterHz * math.pi * 2 + phase) * C.flutter * (0.4 + speed)
	local pitch = -(run * C.pitch + fall * C.fall) * share * amp + flutter * amp
	local roll = -math.clamp(right / C.runSpeed, -1, 1) * C.roll * amp -- trails the side move
	return pitch, roll
end

-- One spring step from `current` towards `target` over `dt` seconds.
function ClothSway.step(current: number, target: number, dt: number): number
	return current + (target - current) * math.min(1, dt * C.stiffness)
end

return ClothSway
