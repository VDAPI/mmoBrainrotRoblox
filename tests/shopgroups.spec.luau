--!strict
-- FIX 2026-10-14: groups of the shop's Buy view (Logic/ShopGroups): every entry of every shop in exactly one known
-- group, groups in ORDER, the class vendor's tiers ascending inside a group, and a header text for every group.

local Test = require("./Test")
local ItemValue = require("../src/shared/Logic/ItemValue")
local Items = require("../src/shared/Data/Items")
local Pl = require("../src/shared/Data/Localization/pl")
local En = require("../src/shared/Data/Localization/en")
local ShopGroups = require("../src/shared/Logic/ShopGroups")
local Shops = require("../src/shared/Data/Shops")

local describe, it, expect = Test.describe, Test.it, Test.expect

local function shopList(): { Shops.ShopDef }
	local list: { Shops.ShopDef } = {}
	for _, shop in Shops.byId do
		table.insert(list, shop)
	end
	table.sort(list, function(a, b)
		return a.id < b.id
	end)
	return list
end

describe("ShopGroups", function()
	it("puts every entry in exactly one group, groups in ORDER", function()
		for _, shop in shopList() do
			local groups = ShopGroups.group(shop.entries)
			local count = 0
			local lastOrder = 0
			for _, group in groups do
				local order = table.find(ShopGroups.ORDER, group.kind)
				expect({ shop = shop.id, group = group.id, known = order ~= nil }).toEqual({
					shop = shop.id,
					group = group.id,
					known = true,
				})
				expect((order :: number) >= lastOrder).toBe(true)
				-- weapons: a bar per type or element; armour: a bar per weight where a shop sells two (2026-12-15)
				expect(order == lastOrder and group.kind ~= "weapon" and group.kind ~= "armor").toBe(false)
				lastOrder = order :: number
				expect(#group.entries > 0).toBe(true)
				count += #group.entries
			end
			expect({ shop = shop.id, n = count }).toEqual({ shop = shop.id, n = #shop.entries })
		end
	end)

	it("sorts kinds of item into their groups", function()
		expect(ShopGroups.of(Items.get("potion_hp_1"))).toBe("potion")
		expect(ShopGroups.of(Items.get("pickaxe"))).toBe("tool")
		expect(ShopGroups.of(Items.get("ore_iron"))).toBe("material")
		expect(ShopGroups.of(Items.get("scroll_oblivion"))).toBe("scroll")
		expect(ShopGroups.of(Items.get("sword1h_5"))).toBe("weapon")
		expect(ShopGroups.of(nil)).toBe("other")
	end)

	it("lists a class vendor's group by tier, weapons first", function()
		local shop = Shops.get("vendor_warrior")
		assert(shop, "vendor_warrior")
		local groups = ShopGroups.group(shop.entries)
		expect(groups[1].kind).toBe("weapon")
		for _, group in groups do
			local last = 0
			for _, entry in group.entries do
				local level = entry.level or 0
				expect(level >= last).toBe(true)
				last = level
			end
		end
	end)

	it("splits weapons into one bar per type, two-handed first", function()
		local shop = Shops.get("vendor_warrior")
		assert(shop, "vendor_warrior")
		local seen: { [string]: boolean } = {}
		local sawOneHanded = false
		for _, group in ShopGroups.group(shop.entries) do
			if group.kind ~= "weapon" then
				continue
			end
			local wt = group.weaponType :: string
			expect(seen[wt] == nil).toBe(true)
			seen[wt] = true
			if group.twoHanded then
				expect(sawOneHanded).toBe(false)
			else
				sawOneHanded = true
			end
			for _, entry in group.entries do
				local def = Items.get(entry.item)
				assert(def and def.weapon, entry.item)
				expect(def.type).toBe(wt)
				expect(def.weapon.twoHanded == true).toBe(group.twoHanded == true)
			end
			local key, args = ShopGroups.title(group)
			expect((Pl :: any)[key] ~= nil and (En :: any)[key] ~= nil).toBe(true)
			expect((Pl :: any)[(args :: any).type] ~= nil).toBe(true)
		end
		expect(seen.sword1h and seen.sword2h).toBe(true)
	end)

	it("has a header in both languages for every group", function()
		for _, id in ShopGroups.ORDER do
			local key = `shop.group.{id}`
			expect({ key = key, pl = (Pl :: any)[key] ~= nil, en = (En :: any)[key] ~= nil }).toEqual({
				key = key,
				pl = true,
				en = true,
			})
		end
	end)

	-- 2026-12-15 (audit of the class vendors)
	it("splits the Cleric's armour into a heavy and a light bar with every piece", function()
		local shop = Shops.get("vendor_cleric")
		assert(shop, "vendor_cleric")
		local weights: { string } = {}
		for _, group in ShopGroups.group(shop.entries) do
			expect(group.id ~= "helmet" and group.id ~= "boots").toBe(true)
			if not group.weight then
				continue
			end
			table.insert(weights, group.weight :: string)
			local slots: { [string]: boolean } = {}
			for _, entry in group.entries do
				local def = Items.get(entry.item)
				assert(def and def.type, entry.item)
				expect(string.sub(def.type, -#group.weight) == group.weight).toBe(true)
				slots[def.slot :: string] = true
			end
			expect(slots.helmet and slots.armor and slots.gloves and slots.boots).toBe(true)
			local key = ShopGroups.title(group)
			expect((Pl :: any)[key] ~= nil and (En :: any)[key] ~= nil).toBe(true)
			local info = ShopGroups.info(group) :: string
			expect((Pl :: any)[info] ~= nil and (En :: any)[info] ~= nil).toBe(true)
		end
		expect(weights).toEqual({ "heavy", "light" })
		-- one weight only (the Warrior): the pieces keep their own groups
		local warrior = Shops.get("vendor_warrior")
		assert(warrior, "vendor_warrior")
		local ids: { [string]: boolean } = {}
		for _, group in ShopGroups.group(warrior.entries) do
			ids[group.id] = true
		end
		expect(ids.helmet and ids.armor and ids.gloves and ids.boots).toBe(true)
	end)

	it("gives each of the Mage's elements a weapon bar of its own", function()
		local shop = Shops.get("vendor_mage")
		assert(shop, "vendor_mage")
		local elements: { string } = {}
		for _, group in ShopGroups.group(shop.entries) do
			if group.kind ~= "weapon" then
				continue
			end
			table.insert(elements, group.element :: string)
			for _, entry in group.entries do
				expect(entry.el).toBe(group.element)
			end
			local key, args = ShopGroups.title(group)
			expect((Pl :: any)[key] ~= nil and (En :: any)[key] ~= nil).toBe(true)
			expect((Pl :: any)[(args :: any).element] ~= nil).toBe(true)
		end
		expect(elements).toEqual({ "fire", "ice", "lightning" })
	end)

	it("shows by default the player's tier and the next one", function()
		local shop = Shops.get("vendor_warrior")
		assert(shop, "vendor_warrior")
		local function tiers(level: number): { number }
			local seen: { [number]: boolean } = {}
			local out: { number } = {}
			for _, group in ShopGroups.group(shop.entries) do
				for _, entry in ShopGroups.near(group.entries, level) do
					local tier = entry.level :: number
					if not seen[tier] then
						seen[tier] = true
						table.insert(out, tier)
					end
				end
			end
			table.sort(out)
			return out
		end
		expect(tiers(37)).toEqual({ 35, 45 })
		expect(tiers(45)).toEqual({ 45, 55 })
		expect(tiers(1)).toEqual({ 5 })
		expect(tiers(100)).toEqual({ 95 })
	end)

	it("marks upgrades and picks one per slot", function()
		local shop = Shops.get("vendor_warrior")
		assert(shop, "vendor_warrior")
		local function entry(key: string): Shops.Entry
			for _, e in shop.entries do
				if (e.key or e.item) == key then
					return e
				end
			end
			error(key)
		end
		local function worn(key: string): any
			local item = ItemValue.entryItem(entry(key)) :: any
			item.uid = `worn:{key}`
			return item
		end
		local equipment = {
			weapon = worn("sword1h_35"),
			offhand = worn("shield_35"),
			helmet = worn("helmet_heavy_35"),
			armor = worn("armor_heavy_35"),
			gloves = worn("gloves_heavy_35"),
			boots = worn("boots_heavy_35"),
		}
		local near: { Shops.Entry } = {}
		for _, group in ShopGroups.group(shop.entries) do
			for _, e in ShopGroups.near(group.entries, 37) do
				table.insert(near, e)
			end
		end
		local at37 = ShopGroups.upgrades(near, { class = "Warrior", level = 37, equipment = equipment })
		expect(at37.marks["helmet_heavy_35"]).toBe("same")
		expect(at37.marks["helmet_heavy_45"]).toBe(nil) -- level 45: not yet
		expect(at37.marks["sword1h_35"]).toBe("same")
		for _, e in at37.set do
			expect(e.item ~= "helmet_heavy_35").toBe(true)
		end
		local at45 = ShopGroups.upgrades(near, { class = "Warrior", level = 45, equipment = equipment })
		expect(at45.marks["helmet_heavy_45"]).toBe("up")
		local slots: { [string]: boolean } = {}
		for _, e in at45.set do
			local slot = (Items.get(e.item) :: any).slot
			expect(slots[slot]).toBe(nil)
			slots[slot] = true
		end
		expect(slots.helmet and slots.armor and slots.gloves and slots.boots and slots.weapon).toBe(true)
		-- nothing worn: every slot, no off-hand when the weapon picked is two-handed
		local bare = ShopGroups.upgrades(near, { class = "Warrior", level = 37, equipment = {} })
		local twoHanded = false
		local hasOffhand = false
		for _, e in bare.set do
			local def = Items.get(e.item) :: any
			if def.slot == "weapon" then
				twoHanded = def.weapon.twoHanded == true
			elseif def.slot == "offhand" then
				hasOffhand = true
			end
		end
		expect(twoHanded and hasOffhand).toBe(false)
		-- another class: no marks
		local other = ShopGroups.upgrades(near, { class = "Mage", level = 37, equipment = {} })
		expect(next(other.marks)).toBe(nil)
	end)
end)
