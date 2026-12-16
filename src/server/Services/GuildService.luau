--!strict
-- Guilds across servers (DESIGN §19). The record lives in the Guilds DataStore (Guild/Store) and every
-- change is one UpdateAsync with the rules of Logic/Guild inside the callback; the server that made the
-- change updates its cache at once and tells the others through MessagingService (Guild/Bus), which then
-- re-read the record. Servers cache only guilds with members online on them.
--
-- Members see the state branch `guild` (record + member list with online/server), get the skill bonuses
-- through the "guild" modifier source (EXP, gold, drop, potion healing), the guild tag above their head
-- (model attribute GuildTag), a guild TextChannel whose lines are relayed to the other servers, and
-- system lines (joined, promoted, upgraded) in it. Characters keep `guildId`; when entering the world the
-- membership is checked against the record (kicked or disbanded while offline -> cleared).
--
-- S159g: guild EXP and weekly goals (Logic/GuildProgress): monster kills (CombatService.MonsterKilled) and QuestEvents of
-- members become activities; the guild EXP of a character is capped per UTC day (character.guildWork); each server
-- collects them per guild and writes them every Rules.flushSeconds (+ jitter) in one quiet UpdateAsync (no change
-- notice unless a level, a goal or the rally came of it). The bank (Logic/GuildBank): gold out of the treasury and the
-- item vault with rank rights and daily limits, the guild log, rank rights edited by the leader, the banner.

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local TextChatService = game:GetService("TextChatService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local Board = require(script.Parent.Parent.Guild.Board)
local Bus = require(script.Parent.Parent.Guild.Bus)
local Runtime = require(script.Parent.Parent.Guild.Runtime)
local Ignores = require(script.Parent.Parent.Social.Ignores) -- S133
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Config = require(Shared.Config)
local Binding = require(Shared.Logic.Binding)
local Guild = require(Shared.Logic.Guild)
local GuildBank = require(Shared.Logic.GuildBank)
local GuildProgress = require(Shared.Logic.GuildProgress)
local GuildProgressData = require(Shared.Data.GuildProgress)
local GuildSkills = require(Shared.Data.GuildSkills)
local Time = require(Shared.Logic.Time)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local Social = require(Shared.Logic.Social)
local Store = require(script.Parent.Parent.Guild.Store)
local Types = require(Shared.Types)

local log = Log.new("GuildService")

type GuildData = Guild.GuildData

local GuildService = {
	Name = "GuildService",
	Deps = {
		"DataService",
		"PlayerStateService",
		"CharacterService",
		"StatService",
		"LevelService",
		"NpcService",
		"InventoryService",
		"NameService",
	},
}

local Rules = GuildSkills.Rules

local Registry: any
local LeaderboardService: any
local DataService: any
local PlayerStateService: any
local CharacterService: any
local StatService: any
local LevelService: any
local NpcService: any
local InventoryService: any
local NameService: any

local cache = Runtime.cache
local guildOf = Runtime.guildOf
local character = Runtime.character
local memberKey = Runtime.memberKey
local setGuildId = Runtime.setGuildId
local attach = Runtime.attach
local detach = Runtime.detach
local notify = Runtime.notify

-- S125: the guild board, lazily (LeaderboardService takes this service lazily too; S60 pattern, never in Init).
local function leaderboard(): any
	if LeaderboardService == nil and Registry then
		local ok, service = pcall(Registry.Get, "LeaderboardService")
		LeaderboardService = if ok then service else false
	end
	return LeaderboardService or nil
end

-- S125: the guild board entry follows every record this server wrote (never Runtime.setData: the messages of other
-- servers would write the same entry from every server).
local function submitGuild(data: GuildData?)
	local lb = leaderboard()
	if lb and data then
		local ok, err = pcall(lb.SubmitGuild, data)
		if not ok then
			log:warn("guild board entry of %s failed: %s", data.id, tostring(err))
		end
	end
end

-- 2026-12-15 (audyt-spolecznosc members P1): the guild board for players without a guild (Guild/Board). Every record
-- this server wrote and, at most every Config.GuildRecruit.boardEvery, the guilds cached here.
local RECRUIT = Config.GuildRecruit
local boardAt: { [string]: number } = {}

local function boardSync(data: GuildData)
	boardAt[data.id] = os.clock()
	local count = Guild.memberCount(data)
	local recruit = Guild.recruit(data)
	if data.disbanded or count == 0 or recruit.mode == "closed" then
		task.spawn(Board.remove, data.id)
		return
	end
	local entry = cache[data.id]
	local online: number? = nil
	if entry then
		local n = 0
		for _ in entry.presence do
			n += 1
		end
		online = n
	end
	local emblem, colour = Guild.banner(data)
	task.spawn(Board.write, {
		id = data.id,
		n = data.name,
		g = data.tag,
		e = emblem,
		c = colour,
		lv = Guild.level(data),
		m = count,
		x = Guild.memberLimit(data.skills),
		on = online,
		r = recruit.mode :: string,
		ml = recruit.minLevel,
		ad = recruit.ad,
	})
end

-- One UpdateAsync with a Logic/Guild mutation (Runtime.mutate), then the guild board entry (S125).
local function mutate(guildId: string, fn: (guild: GuildData?) -> (boolean, string?)): (boolean, string?, GuildData?)
	local ok, err, data = Runtime.mutate(guildId, fn)
	if ok and data then
		submitGuild(data)
		boardSync(data)
	end
	return ok, err, data
end

-- Invitations (2026-12-15, audyt-spolecznosc members P2 and window P3): from this server or another (Bus global
-- topic), kept Config.GuildRecruit.inviteKeep per guild so the no-guild screen can still accept them after the popup
-- (Rules.inviteSeconds) is gone. The runtime branch `guildInvites` lists them for the client.
type Invite = {
	guildId: string,
	name: string,
	tag: string,
	from: string,
	fromUser: number,
	popupUntil: number, -- os.clock
	keepUntil: number, -- os.clock
}
local invites: { [Player]: { [string]: Invite } } = {}
local sentFar: { [Player]: { number } } = {} -- os.clock of invitations by name to other servers (per minute limit)
local busy: { [Player]: boolean } = {}

-- Helpers -----------------------------------------------------------------------------------------

local function memberInfo(player: Player, char: Types.CharacterData): Guild.Member
	return {
		userId = player.UserId,
		charId = char.id,
		name = char.name,
		class = char.class,
		level = char.level,
		rank = "member",
		joinedAt = os.time(),
		contributed = 0,
	}
end

local function nameOf(player: Player): string
	local char = character(player)
	return if char then char.name else player.DisplayName
end

-- One request at a time per player (the store calls yield).
local function withLock(player: Player, fn: () -> (boolean, string?)): (boolean, string?)
	if busy[player] then
		return false, "error.busy"
	end
	busy[player] = true
	local ok, result, err = pcall(fn)
	busy[player] = nil
	if not ok then
		log:error("request failed for %s: %s", player.Name, tostring(result))
		return false, "error.internal"
	end
	return result, err
end

-- Roblox text filter for names, tags and the message of the day. Yields. Returns the filtered text or nil.
local function filter(player: Player, text: string): string?
	local ok, result = pcall(function()
		local filtered = TextService:FilterStringAsync(text, player.UserId, Enum.TextFilterContext.PublicChat)
		return filtered:GetNonChatStringForBroadcastAsync()
	end)
	if not ok then
		log:warn("text filter failed: %s", tostring(result))
		return nil
	end
	return result
end

function GuildService.SameGuild(a: Player, b: Player): boolean
	local id = guildOf[a]
	return id ~= nil and guildOf[b] == id
end

-- Whether the guild of `player` protects its members from each other (default on).
function GuildService.Protection(player: Player): boolean
	local entry = guildOf[player] and cache[guildOf[player]]
	return not entry or entry.data.settings.guildPvpProtection ~= false
end

function GuildService.Data(player: Player): GuildData?
	local entry = guildOf[player] and cache[guildOf[player]]
	return if entry then entry.data else nil
end

-- Admin: runs a raw change on the player's guild record (no permission checks). Yields.
function GuildService.AdminMutate(player: Player, fn: (guild: GuildData) -> ()): boolean
	local guildId = guildOf[player]
	if not guildId then
		return false
	end
	return (
		mutate(guildId, function(guild: GuildData?)
			if not guild or guild.disbanded then
				return false, "guild.error.gone"
			end
			fn(guild)
			guild.version += 1
			return true, nil
		end)
	)
end

-- Operations --------------------------------------------------------------------------------------

local function myGuild(player: Player): (string?, string?)
	local guildId, key = guildOf[player], memberKey(player)
	if not guildId or not key or not cache[guildId] then
		return nil, nil
	end
	return guildId, key
end

local publishInvites: (player: Player) -> ()
local clearAsks: (player: Player, char: Types.CharacterData, keep: string?) -> ()

local function create(player: Player, name: string, tag: string, emblem: string?, colour: string?): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	if char.guildId then
		return false, "guild.error.inGuild"
	end
	if not NpcService.NearService(player, "guild") then
		return false, "npc.error.tooFar"
	end
	tag = string.upper(tag)
	local ok, err = Guild.validateName(name)
	if not ok then
		return false, err
	end
	ok, err = Guild.validateTag(tag)
	if not ok then
		return false, err
	end
	-- 2026-12-15 (audyt-spolecznosc members P7): the banner is picked in the form (level-1 emblems and colours)
	local banner = if emblem and colour then { e = emblem, c = colour } else nil
	if banner and not Guild.bannerOpen(banner.e, banner.c, 1) then
		return false, "error.badRequest"
	end
	if char.level < Rules.createLevel then
		return false, "guild.error.level"
	end
	if char.gold < Rules.createCost then
		return false, "shop.error.gold"
	end
	if filter(player, name) ~= name or filter(player, tag) ~= tag then
		return false, "guild.error.filtered"
	end
	local id = string.gsub(HttpService:GenerateGUID(false), "-", "")
	local nameKey, tagKey = Guild.nameKey(name), Guild.tagKey(tag)
	ok, err = Store.reserveNames(nameKey, tagKey, id)
	if not ok then
		return false, err
	end
	-- The checks above yielded: re-check before taking the gold.
	char = character(player)
	if not char or char.guildId or char.gold < Rules.createCost then
		Store.releaseNames(nameKey, tagKey, id)
		return false, "shop.error.gold"
	end
	PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return gold - Rules.createCost
	end)
	local record = Guild.create({
		id = id,
		name = name,
		tag = tag,
		founder = memberInfo(player, char),
		now = os.time(),
		banner = banner,
	})
	local written, data, writeErr = Store.update(id, function(current: any?)
		if current ~= nil then
			return nil, "guild.error.store"
		end
		return record, nil
	end)
	if not written or not data then
		PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
			return gold + Rules.createCost
		end)
		Store.releaseNames(nameKey, tagKey, id)
		return false, writeErr or "guild.error.store"
	end
	setGuildId(player, id)
	DataService.Save(player)
	attach(player, data)
	submitGuild(data)
	boardSync(data)
	invites[player] = nil
	publishInvites(player)
	task.spawn(clearAsks, player, char, id)
	notify(id, "guild.sys.founded", { name = char.name, guild = name })
	log:info("%s founded guild '%s' [%s] (%s)", player.Name, name, tag, id)
	return true, nil
end

local addInvite: (target: Player, inv: Invite) -> ()

local function findByName(name: string): Player?
	local wanted = string.lower(name)
	for _, player in Players:GetPlayers() do
		local char = character(player)
		if (char and string.lower(char.name) == wanted) or string.lower(player.Name) == wanted then
			return player
		end
	end
	return nil
end

local function invite(player: Player, target: Player?): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	local entry = cache[guildId]
	local rank = entry.data.members[key] and entry.data.members[key].rank
	if not Guild.can(rank, "invite", entry.data) then
		return false, "guild.error.permission"
	end
	if not target or target == player or PlayerStateService.GetPhase(target) ~= "playing" then
		return false, "guild.error.notFound"
	end
	local ignored = Ignores.check(player, target) -- S133
	if ignored then
		return false, ignored
	end
	local targetChar = character(target)
	if not targetChar or targetChar.guildId then
		return false, "guild.error.targetInGuild"
	end
	if Guild.memberCount(entry.data) >= Guild.memberLimit(entry.data.skills) then
		return false, "guild.error.full"
	end
	local pending = invites[target] and invites[target][guildId]
	if pending and pending.popupUntil > os.clock() then
		return false, "party.error.pending"
	end
	addInvite(target, {
		guildId = guildId,
		name = entry.data.name,
		tag = entry.data.tag,
		from = nameOf(player),
		fromUser = player.UserId,
		popupUntil = 0,
		keepUntil = 0,
	})
	return true, nil
end

publishInvites = function(player: Player)
	local mine = invites[player]
	local now = os.clock()
	local list = {}
	if mine then
		for guildId, inv in mine do
			if inv.keepUntil <= now then
				mine[guildId] = nil
			else
				table.insert(list, { g = guildId, n = inv.name, tag = inv.tag, from = inv.from, at = inv.keepUntil })
			end
		end
		if next(mine) == nil then
			invites[player] = nil
		end
	end
	table.sort(list, function(a, b)
		return a.at > b.at
	end)
	if PlayerStateService.HasState(player) then
		PlayerStateService.Set(player, { "guildInvites" }, if #list > 0 then list else nil)
	end
end

-- Keeps an invitation and shows the popup (SocialController).
addInvite = function(target: Player, inv: Invite)
	local now = os.clock()
	inv.popupUntil = now + Rules.inviteSeconds
	inv.keepUntil = now + RECRUIT.inviteKeep
	local mine = invites[target] or {}
	invites[target] = mine
	mine[inv.guildId] = inv
	Net.Fire(target, "GuildInvited", inv.name, inv.tag, inv.from, Rules.inviteSeconds)
	publishInvites(target)
end

-- Takes back the requests a character still has waiting in other guilds once it is in `keep` (a membership a second
-- guild gave while it was offline is left there, the first one wins). Yields.
clearAsks = function(player: Player, char: Types.CharacterData, keep: string?)
	local asks = char.guildAsks
	if type(asks) ~= "table" or next(asks) == nil then
		return
	end
	if character(player) == char then
		PlayerStateService.Set(player, { "character", "guildAsks" }, nil)
	end
	local key = Guild.memberKey(player.UserId, char.id)
	for guildId in asks do
		if guildId ~= keep then
			mutate(guildId, function(guild)
				if guild and not guild.disbanded and guild.members[key] and guild.leaderCharId ~= key then
					return Guild.leave(guild, key)
				end
				return Guild.dropRequest(guild, key)
			end)
		end
	end
end

-- The character is a member of `data` now (invitation, open guild, accepted request): guild id, cache, chat line.
local function entered(player: Player, char: Types.CharacterData, data: GuildData, announce: boolean)
	setGuildId(player, data.id)
	DataService.Save(player)
	attach(player, data)
	if announce then
		notify(data.id, "guild.sys.joined", { name = char.name })
	end
	invites[player] = nil
	publishInvites(player)
	task.spawn(clearAsks, player, char, data.id)
end

local function respond(player: Player, accept: boolean, guildId: string?): (boolean, string?)
	local mine = invites[player]
	local pending: Invite? = nil
	if mine then
		if guildId then
			pending = mine[guildId]
		else
			for _, inv in mine do -- the popup answers the newest
				if not pending or inv.popupUntil > pending.popupUntil then
					pending = inv
				end
			end
		end
	end
	if pending and mine then
		mine[pending.guildId] = nil
	end
	publishInvites(player)
	if not pending or pending.keepUntil < os.clock() then
		return false, "party.error.expired"
	end
	if not accept then
		local from = Players:GetPlayerByUserId(pending.fromUser)
		if from then
			Net.Fire(from, "Toast", "guild.declined", { name = nameOf(player) }, "info")
		end
		return true, nil
	end
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	if char.guildId then
		return false, "guild.error.inGuild"
	end
	local info = memberInfo(player, char)
	local ok, err, data = mutate(pending.guildId, function(guild)
		return Guild.join(guild, info, os.time())
	end)
	if not ok or not data then
		return false, err
	end
	entered(player, char, data, true)
	return true, nil
end

-- 2026-12-15 (audyt-spolecznosc members P2): an invitation by name reaches a player on any server. On this server it is
-- the usual one; otherwise NameService finds the character and the global topic carries it (it only shows when that
-- character is in the world now).
local function inviteByName(player: Player, name: string): (boolean, string?)
	local target = findByName(name)
	if target then
		return invite(player, target)
	end
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	local data = cache[guildId].data
	if not Guild.can(data.members[key] and data.members[key].rank, "invite", data) then
		return false, "guild.error.permission"
	end
	if Guild.memberCount(data) >= Guild.memberLimit(data.skills) then
		return false, "guild.error.full"
	end
	local now = os.clock()
	local sent = sentFar[player] or {}
	sentFar[player] = sent
	while sent[1] and now - sent[1] > 60 do
		table.remove(sent, 1)
	end
	if #sent >= RECRUIT.invitesPerMinute then
		return false, "guild.error.inviteLimit"
	end
	local ok, userId, charId = NameService.Lookup(name)
	if not ok then
		return false, "error.internal"
	end
	if not userId or not charId then
		return false, "guild.error.notFound"
	end
	if userId == player.UserId then
		return false, "social.error.self"
	end
	if data.members[Guild.memberKey(userId, charId)] then
		return false, "guild.error.targetInGuild"
	end
	table.insert(sent, now)
	Bus.publishGlobal({
		op = "inv",
		to = userId,
		c = charId,
		g = guildId,
		n = data.name,
		tag = data.tag,
		from = nameOf(player),
		fu = player.UserId,
	})
	return true, nil
end

-- Requests and the guild board (2026-12-15, audyt-spolecznosc members P1) ------------------------------------------

local function inWorld(player: Player): boolean
	return PlayerStateService.HasState(player) and PlayerStateService.GetPhase(player) == "playing"
end

-- An accepted request: the record holds the character already, it only has to take the guild id. Yields.
local function adopt(player: Player, guildId: string): boolean
	local char = character(player)
	if not char or char.guildId then
		return false
	end
	local ok, data = Store.get(guildId)
	if not ok or not data or data.disbanded then
		return false
	end
	if character(player) ~= char or char.guildId then
		return false
	end
	if not data.members[Guild.memberKey(player.UserId, char.id)] then
		return false
	end
	entered(player, char, data, false)
	Net.Fire(player, "Toast", "guild.accepted.toast", { guild = `[{data.tag}] {data.name}` }, "success")
	return true
end

-- Entering the world without a guild: the requests answered meanwhile (accepted -> member now, gone -> dropped).
local function settleAsks(player: Player, char: Types.CharacterData)
	local asks = char.guildAsks
	if type(asks) ~= "table" or next(asks) == nil then
		return
	end
	if char.guildId then
		clearAsks(player, char, char.guildId)
		return
	end
	local key = Guild.memberKey(player.UserId, char.id)
	local now = os.time()
	local left: { [string]: number } = {}
	for guildId, at in asks do
		local ok, data = Store.get(guildId)
		if character(player) ~= char then
			return
		end
		-- selene: allow(if_same_then_else)
		if not ok then
			left[guildId] = at -- store down: ask again next time
		elseif data and not data.disbanded and data.members[key] then
			if not char.guildId and adopt(player, guildId) then
				return -- entered clears the rest
			end
		elseif
			data
			and not data.disbanded
			and data.requests
			and data.requests[key]
			and now - (tonumber(at) or 0) <= RECRUIT.requestDays * 86400
		then
			left[guildId] = at
		end
	end
	if character(player) == char and not char.guildId then
		PlayerStateService.Set(player, { "character", "guildAsks" }, if next(left) then left else nil)
	end
end

local function askCount(asks: { [string]: number }?): number
	local n = 0
	if asks then
		for _ in asks do
			n += 1
		end
	end
	return n
end

-- "Join" / "Ask" on the board: an open guild takes the character at once, otherwise a request waits for an officer.
-- `cancel` takes a request back.
local function ask(player: Player, guildId: string, cancel: boolean): (boolean, string?)
	local char = character(player)
	if not char or not inWorld(player) then
		return false, "error.wrongPhase"
	end
	local key = Guild.memberKey(player.UserId, char.id)
	local asks = char.guildAsks
	if cancel then
		if not (asks and asks[guildId]) then
			return false, "error.stale"
		end
		local left = table.clone(asks)
		left[guildId] = nil
		PlayerStateService.Set(player, { "character", "guildAsks" }, if next(left) then left else nil)
		mutate(guildId, function(guild)
			return Guild.dropRequest(guild, key)
		end)
		return true, nil
	end
	if char.guildId then
		return false, "guild.error.inGuild"
	end
	if asks and asks[guildId] then
		return false, "guild.error.asked"
	end
	if askCount(asks) >= RECRUIT.askMax then
		return false, "guild.error.askMax"
	end
	local info = memberInfo(player, char)
	local now = os.time()
	local joined = false
	local ok, err, data = mutate(guildId, function(guild)
		joined = false
		local fine, reason = Guild.canEnter(guild, char.level)
		if not fine then
			return false, reason
		end
		if Guild.recruit(guild).mode == "open" then
			joined = true
			return Guild.join(guild, info, now)
		end
		return Guild.ask(guild, {
			userId = player.UserId,
			charId = char.id,
			name = char.name,
			class = char.class,
			level = char.level,
			t = now,
		}, now)
	end)
	if not ok or not data then
		return false, err
	end
	if character(player) ~= char then
		return false, "error.wrongPhase"
	end
	if joined then
		entered(player, char, data, true)
		return true, nil
	end
	local now2 = table.clone(char.guildAsks or {})
	now2[guildId] = now
	PlayerStateService.Set(player, { "character", "guildAsks" }, now2)
	notify(guildId, "guild.sys.request", { name = char.name })
	return true, nil
end

-- An officer answers a request (the asking character may be offline or on another server).
local function answer(player: Player, targetKey: string, accept: boolean): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	local requests = cache[guildId].data.requests
	local request = if requests then requests[targetKey] else nil
	local ok, err = mutate(guildId, function(guild)
		return Guild.answer(guild, key, targetKey, accept, os.time())
	end)
	if not ok then
		return false, err
	end
	if request then
		if accept then
			notify(guildId, "guild.sys.joined", { name = request.name })
		end
		Bus.publishGlobal({
			op = if accept then "accepted" else "rejected",
			to = request.userId,
			c = request.charId,
			g = guildId,
		})
	end
	return true, nil
end

-- A message of the global topic (any server, this one too).
local function onGlobal(message: Bus.Message)
	local target = Players:GetPlayerByUserId(tonumber(message.to) or 0)
	local char = target and character(target)
	if not target or not char or char.id ~= message.c or not inWorld(target) then
		return
	end
	local guildId = message.g
	if type(guildId) ~= "string" then
		return
	end
	if message.op == "inv" then
		local social = PlayerStateService.Get(target, { "account", "social" })
		if char.guildId or Social.isIgnored(social, tonumber(message.fu) or 0) then
			return
		end
		addInvite(target, {
			guildId = guildId,
			name = tostring(message.n),
			tag = tostring(message.tag),
			from = tostring(message.from),
			fromUser = tonumber(message.fu) or 0,
			popupUntil = 0,
			keepUntil = 0,
		})
	elseif message.op == "accepted" then
		if char.guildId and char.guildId ~= guildId then
			-- joined another guild meanwhile: the first one wins, the late membership goes away
			local key = Guild.memberKey(target.UserId, char.id)
			task.spawn(mutate, guildId, function(guild: GuildData?): (boolean, string?)
				if guild and not guild.disbanded and guild.members[key] and guild.leaderCharId ~= key then
					return Guild.leave(guild, key)
				end
				return false, "unchanged"
			end)
		else
			task.spawn(adopt, target, guildId)
		end
	elseif message.op == "rejected" then
		local asks = char.guildAsks
		if asks and asks[guildId] then
			local left = table.clone(asks)
			left[guildId] = nil
			PlayerStateService.Set(target, { "character", "guildAsks" }, if next(left) then left else nil)
		end
	end
end

-- The board for the no-guild screen: (true, entries).
local function boardGet(player: Player): (boolean, any)
	if not inWorld(player) then
		return false, "error.wrongPhase"
	end
	return true, Board.read()
end

local function setRecruit(player: Player, mode: string, minLevel: number, ad: string): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	local length = utf8.len(ad)
	if not length or length > RECRUIT.adMax then
		return false, "guild.error.ad"
	end
	local filtered = if ad == "" then "" else filter(player, ad)
	if not filtered then
		return false, "error.name.filterFailed"
	end
	return mutate(guildId, function(guild)
		return Guild.setRecruit(guild, key, mode, minLevel, filtered)
	end)
end

-- 2026-12-15 (audyt-spolecznosc members P4): the leader has been away Config.GuildRecruit.claimDays; the candidate
-- (Logic/Guild.claimCandidate) takes over.
local function claim(player: Player): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	local ok, err = mutate(guildId, function(guild)
		return Guild.claim(guild, key, os.time())
	end)
	if ok then
		notify(guildId, "guild.sys.claim", { name = nameOf(player), days = RECRUIT.claimDays })
	end
	return ok, err
end

local function leave(player: Player): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	Runtime.setLeaving(player, true)
	local ok, err = mutate(guildId, function(guild)
		return Guild.leave(guild, key)
	end)
	Runtime.setLeaving(player, false)
	if not ok then
		return false, err
	end
	detach(player)
	setGuildId(player, nil)
	notify(guildId, "guild.sys.left", { name = nameOf(player) })
	return true, nil
end

local function memberName(guildId: string, key: string): string
	local entry = cache[guildId]
	local member = entry and entry.data.members[key]
	return if member then member.name else "?"
end

local function kick(player: Player, targetKey: string): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	local name = memberName(guildId, targetKey)
	local ok, err = mutate(guildId, function(guild)
		return Guild.kick(guild, key, targetKey)
	end)
	if ok then
		notify(guildId, "guild.sys.kicked", { name = name, by = nameOf(player) })
	end
	return ok, err
end

local function setRank(player: Player, targetKey: string, rank: string): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	local ok, err = mutate(guildId, function(guild)
		return Guild.setRank(guild, key, targetKey, rank)
	end)
	if ok then
		-- S159g: four ranks, one line ("@" = localized by the viewer)
		notify(guildId, "guild.sys.rank", { name = memberName(guildId, targetKey), rank = `@guild.rank.{rank}` })
	end
	return ok, err
end

local function transfer(player: Player, targetKey: string): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	local ok, err = mutate(guildId, function(guild)
		return Guild.transfer(guild, key, targetKey)
	end)
	if ok then
		notify(guildId, "guild.sys.leader", { name = memberName(guildId, targetKey) })
	end
	return ok, err
end

-- Marks the record disbanded and frees its name and tag.
local function disbandRecord(guildId: string, fn: (guild: GuildData?) -> (boolean, string?)): (boolean, string?)
	local entry = cache[guildId]
	local name, tag = if entry then entry.data.name else nil, if entry then entry.data.tag else nil
	if not name then
		local ok, data = Store.get(guildId)
		if ok and data then
			name, tag = data.name, data.tag
		end
	end
	local ok, err = mutate(guildId, fn)
	if not ok then
		return false, err
	end
	if name and tag then
		Store.releaseNames(Guild.nameKey(name), Guild.tagKey(tag), guildId)
	end
	log:info("guild %s (%s) disbanded", tostring(name), guildId)
	return true, nil
end

local function disband(player: Player, confirmName: string): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	if confirmName ~= cache[guildId].data.name then
		return false, "error.confirmMismatch"
	end
	return disbandRecord(guildId, function(guild)
		return Guild.disband(guild, key)
	end)
end

-- 2026-12-15 (audyt-spolecznosc, skarbiec P4): the patrons of the week that just ended get the cosmetic title by mail
-- (once per guild, week and member, so a write retried on another server never sends it twice).
local function grantPatrons(guildId: string, data: GuildData?, keys: { string }?)
	if not data or not keys or not Registry then
		return
	end
	local ok, mail = pcall(Registry.Get, "MailService")
	local patrons = data.patrons
	if not ok or not mail or type(patrons) ~= "table" then
		return
	end
	local untilTs = os.time() + GuildProgressData.Rules.patronDays * 86400
	for _, key in keys do
		local member = data.members[key]
		if member then
			task.spawn(mail.Send, member.userId, {
				from = "system",
				subjectKey = "mail.subject.guildPatron",
				args = { tag = data.tag },
				charId = member.charId,
				timedTitle = { id = "guild_patron", untilTs = untilTs },
				once = `patron:{guildId}:{patrons.w}:{key}`,
			})
		end
	end
	notify(guildId, "guild.sys.patrons", { names = table.concat(patrons.names, ", ") })
end

-- 2026-12-15 (skarbiec): a bank write that first starts the new bank week (Logic/GuildBank.ensureWeek), then grants
-- the patrons of the week before when this write ended it.
local function bankMutate(guildId: string, fn: (guild: GuildData) -> (boolean, string?)): (boolean, string?, GuildData?)
	local patronKeys: { string }? = nil
	local week, now = Time.weekNumber(os.time()), os.time()
	local ok, err, data = mutate(guildId, function(guild)
		patronKeys = nil
		if not guild or guild.disbanded then
			return false, "guild.error.gone"
		end
		-- before the move (which would start the week itself); a refused move writes nothing (Runtime.mutate)
		patronKeys = GuildBank.ensureWeek(guild, week, now)
		local done, reason = fn(guild)
		if not done then
			patronKeys = nil
		end
		return done, reason
	end)
	if ok then
		grantPatrons(guildId, data, patronKeys)
	end
	return ok, err, data
end

local function deposit(player: Player, amount: number): (boolean, string?)
	local guildId, key = myGuild(player)
	local char = character(player)
	if not guildId or not key or not char then
		return false, "guild.error.none"
	end
	if amount < 1 or amount > Rules.maxDeposit then
		return false, "guild.error.amount"
	end
	if char.gold < amount then
		return false, "shop.error.gold"
	end
	-- Gold leaves first (no yield between check and write); refunded if the guild write fails.
	PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return gold - amount
	end)
	local week = Time.weekNumber(os.time())
	local ok, err = bankMutate(guildId, function(guild)
		return GuildBank.deposit(guild, key, amount, os.time(), week)
	end)
	if not ok then
		PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
			return gold + amount
		end)
		return false, err
	end
	DataService.Save(player)
	notify(guildId, "guild.sys.deposit", { name = char.name, amount = amount })
	return true, nil
end

local function upgrade(player: Player, skillId: string): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	local ok, err, data = mutate(guildId, function(guild)
		return Guild.upgrade(guild, key, skillId)
	end)
	if ok and data then
		local def = GuildSkills.get(skillId)
		notify(guildId, "guild.sys.upgraded", {
			name = nameOf(player),
			skill = if def then "@" .. def.nameKey else skillId, -- "@" = localized by the viewer
			level = data.skills[skillId],
		})
	end
	return ok, err
end

-- 2026-12-10: a feast paid from the treasury (Logic/Guild.feast); every member's stats on every server.
local function feast(player: Player, feastId: string): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	local ok, err = mutate(guildId, function(guild)
		return Guild.feast(guild, key, feastId, os.time())
	end)
	if ok then
		local def = GuildSkills.feastById[feastId]
		notify(guildId, "guild.sys.feast", {
			name = nameOf(player),
			feast = if def then "@" .. def.nameKey else feastId,
			hours = if def then def.hours else 0,
		})
	end
	return ok, err
end

local function setMotd(player: Player, text: string): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	local length = utf8.len(text)
	if not length or length > Rules.motdMax then
		return false, "guild.error.motd"
	end
	local filtered = if text == "" then "" else filter(player, text)
	if not filtered then
		return false, "error.name.filterFailed"
	end
	return mutate(guildId, function(guild)
		return Guild.setMotd(guild, key, filtered)
	end)
end

local function setSetting(player: Player, name: string, value: any): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	return mutate(guildId, function(guild)
		return Guild.setSetting(guild, key, name, value)
	end)
end

local function chat(player: Player, text: string)
	local guildId = guildOf[player]
	local length = utf8.len(text)
	if not guildId or not length or length == 0 or length > Config.GuildChatMaxLength then
		return
	end
	local filtered = filter(player, text)
	if filtered and filtered ~= "" and guildOf[player] == guildId then
		-- audit czat 2026-12-15: `u` lets the members on other servers drop the line of a player they ignore
		Bus.publish(guildId, { op = "chat", n = nameOf(player), t = filtered, u = player.UserId })
	end
end

-- S159g: bank, rights, banner, goals --------------------------------------------------------------------------------

local ProgressRules = GuildProgressData.Rules

local function lazy(name: string): any
	if not Registry then
		return nil
	end
	local ok, service = pcall(Registry.Get, name)
	return if ok then service else nil
end

local function today(): number
	return Time.dayNumber(os.time())
end

-- Gives an item back to the player: into `index` when it is still free, else anywhere in the backpack, else by mail
-- (nothing is lost when the backpack filled up while the guild record was written).
local function giveItem(player: Player, item: any, index: number?)
	local char = character(player)
	if
		char
		and index
		and InventoryService.ValidTakeIndex(player, index)
		and InventoryService.Get(player, index) == nil
	then
		InventoryService.SetSlot(player, index, item)
		return
	end
	local leftover = if char then InventoryService.AddItem(player, item) else item.n
	if leftover <= 0 then
		return
	end
	local rest = table.clone(item)
	rest.n = leftover
	local mail = lazy("MailService")
	if mail then
		task.spawn(mail.Send, player.UserId, {
			from = "system",
			subjectKey = "mail.subject.returned",
			items = { rest },
			charId = if char then char.id else nil,
		})
	end
	log:warn("guild vault item %s of %s went by mail (backpack full)", tostring(item.id), player.Name)
end

local function inCombat(player: Player): boolean
	local resources = lazy("ResourceService")
	return resources ~= nil and resources.InCombat(player)
end

local function withdrawGold(player: Player, amount: number): (boolean, string?)
	local guildId, key = myGuild(player)
	local char = character(player)
	if not guildId or not key or not char then
		return false, "guild.error.none"
	end
	if inCombat(player) then
		return false, "guild.error.combat" -- 2026-12-15 (skarbiec): like taking an item
	end
	local big = false
	local ok, err = bankMutate(guildId, function(guild)
		big = GuildBank.isBig(amount, guild.treasury)
		return GuildBank.withdrawGold(guild, key, amount, os.time(), today(), Time.weekNumber(os.time()))
	end)
	if not ok then
		return false, err
	end
	local now = character(player)
	if not now or now.id ~= char.id then
		-- switched characters while the record was written: the gold goes back to the treasury
		mutate(guildId, function(guild)
			if not guild or guild.disbanded then
				return false, "guild.error.gone"
			end
			guild.treasury += amount
			guild.version += 1
			return true, nil
		end)
		return false, "error.wrongPhase"
	end
	local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return gold + amount
	end)
	Analytics.gold(player, amount, balance, "guildWithdraw")
	DataService.Save(player)
	notify(
		guildId,
		if big then "guild.sys.withdrawBig" else "guild.sys.withdraw",
		{ name = char.name, amount = amount }
	)
	return true, nil
end

local function putItem(player: Player, invIndex: number, slot: number?): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	if InventoryService.IsTradeLocked(player) then
		return false, "trade.error.locked"
	end
	if inCombat(player) then
		return false, "guild.error.combat"
	end
	local item = InventoryService.Get(player, invIndex)
	if not item then
		return false, "error.stale"
	end
	if (item :: any).locked then
		return false, "guild.error.itemLocked"
	end
	if Binding.isBound(item) then
		return false, "trade.error.bound"
	end
	local data = cache[guildId].data
	if not Guild.can(data.members[key] and data.members[key].rank, "putItem", data) then
		return false, "guild.error.permission"
	end
	-- The item leaves first (no yield between the check and the change); back if the guild write fails.
	InventoryService.SetSlot(player, invIndex, nil)
	local ok, err = bankMutate(guildId, function(guild)
		return GuildBank.putItem(guild, key, item, slot, os.time(), Time.weekNumber(os.time()))
	end)
	if not ok then
		giveItem(player, item, invIndex)
		return false, err
	end
	DataService.Save(player)
	return true, nil
end

local function takeItem(player: Player, slot: number, invIndex: number?): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	if InventoryService.IsTradeLocked(player) then
		return false, "trade.error.locked"
	end
	if inCombat(player) then
		return false, "guild.error.combat"
	end
	local vault = cache[guildId].data.vault or {}
	local wanted = vault[tostring(slot)]
	if type(wanted) ~= "table" then
		return false, "error.stale"
	end
	if not InventoryService.CanFit(player, { wanted }) then
		return false, "inventory.full"
	end
	local taken: any = nil
	local ok, err = bankMutate(guildId, function(guild)
		local done, reason, item =
			GuildBank.takeItem(guild, key, slot, wanted.uid, os.time(), today(), Time.weekNumber(os.time()))
		taken = item
		return done, reason
	end)
	if not ok or not taken then
		return false, err
	end
	giveItem(player, taken, invIndex)
	DataService.Save(player)
	return true, nil
end

local function moveVault(player: Player, from: number, to: number): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	return mutate(guildId, function(guild)
		return GuildBank.move(guild, key, from, to)
	end)
end

-- 2026-12-15 (skarbiec P2): what the treasury saves for ("skill" / "feast" + id, or "" for the automatic goal).
local function setBankGoal(player: Player, kind: string, id: string): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	return mutate(guildId, function(guild)
		return GuildBank.setGoal(guild, key, kind, id)
	end)
end

-- 2026-12-15 (skarbiec P3): the whole bank ledger and this week's moves per member (only on request: the state
-- branch carries the last lines).
local function ledger(player: Player): (boolean, string?, any?)
	local guildId = myGuild(player)
	local entry = guildId and cache[guildId]
	if not entry then
		return false, "guild.error.none", nil
	end
	local data = entry.data
	return true,
		nil,
		{
			entries = data.ledger or {},
			summary = GuildBank.summary(data, Time.weekNumber(os.time())),
		}
end

local function setPerm(player: Player, rank: string, action: string, value: any): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	return mutate(guildId, function(guild)
		return Guild.setPerm(guild, key, rank, action, value)
	end)
end

local function setLimit(player: Player, rank: string, kind: string, value: number): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	return mutate(guildId, function(guild)
		return Guild.setLimit(guild, key, rank, kind, value)
	end)
end

local function setBanner(player: Player, emblem: string, colour: string): (boolean, string?)
	local guildId, key = myGuild(player)
	if not guildId or not key then
		return false, "guild.error.none"
	end
	return mutate(guildId, function(guild)
		return Guild.setBanner(guild, key, emblem, colour)
	end)
end

-- The Dragon Shards of a weekly goal done (Logic/GuildProgress.canClaim; once per goal, week and character, and
-- audit 2026-10-21 once per goal group, week and account: account.guildShards).
local function claimGoal(player: Player, index: number): (boolean, string?)
	local guildId, key = myGuild(player)
	local char = character(player)
	if not guildId or not key or not char then
		return false, "guild.error.none"
	end
	local data = cache[guildId].data
	local week = Time.weekNumber(os.time())
	local accountShards = PlayerStateService.Get(player, { "account", "guildShards" })
	local ok, err = GuildProgress.canClaim(data, key, index, week, char.guildWork, accountShards)
	if not ok then
		return false, err
	end
	local goal = ((data.week :: any).goals :: { Guild.Goal })[index]
	PlayerStateService.Set(
		player,
		{ "character", "guildWork" },
		GuildProgress.markClaimed(char.guildWork, week, goal.id)
	)
	PlayerStateService.Set(player, { "account", "guildShards" }, GuildProgress.markShards(accountShards, week, goal.id))
	local shards = ProgressRules.claimShards
	local total = PlayerStateService.Update(player, { "account", "dragonShards" }, function(value: number?)
		return (value or 0) + shards
	end)
	Analytics.shards(player, shards, total, "guildGoal")
	DataService.Save(player)
	return true, nil
end

-- Activity -------------------------------------------------------------------------------------------------------------

-- guild id -> member key -> the guild EXP and activities of members on this server not written yet
local pending: { [string]: GuildProgress.Batch } = {}
local flushing: { [string]: boolean } = {}

local function record(player: Player, kind: string, data: { [string]: any }?)
	local guildId = guildOf[player]
	local key = memberKey(player)
	local char = character(player)
	if not guildId or not key or not char then
		return
	end
	local act, n = GuildProgress.activity(kind, data, char.level)
	if not act or n <= 0 then
		return
	end
	local granted, work = GuildProgress.earn(char.guildWork, today(), GuildProgress.points(act, n))
	if granted > 0 then
		PlayerStateService.Set(player, { "character", "guildWork" }, work)
	end
	local batch = pending[guildId] or {}
	pending[guildId] = batch
	local part = batch[key] or { exp = 0, acts = {} }
	batch[key] = part
	part.exp += granted
	part.acts[act] = (part.acts[act] or 0) + n
end

local function announce(guildId: string, notes: GuildProgress.Notes)
	for _, level in notes.levels do
		notify(guildId, "guild.sys.levelUp", { level = level })
	end
	for _, id in notes.goals do
		local def = GuildProgressData.goalById[id]
		notify(guildId, "guild.sys.goalDone", { goal = if def then "@" .. def.nameKey else id })
	end
	if notes.rally then
		notify(guildId, "guild.sys.rally", nil)
	end
end

-- Writes the pending activity of one guild (yields). A failed write keeps it for the next round.
local function flush(guildId: string)
	local batch = pending[guildId]
	if not batch or flushing[guildId] then
		return
	end
	pending[guildId] = nil
	flushing[guildId] = true
	local notes: GuildProgress.Notes? = nil
	local patronKeys: { string }? = nil
	local week, now = Time.weekNumber(os.time()), os.time()
	local ok, err, data = Runtime.mutate(guildId, function(guild: GuildData?)
		if not guild or guild.disbanded then
			return false, "guild.error.gone"
		end
		notes = GuildProgress.apply(guild, batch, week, now)
		patronKeys = GuildBank.ensureWeek(guild, week, now) -- 2026-12-15 (skarbiec P4): the week's patrons in time
		return true, nil
	end, true)
	flushing[guildId] = nil
	if not ok then
		if err ~= "guild.error.gone" then
			local again = pending[guildId] or {}
			GuildProgress.merge(again, batch)
			pending[guildId] = again
		end
		return
	end
	local n = notes :: GuildProgress.Notes?
	if patronKeys then
		Bus.publish(guildId, { op = "changed", v = if data then data.version else 0 })
		grantPatrons(guildId, data, patronKeys)
	end
	if n and (#n.levels > 0 or #n.goals > 0 or n.rally) then
		-- something members should see on every server now: the usual change notice, chat lines, board entry
		Bus.publish(guildId, { op = "changed", v = if data then data.version else 0 })
		announce(guildId, n)
		submitGuild(data)
	end
end

local function flushAll()
	for guildId in table.clone(pending) do
		task.spawn(flush, guildId)
	end
end

-- Admin (S159g): writes the pending guild EXP of every guild now.
function GuildService.AdminFlush()
	flushAll()
end

-- Admin: disbands the player's guild without confirmation. Yields.
function GuildService.AdminDisband(player: Player): boolean
	local guildId = guildOf[player]
	if not guildId then
		return false
	end
	return (
		disbandRecord(guildId, function(guild: GuildData?)
			local key = guild and guild.leaderCharId
			return Guild.disband(guild, key or "", true)
		end)
	)
end

-- Lifecycle ---------------------------------------------------------------------------------------

-- Entering the world: verify the membership against the record and attach.
local function onEntered(player: Player, char: Types.CharacterData)
	local guildId = char.guildId
	if not guildId then
		settleAsks(player, char) -- 2026-12-15 (audyt-spolecznosc members P1)
		return
	end
	local entry = cache[guildId]
	local data: GuildData? = if entry then entry.data else nil
	if not data then
		local ok, stored = Store.get(guildId)
		if not ok then
			return -- store down: keep guildId, try again next time
		end
		data = stored
	end
	if character(player) ~= char then
		return -- switched characters while loading
	end
	local key = Guild.memberKey(player.UserId, char.id)
	if not data or data.disbanded or not data.members[key] then
		setGuildId(player, nil)
		Net.Fire(
			player,
			"Toast",
			if data and data.disbanded then "guild.disbandedToast" else "guild.removedToast",
			nil,
			"warning"
		)
		return
	end
	attach(player, data)
	local member = data.members[key]
	-- 2026-12-15 (audyt-spolecznosc P5): lastSeen for the feast cost (Guild.activeCount) in the same write
	if member.name ~= char.name or member.level ~= char.level or member.class ~= char.class then
		mutate(guildId, function(guild)
			local touched = Guild.touchMember(guild, key, char.name, char.class, char.level)
			local seen = Guild.seen(guild, key, os.time())
			return touched or seen, if touched or seen then nil else "unchanged"
		end)
	else
		Runtime.mutate(guildId, function(guild)
			return Guild.seen(guild, key, os.time())
		end, true)
	end
end

-- 2026-12-15 (audyt-spolecznosc P5): leaving the world (switch, leave) stores lastSeen; quiet like the guild EXP.
local function onLeaving(player: Player, char: Types.CharacterData)
	local guildId = char.guildId
	if not guildId then
		return
	end
	local key = Guild.memberKey(player.UserId, char.id)
	Runtime.mutate(guildId, function(guild)
		return Guild.seen(guild, key, os.time())
	end, true)
end

local function onDeleted(player: Player, char: Types.CharacterData)
	local guildId = char.guildId
	if not guildId then
		return
	end
	local key = Guild.memberKey(player.UserId, char.id)
	local emptied: GuildData? = nil
	local ok = mutate(guildId, function(guild)
		local removed, note = Guild.forceRemove(guild, key)
		emptied = nil
		if removed and note == "empty" then
			local g = guild :: GuildData
			g.disbanded = true
			emptied = g
		end
		return removed, note
	end)
	if not ok then
		return
	end
	local gone = emptied :: GuildData?
	if gone then
		Store.releaseNames(Guild.nameKey(gone.name), Guild.tagKey(gone.tag), guildId)
		log:info("guild %s disbanded (last member deleted)", guildId)
	else
		notify(guildId, "guild.sys.left", { name = char.name })
	end
end

function GuildService.Init(registry)
	Registry = registry
	DataService = registry.Get("DataService")
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	StatService = registry.Get("StatService")
	LevelService = registry.Get("LevelService")
	NpcService = registry.Get("NpcService")
	InventoryService = registry.Get("InventoryService")
	NameService = registry.Get("NameService")
	Store.init(DataService.HasDataStoreAccess)
	Runtime.init(PlayerStateService, StatService)
	Bus.init(Runtime.onMessage)
	StatService.RegisterModifierSource("guild", function(player: Player): any
		local entry = guildOf[player] and cache[guildOf[player]]
		if not entry then
			return nil
		end
		local flat = Guild.bonuses(entry.data.skills)
		return if next(flat) then { key = "source.guild", flat = flat } else nil
	end)
	-- Audit R01 P1: the feasts and the rally are sources of their own, so the character window says where each
	-- percent comes from (Logic/GuildBonus splits the HUD badge's tooltip the same way).
	StatService.RegisterModifierSource("guildFeast", function(player: Player): any
		local entry = guildOf[player] and cache[guildOf[player]]
		local flat = if entry then Guild.feastBonuses(entry.data, os.time()) else nil
		return if flat and next(flat) then { key = "source.guildFeast", flat = flat } else nil
	end)
	-- S159g: the rally of a week with every goal done
	StatService.RegisterModifierSource("guildRally", function(player: Player): any
		local entry = guildOf[player] and cache[guildOf[player]]
		local flat = if entry then GuildProgress.rallyBonus(entry.data, Time.weekNumber(os.time())) else nil
		return if flat and next(flat) then { key = "source.guildRally", flat = flat } else nil
	end)
end

local function locked(handler: (Player, ...any) -> (boolean, string?)): (Player, ...any) -> (boolean, string?)
	return function(player: Player, ...: any)
		local args = table.pack(...)
		return withLock(player, function()
			return handler(player, table.unpack(args, 1, args.n))
		end)
	end
end

function GuildService.Start()
	Net.Handle("GuildCreate", locked(create))
	Net.Handle("GuildInvite", function(player: Player, userId: number)
		return invite(player, Players:GetPlayerByUserId(userId))
	end)
	Net.Handle("GuildInviteName", locked(inviteByName))
	-- 2026-12-15 (audyt-spolecznosc members P1/P2/P4)
	Net.Handle("GuildBoardGet", boardGet)
	Net.Handle("GuildAsk", locked(ask))
	Net.Handle("GuildAnswer", locked(answer))
	Net.Handle("GuildSetRecruit", locked(setRecruit))
	Net.Handle("GuildClaim", locked(claim))
	Net.On("GuildHintSeen", function(player: Player)
		if character(player) then
			PlayerStateService.Set(player, { "character", "guildHint" }, true)
		end
	end)
	Board.init()
	task.spawn(Bus.subscribeGlobal, onGlobal)
	Net.Handle("GuildRespond", locked(respond))
	Net.Handle("GuildLeave", locked(leave))
	Net.Handle("GuildKick", locked(kick))
	Net.Handle("GuildSetRank", locked(setRank))
	Net.Handle("GuildTransfer", locked(transfer))
	Net.Handle("GuildDisband", locked(disband))
	Net.Handle("GuildDeposit", locked(deposit))
	Net.Handle("GuildUpgrade", locked(upgrade))
	Net.Handle("GuildFeast", locked(feast))
	-- 2026-12-10: a feast that ended drops from the members' stats (the modifier source reads the clock)
	task.spawn(function()
		local running: { [Player]: number } = {}
		local feastsSeen: { [string]: { [string]: boolean } } = {}
		while true do
			task.wait(15)
			local now = os.time()
			for _, player in Players:GetPlayers() do
				local entry = guildOf[player] and cache[guildOf[player]]
				local n = 0
				if entry then
					for _ in Guild.feastBonuses(entry.data, now) do
						n += 1
					end
				end
				if (running[player] or 0) ~= n then
					running[player] = n
					StatService.Invalidate(player)
				end
			end
			for player in running do
				if player.Parent == nil then
					running[player] = nil
				end
			end
			-- Audit R01 P1: a line in the guild chat when a feast ends, like the one when it starts. Every server tells
			-- only its own members (no Bus message: each server sees the end on its own clock).
			for guildId, entry in cache do
				local seen = feastsSeen[guildId] or {}
				feastsSeen[guildId] = seen
				for _, def in GuildSkills.feasts do
					if Guild.feastLeft(entry.data, def.id, now) > 0 then
						seen[def.id] = true
					elseif seen[def.id] then
						seen[def.id] = nil
						local players = {}
						for player in entry.online do
							table.insert(players, player)
						end
						Net.FireList(
							players,
							"GuildChatLine",
							nil,
							"guild.sys.feastEnd",
							{ feast = "@" .. def.nameKey }
						)
					end
				end
			end
			for guildId in feastsSeen do
				if not cache[guildId] then
					feastsSeen[guildId] = nil
				end
			end
		end
	end)
	Net.Handle("GuildSetMotd", locked(setMotd))
	Net.Handle("GuildSetting", locked(setSetting))
	Net.On("GuildChatSend", chat)
	-- S159g
	Net.Handle("GuildWithdraw", locked(withdrawGold))
	Net.Handle("GuildPutItem", locked(putItem))
	Net.Handle("GuildTakeItem", locked(takeItem))
	Net.Handle("GuildMoveVault", locked(moveVault))
	Net.Handle("GuildSetBankGoal", locked(setBankGoal)) -- 2026-12-15 (skarbiec P2)
	Net.Handle("GuildLedger", ledger) -- 2026-12-15 (skarbiec P3): read only
	Net.Handle("GuildSetPerm", locked(setPerm))
	Net.Handle("GuildSetLimit", locked(setLimit))
	Net.Handle("GuildSetBanner", locked(setBanner))
	Net.Handle("GuildClaimGoal", locked(claimGoal))

	-- S159g: guild EXP and goal progress from members' play
	QuestEvents.Fired:Connect(function(player: Player, kind: string, data: { [string]: any })
		if kind ~= "kill" then -- kills come from CombatService below (QuestEvents has no "kill" of its own)
			record(player, kind, data)
		end
	end)
	local combat = lazy("CombatService")
	if combat then
		combat.MonsterKilled:Connect(function(info: any, credit: { Player })
			for _, player in credit do
				record(player, "kill", info)
			end
		end)
	end
	task.spawn(function()
		while true do
			task.wait(ProgressRules.flushSeconds + math.random() * ProgressRules.flushJitter)
			flushAll()
		end
	end)
	game:BindToClose(function()
		flushAll()
		task.wait(2)
	end)

	-- Chat tabs (general / party / guild) in the default chat window.
	pcall(function()
		local tabs = TextChatService:FindFirstChildOfClass("ChannelTabsConfiguration")
		if tabs then
			tabs.Enabled = true
		end
	end)

	CharacterService.CharacterEntered:Connect(function(player: Player, char: Types.CharacterData)
		task.spawn(onEntered, player, char)
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player, char: Types.CharacterData)
		invites[player] = nil
		publishInvites(player)
		detach(player)
		task.spawn(onLeaving, player, char)
	end)
	CharacterService.CharacterDeleted:Connect(onDeleted)
	CharacterService.ModelSpawned:Connect(Runtime.applyTag)
	LevelService.LeveledUp:Connect(function(player: Player)
		local guildId, key = myGuild(player)
		local char = character(player)
		if guildId and key and char then
			task.spawn(mutate, guildId, function(guild)
				return Guild.touchMember(guild, key, char.name, char.class, char.level)
			end)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		local guildId = guildOf[player]
		if guildId and pending[guildId] then
			task.spawn(flush, guildId) -- the last member here may be leaving: write before the cache goes
		end
		invites[player] = nil
		sentFar[player] = nil
		detach(player)
		busy[player] = nil
		Runtime.setLeaving(player, false)
	end)

	-- Presence refresh + safety re-read (MessagingService may drop messages).
	task.spawn(function()
		local sinceReload = 0
		while true do
			task.wait(Config.GuildPresenceRefresh)
			sinceReload += Config.GuildPresenceRefresh
			local reload = sinceReload >= Config.GuildCacheRefresh
			if reload then
				sinceReload = 0
			end
			for player in table.clone(invites) do
				publishInvites(player) -- drops the invitations kept too long
			end
			for guildId in boardAt do
				if not cache[guildId] then
					boardAt[guildId] = nil
				end
			end
			for guildId, entry in table.clone(cache) do
				local mine = {}
				for _, key in entry.online do
					mine[key] = true
				end
				Bus.setPresence(guildId, mine)
				local presence = Bus.readPresence(guildId)
				if presence and cache[guildId] == entry then
					for key in mine do
						presence[key] = Bus.JobId
					end
					entry.presence = presence
				end
				if reload then
					local ok, data = Store.get(guildId)
					if ok and data then
						Runtime.setData(guildId, data)
					end
				end
				if cache[guildId] == entry then
					Runtime.publish(entry)
					-- 2026-12-15 (audyt-spolecznosc members P1): the board entry stays fresh while members play here
					if os.clock() - (boardAt[guildId] or -math.huge) >= RECRUIT.boardEvery then
						boardSync(entry.data)
					end
				end
			end
		end
	end)
end

return GuildService
