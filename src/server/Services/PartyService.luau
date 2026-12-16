--!strict
-- Parties (DESIGN §17): up to 5 players on one server. Invites expire after 30 s; the leader can kick and
-- promote; when the leader leaves, the next member leads; a party of one dissolves. Every member gets the
-- state branch `party` = { leader, members = { { id, name, class, level, hp, maxHp, mana, maxMana, map,
-- x, z, dead, path, scoutRange? } }, luck } refreshed twice a second, and a private TextChannel for party chat. S60:
-- `path` = the member's leading direction (S138: Logic/Paths.mainOf; or nil); `luck` = the party's Fortune on bosses (Logic/Luck.boss) or nil when
-- neutral. S78: scoutRange: Scout's Eye bonus in studs (ROZWOJ 11.5), read by the minimaps of members within
-- HOOK_RULES.scoutEye.shareRange.
-- HUD R02 grupa (audit hud.grupa P1-P2): every member row also carries `effects` (at most 6, harmful first: { k, t, b? }),
-- `shield` (the absorb shield's points), `incomingHeal` (what heals over time still give) and `respawnAt` (a fallen
-- member's countdown end), each nil when empty (Logic/PartyState). The refresh sends only what changed for each member
-- (PartyState.diff: one state path per changed field; the whole branch when the roster or the leader changed), so an
-- idle party sends nothing and a fight sends a few numbers twice a second. Invitations carry the inviter's user id,
-- level and class (the prompt's portrait).
-- Other systems use AreAllies / SameParty / Members / MembersInRange.
-- audyt-spolecznosc 2026-12-15 (P5): a member who loses the connection keeps the place for Config.PartyReconnectSeconds
-- (`away`, published as `party.away` = { { id, name, class, level, path, back } }, `back` = server time the place
-- ends); entering the world again in time rejoins the party, and a leader who dropped leads again unless the lead was
-- handed on by hand. `members` stays the online players only, so EXP, loot, auras and help never see a missing one.
-- S126: help (heals, shields, buffs, auras, companions) goes through Allies; an ally override (ArenaService: the side
-- of a ranked match) replaces the party of a fighter, so nobody in the stands helps a fighter and a fighter helps
-- nobody outside the match. Loot, EXP, boss luck and dungeons stay with Members.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Config = require(Shared.Config)
local Log = require(Shared.Util.Log)
local Luck = require(Shared.Logic.Luck)
local Net = require(Shared.Net)
local PartyState = require(Shared.Logic.PartyState)
local Paths = require(Shared.Logic.Paths)
local Signal = require(ReplicatedStorage.Packages.Signal)
local Ignores = require(script.Parent.Parent.Social.Ignores) -- S133
local Types = require(Shared.Types)

local log = Log.new("PartyService")

local PartyService = {
	Name = "PartyService",
	Deps = { "PlayerStateService", "CharacterService", "ResourceService", "StatService" },
	-- (party) after members or the leader changed.
	Changed = Signal.new(),
}

local MAX_MEMBERS = 5
local INVITE_SECONDS = 30
local REFRESH = 0.5
-- StatusEffectService ticks heals over time once a second (its TICK_INTERVAL)
local HOT_INTERVAL = 1

-- P5: a member whose connection dropped; `untilAt` = os.clock() the place ends.
export type Away = { userId: number, name: string, class: string, level: number, path: string?, untilAt: number }
-- `leaderBack` (P5): the UserId of a leader who dropped, who leads again when back in time (nil after a hand-over).
export type Party = {
	id: number,
	leader: Player,
	members: { Player },
	channel: TextChannel?,
	away: { Away },
	leaderBack: number?,
}

local PlayerStateService: any
local CharacterService: any
local ResourceService: any
local StatService: any
local Registry: any
local PathService: any

-- Lazy: PathService depends on DungeonService, which depends on this service, so a Deps entry here would be a
-- cycle. Never call during Init.
local function pathService(): any
	PathService = PathService or Registry.Get("PathService")
	return PathService
end

local SkillService: any
local StatusEffectService: any
local EntityService: any

-- Lazy: SkillService depends on PartyService (Deps), a Deps entry here would be a cycle
local function skillService(): any
	SkillService = SkillService or Registry.Get("SkillService")
	return SkillService
end

-- S78: Scout's Eye of a member (hook minimapEliteBonus of its path nodes, already x1/3 below TEAM_FULL_POINTS, S138), nil at 0.
local function scoutRange(member: Player): number?
	local bonus = math.floor(skillService().PassiveHook(member, "minimapEliteBonus") + 0.5)
	return if bonus > 0 then bonus else nil
end

local nextId = 0
local partyOf: { [Player]: Party } = {}
local parties: { [number]: Party } = {}
local invites: { [Player]: { from: Player, expiresAt: number } } = {}
local lastSent: { [Player]: any } = {} -- the party branch as this player's client has it

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

-- S126: a list = the help group of that player instead of the party. 2026-12-15 pvp_pojedynek: several sources
-- (ArenaService's match sides, DuelService's duelists alone), the first list given wins.
local allyOverrides: { (player: Player) -> { Player }? } = {}

local function overrideOf(player: Player): { Player }?
	for _, fn in allyOverrides do
		local list = fn(player)
		if list then
			return list
		end
	end
	return nil
end

local function displayName(player: Player): string
	local char = character(player)
	return if char then char.name else player.DisplayName
end

function PartyService.Get(player: Player): Party?
	return partyOf[player]
end

function PartyService.SameParty(a: Player, b: Player): boolean
	if a == b then
		return true
	end
	local party = partyOf[a]
	return party ~= nil and partyOf[b] == party
end

-- Party members including `player` (just the player when solo).
function PartyService.Members(player: Player): { Player }
	local party = partyOf[player]
	return if party then table.clone(party.members) else { player }
end

-- S126: adds an ally override (2026-12-15: one more source each call, no longer one slot).
function PartyService.SetAllyOverride(fn: (player: Player) -> { Player }?)
	table.insert(allyOverrides, fn)
end

function PartyService.HasAllyOverride(player: Player): boolean
	return overrideOf(player) ~= nil
end

-- S126: who `player` may help and be helped by: the override (a match side), else the party members without the ones
-- under an override.
function PartyService.Allies(player: Player): { Player }
	local list = overrideOf(player)
	if list then
		return table.clone(list)
	end
	local out = {}
	for _, member in PartyService.Members(player) do
		if member == player or overrideOf(member) == nil then
			table.insert(out, member)
		end
	end
	return out
end

-- Allies for help: the same party, or (S126) both on each other's override list when either has one.
function PartyService.AreAllies(a: Player, b: Player): boolean
	if a == b then
		return true
	end
	local la, lb = overrideOf(a), overrideOf(b)
	if la or lb then
		return la ~= nil and lb ~= nil and table.find(la, b) ~= nil and table.find(lb, a) ~= nil
	end
	return PartyService.SameParty(a, b)
end

function PartyService.IsLeader(player: Player): boolean
	local party = partyOf[player]
	return party == nil or party.leader == player
end

-- Living members (incl. `player`) whose character stands within `range` studs of `position`.
function PartyService.MembersInRange(player: Player, position: Vector3, range: number): { Player }
	local result = {}
	for _, member in PartyService.Members(player) do
		local model = member.Character
		local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root and not ResourceService.IsDead(member) and (root.Position - position).Magnitude <= range then
			table.insert(result, member)
		end
	end
	return result
end

-- Sends a system chat line to every member.
function PartyService.Notify(party: Party, key: string, args: { [string]: any }?)
	for _, member in party.members do
		Net.Fire(member, "SystemMessage", key, args)
	end
end

-- P5: online members and the places kept for the ones who dropped.
local function size(party: Party): number
	return #party.members + #party.away
end

-- HUD R02 grupa: the effect fields of a member row (Logic/PartyState), nil when empty. Lazy services: StatusEffectService
-- sits under services that depend on this one.
local function effectFields(member: Player, now: number): ({ PartyState.Fx }?, number?, number?)
	StatusEffectService = StatusEffectService or Registry.Get("StatusEffectService")
	EntityService = EntityService or Registry.Get("EntityService")
	local entity = EntityService.GetPlayerEntity(member)
	if not entity then
		return nil, nil, nil
	end
	local list = StatusEffectService.Snapshot(entity)
	if #list == 0 then
		return nil, nil, nil
	end
	local fx = PartyState.effects(list, now)
	local shield = PartyState.strongest(list, "shield", now)
	local heal = PartyState.hotLeft(list, now, HOT_INTERVAL)
	return if #fx > 0 then fx else nil, if shield > 0 then shield else nil, if heal > 0 then heal else nil
end

-- HUD R02 grupa: the end of a fallen member's countdown (DeathService's `death` branch), whole seconds.
local function respawnAt(member: Player, dead: boolean): number?
	if not dead or not PlayerStateService.HasState(member) then
		return nil
	end
	local at = PlayerStateService.Get(member, { "death", "respawnAt" })
	return if type(at) == "number" then math.ceil(at) else nil
end

-- The party branch every member gets (the same table for all of them).
local function build(party: Party, luck: Luck.BossLuck?): any
	local now = Workspace:GetServerTimeNow()
	local members = {}
	for _, member in party.members do
		local char = character(member)
		local model = member.Character
		local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		local dead = ResourceService.IsDead(member)
		local effects, shield, incomingHeal = effectFields(member, now)
		table.insert(members, {
			id = member.UserId,
			name = displayName(member),
			class = if char then char.class else "Warrior",
			level = if char then char.level else 1,
			hp = if char then math.floor(char.hp) else 0,
			maxHp = math.floor(StatService.GetValue(member, "maxHp")),
			mana = if char then math.floor(char.mana) else 0,
			maxMana = math.floor(StatService.GetValue(member, "maxMana")),
			map = if char then char.location.map else "",
			x = if root then math.floor(root.Position.X) else 0,
			z = if root then math.floor(root.Position.Z) else 0,
			dead = dead,
			path = if char then Paths.mainOf(char) else nil, -- S138: the leading direction's sign
			scoutRange = scoutRange(member),
			effects = effects, -- HUD R02 grupa
			shield = shield,
			incomingHeal = incomingHeal,
			respawnAt = respawnAt(member, dead),
		})
	end
	local away = {}
	for _, slot in party.away do
		table.insert(away, {
			id = slot.userId,
			name = slot.name,
			class = slot.class,
			level = slot.level,
			path = slot.path,
			back = math.floor(now + math.max(0, slot.untilAt - os.clock())),
		})
	end
	return {
		leader = party.leader.UserId,
		members = members,
		away = if #away > 0 then away else nil,
		luck = if luck and not Luck.isNeutral(luck)
			then { legendaryMul = luck.legendaryMul, upgrade = luck.upgrade, extra = luck.extra, from = luck.from }
			else nil,
	}
end

-- Sends `player` what changed since the last send (HUD R02 grupa: Logic/PartyState.diff; nothing when equal).
local function publish(party: Party?, player: Player, value: any?)
	if not PlayerStateService.HasState(player) then
		return
	end
	if not party then
		lastSent[player] = nil
		if PlayerStateService.Get(player, { "party" }) ~= nil then
			PlayerStateService.Set(player, { "party" }, nil)
		end
		return
	end
	local before = lastSent[player]
	-- what the client has: our last send, unless something else cleared the branch
	if before ~= nil and PlayerStateService.Get(player, { "party" }) == nil then
		before = nil
	end
	for _, op in PartyState.diff(before, value) do
		local path: { string | number } = { "party" }
		for _, key in op.path do
			table.insert(path, key)
		end
		-- the whole branch as this player's own copy: later field ops change that copy, never the table another member's
		-- state or our last send holds
		PlayerStateService.Set(player, path, if #op.path == 0 then PartyState.copy(op.value) else op.value)
	end
	lastSent[player] = value
end

local function publishAll(party: Party)
	-- S60: the party's Fortune once per refresh, the same for every member.
	local luckMembers: { Luck.Member } = {}
	for _, member in party.members do
		table.insert(luckMembers, { name = displayName(member), luck = pathService().GetLuck(member) })
	end
	local value = build(party, Luck.boss(luckMembers))
	for _, member in party.members do
		publish(party, member, value)
	end
end

local function ensureChannel(party: Party)
	if party.channel then
		return
	end
	local ok, channel = pcall(function()
		local c = Instance.new("TextChannel")
		c.Name = `VaelthornParty_{party.id}`
		c:SetAttribute("VaelthornChannel", "party")
		c.Parent = TextChatService
		return c
	end)
	if ok then
		party.channel = channel
	end
end

local function addToChannel(party: Party, player: Player)
	local channel = party.channel
	if channel then
		task.spawn(function()
			pcall(function()
				channel:AddUserAsync(player.UserId)
			end)
		end)
	end
end

local function removeFromChannel(party: Party, player: Player)
	local channel = party.channel
	if not channel then
		return
	end
	for _, source in channel:GetChildren() do
		if source:IsA("TextSource") and source.UserId == player.UserId then
			source:Destroy()
		end
	end
end

local function dissolve(party: Party)
	table.clear(party.away)
	for _, member in party.members do
		partyOf[member] = nil
		publish(nil, member)
	end
	parties[party.id] = nil
	if party.channel then
		party.channel:Destroy()
	end
	PartyService.Changed:Fire(party)
end

local function removeMember(player: Player, key: string?)
	local party = partyOf[player]
	if not party then
		return
	end
	local index = table.find(party.members, player)
	if index then
		table.remove(party.members, index)
	end
	partyOf[player] = nil
	removeFromChannel(party, player)
	publish(nil, player)
	if #party.members == 0 or size(party) <= 1 then
		if key then
			Net.Fire(player, "Toast", key, nil, "info")
		end
		dissolve(party)
		return
	end
	if party.leaderBack == player.UserId then
		party.leaderBack = nil
	end
	if party.leader == player then
		party.leader = party.members[1]
		PartyService.Notify(party, "party.newLeader", { name = displayName(party.leader) })
	end
	PartyService.Notify(party, "party.left", { name = displayName(player) })
	publishAll(party)
	PartyService.Changed:Fire(party)
end

-- P5: drops the kept place of `userId` (time out, kick, a return to the character list); the party ends when one or
-- no player is left online.
local function dropAway(party: Party, userId: number, key: string)
	for i, slot in party.away do
		if slot.userId == userId then
			table.remove(party.away, i)
			if party.leaderBack == userId then
				party.leaderBack = nil
			end
			if parties[party.id] ~= party then
				return
			end
			if size(party) <= 1 or #party.members == 0 then
				dissolve(party)
				return
			end
			PartyService.Notify(party, key, { name = slot.name })
			publishAll(party)
			PartyService.Changed:Fire(party)
			return
		end
	end
end

-- P5: the character of `player` left the world (connection lost, or a return to the character list: told apart a
-- second later, when a player who left the game has no parent). The place is kept; the leader hands the lead to the
-- next member for the time being.
local function markAway(player: Player)
	local party = partyOf[player]
	if not party then
		return
	end
	local char = character(player)
	local index = table.find(party.members, player)
	if index then
		table.remove(party.members, index)
	end
	partyOf[player] = nil
	removeFromChannel(party, player)
	publish(nil, player) -- still in the game (character list): its own branch empties
	if #party.members == 0 then
		dissolve(party)
		return
	end
	local slot: Away = {
		userId = player.UserId,
		name = displayName(player),
		class = (if char then char.class else "Warrior") :: string,
		level = if char then char.level else 1,
		path = if char then Paths.mainOf(char) else nil,
		untilAt = os.clock() + Config.PartyReconnectSeconds,
	}
	table.insert(party.away, slot)
	if party.leader == player then
		party.leader = party.members[1]
		party.leaderBack = player.UserId
	end
	publishAll(party)
	PartyService.Changed:Fire(party)
	local userId = player.UserId
	task.delay(1, function()
		if parties[party.id] ~= party then
			return
		end
		if player.Parent ~= nil then
			-- still on this server: back to the character list, a plain leave
			dropAway(party, userId, "party.left")
			return
		end
		PartyService.Notify(party, "party.disconnected", {
			name = displayName(player),
			minutes = math.floor(Config.PartyReconnectSeconds / 60 + 0.5),
		})
		if party.leader ~= player and party.leaderBack == userId then
			PartyService.Notify(party, "party.newLeader", { name = displayName(party.leader) })
		end
	end)
end

-- P5: a player who dropped enters the world again within the time: back into the party (the lead too, see leaderBack).
local function rejoin(player: Player)
	if partyOf[player] then
		return
	end
	for _, party in parties do
		for i, slot in party.away do
			if slot.userId == player.UserId and slot.untilAt >= os.clock() then
				table.remove(party.away, i)
				table.insert(party.members, player)
				partyOf[player] = party
				addToChannel(party, player)
				PartyService.Notify(party, "party.rejoined", { name = displayName(player) })
				if party.leaderBack == player.UserId then
					party.leaderBack = nil
					party.leader = player
					PartyService.Notify(party, "party.newLeader", { name = displayName(player) })
				end
				publishAll(party)
				PartyService.Changed:Fire(party)
				return
			end
		end
	end
end

local function findByName(name: string): Player?
	local wanted = string.lower(name)
	for _, player in Players:GetPlayers() do
		local char = character(player)
		if
			(char and string.lower(char.name) == wanted)
			or string.lower(player.Name) == wanted
			or string.lower(player.DisplayName) == wanted
		then
			return player
		end
	end
	return nil
end

local function invite(player: Player, target: Player): (boolean, string?)
	if target == player then
		return false, "party.error.self"
	end
	if PlayerStateService.GetPhase(target) ~= "playing" or not character(player) then
		return false, "party.error.notFound"
	end
	local ignored = Ignores.check(player, target) -- S133
	if ignored then
		return false, ignored
	end
	local party = partyOf[player]
	if party and party.leader ~= player then
		return false, "party.error.notLeader"
	end
	if party and size(party) >= MAX_MEMBERS then
		return false, "party.error.full"
	end
	if partyOf[target] then
		return false, "party.error.inParty"
	end
	local pending = invites[target]
	if pending and pending.expiresAt > os.clock() then
		return false, "party.error.pending"
	end
	invites[target] = { from = player, expiresAt = os.clock() + INVITE_SECONDS }
	-- HUD R02 grupa: the inviter's user id, level and class for the prompt's portrait (after the old two arguments)
	local char = character(player)
	Net.Fire(
		target,
		"PartyInvited",
		displayName(player),
		INVITE_SECONDS,
		player.UserId,
		if char then char.level else 1,
		if char then char.class else "Warrior"
	)
	return true, nil
end

local function respond(player: Player, accept: boolean): (boolean, string?)
	local pending = invites[player]
	invites[player] = nil
	if not pending or pending.expiresAt < os.clock() or pending.from.Parent == nil then
		return false, "party.error.expired"
	end
	local inviter = pending.from
	if not accept then
		Net.Fire(inviter, "Toast", "party.declined", { name = displayName(player) }, "info")
		return true, nil
	end
	if partyOf[player] then
		return false, "party.error.inParty"
	end
	local party = partyOf[inviter]
	if party and party.leader ~= inviter then
		return false, "party.error.expired"
	end
	return PartyService.AddMember(inviter, player)
end

-- S134f: `player` joins `leader`'s party (a party of the leader alone is created first): the one join path of an
-- accepted invite and the party finder (PartyFinderService, no leader consent). Chat channel, "joined" line,
-- state refresh and Changed.
function PartyService.AddMember(leader: Player, player: Player): (boolean, string?)
	if leader == player or leader.Parent == nil or player.Parent == nil then
		return false, "error.badRequest"
	end
	if partyOf[player] then
		return false, "party.error.inParty"
	end
	local party = partyOf[leader]
	if party and party.leader ~= leader then
		return false, "party.error.notLeader"
	end
	if party and size(party) >= MAX_MEMBERS then
		return false, "party.error.full"
	end
	if not party then
		nextId += 1
		local created: Party = { id = nextId, leader = leader, members = { leader }, channel = nil, away = {} }
		party = created
		parties[created.id] = created
		partyOf[leader] = created
		ensureChannel(created)
		addToChannel(created, leader)
	end
	assert(party, "party")
	if size(party) >= MAX_MEMBERS then
		return false, "party.error.full"
	end
	table.insert(party.members, player)
	partyOf[player] = party
	addToChannel(party, player)
	PartyService.Notify(party, "party.joined", { name = displayName(player) })
	publishAll(party)
	PartyService.Changed:Fire(party)
	log:info("%s joined party %d", player.Name, party.id)
	return true, nil
end

local function memberByUserId(party: Party, userId: number): Player?
	for _, member in party.members do
		if member.UserId == userId then
			return member
		end
	end
	return nil
end

function PartyService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	ResourceService = registry.Get("ResourceService")
	StatService = registry.Get("StatService")
	Registry = registry
end

function PartyService.Start()
	Net.Handle("PartyInvite", function(player: Player, name: string)
		local target = findByName(name)
		if not target then
			return false, "party.error.notFound"
		end
		return invite(player, target)
	end)
	Net.Handle("PartyInviteUser", function(player: Player, userId: number)
		local target = Players:GetPlayerByUserId(userId)
		if not target then
			return false, "party.error.notFound"
		end
		return invite(player, target)
	end)
	Net.Handle("PartyRespond", respond)
	Net.Handle("PartyLeave", function(player: Player)
		removeMember(player, "party.youLeft")
		return true, nil
	end)
	Net.Handle("PartyKick", function(player: Player, userId: number)
		local party = partyOf[player]
		if not party or party.leader ~= player then
			return false, "party.error.notLeader"
		end
		local target = memberByUserId(party, userId)
		if not target then
			-- P5: the kept place of a member who dropped
			for _, slot in party.away do
				if slot.userId == userId then
					dropAway(party, userId, "party.left")
					return true, nil
				end
			end
		end
		if not target or target == player then
			return false, "error.badRequest"
		end
		Net.Fire(target, "Toast", "party.kicked", nil, "warning")
		removeMember(target, nil)
		return true, nil
	end)
	Net.Handle("PartyPromote", function(player: Player, userId: number)
		local party = partyOf[player]
		if not party or party.leader ~= player then
			return false, "party.error.notLeader"
		end
		local target = memberByUserId(party, userId)
		if not target then
			return false, "error.badRequest"
		end
		party.leader = target
		party.leaderBack = nil -- P5: handed on by hand, a dropped leader does not take it back
		PartyService.Notify(party, "party.newLeader", { name = displayName(target) })
		publishAll(party)
		PartyService.Changed:Fire(party)
		return true, nil
	end)

	-- P5: leaving the world keeps the place (markAway tells a lost connection from a return to the character list)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		invites[player] = nil
		markAway(player)
	end)
	CharacterService.CharacterEntered:Connect(function(player: Player)
		rejoin(player)
	end)
	Players.PlayerRemoving:Connect(function(player)
		invites[player] = nil
		markAway(player)
		lastSent[player] = nil
	end)

	task.spawn(function()
		while true do
			task.wait(REFRESH)
			-- P5: places kept too long end
			local now = os.clock()
			local expired: { { party: Party, userId: number } } = {}
			for _, party in parties do
				for _, slot in party.away do
					if slot.untilAt < now then
						table.insert(expired, { party = party, userId = slot.userId })
					end
				end
			end
			for _, entry in expired do
				dropAway(entry.party, entry.userId, "party.left")
			end
			for _, party in parties do
				publishAll(party)
			end
		end
	end)
end

return PartyService
