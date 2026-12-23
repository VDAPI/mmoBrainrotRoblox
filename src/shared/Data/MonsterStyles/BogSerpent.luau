--!strict
-- The bog serpent's motion on its skeleton of 2026-12-23 (Data/RigidStyles; `a` in the game, `b` the other version for
-- rating). The ring it lies in stays flat on the ground in every state: the neck does the acting (cocks back in an S,
-- shoots out with the mouth open, rears tall to spit), the wave runs through the ring and the tail (Data/MonsterRigs/
-- bogSerpent), and in its death the neck loses its strength and falls over the ring onto the ground.
-- Keys: Data/RigidStyles' header; here nP is the neck's throw (+ forward and down; the jaw opens by a fifth of it),
-- hP the head against it, nY its turn, tC the ring drawing in (+) or slackening (-) with the tail.

type Pose = { [string]: number }

local function deg(d: number): number
	return math.rad(d)
end

local function key(seg: string, u: number, ease: string, pose: Pose): any
	return { seg = seg, u = u, ease = ease, pose = pose }
end

-- The neck thrown by `throw` degrees with the head level, plus `nose` degrees up (- down), over `more`. (The five neck
-- bones take 0.82 of the throw and the engine gives the head back a half: the rest is the head's own.)
local function neck(throw: number, nose: number, more: Pose?): Pose
	local out: Pose = if more then table.clone(more) else {}
	out.nP = deg(throw)
	out.hP = deg(0.32 * throw + nose)
	return out
end

local function gait(o: { [string]: any }): any
	local out: { [string]: any } = {
		stride = 1,
		bumps = 1,
		bob = 0,
		roll = 0,
		rollPhase = 0,
		rock = 0,
		yaw = 0,
		yawLag = 0,
		sway = 0,
		pitch = 0,
		pitchWave = 0,
		pitchBumps = 1,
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

-- A small gesture laid over the idle.
local function gesture(length: number, keys: { any }): any
	return { strike = 0.3, follow = length, recover = 0.45, additive = true, keys = keys }
end

local STANCE: Pose = neck(-16, 0)

-- The strike: the neck folds back into an S over the drawn-in ring, holds a beat, shoots out straight with the mouth
-- wide open (contact on the hit), hangs on the prey, drags back.
local function strike(o: { [string]: number }): any
	local back, out, side = o.back, o.out, o.side
	return {
		strike = o.strike,
		follow = 0.2,
		recover = 0.42,
		keys = {
			key("A", 0.6, "out", neck(-back * 0.92, 4, { z = 0.05, tC = deg(30), nY = deg(side), calmTail = 0.6 })),
			key("A", 1, "inout", neck(-back, 0, { z = 0.07, tC = deg(42), nY = deg(side), calmTail = 1 })),
			key("S", 1, "in", neck(out, o.nose, { z = 0, lunge = o.lunge, tC = -deg(24), calmTail = 1 })),
			key("F", 0.35, "out", neck(out * 1.04, o.nose - 6, { lunge = o.lunge, tC = -deg(20), calmTail = 1 })),
			key("F", 1, "inout", neck(out * 0.8, 2, { lunge = o.lunge * 0.85, tC = -deg(8), nY = -deg(side * 0.4) })),
			key("R", 0.55, "inout", neck(-back * 0.3, 0, { lunge = 0.2, tC = deg(12) })),
			key("R", 1, "inout", STANCE),
		},
	}
end

-- The spit (its pool of poison): it rises to its full height with the nose to the sky (the strike cocks low and back),
-- gulps the venom up in pumps, then whips the head down and forward.
local function spit(o: { [string]: number }): any
	local keys: { any } = {
		key("A", 0.28, "out", neck(44, 18, { tC = deg(24), calmTail = 0.5 })),
	}
	local n = o.pumps
	for i = 1, n do
		local u = 0.28 + 0.72 * i / n
		table.insert(keys, key("A", u - 0.36 / n, "inout", neck(24, 4 + 3 * i, { tC = deg(44), calmTail = 1 })))
		table.insert(keys, key("A", u, "inout", neck(44 + 4 * i, 22 + 6 * i, { tC = deg(24 + 6 * i), calmTail = 1 })))
	end
	for _, k in
		{
			key("S", 1, "in", neck(112, -26, { z = -0.02, lunge = o.lunge, tC = -deg(26), calmTail = 1 })),
			key("F", 0.3, "out", neck(118, -30, { z = 0.03, lunge = o.lunge, tC = -deg(20), shiver = deg(0.4) })),
			key("F", 0.75, "inout", neck(96, -12, { z = 0.02, lunge = o.lunge * 0.8, tC = -deg(10) })),
			key("F", 1, "inout", neck(40, 0, { lunge = o.lunge * 0.4 })),
			key("R", 1, "inout", STANCE),
		}
	do
		table.insert(keys, k)
	end
	return { strike = 0.15, follow = o.follow, recover = 0.5, keys = keys }
end

local function actions(o: { [string]: any }): { [string]: any }
	return {
		-- it notices: up from the coil, the mouth open, swaying, the ring tight
		alert = {
			strike = 0.12,
			follow = 0.35,
			recover = 0.35,
			keys = {
				key("A", 0.7, "out", neck(-34, 6, { tC = deg(30) })),
				key("A", 1, "inout", neck(-38, 8, { tC = deg(36) })),
				key("S", 1, "in", neck(52, 6, { tC = -deg(10) })),
				key("F", 0.5, "inout", neck(40, 4, { nY = deg(16) })),
				key("F", 1, "inout", neck(24, 2, { nY = -deg(14) })),
				key("R", 1, "inout", STANCE),
			},
		},
		strike = strike(o.strike),
		strikeLow = strike(o.strikeLow),
		spit = spit({ pumps = 2, lunge = 0, follow = 0.35 }),
		breath = spit({ pumps = 2, lunge = 0, follow = 0.5 }),
		spitShot = spit({ pumps = 1, lunge = 0, follow = 0.22 }),
		-- the Elite's heavy blow: wound far to one side, weaving, then the neck sweeps across low
		heavy = {
			strike = 0.17,
			follow = 0.26,
			recover = 0.6,
			tremble = deg(0.5),
			keys = {
				key("A", 0.25, "out", neck(-40, 4, { nY = deg(26), tC = deg(24) })),
				key("A", 0.5, "inout", neck(-46, 4, { nY = -deg(26), tC = deg(32) })),
				key("A", 0.75, "inout", neck(-52, 2, { nY = deg(38), tC = deg(40), calmTail = 0.6 })),
				key("A", 1, "inout", neck(-56, 0, { nY = deg(58), yaw = deg(8), tC = deg(48), calmTail = 1 })),
				key("S", 0.6, "in", neck(92, 0, { nY = deg(18), lunge = 0.7, tC = -deg(8), calmTail = 1 })),
				key("S", 1, "lin", neck(142, 0, { nY = -deg(22), lunge = 1, tC = -deg(26), calmTail = 1 })),
				key("F", 0.5, "out", neck(136, 0, { nY = -deg(52), yaw = -deg(8), lunge = 1, tC = -deg(20) })),
				key("F", 1, "inout", neck(100, 0, { nY = -deg(44), lunge = 0.8 })),
				key("R", 0.6, "inout", neck(-6, 0, { nY = -deg(8), lunge = 0.2, tC = deg(12) })),
				key("R", 1, "inout", STANCE),
			},
		},
		-- the Elite II crush: as tall as it gets over a ring drawn tight, then the whole neck slams onto the ground
		crush = {
			strike = 0.16,
			follow = 0.32,
			recover = 0.7,
			tremble = deg(0.8),
			keys = {
				key("A", 0.2, "out", neck(4, 20, { tC = deg(26), calmTail = 0.6 })),
				key("A", 0.45, "inout", neck(-14, 10, { tC = deg(46), calmTail = 1 })),
				key("A", 0.65, "inout", neck(0, 26, { tC = deg(38), calmTail = 1 })),
				key("A", 1, "inout", neck(-34, 16, { tC = deg(60), calmTail = 1 })),
				key("S", 1, "in", neck(204, 0, { lunge = 0.35, tC = -deg(34), calmTail = 1 })),
				key("F", 0.3, "out", neck(190, 5, { lunge = 0.35, tC = -deg(28), calmTail = 1 })),
				key("F", 0.6, "in", neck(204, 0, { lunge = 0.35, tC = -deg(24), calmTail = 1 })),
				key("F", 1, "inout", neck(196, 2, { lunge = 0.35, tC = -deg(16), calmTail = 1 })),
				key("R", 0.6, "inout", neck(20, 0, { lunge = 0.1, tC = deg(10) })),
				key("R", 1, "inout", STANCE),
			},
		},
		-- the leap: the ring winds up tight, the snake flies stretched forward, lands flat
		pounce = {
			strike = 0.4,
			follow = 0.3,
			recover = 0.5,
			flight = true,
			arc = 0.55,
			keys = {
				key("A", 0.35, "out", neck(-40, 0, { tC = deg(36), wig = deg(5) })),
				key("A", 0.65, "inout", neck(-48, 0, { tC = deg(48), wig = -deg(5), calmTail = 1 })),
				key("A", 1, "inout", neck(-56, 0, { tC = deg(58), calmTail = 1 })),
				key("S", 0, "lin", neck(-56, 0, { tC = deg(58), travel = 0, calmTail = 1 })),
				key("S", 0.25, "out", neck(70, 6, { tC = -deg(30), travel = 0.22, calmTail = 1 })),
				key("S", 1, "lin", neck(136, 6, { tC = -deg(20), travel = 1, calmTail = 1 })),
				key("F", 0.4, "out", neck(146, 4, { tC = -deg(34), travel = 1, calmTail = 1 })),
				key("F", 1, "inout", neck(70, 0, { travel = 1 })),
				key("R", 1, "inout", STANCE),
			},
		},
		-- a new one: the ring lies there, the neck rises out of it
		spawn = {
			strike = 0.25,
			follow = 0.4,
			recover = 0.3,
			keys = {
				key("A", 0, "lin", neck(150, -10, { alpha = 1, tC = deg(50), y = -0.12, calmTail = 1 })),
				key("A", 0.8, "out", neck(130, -6, { alpha = 0, tC = deg(40), y = -0.05, calmTail = 1 })),
				key("S", 1, "inout", neck(20, 8, { tC = deg(10) })),
				key("F", 0.5, "out", neck(-34, 6, { nY = deg(12) })),
				key("F", 1, "inout", neck(-14, 2, { nY = -deg(6) })),
				key("R", 1, "inout", STANCE),
			},
		},
		-- called by a boss: up out of the bog, head first
		summon = {
			strike = 0.25,
			follow = 0.4,
			recover = 0.3,
			keys = {
				key("A", 0, "lin", neck(20, 40, { sink = 1, tC = deg(50) })),
				key("S", 1, "out", neck(-10, 24, { sink = 0.05, tC = deg(30), shiver = deg(1) })),
				key("F", 0.5, "out", neck(44, 4, { tC = -deg(20) })),
				key("F", 1, "inout", neck(-10, 2, { nY = deg(8) })),
				key("R", 1, "inout", STANCE),
			},
		},
		-- idle: a look over either shoulder, the ring settling, the head lowered to taste the air
		look = gesture(1.3, {
			key("A", 1, "inout", neck(-10, 0, { nY = deg(34) })),
			key("S", 1, "inout", neck(-6, 3, { nY = deg(40) })),
			key("F", 0.45, "inout", neck(-8, 0, { nY = deg(36) })),
			key("F", 1, "inout", neck(0, 0, { nY = -deg(18) })),
			key("R", 1, "inout", {}),
		}),
		coil = gesture(1.1, {
			key("A", 1, "inout", neck(-14, 0, { tC = deg(36) })),
			key("S", 1, "inout", neck(-20, 0, { tC = deg(46) })),
			key("F", 0.6, "inout", neck(-8, 0, { tC = deg(20) })),
			key("F", 1, "inout", neck(0, 0, { tC = -deg(6) })),
			key("R", 1, "inout", {}),
		}),
		taste = gesture(1.2, {
			key("A", 1, "inout", neck(104, -8)),
			key("S", 1, "inout", neck(128, -12, { nY = deg(8) })),
			key("F", 0.4, "inout", neck(118, -4, { nY = -deg(10) })),
			key("F", 0.8, "inout", neck(128, -12, { nY = deg(6) })),
			key("F", 1, "inout", neck(100, -4)),
			key("R", 1, "inout", {}),
		}),
		-- the neck jerks up, stiffens, gives way and falls forward over the ring; the head strikes the ground, lifts
		-- once and rolls onto its cheek; the ring slackens. (A turn of a neck already thrown over is a roll about
		-- itself: the large nY lays the head on its side and spreads the bend over the last three bones.)
		deathFall = {
			strike = 0.14,
			follow = 0.62,
			recover = 0.7,
			hold = true,
			sided = true,
			keys = {
				key("S", 1, "out", neck(-44, 20, { tC = deg(40), calmTail = 0.4 })),
				key("F", 0.22, "inout", neck(-30, 14, { nY = deg(10), tC = deg(34), calmTail = 0.6 })),
				key("F", 0.45, "in", neck(50, -14, { nY = deg(14), tC = deg(10), calmTail = 0.8 })),
				key("F", 1, "in", neck(212, 2, { nY = deg(34), tC = -deg(24), calmTail = 1 })),
				key("R", 0.2, "out", neck(198, 8, { nY = deg(48), tC = -deg(26), calmTail = 1 })),
				key("R", 0.42, "in", neck(216, 8, { nY = deg(72), tC = -deg(28), calmTail = 1 })),
				key("R", 1, "inout", neck(224, 18, { nY = deg(100), tC = -deg(32), calmTail = 1 })),
			},
		},
		-- the throes: the neck lashes from side to side, each time lower, and drops aslant over the ring
		deathWrithe = {
			strike = 0.14,
			follow = 0.85,
			recover = 0.45,
			hold = true,
			sided = true,
			keys = {
				key("S", 1, "out", neck(-50, 16, { nY = -deg(20), tC = deg(48) })),
				key("F", 0.22, "inout", neck(46, 8, { nY = deg(44), tC = -deg(20), wig = deg(5) })),
				key("F", 0.42, "inout", neck(-26, 10, { nY = -deg(42), tC = deg(40), wig = -deg(4) })),
				key("F", 0.62, "inout", neck(30, 4, { nY = deg(26), tC = deg(4), calmTail = 0.5 })),
				key("F", 1, "in", neck(210, 3, { nY = -deg(62), tC = -deg(24), calmTail = 1 })),
				key("R", 0.25, "out", neck(198, 10, { nY = -deg(74), tC = -deg(26), calmTail = 1 })),
				key("R", 0.5, "in", neck(214, 6, { nY = -deg(82), tC = -deg(30), calmTail = 1 })),
				key("R", 1, "inout", neck(218, 10, { nY = -deg(90), tC = -deg(32), calmTail = 1 })),
			},
		},
	}
end

local A: { [string]: any } = {
	fly = false,
	order = { "rush", "slither" }, -- (`stalk` belongs to the first gait; the server names the gait: `gaitOf`)
	thresholds = { 99 },
	band = 0.6,
	gaitOf = { walk = "slither", trot = "slither", run = "rush" },
	gaits = {
		-- the ring glides flat; the body sways a little against the neck and pushes on in slow pulses
		slither = gait({ stride = 3, yaw = deg(5), sway = 0.02, surge = 0.025 }),
		rush = gait({ stride = 3.4, yaw = deg(7), sway = 0.03, surge = 0.035 }),
	},
	start = 0,
	stop = { over = 0.03, wobble = 0 },
	turn = { omega = 9, bank = 0, bankMax = 0 },
	idle = { breath = 0, rate = 0.28, sway = 0, shift = 0, crouch = 0, look = deg(8) },
	stance = STANCE,
	calm = {},
	stalk = neck(46, 0), -- chasing it leans out over the ring
	flinch = { push = 0.05, tilt = deg(3), drop = 0, squash = 0, nP = deg(30) },
	stun = { roll = deg(1.5), pitch = deg(1.5), hz = 0.8, drop = 0, twitch = deg(8), nP = deg(58) },
	basic = { "strike", "strikeLow" },
	abilities = {
		poisonPool = "spit",
		frostBreath = "breath",
		heavyBlow = "heavy",
		crush = "crush",
		pounce = "pounce",
	},
	throw = "spitShot",
	death = { { name = "deathWrithe", weight = 0.4 }, { name = "deathFall", weight = 0.6 } },
	aggro = "alert",
	spawn = "spawn",
	summon = "summon",
	fidgets = { "look", "coil", "taste" },
	fidgetEvery = { 3, 7 },
	rate = 0.05,
	lunge = { min = 0.1, max = 0.45 },
	flightPitch = { deg(12), deg(12) },
	footprint = 0.8,
	wigPivot = -0.15,
	bones = {
		stride = 3.2,
		idleHz = 0.16,
		idle = deg(2.2),
		move = deg(15),
		coil = 1,
		lag = 0.2,
		sway = deg(16),
		swayHz = 0.32,
		body = 1,
	},
}
A.actions = actions({
	strike = { strike = 0.12, back = 62, out = 146, side = 8, lunge = 1, nose = 4 },
	strikeLow = { strike = 0.12, back = 48, out = 168, side = -26, lunge = 1, nose = 8 },
})

-- b: the cobra. It keeps its neck high and swaying, chases upright, strikes from above to the side, then low and
-- straight; it dies thrashing.
local B: { [string]: any } = table.clone(A)
B.stalk = neck(-22, 0)
B.death = { { name = "deathFall", weight = 0.3 }, { name = "deathWrithe", weight = 0.7 } }
B.gaits = {
	slither = A.gaits.slither,
	rush = gait({ stride = 2.4, yaw = deg(12), sway = 0.06, surge = 0.02 }),
}
B.bones = table.clone(A.bones)
B.bones.move = deg(16)
B.bones.stride = 2.4
B.bones.sway = deg(24)
B.bones.swayHz = 0.55
B.actions = actions({
	strike = { strike = 0.14, back = 40, out = 118, side = 44, lunge = 1, nose = -22 },
	-- (the second one low and straight, along the ground)
	strikeLow = { strike = 0.12, back = 58, out = 172, side = 0, lunge = 1, nose = 4 },
})

return { a = A, b = B }
