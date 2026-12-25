--!strict
-- The other hand on a weapon carried with two (owner 2026-12-25): the hand that holds it is posed as ever, and this
-- bends the free arm so that its fist closes round the handle too (WeaponLooks.Mount.second), whatever the pose, the
-- walk or the breath does to the first hand. Pure maths in the upper torso's frame: +X right, +Y up, -Z forward; the
-- arm's angles come out in degrees like every pose (Logic/HandFit).

local HandFit = require("./HandFit")
local WeaponLooks = require("../Data/WeaponLooks")

local TwoHands = {}

export type Vec = { number }
-- One arm of the body at rest: the shoulder in the torso's frame, then elbow from shoulder, wrist from elbow, palm
-- from wrist.
export type Arm = { shoulder: Vec, elbow: Vec, wrist: Vec, palm: Vec }
export type Arms = { r: Arm, l: Arm }
export type Pose = { [string]: { number } }

local GIVE = 0.3 -- studs out of reach over which the hand lets go
local NEAR, FAR = 0.9, 1.7 -- studs between a pose's own hand and the handle: from "holds it" to "does something else"
local BEHIND = 0 -- how far back (the shaft's Z) a weapon points when the free hand starts to let go
local SLACK = 0.06 -- studs of an arm never stretched out
-- the hands stay in front of the body and the head: no nearer than CLEAR studs ahead of the torso's middle within
-- WIDE of it and below TOP
local CLEAR, WIDE, TOP = 0.72, 0.75, 1.75
local BLADE_FIST = -25

local function add(a: Vec, b: Vec): Vec
	return { a[1] + b[1], a[2] + b[2], a[3] + b[3] }
end

local function scale(a: Vec, k: number): Vec
	return { a[1] * k, a[2] * k, a[3] * k }
end

local function sub(a: Vec, b: Vec): Vec
	return { a[1] - b[1], a[2] - b[2], a[3] - b[3] }
end

local function dot(a: Vec, b: Vec): number
	return a[1] * b[1] + a[2] * b[2] + a[3] * b[3]
end

local function cross(a: Vec, b: Vec): Vec
	return { a[2] * b[3] - a[3] * b[2], a[3] * b[1] - a[1] * b[3], a[1] * b[2] - a[2] * b[1] }
end

local function length(a: Vec): number
	return math.sqrt(dot(a, a))
end

local function unit(a: Vec): Vec
	return scale(a, 1 / math.max(1e-6, length(a)))
end

local function turn(m: { number }, v: Vec): Vec
	return {
		m[1] * v[1] + m[2] * v[2] + m[3] * v[3],
		m[4] * v[1] + m[5] * v[2] + m[6] * v[3],
		m[7] * v[1] + m[8] * v[2] + m[9] * v[3],
	}
end

-- `v` seen from the frame `m` (the transpose).
local function back(m: { number }, v: Vec): Vec
	return {
		m[1] * v[1] + m[4] * v[2] + m[7] * v[3],
		m[2] * v[1] + m[5] * v[2] + m[8] * v[3],
		m[3] * v[1] + m[6] * v[2] + m[9] * v[3],
	}
end

-- Where an arm turned by the 3x3 rotations of its shoulder, elbow and wrist has its palm, and the hand's frame.
function TwoHands.palm(arm: Arm, s: { number }, e: { number }, w: { number }): (Vec, { number })
	local at = add(arm.shoulder, turn(s, arm.elbow))
	local m = HandFit.mul(s, e)
	at = add(at, turn(m, arm.wrist))
	m = HandFit.mul(m, w)
	return add(at, turn(m, arm.palm)), m
end

local function within(arm: Arm, p: Vec): Vec
	local reach = length(arm.elbow) + length(arm.wrist) + length(arm.palm) * 0.7 - SLACK
	local d = sub(p, arm.shoulder)
	local far = length(d)
	return if far > reach then add(arm.shoulder, scale(d, reach / far)) else p
end

local function ahead(p: Vec): Vec
	local near = 1 - math.clamp((math.abs(p[1]) - WIDE) / 0.3, 0, 1)
	if near > 0 and p[2] < TOP and p[3] > -CLEAR then
		return { p[1], p[2], p[3] + (-CLEAR - p[3]) * near }
	end
	return p
end

-- The arms of the body are short and its shoulders wide: a pose that stretches the holding arm leaves the handle out
-- of the other hand's reach. This brings the weapon in, its direction unchanged, to the nearest place where both hands
-- hold it: `palm` of the holding arm, the other hand `second` studs along `shaft`. Returns the palm's new place and how
-- surely both hold (0..1). A weapon swung back over the shoulder is held by one hand; so is one whose free palm the
-- pose itself (`own`) puts elsewhere, by `heed` (0..1, how much of the pose is the motion's).
function TwoHands.gather(
	holder: Arm,
	free: Arm,
	palm: Vec,
	shaft: Vec,
	second: number,
	own: Vec?,
	heed: number?
): (Vec, number)
	local along = scale(shaft, second)
	local w = 1 - math.clamp((shaft[3] - BEHIND) / 0.5, 0, 1)
	if own then
		local off = math.clamp((length(sub(add(palm, along), own)) - NEAR) / (FAR - NEAR), 0, 1)
		w *= 1 - off * (heed or 1)
	end
	local p = palm
	for _ = 1, 8 do
		p = within(holder, ahead(p))
		p = sub(within(free, ahead(add(p, along))), along)
	end
	local miss = length(sub(within(holder, p), p))
	w *= 1 - math.clamp((miss - 0.05) / GIVE, 0, 1)
	return p, w * w * (3 - 2 * w)
end

-- The free arm (`side` "l" | "r") reaching `target` with its fist round a handle running along `shaft` (unit), or
-- with its hand in the frame `fixed` (3x3 rotation).
function TwoHands.reach(side: string, arm: Arm, target: Vec, shaft: Vec, fixed: { number }?): Pose
	local out = if side == "l" then -1 else 1
	local upper, lower = length(arm.elbow), length(arm.wrist)
	-- the elbow hangs down and a little out and back
	local hang: Vec = unit({ 0.75 * out, -1, 0.35 })
	local wristAt = target
	local s: { number } = {}
	local bend = 0
	local wrist: { number } = { 0, 0, 0 }
	for _ = 1, 3 do -- the hand's own turn moves the wrist off the handle: three rounds settle it
		local to = sub(wristAt, arm.shoulder)
		local d = math.clamp(length(to), math.abs(upper - lower) + 0.05, upper + lower - 0.01)
		local line = unit(to)
		local pole = unit(sub(hang, scale(line, dot(hang, line))))
		local cosA = math.clamp((upper * upper + d * d - lower * lower) / (2 * upper * d), -1, 1)
		local down = add(scale(line, cosA), scale(pole, math.sqrt(1 - cosA * cosA)))
		local fore = unit(sub(scale(line, d), scale(down, upper)))
		bend = math.acos(math.clamp(dot(down, fore), -1, 1))
		-- the upper arm's frame: -Y along the bone, -Z the way the elbow bends
		local ahead = sub(fore, scale(down, dot(fore, down)))
		ahead = if length(ahead) > 1e-3 then unit(ahead) else unit(sub(scale(pole, -1), scale(down, -dot(pole, down))))
		local y, z = scale(down, -1), scale(ahead, -1)
		local x = cross(y, z)
		s = { x[1], y[1], z[1], x[2], y[2], z[2], x[3], y[3], z[3] }
		local forearm = HandFit.mul(s, HandFit.fromAngles({ math.deg(bend) }))
		if fixed then
			wristAt = sub(target, turn(fixed, arm.palm))
		else
			wrist = HandFit.around(back(forearm, shaft), BLADE_FIST)
			wristAt = sub(target, turn(HandFit.mul(forearm, HandFit.fromAngles(wrist)), arm.palm))
		end
	end
	if fixed then
		-- the hand's frame seen from the forearm
		local f = HandFit.mul(s, HandFit.fromAngles({ math.deg(bend) }))
		wrist = HandFit.toAngles(HandFit.mul({ f[1], f[4], f[7], f[2], f[5], f[8], f[3], f[6], f[9] }, fixed))
	end
	return {
		[side .. "Shoulder"] = HandFit.toAngles(s),
		[side .. "Elbow"] = { math.deg(bend), 0, 0 },
		[side .. "Wrist"] = wrist,
	}
end

-- Both arms closed on a two-handed `itemType`. `at(joint)` = the 3x3 rotation an arm joint has now (the holding wrist
-- already fitted, HandFit.wrist), `heed` as in gather. Returns the angles of all six arm joints and how surely both
-- hands hold (0 = leave the arms as they are), or nil for a weapon of one hand.
function TwoHands.solve(itemType: string, arms: Arms, at: (joint: string) -> { number }, heed: number): (Pose?, number)
	local mount = WeaponLooks.MOUNTS[itemType]
	local wrist = HandFit.joint(itemType)
	local second, fist = mount and mount.second, mount and mount.fist
	if not second or not fist or not wrist then
		return nil, 0
	end
	local holder = if wrist == "rWrist" then "r" else "l"
	local free = if holder == "r" then "l" else "r"
	local mine, other = (arms :: any)[holder] :: Arm, (arms :: any)[free] :: Arm
	local palm, hand = TwoHands.palm(mine, at(holder .. "Shoulder"), at(holder .. "Elbow"), at(wrist))
	local own = TwoHands.palm(other, at(free .. "Shoulder"), at(free .. "Elbow"), at(free .. "Wrist"))
	local f = math.rad(fist)
	local shaft = turn(hand, { 0, math.sin(f), -math.cos(f) })
	local held, share = TwoHands.gather(mine, other, palm, shaft, second, own, heed)
	if share <= 0 then
		return nil, 0
	end
	local out = TwoHands.reach(holder, mine, held, shaft, hand)
	for joint, a in TwoHands.reach(free, other, add(held, scale(shaft, second)), shaft) do
		out[joint] = a
	end
	return out, share
end

-- A still `pose` as the body holds `itemType` in it: the hand round the handle, the other hand on it too. `line` =
-- what the pose's wrist was written for (HandFit.Line), nil = the type's own; `heed` as in gather. Joints it does not
-- name stay.
function TwoHands.fit(pose: Pose, itemType: string, arms: Arms?, line: HandFit.Line?, heed: number?): Pose
	local wrist = HandFit.joint(itemType)
	if not wrist then
		return pose
	end
	local out = table.clone(pose)
	out[wrist] = HandFit.wrist(itemType, out[wrist], 1, line)
	local mount = WeaponLooks.MOUNTS[itemType]
	if arms and mount and not mount.lowered then
		local both, share = TwoHands.solve(itemType, arms, function(joint: string): { number }
			return HandFit.fromAngles(out[joint] or {})
		end, heed or 0)
		if both and share > 0.5 then
			for joint, a in both do
				out[joint] = a
			end
		end
	end
	return out
end

return TwoHands
