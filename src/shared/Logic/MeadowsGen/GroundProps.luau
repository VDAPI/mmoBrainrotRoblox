--!strict
-- The props of the Meadows' hunting grounds as their monsters' homes (open world, PLAN §10; placed by
-- MeadowsGen/Grounds). Every scene draws in its Build's frame (foot at the ground of the frame's origin, `gy` = the
-- ground under a local point): client detail and fine without collision, so nothing blocks a path; only the howling
-- tree's trunk is a server shape (seen from afar on its hill). Nothing with blood or wounds: bones are bleached,
-- carcasses are bones and feathers, honey is amber. Pure.

local Kit = require("./Kit")
local Palette = require("../TownGen/Palette")
local Parts = require("../TownGen/Parts")

local o = Kit.o

local GroundProps = {}

type Build = Kit.Build
type BP = Kit.BP
type Swatch = Kit.Swatch

local EARTH = { c = "#5A4A36", m = "Ground" }
local DARK_EARTH = { c = "#3A2E22", m = "Ground" }
local HOLE = { c = "#1E1812", m = "SmoothPlastic" }
local CLOVER = { c = "#4F7E3A", m = "LeafyGrass" }
local GOLD = { c = "#D8AE45", m = "Metal" }
local TIN = { c = "#A9ADB2", m = "Metal" }
local SILVER = { c = "#C8CCD2", m = "Metal" }
local HONEY = { c = "#D9952B", m = "SmoothPlastic" }
local COMB = { c = "#E8B64A", m = "SmoothPlastic" }
local FEATHER = { c = "#1C1C22", m = "Fabric" }
local MERCHANT = { c = "#3E5A7A", m = "Fabric" } -- the merchant's colours (MeadowsGen/Dressing, Landmarks.sunkenWagon)
local MERCHANT_SIGN = { c = "#C9A45C", m = "SmoothPlastic" }
local SACK = { c = "#9A845A", m = "Fabric" }
local REED = { c = "#7A8A4A", m = "Grass" }
local MOSS = { c = "#4E6A36", m = "Grass" }
local MUSHROOM = { c = "#B2523A", m = "SmoothPlastic" }
local CAP_DOT = { c = "#EDE3CF", m = "SmoothPlastic" }
local COPPER = { c = "#B8733A", m = "Slate" }
local IRON_ORE = { c = "#6A6A70", m = "Slate" }
local BERRY = { c = "#3A3A7A", m = "SmoothPlastic" }
local LEAF = { c = "#3F6A34", m = "LeafyGrass" }
local CARROT = { c = "#E07A2A", m = "SmoothPlastic" }
local RAG = { c = "#6A5A3A", m = "Fabric" }

export type Ground = (lx: number, lz: number) -> number

-- Small pieces --------------------------------------------------------------------------------------------------

local function sack(bp: BP, x: number, y: number, z: number, yaw: number, sw: Swatch?)
	bp:add("ball", 2, 2.2, 1.8, x, y + 0.9, z, 0, yaw, 0, o({ c = bp:jitter((sw or SACK).c, 0.1), m = "Fabric" }))
	bp:add("cyl", 0.5, 0.6, 0.6, x, y + 2, z, 0, 0, 90, o(Kit.rope, "fine"))
end

-- A heap of coins: a flat gold mound and a few loose coins round it.
local function coins(bp: BP, x: number, y: number, z: number, r: number)
	bp:add("ball", r * 2, r * 0.7, r * 2, x, y + r * 0.15, z, 0, 0, 0, o(GOLD))
	for k = 0, 5 do
		local a = k * 1.05 + r
		local d = r * (1.05 + (k % 2) * 0.35)
		bp:add("cyl", 0.12, 0.6, 0.6, x + math.cos(a) * d, y + 0.06, z + math.sin(a) * d, 0, 0, 90, o(GOLD, "fine"))
	end
end

local function coinSack(bp: BP, x: number, y: number, z: number, yaw: number)
	sack(bp, x, y, z, yaw, { c = "#7A6444", m = "Fabric" })
	bp:push(x, y, z, 0, yaw, 0)
	coins(bp, 0, 0, -1.6, 0.7)
	bp:pop()
end

-- A chest with its lid torn off and its lock broken, coins inside.
local function brokenChest(bp: BP, x: number, y: number, z: number, yaw: number)
	bp:push(x, y, z, 0, yaw, 0)
	local wood = Palette.door[1]
	bp:box(3, 1.5, 2, 0, 0.75, 0, o(wood))
	bp:box(3.1, 0.2, 2.1, 0, 0.2, 0, o(Kit.iron, "fine"))
	bp:box(2.7, 0.3, 1.7, 0, 1.4, 0, o(GOLD, "fine"))
	bp:rbox(3, 0.35, 2, 0.6, 0.5, 2.2, -70, 15, 0, o(wood)) -- the lid against the side
	bp:rbox(0.5, 0.6, 0.15, 1.6, 0.15, -1.4, 0, 30, 80, o(Kit.iron, "fine")) -- the lock on the ground
	bp:pop()
end

-- A goblet, a candlestick, a tin crown.
local function goblet(bp: BP, x: number, y: number, z: number, sw: Swatch, tipped: boolean)
	if tipped then
		bp:add("cyl", 1, 0.7, 0.7, x, y + 0.35, z, 0, 40, 0, o(sw, "fine"))
		return
	end
	bp:add("cyl", 0.12, 0.7, 0.7, x, y + 0.06, z, 0, 0, 90, o(sw, "fine"))
	bp:add("cyl", 0.6, 0.18, 0.18, x, y + 0.4, z, 0, 0, 90, o(sw, "fine"))
	bp:add("cyl", 0.6, 0.7, 0.7, x, y + 0.95, z, 0, 0, 90, o(sw, "fine"))
end

local function candlestick(bp: BP, x: number, y: number, z: number)
	bp:add("cyl", 0.15, 0.8, 0.8, x, y + 0.08, z, 0, 0, 90, o(SILVER, "fine"))
	bp:add("cyl", 1.6, 0.2, 0.2, x, y + 0.9, z, 0, 0, 90, o(SILVER, "fine"))
	bp:add("cyl", 0.5, 0.35, 0.35, x, y + 1.9, z, 0, 0, 90, o({ c = "#EDE6D2", m = "SmoothPlastic" }, "fine"))
end

local function crown(bp: BP, x: number, y: number, z: number, sw: Swatch)
	bp:add("cyl", 0.5, 1.4, 1.4, x, y + 0.25, z, 0, 0, 90, o(sw, "fine"))
	for k = 0, 4 do
		local a = k * 2 * math.pi / 5
		bp:rbox(
			0.25,
			0.6,
			0.12,
			x + math.cos(a) * 0.62,
			y + 0.75,
			z + math.sin(a) * 0.62,
			0,
			-math.deg(a) + 90,
			0,
			o(sw, "fine")
		)
	end
end

-- A long bone between two points (bleached), knobs at both ends.
local function bone(bp: BP, ax: number, ay: number, az: number, bx: number, by: number, bz: number, t: number)
	bp:beam(ax, ay, az, bx, by, bz, t, o(Kit.bone))
	bp:add("ball", t * 1.9, t * 1.9, t * 1.9, ax, ay, az, 0, 0, 0, o(Kit.bone, "fine"))
	bp:add("ball", t * 1.9, t * 1.9, t * 1.9, bx, by, bz, 0, 0, 0, o(Kit.bone, "fine"))
end

-- A deer's skull with its antlers, lying on the ground facing local -Z.
local function skull(bp: BP, x: number, y: number, z: number, yaw: number, antlers: boolean)
	bp:push(x, y, z, 0, yaw, 0)
	bp:add("ball", 1.4, 1.1, 1.6, 0, 0.5, 0, 0, 0, 0, o(Kit.bone))
	bp:rbox(0.8, 0.6, 1.4, 0, 0.35, -1, 10, 0, 0, o(Kit.bone))
	bp:box(0.3, 0.3, 0.1, -0.35, 0.65, -0.78, o(HOLE, "fine"))
	bp:box(0.3, 0.3, 0.1, 0.35, 0.65, -0.78, o(HOLE, "fine"))
	if antlers then
		for _, s in { -1, 1 } do
			bp:beam(s * 0.4, 0.9, 0.2, s * 1.4, 2.2, 0.8, 0.18, o(Kit.bone, "fine"))
			bp:beam(s * 1.4, 2.2, 0.8, s * 1.6, 3.1, 0.4, 0.14, o(Kit.bone, "fine"))
			bp:beam(s * 1, 1.7, 0.6, s * 0.9, 2.5, 0, 0.12, o(Kit.bone, "fine"))
		end
	end
	bp:pop()
end

-- Ribs: arcs of thin bones over a spine along local X.
local function ribs(bp: BP, x: number, y: number, z: number, yaw: number, len: number)
	bp:push(x, y, z, 0, yaw, 0)
	bp:rbox(len, 0.3, 0.3, 0, 0.25, 0, 0, 0, 0, o(Kit.bone))
	local n = math.max(3, math.floor(len / 0.9))
	for k = 1, n do
		local lx = -len / 2 + (k - 0.5) * len / n
		for _, s in { -1, 1 } do
			bp:rbox(0.16, 1.5 - math.abs(lx) * 0.2, 0.16, lx, 0.75, s * 0.55, s * 28, 0, 0, o(Kit.bone, "fine"))
		end
	end
	bp:pop()
end

local function feathers(bp: BP, x: number, y: number, z: number, n: number, spread: number)
	for k = 1, n do
		local a = k * 2.4
		local d = spread * ((k % 3) + 1) / 3
		bp:rbox(
			0.25,
			0.05,
			1.1,
			x + math.cos(a) * d,
			y + 0.05,
			z + math.sin(a) * d,
			0,
			math.deg(a),
			0,
			o(FEATHER, "fine")
		)
	end
end

-- A spiked log barrier (cheval de frise): a log along local X with sharpened stakes crossing it both ways.
local function spikedLog(bp: BP, gy: Ground, x: number, z: number, yaw: number, len: number)
	bp:push(x, 0, z, 0, yaw, 0)
	local y = gy(x, z)
	bp:add("cyl", len, 1, 1, 0, y + 1.6, 0, 0, 0, 0, o(Kit.bark))
	local n = math.max(2, math.floor(len / 2.2))
	for k = 1, n do
		local lx = -len / 2 + (k - 0.5) * len / n
		local s = if k % 2 == 0 then 1 else -1
		bp:rbox(0.35, 4.6, 0.35, lx, y + 1.6, 0, s * 42, 0, 0, o(Kit.timber))
		bp:rbox(0.2, 0.7, 0.2, lx, y + 1.6 + 2.1, s * 1.9, s * 42, 0, 0, o({ c = "#C8B896", m = "Wood" }, "fine"))
	end
	bp:pop()
end

-- A cage of bars on a plank floor with a roof; `captive`: a seated figure in the merchant's blue, head bowed.
local function cage(bp: BP, gy: Ground, x: number, z: number, yaw: number, captive: boolean)
	bp:push(x, gy(x, z), z, 0, yaw, 0)
	local w, h = 4.4, 4.6
	bp:box(w + 0.4, 0.4, w + 0.4, 0, 0.2, 0, o(Kit.planks))
	bp:box(w + 0.6, 0.4, w + 0.6, 0, h + 0.4, 0, o(Kit.planks))
	for _, c in { { -1, -1 }, { 1, -1 }, { 1, 1 }, { -1, 1 } } do
		bp:box(0.5, h, 0.5, c[1] * w / 2, h / 2 + 0.2, c[2] * w / 2, o(Kit.timber))
	end
	for k = 1, 4 do
		local t = -w / 2 + k * w / 5
		for _, s in { -1, 1 } do
			bp:box(0.15, h, 0.15, t, h / 2 + 0.2, s * w / 2, o(Kit.iron, "fine"))
			bp:box(0.15, h, 0.15, s * w / 2, h / 2 + 0.2, t, o(Kit.iron, "fine"))
		end
	end
	bp:box(1.2, 1.4, 0.2, 0, 2.6, -w / 2 - 0.15, o(Kit.iron, "fine")) -- the padlock plate
	if captive then
		bp:box(1.4, 1.6, 1, 0, 1.4, 0.6, o(MERCHANT)) -- body, sitting against the back
		bp:box(1.5, 0.6, 1.8, 0, 0.7, -0.2, o({ c = "#4A4036", m = "Fabric" })) -- legs drawn up
		bp:add("ball", 1, 1, 1, 0, 2.55, 0.45, 0, 0, 0, o({ c = "#D2A884", m = "SmoothPlastic" }))
		bp:rbox(1.15, 0.5, 1.15, 0, 2.95, 0.5, 18, 0, 0, o(MERCHANT_SIGN, "fine")) -- a merchant's cap
		bp:rbox(0.4, 1.4, 0.4, -0.75, 1.5, 0.2, -30, 0, 10, o(MERCHANT, "fine"))
		bp:rbox(0.4, 1.4, 0.4, 0.75, 1.5, 0.2, -30, 0, -10, o(MERCHANT, "fine"))
		bp:add("cyl", 0.6, 1, 1, 1.4, 0.5, -1.2, 0, 0, 90, o(Palette.planks[2], "fine")) -- a water bowl
	end
	bp:pop()
end

local function markedCrate(bp: BP, x: number, y: number, z: number, s: number, yaw: number)
	bp:push(x, y, z, 0, yaw, 0)
	bp:box(s, s, s, 0, s / 2, 0, o(Palette.planks[2]))
	bp:box(s * 0.55, s * 0.55, 0.08, 0, s * 0.55, -s / 2 - 0.05, o(MERCHANT, "fine"))
	bp:pop()
end

local function clothBolt(bp: BP, x: number, y: number, z: number, yaw: number, c: string)
	bp:add("cyl", 2.6, 0.9, 0.9, x, y + 0.45, z, 0, yaw, 0, o({ c = c, m = "Fabric" }))
end

local function cheese(bp: BP, x: number, y: number, z: number)
	bp:add("cyl", 0.7, 1.6, 1.6, x, y + 0.35, z, 0, 0, 90, o({ c = "#E2B84A", m = "SmoothPlastic" }))
end

local function pottery(bp: BP, x: number, y: number, z: number, broken: boolean)
	local clay = { c = "#A65A3A", m = "SmoothPlastic" }
	if broken then
		for k = 0, 3 do
			bp:rbox(
				0.7,
				0.12,
				0.5,
				x + math.cos(k * 1.6) * 0.7,
				y + 0.06,
				z + math.sin(k * 1.6) * 0.7,
				0,
				k * 50,
				8,
				o(clay, "fine")
			)
		end
	else
		bp:add("ball", 1.3, 1.5, 1.3, x, y + 0.75, z, 0, 0, 0, o(clay))
		bp:add("cyl", 0.4, 0.6, 0.6, x, y + 1.6, z, 0, 0, 90, o(clay, "fine"))
	end
end

local function lump(bp: BP, x: number, y: number, z: number, s: number, sw: Swatch)
	bp:rbox(s, s * 0.7, s * 0.9, x, y + s * 0.3, z, 12, x * 37 % 180, 8, o(sw, "fine"))
end

-- Scenes -----------------------------------------------------------------------------------------------------------
-- Each takes its Build and the ground function of the Build's frame.

-- Rabbit Fields: a grassy warren mound with burrow holes, dug earth and clover round it.
function GroundProps.warren(b: Build, gy: Ground)
	local bp = b.bp
	bp:add("ball", 7, 2.2, 5.5, 0, gy(0, 0) + 0.2, 0, 0, 20, 0, o({ c = "#5E7E3E", m = "Grass" }))
	for k = 0, 2 do
		local a = k * 2.2 + 0.4
		local x, z = math.cos(a) * 2.6, math.sin(a) * 2
		local y = gy(x, z)
		bp:rbox(1.4, 0.15, 1.2, x, y + 0.75, z, -18, math.deg(-a), 0, o(HOLE))
		bp:add("ball", 1.6, 0.6, 1.2, x + math.cos(a) * 1.3, y + 0.15, z + math.sin(a) * 1.3, 0, 0, 0, o(EARTH))
	end
	for k = 0, 3 do
		local a = k * 1.6 + 1
		local x, z = math.cos(a) * 4.4, math.sin(a) * 3.6
		bp:add("ball", 1.6, 0.4, 1.6, x, gy(x, z) + 0.1, z, 0, 0, 0, o(CLOVER, "fine"))
	end
end

-- Rabbit Fields: a carrot patch, tilled rows with green tops, a picket fence on three sides and a basket.
function GroundProps.carrotPatch(b: Build, gy: Ground)
	local bp = b.bp
	local w, d = 10, 7
	for row = 0, 3 do
		local z = -d / 2 + 0.9 + row * 1.75
		bp:box(w - 1, 0.35, 1, 0, gy(0, z) + 0.05, z, o(DARK_EARTH))
		for k = 0, 5 do
			local x = -w / 2 + 1.3 + k * 1.5
			local y = gy(x, z)
			bp:add("ball", 0.7, 0.9, 0.7, x, y + 0.55, z, 0, k * 30, 0, o(LEAF, "fine"))
			if (k + row) % 3 == 0 then
				bp:rbox(0.35, 0.8, 0.35, x + 0.6, y + 0.25, z + 0.2, 0, 0, 70, o(CARROT, "fine")) -- one pulled out
			end
		end
	end
	local corners = { { -w / 2, d / 2 }, { -w / 2, -d / 2 }, { w / 2, -d / 2 }, { w / 2, d / 2 } }
	for k = 1, 3 do
		local a, c = corners[k], corners[k + 1]
		Parts.fence(bp, a[1], gy(a[1], a[2]), a[2], c[1], gy(c[1], c[2]), c[2], "picket")
	end
	local x, z = w / 2 + 1.6, d / 2 - 0.6
	bp:add("cyl", 1.1, 1.6, 1.6, x, gy(x, z) + 0.55, z, 0, 0, 90, o({ c = "#9A7A4A", m = "Fabric" }))
	for k = 0, 2 do
		bp:rbox(0.3, 0.9, 0.3, x - 0.3 + k * 0.3, gy(x, z) + 1.2, z, 0, 0, 60 + k * 20, o(CARROT, "fine"))
	end
end

function GroundProps.clover(b: Build, gy: Ground)
	local bp = b.bp
	for k = 0, 5 do
		local a = k * 1.1
		local d = 0.6 + (k % 3) * 0.9
		local x, z = math.cos(a) * d, math.sin(a) * d
		bp:add("ball", 1.5, 0.45, 1.5, x, gy(x, z) + 0.12, z, 0, 0, 0, o(CLOVER, "fine"))
		if k % 2 == 0 then
			bp:add(
				"ball",
				0.35,
				0.35,
				0.35,
				x,
				gy(x, z) + 0.45,
				z,
				0,
				0,
				0,
				o({ c = "#E8D8E8", m = "SmoothPlastic" }, "fine")
			)
		end
	end
end

-- Wolf Hills: gnawed bones of the pack's prey, a deer skull with antlers, ribs.
function GroundProps.boneHeap(b: Build, gy: Ground)
	local bp = b.bp
	skull(bp, 0.8, gy(0.8, -0.6), -0.6, 30, true)
	ribs(bp, -1.4, gy(-1.4, 1.2), 1.2, 70, 3)
	for k = 0, 3 do
		local a = k * 1.7 + 0.3
		local x, z = math.cos(a) * 2.2, math.sin(a) * 2.2
		local y = gy(x, z) + 0.18
		bone(bp, x, y, z, x + math.cos(a + 1.2) * 1.6, y + 0.05, z + math.sin(a + 1.2) * 1.6, 0.22)
	end
	-- flattened, dried grass (2026-12-17: straw-coloured, not a lone green ball, tests/meadows.spec W28)
	bp:add("ball", 3.2, 0.25, 2.6, 0, gy(0, 0) + 0.05, 0, 0, 0, 0, o({ c = "#7D7A4C", m = "Grass" }, "fine"))
end

-- Wolf Hills: the lone dead tree on a hilltop the pack howls under (its trunk a server shape, seen from afar).
function GroundProps.howlTree(b: Build, gy: Ground)
	local bp = b.bp
	local y = gy(0, 0)
	bp:rbox(1.4, 14, 1.4, 0, y + 6.6, 0, 0, 0, 6, o(Kit.deadBark, "shell", { q = true }))
	bp:beam(-0.6, y + 9.5, 0, -4.6, y + 13.5, 0.8, 0.6, o(Kit.deadBark, "shell"))
	bp:beam(0.6, y + 11, 0, 4, y + 15.5, -1, 0.5, o(Kit.deadBark, "shell"))
	bp:beam(0.2, y + 7, 0.3, 2.6, y + 9, 2.8, 0.4, o(Kit.deadBark))
	bp:beam(-4.6, y + 13.5, 0.8, -5.6, y + 15.4, 0.4, 0.3, o(Kit.deadBark, "fine"))
	for k = 0, 3 do
		local a = k * 1.57 + 0.4
		bp:beam(
			0,
			y + 0.4,
			0,
			math.cos(a) * 2.6,
			gy(math.cos(a) * 2.6, math.sin(a) * 2.6) + 0.1,
			math.sin(a) * 2.6,
			0.5,
			o(Kit.deadBark)
		)
	end
	skull(bp, 2.2, gy(2.2, -1.6), -1.6, -20, false)
	bp:mark("perch", 4, y + 15.5 + Kit.SIT, -1, 0)
end

-- Wolf Hills: a den under leaning rocks, a hollow, a bed of flattened grass and bones at its mouth.
function GroundProps.den(b: Build, gy: Ground)
	local bp = b.bp
	local y = gy(0, 1.5)
	Kit.rock(bp, -2.6, gy(-2.6, 1.6) - 0.6, 1.6, 4.2, Kit.mossyStone, "detail")
	Kit.rock(bp, 2.6, gy(2.6, 1.8) - 0.6, 1.8, 4, Kit.stone, "detail")
	bp:rbox(7.5, 1.4, 4.5, 0, y + 3.4, 1.8, -8, 0, 4, o(Kit.stone)) -- the lintel rock
	bp:rbox(4, 2.6, 0.3, 0, y + 1.3, 3.6, 0, 0, 0, o(HOLE))
	bp:add("ball", 4.2, 0.3, 3, 0, gy(0, -0.8) + 0.08, -0.8, 0, 0, 0, o({ c = "#7A7A4A", m = "Grass" }, "fine"))
	for k = 0, 2 do
		local x = -1.6 + k * 1.6
		local z = -2.4 - (k % 2) * 0.6
		bone(bp, x, gy(x, z) + 0.15, z, x + 1.1, gy(x, z) + 0.2, z - 0.8, 0.2)
	end
	bp:add("ball", 0.9, 0.5, 0.9, 2.4, gy(2.4, -1.8) + 0.2, -1.8, 0, 0, 0, o({ c = "#BDB6A4", m = "Fabric" }, "fine")) -- a tuft of wool
end

-- Toad Mire: a bed of low reeds at the water's edge with cattails (2026-12-25: up to 5.4 tall, they hid the toads).
function GroundProps.reeds(b: Build, gy: Ground)
	local bp = b.bp
	for k = 0, 13 do
		local a = k * 2.39
		local d = 0.4 + (k % 5) * 0.7
		local x, z = math.cos(a) * d, math.sin(a) * d
		local h = 0.7 + (k % 4) * 0.12
		bp:rbox(
			0.18,
			h,
			0.18,
			x,
			gy(x, z) + h / 2,
			z,
			(k % 3 - 1) * 6,
			0,
			(k % 2) * 8 - 4,
			o(REED, if k % 2 == 0 then "detail" else "fine")
		)
		if k % 3 == 0 then
			bp:add(
				"cyl",
				0.35,
				0.24,
				0.24,
				x,
				gy(x, z) + h - 0.1,
				z,
				0,
				0,
				90,
				o({ c = "#5A3A22", m = "Fabric" }, "fine")
			)
		end
	end
end

-- Toad Mire: toadstools round a mossy log.
function GroundProps.toadstools(b: Build, gy: Ground)
	local bp = b.bp
	bp:add("cyl", 5, 1.1, 1.1, 0, gy(0, 0) + 0.5, 0, 0, 30, 0, o(Kit.bark))
	bp:rbox(4.4, 0.25, 1, 0, gy(0, 0) + 1.05, 0, 0, 30, 0, o(MOSS, "fine"))
	for k = 0, 5 do
		local a = k * 1.05 + 0.5
		local x, z = math.cos(a) * 2.2, math.sin(a) * 1.6
		local y = gy(x, z)
		local s = 0.6 + (k % 3) * 0.25
		bp:add("cyl", s * 1.1, 0.25, 0.25, x, y + s * 0.55, z, 0, 0, 90, o(CAP_DOT, "fine"))
		bp:add("ball", s * 1.3, s * 0.6, s * 1.3, x, y + s * 1.1, z, 0, 0, 0, o(MUSHROOM))
	end
end

-- Toad Mire: flat stones at the shore the toads sit on.
function GroundProps.toadStones(b: Build, gy: Ground)
	local bp = b.bp
	for k = 0, 3 do
		local x, z = -2 + k * 1.4, (k % 2) * 1.2 - 0.6
		bp:rbox(1.8, 0.5, 1.5, x, gy(x, z) + 0.15, z, 0, k * 35, 4, o(Kit.mossyStone))
	end
end

-- Old Forest: earth churned by boars, clods and acorns.
function GroundProps.rooting(b: Build, gy: Ground)
	local bp = b.bp
	bp:rbox(6, 0.3, 4, 0, gy(0, 0) + 0.02, 0, 0, 15, 0, o(DARK_EARTH))
	for k = 0, 6 do
		local a = k * 0.9
		local d = 1 + (k % 3) * 0.9
		local x, z = math.cos(a) * d * 1.4, math.sin(a) * d
		bp:add("ball", 1, 0.5, 0.8, x, gy(x, z) + 0.2, z, 0, k * 40, 0, o(EARTH, "fine"))
	end
	for k = 0, 4 do
		local x, z = 2.6 - k * 0.5, -1.8 + (k % 2) * 0.5
		bp:add(
			"ball",
			0.35,
			0.45,
			0.35,
			x,
			gy(x, z) + 0.2,
			z,
			0,
			0,
			0,
			o({ c = "#7A5432", m = "SmoothPlastic" }, "fine")
		)
	end
end

-- Old Forest: a fallen oak along local X, moss on top, its root plate standing up at one end.
function GroundProps.fallenOak(b: Build, gy: Ground)
	local bp = b.bp
	local len = 13
	local ya, yb = gy(-len / 2, 0), gy(len / 2, 0)
	bp:beam(-len / 2, ya + 1, 0, len / 2, yb + 0.9, 0, 1.9, o(Kit.bark))
	bp:beam(-len / 2 + 1, ya + 2, 0, len / 2 - 1, yb + 1.9, 0, 0.9, o(MOSS, "fine"), 0.3)
	bp:add("cyl", 0.6, 5, 5, len / 2 + 0.4, yb + 1.9, 0, 0, 0, 0, o(EARTH))
	for k = 0, 4 do
		local a = k * 1.25
		bp:beam(
			len / 2 + 0.6,
			yb + 1.9,
			0,
			len / 2 + 1.2,
			yb + 1.9 + math.sin(a) * 3,
			math.cos(a) * 3,
			0.35,
			o(Kit.bark, "fine")
		)
	end
	bp:beam(-1, ya + 1.8, 0.5, -2.6, ya + 4.2, 2.4, 0.4, o(Kit.bark)) -- a broken bough
end

-- Old Forest: a stump with acorns heaped at its foot.
function GroundProps.acorns(b: Build, gy: Ground)
	local bp = b.bp
	bp:add("cyl", 1.6, 2.4, 2.4, 0, gy(0, 0) + 0.7, 0, 0, 0, 90, o(Kit.bark))
	bp:add("cyl", 0.1, 2.2, 2.2, 0, gy(0, 0) + 1.52, 0, 0, 0, 90, o({ c = "#B89A6A", m = "Wood" }, "fine"))
	for k = 0, 8 do
		local a = k * 0.7
		local d = 1.7 + (k % 3) * 0.3
		local x, z = math.cos(a) * d, math.sin(a) * d
		bp:add("ball", 0.4, 0.5, 0.4, x, gy(x, z) + 0.2, z, 0, 0, 0, o({ c = "#7A5432", m = "SmoothPlastic" }, "fine"))
	end
end

-- Crow Field: an old rail fence along local X with spans gone and posts leaning.
function GroundProps.brokenFence(b: Build, gy: Ground)
	local bp = b.bp
	local wood = Palette.greyPlanks[1]
	for k = 0, 4 do
		local x = -8 + k * 4
		local lean = (k % 3 - 1) * 12
		bp:rbox(0.4, 3.2, 0.4, x, gy(x, 0) + 1.3, 0, lean, 0, (k % 2) * 8, o(wood))
		if k < 4 and k ~= 2 then
			local x2 = x + 4
			bp:beam(x, gy(x, 0) + 1.2, 0, x2, gy(x2, 0) + 1.1, 0, 0.3, o(wood))
			if k ~= 0 then
				bp:beam(x, gy(x, 0) + 2.3, 0, x2, gy(x2, 0) + 2.3, 0, 0.3, o(wood))
			end
		end
	end
	bp:rbox(4, 0.3, 0.3, 1.8, gy(1.8, 1) + 0.15, 1, 0, 25, 0, o(wood)) -- a fallen rail
end

-- Crow Field: a carcass long picked clean: ribs, a skull, scattered black feathers.
function GroundProps.carcass(b: Build, gy: Ground)
	local bp = b.bp
	ribs(bp, 0, gy(0, 0), 0, 20, 3.6)
	skull(bp, 2.6, gy(2.6, -0.6), -0.6, -60, false)
	bone(bp, -2.6, gy(-2.6, 1) + 0.18, 1, -1.2, gy(-1.2, 2) + 0.18, 2, 0.22)
	feathers(bp, 0, gy(0, 0), 0, 9, 3)
end

-- Crow Field: rotting sheaves and a straw bale.
function GroundProps.sheaves(b: Build, gy: Ground)
	local bp = b.bp
	for k = 0, 2 do
		local x, z = -2 + k * 2, (k % 2) * 1.4
		local y = gy(x, z)
		bp:rbox(1.2, 2.6, 1.2, x, y + 1.2, z, (k - 1) * 14, k * 40, 0, o({ c = "#8A7A48", m = "Grass" }))
		bp:add("cyl", 0.3, 1.3, 1.3, x, y + 1.3, z, 0, 0, 90, o(Kit.rope, "fine"))
	end
	bp:rbox(3, 1.4, 1.8, 1, gy(1, -2.2) + 0.7, -2.2, 0, 12, 0, o({ c = "#7A6A40", m = "Grass" }))
	feathers(bp, 0, gy(0, 0), 0, 4, 2.4)
end

-- Bandit Road: cover by the road for an ambush (variant 1 brush pile, 2 crate wall, 3 spiked log), its front (local
-- -Z) toward the road.
function GroundProps.cover(b: Build, gy: Ground, variant: number)
	local bp = b.bp
	if variant == 1 then
		for k = 0, 6 do
			local x = -3 + k
			local y = gy(x, 0)
			bp:rbox(0.4, 0.4, 3.6, x, y + 1 + (k % 2) * 0.6, 0, 30 + k * 13, k * 25, 0, o(Kit.deadBark))
		end
		for k = 0, 3 do
			local x = -2.4 + k * 1.6
			bp:add("ball", 2.4, 2, 2, x, gy(x, 0.6) + 1, 0.6, 0, 0, 0, o({ c = "#4E6234", m = "LeafyGrass" }))
		end
	elseif variant == 2 then
		for k = 0, 2 do
			local x = -2.4 + k * 2.4
			Parts.crate(bp, x, gy(x, 0), 0, 2.2)
		end
		Parts.crate(bp, -1.2, gy(-1.2, 0) + 2.2, 0, 2)
		Parts.barrel(bp, 3.8, gy(3.8, 0.4), 0.4)
		bp:rbox(5, 0.12, 3.2, 0, gy(0, 0.8) + 2.45, 0.8, 8, 0, 4, o(RAG)) -- a tarp over them
	else
		spikedLog(bp, gy, 0, 0, 0, 7)
	end
end

-- Bandit Road: the spiked log barrier on a road's shoulder ("zasieki z kłód"), along local X.
function GroundProps.spikedBarrier(b: Build, gy: Ground)
	spikedLog(b.bp, gy, 0, 0, 0, 8)
end

-- Bandit Road: a merchant's wagon tipped on its side off the road, its goods spilled and rifled: marked crates (some
-- broken open), barrels, grain sacks, bolts of cloth, a cheese, pots, an emptied strongbox. Local -Z toward the road.
function GroundProps.lootedWagon(b: Build, gy: Ground)
	local bp = b.bp
	local wood = Palette.planks[1]
	local y = gy(0, 1)
	-- the body on its side (floor facing the road), a wheel up, a wheel off
	bp:rbox(8, 3.4, 0.4, 0, y + 1.7, 2.2, 0, 0, 0, o(wood))
	bp:rbox(8, 0.35, 3, 0, y + 0.2, 1, 0, 0, 0, o(wood))
	bp:rbox(8, 0.35, 3, 0, y + 3.3, 1, 0, 0, 0, o(wood))
	bp:rbox(0.35, 3.4, 3, -3.9, y + 1.7, 1, 0, 0, 0, o(wood))
	bp:add("cyl", 0.4, 3.2, 3.2, 2.6, y + 1.7, 2.7, 90, 0, 0, o(Palette.timber[1]))
	bp:add("cyl", 0.4, 3.2, 3.2, 5.4, gy(5.4, -1.6) + 0.2, -1.6, 0, 0, 90, o(Palette.timber[1]))
	bp:beam(-4.5, y + 0.3, 0, -8, gy(-8, -1) + 0.3, -1, 0.3, o(Palette.timber[1])) -- the shaft
	bp:rbox(6, 0.12, 3.6, 0.5, y + 3.6, 1.6, 6, 0, 3, o(MERCHANT)) -- the torn cover
	-- spilled goods
	markedCrate(bp, -2.2, gy(-2.2, -2), -2, 2, 15)
	markedCrate(bp, 0.6, gy(0.6, -3), -3, 1.8, -20)
	bp:rbox(1.9, 0.25, 1.9, 2.6, gy(2.6, -3.4) + 0.12, -3.4, 0, 40, 0, o(Palette.planks[2])) -- a broken one
	clothBolt(bp, 2.4, gy(2.4, -3), -3, 60, "#7A2E3A")
	clothBolt(bp, -0.8, gy(-0.8, -4.8), -4.8, 10, "#3E5A7A")
	Parts.barrel(bp, -4.6, gy(-4.6, -2.6), -2.6)
	bp:add("cyl", 2.2, 1.8, 1.8, -5.6, gy(-5.6, -4.4) + 0.9, -4.4, 0, 30, 0, o(Palette.planks[3])) -- a rolled barrel
	sack(bp, 4.2, gy(4.2, -0.6), -0.6, 20)
	sack(bp, -3.2, gy(-3.2, 0), 0, 70)
	bp:add("ball", 2.4, 0.2, 2, -3.2, gy(-3.2, -1.6) + 0.05, -1.6, 0, 0, 0, o({ c = "#D8C890", m = "Sand" }, "fine")) -- spilled grain
	cheese(bp, 1.4, gy(1.4, -5), -5)
	pottery(bp, -1.6, gy(-1.6, -6.2), -6.2, true)
	pottery(bp, 3.4, gy(3.4, -5.4), -5.4, false)
	brokenChest(bp, -6.2, gy(-6.2, 0.2), 0.2, 30)
end

-- Bandit Road: the bandits' pile of stolen market goods in their camp: crates, sacks, bolts of cloth, cheeses, apples,
-- pots, a strongbox of coins.
function GroundProps.lootPile(b: Build, gy: Ground)
	local bp = b.bp
	for k = 0, 3 do
		local x = -3 + k * 2.1
		markedCrate(bp, x, gy(x, 1.6), 1.6, 2, k * 12)
	end
	markedCrate(bp, -2, gy(-2, 1.6) + 2, 1.6, 1.8, 30)
	for k = 0, 2 do
		sack(bp, -4.6 + k * 1.2, gy(-4.6 + k * 1.2, -0.6), -0.6 - (k % 2) * 0.8, k * 30)
	end
	clothBolt(bp, 1.6, gy(1.6, -0.6), -0.6, 80, "#7A2E3A")
	clothBolt(bp, 1.8, gy(1.8, -0.6) + 0.85, -0.4, 75, "#2E5A3A")
	clothBolt(bp, 3.4, gy(3.4, -1), -1, 20, "#A88A3A")
	cheese(bp, 4.4, gy(4.4, 1.2), 1.2)
	cheese(bp, 4.4, gy(4.4, 1.2) + 0.7, 1.2)
	bp:beginProp("prop:marketAppleBasket", -0.4, gy(-0.4, -2.4), -2.4, 1, "detail")
	bp:add("cyl", 1, 1.6, 1.6, -0.4, gy(-0.4, -2.4) + 0.5, -2.4, 0, 0, 90, o({ c = "#9A7A4A", m = "Fabric" }))
	bp:add(
		"ball",
		1.4,
		0.6,
		1.4,
		-0.4,
		gy(-0.4, -2.4) + 1.05,
		-2.4,
		0,
		0,
		0,
		o({ c = "#A8322A", m = "SmoothPlastic" }, "fine")
	)
	bp:endKit()
	pottery(bp, 2.6, gy(2.6, -2.8), -2.8, false)
	brokenChest(bp, -3.6, gy(-3.6, -3.4), -3.4, -20)
	coins(bp, -1.6, gy(-1.6, -4.4), -4.4, 0.6)
end

-- Bandit Road: the caged captive (the merchant held for ransom).
function GroundProps.captive(b: Build, gy: Ground)
	cage(b.bp, gy, 0, 0, 0, true)
	sack(b.bp, 3.6, gy(3.6, 1), 1, 0)
end

-- Bandit Road: a lookout stand on posts with a ladder and a screen of branches (the tree hide by the road).
function GroundProps.lookout(b: Build, gy: Ground)
	local bp = b.bp
	local y = gy(0, 0)
	local h = 9
	for _, c in { { -1.6, -1.6 }, { 1.6, -1.6 }, { 1.6, 1.6 }, { -1.6, 1.6 } } do
		local py = gy(c[1], c[2])
		bp:box(0.6, h + y - py, 0.6, c[1], (py + y + h) / 2, c[2], o(Kit.bark))
	end
	bp:box(4.4, 0.4, 4.4, 0, y + h, 0, o(Kit.planks))
	for _, s in { -1, 1 } do
		bp:box(4.4, 1.6, 0.25, 0, y + h + 0.9, s * 2.1, o({ c = "#4E6234", m = "LeafyGrass" }))
		bp:box(0.25, 1.6, 4.4, s * 2.1, y + h + 0.9, 0, o({ c = "#4E6234", m = "LeafyGrass" }))
	end
	for k = 0, 5 do
		bp:box(1.4, 0.2, 0.25, 0, y + 1 + k * 1.4, 2.0, o(Kit.planks, "fine"))
	end
	bp:beam(-1.6, y + 2, -1.6, 1.6, y + 7, -1.6, 0.3, o(Kit.timber))
end

-- Diggings: a straight run of rails along local X with sleepers and a mine cart of ore.
function GroundProps.rails(b: Build, gy: Ground)
	local bp = b.bp
	local len = 16
	for k = 0, 7 do
		local x = -len / 2 + 1 + k * 2
		bp:box(0.6, 0.25, 3, x, gy(x, 0) + 0.1, 0, o(Palette.planks[4]))
	end
	for _, s in { -1, 1 } do
		bp:beam(-len / 2, gy(-len / 2, s) + 0.35, s, len / 2, gy(len / 2, s) + 0.35, s, 0.22, o(Kit.iron))
	end
	local cx = 2
	local y = gy(cx, 0)
	bp:box(3.4, 1.8, 2.6, cx, y + 1.6, 0, o(Palette.planks[1]))
	bp:box(3.5, 0.2, 2.7, cx, y + 2.45, 0, o(Kit.iron, "fine"))
	for _, wx in { -1.1, 1.1 } do
		for _, s in { -1, 1 } do
			bp:add("cyl", 0.3, 1, 1, cx + wx, y + 0.6, s * 1, 0, 90, 0, o(Kit.iron, "fine"))
		end
	end
	for k = 0, 4 do
		lump(bp, cx - 1 + (k % 3) * 0.9, y + 2.4, -0.6 + (k % 2) * 1.1, 0.9, if k % 2 == 0 then COPPER else IRON_ORE)
	end
	bp:rbox(3.4, 1.8, 2.6, -5.4, gy(-5.4, 2.8) + 0.9, 2.8, 0, 20, 92, o(Palette.planks[2])) -- a cart off the rails
end

-- Diggings: a timber scaffold against the face with planks and a ladder.
function GroundProps.scaffold(b: Build, gy: Ground)
	local bp = b.bp
	local y = gy(0, 0)
	for _, c in { { -3.5, -1.2 }, { 3.5, -1.2 }, { -3.5, 1.2 }, { 3.5, 1.2 } } do
		local py = gy(c[1], c[2])
		bp:box(0.5, 10 + y - py, 0.5, c[1], (py + y + 10) / 2, c[2], o(Kit.timber))
	end
	for _, h in { 4, 8 } do
		bp:box(7.6, 0.3, 2.6, 0, y + h, 0, o(Palette.planks[2]))
	end
	bp:beam(-3.5, y + 0.5, -1.3, 3.5, y + 4, -1.3, 0.3, o(Kit.timber))
	bp:beam(3.5, y + 4.2, -1.3, -3.5, y + 8, -1.3, 0.3, o(Kit.timber))
	for k = 0, 5 do
		bp:box(1.3, 0.2, 0.2, -4.4, y + 0.8 + k * 1.3, 1.6, o(Kit.planks, "fine"))
	end
	bp:add("cyl", 1.4, 1.4, 1.4, 1.6, y + 8.7, 0, 0, 0, 90, o(Palette.planks[3])) -- a bucket on the top
end

-- Diggings: broken ore crates, lumps of copper and iron spilled.
function GroundProps.oreCrates(b: Build, gy: Ground)
	local bp = b.bp
	Parts.crate(bp, 0, gy(0, 0), 0, 2.2)
	bp:rbox(2.2, 1, 2.2, 2.4, gy(2.4, 0.6) + 0.5, 0.6, 0, 20, 0, o(Palette.planks[2]))
	bp:rbox(2.2, 0.2, 1, 2.8, gy(2.8, -1.4) + 0.1, -1.4, 0, 60, 6, o(Palette.planks[2], "fine"))
	for k = 0, 6 do
		local a = k * 0.9
		local x, z = 2.4 + math.cos(a) * 1.6, 0.6 + math.sin(a) * 1.4
		lump(bp, x, gy(x, z), z, 0.7 + (k % 2) * 0.3, if k % 3 == 0 then IRON_ORE else COPPER)
	end
end

-- Diggings: a collapsed shaft: the headframe fallen over the mouth, rubble and boards.
function GroundProps.collapsedShaft(b: Build, gy: Ground)
	local bp = b.bp
	local y = gy(0, 0)
	bp:add("cyl", 0.6, 5.5, 5.5, 0, y + 0.1, 0, 0, 0, 90, o(HOLE))
	for k = 0, 5 do
		local a = k * 1.05
		bp:rbox(
			2.4,
			1.4,
			2,
			math.cos(a) * 2.4,
			gy(math.cos(a) * 2.4, math.sin(a) * 2.4) + 0.5,
			math.sin(a) * 2.4,
			10,
			k * 50,
			12,
			o(Kit.stone)
		)
	end
	bp:beam(-3.6, y + 0.4, -2, 1.5, y + 5.5, 0.4, 0.5, o(Kit.timber))
	bp:beam(3.6, y + 0.4, -2, 1.5, y + 5.5, 0.4, 0.5, o(Kit.timber))
	bp:beam(1.5, y + 5.5, 0.4, 4, y + 0.5, 4, 0.5, o(Kit.timber)) -- the fallen leg
	bp:add("cyl", 0.6, 1.8, 1.8, 1.5, y + 5.3, 0.4, 0, 0, 0, o(Kit.iron, "fine")) -- the pulley wheel
	for k = 0, 2 do
		bp:rbox(4, 0.2, 0.8, -1 + k, y + 1.2 + k * 0.2, 1.2, 0, 30 + k * 40, 10, o(Palette.greyPlanks[1]))
	end
end

-- Goblin Camp: a hoard of stolen gold and trinkets: a heap of coins, coin sacks, a broken chest, goblets, a
-- candlestick, tin crowns.
function GroundProps.hoard(b: Build, gy: Ground)
	local bp = b.bp
	coins(bp, 0, gy(0, 0), 0, 1.4)
	coinSack(bp, -2.2, gy(-2.2, 1), 1, 30)
	coinSack(bp, 2.4, gy(2.4, 1.4), 1.4, -40)
	brokenChest(bp, 0.4, gy(0.4, 2.8), 2.8, 10)
	goblet(bp, -1.2, gy(-1.2, -1.6), -1.6, GOLD, false)
	goblet(bp, 1.6, gy(1.6, -1.2), -1.2, SILVER, true)
	candlestick(bp, -2.8, gy(-2.8, -0.8), -0.8)
	crown(bp, 0.4, gy(0, 0) + 0.45, 0.1, TIN)
	crown(bp, 2.8, gy(2.8, -2.2), -2.2, GOLD)
	bp:add("cyl", 0.1, 1.2, 1.2, -0.6, gy(-0.6, -2.8) + 0.05, -2.8, 0, 0, 90, o(SILVER, "fine")) -- a plate
end

-- Goblin Camp: a ramshackle lean-to of mismatched planks and patched cloth, a crate of loot under it.
function GroundProps.stashShack(b: Build, gy: Ground)
	local bp = b.bp
	local y = gy(0, 0)
	for _, c in { { -2.6, 1.6, 4.2 }, { 2.6, 1.6, 4.6 }, { -2.6, -1.6, 2.4 }, { 2.6, -1.6, 2.6 } } do
		local py = gy(c[1], c[2])
		bp:rbox(0.4, c[3] + y - py, 0.4, c[1], (py + y + c[3]) / 2, c[2], 0, 0, (c[1] > 0 and -4 or 5), o(Kit.deadBark))
	end
	for k = 0, 3 do
		bp:rbox(
			1.6,
			0.25,
			4.2,
			-2.1 + k * 1.4,
			y + 3.6,
			0,
			-22,
			0,
			(k % 2) * 6 - 3,
			o(Palette.pick(bp.rng, Palette.planks))
		)
	end
	bp:rbox(2.2, 0.12, 2.2, 0.6, y + 3.95, 0.2, -22, 10, 0, o(RAG, "fine"))
	bp:rbox(1.6, 0.12, 1.4, -1.6, y + 3.9, -0.6, -22, -6, 0, o({ c = "#3E6A2A", m = "Fabric" }, "fine"))
	for k = 0, 2 do
		bp:box(1.6, 2.2, 0.25, -1.8 + k * 1.8, gy(-1.8 + k * 1.8, 1.8) + 1.1, 1.8, o(Palette.greyPlanks[1]))
	end
	Parts.crate(bp, -0.6, gy(-0.6, 0.4), 0.4, 1.8)
	coinSack(bp, 1.4, gy(1.4, 0), 0, 0)
end

-- Goblin Camp: a stolen hand cart heaped with sacks and a crate, a wheel broken, coins spilled behind it.
function GroundProps.stolenCart(b: Build, gy: Ground)
	local bp = b.bp
	Parts.cart(bp, 0, gy(0, 0), 0, 0)
	for k = 0, 2 do
		sack(bp, -0.8 + k * 0.8, gy(0, 0) + 1.9, 0.6 + (k % 2) * 1.2, k * 40)
	end
	Parts.crate(bp, 0.4, gy(0, 0) + 1.9, 2.2, 1.4)
	coins(bp, 1.2, gy(1.2, 4.2), 4.2, 0.6)
	goblet(bp, -1.4, gy(-1.4, 4), 4, GOLD, true)
end

-- Goblin Camp: a ring of sharpened stakes round a pit covered with brush (a trap).
function GroundProps.trap(b: Build, gy: Ground)
	local bp = b.bp
	bp:add("ball", 3.4, 0.4, 3.4, 0, gy(0, 0) + 0.1, 0, 0, 0, 0, o({ c = "#6A6A3A", m = "Grass" }))
	for k = 0, 6 do
		local a = k * 2 * math.pi / 7
		local x, z = math.cos(a) * 2.4, math.sin(a) * 2.4
		bp:rbox(0.3, 2.2, 0.3, x, gy(x, z) + 0.9, z, math.cos(a) * 18, 0, -math.sin(a) * 18, o(Kit.timber))
	end
end

-- Bear Ridge: a wild hive in a hollow log split open, amber combs and honey spilled.
function GroundProps.brokenHive(b: Build, gy: Ground)
	local bp = b.bp
	local y = gy(0, 0)
	bp:add("cyl", 4, 2.4, 2.4, -0.6, y + 1, 0, 0, 20, 0, o(Kit.bark))
	bp:rbox(3.6, 0.3, 2.2, 0.8, y + 0.2, 2, 0, 30, 70, o(Kit.bark)) -- the torn-off half
	for k = 0, 3 do
		local x, z = 1.2 + k * 0.6, -1 + (k % 2) * 0.7
		bp:rbox(1.2, 0.25, 0.8, x, gy(x, z) + 0.12, z, 0, k * 35, 6, o(COMB, "fine"))
	end
	bp:add("ball", 2.2, 0.12, 1.6, 1.6, gy(1.6, -0.4) + 0.04, -0.4, 0, 0, 0, o(HONEY))
	bp:add("ball", 1, 0.8, 1, -0.6, y + 2.1, 0, 0, 0, 0, o(COMB, "fine"))
end

-- Bear Ridge: a log scored by claws (pale strips across the bark).
function GroundProps.clawLog(b: Build, gy: Ground)
	local bp = b.bp
	local len = 9
	local ya, yb = gy(-len / 2, 0), gy(len / 2, 0)
	bp:beam(-len / 2, ya + 0.9, 0, len / 2, yb + 0.9, 0, 1.7, o(Kit.bark))
	for k = 0, 3 do
		local x = -1.2 + k * 0.5
		bp:rbox(0.18, 1.6, 0.1, x, (ya + yb) / 2 + 1.1, -0.85, 0, 0, 25, o({ c = "#C8B08A", m = "Wood" }, "fine"))
	end
	for k = 0, 2 do
		local x = 2 + k * 0.5
		bp:rbox(0.18, 1.4, 0.1, x, (ya + yb) / 2 + 1.2, -0.85, 0, 0, -20, o({ c = "#C8B08A", m = "Wood" }, "fine"))
	end
end

function GroundProps.berries(b: Build, gy: Ground)
	local bp = b.bp
	for k = 0, 2 do
		local x, z = -1.4 + k * 1.4, (k % 2) * 1
		local y = gy(x, z)
		bp:add("ball", 2.4, 1.3, 2.4, x, y + 0.5, z, 0, 0, 0, o(LEAF)) -- 2026-12-25: low (it was 2 tall)
		for m = 0, 3 do
			local a = m * 1.6 + k
			bp:add(
				"ball",
				0.35,
				0.35,
				0.35,
				x + math.cos(a) * 1.05,
				y + 0.6 + (m % 2) * 0.25,
				z + math.sin(a) * 1.05,
				0,
				0,
				0,
				o(BERRY, "fine")
			)
		end
	end
end

-- Bear Ridge: fish bones by the brook where the bears feed.
function GroundProps.fishBones(b: Build, gy: Ground)
	local bp = b.bp
	for k = 0, 2 do
		local x, z = -1.6 + k * 1.6, (k % 2) * 1.2 - 0.6
		local y = gy(x, z) + 0.08
		bp:push(x, y, z, 0, k * 70, 0)
		bp:box(2, 0.1, 0.12, 0, 0, 0, o(Kit.bone, "fine"))
		for m = 0, 4 do
			bp:rbox(0.06, 0.06, 0.7, -0.7 + m * 0.3, 0, 0, 0, 0, 0, o(Kit.bone, "fine"))
		end
		bp:rbox(0.5, 0.25, 0.6, 1.1, 0.05, 0, 0, 0, 0, o(Kit.bone, "fine"))
		bp:pop()
	end
end

return GroundProps
