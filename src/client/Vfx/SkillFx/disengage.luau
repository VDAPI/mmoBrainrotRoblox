--!strict
-- Disengage's pieces (Data/SkillFx/disengage). The server moves the body at once (0.05, the hit), so the long flip plays where
-- he lands: 0.50 on three points (left foot ahead, right foot far behind, right palm), 0.67-0.76 the right hand sweeps from
-- the ground to the string. All pieces come with the hit.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local PALE = c.WIND:Lerp(SgKit.WHITE, 0.3)
local MOSS = Color3.fromHex("#2F5A2C")
local STAND = 0.24 -- seconds the figure holds
local SCALE = 1.2 -- of the figure
local FLY = 0.3 -- seconds of the arc
local LAND, SWEEP = 0.45, 0.6 -- after the hit

-- Where he stood, where he lands (both on the ground) and the way between them.
local function ends(ctx: Fx.Ctx): (Vector3, Vector3, Vector3)
	local body = Fx.body(ctx)
	local to = ctx.at or body.Position
	local from = ctx.data.from
	local a: Vector3 = if typeof(from) == "Vector3" then from else to + Fx.look(ctx) * 15
	local way = V(to.X - a.X, 0, to.Z - a.Z)
	return SgKit.ground(a), SgKit.ground(to), if way.Magnitude > 0.5 then way.Unit else -Fx.look(ctx)
end

pieces.disengage_decoy = function(ctx: Fx.Ctx)
	local g, _, back = ends(ctx)
	local front = -back
	local frame = CFrame.lookAt(g, g + front)
	-- the figure: every part of the body its own cloud of standing leaves
	local limbs = {
		{ at = V(0, 5.5, 0), area = V(1, 1.1, 0.8), n = 11, size = 1.1, color = c.LEAF },
		{ at = V(0, 3.5, 0), area = V(1.8, 2.2, 0.8), n = 26, size = 1.35, color = c.LEAF_DEEP },
		{ at = V(0, 4.3, 0), area = V(4.4, 0.7, 0.8), n = 18, size = 1.15, color = c.LEAF },
		{ at = V(0, 1.2, 0), area = V(1.7, 2.2, 0.8), n = 20, size = 1.2, color = c.LEAF_DEEP },
	}
	for i, limb in limbs do
		if ctx.simple and i == 1 then
			continue
		end
		Fx.spray(ctx, frame * CFrame.new(limb.at * SCALE), "leafOne", limb.color, limb.n, {
			area = limb.area * SCALE,
			speed = { 0, 0.6 },
			life = { STAND, STAND + 0.05 },
			sizeSeq = ns(0, limb.size * 0.7, 0.15, limb.size, 1, limb.size),
			alphaSeq = ns(0, 0, 0.9, 0.05, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -90, 90 },
			emission = 0.1,
			brightness = 1.25,
			exact = not ctx.simple,
		})
	end
	SgKit.standDisc(g + UP * 3.4 + front * 1.2, "glow", 4.6, c.HOT, {
		seconds = STAND + 0.06,
		from = 0.6,
		grow = 0.3,
		alpha = 0.35,
		hold = 0.5,
	})
	Fx.light(ctx, g + UP * 4, PALE, 16, 1.6, 0.35)
	SgKit.after(STAND, function()
		-- it bursts into the enemy's face
		for i = 1, 2 do
			Fx.spray(ctx, frame * CFrame.new(0, 3, 0), "leafOne", if i == 1 then c.LEAF else c.LEAF_DEEP, 24, {
				area = V(2, 5, 0.8),
				dir = front + UP * (if i == 1 then 0.25 else 0.7),
				spread = 30,
				speed = { 16, 48 },
				drag = 3,
				accel = V(0, -12, 0),
				life = { 0.6, 1.3 },
				size = { 1.5, 0.9 },
				alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -400, 400 },
				emission = 0.1,
			})
		end
		Fx.spray(ctx, frame * CFrame.new(0, 3, 0), "spark", PALE, 16, {
			area = V(1.6, 4.4, 0.6),
			dir = front,
			spread = 24,
			speed = { 30, 50 },
			drag = 5,
			life = { 0.16, 0.28 },
			size = { 2.6, 0.6 },
			parallel = true,
			squash = -0.4,
		})
	end)
end

pieces.disengage_arc = function(ctx: Fx.Ctx)
	local a, b, back = ends(ctx)
	local side = back:Cross(UP)
	local far = (b - a).Magnitude
	if far < 1 then
		return
	end
	local function lane(across: number, low: number, high: number): (u: number) -> Vector3?
		return function(u: number): Vector3?
			return a:Lerp(b, u)
				+ UP * (low * (1 - u) + 0.8 * u + 4 * high * u * (1 - u))
				+ side * across * math.sin(u * math.pi)
		end
	end
	SgKit.ribbon(lane(0, 3, 2.6), FLY, PALE, {
		beams = 2,
		band = 0.05,
		width = 1.5,
		life = 0.35,
		to = c.LEAF,
		emission = 0.4,
		brightness = 1.2,
		head = 0.25,
		simple = ctx.simple,
	})
	if not ctx.simple then
		for i = -1, 1, 2 do
			SgKit.ribbon(lane(1.7 * i, 2 - i, 1.4), FLY + 0.04, c.LEAF, {
				beams = 1,
				band = 0.2,
				width = 0.8,
				life = 0.3,
				to = MOSS,
				emission = 0.2,
				brightness = 1.2,
				head = 0.25,
			})
		end
		SgKit.ribbon(
			function(u: number): Vector3?
				return SgKit.ground(a:Lerp(b, u)) + UP * 0.12
			end,
			FLY,
			MOSS,
			{ beams = 1, band = 0.35, width = 2, life = 0.8, to = MOSS, emission = 0, brightness = 1, head = 0.3 }
		)
	end
	local along = 0
	SgKit.over(FLY, function(u: number): boolean?
		along = 0.12 + 0.88 * u
		return nil
	end)
	local mid = lane(0, 3, 2.6)
	local function at(): CFrame?
		local p = mid(along)
		return if p then CFrame.new(p) else nil
	end
	Fx.stream(ctx, at, "leafOne", c.LEAF, 150, FLY, {
		area = V(1.6, 1.6, 1.6),
		dir = back,
		spread = 50,
		speed = { 4, 12 },
		drag = 2.5,
		accel = V(0, -9, 0),
		life = { 0.5, 1.1 },
		size = { 1.3, 0.8 },
		rot = { 0, 360 },
		rotSpeed = { -360, 360 },
		emission = 0.1,
	})
	Fx.stream(ctx, at, "spark", PALE, 90, FLY, {
		area = V(1.5, 1.5, 1.5),
		dir = back,
		spread = 5,
		speed = { 20, 34 },
		life = { 0.14, 0.24 },
		size = { 2.6, 0.6 },
		parallel = true,
		squash = -0.4,
	})
end

pieces.disengage_land = function(ctx: Fx.Ctx)
	local caster = ctx.caster
	SgKit.after(LAND, function()
		if not caster or not caster.Parent then
			return
		end
		local body = Fx.body(ctx)
		local spots = {
			{ "LeftFoot", V(-0.6, 0, -2) },
			{ "RightFoot", V(0.7, 0, 2.4) },
			{ "RightHand", V(1.8, 0, -0.8) },
		} :: { { any } }
		for i, spot in spots do
			SgKit.after((i - 1) * 0.025, function()
				local p = SgKit.partOf(caster, spot[1])
				local at = SgKit.ground(if p then p.Position else body:PointToWorldSpace(spot[2]))
				local out = V(at.X - body.Position.X, 0, at.Z - body.Position.Z)
				Fx.dust(ctx, at + UP * 0.4, c.DUST:Lerp(PALE, 0.2), 9, 2.3, {
					dir = (if out.Magnitude > 0.2 then out.Unit else body.LookVector) + UP * 0.45,
					spread = 34,
					speed = { 8, 18 },
					life = { 0.45, 0.8 },
				})
			end)
		end
		local g = SgKit.ground(body.Position)
		SgKit.disc(
			g,
			"swirl",
			4.4,
			c.LEAF,
			{ seconds = 0.5, from = 0.4, grow = 0.4, fadeIn = 0.02, alpha = 0.25, spin = 6 }
		)
		Fx.ring(ctx, g + UP * 0.4, "leafOne", c.LEAF, 18, 18, {
			drag = 4,
			spread = 14,
			life = { 0.4, 0.8 },
			size = { 1.2, 0.7 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
		})
	end)
end

pieces.disengage_ready = function(ctx: Fx.Ctx)
	local hand = SgKit.follow(ctx.caster, "r")
	SgKit.after(SWEEP - 0.05, function()
		Fx.gather(ctx, hand, "leafOne", c.LEAF, 2.8, 70, 0.2, {
			life = { 0.14, 0.22 },
			size = { 1.1, 0.5 },
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
		})
	end)
	SgKit.after(SWEEP + 0.13, function()
		local tip = SgKit.point(ctx.caster, "l") or SgKit.point(ctx.caster, "tip")
		if tip then
			Fx.pop(ctx, tip + Fx.look(ctx) * 0.8, "star", c.LEAF:Lerp(SgKit.WHITE, 0.4), 4, 0.22, { rot = { 0, 0 } })
		end
	end)
end

return { pieces = pieces }
