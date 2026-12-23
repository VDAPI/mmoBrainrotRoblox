--!strict
-- Sunder's pieces (Data/SkillFx/sunder). The motion: the greatsword straight up like a pickaxe, steeply onto the target's
-- shoulder at the hit (0.32), then from 0.04 to 0.16 s later the body tears it to the right hip.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local WRENCH = 0.05 -- seconds from the bite to the tearing
local FLIGHT = 0.5 -- seconds the plate is in the air
local FALL = V(0, -52, 0)

local RIP = { V(-1.6, 1.4, -5.2), V(0.6, 0.2, -6), V(4, 0.9, -5.4), V(6.6, 2.4, -2.2) }

local function shoulder(ctx: Fx.Ctx): Vector3
	return (ctx.at or (Fx.body(ctx) * CFrame.new(0, 0.6, -4.8)).Position) + UP * 1.3
end

-- Where the plate comes down.
local function rest(ctx: Fx.Ctx): Vector3
	return SgKit.ground(shoulder(ctx) + Fx.body(ctx):VectorToWorldSpace(V(7.5, 0, 0.6)))
end

pieces.sunder_heave = function(ctx: Fx.Ctx)
	Fx.beat(ctx, 0.2, function()
		local grip, tip = Fx.point(ctx, "grip"), Fx.point(ctx, "tip")
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.STEEL, {
			core = true,
			width = 0.7,
			width1 = 0.2,
			seconds = 0.15,
			hold = 0.4,
			alpha = 0.2,
			emission = 0.6,
			brightness = 1.2,
			follow = function(): (Vector3?, Vector3?)
				local a, b = grip(), tip()
				if not a or not b then
					return nil, nil
				end
				return a, a + (b - a) * 1.7
			end,
		})
		local p = tip()
		if p then
			Fx.pop(ctx, p, "star", c.STEEL, 3, 0.09, { rot = { 0, 0 } })
		end
	end)
end

pieces.sunder_bite = function(ctx: Fx.Ctx)
	local at = shoulder(ctx)
	Fx.pop(ctx, at - Fx.look(ctx) * 0.8, "hitStar", c.HOT, 4, 0.07)
	Fx.light(ctx, at, c.HOT, 15, 2, 0.3)
	-- the pick: one straight spike of steel into the shoulder
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.STEEL_DEEP:Lerp(c.STEEL, 0.6), {
		core = true,
		width = 0.6,
		seconds = 0.2,
		emission = 0.35,
		path = {
			fn = function(u: number): Vector3?
				return at + UP * 8 * (1 - u) - Fx.look(ctx) * 1.5 * (1 - u)
			end,
			u0 = 0,
			u1 = 1,
			grow = 0.03,
		},
		age = 0.02,
		trail = 0.18,
		to = c.STEEL_DEEP,
		taper = 0.1,
	})
end

pieces.sunder_wrench = function(ctx: Fx.Ctx)
	SgKit.after(WRENCH, function()
		SgKit.strikePath(Fx.body(ctx), RIP, 0.11, {
			body = c.STEEL_DEEP,
			tail = c.STEEL_DARK,
			edge = c.SPARK,
			edgeTail = c.EMBER,
			width = 1.5,
			edgeWidth = 0.45,
			life = 0.26,
			alpha = 0.25,
			emission = 0.3,
			edgeWhite = 0.15,
			pre = 0.02,
			beams = 2,
			simple = ctx.simple,
		})
		-- iron shrieks: long sparks the way it is torn
		local at = shoulder(ctx)
		Fx.spray(ctx, at, "spark", c.SPARK, 32, {
			colorSeq = Fx.cs(c.HOT, c.SPARK, c.EMBER, 0.3),
			dir = Fx.body(ctx):VectorToWorldSpace(V(1, 0.35, 0)),
			area = V(0.6, 1.4, 0.6),
			spread = 17,
			speed = { 20, 52 },
			drag = 3.5,
			life = { 0.28, 0.52 },
			sizeSeq = ns(0, 1.4, 0.3, 2.8, 1, 0.4),
			alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
			parallel = true,
			squash = -0.5,
			accel = V(0, -26, 0),
		})
	end)
end

pieces.sunder_plate = function(ctx: Fx.Ctx)
	local from, to = shoulder(ctx), rest(ctx) + UP * 0.4
	local body = Fx.body(ctx)
	SgKit.after(WRENCH, function()
		-- the plate itself: thrown so that it lands on `rest` after FLIGHT
		local v = (to - from - FALL * FLIGHT * FLIGHT / 2) / FLIGHT
		local function hurl(color: Color3, size: number, z: number, emission: number)
			Fx.spray(ctx, CFrame.lookAt(from, from + v), "iceShard", color, 1, {
				normal = Enum.NormalId.Front,
				spread = 0,
				speed = { v.Magnitude, v.Magnitude },
				life = { FLIGHT, FLIGHT },
				size = { size, size },
				alpha = { 0, 0 },
				rot = { 20, 20 },
				rotSpeed = { 560, 560 },
				accel = FALL,
				exact = true,
				zOffset = z,
				emission = emission,
			})
		end
		hurl(c.EMBER, 6.2, 1, 0.5) -- its torn rim still glows
		hurl(c.STEEL_DARK, 5.3, 1.3, 0)
		hurl(c.STEEL_DEEP:Lerp(c.STEEL, 0.4), 5.2, 1.6, 0)
		-- smaller plates and splinters after it
		Fx.spray(ctx, CFrame.lookAt(from, from + body:VectorToWorldSpace(V(1, 0.9, 0))), "iceShard", c.STEEL_DEEP, 8, {
			normal = Enum.NormalId.Front,
			area = V(1, 2, 0.6),
			spread = 26,
			speed = { 12, 24 },
			life = { 0.55, 0.85 },
			size = { 2, 1.7 },
			alphaSeq = ns(0, 0, 0.8, 0, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -620, 620 },
			accel = V(0, -48, 0),
			emission = 0,
		})
		Fx.spray(ctx, from, "debris", c.STEEL_DARK, 18, {
			dir = body:VectorToWorldSpace(V(1, 0.5, 0)),
			area = V(1, 1.5, 1),
			spread = 45,
			speed = { 10, 28 },
			life = { 0.45, 0.8 },
			size = { 0.9, 0.6 },
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			accel = V(0, -48, 0),
			emission = 0,
		})
	end)
end

pieces.sunder_scrap = function(ctx: Fx.Ctx)
	local lies = rest(ctx)
	local frame, fallback = Fx.body(ctx), shoulder(ctx)
	local centre = SgKit.centreOf(ctx.target)
	-- where the plate was, bare and hot
	SgKit.after(WRENCH + 0.02, function()
		local half = frame:VectorToWorldSpace(V(1.3, 0.8, 0))
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", c.EMBER, {
			core = true,
			width = 0.45,
			width1 = 0.12,
			seconds = 0.9,
			hold = 0.4,
			ends = 0.15,
			emission = 0.7,
			brightness = 1.25,
			follow = function(): (Vector3?, Vector3?)
				local p = if ctx.target then centre() else fallback - UP * 1.3
				if not p then
					return nil, nil
				end
				p += UP * 1.1 - frame.LookVector * 0.9
				return p - half, p + half
			end,
		})
	end)
	SgKit.after(WRENCH + FLIGHT, function()
		-- it clangs down, bounces dust and sparks, and lies there
		SgKit.standDisc(lies + UP * 0.25, "iceShard", 2.9, c.STEEL_DEEP:Lerp(c.STEEL, 0.4), {
			normal = UP,
			angle = 65,
			seconds = 1.1,
			alpha = 0,
		})
		Fx.sparks(ctx, lies + UP * 0.4, c.SPARK, 14, 22, { size = { 1.1, 0.2 }, spread = 70 })
		Fx.ring(ctx, lies + UP * 0.4, "smoke", c.DUST, 14, 13, {
			life = { 0.4, 0.7 },
			sizeSeq = ns(0, 1.2, 1, 2.8),
			alphaSeq = ns(0, 0.15, 0.5, 0.5, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
	end)
end

return { pieces = pieces }
