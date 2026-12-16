--!strict
-- The Warrior's skill signatures (owner 2026-12-08: "każda umiejętność inna, dużo particli, nie kwadraty"): the
-- `sgw` pieces named in Data/SkillVfx (castFx while the cast gathers, releaseFx when it is let go, impact lists
-- when the blow lands), described in Data/SgVfxWarrior, registered through Vfx/LmPieces. Built only from Vfx/SgKit:
-- textured particles, beams, trails on invisible carriers and glowing ground images.
-- The class's look: steel, weight, earth and fury. Steel glints and white-hot spark showers on blade hits, rolling
-- dust and stone debris on slams, heat and embers on rage, golden light on the shield school (Guardian), crimson
-- energy on the two-handed school (glowing energy, sparks and charcoal smoke only: never droplets or a red mist, nothing
-- that reads as blood). Every skill has four pieces of its own: the
-- wind-up (cast), the core flash, the body (the skill's shape) and what lingers (trail); a few add one for allies.

local LmTypes = require(script.Parent.LmTypes)
local SgKit = require(script.Parent.SgKit)

type Ctx = LmTypes.Ctx
type Piece = LmTypes.Piece
type EmitOpts = SgKit.EmitOpts
type DiscOpts = SgKit.DiscOpts
type Follow = SgKit.Follow
type Path = (u: number) -> Vector3?

local kp = SgKit.kp
local rng = SgKit.rng
local WHITE = SgKit.WHITE
local UP = Vector3.yAxis

local pieces: { [string]: Piece } = {}

-- Palette ------------------------------------------------------------------------------------------------------------

local STEEL = Color3.fromHex("#DCE6F2")
local STEEL_DEEP = Color3.fromHex("#6F849C") -- blue steel with a body (Blade Whirl's sweeps)
local STEEL_DARK = Color3.fromHex("#46566A") -- dark blue steel (Blade Whirl's disc: a ground image is drawn brighter)
local HOT = Color3.fromHex("#FFE6A8") -- white-hot metal
local SPARK = Color3.fromHex("#FFC35C")
local EMBER = Color3.fromHex("#FF6A24")
local HEAT = Color3.fromHex("#FF8E3C")
local DUST = Color3.fromHex("#9C8A72")
local DUST_DARK = Color3.fromHex("#6B5D4C")
local ROCK = Color3.fromHex("#5E5348")
local CRACK = Color3.fromHex("#2A221C")
local GOLD = Color3.fromHex("#F2C14E")
local GOLD_PALE = Color3.fromHex("#FFF1BE")
local GOLD_DEEP = Color3.fromHex("#E0962A") -- (Studio round 12: pale gold under bloom read as a yellow screen) amber gold
-- (Studio round 12: Carnage's "dark-red droplets READ AS BLOOD": the darkSpark texture is a droplet, and dark red smoke
-- on a body reads as a mist of blood) the fury is glowing energy (RAGE, never lightened toward white: that is pink)
-- and charcoal smoke (ASH); the droplet texture and dark red mist are never used on this class. (Round 14: the deep
-- crimson glows and the red-black smoke still read as blood) a glow of fury burns red-orange (FURY), smoke is ASH.
local RAGE = Color3.fromHex("#D8352A")
local FURY = RAGE:Lerp(EMBER, 0.3)
local ASH = Color3.fromHex("#2E2828")

-- Helpers ------------------------------------------------------------------------------------------------------------

local function ns(points: { { number } }): NumberSequence
	local keys = {}
	for _, p in points do
		table.insert(keys, kp(p[1], p[2]))
	end
	return NumberSequence.new(keys)
end

-- SgKit calls with the piece's `simple` filled in.
local function spray(ctx: Ctx, at: SgKit.Point, key: string, color: Color3, n: number, o: EmitOpts)
	o.simple = ctx.simple
	SgKit.spray(at, key, color, n, o)
end

local function ring(ctx: Ctx, at: Vector3, key: string, color: Color3, n: number, speed: number, o: EmitOpts)
	o.simple = ctx.simple
	SgKit.ring(at, key, color, n, speed, o)
end

local function stream(
	ctx: Ctx,
	follow: Follow,
	key: string,
	color: Color3,
	rate: number,
	seconds: number,
	o: EmitOpts
): () -> ()
	o.simple = ctx.simple
	return SgKit.stream(follow, key, color, rate, seconds, o)
end

local function gather(
	ctx: Ctx,
	follow: Follow,
	key: string,
	color: Color3,
	radius: number,
	rate: number,
	seconds: number,
	o: EmitOpts
): () -> ()
	o.simple = ctx.simple
	return SgKit.gather(follow, key, color, radius, rate, seconds, o)
end

-- A light only near the camera on a good level (`simple`: none).
local function light(ctx: Ctx, at: Vector3, color: Color3, range: number, brightness: number, seconds: number)
	if not ctx.simple then
		SgKit.flash(at, color, range, brightness, seconds)
	end
end

-- A cast was cut short (a fizzle, the caster's death): its streams stop, its ground images go out.
local function cut(ctx: Ctx): boolean
	local cancelled = ctx.cancelled
	return cancelled ~= nil and cancelled()
end

local function gated(ctx: Ctx, f: Follow): Follow
	return function(): CFrame?
		if cut(ctx) then
			return nil
		end
		return f()
	end
end

-- The live weapon tip of a cast (ctx.launch), else the model's tip.
local function tipOf(ctx: Ctx): Follow
	local launch = ctx.launch
	local caster = ctx.caster
	if launch then
		return gated(ctx, function(): CFrame?
			if not caster or not caster.Parent then
				return nil
			end
			return CFrame.new(launch())
		end)
	end
	return gated(ctx, SgKit.follow(caster, "tip"))
end

-- A live point of the caster ("l", "r", "head", "feet", "chest"...) that stops with the cast.
local function partOf(ctx: Ctx, where: string): Follow
	return gated(ctx, SgKit.follow(ctx.caster, where))
end

-- A live point of a model as a centre (lifted), nil once the model or the cast is gone.
local function centreOf(ctx: Ctx, model: Model?, where: string, lift: number): () -> Vector3?
	return function(): Vector3?
		if cut(ctx) then
			return nil
		end
		local p = SgKit.point(model, where)
		return if p then p + Vector3.new(0, lift, 0) else nil
	end
end

-- A ground image under the caster for the cast's time, put out when the cast is cut short.
local function castDisc(ctx: Ctx, key: string, radius: number, color: Color3, o: DiscOpts)
	local feet = SgKit.point(ctx.caster, "feet")
	if not feet then
		return
	end
	local caster = ctx.caster
	o.seconds = o.seconds or (ctx.seconds + 0.35)
	o.follow = function(): Vector3?
		return SgKit.point(caster, "chest")
	end
	local stop = SgKit.disc(feet, key, radius, color, o)
	SgKit.over(ctx.seconds, function(): boolean?
		if cut(ctx) then
			stop()
			return false
		end
		return nil
	end)
end

-- A point moving along `path` over `seconds` as a Follow (nil once there): streams poured along a path.
local function mover(path: Path, seconds: number): Follow
	local pos = path(0)
	local done = false
	SgKit.over(seconds, function(u: number): boolean?
		pos = path(u)
		return nil
	end, function()
		done = true
	end)
	return function(): CFrame?
		if done or not pos then
			return nil
		end
		return CFrame.new(pos)
	end
end

local function flatUnit(v: Vector3, fallback: Vector3): Vector3
	local f = Vector3.new(v.X, 0, v.Z)
	return if f.Magnitude > 1e-3 then f.Unit else fallback
end

-- The blow's frame: the event's facing (caster -> target, a cone's origin), else the caster's facing at the point.
local function frameOf(ctx: Ctx): CFrame
	local f = ctx.frame
	if f then
		return f
	end
	local at = ctx.at or SgKit.point(ctx.caster, "chest") or Vector3.zero
	return CFrame.lookAt(at, at + SgKit.facing(ctx.caster))
end

local function lookOf(ctx: Ctx): Vector3
	return flatUnit(frameOf(ctx).LookVector, SgKit.facing(ctx.caster))
end

local function sideOf(look: Vector3): Vector3
	local s = look:Cross(UP)
	return if s.Magnitude > 1e-3 then s.Unit else Vector3.xAxis
end

local function yawOf(dir: Vector3): number
	return math.atan2(-dir.X, -dir.Z)
end

-- Where the swing starts: the caster's chest, else the blow frame's origin.
local function originOf(ctx: Ctx): Vector3
	return SgKit.point(ctx.caster, "chest") or frameOf(ctx).Position
end

-- An arc of a swing round `frame` (degrees from -> to round its up axis, rolled by `tilt`) at `radius`.
local function swing(frame: CFrame, radius: number, from: number, to: number, tilt: number): Path
	local base = CFrame.new(frame.Position, frame.Position + flatUnit(frame.LookVector, Vector3.new(0, 0, -1)))
		* CFrame.Angles(0, 0, math.rad(tilt))
	-- (2026-12-09: a steep slash's low end dipped two studs into the ground, where its trail is hidden: the arc
	-- skims the ground there instead)
	local floor = SgKit.ground(frame.Position).Y + 0.35
	return function(u: number): Vector3?
		local a = math.rad(from + (to - from) * u)
		local p = (base * CFrame.Angles(0, a, 0) * CFrame.new(0, 0, -radius)).Position
		return if p.Y < floor then Vector3.new(p.X, floor, p.Z) else p
	end
end

-- The heart of a blow: a star of `key` (hitStar, rays, star) flashing over a soft core, and a light. (Studio round 13,
-- 2026-12-09: a crimson heart's light at 5 over 14 studs tinted the whole frame salmon, its star lightened toward white
-- read pink) a red heart's star brightens toward warm gold (SgKit.lighten) and it lights warm orange, softer and nearer.
-- (Round 14: a red core 4.5 studs across still read as a red ball, Cleave's steel light at 5 over 12 studs washed the
-- frame) a red heart's core is smaller (its haze orange, SgKit.core), every heart lights softer and nearer.
local function heart(ctx: Ctx, at: Vector3, color: Color3, size: number, key: string, star: number, glare: number?)
	local red = SgKit.isRed(color)
	spray(ctx, at, key, SgKit.lighten(color, 0.4), 2, {
		speed = { 0, 0 },
		life = { 0.14, 0.2 },
		sizeSeq = ns({ { 0, star * 0.4 }, { 0.25, star }, { 1, star * 1.2 } }),
		alphaSeq = ns({ { 0, 0 }, { 0.6, 0.3 }, { 1, 1 } }),
		rot = { 0, 360 },
		exact = true,
		zOffset = 2,
	})
	SgKit.core(at, color, if red then size * 0.75 else size, 0.24, ctx.simple)
	if red then
		light(ctx, at, EMBER, size * 2.2, glare or 1.8, 0.3)
	else
		light(ctx, at, color, size * 3, glare or 3, 0.3)
	end
end

-- A single-target swing's arc round the Warrior: SkillVfx `slash` (degrees from -> to, its tilt) at the target's
-- distance. (Studio round 13, 2026-12-09: the shared painted swoosh, 14-16 studs across, and the weapon's trail read as
-- "a huge opaque red sheet" on Rend and Brutal Strike) Drawn like Cleave's crescent: a band by beams bent like arcs
-- (round at any frame rate) caught up to the blade at the hit (`pre`), a thin hot edge on its outside.
type Sweep = {
	body: Color3,
	tail: Color3, -- the band fading out
	edge: Color3,
	edgeTail: Color3,
	width: number?, -- the band (default 1.3)
	white: number?, -- the band's core toward its light (default 0)
	emission: number?, -- the band's LightEmission (default 0.85: glowing energy; steel keeps a body at 0.45)
	lean: boolean?, -- the band without its translucent body (two beams fewer per arc)
	sparks: boolean?, -- the edge throws sparks
}
local SWING_SECONDS = 0.14
local SWING_PRE = 0.06

local function bladeSweep(ctx: Ctx, look: Sweep)
	local at = ctx.at
	if not at then
		return
	end
	local spec = ctx.entry and ctx.entry.slash
	local from = spec and tonumber(spec.from) or 70
	local to = spec and tonumber(spec.to) or -70
	local tilt = spec and tonumber(spec.tilt) or 55
	local origin = originOf(ctx)
	local frame = CFrame.lookAt(origin, origin + lookOf(ctx))
	local reach = math.clamp((at - origin).Magnitude, 3, 6)
	local width = look.width or 1.3
	local arcs = math.max(1, math.ceil(math.abs(from - to) / 100))
	SgKit.ribbon(swing(frame, reach, from, to, tilt), SWING_SECONDS, look.body, {
		width = width,
		life = 0.26,
		key = "trailStreak",
		to = look.tail,
		white = look.white or 0,
		emission = look.emission or 0.85,
		brightness = 1.1,
		simple = ctx.simple,
		beams = arcs,
		coreOnly = look.lean,
		pre = SWING_PRE,
	})
	SgKit.ribbon(swing(frame, reach + width * 0.45, from, to, tilt), SWING_SECONDS, look.edge, {
		width = 0.4,
		life = 0.18,
		key = "trailStreak",
		to = look.edgeTail,
		white = 0,
		simple = ctx.simple,
		beams = arcs,
		coreOnly = true,
		pre = SWING_PRE,
		emit = if look.sparks then "spark" else nil,
		rate = 300,
		emitOpts = {
			speed = { 3, 9 },
			life = { 0.25, 0.45 },
			size = { 0.3, 0 },
			parallel = true,
			squash = -0.6,
			drag = 2,
			accel = Vector3.new(0, -30, 0),
			simple = ctx.simple,
		},
	})
end

-- Dust thrown up and rolling (the texture lit like the scene).
local function dustPuff(ctx: Ctx, at: Vector3, color: Color3, n: number, size: number, o: EmitOpts?)
	local base: EmitOpts = {
		speed = { 3, 7 },
		life = { 0.7, 1.2 },
		sizeSeq = ns({ { 0, size * 0.5 }, { 1, size * 1.6 } }),
		alphaSeq = ns({ { 0, 0.4 }, { 0.5, 0.6 }, { 1, 1 } }),
		drag = 3,
		accel = Vector3.new(0, 1.5, 0),
		rot = { 0, 360 },
		rotSpeed = { -50, 50 },
		emission = 0,
	}
	for k, v in (o or {}) :: any do
		(base :: any)[k] = v
	end
	spray(ctx, at, "smoke", color, n, base)
end

-- Stone chips thrown up on arcs and falling back.
local function debris(ctx: Ctx, at: SgKit.Point, n: number, speed: number, o: EmitOpts?)
	local base: EmitOpts = {
		speed = { speed * 0.5, speed },
		life = { 0.6, 1 },
		size = { 0.5, 0.35 },
		accel = Vector3.new(0, -55, 0),
		drag = 0.4,
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0,
		spread = 50,
	}
	for k, v in (o or {}) :: any do
		(base :: any)[k] = v
	end
	spray(ctx, at, "debris", ROCK, n, base)
end

-- Mighty Strike ------------------------------------------------------------------------------------------------------
-- Steel glints run off the raised blade; a white-hot crescent of sparks along the swing, a shock puff, a shower.

pieces.sgwMightyStrikeCast = function(ctx: Ctx)
	local tip = tipOf(ctx)
	stream(ctx, tip, "spark", STEEL, 45, ctx.seconds, {
		speed = { 0.5, 2 },
		life = { 0.15, 0.3 },
		size = { 0.25, 0 },
		drag = 2,
	})
	gather(ctx, tip, "star", HOT, 2.2, 30, ctx.seconds, {
		size = { 0.4, 0.05 },
		alpha = { 0.5, 0 },
		rotSpeed = { -200, 200 },
	})
end

pieces.sgwMightyStrikeCore = function(ctx: Ctx)
	local at = ctx.at
	if at then
		heart(ctx, at, HOT, 3.2, "hitStar", 6)
	end
end

pieces.sgwMightyStrikeArc = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local frame = CFrame.lookAt(originOf(ctx), originOf(ctx) + lookOf(ctx))
	local reach = math.clamp((at - frame.Position).Magnitude, 3, 6)
	local path = swing(frame, reach, 70, -70, 55)
	-- (Studio round 13: the shared swoosh beside it read as a sheet; a trail of 0.12 s is two or three points at a low
	-- frame rate) a crescent of blue steel with a white-hot edge throwing sparks, drawn by beams
	bladeSweep(ctx, {
		body = STEEL_DEEP:Lerp(STEEL, 0.3),
		tail = STEEL_DARK,
		edge = HOT,
		edgeTail = SPARK,
		white = 0.3,
		emission = 0.45,
		sparks = true,
	})
	local p0, p1 = path(0.4), path(0.6)
	local tangent = if p0 and p1 and (p1 - p0).Magnitude > 1e-3 then (p1 - p0).Unit else lookOf(ctx)
	SgKit.sparks(at, SPARK, 30, 32, { dir = tangent, spread = 35, simple = ctx.simple })
	spray(ctx, at, "smoke", STEEL:Lerp(DUST, 0.5), 14, {
		speed = { 8, 13 },
		life = { 0.35, 0.5 },
		drag = 7,
		sizeSeq = ns({ { 0, 1 }, { 1, 3 } }),
		alphaSeq = ns({ { 0, 0.4 }, { 1, 1 } }),
		emission = 0.2,
		rot = { 0, 360 },
	})
end

pieces.sgwMightyStrikeShower = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	spray(ctx, at, "spark", SPARK, 26, {
		speed = { 8, 16 },
		life = { 0.5, 0.9 },
		size = { 0.28, 0 },
		spread = 50,
		parallel = true,
		squash = -0.5,
		drag = 1,
		accel = Vector3.new(0, -45, 0),
	})
	SgKit.embers(at, EMBER, 12, 1.5, { simple = ctx.simple })
	ring(ctx, SgKit.ground(at) + Vector3.new(0, 0.3, 0), "dust", DUST, 10, 6, {
		life = { 0.5, 0.8 },
		size = { 0.8, 1.8 },
		alpha = { 0.4, 1 },
		emission = 0,
	})
end

-- Charge -------------------------------------------------------------------------------------------------------------
-- Dust kicked from the feet; speed streaks and a dust trail along the path; a burst of dust and sparks at the end.

pieces.sgwChargeCast = function(ctx: Ctx)
	stream(ctx, partOf(ctx, "feet"), "dust", DUST, 60, ctx.seconds + 0.1, {
		area = Vector3.new(2, 0.2, 2),
		speed = { 2, 5 },
		life = { 0.4, 0.7 },
		size = { 0.8, 1.8 },
		alpha = { 0.4, 1 },
		spread = 70,
		drag = 3,
		accel = Vector3.new(0, 2, 0),
		emission = 0,
	})
	local chest = SgKit.point(ctx.caster, "chest")
	if chest then
		spray(ctx, chest, "spark", STEEL, 12, {
			dir = -SgKit.facing(ctx.caster),
			spread = 15,
			speed = { 20, 30 },
			life = { 0.12, 0.2 },
			size = { 0.25, 0 },
			parallel = true,
			squash = -1,
		})
	end
end

pieces.sgwChargeRush = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local raw = ctx.data.from
	local look = lookOf(ctx)
	local from: Vector3 = if typeof(raw) == "Vector3" then raw else at - look * 10
	local path = at - from
	if path.Magnitude < 1 then
		return
	end
	local side = sideOf(flatUnit(path, look))
	local lanes = { { -0.9, 0.4 }, { 0.9, 0.9 }, { 0, 1.8 }, { -0.5, 2.5 }, { 0.6, -0.3 }, { -1.2, 1.4 } }
	for i, lane in lanes do
		local a = from + side * lane[1] + UP * lane[2]
		local b = at + side * lane[1] * 0.4 + UP * lane[2]
		SgKit.ribbon(SgKit.line(a, b), 0.1 + i * 0.015, STEEL, {
			width = 0.22,
			life = 0.28,
			key = "trailStreak",
			simple = ctx.simple,
		})
	end
	local g0 = SgKit.ground(from) + UP * 0.5
	local g1 = SgKit.ground(at) + UP * 0.5
	stream(ctx, mover(SgKit.line(g0, g1), 0.18), "smoke", DUST, 220, 0.2, {
		area = Vector3.new(1.5, 0.3, 1.5),
		speed = { 1, 3 },
		life = { 0.7, 1.1 },
		sizeSeq = ns({ { 0, 1.2 }, { 1, 3.2 } }),
		alphaSeq = ns({ { 0, 0.45 }, { 0.5, 0.65 }, { 1, 1 } }),
		accel = Vector3.new(0, 1.2, 0),
		drag = 2,
		rot = { 0, 360 },
		rotSpeed = { -40, 40 },
		emission = 0,
	})
	stream(ctx, mover(SgKit.line(g0 - UP * 0.3, g1 - UP * 0.3), 0.18), "spark", SPARK, 160, 0.2, {
		speed = { 3, 7 },
		life = { 0.2, 0.35 },
		size = { 0.2, 0 },
		spread = 60,
		parallel = true,
		accel = Vector3.new(0, -30, 0),
	})
end

pieces.sgwChargeImpact = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = lookOf(ctx)
	SgKit.after(tonumber(ctx.entry and ctx.entry.coreDelay) or 0, function()
		heart(ctx, at, HOT, 3.5, "hitStar", 7)
		SgKit.sparks(at, SPARK, 34, 34, { dir = look, spread = 40, simple = ctx.simple })
	end)
end

pieces.sgwChargeDust = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = lookOf(ctx)
	SgKit.after(tonumber(ctx.entry and ctx.entry.coreDelay) or 0, function()
		local g = SgKit.ground(at)
		dustPuff(ctx, g + UP, DUST, 22, 2.5, {
			dir = (look + UP * 0.4).Unit,
			spread = 45,
			speed = { 6, 14 },
			drag = 4,
			life = { 0.8, 1.3 },
		})
		debris(ctx, g + UP * 0.5, 14, 20, { dir = (look + UP).Unit, spread = 35 })
		SgKit.disc(at, "dustRing", 4, DUST, { seconds = 0.8, from = 0.3, grow = 0.4, alpha = 0.3 })
	end)
end

-- Blade Whirl --------------------------------------------------------------------------------------------------------
-- Steel winds in round the body; every wave a tornado of blade ribbons, a glint shell, dust thrown outward.

pieces.sgwBladeWhirlCast = function(ctx: Ctx)
	local centre = centreOf(ctx, ctx.caster, "chest", 0)
	-- (round 6: the whirl read white over the body) blue steel, not near-white; (round 10: "the spin trail thin and
	-- pale, barely visible on the floor") wider, with a body of colour (less added light) that reads on a light floor
	local steel = STEEL_DEEP:Lerp(STEEL, 0.4)
	-- (round 11: a trail turning this fast is a polygon at a low frame rate) drawn by beams, two arcs a streak.
	-- (Studio round 12: "cream and salmon, not steel", "turning against the body") steel to the tail (the class's red
	-- lightened read pink), counterclockwise from above like the spin, from the blade wound back on the right
	local look = SgKit.facing(ctx.caster)
	local wound = math.atan2(look.Z, look.X) + math.pi / 2 + 0.6
	for k = 0, 1 do
		SgKit.ribbon(SgKit.helix(centre, 3.5, 1.4, 2.2, 0, -0.9, wound + k * math.pi), ctx.seconds + 0.05, steel, {
			width = 0.7,
			life = 0.25,
			key = "trailStreak",
			to = STEEL_DARK,
			emission = 0.5,
			white = 0.2,
			brightness = 1.2,
			simple = ctx.simple,
			beams = 2,
		})
	end
	stream(ctx, partOf(ctx, "feet"), "dust", DUST, 50, ctx.seconds, {
		area = Vector3.new(4, 0.2, 4),
		speed = { 1, 3 },
		life = { 0.4, 0.7 },
		size = { 0.7, 1.6 },
		alpha = { 0.5, 1 },
		spread = 30,
		emission = 0,
	})
end

pieces.sgwBladeWhirlCore = function(ctx: Ctx)
	local chest = SgKit.point(ctx.caster, "chest") or ctx.at
	if not chest then
		return
	end
	local r = math.max(3, ctx.radius * 0.55)
	spray(ctx, chest, "star", STEEL, 24, {
		shape = "sphere",
		surface = true,
		area = Vector3.new(r * 2, 2.5, r * 2),
		speed = { 0.5, 1.5 },
		life = { 0.15, 0.3 },
		sizeSeq = ns({ { 0, 0 }, { 0.3, 0.9 }, { 1, 0 } }),
		rot = { 0, 360 },
	})
	-- (Studio review 2026-12-09, round 6: "one big white bloom over the torso whites out the body, no steel disc
	-- readable": a near-white core 4 studs across on the Warrior's own chest) a small blue-steel glint and a dimmer light
	SgKit.core(chest, STEEL_DEEP:Lerp(STEEL, 0.35), 1.6, 0.15, ctx.simple)
	light(ctx, chest, STEEL_DEEP:Lerp(STEEL, 0.5), 12, 1.6, 0.2)
end

-- Studio sweep 2026-12-09 ("the arc is weak and small"): every wave the blade sweeps a full ring of steel round the
-- body at its reach (a second, thinner ring half a turn behind it), the whirl's wind winds up round the body over a
-- spinning swirl on the ground, and sparks fly off the blade's edge.
-- (Studio round 11, 2026-12-09: "draws a SQUARE": the sweeps were trails, which add one point a frame, and at 15 fps the
-- sweep turned a quarter turn a frame) the rings are drawn by beams bent like arcs of a circle (SgKit.ribbon `beams`),
-- round at any frame rate. They turn with the body: counterclockwise seen from above, one turn a wave
-- (Data/SkillMotions whirl, WHIRL_STEP), starting at the front, where the blade passes at every wave.
local WHIRL_TURN = 0.2
pieces.sgwBladeWhirlTornado = function(ctx: Ctx)
	local at = ctx.at or SgKit.point(ctx.caster, "chest")
	if not at then
		return
	end
	local r = ctx.radius
	local caster = ctx.caster
	local fallback = at
	local centre = function(): Vector3?
		return SgKit.point(caster, "chest") or fallback
	end
	local reach = math.clamp(r * 0.8, 3.2, 7)
	local look = SgKit.facing(caster)
	local front = math.atan2(look.Z, look.X)
	-- (Studio review 2026-12-09, round 3: "the disc is weak and whitish, not steel": a darker blue steel with a body of
	-- colour (lower light emission), a bright edge at the sweep's head, sparks thrown off the blade's tip)
	-- (Studio round 12: "cream with salmon, pinkish red at 0.5 s, not steel": the tail turned the class's red and the
	-- head was lightened to near white) steel from head to tail, darker as it fades, the head a cool steel, dimmer beams
	local edge = STEEL_DEEP:Lerp(STEEL, 0.25)
	local ring = SgKit.helix(centre, reach, reach, -0.6, -0.6, -1, front)
	SgKit.ribbon(ring, WHIRL_TURN, edge, {
		width = 2.2,
		life = 0.3,
		key = "trailStreak",
		to = STEEL_DARK,
		emission = 0.5,
		white = 0.4,
		brightness = 1.2,
		simple = ctx.simple,
		beams = 2,
		emit = "spark",
		rate = 70,
		emitOpts = {
			colorSeq = ColorSequence.new(SPARK:Lerp(WHITE, 0.5), SPARK),
			speed = { 6, 14 },
			spread = 40,
			life = { 0.12, 0.25 },
			size = { 0.3, 0 },
			parallel = true,
			drag = 3,
			simple = ctx.simple,
		},
	})
	if not ctx.simple then
		-- a soft glow of steel riding the blade's head round the ring (the beams' body has crisp edges)
		local u = 0
		SgKit.over(WHIRL_TURN, function(t: number): boolean?
			u = t
			return true
		end)
		stream(
			ctx,
			function(): CFrame?
				local p = ring(u)
				return if p then CFrame.new(p) else nil
			end,
			"glow",
			edge:Lerp(STEEL, 0.3),
			60,
			WHIRL_TURN,
			{
				speed = { 0, 0.5 },
				life = { 0.16, 0.24 },
				size = { 1.6, 0.6 },
				alpha = { 0.55, 1 },
				emission = 0.6,
			}
		)
		SgKit.ribbon(
			SgKit.helix(centre, reach * 1.08, reach * 1.08, 0.25, 0.25, -1, front + math.pi),
			WHIRL_TURN,
			STEEL:Lerp(STEEL_DEEP, 0.25),
			{
				width = 1.2,
				life = 0.22,
				key = "trailStreak",
				to = STEEL_DEEP,
				emission = 0.8,
				white = 0.15,
				brightness = 1.2,
				beams = 2,
				coreOnly = true,
			}
		)
	end
	-- (Studio review 2026-12-09: "no ring of steel at the blades' height, it reads as a shock wave on the ground"): a
	-- whirling disc of steel at the blades' height, turning with the body
	local function blades(): Vector3?
		local c = centre()
		return if c then c + Vector3.new(0, -0.3, 0) else nil
	end
	local level = blades()
	if level then
		-- (round 4: "big soft white / pale blue discs, not steel": the image is drawn 1.6x bright, so a darker steel)
		SgKit.disc(level, "swirl", reach, STEEL_DARK, {
			seconds = 0.42,
			from = 0.75,
			grow = 0.3,
			alpha = 0.1,
			spin = 16,
			onGround = false,
			follow = blades,
		})
	end
	if not ctx.simple then
		-- the whirl's wind winding up round the body with it (half a turn each)
		for k = 0, 1 do
			SgKit.ribbon(
				SgKit.helix(centre, r * 0.3, r * 0.55, -1.8 + 0.6 * k, 1.2 + 0.6 * k, -0.45, front + 0.5 + k * math.pi),
				0.3,
				STEEL_DEEP:Lerp(STEEL, 0.35),
				{
					width = 0.95,
					life = 0.28,
					key = "trailStreak",
					to = STEEL_DARK,
					emission = 0.5,
					white = 0.2,
					brightness = 1.2,
					beams = 1,
					coreOnly = true,
				}
			)
		end
	end
	-- the whirl's wind sweeping the dust round under the feet (was a near-white swirl)
	SgKit.disc(
		at,
		"swirl",
		math.max(3, r * 0.85),
		DUST:Lerp(STEEL_DEEP, 0.35),
		{ seconds = 0.55, spin = 9, from = 0.6, alpha = 0.35 }
	)
end

pieces.sgwBladeWhirlDust = function(ctx: Ctx)
	local at = SgKit.point(ctx.caster, "feet") or ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	SgKit.dustRing(at, r * 0.6, DUST, 18, ctx.simple)
	-- sparks fly off the blades' edge at their height, skidding out over the ground
	ring(ctx, at + UP * 1.6, "spark", SPARK, 28, r * 2.6, {
		spread = 12,
		life = { 0.2, 0.4 },
		size = { 0.35, 0 },
		parallel = true,
		squash = -0.6,
		accel = Vector3.new(0, -30, 0),
		drag = 3,
	})
end

-- Taunt --------------------------------------------------------------------------------------------------------------
-- A red heat swells in the chest; a provoking pulse: red rings sweep in from the edge, embers pulled to the caster.

pieces.sgwTauntCast = function(ctx: Ctx)
	local chest = partOf(ctx, "chest")
	gather(ctx, chest, "spark", ctx.color, 3, 50, ctx.seconds, { size = { 0.3, 0.1 } })
	stream(ctx, chest, "glow", ctx.color, 20, ctx.seconds, {
		speed = { 0, 0 },
		life = { 0.15, 0.25 },
		size = { 1.5, 3 },
		alpha = { 0.6, 1 },
		locked = true,
	})
end

pieces.sgwTauntPulse = function(ctx: Ctx)
	local at = SgKit.point(ctx.caster, "chest") or ctx.at
	if at then
		heart(ctx, at, ctx.color, 4.5, "rays", 8)
	end
end

pieces.sgwTauntPull = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = math.max(4, ctx.radius)
	local g = SgKit.ground(at)
	local color = ctx.color
	for i = 0, 1 do
		SgKit.after(i * 0.16, function()
			SgKit.disc(g, "ring", 1.2, color, { from = r / 1.2, grow = 0.9, seconds = 0.45, alpha = 0.15 })
		end)
	end
	local life = 0.45
	spray(ctx, CFrame.new(g + UP * 1.4), "spark", color:Lerp(EMBER, 0.3), 50, {
		shape = "sphere",
		surface = true,
		inward = true,
		area = Vector3.new(r * 2, 2, r * 2),
		speed = { r / life * 0.95, r / life },
		life = { life * 0.9, life },
		size = { 0.4, 0.15 },
		alphaSeq = ns({ { 0, 0.8 }, { 0.3, 0.1 }, { 1, 0.4 } }),
		parallel = true,
		squash = -0.5,
	})
	spray(ctx, CFrame.new(g + UP * 0.8), "smoke", ASH:Lerp(DUST_DARK, 0.4), 20, {
		shape = "sphere",
		surface = true,
		inward = true,
		area = Vector3.new(r * 2, 1, r * 2),
		speed = { r / 0.6 * 0.9, r / 0.6 },
		life = { 0.55, 0.6 },
		sizeSeq = ns({ { 0, 3 }, { 1, 1.2 } }),
		alphaSeq = ns({ { 0, 1 }, { 0.3, 0.5 }, { 1, 1 } }),
		emission = 0,
		rot = { 0, 360 },
	})
end

pieces.sgwTauntEmbers = function(ctx: Ctx)
	local caster = ctx.caster
	local simple = ctx.simple
	local color = ctx.color
	SgKit.after(0.4, function()
		local feet = SgKit.point(caster, "feet")
		if not feet then
			return
		end
		SgKit.embers(feet, color, 26, 3, { simple = simple, life = { 0.8, 1.4 } })
		SgKit.spray(feet + UP * 1.5, "glow", color, 6, {
			area = Vector3.new(2.5, 3, 2.5),
			speed = { 0.5, 1.5 },
			life = { 0.6, 0.9 },
			size = { 2, 3.5 },
			alpha = { 0.75, 1 },
			simple = simple,
		})
	end)
end

-- Bloodlust ----------------------------------------------------------------------------------------------------------
-- A glow of fury draws into the body; an aura flare: a burst of heat, a ring of smoke rolling, a rising column, embers.

pieces.sgwBloodlustCast = function(ctx: Ctx)
	gather(ctx, partOf(ctx, "chest"), "glow", FURY, 4, 40, ctx.seconds, { size = { 0.9, 0.3 }, alpha = { 0.7, 0.2 } })
	stream(ctx, partOf(ctx, "feet"), "spark", EMBER, 30, ctx.seconds, {
		area = Vector3.new(2.5, 0.3, 2.5),
		speed = { 2, 5 },
		spread = 15,
		life = { 0.4, 0.8 },
		size = { 0.2, 0 },
		to = RAGE,
		accel = Vector3.new(0, 6, 0),
	})
end

pieces.sgwBloodlustFlare = function(ctx: Ctx)
	local at = SgKit.point(ctx.caster, "chest") or ctx.at
	if at then
		heart(ctx, at, RAGE, 5, "star", 8)
	end
end

pieces.sgwBloodlustMist = function(ctx: Ctx)
	local chest = SgKit.point(ctx.caster, "chest") or ctx.at
	if not chest then
		return
	end
	local feet = SgKit.ground(chest)
	-- (Studio round 12, the blood rule) a burst of glowing heat, not a crimson mist; the rolling ring is charcoal smoke
	spray(ctx, chest, "smoke", RAGE:Lerp(EMBER, 0.5), 24, {
		shape = "sphere",
		area = Vector3.new(3, 3, 3),
		speed = { 4, 8 },
		drag = 3,
		sizeSeq = ns({ { 0, 2 }, { 1, 5 } }),
		life = { 0.6, 0.9 },
		alphaSeq = ns({ { 0, 0.45 }, { 0.6, 0.7 }, { 1, 1 } }),
		emission = 0.7,
		rot = { 0, 360 },
		rotSpeed = { -60, 60 },
	})
	ring(ctx, feet + UP * 0.4, "smoke", ASH, 18, 12, {
		life = { 0.8, 1.2 },
		sizeSeq = ns({ { 0, 1.5 }, { 1, 4 } }),
		alphaSeq = ns({ { 0, 0.4 }, { 1, 1 } }),
		emission = 0,
		rot = { 0, 360 },
	})
	stream(ctx, SgKit.fixedFrame(feet + UP * 0.3), "glow", FURY, 50, 0.5, {
		area = Vector3.new(2, 0.2, 2),
		speed = { 6, 10 },
		spread = 10,
		life = { 0.4, 0.6 },
		size = { 1.2, 0.2 },
		alpha = { 0.4, 1 },
	})
	SgKit.disc(feet, "ring", 4, FURY, { seconds = 0.6, from = 0.3, grow = 0.5, alpha = 0.2 })
end

pieces.sgwBloodlustEmbers = function(ctx: Ctx)
	local feet = SgKit.point(ctx.caster, "feet") or ctx.at
	if not feet then
		return
	end
	SgKit.embers(feet, RAGE:Lerp(EMBER, 0.4), 30, 3, { simple = ctx.simple, life = { 1, 1.8 } })
	spray(ctx, feet + UP * 2, "glow", FURY, 10, {
		area = Vector3.new(3, 3, 3),
		speed = { 0.5, 2 },
		spread = 30,
		life = { 0.8, 1.2 },
		size = { 0.5, 0 },
		accel = Vector3.new(0, 3, 0),
	})
end

-- Earthquake ---------------------------------------------------------------------------------------------------------
-- The ground trembles round the feet; a rolling ring of dust and stone thrown out to the edge, pebbles raining back.

pieces.sgwEarthquakeCast = function(ctx: Ctx)
	local feet = partOf(ctx, "feet")
	stream(ctx, feet, "debris", ROCK, 30, ctx.seconds, {
		area = Vector3.new(6, 0.2, 6),
		speed = { 3, 6 },
		spread = 20,
		life = { 0.35, 0.5 },
		size = { 0.35, 0.3 },
		accel = Vector3.new(0, -40, 0),
		rotSpeed = { -200, 200 },
		emission = 0,
	})
	stream(ctx, feet, "dust", DUST, 30, ctx.seconds, {
		area = Vector3.new(5, 0.2, 5),
		speed = { 0.5, 1.5 },
		life = { 0.5, 0.8 },
		size = { 1, 2 },
		alpha = { 0.5, 1 },
		spread = 40,
		emission = 0,
	})
end

pieces.sgwEarthquakeCore = function(ctx: Ctx)
	local at = ctx.at
	if at then
		heart(ctx, SgKit.ground(at) + UP * 1.2, ctx.color:Lerp(HOT, 0.4), 5, "rays", 9)
	end
end

pieces.sgwEarthquakeRoll = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at)
	SgKit.dustRing(at, r, DUST, 34, ctx.simple)
	local simple = ctx.simple
	SgKit.after(0.16, function()
		SgKit.ring(g + UP * 0.6, "smoke", DUST_DARK, 22, r * 1.6, {
			life = { 0.8, 1.2 },
			sizeSeq = ns({ { 0, r * 0.2 }, { 1, r * 0.45 } }),
			alphaSeq = ns({ { 0, 0.4 }, { 1, 1 } }),
			emission = 0,
			spread = 6,
			rot = { 0, 360 },
			simple = simple,
		})
	end)
	ring(ctx, g + UP * 0.5, "debris", ROCK, 30, r * 1.8, {
		spread = 35,
		accel = Vector3.new(0, -55, 0),
		drag = 0.5,
		size = { 0.55, 0.4 },
		life = { 0.7, 1 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0,
	})
	SgKit.disc(at, "dustRing", r, DUST, { seconds = 1.1, from = 0.15, grow = 0.45, alpha = 0.25 })
	SgKit.disc(at, "cracks", r * 0.55, CRACK, { seconds = 1.8, from = 0.8, grow = 0.1, alpha = 0.15 })
end

pieces.sgwEarthquakeSettle = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at)
	local simple = ctx.simple
	SgKit.after(0.3, function()
		SgKit.spray(g + UP * 6, "debris", ROCK, 24, {
			area = Vector3.new(r * 1.5, 1, r * 1.5),
			speed = { 0, 2 },
			spread = 180,
			life = { 0.5, 0.8 },
			size = { 0.4, 0.3 },
			accel = Vector3.new(0, -40, 0),
			rotSpeed = { -200, 200 },
			emission = 0,
			simple = simple,
		})
	end)
	spray(ctx, g + UP * 1.2, "smoke", DUST, 14, {
		area = Vector3.new(r * 1.4, 1.5, r * 1.4),
		speed = { 0.3, 1 },
		life = { 1.4, 2 },
		sizeSeq = ns({ { 0, 3 }, { 1, 6 } }),
		alphaSeq = ns({ { 0, 1 }, { 0.3, 0.6 }, { 1, 1 } }),
		emission = 0,
		rot = { 0, 360 },
		rotSpeed = { -20, 20 },
	})
end

-- Intercept ----------------------------------------------------------------------------------------------------------
-- A glint off the shield; a golden streak arcs to the ally, a flash where the Warrior lands, a ward and a tether.

pieces.sgwInterceptCast = function(ctx: Ctx)
	stream(ctx, partOf(ctx, "l"), "star", GOLD, 40, ctx.seconds + 0.05, {
		speed = { 0.5, 2 },
		life = { 0.2, 0.35 },
		size = { 0.5, 0 },
		rotSpeed = { -180, 180 },
	})
	stream(ctx, partOf(ctx, "feet"), "dust", DUST, 40, ctx.seconds + 0.05, {
		area = Vector3.new(2, 0.2, 2),
		speed = { 2, 4 },
		spread = 60,
		life = { 0.4, 0.6 },
		size = { 0.8, 1.6 },
		alpha = { 0.45, 1 },
		emission = 0,
	})
end

pieces.sgwInterceptLeap = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local raw = ctx.data.from
	local from: Vector3 = if typeof(raw) == "Vector3" then raw else at - lookOf(ctx) * 10
	if (at - from).Magnitude < 1 then
		return
	end
	SgKit.ribbon(SgKit.arc(from, at, 1.5), 0.18, GOLD, {
		width = 1.4,
		life = 0.35,
		key = "trailSoft",
		simple = ctx.simple,
		emit = "star",
		rate = 160,
		emitOpts = {
			speed = { 0.5, 2 },
			life = { 0.3, 0.6 },
			size = { 0.45, 0 },
			rotSpeed = { -180, 180 },
			simple = ctx.simple,
		},
	})
	SgKit.ribbon(SgKit.arc(from + UP * 0.8, at + UP * 0.8, 1.2), 0.16, GOLD_PALE, {
		width = 0.35,
		life = 0.25,
		key = "trailStreak",
		simple = ctx.simple,
	})
end

pieces.sgwInterceptLand = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	heart(ctx, at, GOLD, 3.5, "hitStar", 6)
	SgKit.dustRing(at, 3, DUST, 14, ctx.simple)
end

-- On the guarded ally (the event's target, every ally of `al`): a tether of light from the Warrior, a ring and motes.
pieces.sgwInterceptWard = function(ctx: Ctx)
	local ally = ctx.target or ctx.caster
	local p = SgKit.point(ally, "chest")
	if not ally or not p then
		return
	end
	local caster = ctx.caster
	if caster and caster ~= ally then
		local a = SgKit.point(caster, "chest")
		if a then
			SgKit.beam(a, p, "beamHoly", GOLD, {
				width = 0.9,
				seconds = 1,
				hold = 0.5,
				speed = 4,
				follow = function(): (Vector3?, Vector3?)
					return SgKit.point(caster, "chest"), SgKit.point(ally, "chest")
				end,
			})
		end
	end
	SgKit.ribbon(SgKit.helix(centreOf(ctx, ally, "chest", -0.5), 2, 1.6, -1.5, 2, 1.5), 0.7, GOLD, {
		width = 0.4,
		life = 0.3,
		key = "trailSoft",
		simple = ctx.simple,
	})
	spray(ctx, p, "star", GOLD_PALE, 22, {
		shape = "sphere",
		surface = true,
		area = Vector3.new(5, 6, 5),
		speed = { 0, 0.4 },
		life = { 0.3, 0.6 },
		sizeSeq = ns({ { 0, 0 }, { 0.3, 0.6 }, { 1, 0 } }),
		rot = { 0, 360 },
	})
	spray(ctx, p + UP * 2, "glow", GOLD, 12, {
		area = Vector3.new(2.5, 0.5, 2.5),
		speed = { 1, 2 },
		dir = -UP,
		spread = 20,
		life = { 0.8, 1.1 },
		size = { 0.4, 0 },
	})
	SgKit.disc(p, "ring", 2.5, GOLD, { seconds = 0.9, from = 0.5, grow = 0.3, alpha = 0.2 })
end

-- Last Bastion -------------------------------------------------------------------------------------------------------
-- Gold gathers on the shield arm over a forming rune; a dome of light flares round the Warrior, motes fall.

pieces.sgwLastBastionCast = function(ctx: Ctx)
	gather(ctx, partOf(ctx, "l"), "glow", GOLD, 3, 45, ctx.seconds, { size = { 0.7, 0.2 } })
	castDisc(ctx, "runeWarrior", 3.5, GOLD, { from = 0.5, grow = 0.8, spin = 1.2, alpha = 0.2 })
end

pieces.sgwLastBastionFlare = function(ctx: Ctx)
	local at = SgKit.point(ctx.caster, "chest") or ctx.at
	if at then
		heart(ctx, at, GOLD, 5, "star", 8)
	end
end

pieces.sgwLastBastionDome = function(ctx: Ctx)
	local at = SgKit.point(ctx.caster, "feet") or ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local d = 10
	spray(ctx, CFrame.new(g), "star", GOLD_PALE, 60, {
		shape = "sphere",
		surface = true,
		area = Vector3.new(d, d, d),
		speed = { 0, 0.3 },
		life = { 0.5, 0.9 },
		sizeSeq = ns({ { 0, 0 }, { 0.25, 0.6 }, { 1, 0 } }),
		rot = { 0, 360 },
		rotSpeed = { -90, 90 },
	})
	spray(ctx, CFrame.new(g), "glow", GOLD, 24, {
		shape = "sphere",
		surface = true,
		area = Vector3.new(d, d, d),
		speed = { 0, 0 },
		life = { 0.4, 0.6 },
		size = { 2.5, 3.5 },
		alpha = { 0.75, 1 },
	})
	ring(ctx, g + UP * 0.3, "spark", GOLD_PALE, 24, d * 0.6, {
		spread = 70,
		life = { 0.3, 0.5 },
		size = { 0.3, 0 },
		parallel = true,
		drag = 3,
	})
	SgKit.disc(g, "ring", d / 2, GOLD, { seconds = 0.9, from = 0.4, grow = 0.3, alpha = 0.1 })
end

-- On the Warrior and every covered ally: golden motes settling over the body, a small rune fading under the feet.
pieces.sgwLastBastionMotes = function(ctx: Ctx)
	local model = ctx.target or ctx.caster
	local head = SgKit.point(model, "head")
	if not head then
		return
	end
	spray(ctx, head + UP * 1.5, "glow", GOLD, 20, {
		area = Vector3.new(3, 1, 3),
		dir = -UP,
		spread = 25,
		speed = { 1, 2.5 },
		life = { 1, 1.5 },
		sizeSeq = ns({ { 0, 0 }, { 0.2, 0.5 }, { 1, 0 } }),
	})
	SgKit.disc(head, "runeWarrior", 2.2, GOLD, { seconds = 1.3, from = 0.8, spin = -0.8, alpha = 0.3 })
end

-- Shield Wall --------------------------------------------------------------------------------------------------------
-- The shield is braced in a stream of gold; a wall of light plates rises in front, dust is shoved forward.

pieces.sgwShieldWallCast = function(ctx: Ctx)
	stream(ctx, partOf(ctx, "l"), "star", GOLD, 40, ctx.seconds, {
		speed = { 0.5, 1.5 },
		life = { 0.25, 0.4 },
		size = { 0.45, 0 },
		accel = Vector3.new(0, 3, 0),
		rotSpeed = { -150, 150 },
	})
	stream(ctx, partOf(ctx, "feet"), "dust", DUST, 25, ctx.seconds, {
		area = Vector3.new(2.5, 0.2, 2.5),
		speed = { 1, 3 },
		spread = 70,
		life = { 0.5, 0.8 },
		size = { 0.9, 1.8 },
		alpha = { 0.5, 1 },
		emission = 0,
	})
end

pieces.sgwShieldWallFlash = function(ctx: Ctx)
	local chest = SgKit.point(ctx.caster, "chest") or ctx.at
	if chest then
		heart(ctx, chest + SgKit.facing(ctx.caster) * 1.8, GOLD, 4.5, "hitStar", 7)
	end
end

pieces.sgwShieldWallPlates = function(ctx: Ctx)
	local chest = SgKit.point(ctx.caster, "chest") or ctx.at
	if not chest then
		return
	end
	local look = SgKit.facing(ctx.caster)
	local g = SgKit.ground(chest)
	local base = CFrame.lookAt(g, g + look)
	for i, angle in { -42, -14, 14, 42 } do
		local foot = (base * CFrame.Angles(0, math.rad(angle), 0) * CFrame.new(0, 0, -3.6)).Position
		SgKit.after((i - 1) * 0.04, function()
			SgKit.beam(foot + UP * 0.1, foot + UP * 5.2, "beamHoly", GOLD, {
				width = 2.6,
				width1 = 2.2,
				seconds = 0.95,
				hold = 0.5,
				speed = 2,
				alpha = 0.15,
			})
		end)
	end
	spray(ctx, CFrame.lookAt(g + look * 3.4 + UP * 2.6, g + look * 4.4 + UP * 2.6), "star", GOLD_PALE, 30, {
		area = Vector3.new(7, 5, 0.6),
		speed = { 0, 1 },
		life = { 0.35, 0.7 },
		sizeSeq = ns({ { 0, 0 }, { 0.3, 0.55 }, { 1, 0 } }),
		rot = { 0, 360 },
		accel = Vector3.new(0, 2, 0),
	})
end

pieces.sgwShieldWallDust = function(ctx: Ctx)
	local feet = SgKit.point(ctx.caster, "feet") or ctx.at
	if not feet then
		return
	end
	local look = SgKit.facing(ctx.caster)
	dustPuff(ctx, feet + UP * 0.5 + look, DUST, 18, 2, {
		dir = look,
		spread = 50,
		speed = { 6, 11 },
		accel = Vector3.new(0, 1, 0),
	})
	spray(ctx, feet + look * 3.6 + UP * 0.5, "glow", GOLD, 14, {
		area = Vector3.new(6, 0.4, 1),
		speed = { 1, 3 },
		spread = 15,
		life = { 0.9, 1.4 },
		size = { 0.4, 0 },
		accel = Vector3.new(0, 2, 0),
	})
end

-- On every ally the wall covers: a plate of light flashing before them, glints round the body.
pieces.sgwShieldWallAlly = function(ctx: Ctx)
	local ally = ctx.target
	local p = SgKit.point(ally, "chest")
	if not p then
		return
	end
	spray(ctx, p, "star", GOLD_PALE, 16, {
		shape = "sphere",
		surface = true,
		area = Vector3.new(4, 5, 4),
		speed = { 0, 0.5 },
		life = { 0.3, 0.6 },
		sizeSeq = ns({ { 0, 0 }, { 0.3, 0.5 }, { 1, 0 } }),
	})
	spray(ctx, p, "glow", GOLD, 2, {
		speed = { 0, 0 },
		life = { 0.3, 0.4 },
		size = { 3, 4.5 },
		alpha = { 0.55, 1 },
		exact = true,
	})
	SgKit.disc(p, "ring", 2, GOLD, { seconds = 0.8, from = 0.4, grow = 0.4, alpha = 0.25 })
end

-- Cleave -------------------------------------------------------------------------------------------------------------
-- Steel streams back off the drawn blade; a wide fan of streaks across the cone, a crescent of sparks on its rim.

pieces.sgwCleaveCast = function(ctx: Ctx)
	stream(ctx, tipOf(ctx), "spark", STEEL, 50, ctx.seconds, {
		speed = { 1, 3 },
		life = { 0.15, 0.3 },
		size = { 0.3, 0 },
		parallel = true,
		squash = -0.6,
		inherit = 0.3,
	})
	stream(ctx, partOf(ctx, "feet"), "dust", DUST, 25, ctx.seconds, {
		area = Vector3.new(2, 0.2, 2),
		speed = { 1, 3 },
		spread = 60,
		life = { 0.4, 0.6 },
		size = { 0.8, 1.5 },
		alpha = { 0.5, 1 },
		emission = 0,
	})
end

local function coneOf(ctx: Ctx): (CFrame, number, number)
	local frame = frameOf(ctx)
	local origin = typeof(ctx.data.cf) == "CFrame" and (ctx.data.cf :: CFrame).Position or originOf(ctx)
	local flat = CFrame.lookAt(origin, origin + flatUnit(frame.LookVector, SgKit.facing(ctx.caster)))
	local angle = tonumber(ctx.data.a) or (ctx.skill and tonumber(ctx.skill.angle)) or 90
	return flat, math.max(3, ctx.radius), angle
end

pieces.sgwCleaveCore = function(ctx: Ctx)
	local frame, r = coneOf(ctx)
	heart(ctx, frame.Position + frame.LookVector * r * 0.45, STEEL, 3, "hitStar", 5)
end

-- The blade's sweep across Cleave's cone (Data/SkillMotions cleave): from the far left at 0.2 s to the far right at
-- 0.36 s, crossing the middle at the hit (0.27), so the arc is already CLEAVE_PRE s drawn when the hit's pieces start.
local CLEAVE_SWEEP = 0.16
local CLEAVE_PRE = 0.07
local CLEAVE_OVER = 25 -- degrees the swing runs past the cone at each side

pieces.sgwCleaveFan = function(ctx: Ctx)
	local frame, r, angle = coneOf(ctx)
	local half = angle / 2
	local n = 7
	for i = 0, n - 1 do
		local a = half - angle * i / (n - 1)
		local dir = (frame * CFrame.Angles(0, math.rad(a), 0)).LookVector
		local lift = UP * (0.3 * math.sin(i * 1.7))
		SgKit.after(i * 0.018, function()
			-- (Studio round 12: "a red wedge": the streaks' tails turned the class's red) steel to the tail
			SgKit.ribbon(
				SgKit.line(frame.Position + dir * 1.2 + lift, frame.Position + dir * r + lift),
				0.09,
				STEEL,
				{ width = 0.55, life = 0.2, key = "trailStreak", to = STEEL_DEEP, simple = ctx.simple }
			)
		end)
	end
	-- (round 11: a 0.14 s trail is two or three points at a low frame rate) the swing is drawn by beams bent like arcs.
	-- (Studio round 12: "at 0.3 s only the hit flash and a red wedge": a thin white line that only began at the far
	-- edge at the hit, when the blade was already halfway across) a wide crescent of blue steel caught up to the blade
	-- (`pre`), running past the cone at both sides, its white-hot edge on the outside throwing sparks
	local reach = half + CLEAVE_OVER
	local arcs = math.max(1, math.ceil(reach * 2 / 100))
	SgKit.ribbon(swing(frame, r * 0.78, reach, -reach, 0), CLEAVE_SWEEP, STEEL_DEEP:Lerp(STEEL, 0.3), {
		width = 2.6,
		life = 0.3,
		key = "trailStreak",
		to = STEEL_DARK,
		white = 0.35,
		emission = 0.45,
		brightness = 1.1,
		simple = ctx.simple,
		beams = arcs,
		pre = CLEAVE_PRE,
	})
	SgKit.ribbon(swing(frame, r * 0.9, reach, -reach, 0), CLEAVE_SWEEP, HOT, {
		width = 0.55,
		life = 0.2,
		key = "trailStreak",
		to = SPARK,
		white = 0.2,
		simple = ctx.simple,
		beams = arcs,
		coreOnly = true,
		pre = CLEAVE_PRE,
		emit = "spark",
		rate = 320,
		emitOpts = {
			speed = { 3, 9 },
			life = { 0.25, 0.45 },
			size = { 0.3, 0 },
			parallel = true,
			squash = -0.6,
			drag = 2,
			accel = Vector3.new(0, -30, 0),
			simple = ctx.simple,
		},
	})
end

pieces.sgwCleaveDust = function(ctx: Ctx)
	local frame, r, angle = coneOf(ctx)
	local g = SgKit.ground(frame.Position)
	dustPuff(ctx, g + UP * 0.6 + frame.LookVector * 1.5, DUST, 22, 1.8, {
		dir = frame.LookVector,
		yawSpread = angle / 2,
		spread = 8,
		speed = { r * 0.8, r * 1.4 },
		drag = 3,
	})
	-- stone chips (the droplet texture is never used on this class: Studio round 12)
	spray(ctx, frame.Position + frame.LookVector * r * 0.5, "debris", ROCK, 20, {
		dir = frame.LookVector,
		spread = angle / 2,
		speed = { 6, 14 },
		life = { 0.4, 0.7 },
		size = { 0.3, 0.15 },
		accel = Vector3.new(0, -40, 0),
		rot = { 0, 360 },
		rotSpeed = { -200, 200 },
		emission = 0,
	})
end

-- Rend ---------------------------------------------------------------------------------------------------------------
-- Fury creeps along the blade; two crossing streaks of glowing rage tear the target, hot sparks, smoke and embers
-- smouldering. (Studio round 12, the blood rule: the droplets falling off the streaks and the crimson mist on the
-- target read as blood; the bleed itself is never drawn, Data/StatusAuras)

pieces.sgwRendCast = function(ctx: Ctx)
	local tip = tipOf(ctx)
	stream(ctx, tip, "glow", FURY, 30, ctx.seconds, {
		speed = { 0, 0.5 },
		life = { 0.15, 0.25 },
		size = { 1, 0.3 },
		alpha = { 0.4, 1 },
	})
	stream(ctx, tip, "spark", RAGE:Lerp(EMBER, 0.4), 30, ctx.seconds, {
		speed = { 1, 2.5 },
		life = { 0.2, 0.35 },
		size = { 0.25, 0 },
		accel = Vector3.new(0, 5, 0),
		parallel = true,
	})
end

pieces.sgwRendCore = function(ctx: Ctx)
	local at = ctx.at
	if at then
		heart(ctx, at, RAGE:Lerp(EMBER, 0.25), 3, "hitStar", 5.5)
	end
end

pieces.sgwRendTear = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	-- the swing: a narrow band of glowing rage with a hot orange edge (the shared swoosh was a red sheet: round 13; a
	-- dark crimson tail read as blood: round 14)
	bladeSweep(ctx, {
		body = RAGE:Lerp(EMBER, 0.2),
		tail = FURY,
		edge = RAGE:Lerp(SPARK, 0.55),
		edgeTail = EMBER,
		width = 1,
	})
	local side = sideOf(lookOf(ctx))
	local back = -lookOf(ctx) * 0.6
	local cuts = { { side + UP, -side - UP }, { -side + UP, side - UP } }
	for i, c in cuts do
		SgKit.after((i - 1) * 0.07, function()
			SgKit.ribbon(SgKit.line(at + back + c[1] * 1.7, at + back + c[2] * 1.7), 0.08, RAGE:Lerp(EMBER, 0.35), {
				width = 0.8,
				life = 0.3,
				key = "trailStreak",
				to = FURY,
				white = 0,
				emission = 0.9,
				simple = ctx.simple,
				emit = "spark",
				rate = 220,
				emitOpts = {
					speed = { 3, 8 },
					life = { 0.15, 0.3 },
					size = { 0.25, 0 },
					colorSeq = ColorSequence.new(HOT, RAGE),
					parallel = true,
					drag = 3,
					simple = ctx.simple,
				},
			})
		end)
	end
	spray(ctx, at, "spark", RAGE:Lerp(HOT, 0.35), 24, {
		speed = { 10, 18 },
		life = { 0.2, 0.35 },
		size = { 0.3, 0 },
		parallel = true,
		squash = -0.6,
		drag = 3,
	})
end

pieces.sgwRendMist = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	-- charcoal smoke smouldering off the struck and glowing embers rising (was a crimson mist: the blood rule)
	spray(ctx, at, "smoke", ASH, 10, {
		area = Vector3.new(1.5, 2, 1.5),
		speed = { 0.5, 1.5 },
		life = { 1, 1.4 },
		sizeSeq = ns({ { 0, 1 }, { 1, 2.6 } }),
		alphaSeq = ns({ { 0, 1 }, { 0.25, 0.6 }, { 1, 1 } }),
		accel = Vector3.new(0, 1.5, 0),
		emission = 0,
		rot = { 0, 360 },
		rotSpeed = { -30, 30 },
	})
	SgKit.embers(at - UP * 0.8, RAGE:Lerp(EMBER, 0.4), 14, 1.5, { simple = ctx.simple })
end

-- Titan's Wrath ------------------------------------------------------------------------------------------------------
-- Gold rises round the body over a rune; three giant shockwaves, each with rising pillars of dust, embers after.

pieces.sgwTitansWrathCast = function(ctx: Ctx)
	local centre = centreOf(ctx, ctx.caster, "feet", 0)
	-- (2026-12-09, after Studio round 12: 1.2 turns in the 0.3 s cast, a polygon at 30 fps) just under a turn each,
	-- drawn by beams bent like arcs
	for k = 0, 2 do
		SgKit.ribbon(SgKit.helix(centre, 2.6, 1.6, 0.2, 4.2, 0.9, k * math.pi * 2 / 3), ctx.seconds, GOLD, {
			width = 0.45,
			life = 0.25,
			key = "trailSoft",
			brightness = 1.2,
			simple = ctx.simple,
			beams = 2,
			coreOnly = true,
		})
	end
	stream(ctx, partOf(ctx, "feet"), "dust", DUST, 35, ctx.seconds, {
		area = Vector3.new(4, 0.2, 4),
		speed = { 0.5, 2 },
		spread = 40,
		life = { 0.5, 0.8 },
		size = { 1, 2 },
		alpha = { 0.5, 1 },
		emission = 0,
	})
	castDisc(ctx, "runeWarrior", 4, GOLD, { from = 0.4, grow = 0.9, spin = 0.8, alpha = 0.25 })
end

pieces.sgwTitansWrathCore = function(ctx: Ctx)
	local at = ctx.at
	if at then
		heart(ctx, SgKit.ground(at) + UP * 1.5, GOLD, 5, "rays", 9)
	end
end

pieces.sgwTitansWrathWave = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at)
	SgKit.disc(g, "ring", r, GOLD, { seconds = 0.5, from = 0.1, grow = 0.6, alpha = 0.1 })
	SgKit.dustRing(at, r * 0.9, DUST, 30, ctx.simple)
	local turn = ctx.wave * 0.9
	local count = if ctx.simple then 2 else 4
	for i = 1, count do
		local a = turn + i * math.pi * 2 / count
		local foot = g + Vector3.new(math.cos(a), 0, math.sin(a)) * r * 0.62
		SgKit.after(0.05 + i * 0.03, function()
			SgKit.spray(foot + UP * 0.3, "smoke", DUST, 14, {
				area = Vector3.new(1.4, 0.2, 1.4),
				spread = 8,
				speed = { 10, 18 },
				drag = 2.2,
				life = { 0.8, 1.2 },
				sizeSeq = ns({ { 0, 1.4 }, { 1, 3.6 } }),
				alphaSeq = ns({ { 0, 0.35 }, { 0.6, 0.6 }, { 1, 1 } }),
				emission = 0,
				rot = { 0, 360 },
				rotSpeed = { -60, 60 },
				simple = ctx.simple,
			})
		end)
	end
end

pieces.sgwTitansWrathEmbers = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at)
	SgKit.embers(g + UP * 0.3, GOLD:Lerp(EMBER, 0.3), 40, r * 1.2, { simple = ctx.simple, life = { 1, 1.8 } })
	debris(ctx, g + UP * 0.5, 22, 22, { area = Vector3.new(r, 0.4, r), spread = 25 })
end

-- Carnage ------------------------------------------------------------------------------------------------------------
-- A glowing crimson swirl wakes under the feet in charcoal smoke; a vortex of fiery spirals and sparks inhales into the
-- chest, a burning pulse, smoke and embers stay. (Studio round 12: "many dark-red droplets that READ AS BLOOD", "pinkish
-- white spirals", "a red ground ring": the droplet texture in dark red, red lightened toward white, a dark red pool)

pieces.sgwCarnageCast = function(ctx: Ctx)
	castDisc(ctx, "swirl", 3, RAGE:Lerp(EMBER, 0.25), { spin = -4, from = 0.6, grow = 0.8, alpha = 0.35 })
	stream(ctx, partOf(ctx, "feet"), "smoke", ASH, 25, ctx.seconds, {
		area = Vector3.new(4, 0.2, 4),
		speed = { 0.5, 1.5 },
		life = { 0.6, 0.9 },
		sizeSeq = ns({ { 0, 1 }, { 1, 2.4 } }),
		alphaSeq = ns({ { 0, 1 }, { 0.3, 0.55 }, { 1, 1 } }),
		emission = 0,
		rot = { 0, 360 },
		rotSpeed = { -90, -30 },
	})
	stream(ctx, partOf(ctx, "feet"), "spark", RAGE:Lerp(EMBER, 0.4), 30, ctx.seconds, {
		area = Vector3.new(3, 0.2, 3),
		speed = { 2, 5 },
		spread = 15,
		life = { 0.3, 0.5 },
		size = { 0.25, 0 },
		accel = Vector3.new(0, 6, 0),
		parallel = true,
	})
end

pieces.sgwCarnageVortex = function(ctx: Ctx)
	local chest = SgKit.point(ctx.caster, "chest") or ctx.at
	if not chest then
		return
	end
	local caster = ctx.caster
	local fallback = chest
	local centre = function(): Vector3?
		return SgKit.point(caster, "chest") or fallback
	end
	-- (round 11: a 6-stud spiral turning this fast was a polygon at a low frame rate) four crisp spirals drawn by beams,
	-- two arcs each (just under a turn)
	for k = 0, 3 do
		-- fiery heads, tails burning as fury (round 16: plain rage read dark), never lightened toward white (pink)
		SgKit.ribbon(SgKit.helix(centre, 6, 0.4, -1.8, 0.2, -0.9, k * math.pi / 2), 0.4, RAGE:Lerp(EMBER, 0.5), {
			width = 0.7,
			life = 0.25,
			key = "trailSoft",
			to = FURY,
			white = 0,
			emission = 0.9,
			brightness = 1.3,
			ease = Enum.EasingStyle.Quad,
			simple = ctx.simple,
			beams = 2,
			coreOnly = true,
		})
	end
	-- sparks of rage drawn in, streaks along their flight (were dark-red droplets)
	local life = 0.4
	spray(ctx, CFrame.new(chest), "spark", RAGE, 45, {
		shape = "sphere",
		surface = true,
		inward = true,
		area = Vector3.new(12, 5, 12),
		speed = { 6 / life * 0.9, 6 / life },
		life = { life * 0.9, life },
		size = { 0.4, 0.15 },
		colorSeq = ColorSequence.new(RAGE, EMBER:Lerp(HOT, 0.3)),
		alphaSeq = ns({ { 0, 0.8 }, { 0.3, 0 }, { 1, 0.3 } }),
		parallel = true,
	})
	SgKit.disc(chest, "swirl", 1.5, FURY, { from = 3, grow = 0.8, spin = -10, seconds = 0.55, alpha = 0.2 })
end

pieces.sgwCarnageCore = function(ctx: Ctx)
	local caster = ctx.caster
	local fallback = ctx.at
	SgKit.after(0.36, function()
		local at = SgKit.point(caster, "chest") or fallback
		if at then
			heart(ctx, at, RAGE, 4.5, "star", 7)
		end
	end)
end

pieces.sgwCarnageHaze = function(ctx: Ctx)
	local caster = ctx.caster
	local fallback = ctx.at
	SgKit.after(0.4, function()
		local at = SgKit.point(caster, "chest") or fallback
		if not at then
			return
		end
		spray(ctx, at, "smoke", ASH, 16, {
			shape = "sphere",
			area = Vector3.new(3, 4, 3),
			speed = { 1, 2.5 },
			drag = 1,
			life = { 1, 1.4 },
			sizeSeq = ns({ { 0, 1.5 }, { 1, 3.5 } }),
			alphaSeq = ns({ { 0, 0.55 }, { 1, 1 } }),
			emission = 0,
			rot = { 0, 360 },
		})
		spray(ctx, at - UP, "spark", RAGE:Lerp(EMBER, 0.4), 18, {
			area = Vector3.new(2.5, 1, 2.5),
			speed = { 2, 5 },
			spread = 25,
			life = { 0.5, 0.8 },
			size = { 0.25, 0 },
			accel = Vector3.new(0, 4, 0),
			parallel = true,
		})
	end)
end

-- Battle Cry ---------------------------------------------------------------------------------------------------------
-- Heat drawn into the chest; the cry: rings of heat and smoke rolling out from the head one after another, embers.

pieces.sgwBattleCryCast = function(ctx: Ctx)
	gather(ctx, partOf(ctx, "head"), "spark", ctx.color, 3.5, 50, ctx.seconds, { size = { 0.3, 0.1 } })
	stream(ctx, partOf(ctx, "chest"), "glow", HEAT, 15, ctx.seconds, {
		speed = { 0, 0 },
		life = { 0.2, 0.3 },
		size = { 1.5, 2.8 },
		alpha = { 0.65, 1 },
		locked = true,
	})
end

pieces.sgwBattleCryCore = function(ctx: Ctx)
	local head = SgKit.point(ctx.caster, "head") or ctx.at
	if head then
		heart(ctx, head, ctx.color, 4, "rays", 7)
	end
end

pieces.sgwBattleCryRings = function(ctx: Ctx)
	local head = SgKit.point(ctx.caster, "head") or ctx.at
	if not head then
		return
	end
	local color = ctx.color
	local simple = ctx.simple
	local count = if simple then 2 else 3
	for i = 0, count - 1 do
		SgKit.after(i * 0.13, function()
			SgKit.ring(head - UP * (0.3 + i * 0.4), "smoke", color:Lerp(DUST, 0.3), 20, 14 + i * 2, {
				life = { 0.6, 0.9 },
				sizeSeq = ns({ { 0, 1 }, { 1, 3 } }),
				alphaSeq = ns({ { 0, 0.4 }, { 1, 1 } }),
				emission = 0.4,
				spread = 3,
				drag = 2.5,
				rot = { 0, 360 },
				simple = simple,
			})
			SgKit.disc(head - UP * (0.3 + i * 0.4), "ring", 7 + i * 2, color, {
				onGround = false,
				lift = 0,
				from = 0.1,
				grow = 0.7,
				seconds = 0.55,
				alpha = 0.3 + i * 0.1,
			})
		end)
	end
end

pieces.sgwBattleCryHeat = function(ctx: Ctx)
	local feet = SgKit.point(ctx.caster, "feet") or ctx.at
	if not feet then
		return
	end
	SgKit.embers(feet, EMBER, 30, 4, { simple = ctx.simple, life = { 1, 1.6 } })
	spray(ctx, feet + UP * 2.5, "glow", HEAT, 8, {
		area = Vector3.new(3, 3, 3),
		speed = { 0.5, 1.5 },
		life = { 0.6, 0.9 },
		size = { 2, 3 },
		alpha = { 0.8, 1 },
		accel = Vector3.new(0, 2, 0),
	})
end

-- War Banner ---------------------------------------------------------------------------------------------------------
-- Motes gather in the raised hand; a column of light where the banner is planted over a rune, motes rising in it.

pieces.sgwWarBannerCast = function(ctx: Ctx)
	gather(ctx, partOf(ctx, "r"), "star", GOLD, 3, 40, ctx.seconds, { size = { 0.45, 0.1 }, rotSpeed = { -180, 180 } })
	stream(ctx, partOf(ctx, "feet"), "dust", DUST, 20, ctx.seconds, {
		area = Vector3.new(2, 0.2, 2),
		speed = { 0.5, 2 },
		spread = 50,
		life = { 0.5, 0.8 },
		size = { 0.8, 1.6 },
		alpha = { 0.5, 1 },
		emission = 0,
	})
end

pieces.sgwWarBannerCore = function(ctx: Ctx)
	local at = ctx.at
	if at then
		heart(ctx, SgKit.ground(at) + UP * 1.5, GOLD:Lerp(ctx.color, 0.3), 4, "star", 7)
	end
end

pieces.sgwWarBannerColumn = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.beam(g, g + UP * 16, "beamHoly", GOLD:Lerp(ctx.color, 0.25), {
		width = 3.2,
		width1 = 1.6,
		seconds = 1.4,
		hold = 0.4,
		speed = 3,
	})
	SgKit.beam(g, g + UP * 12, "beamHoly", GOLD_PALE, { width = 1, width1 = 0.4, seconds = 0.9, hold = 0.3, speed = 5 })
	SgKit.disc(g, "runeWarrior", 4, ctx.color:Lerp(GOLD, 0.5), {
		seconds = 1.6,
		from = 0.5,
		grow = 0.25,
		spin = 0.8,
		alpha = 0.15,
	})
	SgKit.dustRing(g, 3, DUST, 16, ctx.simple)
end

pieces.sgwWarBannerMotes = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	stream(ctx, SgKit.fixedFrame(g + UP * 0.3), "glow", GOLD_PALE, 40, 1.6, {
		area = Vector3.new(3, 0.2, 3),
		speed = { 4, 7 },
		spread = 8,
		life = { 1, 1.6 },
		sizeSeq = ns({ { 0, 0 }, { 0.2, 0.45 }, { 1, 0 } }),
		drag = 0.5,
	})
	ring(ctx, g + UP * 0.6, "spark", ctx.color:Lerp(GOLD, 0.4), 24, 12, {
		spread = 25,
		life = { 0.4, 0.7 },
		size = { 0.3, 0 },
		parallel = true,
		drag = 2.5,
		accel = Vector3.new(0, -20, 0),
	})
end

-- Crushing Blow ------------------------------------------------------------------------------------------------------
-- Heat builds in the raised weapon; it comes down in streaks, the ground under the target bursts and cracks.

pieces.sgwCrushingBlowCast = function(ctx: Ctx)
	local tip = tipOf(ctx)
	gather(ctx, tip, "spark", HOT, 2.5, 45, ctx.seconds, { size = { 0.3, 0.05 } })
	stream(ctx, tip, "glow", HEAT, 25, ctx.seconds, {
		speed = { 0, 0 },
		life = { 0.15, 0.25 },
		size = { 1.4, 0.6 },
		alpha = { 0.4, 1 },
		locked = true,
	})
end

pieces.sgwCrushingBlowCore = function(ctx: Ctx)
	local at = ctx.at
	if at then
		heart(ctx, at, HOT, 4, "hitStar", 7.5)
	end
end

pieces.sgwCrushingBlowImpact = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local side = sideOf(lookOf(ctx))
	for i, off in { -0.7, 0, 0.7 } do
		local top = at + UP * (5.5 + i * 0.4) + side * off - lookOf(ctx) * 0.6
		SgKit.ribbon(SgKit.line(top, at + side * off * 0.3), 0.07 + i * 0.01, HOT, {
			width = if off == 0 then 0.9 else 0.4,
			life = 0.2,
			key = "trailStreak",
			to = HEAT,
			simple = ctx.simple,
		})
	end
	local g = SgKit.ground(at)
	ring(ctx, g + UP * 0.5, "debris", ROCK, 26, 14, {
		spread = 40,
		accel = Vector3.new(0, -55, 0),
		drag = 0.4,
		size = { 0.5, 0.35 },
		life = { 0.6, 0.9 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0,
	})
	ring(ctx, g + UP * 0.3, "spark", SPARK, 30, 20, {
		spread = 8,
		life = { 0.2, 0.4 },
		size = { 0.35, 0 },
		parallel = true,
		squash = -0.6,
		drag = 3,
	})
	SgKit.disc(g, "cracks", 3.5, CRACK, { seconds = 1.6, from = 0.6, grow = 0.08, alpha = 0.1 })
end

pieces.sgwCrushingBlowDust = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.dustRing(g, 4, DUST, 20, ctx.simple)
	debris(ctx, g + UP * 0.3, 10, 9, { spread = 30, life = { 0.4, 0.6 } })
end

-- Advance Order ------------------------------------------------------------------------------------------------------
-- Gold streams off the levelled weapon over a war rune; a forward surge of streaks and dust, allies lifted by light.

pieces.sgwAdvanceOrderCast = function(ctx: Ctx)
	stream(ctx, tipOf(ctx), "star", GOLD, 40, ctx.seconds, {
		speed = { 0.5, 2 },
		life = { 0.25, 0.45 },
		size = { 0.45, 0 },
		rotSpeed = { -150, 150 },
	})
	castDisc(ctx, "runeWarrior", 3.5, ctx.color, { from = 0.4, grow = 0.9, spin = -1, alpha = 0.25 })
end

pieces.sgwAdvanceOrderCore = function(ctx: Ctx)
	local chest = SgKit.point(ctx.caster, "chest") or ctx.at
	if chest then
		heart(ctx, chest + SgKit.facing(ctx.caster) * 1.5, GOLD, 4, "star", 7)
	end
end

pieces.sgwAdvanceOrderSurge = function(ctx: Ctx)
	local feet = SgKit.point(ctx.caster, "feet") or ctx.at
	if not feet then
		return
	end
	local look = SgKit.facing(ctx.caster)
	local side = sideOf(look)
	local lanes = { { 0, 0.6 }, { -1.6, 1.2 }, { 1.6, 1.2 }, { -3, 0.5 }, { 3, 0.5 }, { 0, 2.4 } }
	for i, lane in lanes do
		local a = feet + side * lane[1] + UP * lane[2]
		SgKit.after(math.abs(lane[1]) * 0.025, function()
			SgKit.ribbon(SgKit.line(a, a + look * (14 - math.abs(lane[1]) * 1.5)), 0.22, GOLD, {
				width = if i == 1 then 0.8 else 0.45,
				life = 0.3,
				key = "trailStreak",
				to = ctx.color,
				ease = Enum.EasingStyle.Quad,
				simple = ctx.simple,
			})
		end)
	end
	dustPuff(ctx, feet + UP * 0.6 + look, DUST, 20, 2, {
		dir = look,
		spread = 25,
		speed = { 14, 20 },
		drag = 3,
	})
	SgKit.disc(feet, "ring", math.min(15, ctx.radius * 0.5), ctx.color:Lerp(GOLD, 0.5), {
		seconds = 0.7,
		from = 0.1,
		grow = 0.6,
		alpha = 0.2,
	})
end

pieces.sgwAdvanceOrderEmbers = function(ctx: Ctx)
	local feet = SgKit.point(ctx.caster, "feet") or ctx.at
	if feet then
		SgKit.embers(feet, ctx.color:Lerp(GOLD, 0.3), 26, 3, { simple = ctx.simple, life = { 0.9, 1.5 } })
	end
end

-- On every ally the order reaches: an updraft of golden motes and a ring at the feet.
pieces.sgwAdvanceOrderAlly = function(ctx: Ctx)
	local ally = ctx.target
	local feet = SgKit.point(ally, "feet")
	if not ally or not feet then
		return
	end
	stream(ctx, gated(ctx, SgKit.follow(ally, "feet")), "glow", GOLD, 30, 0.8, {
		area = Vector3.new(2, 0.2, 2),
		speed = { 4, 7 },
		spread = 10,
		life = { 0.5, 0.8 },
		sizeSeq = ns({ { 0, 0 }, { 0.2, 0.4 }, { 1, 0 } }),
	})
	SgKit.disc(feet, "ring", 2, GOLD, { seconds = 0.7, from = 0.3, grow = 0.5, alpha = 0.25 })
end

-- Shield Sweep -------------------------------------------------------------------------------------------------------
-- Gold streams off the shield as it is drawn across; a sweeping arc of golden light, glints, dust and motes on its rim.

pieces.sgwShieldSweepCast = function(ctx: Ctx)
	local hand = partOf(ctx, "l")
	stream(ctx, hand, "glow", GOLD, 25, ctx.seconds, {
		speed = { 0, 0.5 },
		life = { 0.15, 0.25 },
		size = { 1.2, 0.4 },
		alpha = { 0.4, 1 },
	})
	stream(ctx, hand, "star", GOLD_PALE, 35, ctx.seconds, {
		speed = { 0.5, 2 },
		life = { 0.2, 0.35 },
		size = { 0.4, 0 },
		rotSpeed = { -200, 200 },
	})
end

-- (Studio round 12: "a gold flash, a gold wedge, the whole screen warm yellow, no arc readable": three stacked wide
-- bands of added pale-gold light and a bright light, right in front of the camera) a smaller star and a dimmer light
pieces.sgwShieldSweepCore = function(ctx: Ctx)
	local frame, r = coneOf(ctx)
	heart(ctx, frame.Position + frame.LookVector * r * 0.55, GOLD_DEEP, 2.4, "hitStar", 4, 1.8)
end

-- The shield's sweep (Data/SkillMotions shieldSweep): wound to the right at 0.14 s, its face crossing the middle of the
-- cone at the hit (0.24), far to the left at 0.33, so the arc is already SWEEP_PRE s drawn when the hit's pieces start.
local SWEEP_SECONDS = 0.19
local SWEEP_PRE = 0.09

pieces.sgwShieldSweepArc = function(ctx: Ctx)
	local frame, r, angle = coneOf(ctx)
	local half = angle / 2 + 15
	local arcs = math.max(1, math.ceil(half * 2 / 100))
	-- one band of deep gold at the shield's height (a body of colour, not added light) caught up to the shield, with a
	-- bright golden rim over it shedding stars and a thin echo under it
	SgKit.ribbon(swing(frame, r * 0.72, -half, half, 0), SWEEP_SECONDS, GOLD:Lerp(GOLD_DEEP, 0.45), {
		width = 2,
		life = 0.32,
		key = "trailSoft",
		to = GOLD_DEEP:Lerp(DUST_DARK, 0.3),
		white = 0.2,
		emission = 0.35,
		brightness = 1,
		simple = ctx.simple,
		beams = arcs,
		pre = SWEEP_PRE,
	})
	SgKit.ribbon(swing(frame * CFrame.new(0, 0.75, 0), r * 0.76, -half, half, 0), SWEEP_SECONDS, GOLD, {
		width = 0.5,
		life = 0.22,
		key = "trailSoft",
		to = GOLD_DEEP,
		white = 0.25,
		emission = 0.8,
		brightness = 1.2,
		simple = ctx.simple,
		beams = arcs,
		coreOnly = true,
		pre = SWEEP_PRE,
		emit = "star",
		rate = 200,
		emitOpts = {
			speed = { 0.5, 2.5 },
			life = { 0.3, 0.6 },
			sizeSeq = ns({ { 0, 0.6 }, { 1, 0 } }),
			rotSpeed = { -200, 200 },
			simple = ctx.simple,
		},
	})
	SgKit.ribbon(swing(frame * CFrame.new(0, -0.7, 0), r * 0.66, -half, half, 0), SWEEP_SECONDS, GOLD_DEEP, {
		width = 0.35,
		life = 0.18,
		key = "trailSoft",
		to = GOLD_DEEP:Lerp(DUST_DARK, 0.4),
		white = 0.1,
		emission = 0.6,
		brightness = 1,
		simple = ctx.simple,
		beams = 1,
		coreOnly = true,
		pre = SWEEP_PRE,
	})
	local endDir = (frame * CFrame.Angles(0, math.rad(half), 0)).LookVector
	SgKit.after(SWEEP_SECONDS - SWEEP_PRE, function()
		SgKit.sparks(frame.Position + endDir * r * 0.7, GOLD_PALE, 20, 20, {
			dir = sideOf(endDir) * -1,
			spread = 30,
			simple = ctx.simple,
		})
	end)
end

pieces.sgwShieldSweepDust = function(ctx: Ctx)
	local frame, r, angle = coneOf(ctx)
	local g = SgKit.ground(frame.Position)
	dustPuff(ctx, g + UP * 0.4 + frame.LookVector * r * 0.5, DUST, 16, 1.5, {
		dir = frame.LookVector,
		yawSpread = angle / 2,
		spread = 5,
		speed = { 4, 9 },
	})
	spray(ctx, CFrame.lookAt(g + UP * 1.4 + frame.LookVector * r * 0.6, g + UP * 1.4), "glow", GOLD, 14, {
		area = Vector3.new(r, 1.2, 0.5),
		speed = { 0.3, 1 },
		life = { 0.8, 1.2 },
		sizeSeq = ns({ { 0, 0 }, { 0.2, 0.45 }, { 1, 0 } }),
		accel = Vector3.new(0, 1, 0),
	})
end

-- Shield Bash --------------------------------------------------------------------------------------------------------
-- Gold gathers on the braced shield; a forward cone burst of light through the target, stars circling its head.

pieces.sgwShieldBashCast = function(ctx: Ctx)
	gather(ctx, partOf(ctx, "l"), "glow", GOLD, 2.5, 40, ctx.seconds, { size = { 0.6, 0.2 } })
	stream(ctx, partOf(ctx, "feet"), "dust", DUST, 30, ctx.seconds, {
		area = Vector3.new(2, 0.2, 2),
		speed = { 2, 4 },
		spread = 60,
		life = { 0.4, 0.6 },
		size = { 0.8, 1.6 },
		alpha = { 0.45, 1 },
		emission = 0,
	})
end

pieces.sgwShieldBashCore = function(ctx: Ctx)
	local at = ctx.at
	if at then
		heart(ctx, at, GOLD_PALE, 3.5, "hitStar", 6)
	end
end

pieces.sgwShieldBashBurst = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = lookOf(ctx)
	local from = at - look * 1.2
	spray(ctx, from, "glow", GOLD, 26, {
		dir = look,
		spread = 22,
		speed = { 14, 24 },
		drag = 4,
		life = { 0.3, 0.45 },
		sizeSeq = ns({ { 0, 1.4 }, { 1, 0.2 } }),
		alpha = { 0.3, 1 },
	})
	SgKit.sparks(
		from,
		GOLD_PALE,
		24,
		30,
		{ dir = look, spread = 25, accel = Vector3.new(0, -15, 0), simple = ctx.simple }
	)
	SgKit.disc(at, "ring", 2.8, GOLD, {
		onGround = false,
		lift = 0,
		tilt = CFrame.Angles(0, yawOf(look), 0) * CFrame.Angles(math.pi / 2, 0, 0),
		from = 0.3,
		grow = 0.5,
		seconds = 0.45,
		alpha = 0.1,
	})
	local side = sideOf(look)
	for _, off in { -0.8, 0.8 } do
		local a = from - look * 1.5 + side * off + UP * off * 0.3
		SgKit.ribbon(SgKit.line(a, at + look * 4 + side * off * 1.6), 0.12, GOLD, {
			width = 0.35,
			life = 0.2,
			key = "trailStreak",
			simple = ctx.simple,
		})
	end
end

pieces.sgwShieldBashStun = function(ctx: Ctx)
	local target = ctx.target
	local at = ctx.at
	local centre: (() -> Vector3?)? = nil
	if target then
		centre = centreOf(ctx, target, "head", 1)
	elseif at then
		-- (the skills window has no target: the stars circle over the point the blow lands on)
		centre = SgKit.fixed(at + Vector3.new(0, 2.5, 0))
	end
	if not centre then
		return
	end
	for k = 0, 1 do
		SgKit.ribbon(SgKit.helix(centre, 1.2, 1.2, 0, 0, 2, k * math.pi), 0.9, GOLD_PALE, {
			width = 0.3,
			life = 0.2,
			key = "trailSoft",
			to = GOLD,
			simple = ctx.simple,
			emit = if k == 0 then "star" else nil,
			rate = 30,
			emitOpts = { speed = { 0, 0.5 }, life = { 0.2, 0.35 }, size = { 0.5, 0 }, simple = ctx.simple },
		})
	end
end

-- Vindicate ----------------------------------------------------------------------------------------------------------
-- Gold runs up the blade over a rune; a column of light falls on the target with a crescent of golden sparks.

pieces.sgwVindicateCast = function(ctx: Ctx)
	stream(ctx, tipOf(ctx), "star", GOLD, 40, ctx.seconds, {
		speed = { 0.5, 1.5 },
		life = { 0.2, 0.35 },
		size = { 0.5, 0 },
		accel = Vector3.new(0, 4, 0),
		rotSpeed = { -200, 200 },
	})
	castDisc(ctx, "runeWarrior", 3, GOLD, { from = 0.6, grow = 0.8, spin = 1.5, alpha = 0.3 })
end

pieces.sgwVindicateCore = function(ctx: Ctx)
	local at = ctx.at
	if at then
		heart(ctx, at, GOLD, 3.8, "star", 6)
	end
end

pieces.sgwVindicateColumn = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	SgKit.beam(g + UP * 12, g, "beamHoly", GOLD, { width = 2.4, width1 = 1.6, seconds = 0.7, hold = 0.3, speed = -6 })
	local frame = CFrame.lookAt(originOf(ctx), originOf(ctx) + lookOf(ctx))
	local reach = math.clamp((at - frame.Position).Magnitude, 3, 6)
	-- (round 13: the shared swoosh beside it is gone) caught up to the blade at the hit
	SgKit.ribbon(swing(frame, reach, 60, -60, 70), 0.11, GOLD_PALE, {
		width = 0.6,
		life = 0.2,
		key = "trailStreak",
		to = GOLD,
		simple = ctx.simple,
		beams = 1,
		pre = 0.045,
		emit = "spark",
		rate = 300,
		emitOpts = {
			speed = { 3, 8 },
			life = { 0.25, 0.45 },
			size = { 0.3, 0 },
			parallel = true,
			accel = Vector3.new(0, -30, 0),
			simple = ctx.simple,
		},
	})
	SgKit.disc(g, "ring", 2.5, GOLD, { seconds = 0.6, from = 0.3, grow = 0.4, alpha = 0.15 })
end

pieces.sgwVindicateMotes = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	spray(ctx, g + UP * 0.3, "glow", GOLD_PALE, 22, {
		area = Vector3.new(2, 0.2, 2),
		speed = { 3, 6 },
		spread = 12,
		life = { 0.8, 1.2 },
		sizeSeq = ns({ { 0, 0 }, { 0.2, 0.4 }, { 1, 0 } }),
		drag = 1,
	})
	SgKit.disc(g, "runeWarrior", 2, GOLD, { seconds = 1.2, from = 1.2, grow = 0.3, spin = -1, alpha = 0.3 })
end

-- Brutal Strike ------------------------------------------------------------------------------------------------------
-- Crimson energy coils round the weapon; a standing crimson shock ring, hot sparks driven through the target, stone.
-- (Studio round 12, the blood rule: dark-red droplets sprayed through the target read as blood)

pieces.sgwBrutalStrikeCast = function(ctx: Ctx)
	local tip = tipOf(ctx)
	local centre = function(): Vector3?
		local f = tip()
		return if f then f.Position else nil
	end
	-- (2026-12-09, after Studio round 12: a trail adds one point a frame, so two turns in the 0.3 s cast were a jagged
	-- polygon even at 60 fps) just under a turn each, drawn by beams bent like arcs
	for k = 0, 1 do
		SgKit.ribbon(SgKit.helix(centre, 0.9, 0.5, -0.6, 0.6, 0.9, k * math.pi), ctx.seconds, RAGE:Lerp(EMBER, 0.35), {
			width = 0.45,
			life = 0.18,
			key = "trailSoft",
			to = FURY,
			white = 0,
			emission = 0.9,
			simple = ctx.simple,
			beams = 2,
			coreOnly = true,
		})
	end
	stream(ctx, tip, "spark", RAGE:Lerp(EMBER, 0.3), 30, ctx.seconds, {
		speed = { 1, 2.5 },
		life = { 0.2, 0.35 },
		size = { 0.25, 0 },
		accel = Vector3.new(0, 4, 0),
		parallel = true,
	})
end

pieces.sgwBrutalStrikeCore = function(ctx: Ctx)
	local at = ctx.at
	if at then
		heart(ctx, at, RAGE:Lerp(EMBER, 0.3), 3.4, "hitStar", 6.5)
	end
end

pieces.sgwBrutalStrikeShock = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local look = lookOf(ctx)
	-- (Studio round 15: plain rage (216,53,42) in the large glows read darker than the rest) the soft layers burn as fury
	SgKit.disc(at, "ring", 3.2, FURY, {
		onGround = false,
		lift = 0,
		tilt = CFrame.Angles(0, yawOf(look), 0) * CFrame.Angles(math.pi / 2, 0, 0),
		from = 0.2,
		grow = 0.45,
		seconds = 0.45,
		alpha = 0.1,
	})
	spray(ctx, at, "spark", RAGE, 36, {
		dir = look,
		spread = 30,
		speed = { 10, 22 },
		drag = 2,
		life = { 0.25, 0.45 },
		size = { 0.4, 0.1 },
		colorSeq = ColorSequence.new(HOT, RAGE),
		accel = Vector3.new(0, -20, 0),
		parallel = true,
		squash = -0.5,
	})
	spray(ctx, at, "glow", FURY, 10, {
		dir = look,
		spread = 45,
		speed = { 6, 12 },
		drag = 5,
		life = { 0.25, 0.4 },
		size = { 1.6, 0.4 },
		alpha = { 0.3, 1 },
	})
	-- the swing (round 13: the shared swoosh and a diagonal streak over it read as a huge red sheet): a band of glowing
	-- rage with a hot orange edge throwing sparks, drawn by beams
	bladeSweep(ctx, {
		body = RAGE:Lerp(EMBER, 0.25),
		tail = FURY,
		edge = RAGE:Lerp(SPARK, 0.6),
		edgeTail = EMBER,
		width = 1.2,
		sparks = true,
	})
end

pieces.sgwBrutalStrikeDebris = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	debris(ctx, g + UP * 0.4, 14, 16, { dir = (lookOf(ctx) + UP).Unit, spread = 40 })
	dustPuff(ctx, g + UP * 0.5, DUST, 12, 1.6, { speed = { 3, 6 }, spread = 70 })
end

-- Sunder -------------------------------------------------------------------------------------------------------------
-- Dust and steel gather; the armour shatters in steel shards, a glowing crack runs from the Warrior to the target.

pieces.sgwSunderCast = function(ctx: Ctx)
	stream(ctx, tipOf(ctx), "star", STEEL, 30, ctx.seconds, {
		speed = { 0.3, 1 },
		life = { 0.15, 0.3 },
		size = { 0.5, 0 },
		rotSpeed = { -200, 200 },
	})
	gather(ctx, partOf(ctx, "feet"), "dust", DUST, 3, 30, ctx.seconds, {
		size = { 1.4, 0.6 },
		alpha = { 0.6, 0.3 },
		emission = 0,
	})
end

pieces.sgwSunderCore = function(ctx: Ctx)
	local at = ctx.at
	if at then
		heart(ctx, at, STEEL, 3.2, "hitStar", 5.5)
	end
end

pieces.sgwSunderShatter = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	-- the swing (round 13: the shared swoosh read as a sheet): a crescent of blue steel with a white-hot edge
	bladeSweep(ctx, {
		body = STEEL_DEEP:Lerp(STEEL, 0.3),
		tail = STEEL_DARK,
		edge = HOT,
		edgeTail = SPARK,
		white = 0.3,
		emission = 0.45,
	})
	spray(ctx, at, "iceShard", STEEL:Lerp(ROCK, 0.35), 26, {
		shape = "sphere",
		area = Vector3.new(1.5, 2, 1.5),
		speed = { 8, 16 },
		life = { 0.5, 0.8 },
		size = { 0.55, 0.35 },
		drag = 1,
		accel = Vector3.new(0, -45, 0),
		rot = { 0, 360 },
		rotSpeed = { -400, 400 },
		emission = 0.3,
	})
	SgKit.sparks(at, HOT, 30, 26, { simple = ctx.simple })
end

pieces.sgwSunderFissure = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local start = SgKit.point(ctx.caster, "feet")
	local g1 = SgKit.ground(at) + UP * 0.15
	local g0 = if start then start + UP * 0.15 else g1 - lookOf(ctx) * 5
	SgKit.ribbon(SgKit.line(g0, g1), 0.16, HEAT, {
		width = 0.5,
		life = 0.9,
		key = "trailStreak",
		to = EMBER,
		simple = ctx.simple,
		emit = "spark",
		rate = 200,
		emitOpts = {
			area = Vector3.new(0.6, 0.1, 0.6),
			speed = { 1, 3 },
			spread = 20,
			life = { 0.6, 1 },
			size = { 0.22, 0 },
			to = EMBER,
			accel = Vector3.new(0, 5, 0),
			simple = ctx.simple,
		},
	})
	stream(ctx, mover(SgKit.line(g0 + UP * 0.3, g1 + UP * 0.3), 0.16), "smoke", DUST, 140, 0.18, {
		speed = { 1, 2.5 },
		spread = 40,
		life = { 0.6, 0.9 },
		sizeSeq = ns({ { 0, 0.8 }, { 1, 2 } }),
		alphaSeq = ns({ { 0, 0.5 }, { 1, 1 } }),
		emission = 0,
		rot = { 0, 360 },
	})
	SgKit.disc(g1, "cracks", 2.5, CRACK, { seconds = 1.5, from = 0.5, grow = 0.15, alpha = 0.1 })
end

-- War Stomp ----------------------------------------------------------------------------------------------------------
-- Heat sinks into the feet; the stomp: a star of glowing cracks with a burst of rays, embers rising from it.

pieces.sgwWarStompCast = function(ctx: Ctx)
	local feet = partOf(ctx, "feet")
	gather(ctx, feet, "spark", HEAT, 3, 40, ctx.seconds, { size = { 0.25, 0.1 } })
	stream(ctx, feet, "dust", DUST, 35, ctx.seconds, {
		area = Vector3.new(3, 0.2, 3),
		speed = { 1, 2.5 },
		spread = 50,
		life = { 0.4, 0.7 },
		size = { 0.8, 1.6 },
		alpha = { 0.5, 1 },
		rotSpeed = { 60, 160 },
		emission = 0,
	})
end

pieces.sgwWarStompCore = function(ctx: Ctx)
	local at = ctx.at
	if at then
		heart(ctx, SgKit.ground(at) + UP * 0.8, HEAT, 4, "rays", 6)
	end
end

pieces.sgwWarStompStar = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at) + UP * 0.15
	local turn = rng:NextNumber(0, math.pi * 2)
	local count = if ctx.simple then 4 else 7
	for i = 1, count do
		local a = turn + i * math.pi * 2 / count + rng:NextNumber(-0.2, 0.2)
		local reach = r * rng:NextNumber(0.75, 1.05)
		local out = Vector3.new(math.cos(a), 0, math.sin(a))
		local bend = Vector3.new(-out.Z, 0, out.X) * rng:NextNumber(-0.6, 0.6)
		local mid = g + out * reach * 0.5 + bend
		local tip = g + out * reach
		local path = function(u: number): Vector3?
			return if u < 0.5 then g:Lerp(mid, u * 2) else mid:Lerp(tip, (u - 0.5) * 2)
		end
		SgKit.ribbon(path, 0.12, HEAT, {
			width = 0.45,
			life = 0.9,
			key = "trailStreak",
			to = EMBER,
			simple = ctx.simple,
		})
	end
	SgKit.disc(g, "rays", r * 0.9, HEAT, { seconds = 0.6, from = 0.3, grow = 0.3, alpha = 0.15 })
	SgKit.disc(g, "cracks", r * 0.8, CRACK, { seconds = 1.6, from = 0.7, grow = 0.1, alpha = 0.1 })
	ring(ctx, g + UP * 0.3, "spark", SPARK, 26, r * 3, {
		spread = 6,
		life = { 0.2, 0.35 },
		size = { 0.3, 0 },
		parallel = true,
		squash = -0.6,
		drag = 3,
	})
end

pieces.sgwWarStompEmbers = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local r = ctx.radius
	local g = SgKit.ground(at)
	SgKit.embers(g + UP * 0.2, EMBER, 34, r * 1.4, { simple = ctx.simple, life = { 0.8, 1.5 } })
	SgKit.dustRing(g, r * 0.7, DUST, 16, ctx.simple)
end

-- Execute ------------------------------------------------------------------------------------------------------------
-- Embers and smoke gather on the blade; a dark downward slash with a fiery edge through the target, a heavy burst of
-- hot sparks and smoke. (Studio round 12, the blood rule: a burst of dark-red droplets at the hit read as blood.
-- Round 13: the charcoal streaks gathering on the blade "look like drips", the heart a pink-red haze ball)

pieces.sgwExecuteCast = function(ctx: Ctx)
	local tip = tipOf(ctx)
	gather(ctx, tip, "glow", RAGE:Lerp(EMBER, 0.3), 3, 40, ctx.seconds, {
		size = { 0.35, 0.1 },
		alpha = { 0.2, 0 },
		colorSeq = ColorSequence.new(EMBER, RAGE),
	})
	stream(ctx, tip, "smoke", ASH, 10, ctx.seconds, {
		speed = { 0.3, 1 },
		life = { 0.5, 0.8 },
		sizeSeq = ns({ { 0, 0.4 }, { 1, 1.2 } }),
		alphaSeq = ns({ { 0, 1 }, { 0.3, 0.6 }, { 1, 1 } }),
		accel = Vector3.new(0, 2, 0),
		emission = 0,
		rot = { 0, 360 },
		rotSpeed = { -40, 40 },
	})
	-- (round 14: a deep crimson glow on the blade read as blood) the blade glows with fury
	stream(ctx, tip, "glow", FURY, 25, ctx.seconds, {
		speed = { 0, 0 },
		life = { 0.15, 0.25 },
		size = { 1, 0.4 },
		alpha = { 0.5, 1 },
		locked = true,
	})
end

pieces.sgwExecuteCore = function(ctx: Ctx)
	local at = ctx.at
	if at then
		heart(ctx, at, RAGE:Lerp(EMBER, 0.2), 3.2, "hitStar", 6.5)
	end
end

pieces.sgwExecuteSlash = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	-- (the blood rule) a charcoal slash, not a dark-red smear, with a fiery edge; drawn by beams round the swing (the
	-- shared swoosh and two straight streaks were a red sheet and a polygon at a low frame rate: round 13)
	bladeSweep(ctx, {
		body = ASH:Lerp(RAGE, 0.35),
		tail = ASH,
		edge = RAGE:Lerp(SPARK, 0.5),
		edgeTail = EMBER,
		width = 1.4,
		emission = 0.4,
		sparks = true,
	})
	spray(ctx, at, "spark", RAGE, 44, {
		shape = "sphere",
		area = Vector3.new(1.5, 1.5, 1.5),
		speed = { 10, 24 },
		drag = 2,
		life = { 0.3, 0.55 },
		size = { 0.45, 0.1 },
		colorSeq = ColorSequence.new(HOT, RAGE),
		accel = Vector3.new(0, -35, 0),
		parallel = true,
		squash = -0.5,
	})
	ring(ctx, g + UP * 0.4, "smoke", ASH, 18, 12, {
		life = { 0.6, 0.9 },
		sizeSeq = ns({ { 0, 1.2 }, { 1, 3 } }),
		alphaSeq = ns({ { 0, 0.3 }, { 1, 1 } }),
		emission = 0,
		rot = { 0, 360 },
	})
end

pieces.sgwExecuteSmoke = function(ctx: Ctx)
	local at = ctx.at
	if not at then
		return
	end
	spray(ctx, at - UP * 0.5, "smoke", ASH, 14, {
		area = Vector3.new(2, 1, 2),
		speed = { 1, 2.5 },
		spread = 25,
		life = { 1.1, 1.6 },
		sizeSeq = ns({ { 0, 1.2 }, { 1, 3.5 } }),
		alphaSeq = ns({ { 0, 1 }, { 0.2, 0.45 }, { 1, 1 } }),
		accel = Vector3.new(0, 1.5, 0),
		emission = 0,
		rot = { 0, 360 },
		rotSpeed = { -30, 30 },
	})
	SgKit.embers(at - UP, RAGE:Lerp(EMBER, 0.3), 18, 2, { simple = ctx.simple })
end

-- Fury spent ---------------------------------------------------------------------------------------------------------
-- Rend, Carnage and Execute spending the Fury (the event furyConsume, SkillVfx extras): glowing fury torn out of the
-- air round the Warrior and drawn into the chest, then a pulse and a puff of charcoal smoke; more Fury, more of it.
-- Glowing energy and smoke only, never blood (no droplets, no red mist).

pieces.sgwFuryDraw = function(ctx: Ctx)
	local model = ctx.target or ctx.caster
	local at = ctx.at
	if not at then
		return
	end
	local stacks = math.clamp(tonumber(ctx.data.n) or 1, 1, 10)
	local s = ctx.simple
	local follow = SgKit.follow(model, "chest")
	-- (round 14: dark crimson gathering read as blood) the fury heats up as it gathers
	SgKit.gather(follow, "glow", FURY, 3.2, 30 + stacks * 8, 0.35, {
		size = { 0.55, 0.15 },
		life = { 0.25, 0.32 },
		colorSeq = ColorSequence.new(RAGE, EMBER:Lerp(HOT, 0.25)),
		simple = s,
	})
	SgKit.gather(follow, "spark", RAGE:Lerp(HOT, 0.25), 2.6, 20 + stacks * 6, 0.3, {
		size = { 0.25, 0.05 },
		parallel = true,
		simple = s,
	})
	SgKit.after(0.3, function()
		local now = SgKit.point(model, "chest") or at
		SgKit.core(now, FURY, 2 + stacks * 0.15, 0.22, s)
		SgKit.disc(now, "ring", 2.5 + stacks * 0.2, FURY, { seconds = 0.45, from = 0.3, grow = 0.6, alpha = 0.2 })
		SgKit.spray(now, "smoke", ASH, 6, {
			speed = { 1, 3 },
			life = { 0.6, 1 },
			size = { 1.2, 2.4 },
			alpha = { 0.55, 1 },
			rot = { 0, 360 },
			rotSpeed = { -30, 30 },
			emission = 0,
			simple = s,
		})
	end)
end

-- Duel (Warrior tree A, Champion) --------------------------------------------------------------------------------------
-- The blade raised at the enemy: fury-red sparks run up the weapon; on the challenged one a burst of rays, a ring of
-- red-orange light closing round them on the ground and embers rising (energy and sparks only, nothing like blood).

pieces.sgwDuelCast = function(ctx: Ctx)
	local hand = partOf(ctx, "rightHand")
	gather(ctx, hand, "spark", FURY, 2.5, 40, ctx.seconds, { size = { 0.28, 0.08 }, parallel = true })
	stream(ctx, partOf(ctx, "chest"), "glow", FURY, 14, ctx.seconds, {
		speed = { 0, 0 },
		life = { 0.15, 0.25 },
		size = { 1.2, 2.4 },
		alpha = { 0.65, 1 },
		locked = true,
	})
end

pieces.sgwDuelFlash = function(ctx: Ctx)
	local at = SgKit.point(ctx.target, "chest") or ctx.at
	if at then
		heart(ctx, at, FURY, 3.5, "rays", 6)
	end
end

pieces.sgwDuelRing = function(ctx: Ctx)
	local at = SgKit.point(ctx.target, "feet") or ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	for i = 0, 1 do
		SgKit.after(i * 0.14, function()
			SgKit.disc(g, "ring", 1.4, FURY, { from = 4.5, grow = 0.85, seconds = 0.5, alpha = 0.2 })
		end)
	end
	ring(ctx, g + UP * 0.4, "spark", SPARK, 24, 9, { life = { 0.3, 0.45 }, size = { 0.3, 0.08 } })
end

pieces.sgwDuelEmbers = function(ctx: Ctx)
	local simple = ctx.simple
	local model = ctx.target
	SgKit.after(0.25, function()
		local feet = SgKit.point(model, "feet")
		if feet then
			SgKit.embers(feet, EMBER, 18, 2.5, { simple = simple, life = { 0.7, 1.2 } })
		end
	end)
end

return {
	pieces = pieces,
}
