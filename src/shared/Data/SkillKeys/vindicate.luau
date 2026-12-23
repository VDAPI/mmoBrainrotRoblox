--!strict
-- Vindicate v1a "sztych sędziego" (animacje.vindicate, R01): the oath and the sentence. The shield stops a blow in front of the chest, the
-- sword's pommel comes down on its rim and the blade stands straight up at the sky while the body rises (0.15). Then the blade
-- falls level along the rim, both feet leave the ground and the whole man goes after it: at the hit (0.3) a long left lunge, the right shoulder thrown forward, the arm
-- straight, the point at the target's eyes over the shield. Held low behind the shield, drawn back over the rim.
-- Solved by tools/anim/film/kin.py and vindicate/sad.py from v1a.spec.py.

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- the shield stops a blow, the knees give
		{
			t = 0.07,
			pose = {
				root = { -4, 4, -0.3, -0.16 },
				waist = { -6, 2, -0.6 },
				rShoulder = { 7.9, 5.3, 8 },
				rElbow = { 124.8, 0, 0 },
				rWrist = { -57, -21.7, -32.2 },
				lShoulder = { 50.7, -79.2, -42 },
				lElbow = { 0, 0, 0 },
				lWrist = { -24.2, -36.5, 36.3 },
				rHip = { 25.7, -12.1, 4.7 },
				lHip = { 28.6, 6.5, 1.2 },
				rKnee = { 67.9 },
				lKnee = { 46.7 },
				neck = { 10, -6, 0 },
			},
			ease = "out",
		},
		-- the oath: the pommel on the rim, the blade at the sky
		{
			t = 0.15,
			pose = {
				root = { 0, 6, 0, -0.08 },
				waist = { 2.9, 8, 0.7 },
				rShoulder = { 89.1, 26.5, -2.1 },
				rElbow = { 58.4, 0, 0 },
				rWrist = { -57, -7.5, -16.1 },
				lShoulder = { 32.3, -97.7, -48 },
				lElbow = { 0, 0, 0 },
				lWrist = { -21.6, -24.2, 51.5 },
				rHip = { 3.5, -30.2, 9 },
				lHip = { 18.2, 4.1, 0.4 },
				rKnee = { 31.1 },
				lKnee = { 32.9 },
				neck = { -3, -14, 0 },
			},
			ease = "out",
		},
		-- the weight goes back, the left foot leaves
		{
			t = 0.2,
			pose = {
				root = { 1, 2, 0, -0.14 },
				waist = { 4, 6, 0.6 },
				rShoulder = { 81.8, -93, -127.1 },
				rElbow = { 42.6, 0, 0 },
				rWrist = { -57, -19, -10.5 },
				lShoulder = { 20.1, -103.6, -51.9 },
				lElbow = { 0, 0, 0 },
				lWrist = { -22.4, -6.3, 50.5 },
				rHip = { 8.5, -25.4, 9.5 },
				lHip = { 50.2, 8.4, 0.5 },
				rKnee = { 43 },
				lKnee = { 73.7 },
				neck = { -5, -8, 0 },
			},
			ease = "linear",
		},
		-- both feet leave, the blade falls level over the rim
		{
			t = 0.255,
			pose = {
				root = { -5, 6, -0.5, -0.12 },
				waist = { 0.9, 16, 0.4 },
				rShoulder = { 11, -78.4, -126.8 },
				rElbow = { 0, 0, 0 },
				rWrist = { -57, -14.4, 40.1 },
				lShoulder = { 10.8, -113.5, -54.4 },
				lElbow = { 0, 0, 0 },
				lWrist = { -14.3, -4.3, 49.4 },
				rHip = { -3, -24.3, 15.7 },
				lHip = { 56.6, 9.2, 6.6 },
				rKnee = { 52.9 },
				lKnee = { 45 },
				neck = { 4, -22, 0 },
			},
			ease = "linear",
		},
		-- HIT: the lunge, the point at the eyes
		{
			t = 0.3,
			pose = {
				root = { -8.6, 16.2, -2.5, -0.32 },
				waist = { -2, 31, -2.2 },
				rShoulder = { 15.6, -82.7, -114.3 },
				rElbow = { 26.2, 0, 0 },
				rWrist = { -57, -31.5, -57 },
				lShoulder = { 3.4, -120, -54.8 },
				lElbow = { 2.5, 0, 0 },
				lWrist = { 1.1, -3.3, 44.8 },
				rHip = { -33.2, -43.6, 22 },
				lHip = { 53.4, -2.3, 5 },
				rKnee = { 2.6 },
				lKnee = { 32.9 },
				neck = { 12, -47, 0 },
			},
			ease = "linear",
		},
		-- driven through
		{
			t = 0.36,
			pose = {
				root = { -11.4, 18.4, -3.8, -0.5 },
				waist = { -3.2, 32.1, -3.8 },
				rShoulder = { 16.5, -76.7, -122.1 },
				rElbow = { 36, 0, 0 },
				rWrist = { -57, -27.4, -30 },
				lShoulder = { 4.5, -120, -56.6 },
				lElbow = { 1, 0, 0 },
				lWrist = { 6, -4.3, 41.9 },
				rHip = { -20, -42.7, 22.2 },
				lHip = { 70.2, 1.6, 10.7 },
				rKnee = { 32.6 },
				lKnee = { 55.6 },
				neck = { 17, -50, 0 },
			},
			ease = "out",
		},
		-- held behind the rim
		{
			t = 0.47,
			pose = {
				root = { -10.6, 16.3, -3.1, -0.4 },
				waist = { -0.7, 32, -0.7 },
				rShoulder = { 36.2, -74.3, -105.5 },
				rElbow = { 48.8, 0, 0 },
				rWrist = { -57, -57, -36.4 },
				lShoulder = { 3.2, -120, -54.7 },
				lElbow = { 3.3, 0, 0 },
				lWrist = { 1.3, -3.6, 44.8 },
				rHip = { -26, -41.7, 21.3 },
				lHip = { 62.2, 0, 7.3 },
				rKnee = { 17.4 },
				lKnee = { 44.9 },
				neck = { 12, -48, 0 },
			},
			ease = "inOut",
		},
		-- drawn back over the shield, the front foot leaves
		{
			t = 0.57,
			pose = {
				root = { -4, 6, -0.4, -0.31 },
				waist = { -1.9, 10, -0.6 },
				rShoulder = { 25.8, 6.3, -17.9 },
				rElbow = { 85.6, 0, 0 },
				rWrist = { -57, -57, -57 },
				lShoulder = { 34.9, -73.8, -38.6 },
				lElbow = { 0, 0, 0 },
				lWrist = { -23.1, -15.9, 31.8 },
				rHip = { -36.8, -33.7, 23.1 },
				lHip = { 66.2, 9.4, 6.1 },
				rKnee = { 2.6 },
				lKnee = { 80.4 },
				neck = { 6, -16, 0 },
			},
			ease = "linear",
		},
		-- back to the guard
		{
			t = 0.67,
			pose = {
				root = { 0, 0, 0, -0.05 },
				waist = { 0, 0, 0 },
				rShoulder = { 10.3, 8.6, 17.5 },
				rElbow = { 39.9, 0, 0 },
				rWrist = { -25.8, -17.2, -45.8 },
				lShoulder = { 7.4, -6.8, -4.1 },
				lElbow = { 0, 0, 0 },
				lWrist = { -6.7, 1.5, 2.7 },
				rHip = { 7, -9.8, 6.9 },
				lHip = { 13.8, 10.1, 0.2 },
				rKnee = { 51.1 },
				lKnee = { 26.1 },
				neck = { 0, 0, 0 },
			},
			ease = "linear",
		},
	},
	recover = 0.28,
	hit = 0.3,
	trail = { from = 0.2, to = 0.42 },
	run = true,
}

return motion
