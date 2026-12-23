--!strict
-- 2026-12-23, the boar: blows that read. Built on the style in Data/QuadStyles (`base`), which stays as it is: `a` goes to the
-- game, `b` is the other version shown for rating.
-- The regular blows (W 0.55) and the death; the blows are made for the player's camera, where a nod of the head is not seen: the whole body
-- gathers and strikes. Version a: `gore`, the lunge that rips upward, and `slash`, the flank swung round behind the
-- tusks. Version b: `gore`, a flat ram with all four hooves off the ground, and `slash`, up on the hind legs and down.
type Style = { [string]: any }
type Pose = { [string]: number }
type Key = { seg: string, u: number, ease: string, pose: Pose }

local function deg(d: number): number
	return math.rad(d)
end

local function merge(one: Pose, two: Pose): Pose
	local out = table.clone(one)
	for name, v in two do
		out[name] = v
	end
	return out
end

return function(base: Style, mirrored: (any) -> any): { a: Style, b: Style }
	local a = table.clone(base)
	a.actions = table.clone(base.actions)
	local b = table.clone(a)
	b.actions = table.clone(a.actions)

	-- a key over the fighting stance (planted feet)
	local function key(seg: string, u: number, ease: string, over: Pose): Key
		local pose: Pose = table.clone(base.stance)
		for name, v in over do
			pose[name] = v
		end
		return { seg = seg, u = u, ease = ease, pose = pose }
	end
	-- the same with the body turning about the hips (the hind feet stay under them)
	local function hips(seg: string, u: number, ease: string, over: Pose): Key
		local out = key(seg, u, ease, over)
		out.pose.bpy, out.pose.bpz = 1, 0.6
		return out
	end
	local function blow(follow: number, recover: number, keys: { Key }): any
		return { strike = 0.18, follow = follow, recover = recover, legs = true, full = true, sided = true, keys = keys }
	end

	-- a, the rip: it sinks back on its haunches with the snout at the ground and the head cocked, bursts a step forward
	-- under its own head, the hooves land just before the hit and the tusks are already high on it; the rip carries the front hooves a
	-- little off the ground, which drop back heavily
	a.actions.gore = blow(0.3, 0.4, {
		hips("A", 0.55, "out", {
			bz = 0.28,
			by = -0.09,
			bpitch = deg(-8),
			npitch = deg(28),
			hpitch = deg(6),
			hroll = deg(-16),
			hyaw = deg(-10),
			tpitch = deg(45),
		}),
		hips("A", 1, "inout", {
			bz = 0.36,
			by = -0.1,
			bpitch = deg(-9),
			npitch = deg(30),
			hpitch = deg(6),
			hroll = deg(-22),
			hyaw = deg(-14),
			tpitch = deg(55),
		}),
		hips("S", 0.45, "lin", {
			bz = -0.25,
			by = 0.05,
			bpitch = deg(5),
			npitch = deg(38),
			hpitch = deg(8),
			hroll = deg(-20),
			hyaw = deg(-10),
			FLk = 0,
			FRk = 0,
			FLu = deg(30),
			FRu = deg(38),
			FLf = deg(55),
			FRf = deg(40),
			tpitch = deg(20),
		}),
		hips("S", 0.68, "lin", {
			bz = -0.62,
			by = -0.05,
			bpitch = deg(-3),
			npitch = deg(24),
			hpitch = deg(4),
			hroll = deg(-10),
			hyaw = deg(-4),
			FLz = -0.7,
			FRz = -0.78,
			HLz = -0.12,
			HRz = -0.02,
			tpitch = deg(8),
		}),
		hips("S", 1, "lin", {
			bz = -0.8,
			by = -0.12,
			bpitch = deg(7),
			npitch = deg(-24),
			hpitch = deg(-16),
			hroll = deg(16),
			hyaw = deg(6),
			FLz = -0.7,
			FRz = -0.78,
			HLz = -0.2,
			HRz = -0.1,
			tpitch = deg(-4),
		}),
		hips("F", 0.3, "out", {
			bz = -0.84,
			by = 0.01,
			bpitch = deg(17),
			npitch = deg(-14),
			hpitch = deg(-13),
			hroll = deg(24),
			hyaw = deg(12),
			FLk = 0,
			FRk = 0,
			FLu = deg(14),
			FRu = deg(26),
			FLf = deg(35),
			FRf = deg(52),
			HLz = -0.3,
			HRz = -0.2,
			tpitch = deg(-10),
		}),
		hips("F", 0.55, "inout", {
			bz = -0.82,
			by = 0.01,
			bpitch = deg(15),
			npitch = deg(-11),
			hpitch = deg(-11),
			hroll = deg(18),
			hyaw = deg(14),
			FLk = 0,
			FRk = 0,
			FLu = deg(18),
			FRu = deg(20),
			FLf = deg(40),
			FRf = deg(42),
			HLz = -0.3,
			HRz = -0.2,
			tpitch = deg(5),
		}),
		hips("F", 1, "in", {
			bz = -0.7,
			by = -0.09,
			bpitch = deg(-6),
			npitch = deg(20),
			hpitch = deg(4),
			hroll = deg(4),
			FLz = -0.6,
			FRz = -0.7,
			HLz = -0.3,
			HRz = -0.2,
			tpitch = deg(25),
		}),
		hips("R", 0.45, "inout", {
			bz = -0.32,
			FLz = -0.3,
			FLy = 0.12,
			FRz = -0.6,
			HLz = -0.25,
			HRz = 0,
			HRy = 0.06,
		}),
		key("R", 1, "inout", {}),
	})

	-- a, the slash: the forequarters hop round to one side, the head laid back along the flank, then the chest
	-- and the neck swing round (the rump only half as far) and the tusks cut across
	a.actions.slash = blow(0.18, 0.42, {
		hips("A", 0.5, "inout", {
			bz = 0.1,
			by = 0,
			byaw = deg(-8),
			syaw = deg(-12),
			npitch = deg(22),
			hyaw = deg(-16),
			hroll = deg(14),
			FLy = 0.16,
			FRy = 0.12,
			tpitch = deg(35),
			tyaw = deg(25),
		}),
		hips("A", 1, "inout", {
			FLf = 0.7,
			FRf = 0.7,
			bz = 0.17,
			by = -0.02,
			byaw = deg(-17),
			syaw = deg(-27),
			broll = deg(-3),
			npitch = deg(28),
			hyaw = deg(-32),
			hroll = deg(20),
			tpitch = deg(45),
			tyaw = deg(40),
		}),
		hips("S", 0.45, "lin", {
			bz = -0.25,
			by = 0.05,
			byaw = deg(-10),
			syaw = deg(-22),
			npitch = deg(28),
			hyaw = deg(-34),
			hroll = deg(10),
			FLk = 0,
			FRk = 0,
			FLu = deg(30),
			FRu = deg(30),
			FLf = deg(50),
			FRf = deg(50),
			tpitch = deg(20),
		}),
		hips("S", 1, "in", {
			bz = -0.7,
			by = -0.03,
			byaw = deg(6),
			syaw = deg(12),
			broll = deg(2),
			npitch = deg(4),
			hyaw = deg(6),
			hroll = deg(-20),
			FLz = -0.5,
			FRz = -0.65,
			HLz = -0.1,
			HRz = -0.2,
			tpitch = deg(10),
			tyaw = deg(-30),
		}),
		hips("F", 0.45, "out", {
			bz = -0.66,
			by = -0.05,
			byaw = deg(12),
			syaw = deg(21),
			broll = deg(3),
			npitch = deg(-8),
			hyaw = deg(24),
			hroll = deg(-28),
			FLz = -0.5,
			FRz = -0.65,
			HLz = -0.1,
			HRz = -0.2,
			tpitch = deg(15),
			tyaw = deg(-45),
		}),
		hips("F", 1, "inout", {
			bz = -0.55,
			by = -0.06,
			byaw = deg(10),
			syaw = deg(14),
			broll = deg(2),
			npitch = deg(12),
			hyaw = deg(12),
			hroll = deg(-8),
			FLz = -0.5,
			FRz = -0.65,
			HLz = -0.1,
			HRz = -0.2,
			tpitch = deg(25),
			tyaw = deg(-20),
		}),
		hips("R", 0.5, "inout", {
			bz = -0.2,
			byaw = deg(4),
			syaw = deg(4),
			FLz = -0.2,
			FLy = 0.14,
			FRz = -0.3,
			FRy = 0.1,
			HLz = -0.1,
			HRz = -0.1,
		}),
		key("R", 1, "inout", {}),
	})
	a.basic = { "gore", "slash" }

	-- b, the ram: the hooves dig in and the body winds back low, then it flies flat, all four hooves off the ground,
	-- and strikes with the forehead low and the hind legs straight behind; stopped dead, its rump hops a little
	b.actions.gore = blow(0.3, 0.45, {
		key("A", 0.55, "out", {
			bz = 0.36,
			by = -0.12,
			bpitch = deg(-5),
			npitch = deg(26),
			hpitch = deg(4),
			tpitch = deg(45),
			FLz = -0.05,
			FRz = 0.05,
		}),
		key("A", 1, "inout", {
			FLf = 0.6,
			FRf = 0.6,
			HLf = 0.5,
			HRf = 0.5,
			bz = 0.42,
			by = -0.16,
			bpitch = deg(-4),
			npitch = deg(28),
			hpitch = deg(4),
			tpitch = deg(60),
			FLz = -0.05,
			FRz = 0.05,
		}),
		key("S", 0.5, "lin", {
			bz = -0.3,
			by = 0.12,
			bpitch = deg(4),
			sflex = deg(-8),
			npitch = deg(28),
			hpitch = deg(2),
			FLk = 0,
			FRk = 0,
			HLk = 0,
			HRk = 0,
			FLu = deg(45),
			FRu = deg(38),
			FLf = deg(25),
			FRf = deg(35),
			HLu = deg(-42),
			HRu = deg(-34),
			HLf = deg(10),
			HRf = deg(15),
			tpitch = deg(30),
		}),
		key("S", 1, "in", {
			bz = -1.12,
			by = -0.1,
			bpitch = deg(-9),
			sflex = deg(-4),
			npitch = deg(42),
			hpitch = deg(8),
			FLz = -0.98,
			FRz = -0.86,
			HLz = -0.34,
			HRz = -0.24,
			tpitch = deg(35),
		}),
		key("F", 0.2, "inout", {
			bz = -1.1,
			by = -0.02,
			bpitch = deg(-15),
			sflex = deg(5),
			npitch = deg(36),
			hpitch = deg(6),
			FLz = -0.98,
			FRz = -0.86,
			HLk = 0,
			HRk = 0,
			HLu = deg(-14),
			HRu = deg(-8),
			HLf = deg(22),
			HRf = deg(18),
			tpitch = deg(55),
		}),
		key("F", 0.5, "in", {
			bz = -1.0,
			by = -0.09,
			bpitch = deg(-6),
			npitch = deg(30),
			hpitch = deg(4),
			FLz = -0.98,
			FRz = -0.86,
			HLz = -0.6,
			HRz = -0.7,
			tpitch = deg(30),
		}),
		key("F", 1, "in", {
			bz = -0.78,
			by = -0.05,
			bpitch = deg(2),
			npitch = deg(16),
			FLz = -0.92,
			FRz = -0.82,
			HLz = -0.42,
			HRz = -0.52,
			tpitch = deg(15),
		}),
		key(
			"R",
			0.35,
			"inout",
			{ bz = -0.5, FLz = -0.5, FLy = 0.12, FRz = -0.75, HLz = -0.42, HRz = -0.25, HRy = 0.1 }
		),
		key("R", 0.7, "inout", { bz = -0.22, FLz = -0.35, FRz = -0.2, FRy = 0.12, HLz = -0.2, HLy = 0.1, HRz = -0.3 }),
		key("R", 1, "inout", {}),
	})

	-- b, the hew: up on the hind legs, the hooves tucked and the head drawn back, then the whole weight comes down on
	-- the bent forelegs, the snout at the ground, and stays there a moment
	b.actions.slash = blow(0.24, 0.42, {
		hips("A", 0.42, "out", { bz = 0.05, by = -0.14, bpitch = deg(-8), npitch = deg(24), tpitch = deg(25) }),
		hips("A", 0.95, "inout", {
			bz = 0.05,
			by = 0.04,
			bpitch = deg(42),
			npitch = deg(4),
			hpitch = deg(-8),
			hroll = deg(-14),
			FLk = 0,
			FRk = 0,
			FLu = deg(30),
			FRu = deg(45),
			FLf = deg(60),
			FRf = deg(75),
			tpitch = deg(-10),
		}),
		hips("A", 1, "inout", {
			bz = 0,
			by = 0.05,
			bpitch = deg(45),
			npitch = deg(0),
			hpitch = deg(-10),
			hroll = deg(-16),
			FLk = 0,
			FRk = 0,
			FLu = deg(40),
			FRu = deg(50),
			FLf = deg(60),
			FRf = deg(70),
			tpitch = deg(-10),
		}),
		hips("S", 1, "in", {
			bz = -0.6,
			by = -0.12,
			bpitch = deg(-12),
			npitch = deg(42),
			hpitch = deg(12),
			hroll = deg(8),
			FLz = -0.65,
			FRz = -0.75,
			tpitch = deg(50),
		}),
		-- (the weight stays down on the bent forelegs for 0.1 s)
		hips("F", 0.2, "out", {
			bz = -0.6,
			by = -0.15,
			bpitch = deg(-14),
			npitch = deg(45),
			hpitch = deg(12),
			hroll = deg(5),
			FLz = -0.65,
			FRz = -0.75,
			tpitch = deg(60),
		}),
		hips("F", 0.45, "lin", {
			bz = -0.59,
			by = -0.15,
			bpitch = deg(-14),
			npitch = deg(45),
			hpitch = deg(12),
			hroll = deg(4),
			FLz = -0.65,
			FRz = -0.75,
			tpitch = deg(55),
		}),
		hips("F", 1, "inout", { bz = -0.5, by = -0.06, bpitch = deg(-5), npitch = deg(22), FLz = -0.65, FRz = -0.75 }),
		hips("R", 0.5, "inout", { bz = -0.22, FLz = -0.3, FLy = 0.12, FRz = -0.6 }),
		key("R", 1, "inout", {}),
	})
	b.basic = { "gore", "slash" }

	-- both: the death onto the flank, the body never off the ground: the legs buckle, then it rolls over its folded legs,
	-- slow at first. `ups`: the body's height at each key of the roll, measured on the mesh (its lowest point at 0), by
	-- side, as the mesh is not symmetric.
	local function fall(ups: { number }): any
		local folded: Pose = { FLf = 1.3, FRf = 1.3, HLf = 1, HRf = 1 }
		local loose: Pose = {
			FLu = deg(15),
			FRu = deg(20),
			HLu = deg(10),
			HRu = deg(18),
			FLf = deg(20),
			FRf = deg(25),
			HLf = deg(15),
			HRf = deg(15),
			FLo = deg(-12),
			HLo = deg(-12),
			FRo = deg(-18),
			HRo = deg(-18),
			nyaw = deg(16),
			npitch = deg(-4),
			hroll = deg(6),
			tpitch = deg(-10),
		}
		local keys: { Key } = {
			key("S", 1, "out", { bz = 0.1, bpitch = deg(7), npitch = deg(-6), hpitch = deg(-10) }),
			key("F", 0.38, "in", merge(folded, { by = -0.24, bpitch = deg(-6), npitch = deg(24), hpitch = deg(4) })),
		}
		-- a key of the roll: the legs from folded (0) to loose (1)
		local function roll(seg: string, u: number, ease: string, deep: number, open: number, over: Pose)
			local pose: Pose = { by = ups[#keys - 1], broll = deg(deep), bpx = -0.5, bpitch = deg(-4) }
			for name, v in loose do
				pose[name] = v * open + (folded[name] or 0) * (1 - open)
			end
			pose.npitch = deg(20) * (1 - open) + loose.npitch * open
			for name, v in over do
				pose[name] = v
			end
			table.insert(keys, { seg = seg, u = u, ease = ease, pose = pose })
		end
		roll("F", 0.52, "lin", 10, 0, {})
		roll("F", 0.65, "lin", 24, 0.1, {})
		roll("F", 0.77, "lin", 42, 0.3, {})
		roll("F", 0.89, "lin", 65, 0.6, {})
		roll("F", 0.945, "lin", 76, 0.75, {})
		roll("F", 1, "lin", 86, 0.9, {})
		roll("R", 0.35, "out", 86, 1, { HRu = deg(32), HRf = deg(5) })
		roll("R", 1, "inout", 87, 1, { nyaw = deg(18), HRu = deg(22), HRf = deg(12) })
		return { strike = 0.12, follow = 0.68, recover = 0.35, legs = true, full = true, hold = true, keys = keys }
	end
	local left = fall({ -0.231, -0.246, -0.242, -0.247, -0.192, 0.004, 0.008, 0.032 }) -- UPL
	local right = mirrored(fall({ -0.242, -0.248, -0.228, -0.216, -0.167, -0.049, -0.050, -0.035 })) -- UPR
	a.actions.deathL, a.actions.deathR = left, right
	b.actions.deathL, b.actions.deathR = left, right
	return { a = a, b = b }
end
