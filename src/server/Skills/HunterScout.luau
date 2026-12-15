--!strict
-- Hunter A P6d, the Falconer's Guide (Data/HunterRules/Scout): Rallying Cry. A Drive of a hunter with the nagCry hook
-- leaves its circle as a ground zone (PartyAuraService.AddZone) for cryDuration seconds: every pulse gives the party
-- inside +nagCry % attack speed (allyHaste, the aura's short duration). Nothing without the hook.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local HunterRules = require(ReplicatedStorage.Shared.Data.HunterRules)
local PathsData = require(ReplicatedStorage.Shared.Data.Paths)

local Scout = HunterRules.Scout

local HunterScout = {}

-- After the Drive's cast at `point` (radius = its circle): the Rallying Cry zone, when the caster has the hook.
function HunterScout.cry(ctx: any, point: Vector3, radius: number)
	local value = ctx.services.Combat.Hook(ctx.player, "nagCry")
	if value <= 0 then
		return
	end
	local Entity = ctx.services.Entity
	local player: Player = ctx.player
	ctx.services.PartyAura.AddZone({
		key = "nagCry:" .. player.UserId,
		owner = player,
		center = point,
		radius = radius,
		endsAt = os.clock() + Scout.cryDuration,
		pulse = function()
			for _, ally in ctx.alliesInCircle(point, radius) do
				local entity = Entity.GetPlayerEntity(ally)
				if entity then
					ctx.services.StatusEffect.Apply(entity, "statBuff", {
						duration = PathsData.AURA.duration,
						stats = { atkSpeed = value },
						pct = true,
						source = player,
						skillId = "hunterRallyingCry",
						category = "allyHaste",
					})
				end
			end
		end,
	})
end

return HunterScout
