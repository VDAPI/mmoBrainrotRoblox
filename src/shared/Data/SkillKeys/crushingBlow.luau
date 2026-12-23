--!strict
-- Crushing Blow v1b "wieko" (animacje.crushingBlow, R01): the shield is the hammer. Both hands heave the shield straight up over the
-- head, the sword fist against its rim and the blade out to the right; the body stretches on its toes (0.22, held to 0.31).
-- The left foot stamps in, the blade turns forward out of the way and the board falls on the target like a heavy lid: at the hit (0.4) it is on the helmet, face down. The
-- whole weight then presses it down below the belt (0.5) and holds it there, before both arms open and the feet close.
-- Solved by tools/anim/film/kin.py and shieldSweep/tarcza.py from v1b.spec.py.

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- the shield comes before the chest, the fist to its rim, the knees load
		{
			t = 0.07,
			pose = {
				root = { -4, 0, 0, -0.32 },
				waist = { -6, 0, 0 },
				rShoulder = { -8.3, -16.4, -37 },
				rElbow = { 114.4, 0, 0 },
				rWrist = { -56.9, 0, -48.2 },
				lShoulder = { 31.8, -59.8, -27.5 },
				lElbow = { 55.4, 0, 0 },
				lWrist = { -35.9, 3, 18.3 },
				rHip = { 37.8, 0, 4 },
				lHip = { 36.2, 0, 0 },
				rKnee = { 79.5 },
				lKnee = { 66.8 },
				neck = { 10, 0, 0 },
			},
			ease = "linear",
		},
		-- heaved past the face
		{
			t = 0.14,
			pose = {
				root = { -2, 0, 0, -0.1 },
				waist = { 2, 0, 0 },
				rShoulder = { 25.1, -22.5, -89.9 },
				rElbow = { 102.3, 0, 0 },
				rWrist = { -49.4, 0, -17.3 },
				lShoulder = { 96.1, -41.8, -2.8 },
				lElbow = { 34.4, 0, 0 },
				lWrist = { -0.1, 20.5, 37.1 },
				rHip = { 4.2, 0, 8.2 },
				lHip = { 20, 0, 0 },
				rKnee = { 27.2 },
				lKnee = { 37.2 },
				neck = { 0, 0, 0 },
			},
			ease = "linear",
		},
		-- the lid stands over the head, on the toes
		{
			t = 0.22,
			pose = {
				root = { 5, 0, 0, 0.12 },
				waist = { 9, 0, 0 },
				rShoulder = { 30.9, -49.9, -116.1 },
				rElbow = { 62.1, 0, 0 },
				rWrist = { -25.1, 0, 0.4 },
				lShoulder = { 144.3, -86.1, -29.1 },
				lElbow = { 0.5, 0, 0 },
				lWrist = { 10.7, 3.7, 38.9 },
				rHip = { -8, 0, 7.8 },
				lHip = { 4, 0, -0.8 },
				rKnee = { 13.8 },
				lKnee = { 18.8 },
				neck = { -14, 0, 0 },
			},
			ease = "out",
		},
		-- hang: the left knee up, the hips go
		{
			t = 0.31,
			pose = {
				root = { 0, 0, 0, 0.1 },
				waist = { 14, 0, 0 },
				rShoulder = { 18, -48.9, -120 },
				rElbow = { 57.1, 0, 0 },
				rWrist = { -39.5, 0, -4.6 },
				lShoulder = { 146.7, -88, -30.6 },
				lElbow = { 0.3, 0, 0 },
				lWrist = { 9.6, 3.6, 36 },
				rHip = { -0.2, 0, 7.8 },
				lHip = { 59.5, 0, -8.8 },
				rKnee = { 19.8 },
				lKnee = { 65 },
				neck = { -14, 0, 0 },
			},
			ease = "inOut",
		},
		-- it falls
		{
			t = 0.36,
			pose = {
				root = { -6, 0, 0, -0.1 },
				waist = { -2, 0, 0 },
				rShoulder = { 14.7, -49.2, -120 },
				rElbow = { 49, 0, 0 },
				rWrist = { -47.8, 0, -12.1 },
				lShoulder = { 157.1, -91.5, -37 },
				lElbow = { 0, 0, 0 },
				lWrist = { 1.8, 3.8, 18.2 },
				rHip = { 11, 0, 8.2 },
				lHip = { 57.2, 0, -8.5 },
				rKnee = { 32.5 },
				lKnee = { 36.2 },
				neck = { 8, 0, 0 },
			},
			ease = "in",
		},
		-- HIT: the lid on the helmet, the left foot stamps
		{
			t = 0.4,
			pose = {
				root = { -8, 0, 0, -0.35 },
				waist = { -14, 0, 0 },
				rShoulder = { 21.1, -41.8, -114.5 },
				rElbow = { 62.5, 0, 0 },
				rWrist = { -60, 0, -4.5 },
				lShoulder = { 160.4, -96.7, -44.6 },
				lElbow = { 0, 0, 0 },
				lWrist = { 2, 2.9, 10.8 },
				rHip = { 27.5, 0, 10.8 },
				lHip = { 44, 0, -8.5 },
				rKnee = { 65.8 },
				lKnee = { 4.2 },
				neck = { 22, 0, 0 },
			},
			ease = "linear",
		},
		-- the weight presses it down
		{
			t = 0.5,
			pose = {
				root = { -13, 0, 0, -0.9 },
				waist = { -25, 0, 0 },
				rShoulder = { 26.6, -16.9, -74.5 },
				rElbow = { 87.8, 0, 0 },
				rWrist = { -60, 0, -30.2 },
				lShoulder = { 158.2, -100.1, -51.9 },
				lElbow = { 0, 0, 0 },
				lWrist = { 5.6, 2.9, 19.4 },
				rHip = { 48.8, 0, 21.8 },
				lHip = { 97, 0, -13.5 },
				rKnee = { 110.8 },
				lKnee = { 77.5 },
				neck = { 38, 0, 0 },
			},
			ease = "out",
		},
		-- it stays under
		{
			t = 0.6,
			pose = {
				root = { -12, 0, 0, -0.84 },
				waist = { -23, 0, 0 },
				rShoulder = { 25.2, -16.1, -72.6 },
				rElbow = { 89.6, 0, 0 },
				rWrist = { -60, 0, -36.2 },
				lShoulder = { 158.2, -100.1, -51.9 },
				lElbow = { 0, 0, 0 },
				lWrist = { 5.6, 2.9, 19.4 },
				rHip = { 46.8, 0, 20 },
				lHip = { 92.2, 0, -12.8 },
				rKnee = { 106.8 },
				lKnee = { 73.2 },
				neck = { 35, 0, 0 },
			},
			ease = "inOut",
		},
		-- up, the arms open, the front foot leaves
		{
			t = 0.69,
			pose = {
				root = { -3, 0, 0, -0.3 },
				waist = { -9, 0, 0 },
				rShoulder = { 23, -31.6, -27.1 },
				rElbow = { 59.7, 0, 0 },
				rWrist = { -58.2, 0, -48.2 },
				lShoulder = { 36.6, -26.1, -4.2 },
				lElbow = { 58.1, 0, 0 },
				lWrist = { -27, 5.6, 24.5 },
				rHip = { 20, 0, 10.2 },
				lHip = { 62, 0, -8 },
				rKnee = { 60 },
				lKnee = { 80.2 },
				neck = { 12, 0, 0 },
			},
			ease = "linear",
		},
		-- back to the guard, the feet close
		{
			t = 0.78,
			pose = {
				root = { 0, 0, 0, -0.05 },
				waist = { 0, 0, 0 },
				rShoulder = { 35.1, -3.5, 4.9 },
				rElbow = { 0, 0, 0 },
				rWrist = { -5.1, 0, -44 },
				lShoulder = { -9.9, -4.4, -2.7 },
				lElbow = { 34.7, 0, 0 },
				lWrist = { -15.9, 0.3, 2.5 },
				rHip = { 19.5, 0, 3 },
				lHip = { 14.8, 0, 0 },
				rKnee = { 48.5 },
				lKnee = { 30.2 },
				neck = { 0, 0, 0 },
			},
			ease = "linear",
		},
	},
	recover = 0.3,
	hit = 0.4,
	trail = { from = 0.31, to = 0.5 },
	run = true,
}

return motion
