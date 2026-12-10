--!strict
-- Street furniture of the city (S21, MIASTO.md §7): market stalls, the fountain, wells, the pillory, the quest board,
-- the cemetery and (S124) the Hall of Fame by the town hall. One Build per object. Pure.

local Blueprint = require("./Blueprint")
local Classes = require("../../Data/Classes")
local Fill = require("./Fill")
local KitSeat = require("../KitSeat")
local Leaderboards = require("../../Data/Leaderboards")
local Palette = require("./Palette")
local Parts = require("./Parts")
local Structures = require("./Structures")
local Town = require("../../Data/Town")
local TownGeom = require("../TownGeom")

type BP = Blueprint.Blueprint
type Build = Structures.Build
type Ground = (x: number, z: number) -> number

local o = Parts.o

local Props = {}

-- The pillory stands on the free east side of the market square (checked in tests/town.spec.luau).
Props.PILLORY = { x = 72, z = -42 }

local STONE = Palette.ashlar[1]
local BRONZE = { c = "#5E7A66", m = "Metal" }

-- Ring of `n` stone blocks around the origin of the current frame (wells, the fountain basin).
local function ring(
	bp: BP,
	n: number,
	r: number,
	h: number,
	thick: number,
	y: number,
	sw: Palette.Swatch,
	lod: Blueprint.Lod
)
	local side = 2 * (r + thick / 2) * math.tan(math.pi / n) + 0.1
	for i = 0, n - 1 do
		local a = i * 360 / n
		local ra = math.rad(a)
		bp:rbox(side, h, thick, math.sin(ra) * r, y + h / 2, math.cos(ra) * r, 0, a, 0, o(sw, lod, { q = true }))
	end
end

-- Gable roof of two plates over local X (ridge along X at height y, half depth hd, plate width w).
local function smallRoof(
	bp: BP,
	w: number,
	hd: number,
	y: number,
	pitch: number,
	sw: Palette.Swatch,
	lod: Blueprint.Lod?
)
	local p = math.rad(pitch)
	local len = hd / math.cos(p) + 0.4
	for _, s in { -1, 1 } do
		bp:rbox(w, 0.3, len, 0, y - math.sin(p) * len / 2, s * math.cos(p) * len / 2, s * pitch, 0, 0, o(sw, lod))
	end
end

local GOODS: { [string]: { string } } = {
	stall_bread = { "#B07A3A", "#C8924A", "#8E5A2A" },
	stall_cloth = { "#6B3E6B", "#3E5A7A", "#A8843A", "#7A2A22", "#E0D6C0" },
	stall_pottery = { "#9A5A3E", "#B8784A", "#7A4A30", "#C8B8A0" },
	stall_fish = { "#8A9AA8", "#6E7E8C", "#A8B4BC" },
	stall_merchant = { "#5AA060", "#A04A8A", "#4A7AC0", "#C8A040" },
	stall_backpacker = { "#6B5038", "#5A4632", "#7A6A4A" },
}

-- Market stall: counter toward the customers (local -Z) inside the 10x5 footprint of Data/Town, the awning runs
-- back over the vendor, who stands behind the counter at local z = +6 (Data/Town npcs), between crates.
local function stall(st: any, ground: Ground): Build
	local bp = Blueprint.new(math.floor(st.x * 7 + st.z * 13) % 99991 + 11)
	local y0 = ground(st.x, st.z)
	local wood = Palette.pick(bp.rng, Palette.planks)
	local timber = Palette.timber[1]
	local zc = -1.3 -- counter centre
	-- W12: the bread stall is the painted fruit stand (Data/Kit "prop:stallFruit"), goods and all; the lantern stays
	local fruit = st.id == "stall_bread"
	if fruit then
		bp:beginKit("prop:stallFruit", 0, 0, 2.4, 1, "shell")
	end
	-- posts: front lower, back higher
	for _, x in { -4.6, 4.6 } do
		bp:box(0.45, 7.2, 0.45, x, 3.6, -2.6, o(timber, "shell", { q = true }))
		bp:box(0.45, 8.6, 0.45, x, 4.3, 7.4, o(timber, "shell", { q = true }))
		bp:beam(x, 7.2, -2.6, x, 8.6, 7.4, 0.35, o(timber))
	end
	bp:box(9, 3, 2.2, 0, 1.5, zc, o(wood, "shell", { q = true }))
	bp:box(9.4, 0.3, 2.6, 0, 3.1, zc - 0.2, o(Palette.planks[4]))
	-- striped awning in the stall colour and cream
	local depth = 10
	local ang = math.deg(math.atan2(1.4, depth))
	for i = 0, 4 do
		local x = -4.8 + (i + 0.5) * 9.6 / 5
		local c = if i % 2 == 0 then st.color else "#E2D6BC"
		bp:rbox(9.6 / 5 + 0.02, 0.18, depth + 0.8, x, 8.05, 2.4, -ang, 0, 0, { c = c, m = "Fabric", lod = "shell" })
		bp:add("wedge", 0.1, 0.8, 9.6 / 5, x, 7, -2.85, 0, 90, 180, { c = c, m = "Fabric", lod = "detail" })
	end
	-- goods on the counter (y 3.25 = counter top)
	local cols = GOODS[st.id] or GOODS.stall_merchant
	local rng = bp.rng
	if st.id == "stall_cloth" then
		for i = 0, 5 do
			local c = cols[i % #cols + 1]
			bp:add("cyl", 2.6, 0.9, 0.9, -3.4 + i * 1.35, 3.7, zc, 0, 90, 0, { c = c, m = "Fabric", lod = "detail" })
		end
		for i = 0, 2 do
			bp:box(1.6, 3.2, 0.1, -3 + i * 3, 6.2, 7.3, { c = cols[(i + 2) % #cols + 1], m = "Fabric", lod = "detail" })
		end
	elseif st.id == "stall_pottery" then
		for i = 0, 6 do
			local h = rng:float(0.9, 1.8)
			local d = rng:float(0.8, 1.3)
			local c = cols[rng:int(1, #cols)]
			bp:add("cyl", h, d, d, -3.6 + i * 1.2, 3.25 + h / 2, zc, 0, 0, 90, { c = c, m = "Slate", lod = "detail" })
			bp:add(
				"ball",
				d * 1.25,
				h * 0.7,
				d * 1.25,
				-3.6 + i * 1.2,
				3.25 + h * 0.45,
				zc,
				0,
				0,
				0,
				{ c = c, m = "Slate", lod = "fine" }
			)
		end
	elseif st.id == "stall_fish" then
		bp:box(7, 0.5, 1.8, 0, 3.5, zc, { c = "#C8D8E0", m = "Ice", lod = "detail" })
		for i = 0, 5 do
			bp:rbox(
				1.6,
				0.35,
				0.6,
				-2.8 + i * 1.1,
				3.9,
				zc + rng:float(-0.4, 0.4),
				0,
				rng:float(-30, 30),
				0,
				{ c = cols[rng:int(1, #cols)], m = "SmoothPlastic", lod = "fine" }
			)
		end
		Parts.barrel(bp, 3.6, 0, 6.6)
	elseif st.id == "stall_bread" then
		for i = 0, 7 do
			local c = cols[rng:int(1, #cols)]
			bp:add(
				"ball",
				1,
				0.6,
				1.5,
				-3.6 + i * 1.05,
				3.55,
				zc + rng:float(-0.4, 0.4),
				0,
				rng:float(-30, 30),
				0,
				{ c = c, m = "SmoothPlastic", lod = "detail" }
			)
		end
		for _, x in { -3.4, 3.4 } do
			bp:add("cyl", 1.2, 2, 2, x, 0.6, 6.4, 0, 0, 90, { c = "#8A6A40", m = "Fabric", lod = "detail" })
		end
	elseif st.id == "stall_backpacker" then
		for i = 0, 3 do
			bp:add(
				"ball",
				1.7,
				2.1,
				1.3,
				-3 + i * 2,
				4.3,
				zc,
				0,
				0,
				0,
				{ c = cols[rng:int(1, #cols)], m = "Leather", lod = "detail" }
			)
		end
		for _, x in { -3.4, 3.4 } do
			bp:add("cyl", 0.5, 1.6, 1.6, x, 0.25, 6.4, 0, 0, 90, { c = "#A08A5A", m = "Fabric", lod = "fine" })
		end
	else
		for i = 0, 5 do
			local c = cols[i % #cols + 1]
			bp:add(
				"cyl",
				1.1,
				0.6,
				0.6,
				-3 + i * 1.2,
				3.8,
				zc,
				0,
				0,
				90,
				{ c = c, m = "Glass", lod = "detail", t = 0.15 }
			)
		end
	end
	-- crates beside the vendor
	Parts.crate(bp, -3.5, 0, 6.8, 1.6)
	Parts.crate(bp, 3.5, 0, 7, 1.5)
	Parts.crate(bp, 3.5, 1.5, 7, 1.1)
	if fruit then
		bp:endKit()
	end
	-- owner 2026-10-20: livelier stalls: a valance in the stall colour with a scalloped edge along the front, bunting of
	-- the stall's and two festive colours under it, a painted sign board over the counter and a flag on the right post
	local festive = { st.color, "#F2E2B0", "#C8402E", "#2F6FB0", "#E0A030" }
	bp:box(9.8, 0.9, 0.2, 0, 7.4, -2.95, { c = st.color, m = "Fabric", lod = "detail" })
	for i = 0, 5 do
		local x = -4.1 + i * 1.64
		bp:add("wedge", 0.12, 0.7, 1.2, x, 6.65, -2.95, 0, 90, 180, {
			c = festive[i % #festive + 1],
			m = "Fabric",
			lod = "detail",
		})
	end
	bp:box(4.2, 1.4, 0.2, 0, 5.2, -2.7, { c = "#6B4A2E", m = "Wood", lod = "detail" })
	bp:box(3.6, 0.9, 0.22, 0, 5.2, -2.72, { c = st.color, m = "SmoothPlastic", lod = "detail" })
	bp:box(0.25, 2.2, 0.25, 4.6, 8.8, 7.4, o(timber, "detail"))
	bp:rbox(0.08, 1.2, 1.8, 4.6, 9.3, 6.5, 0, 0, 0, { c = st.color, m = "Fabric", lod = "detail", tag = "flag" })
	-- hanging lantern
	bp:box(0.8, 1, 0.8, 0, 6.3, -2.4, { c = "#FFD08A", m = "Neon", lod = "detail", t = 0.2, tag = "lamp" })
	bp:light(0, 6.3, -2.4, "#FFB860", 12, 0.6, "lamp")
	return { name = st.id, bp = bp, at = { x = st.x, y = y0, z = st.z, rot = st.rot }, tag = "stall" }
end

-- Fountain: octagonal basin, two bowls on a column and a bronze knight with a raised sword; benches around.
local function fountain(city: any, ground: Ground): Build
	local fx, fz = city.fountain[1], city.fountain[2]
	local bp = Blueprint.new(4242)
	local y0 = ground(fx, fz)
	local light = Palette.ashlar[3]
	bp:add("cyl", 0.6, 17, 17, 0, 0, 0, 0, 0, 90, o(STONE, "shell", { q = true }))
	ring(bp, 8, 6.6, 2.2, 1, 0.2, STONE, "shell")
	ring(bp, 8, 6.6, 0.35, 1.5, 2.4, light, "detail")
	bp:add(
		"cyl",
		0.2,
		13,
		13,
		0,
		1.7,
		0,
		0,
		0,
		90,
		{ c = "#3E6A8A", m = "Glass", lod = "detail", t = 0.25, col = false, tag = "water" }
	)
	bp:add("cyl", 4, 2, 2, 0, 2.2, 0, 0, 0, 90, o(STONE, "shell", { q = true }))
	bp:add("cyl", 0.8, 6, 6, 0, 4.5, 0, 0, 0, 90, o(light))
	bp:add(
		"cyl",
		0.15,
		5.3,
		5.3,
		0,
		4.95,
		0,
		0,
		0,
		90,
		{ c = "#4E7A9A", m = "Glass", lod = "detail", t = 0.25, tag = "water" }
	)
	bp:add("cyl", 2.5, 1, 1, 0, 6.2, 0, 0, 0, 90, o(STONE))
	bp:add("cyl", 0.5, 2.6, 2.6, 0, 7.5, 0, 0, 0, 90, o(light))
	-- the knight (W12: an asset kit slot, Data/Kit "landmark:fountainStatue": the Lady with the Thorn)
	bp:beginKit("landmark:fountainStatue", 0, 7.75, 0, 1, "detail")
	bp:box(1.3, 2.4, 0.8, 0, 9, 0, o(BRONZE))
	bp:box(0.5, 1.6, 0.6, -0.35, 7.5 + 0.3, 0, o(BRONZE, "fine"))
	bp:box(0.5, 1.6, 0.6, 0.35, 7.5 + 0.3, 0, o(BRONZE, "fine"))
	bp:add("ball", 0.95, 1.05, 0.95, 0, 10.75, 0, 0, 0, 0, o(BRONZE))
	bp:beam(0.6, 9.8, 0, 1.1, 13.6, -0.2, 0.25, o(BRONZE))
	bp:add("cyl", 0.2, 1.6, 1.6, -0.75, 9, -0.2, 0, 90, 0, o(BRONZE, "fine"))
	bp:endKit()
	-- streams from the upper bowl
	for i = 0, 3 do
		local ra = math.rad(i * 90 + 45)
		bp:box(
			0.7,
			2.9,
			0.15,
			math.sin(ra) * 3.1,
			3.3,
			math.cos(ra) * 3.1,
			{ c = "#9AC0D8", m = "Glass", lod = "detail", t = 0.5, tag = "water" }
		)
	end
	for i = 0, 3 do
		local a = i * 90 + 45
		local ra = math.rad(a)
		Parts.bench(
			bp,
			math.sin(ra) * 11.5,
			ground(fx + math.sin(ra) * 11.5, fz + math.cos(ra) * 11.5) - y0,
			math.cos(ra) * 11.5,
			a,
			4.5
		)
	end
	return { name = "Fountain", bp = bp, at = { x = fx, y = y0, z = fz, rot = 0 }, tag = "fountain" }
end

-- Draw well with a winch under a little shingle roof.
function Props.well(bp: BP, x: number, y: number, z: number, ry: number)
	bp:push(x, y, z, 0, ry, 0)
	-- W12: the whole well is one asset kit slot (Data/Kit "prop:well": the painted draw well)
	bp:beginKit("prop:well", 0, 0, 0, 1, "shell")
	ring(bp, 8, 2.3, 2.4, 0.8, 0, Palette.rubble[1], "shell")
	bp:add("cyl", 0.2, 3.8, 3.8, 0, 1.6, 0, 0, 0, 90, { c = "#1E2A30", m = "Glass", lod = "detail", col = false })
	for _, s in { -1, 1 } do
		bp:box(0.5, 6.2, 0.5, s * 2.7, 3.1, 0, o(Palette.timber[1], "shell", { q = true }))
	end
	bp:add("cyl", 4.8, 0.6, 0.6, 0, 4.6, 0, 0, 0, 0, o(Palette.timber[2]))
	bp:beam(2.95, 4.6, 0, 3.4, 4.1, 0.6, 0.18, o(Palette.metal[1], "fine"))
	bp:box(0.08, 1.7, 0.08, 0, 3.7, 0, { c = "#8A7A5A", m = "Fabric", lod = "fine" })
	bp:add("cyl", 0.9, 0.9, 0.9, 0, 2.6, 0, 0, 0, 90, o(Palette.planks[1], "fine"))
	smallRoof(bp, 6.4, 2.2, 7.3, 32, Palette.shingles[1], "detail")
	bp:endKit()
	bp:pop()
end

local function well(p: { number }, i: number, ground: Ground): Build
	local bp = Blueprint.new(700 + i)
	local y0 = KitSeat.seat(ground, p[1], p[2], KitSeat.WELL) -- 2026-11-01: on the drawn ground (Logic/KitSeat)
	Props.well(bp, 0, 0, 0, bp.rng:float(0, 90))
	return { name = "Well" .. i, bp = bp, at = { x = p[1], y = y0, z = p[2], rot = 0 }, tag = "well" }
end

-- Pillory (pregierz): a stone column on steps with iron rings and a little executioner on top.
local function pillory(ground: Ground): Build
	local P = Props.PILLORY
	local bp = Blueprint.new(1717)
	local y0 = ground(P.x, P.z)
	bp:beginProp("prop:pillory", 0, 0, 0, 1, "shell") -- 2026-12-08: Blender pillory (Data/Kit), its steps kept for collision
	for i = 0, 2 do
		bp:box(5 - i * 1.1, 0.6, 5 - i * 1.1, 0, 0.3 + i * 0.6, 0, o(STONE, "shell", { q = true }))
	end
	bp:add("cyl", 9, 1.5, 1.5, 0, 1.8 + 4.5, 0, 0, 0, 90, o(STONE, "shell", { q = true }))
	bp:box(2.2, 0.6, 2.2, 0, 11.1, 0, o(Palette.ashlar[3]))
	for _, s in { -1, 1 } do
		bp:add("cyl", 0.2, 1.1, 1.1, s * 0.8, 5, 0, 0, 0, 0, o(Palette.metal[1], "fine"))
	end
	bp:box(0.9, 1.6, 0.6, 0, 12.2, 0, o(BRONZE))
	bp:add("ball", 0.7, 0.75, 0.7, 0, 13.4, 0, 0, 0, 0, o(BRONZE))
	bp:beam(0.4, 12.6, 0, 0.6, 15, 0, 0.2, o(BRONZE))
	bp:endKit()
	return { name = "Pillory", bp = bp, at = { x = P.x, y = y0, z = P.z, rot = 0 }, tag = "pillory" }
end

-- Quest board: a roofed notice board full of pinned notes, with a lantern.
local function questBoard(city: any, ground: Ground): Build
	local s = city.npcs.questboard
	local bp = Blueprint.new(9090)
	local y0 = ground(s.x, s.z)
	local timber = Palette.timber[2]
	-- 2026-12-08: the whole board is one Blender kit slot (Data/Kit); the lantern's glow stays from the pieces
	bp:beginProp("prop:questBoard", 0, 0, -0.1, 1, "shell")
	for _, x in { -3.4, 3.4 } do
		bp:box(0.6, 7.4, 0.6, x, 3.7, 0, o(timber, "shell", { q = true }))
	end
	bp:box(6.6, 4.2, 0.4, 0, 4.1, 0, o(Palette.planks[2], "shell", { q = true }))
	bp:box(7.2, 0.4, 0.6, 0, 6.35, 0, o(timber))
	bp:box(7.2, 0.4, 0.6, 0, 1.9, 0, o(timber))
	smallRoof(bp, 8, 1.4, 8.1, 30, Palette.shingles[2], "detail")
	local rng = bp.rng
	for i = 0, 8 do
		local x = -2.6 + (i % 5) * 1.3 + rng:float(-0.2, 0.2)
		local y = if i < 5 then 5 else 3.4
		local c = if rng:chance(0.6) then "#E6DAC0" else "#D2C098"
		bp:rbox(
			1,
			1.3,
			0.05,
			x,
			y + rng:float(-0.2, 0.2),
			-0.24,
			0,
			0,
			rng:float(-8, 8),
			{ c = c, m = "SmoothPlastic", lod = "fine" }
		)
		bp:box(0.15, 0.15, 0.08, x, y + 0.5, -0.28, { c = "#8A2A22", m = "SmoothPlastic", lod = "fine" })
	end
	bp:box(0.2, 0.2, 1.6, 3.4, 6.8, -0.9, o(Palette.metal[1]))
	bp:box(0.7, 0.9, 0.7, 3.4, 6, -1.6, { c = "#FFD08A", m = "Neon", lod = "detail", t = 0.2, tag = "lamp" })
	bp:endKit()
	bp:light(3.4, 6, -1.6, "#FFB860", 14, 0.7, "lamp")
	return { name = "QuestBoard", bp = bp, at = { x = s.x, y = y0, z = s.z, rot = s.facing }, tag = "questboard" }
end

-- Cemetery: a low stone wall with a roofed gate toward the temple, rows of headstones and crosses, old yews and a
-- small crypt.
local function cemetery(city: any, ground: Ground): Build
	local poly = city.cemetery
	local cx, cz = Fill.centroid(poly)
	local y0 = ground(cx, cz)
	local bp = Blueprint.new(6660)
	local rng = bp.rng
	local lp = Fill.localPoly(poly, cx, cz)
	-- the gate goes into the edge closest to the temple
	local tx, tz = 0, 0
	for _, sp in city.specials do
		if sp.kind == "temple" then
			tx, tz = sp.x - cx, sp.z - cz
		end
	end
	local gateEdge, best = 1, math.huge
	for i, a in lp do
		local b = lp[i % #lp + 1]
		local d = (((a[1] + b[1]) / 2 - tx) ^ 2 + ((a[2] + b[2]) / 2 - tz) ^ 2)
		if d < best then
			best, gateEdge = d, i
		end
	end
	local wall = Palette.rubble[2]
	for i, a in lp do
		local b = lp[i % #lp + 1]
		local dx, dz = b[1] - a[1], b[2] - a[2]
		local len = math.sqrt(dx * dx + dz * dz)
		local ry = math.deg(math.atan2(-dz, dx))
		local spans = { { 0, len } }
		if i == gateEdge then
			spans = { { 0, len / 2 - 3 }, { len / 2 + 3, len } }
		end
		for _, sp in spans do
			local l = sp[2] - sp[1]
			local t = (sp[1] + sp[2]) / 2 / len
			local mx, mz = a[1] + dx * t, a[2] + dz * t
			local gy = ground(cx + mx, cz + mz) - y0
			bp:rbox(l + 1, 2.6, 1, mx, gy + 0.9, mz, 0, ry, 0, o(wall, "shell", { q = true }))
			bp:rbox(l + 1.2, 0.3, 1.3, mx, gy + 2.35, mz, 0, ry, 0, o(Palette.slate[1]))
		end
		if i == gateEdge then
			local mx, mz = a[1] + dx / 2, a[2] + dz / 2
			local gy = ground(cx + mx, cz + mz) - y0
			bp:push(mx, gy, mz, 0, ry, 0)
			for _, s in { -1, 1 } do
				bp:box(0.6, 6, 0.6, s * 3, 3, 0, o(Palette.timber[1], "shell", { q = true }))
			end
			smallRoof(bp, 7.6, 1.6, 7.2, 35, Palette.shingles[1], "detail")
			bp:pop()
		end
	end
	-- graves on a loose grid, all facing the same way like old rows
	local pts = Fill.scatter(lp, rng, 6.5, 4)
	local graves = 0
	local yews = 0
	for k, p in pts do
		local x, z = p[1], p[2]
		local gy = ground(cx + x, cz + z) - y0
		if k % 17 == 5 and yews < 4 then
			yews += 1
			Parts.tree(bp, x, gy, z, "yew", 1.2, "shell")
		elseif graves < 80 then
			graves += 1
			local tilt, lean = rng:float(-6, 6), rng:float(-4, 4)
			local stone = { c = bp:jitter("#8A857C", 0.1), m = if rng:chance(0.5) then "Limestone" else "Slate" }
			local r = rng:next()
			-- 2026-12-08: a grave (stone, mound) is one Blender kit slot (Data/Kit), its foot in the middle from the
			-- stone's back to the mound's end; headstone, stele or wooden marker as the generator rolled it
			bp:beginProp(
				if r < 0.45 then "prop:graveStone" elseif r < 0.75 then "prop:graveStele" else "prop:graveWood",
				x,
				gy,
				z + 1.25,
				1,
				"detail"
			)
			if r < 0.45 then
				bp:rbox(1.6, 2.2, 0.45, x, gy + 1.1, z, lean, 0, tilt, o(stone))
				bp:add("cyl", 0.45, 1.6, 1.6, x, gy + 2.2, z, lean, 90, tilt, o(stone, "fine"))
			elseif r < 0.75 then
				bp:rbox(0.45, 3, 0.45, x, gy + 1.5, z, lean, 0, tilt, o(stone))
				bp:rbox(1.8, 0.45, 0.45, x, gy + 2.2, z, lean, 0, tilt, o(stone))
			else
				local wood = Palette.pick(rng, Palette.greyPlanks)
				bp:rbox(0.3, 2.6, 0.3, x, gy + 1.3, z, lean, 0, tilt, o(wood))
				bp:rbox(1.5, 0.3, 0.3, x, gy + 1.9, z, lean, 0, tilt, o(wood))
			end
			bp:box(1.6, 0.35, 2.8, x, gy + 0.1, z + 1.8, { c = "#4E4234", m = "Ground", lod = "fine" })
			bp:endKit()
		end
	end
	-- crypt at the vertex farthest from the gate
	local fxp, fzp, far = 0, 0, -1
	local ga, gb = lp[gateEdge], lp[gateEdge % #lp + 1]
	local gmx, gmz = (ga[1] + gb[1]) / 2, (ga[2] + gb[2]) / 2
	for _, v in lp do
		local d = (v[1] - gmx) ^ 2 + (v[2] - gmz) ^ 2
		if d > far then
			far, fxp, fzp = d, v[1], v[2]
		end
	end
	local kx, kz = fxp * 0.75, fzp * 0.75
	if TownGeom.inPoly(lp, kx, kz) then
		local gy = ground(cx + kx, cz + kz) - y0
		local ry = math.deg(math.atan2(kx, kz)) -- front (-Z) toward the centre
		bp:push(kx, gy, kz, 0, ry, 0)
		bp:box(7, 6, 8, 0, 3, 0, o(STONE, "shell", { q = true }))
		smallRoof(bp, 7.6, 4.4, 9.2, 32, Palette.slateRoof[1], "shell")
		for _, e in { -1, 1 } do
			for _, s in { -1, 1 } do
				bp:add("wedge", 0.6, 3, 4, e * 3.2, 7.5, s * 2, 0, if s > 0 then 180 else 0, 0, o(STONE))
			end
		end
		bp:box(2.4, 4, 0.3, 0, 2, -4.05, { c = "#2A2622", m = "Metal", lod = "detail" })
		bp:box(1, 1, 0.2, 0, 4.9, -4.1, o(Palette.ashlar[3], "fine"))
		bp:pop()
	end
	return { name = "Cemetery", bp = bp, at = { x = cx, y = y0, z = cz, rot = 0 }, tag = "cemetery" }
end

-- S124: the Hall of Fame (DESIGN-17 §5) at Town.fame: a roofed double notice board between ashlar pillars with a bronze
-- frame, the city crest and two lanterns, and statue plinths in front of it (stone steps, a pedestal, a cloaked stone
-- figure resting on a sword, the class emblem colour on a small shield, a bronze plaque). The writing surfaces are
-- their own shell parts: `fameBoard` (one, both faces) and `famePlinth` (one per plinth, in Town.fame.plinths order);
-- World/Layouts/city tags them and the client writes on them (FameBoardController).
-- S128: the same build for the arena Hall of Fame (Town.fame.arena): its own surface tags and emblem colours.
type FameSpec = {
	board: { x: number, z: number, facing: number },
	plinths: { { x: number, z: number, facing: number } },
	boardTag: string,
	plinthTag: string,
	emblem: (i: number) -> string,
	pose: (i: number) -> string, -- S156: heroStatue pose of plinth i
	name: string,
	tag: string,
	-- 2026-12-10 (the Champions' Square): a stone dais under the board and the plinths, `dais` studs to each side of
	-- the board's axis and `daisFront` studs in front of it, with two banner poles in the emblem colour behind the board
	dais: number?,
	daisFront: number?,
}

-- S156 (owner 2026-10-20: "the statues look weak"): a hero in white marble, half again a man's height, on the pedestal
-- top `top`: boots, greaves, a tasset skirt, a breastplate with a tabard in the emblem colour, pauldrons, a head with a
-- gilded wreath, a cloak falling to the pedestal, and the pose of the class: "sword" (both hands on the pommel of a
-- planted sword), "bow" (a longbow at the side, a quiver on the back), "staff" (a raised staff with a glowing orb),
-- "hammer" (a war hammer held upright and a book) or "raised" (a champion holding a sword aloft).
local MARBLE = { c = "#E9E4D8", m = "Marble" }
local MARBLE_SHADE = { c = "#D6D0C2", m = "Marble" }
local GILT = { c = "#D4AE52", m = "Metal" }

local function heroStatue(bp: BP, top: number, emblem: string, pose: string)
	local function mb(lod: Blueprint.Lod?): Blueprint.Options
		return o(MARBLE, lod or "detail", { col = false, jitter = 0 })
	end
	local shade = o(MARBLE_SHADE, "detail", { col = false, jitter = 0 })
	local gilt = o(GILT, "fine", { col = false, jitter = 0 })
	local cloth = { c = emblem, m = "Fabric", lod = "detail" :: Blueprint.Lod, col = false, jitter = 0 }
	-- legs in a light step (the left foot forward), boots, greaves
	for _, side in { -1, 1 } do
		local z = if side < 0 then -0.25 else 0.1
		bp:add("ball", 0.62, 0.45, 1.0, side * 0.42, top + 0.22, z - 0.08, 0, 0, 0, mb())
		bp:rbox(0.6, 1.25, 0.66, side * 0.42, top + 0.95, z, if side < 0 then -6 else 4, 0, 0, mb())
		bp:rbox(0.66, 1.2, 0.72, side * 0.42, top + 2.1, z * 0.6, if side < 0 then -4 else 2, 0, 0, shade)
		bp:add("ball", 0.5, 0.42, 0.5, side * 0.42, top + 1.55, z - 0.3, 0, 0, 0, mb("fine"))
	end
	-- the tasset skirt and the belt
	bp:add("cyl", 1.0, 1.95, 1.3, 0, top + 2.75, 0, 0, 0, 90, shade)
	bp:add("cyl", 0.28, 1.95, 1.35, 0, top + 3.3, 0, 0, 0, 90, gilt)
	-- the breastplate, rounded chest, the tabard in the class colour
	bp:box(1.75, 1.55, 1.0, 0, top + 4.1, 0, mb())
	bp:add("ball", 1.85, 1.3, 1.15, 0, top + 4.35, -0.05, 0, 0, 0, mb())
	bp:box(0.8, 2.3, 0.08, 0, top + 3.15, -0.66, cloth)
	bp:box(0.86, 0.14, 0.1, 0, top + 2.0, -0.67, gilt)
	-- pauldrons, neck, head and the wreath
	for _, side in { -1, 1 } do
		bp:add("ball", 1.0, 0.8, 1.05, side * 1.05, top + 4.85, 0, 0, 0, side * -12, mb())
	end
	bp:add("cyl", 0.5, 0.45, 0.45, 0, top + 5.25, 0, 0, 0, 90, mb())
	bp:add("ball", 0.92, 1.08, 0.98, 0, top + 5.95, 0, 0, 0, 0, mb())
	bp:add("ball", 0.75, 0.32, 0.5, 0, top + 5.55, -0.28, 0, 0, 0, mb("fine")) -- the jaw
	bp:add("cyl", 0.16, 1.02, 1.08, 0, top + 6.25, 0, 0, 0, 90, gilt)
	-- the cloak from the shoulders to the pedestal, flaring at the hem
	bp:rbox(2.2, 4.1, 0.22, 0, top + 3.05, 0.62, 7, 0, 0, shade)
	bp:rbox(2.6, 1.0, 0.3, 0, top + 0.95, 0.88, 14, 0, 0, shade)
	bp:add("ball", 1.1, 0.6, 0.7, 0, top + 5.05, 0.5, 0, 0, 0, shade) -- the clasp roll
	local shL, shR = top + 4.75, top + 4.75
	if pose == "bow" then
		-- the longbow held at the left side, the right hand on the chest, a quiver on the back
		bp:beam(-1.1, shL, 0, -1.35, top + 3.0, -0.15, 0.42, mb())
		local bx, bz = -1.45, -0.15
		bp:beam(bx, top + 3.0, bz, bx - 0.3, top + 5.2, bz, 0.16, gilt)
		bp:beam(bx, top + 3.0, bz, bx - 0.3, top + 0.8, bz, 0.16, gilt)
		bp:box(0.04, 4.4, 0.04, bx - 0.48, top + 3.0, bz, gilt)
		bp:beam(1.1, shR, 0, 0.55, top + 3.9, -0.6, 0.42, mb())
		bp:add("ball", 0.4, 0.4, 0.4, 0.45, top + 3.95, -0.65, 0, 0, 0, mb("fine"))
		bp:rbox(0.55, 2.2, 0.55, 0.55, top + 4.3, 0.95, 0, 0, -18, shade)
		for k = 0, 2 do
			bp:rbox(0.1, 0.5, 0.1, 0.95 + k * 0.12, top + 5.55, 0.95, 0, 0, -18, gilt)
		end
	elseif pose == "staff" then
		-- the staff raised in the right hand, a glowing orb in the emblem colour; the left hand open forward
		bp:beam(1.1, shR, 0, 1.45, top + 5.9, -0.35, 0.42, mb())
		local sx, sz = 1.55, -0.4
		bp:box(0.2, 6.6, 0.2, sx, top + 3.6, sz, mb())
		bp:add("ball", 0.42, 0.42, 0.42, sx, top + 6.0, sz, 0, 0, 0, mb("fine"))
		for _, a in { 0, 120, 240 } do
			bp:rbox(
				0.1,
				0.9,
				0.1,
				sx + math.cos(math.rad(a)) * 0.3,
				top + 7.0,
				sz + math.sin(math.rad(a)) * 0.3,
				0,
				0,
				0,
				gilt
			)
		end
		bp:add(
			"ball",
			0.7,
			0.7,
			0.7,
			sx,
			top + 7.35,
			sz,
			0,
			0,
			0,
			{ c = emblem, m = "Neon", lod = "fine", col = false, jitter = 0, t = 0.15 }
		)
		bp:light(sx, top + 7.35, sz, emblem, 12, 1.1, "lamp")
		bp:beam(-1.1, shL, 0, -0.95, top + 3.8, -0.95, 0.42, mb())
		bp:add("ball", 0.42, 0.22, 0.5, -0.95, top + 3.75, -1.15, 0, 0, 0, mb("fine"))
	elseif pose == "hammer" then
		-- a war hammer held upright before the body, a book under the left arm
		bp:beam(1.1, shR, 0, 0.25, top + 3.6, -0.85, 0.42, mb())
		bp:beam(-1.1, shL, 0, -0.75, top + 3.3, -0.35, 0.42, mb())
		bp:box(0.2, 3.4, 0.2, 0.15, top + 2.2, -0.9, mb())
		bp:box(1.1, 0.7, 0.7, 0.15, top + 0.45, -0.9, shade)
		bp:box(1.2, 0.12, 0.8, 0.15, top + 0.85, -0.9, gilt)
		bp:box(0.35, 1.3, 1.0, -1.05, top + 3.2, -0.2, cloth)
		bp:box(0.4, 1.36, 0.08, -1.05, top + 3.2, -0.72, gilt)
	elseif pose == "raised" then
		-- the champion: the right arm and the sword aloft, the left fist on the hip
		bp:beam(1.1, shR, 0, 1.25, top + 6.5, -0.2, 0.42, mb())
		bp:add("ball", 0.42, 0.42, 0.42, 1.27, top + 6.6, -0.2, 0, 0, 0, mb("fine"))
		bp:box(0.9, 0.16, 0.22, 1.27, top + 6.75, -0.2, gilt)
		bp:box(0.24, 3.0, 0.1, 1.27, top + 8.3, -0.2, mb())
		bp:add("wedge", 0.1, 0.5, 0.24, 1.27, top + 10.05, -0.2, 0, 90, 0, mb("fine"))
		bp:beam(-1.1, shL, 0, -1.25, top + 3.85, -0.1, 0.42, mb())
		bp:beam(-1.25, top + 3.85, -0.1, -0.85, top + 3.3, -0.25, 0.4, mb())
	else
		-- "sword": both hands on the pommel of a sword planted on the pedestal
		bp:beam(1.1, shR, 0, 0.18, top + 3.2, -0.95, 0.42, mb())
		bp:beam(-1.1, shL, 0, -0.18, top + 3.2, -0.95, 0.42, mb())
		bp:add("ball", 0.62, 0.45, 0.5, 0, top + 3.2, -1.0, 0, 0, 0, mb("fine"))
		bp:box(0.26, 2.6, 0.1, 0, top + 1.45, -1.05, mb())
		bp:add("wedge", 0.1, 0.4, 0.26, 0, top, -1.05, 180, 90, 0, mb("fine"))
		bp:box(1.2, 0.18, 0.24, 0, top + 2.8, -1.05, gilt)
		bp:add("ball", 0.28, 0.28, 0.28, 0, top + 3.55, -1.05, 0, 0, 0, gilt)
	end
end

local function fameHall(ground: Ground, spec: FameSpec): Build
	local fame = spec
	local b = fame.board
	local bp = Blueprint.new(1240)
	local y0 = ground(b.x, b.z)
	local timber = Palette.timber[2]
	local wood = { c = "#3A2A1E", m = "SmoothPlastic" }
	-- the board
	bp:box(15, 0.5, 2.4, 0, 0.25, 0, o(STONE, "shell", { q = true }))
	for _, x in { -6.8, 6.8 } do
		bp:box(1.2, 8, 1.2, x, 4, 0, o(STONE, "shell", { q = true }))
		bp:box(1.6, 0.5, 1.6, x, 8.25, 0, o(Palette.ashlar[3]))
	end
	bp:box(12, 6, 0.4, 0, 5, 0, o(wood, "shell", { tag = spec.boardTag, q = true, jitter = 0 }))
	for _, y in { 1.85, 8.15 } do
		bp:box(12.8, 0.35, 0.6, 0, y, 0, o(BRONZE))
	end
	for _, x in { -6.2, 6.2 } do
		bp:box(0.35, 6.6, 0.6, x, 5, 0, o(BRONZE))
	end
	bp:box(15, 0.4, 0.8, 0, 8.7, 0, o(timber))
	smallRoof(bp, 16, 1.6, 10.2, 30, Palette.shingles[2], "detail")
	-- the city crest on the ridge
	bp:box(1.4, 1.7, 0.3, 0, 11.2, 0, o(BRONZE))
	bp:add("ball", 0.6, 0.6, 0.6, 0, 12.3, 0, 0, 0, 0, o(BRONZE, "fine"))
	bp:box(0.9, 0.9, 0.08, 0, 11.2, -0.19, o(Palette.ashlar[3], "fine"))
	-- two lanterns on iron arms, like the quest board
	for _, x in { -6.8, 6.8 } do
		bp:box(0.2, 0.2, 1.6, x, 7.4, -0.9, o(Palette.metal[1]))
		bp:box(0.7, 0.9, 0.7, x, 6.6, -1.6, { c = "#FFD08A", m = "Neon", lod = "detail", t = 0.2, tag = "lamp" })
		bp:light(x, 6.6, -1.6, "#FFB860", 14, 0.7, "lamp")
	end
	-- the dais and the banners (the Champions' Square): one stone floor for the whole hall, a gilt edge at the front
	local dais = spec.dais
	if dais then
		local front = spec.daisFront or 13
		local depth = front + 1.5
		local zc = (1.5 - front) / 2
		bp:box(2 * dais + 0.8, 0.18, depth + 0.8, 0, 0.09, zc, o(Palette.ashlar[3], "shell", { q = true, jitter = 0 }))
		bp:box(2 * dais, 0.34, depth, 0, 0.17, zc, o(Palette.ashlar[2], "shell", { q = true, jitter = 0 }))
		bp:box(2 * dais, 0.1, 0.3, 0, 0.36, -front + 0.15, o(GILT, "fine", { col = false, jitter = 0 }))
		local banner = spec.emblem(1)
		for _, x in { -9.6, 9.6 } do
			bp:box(0.4, 11, 0.4, x, 5.5, 0.9, o(Palette.timber[1]))
			bp:add("ball", 0.7, 0.7, 0.7, x, 11.2, 0.9, 0, 0, 0, o(GILT, "fine", { col = false }))
			bp:box(2.8, 0.25, 0.25, x, 10.2, 0.6, o(Palette.timber[1], "detail", { col = false }))
			bp:box(2.4, 5.2, 0.12, x, 7.4, 0.6, { c = banner, m = "Fabric", lod = "detail", col = false, tag = "flag" })
			bp:box(2.4, 0.3, 0.14, x, 5.0, 0.6, o(GILT, "fine", { col = false, jitter = 0 }))
		end
	end
	-- the plinths, placed in the board's frame
	local a = math.rad(b.facing)
	local cosA, sinA = math.cos(a), math.sin(a)
	for i, spot in fame.plinths do
		local dx, dz = spot.x - b.x, spot.z - b.z
		local lx, lz = dx * cosA - dz * sinA, dx * sinA + dz * cosA
		bp:push(lx, ground(spot.x, spot.z) - y0, lz, 0, spot.facing - b.facing, 0)
		bp:box(4.4, 0.5, 4.4, 0, 0.25, 0, o(STONE, "shell", { q = true }))
		bp:box(3.6, 0.5, 3.6, 0, 0.75, 0, o(Palette.ashlar[2], "shell", { q = true }))
		bp:box(2.8, 2.4, 2.8, 0, 2.2, 0, o(STONE, "shell", { q = true }))
		bp:box(3.2, 0.3, 3.2, 0, 3.55, 0, o(Palette.ashlar[2]))
		-- the plaque (written by the client) and the class emblem above it
		bp:box(
			2.6,
			1.3,
			0.12,
			0,
			1.8,
			-1.46,
			o(BRONZE, "shell", { tag = spec.plinthTag, col = false, q = false, jitter = 0 })
		)
		bp:box(0.8, 0.85, 0.12, 0, 2.95, -1.46, { c = spec.emblem(i), m = "SmoothPlastic", lod = "detail", jitter = 0 })
		-- S156: gilded trims on the steps and the cornice, and a warm light at the foot for the night
		bp:box(4.5, 0.12, 4.5, 0, 0.52, 0, o(GILT, "fine", { col = false }))
		bp:box(2.9, 0.16, 2.9, 0, 3.32, 0, o(GILT, "fine", { col = false }))
		bp:light(0, 1.2, -3.2, "#FFD7A0", 11, 0.8, "lamp")
		heroStatue(bp, 3.82, spec.emblem(i), spec.pose(i))
		bp:pop()
	end
	return { name = spec.name, bp = bp, at = { x = b.x, y = y0, z = b.z, rot = b.facing }, tag = spec.tag }
end

-- S124: the class emblem of a Hall of Fame plinth (Data/Leaderboards.TOWN.plinths).
local function classEmblem(i: number): string
	local plinth = Leaderboards.TOWN.plinths[i]
	local board = plinth and Leaderboards.get(plinth.board)
	local class = board and board.class and Classes.get(board.class)
	return if class then class.color else "#8A8A8A"
end

-- S156: the statue pose of a Hall of Fame plinth: the weapon of its class.
local CLASS_POSE: { [string]: string } = { Warrior = "sword", Hunter = "bow", Mage = "staff", Cleric = "hammer" }
local function classPose(i: number): string
	local plinth = Leaderboards.TOWN.plinths[i]
	local board = plinth and Leaderboards.get(plinth.board)
	return board and board.class and CLASS_POSE[board.class] or "sword"
end

-- S156: the arena brackets show every weapon in turn, the tournament champions hold their swords aloft.
local ARENA_POSES = { "sword", "bow", "staff", "hammer" }
local function arenaPose(i: number): string
	return ARENA_POSES[(i - 1) % #ARENA_POSES + 1]
end
local function tourneyPose(_i: number): string
	return "raised"
end

-- S128: the arena plinths carry the bronze of the arena (one per bracket).
local function arenaEmblem(_i: number): string
	return "#B07A4A"
end

-- S130: the tournament plinths carry the champion's gold.
local function tourneyEmblem(_i: number): string
	return "#F2C14E"
end

function Props.all(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	for _, st in city.stalls do
		table.insert(out, stall(st, ground))
	end
	table.insert(out, fountain(city, ground))
	for i, p in city.wells do
		table.insert(out, well(p, i, ground))
	end
	table.insert(out, pillory(ground))
	table.insert(out, questBoard(city, ground))
	table.insert(
		out,
		fameHall(ground, {
			board = Town.fame.board,
			plinths = Town.fame.plinths,
			boardTag = "fameBoard",
			plinthTag = "famePlinth",
			emblem = classEmblem,
			pose = classPose,
			name = "FameHall",
			tag = "fame",
		})
	)
	-- S128: the arena Hall of Fame on the Champions' Square by the Ristalle (World/Layouts/city tags it for ArenaService)
	table.insert(
		out,
		fameHall(ground, {
			board = Town.fame.arena.board,
			plinths = Town.fame.arena.plinths,
			boardTag = "arenaFameBoard",
			plinthTag = "arenaFamePlinth",
			emblem = arenaEmblem,
			pose = arenaPose,
			name = "ArenaFameHall",
			dais = 19,
			daisFront = 13,
			tag = "arenaFame",
		})
	)
	-- S130: the Champions of Vaelthorn (World/Layouts/city tags it for TourneyService)
	table.insert(
		out,
		fameHall(ground, {
			board = Town.fame.tourney.board,
			plinths = Town.fame.tourney.plinths,
			boardTag = "tourneyFameBoard",
			plinthTag = "tourneyFamePlinth",
			emblem = tourneyEmblem,
			pose = tourneyPose,
			name = "TourneyFameHall",
			dais = 19,
			daisFront = 13,
			tag = "tourneyFame",
		})
	)
	table.insert(out, cemetery(city, ground))
	return out
end

return Props
