--!strict
-- The motion of its kind (Data/RigidStyles `scarab`), 2026-12-25 (art/zespol/potwory/tombScarab).
-- The tomb scarab: a walking slab. It trudges on two tripods with the shell rolling over the legs, charges with its horn
-- down, and everything it does is slow to start and heavy to land.
-- * The horn: nose to the ground, gathered back, then heaved up from below with the front legs off the ground.
-- * The mandibles: thrown wide, shut on the hit, the prey shaken once.
-- * The shell: reared on four legs, the wing covers opening as it rises, then the whole of it dropped on the ground;
--   the covers fly open on the thump and settle shut.
-- * It dies either on its back with its legs drawn in, or where it stands: the legs give, the shell drops and leans.
-- Controls: Data/RigidStyles' header. `raise` also heaves the horned head up (the scarab's one arm, Data/OctoRigs) and
-- lifts the front pair, `stab` strikes them down; `fang` opens the mandibles, `gr` the wing covers (2.4 rad a unit).

type Pose = { [string]: number }
type Key = { seg: string, u: number, ease: string?, pose: Pose }

local function deg(d: number): number
	return math.rad(d)
end

local function key(seg: string, u: number, ease: string?, pose: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = pose }
end

-- The wing covers open by `d` degrees.
local function open(d: number): number
	return deg(d) / 2.4
end

local STANCE: Pose = { y = -0.015, dip = deg(2) }

local function s(over: Pose): Pose
	local out = table.clone(STANCE)
	for k, v in over do
		out[k] = v
	end
	return out
end

local function gait(o: { [string]: number }): any
	local out: { [string]: number } = {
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

-- An idle gesture: its keys, laid over the idle.
local function gesture(strike: number, follow: number, recover: number, keys: { Key }): any
	table.insert(keys, key("R", 1, "inout", {}))
	return { strike = strike, follow = follow, recover = recover, keys = keys, additive = true }
end

local actions: { [string]: any } = {
	-- it notices: up on its hind legs, the covers flicked open, a thump
	alert = {
		strike = 0.1,
		follow = 0.2,
		recover = 0.35,
		keys = {
			key("A", 0.5, "out", s({ dip = 0, rear = deg(9), y = 0.02, raise = 0.7, fang = 0.9, gr = open(10) })),
			key(
				"A",
				1,
				"lin",
				s({ dip = 0, rear = deg(10), y = 0.02, raise = 0.8, fang = 1.1, gr = open(14), shiver = deg(0.6) })
			),
			key("S", 1, "in", s({ dip = deg(4), y = -0.03, raise = 0, stab = 1, splay = 0.3, fang = 0, gr = open(4) })),
			key("F", 1, "out", s({ dip = deg(3), y = -0.02, stab = 0.6, splay = 0.15, gr = open(1) })),
			key("R", 1, "inout", STANCE),
		},
	},
	-- the horn from below
	horn = {
		strike = 0.13,
		follow = 0.22,
		recover = 0.34,
		keys = {
			key("A", 0.6, "out", s({ pitch = -deg(8), y = -0.045, z = 0.045, stab = 0, splay = 0.15, fang = 0.2 })),
			key(
				"A",
				1,
				"inout",
				s({ pitch = -deg(9.5), y = -0.055, z = 0.06, splay = 0.2, fang = 0.1, shiver = deg(0.6) })
			),
			key("S", 0.45, "in", s({ pitch = -deg(7), y = -0.04, z = 0.01, lunge = 0.65, raise = 0.1 })),
			key(
				"S",
				1,
				"out",
				s({ dip = 0, rear = deg(12), y = 0.02, z = -0.05, lunge = 1, raise = 1, fang = 0.3, gr = open(3) })
			),
			key(
				"F",
				0.45,
				"out",
				s({ dip = 0, rear = deg(14.5), y = 0.03, z = -0.05, lunge = 1, raise = 1, fang = 0.4, gr = open(6) })
			),
			key(
				"F",
				1,
				"in",
				s({ dip = deg(1), rear = 0, y = -0.03, lunge = 0.75, raise = 0.1, splay = 0.2, gr = open(1) })
			),
			key("R", 1, "inout", STANCE),
		},
	},
	-- the mandibles: wide, shut on the hit, worried once
	jaws = {
		strike = 0.13,
		follow = 0.28,
		recover = 0.3,
		keys = {
			key("A", 0.7, "out", s({ dip = 0, rear = deg(5), z = 0.04, y = 0.01, raise = 0.3, fang = 1.5 })),
			key(
				"A",
				1,
				"inout",
				s({ dip = 0, rear = deg(5.5), z = 0.05, y = 0.01, raise = 0.3, fang = 1.75, shiver = deg(0.6) })
			),
			key("S", 0.6, "in", s({ dip = deg(3), y = -0.02, lunge = 0.8, raise = 0, stab = 0.7, fang = 1.7 })),
			key("S", 1, "in", s({ dip = deg(5), y = -0.03, lunge = 1, raise = 0, stab = 1, fang = -0.35 })),
			key("F", 0.35, "out", s({ dip = deg(4.5), y = -0.03, lunge = 1, yaw = deg(5), stab = 1, fang = -0.3 })),
			key("F", 0.7, "inout", s({ dip = deg(4), y = -0.025, lunge = 1, yaw = deg(-5), stab = 1, fang = -0.3 })),
			key("F", 1, "inout", s({ dip = deg(3), lunge = 0.85, stab = 0.5, fang = 0.1 })),
			key("R", 1, "inout", STANCE),
		},
	},
}

-- The shell dropped on the ground: reared to `rear` degrees while the covers gather (`beats` heaves), all of it down on
-- the hit with the covers flung open to `wide` degrees, a bounce, shut again.
local function drop(o: { rear: number, beats: number, wide: number, lunge: number, recover: number }): any
	local up = { raise = 1, fang = 0.8 }
	local function reared(share: number, cover: number): Pose
		return s({
			dip = 0,
			rear = deg(o.rear * share),
			y = 0.03,
			z = 0.02,
			raise = up.raise,
			fang = up.fang,
			gr = open(cover),
		})
	end
	local keys = {
		key("A", 0.12, "out", s({ dip = deg(4), y = -0.05, splay = 0.15 })), -- it gathers under itself first
		key("A", 0.4, "inout", reared(0.9, 8)),
	}
	for i = 1, o.beats do
		table.insert(keys, key("A", 0.4 + 0.6 * (i - 0.5) / o.beats, "inout", reared(0.84, 5)))
		table.insert(keys, key("A", 0.4 + 0.6 * i / o.beats, "inout", reared(0.95 + 0.05 * i / o.beats, 9 + 2 * i)))
	end
	for _, k in
		{
			key(
				"S",
				1,
				"in",
				s({
					dip = deg(3),
					y = -0.19,
					lunge = o.lunge,
					stab = 1,
					splay = 0.8,
					fang = -0.3,
					gr = open(o.wide * 0.55),
				})
			),
			key(
				"F",
				0.2,
				"out",
				s({ dip = deg(1), y = -0.14, lunge = o.lunge, stab = 1, splay = 0.8, gr = open(o.wide) })
			),
			key(
				"F",
				0.6,
				"inout",
				s({ dip = deg(2), y = -0.18, lunge = o.lunge, stab = 1, splay = 0.7, gr = open(o.wide * 0.8) })
			),
			key(
				"F",
				1,
				"inout",
				s({ y = -0.15, lunge = o.lunge * 0.9, stab = 0.6, splay = 0.5, gr = open(o.wide * 0.45) })
			),
			key("R", 0.6, "inout", s({ y = -0.03, lunge = o.lunge * 0.3, splay = 0.1, gr = open(2) })),
			key("R", 1, "inout", STANCE),
		} :: { Key }
	do
		table.insert(keys, k)
	end
	return { strike = 0.15, follow = 0.4, recover = o.recover, tremble = deg(0.7), keys = keys }
end

actions.slam = drop({ rear = 15, beats = 1, wide = 30, lunge = 0.4, recover = 0.45 })
actions.crush = drop({ rear = 19, beats = 3, wide = 38, lunge = 0.5, recover = 0.6 })

-- The Elite's heavy blow: the horn low and swung from side to side, then heaved up across
actions.heavy = {
	strike = 0.15,
	follow = 0.25,
	recover = 0.5,
	tremble = deg(0.8),
	keys = {
		key("A", 0.25, "out", s({ pitch = -deg(7), y = -0.04, z = 0.04, wig = deg(10), splay = 0.1, gr = open(3) })),
		key("A", 0.5, "inout", s({ pitch = -deg(8), y = -0.05, z = 0.05, wig = deg(-10), splay = 0.1, gr = open(6) })),
		key("A", 0.75, "inout", s({ pitch = -deg(9), y = -0.05, z = 0.06, wig = deg(12), splay = 0.15, gr = open(3) })),
		key(
			"A",
			1,
			"inout",
			s({ pitch = -deg(10), y = -0.06, z = 0.075, wig = deg(-18), splay = 0.2, gr = open(8), shiver = deg(0.8) })
		),
		key(
			"S",
			0.45,
			"in",
			s({ pitch = -deg(7), y = -0.04, z = 0.01, wig = deg(-6), lunge = 0.7, raise = 0.1, gr = open(4) })
		),
		key("S", 1, "out", s({ dip = 0, rear = deg(17), y = 0.03, wig = deg(14), lunge = 1, raise = 1, gr = open(4) })),
		key(
			"F",
			0.4,
			"out",
			s({ dip = 0, rear = deg(18), y = 0.035, wig = deg(20), lunge = 1, raise = 1, gr = open(10) })
		),
		key(
			"F",
			1,
			"in",
			s({ dip = deg(2), y = -0.05, wig = deg(12), lunge = 0.8, raise = 0, splay = 0.3, gr = open(2) })
		),
		key("R", 1, "inout", STANCE),
	},
}

-- The Elite II's leap: more a hurled boulder than a jump, the covers half open for the way
local cocked = s({ dip = deg(5), y = -0.075, splay = 0.2, gr = open(4) })
actions.pounce = {
	strike = 0.4,
	follow = 0.35,
	recover = 0.5,
	tremble = deg(0.8),
	flight = true,
	arc = 0.7,
	keys = {
		key("A", 0.4, "out", cocked),
		key("A", 0.7, "inout", s({ dip = deg(3), y = -0.05, splay = 0.2, gr = open(10) })),
		key("A", 1, "inout", s({ dip = deg(6), y = -0.09, splay = 0.2, gr = open(4) })),
		key("S", 0, "lin", s({ dip = deg(6), y = -0.09, travel = 0, tuck = 0, gr = open(4) })),
		key("S", 0.15, "out", s({ dip = 0, travel = 0.12, tuck = 0.8, gr = open(26) })),
		key("S", 0.6, "lin", s({ dip = 0, travel = 0.586, tuck = 0.9, gr = open(30) })),
		key("S", 0.85, "lin", s({ dip = 0, travel = 0.845, tuck = 0, splay = 0.6, gr = open(24) })),
		key("S", 1, "lin", s({ dip = 0, y = -0.08, travel = 1, tuck = 0, splay = 1, fang = -0.3, gr = open(18) })),
		key("F", 0.35, "out", s({ dip = 0, y = -0.05, travel = 1, splay = 0.8, gr = open(32) })),
		key("F", 1, "inout", s({ y = -0.06, travel = 1, splay = 0.5, gr = open(8) })),
		key("R", 1, "inout", STANCE),
	},
}

-- The Elite II's throw: the head down in the sand, a clod heaved off the horn
actions.fling = {
	strike = 0.14,
	follow = 0.18,
	recover = 0.35,
	keys = {
		key("A", 0.6, "out", s({ pitch = -deg(9), y = -0.05, z = 0.03, fang = 0.6 })),
		key("A", 1, "inout", s({ pitch = -deg(10), y = -0.055, z = 0.035, fang = 0.2 })),
		key("S", 1, "in", s({ dip = 0, rear = deg(10), y = 0.01, z = 0, raise = 1, gr = open(4) })),
		key("F", 1, "inout", s({ dip = 0, rear = deg(5), raise = 0.6, gr = open(2) })),
		key("R", 1, "inout", STANCE),
	},
}

-- Up out of the sand / called by a boss: the shell first, then the legs, a shake of the covers
actions.spawn = {
	strike = 0.25,
	follow = 0.4,
	recover = 0.25,
	keys = {
		key("A", 0, "lin", s({ y = -0.16, alpha = 1, tuck = 1 })),
		key("A", 0.8, "out", s({ y = -0.13, alpha = 0, tuck = 0.8 })),
		key("S", 1, "out", s({ y = 0, tuck = 0, splay = 0.3, gr = open(6) })),
		key("F", 0.3, "inout", s({ shake = deg(3), splay = 0.2, gr = open(16) })),
		key("F", 0.7, "inout", s({ shake = deg(3), gr = open(4) })),
		key("F", 1, "inout", STANCE),
		key("R", 1, "inout", STANCE),
	},
}
actions.summon = {
	strike = 0.25,
	follow = 0.35,
	recover = 0.35,
	keys = {
		key("A", 0, "lin", s({ sink = 1, shiver = deg(1.5), tuck = 1 })),
		key("S", 1, "out", s({ sink = 0.05, shiver = deg(1.5), tuck = 0.2, raise = 0.8, gr = open(6) })),
		key("F", 0.5, "out", s({ sink = 0, y = 0.04, tuck = 0, raise = 0, stab = 1, gr = open(18) })),
		key("F", 1, "in", s({ y = -0.05, splay = 0.3, gr = open(4) })),
		key("R", 1, "inout", STANCE),
	},
}

-- Over onto its back: a jolt, it heaves itself up on one side, hangs there a moment, goes over, rocks on the round of
-- its shell and lies, the legs drawn in.
-- (`ground` only on the way over: the folded box counts the drawn-in knees over the crown, so lying it would hover)
actions.deathFlip = {
	strike = 0.14,
	follow = 0.62,
	recover = 0.55,
	hold = true,
	sided = true,
	keys = {
		key("S", 1, "out", { y = 0.05, z = 0.02, rear = deg(6), ground = 1, fold = -0.1, fang = 1.2, gr = open(12) }),
		key("F", 0.45, "out", { roll = -deg(74), y = 0.16, ground = 1, fold = 0.34, fang = 0.8, gr = open(4) }),
		key("F", 1, "in", { roll = -deg(180), y = -0.16, fold = 0.6, fang = 0.3 }),
		key("R", 0.22, "out", { roll = -deg(190), y = -0.15, fold = 0.6 }),
		key("R", 0.48, "inout", { roll = -deg(173), y = -0.21, fold = 0.8 }),
		key("R", 0.74, "inout", { roll = -deg(183), y = -0.205, fold = 0.76, fang = 0.4 }),
		key("R", 1, "inout", { roll = -deg(180), y = -0.295, fold = 1, fang = 0.2 }),
	},
}
-- Where it stands: the legs give, the shell drops flat with the covers jolted open, it leans onto one side.
-- (no `ground`: the box of the spread legs, leaned, would hold the shell up in the air)
actions.deathDrop = {
	strike = 0.14,
	follow = 0.45,
	recover = 0.6,
	hold = true,
	sided = true,
	keys = {
		key("S", 1, "out", { y = 0.03, rear = deg(6), fold = -0.1, fang = 1.2, gr = open(10) }),
		key("F", 0.7, "in", { y = -0.05, dip = deg(2), fold = 0.92, stab = 1, fang = 0.6, gr = open(4) }),
		key("F", 1, "out", { y = -0.02, roll = deg(2), fold = 0.9, stab = 0.6, gr = open(26) }),
		key("R", 0.35, "in", { y = -0.045, dip = deg(1), roll = deg(3.5), fold = 0.96, stab = 1, gr = open(12) }),
		key("R", 0.7, "inout", { y = -0.045, dip = deg(2), roll = deg(5), fold = 1, stab = 1, gr = open(16) }),
		key(
			"R",
			1,
			"inout",
			{ y = -0.045, dip = deg(2), roll = deg(5.5), fold = 1, stab = 1, fang = 0.3, gr = open(9) }
		),
	},
}

-- Idle: the mandibles worked, the covers lifted and shut again, a wipe of the horn with both front legs
actions.chew = gesture(0.2, 0.9, 0.3, {
	key("A", 0, "lin", {}),
	key("S", 1, "out", { fang = 0.8, dip = deg(1.5) }),
	key("F", 0.25, "inout", { fang = -0.2, dip = deg(1.5) }),
	key("F", 0.5, "inout", { fang = 0.6, dip = deg(1) }),
	key("F", 0.75, "inout", { fang = -0.2 }),
	key("F", 1, "inout", { fang = 0.2 }),
})
actions.covers = gesture(0.16, 0.75, 0.3, {
	key("A", 0, "lin", {}),
	key("S", 1, "out", { gr = open(13), y = -0.01 }),
	key("F", 0.25, "inout", { gr = open(5) }),
	key("F", 0.5, "out", { gr = open(17), shiver = deg(0.5) }),
	key("F", 0.7, "inout", { gr = open(15), shiver = deg(0.5) }),
	key("F", 1, "in", { gr = -open(1), y = -0.008 }),
})
actions.groom = gesture(0.35, 1.7, 0.45, {
	key("A", 0, "lin", {}),
	key("S", 1, "inout", { rear = deg(4), raise = 0.75, y = -0.01 }),
	key("F", 0.3, "inout", { rear = deg(4), raise = 0.55, wave = 1, dip = deg(1), fang = 0.4 }),
	key("F", 0.65, "inout", { rear = deg(4), raise = 0.8, wave = 1, yaw = deg(2) }),
	key("F", 1, "inout", { rear = deg(3), raise = 0.55, wave = 0.6, fang = 0.3 }),
})

local Scarab: { [string]: any } = {
	fly = false,
	order = { "trudge", "charge" },
	thresholds = { 1.6 },
	band = 0.35,
	gaitOf = { walk = "trudge", trot = "trudge", run = "charge" },
	gaits = {
		-- a tripod down at each half of the cycle: the shell rolls over it and sinks onto it
		trudge = gait({
			stride = 0.36,
			maxRate = 3,
			bob = 0.022,
			sharp = 0.7,
			roll = deg(4),
			yaw = deg(2.5),
			yawLag = 0.25,
			pitchWave = deg(1),
			pitchPhase = 0.2,
		}),
		-- the horn down, the weight thrown ahead
		charge = gait({
			stride = 0.45,
			maxRate = 3.6,
			bob = 0.032,
			sharp = 0.8,
			roll = deg(4.5),
			yaw = deg(3),
			yawLag = 0.25,
			pitch = deg(-6.5),
			pitchWave = deg(2),
			pitchPhase = 0.2,
			surge = 0.012,
		}),
	},
	start = 0.035,
	stop = { over = 0.03, wobble = deg(2) },
	turn = { omega = 7, bank = 0.03, bankMax = deg(4) },
	idle = { breath = 0.008, rate = 0.28, sway = deg(0.8), shift = 0.004, crouch = -0.01, look = deg(7) },
	stance = STANCE,
	calm = { dip = deg(-1) },
	-- (a blow hardly moves it)
	flinch = { push = 0.014, tilt = deg(4), drop = -0.02, squash = -0.02 },
	stun = { roll = deg(5), pitch = deg(3), hz = 0.6, drop = -0.05, twitch = deg(3) },
	basic = { "horn", "jaws" },
	abilities = {
		slam = "slam",
		boneNova = "slam",
		cleave = "heavy",
		heavyBlow = "heavy",
		crush = "crush",
		pounce = "pounce",
	},
	throw = "fling",
	death = { { name = "deathFlip", weight = 0.55 }, { name = "deathDrop", weight = 0.45 } },
	aggro = "alert",
	spawn = "spawn",
	summon = "summon",
	fidgets = { "chew", "covers", "groom" },
	fidgetEvery = { 3.5, 8 },
	rate = 0.04,
	lunge = { min = 0.1, max = 0.26 },
	flightPitch = { deg(14), deg(16) },
	footprint = 0.8,
	wigPivot = 0,
	actions = actions,
}

return Scarab
