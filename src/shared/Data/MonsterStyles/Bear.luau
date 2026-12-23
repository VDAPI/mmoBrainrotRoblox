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
	broll = deg(90),
	bpitch = deg(12),
	sflex = deg(-1),
	syaw = deg(-4),
	npitch = deg(10),
	nyaw = deg(13),
	hpitch = deg(5),
	hroll = deg(6),
	FLu = deg(29),
	FLf = deg(39),
	FRu = deg(10),
	FRf = deg(30),
	FRo = deg(-32),
	HLu = deg(11),
	HLf = deg(19),
	HLo = deg(3),
	HRu = deg(17),
	HRf = deg(22),
	HRo = deg(-43),
	bx = 0.4,
}
-- On its right flank (mirrored).
local FLANK_R: Pose = {
	broll = deg(108),
	bpitch = deg(-5),
	sflex = deg(21),
	syaw = deg(25),
	npitch = deg(13),
	nyaw = deg(-13),
	hpitch = deg(5),
	hroll = deg(-6),
	FLu = deg(41),
	FLf = deg(18),
	FLo = deg(23),
	FRu = deg(13),
	FRf = deg(27),
	FRo = deg(-43),
	HLu = deg(-11),
	HLf = deg(13),
	HLo = deg(11),
	HRu = deg(22),
	HRf = deg(22),
	HRo = deg(-48),
	bx = 0.4,
}

-- The fall onto the left flank ending in `lie`; `by`: the body's height at each key from the folding fore legs on.
local function flankFall(lie: Pose, by: { number }): any
	-- the body has hit the ground: the upper legs and the head are still on their way down
	local thud = from(lie, {
		by = by[4],
		FRu = lie.FRu + deg(14),
		FRo = deg(4),
		HRu = lie.HRu + deg(8),
		HRo = deg(-2),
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
			-- (the lower legs tucked under, or the body would climb over them)
			{
				seg = "F",
				u = 0.8,
				ease = "lin",
				pose = from(thud, {
					bx = 0.16,
					by = by[2],
					broll = deg(58),
					bpitch = deg(8),
					sflex = lie.sflex * 0.6,
					syaw = lie.syaw * 0.5,
					FLu = deg(35),
					FLf = deg(75),
					FLo = deg(-32),
					HLu = deg(30),
					HLf = deg(75),
					HLo = deg(-38),
				}),
			},
			{
				seg = "F",
				u = 0.9,
				ease = "lin",
				pose = from(thud, {
					bx = 0.28,
					by = by[3],
					broll = (deg(58) + lie.broll) / 2,
					bpitch = (deg(8) + lie.bpitch) / 2,
					FLu = (deg(35) + lie.FLu) / 2,
					FLf = (deg(75) + lie.FLf) / 2,
					FLo = deg(-16),
					HLu = (deg(30) + lie.HLu) / 2,
					HLf = (deg(75) + lie.HLf) / 2,
					HLo = deg(-18),
				}),
			},
			{ seg = "F", u = 1, ease = "lin", pose = thud },
			-- the flank gives, the legs and the head drop
			{
				seg = "R",
				u = 0.36,
				ease = "out",
				pose = from(
					lie,
					{ by = by[5], broll = lie.broll - deg(5), FRo = lie.FRo - deg(4), HRo = lie.HRo - deg(4) }
				),
			},
			-- the last breath goes out
			{ seg = "R", u = 1, ease = "inout", pose = from(lie, { by = by[6] }) },
		},
	}
end

-- Flat on its belly like a rug: the fore legs thrown out ahead, the hind legs trailing, the head to the left.
local BELLY_L: Pose = {
	bpitch = deg(-1),
	broll = deg(8),
	sflex = deg(1),
	syaw = deg(12),
	npitch = deg(59),
	nyaw = deg(19),
	hpitch = deg(-3),
	hyaw = deg(11),
	hroll = deg(10),
	FLu = deg(36),
	FLf = deg(-2),
	FLo = deg(49),
	FRu = deg(62),
	FRf = deg(17),
	FRo = deg(18),
	HLu = deg(-78),
	HLf = deg(4),
	HLo = deg(22),
	HRu = deg(-64),
	HRf = deg(15),
	HRo = deg(24),
	bz = -0.7,
}
-- The same with the head to the right (mirrored).
local BELLY_R: Pose = {
	bpitch = deg(-8),
	broll = deg(-1),
	sflex = deg(1),
	syaw = deg(-1),
	npitch = deg(51),
	nyaw = deg(20),
	hpitch = deg(-6),
	hyaw = deg(11),
	hroll = deg(11),
	FLu = deg(75),
	FLf = deg(15),
	FLo = deg(25),
	FRu = deg(41),
	FRf = deg(3),
	FRo = deg(41),
	HLu = deg(-59),
	HLf = deg(11),
	HLo = deg(27),
	HRu = deg(-58),
	HRf = deg(24),
	HRo = deg(22),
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
		follow = 0.88,
		recover = 0.44,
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
			{ seg = "F", u = 0.4, ease = "inout", pose = up },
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
				u = 0.78,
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
				}),
			},
			{
				seg = "F",
				u = 1,
				ease = "lin",
				pose = from(lie, { by = by[3], npitch = deg(14), hpitch = deg(-16), nyaw = deg(4) }),
			},
			-- the chest gives a little back, the chin hits last
			{
				seg = "R",
				u = 0.3,
				ease = "out",
				pose = from(lie, { by = by[4], bpitch = lie.bpitch + deg(3), npitch = lie.npitch - deg(8) }),
			},
			{ seg = "R", u = 0.55, ease = "in", pose = from(lie, { by = by[5] }) },
			{ seg = "R", u = 1, ease = "inout", pose = from(lie, { by = by[5] }) },
		},
	}
end

return function(base: Style, mirrored: (any) -> any): { a: Style, b: Style }
	local a = table.clone(base)
	a.actions = table.clone(base.actions)
	a.actions.deathL = flankFall(FLANK_L, { -0.35, -0.04, 0.24, 0.53, 0.46, 0.53 })
	a.actions.deathR = mirrored(flankFall(FLANK_R, { -0.28, 0.15, 0.54, 0.86, 0.86, 0.86 }))
	local b = table.clone(base)
	b.actions = table.clone(base.actions)
	b.actions.deathL = bellyFall(BELLY_L, { 0.23, 0.03, -0.48, -0.40, -0.48 })
	b.actions.deathR = mirrored(bellyFall(BELLY_R, { 0.21, 0.01, -0.51, -0.43, -0.51 }))
	return { a = a, b = b }
end
