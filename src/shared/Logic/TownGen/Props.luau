--!strict
-- Street furniture of the city (S21, MIASTO.md §7): market stalls, the fountain, wells, the pillory, the quest board,
-- the graveyard (Graveyard) and (S124) the Hall of Fame by the town hall. One Build per object. Pure.

local Blueprint = require("./Blueprint")
local Classes = require("../../Data/Classes")
local Furniture = require("./Furniture")
local Graveyard = require("./Graveyard")
local Kit = require("../../Data/Kit")
local KitSeat = require("../KitSeat")
local Leaderboards = require("../../Data/Leaderboards")
local Palette = require("./Palette")
local Parts = require("./Parts")
local Structures = require("./Structures")
local Town = require("../../Data/Town")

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

-- 2026-12-16 (miasto R05): the kit slot of a market stall by its id (Data/Kit.stallKind, else the id's own word:
-- "stall_herbs" -> "prop:stallHerbs" when that slot exists), nil: the generator's stall alone.
function Props.stallKey(id: string): string?
	local kind: string? = Kit.stallKind[id]
	if not kind then
		local word = string.match(id, "^stall_(%a+)")
		kind = if word then string.upper(string.sub(word, 1, 1)) .. string.sub(word, 2) else nil
	end
	local key = if kind then "prop:stall" .. kind else nil
	return if key and Kit.slots[key] then key else nil
end

-- 2026-12-16 (miasto R05): the props of the Blender market set (Data/Kit "prop:market<Kind>": Cart, Barrels, Crates,
-- AppleBasket, BasketRack, PriceBoard, Well, Table) at (x, y, z) of `bp`'s current frame turned `ry` degrees, the
-- front to the frame's -Z. Without the model a plain stand-in of its footprint (its collision either way).
local MARKET: { [string]: { number } } = {
	Cart = { 10.5, 5, 4.4 },
	Barrels = { 6, 2.8, 4.4 },
	Crates = { 5.7, 4.2, 3.5 },
	AppleBasket = { 3.5, 1.8, 2.7 },
	BasketRack = { 4.5, 5.7, 2.6 },
	PriceBoard = { 2.6, 4, 1.7 },
	Well = { 10, 7.8, 6 },
	Table = { 7.8, 8.2, 6.3 },
}
Props.MARKET_KINDS =
	table.freeze({ "Cart", "Barrels", "Crates", "AppleBasket", "BasketRack", "PriceBoard", "Well", "Table" })

-- R06 follow-up: the footprint (w along local X, d along local Z) of a market prop; Data/Town city `market` carries
-- the same numbers (docs/miasto/tools/plan.py MARKET_SIZE, tests/town.spec compares).
function Props.marketSize(kind: string): (number, number)
	local size = assert(MARKET[kind], `Props.marketSize: no market prop {kind}`)
	return size[1], size[3]
end

function Props.marketProp(bp: BP, kind: string, x: number, y: number, z: number, ry: number, lod: Blueprint.Lod?)
	local size = MARKET[kind]
	assert(size, `Props.marketProp: no market prop {kind}`)
	local l: Blueprint.Lod = lod or "shell"
	bp:push(x, y, z, 0, ry, 0)
	bp:beginProp("prop:market" .. kind, 0, 0, 0, 1, l)
	bp:box(
		size[1] * 0.8,
		size[2] * 0.6,
		size[3] * 0.8,
		0,
		size[2] * 0.3,
		0,
		o(Palette.planks[1], l, { q = true, col = l == "shell" })
	)
	bp:endKit()
	bp:pop()
end

-- Market stall: counter toward the customers (local -Z) inside the 10x5 footprint of Data/Town, the awning runs
-- back over the vendor, who stands behind the counter at local z = +6 (Data/Town npcs), between crates.
local function stall(st: any, ground: Ground): Build
	local bp = Blueprint.new(math.floor(st.x * 7 + st.z * 13) % 99991 + 11)
	local y0 = ground(st.x, st.z)
	local wood = Palette.pick(bp.rng, Palette.planks)
	local timber = Palette.timber[1]
	local zc = -1.3 -- counter centre
	-- 2026-12-16 (miasto R05): the whole stall is the Blender stall of its kind (Data/Kit "prop:stall<Kind>"), goods,
	-- awning, sign and lantern; the lamp's light and effect stay, the counter and the front posts keep the collision
	local key = Props.stallKey(st.id)
	if key then
		bp:beginProp(key, 0, 0, 0, 1, "shell")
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
	-- R06 follow-up: the market has several stalls of a kind ("stall_bread_2"): the generator's goods go by the kind
	local kindId = string.match(st.id, "^(stall_%a+)") or st.id
	local cols = GOODS[kindId] or GOODS.stall_merchant
	local rng = bp.rng
	if kindId == "stall_cloth" then
		for i = 0, 5 do
			local c = cols[i % #cols + 1]
			bp:add("cyl", 2.6, 0.9, 0.9, -3.4 + i * 1.35, 3.7, zc, 0, 90, 0, { c = c, m = "Fabric", lod = "detail" })
		end
		for i = 0, 2 do
			bp:box(1.6, 3.2, 0.1, -3 + i * 3, 6.2, 7.3, { c = cols[(i + 2) % #cols + 1], m = "Fabric", lod = "detail" })
		end
	elseif kindId == "stall_pottery" then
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
	elseif kindId == "stall_fish" then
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
	elseif kindId == "stall_bread" then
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
	elseif kindId == "stall_backpacker" then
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
	-- (2026-12-24: the market was near black at night: each stall lights its counter and the ground before it)
	bp:light(0, 6.3, -3, "#FFB860", 22, 1.7, "lamp")
	if key then
		bp:endKit()
	end
	-- 2026-12-22 (miasto R14): a vendor's stall carries its carved sign on the ridge (Kit.stallSign), the client's
	-- detail; it has no pieces of its own, so nothing stands there until the sign (and the Blender stall) is imported
	local sign = Kit.stallSign[st.id]
	if key and sign then
		bp:beginProp("prop:stallSign" .. sign, 0, Kit.STALL_RIDGE, 0, 1, "detail")
		bp:endKit()
	end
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

-- Draw well with a winch under a little shingle roof (the farms' and the other maps'; the city's own is `well`).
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
	-- 2026-12-23: the street furniture's well (the owner's rated model) on the client's detail level, its stone curb the
	-- collision; without the model a winch and a shingle roof stand over the curb
	bp:push(0, 0, 0, 0, bp.rng:float(0, 90), 0)
	Furniture.draw(bp, "well", 0)
	bp:pop()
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
	bp:light(3.4, 6, -1.6, "#FFB860", 14, 0.7, "lampSoft")
	return { name = "QuestBoard", bp = bp, at = { x = s.x, y = y0, z = s.z, rot = s.facing }, tag = "questboard" }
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
	-- 2026-12-10 (the Champions' Square): a stone dais under the board and the plinths, `dais` studs to each side of
	-- the board's axis and `daisFront` studs in front of it, with two banner poles in the emblem colour behind the board
	dais: number?,
	daisFront: number?,
}

-- Owner 2026-12-12 ("the 4 statues need fixing"): the plinths stay empty here; the server puts a marble figure of
-- the game's characters on each (World/FameStatues, Logic/FameStatue).
local GILT = { c = "#D4AE52", m = "Metal" }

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
		bp:light(x, 6.6, -1.6, "#FFB860", 14, 0.7, "lampSoft")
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
		bp:light(0, 1.2, -3.2, "#FFD7A0", 11, 0.8, "lampSoft")
		bp:pop()
	end
	return { name = spec.name, bp = bp, at = { x = b.x, y = y0, z = b.z, rot = b.facing }, tag = spec.tag }
end

-- 2026-12-23 (miasto R21, art/zespol/miasto/rynek-dodatki v3): the Hall of Fame by the town hall as one kit slot
-- "prop:fameHall" (the roofed pavilion with its four plinths, 1:1, its front to local -Z, its pivot the board's spot).
-- The writing surfaces stay their own parts at the same places as in `fameHall`, off the slot; the slot's shell pieces
-- are the stand-in until the import and the collision after (Kit.KEEP_PIECES): the floor, the posts on their feet, the
-- side boards, the wall round the board and over it, the plinths (their tops at FameStatue.TOP).
local PAVILION = {
	stone = { c = "#7E7A72", m = "Slate" },
	foot = { c = "#55524C", m = "Slate" },
	timber = { c = "#3B2A1F", m = "Wood" },
	boards = { c = "#6A5139", m = "WoodPlanks" },
	slate = { c = "#343B47", m = "Slate" },
}
local function pavilion(ground: Ground, spec: FameSpec): Build
	local b = spec.board
	local bp = Blueprint.new(1240)
	local y0 = ground(b.x, b.z)
	local p = PAVILION
	local function solid(w: number, d: number, lo: number, hi: number, x: number, z: number, sw: Palette.Swatch)
		bp:box(w, hi - lo, d, x, (lo + hi) / 2, z, o(sw, "shell", { q = true, jitter = 0 }))
	end
	bp:beginProp("prop:fameHall", 0, 0, 0, 1, "shell")
	solid(18.6, 6.35, 0, 0.4, 0, -1.43, p.stone)
	for _, x in { -7.45, 7.45 } do
		for _, z in { 0.35, -3.6 } do
			solid(1.8, 1.8, 0, 3, x, z, p.stone)
			solid(1, 1, 3, 10.3, x, z, p.timber)
		end
		solid(0.5, 2.5, 0.4, 2.8, x, -1.6, p.boards)
		-- the lanterns on the front posts: the model's glass takes their tag (on at night, TownFxController)
		bp:box(0.7, 0.9, 0.7, x, 6.3, -4.6, { c = "#FFB35C", m = "Neon", lod = "detail", tag = "lamp" })
	end
	-- the wall round the board (the board itself collides in the middle)
	solid(12.8, 0.7, 0.9, 2, 0, 0, p.boards)
	solid(12.8, 0.7, 8, 8.5, 0, 0, p.boards)
	for _, x in { -6.2, 6.2 } do
		solid(0.4, 0.7, 2, 8, x, 0, p.boards)
	end
	solid(14, 0.8, 8.3, 10.75, 0, 0.3, p.boards)
	bp:push(0, 0, -1.6, 0, 0, 0)
	smallRoof(bp, 18, 4, 14, 42, p.slate, "detail")
	bp:pop()
	local a = math.rad(b.facing)
	local cosA, sinA = math.cos(a), math.sin(a)
	local spots: { { number } } = {}
	for i, spot in spec.plinths do
		local dx, dz = spot.x - b.x, spot.z - b.z
		spots[i] = { dx * cosA - dz * sinA, dx * sinA + dz * cosA }
		solid(4.4, 4.4, 0, 0.5, spots[i][1], spots[i][2], p.foot)
		-- (the body behind the plaque's face, a base and a cornice as wide as the model's plinth)
		solid(3.7, 3.7, 0.5, 1, spots[i][1], spots[i][2], p.stone)
		solid(2.8, 2.8, 1, 3.2, spots[i][1], spots[i][2], p.stone)
		solid(3.7, 3.7, 3.2, 3.7, spots[i][1], spots[i][2], p.stone)
	end
	bp:endKit()
	-- the writing surfaces (before the stand-in's faces, in the model's gilt frames)
	bp:box(
		12,
		6,
		0.4,
		0,
		5,
		0,
		o({ c = "#3A2A1E", m = "SmoothPlastic" }, "shell", { tag = spec.boardTag, q = true, jitter = 0 })
	)
	for _, at in spots do
		bp:box(
			2.6,
			1.3,
			0.12,
			at[1],
			1.8,
			at[2] - 1.46,
			o(BRONZE, "shell", { tag = spec.plinthTag, col = false, q = false, jitter = 0 })
		)
		bp:light(at[1], 1.2, at[2] - 3.2, "#FFD7A0", 11, 0.8, "lampSoft")
	end
	for _, x in { -7.45, 7.45 } do
		bp:light(x, 6.3, -4.6, "#FFB860", 14, 0.7, "lampSoft")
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

-- S128: the arena plinths carry the bronze of the arena (one per bracket).
local function arenaEmblem(_i: number): string
	return "#B07A4A"
end

-- S130: the tournament plinths carry the champion's gold.
local function tourneyEmblem(_i: number): string
	return "#F2C14E"
end

-- R06 follow-up: one market prop of the plan (Data/Town city `market`) on the ground at its spot.
local function marketBuild(m: any, i: number, ground: Ground): Build
	local bp = Blueprint.new(5100 + i)
	Props.marketProp(bp, m.kind, 0, 0, 0, 0)
	return {
		name = `market_{i}_{m.kind}`,
		bp = bp,
		at = { x = m.x, y = ground(m.x, m.z), z = m.z, rot = m.rot },
		tag = "market",
	}
end

-- R06 follow-up: the water wheel of the Forge under the Mountain (Data/Town city `forgeWheel`), against the quay
-- wall below the forge's terrace by the Water Gate: the axle along local X into the wall (local -X), the wheel turning
-- in the channel (undershot). Tags "wheel" / "wheelAxle": TownFxController spins it like the mill's wheel. `y` is
-- the axle's height (the plan puts the wheel's foot in the water), `r` the wheel's radius.
-- 2026-12-16 (Studio, plan B: the Mage's Rock stood in the pond like a walled cylinder): a boulder in the water round
-- the rock, its foot on the bed and its back 1..2 studs out of the water; one shell stone, a smaller one leaning on it
-- (detail). `b` = { x, z, size }.
-- miasto R23 (2026-12-23, art/zespol/miasto/kwiaty-glazy v3): the kit slots "prop:boulderA" / "B" / "C" at the water's level,
-- the model at size / 3. The ball collides only while the model is not imported; with it tilted boxes do, one or two a
-- stone, whose tops lie on the stones' (the ball's top is up to 1.6 studs under the model's).
local WATER: number = (Town.city :: any).terrain.river.water
local BOULDER = { c = "#6A6560", m = "Slate" }
Props.BOULDER_KINDS = { "C", "A", "C", "B", "A", "B", "A", "C", "A" } -- the plan's nine, no two alike side by side
Props.BOULDER_SIZE = 3 -- the size the models were made for
-- { size, middle, turn (degrees, CFrame.Angles order) } at that size, in the slot's axes (the model turned half round),
-- from the water's level (art kwiaty-glazy collide.py)
Props.BOULDER_BOXES = {
	A = {
		{ 2.15, 5, 2.48, -1.33, 0.78, 1.96, -9, 20, 2 },
		{ 2.11, 5, 3.21, -0.57, 0.68, 0.76, 139, 10, 156 },
		{ 4.15, 5, 1.39, 1.32, -0.64, 0.44, -86, 63, 79 },
		{ 1.98, 5, 2.28, -2.72, -1.56, -0.79, -4, 41, 8 },
	},
	B = {
		{ 5.57, 5, 3.53, -0.1, -1.62, 0.67, -4, -7, 3 },
		{ 3.83, 2.28, 2.56, 0.6, 0.96, 0.73, 16, -24, 19 },
		{ 1.89, 5, 1.44, 2.68, -1.82, -1.33, -7, 40, 9 },
	},
	C = {
		{ 3.92, 5, 2.95, 0.81, -1.63, 0.17, 18, 20, -11 },
		{ 3.28, 5, 2.59, -1.46, -1.77, 0.28, -6, -13, 8 },
		{ 2.46, 5, 1.76, -0.25, -2.2, -1.99, -176, -10, 177 },
	},
} :: { [string]: { { number } } }
local function boulder(b: { number }, i: number, ground: Ground): Build
	local x, z, s = b[1], b[2], b[3]
	local bp = Blueprint.new(9100 + i)
	local bed = ground(x, z)
	local top = 1 + bp.rng:float(0, 1) + s * 0.15
	local h = top - bed
	local yaw = bp.rng:float(0, 180)
	-- 2026-12-17 (Studio: the boxes read as grey cubes): the stone is a stretched sphere half under the bed (its top
	-- at `top`, shell: seen from afar); a smaller stone leaning on it (detail)
	local kind = Props.BOULDER_KINDS[(i - 1) % #Props.BOULDER_KINDS + 1]
	local k = s / Props.BOULDER_SIZE
	bp:push(0, WATER - bed, 0, 0, yaw, 0)
	bp:beginProp("prop:boulder" .. kind, 0, 0, 0, k, "shell")
	bp:pop()
	bp:add(
		"ball",
		s * 2.1,
		h * 2,
		s * 1.7,
		0,
		0,
		0,
		bp.rng:float(-6, 6),
		yaw,
		bp.rng:float(-6, 6),
		o({ c = bp:jitter(BOULDER.c, 0.06), m = BOULDER.m }, "shell", { only = "plain" })
	)
	local t = s * 0.9
	bp:add(
		"ball",
		t * 1.5,
		t * 1.1,
		t * 1.3,
		s * 0.8,
		h - t * 0.35,
		s * 0.45,
		bp.rng:float(-20, 20),
		bp.rng:float(0, 180),
		bp.rng:float(-20, 20),
		o({ c = bp:jitter(BOULDER.c, 0.08), m = "Rock" }, "detail")
	)
	bp:push(0, WATER - bed, 0, 0, yaw, 0)
	for _, q in Props.BOULDER_BOXES[kind] do
		bp:rbox(
			q[1] * k,
			q[2] * k,
			q[3] * k,
			q[4] * k,
			q[5] * k,
			q[6] * k,
			q[7],
			q[8],
			q[9],
			o(BOULDER, "shell", { only = "model" })
		)
	end
	bp:pop()
	bp:endKit()
	return { name = `Boulder_{i}`, bp = bp, at = { x = x, y = bed, z = z, rot = 0 }, tag = "rocks" }
end

-- 2026-12-16 (Studio, plan B: the Rynek was a bare plain): a piece of the Rynek's furniture (Data/Town `plaza`, the
-- footprints of TownTerrain.plazaSize): a stone planter with a small oak (shell: seen across the square), a bench (the
-- kit's, detail), the market set's cart (shell, it collides), barrels and crates (detail).
Props.PLAZA_ROOM = 20 -- (at least: tests/town.spec keeps the furniture off the buildings)
local PLANTER = { c = "#9A948A", m = "Cobblestone" }
-- 2026-12-24: the flags of the arena's forecourt in the class colours: a tall flag along its pole (no crossbar over the
-- pole: nothing on it may read as a cross), and a fire bowl.
local PLAZA_FLAGS = { FlagWarrior = "#9A3A2C", FlagHunter = "#3E7A45", FlagMage = "#35609E", FlagCleric = "#B8963E" }
local function plazaPiece(p: any, i: number, ground: Ground): Build
	local bp = Blueprint.new(9300 + i)
	local kind = p.kind
	if kind == "planter" then
		-- miasto R21 (rynek-dodatki v3): the two flower planters in turn, a bench round each; the generator's bench,
		-- bowl and trunk are the stand-in and the collision (Kit.KEEP_PIECES "prop:plazaPlanter")
		bp:beginProp(if i % 2 == 1 then "prop:plazaPlanterA" else "prop:plazaPlanterB", 0, 0, 0, 1, "shell")
		bp:add("cyl", 1.35, 5.9, 5.9, 0, 0.675, 0, 0, 0, 90, o(PLANTER, "shell", { q = true }))
		bp:add("cyl", 0.75, 4, 4, 0, 1.725, 0, 0, 0, 90, o(PLANTER, "shell", { q = true }))
		bp:add("cyl", 0.1, 3.4, 3.4, 0, 2.1, 0, 0, 0, 90, o({ c = "#4A3A2A", m = "Ground" }, "detail"))
		Parts.tree(bp, 0, 2.1, 0, "oak", 0.55, "shell")
		bp:endKit()
	elseif kind == "bench" then
		Furniture.draw(bp, "bench", 0) -- 2026-12-23: the street furniture's stone bench, facing local -Z
	elseif PLAZA_FLAGS[kind] then
		bp:beginProp("prop:f" .. string.sub(kind, 2), 0, 0, 0, 1, "shell") -- miasto R29: "prop:flagWarrior" ...
		bp:box(1.8, 1.2, 1.8, 0, 0.6, 0, o({ c = "#6E6D69", m = "Slate" }, "shell"))
		bp:add("cyl", 16, 0.4, 0.4, 0, 8, 0, 0, 0, 90, o(Palette.timber[1], "shell"))
		bp:box(
			3,
			9,
			0.12,
			-1.75,
			11.2,
			0,
			{ c = PLAZA_FLAGS[kind], m = "Fabric", lod = "shell", col = false, tag = "flag" }
		)
		bp:endKit()
	elseif kind == "Brazier" then
		bp:beginProp("prop:brazierBowl", 0, 0, 0, 1.3, "detail")
		bp:add("cyl", 1.6, 0.7, 0.7, 0, 0.8, 0, 0, 0, 90, o(Palette.metal[1]))
		bp:add("cyl", 0.9, 2.6, 2.6, 0, 1.9, 0, 0, 0, 90, o(Palette.metal[2]))
		bp:box(1.5, 1, 1.5, 0, 2.7, 0, { c = "#FF8A2A", m = "Neon", lod = "detail", tag = "fire" })
		bp:endKit()
		bp:light(0, 3.8, 0, "#FF9A50", 24, 1.4, "fire")
	else
		Props.marketProp(bp, kind, 0, 0, 0, 0, if kind == "Cart" then "shell" else "detail")
	end
	return {
		name = `plaza_{i}_{kind}`,
		bp = bp,
		at = { x = p.x, y = ground(p.x, p.z), z = p.z, rot = p.rot or 0 },
		tag = "plaza",
	}
end

-- 2026-12-16 (Studio, plan B: the Forge's wheel turned 85 studs from the forge, alone by the Water Gate): a wooden
-- mill race from the Forge's east wall over the terrace to the quay, on posts, its water pouring onto the wheel's top
-- (Data/Town `forgeRace`: a / b = { x, z, trough floor y }, w = the trough's width). Shell: the floor and the two sides.
local function forgeRace(r: any, ground: Ground): Build
	local bp = Blueprint.new(7320)
	local mx, mz = (r.a[1] + r.b[1]) / 2, (r.a[2] + r.b[2]) / 2
	local ax, ay, az = r.a[1] - mx, r.a[3], r.a[2] - mz
	local bx, by, bz = r.b[1] - mx, r.b[3], r.b[2] - mz
	local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	local ux, uz = (bx - ax) / len, (bz - az) / len
	local nx, nz = -uz, ux
	local w = r.w
	local wood = { c = "#5A4330", m = "Wood" }
	bp:beam(ax, ay, az, bx, by, bz, w, o(wood, "shell", { q = true }), 0.4)
	for _, s in { -1, 1 } do
		local ox, oz = nx * s * (w / 2 - 0.15), nz * s * (w / 2 - 0.15)
		bp:beam(ax + ox, ay + 0.6, az + oz, bx + ox, by + 0.6, bz + oz, 0.3, o(wood, "shell"), 1.2)
	end
	bp:beam(
		ax,
		ay + 0.45,
		az,
		bx,
		by + 0.45,
		bz,
		w - 0.6,
		{ c = "#3E7FA8", m = "Glass", lod = "detail", t = 0.25, tag = "water" },
		0.2
	)
	-- the posts down to the ground (the terrace, the quay's top), every ~6 studs, not over the water
	local n = math.floor(len / 6)
	for i = 1, n do
		local t = i / (n + 1)
		local px, pz = ax + (bx - ax) * t, az + (bz - az) * t
		local top = ay + (by - ay) * t - 0.2
		local g = ground(mx + px, mz + pz)
		if g > 1 and top - g > 0.5 then
			for _, s in { -1, 1 } do
				local ox, oz = nx * s * (w / 2 - 0.2), nz * s * (w / 2 - 0.2)
				bp:box(0.5, top - g + 0.6, 0.5, px + ox, (top + g) / 2 - 0.3, pz + oz, o(wood, "detail"))
			end
		end
	end
	-- the fall onto the wheel's top
	bp:box(w - 0.8, 1.6, 0.3, bx + ux * 0.4, by - 0.6, bz + uz * 0.4, {
		c = "#BFE3F2",
		m = "Glass",
		lod = "detail",
		t = 0.35,
		tag = "waterfall",
	})
	return { name = "ForgeRace", bp = bp, at = { x = mx, y = 0, z = mz, rot = 0 }, tag = "race" }
end

local function waterWheel(w: any): Build
	local bp = Blueprint.new(7310)
	local r, y = w.r, w.y
	-- miasto R22 (art gospodarstwo v3): one kit slot, z 0 the water's level; its wheel's meshes turn (Data/Kit.SPIN), its
	-- pier, trestle and chute stand. The axle's own piece is unseen and turned half round: the wheel's top comes to the
	-- front (local -Z), the way the water falls from the chute behind and the art's paddles lean.
	bp:add(
		"box",
		0.2,
		0.2,
		0.2,
		0,
		y,
		0,
		0,
		180,
		0,
		{ c = "#3A2C22", m = "Wood", lod = "shell", tag = "wheelAxle", t = 1, col = false, q = false, jitter = 0 }
	)
	bp:beginKit("prop:forgeWheel", 0, 0, 0, 1, "shell")
	bp:add("cyl", 7, 1.4, 1.4, -2, y, 0, 0, 0, 0, { c = "#3A2C22", m = "Wood", lod = "detail" })
	for _, s in { -1, 1 } do
		bp:add(
			"cyl",
			0.35,
			r * 2,
			r * 2,
			s * 1.1,
			y,
			0,
			0,
			0,
			0,
			{ c = "#5A4632", m = "WoodPlanks", lod = "detail", tag = "wheel" }
		)
		bp:add(
			"cyl",
			0.5,
			r * 0.5,
			r * 0.5,
			s * 1.2,
			y,
			0,
			0,
			0,
			0,
			{ c = "#4A3A2A", m = "Wood", lod = "detail", tag = "wheel" }
		)
	end
	for i = 0, 15 do
		local a = i * 22.5
		local ra = math.rad(a)
		bp:rbox(
			2.6,
			2.8,
			0.4,
			0,
			y + math.cos(ra) * (r - 0.6),
			math.sin(ra) * (r - 0.6),
			a,
			0,
			0,
			{ c = "#4E3B2A", m = "WoodPlanks", lod = "detail", tag = "wheel" }
		)
	end
	-- the bearing: a timber block on the wall and an iron cap
	bp:box(1.6, 3, 3, -4.6, y, 0, o(Palette.timber[1], "detail"))
	bp:add("cyl", 0.6, 1.8, 1.8, -3.6, y, 0, 0, 0, 0, { c = "#4A4A4E", m = "Metal", lod = "detail" })
	-- the pier under the bearing, against the quay's wall
	bp:box(2.1, 8.4, 3.2, -3.25, 0.2, 0, o({ c = "#827C72", m = "Slate" }, "shell", { q = true }))
	bp:endKit()
	return { name = "ForgeWheel", bp = bp, at = { x = w.x, y = 0, z = w.z, rot = w.rot }, tag = "waterwheel" }
end

function Props.all(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	for _, st in city.stalls do
		table.insert(out, stall(st, ground))
	end
	for i, m in city.market or {} do
		table.insert(out, marketBuild(m, i, ground))
	end
	if city.forgeWheel then
		table.insert(out, waterWheel(city.forgeWheel))
	end
	if city.forgeRace then
		table.insert(out, forgeRace(city.forgeRace, ground))
	end
	for i, b in city.boulders or {} do
		table.insert(out, boulder(b, i, ground))
	end
	for i, p in city.plaza or {} do
		local piece = plazaPiece(p, i, ground)
		for _, slot in piece.bp.kits do
			if string.sub(slot.key, 1, 5) == "tree:" then
				slot.room = Props.PLAZA_ROOM -- miasto R21: a tree of the city (Data/Kit `town`), in the open square
			end
		end
		table.insert(out, piece)
	end
	table.insert(out, fountain(city, ground))
	for i, p in city.wells do
		table.insert(out, well(p, i, ground))
	end
	table.insert(out, questBoard(city, ground))
	table.insert(
		out,
		pavilion(ground, {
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
			name = "TourneyFameHall",
			dais = 19,
			daisFront = 13,
			tag = "tourneyFame",
		})
	)
	table.insert(out, Graveyard.build(city, ground)) -- miasto R20
	return out
end

return Props
