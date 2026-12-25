--!strict
-- miasto R37 (2026-12-25, the critic on the game's frames: bare grass either side of the Cathedral's stairs): a formal
-- garden on the two banks between the terrace's wall and the square, mirrored about the stairs: a clipped hedge along
-- the foot and one half way up, the bushes of the castle gardens between them, a pair at the stairs' foot. The castle
-- gardens' models (Logic/TownGen/Parterre, Greens), set by hand. Pure.

local Blueprint = require("./Blueprint")
local Greens = require("./Greens")
local KitSeat = require("../KitSeat")
local Parterre = require("./Parterre")
local Structures = require("./Structures")

type Build = Structures.Build
type Ground = (x: number, z: number) -> number

local CathedralGarden = {}

-- the stairs' axis; everything below is given by its distance from it
CathedralGarden.AXIS = -128
-- { from, to, z } of a hedge
CathedralGarden.HEDGES = table.freeze({ { 17, 35, 34.5 }, { 19, 35, 20 } })
-- `d` from the axis, `s` the model's scale
CathedralGarden.BUSHES = table.freeze({
	{ kind = "topiaryDouble", d = 16.5, z = 37.3, s = 1.25 },
	{ kind = "topiaryCone", d = 21, z = 28.5, s = 1.1 },
	{ kind = "topiaryCone", d = 27, z = 28.5, s = 1.1 },
	{ kind = "topiaryCone", d = 33, z = 28.5, s = 1.1 },
	-- over the upper hedge: seen from the square before it
	{ kind = "topiaryDouble", d = 17, z = 19.5, s = 0.9 },
	{ kind = "topiaryCone", d = 23, z = 16.6, s = 0.9 },
	{ kind = "topiaryCone", d = 29, z = 16.6, s = 0.9 },
	{ kind = "topiaryCone", d = 34.5, z = 16.6, s = 0.9 },
})
-- { from, to, z, step } of a bed of flowers, before the bushes
CathedralGarden.FLOWERS = table.freeze({ { 19, 35, 31.6, 1.5 } })

local FLOWER: Blueprint.Options = { c = "#6E8A3E", m = "LeafyGrass", lod = "detail", col = false }
local MODULE = 8 -- a hedge's model

function CathedralGarden.all(_city: any, ground: Ground): { Build }
	local out: { Build } = {}
	-- on the steep upper bank a planter's low edge would hang over the slope: let into the ground
	local function dug(x: number, z: number): number
		return ground(x, z) - (if z < 24 then 0.4 else 0)
	end
	for _, side in { -1, 1 } do
		local name = if side < 0 then "West" else "East"
		for i, h in CathedralGarden.HEDGES do
			local n = math.max(1, math.round((h[2] - h[1]) / MODULE))
			local modules: { { number } } = {}
			for k = 0, n - 1 do
				local a, b = h[1] + (h[2] - h[1]) * k / n, h[1] + (h[2] - h[1]) * (k + 1) / n
				table.insert(modules, { CathedralGarden.AXIS + side * a, h[3], CathedralGarden.AXIS + side * b, h[3] })
			end
			table.insert(out, Greens.hedgeRow(`cathedral{name}{i}`, modules, ground))
		end
		for i, b in CathedralGarden.BUSHES do
			local f = {
				id = `cathedral{name}{i}`,
				kind = b.kind,
				x = CathedralGarden.AXIS + side * b.d,
				z = b.z,
				rot = 180,
				s = b.s,
			}
			table.insert(out, Parterre.build(f, if side < 0 then 800 + i else 850 + i, dug))
		end
		local bp = Blueprint.new(if side < 0 then 16881 else 16882)
		for _, row in CathedralGarden.FLOWERS do
			for d = row[1], row[2], row[4] do
				local x, z = CathedralGarden.AXIS + side * d, row[3]
				local y = KitSeat.drawn(ground, x, z)
				bp:beginKit("under:wildflowers", x - CathedralGarden.AXIS, y, z, 1.2, "detail")
				bp:add("ball", 2, 1.1, 2, x - CathedralGarden.AXIS, y + 0.45, z, 0, 0, 0, FLOWER)
				bp:endKit()
			end
		end
		table.insert(out, {
			name = `CathedralFlowers{name}`,
			bp = bp,
			at = { x = CathedralGarden.AXIS, y = 0, z = 0, rot = 0 },
			tag = "green",
		})
	end
	return out
end

return CathedralGarden
