--!strict
-- miasto R30 (2026-12-24, art/zespol/miasto/zielen-miejska v1): the clumps of grass and loose stones along the paving's
-- edges (Data/Town/edges, placed by Logic/TownEdges): a Build per few clumps, a kit slot each on the client's near level
-- (Data/Kit.NEAR). No pieces: nothing stands there until the models are imported, nothing ever collides. Pure.

local Blueprint = require("./Blueprint")
local Structures = require("./Structures")
local edges = require("../../Data/Town/edges")

type Build = Structures.Build
type Ground = (x: number, z: number) -> number

local Edges = {}

Edges.GROUP = 5 -- clumps in one Build
Edges.SCALE = { A = 1.5, B = 1.4, C = 1.55 } :: { [string]: number }

function Edges.all(_city: any, ground: Ground): { Build }
	local out: { Build } = {}
	for i, run in edges do
		for from = 1, #run, Edges.GROUP do
			local first = run[from]
			local y0 = ground(first.x, first.z)
			local bp = Blueprint.new(12700 + i)
			for k = from, math.min(from + Edges.GROUP - 1, #run) do
				local c = run[k]
				bp:push(c.x - first.x, ground(c.x, c.z) - y0, c.z - first.z, 0, c.rot, 0)
				local size = 0.8 + (c.rot % 8) * 0.06 -- R40: no two alike in a row (0.8-1.22)
				bp:beginProp("prop:edgeTuft" .. c.kind, 0, 0, 0, Edges.SCALE[c.kind] * size, "detail")
				bp:endKit()
				bp:pop()
			end
			table.insert(out, {
				name = `Edge_{i}_{from}`,
				bp = bp,
				at = { x = first.x, y = y0, z = first.z, rot = 0 },
				tag = "edge",
			})
		end
	end
	return out
end

return Edges
