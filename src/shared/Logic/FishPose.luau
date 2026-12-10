--!strict
-- Owner 2026-12-10 ("niech trzeba założyć wędkę i zarzucam normalnie do wody spławik"): the procedural arm and waist
-- poses of a character holding a fishing rod (Controllers/AnimationController poses them like a skill motion, on every
-- client from the character's attributes RodOut / FishPhase, Services/FishingService). Angles in degrees, the joints
-- and conventions of Anim/JointPose: a shoulder's / elbow's / wrist's +x raises the arm forward, so the rod (welded at
-- a right angle out of the fist, Util/RodBuild) points up from the horizontal by rShoulder + rElbow + rWrist; the
-- waist's +x leans the upper body back, +y turns it left.
--   hold  the rod out, raised about 50 degrees (no fishing), a slow breath;
--   cast  over Data/Fish.CAST_SECONDS: the rod swings back over the shoulder, snaps forward (the bobber flies at the
--         snap) and settles into the wait;
--   wait  the rod low over the water, the left hand at the reel, a small sway;
--   bite  the rod pulled up and jerking, the left hand cranking the reel, the body leaning back;
--   reel  over Data/Fish.REEL_SECONDS: a yank up (the catch flies in) and back to the hold.
-- Pure, no Roblox API.

local FishPose = {}

export type Pose = { [string]: { number } }

FishPose.PHASES = table.freeze({ "hold", "cast", "wait", "bite", "reel" })
FishPose.BLEND = 0.2 -- seconds from the previous pose into a new phase's

local HOLD: Pose = {
	rShoulder = { 18, 0, 8 },
	rElbow = { 48, 0, 0 },
	rWrist = { -16, 0, 0 },
}
local BACK: Pose = { -- the cast's wind-up: the rod back over the shoulder
	rShoulder = { 150, 0, 6 },
	rElbow = { 40, 0, 0 },
	rWrist = { 18, 0, 0 },
	lShoulder = { 30, 0, -10 },
	lElbow = { 40, 0, 0 },
	waist = { 6, -18, 0 },
}
local SNAP: Pose = { -- the throw: the rod whipped forward, a little below the wait
	rShoulder = { 55, 0, 10 },
	rElbow = { 8, 0, 0 },
	rWrist = { -30, 0, 0 },
	lShoulder = { 20, 0, -8 },
	lElbow = { 30, 0, 0 },
	waist = { -8, 8, 0 },
}
local WAIT: Pose = {
	rShoulder = { 32, 0, 12 },
	rElbow = { 26, 0, 0 },
	rWrist = { -22, 0, 0 },
	lShoulder = { 38, 0, -24 },
	lElbow = { 62, 0, 0 },
	waist = { 0, 4, 0 },
}
local FIGHT: Pose = {
	rShoulder = { 58, 0, 12 },
	rElbow = { 60, 0, 0 },
	rWrist = { -10, 0, 0 },
	lShoulder = { 44, 0, -22 },
	lElbow = { 72, 0, 0 },
	waist = { 9, 0, 0 },
}
local YANK: Pose = {
	rShoulder = { 88, 0, 10 },
	rElbow = { 74, 0, 0 },
	rWrist = { -4, 0, 0 },
	lShoulder = { 40, 0, -18 },
	lElbow = { 60, 0, 0 },
	waist = { 12, 0, 0 },
}

-- The cast's keys: { time share of CAST seconds, pose }.
local CAST_KEYS: { { share: number, pose: Pose } } = {
	{ share = 0.42, pose = BACK },
	{ share = 0.6, pose = SNAP },
	{ share = 1, pose = WAIT },
}

local function smooth(x: number): number
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

local function copy(p: Pose): Pose
	local out = {}
	for joint, a in p do
		out[joint] = { a[1] or 0, a[2] or 0, a[3] or 0 }
	end
	return out
end

-- The blend of `a` into `b` by `w` (0 = a, 1 = b); a joint missing on one side counts as 0.
function FishPose.lerp(a: Pose, b: Pose, w: number): Pose
	local out: Pose = {}
	for joint, x in a do
		local y = b[joint] or { 0, 0, 0 }
		out[joint] = {
			(x[1] or 0) + ((y[1] or 0) - (x[1] or 0)) * w,
			(x[2] or 0) + ((y[2] or 0) - (x[2] or 0)) * w,
			(x[3] or 0) + ((y[3] or 0) - (x[3] or 0)) * w,
		}
	end
	for joint, y in b do
		if not a[joint] then
			out[joint] = { (y[1] or 0) * w, (y[2] or 0) * w, (y[3] or 0) * w }
		end
	end
	return out
end

local function add(p: Pose, joint: string, x: number, y: number?, z: number?)
	local a = p[joint]
	if a then
		a[1] += x
		a[2] += y or 0
		a[3] += z or 0
	end
end

-- The pose of `phase` `t` seconds into it (cast and reel use their lengths), without the blend from before.
function FishPose.target(phase: string, t: number, castSeconds: number, reelSeconds: number): Pose
	if phase == "cast" then
		local u = t / math.max(castSeconds, 0.1)
		local from = HOLD
		local at = 0
		for _, key in CAST_KEYS do
			local share, pose = key.share, key.pose
			if u <= share then
				return FishPose.lerp(from, pose, smooth((u - at) / (share - at)))
			end
			from, at = pose, share
		end
		return copy(WAIT)
	elseif phase == "wait" then
		local p = copy(WAIT)
		add(p, "rWrist", 2 * math.sin(t * 1.7))
		add(p, "rShoulder", 1.2 * math.sin(t * 0.9))
		return p
	elseif phase == "bite" then
		local p = copy(FIGHT)
		-- the rod jerks with the fish, the left hand cranks the reel
		add(p, "rWrist", 7 * math.sin(t * 15) + 4 * math.sin(t * 6.3))
		add(p, "rShoulder", 3 * math.sin(t * 4.1), 0, 2 * math.sin(t * 7))
		add(p, "lElbow", 14 * math.sin(t * 9))
		add(p, "lShoulder", 6 * math.cos(t * 9))
		add(p, "waist", 2 * math.sin(t * 3), 3 * math.sin(t * 2.2))
		return p
	elseif phase == "reel" then
		local u = t / math.max(reelSeconds, 0.1)
		if u < 0.3 then
			return FishPose.lerp(FIGHT, YANK, smooth(u / 0.3))
		end
		return FishPose.lerp(YANK, HOLD, smooth((u - 0.3) / 0.7))
	end
	local p = copy(HOLD)
	add(p, "rShoulder", 1.5 * math.sin(t * 1.9))
	return p
end

-- The pose `t` seconds into `phase`, blended over BLEND from `from` (the pose shown when the phase began).
function FishPose.sample(phase: string, t: number, from: Pose?, castSeconds: number, reelSeconds: number): Pose
	local target = FishPose.target(phase, t, castSeconds, reelSeconds)
	if from and t < FishPose.BLEND then
		return FishPose.lerp(from, target, smooth(t / FishPose.BLEND))
	end
	return target
end

-- The rod's rise over the horizontal (degrees) of a pose: what the right arm's three joints add up to.
function FishPose.rodRise(p: Pose): number
	local s, e, w = p.rShoulder, p.rElbow, p.rWrist
	return (s and s[1] or 0) + (e and e[1] or 0) + (w and w[1] or 0)
end

return FishPose
