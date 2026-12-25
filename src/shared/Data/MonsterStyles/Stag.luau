--!strict
-- The spectral stag's motion (Data/QuadStyles `stag`), 2026-12-25; bones: Data/MonsterRigs/spectralStag. The controls
-- are Logic/QuadPose's (radians, distances in leg lengths: 4.35 studs of the model).
-- * It carries itself: the head high, slow long steps with the knees lifted; the chase is a bound off all fours, the
--   back rounding and stretching, a long flight between two strides.
-- * Every blow is the antlers': the head goes down with the tines at the target, and what lands is their way UP.
-- * At rest it listens (the head still, the ears turning) and lowers its head to the ground, watching.
-- * It dies onto its flank, the legs let go, the neck stretched out along the ground.
-- * `at` poses stand on planted hooves (`<leg>k` 1); `free` lets a leg go to its angles.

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

local FEET: Pose = { FLk = 1, FRk = 1, HLk = 1, HRk = 1, FLl = 1, FRl = 1, HLl = 1, HRl = 1 }

-- The fighting stance: the weight a little back, the neck half lowered, the brow and the tines toward the foe.
local STANCE: Pose = merge(FEET, {
	by = -0.05,
	bz = 0.02,
	bpitch = deg(-1),
	npitch = deg(16),
	hpitch = deg(10),
	earL = deg(24),
	earR = deg(24),
	tpitch = deg(12),
})
-- Standing at ease: the head high.
local REST: Pose = merge(FEET, { by = -0.012 })

-- A leg let go (degrees): swing forward, fold, the hoof curled back.
local function free(leg: string, u: number, f: number, p: number?): Pose
	return {
		[leg .. "k"] = 0,
		[leg .. "l"] = 0,
		[leg .. "u"] = deg(u),
		[leg .. "f"] = deg(f),
		[leg .. "p"] = deg(p or 0),
	}
end
-- Hooves set on other spots: how far ahead of their own (leg lengths), and up.
local function set(leg: string, ahead: number, up: number?): Pose
	return { [leg .. "z"] = -ahead, [leg .. "y"] = up or 0 }
end
-- Turns of the body about the hips: the fore end drops or rises, the hind hooves stay under it.
local HIPS: Pose = { bpy = 0.02, bpz = 0.25 }

-- The soles of the planted hooves laid flat again under a pitched trunk (the shares of the map's spine).
local function flat(pose: Pose): Pose
	local pitch, flex = pose.bpitch or 0, pose.sflex or 0
	for _, leg in { "FL", "FR", "HL", "HR" } do
		if pose[leg .. "k"] == 1 then
			pose[leg .. "p"] = pitch + (if string.sub(leg, 1, 1) == "F" then -0.9 else 0.5) * flex
		end
	end
	return pose
end

local function key(seg: string, u: number, ease: string, ...: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = flat(merge(STANCE, HIPS, ...)) }
end
local function still(seg: string, u: number, ease: string, ...: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = flat(merge(REST, ...)) }
end
local BACK: Key = { seg = "R", u = 1, ease = "inout", pose = STANCE }

---------------------------------------------------------------- the gaits

-- The walk: proud, the head nodding a little with each fore hoof.
local WALK = {
	foot = { HL = 0, FL = 0.24, HR = 0.5, FR = 0.74 },
	duty = 0.62,
	k = 1.16,
	foldStance = 0,
	foldFront = deg(40),
	foldHind = deg(26),
	pawFront = deg(38),
	pawHind = deg(24),
	bob = 0.01,
	pitch = 0,
	flex = 0,
	roll = deg(1.2),
	spineYaw = deg(2),
	neck = deg(2),
	tail = deg(-4),
	tailSway = deg(6),
	plant = true,
	level = 1,
	lift = 0.09,
	liftFront = 0.13,
	drop = 0.065,
	nod = deg(3.5),
	nodAt = 0.3,
}
-- The trot (home, or a slowed chase): the diagonal pairs, springy, the knees high.
local TROT = {
	foot = { HL = 0, FR = 0.02, HR = 0.5, FL = 0.52 },
	duty = 0.4,
	k = 1.9,
	foldStance = 0,
	foldFront = deg(55),
	foldHind = deg(36),
	pawFront = deg(45),
	pawHind = deg(30),
	bob = 0.022,
	pitch = 0,
	flex = 0,
	roll = deg(1),
	spineYaw = deg(1),
	neck = deg(-3),
	tail = deg(16),
	tailSway = deg(4),
	plant = true,
	level = 0.9,
	lift = 0.15,
	liftFront = 0.21,
	drop = 0.09,
	nod = deg(2),
	nodAt = 0.1,
}
-- The bound: both hind hooves almost together, a high arc, both fore hooves, the back closing under it.
local BOUND = {
	foot = { HL = 0, HR = 0.07, FR = 0.44, FL = 0.52 },
	duty = 0.23,
	dutyFront = 0.22,
	k = 2.95,
	foldStance = 0,
	foldFront = deg(75),
	foldHind = deg(48),
	pawFront = deg(60),
	pawHind = deg(45),
	bob = 0.075,
	pitch = deg(8),
	flex = deg(10),
	roll = 0,
	spineYaw = 0,
	neck = deg(4),
	tail = deg(40),
	tailSway = deg(3),
	plant = true,
	level = 0.7,
	levelIn = 0.35,
	lift = 0.27,
	liftFront = 0.33,
	drop = 0.125,
	nod = deg(5),
	nodAt = 0.55,
	headLevel = 0.7,
}

---------------------------------------------------------------- the blows

-- The hook (W 0.55): it drops its brow to the ground and gathers over its haunches, then drives a step in under the
-- target and rips the tines up through it; the hit is half way up, the head goes on over the withers.
local HOOK: Action = {
	strike = 0.17,
	follow = 0.26,
	recover = 0.44,
	legs = true,
	full = true,
	keys = {
		key("A", 0.7, "out", {
			bz = 0.15,
			by = -0.11,
			bpitch = deg(-11),
			npitch = deg(62),
			hpitch = deg(34),
			hroll = deg(6),
			sflex = deg(8),
			tpitch = deg(35),
		}),
		key("A", 1, "inout", {
			bz = 0.18,
			by = -0.13,
			bpitch = deg(-13),
			npitch = deg(68),
			hpitch = deg(38),
			hroll = deg(8),
			sflex = deg(10),
			tpitch = deg(40),
		}),
		key("S", 0.55, "in", {
			bz = 0,
			by = -0.12,
			bpitch = deg(-12),
			npitch = deg(68),
			hpitch = deg(36),
			hroll = deg(5),
			sflex = deg(4),
			tpitch = deg(20),
		}, set("FL", 0.12, 0.08), set("FR", 0.20, 0.12)),
		key("S", 1, "lin", {
			bz = -0.19,
			by = -0.07,
			bpitch = deg(-6),
			npitch = deg(58),
			hpitch = deg(28),
			hroll = deg(-2),
			sflex = deg(-3),
			tpitch = deg(5),
		}, set("FL", 0.24), set("FR", 0.30)),
		key("F", 0.45, "out", {
			bz = -0.26,
			by = -0.05,
			bpitch = deg(9),
			npitch = deg(-10),
			hpitch = deg(-16),
			hroll = deg(-12),
			sflex = deg(-8),
			hyaw = deg(8),
			tpitch = deg(-5),
		}, set("FL", 0.24), set("FR", 0.34, 0.16)),
		key("F", 1, "inout", {
			bz = -0.27,
			by = -0.04,
			bpitch = deg(3),
			npitch = deg(2),
			hpitch = deg(-4),
			hroll = deg(-5),
			tpitch = deg(5),
		}, set("FL", 0.24), set("FR", 0.30)),
		key("R", 0.5, "inout", { bz = -0.12, by = -0.05 }, set("FL", 0.12, 0.09), set("FR", 0.30)),
		BACK,
	},
}

-- The sweep (W 0.55): the head laid over to one side, low, and slashed across and up with the whole neck and chest.
local SLASH: Action = {
	strike = 0.18,
	follow = 0.24,
	recover = 0.44,
	legs = true,
	full = true,
	keys = {
		key("A", 1, "inout", {
			bz = 0.13,
			by = -0.10,
			bpitch = deg(-7),
			byaw = deg(-5),
			syaw = deg(-12),
			npitch = deg(50),
			nyaw = deg(-30),
			hpitch = deg(30),
			hyaw = deg(-20),
			hroll = deg(26),
			tpitch = deg(30),
		}),
		key("S", 1, "in", {
			bz = -0.20,
			by = -0.07,
			bpitch = deg(-2),
			byaw = deg(3),
			syaw = deg(6),
			npitch = deg(56),
			nyaw = deg(8),
			hpitch = deg(32),
			hyaw = deg(8),
			hroll = deg(-10),
			tpitch = deg(5),
		}, set("FL", 0.24), set("FR", 0.18)),
		key("F", 0.45, "out", {
			bz = -0.22,
			by = -0.03,
			bpitch = deg(4),
			byaw = deg(6),
			syaw = deg(14),
			npitch = deg(12),
			nyaw = deg(24),
			hpitch = deg(2),
			hyaw = deg(18),
			hroll = deg(-6),
			tpitch = deg(-5),
		}, set("FL", 0.24), set("FR", 0.18)),
		key("F", 1, "inout", {
			bz = -0.20,
			by = -0.05,
			syaw = deg(8),
			npitch = deg(8),
			nyaw = deg(12),
			hyaw = deg(8),
			hroll = deg(-10),
		}, set("FL", 0.24), set("FR", 0.18)),
		key("R", 0.5, "inout", { bz = -0.09 }, set("FL", 0.12, 0.09), set("FR", 0.18)),
		BACK,
	},
}

-- The charge (Elite II, W 1.3; the server runs it the last 0.4 s): the tines levelled, a fore hoof raking the ground
-- twice, a crouch, the bound with the head held down, and the rip up at the end of it.
local AIM: Pose = { bz = 0.05, by = -0.07, bpitch = deg(-6), npitch = deg(54), hpitch = deg(30), tpitch = deg(30) }
local CHARGE: Action = {
	strike = 0.4,
	follow = 0.32,
	recover = 0.5,
	legs = true,
	travel = true,
	gait = "gallop",
	tremble = deg(0.8),
	keys = {
		key("A", 0.18, "out", AIM),
		key("A", 0.32, "inout", AIM, set("FR", 0.20, 0.24)),
		key("A", 0.46, "in", AIM, set("FR", -0.22), { npitch = deg(57) }),
		key("A", 0.60, "inout", AIM, set("FR", 0.20, 0.24)),
		key("A", 0.74, "in", AIM, set("FR", -0.22), { npitch = deg(57) }),
		key("A", 1, "inout", AIM, { bz = 0.16, by = -0.13, bpitch = deg(-9), sflex = deg(10), tpitch = deg(45) }),
		key("S", 0.3, "out", AIM, { bz = 0, by = -0.05, npitch = deg(56), travel = 0.25 }),
		key("S", 0.8, "lin", AIM, { bz = 0, by = -0.06, npitch = deg(58), hpitch = deg(32), travel = 0.8 }),
		key("S", 1, "lin", AIM, {
			bz = 0,
			by = -0.05,
			bpitch = deg(0),
			npitch = deg(54),
			hpitch = deg(26),
			travel = 1,
		}),
		key("F", 0.4, "out", {
			bz = 0.03,
			by = -0.03,
			bpitch = deg(9),
			npitch = deg(-12),
			hpitch = deg(-16),
			hroll = deg(-8),
			tpitch = deg(10),
			travel = 1,
		}, set("FL", 0.12), set("FR", 0.2), set("HL", 0.1), set("HR", 0.16)),
		key("F", 1, "inout", {
			by = -0.08,
			bpitch = deg(2),
			npitch = deg(6),
			travel = 1,
		}, set("FL", 0.12), set("FR", 0.2), set("HL", 0.1), set("HR", 0.16)),
		{ seg = "R", u = 1, ease = "inout", pose = merge(STANCE, { travel = 1 }) },
	},
}

-- Up on the hind legs and down with both fore hooves and the brow behind them (Crushing Blow, W 2.2).
local function rear(up: number, over: Pose): Pose
	return merge(HIPS, free("FL", 34, 78, 45), free("FR", 48, 92, 50), {
		bz = 0.06,
		by = -0.03 * up,
		bpitch = deg(46) * up,
		npitch = deg(18) * up,
		hpitch = deg(14) * up,
		tpitch = deg(-15),
	}, over)
end
local STOMP: Action = {
	strike = 0.24,
	follow = 0.3,
	recover = 0.5,
	legs = true,
	full = true,
	tremble = deg(0.8),
	keys = {
		key(
			"A",
			0.35,
			"inout",
			{ FLu = deg(34), FRu = deg(48), FLf = deg(78), FRf = deg(92) },
			{ bz = 0.10, by = -0.14, bpitch = deg(-8), npitch = deg(34), hpitch = deg(12), sflex = deg(8) }
		),
		{ seg = "A", u = 0.78, ease = "out", pose = flat(merge(STANCE, rear(1, {}))) },
		{
			seg = "A",
			u = 1,
			ease = "inout",
			pose = flat(merge(STANCE, rear(1.04, { npitch = deg(8), hpitch = deg(4), FLf = deg(88), FRf = deg(76) }))),
		},
		key("S", 1, "in", {
			bz = -0.18,
			by = -0.13,
			bpitch = deg(-11),
			npitch = deg(50),
			hpitch = deg(30),
			sflex = deg(6),
			tpitch = deg(35),
		}, set("FL", 0.20), set("FR", 0.26)),
		key("F", 0.35, "out", {
			bz = -0.18,
			by = -0.16,
			bpitch = deg(-13),
			npitch = deg(56),
			hpitch = deg(32),
			sflex = deg(8),
			tpitch = deg(40),
		}, set("FL", 0.20), set("FR", 0.26)),
		key(
			"F",
			1,
			"inout",
			{ bz = -0.15, by = -0.07, npitch = deg(18), hpitch = deg(4) },
			set("FL", 0.20),
			set("FR", 0.26)
		),
		key("R", 0.5, "inout", { bz = -0.07 }, set("FL", 0.1, 0.09), set("FR", 0.26)),
		BACK,
	},
}

-- Heavy Blow (Elite, W 1.8): the head goes slowly far round, the tines at the ground, and rakes the whole cone.
local RAKE: Action = {
	strike = 0.22,
	follow = 0.32,
	recover = 0.5,
	legs = true,
	full = true,
	tremble = deg(0.8),
	keys = {
		key("A", 0.3, "inout", { bz = 0.05, by = -0.08, npitch = deg(48), hpitch = deg(28), tpitch = deg(25) }),
		key("A", 1, "inout", {
			bz = 0.15,
			by = -0.12,
			bpitch = deg(-8),
			byaw = deg(-8),
			syaw = deg(-16),
			npitch = deg(52),
			nyaw = deg(-34),
			hpitch = deg(32),
			hyaw = deg(-24),
			hroll = deg(34),
			tpitch = deg(45),
		}),
		key("S", 1, "in", {
			bz = -0.24,
			by = -0.09,
			bpitch = deg(-3),
			byaw = deg(4),
			syaw = deg(8),
			npitch = deg(58),
			nyaw = deg(10),
			hpitch = deg(32),
			hyaw = deg(10),
			hroll = deg(-12),
			tpitch = deg(10),
		}, set("FL", 0.30), set("FR", 0.2)),
		key("F", 0.4, "out", {
			bz = -0.27,
			by = -0.02,
			bpitch = deg(7),
			byaw = deg(8),
			syaw = deg(18),
			npitch = deg(4),
			nyaw = deg(30),
			hpitch = deg(-8),
			hyaw = deg(22),
			hroll = deg(-30),
			tpitch = deg(-5),
		}, set("FL", 0.30), set("FR", 0.2)),
		key(
			"F",
			1,
			"inout",
			{ bz = -0.22, syaw = deg(8), npitch = deg(6), nyaw = deg(12), hroll = deg(-10) },
			set("FL", 0.30),
			set("FR", 0.2)
		),
		key("R", 0.5, "inout", { bz = -0.1 }, set("FL", 0.15, 0.09), set("FR", 0.2)),
		BACK,
	},
}

-- The leap (Pounce, W 1.4): off its haunches, the fore hooves tucked, down on them with the tines first.
local LEAP: Action = {
	strike = 0.4,
	follow = 0.3,
	recover = 0.5,
	legs = true,
	travel = true,
	tremble = deg(1),
	keys = {
		key("A", 0.6, "inout", {
			bz = 0.12,
			by = -0.16,
			bpitch = deg(-6),
			npitch = deg(30),
			hpitch = deg(14),
			sflex = deg(12),
			tpitch = deg(30),
		}),
		key("A", 1, "inout", {
			bz = 0.17,
			by = -0.20,
			bpitch = deg(-2),
			npitch = deg(36),
			hpitch = deg(16),
			sflex = deg(16),
			tpitch = deg(40),
		}, {
			-- (planted hooves do not read these: the folds the crouch already has, so the lift blends out of them)
			FLu = deg(45),
			FRu = deg(45),
			FLf = deg(65),
			FRf = deg(65),
			HLu = deg(3),
			HRu = deg(3),
			HLf = deg(49),
			HRf = deg(49),
		}),
		key("S", 0.3, "inout", free("FL", 20, 70, 50), free("FR", 30, 80, 50), {
			bz = -0.05,
			by = 0.02,
			bpitch = deg(20),
			npitch = deg(10),
			hpitch = deg(8),
			sflex = deg(-8),
			travel = 0.15,
			arc = 0.35,
		}),
		key(
			"S",
			0.6,
			"lin",
			free("FL", 36, 74, 40),
			free("FR", 46, 84, 40),
			free("HL", -42, 10, 45),
			free("HR", -36, 14, 45),
			{
				by = 0.05,
				bpitch = deg(6),
				npitch = deg(26),
				hpitch = deg(20),
				sflex = deg(-12),
				travel = 0.62,
				arc = 1,
			}
		),
		key("S", 1, "in", {
			by = -0.12,
			bpitch = deg(-10),
			npitch = deg(50),
			hpitch = deg(26),
			sflex = deg(8),
			travel = 1,
		}, set("FL", 0.06), set("FR", 0.12), set("HL", 0.12), set("HR", 0.18)),
		key("F", 0.4, "out", {
			by = -0.10,
			bpitch = deg(2),
			npitch = deg(6),
			hpitch = deg(-6),
			sflex = deg(4),
			travel = 1,
		}, set("FL", 0.06), set("FR", 0.12), set("HL", 0.12), set("HR", 0.18)),
		key(
			"F",
			1,
			"inout",
			{ by = -0.06, travel = 1 },
			set("FL", 0.06),
			set("FR", 0.12),
			set("HL", 0.12),
			set("HR", 0.18)
		),
		{ seg = "R", u = 1, ease = "inout", pose = merge(STANCE, { travel = 1 }) },
	},
}

-- The throw at a fleeing target (W 0.6 x 1.35): a scoop of the brow through the ground, flung after it.
local FLING: Action = {
	strike = 0.2,
	follow = 0.25,
	recover = 0.4,
	legs = true,
	full = true,
	keys = {
		key("A", 1, "inout", {
			bz = 0.08,
			by = -0.12,
			bpitch = deg(-12),
			npitch = deg(74),
			hpitch = deg(26),
			hroll = deg(14),
			tpitch = deg(30),
		}),
		key(
			"S",
			1,
			"in",
			{ bz = -0.06, by = -0.01, bpitch = deg(6), npitch = deg(4), hpitch = deg(-6), hroll = deg(-8) }
		),
		key(
			"F",
			0.4,
			"out",
			{ bz = -0.06, by = 0, bpitch = deg(8), npitch = deg(-14), hpitch = deg(-18), hroll = deg(-10) }
		),
		key("F", 1, "inout", { bz = -0.03, npitch = deg(4) }),
		BACK,
	},
}

-- It has seen a foe: the head thrown high, a stamp of the fore hoof (the hit), the brow down at it.
local BELL: Action = {
	strike = 0.12,
	follow = 0.3,
	recover = 0.4,
	legs = true,
	full = true,
	keys = {
		key(
			"A",
			0.6,
			"out",
			{ by = -0.01, bpitch = deg(5), npitch = deg(-14), hpitch = deg(-14), jaw = deg(14), earL = 0, earR = 0 },
			free("FR", 26, 66, 45)
		),
		key(
			"A",
			1,
			"inout",
			{ by = 0, bpitch = deg(6), npitch = deg(-16), hpitch = deg(-18), jaw = deg(18), earL = 0, earR = 0 },
			free("FR", 30, 72, 45)
		),
		key("S", 1, "in", { by = -0.06, bpitch = deg(-3), npitch = deg(10), hpitch = deg(6), jaw = deg(6) }),
		key("F", 1, "out", { by = -0.08, bpitch = deg(-5), npitch = deg(38), hpitch = deg(26), hroll = deg(6) }),
		BACK,
	},
}

-- It appears: lying low in the mist with its head down, it rises and shakes the moss from its antlers.
local SPAWN: Action = {
	strike = 0.3,
	follow = 0.45,
	recover = 0.4,
	legs = true,
	full = true,
	keys = {
		key("A", 0, "lin", { by = -0.30, bpitch = deg(-6), npitch = deg(70), hpitch = deg(24), sflex = deg(12) }),
		key("A", 1, "in", { by = -0.24, bpitch = deg(-5), npitch = deg(62), hpitch = deg(22), sflex = deg(12) }),
		key("S", 1, "out", { by = -0.02, bpitch = deg(4), npitch = deg(-10), hpitch = deg(-10) }),
		key("F", 0.33, "inout", { by = -0.03, npitch = deg(2), nyaw = deg(8), hyaw = deg(12), hroll = deg(-14) }),
		key("F", 0.66, "inout", { by = -0.03, npitch = deg(2), nyaw = deg(-8), hyaw = deg(-10), hroll = deg(12) }),
		key("F", 1, "inout", { by = -0.04, npitch = deg(6), hroll = deg(-4) }),
		BACK,
	},
}

---------------------------------------------------------------- the deaths

-- Onto its flank: `m` 1 falls to its left, -1 to its right. `ups`: the body's height at each key of the fall, measured
-- on the mesh (its lowest point on the ground). `prop`: the neck's share of the same (degrees; the antlers differ by side).
local FOLDED: Pose = {
	FLf = 1.75,
	FRf = 1.75,
	HLf = 1.55,
	HRf = 1.55,
	FLu = 0.75,
	FRu = 0.75,
	HLu = 0.05,
	HRu = 0.05,
	FLl = 1,
	FRl = 1,
	HLl = 1,
	HRl = 1,
}
-- (the same angles under hooves still planted: where the solver lets them go they do not swing through the ground)
local BENT: Pose = {}
for _, name in { "FLf", "FRf", "HLf", "HRf", "FLu", "FRu", "HLu", "HRu" } do
	BENT[name] = FOLDED[name]
end
local function fall(m: number, ups: { number }, prop: number): Action
	local near, far = if m > 0 then "L" else "R", if m > 0 then "R" else "L"
	-- lying: the legs loose along the ground, the neck stretched ahead, the head on its cheek
	local loose: Pose = {
		["F" .. near .. "u"] = deg(28),
		["F" .. far .. "u"] = deg(10),
		["H" .. near .. "u"] = deg(-22),
		["H" .. far .. "u"] = deg(-6),
		["F" .. near .. "f"] = deg(48),
		["F" .. far .. "f"] = deg(26),
		["H" .. near .. "f"] = deg(26),
		["H" .. far .. "f"] = deg(40),
		["F" .. near .. "p"] = deg(25),
		["F" .. far .. "p"] = deg(30),
		["H" .. near .. "p"] = deg(20),
		["H" .. far .. "p"] = deg(25),
		["F" .. near .. "o"] = deg(-8),
		["F" .. far .. "o"] = deg(-12),
		["H" .. near .. "o"] = deg(-7),
		["H" .. far .. "o"] = deg(-14),
	}
	local n = 0
	local function roll(seg: string, u: number, ease: string, over: number, open: number, more: Pose): Key
		n += 1
		local pose: Pose = {
			by = ups[n],
			broll = deg(over) * m,
			bpitch = deg(-4),
			npitch = deg(30),
			hpitch = deg(-4),
			earL = deg(30),
			earR = deg(30),
			tpitch = deg(-10),
		}
		for name, v in FOLDED do
			pose[name] = v * (1 - open) + (loose[name] or 0) * open
		end
		for name, v in loose do
			if FOLDED[name] == nil then
				pose[name] = v * open
			end
		end
		for name, v in more do
			pose[name] = if name == "nyaw" or name == "hyaw" or name == "hroll" then v * m else v
		end
		return { seg = seg, u = u, ease = ease, pose = pose }
	end
	return {
		strike = 0.14,
		follow = 0.85,
		recover = 0.6,
		legs = true,
		full = true,
		hold = true,
		keys = {
			-- the blow goes through it: the head flung up
			key(
				"S",
				1,
				"out",
				{ bz = 0.08, by = -0.04, bpitch = deg(8), npitch = deg(-14), hpitch = deg(-22), jaw = deg(14) }
			),
			-- the legs give, the fore ones first
			key(
				"F",
				0.2,
				"inout",
				BENT,
				{ bz = 0.06, by = -0.26, bpitch = deg(-9), npitch = deg(4), hpitch = deg(-4), jaw = deg(8) }
			),
			key(
				"F",
				0.29,
				"lin",
				BENT,
				{ bz = 0.05, by = -0.40, bpitch = deg(-11), npitch = deg(12), hpitch = deg(6), jaw = deg(5) }
			),
			roll("F", 0.40, "lin", 3, 0, { bpitch = deg(-11), npitch = deg(20), hpitch = deg(12) }),
			roll("F", 0.55, "lin", 12, 0, { bpitch = deg(-7), npitch = deg(26), hpitch = deg(10) }),
			roll("F", 0.72, "lin", 36, 0.05, { npitch = deg(24), nyaw = deg(-6) }),
			roll("F", 0.86, "lin", 66, 0.35, { npitch = deg(22), nyaw = deg(-14), hroll = deg(-8) }),
			roll(
				"F",
				1,
				"lin",
				90,
				0.8,
				{ npitch = deg(22), nyaw = deg(-37 - prop), hpitch = deg(12), hroll = deg(-22) }
			),
			-- the legs settle, the head comes to rest on its cheek, propped by an antler
			roll("R", 0.4, "out", 87, 0.95, {
				npitch = deg(25),
				nyaw = deg(-32 - prop),
				hpitch = deg(18),
				hroll = deg(-28),
				HLf = deg(20),
				HRf = deg(30),
			}),
			roll(
				"R",
				1,
				"inout",
				88,
				1,
				{ npitch = deg(25), nyaw = deg(-32 - prop), hpitch = deg(20), hroll = deg(-30) }
			),
		},
	}
end

---------------------------------------------------------------- at rest

-- It listens: up, still, the ears turning one after the other, the head after them.
local LISTEN: Action = {
	strike = 0.35,
	follow = 2.2,
	recover = 0.7,
	keys = {
		still(
			"S",
			1,
			"out",
			{ npitch = deg(-8), hpitch = deg(-3), hyaw = deg(16), nyaw = deg(8), earL = deg(-22), earR = deg(10) }
		),
		still(
			"F",
			0.3,
			"inout",
			{ npitch = deg(-8), hpitch = deg(-3), hyaw = deg(18), nyaw = deg(9), earL = deg(8), earR = deg(-24) }
		),
		still(
			"F",
			0.45,
			"inout",
			{ npitch = deg(-9), hpitch = deg(-3), hyaw = deg(-24), nyaw = deg(-16), earL = deg(-10), earR = deg(-24) }
		),
		still(
			"F",
			0.8,
			"inout",
			{ npitch = deg(-8), hpitch = deg(-2), hyaw = deg(-25), nyaw = deg(-16), earL = deg(20), earR = deg(-20) }
		),
		still(
			"F",
			1,
			"inout",
			{ npitch = deg(-6), hpitch = deg(0), hyaw = deg(-18), nyaw = deg(-12), earL = deg(-15) }
		),
		{ seg = "R", u = 1, ease = "inout", pose = REST },
	},
}

-- It lowers its head to the ground, one fore leg set ahead, moves the muzzle over the moss, stops, comes up.
local function low(more: Pose): Pose
	return merge(HIPS, set("FL", 0.16), set("FR", -0.10), {
		by = -0.13,
		bpitch = deg(-15),
		sflex = deg(4),
		npitch = deg(86),
		hpitch = deg(-16),
	}, more)
end
local GRAZE: Action = {
	strike = 0.9,
	follow = 2.4,
	recover = 1.0,
	legs = true,
	full = true,
	keys = {
		still(
			"S",
			0.45,
			"inout",
			HIPS,
			set("FL", 0.12, 0.08),
			set("FR", -0.04),
			{ by = -0.05, bpitch = deg(-4), npitch = deg(32) }
		),
		still("S", 1, "inout", low({})),
		still("F", 0.2, "inout", low({ hyaw = deg(9), hpitch = deg(-10) })),
		still("F", 0.4, "inout", low({ hyaw = deg(-8), nyaw = deg(-4), hpitch = deg(-15) })),
		still("F", 0.55, "inout", low({ npitch = deg(74), hpitch = deg(-26), earL = deg(-18), earR = deg(-22) })),
		still(
			"F",
			0.8,
			"inout",
			low({ npitch = deg(74), hpitch = deg(-26), hyaw = deg(12), earL = deg(10), earR = deg(-22) })
		),
		still("F", 1, "inout", low({ npitch = deg(82), hpitch = deg(-18) })),
		still(
			"R",
			0.6,
			"inout",
			HIPS,
			set("FL", 0.08, 0.07),
			set("FR", -0.06),
			{ by = -0.04, bpitch = deg(-3), npitch = deg(16) }
		),
		{ seg = "R", u = 1, ease = "inout", pose = REST },
	},
}

-- A shake of the antlers, the moss and the ruff swinging after.
local SHAKE: Action = {
	strike = 0.25,
	follow = 0.6,
	recover = 0.4,
	keys = {
		still(
			"S",
			1,
			"out",
			{ npitch = deg(14), hpitch = deg(8), nyaw = deg(6), hyaw = deg(8), hroll = deg(-12), earL = deg(18) }
		),
		still(
			"F",
			0.25,
			"inout",
			{ npitch = deg(14), hpitch = deg(6), nyaw = deg(-6), hyaw = deg(-8), hroll = deg(13), earR = deg(18) }
		),
		still(
			"F",
			0.5,
			"inout",
			{ npitch = deg(11), hpitch = deg(4), nyaw = deg(5), hyaw = deg(6), hroll = deg(-10), earL = deg(14) }
		),
		still("F", 0.75, "inout", { npitch = deg(8), hpitch = deg(2), nyaw = deg(-3), hyaw = deg(-4), hroll = deg(7) }),
		still("F", 1, "inout", { npitch = deg(4), hroll = deg(-2) }),
		{ seg = "R", u = 1, ease = "inout", pose = REST },
	},
}

return {
	gaits = { walk = WALK, trot = TROT, gallop = BOUND },
	thresholds = { trot = 1.65, gallop = 2.75 },
	serverGait = true, -- an Elite is bigger at the same pace: the gait is the server's, not the speed's
	stance = STANCE,
	calm = { npitch = deg(10), hpitch = deg(4) },
	idle = { tail = deg(-4) },
	ground = REST,
	tailBones = 1,
	trunk = { hz = 1.4, damp = 0.25, gain = 0.5, arm = 0.5, height = 0.6 },
	basic = { "hook", "slash" },
	abilities = {
		charge = "charge",
		heavyBlow = "rake",
		crush = "stomp",
		pounce = "leap",
		slam = "stomp",
		leap = "leap",
	},
	throw = "fling",
	death = { "deathL", "deathR" },
	aggro = "bell",
	spawn = "spawn",
	fidgets = { "listen", "graze", "listen", "shake" },
	fidgetEvery = { 4, 9 },
	rate = 0.05,
	flinch = {
		front = { bz = 0.08, bpitch = deg(5), npitch = deg(-12), hpitch = deg(-10), earL = deg(20), earR = deg(20) },
		back = { bz = -0.06, by = -0.04, bpitch = deg(-4), sflex = deg(8), npitch = deg(-8), tpitch = deg(-20) },
		left = { broll = deg(-5), bx = 0.06, syaw = deg(-7), nyaw = deg(6), hyaw = deg(12), hroll = deg(8) },
		right = { broll = deg(5), bx = -0.06, syaw = deg(7), nyaw = deg(-6), hyaw = deg(-12), hroll = deg(-8) },
	},
	actions = {
		hook = HOOK,
		slash = SLASH,
		charge = CHARGE,
		stomp = STOMP,
		rake = RAKE,
		leap = LEAP,
		fling = FLING,
		bell = BELL,
		spawn = SPAWN,
		deathL = fall(1, { -0.441, -0.448, -0.464, -0.57, -0.784, -0.788, -0.786 }, -5),
		deathR = fall(-1, { -0.446, -0.445, -0.462, -0.608, -0.786, -0.789, -0.787 }, 3.5),
		listen = LISTEN,
		graze = GRAZE,
		shake = SHAKE,
	},
}
