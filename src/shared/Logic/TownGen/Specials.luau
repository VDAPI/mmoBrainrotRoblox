--!strict
-- The city's landmark buildings (S21, MIASTO.md §6): market hall, town hall with a clock tower, temple, castle
-- keep with its curtain wall, forge, tournament stands, the class vendors' lodge and tower (S95, ClassHalls), and the
-- house-like ones (guild hall, armoury, apothecary, tavern, stable, water mill, granary, guardhouse) built on Houses
-- with their own trimmings. Pure.

local Blueprint = require("./Blueprint")
local ClassHalls = require("./ClassHalls")
local Houses = require("./Houses")
local Palette = require("./Palette")
local Parts = require("./Parts")
local Structures = require("./Structures")

type BP = Blueprint.Blueprint
type Swatch = Palette.Swatch
type Build = Structures.Build
type Ground = Houses.Ground

local o = Parts.o

local Specials = {}

local function seedOf(id: string): number
	local h = 7
	for i = 1, #id do
		h = (h * 31 + string.byte(id, i)) % 2147483647
	end
	return h
end

local function lookFor(bp: BP, stone: Swatch, roof: Swatch): Parts.Look
	return {
		timber = Palette.pick(bp.rng, Palette.timber),
		plaster = Palette.pick(bp.rng, Palette.plaster),
		planks = Palette.pick(bp.rng, Palette.planks),
		shutter = Palette.pick(bp.rng, Palette.shutter),
		door = Palette.pick(bp.rng, Palette.door),
		stone = stone,
		roof = roof,
	}
end

local function floorOf(sp: any, ground: Ground, pad: number?): (number, number)
	local lo, hi = Houses.groundRange(sp.x, sp.z, sp.w + (pad or 0), sp.d + (pad or 0), sp.rot, ground)
	return hi + 0.2, lo
end

local function banner(bp: BP, x: number, y: number, z: number, w: number, h: number, colour: string)
	bp:box(w + 0.6, 0.3, 0.3, x, y + h / 2 + 0.2, z, o(Palette.timber[1]))
	bp:box(w, h, 0.15, x, y, z, { c = colour, m = "Fabric", lod = "detail", tag = "flag" })
	bp:add(
		"wedge",
		0.15,
		1.4,
		w / 2,
		x - w / 4,
		y - h / 2 - 0.7,
		z,
		0,
		90,
		180,
		{ c = colour, m = "Fabric", lod = "detail" }
	)
	bp:add(
		"wedge",
		0.15,
		1.4,
		w / 2,
		x + w / 4,
		y - h / 2 - 0.7,
		z,
		0,
		-90,
		180,
		{ c = colour, m = "Fabric", lod = "detail" }
	)
end

-- Hanging sign on an iron bracket sticking out of the front wall at height y.
local function sign(bp: BP, x: number, y: number, zf: number, board: string, emblem: string?)
	bp:box(0.25, 0.25, 3, x, y + 1.2, zf - 1.5, o(Palette.metal[1]))
	bp:beam(x, y - 0.4, zf - 0.1, x, y + 1.2, zf - 1.9, 0.2, o(Palette.metal[1]))
	bp:box(0.25, 2.2, 2.4, x, y, zf - 2, { c = board, m = "WoodPlanks", lod = "detail" })
	if emblem then
		bp:box(0.35, 1.2, 1.4, x, y, zf - 2, { c = emblem, m = "SmoothPlastic", lod = "fine" })
	end
end

local function houseLike(
	sp: any,
	ground: Ground,
	style: string,
	kind: string,
	floors: number
): (BP, Houses.Placement, Houses.Info)
	return Houses.build({
		id = sp.id,
		kind = kind,
		style = style,
		x = sp.x,
		z = sp.z,
		w = sp.w,
		d = sp.d,
		rot = sp.rot,
		floors = floors,
		seed = seedOf(sp.id),
	}, ground)
end

-- Market hall (Sukiennice): long hall on arcades, an upper floor under a decorated parapet (attic).
local function marketHall(sp: any, ground: Ground): Build
	local bp = Blueprint.new(seedOf(sp.id))
	local y0, lo = floorOf(sp, ground)
	local W, D = sp.w, sp.d
	local stone = Palette.ashlar[1]
	local plaster: Swatch = { c = "#C9A27A", m = "Plaster" }
	local look = lookFor(bp, stone, Palette.tiles[1])
	bp:box(W + 1, y0 - lo + 1.5, D + 1, 0, -(y0 - lo + 1.5) / 2, 0, o(stone, "shell", { q = true }))
	local G, U = 10, 9
	local core = W - 9
	bp:box(core, G, D - 4, 0, G / 2, 0, o(plaster, "shell", { q = true }))
	-- arcades along both long sides: pillars every 6 studs, lintels with pointed spandrels
	local bays = math.floor(D / 6)
	local bay = D / bays
	for _, s in { -1, 1 } do
		local x = s * (W / 2 - 0.8)
		for i = 0, bays do
			local z = -D / 2 + i * bay
			bp:box(1.6, G, 1.6, x, G / 2, z, o(stone, "shell", { q = true }))
		end
		for i = 1, bays do
			local z = -D / 2 + (i - 0.5) * bay
			bp:box(1.6, 1.4, bay, x, G - 0.7, z, o(stone, "shell"))
			bp:add("wedge", 1.6, 1.8, 1.6, x, G - 2.3, z - bay / 2 + 1.6, 0, 180, 180, o(stone))
			bp:add("wedge", 1.6, 1.8, 1.6, x, G - 2.3, z + bay / 2 - 1.6, 0, 0, 180, o(stone))
		end
		-- arcade floor
		bp:box(4.5, 0.3, D, s * (W / 2 - 2.25), 0.15, 0, o(Palette.ashlar[3]))
		-- shop windows and doors of the stalls inside the hall
		for i = 1, bays do
			local z = -D / 2 + (i - 0.5) * bay
			if i % 2 == 0 then
				bp:push(s * core / 2, 0, z, 0, s * -90, 0)
				Parts.door(bp, look, 0, -0.05, 3, 6.5, stone)
				bp:pop()
			else
				bp:box(
					0.3,
					3,
					3,
					s * (core / 2 + 0.05),
					4,
					z,
					o(Palette.glass, "detail", { tag = "window", jitter = 0 })
				)
				local aw = Palette.pick(bp.rng, Palette.awning)
				bp:rbox(2.4, 0.2, 3.6, s * (core / 2 + 1.2), 6.2, z, 0, 0, s * -20, o(aw))
			end
		end
	end
	-- upper floor and windows on the long sides
	bp:box(W, U, D, 0, G + U / 2, 0, o(plaster, "shell", { q = true }))
	bp:box(W + 0.6, 0.6, D + 0.6, 0, G + 0.3, 0, o(stone))
	for _, s in { -1, 1 } do
		for i = 1, bays do
			local z = -D / 2 + (i - 0.5) * bay
			bp:push(s * W / 2, 0, z, 0, s * -90, 0)
			bp:box(2.4, 4.2, 0.3, 0, G + U / 2, -0.05, o(stone))
			Parts.window(bp, look, 0, G + U / 2, -0.2, 1.6, 3.4, false, true)
			bp:pop()
		end
	end
	-- attic: a parapet with blind arches and pinnacles hiding the roof base
	local top = G + U
	bp:box(W + 0.4, 3.2, 0.8, 0, top + 1.6, -D / 2 + 0.4, o(plaster, "shell"))
	bp:box(W + 0.4, 3.2, 0.8, 0, top + 1.6, D / 2 - 0.4, o(plaster, "shell"))
	bp:box(0.8, 3.2, D, -W / 2 + 0.4, top + 1.6, 0, o(plaster, "shell"))
	bp:box(0.8, 3.2, D, W / 2 - 0.4, top + 1.6, 0, o(plaster, "shell"))
	for _, s in { -1, 1 } do
		for i = 0, bays do
			local z = -D / 2 + i * bay
			bp:box(0.8, 1.6, 0.8, s * (W / 2 - 0.4), top + 4, z, o(stone))
			bp:add("ball", 1, 1, 1, s * (W / 2 - 0.4), top + 5.2, z, 0, 0, 0, o(stone))
		end
	end
	Parts.roof(bp, look, {
		w = W - 1.6,
		d = D - 1.6,
		zc = 0,
		y = top + 0.4,
		pitch = 38,
		ridgeAlongZ = true,
		eave = 0,
		verge = 0,
		thick = 0.6,
		roof = Palette.tiles[1],
		gable = plaster,
		timber = nil,
	})
	-- stepped gables over the short ends
	for _, e in { -1, 1 } do
		for i = 0, 3 do
			local ww = (W - 2) * (1 - i / 4)
			bp:box(ww, 2.4, 0.9, 0, top + 3.2 + i * 2.2, e * (D / 2 - 0.45), o(plaster, "shell"))
			bp:box(ww + 0.3, 0.3, 1.1, 0, top + 4.4 + i * 2.2, e * (D / 2 - 0.45), o(stone))
		end
	end
	-- the passage through the hall: big arched doors in both short ends
	for _, e in { 0, 180 } do
		bp:push(0, 0, 0, 0, e, 0)
		Parts.door(bp, look, 0, -(D - 4) / 2, 5, 8.5, stone)
		bp:pop()
	end
	for _, s in { -1, 1 } do
		bp:push(s * W / 2, 0, s * D / 4, 0, s * -90, 0)
		banner(bp, 0, G + U / 2, -0.3, 2.5, 5, if s < 0 then "#7A2A22" else "#2E4A6B")
		bp:pop()
	end
	return { name = sp.id, bp = bp, at = { x = sp.x, y = y0, z = sp.z, rot = sp.rot }, tag = "special" }
end

-- Town hall with the treasury: two stone storeys, an arcaded porch, and a clock tower on one corner.
local function townHall(sp: any, ground: Ground): Build
	local bp = Blueprint.new(seedOf(sp.id))
	local y0, lo = floorOf(sp, ground)
	local W, D = sp.w, sp.d
	local stone = Palette.ashlar[2]
	local look = lookFor(bp, stone, Palette.slateRoof[1])
	local G, U = 11, 10
	bp:box(W + 1, y0 - lo + 1.5, D + 1, 0, -(y0 - lo + 1.5) / 2, 0, o(stone, "shell", { q = true }))
	bp:box(W, G + U, D, 0, (G + U) / 2, 0, o(stone, "shell", { q = true }))
	bp:box(W + 0.6, 0.6, D + 0.6, 0, G, 0, o(Palette.ashlar[3]))
	-- tall windows on both storeys (front and back), barred on the ground floor (treasury)
	for _, face in { 0, 180 } do
		bp:push(0, 0, if face == 0 then -D / 2 else D / 2, 0, face, 0)
		local n = math.floor(W / 5)
		for i = 1, n do
			local x = -W / 2 + (i - 0.5) * W / n
			if face ~= 0 or (math.abs(x) > 6 and x > -W / 2 + 9.5) then
				bp:box(2.4, 5, 0.3, x, G + U / 2, -0.05, o(Palette.ashlar[3]))
				Parts.window(bp, look, x, G + U / 2, -0.2, 1.6, 4.2, false, true)
				Parts.window(bp, look, x, G / 2, -0.05, 1.4, 2.4, false, true)
				for k = -1, 1 do
					bp:box(0.15, 2.6, 0.12, x + k * 0.45, G / 2, -0.35, o(Palette.metal[1], "fine"))
				end
			end
		end
		bp:pop()
	end
	-- porch: three arches in front of the door, with steps
	local pz = -D / 2 - 3
	for _, x in { -7.5, -3, 3, 7.5 } do
		bp:box(1.6, G - 1, 1.6, x, (G - 1) / 2, pz - 2, o(Palette.ashlar[3], "shell", { q = true }))
	end
	bp:box(17, 1.6, 6, 0, G - 0.4, pz, o(stone, "shell"))
	bp:box(17, 0.6, 6, 0, -0.1, pz, o(Palette.ashlar[3], "shell", { q = true }))
	Parts.door(bp, look, 0, -D / 2, 4, 8.5, Palette.ashlar[3])
	-- coat of arms over the porch
	bp:add(
		"cyl",
		0.4,
		3.4,
		3.4,
		0,
		G + 2.6,
		-D / 2 - 0.25,
		0,
		90,
		0,
		{ c = "#8A2A22", m = "SmoothPlastic", lod = "detail" }
	)
	bp:add("cyl", 0.5, 1.6, 1.6, 0, G + 2.6, -D / 2 - 0.35, 0, 90, 0, { c = "#C8A040", m = "Metal", lod = "detail" })
	-- roof with dormers
	Parts.roof(bp, look, {
		w = W,
		d = D,
		zc = 0,
		y = G + U,
		pitch = 50,
		ridgeAlongZ = false,
		eave = 0.8,
		verge = 0.4,
		thick = 0.6,
		roof = Palette.slateRoof[1],
		gable = stone,
		timber = nil,
	})
	-- clock tower on the front-left corner
	local tx, tz = -W / 2 + 4.5, -D / 2 + 4.5
	local th = G + U + 22
	bp:box(9, th, 9, tx, th / 2, tz, o(stone, "shell", { q = true }))
	bp:box(10, 0.8, 10, tx, th - 7, tz, o(Palette.ashlar[3]))
	for _, f in { 0, 90, 180, 270 } do
		bp:push(tx, 0, tz, 0, f, 0)
		bp:add("cyl", 0.4, 5, 5, 0, th - 4, -4.6, 0, 90, 0, { c = "#E8DCC0", m = "SmoothPlastic", lod = "detail" })
		bp:add("cyl", 0.5, 5.6, 5.6, 0, th - 4, -4.5, 0, 90, 0, o(Palette.ashlar[3]))
		bp:box(0.25, 1.8, 0.2, 0, th - 3.3, -4.9, { c = "#1E1C1A", m = "SmoothPlastic", lod = "fine" })
		bp:rbox(0.25, 1.3, 0.2, 0.45, th - 4.3, -4.9, 0, 0, 60, { c = "#1E1C1A", m = "SmoothPlastic", lod = "fine" })
		-- belfry openings
		bp:box(1.6, 3.4, 0.3, 0, th - 10, -4.6, o(Palette.glass, "detail", { jitter = 0 }))
		bp:pop()
	end
	-- spire: two crossing steep gable roofs and a gilded ball
	bp:push(tx, 0, tz)
	for _, along in { true, false } do
		Parts.roof(bp, look, {
			w = 9.6,
			d = 9.6,
			zc = 0,
			y = th,
			pitch = 72,
			ridgeAlongZ = along,
			eave = 0.5,
			verge = 0.5,
			thick = 0.5,
			roof = Palette.slateRoof[2],
			gable = Palette.slateRoof[2],
			timber = nil,
		})
	end
	bp:pop()
	bp:add(
		"ball",
		1.4,
		1.4,
		1.4,
		tx,
		th + 4.8 * math.tan(math.rad(72)) + 1.2,
		tz,
		0,
		0,
		0,
		{ c = "#C8A040", m = "Metal", lod = "detail" }
	)
	bp:box(0.3, 5, 0.3, tx, th + 4.8 * math.tan(math.rad(72)) + 3.5, tz, o(Palette.metal[1]))
	banner(bp, W / 4, G + U / 2, -D / 2 - 0.3, 2.6, 6, "#7A2A22")
	return { name = sp.id, bp = bp, at = { x = sp.x, y = y0, z = sp.z, rot = sp.rot }, tag = "special" }
end

-- Temple of Light: gothic nave and aisles with buttresses, lancet windows of coloured glass, a front tower with
-- a spire, a rose window over the portal and a round apse.
local function temple(sp: any, ground: Ground): Build
	local bp = Blueprint.new(seedOf(sp.id))
	local y0, lo = floorOf(sp, ground)
	local W, D = sp.w, sp.d
	local stone = Palette.ashlar[1]
	local look = lookFor(bp, stone, Palette.slateRoof[1])
	local nave, aisle = 18, (W - 18) / 2
	local NH, AH = 24, 12
	local towerD = 12
	local zs, ze = -D / 2 + towerD, D / 2 - 9 -- nave between the tower and the apse
	local len = ze - zs
	local zc = (zs + ze) / 2
	bp:box(W + 2, y0 - lo + 1.5, D + 2, 0, -(y0 - lo + 1.5) / 2, 0, o(stone, "shell", { q = true }))
	bp:box(nave, NH, len, 0, NH / 2, zc, o(stone, "shell", { q = true }))
	for _, s in { -1, 1 } do
		local ax = s * (nave / 2 + aisle / 2)
		bp:box(aisle, AH, len, ax, AH / 2, zc, o(stone, "shell", { q = true }))
		-- aisle lean-to roof
		local run = aisle + 1
		local rise = 4
		local ang = math.deg(math.atan2(rise, run))
		bp:rbox(
			math.sqrt(run * run + rise * rise),
			0.6,
			len + 1,
			ax + s * 0.5,
			AH + rise / 2 + 0.3,
			zc,
			0,
			0,
			-s * ang,
			o(Palette.slateRoof[1], "shell")
		)
		-- buttresses and lancet windows
		local bays = math.floor(len / 7)
		for i = 0, bays do
			local z = zs + i * len / bays
			bp:add("wedge", 1.6, AH + 2, 3, s * (W / 2 + 1.5), (AH + 2) / 2, z, 0, -s * 90, 0, o(Palette.ashlar[2]))
		end
		for i = 1, bays do
			local z = zs + (i - 0.5) * len / bays
			local glass = ({ "#3A5FA0", "#A0403A", "#C8A040", "#4A8A5A" })[bp.rng:int(1, 4)]
			bp:box(
				0.3,
				7,
				1.8,
				s * (W / 2 + 0.05),
				AH / 2,
				z,
				{ c = glass, m = "Glass", lod = "detail", tag = "window" }
			)
			bp:box(0.4, 1, 1.8, s * (W / 2 + 0.1), AH / 2 + 3.9, z, o(Palette.ashlar[3]))
			bp:box(
				0.3,
				5,
				1.6,
				s * (nave / 2 + 0.05),
				AH + 7.6,
				z,
				{ c = glass, m = "Glass", lod = "detail", tag = "window" }
			)
		end
	end
	Parts.roof(bp, look, {
		w = nave,
		d = len,
		zc = zc,
		y = NH,
		pitch = 55,
		ridgeAlongZ = true,
		eave = 0.8,
		verge = 0.6,
		thick = 0.7,
		roof = Palette.slateRoof[1],
		gable = stone,
		timber = nil,
	})
	-- apse: a cylinder half hidden in the nave end, with its own low cap
	bp:add("cyl", NH - 4, nave, nave, 0, (NH - 4) / 2, ze, 0, 0, 90, o(stone, "shell", { q = true }))
	bp:add("ball", nave + 1, 9, nave + 1, 0, NH - 4, ze, 0, 0, 0, o(Palette.slateRoof[1], "shell"))
	-- front tower with the portal and the rose window
	local tz = -D / 2 + towerD / 2
	local TH = 50 -- W12 (MAPY Z2): the Thorn Spire stands over the roofs from every gate (was 44)
	bp:box(towerD + 1, TH, towerD + 1, 0, TH / 2, tz + 0.5, o(stone, "shell", { q = true }))
	bp:box(towerD + 3, 0.8, towerD + 1, 0, NH, tz, o(Palette.ashlar[3]))
	bp:box(towerD + 3, 0.8, towerD + 1, 0, TH - 8, tz, o(Palette.ashlar[3]))
	-- portal: a projecting frame with a pointed gable (wimperg) over the door
	bp:box(9, 13, 1.2, 0, 6.5, -D / 2 - 0.6, o(Palette.ashlar[2], "shell", { q = true }))
	Parts.door(bp, look, 0, -D / 2 - 1.2, 5, 10, Palette.ashlar[3])
	bp:add("wedge", 1.2, 4, 4.5, -2.25, 15, -D / 2 - 0.6, 0, 90, 0, o(Palette.ashlar[2]))
	bp:add("wedge", 1.2, 4, 4.5, 2.25, 15, -D / 2 - 0.6, 0, -90, 0, o(Palette.ashlar[2]))
	bp:add(
		"cyl",
		0.3,
		6.5,
		6.5,
		0,
		19.5,
		-D / 2 - 0.1,
		0,
		90,
		0,
		{ c = "#4A6AB0", m = "Glass", lod = "detail", tag = "window" }
	)
	bp:add("cyl", 0.4, 7.4, 7.4, 0, 19.5, -D / 2 + 0.05, 0, 90, 0, o(Palette.ashlar[3]))
	for i = 0, 3 do
		bp:rbox(0.25, 6.4, 0.2, 0, 19.5, -D / 2 - 0.3, 0, 0, i * 45, o(Palette.ashlar[3], "fine"))
	end
	-- belfry openings and spire
	for _, f in { 0, 90, 180, 270 } do
		bp:push(0, 0, tz + 0.5, 0, f, 0)
		bp:box(2.2, 5, 0.3, -2, TH - 4, -(towerD + 1) / 2 - 0.05, o(Palette.glass, "detail", { jitter = 0 }))
		bp:box(2.2, 5, 0.3, 2, TH - 4, -(towerD + 1) / 2 - 0.05, o(Palette.glass, "detail", { jitter = 0 }))
		bp:pop()
	end
	for _, along in { true, false } do
		Parts.roof(bp, look, {
			w = towerD + 1,
			d = towerD + 1,
			zc = tz + 0.5,
			y = TH,
			pitch = 76,
			ridgeAlongZ = along,
			eave = 0.4,
			verge = 0.4,
			thick = 0.5,
			roof = Palette.slateRoof[2],
			gable = Palette.slateRoof[2],
			timber = nil,
		})
	end
	local spireTop = TH + (towerD + 1) / 2 * math.tan(math.rad(76))
	-- W12: the Thorn of Vael on the spire: a gilded spearhead (blade of two wedges and a socket ring) instead of the
	-- ball, its edge glowing warm at night (the "lamp" behaviour); the silhouette piece is in the shell
	local gold = { c = "#D8A93A", m = "Metal" }
	bp:box(0.4, 4, 0.4, 0, spireTop + 2, tz + 0.5, o(Palette.metal[1]))
	bp:add("cyl", 0.8, 1.1, 1.1, 0, spireTop + 4.2, tz + 0.5, 0, 0, 90, o(gold, "shell"))
	-- a wedge is full height at its +Z face: the two full faces meet in the middle, the slopes make the point
	bp:add("wedge", 0.5, 4.2, 1.1, 0, spireTop + 6.7, tz + 0.5 - 0.55, 0, 0, 0, o(gold, "shell"))
	bp:add("wedge", 0.5, 4.2, 1.1, 0, spireTop + 6.7, tz + 0.5 + 0.55, 0, 180, 0, o(gold, "shell"))
	bp:box(0.2, 3.6, 0.3, 0, spireTop + 6.5, tz + 0.5, { c = "#FFD878", m = "Neon", lod = "detail", tag = "lamp" })
	bp:light(0, spireTop + 6, tz + 0.5, "#FFE08A", 40, 1.3, "lamp")
	-- warm light from the portal at night and two braziers on the steps
	for _, s in { -1, 1 } do
		bp:add("cyl", 2.4, 1.2, 1.2, s * 5, 1.2, -D / 2 - 2.5, 0, 0, 90, o(Palette.metal[1], "shell"))
		bp:box(1, 0.8, 1, s * 5, 2.8, -D / 2 - 2.5, { c = "#FF9A3A", m = "Neon", lod = "detail", tag = "fire" })
		bp:light(s * 5, 3.4, -D / 2 - 2.5, "#FF9A50", 16, 1, "lamp")
	end
	return { name = sp.id, bp = bp, at = { x = sp.x, y = y0, z = sp.z, rot = sp.rot }, tag = "special" }
end

-- Keep on the castle hill; the curtain wall around the plateau is built by castleWall.
local function keep(sp: any, ground: Ground): Build
	local bp = Blueprint.new(seedOf(sp.id))
	local y0, lo = floorOf(sp, ground)
	local W = sp.w
	local stone: Swatch = { c = "#6E6962", m = "Cobblestone" }
	local H = 32
	bp:box(W + 1, y0 - lo + 1.5, W + 1, 0, -(y0 - lo + 1.5) / 2, 0, o(stone, "shell", { q = true }))
	bp:box(W, H, W, 0, H / 2, 0, o(stone, "shell", { q = true }))
	bp:box(W + 1, 0.7, W + 1, 0, H, 0, o(Palette.slate[1]))
	for _, f in { 0, 90, 180, 270 } do
		bp:push(0, 0, 0, 0, f, 0)
		local n = math.floor(W / 3.4)
		for i = 0, n - 1 do
			bp:box(1.9, 2.8, 1.2, -W / 2 + (i + 0.5) * W / n, H + 1.75, -W / 2 + 0.6, o(stone))
		end
		for _, y in { 10, 18, 25 } do
			bp:box(
				0.7,
				2.8,
				0.3,
				bp.rng:float(-W / 3, W / 3),
				y,
				-W / 2 - 0.05,
				o(Palette.glass, "detail", { tag = "window", jitter = 0 })
			)
		end
		bp:box(W + 0.6, 0.6, 0.6, 0, 13, -W / 2 - 0.2, o(Palette.slate[1]))
		bp:pop()
	end
	-- corner turrets
	for _, c in { { -1, -1 }, { 1, -1 }, { 1, 1 }, { -1, 1 } } do
		local x, z = c[1] * W / 2, c[2] * W / 2
		bp:add("cyl", H + 8, 6, 6, x, (H + 8) / 2, z, 0, 0, 90, o(stone, "shell", { q = true }))
		for i = 0, 5 do
			local ra = math.rad(i * 60)
			bp:rbox(1.4, 2, 0.9, x + math.sin(ra) * 2.7, H + 9, z + math.cos(ra) * 2.7, 0, i * 60, 0, o(stone))
		end
	end
	-- upper hall on the roof with a steep roof, and the banner
	local look = lookFor(bp, stone, Palette.slateRoof[1])
	bp:box(W - 10, 6, W - 10, 0, H + 3, 0, o(stone, "shell", { q = true }))
	Parts.roof(bp, look, {
		w = W - 10,
		d = W - 10,
		zc = 0,
		y = H + 6,
		pitch = 55,
		ridgeAlongZ = true,
		eave = 0.6,
		verge = 0.5,
		thick = 0.6,
		roof = Palette.slateRoof[1],
		gable = stone,
		timber = nil,
	})
	bp:add("cyl", 12, 0.4, 0.4, 0, H + 18, 0, 0, 0, 90, o(Palette.timber[1]))
	bp:box(6, 3.6, 0.15, 3.1, H + 22, 0, { c = "#6B2A24", m = "Fabric", lod = "detail", tag = "flag" })
	-- door with stairs, iron-bound
	Parts.door(bp, look, 0, -W / 2, 4, 7.5, Palette.ashlar[2])
	return { name = sp.id, bp = bp, at = { x = sp.x, y = y0, z = sp.z, rot = sp.rot }, tag = "special" }
end

-- Open forge: stone smithy with a roofed working bay in front, hearth, anvil, quench tub and a big chimney.
local function forge(sp: any, ground: Ground): Build
	local bp = Blueprint.new(seedOf(sp.id))
	local y0, lo = floorOf(sp, ground)
	local W, D = sp.w, sp.d
	local stone = Palette.rubble[1]
	local look = lookFor(bp, stone, Palette.shingles[2])
	local back = D * 0.55 -- closed stone part at the back
	local zb, zf = D / 2, D / 2 - back
	bp:box(W + 0.6, y0 - lo + 1.5, D + 0.6, 0, -(y0 - lo + 1.5) / 2, 0, o(stone, "shell", { q = true }))
	bp:box(W, 9, back, 0, 4.5, (zb + zf) / 2, o(stone, "shell", { q = true }))
	Parts.roof(bp, look, {
		w = W,
		d = back,
		zc = (zb + zf) / 2,
		y = 9,
		pitch = 42,
		ridgeAlongZ = false,
		eave = 1,
		verge = 0.6,
		thick = 0.6,
		roof = look.roof,
		gable = stone,
		timber = nil,
	})
	-- working bay: posts and a lean-to roof
	local bayD = D - back
	for _, x in { -W / 2 + 0.5, -W / 6, W / 6, W / 2 - 0.5 } do
		bp:box(0.8, 7.5, 0.8, x, 3.75, -D / 2 + 0.6, o(look.timber, "shell", { q = true }))
	end
	bp:box(W, 0.6, 0.8, 0, 7.6, -D / 2 + 0.6, o(look.timber))
	local ang = math.deg(math.atan2(2, bayD))
	bp:rbox(W + 1, 0.5, math.sqrt(bayD * bayD + 4) + 1, 0, 8.6, (zf - D / 2) / 2, -ang, 0, 0, o(look.roof, "shell"))
	-- hearth with fire, chimney with smoke
	local hx, hz = -W / 4, zf - 2
	bp:box(6, 3, 4, hx, 1.5, hz, o(Palette.brick[1], "shell", { q = true }))
	bp:box(4.4, 0.4, 2.6, hx, 3.1, hz, { c = "#FF7A2A", m = "Neon", lod = "detail", tag = "fire" })
	bp:light(hx, 4, hz, "#FF8A3A", 20, 1.6, "fire")
	bp:box(4, 4, 3, hx, 6, hz + 0.5, o(Palette.brick[1]))
	Parts.chimney(bp, hx, zf + 1, 8, 17, true)
	-- anvil, quench tub, grindstone, racks
	local ax, az = W / 8, -D / 2 + bayD / 2
	-- 2026-12-08: Blender anvil, quench tub and grindstone (Data/Kit); the slots sit on the models' bounding box
	-- middles (the horn, the tongs and the crank reach toward +X)
	bp:beginProp("prop:anvil", ax + 0.42, 0, az, 1, "detail")
	bp:add("cyl", 1.6, 1.8, 1.8, ax, 0.8, az, 0, 0, 90, o(Palette.timber[1]))
	bp:box(2.6, 0.9, 1.1, ax, 2, az, o(Palette.metal[2]))
	bp:add("wedge", 1.1, 0.8, 1, ax + 1.8, 2.05, az, 0, -90, 0, o(Palette.metal[2]))
	bp:endKit()
	bp:beginProp("prop:quenchTub", W / 3 + 0.2, 0, zf - 2, 1, "detail")
	bp:add("cyl", 1.6, 2.6, 2.6, W / 3, 0.8, zf - 2, 0, 0, 90, o(Palette.planks[1]))
	bp:add("cyl", 0.2, 2.2, 2.2, W / 3, 1.62, zf - 2, 0, 0, 90, { c = "#3A4A55", m = "Glass", lod = "detail" })
	bp:endKit()
	bp:beginProp("prop:grindstone", W / 2 - 3 + 0.35, 0, -D / 2 + 3, 1, "detail")
	bp:add("cyl", 0.6, 3, 3, W / 2 - 3, 2, -D / 2 + 3, 0, 0, 0, o(Palette.slate[2]))
	bp:endKit()
	for i = 0, 3 do
		bp:box(0.2, 3.4, 0.2, -W / 2 + 2 + i * 1.2, 4.5, zf - 0.4, o(Palette.metal[1], "fine"))
	end
	for _ = 1, 3 do
		Parts.barrel(bp, bp.rng:float(W / 4, W / 2 - 2), 0, bp.rng:float(zf + 1, zb - 2))
	end
	-- coal heap
	bp:add("ball", 4, 1.6, 3, -W / 2 + 3, 0.4, -D / 2 + 3, 0, 0, 0, { c = "#1E1C1A", m = "Slate", lod = "detail" })
	sign(bp, W / 2 - 1, 6.5, -D / 2 + 0.6, "#4A3424", "#8A8A8A")
	return { name = sp.id, bp = bp, at = { x = sp.x, y = y0, z = sp.z, rot = sp.rot }, tag = "special" }
end

-- Tournament ground (Ristalle). W28 (owner: "the arena looks like scattered sand with grass through the floor"):
-- a stone colosseum on its own foundation; the floor sits over the highest ground of the footprint (no terrain or
-- grass pokes through) and the packed sand of the fight is the yellow zone (city.arena half).
-- 2026-12-15 arena_bryla (audit arena_wyglad P1-P6, makieta_1): a landmark seen over the roofs. An octagon instead of
-- the square: a low inner wall round the sand, five rows of stone seats, an outer face of two arcade floors (the upper
-- arches glow amber at night: "lamp" pieces) under an attic (top ~34) with velarium masts, and navy canvas awnings
-- over the upper rows. The gates in the middle of the z-axis sides keep their 12-stud passage between two gate towers
-- (~46, a fire basket on each) under a gate block with the "Arena" sign (tag arenaSign, World/Layouts writes it); over
-- the north gate the Lantern of the Arena rises with a great fire at ~68, seen from the town gates (shell, so the
-- server and the far silhouette have it). The sand: two whole and two broken columns (point-symmetric, so both
-- sides get the same cover; they stop dashes and knockbacks, Skills/Push and Movement, no line of sight), a 1.2-stud
-- dais in the middle, two knee-high walls before the gates; the start spots stay free. Light: a fire basket on the
-- inner wall every 45 degrees and a ring of fire on chains from the gate towers over the dais. Colours of style C
-- (docs/wyglad/STYL.md): cool stone, navy cloth, gold only in the crests; the two sides' colours only on the pennants
-- of the inner wall behind the start spots. The judges' box on the west stand, navy with gold. Everything stays
-- inside the square of half + stands (tests/town.spec footprints, tests/arenabuild.spec, Data/Arena seats); one
-- generator for the city and the arena servers (Layouts/arena_pit), ~1400 pieces at most (four fields a server).
local OCT = math.tan(math.rad(22.5))
local ARENA_STONE = Palette.coolStone[1]
local ARENA_DARK = Palette.coolStone[2]
local ARENA_LIGHT = Palette.coolStone[3]
local ARENA_NAVY = { "#1E2A44", "#27334F" } -- banners, awnings, the judges' box (STYL.md: sztandar)
local ARENA_GOLD = "#C9A050" -- only the crests and the judges' trim
local ARENA_SIDES = { "#2F4652", "#6B3A2E" } -- side 1 (west start), side 2 (east start): muted pennants only
local ARENA_GLOW = "#FFB35C" -- STYL.md windows and lamps
local ARENA_SAND = { c = "#BCA987", m = "Sand" }

-- Geometry of the colosseum (apothems from the centre, heights over the floor); exported for the tests.
local ARENA = {
	WALL = 2.6, -- inner wall (the cap adds 0.4)
	ROWS = 5,
	ROW_DEPTH = 2.2,
	ROW0 = 3.2, -- top of the first row
	RISE = 2.4, -- per row
	FACE = 2, -- thickness of the outer face (apothems R - FACE .. R)
	FLOOR = 13, -- the outer face: lower arcade 0..13, upper arcade 13..25, attic 25..32.6, cornice to 34
	ARCADE = 25,
	TOP = 34,
	BAY = 14.9, -- arcade bay width
	GATE = 6, -- half width of the gate passage
	TOWER = { x0 = 6, x1 = 14, a0 = 45.6, a1 = 53.6, h = 45 }, -- gate towers (face frame: |x| and apothem)
	LANTERN = { base = 30, gallery = 56, fire = 68.6 },
	COLUMNS = { whole = { { -15, -15 }, { 15, 15 } }, broken = { { 15, -15 }, { -15, 15 } } },
	DAIS = { r = 6, step = 7.5, h = 1.2 },
	LOW_WALLS = { z = 27, half = 5, h = 1.6 },
	RING = { y = 21, r = 6.5 },
}
Specials.ARENA = ARENA

local function octSide(a: number): number
	return 2 * a * OCT
end

local function brazier(bp: BP, x: number, y: number, z: number, range: number)
	bp:beginProp("prop:brazierBowl", x, y, z, 1, "detail") -- 2026-12-08: Blender fire bowl (Data/Kit)
	bp:add("cyl", 1.2, 0.5, 0.5, x, y + 0.6, z, 0, 0, 90, o(Palette.metal[1]))
	bp:add("cyl", 0.7, 2, 2, x, y + 1.5, z, 0, 0, 90, o(Palette.metal[2]))
	bp:box(1.2, 0.8, 1.2, x, y + 2.1, z, { c = "#FF8A2A", m = "Neon", lod = "detail", tag = "fire" })
	bp:endKit()
	bp:light(x, y + 3, z, "#FF9A50", range, 1.4, "fire")
end

-- A crest: a navy lozenge with a gold one inside, on a face looking to -Z at z.
local function crest(bp: BP, x: number, y: number, z: number, size: number)
	bp:rbox(size, size, 0.2, x, y, z, 0, 0, 45, { c = ARENA_NAVY[1], m = "Fabric", lod = "detail", jitter = 0 })
	bp:rbox(
		size * 0.55,
		size * 0.55,
		0.24,
		x,
		y,
		z - 0.04,
		0,
		0,
		45,
		{ c = ARENA_GOLD, m = "SmoothPlastic", lod = "detail" }
	)
end

-- An arch of light (or of shadow) on a face looking to -Z at z: a rectangle with a round top.
local function arch(bp: BP, x: number, y0: number, h: number, w: number, z: number, opts: Blueprint.Options)
	bp:box(w, h, 0.1, x, y0 + h / 2, z, opts)
	bp:add("cyl", 0.1, w, w, x, y0 + h, z, 0, 90, 0, opts)
end

-- The two halves of a span cut by a centred gap (a gate), or the whole span.
local function spans(len: number, gap: number?): { { number } }
	if gap then
		return { { -len / 2, -gap }, { gap, len / 2 } }
	end
	return { { -len / 2, len / 2 } }
end

local function arena(sp: any, city: any, ground: Ground): Build
	local a = city.arena
	local bp = Blueprint.new(seedOf(sp.id))
	local h, st = a.half, a.stands
	local R = h + st
	local lo, hi = math.huge, -math.huge
	for i = -6, 6 do
		for j = -6, 6 do
			local g = ground(a.x + i * R / 6, a.z + j * R / 6)
			lo, hi = math.min(lo, g), math.max(hi, g)
		end
	end
	local y0 = hi + 0.3
	local base = y0 - lo + 1.5
	local flat = { jitter = 0 }
	local SAND = 0.3 -- top of the sand over the stone floor
	local WALL = ARENA.WALL
	local RD = ARENA.ROW_DEPTH
	local FA = R - ARENA.FACE -- inner side of the outer face
	local TOP = ARENA.TOP
	local T = ARENA.TOWER
	local tx = (T.x0 + T.x1) / 2
	local tz = (T.a0 + T.a1) / 2
	local tw, td = T.x1 - T.x0, T.a1 - T.a0
	local glow: Blueprint.Options =
		{ c = ARENA_GLOW, m = "Neon", lod = "detail", tag = "lamp", fxColor = ARENA_GLOW, jitter = 0 }
	local shadow: Blueprint.Options = o(Palette.soot, nil, flat)
	local fire: Blueprint.Options = { c = "#FF8A2A", m = "Neon", lod = "shell", col = false, tag = "fire", jitter = 0 }

	-- foundation (the stone floor of the passages and of the corner terraces) and the packed sand of the fight
	bp:box(2 * R, base, 2 * R, 0, -base / 2, 0, o(Palette.rubble[1], "shell", { q = true }))
	bp:box(2 * h, SAND, 2 * h, 0, SAND / 2, 0, o(ARENA_SAND, "shell", { q = true, jitter = 0 }))
	-- the centre: a dark ring round the dais, the dais with its step and a gold disc, the two start marks
	bp:add("cyl", 0.08, 18, 18, 0, SAND + 0.04, 0, 0, 0, 90, o(ARENA_DARK, nil, flat))
	bp:add(
		"cyl",
		0.6,
		2 * ARENA.DAIS.step,
		2 * ARENA.DAIS.step,
		0,
		SAND + 0.3,
		0,
		0,
		0,
		90,
		o(ARENA_DARK, "shell", flat)
	)
	local daisH = ARENA.DAIS.h
	bp:add(
		"cyl",
		daisH,
		2 * ARENA.DAIS.r,
		2 * ARENA.DAIS.r,
		0,
		SAND + daisH / 2,
		0,
		0,
		0,
		90,
		o(ARENA_STONE, "shell", flat)
	)
	bp:add("cyl", 0.06, 4, 4, 0, SAND + daisH + 0.03, 0, 0, 0, 90, o({ c = ARENA_GOLD, m = "Slate" }, nil, flat))
	for _, p in a.duel do
		bp:add("cyl", 0.1, 3.4, 3.4, p[1] - a.x, SAND + 0.05, p[2] - a.z, 0, 0, 90, o(ARENA_DARK, nil, flat))
	end
	-- cover on the sand: two whole columns and two broken ones with a fallen drum, point-symmetric round the centre
	for _, c in ARENA.COLUMNS.whole do
		local x, z = c[1], c[2]
		bp:box(3.8, 0.8, 3.8, x, SAND + 0.4, z, o(ARENA_STONE, "shell", flat))
		bp:add("cyl", 6, 2.8, 2.8, x, SAND + 3.8, z, 0, 0, 90, o(ARENA_LIGHT, "shell", flat))
		bp:box(3.6, 0.9, 3.6, x, SAND + 7.25, z, o(ARENA_STONE, "shell", flat))
		bp:add("cyl", 0.4, 3.2, 3.2, x, SAND + 1, z, 0, 0, 90, o(ARENA_STONE))
		bp:add("cyl", 0.4, 3.1, 3.1, x, SAND + 6.6, z, 0, 0, 90, o(ARENA_STONE))
	end
	for _, c in ARENA.COLUMNS.broken do
		local x, z = c[1], c[2]
		local s = if x > 0 then 1 else -1
		bp:box(3.8, 0.8, 3.8, x, SAND + 0.4, z, o(ARENA_STONE, "shell", flat))
		bp:add("cyl", 1.1, 2.8, 2.8, x, SAND + 1.35, z, 0, 0, 90, o(ARENA_LIGHT, "shell", flat))
		bp:add("cyl", 0.6, 2.7, 2.7, x + s * 0.15, SAND + 2.1, z, 12, 0, 90, o(ARENA_LIGHT, "shell", flat))
		bp:add("cyl", 2.4, 2.6, 2.6, x + s * 3.6, SAND + 1.3, z + s * 3.2, 0, 35, 0, o(ARENA_LIGHT, "shell", flat))
	end
	-- knee-high walls before the gates
	local lw = ARENA.LOW_WALLS
	for _, s in { -1, 1 } do
		bp:box(2 * lw.half, lw.h - 0.3, 1.2, 0, SAND + (lw.h - 0.3) / 2, s * lw.z, o(ARENA_STONE, "shell", flat))
		bp:box(2 * lw.half + 0.4, 0.3, 1.5, 0, SAND + lw.h - 0.15, s * lw.z, o(ARENA_LIGHT, "shell", flat))
	end

	for i = 0, 7 do
		local f = i * 45
		local diag = i % 2 == 1
		local gate = f == 0 or f == 180
		bp:push(0, 0, 0, 0, f, 0)
		-- a hair of height on the diagonal faces: their rows overlap the next face's at the inner corners
		local lift = if diag then 0.04 else 0
		local gap = if gate then ARENA.GATE else nil
		-- the stone border of the sand along the wall
		bp:box(octSide(h) - 1.2, 0.08, 1.4, 0, SAND + 0.04, -h + 0.7, o(ARENA_DARK, nil, flat))
		-- the inner wall with its cap
		for _, s in spans(octSide(h + 1), gap) do
			local cx, len = (s[1] + s[2]) / 2, s[2] - s[1]
			bp:box(
				len,
				WALL + lift,
				1,
				cx,
				(WALL + lift) / 2,
				-h - 0.5,
				o(ARENA_STONE, "shell", { q = true, jitter = 0 })
			)
			bp:box(len + 0.2, 0.4, 1.5, cx, WALL + 0.2 + lift, -h - 0.5, o(ARENA_LIGHT, nil, flat))
		end
		-- cloth on the wall: the sides' pennants behind the start spots (west and east), navy elsewhere
		if f == 90 or f == 270 then
			local colour = ARENA_SIDES[if f == 90 then 1 else 2]
			for _, x in { -9, 9 } do
				bp:box(2.2, 2, 0.12, x, WALL - 0.9, -h + 0.07, { c = colour, m = "Fabric", lod = "detail" })
				bp:add(
					"wedge",
					0.12,
					0.9,
					1.1,
					x - 0.55,
					WALL - 2.35,
					-h + 0.07,
					0,
					90,
					180,
					{ c = colour, m = "Fabric", lod = "fine" }
				)
				bp:add(
					"wedge",
					0.12,
					0.9,
					1.1,
					x + 0.55,
					WALL - 2.35,
					-h + 0.07,
					0,
					-90,
					180,
					{ c = colour, m = "Fabric", lod = "fine" }
				)
			end
		elseif diag then
			bp:box(5, 1.9, 0.12, 0, WALL - 0.9, -h + 0.07, { c = ARENA_NAVY[1], m = "Fabric", lod = "detail" })
		end
		-- a fire basket on the wall every 45 degrees (on the gates: on the inner arch over the passage)
		if not gate then
			brazier(bp, 0, WALL + 0.4, -h - 0.5, 26)
		end
		-- the stands: five rows of stone seats with a light front edge
		for k = 0, ARENA.ROWS - 1 do
			local a0 = h + 1 + k * RD
			local a1 = a0 + RD
			local top = ARENA.ROW0 + k * ARENA.RISE + lift
			for _, s in spans(octSide(a1), gap) do
				local cx, len = (s[1] + s[2]) / 2, s[2] - s[1]
				bp:box(len, top, RD, cx, top / 2, -(a0 + a1) / 2, o(ARENA_STONE, "shell", { q = true, jitter = 0 }))
				bp:box(len, 0.25, 0.8, cx, top + 0.12, -(a0 + 0.4), o(ARENA_LIGHT, nil, flat))
			end
		end
		-- the outer face: two arcade floors and the attic (on the gates only beside the towers)
		local L = octSide(R)
		for _, s in spans(L, if gate then T.x1 else nil) do
			local x0, x1 = s[1], s[2]
			local cx, len = (x0 + x1) / 2, x1 - x0
			bp:box(
				len,
				ARENA.ARCADE,
				ARENA.FACE,
				cx,
				ARENA.ARCADE / 2,
				-(FA + R) / 2,
				o(ARENA_STONE, "shell", { q = true })
			)
			bp:box(
				len,
				TOP - 1.4 - ARENA.ARCADE,
				1.6,
				cx,
				(TOP - 1.4 + ARENA.ARCADE) / 2,
				-(FA + 0.8),
				o(ARENA_STONE, "shell")
			)
			bp:box(len, 1.4, ARENA.FACE, cx, TOP - 0.7, -(FA + R) / 2, o(ARENA_LIGHT, "shell"))
			-- plinth, the string course between the floors and the cornice under the attic
			bp:box(len, 1.2, 0.5, cx, 0.6, -R - 0.2, o(ARENA_DARK))
			bp:box(len, 0.7, 0.6, cx, ARENA.FLOOR, -R - 0.25, o(ARENA_LIGHT))
			bp:box(len, 0.8, 0.8, cx, ARENA.ARCADE + 0.4, -R - 0.3, o(ARENA_LIGHT))
			-- the bays: dark arches below, amber arches above (outside and on the inner side over the top row)
			local n = math.max(1, math.floor(len / ARENA.BAY + 0.5))
			local bay = len / n
			local w = math.min(bay * 0.55, 7)
			for j = 1, n do
				local x = x0 + (j - 0.5) * bay
				arch(bp, x, 1.2, 7, w, -R - 0.05, shadow)
				arch(bp, x, ARENA.FLOOR + 1, 6.5, w * 0.8, -R - 0.05, glow)
				arch(bp, x, ARENA.FLOOR + 1, 6.5, w * 0.8, -FA + 0.05, glow)
				if j < n then
					bp:box(
						1.2,
						ARENA.ARCADE - 1.2,
						0.5,
						x0 + j * bay,
						(ARENA.ARCADE + 1.2) / 2,
						-R - 0.25,
						o(ARENA_LIGHT)
					)
				end
			end
		end
		-- a corner pier on the vertex at this face's +x end (each vertex once), turned to the bisector
		bp:push(L / 2 - 1.1 * math.sin(math.rad(22.5)), 0, -R + 1.1 * math.cos(math.rad(22.5)), 0, -22.5, 0)
		bp:box(2.6, TOP + 0.6, 2.6, 0, (TOP + 0.6) / 2, 0, o(ARENA_LIGHT, nil, flat))
		bp:pop()
		if not gate then
			-- the crest on the attic, velarium masts and two navy awnings over the upper rows
			crest(bp, 0, (TOP + ARENA.ARCADE) / 2 - 0.6, -R - 0.05, 3.4)
			for _, x in { -L / 3, 0, L / 3 } do
				bp:add("cyl", 6, 0.35, 0.35, x, TOP + 3, -R + 1, 0, 0, 90, o(Palette.timber[1]))
			end
			bp:box(
				0.12,
				1.6,
				2.6,
				0,
				TOP + 5,
				-R + 1 + 1.3,
				{ c = ARENA_NAVY[1], m = "Fabric", lod = "detail", tag = "flag" }
			)
			local aw = octSide(48.5) / 2
			for j, x in { -aw / 2, aw / 2 } do
				bp:rbox(
					aw - 0.4,
					0.15,
					8.6,
					x,
					29.1,
					-48.5,
					35.5,
					0,
					0,
					{ c = ARENA_NAVY[(i + j) % 2 + 1], m = "Fabric", lod = "detail" }
				)
			end
			-- the awnings' lower edge on a rope
			bp:box(octSide(45) - 1, 0.15, 0.15, 0, 26.6, -45, o(Palette.timber[1], "fine"))
		end
		if gate then
			-- the gate towers with fire baskets, banners and torches; weapon racks in the passage
			for _, s in { -1, 1 } do
				local x = s * tx
				bp:box(tw, T.h, td, x, T.h / 2, -tz, o(ARENA_STONE, "shell", { q = true }))
				bp:box(tw + 0.8, 2.6, td + 0.8, x, T.h - 1.3, -tz, o(ARENA_LIGHT, "shell"))
				bp:box(tw + 0.6, 1.6, td + 0.6, x, 0.8, -tz, o(ARENA_DARK))
				for _, y in { ARENA.FLOOR, ARENA.ARCADE + 0.4 } do
					bp:box(tw + 0.4, 0.7, td + 0.4, x, y, -tz, o(ARENA_LIGHT))
				end
				for _, m in { { -1, -1 }, { 0, -1 }, { 1, -1 }, { -1, 0 }, { 1, 0 }, { -1, 1 }, { 0, 1 }, { 1, 1 } } do
					bp:box(
						1.6,
						1.6,
						1.6,
						x + m[1] * (tw / 2 - 0.4),
						T.h + 0.8,
						-tz + m[2] * (td / 2 - 0.4),
						o(ARENA_LIGHT)
					)
				end
				brazier(bp, x, T.h, -tz, 34)
				bp:box(0.6, 2.4, 0.1, x, 18, -T.a1 - 0.05, shadow)
				bp:box(0.8, 3, 0.1, x, 30, -T.a1 - 0.05, glow)
				bp:box(0.6, 2.4, 0.1, x, 38, -T.a1 - 0.05, shadow)
				banner(bp, x, 21, -T.a1 - 0.6, 3.2, 8, ARENA_NAVY[1])
				crest(bp, x, 22, -T.a1 - 0.8, 1.4)
				-- torch at the passage mouth
				local ex = s * (T.x0 + 0.9)
				bp:box(0.3, 0.3, 1.2, ex, 8, -T.a1 - 0.6, o(Palette.metal[1]))
				bp:add("cyl", 1.4, 0.4, 0.4, ex, 8.7, -T.a1 - 1.1, 0, 0, 90, o(Palette.timber[1]))
				bp:box(0.6, 0.7, 0.6, ex, 9.7, -T.a1 - 1.1, { c = "#FF9A3A", m = "Neon", lod = "detail", tag = "fire" })
				bp:light(ex, 10.3, -T.a1 - 1.4, "#FF9A50", 18, 1.2, "fire")
				-- weapon racks against the passage walls (not colliding: the passage stays 12 studs wide)
				for r, zc in { -h - 6.5, -h - 10.5 } do
					local rx = s * (ARENA.GATE - 0.5)
					for _, dz in { -1.4, 1.4 } do
						bp:box(0.3, 3, 0.3, rx, 1.5, zc + dz, o(Palette.timber[1]))
					end
					bp:box(0.3, 0.3, 3.2, rx, 2.7, zc, o(Palette.timber[1]))
					for k = -1, 1 do
						bp:rbox(
							0.15,
							2.6,
							0.4,
							rx - s * 0.25,
							1.45,
							zc + k * 0.8,
							0,
							0,
							-s * 6,
							o(Palette.metal[2], "fine")
						)
					end
					local shield = if r == 1 then ARENA_NAVY[1] else ARENA_SIDES[if s < 0 then 1 else 2]
					bp:add(
						"cyl",
						0.2,
						1.8,
						1.8,
						rx - s * 0.2,
						1.2,
						zc + 2.4,
						0,
						0,
						0,
						o({ c = shield, m = "WoodPlanks" }, "fine")
					)
				end
				-- the inner arch's posts
				bp:box(2, 7.8, 1.6, s * 7, 3.9, -h - 1.8, o(ARENA_STONE, "shell", { q = true }))
				-- the gate arch's haunches under the gate block
				bp:add("wedge", td, 2.5, 3, s * (ARENA.GATE - 1.5), 10.75, -tz, 0, s * 90, 180, o(ARENA_STONE, "shell"))
			end
			-- the gate block over the passage with the "Arena" sign and the crest
			bp:box(2 * ARENA.GATE, 18, td, 0, 21, -tz, o(ARENA_STONE, "shell", { q = true }))
			bp:box(2 * ARENA.GATE + 0.6, 1, td + 0.6, 0, 30.3, -tz, o(ARENA_LIGHT))
			bp:box(1.4, 1.8, 0.3, 0, 11.4, -T.a1 - 0.1, { c = ARENA_GOLD, m = "Slate", lod = "detail", jitter = 0 })
			bp:box(
				10,
				2.6,
				0.3,
				0,
				16,
				-T.a1 - 0.3,
				{ c = "#2E2017", m = "WoodPlanks", lod = "shell", tag = "arenaSign" }
			)
			bp:box(10.6, 3.2, 0.1, 0, 16, -T.a1 - 0.1, o(Palette.metal[1]))
			crest(bp, 0, 23, -T.a1 - 0.05, 3.4)
			-- the inner arch over the passage with the gate's fire basket
			bp:box(16, 1.6, 1.6, 0, 8.6, -h - 1.8, o(ARENA_STONE, "shell", { q = true }))
			brazier(bp, 0, 9.4, -h - 1.8, 26)
			if f == 0 then
				-- the Lantern of the Arena over the north gate: a shaft, a gallery and an open iron basket with a great
				-- fire, all shell (the far silhouette and the server see it); the fire does not collide
				local lt = ARENA.LANTERN
				local sh = lt.gallery - lt.base
				bp:box(10, sh, 7, 0, lt.base + sh / 2, -tz, o(ARENA_STONE, "shell", { q = true }))
				bp:box(10.6, 0.7, 7.6, 0, 43, -tz, o(ARENA_LIGHT))
				for _, y in { 38, 49 } do
					bp:box(0.9, 3.4, 0.1, 0, y, -tz - 3.55, glow)
					bp:box(0.9, 3.4, 0.1, 0, y, -tz + 3.55, glow)
				end
				bp:box(13, 1.2, td, 0, lt.gallery + 0.6, -tz, o(ARENA_LIGHT, "shell"))
				local gy = lt.gallery + 1.2
				for _, p in { { -1, -1 }, { 1, -1 }, { -1, 1 }, { 1, 1 } } do
					bp:box(
						0.7,
						7.5,
						0.7,
						p[1] * 5.6,
						gy + 3.75,
						-tz + p[2] * 3.4,
						o(Palette.metal[1], "shell", { col = false })
					)
				end
				for _, dz in { -3.4, 3.4 } do
					bp:box(11.9, 0.5, 0.5, 0, gy + 7.5, -tz + dz, o(Palette.metal[1], "shell", { col = false }))
				end
				for _, dx in { -5.6, 5.6 } do
					bp:box(0.5, 0.5, 7.3, dx, gy + 7.5, -tz, o(Palette.metal[1], "shell", { col = false }))
				end
				bp:add("cyl", 1.8, 7, 7, 0, gy + 0.9, -tz, 0, 0, 90, o(Palette.metal[2], "shell", { col = false }))
				bp:box(5, 3.4, 5, 0, gy + 3.2, -tz, fire)
				bp:add(
					"ball",
					5.6,
					5.6,
					5.6,
					0,
					lt.fire - 4.6,
					-tz,
					0,
					0,
					0,
					{ c = "#FF9A3A", m = "Neon", lod = "shell", col = false, tag = "fire", jitter = 0 }
				)
				bp:add(
					"ball",
					3.2,
					3.2,
					3.2,
					0,
					lt.fire - 1.6,
					-tz,
					0,
					0,
					0,
					{ c = ARENA_GLOW, m = "Neon", lod = "shell", col = false, jitter = 0 }
				)
				bp:light(0, lt.fire - 4, -tz, "#FF9A50", 60, 2.5, "fire")
			else
				for _, x in { -4, 0, 4 } do
					bp:box(1.6, 1.4, 1.6, x, 31.5, -T.a1 + 0.8, o(ARENA_LIGHT))
				end
			end
		end
		if f == 90 then
			-- the judges' box on the west stand: a podium over the first two rows, columns, a navy canopy, two chairs
			local jf = -(h + 1)
			local pd = 2 * RD
			bp:box(14, 7, pd, 0, 3.5, jf - pd / 2, o(ARENA_STONE, "shell", { q = true }))
			bp:box(14.4, 0.6, 0.6, 0, 7.3, jf - 0.3, o(ARENA_LIGHT))
			bp:box(12, 2.4, 0.12, 0, 5.2, jf + 0.06, { c = ARENA_NAVY[1], m = "Fabric", lod = "detail" })
			bp:box(12, 0.35, 0.14, 0, 4.1, jf + 0.07, { c = ARENA_GOLD, m = "Fabric", lod = "detail" })
			bp:rbox(1.4, 1.4, 0.1, 0, 5.4, jf + 0.1, 0, 0, 45, { c = ARENA_GOLD, m = "SmoothPlastic", lod = "detail" })
			for _, x in { -6.5, 6.5 } do
				for _, z in { jf - 0.5, jf - 6 } do
					bp:add("cyl", 7, 0.8, 0.8, x, 10.5, z, 0, 0, 90, o(ARENA_LIGHT))
				end
			end
			bp:rbox(15, 0.3, 7.6, 0, 14.3, jf - 3.25, -6, 0, 0, { c = ARENA_NAVY[1], m = "Fabric", lod = "detail" })
			bp:box(15, 0.7, 0.15, 0, 13.9, jf + 0.7, { c = ARENA_GOLD, m = "Fabric", lod = "detail" })
			for _, x in { -2, 2 } do
				bp:box(2, 1.2, 1.8, x, 7.6, jf - 2.6, { c = "#4A2F22", m = "WoodPlanks", lod = "detail" })
				bp:box(2, 2.6, 0.3, x, 9.2, jf - 3.4, { c = ARENA_NAVY[2], m = "Fabric", lod = "detail" })
			end
			bp:light(0, 12.2, jf - 2.5, "#FFC88A", 18, 1, "lamp")
		end
		if diag then
			-- the sand's corner outside the octagon under a stone slab (the terrace at the foot of the outer face)
			bp:box(6, SAND + 0.02, 3, 0, (SAND + 0.02) / 2, -R - 1.5, o(Palette.rubble[1], "shell", flat))
		end
		bp:pop()
	end
	-- the ring of fire over the dais on four chains from the gate towers
	local ring = ARENA.RING
	local pts: { { number } } = {}
	for k = 0, 7 do
		local ang = math.rad(k * 45 + 22.5)
		table.insert(pts, { ring.r * math.cos(ang), ring.y, ring.r * math.sin(ang) })
	end
	for k = 1, 8 do
		local p, q = pts[k], pts[k % 8 + 1]
		bp:beam(p[1], p[2], p[3], q[1], q[2], q[3], 0.4, o(Palette.metal[1]))
		bp:add("cyl", 0.5, 1.4, 1.4, p[1], p[2] + 0.2, p[3], 0, 0, 90, o(Palette.metal[2]))
		bp:box(0.9, 0.9, 0.9, p[1], p[2] + 0.9, p[3], { c = "#FF8A2A", m = "Neon", lod = "detail", tag = "fire" })
	end
	for _, k in { 1, 4, 5, 8 } do
		local p = pts[k]
		local sx, sz = if p[1] > 0 then 1 else -1, if p[3] > 0 then 1 else -1
		bp:beam(p[1], p[2], p[3], sx * tx, T.h - 2, sz * tz, 0.25, o(Palette.metal[1]))
	end
	bp:light(0, ring.y - 1.5, 0, "#FF9A50", 46, 2, "fire")
	return { name = sp.id, bp = bp, at = { x = a.x, y = y0, z = a.z, rot = 0 }, tag = "special" }
end

-- Curtain wall around the castle plateau with round towers and a gatehouse where Ulica Zamkowa enters.
local function castleWall(city: any, out: { Build })
	local plateau
	for _, p in city.terrain.plateaus do
		if p.id == "castle" then
			plateau = p
		end
	end
	if not plateau then
		return
	end
	local cx, cz, n = 0, 0, #plateau.poly
	for _, v in plateau.poly do
		cx += v[1] / n
		cz += v[2] / n
	end
	local R = math.sqrt((plateau.poly[1][1] - cx) ^ 2 + (plateau.poly[1][2] - cz) ^ 2) - 4
	local road
	for _, r in city.terrain.ramps do
		if r.id == "zamkowa" then
			road = r
		end
	end
	local gateAngle = 0
	if road then
		local last = road.pts[#road.pts - 1]
		gateAngle = math.atan2(last[2] - cz, last[1] - cx)
	end
	local stone: Swatch = { c = "#6E6962", m = "Cobblestone" }
	local segs = 14
	for i = 0, segs - 1 do
		local a0 = gateAngle + (i + 0.5) / segs * math.pi * 2
		local a1 = gateAngle + (i + 1.5) / segs * math.pi * 2
		local isGate = i == segs - 1
		local ax, az = cx + math.cos(a0) * R, cz + math.sin(a0) * R
		local bx, bz = cx + math.cos(a1) * R, cz + math.sin(a1) * R
		local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
		local mx, mz = (ax + bx) / 2, (az + bz) / 2
		local bp = Blueprint.new(i + 900)
		local y = plateau.y
		local top = y + 11
		-- local -Z faces out (away from the centre)
		local rot = math.deg(math.atan2(-(bz - az), bx - ax))
		local fx, fz = -math.sin(math.rad(rot)), -math.cos(math.rad(rot))
		if (mx + fx - cx) ^ 2 + (mz + fz - cz) ^ 2 < (mx - cx) ^ 2 + (mz - cz) ^ 2 then
			rot += 180
		end
		if isGate then
			-- gatehouse over the road: two square towers and an arch
			for _, s in { -1, 1 } do
				bp:box(6, top + 6 - y + 2, 7, s * 7, (top + 6 + y - 2) / 2, 0, o(stone, "shell", { q = true }))
				for k = 0, 1 do
					bp:box(1.8, 2.4, 1.2, s * 7 + (k - 0.5) * 3, top + 7.2, -2.9, o(stone))
				end
			end
			bp:box(8, top - (y + 9), 7, 0, (top + y + 9) / 2, 0, o(stone, "shell", { q = true }))
			for k = 0, 2 do
				bp:box(1.8, 2.4, 1.2, -2.6 + k * 2.6, top + 1.2, -2.9, o(stone))
			end
			for _, s in { -1, 1 } do
				bp:add("wedge", 7, 2.4, 2.2, s * 2.9, y + 7.8, 0, 0, s * 90, 180, o(stone))
			end
			for k = 0, 4 do
				bp:box(0.3, 3, 0.3, -3 + k * 1.5, y + 9.5, -3, o(Palette.metal[1]))
			end
			bp:box(3, 4.5, 0.15, 0, top - 2, 3.6, { c = "#6B2A24", m = "Fabric", lod = "detail", tag = "flag" })
		else
			bp:box(len + 0.8, top - y + 3, 4, 0, (top + y - 3) / 2, 0, o(stone, "shell", { q = true }))
			bp:box(len + 1, 0.5, 4.6, 0, top + 0.25, 0, o(Palette.slate[1]))
			for k = 0, math.floor(len / 3.4) - 1 do
				bp:box(1.8, 2.4, 1, -len / 2 + (k + 0.5) * len / math.floor(len / 3.4), top + 1.7, -1.5, o(stone))
			end
		end
		table.insert(out, { name = "CastleWall", bp = bp, at = { x = mx, y = 0, z = mz, rot = rot }, tag = "wall" })
		-- tower on every other joint (not next to the gate)
		if i % 2 == 0 and i ~= 0 then
			local tbp = Blueprint.new(i + 950)
			tbp:add(
				"cyl",
				top + 6 - y + 3,
				8,
				8,
				0,
				(top + 6 + y - 3) / 2,
				0,
				0,
				0,
				90,
				o(stone, "shell", { q = true })
			)
			for k = 0, 7 do
				local ra = math.rad(k * 45)
				tbp:rbox(1.6, 2.4, 0.9, math.sin(ra) * 3.7, top + 7.2, math.cos(ra) * 3.7, 0, k * 45, 0, o(stone))
			end
			table.insert(
				out,
				{ name = "CastleTower", bp = tbp, at = { x = ax, y = 0, z = az, rot = 0 }, tag = "tower" }
			)
		end
	end
end

-- Builds every special building of the plan.
-- Style, house kind and floors of the house-like specials (everything without its own builder).
local HOUSE_LIKE: { [string]: { any } } = {
	default = { "burgher", "townhouse", 2 },
	guildHall = { "patrician", "townhouse", 3 },
	workshop = { "craft", "workshopHouse", 2 },
	apothecary = { "burgher", "townhouse", 2 },
	tavern = { "burgher", "townhouse", 3 },
	stable = { "craft", "workshopHouse", 1 },
	watermill = { "craft", "workshopHouse", 2 },
	granary = { "patrician", "townhouse", 3 },
	guardhouse = { "patrician", "townhouse", 2 },
}

function Specials.all(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	-- S95: helpers for the class vendors' buildings (Logic/TownGen/ClassHalls)
	local kit: ClassHalls.Kit = {
		houseLike = houseLike,
		seedOf = seedOf,
		lookFor = lookFor,
		floorOf = floorOf,
		banner = banner,
		o = o,
	}
	for _, sp in city.specials do
		local kind = sp.kind
		if kind == "marketHall" then
			table.insert(out, marketHall(sp, ground))
		elseif kind == "townHall" then
			table.insert(out, townHall(sp, ground))
		elseif kind == "temple" then
			table.insert(out, temple(sp, ground))
		elseif kind == "keep" then
			table.insert(out, keep(sp, ground))
		elseif kind == "forge" then
			table.insert(out, forge(sp, ground))
		elseif kind == "arena" then
			table.insert(out, arena(sp, city, ground))
		elseif kind == "hunterLodge" then
			table.insert(out, ClassHalls.hunterLodge(sp, ground, kit))
		elseif kind == "mageTower" then
			table.insert(out, ClassHalls.mageTower(sp, ground, kit))
		else
			-- house-like specials: a big house plus trimmings in its local frame
			local look = HOUSE_LIKE[kind] or HOUSE_LIKE.default
			local style, hk, floors = look[1], look[2], look[3]
			local bp, at, info = houseLike(sp, ground, style, hk, floors)
			local zf = info.zFront
			local G = info.ground
			-- the first upper storey juts out by up to 1 stud: things hung on it go in front of that
			local zu = zf - 1.1
			if kind == "guildHall" then
				banner(bp, -sp.w / 4, G + 4.5, zf - 1.6, 2.6, 7, "#2E4A6B")
				banner(bp, sp.w / 4, G + 4.5, zf - 1.6, 2.6, 7, "#2E4A6B")
				bp:add("cyl", 0.5, 4, 4, 0, G + 3.5, zu, 0, 90, 0, { c = "#C8A040", m = "Metal", lod = "detail" })
				bp:add("cyl", 10, 0.4, 0.4, 0, info.ridge + 4, (zf + info.zBack) / 2, 0, 0, 90, o(Palette.timber[1]))
				bp:box(
					5,
					3,
					0.15,
					2.6,
					info.ridge + 7.4,
					(zf + info.zBack) / 2,
					{ c = "#2E4A6B", m = "Fabric", lod = "detail", tag = "flag" }
				)
			elseif kind == "workshop" then
				sign(bp, sp.w / 2 - 2, 6, zf, "#4A3424", "#A0A0A8")
				for i = 0, 3 do
					bp:rbox(0.25, 4.5, 0.25, -sp.w / 4 + i * 0.9, 2.3, zf - 0.8, 12, 0, 0, o(Palette.metal[1]))
				end
				bp:box(4.6, 0.4, 0.8, -sp.w / 4 + 1.35, 1.2, zf - 1.3, o(Palette.timber[1]))
				bp:add(
					"cyl",
					0.3,
					2.6,
					2.6,
					sp.w / 4,
					4.5,
					zf - 0.25,
					0,
					90,
					0,
					{ c = "#7A2A22", m = "Metal", lod = "detail" }
				)
			elseif kind == "apothecary" then
				sign(bp, sp.w / 2 - 2, 6.5, zf, "#2E4A3A", "#5AA060")
				bp:box(6, 0.3, 1.2, 0, 1.6, zf - 1, o(Palette.planks[1]))
				for i = 0, 4 do
					local c = ({ "#5AA060", "#A04A8A", "#4A7AC0", "#C8A040", "#C0503A" })[i + 1]
					bp:add(
						"cyl",
						1,
						0.6,
						0.6,
						-2 + i,
						2.25,
						zf - 1,
						0,
						0,
						90,
						{ c = c, m = "Neon", lod = "fine", t = 0.2 }
					)
				end
				-- bunches of herbs drying under the jetty
				for i = 0, 5 do
					bp:box(0.5, 1.4, 0.5, -3 + i * 1.2, G - 1.2, zf - 0.5, { c = "#6A7A3A", m = "Grass", lod = "fine" })
				end
				bp:light(0, 3, zf - 1.5, "#7AE08A", 10, 0.5, "lamp")
			elseif kind == "tavern" then
				sign(bp, -sp.w / 2 + 2.5, 7, zf, "#3E2A1E", "#9A2A22")
				-- beer garden: two tables with benches in front of the door
				for _, x in { -sp.w / 4, sp.w / 4 } do
					bp:box(6, 0.3, 2.2, x, 2.6, zf - 5, o(Palette.planks[3]))
					bp:box(0.4, 2.4, 0.4, x - 2.4, 1.3, zf - 5, o(Palette.timber[1]))
					bp:box(0.4, 2.4, 0.4, x + 2.4, 1.3, zf - 5, o(Palette.timber[1]))
					bp:box(6, 0.3, 0.9, x, 1.5, zf - 3.4, o(Palette.planks[3]))
					bp:box(6, 0.3, 0.9, x, 1.5, zf - 6.6, o(Palette.planks[3]))
				end
				Parts.barrel(bp, sp.w / 2 - 1.6, 0, zf - 1.5)
				Parts.barrel(bp, sp.w / 2 - 3.8, 0, zf - 1.5)
				Parts.crate(bp, -sp.w / 2 + 1.5, 0, zf - 1.5, 1.6)
				-- lanterns hanging from the jetty
				for _, x in { -sp.w / 3, 0, sp.w / 3 } do
					bp:box(0.2, 1, 0.2, x, G - 0.6, zf - 0.6, o(Palette.metal[1]))
					bp:box(
						0.8,
						1,
						0.8,
						x,
						G - 1.6,
						zf - 0.6,
						{ c = "#FFD08A", m = "Neon", lod = "detail", t = 0.2, tag = "lamp" }
					)
					bp:light(x, G - 1.6, zf - 0.6, "#FFB860", 14, 0.7, "lamp")
				end
			elseif kind == "stable" then
				-- open stalls along the front: half doors, round hay bales, a trough
				local n = math.floor(sp.w / 6)
				for i = 0, n - 1 do
					local x = -sp.w / 2 + (i + 0.5) * sp.w / n
					bp:box(3.4, 2.6, 0.3, x, 1.3, zf - 0.2, o(Palette.planks[2]))
					if i % 2 == 0 then
						bp:add(
							"cyl",
							2.6,
							2.2,
							2.2,
							x + 1.5,
							1.1,
							zf - 2.2,
							0,
							90,
							0,
							{ c = "#C8A85A", m = "Grass", lod = "detail" }
						)
					end
				end
				bp:box(6, 1.2, 1.4, sp.w / 2 - 5, 0.6, zf - 4, o(Palette.planks[1]))
				bp:box(5.4, 0.2, 0.9, sp.w / 2 - 5, 1.15, zf - 4, { c = "#3A5A6A", m = "Glass", lod = "detail" })
			elseif kind == "watermill" then
				-- undershot water wheel behind the back wall, reaching into the river. Tag "wheel": the client spins
				-- every piece with this tag around the X axis of the "wheelAxle" piece of the same model.
				local wx, wy, wz = sp.w / 4, 2.5, info.zBack + 7
				bp:add(
					"cyl",
					4.6,
					1.2,
					1.2,
					wx,
					wy,
					wz,
					0,
					0,
					0,
					{ c = "#3A2C22", m = "Wood", lod = "detail", tag = "wheelAxle" }
				)
				for _, s in { -1, 1 } do
					bp:add(
						"cyl",
						0.3,
						13,
						13,
						wx + s * 0.9,
						wy,
						wz,
						0,
						0,
						0,
						{ c = "#5A4632", m = "WoodPlanks", lod = "detail", tag = "wheel" }
					)
					bp:box(0.8, wy + 4, 0.8, wx + s * 2.2, (wy - 4) / 2, wz, o(Palette.timber[1]))
				end
				for i = 0, 11 do
					local a = i * 30
					local ra = math.rad(a)
					bp:rbox(
						1.6,
						2.6,
						0.4,
						wx,
						wy + math.cos(ra) * 6.2,
						wz + math.sin(ra) * 6.2,
						a,
						0,
						0,
						{ c = "#4E3B2A", m = "WoodPlanks", lod = "detail", tag = "wheel" }
					)
				end
				-- millrace: a wooden trough from the wall over the top of the wheel
				bp:box(2.2, 0.8, 6, wx, wy + 7.4, info.zBack + 3, o(Palette.planks[1]))
			elseif kind == "granary" then
				-- hoist beam under the eaves with a rope and a sack
				bp:box(0.8, 0.8, 3.2, 0, info.top - 1, zf - 2.6, o(Palette.timber[1]))
				bp:box(0.1, 5, 0.1, 0, info.top - 4, zf - 3.8, { c = "#9A8A6A", m = "Fabric", lod = "fine" })
				bp:add(
					"ball",
					1.6,
					2,
					1.6,
					0,
					info.top - 7.2,
					zf - 3.8,
					0,
					0,
					0,
					{ c = "#B8A070", m = "Fabric", lod = "detail" }
				)
				for i = 0, 4 do
					bp:add(
						"ball",
						1.6,
						1.4,
						1.2,
						-sp.w / 4 + i * 1.3,
						0.6,
						zf - 1.5,
						0,
						0,
						0,
						{ c = "#B8A070", m = "Fabric", lod = "detail" }
					)
				end
			elseif kind == "guardhouse" then
				banner(bp, 0, G + 4, zf - 1, 3, 6, "#7A2A22")
				for i = 0, 2 do
					bp:rbox(0.25, 5, 0.25, sp.w / 4 + i * 0.9, 2.6, zf - 1.2, 10, 0, 0, o(Palette.metal[1]))
				end
				bp:add("cyl", 1.4, 2, 2, -sp.w / 4, 0.7, zf - 2.5, 0, 0, 90, o(Palette.metal[1]))
				bp:box(
					1.4,
					0.6,
					1.4,
					-sp.w / 4,
					1.6,
					zf - 2.5,
					{ c = "#FF8A2A", m = "Neon", lod = "detail", tag = "fire" }
				)
				bp:light(-sp.w / 4, 2.4, zf - 2.5, "#FF9A50", 14, 1, "fire")
			end
			table.insert(out, { name = sp.id, bp = bp, at = at, tag = "special" })
		end
	end
	castleWall(city, out)
	return out
end

-- S127: the Ristalle stands for the arena server map (World/Layouts/arena_pit): `plan.arena` has the shape of
-- Data/Town city.arena ({ x, z, half, stands, exit, duel }); unchanged from the city build.
Specials.arena = arena

-- 2026-12-15 arena_bryla (audit arena_wyglad P9): the lobby of a tournament server (Data/ArenaPit layout.lobby) as a
-- small courtyard: the stone platform (`half`, `height`: where TourneyService puts the players), a low wall round it with
-- an opening in the middle of every side, a fire in a stone bowl in the middle, four benches, a navy banner
-- on each corner and four lamp posts. Built by Layouts/arena_pit like the fields; the platform and the walls collide.
function Specials.arenaLobby(l: { x: number, z: number, half: number, height: number }): Build
	local bp = Blueprint.new(seedOf("arenaLobby"))
	local flat = { jitter = 0 }
	local H, S = l.height, l.half * 2
	bp:box(S + 4, H / 2, S + 4, 0, H / 4, 0, o(ARENA_DARK, "shell", flat))
	bp:box(S, H, S, 0, H / 2, 0, o(ARENA_STONE, "shell", { q = true, jitter = 0 }))
	for i = 0, 3 do
		bp:push(0, H, 0, 0, i * 90, 0)
		-- the wall along this side, open in the middle (4 studs each side of the centre line)
		for _, s in { -1, 1 } do
			local x0, x1 = s * 4, s * (l.half - 0.5)
			local cx, len = (x0 + x1) / 2, math.abs(x1 - x0)
			bp:box(len, 1.6, 1, cx, 0.8, -l.half + 0.5, o(ARENA_STONE, "shell", flat))
			bp:box(len + 0.3, 0.3, 1.3, cx, 1.75, -l.half + 0.5, o(ARENA_LIGHT, nil, flat))
		end
		-- a corner post with a navy banner and a lamp
		local cx, cz = l.half - 0.5, -l.half + 0.5
		bp:box(1.4, 6, 1.4, cx, 3, cz, o(ARENA_STONE, "shell", flat))
		bp:box(1.8, 0.5, 1.8, cx, 6.25, cz, o(ARENA_LIGHT, nil, flat))
		bp:box(
			0.9,
			1,
			0.9,
			cx,
			7,
			cz,
			{ c = ARENA_GLOW, m = "Neon", lod = "detail", tag = "lamp", fxColor = ARENA_GLOW }
		)
		bp:light(cx, 7.5, cz, "#FFC88A", 20, 1.2, "lamp")
		bp:box(0.12, 3.6, 1.6, cx - 0.76, 3.6, cz + 0.2, { c = ARENA_NAVY[1], m = "Fabric", lod = "detail" })
		crest(bp, cx - 0.84, 3.9, cz + 0.2, 0.8)
		-- a bench
		-- (off the side's centre line: the players appear on it, Layouts/arena_pit spawn point)
		bp:box(5, 0.5, 1.6, -5.5, 1, -l.half + 3.5, o(ARENA_LIGHT, "shell", flat))
		for _, x in { -7.5, -3.5 } do
			bp:box(0.8, 0.8, 1.2, x, 0.4, -l.half + 3.5, o(ARENA_DARK, nil, flat))
		end
		bp:pop()
	end
	-- the fire in the middle
	bp:add("cyl", 1, 5, 5, 0, H + 0.5, 0, 0, 0, 90, o(ARENA_DARK, "shell", flat))
	bp:add("cyl", 0.8, 3.6, 3.6, 0, H + 1.4, 0, 0, 0, 90, o(Palette.metal[2]))
	bp:box(2.2, 1.6, 2.2, 0, H + 2.4, 0, { c = "#FF8A2A", m = "Neon", lod = "detail", tag = "fire" })
	bp:light(0, H + 4, 0, "#FF9A50", 30, 1.6, "fire")
	return { name = "arenaLobby", bp = bp, at = { x = l.x, y = 0, z = l.z, rot = 0 }, tag = "special" }
end

return Specials
