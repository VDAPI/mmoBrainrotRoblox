--!strict
-- Builds of Zbójecki Kanion (Data/Lands banditlands; owner 2026-12-25), read by Logic/LandGen: land-relative like its
-- terrain, pure and deterministic, on the ring lands' shared steps (Logic/LandGenRing `generate`).
--   * the settlement over the canyon: cottages in a ring round a wide green with its campfire, a well, two barns;
--   * the merchant's wrecked wagon beside the trakt (his goods, the torn tarp with his sign: moved here from the Meadows
--     with the bandits' camp, whose own model is Data/WorldModels bandit_camp);
--   * the bandits' cover, a lookout and a spiked barrier along the trakt, lanterns at the junctions, rocks on the lips.

local Areas = require("../Data/Areas")
local GroundProps = require("./MeadowsGen/GroundProps")
local GroundSpawns = require("./GroundSpawns")
local LandGenRing = require("./LandGenRing")
local LandKit = require("./LandKit")
local LandTerrain = require("./LandTerrain")
local Lands = require("../Data/Lands")
local MeadowsKit = require("./MeadowsGen/Kit")
local Palette = require("./TownGen/Palette")
local Parts = require("./TownGen/Parts")
local WorldLayout = require("../Data/WorldLayout")
local WorldKit = require("./WorldGen/Kit")

local o = WorldKit.o

local MERCHANT = { c = "#3E5A7A", m = "Fabric" } -- the merchant's colours (as Logic/MeadowsGen/Dressing)
local MERCHANT_SIGN = { c = "#C9A45C", m = "SmoothPlastic" }

-- The settlement's houses: degrees round the green (0 north, 90 east), studs from its fire, width, depth, style. The
-- south-west stays open to the road and the wagon stop's ground.
local HOUSES: { { any } } = {
	{ 8, 50, 11, 8, "cottage" },
	{ 52, 52, 12, 8.5, "cottage" },
	{ 96, 50, 14, 10, "craft" },
	{ 138, 54, 10, 8, "cottage" },
	{ 325, 56, 12, 8, "cottage" },
}

-- Lucjan's wagon on its side: planks, a wheel off, the cargo thrown out of it, his blue tarp.
local function wreck(K: LandKit.Kit, x: number, z: number, rot: number)
	local b = WorldKit.build(K.ctx, "WreckedWagon", "wagon", x, z, rot)
	local bp = b.bp
	local function gy(lx: number, lz: number): number
		return WorldKit.gy(K.ctx, b, lx, lz)
	end
	local planks = Palette.planks[2]
	local timber = MeadowsKit.timber
	bp:rbox(5, 1.4, 10, 0, 1.6, 0, 0, 0, 74, o(planks, "shell", { q = true }))
	bp:rbox(5, 3.4, 0.3, -1.2, 2.4, 4.9, 0, 0, 74, o(planks, "detail"))
	bp:rbox(5, 3.4, 0.3, -1.2, 2.4, -4.9, 0, 0, 74, o(planks, "detail"))
	for _, wz in { -3, 3 } do
		bp:add("cyl", 0.5, 3.2, 3.2, 1.8, 3.6, wz, 0, 0, 74, o(timber, "detail"))
	end
	-- a broken wheel and the shaft on the ground
	bp:rbox(0.4, 3.2, 3.2, -4, gy(-4, -6) + 0.25, -6, 0, 30, 90, o(timber, "detail"))
	bp:beam(-1, 0.3, -6, -1.5, 0.3, -12, 0.35, o(timber, "detail"))
	for i = 1, 4 do
		Parts.crate(bp, -5 + i * 1.8, gy(-5 + i * 1.8, -2 - i), -2 - i, 1.6 + (i % 2) * 0.6)
	end
	Parts.barrel(bp, -6, gy(-6, 3), 3)
	bp:rbox(2.2, 1.8, 1.8, -7.5, gy(-7.5, 5.5) + 0.9, 5.5, 0, 30, 90, o(Palette.planks[1], "detail"))
	for i = 1, 3 do
		local lx, lz = -3 - i * 1.4, 6 + (i % 2)
		bp:add(
			"ball",
			1.6,
			1.1,
			1.3,
			lx,
			gy(lx, lz) + 0.5,
			lz,
			0,
			i * 30,
			0,
			o(MeadowsKit.cloth, "detail", { col = false })
		)
	end
	for i, c in { "#7A3B2E", "#3E5A7A", "#A8843A" } do
		local lx = -9 + i * 1.5
		bp:rbox(0.9, 0.9, 3, lx, gy(lx, -6) + 0.4, -6, 0, i * 25, 0, o({ c = c, m = "Fabric" }, "detail"))
	end
	-- the torn tarp with his sign, thrown off the cargo
	local ty = gy(4.5, -2)
	bp:rbox(4.2, 0.15, 3.2, 6.5, ty + 0.25, -2, 6, 20, -4, o(MERCHANT, "detail", { col = false }))
	bp:add("cyl", 0.06, 1.2, 1.2, 6, ty + 0.42, -2, 0, 0, 90, o(MERCHANT_SIGN, "detail", { col = false }))
	table.insert(K.out, b)
	K.keep(x, z, 18)
end

local function settlement(K: LandKit.Kit, x: number, z: number)
	local green = WorldKit.build(K.ctx, "SettlementGreen", "village", x, z, 0)
	local bp = green.bp
	local function gy(lx: number, lz: number): number
		return WorldKit.gy(K.ctx, green, lx, lz)
	end
	WorldKit.campfire(bp, 0, gy(0, 0), 0, "shell")
	for k = 0, 3 do
		local a = math.rad(45 + k * 90)
		local lx, lz = math.cos(a) * 6, math.sin(a) * 6
		bp:add("cyl", 4, 1.1, 1.1, lx, gy(lx, lz) + 0.5, lz, 0, 45 - k * 90, 0, o(MeadowsKit.bark, "detail"))
	end
	K.prop(green, "prop:well", 18, 14, 1, function(b2, y)
		b2:add("cyl", 2.4, 4.4, 4.4, 18, y + 1.2, 14, 0, 0, 90, o(Palette.rubble[1], "shell", { q = true }))
		b2:box(0.4, 4.2, 0.4, 16, y + 3.3, 14, o(Palette.timber[1], "detail"))
		b2:box(0.4, 4.2, 0.4, 20, y + 3.3, 14, o(Palette.timber[1], "detail"))
		b2:box(5.2, 0.4, 2.6, 18, y + 5.5, 14, o(Palette.thatch[1], "detail"))
	end)
	for k, p in { { 24, -14 }, { 26.5, -12 }, { 25, -9.5 } } do
		K.prop(green, if k == 2 then "prop:barrel" else "prop:crate", p[1], p[2], 1, function(b2, y)
			b2:box(2, 2.2, 2, p[1], y + 1.1, p[2], o(Palette.planks[2], "shell", { q = true }))
		end)
	end
	WorldKit.lantern(bp, -8, gy(-8, -10), -10, nil, 7, "shell")
	table.insert(K.out, green)
	K.keep(x, z, 46)
	for i, h in HOUSES do
		local a = math.rad(h[1])
		local hx, hz = x + math.sin(a) * h[2], z - math.cos(a) * h[2]
		local b = K.cottage(`SettlementHouse_{i}`, hx, hz, LandKit.facing(x - hx, z - hz), h[3], h[4], h[5])
		if i % 2 == 0 then
			K.fence(b, -h[3] / 2 - 2, 6, -h[3] / 2 - 2, 13)
			K.fence(b, -h[3] / 2 - 2, 13, h[3] / 2 + 2, 13)
		end
	end
end

-- A prop of the Meadows' hunting grounds (Logic/MeadowsGen/GroundProps) at a land point, its front to `rot`.
local function groundProp(
	K: LandKit.Kit,
	name: string,
	x: number,
	z: number,
	rot: number,
	r: number,
	draw: (b: any, gy: (number, number) -> number) -> ()
)
	local b = WorldKit.build(K.ctx, name, "camp", x, z, rot)
	draw(b, function(lx: number, lz: number): number
		return WorldKit.gy(K.ctx, b, lx, lz)
	end)
	table.insert(K.out, b)
	K.keep(x, z, r)
end

local function banditlands(): LandGenRing.Gen
	return LandGenRing.generate("banditlands", {
		{ nameKey = "zone.banditlands.canyon", rect = { 250, -500, 430, 340 } },
		{ nameKey = "zone.banditlands.settlement", rect = { 470, -180, 630, -30 } },
		{ nameKey = "zone.banditlands.mire", rect = { -968, -584, -88, 260 } },
	}, function(K)
		local S = LandTerrain.data("banditlands").sites
		-- the camp's model and the ways' ground stay clear (Data/WorldModels bandit_camp)
		K.keep(S.banditCamp.x, S.banditCamp.z, 118)
		K.keep(S.wagonStop.x, S.wagonStop.z, 18)
		settlement(K, S.settlement.x, S.settlement.z)
		wreck(K, S.wagon.x, S.wagon.z, S.wagon.rot)

		-- the cover of every ambush, between its group and the trakt (as Logic/MeadowsGen/Grounds on the Meadows' roads)
		local land, origin = assert(Lands.get("banditlands")), assert(WorldLayout.offset("meadows"))
		for i, post in GroundSpawns.ambushPosts(Areas.byMap.meadows, "meadows_banditroad") do
			local x = post.x + post.dx * 5 + origin.x - land.x
			local z = post.z + post.dz * 5 + origin.z - land.z
			groundProp(K, `BanditCover_{i}`, x, z, math.deg(math.atan2(-post.dx, -post.dz)), 6, function(b, gy)
				GroundProps.cover(b, gy, (i - 1) % 2 + 1)
			end)
		end
		-- in the camp's yard: the loot by the palisade, the caged captive (their places in the model as before the move)
		groundProp(K, "BanditLoot", 166.2, -18.7, 51.4, 6, GroundProps.lootPile)
		groundProp(K, "BanditCaptive", 189.9, -16.4, 71.4, 4, GroundProps.captive)
		groundProp(K, "BanditLookout", 18, -106, 270, 6, GroundProps.lookout)
		groundProp(K, "BanditBarrier", 58, -62, 80, 6, GroundProps.spikedBarrier)

		K.sign(214, -470, "zone.banditlands.canyon")
		K.sign(92, -206, "zone.banditlands.settlement")
		K.sign(-420, 330, "zone.banditlands.mire")

		local posts = WorldKit.buildAt("RoadLanterns", "road", 0, 0, 0, 0)
		for _, p in { { 58, -200 }, { -36, 222 }, { 484, -130 } } do
			WorldKit.lantern(posts.bp, p[1], K.L.height(p[1], p[2]), p[2], nil, 6, "shell")
		end
		table.insert(K.out, posts)

		-- boulders along the canyon's lips and under the cliffs (never on its floor: it is a battlefield)
		local rocks = WorldKit.buildAt("Rocks", "rocks", 0, 0, 0, 0)
		for _, p in
			{
				{ 356, -366, 5 },
				{ 226, -330, 4 },
				{ 386, -286, 4.5 },
				{ 424, -96, 5 },
				{ 432, 24, 4 },
				{ 400, 130, 5 },
				{ 260, 130, 4 },
				{ 150, 232, 4.5 },
				{ 690, 170, 5 },
				{ 790, -210, 5 },
				{ -20, -400, 4 },
				{ -500, 410, 4 },
			}
		do
			WorldKit.rock(rocks.bp, p[1], K.L.height(p[1], p[2]) - 0.6, p[2], p[3])
			K.keep(p[1], p[2], p[3] + 2)
		end
		table.insert(K.out, rocks)
	end)
end

return table.freeze({ banditlands = banditlands })
