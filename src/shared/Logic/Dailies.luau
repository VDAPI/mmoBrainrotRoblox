--!strict
-- S159 (owner 2026-10-20, docs/DESIGN.md §20): the daily and weekly sets. Pure rules (Lune tests) for QuestService and
-- the window / HUD line: how far a set is, whether its chest is due, which chest the streak gives and whether the
-- Dragon Shards of a chest are still due on this account today / this week.
-- Powroty 2026-12-15 ("3 z 5 + Skrzynia dnia", docs/zespol/powroty/audyt/dzienne/RAPORT.md): a set offers OFFER
-- contracts and any `need` (Daily.PER_DAY / Weekly.PER_WEEK) of them pay, each the moment it is done; then the open
-- rest is locked and the chest waits for one click anywhere. The chest's day is the account's one streak of days
-- (Logic/DayStreak, account.dayStreak; the old streak of full days in account.dailies.streak / last is no longer read).
-- Numbers: Data/Quests/Daily and Data/Quests/Weekly.

local DayStreak = require("./DayStreak")
local Quests = require("../Data/Quests")

local Dailies = {}

-- account.dailies: `shardDay` / `shardWeek` = the day / week whose chest shards this account already got. `streak`
-- and `last` (S159's streak of full days) stay in the save, unread since powroty (Logic/DayStreak instead).
export type State = { streak: number, last: number, shardDay: number, shardWeek: number }

function Dailies.fresh(): State
	return { streak = 0, last = 0, shardDay = 0, shardWeek = 0 }
end

local function int(v: any): number
	return if type(v) == "number" and v == v then math.max(0, math.floor(v)) else 0
end

-- A well-formed state from a saved value (anything else: a fresh one).
function Dailies.sanitize(raw: any): State
	if type(raw) ~= "table" then
		return Dailies.fresh()
	end
	return {
		streak = int(raw.streak),
		last = int(raw.last),
		shardDay = int(raw.shardDay),
		shardWeek = int(raw.shardWeek),
	}
end

-- The day of the 7-day chest cycle (1..7) on `today` from a day series (Dailies.series of the account): the count
-- `DayStreak.touch` gives today (entering the world counts the day; touching again changes nothing), so a break that
-- halved the series (owner 2026-12-15) shows the half plus today.
function Dailies.chestDay(dayStreak: any, today: number): number
	return DayStreak.cycleDay(DayStreak.next(dayStreak, today))
end

-- The day of tomorrow's chest if the streak goes on (the HUD's "Tomorrow: day N").
function Dailies.tomorrowDay(dayStreak: any, today: number): number
	return DayStreak.cycleDay(Dailies.chestDay(dayStreak, today) + 1)
end

-- Owner 2026-12-15 (one series for the account, Logic/DayStreak): the series the daily chest reads, from an account
-- table (account.dayStreak; a save that never counted a day there takes over the old streak of account.dailies).
-- The chest pays `DayStreak.next` of it, the board shows `DayStreak.current`.
function Dailies.series(account: any, today: number): DayStreak.State
	local acc = if type(account) == "table" then account else {}
	local legacy = Dailies.sanitize(acc.dailies)
	return DayStreak.adopt(DayStreak.sanitize(acc.dayStreak), legacy.streak, legacy.last, today)
end

-- Whether the daily chest's shards are due for a character of `level` (once per account and UTC day).
function Dailies.dayShardsDue(state: State, today: number, level: number): boolean
	return level >= Quests.Daily.SHARD_MIN_LEVEL and state.shardDay ~= today
end

-- Whether the weekly chest's shards are due for a character of `level` (once per account and week).
function Dailies.weekShardsDue(state: State, week: number, level: number): boolean
	return level >= Quests.Daily.SHARD_MIN_LEVEL and state.shardWeek ~= week
end

-- total = contracts on the list, complete = done ones (paid or not), claimed = paid ones, need = how many pay (at most
-- total), all = `need` paid (a list with no contract is never all), unpaid = done but not paid (a full backpack).
export type SetProgress = {
	total: number,
	complete: number,
	claimed: number,
	need: number,
	all: boolean,
	unpaid: number,
}

-- How far a contract list is; `need` = contracts that pay (nil: every one, the S159 rule of a full list).
function Dailies.progress(list: any, need: number?): SetProgress
	local total, complete, claimed = 0, 0, 0
	if type(list) == "table" then
		for _, entry in list do
			if type(entry) == "table" and type(entry.objective) == "table" then
				total += 1
				if entry.claimed then
					claimed += 1
					complete += 1
				elseif (entry.progress or 0) >= (entry.objective.n or 1) then
					complete += 1
				end
			end
		end
	end
	local n = math.min(need or total, total)
	return {
		total = total,
		complete = math.min(complete, n),
		claimed = claimed,
		need = n,
		all = total > 0 and claimed >= n,
		unpaid = math.max(0, math.min(complete, n) - claimed),
	}
end

-- Whether the open contracts of a list stop counting: `need` of them are done (paid or waiting for room).
function Dailies.locked(list: any, need: number): boolean
	local p = Dailies.progress(list, need)
	return p.total > 0 and p.complete >= p.need
end

-- Whether contract `index` of a period may be paid now: on the list, done, not paid, and fewer than `need` paid.
function Dailies.canPay(period: any, index: number, need: number): (boolean, string?)
	if type(period) ~= "table" or type(period.list) ~= "table" then
		return false, "error.badRequest"
	end
	local entry = period.list[index]
	if type(entry) ~= "table" or type(entry.objective) ~= "table" or entry.claimed then
		return false, "error.badRequest"
	end
	if (entry.progress or 0) < (entry.objective.n or 1) then
		return false, "quest.error.notDone"
	end
	if Dailies.progress(period.list, need).claimed >= need then
		return false, "quest.set.full"
	end
	return true, nil
end

-- Whether the chest of a period state (character.quests.daily / .weekly) is due now: `need` contracts paid and the
-- chest not taken yet.
function Dailies.bonusDue(period: any, need: number): boolean
	return type(period) == "table" and period.bonus ~= true and Dailies.progress(period.list, need).all
end

-- What a period has for the player: `ready` = done contracts waiting for room in the backpack and the chest when due,
-- `open` = contracts still to do before the chest (the board's "?" / grey "?", the map card, the HUD line).
function Dailies.waiting(period: any, need: number): (number, number)
	if type(period) ~= "table" then
		return 0, 0
	end
	local p = Dailies.progress(period.list, need)
	local ready = p.unpaid + (if Dailies.bonusDue(period, need) then 1 else 0)
	return ready, math.max(0, p.need - p.complete)
end

-- Whether contract `index` may be rerolled with `limit` swaps (Daily.REROLLS anywhere, REROLLS_BOARD at the board):
-- on the list, not paid, not done, the set not full and a swap left.
function Dailies.canReroll(period: any, index: number, limit: number, need: number): (boolean, string?)
	if type(period) ~= "table" or type(period.list) ~= "table" then
		return false, "error.badRequest"
	end
	local entry = period.list[index]
	if type(entry) ~= "table" or entry.claimed then
		return false, "error.badRequest"
	end
	if (entry.progress or 0) >= ((entry.objective or {}).n or 1) then
		return false, "quest.reroll.done"
	end
	if Dailies.locked(period.list, need) then
		return false, "quest.set.full"
	end
	if (period.swaps or 0) >= limit then
		return false, "quest.reroll.used"
	end
	return true, nil
end

-- The swaps left of a period with `limit` swaps.
function Dailies.swapsLeft(period: any, limit: number): number
	local used = if type(period) == "table" then int(period.swaps) else 0
	return math.max(0, limit - used)
end

-- The reward a character gets: `reward` as it is, or (no EXP: the level cap, the Monk's freeze) Daily.capped.
function Dailies.payout(reward: any, level: number, noExp: boolean, chest: boolean?): any
	return if noExp then Quests.Daily.capped(reward, level, chest) else reward
end

-- The most Dragon Shards the chests can pay one account in a week (seven chests of one 7-day cycle and the weekly
-- chest): the documented ceiling of the audit (27) and tests/dailies.spec.
function Dailies.weekShardCap(): number
	local total = 0
	for day = 1, 7 do
		total += Quests.Daily.bonus(Quests.Daily.SHARD_MIN_LEVEL, day).shards or 0
	end
	return total + (Quests.Weekly.bonus(Quests.Daily.SHARD_MIN_LEVEL).shards or 0)
end

return Dailies
