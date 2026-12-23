--!strict
-- Glacial Spike v1a (animacje.glacialSpike, R01): the javelin. 0.18 (the loop, castTime): side on, the
-- weight on the back leg, the weapon level over the right shoulder with its head at the target, the straight left hand as the
-- sight; the spear of ice hangs between the two hands. The loop (0.08 s) only strains by a degree. The shot leaves at the
-- loop's end (0.26); 0.275 the hips and the elbow lead, 0.31 thrown over the front leg, the left arm swung back; 0.40
-- through, the back foot off the ground; 0.50 it catches the weight, then the feet step in one after the other.
-- Main keys = wand (FORWARD mount, a long arm), variant staff (UPRIGHT mount, thrown from the shoulder, elbow high).
-- Arms by oszczep.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions.

local Types = require("../SkillMotionTypes")

local variants: { Types.Variant } = {
	{
		weapon = "staff",
		keys = {
			-- the right foot flies back, the weapon rises past the shoulder
			{
				t = 0.09,
				pose = {
					root = { 2, -16, -2, -0.18 },
					waist = { 2, -14, 0 },
					rShoulder = { -12.2, -56.9, -33.7 },
					rElbow = { 88.3, 0, 0 },
					rWrist = { -59.9, 0, 59.8 },
					lShoulder = { -11.5, 10.7, -12.6 },
					lElbow = { 110.5, 0, 0 },
					rHip = { 13, 12.8, 14.5 },
					lHip = { 18.2, 12.8, 1.2 },
					rKnee = { 68.5 },
					lKnee = { 49 },
					neck = { -4.2, 30, 0.4 },
				},
			},
			-- COCKED: the weapon level over the right shoulder, the left hand sights the target
			{
				t = 0.18,
				pose = {
					root = { 8, -36, -6, -0.45 },
					waist = { 6, -30, -4 },
					rShoulder = { 84.3, -60.1, -61.7 },
					rElbow = { 89.3, 0, 0 },
					rWrist = { 59.4, 0, 59.8 },
					lShoulder = { 65.6, 48.2, -15 },
					lElbow = { 38.2, 0, 0 },
					rHip = { -3.8, 28.8, 23 },
					lHip = { 44, 28.8, -6.8 },
					rKnee = { 65.8 },
					lKnee = { 57.8 },
					neck = { -16.1, 66.2, -3.8 },
				},
			},
			-- strain
			{
				t = 0.22,
				pose = {
					root = { 8.3, -36.5, -6, -0.45 },
					waist = { 6.5, -31, -4 },
					rShoulder = { 84.3, -60.1, -61.7 },
					rElbow = { 89.3, 0, 0 },
					rWrist = { 59.4, 0, 59.8 },
					lShoulder = { 65.6, 48.2, -15 },
					lElbow = { 38.2, 0, 0 },
					rHip = { -4, 29.2, 22.8 },
					lHip = { 43.8, 29.2, -7 },
					rKnee = { 65.8 },
					lKnee = { 57.8 },
					neck = { -16.4, 67.9, -4.7 },
				},
			},
			-- the loop closes
			{
				t = 0.26,
				pose = {
					root = { 8, -36, -6, -0.45 },
					waist = { 6, -30, -4 },
					rShoulder = { 84.3, -60.1, -61.7 },
					rElbow = { 89.3, 0, 0 },
					rWrist = { 59.4, 0, 59.8 },
					lShoulder = { 65.6, 48.2, -15 },
					lElbow = { 38.2, 0, 0 },
					rHip = { -3.8, 28.8, 23 },
					lHip = { 44, 28.8, -6.8 },
					rKnee = { 65.8 },
					lKnee = { 57.8 },
					neck = { -16.1, 66.2, -3.8 },
				},
			},
			-- the hips first, the elbow leads
			{
				t = 0.275,
				pose = {
					root = { -3, -14, -3, -0.42 },
					waist = { -2, -8, -2 },
					rShoulder = { 123.1, -21.6, 0.2 },
					rElbow = { 98.5, 0, 0 },
					rWrist = { 59.4, 0, 45.8 },
					lShoulder = { 27.6, 39.4, 4.4 },
					lElbow = { 118.8, 0, 0 },
					rHip = { -0.2, 11.2, 19.2 },
					lHip = { 55.2, 11.2, -0.8 },
					rKnee = { 57 },
					lKnee = { 48.2 },
					neck = { 3.3, 22.3, 6.2 },
				},
			},
			-- THROWN: the arm long across the line of the target
			{
				t = 0.31,
				pose = {
					root = { -13, 12, 2, -0.48 },
					waist = { -14, 23, 0 },
					rShoulder = { 140.3, 7, 43.4 },
					rElbow = { 108.3, 0, 0 },
					rWrist = { 59.7, 0, 5.6 },
					lShoulder = { -22.7, 55.2, 1.6 },
					lElbow = { 133.6, 0, 0 },
					rHip = { 5.2, -9.6, 6.8 },
					lHip = { 71.5, -9.6, -4.2 },
					rKnee = { 60.8 },
					lKnee = { 47.5 },
					neck = { 23.5, -38.5, -13.6 },
				},
			},
			-- through, down to the left
			{
				t = 0.4,
				pose = {
					root = { -18, 16, 3, -0.56 },
					waist = { -18, 29, 0 },
					rShoulder = { 155.1, -1.6, 63.7 },
					rElbow = { 116, 0, 0 },
					rWrist = { 38.4, 0, 20.3 },
					lShoulder = { -14.9, 79.4, 0.4 },
					lElbow = { 137, 0, 0 },
					rHip = { 23.5, -12.8, 8 },
					lHip = { 81.2, -12.8, -5.5 },
					rKnee = { 104.5 },
					lKnee = { 53.2 },
					neck = { 28.2, -52.3, -22.9 },
				},
			},
			-- the back foot catches the weight
			{
				t = 0.5,
				pose = {
					root = { -10, 6, 1, -0.4 },
					waist = { -10, 14, 0 },
					rShoulder = { 18, -117.7, -103.3 },
					rElbow = { 139.5, 0, 0 },
					rWrist = { 59.1, 0, 42.1 },
					lShoulder = { -72.5, 35.9, -3 },
					lElbow = { 124, 0, 0 },
					rHip = { 59.2, -4.8, 3.2 },
					lHip = { 63, -4.8, -3 },
					rKnee = { 67.2 },
					lKnee = { 40.8 },
					neck = { 19.2, -21.2, -5.7 },
				},
			},
			-- the front foot steps back
			{
				t = 0.6,
				pose = {
					root = { -4, 2, 0, -0.2 },
					waist = { -4, 5, 0 },
					rShoulder = { -41.6, -56.2, -86 },
					rElbow = { 103.2, 0, 0 },
					rWrist = { 8.7, 0, 59.5 },
					lShoulder = { -37.3, 3.7, 1.2 },
					lElbow = { 81.2, 0, 0 },
					rHip = { 38.8, -1.6, 2.8 },
					lHip = { 53, -1.6, -1 },
					rKnee = { 45.5 },
					lKnee = { 70 },
					neck = { 8, -7.1, -0.6 },
				},
			},
			-- stands
			{
				t = 0.7,
				pose = {
					root = { 0, 0, 0, -0.05 },
					waist = { -1, 0, 0 },
					rShoulder = { -4.2, -74.2, -32.4 },
					rElbow = { 20.3, 0, 0 },
					rWrist = { -17.8, 0, 41.1 },
					lShoulder = { -23.5, 6.9, -0.1 },
					lElbow = { 43.2, 0, 0 },
					rHip = { 26, 0, 0.8 },
					lHip = { 14.8, 0, 0 },
					rKnee = { 45.8 },
					lKnee = { 30.2 },
					neck = { 1, 0, 0 },
				},
			},
		},
	},
}

local motion: Types.Motion = {
	keys = {
		-- the right foot flies back, the weapon rises past the shoulder
		{
			t = 0.09,
			pose = {
				root = { 2, -16, -2, -0.18 },
				waist = { 2, -14, 0 },
				rShoulder = { -23.5, 3.6, 22.6 },
				rElbow = { 132.9, 0, 0 },
				rWrist = { -59.9, 0, 59.2 },
				lShoulder = { -11.5, 10.7, -12.6 },
				lElbow = { 110.5, 0, 0 },
				rHip = { 13, 12.8, 14.5 },
				lHip = { 18.2, 12.8, 1.2 },
				rKnee = { 68.5 },
				lKnee = { 49 },
				neck = { -4.2, 30, 0.4 },
			},
		},
		-- COCKED: the weapon level over the right shoulder, the left hand sights the target
		{
			t = 0.18,
			pose = {
				root = { 8, -36, -6, -0.45 },
				waist = { 6, -30, -4 },
				rShoulder = { 1, 46.1, 107 },
				rElbow = { 83.5, 0, 0 },
				rWrist = { -59.6, 0, 51.2 },
				lShoulder = { 65.6, 48.2, -15 },
				lElbow = { 38.2, 0, 0 },
				rHip = { -3.8, 28.8, 23 },
				lHip = { 44, 28.8, -6.8 },
				rKnee = { 65.8 },
				lKnee = { 57.8 },
				neck = { -16.1, 66.2, -3.8 },
			},
		},
		-- strain
		{
			t = 0.22,
			pose = {
				root = { 8.3, -36.5, -6, -0.45 },
				waist = { 6.5, -31, -4 },
				rShoulder = { 1, 46.1, 107 },
				rElbow = { 83.5, 0, 0 },
				rWrist = { -59.6, 0, 51.2 },
				lShoulder = { 65.6, 48.2, -15 },
				lElbow = { 38.2, 0, 0 },
				rHip = { -4, 29.2, 22.8 },
				lHip = { 43.8, 29.2, -7 },
				rKnee = { 65.8 },
				lKnee = { 57.8 },
				neck = { -16.4, 67.9, -4.7 },
			},
		},
		-- the loop closes
		{
			t = 0.26,
			pose = {
				root = { 8, -36, -6, -0.45 },
				waist = { 6, -30, -4 },
				rShoulder = { 1, 46.1, 107 },
				rElbow = { 83.5, 0, 0 },
				rWrist = { -59.6, 0, 51.2 },
				lShoulder = { 65.6, 48.2, -15 },
				lElbow = { 38.2, 0, 0 },
				rHip = { -3.8, 28.8, 23 },
				lHip = { 44, 28.8, -6.8 },
				rKnee = { 65.8 },
				lKnee = { 57.8 },
				neck = { -16.1, 66.2, -3.8 },
			},
		},
		-- the hips first, the elbow leads
		{
			t = 0.275,
			pose = {
				root = { -3, -14, -3, -0.42 },
				waist = { -2, -8, -2 },
				rShoulder = { 6, 46, 130 },
				rElbow = { 45, 0, 0 },
				rWrist = { -60, 0, 56 },
				lShoulder = { 27.6, 39.4, 4.4 },
				lElbow = { 118.8, 0, 0 },
				rHip = { -0.2, 11.2, 19.2 },
				lHip = { 55.2, 11.2, -0.8 },
				rKnee = { 57 },
				lKnee = { 48.2 },
				neck = { 3.3, 22.3, 6.2 },
			},
		},
		-- THROWN: the arm long across the line of the target
		{
			t = 0.31,
			pose = {
				root = { -13, 12, 2, -0.48 },
				waist = { -14, 23, 0 },
				rShoulder = { -19, 29, 130 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, 60 },
				lShoulder = { -22.7, 55.2, 1.6 },
				lElbow = { 133.6, 0, 0 },
				rHip = { 5.2, -9.6, 6.8 },
				lHip = { 71.5, -9.6, -4.2 },
				rKnee = { 60.8 },
				lKnee = { 47.5 },
				neck = { 23.5, -38.5, -13.6 },
			},
		},
		-- through, down to the left
		{
			t = 0.4,
			pose = {
				root = { -18, 16, 3, -0.56 },
				waist = { -18, 29, 0 },
				rShoulder = { -17.1, 23, 129.4 },
				rElbow = { 0.1, 0, 0 },
				rWrist = { -59.5, 0, 59.2 },
				lShoulder = { -14.9, 79.4, 0.4 },
				lElbow = { 137, 0, 0 },
				rHip = { 23.5, -12.8, 8 },
				lHip = { 81.2, -12.8, -5.5 },
				rKnee = { 104.5 },
				lKnee = { 53.2 },
				neck = { 28.2, -52.3, -22.9 },
			},
		},
		-- the back foot catches the weight
		{
			t = 0.5,
			pose = {
				root = { -10, 6, 1, -0.4 },
				waist = { -10, 14, 0 },
				rShoulder = { 104.5, 50.4, 44.5 },
				rElbow = { 0.5, 0, 0 },
				rWrist = { -59.8, 0, 59 },
				lShoulder = { -72.5, 35.9, -3 },
				lElbow = { 124, 0, 0 },
				rHip = { 59.2, -4.8, 3.2 },
				lHip = { 63, -4.8, -3 },
				rKnee = { 67.2 },
				lKnee = { 40.8 },
				neck = { 19.2, -21.2, -5.7 },
			},
		},
		-- the front foot steps back
		{
			t = 0.6,
			pose = {
				root = { -4, 2, 0, -0.2 },
				waist = { -4, 5, 0 },
				rShoulder = { 22.7, -7.6, -20.3 },
				rElbow = { 45.2, 0, 0 },
				rWrist = { -45.2, 0, 59.6 },
				lShoulder = { -37.3, 3.7, 1.2 },
				lElbow = { 81.2, 0, 0 },
				rHip = { 38.8, -1.6, 2.8 },
				lHip = { 53, -1.6, -1 },
				rKnee = { 45.5 },
				lKnee = { 70 },
				neck = { 8, -7.1, -0.6 },
			},
		},
		-- stands
		{
			t = 0.7,
			pose = {
				root = { 0, 0, 0, -0.05 },
				waist = { -1, 0, 0 },
				rShoulder = { 2.8, 0.3, -4 },
				rElbow = { 45.8, 0, 0 },
				rWrist = { -34.2, 0, 20 },
				lShoulder = { -23.5, 6.9, -0.1 },
				lElbow = { 43.2, 0, 0 },
				rHip = { 26, 0, 0.8 },
				lHip = { 14.8, 0, 0 },
				rKnee = { 45.8 },
				lKnee = { 30.2 },
				neck = { 1, 0, 0 },
			},
		},
	},
	recover = 0.27,
	loop = { from = 0.18, to = 0.26 },
	smooth = true,
	run = true,
	variants = variants,
}

return motion
