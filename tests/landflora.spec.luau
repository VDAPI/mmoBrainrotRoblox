--!strict
-- 2026-12-25 (laki-wyglad): the groves, scree, gate stones and watch posts of the lands round the city stand in nobody's
-- way (Logic/LandFlora, LandGenCanyon), and a land grew no more than its share of parts.

local LandFlora = require("../src/shared/Logic/LandFlora")
local LandGen = require("../src/shared/Logic/LandGen")
local LandGreens = require("../src/shared/Data/LandGreens")
local LandTerrain = require("../src/shared/Logic/LandTerrain")
local Spawns = require("../src/shared/Data/Spawns")
local Test = require("./Test")
local WorldLayout = require("../src/shared/Data/WorldLayout")

local describe, it, expect = Test.describe, Test.it, Test.expect

-- the parts each land had before its greens (2026-12-25), and at most 15 % on top
local BEFORE = { sheepdowns = 2003, millvale = 4184, foothills = 1257, banditlands = 1313 }

-- the builds this look added
local function added(name: string): boolean
	for _, start in { "Groves_", "Greens_", "CanyonScree", "CanyonGate_", "BanditWatch_" } do
		if string.sub(name, 1, #start) == start then
			return true
		end
	end
	return false
end

for id, before in BEFORE do
	describe(`The greens of {id} (landflora)`, function()
		local gen = LandGen.get(id) :: any
		local L = assert(LandTerrain.get(id))
		local off = assert(LandFlora.keepOff(id))

		it("cost at most 15 % more parts", function()
			expect({ gen.parts, gen.parts <= before * 1.151 }).toEqual({ gen.parts, true })
		end)

		it("stand off the roads, the monsters, the people and the quests' places", function()
			local offset = assert(WorldLayout.offset(L.land.map))
			local dx, dz = offset.x - L.land.x, offset.z - L.land.z
			local n = 0
			for _, b in gen.builds do
				if not added(b.name) then
					continue
				end
				local a = math.rad(b.at.rot or 0)
				local c, s = math.cos(a), math.sin(a)
				for _, p in b.bp.pieces do
					local x = b.at.x + p.p[1] * c + p.p[3] * s
					local z = b.at.z - p.p[1] * s + p.p[3] * c
					local y = b.at.y + p.p[2] - p.size[2] / 2
					if not p.col or y > L.height(x, z) + 8 then
						continue
					end
					n += 1
					local where = `{b.name} ({x // 1}, {z // 1})`
					local half = math.min(p.size[1], p.size[3]) / 2
					expect(`{where} road {L.T.roadDistance(x, z) >= half + 1}`).toBe(`{where} road true`)
					for _, spawner in Spawns.byMap[L.land.map] do
						local d = math.sqrt((spawner.position.x + dx - x) ^ 2 + (spawner.position.z + dz - z) ^ 2)
						if d < half + 6 then
							error(`{where} stands on {spawner.id}, {d} studs`)
						end
					end
				end
			end
			expect(n > 20).toBe(true)
			local clear = 0
			for _, t in gen.trees do
				if off(t.x, t.z, -2) then
					clear += 1
				end
			end
			expect(clear).toBe(#gen.trees)
		end)

		it("have their lone trees and a grove at the places written first", function()
			local function count(x: number, z: number, r: number): number
				local k = 0
				for _, t in gen.trees do
					if (t.x - x) ^ 2 + (t.z - z) ^ 2 < r * r then
						k += 1
					end
				end
				return k
			end
			for _, l in LandGreens.byLand[id].lone do
				expect({ l.x, l.z, count(l.x, l.z, 46) >= 1 }).toEqual({ l.x, l.z, true })
			end
			local groves = 0
			local at = LandGreens.byLand[id].at or {}
			for _, p in at do
				if count(p[1], p[2], 80) >= 5 then
					groves += 1
				end
			end
			expect({ groves, groves >= #at * 0.6 }).toEqual({ groves, true })
		end)
	end)
end
