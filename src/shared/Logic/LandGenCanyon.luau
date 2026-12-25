--!strict
-- Builds of Zbójecki Kanion (Data/Lands banditlands; owner 2026-12-25), read by Logic/LandGen: land-relative like its
-- terrain, pure and deterministic, on the ring lands' shared steps (Logic/LandGenRing `generate`).
--   * the settlement over the canyon: cottages in a ring round a wide green with its campfire, a well, two barns;
--   * the merchant's wrecked wagon beside the trakt (his goods, the torn tarp with his sign: moved here from the Meadows
--     with the bandits' camp, whose own model is Data/WorldModels bandit_camp);
--   * Mokre Łęgi: the Old Willows (the seat's great willow, the fallen ones and the boulders round its trodden ground), lilies
--     on the ponds, the boars' wallows, the ground's scenes (Logic/LandDress);
--   * the bandits' cover, a lookout and a spiked barrier along the trakt, lanterns at the junctions, rocks on the lips.

local Areas = require("../Data/Areas")
local Flora = require("./WorldGen/Flora")
local GroundProps = require("./MeadowsGen/GroundProps")
local GroundSpawns = require("./GroundSpawns")
local LandDress = require("./LandDress")
local LandFlora = require("./LandFlora")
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

-- A willow the flood brought down: the trunk along local X from its torn root plate, two boughs, moss hanging off it.
local MOSS_BEARD = { c = "#6E7A4A", m = "Grass" }
local EARTH = { c = "#5A4A36", m = "Ground" }
local function fallenWillow(K: LandKit.Kit, name: string, x: number, z: number, rot: number, len: number)
	local b = WorldKit.build(K.ctx, name, "landmark", x, z, rot)
	local bp = b.bp
	local function gy(lx: number, lz: number): number
		return WorldKit.gy(K.ctx, b, lx, lz)
	end
	local ya, yb = gy(-len / 2, 0), gy(len / 2, 0)
	bp:beam(-len / 2, ya + 1.6, 0, len / 2, yb + 0.9, 0, 2.6, o(WorldKit.bark, "shell"))
	bp:add("cyl", 0.8, 6.5, 6.5, -len / 2 - 0.3, ya + 2.4, 0, 0, 0, 0, o(EARTH, "shell"))
	bp:beam(len * 0.1, yb + 1.6, 0.4, len * 0.34, yb + 4.6, 3.6, 0.7, o(WorldKit.bark, "detail", { col = false }))
	bp:beam(len * 0.2, yb + 1.4, -0.4, len * 0.42, yb + 3.4, -4, 0.6, o(WorldKit.bark, "detail", { col = false }))
	for k = 0, 4 do
		local lx = -len * 0.32 + k * len * 0.15
		bp:rbox(1.8, 1.6, 0.25, lx, ya + 1.7, 1.45, 0, 0, 0, o(MOSS_BEARD, "detail", { col = false }))
	end
	table.insert(K.out, b)
	K.keep(x, z, len / 2 + 2)
end

-- Mokre Łęgi's landmark and the toads' home: a level, trodden ground open west to the path. The great willow in its east,
-- two lesser ones, two fallen trunks and boulders ring it; the camp group stands in the mud of its south half, a circle
-- of 20 studs in the north is free for an Elite (Data/Lands/banditlands WET_MEADS.foe).
local WILLOWS: { { number } } = { { 60, 6, 2.3 }, { 42, 50, 1.5 }, { 46, -44, 1.6 } } -- off the middle, scale
local function oldWillows(K: LandKit.Kit, x: number, z: number)
	local b = WorldKit.build(K.ctx, "OldWillows", "landmark", x, z, 0)
	local function gy(lx: number, lz: number): number
		return WorldKit.gy(K.ctx, b, lx, lz)
	end
	for _, w in WILLOWS do
		Flora.species.mossWillow(b.bp, w[1], gy(w[1], w[2]), w[2], w[3], true, K.ctx)
	end
	for _, p in { { -36, -52, 4.5 }, { -44, -40, 3.4 }, { 20, 61, 5 }, { 62, -22, 4 }, { 61, 32, 4.6 }, { -40, 50, 4 } } do
		WorldKit.rock(b.bp, p[1], gy(p[1], p[2]) - 0.6, p[2], p[3], WorldKit.mossyStone)
	end
	table.insert(K.out, b)
	K.keep(x, z, 72)
	fallenWillow(K, "FallenWillow_1", x + 4, z - 58, 6, 26)
	fallenWillow(K, "FallenWillow_2", x - 12, z + 58, 172, 24)
	-- toadstools and the toads' stones along the ring, prey's bones by the great willow (no collision, off both circles)
	groundProp(K, "WillowToadstools_1", x + 50, z - 14, 20, 4, GroundProps.toadstools)
	groundProp(K, "WillowToadstools_2", x - 34, z + 58, 80, 4, GroundProps.toadstools)
	groundProp(K, "WillowStones", x + 34, z + 30, 40, 4, GroundProps.toadStones)
	groundProp(K, "WillowBones", x + 46, z + 18, 200, 4, GroundProps.fishBones)
	groundProp(K, "WillowReeds_1", x + 58, z - 34, 0, 4, GroundProps.reeds)
	groundProp(K, "WillowReeds_2", x + 30, z + 58, 0, 4, GroundProps.reeds)
end

-- Lily pads on the reed ponds (a kit slot each, nothing without its model; as Logic/TownGen/Shore).
local LILIES: { { number } } = {
	{ -578, 30, 1, 40 },
	{ -548, 66, 1.1, 160 },
	{ -616, 92, 0.9, 250 },
	{ -368, -440, 1, 80 },
	{ -878, -158, 1, 200 },
}
local function lilies(K: LandKit.Kit)
	for i, c in LILIES do
		local level = K.L.water(c[1], c[2])
		if level then
			local b = WorldKit.buildAt(`WetMeadsLilies_{i}`, "shore", c[1], level + 0.07, c[2], c[4])
			b.bp:beginProp("prop:lilies", 0, 0, 0, c[3], "detail")
			b.bp:endKit()
			table.insert(K.out, b)
		end
	end
end

-- 2026-12-25 (laki-wyglad): scree at the feet of the canyon's walls, outside its level floor: a boulder every 56 studs or
-- so on either side with a smaller one by it, off the roads, the brook and the groups.
local function scree(K: LandKit.Kit, gorge: any, off: LandFlora.Free)
	local T = K.L.T
	local b = WorldKit.buildAt("CanyonScree", "rocks", 0, 0, 0, 0)
	local rng = b.bp.rng
	for i = 1, #gorge - 1 do
		local p, q = gorge[i], gorge[i + 1]
		local dx, dz = q.x - p.x, q.z - p.z
		local len = math.sqrt(dx * dx + dz * dz)
		local n = math.max(1, math.floor(len / 56 + 0.5))
		for k = 0, n - 1 do
			for _, side in { -1, 1 } do
				local t = (k + rng:float(0.2, 0.8)) / n
				local half = p.half + (q.half - p.half) * t + rng:float(4, 7)
				local x, z = p.x + dx * t - dz / len * half * side, p.z + dz * t + dx / len * half * side
				local size = rng:float(3.4, 6)
				if T.roadDistance(x, z) > size + 5 and T.streamDistance(x, z) > size + 1 and off(x, z, 2) then
					WorldKit.rock(b.bp, x, K.L.height(x, z) - 0.8, z, size)
					local a = rng:float(0, math.pi * 2)
					local x2, z2 = x + math.cos(a) * size, z + math.sin(a) * size
					WorldKit.rock(b.bp, x2, K.L.height(x2, z2) - 0.4, z2, size * 0.45, nil, "detail")
				end
			end
		end
	end
	table.insert(K.out, b)
end

-- The way down into the canyon: two tall stones either side of the road and a lantern, `yaw` the road's direction.
local function gateStones(K: LandKit.Kit, name: string, x: number, z: number, dx: number, dz: number)
	local b = WorldKit.buildAt(name, "rocks", 0, 0, 0, 0)
	local len = math.sqrt(dx * dx + dz * dz)
	for _, side in { -1, 1 } do
		local px, pz = x - dz / len * 12.5 * side, z + dx / len * 12.5 * side
		WorldKit.rock(b.bp, px, K.L.height(px, pz) - 0.6, pz, 6.2)
		K.keep(px, pz, 9)
	end
	local lx, lz = x - dz / len * 8 + dx / len * 6, z + dx / len * 8 + dz / len * 6
	WorldKit.lantern(b.bp, lx, K.L.height(lx, lz), lz, nil, 6, "shell")
	table.insert(K.out, b)
end

-- The bandits' watch on the canyon's western lip, before their camp: seen against the sky from the settlement's road.
local BANNER = { c = "#7A2A22", m = "Fabric" }
local function watch(K: LandKit.Kit, i: number, x: number, z: number)
	groundProp(K, `BanditWatch_{i}`, x, z, 270, 7, function(b, gy)
		GroundProps.lookout(b, gy)
		local y = gy(-3.4, 0)
		b.bp:box(0.5, 17, 0.5, -3.4, y + 8, 0, o(WorldKit.timber, "detail", { col = false }))
		b.bp:box(0.2, 6.5, 3.4, -3.4, y + 12.6, 1.9, o(BANNER, "detail", { col = false }))
	end)
end

local function banditlands(): LandGenRing.Gen
	return LandGenRing.generate("banditlands", {
		{ nameKey = "zone.banditlands.canyon", rect = { 250, -500, 430, 340 } },
		{ nameKey = "zone.banditlands.settlement", rect = { 470, -180, 630, -30 } },
		{ nameKey = "zone.banditlands.wetmeads", rect = { -996, -584, -62, 420 } },
	}, function(K)
		local data = LandTerrain.data("banditlands")
		local S = data.sites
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

		watch(K, 1, 303, -68)
		watch(K, 2, 297, 44)
		gateStones(K, "CanyonGate_east", 446, -161, 60, 21)
		gateStones(K, "CanyonGate_west", 180, -211, 70, -5)
		scree(K, data.shape.gorges[1].pts, assert(LandFlora.keepOff("banditlands")))

		K.sign(214, -470, "zone.banditlands.canyon")
		K.sign(92, -206, "zone.banditlands.settlement")

		-- Mokre Łęgi
		oldWillows(K, S.oldWillows.x, S.oldWillows.z)
		for i, w in data.shape.basins do
			groundProp(K, `Wallow_{i}`, w.x + w.rx, w.z, 90, math.max(w.rx, w.rz), GroundProps.rooting)
			K.keep(w.x, w.z, math.max(w.rx, w.rz) + 2)
		end
		lilies(K)
		K.sign(-440, 306, "zone.banditlands.wetmeads")
		K.sign(-800, 204, "zone.banditlands.wetmeads")

		local posts = WorldKit.buildAt("RoadLanterns", "road", 0, 0, 0, 0)
		for _, p in { { 58, -200 }, { -36, 222 }, { 484, -130 }, { -448, 316 }, { -790, 230 } } do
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
		LandDress.all(K, data.areas)
	end)
end

return table.freeze({ banditlands = banditlands })
