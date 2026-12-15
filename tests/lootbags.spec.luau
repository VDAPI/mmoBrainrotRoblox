--!strict
-- Audit przedmioty-lup 2026-12-15: who may take a bag (60 s only the dropper's, then anyone; personal bags never),
-- the plate's tag, the one loot line, the shared plates of near bags and the party's queue from Heroic up.

local Config = require("../src/shared/Config")
local LootBags = require("../src/shared/Logic/LootBags")
local PartyLoot = require("../src/shared/Logic/PartyLoot")
local Rarities = require("../src/shared/Data/Rarities")
local Rng = require("../src/shared/Logic/Rng")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("LootBags.canTake", function()
	local bag = { owner = 1, reservedUntil = 60 }
	it("the dropper always, the others only after the reservation", function()
		expect(LootBags.canTake(bag, 1, 0)).toBe(true)
		expect(LootBags.canTake(bag, 2, 59)).toBe(false)
		expect(LootBags.canTake(bag, 2, 60)).toBe(true)
	end)
	it("a personal bag stays its owner's", function()
		local personal = { owner = 1, personal = true, reservedUntil = 0 }
		expect(LootBags.canTake(personal, 2, 999)).toBe(false)
		expect(LootBags.canTake(personal, 1, 999)).toBe(true)
		expect(LootBags.isFree(personal, 999)).toBe(false)
	end)
	it("the reservation is shorter than the bag's life", function()
		expect(Config.Loot.reserved < Config.LootLifetime).toBe(true)
		expect(Config.Loot.blink < Config.LootLifetime - Config.Loot.reserved).toBe(true)
	end)
end)

describe("LootBags.tag", function()
	local bag = { owner = 1, reservedUntil = 60 }
	it("mine, then free, then the countdown", function()
		expect(LootBags.tag(bag, 1, 10, 120, 20)).toBe("mine")
		expect(LootBags.tag(bag, 1, 70, 120, 20)).toBe("free")
		expect(LootBags.tag(bag, 2, 70, 120, 20)).toBe("free")
		expect(LootBags.tag(bag, 1, 105, 120, 20)).toBeNil()
		expect(LootBags.tag({ owner = 1, personal = true, reservedUntil = 0 }, 1, 10, 120, 20)).toBeNil()
	end)
end)

describe("LootBags.line", function()
	it("merges the same item, best rarity first, and counts the rest", function()
		local shown, rest = LootBags.line({
			{ id = "dust", rarity = 1, n = 1 },
			{ id = "fang", rarity = 1, n = 1 },
			{ id = "axe", rarity = 2, n = 1 },
			{ id = "dust", rarity = 1, n = 1 },
			{ id = "herb", rarity = 1, n = 3 },
		}, 3)
		expect(#shown).toBe(3)
		expect(shown[1].id).toBe("axe")
		expect(shown[2].id).toBe("dust")
		expect(shown[2].n).toBe(2)
		expect(shown[3].id).toBe("fang")
		expect(rest).toBe(1)
	end)
	it("an upgrade or an element is another entry", function()
		local shown = LootBags.line({
			{ id = "axe", up = 1, rarity = 2, n = 1 },
			{ id = "axe", up = 2, rarity = 2, n = 1 },
		}, 5)
		expect(#shown).toBe(2)
	end)
end)

describe("LootBags.plates", function()
	it("near bags show the best one's plate with every item", function()
		local leader, counts = LootBags.plates({
			{ id = "a", x = 0, z = 0, rarity = 1, born = 1, items = 1 },
			{ id = "b", x = 3, z = 0, rarity = 3, born = 2, items = 2 },
			{ id = "c", x = 50, z = 0, rarity = 1, born = 3, items = 1 },
		}, 6)
		expect(leader.a).toBe("b")
		expect(leader.b).toBe("b")
		expect(leader.c).toBe("c")
		expect(counts.b).toBe(3)
		expect(counts.c).toBe(1)
		expect(counts.a).toBeNil()
	end)
	it("a chain of near bags ends in one plate", function()
		local leader, counts = LootBags.plates({
			{ id = "a", x = 0, z = 0, rarity = 1, born = 3, items = 1 },
			{ id = "b", x = 5, z = 0, rarity = 2, born = 2, items = 1 },
			{ id = "c", x = 10, z = 0, rarity = 3, born = 1, items = 1 },
		}, 6)
		expect(leader.a).toBe("c")
		expect(counts.c).toBe(3)
	end)
end)

describe("PartyLoot queue (Heroic up)", function()
	local WARRIOR = { id = 1, classId = "Warrior" }
	local WARRIOR2 = { id = 2, classId = "Warrior" }
	local MAGE = { id = 3, classId = "Mage" }
	it("takes turns among the class", function()
		local queue = PartyLoot.newQueue()
		local got: { [number]: number } = {}
		local rng = Rng.new(7)
		for i = 1, 6 do
			local uid = `axe{i}`
			local result = PartyLoot.distribute(
				{ { uid = uid, classes = { "Warrior" }, rarity = Rarities.HEROIC } },
				{ WARRIOR, WARRIOR2, MAGE },
				rng,
				{ queue = queue, queueFrom = Rarities.HEROIC }
			)
			got[result[uid]] = (got[result[uid]] or 0) + 1
		end
		expect(got[1]).toBe(3)
		expect(got[2]).toBe(3)
		expect(got[3]).toBeNil()
	end)
	it("anyone's turn for jewellery, one after another", function()
		local queue = PartyLoot.newQueue()
		local items = {}
		for i = 1, 3 do
			table.insert(items, { uid = `ring{i}`, rarity = Rarities.LEGENDARY })
		end
		local result = PartyLoot.distribute(
			items,
			{ WARRIOR, MAGE, WARRIOR2 },
			Rng.new(3),
			{ queue = queue, queueFrom = 3 }
		)
		local seen = {}
		for _, id in result do
			seen[id] = true
		end
		expect(seen[1] and seen[2] and seen[3]).toBe(true)
	end)
	it("passes over a member whose filter hides the item", function()
		for seed = 1, 20 do
			local result = PartyLoot.distribute(
				{ { uid = "cap", rarity = Rarities.COMMON } },
				{ WARRIOR, MAGE },
				Rng.new(seed),
				{
					hides = function(id: number, _uid: string): boolean
						return id == 1
					end,
				}
			)
			expect(result.cap).toBe(3)
		end
	end)
	it("below Heroic stays random", function()
		local seen = {}
		local rng = Rng.new(11)
		local queue = PartyLoot.newQueue()
		for i = 1, 40 do
			local result = PartyLoot.distribute(
				{ { uid = `x{i}`, rarity = Rarities.UNIQUE } },
				{ WARRIOR, MAGE },
				rng,
				{ queue = queue, queueFrom = Rarities.HEROIC }
			)
			seen[result[`x{i}`]] = true
		end
		expect(seen[1] and seen[3]).toBe(true)
		expect(queue.n).toBe(0)
	end)
end)
