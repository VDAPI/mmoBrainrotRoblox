--!strict
-- Audit lochy-R01 (owner 2026-12-15): the dungeon boss pity (Logic/Loot.pityOf / nextPity / bossChances with the
-- counters), the named Legendary boss weapons (Items/BossLegends, LootTables legends) and the closed / opened boss
-- chest look (Logic/LootLook.chest).

local ItemRoll = require("../src/shared/Logic/ItemRoll")
local Items = require("../src/shared/Data/Items")
local Loot = require("../src/shared/Logic/Loot")
local LootLook = require("../src/shared/Logic/LootLook")
local LootTables = require("../src/shared/Data/LootTables")
local Rarities = require("../src/shared/Data/Rarities")
local Rng = require("../src/shared/Logic/Rng")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

describe("Boss pity (audit lochy-R01 P2)", function()
	it("reads garbage as zero and counts empty kills", function()
		expect(Loot.pityOf(nil, "grimrok")).toEqual({ leg = 0, myth = 0 })
		expect(Loot.pityOf({ grimrok = { leg = -3, myth = "x" } }, "grimrok")).toEqual({ leg = 0, myth = 0 })
		expect(Loot.pityOf({ grimrok = { leg = 7, myth = 9 } }, "grimrok")).toEqual({ leg = 7, myth = 9 })
		local p = { leg = 4, myth = 10 }
		expect(Loot.nextPity(p, Rarities.HEROIC)).toEqual({ leg = 5, myth = 11 })
		expect(Loot.nextPity(p, nil)).toEqual({ leg = 5, myth = 11 })
		expect(Loot.nextPity(p, Rarities.LEGENDARY)).toEqual({ leg = 0, myth = 11 })
		expect(Loot.nextPity(p, Rarities.MYTHIC)).toEqual({ leg = 0, myth = 0 })
	end)

	it("grows the Legendary chance by 1.5 points per empty kill, ignoring the day's kills", function()
		local base = Loot.bossChances("grimrok", 0, nil, { leg = 0, myth = 0 })
		expect(base.legendary).toBeNear(0.06)
		local later = Loot.bossChances("grimrok", 2, nil, { leg = 6, myth = 6 })
		expect(later.legendary).toBeNear(0.06 + 6 * 0.015)
		expect(later.mythic).toBeNear(0.01 + 2 * 0.01) -- the Mythic keeps the day's +1 point per kill
	end)

	it("makes the 15th empty kill a certain Legendary and the 60th (Vaelgrath 90th) a certain Mythic", function()
		expect(Loot.pityGoal("grimrok")).toEqual({ leg = 15, myth = 60 })
		expect(Loot.pityGoal("vaelgrath")).toEqual({ leg = 15, myth = 90 })
		expect(Loot.bossChances("grimrok", 0, nil, { leg = 13, myth = 0 }).legendary < 1).toBe(true)
		expect(Loot.bossChances("grimrok", 0, nil, { leg = 14, myth = 0 }).legendary).toBe(1)
		expect(Loot.bossChances("grimrok", 0, nil, { leg = 0, myth = 59 }).mythic).toBe(1)
		expect(Loot.bossChances("vaelgrath", 0, nil, { leg = 0, myth = 59 }).mythic < 1).toBe(true)
		expect(Loot.bossChances("vaelgrath", 0, nil, { leg = 0, myth = 89 }).mythic).toBe(1)
		local boss = LootTables.bosses.grimrok
		local rng = Rng.new(5)
		for _ = 1, 50 do
			local drop = Loot.rollBossItem(boss, 0, "Warrior", rng, nil, { leg = 14, myth = 0 }) :: any
			expect(drop.rarity >= Rarities.LEGENDARY).toBe(true)
			local mythic = Loot.rollBossItem(boss, 0, "Warrior", rng, nil, { leg = 0, myth = 59 }) :: any
			expect(mythic.rarity).toBe(Rarities.MYTHIC)
		end
	end)

	it("never needs more than 15 kills to a Legendary with the counters", function()
		local boss = LootTables.bosses.morvane
		local rng = Rng.new(77)
		for _ = 1, 200 do
			local pity = { leg = 0, myth = 0 }
			local kills = 0
			repeat
				kills += 1
				local drop = Loot.rollBossItem(boss, 0, "Hunter", rng, nil, pity) :: any
				pity = Loot.nextPity(pity, drop and drop.rarity)
			until drop and drop.rarity >= Rarities.LEGENDARY
			expect(kills <= 15).toBe(true)
		end
	end)
end)

describe("Named Legendary boss weapons (audit lochy-R01 P4)", function()
	it("every dungeon boss has one weapon per class, with a name, usable by that class", function()
		for bossId, boss in LootTables.bosses do
			local list = LootTables.bossLegends(bossId)
			expect(#list).toBe(4)
			for class, id in boss.legends do
				local def = Items.get(id) :: any
				expect(def ~= nil).toBe(true)
				expect(def.bossLegend).toBe(bossId)
				expect(def.slot).toBe("weapon")
				expect(def.level).toBe(boss.level)
				expect(def.fixedBonuses).toBe(nil)
				expect(table.find(def.classes, class) ~= nil).toBe(true)
				expect(def.nameKey).toBe(`item.{id}.name`)
			end
		end
	end)

	it("roll as Legendaries with lines and never drop from the random pools", function()
		local rng = Rng.new(9)
		local item = ItemRoll.rollItem("legend_grimrok_warrior", 20, Rarities.LEGENDARY, rng, "u1", "Warrior")
		expect(item.rarity).toBe(Rarities.LEGENDARY)
		expect(#item.bonuses > 0).toBe(true)
		expect(ItemRoll.itemStats(item).weapon ~= nil).toBe(true)
		for _ = 1, 500 do
			local id = Loot.pickItem(LootTables.bossSlots, 20, 1, "Warrior", rng)
			expect(id and string.sub(id, 1, 7) == "legend_").toBe(false)
		end
	end)

	it("are about a third of a boss's Legendaries, always the winner's class", function()
		local always = table.clone(LootTables.bosses.azgor) :: any
		always.legendaryChance = 1
		always.mythicChance = 0
		always.perKill = 0
		local rng = Rng.new(21)
		local named = 0
		for _ = 1, 600 do
			local drop = Loot.rollBossItem(always, 0, "Cleric", rng) :: any
			expect(drop.rarity).toBe(Rarities.LEGENDARY)
			if drop.defId == "legend_azgor_cleric" then
				named += 1
			end
		end
		expect(named / 600).toBeNear(LootTables.BOSS_LEGEND_SHARE, 0.06)
	end)
end)

describe("Boss chest look (audit lochy-R01 P1)", function()
	it("is a shut chest with no glow when closed and a wide-open one when opened", function()
		local items =
			{ { uid = "a", id = "legend_grimrok_warrior", rarity = Rarities.LEGENDARY, n = 1, up = 0 } } :: any
		local closed = LootLook.chest(items, false)
		expect(closed.kind).toBe("chest")
		expect(closed.lid).toBe(0)
		expect(closed.halo).toBe(0)
		expect(closed.ring).toBe(false)
		expect(closed.sparks).toBe(0)
		local open = LootLook.chest(items, true)
		expect(open.kind).toBe("chest")
		expect(open.lid).toBe(LootLook.LID.boss)
		expect(open.halo > 0).toBe(true)
		expect(open.rarity).toBe(Rarities.LEGENDARY)
	end)
end)
