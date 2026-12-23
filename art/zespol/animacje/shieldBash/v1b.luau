--!strict
-- Shield Bash v1b "hak" (animacje.shieldBash, R01): an uppercut with the rim of the shield. A deep crouch turned left, the
-- shield low behind the left hip with its face to the player's camera (0.115, held to 0.155), then the legs drive and the rim
-- swings up through the front: under the target's chin at 0.22, high in front of the left shoulder at 0.29 with the left knee up
-- and the body tall on the right leg. At 0.49 the left foot stamps down and the shield drops into the guard. The face stays
-- turned to the camera all the way; the sword fist sits at the right hip, the blade along the camera's view.
-- Solved by tools/anim/film/kin.py and shieldSweep/tarcza.py from v1b.spec.py.

return {
	keys = {
		-- the knees give
		{
			t = 0.06,
			pose = {
				root = { -5.9, 12.1, -1.3, -0.4 },
				waist = { -7.3, 12.2, -3.3 },
				rShoulder = { -38.3, -55.9, 6.8 },
				rElbow = { 109.9, 0, 0 },
				rWrist = { -58.7, 0, 57.9 },
				lShoulder = { 1.3, -10, -10.3 },
				lElbow = { 50.8, 0, 0 },
				lWrist = { -1.1, 2.9, 14.4 },
				rHip = { 60.2, -9.7, 4.8 },
				lHip = { 43.8, -9.7, -8.2 },
				rKnee = { 90.8 },
				lKnee = { 88.8 },
				neck = { 14, -24, 0 },
			},
			ease = "linear",
		},
		-- crouched, the shield low behind the left hip, its face to the camera
		{
			t = 0.115,
			pose = {
				root = { -12.6, 26.7, -6.2, -0.76 },
				waist = { -8, 26.7, -10.3 },
				rShoulder = { -10.1, -90, 48.9 },
				rElbow = { 66.9, 0, 0 },
				rWrist = { -51.5, 0, 39.4 },
				lShoulder = { 36.6, 0, 7.2 },
				lElbow = { 2.4, 0, 0 },
				lWrist = { 52.1, 0.9, 31.7 },
				rHip = { 88.2, -21.3, 15 },
				lHip = { 56.5, -21.3, -25.8 },
				rKnee = { 117 },
				lKnee = { 112.5 },
				neck = { 27, -52, 0 },
			},
			ease = "out",
		},
		-- held, a last bit lower
		{
			t = 0.155,
			pose = {
				root = { -13.8, 31, -8.2, -0.86 },
				waist = { -7.9, 28.9, -12.8 },
				rShoulder = { -2.9, -90, 69.1 },
				rElbow = { 53.9, 0, 0 },
				rWrist = { -48.4, 0, -34.8 },
				lShoulder = { 35.8, -6, 6.2 },
				lElbow = { 4.8, 0, 0 },
				lWrist = { 55, 15.6, 43.1 },
				rHip = { 93, -24.8, 18.5 },
				lHip = { 62, -24.8, -30 },
				rKnee = { 120 },
				lKnee = { 118.2 },
				neck = { 31, -58, 0 },
			},
			ease = "linear",
		},
		-- the legs drive, the rim swings forward from below
		{
			t = 0.19,
			pose = {
				root = { -9.9, 6.1, -1.1, -0.62 },
				waist = { -3.9, 8, -1 },
				rShoulder = { -61.8, -75.2, 42.1 },
				rElbow = { 119.5, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 87.4, -11.6, 6.1 },
				lElbow = { 0.7, 0, 0 },
				lWrist = { 11, -10.1, -6 },
				rHip = { 75.8, -4.9, 6.2 },
				lHip = { 47.8, -4.9, -18.8 },
				rKnee = { 99 },
				lKnee = { 111 },
				neck = { 14, -14, 0 },
			},
			ease = "in",
		},
		-- HIT: the rim under the chin, the body shooting up
		{
			t = 0.22,
			pose = {
				root = { -1.9, -16, 0.6, -0.14 },
				waist = { 1.6, -22, -1.2 },
				rShoulder = { -20.4, 8.2, 15 },
				rElbow = { 59.9, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 113.8, 55.1, 27.6 },
				lElbow = { 4.1, 0, 0 },
				lWrist = { 21.9, -5.4, -4.7 },
				rHip = { 31.2, 12.8, 2 },
				lHip = { 50.5, 12.8, -8 },
				rKnee = { 31.2 },
				lKnee = { 96 },
				neck = { 0, 38, 0 },
			},
			ease = "linear",
		},
		-- on up through the chin, the left knee follows
		{
			t = 0.29,
			pose = {
				root = { 6.4, -24.2, -2.9, 0.06 },
				waist = { 4.9, -28.3, -6.3 },
				rShoulder = { 22.4, 38.4, 21.6 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 121, 52.1, 5.3 },
				lElbow = { 2.3, 0, 0 },
				lWrist = { 26.4, -4.8, 6.6 },
				rHip = { 12, 19.3, 2.8 },
				lHip = { 64.8, 19.3, -10 },
				rKnee = { 11.5 },
				lKnee = { 106.5 },
				neck = { -15, 52, 0 },
			},
			ease = "out",
		},
		-- he hangs on the toes
		{
			t = 0.4,
			pose = {
				root = { 3.8, -20, -1.4, -0.06 },
				waist = { 3.6, -24.1, -3.5 },
				rShoulder = { 21.6, 28.8, 19 },
				rElbow = { 3.6, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 122.4, 50, 11.3 },
				lElbow = { 2.3, 0, 0 },
				lWrist = { 20.3, -4.2, 3.7 },
				rHip = { 23.5, 16, 2.5 },
				lHip = { 66.8, 16, -8.2 },
				rKnee = { 28 },
				lKnee = { 95.5 },
				neck = { -9, 44, 0 },
			},
		},
		-- the left foot stamps down, the shield drops into the guard
		{
			t = 0.49,
			pose = {
				root = { -5, -8, 0.7, -0.38 },
				waist = { -2.9, -8, 0.8 },
				rShoulder = { -26.3, -17.7, 10.9 },
				rElbow = { 82.2, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 89.5, -1.3, -13 },
				lElbow = { 53.6, 0, 0 },
				lWrist = { -14.5, -4.5, 4.4 },
				rHip = { 52, 6.4, 3 },
				lHip = { 55.5, 6.4, -7.2 },
				rKnee = { 67.2 },
				lKnee = { 60 },
				neck = { 8, 16, 0 },
			},
			ease = "in",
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
				lShoulder = { -16.3, 9.2, -9.1 },
				lElbow = { 80, 0, 0 },
				lWrist = { -9.1, 3.7, 9 },
				rHip = { 24, 1.6, 2 },
				lHip = { 31.5, 1.6, -3 },
				rKnee = { 36.8 },
				lKnee = { 46.8 },
				neck = { 1, 3, 0 },
			},
		},
	},
	recover = 0.28,
	hit = 0.22,
	run = true,
}
