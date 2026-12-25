--!strict
-- Builds of Szronowa Dzicz (Data/Lands rimewilds; owner 2026-12-25: the larger Frost Peaks), read by Logic/LandGen:
-- land-relative like its terrain, pure and deterministic, on the ring lands' shared steps (Logic/LandGenRing `generate`),
-- its places and scenes drawn by the Frost Peaks' own modules (Logic/FrostpeakGen through Env.land).
--   * the hunters' camp on the main road: hide tents and two log houses round a fire, racks of pelts, sledges, warm
--     lanterns; level ground kept for a wagon stop;
--   * Zbocza Yeti: their burrows, the throwing boulders, the avalanche cone, Eskil's camp (the home is Data/WorldModels
--     yeti_caves);
--   * Skały Harpii: the Queen's nest and the climbers' camp under it, nests on the needles, the frozen fall in the ravine
--     (the home is Data/WorldModels harpy_rocks);
--   * Lodowa Warownia (its walls are Data/WorldModels ice_hold_*): frozen knights, the order's banners and blue braziers
--     along the way up.

local Env = require("./FrostpeakGen/Env")
local Harpy = require("./FrostpeakGen/Harpy")
local Homes = require("./FrostpeakGen/Homes")
local Lake = require("./FrostpeakGen/Lake")
local LandGenRing = require("./LandGenRing")
local LandKit = require("./LandKit")
local LandNodes = require("./LandNodes")
local LandTerrain = require("./LandTerrain")
local Props = require("./FrostpeakGen/Props")
local SideCamps = require("./FrostpeakGen/SideCamps")
local Slopes = require("./FrostpeakGen/Slopes")
local WorldKit = require("./WorldGen/Kit")
local WorldModels = require("./WorldModels")

local o = WorldKit.o

-- The camp's shelters: degrees round the fire (0 north, 90 east), studs from it, size; `log` a house of logs. The south
-- stays open to the road.
local SHELTERS: { { deg: number, r: number, s: number, log: boolean? } } = {
	{ deg = 262, r = 50, s = 1.5 },
	{ deg = 300, r = 46, s = 1.3 },
	{ deg = 336, r = 56, s = 1, log = true },
	{ deg = 14, r = 48, s = 1.5 },
	{ deg = 52, r = 56, s = 1, log = true },
	{ deg = 94, r = 48, s = 1.4 },
}

-- The burrows' points, each at the foot of a bench's step.
local BURROWS: { { number } } = { { 300, -400 }, { -60, -366 }, { 190, -616 }, { 440, -204 } }

-- A house of logs under a heavy roof of snow, its door to the front (local -Z).
local function logHouse(K: LandKit.Kit, name: string, x: number, z: number, rot: number)
	local b = WorldKit.build(K.ctx, name, "home", x, z, rot)
	local bp = b.bp
	local y = WorldKit.gy(K.ctx, b, 0, 0)
	for k = 0, 5 do
		local ly = y + 0.5 + k * 1.2
		local wall = o(if k % 2 == 0 then Props.oldWood else Props.frozenWood, "shell", { q = false })
		bp:add("cyl", 16, 1.3, 1.3, 0, ly, 5, 0, 0, 0, wall)
		for _, side in { -1, 1 } do
			bp:add("cyl", 5.6, 1.3, 1.3, side * 5.2, ly, -5, 0, 0, 0, wall)
			bp:add("cyl", 11.4, 1.3, 1.3, side * 7.4, ly + 0.5, 0, 0, 90, 0, wall)
		end
	end
	bp:box(16, 1.3, 1.3, 0, y + 6.6, -5, o(Props.oldWood, "shell", { q = false }))
	bp:box(4.8, 5.8, 0.4, 0, y + 2.9, -4.6, o(WorldKit.dark, "detail", { col = false }))
	for _, side in { -1, 1 } do
		bp:rbox(19, 0.8, 8.6, 0, y + 9, side * 3.6, side * 32, 0, 0, o(Props.frozenWood, "shell", { q = false }))
		bp:rbox(19.6, 1, 8.8, 0, y + 9.8, side * 3.7, side * 32, 0, 0, o(Props.snow, "shell", { q = false }))
		bp:rbox(14, 4.4, 0.6, side * 7.4, y + 8.6, 0, 0, 90, 0, o(Props.oldWood, "detail", { col = false }))
	end
	bp:box(2.2, 6, 2.2, 5, y + 11, 2.4, o(Props.darkStone, "shell", { q = false }))
	bp:light(0, y + 4, -7, "#FFC46E", 14, 0.8, "lamp")
	WorldKit.lifeAt(K.ctx, b, "smoke", 5, 14, 2.4)
	table.insert(K.out, b)
	K.keep(x, z, 15)
end

local function camp(K: LandKit.Kit, x: number, z: number)
	local green = WorldKit.build(K.ctx, "HuntersFire", "village", x, z, 0)
	local bp = green.bp
	local function gy(lx: number, lz: number): number
		return WorldKit.gy(K.ctx, green, lx, lz)
	end
	WorldKit.campfire(bp, 0, gy(0, 0), 0, "shell")
	for k = 0, 3 do
		local a = math.rad(45 + k * 90)
		local lx, lz = math.cos(a) * 7, math.sin(a) * 7
		bp:add("cyl", 5, 1.3, 1.3, lx, gy(lx, lz) + 0.6, lz, 0, 45 - k * 90, 0, o(Props.oldWood, "detail"))
	end
	-- racks of pelts
	for i, p in { { -26, 10, 20 }, { -30, -2, 70 }, { 24, 14, -30 } } do
		bp:push(p[1], gy(p[1], p[2]), p[2], 0, p[3], 0)
		for _, side in { -1, 1 } do
			bp:box(0.5, 5.4, 0.5, side * 3.4, 2.4, 0, o(Props.oldWood, "detail", { col = false }))
		end
		bp:box(7.6, 0.4, 0.4, 0, 4.9, 0, o(Props.oldWood, "detail", { col = false }))
		for k = -1, 1 do
			local fur = if (i + k) % 3 == 0
				then Props.wolfFur
				elseif (i + k) % 3 == 1 then Props.hide
				else Props.paleHide
			bp:rbox(1.9, 3.2, 0.2, k * 2.2, 3.2, 0.1, 4, 0, 0, o(fur, "detail", { col = false }))
		end
		bp:pop()
	end
	-- two sledges and crates under a hide
	for _, p in { { 40, 26, 30 }, { -44, 28, 80 } } do
		bp:push(p[1], gy(p[1], p[2]), p[2], 0, p[3], 0)
		for _, side in { -1, 1 } do
			bp:box(0.4, 0.5, 9, side * 1.6, 0.3, 0, o(Props.oldWood, "detail", { col = false }))
		end
		bp:box(3.8, 0.4, 7.4, 0, 0.9, 0, o(Props.frozenWood, "shell", { q = false }))
		bp:box(2.8, 1.6, 3, 0, 1.9, 1.4, o(Props.oldWood, "detail"))
		bp:rbox(3.2, 0.4, 3.4, 0, 2.8, 1.4, 0, 0, 5, o(Props.hide, "detail", { col = false }))
		bp:pop()
	end
	for _, p in { { -12, -14 }, { 14, 16 }, { 30, -20 } } do
		WorldKit.lantern(bp, p[1], gy(p[1], p[2]), p[2], nil, 7, "shell")
	end
	table.insert(K.out, green)
	K.keep(x, z, 46)
	for i, h in SHELTERS do
		local a = math.rad(h.deg)
		local hx, hz = x + math.sin(a) * h.r, z - math.cos(a) * h.r
		local rot = LandKit.facing(x - hx, z - hz)
		if h.log then
			logHouse(K, `HunterHouse_{i}`, hx, hz, rot)
		else
			local b = WorldKit.build(K.ctx, `HunterTent_{i}`, "camp", hx, hz, rot)
			Props.hideTent(b.bp, 0, WorldKit.gy(K.ctx, b, 0, 0), 0, h.s, 0, i % 2 == 0)
			b.bp:add("ball", 5 * h.s, 1, 5, 0, 0.3, 0, 0, 0, 0, o(Props.paleHide, "detail", { col = false }))
			table.insert(K.out, b)
			K.keep(hx, hz, 11)
		end
	end
end

-- The way up to the hold: the order's banners and frozen knights in pairs, blue braziers at its head.
local function approach(K: LandKit.Kit, road: { number })
	local L = K.L
	-- the road's middle at x (it runs west)
	local function mid(x: number): number
		for i = 1, #road - 3, 2 do
			if road[i] >= x and road[i + 2] <= x then
				local t = (road[i] - x) / math.max(1, road[i] - road[i + 2])
				return road[i + 1] + (road[i + 3] - road[i + 1]) * t
			end
		end
		return road[#road]
	end
	for i, x in { -92, -130, -164 } do
		local z = mid(x)
		for s, side in { -1, 1 } do
			local b = WorldKit.build(
				K.ctx,
				`HoldGuard_{i * 2 - 2 + s}`,
				"landmark",
				x,
				z + side * 17,
				if side < 0 then 180 else 0
			)
			local bp = b.bp
			local y = WorldKit.gy(K.ctx, b, 0, 0)
			bp:box(4.4, 1.6, 4.4, 0, y + 0.5, 0, o(Props.paleStone, "shell", { q = true }))
			if i == 3 then
				Props.brazier(bp, 0, y + 1.3, 0, Props.ICEFIRE, "shell")
			else
				-- a knight on his plinth under a crust of ice, his spear at his side
				bp:box(1.9, 2.6, 1.3, 0, y + 2.6, 0, o(Props.frostStone, "shell", { q = false }))
				bp:box(2.4, 2.6, 1.6, 0, y + 5.1, 0, o(Props.frostStone, "shell", { q = false }))
				bp:box(1.4, 1.5, 1.4, 0, y + 7.2, 0, o(Props.paleStone, "shell", { q = false }))
				bp:box(1, 0.25, 0.1, 0, y + 7.3, -0.75, {
					c = Props.EYES,
					m = "Neon",
					lod = "detail",
					col = false,
					tag = "glow",
					jitter = 0,
				})
				bp:box(0.35, 8, 0.35, 1.7, y + 5.2, -0.4, o(Props.iron, "detail", { col = false }))
				Props.snowCap(bp, 0, y + 8, 0, 2.6, 2.2)
				Props.icicles(bp, 0, y + 4, -0.9, 2.6, 4, 1)
			end
			table.insert(K.out, b)
			K.keep(x, z + side * 17, 5)
		end
	end
	for i, x in { -110, -188 } do
		for s, side in { -1, 1 } do
			local bz = mid(x) + side * 18
			local b = WorldKit.build(K.ctx, `HoldBanner_{i * 2 - 2 + s}`, "camp", x, bz, 90)
			local y = WorldKit.gy(K.ctx, b, 0, 0)
			b.bp:box(0.5, 11, 0.5, 0, y + 5.2, 0, o(Props.frozenWood, "shell", { q = false }))
			b.bp:box(4.4, 0.4, 0.4, 0, y + 10, 0, o(Props.frozenWood, "detail", { col = false }))
			b.bp:rbox(3.8, 6.4, 0.2, 0, y + 6.7, 0.2, 3, 0, 0, o(Props.orderDark, "detail", { col = false }))
			b.bp:rbox(1.4, 1.4, 0.24, 0, y + 7.2, 0.2, 3, 0, 45, o(Props.orderPale, "detail", { col = false }))
			table.insert(K.out, b)
			K.keep(x, bz, 4)
		end
	end
	-- blocks of ice fallen beside the road
	local ice = WorldKit.buildAt("HoldIce", "ice", 0, 0, 0, 0)
	for i, p in { { 6, -30, 4 }, { -150, 32, 5 }, { -130, -34, 6 }, { -184, 34, 5 }, { -196, -34, 3.5 } } do
		local x, bz = p[1], mid(p[1]) + p[2]
		ice.bp:rbox(
			p[3],
			p[3] * 1.4,
			p[3],
			x,
			L.height(x, bz) + p[3] * 0.4,
			bz,
			8,
			i * 37,
			12,
			o(Props.glacier, "shell", { q = false })
		)
		K.keep(x, bz, p[3] + 1)
	end
	table.insert(K.out, ice)
end

local function rimewilds(): LandGenRing.Gen
	return LandGenRing.generate("rimewilds", {
		{ nameKey = "zone.rimewilds.camp", rect = { 220, -130, 480, 100 } },
		{ nameKey = "area.frostpeak_slopes", rect = { -560, -930, 640, -212 } },
		{ nameKey = "area.frostpeak_harpyrocks", rect = { -600, 124, 640, 900 } },
		{ nameKey = "area.frostpeak_icehold", rect = { -650, -212, -106, 78 } },
	}, function(K)
		local data = LandTerrain.data("rimewilds")
		local S = data.sites
		local L = K.L
		-- what the models and the data hold: their clearings, the places seen from their way in, the wagon's ground
		local models = WorldModels.landClearings("rimewilds")
		for _, list in { models, WorldModels.landViews("rimewilds") } do
			for _, c in list do
				K.keep(c[1], c[2], c[3])
			end
		end
		K.keep(S.peakWagon.x, S.peakWagon.z, 26)
		K.keep(S.tarn.x, S.tarn.z, 66)
		for _, r in data.shape.respawns do
			K.keep(r.x, r.z, 10)
		end
		local spots: { [string]: { x: number, z: number } } = data.areas.npcSpots
		for _, spot in spots do
			K.keep(spot.x, spot.z, 8)
		end
		for _, a in data.areas.questAnchors do
			K.keep(a.x, a.z, 5)
		end
		for _, n in LandNodes.onLand("rimewilds") do
			K.keep(n.x, n.z, 5)
		end
		-- the hold's whole level (its models' room)
		for lx = -190, 180, 46 do
			for lz = -120, 120, 48 do
				K.keep(S.iceHold.x + lx, S.iceHold.z + lz, 34)
			end
		end

		camp(K, S.peakHunters.x, S.peakHunters.z)
		approach(K, data.areas.roads[1].points)

		-- warm lanterns along the main road and where the ways part, snow poles up the benches and over the highlands
		local posts = WorldKit.buildAt("RoadLanterns", "road", 0, 0, 0, 0)
		for _, p in
			{
				{ 660, 18 },
				{ 566, 6 },
				{ 482, 34 },
				{ 400, 8 },
				{ 270, 22 },
				{ 180, -6 },
				{ 96, -66 },
				{ 0, -78 },
				{ 158, -130 },
				{ 548, 60 },
				{ -96, -88 },
			}
		do
			WorldKit.lantern(posts.bp, p[1], L.height(p[1], p[2]), p[2], nil, 7, "shell")
			K.keep(p[1], p[2], 3)
		end
		table.insert(K.out, posts)
		local poles = WorldKit.buildAt("SnowPoles", "poles", 0, 0, 0, 0)
		for ri, road in data.areas.roads do
			if ri == 1 then
				continue
			end
			local p = road.points
			for i = 3, #p - 3, 2 do
				local dx, dz = p[i + 2] - p[i - 2], p[i + 3] - p[i - 1]
				local len = math.max(1, math.sqrt(dx * dx + dz * dz))
				local side = if i % 4 == 1 then 1 else -1
				local x = p[i] - dz / len * side * (road.width / 2 + 2.5)
				local z = p[i + 1] + dx / len * side * (road.width / 2 + 2.5)
				if L.T.roadDistance(x, z) > 1.5 then
					local y = L.height(x, z)
					poles.bp:box(0.4, 5.4, 0.4, x, y + 2.3, z, o(Props.oldWood, "detail", { col = false }))
					poles.bp:box(
						0.5,
						1,
						0.5,
						x,
						y + 4.8,
						z,
						o({ c = "#B23A2A", m = "SmoothPlastic" }, "detail", { col = false })
					)
				end
			end
		end
		table.insert(K.out, poles)

		-- the Frost Peaks' modules on this ground
		local env = Env.land(L, K.ctx, K.clear, models)
		local before = #env.clearings
		Slopes.all(env, K.out, BURROWS)
		Harpy.rocks(env, K.out)
		Lake.falls(env, K.out)
		SideCamps.all(env, K.out)

		-- boulders: grey ones on the benches and the highlands, blocks of ice in the ravine and by the glacier
		for _, set in
			{
				{
					name = "FrostRocks",
					ice = false,
					pts = {
						{ 560, -60, 5 },
						{ 600, -300, 6 },
						{ 350, -250, 5 },
						{ 230, -250, 5.5 },
						{ 40, -200, 5 },
						{ -40, -260, 5 },
						{ 280, -420, 6 },
						{ 170, -520, 5.5 },
						{ 420, -540, 6 },
						{ 500, -620, 6 },
						{ -20, -430, 5 },
						{ -270, -400, 6 },
						{ -470, -520, 6 },
						{ 240, -760, 5 },
						{ -150, -700, 5.5 },
						{ 60, 80, 5 },
						{ 230, 150, 4.5 },
						{ -60, 180, 5 },
						{ 60, 330, 5 },
						{ -260, 300, 5.5 },
						{ -400, 330, 5 },
						{ -520, 560, 6 },
						{ -380, 760, 6 },
						{ -60, 800, 5.5 },
						{ 320, 660, 4.5 },
						{ 500, 820, 6 },
						{ 570, 430, 5.5 },
						{ 600, 90, 5 },
					},
				},
				{
					name = "IceBlocks",
					ice = true,
					pts = {
						{ 420, 330, 4 },
						{ 340, 372, 3.5 },
						{ 220, 470, 4.5 },
						{ 130, 500, 4 },
						{ 30, 545, 4 },
						{ -300, -540, 5 },
						{ -360, -520, 6 },
						{ -400, -560, 5 },
						{ 360, 730, 4 },
						{ 480, 700, 3.5 },
					},
				},
			}
		do
			local b = WorldKit.buildAt(set.name, "rocks", 0, 0, 0, 0)
			for i, p in set.pts do
				if L.T.roadDistance(p[1], p[2]) > p[3] and Env.isClear(env, p[1], p[2], p[3]) then
					if set.ice then
						b.bp:rbox(
							p[3],
							p[3] * 1.5,
							p[3] * 0.9,
							p[1],
							L.height(p[1], p[2]) + p[3] * 0.4,
							p[2],
							10,
							i * 47,
							14,
							o(Props.glacier, "shell", { q = false })
						)
					else
						Props.boulder(b.bp, p[1], L.height(p[1], p[2]) - 0.4, p[2], p[3])
					end
					Env.clear(env, p[1], p[2], p[3] + 2)
				end
			end
			table.insert(K.out, b)
		end

		-- the monsters' homes on both grounds, clear of all above
		local plan = Homes.plan(env, K.out, true)
		for _, b in plan.builds do
			table.insert(K.out, b :: any)
		end
		for _, s in plan.spots do
			K.keep(s.x, s.z, s.r)
		end
		for i = before + 1, #env.clearings do
			local c = env.clearings[i]
			K.keep(c.x, c.z, c.r)
		end
		for _, g in env.spawns :: { { number } } do
			K.keep(g[1], g[2], 9)
		end

		K.sign(470, 6, "zone.rimewilds.camp")
		K.sign(216, 14, "zone.rimewilds.camp")
		K.sign(156, -100, "area.frostpeak_slopes")
		K.sign(-104, -110, "area.frostpeak_slopes")
		K.sign(540, 90, "area.frostpeak_harpyrocks")
		K.sign(-62, 57, "area.frostpeak_harpyrocks")
		K.sign(-30, -80, "area.frostpeak_icehold")
	end)
end

return table.freeze({ rimewilds = rimewilds })
