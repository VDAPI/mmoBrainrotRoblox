--!strict
-- Wheel of Fortune's pieces (Data/SkillFx/wheelOfFortune). The motion: 0.14 both hands on the rim, 0.14-0.33 strain, 0.38
-- it gives, 0.50 (hit) it is thrown round to the left, 0.66-0.75 he looks up at it running.

local Clock = require(script.Parent.Parent.Clock)
local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)
local Textures = require(script.Parent.Parent.Textures)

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
local STAGGER = 0.07 -- one after another

local LOTS = { Color3.fromHex("#E8711C"), Color3.fromHex("#2F86DE"), Color3.fromHex("#2EAE5A") } -- blade, wind, spring
local BRASS = c.BRASS
local BRASS_DARK = c.GOLD_DEEP:Lerp(c.ASH, 0.45) -- the rim and the spokes: metal lit like the scene, not light
local RIVETS = 10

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

-- One pooled emitter dressed by hand, for what SgKit's sprays cannot do: single particles left at (or thrown from) places
-- of their own by one emitter, or held to a moving frame. `put(holder, e)` emits; `follow` (optional) moves the holder.
local function emitter(
	key: string,
	color: Color3,
	seconds: number,
	o: {
		size: NumberSequence,
		alpha: NumberSequence,
		life: number,
		to: Color3?,
		speed: number?,
		accel: Vector3?,
		emission: number,
		squash: number?,
		zOffset: number?,
		locked: boolean?,
		along: boolean?, -- turned along its flight
	},
	put: (holder: BasePart, e: ParticleEmitter) -> (),
	follow: ((t: number) -> CFrame?)?,
	each: ((holder: BasePart, e: ParticleEmitter, t: number) -> ())?
)
	if Pool.inViewport() then
		return
	end
	local holder = Pool.holder("emitter", key)
	local e = if holder then Pool.child(holder) else nil
	if not holder or not e or not e:IsA("ParticleEmitter") then
		if holder then
			Pool.releaseHolder(holder)
		end
		return
	end
	local h: BasePart, em: ParticleEmitter = holder, e
	h.Size = Vector3.one * 0.2
	Textures.particle(em, key, o.emission)
	em.Color = ColorSequence.new(color, o.to or color)
	em.Lifetime = NumberRange.new(o.life)
	em.Speed = NumberRange.new(o.speed or 0)
	em.SpreadAngle = Vector2.zero
	em.Acceleration = o.accel or Vector3.zero
	em.Drag = 0
	em.Size = o.size
	em.Transparency = o.alpha
	em.EmissionDirection = Enum.NormalId.Front
	em.Orientation = if o.along
		then Enum.ParticleOrientation.VelocityParallel
		else Enum.ParticleOrientation.FacingCamera
	em.Squash = NumberSequence.new(o.squash or 0)
	em.Rotation = NumberRange.new(0)
	em.RotSpeed = NumberRange.new(0)
	em.ZOffset = o.zOffset or 0
	em.Brightness = 1
	em.LightEmission = o.emission
	em.LightInfluence = if o.emission > 0 then 0 else 1
	em.VelocityInheritance = 0
	em.LockedToPart = o.locked == true
	em.TimeScale = if Clock.frozen() then 0 else 1
	local first = if follow then follow(0) else nil
	if first then
		h.CFrame = first
	end
	put(h, em)
	local done = false
	local function finish()
		if not done then
			done = true
			em:Clear()
			em.LockedToPart = false
			Pool.releaseHolder(h)
		end
	end
	SgKit.over(seconds, function(_u: number, t: number): boolean?
		if follow then
			local f = follow(t)
			if not f then
				finish()
				return false
			end
			h.CFrame = f
		end
		if each then
			each(h, em, t)
		end
		return nil
	end, finish)
end

local function spot(frame: CFrame, deg: number, r: number): Vector3
	local a = math.rad(deg)
	return frame:PointToWorldSpace(V(math.cos(a) * r, math.sin(a) * r, 0))
end

-- What lies on the rim is lifted off it by `by` studs on the side it is seen from (flat beams in one plane would cut
-- through each other).
local function lifted(frame: CFrame, by: number): CFrame
	local camera = workspace.CurrentCamera
	local side = if camera and frame:PointToObjectSpace(camera.CFrame.Position).Z < 0 then -1 else 1
	return frame * CFrame.new(0, 0, side * by)
end

-- Ten rivets on the rim, by one emitter: each is set anew every 0.04 s where the wheel has turned to.
local function rivets(where: () -> CFrame?, turn: () -> number, seconds: number)
	local set = -1
	emitter(
		"glow",
		c.HOT,
		seconds,
		{
			size = ns(0, 1.15, 1, 1.15),
			alpha = ns(0, 0, 0.7, 0.1, 1, 0.6),
			life = 0.055,
			emission = 0.7,
			zOffset = 0.8,
		},
		function() end,
		nil,
		function(h: BasePart, e: ParticleEmitter, t: number)
			local n = math.floor(t / 0.04)
			local f = where()
			if n == set or not f then
				return
			end
			set = n
			for i = 1, RIVETS do
				h.CFrame = CFrame.new(spot(f, turn() + i * 360 / RIVETS, R + 0.75))
				e:Emit(1)
			end
		end
	)
end

type Gift = (i: number, u: number, p: Vector3) -> Vector3?

-- Draws the wheel: a rim of dark brass and, inside it and never over it (from the side they would cut
-- through each other in stripes), three fields of deep colour; six spokes, a
-- hub. `where()` its frame (nil ends it), `turn()` its turn; `gift` bends the points of a field once it leaves the rim.
local function wheel(
	ctx: Fx.Ctx,
	where: () -> CFrame?,
	turn: () -> number,
	o: {
		fields: number,
		frame: number,
		hold: number,
		grow: number,
		fill: number,
		nails: number,
		gift: Gift?,
	}
)
	local function arc(
		from: number,
		span: number,
		tint: Color3,
		width: number,
		r: number,
		seconds: number,
		lot: number?
	)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", tint, {
			core = true,
			width = width,
			seconds = seconds,
			hold = if lot then 1 else o.hold,
			alpha = 0.03,
			emission = if lot then 0.2 else 0.08,
			brightness = if lot then 1.1 else 0.95,
			path = {
				fn = function(u: number): Vector3?
					local f = where()
					if not f then
						return nil
					end
					local p = spot(f, turn() + from + u * span, r)
					return if lot and o.gift then o.gift(lot, u, p) else p
				end,
				u0 = 0,
				u1 = 1,
				grow = o.grow,
			},
		})
	end
	for i = 0, 1 do
		arc(i * 180, 180.5, BRASS_DARK, 0.62, R + 0.75, o.frame)
	end
	for i, lot in LOTS do
		arc(i * 120 + 3, 114, lot, 0.9, R, o.fields, i)
		-- its light fills the third of the wheel
		if not ctx.simple then
			Fx.stream(
				ctx,
				function(): CFrame?
					local f = where()
					if not f then
						return nil
					end
					local deg = turn() + i * 120 + SgKit.rng:NextNumber(12, 108)
					return CFrame.new(spot(f, deg, R * SgKit.rng:NextNumber(0.5, 0.75)))
				end,
				"glow",
				lot,
				50,
				o.fill,
				{
					speed = { 0, 0 },
					life = { 0.07, 0.1 },
					size = { 3.6, 3.2 },
					alpha = { 0.6, 0.85 },
					emission = 0.5,
				}
			)
		end
	end
	-- three bars through the hub are its six spokes
	for i = 1, if ctx.simple then 2 else 3 do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", BRASS_DARK, {
			core = true,
			width = 0.42,
			seconds = o.frame,
			hold = o.hold,
			alpha = 0.03,
			emission = 0.08,
			brightness = 0.95,
			follow = function(): (Vector3?, Vector3?)
				local f = where()
				if not f then
					return nil, nil
				end
				local deg = turn() + 5 + i * 60
				return spot(f, deg, -R - 0.5), spot(f, deg, R + 0.5)
			end,
		})
	end
	if o.nails > 0 and not ctx.simple then
		rivets(where, turn, o.nails)
	end
	-- (the hub closes when it is let go: the gathering holds no more than a blow may)
	if o.grow > 0 then
		return
	end
	local function hub(): Vector3?
		local f = where()
		return if f then f.Position else nil
	end
	-- (one particle held to the middle: a hub is round from every side)
	emitter("ring", BRASS, o.frame, {
		size = ns(0, 3.4, 1, 3.4),
		alpha = ns(0, 0, o.hold, 0, 1, 1),
		life = o.frame + 0.05,
		emission = 0.5,
		zOffset = 0.7,
		locked = true,
	}, function(_h: BasePart, e: ParticleEmitter)
		e:Emit(1)
	end, function(): CFrame?
		local p = hub()
		return if p then CFrame.new(p) else nil
	end)
	-- the bright outer edge of the fields
	SgKit.standDisc(hub, "ring", R + 1.08, c.HOT, {
		seconds = o.fill + 0.15,
		normal = SgKit.facing(ctx.caster),
		hold = 0.9,
		alpha = 0.3,
		edge = true,
	})
end

-- A comet's head: 1.5 studs of light, pale in its middle.
local function head(ctx: Fx.Ctx, lot: Color3, at: () -> Vector3?, seconds: number)
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = at()
			return if p then CFrame.new(p) else nil
		end,
		"glow",
		lot,
		75,
		seconds,
		{
			colorSeq = Fx.cs(c.HOLY_CREAM, lot, lot, 0.3),
			speed = { 0, 1 },
			life = { 0.07, 0.1 },
			size = { 3, 2.2 },
			locked = true,
			alpha = { 0.05, 1 },
			exact = true,
			emission = 0.65,
			zOffset = 0.5,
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
		wheel(
			ctx,
			where,
			turn,
			{ fields = span + 0.04, frame = span + 0.04, hold = 1, grow = 0.16, fill = span - 0.06, nails = 0 }
		)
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
	local gone = RUN + PAUSE + 0.66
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
	-- after the pause each field comes off the rim as the tail of a comet and flies to the caster, one end first; the brass
	-- stays, tips over and fades
	local chest = SgKit.follow(ctx.caster, "chest")
	local function gift(i: number, u: number, p: Vector3): Vector3?
		local k = (now() - RUN - PAUSE - (i - 1) * STAGGER) / FLY
		if k <= 0 then
			return p
		end
		local to = chest()
		if not to then
			return nil
		end
		local q = math.clamp(k * 1.45 - (1 - u) * 0.45, 0, 1)
		local swing = (p - home[2].Position) * 0.6 + UP * 1.5
		return p:Lerp(to.Position, q * q) + swing * math.sin(q * math.pi)
	end
	wheel(ctx, where, turn, {
		fields = RUN + PAUSE + FLY + STAGGER * 2 + 0.03,
		frame = gone,
		hold = 0.6,
		grow = 0,
		fill = RUN - 0.05,
		nails = RUN + PAUSE + 0.1,
		gift = gift,
	})
	-- the heads of the three comets
	for i, lot in LOTS do
		SgKit.after(RUN + PAUSE + (i - 1) * STAGGER, function()
			head(ctx, lot, function(): Vector3?
				return gift(i, 1, spot(lifted(where(), 0.6), turn() + i * 120 + 117, R))
			end, FLY * 0.69)
		end)
	end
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
		-- it stands: the whole wheel flashes, then PAUSE of silence
		Fx.pop(ctx, where().Position, "rays", c.HOT, 13, 0.08, { emission = 0.7 })
		Fx.pop(ctx, where().Position, "glow", c.HOLY_CREAM, 15, 0.08, { emission = 0.6, alphaSeq = ns(0, 0.3, 1, 0.8) })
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

-- The three colours reach `who`: light runs up the body where they land. To an ally they fly as comets of their own (the
-- caster gets the fields of the wheel itself).
local function give(ctx: Fx.Ctx, who: Model?, fly: boolean)
	local home = middle(ctx, 9)
	local chest = SgKit.follow(who, "chest")
	SgKit.after(RUN + PAUSE, function()
		for i, lot in LOTS do
			local from = spot(home, turned(RUN) + i * 120 + 60, R)
			local swing = (from - home.Position) * 0.75 + UP * 2
			SgKit.after((i - 1) * STAGGER, function()
				if not fly then
					return
				end
				local function course(u: number): Vector3?
					local to = chest()
					return if to then from:Lerp(to.Position, u * u) + swing * math.sin(u * math.pi) else nil
				end
				local started = Clock.now()
				local function front(): number
					return (Clock.now() - started) / FLY
				end
				SgKit.beam(from, from, "trailSoft", lot, {
					core = true,
					width = 0.1,
					width1 = 1.1,
					seconds = FLY + 0.12,
					hold = 0.8,
					alpha = 0.1,
					emission = 0.5,
					brightness = 1.15,
					path = {
						fn = function(u: number): Vector3?
							return course(math.clamp(front() - (1 - u) * 0.45, 0.01 * u, 1))
						end,
						u0 = 0,
						u1 = 1,
						grow = 0,
					},
				})
				head(ctx, lot, function(): Vector3?
					return course(math.clamp(front(), 0, 1))
				end, FLY)
			end)
			SgKit.after((i - 1) * STAGGER + FLY, function()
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
	SgKit.after(RUN + PAUSE + FLY + STAGGER, function()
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
