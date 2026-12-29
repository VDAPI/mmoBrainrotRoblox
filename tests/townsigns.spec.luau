--!strict
-- S21: service signs beside the city NPCs (Logic/TownSigns).

local Town = require("../src/shared/Data/Town")
local TownSigns = require("../src/shared/Logic/TownSigns")
local TownModels = require("../src/shared/Logic/TownModels")
local TownTerrain = require("../src/shared/Logic/TownTerrain")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")
local SignSpots = require("../src/shared/Logic/SignSpots")
local TownFurniture = require("../src/shared/Logic/TownFurniture")
local TownFurnitureGen = require("../src/shared/Logic/TownGen/Furniture")
local furniture = require("../src/shared/Data/Town/furniture")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Town signs", function()
	local signs = TownSigns.list()

	it("give every service building one sign", function()
		local wanted: { [string]: boolean } = {}
		for _, spot in Town.city.npcs do
			if spot.at and Town.special(spot.at) then
				wanted[spot.at] = true
			end
		end
		local seen: { [string]: number } = {}
		for _, sign in signs do
			seen[sign.at] = (seen[sign.at] or 0) + 1
		end
		for at in wanted do
			expect(seen[at]).toBe(1)
		end
	end)

	it("name the places without an NPC of their own", function()
		for _, id in { "gildia", "placProby" } do
			local n = 0
			for _, sign in signs do
				n += if sign.at == id then 1 else 0
			end
			expect({ id, n }).toEqual({ id, 1 })
		end
	end)

	it("stand on open ground, clear of the NPCs, near their NPC", function()
		for _, sign in signs do
			expect(TownTerrain.isOpen(sign.x, sign.z, 1.5)).toBe(true)
			local nearest = math.huge
			for _, spot in Town.city.npcs do
				local d = math.sqrt((spot.x - sign.x) ^ 2 + (spot.z - sign.z) ^ 2)
				expect(d >= 2.5).toBe(true)
				if spot.at == sign.at then
					nearest = math.min(nearest, d)
				end
			end
			-- 2026-12-16: a whole Blender building's sign stands by its stairs (by the arrival point), not by its NPC
			local model = Town.model(sign.at)
			if model then
				local ax, az = TownModels.arrive(model)
				-- 2026-12-16: beside the stairs (off TownModels.entranceLane): wide stairs push it farther out
				local lane = TownModels.entranceLane(model)
				-- miasto R29: a landmark's sign stands farther aside, so it does not cover the entrance in the approach's view
				local reach = math.max(12, math.min(lane[3] - lane[1], lane[4] - lane[2]) / 2 + 17.5)
				expect(math.sqrt((ax - sign.x) ^ 2 + (az - sign.z) ^ 2) <= reach).toBe(true)
			else
				expect(nearest <= TownSigns.SIDE * 2 + 0.01).toBe(true)
			end
		end
	end)

	-- 2026-12-29 (the owner: the "Kuźnia" board stood inside the roof of the coal shed): nothing tall of the street stands
	-- in a board or between it and a player 14 studs before it, straight on or 35 degrees aside
	it("are not covered by the street's furniture or a well", function()
		local LOW = { bench = true, trough = true, rainbarrels = true }
		local things: { { id: string, x: number, z: number, rot: number, box: { number } } } = {}
		for _, p in furniture :: { any } do
			if not LOW[p.kind] then
				local box = TownFurnitureGen.KINDS[p.kind].box
				table.insert(things, { id = p.id, x = p.x, z = p.z, rot = p.rot, box = box })
			end
		end
		for i, w in Town.city.wells do
			table.insert(things, { id = `well{i}`, x = w[1], z = w[2], rot = 0, box = { -3, 3, -3, 3 } })
		end
		expect(#things > #TownFurniture.SCENES).toBe(true)
		local covered = {}
		for _, sign in signs do
			for _, thing in things do
				local r = math.rad(thing.rot)
				local c, s = math.cos(r), math.sin(r)
				local hit = false
				for _, along in { -SignSpots.BOARD_W / 2, 0, SignSpots.BOARD_W / 2 } do
					for _, turn in { -35, 0, 35 } do
						local t = math.rad(turn)
						for ahead = 0, 14 do
							local lx, lz = along + math.sin(t) * ahead, -math.cos(t) * ahead - SignSpots.BOARD_AHEAD
							local x, z = SignSpots.offset(sign.x, sign.z, sign.rot, lx, lz)
							local dx, dz = x - thing.x, z - thing.z
							local bx, bz = dx * c - dz * s, dx * s + dz * c
							local b = thing.box
							hit = hit or (bx > b[1] and bx < b[2] and bz > b[3] and bz < b[4])
						end
					end
				end
				if hit then
					table.insert(covered, `{sign.at} by {thing.id}`)
				end
			end
		end
		expect(covered).toEqual({})
	end)

	it("have text in both languages", function()
		for _, sign in signs do
			expect(type((pl :: any)[sign.key])).toBe("string")
			expect(type((en :: any)[sign.key])).toBe("string")
		end
	end)
end)
