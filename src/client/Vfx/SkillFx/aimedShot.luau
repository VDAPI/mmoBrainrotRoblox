--!strict
-- Aimed Shot's pieces (Data/SkillFx/aimedShot). The motion: coiled low on the right foot at 0.27, the front foot stamps
-- and the bow swings onto the line at 0.38, a held full draw, the release at 0.58.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local PALE = c.WIND:Lerp(SgKit.WHITE, 0.3)
local MOSS = Color3.fromHex("#2F5A2C") -- the dark edge that keeps the wind readable on grass

pieces.aimedShot_draw = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local look = Fx.look(ctx)
	local foot = SgKit.ground((body * CFrame.new(-0.4, 0, -1.8)).Position) + UP * 0.4
	local bow, string = Fx.follow(ctx, "l"), Fx.follow(ctx, "r")
	local live = math.max(0.1, ctx.seconds - 0.05)
	local function head(): Vector3?
		local l = bow()
		return if l then l.Position + look * 1.2 else nil
	end
	-- the wind is drawn in round the whole body, to the arrow's head
	Fx.gather(
		ctx,
		function(): CFrame?
			local p = head()
			return if p then CFrame.new(p) else nil
		end,
		"spark",
		PALE,
		5,
		44,
		live - 0.12,
		{
			life = { 0.22, 0.32 },
			size = { 2.6, 0.8 },
			alpha = { 0.2, 0.5 },
			parallel = true,
			squash = -0.4,
			emission = 0.6,
		}
	)
	Fx.gather(ctx, Fx.follow(ctx, "chest"), "leafOne", c.LEAF, 4.4, 24, live - 0.12, {
		life = { 0.28, 0.4 },
		size = { 1.1, 0.5 },
		rot = { 0, 360 },
		rotSpeed = { -260, 260 },
	})
	-- a wheel of wind across the shot, closing on the arrow
	SgKit.standDisc(head, "swirl", 4, PALE, {
		normal = look,
		seconds = live,
		from = 1,
		roll = 11,
		fadeIn = 0.15,
		alpha = 0.35,
		hold = 0.85,
	})
	Fx.beat(ctx, 0.2, function()
		-- the stamp
		Fx.dust(ctx, foot, c.DUST, 12, 2.6, {
			dir = look + UP * 0.15,
			yawSpread = 60,
			spread = 6,
			speed = { 10, 18 },
			life = { 0.3, 0.5 },
		})
		-- light creeps along the drawn arrow; quiet just before the shot
		local far = 0
		SgKit.over(0.15, function(u: number)
			far = u
			return nil
		end)
		SgKit.beam(Vector3.zero, UP, "trailSoft", PALE, {
			core = true,
			width = 0.14,
			width1 = 0.4,
			seconds = 0.15,
			hold = 0.8,
			follow = function(): (Vector3?, Vector3?)
				local l, r = bow(), string()
				if not l or not r then
					return nil, nil
				end
				return r.Position, r.Position:Lerp(l.Position + look * 1.6, math.max(0.1, far))
			end,
		})
	end)
end

pieces.aimedShot_loose = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	Fx.pop(ctx, at + look * 0.8, "rays", PALE, 6, 0.09)
	Fx.light(ctx, at, c.WIND, 14, 1.6, 0.15)
	SgKit.standDisc(at + look * 1.4, "dustRing", 3.4, c.WIND, {
		normal = look,
		seconds = 0.28,
		from = 0.25,
		grow = 0.6,
		alpha = 0.1,
	})
	-- the air closes behind the shot and flattens the grass at the archer's feet
	Fx.ring(ctx, SgKit.ground(at) + UP * 0.5, "leafOne", c.LEAF, 14, 17, {
		drag = 4,
		spread = 10,
		life = { 0.35, 0.6 },
		size = { 1, 0.6 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
	})
end

flights.aimedShot_flight = function(from, target, color, o)
	local function goal(): Vector3
		return if typeof(target) == "Vector3" then target else SgKit.centre(target :: Model)
	end
	local seconds = math.clamp((goal() - from).Magnitude / o.speed, 0.05, o.maxTime)
	local function track(u: number): Vector3?
		return from:Lerp(goal(), u)
	end
	local function band(
		width: number,
		tint: Color3,
		to: Color3,
		alpha: number,
		emission: number,
		life: number,
		under: number
	)
		SgKit.ribbon(
			function(u: number): Vector3?
				local p = track(u)
				return if p then p - UP * under else nil
			end,
			seconds,
			tint,
			{
				beams = 1,
				band = alpha,
				width = width,
				life = life,
				to = to,
				emission = emission,
				brightness = 1.2,
				simple = o.simple,
			}
		)
	end
	if not o.simple then
		band(1.4, c.LEAF_DEEP, MOSS, 0.25, 0.1, 0.22, 0.25)
		-- the grass lies down under the shot
		SgKit.ribbon(
			function(u: number): Vector3?
				local p = track(u)
				return if p then SgKit.ground(p) + UP * 0.12 else nil
			end,
			seconds,
			MOSS,
			{
				beams = 1,
				band = 0.35,
				width = 1.7,
				life = 0.75,
				to = MOSS,
				emission = 0,
				brightness = 1,
				head = 0.3,
			}
		)
	end
	band(0.6, SgKit.WHITE, PALE, 0, 0.8, 0.24, 0)
	SgKit.arrowFlight(nil, {
		ride = function(at: SgKit.Follow, time: number, _tint: Color3, _size: number, simple: boolean)
			SgKit.stream(
				function(): CFrame?
					local f = at()
					return if f then CFrame.new(SgKit.ground(f.Position) + UP * 0.5) else nil
				end,
				"leafOne",
				c.LEAF,
				90,
				time,
				{
					area = V(1.2, 0.2, 1.2),
					spread = 60,
					speed = { 5, 11 },
					drag = 3,
					accel = V(0, -16, 0),
					life = { 0.4, 0.7 },
					size = { 0.9, 0.6 },
					rot = { 0, 360 },
					rotSpeed = { -300, 300 },
					simple = simple,
				}
			)
		end,
	})(from, target, color, o)
end

pieces.aimedShot_point = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	Fx.pop(ctx, at - Fx.look(ctx) * 0.8, "rays", SgKit.WHITE, 7.5, 0.1)
	Fx.light(ctx, at, c.WIND, 15, 1.8, 0.2)
end

pieces.aimedShot_exit = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local frame = CFrame.lookAt(at, at + look)
	-- the cone torn open behind the target: long tapered blades of wind, each with a dark edge
	local n = if ctx.simple then 3 else 4
	for i = 1, n do
		local a = math.rad((if n == 4 then 40 else 30) + 360 / n * i + SgKit.rng:NextNumber(-12, 12))
		local dir = frame:VectorToWorldSpace(V(math.cos(a) * 0.95, math.sin(a) * 0.8 + 0.12, -1))
		local long = SgKit.rng:NextNumber(6.8, 8.2)
		local root = at + look * 0.3
		if not ctx.simple then
			-- (the edge a little behind the blade as the player sees them: beams in one plane fight)
			SgKit.spike(
				root + look * 0.6 - UP * 0.35,
				dir,
				long,
				1.6,
				MOSS,
				{ grow = 0.07, seconds = 0.36, hold = 0.35, emission = 0, alpha = 0.15 }
			)
		end
		SgKit.spike(root, dir, long * 0.94, 0.9, PALE, { grow = 0.05, seconds = 0.3, hold = 0.35, emission = 0.55 })
	end
	SgKit.standDisc(at + look * 3, "dustRing", 4.2, c.WIND, {
		normal = look,
		seconds = 0.42,
		from = 0.2,
		grow = 0.45,
		alpha = 0.15,
	})
	Fx.spray(ctx, at + look * 0.6, "feather", PALE, 9, {
		dir = look + UP * 0.35,
		spread = 50,
		speed = { 16, 26 },
		drag = 4,
		life = { 0.8, 1.3 },
		size = { 1.9, 1.4 },
		alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
		accel = V(0, -9, 0),
		rot = { 0, 360 },
		rotSpeed = { -260, 260 },
		emission = 0.2,
	})
	Fx.spray(ctx, at + look * 0.6, "debris", c.WOOD:Lerp(c.DUST, 0.4), 14, {
		dir = look + UP * 0.3,
		spread = 38,
		speed = { 18, 32 },
		drag = 2,
		life = { 0.5, 0.8 },
		size = { 1.3, 0.8 },
		alpha = { 0, 0.6 },
		accel = V(0, -42, 0),
		rot = { 0, 360 },
		rotSpeed = { -500, 500 },
		emission = 0,
	})
	Fx.spray(ctx, at + look * 0.4, "spark", PALE, 16, {
		dir = look,
		spread = 42,
		speed = { 40, 62 },
		drag = 5,
		life = { 0.18, 0.3 },
		size = { 2.6, 0.6 },
		parallel = true,
		squash = -0.4,
	})
end

pieces.aimedShot_wake = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local g = SgKit.ground(at + look * 2) + UP * 0.5
	Fx.dust(ctx, g, c.DUST, 16, 2.8, {
		dir = look + UP * 0.12,
		yawSpread = 42,
		spread = 6,
		speed = { 12, 26 },
		life = { 0.6, 1.1 },
	})
	Fx.spray(ctx, g, "leafOne", c.LEAF, 12, {
		dir = look + UP * 0.8,
		spread = 46,
		speed = { 12, 22 },
		drag = 3,
		life = { 0.8, 1.3 },
		size = { 1.1, 0.8 },
		accel = V(0, -14, 0),
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
	})
end

return { pieces = pieces, flights = flights }
