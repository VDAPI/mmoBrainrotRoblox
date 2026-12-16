--!strict
-- Writes docs/miasto/tools/models_geo.json for the city plan generator (docs/miasto/tools/plan.py): the boxes, cores,
-- arrival and sign points, NPC points and ground grids of the whole Blender buildings (Data/Town/Models/*).
-- Run from the repository root after a model's geometry changes: `lune run tools/town_geo_dump.luau`.

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local out = {}
for _, name in fs.readDir("src/shared/Data/Town/Models") do
	local id = string.gsub(name, "%.luau$", "")
	local geo = (require :: any)(`../src/shared/Data/Town/Models/{id}`)
	out[id] = {
		box = geo.box,
		core = geo.core,
		arrive = geo.arrive,
		sign = geo.sign,
		npcs = geo.npcs,
		grid = geo.grid,
	}
end
fs.writeFile("docs/miasto/tools/models_geo.json", serde.encode("json", out, false))
print("wrote docs/miasto/tools/models_geo.json")
