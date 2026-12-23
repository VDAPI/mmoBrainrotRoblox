--!strict
-- Camouflage's pieces (Data/SkillFx/camouflage). The motion ("Cat"): the palm opens to the ground (0.06), 0.20 (the hit) the body
-- drops flat, palm down wide of the hip; the paw lifts (0.38), is set down one step ahead (0.47), the weight creeps over it.
-- What lasts (camouflage_prowl) is drawn for the hunter himself only: others must not find him by it.

local Players = game:GetService("Players")

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local MOSS = Color3.fromHex("#4C6B2E")
local FERN = Color3.fromHex("#7FA84A")
local RUST = Color3.fromHex("#A87A3C") -- last year's leaves
local SHADE = Color3.fromHex("#10180C")
local AMBER = Color3.fromHex("#FFB640")

pieces.camouflage_stir = function(ctx: Fx.Ctx)
	local g = Fx.feetOf(ctx)
	local tints = { FERN, MOSS, RUST }
	for i, tint in tints do
		if ctx.simple and i == 3 then
			break
		end
		-- (up 4-6 studs and stopped there: the drag)
		Fx.spray(ctx, CFrame.new(g + UP * 0.3), "leafOne", tint, 18, {
			area = V(9, 0.2, 9),
			spread = 14,
			speed = { 34, 56 },
			drag = 9,
			life = { ctx.seconds + 0.02, ctx.seconds + 0.05 },
			sizeSeq = ns(0, 0.8, 0.4, 1.5, 1, 1.5),
			alphaSeq = ns(0, 0, 0.9, 0, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -260, 260 },
			emission = 0.05,
		})
	end
	SgKit.disc(
		g,
		"swirl",
		4.6,
		MOSS,
		{ seconds = ctx.seconds + 0.05, from = 1.1, fadeIn = 0.06, alpha = 0.35, spin = 7 }
	)
end

pieces.camouflage_hush = function(ctx: Fx.Ctx)
	local g = Fx.feetOf(ctx)
	SgKit.disc(g, "glow", 6.5, SHADE, {
		seconds = 1.6,
		from = 0.5,
		grow = 0.1,
		fadeIn = 0.05,
		alpha = 0.3,
		hold = 0.45,
	})
	-- everything in the air comes down together
	Fx.spray(ctx, CFrame.new(g + UP * 6), "leafOne", FERN, 34, {
		area = V(7, 1.6, 7),
		normal = Enum.NormalId.Bottom,
		spread = 6,
		speed = { 34, 44 },
		life = { 0.12, 0.15 },
		size = { 1.6, 1.6 },
		alpha = { 0, 0.1 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0.05,
	})
	SgKit.after(0.1, function()
		Fx.ring(ctx, g + UP * 0.4, "leafOne", FERN, 34, 30, {
			drag = 4.5,
			spread = 8,
			speed = { 16, 38 },
			accel = V(0, -6, 0),
			life = { 0.6, 1.2 },
			size = { 1.4, 1 },
			alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
			rot = { 0, 360 },
			rotSpeed = { -300, 300 },
			emission = 0.05,
		})
		Fx.ring(ctx, g + UP * 0.4, "smoke", c.DUST_DARK:Lerp(MOSS, 0.4), 22, 22, {
			drag = 4,
			life = { 0.4, 0.8 },
			sizeSeq = ns(0, 1, 0.4, 2.6, 1, 3.4),
			alphaSeq = ns(0, 0.25, 0.4, 0.55, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
	end)
end

pieces.camouflage_cloak = function(ctx: Fx.Ctx)
	SgKit.after(0.07, function()
		local body = Fx.body(ctx)
		local g = SgKit.ground(body.Position)
		local frame = CFrame.lookAt(g, g + body.LookVector)
		-- the heap: broad at the ground, over his back at the top; the leaves settle on it and lie
		local layers = {
			{ at = 0.4, area = V(7, 0.8, 7.6), n = 34, size = 1.8, color = MOSS, life = 1.6 },
			{ at = 2.3, area = V(3.8, 3, 5.4), n = 42, size = 1.6, color = MOSS:Lerp(FERN, 0.55), life = 1.2 },
			{ at = 1.5, area = V(5, 3.2, 6), n = 11, size = 1.4, color = RUST, life = 1.3 },
		}
		for _, layer in layers do
			Fx.spray(ctx, frame * CFrame.new(0, layer.at + 0.5, -0.7), "leafOne", layer.color, layer.n, {
				area = layer.area,
				normal = Enum.NormalId.Bottom,
				spread = 20,
				speed = { 1, 5 },
				drag = 7,
				accel = V(0, -0.4, 0),
				life = { layer.life * 0.8, layer.life * 1.15 },
				sizeSeq = ns(0, layer.size, 0.8, layer.size, 1, layer.size * 0.6),
				alphaSeq = ns(0, 0, 0.72, 0, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -25, 25 },
				emission = 0,
			})
		end
	end)
end

pieces.camouflage_prowl = function(ctx: Fx.Ctx)
	local caster = ctx.caster
	local mine = Players.LocalPlayer
	if not caster or not mine or mine.Character ~= caster then
		return
	end
	local seen = false
	local out = false
	local function hidden(): boolean
		if out or not caster.Parent then
			return false
		end
		local raw = caster:GetAttribute("Effects")
		local on = type(raw) == "string" and string.find(raw, "camouflage", 1, true) ~= nil
		seen = seen or on
		return on or not seen
	end
	local cap = ctx.seconds + 4
	-- leaves slide off his back now and then
	SgKit.after(0.5, function()
		local back = SgKit.follow(caster, "chest")
		Fx.stream(
			ctx,
			function(): CFrame?
				local f = back()
				return if f and hidden() then f else nil
			end,
			"leafOne",
			FERN,
			9,
			cap,
			{
				area = V(2.6, 1.6, 2.6),
				normal = Enum.NormalId.Bottom,
				spread = 50,
				speed = { 0.5, 2 },
				accel = V(0, -3, 0),
				life = { 0.8, 1.2 },
				sizeSeq = ns(0, 0.5, 0.2, 1, 1, 0.8),
				alphaSeq = ns(0, 0.2, 0.7, 0.2, 1, 1),
				rot = { 0, 360 },
				rotSpeed = { -120, 120 },
				emission = 0.05,
				exact = true,
			}
		)
	end)
	-- three or four leaves stay caught on his back all the while
	SgKit.after(0.35, function()
		local back = SgKit.follow(caster, "chest")
		Fx.stream(
			ctx,
			function(): CFrame?
				local f = back()
				local root = SgKit.root(caster)
				return if f
						and root
						and hidden()
					then root.CFrame.Rotation + f.Position + root.CFrame.LookVector * -0.75
					else nil
			end,
			"leafOne",
			MOSS,
			2.6,
			cap,
			{
				area = V(1.7, 1.9, 0.2),
				speed = { 0, 0 },
				life = { 1.3, 1.6 },
				sizeSeq = ns(0, 1.2, 0.15, 1.6, 1, 1.5),
				alphaSeq = ns(0, 0.2, 0.1, 0, 0.85, 0, 1, 1),
				colorSeq = ColorSequence.new(FERN:Lerp(SgKit.WHITE, 0.15), RUST),
				rot = { 0, 360 },
				rotSpeed = { -15, 15 },
				emission = 0.1,
				locked = true,
				zOffset = 0.5,
				exact = true,
			}
		)
	end)
	-- prints: the paw's first step ahead, then one every couple of studs
	local count = 0
	local function print(at: Vector3)
		count += 1
		SgKit.disc(at, "leafOne", 1.1, if count % 2 == 0 then MOSS else FERN, {
			seconds = 1,
			from = 1.5,
			grow = 0.08,
			fadeIn = 0.02,
			alpha = 0.1,
			hold = 0.4,
			tilt = CFrame.Angles(0, SgKit.rng:NextNumber(-0.5, 0.5), 0),
		})
	end
	SgKit.after(0.27, function()
		local paw = SgKit.point(caster, "r")
		if paw then
			print(SgKit.ground(paw))
		end
	end)
	local last: Vector3? = nil
	local side = 1
	SgKit.over(cap, function(_u: number, t: number): boolean?
		if not hidden() then
			return false
		end
		local root = SgKit.root(caster)
		if root and t > 0.6 then
			local p = root.Position
			local from = last or p
			last = from
			if (p - from).Magnitude > 4 then
				last = p
				side = -side
				print(SgKit.ground(p + root.CFrame.RightVector * 0.7 * side))
			end
		end
		return nil
	end, function()
		out = true
		-- out of hiding: the sure hit waits on the point of the arrow
		local tip = SgKit.point(caster, "tip")
		if tip then
			Fx.pop(ctx, tip, "hitStar", AMBER, 3.5, 0.25)
		end
	end)
end

return { pieces = pieces }
