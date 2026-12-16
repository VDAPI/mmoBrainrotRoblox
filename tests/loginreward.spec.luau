--!strict
-- Login reward (S100, docs/DESIGN-15.md §5; powroty 2026-12-15: the Wanderer's Calendar): the calendar, the flame, the
-- milestones, the contents of the days, the chest and the data.
local Blessings = require("../src/shared/Data/Blessings")
local Classes = require("../src/shared/Data/Classes")
local Data = require("../src/shared/Data/LoginReward")
local ItemRoll = require("../src/shared/Logic/ItemRoll")
local Items = require("../src/shared/Data/Items")
local LoginReward = require("../src/shared/Logic/LoginReward")
local Potions = require("../src/shared/Logic/Potions")
local Rarities = require("../src/shared/Data/Rarities")
local Rng = require("../src/shared/Logic/Rng")
local T = require("./Test")
local Time = require("../src/shared/Logic/Time")

local TODAY = 20000
local LEVELS = { 1, 10, 20, 44, 45, 69, 70, 100 }

T.describe("LoginReward: the Wanderer's Calendar", function()
	T.it("sanitizes broken saves and keeps an S100 save's field", function()
		local zero = { day = 0, last = 0, cycle = 0 }
		T.expect(LoginReward.sanitize(nil)).toEqual(zero)
		T.expect(LoginReward.sanitize("x")).toEqual(zero)
		T.expect(LoginReward.sanitize({ day = 3 })).toEqual(zero)
		T.expect(LoginReward.sanitize({ day = 40, last = -3 })).toEqual({ day = 28, last = 0, cycle = 0 })
		T.expect(LoginReward.sanitize({ day = 2.7, last = 123.9 })).toEqual({ day = 2, last = 123, cycle = 0 })
		T.expect(LoginReward.sanitize({ day = -1, last = 5 })).toEqual({ day = 0, last = 5, cycle = 0 })
		T.expect(LoginReward.sanitize({ day = 0 / 0, last = 5 })).toEqual(zero)
		T.expect(LoginReward.sanitize({ day = 5, last = 9, cycle = -2 })).toEqual({ day = 5, last = 9, cycle = 0 })
		T.expect(LoginReward.sanitize({ day = 5, last = 9, cycle = 3 })).toEqual({ day = 5, last = 9, cycle = 3 })
		-- migration: the S100 { day = 0..7, last } is the same field of the first calendar
		for day = 0, 7 do
			T.expect(LoginReward.sanitize({ day = day, last = TODAY - 1 }))
				.toEqual({ day = day, last = TODAY - 1, cycle = 0 })
		end
		T.expect(LoginReward.status(LoginReward.sanitize({ day = 7, last = TODAY - 1 }), TODAY).day).toBe(8)
	end)

	T.it("a new account claims field 1 once a day", function()
		local state = LoginReward.sanitize(nil)
		local status = LoginReward.status(state, TODAY)
		T.expect(status.claimable).toBe(true)
		T.expect(status.day).toBe(1)
		T.expect(status.cycle).toBe(0)
		T.expect(status.claimedToday).toBe(false)
		local after, day = LoginReward.claim(state, TODAY)
		T.expect(after).toEqual({ day = 1, last = TODAY, cycle = 0 })
		T.expect(day).toBe(1)
		local again, againDay = LoginReward.claim(after :: any, TODAY)
		T.expect(again).toBeNil()
		T.expect(againDay).toBeNil()
	end)

	T.it("28 days give fields 1..28, then a new calendar with the next cycle", function()
		local state = LoginReward.sanitize(nil)
		for i = 1, 28 do
			local status = LoginReward.status(state, TODAY + i)
			T.expect(status.day).toBe(i)
			local after, day = LoginReward.claim(state, TODAY + i)
			T.expect(day).toBe(i)
			state = after :: any
		end
		local claimed = LoginReward.status(state, TODAY + 28)
		T.expect(claimed.claimedToday).toBe(true)
		T.expect(claimed.nextDay).toBe(1)
		local next = LoginReward.status(state, TODAY + 29)
		T.expect({ next.day, next.cycle, next.claimable }).toEqual({ 1, 1, true })
		local after = LoginReward.claim(state, TODAY + 29) :: LoginReward.State
		T.expect(after).toEqual({ day = 1, last = TODAY + 29, cycle = 1 })
	end)

	T.it("a break takes nothing away: the calendar waits", function()
		for _, gap in { 2, 3, 7, 30, 400 } do
			local status = LoginReward.status({ day = 9, last = TODAY - gap, cycle = 2 }, TODAY)
			T.expect({ gap, status.claimable, status.day, status.cycle }).toEqual({ gap, true, 10, 2 })
		end
		local kept = LoginReward.status({ day = 3, last = TODAY - 1, cycle = 0 }, TODAY)
		T.expect(kept.day).toBe(4)
		T.expect(kept.nextDay).toBe(5)
	end)

	T.it("claimed today and a clock moved back give nothing", function()
		local today = LoginReward.status({ day = 4, last = TODAY, cycle = 0 }, TODAY)
		T.expect(today.claimedToday).toBe(true)
		T.expect(today.claimable).toBe(false)
		T.expect(today.day).toBe(4)
		T.expect(today.nextDay).toBe(5)
		local back = LoginReward.status({ day = 4, last = TODAY + 3, cycle = 0 }, TODAY)
		T.expect(back.claimable).toBe(false)
		T.expect((LoginReward.claim({ day = 4, last = TODAY + 3, cycle = 0 }, TODAY))).toBeNil()
	end)

	T.it("fields follow the 7-day rhythm: weekday, week, the next chest", function()
		T.expect({ LoginReward.weekday(1), LoginReward.weekday(7), LoginReward.weekday(8), LoginReward.weekday(28) })
			.toEqual({ 1, 7, 1, 7 })
		T.expect({ LoginReward.weekOf(1), LoginReward.weekOf(7), LoginReward.weekOf(8), LoginReward.weekOf(28) })
			.toEqual({ 1, 1, 2, 4 })
		T.expect({ LoginReward.toChest(9), LoginReward.toChest(14), LoginReward.toChest(22) }).toEqual({ 5, 0, 6 })
		for field = 1, 28 do
			local c = LoginReward.contents(field, 50, "Mage")
			T.expect(c.chest).toBe(field % 7 == 0)
			local base = LoginReward.contents(LoginReward.weekday(field), 50, "Mage")
			T.expect({ field, c.gold, c.items }).toEqual({ field, base.gold, base.items })
		end
		T.expect(#LoginReward.calendar(30, "Hunter")).toBe(28)
	end)

	T.it("the flame: +10% gold from 3 days, +20% from 7, nothing below", function()
		T.expect({ LoginReward.flamePct(0), LoginReward.flamePct(2), LoginReward.flamePct(3), LoginReward.flamePct(6) })
			.toEqual({ 0, 0, 10, 10 })
		T.expect({ LoginReward.flamePct(7), LoginReward.flamePct(365) }).toEqual({ 20, 20 })
		T.expect(LoginReward.flameMax()).toBe(20)
		T.expect(LoginReward.flameArgs()).toEqual({ a = 3, pa = 10, b = 7, pb = 20 })
		for _, L in { 1, 37, 80 } do
			local base = LoginReward.goldAt(5, L)
			local lit = LoginReward.goldAt(5, L, 20)
			T.expect(lit % Data.gold.round).toBe(0)
			T.expect(math.abs(lit - base * 1.2) <= Data.gold.round).toBe(true)
			T.expect(LoginReward.goldAt(2, L, 20)).toBe(0)
		end
	end)

	T.it("milestones: the title on 14, a trail on 21, the calendar's cosmetic on 28, rotating each cycle", function()
		T.expect(LoginReward.contents(14, 30, "Mage").milestone).toBe("title")
		T.expect(LoginReward.contents(21, 30, "Mage").milestone).toBe("trail")
		T.expect(LoginReward.contents(28, 30, "Mage").milestone).toBe("cosmetic")
		T.expect(LoginReward.contents(7, 30, "Mage").milestone).toBeNil()
		local none = function(_id: string): boolean
			return false
		end
		T.expect(LoginReward.cosmeticFor(14, 0, none)).toBe("title_faithful")
		T.expect(LoginReward.cosmeticFor(13, 0, none)).toBeNil()
		local pool = (Data.milestones[28] :: any).pool :: { string }
		for cycle = 0, #pool * 2 do
			T.expect(LoginReward.cosmeticPlanned(28, cycle)).toBe(pool[cycle % #pool + 1])
			T.expect(LoginReward.cosmeticFor(28, cycle, none)).toBe(pool[cycle % #pool + 1])
		end
		-- an owned one gives way to the next one the account lacks; all owned: nothing (the essence instead)
		local owned = { [pool[1]] = true, [pool[2]] = true }
		T.expect(LoginReward.cosmeticFor(28, 0, function(id)
			return owned[id] == true
		end)).toBe(pool[3])
		T.expect(LoginReward.cosmeticFor(28, 0, function()
			return true
		end)).toBeNil()
		T.expect(LoginReward.cosmeticFor(14, 1, function(id)
			return id == "title_faithful"
		end)).toBeNil()
	end)

	T.it("every milestone cosmetic exists, is a look and is never a pet's power", function()
		local Cosmetics = require("../src/shared/Data/Cosmetics")
		local Titles = require("../src/shared/Data/Titles")
		for field, m in Data.milestones :: { [number]: Data.Milestone } do
			T.expect(field % 7).toBe(0)
			local ids = if m.cosmetic then { m.cosmetic } else m.pool :: { string }
			T.expect(#ids >= 1).toBe(true)
			for _, id in ids do
				local def = Cosmetics.get(id)
				if not def then
					error(`field {field}: unknown cosmetic {id}`, 0)
				end
				T.expect(def.kind ~= "pet").toBe(true)
			end
		end
		local title = Cosmetics.get("title_faithful") :: any
		T.expect(title.price).toBe(0)
		T.expect(title.obtain).toEqual({ login = true })
		T.expect(title.weekly == true).toBe(false)
		local def = Titles.get("faithful") :: any
		T.expect(def.req).toEqual({ kind = "cosmetic", id = "title_faithful" })
		T.expect(def.rarity).toBe("rare")
	end)

	T.it("counts UTC days with Time.dayNumber and Time.nextDayAt", function()
		T.expect(Time.dayNumber(86400 * TODAY - 1)).toBe(TODAY - 1)
		T.expect(Time.dayNumber(86400 * TODAY)).toBe(TODAY)
		T.expect(Time.nextDayAt(86400 * TODAY + 5)).toBe(86400 * (TODAY + 1))
		T.expect(Time.nextDayAt(86400 * TODAY - 1)).toBe(86400 * TODAY)
	end)
end)

T.describe("LoginReward: contents", function()
	T.it("seven valid days for every class and level, no EXP, the chest on day 7", function()
		for _, classId in Classes.order do
			for _, L in LEVELS do
				local week = LoginReward.week(L, classId)
				T.expect(#week).toBe(7)
				for d, day in week do
					T.expect(day.exp).toBe(0)
					T.expect(day.chest).toBe(d == 7)
					for _, entry in day.items do
						if Items.get(entry.id) == nil then
							error(`{classId} L{L} day {d}: unknown item {entry.id}`, 0)
						end
						T.expect(entry.n >= 1).toBe(true)
					end
					T.expect(day).toEqual(LoginReward.contents(d, L, classId))
				end
				local line = LoginReward.lineOf(classId)
				local hasBlessing = false
				for _, entry in week[7].items do
					if entry.id == `blessing_{line}_2` then
						hasBlessing = true
					end
				end
				T.expect(hasBlessing).toBe(true)
			end
		end
	end)

	T.it("days 1-6 give gold, potions, a blessing, essence and Return Stones (DESIGN-15 §5)", function()
		local seen = { gold = false, potion = false, blessing = false, essence = false, stone = false }
		for d = 1, 6 do
			local day = LoginReward.contents(d, 30, "Warrior")
			seen.gold = seen.gold or day.gold > 0
			for _, entry in day.items do
				local def = Items.get(entry.id) :: Items.ItemDef
				if def.use and def.use.kind == "potion" then
					seen.potion = true
				elseif def.use and def.use.kind == "blessing" then
					seen.blessing = true
				elseif entry.id == "stone_return" then
					seen.stone = true
				elseif string.sub(entry.id, 1, 8) == "essence_" then
					seen.essence = true
				end
			end
		end
		T.expect(seen).toEqual({ gold = true, potion = true, blessing = true, essence = true, stone = true })
	end)

	T.it("gold grows with the level in steps of the round unit", function()
		for d = 1, 7 do
			local last = 0
			for L = 1, 100 do
				local gold = LoginReward.goldAt(d, L)
				T.expect(gold >= last).toBe(true)
				T.expect(gold % Data.gold.round).toBe(0)
				if Data.days[d].gold == nil then
					T.expect(gold).toBe(0)
				end
				last = gold
			end
		end
		T.expect(LoginReward.goldAt(2, 50)).toBe(0)
		T.expect(LoginReward.goldAt(1, 50) > 0).toBe(true)
	end)

	T.it("potions the level may drink, of the class resource", function()
		local last = 0
		for L = 1, 100 do
			local q = LoginReward.potionQuality(L)
			T.expect(q >= last).toBe(true)
			last = q
			for _, classId in Classes.order do
				for _, entry in LoginReward.contents(2, L, classId).items do
					T.expect(Potions.canDrink(Items.get(entry.id), L)).toBe(true)
				end
			end
		end
		T.expect(LoginReward.potionQuality(44) < 4).toBe(true)
		T.expect(LoginReward.potionQuality(69) < 5).toBe(true)
		-- final bands (S100 G3): Large from 35, Great from 70, never Mighty
		T.expect(LoginReward.potionQuality(11)).toBe(1)
		T.expect(LoginReward.potionQuality(12)).toBe(2)
		T.expect(LoginReward.potionQuality(59)).toBe(3)
		T.expect(LoginReward.potionQuality(69)).toBe(3)
		T.expect(LoginReward.potionQuality(70)).toBe(4)
		T.expect(LoginReward.potionQuality(100)).toBe(4)
		local expected = { Warrior = "energy", Hunter = "energy", Mage = "mana", Cleric = "mana" }
		for classId, resource in expected do
			local items = LoginReward.contents(2, 40, classId).items
			T.expect(#items).toBe(2)
			T.expect(items[1].id).toBe("potion_hp_3")
			T.expect(items[2].id).toBe(`potion_{resource}_3`)
		end
		T.expect(#LoginReward.contents(2, 40, "Nobody").items).toBe(1)
		-- powroty 2026-12-15: two Great potions of each kind from 70 (audit: one was not felt at 80)
		T.expect(LoginReward.contents(2, 80, "Mage").items)
			.toEqual({ { id = "potion_hp_4", n = 2 }, { id = "potion_mana_4", n = 2 } })
	end)

	T.it("essence of the level band: dust up to 19, shards from 20", function()
		T.expect(LoginReward.essenceAt(19).item).toBe("essence_dust")
		T.expect(LoginReward.essenceAt(20).item).toBe("essence_shard")
		T.expect(LoginReward.essenceAt(44).item).toBe("essence_shard")
		T.expect(LoginReward.essenceAt(45).item).toBe("essence_shard")
		T.expect(LoginReward.essenceAt(100).item).toBe("essence_shard")
		T.expect(LoginReward.contents(3, 19, "Mage").items[1]).toEqual({ id = "essence_dust", n = 3 })
		T.expect(LoginReward.contents(3, 45, "Mage").items[1]).toEqual({ id = "essence_shard", n = 2 })
	end)

	T.it("the blessing line follows the class and is never fortune", function()
		T.expect(LoginReward.lineOf("Warrior")).toBe("warrior")
		T.expect(LoginReward.lineOf("Hunter")).toBe("hunter")
		T.expect(LoginReward.lineOf("Mage")).toBe("sage")
		T.expect(LoginReward.lineOf("Cleric")).toBe("guardian")
		T.expect(LoginReward.lineOf("Nobody")).toBe("guardian")
	end)
end)

T.describe("LoginReward: chest", function()
	T.it("a Unique or Heroic item the class can wear, of a drop level for the character", function()
		for _, classId in Classes.order do
			for _, L in { 1, 5, 20, 45, 70, 100 } do
				local low, high = ItemRoll.dropLevelRange(L)
				for seed = 1, 50 do
					local drop = LoginReward.rollChest(L, classId, Rng.new(seed))
					if not drop then
						error(`{classId} L{L} seed {seed}: no chest item`, 0)
					end
					T.expect(drop.rarity == Rarities.UNIQUE or drop.rarity == Rarities.HEROIC).toBe(true)
					T.expect(drop.ilvl).toBeBetween(low, high)
					T.expect(drop.forClass).toBe(classId)
					local def = Items.get(drop.defId) :: Items.ItemDef
					T.expect(def.category).toBe("equipment")
					T.expect(def.classes == nil or table.find(def.classes, classId) ~= nil).toBe(true)
					local item =
						ItemRoll.rollItem(drop.defId, drop.ilvl, drop.rarity, Rng.new(seed), "t", drop.forClass)
					T.expect(item.rarity).toBe(drop.rarity)
				end
			end
		end
	end)

	T.it("is deterministic and Heroic with its weight", function()
		T.expect(LoginReward.rollChest(40, "Mage", Rng.new(7))).toEqual(LoginReward.rollChest(40, "Mage", Rng.new(7)))
		local rng = Rng.new(12345)
		local heroic = 0
		local N = 2000
		for _ = 1, N do
			local drop = LoginReward.rollChest(50, "Hunter", rng)
			if drop and drop.rarity == Rarities.HEROIC then
				heroic += 1
			end
		end
		local total = 0
		for _, w in Data.chest.rarity :: { [number]: number } do
			total += w
		end
		local expected = (Data.chest.rarity :: { [number]: number })[Rarities.HEROIC] / total
		T.expect(heroic / N).toBeNear(expected, 0.04)
	end)

	T.it("the fallback is the band's essence twice", function()
		T.expect(LoginReward.chestFallback(10)).toEqual({ id = "essence_dust", n = 6 })
	end)
end)

T.describe("LoginReward: data", function()
	T.it("a 7-day rhythm in 28 fields, one chest a week, rarities up to Heroic", function()
		T.expect(Data.DAYS).toBe(7)
		T.expect(Data.FIELDS).toBe(28)
		T.expect(Data.FIELDS % Data.DAYS).toBe(0)
		T.expect(#Data.days).toBe(7)
		local chests = 0
		for _, day in Data.days do
			chests += if day.chest then 1 else 0
			if day.blessing then
				T.expect(day.blessing).toBeBetween(1, 2)
			end
		end
		T.expect(chests).toBe(1)
		T.expect(2).toBe(Rarities.UNIQUE)
		T.expect(3).toBe(Rarities.HEROIC)
		for rarity, w in Data.chest.rarity :: { [number]: number } do
			T.expect(rarity == Rarities.UNIQUE or rarity == Rarities.HEROIC).toBe(true)
			T.expect(w > 0).toBe(true)
		end
		T.expect(table.isfrozen(Data)).toBe(true)
	end)

	T.it("a blessing line for every class, never fortune", function()
		for _, classId in Classes.order do
			local line = (Data.classLine :: { [string]: string })[classId]
			T.expect(line ~= nil).toBe(true)
			T.expect(line ~= "fortune").toBe(true)
			T.expect(table.find(Blessings.lines, line) ~= nil).toBe(true)
		end
	end)

	T.it("potion and essence bands grow from level 1", function()
		for _, bands in { Data.potionBands :: { any }, Data.essenceBands :: { any } } do
			T.expect(bands[1].from).toBe(1)
			for i = 2, #bands do
				T.expect(bands[i].from > bands[i - 1].from).toBe(true)
			end
			for _, band in bands do
				T.expect(band.n >= 1).toBe(true)
			end
		end
		for _, band in Data.potionBands do
			T.expect(band.quality).toBeBetween(1, 5)
		end
		for _, band in Data.essenceBands do
			T.expect(Items.get(band.item) ~= nil).toBe(true)
		end
	end)
end)
