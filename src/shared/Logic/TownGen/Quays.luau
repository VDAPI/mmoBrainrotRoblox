--!strict
-- miasto R11 (2026-12-22, art/zespol/miasto/nabrzeze v7, owner 100/100): the quay sets along the river (Data/Town city
-- `quays`, placed by docs/miasto/tools/plan.py QUAYS): one Build per set, its origin on the water's edge at the water
-- level, local -Z to the water; each part one kit slot "prop:quay<Part>" (Data/Kit, 1:1, the model's front to the
-- water) on the client's detail level. The generator's shell pieces are the stand-in while the model is not imported
-- and its collision after (Kit.KEEP_PIECES "prop:quay"): the pier's deck, rail and abutment with a ramp up to the bank,
-- the stairs' ramp over the step noses, landings and cheeks (down to the river bed), the barge's hull, the crane's
-- foot and post, the bollards. The pier and the barge float on the water, the stairs stand bank - 4 over it (their top
-- step on the bank), the crane and the bollards on the bank (its height 4 studs inland). Pure.

local Blueprint = require("./Blueprint")
local Parts = require("./Parts")
local Structures = require("./Structures")

type Build = Structures.Build
type Ground = (x: number, z: number) -> number

local o = Parts.o

local Quays = {}

-- how far inland the bank's height is read (past the edge's fall to the water, Logic/TownTerrain river.bank)
Quays.INLAND = 4
-- the stairs' top step over their pivot (the water level when the bank stands 4 over the water)
Quays.STAIRS_TOP = 4
-- the river bed the stand-ins reach down to
Quays.BED = -6

local STONE = { c = "#6E6D69", m = "Slate" }
local DECK = { c = "#867D70", m = "WoodPlanks" }
local DARK = { c = "#33261C", m = "Wood" }
local HULL = { c = "#76593F", m = "WoodPlanks" }
local POST = { c = "#6E5238", m = "Wood" }
local BOLLARD = { c = "#5A4838", m = "Wood" }
local LAMP_LIGHT = "#FFBA6E"

-- "pier" -> "prop:quayPier"
function Quays.key(kind: string): string
	return "prop:quay" .. string.upper(string.sub(kind, 1, 1)) .. string.sub(kind, 2)
end

-- The map point of the set's local (lx, lz).
function Quays.point(q: any, lx: number, lz: number): (number, number)
	local r = math.rad(q.rot)
	local c, s = math.cos(r), math.sin(r)
	return q.x + lx * c + lz * s, q.z - lx * s + lz * c
end

-- The bank's height behind a part (map y).
function Quays.bank(q: any, p: any, ground: Ground): number
	local x, z = Quays.point(q, p.x, math.max(p.z, 0) + Quays.INLAND)
	return ground(x, z)
end

-- The part's pivot height (map y): the water level, or the bank's for the land parts, the stairs' bank - 4.
function Quays.pivot(q: any, p: any, ground: Ground, water: number): number
	if p.kind == "crane" or p.kind == "bollards" then
		return Quays.bank(q, p, ground)
	elseif p.kind == "stairs" then
		-- the stairs' top step on the bank (their pivot z -5.5, the top step 7 back from it)
		local x, z = Quays.point(q, p.x, p.z + 7 + Quays.INLAND)
		return math.clamp(ground(x, z) - Quays.STAIRS_TOP, water - 0.5, water + 1.5)
	end
	return water
end

function Quays.build(q: any, i: number, ground: Ground, water: number): Build
	local bp = Blueprint.new(12000 + i)
	for _, p in q.parts do
		local y = Quays.pivot(q, p, ground, water)
		bp:push(p.x, y, p.z, 0, p.rot, 0)
		-- a box of the model in its Blender units (x, y off the pivot, z up): the template's half turn puts Blender
		-- (x, y) on the slot's (-x, y)
		local function m(x0: number, x1: number, y0: number, y1: number, z0: number, z1: number, opts: any)
			bp:box(x1 - x0, z1 - z0, y1 - y0, -(x0 + x1) / 2, (z0 + z1) / 2, (y0 + y1) / 2, opts)
		end
		-- a ramp from (y0, zLow) up to (y1, zHigh) along Blender y (the slot's z), solid down to `base`
		local function ramp(x0: number, x1: number, y0: number, y1: number, zLow: number, zHigh: number, base: number)
			local turn = if y1 > y0 then 0 else 180
			bp:add(
				"wedge",
				x1 - x0,
				zHigh - zLow,
				math.abs(y1 - y0),
				-(x0 + x1) / 2,
				(zLow + zHigh) / 2,
				(y0 + y1) / 2,
				0,
				turn,
				0,
				o(STONE, "shell", { q = true })
			)
			if zLow - base > 0.05 then
				m(x0, x1, math.min(y0, y1), math.max(y0, y1), base, zLow, o(STONE, "shell", { q = true }))
			end
		end
		local function lamp(x: number, h: number, z: number)
			-- a lantern of the model (Roblox axes off its pivot; the half turn: (-x, h, -z))
			bp:box(0.5, 0.7, 0.5, -x, h, -z, { c = "#FFD08A", m = "Neon", lod = "detail", t = 0.2, tag = "lamp" })
			bp:light(-x, h, -z, LAMP_LIGHT, 16, 0.9, "lamp")
		end
		bp:beginProp(Quays.key(p.kind), 0, 0, 0, 1, "detail")
		local bed = Quays.BED - y
		if p.kind == "pier" then
			m(-4, 4.4, -8, 8, 1, 1.5, o(DECK, "shell", { q = true }))
			m(-4.3, -3.95, -7.9, 7.9, 1.5, 4.1, o(DARK, "shell", { q = true }))
			m(-3.15, 3.15, 8.35, 10.9, bed, 2.15, o(STONE, "shell", { q = true }))
			-- the gangway onto the abutment and the step up to the bank behind it
			ramp(-2.6, 2.6, 7.2, 8.35, 1.5, 2.15, 1)
			local bank = Quays.bank(q, p, ground) - y
			if bank > 2.4 then
				ramp(-3.15, 3.15, 9.2, 10.9, 2.15, bank, 2.15)
			end
			lamp(4.29, 6.54, 7.38)
		elseif p.kind == "stairs" then
			-- the top step, the flight over the step noses, the landing at the water, the wet step, the cheeks
			m(-4, 4, 5.5, 7, bed, 4, o(STONE, "shell", { q = true }))
			ramp(-4, 4, -2, 5.5, 1, 4, bed)
			m(-4, 4, -5.5, -2, bed, 0.4, o(STONE, "shell", { q = true }))
			m(-4, 4, -6.7, -5.5, bed, -0.35, o(STONE, "shell", { q = true }))
			for _, sx in { -1, 1 } do
				local a, b = sx * 4, sx * 4.8
				m(math.min(a, b), math.max(a, b), -6.8, 7.2, bed, 4.6, o(STONE, "shell", { q = true }))
			end
			lamp(4.4, 6.46, -6.4)
		elseif p.kind == "barge" then
			m(-1.95, 1.95, -6, 6, -0.45, 0.9, o(HULL, "shell", { q = true }))
			lamp(-1, 2.09, 4.75)
		elseif p.kind == "crane" then
			m(-1.2, 1.2, -1.2, 1.2, -0.5, 0.75, o(STONE, "shell", { q = true }))
			m(-0.6, 0.6, -0.6, 0.6, 0.75, 10.7, o(POST, "shell", { q = true }))
			-- the jib (40 degrees up over the water, no collision)
			bp:add("box", 0.72, 0.72, 9.6, 0, 6 + 3.08, -0.15 - 3.68, 40, 0, 0, o(POST, "shell", { col = false }))
			lamp(-1.45, 2.36, -2.15)
		elseif p.kind == "bollards" then
			for _, bx in { -3.6, 0, 3.6 } do
				m(bx - 0.6, bx + 0.6, -0.6, 0.6, -0.2, 1.5, o(BOLLARD, "shell", { q = true }))
			end
		end
		bp:endKit()
		bp:pop()
	end
	return { name = `Quay_{q.id}`, bp = bp, at = { x = q.x, y = 0, z = q.z, rot = q.rot }, tag = "quay" }
end

function Quays.all(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	local water = city.terrain.river.water
	for i, q in city.quays or {} do
		table.insert(out, Quays.build(q, i, ground, water))
	end
	return out
end

return Quays
