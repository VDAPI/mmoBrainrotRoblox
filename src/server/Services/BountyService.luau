--!strict
-- The killer's brand, the wanted poster and the "Defeated by a player" card (audit pvp_strefy P3 + P7, owner
-- 2026-12-15: "a wanted poster and rewards when someone bullies weak players"). Rules and numbers: Logic/Bounty,
-- Data/Bounty.
--   * A PvP kill (PvpService.PlayerKilled) of a player who did not hit the killer within Data.provokedWindow seconds
--     brands the killer (character.pvp.outlaw, saved; the model attribute `Outlaw` = "marked" | "wanted" draws the
--     skull at his name). Duels, arena matches, the tournament, the Ristalle sand, arena / tournament servers and a
--     Blood Moon map during the event never brand, nor a kill of a branded or wanted player.
--   * Data.threshold different victims under one brand post him as wanted: a banner on his map, and every
--     Data.positionEvery seconds his position goes to everyone on that map (`pvpMarks`, the minimap and the world map).
--   * Whoever beats a wanted player gets gold from the game (Bounty.reward; his party or guild none); beaten by a
--     player he loses the poster and the brand, any other death ends only the poster. The victims never lose anything.
--   * P7: the victim of a PvP kill gets `pvpDeath` (the killer's name, level, class and the last blow) for the death
--     screen until the respawn; "Remember" (PvpRemember) keeps the killer on the victim's maps for
--     Data.rememberSeconds while they share a map.
-- Hits come from PvpService.HitRecorded (every PvP blow), the last blow from ResourceService.Damaged with
-- CombatService.IncomingSkill. Arena, Duel, Tourney and Blood Moon services are read lazily (S60 pattern).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local BloodMoon = require(Shared.Logic.BloodMoon)
local Bounty = require(Shared.Logic.Bounty)
local Clock = require(Shared.Util.Clock)
local Data = require(Shared.Data.Bounty)
local Net = require(Shared.Net)
local ServerMode = require(script.Parent.Parent.Arena.ServerMode)
local Types = require(Shared.Types)

local BountyService = {
	Name = "BountyService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"ZoneService",
		"ResourceService",
		"PvpService",
		"CombatService",
		"PartyService",
		"GuildService",
		"DeathService",
	},
}

local PlayerStateService: any
local CharacterService: any
local ZoneService: any
local ResourceService: any
local PvpService: any
local CombatService: any
local PartyService: any
local GuildService: any
local DeathService: any
local Registry: any

-- struck[a][b] = os.clock() of b's last hit on a (a fair fight when a kills b soon after)
local struck: { [Player]: { [Player]: number } } = {}
-- the last direct blow each player took from another player (P7)
type Blow = { by: Player, skill: string?, amount: number }
local lastBlow: { [Player]: Blow } = {}
-- P7: who killed this player last (PvpRemember may only remember him) and the foes he remembers
local killerOf: { [Player]: Player } = {}
local foesOf: { [Player]: { Bounty.Foe }? } = {}
-- whether the player had markers last tick (an empty list is sent once)
local hadMarks: { [Player]: boolean } = {}

local lazy: { [string]: any } = {}
local function service(name: string): any?
	if lazy[name] == nil and Registry then
		local ok, found = pcall(Registry.Get, name)
		lazy[name] = if ok and found then found else false
	end
	return lazy[name] or nil
end

local function character(player: Player): Types.CharacterData?
	if not PlayerStateService.HasState(player) then
		return nil
	end
	return PlayerStateService.GetCharacter(player)
end

local function outlawOf(player: Player): Bounty.Outlaw?
	local char = character(player)
	local pvp = char and (char.pvp :: any)
	return if pvp and type(pvp.outlaw) == "table" then pvp.outlaw else nil
end

local function applyAttribute(player: Player)
	local model = player.Character
	if model then
		model:SetAttribute("Outlaw", Bounty.status(outlawOf(player), Clock.now()))
	end
end

local function setOutlaw(player: Player, outlaw: Bounty.Outlaw?)
	if not character(player) then
		return
	end
	PlayerStateService.Set(player, { "character", "pvp", "outlaw" }, outlaw)
	applyAttribute(player)
end

local function nameOf(player: Player): string
	local char = character(player)
	return if char then char.name else player.DisplayName
end

local function mapOf(player: Player): string?
	local zone = ZoneService.GetZone(player)
	return if zone then zone.map else nil
end

-- Fights with their own rules: never a crime, never a bounty.
local function special(killer: Player, victim: Player, mapId: string?): boolean
	if ServerMode.get() ~= "world" then
		return true
	end
	if PvpService.InArena(killer) or PvpService.InArena(victim) then
		return true
	end
	local arena = service("ArenaService")
	if arena and (arena.InMatch(killer) or arena.InMatch(victim)) then
		return true
	end
	local duel = service("DuelService")
	if duel and (duel.InDuel(killer) or duel.InDuel(victim)) then
		return true
	end
	local tourney = service("TourneyService")
	if tourney and (tourney.InTourney(killer) or tourney.InTourney(victim)) then
		return true
	end
	local moon = service("BloodMoonService")
	if moon and moon.IsActive() and mapId and BloodMoon.regionOf(mapId) ~= nil then
		return true
	end
	return false
end

local function payReward(hunter: Player, wanted: Player, outlaw: Bounty.Outlaw, now: number): boolean
	if PartyService.SameParty(hunter, wanted) or GuildService.SameGuild(hunter, wanted) then
		return false
	end
	local wantedChar = character(wanted)
	if not wantedChar or not character(hunter) then
		return false
	end
	local gold = Bounty.reward(wantedChar.level, outlaw, now)
	if gold <= 0 then
		return false
	end
	local balance = PlayerStateService.Update(hunter, { "character", "gold" }, function(value: number)
		return value + gold
	end)
	Analytics.gold(hunter, gold, balance, "bounty")
	Net.Fire(hunter, "Toast", "bounty.claimed", { name = nameOf(wanted), gold = gold }, "success")
	return true
end

local function fireMap(mapId: string?, except: Player, key: string, args: { [string]: any })
	if not mapId then
		return
	end
	for _, player in Players:GetPlayers() do
		if player ~= except and mapOf(player) == mapId then
			Net.Fire(player, "Announce", key, args)
		end
	end
end

local function lastBlowOf(victim: Player, killer: Player): Blow?
	local blow = lastBlow[victim]
	return if blow and blow.by == killer then blow else nil
end

local function onPlayerKilled(killer: Player, victim: Player, mapId: string?)
	local now = Clock.now()
	local victimOutlaw = outlawOf(victim)
	local victimStatus = Bounty.status(victimOutlaw, now)

	-- P7: the card on the victim's death screen
	local killerChar = character(killer)
	if killerChar and character(victim) then
		local blow = lastBlowOf(victim, killer)
		killerOf[victim] = killer
		PlayerStateService.Set(victim, { "pvpDeath" }, {
			id = killer.UserId,
			name = killerChar.name,
			level = killerChar.level,
			class = killerChar.class,
			skill = if blow then blow.skill else nil,
			amount = if blow then blow.amount else nil,
		})
	end

	-- the hunt: a wanted player's death pays the hunter, then ends the poster and the brand
	if victimStatus ~= nil and victimOutlaw then
		local paid = victimStatus == "wanted" and payReward(killer, victim, victimOutlaw, now)
		setOutlaw(victim, Bounty.prune(Bounty.cleared(victimOutlaw, paid, now), now))
	end

	-- the crime
	local hits = struck[killer]
	local provoked = Bounty.provoked(if hits and hits[victim] then now - (os.clock() - hits[victim]) else nil, now)
	local counts = Bounty.counts({
		provoked = provoked,
		special = special(killer, victim, mapId),
		victimOutlaw = victimStatus ~= nil,
	})
	if not counts or not killerChar then
		return
	end
	local outlaw, event = Bounty.brand(outlawOf(killer), victim.UserId, now)
	setOutlaw(killer, outlaw)
	if event == "marked" then
		Net.Fire(killer, "Toast", "bounty.marked", nil, "error")
	elseif event == "wanted" then
		Net.Fire(killer, "Toast", "bounty.wantedSelf", nil, "error")
		local gold = Bounty.reward(killerChar.level, outlaw, now)
		-- a poster within the reward cooldown still shows him, without a reward
		fireMap(mapId, killer, if gold > 0 then "bounty.posted" else "bounty.postedFree", {
			name = killerChar.name,
			gold = gold,
		})
	end
end

-- Any other death (after PlayerKilled had its say) ends a poster; the brand stays.
local function onDied(player: Player)
	task.defer(function()
		lastBlow[player] = nil
		struck[player] = nil
		local outlaw = outlawOf(player)
		if outlaw and Bounty.wanted(outlaw, Clock.now()) then
			setOutlaw(player, Bounty.prune(Bounty.endPoster(outlaw), Clock.now()))
		end
	end)
end

-- P7 "Remember": the last killer on this player's maps for a while.
local function remember(player: Player): (boolean, string?)
	local killer = killerOf[player]
	if not killer or killer.Parent == nil then
		return false, "bounty.error.gone"
	end
	foesOf[player] = Bounty.remember(foesOf[player], killer.UserId, Clock.now())
	PlayerStateService.Set(player, { "pvpDeath", "remembered" }, true)
	return true, nil
end

type Mark = {
	id: number,
	name: string,
	level: number,
	kind: string, -- "wanted" | "foe"
	reward: number?,
	map: string,
	x: number,
	z: number,
}

local function markOf(player: Player, kind: string, now: number): Mark?
	local char = character(player)
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	local map = mapOf(player)
	if not char or not root or not map then
		return nil
	end
	return {
		id = player.UserId,
		name = char.name,
		level = char.level,
		kind = kind,
		reward = if kind == "wanted" then Bounty.reward(char.level, outlawOf(player), now) else nil,
		map = map,
		x = root.Position.X,
		z = root.Position.Z,
	}
end

-- Every Data.positionEvery: expired brands and posters, then the markers of every player's map.
local function tick()
	local now = Clock.now()
	local wanted: { [string]: { Mark } } = {}
	local byId: { [number]: Player } = {}
	for _, player in Players:GetPlayers() do
		byId[player.UserId] = player
		local outlaw = outlawOf(player)
		if outlaw then
			local status = Bounty.status(outlaw, now)
			local model = player.Character
			if model and model:GetAttribute("Outlaw") ~= status then
				setOutlaw(player, Bounty.prune(outlaw, now))
			end
			if status == "wanted" then
				local mark = markOf(player, "wanted", now)
				if mark then
					wanted[mark.map] = wanted[mark.map] or {}
					table.insert(wanted[mark.map], mark)
				end
			end
		end
	end
	for _, viewer in Players:GetPlayers() do
		if not character(viewer) then
			continue
		end
		local map = mapOf(viewer)
		local list: { Mark } = {}
		local seen: { [number]: boolean } = {}
		for _, mark in ((if map then wanted[map] else nil) or {}) :: { Mark } do
			if mark.id ~= viewer.UserId then
				table.insert(list, mark)
				seen[mark.id] = true
			end
		end
		local foes = Bounty.foes(foesOf[viewer], now)
		foesOf[viewer] = if #foes > 0 then foes else nil
		for _, foe in foes do
			local other = byId[foe.id]
			if other and not seen[foe.id] and mapOf(other) == map then
				local mark = markOf(other, "foe", now)
				if mark then
					table.insert(list, mark)
				end
			end
		end
		if #list > 0 or hadMarks[viewer] then
			PlayerStateService.Set(viewer, { "pvpMarks" }, if #list > 0 then list else nil)
			hadMarks[viewer] = #list > 0
		end
	end
end

function BountyService.Init(registry)
	Registry = registry
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	ZoneService = registry.Get("ZoneService")
	ResourceService = registry.Get("ResourceService")
	PvpService = registry.Get("PvpService")
	CombatService = registry.Get("CombatService")
	PartyService = registry.Get("PartyService")
	GuildService = registry.Get("GuildService")
	DeathService = registry.Get("DeathService")
end

function BountyService.Start()
	Net.Handle("PvpRemember", remember)

	PvpService.HitRecorded:Connect(function(attacker: Player, target: Player)
		local hits = struck[target]
		if not hits then
			hits = {}
			struck[target] = hits
		end
		hits[attacker] = os.clock()
	end)
	ResourceService.Damaged:Connect(function(target: Player, dealt: number, _source: string, attacker: any)
		if typeof(attacker) == "Instance" and attacker:IsA("Player") and attacker ~= target then
			lastBlow[target] = { by = attacker, skill = CombatService.IncomingSkill(target), amount = dealt }
		end
	end)
	PvpService.PlayerKilled:Connect(onPlayerKilled)
	ResourceService.Died:Connect(onDied)

	CharacterService.CharacterEntered:Connect(function(player: Player)
		local outlaw = outlawOf(player)
		if outlaw then
			setOutlaw(player, Bounty.prune(outlaw, Clock.now()))
		end
	end)
	CharacterService.ModelSpawned:Connect(applyAttribute)
	-- the card goes with the death screen
	DeathService.Respawned:Connect(function(player: Player)
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "pvpDeath" }, nil)
		end
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		killerOf[player] = nil
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "pvpDeath" }, nil)
			PlayerStateService.Set(player, { "pvpMarks" }, nil)
		end
		hadMarks[player] = nil
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		struck[player] = nil
		lastBlow[player] = nil
		killerOf[player] = nil
		foesOf[player] = nil
		hadMarks[player] = nil
		for _, hits in struck do
			hits[player] = nil
		end
	end)

	task.spawn(function()
		while true do
			task.wait(Data.positionEvery)
			local ok, err = pcall(function()
				tick()
			end)
			if not ok then
				warn(`BountyService tick: {err}`)
			end
		end
	end)
end

return BountyService
