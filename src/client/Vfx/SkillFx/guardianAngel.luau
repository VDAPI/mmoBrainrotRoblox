--!strict
-- Guardian Angel's pieces (Data/SkillFx/guardianAngel). The motion: 0.19 the left arm low and far out, 0.33 it swings up round
-- the outside, 0.45 (hit) it is a roof over the head, 0.60 it presses the roof lower, 0.75 it opens. Two huge wings close
-- over the whole party like a roof: a bright leading edge and two rows of quills (one leaf image laid across a broad beam per
-- quill). While the ward lasts, small wings stay folded on every ally's shoulder blades. No ring over a head, no figure.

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

local SPAN = 11 -- studs from the ridge to a wing's end
local HIGH = 11 -- the ridge as the wings appear, then where they settle, then pressed down
local SETTLED = 8.6
local PRESSED = 7.4
local DOWN = 0.13
local PRESS = 0.15 -- seconds from the hit to the push (0.60 of the motion)
local OPEN = 0.42 -- the roof lets go
local LIFE = 1.25

local PALE = c.HOLY_CREAM
local WARM = c.HOLY_PALE:Lerp(c.HOLY_CREAM, 0.4)

-- A wing's lines from the ridge out: `row` 0 the leading edge, 1 the long quills under it, 2 the short ones over their
-- roots. x out, y over the ridge, z back.
local function edgeOf(row: number): { Vector3 }
	local list = {
		{
			V(0.3, -0.3, -1),
			V(SPAN * 0.3, 1.8, -1.1),
			V(SPAN * 0.62, 2.7, -1.2),
			V(SPAN * 0.9, 1.7, -1.2),
			V(SPAN + 0.6, -1.4, -1),
		},
		-- the middles of the quills: a line that hardly falls, so that they hang straight down, longer toward the end
		{ V(0.8, -1.8, 0), V(SPAN * 0.4, -0.7, 0), V(SPAN * 0.75, -0.6, 0), V(SPAN + 0.3, -1.9, 0) },
		{ V(1.55, -0.9, -0.6), V(SPAN * 0.4, 0.1, -0.6), V(SPAN * 0.75, 0.2, -0.6), V(SPAN + 0.4, -1, -0.6) },
	}
	return list[row + 1]
end

pieces.guardianAngel_rise = function(ctx: Fx.Ctx)
	local g = Fx.feetOf(ctx)
	local hand = Fx.follow(ctx, "l")
	local body = Fx.body(ctx)
	-- feathers start up from the ground at the left ...
	SgKit.after(math.max(0, ctx.seconds - 0.36), function()
		if Fx.cut(ctx) then
			return
		end
		Fx.spray(ctx, g - body.RightVector * 3 + UP * 0.4, "feather", PALE, 12, {
			area = V(5, 0.4, 5),
			dir = UP,
			spread = 25,
			speed = { 14, 26 },
			drag = 4,
			life = { 0.4, 0.6 },
			size = { 1.5, 1.1 },
			alpha = { 0.05, 1 },
			rot = { 0, 360 },
			rotSpeed = { -200, 200 },
			emission = 0.4,
		})
		Fx.ring(ctx, g + UP * 0.4, "smoke", c.DUST, 14, 12, {
			life = { 0.3, 0.55 },
			sizeSeq = ns(0, 0.8, 1, 2.2),
			alphaSeq = ns(0, 0.45, 0.5, 0.65, 1, 1),
			drag = 4,
			rot = { 0, 360 },
			emission = 0,
		})
	end)
	-- ... and follow the arm that lifts the wing
	SgKit.after(math.max(0, ctx.seconds - 0.26), function()
		Fx.stream(ctx, hand, "glow", WARM, 70, 0.2, {
			speed = { 0, 0.5 },
			life = { 0.14, 0.22 },
			size = { 2.6, 0.8 },
			alpha = { 0.3, 1 },
			emission = 0.6,
		})
		Fx.stream(ctx, hand, "feather", PALE, 50, 0.18, {
			speed = { 2, 5 },
			life = { 0.3, 0.45 },
			size = { 1.3, 0.9 },
			alpha = { 0.05, 1 },
			rot = { 0, 360 },
			rotSpeed = { -150, 150 },
			emission = 0.4,
		})
	end)
	-- a sketch of the two edges
	SgKit.after(math.max(0, ctx.seconds - 0.14), function()
		local right = edgeOf(0)
		local left = {}
		for i, p in right do
			left[i] = V(-p.X, p.Y, p.Z)
		end
		SgKit.shell(function(): CFrame?
			return if Fx.cut(ctx) then nil else body.Rotation + g + UP * HIGH
		end, { right, left }, PALE, { width = 0.85, seconds = 0.15, grow = 0.12, hold = 1, alpha = 0.2 })
	end)
end

pieces.guardianAngel_roof = function(ctx: Fx.Ctx)
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	local turn = Fx.body(ctx).Rotation
	local now = timer(LIFE)
	local function ridge(): CFrame
		local t = now()
		local a = math.clamp(t / DOWN, 0, 1)
		local b = math.clamp((t - PRESS + 0.05) / 0.07, 0, 1)
		local o = math.clamp((t - OPEN) / (LIFE - OPEN), 0, 1)
		local y = HIGH + (SETTLED - HIGH) * a * (2 - a) + (PRESSED - SETTLED) * b * b + 2.4 * o * o
		return turn + g + UP * y
	end
	-- the wings open again at the end: their ends swing out and up
	local function onWing(row: number, sign: number): (u: number) -> Vector3
		local line = SgKit.curve(edgeOf(row))
		return function(u: number): Vector3
			local p = line(u)
			local o = math.clamp((now() - OPEN) / (LIFE - OPEN), 0, 1)
			return ridge():PointToWorldSpace(V(p.X * sign * (1 + 0.12 * o), p.Y + p.X * 0.42 * o, p.Z))
		end
	end
	-- the leading edge, the long quills hanging from it, the short ones over their roots
	local look = {
		{ width = 0.9, tip = 0.4, row = 0, color = PALE, alpha = 0, emission = 0.65 },
		{ width = 2.8, tip = 7.4, row = 1, color = PALE, alpha = 0.1, emission = 0.45, quill = 1.5 },
		{ width = 2.4, tip = 5.4, row = 2, color = c.HOLY_PALE, alpha = 0.05, emission = 0.45, quill = 1.5 },
	}
	for i, l in look do
		if ctx.simple and i == 3 then
			continue
		end
		for _, sign in { -1, 1 } do
			local line = onWing(l.row, sign)
			SgKit.beam(Vector3.zero, Vector3.zero, if l.quill then "leafOne" else "trailSoft", l.color, {
				core = l.quill == nil,
				width = l.width,
				width1 = l.tip,
				seconds = LIFE,
				hold = 0.45,
				alpha = l.alpha,
				brightness = 1.2,
				emission = l.emission,
				wrap = l.quill,
				path = {
					fn = function(u: number): Vector3
						return line(u)
					end,
					u0 = 0,
					u1 = 1,
					-- the edge is there on the frame of the act, lit along its whole length
					grow = if l.quill then 0.07 else 0,
				},
			})
		end
	end
	-- the feathers hanging from the edges, their ends out and down as the camera sees them
	local right = turn.RightVector
	local seen = if SgKit.viewRight(right):Dot(right) < 0 then -1 else 1
	for _, sign in { -1, 1 } do
		local top, low = onWing(0, sign), onWing(1, sign)
		Fx.stream(
			ctx,
			function(): CFrame?
				local u = SgKit.rng:NextNumber(0.08, 0.97)
				return CFrame.new(top(u):Lerp(low(u), SgKit.rng:NextNumber(0.2, 1.25)) - UP * 0.5)
			end,
			"feather",
			PALE,
			60,
			OPEN + 0.12,
			{
				dir = -UP,
				spread = 8,
				speed = { 1, 3 },
				life = { 0.32, 0.5 },
				sizeSeq = ns(0, 2.2, 0.2, 3.1, 1, 2.6),
				alphaSeq = ns(0, 0.5, 0.15, 0.08, 0.6, 0.2, 1, 1),
				rot = if sign * seen > 0 then { 92, 122 } else { 148, 178 },
				colorSeq = Fx.cs(c.HOLY_CREAM, WARM, c.HOLY_PALE, 0.5),
				emission = 0.35,
				exact = not ctx.simple,
			}
		)
	end
end

pieces.guardianAngel_press = function(ctx: Fx.Ctx)
	local r = ctx.radius
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	Fx.light(ctx, g + UP * 7, PALE, 34, 2, 1)
	Fx.pop(ctx, g + UP * HIGH, "rays", PALE, 9, 0.1)
	SgKit.after(PRESS, function()
		-- the push of air: dust and light run to the true edge
		SgKit.disc(g, "dustRing", r * 1.08, WARM, {
			seconds = 0.85,
			from = 0.08,
			grow = 0.75,
			fadeIn = 0.02,
			alpha = 0.15,
			lift = 0.25,
		})
		SgKit.disc(g, "glow", SPAN * 1.5, c.HOLY_PALE, {
			seconds = 1.3,
			from = 0.5,
			grow = 0.15,
			fadeIn = 0.03,
			alpha = 0.4,
			lift = 0.1,
		})
		Fx.ring(ctx, g + UP * 0.7, "smoke", c.DUST:Lerp(PALE, 0.35), 40, 58, {
			life = { 0.6, 1.1 },
			sizeSeq = ns(0, 1.4, 0.4, 3.4, 1, 4.4),
			alphaSeq = ns(0, 0.3, 0.4, 0.5, 1, 1),
			drag = 3.2,
			rot = { 0, 360 },
			emission = 0.15,
		})
		Fx.ring(ctx, g + UP * 0.8, "spark", PALE, 28, 70, {
			drag = 3,
			life = { 0.35, 0.5 },
			sizeSeq = ns(0, 2, 0.4, 4.2, 1, 1),
			squash = -0.4,
			parallel = true,
		})
	end)
end

pieces.guardianAngel_fall = function(ctx: Fx.Ctx)
	local g = SgKit.ground(ctx.at or Fx.feetOf(ctx))
	-- the roof comes apart and its feathers sink slowly
	SgKit.after(OPEN, function()
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 7.5), "feather", PALE, 34, 0.5, {
			area = V(SPAN * 1.7, 2.5, SPAN * 0.9),
			speed = { 0.5, 2 },
			spread = 180,
			life = { 1.5, 2.2 },
			size = { 1.5, 1.2 },
			alphaSeq = ns(0, 1, 0.1, 0.05, 0.7, 0.2, 1, 1),
			accel = V(0, -3, 0),
			rot = { 0, 360 },
			rotSpeed = { -80, 80 },
			emission = 0.4,
		})
		Fx.stream(ctx, SgKit.fixedFrame(g + UP * 6), "spark", c.HOLY_PALE, 40, 0.6, {
			area = V(SPAN * 1.6, 4, SPAN * 0.8),
			speed = { 0.5, 2 },
			life = { 0.7, 1.2 },
			size = { 0.9, 0.1 },
			accel = V(0, -4, 0),
		})
	end)
end

-- How long the ward lasts (breakpoints lengthen it).
local function wardFor(ctx: Fx.Ctx): number
	local effects = if ctx.skill then ctx.skill.effects else nil
	for _, effect in (effects or {}) :: { any } do
		if effect.kind == "guardianAngel" then
			local d = effect.duration
			return math.clamp(tonumber(if type(d) == "table" then d[1] else d) or 6, 1, 12)
		end
	end
	return 6
end

-- True until the ward is gone from `model`: it was on it and is there no longer (used up, dispelled, run out).
local function warded(model: Model?): () -> boolean
	local seen = false
	return function(): boolean
		if not model or not model.Parent then
			return false
		end
		local raw = model:GetAttribute("Effects")
		local on = type(raw) == "string" and string.find(raw, "guardianAngel", 1, true) ~= nil
		seen = seen or on
		return on or not seen
	end
end

-- A pair of wings, two studs long, that stays on the shoulder blades while the ward lasts; they breathe slowly.
local function smallWings(model: Model?, seconds: number)
	local on = warded(model)
	local now = timer(seconds)
	for _, sign in { -1, 1 } do
		local fold = SgKit.curve({ V(0.4, 0, 0.8), V(1, 0.75, 1), V(1.6, 1.35, 1.2), V(2.2, 1.85, 1.3) })
		SgKit.beam(Vector3.zero, Vector3.zero, "leafOne", PALE, {
			width = 1.2,
			width1 = 2.9,
			wrap = 0.72,
			seconds = seconds,
			hold = 0.94,
			alpha = 0.6,
			brightness = 1.2,
			emission = 0.45,
			path = {
				fn = function(u: number): Vector3?
					local root = SgKit.root(model)
					if not root or not on() then
						return nil
					end
					local p = fold(u)
					local beat = math.sin(now() * 1.9) * 0.14 * u
					return root.CFrame:PointToWorldSpace(V(sign * p.X * (1 + beat), p.Y + beat * 1.5, p.Z))
				end,
				u0 = 0,
				u1 = 1,
				grow = 0.25,
			},
		})
	end
end

-- A small pair of wings folds over an ally and its body lights up.
pieces.guardianAngel_ward = function(ctx: Fx.Ctx)
	local who = ctx.target
	if not ctx.simple then
		SgKit.after(PRESS, function()
			smallWings(who, wardFor(ctx) - PRESS)
		end)
	end
	local chest = SgKit.follow(who, "chest")
	SgKit.after(PRESS, function()
		local at = chest()
		if not at then
			return
		end
		Fx.spray(ctx, at, "glow", WARM, 1, {
			speed = { 0, 0 },
			life = { 0.7, 0.7 },
			sizeSeq = ns(0, 4, 0.3, 6.5, 1, 7),
			alphaSeq = ns(0, 0.35, 0.4, 0.5, 1, 1),
			exact = true,
			emission = 0.5,
		})
		Fx.spray(ctx, at.Position + UP * 2.4, "feather", PALE, 6, {
			area = V(3.4, 0.6, 1),
			dir = -UP,
			spread = 25,
			speed = { 3, 5 },
			drag = 2,
			life = { 0.7, 1.1 },
			size = { 1.8, 1.4 },
			alphaSeq = ns(0, 0.1, 0.6, 0.2, 1, 1),
			rot = { 100, 170 },
			emission = 0.4,
		})
	end)
end

-- The save: the wings clap shut round the one who was dying, a seam of light, then they burst into feathers.
pieces.guardianAngel_save = function(ctx: Fx.Ctx)
	local who = ctx.target
	local at = if who then SgKit.centre(who) else ctx.at
	if not at then
		return
	end
	local g = SgKit.ground(at)
	local shut, burst = 0.12, 0.42
	local now = timer(burst + 0.35)
	local feet = SgKit.follow(who, "feet")
	local last = g
	local turn = Fx.body(ctx).Rotation
	-- a folded wing: from the back up over the shoulder, then down round the body to its tip at the ground
	local fold = SgKit.curve({ V(0.2, 4.6, 0), V(1.5, 7.4, 0), V(2.9, 6.1, 0), V(2.6, 3, 0), V(0.7, 0.4, 0) })
	local function wing(sign: number, deep: number): (u: number) -> Vector3
		return function(u: number): Vector3
			local f = feet()
			if f then
				last = f.Position
			end
			local t = now()
			local k = math.clamp(t / shut, 0, 1)
			local o = math.clamp((t - burst) / 0.3, 0, 1)
			local open = (1 - k * k) * 6.5 + o * (2 - o) * 6.5
			local p = fold(u)
			local out = p.X * (1 - deep * 0.32) + open * u
			return last + turn:VectorToWorldSpace(V(sign * out, p.Y - deep * (1 - u) + open * u * 0.5, 0.5))
		end
	end
	for _, sign in { -1, 1 } do
		for row = 0, 1 do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if row == 0 then PALE else c.HOLY_PALE, {
				core = true,
				width = if row == 0 then 0.8 else 1.5,
				width1 = 0.1,
				seconds = burst + 0.3,
				hold = 0.6,
				alpha = row * 0.35,
				brightness = 1.2,
				emission = 0.55,
				path = { fn = wing(sign, row), u0 = 0, u1 = 1, grow = 0 },
			})
		end
	end
	SgKit.disc(g, "glow", 7, c.HOLY_PALE, { seconds = 1.2, from = 0.4, grow = 0.15, fadeIn = 0.03, alpha = 0.2 })
	SgKit.after(shut, function()
		-- the seam
		Fx.spray(ctx, last + UP * 4, "spark", PALE, 1, {
			speed = { 0, 0 },
			life = { 0.28, 0.28 },
			sizeSeq = ns(0, 7, 0.3, 10, 1, 11),
			alphaSeq = ns(0, 0, 0.5, 0.1, 1, 1),
			exact = true,
			zOffset = 1,
		})
		Fx.light(ctx, last + UP * 4, PALE, 24, 2.6, 0.7)
		Fx.ring(ctx, last + UP * 0.5, "smoke", c.DUST:Lerp(PALE, 0.4), 16, 18, {
			life = { 0.4, 0.7 },
			sizeSeq = ns(0, 1, 1, 3),
			alphaSeq = ns(0, 0.35, 0.5, 0.6, 1, 1),
			drag = 4,
			rot = { 0, 360 },
			emission = 0.1,
		})
	end)
	SgKit.after(burst, function()
		Fx.pop(ctx, last + UP * 3.4, "rays", PALE, 9, 0.12)
		Fx.spray(ctx, last + UP * 3.4, "feather", PALE, 26, {
			speed = { 12, 26 },
			drag = 3.5,
			life = { 1, 1.7 },
			size = { 1.9, 1.4 },
			alphaSeq = ns(0, 0, 0.6, 0.15, 1, 1),
			accel = V(0, -5, 0),
			rot = { 0, 360 },
			rotSpeed = { -120, 120 },
			emission = 0.45,
		})
	end)
end

return { pieces = pieces }
