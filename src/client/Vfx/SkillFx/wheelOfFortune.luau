--!strict
-- Wheel of Fortune's pieces (Data/SkillFx/wheelOfFortune). The motion: 0.14 both hands on the rim, 0.14-0.33 strain, 0.38
-- it gives, 0.50 (hit) it is thrown round to the left, 0.66-0.75 he looks up at it running.

local Fx = require(script.Parent.Parent.SkillFxKit)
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

local R = 5.2 -- the wheel
local AHEAD = 3
local HIGH = 5.6 -- its middle over the ground
local LIFT = 3 -- it climbs off the ground as it runs, clear of what lies ahead
local GIVEN = 40 -- degrees it has turned when the hands let go
local RUN = 0.85 -- seconds it runs
local PAUSE = 0.1 -- it stands
local FLY = 0.36 -- its colours fly

local LOTS = { c.HEAT, c.ICE, c.HEAL } -- blade, wind, spring
local BRASS = c.BRASS

-- Where the wheel's middle is `t` seconds after it is let go (negative: still in the hands), looking along the cast.
local function middle(ctx: Fx.Ctx, t: number): CFrame
	local g = Fx.feetOf(ctx)
	local look = SgKit.facing(ctx.caster)
	local u = math.clamp((t - 0.12) / 0.4, 0, 1)
	local at = g + look * AHEAD + UP * (HIGH + LIFT * u * u * (3 - 2 * u))
	return CFrame.lookAt(at, at + look)
end

-- Its turn (degrees) then.
local function turned(t: number): number
	local u = math.clamp(t / RUN, 0, 1)
	return GIVEN + 1080 * (1 - (1 - u) ^ 2.4)
end

local function spot(frame: CFrame, deg: number, r: number): Vector3
	local a = math.rad(deg)
	return frame:PointToWorldSpace(V(math.cos(a) * r, math.sin(a) * r, 0))
end

-- Draws the wheel: `where()` its frame (nil ends it), `turn()` its turn.
local function wheel(
	ctx: Fx.Ctx,
	where: () -> CFrame?,
	turn: () -> number,
	o: {
		arcs: number,
		spokes: number,
		hold: number,
		grow: number,
		fill: number,
		gift: ((i: number, u: number, p: Vector3) -> Vector3?)?,
	}
)
	for i, lot in LOTS do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", lot, {
			core = true,
			width = 1,
			seconds = o.arcs,
			hold = 1,
			alpha = 0.1,
			emission = 0.5,
			brightness = 1.15,
			path = {
				fn = function(u: number): Vector3?
					local f = where()
					if not f then
						return nil
					end
					local p = spot(f, turn() + i * 120 + 3 + u * 114, R)
					return if o.gift then o.gift(i, u, p) else p
				end,
				u0 = 0,
				u1 = 1,
				grow = o.grow,
			},
		})
		-- its colour fills the third of the wheel
		if not ctx.simple then
			Fx.stream(
				ctx,
				function(): CFrame?
					local f = where()
					if not f then
						return nil
					end
					local deg = turn() + i * 120 + SgKit.rng:NextNumber(12, 108)
					return CFrame.new(spot(f, deg, R * SgKit.rng:NextNumber(0.55, 0.85)))
				end,
				"glow",
				lot,
				55,
				o.fill,
				{
					speed = { 0, 0 },
					life = { 0.07, 0.1 },
					size = { 3.6, 3.2 },
					alpha = { 0.55, 0.85 },
					emission = 0.5,
				}
			)
		end
	end
	if not ctx.simple then
		for i = 1, 5 do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", BRASS, {
				core = true,
				width = 0.24,
				width1 = 0.5,
				seconds = o.spokes,
				hold = o.hold,
				alpha = 0.05,
				emission = 0.45,
				brightness = 1.15,
				follow = function(): (Vector3?, Vector3?)
					local f = where()
					if not f then
						return nil, nil
					end
					local deg = turn() + i * 72
					return spot(f, deg, 0.7), spot(f, deg, R + 0.9)
				end,
			})
		end
	end
	-- (the hub closes when it is let go: the gathering holds no more than a blow may)
	if o.grow > 0 then
		return
	end
	SgKit.standDisc(
		function(): Vector3?
			local f = where()
			return if f then f.Position else nil
		end,
		"ring",
		R * 0.52,
		BRASS,
		{
			seconds = o.spokes,
			normal = SgKit.facing(ctx.caster),
			hold = o.hold,
			alpha = 0.05,
			fadeIn = 0.05,
			edge = true,
		}
	)
end

pieces.wheelOfFortune_strain = function(ctx: Fx.Ctx)
	local live = ctx.seconds
	local start = math.min(0.08, live * 0.2)
	SgKit.after(start, function()
		local span = live - start
		local now = timer(span + 0.05)
		local function before(): number
			return now() + start - live
		end
		local function where(): CFrame?
			return if Fx.cut(ctx) then nil else middle(ctx, before())
		end
		-- it creaks under the strain, then gives
		local function turn(): number
			local left = -before()
			if left > 0.12 then
				return 4 * math.sin(now() * 38) * math.clamp(now() / 0.1, 0, 1)
			end
			local u = 1 - left / 0.12
			return GIVEN * u * u
		end
		wheel(ctx, where, turn, { arcs = span + 0.04, spokes = span + 0.04, hold = 1, grow = 0.16, fill = span - 0.06 })
		-- dust of the rim grinding on the ground
		local g = Fx.feetOf(ctx) + SgKit.facing(ctx.caster) * AHEAD
		SgKit.after(0.08, function()
			Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.5), "smoke", c.DUST, 34, span - 0.1, {
				area = V(4, 0.2, 1.5),
				speed = { 1, 4 },
				life = { 0.3, 0.5 },
				size = { 1, 2.2 },
				alpha = { 0.5, 1 },
				rot = { 0, 360 },
				emission = 0,
			})
		end)
		Fx.gather(ctx, where, "spark", BRASS, 7, 60, math.max(0.05, span - 0.12), {
			life = { 0.16, 0.26 },
			size = { 1.5, 0.5 },
			parallel = true,
		})
	end)
end

pieces.wheelOfFortune_throw = function(ctx: Fx.Ctx)
	local f = middle(ctx, 0)
	local g = SgKit.ground(f.Position)
	Fx.light(ctx, f.Position, BRASS, 28, 1.8, 0.5)
	-- sparks along the way the rim is thrown: down at the left, up at the right
	for _, sign in { -1, 1 } do
		Fx.spray(ctx, f.Position + f.RightVector * sign * R, "spark", c.HOT, 14, {
			dir = f.UpVector * sign + f.RightVector * sign * 0.35,
			spread = 14,
			speed = { 16, 34 },
			drag = 2,
			life = { 0.25, 0.45 },
			size = { 2.2, 0.4 },
			parallel = true,
		})
	end
	Fx.ring(ctx, g + UP * 0.5, "smoke", c.DUST, 22, 20, {
		drag = 4,
		life = { 0.45, 0.8 },
		sizeSeq = ns(0, 1, 1, 3),
		alphaSeq = ns(0, 0.35, 0.5, 0.55, 1, 1),
		rot = { 0, 360 },
		emission = 0.05,
	})
end

pieces.wheelOfFortune_spin = function(ctx: Fx.Ctx)
	local gone = RUN + PAUSE + 0.62
	local now = timer(gone)
	local home = { middle(ctx, 0), middle(ctx, 9) }
	-- (it stays where it was thrown, wherever the caster walks) pale and empty at the end it tips over
	local function where(): CFrame
		local t = now()
		local u = math.clamp((t - 0.12) / 0.4, 0, 1)
		local f = home[1]:Lerp(home[2], u * u * (3 - 2 * u))
		local fall = math.clamp((t - RUN - PAUSE - 0.1) / 0.5, 0, 1)
		return f * CFrame.new(0, -2.5 * fall * fall, 0) * CFrame.Angles(-0.9 * fall * fall, 0, 0)
	end
	local function turn(): number
		return turned(now())
	end
	-- after the pause each arc comes off the rim and flies to the caster, one end first
	local chest = SgKit.follow(ctx.caster, "chest")
	local function gift(i: number, u: number, p: Vector3): Vector3?
		local k = (now() - RUN - PAUSE - (i - 1) * 0.05) / FLY
		if k <= 0 then
			return p
		end
		local to = chest()
		if not to then
			return nil
		end
		local q = math.clamp(k * 1.5 - (1 - u) * 0.5, 0, 1)
		local swing = (p - home[2].Position) * 0.5 + UP * 1.5
		return p:Lerp(to.Position, q * q) + swing * math.sin(q * math.pi)
	end
	wheel(ctx, where, turn, {
		arcs = RUN + PAUSE + FLY + 0.1,
		spokes = gone,
		hold = 0.65,
		grow = 0,
		fill = RUN + PAUSE - 0.05,
		gift = gift,
	})
	-- the pointer on top: a click of light as a spoke goes by, further and further apart
	local last, quiet = math.floor(GIVEN / 72), 0
	SgKit.over(RUN, function(_u: number, t: number): boolean?
		local n = math.floor(turned(t) / 72)
		if n ~= last and t - quiet > 0.075 then
			last, quiet = n, t
			local f = where()
			Fx.pop(ctx, f.Position + UP * (R + 1.2), "hitStar", c.HOT, 3, 0.08, { exact = true })
		end
		return nil
	end)
	-- sparks thrown off the running rim
	Fx.stream(
		ctx,
		function(): CFrame?
			local a = SgKit.rng:NextNumber(0, 360)
			local f = where()
			local p = spot(f, a, R + 0.3)
			return CFrame.lookAt(p, spot(f, a + 40, R + 2.6))
		end,
		"spark",
		c.HOT,
		90,
		RUN * 0.7,
		{
			normal = Enum.NormalId.Front,
			spread = 6,
			speed = { 14, 24 },
			drag = 2,
			life = { 0.2, 0.35 },
			size = { 1.8, 0.4 },
			parallel = true,
		}
	)
	SgKit.after(RUN, function()
		-- it stands: the flash of the stop
		Fx.pop(ctx, where().Position, "rays", c.HOT, 13, 0.12, { emission = 0.7 })
	end)
	SgKit.after(RUN + PAUSE + 0.25, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				return CFrame.new(spot(where(), SgKit.rng:NextNumber(0, 360), R * SgKit.rng:NextNumber(0.2, 1)))
			end,
			"foilOne",
			SgKit.WHITE,
			55,
			0.3,
			{
				speed = { 1, 4 },
				accel = V(0, -12, 0),
				life = { 0.6, 1 },
				size = { 0.9, 0.6 },
				alphaSeq = ns(0, 0.05, 0.7, 0.2, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -260, 260 },
			}
		)
	end)
end

-- The three colours reach `who`: light runs up the body where they land. To an ally they fly as ribbons of their own (the
-- caster gets the arcs of the wheel itself).
local function give(ctx: Fx.Ctx, who: Model?, fly: boolean)
	local home = middle(ctx, 9)
	local chest = SgKit.follow(who, "chest")
	SgKit.after(RUN + PAUSE, function()
		for i, lot in LOTS do
			local from = spot(home, turned(RUN) + i * 120 + 60, R)
			local swing = (from - home.Position) * 0.7 + UP * 2
			SgKit.after((i - 1) * 0.05, function()
				if not fly then
					return
				end
				SgKit.ribbon(
					function(u: number): Vector3?
						local to = chest()
						if not to then
							return nil
						end
						return from:Lerp(to.Position, u * u) + swing * math.sin(u * math.pi)
					end,
					FLY,
					lot,
					{
						beams = 1,
						band = 0.1,
						width = 1.1,
						life = 0.3,
						emission = 0.55,
						brightness = 1.2,
						head = 0.25,
					}
				)
			end)
			SgKit.after((i - 1) * 0.05 + FLY, function()
				local at = chest()
				if at then
					Fx.spray(ctx, at.Position - UP * 1.6, "spark", lot, 9, {
						area = V(3, 1, 3),
						dir = UP,
						spread = 10,
						speed = { 6, 14 },
						drag = 1,
						life = { 0.5, 0.95 },
						size = { 2.2, 0.4 },
						parallel = true,
						emission = 0.6,
					})
				end
			end)
		end
	end)
end

pieces.wheelOfFortune_gift = function(ctx: Fx.Ctx)
	give(ctx, ctx.caster, false)
	SgKit.after(RUN + PAUSE + FLY + 0.04, function()
		local at = SgKit.point(ctx.caster, "chest")
		if at then
			Fx.spray(ctx, at, "glow", BRASS, 1, {
				speed = { 0, 0 },
				life = { 0.6, 0.6 },
				sizeSeq = ns(0, 5, 0.3, 7.5, 1, 8),
				alphaSeq = ns(0, 0.35, 0.4, 0.55, 1, 1),
				exact = true,
				emission = 0.5,
			})
			Fx.light(ctx, at + UP, BRASS, 18, 1.6, 0.6)
		end
	end)
end

pieces.wheelOfFortune_share = function(ctx: Fx.Ctx)
	if ctx.target and ctx.target ~= ctx.caster then
		give(ctx, ctx.target, true)
	end
end

pieces.wheelOfFortune_doom = function(ctx: Fx.Ctx)
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	local roll = ctx.skill and ctx.skill.roll
	local r = (roll and tonumber(roll.enemyRadius)) or 15
	local grey = c.ARC_DEEP:Lerp(c.ASH, 0.55)
	SgKit.after(RUN, function()
		SgKit.disc(g, "dustRing", r * 1.1, grey, {
			seconds = 0.9,
			from = 0.1,
			grow = 0.55,
			fadeIn = 0.03,
			alpha = 0.1,
			lift = 0.2,
		})
		Fx.ring(ctx, g + UP * 0.7, "smoke", grey, 34, r * 3.6, {
			drag = 3.4,
			life = { 0.6, 1.1 },
			sizeSeq = ns(0, 1.4, 0.4, 3, 1, 4),
			alphaSeq = ns(0, 0.3, 0.4, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.ring(ctx, g + UP * 0.8, "spark", c.STORM_VIOLET, 20, r * 3.4, {
			drag = 3,
			life = { 0.35, 0.5 },
			size = { 2.4, 0.6 },
			parallel = true,
			emission = 0.4,
		})
	end)
end

return { pieces = pieces }
