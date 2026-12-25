--!strict
-- The living layer of a player character (Data/CharacterLife, owner 2026-12-07): from the root's motion this frame,
-- the time since its last fight and its weapon, the additive pose (lean, bank, landing dip, stance legs, head) and
-- the stance's arms with their weight. Pure: client AnimationController feeds it and writes the joints.

local Data = require("../Data/CharacterLife")

local CharacterLife = {}

CharacterLife.SHIELD = Data.SHIELD

export type Pose = { [string]: { number } }

export type State = {
	forward: number, -- smoothed forward speed (studs/s), for the acceleration
	pitch: number, -- smoothed lean (degrees, + back)
	roll: number, -- smoothed bank (degrees)
	yaw: number?, -- last facing (radians)
	air: boolean,
	fall: number, -- the fastest fall of this airborne time (studs/s, positive down)
	landAt: number?,
	landShare: number,
	stance: number, -- 0..1, the stance's weight now
	headYaw: number,
	headPitch: number,
}

export type Input = {
	now: number,
	dt: number,
	forward: number, -- studs/s along the facing (+ forward)
	speed: number, -- horizontal studs/s
	yaw: number, -- the facing (radians, about +Y)
	vertical: number, -- studs/s (+ up)
	grounded: boolean,
	free: boolean, -- false: swimming, climbing, seated, riding, dead (no layer at all)
	fightAgo: number?, -- seconds since the character's own attack, skill or hit (nil = long ago)
	busy: boolean, -- an attack or a skill poses the arms now (the stance stays down)
	look: { number }?, -- local character: { yaw, pitch } of the camera relative to the facing (degrees)
}

function CharacterLife.new(): State
	return {
		forward = 0,
		pitch = 0,
		roll = 0,
		yaw = nil,
		air = false,
		fall = 0,
		landAt = nil,
		landShare = 0,
		stance = 0,
		headYaw = 0,
		headPitch = 0,
	}
end

local function approach(value: number, target: number, rate: number, dt: number): number
	return value + (target - value) * (1 - math.exp(-rate * dt))
end

local function wrap(angle: number): number
	return (angle + math.pi) % (2 * math.pi) - math.pi
end

-- The stance family of a held weapon type ("unarmed" for none or an unknown type).
function CharacterLife.familyOf(weaponType: string?): string
	return (weaponType and Data.FAMILY[weaponType]) or "unarmed"
end

-- The landing dip's envelope at `u` (0..1 of its time): down fast to `peak`, then back up easing out.
function CharacterLife.dip(u: number): number
	local peak = Data.land.peak
	if u <= 0 or u >= 1 then
		return 0
	elseif u < peak then
		local x = u / peak
		return 1 - (1 - x) * (1 - x)
	end
	local x = (u - peak) / (1 - peak)
	return 1 - x * x * (3 - 2 * x)
end

local function add(pose: Pose, joint: string, x: number, y: number, z: number, lift: number?)
	local a = pose[joint]
	if a then
		a[1] += x
		a[2] += y
		a[3] += z
		if lift then
			a[4] = (a[4] or 0) + lift
		end
	else
		pose[joint] = { x, y, z, lift or 0 }
	end
end

-- Steps the state one frame. Returns the additive pose (nil when nothing moves), the stance's arm pose and its weight.
function CharacterLife.step(state: State, input: Input, family: string): (Pose?, Pose?, number)
	local dt = math.max(input.dt, 1e-3)
	if not input.free then
		state.pitch, state.roll, state.stance = 0, 0, 0
		state.air, state.fall, state.landAt = false, 0, nil
		state.yaw = input.yaw
		state.forward = input.forward
		return nil, nil, 0
	end
	local L = Data.lean
	-- acceleration along the facing (smoothed speed, so a jittery velocity does not shake the body)
	local lastForward = state.forward
	state.forward = approach(state.forward, input.forward, 10, dt)
	local accel = (state.forward - lastForward) / dt
	-- turn rate
	local yawRate = 0
	if state.yaw then
		yawRate = wrap(input.yaw - state.yaw) / dt
	end
	state.yaw = input.yaw
	local grounded = input.grounded
	local runShare = math.clamp(input.speed / L.runFrom, 0, 1)
	local pitchTarget = 0
	local rollTarget = 0
	if grounded then
		pitchTarget = -L.run * runShare - math.clamp(accel * L.accel, -L.accelMax, L.accelMax)
		rollTarget = math.clamp(yawRate * input.speed * L.bank, -L.bankMax, L.bankMax)
	end
	state.pitch = approach(state.pitch, pitchTarget, L.rate, dt)
	state.roll = approach(state.roll, rollTarget, L.rate, dt)

	-- landing
	local D = Data.land
	if not grounded then
		state.air = true
		state.fall = math.max(state.fall, -input.vertical)
	elseif state.air then
		state.air = false
		if state.fall >= D.minSpeed then
			state.landAt = input.now
			state.landShare = math.clamp((state.fall - D.minSpeed) / (D.fullSpeed - D.minSpeed), D.minShare, 1)
		end
		state.fall = 0
	end

	-- stance weight
	local S = Data.stance
	local fighting = input.fightAgo ~= nil and input.fightAgo < S.seconds and not input.busy
	local target = if fighting then 1 else 0
	local rate = if target > state.stance then 1 / S.fadeIn else 1 / S.fadeOut
	if state.stance < target then
		state.stance = math.min(target, state.stance + rate * dt)
	else
		state.stance = math.max(target, state.stance - rate * dt)
	end

	-- head (the local character)
	local H = Data.head
	local look = input.look
	local headYawTarget, headPitchTarget = 0, 0
	if look and math.abs(look[1]) < H.back then
		headYawTarget = math.clamp(look[1] * H.share, -H.yaw, H.yaw)
		headPitchTarget = math.clamp(look[2] * H.share, -H.pitch, H.pitch)
	end
	state.headYaw = approach(state.headYaw, headYawTarget, H.rate, dt)
	state.headPitch = approach(state.headPitch, headPitchTarget, H.rate, dt)

	local pose: Pose = {}
	add(pose, "root", state.pitch, 0, state.roll)
	add(pose, "waist", -state.pitch * L.waistShare, 0, -state.roll * 0.3)
	if math.abs(state.headYaw) > 0.1 or math.abs(state.headPitch) > 0.1 then
		-- the neck: + x tilts the head back (looking up), + y turns it left
		add(pose, "neck", state.headPitch, state.headYaw, 0)
	end

	local landAt = state.landAt
	if landAt then
		local u = (input.now - landAt) / D.seconds
		if u >= 1 then
			state.landAt = nil
		else
			local d = CharacterLife.dip(u) * state.landShare
			add(pose, "root", 0, 0, 0, -D.drop * d)
			add(pose, "waist", D.waist * d, 0, 0)
			add(pose, "rHip", D.hip * d, 0, 0)
			add(pose, "lHip", D.hip * d, 0, 0)
			add(pose, "rKnee", D.knee * d, 0, 0)
			add(pose, "lKnee", D.knee * d, 0, 0)
		end
	end

	local arms: Pose? = nil
	local w = state.stance
	if w > 0 then
		local stance = Data.STANCES[family] or Data.STANCES.unarmed
		local standing = input.speed <= S.moveSpeed and grounded
		local legs = if standing then w else 0
		local breath = math.sin(input.now * S.breathHz * math.pi * 2) * S.breath * legs
		arms = {}
		for joint, a in stance do
			if Data.ARM_JOINTS[joint] then
				(arms :: Pose)[joint] = a
			elseif legs > 0 then
				add(
					pose,
					joint,
					a[1] * legs,
					a[2] * legs,
					a[3] * legs,
					(a[4] or 0) * legs + (if joint == "root" then breath else 0)
				)
			end
		end
		if not standing then
			w *= S.moveArms
		end
	end
	return pose, arms, w
end

-- `a` blended towards `b` by `w` per joint (a joint missing on one side counts as zero there).
function CharacterLife.blend(a: Pose?, b: Pose, w: number): Pose
	local out: Pose = {}
	local from: Pose = a or {}
	for joint, v in from do
		local t = b[joint]
		out[joint] = if t
			then { v[1] + (t[1] - v[1]) * w, v[2] + (t[2] - v[2]) * w, v[3] + (t[3] - v[3]) * w }
			else { v[1] * (1 - w), v[2] * (1 - w), v[3] * (1 - w) }
	end
	for joint, t in b do
		if not from[joint] then
			out[joint] = { t[1] * w, t[2] * w, t[3] * w }
		end
	end
	return out
end

return CharacterLife
