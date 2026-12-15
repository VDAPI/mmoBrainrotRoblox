--!strict
-- Leaderboards across servers (S124, DESIGN-17 §5): the boards of Data/Leaderboards on shared Roblox stores
-- (Leaderboard/Stores: OrderedDataStore, MemoryStore SortedMap, DataStore lists and metadata), a per-server cache of the
-- tops (Leaderboard/Cache) and the town board of the Hall of Fame (Leaderboard/TownBoard).
--   * Writes: a character's scores (Logic/Leaderboard.SCORERS, the character only) and its metadata (name, class, guild
--     tag, level) are queued on level change, once on entering the world and on leaving (forced), at most one write per
--     board and entry key every Config.Leaderboard.writeGap s; one worker thread writes them in order. A deleted
--     character's entries go away; its Hall of Fame entry stays for good.
--   * Exclusions: Config.AdminUserIds (excludeAdmins), characters with `lbHidden` (/lb hide) and below minLevel are
--     never written; excluded users are also filtered out on read.
--   * Reads: one board at most every Config.Leaderboard.refresh s per server; the town boards and the boards opened in
--     the Rankings window during the last idleBoard s are kept fresh; LeaderboardGet answers from the cache.
--   * Without DataStore access (Studio) everything runs in memory and the window says "this server only".
--   * Hall of Fame: the first Data/Leaderboards.HOF_SIZE characters of each class at Config.MaxLevel, ordered by
--     `character.reached100At` (LevelService; veterans get the time of their first entry after S124), with a toast and
--     an announcement on every server.
--   * S125 weekly ranking (exp_week_<week>; owner 2026-12-13: one board, levels gained, no brackets):
--     LevelService.ExpGained from Data/Leaderboards.WEEK_SOURCES adds the levels the EXP is worth up in
--     character.expWeek; the absolute week score goes to the week's SortedMap at most every writeGap s per key and on
--     leaving (Logic/Leaderboard.mergeWeekly: a retry never counts twice). After the week ends one server (the
--     "paid_<week>" lock in Config.Leaderboard.payoutStore) mails the top 3 Dragon
--     Shards and the timed title: marked as sent before each mail, so a crash loses at most one reward, never doubles.
--   * S125 guilds: GuildService calls SubmitGuild after every change of a guild record it made (the sum of the highest
--     member levels, Logic/Leaderboard.guildScore), throttled like every board.
-- API for S125–S130: KeyOf, Submit, Add, Remove, ListInsert, List, Snapshot, SubmitPlayer, IsGlobal, Refreshed;
-- S125 SubmitGuild.
--   * S126 arena boards (arena_<season>_<bracket>): fed by ArenaService through Submit / Remove; this service only
--     builds the player's line (Logic/Leaderboard.arenaMe) and removes the entries of a deleted or hidden character.
-- GuildService and MailService are taken lazily from the registry (GuildService takes this service lazily too).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local Cache = require(script.Parent.Parent.Leaderboard.Cache)
local Stores = require(script.Parent.Parent.Leaderboard.Stores)
local TownBoard = require(script.Parent.Parent.Leaderboard.TownBoard)

local Arena = require(Shared.Data.Arena)
local ArenaRules = require(Shared.Logic.ArenaRules)
local Binding = require(Shared.Logic.Binding)
local Clock = require(Shared.Util.Clock)
local Config = require(Shared.Config)
local Guild = require(Shared.Logic.Guild)
local ItemRoll = require(Shared.Logic.ItemRoll)
local Leaderboard = require(Shared.Logic.Leaderboard)
local Leaderboards = require(Shared.Data.Leaderboards)
local Log = require(Shared.Util.Log)
local LoginReward = require(Shared.Logic.LoginReward)
local Net = require(Shared.Net)
local Rng = require(Shared.Logic.Rng)
local Time = require(Shared.Logic.Time)
local Types = require(Shared.Types)
local WeekPoints = require(Shared.Logic.WeekPoints)

local log = Log.new("LeaderboardService")

local LeaderboardService = {
	Name = "LeaderboardService",
	Deps = {
		"DataService",
		"PlayerStateService",
		"CharacterService",
		"LevelService",
		"AnnounceService",
		"WorldService",
		"InventoryService",
	},
	-- (instanceId) after a board was read or changed on this server
	Refreshed = Cache.Refreshed,
}

local Registry: any
local DataService: any
local PlayerStateService: any
local CharacterService: any
local LevelService: any
local AnnounceService: any
local InventoryService: any
local GuildService: any
local MailService: any

local CFG = Config.Leaderboard

local throttle = Leaderboard.newThrottle()
local lastMeta: { [string]: Leaderboard.Meta } = {} -- key -> the metadata last queued from this server
local hofBusy: { [string]: boolean } = {} -- key -> a Hall of Fame write is running
local hofSettled: { [string]: boolean } = {} -- key -> in the list already, or the list was full (this session)
local working = false
local lastForcedRefresh = -math.huge

-- S125 / powroty/rankingi: weekly points and payouts
type WeekSnap = {
	userId: number,
	name: string,
	class: string,
	level: number,
	tag: string?,
	guildId: string?,
	guildMeta: Leaderboard.Meta?,
	guildUsers: { [string]: boolean }?,
	state: WeekPoints.State,
}
type ItemInstance = Types.ItemInstance
local LAST_WEEK = "@lastWeek" -- the town board's pseudo board of the last week's winners
local rng = Rng.new()
local dirtyWeek: { [Player]: boolean } = {} -- the week total changed since the last write
local weekBusy: { [Player]: boolean } = {}
local weekLast: { [number]: number } = {} -- userId -> os.time() of the last weekly write (writeGap)
local guildLast: { [number]: number } = {} -- userId -> os.time() of the last write to the guild's week entry
local guildPoints: { [string]: { at: number, p: { [string]: number } } } = {} -- "<week>|<guildId>" -> members' points
local claimBusy: { [Player]: boolean } = {}
local weekInFlight = 0 -- weekly writes still running (BindToClose waits for them)
local paidWeeks: { [number]: boolean } = {}
local paying = false
local dist: { [number]: WeekPoints.Dist } = {} -- week -> the last distribution this server read or scanned
local distBusy = false
-- the last paid week this server knows (from its payout or the record): winners for the window, the plan with user
-- ids (server only), the top-share line (points x SCALE)
local lastPaid: { week: number, winners: { Leaderboard.Winner }, plan: { Leaderboard.Payout }, cut: number? }? = nil
local wonToasted: { [string]: boolean } = {} -- "<week>|<entry key>" -> the winner saw the toast here
local history: { at: number, weeks: { { week: number, rows: { Leaderboard.Row } } } }? = nil
local TitleService: any

-- S60 pattern: GuildService depends on nothing here at Init time; S125 makes it depend on this service.
local function guildService(): any
	if GuildService == nil and Registry then
		local ok, service = pcall(Registry.Get, "GuildService")
		GuildService = if ok then service else false
	end
	return GuildService or nil
end

-- powroty/rankingi: the timed titles of the week, lazily.
local function titleService(): any
	if TitleService == nil and Registry then
		local ok, service = pcall(Registry.Get, "TitleService")
		TitleService = if ok then service else false
	end
	return TitleService or nil
end

-- S125: the mail service, lazily (it does not depend on this service, but nothing here needs it at Init time).
local function mailService(): any
	if MailService == nil and Registry then
		local ok, service = pcall(Registry.Get, "MailService")
		MailService = if ok then service else false
	end
	return MailService or nil
end

local function guildTag(player: Player): string?
	local gs = guildService()
	if not gs then
		return nil
	end
	local ok, data = pcall(gs.Data, player)
	return if ok and type(data) == "table" and type(data.tag) == "string" and data.tag ~= "" then data.tag else nil
end

local function excludedUser(userId: number): boolean
	return Leaderboard.excluded(userId, nil, Config.AdminUserIds, CFG)
end

local function excludedPlayer(player: Player, character: any): boolean
	return Leaderboard.excluded(player.UserId, character, Config.AdminUserIds, CFG)
end

-- Character score boards of this character (level and level_<class> in S124) with their instance ids now.
local function scoreBoards(character: any, now: number): { { def: Leaderboard.BoardDef, id: string } }
	local out = {}
	for _, def in Leaderboards.list do
		if
			def.scope == "character"
			and def.score ~= nil
			and def.kind ~= "list"
			and (def.class == nil or def.class == character.class)
		then
			table.insert(out, { def = def, id = Leaderboard.instanceId(def, Leaderboard.partsAt(def, now)) })
		end
	end
	return out
end

local function metaChanged(old: Leaderboard.Meta?, new: Leaderboard.Meta): boolean
	return old == nil or old.n ~= new.n or old.c ~= new.c or old.g ~= new.g or old.l ~= new.l or old.m ~= new.m
end

local function queueMeta(key: string, meta: Leaderboard.Meta, now: number)
	Cache.putMeta(key, meta)
	if metaChanged(lastMeta[key], meta) then
		lastMeta[key] = meta
		Leaderboard.queue(throttle, Leaderboard.META_BOARD, key, { meta = meta }, now, CFG.writeGap)
	end
end

-- Takes the entry of `key` off every score board of `character` (and its metadata).
local function removeCharacter(key: string, character: any)
	local now = os.time()
	for _, board in scoreBoards(character, now) do
		Leaderboard.queue(throttle, board.id, key, { remove = true }, now, CFG.writeGap)
		Cache.mergeLocal(board.id, key, nil)
	end
	if lastMeta[key] then
		lastMeta[key] = nil
	end
	-- KeyStore cannot delete a key: a marker stands for "no metadata" (Logic/Leaderboard.rows)
	Leaderboard.queue(throttle, Leaderboard.META_BOARD, key, { remove = true }, now, CFG.writeGap)
	Cache.putMeta(key, nil)
	Leaderboard.release(throttle, key)
end

-- S126: takes the entry of `key` off this season's arena boards of the character's bracket (every mode).
local function removeArena(key: string, character: any)
	local bracket = ArenaRules.bracketOf(character.level)
	if not bracket then
		return
	end
	local season = ArenaRules.seasonOf(Clock.now())
	for _, mode in Arena.MODES do
		local id = ArenaRules.boardId(mode, season, bracket)
		Leaderboard.queue(throttle, id, key, { remove = true }, os.time(), CFG.writeGap)
		Cache.mergeLocal(id, key, nil)
	end
end

-- Queues the scores and metadata of `character` under `key`. Returns false when the character is left out.
local function submitCharacter(player: Player, character: any, key: string, force: boolean?): boolean
	if excludedPlayer(player, character) then
		return false
	end
	if not Leaderboard.eligible(character, CFG) then
		if lastMeta[key] then
			-- fell below minLevel (admin /lvl down): the old entry would lie
			removeCharacter(key, character)
		end
		return false
	end
	local now = os.time()
	for _, board in scoreBoards(character, now) do
		local scorer = Leaderboard.SCORERS[board.def.score :: string]
		local score = scorer and scorer(character, now)
		if score then
			Leaderboard.queue(throttle, board.id, key, { score = score }, now, CFG.writeGap)
			Cache.mergeLocal(board.id, key, score)
		end
	end
	local tag = guildTag(player)
	local before = lastMeta[key]
	if tag == nil and force and character.guildId ~= nil and before then
		-- leaving: GuildService may have dropped the player's guild first (handler order is not fixed); still a member,
		-- so keep the tag written before (leaving a guild clears `guildId`)
		tag = before.g
	end
	queueMeta(key, {
		n = character.name,
		c = character.class,
		g = tag,
		l = character.level,
		u = player.UserId,
		t = now,
	}, now)
	if force then
		Leaderboard.release(throttle, key)
	end
	return true
end

-- Weekly Diligence Points (S125; powroty/rankingi 2026-12-15) -------------------------------------------------------

local function weekNow(): number
	return Time.weekNumber(Clock.now())
end

-- The week's entries live until the week ended + weekKeep (asked at every write), never longer than weekTtl.
local function weekTtl(week: number): () -> number
	return function(): number
		local left = Time.weekStart(week + 1) + CFG.weekKeep - Clock.now()
		return math.clamp(left, 60, CFG.weekTtl)
	end
end

local function weekStore(week: number): Stores.Board
	return Stores.sorted(Leaderboard.weekMapName(week), weekTtl(week))
end

local function guildWeekStore(week: number): Stores.Board
	return Stores.sorted(Leaderboard.guildWeekName(week), weekTtl(week))
end

local function weekState(player: Player): WeekPoints.State
	return WeekPoints.sanitize(PlayerStateService.Get(player, { "account", "weekPts" }))
end

local function setWeekState(player: Player, state: WeekPoints.State)
	PlayerStateService.Set(player, { "account", "weekPts" }, state)
end

-- The guild record of the player (GuildService.Data) or nil.
local function guildData(player: Player): any?
	local gs = guildService()
	if not gs then
		return nil
	end
	local ok, data = pcall(gs.Data, player)
	return if ok and type(data) == "table" and not data.disbanded then data else nil
end

-- The metadata of a guild's week entry and the set of its member accounts (userId texts).
local function guildMetaOf(data: any, now: number): (Leaderboard.Meta, { [string]: boolean })
	local count, highest = 0, 0
	local users: { [string]: boolean } = {}
	for _, m in if type(data.members) == "table" then data.members else {} do
		count += 1
		highest = math.max(highest, tonumber(m.level) or 0)
		if type(m.userId) == "number" then
			users[tostring(m.userId)] = true
		end
	end
	return { n = data.name, g = data.tag, l = highest, m = count, t = now, v = Guild.level(data) }, users
end

-- A copy of what a weekly write needs, taken before any yield (the character may leave meanwhile).
local function weekSnap(player: Player, character: any, state: WeekPoints.State): WeekSnap
	local data = guildData(player)
	local guildMeta, guildUsers = nil, nil
	if data then
		guildMeta, guildUsers = guildMetaOf(data, os.time())
	end
	return {
		userId = player.UserId,
		name = character.name,
		class = character.class,
		level = character.level,
		tag = if data and type(data.tag) == "string" and data.tag ~= "" then data.tag else nil,
		guildId = if data and type(data.id) == "string" then data.id else nil,
		guildMeta = guildMeta,
		guildUsers = guildUsers,
		state = table.clone(state),
	}
end

-- Writes the account's week total of a snapshot to the week's map, and (at most every guildWeekGap s, or `forceGuild`)
-- the member's points to the guild's week entry (yields). Accounts under weekMinPoints are not written (MemoryStore
-- memory). Returns ok.
local function writeWeekSnapNow(snap: WeekSnap, forceGuild: boolean?): boolean
	local state = snap.state
	local week = state.w
	local score = WeekPoints.score(state, week)
	if week <= 0 or score < CFG.weekMinPoints * WeekPoints.SCALE then
		return true
	end
	local entry = Leaderboard.weeklyEntry({
		userId = snap.userId,
		name = snap.name,
		class = snap.class,
		level = snap.level,
		guildTag = snap.tag,
		score = score,
		at = state.at,
		week = week,
	})
	local ok = weekStore(week).update(entry.key, function(current: any?): any?
		return Leaderboard.mergeWeekly(current, entry.value)
	end)
	if ok then
		Cache.putMeta(entry.key, entry.value.m)
		Cache.mergeLocal(Leaderboard.weekMapName(week), entry.key, entry.sortKey)
	end
	local guildId = snap.guildId
	local now = os.time()
	if guildId and snap.guildMeta and (forceGuild or now - (guildLast[snap.userId] or 0) >= CFG.guildWeekGap) then
		guildLast[snap.userId] = now
		local key = Leaderboard.guildKey(guildId)
		local meta = snap.guildMeta :: Leaderboard.Meta
		local okGuild, written = guildWeekStore(week).update(key, function(current: any?): any?
			return Leaderboard.mergeGuildWeek(current, snap.userId, score, meta, snap.guildUsers)
		end)
		if okGuild and type(written) == "table" then
			Cache.putMeta(key, meta)
			Cache.mergeLocal(Leaderboard.guildWeekName(week), key, written.s)
			guildPoints[`{week}|{guildId}`] = { at = now, p = written.p }
		elseif not okGuild then
			guildLast[snap.userId] = nil
		end
	end
	return ok
end

-- writeWeekSnapNow counted in weekInFlight: BindToClose waits for these writes too (S125 C2).
local function writeWeekSnap(snap: WeekSnap, forceGuild: boolean?): boolean
	weekInFlight += 1
	local called, ok = pcall(writeWeekSnapNow, snap, forceGuild)
	weekInFlight -= 1
	if not called then
		log:warn("weekly write of %d failed: %s", snap.userId, tostring(ok))
		return false
	end
	return ok
end

-- The weekly write of an online player (the worker, /rankweek flush). Another write of the same player is skipped.
local function writeWeekly(player: Player, forceGuild: boolean?)
	if weekBusy[player] then
		return
	end
	local character = PlayerStateService.GetCharacter(player)
	if not character or excludedPlayer(player, character) then
		dirtyWeek[player] = nil
		return
	end
	local snap = weekSnap(player, character, weekState(player))
	weekBusy[player] = true
	dirtyWeek[player] = nil -- points gained while this write yields mark it again
	weekLast[player.UserId] = os.time()
	local ok = writeWeekSnap(snap, forceGuild)
	weekBusy[player] = nil
	if not ok and player.Parent then
		dirtyWeek[player] = true -- the next round tries again
		log:warn("weekly write of %d failed; trying again later", snap.userId)
	end
end

-- The title of the last paid week for this account, once: a top-3 place -> the winners' title, inside the top share
-- (the record's `cut`) -> the top share's title ("Czołówka"). Given to the character in the world (the points belong
-- to the account). Called on entering the world, after a payout and when the week turns while playing.
local function grantWeekTitle(player: Player)
	local paid = lastPaid
	if not paid or PlayerStateService.GetPhase(player) ~= "playing" then
		return
	end
	local state = WeekPoints.roll(weekState(player), weekNow())
	if state.top >= paid.week then
		return
	end
	local rewards = Leaderboards.WEEK_REWARDS
	local title: string? = nil
	for _, p in paid.plan do
		if p.userId == player.UserId and p.title then
			title = p.title
		end
	end
	local points = if state.pw == paid.week then state.pp elseif state.w == paid.week then state.p else 0
	if not title and paid.cut and paid.cut > 0 and math.floor(points + 1e-6) >= paid.cut then
		title = rewards.topTitle
	end
	if not title then
		return
	end
	local titles = titleService()
	if not titles then
		return
	end
	local untilTs = Time.weekStart(paid.week + 1) + rewards.titleDays * 86400
	if Clock.now() >= untilTs then
		return
	end
	if titles.GrantTimed(player, title, untilTs) then
		state.top = paid.week
		setWeekState(player, state)
		Net.Fire(player, "Toast", "leaderboard.week.titleGot", { title = "@title." .. title .. "" }, "success")
	end
end

local function onExpGained(player: Player, gained: number, source: string?, _levels: number?, base: number?)
	if not Leaderboard.countsForWeek(source) then
		return
	end
	local character = PlayerStateService.GetCharacter(player)
	if not character or excludedPlayer(player, character) or PlayerStateService.GetPhase(player) ~= "playing" then
		return
	end
	local old = weekState(player)
	local week = weekNow()
	if old.w ~= week and old.w > 0 and dirtyWeek[player] then
		-- the week turned while playing: the old total goes to the old week's map first
		task.spawn(writeWeekSnap, weekSnap(player, character, old), true)
		dirtyWeek[player] = nil
	end
	local state, added = WeekPoints.gain(old, Clock.now(), character.level, base or gained)
	setWeekState(player, state)
	if old.w ~= state.w then
		grantWeekTitle(player)
	end
	if added <= 0 then
		return
	end
	dirtyWeek[player] = true
	if weekLast[player.UserId] == nil then
		-- the first write lands within one writeGap, spread so servers do not write in step
		weekLast[player.UserId] = os.time() - rng:int(0, CFG.writeGap)
	end
end

-- Due weekly writes (the worker, every second).
local function weeklyTick()
	local now = os.time()
	for player in dirtyWeek do
		if not player.Parent then
			dirtyWeek[player] = nil
			continue
		end
		if not weekBusy[player] and now - (weekLast[player.UserId] or 0) >= CFG.writeGap then
			task.spawn(writeWeekly, player)
		end
	end
end

-- The distribution of the week (WeekPoints.Dist): one record "dist_<week>" in the payout store, scanned again by one
-- server (a claim in the record) once it is distEvery s old. Every server reads it at most every distEvery s.
local function scanDist(week: number): WeekPoints.Dist?
	local ok, scores = weekStore(week).scan(CFG.distPages)
	if not ok then
		return nil
	end
	local list = {}
	for _, sortKey in scores do
		table.insert(list, WeekPoints.decode(sortKey))
	end
	return WeekPoints.dist(list, week, os.time())
end

local function refreshDistNow(week: number): boolean
	local now = os.time()
	local key = "dist_" .. week
	local okRead, record = Stores.payouts:get(key)
	if not okRead then
		return true
	end
	local known = WeekPoints.readDist(if type(record) == "table" then record.dist else nil)
	if known and now - known.at < CFG.distEvery then
		dist[week] = known
		return true
	end
	local okClaim = Stores.payouts:update(key, function(current: any?): (any?, string?)
		local r: any = if type(current) == "table" then table.clone(current) else {}
		local d = WeekPoints.readDist(r.dist)
		if d and now - d.at < CFG.distEvery then
			return nil, "fresh"
		end
		if r.job and r.job ~= game.JobId and now - (tonumber(r.claimAt) or 0) < CFG.distLockStale then
			return nil, "busy"
		end
		r.job = game.JobId
		r.claimAt = now
		return r, nil
	end)
	if not okClaim then
		if known then
			dist[week] = known
		end
		return true
	end
	local fresh = scanDist(week)
	if not fresh then
		return true
	end
	dist[week] = fresh
	Stores.payouts:update(key, function(current: any?): (any?, string?)
		local r: any = if type(current) == "table" then table.clone(current) else {}
		r.dist = fresh
		r.job = nil
		return r, nil
	end)
	return true
end

local function refreshDist(week: number)
	if distBusy then
		return
	end
	distBusy = true
	local okRun, err = pcall(refreshDistNow, week)
	distBusy = false
	if not okRun then
		Stores.warnOnce("weekly distribution", err)
	end
end

-- The payout record of `week` (yields): (ok, record?).
local function payoutRecord(week: number): (boolean, any?)
	return Stores.payouts:get("paid_" .. week)
end

-- "Your place" once per server for an online winner of the last paid week.
local function toastWinners()
	local paid = lastPaid
	if not paid then
		return
	end
	for _, player in Players:GetPlayers() do
		if PlayerStateService.GetPhase(player) ~= "playing" then
			continue
		end
		for _, p in paid.plan do
			local mark = `{paid.week}|{p.key}`
			if p.userId == player.UserId and not wonToasted[mark] then
				wonToasted[mark] = true
				Net.Fire(player, "Toast", "leaderboard.week.won", { place = p.place }, "success")
			end
		end
		grantWeekTitle(player)
	end
end

local function rememberPaid(week: number, record: any)
	if lastPaid and lastPaid.week > week then
		return
	end
	lastPaid = {
		week = week,
		winners = if type(record.winners) == "table" then record.winners else {},
		plan = if type(record.plan) == "table" then record.plan else {},
		cut = tonumber(record.cut),
	}
	toastWinners()
	Cache.Refreshed:Fire(LAST_WEEK)
end

-- Updates the payout record while this server holds the lock ("busy" otherwise).
local function updateOwned(week: number, fn: (record: any) -> (any?, string?)): (boolean, any?, string?)
	return Stores.payouts:update("paid_" .. week, function(record: any?): (any?, string?)
		if type(record) ~= "table" or record.state ~= "claimed" or record.job ~= game.JobId then
			return nil, "busy"
		end
		return fn(record)
	end)
end

-- Pays week `week` (yields): the lock, the plan (the top 10 and the top-share line from a full scan, kept in the record
-- before anything is sent), then per winner "mark, mail, unmark on failure", then "done". The titles are given by
-- grantWeekTitle when the account plays. Returns ("paid" | "done" | "busy" | "failed", parcels sent now).
local function payWeek(week: number): (string, number)
	local now = os.time()
	local ok, record, err = Stores.payouts:update("paid_" .. week, function(current: any?): (any?, string?)
		return Leaderboard.claimPayout(current, game.JobId, now, CFG.payoutLockStale)
	end)
	if not ok then
		if err == "done" then
			paidWeeks[week] = true
			local okRead, done = payoutRecord(week)
			if okRead and type(done) == "table" then
				rememberPaid(week, done)
			end
			return "done", 0
		end
		return if err == "busy" then "busy" else "failed", 0
	end
	local plan: { Leaderboard.Payout } = if type(record.plan) == "table" then record.plan else {}
	if type(record.plan) ~= "table" then
		local rewards = Leaderboards.WEEK_REWARDS
		local want = rewards.band.to + 5 -- room for excluded accounts
		local okTop, entries = weekStore(week).top(want)
		if not okTop then
			return "failed", 0
		end
		local list = {}
		for _, e in entries do
			local user = Leaderboard.parseKey(e.key)
			if user and not excludedUser(user) then
				table.insert(list, { key = e.key, value = e.raw })
			end
		end
		local whole = scanDist(week)
		if not whole then
			return "failed", 0
		end
		local planned = Leaderboard.payoutPlan(week, list)
		local cut = WeekPoints.cut(whole, rewards.topPct) or 0
		local okPlan, _, planErr = updateOwned(week, function(r: any): (any?, string?)
			if type(r.plan) == "table" then
				return nil, "planned" -- planned by this server before a retry
			end
			r.plan = planned
			r.winners = Leaderboard.winnersOf(planned)
			r.cut = cut
			r.n = whole.n
			return r, nil
		end)
		if not okPlan and planErr ~= "planned" then
			return if planErr == "busy" then "busy" else "failed", 0
		end
		if okPlan then
			plan = planned
		else
			local okRead, again = payoutRecord(week)
			if not okRead or type(again) ~= "table" or type(again.plan) ~= "table" then
				return "failed", 0
			end
			plan = again.plan
		end
	end
	local sent = 0
	local weekDate = Leaderboard.dateParts(Time.weekStart(week))
	for _, p in plan do
		local okMark, _, markErr = updateOwned(week, function(r: any): (any?, string?)
			r.sent = if type(r.sent) == "table" then r.sent else {}
			if r.sent[p.key] then
				return nil, "sent"
			end
			r.sent[p.key] = true
			return r, nil
		end)
		if not okMark then
			if markErr == "sent" then
				continue
			end
			return if markErr == "busy" then "busy" else "failed", sent
		end
		local mail = mailService()
		local okSend = false
		if mail then
			okSend = mail.Send(p.userId, {
				from = "system",
				subjectKey = "mail.subject.weeklyRank",
				args = {
					place = p.place,
					week = { key = "leaderboard.date", args = weekDate },
				},
				shards = p.shards,
				once = `week_{week}_{p.userId}`,
			})
		end
		if not okSend then
			updateOwned(week, function(r: any): (any?, string?)
				if type(r.sent) == "table" then
					r.sent[p.key] = nil
				end
				return r, nil
			end)
			log:warn("weekly reward %s of week %d not sent; the next attempt sends it", p.key, week)
			return "failed", sent
		end
		sent += 1
	end
	local okDone, done = updateOwned(week, function(r: any): (any?, string?)
		r.state = "done"
		r.doneAt = os.time()
		return r, nil
	end)
	if not okDone then
		return "failed", sent
	end
	paidWeeks[week] = true
	rememberPaid(week, done)
	history = nil
	log:info("week %d paid: %d parcels now, %d places", week, sent, #plan)
	return "paid", sent
end

-- One payout run at a time on this server.
local function runPayout(week: number): (string, number)
	if paying then
		return "busy", 0
	end
	paying = true
	local ok, status, n = pcall(payWeek, week)
	paying = false
	if not ok then
		Stores.warnOnce("weekly payout", status)
		return "failed", 0
	end
	return status, n
end

-- The schedule: the previous week once its end is payoutGrace s old and this server does not know it is paid.
local function checkPayout()
	local now = Clock.now()
	local week = Time.weekNumber(now) - 1
	if paidWeeks[week] then
		if not lastPaid or lastPaid.week < week then
			local ok, record = payoutRecord(week)
			if ok and type(record) == "table" and record.state == "done" then
				rememberPaid(week, record)
			end
		end
		toastWinners()
		return
	end
	if now < Time.weekStart(week + 1) + CFG.payoutGrace then
		return
	end
	local ok, record = payoutRecord(week)
	if ok and type(record) == "table" and record.state == "done" then
		paidWeeks[week] = true
		rememberPaid(week, record)
		return
	end
	runPayout(week)
end

-- The winners of the last Config.Leaderboard.historyWeeks paid weeks (newest first), read at most every historyCache
-- s (yields: one GetAsync per week).
local function readHistory(): { { week: number, rows: { Leaderboard.Row } } }
	local now = os.time()
	if history and now - history.at < CFG.historyCache then
		return history.weeks
	end
	local weeks = {}
	local current = weekNow()
	for w = current - 1, current - CFG.historyWeeks, -1 do
		local ok, record = payoutRecord(w)
		if ok and type(record) == "table" and record.state == "done" then
			local rows = Leaderboard.winnerRows(record.winners, #Leaderboards.WEEK_REWARDS.shards)
			if #rows > 0 then
				table.insert(weeks, { week = w, rows = rows })
			end
		end
	end
	history = { at = now, weeks = weeks }
	return weeks
end

-- Goals I-III (Data/Leaderboards.WEEK_TIERS): the reward of goal `tier` for `char` as gold and item instances.
local function tierReward(char: Types.CharacterData, tier: number): (number, { ItemInstance })
	local def = Leaderboards.WEEK_TIERS[tier]
	local items: { ItemInstance } = {}
	local gold = 0
	if def.goldPerLevel then
		gold = def.goldPerLevel * char.level
	end
	if def.potions then
		local day = LoginReward.contents(2, char.level, char.class)
		for _, entry in day.items do
			table.insert(items, ItemRoll.makeStack(entry.id, entry.n * def.potions, InventoryService.NewUid()))
		end
	end
	if def.essence then
		local band = LoginReward.essenceAt(char.level)
		table.insert(items, ItemRoll.makeStack(band.item, band.n * def.essence, InventoryService.NewUid()))
	end
	if def.chest then
		local drop = LoginReward.rollItem(char.level, char.class, def.chest, rng)
		if drop then
			local item =
				ItemRoll.rollItem(drop.defId, drop.ilvl, drop.rarity, rng, InventoryService.NewUid(), drop.forClass)
			Binding.apply(item, "reward") -- binds on pickup (Data/Binding: no alt-account farming for the market)
			table.insert(items, item)
		else
			local fallback = LoginReward.chestFallback(char.level)
			table.insert(items, ItemRoll.makeStack(fallback.id, fallback.n, InventoryService.NewUid()))
		end
	end
	return gold, items
end

-- Claims goal `tier` of this week (the next one in order) for the character in the world (yields when mailed):
-- (ok, error key?, { tier, gold, items, mailed }).
function LeaderboardService.ClaimTier(player: Player, tier: number): (boolean, string?, any?)
	if claimBusy[player] then
		return false, "leaderboard.error.busy"
	end
	local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not char or PlayerStateService.GetPhase(player) ~= "playing" then
		return false, "error.internal"
	end
	if excludedPlayer(player, char) then
		return false, "leaderboard.meHidden"
	end
	if InventoryService.IsTradeLocked(player) then
		return false, "trade.error.locked"
	end
	local week = weekNow()
	local before = WeekPoints.roll(weekState(player), week)
	local next = WeekPoints.claimable(before, week)
	if next == nil or next ~= tier then
		return false, "leaderboard.week.error.notYet"
	end
	local after = table.clone(before)
	after.got = tier
	local gold, items = tierReward(char, tier)
	local mailed = false
	if InventoryService.CanFit(player, items) then
		setWeekState(player, after)
		if gold > 0 then
			local balance = PlayerStateService.Update(player, { "character", "gold" }, function(current: number)
				return current + gold
			end)
			Analytics.gold(player, gold, balance, "weekGoal")
		end
		for _, item in items do
			InventoryService.AddItem(player, item)
		end
	else
		local mail = mailService()
		if not mail then
			return false, "error.internal"
		end
		claimBusy[player] = true
		setWeekState(player, after)
		local sent = mail.Send(player.UserId, {
			from = "system",
			subjectKey = "mail.subject.weekGoal",
			args = { n = tier },
			gold = gold,
			items = items,
			charId = char.id,
		})
		claimBusy[player] = nil
		if not sent then
			if player.Parent ~= nil and PlayerStateService.HasState(player) then
				setWeekState(player, before)
			end
			return false, "leaderboard.week.error.mail"
		end
		mailed = true
		if player.Parent ~= nil then
			mail.Refresh(player)
		end
	end
	DataService.Save(player)
	Analytics.custom(player, "WeekGoal", tier)
	return true, nil, { tier = tier, gold = gold, items = items, mailed = mailed }
end

-- Rows of the "Guild" filter of the week: the player's guild members by their week points (the guild entry read at
-- most every guildFilterCache s per guild, the own account from its live state). (ok, rows | error key)
function LeaderboardService.GuildWeek(player: Player): (boolean, any)
	local data = guildData(player)
	if not data then
		return false, "leaderboard.guild.none"
	end
	local week = weekNow()
	local cacheKey = `{week}|{data.id}`
	local known = guildPoints[cacheKey]
	if not known or os.time() - known.at >= CFG.guildFilterCache then
		local ok, value = guildWeekStore(week).get(Leaderboard.guildKey(data.id))
		if ok then
			local read = { at = os.time(), p = if type(value) == "table" and type(value.p) == "table" then value.p else {} }
			guildPoints[cacheKey] = read
			known = read
		end
	end
	local points: { [string]: number } = table.clone(if known then known.p else {})
	points[tostring(player.UserId)] = WeekPoints.score(WeekPoints.roll(weekState(player), week), week)
	return true, Leaderboard.guildMemberRows(data.members, points, player.UserId)
end

-- The winners of the last weeks for the "Fame" tab (yields on a cold cache).
function LeaderboardService.History(): { { week: number, rows: { Leaderboard.Row } } }
	return readHistory()
end

-- Guilds (S125; powroty/rankingi: by the week) --------------------------------------------------------------------------

-- GuildService after every change of a guild record it made: a disbanded guild leaves this week's board (members'
-- points reach it with their own week writes).
function LeaderboardService.SubmitGuild(data: any)
	if type(data) ~= "table" or type(data.id) ~= "string" then
		return
	end
	local key = Leaderboard.guildKey(data.id)
	local count = 0
	for _ in if type(data.members) == "table" then data.members else {} do
		count += 1
	end
	if data.disbanded or count == 0 then
		local week = weekNow()
		local id = Leaderboard.guildWeekName(week)
		task.spawn(function()
			guildWeekStore(week).remove(key)
		end)
		Cache.mergeLocal(id, key, nil)
		Cache.putMeta(key, nil)
		return
	end
	Cache.putMeta(key, (guildMetaOf(data, os.time())))
end

-- Public API ----------------------------------------------------------------------------------------------------------

-- The entry key of the active character ("<userId>_<slot>"), nil outside the world.
function LeaderboardService.KeyOf(player: Player): string?
	if PlayerStateService.GetPhase(player) ~= "playing" then
		return nil
	end
	local slot = PlayerStateService.Get(player, { "session", "slot" })
	if slot == nil then
		return nil
	end
	return Leaderboard.entryKey(player.UserId, slot)
end

-- Sets a score on an ordered or sorted board (throttled per board and key). `meta` goes with a sorted entry; on an
-- ordered board it updates the metadata store.
function LeaderboardService.Submit(instanceId: string, key: string, score: number, meta: Leaderboard.Meta?)
	local def = Leaderboard.resolve(instanceId)
	if not def or def.kind == "list" then
		error(`LeaderboardService.Submit: {instanceId} is not a score board`)
	end
	local now = os.time()
	if def.kind == "sorted" then
		Leaderboard.queue(throttle, instanceId, key, { score = score, meta = meta }, now, CFG.writeGap)
	else
		Leaderboard.queue(throttle, instanceId, key, { score = score }, now, CFG.writeGap)
		if meta then
			queueMeta(key, meta, now)
		end
	end
	Cache.mergeLocal(instanceId, key, score)
end

-- Adds to a score of a sorted board (batched: the deltas of one writeGap go in one UpdateAsync). S125 week EXP, S129.
function LeaderboardService.Add(instanceId: string, key: string, delta: number, meta: Leaderboard.Meta?)
	local def = Leaderboard.resolve(instanceId)
	if not def or def.kind ~= "sorted" then
		error(`LeaderboardService.Add: {instanceId} is not a sorted board`)
	end
	Leaderboard.queue(throttle, instanceId, key, { delta = delta, meta = meta }, os.time(), CFG.writeGap)
end

function LeaderboardService.Remove(instanceId: string, key: string)
	Leaderboard.queue(throttle, instanceId, key, { remove = true }, os.time(), CFG.writeGap)
	Leaderboard.release(throttle, key)
	Cache.mergeLocal(instanceId, key, nil)
end

-- Adds an entry to a list board (yields: one UpdateAsync). Returns true for a new entry, or false and "dup" (already
-- in), "full" (mode "first" and no place left), "store" (the store failed: try again later), "unknown".
function LeaderboardService.ListInsert(instanceId: string, entry: Leaderboard.ListEntry): (boolean, string?)
	local def = Leaderboard.resolve(instanceId)
	if not def or def.kind ~= "list" then
		return false, "unknown"
	end
	local max = def.max or Leaderboards.HOF_SIZE
	local mode: Leaderboards.ListMode = def.mode or "first"
	local ok, written, errKey = Stores.lists:update(instanceId, function(current: any?): (any?, string?)
		local list, why = Leaderboard.listInsert(
			if type(current) == "table" and type(current.entries) == "table" then current.entries else nil,
			entry,
			max,
			mode
		)
		if not list then
			return nil, why
		end
		return { entries = list }, nil
	end)
	if ok and type(written) == "table" then
		Cache.setList(instanceId, written.entries)
		return true, nil
	end
	if errKey == "dup" or errKey == "full" then
		Cache.refresh(def, instanceId)
		return false, errKey
	end
	return false, "store"
end

-- The cached list of a list board (nil before the first read; starts a read when due).
function LeaderboardService.List(instanceId: string): { Leaderboard.ListEntry }?
	local def = Leaderboard.resolve(instanceId)
	if not def or def.kind ~= "list" then
		return nil
	end
	Cache.refresh(def, instanceId)
	local _, list = Cache.get(instanceId)
	return list
end

local function snapshotOf(instanceId: string, player: Player?, wait: boolean): Leaderboard.Snapshot?
	local def, parts = Leaderboard.resolve(instanceId)
	if not def then
		return nil
	end
	local now = os.time()
	if player then
		Cache.touch(instanceId, now)
	end
	Cache.refresh(def, instanceId)
	local entries, list, fetchedAt = Cache.get(instanceId)
	if fetchedAt == nil and wait then
		Cache.wait(instanceId, CFG.firstWait)
		entries, list, fetchedAt = Cache.get(instanceId)
	end
	local myKey = if player then LeaderboardService.KeyOf(player) else nil
	local character: any = if player then PlayerStateService.GetCharacter(player) else nil
	local rows: { Leaderboard.Row }
	local me: Leaderboard.Me? = nil
	local last: { week: number, rows: { Leaderboard.Row } }? = nil
	if def.kind == "list" then
		local l = list or {}
		local myCid = if character then character.id else nil
		rows = Leaderboard.listRows(def, l, excludedUser, myKey, myCid)
		if player and character then
			me =
				Leaderboard.listMe(l, myKey, def.max or Leaderboards.HOF_SIZE, excludedPlayer(player, character), myCid)
		end
	else
		local guild: any = nil
		if def.scope == "guild" then
			-- S125: the own row of the guilds' board is the player's guild
			guild = if player then guildData(player) else nil
			myKey = if type(guild) == "table" and type(guild.id) == "string"
				then Leaderboard.guildKey(guild.id)
				else nil
		elseif def.scope == "account" then
			myKey = if player then Leaderboard.weekKey(player.UserId) else nil
		end
		rows = Leaderboard.rows(def, entries or {}, Cache.metaOf, excludedUser, myKey)
		if def.scope == "guild" then
			me = if player then Leaderboard.guildMe(guild, rows) else nil
		elseif def.id == "week" then
			-- powroty/rankingi: the account's points (live, not the last write), its place or "top N%", the goals, the
			-- winners of the week before (top 10)
			local week = tonumber(parts and parts[1]) or weekNow()
			if player and character then
				local state = WeekPoints.roll(weekState(player), week)
				local mine = Leaderboard.rankOf(rows)
				if mine then
					-- the live score in the own row (the map has the last write, at most writeGap s old)
					rows[mine].s = math.max(rows[mine].s, WeekPoints.score(state, week))
				end
				me = Leaderboard.weekMe(
					state,
					character.level,
					rows,
					week,
					excludedPlayer(player, character),
					dist[week],
					Clock.now()
				)
			end
			local paid = lastPaid
			if paid and paid.week == week - 1 then
				local winners = Leaderboard.winnerRows(paid.winners)
				if #winners > 0 then
					last = { week = paid.week, rows = winners }
				end
			end
		elseif def.format == "rating" then
			-- S126: the arena rank and rating of the character
			if player and character then
				-- S128: the rating field of the board's mode (arena3 -> rating3)
				local field = "rating"
				for _, mode in Arena.MODES do
					if mode.board == def.id then
						field = mode.ratingField
					end
				end
				me = Leaderboard.arenaMe(character, rows, excludedPlayer(player, character), field)
			end
		elseif player and character and (def.class == nil or def.class == character.class) then
			me = Leaderboard.me(character, rows, CFG, excludedPlayer(player, character))
		end
	end
	return {
		id = instanceId,
		kind = def.kind,
		format = def.format,
		rows = rows,
		me = me,
		at = fetchedAt or now,
		mode = Stores.mode(def.kind),
		loading = if fetchedAt == nil then true else nil,
		last = last,
	}
end

-- A snapshot of a board for `player` (own row and line) from the cache; the very first read of a board is waited for
-- at most Config.Leaderboard.firstWait s (yields).
function LeaderboardService.Snapshot(instanceId: string, player: Player?): Leaderboard.Snapshot?
	return snapshotOf(instanceId, player, true)
end

function LeaderboardService.IsGlobal(): boolean
	return Stores.mode() == "global"
end

-- Queues the scores of the player's active character on every character board with a scorer. `force` writes past the
-- throttle (leave, /lb submit). Returns false when the character is left out (excluded or below minLevel).
function LeaderboardService.SubmitPlayer(player: Player, force: boolean?): boolean
	local character = PlayerStateService.GetCharacter(player)
	local key = LeaderboardService.KeyOf(player)
	if not character or not key then
		return false
	end
	return submitCharacter(player, character, key, force)
end

-- Hall of Fame ----------------------------------------------------------------------------------------------------------

local function hofBoardOf(class: string): Leaderboard.BoardDef?
	return Leaderboards.get(`hof_{string.lower(class)}`)
end

local function checkHallOfFame(player: Player)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local key = LeaderboardService.KeyOf(player)
	if not character or not key or character.level < Config.MaxLevel or excludedPlayer(player, character) then
		return
	end
	if character.reached100At == nil then
		-- a veteran from before S124: the real moment is unknown, the first entry after it counts (DECYZJE S124)
		PlayerStateService.Set(player, { "character", "reached100At" }, os.time())
		character = PlayerStateService.GetCharacter(player)
	end
	local def = hofBoardOf(character.class)
	if not def or hofBusy[key] or hofSettled[key] then
		return
	end
	local max = def.max or Leaderboards.HOF_SIZE
	local _, list = Cache.get(def.id)
	if list and (Leaderboard.placeOf(list, key, character.id) or #list >= max) then
		hofSettled[key] = true
		return
	end
	local entry: Leaderboard.ListEntry = {
		k = key,
		n = character.name,
		c = character.class,
		u = player.UserId,
		at = character.reached100At or os.time(),
		cid = character.id,
	}
	local classKey = `@class.{character.class}.name`
	hofBusy[key] = true
	task.spawn(function()
		local ok, why = LeaderboardService.ListInsert(def.id, entry)
		hofBusy[key] = nil
		if ok then
			hofSettled[key] = true
			local _, written = Cache.get(def.id)
			local place = Leaderboard.placeOf(written, key, entry.cid) or 0
			if player.Parent then
				Net.Fire(player, "Toast", "leaderboard.hof.entered", { class = classKey, n = place }, "success")
				Analytics.custom(player, "HallOfFame", place)
			end
			AnnounceService.Global("leaderboard.hof.announce", "leaderboard.hof.announceGlobal", {
				name = entry.n,
				class = classKey,
				n = place,
				level = Config.MaxLevel,
			})
			log:info("%s entered the Hall of Fame (%s, place %d)", entry.n, character.class, place)
		elseif why == "dup" or why == "full" then
			hofSettled[key] = true
		end
		-- "store": tried again on the next entry into the world
	end)
end

-- Worker ------------------------------------------------------------------------------------------------------------------

local function write(p: Leaderboard.Pending)
	local ok = true
	if p.board == Leaderboard.META_BOARD then
		local value: any = if p.remove then { n = "", t = os.time(), d = true } else p.meta
		if value ~= nil then
			ok = Stores.meta:update(p.key, function()
				return value, nil
			end)
		end
	else
		local def = Leaderboard.resolve(p.board)
		if not def or def.kind == "list" then
			return
		end
		local board = Stores.board(def.kind, p.board, def.ttl)
		if p.remove then
			ok = board.remove(p.key)
		else
			if p.score ~= nil then
				ok = board.set(p.key, p.score, p.meta)
			end
			if ok and p.delta ~= nil and p.delta ~= 0 then
				ok = board.add(p.key, p.delta, p.meta)
			end
		end
	end
	if not ok then
		local tries = (p.tries or 0) + 1
		if tries < CFG.deleteTries then
			-- back in the queue (tried again after writeGap), unless something newer is queued: a newer score or removal
			-- wins, a delta adds up
			local k = Leaderboard.throttleKey(p.board, p.key)
			local queued = throttle.pending[k]
			if queued then
				if p.delta ~= nil and not queued.remove then
					queued.delta = (queued.delta or 0) + p.delta
				end
			else
				Leaderboard.queue(
					throttle,
					p.board,
					p.key,
					{ score = p.score, delta = p.delta, meta = p.meta, remove = p.remove },
					os.time(),
					CFG.writeGap
				)
				local again = throttle.pending[k]
				if again then
					again.tries = tries
				end
			end
		end
	end
end

local function flush(force: boolean?)
	if working then
		return
	end
	working = true
	local ok, err = pcall(function()
		for _, p in Leaderboard.due(throttle, os.time(), CFG.writeGap, force) do
			write(p)
		end
	end)
	working = false
	if not ok then
		Stores.warnOnce("leaderboard write", err)
	end
end

-- Town boards and the plinth lists always; other boards while someone opened them in the last idleBoard seconds.
local function refreshBoards(force: boolean?): number
	local now = os.time()
	local ids: { [string]: boolean } = {}
	for _, panel in Leaderboards.TOWN.panels do
		for _, id in panel.boards do
			ids[id] = true
		end
	end
	for _, plinth in Leaderboards.TOWN.plinths do
		ids[plinth.board] = true
	end
	for _, id in Cache.usedSince(now - CFG.idleBoard) do
		ids[id] = true
	end
	local n = 0
	for id in ids do
		local def = Leaderboard.resolve(id)
		if def then
			Cache.refresh(def, id, force)
			n += 1
		end
	end
	return n
end

-- Admin (/lb) -------------------------------------------------------------------------------------------------------------

export type Info = { mode: string, boards: number, pending: number, key: string, score: string }

function LeaderboardService.Info(player: Player): Info
	local key = LeaderboardService.KeyOf(player)
	local character = PlayerStateService.GetCharacter(player)
	local score = "-"
	if character then
		local s = Leaderboard.SCORERS.level(character, os.time())
		score = if s then string.format("%.0f", s) else "-"
	end
	return {
		mode = Stores.mode(),
		boards = #Cache.stats(os.time()),
		pending = Leaderboard.pendingCount(throttle),
		key = key or "-",
		score = score,
	}
end

-- Forced read of the town and recently opened boards, at most once per adminRefreshGap s. (ok, boards)
function LeaderboardService.ForceRefresh(): (boolean, number)
	if os.clock() - lastForcedRefresh < CFG.adminRefreshGap then
		return false, 0
	end
	lastForcedRefresh = os.clock()
	return true, refreshBoards(true)
end

-- Writes the player's entry now (past the throttle). False when the character is left out.
function LeaderboardService.AdminSubmit(player: Player): boolean
	local ok = LeaderboardService.SubmitPlayer(player, true)
	if ok then
		task.spawn(flush, false)
	end
	return ok
end

-- /lb hide | show: the test flag of an online player's character.
function LeaderboardService.SetHidden(player: Player, hidden: boolean): boolean
	local character = PlayerStateService.GetCharacter(player)
	local key = LeaderboardService.KeyOf(player)
	if not character or not key then
		return false
	end
	PlayerStateService.Set(player, { "character", "lbHidden" }, if hidden then true else nil)
	if hidden then
		removeArena(key, character) -- S126 (before removeCharacter: its release covers these writes)
		removeCharacter(key, character)
		-- S125: and the account's entry of this week (powroty/rankingi: one per account)
		dirtyWeek[player] = nil
		local week = weekNow()
		local weekKey = Leaderboard.weekKey(player.UserId)
		task.spawn(function()
			weekStore(week).remove(weekKey)
			Cache.mergeLocal(Leaderboard.weekMapName(week), weekKey, nil)
		end)
	else
		LeaderboardService.SubmitPlayer(player, true)
	end
	return true
end

-- /lb remove <instanceId>:<key>: one entry of a score board, or of a list (yields for a list).
function LeaderboardService.RemoveEntry(instanceId: string, key: string): boolean
	local def = Leaderboard.resolve(instanceId)
	if not def then
		return false
	end
	if def.kind == "list" then
		local ok, written = Stores.lists:update(instanceId, function(current: any?): (any?, string?)
			local out = {}
			local found = false
			for _, e in if type(current) == "table" and type(current.entries) == "table" then current.entries else {} do
				if e.k == key then
					found = true
				else
					table.insert(out, e)
				end
			end
			if not found then
				return nil, "missing"
			end
			return { entries = out }, nil
		end)
		if ok and type(written) == "table" then
			Cache.setList(instanceId, written.entries)
		end
		return ok
	end
	LeaderboardService.Remove(instanceId, key)
	return true
end

-- /lb fake <n>: test characters on the in-memory boards of this server (Studio without API access only).
function LeaderboardService.Fake(n: number): boolean
	if Stores.mode() ~= "local" then
		return false
	end
	local now = os.time()
	local fakes = Leaderboard.fakeEntries(n, now)
	local byClass: { [string]: { Leaderboard.ListEntry } } = {}
	for i, fake in fakes do
		local class = fake.meta.c :: string
		for _, id in { "level", `level_{string.lower(class)}` } do
			Stores.ordered(id).set(fake.key, fake.score, nil)
		end
		Cache.putMeta(fake.key, fake.meta)
		local entries = byClass[class] or {}
		byClass[class] = entries
		if #entries < Leaderboards.HOF_SIZE then
			table.insert(entries, {
				k = fake.key,
				n = fake.meta.n,
				c = class,
				u = 0,
				at = fake.at or (now - (#fakes - i + 1) * 86400),
			})
		end
	end
	-- S125: the weekly board of this week and the guild board
	local week = weekNow()
	for _, fake in Leaderboard.fakeWeekly(n, now) do
		local value = fake.value
		weekStore(week).update(fake.key, function(): any?
			return value
		end)
	end
	for _, g in Leaderboard.fakeGuilds(n, now) do
		local value = g.value
		guildWeekStore(week).update(g.key, function(): any?
			return value
		end)
		Cache.putMeta(g.key, value.m)
	end
	for class, entries in byClass do
		local def = hofBoardOf(class)
		if def then
			table.sort(entries, function(a, b)
				return if a.at ~= b.at then a.at < b.at else a.k < b.k
			end)
			Stores.lists:update(def.id, function(): (any?, string?)
				return { entries = entries }, nil
			end)
		end
	end
	refreshBoards(true)
	return true
end

-- /lb hofclear <class>: empties a Hall of Fame list (in-memory mode only).
function LeaderboardService.HofClear(class: string): boolean
	if Stores.mode() ~= "local" then
		return false
	end
	local def = hofBoardOf(class)
	if not def then
		return false
	end
	Stores.lists:update(def.id, function(): (any?, string?)
		return { entries = {} }, nil
	end)
	Cache.setList(def.id, {})
	table.clear(hofSettled)
	return true
end

-- Admin (/rankweek, /rankguild; S125) -------------------------------------------------------------------------------------

export type WeekInfo = { week: number, left: string, points: number, today: number, mock: string, paid: string }

function LeaderboardService.WeekInfo(player: Player): WeekInfo
	local now = Clock.now()
	local week = Time.weekNumber(now)
	local d, h, m = Time.split(Leaderboard.weekEndsIn(now))
	local state = WeekPoints.roll(weekState(player), week)
	return {
		week = week,
		left = `{d}d {h}h {m}m`,
		points = WeekPoints.whole(WeekPoints.score(state, week)),
		today = WeekPoints.leftToday(state, now),
		mock = "@admin.rank.mode." .. Stores.mode("sorted"),
		paid = "@admin.rank.state." .. (if paidWeeks[week - 1] then "done" elseif paying then "running" else "open"),
	}
end

-- Writes the player's week total now, past the write gap and the guild gap (yields), and scans the distribution
-- again. False when the character is left out.
function LeaderboardService.WeekFlush(player: Player): boolean
	local character = PlayerStateService.GetCharacter(player)
	if not character or excludedPlayer(player, character) then
		return false
	end
	writeWeekly(player, true)
	local week = weekNow()
	for _, id in { "week", "guild_week" } do
		local def = Leaderboards.get(id)
		if def then
			Cache.refresh(def, Leaderboard.instanceId(def, { tostring(week) }), true)
		end
	end
	local fresh = scanDist(week)
	if fresh then
		dist[week] = fresh
	end
	return true
end

-- Pays `week` (default the previous one) through the same lock as the schedule (yields). The last value: the week has
-- not ended yet (its scheduled payout will find it done).
-- S131: a week that has not ended is paid only in Studio (status "early"); on a live server it would lock the real
-- end-of-week payout of every server for good.
function LeaderboardService.WeekPay(week: number?): (string, number, number, boolean)
	local w = week or (weekNow() - 1)
	if w >= weekNow() and not RunService:IsStudio() then
		return "early", 0, w, true
	end
	local status, n = runPayout(w)
	return status, n, w, w >= weekNow()
end

-- Clears this week's and the previous week's in-memory maps and payout records (in-memory mode only).
function LeaderboardService.WeekReset(): (boolean, number)
	local week = weekNow()
	if Stores.mode("sorted") ~= "local" or not Stores.payouts:isMock() then
		return false, week
	end
	for _, w in { week, week - 1 } do
		weekStore(w).clear()
		guildWeekStore(w).clear()
		for _, id in { "week", "guild_week" } do
			local def = Leaderboards.get(id)
			if def then
				Cache.refresh(def, Leaderboard.instanceId(def, { tostring(w) }), true)
			end
		end
		for _, key in { "paid_" .. w, "dist_" .. w } do
			Stores.payouts:update(key, function(): (any?, string?)
				return { state = "reset", at = os.time() }, nil
			end)
		end
		paidWeeks[w] = nil
		dist[w] = nil
	end
	lastPaid = nil
	history = nil
	table.clear(wonToasted)
	table.clear(guildPoints)
	return true, week
end

-- Adds `amount` EXP (before bonuses) to the account's week only, worth what it would be on the current level, with
-- the day's cap (no real EXP; tests of the ranking). False when left out.
function LeaderboardService.WeekAdd(player: Player, amount: number): boolean
	local character = PlayerStateService.GetCharacter(player)
	if not character or excludedPlayer(player, character) or LeaderboardService.KeyOf(player) == nil then
		return false
	end
	local state = WeekPoints.gain(weekState(player), Clock.now(), character.level, amount)
	setWeekState(player, state)
	dirtyWeek[player] = true
	return true
end

-- /weekreset expweek: the account's week from 0 (the goals too; the previous week and the given title stay).
function LeaderboardService.WeekClear(player: Player)
	local state = WeekPoints.roll(weekState(player), weekNow())
	state.p = 0
	state.dp = 0
	state.got = 0
	state.at = 0
	setWeekState(player, state)
	dirtyWeek[player] = nil
end

-- The guild of the player on this week's guilds' board: (whole points, rank?) or nil without a guild.
function LeaderboardService.GuildInfo(player: Player): (number?, number?)
	local data = guildData(player)
	if not data then
		return nil, nil
	end
	local key = Leaderboard.guildKey(data.id)
	local entries: { Leaderboard.Entry } = Cache.get(Leaderboard.guildWeekName(weekNow())) or {}
	for i, e in entries do
		if e.key == key then
			return WeekPoints.whole(e.score), i
		end
	end
	return 0, nil
end

-- Writes the player's points to the guild's week entry now, past the guild gap (yields).
function LeaderboardService.GuildPush(player: Player): boolean
	if not guildData(player) then
		return false
	end
	writeWeekly(player, true)
	return true
end

-- Lifecycle -----------------------------------------------------------------------------------------------------------------

function LeaderboardService.Init(registry)
	Registry = registry
	DataService = registry.Get("DataService")
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	LevelService = registry.Get("LevelService")
	AnnounceService = registry.Get("AnnounceService")
	InventoryService = registry.Get("InventoryService")
	Stores.init(DataService.HasDataStoreAccess)
end

function LeaderboardService.Start()
	LevelService.ExpGained:Connect(onExpGained)

	LevelService.LevelChanged:Connect(function(player: Player, newLevel: number)
		LeaderboardService.SubmitPlayer(player)
		if newLevel >= Config.MaxLevel then
			checkHallOfFame(player)
		end
	end)

	CharacterService.CharacterEntered:Connect(function(player: Player, character: Types.CharacterData)
		local key = LeaderboardService.KeyOf(player)
		if character.level >= Config.MaxLevel then
			checkHallOfFame(player)
		end
		-- once per entry: characters from before S124 and guild changes reach the boards without a level-up
		task.delay(CFG.enterDelay, function()
			if key ~= nil and player.Parent and LeaderboardService.KeyOf(player) == key then
				LeaderboardService.SubmitPlayer(player)
			end
		end)
		-- powroty/rankingi: the account's week turns here too (the previous week's points are kept for its title), and
		-- once per account the notice that the week now counts Diligence Points from 0 (the old levels-gained
		-- totals were not carried over: they favoured fresh characters)
		local before = weekState(player)
		local state = WeekPoints.roll(before, weekNow())
		local first = state.seen == 0
		if first then
			state = table.clone(state)
			state.seen = 1
		end
		if state ~= before then
			setWeekState(player, state)
		end
		if first then
			Net.Fire(player, "Toast", "leaderboard.week.newRules", nil, "info")
		end
		grantWeekTitle(player)
		toastWinners()
	end)

	-- The character data goes away after this event: read it now, write past the throttle ("and on leave").
	CharacterService.CharacterLeaving:Connect(function(player: Player, character: Types.CharacterData)
		local key = LeaderboardService.KeyOf(player)
		if key then
			submitCharacter(player, character, key, true)
		end
		-- S125: the week total "and on leave", past the write gap, from a copy taken now (and the guild's entry)
		if dirtyWeek[player] and not excludedPlayer(player, character) then
			task.spawn(writeWeekSnap, weekSnap(player, character, weekState(player)), true)
		end
		dirtyWeek[player] = nil
		weekBusy[player] = nil
		claimBusy[player] = nil
	end)

	CharacterService.CharacterDeleted:Connect(function(player: Player, character: Types.CharacterData, slotKey: string?)
		if slotKey then
			local key = Leaderboard.entryKey(player.UserId, slotKey)
			removeArena(key, character) -- S126 (before removeCharacter: its release covers these writes)
			removeCharacter(key, character)
			hofSettled[key] = nil
			-- powroty/rankingi: the week belongs to the account, so a deleted character takes nothing away (and a new one
			-- on the slot starts nothing new)
		end
	end)

	Net.Handle("LeaderboardGet", function(player: Player, instanceId: string)
		local def, parts = Leaderboard.resolve(instanceId)
		-- S125: a board with parts only for the ids the window builds (this week)
		if not def or def.hidden or not Leaderboard.readable(def, parts, Clock.now()) then
			return false, "leaderboard.error.unknown"
		end
		local snapshot = LeaderboardService.Snapshot(instanceId, player)
		if not snapshot then
			return false, "leaderboard.error.unknown"
		end
		return true, snapshot
	end)

	-- powroty/rankingi: goals I-III of the week, the "Guild" filter of the week, the winners of the last weeks
	Net.Handle("LeaderboardClaim", function(player: Player, tier: number)
		if tier ~= math.floor(tier) or tier < 1 or tier > #Leaderboards.WEEK_TIERS then
			return false, "error.badRequest"
		end
		local ok, err, result = LeaderboardService.ClaimTier(player, tier)
		if not ok then
			return false, err
		end
		return true, result
	end)
	Net.Handle("LeaderboardGuildWeek", function(player: Player)
		return LeaderboardService.GuildWeek(player)
	end)
	Net.Handle("LeaderboardHistory", function(_player: Player)
		return true, LeaderboardService.History()
	end)

	TownBoard.start(function(boardId: string): Leaderboard.Snapshot?
		if boardId == LAST_WEEK then
			-- powroty/rankingi: the last paid week's top 3 for the town board
			local paid = lastPaid
			local rows = if paid
				then Leaderboard.winnerRows(paid.winners, #Leaderboards.WEEK_REWARDS.shards)
				else {}
			return {
				id = LAST_WEEK,
				kind = "sorted",
				format = "points",
				rows = rows,
				at = os.time(),
				mode = Stores.mode("sorted"),
			}
		end
		return snapshotOf(boardId, nil, false)
	end, LeaderboardService.List, Cache.Refreshed)

	-- The worker: queued writes every second, board reads when due.
	task.spawn(function()
		local tick = 0
		while true do
			task.wait(1)
			flush(false)
			weeklyTick()
			tick += 1
			if tick % 5 == 0 then
				refreshBoards(false)
			end
		end
	end)

	-- powroty/rankingi: the week's distribution ("top N%" outside the top 100), read or scanned every distEvery s
	task.spawn(function()
		task.wait(rng:int(5, 30))
		while true do
			refreshDist(weekNow())
			task.wait(CFG.distEvery + rng:int(-CFG.distJitter, CFG.distJitter))
		end
	end)

	-- S125: the weekly payout schedule (first check after payoutGrace: a server started later finishes a broken payout)
	task.spawn(function()
		task.wait(CFG.payoutGrace)
		while true do
			local ok, err = pcall(function()
				checkPayout()
			end)
			if not ok then
				Stores.warnOnce("weekly payout check", err)
			end
			task.wait(CFG.payoutCheck + rng:int(-CFG.payoutJitter, CFG.payoutJitter))
		end
	end)

	game:BindToClose(function()
		-- CharacterLeaving of every player (DataService releases the profiles) queues the last writes first
		local started = os.clock()
		task.wait(1)
		while os.clock() - started < CFG.flushWait do
			if not working then
				flush(true)
				if Leaderboard.pendingCount(throttle) == 0 and weekInFlight == 0 and os.clock() - started > 2 then
					break
				end
			end
			task.wait(0.25)
		end
	end)
end

return LeaderboardService
