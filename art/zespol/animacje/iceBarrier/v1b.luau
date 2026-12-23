--!strict
-- Ice Barrier v1b (animacje.iceBarrier, R01): the roof of ice. 0.08: the weapon tips over into the left hand, the feet
-- part. 0.165: first hard angle: a level beam low before the thighs, deep in a straddle square to the player's camera. 0.28
-- (hit): the legs drive it up before the brow, the trunk leans back under it, the face turned up to it. 0.345: the blow from
-- above: the knees give, the beam stays up. 0.50: pushes back. 0.63-0.75: the left hand lets go, the feet step in one after
-- the other. The arms cannot reach over the crown, so the lean back is what lifts the beam off the face.
-- Main keys = wand (FORWARD mount: aslant, the left fist and the wand's head high and out to the left, clear of the head from
-- behind); variant staff (UPRIGHT mount: level, its long end out to the right). `run`: on the move the arms and the waist play
-- it alone. No `smooth`: ice moves in stops. Arms by bariera.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in
-- Data/SkillMotions.

return {
	keys = {
		-- the weapon tips over to the left hand, a step out
		{
			t = 0.08,
			pose = {
				root = { -3, 0, 0, -0.25 },
				waist = { -6, 0, 0 },
				rShoulder = { -12, 31, 30 },
				rElbow = { 78, 0, 0 },
				rWrist = { -35, 0, 46 },
				lShoulder = { -0.1, -9.8, 9.5 },
				lElbow = { 89.1, 0, 0 },
				rHip = { 30.2, 0, 13.8 },
				lHip = { 34.8, 0, -6.2 },
				rKnee = { 70.5 },
				lKnee = { 58.2 },
				neck = { 9, 0, 0 },
			},
			ease = "out",
		},
		-- first hard angle: a level beam low before the thighs, deep in the knees
		{
			t = 0.165,
			pose = {
				root = { -10, -18, 0, -0.75 },
				waist = { -22, -4, 0 },
				rShoulder = { -8, 54, 78.5 },
				rElbow = { 90.5, 0, 0 },
				rWrist = { -53.5, 0, -60 },
				lShoulder = { 2.9, -22.3, -2 },
				lElbow = { 95.1, 0, 0 },
				rHip = { 51.2, 14.4, 39.5 },
				lHip = { 68.8, 14.4, -32 },
				rKnee = { 92.2 },
				lKnee = { 92.5 },
				neck = { 21.9, 23.6, 0 },
			},
			ease = "out",
		},
		-- lifted from the legs
		{
			t = 0.225,
			pose = {
				root = { -4, -22, 3, -0.45 },
				waist = { -8, -4, 3 },
				rShoulder = { 21, 55.5, 99 },
				rElbow = { 92.5, 0, 0 },
				rWrist = { -56.5, 0, -60 },
				lShoulder = { 56.3, -32.5, -6.2 },
				lElbow = { 84.5, 0, 0 },
				rHip = { 32, 17.6, 22.8 },
				lHip = { 49, 17.6, -27.8 },
				rKnee = { 66.2 },
				lKnee = { 69.8 },
				neck = { 13.3, 25.8, 0 },
			},
			ease = "linear",
		},
		-- HIT: driven up over the brow, the legs behind it
		{
			t = 0.28,
			pose = {
				root = { 5, -24, 4, -0.12 },
				waist = { 17, -4, 5 },
				rShoulder = { 0, 127, 129.5 },
				rElbow = { 13.5, 0, 0 },
				rWrist = { -50.5, 0, 19.5 },
				lShoulder = { 139.2, -33.6, -6.1 },
				lElbow = { 19.6, 0, 0 },
				rHip = { -1.2, 19.2, 12.2 },
				lHip = { 12, 19.2, -23.8 },
				rKnee = { 14 },
				lKnee = { 19.5 },
				neck = { 0.9, 6.3, -11.5 },
			},
			ease = "linear",
		},
		-- the blow from above taken: elbows and knees give
		{
			t = 0.345,
			pose = {
				root = { 5, -24, 4, -0.57 },
				waist = { 17, -4, 5 },
				rShoulder = { -0.5, 127, 129.5 },
				rElbow = { 13.5, 0, 0 },
				rWrist = { -51, 0, 24.5 },
				lShoulder = { 140.7, -34.1, -6.1 },
				lElbow = { 18.1, 0, 0 },
				rHip = { 29.2, 19.2, 21.8 },
				lHip = { 49, 19.2, -37.8 },
				rKnee = { 77 },
				lKnee = { 80.2 },
				neck = { 2.9, 5.9, -11.5 },
			},
			ease = "out",
		},
		-- and pushes back under the roof
		{
			t = 0.5,
			pose = {
				root = { 5, -23, 4, -0.46 },
				waist = { 17, -4, 5 },
				rShoulder = { -0.5, 127, 129.5 },
				rElbow = { 13.5, 0, 0 },
				rWrist = { -51, 0, 18.5 },
				lShoulder = { 142.2, -33.1, -6.1 },
				lElbow = { 14.6, 0, 0 },
				rHip = { 23.8, 18.4, 18.8 },
				lHip = { 42, 18.4, -33 },
				rKnee = { 66.5 },
				lKnee = { 70.5 },
				neck = { 0.9, 6.3, -11.5 },
			},
		},
		-- the left hand lets go, the weapon comes down
		{
			t = 0.63,
			pose = {
				root = { -2, -9, 0, -0.3 },
				waist = { -3, 0, 0 },
				rShoulder = { 13, 65, 69.5 },
				rElbow = { 56, 0, 0 },
				rWrist = { -60, 0, 60 },
				lShoulder = { 27.7, -9.4, -9.7 },
				lElbow = { 90.3, 0, 0 },
				rHip = { 35.2, 7.2, 13.5 },
				lHip = { 38, 7.2, -20 },
				rKnee = { 78.8 },
				lKnee = { 51.2 },
				neck = { 4.9, 9, 0 },
			},
		},
		-- stands
		{
			t = 0.75,
			pose = {
				root = { 0, 0, 0, -0.05 },
				waist = { -1, 0, 0 },
				rShoulder = { 4.5, -0.8, 4.1 },
				rElbow = { 43.3, 0, 0 },
				rWrist = { -37.2, 0, 6.6 },
				lShoulder = { -18.3, 6.7, -4.5 },
				lElbow = { 55.5, 0, 0 },
				rHip = { 14.8, 0, 0.8 },
				lHip = { 28, 0, -5.8 },
				rKnee = { 30.2 },
				lKnee = { 47.5 },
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
				-- the weapon tips over to the left hand, a step out
				{
					t = 0.08,
					pose = {
						root = { -3, 0, 0, -0.25 },
						waist = { -6, 0, 0 },
						rShoulder = { 33.1, -87.1, -50.6 },
						rElbow = { 0.5, 0, 0 },
						rWrist = { -59.6, 0, 55.8 },
						lShoulder = { -8.5, -16.4, 2 },
						lElbow = { 96.6, 0, 0 },
						rHip = { 30.2, 0, 13.8 },
						lHip = { 34.8, 0, -6.2 },
						rKnee = { 70.5 },
						lKnee = { 58.2 },
						neck = { 9, 0, 0 },
					},
					ease = "out",
				},
				-- first hard angle: a level beam low before the thighs, deep in the knees
				{
					t = 0.165,
					pose = {
						root = { -10, -18, 0, -0.75 },
						waist = { -22, -4, 0 },
						rShoulder = { 16.5, 0, 18 },
						rElbow = { 77, 0, 0 },
						rWrist = { -60, 0, 60 },
						lShoulder = { 24.8, -81.3, -31.9 },
						lElbow = { 69.2, 0, 0 },
						rHip = { 51.2, 14.4, 39.5 },
						lHip = { 68.8, 14.4, -32 },
						rKnee = { 92.2 },
						lKnee = { 92.5 },
						neck = { 21.9, 23.6, 0 },
					},
					ease = "out",
				},
				-- lifted from the legs
				{
					t = 0.225,
					pose = {
						root = { -4, -22, 3, -0.45 },
						waist = { -8, -4, 3 },
						rShoulder = { 44, -18, 3 },
						rElbow = { 94.5, 0, 0 },
						rWrist = { -60, 0, 60 },
						lShoulder = { 34.3, -57, -17.2 },
						lElbow = { 102, 0, 0 },
						rHip = { 32, 17.6, 22.8 },
						lHip = { 49, 17.6, -27.8 },
						rKnee = { 66.2 },
						lKnee = { 69.8 },
						neck = { 13.3, 25.8, 0 },
					},
					ease = "linear",
				},
				-- HIT: driven up over the brow, the legs behind it
				{
					t = 0.28,
					pose = {
						root = { 5, -24, 4, -0.12 },
						waist = { 17, -4, 5 },
						rShoulder = { 132, -24.5, 0.5 },
						rElbow = { 0, 0, 0 },
						rWrist = { -60, 0, 60 },
						lShoulder = { 129.5, 21.9, 40.4 },
						lElbow = { 35.5, 0, 0 },
						rHip = { -1.2, 19.2, 12.2 },
						lHip = { 12, 19.2, -23.8 },
						rKnee = { 14 },
						lKnee = { 19.5 },
						neck = { 0.9, 6.3, -11.5 },
					},
					ease = "linear",
				},
				-- the blow from above taken: elbows and knees give
				{
					t = 0.345,
					pose = {
						root = { 5, -24, 4, -0.57 },
						waist = { 17, -4, 5 },
						rShoulder = { 132.5, -24.5, 0.5 },
						rElbow = { 1, 0, 0 },
						rWrist = { -60, 0, 60 },
						lShoulder = { 131.5, 23.4, 40.4 },
						lElbow = { 35, 0, 0 },
						rHip = { 29.2, 19.2, 21.8 },
						lHip = { 49, 19.2, -37.8 },
						rKnee = { 77 },
						lKnee = { 80.2 },
						neck = { 2.9, 5.9, -11.5 },
					},
					ease = "out",
				},
				-- and pushes back under the roof
				{
					t = 0.5,
					pose = {
						root = { 5, -23, 4, -0.46 },
						waist = { 17, -4, 5 },
						rShoulder = { 130.5, -24.5, 1.5 },
						rElbow = { 3, 0, 0 },
						rWrist = { -60, 0, 60 },
						lShoulder = { 134.5, 22.9, 40.4 },
						lElbow = { 30, 0, 0 },
						rHip = { 23.8, 18.4, 18.8 },
						lHip = { 42, 18.4, -33 },
						rKnee = { 66.5 },
						lKnee = { 70.5 },
						neck = { 0.9, 6.3, -11.5 },
					},
				},
				-- the left hand lets go, the weapon comes down
				{
					t = 0.63,
					pose = {
						root = { -2, -9, 0, -0.3 },
						waist = { -3, 0, 0 },
						rShoulder = { 74, -43.5, -36 },
						rElbow = { 0, 0, 0 },
						rWrist = { -60, 0, 60 },
						lShoulder = { 24.5, 7.4, 22.4 },
						lElbow = { 93, 0, 0 },
						rHip = { 35.2, 7.2, 13.5 },
						lHip = { 38, 7.2, -20 },
						rKnee = { 78.8 },
						lKnee = { 51.2 },
						neck = { 4.9, 9, 0 },
					},
				},
				-- stands
				{
					t = 0.75,
					pose = {
						root = { 0, 0, 0, -0.05 },
						waist = { -1, 0, 0 },
						rShoulder = { 38.2, -45.8, -11.8 },
						rElbow = { 0.6, 0, 0 },
						rWrist = { -47, 0, 1 },
						lShoulder = { -18.3, 6.7, -4.5 },
						lElbow = { 55.5, 0, 0 },
						rHip = { 14.8, 0, 0.8 },
						lHip = { 28, 0, -5.8 },
						rKnee = { 30.2 },
						lKnee = { 47.5 },
						neck = { 1, 0, 0 },
					},
				},
			},
		},
	},
}
