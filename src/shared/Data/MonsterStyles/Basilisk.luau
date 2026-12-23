--!strict
-- The basilisk's motion (Data/QuadStyles; `a` in the game, `b` the other version for rating), 2026-12-23: a stocky
-- lizard with a raised chest, its legs out to the sides and a thick hooked tail.
-- * Walk and run: the diagonal legs step together, a wave runs from the chest through the hips down the tail
--   (`spineYaw`, the hips' share of it is negative in Data/MonsterRigs/basilisk; `tailSway`, `tailLag`); the raised
--   chest comes down as it moves (`stoop`). The run is the `trot` slot (the gallop has no side wave): the style never
--   gallops. Its legs are short (a leg length is half a stud), so the strides are many leg lengths long.
-- * `a`: a low, winding sprint; it stabs down from above and dies rearing up and falling on its side, the upper legs
--   dropping last. `b`: runs up on its hind legs like the living basilisk, throws its neck out with a snap, and dies
--   with its legs sliding apart, tilted on its belly, one hind leg stretched out, a last wave down the tail.
-- The mouth is modelled shut (one skin): `jaw` stays small, over 18 degrees it hangs like a bag.
-- Lengths in leg lengths (0.5 studs of the model), feet from their rest places.

local MotionTimeline = require("../../Logic/MotionTimeline")

type Pose = { [string]: number }
type Action = MotionTimeline.Action
type Key = MotionTimeline.Key

local function deg(d: number): number
	return math.rad(d)
end
local function merge(...: Pose): Pose
	local out: Pose = {}
	for _, t in { ... } do
		for k, v in t do
			out[k] = v
		end
	end
	return out
end
local function key(seg: string, u: number, ease: string, pose: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = pose }
end

local FEET: Pose = { FLk = 1, FRk = 1, HLk = 1, HRk = 1, FLl = 1, FRl = 1, HLl = 1, HRl = 1 }

-- The fight: the chest a little lower, the head drawn back over it, the tail's hook up.
local GUARD: Pose = {
	bz = 0.06,
	bpitch = deg(-5),
	npitch = deg(-10),
	hpitch = deg(8),
	tpitch = deg(8),
	tP5 = deg(8),
}
local STANCE = merge(FEET, GUARD)
local function s(...: Pose): Pose
	return merge(STANCE, ...)
end

-- The tail bent evenly by `yaw` (+ the tip to the right) and `pitch` (+ up) a bone, `more` more on each next one.
local function tail(yaw: number, pitch: number, more: number?): Pose
	local out: Pose = {}
	for i = 1, 6 do
		out["tY" .. i] = deg(yaw * (1 + (more or 0) * (i - 1)))
		out["tP" .. i] = deg(pitch)
	end
	return out
end

-- The feet of each diagonal pair (`a`: FL and HR, `b`: FR and HL) set down as the body stood when turned by `yaw`
-- degrees (+ to the left) about the root bone and moved `ahead`, `lift` off the ground: { yaw, ahead, lift }. Their rest
-- places in leg lengths from the root bone (Data/MonsterRigs/basilisk).
local PLACES: { [string]: { number } } =
	{ FL = { -1.1, -2.1 }, FR = { 1.42, -1.86 }, HL = { -1.3, -0.26 }, HR = { 1.24, -0.26 } }
local function feet(a: { number }, b: { number }): Pose
	local out: Pose = {}
	for leg, at in PLACES do
		local to = if leg == "FL" or leg == "HR" then a else b
		local yaw = deg(to[1])
		local c, sn = math.cos(yaw), math.sin(yaw)
		out[leg .. "x"] = at[1] * c + at[2] * sn - at[1]
		out[leg .. "z"] = -at[1] * sn + at[2] * c - at[2] - to[2]
		out[leg .. "y"] = to[3] or 0
	end
	return out
end

---------------------------------------------------------------- gaits

local WALK = {
	foot = { HL = 0.25, FR = 0.29, HR = 0.75, FL = 0.79 },
	duty = 0.56,
	k = 3.4,
	foldStance = deg(4),
	foldFront = deg(20),
	foldHind = deg(8),
	pawFront = deg(-30),
	pawHind = deg(-30),
	bob = 0.03,
	pitch = 0,
	flex = 0,
	roll = deg(4),
	spineYaw = deg(24),
	neck = deg(8),
	tail = deg(5),
	tailSway = deg(-9),
	tailLag = 0.75,
	plant = true,
	onPrint = true,
	lift = 0.24,
	liftFront = 0.3,
	level = 1,
	headSway = deg(-9),
	drop = -0.06,
	stoop = deg(8),
}
local RUN = merge(WALK :: any, {
	duty = 0.38,
	k = 6.3,
	bob = 0.05,
	roll = deg(5),
	spineYaw = deg(38),
	neck = deg(12),
	tail = deg(12),
	tailSway = deg(-15),
	tailLag = 0.85,
	lift = 0.34,
	liftFront = 0.4,
	headSway = deg(-15),
	drop = -0.02,
	stoop = deg(13),
	foot = { HL = 0.25, FR = 0.25, HR = 0.75, FL = 0.75 } :: any,
	plant = true :: any,
	onPrint = true :: any,
}) :: any

---------------------------------------------------------------- blows

-- The stab: straight up over the target, a jerk of the head to one side, then down on it from above.
local STAB: Action = {
	strike = 0.12,
	follow = 0.2,
	recover = 0.5,
	legs = true,
	full = true,
	keys = {
		key(
			"A",
			0.7,
			"out",
			s({
				bz = 0.1,
				by = 0.12,
				bpitch = deg(18),
				sflex = deg(-26),
				npitch = deg(-14),
				hpitch = deg(40),
				hroll = deg(14),
				tpitch = deg(-14),
				FRk = 0,
				FRl = 0,
				FRu = deg(40),
				FRo = deg(20),
			})
		),
		key(
			"A",
			1,
			"inout",
			s({
				bz = 0.14,
				by = 0.14,
				bpitch = deg(21),
				sflex = deg(-30),
				npitch = deg(-18),
				hpitch = deg(46),
				hroll = deg(18),
				jaw = deg(11),
				tpitch = deg(-16),
				FRk = 0,
				FRl = 0,
				FRu = deg(48),
				FRo = deg(24),
			})
		),
		key(
			"S",
			1,
			"in",
			s({
				bz = -0.7,
				by = -0.12,
				bpitch = deg(-16),
				sflex = deg(26),
				npitch = deg(38),
				hpitch = deg(-52),
				jaw = 0,
				FRz = -0.8,
			}, tail(0, 6))
		),
		key(
			"F",
			1,
			"out",
			s({
				bz = -0.45,
				by = -0.1,
				bpitch = deg(-14),
				sflex = deg(18),
				npitch = deg(24),
				hpitch = deg(-44),
				jaw = deg(4),
				FRz = -0.8,
			}, tail(0, -1))
		),
		key("R", 0.5, "inout", s({ bz = 0, FRz = -0.4, FRy = 0.2 })),
		key("R", 1, "inout", STANCE),
	},
}

-- The bite (0.55): the chest sinks back and the neck folds, the head low and level; the neck is thrown out and
-- the jaws snap shut on the hit; the head worries what it holds, then draws back.
local BITE: Action = {
	strike = 0.13,
	follow = 0.22,
	recover = 0.45,
	legs = true,
	full = true,
	keys = {
		key(
			"A",
			0.55,
			"out",
			s({
				bz = 0.36,
				by = -0.14,
				bpitch = deg(-3),
				sflex = deg(-8),
				npitch = deg(-34),
				hpitch = deg(36),
				nyaw = deg(8),
				tpitch = deg(-4),
			}, tail(4, 2))
		),
		key(
			"A",
			1,
			"inout",
			s({
				bz = 0.42,
				by = -0.17,
				bpitch = deg(-3),
				sflex = deg(-10),
				npitch = deg(-46),
				hpitch = deg(50),
				nyaw = deg(9),
				jaw = deg(3),
				tpitch = deg(-6),
			}, tail(5, 3))
		),
		key(
			"S",
			0.6,
			"in",
			s({
				bz = -0.35,
				by = 0.05,
				bpitch = deg(-10),
				sflex = deg(14),
				npitch = deg(20),
				hpitch = deg(-44),
				jaw = deg(14),
				FLz = -0.5,
				FLy = 0.25,
			}, tail(-2, 4))
		),
		key(
			"S",
			1,
			"out",
			s({
				bz = -0.75,
				by = 0.02,
				bpitch = deg(-14),
				sflex = deg(20),
				npitch = deg(28),
				hpitch = deg(-48),
				nyaw = deg(-4),
				jaw = 0,
				FLz = -0.9,
			}, tail(-4, 5))
		),
		key(
			"F",
			0.35,
			"out",
			s({
				bz = -0.7,
				bpitch = deg(-14),
				sflex = deg(20),
				npitch = deg(30),
				hpitch = deg(-42),
				hyaw = deg(16),
				hroll = deg(14),
				FLz = -0.9,
			}, tail(4, 3))
		),
		key(
			"F",
			1,
			"inout",
			s({
				bz = -0.55,
				bpitch = deg(-12),
				sflex = deg(14),
				npitch = deg(22),
				hpitch = deg(-34),
				hyaw = deg(-14),
				hroll = deg(-10),
				FLz = -0.9,
			}, tail(6, 2))
		),
		key("R", 0.5, "inout", s({ bz = 0.1, npitch = deg(-14), hpitch = deg(12), FLz = -0.4, FLy = 0.22 })),
		key("R", 1, "inout", STANCE),
	},
}

-- The tail (0.55): the body winds up away from the blow, then leaps AHEAD leg lengths in at the target (it stands
-- 5 studs from it, the tail reaches 2.5 from where it stands) whirling round to the left, its back to it: on the hit it lands and the tail is thrown out nearly
-- straight at the target, then carries on through; it steps back round, a diagonal pair of feet at a time.
-- (`sided`: keyed for one side.) Every bone bends a little, the last one opens the hook.
local AHEAD = 3.9
local function lash(yaw: number, pitch: number, hook: number): Pose
	local out = tail(yaw, pitch)
	out.tY5 = deg(yaw + hook * 0.3)
	out.tY6 = deg(yaw + hook)
	return out
end
local LANDED: { number } = { 150, AHEAD }
local TAIL: Action = {
	strike = 0.28,
	follow = 0.2,
	recover = 0.85,
	legs = true,
	full = true,
	sided = true,
	keys = {
		key(
			"A",
			1,
			"inout",
			s({
				byaw = deg(-28),
				by = -0.16,
				bz = 0.3,
				bpitch = deg(-8),
				syaw = deg(-16),
				nyaw = deg(26),
				hyaw = deg(24),
				tpitch = deg(8),
			}, tail(-10, 1))
		),
		key(
			"S",
			0.4,
			"in",
			s({
				byaw = deg(40),
				by = 0.4,
				bz = -1.2,
				bpitch = deg(-4),
				syaw = deg(16),
				nyaw = deg(-14),
				hyaw = deg(-10),
				tpitch = deg(8),
			}, lash(-7, 1, -20), feet({ 40, 1.2, 0.5 }, { 40, 1.2, 0.45 }))
		),
		key(
			"S",
			0.75,
			"lin",
			s({
				byaw = deg(102),
				by = 0.35,
				bz = -2.6,
				bpitch = deg(-6),
				broll = deg(-4),
				syaw = deg(16),
				nyaw = deg(-32),
				hyaw = deg(-32),
				tpitch = deg(4),
			}, lash(-2, 0, -40), feet({ 105, 2.6, 0.4 }, { 105, 2.6, 0.4 }))
		),
		key(
			"S",
			1,
			"lin",
			s({
				byaw = deg(150),
				by = 0,
				bz = -AHEAD,
				bpitch = deg(-8),
				broll = deg(-5),
				syaw = deg(14),
				nyaw = deg(-44),
				hyaw = deg(-46),
				jaw = deg(7),
				tpitch = deg(0),
			}, lash(9, 0, -55), feet(LANDED, LANDED))
		),
		key(
			"F",
			0.5,
			"out",
			s({
				byaw = deg(164),
				by = -0.12,
				bz = -AHEAD,
				bpitch = deg(-6),
				broll = deg(-3),
				syaw = deg(10),
				nyaw = deg(-46),
				hyaw = deg(-48),
			}, lash(13, 0, -40), feet(LANDED, LANDED))
		),
		key(
			"F",
			1,
			"inout",
			s({
				byaw = deg(156),
				by = -0.1,
				bz = -AHEAD,
				bpitch = deg(-6),
				syaw = deg(8),
				nyaw = deg(-44),
				hyaw = deg(-46),
				tpitch = deg(4),
			}, lash(9, 0, -10), feet(LANDED, LANDED))
		),
		key(
			"R",
			0.13,
			"in",
			s(
				{ byaw = deg(142), by = 0.02, bz = -3.2, nyaw = deg(-43), hyaw = deg(-44), tpitch = deg(6) },
				tail(9, 1),
				feet({ 125, 3, 0.4 }, LANDED)
			)
		),
		key(
			"R",
			0.25,
			"lin",
			s(
				{ byaw = deg(120), by = 0.02, bz = -2.7, nyaw = deg(-36), hyaw = deg(-37), tpitch = deg(6) },
				tail(8, 1),
				feet({ 95, 2.2 }, LANDED)
			)
		),
		key(
			"R",
			0.38,
			"lin",
			s(
				{ byaw = deg(95), by = 0.02, bz = -2.1, nyaw = deg(-28), hyaw = deg(-29), tpitch = deg(6) },
				tail(7, 1),
				feet({ 95, 2.2 }, { 100, 2.2, 0.4 })
			)
		),
		key(
			"R",
			0.5,
			"lin",
			s(
				{ byaw = deg(72), by = 0.02, bz = -1.6, nyaw = deg(-22), hyaw = deg(-22), tpitch = deg(6) },
				tail(6, 1),
				feet({ 95, 2.2 }, { 45, 1 })
			)
		),
		key(
			"R",
			0.63,
			"lin",
			s(
				{ byaw = deg(48), by = 0.02, bz = -1.05, nyaw = deg(-14), hyaw = deg(-15), tpitch = deg(6) },
				tail(5, 1),
				feet({ 45, 1.1, 0.4 }, { 45, 1 })
			)
		),
		key(
			"R",
			0.75,
			"lin",
			s(
				{ byaw = deg(28), by = 0.02, bz = -0.6, nyaw = deg(-8), hyaw = deg(-9), tpitch = deg(6) },
				tail(3, 1),
				feet({ 0, 0 }, { 45, 1 })
			)
		),
		key(
			"R",
			0.87,
			"lin",
			s(
				{ byaw = deg(11), by = 0.02, bz = -0.2, nyaw = deg(-3), hyaw = deg(-3), tpitch = deg(6) },
				tail(1, 1),
				feet({ 0, 0 }, { 22, 0.5, 0.35 })
			)
		),
		key("R", 1, "out", STANCE),
	},
}

---------------------------------------------------------------- the gaze and the venom

local RISEN: Pose = {
	bz = 0.35,
	by = 0.04,
	bpitch = deg(12),
	sflex = deg(-24),
	npitch = deg(-20),
	hpitch = deg(48),
	tpitch = deg(-10),
	tP5 = deg(14),
	tP6 = deg(14),
}

-- Slowly up, the stare held dead still, the throat swelling as it draws back, the head thrown
-- forward on the hit.
local function venom(follow: number, sweep: number): Action
	return {
		strike = 0.12,
		follow = follow,
		recover = 0.55,
		legs = true,
		full = true,
		keys = {
			key("A", 0.12, "inout", s({ by = -0.06, npitch = deg(4), hpitch = deg(6) })),
			key("A", 0.5, "inout", s(RISEN)),
			key("A", 0.78, "lin", s(RISEN, { hpitch = deg(49) })),
			key(
				"A",
				1,
				"inout",
				s(RISEN, {
					bz = 0.6,
					by = -0.04,
					sflex = deg(-30),
					npitch = deg(-42),
					hpitch = deg(66),
					jaw = deg(18),
				})
			),
			key(
				"S",
				1,
				"in",
				s({
					bz = -0.5,
					bpitch = deg(-6),
					sflex = deg(8),
					npitch = deg(30),
					hpitch = deg(-46),
					jaw = deg(16),
				}, tail(0, 4))
			),
			key(
				"F",
				0.3,
				"out",
				s({
					bz = -0.35,
					bpitch = deg(-4),
					sflex = deg(4),
					npitch = deg(24),
					hpitch = deg(-36),
					hyaw = deg(sweep),
					nyaw = deg(sweep * 0.6),
					jaw = deg(14),
				}, tail(-3, 3))
			),
			key(
				"F",
				0.85,
				"inout",
				s({
					bz = -0.3,
					bpitch = deg(-4),
					npitch = deg(20),
					hpitch = deg(-28),
					hyaw = deg(-sweep),
					nyaw = deg(-sweep * 0.6),
					jaw = deg(13),
				}, tail(3, 2))
			),
			key("F", 1, "inout", s({ bz = -0.2, npitch = deg(18), hpitch = deg(-8), jaw = deg(4) })),
			key("R", 1, "inout", STANCE),
		},
	}
end

-- A quick spit (a ranged blow).
local SPIT_SHOT: Action = {
	strike = 0.12,
	follow = 0.15,
	recover = 0.35,
	legs = true,
	full = true,
	keys = {
		key("A", 1, "inout", s({ bz = 0.4, sflex = deg(-18), npitch = deg(-34), hpitch = deg(46) })),
		key("S", 1, "in", s({ bz = -0.35, sflex = deg(6), npitch = deg(28), hpitch = deg(-44), jaw = deg(14) })),
		key("F", 1, "out", s({ bz = -0.2, npitch = deg(18), hpitch = deg(-14), jaw = deg(5) })),
		key("R", 1, "inout", STANCE),
	},
}

---------------------------------------------------------------- the heavy blows

-- Up on the hind legs and the tail, the fore legs spread, a swaying hold, then the whole front falls on the target
-- (the elite's heavy blow and the Elite II crush: `high`).
local function drop(high: number): Action
	local function up(k: number, roll: number): Pose
		return s({
			FLk = 0,
			FRk = 0,
			FLl = 0,
			FRl = 0,
			bz = 0.3,
			by = 0.35 * high,
			bpitch = deg(40 * high) * k,
			broll = deg(roll),
			sflex = deg(-16),
			npitch = deg(4),
			hpitch = deg(46),
			hyaw = deg(roll * 2),
			FLu = deg(35),
			FRu = deg(35),
			FLo = deg(30),
			FRo = deg(30),
			FLp = deg(-25),
			FRp = deg(-25),
			tpitch = deg(56 * high) * k,
		}, tail(roll, 0))
	end
	return {
		strike = 0.16,
		follow = 0.35,
		recover = 0.6,
		legs = true,
		full = true,
		tremble = deg(1),
		keys = {
			key("A", 0.18, "out", s({ by = -0.12, bz = 0.15, bpitch = deg(-10), npitch = deg(14) })),
			key("A", 0.45, "inout", up(1, 0)),
			key("A", 0.65, "inout", up(1.05, 4)),
			key("A", 0.85, "inout", up(1.05, -4)),
			key("A", 1, "inout", up(1.15, 0)),
			key(
				"S",
				1,
				"in",
				s({
					bz = -0.6,
					by = -0.16,
					bpitch = deg(-14),
					sflex = deg(14),
					npitch = deg(18),
					hpitch = deg(-14),
					jaw = deg(13),
					FLz = -0.7,
					FRz = -0.7,
					FLx = -0.2,
					FRx = 0.2,
				}, tail(0, 6))
			),
			key(
				"F",
				0.4,
				"out",
				s({
					bz = -0.5,
					by = -0.2,
					bpitch = deg(-13),
					sflex = deg(10),
					npitch = deg(24),
					hpitch = deg(-8),
					jaw = deg(9),
					FLz = -0.7,
					FRz = -0.7,
					FLx = -0.2,
					FRx = 0.2,
				}, tail(0, -1))
			),
			key("F", 1, "inout", s({ bz = -0.35, by = -0.12, npitch = deg(16), FLz = -0.7, FRz = -0.7 })),
			key("R", 0.5, "inout", s({ bz = -0.1, FLz = -0.3, FLy = 0.2, FRz = -0.6 })),
			key("R", 1, "inout", s({ FRz = 0 })),
		},
	}
end

-- The leap (1.4): flat to the ground, the hips wriggling, then off all four legs and down on the target.
local POUNCE: Action = {
	strike = 0.4,
	follow = 0.3,
	recover = 0.4,
	legs = true,
	full = true,
	travel = true,
	keys = {
		key("A", 0.45, "inout", s({ by = -0.14, bz = 0.35, bpitch = deg(-10), npitch = deg(4), hpitch = deg(2) })),
		key("A", 0.6, "inout", s({ by = -0.14, bz = 0.38, bpitch = deg(-10), syaw = deg(14) }, tail(-8, 2))),
		key("A", 0.75, "inout", s({ by = -0.14, bz = 0.4, bpitch = deg(-10), syaw = deg(-14) }, tail(8, 2))),
		key("A", 0.9, "inout", s({ by = -0.14, bz = 0.42, bpitch = deg(-10), syaw = deg(12) }, tail(-6, 2))),
		key("A", 1, "inout", s({ by = -0.16, bz = 0.45, bpitch = deg(-10) })),
		key(
			"S",
			0.5,
			"out",
			s({
				travel = 0.5,
				by = 1.6,
				bpitch = deg(16),
				sflex = deg(-10),
				FLk = 0,
				FRk = 0,
				HLk = 0,
				HRk = 0,
				FLu = deg(50),
				FRu = deg(50),
				FLo = deg(25),
				FRo = deg(25),
				HLu = deg(-35),
				HRu = deg(-35),
				HLf = deg(-22),
				HRf = deg(-22),
				jaw = deg(11),
			}, tail(0, -3))
		),
		key(
			"S",
			1,
			"in",
			s({ travel = 1, by = -0.14, bz = -0.2, bpitch = deg(-14), jaw = 0, npitch = deg(20) }, tail(0, 6))
		),
		key("F", 1, "out", s({ travel = 1, by = -0.12, bz = -0.1, npitch = deg(12) }, tail(3, 1))),
		key("R", 1, "inout", s({ travel = 1 })),
	},
}

---------------------------------------------------------------- noticing, appearing, resting

local ALERT: Action = {
	strike = 0.18,
	follow = 0.25,
	recover = 0.35,
	legs = true,
	keys = {
		key("A", 1, "out", s({ by = -0.1, bpitch = deg(-8), npitch = deg(10), hyaw = deg(10) })),
		key("S", 1, "out", s(RISEN, { npitch = deg(-10), hpitch = deg(26), jaw = deg(11) }, tail(5, 3))),
		key(
			"F",
			1,
			"inout",
			s(RISEN, { npitch = deg(-8), hpitch = deg(26), hroll = deg(8), jaw = deg(8) }, tail(-5, 3))
		),
		key("R", 1, "inout", STANCE),
	},
}
local FLAT: Pose = {
	by = -0.16,
	bpitch = deg(-14),
	sflex = deg(26),
	npitch = deg(44),
	hpitch = deg(-66),
	tpitch = deg(-13),
	FLp = deg(38),
	FRp = deg(38),
	FLf = 1.1,
	FRf = 1.1,
	HLp = deg(12),
	HRp = deg(12),
}
local SPAWN: Action = {
	strike = 0.3,
	follow = 0.4,
	recover = 0.3,
	legs = true,
	full = true,
	keys = {
		key("A", 0, "lin", s(FLAT)),
		key("A", 1, "inout", s(FLAT, { hyaw = deg(6) })),
		key("S", 1, "out", s({ by = 0.08, bpitch = deg(2), sflex = deg(-10), hpitch = deg(16) })),
		key("F", 0.35, "inout", s({ broll = deg(6), syaw = deg(10), hroll = deg(16) }, tail(-8, 1))),
		key("F", 0.7, "inout", s({ broll = deg(-6), syaw = deg(-10), hroll = deg(-16) }, tail(8, 1))),
		key("F", 1, "inout", s({ broll = deg(3), hroll = deg(6) }, tail(-3, 1))),
		key("R", 1, "inout", STANCE),
	},
}

-- (a lizard's display: up and down on its fore legs)
local PUSHUPS: Action = {
	strike = 0.2,
	follow = 1.1,
	recover = 0.4,
	legs = true,
	keys = {
		key("A", 1, "inout", merge(FEET, { bpitch = deg(-12), npitch = deg(-8) })),
		key("S", 1, "out", merge(FEET, { bpitch = deg(5), hpitch = deg(8) })),
		key("F", 0.3, "inout", merge(FEET, { bpitch = deg(-12), npitch = deg(-8) })),
		key("F", 0.5, "out", merge(FEET, { bpitch = deg(5), hpitch = deg(8) })),
		key("F", 0.8, "inout", merge(FEET, { bpitch = deg(-11), npitch = deg(-8) })),
		key("F", 1, "out", merge(FEET, { bpitch = deg(6), hpitch = deg(8) })),
		key("R", 1, "inout", FEET),
	},
}
-- (the head tilted at something, dead still, then the other way in one jerk)
local STARE: Action = {
	strike = 0.12,
	follow = 1.5,
	recover = 0.4,
	legs = true,
	keys = {
		key("A", 1, "lin", FEET),
		key("S", 1, "out", merge(FEET, { nyaw = deg(18), hyaw = deg(18), hroll = deg(16) })),
		key("F", 0.5, "lin", merge(FEET, { nyaw = deg(18), hyaw = deg(18), hroll = deg(16) })),
		key("F", 0.58, "out", merge(FEET, { nyaw = deg(-14), hyaw = deg(-20), hroll = deg(-14), sflex = deg(-6) })),
		key("F", 1, "lin", merge(FEET, { nyaw = deg(-14), hyaw = deg(-20), hroll = deg(-14), sflex = deg(-6) })),
		key("R", 1, "inout", FEET),
	},
}
local YAWN: Action = {
	strike = 0.5,
	follow = 0.6,
	recover = 0.5,
	legs = true,
	keys = {
		key("A", 1, "inout", merge(FEET, { hpitch = deg(8) })),
		key("S", 1, "inout", merge(FEET, { sflex = deg(-10), npitch = deg(-14), hpitch = deg(-8), jaw = deg(14) })),
		key("F", 0.7, "inout", merge(FEET, { sflex = deg(-10), npitch = deg(-16), hpitch = deg(-10), jaw = deg(15) })),
		key("F", 1, "in", merge(FEET, { hpitch = deg(6) })),
		key("R", 1, "inout", FEET),
	},
}

---------------------------------------------------------------- deaths

-- The legs slide apart: the chest falls first, then the chin, the hips settle; the last wave runs down the tail.
-- (the chest comes down on the shoulders: there is no leg left to solve there, so the fore legs go limp on keys)
local function sprawl(k: number): Pose
	return {
		FLk = 1 - k,
		FRk = 1 - k,
		FLl = 1 - k,
		FRl = 1 - k,
		FLo = deg(54) * k,
		FRo = deg(50) * k,
		FLu = deg(62) * k,
		FRu = deg(24) * k,
		FLf = deg(8) * k,
		FRf = deg(2) * k,
		FLp = deg(0) * k,
		FRp = deg(6) * k,
		HLx = -0.4 * k,
		HRx = 0.45 * k,
		HLz = 0.8 * k,
		HRz = 0.65 * k,
	}
end
local LYING: Pose = merge(
	FEET,
	FLAT,
	sprawl(1),
	-- (tilted onto its left side, the right hind leg left stretched out behind)
	{
		npitch = deg(60),
		hpitch = deg(-78),
		by = -0.14,
		broll = deg(17),
		hroll = deg(-10),
		hyaw = deg(-12),
		HRk = 0,
		HRu = deg(-40),
		HRf = deg(-20),

		HLy = 0.15,
		HRl = 0,
		FLo = deg(90),
		FLu = deg(70),
		FLp = deg(25),
		FRo = deg(32),
	}
)
local DEATH_SPRAWL: Action = {
	strike = 0.12,
	follow = 1.0,
	recover = 0.32,
	legs = true,
	full = true,
	hold = true,
	keys = {
		key(
			"S",
			1,
			"out",
			s({
				bz = 0.25,
				by = 0.06,
				bpitch = deg(6),
				sflex = deg(-20),
				npitch = deg(-16),
				hpitch = deg(-10),
				jaw = deg(13),
			})
		),
		key(
			"F",
			0.14,
			"inout",
			s({
				bz = 0.2,
				by = 0.02,
				broll = deg(-5),
				sflex = deg(-12),
				npitch = deg(-6),
				hyaw = deg(-14),
				jaw = deg(9),
			}, sprawl(0.1), tail(5, 2))
		),
		key(
			"F",
			0.36,
			"in",
			merge(
				LYING,
				{ by = -0.04, broll = deg(6), npitch = deg(8), hpitch = deg(-26), jaw = deg(7), tpitch = deg(8) },
				tail(-6, 1)
			)
		),
		key("F", 0.46, "in", merge(LYING, { broll = deg(12), jaw = deg(3) }, tail(-3, 0))),
		key("F", 0.54, "out", merge(LYING, { npitch = deg(52), hpitch = deg(-68), jaw = deg(4) }, tail(6, 1))),
		key("F", 0.64, "in", merge(LYING, { jaw = deg(3) }, tail(7, 0))),
		key(
			"F",
			0.82,
			"inout",
			merge(LYING, { jaw = deg(3), tY1 = deg(2), tY2 = deg(-3), tY3 = deg(-8), tY4 = deg(-10), tY5 = deg(-8) })
		),
		key("F", 1, "inout", merge(LYING, { jaw = deg(3), tY3 = deg(2), tY4 = deg(6), tY5 = deg(12), tY6 = deg(10) })),
		key("R", 1, "inout", merge(LYING, { jaw = deg(3), tY4 = deg(2), tY5 = deg(3) })),
	},
}

-- `b`: rears up clawing at the air, topples on its right side; the legs and the tail curl and let go.
local LIMP: Pose = {
	FLu = deg(20),
	FRu = deg(35),
	FLo = deg(-25),
	FRo = deg(-62),
	HLu = deg(-12),
	HRu = deg(6),
	HLo = deg(-15),
	HRo = deg(-55),
	HLf = deg(-6),
}
local ON_SIDE: Pose = merge(LIMP, {
	bpx = 0.6,
	bpy = -0.8,
	broll = deg(-86),
	by = 0.1,
	npitch = deg(10),
	hpitch = deg(-6),
	tpitch = deg(0),
})
local DROPPED: Pose = { FLo = deg(-70), FLu = deg(30), HLo = deg(-45), HLu = deg(0) }
local DEATH_FALL: Action = {
	strike = 0.12,
	follow = 0.98,
	recover = 0.34,
	legs = true,
	full = true,
	hold = true,
	keys = {
		key("S", 1, "out", s({ bz = 0.2, bpitch = deg(8), sflex = deg(-16), npitch = deg(-10), jaw = deg(13) })),
		key(
			"F",
			0.26,
			"out",
			merge(FEET, {
				FLk = 0,
				FRk = 0,
				FLl = 0,
				FRl = 0,
				by = 0.3,
				bz = 0.3,
				bpitch = deg(36),
				broll = deg(-10),
				sflex = deg(-20),
				npitch = deg(-6),
				hpitch = deg(22),
				jaw = deg(14),
				FLu = deg(50),
				FRu = deg(20),
				FLo = deg(30),
				FRo = deg(30),
				tpitch = deg(40),
			})
		),
		key(
			"F",
			0.52,
			"in",
			merge(ON_SIDE, { npitch = deg(-10), jaw = deg(8), FLu = deg(40), HLu = deg(20) }, tail(8, 2))
		),
		key(
			"F",
			0.6,
			"out",
			merge(
				ON_SIDE,
				{ broll = deg(-80), by = 0.2, npitch = deg(4), jaw = deg(9), FLu = deg(10), HLu = deg(-20) },
				tail(12, 4)
			)
		),
		key("F", 0.7, "in", merge(ON_SIDE, { jaw = deg(5), FLu = deg(34), HLu = deg(10) }, tail(6, 6))),
		-- (the upper legs, held up a moment, let go and drop onto the belly)
		key("F", 0.8, "inout", merge(ON_SIDE, { npitch = deg(14), jaw = deg(3) }, tail(8, 0))),
		key("F", 1, "in", merge(ON_SIDE, DROPPED, { npitch = deg(16), jaw = deg(3) }, tail(9, -7))),
		key("R", 0.3, "out", merge(ON_SIDE, DROPPED, { FLo = deg(-62), npitch = deg(14), jaw = deg(3) }, tail(8, -6))),
		key("R", 1, "inout", merge(ON_SIDE, DROPPED, { npitch = deg(10), jaw = deg(3) }, tail(6, -4))),
	},
}

---------------------------------------------------------------- the styles

local A = {
	gaits = { walk = WALK, trot = RUN, gallop = RUN },
	thresholds = { trot = 10.5, gallop = 1e4 },
	stance = GUARD,
	calm = { npitch = deg(4) },
	idle = { tail = 0 },
	ground = FEET,
	basic = { "stab", "tail" },
	abilities = {
		poisonPool = "spit",
		fireBreath = "breath",
		heavyBlow = "heavy",
		crush = "crush",
		pounce = "pounce",
	},
	throw = "spitShot",
	death = { "deathFall" },
	aggro = "alert",
	spawn = "spawn",
	fidgets = { "pushups", "stare", "yawn" },
	fidgetEvery = { 5, 10 },
	rate = 0.05,
	tailBones = 6,
	flinch = {
		front = merge(
			{ bz = 0.3, bpitch = deg(8), sflex = deg(-10), npitch = deg(-14), hpitch = deg(-8), jaw = deg(7) },
			tail(3, 2)
		),
		back = { bz = -0.25, bpitch = deg(-8), npitch = deg(12), jaw = deg(5), tpitch = deg(25) },
		left = { bx = 0.2, broll = deg(-8), syaw = deg(-16), nyaw = deg(12), jaw = deg(5) },
		right = { bx = -0.2, broll = deg(8), syaw = deg(16), nyaw = deg(-12), jaw = deg(5) },
	},
	stun = { by = -0.12, bpitch = deg(-10), npitch = deg(18), jaw = deg(5), tpitch = deg(6) },
	actions = {
		alert = ALERT,
		bite = BITE,
		stab = STAB,
		tail = TAIL,
		spit = venom(0.4, 8),
		breath = venom(0.9, 16),
		spitShot = SPIT_SHOT,
		heavy = drop(1),
		crush = drop(1.15),
		pounce = POUNCE,
		spawn = SPAWN,
		deathSprawl = DEATH_SPRAWL,
		deathFall = DEATH_FALL,
		pushups = PUSHUPS,
		stare = STARE,
		yawn = YAWN,
	},
}

---------------------------------------------------------------- version b

-- Up on its hind legs, opened right out of their fold (they are more than twice as long as the hips are high at rest):
-- long, high steps under a body leaning forward, the fore legs off the ground, the tail out behind for balance.
local UPRIGHT = merge(RUN, {
	duty = 0.4,
	k = 4.6,
	bob = 0.12,
	roll = deg(7),
	spineYaw = deg(20),
	neck = deg(22),
	tail = deg(24),
	tailSway = deg(-13),
	lift = 0.8,
	pawHind = deg(-45),
	headSway = deg(-6),
	drop = -0.4,
	stoop = deg(-15),
}) :: any
UPRIGHT.foot = { HL = 0.25, HR = 0.75 }

local B = table.clone(A)
B.gaits = { walk = WALK, trot = UPRIGHT, gallop = UPRIGHT }
B.death = { "deathSprawl" }
B.basic = { "bite", "tail" }

return { a = A, b = B } :: { a: any?, b: any? }
