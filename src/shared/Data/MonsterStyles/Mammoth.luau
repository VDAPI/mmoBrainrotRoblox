--!strict
-- 2026-12-23, the mammoth: blows that read from the player's camera (`tusk`, and `toss` beside it) and the death (the
-- body lies ON the ground: the heights below were measured on the mesh). Built on the style in Data/QuadStyles (`base`),
-- which stays as it is: `a` goes to the game, `b` is the other version shown for rating.
type Style = { [string]: any }
type Pose = { [string]: number }

local function deg(d: number): number
	return math.rad(d)
end

local function over(base: Pose, ...: Pose): Pose
	local out = table.clone(base)
	for _, more in { ... } do
		for k, v in more do
			out[k] = v
		end
	end
	return out
end

local HIPS: Pose = { bpy = 0.96, bpz = 0.69 } -- the body's turn about the hind hips
local SHOULDERS: Pose = { bpy = 1.12, bpz = -0.24 }
local CORE: Pose = { bpy = 0.92 } -- about the middle of the trunk of the body: a roll that does not hop over a flank

local TOES = deg(6)
local WALK_TOES = deg(9)
local WALK: Pose = { drop = 0.042, lift = 0.1, pawFront = deg(16), pawHind = deg(14) }

return function(base: Style, mirrored: (any) -> any): { a: Style, b: Style }
	-- (the forefeet tip a little toe down as the elbows bend: `<leg>p` lifts the toes, so they do not go into the snow)
	local STANCE: Pose = over(base.stance, { FLp = TOES, FRp = TOES })
	local PLANTED: Pose = { FLk = 1, FRk = 1, HLk = 1, HRk = 1 }
	local FLAT: Pose = { FLl = 1, FRl = 1, HLl = 1, HRl = 1 }
	local function s(...: Pose): Pose
		return over(STANCE, FLAT, ...)
	end
	local function key(seg: string, u: number, ease: string, pose: Pose): any
		return { seg = seg, u = u, ease = ease, pose = pose }
	end
	local BACK = key("R", 1, "inout", STANCE)

	---------------------------------------------------------------- blows of `a`

	-- the tusks swept across: the weight goes back over the hips, the head hangs low far to one side and a forefoot
	-- comes off the snow; on the hit the foot stamps ahead and the whole forehand follows the tusks to the other side
	local tusk = {
		strike = 0.15,
		follow = 0.22,
		recover = 0.5,
		legs = true,
		full = true,
		keys = {
			key(
				"A",
				0.95,
				"inout",
				s(HIPS, {
					bz = 0.17,
					by = -0.05,
					bpitch = deg(4),
					broll = deg(7),
					byaw = deg(8),
					syaw = deg(9),
					nyaw = deg(24),
					hyaw = deg(30),
					npitch = deg(18),
					hroll = deg(14),
					kpitch = 0.2,
					kcurl = 1.1,
					earL = 0.7,
					FRk = 0,
					FRu = deg(14),
					FRf = 1,
					FLp = -0.12,
					HLp = -0.18,
					HRp = -0.08,
				})
			),
			key(
				"A",
				1,
				"out",
				s(HIPS, {
					bz = 0.2,
					by = -0.06,
					bpitch = deg(5),
					broll = deg(8),
					byaw = deg(10),
					syaw = deg(10),
					nyaw = deg(26),
					hyaw = deg(33),
					npitch = deg(19),
					hroll = deg(16),
					kpitch = 0.2,
					kcurl = 1.2,
					earL = 0.8,
					FRk = 0,
					FRu = deg(22),
					FRf = 1.1,
					FLp = -0.14,
					HLp = -0.2,
					HRp = -0.08,
				})
			),
			key(
				"S",
				1,
				"in",
				s(HIPS, {
					bz = -0.24,
					by = -0.08,
					bpitch = deg(-4),
					broll = deg(-6),
					byaw = deg(-9),
					syaw = deg(-9),
					nyaw = deg(-20),
					hyaw = deg(-24),
					npitch = deg(8),
					hroll = deg(-14),
					kcurl = 0.6,
					earL = 0.1,
					FRz = -0.32,
					FRp = 0.5,
					FLp = 0.42,
					FRy = 0.02,
					FLy = 0.01,
				})
			),
			key(
				"F",
				0.55,
				"out",
				s(HIPS, {
					bz = -0.27,
					by = -0.1,
					bpitch = deg(-5),
					broll = deg(-8),
					byaw = deg(-12),
					syaw = deg(-11),
					nyaw = deg(-28),
					hyaw = deg(-34),
					npitch = deg(-4),
					hroll = deg(-18),
					kcurl = 0.4,
					earL = 0.4,
					FRz = -0.32,
					FRp = 0.62,
					FLp = 0.46,
					FRy = 0.035,
					FLy = 0.015,
				})
			),
			key(
				"F",
				1,
				"inout",
				s(HIPS, {
					bz = -0.22,
					by = -0.07,
					bpitch = deg(-3),
					broll = deg(-5),
					byaw = deg(-9),
					syaw = deg(-8),
					nyaw = deg(-20),
					hyaw = deg(-22),
					npitch = deg(4),
					hroll = deg(-8),
					earL = 0.5,
					FRz = -0.32,
					FRp = 0.46,
					FLp = 0.36,
					FRy = 0.015,
				})
			),
			key("R", 0.45, "inout", s({ bz = -0.09, by = -0.04, npitch = deg(12), FRz = -0.16, FRy = 0.09 })),
			BACK,
		},
	}

	-- the tusks heaved up: the forehand sinks and the head goes down to the snow, then the whole front is thrown up
	-- with the tusks and the trunk over it, and comes down again with its weight
	local toss = {
		strike = 0.15,
		follow = 0.38,
		recover = 0.45,
		legs = true,
		full = true,
		keys = {
			key(
				"A",
				0.75,
				"inout",
				s(HIPS, {
					bz = 0.12,
					by = -0.03,
					bpitch = deg(-9),
					nyaw = deg(5),
					hyaw = deg(8),
					npitch = deg(30),
					hpitch = deg(16),
					kpitch = 1,
					kcurl = 1.8,
					earL = 0.6,
					FLp = 0.6,
					FRp = 0.6,
				})
			),
			key(
				"A",
				1,
				"out",
				s(HIPS, {
					bz = 0.14,
					by = -0.04,
					bpitch = deg(-11),
					nyaw = deg(6),
					hyaw = deg(10),
					npitch = deg(33),
					hpitch = deg(18),
					kpitch = 1.15,
					kcurl = 1.9,
					earL = 0.8,
					FLp = 0.68,
					FRp = 0.68,
				})
			),
			key(
				"S",
				1,
				"in",
				s(HIPS, {
					bz = -0.14,
					by = -0.14,
					bpitch = deg(7),
					broll = deg(5),
					nyaw = deg(-4),
					hyaw = deg(-8),
					npitch = deg(-20),
					hpitch = deg(-18),
					hroll = deg(-8),
					kpitch = 1.2,
					kcurl = 0.7,
					earL = 0.1,
					FRz = -0.15,
					FRp = -0.12,
					FLk = 0,
					FLu = deg(40),
					FLf = 1.3,
					FLy = 0.25,
					HLp = -0.24,
					HRp = -0.14,
				})
			),
			key(
				"F",
				0.3,
				"out",
				s(HIPS, {
					bz = -0.16,
					by = -0.15,
					bpitch = deg(8),
					broll = deg(7),
					nyaw = deg(-6),
					hyaw = deg(-12),
					npitch = deg(-27),
					hpitch = deg(-23),
					hroll = deg(-10),
					kpitch = 1.7,
					kcurl = 0.9,
					earL = 0.5,
					FRz = -0.16,
					FRp = -0.12,
					FLk = 0,
					FLu = deg(50),
					FLf = 1.5,
					FLy = 0.3,
					HLp = -0.26,
					HRp = -0.14,
				})
			),
			key(
				"F",
				0.72,
				"in",
				s(HIPS, {
					bz = -0.2,
					by = -0.09,
					bpitch = deg(-5),
					npitch = deg(14),
					hpitch = deg(4),
					kpitch = 0.2,
					kcurl = 0.3,
					FLz = -0.24,
					FRz = -0.2,
					FLp = 0.4,
					FRp = 0.4,
				})
			),
			key(
				"F",
				1,
				"out",
				s({ bz = -0.18, by = -0.05, npitch = deg(9), FLz = -0.24, FRz = -0.2, FLp = 0.26, FRp = 0.26 })
			),
			key(
				"R",
				0.5,
				"inout",
				s({ bz = -0.07, by = -0.03, npitch = deg(8), FLz = -0.12, FLy = 0.07, FRz = -0.16 })
			),
			BACK,
		},
	}

	---------------------------------------------------------------- blows of `b`

	-- the trunk as a club: raised high out to one side with the head turned after it, then lashed across the front
	local lash = {
		strike = 0.15,
		follow = 0.25,
		recover = 0.45,
		legs = true,
		full = true,
		keys = {
			key(
				"A",
				0.95,
				"inout",
				s(HIPS, {
					bz = 0.12,
					by = -0.075,
					bpitch = deg(6),
					broll = deg(4),
					byaw = deg(6),
					syaw = deg(7),
					nyaw = deg(18),
					hyaw = deg(24),
					npitch = deg(-8),
					hroll = deg(-10),
					kpitch = 1.3,
					kside = 0.9,
					kcurl = 0.7,
					earL = 0.7,
					FLp = -0.2,
					FRp = -0.2,
					HLp = -0.15,
					HRp = -0.08,
				})
			),
			key(
				"A",
				1,
				"out",
				s(HIPS, {
					bz = 0.14,
					by = -0.075,
					bpitch = deg(7),
					broll = deg(5),
					byaw = deg(7),
					syaw = deg(8),
					nyaw = deg(20),
					hyaw = deg(27),
					npitch = deg(-10),
					hroll = deg(-12),
					kpitch = 1.5,
					kside = 1.1,
					kcurl = 0.8,
					earL = 0.8,
					FLp = -0.2,
					FRp = -0.2,
					HLp = -0.15,
					HRp = -0.08,
				})
			),
			key(
				"S",
				1,
				"in",
				s(HIPS, {
					bz = -0.2,
					by = -0.06,
					bpitch = deg(-4),
					broll = deg(-4),
					byaw = deg(-7),
					syaw = deg(-7),
					nyaw = deg(-14),
					hyaw = deg(-18),
					npitch = deg(12),
					hroll = deg(6),
					kpitch = 1.25,
					kside = -1.7,
					kcurl = -0.3,
					earL = 0.1,
					FLp = 0.42,
					FRp = 0.52,
				})
			),
			key(
				"F",
				0.6,
				"out",
				s(HIPS, {
					bz = -0.21,
					by = -0.06,
					bpitch = deg(-4),
					broll = deg(-6),
					byaw = deg(-10),
					syaw = deg(-9),
					nyaw = deg(-22),
					hyaw = deg(-28),
					npitch = deg(12),
					hroll = deg(8),
					kpitch = 1.1,
					kside = -2,
					kcurl = -0.2,
					earL = 0.4,
					FLp = 0.36,
					FRp = 0.52,
				})
			),
			key(
				"F",
				1,
				"inout",
				s({ bz = -0.16, by = -0.04, nyaw = deg(-14), hyaw = deg(-16), npitch = deg(10), kside = -0.6 })
			),
			BACK,
		},
	}

	-- the head as a hammer: the front comes up onto one leg with the tusks high, then all of it drops on that forefoot
	local hammer = {
		strike = 0.15,
		follow = 0.25,
		recover = 0.5,
		legs = true,
		full = true,
		keys = {
			key(
				"A",
				0.75,
				"inout",
				s(HIPS, {
					bz = 0.1,
					bpitch = deg(12),
					broll = deg(4),
					nyaw = deg(6),
					npitch = deg(-20),
					hpitch = deg(-16),
					kpitch = 1.0,
					kcurl = 1.4,
					earL = 0.8,
					FLk = 0,
					FRk = 0,
					FRu = deg(38),
					FRf = 1.3,
					FLu = deg(2),
					FLf = 0.3,
				})
			),
			key(
				"A",
				1,
				"out",
				s(HIPS, {
					bz = 0.1,
					bpitch = deg(14),
					broll = deg(5),
					nyaw = deg(8),
					npitch = deg(-24),
					hpitch = deg(-18),
					kpitch = 1.1,
					kcurl = 1.5,
					earL = 0.9,
					FLk = 0,
					FRk = 0,
					FRu = deg(44),
					FRf = 1.4,
					FLu = deg(2),
					FLf = 0.35,
				})
			),
			key(
				"S",
				1,
				"in",
				s(HIPS, {
					bz = -0.24,
					by = -0.08,
					bpitch = deg(-10),
					broll = deg(-3),
					nyaw = deg(-4),
					npitch = deg(24),
					hpitch = deg(14),
					kpitch = 1.7,
					kcurl = 2,
					earL = 0,
					FRz = -0.36,
					FRp = 0.72,
					FLp = 0.78,
					FLz = -0.05,
				})
			),
			key(
				"F",
				0.4,
				"out",
				s(HIPS, {
					bz = -0.26,
					by = -0.11,
					bpitch = deg(-12),
					broll = deg(-4),
					nyaw = deg(-6),
					npitch = deg(30),
					hpitch = deg(16),
					kpitch = 1.9,
					kcurl = 2.2,
					earL = 0.6,
					FRz = -0.36,
					FRp = 0.88,
					FLp = 0.92,
					FLz = -0.05,
				})
			),
			key(
				"F",
				1,
				"inout",
				s(HIPS, {
					bz = -0.2,
					by = -0.06,
					bpitch = deg(-4),
					npitch = deg(14),
					kcurl = 0.4,
					FRz = -0.36,
					FRp = 0.55,
					FLp = 0.58,
					FLz = -0.05,
				})
			),
			key("R", 0.45, "inout", s({ bz = -0.08, by = -0.03, npitch = deg(9), FRz = -0.18, FRy = 0.08 })),
			BACK,
		},
	}

	---------------------------------------------------------------- deaths

	-- `a`: the forelegs give way and it kneels, the hindquarters follow, then the whole bulk tips onto its left flank,
	-- lifts a little off the thud and lies still with the head, the legs and the trunk down on the snow
	local function flank(more: Pose): Pose
		return over(CORE, {
			bx = -0.5,
			by = -0.13,
			broll = deg(88),
			FLu = deg(10),
			FRu = deg(20),
			HLu = deg(2),
			HRu = deg(-16),
			FLf = 0.9,
			FRf = 1.1,
			HLf = 0.45,
			HRf = 0.6,
			FLo = deg(20),
			HLo = deg(26),
			FRo = deg(-34),
			HRo = deg(-42),
			nyaw = deg(8),
			npitch = deg(4),
			kside = 0.5,
			kcurl = 0.2,
			tyaw = deg(30),
		}, more)
	end
	local deathA = {
		strike = 0.15,
		follow = 0.95,
		recover = 0.35,
		legs = true,
		full = true,
		hold = true,
		keys = {
			key(
				"S",
				1,
				"out",
				s(HIPS, {
					bz = 0.06,
					bpitch = deg(4),
					npitch = deg(-14),
					hpitch = deg(-10),
					hroll = deg(6),
					kpitch = 1,
					kcurl = 0.5,
					earL = 0.8,
				})
			),
			key(
				"F",
				0.1,
				"inout",
				over(PLANTED, HIPS, {
					bz = 0.02,
					bpitch = deg(2),
					FLk = 0,
					FRk = 0,
					FLu = deg(20),
					FRu = deg(18),
					FLf = 0.9,
					FRf = 0.8,
					npitch = deg(-8),
					hpitch = deg(-6),
					kpitch = 0.8,
					kcurl = 0.4,
					earL = 0.5,
				})
			),
			key(
				"F",
				0.24,
				"in",
				over(PLANTED, HIPS, {
					by = -0.03,
					bpitch = deg(-11),
					FLk = 0,
					FRk = 0,
					FLu = deg(26),
					FRu = deg(24),
					FLf = 1.9,
					FRf = 1.8,
					FLp = -0.5,
					FRp = -0.5,
					npitch = deg(4),
					hpitch = deg(4),
					kpitch = 0.4,
					kcurl = 0.3,
					earL = 0.2,
				})
			),
			key(
				"F",
				0.38,
				"inout",
				over(PLANTED, CORE, {
					bx = -0.06,
					by = -0.222,
					bpitch = deg(-5),
					broll = deg(10),
					FLk = 0,
					FRk = 0,
					FLu = deg(24),
					FRu = deg(26),
					FLf = 2,
					FRf = 2,
					FLp = -0.6,
					FRp = -0.6,
					npitch = deg(12),
					kcurl = 0.5,
					HLu = deg(10),
					HRu = deg(10),
					HLf = 1.2,
					HRf = 1,
				})
			),
			key(
				"F",
				0.63,
				"in",
				over(CORE, {
					bx = -0.26,
					by = -0.23,
					broll = deg(37),
					FLo = deg(-22),
					HLo = deg(-14),
					FLu = deg(24),
					FRu = deg(24),
					HLu = deg(10),
					HRu = deg(10),
					FLf = 1.6,
					FRf = 1.4,
					HLf = 1.2,
					HRf = 1,
					npitch = deg(8),
					nyaw = deg(-8),
					kcurl = 0.5,
				})
			),
			key("F", 0.82, "lin", flank({ nyaw = deg(-4), FRo = deg(-26), HRo = deg(-30) })),
			key(
				"F",
				0.92,
				"out",
				flank({
					broll = deg(82),
					by = -0.09,
					nyaw = deg(14),
					FLo = deg(15),
					HLo = deg(20),
					FRo = deg(-16),
					HRo = deg(-22),
				})
			),
			key("R", 0.25, "in", flank({ nyaw = deg(-10), broll = deg(89) })),
			key("R", 1, "out", flank({ kcurl = 0.1 })),
		},
	}

	-- `b`: the hindquarters go first, it sits with the trunk raised for a last call, then goes over sideways all at
	-- once like a felled tree, the legs stretched out
	local STIFF: Pose = {
		FLu = deg(18),
		FRu = deg(40),
		HLu = deg(-8),
		HRu = deg(-30),
		FLf = 0.1,
		FRf = 0.2,
		HLf = 0.1,
		HRf = 0.2,
		FRo = deg(-42),
		HRo = deg(-54),
		FLo = deg(9),
		HLo = deg(11),
		by = -0.302,
		nyaw = deg(-14),
		npitch = deg(-10),
		kpitch = 0.4,
		kcurl = 0.5,
	}
	local deathB = {
		strike = 0.15,
		follow = 0.95,
		recover = 0.35,
		legs = true,
		full = true,
		hold = true,
		keys = {
			key(
				"S",
				1,
				"out",
				s(HIPS, { bz = 0.06, bpitch = deg(3), npitch = deg(8), hpitch = deg(6), kcurl = 0.8, earL = 0.8 })
			),
			key(
				"F",
				0.24,
				"in",
				s(SHOULDERS, {
					bz = 0.06,
					by = -0.04,
					bpitch = deg(20),
					HLz = -0.2,
					HRz = -0.1,
					HLp = -0.95,
					HRp = -0.95,
					npitch = deg(-22),
					hpitch = deg(-14),
					kpitch = 1.6,
					kcurl = 1.2,
					tpitch = deg(30),
					earL = 0.8,
				})
			),
			key(
				"F",
				0.37,
				"inout",
				s(SHOULDERS, {
					bz = 0.04,
					by = -0.08,
					bpitch = deg(21),
					HLz = -0.2,
					HRz = -0.1,
					HLp = -1.05,
					HRp = -1.05,
					FLz = -0.12,
					npitch = deg(-26),
					hpitch = deg(-16),
					hyaw = deg(6),
					kpitch = 1.8,
					tpitch = deg(35),
					kcurl = 1.2,
					earL = 0.6,
				})
			),
			key(
				"F",
				0.45,
				"in",
				over(PLANTED, SHOULDERS, {
					by = -0.12,
					bz = 0.02,
					bpitch = deg(13),
					broll = deg(4),
					HLz = -0.15,
					HRz = -0.08,
					HLp = -0.7,
					HRp = -0.7,
					FLk = 0,
					FRk = 0,
					FLu = deg(38),
					FRu = deg(32),
					FLf = 1.7,
					FRf = 1.5,
					npitch = deg(-18),
					hpitch = deg(-12),
					kpitch = 1.5,
					kcurl = 1.1,
					earL = 0.5,
				})
			),
			-- the forelegs give way under the call: down on its knees, already going over
			key(
				"F",
				0.54,
				"out",
				over(PLANTED, CORE, {
					bx = -0.06,
					by = -0.25,
					bpitch = deg(2),
					broll = deg(9),
					HLz = -0.1,
					HRz = -0.05,
					HLp = -0.3,
					HRp = -0.3,
					FLk = 0,
					FRk = 0,
					FLu = deg(24),
					FRu = deg(26),
					FLf = 2,
					FRf = 1.9,
					FLp = -0.6,
					FRp = -0.6,
					npitch = deg(-6),
					hpitch = deg(-6),
					kpitch = 1.1,
					kcurl = 1,
					earL = 0.5,
					HLu = deg(10),
					HRu = deg(10),
					HLf = 1.2,
					HRf = 1,
				})
			),
			key(
				"F",
				0.69,
				"in",
				over(CORE, {
					bx = -0.27,
					by = -0.21,
					bpitch = deg(2),
					broll = deg(38),
					FLu = deg(26),
					FRu = deg(28),
					FLf = 1.4,
					FRf = 1.2,
					HLu = deg(14),
					HRu = deg(14),
					HLf = 1.2,
					HRf = 1,
					FLo = deg(-20),
					HLo = deg(-14),
					FRo = deg(-10),
					npitch = deg(-10),
					nyaw = deg(-10),
					kpitch = 0.9,
					kcurl = 0.8,
					earL = 0.4,
				})
			),
			key(
				"F",
				0.84,
				"lin",
				flank(over(STIFF, { nyaw = deg(-16), HLo = deg(3), FRo = deg(-20), HRo = deg(-24) }))
			),
			key(
				"F",
				0.93,
				"out",
				flank(over(STIFF, { broll = deg(81), by = -0.215, HLo = deg(8), FRo = deg(-8), HRo = deg(-14) }))
			),
			key("R", 0.25, "in", flank(over(STIFF, { nyaw = deg(-10), broll = deg(89), by = -0.265 }))),
			key("R", 1, "out", flank(STIFF)),
		},
	}

	local function made(blows: { [string]: any }, basic: { string }, death: any, onRight: Pose): Style
		local style = table.clone(base)
		style.actions = table.clone(base.actions)
		for name, action in blows do
			style.actions[name] = action
		end
		style.basic = basic
		style.stance = STANCE
		style.calm = over(base.calm, { FLp = WALK_TOES, FRp = WALK_TOES })
		-- (carried a little higher over straighter legs, the feet lifted sooner: the toes stay out of the ground)
		style.gaits = table.clone(base.gaits)
		style.gaits.walk = over(base.gaits.walk, WALK)
		style.actions.deathL = death
		-- (the mesh is not the same on both sides: what lying on the right one adds to the pose)
		local right = mirrored(death)
		for _, k in right.keys do
			if math.abs(k.pose.broll or 0) > deg(75) then
				for control, v in onRight do
					k.pose[control] = (k.pose[control] or 0) + v
				end
			end
		end
		style.actions.deathR = right
		return style
	end
	return {
		a = made({ tusk = tusk, toss = toss }, { "tusk", "toss" }, deathA, { nyaw = 0.08 }),
		b = made({ tusk = lash, toss = hammer }, { "tusk", "toss" }, deathB, { by = 0.002 }),
	}
end
