--!strict
-- Arcane Torrent v1b (animacje.arcaneTorrent, R01): the spyglass, the beam sighted along the weapon at the eye. 0.10: the
-- weapon upright before the face, the left foot goes back. 0.19: it tips over the left shoulder. 0.25 (hit): the weapon
-- snaps level into the line of the eye, the body tall, side on, the feet wide, the right shoulder to the target. The loop (0.25-0.95):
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
				lShoulder = { 26.6, -36.4, 4.8 },
				lElbow = { 53, 0, 0 },
				rHip = { -0.2, -14.4, 0.8 },
				lHip = { 15.8, -14.4, -15 },
				rKnee = { 9.8 },
				lKnee = { 47 },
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
				rHip = { 31, -24, 10.8 },
				lHip = { -1, -24, -25 },
				rKnee = { 52.8 },
				lKnee = { 8.5 },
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
				lShoulder = { 89.6, -40.9, 22.8 },
				lElbow = { 0.5, 0, 0 },
				rHip = { 19, -30.4, 15.5 },
				lHip = { 13, -30.4, -33.5 },
				rKnee = { 31.8 },
				lKnee = { 34.8 },
				neck = { -8.8, -68.8, 0 },
			},
			ease = "in",
		},
		-- the beam shoves the shoulders back, the head of the weapon kicks up
		{
			t = 0.36,
			pose = {
				root = { 1, 41, 11, -0.34 },
				waist = { 5, 34, 12 },
				rShoulder = { -8.9, -48.3, -114.5 },
				rElbow = { 92.8, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 91.1, -43.4, 23.8 },
				lElbow = { 1, 0, 0 },
				rHip = { 20, -32.8, 14.2 },
				lHip = { 19.8, -32.8, -40 },
				rKnee = { 41.5 },
				lKnee = { 49.2 },
				neck = { -20.8, -70, 0 },
			},
		},
		-- caught
		{
			t = 0.5,
			pose = {
				root = { 0, 38, 8, -0.26 },
				waist = { 2, 31, 5 },
				rShoulder = { -3.9, -42.8, -110 },
				rElbow = { 90.8, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 90.1, -40.9, 23.8 },
				lElbow = { 0.5, 0, 0 },
				rHip = { 19.8, -30.4, 14.8 },
				lHip = { 15, -30.4, -35.2 },
				rKnee = { 34.2 },
				lKnee = { 38.8 },
				neck = { -10.3, -68.6, 0 },
			},
		},
		-- pressed back onto the line
		{
			t = 0.63,
			pose = {
				root = { -3, 35, 2, -0.19 },
				waist = { -4, 29, 0 },
				rShoulder = { 11.1, -35.8, -105 },
				rElbow = { 90.8, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 91.1, -38.9, 23.8 },
				lElbow = { 2, 0, 0 },
				rHip = { 23.5, -28, 17.8 },
				lHip = { 8, -28, -28 },
				rKnee = { 28.5 },
				lKnee = { 18.2 },
				neck = { 3.1, -64.2, 0 },
			},
		},
		-- held
		{
			t = 0.75,
			pose = {
				root = { 0, 37, 6, -0.22 },
				waist = { 1, 31, 3 },
				rShoulder = { -1.9, -40.8, -107 },
				rElbow = { 90.8, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 89.6, -38.9, 23.8 },
				lElbow = { 0, 0, 0 },
				rHip = { 19.2, -29.6, 16 },
				lHip = { 11.8, -29.6, -32 },
				rKnee = { 30.5 },
				lKnee = { 32.2 },
				neck = { -6.8, -67.8, 0 },
			},
		},
		-- a shiver
		{
			t = 0.85,
			pose = {
				root = { 0, 39, 8, -0.26 },
				waist = { 2, 32, 5 },
				rShoulder = { -1.9, -40.3, -110 },
				rElbow = { 95.8, 0, 0 },
				rWrist = { -59.9, 0, -59.6 },
				lShoulder = { 90.1, -41.4, 23.8 },
				lElbow = { 1, 0, 0 },
				rHip = { 19.5, -31.2, 15 },
				lHip = { 16, -31.2, -35.5 },
				rKnee = { 34.2 },
				lKnee = { 40 },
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
				lShoulder = { 89.6, -40.9, 22.8 },
				lElbow = { 0.5, 0, 0 },
				rHip = { 19, -30.4, 15.5 },
				lHip = { 13, -30.4, -33.5 },
				rKnee = { 31.8 },
				lKnee = { 34.8 },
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
				lShoulder = { 74.6, -38.4, 22.8 },
				lElbow = { 0, 0, 0 },
				rHip = { 11.8, -19.2, 17 },
				lHip = { -2, -19.2, -24.5 },
				rKnee = { 7.2 },
				lKnee = { 11.2 },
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
				lShoulder = { 16.1, -20.4, 4.8 },
				lElbow = { 52.5, 0, 0 },
				rHip = { 15, -9.6, 17.2 },
				lHip = { 24.5, -9.6, -12.5 },
				rKnee = { 5 },
				lKnee = { 58 },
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
				lShoulder = { -12.4, -1.4, 2.3 },
				lElbow = { 46.5, 0, 0 },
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
						lShoulder = { 20.1, -23.5, 12.6 },
						lElbow = { 61.4, 0, 0 },
						neck = { -3.8, -18.2, 0 },
					},
					ease = "out",
				},
				-- tips over the left shoulder into the line of the target
				{
					t = 0.19,
					pose = {
						waist = { 2, 31.2, 0 },
						rShoulder = { 102.7, 78.5, 17 },
						rElbow = { 0.3, 0, 0 },
						rWrist = { -59.7, 0, -59 },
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
						rShoulder = { 59.6, 91.5, 59.7 },
						rElbow = { 61.5, 0, 0 },
						rWrist = { 59.8, 0, -55.2 },
						lShoulder = { 57.5, -72, -91.5 },
						lElbow = { 140, 0, 0 },
						neck = { -3.9, -33.9, 0 },
					},
					ease = "in",
				},
				-- the beam shoves the shoulders back, the head of the weapon kicks up
				{
					t = 0.36,
					pose = {
						waist = { 5, 34, 12 },
						rShoulder = { 59.6, 98, 63.2 },
						rElbow = { 59.5, 0, 0 },
						rWrist = { 59.3, 0, -52.7 },
						lShoulder = { 59.5, -79, -90 },
						lElbow = { 140, 0, 0 },
						neck = { -10.8, -32.8, 0 },
					},
				},
				-- caught
				{
					t = 0.5,
					pose = {
						waist = { 2, 34, 5 },
						rShoulder = { 59.6, 97, 64.2 },
						rElbow = { 59, 0, 0 },
						rWrist = { 59.8, 0, -54.2 },
						lShoulder = { 59, -75, -90 },
						lElbow = { 140, 0, 0 },
						neck = { -4.4, -33.8, 0 },
					},
				},
				-- pressed back onto the line
				{
					t = 0.63,
					pose = {
						waist = { -4, 34, 0 },
						rShoulder = { 59.6, 101.5, 72.2 },
						rElbow = { 62, 0, 0 },
						rWrist = { 59.8, 0, -58.2 },
						lShoulder = { 56, -76.5, -92 },
						lElbow = { 140, 0, 0 },
						neck = { 3.3, -34.1, 0 },
					},
				},
				-- held
				{
					t = 0.75,
					pose = {
						waist = { 1, 34, 3 },
						rShoulder = { 59.6, 94, 62.2 },
						rElbow = { 61, 0, 0 },
						rWrist = { 59.8, 0, -55.7 },
						lShoulder = { 57.5, -73.5, -92 },
						lElbow = { 140, 0, 0 },
						neck = { -2.5, -33.9, 0 },
					},
				},
				-- a shiver
				{
					t = 0.85,
					pose = {
						waist = { 2, 34, 5 },
						rShoulder = { 59.6, 93, 60.7 },
						rElbow = { 62, 0, 0 },
						rWrist = { 59.8, 0, -55.7 },
						lShoulder = { 57, -75.5, -92 },
						lElbow = { 140, 0, 0 },
						neck = { -4.4, -33.8, 0 },
					},
				},
				-- the loop closes
				{
					t = 0.95,
					pose = {
						waist = { 2, 34, 4 },
						rShoulder = { 59.6, 91.5, 59.7 },
						rElbow = { 61.5, 0, 0 },
						rWrist = { 59.8, 0, -55.2 },
						lShoulder = { 57.5, -72, -91.5 },
						lElbow = { 140, 0, 0 },
						neck = { -3.9, -33.9, 0 },
					},
				},
				-- the beam dies: the weapon rises off the line
				{
					t = 1.08,
					pose = {
						waist = { 2, 23.4, 0 },
						rShoulder = { 2.6, 74.5, 79.2 },
						rElbow = { 85.5, 0, 0 },
						rWrist = { 59.8, 0, -55.7 },
						lShoulder = { -31.4, -98.5, -56.4 },
						lElbow = { 87.4, 0, 0 },
						neck = { -1.8, -23.4, 0 },
					},
				},
				-- the left foot steps in
				{
					t = 1.2,
					pose = {
						waist = { 0, 7.8, 0 },
						rShoulder = { 2.2, 63.5, 47.7 },
						rElbow = { 54.1, 0, 0 },
						rWrist = { -59.3, 0, -60 },
						lShoulder = { -44.4, -74, -60.9 },
						lElbow = { 81.9, 0, 0 },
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
						lShoulder = { -12.9, -5.5, 0.6 },
						lElbow = { 46.4, 0, 0 },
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
						lShoulder = { 27.5, -38, 3.5 },
						lElbow = { 52, 0, 0 },
						rHip = { -0.2, -14.4, 0.8 },
						lHip = { 15.8, -14.4, -15 },
						rKnee = { 9.8 },
						lKnee = { 47 },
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
						rHip = { 31, -24, 10.8 },
						lHip = { -1, -24, -25 },
						rKnee = { 52.8 },
						lKnee = { 8.5 },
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
						rShoulder = { 44.8, 36.6, 44.2 },
						rElbow = { 87.5, 0, 0 },
						rWrist = { 59.9, 0, -44.7 },
						lShoulder = { 45, -62.5, -32.5 },
						lElbow = { 105, 0, 0 },
						rHip = { 19, -30.4, 15.5 },
						lHip = { 13, -30.4, -33.5 },
						rKnee = { 31.8 },
						lKnee = { 34.8 },
						neck = { -8.8, -68.8, 0 },
					},
					ease = "in",
				},
				-- the beam shoves the shoulders back, the head of the weapon kicks up
				{
					t = 0.36,
					pose = {
						root = { 1, 41, 11, -0.34 },
						waist = { 5, 34, 12 },
						rShoulder = { 46.8, 21.1, 34.2 },
						rElbow = { 90.5, 0, 0 },
						rWrist = { 59.9, 0, -43.7 },
						lShoulder = { 62, -73, -33.5 },
						lElbow = { 84, 0, 0 },
						rHip = { 20, -32.8, 14.2 },
						lHip = { 19.8, -32.8, -40 },
						rKnee = { 41.5 },
						lKnee = { 49.2 },
						neck = { -20.8, -70, 0 },
					},
				},
				-- caught
				{
					t = 0.5,
					pose = {
						root = { 0, 38, 8, -0.26 },
						waist = { 2, 31, 5 },
						rShoulder = { 44.8, 33.1, 42.2 },
						rElbow = { 90.5, 0, 0 },
						rWrist = { 59.9, 0, -43.7 },
						lShoulder = { 51.6, -69.1, -33.6 },
						lElbow = { 99, 0, 0 },
						rHip = { 19.8, -30.4, 14.8 },
						lHip = { 15, -30.4, -35.2 },
						rKnee = { 34.2 },
						lKnee = { 38.8 },
						neck = { -10.3, -68.6, 0 },
					},
				},
				-- pressed back onto the line
				{
					t = 0.63,
					pose = {
						root = { -3, 35, 2, -0.19 },
						waist = { -4, 29, 0 },
						rShoulder = { 58.3, 56.1, 53.2 },
						rElbow = { 82, 0, 0 },
						rWrist = { 59.9, 0, -59.7 },
						lShoulder = { 40.6, -58.6, -32.1 },
						lElbow = { 117.5, 0, 0 },
						rHip = { 23.5, -28, 17.8 },
						lHip = { 8, -28, -28 },
						rKnee = { 28.5 },
						lKnee = { 18.2 },
						neck = { 3.1, -64.2, 0 },
					},
				},
				-- held
				{
					t = 0.75,
					pose = {
						root = { 0, 37, 6, -0.22 },
						waist = { 1, 31, 3 },
						rShoulder = { 48.8, 44.1, 46.2 },
						rElbow = { 80.5, 0, 0 },
						rWrist = { 59.9, 0, -49.2 },
						lShoulder = { 40.1, -55.6, -33.1 },
						lElbow = { 111, 0, 0 },
						rHip = { 19.2, -29.6, 16 },
						lHip = { 11.8, -29.6, -32 },
						rKnee = { 30.5 },
						lKnee = { 32.2 },
						neck = { -6.8, -67.8, 0 },
					},
				},
				-- a shiver
				{
					t = 0.85,
					pose = {
						root = { 0, 39, 8, -0.26 },
						waist = { 2, 32, 5 },
						rShoulder = { 46.3, 34.6, 44.2 },
						rElbow = { 88.5, 0, 0 },
						rWrist = { 59.9, 0, -44.7 },
						lShoulder = { 47.1, -63.6, -32.1 },
						lElbow = { 103, 0, 0 },
						rHip = { 19.5, -31.2, 15 },
						lHip = { 16, -31.2, -35.5 },
						rKnee = { 34.2 },
						lKnee = { 40 },
						neck = { -10.4, -70, 0 },
					},
				},
				-- the loop closes
				{
					t = 0.95,
					pose = {
						root = { 0, 38, 7, -0.24 },
						waist = { 2, 31, 4 },
						rShoulder = { 44.8, 36.6, 44.2 },
						rElbow = { 87.5, 0, 0 },
						rWrist = { 59.9, 0, -44.7 },
						lShoulder = { 45, -62.5, -32.5 },
						lElbow = { 105, 0, 0 },
						rHip = { 19, -30.4, 15.5 },
						lHip = { 13, -30.4, -33.5 },
						rKnee = { 31.8 },
						lKnee = { 34.8 },
						neck = { -8.8, -68.8, 0 },
					},
				},
				-- the beam dies: the weapon rises off the line
				{
					t = 1.08,
					pose = {
						root = { 1, 24, 2, -0.12 },
						waist = { 2, 18, 0 },
						rShoulder = { -3.2, 69.1, 79.7 },
						rElbow = { 76.5, 0, 0 },
						rWrist = { 59.9, 0, -44.7 },
						lShoulder = { -7.4, -70.6, -16.1 },
						lElbow = { 76.5, 0, 0 },
						rHip = { 11.8, -19.2, 17 },
						lHip = { -2, -19.2, -24.5 },
						rKnee = { 7.2 },
						lKnee = { 11.2 },
						neck = { -3.2, -42, 0 },
					},
				},
				-- the left foot steps in
				{
					t = 1.2,
					pose = {
						root = { 0, 12, 0, -0.08 },
						waist = { 0, 6, 0 },
						rShoulder = { -10.3, 48.7, 48.2 },
						rElbow = { 76.1, 0, 0 },
						rWrist = { -59.2, 0, -59.9 },
						lShoulder = { -7.9, -48.6, -27.1 },
						lElbow = { 77.5, 0, 0 },
						rHip = { 15, -9.6, 17.2 },
						lHip = { 24.5, -9.6, -12.5 },
						rKnee = { 5 },
						lKnee = { 58 },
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
						rShoulder = { -6.9, -50.7, -88.3 },
						rElbow = { 20, 0, 0 },
						rWrist = { -36.7, 0, -59 },
						lShoulder = { 17.5, -63.8, -25.4 },
						lElbow = { 89.5, 0, 0 },
						neck = { -3.9, -33.9, 0 },
					},
					ease = "in",
				},
				-- the beam shoves the shoulders back, the head of the weapon kicks up
				{
					t = 0.36,
					pose = {
						waist = { 5, 34, 12 },
						rShoulder = { -8.4, -49.7, -87.3 },
						rElbow = { 21, 0, 0 },
						rWrist = { -37.7, 0, -60 },
						lShoulder = { 16.5, -64.3, -26.9 },
						lElbow = { 95.5, 0, 0 },
						neck = { -10.8, -32.8, 0 },
					},
				},
				-- caught
				{
					t = 0.5,
					pose = {
						waist = { 2, 34, 5 },
						rShoulder = { -5.9, -50.7, -87.8 },
						rElbow = { 21, 0, 0 },
						rWrist = { -37.7, 0, -60 },
						lShoulder = { 16.5, -64.3, -25.9 },
						lElbow = { 91, 0, 0 },
						neck = { -4.4, -33.8, 0 },
					},
				},
				-- pressed back onto the line
				{
					t = 0.63,
					pose = {
						waist = { -4, 34, 0 },
						rShoulder = { 2.1, -50.7, -91.3 },
						rElbow = { 21, 0, 0 },
						rWrist = { -37.7, 0, -60 },
						lShoulder = { 20, -65.8, -26.9 },
						lElbow = { 88.5, 0, 0 },
						neck = { 3.3, -34.1, 0 },
					},
				},
				-- held
				{
					t = 0.75,
					pose = {
						waist = { 1, 34, 3 },
						rShoulder = { -5.4, -50.7, -88.8 },
						rElbow = { 21, 0, 0 },
						rWrist = { -37.7, 0, -57 },
						lShoulder = { 18, -65.3, -27.9 },
						lElbow = { 88, 0, 0 },
						neck = { -2.5, -33.9, 0 },
					},
				},
				-- a shiver
				{
					t = 0.85,
					pose = {
						waist = { 2, 34, 5 },
						rShoulder = { -5.9, -49.7, -88.3 },
						rElbow = { 21, 0, 0 },
						rWrist = { -36.7, 0, -60 },
						lShoulder = { 16, -65.3, -27.4 },
						lElbow = { 92, 0, 0 },
						neck = { -4.4, -33.8, 0 },
					},
				},
				-- the loop closes
				{
					t = 0.95,
					pose = {
						waist = { 2, 34, 4 },
						rShoulder = { -6.9, -50.7, -88.3 },
						rElbow = { 20, 0, 0 },
						rWrist = { -36.7, 0, -59 },
						lShoulder = { 17.5, -63.8, -25.4 },
						lElbow = { 89.5, 0, 0 },
						neck = { -3.9, -33.9, 0 },
					},
				},
				-- the beam dies: the weapon rises off the line
				{
					t = 1.08,
					pose = {
						waist = { 2, 23.4, 0 },
						rShoulder = { 42.6, -47.9, -71.5 },
						rElbow = { 11, 0, 0 },
						rWrist = { -33.1, 0, -60 },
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
						rShoulder = { 40.1, -13.2, -18.3 },
						rElbow = { 15.5, 0, 0 },
						rWrist = { -26.7, 0, -60 },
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
