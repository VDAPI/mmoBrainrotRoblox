--!strict
-- Deep Freeze's pieces (Data/SkillFx/deepFreeze). The motion: the cupped left hand at the lips (0.07-0.15), a breath in
-- (0.25), the frost blown off the palm at the hit (0.34), then the mage stands frozen on one leg (0.42-0.52).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local SHUT = 0.05 -- seconds after the hit the block begins to rise
local RISE = 0.12 -- and how long it takes
local LIGHT = Color3.fromHex("#C4ECFF")
local SHADE = Color3.fromHex("#3B86CC")

-- How long the block stands: the freeze of this cast (breakpoints included).
local function stands(ctx: Fx.Ctx): number
	for _, effect in ctx.skill.effects or {} do
		if effect.kind == "freeze" then
			return math.clamp(tonumber(effect.duration) or 3, 1, 6)
		end
	end
	return 3
end

-- Half width and height of the block round this target; a giant is held to the waist.
local function block(target: Model?): (number, number)
	if not target then
		return 2.2, 7
	end
	local size = target:GetExtentsSize()
	local wide = math.clamp(math.max(size.X, size.Z) * 0.5, 2.2, 5)
	return wide, if size.Y > 9 then size.Y * 0.5 else math.clamp(size.Y * 1.2, 7, 9.5)
end

pieces.deepFreeze_inhale = function(ctx: Fx.Ctx)
	local palm = Fx.follow(ctx, "l")
	SgKit.after(0.06, function()
		-- frost lies in the cupped palm
		Fx.stream(ctx, palm, "smoke", c.MIST, 50, ctx.seconds - 0.12, {
			area = V(0.7, 0.3, 0.7),
			dir = UP,
			spread = 40,
			speed = { 1, 3 },
			life = { 0.2, 0.3 },
			size = { 1, 2 },
			alpha = { 0.3, 1 },
			rot = { 0, 360 },
			emission = 0.3,
		})
	end)
	-- the breath in: the cold of the air is drawn to the lips
	SgKit.after(0.1, function()
		Fx.gather(ctx, Fx.follow(ctx, "head"), "snowflake", c.ICE_WHITE, 5, 80, math.max(0.05, ctx.seconds - 0.3), {
			spread = 0,
			life = { 0.16, 0.22 },
			size = { 1.5, 0.5 },
			alpha = { 0.3, 0 },
			rot = { 0, 360 },
			emission = 0.5,
		})
	end)
end

pieces.deepFreeze_breath = function(ctx: Fx.Ctx)
	local at = ctx.at
	local palm = SgKit.point(ctx.caster, "l")
	if not at or not palm then
		return
	end
	local way = at - palm
	local far = math.max(2, way.Magnitude)
	local speed = far / 0.1
	Fx.stream(ctx, SgKit.fixedFrame(palm), "smoke", c.MIST, 260, 0.15, {
		dir = way,
		spread = 5,
		speed = { speed * 0.85, speed },
		life = { 0.11, 0.17 },
		sizeSeq = ns(0, 1.3, 1, 6),
		alphaSeq = ns(0, 0.15, 0.7, 0.35, 1, 1),
		rot = { 0, 360 },
		emission = 0.3,
	})
	Fx.stream(ctx, SgKit.fixedFrame(palm), "snowflake", c.ICE_WHITE, 130, 0.15, {
		dir = way,
		spread = 7,
		speed = { speed * 0.8, speed * 1.1 },
		life = { 0.11, 0.2 },
		size = { 1, 1.8 },
		alphaSeq = ns(0, 0, 0.8, 0.1, 1, 1),
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0.6,
	})
end

pieces.deepFreeze_shut = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	SgKit.after(SHUT + RISE, function()
		Fx.pop(ctx, at + UP * 1.4, "rays", LIGHT, 9, 0.08)
		Fx.light(ctx, at + UP, c.ICE, 22, 2, 0.45)
	end)
end

pieces.deepFreeze_block = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local target = ctx.target
	local centre = SgKit.centreOf(target)
	local half, tall = block(target)
	local lasts = stands(ctx)
	local g0 = SgKit.ground(at)
	-- a little askew, so that the camera behind the mage sees two walls
	local look = Fx.look(ctx)
	local turn = CFrame.lookAt(Vector3.zero, look) * CFrame.Angles(0, math.rad(32), 0)
	local axes = { turn.RightVector, turn.LookVector }

	local born, gone = 0, false
	local base: Vector3 = g0
	SgKit.after(SHUT, function()
		SgKit.over(lasts, function(_u: number, t: number): boolean?
			born = t
			local p = if target then centre() else at
			if not p then
				gone = true
				return false
			end
			base = V(p.X, g0.Y, p.Z)
			-- the freeze can end sooner (Shatter, a cleanse)
			local raw = if target then target:GetAttribute("Effects") else nil
			if t > 0.8 and target and (type(raw) ~= "string" or not string.find(raw, "freeze", 1, true)) then
				gone = true
				return false
			end
			return nil
		end, function()
			gone = true
			local mid = base + UP * tall * 0.5
			Fx.pop(ctx, mid, "hitStar", c.ICE_WHITE, 9, 0.08)
			Fx.spray(ctx, mid, "iceShard", LIGHT, 20, {
				colorSeq = Fx.cs(c.ICE_WHITE, c.ICE, c.ICE_DEEP),
				area = V(half * 1.8, tall * 0.8, half * 1.8),
				spread = 180,
				speed = { 9, 22 },
				drag = 1.5,
				accel = V(0, -48, 0),
				life = { 0.55, 0.95 },
				sizeSeq = ns(0, 3, 0.7, 2.3, 1, 1),
				alphaSeq = ns(0, 0, 0.75, 0.1, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -300, 300 },
				emission = 0.3,
			})
			Fx.smoke(
				ctx,
				mid - UP * 1.5,
				c.MIST,
				9,
				3.6,
				{ speed = { 3, 8 }, accel = V(0, -3, 0), life = { 0.6, 1 }, emission = 0.2 }
			)
		end)

		local function height(): number
			local u = math.clamp(born / RISE, 0.05, 1)
			return tall * (1 - (1 - u) * (1 - u))
		end
		-- the sign of an axis' wall that faces the camera
		local function toward(axis: Vector3): number
			local camera = workspace.CurrentCamera
			local eye = if camera then camera.CFrame.Position else base - look * 20
			return if (eye - base):Dot(axis) >= 0 then 1 else -1
		end
		local function edge(
			color: Color3,
			width: number,
			width1: number,
			alpha: number,
			emission: number,
			ends: () -> (Vector3, Vector3)
		): BasePart?
			return SgKit.beam(base, base + UP, "trailSoft", color, {
				core = true,
				width = width,
				width1 = width1,
				seconds = lasts + 0.05,
				hold = 1,
				alpha = alpha,
				brightness = 1.05,
				emission = emission,
				follow = function(): (Vector3?, Vector3?)
					if gone then
						return nil, nil
					end
					return ends()
				end,
			})
		end
		-- the two walls the camera sees, a light and a shaded one, as wide as they look from there
		for i, axis in axes do
			local other = axes[3 - i]
			local holder = edge(if i == 1 then SHADE else LIGHT, half * 1.6, half * 1.5, 0.3, 0.3, function()
				local p = base + axis * toward(axis) * half * 0.96
				return p - UP * 0.2, p + UP * height()
			end)
			local wall = if holder then holder:FindFirstChildWhichIsA("Beam", true) else nil
			if wall then
				SgKit.over(lasts, function(): boolean?
					if gone then
						return false
					end
					local camera = workspace.CurrentCamera
					local to = if camera then SgKit.flat(camera.CFrame.Position - base) else -look
					local seen = if to.Magnitude > 0.1 then math.abs(to.Unit:Cross(other).Y) else 0.7
					wall.Width0 = math.max(0.15, half * 2 * seen)
					wall.Width1 = wall.Width0
					return nil
				end)
			end
		end
		local function corner(sx: number, sz: number): Vector3
			return base + axes[1] * toward(axes[1]) * sx * half + axes[2] * toward(axes[2]) * sz * half
		end
		local near, far = 1, -1
		-- the lid: a diamond between its left and right corners, as deep as the camera looks down on it
		for _, side in { 1, -1 } do
			local holder = edge(c.ICE_WHITE, 0.04, half * 1.6, 0.25, 0.4, function()
				local up = UP * height()
				return corner(side, -side) + up, base + up
			end)
			local lid = if holder then holder:FindFirstChildWhichIsA("Beam", true) else nil
			if lid then
				SgKit.over(lasts, function(): boolean?
					if gone then
						return false
					end
					local camera = workspace.CurrentCamera
					local to = if camera then camera.CFrame.Position - base - UP * tall else UP
					-- (as deep as this camera sees it: flat from the side, so nothing stands on the block)
					lid.Width1 = math.max(0.02, half * 2.8 * math.max(0, to.Unit.Y))
					return nil
				end)
			end
		end
		if ctx.simple then
			return
		end
		-- the bright edges
		edge(c.ICE_WHITE, 0.26, 0.26, 0, 0.8, function()
			local p = corner(near, near)
			return p, p + UP * height()
		end)
		edge(c.ICE_WHITE, 0.18, 0.18, 0.1, 0.7, function()
			local p = corner(near, far)
			return p, p + UP * height()
		end)
		edge(c.ICE_WHITE, 0.18, 0.18, 0.1, 0.7, function()
			local p = corner(far, near)
			return p, p + UP * height()
		end)
	end)
	-- it cracks before it lets go
	SgKit.after(SHUT + lasts - 0.4, function()
		if gone then
			return
		end
		SgKit.standDisc(function(): Vector3?
			return if gone then nil else base + UP * tall * 0.5 - look * half
		end, "cracks", half * 1.7, c.ICE_WHITE, { seconds = 0.4, from = 0.3, grow = 0.8, hold = 1, alpha = 0 })
	end)
end

pieces.deepFreeze_rime = function(ctx: Fx.Ctx)
	local at = ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local half = block(ctx.target)
	SgKit.after(SHUT, function()
		SgKit.disc(g, "snowflake", half * 3, c.ICE, {
			seconds = 2.6,
			from = 0.2,
			grow = 0.06,
			fadeIn = 0.02,
			alpha = 0.1,
			hold = 0.6,
		})
		-- jagged ice heaped round its foot
		Fx.spray(ctx, g + UP * 0.8, "iceShard", LIGHT, 16, {
			colorSeq = ColorSequence.new(LIGHT, c.ICE),
			area = V(half * 3, 0.2, half * 3),
			shape = "disc",
			surface = true,
			speed = { 0, 0.05 },
			life = { 1.8, 2.6 },
			sizeSeq = ns(0, 0.5, 0.05, 2.7, 0.95, 2.6, 1, 0),
			alphaSeq = ns(0, 0, 0.9, 0.05, 1, 1),
			rot = { -35, 35 },
			emission = 0.3,
		})
		-- splinters thrown up as it shuts
		Fx.spray(ctx, g + UP, "debris", LIGHT, 20, {
			area = V(half * 2, 0.4, half * 2),
			dir = UP,
			spread = 48,
			speed = { 14, 34 },
			accel = V(0, -58, 0),
			life = { 0.45, 0.85 },
			size = { 1.3, 0.8 },
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.35,
		})
		Fx.ring(ctx, g + UP * 0.8, "smoke", c.MIST, 20, 22, {
			drag = 3.5,
			life = { 0.5, 0.9 },
			sizeSeq = ns(0, 1.4, 1, 4),
			alphaSeq = ns(0, 0.25, 0.5, 0.5, 1, 1),
			rot = { 0, 360 },
			emission = 0.2,
		})
	end)
	-- the cold runs down its walls
	SgKit.after(0.5, function()
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 0.7), "smoke", c.MIST, 11, math.max(0.2, stands(ctx) - 1), {
			area = V(half * 2.6, 0.3, half * 2.6),
			speed = { 1, 2.5 },
			life = { 0.8, 1.2 },
			sizeSeq = ns(0, 1.2, 1, 3),
			alphaSeq = ns(0, 1, 0.25, 0.55, 1, 1),
			rot = { 0, 360 },
			emission = 0.2,
		})
	end)
end

return { pieces = pieces }
