--!strict
-- Weave Rune's pieces (Data/SkillFx/weaveRune). The motion: the left hand reaches low across the body (0.09), sweeps over
-- the head and round on the left (0.27) and is stamped flat to the ground ahead at the hit (0.34).

local Workspace = game:GetService("Workspace")

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local CENTRE = V(-0.6, 0.7, -1.6) -- of the drawn circle, in the body's frame
local DRAWN = 2.5 -- its radius
local FROM, TO = 0.09, 0.285 -- when it is drawn

-- The weapon's element: the line's colours and what runs round the rim.
type Ink = { pale: Color3, body: Color3, deep: Color3, key: string, size: number, rise: number, rot: { number } }
local INK: { [string]: Ink } = {
	fire = {
		pale = c.SPARK,
		body = c.FIRE,
		deep = c.FIRE_DEEP,
		key = "fire",
		size = 1.7,
		rise = 5,
		rot = { -20, 20 },
	},
	ice = {
		pale = c.ICE_WHITE,
		body = c.ICE,
		deep = c.ICE_DEEP,
		key = "iceShard",
		size = 1.5,
		rise = 0.6,
		rot = { -30, 30 },
	},
	lightning = {
		pale = c.STORM_WHITE,
		body = c.STORM_VIOLET,
		deep = c.STORM_DEEP,
		key = "hitStar",
		size = 1.5,
		rise = 1,
		rot = { 0, 360 },
	},
	poison = {
		pale = c.VENOM,
		body = c.VENOM,
		deep = c.POISON_DEEP,
		key = "poisonBubble",
		size = 1.3,
		rise = 3,
		rot = { 0, 360 },
	},
	arcane = {
		pale = c.ARC_PALE,
		body = c.ARC_VIOLET,
		deep = c.ARC_DEEP,
		key = "spark",
		size = 1.2,
		rise = 5,
		rot = { 0, 0 },
	},
}

local function inkOf(ctx: Fx.Ctx): Ink
	local el = ctx.data.el
	return (if type(el) == "string" then INK[el] else nil) or INK.arcane
end

-- A point of the drawn circle at u (0..1): from the low right, over the top, round on the left.
local function onCircle(u: number): Vector3
	local a = math.rad(-50 + 360 * u)
	return CENTRE + V(math.cos(a) * DRAWN, math.sin(a) * DRAWN, 0)
end

pieces.weaveRune_draw = function(ctx: Fx.Ctx)
	local ink = inkOf(ctx)
	local body = Fx.body(ctx)
	local function world(u: number): Vector3?
		return if Fx.cut(ctx) then nil else body:PointToWorldSpace(onCircle(u))
	end
	SgKit.after(FROM, function()
		SgKit.ribbon(world, TO - FROM, ink.pale, {
			width = 0.5,
			life = 0.17,
			to = ink.body,
			white = 0.1,
			brightness = 1.3,
			emission = 0.8,
			beams = 3,
			simple = ctx.simple,
			emit = "spark",
			rate = 110,
			emitOpts = {
				speed = { 1, 4 },
				life = { 0.2, 0.4 },
				size = { 0.5, 0.1 },
				accel = V(0, -14, 0),
				simple = ctx.simple,
			},
		})
	end)
	-- closed: glowing threads wind up inside it
	SgKit.after(TO - 0.06, function()
		SgKit.standDisc(body:PointToWorldSpace(CENTRE), "swirl", DRAWN, ink.body, {
			normal = body.LookVector,
			seconds = math.max(0.05, ctx.seconds - TO + 0.06),
			alpha = 0,
			hold = 0.95,
			from = 0.6,
			grow = 0.7,
			roll = 9,
			live = function(): boolean
				return not Fx.cut(ctx)
			end,
		})
	end)
end

pieces.weaveRune_stamp = function(ctx: Fx.Ctx)
	local ink = inkOf(ctx)
	local g = SgKit.ground((Fx.body(ctx) * CFrame.new(-1.3, 0, -1.8)).Position)
	SgKit.disc(g, "swirl", 3.4, ink.body, {
		seconds = 0.7,
		from = 0.5,
		grow = 0.25,
		fadeIn = 0.01,
		alpha = 0,
		spin = 5,
		to = ink.deep,
	})
	-- the blow itself, at the palm
	local palm = SgKit.point(ctx.caster, "l") or g
	Fx.pop(ctx, palm + UP * 0.5, "glow", ink.pale, 4.5, 0.1, { emission = 0.8, zOffset = 3 })
	Fx.pop(ctx, g + UP * 0.8, "glow", ink.body, 6.5, 0.12, { emission = 0.6 })
	Fx.dust(ctx, CFrame.new(g + UP * 0.4), c.DUST, 12, 1.7, { spread = 75, speed = { 4, 9 } })
	Fx.ring(ctx, g + UP * 0.3, "spark", ink.pale, 14, 13, {
		life = { 0.15, 0.3 },
		size = { 0.7, 0.1 },
		parallel = true,
		squash = -0.5,
		to = ink.body,
	})
end

local function sizes(ctx: Fx.Ctx): (Vector3, number)
	return SgKit.ground(ctx.at or Vector3.zero), math.max(2, ctx.radius)
end

local FALL = 0.09 -- seconds the seal drops

-- Whether the rune itself (the server's object) still lies at `g`.
local function lies(g: Vector3): boolean
	local folder = Workspace:FindFirstChild("Vaelthorn_Runes")
	for _, model in if folder then folder:GetChildren() else {} do
		local anchor = model:FindFirstChild("Anchor")
		if anchor and anchor:IsA("BasePart") then
			local d = anchor.Position - g
			if V(d.X, 0, d.Z).Magnitude < 1.5 then
				return true
			end
		end
	end
	return false
end

local BREATH = 0.8 -- seconds between two breaths of the lying rune

pieces.weaveRune_press = function(ctx: Fx.Ctx)
	local ink = inkOf(ctx)
	local g, r = sizes(ctx)
	SgKit.after(FALL, function()
		Fx.pop(ctx, g + UP * 0.7, "glow", ink.pale, r * 1.9, 0.11, { emission = 0.7 })
		Fx.light(ctx, g + UP * 2, ctx.color, r * 2.8, 2.2, 0.5)
		-- the flash runs round the rim
		SgKit.disc(g, "ring", r, ink.pale, {
			seconds = 1,
			fadeIn = 0.01,
			alpha = 0,
			hold = 0.3,
			to = ink.deep,
			lift = 0.35,
			edge = true,
		})
	end)
	-- it breathes for as long as it lies there: a ring swelling from the middle to the rim
	local count = math.min(40, math.floor((math.max(1, ctx.seconds) - 1.6) / BREATH))
	local function breathe(n: number)
		if n > count or not lies(g) then
			return
		end
		SgKit.disc(g, "ring", r, ink.body, {
			seconds = BREATH * 0.95,
			from = 0.35,
			grow = 0.8,
			fadeIn = 0.25,
			alpha = 0.35,
			hold = 0.45,
			edge = true,
		})
		Fx.spray(ctx, g + UP * 0.3, "spark", ink.pale, 7, {
			shape = "cylinder",
			surface = true,
			area = V(r * 1.9, 0.1, r * 1.9),
			spread = 4,
			speed = { 3, 6 },
			life = { 0.5, 0.8 },
			size = { 1.1, 0.2 },
			to = ink.body,
			parallel = true,
			squash = -0.5,
		})
		SgKit.after(BREATH, function()
			breathe(n + 1)
		end)
	end
	SgKit.after(1.4, function()
		breathe(1)
	end)
end

pieces.weaveRune_seal = function(ctx: Fx.Ctx)
	local ink = inkOf(ctx)
	local g, r = sizes(ctx)
	-- it comes down flat, faster and faster, and stops dead on the ground
	local fallen = 0
	SgKit.over(FALL, function(u: number): boolean?
		fallen = u
		return nil
	end)
	SgKit.standDisc(
		function(): Vector3?
			return g + UP * (0.2 + 5 * (1 - fallen * fallen))
		end,
		"swirl",
		r,
		ink.body,
		{
			normal = UP,
			-- (the flash takes over its place, then the rune the server laid)
			seconds = FALL,
			hold = 1,
			from = 1.35,
			grow = 1,
			alpha = 0,
			roll = 14,
		}
	)
	SgKit.after(FALL, function()
		-- the weave: threads winding out of the middle to the rim, four one way over three the other
		local lists = {}
		for i = 0, 6 do
			local way = if i % 2 == 0 then 1 else -1
			local base = if way > 0 then i / 8 * math.pi * 2 else (i // 2 + 0.5) / 3 * math.pi * 2
			local list = {}
			for k = 0, 5 do
				local u = k / 5
				local a = base + way * math.rad(150) * u
				local out = r * (0.1 + 0.86 * u)
				list[k + 1] = V(math.cos(a) * out, 0.4 + (if way > 0 then 0.12 else 0), math.sin(a) * out)
			end
			lists[i + 1] = list
		end
		SgKit.shell(g, lists, ink.pale:Lerp(ink.body, 0.6), {
			width = 0.38,
			seconds = 1.15,
			grow = 0.16,
			step = 0.015,
			hold = 0.45,
			brightness = 1.25,
			emission = 0.6,
			simple = ctx.simple,
		})
	end)
end

pieces.weaveRune_wax = function(ctx: Fx.Ctx)
	local ink = inkOf(ctx)
	local g, r = sizes(ctx)
	SgKit.after(FALL, function()
		-- squeezed out from under the rim
		Fx.dust(ctx, CFrame.new(g + UP * 0.4), c.DUST:Lerp(ink.body, 0.25), 26, 2.4, {
			shape = "cylinder",
			surface = true,
			area = V(r * 1.9, 0.1, r * 1.9),
			spread = 40,
			speed = { 3, 8 },
		})
		-- the element runs round with the light
		local t = 0
		SgKit.over(0.24, function(_u: number, now: number): boolean?
			t = now
			return nil
		end)
		local n = 0
		Fx.stream(
			ctx,
			function(): CFrame?
				n += 1
				local a = t / 0.24 * math.pi / 2 + n % 4 * math.pi / 2
				return CFrame.new(g + V(math.cos(a) * r, 0.5, math.sin(a) * r))
			end,
			ink.key,
			ink.body,
			130,
			0.26,
			{
				colorSeq = Fx.cs(ink.pale, ink.body, ink.deep),
				area = V(0.8, 0.2, 0.8),
				spread = 14,
				speed = { ink.rise * 0.5, ink.rise },
				life = { 0.4, 0.8 },
				sizeSeq = ns(0, ink.size * 0.4, 0.25, ink.size, 1, ink.size * 0.2),
				alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
				rot = ink.rot,
				emission = if ink.key == "iceShard" then 0.25 else 0.55,
			}
		)
		-- eight tongues of the element leap up on the rim, one after another with the light
		for q = 0, 1 do
			local k = 0
			Fx.stream(
				ctx,
				function(): CFrame?
					k += 1
					local a = ((k * 3 % 8 + 0.5) / 8 + q / 16) * math.pi * 2
					return CFrame.new(g + V(math.cos(a) * r, 0.9, math.sin(a) * r))
				end,
				ink.key,
				ink.body,
				if q == 0 then 95 else 40,
				if q == 0 then 0.3 else 0.75,
				{
					colorSeq = Fx.cs(ink.pale, ink.body, ink.deep, 0.3),
					spread = 6,
					speed = { 2, 5 + ink.rise },
					drag = 2,
					life = { 0.28, 0.5 },
					sizeSeq = ns(0, ink.size * 0.8, 0.3, ink.size * (if q == 0 then 2.1 else 1.4), 1, ink.size * 0.3),
					alphaSeq = ns(0, 0.1, 0.6, 0.3, 1, 1),
					rot = ink.rot,
					emission = if ink.key == "iceShard" then 0.25 else 0.5,
				}
			)
		end
		-- the middle lights up last and breathes upward
		SgKit.after(0.16, function()
			Fx.spray(ctx, g + UP * 0.3, "spark", ink.pale, 16, {
				shape = "cylinder",
				area = V(r * 1.3, 0.1, r * 1.3),
				spread = 3,
				speed = { 4, 9 },
				life = { 0.5, 0.9 },
				size = { 0.8, 0.1 },
				to = ink.body,
				parallel = true,
				squash = -0.6,
				drag = 1.5,
			})
		end)
	end)
end

return { pieces = pieces }
