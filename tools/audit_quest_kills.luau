--!strict
-- Q-typy-zadan (2026-12-15, docs/zespol/questy/R01/zabij.md): the "kill N" checklist of the story and the side quests.
--   * share: plain "kill / collect N of normal monsters" steps among all steps (per region band and in total); the audit's
--     rule: at most 30% of the steps, at most one such step per quest
--   * level: the natural level of the target area (its `lv` narrowed to the kind, Logic/AreaSpawns) against the quest's;
--     below the quest = LOW (the quest population, QuestSpawnService, then brings targets at quest +1..+3)
--   * density: estimated living targets of the kind in the area (groups x (1 + extra) x mean group size x the kind's
--     live weight) against N; N / live > 1.5 = THIN (the population tops it up while a player stands there)
--   * the encounter objectives (packLeader, defend, track, mechanic, miniboss) and their data check (QuestSpawns.validate)
-- `lune run tools/audit_quest_kills.luau` prints the table and the summary; `... all` prints every row (default: only
-- rows with a flag). Exit code 1 when an encounter objective's data is wrong.

local process = require("@lune/process")

local AreaSpawns = require("../src/shared/Logic/AreaSpawns")
local Areas = require("../src/shared/Data/Areas")
local Monsters = require("../src/shared/Data/Monsters")
local QuestSpawns = require("../src/shared/Logic/QuestSpawns")
local Quests = require("../src/shared/Data/Quests")
local Spawns = require("../src/shared/Data/Spawns")

local showAll = process.args[1] == "all"

local MEAN_GROUP = 0
do
	local total, weight = 0, 0
	for size, w in AreaSpawns.GROUP_SIZE_WEIGHTS do
		total += size * w
		weight += w
	end
	MEAN_GROUP = total / weight
end

-- Estimated living members of `kind` (nil = any) in a named area, and the area's natural level range for it.
local function areaFacts(areaId: string, kind: string?): (number?, number?, number?)
	local area, mapId = Areas.areaById(areaId)
	if not area or not mapId then
		return nil, nil, nil
	end
	local spawners = Spawns.byMap[mapId] or {}
	local groups = 0
	for _, spawner in spawners do
		if spawner.areaId == areaId and spawner.variant == "normal" and spawner.lair == nil then
			groups += 1
		end
	end
	groups += AreaSpawns.extraGroups(groups)
	local share = 1
	if kind then
		local weights = AreaSpawns.liveWeights(area.kinds, AreaSpawns.kindShares(spawners, areaId))
		share = if weights then weights[kind] or 0 elseif table.find(area.kinds, kind) then 1 else 0
	end
	local low, high = area.lv[1], area.lv[2]
	local def = kind and Monsters.get(kind)
	if def then
		low, high = math.max(low, def.levels.min), math.min(high, def.levels.max)
		if low > high then
			low, high = area.lv[1], area.lv[2]
		end
	end
	return groups * MEAN_GROUP * share, low, high
end

local BANDS = { { 1, 19 }, { 20, 44 }, { 45, 69 }, { 70, 99 } }
local function bandOf(level: number): number
	for i, band in BANDS do
		if level >= band[1] and level <= band[2] then
			return i
		end
	end
	return #BANDS
end

type Tally = { steps: number, kills: number, low: number, thin: number, encounters: number, multi: number }
local tallies: { Tally } = {}
for i = 1, #BANDS + 1 do
	tallies[i] = { steps = 0, kills = 0, low = 0, thin = 0, encounters = 0, multi = 0 }
end

local bad = 0
local rows: { string } = {}

local function scan(list: { any }, category: string)
	for _, quest in list do
		local band = bandOf(quest.level)
		local plainInQuest = 0
		for i, o in quest.objectives do
			local t = tallies[band]
			local total = tallies[#BANDS + 1]
			t.steps += 1
			total.steps += 1
			local tag = `{category} {quest.id}#{i} L{quest.level}`
			if QuestSpawns.isEncounter(o) then
				t.encounters += 1
				total.encounters += 1
				local problem = QuestSpawns.validate(o)
				if problem ~= "" then
					bad += 1
				end
				table.insert(
					rows,
					`{tag} {o.type} {o.monster} n={o.n}{if problem ~= "" then "  BAD: " .. problem else ""}`
				)
			elseif (o.type == "kill" or o.type == "collect") and o.variant ~= "elite" and o.variant ~= "elite2" then
				t.kills += 1
				total.kills += 1
				plainInQuest += 1
				local flags = {}
				local live, low, high = nil, nil, nil
				if o.area then
					live, low, high = areaFacts(o.area, o.monster)
				end
				local need = if o.type == "collect" then o.n / math.max(0.05, o.chance or 1) else o.n
				if low and high and (low + high) / 2 < quest.level then
					table.insert(flags, "LOW")
					t.low += 1
					total.low += 1
				end
				if live and live > 0 and math.min(o.n, QuestSpawns.Rules.live.capN) / live > 1.5 then
					table.insert(flags, "THIN")
					t.thin += 1
					total.thin += 1
				end
				if #flags > 0 or showAll then
					table.insert(
						rows,
						string.format(
							"%s %s %s x%d (~%d kills) area=%s lv=%s live~%s %s",
							tag,
							o.type,
							o.monster or "*",
							o.n,
							math.floor(need + 0.5),
							o.area or "-",
							if low then `{low}-{high}` else "-",
							if live then string.format("%.1f", live) else "-",
							table.concat(flags, " ")
						)
					)
				end
			end
		end
		if plainInQuest > 1 then
			tallies[band].multi += 1
			tallies[#BANDS + 1].multi += 1
		end
	end
end

scan(Quests.Main.list, "main")
scan(Quests.Side.list, "side")

for _, row in rows do
	print(row)
end
print("")
print("band     steps  kill-N  share  LOW  THIN  >1 kill-N/quest  encounters")
for i, t in tallies do
	local name = if i <= #BANDS then `{BANDS[i][1]}-{BANDS[i][2]}` else "all"
	print(
		string.format(
			"%-8s %5d  %6d  %4.0f%%  %3d  %4d  %15d  %10d",
			name,
			t.steps,
			t.kills,
			if t.steps > 0 then 100 * t.kills / t.steps else 0,
			t.low,
			t.thin,
			t.multi,
			t.encounters
		)
	)
end
print("")
print("rule (zabij.md): kill-N <= 30% of the steps and <= 1 per quest; LOW / THIN rows get the quest population")
print("(QuestSpawnService) at quest level +1..+3 while a player stands in the area.")
if bad > 0 then
	print(`{bad} encounter objective(s) with bad data`)
	process.exit(1)
end
