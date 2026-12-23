--!strict
-- Arcane Torrent v1a (animacje.arcaneTorrent, R01): the braced torrent, a fire hose held at the left hip. 0.10: the
-- weapon crosses to the left hip, the right foot flies back. 0.19: coiled over the back leg, the left foot in the air.
-- 0.25 (hit): the left foot stamps in a long low stride and both hands drive the weapon level over the bent knee. The loop
-- (0.25-0.95): the beam shoves the mage back (0.36, the trunk upright, the head of the weapon 4 degrees up), he catches it
-- (0.50), leans into it (0.63), a small shiver (0.85). Then the weapon rises and the feet step in one after the other.
-- Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount). The right hand leads, the left holds the shaft (the wand: the fist) behind it.
-- The `move` variants (5B, the mage walks under the beam) have no root and no legs: only the waist and the arms play.
-- The channel may cut the loop at any point and jump to its end, so the poses at 0.50 and 0.75 are close to the loop's end.
-- Arms by strumien.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions.

return {
	keys = {
		-- gather: the weapon crosses to the left hip, the right foot flies out behind
		{
			t = 0.1,
			pose = {
				root = { 0, 10, 0, -0.12 },
				waist = { 2, 18, 0 },
				rShoulder = { -5, -10, -19 },
				rElbow = { 73, 0, 0 },
				rWrist = { -31.5, 0, -48 },
				lShoulder = { 24, -26, 10 },
				lElbow = { 41.5, 0, 0 },
				rHip = { 11.8, -8, 16 },
				lHip = { 20.8, -8, -0.2 },
				rKnee = { 62.2 },
				lKnee = { 39.2 },
				neck = { -1.8, -28, 0 },
			},
			ease = "out",
		},
		-- coiled over the back leg, the weapon drawn back, the left foot in the air
		{
			t = 0.19,
			pose = {
				root = { 4, 17, -1, -0.42 },
				waist = { 5, 34, 0 },
				rShoulder = { 9.5, -45.5, -69.8 },
				rElbow = { 0, 0, 0 },
				rWrist = { 4.3, 0, 59.7 },
				lShoulder = { 24.5, -46.5, -3 },
				lElbow = { 49, 0, 0 },
				rHip = { -11.2, -13.6, 23.2 },
				lHip = { 61.5, -13.6, -22.5 },
				rKnee = { 39 },
				lKnee = { 80 },
				neck = { -6.7, -51.4, 0 },
			},
			ease = "inOut",
		},
		-- HIT: the left foot stamps, the beam breaks out from the hip over the bent knee
		{
			t = 0.25,
			pose = {
				root = { -8, 18, -3, -0.65 },
				waist = { -8, 34, -3 },
				rShoulder = { 20, -50, -94.3 },
				rElbow = { 0, 0, 0 },
				rWrist = { 2.8, 0, 59.7 },
				lShoulder = { 32.5, -49.4, -12.1 },
				lElbow = { 68.3, 0, 0 },
				rHip = { 12, -14.4, 28.2 },
				lHip = { 73.2, -14.4, -23.5 },
				rKnee = { 66.5 },
				lKnee = { 64.5 },
				neck = { 15.8, -52.5, 0 },
			},
			ease = "in",
		},
		-- the beam shoves back: elbows and knees give, the head kicks up
		{
			t = 0.36,
			pose = {
				root = { 2, 21, 0, -0.74 },
				waist = { 3, 35, 2 },
				rShoulder = { 3, -56.5, -85.3 },
				rElbow = { 3, 0, 0 },
				rWrist = { -3.7, 0, 59.7 },
				lShoulder = { 37.5, -54.9, -15.6 },
				lElbow = { 52.8, 0, 0 },
				rHip = { 1, -16.8, 29 },
				lHip = { 70.2, -16.8, -25.8 },
				rKnee = { 70.5 },
				lKnee = { 72.2 },
				neck = { -5.2, -56, 0 },
			},
		},
		-- caught
		{
			t = 0.5,
			pose = {
				root = { -7, 18, -3, -0.66 },
				waist = { -7, 34, -2 },
				rShoulder = { 18, -50, -93.8 },
				rElbow = { 1, 0, 0 },
				rWrist = { 1.3, 0, 59.7 },
				lShoulder = { 35, -52.9, -16.6 },
				lElbow = { 63.3, 0, 0 },
				rHip = { 11, -14.4, 28.8 },
				lHip = { 72.8, -14.4, -23.5 },
				rKnee = { 67 },
				lKnee = { 65.2 },
				neck = { 13.5, -52.4, 0 },
			},
		},
		-- leans into it
		{
			t = 0.63,
			pose = {
				root = { -14, 15, -4, -0.58 },
				waist = { -15, 32, -5 },
				rShoulder = { 30, -47.5, -100.8 },
				rElbow = { 0, 0, 0 },
				rWrist = { 1.3, 0, 59.7 },
				lShoulder = { 27, -48.9, -17.6 },
				lElbow = { 80.3, 0, 0 },
				rHip = { 18, -12, 27.2 },
				lHip = { 73.5, -12, -22.2 },
				rKnee = { 62.2 },
				lKnee = { 58 },
				neck = { 28.3, -48.9, 0 },
			},
		},
		-- held
		{
			t = 0.75,
			pose = {
				root = { -9, 17, -3, -0.63 },
				waist = { -9, 34, -3 },
				rShoulder = { 21, -50.5, -95.3 },
				rElbow = { 0, 0, 0 },
				rWrist = { 1.3, 0, 59.7 },
				lShoulder = { 30.5, -49.9, -13.6 },
				lElbow = { 71.3, 0, 0 },
				rHip = { 12.8, -13.6, 27.8 },
				lHip = { 72.5, -13.6, -23.2 },
				rKnee = { 65 },
				lKnee = { 62.5 },
				neck = { 17.5, -51.7, 0 },
			},
		},
		-- a shiver
		{
			t = 0.85,
			pose = {
				root = { -7, 18, -3, -0.67 },
				waist = { -7, 34, -2 },
				rShoulder = { 18.5, -50, -94.3 },
				rElbow = { 0, 0, 0 },
				rWrist = { 2.8, 0, 59.7 },
				lShoulder = { 31, -49.9, -13.6 },
				lElbow = { 69.8, 0, 0 },
				rHip = { 11.2, -14.4, 29 },
				lHip = { 73.5, -14.4, -23.8 },
				rKnee = { 67.8 },
				lKnee = { 66.2 },
				neck = { 13.5, -52.4, 0 },
			},
		},
		-- the loop closes
		{
			t = 0.95,
			pose = {
				root = { -8, 18, -3, -0.65 },
				waist = { -8, 34, -3 },
				rShoulder = { 20, -50, -94.3 },
				rElbow = { 0, 0, 0 },
				rWrist = { 2.8, 0, 59.7 },
				lShoulder = { 32.5, -49.4, -12.1 },
				lElbow = { 68.3, 0, 0 },
				rHip = { 12, -14.4, 28.2 },
				lHip = { 73.2, -14.4, -23.5 },
				rKnee = { 66.5 },
				lKnee = { 64.5 },
				neck = { 15.8, -52.5, 0 },
			},
		},
		-- the beam dies: the weight falls forward, the weapon rises
		{
			t = 1.08,
			pose = {
				root = { -7, 13, -2, -0.48 },
				waist = { -8, 20, -2 },
				rShoulder = { 39, -42, -85.8 },
				rElbow = { 0, 0, 0 },
				rWrist = { -5.7, 0, 59.7 },
				lShoulder = { 22.5, -57.4, -12.1 },
				lElbow = { 71.8, 0, 0 },
				rHip = { 7.2, -10.4, 24.5 },
				lHip = { 59.5, -10.4, -20.8 },
				rKnee = { 52.2 },
				lKnee = { 48.8 },
				neck = { 15.1, -33.2, 0 },
			},
		},
		-- the right foot steps in
		{
			t = 1.2,
			pose = {
				root = { -3, 6, 0, -0.24 },
				waist = { -3, 6, 0 },
				rShoulder = { 43.5, -28, -45.8 },
				rElbow = { 0, 0, 0 },
				rWrist = { -18.2, 0, 59.7 },
				lShoulder = { -15, -32.4, -17.6 },
				lElbow = { 101.3, 0, 0 },
				rHip = { 23.8, -4.8, 11 },
				lHip = { 36, -4.8, -17.8 },
				rKnee = { 72.5 },
				lKnee = { 26.5 },
				neck = { 5.9, -12.1, 0 },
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
				rHip = { 8, 0, 0 },
				lHip = { 23.2, 0, -2.8 },
				rKnee = { 16.5 },
				lKnee = { 40 },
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
				-- gather: the weapon crosses to the left hip, the right foot flies out behind
				{
					t = 0.1,
					pose = {
						waist = { 2, 18, 0 },
						rShoulder = { 8, 63, 26.5 },
						rElbow = { 54, 0, 0 },
						rWrist = { -60, 0, -60 },
						lShoulder = { 21, -29, 3 },
						lElbow = { 39.5, 0, 0 },
						neck = { -1.9, -18, 0 },
					},
					ease = "out",
				},
				-- coiled over the back leg, the weapon drawn back, the left foot in the air
				{
					t = 0.19,
					pose = {
						waist = { 5, 34, 0 },
						rShoulder = { 43.3, 40.2, -11.5 },
						rElbow = { 12.9, 0, 0 },
						rWrist = { -60, 0, -52.8 },
						lShoulder = { -17, -61, 17.5 },
						lElbow = { 41.5, 0, 0 },
						neck = { -4.1, -34.1, 0 },
					},
					ease = "inOut",
				},
				-- HIT: the left foot stamps, the beam breaks out from the hip over the bent knee
				{
					t = 0.25,
					pose = {
						waist = { -8, 34, -3 },
						rShoulder = { 37.3, 35.7, -9 },
						rElbow = { 16.9, 0, 0 },
						rWrist = { -60, 0, -59.8 },
						lShoulder = { -17.7, -61.2, 15.2 },
						lElbow = { 46.7, 0, 0 },
						neck = { 8.3, -33.9, 0 },
					},
					ease = "in",
				},
				-- the beam shoves back: elbows and knees give, the head kicks up
				{
					t = 0.36,
					pose = {
						waist = { 3, 34, 2 },
						rShoulder = { 39.8, 27.7, -17 },
						rElbow = { 6.9, 0, 0 },
						rWrist = { -60, 0, -59.8 },
						lShoulder = { -28.7, -64.7, 20.2 },
						lElbow = { 59.2, 0, 0 },
						neck = { -3.6, -33.9, 0 },
					},
				},
				-- caught
				{
					t = 0.5,
					pose = {
						waist = { -7, 34, -2 },
						rShoulder = { 41.3, 31.2, -12.5 },
						rElbow = { 6.9, 0, 0 },
						rWrist = { -60, 0, -59.8 },
						lShoulder = { -25.2, -59.2, 19.2 },
						lElbow = { 55.2, 0, 0 },
						neck = { 6.9, -34, 0 },
					},
				},
				-- leans into it
				{
					t = 0.63,
					pose = {
						waist = { -15, 32, -5 },
						rShoulder = { 41.3, 39.7, -4 },
						rElbow = { 14.9, 0, 0 },
						rWrist = { -60, 0, -59.8 },
						lShoulder = { -16.2, -55.2, 13.7 },
						lElbow = { 46.2, 0, 0 },
						neck = { 15.4, -31.8, 0 },
					},
				},
				-- held
				{
					t = 0.75,
					pose = {
						waist = { -9, 34, -3 },
						rShoulder = { 37.3, 36.7, -8 },
						rElbow = { 16.9, 0, 0 },
						rWrist = { -60, 0, -59.8 },
						lShoulder = { -16.2, -59.7, 15.2 },
						lElbow = { 44.7, 0, 0 },
						neck = { 9.1, -34, 0 },
					},
				},
				-- a shiver
				{
					t = 0.85,
					pose = {
						waist = { -7, 34, -2 },
						rShoulder = { 37.3, 36.2, -9 },
						rElbow = { 17.4, 0, 0 },
						rWrist = { -60, 0, -59.8 },
						lShoulder = { -17.2, -61.2, 15.2 },
						lElbow = { 45.7, 0, 0 },
						neck = { 6.9, -34, 0 },
					},
				},
				-- the loop closes
				{
					t = 0.95,
					pose = {
						waist = { -8, 34, -3 },
						rShoulder = { 37.3, 35.7, -9 },
						rElbow = { 16.9, 0, 0 },
						rWrist = { -60, 0, -59.8 },
						lShoulder = { -17.7, -61.2, 15.2 },
						lElbow = { 46.7, 0, 0 },
						neck = { 8.3, -33.9, 0 },
					},
				},
				-- the beam dies: the weight falls forward, the weapon rises
				{
					t = 1.08,
					pose = {
						waist = { -8, 20, -2 },
						rShoulder = { 45.3, 50.2, 7 },
						rElbow = { 2.9, 0, 0 },
						rWrist = { -60, 0, -41.8 },
						lShoulder = { 8.3, -56.2, 11.7 },
						lElbow = { 20.2, 0, 0 },
						neck = { 8.2, -19.9, 0 },
					},
				},
				-- the right foot steps in
				{
					t = 1.2,
					pose = {
						waist = { -3, 6, 0 },
						rShoulder = { 48.2, 45.5, 22.8 },
						rElbow = { 0.3, 0, 0 },
						rWrist = { -59.2, 0, -24.3 },
						lShoulder = { -12.2, -27.2, -7.8 },
						lElbow = { 80.2, 0, 0 },
						neck = { 3, -6, 0 },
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
				-- gather: the weapon crosses to the left hip, the right foot flies out behind
				{
					t = 0.1,
					pose = {
						root = { 0, 10, 0, -0.12 },
						waist = { 2, 18, 0 },
						rShoulder = { 10.5, 58, 24 },
						rElbow = { 48, 0, 0 },
						rWrist = { -60, 0, -60 },
						lShoulder = { 24, -26, 10 },
						lElbow = { 41.5, 0, 0 },
						rHip = { 11.8, -8, 16 },
						lHip = { 20.8, -8, -0.2 },
						rKnee = { 62.2 },
						lKnee = { 39.2 },
						neck = { -1.8, -28, 0 },
					},
					ease = "out",
				},
				-- coiled over the back leg, the weapon drawn back, the left foot in the air
				{
					t = 0.19,
					pose = {
						root = { 4, 17, -1, -0.42 },
						waist = { 5, 34, 0 },
						rShoulder = { 32.6, 93.3, 51.6 },
						rElbow = { 23.6, 0, 0 },
						rWrist = { 59.9, 0, -59.6 },
						lShoulder = { -52, -35, -4 },
						lElbow = { 108, 0, 0 },
						rHip = { -11.2, -13.6, 23.2 },
						lHip = { 61.5, -13.6, -22.5 },
						rKnee = { 39 },
						lKnee = { 80 },
						neck = { -6.7, -51.4, 0 },
					},
					ease = "inOut",
				},
				-- HIT: the left foot stamps, the beam breaks out from the hip over the bent knee
				{
					t = 0.25,
					pose = {
						root = { -8, 18, -3, -0.65 },
						waist = { -8, 34, -3 },
						rShoulder = { 15.6, 103.8, 75.1 },
						rElbow = { 37.1, 0, 0 },
						rWrist = { 59.9, 0, -41.1 },
						lShoulder = { -56.9, -25.6, -6.6 },
						lElbow = { 127.5, 0, 0 },
						rHip = { 12, -14.4, 28.2 },
						lHip = { 73.2, -14.4, -23.5 },
						rKnee = { 66.5 },
						lKnee = { 64.5 },
						neck = { 15.8, -52.5, 0 },
					},
					ease = "in",
				},
				-- the beam shoves back: elbows and knees give, the head kicks up
				{
					t = 0.36,
					pose = {
						root = { 2, 21, 0, -0.74 },
						waist = { 3, 35, 2 },
						rShoulder = { 20.6, 102.8, 63.1 },
						rElbow = { 29.6, 0, 0 },
						rWrist = { 59.9, 0, -30.1 },
						lShoulder = { -60.5, -15, -3.5 },
						lElbow = { 135.5, 0, 0 },
						rHip = { 1, -16.8, 29 },
						lHip = { 70.2, -16.8, -25.8 },
						rKnee = { 70.5 },
						lKnee = { 72.2 },
						neck = { -5.2, -56, 0 },
					},
				},
				-- caught
				{
					t = 0.5,
					pose = {
						root = { -7, 18, -3, -0.66 },
						waist = { -7, 34, -2 },
						rShoulder = { 18.6, 102.8, 72.1 },
						rElbow = { 35.6, 0, 0 },
						rWrist = { 59.9, 0, -42.1 },
						lShoulder = { -57, -25, -4.5 },
						lElbow = { 129, 0, 0 },
						rHip = { 11, -14.4, 28.8 },
						lHip = { 72.8, -14.4, -23.5 },
						rKnee = { 67 },
						lKnee = { 65.2 },
						neck = { 13.5, -52.4, 0 },
					},
				},
				-- leans into it
				{
					t = 0.63,
					pose = {
						root = { -14, 15, -4, -0.58 },
						waist = { -15, 32, -5 },
						rShoulder = { 26.6, 103.8, 76.1 },
						rElbow = { 37.6, 0, 0 },
						rWrist = { 59.9, 0, -58.6 },
						lShoulder = { -48.9, -32.6, -7.6 },
						lElbow = { 124, 0, 0 },
						rHip = { 18, -12, 27.2 },
						lHip = { 73.5, -12, -22.2 },
						rKnee = { 62.2 },
						lKnee = { 58 },
						neck = { 28.3, -48.9, 0 },
					},
				},
				-- held
				{
					t = 0.75,
					pose = {
						root = { -9, 17, -3, -0.63 },
						waist = { -9, 34, -3 },
						rShoulder = { 19.1, 103.8, 76.1 },
						rElbow = { 37.6, 0, 0 },
						rWrist = { 59.9, 0, -45.6 },
						lShoulder = { -50.9, -29.6, -8.6 },
						lElbow = { 126, 0, 0 },
						rHip = { 12.8, -13.6, 27.8 },
						lHip = { 72.5, -13.6, -23.2 },
						rKnee = { 65 },
						lKnee = { 62.5 },
						neck = { 17.5, -51.7, 0 },
					},
				},
				-- a shiver
				{
					t = 0.85,
					pose = {
						root = { -7, 18, -3, -0.67 },
						waist = { -7, 34, -2 },
						rShoulder = { 16.6, 103.8, 76.1 },
						rElbow = { 37.6, 0, 0 },
						rWrist = { 59.9, 0, -40.6 },
						lShoulder = { -52.9, -26.6, -8.1 },
						lElbow = { 128.5, 0, 0 },
						rHip = { 11.2, -14.4, 29 },
						lHip = { 73.5, -14.4, -23.8 },
						rKnee = { 67.8 },
						lKnee = { 66.2 },
						neck = { 13.5, -52.4, 0 },
					},
				},
				-- the loop closes
				{
					t = 0.95,
					pose = {
						root = { -8, 18, -3, -0.65 },
						waist = { -8, 34, -3 },
						rShoulder = { 15.6, 103.8, 75.1 },
						rElbow = { 37.1, 0, 0 },
						rWrist = { 59.9, 0, -41.1 },
						lShoulder = { -56.9, -25.6, -6.6 },
						lElbow = { 127.5, 0, 0 },
						rHip = { 12, -14.4, 28.2 },
						lHip = { 73.2, -14.4, -23.5 },
						rKnee = { 66.5 },
						lKnee = { 64.5 },
						neck = { 15.8, -52.5, 0 },
					},
				},
				-- the beam dies: the weight falls forward, the weapon rises
				{
					t = 1.08,
					pose = {
						root = { -7, 13, -2, -0.48 },
						waist = { -8, 20, -2 },
						rShoulder = { 3.6, 117.3, 80.6 },
						rElbow = { 29.1, 0, 0 },
						rWrist = { 59.9, 0, -57.1 },
						lShoulder = { -19.4, -58.1, -14.6 },
						lElbow = { 76.5, 0, 0 },
						rHip = { 7.2, -10.4, 24.5 },
						lHip = { 59.5, -10.4, -20.8 },
						rKnee = { 52.2 },
						lKnee = { 48.8 },
						neck = { 15.1, -33.2, 0 },
					},
				},
				-- the right foot steps in
				{
					t = 1.2,
					pose = {
						root = { -3, 6, 0, -0.24 },
						waist = { -3, 6, 0 },
						rShoulder = { -0.9, 60.5, 50.8 },
						rElbow = { 64.3, 0, 0 },
						rWrist = { -60, 0, -59.9 },
						lShoulder = { -20.4, -33.1, -22.6 },
						lElbow = { 105.5, 0, 0 },
						rHip = { 23.8, -4.8, 11 },
						lHip = { 36, -4.8, -17.8 },
						rKnee = { 72.5 },
						lKnee = { 26.5 },
						neck = { 5.9, -12.1, 0 },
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
						rHip = { 8, 0, 0 },
						lHip = { 23.2, 0, -2.8 },
						rKnee = { 16.5 },
						lKnee = { 40 },
						neck = { 1, 0, 0 },
					},
				},
			},
		},
		{
			move = true,
			keys = {
				-- gather: the weapon crosses to the left hip, the right foot flies out behind
				{
					t = 0.1,
					pose = {
						waist = { 2, 18, 0 },
						rShoulder = { 10, -5.5, -20.5 },
						rElbow = { 53.5, 0, 0 },
						rWrist = { -28.5, 0, -32.5 },
						lShoulder = { 20.8, -12, 15.7 },
						lElbow = { 36.3, 0, 0 },
						neck = { -1.9, -18, 0 },
					},
					ease = "out",
				},
				-- coiled over the back leg, the weapon drawn back, the left foot in the air
				{
					t = 0.19,
					pose = {
						waist = { 5, 34, 0 },
						rShoulder = { 12.2, -31, -53.2 },
						rElbow = { 0, 0, 0 },
						rWrist = { 2, 0, 1.9 },
						lShoulder = { 7.5, -44.5, -5 },
						lElbow = { 43.5, 0, 0 },
						neck = { -4.1, -34.1, 0 },
					},
					ease = "inOut",
				},
				-- HIT: the left foot stamps, the beam breaks out from the hip over the bent knee
				{
					t = 0.25,
					pose = {
						waist = { -8, 34, -3 },
						rShoulder = { 17.7, -44, -62.7 },
						rElbow = { 0, 0, 0 },
						rWrist = { -11, 0, 1.4 },
						lShoulder = { 42, -29.5, 0 },
						lElbow = { 13.5, 0, 0 },
						neck = { 8.3, -33.9, 0 },
					},
					ease = "in",
				},
				-- the beam shoves back: elbows and knees give, the head kicks up
				{
					t = 0.36,
					pose = {
						waist = { 3, 34, 2 },
						rShoulder = { 8.7, -40.5, -58.7 },
						rElbow = { 0, 0, 0 },
						rWrist = { -8, 0, 2.4 },
						lShoulder = { 32.5, -30.5, 0 },
						lElbow = { 15, 0, 0 },
						neck = { -3.6, -33.9, 0 },
					},
				},
				-- caught
				{
					t = 0.5,
					pose = {
						waist = { -7, 34, -2 },
						rShoulder = { 16.2, -43, -62.2 },
						rElbow = { 0, 0, 0 },
						rWrist = { -9.5, 0, 1.4 },
						lShoulder = { 40, -30, 0 },
						lElbow = { 15.5, 0, 0 },
						neck = { 6.9, -34, 0 },
					},
				},
				-- leans into it
				{
					t = 0.63,
					pose = {
						waist = { -15, 32, -5 },
						rShoulder = { 22.7, -45, -67.2 },
						rElbow = { 0, 0, 0 },
						rWrist = { -13, 0, 0.9 },
						lShoulder = { 46, -27.5, 0 },
						lElbow = { 15.5, 0, 0 },
						neck = { 15.4, -31.8, 0 },
					},
				},
				-- held
				{
					t = 0.75,
					pose = {
						waist = { -9, 34, -3 },
						rShoulder = { 18.2, -45, -63.2 },
						rElbow = { 0, 0, 0 },
						rWrist = { -12, 0, 0.9 },
						lShoulder = { 42.8, -28, 0.7 },
						lElbow = { 13.8, 0, 0 },
						neck = { 9.1, -34, 0 },
					},
				},
				-- a shiver
				{
					t = 0.85,
					pose = {
						waist = { -7, 34, -2 },
						rShoulder = { 16.7, -43.5, -62.7 },
						rElbow = { 0, 0, 0 },
						rWrist = { -10.5, 0, 1.9 },
						lShoulder = { 41.8, -28.5, 0.7 },
						lElbow = { 12.3, 0, 0 },
						neck = { 6.9, -34, 0 },
					},
				},
				-- the loop closes
				{
					t = 0.95,
					pose = {
						waist = { -8, 34, -3 },
						rShoulder = { 17.7, -44, -62.7 },
						rElbow = { 0, 0, 0 },
						rWrist = { -11, 0, 1.4 },
						lShoulder = { 42, -29.5, 0 },
						lElbow = { 13.5, 0, 0 },
						neck = { 8.3, -33.9, 0 },
					},
				},
				-- the beam dies: the weight falls forward, the weapon rises
				{
					t = 1.08,
					pose = {
						waist = { -8, 20, -2 },
						rShoulder = { 37.2, -29, -55.7 },
						rElbow = { 0, 0, 0 },
						rWrist = { -9, 0, -0.1 },
						lShoulder = { 31.8, -37.5, 0.7 },
						lElbow = { 27.3, 0, 0 },
						neck = { 8.2, -19.9, 0 },
					},
				},
				-- the right foot steps in
				{
					t = 1.2,
					pose = {
						waist = { -3, 6, 0 },
						rShoulder = { 42.3, -15.7, -27.7 },
						rElbow = { 2, 0, 0 },
						rWrist = { -19.5, 0, 0.7 },
						lShoulder = { -10.2, -25.5, -6.8 },
						lElbow = { 78.3, 0, 0 },
						neck = { 3, -6, 0 },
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
						lShoulder = { -12.7, -5.5, 0.7 },
						lElbow = { 46.3, 0, 0 },
						neck = { 1, 0, 0 },
					},
				},
			},
		},
	},
}
