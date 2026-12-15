--!strict
-- TreeHooks (drzewka 2.0 Mag): the one set of hook points the class-tree direction modules share. SkillService,
-- Skills/Context and StatusEffectService call these functions; each call goes to every registered module that has the
-- matching field. A direction keeps all of its logic in its own module (Skills/Tree/<Direction>.luau) and pure maths in
-- shared/Logic/Tree<Direction>.luau.
--
-- REGISTERING A MODULE
--   Put the module next to this file (Skills/Tree/Arcanist.luau, Skills/Tree/Runist.luau). It is loaded by name from
--   MODULE_NAMES below (Destroyer, Arcanist, Runist are already listed, so no line is needed for them; a new direction
--   adds its name there). A missing file is skipped. The module returns a table of type TreeHooks.Module:
--
--     local Arcanist = { id = "arcanist" }
--     function Arcanist.onSpellHit(ctx, entity, result, opts) ... end
--     return Arcanist
--
-- WHEN A NODE IS ACTIVE
--   Nodes carry `passive.hooks = { <hookName> = "<valueField>" }` like the old paths (Logic/Paths.passiveTotals);
--   read them with `ctx.hook("name")` in a cast or `TreeHooks.hook(player, "name")` elsewhere (0 = node not active).
--
-- MODULE FIELDS (all optional; `ctx` is Skills/Context.Ctx; `skill` the effective SkillDef of the cast)
--   id: string                                            -- for TreeHooks.state and logs
--   init(services)                                        -- once, after SkillService.Init bound the services
--   canCast(player, skill) -> (ok, errorKey?)             -- before cost and cooldown; first refusal wins
--   adjustSkill(player, skill, behaviour) -> SkillDef?    -- return a CHANGED COPY (table.clone) or nil; runs after
--                                                            effectiveFor + Broad Rings, before range / cost / cooldown
--   cooldown(player, skill, seconds) -> seconds           -- the cooldown being set (after cdr); chained in order
--   castTime(player, skill, seconds) -> seconds           -- aim / cast time of the cast; chained
--   beforeCast(ctx)                                       -- ctx built, cost paid, cooldown set, before the handler
--                                                            (may change ctx.castMul, ctx.point ...)
--   afterCast(ctx)                                        -- the handler succeeded (SkillService finished())
--   uninterruptible(player, skill) -> boolean             -- any true: damage / knockback do not stop its channel
--   damageMul(ctx, entity, opts) -> number                -- multiplies a skill hit (Context.damage); product of all
--   costHooks(player, skill, hooks) -> hooks?             -- the passive hooks Logic/Skills.cost reads for this cast
--                                                            (areaCost, spellCost ...): return a CHANGED COPY or nil
--   onSpellHit(ctx, entity, hit, opts)                    -- a hit landed: hit = { result: Damage.Result,
--                                                            percent: number (of attack), killed: boolean }
--   onKill(ctx, entity, hit, opts)                        -- that hit killed the enemy (monster or player)
--   onStatusApplied(entity, kind, options, source)        -- StatusEffectService.Apply succeeded; source = Player?
--   onEnemyDeath(entity, position, killer)                -- a monster or player died; its effects are still
--                                                            readable (StatusEffectService.Snapshot / FromSource)
--   onPlayerRemoving(player)                              -- clean your own tables (TreeHooks.state is cleared here)
--
-- HITS FROM HOOKS
--   A hook that deals damage through ctx.damage passes `tree = "<moduleId>"` in opts (plus secondary / plain as fits).
--   onSpellHit / onKill fire for those hits too: check `opts.tree` to stop chains of your own.
--
-- HELPERS
--   TreeHooks.services()               -> Context.Services (Combat, StatusEffect, Entity, Resource, Fx, ...)
--   TreeHooks.hook(player, name)       -> number (SkillService.PassiveHook)
--   TreeHooks.state(player, moduleId)  -> table kept per player until it leaves
--   TreeHooks.now()                    -> os.clock()
--
-- RULES
--   A direction module never requires Skills/Context, SkillService or StatusEffectService at its top (Context and
--   StatusEffectService require this file: a cycle). Use the services table (init / TreeHooks.services()) and the
--   ctx you are given. Every call is pcall-protected: an error is a warn, never a broken cast.
--   Where the calls are: SkillService.cast (canCast, adjustSkill, costHooks, cooldown, castTime, beforeCast, afterCast,
--   uninterruptible on damage / knockback), Context.damage (damageMul before DealDamage, onSpellHit / onKill after),
--   StatusEffectService.Apply (onStatusApplied), CombatService monster kill (onEnemyDeath, before MonsterKilled).

export type Hit = { result: any, percent: number, killed: boolean }

export type Module = {
	id: string,
	init: ((services: any) -> ())?,
	canCast: ((player: Player, skill: any) -> (boolean, string?))?,
	adjustSkill: ((player: Player, skill: any, behaviour: any) -> any?)?,
	cooldown: ((player: Player, skill: any, seconds: number) -> number)?,
	costHooks: ((player: Player, skill: any, hooks: { [string]: number }) -> { [string]: number }?)?,
	castTime: ((player: Player, skill: any, seconds: number) -> number)?,
	beforeCast: ((ctx: any) -> ())?,
	afterCast: ((ctx: any) -> ())?,
	uninterruptible: ((player: Player, skill: any) -> boolean)?,
	damageMul: ((ctx: any, entity: any, opts: { [string]: any }) -> number)?,
	onSpellHit: ((ctx: any, entity: any, hit: Hit, opts: { [string]: any }) -> ())?,
	onKill: ((ctx: any, entity: any, hit: Hit, opts: { [string]: any }) -> ())?,
	onStatusApplied: ((entity: any, kind: string, options: { [string]: any }, source: Player?) -> ())?,
	onEnemyDeath: ((entity: any, position: Vector3?, killer: Player?) -> ())?,
	onPlayerRemoving: ((player: Player) -> ())?,
}

-- Direction modules loaded from this folder, by name; a missing one is skipped.
local MODULE_NAMES = { "Destroyer", "Arcanist", "Runist" }

local TreeHooks = {}

local modules: { Module } = {}
local bound: any = nil
local states: { [Player]: { [string]: { [string]: any } } } = {}

local function safe(name: string, fn: any, ...: any): (boolean, any, any)
	local ok, a, b = pcall(fn, ...)
	if not ok then
		warn(`TreeHooks.{name}: {a}`)
	end
	return ok, a, b
end

function TreeHooks.register(module: Module)
	table.insert(modules, module)
	if bound and module.init then
		safe("init", module.init, bound)
	end
end

-- SkillService.Init: the same services table Skills/Context gets.
function TreeHooks.bind(services: any)
	bound = services
	for _, module in modules do
		if module.init then
			safe("init", module.init, services)
		end
	end
end

function TreeHooks.services(): any
	return bound
end

function TreeHooks.hook(player: Player, name: string): number
	local services = bound
	if not services then
		return 0
	end
	return services.PassiveHook(player, name)
end

function TreeHooks.state(player: Player, moduleId: string): { [string]: any }
	local byPlayer = states[player]
	if not byPlayer then
		byPlayer = {}
		states[player] = byPlayer
	end
	local t = byPlayer[moduleId]
	if not t then
		t = {}
		byPlayer[moduleId] = t
	end
	return t
end

function TreeHooks.now(): number
	return os.clock()
end

-- Cast flow ------------------------------------------------------------------------------------------------------

function TreeHooks.canCast(player: Player, skill: any): (boolean, string?)
	for _, module in modules do
		local fn = module.canCast
		if fn then
			local ok, allowed, err = safe("canCast", fn, player, skill)
			if ok and allowed == false then
				return false, err
			end
		end
	end
	return true, nil
end

function TreeHooks.adjustSkill(player: Player, skill: any, behaviour: any): any
	local current = skill
	for _, module in modules do
		local fn = module.adjustSkill
		if fn then
			local ok, changed = safe("adjustSkill", fn, player, current, behaviour)
			if ok and changed ~= nil then
				current = changed
			end
		end
	end
	return current
end

function TreeHooks.cooldown(player: Player, skill: any, seconds: number): number
	local s = seconds
	for _, module in modules do
		local fn = module.cooldown
		if fn then
			local ok, v = safe("cooldown", fn, player, skill, s)
			if ok and type(v) == "number" then
				s = math.max(0, v)
			end
		end
	end
	return s
end

function TreeHooks.costHooks(player: Player, skill: any, hooks: { [string]: number }): { [string]: number }
	local current = hooks
	for _, module in modules do
		local fn = module.costHooks
		if fn then
			local ok, changed = safe("costHooks", fn, player, skill, current)
			if ok and type(changed) == "table" then
				current = changed
			end
		end
	end
	return current
end

function TreeHooks.castTime(player: Player, skill: any, seconds: number): number
	local s = seconds
	for _, module in modules do
		local fn = module.castTime
		if fn then
			local ok, v = safe("castTime", fn, player, skill, s)
			if ok and type(v) == "number" then
				s = math.max(0, v)
			end
		end
	end
	return s
end

function TreeHooks.beforeCast(ctx: any)
	for _, module in modules do
		local fn = module.beforeCast
		if fn then
			safe("beforeCast", fn, ctx)
		end
	end
end

function TreeHooks.afterCast(ctx: any)
	for _, module in modules do
		local fn = module.afterCast
		if fn then
			safe("afterCast", fn, ctx)
		end
	end
end

function TreeHooks.uninterruptible(player: Player, skill: any): boolean
	for _, module in modules do
		local fn = module.uninterruptible
		if fn then
			local ok, v = safe("uninterruptible", fn, player, skill)
			if ok and v == true then
				return true
			end
		end
	end
	return false
end

-- Hits -----------------------------------------------------------------------------------------------------------

function TreeHooks.damageMul(ctx: any, entity: any, opts: { [string]: any }): number
	local mul = 1
	for _, module in modules do
		local fn = module.damageMul
		if fn then
			local ok, v = safe("damageMul", fn, ctx, entity, opts)
			if ok and type(v) == "number" then
				mul *= v
			end
		end
	end
	return mul
end

-- Context.damage after DealDamage: `killed` = the hit ended the enemy's life.
function TreeHooks.afterHit(
	ctx: any,
	entity: any,
	result: any,
	opts: { [string]: any },
	percent: number,
	killed: boolean
)
	if not result or result.dodged or (result.amount or 0) <= 0 then
		return
	end
	local hit: Hit = { result = result, percent = percent, killed = killed }
	for _, module in modules do
		local fn = module.onSpellHit
		if fn then
			safe("onSpellHit", fn, ctx, entity, hit, opts)
		end
	end
	if killed then
		for _, module in modules do
			local fn = module.onKill
			if fn then
				safe("onKill", fn, ctx, entity, hit, opts)
			end
		end
	end
end

-- Statuses and deaths --------------------------------------------------------------------------------------------

function TreeHooks.onStatusApplied(entity: any, kind: string, options: { [string]: any }, source: Player?)
	for _, module in modules do
		local fn = module.onStatusApplied
		if fn then
			safe("onStatusApplied", fn, entity, kind, options, source)
		end
	end
end

function TreeHooks.onEnemyDeath(entity: any, position: Vector3?, killer: Player?)
	for _, module in modules do
		local fn = module.onEnemyDeath
		if fn then
			safe("onEnemyDeath", fn, entity, position, killer)
		end
	end
end

function TreeHooks.playerRemoving(player: Player)
	for _, module in modules do
		local fn = module.onPlayerRemoving
		if fn then
			safe("onPlayerRemoving", fn, player)
		end
	end
	states[player] = nil
end

for _, name in MODULE_NAMES do
	local child = script:FindFirstChild(name)
	if child and child:IsA("ModuleScript") then
		local ok, module = pcall(require, child)
		if ok and type(module) == "table" then
			TreeHooks.register(module :: any)
		else
			warn(`TreeHooks: {name} failed to load: {module}`)
		end
	end
end

return TreeHooks
