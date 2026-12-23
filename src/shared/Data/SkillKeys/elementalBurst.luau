--!strict
-- Elemental Burst v1a (animacje.elementalBurst, R01): the splash. 0.06-0.18: the weapon tips over to the left and dips low
-- beside the left knee, its other end high on the right, the weight on the left foot. 0.27: deepest, the element gathers
-- between the weapon's head and the left palm, the right foot leaves the ground. 0.335: the right foot steps, the hips turn
-- first. 0.38 (hit, release): a backhand from low left throws it forward and up, the left arm flung open to the side. 0.46:
-- the splash runs on up to the right, the chest open; 0.57: the weight comes back down. 0.67: the front foot steps back.
-- Main keys = wand (FORWARD mount: the arm straight at the target); variant staff (UPRIGHT mount: the hand before the hip).
-- `run`: on the move the arms and the waist play it alone.
-- Arms by wovenShields/splot.py (stormArmor/burza.py), then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions.

local Types = require("../SkillMotionTypes")

local variants: { Types.Variant } = {
	{
		weapon = "staff",
		keys = {
			-- the weapon tips over to the left
			{
				t = 0.06,
				pose = {
					root = { -1, 3, 0, -0.03 },
					waist = { -2, 5, 0 },
					rShoulder = { -60.6, 109, 34.3 },
					rElbow = { 60.4, 0, 0 },
					rWrist = { 6.8, 0, -28.9 },
					lShoulder = { 5.4, 6.2, -1.3 },
					lElbow = { 28.7, 0, 0 },
					lWrist = { 0.2, 0, 0.2 },
					rHip = { 21.8, -8.7, 0.9 },
					lHip = { 26.9, 7.8, -2.8 },
					rKnee = { 44 },
					lKnee = { 52.5 },
					neck = { -1, -2, 0 },
				},
				ease = "linear",
			},
			-- and down, the left hand opens
			{
				t = 0.115,
				pose = {
					root = { -3, 9, 2, -0.18 },
					waist = { -5, 11, 2 },
					rShoulder = { -90.5, 132.1, 37.2 },
					rElbow = { 82.5, 0, 0 },
					rWrist = { 37.8, 0, -32 },
					lShoulder = { 30.4, 5.2, 2.7 },
					lElbow = { 35.7, 0, 0 },
					lWrist = { 0.2, 0, 0.2 },
					rHip = { 48.7, -17.2, -2.9 },
					lHip = { 44.9, 4.5, -12.6 },
					rKnee = { 80 },
					lKnee = { 81.7 },
					neck = { -1.1, -5.8, 0 },
				},
			},
			-- it dips low on the left, the weight goes on the left foot
			{
				t = 0.18,
				pose = {
					root = { -6, 16, 5, -0.42 },
					waist = { -10, 16, 4 },
					rShoulder = { -114.9, 136, 63.4 },
					rElbow = { 115.4, 0, 0 },
					rWrist = { 55.9, 0, -12.2 },
					lShoulder = { 67.8, -2, 4.6 },
					lElbow = { 9.5, 0, 0 },
					lWrist = { -1.8, 0, 0.2 },
					rHip = { 63.2, -33.3, -12.5 },
					lHip = { 70.5, -20.8, -37.4 },
					rKnee = { 101.6 },
					lKnee = { 100 },
					neck = { 1.7, -9.5, 0 },
				},
			},
			-- deepest: the element gathers between its head and the left palm
			{
				t = 0.27,
				pose = {
					root = { -8, 22, 7, -0.6 },
					waist = { -14, 19, 6 },
					rShoulder = { -104.9, 129, 68.4 },
					rElbow = { 121.4, 0, 0 },
					rWrist = { 59.9, 0, -8.2 },
					lShoulder = { 75.7, -7, 7.1 },
					lElbow = { 9, 0, 0 },
					lWrist = { -0.4, 0, -0.3 },
					rHip = { 49, -34.7, -5.5 },
					lHip = { 74.8, -72.2, -82 },
					rKnee = { 117.8 },
					lKnee = { 112.5 },
					neck = { 2.1, -16, 0 },
				},
			},
			-- the right foot steps, the hips turn first, the weapon still drags low
			{
				t = 0.335,
				pose = {
					root = { -6, 8, 2, -0.42 },
					waist = { -9, 14, 3 },
					rShoulder = { -113.9, 128, 67.4 },
					rElbow = { 104.4, 0, 0 },
					rWrist = { 59.9, 0, -8.2 },
					lShoulder = { 37, 15.9, -13.1 },
					lElbow = { 48.9, 0, 0 },
					lWrist = { 0.2, 0, -0.5 },
					rHip = { 71.2, -13.3, 4.4 },
					lHip = { 70.3, -0.9, -25 },
					rKnee = { 93.5 },
					lKnee = { 100.2 },
					neck = { 8.2, -12.6, 0 },
				},
				ease = "linear",
			},
			-- HIT, RELEASE: splashed forward and up, the left arm opens
			{
				t = 0.38,
				pose = {
					root = { -8, 4, -2, -0.3 },
					waist = { -3, 6, -3 },
					rShoulder = { -115.9, 141, 46.4 },
					rElbow = { 86.4, 0, 0 },
					rWrist = { 59.9, 0, 8.8 },
					lShoulder = { 22.7, 54, -63.9 },
					lElbow = { 58, 0, 0 },
					lWrist = { 0.6, 0, 0.7 },
					rHip = { 61.2, -8.5, 6.6 },
					lHip = { 62.6, 21.2, -6.2 },
					rKnee = { 60.6 },
					lKnee = { 88.6 },
					neck = { 11.6, -9.3, 0 },
				},
				ease = "linear",
			},
			-- the splash runs on up to the right, the chest open, the back heel up
			{
				t = 0.46,
				pose = {
					root = { -3, -8, -5, -0.16 },
					waist = { 5, -14, -8 },
					rShoulder = { -113.9, 154, 34.4 },
					rElbow = { 69.4, 0, 0 },
					rWrist = { 59.9, 0, 12.8 },
					lShoulder = { -1.3, 64, -81.9 },
					lElbow = { 16, 0, 0 },
					lWrist = { -1.4, 0, -0.3 },
					rHip = { 41.7, 4.8, 10.3 },
					lHip = { 30.7, 29.8, -8.3 },
					rKnee = { 35.4 },
					lKnee = { 73.1 },
					neck = { -1.4, 22.5, 0 },
				},
				ease = "linear",
			},
			-- the weight comes back down
			{
				t = 0.57,
				pose = {
					root = { -3, -8, -2, -0.36 },
					waist = { -1, -12, -4 },
					rShoulder = { -118.9, 139, 23.4 },
					rElbow = { 76.4, 0, 0 },
					rWrist = { 59.9, 0, 22.8 },
					lShoulder = { -27.4, 59.1, -66.9 },
					lElbow = { 29.5, 0, 0 },
					lWrist = { 1.4, 0, 0.4 },
					rHip = { 59.2, 6.1, 9.6 },
					lHip = { 60.2, 27.1, -12.8 },
					rKnee = { 62.4 },
					lKnee = { 95.9 },
					neck = { 2.2, 20.3, 0 },
				},
			},
			-- the front foot steps back
			{
				t = 0.67,
				pose = {
					root = { -1, -2, 0, -0.1 },
					waist = { -2, -3, 0 },
					rShoulder = { -59.5, 114.1, 36.2 },
					rElbow = { 54.5, 0, 0 },
					rWrist = { 12.8, 0, -20 },
					lShoulder = { -25.3, 29, -5.9 },
					lElbow = { 45, 0, 0 },
					lWrist = { 1.6, 0, 0.7 },
					rHip = { 40.7, -4.9, 1.7 },
					lHip = { 42.4, 7.6, -0.6 },
					rKnee = { 60.6 },
					lKnee = { 70.8 },
					neck = { 3, 5, 0 },
				},
			},
		},
	},
}

local motion: Types.Motion = {
	keys = {
		-- the weapon tips over to the left
		{
			t = 0.06,
			pose = {
				root = { -1, 3, 0, -0.03 },
				waist = { -2, 5, 0 },
				rShoulder = { 19.7, 6.6, 6.7 },
				rElbow = { 10.6, 0, 0 },
				rWrist = { -14.9, 0, -3.4 },
				lShoulder = { 5.4, 6.2, -1.3 },
				lElbow = { 28.7, 0, 0 },
				lWrist = { 0.2, 0, 0.2 },
				rHip = { 21.8, -8.7, 0.9 },
				lHip = { 26.9, 7.8, -2.8 },
				rKnee = { 44 },
				lKnee = { 52.5 },
				neck = { -1, -2, 0 },
			},
			ease = "linear",
		},
		-- and down, the left hand opens
		{
			t = 0.115,
			pose = {
				root = { -3, 9, 2, -0.18 },
				waist = { -5, 11, 2 },
				rShoulder = { 38.7, 32.6, 18.7 },
				rElbow = { 4.6, 0, 0 },
				rWrist = { -39.9, 0, -1.4 },
				lShoulder = { 30.4, 5.2, 2.7 },
				lElbow = { 35.7, 0, 0 },
				lWrist = { 0.2, 0, 0.2 },
				rHip = { 48.7, -17.2, -2.9 },
				lHip = { 44.9, 4.5, -12.6 },
				rKnee = { 80 },
				lKnee = { 81.7 },
				neck = { -1.1, -5.8, 0 },
			},
		},
		-- it dips low on the left, the weight goes on the left foot
		{
			t = 0.18,
			pose = {
				root = { -6, 16, 5, -0.42 },
				waist = { -10, 16, 4 },
				rShoulder = { 51.7, 52.6, 30 },
				rElbow = { 0.1, 0, 0 },
				rWrist = { -59.7, 0, 3.6 },
				lShoulder = { 67.8, -2, 4.6 },
				lElbow = { 9.5, 0, 0 },
				lWrist = { -1.8, 0, 0.2 },
				rHip = { 63.2, -33.3, -12.5 },
				lHip = { 70.5, -20.8, -37.4 },
				rKnee = { 101.6 },
				lKnee = { 100 },
				neck = { 1.7, -9.5, 0 },
			},
		},
		-- deepest: the element gathers between its head and the left palm
		{
			t = 0.27,
			pose = {
				root = { -8, 22, 7, -0.6 },
				waist = { -14, 19, 6 },
				rShoulder = { 56.3, 30.7, 12.3 },
				rElbow = { 0.1, 0, 0 },
				rWrist = { -59.9, 0, -11.5 },
				lShoulder = { 75.7, -7, 7.1 },
				lElbow = { 9, 0, 0 },
				lWrist = { -0.4, 0, -0.3 },
				rHip = { 49, -34.7, -5.5 },
				lHip = { 74.8, -72.2, -82 },
				rKnee = { 117.8 },
				lKnee = { 112.5 },
				neck = { 2.1, -16, 0 },
			},
		},
		-- the right foot steps, the hips turn first, the weapon still drags low
		{
			t = 0.335,
			pose = {
				root = { -6, 8, 2, -0.42 },
				waist = { -9, 14, 3 },
				rShoulder = { 63.3, 33.7, 21.3 },
				rElbow = { 0.1, 0, 0 },
				rWrist = { -59.9, 0, 2.5 },
				lShoulder = { 37, 15.9, -13.1 },
				lElbow = { 48.9, 0, 0 },
				lWrist = { 0.2, 0, -0.5 },
				rHip = { 71.2, -13.3, 4.4 },
				lHip = { 70.3, -0.9, -25 },
				rKnee = { 93.5 },
				lKnee = { 100.2 },
				neck = { 8.2, -12.6, 0 },
			},
			ease = "linear",
		},
		-- HIT, RELEASE: splashed forward and up, the left arm opens
		{
			t = 0.38,
			pose = {
				root = { -8, 4, -2, -0.3 },
				waist = { -3, 6, -3 },
				rShoulder = { 103.3, 21.7, 12.3 },
				rElbow = { 0.1, 0, 0 },
				rWrist = { -59.9, 0, 3.5 },
				lShoulder = { 22.7, 54, -63.9 },
				lElbow = { 58, 0, 0 },
				lWrist = { 0.6, 0, 0.7 },
				rHip = { 61.2, -8.5, 6.6 },
				lHip = { 62.6, 21.2, -6.2 },
				rKnee = { 60.6 },
				lKnee = { 88.6 },
				neck = { 11.6, -9.3, 0 },
			},
			ease = "linear",
		},
		-- the splash runs on up to the right, the chest open, the back heel up
		{
			t = 0.46,
			pose = {
				root = { -3, -8, -5, -0.16 },
				waist = { 5, -14, -8 },
				rShoulder = { 114.3, 21.4, 17.7 },
				rElbow = { 0.2, 0, 0 },
				rWrist = { -59.6, 0, -5.9 },
				lShoulder = { -1.3, 64, -81.9 },
				lElbow = { 16, 0, 0 },
				lWrist = { -1.4, 0, -0.3 },
				rHip = { 41.7, 4.8, 10.3 },
				lHip = { 30.7, 29.8, -8.3 },
				rKnee = { 35.4 },
				lKnee = { 73.1 },
				neck = { -1.4, 22.5, 0 },
			},
			ease = "linear",
		},
		-- the weight comes back down
		{
			t = 0.57,
			pose = {
				root = { -3, -8, -2, -0.36 },
				waist = { -1, -12, -4 },
				rShoulder = { 101.3, 1.7, 38.3 },
				rElbow = { 0.1, 0, 0 },
				rWrist = { -59.9, 0, -29.5 },
				lShoulder = { -27.4, 59.1, -66.9 },
				lElbow = { 29.5, 0, 0 },
				lWrist = { 1.4, 0, 0.4 },
				rHip = { 59.2, 6.1, 9.6 },
				lHip = { 60.2, 27.1, -12.8 },
				rKnee = { 62.4 },
				lKnee = { 95.9 },
				neck = { 2.2, 20.3, 0 },
			},
		},
		-- the front foot steps back
		{
			t = 0.67,
			pose = {
				root = { -1, -2, 0, -0.1 },
				waist = { -2, -3, 0 },
				rShoulder = { 22.3, -1.6, 4.7 },
				rElbow = { 5.2, 0, 0 },
				rWrist = { -16.6, 0, -11.9 },
				lShoulder = { -25.3, 29, -5.9 },
				lElbow = { 45, 0, 0 },
				lWrist = { 1.6, 0, 0.7 },
				rHip = { 40.7, -4.9, 1.7 },
				lHip = { 42.4, 7.6, -0.6 },
				rKnee = { 60.6 },
				lKnee = { 70.8 },
				neck = { 3, 5, 0 },
			},
		},
	},
	recover = 0.3,
	hit = 0.38,
	release = 0.38,
	run = true,
	smooth = true,
	variants = variants,
}

return motion
