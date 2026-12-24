--!strict
-- Misty Crossroads (30–36, fast EXP) (S45): a bowl full of mist around the junction.
--   * the wayside shrine (the landmark and lure): a mossy figure under a little roof, a lit lantern, candles; a
--     violet rag and a carved sign of the cult on it,
--   * the crooked signpost of many arms at the junction (R12: the gallows gone with its site: the misty crossroads'
--     model, Data/WorldModels misty_crossroads, stands for the shrine and the signpost),
--   * serpent sheds in the reeds by the Black Stream,
--   * 2026-12-24: the cult's yard behind the misty crossroads' stone ring, the seat of the ground's monsters (Data/
--     WorldModels misty_crossroads camp): leaning rune stones round its plaza and round the Elite's circle, two banners
--     at its way in from the main road, an altar, tents and a ritual ring at its edge. Pure.

local Env = require("./Env")
local Homes = require("./Homes")
local Kit = require("../WorldGen/Kit")
local Rng = require("../Rng")

local o = Kit.o

local Crossroads = {}

type Build = Kit.Build

local function shrine(env: Env.Env, out: { Build })
	local b = Env.atSite(env, "wayShrine", "shrine", 10)
	local bp = b.bp
	bp:box(3.6, 3, 3, 0, 1, 0, o(Kit.mossyStone, "shell", { q = true }))
	bp:box(0.5, 4, 0.5, -1.6, 4.4, 1.3, o(Kit.darkBark, "detail", { col = false }))
	bp:box(0.5, 4, 0.5, 1.6, 4.4, 1.3, o(Kit.darkBark, "detail", { col = false }))
	for _, side in { -1, 1 } do
		bp:rbox(
			2.6,
			0.3,
			4,
			side * 1.1,
			6.9,
			0.2,
			0,
			0,
			side * -34,
			o({ c = "#3A3632", m = "WoodPlanks" }, "shell", { q = false })
		)
	end
	-- the mossy figure with its hands folded
	bp:box(1.2, 2.2, 0.9, 0, 3.6, 0.4, o(Kit.mossyStone, "detail", { col = false }))
	bp:add("ball", 1, 1.1, 1, 0, 5.1, 0.4, 0, 0, 0, o(Kit.mossyStone, "detail", { col = false }))
	bp:box(1.4, 0.4, 1, 0, 2.6, 0.3, o(Kit.moss, "fine"))
	Kit.lantern(bp, 2.4, 0, -1.6, nil, 4.5, "detail")
	Kit.candle(bp, -0.8, 2.5, -1.2, 0.6)
	Kit.candle(bp, 0.6, 2.5, -1.3, 0.9)
	bp:box(0.1, 1.4, 1, -1.85, 5.2, 1.3, o(Kit.violet, "fine", { tag = "flag" }))
	bp:box(0.7, 0.7, 0.05, 0, 1.6, -1.53, o({ c = "#7A4AA0", m = "SmoothPlastic" }, "fine"))
	table.insert(out, b)
end

local function signpost(env: Env.Env, out: { Build })
	local ctx = env.ctx
	local x, z = 372, -24
	Env.clear(env, x, z, 4)
	local b = Kit.build(ctx, "CrookedSign", "signs", x, z, 0)
	local bp = b.bp
	bp:rbox(0.8, 9, 0.8, 0, 4.2, 0, 4, 0, -3, o(Kit.darkBark, "shell", { q = false }))
	for i, a in { 0, 70, 150, 215, 290 } do
		bp:push(0, 5.6 + i * 0.7, 0, 0, a, bp.rng:float(-12, 12))
		bp:box(4, 0.8, 0.2, 2, 0, 0, o(Kit.greyPlanks, "detail", { col = false }))
		bp:add("wedge", 0.2, 0.8, 0.8, 4.3, 0, 0, 0, 90, 0, o(Kit.greyPlanks, "fine"))
		bp:pop()
	end
	bp:box(0.1, 1.6, 1, 0.45, 7.6, 0, o(Kit.violet, "fine", { tag = "flag" }))
	table.insert(out, b)
end

-- Serpent sheds in the reeds on the stream banks near the crossroads.
local SHEDS = { { 452, -152 }, { 312, -122 }, { 240, -78 }, { 214, -6 } }

local function sheds(env: Env.Env, out: { Build })
	local ctx = env.ctx
	for i, p in SHEDS do
		local b = Kit.build(ctx, `SerpentShed_{i}`, "traces", p[1], p[2] + 10, i * 60)
		local bp = b.bp
		for k = 0, 4 do
			bp:rbox(
				1.4,
				0.15,
				0.7,
				k * 1.2,
				Kit.gy(ctx, b, k * 1.2, math.sin(k) * 0.6) + 0.12,
				math.sin(k) * 0.6,
				0,
				k * 25,
				0,
				{
					c = "#CFC8A8",
					m = "SmoothPlastic",
					lod = "fine",
					col = false,
					t = 0.3,
				}
			)
		end
		table.insert(out, b)
	end
end

-- The yard's stones { x, z, height } and scenes { Homes kind, x, z, rot }: all outside the camp's plaza (472, -64, r 26) and
-- the Elite's circle (444, -106, r 19).
local STONES = {
	{ 500, -47, 7 },
	{ 504, -56, 9 },
	{ 503, -79, 10 },
	{ 495, -87, 8 },
	{ 484, -93, 6.5 },
	{ 466, -114, 6 },
	{ 457, -125, 8 },
	{ 445, -128.5, 10 },
	{ 433, -126, 8.5 },
	{ 423.5, -116, 7 },
	{ 421, -104, 9 },
}
local SCENES: { { any } } = {
	{ "bannerPole", 461, -34, 0 },
	{ "bannerPole", 494, -35, 0 },
	{ "cultAltar", 506, -68, 90 },
	{ "cultTent", 511, -45, 70 },
	{ "cultTent", 507, -96, 130 },
	{ "ritualRing", 484, -108, 0 },
	{ "serpentNest", 430, -83, 0 },
	{ "ghostLight", 437, -47, 0 },
}

local function runeStone(
	env: Env.Env,
	out: { Build },
	i: number,
	x: number,
	z: number,
	h: number,
	cx: number,
	cz: number
)
	Env.clear(env, x, z, 3)
	-- its rune face (local -Z) towards the middle of its circle
	local rot = math.deg(math.atan2(x - cx, z - cz))
	local b = Kit.build(env.ctx, `CultStone_{i}`, "traces", x, z, rot)
	local bp = b.bp
	local lean, tilt = bp.rng:float(-7, 3), bp.rng:float(-5, 5)
	local gy = Kit.gy(env.ctx, b, 0, 0)
	bp:push(0, gy - 1, 0, lean, 0, tilt)
	bp:box(3, h, 1.7, 0, h / 2, 0, o(Kit.darkStone, "shell", { q = false }))
	bp:rbox(2.3, 1.6, 1.5, 0.2, h + 0.3, 0, 0, 0, 14, o(Kit.darkStone, "detail", { col = false }))
	bp:box(2.8, 0.5, 1.9, -0.1, h - 0.3, 0.1, o(Kit.moss, "fine"))
	-- the rune: a staff and two arms
	local rune: any = { c = Kit.VIOLET, m = "Neon", lod = "fine", col = false, jitter = 0 }
	bp:box(0.22, h * 0.4, 0.08, 0, h * 0.55, -0.88, rune)
	bp:rbox(0.2, 1.3, 0.08, 0.42, h * 0.62, -0.88, 0, 0, -42, rune)
	bp:rbox(0.2, 1.3, 0.08, -0.42, h * 0.48, -0.88, 0, 0, -42, rune)
	bp:pop()
	Kit.rock(bp, 1.7, Kit.gy(env.ctx, b, 1.7, 0.4) - 0.2, 0.4, 1.3, Kit.mossyStone, "detail")
	table.insert(out, b)
end

local function yard(env: Env.Env, out: { Build })
	local ctx = env.ctx
	for i, s in STONES do
		local elite = i > 5
		runeStone(env, out, i, s[1], s[2], s[3], if elite then 444 else 472, if elite then -106 else -64)
	end
	for i, s in SCENES do
		local kind = s[1]
		local b = Kit.build(ctx, `CultYard_{i}_{kind}`, "traces", s[2], s[3], s[4])
		Homes.KINDS[kind](b.bp, function(lx: number, lz: number): number
			return Kit.gy(ctx, b, lx, lz)
		end, Rng.new(Rng.seedOf(b.name)))
		Env.clear(env, s[2], s[3], Homes.RADIUS[kind])
		table.insert(out, b)
	end
end

function Crossroads.all(env: Env.Env, out: { Build })
	shrine(env, out)
	signpost(env, out)
	sheds(env, out)
	yard(env, out)
	-- the fog stands in the bowl around the junction and over the stream (R12: its first source on the junction)
	for _, p in { { 364, -30, 60 }, { 230, -60, 40 }, { 420, -170, 40 }, { 300, -200, 40 }, { 466, -78, 40 } } do
		Kit.life(env.ctx, "mist", p[1], env.T.height(p[1], p[2]), p[2], p[3])
	end
	for _, p in { { 380, -128 }, { 280, -90 } } do
		Kit.life(env.ctx, "wisp", p[1], env.T.height(p[1], p[2]) + 2, p[2], 14)
	end
end

return Crossroads
