--!strict
-- Ice Barrier v1a (animacje.iceBarrier, R01): the wall of ice. 0.08: the weapon swings out to the right, the body coils
-- after it. 0.17: first hard angle: the weapon aslant before the chest, the right foot far back, the left one in the air, the
-- left hand reaching for the weapon; it stands there until 0.215,
-- then snaps. 0.28 (hit): slammed upright on the left, both hands braced on it, the left foot stamps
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
				rShoulder = { 26.8, 28.3, 54.4 },
				rElbow = { 76.4, 0, 0 },
				rWrist = { -60, 0, -59.9 },
				lShoulder = { 88.4, -87.1, -37 },
				lElbow = { 2.6, 0, 0 },
				rHip = { -14.8, -4.8, 15.5 },
				lHip = { 57, -4.8, -9.2 },
				rKnee = { 11.5 },
				lKnee = { 74.2 },
				neck = { -2, -12, 0 },
			},
			ease = "inOut",
		},
		-- and it stands there: the first stop
		{
			t = 0.215,
			pose = {
				root = { -0.5, 7, -0.5, -0.19 },
				waist = { 1, 7, 0 },
				rShoulder = { 29.3, 29.2, 55.8 },
				rElbow = { 75.5, 0, 0 },
				rWrist = { -59.6, 0, -59.7 },
				lShoulder = { 90.3, -11.8, 37.6 },
				lElbow = { 3.1, 0, 0 },
				rHip = { -11.2, -5.6, 16.5 },
				lHip = { 59, -5.6, -9.8 },
				rKnee = { 18.8 },
				lKnee = { 73.5 },
				neck = { -0.4, -14, 0 },
			},
			ease = "out",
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
				rShoulder = { 65.3, 91.8, 60.6 },
				rElbow = { 55.2, 0, 0 },
				rWrist = { -43.5, 0, -33.8 },
				lShoulder = { 115.5, 11.4, 43.9 },
				lElbow = { 33.9, 0, 0 },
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
				rShoulder = { 65.8, 81.3, 53.6 },
				rElbow = { 50.7, 0, 0 },
				rWrist = { -39.5, 0, -38.8 },
				lShoulder = { 114.5, 10.9, 43.9 },
				lElbow = { 25.4, 0, 0 },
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
						rShoulder = { 19.1, -65.1, -62.6 },
						rElbow = { 0.5, 0, 0 },
						rWrist = { -59.6, 0, 59.8 },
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
				-- and it stands there: the first stop
				{
					t = 0.215,
					pose = {
						root = { -0.5, 7, -0.5, -0.19 },
						waist = { 1, 7, 0 },
						rShoulder = { -19.7, -59.4, -69.8 },
						rElbow = { 65.1, 0, 0 },
						rWrist = { 59.9, 0, 52.9 },
						lShoulder = { 88.2, -88.1, -37 },
						lElbow = { 1.7, 0, 0 },
						rHip = { -11.2, -5.6, 16.5 },
						lHip = { 59, -5.6, -9.8 },
						rKnee = { 18.8 },
						lKnee = { 73.5 },
						neck = { -0.4, -14, 0 },
					},
					ease = "out",
				},
				-- HIT: slammed upright, both hands braced on it, the left foot stamps
				{
					t = 0.28,
					pose = {
						root = { -5, 18, -7, -0.52 },
						waist = { -9, 15, -4 },
						rShoulder = { -19.2, -47.9, -83.8 },
						rElbow = { 36.1, 0, 0 },
						rWrist = { 59.9, 0, 50.4 },
						lShoulder = { 104.7, -85.6, -36.5 },
						lElbow = { 11.7, 0, 0 },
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
						rShoulder = { -7.2, -39.4, -84.8 },
						rElbow = { 40.1, 0, 0 },
						rWrist = { 59.9, 0, 58.9 },
						lShoulder = { 100.7, -84.1, -34.5 },
						lElbow = { 24.2, 0, 0 },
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
						rShoulder = { -9.7, -45.9, -81.3 },
						rElbow = { 33.1, 0, 0 },
						rWrist = { 59.9, 0, 59.9 },
						lShoulder = { 98.2, -82.1, -34.5 },
						lElbow = { 21.7, 0, 0 },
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
						rShoulder = { -30.7, -72.9, -75.3 },
						rElbow = { 36.6, 0, 0 },
						rWrist = { 36.9, 0, 57.4 },
						lShoulder = { 25.9, -38.4, -32.1 },
						lElbow = { 78.9, 0, 0 },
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
						rShoulder = { 1, -88.1, -36.3 },
						rElbow = { 30.5, 0, 0 },
						rWrist = { -46.1, 0, 35.6 },
						lShoulder = { -17, 16.7, -0.9 },
						lElbow = { 54.6, 0, 0 },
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
