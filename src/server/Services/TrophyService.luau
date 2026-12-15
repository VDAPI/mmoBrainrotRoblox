--!strict
-- Trophies and the Bounty Hunter (Hunter A P5, lowca/A/PROJEKT.md §1, §6; rules in Logic/Trophies, numbers in
-- Data/HunterRules/Trophies). Every rule works only while its hook is above 0 (CombatService.Hook: path nodes and the
-- admin /hook), so a character without the nodes plays as before.
--   Elite kill (CombatService.MonsterKilled): Trophies to the credited characters with `trophies` and, with Party
--     Spoils (`trophyParty`) of any credited Bounty Hunter, to the rest of the credit too (each in their own week's
--     cap; character.hunt, "trophy.gained" / "trophy.capped" once a week); Trophy Seal (`trophySeal`, works by itself:
--     the effect "trophySeal", sealBonus % on monsters for sealDuration s, restarted by the next Elite kill) and
--     Headhunter (`eliteHunt`: the effect "headhunter", +headhunterBonus % a stack, headhunterMax stacks, every Elite
--     kill restarts headhunterDuration s).
--   Shot modifier (CombatService.RegisterShotModifier): on monsters the seal and Headhunter, and the keystone Contract
--     (`contract`: the first Elite / boss hit +contractBonus %, anything else -contractPenalty %; Logic/Trophies).
--   Quarry Trail (`focusOnEliteHit`): the first damage on each Elite gives Focus (HunterFocusService.GrantCharge when P1
--     is in, else one stack of the effect "focus" through StatusEffectService) and the Elites near the hunter go on the
--     party's minimaps (as with Sighting).
--   Pursuit (`pursuit`): every pursuitTick s near a living Elite: +pursuitMove % move speed (a short statBuff) and
--     pursuitEnergy energy a second.
--   Sighting (`spotRare`): every spotTick s Elites, Elite II and bosses (Quarry Trail: Elites) within spotRange of the
--     hunter go to the runtime branch { "huntSpotted" } = { map, list = { { x, z, kind } } } of every party member on the hunter's map (Hud/Minimap).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)

local Clock = require(Shared.Util.Clock)
local HunterRules = require(Shared.Data.HunterRules)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local Time = require(Shared.Logic.Time)
local Trophies = require(Shared.Logic.Trophies)

local log = Log.new("TrophyService")

local Rules = HunterRules.Trophies
local Focus = HunterRules.Focus

local TrophyService = {
	Name = "TrophyService",
	Deps = {
		"PlayerStateService",
		"CombatService",
		"StatusEffectService",
		"EntityService",
		"PartyService",
		"ResourceService",
	},
}

local PlayerStateService: any
local CombatService: any
local StatusEffectService: any
local EntityService: any
local PartyService: any
local ResourceService: any
local HunterFocusService: any = nil -- P1, when it is in

local contracts: { [Player]: Trophies.Contract? } = {}
-- Quarry Trail: Elites already hit (entity ids; forgotten when they die)
local touched: { [Player]: { ids: { [string]: boolean }, n: number } } = {}
local TOUCHED_MAX = 64
local cappedWeek: { [Player]: number } = {} -- the week "trophy.capped" was last shown
local spottedSent: { [Player]: string } = {} -- the last huntSpotted sent (JSON), to skip repeats

local function hook(player: Player, id: string): number
	return CombatService.Hook(player, id)
end

local function toast(player: Player, key: string, args: { [string]: any }?, kind: string)
	if player.Parent then
		Net.Fire(player, "Toast", key, args, kind)
	end
end

local function rootOf(player: Player): BasePart?
	local model = player.Character
	return if model then model:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
end

-- Adds `n` earned Trophies to the player within the week's cap (Logic/Trophies.gainFor / add) with its message.
local function give(player: Player, n: number)
	local char = PlayerStateService.GetCharacter(player)
	if not char then
		return
	end
	local now = Clock.now()
	local gain, reason = Trophies.gainFor(char.hunt, n, now)
	if gain > 0 then
		local new = Trophies.add(char.hunt, gain, now)
		PlayerStateService.Set(player, { "character", "hunt" }, new)
		Analytics.custom(player, "Trophies", gain)
		toast(player, "trophy.gained", { n = gain }, "success")
	elseif reason == "trophy.capped" then
		local week = Time.weekNumber(now)
		if cappedWeek[player] ~= week then
			cappedWeek[player] = week
			toast(player, "trophy.capped", nil, "info")
		end
	end
end

local function onKill(info: any, credit: { Player })
	if info.noLoot or not Trophies.isElite(info.variant) then
		return
	end
	for _, entry in
		Trophies.earners(credit, info.variant, function(player: Player): Trophies.Hooks
			return { trophies = hook(player, "trophies"), trophyParty = hook(player, "trophyParty") }
		end)
	do
		give(entry.id, entry.n)
	end
	for _, player in credit do
		local entity = EntityService.GetPlayerEntity(player)
		if not entity then
			continue
		end
		local pct, seconds = Trophies.sealFor(info.variant, hook(player, "trophySeal"))
		if pct > 0 then
			StatusEffectService.Apply(entity, "trophySeal", {
				duration = seconds,
				value = pct,
				source = player,
				skillId = "trophySeal",
			})
		end
		if hook(player, "eliteHunt") > 0 then
			StatusEffectService.Apply(entity, "headhunter", {
				duration = Rules.headhunterDuration,
				value = Rules.headhunterBonus,
				source = player,
				skillId = "eliteHunt",
				maxStacks = Rules.headhunterMax,
			})
		end
		local seen = touched[player]
		if seen and info.entityId and seen.ids[info.entityId] then
			seen.ids[info.entityId] = nil
			seen.n -= 1
		end
	end
end

local function aliveMonster(id: string): boolean
	local entity = EntityService.Get(id)
	return entity ~= nil and entity.monster ~= nil and entity.monster:IsAlive()
end

-- The Bounty Hunter's share of one hit on a monster: the seal, Headhunter and the keystone Contract.
local function shotModifier(player: Player, target: any): (number, boolean?, number?)
	if type(target) ~= "table" or target.kind ~= "monster" or not target.monster then
		return 1, nil, nil
	end
	local mul = 1
	local entity = EntityService.GetPlayerEntity(player)
	if entity then
		mul = Trophies.buffMul(
			StatusEffectService.SourceValue(entity, "trophySeal", player),
			StatusEffectService.SourceValue(entity, "headhunter", player)
		)
	end
	local contractHook = hook(player, "contract")
	if contractHook > 0 then
		local now = os.clock()
		local running = Trophies.contractOf(contracts[player], now, aliveMonster)
		local eligible = Trophies.isElite(target.monster.variant) or StatusEffectService.IsBossLike(target)
		local m, after = Trophies.contractHit(contractHook, running, target.id, eligible, now)
		contracts[player] = after
		mul *= m
	elseif contracts[player] then
		contracts[player] = nil
	end
	return mul, nil, nil
end

-- Quarry Trail: the first damage of the player on an Elite gives Focus.
local function onDamaged(monster: any, player: Player)
	if typeof(player) ~= "Instance" or not player:IsA("Player") or not Trophies.isElite(monster.variant) then
		return
	end
	if hook(player, "focusOnEliteHit") <= 0 then
		return
	end
	local id = if monster.entity then monster.entity.id else nil
	if not id then
		return
	end
	local saved = touched[player]
	local seen: { ids: { [string]: boolean }, n: number } = if saved and saved.n < TOUCHED_MAX
		then saved
		else { ids = {}, n = 0 } -- a long session: start the memory over (a few Elites may give Focus twice)
	touched[player] = seen
	if seen.ids[id] then
		return
	end
	seen.ids[id] = true
	seen.n += 1
	if HunterFocusService and type(HunterFocusService.GrantCharge) == "function" then
		HunterFocusService.GrantCharge(player)
		return
	end
	local entity = EntityService.GetPlayerEntity(player)
	if entity then
		StatusEffectService.Apply(entity, "focus", {
			duration = Focus.effectDuration,
			value = Focus.bonus,
			source = player,
			skillId = "focus",
			maxStacks = Focus.maxCharges,
		})
	end
end

-- Pursuit: near a living Elite, move speed and energy.
local function pursuitTick()
	for _, player in Players:GetPlayers() do
		if hook(player, "pursuit") <= 0 or ResourceService.IsDead(player) then
			continue
		end
		local root = rootOf(player)
		local entity = EntityService.GetPlayerEntity(player)
		if not root or not entity then
			continue
		end
		local distances: { number } = {}
		for _, monster in EntityService.QueryMonsters(root.Position, Rules.pursuitRange) do
			local m = monster.monster
			if m and m:IsAlive() and Trophies.isElite(m.variant) then
				local at = EntityService.Position(monster)
				if at then
					table.insert(distances, (at - root.Position).Magnitude)
				end
			end
		end
		if Trophies.pursuing(distances) then
			StatusEffectService.Apply(entity, "statBuff", {
				duration = Rules.pursuitTick * 3,
				stats = { moveSpeed = Rules.pursuitMove },
				source = player,
				skillId = "pursuit",
			})
			ResourceService.Add(player, "energy", Rules.pursuitEnergy * Rules.pursuitTick)
		end
	end
end

-- Sighting / Quarry Trail: the spotted monsters near every hunter with a hook, onto the minimaps of their party on the
-- same map.
local function spotTick()
	local byPlayer: { [Player]: { map: string, list: { any } } } = {}
	for _, hunter in Players:GetPlayers() do
		local trail, sight = hook(hunter, "focusOnEliteHit") > 0, hook(hunter, "spotRare") > 0
		if not trail and not sight then
			continue
		end
		local char = PlayerStateService.GetCharacter(hunter)
		local root = rootOf(hunter)
		if not char or not root then
			continue
		end
		local map = char.location.map
		local candidates: { Trophies.Spot } = {}
		for _, monster in EntityService.QueryMonsters(root.Position, Rules.spotRange) do
			local m = monster.monster
			if m and m:IsAlive() and not m.summoned then
				local kind = if m.isBoss == true or m.variant == "boss" then "boss" else tostring(m.variant)
				local at = EntityService.Position(monster)
				if Trophies.spotted(kind, trail, sight) and at then
					table.insert(candidates, { x = at.X, z = at.Z, kind = kind, d = (at - root.Position).Magnitude })
				end
			end
		end
		local spots = Trophies.spots(candidates, trail, sight)
		for _, member in PartyService.Members(hunter) do
			local memberChar = PlayerStateService.GetCharacter(member)
			if not memberChar or memberChar.location.map ~= map then
				continue
			end
			local entry = byPlayer[member]
			if not entry then
				entry = { map = map, list = {} }
				byPlayer[member] = entry
			end
			for _, spot in spots do
				local dupe = false
				for _, have in entry.list do
					if have.x == spot.x and have.z == spot.z then
						dupe = true
						break
					end
				end
				if not dupe then
					table.insert(entry.list, spot)
				end
			end
		end
	end
	local http = game:GetService("HttpService")
	for _, player in Players:GetPlayers() do
		local entry = byPlayer[player]
		local value = if entry and #entry.list > 0 then entry else nil
		local key = if value then http:JSONEncode(value) else ""
		if (spottedSent[player] or "") ~= key and PlayerStateService.HasState(player) then
			spottedSent[player] = key
			PlayerStateService.Set(player, { "huntSpotted" }, value)
		end
	end
end

function TrophyService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CombatService = registry.Get("CombatService")
	StatusEffectService = registry.Get("StatusEffectService")
	EntityService = registry.Get("EntityService")
	PartyService = registry.Get("PartyService")
	ResourceService = registry.Get("ResourceService")
	-- P1 (Focus) may not be in yet: without it Quarry Trail sets the "focus" effect itself
	local ok, focus = pcall(registry.Get, "HunterFocusService")
	HunterFocusService = if ok then focus else nil
end

function TrophyService.Start()
	CombatService.MonsterKilled:Connect(onKill)
	CombatService.MonsterDamaged:Connect(onDamaged)
	CombatService.RegisterShotModifier(shotModifier)
	task.spawn(function()
		local sinceSpot = 0
		while true do
			task.wait(Rules.pursuitTick)
			local ok, err = pcall(function()
				pursuitTick()
			end)
			if not ok then
				log:error("pursuit: %s", tostring(err))
			end
			sinceSpot += Rules.pursuitTick
			if sinceSpot >= Rules.spotTick then
				sinceSpot = 0
				local ok2, err2 = pcall(function()
					spotTick()
				end)
				if not ok2 then
					log:error("sighting: %s", tostring(err2))
				end
			end
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		contracts[player] = nil
		touched[player] = nil
		cappedWeek[player] = nil
		spottedSent[player] = nil
	end)
end

return TrophyService
