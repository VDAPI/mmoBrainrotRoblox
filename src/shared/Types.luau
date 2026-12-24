--!strict
-- Shared data types. Persistent tables use string keys only (DataStore JSON and RemoteEvent
-- serialization both break on sparse numeric arrays), see docs/DECYZJE.md S01.

export type ClassId = "Warrior" | "Hunter" | "Mage" | "Cleric"
export type StatId = "str" | "dex" | "int" | "vit"
export type ResourceId = "mana" | "energy"
export type Slot =
	"weapon"
	| "offhand"
	| "helmet"
	| "armor"
	| "gloves"
	| "boots"
	| "necklace"
	| "ring1"
	| "ring2"
	| "talisman"
	| "backpack"

export type Bonus = { stat: string, v: number }

export type ItemInstance = {
	uid: string,
	id: string,
	rarity: number, -- S30: 1 Common, 2 Unique, 3 Heroic, 4 Legendary, 5 Mythic (Data/Rarities)
	ilvl: number,
	bonuses: { Bonus },
	up: number, -- upgrade level 0..9
	bound: boolean,
	n: number, -- stack size (1 for non-stackables)
	el: string?, -- element of a mage weapon ("fire" | "ice" | "lightning"), S18
	locked: boolean?, -- protected from selling and dismantling (S20)
	rv: number?, -- S30: rarity format version (2 = new ladder; Rarities.upgradeItem)
	fx: { string }?, -- S134g: item effect ids (Data/ItemEffects), Legendary 1, Mythic 2
	-- S134j: bonus reroll state: i = index in bonuses of the only rerollable line (set by the first reroll), n = rerolls
	-- done (cost growth); read only through Logic/Reroll.state
	rr: { i: number, n: number }?,
	-- S134k: bought for Hunter's Marks (the Huntmaster's shop): merchants pay nothing for it (ItemValue.canSell), it
	-- stacks only with the same (Inventory.canMerge)
	ns: boolean?,
	-- Owner 2026-12-11: bound for good by its source (a reward, a currency shop, the premium shops: Binding.LOCKED_SOURCES);
	-- the Scroll of Unbinding refuses it (Binding.canUnbind)
	bl: boolean?,
	-- Owner 2026-12-11: made at the smith (BlacksmithService); dismantling it gives no Legend Core back (Logic/Dismantle)
	cr: boolean?,
	-- S154: the look worn (Logic/Transmog key; absent = the item's own look). Only the look: read through
	-- Transmog.current / displayDef, never by stats, requirements or the weapon pool
	tm: string?,
	-- Owner 2026-11-01, an everlasting stone: the map it is set to for good (the Everlasting Map Stone, TravelService) and
	-- when it is ready again (os.time, 30 minutes after each use, each stone its own)
	at: string?,
	cd: number?,
	-- Owner 2026-12-09, the Everlasting Map Stone: its place on the map `at` (Logic/StonePlaces id) and, for the spot its
	-- owner stood on ("here"), that spot (map-relative feet, yaw in degrees)
	pl: string?,
	sp: { x: number, y: number, z: number, r: number }?,
}

export type Stats = { str: number, dex: number, int: number, vit: number }

-- S68: where the cap of an item line or trait is enforced (TooltipModel.capValue): "stat" = Data/Stats cap,
-- "combat" = Data/Combat[key], "category" = Data/BuffCategories.caps[key], "luck" = Data/Luck[key].
export type CapRef = { source: "stat" | "combat" | "category" | "luck", key: string }

export type Location = { map: string, x: number, y: number, z: number }

export type PotionBar = { hp: string?, mana: string?, energy: string? }

-- S27: an active side quest in the save. `progress` per objective (dense list), `used` anchors already counted by
-- `use` objectives, `choice` the rolled reward items (rolled once, when the quest is complete).
export type SideEntry = {
	progress: { number },
	used: { string },
	choice: { ItemInstance }?,
}

-- S56 (ROZWOJ 3.2): the active build set's path state (filled from S57 on). S138 (DESIGN-18 §7): no main path, so the
-- old fields `main` and `freeUsed` are gone (Logic/Paths.clampToLevel / cleanSet drop them on load).
export type PathState = {
	nodes: { [string]: number }, -- nodeId -> rank
	bp: { [string]: "a" | "b" }, -- "<skillId>:<5|10>" -> option; same shape as Logic/Skills.Choices
	-- Drzewka 2.0 (docs/zespol/drzewka/KONTRAKT.md §4; only classes whose Data/Paths file is a TreeDef): the direction
	-- (Logic/Paths.mainOf), its main branch (short id, Logic/Paths.branchOf) and the touched direction
	dir: string?,
	branch: string?,
	touch: string?,
}
-- S137 (DESIGN-18 §9): bought skill ranks per weapon pool (a missing entry = 0).
export type PoolRanks = { [string]: { [string]: number } }
-- S58; S137 (DESIGN-18 §9): a set also carries the skill ranks of every pool, the bars of the pools other than
-- barPool (whose bar is `hotbar`), the free full reset and the pool version the ranks were counted with.
export type BuildSet = {
	path: PathState,
	stats: Stats,
	statPoints: number,
	hotbar: { [string]: string },
	ranks: PoolRanks,
	bars: { [string]: { [string]: string } },
	barPool: string?,
	respecFree: boolean,
	poolsVersion: number,
	-- audit przedmioty-ekwipunek P7: the uids of the weapon and off-hand worn when the set was left (put on again by a
	-- switch back, EquipmentService.EquipGear); nil = none remembered
	gear: { weapon: string?, offhand: string? }?,
}
-- start-R02: `loan` = a mount lent by the level 10 gift (Data/Tutorial.GIFTS loan), ridden before Config.Mount.minLevel
-- for `left` more seconds of play (Logic/Mounts.loanView); nil in older saves and once it is given back.
export type MountLoan = { id: string, left: number }
-- S96: mounts of a character (Data/Mounts ids; lvl 1..Config.Mount.maxLevel). Owner 2026-12-15 (tiers): `cond` =
-- Condition toward the next level; `daily` = today's (UTC day) Condition from riding and oats fed; `pity` = boss kills
-- without that boss's mount; `refund` = what the tier migration still owes (MountService pays it on entering);
-- `v` = 2 once the levels follow the tiers (Logic/Mounts.migrateState).
export type MountEntry = { lvl: number, cond: number? }
export type MountDaily = { day: number, ride: number, oats: number }
export type MountRefund = { gold: number, materials: { [string]: number } }
export type MountState = {
	owned: { [string]: MountEntry },
	active: string?,
	riding: boolean,
	v: number?,
	daily: MountDaily?,
	pity: { [string]: number }?,
	refund: MountRefund?,
	loan: MountLoan?,
}

-- S125: the character's weekly EXP (Logic/Leaderboard.addWeekly).
-- owner 2026-12-13: `lv` = levels gained this week (a fraction; nil in older states), `b` no longer used
export type ExpWeek = { week: number, exp: number, b: number, lv: number? } -- S125, unused since powroty/rankingi
-- powroty/rankingi 2026-12-15: Logic/WeekPoints.State (kept here so Types needs no Logic require)
export type WeekPts = {
	w: number,
	p: number,
	day: number,
	dp: number,
	at: number,
	got: number,
	pw: number,
	pp: number,
	top: number,
	seen: number,
}

-- S155: the hands-on tutorial (Logic/Tutorial): the current step (1-based), finished, skipped, the level reward taken,
-- and the later steps already done (counted when their turn comes).
export type TutorialState = {
	step: number,
	done: boolean,
	skipped: boolean,
	reward: boolean,
	-- S155b: the first valuable drop given (Data/Tutorial.FIRST_DROP); nil in older saves (Tutorial.sanitize decides,
	-- deliberately not in the AccountSchema template so reconcile does not fill it)
	drop: boolean?,
	pending: { [string]: boolean }?,
	-- owner 2026-12-10: the highest level whose gift (Data/Tutorial.GIFTS) is settled; nil in older saves (the server
	-- sets the level then), likewise not in the AccountSchema template
	gifts: number?,
}

-- S129: the character's Blood Moon (Logic/BloodMoon): the occurrence id ("" = none), points, kills per victim key
-- ("<userId>_<slot>"), points per region, the time of the last point (ranking tie-break) and whether it was settled.
export type BloodMoonState = {
	id: string,
	points: number,
	kills: { [string]: number },
	regions: { [string]: number },
	at: number,
	paid: boolean,
}

-- S130: the character's Champion's Tournament (Logic/Tourney): the current signup (also in MemoryStore; cleared once
-- that tournament is over), tournaments played (seeded and showed up), titles won and the best place (0 = none yet).
-- 2026-12-15 turniej_wdr: `here` = "I'm here" confirmed on Saturday (only the confirmed are invited).
export type TourneyState = {
	signed: { id: string, bracket: string, here: boolean? }?,
	played: number,
	won: number,
	best: number,
}

-- S130: the runtime branch `tourney` (TourneyService; never saved). `live` exists only on the server that runs a
-- bracket (a tournament server, or a world server in the local mode): the bracket view (Logic/Bracket.view) and
-- the player's own state in it.
export type TourneyClient = {
	mode: string?, -- "global" | "local" | nil (not decided yet)
	phase: string, -- Logic/Tourney Phase
	startAt: number,
	id: string,
	server: string, -- Arena/ServerMode of this server ("world" | "arena" | "tournament")
	test: boolean?, -- an admin test tournament (/tourney open) runs here
	signed: { bracket: string, here: boolean? }?,
	invite: { expiresAt: number, range: string }?, -- range: the group's (a merged one: "20–59")
	-- 2026-12-15 turniej_wdr: the signups of the player's bracket (when read), the live semifinals and finals of every
	-- bracket while the tournament runs (b = lead bracket, m = match, r = "semi" | "final", a / z = the names,
	-- w = the winner, sc = "2:1", g = the range, watch = a seat can be had on its tournament server)
	count: number?,
	watch: {
		{
			b: string,
			m: number,
			r: string,
			a: string,
			z: string,
			w: string?,
			sc: string?,
			g: string,
			watch: boolean,
		}
	}?,
	live: {
		bracket: string,
		range: string,
		view: any,
		me: {
			place: number?,
			field: number?,
			at: number?,
			state: string, -- "waiting" | "called" | "fighting" | "out" | "champion" | "spectator"
		},
		endsAt: number?, -- the server time everybody goes home (after the final)
	}?,
}

-- Shop audit 2026-12-15 (Logic/ShopSell): an item sold to a trader, bought back for `price` within 24 h of `at`
-- (os.time); and a purchase (`price` for all `n`) returned for the full price within 5 minutes.
export type SoldEntry = { item: ItemInstance, price: number, at: number, batch: boolean? } -- batch: the latest quick sale
export type BoughtEntry = { uid: string, id: string, n: number, price: number, at: number }

export type CharacterData = {
	id: string,
	name: string,
	class: ClassId,
	level: number,
	exp: number,
	stats: Stats,
	statPoints: number,
	hotbar: { [string]: string }, -- "1".."8" -> skillId, the bar of barPool (S137)
	path: PathState,
	-- S137 (DESIGN-18 §9, Logic/SkillPoints): the active set's bought ranks per weapon pool, the bars of the other pools,
	-- whose bar `hotbar` is, the free full reset (migration 12, a new pool version) and the pool version of the ranks
	ranks: PoolRanks,
	bars: { [string]: { [string]: string } },
	barPool: string,
	respecFree: boolean,
	poolsVersion: number,
	buildSlot: number, -- 1 | 2 (S58)
	-- audyt postac-okno P4 (2026-12-15): stat points go by the plan on level-up (nil: no choice yet,
	-- Logic/CharacterPower.autoStats)
	autoStats: boolean?,
	buildOther: BuildSet?,
	-- Drzewka 2.0 (KONTRAKT §5): classId -> TreeDef.version the nodes were bought with (nil = none yet)
	treeVersion: { [string]: number }?,
	reworkNotice: boolean, -- S56: show "Rozwój postaci się zmienił" once
	autoSkills: { string }?, -- walka-A: skills Auto Hunt casts by itself (marked "A" on the bar, at most 3)
	potionBar: PotionBar,
	equipment: { [string]: ItemInstance }, -- Slot -> item
	inventory: { [string]: ItemInstance }, -- "1".."N" -> item
	gold: number,
	-- AUD-sklep (2026-12-15): gold of the Dragon Shop gold packs still in the purse (Logic/PaidGold; nil = none, no
	-- migration): it may not go to another player while PolicyService forbids trading paid items
	paidGold: number?,
	location: Location,
	hp: number,
	mana: number,
	energy: number,
	blessing: { id: string, expiresAt: number }?,
	-- ALCH-1: the weapon oil beside the blessing (Data/Blessings.OILS, OilService): family and Clock expiry; nil = none
	-- (no migration)
	oil: { family: string, expiresAt: number }?,
	-- Kaplan A I1 (Loaded Dice, behaviour rollFavorite): the die face the player chose (a face name; nil = none)
	diceFace: string?,
	-- S30: boss kills today (UTC day `day`, `n` kills) and pity counters (kills without a Legendary / Mythic).
	bossRuns: { [string]: BossRun },
	bossPity: { [string]: BossPity },
	-- Lochy R01 (audit "bramy" P3): bosses this character has fought at least once (boss id -> true; nil = none, no
	-- migration): the arrival's camera flight and the gate's big card only before the first fight
	bossSeen: { [string]: boolean }?,
	-- S149c: rewarded world boss fights since the last named item of the world boss (nil = 0, Logic/WorldBoss.rollNamed)
	worldBossPity: number?,
	-- audit lochy R01: the world boss's named items this character got (no duplicate while the class's other one is
	-- missing, Logic/WorldBoss.namedLeft; nil = none)
	worldBossGot: { string }?,
	-- S159w: the wandering merchant's purchases of one visit (Logic/WanderingMerchant.Bought; nil = none yet)
	wanderer: { visit: number, counts: { [string]: number } }?,
	-- ALCH-1: `n` = the order's size (Data/Recipes.ORDER_SIZES; nil = 1, older orders), cost, time and result x n
	alchemy: { { recipeId: string, readyAt: number, n: number? } },
	-- alchemia: kociol (2026-12-15): the Cauldron of Experiments (Logic/Experiment.State): found pages (recipe id -> UTC
	-- day), active Strange Potion effects (id -> Clock end), UTC day of the first brew, brews; reconcile + sanitize on load
	cauldron: { found: { [string]: number }, fx: { [string]: number }, since: number, brews: number },
	-- S11: main = the accepted story quest, daily = contracts.
	quests: {
		-- S102: `used` = anchors already counted by the `use` objectives of the active story quest (nil = none)
		-- Q-nagrody: `choice` = the rolled reward items of a story quest with reward.choice (rolled once it is complete)
		main: { id: string, progress: { number }, used: { string }?, choice: { ItemInstance }? }?,
		-- number of story quests before the next one in `Main.list` order; derived from `mainLast` / `main` on load
		-- (S102)
		mainDone: number,
		-- S102: id of the last story quest handed in; mainDone is recomputed from it on every load (Logic/StoryProgress),
		-- so story insertions (S103–S105) need no migration
		mainLast: string?,
		-- S102: story cutscenes (Data/Cutscenes): false = queued to watch, true = watched or skipped; no key = never
		-- triggered
		scenes: { [string]: boolean },
		-- S159: swaps = free rerolls used today (Data/Quests/Daily.REROLLS / REROLLS_BOARD), bonus = the set bonus taken
		-- (powroty: the Daily Chest; both optional: a list of an older day has neither)
		daily: { day: number, list: { any }, rerolls: number, swaps: number?, bonus: boolean? },
		-- S98: weekly contracts (week = Logic/Time.weekNumber, list like daily) and the week's boss contract (nil = no
		-- boss open to the character or the week not rolled yet).
		weekly: {
			week: number,
			list: { any },
			rerolls: number,
			boss: { boss: string, progress: number, claimed: boolean }?,
			bonus: boolean?, -- S159: the weekly set bonus taken (powroty: the weekly chest)
			swaps: number?, -- powroty: free swaps used this week (Data/Quests/Weekly.REROLLS)
		},
		-- S99: hunting contracts (Data/Quests/Contracts). S134k (migration 11, Logic/Contracts.State): done = every
		-- contract up to it handed in, extra = handed in out of order, active = taken ones (several at once), marks =
		-- Hunter's Marks, auto = a level up takes the new level's contract, shopWeek = the Huntmaster's weekly counter
		contract: {
			done: number,
			extra: { number },
			active: { { level: number, progress: { number } } },
			marks: number,
			auto: boolean,
			shopWeek: { week: number, counts: { [string]: number } },
		},
		-- S27: side quests. active[id] = progress per objective, anchors already used, the rolled reward choice;
		-- done[id] = true once handed in.
		-- S98: every quest taken at an NPC (side arcs incl. the S96 stable arc, boss) keyed by id; Data/Quests.npcQuest
		-- resolves it
		side: {
			active: { [string]: SideEntry },
			done: { [string]: boolean },
		},
		-- S101b: dialogue answers, kept for good (Logic/Dialogue, recall): quest id -> answer id
		said: { [string]: string },
		-- Q-fundament (Logic/QuestFocus): the led quest ("Prowadź") and the followed ones ("Śledź") as quest keys; nil =
		-- the story led and nothing else followed (no migration, QuestFocus.read cleans it)
		focus: { lead: string?, follow: { string }? }?,
		-- Q-dziennik: when each story / side / boss quest was first handed in (quest id -> unix seconds), for the
		-- journal's chronicle; written on hand-in only (no migration: older hand-ins have no date)
		chronicle: { [string]: number }?,
	},
	guildId: string?,
	-- S159g: guild EXP earned on the UTC day `day` (`today`, capped by Data/GuildProgress.Rules.dailyCap) and the weekly
	-- goal rewards taken in week `week` (goal id -> true). Logic/GuildProgress; no migration, reconcile
	guildWork: { day: number, today: number, week: number, claimed: { [string]: boolean } },
	-- 2026-12-15 (audyt-spolecznosc guild members P1): requests to join waiting in guilds (guild id -> os.time asked;
	-- at most Config.GuildRecruit.askMax) and the one-time "join a guild" hint (true = shown)
	guildAsks: { [string]: number }?,
	guildHint: boolean?,
	-- S132 (DESIGN-17 §9a): face, skin and hair of the creator (Data/ClassLooks ids) and the one free look change
	look: { face: string, skin: string, hair: string },
	lookFree: boolean,
	-- Owner 2026-12-10: the Monk of Oblivion's EXP freeze (Logic/ExpFreeze; nil = off, no migration) and the unix time of
	-- the last level down there (its cooldown; nil = never)
	expFrozen: boolean?, -- the old switch (2026-12-10): true = frozen until unfrozen at the monk
	expFrozenUntil: number?, -- owner 2026-12-11: Util/Clock seconds the bought freeze ends at
	-- owner 2026-12-15 (fishing, Logic/Angler.State; nil = nothing yet, no migration): rod id -> upgrade level, the UTC
	-- day of `shards` and the rare-material shards fished that day
	angler: { plus: { [string]: number }?, day: number?, shards: number?, orders: any? }?,
	-- owner 2026-12-16 (lowienie-R02): the Fish Atlas, species -> count and record kilograms (Logic/FishAtlas)
	fishAtlas: { [string]: { n: number, kg: number? } }?,
	levelDownAt: number?, -- unused since owner 2026-12-12 removed the level down (kept for old saves)
	reached100At: number?, -- S124: os.time() when the character reached Config.MaxLevel (leaderboard tie-break, Hall of Fame)
	lbHidden: boolean?, -- S124: test / staff character left out of every leaderboard (/lb hide)
	-- S125: EXP gained in the UTC week `week` (Logic/Time.weekNumber) from Data/Leaderboards.WEEK_SOURCES; `b` = bracket
	-- index of the last ranking write, 0 = never written
	expWeek: ExpWeek,
	-- S125: timed titles, title id -> unix time until which it is unlocked (weekly ranking; S129 Blood Moon, S130
	-- tournament). Expired entries are removed on entering the world.
	timedTitles: { [string]: number },
	-- S129: the last Blood Moon the character took part in (no migration, reconcile)
	bloodMoon: BloodMoonState,
	-- S130: the Champion's Tournament (no migration, reconcile)
	tourney: TourneyState,
	auctions: { [string]: boolean }, -- S13: ids of this character's auction listings
	guideDone: boolean, -- S14: the HUD guide was shown (or skipped). S155: legacy, read by nothing
	-- S155: the hands-on tutorial (Logic/Tutorial.State: step, done, skipped, reward, pending?); characters made before
	-- S155 have done = true and reward = true (AccountSchema), CharacterFactory starts new ones at step 1
	tutorial: TutorialState,
	playerMenuHint: boolean, -- S133: the one-time "Actions" hint after selecting another player was shown
	mailSent: { day: number, n: number }, -- S133: letters to players sent on UTC day `day` (Logic/Social)
	title: string?, -- S16 chosen title id; S59: nil = never chose (the main path title shows), Data/Titles.NONE = hidden
	pvpEnabled: boolean,
	elixirs: { [string]: number }, -- resistance stat -> expiresAt (Clock time)
	-- S122: Elixir of Wholeness uses on UTC `day` (Time.dayNumber) and the os.time when the next one is allowed
	fullElixir: { day: number, used: number, readyAt: number },
	-- owner 2026-12-09 (the statistics book): killsBy / deathsBy = players beaten / deaths by the other player's class
	-- (class id -> count, PvpService; no migration, missing until the first PvP death)
	pvp: {
		kills: number,
		deaths: number,
		duelsWon: number,
		duelsLost: number,
		killsBy: { [string]: number }?,
		deathsBy: { [string]: number }?,
		noviceOff: boolean?, -- 2026-12-15 pvp_ochrona (P2): the novice shield taken off for good (PvpService)
		-- 2026-12-15 pvp_list_gonczy: the killer's brand and the wanted poster (Logic/Bounty.Outlaw, BountyService)
		outlaw: { [string]: any }?,
	},
	-- S126: the ranked arena (Logic/ArenaRules; no migration, reconcile)
	arena: ArenaState,
	-- Hunter A (Data/HunterRules.Trophies, Logic/Trophies): bound Trophies of the character, `week` = the
	-- Logic/Time.weekNumber of `weekGot` (trophies got that week, at most weeklyCap); every class has it (Party Spoils
	-- gives other classes Trophies too). No migration: reconcile adds it to older characters.
	hunt: HuntState,
	visitedMaps: { [string]: boolean },
	-- shop audit 2026-12-15: the buyback list (newest first, Data/Shops.BUYBACK_SIZE) and recent purchases that can be
	-- returned (Logic/ShopSell); reconcile adds both to old characters
	buyback: { SoldEntry },
	bought: { BoughtEntry },
	mapMarks: { MapMark }, -- S25: own map marks (Data/MapMarks icons, max Config.Nav.maxMarks)
	-- S96: owned mounts (lvl 1..Config.Mount.maxLevel), the chosen one and whether riding now (never survives a
	-- logout; MountService clears it)
	mounts: MountState,
	ach: AchBranch, -- S151: achievement counters, sets and done achievements of the character (Logic/Achievements)
	createdAt: number,
	playtime: number,
	-- S20: last items picked up (newest first, max 50) and Elite II respawn timers.
	lootLog: { LootLogEntry }?,
	trades: { TradeRecord }?, -- audit 2026-12-15 (handel P5): the last finished trades (Logic/Trade.record)
	e2timers: { Elite2Timer }?,
}

-- Hunter A: Trophies (Data/HunterRules.Trophies)
export type HuntState = { trophies: number, week: number, weekGot: number }

-- S126 (DESIGN-17 §6): the ranked arena of a character. `history` and `last` go beyond the contract (DECYZJE S126).
export type ArenaHistoryEntry = {
	t: number, -- unix time (Clock) of the end
	mode: string,
	opp: string, -- opponent's character name (3v3: the first of the other side, S128 may add more)
	oppClass: string,
	oppRating: number,
	score: number, -- 1 win, 0.5 draw, 0 loss
	rounds: string, -- "2:1" (own:opponent)
	delta: number, -- rating change (0 when unrated)
	rated: boolean,
}
export type ArenaSeasonSummary = {
	season: string,
	rating: number,
	peak: number,
	wins: number,
	losses: number,
	played: number,
	rewarded: boolean,
	-- S128: the 3v3 numbers of the closed season (nil in a summary written before S128)
	rating3: number?,
	peak3: number?,
	wins3: number?,
	losses3: number?,
	played3: number?,
}
export type ArenaShopWeek = { week: number, counts: { [string]: number } }
export type ArenaState = {
	season: string, -- "YYYYMM" (UTC) of the numbers below; "" = never played
	rating: number,
	wins: number,
	losses: number,
	peak: number,
	played: number, -- rated matches this season (K = kNew below ELO.newGames)
	tokens: number, -- S128 (Arena Tokens); S126 only keeps it at 0
	daily: { day: number, n: number }, -- matches today (UTC day), S128 doubles tokens of the first 3
	vs: { [string]: number }, -- "<userId>_<slot>" -> matches today against them; key "day" holds the day number
	history: { ArenaHistoryEntry }, -- newest first, at most Data/Arena.LIMITS.history
	last: ArenaSeasonSummary?, -- the season closed by the last soft reset (S128 pays rewards from it)
	-- S128 (DESIGN-17 §6): team rating, tokens week, season titles and rewards.
	rating3: number,
	peak3: number,
	wins3: number,
	losses3: number,
	played3: number,
	vs3: { [string]: number }, -- 3v3 matches today against an opponent (same rule as vs)
	tokensWeek: { week: number, n: number }, -- tokens earned in UTC week `week` (Logic/Time.weekNumber)
	-- 2026-12-09: purchases of the arena shop entries with a weekly limit in week `week` (Logic/ArenaRules.shopLeft);
	-- nil until the first such purchase
	shopWeek: ArenaShopWeek?,
	titles: { [string]: string }, -- [tier] = season id of the latest finished season at this tier (Data/Titles)
	pendingReward: { season: string, tier: string, shards: number }?, -- the season mail still to send
	-- 2026-12-15 arena_ranking_wdr (audit P6): the season whose "End of season" card the player has not closed yet
	-- (set with the reward, cleared by ArenaSeasonCardSeen)
	card: string?,
}
-- S126: the runtime arena branch `arenaLive` (ArenaService; never saved): the queue, the offer, the match.
export type ArenaLive = {
	-- S127: scope "global" | "local"; window = the rating window now (+-N); waitingLocal = past the global wait
	queue: {
		mode: string,
		bracket: string,
		since: number,
		scope: string,
		waiting: number?,
		window: number?,
		waitingLocal: boolean?,
		members: { { name: string, class: string, level: number } }?, -- S128: a party team in the 3v3 queue
		-- 2026-12-15 arena_mecz_wdr (P5): the usual wait of the mode (s, Logic/ArenaWait), past wideAfter in the global queue
		typical: number?,
		wide: boolean?,
	}?,
	penaltyUntil: number?,
	-- S127: scope = where the match is played ("global": an arena server, "local": this server); fallback = a local
	-- offer after the global wait (declining it costs nothing)
	offer: {
		id: string,
		expiresAt: number,
		accepted: boolean,
		mode: string,
		unrated: boolean,
		vs: number, -- matches against this opponent today (the warning of an unrated offer)
		opp: { name: string, class: string, level: number, rating: number },
		scope: ("global" | "local")?,
		fallback: boolean?,
		combat: boolean?, -- S127: the player is in a fight now (Accept waits; no answer then costs nothing)
		-- S128 (3v3): the names of the own team and of the opponents (opp = the first opponent)
		mine: { string }?,
		them: { string }?,
	}?,
	match: {
		id: string,
		mode: string,
		phase: "waiting" | "countdown" | "fight" | "between" | "done",
		round: number,
		maxRounds: number,
		score: { number },
		side: number,
		endsAt: number?,
		potionsLeft: number,
		names: { { string } },
		queued: number?, -- "waiting": the place in the line for the sand
		-- S128 (3v3): the fighters of each side (hp at most 4 updates a second) and the own side
		teams: { { { name: string, class: string, out: boolean, hp: number, maxHp: number } } }?,
		myTeam: number?,
		tokens: number?, -- S128: the Arena Tokens this match gave (the result screen)
		tokensReason: string?,
		winner: number?, -- S128: the winning side once the match is decided (0 = none)
		-- 2026-12-15 arena_mecz_wdr: the round's fight start (the surrender flag), the winner of each round (0 = draw),
		-- the way back's time, "Again" offered, surrendered, the rating of the result (the "Match over" card)
		fightAt: number?,
		roundWins: { number }?,
		backAt: number?,
		again: boolean?,
		quit: boolean?,
		rating: { before: number, after: number, delta: number, rated: boolean }?,
	}?,
	transfer: ("toArena" | "home")?, -- S127: a teleport between servers is on its way (the client's overlay)
	returnAt: number?, -- S127: on the arena server, the server time the way back starts
}

export type BossRun = { day: number, n: number, k: number? } -- n = attempts, k = kills
export type BossPity = { leg: number, myth: number }

-- Audit 2026-12-15 (handel P5, P8): a finished trade in the character's history (newest first, Config.Trade.historyMax):
-- the trade id (the same in both profiles), os.time, the partner's character name and user id, what went each way
-- (TradeLine: item id, count, upgrade, rarity and the uid in the giver's backpack) and the gold given / received.
export type TradeLine = { id: string, n: number, up: number, r: number, uid: string }
export type TradeRecord = {
	id: string,
	at: number,
	with: string,
	wid: number,
	gave: { TradeLine },
	got: { TradeLine },
	gg: number,
	gr: number,
}

export type LootLogEntry = {
	id: string,
	rarity: number,
	ilvl: number,
	el: string?,
	at: number,
	src: string?,
	map: string?,
}

-- Own map mark (S25): map-relative position and an icon id from Data/MapMarks.
export type MapMark = { map: string, x: number, z: number, icon: string }

-- Elite II respawn window after a kill (S20, DESIGN §15.3): server time from / to, on server `job`.
export type Elite2Timer = { spawner: string, kind: string, map: string, from: number, to: number, job: string }

export type Settings = {
	lang: string, -- "" = not chosen yet (client picks from Roblox locale)
	volume: number,
	dmgNumbers: boolean, -- before S29; kept for old saves (see dmgMode)
	-- S29: "all" | "mine" (mine and received) | "off"; unset on old saves (DamageText.mode reads dmgNumbers then)
	dmgMode: string?,
	bindConfirm: boolean, -- ask before an item binds on equip
	quickCast: boolean, -- "Cast at cursor" (owner 2026-11-10): skills cast at the cursor on key press, not at the enemy
	-- S14 options window
	musicVolume: number,
	ambientVolume: number, -- S26: area ambience loops (birds, wind, frogs, the waterfall)
	masterVolume: number, -- audit R01 P7: main volume, scales every sound group
	uiVolume: number, -- audit R01 P7: interface sounds (clicks, rewards, alarms), apart from combat's volume
	quality: string, -- "high" | "medium" | "low" (W01: graphics level, Config.Graphics)
	minimapRotate: boolean,
	minimapZoom: number, -- owner 2026-12-15: the minimap's zoom step (1 = farthest; Hud/Minimap ZOOMS)
	cameraSens: number, -- mouse/touch camera sensitivity multiplier
	sellConfirm: boolean, -- ask before selling valuable items
	-- S16: after a kill, target the next monster fighting us; S134d: standing without a target, fight back the
	-- nearest attacker in place (no chasing)
	autoTarget: boolean,
	-- elites audit 2026-12-15 (P6): Auto Hunt fights an Elite that attacks the hunter to the end (false: it stops with
	-- "An Elite attacks you")
	autoGrindElite: boolean?,
	-- S20: loot comfort and world detail
	betterItem: boolean, -- "Better item!" card
	lootHideBelow: number, -- hide equipment bags below this rarity (0 = off)
	lootAutoFrom: number, -- Auto-loot picks up equipment from this rarity (0 = all)
	decor: string, -- "low" | "mid" | "high": client decoration radius
	groupRings: boolean, -- S19: coloured rings under monster groups
	keys: { [string]: string }, -- S17: rebound keys, action -> Enum.KeyCode name (Data/Keybinds)
	devPins: { string }, -- S23: dev panel favourites (admins)
	mapCloseOnWalk: boolean, -- S25: the world map closes after "Walk"
	mapHide: { string }, -- owner 2026-10-20: hidden world map symbol categories (Logic/MapMarkers)
	barks: boolean, -- S101b: NPC comments during quests (BarkController)
	questGuideFull: boolean, -- R01 znaczniki: the arrow and trail past the story guide's level (default: the diamond)
	robloxAvatar: boolean, -- S132: the player's Roblox avatar (standard R15 scales) instead of the class look
	whispers: string, -- S133: "all" | "friends" (friends and guild mates only)
	tradeFrom: string, -- audit 2026-12-15 (handel P6): "all" | "friends" (friends and guild mates) | "none"
	friendAlerts: boolean, -- S133: the "<name> is in the game" toast
	duels: string, -- 2026-12-15 pvp_pojedynek: who may challenge: "all" | "friends" (and guild) | "none"
	lowHpWarn: boolean, -- S134f: low health vignette and heartbeat (Hud/LowHpVignette)
	fightCard: boolean, -- S134f: the after-fight card (FightCard; the fight log window stays)
	petRing: boolean, -- owner 2026-12-15: the pet's PD ring on the HUD portrait (Hud/PetRing)
	clickMove: boolean, -- owner 2026-12-09: a left click on the ground walks there (ClickMoveController)
	cameraMode: string, -- W01: "free" | "top" (CameraController); walka-G: "auto" for a new account
	appearOffline: boolean, -- S150: no presence entry: friends see "offline", no "is in the game" toast
	friendJoin: string, -- S150: "friends" | "none": who may join this player's server and invite from another one
	finderChat: boolean, -- 2026-12-15: the chat line of a matching party finder listing (PartyFinderService)
	achToasts: boolean, -- S151: achievement toasts (false: one line in the system chat instead)
	achHint: boolean, -- S151b: the one-time tracking hint of the achievements window was shown
	seen: { [string]: boolean }, -- start-R02: one-time hints and cards already shown (Logic/FirstTime)
	unlockFresh: { [string]: boolean }, -- start-R02: unlocked HUD views not opened yet (Logic/FirstTime)
	-- owner 2026-12-07: the HUD bar's pinned views; 2026-12-16 a record { v, pins, folded } (Logic/HudBar.Saved), a
	-- bare list from before (or {}) reads as Logic/HudBar.DEFAULT
	hudBar: { [any]: any },
	trackerFold: { [string]: boolean }, -- owner 2026-10-21: folded quest tracker groups (Logic/TrackerFold)
	sections: { [string]: boolean }, -- owner 2026-11-10: open and folded window sections (Logic/SectionFold)
	-- audit czat 2026-12-15: speech bubbles over heads, party loot lines in the chat, larger chat text
	chatBubbles: boolean,
	chatLoot: boolean,
	chatBig: boolean,
}

-- S133: a friend or an ignored player (account.social, key tostring(userId)): the character name at the time, the class
-- and when the entry was made (os.time).
-- 2026-12-15 (audyt-spolecznosc P6): a friend's level and the last time this account saw them in the game (seconds)
export type SocialEntry = { name: string, class: string?, since: number, lvl: number?, seen: number? }
-- 2026-12-15 (P7): a player met lately (party, trade, duel), newest first
export type RecentEntry = { id: number, name: string, class: string?, at: number, why: string }
export type SocialData = {
	friends: { [string]: SocialEntry },
	ignored: { [string]: SocialEntry },
	recent: { RecentEntry }?,
}

-- S121 (DESIGN-17 §2): UTC day of the last daily shards, free respawns used on respawnDay, the last free recall
-- (Clock seconds) and the months whose VIP cosmetic was given ("YYYYMM" -> true).
export type VipState = {
	shardDay: number,
	respawnDay: number,
	respawnN: number,
	recallAt: number,
	months: { [string]: boolean },
	-- AUD-sklep (2026-12-15, audit vip P5): the end time (unix) of the subscription already warned about (0 = none)
	-- and whether a subscription was seen active (the letter after it ends); no migration, Vip.sanitize
	endWarned: number?,
	subSeen: boolean?,
}

-- S152 (docs/DESIGN.md §21b): the season pass of the account (Logic/Season): the season id ("" = none), its points,
-- the UTC day of `dayKill` (monster points that day), the premium track bought, the claimed tiers of both tracks
-- (tostring(tier) -> true: a data store cannot hold a sparse array) and the seasons whose unclaimed rewards were mailed.
-- S153: Logic/Returning.State (seconds of bonus play left, os.time of the last grant, last Data/Changelog id read)
-- powroty 2026-12-15: away = whole days of the last break (0 = under a day or unknown), gift = the welcome gift waits
export type ReturningState = { left: number, at: number, seen: number, away: number, gift: boolean }

export type SeasonState = {
	id: string,
	points: number,
	day: number,
	dayKill: number,
	-- powroty/przepustka 2026-12-15: every point of `day`, the day of the last first win, points over the cap and
	-- after the last tier (season stars), the star cosmetic given, weekly challenges (week -> id -> count)
	dayPts: number,
	win: number,
	over: number,
	star: boolean,
	premium: boolean,
	free: { [string]: boolean },
	prem: { [string]: boolean },
	mailed: { [string]: boolean },
	ch: { [string]: { [string]: number } },
}

-- S121: a saved look: the equipped cosmetic per kind (without "pet") and the pet. S132: `class` = the class it was
-- saved on (the class outfit is in equipped.outfit; Logic/Premium.applySet).
export type Outfit = { equipped: { [string]: string }, pet: string?, class: string? }

-- S151 / powroty-kronika: the counters of the account or of a character (Logic/Achievements), sets of distinct ids and,
-- on the account, the deeds and Glory milestones done (id -> os.time). Old S151 fields (`paid`, `track`, `paidHere`)
-- stay in old saves, unread.
export type AchBranch = {
	c: { [string]: number },
	s: { [string]: { [string]: boolean } },
	done: { [string]: number },
}

export type AccountData = {
	schema: number,
	characters: { [string]: CharacterData }, -- "1".."5" -> character (S121: slots 4-5 need passes to create)
	lastCharacter: number?,
	dragonShards: number,
	deposit: { size: number, items: { [string]: ItemInstance }, gold: number }, -- audyt-plecak2: gold (reconcile)
	-- S132: classOutfits = the worn outfit per class (class id -> outfit id; none = the class's default look, migration 9
	-- moved equipped.outfit here)
	cosmetics: {
		owned: { [string]: boolean },
		equipped: { [string]: string },
		classOutfits: { [string]: string },
		mountSkins: { [string]: string }, -- owner 2026-12-13: mount id -> worn mountskin id (AccountSchema moves the old slot on load)
	},
	-- owner 2026-12-15 (pets variant A): levels = pet id -> { lv, xp }, daily = today's PD counters (Logic/PetProgress)
	pets: {
		owned: { [string]: boolean },
		equipped: string?,
		levels: { [string]: { lv: number, xp: number } },
		daily: {
			day: number,
			fight: number,
			feed: number,
			rusk: number,
			bought: number,
			task: number,
			taskDone: boolean,
		},
	},
	settings: Settings,
	purchases: { [string]: number },
	dailyLimits: { day: number, protectScrolls: number }, -- pre-S120, read-only (Logic/Premium.limitsOf)
	-- S120: Logic/Premium.ShopLimits
	shopLimits: { day: number, week: number, daily: { [string]: number }, weekly: { [string]: number } },
	-- S100 / powroty 2026-12-15: the Wanderer's Calendar (Logic/LoginReward; account-wide, UTC days)
	login: { day: number, last: number, cycle: number },
	-- S149: the id of the last world boss occurrence this account was rewarded for (Logic/WorldBoss.canReward)
	worldBoss: { last: string },
	vip: VipState, -- S121: VIP benefits (Logic/Vip)
	outfits: { Outfit }, -- S121: saved looks (Garderoba+), 1..Products.OUTFITS_PLUS without holes
	-- S122 Cloak of Luring: real-time end (os.time) and the player's switch; active = on and untilTs > now
	lure: { untilTs: number, on: boolean },
	-- S134d Auto Potions (Logic/AutoPotion): timed end (os.time), bought forever, the switch, HP / class resource
	-- thresholds in % (0 = off)
	autoPotion: { untilTs: number, permanent: boolean, on: boolean, hp: number, res: number },
	-- S134d Auto Hunt (Logic/AutoGrind): seconds in the bank, the UTC day of `used`, seconds hunted that day
	autoGrind: { bank: number, day: number, used: number },
	packs: { [string]: boolean }, -- S123: starter packs bought (key -> true), once per account
	grantedPasses: { [string]: boolean }, -- S123: passes granted by a starter pack (MonetizationService.HasPass)
	-- S153: lastSeen = os.time the account was last in the game (Logic/Returning; 0 = before S153, reconcile)
	stats: { createdAt: number, playtime: number, lastSeen: number },
	redeemed: { [string]: number }, -- S17: reward code -> os.time() of redemption
	social: SocialData, -- S133: friends and ignored players (Logic/Social; reconcile adds it, no migration)
	legendRework: boolean, -- S134g: Legendary / Mythic items got skill effects (migration 10); the toast shows once
	ach: AchBranch, -- S151: account achievement counters, sets, done achievements and paid shards (Logic/Achievements)
	season: SeasonState, -- S152: the season pass (Logic/Season; reconcile adds it, no migration)
	-- S152: the previous season during its grace days (unclaimed rewards; mailed once after them), nil otherwise
	seasonPrev: SeasonState?,
	-- S153: the returning player's bonus and the last "What has changed" entry read (Logic/Returning; reconcile)
	returning: ReturningState,
	-- S154: the collection of item looks (Logic/Transmog; read through Transmog.sanitize; reconcile, no migration)
	transmog: { looks: { [string]: boolean }, scanned: boolean },
	-- S159: the streak of full daily sets and the shards of the set bonuses (Logic/Dailies; read through sanitize)
	dailies: { streak: number, last: number, shardDay: number, shardWeek: number },
	-- 2026-12-15: one account-wide streak of days (Logic/DayStreak; read through DayStreak.sanitize)
	dayStreak: { count: number, last: number, best: number, shieldWeek: number },
	-- audit 2026-10-21: the guild goal groups whose Dragon Shards the account took in `week` (Logic/GuildProgress)
	guildShards: { week: number, groups: { [string]: boolean } },
	-- S160k: the Portal Master's everlasting stones bought by the account (Data/PortalShop item id -> true)
	portalStones: { [string]: boolean },
	-- powroty/rankingi 2026-12-15: the weekly Diligence Points (Logic/WeekPoints.State)
	weekPts: WeekPts,
}

-- Character summary shown on the selection screen.
export type SlotSummary = {
	name: string,
	class: ClassId,
	level: number,
	map: string,
	look: any?, -- start-R02 kreator (P8): the character's look (Data/ClassLooks.Look) for the slot card's figure
}

export type SessionPhase = "loading" | "select" | "playing"

-- Root of the replicated per-player state tree (what the client sees).
-- `account` is replicated without `characters`; the active character lives in `character`.
-- Replicated result of StatService (values/breakdown from Logic/StatCalc).
export type DerivedState = {
	primary: Stats,
	values: { [string]: number },
	breakdown: { [string]: { { key: string, value: number, pct: boolean? } } },
	-- Merged modifier totals and weapon, so the client can preview stat allocation.
	mods: { key: string, flat: { [string]: number }?, pct: { [string]: number }? },
	weapon: { dmg: number, mdmg: number, speed: number, ranged: boolean }?,
}

export type PvpZone = "green" | "yellow" | "red"

export type ZoneState = { map: string, pvp: PvpZone, nameKey: string }

-- Server time (workspace:GetServerTimeNow()) based timers.
-- S22: `respawnAt` ends the countdown: the picked place, or the city, acts then; where the choice `stays` open
-- (Logic/Respawn.staysOpen) the city comes at `deadline`. `dungeon` = "here" means the dungeon entrance.
export type DeathState = {
	diedAt: number,
	respawnAt: number,
	deadline: number,
	cost: number,
	dungeon: boolean?,
	stays: boolean?,
	hereCost: number?, -- FIX 2026-10-15: gold for "respawn here" (0 or nil: free)
	bloodMoon: boolean?, -- S129: died on a Blood Moon map during the event: no paid / VIP skip, no pass shortcut
}

-- 2026-12-15 pvp_ochrona (P1): `provokers` = UserId (string) -> server time until which that player's hit lets us
-- answer them whatever the level gap (PvpService)
export type PvpState = {
	pendingTarget: boolean?,
	switchAt: number?,
	lockedUntil: number?,
	provokers: { [string]: number }?,
}

-- S122: the Cloak of Luring at runtime (LureService; only while it has time and is on): the Locale key of the block
-- that pauses it (Logic/UseBlocks.key) and how many monsters the last pulse drew.
-- Owner 2026-12-11: `readyAt` = os.time() when the next use may pull (the key / button cooldown).
export type LureRuntime = { blocked: string?, pulled: number?, readyAt: number? }

-- S134d: Auto Potions at runtime (AutoPotionService; only while active): the Locale key of the block that pauses it.
export type AutoPotionRuntime = { blocked: string? }

-- S134d: Auto Hunt at runtime (AutoGrindService; never saved): the hunting ground (area id), where to walk (world
-- x / y / z of the next group's centre), the target's entity id, seconds possible now and left today.
export type AutoGrindRuntime = {
	active: boolean,
	area: string,
	goal: { x: number, y: number, z: number }?,
	target: string?,
	left: number,
	todayLeft: number,
}

export type ClientState = {
	account: AccountData?,
	slots: { [string]: SlotSummary },
	character: CharacterData?,
	session: { phase: SessionPhase, slot: number?, dataMock: boolean },
	derived: DerivedState?,
	zone: ZoneState?,
	death: DeathState?,
	pvp: PvpState?,
	-- S101: the running world event (Logic/WorldEvents.Public + `mine = { points, ok }`), WorldEventService
	worldEvent: { [string]: any }?,
	-- S149: the world boss (Logic/WorldBoss.Public + `mine`, or `{ next }` outside an occurrence), WorldBossService
	worldBoss: { [string]: any }?,
	-- owner 2026-12-15: the shoal on this server (ShoalService; never saved): spot, map, x, z (map-relative), endsAt
	-- (server time)
	shoal: { spot: string, map: string, x: number, z: number, endsAt: number }?,
	-- S101b: the quest companion (CompanionService; never saved): whose figure, for which quest, the phase of
	-- Logic/Companion ("join" | "follow" | "lead" | "wait" | "arrived" | "back")
	companion: CompanionState?,
	lure: LureRuntime?, -- S122
	autoPotion: AutoPotionRuntime?, -- S134d
	autoGrind: AutoGrindRuntime?, -- S134d
	arenaLive: ArenaLive?, -- S126
	-- S129: the Blood Moon results of the occurrence (BloodMoonService): { id, phase, global, updatedAt, regions }
	bloodMoonBoard: { [string]: any }?,
	tourney: TourneyClient?, -- S130: TourneyService
	-- Q-typy-zadan: living targets of the "kill N in an area" objectives of the areas the player stands in, by
	-- Logic/QuestSpawns.liveKey (QuestSpawnService; the tracker's "· in the area N")
	questLive: { [string]: number }?,
	-- 2026-12-15 pvp_list_gonczy (audit pvp_strefy P3 / P7, BountyService): who beat us (until the respawn) and the
	-- wanted / remembered players on our map
	pvpDeath: PvpDeathCard?,
	pvpMarks: { PvpMark }?,
}

-- 2026-12-15 pvp_list_gonczy: the "Defeated by a player" card (the last blow when it was a direct hit)
export type PvpDeathCard = {
	id: number,
	name: string,
	level: number,
	class: string,
	skill: string?,
	amount: number?,
	remembered: boolean?,
}

-- 2026-12-15 pvp_list_gonczy: a player on our map worth a marker: "wanted" (the poster, with its reward) or "foe"
-- (remembered from the death card); world x / z
export type PvpMark = {
	id: number,
	name: string,
	level: number,
	kind: string,
	reward: number?,
	map: string,
	x: number,
	z: number,
}

export type CompanionState = { npc: string, quest: string, mode: "follow" | "lead", phase: string }

export type PathKey = string | number
export type Path = { PathKey }

export type DiffOp = "set" | "insert" | "remove"
export type Diff = { op: DiffOp, path: Path, value: any?, index: number? }

return nil
