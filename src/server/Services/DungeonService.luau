--!strict
-- Boss dungeons (DESIGN §16). One group at a time per dungeon on a server. The leader (or a solo player)
-- enters at the gate in the cave; party members within 20 studs come along if they meet the level
-- (boss − 5) and have kills left today (S30: Config.Boss.dailyRuns per boss; others are told why they stay).
-- After a 5 s countdown the boss appears (Entities/Boss). The run fails at its time limit (Logic/DungeonRules) or when
-- nobody is left fighting: everyone is sent out and the boss resets. On a kill: EXP and gold from the party pool (S134b,
-- Logic/PartyLoot); every winner gets one item
-- in an own bag nobody else sees (FIX 2026-10-09, Loot.rollBossItem: Mythic 1 %, Legendary 6 %, +1 % each per kill
-- of this boss today, else Unique / Heroic) with materials and a chance of a legendary blessing; one daily run used
-- for everyone present, a server announcement; the dungeon is released 60 s later or when everybody has left
-- through the exit portal.
-- Audit lochy-R01 (owner 2026-12-15): the item and the rest stand in a closed chest in the arena's middle (opened by
-- holding E; LootService.SpawnChest), the character's pity counters (character.bossPity, no reset at midnight) make a
-- Legendary / Mythic certain after a run of bad luck (Loot.bossChances), and a chest still closed when the dungeon is
-- released goes by mail (LootService.MailChests).
-- S60: Fortune of the winners (Logic/Luck.boss: Legendary multiplier, Unique -> Heroic, a second item), the class
-- variety bonus on the boss EXP and a fight summary (damage share, healing, shields) on every winner's reward card.
-- Fighters see the state branch `boss` = { id, nameKey, hp, maxHp, phase, endsAt, enrageAt?, furyAt?, enraged, shielded,
-- staggered, channel? } (S134: `channel` = { id, endsAt, need, done } while the boss channels a spell to break).
-- HUD R02 hud.cel (P4, P3): also `furyPulses` and `nextFury` (server time of the next fury pulse; the first one while
-- none came yet) and `shieldAdds` (the living helpers that shield the boss), so the boss bar shows the clock to the
-- enrage, the fury after it and how many helpers still hold the shield.
-- S134f: a leader with a member able to come along asks "Ready?" first (Logic/ReadyCheck, state branch `readyCheck`,
-- remote DungeonReady, 3-2-1, then the gate checks again); the fight summary comes from FightLogService (the S60 healing /
-- shield / intercept books moved there) with the time, deaths, dodged blows and the party's loot on the reward card.
-- Audit lochy-R01 (owner 2026-12-15, Logic/DungeonRules): a member who falls may come back at the arena's entry
-- (Config.Boss.returns per party and entry, DeathService asks TakeReturn); the run's limit ends at the fury's wall (~10
-- min); after a win the state branch `dungeonExit` counts down to the release ("Leave now": LeaveDungeon); a taken gate
-- keeps a queue of leaders ("Notify me": DungeonQueue), a free dungeon waits Config.Boss.queueHold s for the first one.

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)

local Binding = require(Shared.Logic.Binding)
local Blessings = require(Shared.Data.Blessings)
local Boss = require(script.Parent.Parent.Entities.Boss)
local BossFeats = require(Shared.Logic.BossFeats)
local BossScaling = require(Shared.Logic.BossScaling)
local Bosses = require(Shared.Data.Bosses)
local Clock = require(Shared.Util.Clock)
local DungeonRules = require(Shared.Logic.DungeonRules)
local Exp = require(Shared.Logic.Exp)
local FightStats = require(Shared.Logic.FightStats)
local ItemRoll = require(Shared.Logic.ItemRoll)
local LevelLock = require(Shared.Logic.LevelLock)
local Log = require(Shared.Util.Log)
local Config = require(Shared.Config)
local Loot = require(Shared.Logic.Loot)
local Luck = require(Shared.Logic.Luck)
local PartyBonus = require(Shared.Logic.PartyBonus)
local LootTables = require(Shared.Data.LootTables)
local Maps = require(Shared.Data.Maps)
local MonsterStats = require(Shared.Logic.MonsterStats)
local Net = require(Shared.Net)
local Portals = require(Shared.Data.Portals)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local PartyLoot = require(Shared.Logic.PartyLoot)
local Rarities = require(Shared.Data.Rarities)
local ReadyCheck = require(Shared.Logic.ReadyCheck)
local Rng = require(Shared.Logic.Rng)
local Types = require(Shared.Types)
local TestMode = require(script.Parent.Parent.TestMode)
local UseGuards = require(script.Parent.Parent.UseGuards)

local log = Log.new("DungeonService")

local DungeonService = {
	Name = "DungeonService",
	Deps = {
		"PlayerStateService",
		"PartyService",
		"TravelService",
		"WorldService",
		"MonsterService",
		"CombatService",
		"ResourceService",
		"LevelService",
		"LootService",
		"AnnounceService",
		"StatService",
		"MountService", -- S97: the boss mount roll (MountService never depends on this service)
		"CosmeticService", -- S132: class outfits of a boss win (CosmeticService never depends on this service)
		"FightLogService", -- S134f: the after-fight meter (the S60 summary moved there)
	},
}

-- W28 (owner: "E" at the boss gate refused at the wrong distance): the range is measured from the gate's door, the
-- part the "E" prompt hangs on (Data/Portals.PROMPT_RANGE), not from the landing point in front of it; the ready
-- check's leader and the path / build changes at the gate (NearAnyEntrance) keep a wider ring round the same door.
local GATE_NEAR_RANGE = 52
local STATE_INTERVAL = 0.25

type Run = {
	region: string,
	def: Bosses.BossDef,
	mapId: string,
	leader: Player,
	leaderName: string,
	members: { Player },
	startedAt: number, -- os.clock()
	endsAt: number, -- server time (Workspace:GetServerTimeNow) shown to clients
	deadline: number, -- os.clock()
	boss: Boss.Boss?,
	cleared: boolean,
	releaseAt: number?,
	lastState: number,
	warned: { [number]: boolean }, -- time-left warnings already sent (minutes)
	fightId: number?, -- S134f: the FightLogService fight while the boss is up (healing, shields, intercepts: S60 / S61)
	-- S157 (Logic/LevelLock): the highest level that may fight the boss and its helpers (nil: /boss spawn, no cap)
	cap: number?,
	-- HUD R02 hud.cel: server time minus os.clock() at the run's start, so the times the fight state shows from the
	-- boss's os.clock() moments stay the same number every publish (no resend for a jitter of the clocks)
	offset: number,
	-- audit lochy-R01 P1: comebacks left to the party in this entry (Config.Boss.returns); a fallen member respawns at the
	-- arena's entry instead of the cave while any are left and the run is neither won nor lost
	returns: number,
	failed: boolean,
	key: string, -- audit lochy-R01 (P3): the run's id on its winners' chests (LootService.MailChests on release)
	-- audit lochy 2026-12-15: the mastery feats of the won fight (Logic/BossFeats), set at the kill
	feats: { string }?,
}

local PlayerStateService: any
local PartyService: any
local TravelService: any
local WorldService: any
local MonsterService: any
local CombatService: any
local ResourceService: any
local LevelService: any
local LootService: any
local AnnounceService: any
local StatService: any
local MountService: any
local CosmeticService: any
local FightLogService: any
local Registry: any
local PathService: any
local SeasonService: any -- S152: season pass points (registry.Get only, no Deps)

-- Lazy: PathService depends on this service (NearAnyEntrance), so a Deps entry here would be a cycle. Never call
-- during Init.
local function pathService(): any
	PathService = PathService or Registry.Get("PathService")
	return PathService
end

local rng = Rng.new()
local runs: { [string]: Run } = {}
-- audit lochy-R01 P5: the gate queue of each region (Logic/DungeonRules; leaders' UserIds)
local queues: { [string]: DungeonRules.Queue } = {}

-- S134f: a ready check at a dungeon gate (one per dungeon; the dungeon counts as busy meanwhile).
type Pending = {
	check: ReadyCheck.Check,
	leader: Player,
	entering: { Player },
	def: Bosses.BossDef,
	counted: number, -- the last 3-2-1 number announced
}
local checks: { [string]: Pending } = {}

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

local function nameOf(player: Player): string
	local char = character(player)
	return if char then char.name else player.DisplayName
end

local function caveOf(region: string): Maps.MapDef?
	for _, map in Maps.byId do
		if map.dungeonRegion == region and map.dungeonEntrance then
			return map
		end
	end
	return nil
end

local function entranceCFrame(region: string): CFrame?
	local cave = caveOf(region)
	local e = cave and cave.dungeonEntrance
	if not cave or not e then
		return nil
	end
	return WorldService.GroundCFrame(cave.id, e.x - 22, e.z)
end

local function onMap(player: Player, mapId: string): boolean
	local char = character(player)
	return player.Parent ~= nil and char ~= nil and char.location.map == mapId
end

-- Members on the dungeon map and alive.
local function fighters(run: Run): { Player }
	local list = {}
	for _, member in run.members do
		if onMap(member, run.mapId) and not ResourceService.IsDead(member) then
			table.insert(list, member)
		end
	end
	return list
end

local function present(run: Run): { Player }
	local list = {}
	for _, member in run.members do
		if onMap(member, run.mapId) then
			table.insert(list, member)
		end
	end
	return list
end

local function announce(run: Run, key: string, args: { [string]: any }?)
	for _, member in present(run) do
		Net.Fire(member, "BossAnnounce", key, args)
	end
end

-- S134: a big message to some of the players present (a boss mark).
local function announceTo(run: Run, players: { Player }, key: string, args: { [string]: any }?)
	local here = present(run)
	for _, player in players do
		if table.find(here, player) then
			Net.Fire(player, "BossAnnounce", key, args)
		end
	end
end

local function clearState(player: Player)
	if PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "boss" }, nil)
	end
end

-- audit lochy-R01 P2: the exit countdown after a win (state `dungeonExit` = { at = server time everyone is sent out })
local function clearExit(player: Player)
	if player.Parent ~= nil and PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "dungeonExit" }, nil)
	end
end

local function sendOut(run: Run, player: Player)
	clearState(player)
	clearExit(player)
	local cave = caveOf(run.region)
	local at = entranceCFrame(run.region)
	if cave and onMap(player, run.mapId) then
		task.spawn(TravelService.TeleportToMap, player, cave.id, at)
	end
end

local function finish(run: Run)
	if run.fightId then
		FightLogService.Drop(run.fightId) -- S134f: ended without a win or a fail (admin reset)
		run.fightId = nil
	end
	if run.boss then
		run.boss:Destroy()
		run.boss = nil
	end
	for _, member in run.members do
		sendOut(run, member)
	end
	runs[run.region] = nil
	-- audit lochy-R01 (P3): a chest nobody opened before the release goes by mail
	LootService.MailChests(run.key)
end

-- A failed run (timeout or wipe) uses one of today's attempts of everyone who entered, without a kill (no bonus to
-- the Legendary / Mythic chances).
local function useAttempt(run: Run)
	if TestMode.active() then
		return
	end
	local now = Clock.now()
	for _, member in run.members do
		local char = member.Parent and character(member)
		if char then
			PlayerStateService.Set(
				member,
				{ "character", "bossRuns", run.def.id },
				BossScaling.addRun(char.bossRuns, run.def.id, now, false)
			)
		end
	end
end

local function fail(run: Run, key: string)
	log:info("%s dungeon failed (%s)", run.region, key)
	if run.fightId then
		FightLogService.End(run.fightId, "fail") -- S134f
		run.fightId = nil
	end
	run.failed = true
	useAttempt(run)
	announce(run, key, { boss = `@{run.def.nameKey}` })
	task.delay(2.5, function()
		if runs[run.region] == run then
			finish(run)
		end
	end)
	run.deadline = math.huge
	if run.boss then
		run.boss:Destroy()
		run.boss = nil
	end
end

-- Fortune of `players` (Logic/Luck.boss): the best priest counts for everyone, also solo.
local function bossLuckOf(players: { Player }): Luck.BossLuck
	local members: { Luck.Member } = {}
	for _, player in players do
		table.insert(members, { name = nameOf(player), luck = pathService().GetLuck(player) })
	end
	return Luck.boss(members)
end

-- S134f: the active flag of the party pool (S134b) and the card summary come from the fight meter (FightLogService:
-- damage on the boss and its summons, healing, shields, intercepted blows of this attempt; S60 moved there).
local function activeIn(run: Run, player: Player): boolean
	local stat = if run.fightId then FightLogService.Stat(run.fightId, player) else nil
	return stat ~= nil and (stat.dmg > 0 or stat.heal > 0 or stat.shield > 0 or stat.intercept > 0)
end

-- lochy-R01 (Data/Bosses.feats): the feats of a won fight for `player` ("<boss>_<feat>"), from the fight log.
local function featsOf(run: Run, player: Player, winners: number): { string }
	local feats = run.def.feats
	local snap = if feats and run.fightId then FightLogService.Snapshot(run.fightId, player) else nil
	if not feats or not snap then
		return {}
	end
	local out = {}
	if feats.fast and snap.time <= feats.fast then
		table.insert(out, `{run.def.id}_fast`)
	end
	if feats.flawless and winners >= feats.flawless and snap.deaths == 0 then
		table.insert(out, `{run.def.id}_flawless`)
	end
	return out
end

local function reward(run: Run): { [Player]: { any } }
	local drops: { [Player]: { any } } = {}
	local winners = present(run)
	local n = #winners
	if n == 0 or TestMode.active() then
		return drops
	end
	local def = run.def
	local now = Clock.now()
	local bossTable = LootTables.bosses[def.id]
	-- S60: Fortune once per kill, the same for every winner; the class variety bonus before the split.
	local bossLuck = bossLuckOf(winners)
	local luckFrom = if bossLuck.legendaryMul > 1 then bossLuck.from else nil
	local classes: { string } = {}
	for _, player in winners do
		local char = character(player)
		table.insert(classes, if char then char.class :: string else "")
	end
	-- S134b: the party pool (Logic/PartyLoot) as for monsters; active = damage on the boss, healing, shields or
	-- intercepted blows in this attempt (the fight meter), carried = more than partyCarryGap levels below the boss.
	local pool: { PartyLoot.Member } = {}
	for _, player in winners do
		local char = character(player)
		table.insert(pool, { level = if char then char.level else 0, active = activeIn(run, player) })
	end
	local expShares =
		PartyLoot.expShares(Exp.monsterExp(def.level, "boss") * PartyBonus.expMul(classes), pool, def.level)
	local shares = PartyLoot.goldShares(MonsterStats.gold(def.level, "boss", rng:next()), pool, def.level, rng)
	-- FIX 2026-10-09: every winner gets exactly one item (and the materials) in an own bag only they see and can
	-- pick up; the Legendary / Mythic chances grow with the character's kills of this boss today.
	local blessingChance = Bosses.LEGENDARY_BLESSING_CHANCE / n
	-- Audit lochy-R01 (P1): the winners' chests stand in a ring in the middle of the arena (one in the centre solo)
	local centre = WorldService.GroundCFrame(run.mapId, 0, -10).Position
	local goal = Loot.pityGoal(def.id)
	-- S134f: the cards go out after every bag is rolled (each card lists the party's loot)
	local cards: { { player: Player, card: { [string]: any } } } = {}
	for i, player in winners do
		local char = character(player)
		if char then
			local killsToday = BossScaling.killsToday(char.bossRuns, def.id, now)
			-- audit lochy-R01 (P2): the pity counters of this boss (no reset at midnight)
			local pity = Loot.pityOf(char.bossPity, def.id)
			local runsToday = BossScaling.runsToday(char.bossRuns, def.id, now)
			PlayerStateService.Set(
				player,
				{ "character", "bossRuns", def.id },
				BossScaling.addRun(char.bossRuns, def.id, now, true)
			)
			-- S134c: below the old entry level (boss level - 5) the winner gets the share of its level a winner there
			-- would (Exp.bossExpFor); the helpers of the shield waves are ordinary kills (CombatService)
			local exp = math.floor(Exp.bossExpFor(char.level, def.level, expShares[i]) + 0.5)
			LevelService.GiveExp(player, exp, "boss")
			-- S151: `party` = the winners present (achievements: a won fight in a full party)
			-- audit lochy 2026-12-15: `feats` = the mastery feats of the fight (Logic/BossFeats, achievements); lochy-R01:
			-- + the player's own feats (Data/Bosses.feats); powroty/bestiariusz: `seconds` = the quickest fight record
			local feats = table.clone(run.feats or {})
			for _, feat in featsOf(run, player, n) do
				table.insert(feats, feat)
			end
			QuestEvents.fire(
				player,
				"boss",
				{ bossId = def.id, party = n, feats = feats, seconds = os.clock() - run.startedAt }
			)
			SeasonService.Add(player, "boss") -- S152: a won boss fight (Config.Boss.dailyRuns applies)
			local gold = math.floor(shares[i] * (1 + StatService.GetValue(player, "goldBonus") / 100) + 0.5)
			local balance = PlayerStateService.Update(player, { "character", "gold" }, function(current: number)
				return current + gold
			end)
			Analytics.gold(player, gold, balance, "boss")
			Analytics.progression(player, "Bosses", def.level, def.id)
			local gotLeg, gotMyth, upgraded, gotExtra = false, false, false, false
			if bossTable then
				local items = {}
				-- S134c: the boss item is always at the boss level, also for a lower winner (no clamp to the
				-- character's level; an item above it waits in the backpack like any loot)
				local drop = Loot.rollBossItem(bossTable, killsToday, char.class :: string, rng, bossLuck, pity)
				local extraDrop = Loot.rollBossExtra(bossTable, char.class :: string, rng, bossLuck)
				if drop then
					gotLeg, gotMyth = drop.rarity == Rarities.LEGENDARY, drop.rarity == Rarities.MYTHIC
					upgraded = drop.upgraded == true
				end
				gotExtra = extraDrop ~= nil
				pity = Loot.nextPity(pity, if drop then drop.rarity else nil)
				PlayerStateService.Set(player, { "character", "bossPity", def.id }, pity)
				for _, rolled in { drop, extraDrop } :: { Loot.ItemDrop? } do
					if rolled then
						local item = ItemRoll.rollItem(
							rolled.defId,
							rolled.ilvl,
							rolled.rarity,
							rng,
							HttpService:GenerateGUID(false),
							char.class :: string,
							{ family = def.family :: string? } -- S67: family lines take the boss's family
						)
						-- owner 2026-10-31: the personal roll binds on equip, a Mythic on pickup (Logic/Binding)
						table.insert(items, Binding.apply(item, "boss"))
					end
				end
				local extra = Loot.rollBossLoot(def.id, n, rng)
				for _, stack in LootService.InstancesFrom(extra) do
					table.insert(items, stack)
				end
				if rng:chance(blessingChance) then
					local line = Blessings.lines[rng:int(1, #Blessings.lines)]
					table.insert(items, ItemRoll.makeStack(`blessing_{line}_5`, 1, HttpService:GenerateGUID(false)))
				end
				if #items > 0 then
					-- audit lochy-R01 (P1): a closed chest in the arena's middle, not a bag at the boss's feet
					local at = centre
					if n > 1 then
						local angle = (i - 1) / n * math.pi * 2
						at = centre + Vector3.new(math.cos(angle) * 5, 0, math.sin(angle) * 5)
					end
					LootService.SpawnChest(player, at, items, def.id, luckFrom, run.key)
				end
				-- S134f: what the bag holds, for the "Party loot" lines of the cards and the fight summary
				local listed = {}
				for _, item in items do
					table.insert(listed, { id = item.id, r = item.rarity, up = item.up, n = item.n })
				end
				drops[player] = listed
				-- S151c: the bestiary's drops seen (Logic/Bestiary keeps only the boss's own named items and materials)
				local ids = {}
				for _, item in listed do
					table.insert(ids, item.id)
				end
				QuestEvents.fire(player, "drop", { monsterId = def.id, ids = ids })
				if gotLeg or gotMyth then
					Analytics.custom(player, if gotMyth then "BossMythic" else "BossLegendary", def.level)
				end
			end
			-- S97: the personal mount / mount skin roll, after every item roll above (their order is unchanged).
			local mountDrop = MountService.RollBossDrop(player, def.id, rng)
			if mountDrop.mount then
				Analytics.custom(player, "BossMount", def.level)
			end
			-- S132: the class outfit of this boss for every winner of that class (obtain.bossWin; no roll, rng unused)
			CosmeticService.GrantBossWin(player, def.id, char.class :: string)
			-- The chances of the next kill today.
			local chances = Loot.bossChances(def.id, killsToday + 1, bossLuck, pity)
			table.insert(cards, {
				player = player,
				card = {
					k = "reward",
					exp = exp,
					gold = gold,
					boss = def.id,
					-- audit lochy-R01 (P1): the card no longer tells the item; the chest does when opened
					chest = bossTable ~= nil,
					gotLeg = false,
					gotMyth = false,
					pity = pity.leg, -- P2: kills without a Legendary ("Bad luck 7/15")
					pityAt = goal.leg,
					leg = chances.legendary,
					myth = chances.mythic,
					runs = runsToday + 1,
					dailyRuns = Config.Boss.dailyRuns,
					luckMul = bossLuck.legendaryMul,
					luckFrom = bossLuck.from,
					upgraded = upgraded,
					extra = gotExtra,
					mount = mountDrop.mount,
					mountSkin = mountDrop.skin,
				},
			})
		end
	end
	-- S134f: the fight summary of each winner's party (rows with the new columns, time, deaths, dodged blows) and the
	-- party's loot (own items, the others' from Legendary up)
	for _, entry in cards do
		local player = entry.player
		local card = entry.card
		local snap = if run.fightId then FightLogService.Snapshot(run.fightId, player) else nil
		if snap then
			card.sum = snap.rows
			card.fs = { time = snap.time, deaths = snap.deaths, dodged = snap.dodged, aimed = snap.aimed }
		end
		local others = {}
		for _, other in winners do
			if other ~= player and drops[other] then
				table.insert(others, { n = nameOf(other), items = drops[other] })
			end
		end
		-- audit lochy-R01 (P1): own items stay in the closed chest (the card does not tell them)
		card.drop = FightStats.dropView(nil, others, Rarities.LEGENDARY)
		Net.Fire(player, "CombatFx", { card })
	end
	AnnounceService.Server("announce.boss", { name = run.leaderName, boss = `@{def.nameKey}` })
	return drops
end

local function win(run: Run)
	local boss = run.boss
	run.cleared = true
	run.releaseAt = os.clock() + Bosses.RELEASE_AFTER
	if boss then
		run.feats = BossFeats.of(run.def.id, boss:FeatStats()) -- audit lochy 2026-12-15
		boss:EndScript() -- audit lochy 2026-12-15: the lava and the runes go with the kill
		boss:ClearMechanics() -- S134: no mark left on a character (Boss.Step does not run after the kill)
		for _, summon in boss:Summons() do
			if summon:IsAlive() then
				MonsterService.Despawn(summon)
			end
		end
	end
	run.boss = nil
	announce(run, "dungeon.victory", { boss = `@{run.def.nameKey}` })
	local exitAt = Workspace:GetServerTimeNow() + Bosses.RELEASE_AFTER
	for _, member in present(run) do
		clearState(member)
		PlayerStateService.Set(member, { "dungeonExit" }, { at = exitAt })
	end
	local drops = reward(run)
	-- S134f: the after-fight summary of every party member (the reward card already has it; the fight log keeps it)
	if run.fightId then
		FightLogService.End(run.fightId, "win", { drops = drops })
		run.fightId = nil
	end
	log:info("%s cleared by %s's group (%d)", run.def.id, run.leaderName, #run.members)
end

-- HUD R02 hud.cel: an os.clock() moment of the fight as server time, rounded to a tenth of a second.
local function serverAt(run: Run, clock: number): number
	return math.floor((clock + run.offset) * 10 + 0.5) / 10
end

local function publish(run: Run)
	local boss = run.boss
	if not boss then
		return
	end
	local monster = boss.monster
	local value = {
		id = run.def.id,
		nameKey = run.def.nameKey,
		hp = math.max(0, math.floor(monster.hp)),
		maxHp = monster.stats.maxHp,
		phase = boss.phase,
		endsAt = run.endsAt,
		-- audit lochy R01 (P6): when the enrage and the fury come (server time, whole seconds: the bar counts down to
		-- them instead of the 15 min limit)
		enrageAt = nil :: number?,
		furyAt = nil :: number?,
		enraged = boss.enraged,
		shielded = monster.invulnerable == true,
		staggered = boss:IsStaggered(), -- S134
		channel = nil :: any,
		-- HUD R02 hud.cel (P4): the fury pulses (server time in whole tenths, the same number every publish)
		furyPulses = boss.furyPulses,
		nextFury = nil :: number?,
		shieldAdds = 0,
		returns = run.returns, -- audit lochy-R01 P1: the party's comebacks left
		maxReturns = Config.Boss.returns,
		falter = nil :: number?, -- lochy-R01: the finale's falter end (server time)
		spoke = boss.spoke or nil,
	}
	local furyStart = BossScaling.furyStart(run.def)
	if furyStart then
		value.nextFury = serverAt(run, if boss.furyPulses > 0 then boss.nextFury else boss.startedAt + furyStart)
	end
	-- HUD R02 hud.cel (P3): the helpers that still hold the boss's shield
	for _, summon in boss.shielded do
		if summon:IsAlive() then
			value.shieldAdds += 1
		end
	end
	local falter = boss:FalterEnds()
	if falter then
		value.falter = Workspace:GetServerTimeNow() + math.max(0, falter - os.clock())
	end
	if not run.def.world then
		local at = Workspace:GetServerTimeNow() - (os.clock() - boss.startedAt)
		value.enrageAt = math.floor(at + run.def.enrageAfter + 0.5)
		value.furyAt = if furyStart then math.floor(at + furyStart + 0.5) else nil
	end
	-- S134: the channel to break (end in server time, need / done as shares of the max HP)
	local channel = boss:ChannelState()
	if channel then
		value.channel = {
			id = channel.id,
			endsAt = Workspace:GetServerTimeNow() + math.max(0, channel.endsAt - os.clock()),
			need = channel.need,
			done = math.min(channel.done, channel.need),
		}
	end
	for _, member in present(run) do
		PlayerStateService.Set(member, { "boss" }, value)
	end
end

local function services(run: Run): Boss.Services
	return {
		spawnCustom = MonsterService.SpawnCustom,
		spawnMonster = function(
			monsterId: string,
			level: number,
			at: CFrame,
			attributes: { [string]: any }?,
			variant: string?
		)
			local kind: "normal" | "elite" = if variant == "elite" then "elite" else "normal" -- lochy-R01
			local monster = MonsterService.SpawnAt(monsterId, kind, level, at, nil, attributes)
			if monster then
				monster:SetCap(run.cap) -- S157: the helpers share the boss's cap
			end
			return monster
		end,
		despawn = MonsterService.Despawn,
		telegraph = function(monster: any, ability: any, area: CFrame, opts: any?)
			CombatService.MonsterTelegraph(monster, ability, area, opts)
		end,
		resolve = function(monster: any, ability: any, area: CFrame, opts: any?)
			CombatService.MonsterResolve(monster, ability, area, opts)
		end,
		blow = function(monster: any, ability: any, area: CFrame)
			CombatService.MonsterBlow(monster, ability, area)
		end,
		cancelMark = function(monster: any, ability: any, player: Player?)
			CombatService.MonsterTelegraphCancel(monster, ability, player)
		end,
		hazard = function(monster: any, patternId: string, opts: any): number?
			return CombatService.MonsterHazard(monster, patternId, opts) -- S159
		end,
		fighters = function()
			return fighters(run)
		end,
		position = function(player: Player): Vector3?
			local model = player.Character
			local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
			return if root then root.Position else nil
		end,
		announce = function(key: string, args: { [string]: any }?)
			announce(run, key, args)
		end,
		announceTo = function(players: { Player }, key: string, args: { [string]: any }?)
			announceTo(run, players, key, args)
		end,
		nameOf = nameOf,
		-- owner 2026-12-09: the party on the arena map (Data/Bosses.FEW: 1-2 players meet a harder boss)
		partySize = function(): number
			return #present(run)
		end,
		-- audit lochy 2026-12-15: every fighter has won this boss before (the account's achievement set): the boss's
		-- story beats play short (Vaelgrath's fall before the Thorn)
		veterans = function(): boolean
			for _, member in fighters(run) do
				if PlayerStateService.Get(member, { "account", "ach", "s", "bosses", run.def.id }) ~= true then
					return false
				end
			end
			return true
		end,
		-- audit 2026-12-11: the HP multiplier counts the party that entered (still in the game), not only those whose
		-- teleport finished before the boss spawned (TravelService.TeleportToMap streams first, which may take longer
		-- than the countdown): a full party never met the solo boss because of a slow load
		startSize = function(): number
			local n = 0
			for _, member in run.members do
				if member.Parent ~= nil then
					n += 1
				end
			end
			return math.max(n, #present(run))
		end,
		-- lochy-R01 (Data/Bosses.school): a threat's hint for the members who never beat this boss (account set)
		hint = function(key: string)
			for _, member in present(run) do
				if PlayerStateService.Get(member, { "account", "ach", "s", "bosses", run.def.id }) ~= true then
					Net.Fire(member, "BossHint", key)
				end
			end
		end,
	}
end

-- Arena centre on the dungeon map.
local function arenaCentre(mapId: string): CFrame
	local cf = WorldService.GroundCFrame(mapId, 0, -10)
	return CFrame.new(cf.Position - Vector3.new(0, 4, 0)) * CFrame.Angles(0, math.pi, 0)
end

-- Starts a run for `members` (already checked). Teleports them in and summons the boss after the countdown.
local function start(region: string, leader: Player, members: { Player }, forced: boolean?): Run
	local def = Bosses.forRegion(region) :: Bosses.BossDef
	local mapId = `dungeon_{region}`
	-- audit lochy-R01 P4: the limit ends at the real wall (the fury), not at a 15:00 nobody reaches
	local limit = DungeonRules.timeLimit(def)
	local run: Run = {
		region = region,
		def = def,
		mapId = mapId,
		leader = leader,
		leaderName = nameOf(leader),
		members = members,
		startedAt = os.clock(),
		endsAt = Workspace:GetServerTimeNow() + limit + Bosses.COUNTDOWN,
		deadline = os.clock() + limit + Bosses.COUNTDOWN,
		boss = nil,
		cleared = false,
		releaseAt = nil,
		key = HttpService:GenerateGUID(false),
		lastState = 0,
		warned = {},
		fightId = nil,
		cap = if forced then nil else LevelLock.maxLevel(def.level),
		offset = Workspace:GetServerTimeNow() - os.clock(),
		returns = Config.Boss.returns,
		failed = false,
	}
	runs[region] = run
	for i, member in members do
		local x = (i - (#members + 1) / 2) * 5
		-- lochy R01 (audit "bramy" P6): the party starts 40 studs from the fight's centre (0, -10), was 65
		task.spawn(TravelService.TeleportToMap, member, mapId, WorldService.GroundCFrame(mapId, x, 30))
	end
	task.delay(1.5, function()
		if runs[region] == run then
			announce(run, "dungeon.countdown", { boss = `@{def.nameKey}`, seconds = Bosses.COUNTDOWN })
			-- 2026-12-13 (owner: "bardziej wow"): the arrival scene (Controllers/BossIntroController); the boss rises
			-- COUNTDOWN + 1 seconds after the start, this runs 1.5 s in
			local centre = WorldService.GroundCFrame(mapId, 0, -10).Position
			local spawnAt = Workspace:GetServerTimeNow() + Bosses.COUNTDOWN - 0.5
			for _, member in run.members do
				if member.Parent then
					-- lochy R01 (audit "bramy" P3): the camera's flight and the big card only at the character's first
					-- fight with this boss (kept for good in character.bossSeen)
					local char = character(member)
					local seen = char and char.bossSeen
					local first = not (type(seen) == "table" and seen[def.id] == true)
					if char and first and not TestMode.active() then
						PlayerStateService.Set(member, { "character", "bossSeen", def.id }, true)
					end
					Net.Fire(member, "BossIntro", region, centre, spawnAt, first)
				end
			end
		end
	end)
	task.delay(Bosses.COUNTDOWN + 1, function()
		if runs[region] ~= run or run.cleared then
			return
		end
		-- S134: the boss is the same for every party (the log above keeps the party size)
		local boss = Boss.new(def, arenaCentre(mapId), services(run))
		boss.monster:SetCap(run.cap) -- S157 (Logic/LevelLock)
		run.boss = boss
		run.startedAt = os.clock()
		-- S134f: the fight meter starts with the boss (members join at once; damage on the boss and its summons)
		local fightId = FightLogService.Begin("boss", region, present(run), def.nameKey)
		run.fightId = fightId
		FightLogService.Bind(fightId, boss.monster)
		announce(run, `boss.{def.id}.phase1`, nil)
	end)
	log:info("%s entered %s with %d player(s)", run.leaderName, region, #members)
	return run
end

-- Why a member cannot enter (nil = ok).
local function blocker(player: Player, def: Bosses.BossDef): (string?, number?)
	local char = character(player)
	if not char then
		return "dungeon.reason.offline", nil
	end
	if char.level < BossScaling.requiredLevel(def.level) then
		return "dungeon.reason.level", nil
	end
	-- S157 (Logic/LevelLock): Config.LevelLock.gap or more levels above the boss stays out (the others may go)
	local over = LevelLock.bossEntry(char.level, def.level)
	if over then
		return over, nil
	end
	local now = Clock.now()
	if BossScaling.isLocked(char.bossRuns, def.id, now, Config.Boss.dailyRuns) then
		return "dungeon.reason.locked", nil -- audit lochy-R01 P7: "next attempt tomorrow", no countdown
	end
	if ResourceService.IsDead(player) then
		return "dungeon.reason.dead", nil
	end
	return nil, nil
end

-- Centre of a region's dungeon gate door (the "E" prompt's part): the built gate, else its place in Data/Portals.
local function gatePosition(region: string): Vector3?
	for _, instance in CollectionService:GetTagged("DungeonEntrance") do
		if instance:IsA("Model") and instance:GetAttribute("DungeonRegion") == region and instance.PrimaryPart then
			return instance.PrimaryPart.Position
		end
	end
	local gate = Portals.get(`dungeon_{region}`)
	if not gate then
		return nil
	end
	return WorldService.GroundCFrame(gate.map, gate.x, gate.z).Position + Vector3.new(0, Portals.GATE.door.y, 0)
end

-- Whether the player stands within `range` (default Data/Portals.SERVER_RANGE, what the "E" prompt allows) of the gate.
local function nearEntrance(player: Player, region: string, range: number?): boolean
	local at = gatePosition(region)
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	return at ~= nil and root ~= nil and (root.Position - at).Magnitude <= (range or Portals.SERVER_RANGE)
end

-- audit lochy-R01 P5: the gate queue ---------------------------------------------------------------------------

local function queueOf(region: string): DungeonRules.Queue
	local queue = queues[region]
	if not queue then
		queue = DungeonRules.newQueue()
		queues[region] = queue
	end
	return queue
end

-- The party's leader (the queue holds leaders).
local function leaderOf(player: Player): Player
	local party = PartyService.Get(player)
	return if party then party.leader else player
end

local function online(id: number): boolean
	return Players:GetPlayerByUserId(id) ~= nil
end

-- The leader a free dungeon waits for (Config.Boss.queueHold), nil when it waits for nobody.
local function heldFor(region: string, now: number): number?
	local queue = queues[region]
	if not queue or not queue.held or now >= queue.heldUntil or runs[region] or checks[region] then
		return nil
	end
	return queue.held
end

-- A free dungeon calls the first waiting leader (and the party) to the gate.
local function stepQueues(now: number)
	for region, queue in queues do
		if not runs[region] and not checks[region] then
			local id = DungeonRules.advance(queue, now, Config.Boss.queueHold, online)
			local leader = id and Players:GetPlayerByUserId(id)
			local def = Bosses.forRegion(region)
			if leader and def then
				for _, member in PartyService.Members(leader) do
					Net.Fire(
						member,
						"Toast",
						"dungeon.queue.free",
						{ boss = `@{def.nameKey}`, seconds = Config.Boss.queueHold },
						"success"
					)
				end
			end
		end
	end
end

-- DungeonQueue(region, join): "Notify me" at a taken gate (the leader), or leaving the line.
local function queueAnswer(player: Player, region: string, join: boolean): (boolean, string?)
	local def = Bosses.forRegion(region)
	if not def then
		return false, "error.badRequest"
	end
	local queue = queueOf(region)
	if not join then
		DungeonRules.leave(queue, player.UserId)
		return true, nil
	end
	if not PartyService.IsLeader(player) then
		return false, "dungeon.notLeader"
	end
	local held = heldFor(region, os.clock())
	if not runs[region] and not checks[region] and (held == nil or held == player.UserId) then
		return false, "dungeon.queue.notBusy"
	end
	DungeonRules.join(queue, player.UserId)
	return true, nil
end

local function info(player: Player, region: string): (boolean, string?, any)
	local def = Bosses.forRegion(region)
	if not def then
		return false, "error.badRequest"
	end
	local run = runs[region]
	local members = {}
	local self = character(player)
	local now = Clock.now()
	-- P5: the place in the gate queue of the player's leader, and whom a free dungeon waits for
	local leaderId = leaderOf(player).UserId
	local queue = queues[region]
	local place = if queue then DungeonRules.position(queue, leaderId) else nil
	local held = heldFor(region, os.clock())
	local heldBy = if held and held ~= leaderId then Players:GetPlayerByUserId(held) else nil
	-- ROZWOJ 6.4: the chance with the party's Fortune (the whole party; solo the player).
	local pity = if self then Loot.pityOf(self.bossPity, def.id) else nil
	local chances = Loot.bossChances(
		def.id,
		if self then BossScaling.killsToday(self.bossRuns, def.id, now) else 0,
		bossLuckOf(PartyService.Members(player)),
		pity
	)
	local leaderRoot = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	for _, member in PartyService.Members(player) do
		local reason, lockLeft = blocker(member, def)
		local root = member.Character and member.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
		if not reason and member ~= player then
			if not root or not leaderRoot or (root.Position - leaderRoot.Position).Magnitude > Bosses.ENTRY_RANGE then
				reason = "dungeon.reason.far"
			end
		end
		local char = character(member)
		table.insert(members, {
			name = nameOf(member),
			level = if char then char.level else 0,
			ok = reason == nil,
			reason = reason,
			lockLeft = lockLeft,
		})
	end
	return true,
		nil,
		{
			region = region,
			bossId = def.id,
			nameKey = def.nameKey,
			level = def.level,
			required = BossScaling.requiredLevel(def.level),
			maxLevel = LevelLock.maxLevel(def.level), -- S157
			built = WorldService.IsBuilt(`dungeon_{region}`),
			busy = run ~= nil or checks[region] ~= nil or heldBy ~= nil, -- S134f: a ready check holds the gate too
			leaderName = if run then run.leaderName elseif heldBy then nameOf(heldBy) else nil,
			endsAt = if run then run.endsAt else nil,
			-- P5: the gate waits for another leader from the queue until this server time
			heldUntil = if heldBy and queue
				then Workspace:GetServerTimeNow() + math.max(0, queue.heldUntil - os.clock())
				else nil,
			queuePlace = place, -- nil: not waiting; 0: the dungeon waits for this party
			queueLength = if queue then #queue.ids else 0,
			isLeader = PartyService.IsLeader(player),
			members = members,
			-- S30: today's kills of this boss, the limit, seconds to the reset and the personal roll chances.
			runs = if self then BossScaling.runsToday(self.bossRuns, def.id, now) else 0,
			dailyRuns = Config.Boss.dailyRuns,
			resetIn = BossScaling.untilReset(now),
			legChance = chances.legendary,
			mythChance = chances.mythic,
			pity = if pity then pity.leg else 0, -- audit lochy-R01 (P2)
			pityAt = Loot.pityGoal(def.id).leg,
		}
end

-- The leader and the party members who may come along now (blocker, ENTRY_RANGE from the leader); the others are told
-- why they stay (`dungeon.leftOut`).
local function gather(leader: Player, def: Bosses.BossDef, among: { Player }): { Player }
	local root = (leader.Character :: Model):FindFirstChild("HumanoidRootPart") :: BasePart
	local entering = { leader }
	for _, member in among do
		if member ~= leader then
			local why = blocker(member, def)
			local memberRoot = member.Character and member.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
			if not why and (not memberRoot or (memberRoot.Position - root.Position).Magnitude > Bosses.ENTRY_RANGE) then
				why = "dungeon.reason.far"
			end
			if not why and not PartyService.SameParty(leader, member) then
				why = "dungeon.reason.far"
			end
			if why then
				Net.Fire(member, "Toast", "dungeon.leftOut", { reason = `@{why}` }, "warning")
			else
				table.insert(entering, member)
			end
		end
	end
	return entering
end

-- Ready check (S134f, Logic/ReadyCheck) ------------------------------------------------------------------------
-- A leader with at least one member able to come along asks first; every asked member sees the `readyCheck` state
-- branch { region, bossKey, endsAt, members = { { id, name, answer? } }, goAt? } (server time). All "yes": a 3-2-1
-- (`dungeon.ready.count`), then the gate checks run again and the run starts as before. "No", the time, the leader
-- leaving or a party change cancels the whole check. The daily attempt is used only by the run (start / useAttempt).

local function clearCheckState(player: Player)
	if player.Parent ~= nil and PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "readyCheck" }, nil)
	end
end

local function publishCheck(region: string)
	local pending = checks[region]
	if not pending then
		return
	end
	local check = pending.check
	local offset = Workspace:GetServerTimeNow() - os.clock()
	local members = {}
	for _, member in pending.entering do
		local answer = check.answers[member.UserId]
		table.insert(members, {
			id = member.UserId,
			name = nameOf(member),
			answer = if answer == nil then nil else answer,
		})
	end
	local goAt = ReadyCheck.goAt(check)
	local value = {
		region = region,
		bossKey = pending.def.nameKey,
		endsAt = check.endsAt + offset,
		members = members,
		goAt = if goAt then goAt + offset else nil,
	}
	for _, member in pending.entering do
		if member.Parent ~= nil and PlayerStateService.HasState(member) then
			PlayerStateService.Set(member, { "readyCheck" }, value)
		end
	end
end

local function cancelCheck(region: string, key: string, args: { [string]: any }?)
	local pending = checks[region]
	if not pending then
		return
	end
	checks[region] = nil
	for _, member in pending.entering do
		clearCheckState(member)
		if member.Parent ~= nil then
			Net.Fire(member, "Toast", key, args, "warning")
		end
	end
	log:info("%s ready check cancelled (%s)", region, key)
end

-- The countdown is over: the gate checks again (the leader at the gate and alive, members in range) and the run starts.
local function launchCheck(region: string)
	local pending = checks[region]
	if not pending then
		return
	end
	local leader = pending.leader
	if
		runs[region]
		or leader.Parent == nil
		or not PartyService.IsLeader(leader)
		or not nearEntrance(leader, region, GATE_NEAR_RANGE)
		or blocker(leader, pending.def) ~= nil
	then
		cancelCheck(region, "dungeon.ready.cancelled")
		return
	end
	checks[region] = nil
	for _, member in pending.entering do
		clearCheckState(member)
	end
	local among = {}
	for _, member in pending.entering do
		if member.Parent ~= nil then
			table.insert(among, member)
		end
	end
	local entering = gather(leader, pending.def, among)
	if #entering < 2 then
		-- nobody is left with the leader (the others were told why): the check is called off, the leader may enter alone
		Net.Fire(leader, "Toast", "dungeon.ready.cancelled", nil, "warning")
		return
	end
	start(region, leader, entering)
end

local function stepChecks(now: number)
	for region, pending in checks do
		local check = pending.check
		local status = ReadyCheck.status(check, now)
		if status == "expired" then
			cancelCheck(region, "dungeon.ready.expired")
		elseif status == "go" then
			local goAt = ReadyCheck.goAt(check) :: number
			if now >= goAt then
				launchCheck(region)
			else
				local left = math.ceil(goAt - now - 1e-3)
				if left >= 1 and left ~= pending.counted then
					pending.counted = left
					for _, member in pending.entering do
						if member.Parent ~= nil then
							Net.Fire(member, "BossAnnounce", "dungeon.ready.count", { n = left })
						end
					end
				end
			end
		end
	end
end

-- The pending check `player` was asked in (region, check), or nil.
local function checkOf(player: Player): (string?, Pending?)
	for region, pending in checks do
		if table.find(pending.entering, player) then
			return region, pending
		end
	end
	return nil, nil
end

local function readyAnswer(player: Player, yes: boolean): (boolean, string?)
	local region, pending = checkOf(player)
	if not region or not pending then
		return false, "dungeon.ready.notAsked"
	end
	local now = os.clock()
	local ok, err = ReadyCheck.answer(pending.check, player.UserId, yes, now)
	if not ok then
		return false, err
	end
	if ReadyCheck.status(pending.check, now) == "declined" then
		cancelCheck(region, "dungeon.ready.declined", { name = nameOf(player) })
		return true, nil
	end
	publishCheck(region)
	return true, nil
end

-- A member of a pending check left the game / the party, died or the leader changed: the check is called off.
local function cancelChecksWith(player: Player)
	local region = checkOf(player)
	if region then
		cancelCheck(region, "dungeon.ready.cancelled")
	end
end

local function enter(player: Player, region: string): (boolean, string?)
	local def = Bosses.forRegion(region)
	if not def then
		return false, "error.badRequest"
	end
	if not WorldService.IsBuilt(`dungeon_{region}`) then
		return false, "dungeon.closed"
	end
	if not nearEntrance(player, region) then
		return false, "npc.error.tooFar"
	end
	if not PartyService.IsLeader(player) then
		return false, "dungeon.notLeader"
	end
	local pending = checks[region]
	if pending and pending.leader == player then
		return false, "dungeon.ready.waiting"
	end
	if runs[region] or pending then
		return false, "dungeon.busy"
	end
	if checkOf(player) then
		return false, "dungeon.ready.waiting"
	end
	-- P5: a free dungeon waits a moment for the first party in the gate queue
	local queue = queues[region]
	if queue and not DungeonRules.mayEnter(queue, player.UserId, os.clock()) then
		return false, "dungeon.queue.held"
	end
	local reason = blocker(player, def)
	if reason then
		return false, reason
	end
	if queue then
		DungeonRules.entered(queue, player.UserId)
	end
	local entering = gather(player, def, PartyService.Members(player))
	if #entering < 2 then
		-- solo, or only the leader at the gate: in at once (as before S134f)
		start(region, player, entering)
		return true, nil
	end
	local ids = {}
	for _, member in entering do
		table.insert(ids, member.UserId)
	end
	checks[region] = {
		check = ReadyCheck.new(ids, player.UserId, os.clock(), Config.Boss),
		leader = player,
		entering = entering,
		def = def,
		counted = 0,
	}
	publishCheck(region)
	log:info("%s asks %d member(s) at %s", nameOf(player), #entering - 1, region)
	return true, nil
end

local function step()
	local now = os.clock()
	stepChecks(now) -- S134f
	stepQueues(now) -- audit lochy-R01 P5
	for _, run in runs do
		if run.cleared then
			if (run.releaseAt and now >= run.releaseAt) or #present(run) == 0 then
				finish(run)
			end
			continue
		end
		local boss = run.boss
		if boss then
			if not boss:IsAlive() then
				win(run)
				continue
			end
			boss:Step(now)
			if boss.monster.state == "return" then
				-- A leashed boss walks home at full HP with a cleared damage record (Monster.StartReturn): the fight
				-- summary starts over with it, so healing, shields and intercepts match the damage of the last attempt.
				if run.fightId then
					FightLogService.Reset(run.fightId)
				end
			end
			if now - run.lastState >= STATE_INTERVAL then
				run.lastState = now
				publish(run)
			end
			if #fighters(run) == 0 then
				fail(run, "dungeon.wiped")
				continue
			end
		elseif now - run.startedAt > Bosses.COUNTDOWN + 20 and #present(run) == 0 then
			-- Nobody arrived (left during the countdown).
			finish(run)
			continue
		end
		if now >= run.deadline then
			fail(run, "dungeon.timeout")
			continue
		end
		if run.boss then
			for _, minutes in Bosses.TIME_WARNINGS do
				if not run.warned[minutes] and run.deadline - now <= minutes * 60 then
					run.warned[minutes] = true
					announce(run, "dungeon.timeWarning", { minutes = minutes, boss = `@{run.def.nameKey}` })
				end
			end
		end
	end
end

-- Admin ------------------------------------------------------------------------------------------

-- S58 (ROZWOJ 2.9): a member of a dungeon run from start until finish (also after dying and leaving the cave).
function DungeonService.InRun(player: Player): boolean
	for _, run in runs do
		if table.find(run.members, player) then
			return true
		end
	end
	return false
end

-- audit lochy-R01 P1: the fight `player` fell in (a member on the run's map, neither won nor lost), or nil.
local function fightOf(player: Player): Run?
	for _, run in runs do
		if table.find(run.members, player) and not run.cleared and not run.failed and onMap(player, run.mapId) then
			return run
		end
	end
	return nil
end

-- P1 (DeathService): the party's comebacks left in the fight `player` fell in, nil when there is no such fight.
function DungeonService.ReturnsLeft(player: Player): number?
	local run = fightOf(player)
	return if run then run.returns else nil
end

-- P1 (DeathService, "back to the fight"): spends one of the party's comebacks and returns where `player` stands up (the
-- arena's entry, facing the boss), or nil when none is left (the cave as before).
function DungeonService.TakeReturn(player: Player): CFrame?
	local run = fightOf(player)
	if not run or run.returns <= 0 then
		return nil
	end
	run.returns -= 1
	announce(run, "dungeon.returned", { name = nameOf(player) })
	local at = WorldService.GroundCFrame(run.mapId, 0, 30) -- where the party arrives (start)
	local centre = WorldService.GroundCFrame(run.mapId, 0, -10).Position
	return CFrame.lookAt(at.Position, Vector3.new(centre.X, at.Position.Y, centre.Z))
end

-- P2: "Leave now" after a win (the exit countdown): out to the gate at once.
local function leaveNow(player: Player): (boolean, string?)
	for _, run in runs do
		if run.cleared and table.find(run.members, player) and onMap(player, run.mapId) then
			sendOut(run, player)
			return true, nil
		end
	end
	-- during the fight the way out is the arena's exit portal (Data/Portals `<map>_exit`)
	return false, if fightOf(player) then "dungeon.error.fightOn" else "error.wrongPhase"
end

-- S57 (ROZWOJ 2.7, 2.9, 2.10): at the entrance of some boss dungeon (on its cave map, within 52 studs of the gate's
-- door, W28) and not a member of a running dungeon. Path refunds, breakpoint changes and (S58) build sets use it.
function DungeonService.NearAnyEntrance(player: Player): boolean
	if DungeonService.InRun(player) then
		return false
	end
	for _, map in Maps.byId do
		local region = map.dungeonRegion
		if
			region
			and map.dungeonEntrance
			and onMap(player, map.id)
			and nearEntrance(player, region, GATE_NEAR_RANGE)
		then
			return true
		end
	end
	return false
end

-- /boss reset: clears the player's daily runs and ends every run.
function DungeonService.ResetAll(player: Player)
	PlayerStateService.Set(player, { "character", "bossRuns" }, {})
	for _, run in runs do
		finish(run)
	end
end

-- /boss spawn <id>: starts the boss's dungeon for the player and its party on this server, ignoring level and lockout.
function DungeonService.ForceStart(player: Player, bossId: string): boolean
	local def = Bosses.get(bossId)
	-- S149: a world boss has no dungeon (its region is another boss's map)
	if not def or def.world or not WorldService.IsBuilt(`dungeon_{def.region}`) then
		return false
	end
	local existing = runs[def.region]
	if existing then
		finish(existing)
	end
	-- 2026-12-10 (/film crew, the party fight for the promo film): the party on this server comes along
	local members = {}
	for _, member in PartyService.Members(player) do
		if member.Parent ~= nil and character(member) then
			table.insert(members, member)
		end
	end
	start(def.region, player, members, true)
	return true
end

-- /film (Admin/FilmStage): the run `player` started for a scene ends without a win, a loss or a used attempt.
function DungeonService.ForceStop(player: Player)
	for _, run in runs do
		if run.leader == player then
			finish(run)
			return
		end
	end
end

-- S134f /readycheck skip: every asked member of the leader's pending check answers "yes" at once.
function DungeonService.ReadySkip(player: Player): boolean
	for region, pending in checks do
		if pending.leader == player then
			local now = os.clock()
			for _, id in ReadyCheck.pending(pending.check) do
				ReadyCheck.answer(pending.check, id, true, now)
			end
			publishCheck(region)
			return true
		end
	end
	return false
end

-- /boss cast: the living boss `bossId` of the run the player is in, or nil.
function DungeonService.BossOf(player: Player, bossId: string): Boss.Boss?
	for _, run in runs do
		local boss = run.boss
		if boss and run.def.id == bossId and table.find(run.members, player) and boss:IsAlive() then
			return boss
		end
	end
	return nil
end

-- /phase <n>: forces the phase of the boss the player is fighting.
function DungeonService.ForcePhase(player: Player, phase: number): boolean
	for _, run in runs do
		local boss = run.boss
		if boss and table.find(run.members, player) then
			boss:ForcePhase(phase)
			return true
		end
	end
	return false
end

-- lochy-R01 (Morvane P2 "the queen's name"): a fighter on the boss's story quest speaks its name while it falters
-- after the broken finale (ChannelSpec.finale.quest). Once per falter; the story line for the speaker, the others see
-- who spoke (BossHint: the note line under the boss bar). Returns ok.
local function speakName(player: Player): boolean
	for _, run in runs do
		local boss = run.boss
		if boss and table.find(run.members, player) then
			local finale = nil
			for _, attack in run.def.attacks do
				finale = finale or (attack.channel and attack.channel.finale)
			end
			local char = character(player)
			local main = char and char.quests.main
			if
				not finale
				or not finale.quest
				or boss.spoke
				or not boss:FalterEnds()
				or not main
				or main.id ~= finale.quest
				or not table.find(fighters(run), player)
			then
				return false
			end
			boss.spoke = true
			-- the story's lines go to the note line under the boss bar (BossHint), never over the fight's message
			local name = nameOf(player)
			for _, member in present(run) do
				if member == player then
					Net.Fire(member, "BossHint", `story.{run.def.id}.name`)
				else
					Net.Fire(member, "BossHint", `story.{run.def.id}.spoken`, { name = name })
				end
			end
			return true
		end
	end
	return false
end

function DungeonService.Init(registry)
	SeasonService = registry.Get("SeasonService")
	PlayerStateService = registry.Get("PlayerStateService")
	PartyService = registry.Get("PartyService")
	TravelService = registry.Get("TravelService")
	WorldService = registry.Get("WorldService")
	MonsterService = registry.Get("MonsterService")
	CombatService = registry.Get("CombatService")
	ResourceService = registry.Get("ResourceService")
	LevelService = registry.Get("LevelService")
	LootService = registry.Get("LootService")
	AnnounceService = registry.Get("AnnounceService")
	StatService = registry.Get("StatService")
	MountService = registry.Get("MountService")
	CosmeticService = registry.Get("CosmeticService")
	FightLogService = registry.Get("FightLogService")
	Registry = registry
end

function DungeonService.Start()
	UseGuards.register("dungeon", DungeonService.InRun, "DungeonService") -- S122 Logic/UseBlocks
	Net.Handle("DungeonInfo", info)
	Net.Handle("EnterDungeon", enter)
	-- S134f: the ready check (answers; a member who leaves the party, dies or quits calls it off)
	Net.Handle("DungeonReady", readyAnswer)
	-- audit lochy-R01: the gate queue (P5) and "Leave now" after a win (P2)
	Net.Handle("DungeonQueue", queueAnswer)
	Net.Handle("LeaveDungeon", leaveNow)
	-- audit lochy 2026-12-15: a fighter drives the Thorn of Vael into the fallen dragon (BossScripts/vaelgrath finisher)
	Net.On("BossFinisher", function(player: Player)
		for _, run in runs do
			local boss = run.boss
			if boss and not run.cleared and table.find(fighters(run), player) then
				boss:Finisher(player)
			end
		end
	end)
	Net.Handle("BossSpeakName", speakName) -- lochy-R01
	PartyService.Changed:Connect(function(party: any)
		for _, member in party.members do
			cancelChecksWith(member)
		end
		for region, pending in checks do
			for _, member in pending.entering do
				if not PartyService.SameParty(pending.leader, member) then
					cancelCheck(region, "dungeon.ready.cancelled")
					break
				end
			end
		end
	end)
	ResourceService.Died:Connect(function(player: Player)
		cancelChecksWith(player)
	end)
	local accumulator = 0
	RunService.Heartbeat:Connect(function(dt)
		accumulator += dt
		if accumulator < 0.1 then
			return
		end
		accumulator = 0
		local ok, err = pcall(function()
			step()
		end)
		if not ok then
			log:error("dungeon step failed: %s", tostring(err))
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		cancelChecksWith(player) -- S134f
		for _, queue in queues do
			DungeonRules.leave(queue, player.UserId)
		end
		for _, run in runs do
			local index = table.find(run.members, player)
			if index and run.leader == player and #run.members > 1 then
				run.leader = run.members[if index == 1 then 2 else 1]
			end
		end
	end)
end

return DungeonService
