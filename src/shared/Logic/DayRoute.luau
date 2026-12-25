--!strict
-- "Today's route" of the notice board (owner 2026-12-15, audit R01 powtarzalne): the hunting ground where most of
-- the character's open kill goals overlap (the daily and weekly notices and the active hunting contracts), so the
-- board can say "Wolf Hills: 3 goals at once" instead of sending the player to three places. Pure (Lune); the
-- grounds are the contracts' pool (Logic/Prey.allGrounds).
-- A goal matches a ground when it is a kill goal and: names that area, or names a monster kind living there, or (an
-- open hunt / elites with `lvMin`) the ground's levels reach `lvMin` and start at or below the character's level.
-- Cave goals (Elite II by region) and everything else (gathering, fishing, the smith, duels) match no ground.

local Absorbed = require("../Data/Areas/Absorbed")
local Contracts = require("./Contracts")
local Dailies = require("./Dailies")
local Quests = require("../Data/Quests")
local Prey = require("./Prey")

local DayRoute = {}

export type Source = "daily" | "weekly" | "contract"
export type Goal = {
	source: Source,
	index: number, -- the list index (daily / weekly) or the contract's level
	template: string?, -- daily / weekly template id
	objective: any,
}
export type Route = {
	map: string,
	area: string,
	goals: { Goal },
}

-- The open kill goals of `quests` (character.quests): unclaimed and unfinished notices of today and this week and
-- the active hunting contracts not yet complete. Powroty merge: a set whose PER_DAY / PER_WEEK notices are done adds
-- nothing (the rest of its list no longer counts, Dailies.locked).
function DayRoute.goalsOf(quests: any): { Goal }
	local out: { Goal } = {}
	if type(quests) ~= "table" then
		return out
	end
	for _, key in { "daily", "weekly" } do
		local source: Source = if key == "daily" then "daily" else "weekly"
		local period = quests[key]
		local list = if type(period) == "table" then period.list else nil
		local need = if key == "daily" then Quests.Daily.PER_DAY else Quests.Weekly.PER_WEEK
		if type(list) == "table" and not Dailies.locked(list, need) then
			for i, entry in list do
				local objective = if type(entry) == "table" then entry.objective else nil
				if
					type(objective) == "table"
					and objective.type == "kill"
					and not entry.claimed
					and (entry.progress or 0) < (objective.n or 1)
				then
					local goal: Goal = { source = source, index = i, template = entry.template, objective = objective }
					table.insert(out, goal)
				end
			end
		end
	end
	local state = Contracts.stateOf(quests)
	for _, taken in Contracts.activeList(state) do
		for i, objective in taken.contract.objectives do
			if objective.type == "kill" and (taken.entry.progress[i] or 0) < objective.n then
				table.insert(out, { source = "contract", index = taken.contract.level, objective = objective })
				break
			end
		end
	end
	return out
end

-- How a goal fits a ground: 2 = names it (area or monster kind), 1 = any ground in the level range, 0 = not here.
local function fit(goal: Goal, ground: Prey.Ground, level: number): number
	local o = goal.objective
	if type(o) ~= "table" or o.type ~= "kill" then
		return 0
	end
	local area = ground.area
	if o.area then
		return if Absorbed.idOf(o.area) == area.id then 2 else 0
	end
	if o.monster then
		return if table.find(area.kinds, o.monster) then 2 else 0
	end
	if o.region or o.variant == "elite2" or o.variant == "boss" then
		return 0
	end
	if o.lvMin then
		return if area.lv[2] >= o.lvMin and area.lv[1] <= level then 1 else 0
	end
	return 0
end

-- The ground with the most goals of `goals` for a character of `level` (ties: more goals naming it, then nearer the
-- level, then the order of the pool); nil when no goal fits any ground.
function DayRoute.best(goals: { Goal }, level: number): Route?
	local best: Route? = nil
	local bestScore, bestNamed, bestGap = 0, 0, math.huge
	for _, ground in Prey.allGrounds() do
		local here: { Goal } = {}
		local named = 0
		for _, goal in goals do
			local f = fit(goal, ground, level)
			if f > 0 then
				table.insert(here, goal)
				if f == 2 then
					named += 1
				end
			end
		end
		local lv = ground.area.lv
		local gap = if level < lv[1] then lv[1] - level elseif level > lv[2] then level - lv[2] else 0
		local better = #here > bestScore
			or (#here == bestScore and #here > 0 and (named > bestNamed or (named == bestNamed and gap < bestGap)))
		if better then
			best = { map = ground.map, area = ground.area.id, goals = here }
			bestScore, bestNamed, bestGap = #here, named, gap
		end
	end
	return best
end

-- The route of a character's quests at `level` (goalsOf + best).
function DayRoute.of(quests: any, level: number): Route?
	return DayRoute.best(DayRoute.goalsOf(quests), level)
end

-- The board's short name of a goal's kind for its chips: the monster kind's id for a named prey / contract, else the
-- template id ("hunt", "elites"); the UI turns it into words.
function DayRoute.kindOf(goal: Goal): string
	return goal.objective.monster or goal.template or "hunt"
end

return DayRoute
