--!strict
-- Holy Strike v1b: a pendulum from below. The mace swings back past the hip, passes low at the side and rises into the
-- target; the Cleric rises with it and ends tall, the mace held up like a torch.

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- windup: mace swung back past the hip, free palm forward, long step
		{
			t = 0.12,
			pose = {
				root = { -6, -14, 0, -0.22 },
				waist = { -8, -22, 0 },
				rShoulder = { -52, 0, 14 },
				rElbow = { 6, 0, 0 },
				rWrist = { -50, 0, 0 },
				lShoulder = { 78, 4, 0 },
				lElbow = { 12, 0, 0 },
				lWrist = { 40, 0, 0 },
				rHip = { 35.8, 11.2, 1.5 },
				lHip = { 56.8, 11.2, -2 },
				rKnee = { 55.8 },
				lKnee = { 69.8 },
				neck = { 12.3, 36.8, 0 },
			},
			ease = "out",
		},
		-- pass: the hips lead, mace low at the side
		{
			t = 0.19,
			pose = {
				root = { -4, -4, 0, -0.3 },
				waist = { -6, -6, 0 },
				rShoulder = { 6, 0, 16 },
				rElbow = { 26, 0, 0 },
				rWrist = { -60, 0, 0 },
				lShoulder = { 58, 0, -24 },
				lElbow = { 16, 0, 0 },
				lWrist = { 10, 0, 0 },
				rHip = { 36, 3.2, 0.2 },
				lHip = { 49.5, 3.2, -1.5 },
				rKnee = { 64.5 },
				lKnee = { 52.2 },
				neck = { 9.9, 10.1, 0 },
			},
			ease = "in",
		},
		-- HIT: arm straight ahead, mace head into the target from below, legs push up
		{
			t = 0.25,
			pose = {
				root = { 0, 6, 0, -0.18 },
				waist = { 4, 12, 0 },
				rShoulder = { 76, -16, -8 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -25 },
				lShoulder = { 18, 0, -44 },
				lElbow = { 14, 0, 0 },
				lWrist = { -30, 0, 0 },
				rHip = { 26.8, -4.8, 0 },
				lHip = { 35.5, -4.8, -1 },
				rKnee = { 56.5 },
				lKnee = { 30.5 },
				neck = { -3.8, -18, 0 },
			},
			ease = "linear",
		},
		-- follow-through: full height, mace lifted to the sky, palm low and open
		{
			t = 0.36,
			pose = {
				root = { -2, 8, 0, -0.12 },
				waist = { 8, 14, 0 },
				rShoulder = { 137, 8.5, 7 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -4.5 },
				lShoulder = { -8, 0, -52 },
				lElbow = { 8, 0, 0 },
				lWrist = { -45, 0, 0 },
				rHip = { 32, -6.4, 0 },
				lHip = { 24, -6.4, -1 },
				rKnee = { 61.8 },
				lKnee = { 3.2 },
				neck = { -5.4, -22.1, 0 },
			},
			ease = "out",
		},
		-- hold
		{
			t = 0.47,
			pose = {
				root = { -2, 7, 0, -0.12 },
				waist = { 6, 11, 0 },
				rShoulder = { 131, 5.5, 7 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -6 },
				lShoulder = { -4, 0, -44 },
				lElbow = { 10, 0, 0 },
				lWrist = { -38, 0, 0 },
				rHip = { 29.5, -5.6, 0 },
				lHip = { 24, -5.6, -1 },
				rKnee = { 57.5 },
				lKnee = { 3.8 },
				neck = { -3.7, -18, 0 },
			},
			ease = "inOut",
		},
		-- front foot steps back, mace comes down
		{
			t = 0.58,
			pose = {
				root = { 0, 3, 0, -0.04 },
				waist = { 2, 5, 0 },
				rShoulder = { 47.5, -8.5, -4 },
				rElbow = { 30, 0, 0 },
				rWrist = { -55.5, 0, -3.5 },
				lShoulder = { 2, 0, -20 },
				lElbow = { 12, 0, 0 },
				lWrist = { -14, 0, 0 },
				rHip = { 8.2, -2.4, 0 },
				lHip = { 32, -2.4, -0.2 },
				rKnee = { 18.2 },
				lKnee = { 41.8 },
				neck = { -2, -8, 0 },
			},
			ease = "inOut",
		},
	},
	recover = 0.32,
	run = true,
	hit = 0.25,
	trail = { from = 0.15, to = 0.36 },
}

return motion
