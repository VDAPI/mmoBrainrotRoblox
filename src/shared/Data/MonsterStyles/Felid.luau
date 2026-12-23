--!strict
-- The cats (lynx, snowLeopard): Data/QuadStyles `felid` (`a`, in the game) and `felidB` (the other version for rating),
-- 2026-12-23. The controls are Logic/QuadPose's (angles in radians, distances in leg lengths).
-- * They stalk: the body slung low between the shoulder blades, the head under the line of the back, long soft steps
--   that stay on their prints; the chase is a bounding gallop driven by the back (arched as the hind feet reach past
--   the fore feet, hollow in the flight).
-- * The blows: the right paw, the left paw, a bite, in turn; the leap from a deep crouch with the rump's wiggle.
-- * Every pose stands on planted feet (`<leg>k` 1) unless a leg is let go with `free`.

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

local FEET: Pose = { FLk = 1, FRk = 1, HLk = 1, HRk = 1, FLl = 1, FRl = 1, HLl = 1, HRl = 1 }

-- A leg off the ground (degrees): swing forward, fold, paw curl, out to the side.
local function free(leg: string, u: number, f: number, p: number?, o: number?): Pose
	return {
		[leg .. "k"] = 0,
		[leg .. "l"] = 0.25,
		[leg .. "u"] = deg(u),
		[leg .. "f"] = deg(f),
		[leg .. "p"] = deg(p or 0),
		[leg .. "o"] = deg(o or 0),
	}
end
-- A foot held on another spot: up, back, to the right (leg lengths from its rest point).
local function foot(leg: string, y: number, z: number, x: number?): Pose
	return { [leg .. "y"] = y, [leg .. "z"] = z, [leg .. "x"] = x or 0 }
end

-- Turns of the body are about the hips (a rear lifts the front off planted hind feet).
local HIPS: Pose = { bpy = 0.95, bpz = 0.6 }

-- The fighting stance: low, the head sunk between the shoulders with the eyes level, the ears half back.
local STANCE: Pose = merge(FEET, HIPS, {
	by = -0.13,
	bpitch = deg(-2),
	sflex = deg(6),
	npitch = deg(24),
	hpitch = deg(-20),
	earL = deg(14),
	earR = deg(14),
	tpitch = deg(-8),
})
-- Standing at ease.
local REST: Pose = merge(FEET, { by = -0.02, npitch = deg(8), hpitch = deg(-6) })

local function s(...: Pose): Pose
	return merge(STANCE, ...)
end
-- The soles of the planted paws laid flat again under a tilted chest and pelvis (the spine's shares of
-- Data/MonsterRigs/lynx: the chest takes half of the flex, the pelvis 0.6 of it the other way).
local function flat(pose: Pose): Pose
	local pitch, flex = pose.bpitch or 0, pose.sflex or 0
	local out = table.clone(pose)
	for _, leg in { "FL", "FR", "HL", "HR" } do
		if pose[leg .. "k"] == 1 then
			out[leg .. "p"] = (pose[leg .. "p"] or 0)
				+ pitch
				- (if string.sub(leg, 1, 1) == "F" then 0.5 else -0.6) * flex
		end
	end
	return out
end
local function key(seg: string, u: number, ease: string, pose: Pose): MotionTimeline.Key
	return { seg = seg, u = u, ease = ease, pose = flat(pose) }
end

-- The same action on the other side.
local SWAP = { FL = "FR", FR = "FL", HL = "HR", HR = "HL" }
local TURNED: { [string]: boolean } = {
	hyaw = true,
	nyaw = true,
	hroll = true,
	byaw = true,
	broll = true,
	syaw = true,
	bx = true,
	bpx = true,
	tyaw = true,
}
local function mirrored(action: Action): Action
	local out: Action = table.clone(action)
	out.keys = {}
	for i, k in action.keys do
		local pose: Pose = {}
		for name, v in k.pose do
			local leg = SWAP[string.sub(name, 1, 2)]
			if leg then
				local c = string.sub(name, 3)
				pose[leg .. c] = if c == "x" then -v else v
			elseif name == "earL" then
				pose.earR = v
			elseif name == "earR" then
				pose.earL = v
			else
				pose[name] = if TURNED[name] then -v else v
			end
		end
		out.keys[i] = { seg = k.seg, u = k.u, ease = k.ease, pose = pose }
	end
	return out
end

local EARS_FLAT: Pose = { earL = deg(64), earR = deg(64) }
local function jaw(d: number): Pose
	return { jaw = deg(d) }
end

---------------------------------------------------------------- the blows

-- The right paw (W 0.55): the weight sinks onto the haunches and the left side while the paw is cocked out beside the
-- ear, then the whole front springs up and over it: the paw rakes down and across onto the target as it lands on the hit,
-- the body follows it round, a step back to the stance.
local SWAT: Action = {
	strike = 0.15,
	follow = 0.2,
	recover = 0.4,
	legs = true,
	full = true,
	sided = true,
	keys = {
		key(
			"A",
			0.4,
			"out",
			s(EARS_FLAT, jaw(10), {
				bz = 0.13,
				by = -0.2,
				bx = -0.05,
				bpitch = deg(2),
				sflex = deg(14),
				broll = deg(3),
				npitch = deg(20),
				hpitch = deg(-16),
			}, free("FR", 14, 40, 20, 6))
		),
		key(
			"A",
			1,
			"inout",
			s(EARS_FLAT, jaw(16), {
				bz = 0.15,
				by = -0.14,
				bx = -0.09,
				bpitch = deg(17),
				sflex = deg(12),
				broll = deg(9),
				byaw = deg(-9),
				syaw = deg(-10),
				npitch = deg(10),
				hpitch = deg(-2),
				nyaw = deg(8),
				hyaw = deg(8),
			}, free("FR", 74, 84, 30, 44))
		),
		key(
			"S",
			0.5,
			"in",
			s(EARS_FLAT, jaw(24), {
				bz = -0.2,
				by = -0.02,
				bx = -0.05,
				bpitch = deg(15),
				sflex = deg(-10),
				broll = deg(3),
				byaw = deg(-2),
				npitch = deg(14),
				hpitch = deg(-8),
			}, free("FR", 88, 22, -20, 14), foot("FL", 0.05, -0.12))
		),
		key(
			"S",
			1,
			"lin",
			s(EARS_FLAT, jaw(26), {
				bz = -0.42,
				by = -0.1,
				bpitch = deg(5),
				sflex = deg(-14),
				broll = deg(-7),
				byaw = deg(9),
				syaw = deg(10),
				npitch = deg(24),
				hpitch = deg(-16),
			}, free("FR", 60, 2, -10, -14), foot("FL", 0, -0.3), foot("HR", 0, -0.12))
		),
		key(
			"F",
			0.5,
			"out",
			s(EARS_FLAT, jaw(10), {
				bz = -0.46,
				by = -0.2,
				bpitch = deg(-4),
				sflex = deg(-4),
				broll = deg(-9),
				byaw = deg(14),
				syaw = deg(14),
				npitch = deg(30),
				hpitch = deg(-18),
				hyaw = deg(-14),
			}, foot("FR", 0, -0.4, -0.2), foot("FL", 0, -0.3), foot("HR", 0, -0.12))
		),
		key(
			"F",
			1,
			"inout",
			s({
				bz = -0.4,
				by = -0.18,
				bpitch = deg(-3),
				broll = deg(-4),
				byaw = deg(8),
				syaw = deg(8),
				hyaw = deg(-10),
			}, foot("FR", 0, -0.38, -0.16), foot("FL", 0, -0.3), foot("HR", 0, -0.12))
		),
		key(
			"R",
			0.35,
			"inout",
			s({ bz = -0.22 }, foot("FR", 0, -0.33, -0.1), foot("FL", 0.1, -0.12), foot("HR", 0, -0.12))
		),
		key("R", 0.7, "inout", s({ bz = -0.06 }, foot("FR", 0.1, -0.12), foot("FL", 0, 0), foot("HR", 0.06, -0.05))),
		key("R", 1, "inout", STANCE),
	},
}

-- The bite (W 0.55): the head draws back into the shoulders, the hind legs drive the body out low over the fore feet and
-- the jaws close on the hit; a tearing shake.
local BITE: Action = {
	strike = 0.17,
	follow = 0.26,
	recover = 0.36,
	legs = true,
	full = true,
	keys = {
		key(
			"A",
			1,
			"out",
			s(EARS_FLAT, jaw(12), {
				bz = 0.24,
				by = -0.26,
				bpitch = deg(2),
				sflex = deg(26),
				npitch = deg(2),
				hpitch = deg(4),
			})
		),
		key(
			"S",
			0.65,
			"in",
			s(EARS_FLAT, jaw(30), {
				bz = -0.36,
				by = -0.08,
				bpitch = deg(5),
				sflex = deg(-14),
				npitch = deg(24),
				hpitch = deg(-26),
			}, foot("FL", 0.12, -0.3), foot("FR", 0.12, -0.3))
		),
		key(
			"S",
			1,
			"out",
			s(EARS_FLAT, {
				bz = -0.55,
				by = -0.17,
				bpitch = deg(-5),
				sflex = deg(-10),
				npitch = deg(46),
				hpitch = deg(-14),
			}, foot("FL", 0, -0.42), foot("FR", 0, -0.42))
		),
		key(
			"F",
			0.35,
			"inout",
			s(EARS_FLAT, {
				bz = -0.46,
				by = -0.22,
				bpitch = deg(-4),
				npitch = deg(36),
				hpitch = deg(-8),
				nyaw = deg(12),
				hyaw = deg(16),
				hroll = deg(14),
				syaw = deg(5),
			}, foot("FL", 0, -0.42), foot("FR", 0, -0.42))
		),
		key(
			"F",
			0.75,
			"inout",
			s(EARS_FLAT, {
				bz = -0.4,
				by = -0.22,
				bpitch = deg(-4),
				npitch = deg(34),
				hpitch = deg(-8),
				nyaw = deg(-12),
				hyaw = deg(-16),
				hroll = deg(-14),
				syaw = deg(-5),
			}, foot("FL", 0, -0.42), foot("FR", 0, -0.42))
		),
		key("R", 0.35, "inout", s({ bz = -0.22 }, foot("FL", 0.1, -0.2), foot("FR", 0, -0.42))),
		key("R", 0.7, "inout", s({ bz = -0.08 }, foot("FR", 0.1, -0.14))),
		key("R", 1, "inout", STANCE),
	},
}

-- (version b's first blow) Both paws: a hop up on the hind legs, both fore paws high, slammed down onto the target.
local HAMMER: Action = {
	strike = 0.17,
	follow = 0.22,
	recover = 0.4,
	legs = true,
	full = true,
	keys = {
		key(
			"A",
			0.35,
			"out",
			s(EARS_FLAT, jaw(8), { bz = 0.12, by = -0.26, bpitch = deg(-2), sflex = deg(20), npitch = deg(16) })
		),
		key(
			"A",
			1,
			"inout",
			s(EARS_FLAT, jaw(18), {
				bz = 0.06,
				by = 0.06,
				bpitch = deg(46),
				sflex = deg(4),
				npitch = deg(38),
				hpitch = deg(6),
			}, free("FL", 48, 88, 40, 14), free("FR", 56, 80, 40, 14))
		),
		key(
			"S",
			0.5,
			"in",
			s(EARS_FLAT, jaw(28), {
				bz = -0.26,
				by = 0.08,
				bpitch = deg(34),
				sflex = deg(-10),
				npitch = deg(36),
				hpitch = deg(2),
			}, free("FL", 74, 24, -10, 6), free("FR", 80, 20, -10, 6))
		),
		key(
			"S",
			1,
			"lin",
			s(EARS_FLAT, jaw(24), {
				bz = -0.5,
				by = -0.08,
				bpitch = deg(6),
				sflex = deg(-6),
				npitch = deg(30),
				hpitch = deg(-14),
			}, free("FL", 52, 2, -10, -4), free("FR", 56, 2, -10, -4), foot("HL", 0, -0.15), foot("HR", 0, -0.15))
		),
		key(
			"F",
			0.45,
			"out",
			s(EARS_FLAT, {
				bz = -0.48,
				by = -0.27,
				bpitch = deg(-7),
				sflex = deg(10),
				npitch = deg(34),
				hpitch = deg(-12),
			}, foot("FL", 0, -0.48), foot("FR", 0, -0.52), foot("HL", 0, -0.15), foot("HR", 0, -0.15))
		),
		key(
			"F",
			1,
			"inout",
			s(
				{ bz = -0.42, by = -0.2, hyaw = deg(8) },
				foot("FL", 0, -0.48),
				foot("FR", 0, -0.52),
				foot("HL", 0, -0.15),
				foot("HR", 0, -0.15)
			)
		),
		key(
			"R",
			0.35,
			"inout",
			s(
				{ bz = -0.24 },
				foot("FL", 0.1, -0.25),
				foot("FR", 0, -0.52),
				foot("HL", 0, -0.15),
				foot("HR", 0.07, -0.08)
			)
		),
		key("R", 0.7, "inout", s({ bz = -0.08 }, foot("FR", 0.1, -0.2), foot("HL", 0.07, -0.08))),
		key("R", 1, "inout", STANCE),
	},
}

---------------------------------------------------------------- the leap

-- Flat in the grass, the rump up and wiggling as the hind feet find their grip (`wiggle` degrees), then the spring off
-- the hind legs: stretched in the flight, the fore paws land on the target on the hit and the back takes the landing.
local function pounce(strike: number, wiggle: number): Action
	local function low(side: number, deep: number): Pose
		return s(EARS_FLAT, {
			by = -0.33 - 0.03 * deep,
			bz = 0.1 + 0.05 * deep,
			bpitch = deg(-7),
			sflex = deg(16 + 6 * deep),
			byaw = deg(wiggle * side),
			syaw = deg(-wiggle * 1.4 * side),
			broll = deg(wiggle * 0.5 * side),
			bx = 0.03 * side,
			npitch = deg(26),
			hpitch = deg(-17),
			tpitch = deg(10),
			tyaw = deg(-14 * side),
		}, foot(if side > 0 then "HL" else "HR", if side == 0 then 0 else 0.03, 0))
	end
	return {
		strike = strike,
		follow = 0.28,
		recover = 0.42,
		legs = true,
		full = true,
		travel = true,
		keys = {
			key("A", 0.28, "out", low(0, 0)),
			key("A", 0.42, "inout", low(1, 0.2)),
			key("A", 0.54, "inout", low(-1, 0.4)),
			key("A", 0.66, "inout", low(1, 0.6)),
			key("A", 0.78, "inout", low(-0.7, 0.8)),
			key("A", 1, "inout", low(0, 1)),
			key(
				"S",
				0.16,
				"in",
				s(EARS_FLAT, jaw(12), {
					by = -0.02,
					bz = -0.1,
					bpitch = deg(24),
					sflex = deg(-18),
					npitch = deg(24),
					hpitch = deg(-4),
					travel = 0.05,
				}, free("FL", 30, 60, 30, 0), free("FR", 38, 66, 30, 0), foot("HL", 0.02, 0.05), foot(
					"HR",
					0.02,
					0.05
				))
			),
			key(
				"S",
				0.45,
				"lin",
				s(
					EARS_FLAT,
					jaw(22),
					{
						bpitch = deg(14),
						sflex = deg(-24),
						npitch = deg(30),
						hpitch = deg(-14),
						travel = 0.42,
						arc = 0.95,
					},
					free("FL", 66, 28, 10, 5),
					free("FR", 74, 20, 10, 5),
					free("HL", -62, 8, 20, 3),
					free("HR", -56, 12, 20, 3)
				)
			),
			key(
				"S",
				0.75,
				"lin",
				s(
					EARS_FLAT,
					jaw(28),
					{
						bpitch = deg(-6),
						sflex = deg(-4),
						npitch = deg(24),
						hpitch = deg(-12),
						travel = 0.76,
						arc = 0.68,
					},
					free("FL", 72, 6, -14, 5),
					free("FR", 78, 4, -14, 5),
					free("HL", -10, 50, 20, 5),
					free("HR", -4, 54, 20, 5)
				)
			),
			key(
				"S",
				1,
				"lin",
				s(EARS_FLAT, jaw(20), {
					by = -0.04,
					bpitch = deg(-15),
					sflex = deg(20),
					npitch = deg(28),
					hpitch = deg(-8),
					travel = 1,
				}, foot("FL", 0, -0.12), foot("FR", 0, -0.2), free("HL", 40, 60, 10, 8), free("HR", 44, 62, 10, 8))
			),
			key(
				"F",
				0.4,
				"out",
				s(EARS_FLAT, {
					by = -0.32,
					bz = -0.08,
					bpitch = deg(-6),
					sflex = deg(28),
					npitch = deg(32),
					hpitch = deg(-10),
					travel = 1,
				}, foot("FL", 0, -0.12), foot("FR", 0, -0.2), foot("HL", 0, -0.25), foot("HR", 0, -0.3))
			),
			key(
				"F",
				1,
				"inout",
				s({
					by = -0.22,
					sflex = deg(14),
					hyaw = deg(8),
					travel = 1,
				}, foot("FL", 0, -0.12), foot("FR", 0, -0.2), foot("HL", 0, -0.25), foot("HR", 0, -0.3))
			),
			key(
				"R",
				0.4,
				"inout",
				s(
					{ by = -0.15, travel = 1 },
					foot("FL", 0, -0.12),
					foot("FR", 0.09, -0.1),
					foot("HL", 0.08, -0.12),
					foot("HR", 0, -0.3)
				)
			),
			key("R", 0.75, "inout", s({ travel = 1 }, foot("FL", 0.07, -0.05), foot("HR", 0.08, -0.12))),
			key("R", 1, "inout", s({ travel = 1 })),
		},
	}
end

---------------------------------------------------------------- the Elites' blows

-- Heavy Blow (W 1.8): half up on the haunches, the paw drawn far back and weaving, then a rake right across the cone.
local HEAVY: Action = {
	strike = 0.16,
	follow = 0.32,
	recover = 0.45,
	legs = true,
	full = true,
	sided = true,
	tremble = deg(0.8),
	keys = {
		key("A", 0.2, "out", s(EARS_FLAT, jaw(8), { bz = 0.14, by = -0.28, sflex = deg(20) })),
		key(
			"A",
			0.5,
			"inout",
			s(EARS_FLAT, jaw(24), {
				bz = 0.12,
				by = -0.08,
				bx = -0.1,
				bpitch = deg(27),
				broll = deg(8),
				byaw = deg(-14),
				syaw = deg(-14),
				npitch = deg(18),
				nyaw = deg(12),
				hyaw = deg(12),
			}, free("FR", 70, 80, 30, 46), foot("FL", 0.1, 0.02))
		),
		key(
			"A",
			1,
			"inout",
			s(EARS_FLAT, jaw(30), {
				bz = 0.17,
				by = -0.12,
				bx = -0.11,
				bpitch = deg(31),
				broll = deg(11),
				byaw = deg(-20),
				syaw = deg(-18),
				npitch = deg(20),
				nyaw = deg(16),
				hyaw = deg(16),
			}, free("FR", 80, 86, 34, 58), foot("FL", 0.16, 0.05))
		),
		key(
			"S",
			1,
			"in",
			s(EARS_FLAT, jaw(26), {
				bz = -0.42,
				by = -0.12,
				bpitch = deg(5),
				sflex = deg(-14),
				broll = deg(-9),
				byaw = deg(14),
				syaw = deg(14),
				npitch = deg(24),
				hpitch = deg(-14),
			}, free("FR", 60, 2, -10, -16), foot("FL", 0, -0.32), foot("HR", 0, -0.18))
		),
		key(
			"F",
			0.35,
			"out",
			s(EARS_FLAT, jaw(12), {
				bz = -0.46,
				by = -0.24,
				bpitch = deg(-5),
				broll = deg(-13),
				byaw = deg(24),
				syaw = deg(18),
				npitch = deg(30),
				hyaw = deg(-22),
			}, foot("FR", 0, -0.42, -0.26), foot("FL", 0, -0.32), foot("HR", 0, -0.18))
		),
		key(
			"F",
			1,
			"inout",
			s(
				{ bz = -0.4, by = -0.2, byaw = deg(12), syaw = deg(10), hyaw = deg(-14) },
				foot("FR", 0, -0.4, -0.2),
				foot("FL", 0, -0.32),
				foot("HR", 0, -0.18)
			)
		),
		key(
			"R",
			0.35,
			"inout",
			s({ bz = -0.22 }, foot("FR", 0, -0.35, -0.1), foot("FL", 0.1, -0.14), foot("HR", 0, -0.18))
		),
		key("R", 0.7, "inout", s({ bz = -0.06 }, foot("FR", 0.1, -0.12), foot("HR", 0.06, -0.06))),
		key("R", 1, "inout", STANCE),
	},
}

-- Crush (W 2.2): up on the hind legs, the fore paws spread high, a long hold, then both slammed down.
local CRUSH: Action = {
	strike = 0.16,
	follow = 0.32,
	recover = 0.5,
	legs = true,
	full = true,
	tremble = deg(1),
	keys = {
		key("A", 0.16, "out", s(EARS_FLAT, { bz = 0.16, by = -0.3, bpitch = deg(-4), sflex = deg(22) })),
		key(
			"A",
			0.45,
			"inout",
			s(EARS_FLAT, jaw(26), {
				bz = 0.02,
				by = 0.1,
				bpitch = deg(58),
				npitch = deg(46),
				hpitch = deg(8),
			}, free("FL", 52, 74, 35, 22), free("FR", 60, 68, 35, 22))
		),
		key(
			"A",
			1,
			"inout",
			s(EARS_FLAT, jaw(32), {
				bz = 0.06,
				by = 0.12,
				bpitch = deg(64),
				npitch = deg(44),
				hpitch = deg(8),
			}, free("FL", 66, 64, 40, 28), free("FR", 72, 60, 40, 28))
		),
		key(
			"S",
			1,
			"in",
			s(EARS_FLAT, jaw(24), {
				bz = -0.4,
				by = -0.12,
				bpitch = deg(2),
				npitch = deg(28),
				hpitch = deg(-12),
			}, foot("FL", 0.02, -0.42), foot("FR", 0.02, -0.46))
		),
		key(
			"F",
			0.35,
			"out",
			s(
				EARS_FLAT,
				{ bz = -0.38, by = -0.3, bpitch = deg(-7), sflex = deg(16), npitch = deg(32) },
				foot("FL", 0, -0.42),
				foot("FR", 0, -0.46)
			)
		),
		key("F", 1, "inout", s({ bz = -0.34, by = -0.2 }, foot("FL", 0, -0.42), foot("FR", 0, -0.46))),
		key("R", 0.4, "inout", s({ bz = -0.18 }, foot("FL", 0.1, -0.2), foot("FR", 0, -0.46))),
		key("R", 0.75, "inout", s({ bz = -0.05 }, foot("FR", 0.1, -0.16))),
		key("R", 1, "inout", STANCE),
	},
}

-- The throw: the right paw scoops up from the ground and flicks forward.
local FLICK: Action = {
	strike = 0.14,
	follow = 0.22,
	recover = 0.4,
	legs = true,
	full = true,
	keys = {
		key(
			"A",
			0.5,
			"out",
			s(
				EARS_FLAT,
				{ bz = 0.12, by = -0.24, sflex = deg(14), byaw = deg(-6), npitch = deg(30) },
				foot("FR", 0, 0.18, 0.06)
			)
		),
		key(
			"A",
			1,
			"inout",
			s(
				EARS_FLAT,
				jaw(14),
				{ bz = 0.15, by = -0.16, bpitch = deg(14), broll = deg(5), byaw = deg(-10), nyaw = deg(8) },
				free("FR", 6, 96, 50, 14)
			)
		),
		key(
			"S",
			1,
			"in",
			s(
				EARS_FLAT,
				jaw(24),
				{ bz = -0.18, by = -0.08, bpitch = deg(10), sflex = deg(-10), byaw = deg(7) },
				free("FR", 84, 4, -30, -4)
			)
		),
		key("F", 1, "out", s({ bz = -0.18, by = -0.16, byaw = deg(5) }, free("FR", 50, 8, 0, -6))),
		key("R", 0.45, "inout", s({ bz = -0.06 }, foot("FR", 0.04, -0.12))),
		key("R", 1, "inout", STANCE),
	},
}

---------------------------------------------------------------- the first sight, the spawn

-- The hiss: the back shot up in an arch, the head drawn in, the ears flat, the jaws wide, a spit forward.
local HISS: Action = {
	strike = 0.12,
	follow = 0.35,
	recover = 0.35,
	keys = {
		key(
			"A",
			1,
			"out",
			s(
				EARS_FLAT,
				jaw(10),
				{ by = 0.03, bz = 0.12, sflex = deg(52), npitch = deg(18), hpitch = deg(-6), tpitch = deg(18) }
			)
		),
		key(
			"S",
			1,
			"in",
			s(
				EARS_FLAT,
				jaw(32),
				{ by = -0.02, bz = -0.08, sflex = deg(40), npitch = deg(30), hpitch = deg(-26), tpitch = deg(22) }
			)
		),
		key(
			"F",
			0.5,
			"inout",
			s(EARS_FLAT, jaw(28), {
				by = -0.02,
				bz = -0.05,
				sflex = deg(44),
				npitch = deg(28),
				hpitch = deg(-24),
				hyaw = deg(5),
				hroll = deg(4),
			})
		),
		key(
			"F",
			1,
			"inout",
			s(EARS_FLAT, jaw(20), { by = -0.05, sflex = deg(20), npitch = deg(26), hpitch = deg(-20), hyaw = deg(-4) })
		),
		key("R", 1, "inout", STANCE),
	},
}

local SPAWN: Action = {
	strike = 0.25,
	follow = 0.3,
	recover = 0.4,
	keys = {
		key("A", 0, "out", merge(FEET, EARS_FLAT, { by = -0.42, sflex = deg(20), npitch = deg(44), hpitch = deg(6) })),
		key("S", 1, "inout", merge(FEET, { by = -0.02, sflex = deg(-6), npitch = deg(4), hpitch = deg(-8) })),
		key(
			"F",
			0.35,
			"inout",
			merge(FEET, { by = -0.02, hyaw = deg(10), hroll = deg(14), nyaw = deg(6), broll = deg(2), earL = deg(24) })
		),
		key(
			"F",
			0.7,
			"inout",
			merge(
				FEET,
				{ by = -0.02, hyaw = deg(-10), hroll = deg(-14), nyaw = deg(-6), broll = deg(-2), earR = deg(24) }
			)
		),
		key("R", 1, "inout", REST),
	},
}

---------------------------------------------------------------- idle

local function r(...: Pose): Pose
	return merge(REST, ...)
end
-- The long stretch: the fore paws out, the chest to the ground, the rump high; then back up over the fore legs.
local STRETCH: Action = {
	strike = 0.5,
	follow = 1.1,
	recover = 0.7,
	keys = {
		key(
			"S",
			1,
			"inout",
			r({
				bz = 0.18,
				by = -0.2,
				bpitch = deg(-15),
				sflex = deg(-16),
				npitch = deg(-6),
				hpitch = deg(-4),
				earL = deg(20),
				earR = deg(20),
			}, foot("FL", 0, -0.32), foot("FR", 0, -0.38))
		),
		key(
			"F",
			0.6,
			"inout",
			r(jaw(26), {
				bz = 0.24,
				by = -0.24,
				bpitch = deg(-17),
				sflex = deg(-20),
				npitch = deg(-14),
				hpitch = deg(-10),
				earL = deg(34),
				earR = deg(34),
				tpitch = deg(14),
			}, foot("FL", 0, -0.32), foot("FR", 0, -0.38))
		),
		key(
			"F",
			1,
			"inout",
			r(
				{ bz = -0.12, by = -0.04, sflex = deg(-10), npitch = deg(-4) },
				foot("FL", 0, -0.32),
				foot("FR", 0, -0.38)
			)
		),
		key("R", 0.45, "inout", r({ bz = -0.05 }, foot("FL", 0.09, -0.14), foot("FR", 0, -0.38))),
		key("R", 0.8, "inout", r(foot("FR", 0.08, -0.1))),
		key("R", 1, "inout", REST),
	},
}
-- A lick at the lifted right paw.
local function lick(n: number, up: number): Pose
	return r({
		bz = 0.05,
		bx = -0.05,
		by = -0.04,
		broll = deg(2),
		npitch = deg(40 - 7 * up),
		hpitch = deg(22 - 16 * up),
		nyaw = deg(-9),
		hyaw = deg(-8),
		hroll = deg(6),
		jaw = deg(4 + 8 * up),
		earL = deg(8 * n),
	}, free("FR", 44, 82, 34, -4))
end
local LICK: Action = {
	strike = 0.5,
	follow = 1.5,
	recover = 0.5,
	keys = {
		key("S", 1, "inout", lick(0, 0)),
		key("F", 0.17, "inout", lick(1, 1)),
		key("F", 0.33, "inout", lick(0, 0)),
		key("F", 0.5, "inout", lick(1, 1)),
		key("F", 0.67, "inout", lick(0, 0)),
		key("F", 0.84, "inout", lick(1, 1)),
		key("F", 1, "inout", lick(0, 0.4)),
		key("R", 0.6, "inout", r(foot("FR", 0.05, -0.04))),
		key("R", 1, "inout", REST),
	},
}
-- A stare: the head low and still, one ear then the other turning, a look aside.
local LISTEN: Action = {
	strike = 0.3,
	follow = 1.4,
	recover = 0.5,
	keys = {
		key(
			"S",
			1,
			"out",
			r({
				by = -0.06,
				npitch = deg(-8),
				hpitch = deg(6),
				nyaw = deg(12),
				hyaw = deg(18),
				earL = deg(-10),
				earR = deg(-10),
			})
		),
		key(
			"F",
			0.4,
			"inout",
			r({
				by = -0.06,
				npitch = deg(-8),
				hpitch = deg(6),
				nyaw = deg(13),
				hyaw = deg(19),
				earL = deg(26),
				earR = deg(-10),
			})
		),
		key(
			"F",
			0.55,
			"inout",
			r({
				by = -0.06,
				npitch = deg(-8),
				hpitch = deg(6),
				nyaw = deg(13),
				hyaw = deg(19),
				hroll = deg(7),
				earL = deg(-10),
				earR = deg(-10),
			})
		),
		key(
			"F",
			1,
			"inout",
			r({
				by = -0.06,
				npitch = deg(-6),
				hpitch = deg(6),
				nyaw = deg(-10),
				hyaw = deg(-16),
				earL = deg(-8),
				earR = deg(20),
			})
		),
		key("R", 1, "inout", REST),
	},
}

---------------------------------------------------------------- the deaths

-- On its left side: the blow throws the head up, the legs on the left give way, it goes over that flank, bumps once, and
-- then the strength leaves it: the legs slide out loose, the head rolls down last.
local DEATH_SIDE: Action = {
	strike = 0.62,
	follow = 0.3,
	recover = 0.75,
	hold = true,
	legs = true,
	full = true,
	keys = {
		key(
			"A",
			1,
			"out",
			merge(FEET, EARS_FLAT, jaw(26), {
				by = -0.06,
				bz = 0.08,
				bx = 0.04,
				broll = deg(-5),
				sflex = deg(-10),
				npitch = deg(-14),
				hpitch = deg(-14),
				hroll = deg(-8),
			})
		),
		key(
			"S",
			0.42,
			"inout",
			merge(FEET, EARS_FLAT, jaw(18), {
				by = -0.3,
				bx = -0.06,
				bpx = -0.3,
				broll = deg(20),
				bpitch = deg(-5),
				sflex = deg(12),
				syaw = deg(8),
				npitch = deg(14),
				nyaw = deg(8),
				hroll = deg(-10),
			}, foot("FL", 0.07, 0), foot("HL", 0.05, 0))
		),
		key(
			"S",
			1,
			"in",
			merge(
				EARS_FLAT,
				jaw(12),
				{
					by = 0.1,
					bx = -0.12,
					bpx = -0.3,
					broll = deg(86),
					sflex = deg(18),
					npitch = deg(4),
					nyaw = deg(-12),
					hyaw = deg(-8),
					tpitch = deg(16),
				},
				free("FL", 22, 60, 20, -24),
				free("FR", 34, 58, 30, 10),
				free("HL", 14, 60, 10, -24),
				free("HR", 26, 54, 10, 12)
			)
		),
		key(
			"F",
			0.35,
			"out",
			merge(
				jaw(16),
				{
					by = 0.15,
					bx = -0.13,
					bpx = -0.3,
					broll = deg(80),
					sflex = deg(6),
					npitch = deg(-4),
					nyaw = deg(8),
					hyaw = deg(6),
					earL = deg(30),
					earR = deg(30),
					tpitch = deg(-6),
				},
				free("FL", 34, 26, 10, -10),
				free("FR", 50, 36, 10, 16),
				free("HL", -4, 26, 10, -12),
				free("HR", 2, 34, 10, 18)
			)
		),
		key(
			"F",
			1,
			"in",
			merge(
				jaw(8),
				{
					by = 0.11,
					bx = -0.13,
					bpx = -0.3,
					broll = deg(88),
					sflex = deg(8),
					npitch = deg(-2),
					nyaw = deg(10),
					hyaw = deg(4),
					earL = deg(24),
					earR = deg(24),
				},
				free("FL", 26, 24, 14, -4),
				free("FR", 30, 40, 20, -10),
				free("HL", -6, 24, 14, -4),
				free("HR", 2, 36, 14, -12)
			)
		),
		key(
			"R",
			0.5,
			"inout",
			merge(
				jaw(12),
				{
					by = 0.11,
					bx = -0.13,
					bpx = -0.3,
					broll = deg(89),
					sflex = deg(2),
					npitch = deg(-8),
					nyaw = deg(14),
					hyaw = deg(6),
					earL = deg(16),
					earR = deg(20),
				},
				free("FL", 32, 14, 20, -4),
				free("FR", 22, 22, 30, -22),
				free("HL", -16, 12, 24, -4),
				free("HR", -6, 20, 24, -36)
			)
		),
		key(
			"R",
			1,
			"inout",
			merge(
				jaw(10),
				{
					by = 0.11,
					bx = -0.13,
					bpx = -0.3,
					broll = deg(90),
					npitch = deg(-6),
					nyaw = deg(16),
					hyaw = deg(8),
					earL = deg(16),
					earR = deg(20),
				},
				free("FL", 34, 12, 24, -4),
				free("FR", 20, 20, 36, -25),
				free("HL", -18, 10, 28, -4),
				free("HR", -8, 18, 28, -42)
			)
		),
	},
}

-- (version b) It folds forward onto its chest: the fore legs give way, the chin ploughs the ground, the hind end stands a
-- moment longer, sinks after it and the whole body tips over onto its right side.
local DEATH_FALL: Action = {
	strike = 0.6,
	follow = 0.35,
	recover = 0.8,
	hold = true,
	legs = true,
	full = true,
	keys = {
		key(
			"A",
			1,
			"out",
			merge(
				FEET,
				HIPS,
				EARS_FLAT,
				jaw(28),
				{ by = -0.04, bz = 0.06, bpitch = deg(6), sflex = deg(-8), npitch = deg(-10), hpitch = deg(-14) }
			)
		),
		key(
			"S",
			0.5,
			"inout",
			merge(FEET, HIPS, EARS_FLAT, jaw(16), {
				by = -0.1,
				bz = -0.14,
				bpitch = deg(-14),
				sflex = deg(10),
				npitch = deg(30),
				hpitch = deg(-10),
				hroll = deg(8),
			}, foot("FL", 0, 0.05), foot("FR", 0, -0.05))
		),
		key(
			"S",
			1,
			"in",
			merge(FEET, HIPS, EARS_FLAT, {
				by = -0.14,
				bz = -0.42,
				bpitch = deg(-27),
				sflex = deg(4),
				npitch = deg(18),
				hpitch = deg(-8),
				hroll = deg(12),
				tpitch = deg(20),
			}, foot("FL", 0, 0.1, -0.1), foot("FR", 0, 0.05, 0.1))
		),
		key(
			"F",
			0.5,
			"out",
			merge(FEET, HIPS, EARS_FLAT, jaw(6), {
				by = -0.2,
				bz = -0.5,
				bpitch = deg(-22),
				broll = deg(6),
				sflex = deg(6),
				npitch = deg(12),
				hpitch = deg(-8),
				hroll = deg(16),
				hyaw = deg(8),
			}, foot("FL", 0, 0.1, -0.12), foot("FR", 0, 0.05, 0.12))
		),
		key(
			"F",
			1,
			"in",
			merge(FEET, HIPS, jaw(6), {
				by = -0.47,
				bz = -0.52,
				bpitch = deg(-3),
				broll = deg(16),
				syaw = deg(-10),
				npitch = deg(58),
				hpitch = deg(-22),
				hroll = deg(18),
				hyaw = deg(10),
				earL = deg(30),
				earR = deg(30),
			}, foot("FL", 0, 0.05, -0.12), foot("FR", 0, 0, 0.12), foot("HL", 0, -0.2, 0.05), foot(
				"HR",
				0,
				-0.1,
				0.25
			))
		),
		key(
			"R",
			0.45,
			"in",
			merge(
				HIPS,
				jaw(9),
				{
					by = -0.42,
					bz = -0.52,
					bx = 0.08,
					bpitch = deg(-2),
					broll = deg(-38),
					syaw = deg(10),
					npitch = deg(62),
					hpitch = deg(-20),
					hroll = deg(-20),
					nyaw = deg(-6),
					earL = deg(34),
					earR = deg(40),
				},
				free("FL", 24, 104, 40, 0),
				free("FR", 44, 104, 40, 0),
				free("HL", 50, 100, 20, 0),
				free("HR", 46, 104, 20, 0)
			)
		),
		key(
			"R",
			1,
			"out",
			merge(
				HIPS,
				jaw(9),
				{
					by = -0.52,
					bz = -0.52,
					bx = 0.12,
					bpitch = deg(-1),
					broll = deg(-64),
					syaw = deg(14),
					npitch = deg(50),
					hpitch = deg(-14),
					hroll = deg(-20),
					nyaw = deg(-14),
					earL = deg(20),
					earR = deg(26),
				},
				free("FL", 4, 56, 40, -22),
				free("FR", 30, 50, 40, -22),
				free("HL", 26, 52, 24, -22),
				free("HR", 14, 50, 24, -34)
			)
		),
	},
}

---------------------------------------------------------------- the gaits

local WALK = {
	foot = { HL = 0, FL = 0.25, HR = 0.5, FR = 0.75 },
	duty = 0.62,
	dutyFront = 0.56,
	k = 1.85,
	foldStance = deg(4),
	foldFront = deg(50),
	foldHind = deg(40),
	pawFront = deg(16),
	pawHind = deg(25),
	bob = 0.012,
	pitch = 0,
	flex = 0,
	roll = deg(3.5),
	spineYaw = deg(9),
	neck = deg(26),
	tail = deg(-6),
	tailSway = deg(9),
	plant = true,
	onPrint = true,
	lift = 0.1,
	liftFront = 0.16,
	level = 1,
	levelIn = 0.7,
	rollPivot = 0.12,
	headSway = deg(-4),
	drop = 0.15,
	stoop = deg(2),
}
local TROT = {
	foot = { HL = 0, FR = 0.03, HR = 0.5, FL = 0.53 },
	duty = 0.42,
	dutyFront = 0.4,
	k = 2.5,
	foldStance = deg(6),
	foldFront = deg(62),
	foldHind = deg(48),
	pawFront = deg(22),
	pawHind = deg(28),
	bob = 0.03,
	pitch = 0,
	flex = 0,
	roll = deg(2),
	spineYaw = deg(6),
	neck = deg(20),
	tail = deg(2),
	tailSway = deg(6),
	plant = true,
	onPrint = true,
	lift = 0.16,
	liftFront = 0.21,
	level = 1,
	levelIn = 0.7,
	drop = 0.09,
}
-- The bound: the hind feet land almost together, the back throws the front out, the fore feet catch it one after the
-- other and the hind feet swing through past them.
local BOUND = {
	foot = { HL = 0, HR = 0.05, FR = 0.42, FL = 0.5 },
	duty = 0.23,
	dutyFront = 0.2,
	k = 4.4,
	foldStance = deg(8),
	foldFront = deg(95),
	foldHind = deg(65),
	pawFront = deg(60),
	pawHind = deg(40),
	bob = 0.09,
	pitch = deg(7),
	flex = deg(34),
	roll = 0,
	spineYaw = 0,
	neck = deg(22),
	tail = deg(6),
	tailSway = 0,
	tailWave = deg(16),
	plant = true,
	onPrint = true,
	lift = 0.24,
	liftFront = 0.3,
	level = 0.9,
	levelIn = 0.6,
	drop = 0.1,
	headLevel = 0.6,
}
-- (version b) The flat sprint: each foot in turn, quicker and lower, the back only half as busy.
local SPRINT = table.clone(BOUND)
SPRINT.foot = { HL = 0, HR = 0.13, FL = 0.42, FR = 0.55 }
SPRINT.k = 3.7
SPRINT.duty, SPRINT.dutyFront = 0.27, 0.25
SPRINT.bob, SPRINT.pitch, SPRINT.flex = 0.035, deg(3), deg(16)
SPRINT.drop, SPRINT.neck = 0.17, deg(30)
SPRINT.lift, SPRINT.liftFront = 0.18, 0.22

---------------------------------------------------------------- the styles

local A = {
	gaits = { walk = WALK, trot = TROT, gallop = BOUND },
	thresholds = { trot = 4.4, gallop = 7 },
	serverGait = true,
	stance = flat(STANCE),
	calm = { npitch = deg(4), tpitch = deg(-6) },
	idle = { tail = deg(-12) },
	ground = flat(REST),
	tailBones = 2,
	stun = {
		by = -0.07,
		npitch = deg(16),
		hpitch = deg(10),
		earL = deg(30),
		earR = deg(20),
		tpitch = deg(-10),
		jaw = deg(6),
	},
	labExtra = { "stun" },
	basic = { "swatR", "swatL", "bite" },
	abilities = {
		leap = "leap",
		heavyBlow = "heavy",
		crush = "crush",
		pounce = "pounce",
		slam = "crush",
		charge = "leap",
	},
	throw = "toss",
	death = { "deathL", "deathR" },
	deaths = { left = { "deathR" }, right = { "deathL" } },
	aggro = "hiss",
	spawn = "spawn",
	fidgets = { "listen", "lick", "stretch", "listen" },
	fidgetEvery = { 5, 10 },
	rate = 0.05,
	flinch = {
		front = {
			bz = 0.13,
			by = -0.1,
			sflex = deg(22),
			npitch = deg(-20),
			hpitch = deg(-8),
			earL = deg(35),
			earR = deg(35),
			jaw = deg(14),
		},
		back = { bz = -0.08, by = -0.07, sflex = deg(-12), npitch = deg(10), earL = deg(35), earR = deg(35) },
		left = {
			broll = deg(-6),
			bx = 0.07,
			by = -0.05,
			syaw = deg(-14),
			hyaw = deg(16),
			earL = deg(35),
			jaw = deg(14),
		},
		right = {
			broll = deg(6),
			bx = -0.07,
			by = -0.05,
			syaw = deg(14),
			hyaw = deg(-16),
			earR = deg(35),
			jaw = deg(14),
		},
	},
	actions = {
		swatR = SWAT,
		swatL = mirrored(SWAT),
		bite = BITE,
		leap = pounce(0.35, 5),
		pounce = pounce(0.35, 5),
		heavy = HEAVY,
		crush = CRUSH,
		toss = FLICK,
		hiss = HISS,
		spawn = SPAWN,
		stretch = STRETCH,
		lick = LICK,
		listen = LISTEN,
		deathL = DEATH_SIDE,
		deathR = mirrored(DEATH_SIDE),
	},
}

local B: any = table.clone(A)
B.gaits = { walk = WALK, trot = TROT, gallop = SPRINT }
B.basic = { "hammer", "bite", "swatL" }
B.death = { "deathFall" }
B.deaths = nil
B.actions = table.clone(A.actions) :: any
B.actions.hammer = HAMMER
B.actions.deathFall = DEATH_FALL

return { a = A, b = B } :: { a: any?, b: any? }
