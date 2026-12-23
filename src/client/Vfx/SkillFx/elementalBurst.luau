--!strict
-- Elemental Burst's pieces (Data/SkillFx/elementalBurst). The motion: the weapon's head dips beside the left knee until 0.27,
-- the left palm over it, and a backhand from the low left dashes it forward and up to the right at the hit (0.38).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local rng = SgKit.rng
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local TONGUES = 7

-- What the splash is made of: the look of a lump of it (`key`, turned, how glowing) and its colours from birth to death.
type Matter = { key: string, pale: Color3, body: Color3, deep: Color3, emission: number, rot: { number }, size: number }
local MATTER: { [string]: Matter } = {
	fire = {
		key = "fire",
		pale = c.SPARK,
		body = c.FIRE,
		deep = c.FIRE_DEEP,
		emission = 0.55,
		rot = { 0, 360 },
		size = 1.25,
	},
	ice = {
		key = "iceShard",
		pale = c.ICE_WHITE,
		body = c.ICE,
		deep = c.ICE_DEEP,
		emission = 0.25,
		rot = { -50, 50 },
		size = 1,
	},
	lightning = {
		key = "hitStar",
		pale = c.STORM_WHITE,
		body = c.STORM_VIOLET,
		deep = c.STORM_DEEP,
		emission = 0.7,
		rot = { 0, 360 },
		size = 1.5,
	},
	poison = {
		key = "poisonBubble",
		pale = c.VENOM,
		body = c.VENOM,
		deep = c.POISON_DEEP,
		emission = 0.35,
		rot = { 0, 360 },
		size = 1.1,
	},
	arcane = {
		key = "glow",
		pale = c.ARC_PALE,
		body = c.ARC_VIOLET,
		deep = c.ARC_DEEP,
		emission = 0.6,
		rot = { 0, 360 },
		size = 0.8,
	},
}

local function matterOf(ctx: Fx.Ctx): (Matter, string)
	local el = ctx.data.el
	local school = if type(el) == "string" and MATTER[el] then el else "arcane"
	return MATTER[school], school
end

-- A flight gets only the skill's colour: the element it stands for.
local function matterOfColor(color: Color3): Matter
	if color.R > 0.9 and color.B < 0.5 then
		return MATTER.fire
	elseif color.G > color.R and color.G > color.B then
		return MATTER.poison
	elseif color.G > 0.8 then
		return MATTER.ice
	elseif color.G < 0.52 then
		return if color.R < 0.65 then MATTER.lightning else MATTER.arcane
	end
	return MATTER.arcane
end

local function tint(m: Matter): ColorSequence
	return Fx.cs(m.pale, m.body, m.deep, 0.35)
end

pieces.elementalBurst_scoop = function(ctx: Fx.Ctx)
	local m = matterOf(ctx)
	local tip, palm = Fx.follow(ctx, "tip"), Fx.follow(ctx, "l")
	local function pool(): CFrame?
		local a, b = tip(), palm()
		return if a and b then CFrame.new(a.Position:Lerp(b.Position, 0.45) - UP * 0.5) else nil
	end
	-- three measures of it, each larger, the last held until the blow
	for i, step in { { 0.06, 0.8 }, { 0.15, 1.3 }, { 0.24, 1.9 } } do
		local stop = if i < 3 then 0.09 else ctx.seconds - step[1] - 0.03
		SgKit.after(step[1], function()
			Fx.stream(ctx, pool, m.key, m.body, 70, stop, {
				colorSeq = tint(m),
				area = V(step[2] * 0.7, step[2] * 0.3, step[2] * 0.7),
				speed = { 0, 0.8 },
				life = { 0.12, 0.2 },
				size = { step[2] * m.size, step[2] * m.size * 0.5 },
				alpha = { 0.1, 0.9 },
				rot = m.rot,
				rotSpeed = { -200, 200 },
				locked = true,
				emission = m.emission,
			})
		end)
	end
	-- it is drawn up out of the ground
	SgKit.after(0.08, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local at = pool()
				return if at then CFrame.new(SgKit.ground(at.Position) + UP * 0.2) else nil
			end,
			"spark",
			m.pale,
			46,
			ctx.seconds - 0.14,
			{
				area = V(3, 0.1, 3),
				spread = 10,
				speed = { 5, 9 },
				life = { 0.16, 0.26 },
				size = { 0.5, 0.1 },
				parallel = true,
				squash = -0.5,
			}
		)
	end)
end

pieces.elementalBurst_slosh = function(ctx: Fx.Ctx)
	local m = matterOf(ctx)
	local body = Fx.body(ctx)
	SgKit.strikePath(body, { V(-2.8, -2, 0.2), V(-1.7, -1, -2.6), V(0.6, 1, -3.6), V(2.6, 3.4, -2.2) }, 0.16, {
		body = m.body,
		tail = m.deep,
		edge = m.pale,
		edgeTail = m.body,
		width = 2.2,
		edgeWidth = 0.45,
		life = 0.24,
		alpha = 0.2,
		pre = 0.05,
		beams = 1,
		grow = { 0.7, 1.35, 0.25 },
		simple = ctx.simple,
	})
	local from = (body * CFrame.new(-0.6, 0, -2.6)).Position
	Fx.spray(ctx, from, m.key, m.body, 16, {
		colorSeq = tint(m),
		dir = Fx.look(ctx) + UP * 0.7 + body.RightVector * 0.25,
		area = V(2, 1, 1),
		spread = 24,
		speed = { 12, 24 },
		life = { 0.25, 0.45 },
		sizeSeq = ns(0, 1.1 * m.size, 0.4, 0.8 * m.size, 1, 0.1),
		alphaSeq = ns(0, 0.1, 0.7, 0.3, 1, 1),
		rot = m.rot,
		accel = V(0, -42, 0),
		emission = m.emission,
	})
	Fx.pop(ctx, from, "glow", m.pale, 3, 0.07)
	Fx.light(ctx, from, ctx.color, 12, 1.7, 0.2)
end

flights.elementalBurst_flight = SgKit.flight(function(a: Vector3, b: Vector3)
	return SgKit.arc(a, b, math.min(1.6, (b - a).Magnitude * 0.08))
end, {
	ride = function(at: SgKit.Follow, seconds: number, color: Color3, _size: number, simple: boolean)
		local m = matterOfColor(color)
		SgKit.stream(at, m.key, m.body, 80, seconds, {
			colorSeq = tint(m),
			area = V(1.1, 0.8, 1.1),
			speed = { 0, 1 },
			life = { 0.1, 0.16 },
			size = { 1.9 * m.size, 1.2 * m.size },
			alpha = { 0.05, 0.8 },
			rot = { 0, 360 },
			locked = true,
			emission = m.emission,
			simple = simple,
		})
		-- the ragged tail hanging behind the lump
		SgKit.stream(at, m.key, m.deep, 80, seconds, {
			colorSeq = Fx.cs(m.body, m.body, m.deep),
			area = V(1, 0.6, 1),
			speed = { 0.5, 2.5 },
			life = { 0.18, 0.3 },
			size = { 1.3 * m.size, 0.1 },
			alpha = { 0.2, 1 },
			rot = { 0, 360 },
			accel = V(0, -18, 0),
			emission = m.emission,
			simple = simple,
		})
		if simple then
			return
		end
		-- three drops of it running along, one emitter jumping between them
		local i = 0
		SgKit.stream(
			function(): CFrame?
				local f = at()
				if not f then
					return nil
				end
				i += 1
				local a = i % 3 / 3 * math.pi * 2 + i * 0.05
				return f * CFrame.new(math.cos(a) * 1.5, math.sin(a) * 1.1, 0.5)
			end,
			"glow",
			m.pale,
			60,
			seconds,
			{
				speed = { 0, 0.4 },
				life = { 0.08, 0.12 },
				size = { 1, 0.3 },
				alpha = { 0.05, 0.8 },
				to = m.body,
				emission = 0.8,
			}
		)
	end,
})

local function sizes(ctx: Fx.Ctx): (Vector3, number)
	return SgKit.ground(ctx.at or Vector3.zero), math.clamp(ctx.radius, 3.5, 12)
end

pieces.elementalBurst_slap = function(ctx: Fx.Ctx)
	local m = matterOf(ctx)
	local g, r = sizes(ctx)
	Fx.pop(ctx, g + UP * 0.8, "rays", m.pale, r * 1.1, 0.07)
	Fx.light(ctx, g + UP * 2.5, ctx.color, r * 2.4, 2, 0.35)
end

-- Tongue `i` of the crown: its bearing and its height; the ones on the far side (where the splash was going) stand higher.
local function tongueOf(ctx: Fx.Ctx, r: number, i: number): (Vector3, number)
	local look = Fx.look(ctx)
	local a = math.atan2(look.Z, look.X) + (i - 0.5) / TONGUES * math.pi * 2
	local out = V(math.cos(a), 0, math.sin(a))
	return out, r * (0.72 + 0.26 * out:Dot(look)) * (if i % 2 == 0 then 0.86 else 1.05)
end

-- A tongue of liquid: a wide root, a thin curling tip; it leaps from the root and drains from the root.
local function tongue(
	g: Vector3,
	out: Vector3,
	r: number,
	h: number,
	m: Matter,
	frozen: boolean,
	ragged: boolean
): (u: number) -> Vector3
	local line = if frozen
		then SgKit.curve({ g + out * r * 0.45, g + out * r * 0.72 + UP * h * 0.55, g + out * r * 0.98 + UP * h * 1.1 })
		else SgKit.curve({
			g + out * r * 0.4,
			g + out * r * 0.66 + UP * h * 0.62,
			g + out * r * 0.95 + UP * h,
			g + out * r * 1.2 + UP * h * 0.72,
		})
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if frozen then m.body else m.pale, {
		core = true,
		width = r * (if frozen then 0.3 elseif ragged then 0.2 else 0.34),
		width1 = 0.08,
		seconds = if frozen then 0.75 elseif ragged then 0.36 else 0.5,
		hold = 0.6,
		alpha = if frozen then 0.18 elseif ragged then 0.35 else 0.12,
		emission = if frozen then 0.3 else 0.5,
		brightness = 1.1,
		to = m.deep,
		trail = if frozen then nil else 0.42,
		path = { fn = line, u0 = 0, u1 = 1, grow = if frozen then 0.07 else 0.13 },
	})
	return line
end

-- Lightning does not splash, it forks: a kinked prong of the crown, never the same twice.
local function fork(g: Vector3, out: Vector3, r: number, h: number, m: Matter)
	local side = out:Cross(UP)
	local kink = rng:NextNumber(0.26, 0.4) * (if rng:NextNumber() < 0.5 then -1 else 1)
	local root = g + out * r * 0.12 + UP * 0.2
	local knee = g + out * r * rng:NextNumber(0.5, 0.65) + side * r * kink + UP * h * rng:NextNumber(0.45, 0.65)
	local tip = g + out * r * rng:NextNumber(0.95, 1.15) - side * r * kink * 0.5 + UP * h * rng:NextNumber(1.1, 1.4)
	for i, piece in { { root, knee }, { knee, tip } } do
		SgKit.beam(piece[1], piece[2], "trailSoft", if i == 1 then m.body else m.deep:Lerp(m.body, 0.5), {
			core = true,
			width = if i == 1 then 0.62 else 0.42,
			width1 = if i == 1 then 0.42 else 0.06,
			seconds = 0.13,
			hold = 0.7,
			brightness = 1.4,
			emission = 0.75,
		})
	end
end

pieces.elementalBurst_crown = function(ctx: Fx.Ctx)
	local m, school = matterOf(ctx)
	local g, r = sizes(ctx)
	if school == "lightning" then
		-- 0.06 s of dark between the strikes, the second brighter
		for k = 0, 2 do
			SgKit.after(k * 0.14, function()
				local n = if ctx.simple then 2 else 4 - k // 2
				for i = 1, n do
					local out, h = tongueOf(ctx, r, ((i - 1) * TONGUES // n + k) % TONGUES + 1)
					fork(g, out, r, h, m)
				end
			end)
		end
	else
		local lines = {}
		for i = 1, TONGUES do
			if ctx.simple and i % 2 == 0 then
				continue
			end
			local out, h = tongueOf(ctx, r, i)
			table.insert(lines, tongue(g, out, r, h, m, school == "ice", school == "fire"))
		end
		if school == "fire" then
			-- fire has no smooth edge: flames run up every tongue and tear off it
			local t, n = 0, 0
			SgKit.over(0.34, function(_u: number, now: number): boolean?
				t = now
				return nil
			end)
			for k = 1, 2 do
				Fx.stream(
					ctx,
					function(): CFrame?
						n += 1
						local u = math.clamp(t / 0.13, 0.1, 1) * SgKit.rng:NextNumber(0.1, 1)
						return CFrame.new(lines[n * 3 % #lines + 1](u))
					end,
					"fire",
					m.body,
					if k == 1 then 190 else 120,
					if k == 1 then 0.16 else 0.34,
					{
						colorSeq = Fx.cs(m.pale, m.body, m.deep, 0.3),
						spread = 14,
						speed = { 2, 7 },
						life = { 0.2, 0.42 },
						sizeSeq = ns(0, r * 0.26, 0.3, r * 0.42, 1, r * 0.1),
						alphaSeq = ns(0, 0.1, 0.6, 0.35, 1, 1),
						rot = { -30, 30 },
						rotSpeed = { -80, 80 },
						emission = 0.5,
					}
				)
			end
		end
	end
	local frozen = school == "ice"
	-- the crown's body between the tongues, thrown up and out and falling over the edge (ice stops in mid-air)
	Fx.ring(ctx, g + UP * 0.5, m.key, m.body, 26, r * 2, {
		colorSeq = tint(m),
		spread = 26,
		speed = if frozen then { r * 7, r * 9 } else { r * 1.7, r * 2.4 },
		drag = if frozen then 11 else 2,
		accel = if frozen then Vector3.zero else V(0, if school == "fire" then 7 else -14, 0),
		life = if frozen then { 0.6, 0.85 } else { 0.35, 0.6 },
		sizeSeq = ns(0, r * 0.14 * m.size, 0.3, r * 0.34 * m.size, 1, r * 0.08),
		alphaSeq = ns(0, 0.1, 0.65, 0.3, 1, 1),
		rot = m.rot,
		emission = m.emission,
	})
	Fx.spray(ctx, g + UP * 0.6, "spark", m.pale, 22, {
		shape = "cylinder",
		surface = true,
		area = V(r, 0.2, r),
		spread = 34,
		speed = { r * 2.6, r * 4.4 },
		life = { 0.35, 0.6 },
		size = { 0.6, 0.15 },
		to = m.body,
		parallel = true,
		squash = -0.4,
		accel = V(0, -44, 0),
	})
end

pieces.elementalBurst_puddle = function(ctx: Fx.Ctx)
	local m, school = matterOf(ctx)
	local g, r = sizes(ctx)
	SgKit.disc(
		g,
		if school == "fire" or school == "lightning" then "cracks" else "dustRing",
		r,
		m.deep:Lerp(m.body, 0.4),
		{
			seconds = 1.1,
			from = 0.45,
			grow = 0.12,
			fadeIn = 0.02,
			alpha = 0.2,
		}
	)
	SgKit.after(0.22, function()
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.35), if school == "ice" then "smoke" else m.key, m.body, 26, 0.6, {
			colorSeq = if school == "ice" then nil else Fx.cs(m.body, m.body, m.deep),
			area = V(r * 1.3, 0.1, r * 1.3),
			speed = { 0.5, 2.5 },
			spread = 12,
			life = { 0.3, 0.55 },
			size = { r * 0.17 * m.size, r * 0.05 },
			alpha = { 0.25, 1 },
			rot = { -20, 20 },
			emission = m.emission,
		})
	end)
end

return { pieces = pieces, flights = flights }
