--!strict
-- Cleric A, the Bastion road (package E; rules in Logic/Bastion, numbers in Data/Skills.BASTION). SkillService
-- connects these to StatusEffectService and ResourceService:
--   warden      Warden (hook wardenSave %): after Guardian Angel saved a player (AngelSaved) or a Bastion shield took
--               a blow lethal without it (ShieldSaved), the Cleric behind it gives the saved player a shield of that %
--               of its max HP for BASTION.wardenDuration s (skillId BASTION.wardenKey)
--   autoShield  Last Ward (hook autoShield %): after damage a living player below that % of max HP gets a free Shield
--               of Faith (BASTION.autoSkill, `cast`) from the first allied Cleric with the hook within
--               BASTION.autoRadius studs whose own cooldown (BASTION.autoCooldown s) is over; a player already under
--               that Cleric's Bastion shield is skipped (the cooldown stays free)

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Context = require(script.Parent.Context)
local Logic = require(ReplicatedStorage.Shared.Logic.Bastion)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)

local BASTION = SkillData.BASTION

local Bastion = {}

-- Cleric -> os.clock() time its Last Ward is ready again.
local readyAt: { [Player]: number } = {}

function Bastion.warden(services: Context.Services, saved: Player, caster: Player?)
	if not caster or caster.Parent == nil or services.Resource.IsDead(saved) then
		return
	end
	local value = Logic.wardenShield(services.Stat.GetValue(saved, "maxHp"), services.PassiveHook(caster, "wardenSave"))
	local entity = services.Entity.GetPlayerEntity(saved)
	if value <= 0 or not entity or services.Combat.SupportLocked(caster, saved) then
		return
	end
	services.StatusEffect.Apply(entity, "shield", {
		duration = BASTION.wardenDuration,
		value = value,
		source = caster,
		skillId = BASTION.wardenKey,
	})
end

-- Whether `cleric` already keeps a Bastion shield on `entity`.
local function hasOwnShield(services: Context.Services, entity: any, cleric: Player): boolean
	local effect = services.StatusEffect.FromSource(entity, "shield", cleric)
	return effect ~= nil and effect.skillId ~= nil and BASTION.shields[effect.skillId] == true
end

function Bastion.autoShield(services: Context.Services, victim: Player, cast: (cleric: Player, target: any) -> boolean)
	if services.Resource.IsDead(victim) then
		return
	end
	local entity = services.Entity.GetPlayerEntity(victim)
	local at = entity and services.Entity.Position(entity)
	if not entity or not at then
		return
	end
	local hp = services.Resource.Get(victim)
	local maxHp = services.Stat.GetValue(victim, "maxHp")
	local now = os.clock()
	for _, cleric in services.Party.Allies(victim) do
		local hook = services.PassiveHook(cleric, "autoShield")
		if hook > 0 and Logic.autoShieldDue(hp, maxHp, hook, readyAt[cleric], now) then
			local clericEntity = services.Entity.GetPlayerEntity(cleric)
			local from = clericEntity and services.Entity.Position(clericEntity)
			if
				from
				and not services.Resource.IsDead(cleric)
				and (from - at).Magnitude <= BASTION.autoRadius
				and not services.Combat.SupportLocked(cleric, victim)
				and not hasOwnShield(services, entity, cleric)
				and cast(cleric, entity)
			then
				readyAt[cleric] = Logic.autoShieldReadyAt(now)
				return
			end
		end
	end
end

function Bastion.forget(player: Player)
	readyAt[player] = nil
end

return Bastion
