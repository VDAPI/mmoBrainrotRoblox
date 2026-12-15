--!strict
-- Daily login reward: the Wanderer's Calendar (powroty/logowanie 2026-12-15; S100 had a 7-day streak). 28 fields per
-- account in UTC days: account.login = { day = last claimed field 0..28, last = UTC day of that claim (0 = never),
-- cycle = calendars finished before the current one }. Every day with a claim moves one field on; a break takes
-- nothing away (the calendar waits). After field 28 a new calendar starts at field 1 with cycle + 1 (a new cosmetic of
-- the month). A clock moved back (last > today) never gives a second reward. The S100 save (day 0..7, no cycle) reads
-- as the same field of the first calendar: nothing is lost. The contents follow the 7-day rhythm of Data/LoginReward
-- (field f = day (f - 1) % 7 + 1). The flame (Logic/DayStreak, one streak per account) adds a little gold.
-- Pure: LoginRewardService, the windows, the admin commands and the balance model (tests/Balance.loginWeek) all read
-- the calendar and the contents from here.

local Classes = require("../Data/Classes")
local Config = require("../Config")
local Data = require("../Data/LoginReward")
local ItemRoll = require("./ItemRoll")
local Items = require("../Data/Items")
local Loot = require("./Loot")
local LootTables = require("../Data/LootTables")
local Potions = require("./Potions")
local Rng = require("./Rng")

-- day: last claimed field 0..28; last: UTC day of that claim; cycle: finished calendars
export type State = { day: number, last: number, cycle: number }
export type Status = {
	claimable: boolean, -- a reward waits today
	day: number, -- the field claimable today, or the field claimed today (1..28)
	cycle: number, -- the calendar of `day` (0 = the first)
	claimedToday: boolean,
	nextDay: number, -- the field of the next claim
}
export type Entry = { id: string, n: number }
export type Contents = {
	exp: number,
	gold: number,
	items: { Entry },
	chest: boolean,
	milestone: string?, -- "title" | "trail" | "cosmetic": a cosmetic comes on top (LoginReward.cosmeticFor)
}

local LoginReward = {}

LoginReward.DAYS = Data.DAYS -- the rhythm (a week)
LoginReward.FIELDS = Data.FIELDS -- the calendar

local function clampLevel(level: number): number
	return math.clamp(math.floor(level), 1, Config.MaxLevel)
end

local function int(v: any): number?
	if type(v) ~= "number" or v ~= v or v == math.huge or v == -math.huge then
		return nil
	end
	return math.floor(v)
end

-- A valid state from whatever the save holds (a broken or hand-edited save never breaks the window). The S100 save
-- { day = 0..7, last } keeps its field (cycle 0).
function LoginReward.sanitize(raw: any): State
	if type(raw) ~= "table" then
		return { day = 0, last = 0, cycle = 0 }
	end
	local day, last = int(raw.day), int(raw.last)
	if day == nil or last == nil then
		return { day = 0, last = 0, cycle = 0 }
	end
	return {
		day = math.clamp(day, 0, Data.FIELDS),
		last = math.max(0, last),
		cycle = math.max(0, int(raw.cycle) or 0),
	}
end

-- The field after `day` and its cycle (28 -> 1 of the next calendar).
local function following(day: number, cycle: number): (number, number)
	if day >= Data.FIELDS then
		return 1, cycle + 1
	end
	return day + 1, cycle
end

function LoginReward.status(state: State, today: number): Status
	if state.last ~= 0 and state.last >= today then
		-- claimed today, or the clock went back: nothing to claim until a later day
		local day = math.max(1, state.day)
		local nextDay = following(day, state.cycle)
		return { claimable = false, day = day, cycle = state.cycle, claimedToday = true, nextDay = nextDay }
	end
	local day, cycle = following(state.day, state.cycle)
	local nextDay = following(day, cycle)
	return { claimable = true, day = day, cycle = cycle, claimedToday = false, nextDay = nextDay }
end

-- The state after claiming today and the claimed field; nil when nothing waits.
function LoginReward.claim(state: State, today: number): (State?, number?)
	local status = LoginReward.status(state, today)
	if not status.claimable then
		return nil, nil
	end
	return { day = status.day, last = today, cycle = status.cycle }, status.day
end

-- The day of the 7-day rhythm of a calendar field (1..28 -> 1..7).
function LoginReward.weekday(field: number): number
	return (math.max(1, math.floor(field)) - 1) % Data.DAYS + 1
end

-- The week of the calendar a field is in (1..4).
function LoginReward.weekOf(field: number): number
	return (math.clamp(math.floor(field), 1, Data.FIELDS) - 1) // Data.DAYS + 1
end

-- Fields until the next chest from `field` (0 when `field` holds one).
function LoginReward.toChest(field: number): number
	local w = LoginReward.weekday(field)
	return Data.DAYS - w
end

-- The flame's gold bonus in % for a day streak of `count` days (Data/LoginReward.flame; 0 below the first step).
function LoginReward.flamePct(count: number): number
	local pct = 0
	for _, step in Data.flame do
		if count >= step.from then
			pct = math.max(pct, step.pct)
		end
	end
	return pct
end

-- The flame's steps as text arguments (a, pa: the first step's days and %; b, pb: the last one's).
function LoginReward.flameArgs(): { [string]: number }
	local first, last = Data.flame[1], Data.flame[#Data.flame]
	return { a = first.from, pa = first.pct, b = last.from, pb = last.pct }
end

-- The highest flame bonus in % (the balance model's worst case).
function LoginReward.flameMax(): number
	local pct = 0
	for _, step in Data.flame do
		pct = math.max(pct, step.pct)
	end
	return pct
end

-- The milestone of a field (nil on most fields).
function LoginReward.milestone(field: number): Data.Milestone?
	return (Data.milestones :: { [number]: Data.Milestone })[field]
end

-- The cosmetic a milestone field offers in calendar `cycle`, before ownership (the window's preview).
function LoginReward.cosmeticPlanned(field: number, cycle: number): string?
	local m = LoginReward.milestone(field)
	if not m then
		return nil
	end
	if m.cosmetic then
		return m.cosmetic
	end
	local pool = m.pool
	if not pool or #pool == 0 then
		return nil
	end
	return pool[math.max(0, cycle) % #pool + 1]
end

-- The cosmetic the account gets on `field` of calendar `cycle`: the planned one, or when it is owned the next one of
-- the pool the account lacks (rotating on from the planned one); nil when the field has none or all are owned (the
-- server gives LoginReward.chestFallback instead).
function LoginReward.cosmeticFor(field: number, cycle: number, owns: (string) -> boolean): string?
	local m = LoginReward.milestone(field)
	if not m then
		return nil
	end
	if m.cosmetic then
		return if owns(m.cosmetic) then nil else m.cosmetic
	end
	local pool = m.pool
	if not pool or #pool == 0 then
		return nil
	end
	local first = math.max(0, cycle) % #pool
	for i = 0, #pool - 1 do
		local id = pool[(first + i) % #pool + 1]
		if not owns(id) then
			return id
		end
	end
	return nil
end

local function dayDef(field: number): Data.DayDef
	assert(field >= 1 and field <= Data.FIELDS, `LoginReward: no field {field}`)
	local def = Data.days[LoginReward.weekday(field)]
	assert(def, `LoginReward: no day {field}`)
	return def
end

-- Gold of a calendar field at a character level (0 when the field gives none), with the flame's `flamePct` % on top
-- (nil: no flame). Rounded to the gold unit's step.
function LoginReward.goldAt(day: number, level: number, flamePct: number?): number
	local mul = dayDef(day).gold
	if not mul then
		return 0
	end
	local unit = Data.gold.base + Data.gold.perLevel * clampLevel(level)
	local round = Data.gold.round
	local bonus = 1 + math.max(0, flamePct or 0) / 100
	return math.floor(mul * unit * bonus / round + 0.5) * round
end

local function potionBand(level: number): Data.PotionBand
	local L = clampLevel(level)
	local best = Data.potionBands[1]
	for _, band in Data.potionBands do
		if band.from <= L and Potions.canDrink(Items.get(`potion_hp_{band.quality}`), L) then
			best = band
		end
	end
	return best
end

-- Potion quality (1..5) of the reward at a character level: never a potion the level may not drink (S87).
function LoginReward.potionQuality(level: number): number
	return potionBand(level).quality
end

-- The essence band of a level (Data/LoginReward.essenceBands): dust up to 19, shards from 20 (two from 45), no crystals.
function LoginReward.essenceAt(level: number): Data.EssenceBand
	local L = clampLevel(level)
	local best = Data.essenceBands[1]
	for _, band in Data.essenceBands do
		if band.from <= L then
			best = band
		end
	end
	return best
end

local function count(base: number, mul: number): number
	return math.max(1, math.floor(base * mul + 0.5))
end

-- The blessing line of a class (Data.classLine; an unknown class gets the guardian line).
function LoginReward.lineOf(classId: string): string
	return (Data.classLine :: { [string]: string })[classId] or "guardian"
end

-- The reward of a calendar field (1..28) for a character of `level` and `classId`, in a fixed order: gold (with the
-- flame's `flamePct`); HP and class resource potions; essence; Return Stones; the class blessing. The chest item is not
-- in `items` (the server rolls it on claim, LoginReward.rollChest), nor the milestone's cosmetic (cosmeticFor, it
-- depends on what the account owns). No EXP ever (DESIGN-15 §3.2).
function LoginReward.contents(day: number, level: number, classId: string, flamePct: number?): Contents
	local def = dayDef(day)
	local items: { Entry } = {}
	if def.potions then
		local band = potionBand(level)
		local n = count(band.n, def.potions)
		table.insert(items, { id = `potion_hp_{band.quality}`, n = n })
		local class = Classes.get(classId)
		if class then
			table.insert(items, { id = `potion_{class.resource}_{band.quality}`, n = n })
		end
	end
	if def.essence then
		local band = LoginReward.essenceAt(level)
		table.insert(items, { id = band.item, n = count(band.n, def.essence) })
	end
	if def.stones then
		table.insert(items, { id = "stone_return", n = def.stones })
	end
	if def.blessing then
		table.insert(items, { id = `blessing_{LoginReward.lineOf(classId)}_{def.blessing}`, n = 1 })
	end
	local m = LoginReward.milestone(day)
	return {
		exp = 0,
		gold = LoginReward.goldAt(day, level, flamePct),
		items = items,
		chest = def.chest == true,
		milestone = if m then m.tag else nil,
	}
end

-- Days 1..7 of the rhythm at a level (the balance model: a week costs what the S100 week did, plus the flame's gold
-- when `flamePct` is given).
function LoginReward.week(level: number, classId: string, flamePct: number?): { Contents }
	local out = {}
	for day = 1, Data.DAYS do
		table.insert(out, LoginReward.contents(day, level, classId, flamePct))
	end
	return out
end

-- The 28 fields of the calendar at a level (the window), with the flame's gold.
function LoginReward.calendar(level: number, classId: string, flamePct: number?): { Contents }
	local out = {}
	for field = 1, Data.FIELDS do
		table.insert(out, LoginReward.contents(field, level, classId, flamePct))
	end
	return out
end

-- The chest item: a Unique / Heroic item of a drop level for the character's level, of a base the class can wear
-- (Loot.pickUsable, the boss-slot weights: weapons first), like the Unique / Heroic branch of a boss. nil only when
-- the tier has no equipment at all (the server then gives the band's essence twice).
function LoginReward.rollChest(level: number, classId: string, rng: Rng.Rng): Loot.ItemDrop?
	return LoginReward.rollItem(level, classId, nil, rng)
end

-- S134k: the chest item of a given rarity (nil: the chest field weights) for a character of `level` and `classId`; the
-- Huntmaster's chests (Data/HuntShop) roll it the same way. The rarity is picked after the base, like before.
function LoginReward.rollItem(level: number, classId: string, rarity: number?, rng: Rng.Rng): Loot.ItemDrop?
	local L = clampLevel(level)
	local ilvl = ItemRoll.dropLevel(L, rng)
	local defId = Loot.pickUsable(LootTables.bossSlots, ilvl, classId, rng)
	if not defId then
		return nil
	end
	local picked = rarity or rng:weighted(Data.chest.rarity :: { [number]: number })
	-- owner 2026-12-11: no Legendary chest armour from a chest (craft only)
	return Loot.keepDroppable(
		{ defId = defId, ilvl = ilvl, rarity = picked, forClass = classId },
		LootTables.bossSlots,
		classId,
		rng
	)
end

-- What the server gives instead of a chest item when rollChest finds nothing, and instead of a milestone cosmetic the
-- account already owns: the band's essence twice.
function LoginReward.chestFallback(level: number): Entry
	local band = LoginReward.essenceAt(level)
	return { id = band.item, n = band.n * 2 }
end

return LoginReward
