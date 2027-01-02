--!strict
-- Global constants and switches. Balance numbers for game systems live in Data/*; this file holds
-- engine-level settings shared by server and client.

local Config = {
	GameName = "Vaelthorn",

	-- 2026-12-25: seconds a client waits for the folders the server makes at its start (Monsters, World.Npcs): the first
	-- player of a new server stands there before it is done (57 s on a weak PC); at 60 a slow one left them unwatched
	FolderWait = 600,

	MaxLevel = 100,
	MaxCharacters = 5,
	-- S121: slots above FreeCharacters need the slot passes (Data/Products.SLOT_PASSES) to create a character; an
	-- existing character there stays playable (DESIGN-17 §2)
	FreeCharacters = 3,

	-- Roblox UserIds with admin commands in live servers. Everyone is admin in Studio.
	-- To add yourself: open your Roblox profile, the number in the URL (roblox.com/users/<id>/profile)
	-- is your UserId. Example: AdminUserIds = { 123456789 },
	AdminUserIds = { 10670497748, 7942902771 } :: { number }, -- 2026-12-09: the owner (VDaPii); 2026-12-11: kochamczarnykolor (owner request)

	-- DataStore names. Bump the profile store suffix only together with a migration plan.
	ProfileStoreName = "Vaelthorn_v1",
	NameStoreName = "Vaelthorn_Names_v1",
	-- Guilds (S12): records keyed "Guild_<id>", unique names/tags, presence across servers.
	GuildStoreName = "Vaelthorn_Guilds_v1",
	GuildNamesStoreName = "Vaelthorn_GuildNames_v1",
	GuildPresenceMap = "Vaelthorn_GuildPresence_v1",
	GuildPresenceTtl = 120, -- seconds an online entry stays without a refresh
	GuildPresenceRefresh = 45, -- how often a server refreshes its members' presence
	GuildCacheRefresh = 90, -- safety re-read of cached guilds (MessagingService is best effort)
	GuildChatMaxLength = 200,
	-- 2026-12-15 (audyt-spolecznosc, guild members P1-P8): the guild board, requests, invitations between servers, the
	-- absent leader, the one-time hint for players without a guild.
	GuildRecruit = {
		topic = "Vaelthorn_GuildInvite", -- MessagingService: invitations between servers and accepted requests
		boardMap = "Vaelthorn_GuildBoard_v1", -- MemoryStore SortedMap: guildId -> board entry
		boardTtl = 3 * 86400, -- s: a guild nobody plays drops off the board
		boardEvery = 300, -- s: one server rewrites a guild's entry at most this often (besides every change it makes)
		boardRead = 60, -- s: one read of the board serves this server's players this long
		boardSize = 100, -- entries read
		requestMax = 20, -- requests waiting in one guild
		requestDays = 7, -- a request waits this long
		askMax = 3, -- requests one character has waiting
		adMax = 80, -- characters of the board line
		inviteKeep = 900, -- s: an invitation stays on the no-guild screen this long (the popup: Rules.inviteSeconds)
		invitesPerMinute = 6, -- per player: invitations by name to other servers
		claimDays = 30, -- days of absence after which the leader can be replaced
		hintLevel = 10, -- the one-time "Join a guild (G)" hint
	},
	-- S127: global arena queue and arena servers (DESIGN-17 §6). Technical timings and store names, not balance (not in
	-- CONFIG_KEYS). The rating window, the brackets, the accept time and the decline penalty stay in Data/Arena.
	ArenaNet = {
		pollMin = 3, -- s between two queue polls of this server (random in pollMin..pollMax, Logic/Rng)
		pollMax = 5,
		entryTtl = 120, -- s a queue entry lives in MemoryStore without a refresh (DESIGN-17 §6)
		refreshEvery = 30, -- s between refreshes of a waiting entry by its own server
		claimHold = 20, -- s a claim lives before its offer exists (organizer died -> the entry is free again)
		acceptGrace = 10, -- s after the accept time before a server cancels an offer nobody finished
		matchTtl = 600, -- s a match record lives (ArenaMatch_<id>, DESIGN-17 §6: 10 min)
		registryTtl = 900, -- s a ReservedServers entry lives (the mode of a reserved server)
		globalWait = 45, -- s without a global opponent before the local offer (DESIGN-17 §6)
		rangeCount = 50, -- entries read by one GetRangeAsync
		arriveTimeout = 60, -- s the arena server waits for both fighters
		returnDelay = 8, -- s on the arena server after the result before the way back
		teleportRetries = 3, -- attempts per teleport target
		teleportRetryGap = 2, -- s between two attempts
		modeWait = 15, -- s a reserved server waits at boot for its registry entry / the first join data
		offlineAfterErrors = 3, -- consecutive store errors -> "this server only" for offlineFor s
		offlineFor = 60,
		queuePrefix = "ArenaQueue", -- SortedMap ArenaQueue_<mode>_<bracket>
		matchMap = "ArenaMatches", -- HashMap, keys ArenaMatch_<id>
		registryMap = "ReservedServers", -- HashMap, key = PrivateServerId -> { mode, ref }
		penaltyMap = "ArenaPenalty", -- HashMap, key = the entry key "<userId>_<slot>" -> until (unix s)
		topic = "ArenaMatch", -- MessagingService topic (DESIGN-17 §6)
	},
	-- S128: the arena Hall of Fame and the season rewards between servers (DESIGN-17 §0.4, §6). Technical, not balance
	-- (not in CONFIG_KEYS); the rewards themselves are in Data/Arena.
	Arena = {
		hofStore = "ArenaHallOfFame", -- DataStore, key = the season "YYYYMM" -> the top of each arena board
		hofCheck = 600, -- s between two checks whether the last season's record exists (with a random spread)
		hofDelay = 900, -- s after the start of a season before the record is built (the last results arrive)
		hofSize = 10, -- the top of each board kept (DESIGN-17 §6: top 10)
		rewardRetry = 300, -- s between two attempts to mail a pending season reward
	},
	-- S130: Champion's Tournament plumbing (DESIGN-17 §0.4/§8). Store names, TTLs and polling; technical, not balance (not
	-- in CONFIG_KEYS); the game numbers are in Data/Arena.TOURNEY.
	Tourney = {
		signupMap = "Tourney", -- MemoryStore SortedMap "<signupMap>_<id>_<bracket>"
		serverMap = "TourneyServers", -- MemoryStore HashMap: organizer lock and tournament server records
		hallStore = "TourneyHall", -- DataStore (KeyStore) with the last champions per bracket
		topic = "Tourney", -- MessagingService topic { op, id, b, s } (<= 1 KB, never player lists)
		signupTtl = 8 * 86400, -- 2026-12-15 turniej_wdr: signups stay the whole week (Data/Arena.TOURNEY.window.open)
		recordTtl = 3 * 3600,
		lockTtl = 3600,
		infoCache = 30, -- seconds a server keeps the signup count of a bracket
		signupCooldown = 3, -- seconds between signup/unsign calls of one player
		recheck = { 20, 60 }, -- seconds after `organize` when a world server reads the records itself (lost messages)
		hallRefresh = 300,
		returnDelay = 60, -- seconds after the final before everyone is sent back
		maxMinutes = 150, -- safety stop of a tournament server
		startWait = 45, -- seconds after the start a tournament server waits for the invited players to arrive
		callWait = 90, -- seconds a called fighter of a local tournament may stay busy (fight, dungeon) before a walkover
		emptyClose = 300, -- seconds a tournament server without anyone in the bracket waits before sending all home
		probeRetry = 5, -- seconds before the second store probe when a tournament's mode is decided
		forceMinutes = 40, -- S131: default start of /tourney force (minutes from now; signups open at once)
		-- 2026-12-15 turniej_wdr (audit P3/P5)
		hudCount = 300, -- seconds between two reads of the signup counts shown in the HUD (brackets of signed players here)
		watchCap = 10, -- spectators from other servers on a tournament server ("Watch"; the 32 fighters come first)
	},
	-- Mail and auction house (S13).
	MailStoreName = "Vaelthorn_Mail_v1",
	AuctionStoreName = "Vaelthorn_Auction_v1",
	-- S133: letters between players (Logic/Social.letter*). Not in CONFIG_KEYS: the fee is a small gold sink outside the
	-- economy model (docs/DECYZJE.md S133).
	PlayerMail = {
		subjectMax = 40, -- characters
		bodyMax = 300, -- characters
		maxItems = 3, -- backpack items per letter (whole stacks, unbound, not locked)
		feeBase = 10, -- gold per letter, at least (audyt-spolecznosc 2026-12-15: Logic/Mail.postage)
		feePerLevel = 1, -- gold per sender's level, when more than feeBase (audyt-spolecznosc 2026-12-15)
		feePerItem = 10, -- gold per attached item
		perDay = 20, -- letters per account and UTC day (audyt-spolecznosc 2026-12-15: was per character)
		minLevel = 5, -- sender's level (spam accounts)
		strangerLevel = 10, -- sender's level for a letter to a stranger: not a friend, not a guild mate (2026-12-15)
	},
	-- S133: friends, ignored players, presence across servers and whispers (Logic/Social, SocialService).
	Social = {
		maxFriends = 50,
		maxIgnored = 100,
		storeName = "Vaelthorn_Social_v1", -- DataStore "Social_<userId>": ignore mirror and pending unfriends
		-- S150: presence moved to Config.Friends (FriendService, Friends/Presence)
		inviteSeconds = 30, -- friend request popup
		holdSeconds = 0.5, -- touch: holding a player this long opens the player menu
		holdMove = 14, -- px: a finger moving further cancels the hold (camera drag)
		followRefresh = 0.5, -- s: "Follow player" re-reads the target position
		-- 2026-12-15 (audyt-spolecznosc P2, P4, P6, P7): requests by name and across servers wait in the target's record
		requestDays = 7, -- days a request waits for the target to log in
		requestMax = 20, -- requests one record keeps (the oldest goes)
		declineWait = 120, -- s: after a refusal the same player cannot ask again
		invitesMax = 5, -- friend requests one player sends ...
		invitesWindow = 600, -- s: ... in this many seconds
		recentMax = 20, -- players met lately (party, trade, duel)
		recentGap = 300, -- s: the same pair is written again only after this
		seenStep = 600, -- s: a friend's "last seen" is rewritten at most this often
	},
	-- Audit czat R01 (2026-12-15): chat commands, party loot lines, item links (Logic/ChatCommand, Logic/ChatLoot,
	-- ChatService, ChatController). Not balance (outside CONFIG_KEYS).
	Chat = {
		lootLineFrom = 2, -- Data/Rarities.UNIQUE: party loot of this rarity or better gets its own chat line
		lootSummarySeconds = 10, -- s: lesser party loot of one member is counted into one line this long
		linkSeconds = 3, -- s: one shown item per player this often (the remote's rate is the burst guard)
		linkRecent = 5, -- shown items kept for the 🔍 list of the chat
		linkTouchSeconds = 60, -- s: on touch the 🔍 button stays this long after the last shown item
		bubbleDistance = 60, -- studs: speech bubbles over heads up to this far (Roblox default 100)
		bubbleMax = 2, -- speech bubbles over one head at once
	},
	-- S150: friends 2.0 (Logic/Presence, Logic/FriendJoin, FriendService, Friends/Presence). Not balance (outside
	-- CONFIG_KEYS). Platform limits (create.roblox.com, 2026-10): MemoryStore 1000 + 120 x CCU request units per minute
	-- for the whole experience (GetAsync / SetAsync / RemoveAsync 1 unit, UpdateAsync >= 2), hash map value <= 32 KB,
	-- key <= 128 characters, TTL <= 45 days; MessagingService 600 + 240 x players messages sent per server and minute,
	-- 40 + 80 x servers received per topic and minute, 20 + 8 x players subscriptions per server, message <= 1 KiB,
	-- topic <= 80 characters; Player:GetFriendsOnlineAsync is a client call with a 30 s cache (GameId = JobId).
	Friends = {
		presenceMap = "Vaelthorn_Presence_v2", -- MemoryStore HashMap: userId -> { j, m, p, map, lvl, cls, name, t, pj }
		presenceTtl = 150, -- s: an entry without a refresh counts as offline
		presenceEvery = 60, -- s: a server rewrites its players' entries (and at once on a map or setting change)
		changeCheck = 2, -- s: how often a server looks for such a change (no store call without one)
		readsPerMinute = 300, -- per server: min(1000 / 2, 300) (the fixed part of the MemoryStore quota halved)
		otherReserve = 0.25, -- share of the bucket that only window refreshes may use (Roblox friends wait)
		cacheSeconds = 20, -- s: one read of an entry serves every viewer of this server for this long
		refreshEvery = 30, -- s: an open friends window is refreshed this often
		lightEvery = 2, -- s: blocks and cooldown of an open window (no store call)
		joinCooldown = 60, -- s: after a teleport to a friend's server (done or failed)
		inviteSeconds = 60, -- s: a party invitation from another server waits this long
		inviteGrace = 90, -- s: the inviter's server accepts the arrival this long after the invitation expired
		invitesPerMinute = 3, -- per player: party invitations to other servers
		inviteTopic = "Vaelthorn_FriendInvite", -- MessagingService: one topic for every server
		robloxMax = 200, -- Roblox friends read per player (Players:GetFriendsAsync pages)
		robloxRefresh = 600, -- s: the Roblox friends list is read again at most this often (window open)
		robloxReads = 20, -- Roblox friends whose presence one refresh reads (rotating)
		robloxHint = 50, -- user ids a client may name as "Roblox friends in this game" (FriendsRobloxHint)
		hintEvery = 30, -- s: the client sends the hint this often while the window is open
	},
	-- S135: nameplates above player characters (NameplateController, Logic/Nameplate).
	Nameplate = {
		maxDistance = 150, -- studs from the camera: other players' plates (your own has none)
		detailDistance = 60, -- studs: beyond this only the name (no title or HP bar)
		width = 240, -- px: the BillboardGui (W28: just the text, no plate)
		height = 52,
		offset = 1.2, -- studs above the head (the gui's bottom edge, SizeOffset)
		rootLift = 2.4, -- studs more when the plate falls back to the HumanoidRootPart (no Head yet)
		nameSize = 19, -- px (owner 2026-10-20: 22 -> 19, smaller)
		tagSize = 12, -- px: the guild tag before the name (and the VIP tag after it, owner 2026-10-21)
		levelSize = 14, -- px: "Lv 37" before the name (owner 2026-10-21)
		titleSize = 15, -- powroty/tytuly 2026-12-15: 14 -> 15 (the title reads from further away)
		hpWidth = 64, -- px: the thin HP bar of a hurt player
		scaleNear = 18, -- studs: full size up to here (W28, Logic/Nameplate.scale)
		scaleFar = 110, -- studs: smallest from here
		scaleMin = 0.7,
		scaleStep = 0.05,
		checkEvery = 0.25, -- s: distance and anchor check of all plates
		sweepEvery = 1, -- s: W28 every character without a live plate gets one (respawn, teleport, streaming)
	},
	-- Leaderboards (S124, DESIGN-17 §5): store names and request limits; boards in Data/Leaderboards.
	Leaderboard = {
		refresh = 300, -- s: one server reads the top of one board at most this often (DESIGN-17 §0.4)
		writeGap = 60, -- s: one entry key is written at most this often (and once more on leave)
		top = 100, -- entries kept per board read
		townTop = 6, -- rows of the highest levels on the town board (powroty/rankingi: the last week's top 3 under them)
		minLevel = 5, -- characters below this level are not written (saves requests for brand-new characters)
		excludeAdmins = true, -- characters of Config.AdminUserIds are never written and are filtered out on read
		orderedPrefix = "Vaelthorn_LB_v1_", -- + board instance id: OrderedDataStore per permanent board
		sortedPrefix = "Vaelthorn_LBMap_v1_", -- + board instance id: MemoryStore SortedMap per periodic board
		metaStore = "Vaelthorn_LBMeta_v1", -- DataStore: entry key -> { n, c, g?, l, u, t } (name, class, guild tag, level)
		listStore = "Vaelthorn_LBLists_v1", -- DataStore: list board instance id -> { entries } (Hall of Fame)
		metaTtl = 1800, -- s a cached name / class / guild tag is trusted before it is read again
		metaReadsPerRefresh = 40, -- DataStore reads of missing metadata per board refresh (the rest waits a refresh)
		budgetFloor = 20, -- skip optional reads while the GetAsync budget is below this (profiles come first)
		firstWait = 5, -- s a LeaderboardGet call waits for the very first read of a board
		clientPoll = 60, -- s between LeaderboardGet calls of an open Rankings window
		flushWait = 8, -- s BindToClose waits for queued writes
		idleBoard = 900, -- s: a board nobody opened for this long is no longer refreshed (town boards always are)
		adminRefreshGap = 60, -- s between forced refreshes (/lb refresh) on one server
		deleteTries = 3, -- attempts to remove the entries of a deleted character
		enterDelay = 10, -- s after entering the world before the entry write (the guild record loads in the meantime)
		retryFailed = 60, -- s before a failed board read is tried again
		-- S125: weekly EXP and the guild board (one write per key every writeGap s, like every board)
		weekTtl = 8 * 86400, -- s: the longest a weekly SortedMap entry may live (each write sets the end of its week + weekKeep)
		-- powroty/rankingi 2026-12-15: light weekly entries (account-wide { s, m }), the distribution scan, the guild week
		weekKeep = 86400, -- s a weekly entry lives after its week ended (the payout runs payoutGrace s after the end)
		weekMinPoints = 5, -- whole points before an account is written to the week's map at all (saves MemoryStore memory)
		distEvery = 600, -- s between scans of the whole week's map (place / "top N%" outside the top 100), one server
		distJitter = 60,
		distPages = 50, -- GetRangeAsync pages of 200 a scan reads at most (10000 accounts)
		distLockStale = 300, -- s after which a scan claimed by another server may be taken over
		guildWeekGap = 300, -- s between two writes of one member's points to the guild's week entry
		guildFilterCache = 300, -- s the "Guild" filter of the week keeps a read guild entry
		historyWeeks = 8, -- the winners of this many past weeks in the "Fame" tab
		historyCache = 1800, -- s a server keeps the read history
		payoutGrace = 300, -- s after the week ends before any server tries to pay (the last writes land)
		payoutCheck = 300, -- s between payout checks (with ±payoutJitter)
		payoutJitter = 60,
		payoutLockStale = 900, -- s after which a claimed but unfinished payout may be taken over by another server
		payoutStore = "Vaelthorn_LBPayouts_v1", -- DataStore: "paid_<week>" -> payout record (lock, sent, winners)
		guildTop = 10, -- best members whose weekly points make the guild's week score (powroty/rankingi; S125: their levels)
	},
	-- S129 (DESIGN-17 §7, §0.4): Blood Moon technical limits (not in CONFIG_KEYS). Rules and rewards:
	-- Data/ScheduledEvents.bloodMoon. MemoryStore retries: Leaderboard/Stores (Market/Retry).
	BloodMoon = {
		writeEvery = 60, -- seconds between two writes of one character's score to the region board (and on leave / end)
		writeRetry = 10, -- seconds before a failed score write is tried again
		writeTries = 3, -- attempts of the last write (on leave / at the end) before the settlement
		readEvery = 30, -- seconds between two reads of the regions' top 10 on one server (live window)
		rankTop = 100, -- ranks read at the end (rewards: top 100 / 10 / 1)
		boardTop = 10, -- rows of the live window
		ttl = 172800, -- 2 days: SortedMap entries (DESIGN-17 §7)
		settleDelay = 90, -- seconds after the end before reading the final ranks (last writes of other servers)
		settleRetry = 60, -- seconds before the settlement reads a region board again after a failed read
		settleTries = 3, -- settlement attempts on one server; then the rest waits for the character's next entry
		resultsFor = 7200, -- the window and the menu entry keep the results this long after the end
	},
	-- S131: cross-server announcements (AnnounceService.Global): one MessagingService publish per `globalGap` s per
	-- server; announcements within the gap wait in a queue of at most `queueMax` (the oldest is dropped beyond it).
	Announce = { globalGap = 10, queueMax = 6 },
	-- S131: shop and VIP analytics funnels (Logic/ShopFunnel): a funnel session ends after this many s without a step.
	ShopFunnel = { sessionTimeout = 1800 },

	CharacterName = {
		MinLength = 3,
		MaxLength = 16,
	},

	-- Gold given to a freshly created character.
	StartingGold = 50,
	StartingMap = "city",

	-- Man / woman (character.look.sex; the creator's switch). Off, every outfit fits everybody and nothing is hidden
	-- (Logic/CharacterLook.fitOf).
	SexSwitch = true,

	-- Languages supported by Locale. First one is the fallback.
	Languages = { "en", "pl" },
	DefaultLanguage = "en",

	Debug = {
		-- Verbose service start timings and state diff logging.
		VerboseLogs = true,
		LogStateDiffs = false,
	},

	-- Combat state: seconds after the last damage dealt/taken (DESIGN §4.4 regen, §3.3 PvP lock).
	CombatTimeout = 5,
	BuildSetCooldown = 5, -- S58: seconds between build set switches (ROZWOJ 2.9)
	-- S137 (DESIGN-18 §4.1): a weapon pool switched in combat locks the new pool's skills for swapLock seconds
	SkillPools = table.freeze({ swapLock = 2 }),
	-- Resource regeneration tick (s). Replication is throttled to whole-number changes.
	ResourceTick = 0.25,

	-- Death (DESIGN §3.4): respawn delay = RespawnBase + RespawnPerLevel x level.
	RespawnBase = 5,
	RespawnPerLevel = 0.3,
	FastRespawnMultiplier = 0.5, -- "Fast Return" gamepass
	RespawnNowCost = 5, -- Dragon Shards (W28, owner: cheap, only for shards; the Robux respawn product is gone)
	-- VIP (DESIGN-17 §2, S121): comfort and looks only, never EXP, gold, drops or stats (tests/paywall.spec).
	-- MonetizationService.HasVip = an active VIP subscription or the "vip" pass ("VIP forever").
	Vip = {
		dailyShards = 15, -- Dragon Shards on the first VIP moment of a UTC day (account.vip.shardDay)
		auctionExtraListings = 5, -- on top of Data/Market Auction.maxListings
		-- sale fee multiplier, fixed on the listing when it is listed (deposit unchanged). AUD-sklep (2026-12-15, audit vip
		-- P6, owner accepted): 1 = the same 5 % as everyone (was 0.5 since S121); VIP keeps the extra listings
		auctionFeeMul = 1,
		freeRecallCooldown = 600, -- seconds between free returns to the city (the Stone of Return channel)
		freeRespawnsPerDay = 1, -- instant respawns for free per UTC day (account.vip.respawnDay / respawnN)
		statusRefresh = 1800, -- seconds: safety re-check of the subscription status while in game
		endWarnDays = 3, -- AUD-sklep (audit vip P5): a toast this many days before a non-renewing subscription ends
	},
	-- Owner 2026-12-29: the death choice waits for the player. Only a death during Auto Hunt (or on an arena server) goes to
	-- the city by itself, this many seconds after the countdown (Logic/Respawn.autoCityAfter).
	DeathChoiceTimeout = 60,
	-- S22: respawn protection (1 HP, no damage, monsters ignore, no PvP; ends early on any attack).
	RespawnShieldSeconds = 10,
	-- S22: a blocked death spot (water, inside a wall) looks for a free spot this far around it.
	RespawnSearchRadius = 20,
	-- FIX 2026-10-15 (owner): "respawn here" costs gold, the city stays free: max(min, level x perLevel) (about five
	-- kills of the player's level, Combat.goldPerLevel 3). Dungeons (entrance) and unusable spots stay free.
	RespawnHereGoldPerLevel = 15,
	RespawnHereGoldMin = 10,

	-- PvP toggle (DESIGN §3.3).
	PvpToggleDelay = 10,
	PvpCombatLock = 15,
	-- Crowd control from players lasts this fraction on players (DESIGN §3.3, S10).
	PvpCcMultiplier = 0.5,
	-- owner 2026-12-11: stuns from players last this fraction on bosses and Elite II (Logic/Traits.bossStun).
	BossStunMultiplier = 0.5,
	-- A kill counts for the last player who hit the victim within this many seconds.
	PvpKillCredit = 10,
	-- 2026-12-15 pvp_ochrona (audit pvp_strefy P1, P2, P8; Logic/PvpRules.canAttack): outside duels and arena matches
	-- nobody hits a player `gap` levels or more below (the monsters' Config.LevelLock.gap) unless that player hit them
	-- within `provokeSeconds`; a character under `noviceLevel` (the novice shield, unless dropped for good:
	-- character.pvp.noviceOff) neither hits players nor is hit. The Blood Moon keeps both.
	PvpProtection = { gap = 10, provokeSeconds = 30, noviceLevel = 20 },
	-- Duels (S10; 2026-12-15 in place, DuelRing below).
	DuelCountdown = 3,
	DuelTimeLimit = 180,
	DuelInviteSeconds = 30,
	-- 2026-12-15 pvp_pojedynek: a duel in place (audit pvp_strefy P4; Logic/DuelSpot, DuelService). The challenge puts a
	-- ring of `radius` studs on the ground between the two players (both within `range` of each other, in a yellow or
	-- red zone outside the city and dungeons, no ring within `gap` of another ring); stepping `slack` past its edge
	-- forfeits; other players are pushed `push` studs out of it. The result reaches players within `hear` studs of
	-- the ring and the friends and guild mates of both. Nothing here is balance (no Balance dump key).
	DuelRing = {
		radius = 16,
		range = 24,
		gap = 4,
		slack = 1.5,
		rise = 18, -- above or below the ring's ground by more than this = out of the ring (a fall, a jump down)
		push = 2,
		hear = 60,
	},
	-- Trading (DESIGN §18, S10).
	TradeRange = 20,
	TradeConfirmDelay = 3,
	TradeInviteSeconds = 30,
	-- Audit 2026-12-15 (audyt-spolecznosc, handel; owner: from level 5 like letters, no tax, the last 20 trades).
	Trade = {
		minLevel = 5, -- both sides' level (gold farming accounts), as Config.PlayerMail.minLevel
		changedDelay = 5, -- seconds of the countdown after an offer changed once someone had accepted (else TradeConfirmDelay)
		declineCooldown = 60, -- seconds before the same player may invite again after a refusal
		historyMax = 20, -- finished trades kept on the character (Types.TradeRecord)
		logStore = "Vaelthorn_TradeLog_v1", -- DataStore of the same records for the staff (key = trade id)
	},

	-- World generation (S08): warn when a generated map exceeds this many parts (a map may set a stricter
	-- `maxParts`, S21).
	MaxPartsPerMap = 8000,
	-- 2026-12-24 (perf/budowa): the background build of the world (World/WorldBuilder, Logic/BuildPace). `slice`: seconds
	-- of work before the build gives the frame back: `startup` before anyone can play, `empty` while nobody stands in the
	-- world, `play` while somebody plays, `wanted` while a character waits for ground still to come or stands within
	-- `near` studs of the closed edge of the built world. A run past its slice rests one frame per slice it took, at most
	-- `maxRest`. `rebuild`: what an admin rebuild writes again round
	-- its map. `longRun`: a background run without a pause worth a warning.
	-- `tell`: seconds between the background build's "at work" lines in the log.
	-- `nodesPerStep`: gathering nodes placed per frame when a map stands.
	WorldBuild = {
		slice = { startup = 0.25, empty = 0.025, play = 0.005, wanted = 0.012, rebuild = 0.01 },
		maxRest = 10,
		near = 200,
		longRun = 0.1,
		tell = 60,
		nodesPerStep = 4,
	},

	-- Zone detection interval (s).
	ZoneCheckInterval = 0.5,
	-- Players within this radius see someone's level-up effect.
	EffectRadius = 150,

	-- Items (DESIGN §5.5, §9).
	PotionCooldown = 6, -- seconds, per potion kind; walka-E: one interval at every level (was 1.5 x a level curve)
	-- S122 (DESIGN-17 §3): Elixir of Wholeness (potion_full): own cooldown, uses per character and UTC day. Where it
	-- does not work: Logic/UseBlocks.LISTS.fullElixir.
	FullElixir = { cooldown = 180, dailyLimit = 10 },
	-- S122 (DESIGN-17 §3): Cloak of Luring (account.lure). Owner 2026-12-11: used on a key (Data/Keybinds "lure", V) or
	-- its HUD button: one use pulls every ordinary idle monster within `radius` studs and `levelGap` levels onto the
	-- player at once (at most `maxPulled` fighting the player), then waits `cooldown` s (a use that pulls nothing does
	-- not start it); `pullThreat` = threat of the pull (any real hit outweighs it); `tick` = LureService loop step.
	-- walka-E (owner 2026-12-15, walka-tempo P6): at most 6 fighting (was 15: 9 monsters killed a Warrior in ~9 s).
	Lure = { cooldown = 30, radius = 40, levelGap = 10, maxPulled = 6, pullThreat = 1, tick = 1 },
	-- S134d: Auto Potions (account.autoPotion, Logic/AutoPotion): the HP / class resource thresholds the player may set
	-- (% of the maximum, `step` apart; 0 switches a threshold off), the default thresholds, the AutoPotionService loop
	-- step and how often "no potion" may be said per kind (s). Where it does not work: Logic/UseBlocks.LISTS.autoPotion.
	-- walka-E (owner 2026-12-15): in a dungeon run the HP threshold counts at most `dungeonMaxPct` and a kind is drunk
	-- only after it has been wanted for `dungeonDelay` s (a human's reaction, not a 0.25 s reflex).
	AutoPotion = {
		minPct = 10,
		maxPct = 90,
		step = 5,
		hp = 50,
		res = 30,
		tick = 0.25,
		noneEvery = 60,
		dungeonMaxPct = 60,
		dungeonDelay = 0.5,
	},
	-- S134d: Auto Hunt (account.autoGrind, Logic/AutoGrind). The banked time runs only while hunting, at most
	-- `dailySeconds` per UTC day; `scrollSeconds` = one Scroll of the Hunt. AutoGrindService: loop step `tick`, the bank
	-- saved every `saveEvery` s; stops: no kill for `stuckSeconds`, `leaveMargin` studs outside the hunting ground,
	-- an Elite II / boss within `bossRadius`, HP under `stopHpPct` % without Auto Potions, fewer than `minFreeSlots`
	-- free slots with the autoLoot pass. Targets: ordinary monsters of the ground within `levelGap` levels, looked for
	-- `seekRadius` studs around the player (further: the next group of the ground).
	AutoGrind = {
		dailySeconds = 3 * 3600,
		scrollSeconds = 1800,
		tick = 1,
		saveEvery = 60,
		stuckSeconds = 60, -- walka-A (audit walka-autoatak P5): 180 burned paid time for 3 minutes
		leaveMargin = 40,
		bossRadius = 90,
		levelGap = 10,
		seekRadius = 60,
		arrive = 12, -- studs from a group's centre that count as "visited" on the round of the ground
		stopHpPct = 30,
		minFreeSlots = 1,
		-- owner 2026-12-11: the target is fought until it dies; only one whose HP has not gone down for this many
		-- seconds (unreachable) is given up, and left alone for skipSeconds
		giveUpSeconds = 20,
		skipSeconds = 30,
		-- walka-A (audit walka-autoatak P4): skills the hunt casts by itself (marked "A" on the bar) and the HP below which
		-- a marked heal is cast
		autoSkills = 3,
		healBelowPct = 60,
	},
	-- S132 (DESIGN-17 §9a): class looks; looks only, not balance (not in CONFIG_KEYS). maxPieces = procedural parts
	-- one character may wear (outfit + hairstyle + the S122 lure cape, Logic/CharacterLook.resolve); avatarScale =
	-- the Roblox avatar's scales allowed in "Show my Roblox avatar" (Logic/CharacterLook.clampScales: standard R15
	-- height +-5%, never wider or deeper than standard, no Rthro body type or proportions).
	CharacterLook = {
		maxPieces = 28,
		avatarScale = {
			height = { 0.95, 1.05 },
			width = { 0.9, 1.0 },
			depth = { 0.9, 1.0 },
			head = { 0.95, 1.0 },
			bodyType = { 0, 0 },
			proportion = { 0, 0 },
		},
	},
	-- S132: the paid look change at the barber (after the one free change of every character):
	-- max(goldMin, goldPerLevel x character level) gold (Logic/CharacterLook.changeCost): 2-15% of a level's income
	-- on 20 / 45 / 70 / 100 (tests/balance.spec "S132 look change"); goldMin covers levels 1-20.
	LookChange = { goldPerLevel = 15, goldMin = 300 },
	-- Owner 2026-12-08 (POPRAWKI1 #14): the Monk of Oblivion takes the EXP of the current level back to 0 (never a level
	-- down) for goldPerLevel x level gold, at least goldMin (Logic/ExpReset, ExpResetService). A gold sink outside the
	-- pace model (it only takes progress away). Owner 2026-12-11 ("too cheap"): 60 -> 200 (~1 h of farming / 17).
	ExpReset = { goldPerLevel = 200, goldMin = 2000 },
	-- Owner 2026-12-10: the same monk freezes the EXP (stay on a level: arena brackets, level-locked content); the EXP
	-- gained while frozen is lost (Logic/ExpFreeze, ExpFreezeService). Owner 2026-12-11: no longer a switch but a time
	-- bought for gold, one option = `seconds` for goldPerLevel x level (at least goldMin); a purchase while frozen adds
	-- to the time left, up to maxSeconds; unfreezing early is free (no refund). Farming gives ~210-350 x level gold an
	-- hour: 1 h ~ 20-30 min of farming, 1 week ~ 20-33 h.
	ExpFreeze = {
		options = {
			{ id = "1h", seconds = 3600, goldPerLevel = 100, goldMin = 1000 },
			{ id = "6h", seconds = 6 * 3600, goldPerLevel = 450, goldMin = 4500 },
			{ id = "1d", seconds = 24 * 3600, goldPerLevel = 1400, goldMin = 14000 },
			{ id = "1w", seconds = 7 * 24 * 3600, goldPerLevel = 7000, goldMin = 70000 },
		},
		maxSeconds = 14 * 24 * 3600,
	},
	-- przedmioty/depozyt (audyt-plecak2, owner 2026-12-15): the account vault (Logic/Deposit, DepositService). Starts at
	-- baseSize; the banker sells upgradeSlots more per step for character gold (a gold sink outside the pace model; ~2
	-- levels of income at 20, ~4-5 at 45-70, like the backpacks), the "Skarbiec" pass adds Products.VAULT_PASS_SLOTS on
	-- top. The account's gold in the vault (shared by the characters, no fee) is capped at maxGold.
	Deposit = {
		baseSize = 60,
		upgradeSlots = 10,
		upgradePrices = { 5000, 20000, 60000, 150000 },
		maxGold = 1000000000,
	},
	LootLifetime = 120, -- seconds a loot bag stays
	LootPickupRange = 12, -- studs (+ lag tolerance in LootService); "gather all" takes every bag you may take within it
	-- przedmioty/lup (audit 2026-12-15, owner): a bag is only its dropper's for `reserved` s, then anyone near may take
	-- it until it expires (personal reward bags stay the owner's); a free bag is sent to players within `shareRange`
	-- studs; Auto Hunt gathers its bags within `huntRange`; the plate counts down and blinks in the last `blink` s;
	-- near bags (`cluster` studs) share one plate; the HUD shows the free backpack slots at `fewSlots` or fewer; a
	-- party's equipment from rarity `queueFrom` (Heroic) goes by turns (Logic/PartyLoot), the rest at random.
	-- walka-B (audit walka-reakcje P2, P7): a new drop flies out of the dead monster's body (flySeconds s, an arc
	-- `arc` studs high) to a spot just past its edge (`gap` studs) towards us, several drops of one moment in a fan
	-- (`fan` degrees apart, within `fanWindow` s and `fanNear` studs; P7 "pick all at once" is the gather-all above).
	-- Looks only: the server's pickup point and range stay. The spot is at most `maxShift` studs from the server's
	-- point, so a prompt in range of the look is always within LootService's range + tolerance (12 + 4).
	Loot = {
		reserved = 60,
		shareRange = 45,
		huntRange = 40,
		blink = 20,
		cluster = 6,
		fewSlots = 5,
		queueFrom = 3,
		flySeconds = 0.45,
		arc = 2.5,
		gap = 1.2,
		fan = 28,
		fanWindow = 0.4,
		fanNear = 3,
		maxShift = 3.5,
	},
	DefaultCapacity = 20, -- inventory slots without a backpack item

	-- Live monsters allowed on one server (spawners stop when reached).
	-- S19: groups near players only (sleeping groups despawn after 90 s). S134i: 600 -> 700 (every region map full at
	-- once holds 644 monsters with the Elite II hideouts' Elite IIs and guards, tests/areaprofiles.spec)
	MaxActiveMonsters = 700,
	-- S6 (2026-12-17, PLAN §11, Logic/MonsterBudget; numbers and reasons in tools/balance_reasons.luau): which groups
	-- live and think. A group wakes within wakeRadius studs of a player (flat, |dy| < maxRise) and sleeps once every
	-- player is past keepRadius; the nearest groups get the budget first (MaxActiveMonsters less `reserve` for world
	-- events, quest monsters and lures); `spawnsPerTick` monsters at most per spawner pass (1 s); a sleeping idle group
	-- goes after sleepDespawn s, at once when the awake ones need room. A fresh group that would appear within
	-- hideRadius in front of a player (facing cos >= hideCone) with no cover waits up to hideWait s for a hidden moment;
	-- arriveGrace s after a player appears (moved arriveJump studs in one pass: join, teleport, wagon) nothing waits.
	-- `adapt`: every minute the cap drops by `step` (not under `floor`) while the AI pass takes over aiHotMs per frame
	-- or physics runs under physicsHot FPS, and comes back by `step` while the AI pass is under aiCoolMs.
	MonsterBudget = table.freeze({
		wakeRadius = 300,
		keepRadius = 360,
		maxRise = 300,
		reserve = 60,
		spawnsPerTick = 24,
		sleepDespawn = 90,
		hideRadius = 200,
		hideCone = 0.34,
		hideWait = 12,
		arriveGrace = 6,
		arriveJump = 120,
		adapt = table.freeze({ aiHotMs = 4, aiCoolMs = 2.5, physicsHot = 45, step = 50, floor = 400 }),
	}),

	-- How often (s) the server flushes batched state diffs. 0 = every Heartbeat.
	StateFlushInterval = 0,
	-- Sprint (S18, DESIGN §24): walk speed multiplier while the sprint key is held.
	SprintMultiplier = 1.35,
	-- Mounts (S96, docs/DESIGN-15.md §2): from character level `minLevel`. Riding walk speed =
	-- Stats.Formula.walkSpeed x mul (Logic/Mounts.speedMul: the mount's tier and level, see Mount below), times
	-- (1 + gear moveSpeed x gearOnMount / 100) with the usual 30 cap on the gear points; skill / path
	-- speed buffs and sprint do not apply, slows do (S63 speed factor). Mounting takes mountTime seconds standing
	-- still (mountTimeFast from mount level fastFromLevel); moving more than moveLimit studs, taking damage or using
	-- a skill interrupts it. Levels are raised in S97.
	-- Owner 2026-10-20 (Logic/LevelLock): a character this many levels or more above an Elite, an Elite II or a dungeon
	-- boss cannot hurt it (the world boss and ordinary monsters never locked).
	-- Owner 2026-12-11: an Elite II locks only from 25 levels above (byVariant overrides the gap per variant; dungeon
	-- bosses and their helpers keep `gap`).
	LevelLock = { gap = 10, byVariant = { elite2 = 25 } },
	-- Owner 2026-12-15 (mount tiers, docs/zespol/pety/R02/LICZBY.md §4, the "calmer" variant): every mount has a tier
	-- (Data/Mounts `tier`) and 5 levels. Tier t starts at baseMul + tierStep x (t - 1) and reaches the next tier's start
	-- at maxLevel (tier 1: x2.0 -> x2.15, tier 5: x2.6 -> x2.75). Gear moveSpeed counts x gearOnMount in the saddle
	-- (Logic/Mounts.walkSpeed). A level needs Condition (riding, feeding: Data/Mounts.CONDITION) and the stablemaster's
	-- shoeing (Data/Mounts.UPGRADE). moveLimit = studs the rider may move while mounting (not a speed cap).
	Mount = {
		minLevel = 20,
		baseMul = 2.0, -- owner: 1.6 -> 2.0 (a horse felt barely faster than the sprint, x1.35)
		tierStep = 0.15,
		maxLevel = 5,
		mountTime = 1.5,
		mountTimeFast = 1.0,
		fastFromLevel = 3,
		moveLimit = 2.5,
		gearOnMount = 0.5,
	},
	-- Client decorations (S20, DESIGN §3.7): chunk size and radius per "World detail" setting (studs).
	-- 2026-12-25: Workspace.Terrain.GrassLength is set by hand in Studio (0.2: the owner wants the monsters and mounts seen;
	-- scripts read it, they cannot write it). Over this much the server warns at its start (World/WorldBuilder).
	GrassLengthMax = 0.35,
	DecorChunk = 128,
	DecorRadius = { low = 250, mid = 400, high = 600 },
	-- Starting city (S21, docs/miasto/MIASTO.md §5): the client builds the "detail" level of buildings within
	-- TownDetailRadius and the "fine" level within TownFineRadius of the camera (per "World detail" setting);
	-- a building leaves when it is TownDetailHysteresis studs past the radius. At most TownDetailPartsPerFrame
	-- parts are created per frame.
	TownDetailRadius = { low = 120, mid = 220, high = 400 },
	TownFineRadius = { low = 60, mid = 90, high = 120 },
	-- 2026-12-23 (miasto-plynnosc): the city's small props (flowers, fences, headstones, beds, barrels: Data/Kit.NEAR);
	-- at these distances 3 studs are about 2 % of the screen's height. No other map has slots of this level.
	TownNearRadius = { low = 80, mid = 140, high = 240 },
	-- miasto R24: the plain look of the fields outside the walls (the "far" level), as far as the shell streams; it goes when
	-- a furlong's models stand (the detail level)
	TownFarRadius = 512,
	TownDetailHysteresis = 40,
	TownDetailPartsPerFrame = 400,
	-- 2026-12-24: the least a lantern's or a lamp's light (tag "lamp") gives, so it lights the ground under it and not
	-- only its own glass (Util/BlueprintBuild).
	-- 2026-12-29: `night` times that under the open sky: where a few lamps met, stone, wares and people were plain white.
	LampLight = { range = 24, brightness = 2, night = 0.5 },
	-- S46: lights of the region's lava (and later of the caves) on at once, nearest to the camera first, per
	-- "World detail" setting (Controllers/RegionLightController).
	RegionLights = { low = 4, mid = 8, high = 12 },
	-- S48: lights on at once in a cave, crypt or boss chamber (nearest the camera; RegionLightController)
	-- S134h: low 8 -> 12 (a phone with low graphics sees more rooms); `player` = the soft light the local player carries
	-- underground (RegionLightController; looks only, outside the lamps' count)
	CaveLights = {
		low = 12,
		mid = 16,
		high = 24,
		player = { range = 32, brightness = 1.3, color = "#FFE2BC" },
	},
	-- Day and night on maps with `dayNight` (S21): one full day in real seconds; night (19:00-6:00) takes
	-- DayNightShare of it.
	DayLength = 2400,
	DayNightShare = 0.25,
	-- Monster looks (S24): the server waits CorpseSeconds before removing a dead monster; clients fade the look
	-- over the same time. Clients build the full look within fullIn studs of the camera (lowQuality: graphics
	-- quality "low"), hide it past fullOut (a 2-3 part silhouette stays) and destroy it past drop; at most
	-- partsPerFrame parts are created per frame, and at most maxAnimated looks (the nearest) are animated.
	CorpseSeconds = 1.6,
	MonsterLook = {
		-- owner 2026-12-07 ("dynamiczne"): a monster that dies near the camera lets out a puff of grey smoke, a ring on
		-- the ground and pale motes rising (no blood); sizes scale with its width (studs, clamped), none on low quality
		deathPuff = {
			range = 90,
			smoke = "#6E6A66",
			motes = "#FFE8B0",
			ring = "#D8D0C0",
			sizeMin = 1.2,
			sizeMax = 4,
			count = 12,
			ringSeconds = 0.5,
			-- walka-B (audit walka-reakcje P1, P5): the puff waits for the body to hit the ground (`delay` s) and stays low
			-- at its feet (`low` x the size: dust, not a cloud over the fall); an Elite's death rings gold, an Elite II's
			-- also flashes a light
			delay = 0.55,
			low = 0.6,
			elite = "#FFD27A",
		},
		-- walka-B (audit walka-reakcje P1): the body lies `hold` s and fades over `fade` s, looks only (the server
		-- removes it after CorpseSeconds): `lead` s before that a local copy of its look takes over (as a boss's clone),
		-- at most maxCopies at once and within `range` studs; otherwise (low quality, far) the look fades over the last
		-- `fallback` s of CorpseSeconds
		-- (`plateLinger`: s the HP plate stays after the death, its bar draining to zero)
		corpse = { hold = 1.6, fade = 1, lead = 0.15, maxCopies = 4, range = 90, fallback = 0.6, plateLinger = 0.35 },
		fullIn = 160,
		fullOut = 180,
		fullInLow = 110,
		fullOutLow = 130,
		-- 2026-12-26 (night test: monsters past fullIn were smooth pawns, a ball on a ball): a look with a real model (one
		-- skinned mesh, cheaper than a generated look) shows it as far as monsters live (MonsterBudget.wakeRadius), and
		-- past meshOut nothing: the silhouette is only for the moment its model loads (bosses keep their dark one)
		meshIn = 300,
		meshOut = 320,
		meshInLow = 200,
		meshOutLow = 220,
		drop = 360,
		partsPerFrame = 300,
		checkEvery = 0.25,
		maxAnimated = { touch = 25, desktop = 60 },
		-- 2026-12-24 (lagi): poses per second of a biped / quadruped look (a pose is the client's dearest script): every
		-- frame within `smooth` studs of the camera (a boss at any distance), `midRate` up to `mid`, `farRate` past it,
		-- `hiddenRate` behind the camera (past `hiddenFrom` studs, more than acos(hiddenDot) off its look)
		beat = {
			smooth = 50,
			mid = 100,
			midRate = 30,
			farRate = 15,
			-- (2026-12-26: real models past `distant`, seen since the silhouettes went)
			distant = 160,
			distantRate = 6,
			hiddenRate = 8,
			hiddenFrom = 14,
			hiddenFromBoss = 40,
			hiddenDot = 0.25,
			-- a monster standing idle (no fight, no step, no action within calmAfter s), past calmFrom studs
			calmRate = 20,
			calmFrom = 25,
			calmAfter = 3,
		},
		-- S117 (DESIGN-16 §8, looks only; the server's windups, areas and corpse time stay): the push of a hit on a
		-- generated monster away from its attacker (body lean in rad, shift in studs at scale 1; Logic/Gait.hitLean),
		-- bosses lean less (x bossHitScale), one flinch per model at most every hitEvery s; a summoned boss helper
		-- climbs out of the ground in summonRise s, the first summonFxMax of a wave with dust and cracks; a dead boss
		-- leaves a clone of its look that breaks up in light over bossDeathSeconds (Data/BossMotions death.seconds may
		-- override it); Grimrok's leap flies the last leapArc s of its windup; the death of a generated monster lasts
		-- deathSeconds (inside CorpseSeconds); the phase roar lasts roarSeconds unless Data/BossMotions says otherwise
		-- and its aura flashes phaseLight s.
		hitLean = 0.18,
		hitPush = 0.25,
		bossHitScale = 0.35,
		hitEvery = 0.1,
		summonRise = 0.8,
		summonFxMax = 4,
		bossDeathSeconds = 4,
		leapArc = 0.35,
		deathSeconds = 0.8,
		roarSeconds = 1.2,
		phaseLight = 0.4,
	},
	-- Monster telegraphs 2.0 (S117, Logic/Telegraph): the area fills from the edge to the centre over the windup,
	-- the rim pulses faster towards the end, the area flashes at the blow and fades. Telegraphs over maxActive use
	-- the simple version (outline + moving front only). Segments: circle / ring band pieces (low quality: segmentsLow).
	Telegraph = {
		maxActive = 16,
		segments = 24,
		segmentsLow = 12,
		-- S160 (owner 2026-10-21: "boss abilities are barely visible"): every layer stronger. The rim 0.35 -> 0.7
		-- studs and at least rimShare of the radius (a 20-stud circle gets a 1-stud rim), the dark under-rim 0.25 ->
		-- 0.45 and far less transparent (underAlpha: it carries the contrast on snow and sand), the area 0.85 -> 0.62
		-- and the filling band 0.8 / 0.45 -> 0.55 / 0.25 transparent; band and area are Neon (they glow in dark
		-- dungeons), the edges of cones and lines stand thicker (grass and slopes no longer swallow them)
		rimWidth = 0.7, -- studs: the bright rim
		rimShare = 0.05, -- S160: the rim is at least this share of the radius
		underRim = 0.45, -- studs: a dark rim under / outside it (contrast on snow)
		underAlpha = 0.2, -- S160: transparency of the dark under-rim
		fillFrom = 0.55, -- transparency of the filled band at the start of the windup
		fillTo = 0.25, -- ... and at its end
		areaAlpha = 0.62, -- transparency of the whole area from the first frame (where the blow will land)
		areaPulse = 0.18, -- S160: the area's transparency swings by this much with the rim pulse
		chaseSpeed = 1.6, -- S160: turns per second of the bright light running round the rim (faster at the end)
		pulseSlow = 0.5, -- seconds per rim pulse at the start
		pulseFast = 0.12, -- ... and at the end
		flashSeconds = 0.12, -- the whole area brighter and whiter at the blow
		fadeSeconds = 0.25, -- then it fades
		safePulse = 0.3, -- seconds before the blow the safe centre of a ring pulses
		shakeRange = 60, -- studs: players farther feel no boss shake
		lift = 0.2, -- studs above the ground
		-- on top of it in caves and crypts: their Blender floors (tracks, planks, moss, lake) reach 0.55 over the ground;
		-- the boss halls' stay under `lift` (tests/bosshalls.spec)
		caveRaise = 0.4,
		edgeThick = 0.45, -- S160: studs of height of the rim parts of cones and lines (they poke out of grass)
		lightRange = 1.1, -- S160: a big blow's ground light reaches this x its radius (dark dungeons), at most 40
		-- S134 (bosses 2.0): a big blow to dodge has a thicker rim. Audit lochy R01 (owner 2026-12-15, WSPOLNE §4,
		-- Logic/TelegraphCue): the RIM says what to do, the inside the element: orange = get out (every blow, the mark
		-- dashed), gold = stand together (only the shared circle), blue = the safe place (a ring's centre, the thawed
		-- circle), a lethal blow = white and black stripes (`stripes` pieces round a circle). The inside of the split
		-- circle and of a mark (and the marked one's glow): mechanicColors
		rimWidthAvoid = 1.3,
		cue = {
			run = "#FF7A14",
			together = "#FFE04A",
			safe = "#4FC8FF",
			stripes = { "#FFFFFF", "#141414" },
			stripeCount = 5, -- at most 5 (TelegraphCue.MAX_PAIRS)
			dashCount = 5, -- the mark's dashed rim: this many dashes round it
		},
		mechanicColors = { split = "#FFE04A", mark = "#A35BFF" },
		markRange = 60, -- studs: the marked player's glow shows for players this close (and the marked one)
		tagHeight = 4, -- studs above the split circle of its "Together" label
		-- S134e: a lethal blow (an Elite II's Crushing Blow): the thick rim of a big blow and a faster pulse at the end
		-- (seconds per pulse instead of pulseFast); audit lochy R01: striped white and black (cue.stripes) over a pale
		-- inside (lethalArea) instead of the dark crimson (owner's ban on dark red glows)
		lethalArea = "#E8E8EC",
		pulseLethal = 0.07,
		-- audit lochy R01 (P3): a "tele" event carries its server time (t0); the client starts the area that much later
		-- (at most pingMax s) so it fills with the server's blow, and the server spares a fighter who would be out of
		-- the area within areaGrace s at its pace (Data/Combat.areaGrace)
		pingMax = 0.3,
		underColor = "#140C0A", -- S160: the dark under-rim
		-- Studio review 2026-10-21 (Hrimvald's stomp ring and Vaelgrath's mark pale on snow, Azgor's meteor orange on
		-- lava): the colours follow the ground under the telegraph (Logic/BossCast.onGround). Where the vivid rim
		-- stands out less than `rimMin` against it: on a light ground (luminance at least `light`: snow, ice, sand)
		-- the rim, the front and the area turn deep (the same hue towards black, at most `deepMax`) and the dark
		-- under-rim widens by `underLight`; on a ground of the rim's own hue (within `sameHue` of a turn, saturation
		-- at least `sameSat`: lava under fire), and on a mid-dark one the dark under-rim does not mark either (grey
		-- rock), the rim turns white-hot (towards white, at most `hotMax`) and the under-rim widens by `underHot`
		ground = {
			rimMin = 3,
			light = 0.35,
			deepMax = 0.85,
			sameHue = 0.1,
			sameSat = 0.35,
			hotMax = 0.8,
			underLight = 1.8,
			underHot = 1.5,
		},
	},
	-- S160 (owner 2026-10-21): the cast bar over a boss or an Elite II with the ability's name (Vfx/BossCastBar,
	-- Logic/BossCast), the warning banner of a big attack for players within bannerRange studs (one per bannerGap s),
	-- and the rim's colour made vivid (saturation at least minSaturation unless the colour is a grey under greyBelow,
	-- brightness at least minValue, luminance at least minLuminance)
	BossCast = {
		barRange = 160, -- studs: the cast bar shows within this distance of the camera
		bannerRange = 90,
		bannerGap = 1.5,
		bannerSeconds = 2.2, -- the banner stays at least this long (or the windup)
		minSaturation = 0.7,
		greyBelow = 0.15,
		minValue = 0.95,
		minLuminance = 0.3, -- a deep red or blue rim is lifted towards white until it is this bright
	},
	-- Interactive map and the guide (S25, DESIGN §23): a target counts as reached within `arrive` studs
	-- (`arriveNpc` for NPCs, who stand behind their counter); the path is recomputed when the player is more than
	-- `deviate` studs off it, at most once every `recompute` seconds; markers every `spacing` studs up to `ahead`
	-- studs in front of the player from a pool of `pool` parts. Pathfinding goes at most `pathRange` studs at once
	-- (the client only knows the streamed world); farther goals get a partial path towards them. `maxMarks`
	-- own map marks per character.
	-- Owner 2026-12-07 (automatic walks stuck on trees): the pathfinding agent (`agentRadius`, `agentHeight`, water
	-- `waterCost`); a walk that gets less than `stallGain` studs nearer its waypoint in `stallTime` seconds is stuck
	-- (Logic/WalkStall: jump, new path, a `sidestep`-stud step aside for `sidestepTime` s, new path, give up), and
	-- `stallRecover` studs nearer the goal forget the earlier stalls. The run to a clicked enemy takes a path round
	-- what stands between (at most once every `approachRepath` s, again when the enemy moved `approachMoved` studs).
	Nav = {
		agentRadius = 2,
		agentHeight = 5,
		doorRadius = 1, -- the body itself: the second try, for doors narrower than the agent
		detourRatio = 5, -- a way on foot this many times the straight line (and detourMin studs) longer: try jumps
		detourMin = 200,
		waterCost = 20,
		stallTime = 0.6,
		stallGain = 0.5,
		stallRecover = 8,
		sidestep = 5,
		sidestepTime = 0.6,
		approachRepath = 0.5,
		approachMoved = 6,
		arrive = 6,
		arriveNpc = 9,
		deviate = 10,
		recompute = 2,
		spacing = 4, -- 2026-12-15 (audit R01 P5): lamp dust, 50 grains over 200 studs
		ahead = 200,
		pool = 50,
		pathRange = 400,
		waypointReach = 3.5,
		maxMarks = 8,
		-- owner 2026-12-09: a left click on the ground walks there (ClickMoveController): the farthest click taken
		-- (studs from the character) and how near the spot counts as arrived
		clickRange = 320,
		clickArrive = 2,
		-- open world S3 (audit R01 nawigacja P3/P4): the route from the character is recomputed every `routeEvery` s;
		-- the bar offers the wagon when walk to the wagoner + ride (fade + `wagonLoad` s of loading) + walk on beats
		-- walking by `wagonGain` s or more (not balance: UI timing)
		routeEvery = 0.5,
		wagonLoad = 5,
		wagonGain = 30,
	},
	-- Side quests (S27, DESIGN §20): at most `maxActive` at once, taken from `levelSlack` levels under the quest's
	-- level; the arc's last quest lets the player pick 1 of `choiceCount` items for their class (weapon + armour
	-- pieces, item level = quest level) of rarity `choiceRarity` (S30: 2 Unique, 3 Heroic for the arc's end). `use`
	-- interactions need the player within `useRange` studs of the anchor and break when moving more than
	-- `useMoveLimit` studs or taking damage (like gathering). The first `useSettle` s do not count: the server still
	-- sees a player who just rode up a few studs behind (not balance).
	SideQuest = {
		maxActive = 10,
		levelSlack = 2,
		choiceCount = 3,
		choiceRarity = { normal = 2, final = 3 },
		useRange = 10,
		useMoveLimit = 3,
		useSettle = 0.5,
	},
	-- Owner 2026-12-10 (the first hour): the golden world guide keeps leading a new character after the tutorial, up to
	-- this level (Logic/StoryGuide); not a balance number. start-R02 (owner 2026-12-15): 15 -> 20, the end of chapter I.
	Onboarding = {
		guideMaxLevel = 20,
		-- start-R02 (owner 2026-12-15, Logic/HudReveal): the HUD grows with the level after the tutorial; a view not
		-- listed shows when the tutorial ends. `peek`: from this level the views of a later level (`locked`) stand
		-- grey with a padlock and their level; the others stay hidden until their level.
		hud = {
			premium = 3,
			party = 3,
			friends = 3,
			season = 5,
			guild = 10, -- or once the character is in a guild
			rankings = 10,
			bloodmoon = 10,
			whatsnew = 10,
			vip = 20,
		},
		hudPeek = 18,
	},
	-- Quest marks (S98, DESIGN-15 §3.1): an offer more than `greyGap` levels under the character shows a grey "!"
	-- instead of a gold one.
	Quest = {
		greyGap = 6,
		contractBacklog = 3, -- S99: levels of backlog an existing character keeps at the first load after S99
		-- 2026-12-27: the tracker lists every quest under way; a list longer than this many lines scrolls
		trackerRows = 8,
		-- Q-nagrody (owner 2026-12-16): seconds the chapter card stays on the screen when not skipped (UI timing)
		chapterCardSeconds = 5,
	},
	-- Quest dialogue (S101b, DESIGN-15 §3.5): the only items an answer may give (`item` effect of Logic/Dialogue),
	-- id -> at most this many in one gift, once per character and quest. Small consumables only: no equipment, no
	-- currency (better gear stays in the drops).
	Dialogue = {
		gifts = {
			potion_hp_1 = 3,
			potion_mana_1 = 3,
			-- S103: chapter II of the story (Duskwood, 20-45): the potions of its level, below the quest rewards
			potion_hp_3 = 2,
			potion_hp_4 = 2,
			potion_mana_3 = 2,
			-- S104: chapter III (the Ashen Wastes, 45-70): one fire resistance elixir before the Wyvern Lair
			elixir_resFire = 1,
			-- S105: chapter IV and the finale (the Frost Peaks, 70-100): the great potions before the Grotto and the rite
			potion_hp_5 = 2,
			potion_mana_5 = 2,
			-- walka-E: the Medium potion (from 10) for chapter II answers before level 25 (the Large is from 25 now)
			potion_hp_2 = 2,
		},
	},
	-- NPC comments during quests (S101b, Logic/Barks + BarkController; client only, no effect on play). Seconds
	-- between any two comments (`gap`) and between the same quest + event (`sameEvent`), at most `perMinute` in a
	-- 60 s window; "near the objective" within `nearRadius` studs; the hint after `stuckAfter` seconds of play
	-- without progress (never in town), repeated every `stuckRepeat`; a comment on death at most every
	-- `deathRepeat`; the bubble over the speaker within `bubbleRange` studs (else the portrait box at the screen's
	-- edge), shown `bubbleSeconds` / `toastSeconds`; a comment held while the speaker's dialog is open waits at
	-- most `holdSeconds`.
	Barks = {
		gap = 20,
		sameEvent = 90,
		perMinute = 3,
		nearRadius = 35,
		stuckAfter = 480,
		stuckRepeat = 900,
		deathRepeat = 300,
		bubbleRange = 60,
		bubbleSeconds = 5,
		toastSeconds = 5,
		holdSeconds = 15,
	},
	-- Quest companion (S101b, Logic/Companion + CompanionService; studs and seconds): stands `followDist` from the
	-- player and walks once they are farther than `walkFrom`; teleports next to them past `catchUp` or after
	-- `stuckSeconds` without moving while walking; a leading companion stops, turns to the player and waits once
	-- they are farther than `leadWait` and walks on under `leadResume` (a following one hurries past `waitDist`, calm
	-- again under `resumeDist`); a stuck leader first repaths, then hops `stuckHop` studs along its route; lost = the player farther
	-- than `failDist` for `failSeconds` (back to the start, rejoined within `rejoin` of it); stays `arriveLinger`
	-- seconds after arriving; path legs at most `legMax` long; walk speeds `speedFollow` (at least the player's 16
	-- on foot, at most 2x: riding and sprinting players are caught up by teleport) and `speedLead`; the server loop
	-- ticks every `tick` seconds; companion lines at most every `lineGap` seconds; a leading companion aims
	-- `lookAhead` studs ahead along its route; a following one recomputes its path at most every `pathEvery` seconds.
	-- Owner 2026-12-08 (relog mid-escort): a leader that joins again (relog, back on its map) next to a player standing
	-- within `resumeRoute` studs of its route picks the walk up there instead of calling them back to its start.
	-- Owner 2026-12-11 (the leader must really run in front): `leadWait` / `leadResume` count along the route; it keeps
	-- `leadGap` studs in front of the player: at that gap it walks at `speedMatch` (the player's on foot), each stud
	-- closer `leadPull` faster up to `speedLeadMax`, farther slower down to `speedLead`; a player more than `leadLeap`
	-- studs ahead of it along the route gets it back in front of them (a jump leadGap ahead of them).
	-- Q-zasadzki (2026-12-16, owner: "płynnie, zwalnia na zakrętach, czeka na gracza"): a leader keeps `turnMin` of its
	-- speed where the road turns by `turnAngle` degrees or more within the next `turnLook` studs (Logic/Ambush.turnFactor);
	-- it passes a node of its plain route (its checkpoint, an ambush point) within `nodeReach` studs along the route; a
	-- wagon (escort `wagon`) rolls `wagonBack` studs behind it along the trail it walked.
	-- Owner 2026-12-07 ("animations are boring"): capes, tabards, stoles and cords of the Blender class kits swing with
	-- the character (Logic/ClothSway, Controllers/ClothController; pieces in Data/ClassKits.SWAY). Angles in radians:
	-- `pitch` at `runSpeed` studs/s forward, `fall` at `fallSpeed` studs/s down, `front` = share for pieces hanging in
	-- front, `roll` at full side speed, `flutter` the idle wave at `flutterHz`, `stiffness` = spring per second;
	-- characters further than `radius` studs from the camera stay still, at most `budget` characters per frame.
	-- Owner 2026-12-08 ("stroje się bugują"): a hanging panel never passes through the legs or the body: it keeps
	-- `margin` studs off them (Logic/ClothSway.bound), swinging out at most `maxSwing`.
	-- Studio review 2026-12-09 (walking: the knight's tabard stood out like a plank, the capes like wings, the druid's
	-- sash flew 45 degrees out): a rigid panel swings little (a walk trails a cape ~12 degrees, a run ~15), rides a thigh
	-- with no gap and at most ~29 degrees out (a hem may touch a leg at the top of a long stride), springs back faster.
	Cloth = {
		pitch = 0.32,
		runSpeed = 22,
		fall = 0.7,
		fallSpeed = 45,
		front = 0.35,
		roll = 0.12,
		flutter = 0.05,
		flutterHz = 2.1,
		stiffness = 10,
		radius = 90,
		hiddenFrom = 14, -- studs: past it a figure behind the camera does not swing
		midFrom = 25, -- studs: past them the cloth swings `midRate` times a second, past `farFrom` `farRate` times
		midRate = 20,
		calmRate = 30, -- near ones that stand still
		farFrom = 55,
		farRate = 12,
		budget = 24,
		margin = 0.02,
		maxSwing = 0.5,
		-- 2026-12-09: a leg may push a panel's top segment `push` times as far as it swings by itself (a robe's tube
		-- kicked back in a sprint rides the gown out instead of passing through it)
		push = 1.5,
		-- 2026-12-09: panels cut at their folds (Logic/ClothSway.chain): per fold down, a front flap follows the run
		-- `follow` times as much (it hangs), a back panel `trail` times (a cape bends out), the wave comes `lag` radians
		-- later and `flap` times wider, and the widest swing grows by `reach` of maxSwing
		fold = { follow = 0.6, trail = 1.3, lag = 0.9, flap = 1.25, reach = 0.3 },
		-- 2026-12-12 (owner: the cape "like cardboard on my back"): how much of the torso's lean a hanging panel makes
		-- up to hang plumb (Logic/ClothSway.hang)
		gravity = 1,
	},
	-- 2026-12-22: the lights a player carries (Logic/WornLights: worn light, outfit, aura, weapon, pet): at most `max`
	-- PointLights shine, `maxLow` on a phone or at low quality. The pieces of worn lights move for the `budget`
	-- (`budgetLow`) characters within `radius` studs of the camera, farther ones stand still.
	WornLights = {
		max = 2,
		maxLow = 1,
		radius = 120,
		budget = 24,
		budgetLow = 8,
	},
	Companion = {
		followDist = 6,
		walkFrom = 10,
		catchUp = 90,
		stuckSeconds = 4,
		waitDist = 28,
		resumeDist = 16,
		leadWait = 25,
		leadResume = 18,
		lostDist = 60, -- 2026-12-31: the marker leads to a waiting leader only when the player is this far from them
		leadGap = 15,
		leadLeap = 30,
		leadPull = 1.5,
		speedMatch = 16,
		speedLeadMax = 24,
		stuckHop = 6,
		failDist = 150,
		failSeconds = 20,
		rejoin = 20,
		arriveLinger = 6,
		meetDist = 25,
		meetReach = 5,
		meetSeconds = 4,
		legMax = 220,
		speedFollow = 18,
		speedLead = 12,
		tick = 0.25,
		lineGap = 30,
		lookAhead = 8,
		pathEvery = 1,
		resumeRoute = 40,
		turnMin = 0.6,
		turnAngle = 75,
		turnLook = 10,
		nodeReach = 8,
		wagonBack = 16, -- 2026-12-31 (was 9): the horse walks between them, the leader before its head
	},
	-- Story cutscenes (S102, Data/Cutscenes + Logic/Cutscenes + CutsceneController; client timing, not balance):
	-- fades last `fade` s, a chapter title stays `titleSeconds`, a line `lineMin`..`lineMax` s at `lineCharsPerSecond`
	-- characters per second; a far shot waits at most `streamWait` s for streaming; the controller checks for a queued
	-- scene every `idlePoll` s and starts one only after `calm` s without a fight; default focus height `lift`, eye distance `dist` and height `height` (studs); the card
	-- mode (no shot possible) dims the view by `cardDim`.
	Cutscene = {
		fade = 0.6,
		titleSeconds = 4,
		lineMin = 3,
		lineCharsPerSecond = 16,
		lineMax = 8,
		streamWait = 2,
		idlePoll = 0.5,
		calm = 3,
		lift = 4,
		dist = 22,
		height = 8,
		cardDim = 0.55,
	},
	-- Skills (S28, DESIGN §14): `breakpoints` turns the rank 5 / 10 breakpoints on (off = numbers only).
	Skills = {
		breakpoints = true,
		-- Seconds a skill pressed during the global cooldown / the cast waits to fire (client queue).
		queueWindow = 0.4,
		-- Owner 2026-11-10 (Logic/SkillAim): seconds a skill key stays down before it aims by hand (the preview at the
		-- cursor); a shorter tap aims at the enemy we fight by itself.
		holdToAim = 0.2,
		-- Review 2026-11-10 (Logic/SkillAim.escapeReach): studs past the jump's own length (15, 20 with 5B) within
		-- which the body of an enemy that is not selected sends a tapped Blink straight away from it, so the jump
		-- straight ahead lands at least this clear of every body (the owner's rule of 2026-10-31: never into the
		-- monster).
		escapeMargin = 4,
		-- studs a channel / beam / aim may drift from where it started (SkillService, Logic/Channel)
		channelMoveLimit = 2.5,
	},
	-- Skill visuals (S28): at most `maxActive` effects at once on a client; effects of other players farther than
	-- `simpleBeyond` studs use the simple version; low graphics quality halves particles and drops weapon trails.
	Vfx = {
		maxActive = 60,
		simpleBeyond = 60,
		lowParticles = 0.5,
		-- S112: textures (Data/VfxTextures; false = the old look everywhere), limits of live holders per device (a
		-- phone is touch without a keyboard), free holders kept per kind and key, particles of one Emit (after
		-- lowParticles), seconds a ground decal / glowing circle takes to fade out, default turn of a magic circle (rad/s)
		textures = true,
		holdersPerKey = 12,
		maxEmitters = { desktop = 120, touch = 48 },
		maxBeams = { desktop = 48, touch = 20 },
		maxDecals = { desktop = 24, touch = 12 },
		maxLights = { desktop = 16, touch = 6 },
		maxBurst = { desktop = 120, touch = 45 },
		decalFade = 0.35,
		spinStep = 0.6,
		-- S114 (DESIGN-16 §2.8): what one cast's impact may hold at once at its peak (holders and lights of
		-- Vfx/Library, Data/SkillFx pieces' cost); a skill over it loses trail pieces first, never its core. The
		-- skill juice on top has a budget of its own (juice.perCast below)
		-- owner 2026-12-08 ("mało particlow"): the limits above and perCast raised for the skill signatures (sg pieces,
		-- Vfx/SgKit: textured particles instead of neon parts)
		perCast = { emitters = 16, beams = 8, lights = 3, decals = 4 },
		-- S115 (Hunter and Mage, looks only): the cap of a projectile skill's flight (server/Skills/Types/Offense: 90
		-- studs/s up to 0.6 s), the fall of a storm meteor after its event (the server's points are random: the rock falls
		-- after the damage)
		shotMaxTime = 0.6,
		stormFall = 0.15,
		-- owner 2026-11-10 (skill juice: Data/SkillJuice, Logic/SkillJuice, Vfx/Juice; looks only): another player's
		-- skill plays othersShare of the particles, a phone touchShare; at most maxParticles per layer; the cast voice
		-- plays only when the first blow or shot comes at least voiceGap s after the cast (else the blow's own sound
		-- says it); a skill shakes the camera of players
		-- within shakeRange studs of its blow (others' skills x othersShake, our own at least ownFloor of the strength
		-- wherever they land); the punch's light fades over lightTime s from lightBrightness (the flare's: half)
		juice = {
			othersShare = 0.6,
			touchShare = 0.75,
			maxParticles = 30,
			voiceGap = 0.12,
			shakeRange = 40,
			othersShake = 0.5,
			ownFloor = 0.6,
			lightTime = 0.34, -- owner 2026-12-07: lights carry the skills (was 0.24 s, 4)
			lightBrightness = 6,
			-- 2026-12-09 (Studio round 14: a crimson blade's light at 5.4 over 21 studs washed the scene peach): a skill
			-- drawing its own look (SkillVfx sg) flashes its own lights too, so the juice's light there is bareLight x
			-- as bright and reaches bareRange x as far (a red skill's light is warm orange, Vfx/Juice)
			bareLight = 0.6,
			bareRange = 0.8,
			-- owner 2026-11-10 (DECYZJE: fewer particles on lower graphics, on a phone and for other players; in group
			-- fights on a phone the juice took the shared pools, so skill pieces, hit sparks and boss breaths were
			-- dropped): a juice layer takes an emitter, a beam or ground image, or a light only while `reserve` x the
			-- device's limit (maxEmitters / maxBeams / maxLights) stays free for everything else, rounded up
			-- (Logic/SkillJuice.room): a phone keeps 10 of 24 emitters (one cast's own pieces, a boss breath and a hit
			-- spark), 5 of 10 beams and ground images, 3 of 6 lights (one cast's and a telegraph's); a PC 20 of 48, 10
			-- of 20, 6 of 12
			reserve = { emitters = 0.4, beams = 0.5, lights = 0.5 } :: { [string]: number },
			-- owner 2026-11-10 (review: Snarefield's five snares, a chain's links, a heal's further targets, the
			-- springs of one trap and a storm's opening with its first bolt each punched in full at once): the punches
			-- of one caster's skill landing within `together` s of each other are one moment: one plays in full, the
			-- next `beats` only their core and ring, the rest none (Logic/SkillJuice.momentPunch); the skill's own
			-- pieces still play on every target. Links and snares come 0.06 s apart (a frame or two late on a slow
			-- phone), waves and strikes 0.2 s and more; Double Shot's 0.15 s shots may share a moment, all fit in it
			together = 0.15,
			beats = 2,
			-- what the juice of one cast holds at its peak (our own skill near the camera on high: the flare's core and
			-- motes, the punch's core, spray, puff and chips, its lightning arcs, its ground ring, two lights, and the
			-- cores and rings of the `beats` punches landing with it), the same columns as perCast
			-- (tests/skillmotion.spec checks both for every skill); its beams and ground images fill a phone's beam
			-- share (5)
			perCast = { emitters = 8, beams = 2, lights = 2, decals = 3 },
		},
		-- owner 2026-11-10: the camera kick of every shake (Logic/CameraShake, Vfx/CameraShake; bosses, heavy hits on
		-- us, big skills): studs of a strength-1 kick, its time (base + per x strength s), the strongest strength
		-- taken, the cap of all kicks together (studs per axis) and the share per graphics level (settings.quality)
		shake = {
			studs = 0.75,
			base = 0.16,
			per = 0.22,
			maxStrength = 1.5,
			maxStuds = 1.2,
			level = { low = 0.6, medium = 0.85, high = 1 } :: { [string]: number },
			-- walka-B: the springy return of a jolt (Hz): slow enough for 30 frames a second
			hz = 9,
			-- 2026-12-23: the zoom of our own signature blow (Data/SkillJuice weight `zoom`, degrees of FieldOfView at most
			-- zoomMax): closing in over zoomIn s, back over zoomOut s
			zoomMax = 3,
			zoomIn = 0.05,
			zoomOut = 0.25,
		},
	},
	-- Sound effects (S111, DESIGN-16 §3, Data/Sfx, SfxController): positional voices at once (a phone is touch without a
	-- keyboard), 2D interface voices, the same key again within `repeatWindow` s is dropped, nothing positional
	-- farther than `maxDistance` studs from the camera (= EffectRadius); volume factor by who caused the sound and an
	-- extra factor for others' sounds on low quality (DESIGN-16 §0.2.4). Looks, not balance.
	Sfx = {
		maxVoices = { desktop = 16, touch = 10 },
		uiVoices = 4,
		repeatWindow = 0.05,
		maxDistance = 150,
		priorityVolume = { own = 1, party = 0.85, other = 0.6 } :: { [string]: number },
		lowQualityOther = 0.5,
		previewWait = 3, -- seconds AnimLab `sfx` / `sfx try` waits for a sound to load before it answers
		allEvery = 1.5, -- seconds between two keys of AnimLab `sfx all`
		-- 2026-12-23 (docs/zespol/animacje/E00 P5, Vfx/SkillSounds): the weapon swings swingLead s before a Warrior's blow;
		-- a long focus repeats its voice every focusEvery s (a held draw every drawEvery s), never in its last focusRest
		-- s; the draw of a skill is drawVolume x a basic attack's; the tail comes tailDelay s after a heavy blow, the
		-- second one (signature skills, not on a phone) tailGap s later at tailSecond of its volume
		skill = {
			swingLead = 0.12,
			focusEvery = 0.35,
			drawEvery = 0.7,
			focusRest = 0.2,
			drawVolume = 1.4,
			tailDelay = 0.12,
			tailGap = 0.3,
			tailSecond = 0.7,
		},
		-- Audit R01 P7: the music dips by `amount` under a key with `duck` (level-up fanfare, legendary loot, a boss's
		-- big attack): down in `fadeIn` s, held `hold` s after the last such sound, back up in `fadeOut` s
		duck = { amount = 0.4, hold = 2, fadeIn = 0.15, fadeOut = 0.8 },
		-- Audit R01 P2: the own mount's hoofbeats: one step every `stride` studs travelled (horizontal), only faster
		-- than `minSpeed` studs/s and never closer than `minStep` s; the ground is looked for `probe` studs down
		hoof = { stride = 7, minSpeed = 6, minStep = 0.18, probe = 14 },
	},
	-- S110 AnimLab (docs/ANIMACJE.md, Studio + admin only): the stage floats `layout.height` studs above the admin;
	-- offsets in studs from its centre C (the actor stands in C facing -Z). Limits of the /animlab arguments.
	AnimLab = {
		layout = {
			height = 250,
			floor = {
				size = { 48, 1, 32 },
				color = "#8A8A8F",
				line = "#5A5A60",
				major = "#3E3E44",
				step = 1,
				majorEvery = 5,
			},
			backdrop = { color = "#6E6E73", height = 20 }, -- three walls: back (+Z), left, right
			actor = { 0, 0, 0 },
			target = { 0, 0, -6 }, -- dummy / monster facing the actor
			row = { from = { -20, 0, 10 }, gap = 2.2 }, -- the idle row of weapon mannequins behind the actor
			cameras = {
				front = { pos = { 0, 3, -14 }, look = { 0, 2.5, 0 } },
				side = { pos = { 14, 3, 0 }, look = { 0, 2.5, 0 } },
				threequarter = { pos = { 10, 5, -10 }, look = { 0, 2.5, 0 } },
				top = { pos = { 0, 22, 0.01 }, look = { 0, 0, 0 } },
				game = { pos = { 0, 9, 16 }, look = { 0, 2, -6 } }, -- behind and above, like the default game camera
			},
		},
		freezeMax = 10, -- seconds: freeze <t> accepts 0..freezeMax
		stepMax = 1, -- seconds: step <dt> accepts -stepMax..stepMax (not 0)
		stressMax = 30, -- mannequins of stress <n>
		stressEvery = 1.5, -- seconds between two skills of one stress mannequin
		loopGap = 0.6, -- seconds between the end of a looped motion and its next start
		freezeWait = 12, -- seconds AnimLabCall waits for a freeze before it answers
		settle = 2, -- seconds a replay waits at most for the effects of the previous one to end
		castWindup = 1.2, -- seconds of the windup of `mob <id> cast` (AnimationController: windup > 1 is a cast)
		-- Studio review 2026-10-21: with a look on the stage the cameras frame it, the actor and the cast bar (studs
		-- over the look's top, Vfx/BossCastBar sits above its name plate) with this much room; floor under a look
		-- that pokes out of the stage reaches this far past it
		frameMargin = 1.1,
		castBarAbove = 5,
		floorPast = 4,
		-- studio review 2026-10-21 (2): a look's root stays this many studs inside the stage floor (a big boss stands
		-- on it, its body over the extra floor); a look moves onto its lowest visible point when that is farther than
		-- footTolerance from the floor (Logic/Footing); the weapon row's labels: studs over the mannequin, the lift of
		-- every other one, width (share of two places of the row) and height in studs
		rootInside = 3,
		footTolerance = 0.05,
		labelAbove = 3.6,
		labelStagger = 0.9,
		labelWidth = 0.95,
		labelHeight = 0.55,
		comboGap = 0.6, -- S113: seconds between the steps of `attack <type> combo` (inside AttackMotions.COMBO_WINDOW)
		hitShow = 0.6, -- S113: seconds a `hit` / `flinch` motion lasts (freeze, loop, keys)
		stressRadius = 10, -- studs: the circle of the stress mannequins around the actor
		cameraPart = 0.4, -- studs: the invisible AnimLabCam_* parts
		lineWidth = 0.06, -- studs: grid lines (major lines twice as wide)
		wallThickness = 1,
		dummyColor = "#9A9AA0", -- the target mannequin
		vfxEvery = 1.5, -- S112: seconds between two pieces of `vfx all` (and a looped `vfx <piece>`)
		-- S117: `floor <name>`: the stage floor as light grass, snow or a dark cave (telegraph readability)
		floors = {
			grass = { material = "Grass", color = "#6E9A48" },
			snow = { material = "Snow", color = "#EEF2F6" },
			cave = { material = "Slate", color = "#2C2A28" },
		} :: { [string]: { material: string, color: string } },
	},
	-- Bosses (S30, DESIGN §16): every character may kill one boss `dailyRuns` times per UTC day.
	-- S134f: ready check at the dungeon gate (Logic/ReadyCheck): answers within `readyTimeout` s, then a
	-- `readyCountdown` s 3-2-1 before the party is moved in (not balance, outside the ledger).
	Boss = {
		dailyRuns = 3,
		readyTimeout = 20,
		readyCountdown = 3,
		-- audit lochy-R01 (owner 2026-12-15, Logic/DungeonRules): `returns` comebacks at the arena's entry per party and
		-- entry, standing up with `returnHp` of the health (P1); the run ends `furyGrace` s past the fury's start (P4:
		-- ~10 min, the real wall); a free dungeon waits `queueHold` s for the first leader in the gate queue (P5).
		returns = 3,
		returnHp = 0.5, -- the share of the max health a comeback stands up with
		furyGrace = 60,
		queueHold = 60,
	},
	-- S134f: party finder board (Logic/PartyFinder, PartyFinderService): level bands per target kind (the leader
	-- may only narrow them), listing lifetime (s), per-server cap, publish throttle (s). Not balance.
	PartyFinder = {
		eliteBelow = 12,
		eliteAbove = 5,
		groundBelow = 3,
		groundAbove = 5,
		invasionBand = 10,
		listingSeconds = 600,
		maxListings = 30,
		maxWant = 4,
		maxMembers = 5,
		publishEvery = 1,
		-- audit 2026-12-15: the board across servers (Finder/Global: a MemoryStore sorted map; reads every globalEvery s,
		-- at most globalCount entries; an own entry lives globalTtl s and is written again every globalWriteEvery s or at
		-- a change), at most maxShown listings to a client; the chat line of a matching listing at most once per
		-- notifyEvery s; "players near your level" = within nearBand levels; a join request waits requestSeconds s;
		-- an auto-renewed listing is renewed renewBefore s before it ends.
		globalMap = "finder1",
		globalEvery = 15,
		globalCount = 60,
		globalTtl = 120,
		globalWriteEvery = 45,
		maxShown = 40,
		notifyEvery = 120,
		nearBand = 5,
		requestSeconds = 30,
		renewBefore = 30,
	},
	-- S134f: after-fight meter (Logic/FightStats, FightLogService, FightLogController): shortest fight with a
	-- summary (s), summaries kept on the client, seconds the small card stays. Not balance.
	FightLog = {
		minSeconds = 5,
		keep = 5,
		cardSeconds = 12,
		-- walka-C: a fight with ordinary monsters ends this many seconds after the last blow; the client keeps this many
		-- of them besides the `keep` big fights; blows on the player kept for "Last hits".
		fieldIdle = 6,
		keepField = 5,
		lastHits = 8,
	},
	-- S134f: low health warning (Logic/LowHp, Hud/LowHpVignette): on below onPct, off above offPct (hysteresis),
	-- full strength at fullPct; heartbeat interval from beatSlow to beatFast (s); vignette alpha cap. Not balance.
	-- Owner 2026-12-29 ("light it up when I am low on HP"; he never noticed the old one): 25 -> 30 %, redder, stronger.
	LowHp = {
		onPct = 30,
		offPct = 35,
		fullPct = 14,
		beatSlow = 1.4,
		beatFast = 0.7,
		maxAlpha = 0.75,
	},
	-- Boss personal loot (S30, DESIGN §16): a personal Legendary is usable by the winner's class with chance
	-- `legendaryClassShare`; a personal Mythic is one of the boss's named items with chance `mythicNamedShare`
	-- (only those the winner's class can use), otherwise a rolled Mythic of a base usable by the winner's class.
	-- S87: a Mythic always fits the winner's class (no usable named item -> a rolled one, Loot.pickUsable).
	BossLoot = {
		legendaryClassShare = 0.8,
		mythicNamedShare = 0.5,
	},
	-- Upgrade gold (S32, Logic/Upgrade, DESIGN §6): round(ilvl x perIlvl(ilvl) x (N+1)^goldExponent), perIlvl =
	-- goldLow up to ilvl goldLowUntil, then rising linearly to goldHigh at ilvl 100 (before S32: 40 everywhere,
	-- +1 on a level 10 item cost more than all gold from level 10). +1..+3 on the weapon fits a level's income.
	-- S87 (balance plan C3, G9): goldHigh 40 -> 20 (+1..+3 was 1.7 levels of income at 100); 1-20 unchanged.
	-- S87 (balance plan C4): Legendary and Mythic items need a Legend Core from +legendCoreFrom (was +7).
	Upgrade = {
		goldLow = 4,
		goldLowUntil = 20,
		goldHigh = 20,
		goldExponent = 1.6,
		legendCoreFrom = 8,
	},
	-- W01: graphics levels (settings.quality "low" / "medium" / "high"; docs/WYGLAD.md §1: a separate low mode for weak
	-- phones). bloom multiplies Data/MapLooks bloom intensity; sunRays / clouds / farBlur switch those effects (far blur
	-- also needs a keyboard and mouse device); particles multiplies emitter rates (low keeps the S14 third).
	Graphics = {
		default = "high",
		-- W29 (Logic/GraphicsLevel): `shadows` = Lighting.GlobalShadows; `decor` = share of the small client decor
		-- (grass tufts, flowers, pebbles; DecorController) kept per chunk; `detail` = the highest "World detail" level
		-- the client builds at (nil = the player's setting: radii of the decor, the building detail and the region
		-- lights); `fill` / `under` = share of the client's filler trees / undergrowth kept (kit slots "tree:*" and
		-- "under:*" of the detail level, picked by position); `lights` = surface PointLights on at once (city lamps,
		-- fires, candles: the nearest; lava and crystals keep Config.RegionLights, caves Config.CaveLights; nil = all);
		-- `motion` = the shimmer and pulse of Legendary / Mythic item frames; `chevrons` = ground chevrons of the guide
		-- pointer; `plateEvery` = seconds between two distance checks of the nameplates; `fxRadius` = studs from the
		-- camera within which TownFxController animates flags, flickering lights and water shimmer; `npcRadius` = studs
		-- from the camera within which the owner's NPC models breathe and gesture (NpcAnimController; farther ones keep
		-- their relaxed stance), `npcRate` = their pose updates per second; W31: every NPC figure moves (the R15 ones in
		-- their outfits too), `npcMax` = at most this many of the nearest at once; owner 2026-11-10 ("the NPCs we walk
		-- up to look laggy"): the `npcSmooth` nearest within `npcSmoothRadius` studs move every frame;
		-- 2026-12-25 (lags): `npcDraw` = studs from the camera past which an NPC is not drawn at all (NpcController);
		-- owner 2026-11-10
		-- ("modele poruszają się nie poruszając głową"): the `heads` nearest monsters without bones within `headRadius`
		-- studs turn their heads (client/Anim/MeshHead: a bone added in code; the others move as one piece).
		levels = {
			low = {
				bloom = 0,
				sunRays = false,
				clouds = false,
				farBlur = false,
				particles = 1 / 3,
				shadows = false,
				decor = 0.5,
				detail = "low" :: string?,
				fill = 0.5,
				under = 0.35,
				lights = 12 :: number?,
				motion = false,
				chevrons = 4,
				plateEvery = 0.5,
				fxRadius = 90,
				npcDraw = 240,
				npcRadius = 60,
				npcRate = 15,
				npcMax = 6,
				npcSmooth = 2,
				npcSmoothRadius = 30,
				heads = 0,
				headRadius = 0,
			},
			medium = {
				bloom = 0.6,
				sunRays = true,
				clouds = true,
				farBlur = false,
				particles = 0.7,
				shadows = true,
				decor = 0.8,
				detail = nil :: string?,
				fill = 1,
				under = 0.75,
				lights = 32 :: number?,
				motion = true,
				chevrons = 7,
				plateEvery = 0.25,
				fxRadius = 150,
				npcDraw = 340,
				npcRadius = 100,
				npcRate = 30,
				npcMax = 12,
				npcSmooth = 4,
				npcSmoothRadius = 45,
				heads = 4,
				headRadius = 60,
			},
			high = {
				bloom = 1,
				sunRays = true,
				clouds = true,
				farBlur = true,
				particles = 1,
				shadows = true,
				decor = 1,
				detail = nil :: string?,
				fill = 1,
				under = 1,
				lights = 64 :: number?,
				motion = true,
				chevrons = 7,
				plateEvery = 0.25,
				fxRadius = 200,
				npcDraw = 450,
				npcRadius = 140,
				npcRate = 30, -- 2026-12-24 (lagi): 60 before; the `npcSmooth` nearest still move every frame
				npcMax = 20,
				npcSmooth = 8,
				npcSmoothRadius = 60,
				heads = 8,
				headRadius = 90,
			},
		},
		-- Seconds the post effects tween when the map or the level changes.
		fade = 1.5,
		-- W29 (Logic/AutoQuality): a touch-only screen whose short side is under this many pixels is a phone and
		-- gets "low" on its first entry; a larger touch-only screen "medium".
		phoneShortSide = 600,
	},
	-- W01: the "from above" camera (settings.cameraMode "top"): pitch below the horizon (degrees), the zoom range
	-- (studs from the character) and, underground (caves, crypts, boss chambers), a shorter reach and a flatter pitch.
	Camera = {
		topPitch = 55,
		topMin = 22,
		topMax = 70,
		topDefault = 42,
		underPitch = 42,
		underMax = 34,
		-- Studs kept between the camera and a wall it would pass through.
		wallMargin = 1.5,
		-- Audit R01 (sterowanie P5): the hidden Roblox zoom under the top camera stays at least this far (studs), so a
		-- hard scroll never drops it into first person (mouse locked in the middle, click-walk off)
		topRobloxMinZoom = 8,
		-- the Roblox default restored in the free mode
		freeMinZoom = 0.5,
		-- studs per press of I / O in the top mode (the wheel: CameraController WHEEL_STEP)
		keyZoomStep = 6,
	},
	-- W02: the asset kit (Data/Kit, ReplicatedStorage.Assets.Kit): models in place of the generators' trees, rocks and
	-- bushes. `enabled = false` (or the map in `skipMaps`) builds the old pieces, for comparing; the admin command /kit
	-- switches it for the running server and rebuilds the current map.
	Kit = {
		enabled = true,
		skipMaps = {} :: { [string]: boolean },
		-- W29 (W01 D2): a landmark slot ("landmark:*") at least this many studs tall or wide streams to every player
		-- (ModelStreamingMode Persistent), so it stays on the skyline past the streaming radius (512 studs)
		persistentSize = 30,
		-- W29: a placed kit model smaller than this (studs, its taller or wider side after scaling: bushes,
		-- undergrowth, small rocks) casts no shadow
		shadowMin = 6,
	},
	-- S134j (docs/DESIGN.md §6a, Logic/Reroll): bonus reroll at the smith. Essence of one attempt by rarity, gold
	-- ilvl x Upgrade.goldPerIlvl(ilvl) x goldMul (the upgrade gold curve), each earlier attempt on the item adds `growth`
	-- to the multiplier, at most `growthCap` (gold rounded, essence rounded up). The Stone of Transmutation pays the
	-- essence of one attempt, never the gold. S134j model (tests/Balance.targetsS134j): essence dust only (1 / 1 / 2 / 3
	-- dust Unique / Heroic / Legendary / Mythic; shards or crystals put 10 attempts at 8-60 h of the level's grinding
	-- essence, the sink at 5-15x the band's essence and one stone above 10% of 2 h; docs/DECYZJE.md S134j), goldMul 1.8;
	-- growthCap 3 and Mythic 3 dust keep a stone used on a capped attempt (9 dust) under 10% of 2 h of grinding.
	Reroll = {
		essence = {
			unique = { id = "essence_dust", n = 1 },
			heroic = { id = "essence_dust", n = 1 },
			legendary = { id = "essence_dust", n = 2 },
			mythic = { id = "essence_dust", n = 3 },
		},
		goldMul = 1.8,
		growth = 0.25,
		growthCap = 3,
		-- S156: the Scroll of Transformation rerolls every regular line at once for this many times one attempt's gold
		-- (the essence is paid by the scroll); it counts as one attempt
		allGoldMul = 3,
		-- S160k (owner 2026-10-21): "Change effect" rerolls one skill effect of a Legendary / Mythic item
		-- (Logic/EffectReroll) for gold ilvl x Upgrade.goldPerIlvl x effectGoldMul, the essence of its rarity and one
		-- Stone of Effect Transmutation (`effect_stone`), all together; no growth (the stone's daily limit is the cap)
		effectGoldMul = 3,
		effectEssence = {
			legendary = { id = "essence_dust", n = 4 },
			mythic = { id = "essence_dust", n = 6 },
		},
	},
	-- AUD-postac2 (audyt R01 postac-okno P6): player profiles. The last state of every character goes to a DataStore
	-- (key "p_<userId>": the account's characters by slot and the last one played) every saveEvery s while it changed
	-- and on leaving, so a friend, guild mate or ranking row on another server opens "state from 14:20". "Compare with
	-- me" marks a slot or a number ▲ / ▼ once the two differ by more than compareTolerance (a share). Not balance.
	Profile = {
		store = "Vaelthorn_Profiles_v1",
		saveEvery = 300,
		compareTolerance = 0.05,
	},
	-- Kronika Czynów (powroty/kronika 2026-12-15; Data/Achievements, Logic/Achievements): a deed's toast stays
	-- toastSeconds, the open book refreshes its lists at most every listRefresh seconds, the Kronika tab shows `nearest`
	-- deeds closest to done, the HUD tracker offers one deed by itself from hudPct of its goal, a profile shows
	-- profileShow proudest deeds. Not balance.
	Achievements = {
		toastSeconds = 5,
		listRefresh = 0.5,
		nearest = 3,
		hudPct = 0.9,
		profileShow = 3,
	},
	-- S153 (docs/DESIGN.md §11, Logic/Returning): the returning player's bonus. After at least awayDays without playing
	-- (account.stats.lastSeen) an account whose highest character has minLevel gets `seconds` of play in the world
	-- with +expBonus points of the expBonus stat (added to the blessing of Fortune), at most once per cooldownDays; the
	-- "What has changed" letter shows at most letterMax entries of Data/Changelog. Outside the pace model (like the
	-- login reward S100); Balance.targetsS153 reports what the hour is worth in levels.
	Returning = {
		awayDays = 7,
		seconds = 3600,
		expBonus = 100,
		cooldownDays = 14,
		minLevel = 10,
		letterMax = 6,
		-- powroty 2026-12-15: after welcomeDays+ days away the welcome card gives `welcome.potions` HP and class
		-- resource potions of the level's quality (Logic/LoginReward.potionQuality) and `welcome.stones` Return Stones;
		-- the letter opens on its own only after awayDays+ days (else a "!" on its menu tile)
		welcomeDays = 3,
		welcome = { potions = 3, stones = 1 },
	},
	-- audyt-spolecznosc 2026-12-15 (PartyService): a member who loses the connection keeps the place this long; back
	-- in time, they rejoin the party (and lead again, unless the lead was handed on by hand). Not balance.
	PartyReconnectSeconds = 180,
	-- Streaming (S20, decision in docs/DECYZJE.md): also set in default.project.json (Workspace properties).
	StreamingTargetRadius = 512,
	StreamingMinRadius = 128,
	-- walka-F (audyt walka-smierc): the death screen's "Defeated by..." card and the moment of death. `hits` blows within
	-- `window` s before death are kept (DeathService ring, Logic/DeathRecap); `levelGap` levels above = the "come back later"
	-- tip; `crowd` distinct attackers = the "one at a time" tip. A party Cleric with Resurrection on the bar within
	-- `clericRange` studs of the body shows "can resurrect you" + "Wait".
	-- The screen and the grey world come `screenDelay` s after death (the fall plays first, `fallSeconds`).
	DeathRecap = table.freeze({
		hits = 5,
		window = 10,
		levelGap = 5,
		crowd = 3,
		clericRange = 60,
		screenDelay = 0.8,
		fallSeconds = 0.9,
	}),
	-- S5 tunnel ways (PLAN §1 passes 2 and 3, §12 "shortcuts are harder"; places in Data/Terrain/Tunnels): the groups
	-- inside are stronger than the land round the mouths (`size` members at `level`, the top of the band the way
	-- opens), a few Elites (`eliteLevel`), and the traps take `trapDamage` of the victim's max HP `trapWarn` s after
	-- the creak (step out in time and nothing happens), then rest `trapCooldown` s. Respawn: seconds after a group's
	-- last member died.
	Tunnels = table.freeze({
		sciezka_przemytnikow = table.freeze({
			level = { 33, 36 }, -- 2026-12-29: 22-26 while the way opened at 20; its far end is the Troll Swamp (32-44)
			eliteLevel = { 35, 36 },
			size = 4,
			respawn = { 60, 60 },
			eliteRespawn = { 120, 120 },
			trapDamage = 0.12,
			trapWarn = 0.8,
			trapCooldown = 8,
		}),
		stara_sztolnia = table.freeze({
			level = { 47, 52 },
			eliteLevel = { 50, 53 },
			size = 4,
			respawn = { 60, 60 },
			eliteRespawn = { 120, 120 },
			trapDamage = 0.15,
			trapWarn = 0.7,
			trapCooldown = 8,
		}),
	}),
}

return table.freeze(Config)
