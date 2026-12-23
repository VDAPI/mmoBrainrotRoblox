--!strict
-- 2026-12-23: how a cave's rooms blend (Logic/CaveAmbience) and the volumes of blended loops (Logic/SoundMix).

local Ambience = require("../src/shared/Data/Ambience")
local CaveAmbience = require("../src/shared/Logic/CaveAmbience")
local CaveShapes = require("../src/shared/Data/CaveShapes")
local CaveTerrain = require("../src/shared/Logic/CaveTerrain")
local CaveTunnel = require("../src/shared/Logic/CaveTunnel")
local Maps = require("../src/shared/Data/Maps")
local MapTerrain = require("../src/shared/Logic/MapTerrain")
local SoundMix = require("../src/shared/Logic/SoundMix")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function heard(mapId: string, x: number, z: number): { [string]: number }
	return SoundMix.blend(CaveAmbience.scenes(mapId, CaveAmbience.weights(mapId, x, z)))
end

describe("SoundMix", function()
	it("crosses over at equal power and holds a sound both scenes have", function()
		for _, w in { 0, 0.25, 0.5, 0.9, 1 } do
			local mix = SoundMix.blend({
				{ weight = 1 - w, parts = { { id = "a", volume = 0.4 }, { id = "both", volume = 0.3 } } },
				{ weight = w, parts = { { id = "b", volume = 0.4 }, { id = "both", volume = 0.3 } } },
			})
			local power = (mix.a or 0) ^ 2 + (mix.b or 0) ^ 2
			expect({ w, math.abs(power - 0.16) < 1e-9 }).toEqual({ w, true })
			expect({ w, math.abs(mix.both - 0.3) < 1e-9 }).toEqual({ w, true })
		end
	end)

	it("leaves out empty ids and scenes without weight", function()
		local mix = SoundMix.blend({
			{ weight = 1, parts = { { id = "", volume = 1 }, { id = "a", volume = 0.2 }, { id = "a", volume = 0.5 } } },
			{ weight = 0, parts = { { id = "b", volume = 1 } } },
		})
		expect(mix).toEqual({ a = 0.5 })
	end)
end)

describe("CaveAmbience", function()
	it("no step of a walk between two rooms jumps, and none is silent", function()
		for mapId in CaveShapes.byMap do
			local cave = assert(CaveTerrain.get(mapId))
			local first = cave.rooms[1]
			for i, room in cave.rooms do
				if i > 1 and room.role ~= "niche" then
					local n = math.ceil(math.sqrt((room.x - first.x) ^ 2 + (room.z - first.z) ^ 2) / 2)
					local last: { [string]: number }? = nil
					local worst, quietest = 0, math.huge
					for k = 0, n do
						local t = k / n
						local now = heard(mapId, first.x + (room.x - first.x) * t, first.z + (room.z - first.z) * t)
						local sum = 0
						for id, volume in now do
							sum += volume
							if last then
								worst = math.max(worst, math.abs(volume - (last[id] or 0)))
							end
						end
						for id, volume in last or {} do
							worst = math.max(worst, math.abs(volume - (now[id] or 0)))
						end
						quietest = math.min(quietest, sum)
						last = now
					end
					-- 2 studs of walking, about an eighth of a second
					expect({ mapId, i, worst < 0.13, quietest > 0.1 }).toEqual({ mapId, i, true, true })
				end
			end
		end
	end)

	it("the middle of a room plays that room, an alcove its room", function()
		for mapId in CaveShapes.byMap do
			local cave = assert(CaveTerrain.get(mapId))
			for i, room in cave.rooms do
				local sum = 0
				for _, w in CaveAmbience.weights(mapId, room.x, room.z) do
					sum += w
				end
				expect({ mapId, i, sum > 0.99 }).toEqual({ mapId, i, true })
			end
		end
	end)

	it("a loop never plays both on a spot and all over a room, and every spot is in the open", function()
		for mapId in CaveShapes.byMap do
			local cave = assert(CaveTerrain.get(mapId))
			local flat: { [string]: boolean } = {}
			for _, id in CaveAmbience.ids(mapId) do
				flat[id] = true
			end
			for _, spot in CaveAmbience.spots(mapId) do
				expect({ mapId, spot.sound.hint, flat[spot.sound.id] }).toEqual({ mapId, spot.sound.hint, nil })
				local open = cave.floor(spot.x, spot.z) ~= nil
				expect({ mapId, spot.sound.hint, open }).toEqual({ mapId, spot.sound.hint, true })
			end
		end
	end)

	it("no authored loop is lost", function()
		for mapId in CaveShapes.byMap do
			local kept: { [string]: boolean } = {}
			for _, id in CaveAmbience.ids(mapId) do
				kept[id] = true
			end
			for _, spot in CaveAmbience.spots(mapId) do
				kept[spot.sound.id] = true
			end
			for _, p in Ambience.points[mapId] or {} do
				if p.sound.id ~= "" then
					expect({ mapId, p.sound.hint, kept[p.sound.id] }).toEqual({ mapId, p.sound.hint, true })
				end
			end
			for i = 1, #assert(CaveTerrain.get(mapId)).rooms do
				local mood = Ambience.roomMood(mapId, i)
				for _, sound in if mood then mood.sounds.day else {} do
					if sound.id ~= "" then
						expect({ mapId, sound.hint, kept[sound.id] }).toEqual({ mapId, sound.hint, true })
					end
				end
			end
		end
	end)

	it("a walk-in passage fades into its cave, the rock above it does not", function()
		local n = 0
		for mapId in Maps.byId do
			for _, t in CaveTunnel.onMap(mapId) do
				n += 1
				local hall = t.hall
				local floor = assert(MapTerrain.tunnelFloor(mapId, hall.x, hall.z))
				local depth, cave = CaveAmbience.entrance(mapId, hall.x, floor + 3, hall.z)
				expect({ t.id, depth, cave }).toEqual({ t.id, 1, t.cave })
				expect({ t.id, CaveTerrain.has(t.cave) }).toEqual({ t.id, true })
				local above = CaveAmbience.entrance(mapId, hall.x, floor + hall.h + 20, hall.z)
				expect({ t.id, above }).toEqual({ t.id, 0 })
				local mouth = CaveAmbience.entrance(mapId, t.path[1].x, floor + 3, t.path[1].z)
				expect({ t.id, mouth < 0.05 }).toEqual({ t.id, true })
			end
		end
		expect(n >= 12).toBe(true)
	end)
end)
