--!strict
-- miasto R11 (2026-12-22, art/zespol/miasto/ogrody v5, owner "tylko w sensownych miejscach"): the gardens' greens
-- (Data/Town city `greens`, placed by docs/miasto/tools/extras.py GREENS): hedges along the yards' street edges,
-- pergolas, flowerbeds and apple trees behind the townhouses, vegetable beds and compost by the cottages. One Build per
-- green, each model one kit slot "prop:green<Kind>" (Data/Kit, 1:1, its sod plate on the ground) on the client's detail
-- level; a hedge is a row of `n` 8-stud modules along local X, each seated on its own ground. The generator's pieces
-- are only the solid bodies (a hedge, an apple tree's trunk): shell boxes that collide unseen under the model
-- (Kit.KEEP_PIECES "prop:green") and stand in while it is not imported; the low greens (beds, flowerbed, compost,
-- pergola) have none (nothing stands in for them). The gardens' own planting keeps off them (`clear`). Pure.

local Blueprint = require("./Blueprint")
local KitSeat = require("../KitSeat")
local Parts = require("./Parts")
local Structures = require("./Structures")

type Build = Structures.Build
type Ground = (x: number, z: number) -> number

local o = Parts.o

local Greens = {}

-- one hedge module's length and the radius of each green's sod plate (its base on the ground)
Greens.HEDGE = 8
Greens.R = table.freeze({
	hedge = 4,
	pergola = 4.8,
	flowerbed = 3.8,
	appletree = 4.3,
	beds = 5.6,
	compost = 3.9,
}) :: { [string]: number }

local HEDGE = { c = "#435B3E", m = "Grass" }
local TRUNK = { c = "#5A4535", m = "Wood" }

-- "appletree" -> "prop:greenAppletree"
function Greens.key(kind: string): string
	return "prop:green" .. string.upper(string.sub(kind, 1, 1)) .. string.sub(kind, 2)
end

-- The map points of a green's models: one for a single green, a hedge's modules along its local X.
function Greens.spots(g: any): { { number } }
	if g.kind ~= "hedge" then
		return { { g.x, g.z } }
	end
	local r = math.rad(g.rot)
	local c, s = math.cos(r), math.sin(r)
	local out: { { number } } = {}
	local n = g.n or 1
	for k = 0, n - 1 do
		local lx = Greens.HEDGE * (k - (n - 1) / 2)
		table.insert(out, { g.x + lx * c, g.z - lx * s, lx })
	end
	return out
end

function Greens.build(g: any, i: number, ground: Ground): Build
	local bp = Blueprint.new(14000 + i)
	local r = Greens.R[g.kind] or 4
	local key = Greens.key(g.kind)
	for _, spot in Greens.spots(g) do
		local y = KitSeat.seat(ground, spot[1], spot[2], r)
		local lx = spot[3] or 0
		bp:beginProp(key, lx, y, 0, 1, "detail")
		if g.kind == "hedge" then
			bp:box(Greens.HEDGE, 2.8, 2.4, lx, y + 1.4, 0, o(HEDGE, "shell", { q = true }))
		elseif g.kind == "appletree" then
			bp:box(1.2, 3.6, 1.2, lx, y + 1.8, 0, o(TRUNK, "shell", { q = true }))
		elseif g.kind == "pergola" then
			-- the lantern under the beams (Neon only: the model's glows at night)
			bp:box(
				0.4,
				0.5,
				0.4,
				0,
				y + 4.7,
				-2.3,
				{ c = "#FFD08A", m = "Neon", lod = "detail", t = 0.2, tag = "lamp" }
			)
			bp:light(0, y + 4.7, -2.3, "#FFBA6E", 14, 0.8, "lamp")
		end
		bp:endKit()
	end
	return { name = `Green_{g.id}`, bp = bp, at = { x = g.x, y = 0, z = g.z, rot = g.rot }, tag = "green" }
end

-- 2026-12-23: the clipped hedge of the formal garden `id` (GardenKit.hedge): `modules` { ax, az, bx, bz } in map space,
-- each the hedge's model stretched to its length and laid along its ground's slope, so a row has no break at a step.
Greens.HEDGE_TILT = 30
function Greens.hedgeRow(id: string, modules: { { number } }, ground: Ground): Build
	local bp = Blueprint.new(14900 + #modules)
	local x0, z0 = modules[1][1], modules[1][2]
	for i, m in modules do
		local dx, dz = m[3] - m[1], m[4] - m[2]
		local flat = math.sqrt(dx * dx + dz * dz)
		local ya, yb = KitSeat.drawn(ground, m[1], m[2]), KitSeat.drawn(ground, m[3], m[4])
		local mx, mz = (m[1] + m[3]) / 2, (m[2] + m[4]) / 2
		local y = math.min((ya + yb) / 2, KitSeat.drawn(ground, mx, mz) + 0.2)
		local len = math.sqrt(flat * flat + (yb - ya) ^ 2)
		local tilt = math.deg(math.atan2(yb - ya, flat))
		if math.abs(tilt) > Greens.HEDGE_TILT then
			continue -- a bank: no hedge stands on it
		end
		bp:push(mx - x0, y - 0.03 * (i % 2), mz - z0, 0, math.deg(math.atan2(-dz, dx)), 0)
		bp:beginProp(Greens.key("hedge"), 0, 0, 0, 1, "detail", len)
		bp.kits[#bp.kits].tilt = tilt
		bp:push(0, 0, 0, 0, 0, tilt)
		bp:box(len, 2.8, 1.8, 0, 1.4, 0, o(HEDGE, "shell", { q = true }))
		bp:pop()
		bp:endKit()
		bp:pop()
	end
	return { name = `GardenHedge_{id}`, bp = bp, at = { x = x0, y = 0, z = z0, rot = 0 }, tag = "green" }
end

function Greens.all(city: any, ground: Ground): { Build }
	local out: { Build } = {}
	for i, g in city.greens or {} do
		table.insert(out, Greens.build(g, i, ground))
	end
	return out
end

return Greens
