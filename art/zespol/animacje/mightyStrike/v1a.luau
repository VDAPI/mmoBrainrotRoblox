--!strict
-- Mighty Strike v1a (animacje.mightyStrike, R01): the classic diagonal cut from over the right shoulder.
-- The weight sinks onto the back (left) leg while the blade rises and is cocked back over the right shoulder (the
-- shield pushed out at the target, the waist wound right, the front foot lifted), then the front foot stamps forward
-- and the hips, waist and arm unload together: at the hit (0.3) the arm has come down the diagonal and the blade
-- (FORWARD mount: square to the fist, so the wrist is cocked down) points at the target, running on down to the left
-- hip while the shield arm tears back. A short hold, the front foot steps back, rest.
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
		-- draw: blade rising, weight back, shield out
		k(0.09, {
			root = { 4, -8, 0, -0.15 },
			waist = { 6, -18, 0 },
			rShoulder = { 78.5, 15.5, -1 },
			rElbow = { 101, 0, 0 },
			rWrist = { -60, 0, 13.5 },
			lShoulder = { 62, 18, -8 },
			lElbow = { 50, 0, 0 },
			rHip = { 19.5, 6.4, -0.2 },
			lHip = { 17.2, 6.4, -0.5 },
			rKnee = { 45.5 },
			lKnee = { 47 },
			neck = { -9.3, 26.3, 0 },
		}, "out"),
		-- windup: cocked over the shoulder, front foot up
		k(0.18, {
			root = { 6, -14, 0, -0.22 },
			waist = { 10, -28, 0 },
			rShoulder = { 127.5, 38, 20 },
			rElbow = { 46, 0, 0 },
			rWrist = { -31, 0, 1 },
			lShoulder = { 80, 22, -10 },
			lElbow = { 22, 0, 0 },
			rHip = { 50.2, 11.2, 0.2 },
			lHip = { 17.5, 11.2, -1.5 },
			rKnee = { 84.5 },
			lKnee = { 54.5 },
			neck = { -13.2, 43.2, 0 },
		}, "inOut"),
		-- HIT: stamp, blade points at the target, going down-left
		k(0.3, {
			root = { -12, 6, 0, -0.22 },
			waist = { -14, 12, 0 },
			rShoulder = { 73, -6.5, -6.5 },
			rElbow = { 0, 0, 0 },
			rWrist = { -60, 0, -33 },
			lShoulder = { -15, 0, -22 },
			lElbow = { 45, 0, 0 },
			rHip = { 50.2, -4.8, 1.5 },
			lHip = { 40.5, -4.8, -1.2 },
			rKnee = { 25.8 },
			lKnee = { 56 },
			neck = { 25.2, -19.7, 0 },
		}, "in"),
		-- follow-through: low at the left hip
		k(0.38, {
			root = { -16, 14, 0, -0.42 },
			waist = { -18, 26, 0 },
			rShoulder = { 38.5, -25, -46 },
			rElbow = { 2.5, 0, 0 },
			rWrist = { -60, 0, -17 },
			lShoulder = { -30, 0, -30 },
			lElbow = { 55, 0, 0 },
			rHip = { 70, -11.2, 1.2 },
			lHip = { 56.2, -11.2, -4.2 },
			rKnee = { 56.2 },
			lKnee = { 76.8 },
			neck = { 28.7, -45.6, 0 },
		}, "snap"),
		-- hold, a small rebound
		k(0.52, {
			root = { -12, 12, 0, -0.36 },
			waist = { -12, 20, 0 },
			rShoulder = { 45.5, -12, -34.5 },
			rElbow = { 4.5, 0, 0 },
			rWrist = { -60, 0, -13.5 },
			lShoulder = { -18, 0, -24 },
			lElbow = { 48, 0, 0 },
			rHip = { 62.5, -9.6, 1.8 },
			lHip = { 48.8, -9.6, -2.8 },
			rKnee = { 49.8 },
			lKnee = { 70.8 },
			neck = { 21.8, -34.2, 0 },
		}, "inOut"),
		-- front foot steps back
		k(0.64, {
			root = { -3, 4, 0, -0.12 },
			waist = { -3, 6, 0 },
			rShoulder = { 20.5, -1, -3.5 },
			rElbow = { 26.5, 0, 0 },
			rWrist = { -46, 0, -1.5 },
			lShoulder = { 5, 0, -10 },
			lElbow = { 30, 0, 0 },
			rHip = { 38.5, -3.2, 0.8 },
			lHip = { 24, -3.2, -0.2 },
			rKnee = { 59.5 },
			lKnee = { 41.8 },
			neck = { 5.9, -10, 0 },
		}, "inOut"),
	},
	recover = 0.3,
	run = true,
	hit = 0.3,
	trail = { from = 0.2, to = 0.42 },
	variants = {
		{
			weapon = "slash2h",
			keys = {
				-- draw: blade rising, weight back, shield out
				k(0.09, {
					root = { 4, -8, 0, -0.15 },
					waist = { 6, -18, 0 },
					rShoulder = { 48, 44, 8 },
					rElbow = { 130, 0, 0 },
					rWrist = { -60, 0, -12 },
					lShoulder = { 74, -35.5, 32 },
					lElbow = { 28.5, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 19.5, 6.4, -0.2 },
					lHip = { 17.2, 6.4, -0.5 },
					rKnee = { 45.5 },
					lKnee = { 47 },
					neck = { -9.3, 26.3, 0 },
				}, "out"),
				-- windup: cocked over the shoulder, front foot up
				k(0.18, {
					root = { 6, -14, 0, -0.22 },
					waist = { 10, -28, 0 },
					rShoulder = { 117.5, 36, -3 },
					rElbow = { 58.5, 0, 0 },
					rWrist = { -32, 0, 5 },
					lShoulder = { 128.5, -20.5, 32 },
					lElbow = { 0, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 50.2, 11.2, 0.2 },
					lHip = { 17.5, 11.2, -1.5 },
					rKnee = { 84.5 },
					lKnee = { 54.5 },
					neck = { -13.2, 43.2, 0 },
				}, "inOut"),
				-- HIT: stamp, blade points at the target, going down-left
				k(0.3, {
					root = { -12, 6, 0, -0.22 },
					waist = { -14, 12, 0 },
					rShoulder = { 37.5, -26, -44 },
					rElbow = { 32.5, 0, 0 },
					rWrist = { -60, 0, -26.5 },
					lShoulder = { 61.5, -36.5, 20 },
					lElbow = { 4.5, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 50.2, -4.8, 1.5 },
					lHip = { 40.5, -4.8, -1.2 },
					rKnee = { 25.8 },
					lKnee = { 56 },
					neck = { 25.2, -19.7, 0 },
				}, "in"),
				-- follow-through: low at the left hip
				k(0.38, {
					root = { -16, 14, 0, -0.42 },
					waist = { -18, 26, 0 },
					rShoulder = { 38.5, -25, -46 },
					rElbow = { 2.5, 0, 0 },
					rWrist = { -60, 0, -17 },
					lShoulder = { 47.5, -30, 32 },
					lElbow = { 6.5, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 70, -11.2, 1.2 },
					lHip = { 56.2, -11.2, -4.2 },
					rKnee = { 56.2 },
					lKnee = { 76.8 },
					neck = { 28.7, -45.6, 0 },
				}, "snap"),
				-- hold, a small rebound
				k(0.52, {
					root = { -12, 12, 0, -0.36 },
					waist = { -12, 20, 0 },
					rShoulder = { 45.5, -12, -34.5 },
					rElbow = { 4.5, 0, 0 },
					rWrist = { -60, 0, -13.5 },
					lShoulder = { 46.5, -30.5, 32 },
					lElbow = { 7, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 62.5, -9.6, 1.8 },
					lHip = { 48.8, -9.6, -2.8 },
					rKnee = { 49.8 },
					lKnee = { 70.8 },
					neck = { 21.8, -34.2, 0 },
				}, "inOut"),
				-- front foot steps back
				k(0.64, {
					root = { -3, 4, 0, -0.12 },
					waist = { -3, 6, 0 },
					rShoulder = { 33.5, -22, -31 },
					rElbow = { 12, 0, 0 },
					rWrist = { -54, 0, 0 },
					lShoulder = { 44.5, -25.5, 36 },
					lElbow = { 3, 0, 0 },
					lWrist = { 0, 0, 0 },
					rHip = { 38.5, -3.2, 0.8 },
					lHip = { 24, -3.2, -0.2 },
					rKnee = { 59.5 },
					lKnee = { 41.8 },
					neck = { 5.9, -10, 0 },
				}, "inOut"),
			},
			trail = { from = 0.2, to = 0.42 },
		},
	},
}

return motion
