--!strict
-- miasto R23 (2026-12-23, art/zespol/miasto/kwiaty-glazy v3): reeds and water lilies along the city's low banks (Data/Town/
-- shore): one Build per group, its origin on the water, a kit slot per clump on the client's level of the small props
-- (Data/Kit.NEAR). No pieces: nothing stands there until the models are imported, nothing ever collides. Pure.

local Blueprint = require("./Blueprint")
local Structures = require("./Structures")
local Town = require("../../Data/Town")
local shore = require("../../Data/Town/shore")

type Build = Structures.Build
type Ground = (x: number, z: number) -> number

local Shore = {}

-- the lily pads float a little over the water's level, so its waves do not cover them
Shore.FLOAT = 0.07

function Shore.all(_city: any, _ground: Ground): { Build }
	local water: number = (Town.city :: any).terrain.river.water
	local out: { Build } = {}
	for i, group in shore do
		local bp = Blueprint.new(12500 + i)
		local ox, oz = group.reeds[1][1], group.reeds[1][2]
		local function stand(key: string, c: shore.Clump, y: number)
			bp:push(c[1] - ox, y, c[2] - oz, 0, c[4], 0)
			bp:beginProp(key, 0, 0, 0, c[3], "detail")
			bp:endKit()
			bp:pop()
		end
		for _, c in group.reeds do
			stand("prop:reeds", c, 0)
		end
		for _, c in group.lilies do
			stand("prop:lilies", c, Shore.FLOAT)
		end
		table.insert(out, { name = `Shore_{i}`, bp = bp, at = { x = ox, y = water, z = oz, rot = 0 }, tag = "shore" })
	end
	return out
end

return Shore
