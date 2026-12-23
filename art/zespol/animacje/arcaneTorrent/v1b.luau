--!strict
-- Arcane Torrent v1b (animacje.arcaneTorrent, R01): the spyglass, the beam sighted along the weapon at the eye. 0.10: the
-- weapon upright before the face, the left foot goes back. 0.19: it tips over the left shoulder. 0.25 (hit): the weapon
-- snaps level into the line of the eye, the body narrow, side on, the right shoulder to the target. The loop (0.25-0.95):
-- the beam bends the mage back like a bow (0.36, the head of the weapon 4 degrees up), he is caught by the back leg (0.50),
-- presses it down again (0.63), a small shiver (0.85). Then the weapon rises off the line and the left foot steps in.
-- Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount). The right hand leads; the left holds the staff over its shoulder, or braces the wand arm at the elbow.
-- The `move` variants (5B, the mage walks under the beam) have no root and no legs: only the waist and the arms play.
-- The channel may cut the loop at any point and jump to its end, so the poses at 0.50 and 0.75 are close to the loop's end.
-- Arms by strumien.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions.

return {
	keys = {
		-- gather: the weapon swept up before the face, the left foot goes back
		{
			t = 0.1,
			pose = {
				root = { 2, 18, 0, 0.02 },
				waist = { 4, 14, 0 },
				rShoulder = { 0.5, 3, -16 },
				rElbow = { 117.5, 0, 0 },
				rWrist = { -53.5, 0, -8.5 },
				lShoulder = { 27.5, -38, 3.5 },
				lElbow = { 52, 0, 0 },
				rHip = { -0.2, -14.4, 0.8 },
				lHip = { 13.5, -14.4, -8.2 },
				rKnee = { 9.8 },
				lKnee = { 51 },
				neck = { -5.3, -32.1, 0 },
			},
			ease = "out",
		},
		-- tips over the left shoulder into the line of the target
		{
			t = 0.19,
			pose = {
				root = { 0, 30, 2, -0.1 },
				waist = { 2, 24, 0 },
				rShoulder = { 22.1, -31.3, -80 },
				rElbow = { 81.3, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 31, -72.5, -24.5 },
				lElbow = { 82, 0, 0 },
				rHip = { 34.5, -24, 6 },
				lHip = { 0, -24, -14 },
				rKnee = { 51.5 },
				lKnee = { 23.2 },
				neck = { -2.2, -54, 0 },
			},
			ease = "in",
		},
		-- HIT: the beam breaks out along the line of the eye
		{
			t = 0.25,
			pose = {
				root = { 0, 38, 7, -0.24 },
				waist = { 2, 31, 4 },
				rShoulder = { -3.4, -40.3, -108.5 },
				rElbow = { 92.8, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 89.6, -46.9, 16.8 },
				lElbow = { 0.5, 0, 0 },
				rHip = { 27.2, -30.4, 10 },
				lHip = { 13, -30.4, -22.2 },
				rKnee = { 34.8 },
				lKnee = { 52.2 },
				neck = { -8.8, -68.8, 0 },
			},
			ease = "in",
		},
		-- the beam shoves the shoulders back, the head of the weapon kicks up
		{
			t = 0.36,
			pose = {
				root = { 1, 41, 14, -0.38 },
				waist = { 4, 34, 9 },
				rShoulder = { -2.9, -46.3, -120.5 },
				rElbow = { 97.3, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 91.6, -48.9, 20.8 },
				lElbow = { 3.5, 0, 0 },
				rHip = { 28.5, -32.8, 6.2 },
				lHip = { 19, -32.8, -33.5 },
				rKnee = { 47.8 },
				lKnee = { 71.5 },
				neck = { -19.6, -70, 0 },
			},
		},
		-- caught
		{
			t = 0.5,
			pose = {
				root = { 0, 38, 8, -0.26 },
				waist = { 2, 31, 5 },
				rShoulder = { -3.4, -40.8, -110.5 },
				rElbow = { 92.8, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 90.1, -47.9, 16.8 },
				lElbow = { 0.5, 0, 0 },
				rHip = { 27.8, -30.4, 9.2 },
				lHip = { 14, -30.4, -23.8 },
				rKnee = { 36.8 },
				lKnee = { 55.2 },
				neck = { -10.3, -68.6, 0 },
			},
		},
		-- pressed back onto the line
		{
			t = 0.63,
			pose = {
				root = { -1, 35, 2, -0.17 },
				waist = { 0, 29, 0 },
				rShoulder = { 0.1, -40.3, -103 },
				rElbow = { 84.8, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 88.1, -45.4, 16.8 },
				lElbow = { 0.5, 0, 0 },
				rHip = { 24, -28, 12.8 },
				lHip = { 8.2, -28, -16 },
				rKnee = { 20 },
				lKnee = { 36.8 },
				neck = { -0.3, -64, 0 },
			},
		},
		-- held
		{
			t = 0.75,
			pose = {
				root = { 0, 37, 6, -0.22 },
				waist = { 1, 31, 3 },
				rShoulder = { -2.9, -44.3, -106.5 },
				rElbow = { 86.8, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 89.1, -45.9, 16.8 },
				lElbow = { 0.5, 0, 0 },
				rHip = { 26.5, -29.6, 10.5 },
				lHip = { 11.8, -29.6, -20.8 },
				rKnee = { 31.8 },
				lKnee = { 49 },
				neck = { -6.8, -67.8, 0 },
			},
		},
		-- a shiver
		{
			t = 0.85,
			pose = {
				root = { 0, 39, 8, -0.26 },
				waist = { 2, 32, 5 },
				rShoulder = { -1.9, -41.3, -110.5 },
				rElbow = { 94.8, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 90.1, -48.4, 16.8 },
				lElbow = { 1, 0, 0 },
				rHip = { 27.8, -31.2, 9.5 },
				lHip = { 14.8, -31.2, -24 },
				rKnee = { 37.2 },
				lKnee = { 56.2 },
				neck = { -10.4, -70, 0 },
			},
		},
		-- the loop closes
		{
			t = 0.95,
			pose = {
				root = { 0, 38, 7, -0.24 },
				waist = { 2, 31, 4 },
				rShoulder = { -3.4, -40.3, -108.5 },
				rElbow = { 92.8, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 89.6, -46.9, 16.8 },
				lElbow = { 0.5, 0, 0 },
				rHip = { 27.2, -30.4, 10 },
				lHip = { 13, -30.4, -22.2 },
				rKnee = { 34.8 },
				lKnee = { 52.2 },
				neck = { -8.8, -68.8, 0 },
			},
		},
		-- the beam dies: the weapon rises off the line
		{
			t = 1.08,
			pose = {
				root = { 1, 24, 2, -0.12 },
				waist = { 2, 18, 0 },
				rShoulder = { 24.1, -28.8, -56.5 },
				rElbow = { 75.3, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 74.6, -44.4, 16.8 },
				lElbow = { 0, 0, 0 },
				rHip = { 16, -19.2, 11.5 },
				lHip = { -2.5, -19.2, -13.2 },
				rKnee = { 3 },
				lKnee = { 22.8 },
				neck = { -3.2, -42, 0 },
			},
		},
		-- the left foot steps in
		{
			t = 1.2,
			pose = {
				root = { 0, 12, 0, -0.08 },
				waist = { 0, 6, 0 },
				rShoulder = { 5.6, -11.9, -13.9 },
				rElbow = { 76.7, 0, 0 },
				rWrist = { -52, 0, -43.9 },
				lShoulder = { 16.6, -25.4, 0.3 },
				lElbow = { 52, 0, 0 },
				rHip = { 20, -9.6, 11.5 },
				lHip = { 25.8, -9.6, -5 },
				rKnee = { 3 },
				lKnee = { 62 },
				neck = { 0, -18, 0 },
			},
		},
		-- stands
		{
			t = 1.33,
			pose = {
				root = { 0, 0, 0, -0.03 },
				waist = { -1, 0, 0 },
				rShoulder = { -0.5, 0, 0 },
				rElbow = { 54.5, 0, 0 },
				rWrist = { -40.5, 0, -1.5 },
				lShoulder = { -12, -6, 0.5 },
				lElbow = { 46, 0, 0 },
				rHip = { 22.8, 0, 1.2 },
				lHip = { 8, 0, 0 },
				rKnee = { 37.2 },
				lKnee = { 16.5 },
				neck = { 1, 0, 0 },
			},
		},
	},
	recover = 0.3,
	hit = 0.25,
	loop = { from = 0.25, to = 0.95 },
	lock = true,
	smooth = true,
	variants = {
		{
			weapon = "staff",
			move = true,
			keys = {
				-- gather: the weapon swept up before the face, the left foot goes back
				{
					t = 0.1,
					pose = {
						waist = { 4, 18.2, 0 },
						rShoulder = { 55, 21.5, -2 },
						rElbow = { 0, 0, 0 },
						rWrist = { -60, 0, -8.5 },
						lShoulder = { 20, -24.5, 12 },
						lElbow = { 62.5, 0, 0 },
						neck = { -3.8, -18.2, 0 },
					},
					ease = "out",
				},
				-- tips over the left shoulder into the line of the target
				{
					t = 0.19,
					pose = {
						waist = { 2, 31.2, 0 },
						rShoulder = { 100.1, 72.5, 11.2 },
						rElbow = { 3.8, 0, 0 },
						rWrist = { -59.6, 0, -60 },
						lShoulder = { 24.5, -122.5, 20 },
						lElbow = { 118.5, 0, 0 },
						neck = { -1.7, -31.2, 0 },
					},
					ease = "in",
				},
				-- HIT: the beam breaks out along the line of the eye
				{
					t = 0.25,
					pose = {
						waist = { 2, 34, 4 },
						rShoulder = { 58.1, 85, 54.2 },
						rElbow = { 66.5, 0, 0 },
						rWrist = { 59.8, 0, -55.7 },
						lShoulder = { 56.5, -75.5, -100 },
						lElbow = { 140, 0, 0 },
						neck = { -3.9, -33.9, 0 },
					},
					ease = "in",
				},
				-- the beam shoves the shoulders back, the head of the weapon kicks up
				{
					t = 0.36,
					pose = {
						waist = { 4, 34, 9 },
						rShoulder = { 58.1, 89.5, 55.2 },
						rElbow = { 68.5, 0, 0 },
						rWrist = { 55.3, 0, -55.7 },
						lShoulder = { 56.5, -87.5, -100 },
						lElbow = { 140, 0, 0 },
						neck = { -8.3, -33.3, 0 },
					},
				},
				-- caught
				{
					t = 0.5,
					pose = {
						waist = { 2, 34, 5 },
						rShoulder = { 58.1, 86, 54.2 },
						rElbow = { 66.5, 0, 0 },
						rWrist = { 59.3, 0, -55.7 },
						lShoulder = { 56.5, -80, -100.5 },
						lElbow = { 140, 0, 0 },
						neck = { -4.4, -33.8, 0 },
					},
				},
				-- pressed back onto the line
				{
					t = 0.63,
					pose = {
						waist = { 0, 34, 0 },
						rShoulder = { 58.1, 88.5, 59.2 },
						rElbow = { 66, 0, 0 },
						rWrist = { 59.8, 0, -55.7 },
						lShoulder = { 56.5, -75, -100.5 },
						lElbow = { 140, 0, 0 },
						neck = { 0, -34, 0 },
					},
				},
				-- held
				{
					t = 0.75,
					pose = {
						waist = { 1, 34, 3 },
						rShoulder = { 58.1, 88, 57.7 },
						rElbow = { 66, 0, 0 },
						rWrist = { 59.8, 0, -55.7 },
						lShoulder = { 56.5, -76, -100 },
						lElbow = { 140, 0, 0 },
						neck = { -2.5, -33.9, 0 },
					},
				},
				-- a shiver
				{
					t = 0.85,
					pose = {
						waist = { 2, 34, 5 },
						rShoulder = { 58.1, 87.5, 56.2 },
						rElbow = { 66.5, 0, 0 },
						rWrist = { 59.3, 0, -55.7 },
						lShoulder = { 56.5, -78.5, -100 },
						lElbow = { 140, 0, 0 },
						neck = { -4.4, -33.8, 0 },
					},
				},
				-- the loop closes
				{
					t = 0.95,
					pose = {
						waist = { 2, 34, 4 },
						rShoulder = { 58.1, 85, 54.2 },
						rElbow = { 66.5, 0, 0 },
						rWrist = { 59.8, 0, -55.7 },
						lShoulder = { 56.5, -75.5, -100 },
						lElbow = { 140, 0, 0 },
						neck = { -3.9, -33.9, 0 },
					},
				},
				-- the beam dies: the weapon rises off the line
				{
					t = 1.08,
					pose = {
						waist = { 2, 23.4, 0 },
						rShoulder = { 74.3, 96.3, 46.2 },
						rElbow = { 0.6, 0, 0 },
						rWrist = { -60, 0, -60 },
						lShoulder = { -33.9, -99.5, -60.4 },
						lElbow = { 88.4, 0, 0 },
						neck = { -1.8, -23.4, 0 },
					},
				},
				-- the left foot steps in
				{
					t = 1.2,
					pose = {
						waist = { 0, 7.8, 0 },
						rShoulder = { 16.8, 72.3, 49.2 },
						rElbow = { 27.5, 0, 0 },
						rWrist = { -60, 0, -60 },
						lShoulder = { -47.4, -75.5, -63.9 },
						lElbow = { 82.4, 0, 0 },
						neck = { 0, -7.8, 0 },
					},
				},
				-- stands
				{
					t = 1.33,
					pose = {
						waist = { -1, 0, 0 },
						rShoulder = { -4.5, 3.5, 1.5 },
						rElbow = { 57, 0, 0 },
						rWrist = { -59, 0, -2 },
						lShoulder = { -10, -6, 0.5 },
						lElbow = { 42.5, 0, 0 },
						neck = { 1, 0, 0 },
					},
				},
			},
		},
		{
			weapon = "staff",
			keys = {
				-- gather: the weapon swept up before the face, the left foot goes back
				{
					t = 0.1,
					pose = {
						root = { 2, 18, 0, 0.02 },
						waist = { 4, 14, 0 },
						rShoulder = { -18.5, 46.5, 49 },
						rElbow = { 93.5, 0, 0 },
						rWrist = { -60, 0, -60 },
						lShoulder = { 25.6, -35.6, 5.9 },
						lElbow = { 54, 0, 0 },
						rHip = { -0.2, -14.4, 0.8 },
						lHip = { 13.5, -14.4, -8.2 },
						rKnee = { 9.8 },
						lKnee = { 51 },
						neck = { -5.3, -32.1, 0 },
					},
					ease = "out",
				},
				-- tips over the left shoulder into the line of the target
				{
					t = 0.19,
					pose = {
						root = { 0, 30, 2, -0.1 },
						waist = { 2, 24, 0 },
						rShoulder = { 32.3, 72.6, 67.2 },
						rElbow = { 72, 0, 0 },
						rWrist = { 59.9, 0, -58.2 },
						lShoulder = { -21, -45.5, -19 },
						lElbow = { 126, 0, 0 },
						rHip = { 34.5, -24, 6 },
						lHip = { 0, -24, -14 },
						rKnee = { 51.5 },
						lKnee = { 23.2 },
						neck = { -2.2, -54, 0 },
					},
					ease = "in",
				},
				-- HIT: the beam breaks out along the line of the eye
				{
					t = 0.25,
					pose = {
						root = { 0, 38, 7, -0.24 },
						waist = { 2, 31, 4 },
						rShoulder = { 39.3, 41.1, 55.2 },
						rElbow = { 88, 0, 0 },
						rWrist = { 59.9, 0, -34.7 },
						lShoulder = { 44.6, -63.1, -32.1 },
						lElbow = { 105, 0, 0 },
						rHip = { 27.2, -30.4, 10 },
						lHip = { 13, -30.4, -22.2 },
						rKnee = { 34.8 },
						lKnee = { 52.2 },
						neck = { -8.8, -68.8, 0 },
					},
					ease = "in",
				},
				-- the beam shoves the shoulders back, the head of the weapon kicks up
				{
					t = 0.36,
					pose = {
						root = { 1, 41, 14, -0.38 },
						waist = { 4, 34, 9 },
						rShoulder = { 49.8, 30.6, 47.7 },
						rElbow = { 87, 0, 0 },
						rWrist = { 59.9, 0, -40.2 },
						lShoulder = { 62.1, -70.6, -31.6 },
						lElbow = { 85.5, 0, 0 },
						rHip = { 28.5, -32.8, 6.2 },
						lHip = { 19, -32.8, -33.5 },
						rKnee = { 47.8 },
						lKnee = { 71.5 },
						neck = { -19.6, -70, 0 },
					},
				},
				-- caught
				{
					t = 0.5,
					pose = {
						root = { 0, 38, 8, -0.26 },
						waist = { 2, 31, 5 },
						rShoulder = { 43.8, 38.6, 48.7 },
						rElbow = { 87.5, 0, 0 },
						rWrist = { 59.9, 0, -39.7 },
						lShoulder = { 51.1, -67.1, -33.1 },
						lElbow = { 99.5, 0, 0 },
						rHip = { 27.8, -30.4, 9.2 },
						lHip = { 14, -30.4, -23.8 },
						rKnee = { 36.8 },
						lKnee = { 55.2 },
						neck = { -10.3, -68.6, 0 },
					},
				},
				-- pressed back onto the line
				{
					t = 0.63,
					pose = {
						root = { -1, 35, 2, -0.17 },
						waist = { 0, 29, 0 },
						rShoulder = { 41.8, 53.6, 57.7 },
						rElbow = { 80.5, 0, 0 },
						rWrist = { 59.9, 0, -39.7 },
						lShoulder = { 36.6, -55.6, -33.1 },
						lElbow = { 116.5, 0, 0 },
						rHip = { 24, -28, 12.8 },
						lHip = { 8.2, -28, -16 },
						rKnee = { 20 },
						lKnee = { 36.8 },
						neck = { -0.3, -64, 0 },
					},
				},
				-- held
				{
					t = 0.75,
					pose = {
						root = { 0, 37, 6, -0.22 },
						waist = { 1, 31, 3 },
						rShoulder = { 42.3, 48.6, 57.7 },
						rElbow = { 82, 0, 0 },
						rWrist = { 59.9, 0, -38.2 },
						lShoulder = { 39.1, -56.6, -33.6 },
						lElbow = { 111.5, 0, 0 },
						rHip = { 26.5, -29.6, 10.5 },
						lHip = { 11.8, -29.6, -20.8 },
						rKnee = { 31.8 },
						lKnee = { 49 },
						neck = { -6.8, -67.8, 0 },
					},
				},
				-- a shiver
				{
					t = 0.85,
					pose = {
						root = { 0, 39, 8, -0.26 },
						waist = { 2, 32, 5 },
						rShoulder = { 41.8, 40.1, 55.7 },
						rElbow = { 88, 0, 0 },
						rWrist = { 59.9, 0, -35.2 },
						lShoulder = { 46.6, -63.6, -32.1 },
						lElbow = { 103.5, 0, 0 },
						rHip = { 27.8, -31.2, 9.5 },
						lHip = { 14.8, -31.2, -24 },
						rKnee = { 37.2 },
						lKnee = { 56.2 },
						neck = { -10.4, -70, 0 },
					},
				},
				-- the loop closes
				{
					t = 0.95,
					pose = {
						root = { 0, 38, 7, -0.24 },
						waist = { 2, 31, 4 },
						rShoulder = { 39.3, 41.1, 55.2 },
						rElbow = { 88, 0, 0 },
						rWrist = { 59.9, 0, -34.7 },
						lShoulder = { 44.6, -63.1, -32.1 },
						lElbow = { 105, 0, 0 },
						rHip = { 27.2, -30.4, 10 },
						lHip = { 13, -30.4, -22.2 },
						rKnee = { 34.8 },
						lKnee = { 52.2 },
						neck = { -8.8, -68.8, 0 },
					},
				},
				-- the beam dies: the weapon rises off the line
				{
					t = 1.08,
					pose = {
						root = { 1, 24, 2, -0.12 },
						waist = { 2, 18, 0 },
						rShoulder = { -0.7, 60.6, 79.2 },
						rElbow = { 86, 0, 0 },
						rWrist = { 59.9, 0, -50.7 },
						lShoulder = { -10.4, -83.1, -26.6 },
						lElbow = { 75, 0, 0 },
						rHip = { 16, -19.2, 11.5 },
						lHip = { -2.5, -19.2, -13.2 },
						rKnee = { 3 },
						lKnee = { 22.8 },
						neck = { -3.2, -42, 0 },
					},
				},
				-- the left foot steps in
				{
					t = 1.2,
					pose = {
						root = { 0, 12, 0, -0.08 },
						waist = { 0, 6, 0 },
						rShoulder = { -12, 47.5, 49 },
						rElbow = { 79.2, 0, 0 },
						rWrist = { -59.7, 0, -59.9 },
						lShoulder = { -17.4, -62.6, -44.1 },
						lElbow = { 76.5, 0, 0 },
						rHip = { 20, -9.6, 11.5 },
						lHip = { 25.8, -9.6, -5 },
						rKnee = { 3 },
						lKnee = { 62 },
						neck = { 0, -18, 0 },
					},
				},
				-- stands
				{
					t = 1.33,
					pose = {
						root = { 0, 0, 0, -0.03 },
						waist = { -1, 0, 0 },
						rShoulder = { -2.5, 3.5, 1.5 },
						rElbow = { 55.5, 0, 0 },
						rWrist = { -60, 0, -2 },
						lShoulder = { -14.4, -5.1, 0.9 },
						lElbow = { 49.5, 0, 0 },
						rHip = { 22.8, 0, 1.2 },
						lHip = { 8, 0, 0 },
						rKnee = { 37.2 },
						lKnee = { 16.5 },
						neck = { 1, 0, 0 },
					},
				},
			},
		},
		{
			move = true,
			keys = {
				-- gather: the weapon swept up before the face, the left foot goes back
				{
					t = 0.1,
					pose = {
						waist = { 4, 18.2, 0 },
						rShoulder = { 19, 9.5, -16.5 },
						rElbow = { 99, 0, 0 },
						rWrist = { -53, 0, -9.5 },
						lShoulder = { 20, -24.5, 12 },
						lElbow = { 62.5, 0, 0 },
						neck = { -3.8, -18.2, 0 },
					},
					ease = "out",
				},
				-- tips over the left shoulder into the line of the target
				{
					t = 0.19,
					pose = {
						waist = { 2, 31.2, 0 },
						rShoulder = { 26.1, -46.7, -85.8 },
						rElbow = { 20.5, 0, 0 },
						rWrist = { -35.2, 0, -60 },
						lShoulder = { 9.5, -66.3, -34.9 },
						lElbow = { 102, 0, 0 },
						neck = { -1.7, -31.2, 0 },
					},
					ease = "in",
				},
				-- HIT: the beam breaks out along the line of the eye
				{
					t = 0.25,
					pose = {
						waist = { 2, 34, 4 },
						rShoulder = { -6.4, -53.7, -87.8 },
						rElbow = { 16, 0, 0 },
						rWrist = { -35.7, 0, -59 },
						lShoulder = { 16.5, -68.3, -33.9 },
						lElbow = { 88, 0, 0 },
						neck = { -3.9, -33.9, 0 },
					},
					ease = "in",
				},
				-- the beam shoves the shoulders back, the head of the weapon kicks up
				{
					t = 0.36,
					pose = {
						waist = { 4, 34, 9 },
						rShoulder = { -5.9, -49.7, -88.3 },
						rElbow = { 17.5, 0, 0 },
						rWrist = { -33.7, 0, -60 },
						lShoulder = { 10, -66.8, -34.4 },
						lElbow = { 101, 0, 0 },
						neck = { -8.3, -33.3, 0 },
					},
				},
				-- caught
				{
					t = 0.5,
					pose = {
						waist = { 2, 34, 5 },
						rShoulder = { -5.9, -53.2, -87.3 },
						rElbow = { 16.5, 0, 0 },
						rWrist = { -35.7, 0, -60 },
						lShoulder = { 13, -67.3, -33.9 },
						lElbow = { 93, 0, 0 },
						neck = { -4.4, -33.8, 0 },
					},
				},
				-- pressed back onto the line
				{
					t = 0.63,
					pose = {
						waist = { 0, 34, 0 },
						rShoulder = { -4.9, -55.2, -88.8 },
						rElbow = { 14.5, 0, 0 },
						rWrist = { -35.7, 0, -55.5 },
						lShoulder = { 17, -69.3, -35.9 },
						lElbow = { 85, 0, 0 },
						neck = { 0, -34, 0 },
					},
				},
				-- held
				{
					t = 0.75,
					pose = {
						waist = { 1, 34, 3 },
						rShoulder = { -5.4, -54.7, -88.8 },
						rElbow = { 15, 0, 0 },
						rWrist = { -35.7, 0, -54.5 },
						lShoulder = { 16, -68.8, -35.4 },
						lElbow = { 88, 0, 0 },
						neck = { -2.5, -33.9, 0 },
					},
				},
				-- a shiver
				{
					t = 0.85,
					pose = {
						waist = { 2, 34, 5 },
						rShoulder = { -5.4, -52.2, -87.8 },
						rElbow = { 17, 0, 0 },
						rWrist = { -35.7, 0, -60 },
						lShoulder = { 15, -67.8, -32.9 },
						lElbow = { 91.5, 0, 0 },
						neck = { -4.4, -33.8, 0 },
					},
				},
				-- the loop closes
				{
					t = 0.95,
					pose = {
						waist = { 2, 34, 4 },
						rShoulder = { -6.4, -53.7, -87.8 },
						rElbow = { 16, 0, 0 },
						rWrist = { -35.7, 0, -59 },
						lShoulder = { 16.5, -68.3, -33.9 },
						lElbow = { 88, 0, 0 },
						neck = { -3.9, -33.9, 0 },
					},
				},
				-- the beam dies: the weapon rises off the line
				{
					t = 1.08,
					pose = {
						waist = { 2, 23.4, 0 },
						rShoulder = { 42.6, -52.2, -75.3 },
						rElbow = { 6.5, 0, 0 },
						rWrist = { -31.7, 0, -60 },
						lShoulder = { 5.5, -84.3, -38.9 },
						lElbow = { 82, 0, 0 },
						neck = { -1.8, -23.4, 0 },
					},
				},
				-- the left foot steps in
				{
					t = 1.2,
					pose = {
						waist = { 0, 7.8, 0 },
						rShoulder = { 32.5, -10, -16.5 },
						rElbow = { 28.9, 0, 0 },
						rWrist = { -32, 0, -50.6 },
						lShoulder = { -25, -56.3, -38.9 },
						lElbow = { 81, 0, 0 },
						neck = { 0, -7.8, 0 },
					},
				},
				-- stands
				{
					t = 1.33,
					pose = {
						waist = { -1, 0, 0 },
						rShoulder = { 5, 0, 0 },
						rElbow = { 44.5, 0, 0 },
						rWrist = { -36.5, 0, -1.5 },
						lShoulder = { -10, -6, 0.5 },
						lElbow = { 42.5, 0, 0 },
						neck = { 1, 0, 0 },
					},
				},
			},
		},
	},
}
