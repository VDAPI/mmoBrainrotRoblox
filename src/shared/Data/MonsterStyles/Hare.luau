--!strict
-- The hare's motion (Data/QuadStyles; `a` in the game, `b` the other version for rating), 2026-12-23. It hops: the
-- hind feet always push and land together, the fore feet one just after the other. The roles of its bones are in
-- Data/MonsterRigs/rabbit: `tP1` pitches the rump, `tP2` / `tP3` the ears' middle joints (< 0 back), the trunk's
-- controls its scut and ear tips. Distances in leg lengths (the sitting hip's height, 0.75 of the model's studs).

local MotionTimeline = require("../../Logic/MotionTimeline")

type Pose = { [string]: number }
type Action = MotionTimeline.Action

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

-- Every foot on its spot, flat.
local FEET: Pose = { FLk = 1, FRk = 1, HLk = 1, HRk = 1, FLl = 1, FRl = 1, HLl = 1, HRl = 1 }

-- The fighting stance: gathered low, the ears laid half back.
local STANCE: Pose = merge(FEET, {
	by = -0.06,
	bpitch = deg(-3),
	npitch = deg(8),
	hpitch = deg(-3),
	earL = deg(50),
	earR = deg(55),
})

-- A pose with the feet at places: `f` / `h` = { up, back } of both fore / hind feet from their rest, moved with the
-- body's own `dz` (+ back); `fl`, `hl` the left foot when it differs; `heel` 0..1 how flat the hind feet are.
type Spots = {
	dz: number?,
	f: { number }?,
	fl: { number }?,
	h: { number }?,
	hl: { number }?,
	heel: number?,
	paw: number?,
}
local function at(spots: Spots, over: Pose): Pose
	local dz = spots.dz or 0
	local f, h = spots.f or { 0, 0 }, spots.h or { 0, 0 }
	local fl, hl = spots.fl or f, spots.hl or h
	local heel, paw = spots.heel or 1, spots.paw or 1
	-- the engine levels a foot against its own leg only: the body's turn over it is taken back here
	local pitch, flex = over.bpitch or STANCE.bpitch, over.sflex or 0
	local under = pitch + 0.55 * flex - (over.tP1 or 0)
	return merge(STANCE, {
		-- (nose up it sits back about its rump, so the scut stays off the ground)
		bpy = 0.2,
		bpz = if (over.bpitch or 0) > 0 then 0.9 else 0,
		bz = dz,
		FRy = f[1],
		FRz = f[2] + dz,
		FLy = fl[1],
		FLz = fl[2] + dz,
		HRy = h[1],
		HRz = h[2] + dz,
		HLy = hl[1],
		HLz = hl[2] + dz,
		HLl = heel,
		HRl = heel,
		FLl = paw,
		FRl = paw,
		HLp = under * heel,
		HRp = under * heel,
		FLp = (pitch - 0.45 * flex) * paw,
		FRp = (pitch - 0.45 * flex) * paw,
		kP1 = -1.1 * math.max(under, 0), -- the scut kept up off the ground
	}, over)
end

local function ears(back: number, tips: number?): Pose
	local t = tips or back * 0.5
	return { earL = back, earR = back * 1.08, tP2 = -t, tP3 = -t * 0.9, kS2 = 0, kS3 = 0 }
end

---------------------------------------------------------------- the gaits

local GAIT = {
	foldStance = 0,
	foldFront = deg(20),
	foldHind = deg(5),
	pawFront = deg(35),
	pawHind = 0,
	roll = 0,
	spineYaw = 0,
	tailSway = 0,
	plant = true,
	level = 1,
}
local function gait(over: { [string]: any }): any
	local out: { [string]: any } = table.clone(GAIT) :: any
	for k, v in over do
		out[k] = v
	end
	return out
end

-- The easy hop: fore feet set down one after the other, the hind feet brought up together under a raised rump, a
-- moment low on them before the next.
local LOPE = gait({
	foot = { HL = 0.82, HR = 0.80, FL = 0.32, FR = 0.38 },
	duty = 0.36,
	dutyFront = 0.32,
	k = 3.6,
	lift = 0.34,
	liftFront = 0.24,
	bob = 0.08,
	drop = -0.1,
	stoop = deg(12),
	pitch = 0,
	flex = 0,
	neck = deg(-2),
	nod = deg(3),
	nodAt = 0.12,
	tail = 0,
	tailWave = deg(15),
	tailLag = 1.35,
})
-- Going home: the same hop, longer and lower.
local TROT = gait({
	foot = { HL = 0.86, HR = 0.84, FL = 0.42, FR = 0.49 },
	duty = 0.27,
	dutyFront = 0.24,
	k = 5.8,
	lift = 0.4,
	liftFront = 0.32,
	bob = 0.13,
	drop = -0.16,
	stoop = deg(18),
	pitch = 0,
	flex = 0,
	neck = deg(2),
	nod = deg(3),
	nodAt = 0.12,
	tail = deg(-45),
	tailWave = deg(18),
	tailLag = 1.35,
})
-- The bound: off both hind feet into a long flight stretched out flat, down on the fore feet, the back curls and the
-- hind feet come through past them. The body is lowest at phase 0.9 (bob < 0) and stretched at 0.4 (flex).
local BOUND = gait({
	foot = { HL = 0.88, HR = 0.86, FL = 0.43, FR = 0.50 },
	duty = 0.2,
	dutyFront = 0.2,
	k = 8.4,
	lift = 0.36,
	level = 0.35,
	liftFront = 0.5,
	bob = -0.26,
	drop = -0.5,
	pitch = deg(9),
	stoop = deg(26),
	flex = deg(30),
	neck = deg(6),
	headLevel = 0.75,
	tail = deg(-75),
	tailWave = deg(7),
	tailLag = 0.95,
})

---------------------------------------------------------------- the actions

local REST = at({}, { by = 0 })

-- Up on the haunches: the body turned nose up about the hind feet, the fore paws hanging at the chest.
local function upright(pitch: number, over: Pose): Pose
	return merge(STANCE, {
		by = 0.04,
		bpitch = pitch,
		bpy = 0.95,
		bpz = 0.7,
		FLk = 0,
		FRk = 0,
		FLl = 0,
		FRl = 0,
		FLu = deg(-18) - pitch * 0.5,
		FRu = deg(-12) - pitch * 0.5,
		HLp = pitch,
		HRp = pitch,
		kP1 = -0.7 * pitch,
		FLf = deg(52),
		FRf = deg(60),
		FLp = deg(45),
		FRp = deg(50),
		npitch = pitch * 0.55,
		hpitch = pitch * 0.3,
		earL = deg(-10),
		earR = deg(-12),
	}, over)
end

-- The blow (W 0.55): it gathers onto its haunches, springs, and drums both fore paws down on the target.
local BITE: Action = {
	strike = 0.24,
	follow = 0.16,
	recover = 0.42,
	legs = true,
	full = true,
	tremble = deg(1.2),
	keys = {
		{
			seg = "A",
			u = 0.65,
			ease = "out",
			pose = at(
				{ dz = 0.3, f = { 0, -0.3 }, h = { 0, -0.3 } },
				merge(ears(deg(55)), {
					by = -0.12,
					bpitch = deg(6),
					sflex = deg(18),
					npitch = deg(18),
					hpitch = deg(-8),
				})
			),
		},
		{
			seg = "A",
			u = 1,
			ease = "inout",
			pose = at(
				{ dz = 0.42, f = { 0.5, -0.35 }, fl = { 0.7, -0.25 }, h = { 0, -0.42 }, paw = 0.3 },
				merge(ears(deg(66)), {
					by = -0.12,
					bpitch = deg(20),
					sflex = deg(22),
					npitch = deg(24),
					hpitch = deg(-2),
				})
			),
		},
		{
			seg = "S",
			u = 0.3,
			ease = "out",
			pose = at(
				{ dz = -0.5, f = { 0.9, -0.7 }, fl = { 1.05, -0.6 }, h = { 0.02, 0.5 }, heel = 0, paw = 0 },
				merge(ears(deg(75)), {
					by = 0.45,
					bpitch = deg(30),
					sflex = deg(-22),
					npitch = deg(12),
					hpitch = deg(4),
				})
			),
		},
		{
			seg = "S",
			u = 0.68,
			ease = "lin",
			pose = at(
				{ dz = -1.5, f = { 1.3, -0.85 }, fl = { 1.5, -0.75 }, h = { 0.55, 0.75 }, heel = 0, paw = 0 },
				merge(ears(deg(60)), {
					by = 0.8,
					bpitch = deg(26),
					sflex = deg(-16),
					npitch = deg(20),
					hpitch = deg(8),
				})
			),
		},
		{
			seg = "S",
			u = 1,
			ease = "in",
			pose = at(
				{ dz = -2.1, f = { 0.35, -0.75 }, fl = { 0.45, -0.7 }, h = { 0.45, 0.1 }, heel = 0.3, paw = 0.4 },
				merge(ears(deg(10), deg(-12)), {
					by = 0.32,
					bpitch = deg(-14),
					sflex = deg(20),
					npitch = deg(22),
					hpitch = deg(6),
				})
			),
		},
		{
			seg = "F",
			u = 0.5,
			ease = "out",
			pose = at(
				{ dz = -2.2, f = { 0, -0.35 }, h = { 0, -0.3 } },
				merge(ears(deg(-5), deg(-20)), {
					by = -0.12,
					bpitch = deg(-9),
					sflex = deg(26),
					npitch = deg(12),
				})
			),
		},
		{
			seg = "F",
			u = 1,
			ease = "inout",
			pose = at(
				{ dz = -2.2, f = { 0, -0.35 }, h = { 0, -0.3 } },
				merge(ears(deg(25)), {
					by = -0.13,
					bpitch = deg(-2),
					sflex = deg(18),
					npitch = deg(10),
				})
			),
		},
		{
			seg = "R",
			u = 0.4,
			ease = "lin",
			pose = at(
				{ dz = -1.0, f = { 0.4, -0.3 }, h = { 0.3, -0.35 }, heel = 0.5, paw = 0.3 },
				merge(ears(deg(5), deg(-10)), {
					by = 0.25,
					bpitch = deg(8),
					sflex = deg(6),
				})
			),
		},
		{
			seg = "R",
			u = 0.72,
			ease = "out",
			pose = at({}, merge(ears(deg(45)), { by = -0.18, bpitch = deg(-4), sflex = deg(8) })),
		},
		{ seg = "R", u = 1, ease = "inout", pose = STANCE },
	},
}

-- The second blow: it rocks back, jumps and throws both long hind feet at the target, the body leaning away.
local KICK: Action = {
	strike = 0.24,
	follow = 0.14,
	recover = 0.46,
	legs = true,
	full = true,
	keys = {
		{
			seg = "A",
			u = 0.55,
			ease = "out",
			pose = at(
				{ dz = -0.2, f = { 0, 0.2 }, h = { 0, 0.2 } },
				merge(ears(deg(20)), {
					by = -0.24,
					bpitch = deg(-12),
					sflex = deg(12),
					npitch = deg(-6),
				})
			),
		},
		{
			seg = "A",
			u = 1,
			ease = "inout",
			pose = at(
				{ dz = 0.1, f = { 0.25, -0.3 }, h = { 0, -0.1 }, paw = 0.3 },
				merge(ears(deg(48)), {
					by = -0.2,
					bpitch = deg(12),
					sflex = deg(20),
					npitch = deg(14),
				})
			),
		},
		{
			seg = "S",
			u = 0.45,
			ease = "out",
			pose = at(
				{ dz = -0.7, f = { 1.3, 0.1 }, h = { 0.7, 0.1 }, heel = 0, paw = 0 },
				merge(ears(deg(65)), {
					by = 0.75,
					bpitch = deg(38),
					sflex = deg(26),
					npitch = deg(26),
					hpitch = deg(6),
				})
			),
		},
		{
			seg = "S",
			u = 1,
			ease = "in",
			pose = at(
				{ dz = -1.5, f = { 1.5, 0.35 }, h = { 1.0, -2.2 }, heel = 0, paw = 0 },
				merge(ears(deg(5), deg(-15)), {
					by = 0.62,
					bpitch = deg(56),
					sflex = deg(-4),
					npitch = deg(40),
					hpitch = deg(10),
					HLp = deg(-18),
					HRp = deg(-18),
					tP1 = deg(-12),
				})
			),
		},
		{
			seg = "F",
			u = 0.6,
			ease = "out",
			pose = at(
				{ dz = -1.3, f = { 1.2, 0.2 }, h = { 0.75, -1.2 }, heel = 0, paw = 0 },
				merge(ears(deg(-8), deg(-20)), {
					by = 0.62,
					bpitch = deg(42),
					sflex = deg(6),
					npitch = deg(30),
					hpitch = deg(8),
				})
			),
		},
		{
			seg = "F",
			u = 1,
			ease = "in",
			pose = at(
				{ dz = -0.9, f = { 0.75, -0.1 }, h = { 0, -0.2 }, heel = 0.8, paw = 0 },
				merge(ears(deg(20)), {
					by = 0.05,
					bpitch = deg(22),
					sflex = deg(14),
					npitch = deg(18),
				})
			),
		},
		{
			seg = "R",
			u = 0.3,
			ease = "out",
			pose = at(
				{ dz = -0.85, f = { 0, -0.2 }, h = { 0, -0.2 } },
				merge(ears(deg(50)), {
					by = -0.24,
					bpitch = deg(-4),
					sflex = deg(16),
				})
			),
		},
		{
			seg = "R",
			u = 0.62,
			ease = "lin",
			pose = at(
				{ dz = -0.4, f = { 0.3, -0.1 }, h = { 0.25, -0.1 }, heel = 0.5, paw = 0.3 },
				merge(ears(deg(8)), {
					by = 0.18,
					bpitch = deg(5),
				})
			),
		},
		{
			seg = "R",
			u = 0.82,
			ease = "out",
			pose = at({}, merge(ears(deg(45)), { by = -0.15, bpitch = deg(-3), sflex = deg(6) })),
		},
		{ seg = "R", u = 1, ease = "inout", pose = STANCE },
	},
}

-- It has seen a foe: bolt upright, the ears up, then a hind foot drums the ground (the hit).
local function drum(up: number): Pose
	return at(
		{ h = { up, 0 }, hl = { 0, 0 }, heel = 1 },
		merge(ears(deg(-12), deg(-6)), {
			by = 0.04,
			bpitch = deg(16),
			bpy = 0.6,
			bpz = 0.7,
			npitch = deg(8),
			hpitch = deg(4),
		})
	)
end
local ALERT: Action = {
	strike = 0.1,
	follow = 0.22,
	recover = 0.4,
	legs = true,
	full = true,
	keys = {
		{ seg = "A", u = 0.5, ease = "out", pose = drum(0) },
		{ seg = "A", u = 1, ease = "out", pose = drum(0.5) },
		{ seg = "S", u = 1, ease = "in", pose = drum(0) },
		{ seg = "F", u = 0.5, ease = "out", pose = drum(0.42) },
		{ seg = "F", u = 1, ease = "in", pose = drum(0) },
		{ seg = "R", u = 1, ease = "inout", pose = STANCE },
	},
}

-- It appears: flat in its form, then one hop on the spot and a shake of the ears.
local SPAWN: Action = {
	strike = 0.2,
	follow = 0.2,
	recover = 0.4,
	legs = true,
	full = true,
	keys = {
		{
			seg = "A",
			u = 0,
			ease = "lin",
			pose = at({}, merge(ears(deg(75), deg(20)), { by = -0.24, npitch = deg(24), hpitch = deg(-12) })),
		},
		{
			seg = "A",
			u = 1,
			ease = "inout",
			pose = at({}, merge(ears(deg(60)), { by = -0.2, bpitch = deg(-2), npitch = deg(16), hpitch = deg(-10) })),
		},
		{
			seg = "S",
			u = 1,
			ease = "out",
			pose = at(
				{ f = { 0.6, -0.1 }, h = { 0.45, 0.2 }, heel = 0.2, paw = 0.2 },
				merge(ears(deg(40)), {
					by = 0.6,
					bpitch = deg(10),
					sflex = deg(-10),
				})
			),
		},
		{
			seg = "F",
			u = 1,
			ease = "in",
			pose = at({}, merge(ears(deg(-12), deg(-20)), { by = -0.12, bpitch = deg(-5), sflex = deg(10) })),
		},
		{ seg = "R", u = 0.4, ease = "out", pose = at({}, merge(ears(deg(40)), { by = -0.14, hroll = deg(14) })) },
		{ seg = "R", u = 0.7, ease = "inout", pose = at({}, merge(ears(deg(0)), { hroll = deg(-10) })) },
		{ seg = "R", u = 1, ease = "inout", pose = STANCE },
	},
}

---------------------------------------------------------------- the deaths

-- On its side: `m` 1 falls to its left, -1 to its right. The feet are let go, the ears drop to the ground.
local function side(m: number, over: Pose): Pose
	local out: Pose = {
		by = if m > 0 then 0.65 else 0.62,
		broll = deg(84) * m,
		bpitch = deg(-8), -- the slimmer front end down to the ground too
		byaw = deg(-8) * m,
		npitch = deg(-14),
		nyaw = deg(24) * m,
		hyaw = deg(14) * m,
		hpitch = deg(-6),
		hroll = deg(6) * m,
		FLu = deg(6),
		FRu = deg(16),
		FLf = deg(10),
		FRf = deg(22),
		FLp = deg(20),
		FRp = deg(25),
		HLu = deg(-30),
		HRu = deg(-20),
		HLf = deg(-14),
		HRf = deg(-10),
		HLp = deg(15),
		HRp = deg(15),
		-- the lower legs turned in along the ground, the upper ones sinking onto them; the upper ear flops over
		HLo = deg(if m > 0 then -14 else -30),
		HRo = deg(if m > 0 then -30 else -14),
		FLo = deg(if m > 0 then -8 else -26),
		FRo = deg(if m > 0 then -26 else -8),
		earL = deg(if m > 0 then 48 else 82),
		earR = deg(if m > 0 then 82 else 48),
		tY2 = deg(if m > 0 then 0 else 62),
		tY3 = deg(if m > 0 then -62 else 0),
		kS2 = deg(if m > 0 then 0 else 30),
		kS3 = deg(if m > 0 then -30 else 0),
		tP2 = deg(-10),
		tP3 = deg(-10),
	}
	for k, v in over do
		out[k] = v
	end
	return out
end
local function deathSide(m: number): Action
	return {
		strike = 0.12,
		follow = 0.55,
		recover = 0.75,
		legs = true,
		full = true,
		hold = true,
		keys = {
			{
				seg = "S",
				u = 1,
				ease = "out",
				pose = at(
					{ dz = 0.15, f = { 0, -0.15 }, h = { 0, -0.15 } },
					merge(ears(deg(10), deg(-15)), {
						by = 0.05,
						bpitch = deg(12),
						hpitch = deg(-16),
					})
				),
			},
			{
				seg = "F",
				u = 0.45,
				ease = "inout",
				pose = at(
					{ dz = 0.2, f = { 0, -0.3 }, h = { 0, -0.2 } },
					merge(ears(deg(45)), {
						by = -0.3,
						bpitch = deg(-4),
						broll = deg(16) * m,
						npitch = deg(26),
						hpitch = deg(8),
						hroll = deg(12) * m,
					})
				),
			},
			{
				seg = "F",
				u = 0.74,
				ease = "in",
				pose = side(m, {
					by = 0.72,
					broll = deg(50) * m,
					nyaw = 0,
					HLf = deg(8),
					HRf = deg(8),
					tY2 = 0,
					tY3 = 0,
					kS2 = 0,
					kS3 = 0,
				}),
			},
			{
				seg = "F",
				u = 1,
				ease = "lin",
				pose = side(m, { HLf = deg(4), HRf = deg(8), earL = deg(20), earR = deg(20), tY2 = 0, tY3 = 0 }),
			},
			{ seg = "R", u = 0.18, ease = "out", pose = side(m, { broll = deg(77) * m, nyaw = deg(8) * m, hyaw = 0 }) },
			{ seg = "R", u = 0.36, ease = "in", pose = side(m, {}) },
			-- a last slow kick of the hind feet
			{ seg = "R", u = 0.6, ease = "inout", pose = side(m, { HLf = deg(-20), HRf = deg(-18), HRu = deg(-32) }) },
			{ seg = "R", u = 1, ease = "inout", pose = side(m, {}) },
		},
	}
end

---------------------------------------------------------------- the fidgets

-- Sits up on its haunches and looks round, the nose twitching.
local SIT_UP: Action = {
	strike = 0.45,
	follow = 1.9,
	recover = 0.55,
	legs = true,
	full = true,
	keys = {
		{
			seg = "A",
			u = 1,
			ease = "inout",
			pose = at({}, merge(ears(deg(25)), { by = -0.08, bpitch = deg(-4), npitch = deg(10) })),
		},
		{ seg = "S", u = 1, ease = "out", pose = upright(deg(38), {}) },
		{ seg = "F", u = 0.2, ease = "inout", pose = upright(deg(36), { hyaw = deg(4) }) },
		{
			seg = "F",
			u = 0.35,
			ease = "inout",
			pose = upright(deg(37), { hyaw = deg(32), nyaw = deg(12), earR = deg(12) }),
		},
		{
			seg = "F",
			u = 0.6,
			ease = "inout",
			pose = upright(deg(36), { hyaw = deg(34), nyaw = deg(12), hpitch = deg(16) }),
		},
		{
			seg = "F",
			u = 0.75,
			ease = "inout",
			pose = upright(deg(37), { hyaw = deg(-26), nyaw = deg(-10), earL = deg(14) }),
		},
		{ seg = "F", u = 1, ease = "inout", pose = upright(deg(36), { hyaw = deg(-24), nyaw = deg(-10) }) },
		{ seg = "R", u = 0.7, ease = "inout", pose = at({}, merge(ears(deg(18)), { by = -0.08, sflex = deg(6) })) },
		{ seg = "R", u = 1, ease = "inout", pose = REST },
	},
}

-- Bends down and nibbles: small quick nods.
local function nibble(d: number): Pose
	return at(
		{},
		merge(ears(deg(14), 0), {
			by = -0.12,
			bpitch = deg(-16),
			bpy = 0.3,
			bpz = 0.4,
			sflex = deg(8),
			npitch = deg(50) + d,
			hpitch = deg(16) + d,
		})
	)
end
local NIBBLE: Action = {
	strike = 0.3,
	follow = 1.7,
	recover = 0.5,
	legs = true,
	full = true,
	keys = {
		{ seg = "S", u = 1, ease = "inout", pose = nibble(0) },
		{ seg = "F", u = 0.12, ease = "inout", pose = nibble(deg(-5)) },
		{ seg = "F", u = 0.22, ease = "inout", pose = nibble(0) },
		{ seg = "F", u = 0.32, ease = "inout", pose = nibble(deg(-5)) },
		{ seg = "F", u = 0.42, ease = "inout", pose = nibble(0) },
		{ seg = "F", u = 0.7, ease = "inout", pose = nibble(deg(-9)) },
		{ seg = "F", u = 0.8, ease = "inout", pose = nibble(0) },
		{ seg = "F", u = 0.9, ease = "inout", pose = nibble(deg(-5)) },
		{ seg = "F", u = 1, ease = "inout", pose = nibble(0) },
		{ seg = "R", u = 1, ease = "inout", pose = REST },
	},
}

-- One ear turns to a sound, then the other, the head after it.
local LISTEN: Action = {
	strike = 0.18,
	follow = 1.1,
	recover = 0.4,
	keys = {
		{
			seg = "S",
			u = 1,
			ease = "out",
			pose = { earL = deg(-12), earR = deg(26), tP3 = deg(-14), hyaw = deg(-6), hroll = deg(-6) },
		},
		{
			seg = "F",
			u = 0.35,
			ease = "inout",
			pose = { earL = deg(-10), earR = deg(22), hyaw = deg(-22), hroll = deg(-10) },
		},
		{
			seg = "F",
			u = 0.5,
			ease = "out",
			pose = { earL = deg(24), tP2 = deg(-14), earR = deg(-10), hyaw = deg(-18), hroll = deg(4) },
		},
		{
			seg = "F",
			u = 1,
			ease = "inout",
			pose = { earL = deg(18), earR = deg(-10), hyaw = deg(20), hroll = deg(8) },
		},
		{ seg = "R", u = 1, ease = "inout", pose = {} },
	},
}

---------------------------------------------------------------- the styles

local A = {
	gaits = { walk = LOPE, trot = TROT, gallop = BOUND },
	thresholds = { trot = 12, gallop = 19 },
	stance = STANCE,
	calm = { npitch = deg(4) },
	idle = { tail = 0 },
	ground = FEET,
	tailBones = 3,
	trunk = { hz = 2.6, damp = 0.28, gain = 0.9, arm = 0.8, height = 0.6 },
	earFlap = { every = 7.3, amp = deg(16) },
	basic = { "bite", "kick" },
	abilities = {},
	throw = nil,
	death = { "deathL", "deathR" },
	aggro = "alert",
	spawn = "spawn",
	fidgets = { "sitUp", "nibble", "listen", "nibble" },
	fidgetEvery = { 3.5, 8 },
	rate = 0.05,
	flinch = {
		front = merge(
			ears(deg(35)),
			{ bz = 0.22, bpitch = deg(12), bpy = 0.2, bpz = 0.9, sflex = deg(10), hpitch = deg(-12), kP1 = deg(-22) }
		),
		back = merge(ears(deg(-10)), { bz = -0.16, by = -0.1, bpitch = deg(-9), sflex = deg(12) }),
		left = merge(ears(deg(25)), { broll = deg(-10), bx = 0.14, syaw = deg(-10), hyaw = deg(16) }),
		right = merge(ears(deg(25)), { broll = deg(10), bx = -0.14, syaw = deg(10), hyaw = deg(-16) }),
	},
	actions = {
		bite = BITE,
		kick = KICK,
		alert = ALERT,
		spawn = SPAWN,
		deathL = deathSide(1),
		deathR = deathSide(-1),
		sitUp = SIT_UP,
		nibble = NIBBLE,
		listen = LISTEN,
	},
}

-- `b`: a springy hare. It bounces along in high arcs with its ears up, boxes standing on its hind feet, and dies
-- running: a last short leap, flat on its belly, stretched out.
local SPRING = gait({
	foot = { HL = 0.87, HR = 0.86, FL = 0.52, FR = 0.54 },
	duty = 0.22,
	dutyFront = 0.18,
	k = 7,
	lift = 0.62,
	liftFront = 0.62,
	level = 0.35,
	bob = -0.46,
	drop = -0.62,
	pitch = deg(17),
	stoop = deg(14),
	flex = deg(26),
	neck = deg(2),
	headLevel = 0.9,
	tail = deg(-24),
	tailWave = deg(14),
	tailLag = 0.95,
})

-- Boxing: up on the hind feet, the left paw jabs, the right one lands the blow, and back down.
local function boxer(dz: number, left: { number }, right: { number }, over: Pose): Pose
	return at(
		{ dz = dz, h = { 0, 0 }, fl = left, f = right, paw = 0 },
		merge(ears(deg(-6), 0), {
			by = 0.06,
			bpitch = deg(42),
			bpy = 0.95,
			bpz = 0.7,
			npitch = deg(28),
			hpitch = deg(8),
		}, over)
	)
end
local BOX: Action = {
	strike = 0.1,
	follow = 0.18,
	recover = 0.42,
	legs = true,
	full = true,
	keys = {
		{
			seg = "A",
			u = 0.3,
			ease = "out",
			pose = at({}, merge(ears(deg(40)), { by = -0.16, bpitch = deg(-8), sflex = deg(12) })),
		},
		{ seg = "A", u = 0.62, ease = "out", pose = boxer(-0.3, { 1.75, 0.35 }, { 1.6, 0.4 }, {}) },
		{
			seg = "A",
			u = 0.78,
			ease = "in",
			pose = boxer(-0.6, { 1.85, -0.55 }, { 1.85, 0.6 }, { bpitch = deg(34), syaw = deg(-14), hyaw = deg(8) }),
		},
		{
			seg = "A",
			u = 1,
			ease = "inout",
			pose = boxer(-0.6, { 1.8, 0.2 }, { 2.05, 0.65 }, { bpitch = deg(44), syaw = deg(-16), hyaw = deg(8) }),
		},
		{
			seg = "S",
			u = 1,
			ease = "in",
			pose = boxer(-1.1, { 1.6, 0.35 }, { 1.5, -0.8 }, {
				bpitch = deg(22),
				syaw = deg(18),
				hyaw = deg(-10),
				npitch = deg(24),
				earL = deg(18),
				earR = deg(18),
			}),
		},
		{
			seg = "F",
			u = 1,
			ease = "out",
			pose = boxer(-1.1, { 1.2, 0.1 }, { 0.9, -0.6 }, { bpitch = deg(16), syaw = deg(14), npitch = deg(18) }),
		},
		{
			seg = "R",
			u = 0.35,
			ease = "in",
			pose = at({ dz = -1 }, merge(ears(deg(30)), { by = -0.14, bpitch = deg(-6), sflex = deg(12) })),
		},
		{
			seg = "R",
			u = 0.62,
			ease = "lin",
			pose = at(
				{ dz = -0.5, f = { 0.3, 0 }, h = { 0.25, -0.1 }, heel = 0.5, paw = 0.3 },
				merge(ears(deg(8)), {
					by = 0.18,
					bpitch = deg(5),
				})
			),
		},
		{ seg = "R", u = 0.82, ease = "out", pose = at({}, merge(ears(deg(45)), { by = -0.14 })) },
		{ seg = "R", u = 1, ease = "inout", pose = STANCE },
	},
}

local function flat(over: Pose): Pose
	return at(
		{ dz = -1.3, f = { 0.02, -0.55 }, fl = { 0.02, -0.35 }, h = { 0.1, 2.2 }, hl = { 0.1, 2.0 }, heel = 0, paw = 0 },
		merge({
			by = -0.42,
			bpitch = deg(-27),
			HLp = deg(75),
			HRp = deg(80),
			sflex = deg(-12),
			npitch = deg(8),
			hpitch = deg(-4),
			hroll = deg(16),
			earL = deg(70),
			earR = deg(45),
			tP2 = deg(-26),
			tP3 = deg(-16),
		}, over)
	)
end
local DEATH_FLAT: Action = {
	strike = 0.12,
	follow = 0.6,
	recover = 0.6,
	legs = true,
	full = true,
	hold = true,
	keys = {
		{
			seg = "S",
			u = 1,
			ease = "out",
			pose = at({}, merge(ears(deg(60)), { by = -0.16, bpitch = deg(-6), sflex = deg(16) })),
		},
		{
			seg = "F",
			u = 0.4,
			ease = "out",
			pose = at(
				{ dz = -0.7, f = { 0.8, -0.7 }, h = { 0.45, 0.9 }, heel = 0, paw = 0 },
				merge(ears(deg(70)), {
					by = 0.6,
					bpitch = deg(8),
					sflex = deg(-18),
					npitch = deg(-6),
				})
			),
		},
		{
			seg = "F",
			u = 0.85,
			ease = "in",
			pose = flat({ by = -0.4, npitch = deg(14), earL = deg(0), earR = deg(-10), tP2 = deg(12), tP3 = deg(12) }),
		},
		{
			seg = "F",
			u = 1,
			ease = "out",
			pose = flat({ by = -0.36, npitch = deg(-14), earL = deg(20), earR = deg(10) }),
		},
		{ seg = "R", u = 0.35, ease = "inout", pose = flat({}) },
		{ seg = "R", u = 1, ease = "inout", pose = flat({ by = -0.44 }) },
	},
}

local B = table.clone(A)
B.gaits = { walk = LOPE, trot = TROT, gallop = SPRING }
B.death = { "deathFlat" }
B.actions = table.clone(A.actions) :: any
(B.actions :: any).bite = BOX;
(B.actions :: any).deathFlat = DEATH_FLAT

return { a = A :: any, b = B :: any }
