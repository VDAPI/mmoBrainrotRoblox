--!strict
-- Guild bank (S159g, DESIGN §19): gold out of the treasury and the item vault, with the rights and daily limits of
-- the ranks (Logic/Guild.can / limit) and every move in the guild log. Pure: runs in Lune and inside the UpdateAsync
-- callback of the guild record; mutations change `guild` in place and return (ok, errorKey?), nothing on failure.
-- The vault is `guild.vault`: slot ("1".."N") -> ItemInstance; N = GuildBank.vaultSize (grows with the guild level).
-- Bound items never go in (like trading); a smaller vault never loses items (the slots above N can only be emptied).
-- 2026-12-15 (audyt-spolecznosc, skarbiec): gold and item moves go to the bank ledger (Guild.addLedger, P3) and to the
-- week's rows per member (`bankWeek`, P3/P4); the biggest givers of a finished week are its patrons (cosmetic title
-- only, never guild EXP: gold can be bought); a fresh rank waits Rules.bankGraceHours before taking (P5); a stack
-- counts one item of the daily limit per Rules.stackUnit pieces (P6); the treasury's goal (P2) is a guild skill level
-- or a feast, picked by whoever may spend (the "upgrade" right), else the cheapest skill level open now.

local Binding = require("./Binding")
local GuildProgressData = require("../Data/GuildProgress")
local GuildSkills = require("../Data/GuildSkills")
local Guild = require("./Guild")
local ItemValue = require("./ItemValue")

local Rules = GuildProgressData.Rules

local GuildBank = {}

type GuildData = Guild.GuildData
type BankRow = Guild.BankRow

-- Bank week (P3/P4) -------------------------------------------------------------------------------------------------

export type Podium = { key: string, name: string, score: number }

-- What a week's row gives the guild: gold in plus the value of the items put in, minus the value of those taken
-- (a member who puts an item in and takes it back gains nothing).
function GuildBank.score(row: BankRow?): number
	if type(row) ~= "table" then
		return 0
	end
	return (row.gi or 0) + math.max(0, (row.pv or 0) - (row.tv or 0))
end

-- The biggest givers of the week in `bankWeek` (members still in the guild, score > 0), best first, ties by name.
function GuildBank.podium(guild: any?, count: number?): { Podium }
	local out: { Podium } = {}
	local week = type(guild) == "table" and guild.bankWeek
	if type(week) ~= "table" or type(week.by) ~= "table" then
		return out
	end
	for key, row in week.by do
		local member = guild.members and guild.members[key]
		local score = GuildBank.score(row)
		if member and score > 0 then
			table.insert(out, { key = key, name = member.name, score = score })
		end
	end
	table.sort(out, function(a, b)
		if a.score ~= b.score then
			return a.score > b.score
		end
		return a.name < b.name
	end)
	local n = count or Rules.patronCount
	while #out > n do
		table.remove(out)
	end
	return out
end

-- Starts `week` in the bank rows. When the record held an older week, its podium becomes the patrons (log line
-- "patrons"); returns their member keys when that week was the one right before `week` (the caller grants the
-- title; an older week is history only), else nil.
function GuildBank.ensureWeek(guild: GuildData, week: number, now: number): { string }?
	local current = guild.bankWeek
	if type(current) == "table" and current.w == week then
		return nil
	end
	guild.bankWeek = { w = week, by = {} }
	if type(current) ~= "table" or current.w >= week then
		return nil
	end
	local podium = GuildBank.podium({ members = guild.members, bankWeek = current })
	if #podium == 0 then
		return nil
	end
	local keys, names = {}, {}
	for _, place in podium do
		table.insert(keys, place.key)
		table.insert(names, place.name)
	end
	guild.patrons = { w = current.w, keys = keys, names = names }
	Guild.addLog(guild, { t = now, k = "patrons", n = table.concat(names, ", ") })
	return if current.w == week - 1 then keys else nil
end

-- Whether `key` is a patron of the week before `week`.
function GuildBank.isPatron(guild: any?, key: string, week: number): boolean
	local patrons = type(guild) == "table" and guild.patrons
	if type(patrons) ~= "table" or patrons.w ~= week - 1 or type(patrons.keys) ~= "table" then
		return false
	end
	return table.find(patrons.keys, key) ~= nil
end

-- Adds to the week's row of a member (call ensureWeek first).
local function track(guild: GuildData, key: string, field: string, amount: number)
	local week = guild.bankWeek
	if type(week) ~= "table" then
		return
	end
	local row: any = week.by[key] or {}
	week.by[key] = row
	row[field] = (row[field] or 0) + amount
end

-- The merchant value of an item as the bank counts it (0 for items merchants do not buy: no patron by junk).
function GuildBank.itemValue(item: any): number
	if type(item) ~= "table" or type(item.id) ~= "string" then
		return 0
	end
	local ok, value = pcall(ItemValue.sellPrice, item)
	return if ok and type(value) == "number" then value else 0
end

export type SummaryRow = { name: string, gi: number, go: number, pn: number, tn: number }

-- This week's bank moves per member, biggest movers first (the ledger's summary, P3).
function GuildBank.summary(guild: any?, week: number): { SummaryRow }
	local out: { SummaryRow } = {}
	local current = type(guild) == "table" and guild.bankWeek
	if type(current) ~= "table" or current.w ~= week or type(current.by) ~= "table" then
		return out
	end
	for key, row in current.by do
		local member = guild.members and guild.members[key]
		if member then
			table.insert(out, {
				name = member.name,
				gi = row.gi or 0,
				go = row.go or 0,
				pn = row.pn or 0,
				tn = row.tn or 0,
			})
		end
	end
	table.sort(out, function(a, b)
		local x, y = a.gi + a.go, b.gi + b.go
		if x ~= y then
			return x > y
		end
		if a.pn + a.tn ~= b.pn + b.tn then
			return a.pn + a.tn > b.pn + b.tn
		end
		return a.name < b.name
	end)
	return out
end

-- Grace and limits (P5/P6) -----------------------------------------------------------------------------------------

-- Seconds before a member with a fresh rank may take from the bank (0 = may; the leader never waits).
function GuildBank.graceLeft(member: any?, now: number): number
	if type(member) ~= "table" or member.rank == "leader" or type(member.rankAt) ~= "number" then
		return 0
	end
	return math.max(0, member.rankAt + Rules.bankGraceHours * 3600 - now)
end

-- How many items of the daily limit taking `item` uses: one per Rules.stackUnit pieces of a stack, at least one.
function GuildBank.itemCost(item: any?): number
	local n = if type(item) == "table" then tonumber(item.n) or 1 else 1
	return math.max(1, math.ceil(n / Rules.stackUnit))
end

-- Whether a withdrawal of `amount` from a treasury of `before` is big enough for a red log line.
function GuildBank.isBig(amount: number, before: number): boolean
	return amount > Rules.bigWithdrawShare * math.max(0, before)
end

-- Goal (P2) ---------------------------------------------------------------------------------------------------------

export type Goal = {
	kind: string, -- "skill" | "feast"
	id: string,
	cost: number,
	level: number?, -- the skill level it buys
	locked: boolean, -- the guild level does not open it yet
	auto: boolean, -- nobody picked it: the cheapest skill level open now
}

local function skillGoal(guild: GuildData, id: string, auto: boolean): Goal?
	if not GuildSkills.get(id) then
		return nil
	end
	local level = Guild.skillLevel(guild.skills, id)
	local cost = Guild.upgradeCost(id, level)
	if not cost then
		return nil
	end
	local locked = Guild.level(guild) < Guild.skillUnlock(level + 1)
	return { kind = "skill", id = id, cost = cost, level = level + 1, locked = locked, auto = auto }
end

-- What the treasury saves for now.
function GuildBank.goalOf(guild: GuildData, now: number): Goal?
	local picked = guild.bankGoal
	if type(picked) == "table" then
		if picked.k == "skill" then
			local goal = skillGoal(guild, picked.id, false)
			if goal then
				return goal
			end
		elseif picked.k == "feast" then
			local def = GuildSkills.feastById[picked.id]
			local cost = def and Guild.feastCost(picked.id, Guild.activeCount(guild, now))
			if def and cost then
				return {
					kind = "feast",
					id = picked.id,
					cost = cost,
					level = nil,
					locked = Guild.level(guild) < def.guildLevel,
					auto = false,
				}
			end
		end
	end
	local best: Goal? = nil
	for _, def in GuildSkills.list do
		local goal = skillGoal(guild, def.id, true)
		if goal and not goal.locked and (best == nil or goal.cost < best.cost) then
			best = goal
		end
	end
	return best
end

-- Picks the goal (kind "skill" or "feast", or "" to go back to the automatic one); the "upgrade" right.
function GuildBank.setGoal(guild: GuildData?, key: string, kind: string, id: string): (boolean, string?)
	if not guild or guild.disbanded then
		return false, "guild.error.gone"
	end
	local member = guild.members[key]
	if not member or not Guild.can(member.rank, "upgrade", guild) then
		return false, "guild.error.permission"
	end
	if kind == "" then
		if guild.bankGoal == nil then
			return false, "guild.error.sameGoal"
		end
		guild.bankGoal = nil
	elseif
		(kind == "skill" and GuildSkills.get(id) ~= nil) or (kind == "feast" and GuildSkills.feastById[id] ~= nil)
	then
		local current = guild.bankGoal
		if type(current) == "table" and current.k == kind and current.id == id then
			return false, "guild.error.sameGoal"
		end
		guild.bankGoal = { k = kind :: string, id = id }
	else
		return false, "error.badRequest"
	end
	guild.version = (guild.version or 0) + 1
	return true, nil
end

-- Gold in (Guild.deposit) with the week's row; `week` = Time.weekNumber(now).
function GuildBank.deposit(
	guild: GuildData?,
	key: string,
	amount: number,
	now: number,
	week: number
): (boolean, string?)
	local ok, err = Guild.deposit(guild, key, amount)
	if not ok then
		return false, err
	end
	local g = guild :: GuildData
	GuildBank.ensureWeek(g, week, now)
	track(g, key, "gi", amount)
	return true, nil
end

function GuildBank.vaultSize(guild: any?): number
	return Rules.vaultBase + Rules.vaultPerLevel * (Guild.level(guild) - 1)
end

-- What a member took from the bank on UTC day `day` (zeros on another day).
function GuildBank.used(member: any?, day: number): { d: number, gold: number, items: number }
	local use = type(member) == "table" and member.day
	if type(use) == "table" and use.d == day then
		return { d = day, gold = tonumber(use.gold) or 0, items = tonumber(use.items) or 0 }
	end
	return { d = day, gold = 0, items = 0 }
end

-- How much more a member may take today: (gold, items); math.huge for the leader.
function GuildBank.left(guild: any?, member: any?, day: number): (number, number)
	if type(member) ~= "table" then
		return 0, 0
	end
	local use = GuildBank.used(member, day)
	local gold = if Guild.can(member.rank, "withdrawGold", guild)
		then math.max(0, Guild.limit(guild, member.rank, "gold") - use.gold)
		else 0
	local items = if Guild.can(member.rank, "takeItem", guild)
		then math.max(0, Guild.limit(guild, member.rank, "items") - use.items)
		else 0
	return gold, items
end

local function alive(guild: GuildData?): (boolean, string?)
	if not guild or guild.disbanded then
		return false, "guild.error.gone"
	end
	return true, nil
end

-- The first free vault slot within the size, or nil.
function GuildBank.freeSlot(guild: GuildData): number?
	local vault = guild.vault or {}
	for i = 1, GuildBank.vaultSize(guild) do
		if vault[tostring(i)] == nil then
			return i
		end
	end
	return nil
end

function GuildBank.count(guild: any?): number
	local n = 0
	if type(guild) == "table" and type(guild.vault) == "table" then
		for _ in guild.vault do
			n += 1
		end
	end
	return n
end

-- Gold out of the treasury to the member (the caller gives it to the character after the write).
function GuildBank.withdrawGold(
	guild: GuildData?,
	key: string,
	amount: number,
	now: number,
	day: number,
	week: number?
): (boolean, string?)
	local ok, err = alive(guild)
	if not ok then
		return false, err
	end
	local g = guild :: GuildData
	local member = g.members[key]
	if not member then
		return false, "guild.error.notMember"
	end
	if not Guild.can(member.rank, "withdrawGold", g) then
		return false, "guild.error.permission"
	end
	if amount ~= math.floor(amount) or amount < 1 or amount > GuildSkills.Rules.maxDeposit then
		return false, "guild.error.amount"
	end
	if GuildBank.graceLeft(member, now) > 0 then
		return false, "guild.error.grace"
	end
	if g.treasury < amount then
		return false, "guild.error.treasury"
	end
	local gold = GuildBank.left(g, member, day)
	if amount > gold then
		return false, "guild.error.dailyLimit"
	end
	local use = GuildBank.used(member, day)
	use.gold += amount
	member.day = use
	local big = GuildBank.isBig(amount, g.treasury)
	g.treasury -= amount
	Guild.addLedger(g, { t = now, k = "withdraw", n = member.name, a = amount, w = if big then true else nil })
	if big then
		Guild.addLog(g, { t = now, k = "withdraw", n = member.name, a = amount, w = true })
	end
	if week then
		GuildBank.ensureWeek(g, week, now)
		track(g, key, "go", amount)
	end
	g.version = (g.version or 0) + 1
	return true, nil
end

-- An item into the vault: into `slot` when it is free and within the size, else the first free slot.
function GuildBank.putItem(
	guild: GuildData?,
	key: string,
	item: any,
	slot: number?,
	now: number,
	week: number?
): (boolean, string?)
	local ok, err = alive(guild)
	if not ok then
		return false, err
	end
	local g = guild :: GuildData
	local member = g.members[key]
	if not member then
		return false, "guild.error.notMember"
	end
	if not Guild.can(member.rank, "putItem", g) then
		return false, "guild.error.permission"
	end
	if type(item) ~= "table" or type(item.id) ~= "string" then
		return false, "error.badRequest"
	end
	if item.locked then
		return false, "guild.error.itemLocked" -- audit 2026-10-21: a padlocked item stays with its owner (Trade.canOffer)
	end
	if Binding.isBound(item) then
		return false, "trade.error.bound"
	end
	local vault = g.vault or {}
	g.vault = vault
	local target: number? = nil
	if slot and slot >= 1 and slot <= GuildBank.vaultSize(g) and vault[tostring(slot)] == nil then
		target = slot
	else
		target = GuildBank.freeSlot(g)
	end
	if not target then
		return false, "guild.error.vaultFull"
	end
	vault[tostring(target)] = table.clone(item)
	Guild.addLedger(g, { t = now, k = "put", n = member.name, i = item.id, r = item.rarity, a = item.n })
	if week then
		GuildBank.ensureWeek(g, week, now)
		track(g, key, "pn", 1)
		track(g, key, "pv", GuildBank.itemValue(item))
	end
	g.version = (g.version or 0) + 1
	return true, nil
end

-- An item out of the vault. `uid` must still be in `slot` (another member may have taken it). Returns the item as
-- a third value on success.
function GuildBank.takeItem(
	guild: GuildData?,
	key: string,
	slot: number,
	uid: string,
	now: number,
	day: number,
	week: number?
): (boolean, string?, any?)
	local ok, err = alive(guild)
	if not ok then
		return false, err, nil
	end
	local g = guild :: GuildData
	local member = g.members[key]
	if not member then
		return false, "guild.error.notMember", nil
	end
	if not Guild.can(member.rank, "takeItem", g) then
		return false, "guild.error.permission", nil
	end
	local vault = g.vault or {}
	local item = vault[tostring(slot)]
	if type(item) ~= "table" or item.uid ~= uid then
		return false, "error.stale", nil
	end
	if GuildBank.graceLeft(member, now) > 0 then
		return false, "guild.error.grace", nil
	end
	local cost = GuildBank.itemCost(item)
	local _, items = GuildBank.left(g, member, day)
	if items < cost then
		return false, if items >= 1 then "guild.error.stackLimit" else "guild.error.dailyLimit", nil
	end
	local use = GuildBank.used(member, day)
	use.items += cost
	member.day = use
	vault[tostring(slot)] = nil
	Guild.addLedger(g, { t = now, k = "take", n = member.name, i = item.id, r = item.rarity, a = item.n })
	if week then
		GuildBank.ensureWeek(g, week, now)
		track(g, key, "tn", 1)
		track(g, key, "tv", GuildBank.itemValue(item))
	end
	g.version = (g.version or 0) + 1
	return true, nil, item
end

-- Moves an item between two vault slots (any member who may take items); swaps when the target holds one.
function GuildBank.move(guild: GuildData?, key: string, from: number, to: number): (boolean, string?)
	local ok, err = alive(guild)
	if not ok then
		return false, err
	end
	local g = guild :: GuildData
	local member = g.members[key]
	if not member then
		return false, "guild.error.notMember"
	end
	if not Guild.can(member.rank, "putItem", g) then
		return false, "guild.error.permission"
	end
	local size = GuildBank.vaultSize(g)
	local vault = g.vault or {}
	g.vault = vault
	local a, b = tostring(from), tostring(to)
	if from == to or to < 1 or to > size or vault[a] == nil then
		return false, "error.stale"
	end
	vault[a], vault[b] = vault[b], vault[a]
	g.version = (g.version or 0) + 1
	return true, nil
end

return GuildBank
