--!strict
-- Q-zasadzki (2026-12-16, docs/zespol/questy/R01/zabij.md "Zasadzka"): the pure rules of an ambush on an escort (an
-- `escort` objective with `ambush`, Data/Quests/Types.QuestAmbush; numbers Data/AmbushRules). The escort's plain route
-- is its nodes: 1 = the companion's start, via[i] = node i + 1, the goal last (Logic/Companion.route). An ambush at
-- via `at` stops the escorted body at node at + 1; foes jump out of cover on both sides of the road there in waves
-- (stepFight), sized by the players near (waveSize), part of them going for the body (raiders). The body has health
-- (stepGuard): at 0, or with its player away too long, the fight is lost for that player and the body goes back to its
-- last checkpoint (Logic/Companion: the last node passed, never past an ambush not won). Used by CompanionService and
-- AmbushService (server), tests/ambush.spec.

local AmbushRules = require("../Data/AmbushRules")
local Monsters = require("../Data/Monsters")
local NavPath = require("./NavPath")

export type Def = {
	at: number,
	waves: number,
	monster: string,
	cover: ("bush" | "sand" | "rock")?,
	cry: string?,
	scout: { x: number, z: number }?,
}
export type Flat = { x: number, z: number }
export type Phase = "gap" | "fight" | "won"
export type Fight = {
	wave: number, -- waves started
	waves: number,
	phase: Phase,
	gapUntil: number, -- phase gap: the next wave starts at this time
	waveStart: number,
}
export type FightEvent = "wave" | "cleared" | "won"
export type Guard = { hp: number, farFor: number }
export type GuardInput = { dt: number, blows: number, far: boolean }

local Ambush = {}

Ambush.Rules = AmbushRules

-- Variants of the foes' shouts per `cry` (locale ambush.cry.<cry><n>).
Ambush.CRIES = table.freeze({ bandit = 3, mummy = 2, beast = 2 })

-- The ambushes of an objective, by `at` (empty without any).
function Ambush.list(objective: any): { Def }
	local out: { Def } = {}
	if type(objective) ~= "table" or type(objective.ambush) ~= "table" then
		return out
	end
	for _, def in objective.ambush do
		table.insert(out, def)
	end
	table.sort(out, function(a, b)
		return a.at < b.at
	end)
	return out
end

-- The route node (1 = the start) of the ambush after `won` ambushes of the objective; nil when none is left.
function Ambush.nextNode(objective: any, won: number): number?
	local def = Ambush.list(objective)[won + 1]
	return if def then def.at + 1 else nil
end

-- The ambush after `won` won ambushes (nil = none left).
function Ambush.nextDef(objective: any, won: number): Def?
	return Ambush.list(objective)[won + 1]
end

-- Foes of one wave for `players` (>= 1) near the ambush.
function Ambush.waveSize(players: number): number
	local rule = AmbushRules.wave
	return math.min(rule.max, rule.base + rule.perPlayer * math.max(0, math.floor(players) - 1))
end

-- How many of a wave of `size` go for the escorted body (the first ones spawned).
function Ambush.raiders(size: number): number
	return math.min(size, math.ceil(size * AmbushRules.raiders))
end

-- A foe's level for a quest of `questLevel` met by a player of `playerLevel` (nil = the quest's); `roll` in 0..1 picks
-- inside the rule's range.
function Ambush.levelFor(questLevel: number, roll: number, playerLevel: number?): number
	local range = AmbushRules.level
	local base = math.clamp(playerLevel or questLevel, questLevel - range.below, questLevel)
	local span = range.max - range.min + 1
	local step = math.clamp(math.floor(math.clamp(roll, 0, 1) * span), 0, span - 1)
	return math.max(1, base + range.min + step)
end

local function unit(x: number, z: number): Flat
	local length = math.sqrt(x * x + z * z)
	if length < 1e-6 then
		return { x = 0, z = 1 }
	end
	return { x = x / length, z = z / length }
end

-- The road's flat direction at route node `index` (the mean of the legs into and out of it); `nodes` = flat points
-- ({ x, z }, with or without y).
function Ambush.direction(nodes: { any }, index: number): Flat
	local here = nodes[index]
	if not here then
		return { x = 0, z = 1 }
	end
	local before, after = nodes[index - 1], nodes[index + 1]
	local x, z = 0, 0
	if before then
		local d = unit(here.x - before.x, here.z - before.z)
		x, z = x + d.x, z + d.z
	end
	if after then
		local d = unit(after.x - here.x, after.z - here.z)
		x, z = x + d.x, z + d.z
	end
	return unit(x, z)
end

-- The cover pieces of an ambush at `centre` on a road going `dir`: `AmbushRules.cover` per side, spread along the
-- road, alternating left and right (deterministic: every player sees the same bushes).
function Ambush.covers(centre: Flat, dir: Flat): { Flat }
	local side = AmbushRules.side
	local per = AmbushRules.cover
	local out: { Flat } = {}
	local px, pz = -dir.z, dir.x -- left of the road
	for i = 1, per * 2 do
		local k = math.ceil(i / 2) -- 1..per
		local sign = if i % 2 == 1 then 1 else -1
		local t = if per > 1 then (k - 1) / (per - 1) * 2 - 1 else 0 -- -1..1 along
		local along = t * side.spread * (if sign > 0 then 1 else 0.8)
		local across = side.min + (side.max - side.min) * ((k * 0.37 + (if sign > 0 then 0 else 0.5)) % 1)
		table.insert(out, {
			x = centre.x + dir.x * along + px * across * sign,
			z = centre.z + dir.z * along + pz * across * sign,
		})
	end
	return out
end

-- Where foe `i` of a wave comes from: behind cover piece ((i - 1) mod #covers) + 1, `behind` studs farther from the road.
function Ambush.spawnAt(covers: { Flat }, centre: Flat, i: number, behind: number?): Flat
	local cover = covers[((i - 1) % #covers) + 1]
	local away = unit(cover.x - centre.x, cover.z - centre.z)
	local b = behind or 3
	return { x = cover.x + away.x * b, z = cover.z + away.z * b }
end

-- Lead (owner 2026-12-16, "zwalnia na zakrętach"): the share of its speed a walker keeps `along` studs into `points`:
-- 1 on a straight, down to turnMin where the road turns by turnAngle degrees or more within the next turnLook studs.
function Ambush.turnFactor(
	points: { NavPath.Point },
	along: number,
	turn: { turnMin: number, turnAngle: number, turnLook: number }
): number
	if #points < 3 then
		return 1
	end
	local _, ax, az = NavPath.at(points, along)
	local _, bx, bz = NavPath.at(points, along + turn.turnLook)
	local dot = math.clamp(ax * bx + az * bz, -1, 1)
	local angle = math.deg(math.acos(dot))
	local share = math.clamp(angle / turn.turnAngle, 0, 1)
	return 1 - (1 - turn.turnMin) * share
end

-- Fight ----------------------------------------------------------------------------------------------------------------

-- A fresh fight of `waves` waves: its first wave starts on the first step.
function Ambush.newFight(waves: number): Fight
	return { wave = 0, waves = math.max(1, waves), phase = "gap", gapUntil = -math.huge, waveStart = 0 }
end

-- One step of a fight with `living` foes of the current wave up. Events: "wave" (spawn the next wave), "cleared" (a
-- wave is down, the gap runs), "won" (the last wave is down). `stale` (second result) = the wave gave up after
-- waveSeconds: its foes still up must leave.
function Ambush.stepFight(fight: Fight, now: number, living: number): (Fight, FightEvent?, boolean)
	local f = table.clone(fight)
	if f.phase == "won" then
		return f, nil, false
	end
	if f.phase == "gap" then
		if now >= f.gapUntil then
			f.wave += 1
			f.phase = "fight"
			f.waveStart = now
			return f, "wave", false
		end
		return f, nil, false
	end
	local stale = now - f.waveStart >= AmbushRules.waveSeconds
	if living > 0 and not stale then
		return f, nil, false
	end
	if f.wave >= f.waves then
		f.phase = "won"
		return f, "won", stale and living > 0
	end
	f.phase = "gap"
	f.gapUntil = now + AmbushRules.gap
	return f, "cleared", stale and living > 0
end

-- The tracker's "wave 1/2": the wave running or next.
function Ambush.waveShown(fight: Fight): number
	if fight.phase == "gap" then
		return math.min(fight.waves, fight.wave + 1)
	end
	return math.max(1, math.min(fight.waves, fight.wave))
end

-- Guard (the escorted body) ----------------------------------------------------------------------------------------------

function Ambush.newGuard(): Guard
	return { hp = AmbushRules.body.hp, farFor = 0 }
end

-- One step of the escorted body during a fight: `blows` raider blows landed on it, `far` = its player is more than
-- fail.far studs away. Second result: the fight is lost for this body (health 0 or the player away fail.farSeconds).
function Ambush.stepGuard(guard: Guard, input: GuardInput): (Guard, boolean)
	local g = table.clone(guard)
	g.hp = math.max(0, g.hp - math.max(0, input.blows) * AmbushRules.body.hit)
	if input.far then
		g.farFor += math.max(0, input.dt)
	else
		g.farFor = 0
	end
	return g, g.hp <= 0 or g.farFor >= AmbushRules.fail.farSeconds
end

-- The body's health in whole percent of its maximum (the bar and the tracker).
function Ambush.percent(guard: Guard): number
	return math.clamp(math.ceil(guard.hp / AmbushRules.body.hp * 100), 0, 100)
end

-- Validation -----------------------------------------------------------------------------------------------------------

-- Problems of an escort objective's ambushes ("" = fine): `at` inside its via (not the last point: the goal follows),
-- increasing, 1..3 waves, a known monster, a known cry and cover, a scout point with numbers.
function Ambush.validate(objective: any): string
	local list = objective.ambush
	if list == nil then
		if objective.wagon ~= nil and objective.type ~= "escort" then
			return "wagon only on an escort"
		end
		return ""
	end
	if objective.type ~= "escort" then
		return "ambush only on an escort"
	end
	if type(list) ~= "table" or #list == 0 then
		return "empty ambush"
	end
	local via: { any } = objective.via or {}
	local last = 0
	for i, def in list do
		if type(def.at) ~= "number" or def.at ~= math.floor(def.at) or def.at < 1 or def.at > #via then
			return `ambush {i}: at must name a via point (1..{#via})`
		end
		if def.at <= last then
			return `ambush {i}: at must grow`
		end
		last = def.at
		if type(def.waves) ~= "number" or def.waves < 1 or def.waves > 3 or def.waves ~= math.floor(def.waves) then
			return `ambush {i}: 1-3 waves`
		end
		if not Monsters.get(def.monster or "") then
			return `ambush {i}: unknown monster {tostring(def.monster)}`
		end
		if def.cover ~= nil and def.cover ~= "bush" and def.cover ~= "sand" and def.cover ~= "rock" then
			return `ambush {i}: unknown cover {tostring(def.cover)}`
		end
		if def.cry ~= nil and (Ambush.CRIES :: any)[def.cry] == nil then
			return `ambush {i}: unknown cry {tostring(def.cry)}`
		end
		if def.scout ~= nil and (type(def.scout.x) ~= "number" or type(def.scout.z) ~= "number") then
			return `ambush {i}: scout needs x / z`
		end
	end
	return ""
end

return Ambush
