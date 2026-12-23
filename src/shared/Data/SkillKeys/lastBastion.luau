--!strict
-- Last Bastion v1b "dach" (animacje.lastBastion, R01): the Warrior builds a roof of steel. The weapon swings up over the right
-- shoulder (0.12), the left foot stamps into a low, wide squat and the blade slams down across the brow, hand high on the right, point a little lower
-- on the left, the left forearm braced behind it (hit 0.18). An unseen blow rocks him (0.42): the knees take it, the feet do not move, and he
-- shoves it back (0.60). Nothing gets through. With a shield the blade lies on its face.
-- One set of keys for every weapon. Solved by tools/anim/film/kin.py and bastion.py from v1b.spec.py.

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- the weapon starts up on the right, the weight goes back
		{
			t = 0.07,
			pose = {
				root = { 1, -5, -0.1, -0.08 },
				waist = { 1, -5, -0.2 },
				rShoulder = { 18.8, 14.7, 37.1 },
				rElbow = { 67.4, 0, 0 },
				rWrist = { -54.8, -15.3, -58 },
				lShoulder = { -33, -0.8, -19.3 },
				lElbow = { 95.7, 0, 0 },
				lWrist = { -7.5, 6.1, 14.2 },
				rHip = { 11, 4, 5.5 },
				lHip = { 15, 4, 0 },
				rKnee = { 39 },
				lKnee = { 34.8 },
				neck = { -2, 10, 0 },
			},
			ease = "linear",
		},
		-- high over the shoulder, the left foot up
		{
			t = 0.125,
			pose = {
				root = { 3.9, -10, -0.7, -0.1 },
				waist = { 3.8, -8, -1.2 },
				rShoulder = { 3.1, 92.6, 127.9 },
				rElbow = { 4.6, 0, 0 },
				rWrist = { -46.3, -0.3, -58 },
				lShoulder = { -16.2, 0.9, -61.1 },
				lElbow = { 109.9, 0, 0 },
				lWrist = { -11.3, 5.1, 56.4 },
				rHip = { -11.5, 8, 16 },
				lHip = { 52.5, 8, -17.5 },
				rKnee = { 14 },
				lKnee = { 86 },
				neck = { -8, 18, 0 },
			},
			ease = "out",
		},
		-- HIT: the roof slams shut, the left foot stamps
		{
			t = 0.18,
			pose = {
				root = { -7, -4, 0.5, -0.57 },
				waist = { -1, -2, 0.1 },
				rShoulder = { 53.1, 57.9, 130 },
				rElbow = { 78.7, 0, 0 },
				rWrist = { -14.9, 24.6, 14.5 },
				lShoulder = { 50.3, -0.9, -33.2 },
				lElbow = { 127.2, 0, 0 },
				lWrist = { -55.8, 45, 58 },
				rHip = { 24, 3.2, 23.8 },
				lHip = { 65.5, 3.2, -22.5 },
				rKnee = { 73.5 },
				lKnee = { 76.8 },
				neck = { 8, 6, 0 },
			},
			ease = "linear",
		},
		-- the stance bites
		{
			t = 0.24,
			pose = {
				root = { -9, -4, 0.6, -0.73 },
				waist = { -3, -2, 0.3 },
				rShoulder = { 55.4, 52.1, 130 },
				rElbow = { 81.1, 0, 0 },
				rWrist = { -12.2, 20.1, 26.2 },
				lShoulder = { 38.2, 6.5, -11.6 },
				lElbow = { 137.9, 0, 0 },
				lWrist = { -52.5, 45, 58 },
				rHip = { 31, 3.2, 28.8 },
				lHip = { 77, 3.2, -27.2 },
				rKnee = { 86.2 },
				lKnee = { 89.2 },
				neck = { 12, 6, 0 },
			},
			ease = "out",
		},
		-- ready for it
		{
			t = 0.38,
			pose = {
				root = { -7, -4, 0.5, -0.64 },
				waist = { -1, -2, 0.1 },
				rShoulder = { 45.4, 55.4, 130 },
				rElbow = { 70.4, 0, 0 },
				rWrist = { -12, 18.6, 27 },
				lShoulder = { 40.4, 9.9, 8 },
				lElbow = { 128.3, 0, 0 },
				lWrist = { -52.2, 45, 58 },
				rHip = { 26, 3.2, 25.8 },
				lHip = { 69.8, 3.2, -24.5 },
				rKnee = { 79 },
				lKnee = { 82.5 },
				neck = { 8, 6, 0 },
			},
			ease = "inOut",
		},
		-- an unseen blow: the knees take it, the feet stay
		{
			t = 0.44,
			pose = {
				root = { 5.9, -10.1, -1, -0.97 },
				waist = { 2.8, -10, -1 },
				rShoulder = { 3, 86.5, 129.3 },
				rElbow = { 11.2, 0, 0 },
				rWrist = { 8.6, -1.8, -3.4 },
				lShoulder = { 46.4, 38, 27.4 },
				lElbow = { 122.3, 0, 0 },
				lWrist = { -58, 45, 55.5 },
				rHip = { 23.8, 8, 40 },
				lHip = { 74.8, 8, -37.8 },
				rKnee = { 102.8 },
				lKnee = { 105.8 },
				neck = { -9, 20, 0 },
			},
			ease = "out",
		},
		-- it holds
		{
			t = 0.48,
			pose = {
				root = { 4.9, -10, -0.9, -0.99 },
				waist = { 2.8, -10, -1 },
				rShoulder = { 3.8, 85.9, 130 },
				rElbow = { 12.4, 0, 0 },
				rWrist = { 8.2, -1.9, -3.8 },
				lShoulder = { 50.4, 38, 22.2 },
				lElbow = { 120.6, 0, 0 },
				lWrist = { -58, 45, 57.6 },
				rHip = { 24.5, 8, 40 },
				lHip = { 77.2, 8, -39 },
				rKnee = { 103.5 },
				lKnee = { 107 },
				neck = { -8, 20, 0 },
			},
			ease = "linear",
		},
		-- and he shoves it back
		{
			t = 0.6,
			pose = {
				root = { -12, 0, 0, -0.44 },
				waist = { -3, 4, -0.2 },
				rShoulder = { 57.7, 47.9, 130 },
				rElbow = { 84.9, 0, 0 },
				rWrist = { -19.3, 32.8, 27 },
				lShoulder = { 52.3, -18.7, -21.8 },
				lElbow = { 92.1, 0, 0 },
				lWrist = { -21.6, 45, 58 },
				rHip = { 22.5, 0, 20.2 },
				lHip = { 63, 0, -19 },
				rKnee = { 60.2 },
				lKnee = { 63.5 },
				neck = { 15, -4, 0 },
			},
			ease = "inOut",
		},
		-- still standing
		{
			t = 0.76,
			pose = {
				root = { -8, -2, 0.3, -0.62 },
				waist = { -1, 0, 0 },
				rShoulder = { 53.2, 51.9, 130 },
				rElbow = { 81.7, 0, 0 },
				rWrist = { -17.2, 24.5, 7.7 },
				lShoulder = { 45, -9.1, -33.4 },
				lElbow = { 116.2, 0, 0 },
				lWrist = { -40.3, 45, 58 },
				rHip = { 25.8, 1.6, 25 },
				lHip = { 69.8, 1.6, -23.5 },
				rKnee = { 77.2 },
				lKnee = { 80.5 },
				neck = { 9, 2, 0 },
			},
			ease = "inOut",
		},
		-- the roof opens
		{
			t = 0.87,
			pose = {
				root = { -2, 0, 0, -0.2 },
				waist = { -1, -2, 0 },
				rShoulder = { 16.9, 16.1, 67.8 },
				rElbow = { 86.2, 0, 0 },
				rWrist = { -58, 22.7, -58 },
				lShoulder = { -41.4, 9.4, -30.6 },
				lElbow = { 123, 0, 0 },
				lWrist = { -8.6, 9.3, 18.2 },
				rHip = { -4, 0, 16 },
				lHip = { 47.8, 0, -11.2 },
				rKnee = { 23.2 },
				lKnee = { 70.5 },
				neck = { 3, 2, 0 },
			},
			ease = "inOut",
		},
		-- the feet close
		{
			t = 0.95,
			pose = {
				root = { 0, 0, 0, -0.05 },
				waist = { 0, -2, 0 },
				rShoulder = { 10.1, 9.6, 18.8 },
				rElbow = { 45.4, 0, 0 },
				rWrist = { -33.8, -4.4, -57.4 },
				lShoulder = { -35.3, -2.7, -5.4 },
				lElbow = { 72.6, 0, 0 },
				lWrist = { -0.2, 0.6, 4.2 },
				rHip = { 14.2, 0, 4 },
				lHip = { 12.2, 0, -0.8 },
				rKnee = { 49.8 },
				lKnee = { 22.2 },
				neck = { 0, 2, 0 },
			},
			ease = "linear",
		},
	},
	recover = 0.3,
	hit = 0.18,
	run = true,
}

return motion
