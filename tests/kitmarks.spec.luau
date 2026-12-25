--!strict
-- 2026-12-25 (owner: the Royal Ramp's paving 3.5 times too large, through the houses): the kit models keep the size the
-- data means although their sorted import has lost the marker cube (Logic/KitMark, Data/KitMarks): every GLB still in a
-- do_importu folder whose cube reaches past its meshes stands in the table, and the ramps' pieces come out as wide as
-- their ramp.

local fs = require("@lune/fs")
local serde = require("@lune/serde")

local Kit = require("../src/shared/Data/Kit")
local KitMark = require("../src/shared/Logic/KitMark")
local KitMarks = require("../src/shared/Data/KitMarks")
local T = require("./Test")
local Town = require("../src/shared/Data/Town")

local FOLDERS = { "art/zespol/miasto/do_importu", "art/zespol/swiat/do_importu", "art/zespol/jaskinie/do_importu" }
local LEAST = 0.02 -- studs past the model that count (tools/kit/model_marks.py)
-- the meshes of two sorted imports as Studio reads them (2026-12-25, save 843): width, height, length
local PAVING = { 18, 0.4, 11 }
local SILL = { 20.8, 0.91, 2.47 }

-- The boxes of a GLB's own meshes and of its marker; nil where a node is turned or nested (the Python tool reads those).
local function boxes(path: string): (string?, any, any)
	local data = fs.readFile(path)
	local doc: any = serde.decode("json", string.sub(data, 21, 20 + (string.unpack("<I4", data, 13))))
	local own = { { math.huge, math.huge, math.huge }, { -math.huge, -math.huge, -math.huge } }
	local marker, name
	for _, node in doc.nodes do
		if node.mesh == nil then
			continue
		end
		if node.rotation or node.matrix then
			return nil, nil, nil
		end
		local at, scale = node.translation or { 0, 0, 0 }, node.scale or { 1, 1, 1 }
		local isMarker = string.find(node.name, "__ref", 1, true)
		local box = if isMarker
			then { { math.huge, math.huge, math.huge }, { -math.huge, -math.huge, -math.huge } }
			else own
		for _, p in doc.meshes[node.mesh + 1].primitives do
			local a = doc.accessors[p.attributes.POSITION + 1]
			for i = 1, 3 do
				box[1][i] = math.min(box[1][i], a.min[i] * scale[i] + at[i])
				box[2][i] = math.max(box[2][i], a.max[i] * scale[i] + at[i])
			end
		end
		if isMarker then
			marker, name = box, string.sub(node.name, 1, isMarker - 1)
		end
	end
	return name, own, marker
end

T.describe("Kit marker cubes (2026-12-25)", function()
	T.it("has every GLB whose cube reaches past its meshes in Data/KitMarks", function()
		local bad, read = {}, 0
		for _, folder in FOLDERS do
			if not fs.isDir(folder) then
				continue
			end
			for _, file in fs.readDir(folder) do
				if string.sub(file, -4) ~= ".glb" then
					continue
				end
				local name, own, marker = boxes(`{folder}/{file}`)
				if not name or not marker or own[1][1] == math.huge then
					continue
				end
				read += 1
				local past = 0
				for i = 1, 3 do
					past = math.max(past, own[1][i] - marker[1][i], marker[2][i] - own[2][i])
				end
				if (past > LEAST) ~= (KitMarks[name] ~= nil) then
					table.insert(bad, `{file}: the cube reaches {past} past it`)
				end
			end
		end
		T.expect(bad).toEqual({})
		T.expect(read > 0).toBe(true)
	end)

	T.it("gives the ramps' paving and sill the height the kit data names", function()
		for model, size in { city_ramppaving_01 = PAVING, city_rampsill_01 = SILL } do
			local full = KitMark.box(size, KitMark.of(model) :: { number })
			local slot: any = Kit.slots[if model == "city_ramppaving_01" then "ramp:paving" else "ramp:sill"]
			T.expect(math.abs(full[2] - slot.size) < 0.03).toBe(true)
		end
	end)

	T.it("lays paving no wider than the widest ramp", function()
		local widest = 0
		for _, ramp in Town.city.terrain.ramps do
			widest = math.max(widest, ramp.w)
		end
		T.expect(PAVING[1]).toBe(widest)
	end)

	T.it("leaves a cube inside the model without a say", function()
		local full, shift = KitMark.box({ 10, 10, 10 }, { 0, -4.5, 0 })
		T.expect(full).toEqual({ 10, 10, 10 })
		T.expect(shift).toEqual({ 0, 0, 0 })
	end)
end)
