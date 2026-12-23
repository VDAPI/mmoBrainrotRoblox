--!strict
-- miasto R22 (2026-12-23, art/zespol/miasto/ogrody-zamkowe v3): the models of the formal gardens (two clipped bushes in
-- their planters, a sundial, a bronze stag), the vineyards (a trellis row) and the herb gardens (a stone bed). Placed
-- by Logic/TownGen/Gardens only where the whole model fits (GardenKit). One Build per thing, its model one kit slot
-- "prop:green<Kind>" (Data/Kit, 1:1, front local -Z) on the client's detail level. The shell pieces are the plain bodies
-- that collide unseen under the model (Kit.KEEP_PIECES "prop:green") and, with the loose leaves, stand in until the
-- import. Pure.

local Blueprint = require("./Blueprint")
local KitSeat = require("../KitSeat")
local Parts = require("./Parts")
local Structures = require("./Structures")

type Build = Structures.Build
type Ground = (x: number, z: number) -> number

local o = Parts.o

local Parterre = {}

-- the models' footprints { x0, x1, z0, z1 } in the slot's frame (the art turned half round)
Parterre.KINDS = table.freeze({
	topiaryDouble = { -1.12, 1.12, -1.12, 1.12 },
	topiaryCone = { -1.12, 1.12, -1.12, 1.12 },
	sundial = { -1.41, 1.41, -1.41, 1.41 },
	stag = { -1.82, 1.82, -1.06, 1.06 },
	herbbed = { -2.55, 2.55, -1.55, 1.55 },
}) :: { [string]: { number } }

-- a vineyard's row: a module's length, how far it stretches, half its depth, the shortest row worth it
Parterre.VINE = 6
Parterre.VINE_MOST = 1.15
Parterre.VINE_LEAST = 4.5
Parterre.VINE_HALF = 0.84
Parterre.VINE_TILT = 25

local STONE = { c = "#86827A", m = "Slate" }
local LEAF = { c = "#4A633F", m = "Grass" }
local VINE = { c = "#4F6B35", m = "LeafyGrass" }
local BRONZE = { c = "#54705F", m = "Metal" }

-- "vinerow" -> "prop:greenVinerow"
function Parterre.key(kind: string): string
	return "prop:green" .. string.upper(string.sub(kind, 1, 1)) .. string.sub(kind, 2)
end

-- `f`: { id, kind, x, z, rot, s? } on the map, `s` the model's scale
function Parterre.build(f: any, i: number, ground: Ground): Build
	local bp = Blueprint.new(16000 + i)
	local box = Parterre.KINDS[f.kind]
	local s: number = f.s or 1
	local y = KitSeat.seat(ground, f.x, f.z, math.max(box[2], box[4]) * s)
	bp:beginProp(Parterre.key(f.kind), 0, y, 0, s, "detail")
	local function solid(sx: number, sy: number, sz: number, at: number, look: any)
		bp:box(sx * s, sy * s, sz * s, 0, y + (at + sy / 2) * s, 0, o(look, "shell", { q = true }))
	end
	local function leaves(d: number, h: number, at: number)
		bp:add("ball", d, h, d, 0, y + at, 0, 0, 0, 0, o(LEAF, "detail", { col = false }))
	end
	if f.kind == "topiaryDouble" then
		solid(2.1, 1.3, 2.1, 0, STONE)
		leaves(1.9, 1.7, 2.6)
		leaves(1.3, 1.2, 3.95)
	elseif f.kind == "topiaryCone" then
		solid(2.1, 1.3, 2.1, 0, STONE)
		leaves(2, 1.8, 2.1)
		leaves(1.2, 1.9, 3.35)
	elseif f.kind == "sundial" then
		solid(2.4, 2.4, 2.4, 0, STONE)
	elseif f.kind == "stag" then
		solid(3.2, 1.45, 1.8, 0, STONE)
		solid(2.2, 2, 0.8, 1.45, BRONZE)
	else
		solid(5, 0.5, 3, 0, STONE)
		bp:box(4.4 * s, 0.7 * s, 2.4 * s, 0, y + 0.8 * s, 0, o(VINE, "detail", { col = false }))
	end
	bp:endKit()
	return { name = `Parterre_{f.id}`, bp = bp, at = { x = f.x, y = 0, z = f.z, rot = f.rot }, tag = "green" }
end

-- The modules { ax, az, bx, bz } of one straight vine row: side by side over its length, each at most VINE_MOST of the
-- model's (the row's ends draw in where it would be more), every other one laid the other way round so that the grapes
-- do not repeat.
function Parterre.vineModules(row: { number }): { { number } }
	local dx, dz = row[3] - row[1], row[4] - row[2]
	local len = math.sqrt(dx * dx + dz * dz)
	local out: { { number } } = {}
	if len < Parterre.VINE_LEAST then
		return out
	end
	local n = math.max(1, math.round(len / Parterre.VINE))
	local run = math.min(len / n, Parterre.VINE * Parterre.VINE_MOST)
	local from = (len - run * n) / 2
	for k = 0, n - 1 do
		local t, u = (from + run * k) / len, (from + run * (k + 1)) / len
		if k % 2 == 1 then
			t, u = u, t
		end
		table.insert(out, { row[1] + dx * t, row[2] + dz * t, row[1] + dx * u, row[2] + dz * u })
	end
	return out
end

-- The rows of the vineyard `id`: `modules` in map space, each laid along its ground's slope like the gardens' hedges
-- (Greens.hedgeRow).
function Parterre.vineRows(id: string, modules: { { number } }, ground: Ground): Build
	local bp = Blueprint.new(16900 + #modules)
	local x0, z0 = modules[1][1], modules[1][2]
	for _, m in modules do
		local dx, dz = m[3] - m[1], m[4] - m[2]
		local flat = math.sqrt(dx * dx + dz * dz)
		local ya, yb = KitSeat.drawn(ground, m[1], m[2]), KitSeat.drawn(ground, m[3], m[4])
		local tilt = math.deg(math.atan2(yb - ya, flat))
		if math.abs(tilt) > Parterre.VINE_TILT then
			continue -- a bank
		end
		local mx, mz = (m[1] + m[3]) / 2, (m[2] + m[4]) / 2
		local y = math.min((ya + yb) / 2, KitSeat.drawn(ground, mx, mz) + 0.2)
		local len = math.sqrt(flat * flat + (yb - ya) ^ 2)
		bp:push(mx - x0, y, mz - z0, 0, math.deg(math.atan2(-dz, dx)), 0)
		bp:beginProp(Parterre.key("vinerow"), 0, 0, 0, 1, "detail", len)
		bp.kits[#bp.kits].tilt = tilt
		bp:push(0, 0, 0, 0, 0, tilt)
		bp:box(len, 3, 0.8, 0, 1.5, 0, o(VINE, "shell", { q = true }))
		bp:pop()
		bp:endKit()
		bp:pop()
	end
	return { name = `Vines_{id}`, bp = bp, at = { x = x0, y = 0, z = z0, rot = 0 }, tag = "green" }
end

return Parterre
