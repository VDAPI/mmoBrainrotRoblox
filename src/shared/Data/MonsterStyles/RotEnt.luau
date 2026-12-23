--!strict
-- The motion of its kind (Data/RigidStyles; `a` in the game, `b` the other version for rating), 2026-12-23.
-- The rot ent: a dead tree that walks. Its roots creep like fingers, one after another round the stump, and never slide;
-- the trunk rides over them slowly, its crown always late; its branches shake after every jolt.
-- * `a`: it drags itself after its prey, all the front roots thrown out and hauled in at once; the great branch goes
--   up and comes down like an axe; it dies felled: a creak, a slow lean, the crash, a bounce.
-- * `b`: it scuttles, a wave of roots running forward along either side; its blow shuts both arms like a vice; it dies
--   rotten: the roots give way and the trunk crumples forward onto its crown.
-- Controls: Data/RigidStyles (the body) and Logic/RigidLimbs (trunk, arms, branches, roots).

type Pose = { [string]: number }
type Key = { seg: string, u: number, ease: string?, pose: Pose }

local function deg(d: number): number
	return math.rad(d)
end

local function key(seg: string, u: number, ease: string?, pose: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = pose }
end

-- One arm's angles (degrees) for `main` (the left, the greater branch) and `other`: U raise, S swing forward, P chop
-- forward, E elbow up, F elbow forward; written as both arms' angles and the right's share over the left's.
local function arms(pose: Pose, main: Pose, other: Pose): Pose
	for _, k in { "U", "S", "P", "E", "F" } do
		local l, r = main[k] or 0, other[k] or 0
		pose["a" .. k] = deg((l + r) / 2)
		pose["d" .. k] = deg((r - l) / 2)
	end
	return pose
end

local STANCE: Pose = arms({ tP = deg(7), y = -0.012, rR = -0.03 }, { U = 8, S = 14, F = 12 }, { U = 8, S = 14, F = 12 })

local function s(over: Pose): Pose
	local out = table.clone(STANCE)
	for k, v in over do
		out[k] = v
	end
	return out
end

local function gait(o: { [string]: any }): any
	local out: { [string]: any } = {
		bumps = 2,
		bob = 0,
		roll = 0,
		rollPhase = 0,
		rock = 0,
		yaw = 0,
		yawLag = 0,
		sway = 0,
		pitch = 0,
		pitchWave = 0,
		pitchBumps = 2,
		pitchPhase = 0,
		surge = 0,
		crouch = 0,
		jitter = 0,
		jitterHz = 3,
	}
	for k, v in o do
		out[k] = v
	end
	return out
end

---------------------------------------------------------------- blows

-- The axe: the trunk winds back and to the side, the great branch rises over the crown; the trunk turns into the blow
-- first and the branch comes down whole on what stands in front, there on the hit, and stays down a moment. (The arms
-- swing on springs that lag a quick trunk by up to `spring.max` at the shoulder and half of it at either elbow, some
-- 0.2 s: a blow's hit key carries that much more chop, the follow gives it back as the spring lets go.)
local AXE: any = {
	strike = 0.2,
	follow = 0.32,
	recover = 0.5,
	keys = {
		key(
			"A",
			0.6,
			"out",
			s(arms({
				tP = deg(-13),
				tY = deg(32),
				tR = deg(-6),
				cP = deg(-5),
				cY = deg(6),
				rear = deg(3),
				y = 0,
			}, { U = 52, P = -18, E = 18 }, { U = -12, S = 30, F = 20 }))
		),
		key(
			"A",
			1,
			"inout",
			s(arms({
				tP = deg(-19),
				tY = deg(40),
				tR = deg(-8),
				cP = deg(-8),
				cY = deg(8),
				rear = deg(4),
				y = 0.005,
				bQ = deg(2),
			}, { U = 60, P = -30, E = 24 }, { U = -14, S = 36, F = 25 }))
		),
		key(
			"S",
			0.5,
			"in",
			s(arms({
				tP = deg(20),
				tY = deg(4),
				cP = deg(-4),
				lunge = 0.6,
				y = -0.01,
			}, { U = 60, P = 34, E = 18 }, { U = 0, S = 0 }))
		),
		key(
			"S",
			1,
			"lin",
			s(arms({
				tP = deg(50),
				tY = deg(-30),
				cP = deg(13),
				cY = deg(-6),
				lunge = 1,
				y = -0.035,
			}, { U = 70, P = 121, E = 22 }, { U = 14, S = -40 }))
		),
		key(
			"F",
			0.35,
			"out",
			s(arms({
				tP = deg(55),
				tY = deg(-34),
				cP = deg(16),
				cY = deg(-8),
				lunge = 1,
				y = -0.04,
				bQ = deg(4),
			}, { U = 68, P = 92, E = 12 }, { U = 20, S = -46 }))
		),
		key(
			"F",
			1,
			"inout",
			s(arms({
				tP = deg(47),
				tY = deg(-28),
				cP = deg(10),
				cY = deg(-5),
				lunge = 0.9,
				y = -0.03,
			}, { U = 60, P = 78, E = 6 }, { U = 14, S = -34 }))
		),
		key(
			"R",
			0.55,
			"inout",
			s(arms({
				tP = deg(12),
				tY = deg(-5),
				cP = deg(-4),
				lunge = 0.3,
			}, { U = 20, P = 28, E = 5 }, { U = 8, S = 5 }))
		),
		key("R", 1, "inout", STANCE),
	},
}

-- The sweep: the trunk twists away until the branch points behind it, then unwinds flat across the front.
local function sweep(wind: number, recover: number): any
	return {
		strike = 0.17,
		follow = 0.28,
		recover = recover,
		keys = {
			key(
				"A",
				0.65,
				"out",
				s(
					arms(
						{ tY = deg(wind), tR = deg(-9), tP = deg(2), cY = deg(8), y = -0.02 },
						{ U = -22, S = -38, F = -12 },
						{ U = -5, S = 40, F = 25 }
					)
				)
			),
			key(
				"A",
				1,
				"inout",
				s(
					arms(
						{ tY = deg(wind * 1.12), tR = deg(-11), tP = deg(3), cY = deg(11), y = -0.025, bQ = deg(2) },
						{ U = -26, S = -46, F = -18 },
						{ U = -6, S = 46, F = 28 }
					)
				)
			),
			key(
				"S",
				0.5,
				"in",
				s(
					arms(
						{ tY = deg(wind * 0.35), tR = deg(-2), tP = deg(14), cY = deg(8), lunge = 0.5 },
						{ U = -30, S = -8, F = -22 },
						{ U = 0, S = 15 }
					)
				)
			),
			key(
				"S",
				1,
				"lin",
				s(
					arms(
						{ tY = deg(-wind * 0.75), tR = deg(7), tP = deg(24), cY = deg(-8), lunge = 1, y = -0.02 },
						{ U = -30, S = 74, F = 24 },
						{ U = 8, S = -28 }
					)
				)
			),
			key(
				"F",
				0.45,
				"out",
				s(
					arms(
						{ tY = deg(-wind * 1.05), tR = deg(9), tP = deg(20), cY = deg(-14), lunge = 0.9, bQ = deg(3) },
						{ U = -22, S = 80, F = 34 },
						{ U = 12, S = -40 }
					)
				)
			),
			key(
				"F",
				1,
				"inout",
				s(
					arms(
						{ tY = deg(-wind * 0.9), tR = deg(6), tP = deg(15), cY = deg(-8), lunge = 0.75 },
						{ U = -14, S = 66, F = 26 },
						{ U = 10, S = -30 }
					)
				)
			),
			key("R", 1, "inout", STANCE),
		},
	}
end

-- The slam: it heaves itself up on its hind roots, the front ones clawing the air, both arms high; the trunk comes down
-- whole and the front roots are driven into the ground.
local function slam(rise: number, tremble: number): any
	return {
		strike = 0.18,
		follow = 0.4,
		recover = 1.05,
		tremble = tremble,
		keys = {
			key(
				"A",
				0.3,
				"inout",
				s(
					arms(
						{ tP = deg(20), y = -0.045, rR = -0.08 },
						{ U = -12, S = 25, F = 25 },
						{ U = -12, S = 25, F = 25 }
					)
				)
			),
			key(
				"A",
				0.75,
				"inout",
				s(
					arms(
						{ tP = deg(-24), cP = deg(-9), rear = deg(9), y = rise, rA = 0.13, rR = -0.1, bO = deg(10) },
						{ U = 52, P = -22, E = 20 },
						{ U = 56, P = -22, E = 20 }
					)
				)
			),
			key(
				"A",
				1,
				"inout",
				s(arms({
					tP = deg(-29),
					cP = deg(-12),
					rear = deg(11),
					y = rise * 1.15,
					rA = 0.16,
					rR = -0.12,
					bO = deg(14),
					bQ = deg(3),
				}, { U = 58, P = -32, E = 26 }, { U = 62, P = -32, E = 26 }))
			),
			key(
				"S",
				0.45,
				"in",
				s(
					arms(
						{ tP = deg(6), cP = deg(-12), rear = deg(5), y = rise * 0.8, rA = 0.13, bO = deg(4) },
						{ U = 54, P = 16, E = 26 },
						{ U = 58, P = 16, E = 26 }
					)
				)
			),
			key(
				"S",
				1,
				"lin",
				s(arms({
					tP = deg(89),
					cP = deg(22),
					rear = 0,
					bow = deg(-21),
					y = -0.045,
					rA = -0.035,
					rR = 0.02,
					bO = deg(-6),
					lunge = 0.4,
				}, { U = 34, P = 106, E = -10 }, { U = 34, P = 106, E = -10 }))
			),
			key(
				"F",
				0.2,
				"out",
				s(arms({
					tP = deg(92),
					cP = deg(24),
					bow = deg(-22),
					y = -0.055,
					rA = -0.045,
					rR = 0.03,
					bO = deg(-10),
					lunge = 0.4,
					bQ = deg(5),
				}, { U = 30, P = 100, E = -14 }, { U = 30, P = 100, E = -14 }))
			),
			key(
				"F",
				1,
				"inout",
				s(
					arms(
						{ tP = deg(80), cP = deg(17), bow = deg(-18), y = -0.045, rA = -0.035, lunge = 0.4 },
						{ U = 26, P = 86, E = -8 },
						{ U = 26, P = 86, E = -8 }
					)
				)
			),
			-- it gets up slowly: the trunk heaves, the crown and the arms hang from it, then follow
			key(
				"R",
				0.42,
				"inout",
				s(arms({
					tP = deg(50),
					cP = deg(28),
					bow = deg(-9),
					y = -0.035,
					rA = -0.02,
					bO = deg(-10),
					lunge = 0.3,
				}, { U = 6, P = 66 }, { U = 2, P = 62 }))
			),
			key(
				"R",
				0.72,
				"inout",
				s(arms({
					tP = deg(6),
					cP = deg(20),
					y = -0.02,
					bO = deg(-8),
					lunge = 0.1,
				}, { U = -4, P = 30 }, { U = -8, P = 26 }))
			),
			key(
				"R",
				0.88,
				"inout",
				s(arms({
					tP = deg(1),
					cP = deg(-4),
					y = -0.01,
					bO = deg(3),
					bQ = deg(3),
				}, { U = 12, S = 10, E = 6 }, { U = 12, S = 10, E = 6 }))
			),
			key("R", 1, "inout", STANCE),
		},
	}
end

-- The crush: every root lifts and curls under the raised trunk, hangs there trembling, and all stab down at once.
local CRUSH: any = {
	strike = 0.18,
	follow = 0.45,
	recover = 0.6,
	tremble = deg(1.2),
	keys = {
		key(
			"A",
			0.35,
			"inout",
			s(arms({ tP = deg(14), y = -0.05, rR = 0.04 }, { U = -10, S = 20 }, { U = -10, S = 20 }))
		),
		key(
			"A",
			0.8,
			"inout",
			s(
				arms(
					{ tP = deg(-12), cP = deg(-6), y = 0.05, rA = 0.15, rB = 0.03, rR = -0.14, bO = deg(10) },
					{ U = 40, P = -10, E = 25 },
					{ U = 40, P = -10, E = 25 }
				)
			)
		),
		key(
			"A",
			1,
			"inout",
			s(arms({
				tP = deg(-15),
				cP = deg(-9),
				y = 0.06,
				rA = 0.18,
				rB = 0.03,
				rR = -0.16,
				rW = 0.012,
				bO = deg(14),
				bQ = deg(3),
			}, { U = 46, P = -16, E = 30 }, { U = 46, P = -16, E = 30 }))
		),
		key(
			"S",
			1,
			"in",
			s(
				arms(
					{ tP = deg(45), cP = deg(14), y = -0.08, rD = 0.05, rR = 0.02, bO = deg(-8) },
					{ U = 20, P = 96 },
					{ U = 20, P = 96 }
				)
			)
		),
		key(
			"F",
			0.3,
			"out",
			s(
				arms(
					{ tP = deg(46), cP = deg(15), y = -0.085, rD = 0.055, rR = 0.03, bO = deg(-12), bQ = deg(5) },
					{ U = 16, P = 68 },
					{ U = 16, P = 68 }
				)
			)
		),
		key(
			"F",
			1,
			"inout",
			s(arms({ tP = deg(38), cP = deg(8), y = -0.07, rD = 0.045 }, { U = 14, P = 55 }, { U = 14, P = 55 }))
		),
		key("R", 1, "inout", STANCE),
	},
}

-- The vice (b): both arms open wide behind the crown, then shut together on what stands in front.
local VICE: any = {
	strike = 0.15,
	follow = 0.35,
	recover = 0.45,
	keys = {
		key(
			"A",
			0.65,
			"out",
			s(
				arms(
					{ tP = deg(-14), cP = deg(-7), tY = deg(14), y = 0.005, rear = deg(3), bO = deg(12) },
					{ U = 2, S = -42, F = -20 },
					{ U = 2, S = -42, F = -20 }
				)
			)
		),
		key(
			"A",
			1,
			"inout",
			s(
				arms(
					{ tP = deg(-18), cP = deg(-10), tY = deg(18), y = 0.008, rear = deg(4), bO = deg(16), bQ = deg(2) },
					{ U = 2, S = -52, F = -28 },
					{ U = 2, S = -52, F = -28 }
				)
			)
		),
		key(
			"S",
			0.5,
			"in",
			s(
				arms(
					{ tP = deg(14), cP = deg(-6), lunge = 0.6, bO = deg(4) },
					{ U = -8, S = 20, F = -10 },
					{ U = -8, S = 20, F = -10 }
				)
			)
		),
		key(
			"S",
			1,
			"lin",
			s(
				arms(
					{ tP = deg(42), cP = deg(15), tY = deg(-8), lunge = 1, y = -0.035, bO = deg(-12) },
					{ U = -20, S = 96, F = 60, P = 24 },
					{ U = -20, S = 96, F = 60, P = 24 }
				)
			)
		),
		key(
			"F",
			0.3,
			"out",
			s(
				arms(
					{ tP = deg(43), cP = deg(16), tY = deg(-12), lunge = 1, y = -0.035, bO = deg(-14), bQ = deg(4) },
					{ U = -22, S = 90, F = 58 },
					{ U = -22, S = 90, F = 58 }
				)
			)
		),
		key(
			"F",
			1,
			"inout",
			s(
				arms(
					{ tP = deg(38), cP = deg(12), tY = deg(10), lunge = 0.9, y = -0.03, bO = deg(-10) },
					{ U = -20, S = 74, F = 46 },
					{ U = -20, S = 74, F = 46 }
				)
			)
		),
		key("R", 1, "inout", STANCE),
	},
}

-- The leap (server's Dash*): sinks into its roots, tears them out, lands with them spread.
local POUNCE: any = {
	strike = 0.4,
	follow = 0.35,
	recover = 0.5,
	flight = true,
	arc = 0.3,
	keys = {
		key(
			"A",
			0.5,
			"out",
			s(arms({ tP = deg(16), y = -0.07, rR = 0.02 }, { U = -14, S = -20 }, { U = -14, S = -20 }))
		),
		key(
			"A",
			1,
			"inout",
			s(arms({ tP = deg(24), y = -0.09, rR = 0.04, bQ = deg(2) }, { U = -18, S = -30 }, { U = -18, S = -30 }))
		),
		key(
			"S",
			0,
			"lin",
			s(arms({ tP = deg(24), y = -0.09, rR = 0.04, travel = 0 }, { U = -18, S = -30 }, { U = -18, S = -30 }))
		),
		key(
			"S",
			0.2,
			"out",
			s(
				arms(
					{ tP = deg(-6), y = 0, travel = 0.15, rF = 1, rR = -0.16, rU = -0.04 },
					{ U = 35, P = -10 },
					{ U = 35, P = -10 }
				)
			)
		),
		key(
			"S",
			0.75,
			"lin",
			s(
				arms(
					{ tP = deg(-10), y = 0, travel = 0.75, rF = 1, rR = -0.06, rA = 0.08 },
					{ U = 48, P = -20 },
					{ U = 48, P = -20 }
				)
			)
		),
		key(
			"S",
			1,
			"lin",
			s(arms({ tP = deg(20), y = -0.03, travel = 1, rF = 1, rR = 0.02 }, { U = 30, P = 50 }, { U = 30, P = 50 }))
		),
		key(
			"F",
			0.35,
			"out",
			s(
				arms(
					{ tP = deg(42), cP = deg(10), y = -0.08, rU = 0.08, travel = 1, rF = 1, rR = 0.05, bQ = deg(4) },
					{ U = 20, P = 80 },
					{ U = 20, P = 80 }
				)
			)
		),
		key(
			"F",
			1,
			"inout",
			s(arms({ tP = deg(24), y = -0.04, rU = 0.04, travel = 1, rF = 1 }, { U = 14, P = 40 }, { U = 14, P = 40 }))
		),
		key("R", 1, "inout", s({ travel = 0, rF = 0 })),
	},
}

-- The throw: a piece of its rot torn off behind the crown and flung overarm.
local FLING: any = {
	strike = 0.2,
	follow = 0.22,
	recover = 0.45,
	keys = {
		key(
			"A",
			0.7,
			"out",
			s(arms({ tP = deg(-16), tY = deg(26), cP = deg(-6) }, { U = 40, P = -28, E = 34 }, { S = 40, F = 20 }))
		),
		key(
			"A",
			1,
			"inout",
			s(
				arms(
					{ tP = deg(-19), tY = deg(30), cP = deg(-8), bQ = deg(2) },
					{ U = 42, P = -36, E = 40 },
					{ S = 45, F = 24 }
				)
			)
		),
		key(
			"S",
			0.5,
			"in",
			s(arms({ tP = deg(10), tY = deg(6), cP = deg(-6), y = -0.01 }, { U = 52, P = 26, E = 24 }, { S = 5 }))
		),
		key(
			"S",
			1,
			"lin",
			s(arms({ tP = deg(30), tY = deg(-20), cP = deg(8), y = -0.02 }, { U = 50, P = 92, E = 4 }, { S = -25 }))
		),
		key(
			"F",
			1,
			"out",
			s(arms({ tP = deg(35), tY = deg(-26), cP = deg(10), y = -0.025 }, { U = 36, P = 88, E = -8 }, { S = -34 }))
		),
		key("R", 1, "inout", STANCE),
	},
}

---------------------------------------------------------------- appear, aggro, fidgets

-- The first aggro: it shudders awake and spreads every branch.
local ALERT: any = {
	strike = 0.12,
	follow = 0.4,
	recover = 0.4,
	keys = {
		key(
			"A",
			1,
			"inout",
			s(
				arms(
					{ tP = deg(18), cP = deg(8), y = -0.03, bO = deg(-8) },
					{ U = -16, S = 24, F = 24 },
					{ U = -16, S = 24, F = 24 }
				)
			)
		),
		key(
			"S",
			1,
			"in",
			s(
				arms(
					{ tP = deg(-10), cP = deg(-6), y = 0.01, bO = deg(14), rA = 0.05 },
					{ U = 34, S = -14, E = 14 },
					{ U = 34, S = -14, E = 14 }
				)
			)
		),
		key(
			"F",
			0.35,
			"out",
			s(
				arms(
					{ tP = deg(-15), cP = deg(-9), y = 0.015, bO = deg(18), bQ = deg(8), rA = 0.07 },
					{ U = 40, S = -18, E = 20 },
					{ U = 40, S = -18, E = 20 }
				)
			)
		),
		key(
			"F",
			1,
			"inout",
			s(
				arms(
					{ tP = deg(-12), cP = deg(-7), y = 0.01, bO = deg(15), bQ = deg(8) },
					{ U = 36, S = -16, E = 18 },
					{ U = 36, S = -16, E = 18 }
				)
			)
		),
		key("R", 1, "inout", STANCE),
	},
}

-- It grows out of the ground crown first, shakes the earth off, and sets its roots.
local function grow(alpha: number): any
	local folded = function(over: Pose): Pose
		return s(arms(over, { U = 30, E = 30 }, { U = 30, E = 30 }))
	end
	return {
		strike = 0.3,
		follow = 0.55,
		recover = 0.35,
		keys = {
			key(
				"A",
				0,
				"lin",
				folded({ sink = 1, alpha = alpha, rF = 1, rR = -0.3, bO = deg(20), tY = deg(35), y = 0 })
			),
			key(
				"A",
				0.5,
				"lin",
				folded({ sink = 0.9, alpha = 0, rF = 1, rR = -0.3, bO = deg(20), tY = deg(32), y = 0 })
			),
			key(
				"S",
				1,
				"inout",
				folded({ sink = 0.12, rF = 1, rR = -0.25, bO = deg(16), tY = deg(8), tP = deg(-8), bQ = deg(5) })
			),
			key(
				"F",
				0.35,
				"out",
				s(arms({
					sink = 0,
					y = 0.03,
					rF = 0,
					rU = 0.1,
					rR = -0.08,
					tY = deg(-8),
					tP = deg(-10),
					bO = deg(10),
					bQ = deg(6),
				}, { U = 34, S = -10 }, { U = 34, S = -10 }))
			),
			key(
				"F",
				0.7,
				"in",
				s(
					arms(
						{ y = -0.045, rR = 0.03, tP = deg(20), tY = deg(4), bO = deg(-6), bQ = deg(5) },
						{ U = -6, S = 24 },
						{ U = -6, S = 24 }
					)
				)
			),
			key("F", 1, "out", s({ y = -0.03, tP = deg(14) })),
			key("R", 1, "inout", STANCE),
		},
	}
end

local function fidget(poses: { Pose }, strike: number, follow: number): any
	local keys = { key("S", 1, "inout", poses[1]) }
	for i = 2, #poses do
		table.insert(keys, key("F", (i - 1) / #poses, "inout", poses[i]))
	end
	table.insert(keys, key("F", 1, "inout", poses[#poses]))
	table.insert(keys, key("R", 1, "inout", {}))
	return { strike = strike, follow = follow, recover = 0.7, additive = true, keys = keys }
end

---------------------------------------------------------------- deaths (the trunk rests on its bones: kG, kS)

-- Felled to its right: a shudder, the roots on the far side tear out, it goes slowly, then all at once; it bounces, and
-- the branches and the roots fall limp after it.
local FELLED: any = {
	strike = 0.76,
	follow = 0.36,
	recover = 0.32,
	hold = true,
	keys = {
		key(
			"A",
			0.45,
			"out",
			arms(
				{ tR = deg(-9), tP = deg(-7), cR = deg(-5), y = 0.004, bQ = deg(8), rU = 0.02 },
				{ U = 25, E = 10 },
				{ U = 32, E = 10 }
			)
		),
		key(
			"A",
			1,
			"inout",
			arms({ tR = deg(-5), tP = deg(3), tip = deg(1), droop = 0.1, bQ = deg(4) }, { U = 4 }, { U = 6 })
		),
		key(
			"S",
			0.4,
			"in",
			arms(
				{ tR = deg(5), cR = deg(-3), tP = deg(3), tip = deg(12), droop = 0.25, kG = 0.2 },
				{ U = 8 },
				{ U = 14 }
			)
		),
		key(
			"S",
			1,
			"in",
			arms(
				{ tR = deg(-7), cR = deg(-8), tip = deg(88), droop = 0.45, rF = 0.55, kG = 1, kS = 1 },
				{ U = 30, S = 20 },
				{ U = 20, S = 35 }
			)
		),
		key(
			"F",
			0.3,
			"out",
			arms({
				tR = deg(9),
				cR = deg(7),
				tip = deg(82),
				droop = 0.6,
				rF = 0.7,
				kG = 1,
				kS = 1,
				up = 0.035,
				bQ = deg(5),
			}, { U = 34, S = 24 }, { U = 24, S = 40 })
		),
		key(
			"F",
			0.62,
			"in",
			arms(
				{ tR = deg(1), cR = deg(-3), tip = deg(89), droop = 0.85, rF = 0.85, kG = 1, kS = 1 },
				{ U = 14, S = 18 },
				{ U = 18, S = 40 }
			)
		),
		key(
			"F",
			0.8,
			"out",
			arms(
				{ tR = deg(3), cR = deg(2), tip = deg(87), droop = 0.95, rF = 0.95, kG = 1, kS = 1, up = 0.008 },
				{ U = 8, S = 16 },
				{ U = 16, S = 40 }
			)
		),
		key(
			"F",
			1,
			"in",
			arms({ tip = deg(89), droop = 1, rF = 1, kG = 1, kS = 1 }, { U = 5, S = 15 }, { U = 15, S = 40 })
		),
		key(
			"R",
			1,
			"inout",
			arms(
				{ tip = deg(89), roll = deg(-5), droop = 1, rF = 1, kG = 1, kS = 1 },
				{ U = 0, S = 14 },
				{ U = 14, S = 40 }
			)
		),
	},
}

-- Felled over its back.
local FELLED_BACK: any = {
	strike = 0.76,
	follow = 0.36,
	recover = 0.32,
	hold = true,
	keys = {
		key("A", 0.45, "out", arms({ tP = deg(14), cP = deg(8), bQ = deg(8), rU = 0.02 }, { S = 30 }, { S = 30 })),
		key("A", 1, "inout", arms({ tP = deg(-2), rear = deg(1), droop = 0.1, bQ = deg(4) }, { U = 10 }, { U = 10 })),
		key(
			"S",
			0.4,
			"in",
			arms(
				{ tP = deg(-6), cP = deg(3), rear = deg(13), droop = 0.2, rA = 0.03, kG = 0.2 },
				{ U = 20, P = 10 },
				{ U = 20, P = 10 }
			)
		),
		key(
			"S",
			1,
			"in",
			arms(
				{ tP = deg(8), cP = deg(9), rear = deg(88), droop = 0.4, rF = 0.55, kG = 1, kS = 1 },
				{ U = 10, P = 40 },
				{ U = 10, P = 40 }
			)
		),
		key(
			"F",
			0.3,
			"out",
			arms({
				tP = deg(-9),
				cP = deg(-6),
				rear = deg(82),
				droop = 0.6,
				rF = 0.7,
				kG = 1,
				kS = 1,
				up = 0.035,
				bQ = deg(5),
			}, { U = 14, P = 45 }, { U = 14, P = 45 })
		),
		key(
			"F",
			0.62,
			"in",
			arms(
				{ tP = deg(1), cP = deg(3), rear = deg(89), droop = 0.85, rF = 0.85, kG = 1, kS = 1 },
				{ P = 20 },
				{ P = 20 }
			)
		),
		key(
			"F",
			0.8,
			"out",
			arms(
				{ tP = deg(-3), rear = deg(87), droop = 0.95, rF = 0.95, kG = 1, kS = 1, up = 0.008 },
				{ P = 10 },
				{ P = 10 }
			)
		),
		key("F", 1, "in", arms({ rear = deg(89), droop = 1, rF = 1, kG = 1, kS = 1 }, {}, {})),
		key("R", 1, "inout", arms({ rear = deg(89), roll = deg(3), droop = 1, rF = 1, kG = 1, kS = 1 }, {}, {})),
	},
}

-- Rotten through (b): the roots splay and give way, the trunk folds in the middle and pitches forward onto its crown.
local ROTTEN: any = {
	strike = 0.72,
	follow = 0.4,
	recover = 0.32,
	hold = true,
	keys = {
		key(
			"A",
			0.6,
			"out",
			arms({ tP = deg(-12), cP = deg(-10), y = 0.01, bQ = deg(8) }, { U = 35, S = -20 }, { U = 30, S = -20 })
		),
		key(
			"A",
			1,
			"inout",
			arms({ tP = deg(4), tR = deg(6), y = -0.03, rR = 0.05, droop = 0.15 }, { U = 5 }, { U = 5 })
		),
		key(
			"S",
			0.4,
			"inout",
			arms(
				{ tP = deg(34), tR = deg(-5), cP = deg(8), y = -0.09, rR = 0.1, droop = 0.4, bow = deg(-4), kG = 1 },
				{ S = 15 },
				{ S = 15 }
			)
		),
		key(
			"S",
			1,
			"in",
			arms(
				{ tP = deg(20), cP = deg(-8), bow = deg(-74), y = -0.05, rF = 0.5, droop = 0.5, kG = 1, kS = 1 },
				{ U = 20, S = 5 },
				{ U = 20, S = 5 }
			)
		),
		key(
			"F",
			0.25,
			"out",
			arms({
				tP = deg(8),
				cP = deg(-7),
				bow = deg(-82),
				rF = 0.7,
				droop = 0.7,
				kG = 1,
				kS = 1,
				bQ = deg(5),
			}, { U = 14 }, { U = 14 })
		),
		key(
			"F",
			0.6,
			"in",
			arms(
				{ tP = deg(8), cP = deg(2), bow = deg(-91), rF = 0.85, droop = 0.9, kG = 1, kS = 1 },
				{ U = 8 },
				{ U = 8 }
			)
		),
		key(
			"F",
			1,
			"out",
			arms({ tP = deg(6), bow = deg(-93), roll = deg(5), rF = 1, droop = 1, kG = 1, kS = 1 }, {}, {})
		),
		key(
			"R",
			1,
			"inout",
			arms({ tP = deg(6), bow = deg(-93), roll = deg(8), rF = 1, droop = 1, kG = 1, kS = 1 }, {}, {})
		),
	},
}

---------------------------------------------------------------- the styles

local function style(o: { [string]: any }): any
	return {
		fly = false,
		order = { "creep", "scurry" },
		thresholds = { 0.42 },
		band = 0.08,
		gaitOf = { walk = "creep", trot = "scurry", run = "scurry" },
		gaits = o.gaits,
		limbs = o.limbs,
		start = 0.012,
		stop = { over = 0.012, wobble = deg(1) },
		turn = { omega = 6, bank = 0.02, bankMax = deg(2) },
		idle = { breath = 0.003, rate = 0.2, sway = 0, shift = 0, crouch = 0, look = deg(5) },
		stance = STANCE,
		calm = {},
		flinch = { push = 0.012, tilt = deg(3), drop = -0.012, squash = 0 },
		stun = { roll = deg(2), pitch = deg(1.5), hz = 0.5, drop = -0.02, twitch = deg(3) },
		basic = o.basic,
		abilities = { slam = "slam", heavyBlow = "heavy", crush = "crush", pounce = "pounce" },
		throw = "fling",
		death = o.death,
		aggro = "alert",
		spawn = "spawn",
		summon = "summon",
		fidgets = { "rustle", "creak" },
		fidgetEvery = { 4, 9 },
		rate = 0.04,
		lunge = { min = 0.02, max = 0.12 },
		flightPitch = { deg(10), deg(12) },
		footprint = 0.4,
		wigPivot = 0,
		actions = {
			alert = ALERT,
			axe = AXE,
			vice = VICE,
			sweep = sweep(48, 0.5),
			heavy = sweep(60, 0.6),
			slam = slam(0.02, deg(0.8)),
			crush = CRUSH,
			pounce = POUNCE,
			fling = FLING,
			spawn = grow(1),
			summon = grow(0),
			deathFelled = FELLED,
			deathFelledBack = FELLED_BACK,
			deathRotten = ROTTEN,
			rustle = fidget({
				arms({ bO = deg(8), bQ = deg(7), tP = deg(-4) }, { U = 14 }, { U = 14 }),
				arms({ bO = deg(4), bQ = deg(7), tY = deg(8) }, { U = 8 }, { U = 8 }),
				arms({ bQ = deg(4), tY = deg(-6) }, { U = 2 }, { U = 2 }),
			}, 0.5, 1.2),
			creak = fidget({
				arms({ tY = deg(18), cY = deg(10), tR = deg(-5) }, { S = -8 }, { S = 14 }),
				arms({ tY = deg(20), cY = deg(12), tR = deg(-6), bQ = deg(3) }, { S = -10 }, { S = 16 }),
				arms({ tY = deg(-10), cY = deg(-6), tR = deg(4) }, { S = 10 }, { S = -6 }),
			}, 0.7, 2.0),
		},
	}
end

-- (roots: F1 F2 R RB B LB L FL, clockwise from the front)
local CREEP = {
	duty = 0.68,
	lift = 0.05,
	tuck = 0.14,
	lean = deg(4),
	pitch = deg(1.5),
	roll = deg(5),
	twist = deg(4),
	turns = 0.5,
}
local LIMBS = {
	lag = 0.09,
	wind = { roll = deg(3.5), pitch = deg(2.5), hz = 0.17 },
	tremble = deg(1.6),
	spring = { hz = 1.7, damp = 0.16, gain = 0.55, max = deg(24) },
	arms = { swing = deg(11), raise = deg(4) },
	tap = { every = 3.4, time = 1.1, lift = 0.05 },
	flinch = deg(11),
	stun = arms({ tP = deg(16), cP = deg(12), bO = deg(-10), y = -0.02 }, { U = -26, S = 10 }, { U = -26, S = 10 }),
	pull = 0.28,
}

local function limbs(phases: { number }, gaits: any): any
	local out: { [string]: any } = table.clone(LIMBS :: any)
	out.phases = phases
	out.gaits = gaits
	return out
end

local a = style({
	gaits = {
		creep = gait({ stride = 0.25, maxRate = 1.4, bob = 0.004, crouch = -0.02 }),
		scurry = gait({
			stride = 0.42,
			maxRate = 1.8,
			bumps = 1,
			bob = 0.03,
			crouch = -0.04,
			pitchWave = deg(3.5),
			pitchBumps = 1,
			pitchPhase = 0.1,
			surge = 0.012,
		}),
	},
	-- the front roots thrown out together, the side ones after them, the hind ones last
	limbs = limbs({ 0.02, 0, 0.3, 0.52, 0.6, 0.55, 0.33, 0.05 }, {
		creep = CREEP,
		scurry = {
			duty = 0.52,
			lift = 0.1,
			tuck = 0.18,
			lean = deg(18),
			pitch = deg(9),
			roll = deg(3),
			twist = deg(3),
			turns = 0.5,
		},
	}),
	basic = { "axe", "sweep" },
	death = { { name = "deathFelled", weight = 0.65 }, { name = "deathFelledBack", weight = 0.35 } },
})

local b = style({
	gaits = {
		creep = gait({ stride = 0.25, maxRate = 1.4, bob = 0.004, crouch = -0.02 }),
		scurry = gait({ stride = 0.36, maxRate = 2.1, bob = 0.008, crouch = -0.03 }),
	},
	-- a wave running forward along either side, the sides half a cycle apart
	limbs = limbs({ 0.75, 0.5, 0.25, 0, 0.3, 0.5, 0.75, 0 }, {
		creep = CREEP,
		scurry = {
			duty = 0.52,
			lift = 0.07,
			tuck = 0.17,
			lean = deg(13),
			pitch = deg(2.5),
			roll = deg(8),
			twist = deg(7),
			turns = 0.5,
		},
	}),
	basic = { "vice", "sweep" },
	death = { { name = "deathRotten", weight = 0.65 }, { name = "deathFelled", weight = 0.35 } },
})

return { a = a, b = b } :: { a: any?, b: any? }
