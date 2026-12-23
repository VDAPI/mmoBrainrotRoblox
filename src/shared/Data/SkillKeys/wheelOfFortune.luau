--!strict
-- Wheel of Fortune v1a (animacje.wheelOfFortune, R01): the great wheel stands before him. 0.14: a wide, low stance, the left hand on the rim
-- at eleven o'clock, the right at five. 0.14-0.33: strain, the whole body hangs in it and sinks, the hands barely creep. 0.38: it gives, the legs
-- drive and the trunk rolls over. 0.50 (hit): thrown round: right hand at one, left at eight, the right leg long. 0.57: the hands fly on after
-- the rim; 0.66-0.75: it runs by itself, he looks up at it, the feet come home one by one.
-- One set of keys for every weapon (mace = FORWARD, holy staff = UPRIGHT mount).
-- Arms by kolo.py, then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions.

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- the hands go to the rim, the right foot steps out
		{
			t = 0.06,
			pose = {
				root = { 0, 0, -2, -0.12 },
				waist = { 0, -4, -2 },
				rShoulder = { 12.3, -15.8, 1.3 },
				rElbow = { 45.3, 0, 0 },
				rWrist = { -48.7, 0, 2.6 },
				lShoulder = { -9.7, 21.4, -6.3 },
				lElbow = { 81.2, 0, 0 },
				lWrist = { 0.4, 0, 0.1 },
				rHip = { 37.4, -6.1, 22.5 },
				lHip = { 41.8, 7.3, 2 },
				rKnee = { 75.6 },
				lKnee = { 71.2 },
				neck = { 5.8, 4.4, 0 },
			},
		},
		-- GRIP: left hand at eleven, right at five, low in the knees
		{
			t = 0.14,
			pose = {
				root = { -3, -6, -8, -0.5 },
				waist = { -4, -10, -8 },
				rShoulder = { 26.3, -57.3, -64.5 },
				rElbow = { 40.5, 0, 0 },
				rWrist = { -59.9, 0, 59.6 },
				lShoulder = { 130.6, 38.2, -18 },
				lElbow = { 33.1, 0, 0 },
				lWrist = { -1.7, 0, 0.1 },
				rHip = { 53.9, 31.7, 68 },
				lHip = { 58.9, 4.9, -24.2 },
				rKnee = { 89.5 },
				lKnee = { 105.3 },
				neck = { 11.4, 25.9, 0 },
			},
		},
		-- the weight goes in
		{
			t = 0.21,
			pose = {
				root = { -4, -8, -10, -0.68 },
				waist = { -7, -12, -10 },
				rShoulder = { 24.9, -58.5, -79.9 },
				rElbow = { 49.7, 0, 0 },
				rWrist = { -60, 0, 59.8 },
				lShoulder = { 134.8, 47.9, -26.7 },
				lElbow = { 16.4, 0, 0 },
				lWrist = { -0.8, 0, -0.2 },
				rHip = { 52.1, 55.8, 87.7 },
				lHip = { 70.2, 8.9, -30.2 },
				rKnee = { 102.6 },
				lKnee = { 96.8 },
				neck = { 10.5, 30.7, 0 },
			},
		},
		-- STRAIN: it hardly moves, the whole body hangs in it
		{
			t = 0.31,
			pose = {
				root = { -6, -8, -13, -0.84 },
				waist = { -10, -11, -13 },
				rShoulder = { 32.3, -57.4, -96.7 },
				rElbow = { 62.5, 0, 0 },
				rWrist = { -59.9, 0, 59.8 },
				lShoulder = { 112.3, 60.9, -32.8 },
				lElbow = { 15.8, 0, 0 },
				lWrist = { -1.2, 0, -0.6 },
				rHip = { 45.1, 73, 103 },
				lHip = { 77.6, -4, -42.4 },
				rKnee = { 112.4 },
				lKnee = { 106.4 },
				neck = { 9, 30.3, 0 },
			},
		},
		-- it gives: the legs drive, the wheel starts to run
		{
			t = 0.38,
			pose = {
				root = { -3, -2, 0, -0.62 },
				waist = { -4, 0, 0 },
				rShoulder = { 52.3, -116.8, -66.8 },
				rElbow = { 9.3, 0, 0 },
				rWrist = { -59.7, 0, 27.6 },
				lShoulder = { 89.3, 39.9, -8.8 },
				lElbow = { 54.8, 0, 0 },
				lWrist = { 0.8, 0, -0.6 },
				rHip = { 58.6, 25.1, 62.3 },
				lHip = { 69, -23.3, -58 },
				rKnee = { 96.1 },
				lKnee = { 95.5 },
				neck = { 9, 4, 0 },
			},
		},
		-- faster
		{
			t = 0.44,
			pose = {
				root = { -2, 5, 7, -0.5 },
				waist = { -3, 8, 7 },
				rShoulder = { 75.9, -142.5, -58.9 },
				rElbow = { 9.7, 0, 0 },
				rWrist = { -60, 0, 4.8 },
				lShoulder = { 65.3, 24.9, 5.2 },
				lElbow = { 50.8, 0, 0 },
				lWrist = { 0.8, 0, 0.4 },
				rHip = { 52.7, -8.6, 35.2 },
				lHip = { 63, -30.8, -60.4 },
				rKnee = { 84.5 },
				lKnee = { 87.6 },
				neck = { 4.6, -14.2, 0 },
			},
		},
		-- HIT: thrown round: right hand at one, left at eight
		{
			t = 0.5,
			pose = {
				root = { -2, 10, 15, -0.42 },
				waist = { -3, 14, 15 },
				rShoulder = { 92.3, -118.7, -12.8 },
				rElbow = { 0.1, 0, 0 },
				rWrist = { -52.8, 0, -2.7 },
				lShoulder = { 64.3, 13.9, 11.2 },
				lElbow = { 11.8, 0, 0 },
				lWrist = { -0.2, 0, 0.4 },
				rHip = { 41.1, -28.9, 18.2 },
				lHip = { 56.6, -41.1, -68 },
				rKnee = { 72.1 },
				lKnee = { 82.8 },
				neck = { 2.8, -27.9, 0 },
			},
		},
		-- the hands fly on after the rim
		{
			t = 0.57,
			pose = {
				root = { -3, 16, 19, -0.56 },
				waist = { -6, 22, 19 },
				rShoulder = { 94.1, -108.2, 8.2 },
				rElbow = { 1.9, 0, 0 },
				rWrist = { -54, 0, -0.9 },
				lShoulder = { 53.8, -5.1, 17.3 },
				lElbow = { 0.4, 0, 0 },
				lWrist = { -1.8, 0, -0.2 },
				rHip = { 44.5, -32, 19.3 },
				lHip = { 53.1, -67.3, -86.1 },
				rKnee = { 83.3 },
				lKnee = { 93.3 },
				neck = { 1.8, -45.7, 0 },
			},
		},
		-- it runs by itself, the body comes up
		{
			t = 0.66,
			pose = {
				root = { 0, 4, 5, -0.28 },
				waist = { 2, 6, 4 },
				rShoulder = { 74.3, -40.4, 15.3 },
				rElbow = { 9.5, 0, 0 },
				rWrist = { -59.9, 0, -9.2 },
				lShoulder = { 23.6, 1.7, -4.2 },
				lElbow = { 31.9, 0, 0 },
				lWrist = { -0.6, 0, -0.2 },
				rHip = { 39.1, -19.3, 26.5 },
				lHip = { 51.8, -13.3, -38.4 },
				rKnee = { 61.8 },
				lKnee = { 87.2 },
				neck = { 18.7, -13.2, 0 },
			},
		},
		-- the right foot comes home
		{
			t = 0.71,
			pose = {
				root = { 0, 2, 2, -0.12 },
				waist = { 1, 3, 2 },
				rShoulder = { 18.9, -30.5, 6.1 },
				rElbow = { 58.7, 0, 0 },
				rWrist = { -60, 0, -8.2 },
				lShoulder = { -4.7, 1.6, -6.7 },
				lElbow = { 43.5, 0, 0 },
				lWrist = { 0.1, 0, -0.2 },
				rHip = { 35.6, -7.9, 16.8 },
				lHip = { 44.2, 1.5, -3.6 },
				rKnee = { 73.5 },
				lKnee = { 73.9 },
				neck = { 16.7, -6.2, 0 },
			},
		},
		-- stands
		{
			t = 0.75,
			pose = {
				root = { 0, 0, 0, -0.01 },
				waist = { 1, 0, 0 },
				rShoulder = { 4.9, -10.5, 4.1 },
				rElbow = { 41.7, 0, 0 },
				rWrist = { -35, 0, -3.2 },
				lShoulder = { -0.4, -4.3, -4.2 },
				lElbow = { 11.9, 0, 0 },
				lWrist = { -1.6, 0, -0.2 },
				rHip = { 32.7, -5.7, 0.6 },
				lHip = { 32.7, 5.7, -0.6 },
				rKnee = { 56.4 },
				lKnee = { 56.4 },
				neck = { 11, 0, 0 },
			},
		},
	},
	recover = 0.3,
	hit = 0.5,
	lock = true,
	smooth = true,
}

return motion
