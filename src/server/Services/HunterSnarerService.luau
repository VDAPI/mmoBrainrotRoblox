--!strict
-- Hunter A P6e (the Trapper's Snarer; lowca/A/PROJEKT.md §2): two Snarer nodes that live outside a cast. Rules in
-- Logic/HunterSnare, numbers in Data/HunterRules/Snare; each reads its hook first and does nothing at 0, so a character
-- without the nodes plays as before.
--   * thornRain (Thorn Rain = the slow %): the first hit of an A1 cast (the Bow's Arrow Rain, the Crossbow's Piercing
--     Bolt) leaves a thorn patch (thornRadius studs, thornLife s) at its target; a monster that steps in is slowed by
--     the hook's % for thornDuration s, once per patch. Drawn as Hunting Ground's moss ring (CombatFxController venom
--     "ground"): green, never red.
--   * snareExposed (Exposed = the %): the enemies caught in one of your snares (Skills/HunterSnares.onSpring) take that
--     much more damage from you and your allies for exposedDuration s (a shot modifier).
-- Snare Master's charges: SkillService (Snare.CHARGE_HOOKS, Logic/SkillCharges).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.Shared
local HunterRules = require(Shared.Data.HunterRules)
local HunterSnare = require(Shared.Logic.HunterSnare)
local HunterSnares = require(script.Parent.Parent.Skills.HunterSnares)
local HunterVenom = require(Shared.Logic.HunterVenom)
local SkillData = require(Shared.Data.Skills)

local SNARE = HunterRules.Snare
local LOOP = 0.25 -- seconds between the patches' looks (a server interval, not a balance number)

local HunterSnarerService = {
	Name = "HunterSnarerService",
	Deps = { "CombatService", "StatusEffectService", "EntityService", "PartyService" },
}

local CombatService: any
local StatusEffectService: any
local EntityService: any
local PartyService: any

type Patch = { player: Player, at: Vector3, slow: number, expires: number, hit: { [any]: boolean } }
type Exposed = { owner: Player, value: number, expires: number }

local patches: { Patch } = {}
local lastCast: { [Player]: HunterVenom.Cast } = {}
local exposed: { [any]: Exposed } = setmetatable({}, { __mode = "k" }) :: any

local function aliveMonster(entity: any): boolean
	return type(entity) == "table" and entity.kind == "monster" and entity.monster ~= nil and entity.monster:IsAlive()
end

local function exposedMul(player: Player, target: any): number
	local mark = exposed[target]
	if not mark then
		return 1
	end
	local left = mark.expires - os.clock()
	if left <= 0 or mark.owner.Parent == nil then
		exposed[target] = nil
		return 1
	end
	local ally = mark.owner == player or PartyService.AreAllies(player, mark.owner)
	return HunterSnare.exposedMul(mark.value, ally, left)
end

local function leaveThorns(player: Player, target: any, skillId: string)
	local def = SkillData.get(skillId)
	local slow = HunterSnare.thornSlow(CombatService.Hook(player, "thornRain"), def and def.role)
	if slow <= 0 then
		return
	end
	local now = os.clock()
	if HunterVenom.sameCast(lastCast[player], skillId, now) then
		return
	end
	lastCast[player] = { skill = skillId, at = now }
	local at = EntityService.Position(target)
	if not at then
		return
	end
	table.insert(patches, { player = player, at = at, slow = slow, expires = now + SNARE.thornLife, hit = {} })
	CombatService.QueueFx(at, { k = "venom", v = "ground", p = at, r = SNARE.thornRadius, d = SNARE.thornLife })
end

local function shotModifier(
	player: Player,
	target: any,
	_params: any,
	options: any?
): (number, boolean?, number?, (() -> ())?)
	if not target then
		return 1
	end
	local skillId = options and options.skill
	local thorns: (() -> ())? = nil
	if skillId and not options.noProc and not options.basic then
		-- Przegląd Łowcy A W2: the patch only under a hit that lands
		thorns = function()
			leaveThorns(player, target, skillId)
		end
	end
	return exposedMul(player, target), nil, nil, thorns
end

local function onSpring(player: Player, _at: Vector3, _radius: number, caught: { any })
	local value = CombatService.Hook(player, "snareExposed")
	if value <= 0 or #caught == 0 then
		return
	end
	local expires = os.clock() + SNARE.exposedDuration
	for _, entity in caught do
		local mark = exposed[entity]
		-- the strongest live mark stays (two hunters' snares never add up)
		if not mark or mark.expires <= os.clock() or mark.value <= value then
			exposed[entity] = { owner = player, value = value, expires = expires }
		end
	end
end

local function tickPatches(now: number)
	for i = #patches, 1, -1 do
		local patch = patches[i]
		if patch.expires <= now or patch.player.Parent == nil then
			table.remove(patches, i)
			continue
		end
		for _, entity in EntityService.QueryMonsters(patch.at, SNARE.thornRadius) do
			if not patch.hit[entity] and aliveMonster(entity) then
				patch.hit[entity] = true
				StatusEffectService.Apply(entity, "slow", {
					duration = SNARE.thornDuration,
					value = patch.slow,
					source = patch.player,
					skillId = "thornRain",
					category = "enemySlow",
				})
			end
		end
	end
end

function HunterSnarerService.Init(registry)
	CombatService = registry.Get("CombatService")
	StatusEffectService = registry.Get("StatusEffectService")
	EntityService = registry.Get("EntityService")
	PartyService = registry.Get("PartyService")
	CombatService.RegisterShotModifier(shotModifier)
end

function HunterSnarerService.Start()
	HunterSnares.onSpring(onSpring)
	Players.PlayerRemoving:Connect(function(player: Player)
		lastCast[player] = nil
	end)
	local since = 0
	RunService.Heartbeat:Connect(function(dt: number)
		since += dt
		if since < LOOP or #patches == 0 then
			return
		end
		since = 0
		tickPatches(os.clock())
	end)
end

return HunterSnarerService
