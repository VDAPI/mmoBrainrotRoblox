--!strict
-- Vaelgrath, the Frost Dragon, the finale (bossy.anim-vaelgrath v1, 2026-12-23): his own style on the biped template
-- (Logic/BipedMotion), registered as `wyvern` by Data/BipedStyles (its conventions: keys in the segments A, S, H, F, R
-- of a timeline whose strike ends exactly on the server's hit, distances in leg lengths, pitch > 0 forward / down).
-- Until now he shared one wyvern style with the regular wyvern and seven attacks roared alike; the regular wyvern and
-- the young frost dragon keep the old one (Data/BipedStyles WYVERN).
-- Every attack reads from the body before its circle does:
--   breath      wings swept back, the neck an S over the chest, a sweep   (the cone in front)
--   buffet      wings far back, both beaten forward                       (round him)
--   tail        coiled away, then the whole body whirls round             (a line ahead)
--   stomp       wings clamped shut, one hind paw lifted, then the other, a hop  (the glacial ring)
--   iceComet    upright, the snout straight up at the dome's hole         (one comet)
--   comets      the wings lifted by turns, the right one hurled straight out     (the hail: vg_iceComets)
--   frostTomb   low, wings shut, the head drawn back, then shot out low        (a short snarl)
--   absoluteZero the wings wrapped round him tighter and tighter, shaking      (then flung open)
--   avalanche   both wrists together over the head, hammered into the ice (snowballs)
--   frostOrbs   a cobra: the wings a wide hood, three gulps, three spits       (the orbs)
--   skyShards   up on a wingbeat, the wings beaten down over the arena    (the shards)
-- v2 (2026-12-23) is fitted on his real mesh (tools/anim/film/mobs): the raised sails face the fighters, the snout looks
-- ahead in the low poses, the wrists rest on the ice instead of under it, he dies flat on his belly. His tail is skinned
-- to the left foot: that foot stays calm. His jaw: Data/BipedRigs; his effects: Data/MotionFx VAELGRATH; the rest open
-- is in art/zespol/bossy/anim-vaelgrath/WPISY.md.
-- v3 (2026-12-23, after the critic): no two blows share a silhouette (the ring stomps, the tomb strikes like a snake, the
-- hail points, the claw shows its talons), the stances breathe (`alive`), he runs at his own chasing speed. A foot far ahead
-- under a pelvis pitched as steeply turns the knee over (Logic/BipedPose.solveLeg): keep the left foot back in low poses.

type Pose = { [string]: number }
type Key = { seg: string, u: number, ease: string?, pose: Pose }
type Action = {
	keys: { Key },
	strike: number,
	follow: number,
	recover: number,
	legs: boolean,
	hold: boolean?,
	full: boolean?,
	lag: { [string]: number }?,
	channel: boolean?,
}

local TAU = 2 * math.pi

-- A pose: the base with every table of `...` laid on in turn (absolute values).
local function from(base: Pose, ...: Pose): Pose
	local out = table.clone(base)
	for _, over in { ... } do
		for k, v in over do
			out[k] = v
		end
	end
	return out
end

local function key(seg: string, u: number, ease: string, pose: Pose): Key
	return { seg = seg, u = u, ease = ease, pose = pose }
end

-- One wing: out from the body, raised forward, swept across the front, the elbow's fold; then how the sail stands (v2,
-- off the real mesh): `t` turns it about the arm (about 0.9 the sail faces the fighters, its fingers up; below 0 it lies
-- back along the body), `wr` the wrist opens it up (below 0), `wp` the wrist bent forward (over the head).
local function one(side: string, o: number, p: number, y: number, e: number, t: number?, wr: number?, wp: number?): Pose
	return {
		["a" .. side .. "o"] = o,
		["a" .. side .. "p"] = p,
		["a" .. side .. "y"] = y,
		["e" .. side] = e,
		["a" .. side .. "t"] = t or 0,
		["w" .. side .. "r"] = wr or 0,
		["w" .. side .. "p"] = wp or 0,
	}
end
-- Both wings alike.
local function wings(o: number, p: number, y: number, e: number, t: number?, wr: number?, wp: number?): Pose
	return from(one("R", o, p, y, e, t, wr, wp), one("L", o, p, y, e, t, wr, wp))
end
-- The feet: how far apart (fore and aft, to the sides).
local function feet(l: number, r: number, wide: number): Pose
	return { fLz = l, fRz = r, fLx = -wide, fRx = wide }
end

local REST: Pose = from(wings(0.3, -0.15, -0.35, 1.9), { ppitch = 0.5, spitch = 0.3, hpitch = -0.5 }, feet(0, 0, 0.06))
local GUARD: Pose = from(
	REST,
	{ py = -0.12, ppitch = 0.62, spitch = 0.36, hpitch = -0.62 },
	wings(0.75, 0.15, -0.35, 1.2),
	feet(-0.15, 0.12, 0.1)
)
local function g(...: Pose): Pose
	return from(GUARD, ...)
end

-- The same pose mirrored (left and right swapped).
local FLIP: { [string]: boolean } =
	{ pyaw = true, syaw = true, hyaw = true, sroll = true, hroll = true, proll = true, px = true, spin = true }
local function mirror(pose: Pose): Pose
	local out: Pose = {}
	for k, v in pose do
		local head, side, tail = string.match(k, "^([acefwt])([LR])(.*)$")
		if head and side and tail then
			local foot = head == "f" and (tail == "x" or tail == "yaw" or tail == "r")
			out[head .. (if side == "L" then "R" else "L") .. tail] = if foot then -v else v
		else
			out[k] = if FLIP[k] then -v else v
		end
	end
	return out
end

local A: { [string]: Action } = {}

---------------------------------------------------------------- the regular blows

-- a pose between two, for a step: the travelling foot lifted off the ice on the way
local function mid(a: Pose, b: Pose, k: number, over: Pose): Pose
	local out: Pose = {}
	for name, v in a do
		out[name] = v + ((b[name] or 0) - v) * k
	end
	for name, v in b do
		if a[name] == nil then
			out[name] = v * k
		end
	end
	return from(out, over)
end

-- the bite (W about 0.75): the neck coils back in an S over the hind leg, then the whole body drops and the head shoots
-- out low, onto a player on the ground; he worries what he has caught and drags it back
do
	local out = g(
		{ py = -0.4, pz = -0.06, ppitch = 0.88, spitch = 0.78, hpitch = -1.5, cRu = 0, cLu = 0 },
		wings(1.0, -0.6, -0.6, 0.5, -0.4),
		feet(-0.1, 0.3, 0.14)
	)
	local coil = g(
		{ py = -0.14, pz = 0.16, ppitch = 0.2, spitch = -0.22, hpitch = 0.12, syaw = -0.16 },
		wings(1.4, 0.3, -0.45, 0.45, 0.75, -0.4),
		feet(-0.12, 0.12, 0.11)
	)
	A.bite = {
		strike = 0.2,
		follow = 0.3,
		recover = 0.55,
		legs = true,
		keys = {
			key(
				"A",
				0.55,
				"out",
				g(
					{ py = -0.1, pz = 0.1, ppitch = 0.3, spitch = -0.05, hpitch = -0.1, syaw = -0.12 },
					wings(1.15, 0.3, -0.45, 0.8, 0.4, -0.2),
					feet(-0.12, 0.12, 0.11)
				)
			),
			key("A", 1, "inout", coil),
			key("S", 0.65, "in", mid(coil, out, 0.35, { fLy = 0.16 })),
			key("S", 1, "lin", out),
			key("F", 0.35, "out", from(out, { hyaw = 0.3, hroll = 0.35, pz = -0.05 })),
			key("F", 0.7, "inout", from(out, { hyaw = -0.28, hroll = -0.3, pz = -0.02, py = -0.37 })),
			key("F", 1, "inout", from(out, { hyaw = 0.05, hpitch = -1.35, pz = 0.0, py = -0.33, spitch = 0.62 })),
			key("R", 0.45, "in", mid(out, GUARD, 0.4, { fLy = 0.14 })),
			key("R", 1, "out", GUARD),
		},
	}
end

-- the claw: the wing's wrist climbs high behind the shoulder with the body turned away, then rakes down and across in
-- front of him, onto the player, the sail behind it and the finger spikes spread down like talons
do
	local hit = g(
		{ py = -0.38, pz = -0.5, pyaw = 0.25, ppitch = 0.8, syaw = 0.3, spitch = 0.42, hyaw = -0.35, hpitch = -1.2 },
		one("R", 0.3, 1.95, 0.25, 0.45, 1.4, 0.6),
		one("L", 1.3, -0.2, -0.6, 0.6, 0.1),
		feet(-0.6, 0.08, 0.13)
	)
	local high = g({
		py = -0.04,
		pz = 0.08,
		pyaw = -0.36,
		ppitch = 0.4,
		syaw = -0.42,
		spitch = 0.0,
		hyaw = 0.6,
		sroll = -0.15,
	}, one("R", 2.7, 0.45, -0.35, 0.4, 0.2), one("L", 0.9, 0.2, -0.2, 1.1, 0.3), feet(-0.12, 0.12, 0.11))
	A.claw = {
		strike = 0.2,
		follow = 0.28,
		recover = 0.55,
		legs = true,
		lag = { free = 0.06 },
		keys = {
			key(
				"A",
				0.5,
				"out",
				g(
					{ pyaw = -0.25, syaw = -0.3, spitch = 0.05, hyaw = 0.45, sroll = -0.1 },
					one("R", 1.8, 0.4, -0.4, 0.6, 0.5, -0.3),
					feet(-0.12, 0.12, 0.11)
				)
			),
			key("A", 1, "inout", high),
			key("S", 0.65, "in", mid(high, hit, 0.35, { fLy = 0.16 })),
			key("S", 1, "lin", hit),
			key("F", 0.5, "out", from(hit, { pyaw = 0.4, syaw = 0.5 }, one("R", 0.25, 1.75, 0.95, 0.6, 1.3, 0.5))),
			key(
				"F",
				1,
				"inout",
				from(hit, { pyaw = 0.4, syaw = 0.48, py = -0.34, pz = -0.42 }, one("R", 0.3, 1.6, 1.0, 0.85, 1.1, 0.4))
			),
			key("R", 0.45, "in", mid(hit, GUARD, 0.4, from(one("R", 0.6, 1.1, 0.3, 1.25, 0.6, 0.2), { fLy = 0.14 }))),
			key("R", 1, "out", GUARD),
		},
	}
	local keys = {}
	for _, k in A.claw.keys do
		table.insert(keys, key(k.seg, k.u, k.ease or "inout", mirror(k.pose)))
	end
	keys[#keys].pose = GUARD
	-- from his standing feet (the left one ahead): the left steps back, the right waits for its own stride
	-- (the left wing swung up over the shoulder and the head like an axe, the right one tucked away)
	local tucked = one("R", 0.2, -0.6, -0.3, 2.1)
	keys[1].pose = from(keys[1].pose, { fLy = 0.12, fRz = GUARD.fRz }, one("L", 1.9, 0.2, -0.3, 0.4, 0.5, -0.4), tucked)
	keys[2].pose =
		from(keys[2].pose, { fRz = GUARD.fRz, sroll = 0.2 }, one("L", 2.65, 0.1, -0.2, 0.08, 0.5, -0.55), tucked)
	A.clawL = { strike = 0.2, follow = 0.28, recover = 0.55, legs = true, keys = keys }
end

---------------------------------------------------------------- phase 1, the ground

-- the frost breath (a cone in front): the wings are swept straight back and the neck drawn
-- back into an S over a swelling chest, the head on the fighters, then he thrusts the neck low
-- and sweeps the head across the cone while the frost streams (Data/MotionFx: W to F0.85)
do
	local blow = g(
		{ py = -0.22, pz = -0.2, ppitch = 0.62, spitch = 0.5, hpitch = -1.05 },
		wings(1.45, 0.05, -0.4, 0.4, 0, -0.1),
		feet(-0.35, 0.12, 0.13)
	)
	A.breath = {
		strike = 0.22,
		follow = 1.2,
		recover = 0.6,
		legs = true,
		lag = { head = 0.05 },
		keys = {
			key(
				"A",
				0.45,
				"out",
				g(
					{ py = -0.08, pz = 0.12, ppitch = 0.34, spitch = -0.25, hpitch = -0.05, cRu = 0.1, cLu = 0.1 },
					wings(0.95, -0.7, -0.4, 0.7),
					feet(-0.12, 0.12, 0.11)
				)
			),
			key(
				"A",
				1,
				"inout",
				g(
					{ py = -0.12, pz = 0.2, ppitch = 0.3, spitch = -0.5, hpitch = 0.12, cRu = 0.15, cLu = 0.15 },
					wings(1.15, -1.0, -0.4, 0.35),
					feet(-0.12, 0.12, 0.11)
				)
			),
			key("S", 1, "in", from(blow, { hyaw = 0.45, syaw = 0.22 })),
			key("F", 0.85, "inout", from(blow, { hyaw = -0.45, syaw = -0.22 })),
			key("F", 1, "inout", from(blow, { hyaw = -0.4, syaw = -0.18, spitch = 0.42 })),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the wing buffet (a circle round him): both wings swing wide and far back, a beat of both forward, a second smaller one
A.buffet = {
	strike = 0.2,
	follow = 0.55,
	recover = 0.55,
	legs = true,
	lag = { head = 0.06 },
	keys = {
		key(
			"A",
			0.5,
			"inout",
			g(
				{ py = -0.2, ppitch = 0.55, spitch = 0.2, hpitch = -0.55 },
				one("R", 1.13, 0.1, -0.6, 0.7, 0.4),
				one("L", 1.2, 0.1, -0.6, 0.65, 0.4),
				feet(-0.12, 0.12, 0.14)
			)
		),
		key(
			"A",
			1,
			"inout",
			g(
				{ py = -0.02, pz = 0.1, ppitch = 0.15, spitch = -0.25, hpitch = -0.35 },
				one("R", 1.77, 0.35, -0.8, 0.1, 0.9, -0.6),
				one("L", 1.8, 0.35, -0.8, 0.1, 0.9, -0.6),
				feet(-0.12, 0.12, 0.14)
			)
		),
		key(
			"S",
			1,
			"in",
			g(
				{ py = -0.2, pz = -0.1, ppitch = 0.55, spitch = 0.35, hpitch = -0.95 },
				wings(1.15, 0.5, 0.75, 0.45),
				feet(-0.12, 0.12, 0.14)
			)
		),
		key(
			"F",
			0.55,
			"inout",
			g(
				{ py = -0.06, ppitch = 0.3, spitch = 0.05, hpitch = -0.4 },
				one("R", 1.6, 0.35, -0.6, 0.25, 0.8, -0.45),
				one("L", 1.66, 0.35, -0.6, 0.25, 0.8, -0.45),
				feet(-0.12, 0.12, 0.14)
			)
		),
		key(
			"F",
			1,
			"inout",
			g(
				{ py = -0.16, ppitch = 0.5, spitch = 0.28, hpitch = -0.85 },
				one("R", 1.25, 0.4, 0.45, 0.5),
				one("L", 1.12, 0.4, 0.45, 0.6),
				feet(-0.12, 0.12, 0.14)
			)
		),
		key("R", 1, "inout", GUARD),
	},
}

-- the tail (a line ahead, W 1.8): he turns his flank to it and coils, looking back over the shoulder, then the whole
-- body whirls round on a stride toward the line, the tail (rigid on the pelvis: it goes where the hips go) sweeping
-- through it at the hit, and on round to face front again
do
	local function whirl(spin: number, z: number, over: Pose): Pose
		return g(
			{ spin = spin, pz = z, ppitch = 0.2, spitch = 0.62, hpitch = -0.5 },
			{ fLz = z - 0.12, fRz = z + 0.12, fLx = -0.16, fRx = 0.16 },
			over
		)
	end
	A.tail = {
		strike = 0.5,
		follow = 0.9,
		recover = 0.6,
		legs = true,
		full = true,
		keys = {
			key(
				"A",
				0.35,
				"out",
				from(
					whirl(0.5, 0, { py = -0.26, ppitch = 0.5, spitch = 0.45, syaw = 0.3, hyaw = -0.95, fLy = 0.12 }),
					wings(0.6, 0.0, -0.4, 1.5)
				)
			),
			key(
				"A",
				0.65,
				"inout",
				from(
					whirl(0.8, 0.03, { py = -0.36, ppitch = 0.5, spitch = 0.52, syaw = 0.44, hyaw = -1.15, fRy = 0.12 }),
					wings(0.52, -0.08, -0.48, 1.65)
				)
			),
			key(
				"A",
				1,
				"inout",
				from(
					whirl(0.95, 0.05, { py = -0.42, ppitch = 0.5, spitch = 0.55, syaw = 0.5, hyaw = -1.25 }),
					wings(0.5, -0.1, -0.5, 1.7)
				)
			),
			key(
				"S",
				0.45,
				"in",
				from(
					whirl(-0.45, -0.35, { py = -0.16, air = 0.14, syaw = -0.1, hyaw = -0.1 }),
					wings(1.4, 0.1, -0.5, 0.45, 0.5, -0.3)
				)
			),
			key(
				"S",
				1,
				"lin",
				from(
					whirl(-math.pi, -1.0, { py = -0.26, air = 0.22, ppitch = 0.02, syaw = -0.35, hyaw = -0.3 }),
					wings(1.6, 0.1, -0.4, 0.2, 0.8, -0.5)
				)
			),
			-- (the way back: half a turn over 0.75 s on two wide steps, the head leading, the tail dragged after)
			key(
				"F",
				0.3,
				"lin",
				from(
					whirl(-math.pi - 1.1, -0.72, { py = -0.28, ppitch = 0.3, syaw = -0.42, hyaw = -0.45, fLy = 0.14 }),
					wings(1.5, 0.1, -0.4, 0.35, 0.6, -0.4)
				)
			),
			key(
				"F",
				0.6,
				"lin",
				from(
					whirl(-math.pi - 2.25, -0.36, { py = -0.34, ppitch = 0.45, syaw = -0.36, hyaw = -0.3, fRy = 0.14 }),
					wings(1.35, 0.1, -0.4, 0.6, 0.35, -0.2)
				)
			),
			key(
				"F",
				0.84,
				"out",
				from(
					whirl(-TAU, -0.06, { py = -0.42, ppitch = 0.62, spitch = 0.52, syaw = -0.2, hyaw = -0.05 }),
					wings(1.15, 0.12, -0.38, 0.8)
				)
			),
			key(
				"F",
				1,
				"inout",
				from(
					whirl(-TAU, 0, { py = -0.36, ppitch = 0.62, spitch = 0.46, syaw = -0.08 }),
					wings(1.0, 0.15, -0.35, 0.95)
				)
			),
			key("R", 1, "inout", from(GUARD, { spin = -TAU })),
		},
	}
end

-- the frost tomb (W 1.2, a mark on one fighter): low and narrow, the wings shut tight, he draws the head back between
-- the shoulders like a snake, a head's length and more, the eyes never leaving the marked one; at the hit the neck
-- shoots out along the ice, the jaws thrown at them
do
	local aim = g(
		{ py = -0.36, pz = 0.16, ppitch = 0.66, spitch = 0.1, hpitch = -0.5 },
		wings(0.12, -0.7, -0.2, 2.2),
		feet(0.08, 0.34, 0.14)
	)
	local coil = from(aim, { py = -0.4, pz = 0.27, ppitch = 0.3, spitch = -0.46, hpitch = 0.3 })
	local strike = from(
		aim,
		{ pz = -0.14, py = -0.42, ppitch = 0.94, spitch = 0.72, hpitch = -1.45 },
		wings(0.55, -0.9, -0.6, 1.3)
	)
	A.frostTomb = {
		strike = 0.16,
		follow = 0.5,
		recover = 0.5,
		legs = true,
		keys = {
			key("A", 0.28, "out", from(aim, { hroll = 0.32 })),
			key("A", 0.74, "inout", from(coil, { hroll = -0.12 })),
			key(
				"A",
				1,
				"inout",
				from(coil, { py = -0.44, pz = 0.31, ppitch = 0.24, spitch = -0.58, hpitch = 0.42, tremble = 0.02 })
			),
			key("S", 1, "in", strike),
			key("F", 0.2, "out", from(strike, { hyaw = 0.22, hroll = 0.25, pz = -0.16 })),
			key("F", 0.5, "inout", from(strike, { hyaw = -0.2, hroll = -0.22, pz = -0.1, hpitch = -1.35 })),
			key(
				"F",
				1,
				"inout",
				from(
					strike,
					{ pz = 0.0, py = -0.36, ppitch = 0.8, spitch = 0.5, hpitch = -1.1 },
					wings(0.45, -0.6, -0.5, 1.5)
				)
			),
			key("R", 1, "inout", GUARD),
		},
	}
end

---------------------------------------------------------------- phase 2, the sky

-- the ice comet (W 3.2): he gathers, then climbs upright to his full height, the snout straight up at the hole in the
-- dome and the wings a tall V, calling it down; at the hit head and wings drop with it
A.iceComet = {
	strike = 0.3,
	follow = 0.6,
	recover = 0.7,
	legs = true,
	lag = { head = 0.06 },
	keys = {
		key(
			"A",
			0.2,
			"inout",
			g({ py = -0.34, pz = 0.02, ppitch = 0.75, spitch = 0.5, hpitch = -0.3 }, wings(0.6, 0.3, 0.1, 1.5))
		),
		key(
			"A",
			0.55,
			"inout",
			g(
				{ py = 0.03, pz = 0.12, ppitch = -0.12, spitch = -0.35, hpitch = -0.95 },
				wings(1.8, 0.3, -0.3, 0.45, 0.6, -0.35),
				feet(-0.1, 0.1, 0.12)
			)
		),
		key(
			"A",
			0.8,
			"inout",
			g(
				{ py = 0.06, pz = 0.14, ppitch = -0.2, spitch = -0.42, hpitch = -1.0, hyaw = 0.14, sroll = 0.06 },
				wings(1.9, 0.2, -0.3, 0.25, 0.8, -0.6),
				feet(-0.1, 0.1, 0.12)
			)
		),
		key(
			"A",
			1,
			"inout",
			g({
				py = 0.08,
				pz = 0.16,
				ppitch = -0.24,
				spitch = -0.48,
				hpitch = -1.05,
				hyaw = -0.08,
				cRu = 0.25,
				cLu = 0.25,
			}, wings(1.95, 0.2, -0.3, 0.1, 0.95, -0.85), feet(-0.1, 0.1, 0.12))
		),
		key(
			"S",
			1,
			"in",
			g(
				{ py = -0.36, pz = -0.12, ppitch = 0.72, spitch = 0.55, hpitch = -0.95 },
				wings(1.0, 0.2, -0.1, 0.7),
				feet(-0.25, 0.15, 0.15)
			)
		),
		key(
			"F",
			0.5,
			"out",
			g(
				{ py = -0.4, pz = -0.12, ppitch = 0.76, spitch = 0.6, hpitch = -1.1 },
				wings(1.05, 0.1, -0.2, 0.9),
				feet(-0.25, 0.15, 0.15)
			)
		),
		key(
			"F",
			1,
			"inout",
			g(
				{ py = -0.32, pz = -0.1, ppitch = 0.7, spitch = 0.5, hpitch = -0.95 },
				wings(0.95, 0.1, -0.3, 1.0),
				feet(-0.25, 0.15, 0.15)
			)
		),
		key("R", 1, "inout", GUARD),
	},
}

-- the hail (vg_iceComets, W 1.5-1.8: a comet on every fighter): half upright, one wing after the other flung up to call
-- them; at the hit he stands tall and hurls the right one straight out over their heads, the head up, a commander's
-- sign (the claw rakes low and across, this one points)
do
	local throw = g({
		py = -0.08,
		pz = -0.1,
		ppitch = 0.28,
		syaw = 0.5,
		spitch = 0.12,
		sroll = 0.12,
		hpitch = -0.85,
		hyaw = -0.4,
	}, one("R", 1.35, 1.25, 0.35, 0.05, 0.2, -0.2), one("L", 1.5, -0.5, -0.8, 0.35, 0.3, -0.2), feet(-0.3, 0.12, 0.13))
	A.comets = {
		strike = 0.26,
		follow = 0.45,
		recover = 0.55,
		legs = true,
		keys = {
			key(
				"A",
				0.2,
				"out",
				g({
					py = -0.02,
					pz = 0.06,
					ppitch = 0.25,
					syaw = 0.35,
					spitch = -0.1,
					sroll = 0.2,
					hpitch = -0.7,
					hyaw = 0.2,
				}, one("L", 2.0, 0.25, -0.25, 0.15, 0.95, -0.8), one("R", 0.6, -0.2, -0.4, 1.5))
			),
			-- (the left wing climbs on, the weight rolling over)
			key(
				"A",
				0.46,
				"inout",
				g({
					py = 0.0,
					pz = 0.1,
					ppitch = 0.18,
					syaw = 0.52,
					spitch = -0.2,
					sroll = 0.3,
					hpitch = -0.7,
					hyaw = 0.1,
				}, one("L", 2.25, 0.1, -0.4, 0.1, 0.95, -0.9), one("R", 0.8, -0.1, -0.45, 1.3))
			),
			key(
				"A",
				0.82,
				"inout",
				g({
					py = 0.0,
					pz = 0.1,
					ppitch = 0.1,
					syaw = -0.45,
					spitch = -0.2,
					sroll = -0.28,
					hpitch = -0.7,
					hyaw = 0.1,
				}, one("R", 2.1, 0.25, -0.25, 0.1, 0.95, -0.85), one("L", 1.2, 0.0, -0.5, 0.9, 0.3))
			),
			key(
				"A",
				1,
				"inout",
				g({
					py = 0.03,
					pz = 0.15,
					ppitch = 0.04,
					syaw = -0.6,
					spitch = -0.27,
					sroll = -0.34,
					hpitch = -0.7,
					hyaw = 0.2,
				}, one("R", 2.25, 0.05, -0.5, 0.15, 0.95, -0.9), one("L", 1.1, 0.0, -0.5, 1.0, 0.3))
			),
			key("S", 1, "in", throw),
			key("F", 0.35, "out", from(throw, { syaw = 0.62, py = -0.12 }, one("R", 1.3, 1.35, 0.5, 0.1, 0.2, -0.2))),
			key("F", 1, "inout", from(throw, { syaw = 0.5, py = -0.1 }, one("R", 1.25, 1.1, 0.3, 0.35, 0.2, -0.1))),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the avalanche (vg_avalanche, W 2.0: snowballs rolling out in a fan): he rears with both wrists brought together high
-- over his head, then throws his whole weight down and hammers them into the ice in front of him
do
	local down = g(
		{ py = -0.36, pz = -0.3, ppitch = 0.8, spitch = 0.4, hpitch = -1.3 },
		wings(0.7, 1.75, 0.0, 0.65, 0, -0.35, -0.4),
		feet(-0.3, 0.25, 0.16)
	)
	A.avalanche = {
		strike = 0.26,
		follow = 0.55,
		recover = 0.65,
		legs = true,
		lag = { head = 0.05 },
		keys = {
			key(
				"A",
				0.25,
				"inout",
				g({ py = -0.32, ppitch = 0.72, spitch = 0.45, hpitch = -0.6 }, wings(0.35, 0.6, 0.0, 0.9))
			),
			key(
				"A",
				0.75,
				"inout",
				g(
					{ py = 0.03, pz = 0.12, ppitch = -0.05, spitch = -0.3, hpitch = -0.25 },
					wings(0.4, 2.9, 0.0, 0.25, 0, 0, 0.5),
					feet(-0.1, 0.1, 0.13)
				)
			),
			key(
				"A",
				1,
				"inout",
				g(
					{ py = 0.06, pz = 0.16, ppitch = -0.16, spitch = -0.4, hpitch = -0.25, cRu = 0.3, cLu = 0.3 },
					wings(0.3, 3.25, 0.0, 0.05, 0, 0, 0.85),
					feet(-0.1, 0.1, 0.13)
				)
			),
			key("S", 1, "in", down),
			key("F", 0.35, "out", from(down, { py = -0.33, ppitch = 0.77, hpitch = -1.45 })),
			key("F", 1, "inout", from(down, { hpitch = -1.35 }, wings(0.7, 1.75, 0.0, 0.7, 0, -0.35, -0.45))),
			key(
				"R",
				0.45,
				"inout",
				g({ py = -0.26, ppitch = 0.72, spitch = 0.36 }, wings(0.7, 0.8, -0.1, 0.8), feet(-0.22, 0.18, 0.13))
			),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the frost orbs (vg_frostOrbs, W 1.4: three orbs in a fan, all let go at the hit): a cobra, the wings spread flat and
-- wide to both sides like its hood, the neck drawn back over the hips; three gulps up the throat, each a little farther
-- back, then the whole neck is flung out over the fighters and spits along the fan: left at the hit, the middle, the right
do
	local hood = g(
		{ py = -0.12, pz = 0.16, ppitch = 0.12, spitch = -0.42, hpitch = 0.75 },
		wings(0.95, 0.2, 0.0, 0.05, 0.45, -0.7),
		feet(-0.14, 0.14, 0.13)
	)
	local spit = g(
		{ py = -0.24, pz = -0.34, ppitch = 0.66, spitch = 0.62, hpitch = -1.2 },
		wings(1.35, -0.35, -0.75, 0.3, 0.6, -0.2),
		feet(-0.42, 0.12, 0.13)
	)
	A.frostOrbs = {
		strike = 0.17,
		follow = 0.62,
		recover = 0.5,
		legs = true,
		keys = {
			key("A", 0.35, "out", hood),
			key("A", 0.5, "inout", from(hood, { hpitch = 0.3, spitch = -0.52, cRu = 0.22, cLu = 0.22 })),
			key("A", 0.62, "inout", from(hood, { hpitch = 0.85, pz = 0.19 })),
			key("A", 0.74, "inout", from(hood, { hpitch = 0.32, spitch = -0.58, pz = 0.2, cRu = 0.26, cLu = 0.26 })),
			key("A", 0.86, "inout", from(hood, { hpitch = 0.9, pz = 0.23, py = -0.15 })),
			key(
				"A",
				1,
				"inout",
				from(hood, { hpitch = 0.4, spitch = -0.66, pz = 0.27, py = -0.17, cRu = 0.3, cLu = 0.3 })
			),
			key("S", 1, "in", from(spit, { hyaw = 0.42, syaw = 0.16 })),
			key("F", 0.2, "inout", from(spit, { hyaw = 0.22, spitch = 0.2, hpitch = -0.7, pz = -0.22 })),
			key("F", 0.42, "in", from(spit, { hyaw = 0.0 })),
			key("F", 0.62, "inout", from(spit, { hyaw = -0.2, spitch = 0.22, hpitch = -0.7, pz = -0.22 })),
			key("F", 0.84, "in", from(spit, { hyaw = -0.44, syaw = -0.16 })),
			key("F", 1, "out", from(spit, { hyaw = -0.38, syaw = -0.12, pz = -0.28, spitch = 0.52 })),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the sky shards (vg_skyShards: W 1.2, the first shard lands; the last 0.6 s later: a channel): he springs off the
-- ground on a wingbeat, hangs with the wings straight up and beats them down over the arena as the shards land, beating
-- on till the last one, then comes down onto his feet. In the air already (the flight) the same beat with tucked legs
do
	local tuck: Pose = { fLy = 0.42, fRy = 0.42, fLz = 0.34, fRz = 0.34, fLx = -0.08, fRx = 0.08, tL = 0.7, tR = 0.7 }
	local high = g(
		{ air = 0.85, py = 0.05, ppitch = 0.42, spitch = -0.1, hpitch = -0.35 },
		wings(2.0, 0.25, -0.35, 0.15, 0.65, -0.55),
		tuck
	)
	local low =
		g({ air = 0.95, py = 0.05, ppitch = 0.72, spitch = 0.25, hpitch = -0.95 }, wings(0.6, 0.45, 0.1, 0.2), tuck)
	A.skyShards = {
		strike = 0.24,
		follow = 0.4,
		recover = 0.6,
		legs = true,
		channel = true,
		keys = {
			key(
				"A",
				0.28,
				"inout",
				g({ py = -0.38, ppitch = 0.72, spitch = 0.4, hpitch = -0.75 }, wings(1.9, 0.2, -0.5, 0.4))
			),
			key(
				"A",
				0.62,
				"inout",
				g(
					{ air = 0.6, py = 0.02, ppitch = 0.45, spitch = 0.05, hpitch = -0.5 },
					wings(0.7, 0.2, 0.0, 0.3),
					tuck,
					{ fLy = 0.15, fRy = 0.15 }
				)
			),
			key("A", 1, "inout", high),
			key("S", 1, "in", low),
			key(
				"H",
				0.5,
				"inout",
				from(high, { ppitch = 0.5, spitch = 0.05 }, wings(1.9, 0.25, -0.35, 0.3, 0.5, -0.4))
			),
			key("H", 1, "inout", from(low, { air = 0.8 })),
			key(
				"F",
				1,
				"inout",
				g(
					{ air = 0.25, py = 0, ppitch = 0.45, spitch = 0.1 },
					wings(1.7, 0.3, -0.35, 0.35, 0.7, -0.45),
					feet(-0.12, 0.12, 0.13)
				)
			),
			key(
				"R",
				0.35,
				"in",
				g(
					{ py = -0.36, ppitch = 0.72, spitch = 0.5, hpitch = -1.0 },
					wings(1.1, 0.2, -0.2, 0.8),
					feet(-0.16, 0.14, 0.15)
				)
			),
			key("R", 1, "inout", GUARD),
		},
	}
end

---------------------------------------------------------------- phase 3, fire and ice

-- the landing (the end of his flight, W 2.5): the wings spread high to brake, then he crashes down on his legs
do
	local crash = g(
		{ py = -0.42, pz = -0.05, ppitch = 0.72, spitch = 0.48, hpitch = -1.1 },
		wings(1.15, 0.05, 0.0, 0.7),
		feet(-0.12, 0.12, 0.2)
	)
	A.landing = {
		strike = 0.24,
		follow = 0.55,
		recover = 0.65,
		legs = true,
		lag = { head = 0.07 },
		keys = {
			key(
				"A",
				0.13,
				"inout",
				g({ py = -0.26, ppitch = 0.72, spitch = 0.45 }, wings(1.1, 0.2, -0.2, 1.0), feet(-0.12, 0.12, 0.13))
			),
			key(
				"A",
				0.5,
				"inout",
				g(
					{ py = 0.04, pz = 0.1, ppitch = -0.15, spitch = -0.25, hpitch = -0.35 },
					wings(1.8, 0.35, -0.35, 0.3, 0.7, -0.45),
					feet(-0.1, 0.1, 0.13)
				)
			),
			-- (one leg drawn up, the weight over the other)
			key(
				"A",
				1,
				"inout",
				g(
					{ py = 0.05, px = 0.08, pz = 0.12, ppitch = -0.24, spitch = -0.34, hpitch = -0.35, proll = -0.12 },
					wings(1.95, 0.3, -0.35, 0.1, 0.95, -0.85),
					feet(-0.25, 0.1, 0.13),
					{ fLy = 0.38, tL = -0.4 }
				)
			),
			key("S", 1, "in", crash),
			key("F", 0.3, "out", from(crash, { py = -0.32, spitch = 0.4 })),
			key("F", 1, "inout", from(crash, { py = -0.38, hpitch = -1.15 }, wings(1.05, 0.1, -0.1, 0.9))),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the stomp (the glacial ring, W 2.5): the wings clamped to his sides, he rears and lifts one hind paw high in front of
-- him, then the other, higher, hops off the ice and comes down on both at the hit; only then the wings jolt open
do
	local shut = wings(0.16, -0.55, -0.3, 2.1)
	local crash = g(
		{ py = -0.47, pz = 0.02, ppitch = 0.62, spitch = 0.5, hpitch = -1.0 },
		wings(0.3, -0.5, -0.4, 1.9),
		feet(-0.2, 0.0, 0.26)
	)
	A.stomp = {
		strike = 0.3,
		follow = 0.6,
		recover = 0.65,
		legs = true,
		lag = { head = 0.07 },
		keys = {
			key(
				"A",
				0.16,
				"inout",
				g({ py = -0.3, ppitch = 0.7, spitch = 0.45, hpitch = -0.8 }, shut, feet(-0.12, 0.12, 0.15))
			),
			-- (the left paw, a warning)
			key(
				"A",
				0.42,
				"inout",
				g(
					{ py = -0.02, px = 0.14, pz = 0.12, ppitch = 0.1, spitch = 0.0, hpitch = -0.35, proll = -0.14 },
					shut,
					feet(-0.42, 0.06, 0.12),
					{ fLy = 0.42, tL = -0.5 }
				)
			),
			key(
				"A",
				0.56,
				"in",
				g({ py = -0.14, ppitch = 0.32, spitch = 0.2, hpitch = -0.6 }, shut, feet(0.0, 0.06, 0.13))
			),
			-- (the right one, up under his chest, held higher and higher)
			key(
				"A",
				0.8,
				"inout",
				g(
					{ py = 0.03, px = -0.16, pz = 0.16, ppitch = -0.08, spitch = -0.05, hpitch = -0.25, proll = 0.16 },
					shut,
					feet(0.0, -0.5, 0.13),
					{ fRy = 0.62, tR = -0.6 }
				)
			),
			key(
				"A",
				1,
				"inout",
				g({
					py = 0.06,
					px = -0.17,
					pz = 0.2,
					ppitch = -0.17,
					spitch = -0.12,
					hpitch = -0.12,
					proll = 0.2,
					tremble = 0.02,
				}, shut, feet(0.0, -0.6, 0.13), { fRy = 0.8, tR = -0.7 })
			),
			key(
				"S",
				0.5,
				"out",
				g({ py = 0.02, pz = 0.06, air = 0.32, ppitch = 0.15, spitch = 0.1, hpitch = -0.6 }, shut, {
					fLz = -0.25,
					fRz = -0.4,
					fLx = -0.18,
					fRx = 0.18,
					fLy = 0.28,
					fRy = 0.36,
					tL = -0.3,
					tR = -0.4,
				})
			),
			key("S", 1, "in", crash),
			key("F", 0.22, "out", from(crash, { py = -0.36, spitch = 0.42 }, wings(1.0, -0.2, -0.4, 1.0, 0.2))),
			key("F", 0.5, "inout", from(crash, { py = -0.43, hpitch = -1.1 }, wings(0.8, -0.2, -0.4, 1.3))),
			key("F", 1, "inout", from(crash, { py = -0.36, hpitch = -1.0 }, wings(0.7, 0, -0.38, 1.3))),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- absolute zero (a 5 s channel: damage breaks it, then he staggers): one wide sweep of the wings, then they close round
-- him, the head sinks behind them and the bundle shakes harder and harder, squeezed tighter in three heaves; at the hit
-- everything is flung open
do
	local shut = g(
		{ py = -0.28, ppitch = 0.2, spitch = 0.4, hpitch = 0.45 },
		wings(0.2, 0.85, 0.35, 0.3),
		feet(-0.06, 0.06, 0.14)
	)
	local function squeeze(k: number, shake: number): Pose
		return from(
			shut,
			{ py = -0.28, spitch = 0.4 - 0.05 * k, hpitch = 0.45 + 0.4 * k, tremble = shake },
			wings(0.2 - 0.1 * k, 0.85 - 0.16 * k, 0.35 + 0.3 * k, 0.3 + 0.8 * k)
		)
	end
	A.absoluteZero = {
		strike = 0.28,
		follow = 0.9,
		recover = 0.8,
		legs = true,
		keys = {
			key(
				"A",
				0.12,
				"inout",
				g(
					{ py = 0.0, pz = 0.06, ppitch = 0.2, spitch = -0.2, hpitch = -0.5 },
					wings(1.75, 0.4, -0.6, 0.15, 0.85, -0.5),
					feet(-0.06, 0.06, 0.14)
				)
			),
			key("A", 0.26, "inout", squeeze(0, 0.004)),
			key("A", 0.4, "inout", squeeze(0.4, 0.014)),
			key("A", 0.46, "inout", squeeze(0.3, 0.014)),
			key("A", 0.6, "inout", squeeze(0.75, 0.026)),
			key("A", 0.66, "inout", squeeze(0.65, 0.026)),
			key("A", 0.82, "inout", squeeze(1.1, 0.042)),
			key("A", 0.87, "inout", squeeze(1.0, 0.045)),
			key("A", 1, "inout", squeeze(1.5, 0.065)),
			key(
				"S",
				1,
				"in",
				g(
					{ py = 0.0, pz = 0.04, ppitch = -0.05, spitch = -0.4, hpitch = -0.3, cRu = 0.25, cLu = 0.25 },
					wings(1.75, 0.15, -0.5, 0.05, 0.95, -0.7),
					feet(-0.06, 0.06, 0.14)
				)
			),
			key(
				"F",
				0.35,
				"out",
				g({
					py = 0.04,
					pz = 0.06,
					ppitch = -0.1,
					spitch = -0.46,
					hpitch = -0.4,
					cRu = 0.25,
					cLu = 0.25,
					tremble = 0.02,
				}, wings(1.9, 0.15, -0.5, 0.05, 1.0, -0.85), feet(-0.06, 0.06, 0.14))
			),
			key(
				"F",
				1,
				"inout",
				g(
					{ py = -0.12, ppitch = 0.35, spitch = 0.1, hpitch = -0.55 },
					wings(1.45, 0.15, -0.5, 0.45, 0.6, -0.35),
					feet(-0.06, 0.06, 0.14)
				)
			),
			key(
				"R",
				0.4,
				"inout",
				g(
					{ py = -0.26, ppitch = 0.66, spitch = 0.52, hpitch = -0.85 },
					wings(0.8, 0.1, -0.35, 1.2),
					feet(-0.1, 0.09, 0.12)
				)
			),
			key("R", 1, "inout", GUARD),
		},
	}
end

---------------------------------------------------------------- roars, the stagger

-- the roar (the first fighter, the second phase: he may be in the air already, so it is the upper body's alone, the
-- legs stay the ground's or the flight's): the breath drawn with the wings opening, then thrown up to the dome, two waves
-- running up the neck from the chest to the snout, the raised wings shivering with it (the breath stays low and sweeps)
do
	local out =
		g({ spitch = -0.3, hpitch = -1.0, cRu = 0.1, cLu = 0.1, tremble = 0.03 }, wings(1.9, 0.2, -0.4, 0.1, 0.8, -0.6))
	-- one moment of the wave: the chest's share, the head's, the wings' shiver
	local function wave(chest: number, head: number, yaw: number, shiver: number): Pose
		return from(
			out,
			{ spitch = chest, hpitch = head, hyaw = yaw, tremble = 0.035 },
			wings(1.9 + shiver, 0.2, -0.4, 0.1 - shiver, 0.8 + shiver, -0.6 - 1.5 * shiver)
		)
	end
	A.roar = {
		strike = 0.24,
		follow = 1.3,
		recover = 0.6,
		legs = false,
		lag = { head = 0.09 },
		keys = {
			key(
				"A",
				0.7,
				"inout",
				g({ spitch = 0.1, hpitch = 0.1, cRu = 0.1, cLu = 0.1 }, wings(1.0, 0.2, -0.3, 0.9, 0.2))
			),
			key(
				"A",
				1,
				"inout",
				g({ spitch = 0.2, hpitch = 0.35, cRu = 0.3, cLu = 0.3 }, wings(1.1, 0.35, -0.2, 0.8, 0.3))
			),
			key("S", 1, "in", out),
			key("F", 0.12, "inout", wave(-0.7, -0.35, 0.06, 0.07)),
			key("F", 0.24, "inout", wave(-0.2, -1.2, 0.14, -0.07)),
			key("F", 0.36, "inout", wave(0.12, -1.35, 0.2, 0.07)),
			key("F", 0.48, "inout", wave(-0.65, -0.4, 0.08, -0.07)),
			key("F", 0.6, "inout", wave(-0.18, -1.15, -0.08, 0.06)),
			key("F", 0.72, "inout", wave(0.12, -1.3, -0.18, -0.06)),
			key("F", 0.84, "inout", wave(-0.3, -0.75, -0.16, 0.05)),
			key(
				"F",
				1,
				"inout",
				from(wave(0.0, -0.9, -0.1, 0), { tremble = 0.012 }, wings(1.6, 0.2, -0.35, 0.4, 0.5, -0.3))
			),
			key("R", 1, "inout", GUARD),
		},
	}
end
A.heavy = A.roar

-- the rage (the third phase, the enrage): coiled down on his haunches, the back humped, the
-- head tucked under and the wings dragged low and wide over the ice, two heaves of the shoulders, then up into the longest roar
do
	local down = g(
		{ py = -0.44, pz = 0.16, ppitch = 0.6, spitch = 0.7, hpitch = 0.1 },
		wings(1.0, 1.0, -0.3, 0.15),
		feet(-0.2, 0.2, 0.16)
	)
	A.rage = {
		strike = 0.5,
		follow = 1.5,
		recover = 0.8,
		legs = true,
		lag = { head = 0.08 },
		keys = {
			key("A", 1, "inout", down),
			key("S", 0.5, "inout", from(down, { py = -0.36, spitch = 0.6, cRu = 0.35, cLu = 0.35, tremble = 0.02 })),
			key("S", 1, "in", from(down, { py = -0.48, spitch = 0.78, hpitch = 0.25, tremble = 0.03 })),
			key(
				"F",
				0.35,
				"inout",
				g(
					{ py = 0.03, pz = 0.1, ppitch = -0.12, spitch = -0.35, hpitch = -0.9, cRu = 0.25, cLu = 0.25 },
					wings(1.9, 0.25, -0.35, 0.15, 0.9, -0.75),
					feet(-0.12, 0.14, 0.14)
				)
			),
			key(
				"F",
				0.55,
				"inout",
				g(
					{ py = -0.06, ppitch = 0.3, spitch = 0.1, hpitch = -1.0, hyaw = 0.25, tremble = 0.02 },
					wings(1.9, 0.2, -0.3, 0.1, 0.4, -0.4),
					feet(-0.12, 0.14, 0.14)
				)
			),
			key(
				"F",
				1,
				"inout",
				g(
					{ py = -0.08, ppitch = 0.34, spitch = 0.14, hpitch = -1.0, hyaw = -0.3, tremble = 0.012 },
					wings(1.8, 0.2, -0.3, 0.2, 0.35, -0.3),
					feet(-0.12, 0.14, 0.14)
				)
			),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the stagger (absolute zero broken, 3 s; the start of his fall at the finisher): thrown back, then down on one wrist,
-- the head hanging, a try to rise that gives way
do
	local slump = g(
		{ py = -0.45, pz = -0.05, px = 0.05, ppitch = 0.8, spitch = 0.5, sroll = 0.2, hpitch = -0.25, hroll = 0.25 },
		one("R", 0.75, 1.7, 0, 1.08, 0, -0.5, -0.5),
		one("L", 1.35, 0.7, -0.4, 0.4, 0.3, -0.6),
		feet(-0.2, 0.2, 0.18)
	)
	A.stagger = {
		strike = 0.25,
		follow = 1.9,
		recover = 0.85,
		legs = true,
		lag = { head = 0.12 },
		keys = {
			key(
				"S",
				1,
				"out",
				g(
					{ py = -0.06, pz = 0.16, ppitch = 0.1, spitch = -0.35, hpitch = -0.6, syaw = 0.2 },
					wings(1.7, 0.3, -0.45, 0.25, 0.8, -0.5),
					feet(-0.05, 0.25, 0.14)
				)
			),
			key("F", 0.2, "in", slump),
			key("F", 0.33, "inout", from(slump, { py = -0.4, spitch = 0.38, hpitch = -0.38, cRu = 0.25, cLu = 0.25 })),
			key("F", 0.45, "inout", from(slump, { py = -0.47, spitch = 0.55, hpitch = -0.15 })),
			key(
				"F",
				0.6,
				"inout",
				from(slump, { py = -0.34, spitch = 0.36, hpitch = -0.75, hyaw = 0.2, sroll = 0.05 })
			),
			key("F", 0.74, "in", from(slump, { py = -0.48, spitch = 0.56, hpitch = -0.05, hyaw = -0.12 })),
			key("F", 0.87, "inout", from(slump, { py = -0.41, spitch = 0.38, hpitch = -0.3, cRu = 0.25, cLu = 0.25 })),
			key("F", 1, "inout", from(slump, { py = -0.47, spitch = 0.55, hpitch = -0.12 })),
			key("R", 1, "inout", GUARD),
		},
	}
end

---------------------------------------------------------------- the entrance and the end

-- the entrance (the hit is the landing, 0.5 s after he appears): he drops from the nest's ledge with the wings held up,
-- hits the ice on his legs and both wrists, sinks under his own weight, rises slowly looking the arena over, and roars
do
	local land = g(
		{ py = -0.39, pz = -0.05, ppitch = 0.84, spitch = 0.42, hpitch = -1.05 },
		wings(0.85, 1.65, 0.0, 0.85, 0, -0.5, -0.5),
		feet(-0.18, 0.18, 0.2)
	)
	A.spawnDragon = {
		strike = 0.35,
		follow = 2.4,
		recover = 0.7,
		legs = true,
		full = true,
		keys = {
			key(
				"A",
				0,
				"lin",
				g(
					{ air = 2.4, pz = 1.0, ppitch = 0.35, spitch = 0.05, hpitch = -0.35 },
					wings(1.95, 0.25, -0.35, 0.2, 0.95, -0.75),
					feet(0.75, 0.85, 0.12),
					{ tL = -0.4, tR = -0.4 }
				)
			),
			key("S", 1, "in", from(land, { py = -0.33, hpitch = -1.2 })),
			-- (the knees give under the weight, the chest nearly on the ice, then he pushes back up and settles)
			key(
				"F",
				0.07,
				"out",
				from(
					land,
					{ py = -0.55, ppitch = 0.9, spitch = 0.52, hpitch = -0.85 },
					wings(1.1, 1.6, 0, 1.3, 0, -0.5, -0.8),
					feet(-0.18, 0.18, 0.26)
				)
			),
			key("F", 0.17, "inout", from(land, { py = -0.27, ppitch = 0.74, spitch = 0.34, hpitch = -1.25 })),
			key("F", 0.27, "inout", from(land, { py = -0.4, spitch = 0.42, hpitch = -1.2 })),
			key(
				"F",
				0.45,
				"inout",
				g(
					{ py = -0.2, ppitch = 0.7, spitch = 0.36, hpitch = -0.7, hyaw = 0.4 },
					wings(0.6, 0.4, -0.3, 1.3),
					feet(-0.18, 0.18, 0.16)
				)
			),
			key(
				"F",
				0.6,
				"inout",
				g(
					{ py = -0.14, ppitch = 0.62, spitch = 0.3, hpitch = -0.62, hyaw = -0.35 },
					wings(0.7, 0.2, -0.35, 1.2),
					feet(-0.18, 0.18, 0.16)
				)
			),
			key(
				"F",
				0.78,
				"inout",
				g(
					{ py = 0.03, pz = 0.12, ppitch = -0.1, spitch = -0.4, hpitch = -0.7, cRu = 0.3, cLu = 0.3 },
					wings(1.75, 0.35, -0.45, 0.2, 0.8, -0.5),
					feet(-0.18, 0.18, 0.16)
				)
			),
			key(
				"F",
				0.86,
				"in",
				g(
					{ py = -0.12, pz = -0.08, ppitch = 0.42, spitch = 0.18, hpitch = -1.0 },
					wings(1.9, 0.2, -0.3, 0.1, 0.35, -0.35),
					feet(-0.18, 0.18, 0.16)
				)
			),
			key(
				"F",
				1,
				"inout",
				g(
					{ py = -0.12, pz = -0.08, ppitch = 0.44, spitch = 0.2, hpitch = -1.0, hyaw = 0.2, tremble = 0.014 },
					wings(1.85, 0.2, -0.3, 0.15, 0.35, -0.35),
					feet(-0.18, 0.18, 0.16)
				)
			),
			key("R", 1, "inout", GUARD),
		},
	}
end

-- the death of the finale (6 s; the look's clone plays it on, Data/BossMotions death.hold): a last cry to the dome, the
-- wings beating to stay up; the legs go one after the other, a wing props him, the head lifts once more and looks at the
-- fighters; the wing gives way and he crashes onto his belly (F1, the dust), the wings spread, the head falling last; a long last breath
do
	local kneel = g(
		{ py = -0.45, pz = -0.05, px = -0.06, ppitch = 0.72, spitch = 0.45, sroll = 0.15, hpitch = -0.5, hroll = 0.2 },
		one("L", 0.75, 1.7, 0, 0.9, 0, -0.5, -0.5),
		one("R", 1.4, 0.1, -0.45, 0.6),
		feet(-0.12, 0.3, 0.16),
		{ fRp = -0.35, fRy = 0.08 }
	)
	-- down on the belly, the legs splayed, both wings sunk flat on the ice beside him, the head laid over to one side
	local lie = from(kneel, {
		py = -0.56,
		px = 0,
		pz = -0.1,
		proll = 0.12,
		ppitch = 0.85,
		spitch = 0.8,
		sroll = 0.12,
		hpitch = -1.25,
		hyaw = 0.5,
		hroll = 0.4,
		fLz = 0.1,
		fRz = 0.3,
		fLx = -0.25,
		fRx = 0.3,
		fLy = 0.03,
		fRy = 0.05,
		fLp = 0.8,
		fRp = 0.35,
	}, wings(1.8, 0.4, 0, 0.3, -1.6))
	A.deathDragon = {
		strike = 0.8,
		follow = 3.2,
		recover = 2.0,
		legs = true,
		hold = true,
		full = true,
		lag = { head = 0.1 },
		keys = {
			key(
				"S",
				1,
				"inout",
				g(
					{ py = 0.04, pz = 0.12, ppitch = -0.15, spitch = -0.42, hpitch = -0.95, tremble = 0.02 },
					wings(1.95, 0.2, -0.35, 0.1, 0.95, -0.85),
					feet(-0.12, 0.14, 0.13)
				)
			),
			key(
				"F",
				0.12,
				"inout",
				g(
					{ py = -0.06, pz = 0.08, px = 0.05, ppitch = 0.1, spitch = -0.1, hpitch = -0.5, sroll = -0.15 },
					wings(1.1, 0.3, 0.1, 0.5),
					feet(-0.12, 0.14, 0.13)
				)
			),
			key(
				"F",
				0.24,
				"inout",
				g(
					{ py = -0.12, pz = 0.1, px = -0.06, ppitch = 0.2, spitch = 0.0, hpitch = -0.4, sroll = 0.15 },
					wings(1.8, 0.25, -0.3, 0.3, 0.8, -0.5),
					feet(-0.12, 0.3, 0.16)
				)
			),
			key("F", 0.38, "in", kneel),
			key("F", 0.46, "out", from(kneel, { py = -0.43, hpitch = -0.35 })),
			key(
				"F",
				0.7,
				"inout",
				from(kneel, { py = -0.38, spitch = 0.25, hpitch = -1.2, hroll = 0.05, sroll = 0.08 })
			),
			key(
				"F",
				0.82,
				"inout",
				from(kneel, { py = -0.44, spitch = 0.35, hpitch = -0.8, hroll = 0.15, sroll = 0.2 })
			),
			-- (the propping wing slides out from under him before the chest comes down)
			key("F", 0.92, "in", mid(kneel, lie, 0.4, one("L", 1.45, 1.35, 0, 1.0, -1.3, -0.4, -0.4))),
			key("F", 1, "lin", lie),
			key("R", 0.12, "out", from(lie, { py = -0.52, hpitch = -1.35 })),
			key("R", 0.25, "in", from(lie, { hpitch = -1.05, hroll = 0.55 })),
			key("R", 0.6, "inout", from(lie, { py = -0.54, spitch = 0.74, hpitch = -1.0, hroll = 0.55 })),
			key("R", 1, "inout", from(lie, { py = -0.57, spitch = 0.82, hpitch = -1.05, hroll = 0.6 })),
		},
	}
end

---------------------------------------------------------------- the style

local STYLE = {
	guard = GUARD,
	-- a heavy walk: long strides, each foot planted for half the cycle (the gait covers half the stride a foot: another
	-- share would drag the feet), the body dropping and rolling over the standing leg
	procedural = {
		rest = REST,
		footZ = 0.08,
		runAt = 1.75, -- (his 14 studs/s are about 2 leg lengths a second: over 3.4 he never ran, he walked fast)
		walk = { k = 1.7, duty = 0.5, lift = 0.22, bob = 0.065, sway = 0.11, yaw = 0.2, lean = -0.12 },
		run = { k = 2.0, duty = 0.5, lift = 0.25, bob = 0.1, sway = 0.09, yaw = 0.22, lean = -0.02 },
		-- standing (and in his stances): the breath fills the chest and lifts the wings, the shoulders roll by turns,
		-- the neck weaves like a snake's
		alive = {
			waves = {
				{ "spitch" :: any, 0.06, 4.4, 0 },
				{ "hpitch" :: any, 0.1, 4.4, 0.3 },
				{ "py" :: any, 0.025, 4.4, 0.05 },
				{ "aRo" :: any, 0.16, 4.4, 0.1 },
				{ "aLo" :: any, 0.16, 4.4, 0.1 },
				{ "eR" :: any, -0.16, 4.4, 0.15 },
				{ "eL" :: any, -0.16, 4.4, 0.15 },
				{ "cRu" :: any, 0.1, 6.1, 0 },
				{ "cLu" :: any, 0.1, 6.1, 0.5 },
				{ "aRp" :: any, 0.1, 6.1, 0 },
				{ "aLp" :: any, 0.1, 6.1, 0.5 },
				{ "proll" :: any, 0.03, 6.1, 0.25 },
				{ "syaw" :: any, 0.08, 7.3, 0 },
				{ "hyaw" :: any, 0.2, 7.3, 0.3 },
				{ "hroll" :: any, 0.08, 9.1, 0 },
			},
		},
		flap = { rate = 0.9, out = 1.25, amp = 0.75, pitch = 0.3, lean = 0.7 },
	},
	idleEvery = { 6, 10 },
	rate = 0.04,
	basic = { "bite", "claw", "bite", "clawL" },
	abilities = {
		-- Data/Bosses
		frostBreath = "breath",
		wingBuffet = "buffet",
		tailSwipe = "tail",
		blizzard = "comets",
		glacialRing = "stomp",
		avalanche = "avalanche",
		iceComet = "iceComet",
		frostTomb = "frostTomb",
		absoluteZero = "absoluteZero",
		-- Data/HazardPatterns
		vg_iceComets = "comets",
		vg_avalanche = "avalanche",
		vg_frostOrbs = "frostOrbs",
		vg_skyShards = "skyShards",
		-- the flight (BossScripts/vaelgrath): the breath runs and the landing
		flightBreath = "breath",
		landing = "landing",
		fireBreath = "breath",
		cleave = "claw",
		slam = "stomp",
		leap = "stomp",
		pounce = "stomp",
		crush = "stomp",
		heavyBlow = "claw",
		charge = "buffet",
	},
	death = { "deathDragon" },
	aggro = "roar",
	spawn = "spawnDragon",
	flinch = {
		front = { spitch = -0.3, hpitch = -0.35, pz = 0.05 },
		back = { spitch = 0.28, hpitch = 0.28, pz = -0.05 },
		left = { sroll = -0.24, hroll = -0.28, syaw = 0.18, px = 0.05 },
		right = { sroll = 0.24, hroll = 0.28, syaw = -0.18, px = -0.05 },
	},
	-- the boss layer (Data/BipedStyles.BossLayer): his blows at the server's own times (a pattern's channel held), a slow
	-- deep breath through the chest, the neck and the wings, the head scanning an empty arena, his roars and the stagger
	-- (dip, roll and wide are the mocap walk's: his is `procedural`)
	boss = {
		dip = 0,
		roll = 0,
		lean = 0.19,
		wide = 0,
		calm = 0.5,
		scan = 0.5,
		breath = { 4.4, 0.085 },
		castDamp = 0.8,
		-- low, the wings half open, the head thrust out
		rage = g(
			{ py = -0.2, ppitch = 0.68, spitch = 0.46, hpitch = -1.05 },
			wings(1.4, 0.05, -0.4, 0.45, 0, -0.1),
			feet(-0.18, 0.15, 0.13)
		),
		-- behind his spawn's shield: up, looking down at them, the right wing drawn across the chest like a shield
		shield = g(
			{ py = -0.02, ppitch = 0.25, spitch = 0.1, hpitch = 0.05, syaw = 0.12 },
			one("R", 0.6, 1.1, 0.9, 0.9),
			one("L", 0.5, -0.5, -0.1, 1.2),
			feet(-0.08, 0.08, 0.1)
		),
		roar = "roar",
		rageRoar = "rage",
		stagger = "stagger",
		roarHit = 0.9,
	},
	actions = A,
}

return STYLE
