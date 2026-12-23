--!strict
-- Piercing Bolt's pieces (Data/SkillFx/piercingArrow). The motion: gathered over the right leg, the crossbow back at the hip
-- (0.17-0.26), both feet off the ground (0.33), a very long low lunge and the shot at 0.40 (the hit), the kick at 0.45.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local SPEED = 160 -- studs/s of the lance (looks only)
local PALE = c.WIND:Lerp(SgKit.WHITE, 0.35)
local EARTH = c.WOOD:Lerp(c.DUST, 0.35)
local PUFF = c.DUST:Lerp(c.WIND, 0.4)
local CLOD = Color3.fromHex("#4A3826")
local RUT = Color3.fromHex("#1E170F") -- the torn border
local BED = Color3.fromHex("#4E3C28") -- the earth inside it

-- Earth torn up: `list` = foot points and the way each clod leans. Plain wedges in pairs, up in a blink, sunk after `stay`.
local function clods(list: { { at: Vector3, out: Vector3 } }, tall: number, stay: number)
	type Clod = { part: BasePart, frame: CFrame, tall: number }
	local all: { Clod } = {}
	for _, spot in list do
		local lean = CFrame.lookAt(spot.at, spot.at + spot.out)
		for k = 1, 2 do
			local h = tall * SgKit.rng:NextNumber(0.75, 1.1) * (if k == 1 then 1 else 0.65)
			local wide = h * SgKit.rng:NextNumber(0.6, 0.85)
			table.insert(all, {
				part = Pool.part(
					"Wedge",
					if k == 1 then CLOD else CLOD:Lerp(EARTH, 0.6),
					V(wide, h, h * 0.7),
					Enum.Material.Ground,
					0
				),
				frame = lean
					* CFrame.new((k - 1.5) * h * 0.7, 0, (k - 1.5) * h * 0.3)
					* CFrame.Angles(math.rad(-24), math.rad(SgKit.rng:NextNumber(-50, 50)), 0),
				tall = h,
			})
		end
	end
	local function pose(_u: number, t: number): boolean?
		local up = math.min(1, t / 0.05)
		local down = math.clamp((t - stay) / 0.25, 0, 1)
		for _, clod in all do
			clod.part.CFrame = clod.frame * CFrame.new(0, clod.tall * (0.4 * up - 0.9 * down - 0.1), 0)
		end
		return nil
	end
	pose(0, 0)
	SgKit.over(stay + 0.25, pose, function()
		for _, clod in all do
			Pool.release(clod.part)
		end
	end)
end

-- The line on the ground: its start, its way, its right hand, its length, half its width, the seconds the lance takes.
local function line(ctx: Fx.Ctx): (Vector3, Vector3, Vector3, number, number, number)
	local look = Fx.look(ctx)
	local length = tonumber(ctx.data.l) or (ctx.skill and tonumber(ctx.skill.length)) or 35
	local width = tonumber(ctx.data.w) or (ctx.skill and tonumber(ctx.skill.width)) or 4
	return Fx.feetOf(ctx), look, look:Cross(UP), length, width / 2, length / SPEED
end

pieces.piercingArrow_draw = function(ctx: Fx.Ctx)
	local live = math.max(0.1, ctx.seconds - 0.08)
	local look = Fx.look(ctx)
	local side = look:Cross(UP)
	local hip = Fx.follow(ctx, "r")
	-- two streaks of wind coming from far behind, straight past the body, to the hip
	for i = 1, if ctx.simple then 1 else 2 do
		local s = if i == 1 then 1 else -1
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", PALE, {
			core = true,
			width = 0.15,
			width1 = 0.6,
			seconds = live,
			hold = 0.7,
			alpha = 0.25,
			emission = 0.35,
			brightness = 1.1,
			segments = 20,
			path = {
				fn = function(u: number): Vector3?
					local h = hip()
					if not h then
						return nil
					end
					local far = 1 - u
					return h.Position - look * far * 7 + side * s * far * 2.2 + UP * far * (0.4 + 0.5 * i)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0.1,
			},
		})
	end
	Fx.stream(
		ctx,
		function(): CFrame?
			local h = hip()
			return if h then CFrame.lookAt(h.Position - look * 7 + UP * 0.8, h.Position) else nil
		end,
		"leafOne",
		c.LEAF,
		90,
		live,
		{
			normal = Enum.NormalId.Front,
			area = V(4, 3, 1),
			spread = 5,
			speed = { 20, 30 },
			life = { 0.2, 0.3 },
			size = { 1.2, 0.7 },
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.1,
		}
	)
	Fx.stream(
		ctx,
		function(): CFrame?
			local h = hip()
			return if h then CFrame.lookAt(h.Position - look * 6 + UP * 0.5, h.Position) else nil
		end,
		"spark",
		PALE,
		70,
		live,
		{
			normal = Enum.NormalId.Front,
			area = V(3.4, 3, 1),
			spread = 4,
			speed = { 26, 36 },
			life = { 0.14, 0.22 },
			size = { 1.8, 0.4 },
			parallel = true,
			squash = -1.4,
			emission = 0.5,
		}
	)
	Fx.beat(ctx, 0.1, function()
		-- both feet push off
		Fx.dust(ctx, Fx.feetOf(ctx) + UP * 0.6, PUFF, 16, 2.4, {
			dir = -look + UP * 0.2,
			yawSpread = 50,
			spread = 8,
			speed = { 14, 28 },
		})
	end)
end

pieces.piercingArrow_burst = function(ctx: Fx.Ctx)
	-- (the bow is in the left hand)
	local at = SgKit.point(ctx.caster, "l") or ctx.at
	if not at then
		return
	end
	local look = Fx.look(ctx)
	Fx.pop(ctx, at + look * 0.8, "hitStar", PALE, 4.2, 0.08)
	Fx.light(ctx, at + look * 2, c.WIND, 14, 1.6, 0.2)
	-- the kick: air thrown back past him
	Fx.spray(ctx, at - look * 2 - UP * 0.5, "smoke", PUFF, 14, {
		dir = -look,
		spread = 22,
		speed = { 12, 34 },
		drag = 4,
		life = { 0.3, 0.55 },
		sizeSeq = ns(0, 0.9, 0.4, 2.2, 1, 3),
		alphaSeq = ns(0, 0.3, 0.4, 0.5, 1, 1),
		rot = { 0, 360 },
		emission = 0,
	})
	Fx.spray(ctx, at - look, "spark", PALE, 14, {
		dir = -look,
		spread = 30,
		speed = { 20, 44 },
		life = { 0.14, 0.26 },
		size = { 1.4, 0.3 },
		parallel = true,
		squash = -1.4,
	})
end

pieces.piercingArrow_lance = function(ctx: Fx.Ctx)
	local g, look, side, length, half, seconds = line(ctx)
	local clock = 0
	local live = seconds + 0.1
	-- the point of the lance; it runs out past the end of the line as it dies
	local function tip(): Vector3
		local far = math.min(length, 5 + clock * SPEED)
		return g + look * far + UP * 1.9
	end
	local function behind(d: number): Vector3
		local p = tip()
		return p - look * math.min(d, math.max(0.5, (p - g):Dot(look) - 1.5))
	end
	-- the head: one great V, as wide as the line and 2.5 high, the same light on it all the way
	local HEAD = 5
	local vanes: { { part: BasePart, up: Vector3, tall: number } } = {}
	for k, up in { side, -side, UP, -UP } do
		local tall = if k <= 2 then half else 1.25
		table.insert(vanes, {
			part = Pool.part(
				"Wedge",
				if k <= 2 then PALE else c.WIND:Lerp(c.LEAF, 0.45),
				V(0.22, tall, HEAD),
				Enum.Material.SmoothPlastic,
				0.05
			),
			up = up,
			tall = tall,
		})
	end
	local function pose(_u: number, t: number): boolean?
		clock = t
		local p = tip()
		for _, vane in vanes do
			local middle = p - look * HEAD / 2 + vane.up * vane.tall / 2
			vane.part.CFrame = CFrame.lookAt(middle, middle + look, vane.up)
			vane.part.Transparency = 0.05 + 0.95 * math.clamp((t - seconds) / (live - seconds), 0, 1)
		end
		return nil
	end
	pose(0, 0)
	SgKit.over(live, pose, function()
		for _, vane in vanes do
			Pool.release(vane.part)
		end
	end)
	-- the wound it leaves in the air, bright from the bow to the head
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", SgKit.WHITE:Lerp(c.HOT, 0.15), {
		core = true,
		width = 0.75,
		width1 = 0.1,
		seconds = live,
		hold = 0.8,
		alpha = 0.05,
		emission = 0.7,
		brightness = 1.25,
		follow = function(): (Vector3?, Vector3?)
			return behind(4), behind(16)
		end,
	})
	-- two winged waves off its edges, out to the line's true edges
	for _, s in { -1, 1 } do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", PALE, {
			core = true,
			width = 1.1,
			width1 = 0.08,
			seconds = live,
			hold = 0.8,
			alpha = 0.05,
			emission = 0.5,
			brightness = 1.2,
			path = {
				fn = function(u: number): Vector3?
					local p = behind(2 + u * 9)
					local out = half * (0.45 + 0.55 * math.sin(u * math.pi / 2))
					return V(p.X, g.Y + 1.9 - 1.2 * u * u, p.Z) + side * s * out
				end,
				u0 = 0,
				u1 = 1,
				grow = 0,
			},
		})
	end
	Fx.stream(
		ctx,
		function(): CFrame?
			return CFrame.lookAt(tip() - look * 3, tip())
		end,
		"spark",
		PALE,
		150,
		seconds,
		{
			normal = Enum.NormalId.Back,
			area = V(half * 2, 2, 5),
			spread = 14,
			speed = { 4, 16 },
			life = { 0.14, 0.26 },
			size = { 2, 0.4 },
			parallel = true,
			squash = -1.5,
			emission = 0.6,
		}
	)
	Fx.light(ctx, g + look * math.min(12, length / 2) + UP * 3, c.WIND, 18, 1.3, 0.3)
end

-- One emitter on the heels of the lance, on the left and the right edge in turn.
pieces.piercingArrow_plough = function(ctx: Fx.Ctx)
	local g, look, side, length, half, seconds = line(ctx)
	local started = 0
	SgKit.over(seconds + 0.05, function(_u: number, t: number)
		started = t
		return nil
	end)
	for _, s in { -1, 1 } do
		local out = side * s
		local function edge(): CFrame?
			local far = math.min(length, 3 + started * SPEED - SgKit.rng:NextNumber(0, 2.5))
			local p = SgKit.ground(g + look * far + out * half) + UP * 0.4
			return CFrame.lookAt(p, p + out + UP * 1.1 + look * 0.35)
		end
		Fx.stream(ctx, edge, "smoke", PUFF, 170, seconds, {
			normal = Enum.NormalId.Front,
			spread = 12,
			speed = { 8, 24 },
			drag = 4,
			life = { 0.4, 0.75 },
			sizeSeq = ns(0, 1.2, 0.35, 3, 1, 4),
			alphaSeq = ns(0, 0.05, 0.4, 0.35, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -60, 60 },
			emission = 0,
		})
		Fx.stream(ctx, edge, if s == 1 then "debris" else "leafOne", if s == 1 then EARTH else c.LEAF, 170, seconds, {
			normal = Enum.NormalId.Front,
			spread = 26,
			speed = { 12, 30 },
			life = { 0.5, 0.9 },
			size = { 1.5, 1 },
			alpha = { 0, 0.4 },
			accel = V(0, -44, 0),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.05,
		})
	end
end

pieces.piercingArrow_ruts = function(ctx: Fx.Ctx)
	local g, look, side, length, half, seconds = line(ctx)
	for _, s in { -1, 1 } do
		-- a dark torn border with the open earth in it, narrowing to nothing at the far end
		local function rut(width: number, color: Color3, up: number)
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, {
				core = true,
				width = width,
				width1 = 0.06,
				seconds = 1.4,
				hold = 0.3,
				alpha = 0.15,
				emission = 0,
				brightness = 1,
				path = {
					fn = function(u: number): Vector3?
						return SgKit.ground(g + look * (2.5 + (length - 2.5) * u) + side * s * half) + UP * up
					end,
					u0 = 0,
					u1 = 1,
					grow = seconds,
				},
			})
		end
		if not ctx.simple then
			rut(0.95, RUT, 0.1)
		end
		rut(0.42, BED, 0.16)
	end
	-- turf standing torn along both, smaller and smaller; thrown up as the head passes
	local each = if ctx.simple then 7 else 3.4
	for i = 1, math.floor((length - 3) / each) do
		local far = 2.5 + each * i
		SgKit.after(far / SPEED, function()
			local list = {}
			for _, s in { -1, 1 } do
				local at = g
					+ look * (far + SgKit.rng:NextNumber(-1.2, 1.2))
					+ side * s * (half + SgKit.rng:NextNumber(0, 0.5))
				table.insert(list, { at = SgKit.ground(at), out = (side * s + look * 0.5).Unit })
			end
			clods(list, 1.5 - 0.7 * far / length, 0.95)
		end)
	end
end

pieces.piercingArrow_end = function(ctx: Fx.Ctx)
	local g, look, _, length, half, seconds = line(ctx)
	SgKit.after(seconds, function()
		local e = SgKit.ground(g + look * length) + UP * 1.6
		Fx.spray(ctx, e, "smoke", PUFF, 18, {
			dir = look + UP * 0.35,
			spread = 34,
			speed = { 14, 40 },
			drag = 4,
			life = { 0.45, 0.8 },
			sizeSeq = ns(0, 1.4, 0.35, 3.4, 1, 4.6),
			alphaSeq = ns(0, 0.1, 0.4, 0.4, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.spray(ctx, e, "spark", PALE, 16, {
			dir = look,
			spread = 32,
			speed = { 24, 50 },
			drag = 3,
			life = { 0.2, 0.35 },
			size = { 1.8, 0.4 },
			parallel = true,
			squash = -1.4,
		})
	end)
	SgKit.after(seconds + 0.2, function()
		local mid = g + look * math.min(length, 26) / 2 + UP * 5
		Fx.spray(ctx, CFrame.lookAt(mid, mid + look), "leafOne", c.LEAF, 26, {
			normal = Enum.NormalId.Bottom,
			area = V(half * 4, 3, math.min(length, 26)),
			spread = 30,
			speed = { 1, 4 },
			accel = V(0, -5, 0),
			life = { 0.8, 1.3 },
			size = { 1.3, 1 },
			alphaSeq = ns(0, 1, 0.15, 0, 0.75, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -220, 220 },
			emission = 0.1,
		})
	end)
end

return { pieces = pieces }
