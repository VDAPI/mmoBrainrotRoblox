--!strict
-- Mana Shield's pieces (Data/SkillFx/manaShield). The motion: breathes in with the arms wide open (0.15), the hands sweep in
-- (0.21), and at the hit (0.28) the brow is bowed to the head of the upright weapon; the head comes up at 0.56.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local KIND = "manaShield" -- the effect it shows

-- True until the shield is gone: its effect was on the caster and is there no longer (broken, dispelled, run out).
local function lasting(ctx: Fx.Ctx): () -> boolean
	local seen = false
	return function(): boolean
		local model = ctx.caster
		if not model or not model.Parent then
			return false
		end
		local raw = model:GetAttribute("Effects")
		local on = type(raw) == "string" and string.find(raw, KIND, 1, true) ~= nil
		seen = seen or on
		return on or not seen
	end
end

local GLOBE = 3.7 -- its radius
local MANA = Color3.fromHex("#5C93FF")
local DEEP = Color3.fromHex("#2F5BE0")
local PALE = Color3.fromHex("#D6E4FF")

-- Its middle: a little over the root, moving with him; nil once it is gone.
local function middle(ctx: Fx.Ctx): () -> Vector3?
	local on = lasting(ctx)
	local caster = ctx.caster
	return function(): Vector3?
		local root = SgKit.root(caster)
		return if root and on() then root.Position + UP * 0.25 else nil
	end
end

-- The hoops: how far each leans from lying level, where its lean points at the start, how fast that turns.
local HOOPS = {
	{ lean = 62, at = 20, turn = 34 },
	{ lean = 68, at = 125, turn = -26 },
	{ lean = 24, at = 250, turn = 30 },
}
local LOCK = 0.14 -- the first hoop snaps shut this long after the hit, the others STEP apart
local STEP = 0.05
local SNAP = 0.07 -- a hoop's fall from outside

local function normalOf(hoop: { lean: number, at: number, turn: number }, t: number): Vector3
	local a, tilt = math.rad(hoop.at + hoop.turn * t), math.rad(hoop.lean)
	return V(math.cos(a) * math.sin(tilt), math.cos(tilt), math.sin(a) * math.sin(tilt))
end

pieces.manaShield_breath = function(ctx: Fx.Ctx)
	local chest, head = Fx.follow(ctx, "chest"), Fx.follow(ctx, "head")
	-- out with the open arms...
	Fx.stream(ctx, chest, "glow", MANA, 70, 0.13, {
		shape = "sphere",
		surface = true,
		area = V(2, 3, 2),
		speed = { 9, 13 },
		drag = 5,
		life = { 0.2, 0.28 },
		size = { 0.8, 1.7 },
		alpha = { 0.2, 0.7 },
		emission = 0.7,
	})
	-- ...and all of it back to the brow
	SgKit.after(0.13, function()
		Fx.gather(ctx, head, "spark", PALE, 4, 150, ctx.seconds - 0.2, {
			life = { 0.09, 0.14 },
			size = { 1.9, 0.6 },
			to = MANA,
			parallel = true,
			squash = -0.5,
		})
	end)
end

pieces.manaShield_thought = function(ctx: Fx.Ctx)
	local head = SgKit.point(ctx.caster, "head")
	if not head then
		return
	end
	-- a wave of light runs from the brow down over the whole body
	Fx.spray(ctx, head - UP * 0.4, "glow", MANA, 3, {
		dir = -UP,
		spread = 0,
		speed = { 11, 11 },
		drag = 4,
		life = { 0.24, 0.24 },
		sizeSeq = ns(0, 1.6, 0.6, 5.5, 1, 6.5),
		alphaSeq = ns(0, 0, 0.65, 0.1, 1, 1),
		colorSeq = Fx.cs(PALE, MANA, MANA, 0.35),
		exact = true,
		emission = 0.6,
		zOffset = 2,
	})
	Fx.light(ctx, head, ctx.color, 18, 1.8, 0.7)
	-- a wave of motes runs out of the brow to where the globe will stand
	SgKit.after(0.04, function()
		Fx.spray(ctx, head - UP * 1.5, "glow", MANA, 34, {
			shape = "sphere",
			surface = true,
			area = V(1.4, 1.4, 1.4),
			speed = { 20, 24 },
			drag = 6,
			life = { 0.35, 0.65 },
			sizeSeq = ns(0, 0.5, 0.3, 1.1, 1, 0.1),
			colorSeq = Fx.cs(PALE, MANA, DEEP, 0.3),
			emission = 0.7,
		})
	end)
end

pieces.manaShield_globe = function(ctx: Fx.Ctx)
	local mid = middle(ctx)
	local seconds = math.max(1.2, ctx.seconds)
	local function live(): boolean
		return mid() ~= nil
	end
	-- the sphere: its rim always faces the camera
	SgKit.after(0.03, function()
		SgKit.standDisc(mid, "ring", GLOBE, MANA, {
			seconds = seconds - 0.03,
			from = 0.12,
			grow = 0.16 / seconds,
			alpha = 0.22,
			hold = 0.96,
			edge = true,
			live = live,
		})
	end)
	for i, hoop in HOOPS do
		if ctx.simple and i == 3 then
			continue
		end
		local start = LOCK + STEP * (i - 1) - SNAP
		SgKit.after(start, function()
			local t = 0
			SgKit.over(seconds, function(_u: number, now: number): boolean?
				t = now
				return live()
			end)
			SgKit.standDisc(mid, "ring", GLOBE * 0.97, if i == 1 then PALE:Lerp(MANA, 0.45) else MANA:Lerp(DEEP, 0.3), {
				normal = function(): Vector3?
					return normalOf(hoop, t)
				end,
				seconds = seconds - start,
				-- it comes from outside and locks
				from = 1.55,
				grow = SNAP / seconds,
				alpha = 0.1,
				hold = 0.96,
				edge = true,
				live = live,
			})
		end)
	end
	-- the glass: blue light through the whole sphere as it closes, then only a breath of it
	SgKit.after(0.1, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local at = mid()
				return if at then CFrame.new(at) else nil
			end,
			"glow",
			MANA,
			5,
			seconds - 0.9,
			{
				speed = { 0, 0 },
				life = { 0.8, 0.8 },
				size = { GLOBE * 2.3, GLOBE * 2.3 },
				alphaSeq = ns(0, 1, 0.3, 0.86, 0.7, 0.86, 1, 1),
				locked = true,
				exact = true,
				emission = 0.4,
			}
		)
	end)
	-- motes rising inside
	SgKit.after(0.3, function()
		Fx.stream(
			ctx,
			function(): CFrame?
				local at = mid()
				return if at then CFrame.new(at - UP * 2) else nil
			end,
			"glow",
			MANA,
			9,
			seconds - 0.8,
			{
				shape = "cylinder",
				area = V(GLOBE * 1.4, 1, GLOBE * 1.4),
				spread = 6,
				speed = { 1.5, 3 },
				life = { 1, 1.6 },
				sizeSeq = ns(0, 0.2, 0.3, 0.75, 1, 0.1),
				alphaSeq = ns(0, 1, 0.2, 0.15, 0.7, 0.3, 1, 1),
				colorSeq = Fx.cs(PALE, MANA, DEEP, 0.4),
				emission = 0.65,
			}
		)
	end)
end

pieces.manaShield_stars = function(ctx: Fx.Ctx)
	local mid = middle(ctx)
	local seconds = math.max(1.2, ctx.seconds)
	-- each hoop locks with a flash of its own and chips flying off it
	for i, hoop in HOOPS do
		if ctx.simple and i == 3 then
			continue
		end
		SgKit.after(LOCK + STEP * (i - 1), function()
			local at = mid()
			if not at then
				return
			end
			local axis = normalOf(hoop, SNAP)
			Fx.pop(
				ctx,
				at,
				"glow",
				if i == 1 then PALE else MANA,
				GLOBE * 2.1,
				0.07,
				{ emission = 0.5, alphaSeq = ns(0, 0.45, 0.5, 0.6, 1, 1) }
			)
			Fx.spray(ctx, CFrame.lookAt(at, at + axis:Cross(V(0.1, 1, 0.2)).Unit, axis), "iceShard", PALE, 7, {
				shape = "sphere",
				surface = true,
				area = Vector3.one * GLOBE * 1.9,
				speed = { 9, 17 },
				drag = 2.5,
				life = { 0.35, 0.6 },
				sizeSeq = ns(0, 0.95, 0.5, 0.8, 1, 0.2),
				alphaSeq = ns(0, 0, 0.6, 0.1, 1, 1),
				colorSeq = Fx.cs(PALE, MANA, DEEP, 0.4),
				accel = V(0, -22, 0),
				rot = { 0, 360 },
				rotSpeed = { -300, 300 },
				emission = 0.5,
			})
		end)
	end
	-- a mote runs along every hoop and draws a tail behind it
	for i, hoop in HOOPS do
		if ctx.simple and i > 1 then
			continue
		end
		local start = LOCK + STEP * (i - 1)
		SgKit.after(start, function()
			local live = seconds - start - 0.35
			local t = 0
			SgKit.over(live, function(_u: number, now: number): boolean?
				t = now
				return mid() ~= nil
			end)
			Fx.stream(
				ctx,
				function(): CFrame?
					local at = mid()
					if not at then
						return nil
					end
					local axis = normalOf(hoop, t + SNAP)
					local side = axis:Cross(UP).Unit
					local a = t * (if i == 2 then -3.4 else 3.1) + i * 2
					return CFrame.new(at + (side * math.cos(a) + axis:Cross(side) * math.sin(a)) * GLOBE * 0.97)
				end,
				"glow",
				PALE,
				34,
				live,
				{
					speed = { 0, 0 },
					life = { 0.3, 0.36 },
					sizeSeq = ns(0, 1.25, 0.3, 0.9, 1, 0.1),
					alpha = { 0, 0.7 },
					to = MANA,
					emission = 0.8,
				}
			)
		end)
	end
end

return { pieces = pieces }
