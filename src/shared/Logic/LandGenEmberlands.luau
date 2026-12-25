--!strict
-- Builds of Kraina Żaru (Data/Lands emberlands; owner 2026-12-25: the larger Ashen Wastes), read by Logic/LandGen:
-- land-relative like its terrain, pure and deterministic, on the ring lands' shared steps (Logic/LandGenRing `generate`),
-- the lava's glow and the grounds' scenes drawn by the Wastes' own modules (Logic/AshenGen through Env.land).
--   * the caravanserai on the main road: a walled court with a gate to the road, corner towers, an arcade with awnings, a
--     well, palms and warm lights; its middle and the ground west of it stay free (people, a wagon stop);
--   * Szlak Popiołu: basalt columns on the canyon's lips, fallen kings along the old royal road, robbed wagons, the
--     basilisks' cauldron;
--   * Grobowce Pustyni: half-buried colonnades and obelisks, the sunken temple, the facades in the scarp, a king's
--     colossus sunk to the chest (the great tombs
--     are Data/WorldModels desert_tombs);
--   * Cytadela Lawy (its walls are Data/WorldModels lava_citadel_*): fire bowls and basalt teeth along the climb.

local AreaTypes = require("../Data/Areas/Types")
local AshenPatrol = require("./AshenPatrol")
local Env = require("./AshenGen/Env")
local Grounds = require("./AshenGen/Grounds")
local LandGenRing = require("./LandGenRing")
local LandKit = require("./LandKit")
local LandNodes = require("./LandNodes")
local LandTerrain = require("./LandTerrain")
local Lava = require("./AshenGen/Lava")
local Necropolis = require("./AshenGen/Necropolis")
local Props = require("./AshenGen/Props")
local Rng = require("./Rng")
local WorldKit = require("./WorldGen/Kit")
local WorldModels = require("./WorldModels")

local o = WorldKit.o

local CLAY = { c = "#B08A5C", m = "Sandstone" }
local CLAY_DARK = { c = "#8C6A46", m = "Sandstone" }
local AWNING = { { c = "#A6502E", m = "Fabric" }, { c = "#C9A25A", m = "Fabric" }, { c = "#4E6E6A", m = "Fabric" } }
local STONE = { c = "#B8A07A", m = "Sandstone" }
local STONE_DARK = { c = "#8A7656", m = "Sandstone" }
local EMBER_CLOTH = { c = "#8E3420", m = "Fabric" }

local SHOWN = "shell" :: any

-- The caravanserai -------------------------------------------------------------------------------------------------

local HALF_W, HALF_D = 40, 32 -- of its court

-- The court's frame: its front (-Z) is the gate, turned to the road by the site's rot.
local function caravanserai(K: LandKit.Kit, site: AreaTypes.Site)
	local b = WorldKit.build(K.ctx, "Caravanserai", "village", site.x, site.z, site.rot)
	local bp = b.bp
	local function gy(lx: number, lz: number): number
		return WorldKit.gy(K.ctx, b, lx, lz)
	end
	-- a length of the wall from a to b with its merlons
	local function wall(ax: number, az: number, bx: number, bz: number)
		local dx, dz = bx - ax, bz - az
		local len = math.sqrt(dx * dx + dz * dz)
		local cx, cz = (ax + bx) / 2, (az + bz) / 2
		local along = math.abs(dx) > math.abs(dz)
		local y = math.min(gy(ax, az), gy(bx, bz), gy(cx, cz))
		bp:box(
			if along then len else 2.4,
			13,
			if along then 2.4 else len,
			cx,
			y + 4.5,
			cz,
			o(CLAY, "shell", { q = true })
		)
		local n = math.max(1, math.floor(len / 8))
		for k = 0, n - 1 do
			local t = (k + 0.5) / n
			bp:box(
				if along then 3 else 2.2,
				1.8,
				if along then 2.2 else 3,
				ax + dx * t,
				y + 11.9,
				az + dz * t,
				o(CLAY_DARK, "detail", { col = false })
			)
		end
	end
	wall(-HALF_W, HALF_D, HALF_W, HALF_D)
	wall(-HALF_W, -HALF_D, -HALF_W, HALF_D)
	wall(HALF_W, -HALF_D, HALF_W, HALF_D)
	wall(-HALF_W, -HALF_D, -12, -HALF_D)
	wall(12, -HALF_D, HALF_W, -HALF_D)
	-- corner towers
	for _, sx in { -1, 1 } do
		for _, sz in { -1, 1 } do
			local x, z = sx * HALF_W, sz * HALF_D
			local y = gy(x, z)
			bp:add("cyl", 19, 9, 9, x, y + 8, z, 0, 0, 90, o(CLAY, "shell", { q = true }))
			bp:add("cyl", 1.6, 10.4, 10.4, x, y + 17.6, z, 0, 0, 90, o(CLAY_DARK, "detail", { col = false }))
			bp:add("ball", 8, 5, 8, x, y + 18.6, z, 0, 0, 0, o(CLAY, "detail", { col = false }))
		end
	end
	-- the gate: two towers and a broad arch of stepped blocks, wagons pass under it
	for _, sx in { -1, 1 } do
		local x = sx * 13
		local y = gy(x, -HALF_D)
		bp:box(7, 20, 7, x, y + 9, -HALF_D, o(CLAY, "shell", { q = true }))
		bp:box(8, 1.4, 8, x, y + 19.6, -HALF_D, o(CLAY_DARK, "detail", { col = false }))
		bp:rbox(4.6, 2.4, 4, sx * 8.2, y + 13.2, -HALF_D, 0, 0, sx * -38, o(CLAY_DARK, "detail", { col = false }))
		bp:box(2.2, 7, 0.3, x, y + 11, -HALF_D - 3.7, o(AWNING[1], "detail", { col = false, tag = "flag" }))
		WorldKit.lantern(bp, sx * 9, y, -HALF_D - 6, nil, 7, SHOWN)
	end
	local gateY = gy(0, -HALF_D)
	bp:box(20, 4, 5, 0, gateY + 16.4, -HALF_D, o(CLAY, "shell", { q = true }))
	bp:box(21, 1.2, 6, 0, gateY + 18.9, -HALF_D, o(CLAY_DARK, "detail", { col = false }))
	-- the arcade along the back wall and the two short ones: posts, a flat roof, awnings between them
	local roofY = gy(0, HALF_D - 6)
	bp:box(HALF_W * 2 - 10, 0.9, 10, 0, roofY + 9.4, HALF_D - 6, o(CLAY_DARK, "shell", { q = true }))
	for k = -3, 3 do
		local x = k * 10.5
		bp:box(1.4, 9.2, 1.4, x, gy(x, HALF_D - 11) + 4.4, HALF_D - 11, o(CLAY, "shell", { q = false }))
	end
	for k, x in { -26, -5, 16 } do
		bp:rbox(9, 0.2, 6, x, roofY + 8, HALF_D - 13.6, 16, 0, 0, o(AWNING[k], "detail", { col = false }))
	end
	for _, x in { -30, -15, 0, 15, 30 } do
		bp:box(4, 6.4, 0.4, x, roofY + 3, HALF_D - 1.4, o(WorldKit.dark, "detail", { col = false }))
	end
	-- stalls and stores against the side walls
	for k, side in { -1, 1 } do
		local x = side * (HALF_W - 6)
		local y = gy(x, 4)
		for _, z in { -8, 10 } do
			bp:box(0.6, 7, 0.6, x - side * 3.6, gy(x, z) + 3, z, o(WorldKit.timber, "detail"))
		end
		bp:rbox(9, 0.3, 21, x, y + 7.6, 1, 0, 0, side * 8, o(AWNING[k + 1], "detail", { col = false }))
		bp:box(3, 2.8, 12, x - side * 0.5, y + 1.2, 1, o(WorldKit.planks, "shell", { q = true }))
		for i, z in { -4, 0, 5 } do
			Props.crate(bp, x + side * 1.4, gy(x, z) + 2.6, z, 1.6 + i * 0.2, false, "detail")
		end
	end
	-- the well, three palms and the fire at the edge of the free middle
	local wy = gy(20, 14)
	bp:add("cyl", 3, 7, 7, 20, wy + 1, 14, 0, 0, 90, o(STONE_DARK, "shell", { q = true }))
	bp:add(
		"cyl",
		0.2,
		5.4,
		5.4,
		20,
		wy + 2.55,
		14,
		0,
		0,
		90,
		o({ c = "#3E7A86", m = "SmoothPlastic" }, "detail", { col = false })
	)
	Props.palm(bp, -22, gy(-22, 12), 12, 1.25, false, true)
	Props.palm(bp, 27, gy(27, 8), 8, 1.05, false, true)
	Props.palm(bp, 13, gy(13, 20), 20, 0.9, false, true)
	WorldKit.campfire(bp, -14, gy(-14, 9), 9, SHOWN)
	for _, p in { { -27, -20 }, { 27, -20 }, { -27, 16 } } do
		WorldKit.lantern(bp, p[1], gy(p[1], p[2]), p[2], nil, 7, SHOWN)
	end
	table.insert(K.out, b)
	K.keep(site.x, site.z, 58)
	-- resting oxen and a wagon outside the east wall, in sight of the road
	local park = WorldKit.build(K.ctx, "CaravanPark", "village", site.x + 66, site.z + 8, 20)
	Props.wagon(park.bp, 0, WorldKit.gy(K.ctx, park, 0, 0), 0, 0, false, false, false)
	for _, p in { { -10, -6, 60 }, { -12, 5, 110 } } do
		Props.ox(park.bp, p[1], WorldKit.gy(K.ctx, park, p[1], p[2]), p[2], p[3], WorldKit.hide)
	end
	table.insert(K.out, park)
	K.keep(site.x + 60, site.z + 8, 20)
end

-- Szlak Popiołu ------------------------------------------------------------------------------------------------------

-- Basalt columns in a tight stand of `n`, the tallest in the middle.
local function columns(K: LandKit.Kit, i: number, x: number, z: number, n: number, tall: number)
	local b = WorldKit.build(K.ctx, `BasaltColumns_{i}`, "rocks", x, z, (i * 67) % 360)
	for k = 0, n - 1 do
		local a = k * 2.4
		local d = 2.6 * math.sqrt(k)
		local lx, lz = math.cos(a) * d, math.sin(a) * d
		local h = tall * (1 - 0.13 * d / 2.6) * b.bp.rng:float(0.72, 1)
		b.bp:add(
			"cyl",
			h + 3,
			4.4,
			4.4,
			lx,
			WorldKit.gy(K.ctx, b, lx, lz) + h / 2 - 1.5,
			lz,
			0,
			k * 30,
			90,
			o(if k % 3 == 1 then Props.ashDark else Props.basalt, "shell", { q = false })
		)
	end
	table.insert(K.out, b)
	K.keep(x, z, 3 * math.sqrt(n) + 4)
end

-- Kings of the old royal road, some still on their plinths, some lying in the ash.
local function kings(K: LandKit.Kit)
	for i, p in
		{
			{ -668, -338, 1.5, 180, false },
			{ -640, -296, 1.5, 0, true },
			{ -596, -392, 1.4, 200, false },
			{ -556, -372, 1.4, 20, true },
		} :: { { any } }
	do
		local x, z, s, rot = p[1] :: number, p[2] :: number, p[3] :: number, p[4] :: number
		local b = WorldKit.build(K.ctx, `RoadKing_{i}`, "statue", x, z, rot)
		if p[5] then
			b.bp:push(0, 1.4, 0, 82, 0, 6)
			Props.king(b.bp, 0, -5 * s, 0, s, 0, Props.rust)
			b.bp:pop()
		else
			Props.king(b.bp, 0, -0.6, 0, s, 0, Props.rust)
		end
		table.insert(K.out, b)
		K.keep(x, z, 11)
	end
end

local function robbedWagons(K: LandKit.Kit)
	for i, p in
		{
			{ -366, -40, 30, true, false },
			{ -372, -254, 70, false, true },
			{ -432, -462, 140, true, true },
			{ -280, -600, 15, true, true },
		} :: { { any } }
	do
		local x, z = p[1] :: number, p[2] :: number
		local b = WorldKit.build(K.ctx, `RobbedCaravan_{i}`, "camp", x, z, p[3] :: number)
		Props.wagon(b.bp, 0, 0, 0, 0, p[4] :: boolean, p[5] :: boolean, true)
		Props.crate(b.bp, 5, WorldKit.gy(K.ctx, b, 5, 3), 3, 2, false)
		Props.crate(b.bp, 6, WorldKit.gy(K.ctx, b, 6, -2), -2, 2, true)
		table.insert(K.out, b)
		K.keep(x, z, 10)
	end
end

-- Grobowce Pustyni -----------------------------------------------------------------------------------------------------

-- A half-buried colonnade: two rows of `n` columns `gap` apart, sinking into the sand from one end to the other, lintels
-- over the pairs that still carry one.
local function colonnade(
	K: LandKit.Kit,
	name: string,
	x: number,
	z: number,
	rot: number,
	n: number,
	gap: number,
	h: number
)
	local b = WorldKit.build(K.ctx, name, "ruin", x, z, rot)
	local bp = b.bp
	local len = (n - 1) * 9
	local tops: { { number } } = {}
	for k = 0, n - 1 do
		local lz = k * 9 - len / 2
		local stands = h * (1 - 0.62 * k / math.max(1, n - 1))
		for j, side in { -1, 1 } do
			local lx = side * gap / 2
			local broken = (k * 2 + j + n) % 5 == 0
			local y = WorldKit.gy(K.ctx, b, lx, lz)
			local up = if broken then stands * 0.45 else stands
			bp:add("cyl", up + 2, 2.8, 2.8, lx, y + up / 2 - 1, lz, 0, 0, 90, o(STONE, "shell", { q = false }))
			if not broken then
				bp:box(3.8, 1, 3.8, lx, y + up + 0.4, lz, o(STONE_DARK, "detail", { col = false }))
				tops[k * 2 + j] = { lx, y + up + 0.9, lz }
			end
		end
		local a, c = tops[k * 2 + 1], tops[k * 2 + 2]
		if a and c and k % 2 == 0 then
			local mid, roll = (a[2] + c[2]) / 2, math.deg(math.atan2(c[2] - a[2], gap))
			bp:rbox(gap + 4, 1.8, 3, 0, mid + 0.9, lz, 0, 0, roll, o(STONE, "shell", { q = false }))
		end
	end
	table.insert(K.out, b)
	for k = 0, n - 1, 2 do
		local wx, _, wz = WorldKit.worldOf(b, 0, 0, k * 9 - len / 2)
		K.keep(wx, wz, gap / 2 + 6)
	end
end

-- A king's colossus sunk to the chest and leaning, his fallen crown's blocks and a hand's fingers out of the sand.
local function sunkenKing(K: LandKit.Kit, site: AreaTypes.Site)
	local b = WorldKit.build(K.ctx, "SunkenKing", "statue", site.x, site.z, site.rot)
	local bp = b.bp
	local s = 5.6
	bp:push(0, -5.2 * s, 0, -9, 0, 7)
	bp:box(3.4 * s, 7 * s, 2.6 * s, 0, 5.5 * s, 0, o(STONE, "shell", { q = true }))
	bp:box(5 * s, 1.7 * s, 2.9 * s, 0, 8.5 * s, 0, o(STONE, "shell", { q = true }))
	bp:box(1.6 * s, 0.9 * s, 1.6 * s, 0, 9.6 * s, 0, o(STONE_DARK, "detail", { col = false }))
	bp:box(2 * s, 2.3 * s, 2.1 * s, 0, 10.9 * s, 0, o(STONE, "shell", { q = true }))
	bp:box(2.7 * s, 2.5 * s, 1.1 * s, 0, 10.7 * s, 0.7 * s, o(STONE_DARK, "detail", { col = false })) -- the headcloth
	bp:box(2.3 * s, 0.5 * s, 2.4 * s, 0, 12.2 * s, 0, o(Props.gold, "detail", { col = false }))
	for _, side in { -1, 1 } do
		bp:box(
			0.5 * s,
			0.14 * s,
			0.1 * s,
			side * 0.5 * s,
			11.2 * s,
			-1.07 * s,
			o(WorldKit.dark, "detail", { col = false })
		)
		bp:rbox(
			1.1 * s,
			4 * s,
			1.1 * s,
			side * 2.3 * s,
			6.8 * s,
			-0.4 * s,
			-14,
			0,
			side * 9,
			o(STONE, "detail", { col = false })
		)
	end
	bp:box(0.4 * s, 0.8 * s, 0.35 * s, 0, 10.7 * s, -1.15 * s, o(STONE, "detail", { col = false }))
	bp:box(1 * s, 0.12 * s, 0.1 * s, 0, 10.1 * s, -1.07 * s, o(WorldKit.dark, "detail", { col = false }))
	bp:pop()
	for k = 0, 3 do
		local lx, lz = 19 + k * 3.1, -9 + (k % 2) * 0.8
		bp:rbox(
			2.4,
			10 - math.abs(k - 1.5) * 2,
			2.4,
			lx,
			WorldKit.gy(K.ctx, b, lx, lz) + 2.4,
			lz,
			-14,
			0,
			4,
			o(STONE, "shell", { q = false })
		)
	end
	for _, p in { { -20, -12, 4 }, { -13, -17, 3 }, { 10, -19, 3.4 } } do
		bp:rbox(
			p[3],
			p[3],
			p[3] * 1.4,
			p[1],
			WorldKit.gy(K.ctx, b, p[1], p[2]) + p[3] * 0.25,
			p[2],
			14,
			p[1] * 5,
			22,
			o(STONE_DARK, "shell", { q = false })
		)
	end
	table.insert(K.out, b)
	K.keep(site.x, site.z, 32)
end

local function obelisks(K: LandKit.Kit)
	local b = WorldKit.buildAt("SandObelisks", "ruin", 0, 0, 0, 0)
	for i, p in
		{
			{ -16, 118, 17 },
			{ 26, 122, 17 },
			{ -78, 262, 15 },
			{ -24, 256, 15 },
			{ 318, 412, 20 },
			{ 344, 412, 20 },
			{ -520, 420, 15 },
			{ 566, 200, 16 },
			{ 566, 470, 18 },
			{ 150, 780, 15 },
			{ -170, 770, 16 },
		}
	do
		local y = K.L.height(p[1], p[2])
		-- every other one leans in the sand
		b.bp:push(
			p[1],
			y - 1,
			p[2],
			if i > 6 then (i % 3 - 1) * 9 else 0,
			i * 40 * (if i > 6 then 1 else 0),
			if i > 6 then 7 else 0
		)
		Props.obelisk(b.bp, 0, 0, 0, p[3], Props.paleStone)
		b.bp:pop()
		K.keep(p[1], p[2], 5)
	end
	table.insert(K.out, b)
end

-- The sunken temple: a processional front with two basilisk-headed guardians, a long hall of columns going down into the
-- sand, the altar with its cold lights at the end.
local function temple(K: LandKit.Kit, site: AreaTypes.Site)
	local x, z = site.x, site.z
	colonnade(K, "TempleHall", x, z, 0, 14, 22, 17)
	local b = WorldKit.build(K.ctx, "SunkenTemple", "tomb", x, z, 0)
	local bp = b.bp
	local function gy(lx: number, lz: number): number
		return WorldKit.gy(K.ctx, b, lx, lz)
	end
	for _, side in { -1, 1 } do
		Necropolis.guardian(bp, side * 13, gy(side * 13, -74), -74, 0)
		Necropolis.guardian(bp, side * 24, gy(side * 24, -62), -62, side * -30)
		-- the pylons of its front, one broken off
		local h = if side == 1 then 13 else 21
		bp:box(12, h + 2, 5, side * 21, gy(side * 21, -52) + h / 2 - 1, -52, o(STONE, "shell", { q = true }))
		bp:box(13, 1.4, 6, side * 21, gy(side * 21, -52) + h + 0.4, -52, o(STONE_DARK, "detail", { col = false }))
	end
	-- outer walls, sinking
	for _, side in { -1, 1 } do
		for k = 0, 3 do
			local lz = -40 + k * 26
			local h = 12 - k * 2.8
			if (k + side) % 4 ~= 2 then
				bp:box(
					2.4,
					h + 3,
					22,
					side * 27,
					gy(side * 27, lz) + h / 2 - 1.5,
					lz,
					o(STONE_DARK, "shell", { q = true })
				)
			end
		end
	end
	local ay = gy(0, 62)
	bp:box(16, 3, 9, 0, ay + 0.6, 64, o(STONE_DARK, "shell", { q = false }))
	Props.sarcophagus(bp, 0, ay + 2, 64, 90, false)
	for _, side in { -1, 1 } do
		WorldKit.candle(bp, side * 6, ay + 2.1, 61, 1.1, Props.TURQUOISE)
		Props.sarcophagus(bp, side * 17, gy(side * 17, 30), 30, side * 12, side == 1)
	end
	bp:light(0, ay + 7, 58, Props.TURQUOISE, 28, 0.9, "glow")
	table.insert(K.out, b)
	for lz = -70, 70, 20 do
		K.keep(x, z + lz, 34)
	end
end

-- The facades in the scarp: five doors each, cut where the slope's foot is.
local function carvedTombs(K: LandKit.Kit, site: AreaTypes.Site)
	for g, cx in { site.x - 66, site.x + 66 } do
		local z = site.z
		local floor = K.L.height(cx, site.z - 10)
		while K.L.height(cx, z) < floor + 3 and z < site.z + 60 do
			z += 1
		end
		local b = WorldKit.buildAt(`CarvedTombs_{g}`, "tomb", cx, floor, z, 0)
		local bp = b.bp
		for k = -2, 2 do
			local lx = k * 12
			bp:box(11, 17, 7, lx, 6.4, 2.6, o(STONE, "shell", { q = true }))
			bp:box(4.6, 8, 0.6, lx, 3.4, -1, o(WorldKit.dark, "detail", { col = false }))
			bp:box(7, 1.4, 1.8, lx, 8.4, -1.2, o(STONE_DARK, "detail", { col = false }))
			for _, side in { -1, 1 } do
				bp:box(1.4, 8, 1.4, lx + side * 3.4, 3.4, -1.3, o(STONE_DARK, "detail", { col = false }))
			end
			if k % 2 == 0 then
				bp:box(
					3,
					0.4,
					0.3,
					lx,
					11.4,
					-1.1,
					o({ c = Props.TURQUOISE, m = "Neon" }, "detail", { col = false, tag = "glow" })
				)
			end
		end
		bp:box(62, 1.8, 9, 0, 15.6, 2, o(STONE_DARK, "shell", { q = true }))
		for _, side in { -1, 1 } do
			Necropolis.guardian(bp, side * 34, K.L.height(cx + side * 34, z - 4) - floor, -4, 0)
		end
		table.insert(K.out, b)
		for lx = -30, 30, 15 do
			K.keep(cx + lx, z, 13)
		end
	end
end

-- The way up to the citadel's gate ------------------------------------------------------------------------------------

local function approach(K: LandKit.Kit, x: number)
	local b = WorldKit.buildAt("CitadelApproach", "landmark", 0, 0, 0, 0)
	local bp = b.bp
	for _, z in { -34, -74, -114, -154 } do
		for _, side in { -1, 1 } do
			local px = x + side * 15
			local y = K.L.height(px, z)
			bp:box(3, 5, 3, px, y + 1.6, z, o(Props.basalt, "shell", { q = false }))
			bp:add("cyl", 1.2, 4.4, 4.4, px, y + 4.6, z, 0, 0, 90, o(Props.ironDark, "detail", { col = false }))
			WorldKit.brazierFlame(bp, px, y + 5.2, z, 1.7, WorldKit.FIRE, SHOWN)
			K.keep(px, z, 5)
		end
	end
	-- the citadel's banners on tall posts, its fire mark on the cloth
	for _, z in { -54, -134 } do
		for _, side in { -1, 1 } do
			local px = x + side * 16.5
			local y = K.L.height(px, z)
			bp:box(0.9, 17, 0.9, px, y + 7.5, z, o(Props.ironDark, "shell", { q = false }))
			bp:box(4.4, 9, 0.3, px, y + 10.4, z + 0.7, o(EMBER_CLOTH, "detail", { col = false, tag = "flag" }))
			bp:rbox(
				1.6,
				1.6,
				0.36,
				px,
				y + 11,
				z + 0.7,
				0,
				0,
				45,
				o({ c = Props.EMBER, m = "Neon" }, "detail", { col = false })
			)
			K.keep(px, z, 4)
		end
	end
	-- black teeth leaning out of the banks
	for i, p in { { -34, -128 }, { 36, -122 }, { -40, -58 }, { 40, -44 }, { -30, -20 }, { 44, -140 }, { -48, -146 } } do
		local px = x + p[1]
		local y = K.L.height(px, p[2])
		local side = if p[1] < 0 then 1 else -1
		bp:rbox(
			4,
			15 + i % 3 * 4,
			4.6,
			px,
			y + 4,
			p[2],
			(i % 3 - 1) * 8,
			i * 35,
			side * 16,
			o(Props.basalt, "shell", { q = false })
		)
		K.keep(px, p[2], 6)
	end
	table.insert(K.out, b)
end

-- The grounds' scenes (Logic/AshenGen/Grounds: petrified travellers, wyverns' spires, tomb mouths) ---------------------

local THEMES: { [string]: { string } } = {
	ashen_ashroad = { "basiliskLair", "wyvernSpire", "basiliskLair", "wyvernSpire", "basiliskLair", "wyvernSpire" },
	ashen_tombs = {
		"tombEntrance",
		"sarcophagi",
		"tombEntrance",
		"basiliskLair",
		"tombEntrance",
		"sarcophagi",
		"tombEntrance",
		"basiliskLair",
	},
}
local APART = 105 -- studs between two scenes

local function scenes(K: LandKit.Kit, env: Env.Env)
	local groups = (env.groups or {}) :: { any }
	local homes: { AshenPatrol.Home } = {}
	for _, area in env.areas.areas do
		local themes = THEMES[area.id]
		if themes then
			local rng = Rng.new(Rng.seedOf(`scenes:{area.id}`))
			local n, tries = 0, 0
			while n < #themes and tries < 1500 do
				tries += 1
				local x = math.floor(rng:float(area.rect[1] + 30, area.rect[3] - 30) + 0.5)
				local z = math.floor(rng:float(area.rect[2] + 30, area.rect[4] - 30) + 0.5)
				local ok = env.T.inside(x, z, 30)
					and env.T.roadDistance(x, z) > 24
					and env.T.lavaDistance(x, z) > 30
					and env.T.slope(x, z, 6) < 0.3
					and Env.isClear(env, x, z, 14)
				for _, h in homes do
					ok = ok and (x - h.x) ^ 2 + (z - h.z) ^ 2 > APART * APART
				end
				for _, g in groups do
					ok = ok and (x - g[1]) ^ 2 + (z - g[2]) ^ 2 > 15 * 15
				end
				if ok then
					n += 1
					table.insert(homes, {
						id = `{area.id}_land_{n}`,
						area = area.id,
						theme = themes[n],
						kind = area.kinds[1],
						x = x,
						z = z,
						r = Grounds.CORE,
					})
				end
			end
		end
	end
	local spawns: { Grounds.Point } = {}
	for _, g in groups do
		table.insert(spawns, { x = g[1], z = g[2] })
	end
	local nodes: { Grounds.Point } = {}
	for _, n in LandNodes.onLand("emberlands") do
		table.insert(nodes, { x = n.x, z = n.z })
	end
	for _, b in Grounds.dress(env, homes, { trees = {}, nodes = nodes, spawns = spawns }) do
		table.insert(K.out, b :: any)
		K.keep(b.at.x, b.at.z, 7)
	end
end

local function emberlands(): LandGenRing.Gen
	return LandGenRing.generate("emberlands", {
		{ nameKey = "zone.emberlands.caravanserai", rect = { -520, -40, -300, 130 } },
		{ nameKey = "area.ashen_ashroad", rect = { -700, -900, -24, -60 } },
		{ nameKey = "area.ashen_tombs", rect = { -700, 150, 660, 920 } },
		{ nameKey = "area.ashen_lavacitadel", rect = { -24, -620, 400, 0 } },
	}, function(K)
		local data = LandTerrain.data("emberlands")
		local S = data.sites
		local L = K.L
		-- what the models and the data hold: their clearings, the places seen from their way in, the wagon's ground
		for _, list in { WorldModels.landClearings("emberlands"), WorldModels.landViews("emberlands") } do
			for _, c in list do
				K.keep(c[1], c[2], c[3])
			end
		end
		K.keep(S.emberWagon.x, S.emberWagon.z, 26)
		for _, r in data.shape.respawns do
			K.keep(r.x, r.z, 10)
		end
		for _, n in LandNodes.onLand("emberlands") do
			K.keep(n.x, n.z, 5)
		end
		-- the citadel's whole level (its models' room)
		for lx = -144, 144, 48 do
			for lz = -200, 180, 47 do
				K.keep(S.lavaCitadel.x + lx, S.lavaCitadel.z + lz, 34)
			end
		end

		caravanserai(K, S.emberInn)
		approach(K, S.lavaCitadel.x)
		kings(K)
		robbedWagons(K)
		for i, p in
			{
				{ -400, -118, 9, 15 },
				{ -280, -120, 8, 13 },
				{ -404, -240, 7, 12 },
				{ -292, -300, 9, 15 },
				{ -454, -350, 7, 12 },
				{ -340, -420, 8, 16 },
				{ -452, -510, 9, 15 },
				{ -272, -470, 7, 11 },
				{ -366, -612, 8, 14 },
				{ -238, -668, 8, 13 },
				{ -230, -770, 9, 16 },
				{ -396, -768, 9, 16 },
				{ -116, -220, 7, 12 },
				{ -100, -600, 8, 14 },
				{ -20, -420, 7, 12 },
				{ 8, -90, 6, 10 },
				{ 306, -60, 8, 13 },
				{ -606, -620, 8, 13 },
				{ -676, -440, 6, 10 },
			}
		do
			if L.T.roadDistance(p[1], p[2]) > 9 and L.T.lavaDistance(p[1], p[2]) > 10 then
				columns(K, i, p[1], p[2], p[3], p[4])
			end
		end

		temple(K, S.sunkenTemple)
		carvedTombs(K, S.carvedTombs)
		sunkenKing(K, S.sunkenKing)
		obelisks(K)
		for i, c in
			{
				{ 128, 376, 14, 6, 16, 14 },
				{ 214, 640, 70, 6, 15, 12 },
				{ -212, 460, -20, 5, 14, 12 },
				{ -480, 300, 35, 7, 16, 14 },
				{ 590, 380, 5, 6, 15, 13 },
				{ -88, 790, 80, 6, 15, 12 },
				{ 420, 740, -35, 5, 14, 11 },
				{ 460, 262, 60, 5, 14, 11 },
			}
		do
			colonnade(K, `BuriedColonnade_{i}`, c[1], c[2], c[3], c[4], c[5], c[6])
		end

		local env = Env.land(L, K.ctx, K.clear)
		Lava.flows(env, K.out)
		for _, g in (env.groups or {}) :: { { number } } do
			K.keep(g[1], g[2], 9)
		end
		scenes(K, env)

		K.sign(-660, 232, "zone.emberlands.caravanserai")
		K.sign(-320, 88, "area.ashen_ashroad")
		K.sign(-680, -310, "area.ashen_ashroad")
		K.sign(14, 56, "area.ashen_tombs")
		K.sign(-576, 200, "area.ashen_tombs")
		K.sign(120, 30, "area.ashen_lavacitadel")

		-- warm lanterns along the main road and where the ways part, so nobody loses it in the dark
		local posts = WorldKit.buildAt("RoadLanterns", "road", 0, 0, 0, 0)
		for _, p in
			{
				{ -690, 246 },
				{ -610, 196 },
				{ -524, 164 },
				{ -430, 116 },
				{ -290, 96 },
				{ -200, 74 },
				{ -110, 64 },
				{ -40, 38 },
				{ 60, 54 },
				{ 134, 32 },
				{ -26, 160 },
				{ -314, -20 },
				{ -680, -316 },
			}
		do
			WorldKit.lantern(posts.bp, p[1], L.height(p[1], p[2]), p[2], nil, 7, SHOWN)
			K.keep(p[1], p[2], 3)
		end
		table.insert(K.out, posts)

		for _, set in
			{
				{
					name = "BlackRocks",
					swatch = Props.basalt,
					pts = {
						{ -560, -480, 6 },
						{ -660, -660, 6 },
						{ -590, -200, 6 },
						{ -500, -120, 5 },
						{ -190, -80, 6 },
						{ -120, -320, 5 },
						{ -70, -120, 5 },
						{ 330, -70, 6 },
						{ -470, -700, 6 },
						{ -180, -560, 5 },
						{ -240, -180, 5 },
						{ 250, 10, 5 },
						{ 0, -40, 5 },
					},
				},
				{
					name = "SandRocks",
					swatch = Props.sandstone,
					pts = {
						{ -590, 280, 6 },
						{ -330, 260, 5 },
						{ -140, 200, 5.5 },
						{ 100, 210, 6 },
						{ 260, 200, 5 },
						{ 580, 320, 6 },
						{ 520, 620, 6 },
						{ 330, 800, 6 },
						{ 60, 760, 5 },
						{ -190, 840, 6 },
						{ -590, 610, 6 },
						{ -380, 480, 5.5 },
						{ 420, 90, 6 },
						{ 200, 100, 5 },
					},
				},
			}
		do
			local b = WorldKit.buildAt(set.name, "rocks", 0, 0, 0, 0)
			for _, p in set.pts do
				if L.T.roadDistance(p[1], p[2]) > 8 and L.T.lavaDistance(p[1], p[2]) > 10 then
					WorldKit.rock(b.bp, p[1], L.height(p[1], p[2]) - 0.8, p[2], p[3], set.swatch)
					K.keep(p[1], p[2], p[3] + 2)
				end
			end
			table.insert(K.out, b)
		end
	end)
end

return table.freeze({ emberlands = emberlands })
