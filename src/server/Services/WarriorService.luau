--!strict
-- Warrior tree, variant A (art/zespol/drzewka/wojownik/HAKI.md): the server side of the Warrior's new path hooks.
-- Pure rules in Logic/WarriorHooks, fixed numbers in Data/WarriorRules, hook values from the nodes (CombatService.Hook).
--   challenged     Champion: the Duel's target (effect "challenged" from this player) or else the last enemy hit by a
--                  single-target skill within WarriorRules.challenged.memory s: +hook % damage to it, -hook % from it
--   duel           the skill's "challenged" effect: both sides +value % against each other, other enemies -others %
--                  on the Warrior, a challenged player outside the circle is slowed (PvP: half as long, StatusEffect)
--   exposed        a finisher's hit leaves a vulnerability of hook % (category enemyWeak: the strongest one counts)
--   interruptLock  Shield Bash, War Stomp and Charge break a player's channel and lock that skill (x PvP CC), or a
--                  monster's wind-up (never a boss or an Elite II)
--   bleedBurst     at hook stacks of the player's bleeds on a target the unpaid rest falls at once (+ a splash)
--   ward           the selected party member gets an intercept of hook %; the Warrior takes more; its death costs HP
--   soloArena      one enemy nearby: +hook % dealt, -hook % taken; a crowd: +penalty % taken
--   stillStance    standing still: -hook % damage taken
--   lastStandShared  a lethal blow leaves 1 HP, then every such node waits WarriorRules.lastStand.lock together
-- Strażnik (Guardian; BRAKI-HAKOW.md, section "Strażnik" below):
--   gritBastion    the first drop below 30 % HP (once per 60 s) cuts Last Bastion's running cooldown by hook s
--   ironAnswer     a block / parry / counter primes the next single-target hit: +hook %, x2 threat
--   blockThorns    hook % of a guarded blow's stopped part goes back to the attacker
--   wallStance     Shield Wall turns Still Stance on for hook s
--   redoubtBastion a shared last stand save casts Last Bastion's effects for free
--   guardRegen     hook % max HP per s while taking over damage (intercept, ward, Last Sacrifice)
--   wardSecond     two wards at hook % each; wardArmor: a ward gets hook % of the Warrior's armour
--   wardSave       a lethal blow on a ward goes on the Warrior whole, once per hook s
--   allySave       a lethal blow on a party member within Battle Cry's reach leaves 1 HP, once per fight per ally
--   (blockCap / blockZone in CombatService, bastionUnyielding in StatusEffectService.Unstoppable, legionOrder in
--   SkillService, Mobile Fortress through its node's `restores` and modify)
-- Berserker (the block "-- Berserker" below; rules in WarriorRules.berserker, pure parts in Logic/WarriorHooks):
--   killFury       a kill (a monster's killing blow or a PvP kill) gives hook Fury at once
--   areaFury       an area cast landing on WarriorRules.berserker.areaTargets enemies gives hook Fury once
--   areaPull       area hits pull the enemy hook studs towards the player (Skills/Context skips their knockback)
--   areaBleed      area hits leave a bleed of hook % of attack
--   furyHold       Fury holds while an enemy stands near (StatusEffectService.RegisterFuryHold)
--   loneTargetPenalty / loneTargetRelief  exactly one enemy near: -(penalty - relief) % damage
--   furyWave       at full Fury a wave of hook % of attack around the player every waveInterval s
--   bleedSpread    a dying enemy's bleeds of the player jump to hook enemies nearby (+1 by bleedExtraChance %)
--   bleedLifesteal hook points of life steal per enemy bleeding from the player nearby (stat source)
--   bleedBurstHeal / bleedBurstRebleed / bleedBurstStun  after a Bleed Burst: heal, a new bleed, a stun
--   bleedFury      every hook seconds 1 Fury per enemy bleeding from the player nearby
--   bleedStackDamage  hook % more damage per stack of the player's bleeds on the target
-- (furyDecay, bleedDuration, bleedExtraChance's extra stack and healTakenPenalty live in StatusEffectService,
-- furyCleave in CombatService.)
-- Czempion (WarriorRules.champion, section "Czempion" below): challengedCritCharge, challengedArmorShred,
--   challengedHealCut, bossRamp, dodgeZoneStrike, zoneHitDamage, finisherReset, bossCcReduce, titanRamp / titanCap /
--   titanGrace / titanInterval / titanCrit, offTargetPenalty, ccReflect, chargeAway (immunity; the leap in
--   Skills/Types/Movement.charge), ccReduce, counterStun, ccHeal, soloArenaTwo / soloArenaRelief (in soloArena),
--   lastWordImmune; areaNoFury lives in CombatService (Fury), the Weak Spot's armour in CombatService (monsters)
-- (parry and bleedStacks live in CombatService and StatusEffectService, furyAny in Logic/Fury.cap.)

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Combat = require(Shared.Data.Combat)
local Config = require(Shared.Config)
local Knockback = require(Shared.Logic.Knockback)
local SkillGeom = require(Shared.Logic.SkillGeom)
local Traits = require(Shared.Logic.Traits)
local Push = require(script.Parent.Parent.Skills.Push)
local Paths = require(Shared.Logic.Paths)
local SkillData = require(Shared.Data.Skills)
local Skills = require(Shared.Logic.Skills)
local WarriorHooks = require(Shared.Logic.WarriorHooks)
local WarriorRules = require(Shared.Data.WarriorRules)
local Rng = require(Shared.Logic.Rng)

local WarriorService = {
	Name = "WarriorService",
	Deps = {
		"CombatService",
		"StatusEffectService",
		"SkillService",
		"EntityService",
		"ResourceService",
		"PartyService",
		"PvpService",
		"StatService",
		"CharacterService",
		"PlayerStateService",
	},
}

-- Effect kinds and keys of this service.
local CHALLENGED = "challenged"
local DUEL_SKILL = "duel"
local WARD_LOSS_KEY = "warrior_wardLoss"
-- The sources a duel or an arena counts (no damage over time, admin or world damage).
local HIT_SOURCES: { [string]: boolean } = { monster = true, pvp = true, intercept = true }

local CombatService: any
local StatusEffectService: any
local SkillService: any
local EntityService: any
local ResourceService: any
local PartyService: any
local PvpService: any
local StatService: any
local CharacterService: any
local PlayerStateService: any

local challenges: { [Player]: WarriorHooks.Challenge } = {}
local duels: { [Player]: any } = {} -- the entity of the player's last Duel (checked against its effect)
local stances: { [Player]: WarriorHooks.Stance } = {}
local wards: { [Player]: { Player } } = {} -- the newest first (Strażnik: Two Wards keeps two)
local bursts: { [string]: number } = {} -- `<userId>|<entity id>` -> os.clock() of the last Bleed Burst
local lastStandLock: { [Player]: number } = {}
-- Strażnik state (os.clock() times)
local gritAt: { [Player]: number } = {} -- the last Grit cut
local answers: { [Player]: WarriorHooks.Answer } = {} -- a primed Iron Answer
local answerThreat: { [Player]: boolean } = {} -- the Iron Answer hit being dealt now (its threat x2)
local wallUntil: { [Player]: number } = {} -- Shield Wall's stance
local guardAt: { [Player]: number } = {} -- the last damage taken over (Valor)
local wardSaveLock: { [Player]: number } = {} -- Last Sacrifice
local allySaved: { [Player]: { [Player]: number } } = {} -- Standard Never Falls: ally -> the fight key of its save
local redirecting: { [Player]: boolean } = {} -- a ward whose lethal blow is being moved onto its Warrior
-- Czempion (section below): defined there, used by the hit and interrupt code above it
local tracksChallenge: (player: Player) -> boolean
local championHit: (player: Player, target: any, result: any, options: any?) -> ()
local ccHealFrom: (player: Player, target: any) -> ()

local function hook(player: Player, id: string): number
	return CombatService.Hook(player, id)
end

-- The entity that struck: a Monster's entity for "monster" / "intercept", a Player's entity for "pvp".
local function attackerEntity(source: string, attacker: any?): any?
	if not attacker then
		return nil
	end
	if source == "pvp" then
		return EntityService.GetPlayerEntity(attacker)
	end
	return if type(attacker) == "table" then attacker.entity else nil
end

-- Challenged and Duel ------------------------------------------------------------------------------------------

-- The player's Duel with its breakpoints (Logic/Paths.effectiveFor) and its rank (1 at least: the effect exists only
-- after a cast); nil without a character.
local function duelDef(player: Player): (SkillData.SkillDef?, number)
	local char = PlayerStateService.GetCharacter(player)
	if not char then
		return nil, 1
	end
	local rank = math.max(1, Paths.skillRank(char, DUEL_SKILL))
	local def = Paths.effectiveFor(char, DUEL_SKILL, Paths.weaponTypesOf(char.equipment), rank)
	return def, rank
end

-- The running Duel effect of `player` on `entity`, or nil.
local function duelOn(player: Player, entity: any?): any?
	if not entity then
		return nil
	end
	return StatusEffectService.FromSource(entity, CHALLENGED, player)
end

-- The entity of the player's running Duel, or nil.
local function duelTarget(player: Player): any?
	local entity = duels[player]
	if entity and duelOn(player, entity) then
		return entity
	end
	duels[player] = nil
	return nil
end

-- Whether `entity` is the player's challenged one (the Duel's or the memory of a single-target hit).
local function isChallenged(player: Player, entity: any?): boolean
	if not entity then
		return false
	end
	local duel = duelTarget(player)
	if duel then
		return duel == entity
	end
	return WarriorHooks.challenged(challenges[player], os.clock(), WarriorRules.challenged.memory) == entity.id
end

-- % more damage of the player's hits on `target`.
local function offense(player: Player, target: any): number
	local pct = WarriorHooks.challengedPct(
		hook(player, "challenged"),
		isChallenged(player, target),
		WarriorRules.challenged.cap
	)
	local duel = duelOn(player, target)
	if duel then
		pct += duel.value
	end
	-- the challenged side of a Duel hits its Warrior harder too
	if target.kind == "player" and target.player then
		local me = EntityService.GetPlayerEntity(player)
		local theirs = duelOn(target.player, me)
		if theirs then
			pct += theirs.value
		end
	end
	local soloHook = hook(player, "soloArena")
	if soloHook > 0 then
		local dealt = WarriorHooks.soloArena(
			soloHook,
			WarriorService.EnemiesNear(player),
			WarriorRules.soloArena.crowd,
			WarriorRules.soloArena.penalty,
			hook(player, "soloArenaTwo"),
			hook(player, "soloArenaRelief")
		)
		pct += dealt
	end
	return pct
end

-- Enemies within WarriorRules.soloArena.radius: living monsters and players this one may attack.
function WarriorService.EnemiesNear(player: Player): number
	local entity = EntityService.GetPlayerEntity(player)
	local at = entity and EntityService.Position(entity)
	if not at then
		return 0
	end
	local radius = WarriorRules.soloArena.radius
	local count = 0
	for _, other in EntityService.QueryMonsters(at, radius) do
		if other.monster and other.monster:IsAlive() then
			count += 1
		end
	end
	for _, other in EntityService.QueryPlayers(at, radius) do
		local p = other.player
		if p and p ~= player and not ResourceService.IsDead(p) and (PvpService.CanAttack(player, p)) then
			count += 1
		end
	end
	return count
end

-- % less damage taken (own entries of StatusEffectService's reduction).
local function reduction(player: Player, source: string, attacker: any?): number
	if not HIT_SOURCES[source] then
		return 0
	end
	local pct = 0
	local from = attackerEntity(source, attacker)
	local challengedHook = hook(player, "challenged")
	if challengedHook > 0 and from and isChallenged(player, from) then
		pct += WarriorHooks.challengedPct(challengedHook, true, WarriorRules.challenged.cap)
	end
	local duel = duelTarget(player)
	if duel and from ~= duel then
		local def, rank = duelDef(player)
		if def then
			pct += Skills.valueAt(def, "others", rank)
		end
	end
	local soloHook = hook(player, "soloArena")
	if soloHook > 0 then
		local _, less = WarriorHooks.soloArena(
			soloHook,
			WarriorService.EnemiesNear(player),
			WarriorRules.soloArena.crowd,
			WarriorRules.soloArena.penalty,
			hook(player, "soloArenaTwo"),
			hook(player, "soloArenaRelief")
		)
		pct += less
	end
	-- Still Stance; Strażnik (Citadel): Shield Wall's stance counts without standing
	local still = hook(player, "stillStance")
	local t = os.clock()
	pct += WarriorHooks.stancePct(
		still,
		still > 0 and WarriorHooks.stanceHeld(stances[player], t, WarriorRules.stillStance.after),
		wallUntil[player],
		t,
		WarriorRules.wallStance.minPct
	)
	return pct
end

-- % more damage taken (StatusEffectService amplifiers).
local function amplify(player: Player, source: string, attacker: any?): number
	if not HIT_SOURCES[source] then
		return 0
	end
	local pct = 0
	-- the Duel: the challenged one (a monster or a player) hits the Warrior harder too
	local from = attackerEntity(source, attacker)
	local duel = duelTarget(player)
	if duel and from == duel then
		local effect = duelOn(player, duel)
		if effect then
			pct += effect.value
		end
	end
	local soloHook = hook(player, "soloArena")
	if soloHook > 0 then
		local _, _, more = WarriorHooks.soloArena(
			soloHook,
			WarriorService.EnemiesNear(player),
			WarriorRules.soloArena.crowd,
			WarriorRules.soloArena.penalty,
			hook(player, "soloArenaTwo"),
			hook(player, "soloArenaRelief")
		)
		pct += more
	end
	if wards[player] and hook(player, "ward") > 0 then
		pct += WarriorRules.ward.takenPct
	end
	return pct
end

-- Czempion ---------------------------------------------------------------------------------------------------------
-- The Champion's node hooks (Data/WarriorRules.champion, pure rules in Logic/WarriorHooks "Czempion").

local CHAMPION = WarriorRules.champion
local REFLECT_KEY = "warrior_shieldReflect"

local challengedEntities: { [Player]: any } = {} -- the entity of the last single-target hit (Unbending's boss check)
local bossRamps: { [Player]: WarriorHooks.Ramp } = {}
local titanRamps: { [Player]: WarriorHooks.Ramp } = {}
local zoneHitUntil: { [Player]: number } = {}
local ccImmuneUntil: { [Player]: number } = {}
local reflectAt: { [Player]: number } = {}
local counterStunAt: { [Player]: number } = {}
local ccHealAt: { [Player]: number } = {}
local finisherResetAt: { [Player]: number } = {}
local finisherArmed: { [Player]: string } = {} -- the finisher skill whose hit began under its threshold
local reflecting = false

-- Whether single-target hits mark the Challenged one for this player (any Champion hook that reads it).
tracksChallenge = function(player: Player): boolean
	return WarriorHooks.tracksChallenge(function(id: string): number
		return hook(player, id)
	end, CHAMPION.trackHooks)
end

local function bossOrElite(entity: any): boolean
	local monster = entity and entity.kind == "monster" and entity.monster
	if not monster then
		return false
	end
	return monster.variant == "boss"
		or monster.variant == "elite"
		or monster.variant == "elite2"
		or monster.isBoss == true
end

-- Whether `target` is (or with this hit becomes) the Challenged one: a single-target skill's main hit challenges its
-- target unless a Duel holds another one.
local function challengedBy(player: Player, target: any, options: any?): boolean
	if isChallenged(player, target) then
		return true
	end
	local skillId = options and options.skill
	local def = if skillId then SkillData.get(skillId) else nil
	if not def or options.secondary or options.noProc or Skills.tag(def) ~= "single" then
		return false
	end
	return duelTarget(player) == nil
end

-- The Challenged entity right now (the Duel's, else the remembered single-target hit), or nil.
local function challengedEntity(player: Player): any?
	local duel = duelTarget(player)
	if duel then
		return duel
	end
	local id = WarriorHooks.challenged(challenges[player], os.clock(), WarriorRules.challenged.memory)
	local entity = challengedEntities[player]
	if id and entity and entity.id == id then
		return entity
	end
	return if id then EntityService.Get(id) else nil
end

local function challengedBoss(player: Player): boolean
	local entity = challengedEntity(player)
	return entity ~= nil and StatusEffectService.IsBossLike(entity) and entity.monster:IsAlive()
end

-- Titanslayer against `target`: (% now, its cap).
local function titanBonus(player: Player, target: any): (number, number)
	local step = hook(player, "titanRamp")
	if step <= 0 or not isChallenged(player, target) then
		return 0, 0
	end
	local rules = CHAMPION.titan
	local cap = hook(player, "titanCap")
	local interval = WarriorHooks.titanInterval(rules.interval, hook(player, "titanInterval"), rules.minInterval)
	local gap = rules.gap + math.max(0, hook(player, "titanGrace"))
	return WarriorHooks.rampBonus(titanRamps[player], target.id, os.clock(), gap, interval, step, cap), cap
end

-- % more damage on `target`: Giant Slayer's ramp, Titanslayer, Vengeance (an offense provider of CombatService).
local function championOffense(player: Player, target: any): number
	local pct = 0
	local rampStep = hook(player, "bossRamp")
	if rampStep > 0 and bossOrElite(target) then
		local rules = CHAMPION.bossRamp
		pct += WarriorHooks.rampBonus(
			bossRamps[player],
			target.id,
			os.clock(),
			rules.gap,
			rules.interval,
			rampStep,
			rules.max
		)
	end
	pct += (titanBonus(player, target))
	if (zoneHitUntil[player] or 0) > os.clock() then
		pct += hook(player, "zoneHitDamage")
	end
	return pct
end

-- HP fraction of an entity (a monster or a player), nil when unknown.
local function fractionOf(entity: any): number?
	if entity.kind == "monster" and entity.monster then
		local monster = entity.monster
		return monster.hp / math.max(1, monster.stats.maxHp)
	elseif entity.kind == "player" and entity.player then
		local maxHp = StatService.GetValue(entity.player, "maxHp")
		return if maxHp > 0 then ResourceService.Get(entity.player) / maxHp else nil
	end
	return nil
end

-- The finisher threshold (% HP) of the player's `skillId`: its finisher (Last Cut's breakpoint included), else
-- Combat.lowHpFraction.
local function finisherThreshold(player: Player, skillId: string): number
	local char = PlayerStateService.GetCharacter(player)
	if char then
		local rank = math.max(1, Paths.skillRank(char, skillId))
		local def: any = Paths.effectiveFor(char, skillId, Paths.weaponTypesOf(char.equipment), rank)
		if def and def.finisher and def.finisher.hp then
			return def.finisher.hp
		end
	end
	return Combat.lowHpFraction * 100
end

-- A shot modifier: Titanslayer's drawback (other targets), Final Blow (a sure crit), Fate's Verdict (arms the reset
-- while the target is still under the threshold).
local function championShot(player: Player, target: any, _params: any, options: any?): (number, boolean?, number?)
	local mul, crit = 1, false
	local off = hook(player, "offTargetPenalty")
	if off > 0 and not challengedBy(player, target, options) then
		mul *= 1 - math.clamp(off, 0, 100) / 100
	end
	local skillId = options and options.skill
	if skillId and CHAMPION.fatesVerdict.skills[skillId] and not (options.secondary or options.noProc) then
		if hook(player, "titanCrit") > 0 then
			local bonus, cap = titanBonus(player, target)
			crit = WarriorHooks.rampFull(bonus, cap)
		end
		if hook(player, "finisherReset") > 0 then
			-- a hit that never lands (dodged, stopped) leaves no arm behind for a later one
			local below = WarriorHooks.belowFinisher(fractionOf(target), finisherThreshold(player, skillId))
			finisherArmed[player] = if below then skillId else nil
		end
	end
	return mul, crit
end

-- Blood on Sand: the player's stun or interrupt of `target` heals (once per CHAMPION.ccHeal.gap s).
ccHealFrom = function(player: Player, target: any)
	local pct = hook(player, "ccHeal")
	local t = os.clock()
	if pct <= 0 or not WarriorHooks.gapReady(ccHealAt[player], t, CHAMPION.ccHeal.gap) then
		return
	end
	ccHealAt[player] = t
	local amount =
		WarriorHooks.ccHeal(StatService.GetValue(player, "maxHp"), pct, target.kind == "player", Combat.pvp.heal)
	if amount > 0 then
		ResourceService.Heal(player, amount)
	end
end

-- After every hit of the player that was not dodged (onHit).
championHit = function(player: Player, target: any, result: any, options: any?)
	local t = os.clock()
	local skillId: string? = options and options.skill
	local def = if skillId then SkillData.get(skillId) else nil
	if def and Skills.tag(def) == "single" and not (options and options.secondary) then
		challengedEntities[player] = target
	end
	-- Fate's Verdict: the finisher hit began under its threshold
	if skillId and finisherArmed[player] == skillId then
		finisherArmed[player] = nil
		local gap = hook(player, "finisherReset")
		if gap > 0 and WarriorHooks.gapReady(finisherResetAt[player], t, gap) then
			if SkillService.ResetCooldown(player, skillId) then
				finisherResetAt[player] = t
			end
		end
	end
	if result.amount <= 0 then
		return
	end
	-- Giant Slayer's and Titanslayer's ramps
	if hook(player, "bossRamp") > 0 and bossOrElite(target) then
		bossRamps[player] = WarriorHooks.rampStep(bossRamps[player], target.id, t, CHAMPION.bossRamp.gap)
	end
	if hook(player, "titanRamp") > 0 and isChallenged(player, target) then
		local gap = CHAMPION.titan.gap + math.max(0, hook(player, "titanGrace"))
		titanRamps[player] = WarriorHooks.rampStep(titanRamps[player], target.id, t, gap)
	end
	-- Bloody Duel: the challenged player heals less
	local cut = WarriorHooks.healCutPct(hook(player, "challengedHealCut"), CHAMPION.healCut.cap)
	if cut > 0 and target.kind == "player" and isChallenged(player, target) then
		StatusEffectService.Apply(target, "torment", {
			duration = CHAMPION.healCut.duration,
			value = cut,
			healCut = cut,
			source = player,
			skillId = CHAMPION.healCut.skillKey,
		})
	end
	-- Master Counter: a counter stuns
	local stun = hook(player, "counterStun")
	if options and options.counter and stun > 0 then
		local rules = CHAMPION.counterStun
		if WarriorHooks.gapReady(counterStunAt[player], t, rules.gap) then
			counterStunAt[player] = t
			StatusEffectService.Apply(target, "stun", { duration = stun, source = player, skillId = rules.skillKey })
		end
	end
end

-- A crit of the player (CombatService.Crit): Quick Feet and Weak Spot on the Challenged one.
local function championCrit(player: Player, target: any, _options: any?)
	if not target or not isChallenged(player, target) then
		return
	end
	local charge = hook(player, "challengedCritCharge")
	if charge > 0 then
		SkillService.ReduceCooldown(player, CHAMPION.quickFeet.skill, charge)
	end
	local shred = hook(player, "challengedArmorShred")
	if shred > 0 and target.kind == "monster" then
		local rules = CHAMPION.weakSpot
		StatusEffectService.Apply(target, "armorBreak", {
			duration = rules.duration,
			value = shred,
			maxStacks = rules.maxStacks,
			source = player,
			skillId = rules.skillKey,
		})
	end
end

-- A red zone resolved (CombatService.TelegraphResolved): Patience for those it missed, Vengeance for those it hit.
local function championZone(_monster: any, _abilityId: string, aimed: { Player }, hit: { Player })
	local t = os.clock()
	for _, player in aimed do
		if ResourceService.IsDead(player) then
			continue
		end
		if table.find(hit, player) then
			if hook(player, "zoneHitDamage") > 0 then
				zoneHitUntil[player] = t + CHAMPION.vengeance.duration
			end
		else
			local bonus = hook(player, "dodgeZoneStrike")
			local entity = if bonus > 0 then EntityService.GetPlayerEntity(player) else nil
			if entity then
				StatusEffectService.Apply(entity, "nextShot", {
					duration = CHAMPION.patience.duration,
					value = bonus,
					source = player,
					skillId = CHAMPION.patience.skillKey,
				})
			end
		end
	end
end

-- Crowd control on the player (StatusEffectService.RegisterCcFilter): the immunity windows (Sidestep, Last Word),
-- Shield Reflect, then Will to Fight and Unbending (stuns, a challenged boss) under the PvP rule's common cap.
local function championCc(player: Player, kind: string, duration: number, options: any, pvp: boolean): number
	if not CHAMPION.cc.kinds[kind] then
		return duration
	end
	local t = os.clock()
	if (ccImmuneUntil[player] or 0) > t then
		return 0
	end
	local reflect = hook(player, "ccReflect")
	local source: Player? = options.source
	if
		reflect > 0
		and pvp
		and source
		and not reflecting
		and CHAMPION.reflect.kinds[kind]
		and WarriorHooks.gapReady(reflectAt[player], t, reflect)
	then
		local sourceEntity = EntityService.GetPlayerEntity(source)
		if sourceEntity and PvpService.CanAttack(player, source) then
			reflectAt[player] = t
			reflecting = true
			StatusEffectService.Apply(sourceEntity, kind, {
				duration = duration / Config.PvpCcMultiplier, -- Apply halves it on the caster again
				value = options.value,
				source = player,
				skillId = REFLECT_KEY,
				category = options.category,
			})
			reflecting = false
			return 0
		end
	end
	local reduce = hook(player, "ccReduce")
	if kind == "stun" then
		local unbending = hook(player, "bossCcReduce")
		if unbending > 0 and challengedBoss(player) then
			reduce += unbending
		end
	end
	return WarriorHooks.ccDuration(duration, pvp, Config.PvpCcMultiplier, reduce, CHAMPION.cc.maxCut)
end

-- Knockbacks (Push.RegisterSteady): none while immune, none from anyone while a challenged boss stands (Unbending).
local function championSteady(player: Player): boolean
	if (ccImmuneUntil[player] or 0) > os.clock() then
		return true
	end
	return hook(player, "bossCcReduce") > 0 and challengedBoss(player)
end

local function immuneFor(player: Player, seconds: number)
	if seconds > 0 then
		ccImmuneUntil[player] = math.max(ccImmuneUntil[player] or 0, os.clock() + seconds)
	end
end

local function championForget(player: Player)
	challengedEntities[player] = nil
	bossRamps[player] = nil
	titanRamps[player] = nil
	zoneHitUntil[player] = nil
	ccImmuneUntil[player] = nil
	reflectAt[player] = nil
	counterStunAt[player] = nil
	ccHealAt[player] = nil
	finisherResetAt[player] = nil
	finisherArmed[player] = nil
end

-- Hits ---------------------------------------------------------------------------------------------------------

local afterBurst: (player: Player, target: any, stacks: number, main: number, dealt: number) -> ()

local function burst(player: Player, target: any)
	local threshold = hook(player, "bleedBurst")
	if threshold <= 0 or not target then
		return
	end
	local key = `{player.UserId}|{target.id}`
	local t = os.clock()
	local rules = WarriorRules.bleedBurst
	local stacks = StatusEffectService.StacksBy(target, "bleed", player)
	if not WarriorHooks.burstReady(stacks, threshold, bursts[key], t, rules.gap) then
		return
	end
	local rest = StatusEffectService.DrainDot(target, "bleed", player)
	local main, side = WarriorHooks.burstAmounts(rest, rules.splash)
	if main <= 0 then
		return
	end
	bursts[key] = t
	local at = EntityService.Position(target)
	local dealt = CombatService.DotBurst(player, target, main)
	if at and side > 0 then
		for _, other in EntityService.QueryMonsters(at, rules.radius) do
			if other ~= target and other.monster and other.monster:IsAlive() then
				dealt += CombatService.DotBurst(player, other, side)
			end
		end
		for _, other in EntityService.QueryPlayers(at, rules.radius) do
			if other ~= target and other.player and other.player ~= player then
				dealt += CombatService.DotBurst(player, other, side)
			end
		end
	end
	afterBurst(player, target, stacks, main, dealt) -- Berserker
end

local function interrupt(player: Player, target: any, skillId: string)
	local lock = hook(player, "interruptLock")
	if lock <= 0 or not WarriorRules.interrupt.skills[skillId] then
		return
	end
	if target.kind == "player" and target.player then
		local seconds = WarriorHooks.lockSeconds(lock, true, Config.PvpCcMultiplier, WarriorRules.interrupt.maxLock)
		if SkillService.InterruptLock(target.player, seconds) then
			ccHealFrom(player, target) -- Czempion: Blood on Sand
		end
	elseif target.kind == "monster" and target.monster and not StatusEffectService.IsBossLike(target) then
		if target.monster:Interrupt(os.clock()) then
			ccHealFrom(player, target) -- Czempion: Blood on Sand
		end
	end
end

local function onHit(player: Player, target: any, result: any, options: any?)
	if not target or not result or result.dodged then
		return
	end
	local skillId: string? = options and options.skill
	local def = if skillId then SkillData.get(skillId) else nil
	if def and skillId and not (options and options.secondary) then
		if Skills.tag(def) == "single" and tracksChallenge(player) then
			challenges[player] =
				WarriorHooks.markHit(challenges[player] or WarriorHooks.newChallenge(), target.id, os.clock())
		end
		local exposed = hook(player, "exposed")
		if exposed > 0 and result.amount > 0 and WarriorRules.exposed.skills[skillId] then
			StatusEffectService.Apply(target, "vulnerability", {
				duration = WarriorRules.exposed.duration,
				value = exposed,
				source = player,
				skillId = WarriorRules.exposed.skillKey,
				category = "enemyWeak",
			})
		end
		interrupt(player, target, skillId)
	end
	if hook(player, "bleedBurst") > 0 then
		-- after the skill's own effects (its bleed) landed
		task.defer(burst, player, target)
	end
	championHit(player, target, result, options)
end

-- Ward -----------------------------------------------------------------------------------------------------------

local function wardPass()
	local rules = WarriorRules.ward
	for _, player in Players:GetPlayers() do
		local share = hook(player, "ward")
		if share <= 0 then
			wards[player] = nil
			continue
		end
		-- Strażnik (Two Wards): the last wardSecond.max members selected are the wards
		local second = hook(player, "wardSecond")
		local max = if second > 0 then WarriorRules.wardSecond.max else 1
		local list: { Player } = wards[player] or {}
		-- the party member the Warrior selected last stays the ward until another one is selected
		local selected = CombatService.GetTarget(player)
		local pick = selected and selected.player
		if pick and pick ~= player and PartyService.SameParty(player, pick) then
			list = WarriorHooks.wardPick(list, pick, max)
		end
		local kept: { Player } = {}
		for _, ward in list do
			if #kept < max and ward.Parent ~= nil and PartyService.SameParty(player, ward) then
				table.insert(kept, ward)
			end
		end
		if #kept == 0 then
			wards[player] = nil
			continue
		end
		wards[player] = kept
		if ResourceService.IsDead(player) then
			continue
		end
		local each = WarriorHooks.wardShare(share, second, #kept)
		-- Strażnik (Armour Bond): a ward gets a share of the Warrior's armour while warded
		local armor = WarriorHooks.wardArmor(StatService.GetValue(player, "armor"), hook(player, "wardArmor"))
		for _, ward in kept do
			if ResourceService.IsDead(ward) then
				continue
			end
			local wardEntity = EntityService.GetPlayerEntity(ward)
			if wardEntity then
				StatusEffectService.Apply(wardEntity, "intercept", {
					duration = rules.refresh,
					value = each,
					source = player,
					radius = rules.range,
					skillId = rules.skillKey,
				})
				if armor > 0 then
					StatusEffectService.Apply(wardEntity, "statBuff", {
						duration = rules.refresh,
						stats = { armor = armor },
						source = player,
						skillId = WarriorRules.wardArmor.skillKey,
					})
				end
			end
		end
	end
end

-- The ward died: every Warrior warding them loses WarriorRules.ward.lossPct % max HP for a while.
local function wardDied(dead: Player)
	local rules = WarriorRules.ward
	for warrior, list in wards do
		if table.find(list, dead) and hook(warrior, "ward") > 0 then
			local entity = EntityService.GetPlayerEntity(warrior)
			if entity then
				StatusEffectService.Apply(entity, "statBuff", {
					duration = rules.lossDuration,
					stats = { maxHp = -rules.lossPct },
					pct = true,
					skillId = WARD_LOSS_KEY,
				})
				StatService.Invalidate(warrior)
			end
		end
	end
end

-- Still Stance and the Duel circle ---------------------------------------------------------------------------------

local function stancePass()
	local rules = WarriorRules.stillStance
	local t = os.clock()
	for _, player in Players:GetPlayers() do
		if hook(player, "stillStance") <= 0 then
			stances[player] = nil
			continue
		end
		local entity = EntityService.GetPlayerEntity(player)
		local at = entity and EntityService.Position(entity)
		if at then
			stances[player] = WarriorHooks.stanceStep(stances[player], at.X, at.Z, t, rules.tolerance)
		else
			stances[player] = nil
		end
	end
end

-- A challenged player who leaves the Duel's circle is slowed (StatusEffectService halves it on players).
local function duelPass()
	for player in duels do
		local target = duelTarget(player)
		if not target or target.kind ~= "player" or not target.player then
			continue
		end
		local me = EntityService.GetPlayerEntity(player)
		local mine = me and EntityService.Position(me)
		local theirs = EntityService.Position(target)
		if not mine or not theirs then
			continue
		end
		local def, rank = duelDef(player)
		local radius = if def then Skills.valueAt(def, "circle", rank) else WarriorRules.duel.radius
		local offset = theirs - mine
		if def and Vector3.new(offset.X, 0, offset.Z).Magnitude > radius then
			StatusEffectService.Apply(target, "slow", {
				duration = WarriorRules.duel.slowDuration,
				value = Skills.valueAt(def, "slow", rank),
				source = player,
				skillId = DUEL_SKILL,
				category = "enemySlow",
			})
		end
	end
end

-- Last stand (shared) ----------------------------------------------------------------------------------------------

local function lastStandFilter(player: Player, amount: number, source: string, _attacker: any?): number
	local has = hook(player, "lastStandShared") > 0
	if not has then
		return amount
	end
	local hp = ResourceService.Get(player)
	local t = os.clock()
	local through, saved, lockUntil =
		WarriorHooks.lastStand(hp, amount, source, has, lastStandLock[player], t, WarriorRules.lastStand.lock)
	if saved and lockUntil then
		lastStandLock[player] = lockUntil
		WarriorService.LastStand:Fire(player)
	end
	return through
end

-- Strażnik (Guardian: trunk, Bastion, Keeper, Standard) -----------------------------------------------------------

-- Flat distance between two players' entities (math.huge without both).
local function apart(a: Player, b: Player): number
	local ea, eb = EntityService.GetPlayerEntity(a), EntityService.GetPlayerEntity(b)
	local pa, pb = ea and EntityService.Position(ea), eb and EntityService.Position(eb)
	if not pa or not pb then
		return math.huge
	end
	local offset = pa - pb
	return Vector3.new(offset.X, 0, offset.Z).Magnitude
end

-- Grit: the first drop below WarriorRules.grit.below (once per gap) cuts Last Bastion's running cooldown.
local function onDamaged(player: Player, dealt: number, _source: string, _attacker: any?)
	local cut = hook(player, "gritBastion")
	if cut <= 0 or dealt <= 0 then
		return
	end
	local rules = WarriorRules.grit
	local maxHp = math.max(1, StatService.GetValue(player, "maxHp"))
	local hp = ResourceService.Get(player)
	local t = os.clock()
	if WarriorHooks.gritDrop(cut, (hp + dealt) / maxHp, hp / maxHp, rules.below, gritAt[player], t, rules.gap) then
		gritAt[player] = t
		SkillService.ReduceCooldown(player, rules.skill, cut)
	end
end

-- Iron Answer: a guard or a counter primes the next single-target hit.
local function primeAnswer(player: Player)
	if hook(player, "ironAnswer") > 0 then
		answers[player] = WarriorHooks.answerPrime(os.clock(), WarriorRules.ironAnswer.window)
	end
end

-- Shot modifier (CombatService.RegisterShotModifier): the primed hit deals +hook % and makes x threat threat.
local function answerShot(player: Player, _target: any, _params: any, options: any?): number
	local state = answers[player]
	if not state then
		return 1
	end
	local bonus = hook(player, "ironAnswer")
	if bonus <= 0 then
		answers[player] = nil
		return 1
	end
	local skillId: string? = options and options.skill
	local def = if skillId then SkillData.get(skillId) else nil
	local single = options ~= nil
		and (options.basic == true or (def ~= nil and not options.area and Skills.tag(def) == "single"))
	local proc = options ~= nil and options.noProc == true
	if not WarriorHooks.answerSpends(state, os.clock(), single, proc) then
		if os.clock() > state.readyUntil then
			answers[player] = nil
		end
		return 1
	end
	answers[player] = nil
	answerThreat[player] = true
	task.defer(function()
		answerThreat[player] = nil
	end)
	return 1 + bonus / 100
end

local function answerThreatMul(player: Player): number
	return if answerThreat[player] then WarriorRules.ironAnswer.threat else 1
end

-- Spiked Shield: the stopped part of a guarded blow goes back to the attacker (a monster's HP like thorns; a player
-- through ResourceService as a PvP hit). Then Iron Answer primes.
local function onGuarded(player: Player, attacker: any?, full: number, landed: number, _pvp: boolean)
	primeAnswer(player)
	local back = WarriorHooks.blockThorns(full, landed, hook(player, "blockThorns"))
	if back <= 0 or not attacker then
		return
	end
	if attacker.kind == "monster" and attacker.monster and attacker.monster:IsAlive() then
		attacker.monster:TakeDamage(back, player)
	elseif attacker.kind == "player" and attacker.player and attacker.player ~= player then
		local other = attacker.player
		if not ResourceService.IsDead(other) and (PvpService.CanAttack(player, other)) then
			ResourceService.Damage(other, back, "pvp", player)
		end
	end
end

-- Citadel: Shield Wall from the bar turns the stance on for hook seconds.
local function onCasted(player: Player, skillId: string)
	if skillId ~= WarriorRules.wallStance.skill then
		return
	end
	local seconds = hook(player, "wallStance")
	if seconds > 0 then
		wallUntil[player] = os.clock() + seconds
	end
end

-- Last Redoubt: Last Bastion's own self effects (its rank, its breakpoints and nodes), no cost, its cooldown untouched.
local function redoubt(player: Player)
	if hook(player, "redoubtBastion") <= 0 then
		return
	end
	local char = PlayerStateService.GetCharacter(player)
	local entity = EntityService.GetPlayerEntity(player)
	local skillId = WarriorRules.redoubt.skill
	local rank = if char then Paths.skillRank(char, skillId) else 0
	if not char or not entity or rank <= 0 then
		return
	end
	local def = Paths.effectiveFor(char, skillId, Paths.weaponTypesOf(char.equipment), rank)
	for _, effect in (def.effects or {}) :: { any } do
		if Skills.effectSide(def, effect) == "self" then
			local value = if type(effect.value) == "string"
				then Skills.valueAt(def, effect.value, rank)
				elseif type(effect.value) == "number" then effect.value
				else 0
			StatusEffectService.Apply(entity, effect.kind, {
				duration = Skills.scaled(def, effect.duration, rank),
				value = value,
				source = player,
				skillId = skillId,
				category = effect.category,
			})
		end
	end
end

-- Valor: damage taken over (an intercept, a ward) keeps the regeneration on for a moment.
local function onIntercepted(guard: Player, _ally: Player, _moved: number, taken: number)
	if taken > 0 then
		guardAt[guard] = os.clock()
	end
end

local function valorPass()
	local rules = WarriorRules.guardRegen
	local t = os.clock()
	for player, at in guardAt do
		local pct = hook(player, "guardRegen")
		if t - at > rules.window then
			guardAt[player] = nil
		elseif pct > 0 and not ResourceService.IsDead(player) then
			ResourceService.Heal(player, StatService.GetValue(player, "maxHp") * pct / 100 * rules.tick)
		end
	end
end

-- Last Sacrifice: a lethal blow on a ward within the ward's range goes on the Warrior whole (FilterPriority.guardianSave).
local function wardSaveFilter(ward: Player, amount: number, source: string, attacker: any?): number
	if not HIT_SOURCES[source] or redirecting[ward] then
		return amount
	end
	local hp = ResourceService.Get(ward)
	if amount < hp then
		return amount
	end
	local t = os.clock()
	for warrior, list in wards do
		local seconds = hook(warrior, "wardSave")
		if
			warrior ~= ward
			and table.find(list, ward)
			and WarriorHooks.wardSaves(hp, amount, seconds, wardSaveLock[warrior], t)
			and not ResourceService.IsDead(warrior)
			and apart(warrior, ward) <= WarriorRules.ward.range
		then
			wardSaveLock[warrior] = t + seconds
			guardAt[warrior] = t
			redirecting[ward] = true
			ResourceService.Damage(warrior, amount, "intercept", attacker)
			redirecting[ward] = nil
			return 0
		end
	end
	return amount
end

-- The reach of the Warrior's Battle Cry for its party copies (its rank, nodes; rank 1 when not learned).
local function cryReach(player: Player): number
	local char = PlayerStateService.GetCharacter(player)
	if not char then
		return 0
	end
	local skillId = WarriorRules.allySave.skill
	local rank = math.max(1, Paths.skillRank(char, skillId))
	return Skills.allyRadius(Paths.effectiveFor(char, skillId, Paths.weaponTypesOf(char.equipment), rank))
end

-- Standard Never Falls: a lethal blow on a party member within Battle Cry's reach leaves 1 HP, once per that ally's
-- fight (FilterPriority.guardianSave, after Last Sacrifice).
local function allySaveFilter(ally: Player, amount: number, source: string, _attacker: any?): number
	if not HIT_SOURCES[source] then
		return amount
	end
	local hp = ResourceService.Get(ally)
	if amount < hp or hp <= 1 then
		return amount
	end
	local fight = ResourceService.CombatStart(ally)
	for _, warrior in Players:GetPlayers() do
		if
			warrior ~= ally
			and hook(warrior, "allySave") > 0
			and PartyService.SameParty(warrior, ally)
			and not ResourceService.IsDead(warrior)
		then
			local saved = allySaved[warrior]
			local through, save = WarriorHooks.allySave(hp, amount, true, saved and saved[ally], fight)
			if save and fight and apart(warrior, ally) <= cryReach(warrior) then
				saved = saved or {}
				saved[ally] = fight
				allySaved[warrior] = saved
				return through
			end
		end
	end
	return amount
end

-- Berserker ------------------------------------------------------------------------------------------------------
-- The Berserker's hooks (art/zespol/drzewka/wojownik/BRAKI-HAKOW.md, PROJEKT A §4). PvP and PvE alike: enemies are
-- living monsters and players this one may attack.

local BERSERKER = WarriorRules.berserker
local berserkerRng = Rng.new()
local areaCasts: { [Player]: WarriorHooks.AreaCast } = {}
local nearCount: { [Player]: number } = {} -- enemies within BERSERKER.holdRadius at the last pass
local lastWave: { [Player]: number } = {}
local lastBleedFury: { [Player]: number } = {}
local tasteShown: { [Player]: number? } = {} -- life steal points the stat source gives now

-- Living monsters and attackable players within `radius` studs of `at` (never `except`).
local function enemiesAround(player: Player, at: Vector3, radius: number, except: any?): { any }
	local out: { any } = {}
	for _, other in EntityService.QueryMonsters(at, radius) do
		if other ~= except and other.monster and other.monster:IsAlive() then
			table.insert(out, other)
		end
	end
	for _, other in EntityService.QueryPlayers(at, radius) do
		local p = other.player
		if
			other ~= except
			and p
			and p ~= player
			and not ResourceService.IsDead(p)
			and (PvpService.CanAttack(player, p))
		then
			table.insert(out, other)
		end
	end
	return out
end

local function positionOf(player: Player): Vector3?
	local entity = EntityService.GetPlayerEntity(player)
	return entity and EntityService.Position(entity)
end

-- Enemies bleeding from the player within `radius`.
local function bleedingAround(player: Player, radius: number): number
	local at = positionOf(player)
	if not at then
		return 0
	end
	local count = 0
	for _, enemy in enemiesAround(player, at, radius) do
		if StatusEffectService.StacksBy(enemy, "bleed", player) > 0 then
			count += 1
		end
	end
	return count
end

-- % more (Bloodthirst) and less (Eternal Whirl's drawback) damage of the player's hits on `target`.
local function berserkerOffense(player: Player, target: any): number
	local pct = 0
	local perStack = hook(player, "bleedStackDamage")
	if perStack > 0 then
		local stacks = StatusEffectService.StacksBy(target, "bleed", player)
		pct += WarriorHooks.stackDamage(perStack, stacks, BERSERKER.stackDamageMax)
	end
	local penalty = hook(player, "loneTargetPenalty")
	if penalty > 0 then
		pct -= WarriorHooks.loneTarget(penalty, hook(player, "loneTargetRelief"), nearCount[player] or 0)
	end
	return pct
end

-- Area hits: Wide Swing's Fury, Laceration's bleed, Centrifugal's pull (main hits of area skills only).
local function berserkerHit(player: Player, target: any, result: any, options: any?)
	if not target or not result or result.dodged or not options then
		return
	end
	local skillId: string? = options.skill
	if not skillId or not options.area or options.noProc then
		return
	end
	local furyHook = hook(player, "areaFury")
	if furyHook > 0 then
		local cast, reached = WarriorHooks.areaHit(
			areaCasts[player],
			skillId,
			target.id,
			os.clock(),
			BERSERKER.areaWindow,
			BERSERKER.areaTargets
		)
		areaCasts[player] = cast
		if reached then
			StatusEffectService.GrantFury(player, furyHook)
		end
	end
	local bleedHook = hook(player, "areaBleed")
	if bleedHook > 0 and result.amount > 0 then
		local attack = StatService.GetValue(player, "physAtk")
		local tick = Traits.dotTick(attack, bleedHook, BERSERKER.laceration, CombatService.DotBonus(player, "bleed"))
		StatusEffectService.Apply(target, "bleed", {
			duration = BERSERKER.laceration,
			value = bleedHook,
			source = player,
			tickAmount = tick,
			skillId = BERSERKER.lacerationKey,
		})
	end
	local pull = hook(player, "areaPull")
	-- an Unstoppable player (full Fury, S143) is not moved, as with knockbacks in Skills/Context
	local steady = target.kind == "player" and target.player and StatusEffectService.Unstoppable(target.player)
	if pull > 0 and not steady and not StatusEffectService.IsBossLike(target) then
		local mine = positionOf(player)
		local theirs = EntityService.Position(target)
		if mine and theirs then
			local x, z = WarriorHooks.pullPoint(theirs.X, theirs.Z, mine.X, mine.Z, pull, Knockback.PULL_GAP)
			-- after the skill's own effects (Push halves it on players, never moves a boss)
			task.defer(Push.pull, target, Vector3.new(x, theirs.Y, z))
		end
	end
end

-- After a Bleed Burst: Bloodthirsty's heal, Deep Wound's new bleed, River of Blood's stun.
afterBurst = function(player: Player, target: any, stacks: number, main: number, dealt: number)
	local healPct = hook(player, "bleedBurstHeal")
	if healPct > 0 and not ResourceService.IsDead(player) then
		ResourceService.Heal(player, WarriorHooks.burstHeal(dealt, healPct))
	end
	local alive = if target.kind == "monster"
		then target.monster ~= nil and target.monster:IsAlive()
		else target.player ~= nil and not ResourceService.IsDead(target.player)
	if not alive then
		return
	end
	local rebleed = hook(player, "bleedBurstRebleed")
	if rebleed > 0 then
		local tick = Traits.dotTick(main, rebleed, BERSERKER.rebleed, 0)
		if target.kind == "player" then
			-- the burst already carried a player's x Combat.pvp.dot; Apply adds it once more
			tick /= Combat.pvp.dot
		end
		StatusEffectService.Apply(target, "bleed", {
			duration = BERSERKER.rebleed,
			value = rebleed,
			source = player,
			tickAmount = tick,
			skillId = BERSERKER.rebleedKey,
		})
	end
	local stun = hook(player, "bleedBurstStun")
	if WarriorHooks.burstStuns(stun, stacks, BERSERKER.stunStacks, StatusEffectService.IsBossLike(target)) then
		-- players: Config.PvpCcMultiplier in StatusEffectService.Apply
		StatusEffectService.Apply(target, "stun", {
			duration = stun,
			source = player,
			skillId = "warrior_riverOfBlood",
			notBoss = true,
		})
	end
end

-- Blood Plague: the bleeds of a dead enemy (its Snapshot) jump to the nearest enemies of each source.
local function spreadBleeds(dead: any, position: Vector3, effects: { any })
	local t = Workspace:GetServerTimeNow()
	local counts: { [Player]: number } = {}
	for _, effect in effects do
		local source: Player? = effect.source
		if effect.kind ~= "bleed" or not source or source.Parent == nil then
			continue
		end
		local left = effect.expiresAt - t
		local spread = hook(source, "bleedSpread")
		if left <= 0.1 or spread <= 0 then
			continue
		end
		local count = counts[source]
		if count == nil then
			count = WarriorHooks.spreadCount(spread, hook(source, "bleedExtraChance"), berserkerRng:next())
			counts[source] = count
		end
		local candidates: { SkillGeom.Candidate } = {}
		for _, enemy in enemiesAround(source, position, BERSERKER.spreadRadius, dead) do
			local p = EntityService.Position(enemy)
			if p then
				table.insert(candidates, { id = enemy.id, x = p.X, z = p.Z })
			end
		end
		local stacks = math.max(1, effect.stacks or 1)
		local tick = if effect.tickAmount then effect.tickAmount / stacks else nil
		if tick and dead.kind == "player" then
			tick /= Combat.pvp.dot -- the dead player's copy carried x Combat.pvp.dot; Apply adds it again
		end
		-- Rending Cuts adds its seconds in Apply again; the copy keeps the dead enemy's time left
		local duration = math.max(1, left - hook(source, "bleedDuration"))
		for _, id in SkillGeom.spreadTargets(position.X, position.Z, candidates, count, BERSERKER.spreadRadius) do
			local target = EntityService.Get(id)
			if target then
				StatusEffectService.Apply(target, "bleed", {
					duration = duration,
					value = effect.unit or effect.value / stacks,
					source = source,
					tickAmount = tick,
					stacks = stacks,
					maxStacks = stacks,
					skillId = effect.skillId,
					category = effect.category,
				})
			end
		end
	end
end

-- Blood Wave: a kill gives Fury at once.
local function killFury(killer: Player?)
	if killer and killer.Parent ~= nil then
		local amount = hook(killer, "killFury")
		if amount > 0 then
			StatusEffectService.GrantFury(killer, amount)
		end
	end
end

-- Steel Hurricane's wave: hook % of attack on every enemy within waveRadius (no on-hit effects).
local function furyWave(player: Player, pct: number, at: Vector3): boolean
	local enemies = enemiesAround(player, at, BERSERKER.waveRadius)
	if #enemies == 0 then
		return false
	end
	for _, enemy in enemies do
		local params: any = { kind = "phys", multiplier = pct / 100, isSkill = true }
		CombatService.DealDamage(player, enemy, params, nil, {
			noProc = true,
			consumeShot = false,
			delivery = "melee",
		})
	end
	return true
end

-- One pass (every BERSERKER.tick s): the enemies near (Eternal Whirl), Steel Hurricane, Bloodbath's Fury, Taste of
-- Blood's life steal.
local function berserkerPass()
	local t = os.clock()
	for _, player in Players:GetPlayers() do
		local hold = hook(player, "furyHold")
		local lone = hook(player, "loneTargetPenalty")
		local wave = hook(player, "furyWave")
		local bleedFury = hook(player, "bleedFury")
		local taste = hook(player, "bleedLifesteal")
		if hold <= 0 and lone <= 0 and wave <= 0 and bleedFury <= 0 and taste <= 0 and not tasteShown[player] then
			nearCount[player] = nil
			continue
		end
		local at = positionOf(player)
		if not at or ResourceService.IsDead(player) then
			nearCount[player] = nil
			continue
		end
		if hold > 0 or lone > 0 then
			nearCount[player] = #enemiesAround(player, at, BERSERKER.holdRadius)
		else
			nearCount[player] = nil
		end
		if
			wave > 0
			and WarriorHooks.fullFury(StatusEffectService.FuryStacks(player), StatusEffectService.FuryMax(player))
			and WarriorHooks.due(lastWave[player], t, BERSERKER.waveInterval)
			and furyWave(player, wave, at)
		then
			lastWave[player] = t
		end
		if bleedFury > 0 and WarriorHooks.due(lastBleedFury[player], t, bleedFury) then
			lastBleedFury[player] = t
			StatusEffectService.GrantFury(player, bleedingAround(player, BERSERKER.bleedFuryRadius))
		end
		local points = WarriorHooks.bleedLifesteal(
			taste,
			if taste > 0 then bleedingAround(player, BERSERKER.lifestealRadius) else 0,
			BERSERKER.lifestealMax
		)
		if points ~= (tasteShown[player] or 0) then
			tasteShown[player] = if points > 0 then points else nil
			StatService.Invalidate(player)
		end
	end
end

-- Taste of Blood: the stat source (life steal points; the Data/Stats cap still applies).
local function tasteSource(player: Player): any
	local points = tasteShown[player]
	if not points or points <= 0 then
		return nil
	end
	return { key = "path.berserker.tasteOfBlood.name", flat = { lifesteal = points } }
end

-- A player's blow that killed a player: their bleeds jump (Blood Plague) while the effects still exist (Damaged comes
-- before Died, which clears them).
local function playerDamaged(victim: Player, dealt: number, _source: string, _attacker: any?)
	if dealt <= 0 or not ResourceService.IsDead(victim) then
		return
	end
	local entity = EntityService.GetPlayerEntity(victim)
	local at = entity and EntityService.Position(entity)
	if not entity or not at then
		return
	end
	local effects = StatusEffectService.Snapshot(entity)
	if #effects > 0 then
		task.defer(spreadBleeds, entity, at, effects)
	end
end

local function forgetBerserker(player: Player)
	areaCasts[player] = nil
	nearCount[player] = nil
	lastWave[player] = nil
	lastBleedFury[player] = nil
	tasteShown[player] = nil
end

local function berserkerInit()
	CombatService.RegisterOffenseProvider(berserkerOffense)
	CombatService.RegisterDeathSpread(spreadBleeds)
	StatService.RegisterModifierSource("berserkerTaste", tasteSource)
	StatusEffectService.RegisterFuryHold(function(player: Player): boolean
		return WarriorHooks.furyHeld(hook(player, "furyHold"), nearCount[player] or 0)
	end)
end

local function berserkerStart()
	CombatService.PlayerHit:Connect(berserkerHit)
	CombatService.MonsterKilled:Connect(function(info: any)
		killFury(info.finisher)
	end)
	PvpService.PlayerKilled:Connect(function(killer: Player)
		killFury(killer)
	end)
	ResourceService.Damaged:Connect(playerDamaged)
	CharacterService.CharacterLeaving:Connect(forgetBerserker)
	Players.PlayerRemoving:Connect(forgetBerserker)
	local clock = 0
	RunService.Heartbeat:Connect(function(dt: number)
		clock += dt
		if clock >= BERSERKER.tick then
			clock = 0
			berserkerPass()
		end
	end)
end

-- Lifecycle --------------------------------------------------------------------------------------------------------

local Signal = require(ReplicatedStorage.Packages.Signal)
-- (player) after a shared last stand saved the player (nodes may add their own answer: Last Bastion, immunity)
WarriorService.LastStand = Signal.new()

local function forget(player: Player)
	challenges[player] = nil
	duels[player] = nil
	stances[player] = nil
	wards[player] = nil
	lastStandLock[player] = nil
	-- Strażnik
	gritAt[player] = nil
	answers[player] = nil
	answerThreat[player] = nil
	wallUntil[player] = nil
	guardAt[player] = nil
	wardSaveLock[player] = nil
	allySaved[player] = nil
	redirecting[player] = nil
	for _, saved in allySaved do
		saved[player] = nil
	end
	championForget(player)
	local prefix = `{player.UserId}|`
	for key in bursts do
		if string.sub(key, 1, #prefix) == prefix then
			bursts[key] = nil
		end
	end
end

function WarriorService.Init(registry)
	CombatService = registry.Get("CombatService")
	StatusEffectService = registry.Get("StatusEffectService")
	SkillService = registry.Get("SkillService")
	EntityService = registry.Get("EntityService")
	ResourceService = registry.Get("ResourceService")
	PartyService = registry.Get("PartyService")
	PvpService = registry.Get("PvpService")
	StatService = registry.Get("StatService")
	CharacterService = registry.Get("CharacterService")
	PlayerStateService = registry.Get("PlayerStateService")
	CombatService.RegisterOffenseProvider(offense)
	StatusEffectService.RegisterReductionProvider(reduction)
	StatusEffectService.RegisterAmplifier(amplify)
	ResourceService.SetDamageFilter(lastStandFilter, ResourceService.FilterPriority.lastStand)
	-- Strażnik
	CombatService.RegisterShotModifier(answerShot)
	CombatService.RegisterThreatProvider(answerThreatMul)
	ResourceService.SetDamageFilter(wardSaveFilter, ResourceService.FilterPriority.guardianSave)
	ResourceService.SetDamageFilter(allySaveFilter, ResourceService.FilterPriority.guardianSave)
	-- Berserker
	berserkerInit()
	-- Czempion
	CombatService.RegisterOffenseProvider(championOffense)
	CombatService.RegisterShotModifier(championShot)
	StatusEffectService.RegisterCcFilter(championCc)
	Push.RegisterSteady(championSteady)
end

function WarriorService.Start()
	CombatService.PlayerHit:Connect(onHit)
	-- the Duel's effect on an entity: remember whose Duel it is (the effect itself says how long it lasts)
	StatusEffectService.Changed:Connect(function(entity: any, kind: string)
		if kind ~= CHALLENGED then
			return
		end
		for _, effect in StatusEffectService.Snapshot(entity) do
			if effect.kind == CHALLENGED and effect.source then
				duels[effect.source] = entity
			end
		end
	end)
	ResourceService.Died:Connect(wardDied)
	-- Strażnik
	ResourceService.Damaged:Connect(onDamaged)
	CombatService.Guarded:Connect(onGuarded)
	CombatService.Countered:Connect(primeAnswer)
	SkillService.Casted:Connect(onCasted)
	StatusEffectService.Intercepted:Connect(onIntercepted)
	WarriorService.LastStand:Connect(redoubt)
	-- Czempion
	CombatService.Crit:Connect(championCrit)
	CombatService.TelegraphResolved:Connect(championZone)
	StatusEffectService.Stunned:Connect(function(entity: any, source: any, _duration: number)
		if typeof(source) == "Instance" and source:IsA("Player") and entity then
			ccHealFrom(source, entity)
		end
	end)
	SkillService.Casted:Connect(function(player: Player, skillId: string)
		if skillId == CHAMPION.sidestep.skill then
			immuneFor(player, hook(player, "chargeAway")) -- Sidestep
		end
	end)
	WarriorService.LastStand:Connect(function(player: Player)
		immuneFor(player, hook(player, "lastWordImmune")) -- Last Word
	end)
	CharacterService.CharacterLeaving:Connect(forget)
	Players.PlayerRemoving:Connect(forget)

	local wardClock, stanceClock, duelClock, valorClock = 0, 0, 0, 0
	RunService.Heartbeat:Connect(function(dt: number)
		wardClock += dt
		valorClock += dt
		if valorClock >= WarriorRules.guardRegen.tick then
			valorClock = 0
			valorPass() -- Strażnik (Valor)
		end
		stanceClock += dt
		duelClock += dt
		if stanceClock >= WarriorRules.stillStance.tick then
			stanceClock = 0
			stancePass()
		end
		if duelClock >= WarriorRules.duel.tick then
			duelClock = 0
			duelPass()
		end
		if wardClock >= WarriorRules.ward.tick then
			wardClock = 0
			wardPass()
		end
	end)
	berserkerStart()
end

return WarriorService
