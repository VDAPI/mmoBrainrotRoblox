--!strict
-- Kronika Czynów (powroty/kronika 2026-12-15, replaces the S151 achievements): counts game events into the counters
-- (Logic/Achievements: a character's own statistics plus the account totals), marks deeds done on the account and gives
-- their reward (a title or an existing cosmetic; never Dragon Shards), then the Glory milestones (every
-- Data/Achievements.GLORY_STEP). The client hears AchievementDone (AchievementController: one toast); a gold or
-- legendary deed earned in play is one line in every chat of the server (SystemMessage "ach.announce").
-- Sources: QuestEvents (every service fires there; nothing calls this service) plus CombatService.MonsterKilled ("kill",
-- with the hideout) and LevelService.LevelChanged ("level"). Feats come from FightLogService.End ("fight": the
-- server's own meter of a finished fight), secrets from deaths and fish.
-- Entering the world applies Achievements.backfill (what the save proves and the account totals over every character;
-- idempotent): everything met meanwhile is granted QUIETLY (no toast, no announcement, no season points) and one
-- summary notice follows ({ backfill = n, glory = g }), never a flood.
-- Hook for the season pass and others: AchievementService.DeedEarned (player, id, rank, glory, quiet) after each deed
-- (`quiet` = the catch-up on entering). SeasonService.Deed(player, 1) listens to it for the deeds earned in play (the
-- one connection in Start; the season source "deed", Data/Seasons.DEED_ACTIVE).
-- Hot path: a kill arrives for every credited player. One pass of Logic per event without a yield, the branch tables
-- cached per character, deeds looked up by counter (Data/Achievements.byCounter), and only the changed leaves written
-- ({ "character", "ach", "c", "kills" }, { "account", "ach", "c", "kills" }), so the state diff of a kill stays a few
-- numbers.
-- S151c: the bestiary (Logic/Bestiary, character.ach.b / bd): kills of monsters (MonsterKilled, no boss helpers) and
-- bosses (the rewarded wins of QuestEvents "boss" / "worldboss"), drops seen (QuestEvents "drop"); a crossed tier sends
-- AchievementDone { bestiary, tier, points }, a complete region counts in bestiaryRegions (deed master_<region>), and
-- the mastered entries give the hook vs_<family> through CombatService.RegisterHookProvider (cached per character).
-- powroty/bestiariusz 2026-12-15 (owner accepted the audit): the bestiary is knowledge, not an achievement reward, so it
-- works while the achievements are paused: every crossed tier sends its notice (tier 1 = "new entry"), the mastered
-- entries give the family hook, a mastered region refreshes the titles (Data/Titles req "bestiary"). The named
-- variants (Elite, Elite II) count apart (character.ach.bv). The records of the statistics book (Logic/Records,
-- character.ach.rec): the kill streak since the last death and today's kills, the strongest blow
-- (CombatService.MonsterDamaged), the quickest won dungeon boss fight (QuestEvents "boss" `seconds`), the deaths by
-- creature (the last monster that hurt the player, ResourceService.Damaged) and the last death.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local AchData = require(Shared.Data.Achievements)
local Achievements = require(Shared.Logic.Achievements)
local BestiaryData = require(Shared.Data.Bestiary)
local Bestiary = require(Shared.Logic.Bestiary)
local Bonuses = require(Shared.Data.Bonuses)
local Bosses = require(Shared.Data.Bosses)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local PetLevels = require(Shared.Data.PetLevels)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Records = require(Shared.Logic.Records)
local Signal = require(ReplicatedStorage.Packages.Signal)
local Types = require(Shared.Types)

local log = Log.new("AchievementService")

type State = Achievements.State
type Entry = Achievements.Entry
type AchDef = AchData.AchDef

local AchievementService = {
	Name = "AchievementService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"TitleService",
		"CosmeticService",
		"LevelService",
		"CombatService",
		"ResourceService",
	},
	-- (player, deedId, rank, glory, quiet): a deed was earned (quiet = the catch-up on entering the world)
	DeedEarned = Signal.new(),
}

local PlayerStateService: any
local CharacterService: any
local TitleService: any
local CosmeticService: any
local LevelService: any
local CombatService: any
local ResourceService: any
local SeasonService: any -- S152: season pass points (registry.Get only, no Deps)

-- Seconds after entering the world before the catch-up notice (the HUD is up by then).
local BACKFILL_DELAY = 4

-- The ranks announced to the whole server when earned in play.
local ANNOUNCED: { [string]: boolean } = { gold = true, legendary = true }

-- The live branches of the player's account and character (the save's own tables), rebuilt when the character changes.
local cache: { [Player]: { character: any, st: State } } = {}

local function stateOf(player: Player): State?
	if not PlayerStateService.HasState(player) then
		return nil
	end
	local character = PlayerStateService.GetCharacter(player)
	if not character then
		return nil
	end
	local cached = cache[player]
	if cached and cached.character == character then
		return cached.st
	end
	local st = Achievements.state(PlayerStateService.Get(player, { "account" }), character)
	cache[player] = { character = character, st = st }
	return st
end

export type Payload = { id: string?, milestone: number?, rank: string?, glory: number?, reward: AchData.Reward }

-- Gives a reward (a title refreshes the shown titles; a cosmetic is granted quietly: the toast names it).
local function giveReward(player: Player, reward: AchData.Reward)
	if reward.title then
		TitleService.Refresh(player)
	end
	if reward.cosmetic then
		CosmeticService.Grant(player, reward.cosmetic, nil, true)
	end
end

-- Marks `def` done on the account and gives its reward. Done is written before anything that could yield, so the same
-- deed never pays twice. Nil when it was done already.
local function grant(player: Player, st: State, def: AchDef, quiet: boolean): Payload?
	if st.acc.done[def.id] ~= nil then
		return nil
	end
	local now = os.time()
	st.acc.done[def.id] = now
	PlayerStateService.Set(player, { "account", "ach", "done", def.id }, now)
	giveReward(player, def.reward)
	log:info("%s: deed %s (%s)", player.Name, def.id, def.rank)
	AchievementService.DeedEarned:Fire(player, def.id, def.rank, def.points, quiet)
	if not quiet and ANNOUNCED[def.rank] then
		local character = PlayerStateService.GetCharacter(player)
		Net.FireAll("SystemMessage", "ach.announce", {
			name = if character then character.name else player.DisplayName,
			deed = `@ach.{def.id}.name`,
			rank = `@ach.rank.{def.rank}`,
		})
	end
	-- owner 2026-12-15 (pets variant A): the free way to a pet that is also sold (Data/PetLevels.FREE); not a
	-- reward.cosmetic (the deed's own reward is a title), so the pet is granted here, quietly
	for petId, deedId in PetLevels.FREE do
		if deedId == def.id then
			CosmeticService.Grant(player, petId, nil, true)
		end
	end
	return { id = def.id, rank = def.rank, glory = def.points, reward = def.reward }
end

-- The Glory milestones reached and not given yet: marked and rewarded.
local function grantMilestones(player: Player, st: State): { Payload }
	local out: { Payload } = {}
	for _, m in Achievements.milestonesDue(st) do
		local now = os.time()
		st.acc.done[m.id] = now
		PlayerStateService.Set(player, { "account", "ach", "done", m.id }, now)
		giveReward(player, m.reward)
		log:info("%s: glory milestone %d", player.Name, m.glory)
		table.insert(out, { milestone = m.glory, reward = m.reward })
	end
	return out
end

-- Applies counter changes and writes the changed leaves; returns the deeds met and not done, in order.
local function applyEntries(player: Player, st: State, entries: { Entry }): { string }
	local newly: { string } = {}
	local seen: { [string]: boolean } = {}
	for _, e in entries do
		local result = Achievements.apply(st, e.counter, e.mode, e.value, e.key, e.only)
		for root, changed in { character = result.chr, account = result.acc } do
			if not changed then
				continue
			end
			local branch = if root == "account" then st.acc else st.chr
			PlayerStateService.Set(player, { root, "ach", "c", e.counter }, branch.c[e.counter])
			if e.mode == "set" and e.key then
				PlayerStateService.Set(player, { root, "ach", "s", e.counter, e.key }, true)
			end
		end
		for _, id in result.newly do
			if not seen[id] then
				seen[id] = true
				table.insert(newly, id)
			end
		end
	end
	return newly
end

-- Grants `ids` (and the milestones they reach); in play each is told to the client.
local function grantAll(player: Player, st: State, ids: { string }, quiet: boolean): { Payload }
	local out: { Payload } = {}
	for _, id in ids do
		local def = AchData.get(id)
		local payload = if def then grant(player, st, def, quiet) else nil
		if payload then
			table.insert(out, payload)
		end
	end
	if #out > 0 then
		for _, payload in grantMilestones(player, st) do
			table.insert(out, payload)
		end
	end
	if not quiet then
		for _, payload in out do
			Net.Fire(player, "AchievementDone", payload)
		end
	end
	return out
end

-- S151c: the bestiary ---------------------------------------------------------------------------------------------------

-- vs_<family> hooks of the mastered entries per character (rebuilt when the character changes or masters an entry).
local familyCache: { [Player]: { character: any, hooks: { [string]: number } } } = {}

local function familyHooks(player: Player): { [string]: number }
	local character = PlayerStateService.GetCharacter(player)
	local cached = familyCache[player]
	if cached and cached.character == character then
		return cached.hooks
	end
	local hooks: { [string]: number } = {}
	local st = if character then stateOf(player) else nil
	if st then
		for family, pct in Bestiary.familyBonus(st.chr) do
			hooks[Bonuses.familyLine("vs_", family)] = pct
		end
	end
	familyCache[player] = { character = character, hooks = hooks }
	return hooks
end

-- Counts `n` kills of bestiary entry `id` (a monster kind or a boss); a crossed tier tells the client, a mastered
-- entry refreshes the family hooks, a region that became complete counts towards its deed.
local function bestiaryKill(player: Player, id: string, n: number?)
	local st = stateOf(player)
	if not st or BestiaryData.get(id) == nil then
		return
	end
	local kill = Bestiary.addKill(st.chr, id, n)
	if not kill then
		return
	end
	PlayerStateService.Set(player, { "character", "ach", "b", id }, kill.kills)
	if kill.to <= kill.from then
		return
	end
	local entry = BestiaryData.get(id) :: BestiaryData.Entry
	for tier = kill.from + 1, kill.to do
		Net.Fire(player, "AchievementDone", { bestiary = id, tier = tier, points = entry.points[tier] })
	end
	if kill.to >= #entry.tiers then
		familyCache[player] = nil
		if Bestiary.regionComplete(st.chr, entry.region) then
			TitleService.Refresh(player)
			local newly = applyEntries(player, st, Achievements.entriesFor("bestiary", { region = entry.region }))
			grantAll(player, st, newly, false)
		end
	end
end

-- Counts a slain named variant of entry `id` (Elite, Elite II).
local function bestiaryVariant(player: Player, id: string, variant: any)
	if variant ~= "elite" and variant ~= "elite2" then
		return
	end
	local st = stateOf(player)
	if not st then
		return
	end
	local n = Bestiary.addVariant(st.chr, id, variant)
	if n then
		PlayerStateService.Set(player, { "character", "ach", "bv", id, variant }, n)
	end
end

-- Records ---------------------------------------------------------------------------------------------------------------

-- The last creature that hurt each player (its bestiary id) and when (os.clock), for "killed most often by".
local lastHurt: { [Player]: { id: string, at: number } } = {}
-- A death counts the creature that hurt the player within this many seconds.
local HURT_WINDOW = 15

local function writeRec(player: Player, rec: Records.Rec, fields: { string })
	for _, field in fields do
		local value = (rec :: any)[field]
		PlayerStateService.Set(
			player,
			{ "character", "ach", "rec", field },
			if type(value) == "table" then table.clone(value) else value
		)
	end
end

local function recOf(player: Player): Records.Rec?
	local st = stateOf(player)
	return if st then Records.of(st.chr) else nil
end

local function recordKill(player: Player, variant: any, monsterId: any)
	local rec = recOf(player)
	if rec then
		writeRec(player, rec, Records.kill(rec, os.time(), variant, monsterId))
	end
end

local function recordDeath(player: Player, source: any)
	local rec = recOf(player)
	local character = PlayerStateService.GetCharacter(player)
	if not rec or not character then
		return
	end
	local by: string? = nil
	local hurt = lastHurt[player]
	if source == "pvp" then
		by = "pvp"
	elseif hurt and os.clock() - hurt.at <= HURT_WINDOW then
		by = hurt.id
	end
	lastHurt[player] = nil
	local map = if type(character.location) == "table" then character.location.map else nil
	writeRec(player, rec, Records.death(rec, if type(map) == "string" then map else "", os.time(), by))
end

local function recordHit(player: Player, dealt: number)
	local rec = recOf(player)
	local character = PlayerStateService.GetCharacter(player)
	if not rec or not character then
		return
	end
	local map = if type(character.location) == "table" then character.location.map else nil
	if Records.hit(rec, dealt, if type(map) == "string" then map else nil) then
		writeRec(player, rec, { "hit", "hitMap" })
	end
end

local function recordBoss(player: Player, bossId: any, seconds: any, party: any)
	if type(bossId) ~= "string" or type(seconds) ~= "number" then
		return
	end
	local rec = recOf(player)
	if rec and Records.bossWin(rec, bossId, seconds, if type(party) == "number" then party else 1) then
		writeRec(player, rec, { "fast", "fastParty" })
	end
end

-- Marks the drops of entry `id` seen (only what it can drop; the leaves that changed are written).
local function bestiaryDrops(player: Player, id: any, ids: any)
	if type(id) ~= "string" or BestiaryData.get(id) == nil then
		return
	end
	local st = stateOf(player)
	if not st then
		return
	end
	for _, itemId in Bestiary.addDrops(st.chr, id, ids) do
		PlayerStateService.Set(player, { "character", "ach", "bd", id, itemId }, true)
	end
end

local function bestiaryEvent(player: Player, kind: string, data: { [string]: any }?)
	local d: { [string]: any } = data or {}
	if kind == "boss" or kind == "worldboss" then
		local id = d.bossId
		if kind == "worldboss" and type(id) ~= "string" then
			local first = Bosses.world[1]
			id = if first then first.id else nil
		end
		if type(id) == "string" then
			bestiaryKill(player, id, 1)
		end
		if kind == "boss" then
			recordBoss(player, id, d.seconds, d.party)
		end
	elseif kind == "death" then
		recordDeath(player, d.source)
	elseif kind == "drop" then
		bestiaryDrops(player, d.monsterId, d.ids)
	end
end

local function handle(player: Player, kind: string, data: { [string]: any }?)
	bestiaryEvent(player, kind, data)
	local entries = Achievements.entriesFor(kind, data)
	if #entries == 0 then
		return
	end
	local st = stateOf(player)
	if not st then
		return
	end
	local newly = applyEntries(player, st, entries)
	if #newly > 0 then
		grantAll(player, st, newly, false)
	end
end

-- The catch-up on entering the world (and /ach backfill): the whole branches are written once, every deed met and
-- not done is granted quietly, then one summary notice (how many deeds, how much Glory).
local function catchUp(player: Player, delay: number?): number
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return 0
	end
	cache[player] = nil
	local account = PlayerStateService.Get(player, { "account" })
	local st = stateOf(player)
	if not st then
		return 0
	end
	local ids = Achievements.applyAll(st, Achievements.backfill(account, character))
	PlayerStateService.Set(player, { "account", "ach" }, st.acc)
	PlayerStateService.Set(player, { "character", "ach" }, st.chr)
	local granted = grantAll(player, st, ids, true)
	-- a milestone of a new step over Glory earned before it existed
	for _, payload in grantMilestones(player, st) do
		table.insert(granted, payload)
	end
	local deeds, glory = 0, 0
	for _, payload in granted do
		if payload.id then
			deeds += 1
			glory += payload.glory or 0
		end
	end
	if #granted == 0 then
		return 0
	end
	local mine = character
	task.delay(delay or BACKFILL_DELAY, function()
		if player.Parent == nil or PlayerStateService.GetCharacter(player) ~= mine then
			return
		end
		Net.Fire(player, "AchievementDone", { backfill = deeds, glory = glory, rewards = #granted })
	end)
	return deeds
end

-- Admin (S23, /ach) -----------------------------------------------------------------------------------------------------

-- Lines "id: value / goal [done]" of every deed of the account (nil without a character).
function AchievementService.List(player: Player): { string }?
	local st = stateOf(player)
	if not st then
		return nil
	end
	local lines: { string } = { `glory: {Achievements.glory(st)}` }
	for _, def in AchData.list do
		local value, goal = Achievements.progress(st, def)
		local mark = if Achievements.isDone(st, def) then " ✓" else ""
		table.insert(lines, `{def.id}: {value}/{goal}{mark}`)
	end
	return lines
end

-- Grants `id` with its reward (and the milestones it reaches). False for an unknown or done one.
function AchievementService.Give(player: Player, id: string): boolean
	local def = AchData.get(id)
	local st = stateOf(player)
	if not def or not st then
		return false
	end
	return #grantAll(player, st, { id }, false) > 0
end

-- Forgets `id` (or "all": every deed, milestone and counter of the account and the character's counters). Rewards
-- already given stay. Returns how many were forgotten (nil without a character or for an unknown id).
function AchievementService.Reset(player: Player, id: string): number?
	local st = stateOf(player)
	if not st then
		return nil
	end
	if id == "all" then
		local n = 0
		for _ in st.acc.done do
			n += 1
		end
		for _, branch in { st.acc, st.chr } do
			table.clear(branch.done)
			table.clear(branch.c)
			table.clear(branch.s)
		end
		-- S151c: the bestiary too (powroty/bestiariusz: its variants and the records)
		st.chr.b = {}
		st.chr.bd = {}
		st.chr.bv = {}
		st.chr.rec = {}
		familyCache[player] = nil
		PlayerStateService.Set(player, { "account", "ach" }, st.acc)
		PlayerStateService.Set(player, { "character", "ach" }, st.chr)
		return n
	end
	if not AchData.get(id) and not AchData.milestone(id) then
		return nil
	end
	if st.acc.done[id] == nil then
		return 0
	end
	st.acc.done[id] = nil
	PlayerStateService.Set(player, { "account", "ach", "done", id }, nil)
	return 1
end

-- Sets a counter on the character and the account total (a set counter: 0 empties it) and grants what it reaches.
-- False for an unknown counter.
function AchievementService.SetCounter(player: Player, counter: string, value: number): boolean
	local def = AchData.COUNTERS[counter]
	local st = stateOf(player)
	if not def or not st then
		return false
	end
	local roots: { string } = if def.scope == "account" then { "account" } else { "character", "account" }
	for _, root in roots do
		local branch = if root == "account" then st.acc else st.chr
		if def.mode == "set" then
			if value > 0 then
				return false
			end
			branch.s[counter] = {}
			branch.c[counter] = 0
			PlayerStateService.Set(player, { root, "ach", "s", counter }, {})
		else
			branch.c[counter] = math.max(0, math.floor(value))
		end
		PlayerStateService.Set(player, { root, "ach", "c", counter }, branch.c[counter])
	end
	grantAll(player, st, Achievements.pending(st, counter), false)
	return true
end

-- S151c: adds `n` bestiary kills of entry `id` (tiers, toasts and a complete region follow). The kills now, nil for an
-- unknown entry or a bad count.
function AchievementService.AddBestiaryKills(player: Player, id: string, n: number): number?
	local st = stateOf(player)
	if not st or BestiaryData.get(id) == nil or n < 1 then
		return nil
	end
	bestiaryKill(player, id, math.floor(n))
	return Bestiary.kills(st.chr, id)
end

-- Runs the catch-up now (its notice at once). Returns how many deeds it granted.
function AchievementService.Backfill(player: Player): number
	return catchUp(player, 0)
end

function AchievementService.Init(registry)
	SeasonService = registry.Get("SeasonService")
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	TitleService = registry.Get("TitleService")
	CosmeticService = registry.Get("CosmeticService")
	LevelService = registry.Get("LevelService")
	CombatService = registry.Get("CombatService")
	ResourceService = registry.Get("ResourceService")
end

function AchievementService.Start()
	-- S152 / powroty 2026-12-15: the season pass counts each deed earned in play (never the quiet catch-up) through its
	-- one hook SeasonService.Deed (source "deed", Data/Seasons.DEED_ACTIVE); nothing else here adds season points
	AchievementService.DeedEarned:Connect(function(player: Player, _id: string, _rank: string, _glory: number, quiet)
		if not quiet then
			SeasonService.Deed(player, 1)
		end
	end)
	QuestEvents.Fired:Connect(function(player: Player, kind: string, data: { [string]: any })
		handle(player, kind, data)
	end)
	CombatService.MonsterKilled:Connect(function(info: any, credit: { Player })
		local data = { variant = info.variant, lair = info.lair }
		-- S151c: monsters only (bosses count their rewarded wins; boss helpers never)
		local entry = if type(info.monsterId) == "string" then BestiaryData.get(info.monsterId) else nil
		local bestiary = entry ~= nil and not entry.boss and not info.boss and not info.noLoot
		for _, player in credit do
			handle(player, "kill", data)
			if bestiary then
				bestiaryKill(player, info.monsterId, 1)
				bestiaryVariant(player, info.monsterId, info.variant)
			end
			if not info.noLoot then
				recordKill(player, info.variant, info.monsterId)
			end
		end
	end)
	-- powroty/bestiariusz: the records (the strongest blow, who hurt the player last)
	CombatService.MonsterDamaged:Connect(function(_monster: any, player: Player, dealt: number)
		if type(dealt) == "number" and typeof(player) == "Instance" then
			recordHit(player, dealt)
		end
	end)
	ResourceService.Damaged:Connect(function(player: Player, _dealt: number, source: string, attacker: any)
		if source ~= "monster" or type(attacker) ~= "table" then
			return
		end
		local def = attacker.def
		local id = if type(def) == "table" then def.id else nil
		if type(id) == "string" and BestiaryData.get(id) then
			lastHurt[player] = { id = id, at = os.clock() }
		end
	end)
	-- S151c: the bestiary's family bonus (vs_<family>, like an item line)
	CombatService.RegisterHookProvider(function(player: Player, id: string): number
		if string.sub(id, 1, 3) ~= "vs_" then
			return 0
		end
		return familyHooks(player)[id] or 0
	end)
	LevelService.LevelChanged:Connect(function(player: Player, level: number)
		handle(player, "level", { level = level })
	end)
	CharacterService.CharacterEntered:Connect(function(player: Player)
		catchUp(player)
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		cache[player] = nil
		familyCache[player] = nil
		lastHurt[player] = nil
	end)
end

return AchievementService
