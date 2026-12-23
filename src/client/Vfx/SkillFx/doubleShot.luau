--!strict
-- Double Shot's pieces (Data/SkillFx/doubleShot). The motion: a boxer's slips; ducked to the left with the bow lying flat
-- at the first release (0.16), to the right with the bow upright at the second (0.31), left again and lower at the third.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local CREAM = Color3.fromHex("#FFF6D8")
local MOSS = Color3.fromHex("#2F5A2C") -- the dark edge that keeps the cuts readable on grass
local BOW = { 4, 2.5 } -- how far an arrow swings out: the side ones, the third from below

-- Which arrow of the cast (1, 2, 3...), its side (-1 left, 1 right, 0 from below).
local function shotOf(ctx: Fx.Ctx): number
	return math.max(1, math.floor(tonumber(ctx.data.n) or 1))
end

local function sideOf(shot: number): number
	return if shot % 3 == 1 then -1 elseif shot % 3 == 2 then 1 else 0
end

local function isLast(ctx: Fx.Ctx): boolean
	return shotOf(ctx) >= (tonumber(ctx.skill.hits) or 2)
end

local function leaves(ctx: Fx.Ctx, at: Vector3, n: number, dir: Vector3, speed: number, long: number)
	Fx.spray(ctx, at, "leafOne", c.LEAF, n, {
		dir = dir,
		spread = 55,
		speed = { speed * 0.5, speed },
		drag = 3.5,
		life = { long * 0.7, long },
		size = { 1.25, 0.9 },
		alphaSeq = ns(0, 0, 0.75, 0.1, 1, 1),
		accel = V(0, -13, 0),
		rot = { 0, 360 },
		rotSpeed = { -320, 320 },
	})
end

pieces.doubleShot_slip = function(ctx: Fx.Ctx)
	-- wind and leaves pulled round the crouched body
	Fx.gather(ctx, Fx.follow(ctx, "l"), "spark", CREAM, 3.6, 60, math.max(0.06, ctx.seconds - 0.05), {
		life = { 0.12, 0.18 },
		size = { 1.8, 0.6 },
		parallel = true,
		squash = -0.3,
		emission = 0.6,
	})
	Fx.beat(ctx, 0.1, function()
		local body = Fx.body(ctx)
		local foot = SgKit.ground((body * CFrame.new(0.4, 0, 0)).Position) + UP * 0.6
		leaves(ctx, foot, 12, -body.RightVector + UP * 0.5, 24, 0.6)
		Fx.dust(ctx, foot, c.DUST, 9, 2.2, {
			dir = -body.RightVector + UP * 0.15,
			yawSpread = 40,
			spread = 6,
			speed = { 8, 16 },
			life = { 0.3, 0.5 },
		})
	end)
end

-- The flight is told nothing of the event; the release piece of the same arrow runs just before it (VfxController).
local flying = 1

pieces.doubleShot_loose = function(ctx: Fx.Ctx)
	local shot = shotOf(ctx)
	flying = shot
	local at = ctx.at
	if not at then
		return
	end
	local body = Fx.body(ctx)
	-- the bow lies flat to the left, stands to the right
	local along = if sideOf(shot) == 1 then UP else body.RightVector
	for _, way in { 1, -1 } do
		SgKit.spike(at, along * way, 3.2, 0.7, CREAM, { seconds = 0.12, hold = 0.4, emission = 0.7 })
	end
	Fx.pop(ctx, at + body.LookVector * 0.6, "hitStar", CREAM, 3.4, 0.07)
end

local function courseOf(shot: number): (a: Vector3, b: Vector3) -> (u: number) -> Vector3?
	local side = sideOf(shot)
	return function(a: Vector3, b: Vector3)
		local flat = V(b.X - a.X, 0, b.Z - a.Z)
		local across = if flat.Magnitude > 1e-3 then flat.Unit:Cross(UP) else Vector3.xAxis
		local near = math.clamp(flat.Magnitude / 14, 0.25, 1)
		local swing = if side == 0 then -UP * BOW[2] * 0.6 else across * side * BOW[1]
		return function(u: number): Vector3?
			-- out early, straight in at the end like a closing blade
			local k = math.sin(math.pi * u ^ 0.8)
			return a:Lerp(b, u) + swing * (k * near)
		end
	end
end

flights.doubleShot_flight = function(from, target, color, o)
	local track = courseOf(flying)
	local function goal(): Vector3
		return if typeof(target) == "Vector3" then target else SgKit.centre(target :: Model)
	end
	local seconds = math.clamp((goal() - from).Magnitude / o.speed, 0.05, o.maxTime)
	local function tail(width: number, tint: Color3, to: Color3, alpha: number, emission: number, under: number)
		SgKit.ribbon(
			function(u: number): Vector3?
				local p = track(from, goal())(u)
				return if p then p - UP * under else nil
			end,
			seconds,
			tint,
			{
				beams = 1,
				band = alpha,
				width = width,
				life = 0.2,
				to = to,
				emission = emission,
				brightness = 1.2,
				simple = o.simple,
			}
		)
	end
	if not o.simple then
		tail(1.25, c.LEAF_DEEP, MOSS, 0.1, 0.05, 0.25)
	end
	tail(0.6, CREAM, c.LEAF, 0, 0.7, 0)
	SgKit.arrowFlight(track, {
		ride = function(at: SgKit.Follow, time: number, _tint: Color3, _size: number, simple: boolean)
			SgKit.stream(at, "leafOne", c.LEAF, 55, time, {
				spread = 180,
				speed = { 2, 5 },
				life = { 0.35, 0.6 },
				size = { 0.9, 0.5 },
				accel = V(0, -10, 0),
				rot = { 0, 360 },
				rotSpeed = { -300, 300 },
				simple = simple,
			})
		end,
	})(from, target, color, o)
end

pieces.doubleShot_cut = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local side = sideOf(shotOf(ctx))
	local last = isLast(ctx)
	local look = Fx.look(ctx)
	local frame = CFrame.lookAt(at - look * 1.1, at)
	-- one blade of the shears: from the arrow's own side above, over the target, down to the other, bowed outwards
	-- (the third, from below, comes up between them)
	local points = if side == 0
		then { V(-0.7, -2.7, 0), V(0.5, 0.4, 0), V(-0.2, 4.2, 0) }
		else { V(side * 2.5, 4, 0), V(side * 1.15, 0.2, 0), V(-side * 2.8, -2.3, 0) }
	local curve = SgKit.curve(points)
	-- the dark edge lies further from whoever watches than the blade: at one depth the two fight and show as jagged stripes
	local camera = workspace.CurrentCamera
	local away = (if camera then camera.CFrame.LookVector * 0.5 else Vector3.zero) - frame.RightVector * 0.7
	-- fat in the middle, sharp at both ends; the first stays open until the second closes on it
	local function blade(width: number, tint: Color3, emission: number, seconds: number, under: number)
		for _, stop in { 1, 0 } do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", tint, {
				core = true,
				width = width,
				width1 = 0.05,
				seconds = seconds,
				hold = 0.6,
				emission = emission,
				brightness = 1.2,
				path = {
					fn = function(u: number): Vector3?
						return frame:PointToWorldSpace(curve(u) - V(0, under * 0.4, under)) + away * under
					end,
					u0 = 0.45,
					u1 = stop,
					grow = 0.035,
				},
			})
		end
	end
	local size = if last then 1.25 else 1
	if not ctx.simple then
		blade(1.7 * size, MOSS, 0, 0.42, 0.75)
	end
	blade(1.05 * size, CREAM:Lerp(c.LEAF, if last then 0 else 0.2), 0.55, 0.38, 0)
	if last then
		Fx.pop(ctx, at - look * 1.4, "rays", CREAM, 7.5, 0.1)
		-- (no light of its own: an archer's shot keeps the shared one, Logic/SkillJuice)
	end
end

pieces.doubleShot_chips = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local last = isLast(ctx)
	local look = Fx.look(ctx)
	local across = look:Cross(UP).Unit * -sideOf(shotOf(ctx))
	leaves(ctx, at, if last then 14 else 8, look * 0.4 + across + UP * 0.7, if last then 24 else 18, 1)
	Fx.spray(ctx, at, "debris", c.WOOD:Lerp(c.DUST, 0.4), 8, {
		dir = look * 0.7 + across + UP * 0.4,
		spread = 34,
		speed = { 13, 23 },
		life = { 0.45, 0.7 },
		size = { 1.2, 0.8 },
		alpha = { 0, 0.6 },
		accel = V(0, -40, 0),
		rot = { 0, 360 },
		rotSpeed = { -500, 500 },
		emission = 0,
	})
	if last then
		-- the gust when they shut
		Fx.ring(ctx, SgKit.ground(at) + UP * 0.6, "smoke", c.DUST:Lerp(c.WIND, 0.3), 18, 24, {
			drag = 5,
			spread = 6,
			life = { 0.4, 0.75 },
			size = { 1.4, 3 },
			alphaSeq = ns(0, 0.4, 0.5, 0.6, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
	end
end

pieces.doubleShot_fletch = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at or not isLast(ctx) then
		return
	end
	Fx.spray(ctx, at + UP * 0.8, "feather", CREAM, 5, {
		dir = UP - Fx.look(ctx) * 0.4,
		spread = 60,
		speed = { 9, 14 },
		drag = 3,
		life = { 0.9, 1.3 },
		size = { 1.9, 1.5 },
		alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
		accel = V(0, -9, 0),
		rot = { 0, 360 },
		rotSpeed = { 180, 340 },
		emission = 0.2,
	})
end

return { pieces = pieces, flights = flights }
