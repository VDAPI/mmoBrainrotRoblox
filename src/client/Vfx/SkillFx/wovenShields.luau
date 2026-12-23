--!strict
-- Woven Shields' pieces (Data/SkillFx/wovenShields). The motion: the weapon dips to the left like a needle and is drawn up
-- through the middle (0.055-0.225), at the hit (0.28) the thread is pulled taut in one long slant from the left hand to the
-- weapon's head; at 0.48 the left palm gives its end away.

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local GIRTH = 2.1 -- radius of the lattice round a body
local LOW, HIGH = -2.6, 2.2 -- its lower and upper edge, from the root
local LACE = 0.16 -- seconds a thread takes round the body
local STEP = 0.07 -- between one ally and the next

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
	Fx.pop(ctx, at, "hitStar", yarn.pale, 2.8, 0.08)
	Fx.light(ctx, at, ctx.color, 13, 1.6, 0.35)
end

-- A lattice round `model`: `n` threads each way, laced from below, crossing in diamonds; the pair on opposite sides stays
-- `seconds`,
-- the rest let go once it has been seen.
local function lattice(model: Model?, yarn: Yarn, n: number, seconds: number, simple: boolean, turn: number)
	local root = SgKit.root(model)
	if not root then
		return
	end
	local function at(): CFrame?
		local r = SgKit.root(model)
		return if r then CFrame.new(r.Position) else nil
	end
	for i = 1, n do
		for _, way in { 1, -1 } do
			-- (the threads of the two ways start apart, so that one of each lies on opposite sides)
			local shift = if way < 0 and n % 2 == 1 then 180 / n else 0
			local list = {}
			for k = 0, 4 do
				local u = k / 4
				local a = turn + math.rad((i - 1) / n * 360 + shift + way * (u - 0.5) * 165)
				local r = GIRTH * (0.86 + 0.24 * math.sin(u * math.pi))
				list[k + 1] = V(math.cos(a) * r, LOW + (HIGH - LOW) * u, math.sin(a) * r)
			end
			local stays = i == (if way > 0 then 1 else (n + 2) // 2)
			SgKit.shell(at, { list }, if way > 0 then yarn.pale:Lerp(yarn.body, 0.45) else yarn.body, {
				width = if stays then 0.3 else 0.22,
				seconds = if stays then seconds else math.min(seconds, 1.1),
				grow = LACE,
				hold = if stays then 0.9 else 0.6,
				alpha = 0.08,
				brightness = 1.25,
				emission = 0.65,
			})
			if simple and not stays then
				break
			end
		end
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
	-- one lasting thread slants over the back (what his own camera sees), the other over the chest
	local look = Fx.look(ctx)
	lattice(ctx.caster, yarnOf(ctx), 3, ctx.seconds, ctx.simple, math.atan2(-look.Z, -look.X))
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
			sizeSeq = Fx.ns(0, 0.3, 0.35, 1.3, 1, 0.1),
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
			-- (one pair only: a full party at once would pass a phone's beams)
			lattice(ally, yarn, 1, math.max(0.6, ctx.seconds - STEP * n), ctx.simple, math.atan2(-look.Z, -look.X))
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
