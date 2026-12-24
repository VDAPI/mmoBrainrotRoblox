--!strict
-- VIP benefits (DESIGN-17 §2, S121), pure: the account's VIP state (account.vip), the daily Dragon Shards, the
-- cosmetic of the month, the free instant respawn and the free return to the city. Every function takes the state and
-- `now` from outside (Util/Clock) and returns new tables, never changing its input. Whether the player has VIP is the
-- server's call (MonetizationService.HasVip); nothing here gives EXP, gold, drops or stats (tests/paywall.spec).

local Config = require("../Config")
local Cosmetics = require("../Data/Cosmetics")
local Recipes = require("../Data/Recipes")
local Time = require("./Time")
local Types = require("../Types")

type VipState = Types.VipState

local Vip = {}

local function num(value: any): number
	return if type(value) == "number" and value == value then value else 0
end

-- A full, valid state from whatever was saved (missing or wrong fields get their defaults; months keep only
-- "YYYYMM" keys set to true).
function Vip.sanitize(state: any): VipState
	local s = if type(state) == "table" then state else {}
	local months: { [string]: boolean } = {}
	if type(s.months) == "table" then
		for key, value in s.months do
			if type(key) == "string" and value == true and string.match(key, "^%d%d%d%d%d%d$") then
				months[key] = true
			end
		end
	end
	return {
		shardDay = num(s.shardDay),
		respawnDay = num(s.respawnDay),
		respawnN = num(s.respawnN),
		recallAt = num(s.recallAt),
		months = months,
		endWarned = num(s.endWarned),
		subSeen = s.subSeen == true,
	}
end

-- AUD-sklep (2026-12-15, audit vip P5): whether to warn now that a subscription that does not renew ends soon (within
-- Config.Vip.endWarnDays of `endsAt`, once per end time).
function Vip.endWarnDue(state: any, renewing: boolean?, endsAt: number?, now: number): boolean
	if renewing ~= false or endsAt == nil or endsAt <= now then
		return false
	end
	if endsAt - now > Config.Vip.endWarnDays * 86400 then
		return false
	end
	return Vip.sanitize(state).endWarned ~= endsAt
end

-- The state after the warning about `endsAt`.
function Vip.markEndWarned(state: any, endsAt: number): VipState
	local out = Vip.sanitize(state)
	out.endWarned = endsAt
	return out
end

-- The state with `subSeen` set (true while a subscription is active, false once the "VIP ended" letter is sent).
function Vip.markSubSeen(state: any, seen: boolean): VipState
	local out = Vip.sanitize(state)
	out.subSeen = seen
	return out
end

-- Whether today's shards are still to be given (the first VIP moment of a UTC day).
function Vip.dailyDue(state: any, now: number): boolean
	return Vip.sanitize(state).shardDay ~= Time.dayNumber(now)
end

-- The state after today's shards.
function Vip.claimDaily(state: any, now: number): VipState
	local out = Vip.sanitize(state)
	out.shardDay = Time.dayNumber(now)
	return out
end

-- "YYYYMM" as a month count (year x 12 + month - 1), nil for anything else.
local function monthIndex(monthKey: string): number?
	local year, month = string.match(monthKey, "^(%d%d%d%d)(%d%d)$")
	if not year or not month then
		return nil
	end
	local m = tonumber(month) :: number
	if m < 1 or m > 12 then
		return nil
	end
	return (tonumber(year) :: number) * 12 + m - 1
end

-- The dated VIP cosmetics of `list` (obtain.vipMonth), the first of each month, ordered by month: the rotation pool.
function Vip.pool(list: { Cosmetics.Def }?): { { month: string, id: string } }
	local out: { { month: string, id: string } } = {}
	local seen: { [string]: boolean } = {}
	for _, def in list or Cosmetics.list do
		local month = def.obtain and def.obtain.vipMonth
		if month and monthIndex(month) and not seen[month] then
			seen[month] = true
			table.insert(out, { month = month, id = def.id })
		end
	end
	table.sort(out, function(a, b)
		return a.month < b.month
	end)
	return out
end

-- Position (1-based) of the pool entry a month after the last dated one stands for (AUD-sklep 2026-12-15, audit vip:
-- the calendar ends; the months after it go round the pool in order, so no month is ever empty), or nil.
local function rotationIndex(monthKey: string, pool: { { month: string, id: string } }): number?
	local at = monthIndex(monthKey)
	local last = pool[#pool]
	local lastAt = last and monthIndex(last.month)
	if at == nil or lastAt == nil or at <= lastAt then
		return nil
	end
	return (at - lastAt - 1) % #pool + 1
end

-- The VIP cosmetic of the month `monthKey` ("YYYYMM"): the first cosmetic of `list` (default Data/Cosmetics) with
-- obtain.vipMonth == monthKey; after the last dated month the pool in order, round and round (AUD-sklep); before the
-- first one nil.
function Vip.monthCosmetic(monthKey: string, list: { Cosmetics.Def }?): string?
	local pool = Vip.pool(list)
	for _, entry in pool do
		if entry.month == monthKey then
			return entry.id
		end
	end
	local index = rotationIndex(monthKey, pool)
	return if index then pool[index].id else nil
end

-- The cosmetic to give now: the month has one, it was not given yet and the account does not own it. An owned one
-- (e.g. from /cosmetic all) returns nil; the server still marks the month as done. A rotation month (after the
-- calendar) gives the next pool cosmetic the account lacks instead of an owned one (nil once it owns them all).
function Vip.monthDue(state: any, monthKey: string, owned: { [string]: boolean }, list: { Cosmetics.Def }?): string?
	local id = Vip.monthCosmetic(monthKey, list)
	if id == nil or Vip.sanitize(state).months[monthKey] == true then
		return nil
	end
	if owned[id] ~= true then
		return id
	end
	local pool = Vip.pool(list)
	local start = rotationIndex(monthKey, pool)
	if start == nil then
		return nil
	end
	for step = 1, #pool - 1 do
		local entry = pool[(start - 1 + step) % #pool + 1]
		if owned[entry.id] ~= true then
			return entry.id
		end
	end
	return nil
end

-- The state with `monthKey` marked as done.
function Vip.markMonth(state: any, monthKey: string): VipState
	local out = Vip.sanitize(state)
	out.months[monthKey] = true
	return out
end

-- Free instant respawns left today.
function Vip.respawnLeft(state: any, now: number): number
	local s = Vip.sanitize(state)
	local used = if s.respawnDay == Time.dayNumber(now) then s.respawnN else 0
	return math.max(0, Config.Vip.freeRespawnsPerDay - used)
end

-- The state after one free respawn today.
function Vip.useRespawn(state: any, now: number): VipState
	local out = Vip.sanitize(state)
	local day = Time.dayNumber(now)
	out.respawnN = (if out.respawnDay == day then out.respawnN else 0) + 1
	out.respawnDay = day
	return out
end

-- Seconds until the next free return to the city (0 = available).
function Vip.recallLeft(state: any, now: number): number
	local s = Vip.sanitize(state)
	if s.recallAt <= 0 then
		return 0
	end
	return math.max(0, s.recallAt + Config.Vip.freeRecallCooldown - now)
end

-- The state after a successful free return at `now`.
function Vip.useRecall(state: any, now: number): VipState
	local out = Vip.sanitize(state)
	out.recallAt = now
	return out
end

-- The state with today's benefits reset (admin /vip reset): the months stay.
function Vip.reset(state: any): VipState
	local out = Vip.sanitize(state)
	out.shardDay = 0
	out.respawnDay = 0
	out.respawnN = 0
	out.recallAt = 0
	return out
end

export type Benefit = { key: string, icon: string, args: { [string]: any }? }

-- The rows of the VIP window (texts vip.benefit.<key>), with their numbers from Config.Vip, so the window and the
-- test read the same. `pct` and `base` are percents (the window formats them with the language's decimal mark).
Vip.BENEFITS = table.freeze({
	{ key = "shards", icon = "◆", args = { n = Config.Vip.dailyShards } },
	{ key = "title", icon = "★" },
	{ key = "alchemy", icon = "◈", args = { n = Recipes.QUEUE_SLOTS_VIP - Recipes.QUEUE_SLOTS } },
	{
		key = "auction",
		icon = "≡",
		-- AUD-sklep (audit vip P6): the extra listings only, the sale fee is everyone's (Config.Vip.auctionFeeMul = 1)
		args = { n = Config.Vip.auctionExtraListings },
	},
	{ key = "recall", icon = "»", args = { min = Config.Vip.freeRecallCooldown // 60 } },
	{ key = "respawn", icon = "✽", args = { n = Config.Vip.freeRespawnsPerDay } },
	{ key = "month", icon = "❖" },
} :: { Benefit })

return Vip
