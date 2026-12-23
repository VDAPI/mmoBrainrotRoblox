--!strict
-- What every skill file (Vfx/SkillFx/<id>) needs around Vfx/SgKit, so that the file holds only its own idea: the class
-- palettes, the points and frames of a cast and a blow, SgKit's calls with the piece's `simple` filled in, and a few common
-- materials (flames, smoke, dust, embers). docs/zespol/animacje/BRIEF-EFEKTY.md shows them in use.
--   points     follow(ctx, "l" | "r" | "tip" | "foot" | "both" | "chest" | "head" | "feet"): live, ends with the cast
--   frames     body(ctx) the caster's HumanoidRootPart frame (level: the numbers of the motions' notes); look(ctx);
--              cone(ctx) frame, radius, angle of a cone; feetOf(ctx)
--   layers     spray, ring, stream, gather, light, disc, core: SgKit's, with ctx first
--   materials  flames, smoke, dust, sparks, embers
--   time       beat(ctx, before, fn): `before` seconds before the blow of a cast, not once the cast was cut short;
--              over(ctx, ...) of SgKit is SgKit.over

local LmTypes = require(script.Parent.LmTypes)
local SgKit = require(script.Parent.SgKit)

export type Ctx = LmTypes.Ctx
export type Piece = LmTypes.Piece
export type Flight = LmTypes.Flight
type EmitOpts = SgKit.EmitOpts
type Follow = SgKit.Follow

local SkillFxKit = {}

local kp = SgKit.kp
local function hex(s: string): Color3
	return Color3.fromHex(s)
end

-- No blood: no red darker than these, fury and dying fire go toward ember and charcoal (tests/sgvfx.spec).
SkillFxKit.colors = {
	-- Warrior: steel and sparks; sword and shield gold; two-handed charcoal and ember
	STEEL = hex("#DCE6F2"),
	STEEL_DEEP = hex("#6F849C"),
	STEEL_DARK = hex("#46566A"),
	HOT = hex("#FFE6A8"),
	SPARK = hex("#FFC35C"),
	EMBER = hex("#FF6A24"),
	HEAT = hex("#FF8E3C"),
	GOLD = hex("#F2C14E"),
	GOLD_DEEP = hex("#E0962A"),
	GOLD_PALE = hex("#FFF1BE"),
	ASH = hex("#2E2828"),
	DUST = hex("#9C8A72"),
	DUST_DARK = hex("#6B5D4C"),
	ROCK = hex("#5E5348"),
	-- Cleric
	HOLY = hex("#F5A830"),
	HOLY_PALE = hex("#FFD36B"),
	HOLY_CREAM = hex("#FFF4D6"),
	HEAL = hex("#7CF29A"),
	BRASS = hex("#E8C25A"),
	-- Mage
	FIRE_HOT = hex("#FFF1C8"),
	FIRE = hex("#FF7A2A"),
	FIRE_DEEP = hex("#CC4A12"),
	SMOKE = hex("#1E1814"),
	ICE_WHITE = hex("#F2FCFF"),
	ICE = hex("#8FD3FF"),
	ICE_DEEP = hex("#3F8FD6"),
	MIST = hex("#D8F1FF"),
	STORM_WHITE = hex("#D0C4FF"),
	STORM_VIOLET = hex("#B49BFF"),
	STORM_DEEP = hex("#8C6CFF"),
	ARC_PALE = hex("#F0E2FF"),
	ARC_VIOLET = hex("#B07CFF"),
	ARC_DEEP = hex("#5B2FC4"),
	POISON_DEEP = hex("#2F5A12"),
	-- Hunter
	LEAF = hex("#8FBF5A"),
	LEAF_DEEP = hex("#4E7A34"),
	WOOD = hex("#6B4E32"),
	WIND = hex("#DDEBD0"),
	VENOM = hex("#8FDB3C"),
}

-- Values -------------------------------------------------------------------------------------------------------------

-- A sequence of numbers: ns(0, 1, 0.5, 2, 1, 0) = 1 at 0, 2 at 0.5, 0 at 1.
function SkillFxKit.ns(...: number): NumberSequence
	local points = { ... }
	local keys = {}
	for i = 1, #points, 2 do
		table.insert(keys, kp(points[i], points[i + 1]))
	end
	return NumberSequence.new(keys)
end
local ns = SkillFxKit.ns

-- Three colours over a particle's life (birth, `at` of it, death).
function SkillFxKit.cs(a: Color3, b: Color3, c: Color3, at: number?): ColorSequence
	return ColorSequence.new({
		ColorSequenceKeypoint.new(0, a),
		ColorSequenceKeypoint.new(at or 0.45, b),
		ColorSequenceKeypoint.new(1, c),
	})
end

local function with(ctx: Ctx, base: EmitOpts, extra: EmitOpts?): EmitOpts
	local o: EmitOpts = table.clone(base)
	for k, v in (extra or {}) :: any do
		(o :: any)[k] = v
	end
	o.simple = ctx.simple
	return o
end

-- Points and frames ----------------------------------------------------------------------------------------------------

function SkillFxKit.cut(ctx: Ctx): boolean
	local cancelled = ctx.cancelled
	return cancelled ~= nil and cancelled()
end

-- A live point of the caster (or `model`) as a frame; nil once the model is gone or the cast was cut short.
function SkillFxKit.follow(ctx: Ctx, where: string, model: Model?): Follow
	local f = SgKit.follow(model or ctx.caster, where)
	return function(): CFrame?
		if SkillFxKit.cut(ctx) then
			return nil
		end
		return f()
	end
end

-- The same as a point (SgKit.standDisc, disc follow, helix centres), lifted by `up`.
function SkillFxKit.point(ctx: Ctx, where: string, up: number?, model: Model?): () -> Vector3?
	local f = SkillFxKit.follow(ctx, where, model)
	return function(): Vector3?
		local c = f()
		return if c then c.Position + Vector3.new(0, up or 0, 0) else nil
	end
end

local function flat(v: Vector3): Vector3?
	local f = Vector3.new(v.X, 0, v.Z)
	return if f.Magnitude > 1e-3 then f.Unit else nil
end

-- Which way the blow goes (level): the event's facing, else the caster's.
function SkillFxKit.look(ctx: Ctx): Vector3
	local f = ctx.frame
	return (if f then flat(f.LookVector) else nil) or SgKit.facing(ctx.caster)
end

-- The caster's root frame turned level along the blow: points of the motions' notes (x right, y up, -z ahead) go through it.
function SkillFxKit.body(ctx: Ctx): CFrame
	local root = SgKit.root(ctx.caster)
	local at = if root then root.Position elseif ctx.frame then ctx.frame.Position else ctx.at or Vector3.zero
	return CFrame.lookAt(at, at + SkillFxKit.look(ctx))
end

-- The ground under the caster.
function SkillFxKit.feetOf(ctx: Ctx): Vector3
	return SgKit.ground(SkillFxKit.body(ctx).Position)
end

-- A cone's level frame at the caster, its radius and whole angle (breakpoints grow them, so never constants).
function SkillFxKit.cone(ctx: Ctx): (CFrame, number, number)
	local angle = tonumber(ctx.data.a) or (ctx.skill and tonumber(ctx.skill.angle)) or 90
	return SkillFxKit.body(ctx), math.max(3, ctx.radius), angle
end

-- A point on an arc of a level frame: `deg` from its look (+ left), `r` studs out, `up` over it.
function SkillFxKit.polar(deg: number, r: number, up: number?): Vector3
	local a = math.rad(deg)
	return Vector3.new(-math.sin(a) * r, up or 0, -math.cos(a) * r)
end

-- `before` seconds before a cast's blow (at once when the cast is shorter); nothing once the cast was cut short.
function SkillFxKit.beat(ctx: Ctx, before: number, fn: () -> ())
	SgKit.after(math.max(0, ctx.seconds - before), function()
		if not SkillFxKit.cut(ctx) and ctx.caster and ctx.caster.Parent then
			fn()
		end
	end)
end

-- Layers (SgKit with ctx.simple) -----------------------------------------------------------------------------------------

function SkillFxKit.spray(ctx: Ctx, at: SgKit.Point, key: string, color: Color3, n: number, o: EmitOpts)
	SgKit.spray(at, key, color, n, with(ctx, o))
end

function SkillFxKit.ring(ctx: Ctx, at: Vector3, key: string, color: Color3, n: number, speed: number, o: EmitOpts?)
	SgKit.ring(at, key, color, n, speed, with(ctx, o or {}))
end

function SkillFxKit.stream(
	ctx: Ctx,
	follow: Follow,
	key: string,
	color: Color3,
	rate: number,
	seconds: number,
	o: EmitOpts
): () -> ()
	return SgKit.stream(follow, key, color, rate, seconds, with(ctx, o))
end

function SkillFxKit.gather(
	ctx: Ctx,
	follow: Follow,
	key: string,
	color: Color3,
	radius: number,
	rate: number,
	seconds: number,
	o: EmitOpts?
): () -> ()
	return SgKit.gather(follow, key, color, radius, rate, seconds, with(ctx, o or {}))
end

-- A light near the camera on a good level only.
function SkillFxKit.light(ctx: Ctx, at: Vector3, color: Color3, range: number, brightness: number, seconds: number)
	if not ctx.simple then
		SgKit.flash(at, color, range, brightness, seconds)
	end
end

-- One short image of `key` facing the camera (the frame of a blow): 1 emitter, `seconds` 0.05-0.12.
function SkillFxKit.pop(ctx: Ctx, at: Vector3, key: string, color: Color3, size: number, seconds: number, o: EmitOpts?)
	SgKit.spray(
		at,
		key,
		color,
		1,
		with(ctx, {
			speed = { 0, 0 },
			life = { seconds, seconds },
			sizeSeq = ns(0, size * 0.7, 0.3, size, 1, size * 1.1),
			alphaSeq = ns(0, 0, 0.5, 0.25, 1, 1),
			rot = { 0, 360 },
			exact = true,
			zOffset = 1,
		}, o)
	)
end

-- Materials --------------------------------------------------------------------------------------------------------------

-- Tongues of flame: pale only at birth, the flame's colour, dying to ember.
function SkillFxKit.flames(ctx: Ctx, at: SgKit.Point, color: Color3, n: number, size: number, o: EmitOpts?)
	local c = SkillFxKit.colors
	SgKit.spray(
		at,
		"fire",
		color,
		n,
		with(ctx, {
			colorSeq = SkillFxKit.cs(color:Lerp(c.FIRE_HOT, 0.45), color, c.FIRE_DEEP, 0.3),
			sizeSeq = ns(0, size * 0.45, 0.3, size, 1, size * 0.25),
			alphaSeq = ns(0, 0.15, 0.6, 0.4, 1, 1),
			rot = { -25, 25 },
			rotSpeed = { -60, 60 },
			life = { 0.35, 0.7 },
			speed = { 2, 6 },
			emission = 0.6,
		}, o)
	)
end

-- Smoke lit like the scene, rolling up and swelling.
function SkillFxKit.smoke(ctx: Ctx, at: SgKit.Point, color: Color3, n: number, size: number, o: EmitOpts?)
	SgKit.spray(
		at,
		"smoke",
		color,
		n,
		with(ctx, {
			sizeSeq = ns(0, size * 0.5, 1, size * 1.4),
			alphaSeq = ns(0, 0.4, 0.4, 0.55, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -30, 30 },
			life = { 1, 1.7 },
			speed = { 1, 3 },
			accel = Vector3.new(0, 4, 0),
			drag = 1.5,
			emission = 0,
		}, o)
	)
end

-- Low dust thrown along `o.dir` (a fan with o.yawSpread), settling.
function SkillFxKit.dust(ctx: Ctx, at: SgKit.Point, color: Color3, n: number, size: number, o: EmitOpts?)
	SgKit.spray(
		at,
		"smoke",
		color,
		n,
		with(ctx, {
			sizeSeq = ns(0, size * 0.45, 0.4, size, 1, size * 1.3),
			alphaSeq = ns(0, 0.35, 0.4, 0.55, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -40, 40 },
			life = { 0.5, 0.9 },
			speed = { 3, 8 },
			drag = 4,
			emission = 0,
		}, o)
	)
end

function SkillFxKit.sparks(ctx: Ctx, at: Vector3, color: Color3, n: number, speed: number, o: EmitOpts?)
	SgKit.sparks(at, color, n, speed, with(ctx, o or {}))
end

function SkillFxKit.embers(ctx: Ctx, at: Vector3, color: Color3, n: number, area: number, o: EmitOpts?)
	SgKit.embers(at, color, n, area, with(ctx, o or {}))
end

return SkillFxKit
