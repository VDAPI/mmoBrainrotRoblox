--!strict
-- Last Bastion's pieces (Data/SkillFx/lastBastion). The motion: the blade slams down across the brow like a roof at the hit
-- (0.18), an unseen blow rocks him (0.42 = hit + 0.24) and he shoves it back (0.60 = hit + 0.42).

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local WIDE = 6.5 -- studs, where the swords stand
local TALL = 9.5 -- their hilts over the ground
local SWORDS = 6
local BLADE = 9.5
local LEAN = 24 -- degrees they lean in over him
local LOCK = 0.03 -- seconds between the pairs
local DROP = 0.07
local PRE = 0.05 -- seconds of the fall that are over at the hit
local BLOW = 0.24 -- the unseen blow
local SHOVE = 0.42 -- he throws it back
local OFF = 0.95 -- they go up in gold leaf
local GONE = 1.3

-- How far out the k-th sword stands (none straight ahead or behind: the view stays free).
local function ribAt(k: number): number
	return (k - 0.5) / SWORDS * math.pi * 2
end

pieces.lastBastion_call = function(ctx: Fx.Ctx)
	local g = Fx.feetOf(ctx)
	-- light runs over the ground to where they will stand
	Fx.ring(ctx, g + UP * 0.4, "spark", c.GOLD, 18, WIDE * 9, {
		drag = 6,
		spread = 3,
		life = { 0.14, 0.2 },
		sizeSeq = ns(0, 1.6, 0.5, 3, 1, 1),
		squash = -0.4,
		parallel = true,
	})
	Fx.stream(ctx, Fx.follow(ctx, "tip"), "glow", c.GOLD, 60, math.max(0.05, ctx.seconds - 0.05), {
		speed = { 0, 0.4 },
		life = { 0.1, 0.16 },
		size = { 1.5, 0.4 },
		alpha = { 0.2, 1 },
	})
end

pieces.lastBastion_flash = function(ctx: Fx.Ctx)
	local g, look = Fx.feetOf(ctx), Fx.look(ctx)
	Fx.light(ctx, g + UP * 5, c.GOLD, 24, 2, 0.5)
	-- the hilts meet over him
	SgKit.after(LOCK * 2 + DROP, function()
		Fx.pop(ctx, g + UP * TALL, "hitStar", c.GOLD_PALE, 6, 0.1)
	end)
	-- the blow that does not get through: in the frame it lands a ring stands before the blades
	SgKit.after(BLOW, function()
		local hit = g + look * (WIDE * 0.86) + UP * 4.6
		Fx.pop(ctx, hit, "rays", c.HOT, 8, 0.1)
		Fx.light(ctx, hit + look, c.HOT, 26, 2.6, 0.35)
		SgKit.standDisc(hit, "ring", 5.5, c.GOLD, {
			normal = (look + UP * 0.45).Unit,
			seconds = 0.42,
			from = 0.15,
			grow = 0.6,
			alpha = 0.05,
			hold = 0.4,
			to = c.GOLD_DEEP,
		})
	end)
end

-- A giant's sword on its point: two long wedges back to back are the blade, a dark fuller, guard, grip and pommel.
local function forge(size: number): { BasePart }
	local steel = c.STEEL_DEEP:Lerp(c.STEEL, 0.35)
	local metal = Enum.Material.Metal
	return {
		Pool.part("Wedge", steel, V(0.35, BLADE, 1.15) * size, metal, 0),
		Pool.part("Wedge", steel:Lerp(c.STEEL, 0.4), V(0.35, BLADE, 1.15) * size, metal, 0),
		Pool.part("Block", c.STEEL_DARK, V(0.4, BLADE * 0.6, 0.45) * size, metal, 0),
		Pool.part("Block", c.GOLD_DEEP, V(3.2, 0.5, 0.65) * size, metal, 0),
		Pool.part("Cylinder", c.ASH, V(1.9, 0.45, 0.45) * size, Enum.Material.Leather, 0),
		Pool.part("Ball", c.GOLD, V(1, 1, 1) * size, metal, 0),
	}
end

local HELD: { CFrame } = {
	CFrame.new(0.575, BLADE / 2, 0) * CFrame.Angles(0, 0, math.pi) * CFrame.Angles(0, math.pi / 2, 0),
	CFrame.new(-0.575, BLADE / 2, 0) * CFrame.Angles(0, 0, math.pi) * CFrame.Angles(0, -math.pi / 2, 0),
	CFrame.new(0, BLADE * 0.68, 0),
	CFrame.new(0, BLADE, 0),
	CFrame.new(0, BLADE + 1.1, 0) * CFrame.Angles(0, 0, math.pi / 2),
	CFrame.new(0, BLADE + 2.2, 0),
}

-- Holds it with its point (a stud under the ground) at the foot of `f`, `up` studs over its place.
local function hold(parts: { BasePart }, f: CFrame, size: number, up: number, clear: number)
	for k, part in parts do
		local at = HELD[k]
		part.CFrame = (f * (at.Rotation + (at.Position - UP) * size)) + UP * up
		part.Transparency = clear
	end
end

type Sword = { foot: Vector3, out: Vector3, late: number, parts: { BasePart }, frame: CFrame }

pieces.lastBastion_swords = function(ctx: Fx.Ctx)
	local g = Fx.feetOf(ctx)
	local yaw = Fx.body(ctx) - Fx.body(ctx).Position
	-- giants' swords drop round him by pairs from the front, points in the ground, hilts together over his head
	local swords: { Sword } = {}
	for k = 1, SWORDS do
		if ctx.simple and k % 2 == 0 then
			continue
		end
		local a = ribAt(k)
		local out = yaw:VectorToWorldSpace(V(math.sin(a), 0, -math.cos(a)))
		local foot = SgKit.ground(g + out * WIDE)
		swords[#swords + 1] = {
			foot = foot,
			out = out,
			late = (math.min(k, SWORDS + 1 - k) - 1) * LOCK,
			frame = CFrame.new(foot),
			parts = forge(1),
		}
	end
	local function put(t: number)
		for i, s in swords do
			local u = math.clamp((t - s.late) / DROP, 0, 1)
			-- the blow makes them ring, his shove opens them a little like a hand
			local ring = if t > BLOW then 3 * math.max(0, 1 - (t - BLOW) / 0.16) * math.cos((t - BLOW) * 75 + i) else 0
			local open = 9 * math.clamp((t - SHOVE) / 0.08, 0, 1)
			s.frame = CFrame.lookAt(s.foot, s.foot + s.out) * CFrame.Angles(math.rad(LEAN - open + ring), 0, 0)
			local clear = math.clamp((t - OFF) / (GONE - OFF), 0, 1)
			hold(s.parts, s.frame, 1, 12 * (1 - u * u), if u <= 0 then 1 else clear)
		end
	end
	put(PRE)
	SgKit.over(GONE - PRE, function(_u: number, t: number): boolean?
		put(t + PRE)
		return nil
	end, function()
		for _, s in swords do
			for _, part in s.parts do
				Pool.release(part)
			end
		end
	end)
	-- the gold light in their fullers, on the side the camera sees, once they stand
	local camera = workspace.CurrentCamera
	SgKit.after(LOCK * 2 + DROP, function()
		for _, s in swords do
			local near = if camera and (camera.CFrame.Position - s.foot):Dot(s.out) < 0 then 0.3 else -0.3
			SgKit.beam(s.foot, s.foot + UP, "trailSoft", c.GOLD, {
				core = true,
				width = 0.1,
				width1 = 0.5,
				seconds = OFF - LOCK * 2 - DROP + 0.1,
				hold = 0.6,
				emission = 0.7,
				brightness = 1.3,
				follow = function(): (Vector3?, Vector3?)
					return (s.frame * CFrame.new(0, 1, near)).Position,
						(s.frame * CFrame.new(0, BLADE - 1.4, near)).Position
				end,
			})
		end
	end)
	SgKit.disc(g, "ring", WIDE, c.GOLD, {
		edge = true,
		seconds = 1.4,
		from = 0.7,
		grow = 0.08,
		fadeIn = 0.02,
		alpha = 0.15,
	})
	SgKit.disc(
		g,
		"glow",
		WIDE * 1.4,
		c.GOLD_DEEP,
		{ seconds = 1.3, from = 0.6, grow = 0.1, fadeIn = 0.02, alpha = 0.35 }
	)
	-- each drives into the ground: earth and stones round the foot
	local n = 0
	Fx.stream(
		ctx,
		function(): CFrame?
			n += 1
			local a = ribAt(n % SWORDS + 1)
			local out = yaw:VectorToWorldSpace(V(math.sin(a), 0, -math.cos(a)))
			local at = g + out * WIDE + UP * 0.3
			return CFrame.lookAt(at, at + out * 0.6 + UP)
		end,
		"debris",
		c.ROCK,
		300,
		0.12,
		{
			normal = Enum.NormalId.Front,
			spread = 24,
			speed = { 12, 24 },
			life = { 0.5, 0.8 },
			size = { 1, 0.6 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			accel = V(0, -50, 0),
			emission = 0,
		}
	)
	Fx.ring(ctx, g + UP * 0.4, "smoke", c.DUST, 26, 26, {
		drag = 3.6,
		spread = 8,
		life = { 0.5, 0.85 },
		sizeSeq = ns(0, 1.8, 0.4, 3.6, 1, 4.6),
		alphaSeq = ns(0, 0.2, 0.4, 0.4, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
end

pieces.lastBastion_blow = function(ctx: Fx.Ctx)
	local g, look = Fx.feetOf(ctx), Fx.look(ctx)
	SgKit.after(BLOW, function()
		-- it breaks on the steel: fire and sparks slide off to both sides, over the blades and away
		local hit = g + look * (WIDE + 0.4) + UP * 4.2
		Fx.spray(ctx, CFrame.lookAt(hit, hit + look), "spark", c.SPARK, 46, {
			colorSeq = Fx.cs(c.HOT, c.SPARK, c.EMBER, 0.3),
			normal = Enum.NormalId.Front,
			spread = 82,
			speed = { 20, 46 },
			drag = 3,
			life = { 0.3, 0.6 },
			sizeSeq = ns(0, 1.4, 0.3, 2.8, 1, 0.4),
			alphaSeq = ns(0, 0, 0.6, 0.2, 1, 1),
			squash = -0.5,
			parallel = true,
			accel = V(0, -22, 0),
		})
		-- all the steel answers: glints over every blade
		Fx.spray(ctx, CFrame.new(g + UP * 1.5), "hitStar", c.GOLD, 26, {
			shape = "sphere",
			surface = true,
			area = V(WIDE * 2, TALL * 1.6, WIDE * 2),
			speed = { 1, 3 },
			life = { 0.18, 0.4 },
			sizeSeq = ns(0, 0.6, 0.3, 1.9, 1, 0.2),
			alphaSeq = ns(0, 0, 0.5, 0.2, 1, 1),
			rot = { 0, 90 },
			emission = 0.8,
		})
	end)
	SgKit.after(SHOVE, function()
		-- and he throws it back
		Fx.ring(ctx, g + UP * 0.5, "smoke", c.DUST:Lerp(c.GOLD, 0.25), 34, 52, {
			drag = 3.6,
			spread = 5,
			life = { 0.5, 0.95 },
			sizeSeq = ns(0, 2.2, 0.4, 4.4, 1, 5.6),
			alphaSeq = ns(0, 0.15, 0.4, 0.35, 1, 1),
			rot = { 0, 360 },
			emission = 0.1,
		})
		Fx.ring(ctx, g + UP * 0.8, "spark", c.GOLD, 24, 44, {
			drag = 3,
			spread = 4,
			life = { 0.26, 0.38 },
			sizeSeq = ns(0, 1.6, 0.4, 3.6, 1, 1),
			squash = -0.4,
			parallel = true,
		})
	end)
end

pieces.lastBastion_embers = function(ctx: Fx.Ctx)
	local g = Fx.feetOf(ctx)
	SgKit.after(OFF, function()
		-- the steel comes apart into gold that sinks round him
		Fx.spray(ctx, CFrame.new(g + UP * 1), "foil", c.GOLD, 30, {
			shape = "sphere",
			surface = true,
			area = V(WIDE * 1.9, TALL * 1.7, WIDE * 1.9),
			speed = { 0, 1 },
			life = { 0.8, 1.4 },
			sizeSeq = ns(0, 0, 0.15, 1, 1, 0.5),
			alphaSeq = ns(0, 0.1, 0.7, 0.2, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -120, 120 },
			accel = V(0, -3.5, 0),
		})
	end)
end

-- For as long as it holds: small swords of the same make stand guard round him, points down, in a slow round.
pieces.lastBastion_hold = function(ctx: Fx.Ctx)
	local root = SgKit.root(ctx.caster)
	local live = ctx.seconds - GONE - 0.2
	if not root or live < 0.5 then
		return
	end
	SgKit.after(GONE - 0.25, function()
		local size, n = 0.4, if ctx.simple then 2 else 4
		local swords: { { BasePart } } = {}
		for k = 1, n do
			swords[k] = forge(size)
		end
		local function put(_u: number, t: number): boolean?
			if not root.Parent then
				return false
			end
			local g = SgKit.ground(root.Position)
			local clear = math.max(1 - t / 0.3, math.clamp((t - live + 0.4) / 0.4, 0, 1), 0)
			for k, parts in swords do
				local a = k / n * math.pi * 2 + t * 0.9
				local out = V(math.cos(a), 0, math.sin(a))
				local foot = g + out * 3.4 + UP * (1.1 + 0.2 * math.sin(t * 2.2 + k * 1.6))
				hold(parts, CFrame.lookAt(foot, foot + out), size, 0, clear)
			end
			return nil
		end
		put(0, 0)
		SgKit.over(live, put, function()
			for _, parts in swords do
				for _, part in parts do
					Pool.release(part)
				end
			end
		end)
		SgKit.disc(root.Position, "ring", 3.8, c.GOLD, {
			edge = true,
			seconds = live,
			fadeIn = 0.3,
			alpha = 0.35,
			hold = 0.92,
			follow = function(): Vector3?
				return if root.Parent then root.Position else nil
			end,
		})
	end)
end

-- Allies in his cover: one of the swords drops behind each back.
pieces.lastBastion_cover = function(ctx: Fx.Ctx)
	local root = SgKit.root(ctx.target)
	if not root then
		return
	end
	local out = Fx.look(ctx)
	local parts = forge(0.62)
	local function put(t: number): boolean?
		if not root.Parent then
			return false
		end
		local u = math.clamp((t - 0.05) / DROP, 0, 1)
		local foot = SgKit.ground(root.Position) + out * 2
		hold(
			parts,
			CFrame.lookAt(foot, foot + out) * CFrame.Angles(math.rad(8), 0, 0),
			0.62,
			9 * (1 - u * u),
			if u <= 0 then 1 else math.clamp((t - OFF) / (GONE - OFF), 0, 1)
		)
		return nil
	end
	put(0)
	SgKit.over(GONE, function(_u: number, t: number): boolean?
		return put(t)
	end, function()
		for _, part in parts do
			Pool.release(part)
		end
	end)
	SgKit.after(0.05 + DROP, function()
		if root.Parent then
			local at = SgKit.ground(root.Position) + out * 2 + UP * 0.3
			Fx.dust(ctx, at, c.DUST, 10, 2, { dir = UP, spread = 75, speed = { 4, 10 } })
			Fx.sparks(ctx, at, c.SPARK, 10, 16, { size = { 1.4, 0.4 } })
		end
	end)
end

return { pieces = pieces }
