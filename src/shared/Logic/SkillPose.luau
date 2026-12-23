--!strict
-- Skill animation poses (S28). Pure: the pose of a Data/SkillMotions motion at time t — keys interpolated with
-- their easing, entered smoothly from `from` (the pose a previous motion or attack had reached) or from rest, a
-- channel stretch looped while the channel lasts, and a return to rest after the last key. The client
-- (AnimationController) turns the degrees into Motor6D transforms; tests check every motion.

local SkillMotions = require("../Data/SkillMotions")

local SkillPose = {}

local tangentsOf: (motion: SkillMotions.Motion) -> { { [string]: { number } } }

export type Pose = SkillMotions.Pose
export type Motion = SkillMotions.Motion

export type Options = {
	speed: number?, -- > 1 plays faster
	from: Pose?, -- the pose to blend in from (default rest)
	loopUntil: number?, -- channel: the loop stretch repeats until this many seconds after the start
}

local function size(joint: string): number
	return SkillMotions.SIZE[joint] or 3
end

local function zero(joint: string): { number }
	return table.create(size(joint), 0)
end

local function ease(kind: SkillMotions.Ease?, t: number): number
	t = math.clamp(t, 0, 1)
	if kind == "linear" then
		return t
	elseif kind == "in" then
		return t * t
	elseif kind == "out" then
		return 1 - (1 - t) * (1 - t)
	elseif kind == "snap" then
		-- owner 2026-12-08 (punchier skills): most of the way at once, then settles (an exponential ease out)
		return if t >= 1 then 1 else 1 - 2 ^ (-10 * t)
	elseif kind == "back" then
		-- owner 2026-12-08: overshoots the key by ~10% and settles back on it (ease out back)
		local c1 = 1.70158
		local c3 = c1 + 1
		return 1 + c3 * (t - 1) ^ 3 + c1 * (t - 1) ^ 2
	end
	return t * t * (3 - 2 * t) -- inOut (default)
end

local function value(pose: Pose?, joint: string): { number }
	local v = pose and pose[joint]
	if v then
		return v
	end
	return zero(joint)
end

local function mix(a: { number }, b: { number }, t: number, n: number): { number }
	local out = table.create(n, 0)
	for i = 1, n do
		local x, y = a[i] or 0, b[i] or 0
		out[i] = x + (y - x) * t
	end
	return out
end

-- 2026-12-12: cubic Hermite between a (tangent ma, per second) and b (tangent mb) over `span` seconds, u in 0..1.
local function hermite(
	a: { number },
	ma: { number }?,
	b: { number },
	mb: { number }?,
	u: number,
	span: number,
	n: number
): { number }
	u = math.clamp(u, 0, 1)
	local u2, u3 = u * u, u * u * u
	local h00 = 2 * u3 - 3 * u2 + 1
	local h10 = u3 - 2 * u2 + u
	local h01 = -2 * u3 + 3 * u2
	local h11 = u3 - u2
	local out = table.create(n, 0)
	for i = 1, n do
		local ta = if ma then ma[i] or 0 else 0
		local tb = if mb then mb[i] or 0 else 0
		out[i] = h00 * (a[i] or 0) + h10 * span * ta + h01 * (b[i] or 0) + h11 * span * tb
	end
	return out
end

-- Joints a motion moves (present in any key).
local jointCache: { [Motion]: { string } } = {}
function SkillPose.joints(motion: Motion): { string }
	local cached = jointCache[motion]
	if cached then
		return cached
	end
	local seen: { [string]: boolean } = {}
	local list = {}
	for _, key in motion.keys do
		for joint in key.pose do
			if not seen[joint] then
				seen[joint] = true
				table.insert(list, joint)
			end
		end
	end
	table.sort(list)
	jointCache[motion] = list
	return list
end

-- 2026-12-12: the tangent (units per second) of every joint at every key of a smooth motion: the slope through the
-- neighbouring keys, flat where a value turns back (a peak never overshoots) or at the last key, limited so a curve
-- never leaves the range of its two keys (monotone cubic). The first key leans on the rest pose at t = 0; a loop's two
-- ends share one slope across the seam, so a held emote repeats without a hitch.
local tangentCache: { [Motion]: { { [string]: { number } } } } = {}
tangentsOf = function(motion: Motion): { { [string]: { number } } }
	local cached = tangentCache[motion]
	if cached then
		return cached
	end
	local keys = motion.keys
	local joints = SkillPose.joints(motion)
	local loop = motion.loop
	-- the keys on the loop's two ends (0 = no seam: the loop does not start and end on keys)
	local fromIndex, toIndex = 0, 0
	if loop then
		for i, key in keys do
			if math.abs(key.t - loop.from) < 1e-6 then
				fromIndex = i
			end
			if math.abs(key.t - loop.to) < 1e-6 then
				toIndex = i
			end
		end
		if fromIndex == 0 or toIndex <= fromIndex + 1 then
			fromIndex, toIndex = 0, 0
		end
	end
	local function at(i: number): (number, Pose?)
		if i < 1 then
			return 0, nil
		end
		return keys[i].t, keys[i].pose
	end
	local out: { { [string]: { number } } } = {}
	for i = 1, #keys do
		local row: { [string]: { number } } = {}
		local prev, nextI = i - 1, i + 1
		local seam = false
		if fromIndex > 0 and (i == fromIndex or i == toIndex) then
			-- across the seam: the key before the loop's end and the key after its start
			prev, nextI = toIndex - 1, fromIndex + 1
			seam = true
		end
		for _, joint in joints do
			local n = size(joint)
			local m = table.create(n, 0)
			if i < #keys or seam then
				local tp, pp = at(prev)
				local tn, pn = at(nextI)
				local tc = keys[i].t
				if seam then
					-- distances along the loop: from the previous key to the seam and from the seam to the next one
					local back = keys[toIndex].t - keys[toIndex - 1].t
					local ahead = keys[fromIndex + 1].t - keys[fromIndex].t
					tp, tn = tc - back, tc + ahead
				end
				local vp, vc, vn = value(pp, joint), value(keys[i].pose, joint), value(pn, joint)
				for c = 1, n do
					local d1 = ((vc[c] or 0) - (vp[c] or 0)) / math.max(1e-4, tc - tp)
					local d2 = ((vn[c] or 0) - (vc[c] or 0)) / math.max(1e-4, tn - tc)
					if d1 * d2 <= 0 then
						m[c] = 0
					else
						local slope = (d1 + d2) / 2
						local limit = 3 * math.min(math.abs(d1), math.abs(d2))
						m[c] = math.clamp(slope, -limit, limit)
					end
				end
			end
			row[joint] = m
		end
		out[i] = row
	end
	tangentCache[motion] = out
	return out
end

-- Length of a motion in seconds at speed 1 (with a channel: `loopUntil` stretches it).
function SkillPose.duration(motion: Motion, loopUntil: number?): number
	local last = motion.keys[#motion.keys].t
	local loop = motion.loop
	if loop and loopUntil and loopUntil > loop.to then
		last += loopUntil - loop.to
	end
	return last + motion.recover
end

-- Motion time for real time t (channel loop).
local function motionTime(motion: Motion, t: number, loopUntil: number?): number
	local loop = motion.loop
	if not loop or not loopUntil or t <= loop.to then
		return t
	end
	if t < loopUntil then
		local span = loop.to - loop.from
		return loop.from + ((t - loop.from) % span)
	end
	return loop.to + (t - loopUntil)
end

-- Pose (every joint the motion moves), weight 0..1 (how much the skill owns those joints over the default
-- animation) and whether the motion is over, `t` seconds after the start.
function SkillPose.sample(motion: Motion, t: number, options: Options?): (Pose, number, boolean)
	local speed = if options and options.speed and options.speed > 0 then options.speed else 1
	local from = options and options.from
	local loopUntil = options and options.loopUntil
	local joints = SkillPose.joints(motion)
	local out: Pose = {}
	local time = motionTime(motion, t * speed, loopUntil and loopUntil * speed)
	local keys = motion.keys
	local last = keys[#keys]
	local done = t * speed >= SkillPose.duration(motion, loopUntil and loopUntil * speed)
	if t < 0 or done then
		for _, joint in joints do
			out[joint] = zero(joint)
		end
		return out, 0, done
	end
	local weight = 1
	if time <= keys[1].t then
		local u = ease(keys[1].ease, time / keys[1].t)
		local smooth = motion.smooth and keys[1].ease == nil and #keys > 1
		local tangents = if smooth then tangentsOf(motion) else nil
		for _, joint in joints do
			if tangents then
				-- 2026-12-12: from a standstill into the first key's flow (no stop on the key)
				local raw = time / keys[1].t
				out[joint] = hermite(
					value(from, joint),
					nil,
					value(keys[1].pose, joint),
					tangents[1][joint],
					raw,
					keys[1].t,
					size(joint)
				)
			else
				out[joint] = mix(value(from, joint), value(keys[1].pose, joint), u, size(joint))
			end
		end
		if not from then
			-- 2026-12-22: over the whole way in (was the first 40%): the held weapon's grip fades without a jump
			weight = math.clamp(time / keys[1].t, 0, 1)
		end
	elseif time <= last.t then
		local i = 1
		while keys[i + 1] and keys[i + 1].t < time do
			i += 1
		end
		local a, b = keys[i], keys[i + 1]
		if not b then
			for _, joint in joints do
				out[joint] = value(a.pose, joint)
			end
		elseif motion.smooth and b.ease == nil then
			-- 2026-12-12: a smooth motion flows through its keys (cubic Hermite with monotone tangents)
			local span = math.max(1e-4, b.t - a.t)
			local u = (time - a.t) / span
			local tangents = tangentsOf(motion)
			for _, joint in joints do
				out[joint] = hermite(
					value(a.pose, joint),
					tangents[i][joint],
					value(b.pose, joint),
					tangents[i + 1][joint],
					u,
					span,
					size(joint)
				)
			end
		else
			local u = ease(b.ease, (time - a.t) / math.max(1e-4, b.t - a.t))
			for _, joint in joints do
				out[joint] = mix(value(a.pose, joint), value(b.pose, joint), u, size(joint))
			end
		end
	else
		local u = ease("inOut", (time - last.t) / motion.recover)
		for _, joint in joints do
			local start = value(last.pose, joint)
			if joint == "root" then
				-- A spin or a flip ends where it started: come back the short way (720° -> 0° is no turn at all).
				start = table.clone(start)
				for i = 1, 3 do
					local a = start[i] or 0
					start[i] = a - 360 * math.floor(a / 360 + 0.5)
				end
			end
			out[joint] = mix(start, zero(joint), u, size(joint))
		end
		weight = 1 - u
	end
	return out, weight, false
end

-- S114: what the cast event says about the cast (weapon family of the caster's weapon, waves `w`, walking `mv`).
export type PickContext = { weapon: string?, hits: number?, move: boolean? }

local function matches(variant: SkillMotions.Variant, ctx: PickContext): boolean
	if variant.weapon ~= nil and variant.weapon ~= ctx.weapon then
		return false
	end
	if variant.hits ~= nil and (ctx.hits == nil or ctx.hits < variant.hits) then
		return false
	end
	if variant.move ~= nil and variant.move ~= (ctx.move == true) then
		return false
	end
	return true
end

-- The motion of a variant: its keys, recover and trail with the events of the motion (made once per variant).
local picked: { [SkillMotions.Variant]: Motion } = {}

-- S114 (B1): the first variant of `motion` whose conditions all hold, as a motion with the motion's own events
-- (hit, release, land, loop, lock never change), or the motion itself (no variant fits, no variants). No new table
-- after the first call per variant.
function SkillPose.pick(motion: Motion, ctx: PickContext?): Motion
	local variants = motion.variants
	if not variants or not ctx then
		return motion
	end
	for _, variant in variants do
		if matches(variant, ctx) then
			local cached = picked[variant]
			if not cached then
				cached = {
					keys = variant.keys,
					recover = variant.recover or motion.recover,
					hit = motion.hit,
					release = motion.release,
					land = motion.land,
					loop = motion.loop,
					lock = motion.lock,
					trail = variant.trail or motion.trail,
					smooth = motion.smooth,
					run = motion.run,
				}
				picked[variant] = cached
			end
			return cached :: Motion
		end
	end
	return motion
end

-- 2026-12-22: the skill pose with what is left of the held weapon's rest grip (`grip`, itself `gripWeight` blended in):
-- the grip fades as the motion takes the joints and comes back with its recovery, so the weapon arm no longer drops to
-- the side before and after every skill. `weight` = the motion's weight (SkillPose.sample).
function SkillPose.withGrip(pose: Pose, weight: number, grip: Pose, gripWeight: number): Pose
	local left = (1 - weight) * gripWeight
	if left <= 0 then
		return pose
	end
	local out = table.clone(pose)
	for joint, rest in grip do
		local a = pose[joint]
		if a then
			out[joint] = { (a[1] or 0) + rest[1] * left, (a[2] or 0) + rest[2] * left, (a[3] or 0) + rest[3] * left }
		end
	end
	return out
end

-- Seconds after the start of an event ("hit" / "release" / "land"), scaled by the speed; nil when absent.
function SkillPose.event(motion: Motion, name: string, speed: number?): number?
	local t = (motion :: any)[name]
	if type(t) ~= "number" then
		return nil
	end
	return t / (if speed and speed > 0 then speed else 1)
end

return SkillPose
