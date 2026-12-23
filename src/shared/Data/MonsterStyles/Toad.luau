--!strict
-- The bog toad's motion on its skeleton (Data/QuadStyles `toadling`; `a` in the game, `b` the other version for
-- rating), 2026-12-23. Distances in leg lengths (the hind hip's height), angles in radians; the feet on targets
-- (<leg>k, <leg>y, <leg>z), so the body moves over planted feet. `earL` is the throat sac (+ swells it).
-- * walk: a heavy waddle, diagonal feet nearly together, the body rolling over the feet that bear it;
-- * trot (going home) and gallop (the chase): hops. The body flies from phase 0.7 to 1.07 (Logic/QuadMotion peaks a
--   gallop at 0.9): the hind feet push from 0.4 to 0.7 and trail behind, the fore feet break the landing, then the
--   hind end lands and sinks. The negative `pitch` and `flex` put the nose up on the push and the arch in the crouch.
-- The action names are the old boneless toad's (Data/MotionFx's venom and dust go by them).

local MotionTimeline = require("../../Logic/MotionTimeline")

type Pose = { [string]: number }
type Action = MotionTimeline.Action

local deg = math.rad

local function merge(...: Pose): Pose
	local out: Pose = {}
	for _, t in { ... } do
		for k, v in t do
			out[k] = v
		end
	end
	return out
end

-- the feet down and flat (the fore legs' fold: where the foot solver starts from, the elbow bent back)
local FEET: Pose = { FLk = 1, FRk = 1, HLk = 1, HRk = 1, FLl = 1, FRl = 1, HLl = 1, HRl = 1, FLf = 0.3, FRf = 0.3 }
local STANCE: Pose = merge(FEET, { by = -0.06, bpitch = deg(3), hpitch = deg(4) })

local function s(...: Pose): Pose
	return merge(STANCE, ...)
end
-- a pair of feet at a lift `y` and a place `z` (+ back)
local function fore(y: number, z: number): Pose
	return { FLy = y, FRy = y, FLz = z, FRz = z }
end
local function hind(y: number, z: number): Pose
	return { HLy = y, HRy = y, HLz = z, HRz = z }
end
-- the lips' groove goes back into the head as the jaw opens (the map's `trunk`)
local function gape(pose: Pose): Pose
	pose.kpitch = -2.6 * (pose.jaw or 0)
	return pose
end
local function key(seg: string, u: number, ease: string, pose: Pose): MotionTimeline.Key
	return { seg = seg, u = u, ease = ease, pose = gape(pose) }
end

---------------------------------------------------------------- gaits

local WALK = {
	foot = { HL = 0, FR = 0.1, HR = 0.5, FL = 0.6 },
	duty = 0.54,
	dutyFront = 0.48,
	k = 2.4,
	foldStance = 0.2,
	foldFront = 0.4,
	foldHind = 0,
	pawFront = deg(10),
	pawHind = deg(30),
	bob = 0.035,
	pitch = 0,
	flex = 0,
	roll = deg(6),
	spineYaw = deg(9),
	neck = deg(3),
	tail = 0,
	tailSway = 0,
	plant = true,
	lift = 0.2,
	liftFront = 0.22,
	level = 1,
	rollPivot = 0.5,
	headSway = deg(5),
	drop = 0.07,
}

-- A hop: `k` its length, `bob` half the body's rise, `drop` < 0 carries it higher (the belly clears the ground).
local function hop(over: { [string]: any }): any
	local g: { [string]: any } = {
		foot = { HL = 0.38, HR = 0.4, FL = 0.06, FR = 0.09 },
		duty = 0.32,
		dutyFront = 0.14,
		k = 6.5,
		foldStance = 0.2,
		foldFront = 0.4,
		foldHind = 0,
		pawFront = 0,
		pawHind = deg(-30),
		bob = 0.36,
		pitch = deg(-13),
		flex = deg(-9),
		roll = 0,
		spineYaw = 0,
		neck = deg(-2),
		tail = 0,
		tailSway = 0,
		plant = true,
		lift = 0.42,
		liftFront = 0.5,
		level = 1,
		drop = -0.18,
	}
	for name, v in over do
		g[name] = v
	end
	return g
end

---------------------------------------------------------------- blows

-- The lunging bite: it squats low on its haunches, head drawn in and level, the throat a ball; the hind legs throw the
-- body flat and long at the target, the head stays level and the mouth is wide open ON the hit, then the jaws clap
-- shut as the belly lands; `side`: the head comes from the side.
local function gulpBite(side: number): Action
	return {
		strike = 0.2,
		follow = 0.22,
		recover = 0.42,
		legs = true,
		full = true,
		keys = {
			key(
				"A",
				0.55,
				"out",
				s({ by = -0.12, bz = 0.3, bpitch = deg(7), hpitch = deg(0), sflex = deg(8), hyaw = side, earL = 0.6 })
			),
			key(
				"A",
				1,
				"inout",
				s({
					by = -0.12,
					bz = 0.38,
					bpitch = deg(7),
					hpitch = deg(-2),
					sflex = deg(12),
					hyaw = side * 1.15,
					byaw = side * 0.3,
					earL = 1.05,
				})
			),
			key(
				"S",
				0.5,
				"out",
				s(fore(0.45, -0.7), {
					by = 0.17,
					bz = -0.55,
					bpitch = deg(12),
					hpitch = deg(4),
					sflex = deg(-8),
					hyaw = side * 0.9,
					jaw = deg(30),
					earL = 0.3,
					FLp = deg(-20),
					FRp = deg(-20),
				})
			),
			key(
				"S",
				1,
				"in",
				s(fore(0.05, -1.3), hind(0, -0.2), {
					by = 0.05,
					bz = -1.3,
					bpitch = deg(2),
					hpitch = deg(-4),
					sflex = deg(-6),
					hyaw = -side * 0.25,
					jaw = deg(42),
					HLl = 0.3,
					HRl = 0.3,
				})
			),
			key(
				"F",
				0.35,
				"out",
				s(fore(0, -1.3), hind(0, -0.3), { HLl = 0.4, HRl = 0.4 }, {
					by = -0.14,
					bz = -1.33,
					bpitch = deg(-6),
					hpitch = deg(12),
					hyaw = -side * 0.8,
					jaw = 0,
					earL = 0.2,
				})
			),
			key(
				"F",
				1,
				"inout",
				s(fore(0, -1.3), hind(0, -0.4), { HLl = 0.7, HRl = 0.7 }, {
					by = -0.12,
					bz = -1.15,
					bpitch = deg(-2),
					hpitch = deg(8),
					hyaw = -side * 0.4,
					earL = 0.4,
				})
			),
			-- it shuffles back: one hand, then the other, the hind feet with the opposite one
			key(
				"R",
				0.4,
				"inout",
				s({
					bz = -0.6,
					FLy = 0.16,
					FLz = -0.55,
					FRz = -1.1,
					HRy = 0.08,
					HRz = -0.15,
					HLz = -0.4,
					bpitch = deg(4),
					broll = deg(4),
				})
			),
			key(
				"R",
				0.7,
				"inout",
				s({ bz = -0.22, FRy = 0.16, FRz = -0.45, HLy = 0.08, HLz = -0.15, broll = deg(-3) })
			),
			key("R", 1, "inout", STANCE),
		},
	}
end

-- The belly slam (the basic blow, Heavy Blow, the crush): it rears tall on its hind legs, arms up, and falls on the target with the whole front.
local function bellySlam(rise: number, o: { strike: number, follow: number, recover: number, tremble: number? }): Action
	return {
		strike = o.strike,
		follow = o.follow,
		recover = o.recover,
		tremble = o.tremble,
		legs = true,
		full = true,
		keys = {
			key("A", 0.35, "out", s({ by = -0.14, bz = 0.1, bpitch = deg(-3), hpitch = deg(8), sflex = deg(8) })),
			key(
				"A",
				1,
				"out",
				s(fore(1.15 * rise, -0.25), {
					by = 0.47 * rise,
					bz = 0.24,
					bpitch = deg(35) * rise,
					hpitch = deg(12),
					sflex = deg(-8),
					jaw = deg(8),
					earL = 0.4,
					FLp = deg(-40),
					FRp = deg(-40),
					FLo = deg(14),
					FRo = deg(14),
				})
			),
			key(
				"S",
				0.4,
				"in",
				s(fore(1.05 * rise, -0.7), {
					by = 0.46 * rise,
					bz = -0.2,
					bpitch = deg(30) * rise,
					hpitch = deg(4),
					jaw = deg(24),
					FLp = deg(-30),
					FRp = deg(-30),
				})
			),
			key(
				"S",
				1,
				"in",
				s(fore(0, -0.75), {
					by = -0.12,
					bz = -0.7,
					bpitch = deg(-7),
					hpitch = deg(6),
					jaw = deg(30),
					HLl = 0.4,
					HRl = 0.4,
				})
			),
			key(
				"F",
				0.3,
				"out",
				s(fore(0, -0.75), {
					by = -0.17,
					bz = -0.7,
					bpitch = deg(-5),
					hpitch = deg(16),
					sflex = deg(6),
					jaw = 0,
					earL = 0.5,
				})
			),
			key("F", 1, "inout", s(fore(0, -0.75), { by = -0.12, bz = -0.62, hpitch = deg(6), earL = 0.2 })),
			key("R", 0.45, "inout", s({ bz = -0.35, FLy = 0.15, FLz = -0.35, FRz = -0.7, broll = deg(3) })),
			key("R", 0.75, "inout", s({ bz = -0.12, FRy = 0.15, FRz = -0.3, broll = deg(-3) })),
			key("R", 1, "inout", STANCE),
		},
	}
end

-- The venom: it breathes in twice and swells (the throat a ball, the body up on stiff arms, the head back, mouth shut),
-- then the whole body squeezes it out: the throat collapses, the mouth gapes, the head whips forward on the release.
local function spit(o: { tremble: number, strike: number, recover: number }): Action
	return {
		strike = o.strike,
		follow = 0.28,
		recover = o.recover,
		tremble = o.tremble,
		legs = true,
		full = true,
		keys = {
			key(
				"A",
				0.3,
				"out",
				s({ FLy = 0.1, FLz = 0.12, by = -0.02, bz = 0.08, bpitch = deg(8), hpitch = deg(-3), earL = 0.55 })
			),
			key(
				"A",
				0.45,
				"inout",
				s({ FLz = 0.24, FRy = 0.1, FRz = 0.12, by = -0.05, bz = 0.1, bpitch = deg(7), hpitch = 0, earL = 0.35 })
			),
			key(
				"A",
				1,
				"inout",
				s(fore(0, 0.24), {
					by = 0.02,
					bz = 0.24,
					bpitch = deg(16),
					hpitch = deg(-12),
					sflex = deg(-6),
					earL = 1.05,
				})
			),
			key(
				"S",
				1,
				"in",
				s(fore(0, 0), {
					by = -0.08,
					bz = -0.24,
					bpitch = deg(-5),
					hpitch = deg(-4),
					sflex = deg(6),
					jaw = deg(38),
					earL = -0.25,
				})
			),
			key(
				"F",
				0.35,
				"out",
				s({ by = -0.13, bz = -0.2, bpitch = deg(-6), hpitch = deg(8), jaw = deg(30), earL = -0.2 })
			),
			key("F", 1, "inout", s({ by = -0.1, bz = -0.08, bpitch = 0, hpitch = deg(10), jaw = deg(10) })),
			key("R", 0.5, "inout", s({ hpitch = deg(2), jaw = 0, earL = 0.4 })),
			key("R", 1, "inout", STANCE),
		},
	}
end

---------------------------------------------------------------- deaths

-- the middle of the round body, which rolls about it
local MIDDLE: Pose = { bpy = 1.08, bpz = 0.1 }
-- legs let go: `y` how far the hind ones have opened, `o` the spread, `sway` their swing
local function limp(open: number, o: number, sway: number): Pose
	return {
		FLk = 0,
		FRk = 0,
		HLk = 0,
		HRk = 0,
		FLl = 0,
		FRl = 0,
		HLl = 0,
		HRl = 0,
		HLf = -open,
		HRf = -open * 0.8,
		HLu = -sway,
		HRu = -sway * 0.6,
		HLo = o * 0.8,
		HRo = o,
		FLu = sway,
		FRu = sway * 0.7,
		FLf = 0.35,
		FRf = 0.5,
		FLo = o,
		FRo = o * 0.85,
		FLp = deg(-30),
		FRp = deg(-35),
		HLp = deg(-25),
		HRp = deg(-20),
	}
end

-- NOTE: the game draws a corpse's pose only for Config.CorpseSeconds less the copy's lead (1.45 s), so strike + follow +
-- recover stay under it: what comes later is never seen.

-- its strength gone: flat on the belly, the feet slid out from under it, the chin on the ground
local FLOPPED: Pose = s({
	by = -0.17,
	bz = 0.05,
	bpitch = deg(-11),
	hpitch = deg(30),
	FLx = -0.45,
	FRx = 0.4,
	FLy = 0.2,
	FRy = 0.17,
	FLz = -0.35,
	FRz = -0.2,
	HLx = -0.25,
	HRx = 0.25,
	FLp = deg(12),
	FRp = deg(12),
})

-- on its back, leaning on the left side it came over: every leg fallen open under its own weight, the left hand on the
-- ground (the hind legs open less: their skin runs into the flank)
local BACK: Pose = merge(MIDDLE, limp(0, 0, 0), {
	FLo = deg(125),
	FLu = deg(-6),
	FRo = deg(172),
	FRu = deg(12),
	HLo = deg(48),
	HLu = deg(40),
	HLf = 0.1,
	HRo = deg(58),
	HRu = deg(10),
	HRf = 0,
	by = 0.02,
	bx = -0.95,
	bz = 0.12,
	bpitch = deg(4),
	broll = deg(160),
	hpitch = deg(4),
	hroll = deg(-10),
	jaw = deg(24),
	earL = -0.1,
})

-- The blow knocks its head up, its legs give way and it drops flat on its belly; the heavy body heaves over its flank
-- (a last weak kick), comes down on its back, rocks once, and the legs go limp and fall open.
local FLIP: Action = {
	strike = 0.28,
	follow = 0.64,
	recover = 0.5,
	hold = true,
	legs = true,
	full = true,
	keys = {
		key("S", 0.35, "out", s({ by = 0, bz = 0.16, bpitch = deg(10), hpitch = deg(-14), jaw = deg(24) })),
		key("S", 1, "in", merge(FLOPPED, { jaw = deg(8), earL = 0.5 })),
		key("F", 0.2, "out", merge(FLOPPED, MIDDLE, { by = -0.15, broll = deg(5), jaw = deg(4), earL = 0.1 })),
		key(
			"F",
			0.46,
			"in",
			merge(MIDDLE, limp(0.15, deg(5), deg(5)), {
				-- (half over: the lower legs let go and drawn in, so they do not go through the ground)
				HLf = 0.35,
				HLu = deg(30),
				HLo = deg(-22),
				FLo = deg(-30),
				FLf = 0.6,
				by = 0.03,
				bx = -0.18,
				bz = 0.1,
				bpitch = deg(-9),
				broll = deg(32),
				hpitch = deg(16),
				jaw = deg(6),
			})
		),
		key(
			"F",
			0.8,
			"lin",
			merge(MIDDLE, limp(0.15, deg(10), deg(10)), {
				-- (the lower legs drawn up under the flank it goes over)
				HLf = 0.12,
				HLu = deg(20),
				HLo = deg(-24),
				FLo = deg(-15),
				FRo = deg(35),
				by = 0.2,
				bx = -0.5,
				bz = 0.1,
				broll = deg(90),
				hpitch = deg(4),
				hroll = deg(-10),
				jaw = deg(12),
			})
		),
		key(
			"F",
			1,
			"in",
			merge(MIDDLE, limp(0.1, deg(30), deg(8)), {
				HLo = deg(12),
				FLo = deg(45),
				FRo = deg(40),
				by = 0.07,
				bx = -0.95,
				bz = 0.12,
				broll = deg(163),
				hpitch = deg(2),
				hroll = deg(-6),
				jaw = deg(18),
			})
		),
		-- (the legs are thrown on over it as the body stops, then drop)
		key(
			"R",
			0.32,
			"out",
			merge(BACK, {
				FLo = deg(70),
				FRo = deg(110),
				HLo = deg(28),
				HRo = deg(45),
				HLu = deg(20),
				bx = -1.02,
				broll = deg(177),
				hroll = deg(6),
				earL = 0.3,
			})
		),
		key("R", 0.72, "in", merge(BACK, { broll = deg(158), hroll = deg(-12) })),
		key("R", 1, "out", BACK),
	},
}

-- on the left flank, the belly bulging out: the upper legs hang down over it, the head rests on the ground
local SIDE: Pose = merge(MIDDLE, limp(0.1, 0, 0), {
	HLo = deg(-10),
	HRo = deg(-45),
	FLo = deg(-20),
	FLu = deg(-15),
	FRo = deg(-50),
	FRu = deg(20),
	by = 0.04,
	bx = -0.55,
	bz = -0.95,
	broll = deg(108),
	syaw = deg(10),
	hyaw = deg(12),
	hpitch = deg(8),
	jaw = deg(20),
	earL = -0.1,
})
-- (version b) It tries one more hop and comes down on its face, the belly flat and the arms spread; then the dead weight
-- rolls slowly over its flank (half a second) and the upper legs slide down over the belly.
local SPLAT: Action = {
	strike = 0.2,
	follow = 0.36,
	recover = 0.86,
	hold = true,
	legs = true,
	full = true,
	keys = {
		key(
			"S",
			1,
			"out",
			s({ by = -0.18, bz = 0.2, bpitch = deg(6), hpitch = deg(-8), sflex = deg(8), jaw = deg(22) })
		),
		key(
			"F",
			0.4,
			"out",
			s(fore(0.4, -0.3), hind(0.04, 0.05), {
				by = 0.3,
				bz = -0.45,
				bpitch = deg(16),
				broll = deg(5),
				hpitch = deg(-8),
				jaw = deg(18),
			})
		),
		key(
			"F",
			0.8,
			"in",
			merge(FLOPPED, fore(0.2, -1.3), hind(0.1, -0.5), {
				by = -0.1,
				bz = -0.92,
				bpitch = deg(-12),
				hpitch = deg(4),
				jaw = deg(26),
				HLl = 0.4,
				HRl = 0.4,
			})
		),
		key(
			"F",
			1,
			"out",
			merge(FLOPPED, fore(0.22, -1.35), hind(0, -0.7), { by = -0.2, bz = -0.98, jaw = deg(4), earL = 0.6 })
		),
		-- (still for a breath, then over)
		key(
			"R",
			0.12,
			"inout",
			merge(
				FLOPPED,
				MIDDLE,
				fore(0.24, -1.35),
				{ FLy = 0.34 },
				hind(0, -0.7),
				{ by = -0.15, bz = -0.98, broll = deg(6), jaw = deg(6) }
			)
		),
		key(
			"R",
			0.33,
			"in",
			merge(MIDDLE, limp(0.15, deg(5), deg(5)), {
				-- (half over: the lower legs let go and drawn in, so they do not go through the ground)
				HLf = 0.35,
				HLu = deg(30),
				HLo = deg(-22),
				FLo = deg(-30),
				FLf = 0.6,
				by = 0.03,
				bx = -0.12,
				bz = -0.96,
				bpitch = deg(-9),
				broll = deg(32),
				hpitch = deg(16),
				jaw = deg(6),
			})
		),
		key(
			"R",
			0.5,
			"lin",
			merge(SIDE, {
				by = 0.2,
				bx = -0.28,
				HLf = 0.35,
				HLu = deg(28),
				HLo = deg(-24),
				broll = deg(72),
				syaw = deg(3),
				hyaw = deg(4),
				HRo = deg(15),
				FRo = deg(20),
				jaw = deg(10),
			})
		),
		key(
			"R",
			0.7,
			"out",
			merge(SIDE, { bx = -0.58, broll = deg(116), hyaw = deg(6), HRo = deg(-12), FRo = deg(-10), earL = 0.4 })
		),
		key("R", 1, "inout", SIDE),
	},
}

---------------------------------------------------------------- the rest

local ACTIONS: { [string]: Action } = {
	squash = bellySlam(0.85, { strike = 0.2, follow = 0.2, recover = 0.42 }),
	snap = gulpBite(deg(26)),
	spit = spit({ tremble = deg(1.3), strike = 0.16, recover = 0.45 }),
	spitShot = spit({ tremble = 0, strike = 0.14, recover = 0.35 }),
	-- Heavy Blow and the crush: the rear-up and the fall of the whole weight
	heavy = bellySlam(1, { strike = 0.22, follow = 0.3, recover = 0.45, tremble = deg(1) }),
	crush = bellySlam(1.15, { strike = 0.24, follow = 0.35, recover = 0.5, tremble = deg(1.4) }),
	-- the long hop onto the target (the server's Dash arc)
	pounce = {
		strike = 0.4,
		follow = 0.3,
		recover = 0.35,
		legs = true,
		full = true,
		travel = true,
		tremble = deg(1.2),
		keys = {
			key(
				"A",
				1,
				"inout",
				s({ by = -0.19, bz = 0.25, bpitch = deg(9), hpitch = deg(-10), sflex = deg(12), earL = 0.3 })
			),
			key(
				"S",
				0.5,
				"out",
				s(fore(0.75, -0.2), hind(0.3, 0.9), {
					by = 0.25,
					arc = 1,
					travel = 0.5,
					bpitch = deg(16),
					hpitch = deg(-6),
					sflex = deg(-8),
					jaw = deg(14),
					HLl = 0,
					HRl = 0,
				})
			),
			key(
				"S",
				1,
				"in",
				s(fore(0, -0.3), hind(0.1, 0), {
					by = -0.08,
					travel = 1,
					bpitch = deg(-9),
					hpitch = deg(6),
					jaw = deg(26),
				})
			),
			key(
				"F",
				0.35,
				"out",
				s({ by = -0.2, travel = 1, bpitch = deg(-3), hpitch = deg(14), sflex = deg(8), earL = 0.5 })
			),
			key("F", 1, "inout", s({ by = -0.06, travel = 1 })),
			key("R", 1, "inout", s({ travel = 1 })),
		},
	},
	-- the first aggro: up on its arms, swollen, one loud croak
	alert = {
		strike = 0.12,
		follow = 0.45,
		recover = 0.3,
		legs = true,
		keys = {
			key("A", 1, "out", s({ by = 0.03, bz = 0.05, bpitch = deg(12), hpitch = deg(-4), earL = 0.6 })),
			key("S", 1, "out", s({ by = 0.04, bz = 0, bpitch = deg(11), hpitch = deg(-8), earL = 1.1, jaw = deg(10) })),
			key("F", 0.35, "inout", s({ by = 0, bpitch = deg(9), earL = 0.4 })),
			key("F", 0.65, "inout", s({ by = 0.03, bpitch = deg(10), hpitch = deg(-6), earL = 0.95, jaw = deg(8) })),
			key("R", 1, "inout", STANCE),
		},
	},
	-- up out of the mud, a shake
	spawn = {
		strike = 0.3,
		follow = 0.35,
		recover = 0.2,
		legs = true,
		full = true,
		keys = {
			key("A", 0, "lin", s({ by = -0.24, bpitch = deg(-4), hpitch = deg(18), sflex = deg(8) })),
			key("S", 1, "out", s({ by = 0.02, bpitch = deg(7) })),
			key("F", 0.3, "inout", s({ broll = deg(5), hroll = deg(-7), hyaw = deg(7) })),
			key("F", 0.65, "inout", s({ broll = deg(-4), hroll = deg(6), hyaw = deg(-6) })),
			key("R", 1, "inout", STANCE),
		},
	},
	deathFlip = FLIP,
	deathCurl = SPLAT,
	-- idle: a croak (the sac swells and falls three times), a gulp, a shift of the seat
	croak = {
		strike = 0.4,
		follow = 1.5,
		recover = 0.5,
		keys = {
			key("S", 1, "inout", { by = 0.05, bpitch = deg(5), hpitch = deg(-5), earL = 0.95 }),
			key("F", 0.17, "inout", { by = 0.03, bpitch = deg(4), hpitch = deg(-2), earL = 0.4 }),
			key("F", 0.38, "inout", { by = 0.05, bpitch = deg(5), hpitch = deg(-5), earL = 1.05 }),
			key("F", 0.55, "inout", { by = 0.03, bpitch = deg(4), hpitch = deg(-2), earL = 0.4 }),
			key("F", 0.8, "inout", { by = 0.05, bpitch = deg(5), hpitch = deg(-6), earL = 1.1 }),
			key("F", 1, "lin", { by = 0.05, bpitch = deg(5), hpitch = deg(-6), earL = 1.05 }),
			key("R", 1, "inout", {}),
		},
	},
	gulp = {
		strike = 0.25,
		follow = 0.3,
		recover = 0.4,
		keys = {
			key("S", 1, "inout", { hpitch = deg(-10), jaw = deg(12), earL = 0.3 }),
			key("F", 0.5, "in", { hpitch = deg(12), jaw = 0, earL = -0.15, by = -0.03 }),
			key("F", 1, "inout", { hpitch = deg(5), earL = 0.45 }),
			key("R", 1, "inout", {}),
		},
	},
	settle = {
		strike = 0.35,
		follow = 0.7,
		recover = 0.45,
		keys = {
			key("S", 1, "inout", { by = 0.06, broll = deg(5), bx = 0.05, hroll = deg(-4) }),
			key("F", 0.5, "inout", { by = -0.04, broll = deg(-5), bx = -0.05, hroll = deg(4) }),
			key("F", 1, "out", { by = -0.12, hpitch = deg(4) }),
			key("R", 1, "inout", {}),
		},
	},
}

local A = {
	gaits = {
		walk = WALK,
		trot = hop({
			k = 4.6,
			bob = 0.22,
			drop = -0.06,
			pitch = deg(-9),
			flex = deg(-6),
			lift = 0.36,
			liftFront = 0.3,
			pawHind = deg(10),
		}),
		gallop = hop({}),
	},
	-- (pace over the leg: a wander is about 7, going home 12, the chase 17 for a common toad, less for a big Elite)
	thresholds = { trot = 9, gallop = 14 },
	serverGait = true,
	stance = { bpitch = deg(3), hpitch = deg(4) },
	calm = { hpitch = deg(5) },
	idle = { tail = 0 },
	ground = merge(FEET, { by = -0.06 }),
	-- the throat's breath
	earFlap = { every = 1.9, amp = 0.32 },
	basic = { "squash", "snap" },
	abilities = { poisonPool = "spit", heavyBlow = "heavy", crush = "crush", pounce = "pounce" },
	throw = "spitShot",
	death = { "deathFlip" },
	aggro = "alert",
	spawn = "spawn",
	fidgets = { "croak", "gulp", "croak", "settle" },
	fidgetEvery = { 3, 7 },
	rate = 0.05,
	stun = gape({ by = -0.12, bpitch = deg(-3), hpitch = deg(12), jaw = deg(8), earL = 0.2 }),
	labExtra = { "stun", "freeze" },
	flinch = {
		front = gape({ bz = 0.2, by = -0.03, bpitch = deg(6), hpitch = deg(-14), jaw = deg(16), earL = 0.35 }),
		back = gape({ bz = -0.16, by = -0.08, bpitch = deg(-6), hpitch = deg(-8), jaw = deg(12), earL = 0.3 }),
		left = gape({ bx = 0.16, by = -0.06, broll = deg(-9), hyaw = deg(12), jaw = deg(12), earL = 0.3 }),
		right = gape({ bx = -0.16, by = -0.06, broll = deg(9), hyaw = deg(-12), jaw = deg(12), earL = 0.3 }),
	},
	actions = ACTIONS,
}

-- The other version: uneven leaps off one hind foot after the other, flat and stretched out; the straight lunging bite
-- for its basic blow; the death on its flank after one more hop.
local B: { [string]: any } = table.clone(A) :: any
B.gaits = {
	walk = WALK,
	trot = A.gaits.trot,
	gallop = hop({
		foot = { HL = 0.33, HR = 0.49, FL = 0.98, FR = 0.14 },
		duty = 0.3,
		dutyFront = 0.16,
		k = 6.4,
		bob = 0.27,
		drop = -0.22,
		pitch = deg(-7),
		flex = deg(-18),
		lift = 0.4,
		liftFront = 0.34,
	}),
}
B.actions = table.clone(ACTIONS)
B.actions.squash = gulpBite(0)
B.death = { "deathCurl" }

return { a = A, b = B } :: { a: any?, b: any? }
