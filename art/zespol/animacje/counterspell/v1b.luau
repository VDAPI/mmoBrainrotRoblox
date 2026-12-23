--!strict
-- Counterspell v1b (animacje.counterspell, R01): the conductor's cut-off. 0.085: tall on
-- the left foot, both arms crossed before the chest, the weapon over the left shoulder. 0.16 (release): the arms are cut apart
-- to both sides, the weapon sweeps through the line of the target and fires, both feet drop into a wide squat. 0.215: the
-- left hand is cut down below the chest, the weapon stops a little right of the target, the body opens after it. Until 0.29: silence, nothing moves. 0.395: the arms sink.
-- Main keys = wand (FORWARD mount); variant staff (UPRIGHT mount). `run`: on the move the arms and the waist play it alone.
-- Arms by palm.py (stormArmor/burza.py), then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions.

return {
	keys = {
		-- windup: both arms crossed on the chest, tall on the left foot
		{
			t = 0.085,
			pose = {
				root = { 2, 8, 2, 0.02 },
				waist = { -6, 16, 0 },
				rShoulder = { 8.9, 36.5, 34.1 },
				rElbow = { 94.7, 0, 0 },
				rWrist = { -60, 0, 2.8 },
				lShoulder = { 79.7, -67, -15.9 },
				lElbow = { 4, 0, 0 },
				lWrist = { 0, 0, 0 },
				rHip = { 27.6, -16.3, 7.3 },
				lHip = { 28.2, 2.1, -4 },
				rKnee = { 63.1 },
				lKnee = { 49.8 },
				neck = { 3.2, -24, 0 },
			},
			ease = "out",
		},
		-- RELEASE: both arms cut apart, the weapon through the target, both feet wide
		{
			t = 0.16,
			pose = {
				root = { -3, 0, 0, -0.34 },
				waist = { -2, 2, 0 },
				rShoulder = { 8.8, 1.4, 84.2 },
				rElbow = { 64.1, 0, 0 },
				rWrist = { -59.9, 0, 6.5 },
				lShoulder = { 47.8, 23.1, -48.1 },
				lElbow = { 41.9, 0, 0 },
				lWrist = { 20, 0, 0 },
				rHip = { 55.2, -15.7, 31.9 },
				lHip = { 58.5, 19.9, -26 },
				rKnee = { 78 },
				lKnee = { 80.1 },
				neck = { 5, -2, 0 },
			},
			ease = "in",
		},
		-- the cut runs out to the sides
		{
			t = 0.215,
			pose = {
				root = { -2, -10, 0, -0.44 },
				waist = { 5, -24, 0 },
				rShoulder = { 7.2, 62.7, 85.9 },
				rElbow = { 11, 0, 0 },
				rWrist = { -53.9, 0, 2.1 },
				lShoulder = { 12.2, 70.9, -49.7 },
				lElbow = { 68.2, 0, 0 },
				lWrist = { 40, 0, 0 },
				rHip = { 60.1, 3, 39.5 },
				lHip = { 61.9, 19.9, -35.8 },
				rKnee = { 85.8 },
				lKnee = { 90.7 },
				neck = { -2.2, 34, 0 },
			},
			ease = "out",
		},
		-- silence: held
		{
			t = 0.29,
			pose = {
				root = { -2, -11, 0, -0.45 },
				waist = { 5, -25, 0 },
				rShoulder = { 7.8, 61.4, 85.2 },
				rElbow = { 17.1, 0, 0 },
				rWrist = { -56.9, 0, 3.5 },
				lShoulder = { 7.7, 71.3, -54.8 },
				lElbow = { 68.5, 0, 0 },
				lWrist = { 40, 0, 0 },
				rHip = { 60.6, 4.9, 40.3 },
				lHip = { 62.3, 19.7, -36.9 },
				rKnee = { 86.5 },
				lKnee = { 91.6 },
				neck = { -2.1, 36, 0 },
			},
			ease = "linear",
		},
		-- the arms sink
		{
			t = 0.395,
			pose = {
				root = { 0, -2, 0, -0.16 },
				waist = { -2, -3, 0 },
				rShoulder = { 6.8, -11.6, 9.2 },
				rElbow = { 46.1, 0, 0 },
				rWrist = { -36.9, 0, -7.5 },
				lShoulder = { -22.7, 42.2, -12.8 },
				lElbow = { 58.3, 0, 0 },
				lWrist = { 0, 0, 0 },
				rHip = { 47, -5.8, 8.5 },
				lHip = { 46.9, 11.2, -6.6 },
				rKnee = { 76.8 },
				lKnee = { 77.9 },
				neck = { 2, 5, 0 },
			},
			ease = "inOut",
		},
	},
	recover = 0.21,
	release = 0.16,
	run = true,
	variants = {
		{
			weapon = "staff",
			keys = {
				-- windup: both arms crossed on the chest, tall on the left foot
				{
					t = 0.085,
					pose = {
						root = { 2, 8, 2, 0.02 },
						waist = { -6, 16, 0 },
						rShoulder = { -125.7, 177.5, 23.5 },
						rElbow = { 90.9, 0, 0 },
						rWrist = { 59.8, 0, 7.9 },
						lShoulder = { 79.7, -67, -15.9 },
						lElbow = { 4, 0, 0 },
						lWrist = { 0, 0, 0 },
						rHip = { 27.6, -16.3, 7.3 },
						lHip = { 28.2, 2.1, -4 },
						rKnee = { 63.1 },
						lKnee = { 49.8 },
						neck = { 3.2, -24, 0 },
					},
					ease = "out",
				},
				-- RELEASE: both arms cut apart, the weapon through the target, both feet wide
				{
					t = 0.16,
					pose = {
						root = { -3, 0, 0, -0.34 },
						waist = { -2, 2, 0 },
						rShoulder = { -155.9, 49, 61.4 },
						rElbow = { 89.4, 0, 0 },
						rWrist = { 59.9, 0, -21.2 },
						lShoulder = { 47.8, 23.1, -48.1 },
						lElbow = { 41.9, 0, 0 },
						lWrist = { 20, 0, 0 },
						rHip = { 55.2, -15.7, 31.9 },
						lHip = { 58.5, 19.9, -26 },
						rKnee = { 78 },
						lKnee = { 80.1 },
						neck = { 5, -2, 0 },
					},
					ease = "in",
				},
				-- the cut runs out to the sides
				{
					t = 0.215,
					pose = {
						root = { -2, -10, 0, -0.44 },
						waist = { 5, -24, 0 },
						rShoulder = { -165.9, 73, 75.4 },
						rElbow = { 85.4, 0, 0 },
						rWrist = { 59.9, 0, -8.2 },
						lShoulder = { 12.2, 70.9, -49.7 },
						lElbow = { 68.2, 0, 0 },
						lWrist = { 40, 0, 0 },
						rHip = { 60.1, 3, 39.5 },
						lHip = { 61.9, 19.9, -35.8 },
						rKnee = { 85.8 },
						lKnee = { 90.7 },
						neck = { -2.2, 34, 0 },
					},
					ease = "out",
				},
				-- silence: held
				{
					t = 0.29,
					pose = {
						root = { -2, -11, 0, -0.45 },
						waist = { 5, -25, 0 },
						rShoulder = { -160.6, 77, 68.3 },
						rElbow = { 87.4, 0, 0 },
						rWrist = { 59.8, 0, -15.9 },
						lShoulder = { 7.7, 71.3, -54.8 },
						lElbow = { 68.5, 0, 0 },
						lWrist = { 40, 0, 0 },
						rHip = { 60.6, 4.9, 40.3 },
						lHip = { 62.3, 19.7, -36.9 },
						rKnee = { 86.5 },
						lKnee = { 91.6 },
						neck = { -2.1, 36, 0 },
					},
					ease = "linear",
				},
				-- the arms sink
				{
					t = 0.395,
					pose = {
						root = { 0, -2, 0, -0.16 },
						waist = { -2, -3, 0 },
						rShoulder = { -51.2, 83.4, 45.2 },
						rElbow = { 44.1, 0, 0 },
						rWrist = { 37.1, 0, -39.5 },
						lShoulder = { -22.7, 42.2, -12.8 },
						lElbow = { 58.3, 0, 0 },
						lWrist = { 0, 0, 0 },
						rHip = { 47, -5.8, 8.5 },
						lHip = { 46.9, 11.2, -6.6 },
						rKnee = { 76.8 },
						lKnee = { 77.9 },
						neck = { 2, 5, 0 },
					},
					ease = "inOut",
				},
			},
		},
	},
}
