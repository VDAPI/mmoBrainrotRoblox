--!strict
-- Flame Wave v1b (animacje.flameWave, R01): the ember kick. 0.09: the right foot swings back off the ground, the hips wind
-- right, the staff is lifted. 0.165: the staff is planted on the right, the sole scrapes the embers up beside the standing
-- leg. 0.215: the knee drives up. 0.26 (hit, release): the body leans back on its prop, the right sole and the left palm shove
-- the wave out together, forward and to the left of the body from behind. 0.33: leg and palm sweep on to the left, over the
-- cone. 0.45: the foot stamps down in front and the weight follows, 0.6 it steps back. The left foot never moves.
-- Main keys = wand (FORWARD mount: wound to the left shoulder, thrown open to the right at the hit); variant staff (UPRIGHT
-- mount: its foot stays on one spot from 0.165 to 0.45). `run`: on the move the arms and the waist play it alone.
-- Arms by fireball/ramiona.py (30 draws), then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions.

return {
	keys = {
		-- the right foot draws back, the hips wind right
		{
			t = 0.09,
			pose = {
				root = { -8, -22, 4, -0.22 },
				waist = { -7, -16, 0 },
				rShoulder = { 43.6, 75.6, 48.8 },
				rElbow = { 57, 0, 0 },
				rWrist = { -38.2, 0, -29.9 },
				lShoulder = { -25.5, 86.9, -46.3 },
				lElbow = { 2.9, 0, 0 },
				rHip = { 8.8, 17.6, 15 },
				lHip = { 32.8, 17.6, -2.2 },
				rKnee = { 75.2 },
				lKnee = { 58 },
				neck = { 14.4, 38.6, 0 },
			},
			ease = "out",
		},
		-- the sole scrapes the embers up beside the standing leg
		{
			t = 0.165,
			pose = {
				root = { -4, -6, 3, -0.26 },
				waist = { -6, -16, 0 },
				rShoulder = { 35.8, 89.3, 59.4 },
				rElbow = { 67.4, 0, 0 },
				rWrist = { -56, 0, -0.9 },
				lShoulder = { -8, 89.3, -51.2 },
				lElbow = { 12, 0, 0 },
				rHip = { 32.8, 4.8, 0.2 },
				lHip = { 33.5, 4.8, -3.2 },
				rKnee = { 63.8 },
				lKnee = { 62.8 },
				neck = { 9.9, 22.1, 0 },
			},
			ease = "inOut",
		},
		-- the knee drives up
		{
			t = 0.215,
			pose = {
				root = { 2, 4, 2, -0.16 },
				waist = { 0, -14, 0 },
				rShoulder = { 41, 36, 37.3 },
				rElbow = { 36.7, 0, 0 },
				rWrist = { -54.3, 0, 59.5 },
				lShoulder = { -26.8, 69.7, -40.2 },
				lElbow = { 133.6, 0, 0 },
				rHip = { 76.8, -3.2, -12.2 },
				lHip = { 21.5, -3.2, -2.2 },
				rKnee = { 76.8 },
				lKnee = { 47.5 },
				neck = { -2.1, 10.1, 0 },
			},
			ease = "in",
		},
		-- HIT, RELEASE: the sole and the left palm shove the wave out
		{
			t = 0.26,
			pose = {
				root = { 10, 12, 2, -0.06 },
				waist = { 3, -10, 0 },
				rShoulder = { 19.3, 10.3, 45.6 },
				rElbow = { 37.7, 0, 0 },
				rWrist = { -60, 0, 59.7 },
				lShoulder = { 62.3, -33.8, -41.2 },
				lElbow = { 42.5, 0, 0 },
				rHip = { 76, -9.6, -17.5 },
				lHip = { 7.8, -9.6, -0.5 },
				rKnee = { 37.5 },
				lKnee = { 32.8 },
				neck = { -13.2, -1.9, 0 },
			},
			ease = "linear",
		},
		-- the leg sweeps on to the left
		{
			t = 0.33,
			pose = {
				root = { 12, 20, 1, -0.08 },
				waist = { 5, 0, 0 },
				rShoulder = { -3.3, -36.9, 60.3 },
				rElbow = { 66.3, 0, 0 },
				rWrist = { -59.8, 0, 59.7 },
				lShoulder = { 85.5, -36.8, -47.9 },
				lElbow = { 3.7, 0, 0 },
				rHip = { 77.2, -16, -31 },
				lHip = { 7, -16, 2 },
				rKnee = { 37.8 },
				lKnee = { 32 },
				neck = { -16.3, -20.7, 0 },
			},
			ease = "out",
		},
		-- the foot stamps down in front, the weight follows
		{
			t = 0.45,
			pose = {
				root = { -7, 10, 0, -0.36 },
				waist = { -8, 8, 0 },
				rShoulder = { -10.8, -45.7, 27.7 },
				rElbow = { 99.3, 0, 0 },
				rWrist = { -54.9, 0, 59.6 },
				lShoulder = { 25.1, 35.6, -15.5 },
				lElbow = { 105.9, 0, 0 },
				rHip = { 57.5, -8, -2.8 },
				lHip = { 43.8, -8, -1.5 },
				rKnee = { 42.5 },
				lKnee = { 71.5 },
				neck = { 14.5, -18.5, 0 },
			},
			ease = "in",
		},
		-- steps back
		{
			t = 0.6,
			pose = {
				root = { -2, 3, 0, -0.12 },
				waist = { -3, 3, 0 },
				rShoulder = { -0.9, -5.4, -2 },
				rElbow = { 64.1, 0, 0 },
				rWrist = { -36.4, 0, 21.8 },
				lShoulder = { -28.4, 32.8, -6 },
				lElbow = { 68.4, 0, 0 },
				rHip = { 40.2, -2.4, 0 },
				lHip = { 23.5, -2.4, -0.2 },
				rKnee = { 59 },
				lKnee = { 43 },
				neck = { 5, -6, 0 },
			},
			ease = "inOut",
		},
	},
	recover = 0.35,
	hit = 0.26,
	release = 0.26,
	run = true,
	variants = {
		{
			weapon = "staff",
			keys = {
				-- the right foot draws back, the hips wind right
				{
					t = 0.09,
					pose = {
						root = { -8, -22, 4, -0.22 },
						waist = { -7, -16, 0 },
						rShoulder = { 5.1, 41.1, 57.9 },
						rElbow = { 67.5, 0, 0 },
						rWrist = { -59.7, 0, -59.8 },
						lShoulder = { -25.5, 86.9, -46.3 },
						lElbow = { 2.9, 0, 0 },
						rHip = { 8.8, 17.6, 15 },
						lHip = { 32.8, 17.6, -2.2 },
						rKnee = { 75.2 },
						lKnee = { 58 },
						neck = { 14.4, 38.6, 0 },
					},
					ease = "out",
				},
				-- the sole scrapes the embers up beside the standing leg
				{
					t = 0.165,
					pose = {
						root = { -4, -6, 3, -0.26 },
						waist = { -6, -16, 0 },
						rShoulder = { 36, 33.5, 34.7 },
						rElbow = { 0.5, 0, 0 },
						rWrist = { -36.8, 0, -29.4 },
						lShoulder = { -8, 89.3, -51.2 },
						lElbow = { 12, 0, 0 },
						rHip = { 32.8, 4.8, 0.2 },
						lHip = { 33.5, 4.8, -3.2 },
						rKnee = { 63.8 },
						lKnee = { 62.8 },
						neck = { 9.9, 22.1, 0 },
					},
					ease = "inOut",
				},
				-- the knee drives up
				{
					t = 0.215,
					pose = {
						root = { 2, 4, 2, -0.16 },
						waist = { 0, -14, 0 },
						rShoulder = { 30, 16.9, 24.3 },
						rElbow = { 1.5, 0, 0 },
						rWrist = { -43, 0, -20.5 },
						lShoulder = { -26.8, 69.7, -40.2 },
						lElbow = { 133.6, 0, 0 },
						rHip = { 76.8, -3.2, -12.2 },
						lHip = { 21.5, -3.2, -2.2 },
						rKnee = { 76.8 },
						lKnee = { 47.5 },
						neck = { -2.1, 10.1, 0 },
					},
					ease = "in",
				},
				-- HIT, RELEASE: the sole and the left palm shove the wave out
				{
					t = 0.26,
					pose = {
						root = { 10, 12, 2, -0.06 },
						waist = { 3, -10, 0 },
						rShoulder = { 29.1, -22, 5.4 },
						rElbow = { 4, 0, 0 },
						rWrist = { -55.2, 0, 7.3 },
						lShoulder = { 62.3, -33.8, -41.2 },
						lElbow = { 42.5, 0, 0 },
						rHip = { 76, -9.6, -17.5 },
						lHip = { 7.8, -9.6, -0.5 },
						rKnee = { 37.5 },
						lKnee = { 32.8 },
						neck = { -13.2, -1.9, 0 },
					},
					ease = "linear",
				},
				-- the leg sweeps on to the left
				{
					t = 0.33,
					pose = {
						root = { 12, 20, 1, -0.08 },
						waist = { 5, 0, 0 },
						rShoulder = { 27, -61, 0.7 },
						rElbow = { 3.6, 0, 0 },
						rWrist = { -49.7, 0, 23.9 },
						lShoulder = { 85.5, -36.8, -47.9 },
						lElbow = { 3.7, 0, 0 },
						rHip = { 77.2, -16, -31 },
						lHip = { 7, -16, 2 },
						rKnee = { 37.8 },
						lKnee = { 32 },
						neck = { -16.3, -20.7, 0 },
					},
					ease = "out",
				},
				-- the foot stamps down in front, the weight follows
				{
					t = 0.45,
					pose = {
						root = { -7, 10, 0, -0.36 },
						waist = { -8, 8, 0 },
						rShoulder = { -2.3, -50, 18.1 },
						rElbow = { 63.4, 0, 0 },
						rWrist = { -59, 0, -23.2 },
						lShoulder = { 25.1, 35.6, -15.5 },
						lElbow = { 105.9, 0, 0 },
						rHip = { 57.5, -8, -2.8 },
						lHip = { 43.8, -8, -1.5 },
						rKnee = { 42.5 },
						lKnee = { 71.5 },
						neck = { 14.5, -18.5, 0 },
					},
					ease = "in",
				},
				-- steps back
				{
					t = 0.6,
					pose = {
						root = { -2, 3, 0, -0.12 },
						waist = { -3, 3, 0 },
						rShoulder = { 14.4, -4.7, 8.3 },
						rElbow = { 35.4, 0, 0 },
						rWrist = { -53, 0, -8.8 },
						lShoulder = { -28.4, 32.8, -6 },
						lElbow = { 68.4, 0, 0 },
						rHip = { 40.2, -2.4, 0 },
						lHip = { 23.5, -2.4, -0.2 },
						rKnee = { 59 },
						lKnee = { 43 },
						neck = { 5, -6, 0 },
					},
					ease = "inOut",
				},
			},
		},
	},
}
