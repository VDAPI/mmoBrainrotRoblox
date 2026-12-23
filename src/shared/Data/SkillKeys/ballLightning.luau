--!strict
-- Ball Lightning v1b (animacje.ballLightning, R01): the boulder. 0.14: the left hand winds the ball up over the belly, the right foot goes
-- far back. 0.23: side on, coiled low behind it, the left arm folded against the load, the weapon braced behind (the staff's butt on
-- the ground). 0.31: the hips shove first, the arm still gives. 0.38 (release): the lowest and longest shove, the left arm straight
-- at the target, one line from the back foot to the palm. 0.46: the ball rolls away; 0.57: with nothing left to lean on the mage
-- falls a step after it, the right foot passes. 0.68-0.78: gathers, stands.
-- Main keys = wand (FORWARD mount), variant staff (UPRIGHT mount).
-- Arms by pyroblast/pozoga.py, then tools/anim/film/kin.py from v1b.spec.py; joints as in Data/SkillMotions.

local Types = require("../SkillMotionTypes")

local variants: { Types.Variant } = {
	{
		weapon = "staff",
		keys = {
			-- softens, the right foot goes back
			{
				t = 0.06,
				pose = {
					root = { -2, -6, 0, -0.05 },
					waist = { -6, -8, 0 },
					rShoulder = { -10.5, 28.1, 46.1 },
					rElbow = { 69.7, 0, 0 },
					rWrist = { -60, 0, -49.8 },
					lShoulder = { 1.8, 9.2, -8.7 },
					lElbow = { 67.2, 0, 0 },
					lWrist = { 1.7, 0, -0.1 },
					rHip = { 32.6, 2.8, 13.2 },
					lHip = { 38.9, 11.8, -0.4 },
					rKnee = { 96 },
					lKnee = { 64.6 },
					neck = { 7.8, 14.1, 1.7 },
				},
			},
			-- the left hand winds the ball up
			{
				t = 0.14,
				pose = {
					root = { -3, -18, 0, -0.42 },
					waist = { -8, -18, 0 },
					rShoulder = { -15, 38.6, 55 },
					rElbow = { 69.9, 0, 0 },
					rWrist = { -60, 0, -60 },
					lShoulder = { 40.6, 9.5, -10 },
					lElbow = { 73, 0, 0 },
					lWrist = { 1.7, 0, -0.1 },
					rHip = { 18.5, 3.4, 31.7 },
					lHip = { 64, 20.4, -8.6 },
					rKnee = { 88.7 },
					lKnee = { 94.1 },
					neck = { 1.3, 35.7, 5.6 },
				},
			},
			-- COILED behind the load
			{
				t = 0.23,
				pose = {
					root = { -4, -30, -2, -0.6 },
					waist = { -6, -26, 0 },
					rShoulder = { 12.8, 70, 61.4 },
					rElbow = { 0, 0, 0 },
					rWrist = { -57.7, 0, -51.4 },
					lShoulder = { -13.5, 22.6, -5.5 },
					lElbow = { 109.9, 0, 0 },
					lWrist = { 2.8, 0, -0.2 },
					rHip = { 25.9, 24.2, 41 },
					lHip = { 72.1, 34.4, -6.1 },
					rKnee = { 104.7 },
					lKnee = { 75.6 },
					neck = { 5.8, 56.5, 8.2 },
				},
			},
			-- the hips shove, the arm still gives
			{
				t = 0.31,
				pose = {
					root = { -24, -20, 2, -0.7 },
					waist = { -14, -16, 0 },
					rShoulder = { -4, 9.2, 45.1 },
					rElbow = { 68.5, 0, 0 },
					rWrist = { -60, 0, -38.3 },
					lShoulder = { 37.6, 24.7, -12.4 },
					lElbow = { 99.8, 0, 0 },
					lWrist = { 2.4, 0, -0.2 },
					rHip = { 44.4, 13.5, 42.8 },
					lHip = { 100.1, -3, -32.9 },
					rKnee = { 106.2 },
					lKnee = { 80.4 },
					neck = { 34.1, 41.8, 17.2 },
				},
			},
			-- RELEASE: the longest, lowest shove, one line from the back foot to the palm
			{
				t = 0.38,
				pose = {
					root = { -36, -10, 4, -0.84 },
					waist = { -22, -8, 2 },
					rShoulder = { -6, -38.4, 14.3 },
					rElbow = { 77.2, 0, 0 },
					rWrist = { -60, 0, -23.9 },
					lShoulder = { 118.5, 16.4, -9.7 },
					lElbow = { 37.7, 0, 0 },
					lWrist = { 0.7, 0, -0.1 },
					rHip = { 53, -3.6, 37 },
					lHip = { 119.6, 11.1, -8.7 },
					rKnee = { 108.5 },
					lKnee = { 85.6 },
					neck = { 57.5, 23.4, 12.3 },
				},
			},
			-- the ball rolls out of the palm
			{
				t = 0.46,
				pose = {
					root = { -31, -8, 3, -0.74 },
					waist = { -18, -6, 1 },
					rShoulder = { 2.4, -55.9, 6.4 },
					rElbow = { 60.2, 0, 0 },
					rWrist = { -60, 0, -15.3 },
					lShoulder = { 112.1, 14.4, -9.5 },
					lElbow = { 36.8, 0, 0 },
					lWrist = { 0.7, 0, -0.1 },
					rHip = { 47.7, -6.8, 33.1 },
					lHip = { 107.9, 8.6, -9.3 },
					rKnee = { 104.5 },
					lKnee = { 77.5 },
					neck = { 48.8, 16.5, 7.1 },
				},
			},
			-- falls a step after it
			{
				t = 0.57,
				pose = {
					root = { -16, 0, 0, -0.44 },
					waist = { -14, 0, 0 },
					rShoulder = { 16.3, 7.8, 56.6 },
					rElbow = { 50, 0, 0 },
					rWrist = { -60, 0, -60 },
					lShoulder = { 69.3, 9.3, -12.2 },
					lElbow = { 55.3, 0, 0 },
					lWrist = { 1.3, 0, -0.1 },
					rHip = { 54.3, -1.1, 14.2 },
					lHip = { 74.8, 9.9, -0.6 },
					rKnee = { 111.4 },
					lKnee = { 52.4 },
					neck = { 30, 0, 0 },
				},
			},
			-- gathers
			{
				t = 0.68,
				pose = {
					root = { -5, 0, 0, -0.24 },
					waist = { -7, 0, 0 },
					rShoulder = { 3.2, 19.6, 47.6 },
					rElbow = { 55.9, 0, 0 },
					rWrist = { -60, 0, -52.1 },
					lShoulder = { 6.9, 10.7, -12.2 },
					lElbow = { 61.3, 0, 0 },
					lWrist = { 1.5, 0, -0.1 },
					rHip = { 57.7, -7.3, 0.9 },
					lHip = { 56.4, 10.3, 0.3 },
					rKnee = { 80.5 },
					lKnee = { 77.8 },
					neck = { 12, 0, 0 },
				},
			},
			-- stands
			{
				t = 0.78,
				pose = {
					root = { 0, 0, 0, -0.05 },
					waist = { -1, 0, 0 },
					rShoulder = { 6.8, 26.3, 31.8 },
					rElbow = { 43.1, 0, 0 },
					rWrist = { -60, 0, -36 },
					lShoulder = { -16.7, 2.2, -4.5 },
					lElbow = { 40, 0, 0 },
					lWrist = { 1.1, 0, 0 },
					rHip = { 36.9, -5.6, 0.7 },
					lHip = { 36.9, 5.6, -0.7 },
					rKnee = { 63.2 },
					lKnee = { 63.2 },
					neck = { 1, 0, 0 },
				},
			},
		},
	},
}

local motion: Types.Motion = {
	keys = {
		-- softens, the right foot goes back
		{
			t = 0.06,
			pose = {
				root = { -2, -6, 0, -0.05 },
				waist = { -6, -8, 0 },
				rShoulder = { 0.6, -7.4, 6.3 },
				rElbow = { 62.3, 0, 0 },
				rWrist = { -50.8, 0, 0 },
				lShoulder = { 1.8, 9.2, -8.7 },
				lElbow = { 67.2, 0, 0 },
				lWrist = { 1.7, 0, -0.1 },
				rHip = { 32.6, 2.8, 13.2 },
				lHip = { 38.9, 11.8, -0.4 },
				rKnee = { 96 },
				lKnee = { 64.6 },
				neck = { 7.8, 14.1, 1.7 },
			},
		},
		-- the left hand winds the ball up
		{
			t = 0.14,
			pose = {
				root = { -3, -18, 0, -0.42 },
				waist = { -8, -18, 0 },
				rShoulder = { 15.1, -10.4, 7.3 },
				rElbow = { 66.2, 0, 0 },
				rWrist = { -60, 0, -0.1 },
				lShoulder = { 40.6, 9.5, -10 },
				lElbow = { 73, 0, 0 },
				lWrist = { 1.7, 0, -0.1 },
				rHip = { 18.5, 3.4, 31.7 },
				lHip = { 64, 20.4, -8.6 },
				rKnee = { 88.7 },
				lKnee = { 94.1 },
				neck = { 1.3, 35.7, 5.6 },
			},
		},
		-- COILED behind the load
		{
			t = 0.23,
			pose = {
				root = { -4, -30, -2, -0.6 },
				waist = { -6, -26, 0 },
				rShoulder = { 23, -21.1, 30 },
				rElbow = { 30.4, 0, 0 },
				rWrist = { -60, 0, 8.5 },
				lShoulder = { -13.5, 22.6, -5.5 },
				lElbow = { 109.9, 0, 0 },
				lWrist = { 2.8, 0, -0.2 },
				rHip = { 25.9, 24.2, 41 },
				lHip = { 72.1, 34.4, -6.1 },
				rKnee = { 104.7 },
				lKnee = { 75.6 },
				neck = { 5.8, 56.5, 8.2 },
			},
		},
		-- the hips shove, the arm still gives
		{
			t = 0.31,
			pose = {
				root = { -24, -20, 2, -0.7 },
				waist = { -14, -16, 0 },
				rShoulder = { 38.1, -22.8, 29.1 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, 9 },
				lShoulder = { 37.6, 24.7, -12.4 },
				lElbow = { 99.8, 0, 0 },
				lWrist = { 2.4, 0, -0.2 },
				rHip = { 44.4, 13.5, 42.8 },
				lHip = { 100.1, -3, -32.9 },
				rKnee = { 106.2 },
				lKnee = { 80.4 },
				neck = { 34.1, 41.8, 17.2 },
			},
		},
		-- RELEASE: the longest, lowest shove, one line from the back foot to the palm
		{
			t = 0.38,
			pose = {
				root = { -36, -10, 4, -0.84 },
				waist = { -22, -8, 2 },
				rShoulder = { 31.4, -31.8, 15.7 },
				rElbow = { 0, 0, 0 },
				rWrist = { -58.8, 0, 10.3 },
				lShoulder = { 118.5, 16.4, -9.7 },
				lElbow = { 37.7, 0, 0 },
				lWrist = { 0.7, 0, -0.1 },
				rHip = { 53, -3.6, 37 },
				lHip = { 119.6, 11.1, -8.7 },
				rKnee = { 108.5 },
				lKnee = { 85.6 },
				neck = { 57.5, 23.4, 12.3 },
			},
		},
		-- the ball rolls out of the palm
		{
			t = 0.46,
			pose = {
				root = { -31, -8, 3, -0.74 },
				waist = { -18, -6, 1 },
				rShoulder = { 22, -43.7, 14.8 },
				rElbow = { 10.2, 0, 0 },
				rWrist = { -60, 0, 14.7 },
				lShoulder = { 112.1, 14.4, -9.5 },
				lElbow = { 36.8, 0, 0 },
				lWrist = { 0.7, 0, -0.1 },
				rHip = { 47.7, -6.8, 33.1 },
				lHip = { 107.9, 8.6, -9.3 },
				rKnee = { 104.5 },
				lKnee = { 77.5 },
				neck = { 48.8, 16.5, 7.1 },
			},
		},
		-- falls a step after it
		{
			t = 0.57,
			pose = {
				root = { -16, 0, 0, -0.44 },
				waist = { -14, 0, 0 },
				rShoulder = { 11, -72.6, -4.9 },
				rElbow = { 55, 0, 0 },
				rWrist = { -56, 0, -0.1 },
				lShoulder = { 69.3, 9.3, -12.2 },
				lElbow = { 55.3, 0, 0 },
				lWrist = { 1.3, 0, -0.1 },
				rHip = { 54.3, -1.1, 14.2 },
				lHip = { 74.8, 9.9, -0.6 },
				rKnee = { 111.4 },
				lKnee = { 52.4 },
				neck = { 30, 0, 0 },
			},
		},
		-- gathers
		{
			t = 0.68,
			pose = {
				root = { -5, 0, 0, -0.24 },
				waist = { -7, 0, 0 },
				rShoulder = { 12.6, -23.6, 6.6 },
				rElbow = { 56.3, 0, 0 },
				rWrist = { -41.5, 0, 0 },
				lShoulder = { 6.9, 10.7, -12.2 },
				lElbow = { 61.3, 0, 0 },
				lWrist = { 1.5, 0, -0.1 },
				rHip = { 57.7, -7.3, 0.9 },
				lHip = { 56.4, 10.3, 0.3 },
				rKnee = { 80.5 },
				lKnee = { 77.8 },
				neck = { 12, 0, 0 },
			},
		},
		-- stands
		{
			t = 0.78,
			pose = {
				root = { 0, 0, 0, -0.05 },
				waist = { -1, 0, 0 },
				rShoulder = { -1.7, -9.3, 4.8 },
				rElbow = { 40.6, 0, 0 },
				rWrist = { -25.8, 0, 0 },
				lShoulder = { -16.7, 2.2, -4.5 },
				lElbow = { 40, 0, 0 },
				lWrist = { 1.1, 0, 0 },
				rHip = { 36.9, -5.6, 0.7 },
				lHip = { 36.9, 5.6, -0.7 },
				rKnee = { 63.2 },
				lKnee = { 63.2 },
				neck = { 1, 0, 0 },
			},
		},
	},
	recover = 0.28,
	hit = 0.38,
	release = 0.38,
	smooth = true,
	run = true,
	variants = variants,
}

return motion
