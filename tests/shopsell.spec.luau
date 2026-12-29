--!strict
-- Shop audit 2026-12-15 (Logic/ShopSell): the buyback keeps valuable items, the junk preview, the 5-minute refund.
local fs = require("@lune/fs")

local ItemRoll = require("../src/shared/Logic/ItemRoll")
local ItemValue = require("../src/shared/Logic/ItemValue")
local Rarities = require("../src/shared/Data/Rarities")
local Rng = require("../src/shared/Logic/Rng")
local ShopSell = require("../src/shared/Logic/ShopSell")
local Shops = require("../src/shared/Data/Shops")
local T = require("./Test")
local Tidy = require("../src/shared/Logic/Tidy")
local TooltipModel = require("../src/shared/Logic/TooltipModel")

local function gear(uid: string, rarity: number, up: number?, bound: boolean?): any
	local item: any = ItemRoll.rollItem("sword1h_45", 45, rarity, Rng.new(3), uid)
	item.up = up or 0
	item.bound = bound == true
	return item
end

T.describe("ShopSell (shop audit 2026-12-15)", function()
	T.it("junk never pushes a valuable item out of the buyback", function()
		local list: { ShopSell.Sold } = {}
		list = ShopSell.pushSold(list, { item = gear("legend", Rarities.LEGENDARY), price = 8400, at = 0 }, 3)
		list = ShopSell.pushSold(list, { item = gear("plus", Rarities.COMMON, 5), price = 900, at = 0 }, 3)
		for i = 1, 12 do
			list = ShopSell.pushSold(list, { item = gear(`junk{i}`, Rarities.COMMON), price = 10, at = 0 }, 3)
		end
		T.expect(#list).toBe(3)
		T.expect(list[1].item.uid).toBe("junk12")
		local ordered = ShopSell.ordered(list)
		T.expect({ ordered[1].item.uid, ordered[2].item.uid, ordered[3].item.uid })
			.toEqual({ "plus", "legend", "junk12" })
		-- only valuable items left: the oldest goes
		local full: { ShopSell.Sold } = {}
		for i = 1, 4 do
			full = ShopSell.pushSold(full, { item = gear(`v{i}`, Rarities.HEROIC), price = 1, at = 0 }, 3)
		end
		T.expect(#full).toBe(3)
		T.expect(full[3].item.uid).toBe("v2")
	end)

	T.it("buyback lasts 24 hours, a refund 5 minutes", function()
		local list = { { at = 0 }, { at = 100 } }
		T.expect(#ShopSell.live(list, Shops.BUYBACK_SECONDS, Shops.BUYBACK_SECONDS)).toBe(1)
		T.expect(#ShopSell.live(list, 50, Shops.REFUND_SECONDS)).toBe(2)
		T.expect(#ShopSell.live(list, 100 + Shops.REFUND_SECONDS, Shops.REFUND_SECONDS)).toBe(0)
	end)

	T.it("junk: plain gear and sell-only parts ticked, upgraded and bound gear listed unticked", function()
		local inv: { [string]: any } = {
			["1"] = gear("a", Rarities.COMMON),
			["2"] = gear("b", Rarities.UNIQUE, 3),
			["3"] = gear("c", Rarities.COMMON, 0, true),
			["4"] = gear("d", Rarities.HEROIC),
			["5"] = ItemRoll.makeStack("potion_hp_1", 5, "e"),
		}
		local locked = gear("f", Rarities.COMMON)
		locked.locked = true
		inv["6"] = locked
		local parts = {}
		for id in require("../src/shared/Data/Items").byId do
			if ShopSell.sellOnly(id) then
				table.insert(parts, id)
			end
		end
		T.expect(#parts > 0).toBe(true)
		inv["7"] = ItemRoll.makeStack(parts[1], 3, "g")
		local seen: { [string]: boolean } = {}
		for _, junk in ShopSell.junk(inv) do
			seen[junk.key] = junk.on
		end
		T.expect(seen).toEqual({ ["1"] = true, ["2"] = false, ["3"] = false, ["7"] = true })
		-- a sell-only part has no other use in its tooltip
		T.expect(TooltipModel.usage(parts[1]) == nil or #(TooltipModel.usage(parts[1]) :: any).alchemy == 0).toBe(true)
	end)

	T.it("refund: an unworn item by uid, a stack by the bought amount", function()
		local sword = gear("s1", Rarities.COMMON)
		local inv: { [string]: any } = { ["4"] = sword, ["9"] = ItemRoll.makeStack("potion_hp_1", 7, "p1") }
		local bought = { uid = "s1", id = "sword1h_45", n = 1, price = 500, at = 0 }
		T.expect(ShopSell.refundable(bought, inv)).toBe("4")
		sword.bound = true
		T.expect(ShopSell.refundable(bought, inv)).toBeNil()
		local potions = { uid = "p2", id = "potion_hp_1", n = 7, price = 70, at = 0 }
		T.expect(ShopSell.refundable(potions, inv)).toBe("9")
		inv["9"].n = 6
		T.expect(ShopSell.refundable(potions, inv)).toBeNil()
	end)

	T.it("gear for a later level is sold ahead and no quick sale takes it (owner 2026-12-29)", function()
		local src = fs.readFile("src/server/Services/ShopService.luau")
		local buy = assert(string.match(src, "local function buy%(.-\nend\n"))
		T.expect(string.find(buy, "shop.error.level", 1, true)).toBe(nil)
		T.expect(string.find(buy, "char.level <", 1, true)).toBe(nil)
		local inv: any = { ["1"] = gear("later", Rarities.COMMON) }
		T.expect(Tidy.sellPlan(inv, Rarities.COMMON, 3).count).toBe(0)
		T.expect(Tidy.sellPlan(inv, Rarities.COMMON, 60).count).toBe(1)
		T.expect(ShopSell.junk(inv, 3)[1].on).toBe(false)
		-- a price per level never falls under the level the goods are meant for
		local scroll: any = { item = "scroll_skillreset", pricePerLevel = 400, level = 20 }
		T.expect(ItemValue.buyPrice(scroll, nil, 1)).toBe(8000)
		T.expect(ItemValue.buyPrice(scroll, nil, 30)).toBe(12000)
	end)
end)

return nil
