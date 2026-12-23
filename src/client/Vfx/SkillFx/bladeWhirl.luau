--!strict
-- Blade Whirl's pieces (Data/SkillFx/bladeWhirl). The motion: the blade is drawn back low on the right until 0.09, is
-- straight ahead at every wave (0.18 / 0.38 / 0.58), one turn to the left between them, and brakes on the left 0.1 s after
-- the last. The comet is one spiral over all the turns: from the blade's reach to the edge of the circle.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local BLADE = 4.8 -- studs the blade reaches
local HEIGHT = 0.6 -- of the blade over the root
local BRAKE = 150 -- degrees the comet still runs after the last wave

-- The waves of each caster's last cast: only the cast event carries them with the breakpoints counted in (`w`).
local castWaves: { [Model]: number? } = setmetatable({}, { __mode = "k" }) :: any

local function wavesOf(ctx: Fx.Ctx): number
	local known = ctx.caster and castWaves[ctx.caster]
	return math.max(1, known or tonumber(ctx.skill and ctx.skill.hits) or 3)
end

-- How far along the cast this wave is (0 the first .. 1 the last), and whether it is the last.
local function progress(ctx: Fx.Ctx): (number, boolean)
	local waves = wavesOf(ctx)
	return if waves > 1 then math.clamp((ctx.wave - 1) / (waves - 1), 0, 1) else 1, ctx.wave >= waves
end

-- The spiral's radius that far along; its head stays half a band inside the true edge.
local function reach(ctx: Fx.Ctx, share: number): number
	local edge = math.max(BLADE, ctx.radius - 0.9)
	return BLADE + (edge - BLADE) * math.min(1, share)
end

-- A place round the (walking) Warrior: `deg` to the left of the blow, `r` studs out.
local function round(ctx: Fx.Ctx): (deg: number, r: number, up: number) -> Vector3?
	local turn = Fx.body(ctx).Rotation
	local chest = SgKit.follow(ctx.caster, "root")
	return function(deg: number, r: number, up: number): Vector3?
		local at = chest()
		return if at then at.Position + UP * (up - 0.6) + turn:VectorToWorldSpace(Fx.polar(deg, r)) else nil
	end
end

type Steel = { width: number, edge: number, life: number, beams: number, heat: number }

local function comet(ctx: Fx.Ctx, path: (u: number) -> Vector3?, seconds: number, o: Steel)
	SgKit.ribbon(path, seconds, c.STEEL_DEEP:Lerp(c.STEEL, 0.2 + 0.3 * o.heat), {
		width = o.width,
		life = o.life,
		to = c.STEEL_DARK,
		emission = 0.45,
		white = 0.1,
		brightness = 1.1,
		beams = o.beams,
		head = 0.2,
		band = 0.25,
		simple = ctx.simple,
	})
	SgKit.ribbon(path, seconds, c.STEEL:Lerp(c.SPARK, o.heat * 0.8), {
		width = o.edge,
		life = o.life * 0.8,
		to = c.STEEL_DEEP:Lerp(c.SPARK, o.heat),
		white = 0.2,
		brightness = 1.2,
		beams = o.beams,
		coreOnly = true,
		head = 0.2,
		simple = ctx.simple,
	})
end

pieces.bladeWhirl_windup = function(ctx: Fx.Ctx)
	local caster = ctx.caster
	if caster then
		castWaves[caster] = tonumber(ctx.data.w)
	end
	local place = round(ctx)
	Fx.beat(ctx, 0.1, function()
		comet(ctx, function(u: number): Vector3?
			if Fx.cut(ctx) then
				return nil
			end
			return place(-105 * (1 - u), BLADE, HEIGHT - 0.9 * (1 - u))
		end, 0.1, { width = 1, edge = 0.4, life = 0.14, beams = 1, heat = 0 })
		Fx.dust(ctx, SgKit.ground(Fx.body(ctx) * V(0.8, 0, 0.6)) + UP * 0.4, c.DUST, 6, 1.3, {
			dir = Fx.body(ctx).RightVector,
			spread = 40,
			life = { 0.3, 0.5 },
		})
	end)
end

pieces.bladeWhirl_glint = function(ctx: Fx.Ctx)
	local share = progress(ctx)
	local at = round(ctx)(0, reach(ctx, share), HEIGHT)
	if at then
		Fx.pop(ctx, at, "star", c.STEEL:Lerp(c.HOT, share), 2.8 + 2.4 * share, 0.07, { rot = { 0, 0 } })
		if ctx.wave == 1 or share >= 1 then
			Fx.light(ctx, at, if share >= 1 then c.HOT else c.STEEL, 14, 1.3 + 0.6 * share, 0.22)
		end
	end
end

pieces.bladeWhirl_comet = function(ctx: Fx.Ctx)
	local share, last = progress(ctx)
	local place = round(ctx)
	local waves = math.max(2, wavesOf(ctx))
	local turn = tonumber(ctx.skill and ctx.skill.interval) or 0.2
	local function path(u: number): Vector3?
		if last then
			-- it brakes: fast at first, standing at the left
			return place(BRAKE * u * (1.6 - 0.6 * u), reach(ctx, 1), HEIGHT - 0.4 * u)
		end
		return place(360 * u, reach(ctx, share + u / (waves - 1)), HEIGHT)
	end
	comet(ctx, path, if last then 0.18 else turn, {
		width = if last then 2.8 else 1.7 + 0.3 * share,
		edge = if last then 1.15 else 0.7 + 0.2 * share,
		life = if last then 0.36 else 0.15,
		beams = if last then 2 else 3,
		heat = share,
	})
	if last then
		-- the last one is painted: a crescent of hot steel over the left half of the circle
		local yaw = math.deg(math.atan2(-Fx.look(ctx).X, -Fx.look(ctx).Z))
		SgKit.standDisc(
			function(): Vector3?
				return place(0, 0, HEIGHT - 0.2)
			end,
			"slashBold",
			ctx.radius * 1.04,
			c.STEEL:Lerp(c.HOT, 0.55),
			{
				normal = UP,
				mirror = true,
				seconds = 0.46,
				alpha = 0.05,
				hold = 0.4,
				to = c.STEEL_DEEP,
				turn = function(t: number): number
					local u = math.min(1, t / 0.18)
					return yaw - 180 + BRAKE * u * (1.6 - 0.6 * u)
				end,
			}
		)
	end
	-- sparks fly off the head, straight on
	local seconds = if last then 0.18 else turn
	local now = 0
	SgKit.over(seconds, function(u: number): boolean?
		now = u
		return nil
	end)
	local function head(): CFrame?
		local a, b = path(math.min(now, 0.98)), path(math.min(now, 0.98) + 0.02)
		return if a and b and (b - a).Magnitude > 1e-3 then CFrame.lookAt(a, b) else nil
	end
	Fx.stream(ctx, head, "spark", c.SPARK, if last then 130 else 80, seconds, {
		normal = Enum.NormalId.Front,
		spread = 16,
		speed = { 14, 28 },
		life = { 0.2, 0.38 },
		sizeSeq = Fx.ns(0, 1.2, 0.3, 2.4, 1, 0.4),
		parallel = true,
		squash = -0.5,
		drag = 3,
		accel = V(0, -20, 0),
	})
end

pieces.bladeWhirl_floor = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local share, last = progress(ctx)
	local waves = wavesOf(ctx)
	local turn = tonumber(ctx.skill and ctx.skill.interval) or 0.2
	local place = round(ctx)
	-- the whirl itself: one half-clear wheel of wind for the whole cast, lifted off the ground as it lets go
	if ctx.wave == 1 then
		local spins = turn * (waves - 1)
		local now = 0
		SgKit.over(spins + 0.4, function(_u: number, t: number): boolean?
			now = t
			return nil
		end)
		SgKit.standDisc(
			function(): Vector3?
				return place(0, 0, HEIGHT - 0.5 + 3.5 * math.clamp((now - spins) / 0.4, 0, 1))
			end,
			"swirl",
			r * 0.85,
			c.STEEL:Lerp(c.STEEL_DEEP, 0.3),
			{
				normal = UP,
				seconds = spins + 0.4,
				from = 0.45,
				grow = 0.45,
				alpha = 0.6,
				hold = 0.6,
				roll = 16,
				mirror = true,
			}
		)
	end
	-- dust and mown grass torn along with it, sideways round the circle
	local n = 0
	local function rim(): CFrame?
		n += 1
		local deg = n * 50 -- (step by step round: the emitter draws a line between its places)
		local a, b = place(deg, r * SgKit.rng:NextNumber(0.55, 0.85), -2.1), place(deg + 12, r * 0.85, -1.9)
		return if a and b and (b - a).Magnitude > 1e-3 then CFrame.lookAt(a, b) else nil
	end
	local size = 2 + 0.5 * share + (if last then 0.8 else 0)
	Fx.stream(ctx, rim, "smoke", c.DUST:Lerp(c.STEEL, 0.4), if last then 170 else 90, 0.12, {
		normal = Enum.NormalId.Front,
		spread = 7,
		speed = { r * 2, r * 3.4 },
		drag = 3,
		life = { 0.4, if last then 0.9 else 0.6 },
		sizeSeq = Fx.ns(0, size * 0.5, 0.4, size, 1, size * 1.4),
		alphaSeq = Fx.ns(0, 0.15, 0.5, 0.35, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -90, 90 },
		accel = UP * (if last then 9 else 2),
		emission = 0,
	})
	Fx.stream(ctx, rim, "leaf", c.LEAF, if last then 130 else 70, 0.12, {
		normal = Enum.NormalId.Front,
		spread = 14,
		speed = { r * 2, r * 3.6 },
		drag = 2.4,
		life = { 0.45, if last then 1 else 0.6 },
		size = { 1.3, 0.9 },
		alphaSeq = Fx.ns(0, 0, 0.7, 0.1, 1, 1),
		colorSeq = Fx.cs(c.LEAF, c.LEAF_DEEP, c.LEAF_DEEP, 0.5),
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		accel = UP * (if last then 12 else 4),
		emission = 0,
	})
	if last and not ctx.simple then
		-- the wind of the last one runs out to the true edge (drag 4: about speed x 0.2 in this time)
		Fx.ring(ctx, SgKit.ground(Fx.body(ctx).Position) + UP * 0.6, "smoke", c.DUST:Lerp(c.STEEL, 0.4), 28, r * 4.6, {
			drag = 4,
			spread = 3,
			life = { 0.4, 0.6 },
			sizeSeq = Fx.ns(0, 1, 0.5, 2.3, 1, 2.8),
			alphaSeq = Fx.ns(0, 0.2, 0.5, 0.35, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
	end
end

return { pieces = pieces }
