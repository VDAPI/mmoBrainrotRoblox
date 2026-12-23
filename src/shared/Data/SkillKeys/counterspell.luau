--!strict
-- Counterspell v1a (animacje.counterspell, R01): "Enough!". 0.085: the shoulders turn left, the
-- weapon stands upright, the left palm is drawn back to the ribs, the front foot lifts. 0.16 (release): the foot stamps, the
-- body turns side on and the open left palm (fingers up) shoots out at the caster's face; the weapon snaps down level beside
-- the hip and fires. 0.20-0.27: a stop, the palm pressed a little further. 0.335: the spell is put out: the hand is wrenched
-- down past the hip, the knees give, the weapon comes up. 0.41: straightens.
-- Main keys = wand (FORWARD mount); variant staff (UPRIGHT mount). `run`: on the move the arms and the waist play it alone.
-- Arms by palm.py (stormArmor/burza.py), then tools/anim/film/kin.py from v1a.spec.py; joints as in Data/SkillMotions.

local Types = require("../SkillMotionTypes")

local variants: { Types.Variant } = {
	{
		weapon = "staff",
		keys = {
			-- windup: the palm drawn to the shoulder, the weapon upright, the front foot up
			{
				t = 0.085,
				pose = {
					root = { 2, 12, 0, -0.06 },
					waist = { 3, 20, 0 },
					rShoulder = { -92.7, 41.4, 27.7 },
					rElbow = { 82.2, 0, 0 },
					rWrist = { 18.4, 0, -13.9 },
					lShoulder = { -17.9, -13.1, -47.4 },
					lElbow = { 101.4, 0, 0 },
					lWrist = { 30, 0, 0 },
					rHip = { 35.8, -36.7, 8.8 },
					lHip = { 43, -9.9, -2.7 },
					rKnee = { 72.6 },
					lKnee = { 65.5 },
					neck = { -4.5, -32.1, 0 },
				},
				ease = "out",
			},
			-- RELEASE: stamp, the palm stops the caster, the weapon snaps level under it
			{
				t = 0.16,
				pose = {
					root = { -1, -20, 0, -0.03 },
					waist = { 0, -32, 0 },
					rShoulder = { -106.9, 115, 54.4 },
					rElbow = { 79.4, 0, 0 },
					rWrist = { 59.9, 0, -31.2 },
					lShoulder = { 36.7, 2.6, -103 },
					lElbow = { 17.6, 0, 0 },
					lWrist = { 31.5, 0, -60 },
					rHip = { 36.3, -21.9, 10.5 },
					lHip = { 21.3, 21.1, -2.5 },
					rKnee = { 64 },
					lKnee = { 16.1 },
					neck = { 0.9, 52, 0 },
				},
				ease = "in",
			},
			-- pressed a hand further
			{
				t = 0.2,
				pose = {
					root = { -3, -21, 0, -0.06 },
					waist = { -4, -33, 0 },
					rShoulder = { -107.9, 121, 50.4 },
					rElbow = { 79.4, 0, 0 },
					rWrist = { 59.9, 0, -31.2 },
					lShoulder = { 39.2, -1.9, -111 },
					lElbow = { 5.6, 0, 0 },
					lWrist = { 31.5, 0, -60 },
					rHip = { 40.9, -20.8, 10 },
					lHip = { 26.4, 22.3, -1.9 },
					rKnee = { 68 },
					lKnee = { 21.9 },
					neck = { 5.1, 54.3, 0 },
				},
				ease = "out",
			},
			-- the stop: nothing moves
			{
				t = 0.27,
				pose = {
					root = { -4, -21, 0, -0.07 },
					waist = { -5, -33, 0 },
					rShoulder = { -109.9, 122, 50.4 },
					rElbow = { 80.4, 0, 0 },
					rWrist = { 59.9, 0, -29.2 },
					lShoulder = { 39.7, -1.9, -112.5 },
					lElbow = { 3.1, 0, 0 },
					lWrist = { 31, 0, -60 },
					rHip = { 42.7, -20.9, 9.7 },
					lHip = { 28.2, 22.4, -1.6 },
					rKnee = { 69.5 },
					lKnee = { 23.5 },
					neck = { 6.7, 54.4, 0 },
				},
				ease = "linear",
			},
			-- snuffed: the hand wrenched down past the hip
			{
				t = 0.335,
				pose = {
					root = { -3, 2, 3, -0.4 },
					waist = { -9, 14, 4 },
					rShoulder = { -87.9, 74, 14.4 },
					rElbow = { 82.4, 0, 0 },
					rWrist = { 33.9, 0, -26.2 },
					lShoulder = { -10.9, -23.8, -33.1 },
					lElbow = { 51.2, 0, 0 },
					lWrist = { -15, 0, 0 },
					rHip = { 57.1, -35.8, 16.8 },
					lHip = { 65.6, -12.5, -13.8 },
					rKnee = { 102.6 },
					lKnee = { 77.7 },
					neck = { 10.4, -17.2, 0 },
				},
				ease = "inOut",
			},
			-- straightens
			{
				t = 0.41,
				pose = {
					root = { 0, 1, 0, -0.1 },
					waist = { -3, 4, 0 },
					rShoulder = { -55.9, 98.4, 29 },
					rElbow = { 60, 0, 0 },
					rWrist = { 6.8, 0, -24 },
					lShoulder = { -15.2, -14.8, -9.7 },
					lElbow = { 38, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 40.9, -21.2, 5.8 },
					lHip = { 40.5, 2.9, -0.2 },
					rKnee = { 76.5 },
					lKnee = { 59.9 },
					neck = { 3, -5, 0 },
				},
				ease = "inOut",
			},
		},
	},
}

local motion: Types.Motion = {
	keys = {
		-- windup: the palm drawn to the shoulder, the weapon upright, the front foot up
		{
			t = 0.085,
			pose = {
				root = { 2, 12, 0, -0.06 },
				waist = { 3, 20, 0 },
				rShoulder = { -20.5, -130.9, 20.2 },
				rElbow = { 126.5, 0, 0 },
				rWrist = { -15.2, 0, -9 },
				lShoulder = { -17.9, -13.1, -47.4 },
				lElbow = { 101.4, 0, 0 },
				lWrist = { 30, 0, 0 },
				rHip = { 35.8, -36.7, 8.8 },
				lHip = { 43, -9.9, -2.7 },
				rKnee = { 72.6 },
				lKnee = { 65.5 },
				neck = { -4.5, -32.1, 0 },
			},
			ease = "out",
		},
		-- RELEASE: stamp, the palm stops the caster, the weapon snaps level under it
		{
			t = 0.16,
			pose = {
				root = { -1, -20, 0, -0.03 },
				waist = { 0, -32, 0 },
				rShoulder = { 21.6, 44.6, 42.1 },
				rElbow = { 51, 0, 0 },
				rWrist = { -50.9, 0, -1 },
				lShoulder = { 36.7, 2.6, -103 },
				lElbow = { 17.6, 0, 0 },
				lWrist = { 31.5, 0, -60 },
				rHip = { 36.3, -21.9, 10.5 },
				lHip = { 21.3, 21.1, -2.5 },
				rKnee = { 64 },
				lKnee = { 16.1 },
				neck = { 0.9, 52, 0 },
			},
			ease = "in",
		},
		-- pressed a hand further
		{
			t = 0.2,
			pose = {
				root = { -3, -21, 0, -0.06 },
				waist = { -4, -33, 0 },
				rShoulder = { 30.1, 56.1, 48.3 },
				rElbow = { 40.4, 0, 0 },
				rWrist = { -51.5, 0, 1.8 },
				lShoulder = { 39.2, -1.9, -111 },
				lElbow = { 5.6, 0, 0 },
				lWrist = { 31.5, 0, -60 },
				rHip = { 40.9, -20.8, 10 },
				lHip = { 26.4, 22.3, -1.9 },
				rKnee = { 68 },
				lKnee = { 21.9 },
				neck = { 5.1, 54.3, 0 },
			},
			ease = "out",
		},
		-- the stop: nothing moves
		{
			t = 0.27,
			pose = {
				root = { -4, -21, 0, -0.07 },
				waist = { -5, -33, 0 },
				rShoulder = { 21.6, 46.6, 45.1 },
				rElbow = { 59, 0, 0 },
				rWrist = { -56.9, 0, 1 },
				lShoulder = { 39.7, -1.9, -112.5 },
				lElbow = { 3.1, 0, 0 },
				lWrist = { 31, 0, -60 },
				rHip = { 42.7, -20.9, 9.7 },
				lHip = { 28.2, 22.4, -1.6 },
				rKnee = { 69.5 },
				lKnee = { 23.5 },
				neck = { 6.7, 54.4, 0 },
			},
			ease = "linear",
		},
		-- snuffed: the hand wrenched down past the hip
		{
			t = 0.335,
			pose = {
				root = { -3, 2, 3, -0.4 },
				waist = { -9, 14, 4 },
				rShoulder = { -36.4, -63.4, 23.1 },
				rElbow = { 103, 0, 0 },
				rWrist = { -17.9, 0, 12 },
				lShoulder = { -10.9, -23.8, -33.1 },
				lElbow = { 51.2, 0, 0 },
				lWrist = { -15, 0, 0 },
				rHip = { 57.1, -35.8, 16.8 },
				lHip = { 65.6, -12.5, -13.8 },
				rKnee = { 102.6 },
				lKnee = { 77.7 },
				neck = { 10.4, -17.2, 0 },
			},
			ease = "inOut",
		},
		-- straightens
		{
			t = 0.41,
			pose = {
				root = { 0, 1, 0, -0.1 },
				waist = { -3, 4, 0 },
				rShoulder = { -21.4, -14.4, 7.1 },
				rElbow = { 64, 0, 0 },
				rWrist = { -24.9, 0, -4 },
				lShoulder = { -15.2, -14.8, -9.7 },
				lElbow = { 38, 0, 0 },
				lWrist = { 0, 0, 0 },
				rHip = { 40.9, -21.2, 5.8 },
				lHip = { 40.5, 2.9, -0.2 },
				rKnee = { 76.5 },
				lKnee = { 59.9 },
				neck = { 3, -5, 0 },
			},
			ease = "inOut",
		},
	},
	recover = 0.2,
	release = 0.16,
	run = true,
	variants = variants,
}

return motion
