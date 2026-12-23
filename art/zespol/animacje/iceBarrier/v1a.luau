--!strict
-- Ice Barrier v1a (animacje.iceBarrier, R01): the wall of ice. 0.08: the weapon swings out to the right, the body coils
-- after it. 0.17: first hard angle: the weapon aslant before the chest, the right foot far back, the left one in the air, the
-- left hand reaching for the weapon. 0.28 (hit): slammed upright on the left, both hands braced on it, the left foot stamps
-- into a lunge, the body leans in from the right. 0.345: the knees take the blow, the weapon stands still. 0.50: holds.
-- 0.63-0.75: the left hand lets go, the feet step in one after the other.
-- Main keys = wand (FORWARD mount: upright beside the face, the left hand on its middle); variant staff (UPRIGHT mount: its
-- butt on the ground). `run`: on the move the arms and the waist play it alone. No `smooth`: ice moves in stops.
-- Arms by bariera.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions.

return {
	keys = {
		-- the weapon swung out to the right, the body coils after it
		{
			t = 0.08,
			pose = {
				root = { 2, -20, 0, -0.1 },
				waist = { 4, -16, 0 },
				rShoulder = { 43.5, -7.5, -12.7 },
				rElbow = { 49.3, 0, 0 },
				rWrist = { -48, 0, -19.9 },
				lShoulder = { -61.4, 20.5, 5.7 },
				lElbow = { 129.6, 0, 0 },
				rHip = { 11.8, 16, 5.5 },
				lHip = { 23, 16, -2.8 },
				rKnee = { 35.8 },
				lKnee = { 53 },
				neck = { -5.1, 36.2, 0 },
			},
			ease = "out",
		},
		-- first hard angle: aslant before the chest, the left hand comes for it, the left foot in the air
		{
			t = 0.17,
			pose = {
				root = { 0, 6, 0, -0.15 },
				waist = { 2, 6, 0 },
				rShoulder = { 28.9, 31.4, 55.6 },
				rElbow = { 72.9, 0, 0 },
				rWrist = { -59.9, 0, -59.5 },
				lShoulder = { 88, -25.5, 23.8 },
				lElbow = { 4.2, 0, 0 },
				rHip = { -14.8, -4.8, 15.5 },
				lHip = { 57, -4.8, -9.2 },
				rKnee = { 11.5 },
				lKnee = { 74.2 },
				neck = { -2, -12, 0 },
			},
			ease = "inOut",
		},
		-- driven down
		{
			t = 0.24,
			pose = {
				root = { -3, 14, -4, -0.36 },
				waist = { -6, 12, -2 },
				rShoulder = { 62, 59.9, 47.3 },
				rElbow = { 57.5, 0, 0 },
				rWrist = { -50, 0, -35.5 },
				lShoulder = { 115.2, 10.5, 47.1 },
				lElbow = { 8.9, 0, 0 },
				rHip = { 1.8, -11.2, 21.5 },
				lHip = { 53.2, -11.2, -8.5 },
				rKnee = { 45.8 },
				lKnee = { 45.8 },
				neck = { 10.1, -25.8, 0 },
			},
			ease = "linear",
		},
		-- HIT: slammed upright, both hands braced on it, the left foot stamps
		{
			t = 0.28,
			pose = {
				root = { -5, 18, -7, -0.52 },
				waist = { -9, 15, -4 },
				rShoulder = { 66.3, 76.3, 50.6 },
				rElbow = { 48.7, 0, 0 },
				rWrist = { -34, 0, -29.3 },
				lShoulder = { 116.7, 11.7, 45.1 },
				lElbow = { 19.8, 0, 0 },
				rHip = { 9.8, -14.4, 27 },
				lHip = { 62.8, -14.4, -8 },
				rKnee = { 62.2 },
				lKnee = { 54 },
				neck = { 16.6, -32.4, 0 },
			},
			ease = "linear",
		},
		-- the blow taken: the body sinks in behind it
		{
			t = 0.345,
			pose = {
				root = { -7, 19, -8, -0.63 },
				waist = { -12, 15, -4 },
				rShoulder = { 64.3, 89.8, 58.6 },
				rElbow = { 58.7, 0, 0 },
				rWrist = { -46, 0, -30.3 },
				lShoulder = { 115, 9.4, 42.9 },
				lElbow = { 34.4, 0, 0 },
				rHip = { 15.5, -15.2, 30.2 },
				lHip = { 72.2, -15.2, -9 },
				rKnee = { 72.5 },
				lKnee = { 64.8 },
				neck = { 21.4, -33.6, 0 },
			},
			ease = "out",
		},
		-- stands like a wall
		{
			t = 0.5,
			pose = {
				root = { -5, 18, -7, -0.57 },
				waist = { -9, 15, -4 },
				rShoulder = { 65.8, 81.3, 53.1 },
				rElbow = { 51.2, 0, 0 },
				rWrist = { -40, 0, -35.8 },
				lShoulder = { 111, 8.9, 42.9 },
				lElbow = { 28.4, 0, 0 },
				rHip = { 11.8, -14.4, 28.2 },
				lHip = { 66, -14.4, -8.5 },
				rKnee = { 67.5 },
				lKnee = { 59 },
				neck = { 16.6, -32.4, 0 },
			},
		},
		-- the left hand lets go, rises
		{
			t = 0.63,
			pose = {
				root = { -4, 6, -1, -0.35 },
				waist = { -5, 4, 0 },
				rShoulder = { 19.2, 17.6, 7.9 },
				rElbow = { 78.3, 0, 0 },
				rWrist = { -39.4, 0, -59.1 },
				lShoulder = { 13.2, -18.5, -1.2 },
				lElbow = { 93.1, 0, 0 },
				rHip = { 19.5, -4.8, 16.8 },
				lHip = { 51.2, -4.8, -12 },
				rKnee = { 73.8 },
				lKnee = { 43.2 },
				neck = { 9, -10, 0 },
			},
		},
		-- stands
		{
			t = 0.75,
			pose = {
				root = { 0, 0, 0, -0.06 },
				waist = { -1, 0, 0 },
				rShoulder = { 1.5, -1.6, 5.9 },
				rElbow = { 44.3, 0, 0 },
				rWrist = { -29.5, 0, -25.5 },
				lShoulder = { -17, 16.2, -0.9 },
				lElbow = { 55.1, 0, 0 },
				rHip = { 15.2, 0, 0.8 },
				lHip = { 31.2, 0, -4 },
				rKnee = { 31.2 },
				lKnee = { 47.8 },
				neck = { 1, 0, 0 },
			},
		},
	},
	recover = 0.33,
	hit = 0.28,
	run = true,
	variants = {
		{
			weapon = "staff",
			keys = {
				-- the weapon swung out to the right, the body coils after it
				{
					t = 0.08,
					pose = {
						root = { 2, -20, 0, -0.1 },
						waist = { 4, -16, 0 },
						rShoulder = { 22.1, -73.1, -60.6 },
						rElbow = { 0.5, 0, 0 },
						rWrist = { -59.6, 0, 51.8 },
						lShoulder = { -61.4, 20.5, 5.7 },
						lElbow = { 129.6, 0, 0 },
						rHip = { 11.8, 16, 5.5 },
						lHip = { 23, 16, -2.8 },
						rKnee = { 35.8 },
						lKnee = { 53 },
						neck = { -5.1, 36.2, 0 },
					},
					ease = "out",
				},
				-- first hard angle: aslant before the chest, the left hand comes for it, the left foot in the air
				{
					t = 0.17,
					pose = {
						root = { 0, 6, 0, -0.15 },
						waist = { 2, 6, 0 },
						rShoulder = { -17.2, -55.9, -64.8 },
						rElbow = { 65.1, 0, 0 },
						rWrist = { 59.4, 0, 58.4 },
						lShoulder = { 83.2, -89.1, -37 },
						lElbow = { 4.7, 0, 0 },
						rHip = { -14.8, -4.8, 15.5 },
						lHip = { 57, -4.8, -9.2 },
						rKnee = { 11.5 },
						lKnee = { 74.2 },
						neck = { -2, -12, 0 },
					},
					ease = "inOut",
				},
				-- driven down
				{
					t = 0.24,
					pose = {
						root = { -3, 14, -4, -0.36 },
						waist = { -6, 12, -2 },
						rShoulder = { -12.2, -54.4, -75.8 },
						rElbow = { 38.6, 0, 0 },
						rWrist = { 59.9, 0, 59.9 },
						lShoulder = { 98.7, -84.1, -37 },
						lElbow = { 7.2, 0, 0 },
						rHip = { 1.8, -11.2, 21.5 },
						lHip = { 53.2, -11.2, -8.5 },
						rKnee = { 45.8 },
						lKnee = { 45.8 },
						neck = { 10.1, -25.8, 0 },
					},
					ease = "linear",
				},
				-- HIT: slammed upright, both hands braced on it, the left foot stamps
				{
					t = 0.28,
					pose = {
						root = { -5, 18, -7, -0.52 },
						waist = { -9, 15, -4 },
						rShoulder = { -8.7, -51.9, -79.8 },
						rElbow = { 26.1, 0, 0 },
						rWrist = { 59.9, 0, 59.9 },
						lShoulder = { 99.5, -84, -36.3 },
						lElbow = { 17.9, 0, 0 },
						rHip = { 9.8, -14.4, 27 },
						lHip = { 62.8, -14.4, -8 },
						rKnee = { 62.2 },
						lKnee = { 54 },
						neck = { 16.6, -32.4, 0 },
					},
					ease = "linear",
				},
				-- the blow taken: the body sinks in behind it
				{
					t = 0.345,
					pose = {
						root = { -7, 19, -8, -0.63 },
						waist = { -12, 15, -4 },
						rShoulder = { -5.7, -41.9, -83.8 },
						rElbow = { 36.1, 0, 0 },
						rWrist = { 59.9, 0, 59.9 },
						lShoulder = { 96, -80.5, -32.3 },
						lElbow = { 29.4, 0, 0 },
						rHip = { 15.5, -15.2, 30.2 },
						lHip = { 72.2, -15.2, -9 },
						rKnee = { 72.5 },
						lKnee = { 64.8 },
						neck = { 21.4, -33.6, 0 },
					},
					ease = "out",
				},
				-- stands like a wall
				{
					t = 0.5,
					pose = {
						root = { -5, 18, -7, -0.57 },
						waist = { -9, 15, -4 },
						rShoulder = { -9.2, -47.9, -80.3 },
						rElbow = { 29.6, 0, 0 },
						rWrist = { 59.9, 0, 59.9 },
						lShoulder = { 89.5, -78, -32.3 },
						lElbow = { 31.9, 0, 0 },
						rHip = { 11.8, -14.4, 28.2 },
						lHip = { 66, -14.4, -8.5 },
						rKnee = { 67.5 },
						lKnee = { 59 },
						neck = { 16.6, -32.4, 0 },
					},
				},
				-- the left hand lets go, rises
				{
					t = 0.63,
					pose = {
						root = { -4, 6, -1, -0.35 },
						waist = { -5, 4, 0 },
						rShoulder = { -25.7, -62.4, -69.8 },
						rElbow = { 28.1, 0, 0 },
						rWrist = { 34.9, 0, 54.4 },
						lShoulder = { 23.1, -38.1, -33.4 },
						lElbow = { 81.7, 0, 0 },
						rHip = { 19.5, -4.8, 16.8 },
						lHip = { 51.2, -4.8, -12 },
						rKnee = { 73.8 },
						lKnee = { 43.2 },
						neck = { 9, -10, 0 },
					},
				},
				-- stands
				{
					t = 0.75,
					pose = {
						root = { 0, 0, 0, -0.06 },
						waist = { -1, 0, 0 },
						rShoulder = { -24.2, -89.9, -43.3 },
						rElbow = { 33.6, 0, 0 },
						rWrist = { 2.9, 0, 45.4 },
						lShoulder = { -21.1, -26.9, -15.8 },
						lElbow = { 52.4, 0, 0 },
						rHip = { 15.2, 0, 0.8 },
						lHip = { 31.2, 0, -4 },
						rKnee = { 31.2 },
						lKnee = { 47.8 },
						neck = { 1, 0, 0 },
					},
				},
			},
		},
	},
}
