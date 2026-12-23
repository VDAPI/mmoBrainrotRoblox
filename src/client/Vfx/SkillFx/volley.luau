--!strict
-- Volley's pieces (Data/SkillFx/volley). The motion: the bow lies flat at the breastbone and the body mows from left to right
-- in four hard beats, 0.12 s apart from the hit (0.22); the server's arrows come one every 0.06 s.

local Fx = require(script.Parent.Parent.SkillFxKit)
local Pool = require(script.Parent.Parent.Pool)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local STEP = 0.06 -- seconds between two arrows (as the server's)
local FLY = 0.16
local STAND = 1.1 -- seconds an arrow stands in the ground
local LENGTH = 4
local PALE = c.WIND:Lerp(SgKit.WHITE, 0.3)
local EARTH = c.WOOD:Lerp(c.DUST, 0.35)
local CLOD = Color3.fromHex("#5A432C")
local CREAM = Color3.fromHex("#FFF6D8")
local MOSS = Color3.fromHex("#2F5A2C") -- the dark edge that keeps the crescent readable on grass
local PUFF = c.DUST:Lerp(c.WIND, 0.45)

-- Where arrow `i` of `n` goes: degrees from the look (+ left), from the left edge to the right one.
local function bearing(i: number, n: number, angle: number): number
	return angle / 2 - angle * (i - 0.5) / n
end

-- One arrow of plain parts, held by its point; frame looks the way it flies.
local function arrow(vanes: number): ((point: CFrame, alpha: number) -> (), () -> ())
	local shaft = Pool.part("Cylinder", c.WOOD:Lerp(c.HOT, 0.45), V(LENGTH, 0.42, 0.42), Enum.Material.Wood, 0)
	local feathers = {}
	for i = 1, vanes do
		feathers[i] = Pool.part("Wedge", CREAM, V(0.14, 0.95, 1.5), Enum.Material.SmoothPlastic, 0)
	end
	return function(point: CFrame, alpha: number)
		shaft.CFrame = point * CFrame.new(0, 0, LENGTH / 2) * CFrame.Angles(0, math.pi / 2, 0)
		shaft.Transparency = alpha
		for i, vane in feathers do
			vane.CFrame = point
				* CFrame.new(0, 0, LENGTH - 0.85)
				* CFrame.Angles(0, 0, math.pi * 2 / vanes * i)
				* CFrame.new(0, 0.5, 0)
			vane.Transparency = alpha
		end
	end, function()
		Pool.release(shaft)
		for _, vane in feathers do
			Pool.release(vane)
		end
	end
end

-- Earth torn up: `list` = foot points and the way each clod leans. Plain wedges in pairs, up in a blink, sunk after `stay`.
local function clods(list: { { at: Vector3, out: Vector3 } }, tall: number, stay: number)
	type Clod = { part: BasePart, frame: CFrame, tall: number }
	local all: { Clod } = {}
	for _, spot in list do
		local lean = CFrame.lookAt(spot.at, spot.at + spot.out)
		for k = 1, 2 do
			local h = tall * SgKit.rng:NextNumber(0.75, 1.1) * (if k == 1 then 1 else 0.65)
			local wide = h * SgKit.rng:NextNumber(0.6, 0.85)
			table.insert(all, {
				part = Pool.part(
					"Wedge",
					if k == 1 then CLOD else CLOD:Lerp(EARTH, 0.6),
					V(wide, h, h * 0.7),
					Enum.Material.Ground,
					0
				),
				frame = lean
					* CFrame.new((k - 1.5) * h * 0.7, 0, (k - 1.5) * h * 0.3)
					* CFrame.Angles(math.rad(-24), math.rad(SgKit.rng:NextNumber(-50, 50)), 0),
				tall = h,
			})
		end
	end
	local function pose(_u: number, t: number): boolean?
		local up = math.min(1, t / 0.05)
		local down = math.clamp((t - stay) / 0.25, 0, 1)
		for _, clod in all do
			clod.part.CFrame = clod.frame * CFrame.new(0, clod.tall * (0.4 * up - 0.9 * down - 0.1), 0)
		end
		return nil
	end
	pose(0, 0)
	SgKit.over(stay + 0.25, pose, function()
		for _, clod in all do
			Pool.release(clod.part)
		end
	end)
end

pieces.volley_lay = function(ctx: Fx.Ctx)
	local live = math.max(0.1, ctx.seconds - 0.04)
	local clock = 0
	SgKit.over(live, function(_u: number, t: number)
		clock = t
		return nil
	end)
	local function belt(): CFrame?
		if Fx.cut(ctx) then
			return nil
		end
		-- the belt swings back to the left before the first beat
		local deg = -40 + 90 * clock / live + SgKit.rng:NextNumber(-25, 25)
		local f = Fx.body(ctx)
		local p = f:PointToWorldSpace(Fx.polar(deg, 3.4, 0.4))
		return CFrame.lookAt(p, p - f.RightVector)
	end
	Fx.stream(ctx, belt, "leafOne", c.LEAF, 130, live, {
		normal = Enum.NormalId.Front,
		spread = 8,
		speed = { 3, 9 },
		life = { 0.2, 0.34 },
		size = { 1.1, 0.8 },
		rot = { 0, 360 },
		rotSpeed = { -300, 300 },
		emission = 0.1,
	})
	Fx.stream(ctx, belt, "spark", PALE, 90, live, {
		normal = Enum.NormalId.Front,
		spread = 4,
		speed = { 10, 18 },
		life = { 0.12, 0.2 },
		size = { 1.7, 0.4 },
		parallel = true,
		squash = -1.4,
	})
end

pieces.volley_arrows = function(ctx: Fx.Ctx)
	local caster = ctx.caster
	local frame, r, angle = Fx.cone(ctx)
	local n = ctx.waves
	local at = frame.Position
	Fx.stream(
		ctx,
		function(): CFrame?
			local p = SgKit.point(caster, "l")
			return if p then CFrame.lookAt(p, p + frame.LookVector) else nil
		end,
		"spark",
		PALE,
		90,
		n * STEP,
		{
			normal = Enum.NormalId.Front,
			spread = 22,
			speed = { 20, 46 },
			life = { 0.1, 0.18 },
			size = { 1.7, 0.4 },
			parallel = true,
			squash = -1.4,
		}
	)
	for i = 1, n do
		if ctx.simple and i % 2 == 0 then
			continue
		end
		SgKit.after((i - 1) * STEP, function()
			local from = SgKit.point(caster, "l") or at
			local out = frame:VectorToWorldSpace(Fx.polar(bearing(i, n, angle), 1))
			local goal = SgKit.ground(at + out * (r - 0.6))
			-- it comes in low and stands leaning back at the bow
			local sunk = goal - UP * 0.25
			local stood = CFrame.lookAt(sunk, sunk + out * 0.35 - UP)
			local put, free = arrow(if ctx.simple then 2 else 3)
			SgKit.over(FLY + STAND, function(_u: number, t: number)
				if t < FLY then
					local u = t / FLY
					local p = (from + out * LENGTH):Lerp(goal, u) + UP * 0.6 * math.sin(math.pi * u)
					put(CFrame.lookAt(p, p + (goal - from)), 0)
				else
					local s = t - FLY
					put(
						stood * CFrame.Angles(math.rad(8 * math.sin(s * 75) * math.max(0, 1 - s / 0.3)), 0, 0),
						math.clamp((s - STAND + 0.3) / 0.3, 0, 1)
					)
				end
				return nil
			end, free)
			SgKit.after(FLY, function()
				clods({ { at = goal, out = out } }, 1.3, STAND - 0.3)
			end)
		end)
	end
end

pieces.volley_scythe = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local low = CFrame.new(V(frame.Position.X, SgKit.ground(frame.Position).Y + 1.3, frame.Position.Z)) * frame.Rotation
	local seconds = ctx.waves * STEP
	local clock = 0
	local live = seconds + 0.2
	SgKit.over(live, function(_u: number, t: number)
		clock = t
		return nil
	end)
	local far = r * 0.6
	-- the point of the blade runs from the cone's left edge to its right one; the heel stays, so at the end the crescent
	-- lies across the whole angle
	local function lead(): number
		return angle / 2 - angle * math.clamp((clock + 0.05) / seconds, 0, 1)
	end
	-- a crescent: fat in the middle, sharp at both ends (two beams back to back)
	local function blade(width: number, color: Color3, emission: number, out: number, up: number)
		for _, stop in { 0, 1 } do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", color, {
				core = true,
				width = width,
				width1 = 0.05,
				seconds = live,
				hold = 0.8,
				alpha = 0,
				emission = emission,
				brightness = 1.15,
				segments = 20,
				path = {
					fn = function(u: number): Vector3?
						local to = lead()
						local deg = angle / 2 + (to - angle / 2) * u
						return low:PointToWorldSpace(Fx.polar(deg, far + out * math.sin(math.pi * u), up))
					end,
					u0 = 0.55,
					u1 = stop,
					grow = 0,
				},
			})
		end
	end
	if not ctx.simple then
		blade(3.3, MOSS, 0, 1, -0.35)
	end
	blade(2, CREAM, 0.5, 1.2, 0.2)
	-- grass flung off the whole edge
	Fx.stream(
		ctx,
		function(): CFrame?
			local deg = lead() + math.min(angle / 2 - lead(), SgKit.rng:NextNumber(0, 25))
			local p = low:PointToWorldSpace(Fx.polar(deg, far + 1, 0))
			return CFrame.lookAt(p, p + low:VectorToWorldSpace(Fx.polar(deg - 50, 1)) + UP * 0.8)
		end,
		"leafOne",
		c.LEAF,
		150,
		seconds,
		{
			normal = Enum.NormalId.Front,
			spread = 25,
			speed = { 12, 30 },
			drag = 2,
			life = { 0.4, 0.8 },
			size = { 1.6, 1.1 },
			accel = V(0, -20, 0),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.15,
		}
	)
	Fx.light(ctx, (low * CFrame.new(0, 2, -r * 0.45)).Position, c.WIND, r * 0.8, 1.2, seconds)
end

pieces.volley_mown = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local floor = SgKit.ground(frame.Position)
	local base = CFrame.new(floor) * frame.Rotation
	local seconds = ctx.waves * STEP
	local clock = 0
	SgKit.over(seconds + 0.05, function(_u: number, t: number)
		clock = t
		return nil
	end)
	local function front(lift: number): CFrame
		local deg = angle / 2 - angle * math.min(1, clock / seconds) + SgKit.rng:NextNumber(-3, 5)
		local far = r * math.sqrt(SgKit.rng:NextNumber(0.03, 0.92))
		local p = SgKit.ground(base:PointToWorldSpace(Fx.polar(deg, far))) + UP * lift
		-- laid over to the right, on and out
		return CFrame.lookAt(p, p + base:VectorToWorldSpace(Fx.polar(deg - 65, 1)) + UP * 0.7)
	end
	Fx.stream(
		ctx,
		function(): CFrame?
			return front(0.4)
		end,
		"leafOne",
		c.LEAF,
		170,
		seconds,
		{
			normal = Enum.NormalId.Front,
			spread = 22,
			speed = { 9, 24 },
			drag = 1.5,
			life = { 0.5, 1 },
			size = { 1.4, 1.1 },
			alphaSeq = ns(0, 0, 0.7, 0.1, 1, 1),
			accel = V(0, -22, 0),
			rot = { 0, 360 },
			rotSpeed = { -400, 400 },
			emission = 0.1,
		}
	)
	Fx.stream(
		ctx,
		function(): CFrame?
			return front(0.6)
		end,
		"smoke",
		PUFF,
		90,
		seconds,
		{
			normal = Enum.NormalId.Front,
			spread = 14,
			speed = { 6, 16 },
			drag = 3,
			life = { 0.35, 0.65 },
			sizeSeq = ns(0, 1, 0.4, 2.4, 1, 3.2),
			alphaSeq = ns(0, 0.3, 0.4, 0.5, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		}
	)
	-- a gust off the bow on every beat, each turned with the body, each stronger: a wedge of air driven out at the grass
	for beat = 0, 3 do
		SgKit.after(beat * seconds / 4, function()
			local deg = angle * (0.375 - 0.25 * beat)
			local out = frame:VectorToWorldSpace(Fx.polar(deg, 1))
			local from = frame.Position + UP * 0.2
			local k = 0.75 + 0.25 * beat
			local flown = 0
			SgKit.over(0.17, function(u: number)
				flown = u
				return nil
			end)
			local long = 4 + 2 * beat / 3
			local camera = workspace.CurrentCamera
			local away = if camera then (from - camera.CFrame.Position).Unit else -UP
			-- the dark wedge under the pale one is its edge
			for layer = if ctx.simple then 2 else 1, 2 do
				local edge = layer == 1
				SgKit.spike(
					function(): Vector3?
						local root = from + out * (1.6 + (r * 0.3) * (1 - (1 - flown) ^ 2))
						-- (behind it from the camera's side)
						return if edge then root - out * 0.4 + away * 0.9 else root
					end,
					out,
					if edge then long + 1 else long,
					(if edge then 2.3 else 1.4) * k,
					if edge then MOSS else PALE:Lerp(c.LEAF, 0.3 - 0.1 * beat),
					{
						seconds = 0.12,
						hold = 0.7,
						alpha = 0,
						emission = if edge then 0 else 0.5,
						brightness = 1.15,
					}
				)
			end
			Fx.spray(ctx, from + out * 2.4, "spark", PALE, 6 + beat * 4, {
				dir = out,
				spread = 14,
				speed = { 40, 66 + beat * 10 },
				drag = 3,
				life = { 0.14, 0.24 },
				size = { 1.6 + 0.35 * beat, 0.5 },
				parallel = true,
				squash = -1.5,
				emission = 0.6,
			})
		end)
	end
end

pieces.volley_fan = function(ctx: Fx.Ctx)
	local frame, r, angle = Fx.cone(ctx)
	local floor = SgKit.ground(frame.Position)
	local base = CFrame.new(floor) * frame.Rotation
	local n = ctx.waves
	local clock = 0
	SgKit.after(FLY, function()
		SgKit.over(n * STEP + 0.05, function(_u: number, t: number)
			clock = t
			return nil
		end)
		local function landed(): CFrame?
			local i = math.clamp(math.ceil(clock / STEP + 0.01), 1, n)
			local p = SgKit.ground(base:PointToWorldSpace(Fx.polar(bearing(i, n, angle), r - 0.6)))
			return CFrame.new(p + UP * 0.4)
		end
		Fx.stream(ctx, landed, "debris", EARTH, 130, n * STEP, {
			spread = 38,
			speed = { 10, 24 },
			life = { 0.4, 0.7 },
			size = { 1.6, 1 },
			accel = V(0, -48, 0),
			rot = { 0, 360 },
			emission = 0,
		})
		Fx.stream(ctx, landed, "smoke", PUFF, 80, n * STEP, {
			area = V(1.5, 0.3, 1.5),
			spread = 60,
			speed = { 3, 10 },
			drag = 3,
			life = { 0.5, 0.9 },
			sizeSeq = ns(0, 1, 0.4, 2, 1, 2.8),
			alphaSeq = ns(0, 0.2, 0.4, 0.45, 1, 1),
			rot = { 0, 360 },
			emission = 0,
		})
	end)
end

return { pieces = pieces }
