--!strict
-- Owner 2026-12-08 (POPRAWKI1 #1): what a loot bag shows on the ground (Logic/LootLook).

local Items = require("../src/shared/Data/Items")
local LootLook = require("../src/shared/Logic/LootLook")
local Test = require("./Test")
local WeaponLooks = require("../src/shared/Data/WeaponLooks")

local describe, it, expect = Test.describe, Test.it, Test.expect

local n = 0
local function item(id: string, rarity: number, count: number?): any
	n += 1
	return { uid = `u{n}`, id = id, rarity = rarity, ilvl = 1, bonuses = {}, up = 0, bound = false, n = count or 1 }
end

local function firstMaterial(): string
	local ids = {}
	for id, def in Items.byId do
		if def.category == "material" then
			table.insert(ids, id)
		end
	end
	table.sort(ids)
	return ids[1]
end

describe("LootLook", function()
	it("every pose type has a weapon look and every weapon look type is placed", function()
		for itemType in LootLook.POSES do
			expect(`{itemType} {WeaponLooks.get(itemType) ~= nil}`).toBe(`{itemType} true`)
		end
		local equipment: { [string]: boolean } = {}
		for _, def in Items.byId do
			if def.category == "equipment" then
				equipment[def.type] = true
			end
		end
		for id in WeaponLooks.list do
			if equipment[id] then
				expect(`{id} {LootLook.POSES[id] ~= nil}`).toBe(`{id} true`)
			end
		end
	end)

	it("a weapon drop shows the weapon with its pose", function()
		local look = LootLook.of({ item("sword1h_1", 1) })
		expect(look.kind).toBe("weapon")
		expect(look.pose).toBe("stuck")
		expect(look.itemType).toBe("sword1h")
		expect(LootLook.of({ item("bow_1", 2) }).pose).toBe("lie")
		expect(LootLook.of({ item("wand_1", 1) }).pose).toBe("float")
		expect(LootLook.of({ item("mace1h_1", 1) }).pose).toBe("lie")
		expect(LootLook.of({ item("axe1h_1", 1) }).pose).toBe("planted")
	end)

	it("other drops are a pouch, a chest from Heroic or for a heap", function()
		local material = firstMaterial()
		expect(LootLook.of({ item(material, 1, 3) }).kind).toBe("pouch")
		expect(LootLook.of({ item("armor_heavy_1", 2) }).kind).toBe("pouch")
		expect(LootLook.of({ item("armor_heavy_1", 3) }).kind).toBe("chest")
		local heap = { item(material, 1), item(material, 1), item(material, 1), item(material, 1) }
		expect(LootLook.of(heap).kind).toBe("chest")
	end)

	it("the best item leads: rarity first, then equipment, then a weapon look", function()
		local material = firstMaterial()
		local look = LootLook.of({ item(material, 2), item("sword1h_1", 2), item("armor_heavy_1", 2) })
		expect(look.kind).toBe("weapon")
		expect(LootLook.of({ item("sword1h_1", 1), item("armor_heavy_1", 3) }).kind).toBe("chest")
	end)

	it("the glow grows with the rarity and Common stays quiet", function()
		local common = LootLook.of({ item("armor_heavy_1", 1) })
		expect(common.halo).toBe(0)
		expect(common.sparks).toBe(0)
		expect(common.ring).toBe(false)
		local unique = LootLook.of({ item("armor_heavy_1", 2) })
		local heroic = LootLook.of({ item("armor_heavy_1", 3) })
		expect(unique.halo > 0).toBe(true)
		expect(heroic.halo > unique.halo).toBe(true)
		expect(heroic.ring).toBe(true)
		expect(heroic.shaft).toBe(true)
		expect(LootLook.of({ item("armor_heavy_1", 4) }).shaft).toBe(false) -- the pillar's place
	end)

	it("a chest's lid stands ajar, wider from Heroic; nothing else has one", function()
		local material = firstMaterial()
		local heap = { item(material, 1), item(material, 1), item(material, 1), item(material, 1) }
		expect(LootLook.of(heap).lid).toBe(LootLook.LID.ajar)
		expect(LootLook.of({ item("armor_heavy_1", 3) }).lid).toBe(LootLook.LID.open)
		expect(LootLook.LID.open > LootLook.LID.ajar).toBe(true)
		expect(LootLook.of({ item("armor_heavy_1", 2) }).lid).toBe(0)
		expect(LootLook.of({ item("sword1h_1", 4) }).lid).toBe(0)
	end)

	it("an empty bag is a quiet pouch", function()
		local look = LootLook.of({})
		expect(look.kind).toBe("pouch")
		expect(look.item).toBeNil()
	end)

	-- audyt-plecak2 (rzadkość P4): the drop's colours come from the rarity's data
	it(
		"takes every colour from the rarity: Legendary flashes orange, Mythic's name and flash are its one red",
		function()
			local Rarities = require("../src/shared/Data/Rarities")
			local legendary = LootLook.colors(Rarities.LEGENDARY)
			expect(legendary.flash).toBe(Rarities.get(Rarities.LEGENDARY).hex)
			expect(legendary.pillar[1]).toBe(Rarities.get(Rarities.LEGENDARY).hex)
			local mythic = LootLook.colors(Rarities.MYTHIC)
			expect(mythic.flash).toBe("#FF6A5E")
			expect(mythic.name).toBe("#FF6A5E")
			expect(mythic.glow).toBe("#E5302A")
			local common = LootLook.colors(Rarities.COMMON)
			expect(common.pillar).toEqual({ common.glow, common.glow })
		end
	)
end)
