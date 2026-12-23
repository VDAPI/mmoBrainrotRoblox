--!strict
-- Shield Bash v1a "prosta" (animacje.shieldBash, R01): a straight punch with the flat of the shield. The body winds up to the
-- LEFT over a long back leg, the shield cocked behind the left shoulder with its face to the player's camera (0.115, held to
-- 0.155). The hips fire first, the left foot stamps and at 0.22 the upright board stands flat in the target's face, the left
-- shoulder thrown forward. It presses on (0.275), throws the shield back and down to the shoulder (0.35), presses again (0.44) and comes home outside.
-- The sword fist sits at the right hip, the blade along the camera's view, so only the shield is seen to strike.
-- Solved by tools/anim/film/kin.py and shieldSweep/tarcza.py from v1a.spec.py.

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- the shield swings back past the hip, the sword comes in front
		{
			t = 0.06,
			pose = {
				root = { 2, 12, 0.4, -0.15 },
				waist = { -1.8, 14, -0.9 },
				rShoulder = { -21.9, -52.6, 14.2 },
				rElbow = { 72.1, 0, 0 },
				rWrist = { -44.3, 0, -60 },
				lShoulder = { 3.9, -2.3, -4.9 },
				lElbow = { 94.1, 0, 0 },
				lWrist = { 3.2, 8.5, 18.1 },
				rHip = { 4.2, -9.6, 3.5 },
				lHip = { 30.5, -9.6, -1 },
				rKnee = { 63.8 },
				lKnee = { 58.8 },
				neck = { 0, -26, 0 },
			},
			ease = "linear",
		},
		-- cocked: chest turned left, the shield behind the shoulder, its face to the camera
		{
			t = 0.115,
			pose = {
				root = { 6.4, 24.2, 2.9, -0.34 },
				waist = { -0.6, 32, -0.8 },
				rShoulder = { -20.2, -70.2, 23.5 },
				rElbow = { 66.5, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 58.8, 1.8, 11.4 },
				lElbow = { 66.9, 0, 0 },
				lWrist = { -3.7, 7.9, 25.5 },
				rHip = { -49.8, -19.3, 2.2 },
				lHip = { 56.2, -19.3, -4 },
				rKnee = { 6.2 },
				lKnee = { 91.8 },
				neck = { -6, -56, 0 },
			},
			ease = "out",
		},
		-- held, sinking on the right leg
		{
			t = 0.155,
			pose = {
				root = { 6.9, 30.2, 4, -0.5 },
				waist = { 0, 34, 0 },
				rShoulder = { -25.5, -81.2, 33.6 },
				rElbow = { 67.6, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 86.3, 11.8, 21.2 },
				lElbow = { 38, 0, 0 },
				lWrist = { -1.4, 10.9, 24.8 },
				rHip = { -50.2, -24.2, 1.8 },
				lHip = { 79, -24.2, -7 },
				rKnee = { 15.5 },
				lKnee = { 103 },
				neck = { -8, -64, 0 },
			},
			ease = "linear",
		},
		-- the hips go first, the shield still at the shoulder
		{
			t = 0.19,
			pose = {
				root = { -4, -4, 0.3, -0.42 },
				waist = { -1.9, 22, -0.6 },
				rShoulder = { -53.4, -55.7, 20.6 },
				rElbow = { 98.3, 0, 0 },
				rWrist = { -60, 0, -56.8 },
				lShoulder = { 120.3, -97.6, -63 },
				lElbow = { 66.9, 0, 0 },
				lWrist = { -8.5, 12.5, 31.8 },
				rHip = { -20.8, 3.2, 6.5 },
				lHip = { 74.8, 3.2, -7.5 },
				rKnee = { 39.8 },
				lKnee = { 68.8 },
				neck = { 6, -18, 0 },
			},
			ease = "in",
		},
		-- HIT: the left foot stamps, the shield flat in the target's face
		{
			t = 0.22,
			pose = {
				root = { -12.8, -24.6, 5.8, -0.52 },
				waist = { -1.8, -30, 2.4 },
				rShoulder = { -20.3, 23.7, 28.5 },
				rElbow = { 68.4, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 180, -37.1, -10.4 },
				lElbow = { 17, 0, 0 },
				lWrist = { -19.5, -3.9, 31.4 },
				rHip = { -0.5, 19.7, 10.2 },
				lHip = { 76.2, 19.7, -10.8 },
				rKnee = { 57 },
				lKnee = { 53.2 },
				neck = { 17, 54, 0 },
			},
			ease = "linear",
		},
		-- driven through with the shoulder
		{
			t = 0.275,
			pose = {
				root = { -15.5, -31.3, 9.2, -0.66 },
				waist = { -2.6, -34.1, 5.4 },
				rShoulder = { -16.5, 31.1, 26.4 },
				rElbow = { 71.7, 0, 0 },
				rWrist = { -60, 0, -13.4 },
				lShoulder = { 180, -17.7, -5 },
				lElbow = { 20.2, 0, 0 },
				lWrist = { -26.9, 3.4, 25.8 },
				rHip = { 7.5, 25, 12.2 },
				lHip = { 91, 25, -13.8 },
				rKnee = { 69 },
				lKnee = { 69.5 },
				neck = { 24, 64, 0 },
			},
			ease = "out",
		},
		-- the blow rings back through the arm
		{
			t = 0.35,
			pose = {
				root = { -6.8, -15.1, 1.8, -0.42 },
				waist = { 2.5, -17, -1.6 },
				rShoulder = { -45.8, -3, 10.9 },
				rElbow = { 87.2, 0, 0 },
				rWrist = { -60, 0, 8.5 },
				lShoulder = { 133.6, -57.2, -18.8 },
				lElbow = { 125.4, 0, 0 },
				lWrist = { -55, 15.2, 9.3 },
				rHip = { -12.5, 12.1, 8.5 },
				lHip = { 60.2, 12.1, -7.8 },
				rKnee = { 46.2 },
				lKnee = { 37 },
				neck = { 4, 32, 0 },
			},
		},
		-- pressed out again
		{
			t = 0.44,
			pose = {
				root = { -13.5, -26.8, 6.7, -0.6 },
				waist = { -2.3, -28.1, 3.2 },
				rShoulder = { -25.2, 20.1, 21.2 },
				rElbow = { 78.5, 0, 0 },
				rWrist = { -60, 0, -2.6 },
				lShoulder = { 180, -19.3, -13.3 },
				lElbow = { 19.1, 0, 0 },
				lWrist = { -21.3, 13.8, 28 },
				rHip = { 2.5, 21.4, 11.2 },
				lHip = { 83, 21.4, -12 },
				rKnee = { 64 },
				lKnee = { 62 },
				neck = { 19, 54, 0 },
			},
		},
		-- the shield comes home outside, the back foot follows
		{
			t = 0.54,
			pose = {
				root = { -4.9, -10, 0.9, -0.3 },
				waist = { 0, -8, 0 },
				rShoulder = { -6.4, -12.6, 5.6 },
				rElbow = { 63.8, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 41, 30.9, 13.6 },
				lElbow = { 112.7, 0, 0 },
				lWrist = { -23.1, 14.3, 25.7 },
				rHip = { 24.5, 8, 6.8 },
				lHip = { 49.5, 8, -6 },
				rKnee = { 80.5 },
				lKnee = { 38.2 },
				neck = { 5, 18, 0 },
			},
		},
		-- the feet close
		{
			t = 0.62,
			pose = {
				root = { -1, -2, 0, -0.1 },
				waist = { 0, -1, 0 },
				rShoulder = { 29.8, -16.6, 3.3 },
				rElbow = { 0, 0, 0 },
				rWrist = { -8.9, 0, -54.7 },
				lShoulder = { -16.8, 11.2, -8.7 },
				lElbow = { 90, 0, 0 },
				lWrist = { -5.7, 4.6, 9.8 },
				rHip = { 21.2, 1.6, 1.5 },
				lHip = { 36.2, 1.6, -2.2 },
				rKnee = { 49.2 },
				lKnee = { 49.8 },
				neck = { 1, 3, 0 },
			},
		},
	},
	recover = 0.28,
	hit = 0.22,
	run = true,
}

return motion
