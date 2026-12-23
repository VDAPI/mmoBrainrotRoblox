--!strict
-- 2026-12-23, the boar: blows that read. Built on the style in Data/QuadStyles (`base`), which stays as it is: `a` goes to the
-- game, `b` is the other version shown for rating.
-- The regular blows only (W 0.55), made for the player's camera, where a nod of the head is not seen: the whole body
-- gathers and strikes. Version a: `gore`, the lunge that rips upward, and `slash`, the flank swung round behind the
-- tusks. Version b: `gore`, a flat ram with all four hooves off the ground, and `slash`, up on the hind legs and down.
type Style = { [string]: any }
type Pose = { [string]: number }
type Key = { seg: string, u: number, ease: string, pose: Pose }

local function deg(d: number): number
	return math.rad(d)
end

return function(base: Style, _mirrored: (any) -> any): { a: Style, b: Style }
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
	-- under its own head, the hooves land and the tusks come up on the hit; the rip carries the whole front off the
	-- ground, which drops back heavily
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
		hips("S", 1, "in", {
			bz = -0.8,
			by = -0.03,
			bpitch = deg(3),
			npitch = deg(-8),
			hpitch = deg(-8),
			hroll = deg(12),
			hyaw = deg(4),
			FLz = -0.75,
			FRz = -0.85,
			HLz = -0.2,
			HRz = -0.1,
			tpitch = deg(0),
		}),
		hips("F", 0.35, "out", {
			bz = -0.84,
			by = 0.02,
			bpitch = deg(26),
			npitch = deg(-16),
			hpitch = deg(-14),
			hroll = deg(24),
			hyaw = deg(12),
			FLk = 0,
			FRk = 0,
			FLu = deg(20),
			FRu = deg(34),
			FLf = deg(45),
			FRf = deg(60),
			HLz = -0.3,
			HRz = -0.2,
			tpitch = deg(-10),
		}),
		hips("F", 0.6, "inout", {
			bz = -0.82,
			by = 0.02,
			bpitch = deg(24),
			npitch = deg(-14),
			hpitch = deg(-12),
			hroll = deg(18),
			hyaw = deg(14),
			FLk = 0,
			FRk = 0,
			FLu = deg(26),
			FRu = deg(28),
			FLf = deg(50),
			FRf = deg(50),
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

	-- a, the slash: the forequarters hop round to one side, the head laid back along the flank, then the whole body
	-- swings about the hips and the tusks cut across
	a.actions.slash = blow(0.26, 0.42, {
		hips("A", 0.5, "inout", {
			bz = 0.1,
			by = 0,
			byaw = deg(-15),
			syaw = deg(-5),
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
			byaw = deg(-34),
			syaw = deg(-12),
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
			byaw = deg(-20),
			syaw = deg(-12),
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
			byaw = deg(12),
			syaw = deg(6),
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
			byaw = deg(36),
			syaw = deg(14),
			broll = deg(3),
			npitch = deg(-8),
			hyaw = deg(34),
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
			byaw = deg(30),
			syaw = deg(8),
			broll = deg(2),
			npitch = deg(12),
			hyaw = deg(16),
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
			byaw = deg(10),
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
	-- and strikes with the forehead; stopped dead, its rump kicks up behind it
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
			bz = -0.92,
			by = -0.04,
			bpitch = deg(-5),
			npitch = deg(24),
			hpitch = deg(-2),
			FLz = -1.02,
			FRz = -0.92,
			HLz = -0.42,
			HRz = -0.52,
			tpitch = deg(10),
		}),
		key("F", 0.35, "out", {
			bz = -0.88,
			by = 0.08,
			bpitch = deg(-21),
			sflex = deg(10),
			npitch = deg(-6),
			hpitch = deg(-8),
			FLz = -1.02,
			FRz = -0.92,
			HLk = 0,
			HRk = 0,
			HLu = deg(15),
			HRu = deg(5),
			HLf = deg(45),
			HRf = deg(35),
			tpitch = deg(60),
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
	-- the hooves and the tusks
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
			bz = -0.55,
			by = -0.04,
			bpitch = deg(-4),
			npitch = deg(24),
			hpitch = deg(8),
			hroll = deg(8),
			FLz = -0.65,
			FRz = -0.75,
			tpitch = deg(50),
		}),
		hips("F", 0.4, "out", {
			bz = -0.52,
			by = -0.1,
			bpitch = deg(-8),
			npitch = deg(30),
			hpitch = deg(8),
			hroll = deg(4),
			FLz = -0.65,
			FRz = -0.75,
			tpitch = deg(60),
		}),
		hips("F", 1, "inout", { bz = -0.48, by = -0.05, bpitch = deg(-3), FLz = -0.65, FRz = -0.75 }),
		hips("R", 0.5, "inout", { bz = -0.22, FLz = -0.3, FLy = 0.12, FRz = -0.6 }),
		key("R", 1, "inout", {}),
	})
	b.basic = { "gore", "slash" }
	return { a = a, b = b }
end
