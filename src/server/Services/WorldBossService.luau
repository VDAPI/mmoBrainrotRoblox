--!strict
-- The world boss (S149, DESIGN §15.6, Data/WorldBoss, Logic/WorldBoss). Every world server (Arena/ServerMode.isWorld;
-- arena and tournament servers never) computes the same occurrences from the UTC clock (Util/Clock, no message between
-- servers): announcements 10 and 2 min before, then Hrimvald (Data/Bosses, `world = true`) stands on the Frost Peaks
-- spot until killed or until `timeLimit` after the start, when he leaves. A server starting inside an occurrence puts
-- him up at once with full HP and the time left. The fight is Entities/Boss with an open-world Services provider: the
-- fighters are the living players in the circle (spot r + fighterReach) on the map, the S134 blows and mechanics go
-- through CombatService, the helpers of phases 2-3 have no shield, loot or EXP; a boss with nobody near walks back to
-- the centre without healing. Contribution (Logic/Contribution with Data/WorldBoss.share): damage on the boss and its
-- helpers (CombatService.MonsterDamaged), healing and shields on players in the circle (ResourceService.Healed) and
-- blows taken for them (StatusEffectService.Intercepted). On a kill every participant with the same character, level
-- >= minLevel and enough points gets once per account and occurrence (account.worldBoss.last, written with the reward)
-- EXP, gold, materials and one Heroic+ item (backpack, else mail). Inside the occurrence's window no Invasion or
-- Champion starts (WorldEventService.AddBlocker) and nobody fights PvP in the circle while the boss lives
-- (PvpService.AddFightRule). Every player sees the state branch `worldBoss` (Logic/WorldBoss.Public + `mine`, or
-- `{ next }`), sent at most every publishEvery seconds and only on a change. The after-fight meter is
-- FightLogService ("worldboss", S149b: with each player's place in the contribution); S149b: every winner gets the
-- reward card (`WorldBossReward`: EXP, gold and the items, or the reason without a reward).
-- S149c: the contribution factor f (Logic/WorldBoss.factor) multiplies the Legendary and Mythic weights and the chance of
-- one of Hrimvald's own named items (character.worldBossPity, certain after 30 dry fights); a winner who is gone gets
-- the reward by mail with the EXP and the pity applied the next time that character's mailbox is read (ApplyPending).
-- Audit lochy R01 (owner 2026-12-15): P1 the gathering across servers (Logic/WorldBossGather): from 15 min ahead of a
-- real occurrence to the boss's leave every public world server tells the others on a MessagingService topic how many
-- characters of the reward's level it holds; "Join the fight" (WorldBossJoin) saves the character and moves it
-- (Arena/Transfer.toServer) to the fullest one under the cap, where it lands in the barrow's vestibule (TeleportData
-- via = "worldBoss"); nothing is sent or moved in Studio. P2 the branch's `crowd` (the living players in the circle)
-- and `gather` (a fuller server exists). A boss alone in his circle for a minute heals (Data/WorldBoss.emptyHeal), and
-- the named item never repeats while the class's other one is missing (character.worldBossGot).
-- Audit lochy R01 round 2 (owner 2026-12-15): P3 the boss's HP follows the crowd (Logic/WorldBoss.hpScale, the most
-- fighters of the last minute: at the spawn, while untouched and at every phase, the HP share kept) and a fight he
-- left pays a consolation for the phases broken (EXP and gold only); P4 EXP and gold times the factor (x0.5..x1), the
-- threshold 1 % of the points; P2 the branch's `mine` with the place, the factor and the way to the threshold, and the
-- boss's blows on his target count (`taken`, the tank); P5 a character under the named items' level gets the seal
-- (Pieczęć Hrimvalda, use.kind "seal": one of its class's items from that level); P8 the circle stays free of PvP for
-- the marker's linger after the kill; P1 the branch carries the enrage for the top bar.

local HttpService = game:GetService("HttpService")
local MessagingService = game:GetService("MessagingService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local Binding = require(Shared.Logic.Binding)
local Boss = require(script.Parent.Parent.Entities.Boss)
local Clock = require(Shared.Util.Clock)
local Contribution = require(Shared.Logic.Contribution)
local EventCalendar = require(Shared.Logic.EventCalendar)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local ItemRoll = require(Shared.Logic.ItemRoll)
local Items = require(Shared.Data.Items)
local Log = require(Shared.Util.Log)
local Maps = require(Shared.Data.Maps)
local Net = require(Shared.Net)
local Rarities = require(Shared.Data.Rarities)
local Rng = require(Shared.Logic.Rng)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)
local Time = require(Shared.Logic.Time)
local Transfer = require(script.Parent.Parent.Arena.Transfer)
local Types = require(Shared.Types)
local UseBlocks = require(Shared.Logic.UseBlocks)
local TestMode = require(script.Parent.Parent.TestMode)
local UseGuards = require(script.Parent.Parent.UseGuards)
local WorldBoss = require(Shared.Logic.WorldBoss)
local Gather = require(Shared.Logic.WorldBossGather)

local Data = WorldBoss.Data
local log = Log.new("WorldBossService")

local WorldBossService = {
	Name = "WorldBossService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"ZoneService",
		"WorldService",
		"MonsterService",
		"CombatService",
		"ResourceService",
		"StatusEffectService",
		"StatService",
		"LevelService",
		"InventoryService",
		"MailService",
		"LootService",
		"AnnounceService",
		"WorldEventService", -- the blocker of Invasions and Champions (WorldEventService never depends on this service)
		"FightLogService",
		"PvpService", -- the PvP-free circle (a fight rule)
	},
}

type Occurrence = WorldBoss.Occurrence
type Winner = {
	userId: number,
	name: string,
	charId: string,
	level: number,
	class: string,
	pity: number,
	got: { string }?, -- audit R01: the named items that character got already (character.worldBossGot)
}
type State = "warn" | "active" | "slain" | "left"

type Fight = {
	occ: Occurrence,
	forced: boolean,
	state: State,
	boss: Boss.Boss?, -- while it stands (nil after the kill or the leave)
	bossPhase: number,
	centre: Vector3?, -- world position of the spot on the ground (once spawned)
	helpers: { [any]: boolean },
	bank: { [Player]: Contribution.Contribution },
	chars: { [Player]: string }, -- the character that earned the first point (the reward goes only to it)
	-- S149c: who earned the points (account, character, level, class, named-item pity at the first point): an absent
	-- winner's reward is rolled from it and mailed
	who: { [Player]: Winner },
	fightId: number?,
	spawnedAt: number?, -- Clock time
	endedAt: number?, -- Clock time of the kill or the leave
	closed: boolean, -- the marker is gone (linger over); the occurrence stays so the boss never comes back
	emptySince: number?, -- os.clock since the circle of the standing boss is empty (Data/WorldBoss.emptyHeal)
	-- audit lochy R01 P3: the boss's full HP and channel HP at the spawn, the share of it he stands with now and at
	-- which phase it was set; the fighters counted every schedule step (os.clock, n) for the peak of the window
	baseMaxHp: number?,
	baseChannelHp: number?,
	hpMul: number,
	scaledPhase: number,
	crowdLog: { { t: number, n: number } },
}

local PlayerStateService: any
local CharacterService: any
local ZoneService: any
local WorldService: any
local MonsterService: any
local CombatService: any
local ResourceService: any
local StatusEffectService: any
local StatService: any
local LevelService: any
local InventoryService: any
local MailService: any
local LootService: any
local AnnounceService: any
local WorldEventService: any
local FightLogService: any
local PvpService: any
local SeasonService: any -- S152: season pass points (registry.Get only, no Deps)
local TravelService: any -- audit R01 P1: the arrival into the vestibule (registry.Get only, no Deps)

local rng = Rng.new()
local current: Fight? = nil
local forcedCount = 0
local lastSchedule: number? = nil -- Clock time of the previous schedule step (warnings cross once)
local lastPublish = 0
local lastSent: { [Player]: string } = {}
local barSent: { [Player]: string } = {} -- audit lochy R01 P1: the top bar (state `boss`) this service set
local finished: { [string]: boolean } = {} -- occurrences already fought on this server (never twice)
-- audit R01 P1: the other servers' last gathering messages (Logic/WorldBossGather), when this server sent its own
local book: Gather.Book = {}
local gatherSentAt = -math.huge
local joinCooldown: { [Player]: number } = {}
local arrived: { [Player]: boolean } = {}

local BOSS_STEP = 0.1
local SCHEDULE_STEP = 1

local function now(): number
	return Clock.now()
end

local function mapDef(): Maps.MapDef?
	return Maps.get(Data.map)
end

local function mapArg(): string
	local map = mapDef()
	return if map then "@" .. map.nameKey else Data.map
end

-- UI plan phase 2 (Studio 2026-10-31: "stoi na Lodowe Szczyty"): the map as "where" after a verb, with its preposition
-- and case ("na Lodowych Szczytach", "in the Frost Peaks"): the key `<nameKey minus .name>.at` (tests/worldboss.spec).
local function atArg(): string
	local map = mapDef()
	return if map then "@" .. string.gsub(map.nameKey, "%.name$", "") .. ".at" else Data.map
end

local function bossArg(): string
	return "@" .. WorldBoss.def().nameKey
end

local function rootOf(player: Player): BasePart?
	local model = player.Character
	return if model then model:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
end

local function playing(player: Player): boolean
	return PlayerStateService.GetPhase(player) == "playing" and PlayerStateService.GetCharacter(player) ~= nil
end

local function onMap(player: Player): boolean
	local zone = ZoneService.GetZone(player)
	return zone ~= nil and zone.map == Data.map
end

-- Map-relative x, z of a player on the boss's map, or nil.
local function relative(player: Player): (number?, number?)
	local map = mapDef()
	local root = rootOf(player)
	if not map or not root or not onMap(player) then
		return nil, nil
	end
	return root.Position.X - map.offset.x, root.Position.Z - map.offset.z
end

local function inArena(player: Player): boolean
	local x, z = relative(player)
	return x ~= nil and z ~= nil and WorldBoss.inArena(WorldBoss.spot(), x, z)
end

local function bossAlive(f: Fight?): boolean
	local boss = if f then f.boss else nil
	return boss ~= nil and boss:IsAlive()
end

-- Audit lochy R01 P8: the circle is free of PvP while the boss lives and for the marker's linger after the kill.
local function circleSafe(f: Fight?): boolean
	if bossAlive(f) then
		return true
	end
	return f ~= nil
		and f.state == "slain"
		and not f.closed
		and f.endedAt ~= nil
		and now() < f.endedAt + Data.schedule.linger
end

-- The fighters: living, playing players in the circle on the map.
local function fighters(): { Player }
	local out = {}
	for _, player in Players:GetPlayers() do
		if playing(player) and not ResourceService.IsDead(player) and inArena(player) then
			table.insert(out, player)
		end
	end
	return out
end

local function announceTo(players: { Player }, key: string, args: { [string]: any }?)
	for _, player in players do
		Net.Fire(player, "BossAnnounce", key, args)
	end
end

-- Contribution ------------------------------------------------------------------------------------------------

local function bankAdd(
	f: Fight,
	player: Player,
	field: "dmg" | "heal" | "shield" | "intercept" | "taken",
	amount: number
)
	if amount <= 0 or amount ~= amount then
		return
	end
	local c = f.bank[player]
	if not c then
		c = Contribution.empty()
		f.bank[player] = c
	end
	c[field] = (c[field] or 0) + amount
	if f.chars[player] == nil then
		local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
		if char then
			f.chars[player] = char.id
			f.who[player] = {
				userId = player.UserId,
				name = player.Name,
				charId = char.id,
				level = char.level,
				class = char.class,
				pity = tonumber(char.worldBossPity) or 0,
				got = if type(char.worldBossGot) == "table" then table.clone(char.worldBossGot) else nil,
			}
		end
	end
end

local function contributions(f: Fight): ({ [Player]: number }, number)
	local per: { [Player]: number } = {}
	local total = 0
	for player, c in f.bank do
		local points = WorldBoss.points(c)
		per[player] = points
		total += points
	end
	return per, total
end

-- Whether the fight is on (the boss up and alive): contributions count only then.
local function fighting(f: Fight?): boolean
	return f ~= nil and f.state == "active" and bossAlive(f)
end

-- Client state ------------------------------------------------------------------------------------------------

local function liveOf(f: Fight): WorldBoss.Live
	local boss = f.boss
	local hp = 1
	local channel = nil
	if boss then
		hp = if boss:IsAlive() then boss:HpFraction() else 0
		f.bossPhase = boss.phase
		local c = boss:ChannelState()
		if c then
			channel = {
				id = c.id,
				endsAt = now() + math.max(0, c.endsAt - os.clock()),
				need = c.need,
				done = math.min(c.done, c.need),
			}
		end
	end
	if f.state == "slain" then
		hp = 0
	end
	local crowd = if f.state == "warn" or f.state == "active" then #fighters() else 0
	return { phase = f.state, hp = hp, bossPhase = f.bossPhase, channel = channel, crowd = crowd }
end

-- Audit lochy R01 P1: the dungeon's top boss bar (state `boss`, Controllers/DungeonController) for a player near the
-- fighting boss: the same fields as DungeonService's, server time (Workspace), the clock to the enrage then the leave,
-- `world` and the circle's `crowd`. nil while no boss fights.
local function barOf(f: Fight, crowd: number): { [string]: any }?
	local boss = f.boss
	if f.state ~= "active" or not boss or not boss:IsAlive() then
		return nil
	end
	local monster = boss.monster
	local server = Workspace:GetServerTimeNow()
	local def = WorldBoss.def()
	local value: { [string]: any } = {
		id = def.id,
		nameKey = def.nameKey,
		hp = math.max(0, math.floor(monster.hp)),
		maxHp = monster.stats.maxHp,
		phase = boss.phase,
		endsAt = math.floor(server + (f.occ.endsAt - now()) + 0.5),
		enrageAt = nil,
		enraged = boss.enraged,
		staggered = boss:IsStaggered(),
		channel = nil,
		world = true,
		crowd = crowd,
	}
	if def.enrageAfter then
		value.enrageAt = math.floor(server - (os.clock() - boss.startedAt) + def.enrageAfter + 0.5)
	end
	local channel = boss:ChannelState()
	if channel then
		value.channel = {
			id = channel.id,
			endsAt = server + math.max(0, channel.endsAt - os.clock()),
			need = channel.need,
			done = math.min(channel.done, channel.need),
		}
	end
	return value
end

-- Whether a player stands near enough for the top bar (Logic/WorldBoss.barNear).
local function nearBar(player: Player): boolean
	local x, z = relative(player)
	return x ~= nil and z ~= nil and WorldBoss.barNear(WorldBoss.spot(), x, z)
end

-- The crowd's HP (audit lochy R01 P3) --------------------------------------------------------------------------

-- Counts the fighters (every schedule step) and forgets the counts older than the window.
local function sampleCrowd(f: Fight)
	local t = os.clock()
	table.insert(f.crowdLog, { t = t, n = #fighters() })
	local window = Data.crowdHp.window
	while #f.crowdLog > 0 and f.crowdLog[1].t < t - window do
		table.remove(f.crowdLog, 1)
	end
end

-- The most fighters of the window (at least the ones in the circle now).
local function crowdPeak(f: Fight): number
	local n = #fighters()
	for _, sample in f.crowdLog do
		n = math.max(n, sample.n)
	end
	return n
end

-- Sets the boss's max HP (and the HP its channels break from) to the crowd's share, keeping his HP share.
local function rescale(f: Fight, boss: Boss.Boss)
	local monster = boss.monster
	if not boss:IsAlive() then
		return
	end
	if not f.baseMaxHp then
		f.baseMaxHp = monster.stats.maxHp
		f.baseChannelHp = boss.channelHp
	end
	local mul = WorldBoss.hpScale(crowdPeak(f))
	f.scaledPhase = boss.phase
	if math.abs(mul - f.hpMul) < 0.005 then
		return
	end
	local share = boss:HpFraction()
	local maxHp = math.max(1, math.floor((f.baseMaxHp :: number) * mul + 0.5))
	if boss.channel then
		-- bossy.walka: a spell being cast keeps the share already broken (the phase may turn in the middle of it)
		boss.channel.startHp *= maxHp / monster.stats.maxHp
	end
	monster.stats.maxHp = maxHp
	monster.hp = math.max(1, math.min(maxHp, math.floor(share * maxHp + 0.5)))
	boss.channelHp = (f.baseChannelHp or maxHp) * mul
	monster.model:SetAttribute("MaxHp", maxHp)
	monster.model:SetAttribute("Hp", math.ceil(monster.hp))
	log:info("%s: HP x%.2f for %d fighter(s), phase %d", f.occ.id, mul, crowdPeak(f), boss.phase)
	f.hpMul = mul
end

-- Gathering across servers (audit R01 P1) ----------------------------------------------------------------------

local function isStudio(): boolean
	return RunService:IsStudio()
end

-- Whether this server takes part: a public world server outside Studio.
local function gathers(): boolean
	return ServerMode.isWorld() and game.PrivateServerId == "" and not isStudio()
end

-- The characters of the reward's level on this server.
local function readyHere(): number
	local n = 0
	for _, player in Players:GetPlayers() do
		local char: Types.CharacterData? = if playing(player) then PlayerStateService.GetCharacter(player) else nil
		if char and char.level >= WorldBoss.minLevel() then
			n += 1
		end
	end
	return n
end

-- The occurrence whose gathering runs now (real ones only: an admin occurrence is this server's own), or nil.
local function gatherOcc(f: Fight?): Occurrence?
	if not f or f.forced or f.closed or (f.state ~= "warn" and f.state ~= "active") then
		return nil
	end
	return if Gather.open(f.occ, now()) then f.occ else nil
end

-- The server "Join the fight" would send a player to now, or nil.
local function gatherTarget(f: Fight?): Gather.Entry?
	local occ = gatherOcc(f)
	if not occ or not gathers() then
		return nil
	end
	return Gather.pick(book, occ.id, readyHere(), os.time(), game.JobId)
end

-- Sends this server's message every `every` s while the gathering runs.
local function stepGather()
	local occ = gatherOcc(current)
	if not occ or not gathers() or os.clock() - gatherSentAt < Gather.Data.every then
		return
	end
	gatherSentAt = os.clock()
	Gather.prune(book, os.time())
	local free = math.max(0, Players.MaxPlayers - #Players:GetPlayers())
	local message = Gather.message(game.JobId, occ.id, readyHere(), free, os.time())
	task.spawn(function()
		local ok, err = pcall(function()
			MessagingService:PublishAsync(Gather.Data.topic, message)
		end)
		if not ok then
			log:warn("gathering message not sent: %s", tostring(err))
		end
	end)
end

local function subscribeGather()
	if not gathers() then
		return
	end
	local ok, err = pcall(function()
		MessagingService:SubscribeAsync(Gather.Data.topic, function(packet)
			Gather.accept(book, packet.Data, game.JobId, os.time())
		end)
	end)
	if not ok then
		log:warn("MessagingService unavailable (%s): no gathering across servers", tostring(err))
	end
end

local function publishTo(
	player: Player,
	f: Fight?,
	base: WorldBoss.Public?,
	per: { [Player]: number },
	total: number,
	idle: WorldBoss.Idle,
	gatherN: number?,
	places: { [Player]: number }?,
	ranked: number?
)
	if not PlayerStateService.HasState(player) then
		return
	end
	local value: any = idle
	if f and base then
		value = table.clone(base) :: any
		local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
		local points = per[player] or 0
		local account = PlayerStateService.Get(player, { "account" })
		local ok, reason = false, nil :: WorldBoss.Reason?
		if char then
			ok, reason = WorldBoss.canReward(account, char.level, points, total, f.occ.id)
		end
		value.mine = WorldBoss.mineOf(points, total, ok, reason, places and places[player], ranked)
		-- audit R01 P1: "Join the fight" only for a character of the reward's level
		if gatherN and char and char.level >= WorldBoss.minLevel() then
			value.gather = gatherN
		end
	end
	local key = HttpService:JSONEncode(value)
	if lastSent[player] == key then
		return
	end
	lastSent[player] = key
	PlayerStateService.Set(player, { "worldBoss" }, value)
end

-- Audit lochy R01 P1: the top bar of a player near the fighting boss (state `boss`; cleared only when this service set
-- it, so a dungeon's bar is never touched), only on a change.
local function publishBar(player: Player, bar: { [string]: any }?)
	if not PlayerStateService.HasState(player) then
		return
	end
	if not bar then
		if barSent[player] then
			barSent[player] = nil
			PlayerStateService.Set(player, { "boss" }, nil)
		end
		return
	end
	local key = HttpService:JSONEncode(bar)
	if barSent[player] == key then
		return
	end
	barSent[player] = key
	PlayerStateService.Set(player, { "boss" }, bar)
end

local function publishAll()
	lastPublish = os.clock()
	local f = current
	local t = now()
	local idle = WorldBoss.idleOf(t)
	local base: WorldBoss.Public? = nil
	local per, total = {}, 0
	local gatherN: number? = nil
	local places: { [Player]: number }? = nil
	local ranked = 0
	if f and not f.closed then
		base = WorldBoss.publicOf(f.occ, liveOf(f))
		per, total = contributions(f)
		places, ranked = WorldBoss.places(per)
		local target = gatherTarget(f)
		gatherN = if target then target.n else nil
	end
	local bar = if f and not f.closed then barOf(f, if base then base.crowd else 0) else nil
	for _, player in Players:GetPlayers() do
		publishTo(player, if base then f else nil, base, per, total, idle, gatherN, places, ranked)
		publishBar(player, if bar and nearBar(player) then bar else nil)
	end
end

-- Reward ------------------------------------------------------------------------------------------------------

-- S149c: the share of a winner (percent of all points) and the factor, also the mail subject's arguments.
type Share = { pct: number, f: number }

local function shareArgs(share: Share): { [string]: any }
	return { pct = string.format("%.1f", share.pct), f = string.format("%.2f", share.f) }
end

local function mailItems(player: Player, charId: string, items: { Types.ItemInstance }, share: Share)
	local sent, err = MailService.Send(player.UserId, {
		from = "system",
		subjectKey = "mail.subject.worldBossShare",
		args = shareArgs(share),
		items = items,
		charId = charId,
	})
	if sent then
		if player.Parent ~= nil then
			MailService.Refresh(player)
			Net.Fire(player, "Toast", "worldboss.mailed", nil, "info")
		end
		return
	end
	log:warn("world boss reward for %s not mailed: %s", player.Name, tostring(err))
	local root = if player.Parent ~= nil then rootOf(player) else nil
	if root then
		LootService.SpawnBag(player, root.Position, items, "worldBoss", true)
	else
		log:warn("world boss reward of %s lost: the player left", player.Name)
	end
end

-- The rolled items of one winner: the item (rarity weights times the factor), the named item (S149c: chance times
-- the factor plus the pity) and the materials. Returns the items and the new pity count.
local function rollItems(
	level: number,
	classId: string,
	share: Share,
	pity: number,
	got: { string }?
): ({ Types.ItemInstance }, number, string?)
	-- audit lochy R01 P5: under the named items' level the seal stands for the named item (got is written when it
	-- turns into one, never here)
	local items: { Types.ItemInstance } = {}
	local drop = WorldBoss.rollItem(level, classId, rng, share.f)
	if drop then
		local rolled = ItemRoll.rollItem(
			drop.defId,
			drop.ilvl,
			drop.rarity,
			rng,
			InventoryService.NewUid(),
			drop.forClass,
			{ family = WorldBoss.def().family :: string? }
		)
		-- owner 2026-10-31: Heroic and Legendary bind on equip, Mythic on pickup, also by mail (Logic/Binding)
		table.insert(items, Binding.apply(rolled, "boss"))
	else
		log:warn("no world boss item at level %d for %s", level, classId)
	end
	local rolledId, dry = WorldBoss.rollNamed(classId, share.f, pity, rng, got)
	local namedId: string? = nil
	if rolledId then
		local id, sealed = WorldBoss.namedDrop(rolledId, level)
		if sealed then
			table.insert(items, ItemRoll.makeStack(id, 1, InventoryService.NewUid()))
		else
			namedId = id
		end
	end
	if namedId then
		local def = Items.get(namedId)
		if def then
			local named =
				ItemRoll.rollItem(namedId, def.level or 100, Rarities.MYTHIC, rng, InventoryService.NewUid(), classId)
			Binding.apply(named, "boss") -- a named item binds on pickup (its definition's rule)
			if def.elemental then
				named.el = Data.reward.named.element
			end
			table.insert(items, named)
		end
	end
	for _, m in WorldBoss.rollMaterials(rng) do
		table.insert(items, ItemRoll.makeStack(m.id, m.n, InventoryService.NewUid()))
	end
	return items, dry, namedId
end

-- Audit R01: character.worldBossGot of the current character with `namedId` added.
local function addGot(player: Player, namedId: string?)
	if not namedId then
		return
	end
	local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if char then
		PlayerStateService.Set(player, { "character", "worldBossGot" }, WorldBoss.withGot(char.worldBossGot, namedId))
	end
end

-- Audit lochy R01 P5 (owner 2026-12-15): the seal at `index` (use.kind "seal") turns into one of the class's named
-- items (the ones the character has not got first, Logic/WorldBoss.namedLeft) from the items' level; under it the
-- player hears from which level.
local function useSeal(player: Player, index: number): (boolean, string?)
	local item = InventoryService.Get(player, index)
	local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not item or item.id ~= Data.reward.named.seal or not char then
		return false, "inventory.cannotUse"
	end
	local level = WorldBoss.namedLevel()
	if char.level < level then
		return false, "worldboss.seal.level" -- "from level 100" (tests/worldboss.spec holds the text to namedLevel)
	end
	local list = WorldBoss.namedLeft(char.class, char.worldBossGot)
	if #list == 0 then
		return false, "inventory.cannotUse"
	end
	local namedId = rng:pick(list)
	local def = Items.get(namedId)
	if not def then
		return false, "inventory.cannotUse"
	end
	local named = ItemRoll.rollItem(namedId, def.level, Rarities.MYTHIC, rng, InventoryService.NewUid(), char.class)
	Binding.apply(named, "boss")
	if def.elemental then
		named.el = Data.reward.named.element
	end
	-- the seal's place frees only when it was the last of its stack
	if (item.n or 1) > 1 and not InventoryService.CanFit(player, { named }) then
		return false, "inventory.full"
	end
	InventoryService.ConsumeAt(player, index)
	local leftover = InventoryService.AddItem(player, named)
	if leftover > 0 then
		log:warn("%s: Hrimvald item %s did not fit after the seal", player.Name, namedId)
	end
	addGot(player, namedId)
	Analytics.custom(player, "WorldBossSeal")
	Net.Fire(player, "Toast", "worldboss.seal.done", { item = `@{def.nameKey}` }, "success")
	return true, nil
end

local function analyticsOf(player: Player, items: { Types.ItemInstance })
	for _, item in items do
		local def = Items.get(item.id)
		if def and def.bossId == WorldBoss.def().id then
			Analytics.custom(player, "WorldBossNamed")
		elseif (item.rarity or 0) >= Rarities.LEGENDARY then
			Analytics.custom(player, if item.rarity >= Rarities.MYTHIC then "WorldBossMythic" else "WorldBossLegendary")
		end
	end
end

-- EXP, gold, materials and the items of one winner here; returns the items for the fight summary. Audit lochy R01 P3:
-- `phase` set = the boss left in that phase: the consolation (EXP and gold of WorldBoss.failMul), no item, the pity kept.
local function giveReward(player: Player, char: Types.CharacterData, share: Share, phase: number?): { any }
	local won = phase == nil
	local r = WorldBoss.reward(char.level, won, phase, share.f)
	LevelService.GiveExp(player, r.exp, "worldBoss")
	if r.gold > 0 then
		local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
			return gold + r.gold
		end)
		Analytics.gold(player, r.gold, balance, "worldBoss")
	end
	local expBonus = StatService.GetValue(player, "expBonus")
	local shownExp = if char.level >= 100 then 0 else math.floor(r.exp * (1 + expBonus / 100))
	Net.Fire(player, "CombatFx", { { k = "reward", exp = shownExp, gold = r.gold } })
	local items: { Types.ItemInstance } = {}
	if won then
		local dry, namedId
		items, dry, namedId =
			rollItems(char.level, char.class, share, tonumber(char.worldBossPity) or 0, char.worldBossGot)
		PlayerStateService.Set(player, { "character", "worldBossPity" }, dry)
		addGot(player, namedId)
		analyticsOf(player, items)
	end
	if #items > 0 then
		if not InventoryService.IsTradeLocked(player) and InventoryService.CanFit(player, items) then
			for _, item in items do
				local leftover = InventoryService.AddItem(player, item)
				if leftover > 0 then
					log:warn("%s: world boss item %s did not fit after CanFit", player.Name, item.id)
				end
			end
		else
			task.spawn(mailItems, player, char.id, items, share)
		end
	end
	Analytics.custom(player, if won then "WorldBossReward" else "WorldBossConsolation", char.level)
	local listed = {}
	for _, item in items do
		table.insert(listed, { id = item.id, r = item.rarity, up = item.up, n = item.n })
	end
	-- S149b: the reward card (BossReward in its world boss form) instead of the S149 toast; S149c: with the share
	Net.Fire(player, "WorldBossReward", {
		boss = WorldBoss.def().id,
		exp = shownExp,
		gold = r.gold,
		items = listed,
		share = share.pct,
		f = share.f,
		failPhase = phase, -- audit lochy R01 P3: the consolation card ("phase 2 broken: 25 % of the EXP")
	})
	return listed
end

-- S149c: the reward of a winner who is gone (left the server, logged out, switched character): gold, the items and
-- the materials go by mail to the character that fought; the EXP and the named-item pity ride in the parcel
-- (`worldBoss`) and are applied the next time that character's mailbox is read (MailService, ApplyPending). The
-- occurrence id is the parcel's `once` key: one parcel per account and occurrence across all servers. Yields.
local function mailAbsent(who: Winner, share: Share, occId: string, phase: number?)
	local won = phase == nil
	local r = WorldBoss.reward(who.level, won, phase, share.f)
	local items: { Types.ItemInstance } = {}
	local dry: number = who.pity
	local namedId: string? = nil
	if won then
		items, dry, namedId = rollItems(who.level, who.class, share, who.pity, who.got)
	end
	local sent, err = MailService.Send(who.userId, {
		from = "system",
		subjectKey = "mail.subject.worldBossAbsent",
		args = shareArgs(share),
		gold = r.gold,
		items = items,
		charId = who.charId,
		once = occId,
		worldBoss = {
			occ = occId,
			exp = r.exp,
			named = won and dry == 0,
			namedId = namedId,
			fail = if won then nil else true,
		},
	})
	if sent then
		log:info("world boss reward of absent %s mailed (%s, %d items)", who.name, occId, #items)
	else
		log:warn("world boss reward of absent %s not mailed: %s", who.name, tostring(err))
	end
end

-- S149c: applies the EXP and the pity of world boss parcels (MailService, the first read of the character's mailbox
-- after they arrived): once per account and occurrence (account.worldBoss.last, as a reward here).
function WorldBossService.ApplyPending(
	player: Player,
	list: {
		{
			occ: string,
			exp: number,
			named: boolean,
			namedId: string?,
			fail: boolean?,
		}
	}
)
	local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not char then
		return
	end
	local total = 0
	for _, entry in list do
		if not WorldBoss.isForced(entry.occ) then
			PlayerStateService.Set(player, { "account", "worldBoss" }, { last = entry.occ })
		end
		local exp = math.max(0, math.floor(tonumber(entry.exp) or 0))
		if exp > 0 then
			LevelService.GiveExp(player, exp, "worldBoss")
			total += exp
		end
		-- audit lochy R01 P3: a consolation keeps the pity and is no rewarded fight
		if entry.fail ~= true then
			local dry = tonumber(char.worldBossPity) or 0
			PlayerStateService.Set(player, { "character", "worldBossPity" }, if entry.named then 0 else dry + 1)
			if type(entry.namedId) == "string" then
				addGot(player, entry.namedId)
			end
			QuestEvents.fire(player, "worldboss", { occId = entry.occ, bossId = WorldBoss.def().id })
			SeasonService.Add(player, "worldBoss")
		end
		Analytics.custom(player, "WorldBossRewardMailed", char.level)
	end
	Net.Fire(player, "Toast", "worldboss.pending", { exp = total }, "info")
end

-- Rewards every winner (the check and the account write without a yield between them): one still here with the same
-- character at once, S149c: one gone by mail (mailAbsent). Returns the participants and the rewarded, and the items
-- for the fight summary. Audit lochy R01 P3: `phase` set = the boss left in it (the consolation).
local function rewardAll(f: Fight, phase: number?): (number, number, { [Player]: { any } })
	if TestMode.active() then
		return 0, 0, {}
	end
	local per, total = contributions(f)
	local participants, rewarded = 0, 0
	local drops: { [Player]: { any } } = {}
	local count = 0
	for _, points in per do
		if points > 0 then
			count += 1
		end
	end
	for player, points in per do
		if points <= 0 then
			continue
		end
		participants += 1
		local who = f.who[player]
		if not who then
			continue
		end
		local share: Share = { pct = 100 * points / math.max(total, 1e-9), f = WorldBoss.factor(points, total, count) }
		local char: Types.CharacterData? = if player.Parent ~= nil and playing(player)
			then PlayerStateService.GetCharacter(player)
			else nil
		if not char or char.id ~= who.charId then
			-- S149c: gone: the level and the share decide, the account's claim is checked when the parcel is applied
			if WorldBoss.canReward(nil, who.level, points, total, f.occ.id) then
				rewarded += 1
				task.spawn(mailAbsent, who, share, f.occ.id, phase)
			end
			continue
		end
		local account = PlayerStateService.Get(player, { "account" })
		local ok, reason = WorldBoss.canReward(account, char.level, points, total, f.occ.id)
		if not ok then
			-- S149b: the card with the reason instead of the loot (level / share / claimed)
			Net.Fire(
				player,
				"WorldBossReward",
				{ boss = WorldBoss.def().id, reason = reason, level = WorldBoss.minLevel() }
			)
			continue
		end
		-- one reward per account and real occurrence: the id is written at once, before anything can yield
		if not f.forced then
			PlayerStateService.Set(player, { "account", "worldBoss" }, { last = f.occ.id })
		end
		local done, result = pcall(giveReward, player, char, share, phase)
		if done and phase ~= nil then
			rewarded += 1 -- the consolation: no rewarded fight (quests, season), no drops
		elseif done then
			rewarded += 1
			drops[player] = result
			-- S151: a rewarded world boss fight (achievements)
			QuestEvents.fire(player, "worldboss", { occId = f.occ.id, bossId = WorldBoss.def().id })
			-- S151c: the bestiary's drops seen
			local ids = {}
			for _, item in (if type(result) == "table" then result else {}) :: { any } do
				if type(item) == "table" and type(item.id) == "string" then
					table.insert(ids, item.id)
				end
			end
			QuestEvents.fire(player, "drop", { monsterId = WorldBoss.def().id, ids = ids })
			SeasonService.Add(player, "worldBoss") -- S152: a rewarded fight
		else
			log:error("world boss reward for %s failed: %s", player.Name, tostring(result))
		end
	end
	return participants, rewarded, drops
end

-- Start and end -----------------------------------------------------------------------------------------------

local function newFight(occ: Occurrence, forced: boolean): Fight
	-- fought here already, or already over when this server met it (a server started in the linger): no boss, no
	-- announcement, no marker
	local done = finished[occ.id] == true or now() >= occ.endsAt
	return {
		occ = occ,
		forced = forced,
		state = if done then "left" elseif now() < occ.startsAt then "warn" else "active",
		boss = nil,
		bossPhase = 1,
		centre = nil,
		helpers = {},
		bank = {},
		chars = {},
		who = {},
		fightId = nil,
		spawnedAt = nil,
		endedAt = nil,
		closed = done, -- fought here already (an admin occurrence took its place) or over: never again
		emptySince = nil,
		baseMaxHp = nil,
		baseChannelHp = nil,
		hpMul = 1,
		scaledPhase = 1,
		crowdLog = {},
	}
end

local function despawnHelpers(f: Fight)
	for monster in f.helpers do
		if monster.state ~= "dead" and monster.model.Parent ~= nil then
			MonsterService.Despawn(monster)
		end
	end
	f.helpers = {}
end

local function services(f: Fight): Boss.Services
	return {
		spawnCustom = MonsterService.SpawnCustom,
		spawnMonster = function(monsterId: string, level: number, at: CFrame, attributes: { [string]: any }?)
			local monster = MonsterService.SpawnAt(monsterId, "normal", level, at, nil, attributes)
			if monster then
				monster.noReward = true -- no loot and no EXP (CombatService)
				monster.home = f.centre
				f.helpers[monster] = true
				if f.fightId then
					FightLogService.BindEvent(f.fightId, monster)
				end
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
		fighters = fighters,
		position = function(player: Player): Vector3?
			local root = rootOf(player)
			return if root then root.Position else nil
		end,
		announce = function(key: string, args: { [string]: any }?)
			announceTo(fighters(), key, args)
		end,
		announceTo = function(players: { Player }, key: string, args: { [string]: any }?)
			announceTo(players, key, args)
		end,
		nameOf = function(player: Player): string
			local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
			return if char then char.name else player.DisplayName
		end,
	}
end

-- Puts the boss up (the map must be built). Returns whether it stands.
local function spawnBoss(f: Fight): boolean
	if f.boss or not WorldService.IsBuilt(Data.map) then
		return f.boss ~= nil
	end
	local def = WorldBoss.def()
	local spot = WorldBoss.spot()
	local ground = WorldService.FloorAt(Data.map, spot.x, spot.z)
	f.centre = ground
	f.fightId = FightLogService.Begin("worldboss", f.occ.id, nil, def.nameKey)
	local boss = Boss.new(def, CFrame.new(ground), services(f))
	local monster = boss.monster
	monster.leashRange = spot.r -- back to the centre when the target runs past the arena
	monster.reengage = spot.r * Data.reengage -- kurhan R07: hit on that way he turns back this near the middle
	monster.keepHp = true -- the open world: no healing on the way back (Entities/Monster.StartReturn)
	monster.home = ground
	f.boss = boss
	f.spawnedAt = now()
	rescale(f, boss) -- audit lochy R01 P3: the crowd's HP
	FightLogService.Bind(f.fightId, monster)
	AnnounceService.Server("worldboss.spawn", { boss = bossArg(), map = mapArg(), at = atArg() })
	log:info(
		"%s up for %s (%s), %d s to its leave",
		def.id,
		f.occ.id,
		if f.forced then "forced" else "scheduled",
		math.floor(f.occ.endsAt - now())
	)
	return true
end

-- The kill: rewards, the announcement, the summary.
local function win(f: Fight)
	local boss = f.boss
	f.state = "slain"
	f.endedAt = now()
	finished[f.occ.id] = true
	if boss then
		f.bossPhase = boss.phase
		boss:ClearMechanics() -- no mark left on a character (Boss.Step does not run after the kill)
	end
	f.boss = nil -- the corpse is MonsterService's
	despawnHelpers(f)
	local participants, rewarded, drops = rewardAll(f)
	local seconds = if f.spawnedAt then now() - f.spawnedAt else 0
	AnnounceService.Server("worldboss.slain", { boss = bossArg(), time = Time.format(seconds), players = participants })
	if f.fightId then
		-- S149b: the contribution points give every summary its place (FightStats.place)
		local per = contributions(f)
		FightLogService.End(f.fightId, "win", { drops = drops, points = per })
		f.fightId = nil
	end
	log:info("%s slain in %d s, %d participant(s), %d rewarded", f.occ.id, math.floor(seconds), participants, rewarded)
	publishAll()
end

-- The time ran out (or an admin stop with `silent`): the boss leaves in a burst of ice, the helpers vanish.
local function leave(f: Fight, silent: boolean?)
	local boss = f.boss
	f.state = "left"
	f.endedAt = now()
	finished[f.occ.id] = true
	if boss then
		f.bossPhase = boss.phase
		if boss:IsAlive() then
			local monster = boss.monster
			local def = WorldBoss.def()
			local stomp: any = nil
			for _, attack in def.attacks do
				if attack.id == "glacierStomp" then
					stomp = attack
				end
			end
			if stomp then
				-- an existing effect (the stomp's ring and shake), no new asset
				CombatService.MonsterBlow(
					monster,
					{ id = stomp.id, shape = stomp.shape, radius = stomp.radius, element = stomp.element } :: any,
					CFrame.new(monster:Position())
				)
			end
		end
		boss:Destroy()
		f.boss = nil
	end
	despawnHelpers(f)
	-- audit lochy R01 P3: the phases broken pay a consolation (never on an admin stop)
	if not silent and WorldBoss.failMul(f.bossPhase) > 0 then
		local participants, rewarded = rewardAll(f, f.bossPhase)
		log:info("%s left in phase %d: %d of %d consoled", f.occ.id, f.bossPhase, rewarded, participants)
	end
	if f.fightId then
		if silent then
			FightLogService.Drop(f.fightId)
		else
			local per = contributions(f)
			FightLogService.End(f.fightId, "fail", { points = per })
		end
		f.fightId = nil
	end
	if not silent then
		AnnounceService.Server("worldboss.left", { boss = bossArg() })
	end
	local _, total = contributions(f)
	log:info("%s %s, %d points", f.occ.id, if silent then "stopped" else "left", math.floor(total))
	publishAll()
end

-- Schedule ----------------------------------------------------------------------------------------------------

local function stepSchedule()
	if not ServerMode.isWorld() then
		return
	end
	local t = now()
	local from = lastSchedule or t
	lastSchedule = t
	local f = current
	if not (f and f.forced and not f.closed) then
		local occ = WorldBoss.occurrenceAt(t)
		if occ and not (f and f.occ.id == occ.id) then
			if f and bossAlive(f) then
				leave(f)
			end
			f = newFight(occ, false)
			current = f
			log:info("occurrence %s, starts in %d s", occ.id, math.floor(occ.startsAt - t))
		elseif not occ and f and not f.forced then
			if bossAlive(f) then
				leave(f)
			end
			current = nil
			f = nil
			publishAll()
		end
	end
	if not f then
		return
	end
	-- the warnings crossed since the last step (a server starting late never announces the missed ones)
	for _, before in Data.schedule.warn do
		local at = f.occ.startsAt - before
		if from < at and at <= t and t < f.occ.startsAt then
			AnnounceService.Server("worldboss.warn", {
				boss = bossArg(),
				minutes = math.floor(before / 60 + 0.5),
				map = mapArg(),
				at = atArg(),
				level = WorldBoss.minLevel(),
			})
		end
	end
	if f.state == "warn" and t >= f.occ.startsAt then
		f.state = "active"
	end
	if f.state == "warn" or f.state == "active" then
		sampleCrowd(f) -- audit lochy R01 P3
	end
	if f.state == "active" then
		if t >= f.occ.endsAt then
			leave(f)
		elseif not f.boss then
			spawnBoss(f)
		else
			-- audit lochy R01 P3: an untouched boss follows the crowd gathering round him
			local boss = f.boss :: Boss.Boss
			if boss:IsAlive() and boss:HpFraction() >= 0.999 then
				rescale(f, boss)
			end
		end
	end
	if
		(f.state == "slain" or f.state == "left")
		and not f.closed
		and f.endedAt
		and t >= f.endedAt + Data.schedule.linger
	then
		f.closed = true
		if f.forced then
			current = nil
		end
		publishAll()
	end
end

-- Audit R01 ("five never win"): a boss whose circle stood empty for a while heals (Data/WorldBoss.emptyHeal).
local function healAlone(f: Fight, boss: Boss.Boss)
	if #fighters() > 0 then
		f.emptySince = nil
		return
	end
	local t = os.clock()
	local since = f.emptySince
	if not since then
		f.emptySince = t
		return
	end
	local share = WorldBoss.emptyHeal(t - since, BOSS_STEP)
	local monster = boss.monster
	if share <= 0 or monster.hp >= monster.stats.maxHp then
		return
	end
	monster.hp = math.min(monster.stats.maxHp, monster.hp + math.max(1, math.floor(monster.stats.maxHp * share)))
	monster.model:SetAttribute("Hp", monster.hp)
end

local function stepBoss()
	local f = current
	local boss = if f then f.boss else nil
	if not f or not boss or f.state ~= "active" then
		return
	end
	if not boss:IsAlive() then
		win(f)
		return
	end
	boss:Step(os.clock())
	-- audit lochy R01 P3: a new phase counts the crowd again
	if boss.phase ~= f.scaledPhase then
		rescale(f, boss)
	end
	healAlone(f, boss)
	for monster in f.helpers do
		if monster.state == "dead" or monster.model.Parent == nil then
			f.helpers[monster] = nil
		end
	end
end

-- Blocks world events (S101) in [startsAt - warn[2], endsAt] of every occurrence (and a forced one); audit R01 P8:
-- an occurrence that already ended here (killed or gone, `finished`) frees the rest of its window
-- (Logic/EventCalendar.bossBlocks, the same rule as the HUD's calendar).
local function blocks(from: number, to: number): boolean
	local s = Data.schedule
	local near = s.warn[#s.warn] or 0
	if EventCalendar.bossBlocks(from, to, finished) then
		return true
	end
	local f = current
	if f and f.forced and not f.closed and (f.state == "warn" or f.state == "active") then
		return f.occ.startsAt - near < to and f.occ.endsAt > from
	end
	return false
end

-- Admin (/worldboss) -------------------------------------------------------------------------------------------

export type Info = {
	id: string?,
	state: string,
	hp: number?,
	phase: number?,
	timeLeft: number?,
	participants: number,
	top: { { name: string, points: number, ok: boolean } },
	nextId: string,
	nextIn: number,
}

function WorldBossService.Info(): Info
	local t = now()
	local nextOcc = WorldBoss.next(t)
	local f = current
	local info: Info = {
		id = nil,
		state = "none",
		participants = 0,
		top = {},
		nextId = nextOcc.id,
		nextIn = math.max(0, nextOcc.startsAt - t),
	}
	if not f then
		return info
	end
	info.id = f.occ.id
	info.state = f.state
	local boss = f.boss
	if boss and boss:IsAlive() then
		info.hp = math.floor(boss:HpFraction() * 1000 + 0.5) / 10
		info.phase = boss.phase
	end
	info.timeLeft = math.max(0, (if f.state == "warn" then f.occ.startsAt else f.occ.endsAt) - t)
	local per, total = contributions(f)
	local rows = {}
	for player, points in per do
		local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
		local ok = false
		if char then
			ok = WorldBoss.canReward(PlayerStateService.Get(player, { "account" }), char.level, points, total, f.occ.id)
		end
		table.insert(rows, { name = if char then char.name else player.Name, points = math.floor(points), ok = ok })
	end
	table.sort(rows, function(a, b): boolean
		return a.points > b.points
	end)
	info.participants = #rows
	for i = 1, math.min(5, #rows) do
		table.insert(info.top, rows[i])
	end
	return info
end

-- /worldboss start [now]: an admin occurrence on this server ("wbforce<n>", never a real occurrence's reward); with
-- `immediate` the boss stands at once, else after the last warning (2 min).
function WorldBossService.Force(immediate: boolean): (boolean, string?)
	if not ServerMode.isWorld() then
		return false, "admin.worldboss.notWorld"
	end
	local f = current
	if f and bossAlive(f) then
		return false, "admin.worldboss.busy"
	end
	forcedCount += 1
	local s = Data.schedule
	local startsAt = now() + (if immediate then 0 else (s.warn[#s.warn] or 0))
	local occ = WorldBoss.forced(forcedCount, startsAt)
	local fight = newFight(occ, true)
	current = fight
	if not immediate then
		AnnounceService.Server("worldboss.warn", {
			boss = bossArg(),
			minutes = math.floor((s.warn[#s.warn] or 0) / 60 + 0.5),
			map = mapArg(),
			at = atArg(),
			level = WorldBoss.minLevel(),
		})
	end
	lastSchedule = now() -- the warning above counts as crossed: stepSchedule must not announce it again
	stepSchedule()
	publishAll()
	return true, occ.id
end

-- /worldboss stop: the boss goes without rewards (no announcement); a real occurrence stays used on this server.
function WorldBossService.Stop(): boolean
	local f = current
	if not f or f.closed or (f.state ~= "warn" and f.state ~= "active") then
		return false
	end
	leave(f, true)
	f.closed = true
	if f.forced then
		current = nil
	end
	publishAll()
	return true
end

-- /boss cast: the standing world boss, or nil.
function WorldBossService.Standing(): Boss.Boss?
	local boss = if current then current.boss else nil
	return if boss and boss:IsAlive() then boss else nil
end

-- /worldboss hp <pct>: sets the boss's HP (1-100 % of the max).
function WorldBossService.SetHp(pct: number): boolean
	local f = current
	local boss = if f then f.boss else nil
	if not boss or not boss:IsAlive() then
		return false
	end
	local monster = boss.monster
	monster.hp = math.max(1, math.floor(monster.stats.maxHp * math.clamp(pct, 1, 100) / 100))
	monster.model:SetAttribute("Hp", monster.hp)
	return true
end

-- /worldboss phase <n>: forces a phase (HP just under its threshold, like DungeonService.ForcePhase).
function WorldBossService.SetPhase(phase: number): boolean
	local f = current
	local boss = if f then f.boss else nil
	if not boss or not boss:IsAlive() then
		return false
	end
	boss:ForcePhase(phase)
	return true
end

-- "Join the fight" (audit R01 P1) ------------------------------------------------------------------------------

-- WorldBossJoin: (ok, key?). ok with a key = stay here (this server holds the most: the client guides to the barrow);
-- ok without one = the teleport started (the character is saved first, Arena/Transfer.toServer).
local function join(player: Player): (boolean, string?)
	local char: Types.CharacterData? = if playing(player) then PlayerStateService.GetCharacter(player) else nil
	if not char then
		return false, "error.wrongPhase"
	end
	if char.level < WorldBoss.minLevel() then
		return false, "worldboss.join.level"
	end
	local f = current
	if not gatherOcc(f) then
		return false, "worldboss.join.closed"
	end
	if isStudio() then
		return false, "worldboss.join.studio"
	end
	local block = UseGuards.first(player, UseBlocks.LISTS.friendJoin)
	if block then
		return false, UseBlocks.key("friendJoin", block)
	end
	local until_ = joinCooldown[player]
	if Transfer.busy(player) or (until_ and os.clock() < until_) then
		return false, "worldboss.join.busy"
	end
	local target = gatherTarget(f)
	if not target then
		return true, "worldboss.join.here"
	end
	joinCooldown[player] = os.clock() + Gather.Data.cooldown
	Gather.sent(target)
	local occId = (f :: Fight).occ.id
	local ok, err = pcall(function()
		Transfer.toServer(player, target.j, { via = "worldBoss", occ = occId }, function(result: string)
			if player.Parent ~= nil then
				local key = if result == "GameFull"
					then "worldboss.join.full"
					elseif result == "GameNotFound" or result == "GameEnded" then "worldboss.join.gone"
					else "worldboss.join.failed"
				Net.Fire(player, "Toast", key, nil, "error")
			end
		end)
	end)
	if not ok then
		log:warn("world boss join of %s failed: %s", player.Name, tostring(err))
		return false, "worldboss.join.failed"
	end
	Analytics.custom(player, "WorldBossJoin", target.n)
	return true, nil
end

-- An arrival through "Join the fight" (TeleportData via = "worldBoss") lands in the barrow's vestibule while that
-- occurrence still runs here; once per session.
local function onArrival(player: Player)
	if arrived[player] then
		return
	end
	arrived[player] = true
	local ok, joinData = pcall(function()
		return player:GetJoinData()
	end)
	local data: any = if ok and type(joinData) == "table" then (joinData :: any).TeleportData else nil
	if type(data) ~= "table" or data.via ~= "worldBoss" then
		return
	end
	local f = current
	if not f or f.closed or f.occ.id ~= data.occ or (f.state ~= "warn" and f.state ~= "active") then
		return
	end
	if not TravelService or not WorldService.IsBuilt(Data.map) then
		return
	end
	-- the model first (CharacterEntered comes before it stands)
	local deadline = os.clock() + 15
	while player.Parent ~= nil and not player.Character and os.clock() < deadline do
		task.wait(0.5)
	end
	task.wait(1)
	if player.Parent == nil or not player.Character or not playing(player) then
		return
	end
	local spot = WorldBoss.spot()
	local x, z = WorldBoss.antechamberAt(spot)
	local ground = WorldService.FloorAt(Data.map, x, z)
	local centre = WorldService.FloorAt(Data.map, spot.x, spot.z)
	local at = CFrame.lookAt(ground + Vector3.new(0, 3, 0), Vector3.new(centre.X, ground.Y + 3, centre.Z))
	TravelService.TeleportToMap(player, Data.map, at)
	Net.Fire(player, "Toast", "worldboss.join.arrived", nil, "info")
end

-- The fight right now (tests of other services, S149b's HUD helpers).
function WorldBossService.Current(): Fight?
	return current
end

function WorldBossService.Init(registry)
	SeasonService = registry.Get("SeasonService")
	TravelService = registry.Get("TravelService")
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	ZoneService = registry.Get("ZoneService")
	WorldService = registry.Get("WorldService")
	MonsterService = registry.Get("MonsterService")
	CombatService = registry.Get("CombatService")
	ResourceService = registry.Get("ResourceService")
	StatusEffectService = registry.Get("StatusEffectService")
	StatService = registry.Get("StatService")
	LevelService = registry.Get("LevelService")
	InventoryService = registry.Get("InventoryService")
	MailService = registry.Get("MailService")
	LootService = registry.Get("LootService")
	AnnounceService = registry.Get("AnnounceService")
	WorldEventService = registry.Get("WorldEventService")
	FightLogService = registry.Get("FightLogService")
	PvpService = registry.Get("PvpService")
end

function WorldBossService.Start()
	if not ServerMode.isWorld() then
		log:info("not a world server: no world boss here")
		return
	end
	-- one big event at a time: no Invasion or Champion in the boss's window
	WorldEventService.AddBlocker(blocks, "worldboss.name")
	-- no PvP in the circle while the boss lives (either side inside)
	PvpService.AddFightRule(function(attacker: Player, target: Player): string?
		-- S156: the vestibule is free of PvP at every hour, the circle while the boss lives (audit lochy R01 P8: and
		-- the linger after the kill)
		local alive = circleSafe(current)
		local spot = WorldBoss.spot()
		for _, player in { attacker, target } do
			local x, z = relative(player)
			if x and z and WorldBoss.pvpSafe(spot, x, z, alive) then
				return "pvp.deny.worldBoss"
			end
		end
		return nil
	end)
	-- S134d (Logic/UseBlocks): Auto Hunt stops in the circle of a living world boss (like a world event's radius)
	UseGuards.register("worldEvent", function(player: Player): boolean
		return bossAlive(current) and inArena(player)
	end, "WorldBossService")
	-- S150 (Logic/UseBlocks friendJoin): no teleport to a friend's server from the circle of a living world boss
	UseGuards.register("worldBoss", function(player: Player): boolean
		return bossAlive(current) and inArena(player)
	end, "WorldBossService")
	CombatService.MonsterDamaged:Connect(function(monster: any, player: Player, dealt: number)
		local f = current
		local boss = if f then f.boss else nil
		-- the killing blow counts too (the boss may already be dead when its damage is booked)
		if f and boss and f.state == "active" and (monster == boss.monster or f.helpers[monster]) then
			bankAdd(f, player, "dmg", dealt)
		end
	end)
	ResourceService.Healed:Connect(function(target: Player, amount: number, source: Player?, kind: string)
		local f = current
		if f and source and fighting(f) and inArena(target) then
			bankAdd(f, source, if kind == "shield" then "shield" else "heal", amount)
		end
	end)
	StatusEffectService.Intercepted:Connect(function(guard: Player, target: Player, moved: number)
		local f = current
		if f and fighting(f) and inArena(target) then
			bankAdd(f, guard, "intercept", moved)
		end
	end)
	-- audit lochy R01 P2: the boss's blows on the player he fights (the tank) count (Data/WorldBoss.share.takenMul)
	ResourceService.Damaged:Connect(function(player: Player, amount: number, _source: string, attacker: any?)
		local f = current
		local boss = if f then f.boss else nil
		if f and boss and fighting(f) and attacker == boss.monster and boss.monster.target == player then
			if inArena(player) then
				bankAdd(f, player, "taken", amount)
			end
		end
	end)
	-- audit lochy R01 P5: the seal turns into a named item from the items' level
	InventoryService.UseHandlers.seal = useSeal
	CharacterService.CharacterEntered:Connect(function(player: Player)
		lastSent[player] = nil
		barSent[player] = nil
		task.spawn(onArrival, player)
	end)
	-- audit R01 P1: the gathering across servers and "Join the fight"
	subscribeGather()
	Net.Handle("WorldBossJoin", join)
	PlayerStateService.Ready:Connect(function(player: Player)
		lastSent[player] = nil
	end)
	Players.PlayerRemoving:Connect(function(player)
		lastSent[player] = nil
		barSent[player] = nil
		joinCooldown[player] = nil
		arrived[player] = nil
	end)
	local bossClock, scheduleClock = 0, SCHEDULE_STEP
	RunService.Heartbeat:Connect(function(dt)
		bossClock += dt
		scheduleClock += dt
		if bossClock >= BOSS_STEP then
			bossClock = 0
			local ok, err = pcall(function()
				stepBoss()
			end)
			if not ok then
				log:error("world boss step failed: %s", tostring(err))
			end
		end
		if scheduleClock >= SCHEDULE_STEP then
			scheduleClock = 0
			local ok, err = pcall(function()
				stepSchedule()
				stepGather()
			end)
			if not ok then
				log:error("world boss schedule failed: %s", tostring(err))
			end
		end
		if os.clock() - lastPublish >= Data.publishEvery then
			local ok, err = pcall(function()
				publishAll()
			end)
			if not ok then
				log:error("world boss publish failed: %s", tostring(err))
			end
		end
	end)
	log:info("world boss %s on %s, next %s", Data.boss, Data.map, WorldBoss.next(now()).id)
end

return WorldBossService
