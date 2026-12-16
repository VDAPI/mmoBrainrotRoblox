--!strict
-- drzewka 2.0 Mag, Runist: the rune skill type and Woven Shields (zespol/drzewka/mag/WDROZENIE.md, skills).
--   rune: a Weave Rune or (skill.cage) the Seal Cage at the point, on RuneService (Logic/Runes); the event carries the
--     rune's real radius (Rune Circle, Pen).
--   wovenShields (Types/Support.shield hands over a shield skill with values.allies): a shield on the caster and the
--     values.allies nearest allies within `radius`; alone x RUNE.aloneMul; Warden: x its hook on the whole party within
--     wardenRadius but never on the caster; Great Shield adds a RUNE.greatPct % max HP shield once per its gap.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Context = require(script.Parent.Parent.Context)
local RuneService = require(script.Parent.Parent.Parent.Services.RuneService)
local Runes = require(ReplicatedStorage.Shared.Logic.Runes)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)

type Ctx = Context.Ctx
type Handler = (ctx: Ctx) -> (boolean, string?)

local RUNE = SkillData.RUNE

local Rune: { [string]: Handler } = {}

Rune.rune = function(ctx)
	local at = ctx.ground(ctx.point or ctx.root.Position)
	local duration = ctx.scaled(ctx.skill.duration)
	local radius = RuneService.Place(ctx, at, ctx.skill.radius or 6, duration)
	ctx.fx({ p = at, r = radius, d = duration })
	return true, nil
end

-- Not a skill type of its own: Support.shield calls it for a shield skill with values.allies.
function Rune.wovenShields(ctx: Ctx): (boolean, string?)
	local player = ctx.player
	local Entity = ctx.services.Entity
	local warden = ctx.hook("warden")
	local reach = ctx.skill.radius or 20
	if warden > 0 then
		reach = math.max(reach, ctx.hook("wardenRadius"))
	end
	local origin = ctx.root.Position
	local near: { { player: Player, d: number } } = {}
	for _, ally in ctx.alliesInCircle(origin, reach) do
		local entity = if ally ~= player then Entity.GetPlayerEntity(ally) else nil
		local at = entity and Entity.Position(entity)
		if at then
			table.insert(near, { player = ally, d = (at - origin).Magnitude })
		end
	end
	table.sort(near, function(a, b)
		return a.d < b.d
	end)
	local targets: { Player } = {}
	if warden <= 0 then
		table.insert(targets, player)
	end
	local count = if warden > 0 then #near else math.floor(ctx.value("allies"))
	for i = 1, math.min(count, #near) do
		table.insert(targets, near[i].player)
	end
	local mul = Runes.shieldMul(#near == 0, warden)
	local duration = ctx.scaled(ctx.skill.duration)
	local gap = ctx.hook("greatShield")
	local great = gap > 0 and #targets > 0 and RuneService.TakeGreat(player, gap)
	RuneService.NoteCast(ctx)
	local ids: { string } = {}
	for _, target in targets do
		local entity = Entity.GetPlayerEntity(target)
		if not entity then
			continue
		end
		RuneService.Shield(player, entity, ctx.healAmount(target, "shield") * mul, duration, ctx.skill.id, ctx)
		if great then
			local maxHp = ctx.services.Stat.GetValue(target, "maxHp")
			RuneService.Shield(player, entity, maxHp * RUNE.greatPct / 100, duration, "runist_greatShield", ctx)
		end
		if target ~= player then
			table.insert(ids, entity.id)
		end
	end
	ctx.fx({ t = ctx.caster.id, d = duration, al = ids })
	ctx.applyEffects(ctx.caster, "self")
	return true, nil
end

return Rune
