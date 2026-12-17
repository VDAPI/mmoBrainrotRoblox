--!strict
-- Builds of a land of the open world (Data/Lands): what stands on Mill Vale (Data/Lands/millvale), land-relative like
-- its terrain (Logic/LandTerrain). Pure and deterministic; World/LandWriter builds every Build's shell and detail on
-- the server (a land has no client detail controller yet) and the big trees' shells.
--
--   * Wieś Młyńska: seven thatched cottages round the green facing the well, garden fences, lanterns, the watermill on
--     the west bank with its wheel turning in the river (a flume from the mill), the timber bridge on the road east;
--   * the wayside shrine on the Mill Road, the stone circle on Wilcze Wzgórza, the wolf den (rocks, gnawed bones, no
--     blood), the smugglers' cairn at the trail's end (crates, a lantern on a post, a rope down the rocks);
--   * Krucze Pole: the farmstead (cottage, barn, haystacks, a fenced field with the scarecrow), the ruined watchtower
--     on the south hill, the woodcutter's hut in the oak grove, the fisher's hut and jetty on Młyński Staw;
--   * bridges and the ford where the roads cross the river and the Wolf Brook (Logic/WorldGen/Structures), the trees
--     of the shape's flora (Logic/WorldGen/Flora; clear of the buildings, the bridges and the seam with the city).
-- Also the land's zones (name banners), name signs and respawn points for the writer.

local FarmBuild = require("./FarmBuild")
local Farmland = require("./Farmland")
local Flora = require("./WorldGen/Flora")
local Houses = require("./TownGen/Houses")
local LandTerrain = require("./LandTerrain")
local Palette = require("./TownGen/Palette")
local Structures = require("./WorldGen/Structures")
local WorldKit = require("./WorldGen/Kit")

local o = WorldKit.o

local LandGen = {}

export type Build = WorldKit.Build
export type Sign = { x: number, z: number, rot: number, nameKey: string }
export type Zone = { nameKey: string, rect: { number } } -- land-relative { x1, z1, x2, z2 }
export type Gen = {
	builds: { Build },
	trees: { Flora.TreeInfo },
	signs: { Sign },
	zones: { Zone },
	-- the parts the server builds (shell + detail of every Build but the tree tiles, shell of the tree tiles)
	parts: number,
}

local cache: { [string]: Gen } = {}

-- Points the trees keep off (land-relative x, z, radius).
type Clear = { number }

local function toWorld(x: number, z: number, rot: number, lx: number, lz: number): (number, number)
	return WorldKit.toWorld(x, z, rot, lx, lz)
end

-- The front (-sin rot, -cos rot) of a frame turned `rot` degrees faces the direction (dx, dz).
local function facing(dx: number, dz: number): number
	return math.deg(math.atan2(-dx, -dz))
end

-- Mill Vale -------------------------------------------------------------------------------------------------------

local function millvale(): Gen
	local L = assert(LandTerrain.get("millvale"))
	local T = L.T
	local data = LandTerrain.data("millvale")
	local S = data.sites
	local ground = L.height
	local ctx = WorldKit.new("meadows", ground)
	local out: { Build } = {}
	local clear: { Clear } = {}
	local signs: { Sign } = {}

	-- A name sign by the road near (x, z): the nearest dry, gentle point 3 to 6 studs off the road's edge.
	local function sign(x: number, z: number, nameKey: string)
		local bx, bz, best = x, z, math.huge
		for dx = -30, 30, 2 do
			for dz = -30, 30, 2 do
				local px, pz = x + dx, z + dz
				local rd = T.roadDistance(px, pz)
				local d = dx * dx + dz * dz
				if
					d < best
					and rd >= 3
					and rd <= 6
					and T.streamDistance(px, pz) > 8
					and not L.isWater(px, pz)
					and L.slope(px, pz) < 0.15
				then
					bx, bz, best = px, pz, d
				end
			end
		end
		-- the board faces the road
		local e = 2
		local gx = T.roadDistance(bx + e, bz) - T.roadDistance(bx - e, bz)
		local gz = T.roadDistance(bx, bz + e) - T.roadDistance(bx, bz - e)
		table.insert(signs, { x = bx, z = bz, rot = facing(-gx, -gz), nameKey = nameKey })
	end

	local function keep(x: number, z: number, r: number)
		table.insert(clear, { x, z, r })
	end

	-- A thatched cottage (or a barn: style "craft") of the city generator, front facing `rot`.
	local function cottage(name: string, x: number, z: number, rot: number, w: number, d: number, style: string?): Build
		local bp, at = Houses.build({
			id = name,
			kind = style or "cottage",
			style = style or "cottage",
			x = x,
			z = z,
			w = w,
			d = d,
			rot = rot,
			floors = 1,
			seed = WorldKit.seed(name, x, z),
		}, ground)
		keep(x, z, math.max(w, d) * 0.75 + 4)
		local b: Build = { name = name, bp = bp, at = at, tag = "home" }
		table.insert(out, b)
		return b
	end

	-- A kit prop at a local point of a Build (its model if the kit has one, else the fallback pieces).
	local function prop(b: Build, key: string, lx: number, lz: number, s: number, fallback: (bp: any, y: number) -> ())
		local y = WorldKit.gy(ctx, b, lx, lz)
		b.bp:beginProp(key, lx, y, lz, s, "shell")
		fallback(b.bp, y)
		b.bp:endKit()
	end

	-- A fence from local a to b of a Build: posts every ~4 studs on the ground, two rails.
	local function fence(b: Build, ax: number, az: number, bx: number, bz: number)
		local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
		local n = math.max(1, math.floor(len / 4 + 0.5))
		local prev: { number }? = nil
		for k = 0, n do
			local t = k / n
			local x, z = ax + (bx - ax) * t, az + (bz - az) * t
			local y = WorldKit.gy(ctx, b, x, z)
			b.bp:box(0.4, 3.2, 0.4, x, y + 1.4, z, o(Palette.timber[1], "detail", { col = false }))
			if prev then
				for _, h in { 1.1, 2.3 } do
					b.bp:beam(
						prev[1],
						prev[2] + h,
						prev[3],
						x,
						y + h,
						z,
						0.25,
						o(Palette.timber[2], "detail", { col = false })
					)
				end
			end
			prev = { x, y, z }
		end
	end

	-- the village green ---------------------------------------------------------------------------------------
	local V = S.village
	local green = WorldKit.build(ctx, "VillageGreen", "village", V.x, V.z, 0)
	prop(green, "prop:well", 6, 6, 1, function(bp, y)
		bp:add("cyl", 2.4, 4.4, 4.4, 6, y + 1.2, 6, 0, 0, 90, o(Palette.rubble[1], "shell", { q = true }))
		bp:box(0.4, 4.2, 0.4, 4, y + 3.3, 6, o(Palette.timber[1], "detail"))
		bp:box(0.4, 4.2, 0.4, 8, y + 3.3, 6, o(Palette.timber[1], "detail"))
		bp:box(5.2, 0.4, 2.6, 6, y + 5.5, 6, o(Palette.thatch[1], "detail"))
	end)
	prop(green, "prop:cart", -10, 9, 1, function(bp, y)
		bp:box(4, 1.2, 7, -10, y + 1.6, 9, o(Palette.planks[1], "shell", { q = true }))
	end)
	for i, p in { { -7, -8 }, { -8.5, -6 }, { 12, -9 } } do
		prop(green, if i == 3 then "prop:crate" else "prop:barrel", p[1], p[2], 1, function(bp, y)
			bp:box(2, 2.2, 2, p[1], y + 1.1, p[2], o(Palette.planks[2], "shell", { q = true }))
		end)
	end
	WorldKit.lantern(green.bp, -3, WorldKit.gy(ctx, green, -3, -3), -3, nil, 7, "shell")
	table.insert(out, green)
	keep(V.x, V.z, 16)
	sign(V.x + 48, V.z - 40, "zone.millvale.village")

	-- seven cottages round the green between the roads, fronts to the well
	local angles = { 82, 145, 172, 225, 320, 350, 18 }
	for i, a in angles do
		local r = 50
		local x, z = V.x, V.z
		for _ = 1, 6 do
			x, z = V.x + math.sin(math.rad(a)) * r, V.z - math.cos(math.rad(a)) * r
			if T.roadDistance(x, z) > 9 and T.streamDistance(x, z) > 12 then
				break
			end
			r += 7
		end
		local rot = 180 - a
		local w = 10 + (i % 3) * 1.5
		local b = cottage(`VillageCottage_{i}`, x, z, rot, w, 8 + (i % 2) * 1.5)
		-- a garden fence behind every second cottage
		if i % 2 == 1 then
			fence(b, -w / 2 - 2, 6, -w / 2 - 2, 14)
			fence(b, -w / 2 - 2, 14, w / 2 + 2, 14)
			fence(b, w / 2 + 2, 14, w / 2 + 2, 6)
		end
	end

	-- the watermill and its wheel in the river -------------------------------------------------------------------
	local M = S.mill
	local mill = cottage("Watermill", M.x, M.z, M.rot, 14, 12, "craft")
	-- the river's nearest point and its direction
	local river = data.areas.streams[1].points :: { number }
	local bestD, nx, nz = math.huge, 0, 0
	for k = 1, #river - 3, 2 do
		local ax, az, bx, bz = river[k], river[k + 1], river[k + 2], river[k + 3]
		local vx, vz = bx - ax, bz - az
		local len2 = vx * vx + vz * vz
		local t = math.clamp(((M.x - ax) * vx + (M.z - az) * vz) / len2, 0, 1)
		local px, pz = ax + vx * t, az + vz * t
		local d = math.sqrt((M.x - px) ^ 2 + (M.z - pz) ^ 2)
		if d < bestD then
			bestD, nx, nz = d, px, pz
		end
	end
	-- walk from the mill towards the river until the water starts, the wheel stands 3 studs into it
	local wx, wz = M.x, M.z
	local ux, uz = (nx - M.x) / math.max(bestD, 1), (nz - M.z) / math.max(bestD, 1)
	for step = 0, math.floor(bestD), 1 do
		local px, pz = M.x + ux * step, M.z + uz * step
		wx, wz = px, pz
		if L.water(px, pz) then
			break
		end
	end
	wx, wz = wx + ux * 3, wz + uz * 3
	local waterY = L.water(wx, wz) or 0
	-- the wheel turns about an axle across the river's flow: its frame's X runs along the flow
	-- the frame's X runs from the mill to the river (the axle), the paddles turn about it
	local wheel = WorldKit.buildAt("MillWheel", "village", wx, waterY, wz, math.deg(math.atan2(-uz, ux)))
	do
		local bp = wheel.bp
		local R = 5.5
		bp:add("cyl", 6, 1.6, 1.6, 0, R - 1, 0, 0, 0, 0, o(Palette.timber[3], "shell", { q = true }))
		for k = 0, 11 do
			local a = k * 30
			local cy, cz = R - 1 + math.cos(math.rad(a)) * (R - 0.4), math.sin(math.rad(a)) * (R - 0.4)
			bp:rbox(4.6, 0.3, 1.8, 0, cy, cz, a, 0, 0, o(Palette.planks[k % 3 + 1], "shell", { q = true }))
			bp:rbox(
				0.3,
				R * 0.95,
				0.3,
				-2.1,
				R - 1 + math.cos(math.rad(a)) * R / 2,
				math.sin(math.rad(a)) * R / 2,
				a,
				0,
				0,
				o(Palette.timber[2], "detail", { col = false })
			)
			bp:rbox(
				0.3,
				R * 0.95,
				0.3,
				2.1,
				R - 1 + math.cos(math.rad(a)) * R / 2,
				math.sin(math.rad(a)) * R / 2,
				a,
				0,
				0,
				o(Palette.timber[2], "detail", { col = false })
			)
		end
		-- the flume from the mill's back wall over the wheel
		local back = math.sqrt((wx - M.x) ^ 2 + (wz - M.z) ^ 2)
		local fl = back - 6 -- from the mill's wall (half its depth) to over the wheel
		bp:box(fl, 0.4, 2.4, -fl / 2, 2 * R - 0.4, 0, o(Palette.greyPlanks[1], "shell", { q = true }))
		bp:box(fl, 1, 0.3, -fl / 2, 2 * R, -1.2, o(Palette.greyPlanks[2], "detail", { col = false }))
		bp:box(fl, 1, 0.3, -fl / 2, 2 * R, 1.2, o(Palette.greyPlanks[2], "detail", { col = false }))
		for k = 1, math.floor(fl / 6) do
			bp:box(0.5, 2 * R - 0.4, 0.5, -k * 6, R - 0.6, 1.4, o(Palette.timber[2], "detail", { col = false }))
		end
	end
	table.insert(out, wheel)
	keep(wx, wz, 10)

	-- bridges and the ford (Logic/WorldGen/Structures) -------------------------------------------------------------
	local g: Structures.Ground = {
		height = ground,
		water = L.water,
		roadDistance = T.roadDistance,
		crossings = T.crossings,
		streamLine = T.streamLine,
		streamLevel = T.streamLevel,
	}
	Structures.bridges(ctx, g, out)
	for _, c in T.crossings() do
		keep(c.x, c.z, c.span / 2 + 10)
	end

	-- the wayside shrine on the Mill Road ---------------------------------------------------------------------------
	local sh = WorldKit.build(ctx, "Shrine", "landmark", S.shrine.x, S.shrine.z, S.shrine.rot)
	do
		local bp = sh.bp
		bp:box(1.6, 4.4, 1.6, 0, 2.2, 0, o(Palette.rubble[2], "shell", { q = true }))
		bp:box(2.6, 0.5, 2.6, 0, 4.6, 0, o(Palette.ashlar[1], "shell", { q = true }))
		bp:rbox(2.2, 0.3, 1.7, 0, 5.3, -0.6, 35, 0, 0, o(Palette.shingles[1], "detail"))
		bp:rbox(2.2, 0.3, 1.7, 0, 5.3, 0.6, -35, 0, 0, o(Palette.shingles[1], "detail"))
		bp:box(0.8, 0.9, 0.4, 0, 3.6, -0.85, o(Palette.door[1], "detail"))
		bp:box(
			0.3,
			0.5,
			0.3,
			0,
			3.6,
			-1.05,
			{ c = "#FFC46E", m = "Neon", lod = "detail", col = false, tag = "lamp", jitter = 0 }
		)
		bp:light(0, 3.6, -1.2, "#FFC46E", 10, 0.8, "lamp")
		for k = 0, 4 do
			bp:box(0.5, 0.6, 0.5, -1.6 + k * 0.8, 0.3, -1.6, o(Palette.moss[k % 3 + 1], "detail", { col = false }))
		end
	end
	table.insert(out, sh)
	keep(S.shrine.x, S.shrine.z, 6)

	-- Wilcze Wzgórza: the stone circle, the wolf den, the smugglers' cairn -----------------------------------------
	local sc = WorldKit.build(ctx, "StoneCircle", "landmark", S.stoneCircle.x, S.stoneCircle.z, 0)
	do
		local bp = sc.bp
		for k = 0, 8 do
			local a = math.rad(k * 40 + 7)
			local x, z = math.sin(a) * 10, -math.cos(a) * 10
			local y = WorldKit.gy(ctx, sc, x, z)
			if k == 6 then
				bp:rbox(1.8, 1.4, 5.2, x, y + 0.5, z, 0, k * 40, 80, o(WorldKit.mossyStone, "shell", { q = true }))
			else
				local h = 5 + (k % 3) * 1.3
				bp:rbox(
					1.9,
					h,
					1.3,
					x,
					y + h / 2 - 0.6,
					z,
					(k % 2) * 4 - 2,
					k * 40,
					(k % 3) * 3 - 3,
					o(WorldKit.stone, "shell", { q = true })
				)
				bp:box(1.95, 0.4, 1.35, x, y + h - 0.6, z, o(WorldKit.moss, "detail", { col = false }))
			end
		end
		bp:box(3.4, 1.2, 2.2, 0, WorldKit.gy(ctx, sc, 0, 0) + 0.4, 0, o(WorldKit.darkStone, "shell", { q = true }))
	end
	table.insert(out, sc)
	keep(S.stoneCircle.x, S.stoneCircle.z, 16)
	sign(-480, -565, "zone.millvale.wolfhills")

	local den = WorldKit.build(ctx, "WolfDen", "landmark", S.wolfDen.x, S.wolfDen.z, S.wolfDen.rot)
	do
		local bp = den.bp
		for k = 0, 6 do
			local a = math.rad(k * 52 + 20)
			local x, z = math.sin(a) * 7, -math.cos(a) * 7
			WorldKit.rock(bp, x, WorldKit.gy(ctx, den, x, z) - 0.5, z, 4 + (k % 3) * 1.5)
		end
		local by = WorldKit.gy(ctx, den, 0, 1)
		WorldKit.bones(bp, 0, by, 1, 5, function(lx: number, lz: number): number
			return WorldKit.gy(ctx, den, lx, lz)
		end)
		bp:box(4, 0.3, 3, 0, by + 0.1, -1.5, o(WorldKit.fur, "detail", { col = false }))
	end
	table.insert(out, den)
	keep(S.wolfDen.x, S.wolfDen.z, 12)

	local cairn = WorldKit.build(ctx, "SmugglersCairn", "landmark", S.cairn.x, S.cairn.z, S.cairn.rot)
	do
		local bp = cairn.bp
		for k = 0, 5 do
			local a = math.rad(k * 60)
			WorldKit.rock(bp, math.sin(a) * 2, WorldKit.gy(ctx, cairn, 0, 0) + (k % 2) * 1.2, -math.cos(a) * 2, 2.2)
		end
		WorldKit.rock(bp, 0, WorldKit.gy(ctx, cairn, 0, 0) + 2.2, 0, 1.8)
		WorldKit.lantern(bp, 4, WorldKit.gy(ctx, cairn, 4, 0), 0, "#9FD0FF", 6, "shell")
		for i, p in { { -4, 3 }, { -5.5, 1.5 }, { -3, 5 } } do
			prop(cairn, if i == 2 then "prop:barrel" else "prop:crate", p[1], p[2], 1, function(b2, y)
				b2:box(2, 2, 2, p[1], y + 1, p[2], o(Palette.planks[i], "shell", { q = true }))
			end)
		end
		-- a knotted rope down the rocks behind the cairn (the smugglers' way on)
		local ry = WorldKit.gy(ctx, cairn, 0, 8)
		bp:beam(0, ry + 0.3, 6, 0, ry + 9, 11, 0.25, o(WorldKit.rope, "detail", { col = false }))
	end
	table.insert(out, cairn)
	keep(S.cairn.x, S.cairn.z, 10)

	-- Krucze Pole: the farmstead and the field ---------------------------------------------------------------------
	local F = S.farm
	local house = cottage("FarmHouse", F.x, F.z, F.rot, 12, 9)
	local bx, bz = toWorld(F.x, F.z, F.rot, 21, 10)
	cottage("FarmBarn", bx, bz, F.rot + 90, 14, 10, "craft")
	for k = 0, 2 do
		prop(house, "prop:haystack", -12 + k * 3.5, 12 + (k % 2) * 2, 1.4, function(bp, y)
			bp:add(
				"ball",
				3.2,
				3,
				3.2,
				-12 + k * 3.5,
				y + 1.3,
				12 + (k % 2) * 2,
				0,
				0,
				0,
				o(Palette.thatch[k % 3 + 1], "shell", { q = true })
			)
		end)
	end
	sign(300, 45, "zone.millvale.crowfield")
	local field = WorldKit.build(ctx, "CrowField", "field", S.scarecrow.x, S.scarecrow.z, S.scarecrow.rot)
	do
		fence(field, -26, -18, 26, -18)
		fence(field, 26, -18, 26, 18)
		fence(field, 26, 18, -26, 18)
		fence(field, -26, 18, -26, 4)
		prop(field, "prop:scarecrow", 0, 0, 1, function(bp, y)
			bp:box(0.4, 5, 0.4, 0, y + 2.5, 0, o(Palette.timber[1], "shell", { q = false }))
			bp:box(4, 0.3, 0.3, 0, y + 3.8, 0, o(Palette.timber[1], "detail"))
			bp:add("ball", 1.2, 1.2, 1.2, 0, y + 5.2, 0, 0, 0, 0, o(WorldKit.straw, "detail"))
		end)
		for row = -3, 3 do
			local y = WorldKit.gy(ctx, field, 0, row * 4.5)
			field.bp:box(46, 0.5, 1.6, 0, y + 0.15, row * 4.5, o(WorldKit.straw, "detail", { col = false }))
		end
		WorldKit.life(ctx, "perch", S.scarecrow.x, field.at.y + 5.6, S.scarecrow.z)
	end
	table.insert(out, field)
	keep(S.scarecrow.x, S.scarecrow.z, 32)

	-- the ruined watchtower on the south hill ---------------------------------------------------------------------
	local W = S.watchtower
	local tower = WorldKit.build(ctx, "Watchtower", "landmark", W.x, W.z, W.rot)
	do
		local bp = tower.bp
		prop(tower, "prop:ruin", 0, 0, 1.3, function(b2, y)
			b2:box(9, 9, 1.5, 0, y + 4.5, -4, o(Palette.rubble[1], "shell", { q = true }))
			b2:box(1.5, 6, 9, -4, y + 3, 0, o(Palette.rubble[2], "shell", { q = true }))
		end)
		for k = 0, 5 do
			local a = math.rad(k * 61 + 15)
			local x, z = math.sin(a) * 9, -math.cos(a) * 9
			bp:rbox(
				2.6,
				1.2,
				1.8,
				x,
				WorldKit.gy(ctx, tower, x, z) + 0.4,
				z,
				0,
				k * 33,
				8,
				o(Palette.rubble[k % 3 + 1], "shell", { q = true })
			)
		end
		WorldKit.lantern(bp, 6, WorldKit.gy(ctx, tower, 6, 6), 6, nil, 6, "shell")
	end
	table.insert(out, tower)
	keep(W.x, W.z, 16)

	-- the woodcutter and the fisher ------------------------------------------------------------------------------
	local wc = cottage("WoodcutterHut", S.woodcutter.x, S.woodcutter.z, S.woodcutter.rot, 9, 7)
	prop(wc, "prop:woodpile", 7, 2, 1, function(bp, y)
		bp:box(4, 2.6, 2.2, 7, y + 1.3, 2, o(Palette.timber[4], "shell", { q = true }))
	end)
	for k = 0, 3 do
		local x, z = -8 + k * 2.6, 8 + (k % 2) * 2
		local y = WorldKit.gy(ctx, wc, x, z)
		wc.bp:add("cyl", 1, 1.6, 1.6, x, y + 0.4, z, 0, 0, 90, o(WorldKit.bark, "detail"))
	end

	local fh = cottage("FisherHut", S.fisher.x, S.fisher.z, S.fisher.rot, 9, 7)
	do
		-- the jetty from the shore towards the pond's middle
		local lake = data.areas.lakes[1]
		local jx, jz = lake.x - S.fisher.x, lake.z - S.fisher.z
		local len = math.sqrt(jx * jx + jz * jz)
		local ux2, uz2 = jx / len, jz / len
		local sx, sz = S.fisher.x, S.fisher.z
		for step = 0, math.floor(len) do
			sx, sz = S.fisher.x + ux2 * step, S.fisher.z + uz2 * step
			if L.water(sx, sz) then
				break
			end
		end
		sx, sz = sx - ux2 * 4, sz - uz2 * 4
		local jetty = WorldKit.buildAt(
			"Jetty",
			"village",
			sx,
			(L.water(sx + ux2 * 8, sz + uz2 * 8) or 0) + 1.2,
			sz,
			facing(ux2, uz2)
		)
		local bp = jetty.bp
		bp:box(4, 0.4, 18, 0, 0, -9, o(Palette.greyPlanks[1], "shell", { q = true }))
		for k = 0, 3 do
			for _, side in { -1, 1 } do
				bp:add(
					"cyl",
					5,
					0.6,
					0.6,
					side * 1.8,
					-2.2,
					-2 - k * 5,
					0,
					0,
					90,
					o(WorldKit.bark, "detail", { col = false })
				)
			end
		end
		bp:box(1.6, 0.6, 4, 2.4, -0.4, -16, o(Palette.planks[3], "detail", { col = false })) -- the boat
		table.insert(out, jetty)
		keep(sx + ux2 * 9, sz + uz2 * 9, 12)
	end
	keep(fh.at.x, fh.at.z, 8)

	-- lanterns along the roads where they meet, the stones of the Wolf Brook's banks ------------------------------
	local posts = WorldKit.buildAt("RoadLanterns", "road", 0, 0, 0, 0)
	for _, p in { { 108, -700 }, { -255, -700 }, { -505, -535 }, { -150, -248 }, { 380, 112 }, { -330, -30 } } do
		WorldKit.lantern(posts.bp, p[1], ground(p[1], p[2]), p[2], nil, 6, "shell")
	end
	table.insert(out, posts)

	-- rocks on Wilcze Wzgórza and along the south hills
	local rocks = WorldKit.buildAt("Rocks", "rocks", 0, 0, 0, 0)
	for _, p in
		{
			{ -640, -520, 4 },
			{ -575, -600, 3 },
			{ -700, -600, 5 },
			{ -540, -420, 3 },
			{ -680, -440, 4 },
			{ -470, -640, 3.5 },
			{ 250, 560, 4 },
			{ 420, 520, 5 },
			{ -200, 600, 4 },
			{ 600, 330, 4.5 },
			{ 560, -540, 4 },
		}
	do
		WorldKit.rock(rocks.bp, p[1], ground(p[1], p[2]) - 0.6, p[2], p[3])
		keep(p[1], p[2], p[3] + 2)
	end
	table.insert(out, rocks)

	-- the farmland between the seam and the village (owner 2026-12-17; Data/Farmland, Logic/FarmBuild): crop strips,
	-- hedges with their oaks, two hamlets and a farmstead; every piece is a server part here, so the lean set
	local function farmFree(x: number, z: number): boolean
		return T.roadDistance(x, z) > 3 and T.streamDistance(x, z) > 4 and not L.isWater(x, z)
	end
	for _, b in
		FarmBuild.all("millvale", ground, true, {
			tags = { field = "field", home = "home", yard = "village" },
			lean = true,
			free = farmFree,
			rows = function(x: number, z: number): boolean
				if T.roadDistance(x, z) < 40 then
					return true
				end
				for _, site in Farmland.sites("millvale", true) do
					if (x - site.x) ^ 2 + (z - site.z) ^ 2 < 75 * 75 then
						return true
					end
				end
				return false
			end,
		})
	do
		table.insert(out, b :: any)
	end
	local strips = Farmland.strips("millvale", true)
	for _, site in Farmland.sites("millvale", true) do
		keep(site.x, site.z, if site.kind == "hamlet" then 52 else 40)
	end

	-- trees ------------------------------------------------------------------------------------------------------
	local half = L.half
	local seamZ = -half
	local function clearOf(x: number, z: number, extra: number): boolean
		if z < seamZ + 70 then
			return false -- the seam with the city: its cuttings, the river's ravine and the bank stay bare
		end
		for _, c in clear do
			local r = c[3] + extra
			if (x - c[1]) ^ 2 + (z - c[2]) ^ 2 < r * r then
				return false
			end
		end
		for _, st in strips do
			if Farmland.onStrip(st, x, z, 4 + extra) then
				return false
			end
		end
		return true
	end
	local floraGround: Flora.Ground = {
		height = ground,
		themeAt = T.themeAt,
		isWater = L.isWater,
		slope = L.slope,
		roadDistance = T.roadDistance,
		streamDistance = T.streamDistance,
		lakeDistance = T.lakeDistance,
		marshWeight = T.marshWeight,
		inside = T.inside,
	}
	local tiles, trees = Flora.forest({
		ctx = ctx,
		ground = floraGround,
		rules = data.shape.flora,
		default = data.shape.defaultTheme,
		seed = data.shape.seed,
		half = half,
		clear = clearOf,
		rimTrees = data.shape.rimTrees,
	})
	for _, b in tiles do
		table.insert(out, b :: any)
	end

	local parts = 0
	for _, b in out do
		parts += b.bp.shell
		if b.tag ~= "trees" then
			parts += b.bp.detail
		end
	end
	return {
		builds = out,
		trees = trees,
		signs = signs,
		zones = {
			{ nameKey = "zone.millvale.village", rect = { -330, -390, -130, -190 } },
			{ nameKey = "zone.millvale.wolfhills", rect = { -760, -760, -400, -380 } },
			{ nameKey = "zone.millvale.crowfield", rect = { 230, -20, 560, 260 } },
			{ nameKey = "zone.millvale.millpond", rect = { -580, 220, -240, 520 } },
		},
		parts = parts,
	}
end

local GENERATORS: { [string]: () -> Gen } = {
	millvale = millvale,
}

-- The Builds of a land (nil for an id without a generator). Cached.
function LandGen.get(id: string): Gen?
	local cached = cache[id]
	if cached then
		return cached
	end
	local fn = GENERATORS[id]
	if not fn then
		return nil
	end
	local gen = fn()
	cache[id] = gen
	return gen
end

return LandGen
