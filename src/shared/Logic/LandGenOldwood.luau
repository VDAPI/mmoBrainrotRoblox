--!strict
-- Builds of Stary Bór (Data/Lands oldwood; owner 2026-12-25: the larger Duskwood), read by Logic/LandGen: land-relative
-- like its terrain, pure and deterministic, on the ring lands' shared steps (Logic/LandGenRing `generate`), its places and
-- scenes drawn by the Duskwood's own modules (Logic/DuskwoodGen through Env.land).
--   * the foresters' hamlet on the main road: cottages round a green with a fire, log piles, a well, warm lanterns; level
--     ground kept for a wagon stop;
--   * Niedźwiedzi Jar: the lost hunters' camp, the wild hives, the bears' scenes (the home is Data/WorldModels bear_hollow);
--   * Krwawe Urwiska: the bats' overhang and the boulders of the ravine, the shoring of its road, the ground's scenes (the
--     home is Data/WorldModels bat_cliffs);
--   * Twierdza Kultu: a stand-in until its models come: a ring of stakes on the level rise, two cross walls between the
--     courtyards, the gate; the cult's banners and dead trees along the way up.

local Env = require("./DuskwoodGen/Env")
local Flora = require("./WorldGen/Flora")
local Hollow = require("./DuskwoodGen/Hollow")
local Homes = require("./DuskwoodGen/Homes")
local LandGenRing = require("./LandGenRing")
local LandKit = require("./LandKit")
local LandNodes = require("./LandNodes")
local LandTerrain = require("./LandTerrain")
local _Nature = require("./DuskwoodGen/Nature") -- the Duskwood's dead trees in Flora
local Palette = require("./TownGen/Palette")
local Props = require("./DuskwoodGen/Props")
local Quest = require("./DuskwoodGen/Quest")
local Rng = require("./Rng")
local WorldKit = require("./WorldGen/Kit")
local WorldModels = require("./WorldModels")

local o = WorldKit.o

local STAKE = { c = "#2A2326", m = "Wood" }
local STAKE_DARK = { c = "#1E1A1C", m = "Wood" }
local RED = { c = "#7A3A30", m = "Sandstone" }
local RED_DARK = { c = "#5E2C28", m = "Slate" }
local GUANO = { c = "#D8D4C8", m = "SmoothPlastic" }

-- The hamlet's houses: degrees round the green (0 north, 90 east), studs from its fire, width, depth, style. The south
-- stays open to the road.
local HOUSES: { { any } } = {
	{ 272, 56, 12, 8.5, "cottage" },
	{ 312, 58, 11, 8, "cottage" },
	{ 350, 54, 15, 10, "craft" },
	{ 30, 58, 12, 8.5, "cottage" },
	{ 68, 56, 11, 8, "cottage" },
	{ 100, 60, 13, 9, "cottage" },
}

-- A pile of felled trunks, `n` in the lowest row, along local X.
local function logs(K: LandKit.Kit, name: string, x: number, z: number, rot: number, n: number, len: number)
	local b = WorldKit.build(K.ctx, name, "village", x, z, rot)
	local y = WorldKit.gy(K.ctx, b, 0, 0)
	for row = 0, n - 1 do
		for k = 1, n - row do
			local lz = (k - (n - row + 1) / 2) * 2
			b.bp:add("cyl", len, 2, 2, (row + k) % 2 * 0.6, y + 0.9 + row * 1.7, lz, 0, 0, 0, o(WorldKit.bark, "shell"))
		end
	end
	table.insert(K.out, b)
	K.keep(x, z, len / 2 + 3)
end

local function hamlet(K: LandKit.Kit, x: number, z: number)
	local green = WorldKit.build(K.ctx, "HamletGreen", "village", x, z, 0)
	local bp = green.bp
	local function gy(lx: number, lz: number): number
		return WorldKit.gy(K.ctx, green, lx, lz)
	end
	WorldKit.campfire(bp, 0, gy(0, 0), 0, "shell")
	for k = 0, 3 do
		local a = math.rad(45 + k * 90)
		local lx, lz = math.cos(a) * 6, math.sin(a) * 6
		bp:add("cyl", 4, 1.1, 1.1, lx, gy(lx, lz) + 0.5, lz, 0, 45 - k * 90, 0, o(WorldKit.bark, "detail"))
	end
	K.prop(green, "prop:well", 20, -12, 1, function(b2, y)
		b2:add("cyl", 2.4, 4.4, 4.4, 20, y + 1.2, -12, 0, 0, 90, o(Palette.rubble[1], "shell", { q = true }))
		b2:box(0.4, 4.2, 0.4, 18, y + 3.3, -12, o(Palette.timber[1], "detail"))
		b2:box(0.4, 4.2, 0.4, 22, y + 3.3, -12, o(Palette.timber[1], "detail"))
		b2:box(5.2, 0.4, 2.6, 20, y + 5.5, -12, o(Palette.thatch[1], "detail"))
	end)
	-- the woodcutters' block: a trunk on two trestles, a stump, split wood
	for _, lx in { -26, -20 } do
		for _, side in { -1, 1 } do
			bp:rbox(0.4, 3.2, 0.4, lx, gy(lx, 12) + 1.2, 12, side * 28, 0, 0, o(Palette.timber[2], "detail"))
		end
	end
	bp:add("cyl", 11, 1.7, 1.7, -23, gy(-23, 12) + 2.7, 12, 0, 0, 0, o(WorldKit.bark, "shell"))
	bp:add("cyl", 1.8, 2.6, 2.6, -14, gy(-14, 17) + 0.8, 17, 0, 0, 90, o(WorldKit.bark, "shell"))
	for _, p in { { -10, -14 }, { 12, 16 } } do
		WorldKit.lantern(bp, p[1], gy(p[1], p[2]), p[2], nil, 7, "shell")
	end
	table.insert(K.out, green)
	K.keep(x, z, 44)
	for i, h in HOUSES do
		local a = math.rad(h[1])
		local hx, hz = x + math.sin(a) * h[2], z - math.cos(a) * h[2]
		local b = K.cottage(`ForesterHouse_{i}`, hx, hz, LandKit.facing(x - hx, z - hz), h[3], h[4], h[5])
		if i % 2 == 0 then
			K.fence(b, -h[3] / 2 - 2, 6, -h[3] / 2 - 2, 13)
			K.fence(b, -h[3] / 2 - 2, 13, h[3] / 2 + 2, 13)
		end
	end
	logs(K, "LogPile_1", x - 66, z + 26, 80, 3, 14)
	logs(K, "LogPile_2", x + 104, z + 20, 100, 3, 16)
	logs(K, "LogPile_3", x + 34, z + 88, 10, 2, 12)
end

-- The fortress's stand-in ------------------------------------------------------------------------------------------

-- A wall of stakes from a to b: leaning lengths of ~15 studs sunk into the ground, a dark rail along each.
local WALL_H = 15
local function stakes(K: LandKit.Kit, b: LandKit.Build, ax: number, az: number, bx: number, bz: number)
	local dx, dz = bx - ax, bz - az
	local len = math.sqrt(dx * dx + dz * dz)
	local n = math.max(1, math.floor(len / 15 + 0.5))
	local yaw = math.deg(math.atan2(-dz, dx))
	for k = 1, n do
		local t = (k - 0.5) / n
		local x, z = ax + dx * t, az + dz * t
		local h = WALL_H + (k * 7 % 4) * 0.8
		local y = WorldKit.gy(K.ctx, b, x, z)
		b.bp:rbox(len / n + 0.5, h + 3, 1.8, x, y + h / 2 - 1.5, z, 0, yaw, 0, o(STAKE, "shell", { q = true }))
		b.bp:rbox(len / n + 0.6, 1, 2.6, x, y + h * 0.72, z, 0, yaw, 0, o(STAKE_DARK, "detail", { col = false }))
	end
end

local function tower(K: LandKit.Kit, b: LandKit.Build, x: number, z: number, h: number)
	local y = WorldKit.gy(K.ctx, b, x, z)
	b.bp:box(12, h + 3, 12, x, y + h / 2 - 1.5, z, o(STAKE, "shell", { q = true }))
	b.bp:box(14.5, 1.4, 14.5, x, y + h, z, o(STAKE_DARK, "shell", { q = true }))
	b.bp:box(9, 6, 9, x, y + h + 3.6, z, o(STAKE_DARK, "detail"))
	b.bp:box(12, 1.2, 12, x, y + h + 7, z, o(STAKE, "detail"))
end

local HALF_X, NORTH, SOUTH, GATE = 146, -168, 166, 15 -- the ring off the site's middle, half the gate's width

local function fortress(K: LandKit.Kit, x: number, z: number)
	local b = WorldKit.build(K.ctx, "CultFortressStandIn", "landmark", x, z, 0)
	stakes(K, b, -HALF_X, NORTH, HALF_X, NORTH)
	stakes(K, b, -HALF_X, NORTH, -HALF_X, SOUTH)
	stakes(K, b, HALF_X, NORTH, HALF_X, SOUTH)
	stakes(K, b, -HALF_X, SOUTH, -GATE - 6, SOUTH)
	stakes(K, b, GATE + 6, SOUTH, HALF_X, SOUTH)
	for _, p in { { -HALF_X, NORTH }, { HALF_X, NORTH }, { -HALF_X, SOUTH }, { HALF_X, SOUTH } } do
		tower(K, b, p[1], p[2], 20)
	end
	-- the gate: two towers, a beam over the way
	tower(K, b, -GATE - 6, SOUTH, 25)
	tower(K, b, GATE + 6, SOUTH, 25)
	b.bp:box(2 * GATE + 4, 3, 4, 0, WorldKit.gy(K.ctx, b, 0, SOUTH) + 21, SOUTH, o(STAKE_DARK, "shell", { q = true }))
	-- the cross walls between the courtyards, a wide way through each
	for _, lz in { 57, -33, -119 } do
		stakes(K, b, -HALF_X, lz, -18, lz)
		stakes(K, b, 18, lz, HALF_X, lz)
	end
	table.insert(K.out, b)
end

-- One of the Duskwood's ground scenes (DuskwoodGen/Homes KINDS) at a land point, its front to `rot`.
local function scene(K: LandKit.Kit, kind: string, name: string, x: number, z: number, rot: number)
	local b = WorldKit.build(K.ctx, name, "camp", x, z, rot)
	Homes.KINDS[kind](b.bp, function(lx: number, lz: number): number
		return WorldKit.gy(K.ctx, b, lx, lz)
	end, Rng.new(Rng.seedOf(name)))
	table.insert(K.out, b)
	K.keep(x, z, Homes.RADIUS[kind])
end

-- The way up to the gate: the cult's banners in pairs, bent stakes, dead trees leaning over the road.
local function approach(K: LandKit.Kit, x: number)
	for i, z in { -92, -138, -184 } do
		scene(K, "bannerPole", `FortressBanner_{i * 2 - 1}`, x - 17, z, 180)
		scene(K, "bannerPole", `FortressBanner_{i * 2}`, x + 17, z, 180)
	end
	local trees = WorldKit.buildAt("FortressDeadTrees", "landmark", 0, 0, 0, 0)
	for _, p in { { -31, -74, 1.7 }, { 34, -112, 1.9 }, { -36, -150, 1.6 }, { 32, -166, 1.5 }, { 26, -56, 1.5 } } do
		local tx = x + p[1]
		Flora.species.duskDead(trees.bp, tx, K.L.height(tx, p[2]), p[2], p[3], true, K.ctx)
		K.keep(tx, p[2], 5)
	end
	table.insert(K.out, trees)
	local spikes = WorldKit.buildAt("FortressSpikes", "camp", 0, 0, 0, 0)
	for i, z in { -114, -161, -205 } do
		for _, side in { -1, 1 } do
			local px = x + side * (15 + i % 2 * 2)
			local y = K.L.height(px, z)
			for k = -1, 1 do
				spikes.bp:rbox(
					0.7,
					6,
					0.7,
					px,
					y + 2,
					z + k * 2.6,
					0,
					0,
					side * 32,
					o(STAKE, "detail", { col = false })
				)
			end
			spikes.bp:box(0.8, 0.8, 7, px, y + 0.8, z, o(STAKE_DARK, "shell"))
		end
	end
	table.insert(K.out, spikes)
end

-- The bats' overhang on the ravine's western lip: a jutting slab, the nests' crevices and guano under it.
local function overhang(K: LandKit.Kit, x: number, z: number)
	-- the lip: the first point west of the floor that is as high as the plateau
	local lip = x
	while K.L.height(lip, z) < 23.5 and lip > x - 40 do
		lip -= 1
	end
	local b = WorldKit.buildAt("RavineOverhang", "cliff", lip, K.L.height(lip - 3, z), z, 180)
	local bp = b.bp
	bp:rbox(13, 2.8, 24, -2.5, -0.4, 0, 0, 0, -5, o(RED_DARK, "shell", { q = false }))
	bp:rbox(8, 2.2, 15, 1, 1.6, 3, 0, 14, -3, o(RED, "shell", { q = false }))
	for k = 0, 5 do
		local cz = -9.5 + k * 3.8
		bp:box(0.6, bp.rng:float(2, 4), 1.4, -4.4, -4 - (k % 2) * 2, cz, o(WorldKit.dark, "detail", { col = false }))
		bp:box(0.4, bp.rng:float(4, 7), 0.9, -4.6, -6 - (k % 2), cz + 1.4, o(GUANO, "detail", { col = false }))
	end
	Props.charm(bp, -8, -2, 9, true)
	table.insert(K.out, b)
	K.keep(lip, z, 14)
	local foot = WorldKit.build(K.ctx, "BatBones", "traces", x - 6, z + 5, 50)
	WorldKit.bones(foot.bp, 0, 0, 0, 6)
	WorldKit.bones(foot.bp, 3, 0, 2, 4)
	table.insert(K.out, foot)
end

local function oldwood(): LandGenRing.Gen
	return LandGenRing.generate("oldwood", {
		{ nameKey = "zone.oldwood.hamlet", rect = { 262, -20, 470, 190 } },
		{ nameKey = "area.duskwood_bearhollow", rect = { -548, 176, 640, 900 } },
		{ nameKey = "area.duskwood_bloodcliffs", rect = { 16, -900, 640, -84 } },
		{ nameKey = "area.duskwood_cultfortress", rect = { -452, -620, -92, -96 } },
	}, function(K)
		local data = LandTerrain.data("oldwood")
		local S = data.sites
		local L = K.L
		-- what the models and the data hold: their clearings, the places seen from their way in, the wagon's ground
		for _, list in { WorldModels.landClearings("oldwood"), WorldModels.landViews("oldwood") } do
			for _, c in list do
				K.keep(c[1], c[2], c[3])
			end
		end
		K.keep(S.woodWagon.x, S.woodWagon.z, 26)
		for _, r in data.shape.respawns do
			K.keep(r.x, r.z, 10)
		end
		local spots: { [string]: { x: number, z: number } } = data.areas.npcSpots
		for _, spot in spots do
			K.keep(spot.x, spot.z, 8)
		end
		for _, a in data.areas.questAnchors do
			K.keep(a.x, a.z, 6)
		end
		for _, n in LandNodes.onLand("oldwood") do
			K.keep(n.x, n.z, 5)
		end
		-- the fortress's whole level (its models' room)
		for lx = -120, 120, 48 do
			for lz = -160, 160, 45 do
				K.keep(S.cultFortress.x + lx, S.cultFortress.z + lz, 34)
			end
		end

		hamlet(K, S.woodHamlet.x, S.woodHamlet.z)
		fortress(K, S.cultFortress.x, S.cultFortress.z)
		approach(K, S.cultFortress.x)
		overhang(K, S.batRoost.x, S.batRoost.z)

		-- the Duskwood's modules on this ground: the lost camp, the quests' props, the grounds' scenes
		local env = Env.land(L, K.ctx, K.clear)
		local before = #env.clearings
		Hollow.lostCamp(env, K.out)
		Quest.all(env, K.out)
		Homes.all(env, K.out)
		for i = before + 1, #env.clearings do
			local c = env.clearings[i]
			K.keep(c.x, c.z, c.r)
		end
		for _, g in (env.groups or {}) :: { { number } } do
			K.keep(g[1], g[2], 9)
		end

		K.sign(470, 84, "zone.oldwood.hamlet")
		K.sign(262, 118, "zone.oldwood.hamlet")
		K.sign(556, 128, "area.duskwood_bearhollow")
		K.sign(-240, 0, "area.duskwood_bearhollow")
		K.sign(452, 10, "area.duskwood_bloodcliffs")
		K.sign(28, 14, "area.duskwood_bloodcliffs")
		K.sign(-256, -40, "area.duskwood_cultfortress")

		-- warm lanterns along the main road and where the ways part, so nobody loses it in the dark
		local posts = WorldKit.buildAt("RoadLanterns", "road", 0, 0, 0, 0)
		for _, p in
			{
				{ 660, 91 },
				{ 572, 96 },
				{ 484, 122 },
				{ 300, 90 },
				{ 206, 98 },
				{ 116, 56 },
				{ 20, 48 },
				{ -84, 12 },
				{ -176, 12 },
				{ -248, -52 },
				{ 470, 20 },
				{ 436, -104 },
				{ 556, 184 },
				{ 420, 332 },
				{ 0, 40 },
			}
		do
			WorldKit.lantern(posts.bp, p[1], L.height(p[1], p[2]), p[2], nil, 7, "shell")
			K.keep(p[1], p[2], 3)
		end
		table.insert(K.out, posts)

		-- boulders: red ones under the scarp and beside the ravine's mouth, mossy ones on the gorge's lips and in the woods
		for _, set in
			{
				{
					name = "RedRocks",
					swatch = WorldKit.redRock,
					pts = {
						{ 508, -168, 6 },
						{ 372, -160, 5.5 },
						{ 300, -160, 5 },
						{ 180, -172, 5.5 },
						{ 94, -260, 6 },
						{ 112, -420, 5 },
						{ 82, -660, 6 },
						{ 330, -250, 5 },
						{ 500, -290, 5 },
						{ 580, -520, 6 },
						{ 270, -520, 5 },
						{ 180, -330, 5 },
						{ 540, -790, 5 },
					},
				},
				{
					name = "MossRocks",
					swatch = WorldKit.mossyStone,
					pts = {
						{ 240, 340, 5 },
						{ 230, 480, 5 },
						{ 60, 450, 4.5 },
						{ 40, 610, 5 },
						{ -110, 560, 5 },
						{ -20, 690, 4.5 },
						{ -500, 330, 5.5 },
						{ -430, 640, 5 },
						{ -480, 60, 5 },
						{ 600, 500, 5 },
						{ 440, 800, 5 },
						{ 180, 830, 4.5 },
						{ -330, 160, 5 },
						{ 90, 160, 4.5 },
						{ -60, -260, 5 },
						{ -40, -420, 5 },
						{ -500, -160, 5 },
					},
				},
			}
		do
			local b = WorldKit.buildAt(set.name, "rocks", 0, 0, 0, 0)
			for _, p in set.pts do
				if L.T.roadDistance(p[1], p[2]) > 5 then
					WorldKit.rock(b.bp, p[1], L.height(p[1], p[2]) - 0.8, p[2], p[3], set.swatch)
					K.keep(p[1], p[2], p[3] + 2)
				end
			end
			table.insert(K.out, b)
		end
	end)
end

return table.freeze({ oldwood = oldwood })
