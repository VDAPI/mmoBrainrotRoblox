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

local GIRTH = 2.1 -- radius of the lattice round a body
local LOW, HIGH = -2.6, 2.2 -- its lower and upper edge, from the root
local LACE = 0.16 -- seconds a thread takes round the body
local STEP = 0.07 -- between one ally and the next
local CLOSE = 0.5 -- from the hit: the weave draws tight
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
end

pieces.wovenShields_pluck = function(ctx: Fx.Ctx)
	local yarn = yarnOf(ctx)
	local root = SgKit.root(ctx.caster)
	if not root then
		return
	end
	local at = root.Position + Fx.look(ctx) * 1.4 + UP * 0.6
	Fx.pop(ctx, at, "hitStar", yarn.pale, 4, 0.08)
	Fx.light(ctx, at, ctx.color, 13, 1.6, 0.35)
end

-- A weave round `model`: `n` threads each way, laced from below and crossing in diamonds, and (`pane`) a sheet of clear light
-- that fills its fields; it stands dimmed for `seconds`.
local function lattice(model: Model?, yarn: Yarn, n: number, pane: boolean, seconds: number, turn: number)
	local root = SgKit.root(model)
	if not root then
		return
	end
	local function at(): CFrame?
		local r = SgKit.root(model)
		return if r then CFrame.new(r.Position) else nil
	end
	local function line(share: number, way: number, wide: number): { Vector3 }
		-- (the threads of the two ways start apart, so that one of each lies on opposite sides)
		local shift = if way < 0 and n % 2 == 1 then 180 / n else 0
		local list = {}
		for k = 0, 4 do
			local u = k / 4
			local a = turn + math.rad(share * 360 + shift + way * (u - 0.5) * 165)
			local r = GIRTH * wide * (0.82 + 0.34 * math.sin(u * math.pi))
			list[k + 1] = V(math.cos(a) * r, LOW + (HIGH - LOW) * u, math.sin(a) * r)
		end
		return list
	end
	for _, way in { 1, -1 } do
		for i = 1, n do
			SgKit.shell(
				at,
				{ line((i - 1) / n, way, 1) },
				if way > 0 then yarn.pale:Lerp(yarn.body, 0.5) else yarn.body,
				{
					width = 0.27,
					seconds = seconds,
					grow = LACE,
					hold = 0.96,
					alpha = 0.25,
					brightness = 1.2,
					emission = 0.6,
				}
			)
		end
	end
	if not pane then
		return
	end
	-- two halves of a kite, widest at the waist, always turned to the camera
	local grown = 0
	SgKit.over(LACE * 1.6, function(u: number): boolean?
		grown = u
		return nil
	end)
	for _, half in { { LOW, 0, 0.5, GIRTH * 1.95 }, { 0, HIGH + 0.3, GIRTH * 1.95, 0.5 } } do
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", yarn.body, {
			core = true,
			width = half[3],
			width1 = half[4],
			seconds = seconds,
			hold = 0.96,
			alpha = 0.6,
			brightness = 1,
			emission = 0.35,
			follow = function(): (Vector3?, Vector3?)
				local f = at()
				if not f then
					return nil, nil
				end
				local function up(y: number): Vector3
					return f.Position + UP * (LOW + (y - LOW) * math.max(0.05, grown))
				end
				return up(half[1]), up(half[2])
			end,
		})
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
	-- one thread slants over the back (what his own camera sees), another over the chest
	local look = Fx.look(ctx)
	lattice(
		ctx.caster,
		yarnOf(ctx),
		if ctx.simple then 2 else 3,
		not ctx.simple,
		ctx.seconds,
		math.atan2(-look.Z, -look.X)
	)
end

pieces.wovenShields_close = function(ctx: Fx.Ctx)
	local yarn = yarnOf(ctx)
	SgKit.after(CLOSE - 0.12, function()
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
		-- ...and a wave of it runs over the ground to the drawn-in threads and past them
		SgKit.disc(g, "ring", 8, yarn.body, {
			seconds = 0.6,
			from = 0.2,
			grow = 0.75,
			fadeIn = 0.02,
			alpha = 0.1,
			hold = 0.35,
			edge = true,
		})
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
		SgKit.over(0.7, function(_u: number, t: number): boolean?
			now = t
			return nil
		end)
		-- thrown over in a high loop, then pulled straight
		SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", yarn.pale:Lerp(yarn.body, 0.3), {
			core = true,
			width = 0.3,
			seconds = 0.7,
			hold = 0.5,
			brightness = 1.3,
			emission = 0.7,
			path = {
				fn = function(u: number): Vector3?
					local a, b = start(), goal()
					if not a or not b then
						return nil
					end
					local loop = 2.6 * math.max(0, 1 - now / 0.24)
					return a.Position:Lerp(b.Position, u) + UP * loop * 4 * u * (1 - u)
				end,
				u0 = 0,
				u1 = 1,
				grow = 0.12,
			},
		})
		SgKit.after(0.1, function()
			local look = SgKit.facing(ally)
			-- (one pair only and no sheet: a full party at once would pass a phone's beams)
			lattice(ally, yarn, 1, false, math.max(0.6, ctx.seconds - STEP * n), math.atan2(-look.Z, -look.X))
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
