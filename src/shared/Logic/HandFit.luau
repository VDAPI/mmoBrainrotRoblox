--!strict
-- The hand fitted to the weapon it holds (owner 2026-12-25, "weapons sit crooked in the hand"). Every arm pose of the
-- game (Data/AttackMotions, SkillMotions, CharacterLife stances, WeaponLooks.REST_POSES) says where the WEAPON points:
-- its wrist angles were written for a weapon standing square in the hand (a blade straight out of the fist, a staff or
-- a bow along the arm). Held like that, a staff ran through the forearm and every cut bent the wrist by 60 degrees.
-- Now the weapon lies slanted across the palm (WeaponLooks.Mount.fist degrees about the hand's X) and the wrist turns
-- back by as much: the weapon points exactly where the pose put it, the hand sits naturally round the handle.
--   * blades, bows, crossbows keep their roll (edge, string): the wrist gives the slant back about its own X;
--   * staffs are round: the forearm also turns under the shaft, so the hand comes to it from the easier side.
-- Pure maths, no Roblox API: degrees in and out, CFrame.fromEulerAnglesYXZ in the forearm's frame like the poses.

local WeaponLooks = require("../Data/WeaponLooks")

local HandFit = {}

type M = { number } -- 3x3, row by row

local MAX_BEND = 60 -- the farthest the hand bends from the forearm; a shaft beyond it gives way
local TURN_FULL = 30 -- degrees between shaft and forearm from which the forearm has turned right under the shaft

local function mul(a: M, b: M): M
	local out = table.create(9, 0)
	for r = 0, 2 do
		for c = 1, 3 do
			out[r * 3 + c] = a[r * 3 + 1] * b[c] + a[r * 3 + 2] * b[3 + c] + a[r * 3 + 3] * b[6 + c]
		end
	end
	return out
end

local function rotX(deg: number): M
	local c, s = math.cos(math.rad(deg)), math.sin(math.rad(deg))
	return { 1, 0, 0, 0, c, -s, 0, s, c }
end

local function rotY(deg: number): M
	local c, s = math.cos(math.rad(deg)), math.sin(math.rad(deg))
	return { c, 0, s, 0, 1, 0, -s, 0, c }
end

local function rotZ(deg: number): M
	local c, s = math.cos(math.rad(deg)), math.sin(math.rad(deg))
	return { c, -s, 0, s, c, 0, 0, 0, 1 }
end

local function fromAngles(a: { number }): M
	return mul(mul(rotY(a[2] or 0), rotX(a[1] or 0)), rotZ(a[3] or 0))
end

-- The YXZ angles (degrees) of a rotation.
local function toAngles(m: M): { number }
	local x = math.asin(math.clamp(-m[6], -1, 1))
	if math.abs(m[6]) > 0.99999 then
		return { math.deg(x), math.deg(math.atan2(-m[7], m[1])), 0 }
	end
	return { math.deg(x), math.deg(math.atan2(m[3], m[9])), math.deg(math.atan2(m[4], m[5])) }
end

-- The shortest rotation taking the unit vector `a` to `b`, at most MAX_BEND of the way.
local function arc(a: { number }, b: { number }): M
	local x, y, z = a[2] * b[3] - a[3] * b[2], a[3] * b[1] - a[1] * b[3], a[1] * b[2] - a[2] * b[1]
	local c = a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
	local limit = math.cos(math.rad(MAX_BEND))
	if c < limit then
		local s = math.sin(math.rad(MAX_BEND)) / math.max(1e-4, math.sqrt(x * x + y * y + z * z))
		x, y, z, c = x * s, y * s, z * s, limit
	end
	local k = 1 / (1 + c)
	return {
		c + x * x * k,
		x * y * k - z,
		x * z * k + y,
		x * y * k + z,
		c + y * y * k,
		y * z * k - x,
		x * z * k - y,
		y * z * k + x,
		c + z * z * k,
	}
end

-- A staff: the shaft (the hand's +Y in the poses) keeps its direction; the forearm turns under it.
local function staff(q: M, fist: number, share: number): M
	local d = { q[2], q[5], q[8] }
	local off = math.deg(math.acos(math.clamp(d[2], -1, 1)))
	local round = math.deg(math.atan2(-d[1], -d[3]))
	local u = math.clamp(off / TURN_FULL, 0, 1)
	local turn = rotY(round * u * u * (3 - 2 * u))
	-- the shaft in the turned hand: `fist` from the arm's line towards the thumb
	local held = mul(turn, rotX(fist))
	local fitted = mul(arc({ held[2], held[5], held[8] }, d), turn)
	if share >= 1 then
		return fitted
	end
	-- part of the way (a pose blending in or out): from the pose's own wrist
	local inverse = { q[1], q[4], q[7], q[2], q[5], q[8], q[3], q[6], q[9] }
	local step = toAngles(mul(inverse, fitted))
	return mul(q, fromAngles({ step[1] * share, step[2] * share, step[3] * share }))
end

-- The wrist angles of a hand whose fist closes round a shaft running along `d` (unit, the forearm's frame, towards
-- the thumb), the shaft slanted `fist` degrees in it (WeaponLooks blades): the second hand of Logic/TwoHands.
function HandFit.around(d: { number }, fist: number): { number }
	return toAngles(staff({ 1, d[1], 0, 0, d[2], 0, 0, d[3], 1 }, fist - 90, 1))
end

-- The hand whose wrist a held weapon type moves: "rWrist" | "lWrist", or nil (off-hands, the back, unknown types).
function HandFit.joint(itemType: string?): string?
	local look = itemType and WeaponLooks.get(itemType)
	local mount = itemType and WeaponLooks.MOUNTS[itemType]
	if not look or not mount or not mount.fist then
		return nil
	end
	return if look.hand == "right" then "rWrist" elseif look.hand == "left" then "lWrist" else nil
end

-- What a pose's wrist angles point: "up" = the hand's +Y (staffs, bows, the Mage's skills), "out" = its -Z (blades,
-- crossbows, the Warrior's and the Cleric's skills).
export type Line = "up" | "out"

function HandFit.lineOf(itemType: string): Line
	local mount = WeaponLooks.MOUNTS[itemType]
	return if mount and mount.y == "+Y" then "up" else "out"
end

-- The wrist angles that hold `itemType` the way the pose's wrist angles `a` point it; `share` 0..1 = how much of the
-- wrist the pose owns. `line`: what the pose was written for when that is not the held type's own (a holy staff
-- swung like a mace, a wand in a skill made for a staff).
function HandFit.wrist(itemType: string, a: { number }?, share: number?, line: Line?): { number }
	local pose = a or { 0, 0, 0 }
	local mount = WeaponLooks.MOUNTS[itemType]
	local fist = mount and mount.fist
	local w = math.clamp(share or 1, 0, 1)
	if not fist or w <= 0 then
		return pose
	end
	local q = fromAngles(pose)
	local other = line ~= nil and line ~= HandFit.lineOf(itemType)
	if WeaponLooks.isStaff(itemType) then
		return toAngles(staff(if other then mul(q, rotX(-90)) else q, fist, w))
	elseif other and line == "up" then
		return toAngles(staff(q, fist - 90, w))
	end
	return toAngles(mul(q, rotX(-(fist + (if other then 90 else 0)) * w)))
end

-- What the motion of a skill of `class` was written for (nil: the held weapon's own line).
function HandFit.skillLine(class: string?): Line?
	return if class == "Mage" then "up" elseif class == "Warrior" or class == "Cleric" then "out" else nil
end

-- The same for a basic attack (Data/AttackMotions).
function HandFit.attackLine(motion: string): Line
	return if motion == "staff" or motion == "bow" then "up" else "out"
end

-- The rest grip `pose` of `itemType` told in the line of the motion it blends with (the same hold, other angles).
function HandFit.restIn(pose: { [string]: { number } }, itemType: string, line: Line?): { [string]: { number } }
	local joint = HandFit.joint(itemType)
	local a = joint and pose[joint]
	if not joint or not a or line == nil or line == HandFit.lineOf(itemType) then
		return pose
	end
	local out = table.clone(pose)
	out[joint] = toAngles(mul(fromAngles(a), rotX(if line == "out" then 90 else -90)))
	return out
end

HandFit.mul = mul
HandFit.fromAngles = fromAngles
HandFit.toAngles = toAngles

return HandFit
