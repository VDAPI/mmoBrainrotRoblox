--!strict
local Config = require("../src/shared/Config")
local Crafting = require("../src/shared/Data/Crafting")
local Dismantle = require("../src/shared/Logic/Dismantle")
local ItemRoll = require("../src/shared/Logic/ItemRoll")
local ItemValue = require("../src/shared/Logic/ItemValue")
local Items = require("../src/shared/Data/Items")
local Loot = require("../src/shared/Logic/Loot")
local LootTables = require("../src/shared/Data/LootTables")
local Npcs = require("../src/shared/Data/Npcs")
local Rarities = require("../src/shared/Data/Rarities")
local Rng = require("../src/shared/Logic/Rng")
local Shops = require("../src/shared/Data/Shops")
local T = require("./Test")
local Upgrade = require("../src/shared/Logic/Upgrade")
local en = require("../src/shared/Data/Localization/en")

local function item(rarity: number, up: number, ilvl: number?): any
	return {
		uid = "x",
		id = "sword1h_30",
		rarity = rarity,
		ilvl = ilvl or 30,
		bonuses = {},
		up = up,
		bound = false,
		n = 1,
	}
end

T.describe("Upgrade", function()
	T.it("chances follow 110 − 10·N", function()
		T.expect(Upgrade.chance(1)).toBe(100)
		T.expect(Upgrade.chance(2)).toBe(90)
		T.expect(Upgrade.chance(5)).toBe(60)
		T.expect(Upgrade.chance(9)).toBe(20)
	end)

	T.it("costs follow DESIGN §6", function()
		local c1 = Upgrade.cost(item(4, 0), 1)
		-- S32: gold per ilvl 4 up to ilvl 20, rising to goldHigh at ilvl 100 (Config.Upgrade); S87: goldHigh 40 -> 20.
		T.expect(c1.gold).toBe(math.floor(30 * Upgrade.goldPerIlvl(30) * 2 ^ 1.6 + 0.5))
		T.expect(Upgrade.goldPerIlvl(10)).toBe(4)
		T.expect(Upgrade.goldPerIlvl(20)).toBe(4)
		T.expect(Upgrade.goldPerIlvl(100)).toBe(20)
		T.expect(Upgrade.goldPerIlvl(100)).toBe(Config.Upgrade.goldHigh)
		T.expect(Upgrade.goldPerIlvl(60)).toBe(12) -- 4 + (20 - 4) x 40 / 80
		T.expect(c1.gold).toBe(math.floor(30 * 6 * 2 ^ 1.6 + 0.5)) -- ilvl 30: 4 + 16 x 10 / 80 = 6
		-- 1-20 unchanged: ilvl 20, +1 = round(20 x 4 x 2^1.6)
		local low = item(1, 0, 20)
		T.expect(Upgrade.cost(low, 1).gold).toBe(math.floor(20 * 4 * 2 ^ 1.6 + 0.5))
		T.expect(Upgrade.cost(item(1, 0), 1).gold < Upgrade.cost(item(1, 4), 5).gold).toBe(true)
		T.expect(c1.materials).toEqual({ { id = "essence_dust", n = 2 } })
		T.expect(Upgrade.cost(item(4, 2), 3).materials).toEqual({ { id = "essence_dust", n = 6 } })
		T.expect(Upgrade.cost(item(4, 4), 5).materials).toEqual({ { id = "essence_shard", n = 5 } })
		T.expect(Upgrade.cost(item(3, 6), 7).materials).toEqual({ { id = "essence_crystal", n = 2 } })
		-- Legendary and Mythic (rarity `legendCore`) need a Legend Core from +8 (S87, was +7); named boss items too.
		T.expect(Config.Upgrade.legendCoreFrom).toBe(8)
		for _, rarity in { 4, 5 } do
			T.expect(Upgrade.cost(item(rarity, 6), 7).materials).toEqual({ { id = "essence_crystal", n = 2 } })
			T.expect(Upgrade.cost(item(rarity, 7), 8).materials).toEqual({
				{ id = "essence_crystal", n = 3 },
				{ id = "legend_core", n = 1 },
			})
			T.expect(Upgrade.cost(item(rarity, 8), 9).materials).toEqual({
				{ id = "essence_crystal", n = 4 },
				{ id = "legend_core", n = 1 },
			})
		end
		local named = item(5, 6)
		named.id = "unique_grimrok_cleaver"
		T.expect(#Upgrade.cost(named, 7).materials).toBe(1)
		T.expect(#Upgrade.cost(named, 8).materials).toBe(2)
	end)

	T.it("+0 → +1 always succeeds", function()
		local rng = Rng.new(1)
		for _ = 1, 200 do
			T.expect(Upgrade.attempt(item(1, 0), false, rng).success).toBe(true)
		end
	end)

	T.it("failure drops one level, protection keeps it, +0 never goes lower", function()
		local rng = Rng.new(2)
		local sawFail, sawProtected = false, false
		for _ = 1, 400 do
			local r = Upgrade.attempt(item(1, 8), false, rng)
			if not r.success then
				sawFail = true
				T.expect(r.to).toBe(7)
			else
				T.expect(r.to).toBe(9)
			end
			local p = Upgrade.attempt(item(1, 8), true, rng)
			if not p.success then
				sawProtected = true
				T.expect({ p.to, p.protected }).toEqual({ 8, true })
			end
		end
		T.expect(sawFail and sawProtected).toBe(true)
	end)

	T.it("success rate matches the chance", function()
		local rng = Rng.new(3)
		local ok = 0
		for _ = 1, 20000 do
			if Upgrade.attempt(item(1, 4), false, rng).success then
				ok += 1
			end
		end
		T.expect(ok / 20000).toBeNear(0.6, 0.02)
	end)

	T.it("max level is +9", function()
		T.expect(Upgrade.canUpgrade(item(1, 8))).toBe(true)
		T.expect(Upgrade.canUpgrade(item(1, 9))).toBe(false)
		T.expect(Upgrade.statMultiplier(9)).toBeNear(1.54)
	end)
end)

T.describe("Dismantle", function()
	T.it("materials by rarity", function()
		local rng = Rng.new(4)
		for _ = 1, 100 do
			local common = Dismantle.roll(item(1, 0), rng)
			T.expect(common[1].id).toBe("essence_dust")
			T.expect(common[1].n).toBeBetween(1, 2)
			local unique = Dismantle.roll(item(2, 0), rng)
			T.expect(unique[1].id).toBe("essence_dust")
			T.expect(unique[1].n).toBeBetween(2, 4)
			local heroic = Dismantle.roll(item(3, 0), rng)
			T.expect(heroic[1].id).toBe("essence_shard")
			T.expect(heroic[1].n).toBeBetween(1, 3)
			local legendary = Dismantle.roll(item(4, 0), rng)
			T.expect(legendary[1].id).toBe("essence_crystal")
			T.expect(legendary[1].n).toBeBetween(1, 2)
			T.expect(legendary[2]).toEqual({ id = "legend_core", n = 1 })
			local mythic = Dismantle.roll(item(5, 0), rng)
			T.expect(mythic[1].id).toBe("essence_crystal")
			T.expect(mythic[1].n).toBeBetween(2, 3)
			T.expect(mythic[2]).toEqual({ id = "legend_core", n = 2 })
		end
	end)

	T.it("unique gives a shard about 25 %, heroic a crystal about 20 % of the time", function()
		local rng = Rng.new(5)
		for _, case in { { 2, "essence_shard", 0.25 }, { 3, "essence_crystal", 0.2 } } do
			local hits = 0
			for _ = 1, 5000 do
				for _, m in Dismantle.roll(item(case[1] :: number, 0), rng) do
					if m.id == case[2] then
						hits += 1
					end
				end
			end
			T.expect(hits / 5000).toBeNear(case[3] :: number, 0.03)
		end
	end)

	T.it("preview lists the rarity's ranges (chance drops from 0)", function()
		T.expect(Dismantle.preview(item(3, 0))).toEqual({
			{ id = "essence_shard", min = 1, max = 3 },
			{ id = "essence_crystal", min = 0, max = 1 },
		})
	end)

	T.it("upgrades refund half of the spent essences", function()
		-- +1..+3 dust 2+4+6 = 12 -> 6; +4 shard 4 -> 2
		local refund = Dismantle.upgradeRefund(item(1, 4))
		T.expect(refund).toEqual({ { id = "essence_dust", n = 6 }, { id = "essence_shard", n = 2 } })
	end)

	T.it("a crafted Legendary / Mythic gives no Legend Core back (owner 2026-12-11)", function()
		local rng = Rng.new(7)
		for _, rarity in { Rarities.LEGENDARY, Rarities.MYTHIC } do
			local dropped = item(rarity, 0)
			local crafted = item(rarity, 0)
			crafted.cr = true
			local function cores(list: { any }): number
				local n = 0
				for _, m in list do
					if m.id == "legend_core" then
						n += m.n or m.max
					end
				end
				return n
			end
			T.expect(cores(Dismantle.roll(dropped, rng)) > 0).toBe(true)
			T.expect(cores(Dismantle.roll(crafted, rng))).toBe(0)
			T.expect(cores(Dismantle.preview(crafted))).toBe(0)
			-- every recipe of the rarity costs at least one Legend Core, so craft -> dismantle never makes one
			for _, recipe in Crafting.list do
				if recipe.rarity == rarity then
					local spent = 0
					for _, m in recipe.materials do
						if m.id == "legend_core" then
							spent += m.n
						end
					end
					T.expect({ recipe.id, spent >= 1 }).toEqual({ recipe.id, true })
				end
			end
		end
	end)

	T.it("only equipment can be dismantled", function()
		T.expect(Dismantle.canDismantle(item(1, 0))).toBe(true)
		T.expect(Dismantle.canDismantle(ItemRoll.makeStack("essence_dust", 5, "y"))).toBe(false)
	end)
end)

T.describe("Economy data", function()
	T.it("sell price follows DESIGN §18 (S31: the item value, weapon slotMul 1)", function()
		T.expect(ItemRoll.sellPrice(item(1, 0, 50))).toBe(400)
		T.expect(ItemRoll.sellPrice(item(4, 0, 50))).toBe(50 * 8 * 15) -- 2026-12-10: 8 x ilvl x sellMul
		T.expect(ItemRoll.sellPrice(item(5, 0, 50))).toBe(50 * 8 * 40)
		T.expect(ItemRoll.sellPrice(item(5, 0, 50)) > ItemRoll.sellPrice(item(4, 0, 50))).toBe(true)
	end)

	T.it("shops sell existing items with a price", function()
		for id, shop in Shops.byId do
			for _, entry in shop.entries do
				local def = Items.get(entry.item)
				if not def then
					error(`{id}: unknown item {entry.item}`)
				end
				local price = ItemValue.buyPrice(entry, shop, 1)
				if price <= 0 then
					error(`{id}: {entry.item} has no price`)
				end
			end
		end
		T.expect(#Shops.byId.healer.entries).toBe(15)
	end)

	T.it("every NPC is localized and its shop exists", function()
		for _, npc in Npcs.list do
			T.expect(en[npc.nameKey] ~= nil).toBe(true)
			T.expect(en[npc.greetingKey] ~= nil).toBe(true)
			if table.find(npc.services, "shop") then
				T.expect(Shops.get(npc.shop or "") ~= nil).toBe(true)
			end
		end
	end)

	T.it("a Unique and a Heroic recipe per equipment base and tier, using existing materials", function()
		-- 39 bases x 21 tiers, mage weapons (3 bases) once per element (+2 each); x2 rarities (owner 2026-12-10)
		local low = 0
		for _, recipe in Crafting.list do
			if recipe.rarity <= Rarities.HEROIC then
				low += 1
			end
		end
		T.expect(low).toBe(2 * (39 * 21 + 3 * 21 * 2))
		for _, recipe in Crafting.list do
			T.expect(Items.get(recipe.item) ~= nil).toBe(true)
			T.expect(recipe.rarity >= Rarities.UNIQUE and recipe.rarity <= Rarities.MYTHIC).toBe(true)
			for _, material in recipe.materials do
				T.expect(Items.get(material.id) ~= nil).toBe(true)
			end
		end
	end)

	T.it(
		"Legendary recipes from tier 10, Mythic only chest armour from tier 20 and the named chest armours (owner 2026-12-11)",
		function()
			local legendary, mythic, named = 0, 0, 0
			for _, recipe in Crafting.list do
				if recipe.rarity == Rarities.LEGENDARY then
					legendary += 1
					T.expect(recipe.level >= 10).toBe(true)
					T.expect(string.sub(recipe.id, 1, 2)).toBe("l:")
				elseif recipe.rarity == Rarities.MYTHIC then
					mythic += 1
					T.expect(recipe.slot).toBe("armor")
					T.expect(string.sub(recipe.id, 1, 2)).toBe("m:")
					if recipe.named then
						named += 1
						T.expect(Items.get(recipe.item).fixedBonuses ~= nil).toBe(true)
					else
						T.expect(recipe.level >= 20).toBe(true)
					end
					-- Star Metal and Legend Cores in every Mythic recipe
					local ids = {}
					for _, m in recipe.materials do
						ids[m.id] = true
					end
					T.expect(ids.rare_starmetal == true and ids.legend_core == true).toBe(true)
				end
				if recipe.rarity >= Rarities.LEGENDARY then
					T.expect(#recipe.materials <= 4).toBe(true)
					-- dearer than the Heroic recipe of the same item
					local heroic = Crafting.get("h:" .. string.sub(recipe.id, 3))
					if heroic then
						T.expect(recipe.gold > heroic.gold * 5).toBe(true)
					end
				end
			end
			T.expect(legendary > 0 and mythic > 0).toBe(true)
			T.expect(named).toBe(4) -- Morvane's shroud and Crypt Warden's Plate (lochy-R01), Hrimvald's mantle and robe
		end
	)

	T.it("Legendary / Mythic chest armour never drops (owner 2026-12-11)", function()
		local rng = Rng.new(7)
		for _ = 1, 4000 do
			local loot = Loot.rollMonsterLoot("frozenKnight", "elite2", 90, rng, { classId = "Warrior" })
			for _, drop in loot.items do
				T.expect(Loot.isCraftOnly(drop.defId, drop.rarity)).toBe(false)
			end
		end
		for _, boss in LootTables.bosses do
			for _ = 1, 400 do
				local drop = Loot.rollBossItem(boss, 30, "Mage", rng)
				T.expect(drop == nil or not Loot.isCraftOnly(drop.defId, drop.rarity)).toBe(true)
			end
		end
		T.expect(Loot.isCraftOnly("armor_heavy_50", Rarities.LEGENDARY)).toBe(true)
		T.expect(Loot.isCraftOnly("armor_heavy_50", Rarities.HEROIC)).toBe(false)
		T.expect(Loot.isCraftOnly("helmet_heavy_50", Rarities.MYTHIC)).toBe(false)
	end)

	T.it("no NPC sells ore (owner 2026-12-10)", function()
		for _, shop in Shops.byId do
			for _, entry in shop.entries do
				T.expect(string.sub(entry.item, 1, 4) == "ore_").toBe(false)
			end
		end
	end)

	T.it("a Heroic recipe costs more than its Unique and dismantling never pays its essence back", function()
		for _, recipe in Crafting.list do
			if recipe.rarity ~= Rarities.HEROIC then
				continue
			end
			local plain = Crafting.get(string.sub(recipe.id, #Crafting.HEROIC_PREFIX + 1)) :: Crafting.Recipe
			T.expect(recipe.gold > plain.gold).toBe(true)
			local shards = 0
			for _, m in recipe.materials do
				shards += if m.id == "essence_shard" then m.n elseif m.id == "essence_crystal" then 8 * m.n else 0
			end
			-- a Heroic dismantles into 1-3 shards and 20 % of a crystal (~3.6 shards)
			T.expect(shards > 3.6).toBe(true)
		end
		T.expect(Crafting.oreFor(1)).toBe("ore_copper")
		T.expect(Crafting.oreFor(100)).toBe("ore_adamantite")
	end)
end)

return nil
