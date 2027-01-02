--!strict
-- Q-typy-zadan (2026-12-15, docs/zespol/questy/R01/zabij.md): the encounters of the objective types packLeader / defend /
-- track / mechanic / miniboss (Data/Quests/Types, rules Data/QuestSpawnRules, pure parts Logic/QuestSpawns). One
-- encounter per quest objective (a mechanic's per object) and server, shared by every player near who has it open; its
-- monsters come from QuestSpawnService.Spawn (quest level +1..+3, Elites +2..+3, never below the quest).
--   packLeader  a player with the objective comes within its trigger (or into its area): the named Elite leader and its
--               guards spawn at the point; the leader's death counts ("leader"), the guards flee and leave
--   miniboss    the same with one stronger named Elite ("boss"); it comes back only for a player who still needs it,
--               QuestSpawnRules.miniboss.respawn seconds after its death at the earliest. Q-fabula: with `phases` its HP
--               thresholds raise helpers ("guard") around it, say the phase's line to the players near and, with
--               `shield`, keep it from taking damage until those helpers are down (the finale's Brother Ilvar)
--   track       the trail's traces are `use` anchors (SideQuestService / Logic/SideQuests, in their order); once all are
--               read, the quarry spawns at the last one for a player within its trigger ("quarry")
--   mechanic    using an object (the QuestEvents "use" of SideQuestService) wakes its guardian (an Elite) at the anchor;
--               its death counts with the anchor ("guardian")
--   defend      a player with the objective in the circle starts wave 1; waves of QuestSpawns.waveSize(players in the
--               circle) come in packets from outside the circle and attack; every cleared wave counts for the players in
--               the circle ("wave"); a wave over its time or a circle left empty fails: QuestEvents "encounter" with
--               step "fail" (the objective back to 0, Logic/SideQuests.advance) and the monsters leave
-- Progress goes through QuestEvents "encounter" { quest, index, step, anchor? } (QuestService.handle -> the story and the
-- side quests); a kill counts for CombatService.ResolveQuestCredit's players plus the players near with the objective.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local QuestSpawns = require(Shared.Logic.QuestSpawns)
local Quests = require(Shared.Data.Quests)
local Rng = require(Shared.Logic.Rng)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)
local SideQuests = require(Shared.Logic.SideQuests)

local log = Log.new("QuestEncounterService")

local QuestEncounterService = {
	Name = "QuestEncounterService",
	Deps = {
		"PlayerStateService",
		"QuestSpawnService",
		"CombatService",
		"SideQuestService",
		"ResourceService",
		"MonsterService",
	},
}

local PlayerStateService: any
local QuestSpawnService: any
local MonsterService: any
local CombatService: any
local SideQuestService: any
local ResourceService: any

local rules = QuestSpawns.Rules
local rng = Rng.new()
local TICK = 1

type Role = "leader" | "guard" | "boss" | "quarry" | "guardian" | "wave" | "commander"

type Encounter = {
	key: string,
	base: string, -- quest#index
	type: string,
	quest: string,
	index: number,
	objective: any,
	level: number,
	anchor: string?,
	map: string,
	centre: Vector3,
	radius: number,
	monsters: { [any]: Role },
	byEntity: { [string]: any },
	lastNear: number,
	-- defend
	wave: number,
	toSpawn: number,
	nextPacket: number,
	waveStart: number,
	gapUntil: number?,
	commander: boolean, -- the named foe of the last wave came
	participants: { [Player]: boolean },
	-- miniboss in phases (Q-fabula)
	phase: number, -- phases started
	shield: boolean, -- the boss is shielded by the helpers of the current phase
}

local encounters: { [string]: Encounter } = {}
local cooldown: { [string]: number } = {}

-- A player with an objective open this tick: where they stand (world) and the open objective.
type Present = { player: Player, at: Vector3, open: QuestSpawns.Open }

local function rootOf(player: Player): BasePart?
	local model = player.Character
	return model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
end

local function flat(a: Vector3, b: Vector3): number
	return Vector3.new(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

local function nameKeyOf(objective: any): string?
	return objective.name
end

local function toast(players: { Player }, key: string, args: { [string]: any }?, kind: string)
	for _, player in players do
		if player.Parent ~= nil then
			Net.Fire(player, "Toast", key, args, kind)
		end
	end
end

local function fire(player: Player, e: Encounter, step: string)
	QuestEvents.fire(player, "encounter", { quest = e.quest, index = e.index, step = step, anchor = e.anchor })
end

-- Who has which encounter objective open now: base key -> players present (alive, with a character).
local function gatherPresent(): { [string]: { Present } }
	local out: { [string]: { Present } } = {}
	for _, player in Players:GetPlayers() do
		local char = PlayerStateService.HasState(player) and PlayerStateService.GetCharacter(player)
		local root = rootOf(player)
		if not char or not root or ResourceService.IsDead(player) then
			continue
		end
		for _, open in QuestSpawns.openObjectives(char.quests) do
			if QuestSpawns.isEncounter(open.objective) then
				local base = QuestSpawns.key(open.quest, open.index)
				local list = out[base]
				if not list then
					list = {}
					out[base] = list
				end
				table.insert(list, { player = player, at = root.Position, open = open })
			end
		end
	end
	return out
end

local function track(e: Encounter, monster: any?, role: Role)
	if not monster then
		return
	end
	e.monsters[monster] = role
	if monster.entity then
		e.byEntity[monster.entity.id] = monster
	end
	monster.home = e.centre
end

local function spawnRole(e: Encounter, role: Role, kind: string, at: Vector3, attributes: { [string]: any }?): any?
	local elite = role == "leader" or role == "boss" or role == "quarry" or role == "guardian" or role == "commander"
	local roll = if role == "boss" then 1 else rng:next()
	local level, variant = QuestSpawns.levelFor(e.level, if elite then "elite" else "normal", roll)
	local mods = if role == "boss" then { hpMul = rules.miniboss.hpMul, atkMul = rules.miniboss.atkMul } else nil
	local attrs: { [string]: any } = table.clone(attributes or {})
	local nameKey = if elite then nameKeyOf(e.objective) else nil
	if nameKey then
		attrs.NameKey = nameKey
	end
	if e.objective.area then
		attrs.AreaId = e.objective.area
	end
	local monster = QuestSpawnService.Spawn({
		kind = kind,
		variant = variant :: any,
		level = level,
		at = at,
		attributes = attrs,
		mods = mods,
	})
	track(e, monster, role)
	return monster
end

local function ring(centre: Vector3, distance: number, angle: number?): Vector3
	local a = angle or rng:float(0, math.pi * 2)
	return centre + Vector3.new(math.cos(a) * distance, 0, math.sin(a) * distance)
end

-- Bug 219: a helper of an encounter on the ring round `centre` where it can walk: the asked angle first, then the next
-- ones to both sides, then nearer (Brother Ilvar's helpers stood inside the wyrm lair's rocks: never reached, they kept
-- his shield up for good). Nothing free = the plain ring, as before.
local RING_TURNS = 6
local function clearRing(map: string, centre: Vector3, distance: number, angle: number?): Vector3
	local first = angle or rng:float(0, math.pi * 2)
	local land = Maps.get(map)
	if land then
		local offset = Vector3.new(land.offset.x, land.offset.y, land.offset.z)
		for _, share in { 1, 0.6 } do
			for turn = 0, RING_TURNS * 2 - 1 do
				local side = if turn % 2 == 0 then 1 else -1
				local a = first + side * math.ceil(turn / 2) * math.pi / RING_TURNS
				local spot = MonsterService.ClearSpot(map, offset, ring(centre, distance * share, a))
				if spot then
					return spot
				end
			end
		end
	end
	return ring(centre, distance, first)
end

local function newEncounter(open: QuestSpawns.Open, centre: Vector3, map: string, anchor: string?): Encounter
	local objective = open.objective
	local base = QuestSpawns.key(open.quest, open.index)
	return {
		key = QuestSpawns.key(open.quest, open.index, anchor),
		base = base,
		type = objective.type,
		quest = open.quest,
		index = open.index,
		objective = objective,
		level = open.level,
		anchor = anchor,
		map = map,
		centre = centre,
		radius = QuestSpawns.triggerRadius(objective),
		monsters = {},
		byEntity = {},
		lastNear = os.clock(),
		wave = 0,
		toSpawn = 0,
		nextPacket = 0,
		waveStart = 0,
		gapUntil = nil,
		commander = false,
		participants = {},
		phase = 0,
		shield = false,
	}
end

-- Releases every monster of an encounter (`flee`: they walk off first) and forgets it; `wait` = seconds before it can
-- start again.
local function finish(e: Encounter, wait: number, flee: boolean?)
	encounters[e.key] = nil
	cooldown[e.key] = os.clock() + wait
	for monster in e.monsters do
		if flee and monster:IsAlive() then
			-- after the leader falls the pack scatters away from the fight and leaves
			local away = monster:Position() - e.centre
			local dir = if away.Magnitude > 1 then away.Unit else Vector3.new(1, 0, 0)
			monster.home = monster:Position() + Vector3.new(dir.X, 0, dir.Z) * 80
			monster:StartReturn()
			task.delay(rules.pack.flee, function()
				QuestSpawnService.Release(monster)
			end)
		else
			QuestSpawnService.Release(monster)
		end
	end
end

local function waveStart(e: Encounter, players: number)
	e.wave += 1
	e.toSpawn = QuestSpawns.waveSize(players)
	e.nextPacket = os.clock()
	e.waveStart = os.clock()
	e.gapUntil = nil
	local list = {}
	for player in e.participants do
		table.insert(list, player)
	end
	toast(list, "quest.defend.wave", { wave = e.wave, n = e.objective.n }, "warning")
end

-- Starts the encounter of an open objective for a player standing at `at` (world).
local function start(open: QuestSpawns.Open, at: Vector3, anchor: string?, anchorAt: Vector3?): Encounter?
	local objective = open.objective
	local centre: Vector3? = anchorAt
	local map = ""
	if not centre then
		local point = QuestSpawns.point(objective)
		if not point then
			return nil
		end
		map = point.map
		centre = QuestSpawnService.WorldPoint(point.map, point.x, point.z, at.Y)
		-- a pack of a whole area (no point of its own) comes out pack.ahead studs from the player, towards the area's
		-- middle, as soon as they walk in
		if centre and QuestSpawns.areaTriggered(objective) then
			local towards = Vector3.new(centre.X - at.X, 0, centre.Z - at.Z)
			local dir = if towards.Magnitude > 1 then towards.Unit else Vector3.new(0, 0, 1)
			local step = math.min(rules.pack.ahead, towards.Magnitude)
			centre = Vector3.new(at.X + dir.X * step, at.Y + 6, at.Z + dir.Z * step)
		end
	end
	if not centre then
		return nil
	end
	local e = newEncounter(open, centre, map, anchor)
	local t = objective.type
	local kind = objective.monster :: string
	if t == "packLeader" then
		local leader = spawnRole(e, "leader", kind, centre)
		if not leader then
			return nil
		end
		local guards = objective.guards or rules.pack.guards
		for i = 1, guards do
			spawnRole(
				e,
				"guard",
				objective.guard or kind,
				clearRing(map, centre, rng:float(6, 11), (i / guards) * math.pi * 2),
				{ GroupSize = math.min(4, guards) }
			)
		end
	elseif t == "miniboss" then
		if not spawnRole(e, "boss", kind, centre) then
			return nil
		end
	elseif t == "track" then
		if not spawnRole(e, "quarry", kind, centre) then
			return nil
		end
	elseif t == "mechanic" then
		if not spawnRole(e, "guardian", kind, clearRing(map, centre, 7)) then
			return nil
		end
	elseif t == "defend" then
		e.wave = 0
	else
		return nil
	end
	encounters[e.key] = e
	return e
end

-- The living players with the objective open within `radius` of the encounter.
local function near(e: Encounter, present: { [string]: { Present } }, radius: number): { Present }
	local out = {}
	local list: { Present } = present[e.base] or {}
	for _, entry in list do
		if flat(entry.at, e.centre) <= radius then
			if e.anchor == nil or not table.find(entry.open.used, e.anchor) then
				table.insert(out, entry)
			end
		end
	end
	return out
end

local function players(list: { Present }): { Player }
	local out = {}
	for _, entry in list do
		table.insert(out, entry.player)
	end
	return out
end

local function living(e: Encounter, role: Role?): number
	local n = 0
	for monster, r in e.monsters do
		if monster:IsAlive() and (role == nil or r == role) then
			n += 1
		elseif not monster:IsAlive() then
			e.monsters[monster] = nil
		end
	end
	return n
end

-- One defence tick: packets, a cleared wave, the gap, a failure.
local function stepDefend(e: Encounter, present: { [string]: { Present } })
	local now = os.clock()
	local inCircle = near(e, present, e.radius)
	for _, entry in inCircle do
		e.participants[entry.player] = true
	end
	if #near(e, present, e.radius * rules.defend.leaveMul) > 0 then
		e.lastNear = now
	end
	local failed = now - e.lastNear > rules.defend.leave
		or (e.wave > 0 and e.gapUntil == nil and now - e.waveStart > rules.defend.waveSeconds)
	if failed then
		local list = {}
		for player in e.participants do
			if player.Parent ~= nil then
				table.insert(list, player)
				fire(player, e, "fail")
			end
		end
		toast(list, "quest.defend.failed", nil, "error")
		finish(e, rules.defend.retry)
		return
	end
	if e.wave == 0 or (e.gapUntil and now >= e.gapUntil) then
		waveStart(e, math.max(1, #inCircle))
		return
	end
	if e.gapUntil then
		return
	end
	if e.toSpawn > 0 and now >= e.nextPacket then
		local packet = math.min(rules.defend.packet, e.toSpawn)
		local angle = rng:float(0, math.pi * 2)
		local targets = players(inCircle)
		for i = 1, packet do
			local at = clearRing(e.map, e.centre, rules.defend.spawnDistance + rng:float(0, 6), angle + (i - 2) * 0.25)
			local kind = e.objective.monster :: string
			local monster = spawnRole(e, "wave", kind, at, { GroupSize = rules.defend.packet })
			if monster and #targets > 0 then
				monster.leashRange = e.radius * 4
				monster:AddThreat(targets[rng:int(1, #targets)], 0)
			end
		end
		e.toSpawn -= packet
		e.nextPacket = now + rules.defend.packetGap
		-- the last wave of an objective with a named foe brings it with its first packet
		if e.wave == e.objective.n and e.objective.name and not e.commander then
			e.commander = true
			local kind = e.objective.monster :: string
			local boss = spawnRole(e, "commander", kind, clearRing(e.map, e.centre, rules.defend.spawnDistance, angle))
			if boss and #targets > 0 then
				boss.leashRange = e.radius * 4
				boss:AddThreat(targets[rng:int(1, #targets)], 0)
			end
		end
		return
	end
	if e.toSpawn <= 0 and living(e) == 0 then
		-- the wave is down: it counts for everyone with the objective in the circle (or just outside)
		local list = near(e, present, e.radius * rules.defend.leaveMul)
		for _, entry in list do
			fire(entry.player, e, "wave")
		end
		if e.wave >= e.objective.n then
			toast(players(list), "quest.defend.won", nil, "success")
			finish(e, rules.triggerCooldown)
			return
		end
		toast(players(list), "quest.defend.cleared", { wave = e.wave, n = e.objective.n }, "success")
		e.gapUntil = now + rules.defend.gap
	end
end

local function bossOf(e: Encounter): any?
	for monster, role in e.monsters do
		if role == "boss" and monster:IsAlive() then
			return monster
		end
	end
	return nil
end

-- Q-fabula: a miniboss in phases. A threshold of its HP starts the next phase (its helpers rise around it and go for
-- the players near, its line is shown, a shield holds while they live); the shield drops once they are down.
local function stepPhases(e: Encounter, present: { [string]: { Present } })
	local boss = bossOf(e)
	if not boss then
		return
	end
	local list = near(e, present, e.radius * 3)
	local targets = players(list)
	local share = boss.hp / math.max(1, boss.stats.maxHp)
	local due = QuestSpawns.phaseDue(e.objective, share, e.phase)
	if due then
		e.phase = due
		local phase = (e.objective.phases :: { any })[due]
		for i = 1, phase.guards do
			local at = clearRing(e.map, boss:Position(), rng:float(8, 12), (i / phase.guards) * math.pi * 2)
			local helper = spawnRole(e, "guard", phase.guard, at, { GroupSize = math.min(4, phase.guards) })
			if helper and #targets > 0 then
				helper.leashRange = e.radius * 4
				helper:AddThreat(targets[rng:int(1, #targets)], 0)
			end
		end
		e.shield = phase.shield == true
		if phase.say then
			toast(targets, phase.say, nil, "warning")
		end
	end
	if e.shield then
		if living(e, "guard") > 0 then
			boss.invulnerable = true
		else
			e.shield = false
			if boss.state ~= "return" then
				boss.invulnerable = false
			end
			toast(targets, "quest.phase.shieldDown", nil, "success")
		end
	end
end

-- The other encounters: nobody with the objective near for the type's idle time = they leave without a win.
local function stepFight(e: Encounter, present: { [string]: { Present } })
	if living(e) == 0 then
		finish(e, rules.triggerCooldown)
		return
	end
	if e.type == "miniboss" and e.objective.phases then
		stepPhases(e, present)
	end
	local idle = if e.type == "packLeader"
		then rules.pack.idle
		elseif e.type == "miniboss" then rules.miniboss.idle
		elseif e.type == "track" then rules.track.idle
		else rules.mechanic.idle
	if #near(e, present, e.radius * 3) > 0 then
		e.lastNear = os.clock()
	elseif os.clock() - e.lastNear > idle then
		finish(e, 0)
	end
end

local function step()
	local present = gatherPresent()
	local now = os.clock()
	-- start: a player with the objective in its trigger (mechanic: through the use of its object)
	for base, list in present do
		for _, entry in list do
			local objective = entry.open.objective
			if objective.type == "mechanic" then
				continue
			end
			if QuestSpawns.stage(objective, entry.open.used) == "trail" then
				continue
			end
			if encounters[base] or (cooldown[base] or 0) > now then
				continue
			end
			local map, x, z = SideQuestService.WhereIs(entry.player)
			if map and QuestSpawns.inTrigger(objective, map, x, z) then
				start(entry.open, entry.at)
			end
		end
	end
	for _, e in table.clone(encounters) do
		if e.type == "defend" then
			stepDefend(e, present)
		else
			stepFight(e, present)
		end
	end
end

-- A monster of an encounter died: the steps of its role.
local function onKilled(info: any, credit: { Player })
	local entityId = info.entityId
	for _, e in encounters do
		local monster = e.byEntity[entityId]
		if not monster then
			continue
		end
		e.byEntity[entityId] = nil
		local role = e.monsters[monster]
		e.monsters[monster] = nil
		local stepName = if role == "leader"
			then "leader"
			elseif role == "boss" then "boss"
			elseif role == "quarry" then "quarry"
			elseif role == "guardian" then "guardian"
			else nil
		if stepName then
			-- everyone the kill counts for (share of the damage, party) and everyone near with the objective open
			local got: { [Player]: boolean } = {}
			for _, player in (info.questCredit or credit) :: { Player } do
				got[player] = true
			end
			for _, entry in near(e, gatherPresent(), e.radius + 15) do
				got[entry.player] = true
			end
			for player in got do
				fire(player, e, stepName)
			end
			finish(e, if role == "boss" then rules.miniboss.respawn else rules.triggerCooldown, role == "leader")
		end
		return
	end
end

-- A used object of a `mechanic` objective wakes its guardian (once per object while it lives).
local function onUse(player: Player, anchor: string)
	local char = PlayerStateService.HasState(player) and PlayerStateService.GetCharacter(player)
	local root = rootOf(player)
	if not char or not root then
		return
	end
	local target = SideQuests.usableAnchors(char.quests)[anchor]
	if not target then
		return
	end
	local quest: any = if target.main then Quests.Main.get(target.quest) else Quests.npcQuest(target.quest)
	local objective = quest and quest.objectives[target.index]
	if not objective or objective.type ~= "mechanic" then
		return
	end
	local key = QuestSpawns.key(target.quest, target.index, anchor)
	if encounters[key] then
		return
	end
	local at = SideQuestService.AnchorPosition(anchor) or root.Position
	local map = SideQuestService.WhereIs(player) or ""
	local open: QuestSpawns.Open = {
		quest = target.quest,
		index = target.index,
		objective = objective,
		level = quest.level,
		have = 0,
		used = {},
		main = target.main == true,
	}
	local e = start(open, root.Position, anchor, at)
	if e then
		e.map = map
		Net.Fire(player, "Toast", "quest.mechanic.woke", nil, "warning")
	end
end

-- Admin / tests: the encounters running now (key -> type, living monsters, wave).
function QuestEncounterService.List(): { { key: string, type: string, alive: number, wave: number } }
	local out = {}
	for key, e in encounters do
		table.insert(out, { key = key, type = e.type, alive = living(e), wave = e.wave })
	end
	return out
end

function QuestEncounterService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	QuestSpawnService = registry.Get("QuestSpawnService")
	CombatService = registry.Get("CombatService")
	SideQuestService = registry.Get("SideQuestService")
	ResourceService = registry.Get("ResourceService")
	MonsterService = registry.Get("MonsterService")
end

function QuestEncounterService.Start()
	if not ServerMode.isWorld() then
		return
	end
	CombatService.MonsterKilled:Connect(onKilled)
	QuestEvents.Fired:Connect(function(player: Player, kind: string, data: { [string]: any })
		if kind == "use" and type(data.anchor) == "string" then
			onUse(player, data.anchor)
		end
	end)
	task.spawn(function()
		while true do
			task.wait(TICK)
			local ok, err = pcall(function()
				step()
			end)
			if not ok then
				log:error("quest encounters failed: %s", tostring(err))
			end
		end
	end)
end

return QuestEncounterService
