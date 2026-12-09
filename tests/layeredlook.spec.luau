--!strict
local Test = require("./Test")
local describe, it, expect = Test.describe, Test.it, Test.expect

local ClassKitPieces = require("../src/shared/Data/ClassKitPieces")
local ClassKits = require("../src/shared/Data/ClassKits")
local LayeredLook = require("../src/shared/Logic/LayeredLook")
local LayeredLooks = require("../src/shared/Data/LayeredLooks")

describe("Layered robes and capes (owner 2026-12-07)", function()
	local function all(_: string): boolean
		return true
	end

	it("the robes are off for now: every kit wears its own cloth (owner 2026-12-08, POPRAWKI1 #9)", function()
		expect(LayeredLooks.ENABLED).toBe(false)
		for kit in LayeredLooks.BY_KIT do
			expect({ kit, LayeredLook.worn(kit, false, all) }).toEqual({ kit, {} })
		end
	end)

	it("a base kit wears its layered pieces only once they are in the place and never in a preview", function()
		if not LayeredLooks.ENABLED then
			return
		end
		expect(LayeredLook.worn("kit_mage", false, all)).toEqual({ "mage_robe" })
		expect(LayeredLook.worn("kit_mage", true, all)).toEqual({})
		expect(LayeredLook.worn("kit_mage", false, function()
			return false
		end)).toEqual({})
		expect(LayeredLook.worn("kit_mage_arcane", false, all)).toEqual({})
		expect(LayeredLook.worn(nil, false, all)).toEqual({})
	end)

	it(
		"every listed kit exists, every piece is known, every pattern covers a real piece and its colour role exists",
		function()
			for kit, ids in LayeredLooks.BY_KIT do
				local pieces = (ClassKitPieces :: any)[kit]
				expect({ kit, pieces ~= nil }).toEqual({ kit, true })
				for _, id in ids do
					local item = LayeredLooks.ITEMS[id]
					expect({ id, item ~= nil }).toEqual({ id, true })
					expect({ id, ClassKits.ROLES[item.role] ~= nil }).toEqual({ id, true })
					-- the kit's own pieces and the shared parts its patch adds (a robe core, Data/ClassKits.PATCH)
					local names: { string } = {}
					for name in pieces do
						table.insert(names, name)
					end
					local patch = ClassKits.PATCH[kit]
					for name in (ClassKitPieces :: any)[ClassKits.PARTS] or {} do
						for _, group in if patch then patch.add else {} do
							if string.sub(name, 1, #group + 1) == group .. "-" then
								table.insert(names, name)
							end
						end
					end
					for _, pattern in item.replaces do
						local hit = false
						for _, name in names do
							if string.find(name, pattern) then
								hit = true
							end
						end
						expect({ id, pattern, hit }).toEqual({ id, pattern, true })
					end
				end
			end
		end
	)

	it("covers the cloth and keeps the props", function()
		local robe = { "mage_robe" }
		expect(LayeredLook.covers(robe, "m_skirt_up_L")).toBe(true)
		expect(LayeredLook.covers(robe, "m_tunic.2")).toBe(true)
		expect(LayeredLook.covers(robe, "m_book")).toBe(false)
		expect(LayeredLook.covers(robe, "m_tabard_f")).toBe(false)
		expect(LayeredLook.covers({ "cape_long" }, "w_cape_hem")).toBe(true)
		expect(LayeredLook.covers({ "cape_long" }, "w_cuirass")).toBe(false)
		expect(LayeredLook.covers({}, "m_tunic")).toBe(false)
	end)
end)
