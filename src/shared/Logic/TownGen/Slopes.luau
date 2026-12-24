--!strict
-- miasto R31 (2026-12-24): the boulders and bushes on the city's steep slopes (Data/Town/slopes, placed by
-- Logic/TownSlopes): kit slots of the pond's boulder without reeds, the Meadows' small stones by it, and the city's
-- bushes. A boulder is solid (Data/Kit.KEEP_PIECES "prop:boulder"), a bush is not. Pure.

local Blueprint = require("./Blueprint")
local Parts = require("./Parts")
local Structures = require("./Structures")
local slopes = require("../../Data/Town/slopes")

type Build = Structures.Build

local Slopes = {}

Slopes.ROOM = 12 -- a bush of the city's own models (Data/Kit `town`), in the open

function Slopes.all(_city: any, ground: (x: number, z: number) -> number): { Build }
	local out: { Build } = {}
	for i, item in slopes do
		local bp = Blueprint.new(17000 + i)
		local s = item.s
		if item.kind == "boulder" then
			bp:beginProp("prop:boulderA", 0, 0, 0, s, "detail")
			bp:box(
				4.6 * s,
				6 * s,
				3.8 * s,
				0,
				-0.6 * s,
				0,
				Parts.o({ c = "#6A6560", m = "Slate" }, "shell", { q = true })
			)
			bp:endKit()
			local r = math.rad(item.rot)
			local dx, dz = 4.2 * s, 1.6 * s
			local x, z = item.x + dx * math.cos(r) + dz * math.sin(r), item.z - dx * math.sin(r) + dz * math.cos(r)
			bp:beginKit("rock", dx, ground(x, z) - item.y - 0.3, dz, 2.6 * s, "detail")
			bp:endKit()
		else
			bp:beginKit("under:bush", 0, 0, 0, s, "detail")
			bp:endKit()
			bp.kits[#bp.kits].room = Slopes.ROOM
		end
		table.insert(out, {
			name = `Slope_{i}`,
			bp = bp,
			at = { x = item.x, y = item.y, z = item.z, rot = item.rot },
			tag = "slope",
		})
	end
	return out
end

return Slopes
