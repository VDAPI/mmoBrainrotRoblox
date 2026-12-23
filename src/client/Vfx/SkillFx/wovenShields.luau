--!strict
-- Woven Shields' pieces (Data/SkillFx/wovenShields). The motion: the weapon dips to the left like a needle and is drawn up
-- through the middle (0.055-0.225), at the hit (0.28) the thread is pulled taut in one long slant from the left hand to the
-- weapon's head; at 0.48 the left palm gives its end away.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local GIRTH = 2.4 -- radius of the lattice round a body
local LOW, HIGH = -2.8, 3.9 -- its lower and upper edge, from the root
local LACE = 0.2 -- seconds a thread takes round the body
local STEP = 0.07 -- between one ally and the next
local CLOSE = 0.32 -- from the hit: the weave draws tight
local PULLED = 5 -- studs the threads are drawn in from while he sews

-- The thread in the weapon's element: its colours and what it sheds.
type Yarn = { pale: Color3, body: Color3, key: string, size: number, fall: number }
local YARN: { [string]: Yarn } = {
	fire = { pale = c.SPARK, body = c.FIRE, key = "fire", size = 0.9, fall = 5 },
	ice = { pale = c.ICE_WHITE, body = c.ICE, key = "snowflake", size = 0.7, fall = -5 },
	lightning = { pale = c.STORM_WHITE, body = c.STORM_VIOLET, key = "hitStar", size = 0.9, fall = 0 },
	poison = { pale = c.VENOM, body = c.VENOM:Lerp(c.POISON_DEEP, 0.35), key = "poisonBubble", size = 0.8, fall = -4 },
	arcane = { pale = c.ARC_PALE, body = c.ARC_VIOLET, key = "glow", size = 0.7, fall = 0 },
}

local function yarnOf(ctx: Fx.Ctx): Yarn
	local el = ctx.data.el
	return (if type(el) == "string" then YARN[el] else nil) or YARN.arcane
end

pieces.wovenShields_thread = function(ctx: Fx.Ctx)
	local yarn = yarnOf(ctx)
	local hand, tip = Fx.follow(ctx, "l"), Fx.follow(ctx, "tip")
	local slack = 1
	SgKit.after(0.05, function()
		local live = ctx.seconds - 0.05
		SgKit.over(live, function(u: number): boolean?
			slack = 1 - u * u
			return nil
		end)
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", yarn.body, {
			core = true,
			width = 0.26,
			seconds = live,
			hold = 0.95,
			brightness = 1.3,
			emission = 0.7,
			path = {
				fn = function(u: number): Vector3?
					local a, b = hand(), tip()
					if not a or not b then
						return nil
					end
					return a.Position:Lerp(b.Position, u) - UP * 1.7 * slack * 4 * u * (1 - u)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0.08,
			},
		})
		-- loose threads run in from all round to the weapon's head
		local body = Fx.body(ctx)
		for i = 1, if ctx.simple then 2 else 4 do
			local a = math.rad(i * 90 - 30)
			local far = body:PointToWorldSpace(V(math.cos(a) * PULLED, -2.4, math.sin(a) * PULLED))
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", yarn.body, {
				core = true,
				width = 0.06,
				width1 = 0.26,
				seconds = live,
				hold = 0.95,
				alpha = 0.15,
				emission = 0.6,
				brightness = 1.2,
				path = {
					fn = function(u: number): Vector3?
						local to = tip()
						if not to then
							return nil
						end
						local from = far:Lerp(to.Position, 0.55 * (1 - slack))
						return from:Lerp(to.Position, u)
							+ body.RightVector * math.sin(u * math.pi * 2 + i) * 0.8 * slack
					end,
					u0 = 0,
					u1 = 1,
					grow = 0.1,
				},
			})
		end
		-- the needle's eye
		Fx.stream(ctx, tip, "glow", yarn.pale, 60, live, {
			speed = { 0, 0.4 },
			life = { 0.1, 0.18 },
			size = { 1.1, 0.2 },
			alpha = { 0.1, 1 },
			to = yarn.body,
			emission = 0.8,
		})
	end)
end

pieces.wovenShields_taut = function(ctx: Fx.Ctx)
	local yarn = yarnOf(ctx)
	local hand, tip = Fx.follow(ctx, "l"), Fx.follow(ctx, "tip")
	local now = 0
	SgKit.over(0.34, function(_u: number, t: number): boolean?
		now = t
		return nil
	end)
	SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", yarn.pale, {
		core = true,
		width = 0.34,
		seconds = 0.32,
		hold = 0.55,
		brightness = 1.4,
		emission = 0.85,
		path = {
			fn = function(u: number): Vector3?
				local a, b = hand(), tip()
				if not a or not b then
					return nil
				end
				-- the string sounds
				local shake = 0.45 * math.exp(-now * 9) * math.cos(now * 95)
				return a.Position:Lerp(b.Position, u) + UP * shake * 4 * u * (1 - u)
			end,
			u0 = 0,
			u1 = 1,
			grow = 0,
		},
	})
	local a, b = hand(), tip()
	if a and b then
		Fx.spray(ctx, CFrame.lookAt(a.Position:Lerp(b.Position, 0.5), b.Position), "spark", yarn.pale, 16, {
			area = V(0.2, 0.2, (b.Position - a.Position).Magnitude),
			speed = { 3, 8 },
			life = { 0.15, 0.3 },
			size = { 0.55, 0.1 },
			to = yarn.body,
			parallel = true,
			squash = -0.4,
		})
	end
	local root = SgKit.root(ctx.caster)
	if not root then
		return
	end
	-- a knot of the weave three studs across flashes before his chest, turned to whoever looks
	local camera = workspace.CurrentCamera
	local to = if camera then camera.CFrame.Position - root.Position else UP
	local near = V(to.X, 0, to.Z)
	near = if near.Magnitude > 0.1 then near.Unit else Fx.look(ctx)
	local mid = root.Position + UP * 0.9 + near * 1.6
	local side = near:Cross(UP)
	for _, way in { 1, -1 } do
		local half = (side * way + UP).Unit * 1.9
		SgKit.beam(mid - half, mid + half, "beamArcane", yarn.pale, {
			width = 2.3,
			wrap = 3.8,
			seconds = 0.2,
			hold = 0.5,
			alpha = 0,
			brightness = 1.4,
			emission = 0.8,
		})
	end
	Fx.pop(ctx, mid, "glow", yarn.body, 5, 0.12, { emission = 0.6, zOffset = 0 })
end

pieces.wovenShields_pluck = function(ctx: Fx.Ctx)
	local root = SgKit.root(ctx.caster)
	if not root then
		return
	end
	local at = root.Position + Fx.look(ctx) * 1.4 + UP * 0.6
	Fx.light(ctx, at, ctx.color, 13, 1.6, 0.35)
end

-- A weave round `model`: `n` threads each way, laced from below and crossing in diamonds; it stands for `seconds`.
local function lattice(model: Model?, yarn: Yarn, n: number, seconds: number, turn: number, high: number)
	local root = SgKit.root(model)
	if not root then
		return
	end
	local function at(): CFrame?
		local r = SgKit.root(model)
		return if r then CFrame.new(r.Position) else nil
	end
	for _, way in { 1, -1 } do
		for i = 1, n do
			local list = {}
			for k = 0, 4 do
				local u = k / 4
				local a = turn + math.rad((i - 1) / n * 360 + way * (u - 0.5) * 170)
				local r = GIRTH
					* ((if n > 1 then 0.6 else 0.35) + (if n > 1 then 0.45 else 0.7) * math.sin(u * math.pi))
				list[k + 1] = V(math.cos(a) * r, LOW + (high - LOW) * u, math.sin(a) * r)
			end
			SgKit.shell(at, { list }, if way > 0 then yarn.pale:Lerp(yarn.body, 0.4) else yarn.body, {
				width = 0.4,
				seconds = seconds,
				grow = LACE,
				hold = 0.96,
				alpha = 0.12,
				brightness = 1.2,
				emission = 0.55,
			})
		end
	end
end

local ROWS = { 0.06, 0.3 } -- seconds from the hit at which the lower and the upper fields fill

-- The fields between the threads fill with clear light: two panes in the outline of the weave, on the side the camera sees,
-- so that the crossing threads part them into its lozenges.
local function panes(model: Model?, yarn: Yarn, seconds: number)
	local middle = (LOW + HIGH) / 2
	for i, wait in ROWS do
		SgKit.after(wait, function()
			SgKit.beam(
				Vector3.zero,
				Vector3.zero,
				"trailSoft",
				yarn.body:Lerp(yarn.pale, if i == 1 then 0.1 else 0.45),
				{
					core = true,
					width = GIRTH * (if i == 1 then 0.65 else 1.75),
					width1 = GIRTH * (if i == 1 then 1.75 else 0.65),
					seconds = seconds - wait,
					hold = 0.96,
					alpha = 0.64,
					brightness = 1.1,
					emission = 0.35,
					path = {
						fn = function(u: number): Vector3?
							local root = SgKit.root(model)
							local camera = workspace.CurrentCamera
							if not root or not camera then
								return nil
							end
							local to = camera.CFrame.Position - root.Position
							local low = if i == 1 then LOW else middle
							return root.Position + V(to.X, 0, to.Z).Unit * 1.1 + UP * (low + (middle - LOW) * u)
						end,
						u0 = 0,
						u1 = 1,
						grow = 0.16,
					},
				}
			)
		end)
	end
end

-- Where the lattice's threads run on a body: the emitters' box round it.
local function around(model: Model?): SgKit.Follow
	return function(): CFrame?
		local root = SgKit.root(model)
		return if root then CFrame.new(root.Position - UP * 0.2) else nil
	end
end

pieces.wovenShields_lattice = function(ctx: Fx.Ctx)
	-- two threads cross on either side of him, so the weave is as wide from behind as from the front
	local look = Fx.look(ctx)
	lattice(ctx.caster, yarnOf(ctx), 2, ctx.seconds, math.atan2(-look.Z, -look.X) + math.pi / 4, HIGH)
	if not ctx.simple then
		panes(ctx.caster, yarnOf(ctx), ctx.seconds)
	end
end

pieces.wovenShields_close = function(ctx: Fx.Ctx)
	local yarn = yarnOf(ctx)
	SgKit.after(CLOSE, function()
		local root = SgKit.root(ctx.caster)
		if not root then
			return
		end
		local g = SgKit.ground(root.Position)
		-- the whole weave lights up at once...
		Fx.spray(ctx, root.Position, "glow", yarn.body, 1, {
			speed = { 0, 0 },
			life = { 0.4, 0.4 },
			sizeSeq = ns(0, 6, 0.3, 9.5, 1, 10),
			alphaSeq = ns(0, 0.5, 0.2, 0.2, 1, 1),
			colorSeq = Fx.cs(yarn.pale, yarn.body, yarn.body, 0.3),
			exact = true,
			emission = 0.55,
			locked = false,
		})
		Fx.light(ctx, root.Position + UP, ctx.color, 20, 2, 0.5)
		-- ...and its pattern is thrown on the ground round him: a braid of two threads, eight studs across
		for i = 1, 2 do
			local born = 0
			SgKit.over(0.8, function(_u: number, t: number): boolean?
				born = t
				return nil
			end)
			SgKit.beam(Vector3.zero, Vector3.zero, "beamArcane", if i == 1 then yarn.body else yarn.pale, {
				width = 2.6,
				seconds = 0.75,
				hold = 0.4,
				wrap = 6.4,
				alpha = 0,
				brightness = 1.4,
				emission = 0.6,
				path = {
					fn = function(u: number): Vector3
						local k = math.clamp(born / 0.22, 0.15, 1)
						local r = 4.4 * k * (2 - k)
						local a = (u + i) * math.pi + born * 1.2
						return g + V(math.cos(a) * r, 0.9, math.sin(a) * r)
					end,
					u0 = 0,
					u1 = 1,
					grow = 0,
				},
			})
		end
		Fx.ring(ctx, g + UP * 0.6, yarn.key, yarn.body, 16, 22, {
			life = { 0.4, 0.65 },
			sizeSeq = ns(0, yarn.size * 1.6, 0.4, yarn.size * 2, 1, 0.1),
			drag = 3,
			rot = { -30, 30 },
			emission = 0.5,
		})
		Fx.dust(ctx, CFrame.new(g + UP * 0.4), c.DUST:Lerp(yarn.body, 0.2), 14, 2, {
			shape = "cylinder",
			surface = true,
			area = V(5, 0.1, 5),
			spread = 65,
			speed = { 6, 12 },
		})
	end)
end

pieces.wovenShields_lint = function(ctx: Fx.Ctx)
	local yarn = yarnOf(ctx)
	local box = around(ctx.caster)
	SgKit.after(LACE * 0.6, function()
		local at = box()
		if not at then
			return
		end
		-- the knots draw tight
		Fx.spray(ctx, at, "hitStar", yarn.pale, 9, {
			shape = "cylinder",
			surface = true,
			area = V(GIRTH * 2, 3.6, GIRTH * 2),
			speed = { 0, 0 },
			life = { 0.12, 0.3 },
			sizeSeq = ns(0, 0.3, 0.35, 2, 1, 0.1),
			rot = { 0, 360 },
			to = yarn.body,
			emission = 0.8,
		})
		Fx.stream(ctx, box, yarn.key, yarn.body, 26, 0.5, {
			shape = "cylinder",
			surface = true,
			area = V(GIRTH * 2, 3.6, GIRTH * 2),
			speed = { 0.2, 1 },
			life = { 0.4, 0.7 },
			size = { yarn.size, yarn.size * 0.3 },
			alpha = { 0.2, 1 },
			accel = V(0, yarn.fall, 0),
			rot = { -30, 30 },
			emission = 0.5,
		})
	end)
end

-- The ally stitched before this one, by event: the pieces of one cast come in the list's order.
local before: { [any]: { model: Model, n: number } } = setmetatable({} :: any, { __mode = "k" })

pieces.wovenShields_stitch = function(ctx: Fx.Ctx)
	local ally = ctx.target
	local caster = ctx.caster
	if not ally or not caster then
		return
	end
	local yarn = yarnOf(ctx)
	local last = before[ctx.data]
	local n = if last then last.n + 1 else 1
	local from: Model = if last then last.model else caster
	before[ctx.data] = { model = ally, n = n }
	local start = SgKit.follow(from, if last then "chest" else "l")
	local goal = SgKit.follow(ally, "chest")
	SgKit.after(STEP * (n - 1), function()
		local now = 0
		SgKit.over(0.3, function(_u: number, t: number): boolean?
			now = t
			return nil
		end)
		-- thrown over in a high loop, then pulled straight
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", yarn.pale:Lerp(yarn.body, 0.3), {
			core = true,
			width = 0.3,
			seconds = 0.26,
			hold = 0.7,
			brightness = 1.3,
			emission = 0.7,
			path = {
				fn = function(u: number): Vector3?
					local a, b = start(), goal()
					if not a or not b then
						return nil
					end
					local loop = 2.6 * math.max(0, 1 - now / 0.2)
					return a.Position:Lerp(b.Position, u) + UP * loop * 4 * u * (1 - u)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0.12,
			},
		})
		SgKit.after(0.27, function()
			local look = SgKit.facing(ally)
			-- (one pair only and no panes: a full party at once would pass a phone's beams)
			lattice(ally, yarn, 1, math.max(0.6, ctx.seconds - STEP * n - 0.15), math.atan2(-look.Z, -look.X), 3)
			local at = around(ally)()
			if at then
				Fx.spray(ctx, at, "hitStar", yarn.pale, 6, {
					shape = "cylinder",
					surface = true,
					area = V(GIRTH * 2, 3.6, GIRTH * 2),
					speed = { 0, 0 },
					life = { 0.15, 0.35 },
					sizeSeq = Fx.ns(0, 0.3, 0.35, 1.3, 1, 0.1),
					rot = { 0, 360 },
					to = yarn.body,
				})
			end
		end)
	end)
end

return { pieces = pieces }
