--!strict
local Test = require("./Test")
local describe, it, expect = Test.describe, Test.it, Test.expect

local ClassKitPieces = require("../src/shared/Data/ClassKitPieces")
local ClassKits = require("../src/shared/Data/ClassKits")
local LayeredLook = require("../src/shared/Logic/LayeredLook")
local LayeredLooks = require("../src/shared/Data/LayeredLooks")

describe("Layered class looks (owner 2026-12-11, cage-fitted clothing from tools/layered)", function()
	local function all(_: string): boolean
		return true
	end

	it("a base kit wears its look only once every layer is in the place, and never in a preview", function()
		expect(LayeredLooks.ENABLED).toBe(true)
		expect(LayeredLook.worn("kit_mage", false, all)).toEqual({ "mage_robe" })
		expect(LayeredLook.worn("kit_cleric", false, all)).toEqual({ "cleric_robe" })
		expect(LayeredLook.worn("kit_hunter", false, all)).toEqual({ "hunter_coat" })
		expect(LayeredLook.worn("kit_mage", true, all)).toEqual({})
		expect(LayeredLook.worn("kit_mage", false, function()
			return false
		end)).toEqual({})
		-- one layer missing (an import not finished): the robe would show without its trims, so the kit stays
		expect(LayeredLook.worn("kit_mage", false, function(asset: string): boolean
			return asset ~= "lc_mage_robe_gold"
		end)).toEqual({})
		expect(LayeredLook.worn("kit_mage_arcane", false, all)).toEqual({})
		expect(LayeredLook.worn("kit_warrior", false, all)).toEqual({})
		expect(LayeredLook.worn(nil, false, all)).toEqual({})
	end)

	it("the layers go on bottom to top, each over the one before it", function()
		local layers = LayeredLook.layers({ "mage_robe" })
		expect(#layers).toBe(3)
		expect(layers[1]).toEqual({ asset = "lc_mage_robe", role = "cloth2", order = LayeredLooks.ORDER })
		expect(layers[2].order).toBe(LayeredLooks.ORDER + 1)
		expect(layers[3]).toEqual({ asset = "lc_mage_robe_gold", role = "gold", order = LayeredLooks.ORDER + 2 })
		expect(LayeredLook.layers({})).toEqual({})
		expect(LayeredLook.layers({ "no_such_look" })).toEqual({})
		-- over the face's brows and lashes (orders 1 and 2, Util/AvatarBuild)
		expect(LayeredLooks.ORDER > 2).toBe(true)
	end)

	it("every layer has a colour role, a name the import script sorts and is used once", function()
		local seen: { [string]: string } = {}
		for id, item in LayeredLooks.ITEMS do
			expect({ id, #item.layers > 0 }).toEqual({ id, true })
			for _, layer in item.layers do
				expect({ layer.asset, ClassKits.ROLES[layer.role] ~= nil }).toEqual({ layer.asset, true })
				-- tools/studio/sort_imports.luau files every import named lc_* under Assets.Layered
				expect({ layer.asset, string.sub(layer.asset, 1, 3) }).toEqual({ layer.asset, "lc_" })
				expect({ layer.asset, seen[layer.asset] }).toEqual({ layer.asset, nil :: string? })
				seen[layer.asset] = id
			end
		end
	end)

	it("every listed kit exists, every look is known and every pattern covers a real piece", function()
		for kit, ids in LayeredLooks.BY_KIT do
			local pieces = (ClassKitPieces :: any)[kit]
			expect({ kit, pieces ~= nil }).toEqual({ kit, true })
			for _, id in ids do
				local item = LayeredLooks.ITEMS[id]
				expect({ id, item ~= nil }).toEqual({ id, true })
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
	end)

	it("covers the cloth and keeps the props, the mantle and the collar", function()
		local robe = { "mage_robe" }
		expect(LayeredLook.covers(robe, "m_skirt_up_L")).toBe(true)
		expect(LayeredLook.covers(robe, "m_tunic.2")).toBe(true)
		expect(LayeredLook.covers(robe, "m_book")).toBe(false)
		expect(LayeredLook.covers(robe, "m_tabard_f")).toBe(false)
		expect(LayeredLook.covers({ "hunter_coat" }, "h_jerkin")).toBe(true)
		expect(LayeredLook.covers({ "hunter_coat" }, "h_quiver")).toBe(false)
		expect(LayeredLook.covers({}, "m_tunic")).toBe(false)
	end)
end)
