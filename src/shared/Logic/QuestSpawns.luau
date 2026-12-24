--!strict
-- Q-typy-zadan (2026-12-15, docs/zespol/questy/R01/zabij.md): the pure rules of quest monsters (Data/QuestSpawnRules).
--   * levels: a quest monster never stands below its quest (levelFor / finalLevel)
--   * the quest population of "kill N in an area" objectives (desiredLive, liveKey, liveMatches)
--   * kill credit for quests by share of the damage (questCredit)
--   * the encounter objective types packLeader / defend / track / mechanic / miniboss (Data/Quests/Types): where they
--     stand (point, inTrigger), what is open (openObjectives, stage), the wave size (waveSize), their tracker label
--     (label) and the data check (validate)
-- Used by the servers QuestSpawnService and QuestEncounterService, UI/QuestText (labels, points) and tools/WikiData.

local AreaAdvice = require("./AreaAdvice")
local Areas = require("../Data/Areas")
local Combat = require("../Data/Combat")
local Monsters = require("../Data/Monsters")
local QuestLogic = require("./QuestLogic")
local QuestPlace = require("./QuestPlace")
local QuestSpawnRules = require("../Data/QuestSpawnRules")
local Quests = require("../Data/Quests")

type Objective = Quests.Objective

local QuestSpawns = {}

QuestSpawns.Rules = QuestSpawnRules

-- The objective types run by QuestEncounterService.
QuestSpawns.ENCOUNTER_TYPES = table.freeze({
	packLeader = true,
	defend = true,
	track = true,
	mechanic = true,
	miniboss = true,
})

function QuestSpawns.isEncounter(objective: Objective): boolean
	return QuestSpawns.ENCOUNTER_TYPES[objective.type] == true
end

export type Role = "normal" | "elite"

-- The spawn level and variant of a quest monster of `role` for a quest of `questLevel`; `roll` in 0..1 picks inside the
-- rule's range. Elites add their variant's levels on top (finalLevel).
function QuestSpawns.levelFor(questLevel: number, role: Role, roll: number): (number, "normal" | "elite")
	local range = if role == "elite" then QuestSpawnRules.level.elite else QuestSpawnRules.level.normal
	local span = range.max - range.min + 1
	local step = math.clamp(math.floor(math.clamp(roll, 0, 1) * span), 0, span - 1)
	return math.max(1, questLevel + range.min + step), role
end

-- The level a monster spawned at `level` as `variant` shows (Logic/MonsterStats.compute: + the variant's levelAdd).
function QuestSpawns.finalLevel(level: number, variant: string): number
	local mods = (Combat.variants :: any)[variant]
	return math.max(1, math.floor(level + (if mods then mods.levelAdd else 0)))
end

-- Living targets an area should hold for a "kill N in an area" objective with `left` kills to go, `players` players
-- (>= 1) wanting it there.
function QuestSpawns.desiredLive(left: number, players: number): number
	local live = QuestSpawnRules.live
	if left <= 0 then
		return 0
	end
	local base = math.max(live.min, math.ceil(live.factor * math.min(left, live.capN)))
	return math.min(live.max, base + live.perPlayer * math.max(0, players - 1))
end

-- Monsters of one defence wave for `players` (>= 1) in the circle.
function QuestSpawns.waveSize(players: number): number
	local rule = QuestSpawnRules.defend
	return math.min(rule.max, rule.base + rule.perPlayer * math.max(0, players - 1))
end

-- Who gets the quest credit of a kill by damage: every key of `damageBy` with at least `share` (default the rule's) of
-- the whole damage, the most damage first (ties by insertion order are not stable: callers treat it as a set).
function QuestSpawns.questCredit<K>(damageBy: { [K]: number }, share: number?): { K }
	local total = 0
	for _, dealt in damageBy do
		if dealt > 0 then
			total += dealt
		end
	end
	local out: { K } = {}
	if total <= 0 then
		return out
	end
	local need = (share or QuestSpawnRules.credit.share) * total
	for who, dealt in damageBy do
		if dealt > 0 and dealt >= need then
			table.insert(out, who)
		end
	end
	table.sort(out, function(a, b)
		return damageBy[a] > damageBy[b]
	end)
	return out
end

-- The key of a "kill / collect N in an area" objective's living targets (one per area, kind and variant: the tracker
-- shows "· in the area 4" with it); nil for other objectives (no area, an unknown area, other types).
function QuestSpawns.liveKey(objective: Objective): string?
	if (objective.type ~= "kill" and objective.type ~= "collect") or not objective.area then
		return nil
	end
	if not Areas.areaById(objective.area) then
		return nil
	end
	return `{objective.area}/{objective.monster or "*"}/{objective.variant or "*"}`
end

-- Whether a living monster counts for the objective's kills (the rules of QuestLogic.amount, collect as a sure drop).
function QuestSpawns.liveMatches(objective: Objective, monsterId: string, variant: string, areaId: string?): boolean
	local kill: Objective = table.clone(objective)
	kill.type = "kill"
	kill.chance = nil
	return QuestLogic.amount(kill, "kill", { monsterId = monsterId, variant = variant, areaId = areaId }, 0) > 0
end

export type Point = { map: string, x: number, z: number }

-- Where an encounter objective stands: its `anchor`, else `map` + x/z, else its `area`: the foe's place, the landmark or
-- the middle; a trail (`track`)
-- at x/z or its last anchor. Nil when the data names nothing.
function QuestSpawns.point(objective: Objective): Point?
	if objective.type == "track" and not objective.at and not (objective.map and objective.x and objective.z) then
		local anchors: { string } = objective.anchors or {}
		local last = anchors[#anchors]
		local anchor, mapId = Areas.anchorById(last or "")
		return if anchor and mapId then { map = mapId, x = anchor.x, z = anchor.z } else nil
	end
	if objective.anchor then
		local anchor, mapId = Areas.anchorById(objective.anchor)
		if anchor and mapId then
			return { map = mapId, x = anchor.x, z = anchor.z }
		end
	end
	-- Q-otwarty-swiat: a named place (`at`, Data/QuestPlaces) first, else the objective's own map / x / z
	local placeMap, placeX, placeZ = QuestPlace.point(objective)
	if placeMap and placeX and placeZ then
		return { map = placeMap, x = placeX, z = placeZ }
	end
	if objective.area then
		local area, mapId = Areas.areaById(objective.area)
		if area and mapId then
			local x, z
			if area.foe then
				x, z = area.foe.x, area.foe.z
			elseif area.landmark then
				x, z = area.landmark.x, area.landmark.z
			else
				x, z = AreaAdvice.centre(area)
			end
			return { map = mapId, x = x, z = z }
		end
	end
	return nil
end

-- The trigger radius of an encounter objective (its own `radius` or the rule of its type).
function QuestSpawns.triggerRadius(objective: Objective): number
	if objective.radius then
		return objective.radius
	end
	local t = objective.type
	if t == "packLeader" then
		return QuestSpawnRules.pack.trigger
	elseif t == "track" then
		return QuestSpawnRules.track.trigger
	elseif t == "miniboss" then
		return QuestSpawnRules.miniboss.trigger
	end
	return 30
end

-- Whether a packLeader starts when a player walks into its `area` (no anchor or x / z of its own; the server lets it come
-- out ahead of the player).
function QuestSpawns.areaTriggered(objective: Objective): boolean
	return objective.type == "packLeader" and objective.area ~= nil and not objective.anchor and not objective.x
end

-- Whether a player at map-relative x/z on `map` starts the objective's encounter: inside its `area` (areaTriggered) or
-- within its trigger radius of its point.
function QuestSpawns.inTrigger(objective: Objective, map: string, x: number, z: number): boolean
	if QuestSpawns.areaTriggered(objective) then
		local area, mapId = Areas.areaById(objective.area :: string)
		if area and mapId == map then
			local r = area.rect
			return x >= r[1] and x <= r[3] and z >= r[2] and z <= r[4]
		end
	end
	local point = QuestSpawns.point(objective)
	if not point or point.map ~= map then
		return false
	end
	local dx, dz = x - point.x, z - point.z
	return dx * dx + dz * dz <= QuestSpawns.triggerRadius(objective) ^ 2
end

export type Open = {
	quest: string,
	index: number,
	objective: Objective,
	level: number,
	have: number,
	used: { string },
	main: boolean,
}

local function addOpen(out: { Open }, quest: any, progress: { number }, used: { string }, main: boolean)
	for i, objective in quest.objectives do
		local have = progress[i] or 0
		if have < objective.n then
			table.insert(out, {
				quest = quest.id,
				index = i,
				objective = objective,
				level = quest.level,
				have = have,
				used = used,
				main = main,
			})
		end
	end
end

-- Every unfinished objective of the active story quest and the active side (and boss) quests of `quests`
-- (character.quests; partial tables tolerated), the story first.
function QuestSpawns.openObjectives(quests: any): { Open }
	local out: { Open } = {}
	if type(quests) ~= "table" then
		return out
	end
	local main = quests.main
	if type(main) == "table" and type(main.id) == "string" then
		local quest = Quests.Main.get(main.id)
		if quest then
			addOpen(
				out,
				quest,
				if type(main.progress) == "table" then main.progress else {},
				if type(main.used) == "table" then main.used else {},
				true
			)
		end
	end
	local side = quests.side
	local active = if type(side) == "table" and type(side.active) == "table" then side.active else {}
	for id, entry in active do
		local quest = Quests.npcQuest(id)
		if quest and type(entry) == "table" then
			addOpen(
				out,
				quest,
				if type(entry.progress) == "table" then entry.progress else {},
				if type(entry.used) == "table" then entry.used else {},
				false
			)
		end
	end
	return out
end

-- The encounter key of an objective (one encounter per quest objective and server; a mechanic's per object).
function QuestSpawns.key(questId: string, index: number, anchor: string?): string
	return if anchor then `{questId}#{index}#{anchor}` else `{questId}#{index}`
end

export type Stage = "trail" | "quarry" | "fight"

-- The stage of an open encounter objective: a trail still has traces to read ("trail") or waits for its quarry.
function QuestSpawns.stage(objective: Objective, used: { string }): Stage
	if objective.type == "track" then
		return if QuestLogic.trackNext(objective, used) then "trail" else "quarry"
	end
	return "fight"
end

-- The locale key of an encounter objective's named foe: its `name`, else the Elite name of its kind.
function QuestSpawns.foeKey(objective: Objective): string?
	if objective.name then
		return objective.name
	end
	local def = Monsters.get(objective.monster or "")
	return if def then def.nameKeys.elite else nil
end

-- Q-fabula: the next phase of a `miniboss` fight in phases that is due at `share` of the boss's HP, when `started`
-- phases have begun (nil = none due). One phase per call: a big blow over two thresholds starts them one tick apart.
function QuestSpawns.phaseDue(objective: Objective, share: number, started: number): number?
	local phases = objective.phases
	if not phases then
		return nil
	end
	local next = phases[started + 1]
	if next and share <= next.at then
		return started + 1
	end
	return nil
end

export type Lookup = (key: string, args: { [string]: any }?) -> string

-- The tracker / journal / wiki label of an encounter objective with `have` of n ("Defend: the keep, wave 2/3");
-- `lookup` = Text.get bound to a scope, Locale.T or the wiki's Names.T. Nil for other types.
function QuestSpawns.label(objective: Objective, have: number, lookup: Lookup): string?
	local t = objective.type
	if not QuestSpawns.isEncounter(objective) then
		return nil
	end
	local foeKey = QuestSpawns.foeKey(objective)
	local foe = if foeKey then lookup(foeKey) else "?"
	if t == "packLeader" then
		return lookup("quest.obj.packLeader", { foe = foe })
	elseif t == "miniboss" then
		return lookup("quest.obj.miniboss", { foe = foe })
	elseif t == "defend" then
		local done = math.min(have, objective.n)
		local wave = math.min(done + 1, objective.n)
		return lookup("quest.obj.defend", {
			place = lookup(objective.place or "quest.obj.defendPlace"),
			wave = wave,
			n = objective.n,
			count = `{done}/{objective.n}`,
		})
	elseif t == "track" then
		local anchors: { string } = objective.anchors or {}
		local read = math.min(have, #anchors)
		if read < #anchors then
			return lookup("quest.obj.trackTrail", {
				action = lookup(objective.action or "quest.obj.trackTrace"),
				count = `{read}/{#anchors}`,
			})
		end
		return lookup("quest.obj.trackQuarry", { foe = foe })
	elseif t == "mechanic" then
		return lookup("quest.obj.mechanic", {
			action = lookup(objective.action or "quest.use.default"),
			foe = foe,
			count = `{math.min(have, objective.n)}/{objective.n}`,
		})
	end
	return nil
end

-- Problems of an encounter objective's data ("" = fine): a known kind, a point, n by its type, the anchors.
function QuestSpawns.validate(objective: Objective): string
	local t = objective.type
	if not QuestSpawns.isEncounter(objective) then
		return ""
	end
	if not Monsters.get(objective.monster or "") then
		return `unknown monster {objective.monster}`
	end
	if objective.guard and not Monsters.get(objective.guard) then
		return `unknown guard {objective.guard}`
	end
	local anchors: { string } = objective.anchors or {}
	for _, id in anchors do
		if not Areas.anchorById(id) then
			return `unknown anchor {id}`
		end
	end
	if t == "track" then
		if #anchors < 1 or objective.n ~= #anchors + 1 then
			return "track: n must be #anchors + 1"
		end
	elseif t == "mechanic" then
		if #anchors < 1 or objective.n ~= #anchors then
			return "mechanic: n must be #anchors"
		end
	elseif t == "packLeader" or t == "miniboss" then
		if objective.n ~= 1 then
			return `{t}: n must be 1`
		end
		local phases: { any } = objective.phases or {}
		if #phases > 0 and t ~= "miniboss" then
			return "phases: only a miniboss"
		end
		local last = 1
		for i, phase in phases do
			if type(phase.at) ~= "number" or phase.at <= 0 or phase.at >= last then
				return `phase {i}: at must go down inside 0..1`
			end
			if not Monsters.get(phase.guard or "") then
				return `phase {i}: unknown guard {phase.guard}`
			end
			if type(phase.guards) ~= "number" or phase.guards < 1 or phase.guards > 6 then
				return `phase {i}: 1-6 guards`
			end
			last = phase.at
		end
	elseif t == "defend" then
		if objective.n < 1 or objective.n > 5 then
			return "defend: 1-5 waves"
		end
	end
	if t ~= "mechanic" and QuestSpawns.point(objective) == nil then
		return "no point (anchor, map + x / z or area)"
	end
	return ""
end

return QuestSpawns
