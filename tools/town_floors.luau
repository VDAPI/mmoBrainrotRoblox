--!strict
-- 2026-12-25 (owner fell into the Cathedral's terrace): the first half of tools/kit/town_floors.py. Writes, for every
-- Blender model of the city (Data/Town/models, the bridges), its collision without the floors that tool added and the
-- town's ground on a 1-stud grid round it, in the model's own units. Run by the Python tool, not by hand.
-- Usage: lune run tools/town_floors.luau <out.json>

local fs = require("@lune/fs")
local process = require("@lune/process")
local serde = require("@lune/serde")

local ModelFrame = require("../src/shared/Logic/ModelFrame")
local Town = require("../src/shared/Data/Town")
local TownTerrain = require("../src/shared/Logic/TownTerrain")

local MARGIN = 4
local out = {}
local function add(id: string, geo: any, place: ModelFrame.Place, arrive: { number })
	local box = geo.box
	local x0, y0 = math.floor(box.min[1]) - MARGIN, math.floor(box.min[2]) - MARGIN
	local x1, y1 = math.ceil(box.max[1]) + MARGIN, math.ceil(box.max[2]) + MARGIN
	local ground = {}
	for j = y0, y1 do
		for i = x0, x1 do
			local x, z = ModelFrame.point(place, i, j)
			table.insert(ground, TownTerrain.heightAt(x, z) - place.y)
		end
	end
	local collide = {}
	for _, c in geo.collide do
		if not c.floor then
			table.insert(collide, c)
		end
	end
	table.insert(out, {
		id = id,
		model = geo.model,
		x0 = x0,
		y0 = y0,
		x1 = x1,
		y1 = y1,
		ground = ground,
		collide = collide,
		arrive = arrive,
		hide = geo.hide or {},
	})
end
for _, model in Town.models do
	add(model.id, model.geo, model, model.geo.arrive)
end
for _, bridge in Town.city.bridges do
	local data: any = Town.bridgeModels[bridge.id]
	if data then
		add(bridge.id, data, ModelFrame.bridge(bridge), { data.box.min[1] - 2, 0 })
	end
end
fs.writeFile(process.args[1], serde.encode("json", out))
