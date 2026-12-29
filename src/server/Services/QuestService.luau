--!strict
-- Quests (DESIGN §20). The story: one accepted main quest at a time (character.quests.main), taken from its
-- giver NPC once the level allows it and handed in at its turn-in NPC. Daily contracts (powroty 2026-12-15, "3 z 5 +
-- Skrzynia dnia"): Daily.OFFER per UTC day (Logic/QuestLogic.dailyFor), active automatically, any Daily.PER_DAY pay the
-- moment they are done, then the Daily Chest opens anywhere (DailyChest); the board gives a second swap.
-- Progress comes from QuestEvents (combat, gathering, fishing, upgrades, …), kills (CombatService credit),
-- levels, map changes and talking to NPCs. Rewards check the backpack space first. S27: every event also goes to
-- the side quests (SideQuestService.Handle) and, S99, to the hunting contract (ContractService.Handle).
-- S98 (docs/DESIGN-15.md §3.1): weekly contracts (3 per week from Monday 00:00 UTC, Logic/QuestLogic.weeklyFor) and
-- the week's boss contract (the highest boss open to the character, `Weekly.bossContract.n` won dungeon runs: only
-- the "boss" event DungeonService fires after a won run counts, so Config.Boss.dailyRuns always applies), both
-- collected at the board.
-- S101b (DESIGN-15 §3.5): answers on quest pages (QuestSay(questId, choiceId), Logic/Dialogue.canSay, saved for good in
-- character.quests.said; an `item` answer needs the backpack space first) for the story and the side quests, and
-- CompanionService.Refresh after every change of the active quests (the companion of Logic/Companion).
-- S102 (docs/FABULA.md §2.1): the story runs on the side-quest machinery (Logic/SideQuests.mainEntry / advance: `use`
-- anchors in quests.main.used, `deliver`, places to reach), hand-in keeps the place in the story (mainDone = index of
-- the quest, mainLast = its id; Logic/StoryProgress recounts both on load) and story events queue the cutscenes of
-- Data/Cutscenes in quests.scenes (false = queued); the client plays them and reports CutsceneDone(sceneId).
-- S159 (owner 2026-10-20, docs/DESIGN.md §20): 4 daily contracts by groups, one free reroll a day (DailyReroll, anywhere),
-- and the set bonuses: collecting the last daily (weekly) contract also pays the set's bonus (Data/Quests/Daily.bonus with
-- the account's streak of full days, Weekly.bonus) and its Dragon Shards once per account and day (week), from
-- Daily.SHARD_MIN_LEVEL (Logic/Dailies, account.dailies).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local Binding = require(Shared.Logic.Binding)
local Signal = require(ReplicatedStorage.Packages.Signal)

local Clock = require(Shared.Util.Clock)
local Config = require(Shared.Config)
local ClassItems = require(Shared.Logic.ClassItems)
local Areas = require(Shared.Data.Areas)
local Contracts = require(Shared.Logic.Contracts)
local Cutscenes = require(Shared.Logic.Cutscenes)
local DayStreak = require(Shared.Logic.DayStreak)
local Dailies = require(Shared.Logic.Dailies)
local ExpFreeze = require(Shared.Logic.ExpFreeze)
local Dialogue = require(Shared.Logic.Dialogue)
local ItemRoll = require(Shared.Logic.ItemRoll)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local Npcs = require(Shared.Data.Npcs)
local NpcVisibility = require(Shared.Logic.NpcVisibility)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local QuestFocus = require(Shared.Logic.QuestFocus)
local QuestLogic = require(Shared.Logic.QuestLogic)
local QuestTalk = require(Shared.Logic.QuestTalk)
local Quests = require(Shared.Data.Quests)
local Rng = require(Shared.Logic.Rng)
local SideQuests = require(Shared.Logic.SideQuests)
local Skills = require(Shared.Logic.Skills)
local StoryRewards = require(Shared.Logic.StoryRewards)
local Time = require(Shared.Logic.Time)
local Tutorial = require(Shared.Logic.Tutorial)
local Types = require(Shared.Types)

local log = Log.new("QuestService")

local QuestService = {
	Name = "QuestService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"InventoryService",
		"LevelService",
		"CombatService",
		"NpcService",
		"ZoneService",
		"SideQuestService",
		"ContractService", -- S99: hunting contracts (ContractService.Handle)
		"CosmeticService", -- S97: Reward.cosmetic (the Dragonslayer's mount skin of the quest vaelgrath)
		"StatService", -- owner 2026-12-15: questDrop (a travel pet) raises the chance of a quest item
	},
	-- S155: (player, questId) after a story quest was accepted; TutorialService (the "quest" step)
	MainAccepted = Signal.new(),
}

local PlayerStateService: any
local CharacterService: any
local InventoryService: any
local LevelService: any
local StatService: any
local CombatService: any
local NpcService: any
local ZoneService: any
local SideQuestService: any
local ContractService: any
local CosmeticService: any
local SeasonService: any -- S152: season pass points (registry.Get only, no Deps)
local Registry: any -- S101b: CompanionService during play (it is not in Deps: no cycle with the quest services)

local rng = Rng.new()

-- powroty: a done contract pays at once (defined with the claims)
local payDaily: (player: Player, index: number, auto: boolean) -> (boolean, string?)
local payWeekly: (player: Player, index: number, auto: boolean) -> (boolean, string?)
local payBoss: (player: Player, auto: boolean) -> (boolean, string?)

-- S101b: the companion follows the active quests (Logic/Companion.want).
local function refreshCompanion(player: Player)
	local companions = Registry and Registry.Get("CompanionService")
	if companions then
		companions.Refresh(player)
	end
end

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

local function itemArg(item: string): string
	return `@quest.item.{item}`
end

-- Powroty: what the draw needs to know beyond the level: whether the character has a quest to hand in (a hunting
-- contract to take or running, the story quest, a side quest running), so "hand in" is never impossible.
local function drawContext(char: Types.CharacterData): QuestLogic.DrawContext
	local quests: any = char.quests
	local state = Contracts.stateOf(quests)
	local active = if type(quests.side) == "table" then quests.side.active else nil
	local side = type(active) == "table" and next(active) ~= nil
	local handin = #state.active > 0 or #Contracts.eligible(state, char.level) > 0 or quests.main ~= nil or side
	return { handin = handin }
end

-- Powroty: the character gains no EXP (the level cap, the Monk's freeze): the contracts pay gold instead.
local function noExp(char: Types.CharacterData): boolean
	return char.level >= Config.MaxLevel or ExpFreeze.isFrozen(char.expFrozen, char.expFrozenUntil, Clock.now())
end

-- Daily contracts of today (regenerated on a new UTC day).
local function ensureDaily(player: Player)
	local char = character(player)
	if not char then
		return
	end
	local today = Time.dayNumber(Clock.now())
	local daily = char.quests.daily
	if daily.day == today and #daily.list > 0 then
		return
	end
	local list = QuestLogic.dailyFor(player.UserId, char.id, today, char.level, drawContext(char))
	PlayerStateService.Set(
		player,
		{ "character", "quests", "daily" },
		{ day = today, list = list, rerolls = 0, swaps = 0, bonus = false }
	)
end

-- S98: the week's boss contract for the character's level (nil below the first boss's entry level).
local function bossContract(level: number): { boss: string, progress: number, claimed: boolean }?
	local bossId = QuestLogic.bossContractFor(level)
	return if bossId then { boss = bossId, progress = 0, claimed = false } else nil
end

-- S98: weekly contracts of this week (regenerated on a new week). A character that reaches the first boss's entry
-- level during the week gets the boss contract at once; once given, its boss stays until the week ends.
local function ensureWeekly(player: Player)
	local char = character(player)
	if not char then
		return
	end
	local week = Time.weekNumber(Clock.now())
	local weekly: any = char.quests.weekly
	if type(weekly) ~= "table" or weekly.week ~= week then
		PlayerStateService.Set(player, { "character", "quests", "weekly" }, {
			week = week,
			list = QuestLogic.weeklyFor(player.UserId, char.id, week, char.level, drawContext(char)),
			rerolls = 0,
			swaps = 0,
			boss = bossContract(char.level),
			bonus = false,
		})
		return
	end
	if type(weekly.list) ~= "table" or #weekly.list == 0 then
		local list = QuestLogic.weeklyFor(player.UserId, char.id, week, char.level, drawContext(char))
		if #list > 0 then
			PlayerStateService.Set(player, { "character", "quests", "weekly", "list" }, list)
		end
	end
	if weekly.boss == nil then
		local contract = bossContract(char.level)
		if contract then
			PlayerStateService.Set(player, { "character", "quests", "weekly", "boss" }, contract)
		end
	end
end

-- Powroty (audit S8): after a level up the contracts nobody started follow the new level (QuestLogic.relevel: the
-- hunt's count, the prey's hunting ground), not the level of the morning.
local function relevelSets(player: Player)
	local char = character(player)
	if not char then
		return
	end
	local daily: any = char.quests.daily
	if
		type(daily) == "table"
		and type(daily.list) == "table"
		and not Dailies.locked(daily.list, Quests.Daily.PER_DAY)
	then
		local seed = QuestLogic.daySeed(player.UserId, daily.day or 0)
		for index, entry in QuestLogic.relevel(Quests.Daily.templates, daily.list, seed, char.id, char.level) do
			PlayerStateService.Set(player, { "character", "quests", "daily", "list", index } :: { any }, entry)
		end
	end
	local weekly: any = char.quests.weekly
	if
		type(weekly) == "table"
		and type(weekly.list) == "table"
		and not Dailies.locked(weekly.list, Quests.Weekly.PER_WEEK)
	then
		local seed = QuestLogic.weekSeed(player.UserId, weekly.week or 0)
		for index, entry in QuestLogic.relevel(Quests.Weekly.templates, weekly.list, seed, char.id, char.level) do
			PlayerStateService.Set(player, { "character", "quests", "weekly", "list", index } :: { any }, entry)
		end
	end
end

local function canFit(player: Player, items: { { id: string, n: number } }?): boolean
	if not items or #items == 0 then
		return true
	end
	local stacks = {}
	for _, item in items do
		table.insert(stacks, ItemRoll.makeStack(item.id, item.n, "check"))
	end
	return InventoryService.CanFit(player, stacks)
end

-- `questId`: a story hand-in in the conversation (the client leaves its line out under the reward card).
local function give(player: Player, reward: Quests.Reward, questId: string?)
	LevelService.GiveExp(player, reward.exp, "quest")
	local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return gold + reward.gold
	end)
	Analytics.gold(player, reward.gold, balance, "quest")
	local items: { { id: string, n: number } } = reward.items or {}
	for _, item in items do
		InventoryService.GiveNew(player, item.id, item.n)
	end
	-- S97: an account cosmetic (already owned: nothing, the quest is handed in all the same)
	if reward.cosmetic then
		CosmeticService.Grant(player, reward.cosmetic)
	end
	-- owner 2026-12-15 (audit R01 powtarzalne): the notices and their chests pay a few Hunter's Marks (the hunting
	-- contracts pay theirs in ContractService.turnIn)
	local marks = reward.marks or 0
	if marks > 0 then
		ContractService.GrantMarks(player, marks)
	end
	Net.Fire(player, "CombatFx", {
		{
			k = "reward",
			exp = reward.exp,
			gold = reward.gold,
			marks = if marks > 0 then marks else nil,
			quest = questId,
		},
	})
end

-- S102: queues the cutscenes a story event triggers (Logic/Cutscenes.triggered) that this character never had: once
-- per character, a scene once queued never comes back.
local function queueScenes(player: Player, questId: string, on: string, index: number?)
	local char = character(player)
	if not char then
		return
	end
	local scenes: { [string]: boolean } = char.quests.scenes or {}
	for _, id in Cutscenes.triggered(questId, on, index) do
		if scenes[id] == nil then
			PlayerStateService.Set(player, { "character", "quests", "scenes", id }, false)
		end
	end
end

-- Q-nagrody: the rolled reward items of the active story quest (nil before it is complete or without reward.choice).
local function mainChoice(char: Types.CharacterData): { Types.ItemInstance }?
	local main: any = char.quests.main
	local choice = if type(main) == "table" then main.choice else nil
	return if type(choice) == "table" and #choice > 0 then choice else nil
end

-- Q-nagrody (nagrody.md proposal 4): rolls the story quest's reward choice once it is complete (class gear, item level
-- = the quest's capped at the character's, Logic/SideQuests.rollChoice) and stores it in the entry; the options.
local function ensureMainChoice(player: Player): { Types.ItemInstance }?
	local char = character(player)
	local main: any = char and char.quests.main
	local quest = if type(main) == "table" then Quests.Main.get(main.id) else nil
	if not char or not quest or not quest.reward.choice then
		return nil
	end
	local rolled = mainChoice(char)
	if rolled then
		return rolled
	end
	if not QuestLogic.isComplete(main.progress or {}, quest.objectives) then
		return nil
	end
	local options = SideQuests.rollChoice(quest :: any, char.class, rng, InventoryService.NewUid, char.level)
	PlayerStateService.Set(player, { "character", "quests", "main", "choice" }, options)
	return options
end

-- Owner 2026-12-29: a kill refused only for its place says where it counts, once per area in this many seconds.
local AREA_HINT = 180
local areaHints: { [Player]: { [string]: number } } = setmetatable({}, { __mode = "k" }) :: any

local function hintArea(player: Player, char: any, data: { [string]: any })
	local open: { any } = {}
	local function add(objectives: { any }, progress: { number }?)
		for index, objective in objectives do
			if ((progress and progress[index]) or 0) < objective.n then
				table.insert(open, objective)
			end
		end
	end
	local quest, entry = SideQuests.mainEntry(char.quests)
	if quest and entry then
		add(quest.objectives, entry.progress)
	end
	for id, side in (char.quests.side and char.quests.side.active) or {} do
		local def = Quests.npcQuest(id)
		if def then
			add(def.objectives, side.progress)
		end
	end
	for _, taken in Contracts.activeList(Contracts.stateOf(char.quests)) do
		add(taken.contract.objectives, taken.entry.progress)
	end
	for _, set in { char.quests.daily, char.quests.weekly } :: { any } do
		for _, item in (type(set) == "table" and set.list) or {} do
			if not item.claimed then
				add({ item.objective }, { item.progress })
			end
		end
	end
	local area = QuestLogic.wrongArea(open, data)
	local def = if area then Areas.areaById(area) else nil
	if not area or not def then
		return
	end
	local told = areaHints[player] or {}
	areaHints[player] = told
	if told[area] and os.clock() - told[area] < AREA_HINT then
		return
	end
	told[area] = os.clock()
	Net.Fire(player, "Toast", "quest.wrongArea", { area = `@{def.nameKey}` }, "info")
end

-- Applies an event to the story quest and the daily contracts.
local function handle(player: Player, kind: string, data: { [string]: any })
	local char = character(player)
	if not char then
		return
	end
	if kind == "talk" and data.classId == nil then
		-- S95: "talk to your class vendor" objectives (QuestLogic.npcFor) need the talker's class
		data = table.clone(data)
		data.classId = char.class
	end
	if kind == "kill" then
		hintArea(player, char, data) -- before the kill is counted: a goal it finishes is still open here
	end
	-- S102: the story on the side-quest machinery (use anchors, deliver, places)
	local quest, storyEntry = SideQuests.mainEntry(char.quests)
	if quest and storyEntry and not QuestLogic.isComplete(storyEntry.progress, quest.objectives) then
		local before = table.clone(storyEntry.progress)
		local changed = SideQuests.advance(storyEntry, quest, kind, data, rng)
		if #changed > 0 then
			PlayerStateService.Set(player, { "character", "quests", "main" }, {
				id = quest.id,
				progress = storyEntry.progress,
				used = storyEntry.used,
				choice = mainChoice(char),
			})
			for _, index in changed do
				local objective = quest.objectives[index]
				if objective.type == "collect" and objective.item then
					Net.Fire(player, "Toast", "quest.collected", {
						item = itemArg(objective.item),
						have = storyEntry.progress[index],
						n = objective.n,
					}, "success")
				end
				if (before[index] or 0) < objective.n and (storyEntry.progress[index] or 0) >= objective.n then
					queueScenes(player, quest.id, "objective", index)
				end
			end
			if QuestLogic.isComplete(storyEntry.progress, quest.objectives) then
				Net.Fire(player, "Toast", "quest.ready", {
					title = `@quest.{quest.id}.title`,
					npc = `@{(Npcs.get(quest.turnIn) :: any).nameKey}`,
				}, "success")
				queueScenes(player, quest.id, "complete")
				ensureMainChoice(player)
			end
		end
	end
	-- powroty: a new day / week first (the clock loop below runs once a minute), then the sets; a done contract pays
	-- at once while the set has room (Daily.PER_DAY / Weekly.PER_WEEK), the rest of the list is locked after that
	ensureDaily(player)
	ensureWeekly(player)
	local daily: any = char.quests.daily
	if not Dailies.locked(daily.list, Quests.Daily.PER_DAY) then
		for index, entry in daily.list do
			if Dailies.locked(daily.list, Quests.Daily.PER_DAY) then
				break -- the third contract just finished: the rest of today's list is locked
			end
			if not entry.claimed and entry.progress < entry.objective.n then
				local add = QuestLogic.amount(entry.objective, kind, data, rng:next())
				if add > 0 then
					local value = math.min(entry.objective.n, entry.progress + add)
					PlayerStateService.Set(
						player,
						{ "character", "quests", "daily", "list", index, "progress" } :: { any },
						value
					)
					if value >= entry.objective.n then
						payDaily(player, index, true)
					end
				end
			end
		end
	end
	-- S98: weekly contracts and the boss contract
	local weekly: any = char.quests.weekly
	if type(weekly) == "table" then
		if not Dailies.locked(weekly.list, Quests.Weekly.PER_WEEK) then
			for index, entry in weekly.list or {} do
				if Dailies.locked(weekly.list, Quests.Weekly.PER_WEEK) then
					break
				end
				if not entry.claimed and entry.progress < entry.objective.n then
					local add = QuestLogic.amount(entry.objective, kind, data, rng:next())
					if add > 0 then
						local value = math.min(entry.objective.n, entry.progress + add)
						PlayerStateService.Set(
							player,
							{ "character", "quests", "weekly", "list", index, "progress" } :: { any },
							value
						)
						if value >= entry.objective.n then
							payWeekly(player, index, true)
						end
					end
				end
			end
		end
		local boss = weekly.boss
		local need = Quests.Weekly.bossContract.n
		if kind == "boss" and boss and not boss.claimed and data.bossId == boss.boss and boss.progress < need then
			local value = boss.progress + 1
			PlayerStateService.Set(player, { "character", "quests", "weekly", "boss", "progress" }, value)
			if value >= need then
				payBoss(player, true)
			end
		end
	end
	-- S27: the same event for every active side quest.
	SideQuestService.Handle(player, kind, data)
	-- S99: the hunting contracts (S134k: kills of their kind on their area for every active one, the auto take on a
	-- level up)
	ContractService.Handle(player, kind, data)
	-- S101b: progress may open or close the companion's objectives
	refreshCompanion(player)
end

function QuestService.Handle(player: Player, kind: string, data: { [string]: any }?)
	handle(player, kind, data or {})
end

-- S104: an NPC hidden from the character (NpcDef.showFrom, Logic/NpcVisibility) cannot be talked to either.
local function seen(player: Player, npcId: string): boolean
	local char = character(player)
	return NpcVisibility.visibleId(npcId, if char then char.quests else nil)
end

local function near(player: Player, npcId: string): boolean
	return Npcs.get(npcId) ~= nil and NpcService.Near(player, npcId) and seen(player, npcId)
end

-- Counts what the character already has when a quest starts (current map, level).
local function catchUp(player: Player)
	local char = character(player)
	if not char then
		return
	end
	-- S102: with the position, so a story place to reach counts on accepting it there
	local map, x, z = SideQuestService.WhereIs(player)
	if map then
		handle(player, "reach", { map = map, x = x, z = z })
	else
		handle(player, "reach", { map = char.location.map })
	end
	handle(player, "level", { level = char.level })
	-- S56: "learn" counts a skill on the bar; the level-3 auto-put happens before "wolves" is accepted
	-- (no daily or side quest has a "learn" objective)
	local onBar = QuestLogic.learnedOnBar(char.hotbar, Skills.startingSkill(char.class))
	if onBar then
		handle(player, "learn", { skillId = onBar })
	end
	-- 2026-12-28: no point left to spend (they went by themselves at the level-up, StatService.AutoAllocate): "spend a
	-- stat point" is done, else the story stood still until the next level
	if char.statPoints <= 0 then
		handle(player, "stats", {})
	end
end

-- Owner 2026-12-09: a talk / deliver objective counts only through the right answer of its talk step
-- (Logic/QuestTalk), never by opening the NPC's window, accepting or handing in.
local function talk(player: Player, npcId: string, questId: string): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	if not near(player, npcId) then
		return false, "npc.error.tooFar"
	end
	local step = QuestTalk.find(char.quests, char.class, npcId, questId)
	if not step then
		return false, "quest.talk.nothing"
	end
	handle(player, "talk", { npc = npcId, quest = step.quest, index = step.index })
	return true, nil
end

local function accept(player: Player, npcId: string): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	if not near(player, npcId) then
		return false, "npc.error.tooFar"
	end
	if char.quests.main then
		return false, "quest.error.active"
	end
	local quest, ready = QuestLogic.nextMain(char.quests.mainDone, char.level)
	if not quest or quest.giver ~= npcId then
		return false, "error.badRequest"
	end
	if not ready then
		return false, "quest.error.level"
	end
	if not canFit(player, quest.start) then
		return false, "quest.error.full"
	end
	PlayerStateService.Set(player, { "character", "quests", "main" }, {
		id = quest.id,
		progress = QuestLogic.emptyProgress(quest.objectives),
		used = {},
	})
	-- S102: the virtual items of deliver objectives come with the quest (shown in the journal)
	for _, objective in quest.objectives do
		if objective.type == "deliver" and objective.item then
			Net.Fire(player, "Toast", "quest.deliverGot", { item = itemArg(objective.item) }, "info")
		end
	end
	-- owner 2026-10-23: items the quest itself needs (gearUp's backpack) come on accept
	local start: { { id: string, n: number } } = quest.start or {}
	for _, item in start do
		InventoryService.GiveNew(player, item.id, item.n)
		Net.Fire(player, "Toast", "quest.say.gift", { item = `#item:{item.id}:0`, n = item.n }, "success")
	end
	queueScenes(player, quest.id, "accept")
	catchUp(player)
	refreshCompanion(player)
	QuestService.MainAccepted:Fire(player, quest.id)
	return true, nil
end

local function turnIn(player: Player, npcId: string, choiceIndex: number?): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	if not near(player, npcId) then
		return false, "npc.error.tooFar"
	end
	local main = char.quests.main
	local quest = main and Quests.Main.get(main.id)
	if not main or not quest or quest.turnIn ~= npcId then
		return false, "error.badRequest"
	end
	if not QuestLogic.isComplete(main.progress, quest.objectives) then
		return false, "quest.error.notDone"
	end
	-- Q-nagrody: the story's gear ladder (reward.choice): one of the rolled items, picked in the conversation
	local chosen: Types.ItemInstance? = nil
	if quest.reward.choice then
		local options = ensureMainChoice(player) or {}
		if #options > 0 then
			if not choiceIndex or choiceIndex < 1 or choiceIndex > #options then
				return false, "quest.side.error.choose"
			end
			chosen = options[choiceIndex]
		end
	end
	local reward = ClassItems.reward(quest.reward, char.class)
	if not canFit(player, reward.items) then
		return false, "inventory.full"
	end
	if chosen then
		local fit: { any } = { chosen }
		for _, item in (reward.items or {}) :: { { id: string, n: number } } do
			table.insert(fit, ItemRoll.makeStack(item.id, item.n, "check"))
		end
		if not InventoryService.CanFit(player, fit) then
			return false, "inventory.full"
		end
	end
	local levelBefore = char.level
	PlayerStateService.Set(player, { "character", "quests", "main" }, nil)
	-- S102: the place in the story is the quest itself (Logic/StoryProgress recounts it on load)
	local index = Quests.Main.indexOf[quest.id]
	PlayerStateService.Set(player, { "character", "quests", "mainDone" }, index)
	PlayerStateService.Set(player, { "character", "quests", "mainLast" }, quest.id)
	-- Q-dziennik: the hand-in's time for the journal's chronicle (old saves have none: shown without a date)
	PlayerStateService.Set(player, { "character", "quests", "chronicle", quest.id }, Clock.now())
	QuestEvents.fire(player, "quest", { kind = "main", index = index }) -- S151: achievements
	-- The first story quests are in the onboarding funnel after the hands-on tutorial (S155: numbers only from
	-- Logic/Tutorial.funnelStep)
	local funnelStep = Tutorial.funnelStep("quest", quest.id)
	if funnelStep then
		Analytics.onboarding(player, funnelStep, quest.id)
	end
	give(player, reward, quest.id)
	if chosen then
		-- owner 2026-10-31: the chosen reward binds on equip (Data/Binding "quest"), Mythic on pickup
		InventoryService.AddItem(player, Binding.apply(chosen, "quest"))
	end
	SeasonService.Add(player, "quest") -- S152: a story quest handed in
	-- S132: class outfits of this quest for the character's class (obtain.quest; owned = nothing)
	CosmeticService.GrantQuestOutfits(player, quest.id, char.class)
	queueScenes(player, quest.id, "turnIn")
	Net.Fire(
		player,
		"QuestCompleted",
		`quest.{quest.id}.title`,
		nil,
		StoryRewards.summary(reward, levelBefore, chosen, true)
	)
	-- Q-nagrody (owner 2026-12-16): the chapter card after the hand-in that ends a chapter (the client shows it once the
	-- scenes of this hand-in have played)
	local card = StoryRewards.card(quest.id, reward, levelBefore, chosen)
	if card then
		Net.Fire(player, "ChapterDone", card)
	end
	log:info("%s completed %s", player.Name, quest.id)
	refreshCompanion(player)
	return true, nil
end

-- S101b: the player's answer on a quest page (story or side). The page's NPC (giver for an offer page, turn-in NPC for
-- the hand-in page) must be near and the page shown now (Logic/Dialogue.canSay); each answer once (Q-dialogi). An
-- `item` answer gives a small consumable of Config.Dialogue.gifts; without the backpack space nothing is saved (the
-- player can answer later, another answer works at once). `hint` and `focus` the client reads from `said`.
local function say(player: Player, questId: string, choiceId: string): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local main = Quests.Main.get(questId)
	local quest: any = main or Quests.npcQuest(questId)
	if not quest then
		return false, "error.badRequest"
	end
	local kind: Dialogue.Kind = if main then "main" else "side"
	local option = Dialogue.option(quest, choiceId)
	if not option then
		return false, "quest.say.unknown"
	end
	local err: string? = "npc.error.tooFar"
	local ok = false
	for _, npcId in { quest.giver, quest.turnIn } do
		if near(player, npcId) then
			local allowed, reason = Dialogue.canSay(char.quests, char.level, kind, quest, choiceId, npcId)
			if allowed then
				ok = true
				break
			end
			err = reason
		end
	end
	if not ok then
		return false, err
	end
	local effect: any = option.effect
	if effect and effect.kind == "item" then
		local id = ClassItems.idFor(effect.id, char.class)
		local items = { { id = id, n = effect.n :: number } }
		if not canFit(player, items) then
			return false, "inventory.full"
		end
		InventoryService.GiveNew(player, id, effect.n)
		Net.Fire(player, "Toast", "quest.say.gift", { item = `#item:{id}:0`, n = effect.n }, "success")
	end
	-- Q-dialogi: the first answer under the quest, later ones under "<questId>/<choiceId>" (Dialogue.saidSlot)
	PlayerStateService.Set(
		player,
		{ "character", "quests", "said", Dialogue.saidSlot(char.quests, questId, choiceId) },
		choiceId
	)
	return true, nil
end

-- S102: the client finished or skipped a queued story cutscene; only a queued one turns into watched.
local function cutsceneDone(player: Player, sceneId: string): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local scenes: { [string]: boolean } = char.quests.scenes or {}
	if scenes[sceneId] ~= false then
		return false, "error.badRequest"
	end
	PlayerStateService.Set(player, { "character", "quests", "scenes", sceneId }, true)
	return true, nil
end

-- S159: the account's Dragon Shards of a chest (MonetizationService.addShards pattern).
local function addShards(player: Player, amount: number, reason: string)
	local total = PlayerStateService.Update(player, { "account", "dragonShards" }, function(n: number)
		return (n or 0) + amount
	end)
	Analytics.shards(player, amount, total, reason)
end

local function dailiesState(player: Player): Dailies.State
	return Dailies.sanitize(PlayerStateService.Get(player, { "account", "dailies" }))
end

-- Powroty: pays daily contract `index` (done, fewer than Daily.PER_DAY paid). `auto` = the moment it got done (a full
-- backpack then only tells the player; the contract waits in the window, DailyClaim pays it anywhere).
payDaily = function(player: Player, index: number, auto: boolean): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local daily: any = char.quests.daily
	local need = Quests.Daily.PER_DAY
	local ok, err = Dailies.canPay(daily, index, need)
	if not ok then
		return false, err
	end
	local entry = daily.list[index]
	-- owner 2026-12-15 (Q-powtarzalne): by the notice's difficulty tier
	local reward = Dailies.payout(Quests.Daily.reward(char.level, entry.template), char.level, noExp(char))
	if not canFit(player, reward.items) then
		if auto then
			Net.Fire(player, "Toast", "quest.set.waitsRoom", { title = `@daily.{entry.template}.title` }, "warning")
		end
		return false, "inventory.full"
	end
	local levelBefore = char.level
	PlayerStateService.Set(player, { "character", "quests", "daily", "list", index, "claimed" } :: { any }, true)
	give(player, reward)
	SeasonService.Add(player, "daily") -- S152 (powroty: 3 contracts and the chest, 4 x 60 a full day as before)
	local paid = Dailies.progress(daily.list, need).claimed
	-- Q-nagrody: paid away from any NPC: the reward banner ("+6% poziomu", gold, items) instead of a plain toast
	Net.Fire(player, "QuestCompleted", "quest.set.paid", {
		title = `@daily.{entry.template}.title`,
		done = paid,
		need = need,
	}, StoryRewards.summary(reward, levelBefore))
	if paid >= need and daily.bonus ~= true then
		Net.Fire(player, "QuestCompleted", "quest.chest.ready")
	end
	return true, nil
end

payWeekly = function(player: Player, index: number, auto: boolean): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local weekly: any = char.quests.weekly
	local need = Quests.Weekly.PER_WEEK
	local ok, err = Dailies.canPay(weekly, index, need)
	if not ok then
		return false, err
	end
	local entry = weekly.list[index]
	local reward = Dailies.payout(Quests.Weekly.reward(char.level, char.class), char.level, noExp(char))
	if not canFit(player, reward.items) then
		if auto then
			Net.Fire(player, "Toast", "quest.set.waitsRoom", { title = `@weekly.{entry.template}.title` }, "warning")
		end
		return false, "inventory.full"
	end
	local levelBefore = char.level
	PlayerStateService.Set(player, { "character", "quests", "weekly", "list", index, "claimed" } :: { any }, true)
	give(player, reward)
	SeasonService.Add(player, "weekly") -- S152
	local paid = Dailies.progress(weekly.list, need).claimed
	Net.Fire(player, "QuestCompleted", "quest.set.paidWeek", {
		title = `@weekly.{entry.template}.title`,
		done = paid,
		need = need,
	}, StoryRewards.summary(reward, levelBefore))
	if paid >= need and weekly.bonus ~= true then
		Net.Fire(player, "QuestCompleted", "quest.chest.readyWeek")
	end
	return true, nil
end

-- The week's boss contract: pays the moment the second win is in (powroty: no walk to the board).
payBoss = function(player: Player, auto: boolean): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local weekly: any = char.quests.weekly
	local boss = if type(weekly) == "table" then weekly.boss else nil
	if not boss or boss.claimed then
		return false, "error.badRequest"
	end
	if boss.progress < Quests.Weekly.bossContract.n then
		return false, "quest.error.notDone"
	end
	local reward = Dailies.payout(Quests.Weekly.bossReward(char.level, char.class), char.level, noExp(char))
	if not canFit(player, reward.items) then
		if auto then
			Net.Fire(player, "Toast", "quest.set.waitsRoom", { title = "@quest.bossContract.title" }, "warning")
		end
		return false, "inventory.full"
	end
	local levelBefore = char.level
	PlayerStateService.Set(player, { "character", "quests", "weekly", "boss", "claimed" }, true)
	give(player, reward)
	SeasonService.Add(player, "weekly") -- S152: the boss contract counts as a weekly contract
	Net.Fire(player, "QuestCompleted", "quest.bossContract.title", nil, StoryRewards.summary(reward, levelBefore))
	return true, nil
end

-- Powroty: counts today on the account's one streak of days (LoginRewardService does it on entering the world; a chest
-- opened after midnight without a new entry counts the new day here, DayStreak.touch is idempotent). Merged with
-- Q-powtarzalne: the series of an old save takes over its streak of full sets (Dailies.series) and the series'
-- milestones fire (Data/Achievements).
local function touchStreak(player: Player, today: number): any
	local account = PlayerStateService.Get(player, { "account" })
	local series = Dailies.series(account, today)
	local new, changed = DayStreak.touch(series, today)
	local adopted = series.last ~= DayStreak.sanitize(account and account.dayStreak).last
	if changed or adopted then
		PlayerStateService.Set(player, { "account", "dayStreak" }, new)
		QuestEvents.fire(player, "streak", { best = new.best })
	end
	return new
end

-- Powroty: the Daily Chest, one click anywhere once Daily.PER_DAY contracts are paid (once per character and day; the
-- flag is written before anything is given). Its tier and EXP follow the streak's day (Dailies.chestDay); shards once
-- per account and day.
local function openDailyChest(player: Player): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	ensureDaily(player)
	local daily: any = char.quests.daily
	if daily.bonus == true then
		return false, "quest.chest.taken"
	end
	if not Dailies.bonusDue(daily, Quests.Daily.PER_DAY) then
		return false, "quest.chest.notReady"
	end
	local today = daily.day
	local day = Dailies.chestDay(touchStreak(player, today), today)
	local reward = Dailies.payout(Quests.Daily.bonus(char.level, day, char.class), char.level, noExp(char), true)
	if not canFit(player, reward.items) then
		return false, "inventory.full"
	end
	PlayerStateService.Set(player, { "character", "quests", "daily", "bonus" }, true)
	local state = dailiesState(player)
	local shards = if Dailies.dayShardsDue(state, today, char.level) then reward.shards or 0 else 0
	if shards > 0 then
		local new = table.clone(state)
		new.shardDay = today
		PlayerStateService.Set(player, { "account", "dailies" }, new)
	end
	give(player, reward)
	if shards > 0 then
		addShards(player, shards, "daily_set")
	end
	SeasonService.Add(player, "daily") -- the fourth 60 of a full day (Data/Seasons POINTS.daily)
	Net.Fire(player, "Toast", "quest.chest.opened", {
		tier = `@quest.chest.tier.{Quests.Daily.tier(day)}`,
		day = day,
		shards = shards,
	}, "success")
	return true, nil
end

-- Powroty: the weekly chest (S159's weekly set bonus), one click anywhere once Weekly.PER_WEEK contracts are paid.
local function openWeeklyChest(player: Player): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	ensureWeekly(player)
	local weekly: any = char.quests.weekly
	if type(weekly) ~= "table" or weekly.bonus == true then
		return false, "quest.chest.taken"
	end
	if not Dailies.bonusDue(weekly, Quests.Weekly.PER_WEEK) then
		return false, "quest.chest.notReady"
	end
	local reward = Dailies.payout(Quests.Weekly.bonus(char.level), char.level, noExp(char), true)
	if not canFit(player, reward.items) then
		return false, "inventory.full"
	end
	PlayerStateService.Set(player, { "character", "quests", "weekly", "bonus" }, true)
	local state = dailiesState(player)
	local shards = if Dailies.weekShardsDue(state, weekly.week, char.level) then reward.shards or 0 else 0
	if shards > 0 then
		local new = table.clone(state)
		new.shardWeek = weekly.week
		PlayerStateService.Set(player, { "account", "dailies" }, new)
	end
	give(player, reward)
	if shards > 0 then
		addShards(player, shards, "weekly_set")
	end
	Net.Fire(player, "Toast", "quest.chest.openedWeek", { shards = shards }, "success")
	return true, nil
end

-- A done contract the backpack had no room for, paid now (anywhere).
local function claim(player: Player, index: number): (boolean, string?)
	ensureDaily(player)
	return payDaily(player, index, false)
end

local function claimWeekly(player: Player, index: number): (boolean, string?)
	ensureWeekly(player)
	return payWeekly(player, index, false)
end

local function claimBossContract(player: Player): (boolean, string?)
	ensureWeekly(player)
	return payBoss(player, false)
end

-- S159: swaps open contract `index` for another template open at the level and not on the list, its progress from
-- zero. Powroty: Daily.REROLLS swaps a day anywhere, Daily.REROLLS_BOARD at any notice board (Data/Npcs.boards).
local function reroll(player: Player, index: number): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	ensureDaily(player)
	local daily: any = char.quests.daily
	local atBoard = NpcService.NearService(player, "quests")
	local limit = if atBoard then Quests.Daily.REROLLS_BOARD else Quests.Daily.REROLLS
	local ok, err = Dailies.canReroll(daily, index, limit, Quests.Daily.PER_DAY)
	if not ok then
		if err == "quest.reroll.used" and not atBoard and (daily.swaps or 0) < Quests.Daily.REROLLS_BOARD then
			return false, "quest.reroll.atBoard"
		end
		return false, err
	end
	local swaps = (daily.swaps or 0) + 1
	local entry = QuestLogic.rerollDaily(
		daily.list,
		index,
		player.UserId,
		char.id,
		daily.day,
		char.level,
		swaps,
		drawContext(char)
	)
	if not entry then
		return false, "quest.reroll.none"
	end
	PlayerStateService.Set(player, { "character", "quests", "daily", "swaps" }, swaps)
	PlayerStateService.Set(player, { "character", "quests", "daily", "list", index } :: { any }, entry)
	return true, nil
end

-- Powroty: one free swap of an open weekly contract a week, anywhere (audit S4: no forced PvP or hand-in).
local function rerollWeekly(player: Player, index: number): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	ensureWeekly(player)
	local weekly: any = char.quests.weekly
	local ok, err = Dailies.canReroll(weekly, index, Quests.Weekly.REROLLS, Quests.Weekly.PER_WEEK)
	if not ok then
		return false, err
	end
	local swaps = (weekly.swaps or 0) + 1
	local entry = QuestLogic.rerollWeekly(
		weekly.list,
		index,
		player.UserId,
		char.id,
		weekly.week,
		char.level,
		swaps,
		drawContext(char)
	)
	if not entry then
		return false, "quest.reroll.none"
	end
	PlayerStateService.Set(player, { "character", "quests", "weekly", "swaps" }, swaps)
	PlayerStateService.Set(player, { "character", "quests", "weekly", "list", index } :: { any }, entry)
	return true, nil
end

-- Admin ------------------------------------------------------------------------------------------

-- /quest set <id>: makes `id` the active story quest (everything before counts as done).
function QuestService.SetMain(player: Player, questId: string): boolean
	local quest = Quests.Main.get(questId)
	local index = Quests.Main.indexOf[questId]
	if not quest or not index or not character(player) then
		return false
	end
	local before = Quests.Main.list[index - 1]
	PlayerStateService.Set(player, { "character", "quests", "mainDone" }, index - 1)
	PlayerStateService.Set(player, { "character", "quests", "mainLast" }, if before then before.id else nil)
	PlayerStateService.Set(player, { "character", "quests", "main" }, {
		id = quest.id,
		progress = QuestLogic.emptyProgress(quest.objectives),
		used = {},
	})
	catchUp(player)
	refreshCompanion(player)
	return true
end

-- /quest complete: fills every objective of the active story quest.
function QuestService.CompleteMain(player: Player): boolean
	local char = character(player)
	local main = char and char.quests.main
	local quest = main and Quests.Main.get(main.id)
	if not quest then
		return false
	end
	-- S102: the anchors of use objectives count as used, and the scenes queue as if the objectives just filled (so
	-- /quest complete shows them)
	local before: { number } = table.clone((main :: any).progress or {})
	local progress = {}
	local used: { string } = table.clone((main :: any).used or {})
	for i, objective in quest.objectives do
		progress[i] = objective.n
		if objective.type == "use" then
			local anchors: { string } = objective.anchors or { objective.anchor :: string }
			for _, anchor in anchors do
				if not table.find(used, anchor) then
					table.insert(used, anchor)
				end
			end
		end
	end
	PlayerStateService.Set(
		player,
		{ "character", "quests", "main" },
		{ id = quest.id, progress = progress, used = used }
	)
	for i, objective in quest.objectives do
		if (before[i] or 0) < objective.n then
			queueScenes(player, quest.id, "objective", i)
		end
	end
	queueScenes(player, quest.id, "complete")
	ensureMainChoice(player)
	refreshCompanion(player)
	return true
end

-- S102 /scene play: queues a scene again (also one already watched); false for an unknown id.
function QuestService.QueueScene(player: Player, sceneId: string): boolean
	if not Cutscenes.isKnown(sceneId) or not character(player) then
		return false
	end
	PlayerStateService.Set(player, { "character", "quests", "scenes", sceneId }, false)
	return true
end

-- S102 /scene reset: forgets every scene of the character (they play again on their next trigger).
function QuestService.ResetScenes(player: Player): boolean
	if not character(player) then
		return false
	end
	PlayerStateService.Set(player, { "character", "quests", "scenes" }, {})
	return true
end

-- /daily reroll: new contracts for today.
function QuestService.RerollDaily(player: Player): boolean
	local char = character(player)
	if not char then
		return false
	end
	local today = Time.dayNumber(Clock.now())
	local rerolls = (char.quests.daily.rerolls or 0) + 1
	local list = QuestLogic.dailyFor(player.UserId, `{char.id}#{rerolls}`, today, char.level, drawContext(char))
	PlayerStateService.Set(
		player,
		{ "character", "quests", "daily" },
		{ day = today, list = list, rerolls = rerolls, swaps = 0, bonus = false }
	)
	return true
end

-- S159 /daily complete: finishes open daily contracts until Daily.PER_DAY are done, paying each (to test the chest).
function QuestService.CompleteDaily(player: Player): boolean
	local char = character(player)
	if not char then
		return false
	end
	ensureDaily(player)
	local daily: any = char.quests.daily
	for index, entry in daily.list do
		if Dailies.locked(daily.list, Quests.Daily.PER_DAY) then
			break
		end
		if not entry.claimed and entry.progress < entry.objective.n then
			PlayerStateService.Set(
				player,
				{ "character", "quests", "daily", "list", index, "progress" } :: { any },
				entry.objective.n
			)
			payDaily(player, index, true)
		end
	end
	return true
end

-- S98 /weekly reroll: new weekly contracts for this week (the boss contract stays).
function QuestService.RerollWeekly(player: Player): boolean
	local char = character(player)
	if not char then
		return false
	end
	ensureWeekly(player)
	local weekly: any = char.quests.weekly
	local week = Time.weekNumber(Clock.now())
	local rerolls = (weekly.rerolls or 0) + 1
	PlayerStateService.Set(player, { "character", "quests", "weekly" }, {
		week = week,
		list = QuestLogic.weeklyFor(player.UserId, `{char.id}#{rerolls}`, week, char.level, drawContext(char)),
		rerolls = rerolls,
		swaps = 0,
		boss = weekly.boss,
		bonus = false,
	})
	return true
end

-- S98 /weekly complete: fills every weekly contract and the boss contract (to test collecting them).
function QuestService.CompleteWeekly(player: Player): boolean
	local char = character(player)
	if not char then
		return false
	end
	ensureWeekly(player)
	local weekly: any = char.quests.weekly
	for index, entry in weekly.list do
		if Dailies.locked(weekly.list, Quests.Weekly.PER_WEEK) then
			break
		end
		if not entry.claimed and entry.progress < entry.objective.n then
			PlayerStateService.Set(
				player,
				{ "character", "quests", "weekly", "list", index, "progress" } :: { any },
				entry.objective.n
			)
			payWeekly(player, index, true)
		end
	end
	if weekly.boss and not weekly.boss.claimed then
		PlayerStateService.Set(
			player,
			{ "character", "quests", "weekly", "boss", "progress" },
			Quests.Weekly.bossContract.n
		)
		payBoss(player, true)
	end
	return true
end

-- Q-fundament (Logic/QuestFocus): the led quest of character.quests.focus. A choice that leaves
-- the default writes nil (old saves stay as they were).
local function saveFocus(player: Player, saved: QuestFocus.Saved)
	PlayerStateService.Set(player, { "character", "quests", "focus" }, QuestFocus.write(saved))
end

-- (key) -> (ok, errKey?): lead the world guide to one active quest ("main" = the story).
local function lead(player: Player, key: string): (boolean, string?)
	local chr = character(player)
	if not chr then
		return false, "error.internal"
	end
	local ok, err, saved = QuestFocus.setLead(QuestFocus.read(chr.quests.focus), key, chr.quests)
	if not ok then
		return false, err
	end
	saveFocus(player, saved)
	return true, nil
end

-- (key, hide) -> (ok, errKey?): takes one active quest off the tracker or puts it back.
local function hide(player: Player, key: string, on: boolean): (boolean, string?)
	local chr = character(player)
	if not chr then
		return false, "error.internal"
	end
	local ok, err, saved = QuestFocus.setHidden(QuestFocus.read(chr.quests.focus), key, on, chr.quests)
	if not ok then
		return false, err
	end
	saveFocus(player, saved)
	return true, nil
end

function QuestService.Init(registry)
	SeasonService = registry.Get("SeasonService")
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	InventoryService = registry.Get("InventoryService")
	LevelService = registry.Get("LevelService")
	StatService = registry.Get("StatService")
	CombatService = registry.Get("CombatService")
	NpcService = registry.Get("NpcService")
	ZoneService = registry.Get("ZoneService")
	SideQuestService = registry.Get("SideQuestService")
	ContractService = registry.Get("ContractService")
	CosmeticService = registry.Get("CosmeticService")
	Registry = registry
end

function QuestService.Start()
	Net.Handle("QuestTalk", talk)
	Net.Handle("QuestAccept", accept)
	Net.Handle("QuestTurnIn", turnIn)
	Net.Handle("DailyClaim", claim)
	Net.Handle("DailyReroll", reroll) -- S159
	Net.Handle("DailyChest", openDailyChest) -- powroty
	Net.Handle("WeeklyChest", openWeeklyChest)
	Net.Handle("WeeklyReroll", rerollWeekly)
	Net.Handle("WeeklyClaim", claimWeekly)
	Net.Handle("BossContractClaim", claimBossContract)
	Net.Handle("QuestSay", say)
	Net.Handle("CutsceneDone", cutsceneDone)
	Net.Handle("QuestLead", lead)
	Net.Handle("QuestHide", hide)

	QuestEvents.Fired:Connect(function(player: Player, kind: string, data: { [string]: any })
		handle(player, kind, data)
	end)
	CombatService.MonsterKilled:Connect(function(info: any, credit: { Player })
		-- Q-typy-zadan: everyone who helped (info.questCredit), not only the top damage dealer's party;
		-- audyt-spolecznosc 2026-12-15: members killed in the fight keep the quest credit too (info.fallen)
		local all: { Player } = table.clone(info.questCredit or credit)
		for _, player in (info.fallen or {}) :: { Player } do
			if not table.find(all, player) then
				table.insert(all, player)
			end
		end
		for _, player in all do
			handle(player, "kill", {
				monsterId = info.monsterId,
				variant = info.variant,
				level = info.level,
				mapId = info.mapId,
				areaId = info.areaId,
				collectMul = 1 + StatService.GetValue(player, "questDrop") / 100, -- QuestLogic.amount
			})
		end
	end)
	LevelService.LeveledUp:Connect(function(player: Player, level: number, gained: number?)
		-- S134k: `gained` lets ContractService take the contracts of every new level (auto)
		handle(player, "level", { level = level, gained = gained })
		ensureWeekly(player) -- S98: the boss contract from the first boss's entry level
		relevelSets(player) -- powroty: unstarted contracts follow the new level
	end)
	ZoneService.ZoneChanged:Connect(function(player: Player, zone: any)
		handle(player, "reach", { map = zone.map })
	end)
	CharacterService.CharacterEntered:Connect(function(player: Player)
		ensureDaily(player)
		ensureWeekly(player)
		catchUp(player)
		ensureMainChoice(player) -- Q-nagrody: a story quest completed before its gear ladder existed
	end)

	-- New UTC day while playing.
	task.spawn(function()
		while true do
			task.wait(60)
			for _, player in Players:GetPlayers() do
				if PlayerStateService.HasState(player) and character(player) then
					ensureDaily(player)
					ensureWeekly(player)
				end
			end
		end
	end)
end

return QuestService
