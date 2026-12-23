--!strict
-- Blinding Light's pieces (Data/SkillFx/blindingLight). The motion: 0.12-0.20 the light is hidden behind the right hip, at
-- the hit (0.30) the weapon is whipped round the right side while the Cleric covers his own eyes.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local pieces: { [string]: Fx.Piece } = {}

local OPEN = 0.08 -- seconds the fan opens, right to left
local WARM = c.HOLY_PALE:Lerp(c.HOLY_CREAM, 0.45)
local SEEN = 1.2 -- seconds the bars stay before the eyes
local MOST = 5 -- enemies who get one

pieces.blindingLight_hide = function(ctx: Fx.Ctx)
	local tip = Fx.follow(ctx, "tip")
	local live = math.max(0.08, ctx.seconds - 0.06)
	Fx.stream(ctx, tip, "glow", c.HOLY, 45, live - 0.04, {
		speed = { 0, 0.2 },
		life = { 0.08, 0.12 },
		size = { 1.8, 1.2 },
		alpha = { 0.45, 1 },
		locked = true,
		emission = 0.5,
	})
	-- the light is sucked into the hiding place
	Fx.gather(ctx, tip, "spark", c.HOLY_PALE, 4.5, 60, live * 0.7, {
		life = { 0.12, 0.2 },
		size = { 1.6, 0.4 },
		parallel = true,
		emission = 0.6,
	})
end

-- Where the light is bared: the weapon's head, at least the height of the chest.
local function source(ctx: Fx.Ctx): Vector3
	local body = Fx.body(ctx)
	local tip = SgKit.point(ctx.caster, "tip") or (body * CFrame.new(1.5, 1, -1)).Position
	return V(tip.X, math.max(tip.Y, body.Position.Y + 0.6), tip.Z)
end

pieces.blindingLight_bare = function(ctx: Fx.Ctx)
	local at = source(ctx)
	-- the disc of light at the head of the weapon: white for two frames, then warm
	Fx.spray(ctx, at, "glow", SgKit.WHITE, 1, {
		speed = { 0, 0 },
		life = { 0.05, 0.05 },
		size = { 5, 5.4 },
		alpha = { 0, 0 },
		exact = true,
		emission = 1,
		zOffset = 1,
	})
	Fx.spray(ctx, at, "glow", WARM, 1, {
		speed = { 0, 0 },
		life = { 0.42, 0.42 },
		sizeSeq = ns(0, 6, 0.3, 5, 1, 2.4),
		alphaSeq = ns(0, 0.1, 0.4, 0.3, 1, 1),
		exact = true,
		emission = 0.6,
	})
	Fx.pop(ctx, at, "rays", c.HOLY_PALE, 8, 0.12, { emission = 0.6 })
	Fx.light(ctx, at + Fx.look(ctx) * 3, c.HOLY_CREAM, 30, 2.4, 0.45)
end

pieces.blindingLight_fan = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local floor = frame.Rotation + SgKit.ground(frame.Position)
	-- six blades at the height of the hips, from right to left; a wider fan (a breakpoint) opens the same six wider
	local n = if ctx.simple then 3 else 6
	local step = angle / n
	local reach = r * 1.42 -- (the image's last third is its clear tail: the light ends at the true edge)
	local wide = 2 * reach * math.tan(math.rad(step / 2)) * 0.78
	for i = 1, n do
		-- + is left: the first blade is the right one
		local deg = -angle / 2 + (i - 0.5) * step
		local near, far =
			floor:PointToWorldSpace(Fx.polar(deg, 0.8, 1.9)), floor:PointToWorldSpace(Fx.polar(deg, reach, 1.6))
		SgKit.after((i - 1) / n * OPEN, function()
			SgKit.beam(far, near, "trailSoft", if i % 2 == 0 then c.HOLY_PALE else c.HOLY_CREAM, {
				-- (one image of the soft trail over the whole blade: bright at the hand, melting away sideways and at the end)
				wrap = reach,
				width = wide * 1.3,
				width1 = 0.6,
				seconds = 0.55,
				hold = 0.35,
				alpha = if ctx.simple then 0.3 else 0,
				ends = 0.06,
				emission = 0.5,
				brightness = 1.4,
			})
		end)
	end
	-- the glare streams through the enemies: long streaks along the blades, dying at the true edge
	Fx.spray(ctx, frame, "spark", WARM, 26, {
		normal = Enum.NormalId.Front,
		yawSpread = angle / 2 - 3,
		spread = 3,
		drag = 3,
		speed = { r * 3, r * 3.7 },
		life = { 0.3, 0.42 },
		sizeSeq = ns(0, 1.5, 0.4, 4, 1, 1.4),
		parallel = true,
		squash = -0.3,
		emission = 0.7,
	})
	Fx.spray(ctx, CFrame.new(0, -1.9, 0) * frame, "smoke", c.DUST:Lerp(WARM, 0.5), 20, {
		normal = Enum.NormalId.Front,
		yawSpread = angle / 2,
		spread = 4,
		drag = 4,
		speed = { r * 2.6, r * 4 },
		life = { 0.45, 0.75 },
		sizeSeq = ns(0, 1, 1, 3),
		alphaSeq = ns(0, 0.4, 0.5, 0.55, 1, 1),
		rot = { 0, 360 },
		emission = 0.25,
	})
	SgKit.disc(floor:PointToWorldSpace(V(0, 0, -r * 0.55)), "glow", r * 0.95, WARM, {
		seconds = 1.2,
		from = 0.5,
		grow = 0.1,
		fadeIn = 0.02,
		alpha = 0.25,
	})
end

-- The enemies the light fell on (the event does not name them): monsters standing in the cone, the nearest first.
local function blinded(ctx: Fx.Ctx): { Model }
	local frame, r, angle = Fx.cone(ctx)
	local found: { { model: Model, far: number } } = {}
	local monsters = workspace:FindFirstChild("Monsters")
	for _, one in if monsters then monsters:GetChildren() else {} do
		if one:IsA("Model") then
			local p = frame:PointToObjectSpace(SgKit.centre(one))
			local far = math.sqrt(p.X * p.X + p.Z * p.Z)
			if far < r + 1.5 and math.abs(p.Y) < 8 and math.abs(math.deg(math.atan2(p.X, -p.Z))) < angle / 2 + 8 then
				table.insert(found, { model = one, far = far })
			end
		end
	end
	table.sort(found, function(a, b): boolean
		return a.far < b.far
	end)
	local out = {}
	for i = 1, math.min(#found, if ctx.simple then 3 else MOST) do
		out[i] = found[i].model
	end
	return out
end

pieces.blindingLight_afterimage = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local look = Fx.look(ctx)
	local floor = frame.Rotation + SgKit.ground(frame.Position)
	-- a level bar before the eyes of each, cream turning to the violet the eye keeps after a pale flash
	SgKit.after(OPEN, function()
		for _, model in blinded(ctx) do
			local head = SgKit.follow(model, "head")
			local function eyes(): CFrame?
				local h = head()
				return if h then CFrame.new(h.Position - look * 0.7 - Vector3.yAxis * 0.4) else nil
			end
			local function bar(tint: Color3, seconds: number, last: number)
				Fx.stream(ctx, eyes, "spark", tint, 24, seconds, {
					speed = { 0, 0 },
					life = { last, last },
					size = { 2.1, 2.1 },
					alphaSeq = ns(0, 0.6, 0.3, 0.3, 1, 1),
					rot = { 90, 90 },
					squash = 0.15,
					locked = true,
					emission = 0.45,
					zOffset = 0.6,
				})
			end
			bar(c.HOLY_CREAM, 0.3, 0.22)
			SgKit.after(0.26, function()
				bar(c.STORM_VIOLET, SEEN - 0.6, 0.34)
			end)
		end
		Fx.stream(
			ctx,
			function(): CFrame?
				local deg = SgKit.rng:NextNumber(-0.42, 0.42) * angle
				return CFrame.new(
					floor:PointToWorldSpace(
						Fx.polar(deg, r * SgKit.rng:NextNumber(0.4, 0.95), SgKit.rng:NextNumber(0.5, 5))
					)
				)
			end,
			"glow",
			c.HOLY_PALE,
			70,
			0.35,
			{
				speed = { 0.5, 2.5 },
				life = { 0.6, 1.1 },
				size = { 0.7, 0.1 },
				alpha = { 0.05, 1 },
				accel = V(0, -2, 0),
			}
		)
	end)
end

return { pieces = pieces }
