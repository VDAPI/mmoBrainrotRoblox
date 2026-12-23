--!strict
-- Double Shot's pieces (Data/SkillFx/doubleShot). The motion: a boxer's slips; ducked to the left with the bow lying flat
-- at the first release (0.16), to the right with the bow upright at the second (0.31), left again and lower at the third.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}
local flights: { [string]: Fx.Flight } = {}

local PALE = c.WIND:Lerp(SgKit.WHITE, 0.3)
local BOW = { 4, 2.5 } -- how far an arrow swings out: the side ones, the third from below

-- Which arrow of the cast (1, 2, 3...), its side (-1 left, 1 right, 0 from below) and its colours.
local function shotOf(ctx: Fx.Ctx): number
	return math.max(1, math.floor(tonumber(ctx.data.n) or 1))
end

local function sideOf(shot: number): number
	return if shot % 3 == 1 then -1 elseif shot % 3 == 2 then 1 else 0
end

local function tintOf(shot: number): Color3
	return if shot % 2 == 1 then PALE else c.LEAF:Lerp(SgKit.WHITE, 0.15)
end

pieces.doubleShot_slip = function(ctx: Fx.Ctx)
	Fx.beat(ctx, 0.08, function()
		local body = Fx.body(ctx)
		local foot = SgKit.ground((body * CFrame.new(-0.4, 0, 0)).Position) + UP * 0.6
		Fx.spray(ctx, foot, "leafOne", c.WIND:Lerp(c.LEAF, 0.45), 11, {
			dir = -body.RightVector + UP * 0.25,
			spread = 18,
			speed = { 10, 18 },
			drag = 4,
			life = { 0.3, 0.5 },
			size = { 0.85, 0.5 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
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
	SgKit.beam(at - along * 1.9, at + along * 1.9, "trailSoft", tintOf(shot), {
		core = true,
		width = 0.32,
		seconds = 0.09,
		ends = 0.45,
	})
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
	local shot = flying
	local track = courseOf(shot)
	local function goal(): Vector3
		return if typeof(target) == "Vector3" then target else SgKit.centre(target :: Model)
	end
	local seconds = math.clamp((goal() - from).Magnitude / o.speed, 0.05, o.maxTime)
	SgKit.ribbon(
		function(u: number): Vector3?
			return track(from, goal())(u)
		end,
		seconds,
		tintOf(shot),
		{
			beams = 1,
			band = 0.1,
			width = 0.42,
			life = 0.14,
			to = c.LEAF_DEEP,
			emission = 0.7,
			brightness = 1.2,
			simple = o.simple,
		}
	)
	SgKit.arrowFlight(track)(from, target, color, o)
end

pieces.doubleShot_cut = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local side = sideOf(shotOf(ctx))
	local tint = tintOf(shotOf(ctx))
	local look = Fx.look(ctx)
	local frame = CFrame.lookAt(at - look * 0.9, at)
	-- (the third from below comes up between them)
	-- from the arrow's own side above, over the target, down to the other: the blades of the shears, bowed outwards
	local points = if side == 0
		then { V(-0.9, -2.3, 0), V(0.35, 0, 0), V(0.1, 2.9, 0) }
		else { V(side * 1.9, 2.4, 0), V(side * 0.55, -0.1, 0), V(-side * 1.7, -1.9, 0) }
	local curve = SgKit.curve(points)
	local function slash(width: number, color: Color3, alpha: number, emission: number)
		SgKit.ribbon(
			function(u: number): Vector3?
				return frame:PointToWorldSpace(curve(u))
			end,
			0.07,
			color,
			{
				beams = 1,
				band = alpha,
				width = width,
				life = 0.34,
				to = c.LEAF_DEEP,
				emission = emission,
				brightness = 1.2,
				pre = 0.03,
				simple = ctx.simple,
			}
		)
	end
	slash(1, tint:Lerp(c.LEAF, 0.6), 0.35, 0.4)
	slash(0.34, tint:Lerp(SgKit.WHITE, 0.25), 0, 0.7)
end

pieces.doubleShot_chips = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	local across = look:Cross(UP).Unit * -sideOf(shotOf(ctx))
	Fx.spray(ctx, at, "debris", c.WOOD:Lerp(c.DUST, 0.5), 8, {
		dir = look * 0.7 + across + UP * 0.3,
		spread = 24,
		speed = { 11, 19 },
		life = { 0.35, 0.5 },
		size = { 0.8, 0.5 },
		alpha = { 0, 0.6 },
		accel = V(0, -40, 0),
		rot = { 0, 360 },
		rotSpeed = { -500, 500 },
		emission = 0,
	})
end

pieces.doubleShot_fletch = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at or shotOf(ctx) < (tonumber(ctx.skill.hits) or 2) then
		return
	end
	Fx.spray(ctx, at + UP * 0.6, "feather", PALE, 3, {
		dir = UP - Fx.look(ctx) * 0.4,
		spread = 45,
		speed = { 7, 10 },
		drag = 3,
		life = { 0.7, 0.9 },
		size = { 1.3, 1 },
		alphaSeq = Fx.ns(0, 0, 0.7, 0.1, 1, 1),
		accel = V(0, -9, 0),
		rot = { 0, 360 },
		rotSpeed = { 220, 380 },
		emission = 0.2,
		exact = true,
	})
end

return { pieces = pieces, flights = flights }
