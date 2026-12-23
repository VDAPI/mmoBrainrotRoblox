--!strict
-- Mana Shield v1b (animacje.manaShield, R01): the thought. 0.15: breathes in, the chest and both arms wide open. 0.21: the hands
-- sweep in, the feet close. 0.28 (hit): turned aside, the brow bowed to the head of the upright weapon: the mana flows
-- out of the mind. The staff is in both hands, one above the other; with the wand the left palm lies at the temple, the elbow out. Until 0.42 sinks a little deeper. 0.56: the head comes up. 0.67-0.78: lets go, stands.
-- Main keys = wand (FORWARD mount: upright before the brow); variant staff (UPRIGHT mount: almost on the ground, leaning away).
-- `run`: on the move the arms and the waist play it alone.
-- Arms by zaslona.py (tempest/nawalnica.py), then tools/anim/film/kin.py from the spec; joints as in Data/SkillMotions.

local Types = require("../SkillMotionTypes")

local variants: { Types.Variant } = {
	{
		weapon = "staff",
		keys = {
			-- softens
			{
				t = 0.06,
				pose = {
					root = { 0, -3, 0, -0.03 },
					waist = { 2, -3, 0 },
					rShoulder = { 23.7, 6.8, 18.1 },
					rElbow = { 0, 0, 0 },
					rWrist = { -31.8, 0, -19.3 },
					lShoulder = { -29, 13.9, -18 },
					lElbow = { 62, 0, 0 },
					lWrist = { 1.7, 0, -0.1 },
					rHip = { 34.9, -2.7, 0.6 },
					lHip = { 21, 12, -2.8 },
					rKnee = { 59.1 },
					lKnee = { 43.7 },
					neck = { 2, 6, 0 },
				},
			},
			-- breathes in: the chest and both arms wide open, the face up
			{
				t = 0.15,
				pose = {
					root = { 3, -8, 0, -0.02 },
					waist = { 14, -8, 0 },
					rShoulder = { -37.9, 45.7, 58.4 },
					rElbow = { 18.5, 0, 0 },
					rWrist = { 60, 0, -60 },
					lShoulder = { 7.6, 87.4, -42.4 },
					lElbow = { 85.3, 0, 0 },
					lWrist = { 2.2, 0, -0.6 },
					rHip = { 6.7, 2.1, 0.4 },
					lHip = { 6.2, 19, -6.4 },
					rKnee = { 17.1 },
					lKnee = { 20.8 },
					neck = { 1.5, 15.3, 0 },
				},
			},
			-- the hands sweep in, the feet close
			{
				t = 0.21,
				pose = {
					root = { -1, 6, 0, -0.02 },
					waist = { 2, 2, 0 },
					rShoulder = { -0.7, 38.6, 59.6 },
					rElbow = { 54.9, 0, 0 },
					rWrist = { -60, 0, -60 },
					lShoulder = { 16.3, 41.3, 43.9 },
					lElbow = { 77.5, 0, 0 },
					lWrist = { 1.8, 0, 0.1 },
					rHip = { 27.4, -3.2, -2.6 },
					lHip = { 24.2, 11.9, -0.3 },
					rKnee = { 53.9 },
					lKnee = { 48.6 },
					neck = { -5, 6, 0 },
				},
			},
			-- HIT: the weapon upright (staff: both hands on it, wand: the left palm at the temple), the brow bowed to its head, the feet closed
			{
				t = 0.28,
				pose = {
					root = { -8, 22, 0, 0.02 },
					waist = { -13, 4, 0 },
					rShoulder = { 23.3, 119, 80.1 },
					rElbow = { 0, 0, 0 },
					rWrist = { -60, 0, -57.6 },
					lShoulder = { 21, 41, 90.8 },
					lElbow = { 0.4, 0, 0 },
					lWrist = { -2, 0, 0 },
					rHip = { 11.1, -8.4, -5.8 },
					lHip = { 12.1, 4.4, 4.3 },
					rKnee = { 7 },
					lKnee = { 8.8 },
					neck = { -17.6, 11.2, 0 },
				},
			},
			-- deeper in thought
			{
				t = 0.42,
				pose = {
					root = { -9, 23, 0, 0.02 },
					waist = { -16, 5, 0 },
					rShoulder = { 20.8, 120, 83.1 },
					rElbow = { 0, 0, 0 },
					rWrist = { -60, 0, -58.1 },
					lShoulder = { 12.6, 41.2, 92.7 },
					lElbow = { 0.4, 0, 0 },
					lWrist = { -1.9, 0, -0.1 },
					rHip = { 11.9, -9.4, -6 },
					lHip = { 13.3, 3.4, 4.3 },
					rKnee = { 7 },
					lKnee = { 8.7 },
					neck = { -17.7, 10.4, 0 },
				},
			},
			-- the head comes up, the weapon rises with it
			{
				t = 0.56,
				pose = {
					root = { 1, 10, 0, 0 },
					waist = { 4, 0, 0 },
					rShoulder = { 29.8, 109.5, 64.6 },
					rElbow = { 0, 0, 0 },
					rWrist = { -60, 0, -59.6 },
					lShoulder = { 22.7, 35.9, 80.4 },
					lElbow = { 0.4, 0, 0 },
					lWrist = { -2, 0, -0.2 },
					rHip = { 9.3, 3.1, -4.8 },
					lHip = { 5.6, 16.4, 3.1 },
					rKnee = { 17.7 },
					lKnee = { 18.5 },
					neck = { 5, -2, 0 },
				},
			},
			-- lets go
			{
				t = 0.67,
				pose = {
					root = { 0, 3, 0, -0.02 },
					waist = { 1, 2, 0 },
					rShoulder = { 30.7, 73.8, 53.3 },
					rElbow = { 0, 0, 0 },
					rWrist = { -52, 0, -47.6 },
					lShoulder = { 10, 24.7, 26.4 },
					lElbow = { 67.1, 0, 0 },
					lWrist = { 1.6, 0, 0 },
					rHip = { 14.6, 9.8, -4.7 },
					lHip = { 20, 11.6, 1.6 },
					rKnee = { 23.8 },
					lKnee = { 42.3 },
					neck = { 1, -5, 0 },
				},
			},
			-- stands
			{
				t = 0.78,
				pose = {
					root = { 0, 0, 0, -0.01 },
					waist = { 0, 0, 0 },
					rShoulder = { 15.5, 38, 20.2 },
					rElbow = { 0, 0, 0 },
					rWrist = { -22, 0, -22.6 },
					lShoulder = { -12.9, 1.8, -3.5 },
					lElbow = { 38.6, 0, 0 },
					lWrist = { 1.1, 0, 0 },
					rHip = { 14.9, -10.2, -0.6 },
					lHip = { 6.2, 5.9, -0.6 },
					rKnee = { 31 },
					lKnee = { 12.8 },
					neck = { 0, 0, 0 },
				},
			},
		},
	},
}

local motion: Types.Motion = {
	keys = {
		-- softens
		{
			t = 0.06,
			pose = {
				root = { 0, -3, 0, -0.03 },
				waist = { 2, -3, 0 },
				rShoulder = { -8.8, -13.1, 8.9 },
				rElbow = { 56.2, 0, 0 },
				rWrist = { -28.9, 0, 0 },
				lShoulder = { -29, 13.9, -18 },
				lElbow = { 62, 0, 0 },
				lWrist = { 1.7, 0, -0.1 },
				rHip = { 34.9, -2.7, 0.6 },
				lHip = { 21, 12, -2.8 },
				rKnee = { 59.1 },
				lKnee = { 43.7 },
				neck = { 2, 6, 0 },
			},
		},
		-- breathes in: the chest and both arms wide open, the face up
		{
			t = 0.15,
			pose = {
				root = { 3, -8, 0, -0.02 },
				waist = { 14, -8, 0 },
				rShoulder = { 33.6, -33.4, 19.6 },
				rElbow = { 40.7, 0, 0 },
				rWrist = { -52.4, 0, 0 },
				lShoulder = { 7.6, 87.4, -42.4 },
				lElbow = { 85.3, 0, 0 },
				lWrist = { 2.2, 0, -0.6 },
				rHip = { 6.7, 2.1, 0.4 },
				lHip = { 6.2, 19, -6.4 },
				rKnee = { 17.1 },
				lKnee = { 20.8 },
				neck = { 1.5, 15.3, 0 },
			},
		},
		-- the hands sweep in, the feet close
		{
			t = 0.21,
			pose = {
				root = { -1, 6, 0, -0.02 },
				waist = { 2, 2, 0 },
				rShoulder = { 3.9, -14.4, 3.4 },
				rElbow = { 89.6, 0, 0 },
				rWrist = { -29.2, 0, 0.1 },
				lShoulder = { 16.3, 41.3, 43.9 },
				lElbow = { 77.5, 0, 0 },
				lWrist = { 1.8, 0, 0.1 },
				rHip = { 27.4, -3.2, -2.6 },
				lHip = { 24.2, 11.9, -0.3 },
				rKnee = { 53.9 },
				lKnee = { 48.6 },
				neck = { -5, 6, 0 },
			},
		},
		-- HIT: the weapon upright (staff: both hands on it, wand: the left palm at the temple), the brow bowed to its head, the feet closed
		{
			t = 0.28,
			pose = {
				root = { -8, 22, 0, 0.02 },
				waist = { -13, 4, 0 },
				rShoulder = { 64.3, 50.1, 14.5 },
				rElbow = { 46.1, 0, 0 },
				rWrist = { -16.9, 0, -0.3 },
				lShoulder = { 120, 70.7, 16.1 },
				lElbow = { 92.5, 0, 0 },
				lWrist = { 6.4, 0, 2.2 },
				rHip = { 11.1, -8.4, -5.8 },
				lHip = { 12.1, 4.4, 4.3 },
				rKnee = { 7 },
				lKnee = { 8.8 },
				neck = { -17.6, 11.2, 0 },
			},
		},
		-- deeper in thought
		{
			t = 0.42,
			pose = {
				root = { -9, 23, 0, 0.02 },
				waist = { -16, 5, 0 },
				rShoulder = { 96.5, 11, -21.5 },
				rElbow = { 0, 0, 0 },
				rWrist = { 2.6, 0, -31 },
				lShoulder = { 120.4, 67.2, 12.3 },
				lElbow = { 92.2, 0, 0 },
				lWrist = { 7.4, 0, 2 },
				rHip = { 11.9, -9.4, -6 },
				lHip = { 13.3, 3.4, 4.3 },
				rKnee = { 7 },
				lKnee = { 8.7 },
				neck = { -17.7, 10.4, 0 },
			},
		},
		-- the head comes up, the weapon rises with it
		{
			t = 0.56,
			pose = {
				root = { 1, 10, 0, 0 },
				waist = { 4, 0, 0 },
				rShoulder = { 72.3, 5.6, -27.6 },
				rElbow = { 1.8, 0, 0 },
				rWrist = { 1.3, 0, 0 },
				lShoulder = { 30.6, -2.5, -39.9 },
				lElbow = { 81.6, 0, 0 },
				lWrist = { 4.5, 0, 0.1 },
				rHip = { 9.3, 3.1, -4.8 },
				lHip = { 5.6, 16.4, 3.1 },
				rKnee = { 17.7 },
				lKnee = { 18.5 },
				neck = { 5, -2, 0 },
			},
		},
		-- lets go
		{
			t = 0.67,
			pose = {
				root = { 0, 3, 0, -0.02 },
				waist = { 1, 2, 0 },
				rShoulder = { -2.6, 1.1, -5 },
				rElbow = { 88.4, 0, 0 },
				rWrist = { -36.5, 0, -0.1 },
				lShoulder = { 10.1, 24.3, 26 },
				lElbow = { 67.1, 0, 0 },
				lWrist = { 1.6, 0, 0 },
				rHip = { 14.6, 9.8, -4.7 },
				lHip = { 20, 11.6, 1.6 },
				rKnee = { 23.8 },
				lKnee = { 42.3 },
				neck = { 1, -5, 0 },
			},
		},
		-- stands
		{
			t = 0.78,
			pose = {
				root = { 0, 0, 0, -0.01 },
				waist = { 0, 0, 0 },
				rShoulder = { 0.8, -6.7, 3.4 },
				rElbow = { 37.5, 0, 0 },
				rWrist = { -26.3, 0, 0 },
				lShoulder = { -12.9, 1.8, -3.5 },
				lElbow = { 38.6, 0, 0 },
				lWrist = { 1.1, 0, 0 },
				rHip = { 14.9, -10.2, -0.6 },
				lHip = { 6.2, 5.9, -0.6 },
				rKnee = { 31 },
				lKnee = { 12.8 },
				neck = { 0, 0, 0 },
			},
		},
	},
	recover = 0.28,
	hit = 0.28,
	smooth = true,
	run = true,
	variants = variants,
}

return motion
