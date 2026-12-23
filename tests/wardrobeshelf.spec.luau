--!strict
-- The wardrobe's shelf (Logic/WardrobeShelf, mock-up R03): what a tile says, the order of the tiles with the new
-- outfits before the older ones, where they stand, and the data behind them (names that fit a tile in both languages,
-- lines under the names, a word for every way to win a thing).

local Cosmetics = require("../src/shared/Data/Cosmetics")
local Locale = require("../src/shared/Util/Locale")
local Mounts = require("../src/shared/Data/Mounts")
local Test = require("./Test")
local TextCaps = require("../src/shared/Logic/TextCaps")
local WardrobeShelf = require("../src/shared/Logic/WardrobeShelf")

local describe, it, expect = Test.describe, Test.it, Test.expect

type Entry = WardrobeShelf.Entry

local function ids(entries: { Entry }): { string }
	local out = {}
	for _, e in entries do
		table.insert(out, e.id)
	end
	return out
end

describe("WardrobeShelf", function()
	it("the state of a tile", function()
		expect(WardrobeShelf.state(true, true, false, true)).toBe("on")
		expect(WardrobeShelf.state(true, false, true, true)).toBe("owned")
		expect(WardrobeShelf.state(false, false, true, false)).toBe("earned")
		expect(WardrobeShelf.state(false, false, false, true)).toBe("offer")
		expect(WardrobeShelf.state(false, false, false, false)).toBe("shop")
	end)

	it("my class: its own and the shared outfits; all: every one", function()
		expect(WardrobeShelf.fits("Mage", "Mage", "mine")).toBe(true)
		expect(WardrobeShelf.fits(nil, "Mage", "mine")).toBe(true)
		expect(WardrobeShelf.fits("Warrior", "Mage", "mine")).toBe(false)
		expect(WardrobeShelf.fits("Warrior", "Mage", "all")).toBe(true)
	end)

	it("the worn one first, the new outfits before every older one, then by state and class", function()
		local list: { Entry } = {
			{ id = "old_owned", state = "owned" },
			{ id = "new_earned", state = "earned", new = true },
			{ id = "new_shop_shared", state = "shop", new = true, shared = true },
			{ id = "new_shop", state = "shop", new = true },
			{ id = "old_worn", state = "on" },
			{ id = "new_shop_other", state = "shop", new = true, other = true },
			{ id = "new_offer", state = "offer", new = true },
			{ id = "new_owned", state = "owned", new = true },
			{ id = "old_shop", state = "shop" },
		}
		local sorted, before = WardrobeShelf.sort(list :: { any })
		expect(ids(sorted :: any)).toEqual({
			"old_worn",
			"new_owned",
			"new_offer",
			"new_shop",
			"new_shop_shared",
			"new_shop_other",
			"new_earned",
			"old_owned",
			"old_shop",
		})
		expect(before).toBe(7)
	end)

	it("no title without two groups, and equal tiles keep the list's order", function()
		local plain: { Entry } = { { id = "b", state = "shop" }, { id = "a", state = "shop" } }
		local sorted, before = WardrobeShelf.sort(plain :: { any })
		expect(ids(sorted :: any)).toEqual({ "b", "a" })
		expect(before).toBe(2)
		local fresh: { Entry } = { { id = "b", state = "shop", new = true } }
		local _, all = WardrobeShelf.sort(fresh :: { any })
		expect(all).toBe(1)
	end)

	it("the names without their kind, the Polish first letter large", function()
		expect(WardrobeShelf.tileName("Tytuł: Skryba")).toBe("Skryba")
		expect(WardrobeShelf.tileName("Zarost: łagodne wąsy")).toBe("Łagodne wąsy")
		expect(WardrobeShelf.tileName("Rycerz Zmierzchu")).toBe("Rycerz Zmierzchu")
	end)

	it("the discount in whole percent, none without one", function()
		expect(WardrobeShelf.percent(1500, 1050)).toBe(30)
		expect(WardrobeShelf.percent(900, 900)).toBeNil()
		expect(WardrobeShelf.percent(0, 0)).toBeNil()
	end)

	it("the tiles stand in rows, the older ones under their title, and only the near ones are built", function()
		local grid = { columns = 4, w = 100, h = 50, gapX = 10, gapY = 10, room = 4, title = 30 }
		local spots, title, height = WardrobeShelf.place(7, 5, grid)
		expect(spots[1]).toEqual({ x = 4, y = 4 })
		expect(spots[4]).toEqual({ x = 334, y = 4 })
		expect(spots[5]).toEqual({ x = 4, y = 64 })
		expect(title).toBe(124)
		expect(spots[6]).toEqual({ x = 4, y = 154 })
		expect(height).toBe(154 + 50 + 4)
		local _, none, plain = WardrobeShelf.place(8, 8, grid)
		expect(none).toBeNil()
		expect(plain).toBe(4 + 50 + 10 + 50 + 4)
		local _, _, empty = WardrobeShelf.place(0, 0, grid)
		expect(empty).toBe(4)
		expect(WardrobeShelf.near(4, 50, 0, 100)).toBe(true)
		expect(WardrobeShelf.near(140, 50, 0, 100)).toBe(true) -- a row ahead
		expect(WardrobeShelf.near(400, 50, 0, 100)).toBe(false)
		expect(WardrobeShelf.near(4, 50, 300, 100)).toBe(false)
	end)
end)

describe("WardrobeShelf: the data behind the tiles", function()
	it("every name fits its tile whole in both languages (`.short` where the full one is too long)", function()
		local long = {}
		for _, def in Cosmetics.list do
			local key = if Locale.has(`{def.nameKey}.short`) then `{def.nameKey}.short` else def.nameKey
			for _, lang in { "pl", "en" } do
				local name = WardrobeShelf.tileName(Locale.T(key, nil, lang :: any))
				if not TextCaps.check("wardrobeTile", name) then
					table.insert(long, `{lang} {key}: {name}`)
				end
			end
		end
		expect(long).toEqual({})
	end)

	it("every thing has a line in the card, at most 60 characters", function()
		for _, def in Cosmetics.list do
			local key = `{def.nameKey}.sign`
			if not Locale.has(key) then
				key = if def.kind == "outfit" then "wardrobe.sign.forAll" else `wardrobe.sign.{def.kind}`
			end
			for _, lang in { "pl", "en" } do
				local text = Locale.T(key, { mount = "Karmazynowy Smok" }, lang :: any)
				expect({ key, Locale.has(key), TextCaps.chars(text) <= 60 }).toEqual({ key, true, true })
			end
		end
	end)

	it("every way to win a thing has its word", function()
		for _, def in Cosmetics.list do
			if def.obtain then
				local word = WardrobeShelf.from(def.obtain :: any)
				local key = `wardrobe.from.{word}`
				expect({ def.id, key, Locale.has(key), word ~= "game" }).toEqual({ def.id, key, true, true })
			end
		end
	end)

	it("the new outfits are known by their ids, and every mount has looks to show", function()
		local fresh = 0
		for _, def in Cosmetics.list do
			local body = def.kind == "outfit" and def.outfit ~= nil and def.outfit.bodyB ~= nil
			if WardrobeShelf.isNew(def.id) then
				fresh += 1
				expect({ def.id, body }).toEqual({ def.id, true })
			end
		end
		expect(fresh >= 16).toBe(true)
		for _, mount in Mounts.list do
			local looks = 0
			for _, def in Cosmetics.list do
				if def.kind == "mountskin" and def.mount == mount.id then
					looks += 1
				end
			end
			expect({ mount.id, looks > 0 }).toEqual({ mount.id, true })
		end
	end)
end)
