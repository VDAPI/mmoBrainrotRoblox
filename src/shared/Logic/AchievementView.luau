--!strict
-- Kronika Czynów (powroty/kronika 2026-12-15): the view model of the Kronika tab of the book (AchievementsWindow/
-- Chronicle), the HUD suggestion, the deed toast and the profile. Pure (Lune tests): it reads a Logic/Achievements state
-- and the data, never a rule of its own (progress only through Achievements.progress / isDone).
--   summary(st)              Glory, the next milestone, done / total and per category
--   rows(st, cat, filter)    a category's list: a series (`after`) folded to its current step, a secret not done as
--                            "???"; order: in progress (closest first), not started, done (newest first)
--   nearest(st, n)           the n deeds closest to done (the tab's top, never a secret)
--   suggestion(st, minPct)   the one deed the HUD offers (a counter deed at minPct or more)
--   detail(st, id)           one step with its series
--   rewardLines(reward)      a deed's or a milestone's reward as names (a title, a cosmetic)
--   milestones(st)           every Glory milestone with reached / given
--   recent(st, n), showcase(st, n)  the latest deeds / the proudest (highest rank, then newest) for the profile
--   nextFor(st, counter)     the next deed of a counter (the statistics book's "to the next threshold")
--   read(account, character) a read-only state over the replicated save

local AchData = require("../Data/Achievements")
local Achievements = require("./Achievements")
local Cosmetics = require("../Data/Cosmetics")
local Titles = require("../Data/Titles")

type AchDef = AchData.AchDef
type State = Achievements.State

-- kind: "title" | "cosmetic"; `nameKey` of the title or cosmetic.
export type RewardLine = { kind: string, id: string, nameKey: string }

export type Step = { id: string, goal: number, rank: string, done: boolean, doneAt: number? }

export type Row = {
	id: string,
	cat: string,
	rank: string,
	points: number,
	nameKey: string,
	descKey: string?, -- nil for a hidden (secret, not done) one
	args: { goal: number, n: number? },
	value: number,
	goal: number,
	pct: number, -- 0..1
	done: boolean,
	doneAt: number?,
	reward: { RewardLine },
	hidden: boolean,
	secret: boolean,
	feat: boolean,
	next: string?, -- the next step of the series
	steps: { Step }, -- the whole series (empty for a single deed)
}

export type CatCount = { done: number, total: number }
export type Summary = {
	glory: number,
	gloryMax: number,
	done: number,
	total: number,
	byCat: { [string]: CatCount },
	next: AchData.Milestone?, -- the next Glory milestone (nil after the last)
	prev: number, -- the Glory of the last milestone reached (0 before the first)
}

export type MilestoneRow = { id: string, glory: number, reward: { RewardLine }, reached: boolean, given: boolean }
export type Recent = { id: string, at: number }

local AchievementView = {}

AchievementView.SECRET_NAME = "ach.secret.name"
AchievementView.FILTERS = table.freeze({ "all", "open", "done" })
-- The rank of a row as an order (bronze 1 … legendary 4).
AchievementView.RANK_INDEX = table.freeze((function(): { [string]: number }
	local out: { [string]: number } = {}
	for i, rank in AchData.RANK_ORDER do
		out[rank] = i
	end
	return out
end)())

-- Series --------------------------------------------------------------------------------------------------------------

local order: { [string]: number } = {}
local children: { [string]: { AchDef } } = {}
for i, def in AchData.list do
	order[def.id] = i
	if def.after then
		local list = children[def.after]
		if not list then
			list = {}
			children[def.after] = list
		end
		table.insert(list, def)
	end
end

local chains: { [string]: { AchDef } } = {}

local function rootOf(def: AchDef): AchDef
	local current = def
	local guard = 0
	while current.after and AchData.get(current.after) and guard < 32 do
		current = AchData.get(current.after) :: AchDef
		guard += 1
	end
	return current
end

-- The steps of the series of `def` in order (the def alone when it has no series).
function AchievementView.chainOf(def: AchDef): { AchDef }
	local root = rootOf(def)
	local cached = chains[root.id]
	if cached then
		return cached
	end
	local chain: { AchDef } = {}
	local function walk(step: AchDef)
		if #chain > 32 then
			return
		end
		table.insert(chain, step)
		local kids: { AchDef } = children[step.id] or {}
		for _, child in kids do
			walk(child)
		end
	end
	walk(root)
	chains[root.id] = chain
	return chain
end

-- Rewards -------------------------------------------------------------------------------------------------------------

-- A reward (a deed's or a milestone's) as named lines.
function AchievementView.rewardLines(r: AchData.Reward?): { RewardLine }
	local out: { RewardLine } = {}
	if not r then
		return out
	end
	if r.title then
		local title = Titles.get(r.title)
		if title then
			table.insert(out, { kind = "title", id = r.title, nameKey = title.nameKey })
		end
	end
	if r.cosmetic then
		local cosmetic = Cosmetics.get(r.cosmetic)
		if cosmetic then
			table.insert(out, { kind = "cosmetic", id = r.cosmetic, nameKey = cosmetic.nameKey })
		end
	end
	return out
end

-- Rows ----------------------------------------------------------------------------------------------------------------

local function steps(st: State, chain: { AchDef }): { Step }
	local out: { Step } = {}
	if #chain < 2 then
		return out
	end
	for _, step in chain do
		local doneAt = st.acc.done[step.id]
		table.insert(out, {
			id = step.id,
			goal = Achievements.goalOf(step),
			rank = step.rank,
			done = doneAt ~= nil,
			doneAt = doneAt,
		})
	end
	return out
end

-- The row of one step (`chain` its series, `index` its place there).
local function rowOf(st: State, chain: { AchDef }, index: number): Row
	local def = chain[index]
	local value, goal = Achievements.progress(st, def)
	local doneAt = st.acc.done[def.id]
	local done = doneAt ~= nil
	local hidden = def.secret == true and not done
	if hidden then
		value, goal = 0, 0
	end
	local nextDef = chain[index + 1]
	return {
		id = def.id,
		cat = def.cat,
		rank = def.rank,
		points = def.points,
		nameKey = if hidden then AchievementView.SECRET_NAME else `ach.{def.id}.name`,
		descKey = if hidden then nil else `ach.{def.id}.desc`,
		args = { goal = goal, n = Achievements.featArg(def) },
		value = if done then math.max(value, goal) else value,
		goal = goal,
		pct = if done then 1 elseif goal > 0 then math.clamp(value / goal, 0, 1) else 0,
		done = done,
		doneAt = doneAt,
		reward = if hidden then {} else AchievementView.rewardLines(def.reward),
		hidden = hidden,
		secret = def.secret == true,
		feat = def.feat == true or def.key ~= nil and def.counter == "feats",
		next = if nextDef then nextDef.id else nil,
		steps = if hidden then {} else steps(st, chain),
	}
end

local function rankOf(row: Row): number
	if row.done then
		return 3
	end
	return if row.value > 0 then 1 else 2
end

local function sortRows(out: { Row })
	table.sort(out, function(a: Row, b: Row): boolean
		local ra, rb = rankOf(a), rankOf(b)
		if ra ~= rb then
			return ra < rb
		end
		if ra == 1 and a.pct ~= b.pct then
			return a.pct > b.pct
		end
		if ra == 3 and a.doneAt ~= b.doneAt then
			return (a.doneAt or 0) > (b.doneAt or 0)
		end
		return (order[a.id] or 0) < (order[b.id] or 0)
	end)
end

-- The current step of a series (`filter` "done": its highest done step; nil when none fits).
local function stepIndex(st: State, chain: { AchDef }, filter: string?): number?
	if filter == "done" then
		for i = #chain, 1, -1 do
			if Achievements.isDone(st, chain[i]) then
				return i
			end
		end
		return nil
	end
	for i, step in chain do
		if not Achievements.isDone(st, step) then
			return i
		end
	end
	return #chain
end

-- The list of a category (`cat` nil = every category); `filter` "all" | "open" | "done".
function AchievementView.rows(st: State, cat: string?, filter: string?): { Row }
	local out: { Row } = {}
	local seen: { [string]: boolean } = {}
	for _, def in AchData.list do
		if cat ~= nil and def.cat ~= cat then
			continue
		end
		local chain = AchievementView.chainOf(def)
		local root = chain[1]
		if seen[root.id] then
			continue
		end
		seen[root.id] = true
		local index = stepIndex(st, chain, filter)
		if index == nil then
			continue
		end
		local row = rowOf(st, chain, index)
		if filter == "open" and row.done then
			continue
		end
		table.insert(out, row)
	end
	sortRows(out)
	return out
end

-- The `n` deeds closest to done: started, not done, not hidden; the highest share first (then the lower rank).
function AchievementView.nearest(st: State, n: number): { Row }
	local open: { Row } = {}
	for _, row in AchievementView.rows(st, nil, "open") do
		if not row.hidden and row.value > 0 and row.goal > 0 then
			table.insert(open, row)
		end
	end
	table.sort(open, function(a: Row, b: Row): boolean
		if a.pct ~= b.pct then
			return a.pct > b.pct
		end
		if a.points ~= b.points then
			return a.points < b.points
		end
		return (order[a.id] or 0) < (order[b.id] or 0)
	end)
	local out: { Row } = {}
	for i = 1, math.min(n, #open) do
		table.insert(out, open[i])
	end
	return out
end

-- The deed the HUD offers by itself: a counter deed (a goal above 1, never a feat or a secret) at `minPct` or more,
-- the closest first. Nil when none is that close.
function AchievementView.suggestion(st: State, minPct: number): Row?
	for _, row in AchievementView.nearest(st, #AchData.list) do
		if row.pct >= minPct and row.goal > 1 and not row.feat and not row.secret then
			return row
		end
	end
	return nil
end

-- One step (`id`) with its series (nil for an unknown id).
function AchievementView.detail(st: State, id: string): Row?
	local def = AchData.get(id)
	if not def then
		return nil
	end
	local chain = AchievementView.chainOf(def)
	local index = table.find(chain, def) or 1
	return rowOf(st, chain, index)
end

-- The next deed of `counter` not done yet (the lowest goal), nil when every one is done. Secrets are left out.
function AchievementView.nextFor(st: State, counter: string): Row?
	local best: AchDef? = nil
	local defs: { AchDef } = AchData.byCounter[counter] or {}
	for _, def in defs do
		if def.secret or def.key or Achievements.isDone(st, def) then
			continue
		end
		if best == nil or Achievements.goalOf(def) < Achievements.goalOf(best) then
			best = def
		end
	end
	return if best then AchievementView.detail(st, best.id) else nil
end

-- Summary -------------------------------------------------------------------------------------------------------------

function AchievementView.summary(st: State): Summary
	local out: Summary = {
		glory = Achievements.glory(st),
		gloryMax = Achievements.gloryMax(),
		done = 0,
		total = 0,
		byCat = {},
		next = Achievements.nextMilestone(st),
		prev = 0,
	}
	for _, cat in AchData.CATEGORIES do
		out.byCat[cat] = { done = 0, total = 0 }
	end
	for _, def in AchData.list do
		local cat = out.byCat[def.cat]
		if not cat then
			cat = { done = 0, total = 0 }
			out.byCat[def.cat] = cat
		end
		out.total += 1
		cat.total += 1
		if Achievements.isDone(st, def) then
			out.done += 1
			cat.done += 1
		end
	end
	for _, m in AchData.GLORY do
		if m.glory <= out.glory then
			out.prev = m.glory
		end
	end
	return out
end

function AchievementView.milestones(st: State): { MilestoneRow }
	local glory = Achievements.glory(st)
	local out: { MilestoneRow } = {}
	for _, m in AchData.GLORY do
		table.insert(out, {
			id = m.id,
			glory = m.glory,
			reward = AchievementView.rewardLines(m.reward),
			reached = glory >= m.glory,
			given = st.acc.done[m.id] ~= nil,
		})
	end
	return out
end

-- Profile -------------------------------------------------------------------------------------------------------------

local function doneList(st: State): { Recent }
	local all: { Recent } = {}
	for id, at in st.acc.done do
		if type(at) == "number" and AchData.get(id) then
			table.insert(all, { id = id, at = at })
		end
	end
	return all
end

local function firstN(list: { Recent }, n: number): { Recent }
	local out: { Recent } = {}
	for i = 1, math.min(n, #list) do
		table.insert(out, list[i])
	end
	return out
end

-- The `n` latest deeds (newest first).
function AchievementView.recent(st: State, n: number): { Recent }
	local all = doneList(st)
	table.sort(all, function(a: Recent, b: Recent): boolean
		if a.at ~= b.at then
			return a.at > b.at
		end
		return a.id < b.id
	end)
	return firstN(all, n)
end

-- The `n` proudest deeds: the highest rank, then the newest.
function AchievementView.showcase(st: State, n: number): { Recent }
	local all = doneList(st)
	local rank = AchievementView.RANK_INDEX
	table.sort(all, function(a: Recent, b: Recent): boolean
		local ra = rank[(AchData.get(a.id) :: AchDef).rank] or 0
		local rb = rank[(AchData.get(b.id) :: AchDef).rank] or 0
		if ra ~= rb then
			return ra > rb
		end
		if a.at ~= b.at then
			return a.at > b.at
		end
		return a.id < b.id
	end)
	return firstN(all, n)
end

-- A read-only state over replicated (or any) save branches: the branch tables are fresh wrappers, so the repairs of
-- Achievements.state never touch the mirror of the client.
function AchievementView.read(account: any, character: any): State
	local function wrap(raw: any, chr: boolean): any
		local b: any = if type(raw) == "table" then raw else {}
		return {
			c = if type(b.c) == "table" then b.c else {},
			s = if type(b.s) == "table" then b.s else {},
			done = if type(b.done) == "table" then b.done else {},
			-- S151c: the bestiary (read only: Bestiary.repair keeps good tables as they are)
			b = if chr and type(b.b) == "table" then b.b else nil,
			bd = if chr and type(b.bd) == "table" then b.bd else nil,
		}
	end
	local acc = { ach = wrap(if type(account) == "table" then account.ach else nil, false) }
	local chr = { ach = wrap(if type(character) == "table" then character.ach else nil, true) }
	return Achievements.state(acc, chr)
end

return table.freeze(AchievementView)
