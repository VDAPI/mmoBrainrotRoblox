--!strict
local Auction = require("../src/shared/Logic/Auction")
local AuctionRow = require("../src/shared/Logic/AuctionRow")
local Config = require("../src/shared/Config")
local ItemName = require("../src/shared/Logic/ItemName")
local Items = require("../src/shared/Data/Items")
local Mail = require("../src/shared/Logic/Mail")
local Market = require("../src/shared/Data/Market")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")
local T = require("./Test")

local function item(id: string, n: number?): any
	return { uid = "u1", id = id, rarity = 3, ilvl = 10, bonuses = {}, up = 0, bound = false, n = n or 1 }
end

local function listing(): Auction.Listing
	return {
		id = "L1",
		sellerUserId = 1,
		sellerCharId = "c1",
		sellerName = "Seller",
		item = item("sword1h_1"),
		price = 1000,
		deposit = 10,
		category = "weapon",
		createdAt = 0,
		expiresAt = 100,
		status = "active",
	}
end

T.describe("Auction rules", function()
	T.it("deposit, fee and payout", function()
		T.expect(Auction.deposit(1000)).toBe(10)
		T.expect(Auction.deposit(5)).toBe(1)
		T.expect(Auction.fee(1000)).toBe(50)
		T.expect(Auction.payout(1000, 10)).toBe(960)
	end)

	T.it("validates listings", function()
		local def = Items.get("sword1h_1") :: any
		T.expect((Auction.validateListing(item("sword1h_1"), def, 100, 24, 0, 1000))).toBe(true)
		local bound = item("sword1h_1")
		bound.bound = true
		T.expect({ Auction.validateListing(bound, def, 100, 24, 0, 1000) }).toEqual({ false, "auction.error.bound" })
		T.expect({ Auction.validateListing(item("sword1h_1"), def, 0, 24, 0, 1000) })
			.toEqual({ false, "auction.error.price" })
		T.expect({ Auction.validateListing(item("sword1h_1"), def, 100, 12, 0, 1000) })
			.toEqual({ false, "error.badRequest" })
		T.expect({ Auction.validateListing(item("sword1h_1"), def, 100, 48, 20, 1000) })
			.toEqual({ false, "auction.error.limit" })
		T.expect({ Auction.validateListing(item("sword1h_1"), def, 100000, 48, 0, 5) })
			.toEqual({ false, "auction.error.deposit" })
	end)

	T.it("S121: VIP fee fixed on the listing and more listings", function()
		T.expect(Auction.fee(1000)).toBe(50)
		T.expect(Auction.payout(1000, 10)).toBe(960)
		T.expect(Auction.feePctFor(false)).toBe(Market.Auction.feePct)
		T.expect(Auction.feePctFor(true)).toBe(Market.Auction.feePct) -- AUD-sklep: VIP pays the same fee
		T.expect(Auction.fee(1000, 2.5)).toBe(25)
		T.expect(Auction.payout(1000, 10, 2.5)).toBe(985)
		T.expect(Auction.fee(999, 2.5)).toBe(24)
		T.expect(Auction.maxListingsFor(false)).toBe(20)
		T.expect(Auction.maxListingsFor(true)).toBe(25)
		local def = Items.get("sword1h_1") :: any
		T.expect((Auction.validateListing(item("sword1h_1"), def, 100, 24, 20, 1000, 25))).toBe(true)
		T.expect({ Auction.validateListing(item("sword1h_1"), def, 100, 24, 25, 1000, 25) })
			.toEqual({ false, "auction.error.limit" })
	end)

	T.it("every item falls into a known category", function()
		for id, def in Items.byId do
			local category = Auction.categoryOf(def :: any)
			if not Market.getCategory(category) then
				error(`{id} -> {category}`)
			end
		end
		T.expect(Auction.categoryOf(Items.get("sword1h_1") :: any)).toBe("weapon")
		T.expect(Auction.categoryOf(Items.get("potion_hp_1") :: any)).toBe("consumable")
		T.expect(Auction.categoryOf(Items.get("essence_dust") :: any)).toBe("material")
	end)

	T.it("index keys sort by price", function()
		T.expect(Auction.indexKey(99, "b") < Auction.indexKey(100, "a")).toBe(true)
		T.expect(Auction.indexKey(100, "a") < Auction.indexKey(100, "b")).toBe(true)
	end)

	T.it("filters summaries", function()
		local l = listing()
		local s = Auction.summary(l, Items.get("sword1h_1") :: any, ItemName.searchText("sword1h_1"))
		T.expect(Auction.matches(s, {}, 50)).toBe(true)
		T.expect(Auction.matches(s, {}, 100)).toBe(false) -- expired
		T.expect(Auction.matches(s, { rarity = 4 }, 50)).toBe(false)
		T.expect(Auction.matches(s, { minLevel = s.l + 1 }, 50)).toBe(false)
		local name = ItemName.fold(ItemName.get("pl", "sword1h_1", nil))
		T.expect(Auction.matches(s, { text = string.sub(name, 1, 3) }, 50)).toBe(true)
		T.expect(Auction.matches(s, { text = "zzzz" }, 50)).toBe(false)
	end)

	T.it("a listing can be bought once", function()
		local l = listing()
		T.expect({ Auction.buy(l, 1, "Self", 50) }).toEqual({ false, "auction.error.own" })
		T.expect((Auction.buy(l, 2, "Buyer", 50))).toBe(true)
		T.expect(l.status).toBe("sold")
		T.expect({ Auction.buy(l, 3, "Late", 50) }).toEqual({ false, "auction.error.sold" })
		T.expect({ Auction.cancel(l, 1, "c1", 50) }).toEqual({ false, "auction.error.sold" })
		T.expect({ Auction.expire(l, 200) }).toEqual({ false, "auction.error.gone" })
	end)

	T.it("expired listings cannot be bought and expire once", function()
		local l = listing()
		T.expect({ Auction.buy(l, 2, "Buyer", 100) }).toEqual({ false, "auction.error.expired" })
		T.expect({ Auction.expire(l, 50) }).toEqual({ false, "auction.error.notExpired" })
		T.expect((Auction.expire(l, 100))).toBe(true)
		T.expect((Auction.expire(l, 100))).toBe(false)
	end)

	T.it("only the seller's character cancels", function()
		local l = listing()
		T.expect({ Auction.cancel(l, 1, "other", 10) }).toEqual({ false, "auction.error.notYours" })
		T.expect((Auction.cancel(l, 1, "c1", 10))).toBe(true)
	end)

	T.it("price history keeps the last entries", function()
		local history = nil
		for i = 1, 25 do
			history = Auction.pushHistory(history, i)
		end
		T.expect(#(history :: any)).toBe(Market.Auction.historySize)
		T.expect(Auction.average(history)).toBe(16) -- 6..25
		T.expect(Auction.average(nil)).toBe(nil)
	end)

	T.it("category names are localized", function()
		for _, category in Market.categories do
			T.expect(en[category.nameKey] ~= nil and pl[category.nameKey] ~= nil).toBe(true)
		end
	end)
end)

T.describe("Auction v2 (2026-12-15)", function()
	T.it("P2: equipment is indexed per level band, a level filter reads only its bands", function()
		local band = Market.Auction.levelBand
		T.expect(Auction.bandOf(1)).toBe(1)
		T.expect(Auction.bandOf(band)).toBe(1)
		T.expect(Auction.bandOf(band + 1)).toBe(2)
		T.expect(Auction.bandOf(0)).toBe(1)
		T.expect(Auction.bandOf(100000)).toBe(Auction.bandOf(Config.MaxLevel))
		T.expect(Auction.shardOf("weapon", 34)).toBe(`weapon_{Auction.bandOf(34)}`)
		T.expect(Auction.shardOf("material", 34)).toBe("material")
		T.expect(Auction.shardsFor("material", 1, 50)).toEqual({ "material" })
		T.expect(Auction.shardsFor("armor", 25, 31)).toEqual({ "armor_3", "armor_4" })
		T.expect(#Auction.allShards("weapon")).toBe(math.ceil(Config.MaxLevel / band))
		T.expect(#Auction.shardsFor("weapon", 40, 30)).toBe(0)
		-- every banded category is equipment, every listing's shard is among the category's shards
		for _, category in Market.categories do
			if category.banded then
				T.expect(category.slots ~= nil).toBe(true)
			end
			for _, level in { 1, 9, 10, 11, 55, Config.MaxLevel } do
				T.expect(table.find(Auction.allShards(category.id), Auction.shardOf(category.id, level)) ~= nil)
					.toBe(true)
			end
		end
	end)

	T.it("P5: results sort by the price of one piece", function()
		local function s(id: string, p: number, n: number): any
			return { id = id, p = p, n = n }
		end
		local list = { s("a", 20, 1), s("b", 500, 50), s("c", 100, 20), s("d", 20, 2) }
		Auction.sort(list, false)
		-- c 5 a piece; b and d 10 a piece (the cheaper whole first); a 20
		T.expect({ list[1].id, list[2].id, list[3].id, list[4].id }).toEqual({ "c", "d", "b", "a" })
		Auction.sort(list, true)
		T.expect({ list[1].id, list[4].id }).toEqual({ "a", "c" })
	end)

	T.it("P5: part of a stack of materials, the rest stays listed", function()
		local l = listing()
		l.category = "material"
		l.item = item("essence_dust", 50)
		l.price = 505
		T.expect(Auction.canBuyPart("material", 50, 505)).toBe(true)
		T.expect(Auction.canBuyPart("weapon", 50, 505)).toBe(false)
		T.expect(Auction.canBuyPart("material", 50, 49)).toBe(false) -- under 1 gold a piece
		T.expect(Auction.canBuyPart("material", 1, 49)).toBe(false)
		T.expect(Auction.partPrice(505, 50, 10)).toBe(101) -- 101.0
		T.expect(Auction.partPrice(505, 50, 1)).toBe(11) -- 10.1 up
		local ok, err, cost = Auction.buyPart(l, 2, 10, 1)
		T.expect({ ok, err, cost }).toEqual({ true, nil, 101 })
		T.expect({ l.price, l.item.n, l.status }).toEqual({ 404, 40, "active" })
		-- the whole rest is not a part, nor 0, nor the seller's own
		T.expect((Auction.buyPart(l, 2, 40, 1))).toBe(false)
		T.expect((Auction.buyPart(l, 2, 0, 1))).toBe(false)
		T.expect(select(2, Auction.buyPart(l, 1, 5, 1))).toBe("auction.error.own")
		T.expect(select(2, Auction.buyPart(l, 2, 5, 1000))).toBe("auction.error.expired")
		-- every part keeps at least 1 gold for the rest
		for n = 2, 30 do
			for price = n, n * 4 do
				for qty = 1, n - 1 do
					T.expect(price - Auction.partPrice(price, n, qty) >= 1).toBe(true)
				end
			end
		end
	end)

	T.it("P3: history per item and rarity, price warnings", function()
		T.expect(Auction.historyKey("sword1h_1", 4)).toBe("sword1h_1:4")
		local low, high = Market.Auction.priceWarnLowPct, Market.Auction.priceWarnHighPct
		T.expect(Auction.priceWarning(100, 1, nil)).toBe(nil)
		T.expect(Auction.priceWarning(100, 1, 100)).toBe(nil)
		T.expect(Auction.priceWarning(low - 1, 1, 100)).toBe("low")
		T.expect(Auction.priceWarning(low, 1, 100)).toBe(nil)
		T.expect(Auction.priceWarning(high + 1, 1, 100)).toBe("high")
		-- a stack compares its price per piece
		T.expect(Auction.priceWarning(1000, 10, 100)).toBe(nil)
		T.expect(Auction.priceWarning(100, 10, 100)).toBe("low")
	end)

	T.it("P1: the main value, its change against the worn item and the fit", function()
		local sword = item("sword1h_1")
		local main = AuctionRow.mainValue(sword)
		T.expect(main ~= nil and main.kind == "dmg" and main.value > 0).toBe(true)
		local better = table.clone(sword)
		better.up = 5
		better.uid = "u2"
		local mainBetter = AuctionRow.mainValue(better) :: AuctionRow.Main
		T.expect(mainBetter.value > (main :: AuctionRow.Main).value).toBe(true)
		local def = Items.get("sword1h_1") :: any
		local classId = if def.classes then def.classes[1] else "warrior"
		local context = { classId = classId }
		T.expect(AuctionRow.change(better, { weapon = sword }, context :: any))
			.toBe(mainBetter.value - (main :: AuctionRow.Main).value)
		T.expect(AuctionRow.change(better, {}, context :: any)).toBe(nil)
		T.expect(AuctionRow.mainValue(item("essence_dust", 5))).toBe(nil)
		T.expect(AuctionRow.fits("", 10, "mage", 10)).toBe(true)
		T.expect(AuctionRow.fits("warrior,paladin", 10, "mage", 50)).toBe(false)
		T.expect(AuctionRow.fits("warrior,paladin", 10, "paladin", 50)).toBe(true)
		T.expect(AuctionRow.fits(nil, 11, "mage", 10)).toBe(false)
	end)

	T.it("new texts exist in both languages", function()
		for _, key in
			{
				"auction.page.more",
				"auction.forMe",
				"auction.buy.part",
				"auction.soldPartToast",
				"mail.subject.soldPart",
				"auction.sell.lowest",
				"auction.sell.confirm",
				"auction.sell.confirm.warnTitle",
			}
		do
			T.expect({ key, pl[key] ~= nil, en[key] ~= nil }).toEqual({ key, true, true })
		end
	end)
end)

T.describe("Mail rules", function()
	local function parcel(id: string, charId: string?, expiresAt: number?): Mail.Parcel
		return {
			id = id,
			from = "system",
			subjectKey = "mail.subject.admin",
			gold = 5,
			items = {},
			createdAt = 0,
			expiresAt = expiresAt or 1000,
			charId = charId,
		}
	end

	T.it("adds, limits and prunes", function()
		local box = Mail.newBox()
		-- 2026-12-15: game parcels fit up to the hard cap (maxParcels stops only letters from players)
		for i = 1, Market.Mail.maxParcelsGame do
			assert(Mail.add(box, parcel(`p{i}`, nil), 0))
		end
		T.expect({ Mail.add(box, parcel("x", nil), 0) }).toEqual({ false, "mail.error.full" })
		-- audyt-spolecznosc 2026-12-15: a parcel with something in it never vanishes at its term
		T.expect(#Mail.prune(box, 1000)).toBe(0)
		T.expect(Mail.count(box)).toBe(Market.Mail.maxParcelsGame)
	end)

	T.it("character parcels are private, account parcels shared", function()
		local box = Mail.newBox()
		assert(Mail.add(box, parcel("a", "c1"), 0))
		assert(Mail.add(box, parcel("b", nil), 0))
		T.expect(#Mail.visible(box, "c1", 0)).toBe(2)
		T.expect(#Mail.visible(box, "c2", 0)).toBe(1)
		T.expect(Mail.take(box, "a", "c2", 0)).toBe(nil)
		T.expect((Mail.take(box, "a", "c1", 0) :: any).id).toBe("a")
		T.expect(Mail.take(box, "a", "c1", 0)).toBe(nil) -- once only
	end)

	T.it("a parcel of a deleted character belongs to the account", function()
		local box = Mail.newBox()
		assert(Mail.add(box, parcel("gone", "c9"), 0))
		assert(Mail.add(box, parcel("other", "c2"), 0))
		local live = { c1 = true, c2 = true }
		T.expect(#Mail.visible(box, "c1", 0)).toBe(0)
		T.expect(#Mail.visible(box, "c1", 0, live)).toBe(1)
		T.expect(Mail.take(box, "other", "c1", 0, live)).toBe(nil) -- a living character's parcel stays private
		T.expect((Mail.take(box, "gone", "c1", 0, live) :: any).id).toBe("gone")
	end)

	T.it("rejects oversized parcels", function()
		local box = Mail.newBox()
		local big = parcel("big", nil)
		for i = 1, Market.Mail.maxItemsPerParcel + 1 do
			table.insert(big.items, item("essence_dust", i))
		end
		T.expect({ Mail.add(box, big, 0) }).toEqual({ false, "mail.error.tooManyItems" })
	end)

	T.it("a once key adds one parcel, even after it was claimed (S128)", function()
		local box = Mail.newBox()
		local key = "arenaSeason_2026-10_c1"
		local first = parcel("a", nil)
		first.once = key
		T.expect({ Mail.add(box, first, 0) }).toEqual({ true, nil })
		local again = parcel("b", nil)
		again.once = key
		T.expect({ Mail.add(box, again, 0) }).toEqual({ true, nil })
		T.expect(Mail.count(box)).toBe(1)
		T.expect((Mail.take(box, "a", nil, 0) :: any).id).toBe("a")
		T.expect({ Mail.add(box, again, 10) }).toEqual({ true, nil })
		T.expect(Mail.count(box)).toBe(0)
		-- another key goes in; the key is forgotten after ONCE_KEEP
		local other = parcel("c", nil)
		other.once = "arenaSeason_2026-10_c2"
		assert(Mail.add(box, other, 0))
		T.expect(Mail.count(box)).toBe(1)
		Mail.prune(box, Mail.ONCE_KEEP + 1)
		local sent = box.sent or {}
		T.expect(sent[key]).toBeNil()
	end)
end)

T.describe("Mail with shards and a timed title (S125)", function()
	local function parcel(from: string, extra: { [string]: any }?): Mail.Parcel
		local p: any = {
			id = "p",
			from = from,
			subjectKey = "mail.subject.weeklyRank",
			gold = 0,
			items = {},
			createdAt = 0,
			expiresAt = 1000,
			charId = "c1",
		}
		for k, v in extra or {} do
			p[k] = v
		end
		return p
	end
	local TITLE = { id = "weekly_diligent", untilTs = 500 }

	T.it("takes shards and a timed title from the system and admins", function()
		local box = Mail.newBox()
		T.expect({ Mail.add(box, parcel("system", { shards = 100, timedTitle = TITLE }), 0) }).toEqual({ true, nil })
		local admin = parcel("admin", { shards = 25 })
		admin.id = "q"
		T.expect({ Mail.add(box, admin, 0) }).toEqual({ true, nil })
		T.expect(#Mail.visible(box, "c1", 0)).toBe(2)
		T.expect(Mail.isEmpty(parcel("system", { shards = 100 }))).toBe(false)
		T.expect(Mail.isEmpty(parcel("system", { timedTitle = TITLE }))).toBe(false)
		T.expect(Mail.isEmpty(parcel("system"))).toBe(true)
	end)

	T.it("refuses shards and titles from players and malformed values", function()
		local bad = {
			parcel("player", { shards = 10 }),
			parcel("auction", { shards = 10 }),
			parcel("system", { shards = 1.5 }),
			parcel("system", { shards = -1 }),
			parcel("player", { timedTitle = TITLE }),
			parcel("system", { timedTitle = { id = "nothing", untilTs = 5 } }),
			parcel("system", { timedTitle = { id = "wanderer", untilTs = 5 } }),
			parcel("system", { timedTitle = { id = "weekly_diligent" } }),
		}
		local noChar = parcel("system", { timedTitle = TITLE })
		noChar.charId = nil
		table.insert(bad, noChar)
		for i, p in bad do
			T.expect({ i, Mail.add(Mail.newBox(), p, 0) }).toEqual({ i, false, "error.badRequest" })
		end
	end)

	T.it("old parcels without the new fields still work", function()
		local stored = {
			parcels = {
				old = {
					id = "old",
					from = "auction",
					subjectKey = "mail.subject.sold",
					gold = 40,
					items = {},
					createdAt = 0,
					expiresAt = 1000,
				},
			},
		}
		local box = Mail.box(stored)
		T.expect(#Mail.visible(box, "c1", 0)).toBe(1)
		T.expect(Mail.isEmpty(box.parcels.old)).toBe(false)
		T.expect((Mail.take(box, "old", "c1", 0) :: any).gold).toBe(40)
	end)
end)

T.describe("Mail with Arena Tokens and cosmetics (S129)", function()
	local function parcel(from: string, extra: { [string]: any }?): Mail.Parcel
		local p: any = {
			id = "p",
			from = from,
			subjectKey = "mail.subject.bloodMoon",
			gold = 0,
			items = {},
			createdAt = 0,
			expiresAt = 1000,
			charId = "c1",
		}
		for k, v in extra or {} do
			p[k] = v
		end
		return p
	end

	T.it("takes event tokens and earned cosmetics from the system", function()
		local box = Mail.newBox()
		local reward = parcel("system", { tokens = 20, cosmetics = { "frame_bloodmoon" }, shards = 100 })
		T.expect({ Mail.add(box, reward, 0) }).toEqual({ true, nil })
		T.expect(Mail.isEmpty(parcel("system", { tokens = 20 }))).toBe(false)
		T.expect(Mail.isEmpty(parcel("system", { cosmetics = { "frame_bloodmoon" } }))).toBe(false)
		T.expect(Mail.isEmpty(parcel("system", { cosmetics = {} }))).toBe(true)
		local admin = parcel("admin", { tokens = 0 })
		admin.id = "q"
		T.expect({ Mail.add(box, admin, 0) }).toEqual({ true, nil })
	end)

	T.it("refuses tokens and cosmetics from players, without a character or malformed", function()
		local bad = {
			parcel("player", { tokens = 20 }),
			parcel("auction", { tokens = 20 }),
			parcel("system", { tokens = 1.5 }),
			parcel("system", { tokens = -1 }),
			parcel("player", { cosmetics = { "frame_bloodmoon" } }),
			parcel("system", { cosmetics = { "no_such_cosmetic" } }),
			parcel("system", { cosmetics = { "outfit_lc_wanderer_indigo" } }), -- sold in the wardrobe: never by mail
			parcel("system", { cosmetics = "frame_bloodmoon" }),
		}
		local noChar = parcel("system", { tokens = 20 })
		noChar.charId = nil
		table.insert(bad, noChar)
		for i, p in bad do
			T.expect({ i, Mail.add(Mail.newBox(), p, 0) }).toEqual({ i, false, "error.badRequest" })
		end
	end)

	T.it("an old parcel without the new fields still works", function()
		local box = Mail.newBox()
		T.expect({ Mail.add(box, parcel("auction", { gold = 5 }), 0) }).toEqual({ true, nil })
		T.expect(Mail.isEmpty(parcel("auction", { gold = 5 }))).toBe(false)
	end)
end)

return nil
