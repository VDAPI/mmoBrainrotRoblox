--!strict
-- Divine Intervention v1a (animacje.divineIntervention, R01): the curtain pulled out of the sky. 0.16: a coil, the hands low beside the
-- knees, eyes to the sky. 0.34: a leap, the left hand takes the edge of a curtain of light high overhead,
-- the right one at the head, so that the holy staff stays steep and never lies over the body. 0.45 (hit): he hangs on it 1.4 studs over the
-- ground, left knee high, chest open, and it runs down past him: the hands pass in front of the body and part below the shoulders. 0.57: still in the
-- air. 0.77: he lands in a long stride and holds its hem to the ground between the party and the enemy until 0.90; then the feet come home.
-- One set of keys for the mace, the scepter and the holy staff.
-- Arms by wheelOfFortune/kolo.py, the back foot by zaslona.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions.

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- starts to sink
		{
			t = 0.04,
			pose = {
				root = { -1, 0, 0, -0.12 },
				waist = { -3, 0, 0 },
				rShoulder = { -21.3, -11.4, 7.7 },
				rElbow = { 54.6, 0, 0 },
				rWrist = { -28.9, 0, -6.4 },
				lShoulder = { -9.4, 17.6, -2.7 },
				lElbow = { 30.8, 0, 0 },
				lWrist = { -0.3, 0, 0.1 },
				rHip = { 44.1, -5.6, 0.6 },
				lHip = { 44.1, 5.6, -0.6 },
				rKnee = { 72.9 },
				lKnee = { 72.9 },
				neck = { 6, 0, 0 },
			},
		},
		-- the knees give
		{
			t = 0.08,
			pose = {
				root = { -3, 0, 0, -0.35 },
				waist = { -6, 0, 0 },
				rShoulder = { -7, -14.3, 12.1 },
				rElbow = { 51.5, 0, 0 },
				rWrist = { -50.4, 0, -12 },
				lShoulder = { -14.4, 15.6, -6.7 },
				lElbow = { 51.8, 0, 0 },
				lWrist = { 1.7, 0, 0.1 },
				rHip = { 61.8, -5.5, 0.6 },
				lHip = { 61.8, 5.5, -0.6 },
				rKnee = { 95.8 },
				lKnee = { 95.8 },
				neck = { 13, 0, 0 },
			},
		},
		-- COIL: low over the feet, the hands down beside the knees, eyes to the sky
		{
			t = 0.16,
			pose = {
				root = { -9, 0, 0, -0.66 },
				waist = { -14, 0, 0 },
				rShoulder = { -4.6, -5.1, 21.9 },
				rElbow = { 51, 0, 0 },
				rWrist = { -59.7, 0, -22.6 },
				lShoulder = { -1.4, 20.6, -6.7 },
				lElbow = { 34.8, 0, 0 },
				lWrist = { 0.7, 0, 0.1 },
				rHip = { 85.6, -8.3, -2.2 },
				lHip = { 85.6, 8.3, 2.2 },
				rKnee = { 118.6 },
				lKnee = { 118.6 },
				neck = { 39, 0, 0 },
			},
		},
		-- the legs drive
		{
			t = 0.21,
			pose = {
				root = { -5, 0, 0, -0.26 },
				waist = { -6, 0, 0 },
				rShoulder = { 18.4, -3.1, 15.9 },
				rElbow = { 42, 0, 0 },
				rWrist = { -59.7, 0, -13.6 },
				lShoulder = { 10.6, 11.6, -2.7 },
				lElbow = { 42.8, 0, 0 },
				lWrist = { -0.3, 0, 0.1 },
				rHip = { 58.1, -5.9, 0.2 },
				lHip = { 58.1, 5.9, -0.2 },
				rKnee = { 87.7 },
				lKnee = { 87.7 },
				neck = { 35, 0, 0 },
			},
		},
		-- the legs throw him up, the hands fly up the front
		{
			t = 0.25,
			pose = {
				root = { -2, 0, 0, 0.12 },
				waist = { 2, 0, 0 },
				rShoulder = { 55.7, 1.6, 16.7 },
				rElbow = { 28.6, 0, 0 },
				rWrist = { -59.9, 0, -12.4 },
				lShoulder = { 22.2, 7.1, 3.2 },
				lElbow = { 68.7, 0, 0 },
				lWrist = { 1.3, 0, -0.1 },
				rHip = { 21.3, -6.2, -0.5 },
				lHip = { 26.5, 6.3, 0.7 },
				rKnee = { 48 },
				lKnee = { 56.4 },
				neck = { 28, 0, 0 },
			},
		},
		-- GRASP: both hands take the curtain high in the sky, the whole body long
		{
			t = 0.34,
			pose = {
				root = { 6, 0, 0, 1 },
				waist = { 12, 0, 0 },
				rShoulder = { 38, 34.7, 96.1 },
				rElbow = { 23.5, 0, 0 },
				rWrist = { -59.4, 0, -48 },
				lShoulder = { 108.2, 12.1, -1.8 },
				lElbow = { 30.7, 0, 0 },
				lWrist = { -1.7, 0, 0.9 },
				rHip = { -11.4, -6.1, 1 },
				lHip = { 9.6, 5.6, -1.7 },
				rKnee = { 20.7 },
				lKnee = { 53.2 },
				neck = { 12, 0, 0 },
			},
		},
		-- it gives: the hands come down the front
		{
			t = 0.395,
			pose = {
				root = { 7, 6, 0, 1.3 },
				waist = { 6, 4, 0 },
				rShoulder = { 81.7, 1.6, 36.7 },
				rElbow = { 0.6, 0, 0 },
				rWrist = { -54.9, 0, -0.4 },
				lShoulder = { 70.2, 8.1, -1.8 },
				lElbow = { 5.7, 0, 0 },
				lWrist = { -0.7, 0, -0.1 },
				rHip = { -19.3, -12.9, 3.7 },
				lHip = { 49.3, -1.8, -2.5 },
				rKnee = { 23.3 },
				lKnee = { 84.2 },
				neck = { 5.1, -9.7, 0 },
			},
		},
		-- HIT: he hangs on it, left knee high, the chest open: the curtain runs down past him
		{
			t = 0.45,
			pose = {
				root = { 13, 10, 0, 1.42 },
				waist = { 12, 8, 0 },
				rShoulder = { 39.3, -56.7, 21.7 },
				rElbow = { 0.2, 0, 0 },
				rWrist = { -46.1, 0, 4.1 },
				lShoulder = { 34, 12.8, -9.7 },
				lElbow = { 0.2, 0, 0 },
				lWrist = { -1.9, 0, -0.2 },
				rHip = { -30.8, -19.4, 9.3 },
				lHip = { 65.4, -4.3, -1.1 },
				rKnee = { 34.7 },
				lKnee = { 86.3 },
				neck = { -16.2, -18.6, 0 },
			},
		},
		-- still in the air: it runs through his hands
		{
			t = 0.57,
			pose = {
				root = { 7, 10, 0, 1.25 },
				waist = { 7, 6, 0 },
				rShoulder = { 38.6, -53, 18.8 },
				rElbow = { 0.4, 0, 0 },
				rWrist = { -47, 0, -2.8 },
				lShoulder = { 36.1, 9.5, -11.4 },
				lElbow = { 0.5, 0, 0 },
				lWrist = { -1.4, 0, 0.2 },
				rHip = { -23.6, -18.5, 8.2 },
				lHip = { 62.7, -7.3, -5.5 },
				rKnee = { 24 },
				lKnee = { 72 },
				neck = { -13.6, -16.4, 0 },
			},
		},
		-- sinks with it
		{
			t = 0.68,
			pose = {
				root = { -4, 8, 0, 0.3 },
				waist = { -6, 4, 0 },
				rShoulder = { 38.6, -32, 17.8 },
				rElbow = { 2.4, 0, 0 },
				rWrist = { -50, 0, -17.8 },
				lShoulder = { 46, 6.8, -9.7 },
				lElbow = { 3.2, 0, 0 },
				lWrist = { 0.1, 0, -0.2 },
				rHip = { -10.6, -32.5, 17.5 },
				lHip = { 48.7, -3.5, -7.7 },
				rKnee = { 17.2 },
				lKnee = { 39.5 },
				neck = { 3.8, -12, 0 },
			},
		},
		-- DOWN: lands in a stride, the hem pressed to the ground
		{
			t = 0.77,
			pose = {
				root = { -10, 6, 0, -0.42 },
				waist = { -18, 2, 0 },
				rShoulder = { 40.7, 1.4, 28.1 },
				rElbow = { 5, 0, 0 },
				rWrist = { -56.4, 0, -25.7 },
				lShoulder = { 54, 7.8, -9.7 },
				lElbow = { 8.2, 0, 0 },
				lWrist = { 1.1, 0, -0.2 },
				rHip = { -26.1, -47.4, 35.6 },
				lHip = { 66.7, -4.2, -12.1 },
				rKnee = { 2.6 },
				lKnee = { 54.2 },
				neck = { 21.8, -8.6, 0 },
			},
		},
		-- holds it there, eyes on the enemy
		{
			t = 0.9,
			pose = {
				root = { -12, 6, 0, -0.42 },
				waist = { -19, 2, 0 },
				rShoulder = { 40.7, 3.6, 32.7 },
				rElbow = { 4.6, 0, 0 },
				rWrist = { -55.9, 0, -30.4 },
				lShoulder = { 54, 9.8, -9.7 },
				lElbow = { 10.2, 0, 0 },
				lWrist = { 0.1, 0, -0.2 },
				rHip = { -24.8, -46.7, 33.9 },
				lHip = { 68.8, -4.6, -12.6 },
				rKnee = { 2.6 },
				lKnee = { 54.2 },
				neck = { 30.7, -9.3, 0 },
			},
		},
		-- lets go, the right foot comes home
		{
			t = 1.02,
			pose = {
				root = { -3, 2, 0, -0.22 },
				waist = { -4, 0, 0 },
				rShoulder = { 18.7, -13.4, 8.7 },
				rElbow = { 27.6, 0, 0 },
				rWrist = { -49.9, 0, -8.4 },
				lShoulder = { 28.2, 8.1, -5.8 },
				lElbow = { 0.7, 0, 0 },
				lWrist = { 0.3, 0, -0.1 },
				rHip = { 20.7, -11.5, 14.6 },
				lHip = { 46.2, 5.1, -7.1 },
				rKnee = { 86.2 },
				lKnee = { 34.5 },
				neck = { 7, -2, 0 },
			},
		},
		-- the left one follows
		{
			t = 1.11,
			pose = {
				root = { 0, 0, 0, -0.06 },
				waist = { -1, 0, 0 },
				rShoulder = { -5.3, -8.9, 3.8 },
				rElbow = { 39.8, 0, 0 },
				rWrist = { -25.6, 0, -3.4 },
				lShoulder = { 11.1, 5.5, -3.4 },
				lElbow = { 1.5, 0, 0 },
				lWrist = { 0.6, 0, 0.2 },
				rHip = { 37.9, -5.6, 0.7 },
				lHip = { 35.5, 6.3, -2.9 },
				rKnee = { 64.9 },
				lKnee = { 48.7 },
				neck = { 1, 0, 0 },
			},
		},
	},
	recover = 0.3,
	hit = 0.45,
	lock = true,
	smooth = true,
}

return motion
