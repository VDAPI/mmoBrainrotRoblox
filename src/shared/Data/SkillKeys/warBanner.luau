--!strict
-- War Banner v1b "przysięga" (animacje.warBanner, R01): an oath by the banner. The right arm swings the shaft (the sword, point up)
-- out to the right and round in one wide arc over the head (0.30), plants it upright beside him and he drops on the left knee, the
-- fist with the shield on the heart (hit 0.40). The head bows (0.47-0.58), then the face rises to the cloth and the shield opens high to the left,
-- its crest to the allies (0.70); he gets up along the shaft (0.82).
-- The shaft stands 1.45 studs to the right and 0.6 ahead. Solved by tools/anim/film/kin.py and drzewce.py from v1b.spec.py.

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- the pole swings out to the right, low, the weight goes with it
		{
			t = 0.12,
			pose = {
				root = { -4, -8, 0.6, -0.24 },
				waist = { -3.8, -12, 1.4 },
				rShoulder = { 13.7, -43.8, -15.2 },
				rElbow = { 49.4, 0, 0 },
				rWrist = { -53.3, 0, 39.6 },
				lShoulder = { -58.7, 14.1, -45.8 },
				lElbow = { 128, 0, 0 },
				lWrist = { -55, 6.4, 10.2 },
				rHip = { 56.5, 8.1, 7.7 },
				lHip = { 55.6, 13.5, -0.7 },
				rKnee = { 84.5 },
				lKnee = { 87.6 },
				neck = { 8, 20, 0 },
			},
			ease = "linear",
		},
		-- round and up in one wide arc
		{
			t = 0.21,
			pose = {
				root = { 0, -6, 0, -0.08 },
				waist = { 0, -8, 0 },
				rShoulder = { 51.9, -90, -52.1 },
				rElbow = { 47.6, 0, 0 },
				rWrist = { -60, 0, 60 },
				lShoulder = { -31.3, -19.6, -50.5 },
				lElbow = { 100.5, 0, 0 },
				lWrist = { -55, 17.4, 24.8 },
				rHip = { 40.5, 4.8, 7.4 },
				lHip = { 39.6, 11.4, -0.9 },
				rKnee = { 66.8 },
				lKnee = { 69 },
				neck = { 0, 14, 0 },
			},
			ease = "linear",
		},
		-- upright, as high as the arm goes
		{
			t = 0.3,
			pose = {
				root = { 3, -4, -0.2, 0.04 },
				waist = { 3, -6, -0.5 },
				rShoulder = { 88.9, -71, -67.1 },
				rElbow = { 52.9, 0, 0 },
				rWrist = { -57.3, 0, 60 },
				lShoulder = { -12.6, -29.7, -44.1 },
				lElbow = { 95.3, 0, 0 },
				lWrist = { -50, 16.2, 35.8 },
				rHip = { 54.9, 10.2, 14.3 },
				lHip = { 19.1, 6.6, -8.9 },
				rKnee = { 71.2 },
				lKnee = { 71.3 },
				neck = { 12.1, 0.3, 0 },
			},
			ease = "out",
		},
		-- HIT: planted, down on the left knee beside it, the fist on the heart
		{
			t = 0.4,
			pose = {
				root = { -3, -4, 0.2, -0.98 },
				waist = { -6.9, -4.1, 1 },
				rShoulder = { 7, -19.8, -3.8 },
				rElbow = { 121.5, 0, 0 },
				rWrist = { -31.4, 0, 60 },
				lShoulder = { 8.7, -42.7, -22 },
				lElbow = { 114.5, 0, 0 },
				lWrist = { -33.4, 11.9, 23.4 },
				rHip = { 92.6, -6.6, 30.3 },
				lHip = { -3.5, -30, -16.3 },
				rKnee = { 88.7 },
				lKnee = { 101.9 },
				neck = { 10, 8, 0 },
			},
			ease = "in",
		},
		-- the weight sinks, the head bows
		{
			t = 0.47,
			pose = {
				root = { -3, -4, 0.2, -1 },
				waist = { -13.9, -4.2, 2 },
				rShoulder = { 6.3, -24.3, -8.1 },
				rElbow = { 129.7, 0, 0 },
				rWrist = { -33.3, 0, 60 },
				lShoulder = { 10.8, -43.8, -27.5 },
				lElbow = { 113.4, 0, 0 },
				lWrist = { -30.2, 11.6, 23 },
				rHip = { 92.6, -7.4, 29.3 },
				lHip = { -3.9, -29.9, -16.9 },
				rKnee = { 89.6 },
				lKnee = { 102.3 },
				neck = { -15, 8, 0 },
			},
			ease = "out",
		},
		-- the oath
		{
			t = 0.58,
			pose = {
				root = { -3, -4, 0.2, -0.99 },
				waist = { -12.9, -4.2, 1.8 },
				rShoulder = { 5.9, -23.6, -7.4 },
				rElbow = { 128.4, 0, 0 },
				rWrist = { -32.2, 0, 60 },
				lShoulder = { 9.2, -44, -26.4 },
				lElbow = { 114.7, 0, 0 },
				lWrist = { -30.6, 11.3, 22.3 },
				rHip = { 92.6, -8, 28.5 },
				lHip = { -3.7, -29.9, -16.6 },
				rKnee = { 89.4 },
				lKnee = { 102.3 },
				neck = { -18, 8, 0 },
			},
			ease = "inOut",
		},
		-- the head rises to the banner, the shield opens for the allies
		{
			t = 0.7,
			pose = {
				root = { 0, -4, 0, -0.98 },
				waist = { 4, 2, -0.1 },
				rShoulder = { 5.9, -20, 2.2 },
				rElbow = { 110.9, 0, 0 },
				rWrist = { -32.3, 0, 60 },
				lShoulder = { -11.5, 23.4, -127.8 },
				lElbow = { 75.2, 0, 0 },
				lWrist = { -55, 55, 55 },
				rHip = { 89.9, -8.8, 28.5 },
				lHip = { -6.1, -30.5, -14.2 },
				rKnee = { 88.8 },
				lKnee = { 101.7 },
				neck = { 20.5, -25.2, 0 },
			},
			ease = "inOut",
		},
		-- up
		{
			t = 0.82,
			pose = {
				root = { -6, -2, 0.2, -0.5 },
				waist = { -4, -2, 0.3 },
				rShoulder = { 11.3, -23.9, -12.9 },
				rElbow = { 130.2, 0, 0 },
				rWrist = { -55.1, 0, 60 },
				lShoulder = { -28.9, 68.2, -78.9 },
				lElbow = { 129.1, 0, 0 },
				lWrist = { -55, 27.2, 34.7 },
				rHip = { 68.1, -33.1, 3.4 },
				lHip = { 31.9, 5.2, -5.4 },
				rKnee = { 55.8 },
				lKnee = { 98.3 },
				neck = { 10, 4, 0 },
			},
			ease = "inOut",
		},
		-- back to the guard, the feet close
		{
			t = 0.92,
			pose = {
				root = { 0, 0, 0, -0.1 },
				waist = { 0, 0, 0 },
				rShoulder = { 36.4, -11, -8.6 },
				rElbow = { 0.2, 0, 0 },
				rWrist = { -6.7, 0, 60 },
				lShoulder = { -21.1, -1.2, -4.6 },
				lElbow = { 48.6, 0, 0 },
				lWrist = { -26.8, 0.9, 3.7 },
				rHip = { 41.8, -3.6, 3.9 },
				lHip = { 41.5, 5.5, -0.8 },
				rKnee = { 64.1 },
				lKnee = { 70.2 },
				neck = { 0, 0, 0 },
			},
			ease = "inOut",
		},
	},
	recover = 0.28,
	hit = 0.4,
	lock = true,
}

return motion
