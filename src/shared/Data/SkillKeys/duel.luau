--!strict
-- Duel v1b "ty, tutaj!" (animacje.duel, R01): the brawler's challenge. The weapon is slung onto the right shoulder, the left foot
-- stamps half a step ahead and the straight left arm points at the enemy, all at the hit (0.22), the chin up. Then the arm
-- is lashed down twice at the ground between the two: here, in this circle. The weapon rests on the shoulder all the time.
-- One set of keys for every weapon; the left arm also carries a shield clear of the body.
-- Solved by tools/anim/film/kin.py and charge/taran.py from v1b.spec.py.

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- the weapon swings up at the right side
		{
			t = 0.07,
			pose = {
				root = { 0, 4, 0, -0.04 },
				waist = { 0, 2, 0 },
				rShoulder = { -14.7, -25.6, 2.5 },
				rElbow = { 102.4, 0, 0 },
				rWrist = { -12.4, 0, 1.7 },
				lShoulder = { -20, -0.1, -4 },
				lElbow = { 71.2, 0, 0 },
				lWrist = { -1, 0, 5.8 },
				rHip = { 12.5, -3.2, 3.5 },
				lHip = { 12, -3.2, 0 },
				rKnee = { 35.5 },
				lKnee = { 23.2 },
				neck = { 0, -6, 0 },
			},
			ease = "linear",
		},
		-- over the shoulder, the left fist drawn to the chest
		{
			t = 0.14,
			pose = {
				root = { 3.9, 10, 0.7, -0.02 },
				waist = { 1.9, 8, 0.6 },
				rShoulder = { -22.3, -19.6, -7.6 },
				rElbow = { 134.3, 0, 0 },
				rWrist = { -11.3, 0, 1.7 },
				lShoulder = { 18.6, -16.3, 1.1 },
				lElbow = { 75.9, 0, 0 },
				lWrist = { -7.3, 0, 21.1 },
				rHip = { -6.8, -8, 4.5 },
				lHip = { 47.2, -8, -2.5 },
				rKnee = { 13.5 },
				lKnee = { 70.8 },
				neck = { -6, -18, 0 },
			},
			ease = "linear",
		},
		-- HIT: YOU. The foot stamps, the arm points, the weapon lands on the shoulder
		{
			t = 0.22,
			pose = {
				root = { 2.9, -14, -0.7, -0.14 },
				waist = { 0, -12, 0 },
				rShoulder = { 39.9, -0.1, -40.1 },
				rElbow = { 45.5, 0, 0 },
				rWrist = { 45.7, 0, -15.1 },
				lShoulder = { 85.6, 15.2, -10.3 },
				lElbow = { 0, 0, 0 },
				lWrist = { -5, 0, -0.4 },
				rHip = { 12, 11.2, 6.2 },
				lHip = { 28, 11.2, -4.5 },
				rKnee = { 41.5 },
				lKnee = { 27.8 },
				neck = { -3, 26, 0 },
			},
			ease = "linear",
		},
		-- settles
		{
			t = 0.27,
			pose = {
				root = { 3.8, -16, -1.1, -0.17 },
				waist = { 0.9, -14, -0.5 },
				rShoulder = { 49.2, -11.3, -49.9 },
				rElbow = { 24, 0, 0 },
				rWrist = { 51.2, 0, -15.2 },
				lShoulder = { 84.8, 17.5, -13.3 },
				lElbow = { 0, 0, 0 },
				lWrist = { -5.1, 0, 0.9 },
				rHip = { 14.5, 12.8, 6.8 },
				lHip = { 28, 12.8, -4.8 },
				rKnee = { 48 },
				lKnee = { 30.5 },
				neck = { -5, 30, 0 },
			},
			ease = "out",
		},
		-- holds the enemy, the chin up
		{
			t = 0.4,
			pose = {
				root = { 4.8, -16.1, -1.4, -0.12 },
				waist = { 2.6, -14, -1.5 },
				rShoulder = { 51.6, -18.8, -54.2 },
				rElbow = { 9.5, 0, 0 },
				rWrist = { 57.7, 0, -14.4 },
				lShoulder = { 82.2, 13.8, -16.8 },
				lElbow = { 0, 0, 0 },
				lWrist = { -2.5, 0, 0.7 },
				rHip = { 10.2, 12.8, 6.5 },
				lHip = { 22.5, 12.8, -4.5 },
				rKnee = { 41 },
				lKnee = { 22 },
				neck = { -2, 30, 0 },
			},
			ease = "inOut",
		},
		-- HERE: the arm lashed down at the ground between them
		{
			t = 0.5,
			pose = {
				root = { -3.9, -14, 1, -0.26 },
				waist = { -7.9, -14.3, 4.3 },
				rShoulder = { 32, 22, -31.3 },
				rElbow = { 90.9, 0, 0 },
				rWrist = { 30.2, 0, -14.2 },
				lShoulder = { -3, 38.7, -1.8 },
				lElbow = { 91.4, 0, 0 },
				lWrist = { -7.4, 0, 10.6 },
				rHip = { 26.2, 11.2, 6.5 },
				lHip = { 46.5, 11.2, -5.5 },
				rKnee = { 57 },
				lKnee = { 48.8 },
				neck = { 13, 28, 0 },
			},
			ease = "in",
		},
		-- the arm lifts high again
		{
			t = 0.57,
			pose = {
				root = { 0, -14, 0, -0.16 },
				waist = { -1.8, -14, 0.9 },
				rShoulder = { 36.2, 6, -39.3 },
				rElbow = { 59.3, 0, 0 },
				rWrist = { 41.2, 0, -16.3 },
				lShoulder = { 45.6, 34.3, 1.4 },
				lElbow = { 59.8, 0, 0 },
				lWrist = { -3.6, 0, 5.3 },
				rHip = { 16, 11.2, 6.2 },
				lHip = { 33.5, 11.2, -4.8 },
				rKnee = { 43.8 },
				lKnee = { 32.5 },
				neck = { 2, 28, 0 },
			},
			ease = "inOut",
		},
		-- HERE, once more
		{
			t = 0.64,
			pose = {
				root = { -3.9, -14, 1, -0.27 },
				waist = { -7.9, -14.3, 4.3 },
				rShoulder = { 32.6, 22.2, -30.9 },
				rElbow = { 91.2, 0, 0 },
				rWrist = { 29.6, 0, -13.9 },
				lShoulder = { -4, 38.5, -2.2 },
				lElbow = { 90.3, 0, 0 },
				lWrist = { -7.3, 0, 10.4 },
				rHip = { 27.5, 11.2, 6.8 },
				lHip = { 47.5, 11.2, -5.5 },
				rKnee = { 59.5 },
				lKnee = { 50.5 },
				neck = { 13, 28, 0 },
			},
			ease = "in",
		},
		-- the weapon lifts off the shoulder
		{
			t = 0.74,
			pose = {
				root = { 0, -6, 0, -0.1 },
				waist = { -2, -2, 0.3 },
				rShoulder = { 13.2, -8.1, 2.4 },
				rElbow = { 104.3, 0, 0 },
				rWrist = { -35.1, 0, 0.4 },
				lShoulder = { -9, 7.9, 0 },
				lElbow = { 61.3, 0, 0 },
				lWrist = { 0, 0, -0.1 },
				rHip = { 10, 4.8, 5.5 },
				lHip = { 37.8, 4.8, -2.5 },
				rKnee = { 34 },
				lKnee = { 56 },
				neck = { 2, 8, 0 },
			},
			ease = "inOut",
		},
		-- down before him
		{
			t = 0.82,
			pose = {
				root = { 0, -2, 0, -0.04 },
				waist = { -1, -1, 0.1 },
				rShoulder = { 3.1, -0.7, 4.6 },
				rElbow = { 64.1, 0, 0 },
				rWrist = { -26, 0, 0 },
				lShoulder = { -19.4, 5.7, -2.9 },
				lElbow = { 53.9, 0, 0 },
				lWrist = { -0.5, 0, 3.2 },
				rHip = { 17, 1.6, 2.8 },
				lHip = { 12.8, 1.6, 0 },
				rKnee = { 42.5 },
				lKnee = { 27 },
				neck = { 1, 3, 0 },
			},
			ease = "inOut",
		},
	},
	recover = 0.3,
	hit = 0.22,
	run = true,
}

return motion
