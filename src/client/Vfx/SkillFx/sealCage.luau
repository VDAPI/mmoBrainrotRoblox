--!strict
-- Seal Cage's pieces (Data/SkillFx/sealCage). The motion: both arms swing wide open (0.065-0.205), slam shut at the hit
-- (0.34), press (0.42), and the weapon is tipped level across the gate: the bolt (0.52-0.57).

local Fx = require(script.Parent.Parent.SkillFxKit)
local SgKit = require(script.Parent.Parent.SgKit)

local c = Fx.colors
local ns = Fx.ns
local V = Vector3.new
local UP = Vector3.yAxis
local pieces: { [string]: Fx.Piece } = {}

local BARS = 7
local TALL = 7 -- studs
local HOOP = 3.6 -- height the bolt stops at
local DROP = 0.17 -- seconds from the hit to the bolt's fall...
local FALL = 0.05 -- ...which takes this long
local SINK = 0.3 -- the bars' last moment

-- The metal of the cage in the weapon's element, and what plays at the bars' feet.
type Metal = { pale: Color3, body: Color3, deep: Color3, key: string, size: number, rise: number, rot: { number } }
local METAL: { [string]: Metal } = {
	fire = {
		pale = c.SPARK,
		body = c.FIRE,
		deep = c.FIRE_DEEP,
		key = "fire",
		size = 1.7,
		rise = 5,
		rot = { -20, 20 },
	},
	ice = {
		pale = c.ICE_WHITE,
		body = c.ICE,
		deep = c.ICE_DEEP,
		key = "iceShard",
		size = 1.6,
		rise = 0.2,
		rot = { -35, 35 },
	},
	lightning = {
		pale = c.STORM_WHITE,
		body = c.STORM_VIOLET,
		deep = c.STORM_DEEP,
		key = "hitStar",
		size = 1.6,
		rise = 6,
		rot = { 0, 360 },
	},
	poison = {
		pale = c.VENOM,
		body = c.VENOM,
		deep = c.POISON_DEEP,
		key = "poisonBubble",
		size = 1.3,
		rise = 2,
		rot = { 0, 360 },
	},
	arcane = {
		pale = c.ARC_PALE,
		body = c.ARC_VIOLET,
		deep = c.ARC_DEEP,
		key = "spark",
		size = 1.2,
		rise = 5,
		rot = { 0, 0 },
	},
}

local function metalOf(ctx: Fx.Ctx): Metal
	local el = ctx.data.el
	return (if type(el) == "string" then METAL[el] else nil) or METAL.arcane
end

-- The cage's frame on the ground: -z away from the mage (the seams are before him and behind it).
local function yard(ctx: Fx.Ctx, at: Vector3?): (CFrame, number)
	local g = SgKit.ground(at or Vector3.zero)
	return CFrame.lookAt(g, g + Fx.look(ctx)), math.max(3, ctx.radius)
end

pieces.sealCage_wings = function(ctx: Fx.Ctx)
	if not ctx.aim then
		return
	end
	local m = metalOf(ctx)
	local frame, r = yard(ctx, ctx.aim)
	local open = 0
	SgKit.over(ctx.seconds, function(_u: number, t: number): boolean?
		-- wide until 0.7 of the cast, then faster and faster together
		local shut = math.clamp((t / ctx.seconds - 0.7) / 0.3, 0, 1)
		open = math.clamp(t / 0.16, 0, 1) * (1 - shut * shut)
		return nil
	end)
	local function wing(side: number, up: number): (u: number) -> Vector3?
		return function(u: number): Vector3?
			if Fx.cut(ctx) then
				return nil
			end
			-- hinged at the far seam, swung out by 30 degrees
			local a = math.pi * u
			local p = V(side * math.sin(a) * r, up, math.cos(a) * r + r)
			return (frame * CFrame.new(0, 0, -r) * CFrame.Angles(0, side * math.rad(34) * open, 0)):PointToWorldSpace(p)
		end
	end
	for _, side in { 1, -1 } do
		for _, up in { 0.35, 3.4 } do
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", if up < 1 then m.body else m.deep:Lerp(m.body, 0.4), {
				core = true,
				width = if up < 1 then 0.5 else 0.28,
				seconds = ctx.seconds,
				hold = 0.98,
				alpha = if up < 1 then 0.1 else 0.35,
				brightness = 1.2,
				emission = 0.6,
				path = { fn = wing(side, up), u0 = 0, u1 = 1, grow = 0.14 },
			})
		end
	end
	-- the wings scrape over the ground
	local n = 0
	Fx.stream(
		ctx,
		function(): CFrame?
			n += 1
			local p = wing(if n % 2 == 0 then 1 else -1, 0.4)(SgKit.rng:NextNumber(0, 0.8))
			return if p then CFrame.new(p) else nil
		end,
		"spark",
		m.pale,
		80,
		ctx.seconds - 0.03,
		{
			spread = 50,
			speed = { 2, 6 },
			life = { 0.2, 0.35 },
			size = { 0.7, 0.1 },
			to = m.body,
			accel = V(0, -16, 0),
		}
	)
end

pieces.sealCage_slam = function(ctx: Fx.Ctx)
	local m = metalOf(ctx)
	local frame, r = yard(ctx, ctx.at)
	for _, z in { r, -r } do
		local at = (frame * CFrame.new(0, 1.6, z)).Position
		Fx.pop(ctx, at, "hitStar", m.pale, 4.6, 0.09)
		Fx.light(ctx, at, ctx.color, 15, 1.9, 0.3)
	end
	Fx.dust(ctx, CFrame.new(frame.Position + UP * 0.5), c.DUST, 30, 2.6, {
		shape = "cylinder",
		surface = true,
		area = V(r * 2, 0.2, r * 2),
		spread = 50,
		speed = { 3, 8 },
	})
end

-- The bars: the ones by the two seams first.
local function footOf(r: number, i: number, of: number?): (Vector3, number)
	local a = math.rad((i - 0.5) / (of or BARS) * 360)
	return V(math.sin(a) * r, 0, math.cos(a) * r), if math.abs(math.cos(a)) > 0.6 then 0 else 0.05
end

pieces.sealCage_bars = function(ctx: Fx.Ctx)
	local m = metalOf(ctx)
	local frame, r = yard(ctx, ctx.at)
	local seconds = math.max(0.8, ctx.seconds)
	-- they sink back at the end (the last SINK seconds)
	local stand = 1
	SgKit.after(seconds - SINK, function()
		SgKit.over(SINK, function(u: number): boolean?
			stand = 1 - u * u
			return nil
		end)
	end)
	-- (low graphics: four bars and the hoop)
	local bars = if ctx.simple then 4 else BARS
	for i = 1, bars do
		local foot, wait = footOf(r, i, bars)
		SgKit.after(wait, function()
			SgKit.beam(Vector3.zero, Vector3.zero, "trailSoft", m.body, {
				core = true,
				width = 1,
				width1 = 0.4,
				seconds = seconds - wait,
				hold = 0.97,
				alpha = 0.05,
				brightness = 1.1,
				emission = 0.35,
				path = {
					fn = function(u: number): Vector3?
						return frame:PointToWorldSpace(foot + UP * TALL * u * math.max(0.02, stand))
					end,
					u0 = 0,
					u1 = 1,
					grow = 0.09,
				},
			})
			-- its dark heart: one long still image, so that the light is only the bar's edge
			SgKit.after(0.08, function()
				local life = seconds - wait - 0.08
				local up, down = 0.07 / life, 1 - SINK / life
				Fx.spray(
					ctx,
					frame:PointToWorldSpace(foot + UP * TALL * 0.47),
					"spark",
					m.deep:Lerp(c.SMOKE, 0.85),
					1,
					{
						speed = { 0, 0 },
						life = { life, life },
						sizeSeq = ns(0, 1, up, TALL * 1.05, down, TALL * 1.05, 1, 0.5),
						alphaSeq = ns(0, 0.4, up, 0, down, 0, 1, 1),
						rot = { 0, 0 },
						emission = 0,
						zOffset = 0.4,
						exact = true,
					}
				)
			end)
		end)
	end
	-- the ground torn up round each foot
	local n = 0
	Fx.stream(
		ctx,
		function(): CFrame?
			n += 1
			return CFrame.new(frame:PointToWorldSpace(footOf(r, n % BARS + 1) + UP * 0.4))
		end,
		"debris",
		c.ROCK,
		170,
		0.14,
		{
			spread = 34,
			speed = { 7, 15 },
			life = { 0.4, 0.7 },
			size = { 0.75, 0.4 },
			accel = V(0, -36, 0),
			rot = { 0, 360 },
			rotSpeed = { -260, 260 },
			emission = 0,
		}
	)
end

pieces.sealCage_bolt = function(ctx: Fx.Ctx)
	local m = metalOf(ctx)
	local frame, r = yard(ctx, ctx.at)
	local seconds = math.max(0.8, ctx.seconds)
	local g = frame.Position
	SgKit.after(DROP, function()
		local live = seconds - DROP
		local now = 0
		SgKit.over(live, function(_u: number, t: number): boolean?
			now = t
			return nil
		end)
		SgKit.standDisc(
			function(): Vector3?
				local u = math.clamp(now / FALL, 0, 1)
				local gone = math.clamp((now - live + SINK) / SINK, 0, 1)
				return g + UP * (TALL + (HOOP - TALL) * u * u) * (1 - gone * gone)
			end,
			"ring",
			r * 1.1,
			m.body,
			{
				normal = UP,
				-- (an image fades over the last part of its life: this one leaves with the bars)
				seconds = live * 1.55,
				alpha = 0.1,
				live = function(): boolean
					return now < live - 0.03
				end,
			}
		)
		-- a haze of the same light between the bars
		SgKit.after(FALL, function()
			Fx.stream(ctx, SgKit.fixedFrame(g + UP * 1.6), "smoke", m.body, 64, live - SINK - 0.5, {
				colorSeq = Fx.cs(m.body, m.body, m.deep),
				shape = "cylinder",
				surface = true,
				area = V(r * 2, 2.6, r * 2),
				spread = 5,
				speed = { 0.6, 1.6 },
				life = { 0.7, 1 },
				sizeSeq = ns(0, 3, 1, 4.6),
				alphaSeq = ns(0, 1, 0.2, 0.74, 0.7, 0.8, 1, 1),
				rot = { 0, 360 },
				emission = 0.5,
			})
		end)
		SgKit.after(FALL, function()
			-- it clangs home: the whole cage flashes shut
			Fx.pop(ctx, g + UP * HOOP, "glow", m.pale, r * 2.9, 0.14, { emission = 0.7 })
			Fx.light(ctx, g + UP * HOOP, ctx.color, r * 3, 2.6, 0.35)
			SgKit.standDisc(g + UP * HOOP, "ring", r * 1.1, m.pale, {
				normal = UP,
				seconds = 0.3,
				from = 1,
				alpha = 0,
				hold = 0.3,
			})
			Fx.spray(ctx, g + UP * HOOP, "spark", m.pale, 34, {
				shape = "cylinder",
				surface = true,
				area = V(r * 2, 0.1, r * 2),
				spread = 80,
				speed = { 5, 12 },
				life = { 0.25, 0.5 },
				size = { 0.9, 0.1 },
				to = m.body,
				parallel = true,
				squash = -0.5,
				accel = V(0, -26, 0),
			})
			local n = 0
			Fx.stream(
				ctx,
				function(): CFrame?
					n += 1
					return CFrame.new(frame:PointToWorldSpace(footOf(r, n % BARS + 1) + UP * 0.6))
				end,
				m.key,
				m.body,
				46,
				live - 0.5,
				{
					colorSeq = Fx.cs(m.pale, m.body, m.deep),
					area = V(0.8, 0.3, 0.8),
					spread = 12,
					speed = { m.rise * 0.4, m.rise },
					life = { 0.35, 0.65 },
					sizeSeq = ns(0, m.size * 0.4, 0.3, m.size, 1, m.size * 0.2),
					alphaSeq = ns(0, 0.15, 0.6, 0.4, 1, 1),
					rot = m.rot,
					emission = if m.key == "iceShard" then 0.25 else 0.55,
				}
			)
		end)
	end)
end

return { pieces = pieces }
