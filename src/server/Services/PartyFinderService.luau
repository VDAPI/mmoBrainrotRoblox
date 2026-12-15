--!strict
-- Party finder board (S134f, DESIGN §17, Logic/PartyFinder). A leader (or a solo player) posts "looking for a party"
-- for a boss, an Elite II, the running Invasion or world boss, or a hunting ground: the server works out the target's
-- name, level and band from the data (the client sends only the kind, the target id, a narrower band, the wanted
-- classes and two switches, never free text). "Join" puts the player into the leader's party at once through
-- PartyService.AddMember (no leader consent; the leader is told and may kick), unless the leader accepts by hand
-- (`manual`): then the leader gets a request (FinderRequest / FinderAnswer). A listing disappears when the party is
-- full, the leader left the game or the party, stopped leading, entered a dungeon, the target is gone (the event
-- ended) or it expired (the leader may renew it, or let it renew itself: `auto`).
-- Players with the board open (FinderWatch) get the runtime branch `finder` = { listings, mine?, opts?, near } at
-- most once per Config.PartyFinder.publishEvery and only when it changed.
-- Audit 2026-12-15 (owner: "akceptuję wszystko"; answers: across servers, a chat line, consent optional):
--   * every server: Finder/Global shares this server's listings and reads the others' (they show as `far` with an id
--     of this server); "Join" on one checks what it can here (canJoin, Logic/UseBlocks, the joiner's own ignores) and
--     teleports to the leader's server (Arena/Transfer.toServer, TeleportData via = "finder"); there the arrival runs
--     the same admission as a join on that server (the leader's and the members' ignores included).
--   * a new listing that matches a solo player (Logic/PartyFinder.matches) sends him FinderNotice (the chat line and
--     the "!" on the party button) at most once per Config.PartyFinder.notifyEvery, unless the setting finderChat is off.
--   * the leader gets FinderJoined (name, class, level of the new member; the client offers a kick).

local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Config = require(Shared.Config)
local FriendJoin = require(Shared.Logic.FriendJoin)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local PartyFinder = require(Shared.Logic.PartyFinder)
local Social = require(Shared.Logic.Social)
local Types = require(Shared.Types)
local UseBlocks = require(Shared.Logic.UseBlocks)
local WorldBoss = require(Shared.Logic.WorldBoss)
local Global = require(script.Parent.Parent.Finder.Global)
local Ignores = require(script.Parent.Parent.Social.Ignores)
local Transfer = require(script.Parent.Parent.Arena.Transfer)
local UseGuards = require(script.Parent.Parent.UseGuards)

local log = Log.new("PartyFinderService")

local PartyFinderService = {
	Name = "PartyFinderService",
	Deps = {
		"PlayerStateService",
		"PartyService",
		"CharacterService",
		"DungeonService",
		"WorldEventService",
		"WorldBossService",
		"ArenaService",
	},
}

type Listing = PartyFinder.Listing
type Far = { job: string, id: number, leaderId: number }
type Request = { joiner: Player, leader: Player, exp: number }

local CFG = Config.PartyFinder

local PlayerStateService: any
local PartyService: any
local CharacterService: any
local DungeonService: any
local WorldEventService: any
local WorldBossService: any

local listings: { Listing } = {}
local nextId = 0
local watchers: { [Player]: boolean } = {}
local lastSent: { [Player]: string } = {}

-- the other servers' listings (Finder/Global), with ids of this server
local remote: { Listing } = {}
local farOf: { [number]: Far } = {}
local farIds: { [string]: number } = {} -- "{job}|{leaderId}|{their id}" -> our id
local seenFar: { [string]: boolean } = {}
local firstRead = true
local written: { [number]: { sig: string, at: number } } = {} -- leaderId -> the last shared write
local globalBusy = false
local lastGlobal = 0

local notifiedAt: { [Player]: number } = {}
local requests: { [number]: Request } = {}
local nextRequest = 0
local arrived: { [Player]: boolean } = {}

local function now(): number
	return Workspace:GetServerTimeNow()
end

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

local function setting(player: Player, name: string): any
	if not PlayerStateService.HasState(player) then
		return nil
	end
	return PlayerStateService.Get(player, { "account", "settings", name })
end

-- The running (or announced) Invasion as a board target, or nil.
local function invasionTarget(): PartyFinder.Target?
	local e = WorldEventService.Current()
	if not e or e.kind ~= "invasion" then
		return nil
	end
	return {
		kind = "invasion",
		id = e.id,
		nameKey = e.area.nameKey,
		level = e.level,
		top = e.level,
		at = { map = e.map, x = e.centre.X - e.offset.X, z = e.centre.Z - e.offset.Z },
	}
end

-- The world boss while it warns or fights on this server, or nil.
local function worldBossTarget(): PartyFinder.Target?
	local fight = WorldBossService.Current()
	if not fight or (fight.state ~= "warn" and fight.state ~= "active") then
		return nil
	end
	local spot = WorldBoss.spot()
	return {
		kind = "worldboss",
		id = fight.occ.id,
		nameKey = WorldBoss.def().nameKey,
		level = WorldBoss.minLevel(),
		top = Config.MaxLevel,
		at = { map = WorldBoss.Data.map, x = spot.x, z = spot.z },
	}
end

local function targetOf(kind: PartyFinder.Kind, id: string): PartyFinder.Target?
	if kind == "invasion" or kind == "worldboss" then
		local current = if kind == "invasion" then invasionTarget() else worldBossTarget()
		return if current and (id == current.id or id == "current") then current else nil
	end
	return PartyFinder.target(kind, id)
end

-- Whether the listing may still be joined: the leader online, leading (or solo), not in a dungeon run, the target there.
local function alive(listing: Listing): boolean
	local leader = Players:GetPlayerByUserId(listing.leaderId)
	if not leader or not character(leader) or not PartyService.IsLeader(leader) or DungeonService.InRun(leader) then
		return false
	end
	if listing.kind == "invasion" or listing.kind == "worldboss" then
		local current = if listing.kind == "invasion" then invasionTarget() else worldBossTarget()
		return current ~= nil and current.id == listing.target
	end
	return true
end

local function classesOf(leader: Player): { string }
	local out: { string } = {}
	for _, member in PartyService.Members(leader) do
		local char = character(member)
		if char then
			table.insert(out, char.class :: string)
		end
	end
	return out
end

-- Refreshes the size, the classes and the leader's level, renews `auto` listings, then drops what may no longer be
-- joined.
local function prune()
	local t = now()
	for _, listing in listings do
		local leader = Players:GetPlayerByUserId(listing.leaderId)
		if leader then
			listing.size = #PartyService.Members(leader)
			listing.members = classesOf(leader)
			local char = character(leader)
			if char then
				listing.leaderLevel = char.level
			end
			if listing.auto and listing.expiresAt - t < CFG.renewBefore and listing.size < CFG.maxMembers then
				listing.expiresAt = t + CFG.listingSeconds
			end
		end
	end
	listings = PartyFinder.prune(listings, t, alive)
end

local function findListing(id: number): Listing?
	for _, candidate in listings do
		if candidate.id == id then
			return candidate
		end
	end
	for _, candidate in remote do
		if candidate.id == id then
			return candidate
		end
	end
	return nil
end

-- Players of this server near the viewer's level without a party (the empty board's line).
local function nearCount(player: Player, level: number): number
	local n = 0
	for _, other in Players:GetPlayers() do
		local char = if other ~= player then character(other) else nil
		if char and PartyService.Get(other) == nil and math.abs(char.level - level) <= CFG.nearBand then
			n += 1
		end
	end
	return n
end

local function payloadFor(player: Player): any
	local char = character(player)
	local level = if char then char.level else 1
	local mine: number? = nil
	local opts: { manual: boolean, auto: boolean }? = nil
	for _, listing in listings do
		if listing.leaderId == player.UserId then
			mine = listing.id
			opts = { manual = listing.manual == true, auto = listing.auto == true }
		end
	end
	local all = table.clone(listings)
	for _, listing in remote do
		table.insert(all, listing)
	end
	return {
		listings = PartyFinder.visible(all, level, now(), CFG.maxShown),
		mine = mine,
		opts = opts,
		near = nearCount(player, level),
	}
end

local function publish(player: Player)
	if not watchers[player] or not PlayerStateService.HasState(player) then
		return
	end
	local value = payloadFor(player)
	local key = HttpService:JSONEncode(value)
	if lastSent[player] == key then
		return
	end
	lastSent[player] = key
	PlayerStateService.Set(player, { "finder" }, value)
end

-- The chat line of a new listing to every solo player it matches (once per notifyEvery each).
local function notify(listing: Listing)
	local t = os.clock()
	local leader = Players:GetPlayerByUserId(listing.leaderId)
	for _, player in Players:GetPlayers() do
		local char = character(player)
		if not char or watchers[player] or setting(player, "finderChat") == false then
			continue
		end
		if t - (notifiedAt[player] or -math.huge) < CFG.notifyEvery then
			continue
		end
		local viewer = {
			id = player.UserId,
			level = char.level,
			class = char.class :: string,
			inParty = PartyService.Get(player) ~= nil,
		}
		if not PartyFinder.matches(listing, viewer) or (leader and Ignores.between(player, leader)) then
			continue
		end
		notifiedAt[player] = t
		Net.Fire(player, "FinderNotice", {
			id = listing.id,
			name = listing.leaderName,
			nameKey = listing.nameKey,
			kind = listing.kind,
			min = listing.minLevel,
			max = listing.maxLevel,
			far = listing.far == true,
		})
	end
end

local function post(
	player: Player,
	kind: string,
	targetId: string,
	minLevel: number,
	maxLevel: number,
	want: any,
	manual: boolean?,
	auto: boolean?
): (boolean, string?)
	if not table.find(PartyFinder.KINDS, kind :: any) then
		return false, "error.badRequest"
	end
	local classes = PartyFinder.validWant(want)
	if not classes then
		return false, "error.badRequest"
	end
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local target = targetOf(kind :: PartyFinder.Kind, targetId)
	if not target then
		return false, "finder.error.target"
	end
	local baseMin, baseMax = PartyFinder.bandFor(target.kind, target.level, target.top)
	local lo, hi = PartyFinder.clampBand(baseMin, baseMax, minLevel, maxLevel)
	prune()
	local ok, err = PartyFinder.canPost({ listings = listings, maxListings = CFG.maxListings }, {
		id = player.UserId,
		level = char.level,
		inParty = PartyService.Get(player) ~= nil,
		isLeader = PartyService.IsLeader(player),
		partySize = #PartyService.Members(player),
		minLevel = lo,
		maxLevel = hi,
	})
	if not ok then
		return false, err
	end
	local renewed = false
	for _, listing in listings do
		renewed = renewed or (listing.leaderId == player.UserId and listing.target == target.id)
	end
	nextId += 1
	local t = now()
	local listing: Listing = {
		id = nextId,
		leaderId = player.UserId,
		leaderName = char.name,
		leaderClass = char.class :: string,
		leaderLevel = char.level,
		kind = target.kind,
		target = target.id,
		nameKey = target.nameKey,
		level = target.level,
		minLevel = lo,
		maxLevel = hi,
		want = classes,
		size = #PartyService.Members(player),
		members = classesOf(player),
		createdAt = t,
		expiresAt = t + CFG.listingSeconds,
		at = target.at,
		manual = manual == true,
		auto = auto == true,
	}
	listings = PartyFinder.post(listings, listing)
	log:info("%s posted %s %s (%d-%d)", player.Name, target.kind, target.id, lo, hi)
	if not renewed then
		notify(listing)
	end
	return true, nil
end

local function cancel(player: Player): (boolean, string?)
	local before = #listings
	local kept = {}
	for _, listing in listings do
		if listing.leaderId ~= player.UserId then
			table.insert(kept, listing)
		end
	end
	listings = kept
	return #kept < before, if #kept < before then nil else "finder.error.none"
end

-- Everything a join on this server checks after canJoin: the joiner's blocks, the leader there and free, and no
-- ignore between the joiner and anyone in the party (2026-12-15: a join skips the leader's consent, so an ignore
-- blocks it here; an invitation checks it in PartyService.invite).
local function admissible(player: Player, listing: Listing): (Player?, string?)
	local blocked = UseGuards.first(player, UseBlocks.LISTS.finder)
	if blocked then
		return nil, UseBlocks.key("finder", blocked)
	end
	local leader = Players:GetPlayerByUserId(listing.leaderId)
	if not leader or not alive(listing) then
		return nil, "finder.error.expired"
	end
	if UseGuards.first(leader, UseBlocks.LISTS.finder) then
		return nil, "finder.error.leaderBusy"
	end
	local party = PartyService.Get(leader)
	for _, member in (if party then party.members else { leader }) do
		local ignored = Ignores.check(player, member)
		if ignored then
			return nil, ignored
		end
	end
	return leader, nil
end

local function joinerOf(player: Player, char: Types.CharacterData): PartyFinder.Joiner
	return {
		id = player.UserId,
		level = char.level,
		class = char.class :: string,
		inParty = PartyService.Get(player) ~= nil,
	}
end

-- Puts the player into the party (or asks the leader of a `manual` listing). (ok, errKey?, asked?)
local function admit(player: Player, listing: Listing): (boolean, string?, boolean?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local ok, err = PartyFinder.canJoin(listing, joinerOf(player, char), now())
	if not ok then
		return false, err
	end
	local leader, why = admissible(player, listing)
	if not leader then
		return false, why
	end
	if listing.manual then
		for id, request in requests do
			if request.joiner == player then
				if request.leader == leader and os.clock() < request.exp then
					return true, nil, true -- already asked: no second prompt for the leader
				end
				requests[id] = nil -- one request at a time: the newest
			end
		end
		nextRequest += 1
		requests[nextRequest] = { joiner = player, leader = leader, exp = os.clock() + CFG.requestSeconds }
		Net.Fire(leader, "FinderRequest", nextRequest, char.name, char.class, char.level, CFG.requestSeconds)
		return true, nil, true
	end
	local added, failed = PartyService.AddMember(leader, player)
	if not added then
		return false, failed
	end
	Net.Fire(leader, "FinderJoined", player.UserId, char.name, char.class, char.level)
	prune()
	return true, nil
end

-- A listing of another server: what can be checked here, then the teleport (the leader's server admits on arrival).
local function joinFar(player: Player, listing: Listing): (boolean, string?)
	local far = farOf[listing.id]
	local char = character(player)
	if not far or not char then
		return false, "finder.error.expired"
	end
	local ok, err = PartyFinder.canJoin(listing, joinerOf(player, char), now())
	if not ok then
		return false, err
	end
	local blocked = UseGuards.first(player, UseBlocks.LISTS.finder)
	if blocked then
		return false, UseBlocks.key("finder", blocked)
	end
	local social = PlayerStateService.Get(player, { "account", "social" })
	if Social.isIgnored(if type(social) == "table" then social else nil, listing.leaderId) then
		return false, "social.error.youIgnore"
	end
	if RunService:IsStudio() then
		return false, "friends.join.studio"
	end
	if Transfer.busy(player) then
		return false, "friends.join.cooldown"
	end
	local sent, failure = pcall(function()
		Transfer.toServer(player, far.job, { via = "finder", leader = far.leaderId }, function(result: string)
			if player.Parent == Players then
				Net.Fire(player, "Toast", FriendJoin.failKey(result), nil, "error")
			end
		end)
	end)
	if not sent then
		log:warn("teleport of %s to a listing failed: %s", player.Name, tostring(failure))
		return false, "friends.join.failed"
	end
	return true, nil
end

-- (ok, errKey?, "asked" | "moving" | "joined")
local function join(player: Player, id: number): (boolean, string?, string?)
	if not character(player) then
		return false, "error.wrongPhase"
	end
	prune()
	local listing = findListing(id)
	if not listing then
		return false, "finder.error.expired"
	end
	if listing.far then
		local ok, err = joinFar(player, listing)
		return ok, err, if ok then "moving" else nil
	end
	local ok, err, asked = admit(player, listing)
	return ok, err, if not ok then nil elseif asked then "asked" else "joined"
end

-- The leader's answer to a join request.
local function answer(player: Player, requestId: number, accept: boolean): (boolean, string?)
	local request = requests[requestId]
	if not request or request.leader ~= player then
		return false, "finder.error.expired"
	end
	requests[requestId] = nil
	local joiner = request.joiner
	if os.clock() > request.exp or joiner.Parent ~= Players then
		return false, "finder.error.expired"
	end
	if not accept then
		Net.Fire(joiner, "Toast", "finder.declined", nil, "info")
		return true, nil
	end
	local char = character(joiner)
	if not char then
		return false, "finder.error.expired"
	end
	if PartyService.Get(joiner) ~= nil then
		return false, "party.error.inParty"
	end
	if #PartyService.Members(player) >= CFG.maxMembers then
		return false, "finder.error.full"
	end
	if not PartyService.IsLeader(player) then
		return false, "finder.error.notLeader"
	end
	if UseGuards.first(joiner, UseBlocks.LISTS.finder) then
		return false, "finder.error.expired"
	end
	local added, why = PartyService.AddMember(player, joiner)
	if not added then
		return false, why
	end
	prune()
	return true, nil
end

-- Arrival through "Join" of another server's listing (TeleportData via = "finder"), once per session.
local function onArrival(player: Player)
	if arrived[player] then
		return
	end
	arrived[player] = true
	local ok, joinData = pcall(function()
		return player:GetJoinData()
	end)
	local data: any = if ok and type(joinData) == "table" then (joinData :: any).TeleportData else nil
	if type(data) ~= "table" or data.via ~= "finder" or type(data.leader) ~= "number" then
		return
	end
	prune()
	local listing: Listing? = nil
	for _, candidate in listings do
		if candidate.leaderId == data.leader then
			listing = candidate
		end
	end
	if not listing then
		Net.Fire(player, "Toast", "finder.arrival.gone", nil, "info")
		return
	end
	local admitted, err, asked = admit(player, listing)
	if admitted then
		Net.Fire(player, "Toast", if asked then "finder.asked" else "finder.arrival.joined", nil, "success")
	else
		Net.Fire(player, "Toast", err or "finder.arrival.gone", nil, "info")
	end
end

-- The board across servers ------------------------------------------------------------------------------------

local function signature(listing: Listing): string
	return `{listing.id}|{listing.size}|{listing.expiresAt}|{listing.leaderLevel}|{table.concat(
		listing.members or {},
		","
	)}`
end

-- Writes this server's changed listings, removes gone ones, reads the others'. Yields (runs in its own thread).
local function syncGlobal()
	local t = os.clock()
	local live: { [number]: boolean } = {}
	for _, listing in listings do
		live[listing.leaderId] = true
		local sig = signature(listing)
		local last = written[listing.leaderId]
		if not last or last.sig ~= sig or t - last.at >= CFG.globalWriteEvery then
			written[listing.leaderId] = { sig = sig, at = t }
			Global.write(listing.leaderId, PartyFinder.encode(listing), listing.expiresAt)
		end
	end
	for leaderId in written do
		if not live[leaderId] then
			written[leaderId] = nil
			Global.remove(leaderId)
		end
	end
	local items = Global.read()
	if not items then
		return
	end
	local here: { [number]: boolean } = {}
	for _, player in Players:GetPlayers() do
		here[player.UserId] = true
	end
	local fresh: { Listing } = {}
	local keys: { [string]: boolean } = {}
	local newFar: { [number]: Far } = {}
	local tNow = now()
	for _, item in items do
		local listing = if item.job ~= Global.JobId then PartyFinder.decode(item.data) else nil
		if not listing or here[listing.leaderId] or tNow >= listing.expiresAt or listing.size >= CFG.maxMembers then
			continue
		end
		local key = `{item.job}|{listing.leaderId}|{listing.id}`
		local local_ = farIds[key]
		if not local_ then
			nextId += 1
			local_ = nextId
			farIds[key] = local_
		end
		keys[key] = true
		newFar[local_] = { job = item.job, id = listing.id, leaderId = listing.leaderId }
		listing.id = local_
		table.insert(fresh, listing)
	end
	for key in farIds do
		if not keys[key] then
			farIds[key] = nil
		end
	end
	remote = fresh
	farOf = newFar
	for key in keys do
		if not seenFar[key] then
			seenFar[key] = true
			if not firstRead then
				local listing = findListing(farIds[key])
				if listing then
					notify(listing)
				end
			end
		end
	end
	for key in seenFar do
		if not keys[key] then
			seenFar[key] = nil
		end
	end
	firstRead = false
end

-- /finder list: the board as text lines.
function PartyFinderService.List(): { string }
	prune()
	local out = {}
	for _, listing in listings do
		table.insert(
			out,
			`#{listing.id} {listing.leaderName} {listing.kind}:{listing.target} {listing.minLevel}-{listing.maxLevel} {listing.size}/{CFG.maxMembers}`
		)
	end
	table.insert(out, `far={#remote}`)
	return out
end

-- /finder clear: empties the board. Returns how many listings went.
function PartyFinderService.Clear(): number
	local n = #listings
	listings = {}
	return n
end

local function forget(player: Player)
	watchers[player] = nil
	lastSent[player] = nil
	notifiedAt[player] = nil
	for id, request in requests do
		if request.joiner == player or request.leader == player then
			requests[id] = nil
		end
	end
	cancel(player)
end

function PartyFinderService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	PartyService = registry.Get("PartyService")
	CharacterService = registry.Get("CharacterService")
	DungeonService = registry.Get("DungeonService")
	WorldEventService = registry.Get("WorldEventService")
	WorldBossService = registry.Get("WorldBossService")
end

function PartyFinderService.Start()
	Net.Handle("FinderPost", post)
	Net.Handle("FinderCancel", cancel)
	Net.Handle("FinderJoin", join)
	Net.Handle("FinderAnswer", answer)
	Net.On("FinderWatch", function(player: Player, on: boolean)
		if on then
			watchers[player] = true
			lastSent[player] = nil
			prune()
			publish(player)
		else
			watchers[player] = nil
			lastSent[player] = nil
			if PlayerStateService.HasState(player) then
				PlayerStateService.Set(player, { "finder" }, nil)
			end
		end
	end)
	CharacterService.CharacterEntered:Connect(function(player: Player)
		task.spawn(onArrival, player)
	end)
	CharacterService.CharacterLeaving:Connect(forget)
	Players.PlayerRemoving:Connect(function(player)
		forget(player)
		arrived[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(CFG.publishEvery)
			local ok, err = pcall(function()
				prune()
				for player in watchers do
					publish(player)
				end
			end)
			if not ok then
				log:error("finder step failed: %s", tostring(err))
			end
			if Global.shared() and not globalBusy and os.clock() - lastGlobal >= CFG.globalEvery then
				globalBusy = true
				lastGlobal = os.clock()
				task.spawn(function()
					local synced, why = pcall(function()
						syncGlobal()
					end)
					globalBusy = false
					if not synced then
						log:warn("finder sync failed: %s", tostring(why))
					end
				end)
			end
		end
	end)
end

return PartyFinderService
