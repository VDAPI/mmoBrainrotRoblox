--!strict
-- Quest progress rules (DESIGN §20). Pure functions (Lune tests): which events advance which objectives,
-- completion, the next main quest, the daily contracts of a day and (S98) the weekly contracts and boss contract of a
-- week.

local Absorbed = require("../Data/Areas/Absorbed")
local Bosses = require("../Data/Bosses")
local BossScaling = require("./BossScaling")
local Dailies = require("./Dailies")
local Monsters = require("../Data/Monsters")
local Quests = require("../Data/Quests")
local Rng = require("./Rng")
local Shops = require("../Data/Shops")
local SkillData = require("../Data/Skills")

local QuestLogic = {}

type Objective = Quests.Objective

-- S95 (DESIGN-15 §1): `npc` of a talk / deliver objective that means "the vendor of the player's class".
QuestLogic.CLASS_VENDOR = "classVendor"

-- The NPC an objective's `npc` points at for a character of `classId`: the class vendor for CLASS_VENDOR (nil
-- without a class), else `npc` itself.
function QuestLogic.npcFor(npc: string?, classId: string?): string?
	if npc == QuestLogic.CLASS_VENDOR then
		return Shops.vendorOf(classId)
	end
	return npc
end

-- How much an event advances an objective (0 when it does not match). `roll` (0..1) decides `collect`.
function QuestLogic.amount(objective: Objective, kind: string, data: { [string]: any }, roll: number): number
	local t = objective.type
	if t == "kill" or t == "collect" then
		if kind ~= "kill" then
			return 0
		end
		if objective.monster and objective.monster ~= data.monsterId then
			return 0
		end
		-- S27: only monsters of groups from that area (MonsterService tags them with AreaId).
		-- (2026-12-25: by the grounds of today, Data/Areas/Absorbed)
		if objective.area then
			local at = data.areaId
			if type(at) ~= "string" or Absorbed.idOf(objective.area) ~= Absorbed.idOf(at) then
				return 0
			end
		end
		if objective.region then
			local def = Monsters.get(data.monsterId or "")
			if not def or def.region ~= objective.region then
				return 0
			end
		end
		-- S159: the daily and weekly hunts count monsters in the character's level range
		if objective.lvMin and (tonumber(data.level) or 0) < objective.lvMin then
			return 0
		end
		local variant: string = data.variant or "normal"
		local wanted: string? = objective.variant
		local isElite = variant == "elite" or variant == "elite2"
		if (wanted == "elite" and not isElite) or (wanted == "normal" and isElite) then
			return 0
		end
		-- S98: "elite2" = Elite II only
		if wanted == "elite2" and variant ~= "elite2" then
			return 0
		end
		if t == "collect" then
			-- owner 2026-12-15: `collectMul` = 1 + the character's questDrop % (a travel pet, QuestService)
			local mul = if type(data.collectMul) == "number" then data.collectMul else 1
			return if roll < (objective.chance or 1) * mul then 1 else 0
		end
		return 1
	elseif t == "gather" then
		if kind ~= "gather" then
			return 0
		end
		if objective.node and objective.node ~= data.kind then
			return 0
		end
		if objective.category and objective.category ~= data.category then
			return 0
		end
		return 1
	elseif t == "boss" then
		return if kind == "boss" and (objective.boss == nil or objective.boss == data.bossId) then 1 else 0
	elseif t == "upgrade" then
		return if kind == "upgrade" and (data.to or 0) >= (objective.up or 1) then 1 else 0
	elseif t == "equip" then
		return if kind == "equip" and not data.worse and (data.rarity or 1) >= (objective.rarity or 1) then 1 else 0
	elseif t == "talk" then
		local target = QuestLogic.npcFor(objective.npc, data.classId)
		return if kind == "talk" and target ~= nil and data.npc == target then 1 else 0
	elseif t == "deliver" then
		-- S27: `npc` nil = the quest's turn-in NPC (the caller passes it as data.turnIn).
		local target = QuestLogic.npcFor(objective.npc, data.classId) or data.turnIn
		return if kind == "talk" and target ~= nil and data.npc == target then 1 else 0
	elseif t == "use" then
		-- S27: one anchor once; `data.used` lists the anchors this objective already counted.
		if kind ~= "use" or type(data.anchor) ~= "string" then
			return 0
		end
		if not QuestLogic.usesAnchor(objective, data.anchor) then
			return 0
		end
		local used: { string } = data.used or {}
		return if table.find(used, data.anchor) then 0 else 1
	elseif t == "reach" then
		if kind ~= "reach" or data.map ~= objective.map then
			return 0
		end
		if objective.x and objective.z then
			local dx, dz = (data.x or 0) - objective.x, (data.z or 0) - objective.z
			if math.sqrt(dx * dx + dz * dz) > (objective.radius or 20) then
				return 0
			end
		end
		return 1
	elseif t == "level" then
		return if kind == "level" and (data.level or 0) >= (objective.level or 1) then objective.n else 0
	elseif t == "handin" then
		-- S159: QuestEvents "quest" (story, side quest, hunting contracts: `n` handed in at once)
		return if kind == "quest" then math.max(1, math.floor(tonumber(data.n) or 1)) else 0
	elseif t == "dismantle" then
		-- S159: BlacksmithService fires the items taken apart at once
		return if kind == "dismantle" then math.max(1, math.floor(tonumber(data.n) or 1)) else 0
	elseif t == "escort" then
		-- S101b: only CompanionService fires it, when the leading companion arrives with the player
		return if kind == "escort" and objective.npc ~= nil and data.npc == objective.npc then 1 else 0
	elseif t == "track" then
		-- Q-typy-zadan: the trail's anchors in their order (`data.used` = the anchors this entry already counted),
		-- then the quarry (QuestEncounterService fires "encounter" with step "quarry")
		local anchors: { string } = objective.anchors or {}
		local used: { string } = data.used or {}
		if kind == "use" then
			return if type(data.anchor) == "string" and QuestLogic.trackNext(objective, used) == data.anchor
				then 1
				else 0
		end
		return if kind == "encounter"
				and data.step == "quarry"
				and QuestLogic.trackNext(objective, used) == nil
				and #anchors > 0
			then 1
			else 0
	elseif t == "mechanic" then
		-- Q-typy-zadan: a point when the guardian an object woke falls (the use itself counts nothing)
		local used: { string } = data.used or {}
		return if kind == "encounter"
				and data.step == "guardian"
				and type(data.anchor) == "string"
				and QuestLogic.usesAnchor(objective, data.anchor)
				and not table.find(used, data.anchor)
			then 1
			else 0
	elseif t == "packLeader" or t == "miniboss" or t == "defend" then
		-- Q-typy-zadan: QuestEncounterService ("leader" / "boss" / "wave"; a failed defence resets in SideQuests.advance)
		local step = if t == "packLeader" then "leader" elseif t == "miniboss" then "boss" else "wave"
		return if kind == "encounter" and data.step == step then 1 else 0
	elseif t == kind then
		-- fish, loot, stats, learn, potion, duel, event (S98; WorldEventService fires it from S101)
		return 1
	end
	return 0
end

-- Owner 2026-12-29 ("I kill forest boars and nothing counts"): the area a kill would have to happen in, when the only
-- thing an open objective refuses is the place; nil when the kill counted for another one that names this monster.
-- Goals that take any monster neither hush the hint (the week's hunt counts every kill) nor give it. `open`: the
-- unfinished objectives of everything the character has taken.
function QuestLogic.wrongArea(open: { Objective }, data: { [string]: any }): string?
	local area: string? = nil
	for _, objective in open do
		if objective.monster == nil then
			continue
		end
		if QuestLogic.amount(objective, "kill", data, 0) > 0 then
			return nil
		end
		if not area and objective.area then
			local there = table.clone(data)
			there.areaId = objective.area
			if QuestLogic.amount(objective, "kill", there, 0) > 0 then
				area = objective.area
			end
		end
	end
	return area
end

-- S27: whether a `use` objective involves this anchor.
-- S56: the "learn" objective counts a skill put on the bar. The first skill on slots 1..10 other than the
-- starting one (nil for an empty bar or not a table).
function QuestLogic.learnedOnBar(hotbar: any, startingId: string?): string?
	if type(hotbar) ~= "table" then
		return nil
	end
	for slot = 1, SkillData.HOTBAR_SLOTS do
		local id = hotbar[tostring(slot)]
		if type(id) == "string" and id ~= startingId then
			return id
		end
	end
	return nil
end

-- Q-typy-zadan: the next anchor of a `track` objective's trail (the first of `anchors` not in `used`); nil once every one
-- is used.
function QuestLogic.trackNext(objective: Objective, used: { string }): string?
	local anchors: { string } = objective.anchors or {}
	for _, anchor in anchors do
		if not table.find(used, anchor) then
			return anchor
		end
	end
	return nil
end

function QuestLogic.usesAnchor(objective: Objective, anchor: string): boolean
	if objective.anchor == anchor then
		return true
	end
	local list: { string } = objective.anchors or {}
	return table.find(list, anchor) ~= nil
end

-- Applies an event to a progress list in place. Returns the indices that changed.
function QuestLogic.advance(
	progress: { number },
	objectives: { Objective },
	kind: string,
	data: { [string]: any },
	rng: Rng.Rng
): { number }
	local changed = {}
	for i, objective in objectives do
		local have = progress[i] or 0
		if have < objective.n then
			local add = QuestLogic.amount(objective, kind, data, rng:next())
			if add > 0 then
				progress[i] = math.min(objective.n, have + add)
				table.insert(changed, i)
			end
		end
	end
	return changed
end

function QuestLogic.isComplete(progress: { number }, objectives: { Objective }): boolean
	for i, objective in objectives do
		if (progress[i] or 0) < objective.n then
			return false
		end
	end
	return true
end

function QuestLogic.emptyProgress(objectives: { Objective }): { number }
	return table.create(#objectives, 0)
end

-- The next main quest after `done` completed ones, and whether the level allows it now.
function QuestLogic.nextMain(done: number, level: number): (Quests.MainQuest?, boolean)
	local quest = Quests.Main.list[done + 1]
	if not quest then
		return nil, false
	end
	return quest, level >= quest.level - Quests.Main.LEVEL_SLACK
end

export type DailyEntry = { template: string, objective: Objective, progress: number, claimed: boolean }

-- S98: the generator of a period's draws (the daily rules of S11: character bytes, 8 warm-up draws).
local function seeded(seed: number, characterId: string): Rng.Rng
	for i = 1, #characterId do
		seed = (seed * 31 + string.byte(characterId, i)) % 2147483647
	end
	local rng = Rng.new(seed)
	-- Warm the generator up: the first outputs of close seeds are close.
	for _ = 1, 8 do
		rng:next()
	end
	return rng
end

-- S159: one template of `pool` drawn by weight (Daily.templates `weight`, default 1) and removed from it. Equal weights
-- draw with rng:int like S98, so the weekly lists of a seed stay what they were.
local function draw(pool: { Quests.DailyTemplate }, rng: Rng.Rng): Quests.DailyTemplate
	local total, even = 0, true
	for _, template in pool do
		local w = template.weight or 1
		total += w
		even = even and w == 1
	end
	local index = #pool
	if even then
		index = rng:int(1, #pool)
	else
		local roll = rng:next() * total
		for i, template in pool do
			roll -= template.weight or 1
			if roll < 0 then
				index = i
				break
			end
		end
	end
	return table.remove(pool, index) :: Quests.DailyTemplate
end

local function entryOf(template: Quests.DailyTemplate, level: number, rng: Rng.Rng): DailyEntry
	return { template = template.id, objective = template.objective(level, rng), progress = 0, claimed = false }
end

-- Powroty 2026-12-15: what the draw knows of the character beyond its level. `handin` = it has a quest to hand in
-- (templates with `needsHandin` only then; nil = unknown, allowed: the wiki and the tests).
export type DrawContext = { handin: boolean? }

-- The templates open at `level` (`hidden` never, `needsHandin` only with ctx.handin ~= false), without the ids in
-- `except`.
local function openTemplates(
	templates: { Quests.DailyTemplate },
	level: number,
	except: { [string]: boolean }?,
	ctx: DrawContext?
): { Quests.DailyTemplate }
	local pool = {}
	local handin = not (ctx and ctx.handin == false)
	for _, template in templates do
		if
			level >= template.minLevel
			and template.hidden ~= true
			and (handin or template.needsHandin ~= true)
			and not (except and except[template.id])
		then
			table.insert(pool, template)
		end
	end
	return pool
end

-- Removes every PvP template from `pool` (the period has its MAX_PVP card already).
local function dropPvp(pool: { Quests.DailyTemplate })
	for i = #pool, 1, -1 do
		if pool[i].pvp == true then
			table.remove(pool, i)
		end
	end
end

-- S98: `perPeriod` templates of `templates` for a seed, drawn without repetition from the templates open at `level`.
-- S159: `slots` first (one template of each group, in order, when the group has one open; never a PvP one), then
-- the rest from every group left. Powroty: at most Daily.MAX_PVP PvP template.
local function pickTemplates(
	templates: { Quests.DailyTemplate },
	perPeriod: number,
	seed: number,
	characterId: string,
	level: number,
	slots: { string }?,
	ctx: DrawContext?
): { DailyEntry }
	local rng = seeded(seed, characterId)
	local pool = openTemplates(templates, level, nil, ctx)
	local list: { DailyEntry } = {}
	local groups: { string } = slots or {}
	for _, slot in groups do
		if #list >= perPeriod then
			break
		end
		local group, indexOf = {}, {}
		for i, template in pool do
			if template.slot == slot and template.pvp ~= true then
				table.insert(group, template)
				indexOf[template] = i
			end
		end
		if #group > 0 then
			local template = draw(group, rng)
			table.remove(pool, indexOf[template])
			table.insert(list, entryOf(template, level, rng))
		end
	end
	local pvp = 0
	while #list < perPeriod and #pool > 0 do
		local template = draw(pool, rng)
		table.insert(list, entryOf(template, level, rng))
		if template.pvp == true then
			pvp += 1
			if pvp >= Quests.Daily.MAX_PVP then
				dropPvp(pool)
			end
		end
	end
	return list
end

local function daySeed(userId: number, day: number): number
	return (userId * 7919 + day * 104729) % 2147483647
end

local function weekSeed(userId: number, week: number): number
	return (userId * 7919 + week * 15485863) % 2147483647
end

-- The day's contracts for a character (deterministic for the same user, character, day and context): Daily.OFFER of
-- them, any Daily.PER_DAY pay.
function QuestLogic.dailyFor(
	userId: number,
	characterId: string,
	day: number,
	level: number,
	ctx: DrawContext?
): { DailyEntry }
	return pickTemplates(
		Quests.Daily.templates,
		Quests.Daily.OFFER,
		daySeed(userId, day),
		characterId,
		level,
		Quests.Daily.SLOTS,
		ctx
	)
end

-- S159: the contract that replaces contract `index` of a period list on a reroll: another template of `templates` open
-- at `level` that is not on the list (the same group first, any group else; PvP only when the list holds no other
-- PvP card); `n` = the reroll of the period (another draw each). Nil when the index is out of the list or nothing else
-- is open.
local function rerollIn(
	templates: { Quests.DailyTemplate },
	list: { DailyEntry },
	index: number,
	seed: number,
	characterId: string,
	level: number,
	n: number,
	ctx: DrawContext?
): DailyEntry?
	local old = list[index]
	if not old then
		return nil
	end
	local byId: { [string]: Quests.DailyTemplate } = {}
	for _, template in templates do
		byId[template.id] = template
	end
	local taken: { [string]: boolean } = {}
	local pvp = 0
	for i, entry in list do
		taken[entry.template] = true
		local template = byId[entry.template]
		if i ~= index and template and template.pvp == true then
			pvp += 1
		end
	end
	local pool = openTemplates(templates, level, taken, ctx)
	if pvp >= Quests.Daily.MAX_PVP then
		dropPvp(pool)
	end
	if #pool == 0 then
		return nil
	end
	local before = byId[old.template]
	local same = {}
	for _, template in pool do
		if before and before.slot ~= nil and template.slot == before.slot then
			table.insert(same, template)
		end
	end
	local rng = seeded((seed + (index * 31 + n) * 1299709) % 2147483647, characterId)
	return entryOf(draw(if #same > 0 then same else pool, rng), level, rng)
end

function QuestLogic.rerollDaily(
	list: { DailyEntry },
	index: number,
	userId: number,
	characterId: string,
	day: number,
	level: number,
	n: number,
	ctx: DrawContext?
): DailyEntry?
	return rerollIn(Quests.Daily.templates, list, index, daySeed(userId, day), characterId, level, n, ctx)
end

-- Powroty: the same for a weekly contract (Weekly.REROLLS a week).
function QuestLogic.rerollWeekly(
	list: { DailyEntry },
	index: number,
	userId: number,
	characterId: string,
	week: number,
	level: number,
	n: number,
	ctx: DrawContext?
): DailyEntry?
	return rerollIn(Quests.Weekly.templates, list, index, weekSeed(userId, week), characterId, level, n, ctx)
end

-- S98: the week's contracts for a character (deterministic for the same user, character and week; another sequence
-- than the daily ones of the same day). Powroty: Weekly.OFFER of them, any Weekly.PER_WEEK pay.
function QuestLogic.weeklyFor(
	userId: number,
	characterId: string,
	week: number,
	level: number,
	ctx: DrawContext?
): { DailyEntry }
	return pickTemplates(
		Quests.Weekly.templates,
		Quests.Weekly.OFFER,
		weekSeed(userId, week),
		characterId,
		level,
		nil,
		ctx
	)
end

-- Powroty (audit S8): the contracts nobody started yet follow the character's level of now, not the level of the
-- morning: an open entry with no progress gets its template's objective at `level` again (the hunting ground of a
-- prey too, drawn from `seed` and the index). Returns the indices it changed and their new entries.
function QuestLogic.relevel(
	templates: { Quests.DailyTemplate },
	list: { DailyEntry },
	seed: number,
	characterId: string,
	level: number
): { [number]: DailyEntry }
	local byId: { [string]: Quests.DailyTemplate } = {}
	for _, template in templates do
		byId[template.id] = template
	end
	local out: { [number]: DailyEntry } = {}
	for index, entry in list do
		local template = byId[entry.template]
		if template and not entry.claimed and (entry.progress or 0) == 0 then
			local rng = seeded((seed + (index * 131 + level) * 7919) % 2147483647, characterId)
			local fresh = entryOf(template, level, rng)
			if not QuestLogic.sameObjective(fresh.objective, entry.objective) then
				out[index] = fresh
			end
		end
	end
	return out
end

-- Whether two objectives ask the same (shallow: every field equal).
function QuestLogic.sameObjective(a: any, b: any): boolean
	if type(a) ~= "table" or type(b) ~= "table" then
		return false
	end
	for k, v in a do
		if b[k] ~= v then
			return false
		end
	end
	for k, v in b do
		if a[k] ~= v then
			return false
		end
	end
	return true
end

QuestLogic.daySeed = daySeed
QuestLogic.weekSeed = weekSeed

-- S98: the boss of the week's boss contract: the highest boss whose quest level the character has (S134c:
-- BossScaling.questLevel = boss level - 5, the old entry level; the dungeon opens 10 below); nil below the first.
function QuestLogic.bossContractFor(level: number): string?
	local best, bestLevel = nil, -math.huge
	for _, def in Bosses.list do
		if BossScaling.questLevel(def.level) <= level and def.level > bestLevel then
			best, bestLevel = def.id, def.level
		end
	end
	return best
end

export type WeeklyState = {
	week: number,
	list: { any },
	rerolls: number,
	boss: { boss: string, progress: number, claimed: boolean }?,
}

-- S98: what the week has for the player: `ready` = things to collect (powroty: a done contract waiting for room, the
-- weekly chest, the boss contract done but not paid), `open` = contracts still to do before the chest and the boss
-- contract not won yet (Logic/Dailies.waiting).
function QuestLogic.weeklyOpen(weekly: WeeklyState?): (number, number)
	if type(weekly) ~= "table" then
		return 0, 0
	end
	local ready, open = Dailies.waiting(weekly, Quests.Weekly.PER_WEEK)
	local boss = weekly.boss
	if boss and not boss.claimed then
		if boss.progress >= Quests.Weekly.bossContract.n then
			ready += 1
		else
			open += 1
		end
	end
	return ready, open
end

return QuestLogic
