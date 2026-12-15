--!strict
-- Champion's Tournament (S130, DESIGN-17 §8): every Saturday 19:00 UTC a single elimination 1v1 bracket in each of the
-- four arena brackets. Every server computes the same schedule from the UTC clock (Logic/Tourney over Util/Clock.now,
-- so /time moves it too). The pieces (src/server/Tourney): Store (signup lists, the organizer's lock, the server
-- records; MemoryStore through the S127 Backend or an in-memory fake), Bus (MessagingService "open" / "cancel"),
-- Hall (the champions in a DataStore) and Runner (one bracket fought through ArenaService.RunMatch).
-- World servers:
--   * signups 18:00-18:50 UTC (TourneySignup, the arena window or the Arena Master): first the store, then
--     character.tourney.signed; the bracket is the level at the signup; announcements at the opening, 10 min before
--     the close, at the close and at the start (AnnounceService.Server on every server by the clock);
--   * 18:55 (global mode): one server takes the lock lock_<id> and, bracket by bracket, reads the list, picks the 32
--     best 1v1 ratings (ties: the earlier signup), reserves one server (ReserveServer), writes the record
--     srv_<id>_<bracket>, registers the reserved server in the S127 ReservedServers ("tournament", "<id>_<bracket>")
--     and publishes "open" (or "cancel" under 4); every world server invites its signed players of the record (2 min
--     to accept, TourneyRespond), the others hear "the list was full"; two own reads of the records (recheck) cover a
--     lost message; an accepted invitation teleports (Arena/Transfer.toReserved);
--   * the local mode ("this server only": Studio, no MemoryStore, an admin test tournament): the signups stay here,
--     18:55 invites the signed players of this server, 19:00 runs every bracket here on the Ristalle (one field, the
--     sand held for the whole tournament through Arena/Sand: duels and ranked matches wait).
-- A tournament server (Arena/ServerMode "tournament", ref "<id>_<bracket>"): claims the mode, lets in only the keys of
-- the record (TeleportData is never proof), puts everybody in the lobby of arena_pit, starts the bracket at 19:00 (or
-- once everybody arrived), four matches at once on pit_1 .. pit_4, losers watch or go home (TourneyLeave), the
-- champion is announced on every server, everybody goes home Config.Tourney.returnDelay s after the final.
-- Rewards: one mail parcel per character (S129 fields: shards, tokens outside the week cap, timed title, cosmetics,
-- `once` = tourney_<id>_<bracket>_<key>), the Hall of Fame (Tourney/Hall, the city board and statues). Nothing here
-- reads purchases (tests/paywall.spec). The Elixir of Wholeness is off for the players of a bracket and on a tournament
-- server (UseGuards "tourney").
-- Runtime branch `tourney` (Types.TourneyClient), published per player only when it changed.
-- S131 (admin /tourney force): a real tournament forced on every server through the bus ("force", Tourney.forcedId,
-- the start Tourney.forceStart); it takes the place of the scheduled one until its end and runs exactly like it (global
-- with the stores, else this server only). A server that boots after the message keeps the schedule.
-- 2026-12-15 turniej_wdr (owner: the audit's P3-P7 accepted, signups the whole week, "I'm here" on Saturday, merging
-- under 8): signups from Sunday to Saturday 19:30 PL (Logic/Tourney phases), "I'm here" (TourneyHere) 19:30-19:55
-- (a late signup is confirmed at once; the unconfirmed do not play and hear why); announcements a day and an hour
-- before, at the confirmation and 15 min before its end, plus a toast to the signed here; at 19:55 the brackets with
-- fewer than 8 confirmed merge with a neighbour (Logic/Tourney.groups: one record under each bracket of the group,
-- one server, the lead bracket's ref) and a cancelled group mails its confirmed players the participation tokens;
-- the HUD (runtime branch) carries the signup count of the player's bracket (read every Config.Tourney.hudCount s)
-- and the live semifinals and finals of every bracket (Bus op "live" from the tournament servers; a local one adds its
-- own), with "Watch" (TourneyWatch: a spectator on the tournament server, Config.Tourney.watchCap, no fighting); the
-- Hall keeps the whole history with the finalist, the score, the players and the title count (TourneyHall); the
-- safety stop finishes the brackets by seeding (Runner.Finish) instead of cancelling them.
-- Only AdminService lists this service in its Deps.

local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local Arena = require(Shared.Data.Arena)
local ArenaPit = require(Shared.Data.ArenaPit)
local ArenaRules = require(Shared.Logic.ArenaRules)
local Bus = require(script.Parent.Parent.Tourney.Bus)
local Clock = require(Shared.Util.Clock)
local Config = require(Shared.Config)
local Hall = require(script.Parent.Parent.Tourney.Hall)
local Leaderboard = require(Shared.Logic.Leaderboard)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local Rng = require(Shared.Logic.Rng)
local Schedule = require(Shared.Logic.Schedule)
local Runner = require(script.Parent.Parent.Tourney.Runner)
local Sand = require(script.Parent.Parent.Arena.Sand)
local StatueLook = require(Shared.Logic.StatueLook) -- 2026-12-15 plac_czempionow
local StatueLooks = require(script.Parent.Parent.Arena.StatueLooks) -- 2026-12-15 plac_czempionow
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)
local Store = require(script.Parent.Parent.Tourney.Store)
local Tourney = require(Shared.Logic.Tourney)
local Transfer = require(script.Parent.Parent.Arena.Transfer)
local Types = require(Shared.Types)
local UseGuards = require(script.Parent.Parent.UseGuards)

local log = Log.new("TourneyService")

local TourneyService = {
	Name = "TourneyService",
	-- none of these depends on TourneyService (AdminService lists it; GuildService is taken lazily)
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"DataService",
		"ResourceService",
		"ZoneService",
		"AnnounceService",
		"ArenaService",
		"MailService",
		"TravelService",
		"WorldService",
		"PvpService",
	},
}

local CFG = Config.Tourney
local RULES = Arena.TOURNEY
local CHAMPION_GAP = 11 -- s between two champion announcements of a local tournament (one line a bracket)
local rng = Rng.new() -- where a player appears in the lobby

type Phase = Tourney.Phase
type Mode = Store.Mode
type Invite = { id: string, bracket: string, code: string?, expiresAt: number, range: string }
type Signed = { id: string, bracket: string, here: boolean? }
-- a live semifinal or final shown on this world server (Bus op "live", or a local runner)
type LiveRow = {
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
-- The tournament this server deals with now: by the clock, or an admin test tournament (always local).
type Current = { id: string, startAt: number, phase: Phase, test: boolean }
type Test = { id: string, phase: Phase, closesAt: number, startAt: number }

local Registry: any
local PlayerStateService: any
local CharacterService: any
local DataService: any
local AnnounceService: any
local ArenaService: any
local MailService: any
local TravelService: any
local WorldService: any
local PvpService: any
local GuildService: any

local current: Current? = nil
local test: Test? = nil
local forced: { id: string, startAt: number }? = nil -- S131: /tourney force
local modes: { [string]: Mode } = {} -- tournament id -> its mode on this server (decided once)
local deciding: { [string]: boolean } = {}
local invites: { [Player]: Invite } = {}
local accepted: { [string]: { [string]: boolean } } = {} -- local mode: tournament id -> keys that accepted
local records: { [string]: Store.Record } = {} -- "<id>_<bracket>" -> the record seen by this server
local handled: { [string]: { [string]: boolean } } = {} -- "<id>_<bracket>" -> keys already invited / told
local runners: { [string]: Runner.Handle } = {} -- bracket -> the runner of this server
local runnerId: string? = nil -- the tournament the runners belong to
local organized: { [string]: boolean } = {}
local rechecks: { [string]: number } = {} -- tournament id -> own record reads done
local busy: { [Player]: boolean } = {}
local lastCall: { [Player]: number } = {}
local lastSent: { [Player]: string } = {}
local charIds: { [string]: string } = {} -- character key -> character id (mail after the player left)
local paid: { [string]: boolean } = {}
local lastStep = 0
local localSand: { id: string, granted: boolean }? = nil
local championLine = 0 -- the next free moment for a local champion announcement
local hallJson: string? = nil
-- 2026-12-15 turniej_wdr
local localGroups: { [string]: { [string]: { string } } } = {} -- local mode: tournament id -> bracket -> its group
local feed: { id: string, rows: { [string]: LiveRow } } = { id = "", rows = {} } -- "<lead>_<match>" -> row
local hudCounts: { [string]: { id: string, n: number } } = {} -- bracket -> the signup count shown in the HUD
local lastCountRead = 0
local watchers: { [Player]: boolean } = {} -- tournament server: spectators from the world ("Watch")

-- tournament server
local hostRecord: Store.Record? = nil
local hostRef: { id: string, bracket: string }? = nil
local joinData: { [Player]: any } = {}
local hostEndsAt: number? = nil
local hostRunner: Runner.Handle? = nil -- kept after the final: the bracket, the champion and the return stay shown

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

local function keyOf(player: Player): string?
	if not PlayerStateService.HasState(player) or character(player) == nil then
		return nil
	end
	local slot = PlayerStateService.Get(player, { "session", "slot" })
	if slot == nil then
		return nil
	end
	return Leaderboard.entryKey(player.UserId, slot)
end

-- The online player of a character key (the same character active), nil otherwise.
local function playerOfKey(key: string): Player?
	local userId = Leaderboard.parseKey(key)
	local player = if userId then Players:GetPlayerByUserId(userId) else nil
	if player and keyOf(player) == key then
		return player
	end
	return nil
end

local function toast(player: Player, key: string, args: { [string]: any }?, kind: string?)
	if player.Parent then
		Net.Fire(player, "Toast", key, args, kind or "info")
	end
end

local function stateOf(char: Types.CharacterData): Types.TourneyState
	local t = (char :: any).tourney
	if type(t) ~= "table" then
		return { played = 0, won = 0, best = 0 }
	end
	return t :: Types.TourneyState
end

local function setSigned(player: Player, value: Signed?)
	if character(player) then
		PlayerStateService.Set(player, { "character", "tourney", "signed" }, value)
	end
end

local function rating1v1(player: Player): number
	local state = ArenaService.State(player)
	if state then
		return ArenaRules.ratingOf(state, Arena.MODES["1v1"])
	end
	return Arena.ELO.start
end

local function guildTag(player: Player): string?
	if GuildService == nil and Registry then
		local ok, service = pcall(Registry.Get, "GuildService")
		GuildService = if ok and service then service else false
	end
	if not GuildService then
		return nil
	end
	local ok, data = pcall(GuildService.Data, player)
	return if ok and type(data) == "table" and type(data.tag) == "string" and data.tag ~= "" then data.tag else nil
end

-- The tournament now (a test tournament first).
local function currentNow(now: number): Current
	local t = test
	if t then
		return { id = t.id, startAt = t.startAt, phase = t.phase, test = true }
	end
	local f = forced
	if f and now < Tourney.times(f.startAt).ends then
		return { id = f.id, startAt = f.startAt, phase = Tourney.phaseFor(f.startAt, now), test = false }
	end
	local phase, startAt = Tourney.phaseAt(now)
	return { id = Tourney.idOf(startAt), startAt = startAt, phase = phase :: Phase, test = false }
end

local function cur(): Current
	return current or currentNow(Clock.now())
end

local onMessage: (message: Bus.Message) -> ()

-- The mode of a tournament on this server (decided once per tournament by a fresh probe, retried once, so a store error
-- at boot does not make every later Saturday local; yields). A test tournament is always local, and so is everything
-- on a non-world server. A global tournament subscribes the bus if the boot probe failed.
local function modeOf(id: string, isTest: boolean): Mode
	local known: Mode? = modes[id]
	if known then
		return known
	end
	if isTest or not ServerMode.isWorld() then
		modes[id] = "local"
		return "local"
	end
	while deciding[id] do
		task.wait(0.1)
	end
	local decided: Mode? = modes[id]
	if decided then
		return decided
	end
	deciding[id] = true
	local online = false
	for attempt = 1, 2 do
		local ok, result = pcall(Store.probe, true)
		online = ok and result == true
		if online or RunService:IsStudio() then
			break
		end
		if attempt == 1 then
			task.wait(CFG.probeRetry)
		end
	end
	deciding[id] = nil
	local m: Mode = if online then "global" else "local"
	modes[id] = m
	log:info("tournament %s runs %s", id, m)
	if m == "global" then
		task.spawn(Bus.start, onMessage, true)
	end
	return m
end

-- Publishing --------------------------------------------------------------------------------------------------------

local function runnerOf(key: string): Runner.Handle?
	for _, r in runners do
		if r.Has(key) then
			return r
		end
	end
	return nil
end

local function payloadFor(player: Player): Types.TourneyClient?
	local char = character(player)
	if not char then
		return nil
	end
	local c = cur()
	local key = keyOf(player)
	local state = stateOf(char)
	local signed = state.signed
	local inv = invites[player]
	local out: Types.TourneyClient = {
		mode = modes[c.id],
		phase = c.phase,
		startAt = c.startAt,
		id = c.id,
		server = ServerMode.get(),
		test = if c.test then true else nil,
		signed = if signed and signed.id == c.id
			then { bracket = signed.bracket, here = if (signed :: Signed).here then true else nil }
			else nil,
		invite = if inv then { expiresAt = inv.expiresAt, range = inv.range } else nil,
		live = nil,
		count = nil,
		watch = nil,
	}
	if signed and signed.id == c.id then
		local known = hudCounts[signed.bracket]
		out.count = if known and known.id == c.id then known.n else nil
	end
	if c.phase == "running" and feed.id == c.id and ServerMode.isWorld() then
		local rows: { LiveRow } = {}
		for _, row in feed.rows do
			table.insert(rows, row)
		end
		-- the finals first, then the semifinals; by bracket, then by match
		table.sort(rows, function(x: LiveRow, y: LiveRow): boolean
			if x.r ~= y.r then
				return x.r == "final"
			end
			if x.b ~= y.b then
				return x.b < y.b
			end
			return x.m < y.m
		end)
		out.watch = if #rows > 0 then rows else nil
	end
	local r = if key then runnerOf(key) else nil
	if r == nil and ServerMode.get() == "tournament" then
		-- a tournament server: everybody sees its bracket (after the final too, until everybody went home)
		for _, any in runners do
			r = any
		end
		r = r or hostRunner
	end
	if r and key then
		local me = r.Me(key)
		out.live = {
			bracket = r.bracket,
			range = r.range,
			view = r.View(),
			me = if me
				then { place = me.place, field = me.field, at = nil, state = me.state }
				else { place = nil, field = nil, at = nil, state = "spectator" },
			endsAt = hostEndsAt,
		}
	end
	return out
end

local function publish(player: Player)
	if not player.Parent or not PlayerStateService.HasState(player) then
		return
	end
	local payload = payloadFor(player)
	local ok, json = pcall(HttpService.JSONEncode, HttpService, payload)
	local encoded = if ok then json else tostring(os.clock())
	if lastSent[player] == encoded then
		return
	end
	lastSent[player] = encoded
	PlayerStateService.Set(player, { "tourney" }, payload)
end

local function publishAll()
	for _, player in Players:GetPlayers() do
		publish(player)
	end
end

-- Rewards (F1-F4) ---------------------------------------------------------------------------------------------------

local function sendReward(id: string, bracket: string, key: string, place: number, showed: boolean, size: number)
	local r = Tourney.rewardsFor(place, showed, size)
	if r.shards <= 0 and r.tokens <= 0 and r.title == nil and #r.cosmetics == 0 then
		return
	end
	local userId = Leaderboard.parseKey(key)
	local charId = charIds[key]
	if not userId or not charId then
		log:warn("tournament %s: no character for the reward of %s", id, key)
		return
	end
	local outgoing = {
		from = "system",
		subjectKey = "mail.subject.tourney",
		args = { place = Tourney.placeArg(place) },
		charId = charId,
		shards = if r.shards > 0 then r.shards else nil,
		tokens = if r.tokens > 0 then r.tokens else nil,
		cosmetics = if #r.cosmetics > 0 then r.cosmetics else nil,
		timedTitle = if r.title then { id = r.title, untilTs = Clock.now() + (r.titleDays or 0) * 86400 } else nil,
		once = `tourney_{id}_{bracket}_{key}`,
	}
	task.spawn(function()
		local ok, err = MailService.Send(userId, outgoing)
		if not ok then
			log:warn("tournament %s: reward mail for %s failed: %s", id, key, tostring(err))
		end
	end)
end

-- 2026-12-15 turniej_wdr (audit P7): a confirmed player of a cancelled group gets the participation tokens by mail.
local function sendConsolation(id: string, lead: string, key: string, charId: string?)
	local r = Tourney.rewardsFor(nil, true, nil)
	local userId = Leaderboard.parseKey(key)
	local cid = charId or charIds[key]
	if r.tokens <= 0 or not userId or not cid then
		return
	end
	task.spawn(function()
		local ok, err = MailService.Send(userId, {
			from = "system",
			subjectKey = "mail.subject.tourneyCancelled",
			charId = cid,
			tokens = r.tokens,
			once = `tourney_{id}_{lead}_{key}`,
		})
		if not ok then
			log:warn("tournament %s: consolation mail for %s failed: %s", id, key, tostring(err))
		end
	end)
end

local function onPlace(
	id: string,
	bracket: string,
	key: string,
	place: number,
	showed: boolean,
	player: Player?,
	size: number
)
	local paidKey = `{id}|{bracket}|{key}`
	if paid[paidKey] then
		return
	end
	paid[paidKey] = true
	sendReward(id, bracket, key, place, showed, size)
	if player and keyOf(player) == key then
		local char = character(player)
		if char then
			local state = stateOf(char)
			local nextState: Types.TourneyState = {
				signed = nil,
				played = state.played + (if showed then 1 else 0),
				won = state.won + (if place == 1 then 1 else 0),
				best = if showed then (if state.best == 0 then place else math.min(state.best, place)) else state.best,
			}
			PlayerStateService.Set(player, { "character", "tourney" }, nextState)
			Analytics.custom(player, "TourneyPlace", place)
			if place > 1 then
				toast(player, "tourney.out", { place = Tourney.placeArg(place) }, "info")
			end
		end
	end
end

local function refreshBoards(champions: Hall.Champions?)
	if not ServerMode.isWorld() then
		return
	end
	local full = champions or Hall.peek()
	local value = if full then Hall.recent(full) else nil
	local json: string? = nil
	if value then
		local ok, encoded = pcall(HttpService.JSONEncode, HttpService, value)
		json = if ok then encoded else nil
	end
	hallJson = json
	for _, board in CollectionService:GetTagged("TourneyFameBoard") do
		board:SetAttribute("Hall", json)
		board:SetAttribute("Mode", if DataService.HasDataStoreAccess() then "global" else "local")
	end
	for _, plaque in CollectionService:GetTagged("TourneyFamePlinth") do
		local i = plaque:GetAttribute("Plinth")
		local b = if type(i) == "number" then Arena.BRACKETS[i] else nil
		local list = if value and b then value[b.id] else nil
		local top = if list then list[1] else nil
		plaque:SetAttribute("HeroName", if top then top.name else nil)
		plaque:SetAttribute("ClassKey", if top then top.class else nil)
		plaque:SetAttribute("TourneyId", if top then top.id else nil)
		-- 2026-12-15 plac_czempionow (audit arena_wyglad P7): the champion's statue in their own look
		-- (World/FameStatues); an older champion without a stored look stands as the class figure of `ClassKey`
		local topId = if top then top.id else nil
		local lookKey = if top and top.key then StatueLook.tourneyKey(top.id, top.key) else nil
		if lookKey then
			task.spawn(function()
				local look = StatueLooks.get(lookKey)
				local ok, json = pcall(HttpService.JSONEncode, HttpService, look)
				if plaque:GetAttribute("TourneyId") == topId then
					plaque:SetAttribute("Statue", if look and ok then json else nil)
				end
			end)
		else
			plaque:SetAttribute("Statue", nil)
		end
	end
end

local function announceChampion(range: string, name: string, isLocal: boolean)
	local args = { player = name, range = range }
	if isLocal then
		local at = math.max(os.clock(), championLine)
		championLine = at + CHAMPION_GAP
		task.delay(at - os.clock(), function()
			AnnounceService.Server("tourney.champion", args)
		end)
	else
		AnnounceService.Global("tourney.champion", "tourney.championGlobal", args)
		-- a tournament server: the big message for everybody here
		Net.FireAll("BossAnnounce", "tourney.championBig", args)
	end
end

-- After a bracket (a group of brackets: `members`, the lead first): the champion announced, the Hall of Fame with the
-- finalist, the final's score and the players at the start (2026-12-15 turniej_wdr, audit P6).
local function onBracketDone(
	id: string,
	bracket: string,
	members: { string },
	range: string,
	players: { Runner.PlayerEntry },
	championKey: string?,
	cancelled: boolean,
	isLocal: boolean,
	isTest: boolean,
	final: Runner.Final?
)
	runners[bracket] = nil
	publishAll()
	if cancelled or championKey == nil then
		log:info("tournament %s bracket %s: no champion", id, bracket)
		return
	end
	local player = playerOfKey(championKey)
	local char = if player then character(player) else nil
	local name = if char then char.name else championKey
	announceChampion(range, name, isLocal)
	if player and char and not isTest then
		local finalist: Runner.PlayerEntry? = nil
		for _, p in players do
			if final and p.key == final.loser then
				finalist = p
			end
		end
		local score = if final and final.score then `{final.score[1]}:{final.score[2]}` else nil
		local entry: Hall.Entry = {
			id = id,
			name = char.name,
			class = char.class :: string,
			userId = player.UserId,
			guild = guildTag(player),
			key = championKey,
			range = if #members > 1 then range else nil,
			fin = if finalist then finalist.name else nil,
			finClass = if finalist then finalist.class else nil,
			score = score,
			n = #players,
		}
		-- 2026-12-15 plac_czempionow: the champion's look for the statue, stored before the Hall names them
		local look = StatueLook.capture(char, PlayerStateService.Get(player, { "account" }))
		task.spawn(function()
			StatueLooks.remember(StatueLook.tourneyKey(id, championKey), look)
			if Hall.add(members, entry) then
				refreshBoards(Hall.peek())
			end
		end)
	end
end

-- The live semifinals and finals (audit P5) --------------------------------------------------------------------------

local function feedRow(id: string, lead: string, row: LiveRow)
	if feed.id ~= id then
		feed = { id = id, rows = {} }
	end
	feed.rows[`{lead}_{row.m}`] = row
	publishAll()
end

-- A match of a runner here: a semifinal or the final goes to the feed (a local runner) or to every server (a
-- tournament server; the bus message, `watch` = the world servers can send spectators).
local function onRunnerMatch(id: string, lead: string, range: string, isLocal: boolean, info: Runner.MatchInfo)
	local fromEnd = info.rounds - info.round
	if fromEnd > 1 then
		return
	end
	local winnerName = if info.winner == info.a then info.nameA elseif info.winner == info.b then info.nameB else nil
	local sc = if info.score then `{info.score[1]}:{info.score[2]}` else nil
	local live: Bus.Live = {
		r = if fromEnd == 0 then "final" else "semi",
		m = info.id,
		a = info.nameA,
		z = info.nameB,
		w = winnerName,
		sc = sc,
		f = info.field,
		g = range,
	}
	if isLocal then
		feedRow(id, lead, {
			b = lead,
			m = live.m,
			r = live.r,
			a = live.a,
			z = live.z,
			w = live.w,
			sc = live.sc,
			g = live.g,
			watch = false,
		})
	else
		Bus.publish({ op = "live", id = id, b = lead, l = live }, true)
	end
end

-- Runners ---------------------------------------------------------------------------------------------------------

local function arenaApi(): Runner.ArenaApi
	return {
		RunMatch = ArenaService.RunMatch,
		MatchFinished = ArenaService.MatchFinished,
		ForceWin = ArenaService.ForceWin,
		AdminStop = ArenaService.AdminStop,
		CanFight = ArenaService.CanFight,
		InMatch = ArenaService.InMatch,
	}
end

local function entrantOf(player: Player, key: string): ArenaRules.Entrant?
	local char = character(player)
	if not char or keyOf(player) ~= key then
		return nil
	end
	local state = ArenaService.State(player)
	return {
		key = key,
		userId = player.UserId,
		slot = tonumber(PlayerStateService.Get(player, { "session", "slot" })) or 0,
		name = char.name,
		class = char.class :: string,
		level = char.level,
		rating = if state then ArenaRules.ratingOf(state, Arena.MODES["1v1"]) else Arena.ELO.start,
		played = if state then tonumber(state.played) or 0 else 0,
	}
end

-- A pool of venue ids (the fields of a tournament server, or the one Ristalle shared by the local runners).
local function pool(venues: { string }, ready: () -> boolean): Runner.FieldPool
	local free: { [string]: boolean } = {}
	for _, v in venues do
		free[v] = true
	end
	local p = {} :: any
	function p.take(_self: Runner.FieldPool): string?
		if not ready() then
			return nil
		end
		for _, v in venues do
			if free[v] then
				free[v] = false
				return v
			end
		end
		return nil
	end
	function p.give(_self: Runner.FieldPool, venue: string)
		if free[venue] ~= nil then
			free[venue] = true
		end
	end
	function p.number(_self: Runner.FieldPool, venue: string): number
		return table.find(venues, venue) or 1
	end
	return p :: Runner.FieldPool
end

local function startRunner(
	id: string,
	bracket: string,
	players: { Runner.PlayerEntry },
	fields: Runner.FieldPool,
	isLocal: boolean,
	isTest: boolean,
	group: { string }?
): Runner.Handle
	local members = group or { bracket }
	local range = Tourney.groupRange(members)
	for _, p in players do
		local char = character(p.player)
		if char then
			charIds[p.key] = char.id
		end
	end
	local handle = Runner.start({
		id = id,
		bracket = bracket,
		range = range,
		players = players,
		fields = fields,
		arena = arenaApi(),
		direct = isLocal,
		waitBusy = isLocal,
		online = playerOfKey,
		entrant = entrantOf,
		toast = toast,
		onPlace = function(key: string, place: number, showed: boolean, player: Player?)
			if isTest then
				-- a test tournament gives no rewards (statistics neither): only the place
				if player then
					toast(player, "tourney.out", { place = Tourney.placeArg(place) }, "info")
				end
				return
			end
			onPlace(id, bracket, key, place, showed, player, #players) -- the bracket size scales shards (2026-12-11)
		end,
		onDone = function(championKey: string?, cancelled: boolean, final: Runner.Final?)
			onBracketDone(id, bracket, members, range, players, championKey, cancelled, isLocal, isTest, final)
		end,
		onChange = publishAll,
		onMatch = function(info: Runner.MatchInfo)
			onRunnerMatch(id, bracket, range, isLocal, info)
		end,
	})
	runners[bracket] = handle
	runnerId = id
	return handle
end

-- Local mode (D8) ---------------------------------------------------------------------------------------------------

-- The signed players of tournament `id` on this server, by bracket.
local function signedHere(id: string): { [string]: { Player } }
	local out: { [string]: { Player } } = {}
	for _, player in Players:GetPlayers() do
		local char = character(player)
		local signed = if char then stateOf(char).signed else nil
		if signed and signed.id == id then
			local list = out[signed.bracket] or {}
			table.insert(list, player)
			out[signed.bracket] = list
		end
	end
	return out
end

-- Whether a signup counts as "I'm here" (a test tournament has no confirmation: every signup does).
local function confirmed(c: Current, signed: Signed?): boolean
	return signed ~= nil and (c.test or signed.here == true)
end

local function clearFor(player: Player, reasonKey: string, args: { [string]: any }?)
	toast(player, reasonKey, args, "warning")
	setSigned(player, nil)
	invites[player] = nil
end

-- 19:55 locally: the unconfirmed are told, the brackets with too few confirmed merge (Logic/Tourney.groups), the
-- groups with enough are invited, the others cancelled (the confirmed get the participation tokens).
local function inviteLocal(c: Current): number
	local n = 0
	local expiresAt = Clock.now() + RULES.window.invite
	accepted[c.id] = accepted[c.id] or {}
	local here: { [string]: { Player } } = {}
	local counts: { [string]: number } = {}
	for bracket, list in signedHere(c.id) do
		for _, player in list do
			local char = character(player)
			if char and confirmed(c, stateOf(char).signed :: Signed?) then
				local l = here[bracket] or {}
				table.insert(l, player)
				here[bracket] = l
				counts[bracket] = #l
			else
				clearFor(player, "tourney.notConfirmed", nil)
			end
		end
	end
	local byBracket: { [string]: { string } } = {}
	localGroups[c.id] = byBracket
	for _, group in Tourney.groups(counts) do
		local range = Tourney.groupRange(group)
		local players: { Player } = {}
		for _, bracket in group do
			byBracket[bracket] = group
			for _, player in (here[bracket] or {}) :: { Player } do
				table.insert(players, player)
			end
		end
		if #players >= RULES.minPlayers then
			for _, player in players do
				invites[player] = { id = c.id, bracket = group[1], code = nil, expiresAt = expiresAt, range = range }
				n += 1
			end
		else
			for _, player in players do
				local key = keyOf(player)
				if key and not c.test then
					sendConsolation(c.id, group[1], key, nil)
				end
				clearFor(
					player,
					"tourney.cancelled",
					{ range = range, tokens = if c.test then 0 else RULES.participantTokens }
				)
			end
		end
	end
	publishAll()
	return n
end

-- The local brackets start: the players that accepted and are here, one Runner a group (by its lead bracket), the
-- Ristalle held for all.
local function startLocal(c: Current): number
	local list: { [string]: boolean } = accepted[c.id] or {}
	local groupOf: { [string]: { string } } = localGroups[c.id] or {}
	local byBracket: { [string]: { Runner.PlayerEntry } } = {}
	local count = 0
	for key in list do
		local player = playerOfKey(key)
		local char = if player then character(player) else nil
		local signed = if char then stateOf(char).signed else nil
		if player and char and signed and signed.id == c.id then
			local group = groupOf[signed.bracket]
			local lead = if group then group[1] else signed.bracket
			local entries = byBracket[lead] or {}
			table.insert(entries, {
				player = player,
				key = key,
				rating = rating1v1(player),
				t = 0,
				name = char.name,
				class = char.class :: string,
			})
			byBracket[lead] = entries
			count += 1
		end
	end
	if count == 0 then
		return 0
	end
	-- one field for every bracket: the sand of the Ristalle, before every duel and ranked match waiting for it
	local sand = { id = `tourney_{c.id}`, granted = false }
	localSand = sand
	Sand.request("tourney", sand.id, function()
		sand.granted = true
	end, true)
	local fields = pool({ "ristalle" }, function(): boolean
		return sand.granted
	end)
	for _, b in Arena.BRACKETS do
		local entries = byBracket[b.id]
		if entries then
			local group: { string } = groupOf[b.id] or { b.id }
			-- signup order from the store (the local fake keeps it); the rating decides first anyway
			for _, member in group do
				local signups = Store.readSignups("local", c.id, member)
				if signups then
					for _, e in entries do
						for _, s in signups do
							if s.key == e.key then
								e.t = s.t
							end
						end
					end
				end
			end
			startRunner(c.id, b.id, entries, fields, true, c.test, group)
			for _, e in entries do
				if ArenaService.InQueue(e.player) then
					ArenaService.Leave(e.player)
					toast(e.player, "tourney.error.inBracket", nil, "warning")
				end
			end
		end
	end
	return count
end

local function releaseSand()
	local sand = localSand
	if sand and next(runners) == nil then
		localSand = nil
		Sand.cancel(sand.id)
		Sand.release("tourney", sand.id)
	end
end

-- Global mode (D4-D6) -----------------------------------------------------------------------------------------------

-- A record of bracket `b` seen here (a message or an own read): invitations, "not picked" or "cancelled".
local function applyRecord(id: string, b: string, record: Store.Record)
	local recordKey = `{id}_{b}`
	records[recordKey] = record
	local done = handled[recordKey] or {}
	handled[recordKey] = done
	local range = record.range or Tourney.rangeOf(b)
	local inList: { [string]: boolean } = {}
	for _, k in record.keys do
		inList[k] = true
	end
	for _, player in Players:GetPlayers() do
		local char = character(player)
		local key = keyOf(player)
		local signed = if char then stateOf(char).signed else nil
		if key and signed and signed.id == id and signed.bracket == b and not done[key] then
			done[key] = true
			local isHere = (signed :: Signed).here == true
			if inList[key] and record.code then
				invites[player] = {
					id = id,
					bracket = if record.group then record.group[1] else b, -- the server's ref: the lead bracket
					code = record.code,
					expiresAt = Clock.now() + RULES.window.invite,
					range = range,
				}
			elseif not isHere then
				clearFor(player, "tourney.notConfirmed", nil)
			elseif record.state == "cancelled" then
				clearFor(
					player,
					if record.reason == "service" then "tourney.cancelled.service" else "tourney.cancelled",
					{ range = range, tokens = RULES.participantTokens }
				)
			else
				clearFor(player, "tourney.notPicked", { range = range, rating = record.minRating or 0 })
				Net.Fire(
					player,
					"SystemMessage",
					"tourney.notPicked",
					{ range = range, rating = record.minRating or 0 }
				)
			end
		end
	end
	publishAll()
end

onMessage = function(message: Bus.Message)
	if message.op == "force" then
		-- S131: a forced tournament (also this server's own publish); a test tournament here keeps it out
		local startAt = message.t
		local now = Clock.now()
		if startAt and test == nil and startAt > now and startAt <= now + 3 * 3600 then
			forced = { id = message.id, startAt = startAt } -- the next step (every second) announces the signups
		end
		return
	end
	local c = cur()
	if message.id ~= c.id or c.test then
		return
	end
	if message.op == "live" then
		local l = message.l
		if l then
			feedRow(message.id, message.b, {
				b = message.b,
				m = l.m,
				r = l.r,
				a = l.a,
				z = l.z,
				w = l.w,
				sc = l.sc,
				g = l.g,
				watch = true,
			})
		end
		return
	end
	task.spawn(function()
		local mode: Mode = modeOf(c.id, false)
		for _ = 1, 2 do
			local ok, record = Store.readServer(mode, message.id, message.b)
			if ok and record then
				applyRecord(message.id, message.b, record)
				return
			end
			task.wait(2)
		end
	end)
end

-- The organizer: one server (the lock). It reads every bracket, keeps the confirmed ("I'm here"), merges the brackets
-- with too few (Logic/Tourney.groups) and, group after group, picks, reserves a server and writes the same record under
-- each bracket of the group (the lead bracket is the server's ref). A group under minPlayers is cancelled and its
-- confirmed players get the participation tokens by mail (audit P7); a bracket with signups but nobody confirmed gets
-- a cancelled record (its players hear "not confirmed").
local function organize(c: Current)
	if organized[c.id] then
		return
	end
	organized[c.id] = true
	local mode: Mode = modeOf(c.id, false)
	if mode ~= "global" then
		return
	end
	if not Store.tryLock(mode, c.id, if game.JobId ~= "" then game.JobId else Bus.ServerId) then
		return
	end
	log:info("tournament %s: this server organizes", c.id)
	local times = Tourney.times(c.startAt)
	local all: { [string]: { Tourney.Entry } } = {}
	local counts: { [string]: number } = {}
	local function cancelled(group: { string }, reason: string, n: number)
		for _, bracket in group do
			Store.writeServer(mode, c.id, bracket, {
				state = "cancelled",
				reason = reason,
				keys = {},
				players = {},
				n = n,
				startAt = c.startAt,
				group = if #group > 1 then group else nil,
				range = if #group > 1 then Tourney.groupRange(group) else nil,
			})
			Bus.publish({ op = "cancel", id = c.id, b = bracket }, true)
		end
	end
	for _, b in Arena.BRACKETS do
		local entries = Store.readSignups(mode, c.id, b.id)
		if entries == nil then
			task.wait(5)
			entries = Store.readSignups(mode, c.id, b.id)
		end
		if entries == nil then
			log:error("tournament %s bracket %s: the signups could not be read", c.id, b.id)
			cancelled({ b.id }, "service", 0)
		elseif #entries > 0 then
			local here: { Tourney.Entry } = {}
			for _, e in entries do
				if e.here then
					table.insert(here, e)
				end
			end
			all[b.id] = here
			counts[b.id] = #here
			if #here == 0 then
				cancelled({ b.id }, "unconfirmed", 0) -- nobody pressed "I'm here": they hear it
			end
		end
	end
	local function consolation(group: { string }, entries: { Tourney.Entry })
		for _, e in entries do
			sendConsolation(c.id, group[1], e.key, e.charId)
		end
	end
	local function groupOf(group: { string })
		local lead = group[1]
		local range = Tourney.groupRange(group)
		local entries: { Tourney.Entry } = {}
		for _, bracket in group do
			for _, e in (all[bracket] or {}) :: { Tourney.Entry } do
				table.insert(entries, e)
			end
		end
		local picked, _, threshold = Tourney.pick(entries, RULES.cap, times.open)
		log:info("tournament %s group %s: %d confirmed, %d picked", c.id, range, #entries, #picked)
		if #picked < RULES.minPlayers then
			cancelled(group, "few", #picked)
			consolation(group, entries)
			return
		end
		local code, ps = Store.reserve(mode)
		if not code or not ps then
			task.wait(2)
			code, ps = Store.reserve(mode)
		end
		if not code or not ps then
			log:error("tournament %s group %s: no server could be reserved", c.id, range)
			cancelled(group, "service", #picked)
			consolation(group, entries)
			return
		end
		local keys: { string } = {}
		local players = {}
		for _, e in picked do
			table.insert(keys, e.key)
			table.insert(players, { k = e.key, n = e.name, c = e.class, r = e.rating, t = e.t })
		end
		local record: Store.Record = {
			state = "open",
			code = code,
			ps = ps,
			keys = keys,
			players = players,
			n = #picked,
			startAt = c.startAt,
			minRating = threshold,
			group = if #group > 1 then group else nil,
			range = if #group > 1 then range else nil,
		}
		for _, bracket in group do
			Store.writeServer(mode, c.id, bracket, record)
		end
		-- the registry before the message: the tournament server starts with its first player
		ServerMode.register(Store.backend(mode), ps, "tournament", `{c.id}_{lead}`)
		for _, bracket in group do
			Bus.publish({ op = "open", id = c.id, b = bracket }, true)
		end
	end
	for _, group in Tourney.groups(counts) do
		local ok, err = pcall(function()
			groupOf(group)
		end)
		if not ok then
			log:error("tournament %s group %s: organizing failed: %s", c.id, group[1], tostring(err))
		end
	end
end

-- D6: a world server reads the records of its signed players itself (a lost message), at most twice.
local function recheck(c: Current)
	rechecks[c.id] = (rechecks[c.id] or 0) + 1
	local mode: Mode = modeOf(c.id, false)
	if mode ~= "global" then
		return
	end
	local need: { [string]: boolean } = {}
	for bracket, list in signedHere(c.id) do
		for _, player in list do
			local key = keyOf(player)
			local done = handled[`{c.id}_{bracket}`]
			if key and not (done and done[key]) then
				need[bracket] = true
			end
		end
	end
	for bracket in need do
		local ok, record = Store.readServer(mode, c.id, bracket)
		if ok and record then
			applyRecord(c.id, bracket, record)
		end
	end
end

-- Signups (D2) ------------------------------------------------------------------------------------------------------

local function signup(player: Player, sign: boolean): (boolean, string?)
	local char = character(player)
	local key = keyOf(player)
	if not char or not key then
		return false, "error.wrongPhase"
	end
	if not ServerMode.isWorld() then
		return false, "tourney.error.notWorld"
	end
	local now = Clock.now()
	local c = currentNow(now)
	local state = stateOf(char)
	local signed = state.signed
	if sign then
		local ok, err = Tourney.canSignup({ level = char.level, phase = c.phase, signed = signed, id = c.id })
		if not ok then
			return false, err
		end
		local bracket = Tourney.bracketOf(char.level) :: string
		local mode: Mode = modeOf(c.id, c.test)
		local openAt = if c.test then c.startAt - 1 else Tourney.times(c.startAt).open
		-- 2026-12-15 turniej_wdr: a signup in the confirmation phase is "I'm here" at once
		local here = c.phase == "confirm"
		local stored = Store.signup(mode, c.id, bracket, key, {
			n = char.name,
			c = char.class :: string,
			r = rating1v1(player),
			l = char.level,
			t = math.floor(now),
			i = char.id,
			p = if here then true else nil,
		}, openAt)
		if not stored then
			return false, "tourney.error.service"
		end
		if character(player) ~= char then
			return false, "error.wrongPhase"
		end
		setSigned(player, { id = c.id, bracket = bracket, here = if here then true else nil })
		charIds[key] = char.id
		toast(
			player,
			if here then "tourney.hereOk" else "tourney.signedUp",
			{ range = Tourney.rangeOf(bracket) },
			"success"
		)
		Analytics.custom(player, "TourneySignup", char.level)
		publish(player)
		task.spawn(function()
			local n = Store.count(mode, c.id, bracket, Clock.now())
			if n then
				hudCounts[bracket] = { id = c.id, n = n }
				publishAll()
			end
		end)
		return true, nil
	end
	local ok, err = Tourney.canUnsign({ phase = c.phase, signed = signed, id = c.id })
	if not ok then
		return false, err
	end
	local s = (signed :: any) :: { id: string, bracket: string }
	local mode: Mode = modeOf(c.id, c.test)
	if not Store.unsign(mode, s.id, s.bracket, key) then
		return false, "tourney.error.service"
	end
	if character(player) == char then
		setSigned(player, nil)
	end
	toast(player, "tourney.withdrawn", nil, "info")
	publish(player)
	return true, nil
end

-- 2026-12-15 turniej_wdr (owner: "I'm here" on Saturday): the confirmation of a signup of this tournament; the
-- rating of now seeds it. Only the confirmed are invited at 19:55.
local function confirm(player: Player): (boolean, string?)
	local char = character(player)
	local key = keyOf(player)
	if not char or not key then
		return false, "error.wrongPhase"
	end
	if not ServerMode.isWorld() then
		return false, "tourney.error.notWorld"
	end
	local c = currentNow(Clock.now())
	local signed = stateOf(char).signed :: Signed?
	local ok, err = Tourney.canConfirm({ phase = c.phase, signed = signed, id = c.id })
	if not ok then
		return false, err
	end
	local s = signed :: Signed
	local mode: Mode = modeOf(c.id, c.test)
	local openAt = if c.test then c.startAt - 1 else Tourney.times(c.startAt).open
	if not Store.confirm(mode, c.id, s.bracket, key, rating1v1(player), openAt) then
		-- the store lost the signup (the local one forgets on a new server; the character keeps it): again, confirmed
		local stored = Store.signup(mode, c.id, s.bracket, key, {
			n = char.name,
			c = char.class :: string,
			r = rating1v1(player),
			l = char.level,
			t = math.floor(Clock.now()),
			i = char.id,
			p = true,
		}, openAt)
		if not stored then
			return false, "tourney.error.service"
		end
	end
	if character(player) ~= char then
		return false, "error.wrongPhase"
	end
	setSigned(player, { id = s.id, bracket = s.bracket, here = true })
	toast(player, "tourney.hereOk", { range = Tourney.rangeOf(s.bracket) }, "success")
	publish(player)
	return true, nil
end

-- 2026-12-15 turniej_wdr (audit P5): "Watch" a live bracket of another server: a seat on its tournament server as a
-- spectator (no fight, no reward; the tournament server admits at most Config.Tourney.watchCap of them).
local function watch(player: Player, bracket: string): (boolean, string?)
	local key = keyOf(player)
	if not key or not ServerMode.isWorld() then
		return false, "tourney.error.notWorld"
	end
	local c = cur()
	if c.phase ~= "running" or c.test or modes[c.id] ~= "global" or Arena.bracket(bracket) == nil then
		return false, "tourney.error.noLive"
	end
	local record: Store.Record? = records[`{c.id}_{bracket}`]
	if record == nil then
		local ok, value = Store.readServer("global", c.id, bracket)
		record = if ok then value else nil
	end
	if not record or record.state ~= "open" or not record.code then
		return false, "tourney.error.noLive"
	end
	local blocked = ArenaService.CanFight(player)
	if blocked then
		return false, blocked
	end
	if Transfer.busy(player) then
		return false, "error.busy"
	end
	if ArenaService.InQueue(player) then
		ArenaService.Leave(player)
	end
	local lead = if record.group then record.group[1] else bracket
	local code = record.code :: string
	local data = {
		serverMode = "tournament",
		tourney = `{c.id}_{lead}`,
		slot = tonumber(PlayerStateService.Get(player, { "session", "slot" })) or 0,
		returnJob = game.JobId,
		watch = true,
	}
	Transfer.toReserved(player, code, data, function(_reason: string)
		toast(player, "tourney.error.teleport", nil, "warning")
	end)
	return true, nil
end

local function respond(player: Player, accept: boolean): (boolean, string?)
	local inv = invites[player]
	local key = keyOf(player)
	if not inv or not key or Clock.now() > inv.expiresAt then
		return false, "party.error.expired"
	end
	if not accept then
		invites[player] = nil
		setSigned(player, nil)
		toast(player, "tourney.declined", nil, "info")
		publish(player)
		return true, nil
	end
	local blocked = ArenaService.CanFight(player)
	if blocked then
		return false, blocked
	end
	if inv.code == nil then
		-- local mode: the bracket starts here at 19:00
		invites[player] = nil
		local list = accepted[inv.id] or {}
		list[key] = true
		accepted[inv.id] = list
		charIds[key] = (character(player) :: Types.CharacterData).id
		toast(player, "tourney.signed", { range = inv.range }, "success")
		publish(player)
		return true, nil
	end
	if Transfer.busy(player) then
		return false, "error.busy"
	end
	local slot = tonumber(PlayerStateService.Get(player, { "session", "slot" })) or 0
	local code = inv.code :: string
	local data = {
		serverMode = "tournament",
		tourney = `{inv.id}_{inv.bracket}`,
		slot = slot,
		returnJob = game.JobId,
	}
	local tries = 0
	local function onFail(_reason: string)
		tries += 1
		if tries < 2 and player.Parent == Players and invites[player] == inv then
			Transfer.toReserved(player, code, data, onFail)
			return
		end
		toast(player, "tourney.error.teleport", nil, "warning")
	end
	Transfer.toReserved(player, code, data, onFail)
	return true, nil
end

-- The loop (world servers) ------------------------------------------------------------------------------------------

local function announceAt(key: string, args: { [string]: any })
	AnnounceService.Server(key, args)
end

-- "19:30 PL": a moment in the tournament's own time (owner: Saturday 20:00 Polish time).
local function plTime(t: number): string
	return `{Schedule.clockIn(t, Tourney.DEF.tz or { std = 0, dst = 0 })} PL`
end

-- 2026-12-15 turniej_wdr (audit P3): the announcements before the start (Logic/Tourney.reminders) and a toast and a
-- chat line to the signed players here who still have to act.
local function remind(c: Current, key: string)
	local args = { time = plTime(c.startAt), to = plTime(Tourney.times(c.startAt).organize) }
	announceAt(`tourney.announce.{key}`, args)
	for _, list in signedHere(c.id) do
		for _, player in list do
			local char = character(player)
			local signed = if char then stateOf(char).signed :: Signed? else nil
			if signed and not signed.here then
				if key == "confirm" or key == "confirmEnds" then
					toast(player, "tourney.confirmNow", { to = args.to }, "warning")
					Net.Fire(player, "SystemMessage", "tourney.confirmNow", { to = args.to })
				elseif key == "day" or key == "hour" then
					Net.Fire(player, "SystemMessage", `tourney.remind.{key}`, { time = args.time })
				end
			end
		end
	end
end

local function onPhase(c: Current, from: Phase?)
	if c.phase == "signup" then
		if not c.test then
			announceAt("tourney.announce.open", { time = plTime(Tourney.times(c.startAt).close) })
		end
		task.spawn(modeOf, c.id, c.test)
	elseif c.phase == "confirm" then
		task.spawn(modeOf, c.id, c.test) -- the confirmation's own announcement is a reminder (step)
	elseif c.phase == "inviting" then
		task.spawn(function()
			local mode: Mode = modeOf(c.id, c.test)
			if mode == "local" then
				inviteLocal(c)
			else
				organize(c)
			end
		end)
	elseif c.phase == "running" then
		if not c.test then
			announceAt("tourney.announce.started", {})
		end
		if modes[c.id] == "local" or c.test then
			startLocal(c)
		end
	end
	if from == "running" and c.phase == "idle" then
		accepted = {}
		localGroups = {}
		feed = { id = "", rows = {} }
	end
end

local function step()
	local now = Clock.now()
	local t = test
	if t then
		if t.phase == "signup" and now >= t.closesAt then
			t.phase = "inviting"
			t.startAt = now + RULES.window.invite
		elseif t.phase == "inviting" and now >= t.startAt then
			t.phase = "running"
		end
	end
	local c = currentNow(now)
	local prev = current
	current = c
	if prev == nil or prev.id ~= c.id then
		-- a new tournament (or the first step): no announcements for phases this server did not see begin
		invites = {}
		if prev ~= nil and prev.phase ~= c.phase then
			onPhase(c, prev.phase)
		elseif prev == nil and (Tourney.signable(c.phase) or c.phase == "inviting") then
			task.spawn(modeOf, c.id, c.test)
			if c.phase == "inviting" then
				task.spawn(function()
					if modeOf(c.id, c.test) == "global" then
						organize(c)
					end
				end)
			end
		end
		publishAll()
	elseif prev.phase ~= c.phase then
		onPhase(c, prev.phase)
		publishAll()
	end
	-- the announcements before the start (a day, an hour, the confirmation, its last 15 min)
	if not c.test and lastStep > 0 and c.startAt > 0 then
		for _, r in Tourney.crossed(c.startAt, lastStep, now) do
			remind(c, r.key)
		end
	end
	-- the signup counts of the brackets of the signed players here (the HUD), every Config.Tourney.hudCount s
	if not c.test and Tourney.signable(c.phase) and now - lastCountRead >= CFG.hudCount then
		local mode: Mode? = modes[c.id]
		if mode then
			lastCountRead = now
			task.spawn(function()
				local changed = false
				for bracket in signedHere(c.id) do
					local n = Store.count(mode, c.id, bracket, now)
					if n then
						hudCounts[bracket] = { id = c.id, n = n }
						changed = true
					end
				end
				if changed then
					publishAll()
				end
			end)
		end
	end
	-- D6: own reads of the records after the organizer's time
	if not c.test and c.phase == "inviting" and modes[c.id] == "global" then
		local since = now - Tourney.times(c.startAt).organize
		local done = rechecks[c.id] or 0
		local due = CFG.recheck[done + 1]
		if due and since >= due then
			task.spawn(recheck, c)
		end
	end
	-- expired invitations
	for player, inv in table.clone(invites) do
		if now > inv.expiresAt then
			invites[player] = nil
			if inv.code ~= nil or not (accepted[inv.id] and accepted[inv.id][keyOf(player) or ""]) then
				setSigned(player, nil)
				toast(player, "tourney.inviteExpired", nil, "warning")
			end
			publish(player)
		end
	end
	-- a local tournament: the sand goes back when every bracket is over; a safety stop
	if next(runners) == nil then
		releaseSand()
		local t2 = test
		if t2 and t2.phase == "running" then
			-- the test tournament is over: its signups go
			for _, player in Players:GetPlayers() do
				local char = character(player)
				local signed = if char then stateOf(char).signed else nil
				if signed and signed.id == t2.id then
					setSigned(player, nil)
				end
			end
			accepted[t2.id] = nil
			test = nil
		end
	elseif runnerId and not test and now > Tourney.times(c.startAt).start + CFG.maxMinutes * 60 then
		-- 2026-12-15 turniej_wdr (audit: four brackets in turn on one field may not fit): the open matches go to the
		-- higher seed, so every bracket still has its champion and rewards
		log:error("tournament %s: the safety stop finished the local brackets by seeding", tostring(runnerId))
		for _, r in table.clone(runners) do
			r.Finish()
		end
	end
	lastStep = now
end

-- Tournament server (E1-E7) -----------------------------------------------------------------------------------------

local function lobbyCFrame(): CFrame
	local l = ArenaPit.layout("tournament").lobby
	local x, z = if l then l.x else 0, if l then l.z else 0
	local spread = if l then l.half - 4 else 4
	local rx = rng:float(-spread, spread)
	local rz = rng:float(-spread, spread)
	return WorldService.GroundCFrame("arena_pit", x + rx, z + rz)
end

local function joinDataOf(player: Player): any?
	local ok, data = pcall(function()
		return player:GetJoinData()
	end)
	return if ok then data else nil
end

local function homeOf(player: Player, reasonKey: string)
	task.spawn(Transfer.home, player, joinData[player] or joinDataOf(player), reasonKey, nil)
end

local function homeAll(reasonKey: string)
	for _, player in Players:GetPlayers() do
		homeOf(player, reasonKey)
	end
end

local function admit(player: Player)
	if player.Parent ~= Players then
		return
	end
	local data = joinDataOf(player)
	joinData[player] = data
	local r = hostRecord
	local ref = hostRef
	if not r or not ref then
		return -- the record is read at boot; admitted then
	end
	local tp = if type(data) == "table" and type(data.TeleportData) == "table" then data.TeleportData else {}
	local slot = tonumber(tp.slot)
	local key = if slot then Leaderboard.entryKey(player.UserId, slot) else nil
	-- 2026-12-15 turniej_wdr (audit P5): a spectator from a world server ("Watch"; TeleportData is no proof, but a
	-- spectator gets nothing and fights nobody: the fight rule below), while there is a seat
	local isWatcher = key ~= nil and not table.find(r.keys, key) and tp.watch == true
	if isWatcher then
		local seats = 0
		for _ in watchers do
			seats += 1
		end
		if seats >= CFG.watchCap or hostEndsAt ~= nil then
			homeOf(player, "tourney.watchFull")
			return
		end
		watchers[player] = true
	end
	if not key or (not isWatcher and not table.find(r.keys, key)) or hostEndsAt ~= nil then
		homeOf(player, "tourney.error.notInvited") -- Transfer.home shows the reason
		return
	end
	local ok, err = CharacterService.Play(player, slot :: number, { map = "arena_pit", at = lobbyCFrame() })
	if not ok then
		log:warn("%s could not enter the tournament: %s", player.Name, tostring(err))
		watchers[player] = nil
		homeOf(player, "tourney.error.notInvited")
		return
	end
	if isWatcher then
		toast(player, "tourney.watching", nil, "info")
	end
	local char = character(player)
	if char then
		charIds[key] = char.id
	end
	publish(player)
end

local function hostPresent(): { Runner.PlayerEntry }
	local out: { Runner.PlayerEntry } = {}
	local r = hostRecord
	if not r then
		return out
	end
	for _, p in r.players do
		local player = playerOfKey(p.k)
		if player and player.Character then
			table.insert(out, { player = player, key = p.k, rating = p.r, t = p.t, name = p.n, class = p.c })
		end
	end
	return out
end

local function hostEnd(reasonKey: string)
	if hostEndsAt ~= nil then
		return
	end
	hostEndsAt = Workspace:GetServerTimeNow() + CFG.returnDelay
	for _, player in Players:GetPlayers() do
		toast(player, "tourney.ending", { s = CFG.returnDelay }, "info")
	end
	publishAll()
	task.delay(CFG.returnDelay, function()
		homeAll(reasonKey)
		-- C1: the ReservedServers entry goes with the tournament
		if game.PrivateServerId ~= "" then
			ServerMode.unregister(Store.backend("global"), game.PrivateServerId)
		end
	end)
end

local function startHost()
	ServerMode.claim("tournament", "TourneyService")
	local ref = ServerMode.tourney()
	hostRef = ref
	TravelService.AddGuard(function(_player: Player): string?
		return "arena.net.error.notHere"
	end)
	CharacterService.SetSpawnOverride(function(_player: Player): (CFrame?, string?)
		return lobbyCFrame(), "arena_pit"
	end)
	-- E5: only the two players of one match hit each other (ArenaService's match rule decides them); a spectator on a
	-- free field (a yellow zone) hits nobody
	PvpService.AddFightRule(function(attacker: Player, target: Player): string?
		if ArenaService.InMatch(attacker) or ArenaService.InMatch(target) then
			return nil
		end
		return "deny"
	end)
	PlayerStateService.Ready:Connect(function(player: Player)
		task.spawn(admit, player)
	end)
	game:BindToClose(function()
		for _, r in table.clone(runners) do
			r.Stop()
		end
		homeAll("arena.net.cancelled.server")
		local deadline = os.clock() + 25
		while #Players:GetPlayers() > 0 and os.clock() < deadline do
			task.wait(0.5)
		end
	end)
	task.spawn(function()
		if not ref then
			log:warn("a tournament server without a tournament: everybody goes home")
			task.wait(5)
			homeAll("arena.net.cancelled.server")
			return
		end
		local deadline = os.clock() + Config.ArenaNet.modeWait
		local record: Store.Record? = nil
		while os.clock() < deadline do
			local ok, value = Store.readServer("global", ref.id, ref.bracket)
			if ok and value then
				record = value
				break
			end
			task.wait(1)
		end
		if not record or record.state ~= "open" then
			log:warn("no open record of %s %s: everybody goes home", ref.id, ref.bracket)
			homeAll("arena.net.cancelled.server")
			return
		end
		hostRecord = record
		modes[ref.id] = "global"
		current = { id = ref.id, startAt = record.startAt, phase = "inviting", test = false }
		for _, player in Players:GetPlayers() do
			if PlayerStateService.GetPhase(player) == "select" then
				task.spawn(admit, player)
			end
		end
		-- keep the ReservedServers entry alive while the tournament runs (its TTL is shorter than a tournament)
		task.spawn(function()
			local every = math.max(30, Config.ArenaNet.registryTtl / 3)
			while hostEndsAt == nil do
				task.wait(every)
				if hostEndsAt == nil and game.PrivateServerId ~= "" then
					ServerMode.register(
						Store.backend("global"),
						game.PrivateServerId,
						"tournament",
						ServerMode.ref() or ""
					)
				end
			end
		end)
		-- the start: at 19:00 once everybody of the record is here, else Config.Tourney.startWait s after it
		local bootAt = Clock.now()
		while true do
			task.wait(1)
			local now = Clock.now()
			local present = hostPresent()
			local all = #present >= #record.players
			if now >= record.startAt and (all or now >= record.startAt + CFG.startWait) then
				break
			end
			if now - bootAt > CFG.emptyClose and #present == 0 then
				log:warn("tournament %s %s: nobody arrived", ref.id, ref.bracket)
				hostEnd("tourney.cancelledFew")
				return
			end
		end
		current = { id = ref.id, startAt = record.startAt, phase = "running", test = false }
		local venues: { string } = {}
		for i = 1, RULES.fields do
			table.insert(venues, `pit_{i}`)
		end
		local present = hostPresent()
		local startedAt = os.clock()
		local handle = startRunner(
			ref.id,
			ref.bracket,
			present,
			pool(venues, function(): boolean
				return true
			end),
			false,
			false,
			record.group
		)
		hostRunner = handle
		publishAll()
		while not handle.Done() do
			task.wait(1)
			if os.clock() - startedAt > CFG.maxMinutes * 60 then
				-- 2026-12-15 turniej_wdr: the open matches go to the higher seed (a champion and the rewards)
				log:error("tournament %s %s: the safety stop finished the bracket by seeding", ref.id, ref.bracket)
				handle.Finish()
				break
			end
			local anyone = false
			for _, p in record.players do
				if playerOfKey(p.k) then
					anyone = true
				end
			end
			if not anyone then
				handle.Stop()
				break
			end
		end
		hostEnd("tourney.ended")
	end)
end

-- Public API --------------------------------------------------------------------------------------------------------

-- Whether the Elixir of Wholeness is off for `player`: a tournament server as a whole, or a player of a bracket
-- fought on this server and still in it.
function TourneyService.InTourney(player: Player): boolean
	if ServerMode.get() == "tournament" then
		return true
	end
	for _, r in runners do
		if r.InTourney(player) then
			return true
		end
	end
	return false
end

-- The champions of the Hall of Fame (cached, Config.Tourney.hallRefresh).
function TourneyService.Hall(): Hall.Champions
	return Hall.read(Clock.now())
end

local function info(player: Player): (boolean, any)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local c = cur()
	local mode: Mode? = modes[c.id]
	local bracket = Tourney.bracketOf(char.level)
	local count: number? = nil
	local threshold: number? = nil
	local here: number? = nil
	local signed = stateOf(char).signed
	if signed and signed.id == c.id then
		bracket = signed.bracket -- the bracket of the signup (the level may have moved on)
	end
	if bracket and ServerMode.isWorld() and c.phase ~= "idle" then
		local m: Mode? = mode
		if m == nil and c.test then
			m = "local"
		end
		if m then
			count, threshold, here = Store.count(m, c.id, bracket, Clock.now())
			if count then
				hudCounts[bracket] = { id = c.id, n = count }
			end
		end
	end
	local champions = Hall.recent(TourneyService.Hall())
	return true,
		{
			mode = mode,
			phase = c.phase,
			startAt = c.startAt,
			id = c.id,
			bracket = bracket,
			count = count,
			cap = RULES.cap,
			overflowRating = threshold,
			confirmed = here,
			rating = rating1v1(player),
			hall = champions,
		}
end

-- Admin (H) --------------------------------------------------------------------------------------------------------

export type AdminInfo = {
	id: string,
	mode: string,
	phase: string,
	left: number,
	counts: string,
	lock: string,
	servers: string,
	server: string,
	test: boolean,
}

function TourneyService.AdminInfo(): AdminInfo
	local now = Clock.now()
	local c = currentNow(now)
	local mode: Mode? = modes[c.id]
	local counts: { string } = {}
	local servers: { string } = {}
	for _, b in Arena.BRACKETS do
		local n: number? = nil
		if mode then
			n = Store.count(mode, c.id, b.id, now)
		end
		table.insert(counts, `{b.id}: {if n then tostring(n) else "?"}`)
		local r = records[`{c.id}_{b.id}`]
		if r then
			table.insert(servers, `{b.id}: {r.state} ({r.n})`)
		end
	end
	local left = 0
	if test then
		left = math.max(0, if c.phase == "signup" then (test :: Test).closesAt - now else c.startAt - now)
	else
		left = math.max(0, Tourney.phaseEnds(c.phase, c.startAt) - now)
	end
	return {
		id = c.id,
		mode = mode or "-",
		phase = c.phase,
		left = left,
		counts = table.concat(counts, ", "),
		lock = if mode == "global" then Store.lockHolder(mode, c.id) or "-" else "-",
		servers = if #servers > 0 then table.concat(servers, ", ") else "-",
		server = ServerMode.get(),
		test = c.test,
	}
end

local ADMIN_GAP = 3 * 3600

-- Whether an admin test or forced tournament may start now: nothing but the week's signups of the scheduled one
-- (or nothing at all), at least ADMIN_GAP s before its confirmation; no forced one running.
local function quietWeek(now: number): boolean
	local c = currentNow(now)
	if c.test or (forced and now < Tourney.times((forced :: any).startAt).ends) then
		return false
	end
	if c.phase == "idle" then
		return true
	end
	return c.phase == "signup" and Tourney.times(c.startAt).close - now >= ADMIN_GAP
end

-- A local test tournament on this server: signups open for `seconds`, then the invitations and the bracket here.
function TourneyService.AdminOpen(seconds: number): (boolean, string?)
	if not ServerMode.isWorld() then
		return false, "tourney.error.notWorld"
	end
	if test ~= nil or next(runners) ~= nil then
		return false, "admin.tourney.busy"
	end
	local now = Clock.now()
	-- H: the test never touches the real tournament (its messages, rechecks and announcements): only in the week's
	-- signups (2026-12-15 turniej_wdr: they run all week) at least ADMIN_GAP s before the confirmation
	if not quietWeek(now) then
		return false, "admin.tourney.real"
	end
	local id = `test_{os.time()}`
	test = { id = id, phase = "signup", closesAt = now + seconds, startAt = now + seconds + RULES.window.invite }
	modes[id] = "local"
	step()
	return true, id
end

-- S131: a real tournament on every server, `minutes` from now (signups open at once, the usual close, organizer and
-- start offsets). Refused next to a scheduled or another forced tournament and during a test one. Returns its id.
function TourneyService.AdminForce(minutes: number): (boolean, string?)
	if not ServerMode.isWorld() then
		return false, "tourney.error.notWorld"
	end
	if not Tourney.forceMinutesOk(minutes) then
		return false, "admin.tourney.forceMinutes"
	end
	if test ~= nil or next(runners) ~= nil then
		return false, "admin.tourney.busy"
	end
	local now = Clock.now()
	local startAt = Tourney.forceStart(now, minutes)
	local ends = Tourney.times(startAt).ends
	-- the forced one ends before the scheduled confirmation (2026-12-15 turniej_wdr: the week's signups go on; a
	-- character signed for Saturday that signs up for the forced one signs up for Saturday again after it)
	local nextStart = Tourney.startAt(now)
	if not quietWeek(now) or (nextStart > 0 and Tourney.times(nextStart).close < ends) then
		return false, "admin.tourney.real"
	end
	local id = Tourney.forcedId(startAt)
	Bus.publish({ op = "force", id = id, b = "", t = startAt }, true)
	return true, id
end

-- S131 (/sched): the forced tournament known here until its end.
function TourneyService.Forced(): { id: string, startAt: number }?
	local f = forced
	return if f and Clock.now() < Tourney.times(f.startAt).ends then f else nil
end

local function needTest(): Test?
	return test
end

function TourneyService.AdminClose(): (boolean, number)
	local t = needTest()
	if not t or t.phase ~= "signup" then
		return false, 0
	end
	t.closesAt = Clock.now()
	t.phase = "inviting"
	t.startAt = Clock.now() + RULES.window.invite
	local c = currentNow(Clock.now())
	current = c
	local n = inviteLocal(c)
	return true, n
end

function TourneyService.AdminStart(): (boolean, number)
	local t = needTest()
	if not t or t.phase == "running" then
		return false, 0
	end
	if t.phase == "signup" then
		TourneyService.AdminClose()
	end
	t.phase = "running"
	t.startAt = Clock.now()
	local c = currentNow(Clock.now())
	current = c
	-- the invited who did not answer yet count as accepted (a test with the admin's own accounts)
	local list = accepted[c.id] or {}
	for player, inv in table.clone(invites) do
		local key = keyOf(player)
		if inv.id == c.id and key then
			list[key] = true
			invites[player] = nil
		end
	end
	accepted[c.id] = list
	local n = startLocal(c)
	publishAll()
	return true, n
end

function TourneyService.AdminCancel(): boolean
	local t = needTest()
	if not t then
		return false
	end
	for _, r in table.clone(runners) do
		r.Stop()
	end
	runners = {}
	for _, player in Players:GetPlayers() do
		local char = character(player)
		local signed = if char then stateOf(char).signed else nil
		if signed and signed.id == t.id then
			setSigned(player, nil)
		end
		invites[player] = nil
	end
	accepted[t.id] = nil
	test = nil
	releaseSand()
	step()
	publishAll()
	return true
end

-- Ends `target`'s match of a test tournament with its win.
function TourneyService.AdminWin(target: Player): (boolean, string?)
	if test == nil then
		return false, "admin.tourney.noTest"
	end
	for _, r in runners do
		if r.AdminWin(target) then
			return true, nil
		end
	end
	return false, "admin.tourney.noMatch"
end

function TourneyService.HasTest(): boolean
	return test ~= nil
end

-- Lifecycle ---------------------------------------------------------------------------------------------------------

function TourneyService.Init(registry)
	Registry = registry
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	DataService = registry.Get("DataService")
	AnnounceService = registry.Get("AnnounceService")
	ArenaService = registry.Get("ArenaService")
	MailService = registry.Get("MailService")
	TravelService = registry.Get("TravelService")
	WorldService = registry.Get("WorldService")
	PvpService = registry.Get("PvpService")
	Hall.init(DataService.HasDataStoreAccess)
	StatueLooks.init(DataService.HasDataStoreAccess) -- 2026-12-15 plac_czempionow
end

function TourneyService.Start()
	-- S122 Logic/UseBlocks: no Elixir of Wholeness in a bracket or on a tournament server
	UseGuards.register("tourney", function(player)
		return TourneyService.InTourney(player)
	end, "TourneyService")
	-- a player of a local bracket stays out of the ranked queue (its match would wait for the sand the tournament holds)
	ArenaService.AddQueueGuard(function(player: Player): string?
		for _, r in runners do
			if r.InTourney(player) then
				return "tourney.error.inBracket"
			end
		end
		return nil
	end)

	Net.Handle("TourneySignup", function(player: Player, sign: boolean): (boolean, string?)
		if busy[player] then
			return false, "error.busy"
		end
		local t = os.clock()
		if t - (lastCall[player] or -math.huge) < CFG.signupCooldown then
			return false, "error.busy"
		end
		lastCall[player] = t
		busy[player] = true
		local ok, result, err = pcall(signup, player, sign)
		busy[player] = nil
		if not ok then
			log:error("tournament signup failed for %s: %s", player.Name, tostring(result))
			return false, "tourney.error.service"
		end
		return result, err
	end)
	Net.Handle("TourneyRespond", function(player: Player, accept: boolean): (boolean, string?)
		if busy[player] then
			return false, "error.busy"
		end
		busy[player] = true
		local ok, result, err = pcall(respond, player, accept)
		busy[player] = nil
		if not ok then
			log:error("tournament answer failed for %s: %s", player.Name, tostring(result))
			return false, "error.internal"
		end
		return result, err
	end)
	Net.Handle("TourneyLeave", function(player: Player): (boolean, string?)
		local key = keyOf(player)
		local r = if key then runnerOf(key) else nil
		if r then
			r.Withdraw(player)
		end
		if ServerMode.get() == "tournament" then
			homeOf(player, "tourney.left")
			return true, nil
		end
		return r ~= nil, if r then nil else "tourney.error.notSigned"
	end)
	-- 2026-12-15 turniej_wdr: "I'm here", "Watch" and the whole Hall of Fame (audit P4, P5, P6)
	Net.Handle("TourneyHere", function(player: Player): (boolean, string?)
		if busy[player] then
			return false, "error.busy"
		end
		busy[player] = true
		local ok, result, err = pcall(confirm, player)
		busy[player] = nil
		if not ok then
			log:error("tournament confirmation failed for %s: %s", player.Name, tostring(result))
			return false, "tourney.error.service"
		end
		return result, err
	end)
	Net.Handle("TourneyWatch", function(player: Player, bracket: string): (boolean, string?)
		if busy[player] then
			return false, "error.busy"
		end
		busy[player] = true
		local ok, result, err = pcall(watch, player, bracket)
		busy[player] = nil
		if not ok then
			log:error("tournament watch failed for %s: %s", player.Name, tostring(result))
			return false, "error.internal"
		end
		return result, err
	end)
	Net.Handle("TourneyHall", function(_player: Player): (boolean, any)
		local ok, champions = pcall(TourneyService.Hall)
		if not ok then
			return false, "error.internal"
		end
		return true, champions
	end)
	Net.Handle("TourneyInfo", function(player: Player): (boolean, any)
		local ok, result, data = pcall(info, player)
		if not ok then
			log:warn("tournament info failed for %s: %s", player.Name, tostring(result))
			return false, "error.internal"
		end
		return result, data
	end)

	CharacterService.CharacterEntered:Connect(function(player: Player, char: Types.CharacterData)
		lastSent[player] = nil
		local state = stateOf(char)
		if ServerMode.isWorld() and state.signed and Tourney.isStale(state.signed, Clock.now(), forced) then
			local signed = state.signed :: { id: string, bracket: string }
			local t = test
			if not (t and signed.id == t.id) then
				setSigned(player, nil)
			end
		end
		local key = keyOf(player)
		if key then
			charIds[key] = char.id
		end
		-- D7: signed on another server; the record of its bracket may be known here already
		local c = cur()
		local signed = stateOf(char).signed :: Signed?
		if signed and signed.id == c.id and c.phase == "inviting" then
			local record = records[`{c.id}_{signed.bracket}`]
			if record then
				task.spawn(applyRecord, c.id, signed.bracket, record)
			end
		end
		-- 2026-12-15 turniej_wdr: a signed player who comes in during the confirmation hears it
		if signed and signed.id == c.id and c.phase == "confirm" and not signed.here and ServerMode.isWorld() then
			task.delay(8, function()
				local now = currentNow(Clock.now())
				local again = if character(player) == char then stateOf(char).signed :: Signed? else nil
				if again and not again.here and now.phase == "confirm" then
					toast(player, "tourney.confirmNow", { to = plTime(Tourney.times(now.startAt).organize) }, "warning")
				end
			end)
		end
		publish(player)
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		invites[player] = nil
		lastSent[player] = nil
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "tourney" }, nil)
		end
	end)
	PlayerStateService.Ready:Connect(function(player: Player)
		lastSent[player] = nil
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		invites[player] = nil
		busy[player] = nil
		lastCall[player] = nil
		lastSent[player] = nil
		joinData[player] = nil
		watchers[player] = nil
	end)

	if ServerMode.get() == "tournament" then
		startHost()
		return
	end
	if not ServerMode.isWorld() then
		return -- an arena server: nothing of the tournament here (the window says "world servers only")
	end

	task.spawn(function()
		-- the bus only when the stores answer (Studio and a failed probe: messages stay here)
		local online = Store.probe()
		Bus.start(onMessage, online)
	end)
	-- the Hall of Fame board and statues in the city
	task.spawn(function()
		while true do
			local ok, champions = pcall(Hall.read, Clock.now(), true)
			if ok then
				refreshBoards(champions)
			end
			task.wait(CFG.hallRefresh)
		end
	end)
	CollectionService:GetInstanceAddedSignal("TourneyFameBoard"):Connect(function(part)
		if hallJson then
			part:SetAttribute("Hall", hallJson)
		end
	end)

	lastStep = 0
	task.spawn(function()
		while true do
			local ok, err = pcall(function()
				step()
			end)
			if not ok then
				log:error("step failed: %s", tostring(err))
			end
			task.wait(1)
		end
	end)
end

return TourneyService
