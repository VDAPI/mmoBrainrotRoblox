--!strict
-- miasto R37 (2026-12-25, art/zespol/miasto/rynek-podloga v2): the stone drawing in the Rynek's floor: a ring of slabs
-- with four hourglasses round the Founder's Monument, the kerbs of the two ways over the square and the plate where they
-- cross. One model for the whole square (three meshes), built around the things that stand there (build.py THINGS); its
-- slabs rise 0.15 over the cobbles and collide with nothing (Data/Kit.KEEP_PIECES "prop:floor"). Pure.

local Blueprint = require("./Blueprint")
local Structures = require("./Structures")

type Build = Structures.Build

local Floor = {}

-- the middle of the model's box on the map (build.py prints it) and how deep its slabs reach under the paving
Floor.SPOT = table.freeze({ x = 182, z = 50.475 })
Floor.DEEP = 0.4
-- a point of the square's level paving, beside the Monument
Floor.LEVEL = table.freeze({ x = 204, z = 40 })

function Floor.all(_city: any, ground: (x: number, z: number) -> number): { Build }
	local bp = Blueprint.new(37001)
	bp:beginKit("prop:floorRynek", 0, 0, 0, 1, "shell")
	bp:endKit()
	return {
		{
			name = "RynekFloor",
			bp = bp,
			at = { x = Floor.SPOT.x, y = ground(Floor.LEVEL.x, Floor.LEVEL.z) - Floor.DEEP, z = Floor.SPOT.z, rot = 0 },
			tag = "floor",
		},
	}
end

return Floor
