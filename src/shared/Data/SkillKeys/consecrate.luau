--!strict
-- Consecrate v1b "the seal": the right knee comes up with the mace raised like a banner, then the foot stamps the seal at
-- the hit while the mace head strikes the ground beside it and the left palm presses the light down. The back stays upright;
-- the eyes go down to the seal; a shorter stamp comes with the second wave (0.75 s).

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- gather: weight on the left leg, mace rising at the side, left palm up
		{
			t = 0.08,
			pose = {
				root = { 2, -3, 0, -0.12 },
				waist = { 2, -6, 0 },
				rShoulder = { 30, -42, -17.5 },
				rElbow = { 74, 0, 0 },
				rWrist = { -60, 0, -1.5 },
				lShoulder = { -21, -4, -37 },
				lElbow = { 106, 0, 0 },
				lWrist = { -20, 0, 0 },
				rHip = { 44, 2.4, 2.5 },
				lHip = { 16.8, 2.4, -0.2 },
				rKnee = { 74.5 },
				lKnee = { 40 },
				neck = { -4, 9, 0 },
			},
			ease = "out",
		},
		-- windup: tall on one leg, right knee high, mace up like a banner, left palm gathers the light
		{
			t = 0.17,
			pose = {
				root = { 4, -4, 0, 0 },
				waist = { 8, -6, 0 },
				rShoulder = { 110.5, -28, 10 },
				rElbow = { 21.5, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 17, 0.5, -34 },
				lElbow = { 78, 0, 0 },
				lWrist = { 30, 0, 0 },
				rHip = { 94.8, 3.2, 11.2 },
				lHip = { 2, 3.2, -0.2 },
				rKnee = { 107.5 },
				lKnee = { 13.8 },
				neck = { -11.9, 10.2, 0 },
			},
			ease = "inOut",
		},
		-- HIT: the foot stamps, the mace head strikes the ground beside it, left palm presses down
		{
			t = 0.25,
			pose = {
				root = { -3, -8, 0, -0.42 },
				waist = { -7, -8, -8 },
				rShoulder = { 11.5, -90, -30.5 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { -28, 3, -37 },
				lElbow = { 36, 0, 0 },
				lWrist = { 55, 0, 0 },
				rHip = { 56.2, 6.4, 13 },
				lHip = { 38.5, 6.4, 0.2 },
				rKnee = { 47.2 },
				lKnee = { 77.2 },
				neck = { -7.4, 14.8, 0 },
			},
			ease = "in",
		},
		-- settle: the weight sinks into the front leg
		{
			t = 0.32,
			pose = {
				root = { -4, -8, 0, -0.56 },
				waist = { -9, -8, -6 },
				rShoulder = { 10.5, -90, -32.5 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { -31, 8, -40.5 },
				lElbow = { 38, 0, 0 },
				lWrist = { 58, 0, 0 },
				rHip = { 66.5, 6.4, 14.8 },
				lHip = { 45.2, 6.4, 0.2 },
				rKnee = { 61 },
				lKnee = { 89.8 },
				neck = { -5, 15.1, 0 },
			},
			ease = "snap",
		},
		-- the foot and the mace head lift for the second wave
		{
			t = 0.58,
			pose = {
				root = { 1, -7, 0, -0.24 },
				waist = { 0, -8, -3 },
				rShoulder = { 20.5, -89.5, -30.5 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -59.5 },
				lShoulder = { -22, 47, -64.5 },
				lElbow = { 94, 0, 0 },
				lWrist = { 30, 0, 0 },
				rHip = { 73.2, 5.6, 15.5 },
				lHip = { 25.8, 5.6, -0.2 },
				rKnee = { 78 },
				lKnee = { 58.2 },
				neck = { -9.8, 14.5, 0 },
			},
			ease = "inOut",
		},
		-- second wave: a shorter stamp, mace and palm press again
		{
			t = 0.75,
			pose = {
				root = { -4, -8, 0, -0.5 },
				waist = { -8, -8, -7 },
				rShoulder = { 11, -90, -32 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { -18.5, 3, -33.5 },
				lElbow = { 19, 0, 0 },
				lWrist = { 58, 0, 0 },
				rHip = { 63, 6.4, 14 },
				lHip = { 43, 6.4, 0.2 },
				rKnee = { 56 },
				lKnee = { 84.8 },
				neck = { -5.2, 15.1, 0 },
			},
			ease = "in",
		},
		-- the foot lifts off the seal
		{
			t = 0.9,
			pose = {
				root = { -1, -3, 0, -0.18 },
				waist = { -3, -4, -2 },
				rShoulder = { 32.5, -48.5, -12.5 },
				rElbow = { 7.5, 0, 0 },
				rWrist = { -60, 0, -1.5 },
				lShoulder = { -24, 8, -12.5 },
				lElbow = { 52.5, 0, 0 },
				lWrist = { 20, 0, 0 },
				rHip = { 50, 2.4, 8.5 },
				lHip = { 25, 2.4, 0 },
				rKnee = { 69 },
				lKnee = { 50.8 },
				neck = { 3.7, 7.2, 0 },
			},
			ease = "inOut",
		},
		-- stance
		{
			t = 1.02,
			pose = {
				root = { 0, 0, 0, -0.05 },
				waist = { -1, 0, 0 },
				rShoulder = { 14, -10, 6 },
				rElbow = { 45, 0, 0 },
				rWrist = { -30, 0, 0 },
				lShoulder = { -17, 5.5, 0 },
				lElbow = { 37.5, 0, 0 },
				lWrist = { 4, 0, 0 },
				rHip = { 14.8, 0, 0 },
				lHip = { 14.8, 0, 0 },
				rKnee = { 30.2 },
				lKnee = { 30.2 },
				neck = { 1, 0, 0 },
			},
			ease = "inOut",
		},
	},
	recover = 0.3,
	hit = 0.25,
	trail = { from = 0.12, to = 0.3 },
	run = true,
}

return motion
