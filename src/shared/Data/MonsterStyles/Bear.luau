--!strict
-- 2026-12-23, the bears: the death (the body lies ON the ground). Built on the style in Data/QuadStyles (`base`).
-- It heaves itself up on its hind legs once more and crashes forward onto its belly, the head turned aside.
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

return function(base: Style, mirrored: (any) -> any): Style
	local style = table.clone(base)
	style.actions = table.clone(base.actions)
	style.actions.deathL = bellyFall(BELLY_L, { 0.24, 0.02, -0.51, -0.45, -0.51 })
	style.actions.deathR = mirrored(bellyFall(BELLY_R, { 0.22, 0.07, -0.49, -0.47, -0.49 }))
	return style
end
