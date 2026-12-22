--!strict
-- Mighty Strike v1b (animacje.mightyStrike, R01): a flat, hip-driven sweep. The left foot steps out in front and the
-- whole body winds right on wide, bent legs: the blade is drawn back flat past the right shoulder, the shield pushed
-- across the chest. Then the hips unwind first, the waist follows and the arm swings out to the side, so at the hit
-- (0.3) the blade runs level at chest height and points at the target (the arm out to the right: the FORWARD blade
-- lies flat ahead of the fist), and carries on to the left while the shield tears back. Held low and turned left,
-- then the left foot steps back, rest.
-- Generated from grip / blade-aim / ankle targets (FK of body B), numbers rounded; joints as in Data/SkillMotions.

type Pose = { [string]: { number } }
type Ease = "linear" | "in" | "out" | "inOut" | "snap" | "back"
type Key = { t: number, pose: Pose, ease: Ease? }
type Variant = { weapon: string?, keys: { Key }, recover: number?, trail: { from: number, to: number }? }
type Motion = {
	keys: { Key },
	recover: number,
	run: boolean?,
	hit: number?,
	trail: { from: number, to: number }?,
	variants: { Variant }?,
}

local function k(t: number, pose: Pose, ease: Ease?): Key
	return { t = t, pose = pose, ease = ease }
end

local motion: Motion = {
	keys = {
		-- step: the left foot out in front, the blade starts back
		k(0.08, {
			root = { 0, -12, 0, -0.15 },
			waist = { 0, -12, 0 },
			rShoulder = { -27, -37, 62 },
			rElbow = { 104.5, 0, 0 },
			rWrist = { -54, 0, -12 },
			lShoulder = { 50, -15, -10 },
			lElbow = { 60, 0, 0 },
			rHip = { 24.8, 9.6, 0.2 },
			lHip = { 45.5, 9.6, -4.5 },
			rKnee = { 46.2 },
			lKnee = { 69.5 },
			neck = { 0, 24, 0 },
		}, "out"),
		-- coil: hips and waist wound right, blade drawn back flat
		k(0.19, {
			root = { -4, -32, 0, -0.38 },
			waist = { -6, -30, 0 },
			rShoulder = { 13.5, -35.5, 86.5 },
			rElbow = { 85.5, 0, 0 },
			rWrist = { -56, 0, 0.5 },
			lShoulder = { 75, -35, -10 },
			lElbow = { 55, 0, 0 },
			rHip = { 45.2, 25.6, 3.5 },
			lHip = { 52.5, 25.6, -9 },
			rKnee = { 72 },
			lKnee = { 60.5 },
			neck = { 6.2, 62.5, 0 },
		}, "inOut"),
		-- HIT: hips unwound, level blade at chest height points at the target
		k(0.3, {
			root = { -8, 8, 0, -0.35 },
			waist = { -6, 14, 0 },
			rShoulder = { 11, 32, 100 },
			rElbow = { 17, 0, 0 },
			rWrist = { -35, 0, 0.5 },
			lShoulder = { -15, 0, -25 },
			lElbow = { 55, 0, 0 },
			rHip = { 40.2, -6.4, -1 },
			lHip = { 57.5, -6.4, -5.8 },
			rKnee = { 70.2 },
			lKnee = { 46 },
			neck = { 13.5, -22.5, 0 },
		}, "in"),
		-- follow-through: carried round to the left
		k(0.39, {
			root = { -10, 30, 0, -0.45 },
			waist = { -8, 32, 0 },
			rShoulder = { 73, 49, 16 },
			rElbow = { 0, 0, 0 },
			rWrist = { -60, 0, 60 },
			lShoulder = { -35, 0, -35 },
			lElbow = { 60, 0, 0 },
			rHip = { 40.8, -24, -3.8 },
			lHip = { 66, -24, -7.5 },
			rKnee = { 79.2 },
			lKnee = { 49.2 },
			neck = { 12.3, -63.7, 0 },
		}, "snap"),
		-- hold low, turned left
		k(0.52, {
			root = { -6, 24, 0, -0.38 },
			waist = { -4, 22, 0 },
			rShoulder = { 62.5, 34, 2.5 },
			rElbow = { 0, 0, 0 },
			rWrist = { -60, 0, 4 },
			lShoulder = { -20, 0, -28 },
			lElbow = { 50, 0, 0 },
			rHip = { 35.5, -19.2, -1.5 },
			lHip = { 57.8, -19.2, -5.8 },
			rKnee = { 72.5 },
			lKnee = { 44.2 },
			neck = { 8.2, -46.5, 0 },
		}, "inOut"),
		-- left foot steps back
		k(0.64, {
			root = { -2, 6, 0, -0.12 },
			waist = { -2, 6, 0 },
			rShoulder = { 16.5, -2.5, -3 },
			rElbow = { 29, 0, 0 },
			rWrist = { -46.5, 0, -2 },
			lShoulder = { 5, 0, -10 },
			lElbow = { 30, 0, 0 },
			rHip = { 20, -4.8, 0 },
			lHip = { 39.8, -4.8, -2.2 },
			rKnee = { 39.8 },
			lKnee = { 57.8 },
			neck = { 3.9, -12, 0 },
		}, "inOut"),
	},
	recover = 0.3,
	run = true,
	hit = 0.3,
	trail = { from = 0.22, to = 0.42 },
	variants = {
		{
			weapon = "slash2h",
			keys = {
				-- step: the left foot out in front, the blade starts back
				k(0.08, {
					root = { 0, -12, 0, -0.15 },
					waist = { 0, -12, 0 },
					rShoulder = { 13.5, 8.5, -25 },
					rElbow = { 50.5, 0, 0 },
					rWrist = { -60, 0, -39 },
					lShoulder = { 46.5, -57.5, 16 },
					lElbow = { 8.5, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 24.8, 9.6, 0.2 },
					lHip = { 45.5, 9.6, -4.5 },
					rKnee = { 46.2 },
					lKnee = { 69.5 },
					neck = { 0, 24, 0 },
				}, "out"),
				-- coil: hips and waist wound right, blade drawn back flat
				k(0.19, {
					root = { -4, -26, 0, -0.38 },
					waist = { -6, -18, 0 },
					rShoulder = { -49.5, -40.5, 28 },
					rElbow = { 123, 0, 0 },
					rWrist = { -60, 0, -36 },
					lShoulder = { 56.5, -44.5, 45 },
					lElbow = { 0, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 44.5, 20.8, 2.8 },
					lHip = { 53.2, 20.8, -8.2 },
					rKnee = { 72.8 },
					lKnee = { 59.5 },
					neck = { 7.9, 44.5, 0 },
				}, "inOut"),
				-- HIT: hips unwound, level blade at chest height points at the target
				k(0.3, {
					root = { -8, 0, 0, -0.35 },
					waist = { -6, 2, 0 },
					rShoulder = { 76.5, 21, -2 },
					rElbow = { 0, 0, 0 },
					rWrist = { -60, 0, -12 },
					lShoulder = { 67, -47, 12 },
					lElbow = { 3, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 42, 0, 0 },
					lHip = { 58, 0, -5.8 },
					rKnee = { 70.2 },
					lKnee = { 50 },
					neck = { 14, -2, 0 },
				}, "in"),
				-- follow-through: carried round to the left
				k(0.39, {
					root = { -10, 30, 0, -0.45 },
					waist = { -8, 32, 0 },
					rShoulder = { 66.5, 31.5, 7 },
					rElbow = { 0, 0, 0 },
					rWrist = { -60, 0, -1 },
					lShoulder = { 59.5, -31, 30 },
					lElbow = { 2.5, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 40.8, -24, -3.8 },
					lHip = { 66, -24, -7.5 },
					rKnee = { 79.2 },
					lKnee = { 49.2 },
					neck = { 12.3, -63.7, 0 },
				}, "snap"),
				-- hold low, turned left
				k(0.52, {
					root = { -6, 24, 0, -0.38 },
					waist = { -4, 22, 0 },
					rShoulder = { 59, 37, 10 },
					rElbow = { 0, 0, 0 },
					rWrist = { -60, 0, 16 },
					lShoulder = { 57, -26.5, 36 },
					lElbow = { 0.5, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 35.5, -19.2, -1.5 },
					lHip = { 57.8, -19.2, -5.8 },
					rKnee = { 72.5 },
					lKnee = { 44.2 },
					neck = { 8.2, -46.5, 0 },
				}, "inOut"),
				-- left foot steps back
				k(0.64, {
					root = { -2, 6, 0, -0.12 },
					waist = { -2, 6, 0 },
					rShoulder = { 28, -14.5, -22 },
					rElbow = { 22, 0, 0 },
					rWrist = { -56.5, 0, -7.5 },
					lShoulder = { 45.5, -28, 36 },
					lElbow = { 1, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 20, -4.8, 0 },
					lHip = { 39.8, -4.8, -2.2 },
					rKnee = { 39.8 },
					lKnee = { 57.8 },
					neck = { 3.9, -12, 0 },
				}, "inOut"),
			},
			trail = { from = 0.22, to = 0.42 },
		},
	},
}

return motion
