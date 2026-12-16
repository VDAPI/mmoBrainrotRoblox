--!strict
-- Buffs and debuffs on entities, players and monsters alike (S05). An effect's key is (kind, sourceKey, skillId,
-- category) (S53); applying the same key again refreshes it, and a statBuff merges its stats. How effects of
-- different keys combine (strongest per category, own entries add up, multiplicative damage reduction) is
-- Logic/EffectStack. Ticking effects (bleed, poison, hot) act every second. Players get stat buffs through
-- StatService (modifier source "effects") and damage filtering through ResourceService (invulnerability,
-- damage reduction, absorb shields, mana shield). Monsters read slows/stuns/taunts through the queries below.
-- The model attribute "Effects" ("kind:expiresAt[:value]", one entry per kind, EffectStack.encode) feeds the
-- client icons.
-- S61: the intercept filter (Logic/Intercept, FilterPriority.intercept) runs before the mitigation filter
-- (FilterPriority.mitigation); heals over time and absorb shields on a player in PvP combat are scaled through
-- SetPvpScales (PvpService); a refreshed statBuff with unchanged numbers does not invalidate stats (party auras).
-- S63 (STATY 5): effects from items carry skillId "item" (EffectStack.ITEM); a running effect with maxStacks > 1
-- gains a stack, all stacks share one end time and multiply value and tickAmount (EffectStack.restack). A new,
-- removed or changed effect publishes "Effects" at once; a mere refresh at most once per PUBLISH_INTERVAL. Category
-- reads with the skill / item split go through CategoryValue; every DoT tick of a player on a player is x0.6 once
-- (Apply); the player's walk speed follows SlowFactor (StatService.SetSpeedFactor).
-- S70: Guardian Angel is the filter at FilterPriority.guardianAngel (Logic/Skills.angelSave; AngelSaved after a save);
-- `element` on an effect colours its tick numbers (Brand of Light burns in light).
-- S71: ApplyOptions.onEnd runs once when the effect expires or a shield breaks (tickEntity), with the bearer and the
-- starting value; never on a refresh, Remove, Cleanse, Clear or the bearer's death (Shattering Shield). The function
-- lives only in this server table (the client sees the "Effects" text).
-- Cleric A, Bastion (package E, Logic/Bastion): onEnd also gets the unspent rest (a shield's value at its end, 0 when it
-- broke; Passing Shield); a shield of Data/Skills.BASTION.shields that took a blow lethal without it fires ShieldSaved
-- once per application (Warden); GrowShield adds Living Fortress's overheal to the healer's running shield.
-- Cleric A, Spring (package F, Logic/Spring): an effect keeps its last duration (Stream's refresh and copy); a heal over
-- time applied with `dormant` waits that long before its first tick (Dormant Renew) unless a blow wakes it sooner.
-- S72: Fury of the Berserker (Logic/Fury) is a per-player stack count kept beside the effect list (it has no end time),
-- published as the model attributes "Fury" / "FuryMax" and feeding the stat source "fury"; combat hooks come through
-- SetHookReader (CombatService). The "carnage" effect (own) freezes Fury's decay and raises its gain. The intercept
-- filter applies Martyr (interceptMitigation) and Retribution (interceptThorns) to the moved part.
-- S80: Arcane Charges ("arcaneCharge") and Empowering Invocation ("empowered") are ordinary own entries with stacks
-- (S63 / S76); Stacks reads one, UseStack takes one stack off. Neither is a debuff, so death and Purify keep them
-- (SkillService takes them off on death and out of combat).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local BuffCategories = require(Shared.Data.BuffCategories)
local Combat = require(Shared.Data.Combat)
local Config = require(Shared.Config)
local Damage = require(Shared.Logic.Damage)
local EffectStack = require(Shared.Logic.EffectStack)
local PartyLuck = require(Shared.Logic.PartyLuck)
local Fury = require(Shared.Logic.Fury)
local HealerTrunk = require(Shared.Logic.HealerTrunk)
local HunterScout = require(Shared.Logic.HunterScout)
local Intercept = require(Shared.Logic.Intercept)
local Paths = require(Shared.Data.Paths)
local Bastion = require(Shared.Logic.Bastion)
local SkillData = require(Shared.Data.Skills)
local Spring = require(Shared.Logic.Spring)
local Skills = require(Shared.Logic.Skills)
local Traits = require(Shared.Logic.Traits)
local TreeHooks = require(script.Parent.Parent.Skills.Tree) -- drzewka 2.0
local WarriorHooks = require(Shared.Logic.WarriorHooks)
local WarriorRules = require(Shared.Data.WarriorRules)
local Rng = require(Shared.Logic.Rng)

local Log = require(Shared.Util.Log)
local Signal = require(ReplicatedStorage.Packages.Signal)

local log = Log.new("StatusEffects")

local HOOK_RULES = Paths.HOOK_RULES

local StatusEffectService = {
	Name = "StatusEffectService",
	Deps = { "EntityService", "ResourceService", "StatService", "CharacterService" },
	-- (entity, kind) after an effect was applied or removed.
	Changed = Signal.new(),
	-- (guard: Player, target: Player, moved: number, taken: number, attacker: any?, returned: number?) after a guard
	-- took part of a monster blow aimed at an ally (S61): moved = the part before Martyr and the guard's own
	-- reductions, taken = what got through them, returned = Retribution's damage on the attacker (S72).
	Intercepted = Signal.new(),
	-- S70: (player, caster: Player?) after Guardian Angel left the player at 1 HP.
	AngelSaved = Signal.new(),
	-- Cleric A, Bastion: (player, caster: Player?) after a shield of BASTION.shields took a blow that would have killed
	-- the player without it (once per application).
	ShieldSaved = Signal.new(),
	-- Kapłan A (pakiet C, Logic/Hammer): (entity, source: Player, duration: number) after a player's stun landed that is
	-- not itself a spread copy (CombatService spreads it with the stunSpread hook)
	Stunned = Signal.new(),
}

export type Effect = {
	kind: string,
	source: Player?,
	sourceKey: string, -- "p<userId>" or "env"
	value: number, -- unit x stacks (S63)
	unit: number?, -- S63: value of one stack
	expiresAt: number, -- server time
	tickAmount: number?, -- damage / heal per tick
	nextTick: number?,
	stats: { [string]: number }?, -- statBuff: stat -> value
	pct: boolean?,
	stacks: number?, -- S28: stacking damage over time (Cleave's bleed at level 10)
	skillId: string?, -- S53: skill (or later path node / "item") that applied it; part of the key
	category: string?, -- S53: Data/BuffCategories id; part of the key
	radius: number?, -- S61: intercept: studs the guard may stand from the target (nil = Combat.interceptRadius)
	appliedAt: number, -- server time of the last (re)application; a tie in a category goes to the newer one
	healCut: number?, -- S63: % less healing and shields on this player (Rending Gash, PvP)
	element: string?, -- S70: element of the tick numbers (nil = by kind, DamageText.dotElement)
	initial: number?, -- S71: value at the last (re)application (unit), passed to onEnd
	-- S71: once at expiry / break (see the header); `rest` = the value left (a shield's unspent absorb, 0 when broken)
	onEnd: ((entity: any, initial: number, rest: number) -> ())?,
	saved: boolean?, -- Bastion: this application already fired ShieldSaved
	-- S76 (ROZWOJ 11.4): a poison's breakpoint spread (Contagion count) and a vulnerability's jump (studs), carried to
	-- the copies CombatService makes when the bearer dies
	spread: number?,
	jump: number?,
	-- Cleric A (pakiet M): a vulnerability that counts only for its source's hits (the Slayer's mark, Logic/Mark)
	ownOnly: boolean?,
	-- Cleric A (pakiet F, Logic/Spring): the duration of the last (re)application (Stream refreshes and copies a Renew
	-- with it) and a dormant heal over time's start (Dormant Renew: no tick before it; the bearer's first blow wakes it)
	duration: number?,
	wakeAt: number?,
	-- Kaplan A I2 (Long Streak): seconds Extend added with a cap since the application at `extendedFor` (appliedAt)
	extended: number?,
	extendedFor: number?,
}

local EntityService: any
local ResourceService: any
local StatService: any
local CharacterService: any

-- entity id -> list of effects
local effects: { [string]: { Effect } } = {}

local DEBUFFS = {
	stun = true,
	root = true,
	slow = true,
	freeze = true,
	bleed = true,
	poison = true,
	burn = true, -- adaptive fire skills (S18)
	armorBreak = true,
	vulnerability = true,
	taunt = true,
	misfortune = true, -- S61: the enemy misses regular attacks (category enemyMiss)
	attackSlow = true, -- S63: slower attacks (category enemyAttackSlow)
	weaken = true, -- S63: the bearer deals less (category enemyDamageDown)
	frostbite = true, -- S65: the source's ice: +% damage from that player (SourceValue); lives as long as the slow
	sighted = true, -- S77: Draw a Bead, the source's crit on the bearer (FromSource); never the bearer's stats
	chill = true, -- S141 (Logic/Chill): the source's chill counter (StacksFrom / TakeStacks)
	deepChill = true, -- S141: the source's Deep Chill on a boss: +% damage from that player (SourceValue)
	-- drzewka 2.0 Mag (Runist): fear = disabled like a stun, silence = no skills / abilities, anchor = no dash
	fear = true,
	silence = true,
	anchor = true,
	challenged = true, -- Warrior tree A (Duel, WarriorService): the source's challenged enemy
	exposedCrit = true, -- Kapłan A (pakiet J, Doom): +% crit chance for every attacker's hits on the bearer (Max)
	torment = true, -- Hunter A P4 (Dive's Torment): only its healCut (HealCut), no stats
}
-- S65 kinds without a table entry: nextBasic (one-shot bonus of the next basic attack, Full Draw; only a basic attack
-- consumes it, so it never collides with nextShot), runeSeal (marker of a glowing Runic Seal; CombatService puts it
-- on and takes it off).

-- S63: damage over time; a player's ticks on a player are x Combat.pvp.dot (Apply).
local DOT_KINDS: { [string]: boolean } = { bleed = true, poison = true, burn = true }

local TICK_INTERVAL = 1
-- S63: a refresh that changes nothing but the end publishes "Effects" at most this often (s).
local PUBLISH_INTERVAL = 1

-- S63: publication state per entity id: refresh waiting, last publish (server time), last text per model.
local pending: { [string]: boolean } = {}
local lastPublish: { [string]: number } = {}
local lastEncoded: {
	[string]: { model: Instance, text: string?, sources: string?, from: string?, owners: string? },
} =
	{}

local function forget(id: string)
	effects[id] = nil
	pending[id] = nil
	lastPublish[id] = nil
	lastEncoded[id] = nil
end

local function now(): number
	return Workspace:GetServerTimeNow()
end

-- S63: value categories whose combat value is not simply the strongest entry (skill + item split, a cap): their icon
-- shows StatusEffectService.CategoryValue, the number combat reads.
local COMBINED_CATEGORIES: { [string]: boolean } = {}
for _, category in BuffCategories.list do
	if category.mode == "value" and (category.split or BuffCategories.caps[category.id] ~= nil) then
		COMBINED_CATEGORIES[category.id] = true
	end
end

local function publish(entity: any)
	local model = entity.model
	if not model or not model.Parent then
		return
	end
	local id = entity.id
	local t = now()
	lastPublish[id] = t
	pending[id] = nil
	local list = effects[id]
	local listed: { EffectStack.Listed } = {}
	local sourced: { EffectStack.Sourced } = {}
	local origins: { EffectStack.Origin } = {}
	local owned: { EffectStack.Owned } = {} -- walka-C: who applied what (monsters only)
	local monster = entity.kind == "monster"
	if list then
		local combined: { [string]: number } = {}
		for _, effect in list do
			local value = effect.value
			local categoryId = effect.category
			if categoryId and COMBINED_CATEGORIES[categoryId] then
				local total = combined[categoryId]
				if total == nil then
					total = StatusEffectService.CategoryValue(entity, categoryId)
					combined[categoryId] = total
				end
				value = total
			end
			-- walka-C: the skill splits good kinds into one icon per skill (EffectStack.SPLIT_KINDS)
			table.insert(listed, {
				kind = effect.kind,
				expiresAt = effect.expiresAt,
				value = value,
				stacks = effect.stacks,
				skillId = effect.skillId,
			})
			table.insert(sourced, { kind = effect.kind, expiresAt = effect.expiresAt, skillId = effect.skillId })
			table.insert(origins, {
				kind = effect.kind,
				expiresAt = effect.expiresAt,
				appliedAt = effect.appliedAt,
				sourceKey = effect.sourceKey,
			})
			if monster then
				table.insert(owned, { kind = effect.kind, expiresAt = effect.expiresAt, sourceKey = effect.sourceKey })
			end
		end
	end
	local text = EffectStack.encode(listed, t)
	local sources = EffectStack.encodeSources(sourced, t)
	local from = EffectStack.encodeFrom(origins, t)
	local owners = if monster then EffectStack.encodeOwners(owned, t) else nil
	local last = lastEncoded[id]
	if
		last
		and last.model == model
		and last.text == text
		and last.sources == sources
		and last.from == from
		and last.owners == owners
	then
		return
	end
	lastEncoded[id] = { model = model, text = text, sources = sources, from = from, owners = owners }
	-- HUD R02 efekty: who applied each kind and when, before the list (the icons read both on the list's change)
	model:SetAttribute("EffectFrom", from)
	model:SetAttribute("EffectBy", owners) -- walka-C: the target frame's "mine" (EffectStack.encodeOwners)
	-- owner 2026-12-07: the skills behind the kinds first, so the client's aura picks its look with the new list
	model:SetAttribute("EffectSources", sources)
	model:SetAttribute("Effects", text)
end

-- Kinds that change the player's stats (StatService modifier source) and walk speed.
local STAT_KINDS: { [string]: boolean } = { statBuff = true, attackSlow = true, expired = true, cleanse = true }
local MOVE_KINDS: { [string]: boolean } =
	{ slow = true, root = true, stun = true, freeze = true, fear = true, expired = true, cleanse = true }

local function changed(entity: any, kind: string)
	publish(entity)
	-- "expired": a stat buff may have run out; Invalidate is cheap (batched per frame).
	if entity.kind == "player" and entity.player then
		if STAT_KINDS[kind] then
			StatService.Invalidate(entity.player)
		end
		if MOVE_KINDS[kind] then
			StatService.RefreshWalkSpeed(entity.player)
		end
	end
	if entity.kind == "monster" and entity.monster then
		entity.monster:RefreshSpeed(StatusEffectService.SlowFactor(entity))
	end
	StatusEffectService.Changed:Fire(entity, kind)
end

export type ApplyOptions = {
	duration: number,
	value: number?,
	source: Player?,
	tickAmount: number?,
	stats: { [string]: number }?,
	pct: boolean?,
	-- S28: re-applying from the same source adds a stack (tick amount x stacks) up to this many.
	maxStacks: number?,
	-- S53 (ROZWOJ 7.2): both are part of the key, so effects of different skills (and the caster's own copy vs the
	-- party copy of one skill) never overwrite each other. skillId = skill, path node or "item"; category =
	-- Data/BuffCategories id (nil = own).
	skillId: string?,
	category: string?,
	-- S61: intercept only: studs the guard (source) may stand from the target; nil = Combat.interceptRadius.
	radius: number?,
	healCut: number?, -- S63: % less healing and shields on this player (Rending Gash, PvP)
	notBoss: boolean?, -- S63: bosses and Elite II ignore it; SkillEffect.notBoss (S70) maps here
	accumulate: boolean?, -- S65: a refresh adds the unpaid rest of the running DoT (EffectStack.accumulate)
	element: string?, -- S70: element of the tick numbers (a holy skill's burn shows in light)
	-- S71: called once when this application expires or (a shield) breaks: (bearer entity, starting value, value left:
	-- a shield's unspent rest, 0 when it broke). A refresh replaces it without a call.
	onEnd: ((entity: any, initial: number, rest: number) -> ())?,
	-- S76: starting stacks of a moved poison (the larger of these and the running ones, the later end; EffectStack)
	stacks: number?,
	spread: number?, -- S76: kept on the effect (Effect.spread)
	jump: number?, -- S76: kept on the effect (Effect.jump)
	ownOnly: boolean?, -- Cleric A (pakiet M): kept on the effect (Effect.ownOnly)
	-- Cleric A (pakiet F, Dormant Renew): a heal over time waits this many seconds (no tick, its end later by as much)
	-- unless a blow on the bearer wakes it sooner (Effect.wakeAt)
	dormant: number?,
	spreadCopy: boolean?, -- Kapłan A (pakiet C): a stun spread by stunSpread (never spreads again, no Stunned)
	keepLonger: boolean?, -- a refresh never ends the running effect sooner (EffectStack.restack; Frostbite)
	-- S140 (Logic/Burn): accumulate pays the whole unpaid rest (no maxStacks x total cap): the player's one burn counts
	-- its stacks (maxStacks) but keeps every hit's damage
	uncapped: boolean?,
}

-- S71: runs an effect's end callback once, outside the caller's loop (an error never stops ticking).
local function fireEnd(entity: any, effect: Effect)
	local onEnd = effect.onEnd
	effect.onEnd = nil
	if onEnd then
		task.spawn(onEnd, entity, effect.initial or 0, math.max(0, effect.value)) -- drzewka 2.0: Runist shields read the rest
	end
end

-- S61 (ROZWOJ 7.6): heal and shield multipliers of a player in PvP combat. PvpService sets them in its Init (it
-- depends on this service, so this one cannot require it); 1 until then.
type Scale = (player: Player) -> number
local function one(_player: Player): number
	return 1
end
local healScale: Scale = one
local shieldScale: Scale = one

function StatusEffectService.SetPvpScales(heal: Scale, shield: Scale)
	healScale = heal
	shieldScale = shield
end

-- Effects shortened in PvP (S63: attack slow too, STATY 8).
-- S65: frostbite lives as long as the ice slow that set it, so PvP halves it the same way.
local CROWD_CONTROL: { [string]: boolean } = {
	stun = true,
	root = true,
	slow = true,
	freeze = true,
	attackSlow = true,
	frostbite = true,
	fear = true,
	silence = true,
}

-- S143: what Unstoppable (full Fury) keeps off a player; knockbacks are kept off in Skills/Context.
local UNSTOPPABLE: { [string]: boolean } = { stun = true }

-- Berserker (Infection): the roll of the extra bleed stack.
local berserkerRng = Rng.new()

-- Combat hooks (items and path nodes) read through CombatService.Hook. CombatService.Init sets the reader, so this
-- service never requires CombatService (CombatService depends on it, S53). Default: every hook is 0.
local hookOf: (player: Player, id: string) -> number = function(_player: Player, _id: string): number
	return 0
end

-- Czempion (WarriorService): crowd control filters on players, fn(player, kind, duration (after the PvP rule),
-- options, pvp (the source is another player)) -> the new duration (0 = kept off). None registered = no change.
export type CcFilter = (player: Player, kind: string, duration: number, options: ApplyOptions, pvp: boolean) -> number
local ccFilters: { CcFilter } = {}

function StatusEffectService.RegisterCcFilter(fn: CcFilter)
	table.insert(ccFilters, fn)
end

-- Applies (or refreshes) an effect. True when it was applied; callers may ignore the result.
function StatusEffectService.Apply(entity: any, kind: string, options: ApplyOptions): boolean
	if not entity or options.duration <= 0 then
		return false
	end
	if entity.kind == "monster" and entity.monster and not entity.monster:IsAlive() then
		return false
	end
	if options.notBoss and StatusEffectService.IsBossLike(entity) then
		return false
	end
	-- Invulnerable (or freshly respawned, S22) targets ignore debuffs. S162e: so does an evading monster, and one under
	-- the admin chase test (/chasetest: no slows or roots spoil the measured chase).
	if
		DEBUFFS[kind]
		and (
			StatusEffectService.Has(entity, "invuln")
			or StatusEffectService.Has(entity, "respawnShield")
			or (
				entity.kind == "monster"
				and entity.monster
				and (entity.monster.evading == true or entity.monster.probe ~= nil)
			)
		)
	then
		return false
	end
	-- S143 (Unstoppable): a player at full Fury with the unstoppable hook shrugs off stuns
	if
		UNSTOPPABLE[kind]
		and entity.kind == "player"
		and entity.player
		and StatusEffectService.Unstoppable(entity.player)
	then
		return false
	end
	local duration = options.duration
	local tickAmount = options.tickAmount
	-- owner 2026-12-11: stuns from players last Config.BossStunMultiplier as long on bosses and Elite II
	if kind == "stun" and options.source ~= nil and StatusEffectService.IsBossLike(entity) then
		duration = Traits.bossStun(duration)
	end
	if entity.kind == "player" and options.source and options.source ~= entity.player then
		-- Taunt only works on monsters; crowd control from players is shorter on players (S10).
		if kind == "taunt" then
			return false
		end
		if CROWD_CONTROL[kind] then
			duration *= Config.PvpCcMultiplier
		end
		-- S63 (STATY 8, owner answer 18): the only place where a player's damage over time on a player gets x0.6
		-- (items and skills); the bases computed elsewhere never contain Combat.pvpModifier.
		if tickAmount and DOT_KINDS[kind] then
			tickAmount = Traits.pvpTick(tickAmount)
		end
	end
	-- Czempion (WarriorService): the player's own rules on crowd control (Will to Fight, Unbending, immunity windows,
	-- Shield Reflect) after the PvP rule; a filter returning 0 keeps the effect off
	if #ccFilters > 0 and CROWD_CONTROL[kind] and entity.kind == "player" and entity.player then
		if options.source ~= entity.player then
			local pvp = options.source ~= nil
			for _, filter in ccFilters do
				duration = filter(entity.player, kind, duration, options, pvp)
			end
			if duration <= 0 then
				return false
			end
		end
	end
	-- Warrior tree A (Data/WarriorRules.bleedStacks): the source's bleedStacks hook lets its bleeds stack instead of
	-- refreshing
	local maxStacks = options.maxStacks
	local ownStacks = options.maxStacks
	if kind == "bleed" and options.source then
		local stackHook = hookOf(options.source, "bleedStacks")
		if stackHook > 0 then
			maxStacks = WarriorHooks.bleedMaxStacks(maxStacks, stackHook, WarriorRules.bleedStacks.max)
		end
		-- Berserker (Rending Cuts, bleedDuration): every bleed of the source lasts the hook's seconds longer
		local longer = hookOf(options.source, "bleedDuration")
		if longer > 0 then
			duration += longer
		end
	end
	local list = effects[entity.id]
	if not list then
		list = {}
		effects[entity.id] = list
	end
	local sourceKey = if options.source then `p{options.source.UserId}` else "env"
	local t = now()
	local effect: Effect? = nil
	for _, existing in list do
		if EffectStack.sameKey(existing, kind, sourceKey, options.skillId, options.category) then
			effect = existing
			break
		end
	end
	if not effect then
		local created: Effect = {
			kind = kind,
			source = options.source,
			sourceKey = sourceKey,
			value = 0,
			expiresAt = 0,
			skillId = options.skillId,
			category = options.category,
			appliedAt = t,
		}
		effect = created
		table.insert(list, created)
	end
	local e = effect :: Effect
	-- Berserker (Bloodbath + Infection, bleedExtraChance): one stack over the bleedStacks limit, its step by chance
	if kind == "bleed" and options.source then
		local stackHook = hookOf(options.source, "bleedStacks")
		local extra = if stackHook > 0 then hookOf(options.source, "bleedExtraChance") else 0
		if extra > 0 then
			local current = if e.expiresAt > t then e.stacks or 1 else 0
			maxStacks = WarriorHooks.bleedLimit(
				ownStacks,
				stackHook,
				extra,
				berserkerRng:next(),
				current,
				WarriorRules.bleedStacks.max
			)
		end
	end
	local unit = options.value or 0
	-- Hunter A P6d (Logic/HunterScout): Harass, the source's slows are stronger (hook 0 = as before)
	if kind == "slow" and options.source then
		unit = HunterScout.slow(unit, hookOf(options.source, "harass"))
	end
	if kind == "shield" and entity.kind == "player" and entity.player then
		unit *= shieldScale(entity.player)
	end
	local running = e.expiresAt > t
	if not running then
		-- S71: an ended (expired or broken) entry the tick has not swept yet ends now, before it is reused
		fireEnd(entity, e)
	end
	e.onEnd = options.onEnd
	e.initial = unit
	e.saved = nil
	-- S65: the running schedule before restack, for accumulate.
	local schedule: EffectStack.Running? = if running
			and e.tickAmount
			and e.nextTick
		then { tickAmount = e.tickAmount :: number, nextTick = e.nextTick :: number, expiresAt = e.expiresAt }
		else nil
	local old: EffectStack.Stack? = if running
		then {
			stacks = e.stacks or 1,
			value = e.value,
			tickAmount = e.tickAmount,
			expiresAt = e.expiresAt,
			nextTick = e.nextTick,
		}
		else nil
	local state = EffectStack.restack(old, {
		unit = unit,
		tickUnit = tickAmount,
		maxStacks = maxStacks,
		duration = duration,
		now = t,
		tickInterval = TICK_INTERVAL,
		stacks = options.stacks,
		keepLonger = options.keepLonger,
	})
	-- S63: anything the icons or the stats see changed (S61: party auras refresh every second with the same numbers).
	local structural = not running
		or (e.stacks or 1) ~= state.stacks
		or e.value ~= state.value
		or (e.pct == true) ~= (options.pct == true)
		or not EffectStack.sameStats(e.stats, options.stats)
		or e.healCut ~= options.healCut
	e.stacks = state.stacks
	e.unit = unit
	e.value = state.value
	e.radius = options.radius
	e.tickAmount = state.tickAmount
	e.nextTick = state.nextTick
	if options.accumulate and tickAmount then
		-- S65 (ROZWOJ 7.2): the tick comes only from accumulate (stacks x tick would count earlier hits twice).
		local total = tickAmount * EffectStack.ticksBetween(t + TICK_INTERVAL, t + duration, TICK_INTERVAL)
		local limitStacks = maxStacks or 1
		e.tickAmount, e.nextTick = EffectStack.accumulate(schedule, {
			total = total,
			limit = if limitStacks > 1 and not options.uncapped then limitStacks else nil,
			duration = duration,
			now = t,
			interval = TICK_INTERVAL,
		})
	end
	e.healCut = options.healCut
	e.element = options.element
	e.spread = options.spread
	e.jump = options.jump
	e.ownOnly = options.ownOnly
	if kind == "statBuff" then
		-- Same key: the stats merge (Battle Cry's attack + its breakpoint's armor), the later end wins.
		local timed: EffectStack.Timed? = if running
			then { stats = e.stats, pct = e.pct, expiresAt = e.expiresAt }
			else nil
		e.stats, e.expiresAt =
			EffectStack.merge(timed, { stats = options.stats, pct = options.pct, expiresAt = state.expiresAt }, t)
	else
		e.expiresAt = state.expiresAt
		e.stats = options.stats
	end
	e.pct = options.pct
	e.appliedAt = t
	-- Cleric A (F): the full duration kept for a refresh / copy; Dormant Renew shifts the first tick and the end
	e.duration = duration
	e.wakeAt = nil
	local dormant = options.dormant
	if dormant and dormant > 0 and e.tickAmount and e.nextTick then
		e.wakeAt = t + dormant
		e.nextTick = (e.nextTick :: number) + dormant
		e.expiresAt += dormant
	end
	if structural then
		changed(entity, kind)
	else
		pending[entity.id] = true
	end
	local source = options.source
	if kind == "stun" and source and not options.spreadCopy then
		StatusEffectService.Stunned:Fire(entity, source, options.duration)
	end
	TreeHooks.onStatusApplied(entity, kind, options :: any, source) -- drzewka 2.0
	return true
end

-- S79: with `skillId` only the entries of that skill (Master Mind's channel guard); without it every entry of the kind.
function StatusEffectService.Remove(entity: any, kind: string, skillId: string?)
	local list = entity and effects[entity.id]
	if not list then
		return
	end
	local removed = false
	for i = #list, 1, -1 do
		if list[i].kind == kind and (skillId == nil or list[i].skillId == skillId) then
			table.remove(list, i)
			removed = true
		end
	end
	if removed then
		changed(entity, kind)
	end
end

-- S73 extendOnKill: every running effect on `entity` that `source` applied with `skillId` lasts `seconds` longer.
-- Stats do not change, so only the icons are refreshed (pending, like a plain refresh). True when one was extended.
-- Kaplan A I2 (Long Streak): with `cap` each application gains at most `cap` s in total (Logic/PartyLuck.extendBy;
-- a reapplication starts from nothing).
function StatusEffectService.Extend(
	entity: any,
	source: Player,
	skillId: string,
	seconds: number,
	cap: number?
): boolean
	local list = entity and effects[entity.id]
	if not list or seconds <= 0 then
		return false
	end
	local sourceKey = `p{source.UserId}`
	local t = now()
	local extended = false
	for _, effect in list do
		if effect.sourceKey == sourceKey and effect.skillId == skillId and effect.expiresAt > t then
			local add = seconds
			if cap then
				if effect.extendedFor ~= effect.appliedAt then
					effect.extended = 0
					effect.extendedFor = effect.appliedAt
				end
				add = PartyLuck.extendBy(effect.extended or 0, { seconds = seconds, max = cap })
				effect.extended = (effect.extended or 0) + add
			end
			if add > 0 then
				effect.expiresAt += add
				extended = true
			end
		end
	end
	if extended then
		pending[entity.id] = true
	end
	return extended
end

local function active(entity: any, kind: string): { Effect }
	local result = {}
	local list = entity and effects[entity.id]
	if list then
		local t = now()
		for _, effect in list do
			if effect.kind == kind and effect.expiresAt > t then
				table.insert(result, effect)
			end
		end
	end
	return result
end

function StatusEffectService.Has(entity: any, kind: string): boolean
	return #active(entity, kind) > 0
end

-- Cleric A, Living Fortress (Logic/Bastion.fortressGrow): adds up to `amount` to the running shield of BASTION.shields
-- that `source` put on `entity`, never above `capPct` % of the bearer's max HP. Returns the amount added.
function StatusEffectService.GrowShield(entity: any, source: Player, amount: number, capPct: number): number
	if not entity or entity.kind ~= "player" or not entity.player then
		return 0
	end
	local maxHp = StatService.GetValue(entity.player, "maxHp")
	for _, effect in active(entity, "shield") do
		local skillId = effect.skillId
		if effect.source == source and skillId ~= nil and SkillData.BASTION.shields[skillId] then
			local added = Bastion.fortressGrow(effect.value, amount, maxHp, capPct)
			if added > 0 then
				effect.value += added
				changed(entity, "shield")
			end
			return added
		end
	end
	return 0
end

-- Cleric A (pakiet F): the active effect of `kind` that `player` applied with `skillId` (Stream finds the Renew).
function StatusEffectService.FromSkill(entity: any, kind: string, player: Player, skillId: string): Effect?
	for _, effect in active(entity, kind) do
		if effect.source == player and effect.skillId == skillId then
			return effect
		end
	end
	return nil
end

-- Cleric A (pakiet F, Dormant Renew): a blow on the bearer wakes its dormant heals over time (Logic/Spring.wake).
local function wakeDormant(entity: any)
	local t = now()
	local woke = false
	for _, effect in active(entity, "hot") do
		local wakeAt = effect.wakeAt
		if wakeAt and effect.nextTick then
			if wakeAt > t then
				effect.nextTick, effect.expiresAt = Spring.wake(wakeAt, effect.nextTick :: number, effect.expiresAt, t)
				woke = true
			end
			effect.wakeAt = nil
		end
	end
	if woke then
		changed(entity, "hot")
	end
end

-- S77: the active effect of `kind` on `entity` that `player` applied (the longest one when there are several).
function StatusEffectService.FromSource(entity: any, kind: string, player: Player): Effect?
	local best: Effect? = nil
	for _, effect in active(entity, kind) do
		if effect.source == player and (best == nil or effect.expiresAt > best.expiresAt) then
			best = effect
		end
	end
	return best
end

-- S76 (Toxicologist, poisonedGuard): an active effect of `kind` on `entity` that `player` applied.
function StatusEffectService.HasFrom(entity: any, kind: string, player: Player): boolean
	return StatusEffectService.FromSource(entity, kind, player) ~= nil
end

-- Kaplan A I2 (Shared Chance): `entity` has a running effect of any kind that `player` applied with `skillId`.
function StatusEffectService.HasSkillFrom(entity: any, player: Player, skillId: string): boolean
	local list = entity and effects[entity.id]
	if not list then
		return false
	end
	local t = now()
	for _, effect in list do
		if effect.source == player and effect.skillId == skillId and effect.expiresAt > t then
			return true
		end
	end
	return false
end

-- S76: copies of the active effects of `entity` (read before it is unregistered: poison spread, mark jump).
function StatusEffectService.Snapshot(entity: any): { Effect }
	local out: { Effect } = {}
	local list = entity and effects[entity.id]
	if list then
		local t = now()
		for _, effect in list do
			if effect.expiresAt > t then
				table.insert(out, table.clone(effect))
			end
		end
	end
	return out
end

-- Strongest value of an effect kind (e.g. the biggest slow). slow and vulnerability each belong to one category
-- (enemySlow, enemyWeak) and manaShield has a single own source, so the biggest value is exactly what
-- Logic/EffectStack would pick; damageReduction needs the full rule (damageFilter), and since S63 armorBreak,
-- weaken and attackSlow are read through CategoryValue (skill + item split, caps).
function StatusEffectService.Max(entity: any, kind: string): number
	local best = 0
	for _, effect in active(entity, kind) do
		best = math.max(best, effect.value)
	end
	return best
end

-- Cleric A (pakiet M): the strongest vulnerability on `entity` for hits of `player`: an ownOnly one (the Slayer's
-- mark) counts only for its source.
function StatusEffectService.VulnerabilityFor(entity: any, player: Player): number
	local best = 0
	for _, effect in active(entity, "vulnerability") do
		if not effect.ownOnly or effect.source == player then
			best = math.max(best, effect.value)
		end
	end
	return best
end

-- Cleric A (pakiet M): the running entries of `kind` themselves (not copies): Logic/Mark reads them and CombatService
-- arms a mark's jump on its entry.
function StatusEffectService.Active(entity: any, kind: string): { Effect }
	return active(entity, kind)
end

-- S80 (ROZWOJ 12.5): stacks, end and the value of one stack of the running entry of `kind` with the most stacks
-- (Arcane Charges, empowered); 0, 0, 0 without one. One stack's value, since `value` is unit x stacks (S63).
function StatusEffectService.Stacks(entity: any, kind: string): (number, number, number)
	local best: Effect? = nil
	for _, effect in active(entity, kind) do
		if best == nil or (effect.stacks or 1) > (best.stacks or 1) then
			best = effect
		end
	end
	if not best then
		return 0, 0, 0
	end
	local stacks = best.stacks or 1
	local unit = if best.unit ~= nil then best.unit else best.value / stacks
	return stacks, best.expiresAt, unit
end

-- S140 (Logic/Burn): stacks of the running entry of `kind` that `player` applied with `skillId` (0 without one).
function StatusEffectService.StacksFrom(entity: any, kind: string, player: Player, skillId: string?): number
	local sourceKey = `p{player.UserId}`
	for _, effect in active(entity, kind) do
		if effect.sourceKey == sourceKey and effect.skillId == skillId then
			return effect.stacks or 1
		end
	end
	return 0
end

-- S144 (Logic/Crossbow, the Executioner's Bolt): the stacks of every running entry of `kind` that `player` applied (a
-- poison of Venom Arrow, the traps, Toxic Tips and the items each counts its own stacks).
function StatusEffectService.StacksBy(entity: any, kind: string, player: Player): number
	local sourceKey = `p{player.UserId}`
	local total = 0
	for _, effect in active(entity, kind) do
		if effect.sourceKey == sourceKey then
			total += effect.stacks or 1
		end
	end
	return total
end

-- S140 (Combustion): removes that entry and returns its stacks (0 without one); the unpaid ticks are gone.
function StatusEffectService.TakeStacks(entity: any, kind: string, player: Player, skillId: string?): number
	local list = entity and effects[entity.id]
	if not list then
		return 0
	end
	local sourceKey = `p{player.UserId}`
	local t = now()
	for i, effect in list do
		if
			effect.kind == kind
			and effect.sourceKey == sourceKey
			and effect.skillId == skillId
			and effect.expiresAt > t
		then
			table.remove(list, i)
			changed(entity, kind)
			return effect.stacks or 1
		end
	end
	return 0
end

-- Warrior tree A (Bleed Burst, Logic/WarriorHooks.restOf): removes every running entry of `kind` that `player`
-- applied and returns the unpaid rest of their ticks (0 without one).
function StatusEffectService.DrainDot(entity: any, kind: string, player: Player): number
	local list = entity and effects[entity.id]
	if not list then
		return 0
	end
	local sourceKey = `p{player.UserId}`
	local t = now()
	local rest = 0
	local removed = false
	for i = #list, 1, -1 do
		local effect = list[i]
		if effect.kind == kind and effect.sourceKey == sourceKey and effect.expiresAt > t then
			if effect.tickAmount and effect.nextTick then
				rest += WarriorHooks.restOf(effect.tickAmount, effect.nextTick, effect.expiresAt, TICK_INTERVAL)
			end
			table.remove(list, i)
			removed = true
		end
	end
	if removed then
		changed(entity, kind)
	end
	return rest
end

-- S80: takes one stack off the running entry of `kind` with the most stacks and returns one stack's value; the last
-- stack removes the entry. The icons see the change at once (S63).
function StatusEffectService.UseStack(entity: any, kind: string): number?
	local best: Effect? = nil
	for _, effect in active(entity, kind) do
		if best == nil or (effect.stacks or 1) > (best.stacks or 1) then
			best = effect
		end
	end
	if not best then
		return nil
	end
	local e = best :: Effect
	local stacks = e.stacks or 1
	local unit = if e.unit ~= nil then e.unit else e.value / stacks
	if stacks <= 1 then
		local list = effects[entity.id]
		local index = list and table.find(list, e)
		if list and index then
			table.remove(list, index)
		end
	else
		e.stacks = stacks - 1
		e.unit = unit
		e.value = unit * (stacks - 1)
	end
	changed(entity, kind)
	return unit
end

-- S63 (STATY 5): working value of a "value" category (Data/BuffCategories) on the entity: EffectStack.value over the
-- active effects of the category's kind (split categories: strongest skill + strongest item). Unknown id: 0.
function StatusEffectService.CategoryValue(entity: any, categoryId: string): number
	local category = BuffCategories.get(categoryId)
	local kind = category and category.kind
	if not kind then
		return 0
	end
	local entries: { EffectStack.Entry } = {}
	for _, effect in active(entity, kind) do
		if effect.category == categoryId then
			table.insert(entries, {
				category = categoryId,
				value = effect.value,
				at = effect.appliedAt,
				item = effect.skillId == EffectStack.ITEM,
			})
		end
	end
	return EffectStack.value(entries, categoryId)
end

-- S63 (STATY 8): armour break on a player: only the item part, at most Combat.pvp.armorBreakStacks stacks (skills
-- never break the armour of players).
function StatusEffectService.PvpArmorBreak(entity: any): number
	local best = 0
	for _, effect in active(entity, "armorBreak") do
		if effect.skillId == EffectStack.ITEM then
			best = math.max(best, Damage.pvpArmorBreak(effect.unit or 0, effect.stacks or 1))
		end
	end
	return best
end

-- S65: the biggest value of the active effects of `kind` that `player` applied (Frostbite), 0 without one.
function StatusEffectService.SourceValue(entity: any, kind: string, player: Player): number
	local best = 0
	for _, effect in active(entity, kind) do
		if effect.source == player then
			best = math.max(best, effect.value)
		end
	end
	return best
end

-- S63: % less healing and shields on a player (strongest, no sum).
function StatusEffectService.HealCut(player: Player): number
	local entity = EntityService.GetPlayerEntity(player)
	local list = entity and effects[entity.id]
	local best = 0
	if list then
		local t = now()
		for _, effect in list do
			if effect.healCut and effect.expiresAt > t then
				best = math.max(best, effect.healCut)
			end
		end
	end
	return best
end

-- S63: bosses and Elite II (not boss helpers, not players).
function StatusEffectService.IsBossLike(entity: any): boolean
	if not entity or entity.kind ~= "monster" or not entity.monster then
		return false
	end
	local monster = entity.monster
	if monster.summoned then
		return false
	end
	return monster.isBoss == true or monster.variant == "boss" or monster.variant == "elite2"
end

-- Removes the effect and returns its value (one-shot effects: nextShot, guaranteedCrit).
function StatusEffectService.Consume(entity: any, kind: string): number?
	local list = active(entity, kind)
	if #list == 0 then
		return nil
	end
	local value = list[1].value
	StatusEffectService.Remove(entity, kind)
	return value
end

function StatusEffectService.IsDisabled(entity: any): boolean
	return StatusEffectService.Has(entity, "stun")
		or StatusEffectService.Has(entity, "freeze")
		or StatusEffectService.Has(entity, "fear") -- drzewka 2.0 Mag (Runist's Rune Circle, fire)
end

function StatusEffectService.IsRooted(entity: any): boolean
	return StatusEffectService.IsDisabled(entity) or StatusEffectService.Has(entity, "root")
end

function StatusEffectService.SlowFactor(entity: any): number
	if StatusEffectService.IsRooted(entity) then
		return 0
	end
	return math.clamp(1 - StatusEffectService.Max(entity, "slow") / 100, 0.2, 1)
end

-- Player who taunted this monster most recently (still active), or nil.
function StatusEffectService.Taunter(entity: any): Player?
	local best: Effect? = nil
	for _, effect in active(entity, "taunt") do
		if effect.source and (best == nil or effect.expiresAt > best.expiresAt) then
			best = effect
		end
	end
	return if best then best.source else nil
end

-- Removes every harmful effect (Purify).
-- Removes the harmful effects of `entity`; Cleric A G1 (Clean Touch, bp.cleanse = n): `limit` takes at most that many,
-- the ones with the most time left (Logic/HealerTrunk.cleansePick). Nothing removed = nothing published.
function StatusEffectService.Cleanse(entity: any, limit: number?)
	local list = entity and effects[entity.id]
	if not list then
		return
	end
	local t = now()
	local entries: { HealerTrunk.Entry } = {}
	for _, effect in list do
		table.insert(entries, {
			harmful = DEBUFFS[effect.kind] == true and (limit == nil or effect.expiresAt > t),
			expiresAt = effect.expiresAt,
			appliedAt = effect.appliedAt,
		})
	end
	local picked = HealerTrunk.cleansePick(entries, limit)
	if #picked == 0 and limit ~= nil then
		return
	end
	for _, i in picked do
		table.remove(list, i)
	end
	changed(entity, "cleanse")
end

function StatusEffectService.Clear(entity: any)
	if entity and effects[entity.id] then
		effects[entity.id] = nil
		publish(entity)
		forget(entity.id)
		if entity.kind == "player" and entity.player then
			StatService.Invalidate(entity.player)
			StatService.RefreshWalkSpeed(entity.player)
		end
	end
end

-- Player helpers -------------------------------------------------------------------------------------------

local function playerEntity(player: Player): any
	return EntityService.GetPlayerEntity(player)
end

function StatusEffectService.PlayerHas(player: Player, kind: string): boolean
	local entity = playerEntity(player)
	return entity ~= nil and StatusEffectService.Has(entity, kind)
end

-- Respawn protection (S22, DESIGN §3.4): no damage, no debuffs, monsters ignore the player, no PvP against
-- them. Any attack of the player ends it (BreakRespawnShield).
function StatusEffectService.ApplyRespawnShield(player: Player, seconds: number?)
	local entity = playerEntity(player)
	if entity then
		StatusEffectService.Apply(entity, "respawnShield", { duration = seconds or Config.RespawnShieldSeconds })
	end
end

-- Ends the respawn protection: the player attacked (basic attack, offensive skill, PvP). True when it had one.
function StatusEffectService.BreakRespawnShield(player: Player): boolean
	local entity = playerEntity(player)
	if entity and StatusEffectService.Has(entity, "respawnShield") then
		StatusEffectService.Remove(entity, "respawnShield")
		return true
	end
	return false
end

-- Death clears harmful effects (DoTs, slows, ...); buffs from blessings and skills stay (S22). S71: the end callbacks
-- of the remaining effects are dropped (a shield on a dead bearer never bursts).
function StatusEffectService.CleanseOnDeath(player: Player)
	local entity = playerEntity(player)
	if entity then
		StatusEffectService.Cleanse(entity)
		local list: { Effect } = effects[entity.id] or {}
		for _, effect in list do
			effect.onEnd = nil
		end
	end
end

function StatusEffectService.SetHookReader(reader: (player: Player, id: string) -> number)
	hookOf = reader
end

-- Fury (S72, ROZWOJ 10.4) -----------------------------------------------------------------------------------

local fury: { [Player]: Fury.State } = {}
-- Last published "Fury" / "FuryMax" attributes per player (written only on change).
local furyShown: { [Player]: { model: Instance, stacks: number, max: number } } = {}

-- Fury cap of a player: the furyMax hook (Rage and the Berserker's nodes), at most HOOK_RULES.fury.maxStacks; S143:
-- only with Rage (the rage hook, Logic/Fury.cap); 0 = no Fury.
function StatusEffectService.FuryMax(player: Player): number
	return Fury.cap(
		hookOf(player, "furyMax"),
		hookOf(player, "rage"),
		HOOK_RULES.fury.maxStacks,
		hookOf(player, "furyAny")
	)
end

function StatusEffectService.FuryStacks(player: Player): number
	local state = fury[player]
	return if state then state.stacks else 0
end

-- Keeps the state (nil clears it), publishes the attributes and refreshes the stats that read Fury.
local function store(player: Player, state: Fury.State?)
	local before = StatusEffectService.FuryStacks(player)
	local slots: { [Player]: Fury.State? } = fury
	slots[player] = state
	local stacks = if state then state.stacks else 0
	local max = if state then StatusEffectService.FuryMax(player) else 0
	local entity = playerEntity(player)
	local model = entity and entity.model
	if model and model.Parent then
		local shown = furyShown[player]
		if not shown or shown.model ~= model or shown.stacks ~= stacks or shown.max ~= max then
			furyShown[player] = { model = model, stacks = stacks, max = max }
			model:SetAttribute("Fury", if stacks > 0 then stacks else nil)
			model:SetAttribute("FuryMax", if max > 0 then max else nil)
		end
	end
	if stacks ~= before and (hookOf(player, "furySpeed") > 0 or hookOf(player, "furyLifesteal") > 0) then
		StatService.InvalidateThrottled(player, HOOK_RULES.fury.statInterval)
	end
end

-- One hit of the player that dealt damage (CombatService.DealDamage). Carnage adds HOOK_RULES.carnage.furyGain; S143:
-- `skillGain` = the hitting skill's furyGain (Brutal Strike 2), the larger one counts (Logic/Fury.hitGain).
function StatusEffectService.AddFury(player: Player, skillGain: number?)
	local max = StatusEffectService.FuryMax(player)
	if max <= 0 then
		if fury[player] then
			store(player, nil)
		end
		return
	end
	local carnage = StatusEffectService.PlayerHas(player, "carnage")
	local amount = Fury.hitGain(skillGain, carnage, HOOK_RULES.carnage.furyGain)
	store(player, Fury.gain(fury[player] or Fury.new(), os.clock(), max, amount, HOOK_RULES.fury))
end

-- S143 (Unstoppable, DESIGN-18 §6.2): at full Fury the unstoppable hook keeps stuns (Apply) and knockbacks
-- (Skills/Context) off the player.
function StatusEffectService.Unstoppable(player: Player): boolean
	-- Strażnik (Warrior tree A, Unyielding): no stuns or knockbacks while the player's own Last Bastion runs
	if hookOf(player, "bastionUnyielding") > 0 then
		local entity = playerEntity(player)
		if entity and StatusEffectService.HasSkillFrom(entity, player, WarriorRules.unyielding.skill) then
			return true
		end
	end
	local hook = hookOf(player, "unstoppable")
	if hook <= 0 then
		return false
	end
	return Fury.unstoppable(hook, StatusEffectService.FuryStacks(player), StatusEffectService.FuryMax(player))
end

-- Spends every stack and returns how many (furyConsume, S73).
function StatusEffectService.ConsumeFury(player: Player): number
	local state = fury[player]
	if not state then
		return 0
	end
	local spent, count = Fury.consume(state)
	store(player, spent)
	return count
end

-- Sets the stacks, clamped to FuryMax (furyRestore after Carnage, S75).
function StatusEffectService.SetFury(player: Player, stacks: number)
	local max = StatusEffectService.FuryMax(player)
	if max <= 0 then
		if fury[player] then
			store(player, nil)
		end
		return
	end
	store(player, Fury.set(fury[player] or Fury.new(), os.clock(), stacks, max))
end

-- Berserker (Eternal Whirl): fn(player) -> true holds that player's Fury (no decay) this pass; WarriorService.
local furyHolds: { (player: Player) -> boolean } = {}

function StatusEffectService.RegisterFuryHold(fn: (player: Player) -> boolean)
	table.insert(furyHolds, fn)
end

-- Berserker (Wide Swing, Blood Wave, Bloodbath): `amount` Fury at once (no gain throttle), up to FuryMax; the decay
-- clock restarts. Nothing without Fury.
function StatusEffectService.GrantFury(player: Player, amount: number)
	if amount <= 0 then
		return
	end
	local max = StatusEffectService.FuryMax(player)
	if max <= 0 then
		return
	end
	local state = fury[player] or Fury.new()
	store(player, Fury.set(state, os.clock(), state.stacks + amount, max))
end

-- Berserker (Bloodbath's drawback, healTakenPenalty - healTakenRelief): the share of other heals the player still
-- gets (PvpService.HealScale: skill heals and heals over time; PotionService: HP potions). Life steal, kill heals and
-- the Berserker's own burst heal stay whole. 1 without the hook.
function StatusEffectService.HealTakenMul(player: Player): number
	local pct = WarriorHooks.healTakenPct(hookOf(player, "healTakenPenalty"), hookOf(player, "healTakenRelief"))
	return 1 - pct / 100
end

-- Decay of every player's Fury (one pass of the Heartbeat loop). Changes are written after the loop.
local function stepFury()
	local changes: { { player: Player, state: Fury.State? } } = {}
	local clock = os.clock()
	for player, state in fury do
		local ok, err = pcall(function()
			local max = StatusEffectService.FuryMax(player)
			local inCombat = ResourceService.InCombat(player) and not ResourceService.IsDead(player)
			local frozen = StatusEffectService.PlayerHas(player, "carnage")
			-- Berserker: Eternal Whirl holds Fury (furyHold, WarriorService), Amok delays its decay (furyDecay)
			if not frozen then
				for _, holds in furyHolds do
					if holds(player) then
						frozen = true
						break
					end
				end
			end
			local rules = WarriorHooks.furyRules(HOOK_RULES.fury, hookOf(player, "furyDecay"))
			local nextState = Fury.step(state, clock, max, inCombat, frozen, rules)
			if max <= 0 or (not inCombat and nextState.stacks == 0) then
				table.insert(changes, { player = player, state = nil })
			else
				table.insert(changes, { player = player, state = nextState })
			end
		end)
		if not ok then
			log:error("fury failed for %s: %s", player.Name, tostring(err))
		end
	end
	for _, change in changes do
		store(change.player, change.state)
	end
end

local function forgetFury(player: Player)
	fury[player] = nil
	furyShown[player] = nil
end

-- StatService modifier source "fury" (ROZWOJ 10.4): furySpeed % attack speed and furyLifesteal points of life steal
-- per stack. The life steal cap (Data/Stats, 15) still applies.
type Source = { key: string, flat: { [string]: number }?, pct: { [string]: number }? }

local function furySource(player: Player): Source?
	local stacks = StatusEffectService.FuryStacks(player)
	if stacks <= 0 then
		return nil
	end
	local speed = hookOf(player, "furySpeed")
	local steal = hookOf(player, "furyLifesteal")
	if speed <= 0 and steal <= 0 then
		return nil
	end
	return {
		key = "source.fury",
		pct = if speed > 0 then { atkSpeed = stacks * speed } else nil,
		flat = if steal > 0 then { lifesteal = stacks * steal } else nil,
	}
end

-- StatService modifier source: active stat buffs on a player.

local function modifierSource(player: Player): Source?
	local entity = playerEntity(player)
	if not entity then
		return nil
	end
	local entries: { EffectStack.Entry } = {}
	for _, effect in active(entity, "statBuff") do
		table.insert(
			entries,
			{ category = effect.category, stats = effect.stats, pct = effect.pct, at = effect.appliedAt }
		)
	end
	local flat, pct = EffectStack.stats(entries)
	-- S63 (STATY 5): attack slow is negative attack speed (percentage points of the attack speed multiplier).
	local attackSlow = StatusEffectService.CategoryValue(entity, "enemyAttackSlow")
	if attackSlow > 0 then
		flat.atkSpeed = (flat.atkSpeed or 0) - attackSlow
	end
	if next(flat) == nil and next(pct) == nil then
		return nil
	end
	return { key = "source.effects", flat = flat, pct = pct }
end

-- Extra own damage-reduction entries (ROZWOJ 7.1). CombatService registers the "lastStand" hook here in its
-- Init, so this service never requires CombatService (which depends on it).
-- S76: `attacker` is the damage filter's fourth argument (S61: Monster for "monster", Player for "pvp").
export type ReductionProvider = (player: Player, source: string, attacker: any?) -> number

local reductionProviders: { ReductionProvider } = {}

function StatusEffectService.RegisterReductionProvider(provider: ReductionProvider)
	table.insert(reductionProviders, provider)
end

-- Warrior tree A (Arena Law, Ward): % more damage taken, same arguments as a ReductionProvider; the sum multiplies the
-- blow after the reductions (before shields).
local amplifiers: { ReductionProvider } = {}

function StatusEffectService.RegisterAmplifier(provider: ReductionProvider)
	table.insert(amplifiers, provider)
end

-- ResourceService damage filter: invulnerability, damage reduction (Logic/EffectStack: multiplicative, capped),
-- absorb shields, mana shield.
local function damageFilter(player: Player, amount: number, source: string, attacker: any?): number
	local entity = playerEntity(player)
	if not entity then
		return amount
	end
	if StatusEffectService.Has(entity, "invuln") or StatusEffectService.Has(entity, "respawnShield") then
		return 0
	end
	if amount > 0 then
		wakeDormant(entity) -- Cleric A (F): Dormant Renew starts at the first blow
	end
	local entries: { EffectStack.Entry } = {}
	for _, effect in active(entity, "damageReduction") do
		table.insert(entries, { category = effect.category, value = effect.value, at = effect.appliedAt })
	end
	for _, provider in reductionProviders do
		local r = provider(player, source, attacker)

		if r > 0 then
			table.insert(entries, { category = "own", value = r, at = 0 })
		end
	end
	local reduction = EffectStack.reduction(entries)
	if reduction > 0 then
		amount *= 1 - reduction / 100
	end
	local more = 0
	for _, provider in amplifiers do
		more += math.max(0, provider(player, source, attacker))
	end
	if more > 0 then
		amount *= 1 + more / 100
	end
	-- Absorb shields soak damage first.
	local unshielded = amount
	local saver: Effect? = nil -- Bastion (Warden): the first shield of BASTION.shields that took part of this blow
	for _, shield in active(entity, "shield") do
		if amount <= 0 then
			break
		end
		local absorbed = math.min(shield.value, amount)
		shield.value -= absorbed
		amount -= absorbed
		if absorbed > 0 then
			ResourceService.ShieldAbsorbed(player, absorbed, shield.source)
			local skillId = shield.skillId
			if saver == nil and skillId ~= nil and SkillData.BASTION.shields[skillId] then
				saver = shield
			end
		end
		if shield.value <= 0 then
			shield.expiresAt = 0
		end
	end
	if saver and not saver.saved and Bastion.lethalSaved(ResourceService.Get(player), unshielded, amount) then
		saver.saved = true
		StatusEffectService.ShieldSaved:Fire(player, saver.source)
	end
	-- Mana shield: part of the damage drains mana instead. S79 Composure (manaShieldCost, plus = more mana per point
	-- absorbed): Logic/Skills.manaShieldSplit; with the hook 0 both numbers are min(mana, amount x share / 100).
	local share = StatusEffectService.Max(entity, "manaShield")
	if share > 0 and amount > 0 then
		local _, mana = ResourceService.Get(player)
		local absorbed, spent = Skills.manaShieldSplit(amount, share, mana, hookOf(player, "manaShieldCost"))
		if spent > 0 then
			if ResourceService.SpendMana(player, spent) then
				amount -= absorbed
			end
		elseif absorbed > 0 then
			amount -= absorbed -- a -100 % cost: nothing to pay
		end
	end
	return math.max(0, amount)
end

-- S61 (ROZWOJ 7.6): the Guardian's intercept. Part of a monster blow on `player` goes to the guard of the strongest
-- intercept effect on them; that part runs through every filter of the guard (source "intercept", which this filter
-- skips), the rest goes on through the target's own filters. Windows of the per-second cap per guard.
local interceptWindows: { [Player]: Intercept.Window } = {}

local function interceptFilter(player: Player, amount: number, source: string, attacker: any?): number
	if not Intercept.applies(source) then
		return amount
	end
	local entity = playerEntity(player)
	if not entity then
		return amount
	end
	if StatusEffectService.Has(entity, "invuln") or StatusEffectService.Has(entity, "respawnShield") then
		return amount -- an immune target's own filter zeroes the blow: nothing to take over
	end
	local list = active(entity, "intercept")
	if #list == 0 then
		return amount
	end
	local position = EntityService.Position(entity)
	if not position then
		return amount
	end
	local candidates: { Intercept.Candidate } = {}
	for _, effect in list do
		local guard = effect.source
		if not guard or guard == player then
			continue
		end
		local guardEntity = playerEntity(guard)
		local guardPosition = guardEntity and EntityService.Position(guardEntity)
		if not guardPosition then
			continue
		end
		local offset = guardPosition - position
		table.insert(candidates, {
			guard = guard,
			share = effect.value,
			radius = effect.radius or Combat.interceptRadius,
			distance = Vector3.new(offset.X, 0, offset.Z).Magnitude,
			alive = not ResourceService.IsDead(guard),
		})
	end
	local kept, chosen, moved = Intercept.resolve(
		source,
		amount,
		candidates,
		interceptWindows,
		os.clock(),
		function(g: any): number
			return StatService.GetValue(g, "maxHp")
		end
	)
	if chosen and moved > 0 then
		local guard = chosen.guard :: Player
		-- S72 (ROZWOJ 10.3): Martyr lowers the guard's part, Retribution sends a share back; the window above counted
		-- the part before Martyr.
		local toGuard, reflected =
			Intercept.split(moved, hookOf(guard, "interceptMitigation"), hookOf(guard, "interceptThorns"))
		local taken = 0
		if toGuard > 0 then
			local _, filtered = ResourceService.Damage(guard, toGuard, "intercept", attacker)
			taken = filtered
		end
		-- Retribution: back to the monster that struck (the attacker argument from S61); straight to its HP like thorns.
		local returned = 0
		if reflected > 0 and type(attacker) == "table" and attacker.IsAlive and attacker:IsAlive() then
			returned = attacker:TakeDamage(reflected, guard)
		end
		StatusEffectService.Intercepted:Fire(guard, player, moved, taken, attacker, returned)
	end
	return kept
end

-- S70 Guardian Angel (ROZWOJ 7.6, 9.3): the last filter before the duel (FilterPriority.guardianAngel), so it sees
-- what got through intercept, reductions and shields. One save per angel: every guardianAngel effect on the player is
-- removed when used (two Clerics' angels give one save). The save heals value % max HP after the blow (PvP heal scale
-- like a hot tick; the source is the caster of the strongest angel).
local function angelFilter(player: Player, amount: number, source: string, _attacker: any?): number
	local entity = playerEntity(player)
	if not entity then
		return amount
	end
	local angels = active(entity, "guardianAngel")
	if #angels == 0 then
		return amount
	end
	local hp = ResourceService.Get(player)
	local allowed, saved = Skills.angelSave(hp, amount, source, true)
	if saved then
		local strongest = angels[1]
		for _, effect in angels do
			if effect.value > strongest.value then
				strongest = effect
			end
		end
		local healPct = strongest.value
		local caster = strongest.source
		StatusEffectService.Remove(entity, "guardianAngel")
		StatusEffectService.AngelSaved:Fire(player, caster)
		task.defer(function()
			-- after Damage() has taken the blow and left 1 HP
			local maxHp = StatService.GetValue(player, "maxHp")
			ResourceService.Heal(player, maxHp * healPct / 100 * healScale(player), caster)
		end)
	end
	return allowed
end

-- Ticking ---------------------------------------------------------------------------------------------------

local function tickEntity(entity: any, list: { Effect }, t: number)
	local expired = false
	local furyRestore = 0
	for i = #list, 1, -1 do
		local effect = list[i]
		if effect.expiresAt <= t then
			table.remove(list, i)
			expired = true
			-- S71: a bearer that died before the sweep gets no end effect
			local dead = entity.kind == "player" and entity.player and ResourceService.IsDead(entity.player)
			if not dead then
				fireEnd(entity, effect)
				-- S75 (Red Carnage): Fury comes back when Carnage runs out (natural end only), set after the loop
				if effect.kind == "carnage" and effect.value > 0 then
					furyRestore = math.max(furyRestore, effect.value)
				end
			end
			continue
		end
		local nextTick = effect.nextTick
		if nextTick and effect.tickAmount and t >= nextTick then
			effect.nextTick = nextTick + TICK_INTERVAL
			if effect.kind == "hot" then
				if entity.kind == "player" and entity.player then
					local amount = effect.tickAmount * healScale(entity.player)
					local healed = ResourceService.Heal(entity.player, amount, effect.source)
					StatusEffectService.Ticked:Fire(entity, effect, healed)
				end
			elseif entity.kind == "monster" and entity.monster then
				local dealt = entity.monster:TakeDamage(effect.tickAmount, effect.source)
				StatusEffectService.Ticked:Fire(entity, effect, if type(dealt) == "number" then dealt else nil)
			elseif entity.kind == "player" and entity.player then
				-- S29: the number shows what got through (after shields); 0 = absorbed / immune. No attacker on purpose
				-- (S61): intercept and thorns never work on damage over time.
				local amount = effect.tickAmount
				if effect.kind == "poison" then
					-- S63 (STATY 5): poison resistance weakens every poison tick (items and skills).
					amount *= Damage.resMul(StatService.GetValue(entity.player, "resPoison"))
				elseif effect.kind == "burn" then
					-- owner 2026-12-11: fire resistance weakens every burn tick the same way
					amount *= Damage.resMul(StatService.GetValue(entity.player, "resFire"))
				end
				local _, filtered = ResourceService.Damage(entity.player, amount, effect.kind)
				StatusEffectService.Ticked:Fire(entity, effect, filtered)
			end
		end
	end
	if expired then
		changed(entity, "expired")
	end
	local player: Player? = entity.player
	if furyRestore > 0 and entity.kind == "player" and player and ResourceService.InCombat(player) then
		StatusEffectService.SetFury(player, math.max(StatusEffectService.FuryStacks(player), furyRestore))
	end
end

-- (entity, effect, amount?) after a tick: damage dealt after shields, or HP healed by "hot" (CombatService draws
-- the number, S29).
StatusEffectService.Ticked = Signal.new()

function StatusEffectService.Init(registry)
	EntityService = registry.Get("EntityService")
	ResourceService = registry.Get("ResourceService")
	StatService = registry.Get("StatService")
	CharacterService = registry.Get("CharacterService")
	StatService.RegisterModifierSource("effects", modifierSource)
	StatService.RegisterModifierSource("fury", furySource)
	StatService.SetSpeedFactor(function(player: Player): number
		local entity = playerEntity(player)
		return if entity then StatusEffectService.SlowFactor(entity) else 1
	end)
	ResourceService.SetDamageFilter(interceptFilter, ResourceService.FilterPriority.intercept)
	ResourceService.SetDamageFilter(damageFilter, ResourceService.FilterPriority.mitigation)
	-- ROZWOJ 7.6: after intercept, reductions and shields; the duel knockout (100) comes after
	ResourceService.SetDamageFilter(angelFilter, ResourceService.FilterPriority.guardianAngel)
end

function StatusEffectService.Start()
	EntityService.Unregistered:Connect(function(entity)
		forget(entity.id)
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		local entity = playerEntity(player)
		if entity then
			forget(entity.id)
		end
		interceptWindows[player] = nil
		forgetFury(player)
	end)
	-- S72: death ends Fury.
	ResourceService.Died:Connect(function(player: Player)
		if fury[player] then
			store(player, nil)
		end
	end)

	local accumulator = 0
	RunService.Heartbeat:Connect(function(dt)
		accumulator += dt
		if accumulator < 0.1 then
			return
		end
		accumulator = 0
		local t = now()
		for id, list in effects do
			local entity = EntityService.Get(id)
			if not entity then
				forget(id)
			else
				local ok, err = pcall(function()
					tickEntity(entity, list, t)
					-- S63: a refresh waiting for publication (at most once per PUBLISH_INTERVAL).
					if pending[id] and EffectStack.publishDue(false, lastPublish[id], t, PUBLISH_INTERVAL) then
						publish(entity)
					end
				end)
				if not ok then
					log:error("tick failed for %s: %s", id, tostring(err))
				end
			end
		end
		-- S72: Fury decay after the effect ticks (Carnage may just have ended).
		stepFury()
	end)

	Players.PlayerRemoving:Connect(function(player)
		forget(`p{player.UserId}`)
		interceptWindows[player] = nil
		forgetFury(player)
	end)
end

return StatusEffectService
