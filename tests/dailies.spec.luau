--!strict
-- S159 (owner 2026-10-20, docs/DESIGN.md §20): daily and weekly sets: groups, weights, the reroll, the set bonus, the
-- account's streak and the Dragon Shards ceiling, and the EXP of the sets against the pre-S159 pace.
-- Powroty 2026-12-15 ("3 z 5 + Skrzynia dnia"): 5 offered, any 3 pay at once, the chest by the day streak's cycle,
-- PvP at most once, hand-in only with something to hand in, gold instead of EXP at the cap, the relevel.

local Config = require("../src/shared/Config")
local DayStreak = require("../src/shared/Logic/DayStreak")
local Dailies = require("../src/shared/Logic/Dailies")
local Exp = require("../src/shared/Logic/Exp")
local Items = require("../src/shared/Data/Items")
local Products = require("../src/shared/Data/Products")
local QuestLogic = require("../src/shared/Logic/QuestLogic")
local Rng = require("../src/shared/Logic/Rng")
local Quests = require("../src/shared/Data/Quests")
local en = require("../src/shared/Data/Localization/en")
local pl = require("../src/shared/Data/Localization/pl")
local Test = require("./Test")

local describe, it, expect = Test.describe, Test.it, Test.expect

local Daily, Weekly = Quests.Daily, Quests.Weekly

local function slotOf(entry: any): string?
	local template = Daily.get(entry.template)
	return template and template.slot
end

describe("Daily sets: the draw (powroty)", function()
	-- merged with main (audit "Jaskinie" P6): the cave contract has its own slot from its level
	it("5 distinct contracts a day: combat, cave, gather and town first, never PvP there, PvP at most once", function()
		for day = 20000, 20200 do
			for _, level in { 1, 6, 12, 30, 60, 99 } do
				local list = QuestLogic.dailyFor(777, "char-x", day, level)
				expect(#list).toBe(Daily.OFFER)
				-- the slots with an open (non-PvP) template at this level, in order
				local slots: { string } = {}
				for _, slot in Daily.SLOTS do
					for _, template in Daily.templates do
						if
							template.slot == slot
							and template.minLevel <= level
							and template.hidden ~= true
							and template.pvp ~= true
						then
							table.insert(slots, slot)
							break
						end
					end
				end
				expect(slots[1]).toBe("combat")
				expect(table.find(slots, "cave") ~= nil).toBe(level >= 7)
				for i, slot in slots do
					expect(slotOf(list[i])).toBe(slot)
				end
				local seen: { [string]: boolean } = {}
				local pvp = 0
				for i, entry in list do
					expect(seen[entry.template]).toBeNil()
					seen[entry.template] = true
					local template = Daily.get(entry.template)
					assert(template, entry.template)
					expect(template.minLevel <= level).toBe(true)
					if template.pvp then
						pvp += 1
						expect(i > #slots).toBe(true)
					end
				end
				expect(pvp <= Daily.MAX_PVP).toBe(true)
			end
		end
	end)

	it("the weekly list offers 5, PvP at most once", function()
		for week = 2900, 3000 do
			local list = QuestLogic.weeklyFor(31, "c", week, 50)
			expect(#list).toBe(Weekly.OFFER)
			local pvp = 0
			for _, entry in list do
				pvp += if (Weekly.get(entry.template) :: any).pvp then 1 else 0
			end
			expect(pvp <= Daily.MAX_PVP).toBe(true)
		end
	end)

	it("hand-in only while the character has something to hand in", function()
		for day = 20000, 20300 do
			for _, entry in QuestLogic.dailyFor(5, "c", day, 95, { handin = false }) do
				expect(entry.template ~= "handin").toBe(true)
			end
			for _, entry in QuestLogic.weeklyFor(5, "c", day, 95, { handin = false }) do
				expect(entry.template ~= "handin").toBe(true)
			end
		end
		local seen = false
		for day = 20000, 20300 do
			for _, entry in QuestLogic.dailyFor(5, "c", day, 95, { handin = true }) do
				seen = seen or entry.template == "handin"
			end
		end
		expect(seen).toBe(true)
	end)

	it("is deterministic and varies from day to day", function()
		local a = QuestLogic.dailyFor(42, "c1", 20500, 40)
		local b = QuestLogic.dailyFor(42, "c1", 20500, 40)
		for i, entry in a do
			expect(b[i].template).toBe(entry.template)
		end
		local seen: { [string]: number } = {}
		for day = 20500, 20899 do
			for _, entry in QuestLogic.dailyFor(42, "c1", day, 40) do
				seen[entry.template] = (seen[entry.template] or 0) + 1
			end
		end
		for _, template in Daily.templates do
			-- owner 2026-12-15: a hidden template (the world event) never comes up
			expect((seen[template.id] or 0) > 0).toBe(template.hidden ~= true)
		end
		expect(seen.duels < seen.handin).toBe(true)
	end)

	it("short contracts: 5-8 minutes each (hunt 12 + L / 10, prey 6-12)", function()
		for _, level in { 1, 30, 60, 99 } do
			local hunt = (Daily.get("hunt") :: any).objective(level)
			expect(hunt.n).toBe(12 + math.floor(level / 10))
			expect(hunt.n <= 21).toBe(true)
			for seed = 1, 30 do
				local prey = (Daily.get("prey") :: any).objective(level, Rng.new(seed))
				expect(prey.n >= 6 and prey.n <= 12).toBe(true)
			end
			expect(((Weekly.get("hunt") :: any).objective(level)).n).toBe(60 + math.floor(level / 2))
		end
	end)

	it("the hunts count monsters in the level range only", function()
		local hunt = (Daily.get("hunt") :: any).objective(30)
		expect(hunt.lvMin).toBe(25)
		expect(hunt.region).toBeNil()
		expect(QuestLogic.amount(hunt, "kill", { monsterId = "wolf", level = 24 }, 0)).toBe(0)
		expect(QuestLogic.amount(hunt, "kill", { monsterId = "wolf", level = 25 }, 0)).toBe(1)
		expect(QuestLogic.amount(hunt, "kill", { monsterId = "wolf", level = 60 }, 0)).toBe(1)
		expect(((Daily.get("hunt") :: any).objective(1)).lvMin).toBe(1)
		local elites = (Weekly.get("elites") :: any).objective(50)
		expect(QuestLogic.amount(elites, "kill", { monsterId = "wolf", level = 50, variant = "normal" }, 0)).toBe(0)
		expect(QuestLogic.amount(elites, "kill", { monsterId = "wolf", level = 50, variant = "elite" }, 0)).toBe(1)
	end)

	it("hand-ins and dismantles count every item of the event", function()
		local handin = { type = "handin", n = 2 }
		expect(QuestLogic.amount(handin, "quest", { kind = "contract", n = 3 }, 0)).toBe(3)
		expect(QuestLogic.amount(handin, "quest", { kind = "side", questId = "x" }, 0)).toBe(1)
		expect(QuestLogic.amount(handin, "kill", {}, 0)).toBe(0)
		local dismantle = { type = "dismantle", n = 5 }
		expect(QuestLogic.amount(dismantle, "dismantle", { n = 4 }, 0)).toBe(4)
		expect(QuestLogic.amount(dismantle, "dismantle", {}, 0)).toBe(1)
		local duel = { type = "duel", n = 2 }
		expect(QuestLogic.amount(duel, "duel", { won = false, arena = true }, 0)).toBe(1)
	end)

	it("unstarted contracts follow a new level, started ones keep theirs", function()
		local list = QuestLogic.dailyFor(9, "c", 21000, 10)
		local seed = QuestLogic.daySeed(9, 21000)
		list[1].progress = 1
		local changed = QuestLogic.relevel(Daily.templates, list, seed, "c", 60)
		expect(changed[1]).toBeNil()
		local any = false
		for index, entry in changed do
			any = true
			expect(entry.template).toBe(list[index].template)
			expect(entry.progress).toBe(0)
		end
		expect(any).toBe(true)
	end)
end)

describe("Daily sets: the swap (powroty)", function()
	it("replaces an open contract by another of the same group not on the list, PvP never twice", function()
		for day = 21000, 21100 do
			local list = QuestLogic.dailyFor(9, "c", day, 50)
			for index = 1, #list do
				local entry = QuestLogic.rerollDaily(list, index, 9, "c", day, 50, 1)
				assert(entry, "entry")
				expect(entry.progress).toBe(0)
				for _, other in list do
					expect(entry.template ~= other.template).toBe(true)
				end
				local pvp = if (Daily.get(entry.template) :: any).pvp then 1 else 0
				for i, other in list do
					if i ~= index and (Daily.get(other.template) :: any).pvp then
						pvp += 1
					end
				end
				expect(pvp <= Daily.MAX_PVP).toBe(true)
			end
			local week = QuestLogic.weeklyFor(9, "c", day, 50)
			expect(QuestLogic.rerollWeekly(week, 1, 9, "c", day, 50, 1) ~= nil).toBe(true)
		end
	end)

	it("one swap anywhere, two at the board, never on a done contract or a full set", function()
		local list = QuestLogic.dailyFor(9, "c", 21000, 50)
		local need = Daily.PER_DAY
		local daily: any = { day = 21000, list = list, rerolls = 0, swaps = 0 }
		expect((Dailies.canReroll(daily, 1, Daily.REROLLS, need))).toBe(true)
		expect((Dailies.canReroll(daily, 9, Daily.REROLLS, need))).toBe(false)
		daily.list[1].progress = daily.list[1].objective.n
		local ok, err = Dailies.canReroll(daily, 1, Daily.REROLLS, need)
		expect(ok).toBe(false)
		expect(err).toBe("quest.reroll.done")
		daily.swaps = Daily.REROLLS
		ok, err = Dailies.canReroll(daily, 3, Daily.REROLLS, need)
		expect(ok).toBe(false)
		expect(err).toBe("quest.reroll.used")
		expect((Dailies.canReroll(daily, 3, Daily.REROLLS_BOARD, need))).toBe(true)
		expect(Dailies.swapsLeft(daily, Daily.REROLLS_BOARD)).toBe(Daily.REROLLS_BOARD - Daily.REROLLS)
		daily.list[2].progress = daily.list[2].objective.n
		daily.list[3].progress = daily.list[3].objective.n
		ok, err = Dailies.canReroll(daily, 4, Daily.REROLLS_BOARD, need)
		expect(ok).toBe(false)
		expect(err).toBe("quest.set.full")
		-- an old save without `swaps`
		expect((Dailies.canReroll({ list = QuestLogic.dailyFor(9, "c", 21001, 50) }, 1, 1, need))).toBe(true)
	end)
end)

describe("Daily sets: 3 of 5 and the chest (powroty)", function()
	it("any 3 pay, then the rest is locked and the chest is due once", function()
		local list = QuestLogic.dailyFor(1, "c", 22000, 20)
		local daily: any = { day = 22000, list = list }
		local need = Daily.PER_DAY
		expect(Dailies.bonusDue(daily, need)).toBe(false)
		list[5].progress = list[5].objective.n
		expect((Dailies.canPay(daily, 5, need))).toBe(true)
		expect((Dailies.canPay(daily, 1, need))).toBe(false)
		list[5].claimed = true
		list[2].progress = list[2].objective.n
		list[2].claimed = true
		expect(Dailies.locked(list, need)).toBe(false)
		local ready, open = Dailies.waiting(daily, need)
		expect(ready).toBe(0)
		expect(open).toBe(1)
		list[4].progress = list[4].objective.n
		expect(Dailies.locked(list, need)).toBe(true)
		ready = Dailies.waiting(daily, need)
		expect(ready).toBe(1) -- done, waiting for room
		list[4].claimed = true
		expect(Dailies.progress(list, need).all).toBe(true)
		expect(Dailies.bonusDue(daily, need)).toBe(true)
		list[1].progress = list[1].objective.n
		local ok, err = Dailies.canPay(daily, 1, need)
		expect(ok).toBe(false)
		expect(err).toBe("quest.set.full")
		daily.bonus = true
		expect(Dailies.bonusDue(daily, need)).toBe(false)
		expect(Dailies.bonusDue({ list = {} }, need)).toBe(false)
		-- an old list of 4 (S159) still needs 3 of them
		expect(Dailies.progress({ list[1], list[2], list[4], list[5] }, need).need).toBe(3)
	end)

	it("the chest's day follows the one streak of days (7-day cycle) and tomorrow's day", function()
		local today = 20000
		expect(Dailies.chestDay(nil, today)).toBe(1)
		local s = DayStreak.touch(DayStreak.default(), today)
		expect(Dailies.chestDay(s, today)).toBe(1)
		expect(Dailies.chestDay(s, today + 1)).toBe(2) -- not counted yet: the day it becomes
		expect(Dailies.tomorrowDay(s, today)).toBe(2)
		local run = DayStreak.default()
		for d = 1, 7 do
			run = DayStreak.touch(run, today + d)
		end
		expect(Dailies.chestDay(run, today + 7)).toBe(7)
		expect(Daily.tier(Dailies.chestDay(run, today + 7))).toBe("gold")
		expect(Dailies.tomorrowDay(run, today + 7)).toBe(1)
		run = DayStreak.touch(run, today + 8)
		expect(Dailies.chestDay(run, today + 8)).toBe(1)
		expect(Daily.tier(1)).toBe("wood")
		expect(Daily.tier(5)).toBe("iron")
		expect(Daily.tier(6)).toBe("iron")
	end)

	it("the chest: 12% + 2% a day of EXP, class blessings, shards 2 / 3 / 5", function()
		local L = 40
		for day = 1, 7 do
			local b = Daily.bonus(L, day, "Mage")
			expect(b.exp).toBe(math.floor(Exp.expToNext(L) * (0.12 + 0.02 * day)))
			expect(b.shards).toBe(if day == 7 then 5 elseif day >= 5 then 3 else 2)
			expect((b.items :: any)[1].id).toBe("blessing_sage_4")
			expect((b.items :: any)[1].n).toBe(2)
		end
		expect(Daily.bonus(L, 12).exp).toBe(Daily.bonus(L, 7).exp)
		expect(Daily.bonus(L, 0).exp).toBe(Daily.bonus(L, 1).exp)
		local s = Dailies.fresh()
		expect(Dailies.dayShardsDue(s, 5, Daily.SHARD_MIN_LEVEL - 1)).toBe(false)
		expect(Dailies.dayShardsDue(s, 5, Daily.SHARD_MIN_LEVEL)).toBe(true)
		s.shardDay = 5
		expect(Dailies.dayShardsDue(s, 5, 50)).toBe(false)
		expect(Dailies.dayShardsDue(s, 6, 50)).toBe(true)
		s.shardWeek = 2963
		expect(Dailies.weekShardsDue(s, 2963, 50)).toBe(false)
		expect(Dailies.weekShardsDue(s, 2964, 50)).toBe(true)
		expect(Dailies.sanitize({ streak = -3, last = "x" })).toEqual(Dailies.fresh())
	end)

	it("blessings of the class line, never Fortune, and every item exists", function()
		for _, class in { "Warrior", "Hunter", "Mage", "Cleric", "Nobody" } do
			for _, level in { 1, 15, 35, 45, 99 } do
				for _, reward in
					{
						Daily.bonus(level, 3, class),
						Weekly.bonus(level),
						Daily.reward(level),
						Weekly.reward(level, class),
						Weekly.bossReward(level, class),
						Daily.capped(Daily.reward(level), level),
						Daily.capped(Daily.bonus(level, 7, class), level, true),
					}
				do
					for _, item in reward.items or {} do
						expect(Items.get(item.id) ~= nil).toBe(true)
						expect(string.find(item.id, "fortune", 1, true)).toBeNil()
					end
				end
			end
		end
	end)

	it("at the level cap the EXP turns into gold x3 and a crystal; the chest adds a Stone of Transmutation", function()
		local r = Daily.reward(100)
		expect(r.gold).toBe(50 + 25 * 100)
		local c = Dailies.payout(r, 100, true)
		expect(c.exp).toBe(0)
		expect(c.gold).toBe(3 * r.gold)
		expect((c.items :: any)[#(c.items :: any)].id).toBe("essence_crystal")
		local chest = Dailies.payout(Daily.bonus(100, 7, "Warrior"), 100, true, true)
		expect(chest.exp).toBe(0)
		expect(chest.gold).toBe(3 * r.gold)
		expect(chest.shards).toBe(5)
		expect((chest.items :: any)[#(chest.items :: any)].id).toBe("reroll_stone")
		expect(Dailies.payout(r, 100, false)).toBe(r)
	end)

	it("the essence of a contract by band: dust below 20, a shard from 20, a crystal from 70", function()
		expect((Daily.reward(19).items :: any)[1].id).toBe("essence_dust")
		expect((Daily.reward(20).items :: any)[1].id).toBe("essence_shard")
		expect((Daily.reward(70).items :: any)[1].id).toBe("essence_crystal")
	end)
end)

describe("Daily sets: economy (powroty)", function()
	it("the shards of the chests: at most 27 a week, far below VIP and the shop", function()
		local cap = Dailies.weekShardCap()
		expect(cap).toBe(27) -- 2 x 4 + 3 x 2 + 5 for one 7-day cycle + 8 for the week (audit)
		expect(cap <= 0.3 * 7 * Config.Vip.dailyShards).toBe(true)
		-- the season pass (550 since powroty/przepustka 2026-12-15) takes 18+ weeks of full sets, longer than a season;
		-- the cheapest shop entry about two. Gold packs are checked apart: the owner found them too dear (2026-12-23), so
		-- a full week of sets buys one small pack and never two; bought gold keeps its weekly cap (paywall.spec)
		expect(Products.seasonPass.price / cap >= 18).toBe(true)
		local cheapest, cheapestGold = math.huge, math.huge
		for _, entry in Products.shop do
			if entry.kind == "gold" then
				cheapestGold = math.min(cheapestGold, entry.price)
			else
				cheapest = math.min(cheapest, entry.price)
			end
		end
		expect(cheapest / cap >= 1.5).toBe(true)
		expect(cap < 2 * cheapestGold).toBe(true)
	end)

	-- Owner 2026-12-15 (audit R01 nagrody / powtarzalne, SPOJNE §2): a daily notice pays 4 / 6 / 8 % by difficulty
	-- (6 % on average), so the story is the main source besides fighting. Merged with powroty (3 of 5 + the Daily
	-- Chest by the cycle day): a week of the 7-day cycle at the average tier stays at 80-95% of the pre-S159 pace and
	-- even three hardest notices every day stay under the old pace.
	it("the EXP of a week of the 7-day cycle stays at 80-95% of the pre-S159 pace", function()
		for _, L in { 5, 20, 45, 70, 99 } do
			local need = Exp.expToNext(L)
			local days = 0
			for day = 1, 7 do
				days += Daily.dayExp(L, day)
			end
			local now = days + Weekly.PER_WEEK * Weekly.reward(L).exp + Weekly.bonus(L).exp + Weekly.bossReward(L).exp
			local before = (7 * 3 * 0.15 + 3 * 0.30 + 0.5) * need -- S11 / S98: 4.55 levels a week
			expect(now <= before * 0.95).toBe(true)
			expect(now >= before * 0.80).toBe(true)
			-- three tier-3 notices every day: never above the pre-S159 pace (powroty allowed up to 1.10)
			local hardest = now + 7 * Daily.PER_DAY * (Daily.reward(L, "elites").exp - Daily.reward(L).exp)
			expect(Daily.tierOf("elites")).toBe(#Daily.TIER_EXP)
			expect(hardest <= before).toBe(true)
		end
	end)

	it("every template and the new texts exist in both languages", function()
		for _, lang in { pl, en } :: { any } do
			for _, template in Daily.templates do
				expect(lang[`daily.{template.id}.title`] ~= nil).toBe(true)
			end
			for _, template in Weekly.templates do
				expect(lang[`weekly.{template.id}.title`] ~= nil).toBe(true)
			end
			for _, t in { "handin", "dismantle", "killLevel", "killEliteLevel" } do
				expect(lang[`quest.obj.{t}`] ~= nil).toBe(true)
			end
			for _, tier in Daily.TIERS do
				expect(lang[`dailies.tier.{tier}`] ~= nil).toBe(true)
				expect(lang[`dailies.tier.short.{tier}`] ~= nil).toBe(true)
				expect(lang[`quest.chest.tier.{tier}`] ~= nil).toBe(true)
			end
		end
	end)
end)

return nil
