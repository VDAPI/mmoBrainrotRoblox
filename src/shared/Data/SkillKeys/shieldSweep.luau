--!strict
-- Shield Sweep v1b "zagarniecie" (animacje.shieldSweep, R01): the shield scoops the enemies up. A deep crouch over the right
-- knee with the board low outside it (0.13, held to 0.17), then the legs straighten and the board, tilted, climbs through the front
-- in one slanting line: flat at the target's chest at 0.24, high over the left shoulder at 0.33 with the body tall on the left
-- leg and the right heel off the ground. The sword stays low behind the right hip.
-- Solved by tools/anim/film/kin.py and tarcza.py from v1b.spec.py.

local Types = require("../SkillMotionTypes")

local motion: Types.Motion = {
	keys = {
		-- the knees give, the shield drops across the front
		{
			t = 0.065,
			pose = {
				root = { -9.8, -12.2, 2.1, -0.35 },
				waist = { -7.3, -12.2, 3.3 },
				rShoulder = { -1.8, -73.1, -7.1 },
				rElbow = { 45.9, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { -10.6, -41.6, -16.7 },
				lElbow = { 79.1, 0, 0 },
				lWrist = { -49.9, 0.8, 3.8 },
				rHip = { 45.5, 9.7, 11.8 },
				lHip = { 50.2, 9.7, -6 },
				rKnee = { 73.8 },
				lKnee = { 73.2 },
				neck = { 18, 24, 0 },
			},
			ease = "linear",
		},
		-- crouched over the right knee, the board low outside it
		{
			t = 0.13,
			pose = {
				root = { -18.1, -36, 12.7, -0.95 },
				waist = { -10.4, -25.6, 17.2 },
				rShoulder = { 12.8, -85, -13.5 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 34.9, -112.3, -60.5 },
				lElbow = { 0, 0, 0 },
				lWrist = { -39.3, -32.3, 55 },
				rHip = { 80.5, 28.8, 35.5 },
				lHip = { 94.5, 28.8, -37 },
				rKnee = { 107.8 },
				lKnee = { 118.2 },
				neck = { 40, 58, 0 },
			},
			ease = "out",
		},
		-- held, a last bit lower
		{
			t = 0.17,
			pose = {
				root = { -19, -39.5, 15, -1.05 },
				waist = { -10.1, -26.8, 19.6 },
				rShoulder = { 10.3, -90, -17.9 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -43.9 },
				lShoulder = { 13.1, -120, -60.4 },
				lElbow = { 3.5, 0, 0 },
				lWrist = { -42.3, -14.4, 55 },
				rHip = { 87, 31.6, 40 },
				lHip = { 98.8, 31.6, -40 },
				rKnee = { 112.8 },
				lKnee = { 120 },
				neck = { 40, 62, 0 },
			},
			ease = "linear",
		},
		-- the legs drive, the board starts up
		{
			t = 0.205,
			pose = {
				root = { -17.1, -18.9, 5.7, -0.75 },
				waist = { -4.9, -18.1, 3.5 },
				rShoulder = { 21.1, -90, 6.7 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { -0.2, -65.2, -72.8 },
				lElbow = { 79.8, 0, 0 },
				lWrist = { -44.9, 13.9, 36.8 },
				rHip = { 64.8, 15.1, 27.2 },
				lHip = { 81.8, 15.1, -21.8 },
				rKnee = { 97.5 },
				lKnee = { 102.2 },
				neck = { 24, 36, 0 },
			},
			ease = "in",
		},
		-- HIT: the tilted board flat at the target, climbing
		{
			t = 0.24,
			pose = {
				root = { -8, 2, -0.3, -0.38 },
				waist = { -2, -8, 0.2 },
				rShoulder = { 17.1, -90, 32 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 17.9, -50.6, -97.3 },
				lElbow = { 85.9, 0, 0 },
				lWrist = { -38.9, 37.9, 55 },
				rHip = { 34.2, -1.6, 17.8 },
				lHip = { 54, -1.6, -10.8 },
				rKnee = { 68.2 },
				lKnee = { 66 },
				neck = { 10, 6, 0 },
			},
			ease = "linear",
		},
		-- on up to the left
		{
			t = 0.28,
			pose = {
				root = { -1, 14, -0.2, -0.12 },
				waist = { 3.8, 4, 1.2 },
				rShoulder = { 10.9, -90, 42.2 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 15.1, -72.3, -107.1 },
				lElbow = { 53.9, 0, 0 },
				lWrist = { -39.8, 44.6, 55 },
				rHip = { 14, -11.2, 13.5 },
				lHip = { 28, -11.2, -7.8 },
				rKnee = { 46.5 },
				lKnee = { 26.2 },
				neck = { -3, -18, 0 },
			},
			ease = "linear",
		},
		-- tall: the board high over the left shoulder
		{
			t = 0.33,
			pose = {
				root = { 2.8, 22, 1.1, -0.05 },
				waist = { 8.6, 16.5, 6.8 },
				rShoulder = { 4.2, -90, 44.6 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, 25.4 },
				lShoulder = { -9, -81.7, -113.4 },
				lElbow = { 26.5, 0, 0 },
				lWrist = { -55, 41.1, 55 },
				rHip = { 11, -17.6, 13 },
				lHip = { 15.8, -17.6, -7.5 },
				rKnee = { 53 },
				lKnee = { 7.2 },
				neck = { -14, -38, 0 },
			},
			ease = "out",
		},
		-- it hangs there, the heel comes down
		{
			t = 0.43,
			pose = {
				root = { 2.8, 20, 1, -0.1 },
				waist = { 5.1, 12.1, 3.2 },
				rShoulder = { 12.1, -90, 47.4 },
				rElbow = { 0, 0, 0 },
				rWrist = { -60, 0, -60 },
				lShoulder = { 2.6, -76, -111.8 },
				lElbow = { 26.2, 0, 0 },
				lWrist = { -55, 33.6, 55 },
				rHip = { 4.8, -16, 11.5 },
				lHip = { 20, -16, -7.8 },
				rKnee = { 38 },
				lKnee = { 16 },
				neck = { -9, -32, 0 },
			},
		},
		-- the board sinks, the sword comes round outside
		{
			t = 0.54,
			pose = {
				root = { -2, 10, -0.3, -0.2 },
				waist = { 0, 6, 0 },
				rShoulder = { -10.5, -90, 19.2 },
				rElbow = { 62.8, 0, 0 },
				rWrist = { -60, 0, -56.1 },
				lShoulder = { -10.1, -14.8, -52.9 },
				lElbow = { 77.7, 0, 0 },
				lWrist = { -55, 17.3, 29.6 },
				rHip = { 20.5, -8, 9.8 },
				lHip = { 37, -8, -5.8 },
				rKnee = { 55 },
				lKnee = { 41 },
				neck = { 2, -16, 0 },
			},
		},
		-- the feet close
		{
			t = 0.62,
			pose = {
				root = { -1, 3, -0.1, -0.1 },
				waist = { 0, 3, 0 },
				rShoulder = { -6.9, -28.6, -5.1 },
				rElbow = { 55.3, 0, 0 },
				rWrist = { -27.3, 0, 6.9 },
				lShoulder = { -21.6, -3.7, -10.9 },
				lElbow = { 65.2, 0, 0 },
				lWrist = { -41.5, 2.7, 8.1 },
				rHip = { 22, -2.4, 3 },
				lHip = { 27.2, -2.4, -2.5 },
				rKnee = { 50 },
				lKnee = { 39.8 },
				neck = { 1, -6, 0 },
			},
		},
	},
	recover = 0.28,
	hit = 0.24,
	run = true,
}

return motion
