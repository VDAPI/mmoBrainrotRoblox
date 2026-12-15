--!strict
-- drzewka 2.0 Mag, Runist: the direction's TreeHooks module (Skills/Tree/init). Runes themselves live in RuneService.
--   damageMul: Warden (wardenDmg %), Field Lord (fieldDmg % on targets not under your control), Lone Warden (+loneSelf %
--     while alone).
--   afterCast: Focus Rune (Evocation places a mana rune), Transfer (Mana Shield on the selected ally becomes a shield
--     paid with RUNE.transferPct % of your mana), Shared Shield alone (the O1 shields +sharedSolo % on you).
--   canCast: Silence stops skills, Anchor stops dashes (blink, charge, guard).
--   onStatusApplied: your control (stun, freeze, root, fear, silence, slow) on an enemy: Field Lord lengthens it
--     (+fieldCc %), Bonds puts a vulnerability (+bonds %) for as long, Bond Chain passes a hard control to the nearest
--     other enemy when it ends; your shields: Warden takes them off you, Counter Shield takes control off the bearer.
--   event "spill" (Destroyer's Spill carried a status): Spill Rune, a slowing rune for spillRune s.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local PathData = require(ReplicatedStorage.Shared.Data.Paths)
local Runes = require(ReplicatedStorage.Shared.Logic.Runes)
local SkillData = require(ReplicatedStorage.Shared.Data.Skills)

local RUNE = SkillData.RUNE

local Runist = { id = "runist" }

local services: any = nil
local runeService: any = nil

-- RuneService only when needed (it requires Skills/Context, which requires the hooks: no cycle at load).
local function runes(): any
	if not runeService then
		local server = script.Parent.Parent.Parent
		runeService = require(server.Services.RuneService) :: any
	end
	return runeService
end

local function hook(player: Player, id: string): number
	return if services then services.PassiveHook(player, id) else 0
end

local CONTROL: { [string]: boolean } =
	{ stun = true, freeze = true, root = true, fear = true, silence = true, slow = true }
local HARD: { [string]: boolean } = { stun = true, freeze = true, root = true, fear = true, silence = true }
local O1_SHIELDS: { [string]: boolean } = { emberShield = true, iceBarrier = true, stormArmor = true }

-- Spill Rune (bridge with the Destroyer): a status Spill carries from a dying enemy leaves a slowing rune under the
-- first enemy it reached (one rune per death); TreeHooks event "spill" from Skills/Tree/Destroyer.
local spilled: { [any]: boolean } = setmetatable({}, { __mode = "k" }) :: any
local function onSpill(player: Player, fromEntity: any, toEntity: any, _element: string?)
	if not services or spilled[fromEntity] then
		return
	end
	local seconds = hook(player, "spillRune")
	local at = seconds > 0 and services.Entity.Position(toEntity)
	if not at then
		return
	end
	spilled[fromEntity] = true
	runes().PlaceSmall(player, at, "spill", seconds, nil)
end

function Runist.init(bound: any)
	services = bound
	runes().Bind(bound)
	-- the hooks file loaded this module, so it is required here, after its own load (no cycle)
	local TreeHooks = require(script.Parent) :: any
	TreeHooks.on("spill", onSpill)
end

-- Silence (Seal Cage) keeps every skill back; Anchor (a rune) keeps dashes back (blink, charge, guard's leap).
local DASH: { [string]: boolean } = { blink = true, charge = true, guard = true }
function Runist.canCast(player: Player, skill: any): (boolean, string?)
	if not services then
		return true, nil
	end
	local entity = services.Entity.GetPlayerEntity(player)
	if not entity then
		return true, nil
	end
	local status = services.StatusEffect
	if status.Has(entity, "silence") or (DASH[skill.type] and status.Has(entity, "anchor")) then
		return false, "cast.error.disabled"
	end
	return true, nil
end

function Runist.damageMul(ctx: any, entity: any, _opts: { [string]: any }): number
	local player: Player = ctx.player
	local wardenDmg = ctx.hook("wardenDmg")
	local fieldDmg = ctx.hook("fieldDmg")
	local mul = 1
	if wardenDmg ~= 0 or fieldDmg ~= 0 then
		local controlled = fieldDmg ~= 0 and runes().UnderControl(entity, player)
		mul = Runes.damageMul(wardenDmg, fieldDmg, controlled)
	end
	local loneSelf = ctx.hook("loneSelf")
	if loneSelf > 0 and runes().Alone(player) then
		mul *= 1 + loneSelf / 100
	end
	return mul
end

local function alone(player: Player, at: Vector3): boolean
	for _, ally in services.Party.Allies(player) do
		if ally ~= player then
			local entity = services.Entity.GetPlayerEntity(ally)
			local p = entity and services.Entity.Position(entity)
			if p and (p - at).Magnitude <= PathData.AURA.radius and not services.Resource.IsDead(ally) then
				return false
			end
		end
	end
	return true
end

function Runist.afterCast(ctx: any)
	local player: Player = ctx.player
	local id = ctx.skill.id
	if id == "evocation" and ctx.hook("focusRune") > 0 then
		local duration = ctx.scaled(ctx.skill.duration)
		runes().PlaceSmall(player, ctx.ground(ctx.root.Position), "focus", if duration > 0 then duration else 6, ctx)
	elseif id == "manaShield" and ctx.hook("transfer") > 0 then
		local target = services.Combat.GetTarget(player)
		local ally = target and target.kind == "player" and target.player
		if ally and ally ~= player and services.Party.AreAllies(player, ally) then
			local at = services.Entity.Position(target)
			if at and (at - ctx.root.Position).Magnitude <= PathData.AURA.radius then
				local _, mana = services.Resource.Get(player)
				local paid = mana * RUNE.transferPct / 100
				if paid > 0 and services.Resource.SpendMana(player, paid) then
					local duration = ctx.scaled(ctx.skill.duration)
					runes().Shield(player, target, paid, duration, "runist_transfer", ctx)
					ctx.fx({ t = target.id, d = duration })
				end
			end
		end
	elseif O1_SHIELDS[id] and ctx.hook("sharedSolo") > 0 and alone(player, ctx.root.Position) then
		local extra = ctx.healAmount(player, "shield") * ctx.hook("sharedSolo") / 100
		runes().Shield(player, ctx.caster, extra, ctx.scaled(ctx.skill.duration), "runist_sharedShield", ctx)
	end
end

-- Bond Chain: a hard control of `source` that ends on `entity` jumps once to the nearest other enemy.
local function chain(source: Player, entity: any, kind: string, duration: number)
	task.delay(duration, function()
		if source.Parent == nil or not services then
			return
		end
		local at = services.Entity.Position(entity)
		if not at then
			return
		end
		local best, bestD = nil, math.huge
		for _, other in services.Entity.QueryMonsterBodies(at, RUNE.chainRadius) do
			local p = other ~= entity and services.Entity.Position(other)
			local monster = other.monster
			if p and monster and monster:IsAlive() and not monster:LockedFor(source) then
				local d = (p - at).Magnitude
				if d < bestD then
					best, bestD = other, d
				end
			end
		end
		if best then
			services.Fx(source, { v = "arc", path = { entity.id, best.id }, c = entity.id })
			runes().Control(source, best, kind, duration, "runist_bondChain")
		end
	end)
end

function Runist.onStatusApplied(entity: any, kind: string, options: { [string]: any }, source: Player?)
	if not source or not services then
		return
	end
	local status = services.StatusEffect
	if kind == "shield" then
		local bearer: Player? = entity.player
		if bearer == source and hook(source, "warden") > 0 then
			local skillId = options.skillId
			task.defer(function()
				status.Remove(entity, "shield", skillId)
			end)
			return
		end
		if hook(source, "counterShield") > 0 then
			task.defer(function()
				for hard in HARD do
					status.Remove(entity, hard)
				end
				status.Remove(entity, "anchor")
			end)
		end
		return
	end
	if not CONTROL[kind] or entity.player == source then
		return
	end
	local skillId = options.skillId
	if skillId == "runist_bonds" then
		return
	end
	local duration = options.duration or 0
	local fieldCc = hook(source, "fieldCc")
	if fieldCc > 0 and duration > 0 and skillId then
		local extra = Runes.ccDuration(duration, fieldCc) - duration
		if status.Extend(entity, source, skillId, extra) then
			duration += extra
		end
	end
	local bonds = hook(source, "bonds")
	if bonds > 0 and duration > 0 then
		status.Apply(entity, "vulnerability", {
			duration = duration,
			value = bonds,
			source = source,
			skillId = "runist_bonds",
			category = "enemyWeak",
		})
	end
	if HARD[kind] and skillId ~= "runist_bondChain" and hook(source, "bondChain") > 0 and duration > 0 then
		chain(source, entity, kind, duration)
	end
end

return Runist
