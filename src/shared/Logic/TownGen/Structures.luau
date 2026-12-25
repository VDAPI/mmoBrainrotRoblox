--!strict
-- City walls, towers, gatehouses, retaining walls, ramps and stairs, bridges and street lamps (S21).
-- Each function returns a list of Builds (one Model each, so streaming works per piece). Pure.

local Blueprint = require("./Blueprint")
local KitSeat = require("../KitSeat")
local Palette = require("./Palette")
local Parts = require("./Parts")
local TownGeom = require("../TownGeom")
local WorldLayout = require("../../Data/WorldLayout")

type BP = Blueprint.Blueprint
type Swatch = Palette.Swatch

local o = Parts.o

local Structures = {}

export type Ground = (x: number, z: number) -> number
export type Build = {
	name: string,
	bp: BP,
	at: { x: number, y: number, z: number, rot: number },
	tag: string?, -- "wall", "tower", "gate", "retaining", "ramp", "bridge", "lamp", "wallSite" (miasto R11)
	gate: any?, -- gate data for gatehouses (portal attributes)
}

-- Wall height above the highest ground under a wall piece, and the gatehouse half width along the wall.
Structures.WALL_HEIGHT = 16
Structures.WALL_THICK = 6
Structures.GATE_HALF = 15
-- miasto R12 (2026-12-22, art/zespol/miasto/brama-kupiecka v3, owner 100/100): the gate tower of the Merchants' Gate
-- stands at every city gate but these: the Rabbit Postern (miasto R13, art/zespol/miasto/furtka v3) has its own hunters'
-- lodge over a narrower gate (`postern`, kit slot "wall:postern"; the wall stops at GATE_HALF, the model's own stubs
-- reach that far). The gate tower's wings reach TOWER_GATE_WING from the gate's axis, so the wall stops at
-- TOWER_GATE_HALF (its piece's OVERLAP inside).
Structures.POSTERN_GATES = table.freeze({ southeast = true }) :: { [string]: boolean }
Structures.TOWER_GATE_WING = 16.5
Structures.TOWER_GATE_HALF = 17

-- Whether the gate `id` gets the Blender gate tower (kit slot "wall:gatetower"), else the postern ("wall:postern").
function Structures.towerGate(id: string): boolean
	return not Structures.POSTERN_GATES[id]
end

-- Half the wall's gap at the gate `id` (along the wall, from the gate's axis).
function Structures.gateHalf(id: string): number
	return if Structures.towerGate(id) then Structures.TOWER_GATE_HALF else Structures.GATE_HALF
end
Structures.TOWER_CLEAR = 30
-- 2026-12-16 (wall gaps): a wall piece is at most PIECE studs long and is split in two while the ground under it
-- varies by more than STEP and both halves stay PIECE_MIN long (shorter steps and fewer thick pieces on a slope); its
-- kit model reaches OVERLAP past each end into the next piece; the wall stops TOWER_INSET from a corner tower's middle
-- (the tower's body, radius 7.5, covers the piece's corners); at a corner without a tower the pieces run on to meet
Structures.PIECE = 24
Structures.PIECE_MIN = 10
Structures.STEP = 2.5
Structures.OVERLAP = 0.6
Structures.TOWER_INSET = 5
-- half the kit wall's depth (its parapet and footing rocks), for the run on at a corner without a tower
Structures.KIT_HALF_DEPTH = 4.7

-- miasto R19 (2026-12-23, art/zespol/miasto/brama-wodna v3, owner 100/100): where the river passes under the wall one
-- piece WATER_GATE long is the kit slot "wall:watergate" (three barred arches, the winch house on the walk), its z 0 the
-- water's level. The walk beside it starts level with its own (WALL_HEIGHT over the water) and climbs by at most
-- WALK_STEP a piece to the wall's natural height; not where a terrace lifts the wall more than WALK_GRADE over that
-- (the 14-high terrace west of the north gate, the 5-high one west of the south gate: a step as before).
Structures.WATER_GATE = 32
Structures.WATER_ARCH = 8.5 -- the arches' keystones over the water: the wall's collision starts here
Structures.WALK_STEP = 1.2
Structures.WALK_GRADE = 3

local WALL_STONE: Swatch = { c = "#67625B", m = "Cobblestone" }
local WALL_CAP: Swatch = { c = "#7A746B", m = "Slate" }
local GATE_ROOF: Swatch = { c = "#5A2F23", m = "Slate" }
local GATE_WINDOW: Swatch = { c = "#FFB35C", m = "Neon" }
local SLIT: Swatch = { c = "#1E1C1A", m = "SmoothPlastic" }

local function rotOf(ux: number, uz: number): number
	-- rot (degrees) whose local +X points along (ux, uz)
	return math.deg(math.atan2(-uz, ux))
end

local function hash(x: number, z: number): number
	return math.floor(math.abs(x * 73.13 + z * 19.71) * 1000) % 2147483647 + 1
end

local function segDist(ax: number, az: number, bx: number, bz: number, x: number, z: number): (number, number)
	local vx, vz = bx - ax, bz - az
	local len2 = vx * vx + vz * vz
	local t = if len2 > 0 then math.clamp(((x - ax) * vx + (z - az) * vz) / len2, 0, 1) else 0
	return math.sqrt((ax + vx * t - x) ^ 2 + (az + vz * t - z) ^ 2), t
end

-- Where the polyline `pts` crosses segment a-b: distance along a-b, or nil.
local function crossing(ax: number, az: number, bx: number, bz: number, pts: { { number } }): number?
	local rx, rz = bx - ax, bz - az
	for i = 1, #pts - 1 do
		local cx, cz = pts[i][1], pts[i][2]
		local sx, sz = pts[i + 1][1] - cx, pts[i + 1][2] - cz
		local den = rx * sz - rz * sx
		if math.abs(den) > 1e-9 then
			local t = ((cx - ax) * sz - (cz - az) * sx) / den
			local u = ((cx - ax) * rz - (cz - az) * rx) / den
			if t >= 0 and t <= 1 and u >= 0 and u <= 1 then
				return t * math.sqrt(rx * rx + rz * rz)
			end
		end
	end
	return nil
end

-- miasto R19: the water gate's collision (the look before the import but for the grate's plate, art/zespol/miasto/brama-wodna/WPISY.md; x along the wall, outwards is
-- local -Z): one plate over the whole grate, from under the bed up into the arches (nobody swims out of the city), the
-- two piers and the abutments, the walk's outer parapet, and the winch house over the river: its floor past the wall's
-- face, its walls and the winch.
local function waterGateCollision(bp: BP, len: number, water: { bed: number, level: number })
	local w, bed, walk = water.level, water.bed - 1, Structures.WALL_HEIGHT
	local wall = o(WALL_STONE, "shell", { q = true })
	-- x0..x1 along the wall, out0..out1 outwards from its axis, y0..y1 up
	local function m(x0: number, x1: number, out0: number, out1: number, y0: number, y1: number, opts: any?)
		bp:box(x1 - x0, y1 - y0, out1 - out0, (x0 + x1) / 2, (y0 + y1) / 2, -(out0 + out1) / 2, opts or wall)
	end
	m(
		-len / 2,
		len / 2,
		1.4,
		2,
		bed,
		w + Structures.WATER_ARCH + 0.5,
		o(WALL_STONE, "shell", { t = 1, tag = "barrier", q = false, jitter = 0 })
	)
	for _, side in { -1, 1 } do
		local function mirrored(a: number, b: number, out0: number, out1: number, y0: number, y1: number)
			m(math.min(side * a, side * b), math.max(side * a, side * b), out0, out1, y0, y1)
		end
		mirrored(3.8, 6.4, -6, 6, bed, w + 4.5)
		mirrored(13.1, len / 2, -3.6, 3.9, bed, w + Structures.WATER_ARCH)
		mirrored(5.1, len / 2, 3, 4.25, walk, walk + 1.7)
		mirrored(5.1, 5.3, 3, 6.5, walk, walk + 7)
	end
	m(-5.3, 5.3, 3, 6.5, walk - 0.8, walk)
	m(-5.3, 5.3, 6.3, 6.5, walk, walk + 7)
	m(-3.7, 3.2, 3.9, 5.5, walk, walk + 2.6)
	-- the winch house's roof and lit windows until the model is imported
	for _, side in { -1, 1 } do
		bp:add("wedge", 11.6, 4, 2.6, 0, walk + 9, -4.6 - side * 1.3, 0, if side > 0 then 0 else 180, 0, o(GATE_ROOF))
	end
	for _, x in { -3, 0, 3 } do
		bp:box(1.4, 2, 0.2, x, walk + 4.2, -6.55, o(GATE_WINDOW, "detail", { jitter = 0 }))
	end
end

-- One straight piece of the town wall between two points; local +X along the wall, local -Z faces outwards.
local function wallPiece(
	ax: number,
	az: number,
	bx: number,
	bz: number,
	ground: Ground,
	water: { bed: number, level: number }?,
	kitLen: number?,
	bare: boolean?,
	walk: number?, -- miasto R19: the wall's top, when it is lowered towards a water gate
	shore: boolean? -- miasto R19: the piece beside a water gate (its model's foot on the water's level)
): (Build, number)
	local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	local mx, mz = (ax + bx) / 2, (az + bz) / 2
	local rot = rotOf((bx - ax) / len, (bz - az) / len)
	local bp = Blueprint.new(hash(mx, mz))
	local lo, hi = math.huge, -math.huge
	for k = 0, 4 do
		local t = k / 4
		local h = ground(ax + (bx - ax) * t, az + (bz - az) * t)
		lo, hi = math.min(lo, h), math.max(hi, h)
	end
	local T = Structures.WALL_THICK
	local top = walk or math.max(hi, 0) + Structures.WALL_HEIGHT
	local base = lo - 3
	-- 2026-10-20: a dry piece is one asset kit slot "wall:segment" (Data/Kit): the model from the low ground to the
	-- merlons' top, stretched to the piece's length (outer face to local -Z); the water gates keep their pieces.
	-- 2026-12-16: `kitLen` (the piece and its overlaps) is the length the model's body is stretched to
	if not water then
		-- 2026-12-23 (miasto R17): behind stairs or a guard post always the plain model (the other has a torch there)
		local key = if bare then "wall:segmentPlain" else "wall:segment"
		local foot = (if shore then math.max(lo, 0) else lo) - 0.5
		if foot > lo then
			-- miasto R19: the river's bed falls away under a piece beside the water gate: its footing under the model
			local under = foot - 1.9
			bp:box(len, under - base, T - 0.4, 0, (under + base) / 2, 0, o(WALL_STONE, "shell", { q = true }))
		end
		bp:beginKit(key, 0, foot, 0, top + 3.2 - foot, "shell", kitLen or len)
	end
	if water then
		-- water gate: the wall rests on an arch over the river, an iron grate closes the opening
		bp:beginKit("wall:watergate", 0, water.level, 0, 37.22, "shell", kitLen or len)
		local springY = water.level + Structures.WATER_ARCH
		bp:box(len, top - springY, T, 0, (top + springY) / 2, 0, o(WALL_STONE, "shell", { q = true }))
		local bars = math.floor(len / 1.4)
		for i = 0, bars do
			local x = -len / 2 + 0.7 + i * (len - 1.4) / bars
			bp:box(
				0.35,
				springY - water.bed + 1,
				0.35,
				x,
				(springY + water.bed - 1) / 2,
				-1.7,
				o(Palette.metal[1], "shell", { col = false })
			)
		end
		for _, y in { water.level + 1, springY - 1.5 } do
			bp:box(len, 0.35, 0.35, 0, y, -1.7, o(Palette.metal[1], "shell", { col = false }))
		end
		waterGateCollision(bp, len, water)
		for _, side in { -1, 1 } do
			bp:add("wedge", T, 3.5, 4, side * (len / 2 - 2), springY + 1.75, 0, 0, side * 90, 180, o(WALL_STONE))
		end
	else
		bp:box(len, top - base, T, 0, (top + base) / 2, 0, o(WALL_STONE, "shell", { q = true }))
	end
	-- coping, merlons on the outer edge, arrow slits, a string course
	bp:box(len + 0.2, 0.6, T + 0.6, 0, top + 0.3, 0, o(WALL_CAP))
	local n = math.max(1, math.floor(len / 3.4))
	for i = 0, n - 1 do
		local x = -len / 2 + (i + 0.5) * len / n
		bp:box(1.9, 2.6, 1.3, x, top + 1.9, -T / 2 + 0.65, o(WALL_STONE))
	end
	for i = 1, math.floor(len / 9) do
		local x = -len / 2 + i * len / (math.floor(len / 9) + 1)
		bp:box(0.5, 2.6, 0.3, x, top - 5, -T / 2 - 0.1, o(SLIT, "detail", { jitter = 0 }))
	end
	bp:box(len, 0.6, 0.5, 0, top - (if water then 7 else 8), -T / 2 - 0.2, o(WALL_CAP))
	-- inner buttress and creeping ivy on the outside (miasto R11: no buttress where stairs or a guard post stand)
	if len > 14 and not bare and not water then
		local bh = top - lo - 3
		bp:add("wedge", 2.6, bh, 3.4, 0, lo - 0.5 + bh / 2, T / 2 + 1.7, 0, 180, 0, o(WALL_STONE))
	end
	-- the models have their own moss and ivy (miasto R17)
	bp:endKit()
	return { name = "Wall", bp = bp, at = { x = mx, y = 0, z = mz, rot = rot }, tag = "wall" }, top
end

-- miasto R13 (2026-12-22, art/zespol/miasto/baszty v3, owner 100/100): the corner towers in turn along the wall, the
-- round one (city_tower_03, kit slot "wall:tower") and the square one with its timber gallery (city_tower_04,
-- "wall:towerSquare"); city_tower_02 stands in both slots until they are imported. Each tower turns its outer face
-- (Blender +Y, the field) out of the city along its corner's bisector (local -Z) and its door, windows and lantern
-- (Blender -Y) into the city. The generator's pieces in the slot are the stand-in and the collision after import
-- (Kit.KEEP_PIECES "wall:"): the round body (r 7.5) or the square body (13.2, its gallery deck 16.8 at 19, its core to
-- 25), in model studs times the slot's scale over the level-ground slot (TOWER_SLOT). The wall's pieces stop
-- TOWER_INSET from the middle, inside either body (the square's inscribed radius 6.6).
Structures.TOWER_SLOT = 25.3 -- the slot's height on level ground (the merlons' top + 2.8 over the foot - 0.5)
Structures.TOWER_SQUARE_HALF = 6.6
local function tower(x: number, z: number, ground: Ground, square: boolean, rot: number, flag: boolean): Build
	local bp = Blueprint.new(hash(x, z))
	local lo, hi = math.huge, -math.huge
	for _, d in { { 0, 0 }, { 7, 0 }, { -7, 0 }, { 0, 7 }, { 0, -7 } } do
		local h = ground(x + d[1], z + d[2])
		lo, hi = math.min(lo, h), math.max(hi, h)
	end
	local top = math.max(hi, 0) + Structures.WALL_HEIGHT + 6
	local base = lo - 3
	local r = 7.5
	local foot = lo - 0.5
	local height = top + 2.8 - foot
	-- 2026-10-20: asset kit slot "wall:tower" (Data/Kit), from the low ground to the merlons' top
	bp:beginKit(if square then "wall:towerSquare" else "wall:tower", 0, foot, 0, height, "shell")
	if square then
		local k = height / Structures.TOWER_SLOT
		local a = Structures.TOWER_SQUARE_HALF * 2
		local body = foot + 18.6 * k
		bp:box(a, body - base, a, 0, (body + base) / 2, 0, o(WALL_STONE, "shell", { q = true }))
		bp:box(a + 0.8, 0.5, a + 0.8, 0, body - 0.25, 0, o(WALL_CAP))
		-- the gallery's deck round the stone core, the core and the hipped roof's foot
		bp:box(a + 3.6, 0.3 * k, a + 3.6, 0, foot + 18.85 * k, 0, o(Palette.planks[1], "shell", { q = true }))
		bp:box(a, (25 - 18.6) * k, a, 0, foot + 21.8 * k, 0, o(WALL_STONE, "shell", { q = true }))
		bp:box(a + 6.2, 0.8, a + 6.2, 0, foot + 25.2 * k, 0, o(Palette.tiles[2]))
		bp:box(a - 2, (33.6 - 26) * k * 0.5, a - 2, 0, foot + 27.9 * k, 0, o(Palette.tiles[2]))
		for _, sx in { -1, 1 } do
			bp:box(0.5, 2.6, 0.4, sx * 3, foot + 6 * k, -a / 2 - 0.05, o(SLIT, "detail", { jitter = 0 }))
		end
	else
		-- vertical cylinder: Roblox cylinders run along local X, turn them up with rz = 90
		bp:add("cyl", top - base, r * 2, r * 2, 0, (top + base) / 2, 0, 0, 0, 90, o(WALL_STONE, "shell", { q = true }))
		bp:add("cyl", 0.8, r * 2 + 1, r * 2 + 1, 0, top - 0.4, 0, 0, 0, 90, o(WALL_CAP))
		bp:add("cyl", 0.6, r * 2 + 0.6, r * 2 + 0.6, 0, top - 9, 0, 0, 0, 90, o(WALL_CAP))
		for i = 0, 9 do
			local a = i * 36
			local ra = math.rad(a)
			bp:rbox(2, 2.8, 1.2, math.sin(ra) * (r - 0.1), top + 1.4, math.cos(ra) * (r - 0.1), 0, a, 0, o(WALL_STONE))
		end
		for i = 0, 3 do
			local ra = math.rad(i * 90 + 45)
			bp:rbox(
				0.5,
				2.6,
				0.4,
				math.sin(ra) * (r + 0.05),
				top - 6,
				math.cos(ra) * (r + 0.05),
				0,
				i * 90 + 45,
				0,
				o(SLIT, "detail", { jitter = 0 })
			)
		end
	end
	if flag and not square then
		-- the flag on its pole (miasto R13: in the slot, the Blender tower has its own pennant)
		bp:add("cyl", 9, 0.35, 0.35, 0, top + 4.5, 0, 0, 0, 90, o(Palette.timber[1]))
		bp:box(4.5, 2.6, 0.12, 2.3, top + 7.4, 0, { c = "#7A2A22", m = "Fabric", lod = "detail", tag = "flag" })
	end
	bp:endKit()
	return { name = "Tower", bp = bp, at = { x = x, y = 0, z = z, rot = rot }, tag = "tower" }
end

-- miasto R13 (2026-12-22, art/zespol/miasto/furtka v3, owner 100/100): the Rabbit Postern, the hunters' lodge over the
-- gate (Structures.POSTERN_GATES). One kit slot "wall:postern" (Data/Kit, 1:1, slot width 34): the model's passage
-- floor (Blender z 0) POSTERN_FLOOR over the generator's, the wall's axis (Blender y 0) on the gate's, its front
-- (Blender -Y, the hunters' hill) out of the city (local -Z); Blender (x, y) is (-x, y) here (the slot turns the
-- template half round). Its own wall stubs run to x +-15 (GATE_HALF: the town wall's pieces meet them there). The
-- generator's pieces in the slot are the stand-in while the model is not imported and its collision after
-- (Kit.KEEP_PIECES "wall:"): the stone block over the 12 x 14.2 pointed arch (x +-8.5, y -4.5..4, to 16.2), the
-- jettied lodge on it (x +-9.5, y -5.5..5, to 23.4) under its roof, the wall stubs with their walk at 16, the square
-- tower before the wall on the right (here x 10..15.4, y -6.6..-1.2, to 19.6, its gallery at 17.6) and the two lantern
-- posts before the gate. The lights at the model's lanterns (WPISY v3); city_gate_02 stands in until import (Data/Kit).
Structures.POSTERN_FLOOR = 0.2
Structures.POSTERN_PASSAGE = 12 -- the passage's width (its pointed arch 14.2 high)
local function postern(gate: any, ground: Ground): Build
	local bp = Blueprint.new(hash(gate.x, gate.z))
	local lo = math.huge
	for _, d in { { 0, 0 }, { 13, 0 }, { -13, 0 }, { 0, 8 }, { 0, -8 } } do
		local r = math.rad(gate.rot)
		local wx = gate.x + d[1] * math.cos(r) + d[2] * math.sin(r)
		local wz = gate.z - d[1] * math.sin(r) + d[2] * math.cos(r)
		lo = math.min(lo, ground(wx, wz))
	end
	local floor = math.max(ground(gate.x, gate.z), 0)
	local f = floor + Structures.POSTERN_FLOOR -- the model's z 0
	local base = lo - 3
	local pw = Structures.POSTERN_PASSAGE
	local gf, gb = -4.5, 4 -- the stone block's depth (Blender y)
	local stone = o(WALL_STONE, "shell", { q = true })
	local function block(x0: number, x1: number, y0: number, y1: number, zz0: number, zz1: number, opt: any)
		bp:box(x1 - x0, y1 - y0, zz1 - zz0, (x0 + x1) / 2, (y0 + y1) / 2, (zz0 + zz1) / 2, opt)
	end
	-- the slot's foot is the model's z 0
	bp:beginKit("wall:postern", 0, f, 0, 34, "shell")
	for _, side in { -1, 1 } do
		local function xs(a: number, b: number): (number, number)
			return math.min(side * a, side * b), math.max(side * a, side * b)
		end
		-- the passage's side walls, the wall stub with its walk and its front parapet
		local a, b = xs(pw / 2, 8.5)
		block(a, b, base, f + 16.2, gf, gb, stone)
		a, b = xs(8.5, Structures.GATE_HALF)
		block(a, b, base, f + 16, -3, 3, stone)
		block(a, b, f + 16, f + 17.6, -3, -1.8, o(WALL_STONE, "shell"))
		-- the arch's spandrels (a pointed arch springing at 6.5, 14.2 at its apex: the corners of the passage's top)
		bp:add(
			"wedge",
			gb - gf,
			3,
			3,
			side * (pw / 2 - 1.5),
			f + 12.7,
			(gf + gb) / 2,
			0,
			side * 90,
			180,
			o(WALL_STONE, "shell")
		)
		-- the lantern posts before the gate (Blender (+-8, -8.9))
		bp:box(0.9, 4.2, 0.9, side * 8, f + 2.1, -8.9, o(WALL_STONE, "shell"))
	end
	-- the block over the passage, the lodge on it with its gable roof (the ridge across the wall, to 35)
	block(-pw / 2, pw / 2, f + 14.3, f + 16.2, gf, gb, stone)
	block(-9.5, 9.5, f + 16.2, f + 23.4, gf - 1, gb + 1, o(Palette.timber[1], "shell", { q = true }))
	for _, side in { -1, 1 } do
		bp:add(
			"wedge",
			gb - gf + 3,
			35 - 23.4,
			10.8,
			side * 5.4,
			f + 23.4 + (35 - 23.4) / 2,
			(gf + gb) / 2,
			0,
			if side > 0 then -90 else 90,
			0,
			o(Palette.tiles[2], "shell")
		)
	end
	-- the square tower before the wall (Blender x -15.4..-10, y -6.6..-1.2) and its gallery
	block(10, 15.4, base, f + 19.6, -6.6, -1.2, stone)
	block(9.2, 16.2, f + 17.6, f + 18, -7.4, -0.4, o(Palette.planks[1], "shell", { q = true }))
	block(10.4, 15, f + 19.6, f + 24, -6.2, -1.6, o(Palette.timber[1], "shell"))
	bp:endKit()
	-- the lanterns (Neon in the model): the posts before the gate, the bracket on the city side
	for _, side in { -1, 1 } do
		bp:light(side * 8, f + 4.65, -8.9, "#FFB35C", 16, 1.3, "lamp")
	end
	bp:light(-7.75, f + 6.6, 4.6, "#FFB35C", 16, 1.2, "lamp")
	-- passage floor (the model's flags lie a little over it)
	bp:box(pw + 2, 0.6, gb - gf + 4, 0, floor - 0.1, (gf + gb) / 2, o(Palette.rubble[1], "shell", { q = true }))
	-- invisible barrier at the outer end of a gate with no walked way behind it (as the old gatehouse's)
	if not WorldLayout.gateOpen(gate.id) then
		bp:box(pw, 20, 0.4, 0, floor + 10, gf + 0.4, {
			c = "#000000",
			m = "SmoothPlastic",
			lod = "shell",
			col = true,
			q = false,
			t = 1,
			tag = "barrier",
			jitter = 0,
		})
	end
	return {
		name = `Gate_{gate.id}`,
		bp = bp,
		at = { x = gate.x, y = 0, z = gate.z, rot = gate.rot },
		tag = "gate",
		gate = gate,
	}
end

-- miasto R12 (2026-12-22, art/zespol/miasto/brama-kupiecka v3, owner 100/100): the gate tower. One kit slot
-- "wall:gatetower" (Data/Kit, 1:1): the model's passage floor (Blender z 0) a little over the generator's (no
-- z-fighting with its cobbles), the wall's axis (Blender y 0) on the gate's, its front (Blender -Y, the meadows) out of
-- the city (local -Z). Blender (x, y) is (-x, y) here (the slot turns the template half round). The generator's pieces
-- in the slot are the stand-in while the model is not imported and its collision after (Kit.KEEP_PIECES "wall:"): the
-- tower over the 14 x 14 passage (x +-10, Blender y -9..7, its gallery to 31.4), the wings (x 10..16.5, y -7..5) with a
-- walkable top at 17 that meets the wall's walk, their front parapets, the round corner turrets (r 2.5 at x 16.7,
-- y -7.2, to 22), the customs booth on the city side and the two lantern posts before the gate. The model has no
-- portcullis or torches of the game (its own hang in it); the lights at its lanterns (WPISY v3).
Structures.TOWER_GATE_FLOOR = 0.2 -- the model's z 0 over the gate's floor (the generator's passage floor top)
local function gateTower(gate: any, ground: Ground): Build
	local bp = Blueprint.new(hash(gate.x, gate.z))
	local lo = math.huge
	for _, d in { { 0, 0 }, { 13, 0 }, { -13, 0 }, { 0, 9 }, { 0, -9 } } do
		local r = math.rad(gate.rot)
		local wx = gate.x + d[1] * math.cos(r) + d[2] * math.sin(r)
		local wz = gate.z - d[1] * math.sin(r) + d[2] * math.cos(r)
		lo = math.min(lo, ground(wx, wz))
	end
	local floor = math.max(ground(gate.x, gate.z), 0)
	local f = floor + Structures.TOWER_GATE_FLOOR -- the model's z 0
	local base = lo - 3
	local pw = 14 -- passage width (and height, a round arch springing at 7)
	local z0, z1 = -9, 7 -- the tower's depth (Blender y)
	local wing = Structures.TOWER_GATE_WING
	local stone = o(WALL_STONE, "shell", { q = true })
	-- the slot's foot is the model's z 0
	bp:beginKit("wall:gatetower", 0, f, 0, pw + 20, "shell")
	local function block(x0: number, x1: number, y0: number, y1: number, zz0: number, zz1: number, opt: any)
		bp:box(x1 - x0, y1 - y0, zz1 - zz0, (x0 + x1) / 2, (y0 + y1) / 2, (zz0 + zz1) / 2, opt)
	end
	for _, side in { -1, 1 } do
		local function xs(a: number, b: number): (number, number)
			return math.min(side * a, side * b), math.max(side * a, side * b)
		end
		-- the passage's side walls up to the gallery, the wing with its walkable top and its front parapet
		local a, b = xs(pw / 2, 10)
		block(a, b, base, f + 31.4, z0, z1, stone)
		a, b = xs(10, wing)
		block(a, b, base, f + 17, -7, 5, stone)
		block(a, b, f + 17, f + 18.6, -7.9, -6.9, o(WALL_STONE, "shell"))
		block(a, b, f + 17, f + 18.2, 5, 5.8, o(WALL_STONE, "shell"))
		-- the corner turret before the wing's outer end
		a, b = xs(14.2, 19.2)
		block(a, b, base, f + 22, -9.7, -4.7, stone)
		bp:box(5.6, 0.6, 5.6, side * 16.7, f + 22.3, -7.2, o(WALL_CAP))
		-- the lantern posts before the gate (Blender (+-8.6, -12.2))
		bp:box(0.9, 5.2, 0.9, side * 8.6, f + 2.6, -12.2, o(WALL_STONE, "shell"))
		-- the arch's spandrels (a round arch r 7 springing at 7: the corners of the passage's top)
		bp:add(
			"wedge",
			z1 - z0,
			3,
			3,
			side * (pw / 2 - 1.5),
			f + 12.5,
			(z0 + z1) / 2,
			0,
			side * 90,
			180,
			o(WALL_STONE, "shell")
		)
	end
	-- the tower over the passage up to the gallery, the gallery's floor and the roof's foot
	block(-pw / 2, pw / 2, f + 14, f + 31.4, z0, z1, stone)
	block(-11, 11, f + 31.4, f + 32.2, z0 - 1, z1 + 1, o(WALL_CAP))
	-- the customs booth on the city side (Blender x 10.6..15.9, y 5..8.7: here on the left)
	block(-15.9, -10.6, f, f + 3.3, 5, 8.7, o(Palette.timber[1], "shell"))
	bp:endKit()
	-- the lanterns (Neon in the model): the posts before the gate, the brackets beside the inner mouth, the booth
	for _, side in { -1, 1 } do
		bp:light(side * 8.6, f + 5.6, -12.2, "#FFB35C", 18, 1.4, "lamp")
		bp:light(side * 1.25, f + 7.2, 7.6, "#FFB35C", 16, 1.2, "lamp")
	end
	-- passage floor (the model's cobbles lie a little over it)
	bp:box(pw, 0.6, z1 - z0 + 2, 0, floor - 0.1, (z0 + z1) / 2, o(Palette.rubble[1], "shell", { q = true }))
	-- invisible barrier at the outer end of a gate with no walked way behind it (as the old gatehouse's)
	if not WorldLayout.gateOpen(gate.id) then
		bp:box(pw, 20, 0.4, 0, floor + 10, z0 + 0.6, {
			c = "#000000",
			m = "SmoothPlastic",
			lod = "shell",
			col = true,
			q = false,
			t = 1,
			tag = "barrier",
			jitter = 0,
		})
	end
	return {
		name = `Gate_{gate.id}`,
		bp = bp,
		at = { x = gate.x, y = 0, z = gate.z, rot = gate.rot },
		tag = "gate",
		gate = gate,
	}
end

-- miasto R11 (2026-12-22, art/zespol/miasto/baszta-schody v4, owner 100/100): a stairs up to the wall's walk (two
-- flights round a mid landing, a turret on its outer corner) or a timber guard post against the wall's inner face
-- (Data/Town city `wallStairs`, placed by docs/miasto/tools/extras.py WALL_STAIRS): one kit slot "wall:stairs" /
-- "wall:guard" (Data/Kit, 1:1) on the client's detail level, the model's wall face (Blender +Y, `face` off its pivot)
-- on the wall's inner face (WALL_THICK / 2 off the centre line), its front into the city. The generator's shell pieces
-- are the stand-in while the model is not imported and its collision after (Kit.KEEP_PIECES "wall:"): ramps over the
-- flights' step noses, the landings, the parapets and the turret. The stairs' top landing (`landing` along the wall,
-- `rise` over the foot) meets the walk of the wall piece behind it (its top + 0.6, Structures.walkAt).
Structures.WALL_SITE = table.freeze({
	stairs = { half = 15.6, face = 8.09, key = "wall:stairs", landing = -11.87, rise = 16.5 },
	guard = { half = 7.5, face = 5.53, key = "wall:guard", landing = 0, rise = 0 },
}) :: { [string]: { half: number, face: number, key: string, landing: number, rise: number } }
Structures.WALK = 0.6 -- the walk (the coping's top) over a wall piece's top

local SITE_STONE: Swatch = { c = "#7A7266", m = "Slate" }
local SITE_WOOD: Swatch = { c = "#5C4433", m = "WoodPlanks" }

-- The walk's height (map y) behind a site's top landing: the dry wall piece nearest to it; nil without pieces.
function Structures.walkAt(pieces: { { number } }, site: any): number?
	local spec = Structures.WALL_SITE[site.kind]
	local r = math.rad(site.rot)
	local x, z = site.x + math.cos(r) * spec.landing, site.z - math.sin(r) * spec.landing
	local best, top = math.huge, nil
	for _, p in pieces do
		local d = segDist(p[1], p[2], p[3], p[4], x, z)
		if d < best then
			best, top = d, p[5]
		end
	end
	return if top and best < 4 then top + Structures.WALK else nil
end

-- The model's pivot (the footprint's middle at its foot) in the site's frame: (y, z) with x = 0.
function Structures.sitePivot(site: any, walk: number?, ground: Ground): (number, number)
	local spec = Structures.WALL_SITE[site.kind]
	local oz = Structures.WALL_THICK / 2 + spec.face
	local r = math.rad(site.rot)
	local cx, cz = site.x + math.sin(r) * oz, site.z + math.cos(r) * oz
	if site.kind == "stairs" then
		return (walk or (ground(cx, cz) + Structures.WALL_HEIGHT + Structures.WALK)) - spec.rise, oz
	end
	return KitSeat.seat(ground, cx, cz, 5), oz
end

function Structures.wallSite(site: any, i: number, walk: number?, ground: Ground): Build
	local spec = Structures.WALL_SITE[site.kind]
	local bp = Blueprint.new(13000 + i)
	local y, oz = Structures.sitePivot(site, walk, ground)
	local stone = o(SITE_STONE, "shell", { q = true })
	-- a box of the model (Blender units: x along the wall, y off the pivot to the wall's face at +face, z up)
	local function m(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, opts: any?)
		bp:box(x1 - x0, z1 - z0, y1 - y0, (x0 + x1) / 2, y + (z0 + z1) / 2, oz - (y0 + y1) / 2, opts or stone)
	end
	-- a ramp along x from zLow to zHigh, rising towards +x (`up` 1) or -x (-1), solid down to the foot
	local function ramp(x0: number, x1: number, y0: number, y1: number, zLow: number, zHigh: number, up: number)
		bp:add(
			"wedge",
			y1 - y0,
			zHigh - zLow,
			x1 - x0,
			(x0 + x1) / 2,
			y + (zLow + zHigh) / 2,
			oz - (y0 + y1) / 2,
			0,
			up * 90,
			0,
			stone
		)
		if zLow > 0.05 then
			m(x0, x1, y0, y1, 0, zLow)
		end
	end
	bp:beginProp(spec.key, 0, y, oz, 1, "detail")
	if site.kind == "stairs" then
		-- flight 1 (outer lane) up to the mid landing (8.25), flight 2 (by the wall) back to the top landing (16.5)
		ramp(-11.22, 3.18, -2.51, 2.49, 0, 8.25, 1)
		m(3.18, 9.68, -2.51, 8.09, 0, 8.25)
		ramp(-9.62, 4.78, 3.09, 8.09, 8.25, 16.5, -1)
		m(-14.12, -9.62, 3.09, 8.09, 0, 16.5)
		-- the separating parapet, the outer cheek, the mid landing's end wall, the top landing's end parapet
		m(-14.92, 3.18, 2.49, 3.09, 0, 19.3)
		m(-9.62, 9.68, -3.31, -2.51, 0, 11.05)
		m(9.68, 10.48, -3.31, 8.09, 0, 11.05)
		m(-14.92, -14.12, 2.49, 8.09, 0, 19.3)
		-- the turret on the mid landing's outer corner (its stone drum to 17)
		bp:add("cyl", 17, 7.2, 7.2, 9.88, y + 8.5, oz + 2.91, 0, 0, 90, stone)
		-- the lantern by the store door under the top landing
		bp:box(
			0.6,
			0.8,
			0.6,
			-9.4,
			y + 5.2,
			oz - 2.1,
			{ c = "#FFD08A", m = "Neon", lod = "detail", t = 0.2, tag = "lamp" }
		)
		bp:light(-9.4, y + 5.2, oz - 1.4, "#FFBA6E", 16, 0.9, "lamp")
	else
		-- the plank floor, the three posts and the lean-to roof (only the floor collides)
		m(-6.5, 6.5, -1.5, 5.53, 0, 0.4, o(SITE_WOOD, "shell", { q = true }))
		for _, px in { -6.2, 0, 6.2 } do
			m(px - 0.25, px + 0.25, -1.55, -1.05, 0.4, 7.6, o(SITE_WOOD, "shell", { col = false }))
		end
		m(-6.8, 6.8, -2.1, 5.53, 7.6, 8, o({ c = "#343B47", m = "Slate" }, "shell", { col = false }))
	end
	bp:endKit()
	return {
		name = `WallSite_{site.id}`,
		bp = bp,
		at = { x = site.x, y = 0, z = site.z, rot = site.rot },
		tag = "wallSite",
	}
end

-- Town wall: pieces of at most PIECE studs between the wall corners (shorter on a slope), a round tower on every
-- corner away from the gates, gatehouses where the gates are and water gates where the river crosses the wall.
function Structures.walls(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	local wall = city.wall
	local river = city.terrain.river
	local n = #wall
	local inside = function(x: number, z: number): boolean
		-- even-odd test against the wall polygon
		local c = false
		local j = n
		for i = 1, n do
			local xi, zi, xj, zj = wall[i][1], wall[i][2], wall[j][1], wall[j][2]
			if (zi > z) ~= (zj > z) and x < (xj - xi) * (z - zi) / (zj - zi) + xi then
				c = not c
			end
			j = i
		end
		return c
	end
	-- miasto R11: the wall's dry pieces { ax, az, bx, bz, top } (the stairs' walk) and the pieces with no buttress
	-- (a stairs or a guard post of city.wallStairs stands against them)
	local walkPieces: { { number } } = {}
	local function bareAt(x: number, z: number): boolean
		for _, site in city.wallStairs or {} do
			local half = Structures.WALL_SITE[site.kind].half
			if math.sqrt((x - site.x) ^ 2 + (z - site.z) ^ 2) < half + 2 then
				return true
			end
		end
		return false
	end
	-- which corners get a tower (none within TOWER_CLEAR of a gate: the gatehouse stands there)
	local towerAt: { boolean } = {}
	for i, corner in wall do
		local nearGate = false
		for _, gate in city.gates do
			if math.sqrt((gate.x - corner[1]) ^ 2 + (gate.z - corner[2]) ^ 2) < Structures.TOWER_CLEAR then
				nearGate = true
			end
		end
		towerAt[i] = not nearGate
	end
	-- how far the wall stops short of corner i (a tower), or runs past it (negative: the two pieces' outer faces meet)
	local function inset(i: number): number
		if towerAt[i] then
			return Structures.TOWER_INSET
		end
		local p, c, q = wall[(i - 2) % n + 1], wall[i], wall[i % n + 1]
		local ax, az, bx, bz = c[1] - p[1], c[2] - p[2], q[1] - c[1], q[2] - c[2]
		local turn =
			math.acos(math.clamp((ax * bx + az * bz) / math.sqrt((ax * ax + az * az) * (bx * bx + bz * bz)), -1, 1))
		return -Structures.KIT_HALF_DEPTH * math.tan(math.min(turn, math.rad(80)) / 2)
	end
	-- the ground's range under a straight run (as wallPiece samples it)
	local function range(ax: number, az: number, bx: number, bz: number): number
		local lo, hi = math.huge, -math.huge
		for k = 0, 4 do
			local h = ground(ax + (bx - ax) * k / 4, az + (bz - az) * k / 4)
			lo, hi = math.min(lo, h), math.max(hi, h)
		end
		return hi - lo
	end
	for i = 1, n do
		local a, b = wall[i], wall[i % n + 1]
		local first, last = i, i % n + 1
		local ax, az, bx, bz = a[1], a[2], b[1], b[2]
		local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
		local ux, uz = (bx - ax) / len, (bz - az) / len
		-- make local -Z (front) face out of the city: front of rotOf(u) is (uz, -ux)
		if inside((ax + bx) / 2 + uz * 8, (az + bz) / 2 - ux * 8) then
			ax, az, bx, bz = bx, bz, ax, az
			ux, uz = -ux, -uz
			first, last = last, first
		end
		-- cut points: corners (tower radius), gates, the river
		local cuts: { { number } } = {} -- { from, to, kind } along the segment, kind 0 = wall, 1 = water gate
		-- the run from `start` to `stop` along the segment (past its ends at a corner without a tower), less the gates
		local start, stop = inset(first), len - inset(last)
		local skip: { { number } } = {}
		for _, gate in city.gates do
			local d, t = segDist(ax, az, bx, bz, gate.x, gate.z)
			if d < 4 then
				local at = t * len
				local half = Structures.gateHalf(gate.id)
				table.insert(skip, { at - half, at + half })
			end
		end
		table.sort(skip, function(p, q)
			return p[1] < q[1]
		end)
		local cur = start
		for _, s in skip do
			local to = math.min(s[1], stop)
			if to > cur then
				table.insert(cuts, { cur, to })
			end
			cur = math.max(cur, s[2])
		end
		if cur < stop then
			table.insert(cuts, { cur, stop })
		end
		local riverAt = crossing(ax, az, bx, bz, river.pts)
		-- the line's pieces in order: { from, to, water gate (1) or not (0) }
		local line: { { number } } = {}
		for _, c in cuts do
			local from, to = c[1], c[2]
			local spans: { { number } } = {}
			if riverAt and riverAt > from and riverAt < to then
				local half = Structures.WATER_GATE / 2
				local w0, w1 = math.max(from, riverAt - half), math.min(to, riverAt + half)
				if w0 > from + 1 then
					table.insert(spans, { from, w0, 0 })
				end
				table.insert(spans, { w0, w1, 1 })
				if w1 < to - 1 then
					table.insert(spans, { w1, to, 0 })
				end
			else
				table.insert(spans, { from, to, 0 })
			end
			for _, sp in spans do
				local L = sp[2] - sp[1]
				if sp[3] == 1 then
					table.insert(line, sp) -- the water gate is one piece
					continue
				end
				-- equal pieces of at most PIECE studs, each halved while the ground under it varies by more than STEP
				local function split(s0: number, s1: number)
					if
						s1 - s0 >= 2 * Structures.PIECE_MIN
						and range(ax + ux * s0, az + uz * s0, ax + ux * s1, az + uz * s1) > Structures.STEP
					then
						split(s0, (s0 + s1) / 2)
						split((s0 + s1) / 2, s1)
					else
						table.insert(line, { s0, s1, 0 })
					end
				end
				local pieces = math.max(1, math.ceil(L / Structures.PIECE))
				for k = 0, pieces - 1 do
					split(sp[1] + L * k / pieces, sp[1] + L * (k + 1) / pieces)
				end
			end
		end
		-- miasto R19: the walk's height beside a water gate
		local walks: { [number]: number } = {}
		local shore: { [number]: boolean } = {}
		for g, r in line do
			if r[3] == 1 then
				for _, dir in { -1, 1 } do
					for k = 1, #line do
						local at = g + dir * k
						local p, q = line[at], line[at - dir]
						-- the next piece on the same run (no gate between), its natural top against the walk's climb
						if not p or p[3] == 1 or math.abs((if dir > 0 then p[1] - q[2] else q[1] - p[2])) > 0.01 then
							break
						end
						local hi = 0
						for i5 = 0, 4 do
							local d = p[1] + (p[2] - p[1]) * i5 / 4
							hi = math.max(hi, ground(ax + ux * d, az + uz * d))
						end
						local natural = hi + Structures.WALL_HEIGHT
						local top = river.water + Structures.WALL_HEIGHT + (k - 1) * Structures.WALK_STEP
						if natural - top > Structures.WALK_GRADE then
							break
						end
						shore[at] = k == 1
						if natural > top then
							walks[at] = top
						elseif k > 1 then
							break
						end
					end
				end
			end
		end
		for at, r in line do
			local s0, s1 = r[1], r[2]
			local water = if r[3] == 1 then { bed = river.bed, level = river.water } else nil
			local pax, paz, pbx, pbz = ax + ux * s0, az + uz * s0, ax + ux * s1, az + uz * s1
			local build, top = wallPiece(
				pax,
				paz,
				pbx,
				pbz,
				ground,
				water,
				s1 - s0 + 2 * Structures.OVERLAP,
				bareAt((pax + pbx) / 2, (paz + pbz) / 2),
				walks[at],
				shore[at]
			)
			table.insert(out, build)
			if not water then
				table.insert(walkPieces, { pax, paz, pbx, pbz, top })
			end
		end
	end
	-- miasto R13: the round and the square tower in turn along the wall, each turned out along its corner's bisector
	local towers = 0
	for i, corner in wall do
		if towerAt[i] then
			towers += 1
			local p, q = wall[(i - 2) % n + 1], wall[i % n + 1]
			local function unit(ax: number, az: number, bx: number, bz: number): (number, number)
				local l = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
				return (bx - ax) / l, (bz - az) / l
			end
			local u1x, u1z = unit(p[1], p[2], corner[1], corner[2])
			local u2x, u2z = unit(corner[1], corner[2], q[1], q[2])
			-- the two runs' normals (either side), summed, then pointed out of the city
			local ox, oz = u1z + u2z, -u1x - u2x
			local ol = math.sqrt(ox * ox + oz * oz)
			if ol < 1e-6 then
				ox, oz, ol = u1z, -u1x, 1
			end
			ox, oz = ox / ol, oz / ol
			if inside(corner[1] + ox * 12, corner[2] + oz * 12) then
				ox, oz = -ox, -oz
			end
			-- local -Z (the front of rotOf(u) is (uz, -ux)) out of the city
			local rot = rotOf(-oz, ox)
			table.insert(out, tower(corner[1], corner[2], ground, towers % 2 == 0, rot, i % 3 == 0))
		end
	end
	-- miasto R11: the stairs up to the walk and the guard posts against the wall's inner face
	local sites: { any } = city.wallStairs or {}
	for i, site in sites do
		table.insert(out, Structures.wallSite(site, i, Structures.walkAt(walkPieces, site), ground))
	end
	for _, gate in city.gates do
		table.insert(out, if Structures.towerGate(gate.id) then gateTower(gate, ground) else postern(gate, ground))
	end
	return out
end

-- miasto R18 (2026-12-23, art/zespol/miasto/mur-oporowy v3): the terraces' retaining walls and the ramps' side walls are
-- kit slots "retain:<size><Long|Short>" (Data/Kit) stretched to the piece's length, by the piece's height (up to 9, up to
-- 14, over it) and its length in model studs (the models are 22 and 9 long). The slot is as high as the generator's
-- piece with its cap (RETAIN_CAP over `top`: the plan's `top` is already the parapet 2.5 over the terrace), its front to
-- local -Z, the low side. A piece too long for one model gets two slots; one too short (the model would stick out past
-- its ends) keeps the generator's box in the models' stone. The box is the collision either way ("retain:" is in
-- Kit.KEEP_PIECES).
Structures.RETAIN_CAP = 0.5
Structures.RETAIN_LONG = 22
Structures.RETAIN_SHORT = 9
Structures.RETAIN_SLACK = 0.25 -- model studs the shortest model may stick out past a piece's ends in all
Structures.RETAIN_SPLIT = 14 -- model studs from which the long model is nearer than the short one
Structures.RETAIN_SIZES = table.freeze({
	{ key = "low", height = 8, upTo = 9 },
	{ key = "mid", height = 12, upTo = 14 },
	{ key = "high", height = 18, upTo = math.huge },
}) :: { { key: string, height: number, upTo: number } }
local RETAIN_STONE: Swatch = { c = "#75726D", m = "Slate" }

local function retainSize(h: number): { key: string, height: number, upTo: number }
	for _, size in Structures.RETAIN_SIZES do
		if h <= size.upTo then
			return size
		end
	end
	return Structures.RETAIN_SIZES[#Structures.RETAIN_SIZES]
end

-- The slot key of a retaining wall `h` high and `L` long and how many slots share its length (0: too short, no model).
function Structures.retainSlot(h: number, L: number): (string, number)
	local size = retainSize(h)
	local length = L * size.height / (h + Structures.RETAIN_CAP)
	if length < Structures.RETAIN_SHORT * KitSeat.STRETCH_MIN - Structures.RETAIN_SLACK then
		return "", 0
	end
	local long = length >= Structures.RETAIN_SPLIT
	local most = Structures.RETAIN_LONG * KitSeat.STRETCH_MAX
	return `retain:{size.key}{if long then "Long" else "Short"}`, math.max(1, math.ceil(length / most))
end

-- The unit vector along a retaining wall whose piece's local -Z faces its low side, and that side's normal.
local function retainFacing(w: any, ground: Ground): (number, number, number, number)
	local ax, az, bx, bz = w.a[1], w.a[2], w.b[1], w.b[2]
	local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
	local ux, uz = (bx - ax) / len, (bz - az) / len
	local mx, mz = (ax + bx) / 2, (az + bz) / 2
	if ground(mx + uz * 4, mz - ux * 4) > ground(mx - uz * 4, mz + ux * 4) then
		ux, uz = -ux, -uz
	end
	return ux, uz, uz, -ux
end

-- miasto R18: the corners of the retaining walls: two pieces about square to each other whose ends meet. A post stands
-- on the crossing of their axes, as high as the taller of the two, its bonded sides (local -Z and -X) to the walls' low
-- sides. None on a street, a ramp or a bridge (past the walls themselves), before a door, or over a taller post.
export type RetainPost = { x: number, z: number, rot: number, top: number, bottom: number, walls: { string } }
Structures.POST_REACH = 2.5 -- a wall's end from the crossing
Structures.POST_SQUARE = 0.26 -- cosine of the angle between the two (about 75..105 degrees)
Structures.POST_HALF = 1.55 -- half the post's shaft at scale 1
Structures.POST_DOOR = 6
Structures.POST_NUDGE = 0.65
function Structures.retainPosts(city: any, ground: Ground): { RetainPost }
	local found: { RetainPost } = {}
	local walls = {}
	for _, w in city.retaining do
		-- miasto R19: a ramp's side walls end at the ramp's own posts and under its balustrades
		if w.kind == "retaining" then
			table.insert(walls, w)
		end
	end
	for i, v in walls do
		local ux, uz, vnx, vnz = retainFacing(v, ground)
		for j = i + 1, #walls do
			local w = walls[j]
			local tx, tz, wnx, wnz = retainFacing(w, ground)
			local den = ux * tz - uz * tx
			if math.abs(ux * tx + uz * tz) > Structures.POST_SQUARE then
				continue
			end
			local s = ((w.a[1] - v.a[1]) * tz - (w.a[2] - v.a[2]) * tx) / den
			local x, z = v.a[1] + ux * s, v.a[2] + uz * s
			local function reach(p: any): number
				return math.min(
					math.sqrt((p.a[1] - x) ^ 2 + (p.a[2] - z) ^ 2),
					math.sqrt((p.b[1] - x) ^ 2 + (p.b[2] - z) ^ 2)
				)
			end
			if reach(v) > Structures.POST_REACH or reach(w) > Structures.POST_REACH then
				continue
			end
			-- local +X against one low side so that +Z (= +X turned a quarter) is against the other
			local rot = if vnz * wnx - vnx * wnz < 0 then rotOf(-vnx, -vnz) else rotOf(-wnx, -wnz)
			local tall = if w.top > v.top then w else v
			table.insert(
				found,
				{ x = x, z = z, rot = rot, top = tall.top, bottom = tall.bottom, walls = { v.id, w.id } }
			)
		end
	end
	table.sort(found, function(p, q)
		if p.top ~= q.top then
			return p.top > q.top
		end
		return if p.x ~= q.x then p.x < q.x else p.z < q.z
	end)
	local out: { RetainPost } = {}
	for _, p in found do
		local h = p.top - p.bottom
		local half = Structures.POST_HALF * (h + Structures.RETAIN_CAP) / retainSize(h).height
		local ok = true
		for _, q in out do
			if (p.x - q.x) ^ 2 + (p.z - q.z) ^ 2 < (2 * half) ^ 2 then
				ok = false
			end
		end
		for _, lot in city.lots do
			local dx, dz = TownGeom.door(lot.x, lot.z, lot.d, lot.rot)
			ok = ok and (dx - p.x) ^ 2 + (dz - p.z) ^ 2 > Structures.POST_DOOR ^ 2
		end
		for _, sp in city.specials do
			local dx, dz = TownGeom.door(sp.x, sp.z, sp.d, sp.rot)
			ok = ok and (dx - p.x) ^ 2 + (dz - p.z) ^ 2 > Structures.POST_DOOR ^ 2
		end
		if not ok then
			continue
		end
		-- at a ramp's mouth the post moves a little off the roadway (its walls stand on the very edge)
		local r = math.rad(p.rot)
		local cos, sin = math.cos(r), math.sin(r)
		local nudge = Structures.POST_NUDGE
		for _, d in { { 0, 0 }, { nudge, 0 }, { -nudge, 0 }, { 0, nudge }, { 0, -nudge } } do
			local clear = true
			for _, c in { { -1, -1 }, { -1, 1 }, { 1, -1 }, { 1, 1 } } do
				local lx, lz = d[1] + c[1] * half, d[2] + c[2] * half
				clear = clear and not Structures.onWay(city, p.x + lx * cos + lz * sin, p.z - lx * sin + lz * cos)
			end
			if clear then
				p.x, p.z = p.x + d[1] * cos + d[2] * sin, p.z - d[1] * sin + d[2] * cos
				table.insert(out, p)
				break
			end
		end
	end
	return out
end

-- Is (x, z) on the roadway of a street or a ramp, or on a bridge?
function Structures.onWay(city: any, x: number, z: number): boolean
	for _, street in city.streets do
		if TownGeom.lineDist(street.pts, x, z) < street.w / 2 then
			return true
		end
	end
	for _, ramp in city.terrain.ramps do
		if TownGeom.lineDist(ramp.pts, x, z) < ramp.w / 2 then
			return true
		end
	end
	for _, b in city.bridges do
		if TownGeom.inPoly(TownGeom.rect(b.x, b.z, b.w, b.len, b.rot), x, z) then
			return true
		end
	end
	return false
end

-- How far each retaining wall (by id) steps back from its low side and down, in studs: neighbours overlap by 1.2 studs
-- with the same faces and copings, so no two walls that meet share a step (else their planes would flicker).
Structures.RETAIN_STEP = 0.04
function Structures.retainSteps(city: any): { [string]: number }
	local steps: { [string]: number } = {}
	local before: { any } = {}
	for _, w in city.retaining do
		if w.kind == "cliff" then
			continue
		end
		local taken: { [number]: boolean } = {}
		for _, v in before do
			for _, pair in { { v, w }, { w, v } } do
				local seg = pair[1]
				for _, e in { pair[2].a, pair[2].b } do
					if TownGeom.segDist(seg.a[1], seg.a[2], seg.b[1], seg.b[2], e[1], e[2]) < 1.3 then
						taken[steps[v.id]] = true
					end
				end
			end
		end
		local step = 0
		while taken[step] do
			step += 1
		end
		steps[w.id] = step
		table.insert(before, w)
	end
	for id, step in steps do
		steps[id] = step * Structures.RETAIN_STEP
	end
	return steps
end

-- miasto R22 (2026-12-23, art/zespol/miasto/skala-zamkowa v3): the castle rock's cliffs. The plan's `cliff` pieces that
-- run on in one line are one run, split into modules of about CLIFF_MODULE studs (kit slots "cliff:a" and "cliff:b" in
-- turn, each stretched alike; miasto R28) with a buttress ("cliff:post") on every bend and free end. The models
-- are 1:1 in height: their z 0 on the plan's `bottom`, their coping's top on its `top`, the parapet over the terrace as
-- before. They have no backs under the parapet: a rock lining stands behind their faces. The collision is two plain
-- boxes a run (the rock's face, the parapet), nothing to climb; the plain rock and its boulders are only the look until
-- the import.
export type CliffRun = {
	a: { number },
	b: { number },
	len: number,
	top: number,
	bottom: number,
	ids: { string },
}
export type CliffPost = { x: number, z: number, rot: number, top: number, bottom: number }
Structures.CLIFF_MODULE = 24
Structures.CLIFF_FACE = 3.6 -- the rock's face before the run's axis ...
Structures.CLIFF_BACK = 1.5
Structures.CLIFF_LEDGE = 2.9 -- ... up to this under its top, where the parapet's foot is
Structures.CLIFF_POST = 2.5 -- half a buttress' width
local CLIFF_ORDER = { "a", "b" }
local CLIFF_ROCK: Swatch = { c = "#5C5752", m = "Rock" }

-- The plan's cliff pieces joined into straight runs.
function Structures.cliffRuns(city: any): { CliffRun }
	local out: { CliffRun } = {}
	for _, w in city.retaining do
		if w.kind ~= "cliff" then
			continue
		end
		local dx, dz = w.b[1] - w.a[1], w.b[2] - w.a[2]
		local len = math.sqrt(dx * dx + dz * dz)
		local last = out[#out]
		if
			last
			and last.b[1] == w.a[1]
			and last.b[2] == w.a[2]
			and last.top == w.top
			and last.bottom == w.bottom
			and ((last.b[1] - last.a[1]) * dx + (last.b[2] - last.a[2]) * dz) / (last.len * len) > 0.999
		then
			last.b = w.b
			last.len = math.sqrt((w.b[1] - last.a[1]) ^ 2 + (w.b[2] - last.a[2]) ^ 2)
			table.insert(last.ids, w.id)
		else
			table.insert(out, { a = w.a, b = w.b, len = len, top = w.top, bottom = w.bottom, ids = { w.id } })
		end
	end
	return out
end

-- The buttresses: one on the bend where two runs meet (turned half way between them), one on every free end.
function Structures.cliffPosts(city: any, ground: Ground): { CliffPost }
	local runs = Structures.cliffRuns(city)
	local out: { CliffPost } = {}
	for i, run in runs do
		local ux, uz, nx, nz = retainFacing(run, ground)
		for _, e in { run.a, run.b } do
			local bend = false
			for j, other in runs do
				for _, q in { other.a, other.b } do
					if j ~= i and (q[1] - e[1]) ^ 2 + (q[2] - e[2]) ^ 2 < 4 then
						bend = true
						if j > i then
							local tx, tz, ox, oz = retainFacing(other, ground)
							local den = ux * tz - uz * tx
							local s = ((other.a[1] - run.a[1]) * tz - (other.a[2] - run.a[2]) * tx) / den
							table.insert(out, {
								x = run.a[1] + ux * s,
								z = run.a[2] + uz * s,
								-- the front (local -Z) between the two low sides
								rot = rotOf(-(nz + oz), nx + ox),
								top = run.top,
								bottom = run.bottom,
							})
						end
					end
				end
			end
			if not bend then
				table.insert(out, { x = e[1], z = e[2], rot = rotOf(ux, uz), top = run.top, bottom = run.bottom })
			end
		end
	end
	return out
end

local function cliffs(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	-- the whole collision of a run or a buttress from x0 to x1: never seen (tag "barrier": the audits know it)
	local function solid(bp: BP, x: number, w: number, bottom: number, top: number)
		local ledge = top - Structures.CLIFF_LEDGE
		local face, back = Structures.CLIFF_FACE, Structures.CLIFF_BACK
		local wall = o(CLIFF_ROCK, "shell", { t = 1, tag = "barrier", q = true, jitter = 0 })
		bp:box(w, ledge - bottom, face + back, x, (ledge + bottom) / 2, (back - face) / 2, wall)
		bp:box(w, top - ledge, back * 2, x, (top + ledge) / 2, 0, wall)
	end
	local look = o(CLIFF_ROCK, "shell", { col = false, q = false })
	for _, run in Structures.cliffRuns(city) do
		local mx, mz = (run.a[1] + run.b[1]) / 2, (run.a[2] + run.b[2]) / 2
		local ux, uz = retainFacing(run, ground)
		local along = ux * (run.b[1] - run.a[1]) + uz * (run.b[2] - run.a[2]) > 0
		local bp = Blueprint.new(hash(mx, mz))
		local top, bottom = run.top, run.bottom
		local h = top - bottom
		-- rather a little short than long: a stretched rock shows it
		local n = math.max(1, math.ceil(run.len / Structures.CLIFF_MODULE - 0.2))
		local len = run.len / n
		for k = 1, n do
			local x = (k - 0.5) * len - run.len / 2
			local kind = CLIFF_ORDER[((if along then k else n + 1 - k) - 1) % #CLIFF_ORDER + 1]
			bp:beginKit(`cliff:{kind}`, x, bottom, 0, 1, "shell", len)
			bp:box(len, h, 3, x, (top + bottom) / 2, 0, look)
			for _ = 1, 2 do
				local s = bp.rng:float(2.5, 5)
				bp:rbox(
					s,
					s * bp.rng:float(0.6, 1.2),
					s,
					x + bp.rng:float(-len / 2, len / 2),
					bottom + bp.rng:float(1, h * 0.7),
					-1.5 - s * 0.2,
					bp.rng:float(-20, 20),
					bp.rng:float(0, 90),
					bp.rng:float(-20, 20),
					o(CLIFF_ROCK, "detail", { col = false, q = false, jitter = 0.08 })
				)
			end
			bp:endKit()
		end
		-- behind the models' faces (at least 1.3 before the axis), inside the plain rock before the import
		local foot = top - Structures.CLIFF_LEDGE
		bp:box(run.len - 0.1, foot - bottom, 2.6, 0, (foot + bottom) / 2, 0.15, look)
		solid(bp, 0, run.len, bottom, top)
		table.insert(out, {
			name = "Cliff",
			bp = bp,
			at = { x = mx, y = 0, z = mz, rot = rotOf(ux, uz) },
			tag = "retaining",
		})
	end
	for _, p in Structures.cliffPosts(city, ground) do
		local bp = Blueprint.new(hash(p.x, p.z))
		local w = Structures.CLIFF_POST * 2
		bp:beginKit("cliff:post", 0, p.bottom, 0, 1, "shell")
		bp:box(w, p.top - p.bottom - 0.05, 3.3, 0, (p.top + p.bottom) / 2, -0.2, look)
		bp:endKit()
		solid(bp, 0, w, p.bottom, p.top)
		table.insert(out, {
			name = "CliffPost",
			bp = bp,
			at = { x = p.x, y = 0, z = p.z, rot = p.rot },
			tag = "retaining",
		})
	end
	return out
end

-- miasto R28 (2026-12-24, the critic's review: "two bare walls fill the frame"): the fountain niches and the banners on
-- the upper terrace's walls, each on the seam at the end `b` of the plan's wall (between the models' buttresses, off
-- their ivy), its foot on the ground before the wall, made smaller to end under the wall's coping.
Structures.WALL_DECOR = table.freeze({
	{ wall = "rw011", kind = "banner" },
	{ wall = "rw015", kind = "niche" },
	{ wall = "rw019", kind = "banner" },
	{ wall = "rw021", kind = "niche" },
	-- R31: the two bare walls either side of the Square of Four Paths' south stairs
	{ wall = "rw016", kind = "banner", at = 0.55 },
	{ wall = "rw018", kind = "banner", at = 0.45 },
	{ wall = "rw022", kind = "banner" },
	{ wall = "rw024", kind = "banner" },
	-- R32: the terrace wall under the cathedral
	{ wall = "rw175", kind = "banner", at = 0.18 },
	{ wall = "rw175", kind = "banner", at = 0.7 },
}) :: { { wall: string, kind: string, at: number? } }
Structures.NICHE_HALF = 6
Structures.NICHE_DEEP = 4.42

function Structures.wallDecor(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	local steps = Structures.retainSteps(city)
	for _, d in Structures.WALL_DECOR do
		local w: any = nil
		for _, v in city.retaining do
			if v.id == d.wall then
				w = v
			end
		end
		if not w then
			continue
		end
		local ux, uz, nx, nz = retainFacing(w, ground)
		local h = w.top - w.bottom
		-- the wall's face before its axis (Blender y -1.25 at the model's own height)
		local face = 1.25 * (h + Structures.RETAIN_CAP) / retainSize(h).height - (steps[w.id] or 0)
		local at = d.at or 1
		local x = w.a[1] + (w.b[1] - w.a[1]) * at + nx * face
		local z = w.a[2] + (w.b[2] - w.a[2]) * at + nz * face
		local foot = ground(x + nx * 3, z + nz * 3)
		local room = w.top + 0.3 - foot
		local bp = Blueprint.new(hash(x, z))
		if d.kind == "niche" then
			local k = math.min(1, room / 13)
			local function wall(width: number, height: number, deep: number, px: number, y: number, pz: number)
				local look = o(WALL_STONE, "shell", { t = 1, tag = "barrier", jitter = 0 })
				bp:box(width * k, height * k, deep * k, px * k, y * k, pz * k, look)
			end
			wall(8, 14.5, 1.6, 0, 5.75, -0.8)
			wall(5, 4.5, 2.8, 0, 0.75, -2.9)
			wall(1.95, 6.6, 3.1, -5, 1.8, -1.55)
			wall(1.95, 6.6, 3.1, 5, 1.8, -1.55)
			bp:beginKit("retain:niche", 0, 0, 0, k, "detail")
			bp:box(8 * k, 12.5 * k, 1.6 * k, 0, 6.25 * k, -0.8 * k, o(WALL_STONE, "detail", { col = false }))
			bp:box(5 * k, 3 * k, 2.8 * k, 0, 1.5 * k, -2.9 * k, o(WALL_CAP, "detail", { col = false }))
			bp:endKit()
			bp:light(0, 7.6 * k, -5.2 * k, "#FFBA6E", 16, 1.5, "lamp")
		else
			local rise = 0.8
			local k = math.min(1, (room - rise) / 12.25)
			bp:beginKit("retain:banner", 0, rise, 0, k, "detail")
			bp:box(5 * k, 11 * k, 0.3, 0, rise + 6.1 * k, -0.4, {
				c = "#1E2A44",
				m = "Fabric",
				lod = "detail",
				col = false,
			})
			bp:endKit()
		end
		table.insert(out, {
			name = if d.kind == "niche" then "WallNiche" else "WallBanner",
			bp = bp,
			at = { x = x, y = foot, z = z, rot = rotOf(ux, uz) },
			tag = "retaining",
		})
	end
	return out
end

-- Retaining walls and ramp side walls from the plan (Data/Town retaining), the walls' corner posts, then the castle
-- rock's cliffs.
function Structures.retaining(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	local steps = Structures.retainSteps(city)
	for _, w in city.retaining do
		local ax, az, bx, bz = w.a[1], w.a[2], w.b[1], w.b[2]
		local len = math.sqrt((bx - ax) ^ 2 + (bz - az) ^ 2)
		if len >= 0.5 and w.kind ~= "cliff" then
			local mx, mz = (ax + bx) / 2, (az + bz) / 2
			-- local -Z must face the low side
			local ux, uz, nx, nz = retainFacing(w, ground)
			local back = steps[w.id] or 0
			local bp = Blueprint.new(hash(mx, mz))
			local h = w.top - w.bottom
			local L = len + 1.2
			local key, parts = Structures.retainSlot(h, L)
			local modelled = parts > 0
			local run = L / math.max(parts, 1)
			for k = 1, math.max(parts, 1) do
				local x0 = (k - 0.5) * run - L / 2
				local cap = if parts > 1 then run else L + 0.3
				if modelled then
					local s = h + Structures.RETAIN_CAP
					bp:beginKit(key, x0, w.bottom, 0, s, "shell", run)
				end
				bp:box(
					run,
					h,
					2.5,
					x0,
					(w.top + w.bottom) / 2,
					0,
					o(if modelled then WALL_STONE else RETAIN_STONE, "shell", { q = true })
				)
				bp:box(cap, 0.5, 3.1, x0, w.top + 0.25, 0, o(if modelled then WALL_CAP else RETAIN_STONE))
				if h > 7 then
					local n = math.floor(run / 8)
					for i = 1, n do
						local x = x0 - run / 2 + i * run / (n + 1)
						bp:add("wedge", 1.8, h - 3, 2, x, w.bottom + (h - 3) / 2, -2.25, 0, 0, 0, o(WALL_STONE))
					end
				end
				-- the generator's flat ivy only stands in for the model's own
				if modelled and bp.rng:chance(0.35) then
					local iv = Palette.pick(bp.rng, Palette.moss)
					local ih = bp.rng:float(2, math.max(2.5, h * 0.6))
					bp:box(
						bp.rng:float(2, 5),
						ih,
						0.3,
						x0 + bp.rng:float(-run / 3, run / 3),
						w.top - ih / 2,
						-1.4,
						o(iv, "fine")
					)
				end
				bp:endKit()
			end
			if modelled then
				-- the models have no back (art WPISY) and the parapet stands 2.5 over the terrace: a stone lining
				-- behind them up to their coping's underside, inside the generator's box and cap before the import
				local scale = (h + Structures.RETAIN_CAP) / retainSize(h).height
				local top = w.top + Structures.RETAIN_CAP - 0.45 * scale
				local depth = math.min(1.2, 1.25 * scale - 0.05)
				bp:box(
					L - 0.1,
					top - w.bottom,
					depth - 0.4,
					0,
					(top + w.bottom) / 2,
					(depth + 0.4) / 2,
					o(RETAIN_STONE, "shell", { q = false, col = false })
				)
			end
			table.insert(out, {
				name = "Retaining",
				bp = bp,
				at = { x = mx - nx * back, y = -back, z = mz - nz * back, rot = rotOf(ux, uz) },
				tag = "retaining",
			})
		end
	end
	for _, p in Structures.retainPosts(city, ground) do
		local bp = Blueprint.new(hash(p.x, p.z))
		local h = p.top - p.bottom
		local size = retainSize(h)
		local s = h + Structures.RETAIN_CAP
		local side = 2 * Structures.POST_HALF * s / size.height
		bp:beginKit(`retain:{size.key}Post`, 0, p.bottom, 0, s, "shell")
		bp:box(side, h, side, 0, (p.top + p.bottom) / 2, 0, o(WALL_STONE, "shell", { q = true }))
		bp:box(side + 0.4, 0.55, side + 0.4, 0, p.top + 0.275, 0, o(WALL_CAP))
		bp:endKit()
		table.insert(out, {
			name = "RetainPost",
			bp = bp,
			at = { x = p.x, y = 0, z = p.z, rot = p.rot },
			tag = "retaining",
		})
	end
	for _, b in cliffs(city, ground) do
		table.insert(out, b :: any)
	end
	return out
end

-- miasto R19 (2026-12-23, art/zespol/miasto/zejscia v3, owner 100/100): the city's descents by ramp id (art WPISY).
-- `posts` and `rails` are distances up the run from its low end (both sides alike), `postOff` / `railOff` how far the
-- posts' and the balustrades' axes stand past the ramp's edge, `paving` the number of paving slots up the run, `scale`
-- their size (the models are PAVING_W wide; the Western Ramp's stones are its lane's, two thirds as big). A stairs is one
-- model with its own cheeks and four posts. Every slot's pieces are the look before the import and the collision after
-- it ("ramp:" is in Kit.KEEP_PIECES).
export type RampLook = {
	scale: number,
	paving: number,
	posts: { number },
	postOff: number,
	rail: string,
	railLen: number,
	rails: { number },
	railOff: number,
	fill: { number }?,
}
Structures.PAVING_W = 18
-- the paving's top over the ground's slope, a stairs' foot over its low end: the drawn ground (4-stud columns) lies up
-- to 0.18 over the slope where a run starts and came through the first stones
Structures.RAMP_LIFT = 0.25
Structures.STAIR_LIFT = 0.15
Structures.RAMPS = (
	table.freeze({
		krolewska = {
			scale = 1,
			paving = 6,
			posts = { 2, 22.667, 43.333, 64 },
			postOff = 0.9,
			rail = "ramp:railRoyal",
			railLen = 9.833,
			rails = { 7.417, 17.25, 28.083, 37.917, 48.75, 58.583 },
			railOff = 0.7,
		},
		zachodnia = {
			scale = 2 / 3,
			paving = 7,
			posts = { 2, 12, 22, 48 },
			postOff = 0.9,
			rail = "ramp:railWest",
			railLen = 10,
			rails = { 7, 17 },
			railOff = 0.7,
			-- the corner between the terrace's wall (rw012, rw013) and the side wall that starts at the post on 22: from, to
			-- up the run, from, to past the ramp's edge, the top's height
			fill = { 19.8, 21.7, 1.45, 2.45, 16.95 },
		},
	}) :: any
) :: { [string]: RampLook }
Structures.STAIR_CHEEK = { 6.2, 7.6 } -- a stairs model's cheeks from its axis (6 + 0.2 .. 1.6)
local RAMP_FLAME: Swatch = { c = "#FFB35C", m = "Neon" }
local POST_FLAME = 4.87 -- the flame's foot over a post's pivot

-- The fire baskets on the ramps' and the stairs' posts: { x, y (the flame's foot), z }.
function Structures.rampFlames(city: any): { { x: number, y: number, z: number } }
	local out = {}
	for _, ramp in city.terrain.ramps do
		local a, b = ramp.pts[1], ramp.pts[#ramp.pts]
		local run = math.sqrt((b[1] - a[1]) ^ 2 + (b[2] - a[2]) ^ 2)
		local ux, uz = (b[1] - a[1]) / run, (b[2] - a[2]) / run
		local function add(t: number, off: number, y: number)
			for _, side in { -1, 1 } do
				table.insert(out, { x = a[1] + ux * t - uz * off * side, y = y, z = a[2] + uz * t + ux * off * side })
			end
		end
		local look = Structures.RAMPS[ramp.id]
		if look then
			for _, t in look.posts do
				local y = a[3] + (b[3] - a[3]) * t / run + Structures.RAMP_LIFT
				add(t, ramp.w / 2 + look.postOff, y + POST_FLAME)
			end
		elseif ramp.stairs then
			add(0.1, 6.95, a[3] + Structures.STAIR_LIFT + POST_FLAME)
			add(run + 0.3, 6.95, b[3] + Structures.STAIR_LIFT + POST_FLAME)
		end
	end
	return out
end

-- A post `h` high (without its fire basket) with the generator's stand-in flame; its foot at (x, y, z).
local function rampPost(bp: BP, x: number, y: number, z: number)
	bp:box(1.6, 4, 1.6, x, y + 1.6, z, o(RETAIN_STONE, "shell", { q = true }))
	bp:box(1.8, 0.5, 1.8, x, y + 3.85, z, o(WALL_CAP, "shell", { q = true }))
	bp:box(0.9, 1, 0.9, x, y + POST_FLAME, z, o(RAMP_FLAME, "detail", { jitter = 0 }))
end

-- The ramps' paving with their sills, balustrades and posts, the steps and cheeks of the grand stairs.
function Structures.ramps(city: any): { Build }
	local out: { Build } = {}
	for _, ramp in city.terrain.ramps do
		local pts = ramp.pts
		for i = 1, #pts - 1 do
			local a, b = pts[i], pts[i + 1]
			local dx, dz, dy = b[1] - a[1], b[2] - a[2], b[3] - a[3]
			local run = math.sqrt(dx * dx + dz * dz)
			local mx, mz, my = (a[1] + b[1]) / 2, (a[2] + b[2]) / 2, (a[3] + b[3]) / 2
			local bp = Blueprint.new(hash(mx, mz))
			local stone = Palette.rubble[2]
			local look = Structures.RAMPS[ramp.id]
			local pitch = math.deg(math.atan2(dy, run))
			local slant = math.sqrt(run * run + dy * dy)
			local over = 0 -- how far the run's own top reaches past its end
			if ramp.stairs then
				over = 1.25
				local foot = a[3] + Structures.STAIR_LIFT
				bp:beginKit("ramp:stairs", -run / 2, foot, 0, 1, "shell")
				local steps = math.max(2, math.floor(math.abs(dy) / 0.4 + 0.5))
				local tread = run / steps
				for k = 1, steps do
					local top = foot + dy * k / steps
					local x0 = -run / 2 + (k - 1) * tread
					local x1 = if k == steps then run / 2 + over else x0 + tread + 0.05
					bp:box(
						x1 - x0,
						top - a[3] + 1,
						ramp.w + 0.4,
						(x0 + x1) / 2,
						(top + a[3] - 1) / 2,
						0,
						o(Palette.ashlar[1], "shell", { q = true })
					)
				end
				-- the cheeks: 3.2 over the steps' slope, from the foot posts to the top ones
				local c0, c1 = Structures.STAIR_CHEEK[1], Structures.STAIR_CHEEK[2]
				for _, side in { -1, 1 } do
					local z, w = side * (c0 + c1) / 2, c1 - c0
					local low = foot + 3.2
					local x0, x1 = -run / 2 - 0.8, run / 2 + over
					bp:box(x1 - x0, 4.2, w, (x0 + x1) / 2, low - 2.1, z, o(RETAIN_STONE, "shell", { q = true }))
					bp:add("wedge", w, dy, run, 0, low + dy / 2, z, 0, 90, 0, o(RETAIN_STONE, "shell", { q = true }))
					bp:box(over, dy, w, run / 2 + over / 2, low + dy / 2, z, o(RETAIN_STONE, "shell", { q = true }))
					-- the fires' stands and flames, until the model is imported
					for _, end_ in { { -run / 2 + 0.1, foot }, { run / 2 + 0.3, foot + dy } } do
						bp:box(1.4, 1.8, 1.4, end_[1], end_[2] + 3.6, side * 6.9, o(RETAIN_STONE))
						bp:box(
							0.9,
							1,
							0.9,
							end_[1],
							end_[2] + POST_FLAME,
							side * 6.95,
							o(RAMP_FLAME, "detail", { jitter = 0 })
						)
					end
				end
				bp:endKit()
			elseif look then
				local s = look.scale
				local lift = Structures.RAMP_LIFT
				-- the height of the paving's top `t` studs up the run
				local function at(t: number): number
					return a[3] + dy * t / run + lift
				end
				local each = slant / look.paving
				for k = 1, look.paving do
					local t = (k - 0.5) * run / look.paving
					bp:beginKit("ramp:paving", t - run / 2, at(t), 0, s, "shell", each, nil, pitch)
					bp:push(t - run / 2, at(t), 0, 0, 0, pitch)
					bp:box(each, 0.8, ramp.w, 0, -0.4, 0, o(stone, "shell", { q = true }))
					bp:pop()
					bp:endKit()
				end
				bp:beginKit("ramp:sill", -run / 2, a[3] + lift - 0.05, 0, s, "shell")
				bp:box(1, 0.6, ramp.w, -run / 2 - 0.5, a[3] + lift - 0.35, 0, o(stone, "shell", { q = true }))
				bp:endKit()
				for _, side in { -1, 1 } do
					local pz, rz = side * (ramp.w / 2 + look.postOff), side * (ramp.w / 2 + look.railOff)
					for _, t in look.posts do
						bp:beginKit("ramp:post", t - run / 2, at(t), pz, 1, "shell")
						rampPost(bp, t - run / 2, at(t), pz)
						bp:endKit()
						-- the pier under the post, down into the ground beside the ramp
						bp:box(
							1.6,
							at(t) - 0.3 - (a[3] - 1),
							1.6,
							t - run / 2,
							(at(t) - 0.3 + a[3] - 1) / 2,
							pz,
							o(RETAIN_STONE, "shell", { q = true })
						)
					end
					local f = look.fill
					if f then
						bp:box(
							f[2] - f[1],
							f[5] - a[3] + 1,
							f[4] - f[3],
							(f[1] + f[2] - run) / 2,
							(f[5] + a[3] - 1) / 2,
							side * (ramp.w + f[3] + f[4]) / 2,
							o(RETAIN_STONE, "shell", { q = true })
						)
					end
					for _, t in look.rails do
						bp:beginKit(look.rail, t - run / 2, at(t), rz, 1, "shell")
						bp:push(t - run / 2, at(t), rz, 0, 0, pitch)
						bp:box(
							look.railLen / math.cos(math.rad(pitch)),
							3.4,
							1,
							0,
							1.25,
							0,
							o(RETAIN_STONE, "shell", { q = true })
						)
						bp:pop()
						bp:endKit()
						-- the sloping course that carries the balustrade, down past the stepped side walls' tops
						bp:push(t - run / 2, at(t), rz, 0, 0, pitch)
						bp:box(
							look.railLen / math.cos(math.rad(pitch)),
							2,
							1.3,
							0,
							-1.35,
							0,
							o(RETAIN_STONE, "shell", { q = true })
						)
						bp:pop()
					end
				end
			else
				bp:rbox(slant + 1, 0.8, ramp.w, 0, my - 0.3, 0, 0, 0, pitch, o(stone, "shell", { q = true }))
			end
			-- landing slab past the top of every segment (miasto R19: it lay half over the last steps, 1.6 over them)
			local reach = ramp.w / 2 - over
			bp:box(reach, 0.8, ramp.w, run / 2 + over + reach / 2, b[3] - 0.35, 0, o(stone, "shell", { q = true }))
			table.insert(out, {
				name = `Ramp_{ramp.id}`,
				bp = bp,
				at = { x = mx, y = 0, z = mz, rot = rotOf(dx / run, dz / run) },
				tag = "ramp",
			})
		end
	end
	return out
end

-- Stone or timber bridges over the river.
function Structures.bridges(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	local river = city.terrain.river
	for _, bridge in city.bridges do
		local bp = Blueprint.new(hash(bridge.x, bridge.z))
		local r = math.rad(bridge.rot)
		-- local Z runs along the bridge; ends at +-len/2
		local function endGround(s: number): number
			return ground(bridge.x + s * (bridge.len / 2) * math.sin(r), bridge.z + s * (bridge.len / 2) * math.cos(r))
		end
		local b = bridge
		local deck = math.max(endGround(-1), endGround(1), river.water + 1.5) + 0.2
		local y1, y2 = bridge.y1, bridge.y2
		local sloped = y1 ~= nil and y2 ~= nil and math.abs(y2 - y1) > 0.05
		if y1 and y2 then
			-- R06: the deck runs from bank to bank (y1 at the local -Z end, y2 at +Z), pitched about its middle
			deck = (y1 + y2) / 2 + 0.2
			if sloped then
				local rise = y2 - y1
				b = table.clone(bridge)
				b.len = math.sqrt(bridge.len ^ 2 + rise ^ 2)
				bp:push(0, deck, 0, -math.deg(math.atan2(rise, bridge.len)), 0, 0)
				bp:push(0, -deck, 0)
			end
		end
		if b.kind == "stone" then
			local stone = Palette.ashlar[2]
			bp:box(b.w, 1.4, b.len, 0, deck - 0.7, 0, o(stone, "shell", { q = true }))
			for _, s in { -1, 1 } do
				bp:box(1, 1.6, b.len, s * (b.w / 2 - 0.5), deck + 0.8, 0, o(stone, "shell", { q = true }))
				bp:box(1.4, 0.3, b.len + 0.2, s * (b.w / 2 - 0.5), deck + 1.75, 0, o(Palette.ashlar[1]))
				-- piers with cutwaters
				bp:box(b.w, deck - river.bed, 3, 0, (deck + river.bed) / 2 - 1.4, s * b.len / 5, o(stone, "shell"))
				bp:add(
					"wedge",
					b.w * 0.6,
					4,
					3,
					s * (b.w / 2 + 1.2),
					river.water + 1,
					s * b.len / 5,
					0,
					s * -90,
					0,
					o(stone)
				)
				-- lamp posts at the bridge ends
				bp:add(
					"cyl",
					6,
					0.5,
					0.5,
					s * (b.w / 2 - 0.5),
					deck + 4.5,
					s * (b.len / 2 - 1),
					0,
					0,
					90,
					o(Palette.metal[1])
				)
				bp:box(
					1,
					1.2,
					1,
					s * (b.w / 2 - 0.5),
					deck + 8,
					s * (b.len / 2 - 1),
					{ c = "#FFD08A", m = "Neon", lod = "detail", t = 0.15, tag = "lamp" }
				)
				bp:light(s * (b.w / 2 - 0.5), deck + 8, s * (b.len / 2 - 1), "#FFB860", 16, 0.8, "lamp")
			end
			-- arch faces (visual) between the piers
			for _, face in { -1, 1 } do
				bp:add(
					"wedge",
					1,
					2.5,
					b.len / 5,
					face * (b.w / 2 - 0.5),
					deck - 2.6,
					-b.len / 10,
					0,
					180,
					180,
					o(stone)
				)
				bp:add("wedge", 1, 2.5, b.len / 5, face * (b.w / 2 - 0.5), deck - 2.6, b.len / 10, 0, 0, 180, o(stone))
			end
		else
			local plank = Palette.greyPlanks[1]
			bp:box(b.w, 0.6, b.len, 0, deck - 0.3, 0, o(plank, "shell", { q = true }))
			local posts = math.floor(b.len / 6)
			for i = 0, posts do
				local z = -b.len / 2 + i * b.len / posts
				for _, s in { -1, 1 } do
					bp:add(
						"cyl",
						deck - river.bed + 3,
						0.8,
						0.8,
						s * (b.w / 2 - 0.3),
						(deck + river.bed + 3) / 2,
						z,
						0,
						0,
						90,
						o(Palette.timber[2], "shell")
					)
				end
			end
			for _, s in { -1, 1 } do
				bp:box(0.4, 0.4, b.len, s * (b.w / 2 - 0.3), deck + 2.6, 0, o(Palette.timber[2], "shell", { q = true }))
				bp:box(0.3, 0.3, b.len, s * (b.w / 2 - 0.3), deck + 1.4, 0, o(Palette.timber[2]))
			end
		end
		if sloped then
			bp:pop()
			bp:pop()
		end
		table.insert(
			out,
			{ name = `Bridge_{b.id}`, bp = bp, at = { x = b.x, y = 0, z = b.z, rot = b.rot }, tag = "bridge" }
		)
	end
	return out
end

-- The point of the nearest street centre line to (x, z) (the lamp's arm reaches over the street).
local function nearestStreet(city: any, x: number, z: number): (number?, number?)
	local best, bx, bz = math.huge, nil, nil
	for _, street in city.streets or {} do
		local pts = street.pts
		for i = 1, #pts - 1 do
			local ax, az, cx, cz = pts[i][1], pts[i][2], pts[i + 1][1], pts[i + 1][2]
			local d, t = segDist(ax, az, cx, cz, x, z)
			if d < best then
				best = d
				bx, bz = ax + (cx - ax) * t, az + (cz - az) * t
			end
		end
	end
	if bx and bz and best < 40 then
		return bx, bz
	end
	return nil, nil
end

-- Street lamps: iron post with an arm and a lantern (tag "lamp" + a light the client switches on at night).
-- Owner 2026-10-20: taller (9 -> 13 studs), the arm always over the nearest street (it pointed anywhere) and a wider,
-- brighter light so the streets are lit evenly at night.
local LAMP_HEIGHT = 13
local LAMP_RANGE = 30
local LAMP_BRIGHTNESS = 1.8
function Structures.lamps(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	local flames = Structures.rampFlames(city)
	for _, l in city.lamps do
		if l.kind == "rampLantern" then
			-- miasto R19: the light of a fire basket on a ramp's post (Structures.ramps draws the post and its flame)
			for _, p in flames do
				if (p.x - l.x) ^ 2 + (p.z - l.z) ^ 2 < 0.25 then
					local bp = Blueprint.new(hash(l.x, l.z))
					-- a speck in the flame, so the Build has a reach for the client's culling
					bp:box(0.2, 0.2, 0.2, 0, 0.6, 0, o(RAMP_FLAME, "detail", { t = 1, jitter = 0 }))
					bp:light(0, 0.6, 0, "#FFB860", LAMP_RANGE, LAMP_BRIGHTNESS, "lamp")
					table.insert(
						out,
						{ name = "Lamp", bp = bp, at = { x = p.x, y = p.y, z = p.z, rot = 0 }, tag = "lamp" }
					)
				end
			end
			continue
		end
		-- 2026-11-01: the post's base on the drawn ground (a level spot where it is uneven, Logic/LotPads)
		local y = KitSeat.seat(ground, l.x, l.z, KitSeat.LAMP)
		local bp = Blueprint.new(hash(l.x, l.z))
		local hgt = LAMP_HEIGHT
		-- W12: the post, the arm and the lantern are one asset kit slot (Data/Kit "prop:lamp": the painted street lamp);
		-- the light stays
		bp:beginKit("prop:lamp", 0, 0, 0, hgt / 9, "shell")
		-- 2026-12-25 (miasto R37): the model's glass is a lamp too (as beginProp's), dark by day; it burned day and night
		bp.kits[#bp.kits].fx = true
		bp:box(1.4, 0.7, 1.4, 0, 0.35, 0, o(Palette.slate[1], "shell"))
		bp:add("cyl", hgt, 0.5, 0.5, 0, hgt / 2, 0, 0, 0, 90, o(Palette.metal[1], "shell", { q = false }))
		bp:box(2.4, 0.28, 0.28, 1.1, hgt - 0.3, 0, o(Palette.metal[1]))
		bp:box(1, 1.4, 1, 2.1, hgt - 1.4, 0, { c = "#FFB35C", m = "Neon", lod = "detail", t = 0.15, tag = "lamp" })
		bp:box(1.3, 0.3, 1.3, 2.1, hgt - 0.6, 0, o(Palette.metal[1]))
		bp:endKit()
		bp:light(2.1, hgt - 1.4, 0, "#FFB860", LAMP_RANGE, LAMP_BRIGHTNESS, "lamp")
		local rot = bp.rng:float(0, 360)
		local sx, sz = nearestStreet(city, l.x, l.z)
		if l.rot ~= nil then
			-- W28: the placement (Logic/TownLamps) already turned the arm: over the road, a square or a gate's way in
			rot = l.rot
		elseif sx and sz and (sx - l.x) ^ 2 + (sz - l.z) ^ 2 > 0.25 then
			-- the arm is local +X: turned by `rot` degrees about Y it points (cos, -sin)
			rot = math.deg(math.atan2(-(sz - l.z), sx - l.x))
		end
		table.insert(out, { name = "Lamp", bp = bp, at = { x = l.x, y = y, z = l.z, rot = rot }, tag = "lamp" })
	end
	return out
end

return Structures
