--!strict
-- 2026-12-22 (miasto R14): the carved signs on the ridges of the vendors' stalls (Data/Kit.stallSign,
-- Logic/TownGen/Props): one empty client-detail kit slot per vendor's stall on the Blender stall's ridge, none on the
-- other stalls, every slot with its model.

local Kit = require("../src/shared/Data/Kit")
local KitColors = require("../src/shared/Data/KitColors")
local Props = require("../src/shared/Logic/TownGen/Props")
local Town = require("../src/shared/Data/Town")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Stall signs", function()
	it("stand on the ridge of the four vendors' stalls only, each a known kit model", function()
		local found: { [string]: string } = {}
		for _, build in
			Props.all(Town.city, function()
				return 0
			end)
		do
			if build.tag ~= "stall" then
				continue
			end
			for i, slot in build.bp.kits do
				if string.sub(slot.key, 1, 14) == "prop:stallSign" then
					expect(found[build.name]).toBe(nil)
					found[build.name] = slot.key
					expect(slot.lod).toBe("detail")
					expect(slot.p[2]).toBe(Kit.STALL_RIDGE)
					expect({ slot.p[1], slot.p[3] }).toEqual({ 0, 0 })
					-- an empty slot: no piece of its own
					for _, piece in build.bp.pieces do
						expect(piece.k == i).toBe(false)
					end
				end
			end
		end
		local count = 0
		for id, kind in Kit.stallSign do
			count += 1
			local key = "prop:stallSign" .. kind
			expect({ id, found[id] }).toEqual({ id, key })
			local entry = Kit.slots[key]
			expect(entry ~= nil).toBe(true)
			local model = entry.city[1].model
			expect({ key, KitColors[model] ~= nil }).toEqual({ key, true })
		end
		expect(count).toBe(4)
		local signed = 0
		for _ in found do
			signed += 1
		end
		expect(signed).toBe(4)
		-- the vendors stand at these stalls
		for _, npc in { "merchant", "backpacker", "barber", "fishwife" } do
			local spot = Town.npcSpot(npc) :: Town.Spot
			expect({ npc, Kit.stallSign[spot.at :: string] ~= nil }).toEqual({ npc, true })
		end
	end)
end)
