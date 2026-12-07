--!strict
-- Owner 2026-12-07: the body layer of a basic attack (Data/AttackBody): the anticipation and the lunge on top of the
-- arms' poses, by the attack's own timing (Logic/AttackPose.timing).

local AttackPose = require("./AttackPose")
local Data = require("../Data/AttackBody")

local AttackBody = {}

local function smooth(t: number): number
	t = math.clamp(t, 0, 1)
	return t * t * (3 - 2 * t)
end

-- (anticipation, blow) weights 0..1 at `t` seconds of an attack with `timing`.
function AttackBody.envelope(t: number, timing: AttackPose.Timing): (number, number)
	if t < 0 or t >= timing.total then
		return 0, 0
	end
	local w, h = timing.windup, math.max(timing.hitAt, timing.windup)
	local e = math.max(timing.windup + timing.strike, h)
	local wind, hit = 0, 0
	if t < w then
		wind = smooth(t / math.max(w, 1e-3))
	elseif t < h then
		local u = (t - w) / math.max(h - w, 1e-3)
		wind = 1 - smooth(u)
		hit = u * u
	elseif t < e then
		hit = 1
	else
		hit = 1 - smooth((t - e) / math.max(timing.total - e, 1e-3))
	end
	return wind, hit
end

-- Share of the layer a character moving at `speed` studs/s keeps.
function AttackBody.scale(speed: number): number
	return 1 - (1 - Data.moving) * math.clamp(speed / Data.runSpeed, 0, 1)
end

-- The additive body pose of `motion`'s combo `step` at `t`, scaled by `share`; nil when it adds nothing.
function AttackBody.pose(
	motion: string,
	step: number,
	t: number,
	timing: AttackPose.Timing,
	share: number
): AttackPose.Pose?
	local def = Data.MOTIONS[motion]
	if not def or share <= 0 then
		return nil
	end
	local wind, hit = AttackBody.envelope(t, timing)
	if wind <= 0 and hit <= 0 then
		return nil
	end
	local flip = if def.mirror and step % 2 == 0 then -1 else 1
	local out: AttackPose.Pose = {}
	local shapes: { Data.Shape } = { def.wind, def.hit }
	local weights = { wind, hit }
	for n, shape in shapes do
		local k = weights[n]
		if k <= 0 then
			continue
		end
		for joint, a in shape do
			local acc = out[joint] or {}
			for i, v in a do
				local value = v * k * share
				if flip < 0 and (i == 2 or i == 3) then
					value = -value -- yaw and roll turn the other way
				end
				acc[i] = (acc[i] or 0) + value
			end
			out[joint] = acc
		end
	end
	return out
end

-- `a` plus `b`, joint by joint (either may be nil).
function AttackBody.add(a: AttackPose.Pose?, b: AttackPose.Pose?): AttackPose.Pose?
	if not a then
		return b
	end
	if not b then
		return a
	end
	local out: AttackPose.Pose = table.clone(a)
	for joint, v in b do
		local base = out[joint]
		if base then
			local sum = table.clone(base)
			for i, x in v do
				sum[i] = (sum[i] or 0) + x
			end
			out[joint] = sum
		else
			out[joint] = v
		end
	end
	return out
end

return AttackBody
