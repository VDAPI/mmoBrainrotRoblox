--!strict
-- Owner 2026-12-15 (audit R01 zbieranie P3): the motions of gathering, played on every client from the character's
-- attributes GatherAct / GatherTime (Services/GatherService, Controllers/GatherLookController through
-- AnimationController.Gesture). Keys in the format of Data/SkillMotions (degrees in the torso frame; a shoulder's,
-- elbow's and wrist's +x raise the arm forward, so the pickaxe, welded at a right angle out of the fist like a sword
-- (Util/PickBuild), points up from the horizontal by rShoulder + rElbow + rWrist; root = { pitch, yaw, roll, lift }).
--   ore   `SWINGS` two-handed blows over the gather's time: the pick goes up over the shoulder (the handle back over
--         the head) and comes down in front, the body leaning into it; each blow lands at `STRIKE` of its swing (chips
--         and the stone sound there);
--   herb  down on one knee, the right hand reaches into the plant, a few tugs, and the plant is pulled up at `PULL`
--         of the time (leaves fly there); the body rises in the recovery.
-- Pure, no Roblox API.

local SkillMotions = require("../Data/SkillMotions")

type Motion = SkillMotions.Motion
type Pose = SkillMotions.Pose
type Key = SkillMotions.Key

local GatherPose = {}

GatherPose.SWINGS = 3 -- blows per ore gather
GatherPose.STRIKE = 0.74 -- share of a swing when the blow lands
GatherPose.PULL = 0.76 -- share of a herb gather when the plant comes up
GatherPose.RECOVER = 0.35 -- seconds back to rest after the last key

-- Overhead: the handle back over the head, both hands on it, the body leaning back a little.
local RAISE: Pose = {
	rShoulder = { 158, 0, 10 },
	rElbow = { 28, 0, 0 },
	rWrist = { 2, 0, 0 },
	lShoulder = { 150, 0, 26 },
	lElbow = { 34, 0, 0 },
	waist = { 10, 6, 0 },
	root = { 4, 0, 0, 0 },
	neck = { 8, 0, 0 },
}
-- The blow: the arms down in front, the pick's tip in the rock, the body bent into it.
local STRIKE: Pose = {
	rShoulder = { 44, 0, 8 },
	rElbow = { 6, 0, 0 },
	rWrist = { -58, 0, 0 },
	lShoulder = { 40, 0, 30 },
	lElbow = { 14, 0, 0 },
	waist = { -16, -4, 0 },
	root = { -6, 0, 0, -0.25 },
	neck = { -12, 0, 0 },
}
-- The recoil after a blow: the pick bounces up a little.
local RECOIL: Pose = {
	rShoulder = { 58, 0, 8 },
	rElbow = { 14, 0, 0 },
	rWrist = { -44, 0, 0 },
	lShoulder = { 52, 0, 28 },
	lElbow = { 18, 0, 0 },
	waist = { -10, -2, 0 },
	root = { -3, 0, 0, -0.15 },
	neck = { -8, 0, 0 },
}

-- Down on the left knee, leaning over the plant (the kneel of Data/Emotes).
local KNEEL_LEGS: Pose = {
	root = { 0, 0, 0, -1.25 },
	rHip = { 80, 0, 6 },
	lHip = { -8, 0, -4 },
	rKnee = { 85 },
	lKnee = { 100 },
}
local function merge(a: Pose, b: Pose): Pose
	local out: Pose = table.clone(a)
	for joint, v in b do
		out[joint] = v
	end
	return out
end
local REACH: Pose = merge(KNEEL_LEGS, {
	waist = { -24, 0, 0 },
	neck = { -18, 0, 0 },
	rShoulder = { 62, 0, 4 },
	rElbow = { 14, 0, 0 },
	rWrist = { -10, 0, 0 },
	lShoulder = { 22, 0, -8 },
	lElbow = { 30, 0, 0 },
})
local TUG: Pose = merge(KNEEL_LEGS, {
	waist = { -18, 0, 0 },
	neck = { -14, 0, 0 },
	rShoulder = { 54, 0, 4 },
	rElbow = { 30, 0, 0 },
	rWrist = { -4, 0, 0 },
	lShoulder = { 24, 0, -8 },
	lElbow = { 34, 0, 0 },
})
local PULLED: Pose = merge(KNEEL_LEGS, {
	root = { 0, 0, 0, -1.05 },
	waist = { 4, 0, 0 },
	neck = { 4, 0, 0 },
	rShoulder = { 86, 0, 10 },
	rElbow = { 72, 0, 0 },
	rWrist = { 10, 0, 0 },
	lShoulder = { 20, 0, -8 },
	lElbow = { 28, 0, 0 },
})

local function key(t: number, pose: Pose, ease: SkillMotions.Ease?): Key
	return { t = t, pose = pose, ease = ease }
end

-- Seconds of each blow of an ore gather lasting `duration` (SWINGS of them, all before its end).
function GatherPose.strikes(duration: number): { number }
	local swing = duration / GatherPose.SWINGS
	local out = {}
	for i = 1, GatherPose.SWINGS do
		table.insert(out, (i - 1 + GatherPose.STRIKE) * swing)
	end
	return out
end

-- Seconds when the plant of a herb gather lasting `duration` comes up.
function GatherPose.pull(duration: number): number
	return duration * GatherPose.PULL
end

-- The motion of an ore gather lasting `duration` seconds.
function GatherPose.mine(duration: number): Motion
	local swing = duration / GatherPose.SWINGS
	local keys: { Key } = {}
	for i = 1, GatherPose.SWINGS do
		local start = (i - 1) * swing
		table.insert(keys, key(start + swing * (GatherPose.STRIKE - 0.3), RAISE, "inOut"))
		table.insert(keys, key(start + swing * GatherPose.STRIKE, STRIKE, "in"))
		table.insert(keys, key(start + swing * math.min(0.97, GatherPose.STRIKE + 0.16), RECOIL, "out"))
	end
	return { keys = keys, recover = GatherPose.RECOVER }
end

-- The motion of a herb gather lasting `duration` seconds.
function GatherPose.pick(duration: number): Motion
	local pull = GatherPose.pull(duration)
	local down = math.min(0.35, pull * 0.4)
	local keys: { Key } = { key(down, REACH, "out") }
	-- two short tugs between kneeling and the pull
	local span = pull - down
	table.insert(keys, key(down + span * 0.3, TUG, "inOut"))
	table.insert(keys, key(down + span * 0.55, REACH, "inOut"))
	table.insert(keys, key(down + span * 0.8, TUG, "inOut"))
	table.insert(keys, key(pull, PULLED, "snap"))
	table.insert(keys, key(math.max(pull + 0.05, duration), PULLED))
	return { keys = keys, recover = GatherPose.RECOVER + 0.15 }
end

-- The motion of a gather of `category` ("ore" | "herb") lasting `duration`, nil for anything else.
function GatherPose.motion(category: string, duration: number): Motion?
	if category == "ore" then
		return GatherPose.mine(duration)
	elseif category == "herb" then
		return GatherPose.pick(duration)
	end
	return nil
end

return GatherPose
