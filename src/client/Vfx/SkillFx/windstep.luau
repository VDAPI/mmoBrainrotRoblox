--!strict
-- Wind Step's pieces (Data/SkillFx/windstep). The motion: the weight sinks into the right leg (0.07), 0.15 (the hit) pushed
-- off to the LEFT, one slanted line; 0.24 the right arm and leg trail like a scarf; 0.32 the left foot bites.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local EffectStack = require(ReplicatedStorage.Shared.Logic.EffectStack)
local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local PALE = c.WIND:Lerp(SgKit.WHITE, 0.35)
local AIR = Color3.fromHex("#A6EFC4")
local LAND = 0.17 -- seconds from the hit to the left foot
local AWAY = 0.45 -- the bands tear off this long before the end

-- True while the skill's own buff is on the hunter (a breakpoint lets it last longer than the event says).
local function worn(ctx: Fx.Ctx): boolean
	local model = ctx.caster
	if not model or not model.Parent then
		return false
	end
	return EffectStack.decodeSources(model:GetAttribute("EffectSources")).statBuff == "windstep"
end

pieces.windstep_lean = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local right = body.RightVector
	local feet = Fx.feetOf(ctx) + UP * 0.4
	Fx.spray(ctx, feet + right * 0.8, "leafOne", c.LEAF, 14, {
		area = V(2.8, 0.2, 2.4),
		dir = right + UP * 0.35,
		spread = 22,
		speed = { 6, 14 },
		drag = 3,
		life = { 0.35, 0.6 },
		size = { 1.1, 0.7 },
		rot = { 0, 360 },
		rotSpeed = { -240, 240 },
	})
	Fx.stream(ctx, Fx.follow(ctx, "chest"), "spark", PALE, 90, math.max(0.05, ctx.seconds - 0.05), {
		area = V(2, 4, 3),
		dir = right,
		spread = 6,
		speed = { 14, 24 },
		life = { 0.12, 0.2 },
		size = { 2.4, 0.6 },
		alpha = { 0.3, 0.8 },
		parallel = true,
		squash = -0.4,
	})
end

pieces.windstep_push = function(ctx: Fx.Ctx)
	local body = Fx.body(ctx)
	local right = body.RightVector
	local foot = SgKit.partOf(ctx.caster, "RightFoot")
	local g = SgKit.ground(if foot then foot.Position else body.Position + right) + UP * 0.4
	-- a crescent of air bursts off the sole, slanted away from the glide
	SgKit.standDisc(g + right * 1.2 + UP * 0.8, "swirl", 4.6, AIR, {
		normal = (UP - right * 0.55).Unit,
		seconds = 0.42,
		from = 0.25,
		grow = 0.4,
		roll = -10,
		alpha = 0.05,
		hold = 0.35,
	})
	Fx.pop(ctx, g + right * 0.6 + UP * 0.4, "glow", AIR, 5.5, 0.14, { emission = 0.5 })
	Fx.light(ctx, g + UP * 1.5, AIR, 14, 1.4, 0.3)
	Fx.dust(ctx, CFrame.lookAt(g, g + right), c.DUST:Lerp(PALE, 0.35), 18, 2.4, {
		normal = Enum.NormalId.Front,
		yawSpread = 50,
		spread = 8,
		speed = { 12, 26 },
		life = { 0.4, 0.7 },
	})
	Fx.spray(ctx, g, "leafOne", c.LEAF, 18, {
		dir = right + UP * 0.45,
		spread = 36,
		speed = { 16, 32 },
		drag = 3,
		accel = V(0, -10, 0),
		life = { 0.6, 1.1 },
		size = { 1.3, 0.8 },
		rot = { 0, 360 },
		rotSpeed = { -360, 360 },
	})
	Fx.spray(ctx, (body * CFrame.new(1, 0, 0)).Position, "spark", PALE, 18, {
		area = V(2, 4.4, 1),
		dir = right,
		spread = 10,
		speed = { 30, 52 },
		drag = 4,
		life = { 0.16, 0.28 },
		size = { 3, 0.8 },
		alpha = { 0.1, 0.8 },
		parallel = true,
		squash = -0.4,
	})
	Fx.spray(ctx, (body * CFrame.new(1.2, 0.4, 0)).Position, "feather", PALE, 6, {
		dir = right + UP * 0.4,
		spread = 40,
		speed = { 10, 20 },
		drag = 3,
		accel = V(0, -6, 0),
		life = { 0.8, 1.3 },
		size = { 1.5, 1.1 },
		rot = { 0, 360 },
		rotSpeed = { -200, 200 },
		emission = 0.2,
	})
end

type Band = {
	start: (root: BasePart) -> Vector3, -- where it is caught at first (hand, foot, hip)
	rest: Vector3, -- its place on the shoulders (the root's frame)
	long: number,
	wide: number,
	color: Color3,
	phase: number,
	points: { Vector3 },
	curve: (u: number) -> Vector3,
}
local JOINTS = 6

pieces.windstep_scarf = function(ctx: Fx.Ctx)
	local caster = ctx.caster
	local first = SgKit.root(caster)
	if not caster or not first then
		return
	end
	local function part(name: string, spare: Vector3): (BasePart) -> Vector3
		return function(root: BasePart): Vector3
			local p = SgKit.partOf(caster, name)
			return if p then p.Position else root.CFrame:PointToWorldSpace(spare)
		end
	end
	local function band(
		start: (BasePart) -> Vector3,
		rest: Vector3,
		long: number,
		wide: number,
		color: Color3,
		phase: number
	): Band
		local at = start(first)
		return {
			start = start,
			rest = rest,
			long = long,
			wide = wide,
			color = color,
			phase = phase,
			points = table.create(JOINTS, at),
			curve = SgKit.curve({ at, at + UP * 0.1 }),
		}
	end
	local bands = {
		band(part("RightHand", V(2, 0.5, 0)), V(0.75, 1.5, 0.55), 13, 1.15, c.WIND:Lerp(AIR, 0.45), 0),
		band(part("RightFoot", V(1, -2.6, 0)), V(0, 1.2, 0.7), 10, 0.95, c.LEAF:Lerp(AIR, 0.35), 2.1),
		band(part("LowerTorso", V(0.6, -0.6, 0)), V(-0.75, 1.5, 0.55), 11.5, 1.05, AIR, 4.2),
	}
	if ctx.simple then
		bands = { bands[1] }
	end
	local clock, last = 0, 0
	local cloth: { { beam: Beam, w0: number, w1: number } } = {}
	local ending = math.max(1, ctx.seconds) - AWAY
	local gone = false
	local cap = ctx.seconds + 6
	SgKit.over(cap, function(_u: number, t: number): boolean?
		local dt = math.clamp(t - last, 0, 0.1)
		last, clock = t, t
		local root = SgKit.root(caster)
		if not root then
			gone = true
			return false
		end
		if t > ending and t < ending + 0.3 and worn(ctx) then
			ending = t + 0.05 -- the buff lasts on
		elseif t > 0.5 and t < ending and SgKit.preview() == false and not worn(ctx) then
			ending = t -- taken off early
		end
		if t > ending + AWAY then
			gone = true
			return false
		end
		-- (narrow while it is still short)
		local broad = math.clamp(t / 0.16, 0.1, 1)
		for _, piece in cloth do
			piece.beam.Width0 = piece.w0 * broad
			piece.beam.Width1 = piece.w1 * broad
		end
		local frame = root.CFrame
		local settle = math.clamp((t - LAND) / 0.2, 0, 1)
		settle = settle * settle * (3 - 2 * settle)
		local speed = root.AssemblyLinearVelocity
		local run = math.clamp(V(speed.X, 0, speed.Z).Magnitude / 16, 0, 1)
		local away = math.clamp((t - ending) / AWAY, 0, 1)
		for _, b in bands do
			local grown = math.clamp(t / 0.09, 0.08, 1) * (1 - 0.5 * settle * (1 - 0.35 * run))
			local seg = b.long * grown / (JOINTS - 1)
			local anchor = b.start(root):Lerp(frame:PointToWorldSpace(b.rest), settle)
			if away > 0 then
				anchor = b.points[1] + (frame.LookVector * -14 + UP * 13) * dt
			end
			b.points[1] = anchor
			-- the wind: to the right in the glide, then from the front; on the spot the bands sink and lick
			local wind = frame.RightVector * (1 - settle)
				+ (frame.LookVector * -1 + UP * (-0.25 + 0.2 * run)) * settle
				+ frame.RightVector * b.rest.X * 0.22 * settle
			for i = 2, JOINTS do
				local wave = math.sin(t * 8 - i * 1.25 + b.phase) * (0.35 + 0.1 * i) * (0.7 + 0.5 * settle)
				local side = frame.LookVector:Lerp(frame.RightVector, settle)
				local want = wind + UP * wave * 0.75 + side * math.cos(t * 6 - i + b.phase) * 0.3
				local now = b.points[i] - b.points[i - 1]
				local pull = math.clamp(dt * (if settle < 1 then 26 else 11), 0, 1)
				local dir = (if now.Magnitude > 0.05 then now.Unit else want.Unit):Lerp(want.Unit, pull)
				b.points[i] = b.points[i - 1] + (if dir.Magnitude > 0.05 then dir.Unit else want.Unit) * seg
			end
			b.curve = SgKit.curve(b.points)
		end
		return nil
	end, function()
		gone = true
	end)
	for k, b in bands do
		for half = 0, 1 do
			local w0 = b.wide * (if half == 0 then 0.55 else 1)
			local w1 = if half == 0 then b.wide else 0.05
			local holder = SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", b.color, {
				core = true,
				width = w0,
				width1 = w1,
				seconds = cap,
				hold = 1,
				alpha = if k == 1 then 0.18 else 0.25,
				emission = 0.35,
				brightness = 1.15,
				segments = 18,
				path = {
					fn = function(u: number): Vector3?
						if gone then
							return nil
						end
						-- (still a stub: all of it at the hand, too short to be drawn)
						return b.curve(if clock < 0.035 then 0 else u)
					end,
					u0 = half / 2,
					u1 = (half + 1) / 2,
					grow = 0,
				},
			})
			local beam = if holder then holder:FindFirstChildWhichIsA("Beam") else nil
			if beam then
				table.insert(cloth, { beam = beam, w0 = w0, w1 = w1 })
			end
		end
	end
end

pieces.windstep_glide = function(ctx: Fx.Ctx)
	local caster = ctx.caster
	SgKit.after(LAND, function()
		local root = SgKit.root(caster)
		if not root then
			return
		end
		local left = -root.CFrame.RightVector
		local foot = SgKit.partOf(caster, "LeftFoot")
		local g = SgKit.ground(if foot then foot.Position else root.Position + left) + UP * 0.4
		Fx.dust(ctx, CFrame.lookAt(g, g + left), c.DUST:Lerp(PALE, 0.3), 14, 2.2, {
			normal = Enum.NormalId.Front,
			yawSpread = 65,
			spread = 8,
			speed = { 9, 18 },
		})
		-- the wind closes round him, leaves in it
		local up = SgKit.helix(SgKit.centreOf(caster), 3.2, 1.7, -2.4, 2.6, 1.6)
		local started = 0
		SgKit.over(0.5, function(u: number): boolean?
			started = u
			return nil
		end)
		Fx.stream(
			ctx,
			function(): CFrame?
				local p = up(started)
				return if p then CFrame.new(p) else nil
			end,
			"leafOne",
			c.LEAF,
			60,
			0.5,
			{
				area = V(1, 1, 1),
				speed = { 2, 6 },
				drag = 2,
				accel = V(0, -7, 0),
				life = { 0.5, 1 },
				size = { 1.2, 0.8 },
				rot = { 0, 360 },
				rotSpeed = { -300, 300 },
			}
		)
	end)
	-- leaves at the heels while he runs
	SgKit.after(0.7, function()
		local seconds = math.max(0.1, ctx.seconds - 1)
		Fx.stream(ctx, SgKit.follow(caster, "feet"), "leafOne", c.LEAF, 7, seconds, {
			area = V(2.2, 0.4, 2.2),
			normal = Enum.NormalId.Top,
			spread = 60,
			speed = { 3, 7 },
			drag = 1.5,
			accel = V(0, -6, 0),
			life = { 0.6, 1 },
			sizeSeq = ns(0, 0.6, 0.2, 1, 1, 0.7),
			rot = { 0, 360 },
			rotSpeed = { -240, 240 },
			exact = true,
		})
	end)
end

return { pieces = pieces }
