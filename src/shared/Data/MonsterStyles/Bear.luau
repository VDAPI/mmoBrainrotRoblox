--!strict
-- 2026-12-23, the bears: the death (the body lies ON the ground). Built on the style in Data/QuadStyles (`base`), which
-- stays as it is: `a` goes to the game, `b` is the other version shown for rating.
-- a: the hind legs give out, the bear sits down, the fore legs fold and it rolls over onto its flank; the head and the
--    upper legs land after the body.
-- b: it heaves itself up on its hind legs once more and crashes forward onto its belly, the head turned aside.
-- The root bone sits at the ground under the body, so a pose's `by` is what lays it on the ground: every `by` below was
-- measured on the model's mesh (the lowest vertex within 0.1 stud of the ground). The mesh is twisted ~14 degrees in its
-- skeleton, so the right side has its own end poses instead of a mirrored left one (written as left ones, then mirrored).
type Pose = { [string]: number }
type Style = { [string]: any }

local function deg(d: number): number
	return math.rad(d)
end

local function from(base: Pose, over: Pose): Pose
	local out = table.clone(base)
	for k, v in over do
		out[k] = v
	end
	return out
end

local PLANTED: Pose = { FLk = 1, FRk = 1, HLk = 1, HRk = 1 }

-- On its left flank. The upper legs hang down over the lower ones, the head rests on its cheek.
local FLANK_L: Pose = {
	broll = deg(105),
	bpitch = deg(12),
	sflex = deg(-10),
	syaw = deg(-8),
	npitch = deg(15),
	nyaw = deg(2),
	hpitch = deg(0),
	hyaw = deg(17),
	hroll = deg(-3),
	FLu = deg(29),
	FLf = deg(44),
	FLo = deg(17),
	FRu = deg(0),
	FRf = deg(30),
	FRo = deg(-43),
	HLu = deg(-15),
	HLf = deg(12),
	HLo = deg(14),
	HRu = deg(13),
	HRf = deg(19),
	HRo = deg(-60),
	bx = 0.5,
}
-- On its right flank (mirrored).
local FLANK_R: Pose = {
	broll = deg(120),
	bpitch = deg(-1),
	sflex = deg(1),
	syaw = deg(15),
	npitch = deg(16),
	nyaw = deg(-9),
	hpitch = deg(2),
	hyaw = deg(4),
	hroll = deg(-15),
	FLu = deg(49),
	FLf = deg(22),
	FLo = deg(30),
	FRu = deg(2),
	FRf = deg(25),
	FRo = deg(-56),
	HLu = deg(-16),
	HLf = deg(18),
	HLo = deg(25),
	HRu = deg(20),
	HRf = deg(22),
	HRo = deg(-60),
	bx = 0.5,
}

-- The fall onto the left flank ending in `lie`; `by`: the body's height at each key from the folding fore legs on.
local function flankFall(lie: Pose, by: { number }): any
	-- the body has hit the ground: the upper legs and the head are still on their way down
	local thud = from(lie, {
		by = by[4],
		FRu = lie.FRu + deg(14),
		FRo = lie.FRo + deg(26),
		HRo = lie.HRo + deg(12),
		bpitch = lie.bpitch + deg(2),
		npitch = lie.npitch - deg(12),
		nyaw = lie.nyaw - deg(26),
		hroll = lie.hroll - deg(12),
	})
	return {
		strike = 0.14,
		follow = 0.82,
		recover = 0.48,
		legs = true,
		full = true,
		hold = true,
		keys = {
			-- the last blow: the head thrown up, the body rocks back
			{
				seg = "S",
				u = 1,
				ease = "out",
				pose = from(
					PLANTED,
					{ bz = 0.09, by = -0.02, bpitch = deg(6), broll = deg(-3), npitch = deg(-22), hpitch = deg(-12) }
				),
			},
			-- the hind legs give out: it sits down, the head sinks
			{
				seg = "F",
				u = 0.36,
				ease = "inout",
				pose = from(PLANTED, {
					bz = 0.14,
					by = -0.27,
					bpitch = deg(15),
					broll = deg(5),
					npitch = deg(4),
					nyaw = deg(8),
					hpitch = deg(10),
				}),
			},
			-- the fore legs fold under it, the weight goes over the left side
			{
				seg = "F",
				u = 0.6,
				ease = "lin",
				pose = {
					bx = -0.04,
					bz = 0.08,
					by = by[1],
					bpitch = deg(7),
					broll = deg(25),
					FLk = 0.25,
					FRk = 0.4,
					HLk = 0.8,
					HRk = 0.8,
					FLu = deg(38),
					FRu = deg(38),
					HLu = deg(35),
					HRu = deg(35),
					FLf = deg(100),
					FRf = deg(95),
					HLf = deg(95),
					HRf = deg(95),
					FLo = deg(-25),
					HLo = deg(-25),
					npitch = deg(24),
					nyaw = deg(-4),
					hpitch = deg(8),
					hroll = deg(-10),
				},
			},
			-- (the lower legs tucked under, or the body would climb over them) the rump goes over first, the hind paws low
			{
				seg = "F",
				u = 0.78,
				ease = "lin",
				pose = from(thud, {
					bx = 0.18,
					by = by[2],
					broll = deg(60),
					bpitch = lie.bpitch + deg(5),
					sflex = lie.sflex * 0.6,
					syaw = lie.syaw * 0.5,
					FLu = deg(35),
					FLf = deg(75),
					FLo = deg(-32),
					HLu = deg(30),
					HLf = deg(75),
					HLo = deg(-38),
					HRu = deg(30),
					HRf = deg(60),
					HRo = deg(-40),
				}),
			},
			-- the rump is down, the shoulders still falling
			{
				seg = "F",
				u = 0.88,
				ease = "lin",
				pose = from(thud, {
					bx = 0.36,
					by = by[3],
					broll = deg(24) + lie.broll * 0.65,
					bpitch = lie.bpitch + deg(9),
					FLu = (deg(35) + lie.FLu) / 2,
					FLf = (deg(75) + lie.FLf) / 2,
					FLo = deg(-10),
					HLu = (deg(30) + lie.HLu) / 2,
					HLf = (deg(75) + lie.HLf) / 2,
					HLo = deg(-12),
					HRf = (deg(60) + lie.HRf) / 2,
				}),
			},
			{ seg = "F", u = 1, ease = "lin", pose = thud },
			-- the flank gives, the legs and the head drop
			{
				seg = "R",
				u = 0.28,
				ease = "in",
				pose = from(lie, { by = by[5], broll = lie.broll - deg(4) }),
			},
			-- the last breath goes out
			{ seg = "R", u = 1, ease = "inout", pose = from(lie, { by = by[6] }) },
		},
	}
end

-- Flat on its belly like a rug: the fore legs thrown out ahead, the hind legs trailing, the head to the left.
local BELLY_L: Pose = {
	broll = deg(6),
	bpitch = deg(-7),
	sflex = deg(0),
	syaw = deg(18),
	npitch = deg(74),
	nyaw = deg(18),
	hpitch = deg(-65),
	hyaw = deg(40),
	hroll = deg(-5),
	FLu = deg(27),
	FLf = deg(29),
	FLo = deg(70),
	FRu = deg(72),
	FRf = deg(10),
	FRo = deg(15),
	HLu = deg(-68),
	HLf = deg(10),
	HLo = deg(17),
	HRu = deg(-55),
	HRf = deg(15),
	HRo = deg(22),
	bz = -0.7,
}
-- The same with the head to the right (mirrored).
local BELLY_R: Pose = {
	broll = deg(-9),
	bpitch = deg(-11),
	sflex = deg(-1),
	syaw = deg(5),
	npitch = deg(60),
	nyaw = deg(8),
	hpitch = deg(-59),
	hyaw = deg(8),
	hroll = deg(-29),
	FLu = deg(-11),
	FLf = deg(30),
	FLo = deg(70),
	FRu = deg(48),
	FRf = deg(-10),
	FRo = deg(50),
	HLu = deg(-47),
	HLf = deg(13),
	HLo = deg(20),
	HRu = deg(-60),
	HRf = deg(27),
	HRo = deg(21),
	bz = -0.7,
}

local HIPS: Pose = { bpy = 0.94, bpz = 0.78 } -- the hind feet stay planted under them
-- Up on the hind legs and down onto the belly, ending in `lie`; `by`: the body's height at each key of the crash.
local function bellyFall(lie: Pose, by: { number }): any
	local up = from(HIPS, {
		by = 0.09,
		bpitch = deg(56),
		broll = deg(-4),
		HLk = 1,
		HRk = 1,
		HLl = 1,
		HRl = 1,
		HLu = deg(-56),
		HRu = deg(-56),
		FLu = deg(70),
		FRu = deg(48),
		FLf = deg(40),
		FRf = deg(55),
		FLp = deg(-20),
		FRp = deg(-20),
		FLo = deg(12),
		FRo = deg(8),
		npitch = deg(14),
		hpitch = deg(-14),
		tpitch = deg(-20),
	})
	return {
		strike = 0.12,
		follow = 0.98,
		recover = 0.34,
		legs = true,
		full = true,
		hold = true,
		keys = {
			-- the last blow: the head and the shoulders drop under it
			{
				seg = "S",
				u = 1,
				ease = "out",
				pose = from(PLANTED, { by = -0.1, bpitch = deg(-6), npitch = deg(20), hpitch = deg(8) }),
			},
			-- up on the hind legs, the fore paws clawing at the air
			{ seg = "F", u = 0.5, ease = "inout", pose = up },
			{
				seg = "F",
				u = 0.54,
				ease = "inout",
				pose = from(up, {
					by = 0.07,
					bpitch = deg(60),
					broll = deg(5),
					FLu = deg(52),
					FRu = deg(74),
					npitch = deg(-4),
					hpitch = deg(-22),
					nyaw = deg(-10),
				}),
			},
			-- the strength goes: it comes down forward like a felled tree, the hind feet left behind
			{
				seg = "F",
				u = 0.79,
				ease = "in",
				pose = from(up, {
					bz = -0.3,
					by = by[1],
					bpitch = deg(36),
					broll = deg(3),
					bpy = 0.5,
					bpz = 0.4,
					HLk = 0.5,
					HRk = 0.5,
					HLl = 0.4,
					HRl = 0.4,
					HLu = deg(-50),
					HRu = deg(-50),
					HLf = deg(25),
					HRf = deg(25),
					FLu = deg(72),
					FRu = deg(80),
					FLf = deg(20),
					FRf = deg(24),
					npitch = deg(4),
					hpitch = deg(-12),
				}),
			},
			{
				seg = "F",
				u = 0.9,
				ease = "lin",
				pose = from(lie, {
					bz = -0.52,
					by = by[2],
					bpitch = deg(15),
					bpy = 0.2,
					bpz = 0.15,
					HLl = 0.2,
					HRl = 0.2,
					HLu = deg(-66),
					HRu = deg(-60),
					HLf = deg(18),
					HRf = deg(20),
					FLo = lie.FLo * 0.6,
					FRo = lie.FRo * 0.6,
					npitch = deg(8),
					hpitch = deg(-14),
					nyaw = 0,
					hyaw = 0,
					hroll = 0,
				}),
			},
			{
				seg = "F",
				u = 1,
				ease = "lin",
				pose = from(lie, {
					by = by[3],
					npitch = deg(28),
					hpitch = deg(-24),
					nyaw = lie.nyaw * 0.4,
					hyaw = lie.hyaw * 0.4,
					hroll = lie.hroll * 0.4,
				}),
			},
			-- the chest gives a little back, the chin hits last
			{
				seg = "R",
				u = 0.35,
				ease = "out",
				pose = from(lie, { by = by[4], bpitch = lie.bpitch + deg(3), npitch = lie.npitch - deg(14) }),
			},
			{ seg = "R", u = 0.7, ease = "in", pose = from(lie, { by = by[5] }) },
			{ seg = "R", u = 1, ease = "inout", pose = from(lie, { by = by[5] }) },
		},
	}
end

return function(base: Style, mirrored: (any) -> any): { a: Style, b: Style }
	local a = table.clone(base)
	a.actions = table.clone(base.actions)
	a.actions.deathL = flankFall(FLANK_L, { -0.35, 0.07, 0.64, 0.79, 0.72, 0.76 })
	a.actions.deathR = mirrored(flankFall(FLANK_R, { -0.25, 0.14, 0.92, 1.07, 1.01, 1.05 }))
	local b = table.clone(base)
	b.actions = table.clone(base.actions)
	b.actions.deathL = bellyFall(BELLY_L, { 0.24, 0.02, -0.51, -0.45, -0.51 })
	b.actions.deathR = mirrored(bellyFall(BELLY_R, { 0.22, 0.07, -0.49, -0.47, -0.49 }))
	return { a = a, b = b }
end
