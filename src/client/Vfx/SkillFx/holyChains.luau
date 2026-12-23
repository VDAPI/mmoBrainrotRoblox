--!strict
-- Chains of Light's pieces (Data/SkillFx/holyChains). The motion is a harpoon: the left fist behind the shoulder at 0.165,
-- thrown at the target's feet at 0.25 (hit), yanked to the hip at 0.42, a second, deeper pull at 0.58. One heavy chain
-- from the fist, short ones out of the ground up to the shoulders, and a hoop of links that the pulls draw tight.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

-- Seconds since the call (up to `seconds`), read every frame.
local function timer(seconds: number): () -> number
	local now = 0
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	return function(): number
		return now
	end
end

local FLY = 0.05 -- the chain is there
local YANK = 0.17 -- the first pull
local SNAP = 0.23 -- the second: the long chain comes apart
local LINK = 1.55 -- a link's length
local BROAD = 1 -- how wide it is
local THICK = 0.3 -- the bar it is forged of
local ANCHOR = 5.5 -- studs from the enemy the short ones are pegged at
local PEGS = { 205, 335, 90 } -- degrees round it (from the thrower's right, against the clock); the last after the break
local WAIST = 2.6
local WIDE, TIGHT = 2.4, 1.6 -- the hoop's radius before and after the second pull
local OLD = Color3.fromHex("#8A6420") -- the dark gold of the links
local EDGE = Color3.fromHex("#C9962F") -- the light on their edge

-- One forged link along its frame's -Z, LINK long and BROAD wide: two sides and four slanted ends of a bar THICK thick.
local BARS: { { from: Vector3, to: Vector3 } }
do
	local x, z, near = (BROAD - THICK) / 2, (LINK - THICK) / 2, LINK * 0.17
	BARS = {
		{ from = V(-x, 0, -near), to = V(-x, 0, near) },
		{ from = V(x, 0, -near), to = V(x, 0, near) },
		{ from = V(-x, 0, -near), to = V(0, 0, -z) },
		{ from = V(x, 0, -near), to = V(0, 0, -z) },
		{ from = V(-x, 0, near), to = V(0, 0, z) },
		{ from = V(x, 0, near), to = V(0, 0, z) },
	}
end
-- on low graphics a link is its two sides only, the whole length (a third of the parts)
local PLAIN: { { from: Vector3, to: Vector3 } } = {
	{ from = V(-(BROAD - THICK) / 2, 0, -LINK * 0.36), to = V(-(BROAD - THICK) / 2, 0, LINK * 0.36) },
	{ from = V((BROAD - THICK) / 2, 0, -LINK * 0.36), to = V((BROAD - THICK) / 2, 0, LINK * 0.36) },
}

-- `n` links; `place(k)` is the frame of the k-th (nil hides it) every frame, for `seconds`, fading over the last 0.3.
-- What has not moved is not set again: a held chain costs nothing.
local function forge(n: number, seconds: number, fade: boolean, place: (k: number, t: number) -> CFrame?)
	local parts: { { BasePart } } = {}
	local last: { Vector3 } = {}
	local bars: { { from: Vector3, to: Vector3 } } = if SgKit.low() then PLAIN else BARS
	for k = 1, n do
		local link = {}
		for i, bar in bars do
			local size = V(THICK, THICK, (bar.to - bar.from).Magnitude + THICK * 0.55)
			-- (the slanted ends catch the light: a bright edge on the dark gold)
			local p = Pool.part("Block", if i > 2 then EDGE else OLD, size, Enum.Material.SmoothPlastic, 1)
			Pool.later(p, seconds)
			link[i] = p
		end
		parts[k] = link
		last[k] = V(1e6, 0, 0)
	end
	local shown = -1
	SgKit.over(seconds - 0.02, function(_u: number, t: number): boolean?
		local clear = if fade then math.floor(math.clamp(1 - (seconds - t) / 0.3, 0, 1) * 10) / 10 else 0
		local changed = clear ~= shown
		shown = clear
		for k, link in parts do
			local f = place(k, t)
			local mark = if f then f.Position + f.LookVector * 0.5 else V(1e6, 0, 0)
			local moved = (mark - last[k]).Magnitude > 0.02
			last[k] = mark
			if moved or changed then
				for i, p in link do
					p.Transparency = if f then clear else 1
					if f and moved then
						local bar = bars[i]
						local mid = (bar.from + bar.to) / 2
						p.CFrame = f * CFrame.lookAt(mid, bar.to, UP)
					end
				end
			end
		end
		return nil
	end)
end

-- The chain's light: a soft band round the dark links.
local function shine(fn: (u: number) -> Vector3?, width: number, seconds: number, hold: number)
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.HOLY, {
		core = true,
		width = width,
		seconds = seconds,
		hold = hold,
		alpha = 0.8,
		ends = 0.12,
		emission = 0.6,
		path = { fn = fn, u0 = 0, u1 = 1, grow = 0 },
	})
end

-- A chain along a -> b, every second link turned on its edge. Drawn from `a`: thrown, it is over half the way at once.
local function links(
	ends: () -> (Vector3?, Vector3?),
	n: number,
	seconds: number,
	o: { sag: number, throw: number, fade: boolean }
)
	local now = timer(seconds)
	local function along(v: number): Vector3?
		local a, b = ends()
		return if a and b then a:Lerp(b, v) - UP * o.sag * 4 * v * (1 - v) else nil
	end
	local function reach(): number
		return if o.throw > 0 then math.clamp(0.7 + 0.3 * now() / o.throw, 0, 1) else 1
	end
	forge(n, seconds, o.fade, function(k: number): CFrame?
		local v = (k - 0.5) / n * reach()
		local p, q = along(v - 0.02), along(v + 0.02)
		if not p or not q or (q - p).Magnitude < 1e-3 then
			return nil
		end
		return CFrame.lookAt((p + q) / 2, q) * CFrame.Angles(0, 0, if k % 2 == 0 then math.pi / 2 else 0.35)
	end)
	shine(function(u: number): Vector3?
		return along(u * reach())
	end, BROAD * 1.5, seconds, 0.7)
end

-- How long the skill holds it (breakpoints lengthen it).
local function heldFor(ctx: Fx.Ctx): number
	local effects = if ctx.skill then ctx.skill.effects else nil
	for _, effect in (effects or {}) :: { any } do
		if effect.kind == "root" then
			local d = effect.duration
			return math.clamp(tonumber(if type(d) == "table" then d[1] else d) or 2, 0.8, 5)
		end
	end
	return 2
end

-- One chain from a peg in the ground to a shoulder of the enemy, dust where it breaks out.
local function anchor(ctx: Fx.Ctx, g: Vector3, deg: number, seconds: number)
	local feet = SgKit.follow(ctx.target, "feet")
	local last = g
	local a = math.rad(deg)
	local right = Fx.look(ctx):Cross(UP)
	local out = right * math.cos(a) + right:Cross(UP) * -math.sin(a)
	local peg = SgKit.ground(g + out * ANCHOR) - UP * 0.25
	links(function(): (Vector3?, Vector3?)
		local f = feet()
		if f then
			last = f.Position
		end
		return peg, last + out * 0.9 + UP * (WAIST + 1.9)
	end, 5, seconds, { sag = 0, throw = 0.05, fade = true })
	Fx.dust(ctx, peg + UP * 0.6, c.DUST, 6, 2, { dir = UP, spread = 60, speed = { 4, 10 } })
end

pieces.holyChains_link = function(ctx: Fx.Ctx)
	local fist = Fx.point(ctx, "l")
	local live = math.max(0.05, ctx.seconds - 0.02)
	-- one great link grows over the fist, turning, light drawn into it
	SgKit.standDisc(fist, "ring", 1.6, c.HOLY_PALE, {
		seconds = live,
		from = 0.15,
		grow = 0.9,
		alpha = 0,
		hold = 1,
		aspect = 0.62,
		roll = 9,
	})
	Fx.stream(ctx, Fx.follow(ctx, "l"), "glow", c.HOLY, 50, live, {
		speed = { 0, 0.3 },
		life = { 0.1, 0.14 },
		size = { 2.6, 1.2 },
		alpha = { 0.4, 1 },
		locked = true,
		emission = 0.6,
	})
	Fx.gather(ctx, Fx.follow(ctx, "l"), "spark", c.HOLY_PALE, 3.6, 70, live * 0.8, {
		life = { 0.12, 0.18 },
		size = { 1.4, 0.5 },
		squash = -0.4,
		parallel = true,
	})
end

pieces.holyChains_throw = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local fist = SgKit.follow(ctx.caster, "l")
	local feet = SgKit.follow(ctx.target, "feet")
	local now = timer(SNAP + 0.1)
	local last = SgKit.ground(at)
	local function ends(): (Vector3?, Vector3?)
		local a, b = fist(), feet()
		if b then
			last = b.Position
		end
		return if a then a.Position else nil, last + UP * (0.5 + 2.2 * math.clamp((now() - YANK + 0.05) / 0.06, 0, 1))
	end
	-- slack until the yank, then taut
	local a, b = ends()
	local n = math.clamp(math.ceil((if a and b then (b - a).Magnitude else 8) / (LINK * 0.8)), 4, 9)
	links(ends, n, YANK, { sag = 0.8, throw = FLY, fade = false })
	SgKit.after(YANK, function()
		links(ends, n, SNAP - YANK, { sag = 0, throw = 0, fade = false })
	end)
	-- a flash runs along it with each pull
	for _, t in { YANK } do
		SgKit.after(t, function()
			local a, b = ends()
			if a and b then
				local from, to = a, b
				local u = timer(0.08)
				Fx.stream(
					ctx,
					function(): CFrame?
						return CFrame.new(from:Lerp(to, math.min(1, u() / 0.07)))
					end,
					"glow",
					c.HOLY_CREAM,
					120,
					0.08,
					{ speed = { 0, 0 }, life = { 0.08, 0.12 }, size = { 2.4, 0.8 }, emission = 0.7 }
				)
			end
		end)
	end
	-- in its place the last chain comes out of the ground behind him
	if not ctx.simple then
		SgKit.after(SNAP + 0.02, function()
			anchor(ctx, SgKit.ground(at), PEGS[3], math.max(0.3, heldFor(ctx) - SNAP - 0.02))
		end)
	end
	-- it breaks: links drop to the ground
	SgKit.after(SNAP, function()
		local a, b = ends()
		if not a or not b then
			return
		end
		Fx.spray(ctx, CFrame.lookAt(a:Lerp(b, 0.5), b), "ring", c.HOLY, 8, {
			area = V(0.4, 0.4, (b - a).Magnitude * 0.9),
			speed = { 1, 5 },
			life = { 0.5, 0.8 },
			size = { 1.35, 1.1 },
			squash = 0.35,
			alphaSeq = ns(0, 0, 0.6, 0.2, 1, 1),
			accel = V(0, -26, 0),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.6,
		})
	end)
end

pieces.holyChains_seize = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local held = heldFor(ctx)
	local whole = math.max(0.4, held - FLY)
	local g = SgKit.ground(at)
	local feet = SgKit.follow(ctx.target, "feet")
	SgKit.after(FLY, function()
		local last = g
		local function waist(): Vector3
			local f = feet()
			if f then
				last = f.Position
			end
			return last + UP * WAIST
		end
		local now = timer(whole)
		-- the hoop: links in a ring round it, drawn tight by the second pull
		local axis = V(0.16, 1, 0.22).Unit
		local x = axis:Cross(V(0, 0, 1)).Unit
		local z = axis:Cross(x)
		local function hoop(a: number): Vector3
			local t = now() + FLY
			local first = math.clamp((t - YANK) / 0.04, 0, 1) * 0.25
			local second = math.clamp((t - SNAP) / 0.05, 0, 1)
			local r = (WIDE + 0.5 * math.clamp(1 - now() / 0.06, 0, 1) - first) * (1 - second) + TIGHT * second
			return waist() + (x * math.cos(a) + z * math.sin(a)) * r
		end
		local n = 7
		forge(n, whole, true, function(k: number): CFrame?
			local a = (k - 0.5) / n * math.pi * 2
			local p = hoop(a)
			return CFrame.lookAt(p, p + hoop(a + 0.1) - hoop(a - 0.1), axis)
				* CFrame.Angles(0, 0, if k % 2 == 0 then math.pi / 2 else 0.2)
		end)
		for half = 0, 1 do
			shine(function(u: number): Vector3
				return hoop((half + u) * math.pi)
			end, 1.3, whole, 0.7)
		end
		-- two chains out of the ground to the shoulders (the third takes the thrown one's place, holyChains_throw)
		for i = 1, 2 do
			anchor(ctx, g, PEGS[i], whole)
		end
		SgKit.disc(g, "cracks", ANCHOR * 1.25, c.HOLY, {
			seconds = whole,
			from = 0.3,
			grow = 0.06,
			fadeIn = 0.02,
			alpha = 0.1,
			hold = 0.5,
			lift = 0.12,
		})
		Fx.stream(
			ctx,
			function(): CFrame?
				local a = SgKit.rng:NextNumber(0, math.pi * 2)
				return CFrame.new(waist() + V(math.cos(a), 0, math.sin(a)) * 2.3)
			end,
			"spark",
			c.HOLY_PALE,
			16,
			whole * 0.8,
			{ speed = { 0.5, 2 }, life = { 0.5, 0.8 }, size = { 1, 0.1 }, accel = V(0, -8, 0) }
		)
	end)
end

pieces.holyChains_bite = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.after(FLY, function()
		Fx.light(ctx, g + UP * 3, c.HOLY_PALE, 18, 2, 0.4)
		-- the pegs burst out of the ground
		Fx.ring(ctx, g + UP * 0.6, "debris", c.ROCK, 12, 16, {
			spread = 30,
			life = { 0.5, 0.8 },
			size = { 0.9, 0.5 },
			accel = V(0, -30, 0),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0,
		})
		Fx.ring(ctx, g + UP * 0.6, "smoke", c.DUST, 18, 20, {
			life = { 0.45, 0.8 },
			sizeSeq = ns(0, 1, 0.4, 2.4, 1, 3),
			alphaSeq = ns(0, 0.3, 0.4, 0.5, 1, 1),
			drag = 4.5,
			rot = { 0, 360 },
			emission = 0,
		})
	end)
	-- both pulls bite: links burst off the hoop and drop, sparks at the second
	for i, t in { YANK, SNAP } do
		SgKit.after(t, function()
			local p = if ctx.target then SgKit.centre(ctx.target) else at
			Fx.spray(ctx, p, "ring", c.HOLY_PALE, i * 3, {
				shape = "cylinder",
				surface = true,
				area = V(3.6, 0.5, 3.6),
				spread = 40,
				speed = { 8, 15 },
				drag = 1.5,
				life = { 0.5, 0.8 },
				size = { 1.15, 0.9 },
				squash = 0.35,
				alphaSeq = ns(0, 0, 0.65, 0.1, 1, 1),
				to = c.HOLY,
				accel = V(0, -38, 0),
				rot = { 0, 360 },
				rotSpeed = { -500, 500 },
				emission = 0.5,
			})
			if i == 2 then
				Fx.pop(ctx, p, "glow", c.HOLY, 6, 0.1, { emission = 0.6 })
				Fx.spray(ctx, p, "spark", c.HOLY_PALE, 16, {
					speed = { 16, 34 },
					drag = 3,
					life = { 0.3, 0.5 },
					sizeSeq = ns(0, 1.2, 0.3, 2.6, 1, 0.4),
					squash = -0.45,
					accel = V(0, -30, 0),
					parallel = true,
				})
			end
		end)
	end
end

return { pieces = pieces }
