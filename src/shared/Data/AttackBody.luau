--!strict
-- Owner 2026-12-07 ("animacje nudne", "dynamiczne"): the whole body takes part in a basic attack, not only the arms.
-- Added on top of the arms' poses (Data/AttackMotions) and the default animation by Controllers/AnimationController
-- through Logic/AttackBody: the anticipation (`wind`, reached over the windup, gone by the hit) settles the weight back
-- and turns the hips away, the blow (`hit`, rising to the server's hit time, held through the strike, released over the
-- recovery) drops the weight into a lunge towards the target and turns the hips through. Degrees and studs:
--   root  { pitch (+ leans back), yaw (+ turns left), roll, lift (studs, - drops), forward (studs, + steps in) }
--   lHip / rHip { + lifts the thigh forward }, lKnee / rKnee { + bends }
-- `mirror`: even combo steps turn the other way (the reverse cut). A running character keeps `moving` of it at full
-- speed (Logic/AttackBody.scale). Looks only.

export type Shape = { [string]: { number } }
export type Def = { wind: Shape, hit: Shape, mirror: boolean? }

local MOTIONS: { [string]: Def } = {
	slash1h = {
		wind = { root = { 4, -12, 0, -0.1, -0.1 }, rHip = { -8, 0, 0 }, lKnee = { 10, 0, 0 }, rKnee = { 8, 0, 0 } },
		hit = {
			root = { -7, 14, 0, -0.18, 0.35 },
			lHip = { 16, 0, 0 },
			lKnee = { 20, 0, 0 },
			rHip = { -14, 0, 0 },
			rKnee = { 12, 0, 0 },
		},
		mirror = true,
	},
	slash2h = {
		wind = { root = { 6, -18, 0, -0.15, -0.15 }, rHip = { -10, 0, 0 }, lKnee = { 12, 0, 0 }, rKnee = { 12, 0, 0 } },
		hit = {
			root = { -10, 18, 0, -0.3, 0.5 },
			lHip = { 22, 0, 0 },
			lKnee = { 28, 0, 0 },
			rHip = { -18, 0, 0 },
			rKnee = { 16, 0, 0 },
		},
		mirror = true,
	},
	thrust = {
		wind = { root = { 3, -6, 0, -0.12, -0.25 }, rKnee = { 14, 0, 0 }, rHip = { -6, 0, 0 } },
		hit = {
			root = { -9, 4, 0, -0.22, 0.7 },
			lHip = { 24, 0, 0 },
			lKnee = { 26, 0, 0 },
			rHip = { -20, 0, 0 },
			rKnee = { 10, 0, 0 },
		},
	},
	smash = {
		wind = { root = { 8, -8, 0, 0.05, -0.1 }, lHip = { 6, 0, 0 } },
		hit = {
			root = { -14, 6, 0, -0.4, 0.3 },
			lHip = { 20, 0, 0 },
			lKnee = { 34, 0, 0 },
			rHip = { 6, 0, 0 },
			rKnee = { 30, 0, 0 },
		},
	},
	bow = {
		wind = { root = { 2, -14, 0, -0.05, 0 }, rKnee = { 6, 0, 0 } },
		hit = { root = { 3, -10, 0, -0.05, -0.12 } },
	},
	crossbow = {
		wind = { root = { 0, -6, 0, -0.08, 0 }, lKnee = { 8, 0, 0 }, rKnee = { 8, 0, 0 } },
		hit = { root = { 6, -4, 0, -0.05, -0.18 } },
	},
	wand = {
		wind = { root = { 5, -8, 0, 0, -0.05 } },
		hit = { root = { -6, 8, 0, -0.1, 0.25 }, lHip = { 8, 0, 0 }, lKnee = { 8, 0, 0 } },
	},
	staff = {
		wind = { root = { 7, -10, 0, 0.03, -0.1 } },
		hit = { root = { -9, 10, 0, -0.18, 0.3 }, lHip = { 12, 0, 0 }, lKnee = { 14, 0, 0 }, rKnee = { 8, 0, 0 } },
	},
	unarmed = {
		wind = { root = { 3, -14, 0, -0.1, -0.05 }, rKnee = { 8, 0, 0 } },
		hit = { root = { -8, 16, 0, -0.15, 0.35 }, lHip = { 12, 0, 0 }, lKnee = { 14, 0, 0 }, rHip = { -10, 0, 0 } },
		mirror = true,
	},
}

return table.freeze({
	MOTIONS = table.freeze(MOTIONS),
	moving = 0.4, -- share kept while running at `runSpeed` or faster
	runSpeed = 16, -- studs/s
})
