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

-- The basic blow: it sinks back on its haunches with the head drawn in, the hind legs throw the body at the target,
-- the mouth gapes and the head whips down on the hit, the jaws clap shut as the belly lands; `side`: the head comes
-- from the side.
local function gulpBite(side: number): Action
	return {
		strike = 0.2,
		follow = 0.2,
		recover = 0.42,
		legs = true,
		full = true,
		keys = {
			key(
				"A",
				0.6,
				"out",
				s({ by = -0.1, bz = 0.2, bpitch = deg(5), hpitch = deg(-8), sflex = deg(8), hyaw = side })
			),
			key(
				"A",
				1,
				"inout",
				s({
					by = -0.12,
					bz = 0.26,
					bpitch = deg(5),
					hpitch = deg(-14),
					sflex = deg(12),
					hyaw = side * 1.15,
					byaw = side * 0.3,
					jaw = deg(5),
					earL = 0.25,
				})
			),
			key(
				"S",
				0.5,
				"out",
				s(fore(0.45, -0.5), {
					by = 0.2,
					bz = -0.4,
					bpitch = deg(16),
					hpitch = deg(-20),
					sflex = deg(-6),
					hyaw = side * 0.9,
					jaw = deg(38),
					FLp = deg(-20),
					FRp = deg(-20),
				})
			),
			key(
				"S",
				1,
				"in",
				s(fore(0.02, -0.95), {
					by = 0.03,
					bz = -0.95,
					bpitch = deg(-5),
					hpitch = deg(14),
					hyaw = -side * 0.5,
					jaw = deg(36),
					HLl = 0.4,
					HRl = 0.4,
				})
			),
			key(
				"F",
				0.3,
				"out",
				s(fore(0, -0.95), { HLl = 0.4, HRl = 0.4 }, {
					by = -0.14,
					bz = -0.98,
					bpitch = deg(-7),
					hpitch = deg(20),
					hyaw = -side * 0.8,
					jaw = 0,
					earL = 0.2,
				})
			),
			key(
				"F",
				1,
				"inout",
				s(fore(0, -0.95), { HLl = 0.6, HRl = 0.6 }, {
					by = -0.12,
					bz = -0.85,
					bpitch = deg(-2),
					hpitch = deg(8),
					hyaw = -side * 0.4,
					earL = 0.35,
				})
			),
			-- it shuffles back: one hand, then the other
			key(
				"R",
				0.4,
				"inout",
				s({
					bz = -0.45,
					FLy = 0.16,
					FLz = -0.4,
					FRz = -0.9,
					bpitch = deg(4),
					broll = deg(4),
				})
			),
			key("R", 0.7, "inout", s({ bz = -0.18, FRy = 0.16, FRz = -0.35, broll = deg(-3) })),
			key("R", 1, "inout", STANCE),
		},
	}
end

-- (version b) The belly slam: it rears tall on its hind legs, arms up, and falls on the target with the whole front.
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

-- The blow throws it back, its legs give way, it tips over its flank (a last kick), falls on its back and rocks there
-- until it is still, legs hanging open.
local FLIP: Action = {
	strike = 0.4,
	follow = 0.62,
	recover = 0.8,
	hold = true,
	legs = true,
	full = true,
	keys = {
		key("S", 0.35, "out", s(MIDDLE, { by = 0.04, bz = 0.22, bpitch = deg(14), hpitch = deg(-14), jaw = deg(26) })),
		key(
			"S",
			1,
			"inout",
			s(MIDDLE, {
				by = -0.16,
				bz = 0.2,
				bpitch = deg(-3),
				broll = deg(-9),
				hpitch = deg(16),
				jaw = deg(8),
				earL = 0.3,
			})
		),
		key(
			"F",
			0.55,
			"inout",
			merge(MIDDLE, limp(0.22, deg(5), deg(10)), {
				-- (the lower legs drawn up under the flank it goes over)
				HLf = 0.12,
				HLu = deg(20),
				HLo = deg(-22),
				FLo = deg(-25),
				by = 0.24,
				bx = -0.55,
				bz = 0.2,
				broll = deg(84),
				hpitch = deg(-10),
				hroll = deg(-14),
				jaw = deg(14),
			})
		),
		key(
			"F",
			1,
			"in",
			merge(MIDDLE, limp(0.1, deg(12), deg(14)), {
				HLo = deg(-10),
				FLo = 0,
				by = 0.1,
				bx = -1.0,
				bz = 0.2,
				broll = deg(170),
				hpitch = deg(2),
				hroll = deg(-8),
				jaw = deg(18),
			})
		),
		key(
			"R",
			0.2,
			"out",
			merge(MIDDLE, limp(0.16, deg(38), deg(-6)), {
				by = 0.06,
				bx = -1.1,
				bz = 0.2,
				broll = deg(191),
				hpitch = deg(-8),
				hroll = deg(6),
				jaw = deg(24),
				earL = 0.3,
			})
		),
		key(
			"R",
			0.45,
			"inout",
			merge(MIDDLE, limp(0.13, deg(34), deg(3)), {
				FLf = 0.6,
				FRf = 0.8,
				by = 0.06,
				bx = -1.05,
				bz = 0.2,
				broll = deg(175),
				hpitch = deg(-4),
				jaw = deg(20),
			})
		),
		key(
			"R",
			0.7,
			"inout",
			merge(MIDDLE, limp(0.17, deg(42), 0), {
				FLu = deg(-22),
				FRu = deg(-12),
				FLf = 0.95,
				FRf = 1.15,
				FLo = deg(62),
				FRo = deg(48),
				by = 0.06,
				bx = -1.07,
				bz = 0.2,
				broll = deg(183),
				hpitch = deg(-6),
				hroll = deg(3),
				jaw = deg(22),
			})
		),
		key(
			"R",
			1,
			"inout",
			merge(MIDDLE, limp(0.17, deg(42), 0), {
				FLu = deg(-22),
				FRu = deg(-12),
				FLf = 0.95,
				FRf = 1.15,
				FLo = deg(62),
				FRo = deg(48),
				by = 0.06,
				bx = -1.06,
				bz = 0.2,
				broll = deg(180),
				hpitch = deg(-6),
				hroll = deg(3),
				jaw = deg(22),
			})
		),
	},
}

-- lying on the right flank: the lower legs folded under, the upper ones hanging down over the belly
local SIDE: Pose = merge(limp(0.1, 0, 0), {
	HRf = 0.12,
	HRu = deg(20),
	HRo = deg(-20),
	FRo = deg(-25),
	FRf = 0.6,
	HLf = -0.14,
	HLu = deg(-14),
	HLo = deg(-14),
	FLu = deg(10),
	FLf = 0.7,
	FLo = deg(-12),
})
-- (version b) It tries one more hop, comes down on its face, its arms give way and it tips over its flank and stays
-- there.
local SPLAT: Action = {
	strike = 0.3,
	follow = 0.42,
	recover = 1.1,
	hold = true,
	legs = true,
	full = true,
	keys = {
		key("S", 0.4, "out", s({ by = -0.14, bz = 0.2, bpitch = deg(8), hpitch = deg(-12), jaw = deg(24) })),
		key(
			"S",
			1,
			"inout",
			s({ by = -0.18, bz = 0.05, bpitch = deg(-4), hpitch = deg(14), sflex = deg(10), jaw = deg(4) })
		),
		key(
			"F",
			0.4,
			"out",
			s(fore(0.4, -0.3), hind(0.04, 0.05), {
				by = 0.3,
				bz = -0.5,
				bpitch = deg(16),
				broll = deg(7),
				hpitch = deg(-8),
				jaw = deg(18),
			})
		),
		key(
			"F",
			0.8,
			"in",
			s(fore(0.05, -0.85), hind(0.16, -0.3), {
				by = -0.04,
				bz = -0.8,
				bpitch = deg(-18),
				broll = deg(6),
				hpitch = deg(4),
				jaw = deg(24),
				HLl = 0.3,
				HRl = 0.3,
			})
		),
		key(
			"F",
			1,
			"out",
			s(fore(0, -1.1), hind(0, -0.6), {
				FLp = deg(18),
				FRp = deg(18),
				by = -0.17,
				bz = -0.98,
				bpitch = deg(-17),
				broll = deg(5),
				hpitch = deg(12),
				jaw = deg(6),
				earL = 0.5,
			})
		),
		-- the arms give way under it: it leans, tips over its right flank and lies there, the upper legs sinking
		key(
			"R",
			0.2,
			"inout",
			s(MIDDLE, { FLz = -1.15, FRz = -0.95, FRx = 0.15 }, hind(0, -0.62), {
				by = -0.12,
				bx = 0.05,
				bz = -1.0,
				bpitch = deg(-9),
				broll = deg(-13),
				hpitch = deg(14),
				hroll = deg(-6),
				FLp = deg(15),
				FRp = deg(15),
				jaw = deg(8),
				earL = 0.2,
			})
		),
		key(
			"R",
			0.52,
			"in",
			merge(MIDDLE, SIDE, {
				by = 0.13,
				bx = 0.6,
				bz = -1.0,
				bpitch = deg(-3),
				broll = deg(-104),
				hpitch = deg(2),
				hroll = deg(10),
				jaw = deg(16),
				earL = 0.4,
				HLo = deg(20),
				FLo = deg(30),
			})
		),
		key(
			"R",
			0.68,
			"out",
			merge(MIDDLE, SIDE, {
				by = 0.13,
				bx = 0.66,
				bz = -1.0,
				bpitch = deg(-3),
				broll = deg(-112),
				hpitch = deg(8),
				hroll = deg(-4),
				jaw = deg(22),
				earL = 0.1,
				HLo = deg(-6),
				FLo = deg(0),
			})
		),
		key(
			"R",
			1,
			"inout",
			merge(MIDDLE, SIDE, {
				by = 0.13,
				bx = 0.63,
				bz = -1.0,
				bpitch = deg(-3),
				broll = deg(-107),
				hpitch = deg(6),
				hroll = deg(-5),
				jaw = deg(19),
				earL = -0.1,
			})
		),
	},
}

---------------------------------------------------------------- the rest

local ACTIONS: { [string]: Action } = {
	squash = gulpBite(0),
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

-- The other version: a low scramble of short hops, one hind foot ahead of the other; the belly slam for its basic blow;
-- the death flat on its face.
local B: { [string]: any } = table.clone(A) :: any
B.gaits = {
	walk = WALK,
	trot = A.gaits.trot,
	gallop = hop({
		foot = { HL = 0.32, HR = 0.48, FL = 0.02, FR = 0.18 },
		duty = 0.36,
		dutyFront = 0.2,
		k = 4.6,
		bob = 0.17,
		drop = -0.05,
		pitch = deg(-9),
		flex = deg(-8),
		lift = 0.26,
		liftFront = 0.3,
	}),
}
B.actions = table.clone(ACTIONS)
B.actions.squash = bellySlam(0.85, { strike = 0.2, follow = 0.2, recover = 0.42 })
B.death = { "deathCurl" }

return { a = A, b = B } :: { a: any?, b: any? }
