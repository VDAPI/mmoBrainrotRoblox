--!strict
-- Rebuke v1b (animacje.rebuke, R01): "away with you". 0.05-0.11: turned to the right, the left fist
-- crosses to the right side of the chest, the mace swings out to the right, the right foot is up. From 0.155 the hips
-- turn and the forearm opens. 0.20 (hit): the foot stamps and the back of the hand goes through the middle of the cone, shoulder
-- high, while the mace flies back as the counterweight. 0.27: the hand reaches the left edge of the cone: one long line
-- from the fist to the mace head. 0.40: he stands so; then both arms fall. `run`: on the move the arms and the waist carry it.
-- Arms by zapora.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions.

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- the left hand crosses over, the mace swings out to the right
		{
			t = 0.05,
			pose = {
				root = { 1, -8, 0, -0.05 },
				waist = { 1, -12, 0 },
				rShoulder = { 28.8, 0.9, 3.3 },
				rElbow = { 5.4, 0, 0 },
				rWrist = { -21.8, 0, 2.8 },
				lShoulder = { 1, -13.9, 5.2 },
				lElbow = { 66.6, 0, 0 },
				lWrist = { 1.3, 0, -0.3 },
				rHip = { 35.9, 2.3, 0.6 },
				lHip = { 36, 13.3, -1.2 },
				rKnee = { 61.1 },
				lKnee = { 65.2 },
				neck = { -1.9, 20, 0 },
			},
			ease = "linear",
		},
		-- WIND: turned to the right, the left fist at the right side of the chest, the right foot up
		{
			t = 0.11,
			pose = {
				root = { 3, -20, 0, -0.06 },
				waist = { 2, -27, 0 },
				rShoulder = { 41.4, -36.5, -12.3 },
				rElbow = { 1.2, 0, 0 },
				rWrist = { -45.6, 0, -1.5 },
				lShoulder = { 45, -51.3, -18.2 },
				lElbow = { 39.4, 0, 0 },
				lWrist = { -1.2, 0, 0.7 },
				rHip = { 68.9, 19.1, 7.5 },
				lHip = { 22.5, 49.7, -24.2 },
				rKnee = { 101.9 },
				lKnee = { 59.3 },
				neck = { -4.2, 47.1, 0 },
			},
			ease = "out",
		},
		-- the hips turn, the forearm opens
		{
			t = 0.155,
			pose = {
				root = { -2, -8, 0, -0.08 },
				waist = { -2, -10, 0 },
				rShoulder = { 28.7, -101.4, -9 },
				rElbow = { 1.1, 0, 0 },
				rWrist = { -37.7, 0, -10.4 },
				lShoulder = { 58.7, -51.4, -32.9 },
				lElbow = { 37.8, 0, 0 },
				lWrist = { -1.1, 0, -0.1 },
				rHip = { 66.5, 6.5, 9.4 },
				lHip = { 9.9, 64.5, -21.3 },
				rKnee = { 85.2 },
				lKnee = { 8.5 },
				neck = { 3.9, 18, 0 },
			},
			ease = "linear",
		},
		-- HIT: the foot stamps, the back of the hand goes through the middle of the cone, the mace swings behind
		{
			t = 0.2,
			pose = {
				root = { -8, 5, 0, -0.08 },
				waist = { -8, 5, 0 },
				rShoulder = { 41.2, -141.7, 14.8 },
				rElbow = { 0.1, 0, 0 },
				rWrist = { -58, 0, -8.4 },
				lShoulder = { 66.4, -24.5, -33.5 },
				lElbow = { 52.4, 0, 0 },
				lWrist = { 0.6, 0, 0.4 },
				rHip = { 33.9, -14.9, 0.6 },
				lHip = { 17.6, 51.8, -14.8 },
				rKnee = { 24.4 },
				lKnee = { 13.7 },
				neck = { 15.8, -10.3, 0 },
			},
			ease = "linear",
		},
		-- the arm runs out to the left edge, the mace flies out behind
		{
			t = 0.27,
			pose = {
				root = { -9, 13, 0, -0.07 },
				waist = { -8, 17, 0 },
				rShoulder = { 50.9, -179.5, 16.2 },
				rElbow = { 0, 0, 0 },
				rWrist = { -57.8, 0, -11.4 },
				lShoulder = { 85.4, -20.5, -31.5 },
				lElbow = { 33.4, 0, 0 },
				lWrist = { -0.4, 0, 0.4 },
				rHip = { 32.8, -23.5, -0.6 },
				lHip = { 20.4, 43.9, -13.8 },
				rKnee = { 23.8 },
				lKnee = { 14.3 },
				neck = { 15.7, -31, 0 },
			},
			ease = "out",
		},
		-- stands so: gone
		{
			t = 0.4,
			pose = {
				root = { -8, 14, 0, -0.07 },
				waist = { -5, 19, 0 },
				rShoulder = { 51.9, -179.5, 20.2 },
				rElbow = { 0, 0, 0 },
				rWrist = { -59.8, 0, -18.4 },
				lShoulder = { 82.9, -13.6, -25.9 },
				lElbow = { 25.8, 0, 0 },
				lWrist = { -0.7, 0, 0.1 },
				rHip = { 31.5, -24.3, -0.2 },
				lHip = { 20.1, 42.5, -14.5 },
				rKnee = { 23.6 },
				lKnee = { 14.7 },
				neck = { 11.9, -33.6, 0 },
			},
			ease = "inOut",
		},
		-- the arm falls, the mace swings back out
		{
			t = 0.48,
			pose = {
				root = { -3, 6, 0, -0.06 },
				waist = { -2, 6, 0 },
				rShoulder = { 22.4, -100.5, 17.9 },
				rElbow = { 5.9, 0, 0 },
				rWrist = { -40.8, 0, -4.1 },
				lShoulder = { 18.4, -4.7, -20.8 },
				lElbow = { 40, 0, 0 },
				lWrist = { 0.4, 0, 0.7 },
				rHip = { 27.3, -15.2, 2 },
				lHip = { 32.8, 18, -15.7 },
				rKnee = { 21.5 },
				lKnee = { 69.1 },
				neck = { 4.9, -12, 0 },
			},
			ease = "inOut",
		},
		-- stands
		{
			t = 0.58,
			pose = {
				root = { 0, 0, 0, -0.02 },
				waist = { 0, 0, 0 },
				rShoulder = { -4.5, -20.8, 4.5 },
				rElbow = { 30, 0, 0 },
				rWrist = { -17.6, 0, -3.5 },
				lShoulder = { -10.7, 3.9, -3.4 },
				lElbow = { 29.8, 0, 0 },
				lWrist = { 0.4, 0, 0.5 },
				rHip = { 31.7, -7.3, 1.4 },
				lHip = { 33.8, 5.7, -0.6 },
				rKnee = { 52.7 },
				lKnee = { 58.1 },
				neck = { 0, 0, 0 },
			},
			ease = "inOut",
		},
	},
	recover = 0.26,
	hit = 0.2,
	run = true,
}

return motion
