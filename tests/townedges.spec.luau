--!strict
-- miasto R30: the clumps along the paving's edges (Data/Town/edges, Logic/TownEdges, Logic/TownGen/Edges).

local Kit = require("../src/shared/Data/Kit")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")
local TownEdges = require("../src/shared/Logic/TownEdges")
local edges = require("../src/shared/Data/Town/edges")

T.describe("Paving edges (miasto R30)", function()
	T.it("is what the plan gives (lune run tools/town_edges.luau)", function()
		T.expect(edges).toEqual(TownEdges.place(Town.city))
	end)

	T.it("has a moderate number of clumps, each kind a slot on the near level, no two flowering in a row", function()
		local count = 0
		for _, run in edges do
			local last = ""
			for _, c in run do
				count += 1
				local key = "prop:edgeTuft" .. c.kind
				T.expect(Kit.slots[key] ~= nil and Kit.NEAR[key] == true).toBe(true)
				T.expect(last == "B" and c.kind == "B").toBe(false)
				last = c.kind
			end
		end
		T.expect(count >= 150 and count <= 400).toBe(true)
	end)
end)
