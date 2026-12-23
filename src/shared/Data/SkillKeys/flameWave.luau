--!strict
-- Flame Wave v1a (animacje.flameWave, R01): the fire scythe. 0.07-0.115: the right foot steps out wide, the weapon falls
-- out to the right, the left hand points into the cone. 0.155: loaded over the right knee, the left foot on its way.
-- 0.19: it plants, the hips turn first, 0.225 the head comes round the right side at hip height. 0.26 (hit, release):
-- very low, the head cuts across the middle of the cone, left of the body from behind, the left arm thrown out to the
-- left. 0.30-0.37: the cut runs on past the left edge of the cone, still below the waist, the weight over the left knee.
-- 0.48 rises, 0.6 the left foot steps back. Main keys = wand (FORWARD mount: the straight arm is the scythe's shaft);
-- variant staff (UPRIGHT mount: the shaft level in front of the hips). `run`: on the move the arms and the waist play it
-- alone. The staff is loaded behind the hips and comes round outside the right leg. Arms by ramiona2.py, then
-- tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions.

local Types = require("../SkillMotionTypes")

local variants: { Types.Variant } = {
	{
		weapon = "staff",
		keys = {
			-- the right foot in the air, the scythe falls to the right
			{
				t = 0.07,
				pose = {
					root = { 0, -12, 0, -0.26 },
					waist = { -3, -20, 0 },
					rShoulder = { -54.8, 63.3, 44.5 },
					rElbow = { 51.6, 0, 0 },
					rWrist = { 59.1, 0, -46.7 },
					lShoulder = { -7.5, 15.6, 2 },
					lElbow = { 111.6, 0, 0 },
					rHip = { 29.5, 9.6, 28.5 },
					lHip = { 26.2, 9.6, -2.5 },
					rKnee = { 71 },
					lKnee = { 59.8 },
					neck = { 2.5, 32, 0 },
				},
				ease = "out",
			},
			-- it lands wide
			{
				t = 0.115,
				pose = {
					root = { -3, -17, 0, -0.46 },
					waist = { -6, -27, 0 },
					rShoulder = { -82.9, 89.3, 29.6 },
					rElbow = { 86.6, 0, 0 },
					rWrist = { 59.9, 0, -14.6 },
					lShoulder = { -14.9, 35.2, -4.8 },
					lElbow = { 140, 0, 0 },
					rHip = { 27.2, 13.6, 33.2 },
					lHip = { 41.8, 13.6, -4 },
					rKnee = { 57.5 },
					lKnee = { 85.2 },
					neck = { 7.2, 44.4, 0 },
				},
				ease = "in",
			},
			-- loaded over the right knee, the left foot on its way
			{
				t = 0.155,
				pose = {
					root = { -5, -20, 0, -0.55 },
					waist = { -9, -28, 0 },
					rShoulder = { -85.8, 89, 23.7 },
					rElbow = { 91, 0, 0 },
					rWrist = { 59.9, 0, -18.3 },
					lShoulder = { 1.2, 56.9, -24.8 },
					lElbow = { 140, 0, 0 },
					rHip = { 35.2, 16, 37.8 },
					lHip = { 71, 16, -31.8 },
					rKnee = { 65.5 },
					lKnee = { 97.2 },
					neck = { 10.7, 49, 0 },
				},
				ease = "out",
			},
			-- the left foot plants, the hips turn first
			{
				t = 0.19,
				pose = {
					root = { -7, -8, 0, -0.6 },
					waist = { -12, -24, 0 },
					rShoulder = { -83.9, 89.8, 24.1 },
					rElbow = { 84.8, 0, 0 },
					rWrist = { 60, 0, -27.4 },
					lShoulder = { -4.2, 74.9, -42 },
					lElbow = { 139.9, 0, 0 },
					rHip = { 35, 6.4, 37.8 },
					lHip = { 65.2, 6.4, -31.2 },
					rKnee = { 69.8 },
					lKnee = { 59.8 },
					neck = { 17, 33.4, 0 },
				},
				ease = "in",
			},
			-- the head comes round low
			{
				t = 0.225,
				pose = {
					root = { -10, 2, 0, -0.7 },
					waist = { -14, -11, 0 },
					rShoulder = { -89.9, 85.8, 40.1 },
					rElbow = { 83.8, 0, 0 },
					rWrist = { 60, 0, -35.4 },
					lShoulder = { -6.3, 89.8, -76.5 },
					lElbow = { 111.1, 0, 0 },
					rHip = { 38, -1.6, 39.5 },
					lHip = { 76.8, -1.6, -33 },
					rKnee = { 77.2 },
					lKnee = { 65.2 },
					neck = { 23.8, 9.7, 0 },
				},
				ease = "linear",
			},
			-- HIT, RELEASE: the head cuts across the middle of the cone
			{
				t = 0.26,
				pose = {
					root = { -11, 12, 3, -0.84 },
					waist = { -14, 8, 0 },
					rShoulder = { -89.9, 86.8, 64.1 },
					rElbow = { 89.8, 0, 0 },
					rWrist = { 60, 0, -35.4 },
					lShoulder = { 5.7, 85.9, -55.6 },
					lElbow = { 103.4, 0, 0 },
					rHip = { 35.8, -9.6, 37.2 },
					lHip = { 92.5, -9.6, -39.8 },
					rKnee = { 84.2 },
					lKnee = { 73.5 },
					neck = { 23.1, -22.3, 0 },
				},
				ease = "linear",
			},
			-- the cut runs on to the left edge
			{
				t = 0.3,
				pose = {
					root = { -11, 17, 4, -0.82 },
					waist = { -12, 19, 0 },
					rShoulder = { -89.9, 73.8, 80.1 },
					rElbow = { 88.8, 0, 0 },
					rWrist = { 60, 0, -45.4 },
					lShoulder = { 24.2, 66.6, -36.8 },
					lElbow = { 102.4, 0, 0 },
					rHip = { 31, -13.6, 33 },
					lHip = { 92, -13.6, -39.2 },
					rKnee = { 81.5 },
					lKnee = { 70.5 },
					neck = { 18.8, -38.8, 0 },
				},
				ease = "linear",
			},
			-- the end of the arc, the weight over the left knee
			{
				t = 0.37,
				pose = {
					root = { -8, 19, 5, -0.74 },
					waist = { -8, 25, 0 },
					rShoulder = { -89.9, 66.2, 92.5 },
					rElbow = { 93.9, 0, 0 },
					rWrist = { 59.9, 0, -52.6 },
					lShoulder = { 26.3, 49.7, -28.3 },
					lElbow = { 103.8, 0, 0 },
					rHip = { 24.2, -15.2, 29 },
					lHip = { 82.8, -15.2, -37 },
					rKnee = { 75 },
					lKnee = { 63.8 },
					neck = { 11.5, -45.6, 0 },
				},
				ease = "out",
			},
			-- rises, the head comes up in front
			{
				t = 0.48,
				pose = {
					root = { -5, 12, 3, -0.42 },
					waist = { -6, 15, 0 },
					rShoulder = { -73.2, 57.4, 91.3 },
					rElbow = { 83.9, 0, 0 },
					rWrist = { 36.9, 0, -55.7 },
					lShoulder = { -13.5, 54.8, -20.1 },
					lElbow = { 103.4, 0, 0 },
					rHip = { 25.8, -9.6, 23.2 },
					lHip = { 52.8, -9.6, -27.8 },
					rKnee = { 72.5 },
					lKnee = { 34.5 },
					neck = { 9.6, -27.6, 0 },
				},
				ease = "inOut",
			},
			-- the left foot steps back
			{
				t = 0.6,
				pose = {
					root = { -2, 4, 1, -0.16 },
					waist = { -3, 5, 0 },
					rShoulder = { -33.2, 58.3, 44.5 },
					rElbow = { 57.5, 0, 0 },
					rWrist = { -8.3, 0, -44.4 },
					lShoulder = { -28, 39.1, -9 },
					lElbow = { 66.8, 0, 0 },
					rHip = { 19.5, -3.2, 6 },
					lHip = { 43.5, -3.2, -11.5 },
					rKnee = { 44.5 },
					lKnee = { 61 },
					neck = { 4.9, -9.1, 0 },
				},
				ease = "inOut",
			},
		},
	},
}

local motion: Types.Motion = {
	keys = {
		-- the right foot in the air, the scythe falls to the right
		{
			t = 0.07,
			pose = {
				root = { 0, -12, 0, -0.26 },
				waist = { -3, -20, 0 },
				rShoulder = { 11.8, -58.7, -9.6 },
				rElbow = { 52.4, 0, 0 },
				rWrist = { -55, 0, -33.9 },
				lShoulder = { -1.6, 3.2, -0.1 },
				lElbow = { 100.1, 0, 0 },
				rHip = { 29.5, 9.6, 28.5 },
				lHip = { 26.2, 9.6, -2.5 },
				rKnee = { 71 },
				lKnee = { 59.8 },
				neck = { 2.5, 32, 0 },
			},
			ease = "out",
		},
		-- it lands wide
		{
			t = 0.115,
			pose = {
				root = { -3, -17, 0, -0.46 },
				waist = { -6, -27, 0 },
				rShoulder = { 17.3, -81.7, -23.4 },
				rElbow = { 37.7, 0, 0 },
				rWrist = { -60, 0, -54.3 },
				lShoulder = { -10.9, 5.5, -19.7 },
				lElbow = { 121.1, 0, 0 },
				rHip = { 27.2, 13.6, 33.2 },
				lHip = { 41.8, 13.6, -4 },
				rKnee = { 57.5 },
				lKnee = { 85.2 },
				neck = { 7.2, 44.4, 0 },
			},
			ease = "in",
		},
		-- loaded over the right knee, the left foot on its way
		{
			t = 0.155,
			pose = {
				root = { -5, -20, 0, -0.55 },
				waist = { -9, -28, 0 },
				rShoulder = { 13.5, -89.7, -28.5 },
				rElbow = { 32.6, 0, 0 },
				rWrist = { -59.8, 0, -59.1 },
				lShoulder = { -14.2, 26.9, -41 },
				lElbow = { 139.9, 0, 0 },
				rHip = { 35.2, 16, 37.8 },
				lHip = { 71, 16, -31.8 },
				rKnee = { 65.5 },
				lKnee = { 97.2 },
				neck = { 10.7, 49, 0 },
			},
			ease = "out",
		},
		-- the left foot plants, the hips turn first
		{
			t = 0.19,
			pose = {
				root = { -7, -8, 0, -0.6 },
				waist = { -12, -24, 0 },
				rShoulder = { 54.3, -58, -13.3 },
				rElbow = { 0.8, 0, 0 },
				rWrist = { -59.8, 0, -42.3 },
				lShoulder = { -5.1, 70.8, -59 },
				lElbow = { 139.7, 0, 0 },
				rHip = { 35, 6.4, 37.8 },
				lHip = { 65.2, 6.4, -31.2 },
				rKnee = { 69.8 },
				lKnee = { 59.8 },
				neck = { 17, 33.4, 0 },
			},
			ease = "in",
		},
		-- the head comes round low
		{
			t = 0.225,
			pose = {
				root = { -10, 2, 0, -0.7 },
				waist = { -14, -11, 0 },
				rShoulder = { 61.8, -16.1, 8.9 },
				rElbow = { 3.8, 0, 0 },
				rWrist = { -59.9, 0, -59.8 },
				lShoulder = { -6.3, 89.8, -76.5 },
				lElbow = { 111.1, 0, 0 },
				rHip = { 38, -1.6, 39.5 },
				lHip = { 76.8, -1.6, -33 },
				rKnee = { 77.2 },
				lKnee = { 65.2 },
				neck = { 23.8, 9.7, 0 },
			},
			ease = "linear",
		},
		-- HIT, RELEASE: the head cuts across the middle of the cone
		{
			t = 0.26,
			pose = {
				root = { -11, 12, 3, -0.84 },
				waist = { -14, 8, 0 },
				rShoulder = { 76.7, 14.9, 12.2 },
				rElbow = { 0.2, 0, 0 },
				rWrist = { -59.7, 0, -59.8 },
				lShoulder = { 5.7, 85.9, -55.6 },
				lElbow = { 103.4, 0, 0 },
				rHip = { 35.8, -9.6, 37.2 },
				lHip = { 92.5, -9.6, -39.8 },
				rKnee = { 84.2 },
				lKnee = { 73.5 },
				neck = { 23.1, -22.3, 0 },
			},
			ease = "linear",
		},
		-- the cut runs on to the left edge
		{
			t = 0.3,
			pose = {
				root = { -11, 17, 4, -0.82 },
				waist = { -12, 19, 0 },
				rShoulder = { 67.1, 73.8, 59.6 },
				rElbow = { 0.3, 0, 0 },
				rWrist = { -59.7, 0, -59.1 },
				lShoulder = { 24.2, 66.6, -36.8 },
				lElbow = { 102.4, 0, 0 },
				rHip = { 31, -13.6, 33 },
				lHip = { 92, -13.6, -39.2 },
				rKnee = { 81.5 },
				lKnee = { 70.5 },
				neck = { 18.8, -38.8, 0 },
			},
			ease = "linear",
		},
		-- the end of the arc, the weight over the left knee
		{
			t = 0.37,
			pose = {
				root = { -8, 19, 5, -0.74 },
				waist = { -8, 25, 0 },
				rShoulder = { 52.3, 86.9, 64.7 },
				rElbow = { 0.2, 0, 0 },
				rWrist = { -59.9, 0, -42.6 },
				lShoulder = { 26.3, 49.7, -28.3 },
				lElbow = { 103.8, 0, 0 },
				rHip = { 24.2, -15.2, 29 },
				lHip = { 82.8, -15.2, -37 },
				rKnee = { 75 },
				lKnee = { 63.8 },
				neck = { 11.5, -45.6, 0 },
			},
			ease = "out",
		},
		-- rises, the head comes up in front
		{
			t = 0.48,
			pose = {
				root = { -5, 12, 3, -0.42 },
				waist = { -6, 15, 0 },
				rShoulder = { 37.7, 30.1, 27.4 },
				rElbow = { 44.7, 0, 0 },
				rWrist = { -51.6, 0, -48.1 },
				lShoulder = { -13.5, 54.8, -20.1 },
				lElbow = { 103.4, 0, 0 },
				rHip = { 25.8, -9.6, 23.2 },
				lHip = { 52.8, -9.6, -27.8 },
				rKnee = { 72.5 },
				lKnee = { 34.5 },
				neck = { 9.6, -27.6, 0 },
			},
			ease = "inOut",
		},
		-- the left foot steps back
		{
			t = 0.6,
			pose = {
				root = { -2, 4, 1, -0.16 },
				waist = { -3, 5, 0 },
				rShoulder = { 6, -3.5, 7.1 },
				rElbow = { 55.7, 0, 0 },
				rWrist = { -28.4, 0, -41.9 },
				lShoulder = { -28, 39.1, -9 },
				lElbow = { 66.8, 0, 0 },
				rHip = { 19.5, -3.2, 6 },
				lHip = { 43.5, -3.2, -11.5 },
				rKnee = { 44.5 },
				lKnee = { 61 },
				neck = { 4.9, -9.1, 0 },
			},
			ease = "inOut",
		},
	},
	recover = 0.35,
	hit = 0.26,
	release = 0.26,
	run = true,
	variants = variants,
}

return motion
