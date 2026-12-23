--!strict
-- Elemental Vortex's pieces (Data/SkillFx/elementalVortex). The motion: coiled to the left over bent knees (0.1), the left foot
-- pushes off (0.2), at the hit (0.3) the body opens with the weapon flung out level to the right and whirls on to the right
-- through a full turn (0.74). Seen from above everything turns the same way: right (a growing angle).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local SPEED = 6.5 -- rad/s
local OPEN = 0.4 -- seconds the whirl takes to reach its size
local LET_GO = 0.45 -- the end: the ribbons fly off
local TALL = 9
local WIND = math.rad(170) -- how far a ribbon winds from its foot to its top
local FLY = 7 -- studs a ribbon flies off along the tangent when it lets go
local EARLY = 0.07 -- before the hit the bands are already flung out, so that the hit's own frame is wide open

-- The whirl's clock, shared by the pieces of one cast (each builds its own from the same moment).
type Whirl = {
	seconds: number,
	open: () -> number, -- 0 -> 1 as it opens
	gone: () -> number, -- 0 -> 1 as it lets go
	angle: () -> number,
	at: (a: number, r: number, up: number) -> Vector3?,
	r: number,
}

-- The cast's school; its flames stay matter, not light: added to a blue sky they turn pink.
local function schoolOf(ctx: Fx.Ctx): Fx.School
	local m = table.clone(Fx.school(ctx))
	if m.el == "fire" then
		m.emission = 0.2
	end
	return m
end

local function whirlOf(ctx: Fx.Ctx): Whirl
	local feet = Fx.follow(ctx, "feet")
	local r = math.clamp(ctx.radius, 4, 14)
	local seconds = ctx.waves * (tonumber(ctx.skill.interval) or 0.4) + LET_GO - 0.1
	local look = Fx.look(ctx)
	-- the main ribbon leaves the weapon, flung out to the right
	local right = math.atan2(look.X, -look.Z)
	local t = 0
	SgKit.over(seconds, function(_u: number, now: number): boolean?
		t = now
		return nil
	end)
	return {
		seconds = seconds,
		r = r,
		open = function(): number
			local g = math.clamp((t + 0.2) / OPEN, 0, 1)
			return 1 - (1 - g) * (1 - g)
		end,
		gone = function(): number
			return math.clamp((t - seconds + LET_GO) / LET_GO, 0, 1)
		end,
		angle = function(): number
			-- (it stops turning as it lets go: what turned flies straight on)
			local turned = math.min(t, seconds - LET_GO + 0.05)
			return right + SPEED * turned + 3.5 * (1 - math.exp(-3 * turned))
		end,
		at = function(a: number, radius: number, up: number): Vector3?
			local f = feet()
			return if f then f.Position + V(math.cos(a) * radius, up, math.sin(a) * radius) else nil
		end,
	}
end

-- Ribbon `i` (0 = the main one) at u: 0 = its head out on the rim over the head, 1 = its foot by the feet.
local function ribbon(w: Whirl, i: number): (u: number) -> Vector3?
	return function(u: number): Vector3?
		local open, gone = w.open(), w.gone()
		local v = 1 - u
		local far = 1.3 + (w.r * (if i % 2 == 0 then 0.98 else 0.8) - 1.3) * v ^ 1.1
		local a = w.angle() + i * math.pi / 2 - WIND * u
		-- it breathes, every ribbon on its own beat
		local up = 0.4 + (TALL - (i % 2) * 2.5) * v * (0.9 + 0.1 * math.sin(w.angle() * 0.6 + i * 1.7))
		local p = w.at(a, far * (0.3 + 0.7 * open), up * (0.35 + 0.65 * open))
		if not p or gone <= 0 then
			return p
		end
		-- let go: on along the tangent and a little out, the head first, the foot dragged after it
		local fly = FLY * (1 - (1 - gone) ^ 2) * (0.45 + 0.55 * v)
		return p + V(-math.sin(a), 0, math.cos(a)) * fly + V(math.cos(a), 0, math.sin(a)) * fly * 0.45
	end
end

pieces.elementalVortex_wind = function(ctx: Fx.Ctx)
	local m = schoolOf(ctx)
	local feet = Fx.follow(ctx, "feet")
	local look = Fx.look(ctx)
	local left = math.atan2(-look.X, look.Z)
	local start = math.min(0.08, ctx.seconds * 0.3)
	SgKit.after(start, function()
		local seconds = ctx.seconds - start
		local t = 0
		-- (a little past the hit: the great ribbons take over from them)
		SgKit.over(seconds + 0.05, function(_u: number, now: number): boolean?
			t = now
			return nil
		end)
		for i = 0, 3 do
			local function band(u: number): Vector3?
				local f = feet()
				if not f then
					return nil
				end
				-- wound to the left against the turn, tighter and tighter
				local k = math.min(1, t / seconds)
				local a = left - i * math.pi / 2 - 2.4 * u - 2.6 * k
				local late = seconds - t - 0.02
				-- the spring lets go just before the hit
				local burst = math.clamp(1 - late / EARLY, 0, 1)
				local r = 3.4 - 1.5 * k - 0.6 * u + burst * (3.2 + 1.6 * u)
				return f.Position + V(math.cos(a) * r, 0.5 + 0.7 * i + 0.8 * u, math.sin(a) * r)
			end
			-- (its broad, frayed end leads: the path runs from there)
			SgKit.beam(Vector3.zero, Vector3.zero, "shadowBody", if i % 2 == 0 then m.body else m.pale, {
				width = 1.5,
				width1 = 0.3,
				seconds = seconds + 0.05,
				hold = 0.9,
				emission = if m.el == "fire" then 0.3 else 0.55,
				brightness = 1.2,
				path = {
					fn = function(u: number): Vector3?
						return band((1 - u) * math.clamp((t + 0.02) / 0.1, 0.1, 1))
					end,
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			})
		end
		Fx.gather(ctx, Fx.follow(ctx, "feet"), m.key, m.body, 5, 60, seconds - 0.05, {
			colorSeq = m.seq,
			life = { 0.16, 0.24 },
			size = { 0.6 * m.size, 1.5 * m.size },
			alpha = { 0.7, 0.1 },
			rot = m.rot,
			emission = m.emission,
		})
		SgKit.after(math.max(0, seconds - 0.03), function()
			local p = feet()
			if p then
				-- the element flashes in the very frame of the hit
				Fx.pop(ctx, p.Position + UP * 3, "rays", m.body:Lerp(m.pale, 0.35), 10, 0.12, { emission = 0.7 })
				Fx.pop(ctx, p.Position + UP * 3, "glow", m.body, 9, 0.14, { emission = 0.6 })
			end
		end)
		local under = feet()
		if under then
			Fx.dust(ctx, CFrame.new(under.Position + UP * 0.4), c.DUST, 14, 2.2, { spread = 70, speed = { 4, 8 } })
		end
	end)
end

pieces.elementalVortex_ribbons = function(ctx: Fx.Ctx)
	local m = schoolOf(ctx)
	local w = whirlOf(ctx)
	SgKit.disc(ctx.at or Vector3.zero, "swirl", w.r * 1.05, m.deep:Lerp(m.body, 0.4), {
		seconds = w.seconds - LET_GO + 0.05,
		from = 0.3,
		grow = 0.1,
		fadeIn = 0.05,
		alpha = 0.15,
		spin = -SPEED * 0.6,
		hold = 0.95,
		follow = Fx.point(ctx, "feet"),
	})
	-- as they let go, the pool runs out into a spiral past the rim and stays a moment
	SgKit.after(w.seconds - LET_GO, function()
		local p = w.at(0, 0, 0)
		if p then
			SgKit.disc(p, "swirl", w.r * 1.45, m.body, {
				seconds = 0.85,
				from = 0.55,
				grow = 0.35,
				fadeIn = 0.02,
				alpha = 0.05,
				spin = -SPEED * 0.35,
				hold = 0.4,
				to = m.deep,
			})
		end
	end)
	for i = 0, 3 do
		if ctx.simple and i > 1 then
			continue
		end
		-- a dark, torn body with a thin bright edge (the pair of textures drawn for it), broad and frayed at the head,
		-- narrow by the feet: the textures fray at the beam's near end, so the path runs from the head (u = 0)
		local line = ribbon(w, i)
		local wide = if i == 0 then 3.4 elseif i == 2 then 2.8 else 2.2
		local body = SgKit.beam(Vector3.zero, Vector3.zero, "shadowBody", m.body, {
			width = wide,
			width1 = wide * 0.35,
			seconds = w.seconds,
			hold = 0.92,
			alpha = 0.08,
			emission = if m.el == "fire" then 0.15 elseif i == 0 then 0.35 else 0.45,
			brightness = 1.05,
			segments = 24,
			path = { fn = line, u0 = 0, u1 = 1, grow = 0 },
		})
		local beam = if body then body:FindFirstChildWhichIsA("Beam", true) else nil
		if beam then
			beam.Color = Fx.cs(m.body, m.deep:Lerp(m.body, if i % 2 == 0 then 0.25 else 0.05), m.body, 0.55)
		end
		-- (the edge lights up once the bands of the wind-up are gone: never more than eight lines at a time)
		SgKit.after(0.06, function()
			SgKit.beam(Vector3.zero, Vector3.zero, "shadowRim", m.pale, {
				width = wide * 1.05,
				width1 = wide * 0.4,
				seconds = w.seconds - 0.06,
				hold = 0.92,
				alpha = 0,
				emission = if m.el == "fire" then 0.45 else 0.9,
				brightness = 1.4,
				segments = 24,
				path = { fn = line, u0 = 0, u1 = 1, grow = 0 },
			})
		end)
	end
end

pieces.elementalVortex_matter = function(ctx: Fx.Ctx)
	local m = schoolOf(ctx)
	local w = whirlOf(ctx)
	local pour = w.seconds - LET_GO
	local main, second = ribbon(w, 0), ribbon(w, 2)
	local t = 0
	SgKit.over(pour, function(_u: number, now: number): boolean?
		t = now
		return nil
	end)
	-- up and down the two brightest ribbons, never jumping
	local function runner(line: (u: number) -> Vector3?, phase: number): SgKit.Follow
		return function(): CFrame?
			local u = (t * 1.6 + phase) % 2
			local p = line(if u > 1 then 2 - u else u)
			return if p then CFrame.new(p) else nil
		end
	end
	for k, line in { main, second } do
		Fx.stream(ctx, runner(line, k * 0.7), m.key, m.body, 62, pour, {
			colorSeq = m.seq,
			area = V(1, 1, 1),
			speed = { 0.5, 3 },
			life = { 0.25, 0.5 },
			sizeSeq = ns(0, 0.6, 0.3, 2 * m.size, 1, 0.3),
			alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
			rot = m.rot,
			rotSpeed = { -120, 120 },
			accel = V(0, m.rise, 0),
			emission = m.emission,
		})
	end
	-- the rim
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = w.at(w.angle() * 1.25 + math.pi, w.r * w.open(), 1.2)
			return if p then CFrame.new(p) else nil
		end,
		m.key,
		m.body,
		54,
		pour,
		{
			colorSeq = m.seq,
			area = V(0.8, 1.6, 0.8),
			speed = { 1, 4 },
			life = { 0.3, 0.55 },
			sizeSeq = ns(0, 0.6, 0.3, 1.7 * m.size, 1, 0.2),
			alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
			rot = m.rot,
			emission = m.emission,
		}
	)
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = w.at(w.angle() * 0.8, w.r * 0.75 * w.open(), 0.6)
			return if p then CFrame.new(p) else nil
		end,
		"smoke",
		c.DUST,
		26,
		pour,
		{
			spread = 40,
			speed = { 2, 5 },
			life = { 0.5, 0.8 },
			sizeSeq = ns(0, 1.2, 1, 3.2),
			alphaSeq = ns(0, 0.5, 0.4, 0.6, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -60, 60 },
			emission = 0,
		}
	)
	-- it lets go
	SgKit.after(pour, function()
		local p = w.at(0, 0, 2.5)
		if not p then
			return
		end
		Fx.ring(ctx, p, m.key, m.body, 30, w.r * 3, {
			colorSeq = m.seq,
			spread = 16,
			life = { 0.35, 0.6 },
			sizeSeq = ns(0, 0.8, 0.3, 2.4 * m.size, 1, 0.3),
			alphaSeq = ns(0, 0.05, 0.6, 0.3, 1, 1),
			rot = m.rot,
			emission = m.emission,
		})
		Fx.ring(ctx, p, "spark", m.pale, 22, w.r * 4.5, {
			spread = 20,
			life = { 0.3, 0.5 },
			size = { 1.5, 0.3 },
			to = m.body,
			parallel = true,
			squash = -0.5,
		})
	end)
end

pieces.elementalVortex_lash = function(ctx: Fx.Ctx)
	local m = schoolOf(ctx)
	local g = SgKit.ground(ctx.at or Vector3.zero)
	local r = math.clamp(ctx.radius, 4, 14)
	-- quarter after quarter, the way it turns
	local look = Fx.look(ctx)
	local a = math.atan2(look.X, -look.Z) + ctx.wave * math.pi / 2
	local out = V(math.cos(a), 0, math.sin(a))
	local from = CFrame.lookAt(g + out * r * 0.45 + UP * 1.6, g + out * r + UP * 1.6)
	Fx.spray(ctx, from, m.key, m.body, 16, {
		colorSeq = m.seq,
		normal = Enum.NormalId.Front,
		yawSpread = 48,
		spread = 9,
		speed = { r * 1.8, r * 3 },
		drag = 3.5,
		life = { 0.24, 0.38 },
		sizeSeq = ns(0, 0.9 * m.size, 0.35, 2.6 * m.size, 1, 0.4),
		alphaSeq = ns(0, 0.05, 0.6, 0.3, 1, 1),
		rot = m.rot,
		emission = m.emission,
	})
	Fx.spray(ctx, from, "spark", m.pale, 9, {
		normal = Enum.NormalId.Front,
		yawSpread = 50,
		spread = 14,
		speed = { r * 3, r * 4.4 },
		life = { 0.2, 0.34 },
		size = { 1.5, 0.3 },
		to = m.body,
		parallel = true,
		squash = -0.5,
	})
	if ctx.wave == 1 then
		Fx.pop(ctx, g + UP * 3, "glow", m.pale, 7, 0.09, { emission = 0.6 })
	end
	if ctx.wave % 2 == 1 then
		Fx.light(ctx, g + out * r * 0.5 + UP * 3, ctx.color, r * 2.4, 1.6, 0.6)
	end
end

return { pieces = pieces }
