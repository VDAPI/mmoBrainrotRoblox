--!strict
-- PvP toggle and attack permission (DESIGN §3.3). The toggle switches after Config.PvpToggleDelay seconds
-- (countdown shown on the client) and cannot be turned off for Config.PvpCombatLock seconds after PvP
-- combat. It can only be changed in yellow zones (green: never PvP, red: always PvP).
-- S10: combat calls CanAttack / MarkPvpCombat / RecordHit; a death within Config.PvpKillCredit seconds of a
-- player's hit is a PvP kill (no losses for the victim, kill/death counters, map-local kill feed). Standing
-- on the city arena counts as PvP enabled. DuelService installs a rule that overrides everything for duelists.
-- S126: fight rules are a list (AddFightRule): duels (DuelService) and ranked matches (ArenaService); the first verdict
-- that is not nil wins.
-- 2026-12-15 pvp_ochrona (audit pvp_strefy P1, P2, P8): level protection (no hits on a player Config.PvpProtection.gap
-- levels or more below unless that player hit us within provokeSeconds: `hitBy`, published to the provoked player as
-- `pvp.provokers` so the client targets them too) and the novice shield (model attribute Novice; DropNoviceShield
-- takes it off for good, character.pvp.noviceOff). Fight rules (duels, arena matches) still decide first; the Blood
-- Moon only turns zones red, so both protections hold there too.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Combat = require(Shared.Data.Combat)
local Config = require(Shared.Config)
local Net = require(Shared.Net)
local PvpRules = require(Shared.Logic.PvpRules)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Signal = require(ReplicatedStorage.Packages.Signal)
local Types = require(Shared.Types)
local UseGuards = require(script.Parent.Parent.UseGuards)

local PvpService = {
	Name = "PvpService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"ZoneService",
		"PartyService",
		"ResourceService",
		"GuildService",
		"StatusEffectService",
	},
	-- (killer: Player, victim: Player, mapId: string?) after a player defeated another (S129: Blood Moon points)
	PlayerKilled = Signal.new(),
	-- (attacker: Player, target: Player) on every PvP hit (RecordHit). Audit pvp_strefy P3 (2026-12-15): BountyService
	-- tells a fair fight from an unprovoked kill.
	HitRecorded = Signal.new(),
}

local PlayerStateService: any
local CharacterService: any
local ZoneService: any
local PartyService: any
local ResourceService: any
local StatusEffectService: any
local GuildService: any

local ARENA_ZONE = "zone.arena"

-- Last player hit per victim (kill credit).
local lastHit: { [Player]: { attacker: Player, at: number } } = {}
-- 2026-12-15 pvp_ochrona (P1): when each player last hit another: hitBy[victim][hitter] = server time (provocation).
local hitBy: { [Player]: { [Player]: number } } = {}
-- Fight rules (S126; S10 had one duel rule): "allow" / "deny" / nil (no opinion) for an attacker-target pair.
local fightRules: { (attacker: Player, target: Player) -> string? } = {}

type Runtime = { token: number, pendingTarget: boolean?, lastPvpCombat: number? }

local runtimes: { [Player]: Runtime } = {}

local function now(): number
	return Workspace:GetServerTimeNow()
end

local function runtime(player: Player): Runtime
	local rt = runtimes[player]
	if not rt then
		rt = { token = 0 }
		runtimes[player] = rt
	end
	return rt
end

-- 2026-12-15 pvp_ochrona (P1): the players who hit `player` within Config.PvpProtection.provokeSeconds, by UserId
-- (string) -> server time the provocation ends; expired entries are dropped here. Nil when none.
local function provokers(player: Player): { [string]: number }?
	local hits = hitBy[player]
	if not hits then
		return nil
	end
	local list: { [string]: number } = {}
	local t = now()
	for hitter, at in hits do
		local ends = at + Config.PvpProtection.provokeSeconds
		if ends <= t or hitter.Parent == nil then
			hits[hitter] = nil
		else
			list[tostring(hitter.UserId)] = ends
		end
	end
	if next(hits) == nil then
		hitBy[player] = nil
		return nil
	end
	return list
end

local function publish(player: Player, switchAt: number?)
	local rt = runtime(player)
	local lockedUntil = if rt.lastPvpCombat then rt.lastPvpCombat + Config.PvpCombatLock else nil
	PlayerStateService.Set(player, { "pvp" }, {
		pendingTarget = rt.pendingTarget,
		switchAt = switchAt,
		lockedUntil = if lockedUntil and lockedUntil > now() then lockedUntil else nil,
		provokers = provokers(player),
	})
end

local function applyAttribute(player: Player, enabled: boolean)
	local model = player.Character
	if model then
		model:SetAttribute("PvpEnabled", enabled)
	end
end

-- Whether the player stands on the city arena (fights there need no toggle).
function PvpService.InArena(player: Player): boolean
	local zone = ZoneService.GetZone(player)
	return zone ~= nil and zone.nameKey == ARENA_ZONE
end

-- S122: the toggle's lock after PvP damage dealt or taken (DESIGN-17 §3 Elixir of Wholeness): the same counter as
-- the `pvp.lockedUntil` branch (Config.PvpCombatLock), not the shorter InPvpCombat window of the healing penalty.
function PvpService.InCombatLock(player: Player): boolean
	local rt = runtimes[player]
	local last = rt and rt.lastPvpCombat
	return last ~= nil and last + Config.PvpCombatLock > now()
end

-- 2026-12-15 pvp_ochrona (P2): whether the player carries the novice shield (under Config.PvpProtection.noviceLevel
-- and not dropped).
function PvpService.IsNovice(player: Player): boolean
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false
	end
	local pvp = character.pvp
	return PvpRules.novice(character.level, type(pvp) == "table" and pvp.noviceOff == true)
end

-- 2026-12-15 pvp_ochrona (P1): whether `target` hit `attacker` within Config.PvpProtection.provokeSeconds.
function PvpService.Provoked(attacker: Player, target: Player): boolean
	local hits = hitBy[attacker]
	local at = hits and hits[target]
	return at ~= nil and now() - at < Config.PvpProtection.provokeSeconds
end

local function applyNovice(player: Player)
	local model = player.Character
	if model then
		model:SetAttribute("Novice", if PvpService.IsNovice(player) then true else nil)
	end
end

function PvpService.IsEnabled(player: Player): boolean
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	return character ~= nil and (character.pvpEnabled or PvpService.InArena(player))
end

-- S126: adds a fight rule (duels, ranked matches); the first rule with a verdict decides. A verdict is "allow", "deny"
-- (the duel's message) or (S149) a Locale key of its own reason, which denies.
function PvpService.AddFightRule(rule: (attacker: Player, target: Player) -> string?)
	table.insert(fightRules, rule)
end

-- S10 name, kept for DuelService: a fight rule like any other.
function PvpService.SetDuelRule(rule: (attacker: Player, target: Player) -> string?)
	PvpService.AddFightRule(rule)
end

-- Records a hit for kill credit (CombatService, damaging skills).
function PvpService.RecordHit(attacker: Player, target: Player)
	if attacker ~= target then
		lastHit[target] = { attacker = attacker, at = os.clock() }
		-- 2026-12-15 pvp_ochrona (P1): the hit provokes the target; it may answer for provokeSeconds whatever the levels
		local hits = hitBy[target]
		if not hits then
			hits = {}
			hitBy[target] = hits
		end
		hits[attacker] = now()
		publish(target, nil) -- CombatService marks PvP combat (which publishes) before it records the hit
		PvpService.HitRecorded:Fire(attacker, target)
	end
end

function PvpService.LastAttacker(target: Player): Player?
	local hit = lastHit[target]
	if hit and os.clock() - hit.at <= Config.PvpKillCredit and hit.attacker.Parent ~= nil then
		return hit.attacker
	end
	return nil
end

-- Switches immediately (admin, internal).
function PvpService.Force(player: Player, enabled: boolean)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return
	end
	local rt = runtime(player)
	rt.token += 1
	rt.pendingTarget = nil
	PlayerStateService.Set(player, { "character", "pvpEnabled" }, enabled)
	applyAttribute(player, enabled)
	publish(player, nil)
end

local function cancelPending(player: Player)
	local rt = runtime(player)
	if rt.pendingTarget ~= nil then
		rt.token += 1
		rt.pendingTarget = nil
		publish(player, nil)
	end
end

-- Call when the player deals or receives PvP damage (S10).
function PvpService.MarkPvpCombat(player: Player)
	local rt = runtime(player)
	rt.lastPvpCombat = now()
	if rt.pendingTarget == false then
		rt.token += 1
		rt.pendingTarget = nil
	end
	publish(player, nil)
end

-- S61 (ROZWOJ 7.6): in PvP combat (Combat.pvp.combatWindow s after the last player hit, duels too), heals, heal
-- over time and absorb shields on the player are weaker.
function PvpService.InPvpCombat(player: Player): boolean
	local rt = runtimes[player]
	return rt ~= nil and PvpRules.inPvpCombat(now(), rt.lastPvpCombat, Combat.pvp.combatWindow)
end

-- S63 (STATY 5): Rending Gash cuts heals and shields on top (strongest cut, no sum; with x0.7 together x0.56).
local function healCut(player: Player): number
	return 1 - StatusEffectService.HealCut(player) / 100
end

function PvpService.HealScale(player: Player): number
	-- Berserker (Bloodbath's drawback): StatusEffectService.HealTakenMul (1 without the hook)
	return (if PvpService.InPvpCombat(player) then Combat.pvp.heal else 1)
		* healCut(player)
		* StatusEffectService.HealTakenMul(player)
end

function PvpService.ShieldScale(player: Player): number
	return (if PvpService.InPvpCombat(player) then Combat.pvp.shield else 1) * healCut(player)
end

-- Whether `attacker` may hit `target` right now (zone of the target, party and guild protection).
function PvpService.CanAttack(attacker: Player, target: Player): (boolean, string?)
	if attacker == target then
		return false, "pvp.deny.self"
	end
	-- Respawn protection (S22): nobody can attack a freshly respawned player, not even in a duel.
	if StatusEffectService.PlayerHas(target, "respawnShield") then
		return false, "pvp.deny.protected"
	end
	for _, rule in fightRules do
		local verdict = rule(attacker, target)
		if verdict == "allow" then
			return true, nil
		elseif verdict == "deny" then
			return false, "pvp.deny.duel"
		elseif verdict ~= nil then
			return false, verdict -- S149: a rule's own deny key (the world boss's PvP-free circle)
		end
	end
	local mine: Types.CharacterData? = PlayerStateService.GetCharacter(attacker)
	local theirs: Types.CharacterData? = PlayerStateService.GetCharacter(target)
	return PvpRules.canAttack(
		{ pvpEnabled = PvpService.IsEnabled(attacker), level = if mine then mine.level else nil },
		{ pvpEnabled = PvpService.IsEnabled(target), level = if theirs then theirs.level else nil },
		{
			-- 2026-12-15 pvp_ochrona (P1, P2): levels, provocation and novice shields
			attackerLevel = if mine then mine.level else nil,
			targetLevel = if theirs then theirs.level else nil,
			provoked = PvpService.Provoked(attacker, target),
			attackerNovice = PvpService.IsNovice(attacker),
			targetNovice = PvpService.IsNovice(target),
			zone = ZoneService.GetPvpZone(target),
			attackerZone = ZoneService.GetPvpZone(attacker), -- audit 2026-12-11: no shots out of a green zone
			sameParty = PartyService.SameParty(attacker, target),
			sameGuild = GuildService.SameGuild(attacker, target),
			guildProtection = GuildService.Protection(attacker),
		}
	)
end

local function request(player: Player, enabled: boolean): (boolean, string?)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false, "error.wrongPhase"
	end
	local rt = runtime(player)
	if character.pvpEnabled == enabled then
		cancelPending(player) -- clicking again cancels a running countdown
		return true, nil
	end
	if rt.pendingTarget == enabled then
		return true, nil
	end
	local ok, err =
		PvpRules.canToggle(ZoneService.GetPvpZone(player), enabled, now(), rt.lastPvpCombat, Config.PvpCombatLock)
	if not ok then
		return false, err
	end
	rt.token += 1
	local token = rt.token
	rt.pendingTarget = enabled
	publish(player, now() + Config.PvpToggleDelay)
	task.delay(Config.PvpToggleDelay, function()
		if rt.token ~= token or runtimes[player] ~= rt then
			return
		end
		local allowed =
			PvpRules.canToggle(ZoneService.GetPvpZone(player), enabled, now(), rt.lastPvpCombat, Config.PvpCombatLock)
		if allowed then
			PvpService.Force(player, enabled)
		else
			cancelPending(player)
		end
	end)
	return true, nil
end

-- 2026-12-15 pvp_ochrona (P2): takes the novice shield off for good (the client confirms first).
local function dropNovice(player: Player): (boolean, string?)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false, "error.wrongPhase"
	end
	if not PvpService.IsNovice(player) then
		return true, nil
	end
	PlayerStateService.Set(player, { "character", "pvp", "noviceOff" }, true)
	applyNovice(player)
	return true, nil
end

function PvpService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	ZoneService = registry.Get("ZoneService")
	PartyService = registry.Get("PartyService")
	ResourceService = registry.Get("ResourceService")
	GuildService = registry.Get("GuildService")
	StatusEffectService = registry.Get("StatusEffectService")
	StatusEffectService.SetPvpScales(PvpService.HealScale, PvpService.ShieldScale)
end

local function nameOf(player: Player): string
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	return if character then character.name else player.DisplayName
end

local function bump(player: Player, field: string)
	if PlayerStateService.HasState(player) and PlayerStateService.GetCharacter(player) then
		PlayerStateService.Update(player, { "character", "pvp", field }, function(value: number?)
			return (value or 0) + 1
		end)
	end
end

-- Owner 2026-12-09 (the statistics book): +1 under the other player's class in character.pvp.killsBy / deathsBy
-- (`field`); the whole small table is written, so the client sees it in one change.
local function bumpBy(player: Player, field: string, other: Player)
	local them: Types.CharacterData? = PlayerStateService.GetCharacter(other)
	if not them or not PlayerStateService.HasState(player) or not PlayerStateService.GetCharacter(player) then
		return
	end
	local classId = them.class
	PlayerStateService.Update(player, { "character", "pvp", field }, function(value: { [string]: number }?)
		local counts = if type(value) == "table" then table.clone(value) else {}
		counts[classId] = (counts[classId] or 0) + 1
		return counts
	end)
end

-- Duels count their own wins and losses.
function PvpService.CountDuel(winner: Player, loser: Player)
	bump(winner, "duelsWon")
	bump(loser, "duelsLost")
end

local function onDied(victim: Player)
	local killer = PvpService.LastAttacker(victim)
	lastHit[victim] = nil
	if not killer or killer == victim then
		return
	end
	bump(killer, "kills")
	bump(victim, "deaths")
	bumpBy(killer, "killsBy", victim)
	bumpBy(victim, "deathsBy", killer)
	QuestEvents.fire(killer, "pvpkill", nil) -- S151: the same kill as pvp.kills (achievements)
	local killerName, victimName = nameOf(killer), nameOf(victim)
	Net.Fire(victim, "Toast", "pvp.killedBy", { name = killerName }, "error")
	Net.Fire(killer, "Toast", "pvp.youKilled", { name = victimName }, "success")
	local zone = ZoneService.GetZone(victim)
	local mapId = if zone then zone.map else nil
	for _, player in Players:GetPlayers() do
		local other = ZoneService.GetZone(player)
		if other and other.map == mapId then
			Net.Fire(player, "KillFeed", killerName, victimName)
		end
	end
	PvpService.PlayerKilled:Fire(killer, victim, mapId)
end

function PvpService.Start()
	UseGuards.register("arena", PvpService.InArena, "PvpService") -- S122 Logic/UseBlocks (Ristalle sand)
	UseGuards.register("pvpLock", PvpService.InCombatLock, "PvpService") -- S122 Logic/UseBlocks
	Net.Handle("SetPvp", request)
	Net.Handle("DropNoviceShield", dropNovice) -- 2026-12-15 pvp_ochrona (P2)

	CharacterService.ModelSpawned:Connect(function(player: Player, model: Model?)
		applyAttribute(player, PvpService.IsEnabled(player))
		-- 2026-12-15 pvp_ochrona (P2): the Novice attribute, again whenever the level changes (LevelService)
		applyNovice(player)
		local character = model or player.Character
		if character then
			character:GetAttributeChangedSignal("Level"):Connect(function()
				applyNovice(player)
			end)
		end
	end)
	-- The arena switches the nameplate colour too.
	ZoneService.ZoneChanged:Connect(function(player: Player)
		applyAttribute(player, PvpService.IsEnabled(player))
	end)
	ResourceService.Died:Connect(onDied)
	CharacterService.CharacterEntered:Connect(function(player: Player)
		publish(player, nil)
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		local rt = runtimes[player]
		if rt then
			rt.token += 1
			rt.pendingTarget = nil
		end
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "pvp" }, nil)
		end
	end)
	-- Leaving the yellow zone cancels a countdown.
	ZoneService.ZoneChanged:Connect(function(player: Player, zone: Types.ZoneState)
		if zone.pvp ~= "yellow" then
			cancelPending(player)
		end
	end)

	Players.PlayerRemoving:Connect(function(player)
		lastHit[player] = nil
		hitBy[player] = nil
		task.defer(function()
			runtimes[player] = nil
		end)
	end)
end

return PvpService
