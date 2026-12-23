--!strict
-- 2026-12-23, the mammoth: blows that read from the player's camera (`tusk`, and `toss` beside it) and the death (the
-- body lies ON the ground: the heights below were measured on the mesh). Built on the style in Data/QuadStyles (`base`).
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
local CORE: Pose = { bpy = 0.92 } -- about the middle of the trunk of the body: a roll that does not hop over a flank

local TOES = deg(6)
local WALK_TOES = deg(9)
local WALK: Pose = { drop = 0.042, lift = 0.1, pawFront = deg(16), pawHind = deg(14) }

return function(base: Style, mirrored: (any) -> any): Style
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

	---------------------------------------------------------------- the blows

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

	-- the forelegs give way and it kneels, the hindquarters follow, then the whole bulk tips onto its left flank,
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
	local fall = {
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
	return made({ tusk = lash, toss = hammer }, { "tusk", "toss" }, fall, { nyaw = 0.08 })
end
