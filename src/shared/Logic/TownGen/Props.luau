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
	name: string,
	tag: string,
	-- 2026-12-15 plac_czempionow (audit arena_wyglad P7): a hall of the Champions' Square: the board under a slate roof
	-- in a bay of the exedra (Props.championsSquare) and tall plinths along the alley for the statues twice a player's
	-- height (Logic/FameStatue.CHAMPION_*), each with a lantern on the alley's side
	champion: boolean?,
}

-- Owner 2026-12-12 ("the 4 statues need fixing"): the plinths stay empty here; the server puts a marble figure of
-- the game's characters on each (World/FameStatues, Logic/FameStatue).
local GILT = { c = "#D4AE52", m = "Metal" }

-- 2026-12-15 plac_czempionow: the colours of style C "cool dusk" (docs/wyglad/STYL.md, Paleta) for the Champions'
-- Square: cool stone in three shades, a slate roof, black iron, navy banners with the gold of the crest, amber lamps.
local SC = {
	stone = { c = "#8E8C88", m = "Slate" },
	dark = { c = "#5E5C59", m = "Slate" },
	light = { c = "#A7A49D", m = "Slate" },
	roof = { c = "#343B47", m = "Slate" },
	iron = { c = "#1E1E22", m = "SmoothPlastic" },
	banner = { c = "#1E2A44", m = "Fabric" },
	gold = { c = "#C9A050", m = "SmoothPlastic" },
	wood = { c = "#3B2A1F", m = "Wood" },
}
local LAMP_GLOW = "#FFB35C"
local LAMP_LIGHT = "#FFBA6E"

-- A small iron lantern on a post (`h` tall) at (x, z) of the current frame, its light `range` studs.
local function lanternPost(bp: BP, x: number, z: number, h: number, range: number)
	bp:box(0.3, h, 0.3, x, h / 2, z, o(SC.iron, "detail", { col = false }))
	bp:box(0.8, 0.12, 0.8, x, h + 0.06, z, o(SC.iron, "detail", { col = false }))
	bp:box(0.55, 0.7, 0.55, x, h + 0.47, z, { c = LAMP_GLOW, m = "Neon", lod = "detail", col = false, tag = "lamp" })
	bp:add("wedge", 0.8, 0.3, 0.4, x, h + 0.97, z - 0.2, 0, 180, 0, o(SC.iron, "fine", { col = false }))
	bp:add("wedge", 0.8, 0.3, 0.4, x, h + 0.97, z + 0.2, 0, 0, 0, o(SC.iron, "fine", { col = false }))
	bp:light(x, h + 0.5, z, LAMP_LIGHT, range, 1.1, "lamp")
end

-- The plinth of a statue in the frame of the plinth (front = -Z): the Hall of Fame by the town hall, or a champion's
-- on the Champions' Square (FameStatue.CHAMPION_TOP over its base, the die FameStatue.CHAMPION_FACE * 2 deep). The
-- plaque's centre is 1.8 over the base on the die's front face (World/FameStatues stands the figure by it).
local function plinth(bp: BP, spec: FameSpec, i: number, side: number)
	if not spec.champion then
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
		return
	end
	-- two steps, the die, a moulded cornice (top 5.0): cool stone, a gilt fillet under the cornice
	bp:box(5.6, 0.5, 5.6, 0, 0.25, 0, o(SC.dark, "shell", { q = true, jitter = 0.03 }))
	bp:box(4.8, 0.5, 4.8, 0, 0.75, 0, o(SC.stone, "shell", { q = true, jitter = 0.03 }))
	bp:box(3.8, 3.4, 3.8, 0, 2.7, 0, o(SC.light, "shell", { q = true, jitter = 0.03 }))
	bp:box(4.4, 0.6, 4.4, 0, 4.7, 0, o(SC.stone, "shell", { q = true, jitter = 0.03 }))
	bp:box(3.95, 0.14, 3.95, 0, 4.33, 0, o(SC.gold, "fine", { col = false, jitter = 0 }))
	-- the bronze plaque (written by the client) and the hall's emblem above it
	bp:box(
		3.2,
		1.4,
		0.12,
		0,
		1.8,
		-1.96,
		o(BRONZE, "shell", { tag = spec.plinthTag, col = false, q = false, jitter = 0 })
	)
	bp:box(1.1, 1.1, 0.12, 0, 3.4, -1.96, { c = spec.emblem(i), m = "SmoothPlastic", lod = "detail", jitter = 0 })
	-- a lantern on the alley's side, lighting the statue's face at night (on the north side of the plinth: `side`
	-- mirrors it for a statue facing the other way)
	lanternPost(bp, -2.2 * side, -3.6, 2.4, 13)
end

local function fameHall(ground: Ground, spec: FameSpec): Build
	local fame = spec
	local b = fame.board
	local bp = Blueprint.new(1240)
	local y0 = ground(b.x, b.z)
	local timber = Palette.timber[2]
	local wood = { c = "#3A2A1E", m = "SmoothPlastic" }
	local pillar = if spec.champion then SC.stone else STONE
	local cap = if spec.champion then SC.light else Palette.ashlar[3]
	-- the board
	bp:box(15, 0.5, 2.4, 0, 0.25, 0, o(pillar, "shell", { q = true }))
	for _, x in { -6.8, 6.8 } do
		bp:box(1.2, 8, 1.2, x, 4, 0, o(pillar, "shell", { q = true }))
		bp:box(1.6, 0.5, 1.6, x, 8.25, 0, o(cap))
	end
	bp:box(12, 6, 0.4, 0, 5, 0, o(wood, "shell", { tag = spec.boardTag, q = true, jitter = 0 }))
	for _, y in { 1.85, 8.15 } do
		bp:box(12.8, 0.35, 0.6, 0, y, 0, o(BRONZE))
	end
	for _, x in { -6.2, 6.2 } do
		bp:box(0.35, 6.6, 0.6, x, 5, 0, o(BRONZE))
	end
	bp:box(15, 0.4, 0.8, 0, 8.7, 0, o(if spec.champion then SC.wood else timber))
	smallRoof(bp, 16, 1.6, 10.2, 30, if spec.champion then SC.roof else Palette.shingles[2], "detail")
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
	-- the plinths, placed in the board's frame
	local a = math.rad(b.facing)
	local cosA, sinA = math.cos(a), math.sin(a)
	for i, spot in fame.plinths do
		local dx, dz = spot.x - b.x, spot.z - b.z
		local lx, lz = dx * cosA - dz * sinA, dx * sinA + dz * cosA
		bp:push(lx, ground(spot.x, spot.z) - y0, lz, 0, spot.facing - b.facing, 0)
		plinth(bp, spec, i, if spot.facing < 180 then -1 else 1)
		bp:pop()
	end
	return { name = spec.name, bp = bp, at = { x = b.x, y = y0, z = b.z, rot = b.facing }, tag = spec.tag }
end

-- 2026-12-15 plac_czempionow (audit arena_wyglad P7): the Champions' Square around its axis (Town.fame.square): the
-- paved alley from the Ristalle's north gate between the statues (their plinths are the halls' own, fameHall), the
-- Champions' Fire in a stone bowl on two round steps, and the half-round exedra behind it: four piers with lanterns
-- (the outer two with navy banners toward the alley), the boards of both halls in the side bays (fameHall) and in the
-- middle bay a wall under a slate roof with the city's crest and the square's name (tag "placSign", written like a
-- signpost by World/Layouts/city). Built in the fire's frame (front = -Z = toward the gate, south).
local function championsSquare(ground: Ground): Build
	local sq = Town.fame.square
	local f, ex, al = sq.fire, sq.exedra, sq.alley
	local bp = Blueprint.new(1512)
	local y0 = ground(f.x, f.z)
	-- local frame: rot 180 turns local -Z to the south (the gate), local +X to the west
	local function lz(z: number): number
		return z - f.z -- world z -> local z (rot 180: local z = -(world dz))
	end
	-- the alley (world z1 at the gate .. z2 at the fire's steps), in local space: z from -(z1 - f.z) .. -(z2 - f.z)
	local za, zb = -lz(al.z1), -lz(al.z2)
	local len, zc = math.abs(za - zb), (za + zb) / 2
	bp:box(al.half * 2, 0.24, len, 0, 0.12, zc, o(SC.stone, "shell", { q = true, jitter = 0.02 }))
	for _, side in { -1, 1 } do
		bp:box(0.6, 0.26, len, side * (al.half - 0.3), 0.13, zc, o(SC.dark, "detail", { col = false, jitter = 0.02 }))
	end
	-- light bands across the alley at the statues' pairs
	for _, spot in Town.fame.arena.plinths do
		bp:box(
			al.half * 2 - 1.2,
			0.26,
			1.2,
			0,
			0.13,
			-lz(spot.z),
			o(SC.light, "detail", { col = false, jitter = 0.02 })
		)
	end
	-- the Champions' Fire: two round steps, a pedestal, an iron bowl with a gilt rim and the flame
	bp:add("cyl", 0.4, f.r * 2, f.r * 2, 0, 0.2, 0, 0, 0, 90, o(SC.dark, "shell", { q = true, jitter = 0.02 }))
	bp:add("cyl", 0.4, f.r * 2 - 1.8, f.r * 2 - 1.8, 0, 0.6, 0, 0, 0, 90, o(SC.stone, "shell", { q = true }))
	bp:add("cyl", 1.9, 2.4, 2.4, 0, 1.75, 0, 0, 0, 90, o(SC.light, "shell", { q = true }))
	for k = 0, 3 do
		bp:push(0, 0, 0, 0, 45 + k * 90, 0)
		bp:add("wedge", 0.5, 1.6, 1.1, 0, 1.6, 1.4, 0, 180, 0, o(SC.stone, "detail", { col = false }))
		bp:pop()
	end
	bp:add("cyl", 0.9, 4.6, 4.6, 0, 3.15, 0, 0, 0, 90, o(SC.iron, "shell", { q = true }))
	bp:add("cyl", 0.2, 5.0, 5.0, 0, 3.6, 0, 0, 0, 90, o(SC.gold, "detail", { col = false, jitter = 0 }))
	bp:add("cyl", 0.5, 3.8, 3.8, 0, 3.7, 0, 0, 0, 90, {
		c = "#FF8A2A",
		m = "Neon",
		lod = "shell",
		col = false,
		q = false,
		tag = "fire",
		jitter = 0,
	})
	bp:light(0, 5.5, 0, "#FFA45A", 40, 2.2, "fire")
	-- the exedra: piers at ±90 and ±30 degrees from north (local +Z), the middle bay walled
	local function at(deg: number, r: number): (number, number)
		local t = math.rad(deg)
		-- world (x + r sin t, z - r cos t) in the local frame (rot 180: local x = -dx, local z = -dz)
		return -(r * math.sin(t)), r * math.cos(t)
	end
	for _, deg in { -90, -30, 30, 90 } do
		local px, pz = at(deg, ex.r)
		bp:push(px, 0, pz, 0, -deg, 0)
		bp:box(1.9, 0.6, 1.9, 0, 0.3, 0, o(SC.dark, "shell", { q = true, jitter = 0.02 }))
		bp:box(1.5, 7.6, 1.5, 0, 4.4, 0, o(SC.stone, "shell", { q = true, jitter = 0.03 }))
		bp:box(2.0, 0.5, 2.0, 0, 8.45, 0, o(SC.light, "detail", { jitter = 0.02 }))
		lanternPost(bp, 0, 0, 8.7, 18)
		if deg == -90 or deg == 90 then
			-- a navy banner with the gold of the crest on the face toward the alley (the pier's -Z after the turn)
			bp:push(0, 0, 0, 0, deg, 0)
			bp:box(1.6, 0.18, 0.5, 0, 7.6, -0.95, o(SC.iron, "detail", { col = false }))
			bp:box(1.5, 4.6, 0.1, 0, 5.2, -0.82, o(SC.banner, "detail", { col = false, tag = "flag", jitter = 0 }))
			bp:rbox(0.8, 0.8, 0.06, 0, 5.6, -0.88, 0, 0, 45, o(SC.gold, "fine", { col = false, jitter = 0 }))
			bp:box(1.5, 0.22, 0.12, 0, 2.95, -0.82, o(SC.gold, "fine", { col = false, jitter = 0 }))
			bp:pop()
		end
		bp:pop()
	end
	-- the middle bay: a wall on a footing under a slate roof, the crest and the name toward the fire
	local mr = ex.r * math.cos(math.rad(30))
	bp:push(0, 0, mr, 0, 0, 0)
	local wlen = 2 * ex.r * math.sin(math.rad(30)) - 1.5
	bp:box(wlen, 0.6, 2.0, 0, 0.3, 0, o(SC.dark, "shell", { q = true, jitter = 0.02 }))
	bp:box(wlen, 6.4, 1.2, 0, 3.8, 0, o(SC.stone, "shell", { q = true, jitter = 0.03 }))
	bp:box(wlen + 0.4, 0.3, 1.5, 0, 7.15, 0, o(SC.light, "detail", { jitter = 0.02 }))
	smallRoof(bp, wlen + 1.2, 1.1, 8.0, 34, SC.roof, "detail")
	bp:rbox(2.6, 2.6, 0.2, 0, 4.6, -0.68, 0, 0, 45, o(SC.banner, "detail", { col = false, jitter = 0 }))
	bp:rbox(1.6, 1.6, 0.1, 0, 4.6, -0.8, 0, 0, 45, o(SC.gold, "detail", { col = false, jitter = 0 }))
	bp:box(
		6.4,
		1.2,
		0.2,
		0,
		1.9,
		-0.7,
		{ c = "#2B2420", m = "WoodPlanks", lod = "shell", col = false, q = false, tag = "placSign" }
	)
	bp:box(6.8, 1.5, 0.12, 0, 1.9, -0.62, o(SC.gold, "detail", { col = false, jitter = 0 }))
	for _, x in { -4.6, 4.6 } do
		bp:box(1.5, 4.4, 0.1, x, 4.3, -0.66, o(SC.banner, "detail", { col = false, tag = "flag", jitter = 0 }))
		bp:box(1.5, 0.22, 0.12, x, 2.15, -0.66, o(SC.gold, "fine", { col = false, jitter = 0 }))
	end
	bp:pop()
	return { name = "ChampionsSquare", bp = bp, at = { x = f.x, y = y0, z = f.z, rot = 180 }, tag = "championsSquare" }
end

-- 2026-12-15 plac_czempionow (audit arena_wyglad P8): a fingerpost to the Champions' Square (Town.fame.square.signs):
-- an iron-capped post and an arrow board pointing along local +X (tag "placSign": the name, World/Layouts/city).
local function placSign(spot: { x: number, z: number, rot: number }, i: number, ground: Ground): Build
	local bp = Blueprint.new(1700 + i)
	local y0 = ground(spot.x, spot.z)
	bp:box(0.5, 0.4, 0.5, 0, 0.2, 0, o(SC.dark, "shell", { q = true }))
	bp:box(0.36, 7.4, 0.36, 0, 3.7, 0, o(SC.wood, "shell", { q = true }))
	bp:box(0.6, 0.3, 0.6, 0, 7.5, 0, o(SC.iron, "detail"))
	bp:box(
		5.4,
		1.1,
		0.22,
		2.9,
		5.9,
		0,
		{ c = "#2B2420", m = "WoodPlanks", lod = "shell", col = false, q = false, tag = "placSign" }
	)
	-- the arrow's tip: two wedges, the halves of a triangle pointing along +X
	bp:add("wedge", 0.22, 0.55, 0.7, 5.95, 6.175, 0, 0, -90, 0, o(SC.wood, "detail", { col = false }))
	bp:add("wedge", 0.22, 0.55, 0.7, 5.95, 5.625, 0, 180, -90, 0, o(SC.wood, "detail", { col = false }))
	bp:box(5.6, 0.1, 0.26, 2.9, 6.5, 0, o(SC.gold, "fine", { col = false, jitter = 0 }))
	bp:box(5.6, 0.1, 0.26, 2.9, 5.3, 0, o(SC.gold, "fine", { col = false, jitter = 0 }))
	return { name = `PlacSign_{i}`, bp = bp, at = { x = spot.x, y = y0, z = spot.z, rot = spot.rot }, tag = "placSign" }
end

-- S124: the class emblem of a Hall of Fame plinth (Data/Leaderboards.TOWN.plinths).
local function classEmblem(i: number): string
	local plinth = Leaderboards.TOWN.plinths[i]
	local board = plinth and Leaderboards.get(plinth.board)
	local class = board and board.class and Classes.get(board.class)
	return if class then class.color else "#8A8A8A"
end

-- S128: the arena plinths carry the bronze of the arena (one per bracket).
local function arenaEmblem(_i: number): string
	return "#9C7A52" -- 2026-12-15 plac_czempionow: a muted bronze (style C)
end

-- S130: the tournament plinths carry the champion's gold.
local function tourneyEmblem(_i: number): string
	return SC.gold.c -- 2026-12-15 plac_czempionow: the crest's gold (style C)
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
	table.insert(out, questBoard(city, ground))
	table.insert(
		out,
		fameHall(ground, {
			board = Town.fame.board,
			plinths = Town.fame.plinths,
			boardTag = "fameBoard",
			plinthTag = "famePlinth",
			emblem = classEmblem,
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
			name = "ArenaFameHall",
			champion = true,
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
			name = "TourneyFameHall",
			champion = true,
			tag = "tourneyFame",
		})
	)
	-- 2026-12-15 plac_czempionow: the alley, the fire and the exedra; the fingerposts on the way
	table.insert(out, championsSquare(ground))
	for i, spot in Town.fame.square.signs do
		table.insert(out, placSign(spot, i, ground))
	end
	table.insert(out, cemetery(city, ground))
	return out
end

return Props
