--!strict
-- Hunter A P6d (the Falconer's Guide and Skirmisher; lowca/A/PROJEKT.md §3): the rules of HunterRules.Scout that need
-- a service. Rules only in Logic/HunterScout, numbers in Data/HunterRules/Scout; each reads its hook first and does
-- nothing at 0, so a character without the nodes plays as before.
--   * Shot modifier (CombatService.RegisterShotModifier): Duel (duel: x on a player while nobody else stands near)
--     and Commander (the commander hook of the owner of a Hunter's Mark on the target: crit points for the owner and
--     its allies, params.critAdd).
--   * SkillService.Casted of a Hunter pool's O1 (Wind Step, Camouflage): Shadow Step (shadowStep: the root ends) and
--     Decoy (decoy: monsters near the cast spot that fight the hunter go for the spot for that many seconds,
--     Monster.Decoy). PvP: players are never forced to target anything, so Decoy takes monsters only.
--   * Stat source "hunterFrailty": the keystone Elusive's drawback (frailty: % less max HP).
-- Elsewhere: Vigilance / Warning (CombatService red zones), Wounded Trail / Deep Mark (Skills/Context), Quick Mark and
-- Retreat's charges (SkillService), Harass (StatusEffectService.Apply), Rallying Cry (Skills/HunterScout).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local HunterRules = require(Shared.Data.HunterRules)
local HunterScout = require(Shared.Logic.HunterScout)

local SCOUT = HunterRules.Scout

local HunterScoutService = {
	Name = "HunterScoutService",
	Deps = {
		"CombatService",
		"StatusEffectService",
		"EntityService",
		"PartyService",
		"ResourceService",
		"SkillService",
		"StatService",
	},
}

local CombatService: any
local StatusEffectService: any
local EntityService: any
local PartyService: any
local ResourceService: any
local SkillService: any
local StatService: any

local function hook(player: Player, id: string): number
	return CombatService.Hook(player, id)
end

-- Living players other than `a` and `b` within duelRadius of either.
local function othersNear(a: Player, aPos: Vector3, b: Player, bPos: Vector3): number
	local seen: { [Player]: boolean } = {}
	local count = 0
	for _, at in { aPos, bPos } do
		for _, entity in EntityService.QueryPlayers(at, SCOUT.duelRadius) do
			local other = entity.player :: Player?
			if other and other ~= a and other ~= b and not seen[other] and not ResourceService.IsDead(other) then
				seen[other] = true
				count += 1
			end
		end
	end
	return count
end

local function duelMul(player: Player, target: any): number
	local duel = hook(player, "duel")
	local foe = target and target.player :: Player?
	if duel <= 0 or not foe then
		return 1
	end
	local mine = EntityService.GetPlayerEntity(player)
	local myPos = mine and EntityService.Position(mine)
	local foePos = EntityService.Position(target)
	if not myPos or not foePos then
		return 1
	end
	return HunterScout.duelMul(true, othersNear(player, myPos, foe, foePos), duel)
end

-- Commander: the Hunter's Marks on the target whose owners have the hook.
local function commanderCrit(player: Player, target: any): number
	local marks: { { ally: boolean, commander: number } } = {}
	for _, effect in StatusEffectService.Active(target, "vulnerability") do
		local owner = effect.source :: Player?
		if owner and effect.skillId == SCOUT.MARK_SKILL and owner.Parent ~= nil then
			local value = hook(owner, "commander")
			if value > 0 then
				table.insert(marks, { ally = PartyService.AreAllies(player, owner), commander = value })
			end
		end
	end
	return HunterScout.commanderCrit(marks)
end

local function shotModifier(player: Player, target: any, params: any, _options: any?): (number, boolean?, number?)
	if not target then
		return 1
	end
	local crit = commanderCrit(player, target)
	if crit > 0 then
		params.critAdd = (params.critAdd or 0) + crit
	end
	return duelMul(player, target)
end

-- Decoy: monsters near the cast spot that fight the hunter go for the spot.
local function decoy(player: Player, seconds: number)
	local entity = EntityService.GetPlayerEntity(player)
	local at = entity and EntityService.Position(entity)
	if not at then
		return
	end
	for _, other in EntityService.QueryMonsters(at, SCOUT.decoyRadius) do
		local monster = other.monster
		if monster and monster:IsAlive() and (monster.target == player or monster.threat[player] ~= nil) then
			monster:Decoy(at, seconds)
		end
	end
end

local function onCasted(player: Player, skillId: string)
	if not HunterScout.isEscape(skillId) then
		return
	end
	if hook(player, "shadowStep") > 0 then
		local entity = EntityService.GetPlayerEntity(player)
		if entity then
			StatusEffectService.Remove(entity, "root")
		end
	end
	local seconds = hook(player, "decoy")
	if seconds > 0 then
		decoy(player, seconds)
	end
end

local function frailtySource(player: Player, _character: any): any
	local pct = HunterScout.frailtyPct(hook(player, "frailty"))
	if pct == 0 then
		return nil
	end
	return { key = "source.passives", pct = { maxHp = pct } }
end

function HunterScoutService.Init(registry)
	CombatService = registry.Get("CombatService")
	StatusEffectService = registry.Get("StatusEffectService")
	EntityService = registry.Get("EntityService")
	PartyService = registry.Get("PartyService")
	ResourceService = registry.Get("ResourceService")
	SkillService = registry.Get("SkillService")
	StatService = registry.Get("StatService")
	CombatService.RegisterShotModifier(shotModifier)
	StatService.RegisterModifierSource("hunterFrailty", frailtySource)
end

function HunterScoutService.Start()
	SkillService.Casted:Connect(onCasted)
end

return HunterScoutService
