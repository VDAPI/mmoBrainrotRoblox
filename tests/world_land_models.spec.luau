--!strict
-- 2026-12-23: world models on a land of a map (Data/WorldModels `land`, Data/Lands): the land's own generated Builds
-- go under them (World/LandWriter), never the namesakes of the map's square, and nothing generated stays inside them.

local Kit = require("../src/shared/Logic/WorldGen/Kit")
local LandGen = require("../src/shared/Logic/LandGen")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Lands = require("../src/shared/Data/Lands")
local Test = require("./Test")
local TerrainLayers = require("../src/shared/Logic/TerrainLayers")
local WorldModels = require("../src/shared/Logic/WorldModels")
local WorldModelsData = require("../src/shared/Data/WorldModels")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function always(): boolean
	return true
end

describe("World models on a land", function()
	it("stand for the land's own Builds only: a namesake on the map's square is another model's", function()
		for _, land in Lands.list do
			local mine: { [string]: boolean } = {}
			for _, p in WorldModelsData.placements do
				if p.land == land.id then
					for _, name in p.replacesBuilds or {} do
						mine[name] = true
					end
				end
			end
			expect(WorldModels.replacedBuilds(land.map, always, land.id)).toEqual(mine)
			for _, p in WorldModelsData.placements do
				if p.map == land.map and p.land == nil then
					for _, name in p.replacesBuilds or {} do
						expect(WorldModels.replacedBuilds(land.map, always)[name]).toBe(true)
					end
				end
			end
		end
	end)

	it("name Builds the land's generator makes, and no other Build stands in their collision", function()
		for _, land in Lands.list do
			local entries = {}
			for _, entry in WorldModels.active(true) do
				if entry.placement.land == land.id and entry.placement.role == "landmark" then
					table.insert(entries, entry)
				end
			end
			if #entries == 0 then
				continue
			end
			local builds = assert(LandGen.get(land.id), land.id).builds
			local names: { [string]: boolean } = {}
			for _, b in builds do
				names[b.name] = true
			end
			local replaced = WorldModels.replacedBuilds(land.map, always, land.id)
			for name in replaced do
				expect({ name, names[name] == true }).toEqual({ name, true })
			end
			for _, b in builds do
				if replaced[b.name] then
					continue
				end
				for _, piece in b.bp.pieces do
					local x, _, z = Kit.worldOf(b :: any, piece.p[1], piece.p[2], piece.p[3])
					x, z = x + land.x, z + land.z
					for _, entry in entries do
						if (x - entry.place.x) ^ 2 + (z - entry.place.z) ^ 2 > 130 ^ 2 then
							continue
						end
						for _, box in WorldModels.footprint(entry.geo, entry.place) do
							local pts = box.pts
							local inside = false
							local j = #pts
							for i = 1, #pts do
								local p, q = pts[i], pts[j]
								if
									(p[2] > z) ~= (q[2] > z)
									and x < (q[1] - p[1]) * (z - p[2]) / (q[2] - p[2]) + p[1]
								then
									inside = not inside
								end
								j = i
							end
							expect({ entry.placement.id, b.name, inside }).toEqual({ entry.placement.id, b.name, false })
						end
					end
				end
			end
		end
	end)

	it("leave the land's roads free and stay off its walked ways", function()
		for _, entry in WorldModels.active(true) do
			local p = entry.placement
			if not p.land or p.role ~= "landmark" then
				continue
			end
			local land = assert(Lands.get(p.land), p.id)
			for index, road in LandTerrain.data(land.id).areas.roads do
				if index == p.throughRoad then
					continue -- it ends in the model's gate (tests/world_cult_fortress walks the way in)
				end
				for _, box in WorldModels.footprint(entry.geo, entry.place) do
					for i, pt in box.pts do
						local next = box.pts[i % #box.pts + 1]
						for k = 0, 4 do
							local x = pt[1] + (next[1] - pt[1]) * k / 5 - land.x
							local z = pt[2] + (next[2] - pt[2]) * k / 5 - land.z
							for q = 1, #road.points - 3, 2 do
								local d = TerrainLayers.segDist(
									road.points[q],
									road.points[q + 1],
									road.points[q + 2],
									road.points[q + 3],
									x,
									z
								)
								expect({ p.id, d > road.width / 2 + 1 }).toEqual({ p.id, true })
							end
						end
					end
				end
			end
		end
	end)
end)
