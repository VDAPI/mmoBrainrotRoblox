--!strict
-- The Cleric's skill signatures (owner 2026-12-08: "każda umiejętność inna, dużo particli, nie kwadraty"): the
-- `sgc` pieces named in Data/SkillVfx (castFx while the cast gathers, releaseFx when it is let go, impact lists
-- when the blow lands), described in Data/SgVfxCleric, registered through Vfx/LmPieces. Built only from Vfx/SgKit:
-- textured particles, beams, trails on invisible carriers and glowing ground images.
-- The class's look: light from above and from the hands, holy gold, healing green and pure white. Heals are soft and
-- uplifting (motes rising, gentle spirals, a slow bloom), offensive light is sharp and judging (columns and blades
-- striking down, blinding flares, star sparks). Every skill has its own body piece (its shape); the shared cores (a
-- sharp star flare, a soft bloom, a sunburst of rays) and trails (rising motes, drifting feathers, golden embers,
-- shimmering dust of light) take the skill's colour and size.

local Clock = require(script.Parent.Clock)
local LmTypes = require(script.Parent.LmTypes)
local SgKit = require(script.Parent.SgKit)

type Ctx = LmTypes.Ctx
type Piece = LmTypes.Piece
type Follow = SgKit.Follow
type EmitOpts = SgKit.EmitOpts

local kp = SgKit.kp
local rng = SgKit.rng
local WHITE = SgKit.WHITE
local GOLD = Color3.fromHex("#FFD36B")
local PALE = Color3.fromHex("#FFF4D6")
local GREEN = Color3.fromHex("#7CF29A")
local LEAF = Color3.fromHex("#9BE36A")
local AMBER = Color3.fromHex("#FFAA3C")
-- (Studio round 11: the Hammer of Heaven's head "still not gold in the middle": the holy colour #FFE7A0 a third of the way
-- to GOLD is a pale cream, and a 4-stud glow of it at Brightness 1.5 clipped to blue-white under bloom) a deep gold.
-- (Studio round 12: "pale gold, butter: the bloom lifts it", six gold layers of added light piled up) a deeper amber
-- gold, the wide layers with less added light (a body of colour), no white in the bars
local DEEP_GOLD = Color3.fromRGB(245, 168, 48)
local EMBER = Color3.fromHex("#FF9A3C")
local SHADOW = Color3.fromHex("#3B3150")
local UP = Vector3.yAxis

local pieces: { [string]: Piece } = {}

-- Helpers -------------------------------------------------------------------------------------------------------

-- A NumberSequence from (time, value) pairs.
local function ns(...: number): NumberSequence
	local args = { ... }
	local keys = {}
	for i = 1, #args - 1, 2 do
		table.insert(keys, kp(args[i], args[i + 1]))
	end
	return NumberSequence.new(keys)
end

-- Whether the cast was cut short (a fizzle, the caster's death).
local function cut(ctx: Ctx): boolean
	local cancelled = ctx.cancelled
	return cancelled ~= nil and cancelled()
end

local function gone(model: Model?): boolean
	return model == nil or model.Parent == nil
end

-- The hand a heal gathers in (SkillVfx `launch` is only for projectiles: the rest gather at the weapon's tip).
local HANDS: { [string]: string } = { heal = "l", purify = "l", renew = "both", miracle = "both" }

-- The live gathering hand / tip of a cast (nil once cut short or the caster is gone: the stream stops).
local function hand(ctx: Ctx): Follow
	local where = HANDS[ctx.skill.id]
	return function(): CFrame?
		if cut(ctx) or gone(ctx.caster) then
			return nil
		end
		local launch = ctx.launch
		local p = if where
			then SgKit.point(ctx.caster, where)
			elseif launch then launch()
			else SgKit.point(ctx.caster, "tip")
		return if p then CFrame.new(p) else nil
	end
end

-- A model's point as a Follow that also ends when the cast is cut short.
local function castPoint(ctx: Ctx, model: Model?, where: string, offset: Vector3?): Follow
	return function(): CFrame?
		if cut(ctx) then
			return nil
		end
		local p = SgKit.point(model, where)
		return if p then CFrame.new(p + (offset or Vector3.zero)) else nil
	end
end

-- A fixed point as a Follow that ends when the cast is cut short.
local function castFixed(ctx: Ctx, p: Vector3): Follow
	local f = CFrame.new(p)
	return function(): CFrame?
		return if cut(ctx) then nil else f
	end
end

-- Calls the stops once the cast is cut short (ground images and anything else that does not watch it itself).
local function onCut(ctx: Ctx, stops: { () -> () })
	SgKit.over(ctx.seconds + 0.2, function(): boolean?
		if cut(ctx) then
			for _, stop in stops do
				stop()
			end
			return false
		end
		return nil
	end)
end

-- A path that ends when the cast is cut short.
local function guarded(ctx: Ctx, path: (u: number) -> Vector3?): (u: number) -> Vector3?
	return function(u: number): Vector3?
		if cut(ctx) then
			return nil
		end
		return path(u)
	end
end

-- The centre of a model, else a fixed point.
local function centreOr(model: Model?, fallback: Vector3): () -> Vector3?
	local live = SgKit.centreOf(model)
	return function(): Vector3?
		return live() or (if model then nil else fallback)
	end
end

-- An emitter riding round a circle (`plane` turns the circle: identity = flat over the ground) while it pours: one
-- holder draws a whole ring of motes.
local function orbit(
	centre: () -> Vector3?,
	radius: number,
	turnsPerSecond: number,
	key: string,
	color: Color3,
	rate: number,
	seconds: number,
	opts: EmitOpts?,
	plane: CFrame?
): () -> ()
	local started = Clock.now()
	local phase = rng:NextNumber(0, math.pi * 2)
	return SgKit.stream(function(): CFrame?
		local c = centre()
		if not c then
			return nil
		end
		local a = phase + (Clock.now() - started) * turnsPerSecond * math.pi * 2
		local offset = Vector3.new(math.cos(a) * radius, 0, math.sin(a) * radius)
		if plane then
			offset = plane:VectorToWorldSpace(offset)
		end
		return CFrame.new(c + offset)
	end, key, color, rate, seconds, opts)
end

-- A quadratic Bezier a -> b through the pull of c.
local function bezier(a: Vector3, c: Vector3, b: Vector3, u: number): Vector3
	local v = 1 - u
	return a * v * v + c * 2 * v * u + b * u * u
end

-- The flat facing of a blow (ctx.frame, else the caster's).
local function look(ctx: Ctx): Vector3
	local frame = ctx.frame
	if frame then
		local flat = SgKit.flat(frame.LookVector)
		if flat.Magnitude > 0.05 then
			return flat.Unit
		end
	end
	return SgKit.facing(ctx.caster)
end

local function rightOf(dir: Vector3): Vector3
	local r = dir:Cross(UP)
	return if r.Magnitude > 1e-3 then r.Unit else Vector3.xAxis
end

-- A soft glow in the hand that swells while the cast gathers (locked to the moving hand).
local function handGlow(follow: Follow, color: Color3, size: number, seconds: number, simple: boolean)
	SgKit.stream(follow, "glow", color:Lerp(WHITE, 0.35), 16, seconds, {
		locked = true,
		speed = { 0, 0 },
		life = { 0.18, 0.28 },
		sizeSeq = ns(0, size * 0.5, 0.5, size, 1, size * 0.7),
		alphaSeq = ns(0, 0.5, 0.4, 0.3, 1, 1),
		simple = simple,
		exact = true,
	})
end

-- Motes converging on the hand with its glow (the usual gathering of a spell).
local function handGather(ctx: Ctx, key: string, color: Color3, radius: number, rate: number, size: number)
	local follow = hand(ctx)
	SgKit.gather(follow, key, color:Lerp(WHITE, 0.2), radius, rate, ctx.seconds, {
		size = { size, 0.05 },
		alpha = { 0.5, 0 },
		simple = ctx.simple,
	})
	handGlow(follow, color, size * 3.5, ctx.seconds, ctx.simple)
end

-- Glints streaming off the weapon while the blow winds up.
local function tipGlint(ctx: Ctx, color: Color3, rate: number)
	SgKit.stream(hand(ctx), "star", color:Lerp(WHITE, 0.4), rate, ctx.seconds, {
		speed = { 0.5, 2 },
		life = { 0.25, 0.45 },
		size = { 0.55, 0 },
		rot = { 0, 360 },
		rotSpeed = { -180, 180 },
		drag = 2,
		simple = ctx.simple,
	})
end

-- A glowing ground image under the caster that grows while the cast gathers and goes out when it is cut short.
local function runeUnder(ctx: Ctx, key: string, radius: number, color: Color3, spin: number)
	local feet = SgKit.point(ctx.caster, "feet")
	if not feet then
		return
	end
	local caster = ctx.caster
	local stop = SgKit.disc(feet, key, radius, color, {
		seconds = ctx.seconds + 0.35,
		from = 0.25,
		grow = 0.7,
		alpha = 0.15,
		spin = spin,
		follow = function(): Vector3?
			return SgKit.point(caster, "feet")
		end,
	})
	onCut(ctx, { stop })
end

-- Motes rising from the caster's feet while the cast gathers.
local function feetMotes(ctx: Ctx, key: string, color: Color3, rate: number, area: number)
	SgKit.stream(
		castPoint(ctx, ctx.caster, "feet", Vector3.new(0, 0.3, 0)),
		key,
		color:Lerp(WHITE, 0.25),
		rate,
		ctx.seconds,
		{
			area = Vector3.new(area, 0.2, area),
			speed = { 2, 4.5 },
			spread = 12,
			life = { 0.6, 1 },
			size = { 0.35, 0 },
			accel = Vector3.new(0, 2, 0),
			simple = ctx.simple,
		}
	)
end

-- Wings of feathers and light behind a model: three rows of glowing arcs a side, the top ones dropping feathers.
local function wings(model: Model?, color: Color3, simple: boolean)
	local root = SgKit.root(model)
	if not root then
		return
	end
	local rows = if simple then 1 else 3
	for side = -1, 1, 2 do
		for row = 0, rows - 1 do
			local function path(u: number): Vector3?
				local r = SgKit.root(model)
				if not r then
					return nil
				end
				local cf = r.CFrame
				local shoulder = cf:PointToWorldSpace(Vector3.new(side * 0.4, 1.3 - row * 0.25, 0.8))
				local pull = cf:PointToWorldSpace(Vector3.new(side * 2.4, 4.4 - row * 1.1, 1.3))
				local tip = cf:PointToWorldSpace(Vector3.new(side * (5.4 - row * 0.9), 3.8 - row * 1.6, 1.9))
				return bezier(shoulder, pull, tip, u)
			end
			SgKit.ribbon(path, 0.38 + row * 0.06, color:Lerp(WHITE, 0.3 + row * 0.15), {
				width = 0.9 - row * 0.2,
				life = 1.1,
				key = "trailSoft",
				ease = Enum.EasingStyle.Quad,
				simple = simple,
				emit = if row == 0 then "feather" else nil,
				rate = 70,
				emitOpts = {
					speed = { 0.2, 1 },
					life = { 1.2, 1.9 },
					size = { 0.7, 0.4 },
					alphaSeq = ns(0, 0.1, 0.7, 0.3, 1, 1),
					rot = { 0, 360 },
					rotSpeed = { -60, 60 },
					accel = Vector3.new(0, -1.2, 0),
					drag = 1.5,
					simple = simple,
				},
			})
		end
	end
end

-- Shared cores ------------------------------------------------------------------------------------------------------

-- A sharp golden star flare: the judging hit of offensive light (the white-hot core, a jagged star, flying stars).
pieces.sgcFlare = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s = math.clamp(ctx.scale, 0.6, 2)
	local gold = ctx.color:Lerp(GOLD, 0.4)
	SgKit.core(at, gold, 3.4 * s, 0.22, ctx.simple)
	SgKit.spray(at, "hitStar", gold:Lerp(WHITE, 0.4), 1, {
		exact = true,
		speed = { 0, 0 },
		life = { 0.16, 0.2 },
		sizeSeq = ns(0, 1.5 * s, 0.3, 5.5 * s, 1, 6.5 * s),
		alphaSeq = ns(0, 0, 0.5, 0.2, 1, 1),
		rot = { 0, 360 },
		zOffset = 1.5,
	})
	if not ctx.simple then
		SgKit.spray(at, "star", gold, 12, {
			speed = { 8, 18 },
			drag = 6,
			life = { 0.3, 0.55 },
			size = { 0.7 * s, 0 },
			rot = { 0, 360 },
			rotSpeed = { -240, 240 },
		})
		SgKit.flash(at, gold, 14 * s, 3, 0.2)
	end
end

-- A soft bloom: a slow swelling glow and a few twinkles drifting up (heals and blessings).
pieces.sgcBloom = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s = math.clamp(ctx.scale, 0.6, 2)
	local soft = ctx.color:Lerp(WHITE, 0.35)
	SgKit.spray(at, "glow", soft, 2, {
		exact = true,
		speed = { 0, 0 },
		life = { 0.5, 0.6 },
		sizeSeq = ns(0, 1.5 * s, 0.35, 5.5 * s, 1, 7 * s),
		alphaSeq = ns(0, 0.6, 0.3, 0.35, 1, 1),
	})
	SgKit.spray(at, "glow", WHITE, 1, {
		exact = true,
		speed = { 0, 0 },
		life = { 0.3, 0.3 },
		sizeSeq = ns(0, 1 * s, 0.3, 2.6 * s, 1, 3 * s),
		alphaSeq = ns(0, 0.2, 1, 1),
		zOffset = 1,
	})
	if not ctx.simple then
		SgKit.spray(at, "star", soft, 10, {
			area = Vector3.new(2.5, 2.5, 2.5) * s,
			speed = { 0.5, 2 },
			spread = 40,
			accel = Vector3.new(0, 2.5, 0),
			life = { 0.6, 1 },
			sizeSeq = ns(0, 0, 0.3, 0.55 * s, 1, 0),
			rot = { 0, 360 },
			rotSpeed = { -90, 90 },
		})
		SgKit.flash(at, ctx.color, 12 * s, 1.6, 0.45)
	end
end

-- A sunburst: a turning star of rays round a white core (blows and blessings of the whole area).
pieces.sgcSunFlash = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local size = math.clamp(ctx.radius * 0.55, 3, 8) * math.clamp(ctx.scale, 0.7, 1.6)
	local tone = ctx.color:Lerp(WHITE, 0.25)
	SgKit.spray(at, "rays", tone, 1, {
		exact = true,
		speed = { 0, 0 },
		life = { 0.32, 0.38 },
		sizeSeq = ns(0, size * 0.3, 0.3, size, 1, size * 1.25),
		alphaSeq = ns(0, 0.1, 0.5, 0.3, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -60, 60 },
	})
	SgKit.core(at, tone, size * 0.55, 0.25, ctx.simple)
	if not ctx.simple then
		SgKit.flash(at, ctx.color, size * 3, 3.5, 0.25)
	end
end

-- Shared trails ------------------------------------------------------------------------------------------------------

-- Motes of light rising from where the light touched, slowly fading (the target followed while it lives).
pieces.sgcMotes = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local model = ctx.target
	local fallback = SgKit.ground(at)
	local seconds = 1.1
	local function feet(): CFrame?
		local p = if model and model.Parent then SgKit.point(model, "feet") else nil
		return CFrame.new((p or fallback) + Vector3.new(0, 0.3, 0))
	end
	local tone = ctx.color:Lerp(WHITE, 0.4)
	SgKit.stream(feet, "glow", tone, 22, seconds, {
		area = Vector3.new(3, 0.2, 3),
		speed = { 1.5, 3.5 },
		spread = 10,
		life = { 1, 1.6 },
		sizeSeq = ns(0, 0.1, 0.2, 0.45, 1, 0),
		alphaSeq = ns(0, 0.4, 0.6, 0.5, 1, 1),
		accel = Vector3.new(0, 1.2, 0),
		drag = 0.5,
		simple = ctx.simple,
	})
	if not ctx.simple then
		SgKit.stream(feet, "star", tone, 8, seconds, {
			area = Vector3.new(3.5, 3, 3.5),
			speed = { 0.3, 1 },
			life = { 0.5, 0.9 },
			sizeSeq = ns(0, 0, 0.4, 0.4, 1, 0),
			rot = { 0, 360 },
			rotSpeed = { -120, 120 },
		})
	end
end

-- Feathers of light drifting down from above, rocking as they fall.
pieces.sgcFeathers = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local s = math.clamp(ctx.scale, 0.8, 1.8)
	SgKit.spray(at + Vector3.new(0, 5 * s, 0), "feather", ctx.color:Lerp(WHITE, 0.65), 18, {
		area = Vector3.new(6, 1.5, 6) * s,
		speed = { 0.2, 1 },
		life = { 1.8, 2.6 },
		sizeSeq = ns(0, 0.4, 0.15, 0.75, 1, 0.55),
		alphaSeq = ns(0, 1, 0.12, 0.1, 0.75, 0.3, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -70, 70 },
		accel = Vector3.new(0, -2.2, 0),
		drag = 1.4,
		emission = 0.6,
		simple = ctx.simple,
	})
end

-- Golden embers left by a judging blow: some float up, some sparks fall.
pieces.sgcEmbers = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local gold = ctx.color:Lerp(EMBER, 0.25)
	SgKit.embers(at, gold, 22, 2.5, {
		life = { 0.8, 1.5 },
		size = { 0.25, 0 },
		speed = { 1.5, 4 },
		accel = Vector3.new(0, 4, 0),
		simple = ctx.simple,
	})
	if not ctx.simple then
		SgKit.sparks(at, gold, 10, 12, { life = { 0.4, 0.7 }, size = { 0.2, 0 } })
	end
end

-- Dust of light rolling over the ground and a glitter hanging in it.
pieces.sgcLightDust = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local radius = math.clamp(ctx.radius * 0.6, 3, 7)
	SgKit.dustRing(at, radius, ctx.color:Lerp(PALE, 0.5), 18, ctx.simple)
	if not ctx.simple then
		local g = SgKit.ground(at) + Vector3.new(0, 1, 0)
		SgKit.spray(g, "spark", ctx.color:Lerp(WHITE, 0.5), 20, {
			area = Vector3.new(radius * 1.6, 1.5, radius * 1.6),
			speed = { 0.3, 1.2 },
			life = { 0.7, 1.3 },
			sizeSeq = ns(0, 0, 0.3, 0.3, 1, 0),
			accel = Vector3.new(0, 1, 0),
		})
	end
end

-- Holy Strike: a golden blade of light cuts across the target, a crescent of stars and sparks flies on with the swing.
pieces.sgcHolyStrikeCast = function(ctx: Ctx)
	tipGlint(ctx, GOLD, 40)
	SgKit.gather(hand(ctx), "spark", ctx.color, 1.6, 30, ctx.seconds, { size = { 0.25, 0 }, simple = ctx.simple })
end

pieces.sgcHolyStrike = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local dir = look(ctx)
	local right = rightOf(dir)
	local gold = ctx.color:Lerp(GOLD, 0.3)
	local a = at + right * 3.4 + UP * 2.6 - dir * 0.6
	local b = at - right * 3.2 - UP * 2 + dir * 0.6
	SgKit.beam(a, b, "slashBold", gold, { width = 3.4, seconds = 0.3, hold = 0.3, curve0 = 1.2, curve1 = -0.4 })
	SgKit.beam(a, b, "slashBoldNarrow", WHITE, { width = 1.4, seconds = 0.2, hold = 0.2, curve0 = 1.2, curve1 = -0.4 })
	local sweep = (-right - UP * 0.7 + dir * 0.4).Unit
	SgKit.spray(at, "star", gold:Lerp(WHITE, 0.3), 18, {
		dir = sweep,
		spread = 30,
		speed = { 12, 24 },
		drag = 5,
		life = { 0.3, 0.55 },
		size = { 0.6, 0 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		simple = ctx.simple,
	})
	SgKit.sparks(at, gold, 20, 28, { dir = sweep, spread = 55, simple = ctx.simple })
	if not ctx.simple then
		SgKit.spray(at, "ring", gold, 1, {
			exact = true,
			speed = { 0, 0 },
			life = { 0.2, 0.22 },
			sizeSeq = ns(0, 1, 1, 6.5),
			alphaSeq = ns(0, 0.2, 1, 1),
		})
	end
end

-- Heal: green motes gather in the left hand, then two soft spirals of motes rise round the ally with a halo at its feet.
pieces.sgcHealCast = function(ctx: Ctx)
	handGather(ctx, "glow", ctx.color, 2.4, 40, 0.35)
	runeUnder(ctx, "runeCleric", 1.8, ctx.color:Lerp(WHITE, 0.3), 0.9)
end

-- Heal (Studio sweep 2026-12-09: "very subtle"): a column of soft light stands over the healed body, a rune turns
-- under its feet with a ring running out of it, spirals of motes wind up round it, sparks rise from the feet and a
-- halo settles over the head. Everything follows the body (a healed ally keeps running).
pieces.sgcHeal = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local model = ctx.target
	local centre = centreOr(model, at)
	local s = ctx.simple
	local soft = ctx.color:Lerp(WHITE, 0.25)
	local pale = ctx.color:Lerp(WHITE, 0.6)
	local phase = rng:NextNumber(0, math.pi * 2)
	local spirals = if s then 2 else 3
	for i = 0, spirals - 1 do
		SgKit.ribbon(SgKit.helix(centre, 1.9, 0.6, -2.6, 3.4, 1.5, phase + i * math.pi * 2 / spirals), 1, soft, {
			width = 0.45,
			life = 0.6,
			ease = Enum.EasingStyle.Sine,
			simple = s,
			emit = "glow",
			rate = 45,
			emitOpts = {
				speed = { 0.3, 1.2 },
				life = { 0.5, 0.9 },
				sizeSeq = ns(0, 0.55, 1, 0),
				alphaSeq = ns(0, 0.25, 1, 1),
				accel = Vector3.new(0, 3, 0),
				simple = s,
			},
		})
	end
	local fallback = SgKit.ground(at)
	local function feetAt(): Vector3?
		if model then
			return SgKit.point(model, "feet")
		end
		return fallback
	end
	local function feet(): CFrame?
		local p = feetAt()
		return if p then CFrame.new(p + Vector3.new(0, 0.2, 0)) else nil
	end
	SgKit.stream(feet, "spark", soft, 36, 0.9, {
		area = Vector3.new(2.8, 0.2, 2.8),
		speed = { 3, 6.5 },
		spread = 8,
		life = { 0.6, 1 },
		size = { 0.3, 0 },
		simple = s,
	})
	-- the column of light, from the feet to over the head
	local function column(): (Vector3?, Vector3?)
		local p = feetAt()
		if not p then
			return nil, nil
		end
		local head = if model then SgKit.point(model, "head") else nil
		return p, (head or p + Vector3.new(0, 5, 0)) + Vector3.new(0, 2.2, 0)
	end
	-- (Studio review 2026-12-09: "a pale green slab with a flat sharp top": narrower, tapering, both ends fading out,
	-- motes rising inside it)
	local a, b = column()
	if a and b then
		-- (round 6: "a faint column") a soft green glow round the rays and a bright thread of light up the middle
		SgKit.beam(a, b, "glow", soft, {
			width = 3.4,
			width1 = 2.2,
			seconds = 1.1,
			hold = 0.4,
			alpha = 0.4,
			follow = column,
		})
		SgKit.beam(a, b, "beamHoly", pale, {
			width = 2.4,
			width1 = 1.1,
			seconds = 1.1,
			hold = 0.4,
			alpha = 0.2,
			speed = 2.5,
			ends = 0.3,
			follow = column,
		})
		SgKit.beam(a, b, "beamHoly", pale:Lerp(WHITE, 0.4), {
			width = 0.5,
			width1 = 0.25,
			seconds = 1,
			hold = 0.35,
			alpha = 0.25,
			brightness = 2,
			ends = 0.3,
			core = true,
			follow = column,
		})
	end
	SgKit.stream(feet, "glow", pale, 26, 0.9, {
		area = Vector3.new(1.3, 0.2, 1.3),
		speed = { 5, 8 },
		spread = 6,
		life = { 0.45, 0.7 },
		size = { 0.55, 0 },
		alpha = { 0.3, 1 },
		simple = s,
	})
	local g = feetAt() or fallback
	SgKit.disc(g, "runeCleric", 2.3, soft, {
		seconds = 1.2,
		from = 0.5,
		grow = 0.4,
		alpha = 0.2,
		spin = 0.7,
		follow = feetAt,
	})
	SgKit.disc(g, "ring", 3.2, soft, { seconds = 0.9, from = 0.3, grow = 0.7, alpha = 0.25 })
	-- the halo settles over the head
	local function haloAt(): Vector3?
		local head = if model then SgKit.point(model, "head") else nil
		return if head then head + Vector3.new(0, 1.15, 0) else nil
	end
	local halo = haloAt()
	if halo and not s then
		SgKit.disc(halo, "ring", 0.85, pale, {
			seconds = 1.1,
			from = 1.7,
			grow = 0.35,
			alpha = 0.1,
			onGround = false,
			follow = haloAt,
		})
	end
end

-- Radiance: rays gather on the weapon, then a sunburst runs out over the ground: radial streaks and a ground star.
pieces.sgcRadianceCast = function(ctx: Ctx)
	handGather(ctx, "spark", GOLD, 2.6, 40, 0.3)
	runeUnder(ctx, "rays", 2.5, ctx.color, 1.5)
end

pieces.sgcRadiance = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at)
	local gold = ctx.color:Lerp(GOLD, 0.3)
	SgKit.ring(g + Vector3.new(0, 0.8, 0), "spark", gold:Lerp(WHITE, 0.3), 46, r * 2.6, {
		parallel = true,
		squash = -0.8,
		life = { 0.35, 0.5 },
		size = { 0.8, 0 },
		spread = 8,
		simple = ctx.simple,
	})
	SgKit.disc(at, "rays", r, gold, { seconds = 0.8, from = 0.15, grow = 0.4, alpha = 0.1, spin = 0.8 })
	if not ctx.simple then
		SgKit.spray(g + Vector3.new(0, 0.5, 0), "star", gold, 22, {
			area = Vector3.new(r * 1.4, 0.3, r * 1.4),
			speed = { 2, 6 },
			spread = 15,
			life = { 0.5, 0.9 },
			size = { 0.5, 0 },
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
		})
	end
end

-- Circle of Light: a green rune forms under the Cleric, then a whole ring of light motes rises round the group.
pieces.sgcCircleOfLightCast = function(ctx: Ctx)
	runeUnder(ctx, "runeCleric", 3, ctx.color, 0.8)
	feetMotes(ctx, "glow", ctx.color, 24, 2.5)
end

pieces.sgcCircleOfLight = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = math.clamp(ctx.radius, 4, 16)
	local g = SgKit.ground(at)
	local soft = ctx.color:Lerp(WHITE, 0.3)
	local base = SgKit.fixed(g + Vector3.new(0, 0.3, 0))
	orbit(base, r * 0.85, 1.4, "glow", soft, 90, 1.1, {
		speed = { 3, 6 },
		spread = 8,
		life = { 0.9, 1.4 },
		sizeSeq = ns(0, 0.2, 0.2, 0.6, 1, 0),
		alphaSeq = ns(0, 0.3, 1, 1),
		accel = Vector3.new(0, 1.5, 0),
		simple = ctx.simple,
	})
	if not ctx.simple then
		orbit(base, r * 0.45, -1.1, "star", WHITE:Lerp(soft, 0.4), 40, 1, {
			speed = { 2, 5 },
			spread = 10,
			life = { 0.6, 1 },
			size = { 0.45, 0 },
			rot = { 0, 360 },
			rotSpeed = { -180, 180 },
		})
	end
	SgKit.disc(g, "ring", r, soft, { seconds = 1.3, from = 0.5, grow = 0.4, alpha = 0.2 })
	SgKit.disc(g, "runeCleric", r * 0.5, soft, { seconds = 1.4, from = 0.8, grow = 0.3, alpha = 0.2, spin = 0.6 })
end

-- Shield of Faith: golden stars gather on the weapon, then three golden ribbons wrap the ally and leave a shell of
-- twinkles round it.
pieces.sgcShieldOfFaithCast = function(ctx: Ctx)
	handGather(ctx, "star", GOLD, 1.8, 30, 0.35)
end

pieces.sgcShieldOfFaith = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local model = ctx.target
	local centre = centreOr(model, at)
	local gold = ctx.color:Lerp(GOLD, 0.4)
	local phase = rng:NextNumber(0, math.pi * 2)
	local ribbons = if ctx.simple then 2 else 3
	for i = 0, ribbons - 1 do
		SgKit.ribbon(SgKit.helix(centre, 2.6, 2.2, -2.4, 2.6, 1.25, phase + i * math.pi * 2 / ribbons), 0.55, gold, {
			width = 0.9,
			life = 0.5,
			key = "trailStreak",
			ease = Enum.EasingStyle.Quad,
			simple = ctx.simple,
		})
	end
	SgKit.after(0.45, function()
		local c = centre()
		if not c then
			return
		end
		SgKit.spray(c, "star", gold:Lerp(WHITE, 0.3), 20, {
			shape = "sphere",
			surface = true,
			area = Vector3.new(5, 5.5, 5),
			speed = { 0, 0.3 },
			life = { 0.5, 0.9 },
			sizeSeq = ns(0, 0, 0.3, 0.55, 1, 0),
			rot = { 0, 360 },
			rotSpeed = { -150, 150 },
			simple = ctx.simple,
		})
		SgKit.spray(c, "ring", gold, 1, {
			exact = true,
			speed = { 0, 0 },
			life = { 0.45, 0.5 },
			sizeSeq = ns(0, 4, 0.3, 5.6, 1, 6),
			alphaSeq = ns(0, 0.3, 0.6, 0.5, 1, 1),
		})
	end)
end

-- Judgement: a sword of light forms over the enemy during the swing and plunges down onto it: a burst of sparks, a
-- shock ring, a scorched rune and a puff of golden dust.
-- (Studio review 2026-12-09, round 4: the blade was two pale blocks with a dark gap, the lined beamHoly texture on a
-- short wide beam, and hung 16 studs up, over the top of the view) The sword is a crisp white-gold core tapering to its
-- point inside a gold glow, with a guard and a grip, its point SWORD_UP over the enemy; the swing shows its outline there
-- (round 5: "reads as a sword").
local SWORD_UP = 7
local SWORD_BLADE = 5 -- point to guard
local SWORD_GRIP = 1.4 -- guard to pommel

-- The falling sword of light: `tip` says where its point is every frame.
local function sword(tip: () -> Vector3, right: Vector3, gold: Color3, seconds: number, hold: number)
	local function ends(from: number, to: number): () -> (Vector3?, Vector3?)
		return function(): (Vector3?, Vector3?)
			local p = tip()
			return p + UP * from, p + UP * to
		end
	end
	local p = tip()
	-- the glow round the blade, rounded at both ends (the glow image stretched once along it)
	SgKit.beam(p, p, "glow", gold, {
		width = 2.6,
		seconds = seconds,
		hold = hold,
		alpha = 0.25,
		follow = ends(-0.6, SWORD_BLADE + 0.6),
	})
	-- the blade's white-hot core, a point at the bottom
	SgKit.beam(p, p, "trailSoft", gold:Lerp(WHITE, 0.55), {
		width = 0.2,
		width1 = 1.05,
		seconds = seconds,
		hold = hold,
		brightness = 2.5,
		core = true,
		follow = ends(0, SWORD_BLADE),
	})
	SgKit.beam(p, p, "trailSoft", gold:Lerp(WHITE, 0.3), {
		width = 0.5,
		seconds = seconds,
		hold = hold,
		brightness = 2,
		core = true,
		follow = function(): (Vector3?, Vector3?)
			local guard = tip() + UP * SWORD_BLADE
			return guard - right * 1.5, guard + right * 1.5
		end,
	})
	SgKit.beam(p, p, "trailSoft", gold, {
		width = 0.4,
		width1 = 0.55,
		seconds = seconds,
		hold = hold,
		brightness = 2,
		core = true,
		follow = ends(SWORD_BLADE, SWORD_BLADE + SWORD_GRIP),
	})
end

pieces.sgcJudgementCast = function(ctx: Ctx)
	tipGlint(ctx, GOLD, 30)
	local aim = ctx.aim
	if aim then
		local tip = aim + UP * SWORD_UP
		SgKit.gather(
			castFixed(ctx, tip + UP * (SWORD_BLADE * 0.5)),
			"spark",
			ctx.color:Lerp(WHITE, 0.3),
			3.5,
			50,
			ctx.seconds,
			{
				size = { 0.4, 0 },
				simple = ctx.simple,
			}
		)
		-- the outline only: the glow round the blade, fading in (the impact's sword takes over in the same place)
		SgKit.beam(tip - UP * 0.6, tip + UP * (SWORD_BLADE + 0.6), "glow", ctx.color:Lerp(GOLD, 0.3), {
			width = 2.6,
			seconds = ctx.seconds + 0.05,
			hold = 0.9,
			alpha = 0.55,
		})
	end
end

pieces.sgcJudgement = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local gold = ctx.color:Lerp(GOLD, 0.3)
	local right = rightOf(look(ctx))
	local fall = 0.13
	local top = at + UP * SWORD_UP
	local rest = at - Vector3.new(0, 1.2, 0)
	local started = Clock.now()
	local function tip(): Vector3
		local u = math.clamp((Clock.now() - started) / fall, 0, 1)
		return top:Lerp(rest, u * u)
	end
	sword(tip, right, gold, 0.65, 0.55)
	SgKit.ribbon(
		SgKit.line(top + UP * 3, at),
		fall,
		WHITE,
		{ width = 1.4, life = 0.18, key = "trailStreak", simple = ctx.simple }
	)
	SgKit.after(fall, function()
		SgKit.sparks(at, gold, 26, 30, { dir = UP, spread = 70, simple = ctx.simple })
		SgKit.disc(at, "runeCleric", 3.2, gold, { seconds = 0.8, from = 0.6, grow = 0.2, alpha = 0.1 })
		SgKit.dustRing(at, 3, gold:Lerp(PALE, 0.5), 14, ctx.simple)
		if not ctx.simple then
			SgKit.spray(at, "ring", WHITE, 1, {
				exact = true,
				speed = { 0, 0 },
				life = { 0.22, 0.25 },
				sizeSeq = ns(0, 1, 1, 8),
				alphaSeq = ns(0, 0.1, 1, 1),
			})
		end
	end)
end

-- Renew: leaves of light gather in both hands, then a slow leaf-green helix of motes and leaves lingers round the ally.
pieces.sgcRenewCast = function(ctx: Ctx)
	local follow = hand(ctx)
	SgKit.gather(
		follow,
		"leaf",
		LEAF,
		2.2,
		22,
		ctx.seconds,
		{ size = { 0.45, 0.2 }, rotSpeed = { -120, 120 }, simple = ctx.simple }
	)
	handGlow(follow, ctx.color, 1, ctx.seconds, ctx.simple)
end

pieces.sgcRenew = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local centre = centreOr(ctx.target, at)
	local leaf = ctx.color:Lerp(LEAF, 0.5)
	local phase = rng:NextNumber(0, math.pi * 2)
	SgKit.ribbon(SgKit.helix(centre, 1.9, 1.4, -2.6, 3.6, 2.4, phase), 2.4, leaf, {
		width = 0.25,
		life = 0.9,
		ease = Enum.EasingStyle.Sine,
		simple = ctx.simple,
		emit = "leaf",
		rate = 12,
		emitOpts = {
			speed = { 0.2, 0.8 },
			life = { 1.2, 1.8 },
			size = { 0.5, 0.3 },
			rot = { 0, 360 },
			rotSpeed = { -90, 90 },
			accel = Vector3.new(0, -0.8, 0),
			drag = 1,
			emission = 0.5,
			simple = ctx.simple,
		},
	})
	SgKit.ribbon(SgKit.helix(centre, 1.4, 1.9, -2.4, 3.2, 2, phase + math.pi), 2.2, leaf:Lerp(WHITE, 0.3), {
		width = 0.2,
		life = 0.8,
		ease = Enum.EasingStyle.Sine,
		simple = ctx.simple,
		emit = "glow",
		rate = 24,
		emitOpts = {
			speed = { 0.1, 0.5 },
			life = { 0.8, 1.2 },
			sizeSeq = ns(0, 0.35, 1, 0),
			accel = Vector3.new(0, 1, 0),
			simple = ctx.simple,
		},
	})
end

-- Sanctuary: a rune forms where it will stand, then a lasting turning rune circle with a ring of light on its rim and
-- motes rising from all over it for the whole field.
pieces.sgcSanctuaryCast = function(ctx: Ctx)
	local aim = ctx.aim
	if not aim then
		handGather(ctx, "glow", ctx.color, 2, 30, 0.3)
		return
	end
	local stop = SgKit.disc(aim, "runeCleric", 2.6, ctx.color, {
		seconds = ctx.seconds + 0.3,
		from = 0.2,
		grow = 0.8,
		alpha = 0.2,
		spin = 1.2,
	})
	onCut(ctx, { stop })
	SgKit.stream(
		castFixed(ctx, SgKit.ground(aim) + Vector3.new(0, 0.3, 0)),
		"glow",
		ctx.color:Lerp(WHITE, 0.3),
		20,
		ctx.seconds,
		{
			area = Vector3.new(3, 0.2, 3),
			speed = { 1.5, 3 },
			spread = 8,
			life = { 0.5, 0.8 },
			size = { 0.35, 0 },
			simple = ctx.simple,
		}
	)
	handGlow(hand(ctx), ctx.color, 1, ctx.seconds, ctx.simple)
end

pieces.sgcSanctuary = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local d = math.max(1, ctx.seconds)
	local g = SgKit.ground(at)
	local soft = ctx.color:Lerp(WHITE, 0.25)
	SgKit.disc(g, "runeCleric", r, soft, { seconds = d, from = 0.3, grow = 0.12, alpha = 0.2, spin = 0.25 })
	SgKit.disc(g, "ring", r, soft, { seconds = d, from = 0.9, grow = 0.1, alpha = 0.3, spin = -0.15 })
	SgKit.stream(SgKit.fixedFrame(g + Vector3.new(0, 0.3, 0)), "glow", soft, 18, d, {
		area = Vector3.new(r * 1.5, 0.2, r * 1.5),
		speed = { 1.5, 3.5 },
		spread = 6,
		life = { 1.2, 2 },
		sizeSeq = ns(0, 0.1, 0.2, 0.5, 1, 0),
		alphaSeq = ns(0, 0.3, 0.7, 0.5, 1, 1),
		simple = ctx.simple,
	})
	if not ctx.simple then
		orbit(SgKit.fixed(g + Vector3.new(0, 0.3, 0)), r * 0.97, 0.3, "spark", soft, 30, d, {
			speed = { 1.5, 3 },
			spread = 6,
			life = { 0.6, 1 },
			size = { 0.3, 0 },
		})
	end
end

-- Divine Intervention: light gathers over the raised hands, then a pillar of light falls from the sky onto the Cleric,
-- motes pouring down inside it; every ally gets a thinner ray of its own (sgcDivineWard).
pieces.sgcDivineInterventionCast = function(ctx: Ctx)
	local above = castPoint(ctx, ctx.caster, "head", Vector3.new(0, 3, 0))
	SgKit.gather(
		above,
		"glow",
		ctx.color:Lerp(WHITE, 0.3),
		4,
		50,
		ctx.seconds,
		{ size = { 0.5, 0.1 }, simple = ctx.simple }
	)
	handGlow(above, ctx.color, 2.2, ctx.seconds, ctx.simple)
	handGlow(hand(ctx), ctx.color, 1, ctx.seconds, ctx.simple)
end

pieces.sgcDivineIntervention = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local top = g + Vector3.new(0, 45, 0)
	SgKit.beam(top, g, "beamHoly", ctx.color, { width = 7, width1 = 5.5, seconds = 1.4, hold = 0.45, speed = -3 })
	SgKit.beam(top, g, "beamHoly", WHITE, { width = 2.4, seconds = 1, hold = 0.4, speed = -5 })
	SgKit.spray(g + Vector3.new(0, 18, 0), "glow", ctx.color:Lerp(WHITE, 0.4), 40, {
		area = Vector3.new(4.5, 30, 4.5),
		speed = { 0, 0 },
		accel = Vector3.new(0, -26, 0),
		life = { 0.8, 1.2 },
		sizeSeq = ns(0, 0.5, 1, 0),
		simple = ctx.simple,
	})
	SgKit.disc(g, "rays", 7, ctx.color, { seconds = 1.4, from = 0.3, grow = 0.25, alpha = 0.15, spin = 0.4 })
	if not ctx.simple then
		SgKit.flash(g + Vector3.new(0, 4, 0), ctx.color, 30, 3, 1)
	end
end

pieces.sgcDivineWard = function(ctx: Ctx)
	local model = ctx.target
	local c = SgKit.centreOf(model)()
	if not c then
		return
	end
	SgKit.beam(c + Vector3.new(0, 28, 0), c - Vector3.new(0, 2.5, 0), "beamHoly", ctx.color, {
		width = 2.6,
		width1 = 2,
		seconds = 0.9,
		hold = 0.35,
		speed = -4,
	})
	SgKit.core(c, ctx.color, 3, 0.35, ctx.simple)
end

-- Guardian Angel: feathers gather in the hands, then wings of feathers and light open behind the Cleric and every ally
-- (sgcAngelWings), a halo shining over the Cleric's head.
pieces.sgcGuardianAngelCast = function(ctx: Ctx)
	local follow = hand(ctx)
	SgKit.gather(
		follow,
		"feather",
		WHITE,
		2.4,
		18,
		ctx.seconds,
		{ size = { 0.6, 0.25 }, rotSpeed = { -90, 90 }, simple = ctx.simple }
	)
	handGlow(follow, ctx.color, 1.2, ctx.seconds, ctx.simple)
end

pieces.sgcGuardianAngel = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local model = ctx.caster
	wings(model, ctx.color, ctx.simple)
	local head = SgKit.point(model, "head")
	if head then
		SgKit.spray(head + Vector3.new(0, 1.6, 0), "ring", ctx.color:Lerp(WHITE, 0.4), 1, {
			exact = true,
			speed = { 0, 0 },
			life = { 1, 1.1 },
			sizeSeq = ns(0, 0.5, 0.2, 1.6, 1, 1.5),
			alphaSeq = ns(0, 0.6, 0.2, 0.15, 0.7, 0.3, 1, 1),
			squash = 0.6,
		})
	end
	SgKit.disc(at, "ring", 4, ctx.color, { seconds = 1, from = 0.4, grow = 0.5, alpha = 0.3 })
end

pieces.sgcAngelWings = function(ctx: Ctx)
	wings(ctx.target, ctx.color, ctx.simple)
end

-- Resurrection: a quick prayer in the hand, then a long column of light on the fallen ally with a turning rune under
-- it, motes rising up the column and feathers drifting down.
pieces.sgcResurrectionCast = function(ctx: Ctx)
	handGather(ctx, "glow", ctx.color, 1.8, 40, 0.35)
	local aim = ctx.aim
	if aim then
		SgKit.disc(aim, "runeCleric", 2.5, ctx.color, { seconds = 0.8, from = 0.2, grow = 0.6, alpha = 0.3, spin = 1 })
	end
end

pieces.sgcResurrection = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local d = 2.4
	SgKit.beam(g + Vector3.new(0, 40, 0), g, "beamHoly", ctx.color, { width = 4.5, seconds = d, hold = 0.5, speed = 2 })
	SgKit.beam(
		g + Vector3.new(0, 40, 0),
		g,
		"beamHoly",
		WHITE,
		{ width = 1.5, seconds = d * 0.8, hold = 0.4, speed = 4 }
	)
	SgKit.disc(g, "runeCleric", 4, ctx.color, { seconds = d, from = 0.4, grow = 0.2, alpha = 0.15, spin = 0.4 })
	SgKit.stream(SgKit.fixedFrame(g + Vector3.new(0, 0.3, 0)), "glow", ctx.color:Lerp(WHITE, 0.4), 30, d - 0.4, {
		area = Vector3.new(3, 0.2, 3),
		speed = { 3, 7 },
		spread = 6,
		life = { 1, 1.6 },
		sizeSeq = ns(0, 0.15, 0.3, 0.5, 1, 0),
		simple = ctx.simple,
	})
	if not ctx.simple then
		SgKit.stream(SgKit.fixedFrame(g + Vector3.new(0, 9, 0)), "feather", WHITE, 9, d - 0.6, {
			area = Vector3.new(5, 1, 5),
			speed = { 0.2, 0.8 },
			life = { 2, 2.8 },
			size = { 0.7, 0.5 },
			alphaSeq = ns(0, 1, 0.1, 0.1, 0.8, 0.3, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -60, 60 },
			accel = Vector3.new(0, -2, 0),
			drag = 1,
			emission = 0.6,
		})
	end
end

-- Roll of the Dice: golden sparkles juggle round the hand, the dice land in a pop of spinning golden pips, a swirl of
-- luck rises round the Cleric and a sparkle shines over every ally's head (sgcLuckSpark).
pieces.sgcFortuneDiceCast = function(ctx: Ctx)
	local follow = hand(ctx)
	local function centre(): Vector3?
		local f = follow()
		return if f then f.Position else nil
	end
	local phase = rng:NextNumber(0, math.pi * 2)
	-- (2026-12-09, after Studio round 12: a trail adds one point a frame, so two turns in the 0.25 s cast were a
	-- jagged polygon even at 60 fps) just under a turn each, drawn by beams bent like arcs
	for i = 0, 1 do
		SgKit.ribbon(
			guarded(ctx, SgKit.helix(centre, 0.7, 0.5, -0.3, 0.5, 0.9, phase + i * math.pi)),
			ctx.seconds,
			GOLD,
			{
				width = 0.3,
				life = 0.2,
				simple = ctx.simple,
				beams = 2,
				coreOnly = true,
			}
		)
	end
	handGlow(follow, GOLD, 0.8, ctx.seconds, ctx.simple)
end

pieces.sgcFortuneDice = function(ctx: Ctx)
	local root = SgKit.root(ctx.caster)
	local gold = ctx.color:Lerp(GOLD, 0.3)
	if root then
		local ahead = SgKit.ground(root.Position + root.CFrame.LookVector * 6)
		for i = -1, 1, 2 do
			SgKit.after(0.2 + (i + 1) * 0.06, function()
				local p = ahead + root.CFrame.RightVector * 0.8 * i + Vector3.new(0, 0.5, 0)
				SgKit.spray(p, "star", gold:Lerp(WHITE, 0.3), 14, {
					speed = { 4, 9 },
					spread = 50,
					accel = Vector3.new(0, -14, 0),
					drag = 1,
					life = { 0.6, 0.9 },
					size = { 0.55, 0 },
					rot = { 0, 360 },
					rotSpeed = { -400, 400 },
					simple = ctx.simple,
				})
			end)
		end
	end
	local centre = SgKit.centreOf(ctx.caster)
	local phase = rng:NextNumber(0, math.pi * 2)
	for i = 0, 1 do
		SgKit.ribbon(SgKit.helix(centre, 2.2, 1, -2.5, 3.5, 1.5, phase + i * math.pi), 0.7, gold, {
			width = 0.3,
			life = 0.35,
			simple = ctx.simple,
			emit = if i == 0 then "star" else nil,
			rate = 40,
			emitOpts = {
				speed = { 0.5, 1.5 },
				life = { 0.5, 0.8 },
				size = { 0.4, 0 },
				rot = { 0, 360 },
				rotSpeed = { -300, 300 },
				simple = ctx.simple,
			},
		})
	end
end

pieces.sgcLuckSpark = function(ctx: Ctx)
	local head = SgKit.point(ctx.target, "head")
	if not head then
		return
	end
	local p = head + Vector3.new(0, 1.8, 0)
	SgKit.spray(p, "star", ctx.color:Lerp(WHITE, 0.3), 10, {
		speed = { 2, 4 },
		drag = 3,
		life = { 0.5, 0.8 },
		size = { 0.5, 0 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		simple = ctx.simple,
	})
	SgKit.core(p, ctx.color, 1.6, 0.3, ctx.simple)
end

-- Prayer (a channel): the hands glow and a rune turns under the Cleric; every tick a ring of golden motes rises. Ends
-- when the Cleric moves away or falls.
pieces.sgcPrayer = function(ctx: Ctx)
	local model = ctx.target or ctx.caster
	local root = SgKit.root(model)
	if not root then
		return
	end
	local start = root.Position
	local d = math.max(0.5, ctx.seconds)
	local function alive(): boolean
		local r = SgKit.root(model)
		return r ~= nil and SgKit.flat(r.Position - start).Magnitude < 2
	end
	local function hands(): CFrame?
		if not alive() then
			return nil
		end
		local p = SgKit.point(model, "both")
		return if p then CFrame.new(p) else nil
	end
	local warm = ctx.color:Lerp(GOLD, 0.3)
	handGlow(hands, warm, 1.4, d, ctx.simple)
	SgKit.stream(hands, "spark", warm:Lerp(WHITE, 0.3), 14, d, {
		speed = { 0.5, 1.5 },
		spread = 20,
		life = { 0.4, 0.7 },
		size = { 0.2, 0 },
		accel = Vector3.new(0, 3, 0),
		simple = ctx.simple,
	})
	local stop = SgKit.disc(start, "runeCleric", 3.2, warm, {
		seconds = d + 0.3,
		from = 0.4,
		grow = 0.15,
		alpha = 0.2,
		spin = 0.5,
	})
	local nextTick = 0
	SgKit.over(d, function(_u: number, t: number): boolean?
		if not alive() then
			stop()
			return false
		end
		if t >= nextTick then
			nextTick += 0.5
			local feet = SgKit.point(model, "feet")
			if feet then
				SgKit.spray(feet + Vector3.new(0, 0.3, 0), "glow", warm:Lerp(WHITE, 0.3), 12, {
					area = Vector3.new(3.2, 0.2, 3.2),
					speed = { 3, 5.5 },
					spread = 6,
					life = { 0.9, 1.3 },
					sizeSeq = ns(0, 0.15, 0.3, 0.45, 1, 0),
					simple = ctx.simple,
				})
			end
		end
		return nil
	end)
end

-- Wheel of Fortune: a magic circle spins up under the Cleric, then a wheel of light runes turns over the head, stars
-- running round its rim, and stops in a burst of stars.
pieces.sgcWheelOfFortuneCast = function(ctx: Ctx)
	runeUnder(ctx, "magicCircle", 3.5, ctx.color, 4)
	handGlow(hand(ctx), ctx.color, 1, ctx.seconds, ctx.simple)
end

pieces.sgcWheelOfFortune = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local model = ctx.caster
	local function hub(): Vector3?
		local head = SgKit.point(model, "head")
		return if head then head + Vector3.new(0, 4, 0) else at + Vector3.new(0, 6, 0)
	end
	local c = hub() :: Vector3
	local gold = ctx.color:Lerp(GOLD, 0.3)
	SgKit.spray(c, "magicCircle", gold, 1, {
		exact = true,
		speed = { 0, 0 },
		life = { 1.2, 1.2 },
		sizeSeq = ns(0, 2, 0.2, 7, 1, 7.5),
		alphaSeq = ns(0, 1, 0.15, 0.15, 0.75, 0.25, 1, 1),
		rotSpeed = { 300, 300 },
	})
	SgKit.spray(c, "runeCleric", WHITE:Lerp(gold, 0.3), 1, {
		exact = true,
		speed = { 0, 0 },
		life = { 1.2, 1.2 },
		sizeSeq = ns(0, 1, 0.2, 3.6, 1, 3.8),
		alphaSeq = ns(0, 1, 0.15, 0.1, 0.75, 0.2, 1, 1),
		rotSpeed = { -180, -180 },
		zOffset = 0.5,
	})
	local face = look(ctx)
	local plane = CFrame.lookAt(Vector3.zero, face) * CFrame.Angles(math.pi / 2, 0, 0)
	orbit(hub, 3.4, 1.3, "star", gold:Lerp(WHITE, 0.3), 70, 1, {
		speed = { 0, 0.4 },
		life = { 0.3, 0.5 },
		size = { 0.5, 0 },
		rot = { 0, 360 },
		simple = ctx.simple,
	}, plane)
	SgKit.disc(at, "magicCircle", 6, gold, { seconds = 1.2, from = 0.5, grow = 0.3, alpha = 0.2, spin = 2 })
	SgKit.after(1, function()
		local p = hub()
		if p then
			SgKit.spray(p, "star", gold, 24, {
				speed = { 6, 14 },
				drag = 3,
				life = { 0.5, 0.8 },
				size = { 0.6, 0 },
				rot = { 0, 360 },
				rotSpeed = { -300, 300 },
				accel = Vector3.new(0, -6, 0),
				simple = ctx.simple,
			})
		end
	end)
end

-- Purify: white light gathers in the hand, then a white flash on the ally blows dark motes away from it in a ring.
pieces.sgcPurifyCast = function(ctx: Ctx)
	handGather(ctx, "spark", WHITE, 2.2, 36, 0.3)
end

pieces.sgcPurify = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	SgKit.spray(at, "darkSpark", SHADOW, 26, {
		shape = "sphere",
		surface = true,
		area = Vector3.new(3, 4, 3),
		speed = { 10, 20 },
		drag = 4,
		life = { 0.45, 0.75 },
		sizeSeq = ns(0, 0.6, 1, 0),
		alphaSeq = ns(0, 0.1, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -200, 200 },
		emission = 0,
		simple = ctx.simple,
	})
	SgKit.spray(at, "ring", WHITE, 1, {
		exact = true,
		speed = { 0, 0 },
		life = { 0.3, 0.32 },
		sizeSeq = ns(0, 1.5, 1, 10),
		alphaSeq = ns(0, 0, 1, 1),
	})
	if not ctx.simple then
		SgKit.spray(at, "smoke", SHADOW:Lerp(WHITE, 0.2), 8, {
			shape = "sphere",
			surface = true,
			area = Vector3.new(2.5, 3, 2.5),
			speed = { 6, 10 },
			drag = 3,
			life = { 0.5, 0.8 },
			size = { 1.2, 2.4 },
			alpha = { 0.55, 1 },
			rot = { 0, 360 },
			emission = 0,
		})
	end
	-- (2026-12-09, one of the thinnest looks: once the darkness is thrown out, a soft column of pure light settles on
	-- the cleansed body and white motes rise out of it)
	local target = ctx.target
	local function body(): CFrame?
		if target and not target.Parent then
			return nil
		end
		local c = if target then SgKit.centre(target) else at
		return CFrame.new(c)
	end
	SgKit.after(0.1, function()
		local frame = body()
		if not frame then
			return
		end
		local c = frame.Position
		local g = SgKit.ground(c)
		SgKit.beam(c + UP * 6, g, "beamHoly", PALE, {
			width = 2.2,
			width1 = 1.4,
			seconds = 0.65,
			hold = 0.35,
			alpha = 0.35,
			speed = -2,
			ends = 0.2,
		})
		SgKit.stream(body, "star", WHITE:Lerp(PALE, 0.4), 22, 0.6, {
			area = Vector3.new(2, 3, 2),
			speed = { 1.5, 3.5 },
			dir = UP,
			spread = 15,
			life = { 0.5, 0.8 },
			size = { 0.4, 0 },
			rot = { 0, 360 },
			rotSpeed = { -120, 120 },
			simple = ctx.simple,
		})
	end)
end

-- Brand of Light: embers gather on the weapon, then a burning glyph of light is seared onto the enemy and pours
-- golden embers and small flames while it burns.
pieces.sgcBrandOfLightCast = function(ctx: Ctx)
	local follow = hand(ctx)
	SgKit.gather(follow, "fire", EMBER, 1.6, 26, ctx.seconds, { size = { 0.5, 0.1 }, simple = ctx.simple })
	tipGlint(ctx, GOLD, 18)
end

pieces.sgcBrandOfLight = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local model = ctx.target
	local fallback = at
	local function chest(): CFrame?
		if model and not model.Parent then
			return nil
		end
		local c = SgKit.centreOf(model)()
		return CFrame.new((c or fallback) + Vector3.new(0, 0.4, 0))
	end
	local gold = ctx.color:Lerp(GOLD, 0.4)
	local d = 1.3
	SgKit.stream(chest, "runeCleric", gold:Lerp(WHITE, 0.2), 3, d, {
		locked = true,
		exact = true,
		speed = { 0, 0 },
		life = { 0.7, 0.7 },
		sizeSeq = ns(0, 3.6, 0.15, 2.6, 1, 2.8),
		alphaSeq = ns(0, 0.6, 0.15, 0.05, 0.7, 0.3, 1, 1),
		zOffset = 1,
	})
	SgKit.stream(chest, "spark", gold:Lerp(EMBER, 0.3), 34, d, {
		area = Vector3.new(1.6, 1.6, 0.5),
		speed = { 1, 3 },
		life = { 0.6, 1 },
		size = { 0.25, 0 },
		accel = Vector3.new(0, 5, 0),
		simple = ctx.simple,
	})
	if not ctx.simple then
		SgKit.stream(chest, "fire", EMBER:Lerp(GOLD, 0.4), 12, d - 0.3, {
			area = Vector3.new(1.4, 1.4, 0.4),
			speed = { 0.5, 1.5 },
			life = { 0.35, 0.55 },
			sizeSeq = ns(0, 0.4, 0.4, 0.9, 1, 0),
			accel = Vector3.new(0, 4, 0),
		})
	end
	SgKit.spray(at, "ring", gold, 1, {
		exact = true,
		speed = { 0, 0 },
		life = { 0.2, 0.22 },
		sizeSeq = ns(0, 5, 1, 1.5),
		alphaSeq = ns(0, 0.4, 1, 1),
	})
end

-- Aura of Endurance: warm amber dust stirs at the feet, then a sturdy amber ring settles round the Cleric, a band of
-- light running round it, amber glints thrown out low; each ally gets a small amber ring (sgcEnduranceMark).
pieces.sgcAuraOfEnduranceCast = function(ctx: Ctx)
	SgKit.stream(castPoint(ctx, ctx.caster, "feet", Vector3.new(0, 0.4, 0)), "smoke", AMBER, 10, ctx.seconds, {
		area = Vector3.new(2.5, 0.2, 2.5),
		speed = { 1, 2 },
		spread = 60,
		life = { 0.5, 0.8 },
		size = { 0.8, 1.8 },
		alpha = { 0.6, 1 },
		rot = { 0, 360 },
		emission = 0.3,
		simple = ctx.simple,
	})
	feetMotes(ctx, "spark", AMBER, 20, 2.5)
end

pieces.sgcAuraOfEndurance = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local amber = ctx.color:Lerp(AMBER, 0.6)
	SgKit.disc(g, "dustRing", 6, amber, { seconds = 1.5, from = 0.4, grow = 0.3, alpha = 0.15 })
	SgKit.disc(g, "ring", 5, amber:Lerp(WHITE, 0.2), { seconds = 1.5, from = 0.7, grow = 0.3, alpha = 0.1, spin = 0.8 })
	orbit(SgKit.fixed(g + Vector3.new(0, 0.5, 0)), 5, 0.9, "glow", amber, 60, 1.2, {
		speed = { 0.5, 1.2 },
		spread = 20,
		life = { 0.5, 0.8 },
		sizeSeq = ns(0, 0.9, 1, 0),
		alphaSeq = ns(0, 0.3, 1, 1),
		simple = ctx.simple,
	})
	SgKit.ring(g + Vector3.new(0, 0.6, 0), "spark", amber:Lerp(WHITE, 0.2), 26, 12, {
		parallel = true,
		life = { 0.35, 0.55 },
		size = { 0.5, 0 },
		simple = ctx.simple,
	})
end

pieces.sgcEnduranceMark = function(ctx: Ctx)
	local feet = SgKit.point(ctx.target, "feet")
	if not feet then
		return
	end
	local amber = ctx.color:Lerp(AMBER, 0.6)
	SgKit.disc(feet, "ring", 2.2, amber, { seconds = 1, from = 0.4, grow = 0.4, alpha = 0.2 })
	SgKit.spray(feet + Vector3.new(0, 0.3, 0), "spark", amber:Lerp(WHITE, 0.3), 12, {
		area = Vector3.new(2, 0.2, 2),
		speed = { 2, 4 },
		spread = 8,
		life = { 0.5, 0.8 },
		size = { 0.25, 0 },
		simple = ctx.simple,
	})
end

-- Hammer of Heaven: light gathers in the air over the circle during the swing; a rune marks the ground, a hammer of
-- light forms over it and slams down when the blow lands: a golden shock ring and dust of light rising.
-- (Studio review 2026-12-09, round 4: the head was two flat lined panels, beamHoly on wide beams, "like two tilted
-- boards", and it formed 22 studs up, over the top of the view) The head is a soft gold glow with a white-hot bar
-- across it and a face at each end, the haft a bright line up from it; it forms HAMMER_UP over the ground and trails
-- light as it falls.
local HAMMER_UP = 12

pieces.sgcHammerCast = function(ctx: Ctx)
	tipGlint(ctx, GOLD, 30)
	local aim = ctx.aim
	if aim then
		-- (Studio round 13: "the upper shaft pale cream at the top": the holy pastel lightened toward white gathered
		-- round the hammer's haft) amber gold light
		SgKit.gather(
			castFixed(ctx, SgKit.ground(aim) + UP * HAMMER_UP),
			"glow",
			DEEP_GOLD:Lerp(GOLD, 0.4),
			5,
			50,
			ctx.seconds,
			{
				size = { 0.6, 0.15 },
				emission = 0.7,
				simple = ctx.simple,
			}
		)
	end
end

pieces.sgcHammer = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at)
	local d = math.max(0.3, ctx.seconds)
	local gold = ctx.color:Lerp(GOLD, 0.3)
	local side = rightOf(look(ctx))
	SgKit.disc(g, "runeCleric", r * 0.8, gold, { seconds = d + 0.6, from = 0.3, grow = 0.5, alpha = 0.15, spin = 1.5 })
	local fallFrom = math.max(0, d - 0.18)
	local started = Clock.now()
	local function head(): Vector3
		local t = Clock.now() - started
		local u = math.clamp((t - fallFrom) / math.max(0.05, d - fallFrom), 0, 1)
		return g + Vector3.new(0, HAMMER_UP - (HAMMER_UP - 1.5) * u * u, 0)
	end
	local life = d + 0.3
	local hold = d / life
	local h0 = head()
	-- the haft, up from the head's middle
	-- (round 6: "reads clearly as a hammer, but as flat white solid bars, no glow or depth") gold bars, not white: a
	-- deeper gold band behind the head's bar, a cloud of soft gold glow round the head
	-- (round 11) every bar of the hammer is a deep gold at a brightness that keeps its colour under bloom
	-- (round 13: "the upper shaft pale cream at the top") a deeper amber haft fading out at its top end, not cut flat
	-- against the sky
	local bar = DEEP_GOLD:Lerp(GOLD, 0.35)
	SgKit.beam(h0, h0, "trailSoft", DEEP_GOLD:Lerp(AMBER, 0.25), {
		width = 0.7,
		width1 = 0.45,
		seconds = life,
		hold = hold,
		brightness = 1.1,
		emission = 0.8,
		ends = 0.2,
		core = true,
		follow = function(): (Vector3?, Vector3?)
			local h = head()
			return h + UP * 0.8, h + UP * 6.5
		end,
	})
	-- the head: a soft gold glow rounded at both ends, a white-hot bar across it and the two striking faces standing
	-- at its ends (round 5: a soft band alone read as a ball of light, not a hammer's head)
	SgKit.beam(h0, h0, "glow", DEEP_GOLD, {
		width = 2.6,
		seconds = life,
		hold = hold,
		alpha = 0.2,
		brightness = 0.85,
		emission = 0.5,
		follow = function(): (Vector3?, Vector3?)
			local h = head()
			return h - side * 3.4, h + side * 3.4
		end,
	})
	-- (Studio round 10: "the centre still flat cream-white, gold only at the edges": the white bar and the glow cloud
	-- piled up light to cream) a fuller amber band, a thinner gold bar, a deeper and thinner cloud
	SgKit.beam(h0, h0, "trailSoft", DEEP_GOLD:Lerp(AMBER, 0.35), {
		width = 1.6,
		seconds = life,
		hold = hold,
		alpha = 0.2,
		brightness = 1,
		emission = 0.5,
		core = true,
		follow = function(): (Vector3?, Vector3?)
			local h = head()
			return h - side * 2.4, h + side * 2.4
		end,
	})
	SgKit.beam(h0, h0, "trailSoft", bar:Lerp(GOLD, 0.3), {
		width = 0.45,
		seconds = life,
		hold = hold,
		brightness = 1.25,
		emission = 0.8,
		core = true,
		follow = function(): (Vector3?, Vector3?)
			local h = head()
			return h - side * 2.2, h + side * 2.2
		end,
	})
	SgKit.stream(
		function(): CFrame?
			local h = head()
			return CFrame.lookAt(h, h + side)
		end,
		"glow",
		DEEP_GOLD:Lerp(AMBER, 0.25),
		10,
		d,
		{
			area = Vector3.new(1.2, 1.2, 4.4),
			speed = { 0, 0 },
			life = { 0.25, 0.4 },
			size = { 1.6, 2.2 },
			alpha = { 0.75, 1 },
			emission = 0.6,
			locked = true,
			simple = ctx.simple,
		}
	)
	for _, sign in { -1, 1 } do
		SgKit.beam(h0, h0, "trailSoft", bar, {
			width = 0.55,
			seconds = life,
			hold = hold,
			brightness = 1.2,
			emission = 0.8,
			core = true,
			follow = function(): (Vector3?, Vector3?)
				local face = head() + side * (2.2 * sign)
				return face - UP * 1, face + UP * 1
			end,
		})
	end
	-- light gathering into the head while it hangs, sparks shed off it as it falls
	if not ctx.simple then
		SgKit.stream(
			function(): CFrame?
				local h = head()
				return CFrame.lookAt(h, h + side)
			end,
			"spark",
			gold:Lerp(WHITE, 0.4),
			40,
			d,
			{
				area = Vector3.new(1.6, 1.6, 5),
				speed = { 0.5, 2 },
				life = { 0.3, 0.5 },
				size = { 0.35, 0 },
				accel = Vector3.new(0, 4, 0),
			}
		)
	end
	SgKit.after(fallFrom, function()
		SgKit.ribbon(SgKit.line(g + UP * (HAMMER_UP + 1), g + UP * 1.5), d - fallFrom, DEEP_GOLD:Lerp(WHITE, 0.25), {
			width = 3,
			life = 0.2,
			key = "trailStreak",
			white = 0.2,
			emission = 0.7,
			simple = ctx.simple,
		})
	end)
	SgKit.after(d, function()
		SgKit.ring(g + Vector3.new(0, 0.7, 0), "spark", gold:Lerp(WHITE, 0.3), 44, r * 2.8, {
			parallel = true,
			squash = -0.8,
			life = { 0.35, 0.55 },
			size = { 0.8, 0 },
			simple = ctx.simple,
		})
		SgKit.disc(g, "ring", r, gold, { seconds = 0.6, from = 0.15, grow = 0.5, alpha = 0.05 })
		SgKit.dustRing(g, r * 0.7, gold:Lerp(PALE, 0.5), 20, ctx.simple)
		SgKit.embers(g + Vector3.new(0, 0.5, 0), gold, 30, r * 1.2, {
			speed = { 3, 7 },
			life = { 0.8, 1.4 },
			size = { 0.3, 0 },
			simple = ctx.simple,
		})
		if not ctx.simple then
			SgKit.flash(g + Vector3.new(0, 3, 0), gold, r * 3, 4, 0.35)
		end
	end)
end

-- Light Ray: light pulls tight into the left hand, a bright ray flies off it to the enemy and pierces through in a
-- spray of streaks.
pieces.sgcLightRayCast = function(ctx: Ctx)
	handGather(ctx, "spark", WHITE:Lerp(ctx.color, 0.4), 1.4, 50, 0.25)
end

pieces.sgcLightRayShot = function(ctx: Ctx)
	local from, aim = ctx.at, ctx.aim
	if not from or not aim then
		return
	end
	local length = (aim - from).Magnitude
	local seconds = math.clamp(length / 90, 0.05, 0.6)
	SgKit.ribbon(SgKit.line(from, aim), seconds, ctx.color:Lerp(WHITE, 0.5), {
		width = 1.1,
		life = 0.22,
		key = "trailStreak",
		simple = ctx.simple,
		emit = "star",
		rate = 60,
		emitOpts = {
			speed = { 0.2, 1 },
			life = { 0.25, 0.45 },
			size = { 0.4, 0 },
			rot = { 0, 360 },
			simple = ctx.simple,
		},
	})
	local dir = if length > 0.1 then (aim - from).Unit else look(ctx)
	SgKit.sparks(from, ctx.color, 10, 22, { dir = dir, spread = 25, accel = Vector3.zero, simple = ctx.simple })
	SgKit.core(from, ctx.color, 1.6, 0.15, ctx.simple)
end

pieces.sgcLightRayHit = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local dir = look(ctx)
	if ctx.caster and ctx.caster.Parent then
		local c = SgKit.centreOf(ctx.caster)()
		if c and (at - c).Magnitude > 0.5 then
			dir = (at - c).Unit
		end
	end
	SgKit.spray(at, "spark", ctx.color:Lerp(WHITE, 0.5), 22, {
		dir = dir,
		spread = 22,
		speed = { 20, 36 },
		drag = 4,
		life = { 0.2, 0.4 },
		size = { 0.4, 0 },
		parallel = true,
		squash = -1,
		simple = ctx.simple,
	})
	SgKit.spray(at, "ring", WHITE, 1, {
		exact = true,
		speed = { 0, 0 },
		life = { 0.18, 0.2 },
		sizeSeq = ns(0, 1, 1, 5),
		alphaSeq = ns(0, 0.1, 1, 1),
	})
	if not ctx.simple then
		SgKit.spray(at + dir * 1.5, "rays", ctx.color:Lerp(WHITE, 0.4), 1, {
			exact = true,
			speed = { 0, 0 },
			life = { 0.2, 0.22 },
			sizeSeq = ns(0, 2, 1, 4),
			alphaSeq = ns(0, 0.2, 1, 1),
			rot = { 0, 360 },
		})
	end
end

-- Blinding Light: white light swells in the hands, then a cone of white rays fans out ahead with a storm of glints.
pieces.sgcBlindingLightCast = function(ctx: Ctx)
	handGather(ctx, "glow", WHITE, 2.6, 40, 0.45)
end

pieces.sgcBlindingLight = function(ctx: Ctx)
	local frame = ctx.frame
	local origin = if frame then frame.Position elseif ctx.at then ctx.at else nil
	if not origin then
		return
	end
	local dir = look(ctx)
	local r = ctx.radius
	local half = math.rad((tonumber(ctx.data.a) or ctx.skill.angle or 90) / 2)
	local white = ctx.color:Lerp(WHITE, 0.6)
	local rays = if ctx.simple then 3 else 5
	-- Kapłan A (pakiet B, Blinding Ring, `a` = 360): a full ring of rays, evenly round the caster
	local ring = half >= math.pi - 1e-3
	if ring then
		rays = if ctx.simple then 6 else 10
	end
	for i = 0, rays - 1 do
		local yaw = if ring then 2 * math.pi * i / rays else -half + 2 * half * (i / (rays - 1))
		local d = CFrame.Angles(0, yaw, 0):VectorToWorldSpace(dir)
		local a = origin + d * 1.2
		SgKit.beam(a, origin + d * r + UP * rng:NextNumber(-0.5, 1), "beamHoly", white, {
			width = 0.5,
			width1 = 2.8,
			seconds = 0.4,
			hold = 0.25,
			speed = 6,
		})
	end
	SgKit.spray(CFrame.lookAt(origin, origin + dir), "spark", white, 34, {
		dir = dir,
		spreadXY = Vector2.new(math.deg(half), 12),
		speed = { r * 2, r * 3.2 },
		drag = 3,
		life = { 0.3, 0.5 },
		size = { 0.45, 0 },
		parallel = true,
		squash = -0.8,
		simple = ctx.simple,
	})
	SgKit.spray(origin + dir * 2, "glow", WHITE, 1, {
		exact = true,
		speed = { 0, 0 },
		life = { 0.3, 0.3 },
		sizeSeq = ns(0, 3, 0.3, r * 0.9, 1, r),
		alphaSeq = ns(0, 0.2, 1, 1),
	})
end

-- Miracle: a long prayer, two spirals of gold and green rising round the Cleric over a rune, light gathering in both
-- hands; then a golden-green burst from above onto the ally with a shower of feathers.
pieces.sgcMiracleCast = function(ctx: Ctx)
	local caster = ctx.caster
	local centre = SgKit.centreOf(caster)
	local phase = rng:NextNumber(0, math.pi * 2)
	for i = 0, 1 do
		SgKit.ribbon(
			guarded(ctx, SgKit.helix(centre, 2.2, 1.2, -2.6, 3, 2, phase + i * math.pi)),
			ctx.seconds,
			if i == 0 then GOLD else GREEN,
			{
				width = 0.3,
				life = 0.5,
				ease = Enum.EasingStyle.Sine,
				simple = ctx.simple,
			}
		)
	end
	runeUnder(ctx, "runeCleric", 3, ctx.color:Lerp(GOLD, 0.4), 1)
	handGather(ctx, "glow", ctx.color:Lerp(GOLD, 0.3), 2.4, 36, 0.35)
end

pieces.sgcMiracle = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local blend = ctx.color:Lerp(GOLD, 0.5)
	SgKit.beam(at + Vector3.new(0, 24, 0), at - Vector3.new(0, 2.5, 0), "beamHoly", blend, {
		width = 5,
		width1 = 2.2,
		seconds = 0.8,
		hold = 0.35,
		speed = -6,
	})
	SgKit.spray(at + Vector3.new(0, 8, 0), "feather", WHITE:Lerp(GOLD, 0.25), 28, {
		area = Vector3.new(7, 2, 7),
		speed = { 0, 1 },
		accel = Vector3.new(0, -3, 0),
		drag = 1.2,
		life = { 2, 2.8 },
		sizeSeq = ns(0, 0.5, 0.15, 0.8, 1, 0.6),
		alphaSeq = ns(0, 1, 0.1, 0.1, 0.8, 0.3, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -80, 80 },
		emission = 0.6,
		simple = ctx.simple,
	})
	SgKit.spray(at, "glow", ctx.color:Lerp(WHITE, 0.3), 30, {
		shape = "sphere",
		surface = true,
		area = Vector3.new(2, 2, 2),
		speed = { 4, 9 },
		drag = 3,
		accel = Vector3.new(0, 4, 0),
		life = { 0.7, 1.1 },
		sizeSeq = ns(0, 0.5, 1, 0),
		colorSeq = ColorSequence.new(GOLD, ctx.color),
		simple = ctx.simple,
	})
	SgKit.disc(at, "rays", 4.5, blend, { seconds = 1, from = 0.3, grow = 0.3, alpha = 0.15, spin = 0.6 })
end

-- Consecrate: glints run off the weapon and motes stir at the feet; the ground is consecrated (a rune circle with a
-- glowing haze over it for every wave) and each wave throws motes up and glints out (sgcConsecratePulse).
pieces.sgcConsecrateCast = function(ctx: Ctx)
	tipGlint(ctx, GOLD, 26)
	orbit(
		function(): Vector3?
			if cut(ctx) then
				return nil
			end
			local feet = SgKit.point(ctx.caster, "feet")
			return if feet then feet + Vector3.new(0, 0.3, 0) else nil
		end,
		1.8,
		2,
		"spark",
		ctx.color,
		50,
		ctx.seconds,
		{
			speed = { 1.5, 3 },
			spread = 8,
			life = { 0.4, 0.6 },
			size = { 0.25, 0 },
			simple = ctx.simple,
		}
	)
end

pieces.sgcConsecrate = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at)
	local total = (ctx.skill.hits or 1) * (ctx.skill.interval or 0.5) + 0.5
	local gold = ctx.color:Lerp(GOLD, 0.3)
	SgKit.disc(g, "runeCleric", r, gold, { seconds = total, from = 0.4, grow = 0.12, alpha = 0.1, spin = 0.3 })
	SgKit.disc(g, "ring", r, gold:Lerp(WHITE, 0.2), { seconds = total, from = 0.85, grow = 0.1, alpha = 0.25 })
	SgKit.stream(SgKit.fixedFrame(g + Vector3.new(0, 0.4, 0)), "glow", gold, 14, total - 0.3, {
		area = Vector3.new(r * 1.5, 0.2, r * 1.5),
		speed = { 0.3, 1 },
		spread = 30,
		life = { 0.8, 1.2 },
		sizeSeq = ns(0, 0.3, 0.3, 1.3, 1, 0),
		alphaSeq = ns(0, 0.5, 0.4, 0.4, 1, 1),
		simple = ctx.simple,
	})
end

pieces.sgcConsecratePulse = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at)
	local gold = ctx.color:Lerp(GOLD, 0.3)
	SgKit.spray(g + Vector3.new(0, 0.3, 0), "spark", gold:Lerp(WHITE, 0.3), 24, {
		area = Vector3.new(r * 1.4, 0.2, r * 1.4),
		speed = { 4, 9 },
		spread = 8,
		life = { 0.5, 0.9 },
		size = { 0.3, 0 },
		simple = ctx.simple,
	})
	SgKit.ring(g + Vector3.new(0, 0.5, 0), "star", gold, 14, r * 1.8, {
		life = { 0.35, 0.5 },
		size = { 0.5, 0 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		simple = ctx.simple,
	})
end

-- Holy Chains: links of light gather on the weapon, then four chains of light beads shoot from the ground round the
-- enemy and bind it, a band of light winding round its body over a small rune.
pieces.sgcHolyChainsCast = function(ctx: Ctx)
	handGather(ctx, "glow", GOLD, 1.8, 30, 0.3)
	local follow = hand(ctx)
	local function centre(): Vector3?
		local f = follow()
		return if f then f.Position else nil
	end
	-- (2026-12-09, after Studio round 12: two and a half turns in the 0.25 s cast, a jagged polygon even at 60 fps)
	-- just under a turn, drawn by beams bent like arcs
	SgKit.ribbon(guarded(ctx, SgKit.helix(centre, 0.9, 0.4, -0.4, 0.4, 0.9)), ctx.seconds, GOLD, {
		width = 0.3,
		life = 0.25,
		key = "trailStreak",
		simple = ctx.simple,
		beams = 2,
		coreOnly = true,
	})
end

pieces.sgcHolyChains = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local model = ctx.target
	local centre = centreOr(model, at)
	local g = SgKit.ground(at)
	local gold = ctx.color:Lerp(GOLD, 0.4)
	local turn = rng:NextNumber(0, math.pi / 2)
	local chains = if ctx.simple then 2 else 4
	local reach = 0.22
	for i = 0, chains - 1 do
		local a = turn + i * math.pi * 2 / chains
		local anchor = g + Vector3.new(math.cos(a) * 6, 0.3, math.sin(a) * 6)
		local function path(u: number): Vector3?
			local c = centre()
			return if c then anchor:Lerp(c, u) else nil
		end
		SgKit.ribbon(path, reach, gold:Lerp(WHITE, 0.3), {
			width = 0.4,
			life = 0.25,
			key = "trailStreak",
			simple = ctx.simple,
			emit = "glow",
			rate = 110,
			emitOpts = {
				speed = { 0, 0 },
				life = { 1.1, 1.2 },
				sizeSeq = ns(0, 0.55, 0.8, 0.45, 1, 0),
				alphaSeq = ns(0, 0.1, 0.8, 0.3, 1, 1),
			},
		})
		SgKit.beam(anchor, at, "beamHoly", gold, {
			width = 0.35,
			seconds = 1.3,
			hold = 0.6,
			speed = 4,
			follow = function(): (Vector3?, Vector3?)
				return anchor, centre()
			end,
		})
	end
	SgKit.after(reach, function()
		orbit(centre, 1.7, 2.4, "spark", gold:Lerp(WHITE, 0.2), 70, 0.9, {
			speed = { 0, 0.2 },
			life = { 0.25, 0.4 },
			size = { 0.35, 0 },
			simple = ctx.simple,
		})
		SgKit.disc(g, "runeCleric", 2.6, gold, { seconds = 1.1, from = 0.5, grow = 0.3, alpha = 0.15, spin = -1 })
	end)
end

-- Holy Nova: light is drawn into the Cleric's chest, then a sphere of light shards bursts out in every direction with a
-- swelling globe of light and a ring over the ground.
pieces.sgcHolyNovaCast = function(ctx: Ctx)
	local chest = castPoint(ctx, ctx.caster, "chest")
	SgKit.gather(
		chest,
		"spark",
		ctx.color:Lerp(WHITE, 0.3),
		4,
		60,
		ctx.seconds,
		{ size = { 0.35, 0.05 }, simple = ctx.simple }
	)
	handGlow(chest, ctx.color, 2, ctx.seconds, ctx.simple)
end

pieces.sgcHolyNova = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local gold = ctx.color:Lerp(GOLD, 0.25)
	local c = at + Vector3.new(0, 1, 0)
	SgKit.spray(c, "spark", gold:Lerp(WHITE, 0.3), 54, {
		shape = "sphere",
		area = Vector3.one,
		speed = { r * 2.2, r * 3 },
		drag = 3,
		life = { 0.35, 0.55 },
		size = { 0.8, 0 },
		parallel = true,
		squash = -0.6,
		simple = ctx.simple,
	})
	SgKit.spray(c, "glow", gold:Lerp(WHITE, 0.4), 2, {
		exact = true,
		speed = { 0, 0 },
		life = { 0.4, 0.45 },
		sizeSeq = ns(0, 1, 0.5, r * 1.5, 1, r * 1.8),
		alphaSeq = ns(0, 0.3, 0.6, 0.6, 1, 1),
	})
	SgKit.disc(at, "ring", r, gold, { seconds = 0.6, from = 0.15, grow = 0.5, alpha = 0.1 })
	if not ctx.simple then
		SgKit.spray(c, "star", gold, 18, {
			shape = "sphere",
			area = Vector3.one * 2,
			speed = { r * 0.5, r * 0.9 },
			drag = 2,
			life = { 0.7, 1.1 },
			size = { 0.6, 0 },
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
		})
	end
end

-- Rebuke: golden wind is drawn into the hand, then a push of golden wind blows forward in a cone: gusts of lit dust,
-- streaks and three sweeping ribbons.
pieces.sgcRebukeCast = function(ctx: Ctx)
	local follow = hand(ctx)
	SgKit.gather(follow, "smoke", ctx.color:Lerp(GOLD, 0.4), 2.6, 16, ctx.seconds, {
		size = { 0.9, 0.3 },
		alpha = { 0.7, 0.3 },
		emission = 0.4,
		rot = { 0, 360 },
		simple = ctx.simple,
	})
	tipGlint(ctx, GOLD, 20)
end

pieces.sgcRebuke = function(ctx: Ctx)
	local frame = ctx.frame
	local origin = if frame then frame.Position elseif ctx.at then ctx.at else nil
	if not origin then
		return
	end
	local dir = look(ctx)
	local right = rightOf(dir)
	local r = ctx.radius
	local half = math.rad((tonumber(ctx.data.a) or ctx.skill.angle or 100) / 2)
	local gold = ctx.color:Lerp(GOLD, 0.5)
	local start = CFrame.lookAt(origin + dir, origin + dir * 2)
	SgKit.spray(start, "smoke", gold, 16, {
		dir = dir,
		spreadXY = Vector2.new(math.deg(half), 10),
		speed = { r * 1.8, r * 2.6 },
		drag = 3.5,
		life = { 0.45, 0.7 },
		size = { 1.2, 3.5 },
		alpha = { 0.45, 1 },
		rot = { 0, 360 },
		rotSpeed = { -60, 60 },
		emission = 0.35,
		simple = ctx.simple,
	})
	SgKit.spray(start, "spark", gold:Lerp(WHITE, 0.4), 28, {
		dir = dir,
		spreadXY = Vector2.new(math.deg(half), 8),
		speed = { r * 2.5, r * 3.5 },
		drag = 3,
		life = { 0.25, 0.45 },
		size = { 0.4, 0 },
		parallel = true,
		squash = -1,
		simple = ctx.simple,
	})
	local gusts = if ctx.simple then 1 else 3
	for i = 0, gusts - 1 do
		local yaw = if gusts == 1 then 0 else -half * 0.7 + 1.4 * half * (i / (gusts - 1))
		local d = CFrame.Angles(0, yaw, 0):VectorToWorldSpace(dir)
		local a = origin + right * (i - 1) * 0.6 - UP * 0.5
		SgKit.ribbon(SgKit.arc(a, origin + d * r, 1.2), 0.22, gold, {
			width = 0.7,
			life = 0.25,
			ease = Enum.EasingStyle.Quad,
			simple = ctx.simple,
		})
	end
end

-- Guardian Angel's save (angelSave, SkillVfx extras, with sgcAngelWings on the saved ally): a column of light slams
-- down on the ally the angel caught at the edge of death, a rune turns under it, a ring of gold runs over the ground,
-- feathers drift down.
pieces.sgcAngelSave = function(ctx: Ctx)
	local target = ctx.target
	local at = if target and target.Parent then SgKit.centre(target) else ctx.at
	if not at then
		return
	end
	local s, color = ctx.simple, ctx.color
	local g = SgKit.ground(at)
	SgKit.beam(g + Vector3.new(0, 30, 0), g, "beamHoly", color, { width = 4, seconds = 0.9, hold = 0.35, speed = 3 })
	SgKit.beam(g + Vector3.new(0, 30, 0), g, "beamHoly", WHITE, { width = 1.4, seconds = 0.7, hold = 0.3, speed = 5 })
	SgKit.core(at, color:Lerp(WHITE, 0.4), 4, 0.3, s)
	SgKit.disc(g, "runeCleric", 3.5, color, { seconds = 1.2, from = 0.3, grow = 0.25, alpha = 0.15, spin = 0.8 })
	SgKit.ring(
		g + Vector3.new(0, 0.5, 0),
		"glow",
		GOLD,
		18,
		10,
		{ life = { 0.35, 0.5 }, size = { 0.6, 0.1 }, simple = s }
	)
	SgKit.spray(g + Vector3.new(0, 6, 0), "feather", WHITE, 10, {
		area = Vector3.new(4, 1, 4),
		speed = { 0.3, 1 },
		life = { 1.4, 2 },
		size = { 0.6, 0.45 },
		alpha = { 0.1, 1 },
		rot = { 0, 360 },
		rotSpeed = { -60, 60 },
		accel = Vector3.new(0, -2.5, 0),
		drag = 1,
		emission = 0.6,
		simple = s,
	})
	if not s then
		SgKit.flash(at, color, 16, 3, 0.3)
	end
end

-- Kapłan A (pakiet B) Zenith: the Light Ray held as a beam. One tick of a warm sun ray from the weapon's tip to the
-- target, swelling every tick (`wave`): a deep gold glow body (a body of colour, little added light, so the bloom does not
-- wash it to cream), the scrolling holy streaks in gold, a crisp white-gold core (beamHoly under its THIN width is a
-- core anyway) and a burst of white sparks and a small sun on the target; every piece lives one tick and follows both
-- ends. No pink: gold, pale gold and white only.
pieces.sgcZenithBeam = function(ctx: Ctx)
	local target = ctx.target
	local launch = ctx.launch
	if not target or not launch then
		return
	end
	local s = ctx.simple
	local n = math.max(1, ctx.wave)
	local interval = tonumber(ctx.skill.interval) or 0.5
	local seconds = interval + 0.08
	local function ends(): (Vector3?, Vector3?)
		if not target.Parent then
			return nil, nil
		end
		return launch(), SgKit.centre(target)
	end
	local a, b = ends()
	if not a or not b then
		return
	end
	local width = math.min(3.4, 1.6 + 0.2 * (n - 1))
	SgKit.beam(a, b, "glow", DEEP_GOLD, {
		width = width * 1.9,
		seconds = seconds,
		hold = 0.8,
		alpha = 0.5,
		emission = 0.5,
		follow = ends,
	})
	SgKit.beam(a, b, "beamHoly", GOLD, {
		width = width,
		seconds = seconds,
		hold = 0.8,
		alpha = 0.15,
		speed = 7,
		follow = ends,
	})
	SgKit.beam(a, b, "beamHoly", PALE, {
		width = width * 0.4,
		seconds = seconds,
		hold = 0.8,
		brightness = 2,
		core = true,
		follow = ends,
	})
	local toward = if (b - a).Magnitude > 0.5 then (b - a).Unit else UP
	SgKit.spray(b, "spark", PALE:Lerp(WHITE, 0.5), 8 + n, {
		dir = -toward,
		spread = 50,
		speed = { 8, 16 },
		drag = 4,
		life = { 0.2, 0.35 },
		size = { 0.35, 0 },
		simple = s,
	})
	SgKit.spray(b, "glow", GOLD:Lerp(WHITE, 0.35), 1, {
		exact = true,
		speed = { 0, 0 },
		life = { seconds, seconds },
		sizeSeq = ns(0, 1.2 + 0.15 * n, 1, 2 + 0.2 * n),
		alphaSeq = ns(0, 0.25, 1, 1),
	})
	-- the weapon's tip burns where the ray leaves it
	SgKit.spray(a, "glow", PALE, 1, {
		exact = true,
		speed = { 0, 0 },
		life = { seconds, seconds },
		sizeSeq = ns(0, math.min(2.4, 1 + 0.15 * n), 1, 0.6),
		alphaSeq = ns(0, 0.2, 1, 1),
	})
end

-- Kapłan A (pakiet B) Zenith: the ray leaping on from the target (`from`) to an enemy near it, thinner, gold and white.
pieces.sgcZenithJump = function(ctx: Ctx)
	local from, target = ctx.from, ctx.target
	if gone(from) or gone(target) then
		return
	end
	local interval = tonumber(ctx.skill.interval) or 0.5
	local seconds = interval + 0.08
	local function ends(): (Vector3?, Vector3?)
		if gone(from) or gone(target) then
			return nil, nil
		end
		return SgKit.centre(from :: Model), SgKit.centre(target :: Model)
	end
	local a, b = ends()
	if not a or not b then
		return
	end
	SgKit.beam(a, b, "glow", DEEP_GOLD, { width = 1.6, seconds = seconds, hold = 0.7, alpha = 0.55, follow = ends })
	SgKit.beam(a, b, "beamHoly", PALE, {
		width = 0.45,
		seconds = seconds,
		hold = 0.7,
		brightness = 1.6,
		core = true,
		follow = ends,
	})
	SgKit.spray(b, "spark", PALE:Lerp(WHITE, 0.5), 5, {
		speed = { 5, 10 },
		drag = 4,
		life = { 0.15, 0.3 },
		size = { 0.3, 0 },
		simple = ctx.simple,
	})
end

return {
	pieces = pieces,
}
