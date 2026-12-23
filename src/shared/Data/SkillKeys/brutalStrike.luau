--!strict
-- Brutal Strike v1a "kowal" (animacje.brutalStrike, R01): a smith's two-handed blow from over the LEFT shoulder.
-- The weight sinks onto the back (right) leg, the greatsword is hauled over the left shoulder and the left knee comes up;
-- then the left foot stamps, the hips and the waist unwind first and the blade comes over and down to the right: at the hit
-- (0.3) it points at the target, both hands on the grip. It crashes on past the right knee, stops dead, jolts, and is
-- heaved back up. Solved by tools/anim/film/kin.py from v1a.spec.py.

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- heave: both hands up to the left shoulder, weight onto the right leg
		{
			t = 0.1,
			pose = {
				root = { 3, 10, 0, -0.25 },
				waist = { 4, 24, 0 },
				rShoulder = { 47.5, 60, 27.5 },
				rElbow = { 76, 0, 0 },
				rWrist = { -60, 0, -40.5 },
				lShoulder = { 56, -28, 30 },
				lElbow = { 24, 0, 0 },
				lWrist = { 0.5, 0, -0.5 },
				rHip = { 13.5, -8, 3.8 },
				lHip = { 27.8, -8, 0.2 },
				rKnee = { 65.5 },
				lKnee = { 59.5 },
				neck = { -6.3, -34.2, 0 },
			},
			ease = "out",
		},
		-- windup: blade behind the left shoulder, left knee up
		{
			t = 0.2,
			pose = {
				root = { 11, 16, 0, -0.42 },
				waist = { 6, 24, 0 },
				rShoulder = { 46.5, 90, 69 },
				rElbow = { 58.5, 0, 0 },
				rWrist = { -60, 0, -28 },
				lShoulder = { 74.5, -23.5, 30 },
				lElbow = { 11.5, 0, 0 },
				lWrist = { -1.5, 0, -0.5 },
				rHip = { -1.2, -12.8, 6.2 },
				lHip = { 87.8, -12.8, 0 },
				rKnee = { 65 },
				lKnee = { 113.2 },
				neck = { -15.1, -41.2, 0 },
			},
			ease = "inOut",
		},
		-- hips first: the blade comes over
		{
			t = 0.26,
			pose = {
				root = { -4, 4, 0, -0.45 },
				waist = { 2, 12, 0 },
				rShoulder = { 131.5, 33.5, -10.5 },
				rElbow = { 1, 0, 0 },
				rWrist = { -60, 0, -1.5 },
				lShoulder = { 83, -27, 31 },
				lElbow = { 35.5, 0, 0 },
				lWrist = { 1, 0, -1 },
				rHip = { 18.5, -3.2, 4.2 },
				lHip = { 81.5, -3.2, -3.8 },
				rKnee = { 70.8 },
				lKnee = { 73.5 },
				neck = { 2.1, -16, 0 },
			},
			ease = "in",
		},
		-- the arms follow, blade falling
		{
			t = 0.28,
			pose = {
				root = { -10, -1, 0, -0.6 },
				waist = { -5, 0, 0 },
				rShoulder = { 124.5, 77.5, 37.5 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -49.5 },
				lShoulder = { 60.5, -33.5, 30.5 },
				lElbow = { 59, 0, 0 },
				lWrist = { 1.5, 0, 0 },
				rHip = { 30.8, 0.8, 6.2 },
				lHip = { 85.2, 0.8, -4.8 },
				rKnee = { 85.2 },
				lKnee = { 69.2 },
				neck = { 15, 1, 0 },
			},
			ease = "linear",
		},
		-- HIT: stamp, the blade points at the target, going down-right
		{
			t = 0.3,
			pose = {
				root = { -15, -6, 0, -0.75 },
				waist = { -12, -12, 0 },
				rShoulder = { 25, -44.5, -94.5 },
				rElbow = { 12, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 36.5, -42.5, 36 },
				lElbow = { 88, 0, 0 },
				lWrist = { 2, 0, 0 },
				rHip = { 41, 4.8, 9.8 },
				lHip = { 90.2, 4.8, -5 },
				rKnee = { 97.8 },
				lKnee = { 71.2 },
				neck = { 26.3, 19.7, 0 },
			},
			ease = "linear",
		},
		-- follow-through: past the right knee, dead stop
		{
			t = 0.37,
			pose = {
				root = { -20, -14, 0, -0.88 },
				waist = { -20, -28, 0 },
				rShoulder = { 28, -28, -64 },
				rElbow = { 39.5, 0, 0 },
				rWrist = { -60, 0, -50.5 },
				lShoulder = { 27, -33, 32.5 },
				lElbow = { 69.5, 0, 0 },
				lWrist = { -0.5, 0, 0 },
				rHip = { 51.2, 11.2, 17 },
				lHip = { 102.5, 11.2, -5.5 },
				rKnee = { 108.2 },
				lKnee = { 83.2 },
				neck = { 33.3, 50.1, 0 },
			},
			ease = "snap",
		},
		-- jolt and hold, the weight stays down
		{
			t = 0.5,
			pose = {
				root = { -16, -12, 0, -0.78 },
				waist = { -15, -24, 0 },
				rShoulder = { 29, -33, -62.5 },
				rElbow = { 35, 0, 0 },
				rWrist = { -60, 0, -46 },
				lShoulder = { 33, -26, 35.5 },
				lElbow = { 55, 0, 0 },
				lWrist = { -0.5, 0, 0 },
				rHip = { 44.8, 9.6, 13.2 },
				lHip = { 93, 9.6, -5.2 },
				rKnee = { 101 },
				lKnee = { 76 },
				neck = { 27.4, 40.2, 0 },
			},
			ease = "back",
		},
		-- the front foot steps back
		{
			t = 0.58,
			pose = {
				root = { -8, -7, 0, -0.42 },
				waist = { -8, -14, 0 },
				rShoulder = { 39.5, -13, -42 },
				rElbow = { 34, 0, 0 },
				rWrist = { -52, 0, -20.5 },
				lShoulder = { 38.5, -25, 30 },
				lElbow = { 27.5, 0, 0 },
				lWrist = { -0.5, 0, 0.5 },
				rHip = { 25.2, 5.6, 6.2 },
				lHip = { 72.5, 5.6, -2.2 },
				rKnee = { 70.2 },
				lKnee = { 92.2 },
				neck = { 15.4, 21.7, 0 },
			},
			ease = "inOut",
		},
		-- the rear foot closes, the blade heaved up
		{
			t = 0.66,
			pose = {
				root = { -3, -3, 0, -0.16 },
				waist = { -3, -6, 0 },
				rShoulder = { 44, 4.5, -31 },
				rElbow = { 26.5, 0, 0 },
				rWrist = { -33.5, 0, -7 },
				lShoulder = { 39, -20.5, 30 },
				lElbow = { 13.5, 0, 0 },
				lWrist = { -1, 0, 0 },
				rHip = { 26.8, 2.4, 2 },
				lHip = { 24.5, 2.4, 0 },
				rKnee = { 64 },
				lKnee = { 45.8 },
				neck = { 6, 9, 0 },
			},
			ease = "inOut",
		},
	},
	recover = 0.27,
	hit = 0.3,
	trail = { from = 0.22, to = 0.4 },
	run = true,
}

return motion
