--!strict
-- The joints the procedural motions pose (Data/AttackMotions, Data/SkillMotions, Data/Emotes, the rest grips of
-- Data/WeaponLooks) and how a joint's angles become its Transform. Shared by Controllers/AnimationController (the
-- characters in the world) and Anim/PreviewRig (the wardrobe's preview figure, 2026-12-09), so a figure stands, holds
-- its weapon and gestures alike in both.

local JointPose = {}

-- The joint names of each posed joint (R15 first, then R6).
JointPose.NAMES = table.freeze({
	rShoulder = { "RightShoulder", "Right Shoulder" },
	rElbow = { "RightElbow" },
	rWrist = { "RightWrist" },
	lShoulder = { "LeftShoulder", "Left Shoulder" },
	lElbow = { "LeftElbow" },
	lWrist = { "LeftWrist" },
	waist = { "Waist" },
	-- S28: skill motions also move the whole body and the legs (R15 Root / R6 RootJoint).
	root = { "Root", "RootJoint" },
	rHip = { "RightHip", "Right Hip" },
	lHip = { "LeftHip", "Left Hip" },
	rKnee = { "RightKnee" },
	lKnee = { "LeftKnee" },
	-- owner 2026-12-07: the living layer turns the head (Logic/CharacterLife)
	neck = { "Neck" },
}) :: { [string]: { string } }

JointPose.R6_ELBOW_SHARE = 0.35 -- R6 has no elbows: part of the elbow bend goes to the shoulder

-- The Transform of `joint` for its angles `a` (degrees in the torso frame; the root's fourth value lifts the body and a
-- fifth steps it forward), `rot` the joint's own frame (the Motor6D's C0 rotation, an AnimationConstraint's
-- Attachment0 rotation). On R6 a shoulder takes part of its elbow's bend from `pose`.
function JointPose.transform(
	joint: string,
	a: { number },
	rot: CFrame,
	r6: boolean,
	pose: { [string]: { number } }?
): CFrame
	local x, y, z = a[1] or 0, a[2] or 0, a[3] or 0
	if r6 and pose and (joint == "rShoulder" or joint == "lShoulder") then
		local elbow = pose[if joint == "rShoulder" then "rElbow" else "lElbow"]
		x += (elbow and elbow[1] or 0) * JointPose.R6_ELBOW_SHARE
	end
	local q
	if joint == "rKnee" or joint == "lKnee" then
		q = CFrame.fromEulerAnglesYXZ(math.rad(-x), 0, 0)
	else
		q = CFrame.fromEulerAnglesYXZ(math.rad(x), math.rad(y), math.rad(z))
	end
	if joint == "root" then
		-- owner 2026-12-07: a fifth value steps the body forward (Data/AttackBody)
		q = CFrame.new(0, a[4] or 0, -(a[5] or 0)) * q
	end
	return rot:Inverse() * q * rot
end

return JointPose
