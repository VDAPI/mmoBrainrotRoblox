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
-- (parry and bleedStacks live in CombatService and StatusEffectService, furyAny in Logic/Fury.cap.)

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.Shared

local Config = require(Shared.Config)
local Paths = require(Shared.Logic.Paths)
local SkillData = require(Shared.Data.Skills)
local Skills = require(Shared.Logic.Skills)
local WarriorHooks = require(Shared.Logic.WarriorHooks)
local WarriorRules = require(Shared.Data.WarriorRules)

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
			WarriorRules.soloArena.penalty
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
			WarriorRules.soloArena.penalty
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
			WarriorRules.soloArena.penalty
		)
		pct += more
	end
	if wards[player] and hook(player, "ward") > 0 then
		pct += WarriorRules.ward.takenPct
	end
	return pct
end

-- Hits ---------------------------------------------------------------------------------------------------------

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
	CombatService.DotBurst(player, target, main)
	if not at or side <= 0 then
		return
	end
	for _, other in EntityService.QueryMonsters(at, rules.radius) do
		if other ~= target and other.monster and other.monster:IsAlive() then
			CombatService.DotBurst(player, other, side)
		end
	end
	for _, other in EntityService.QueryPlayers(at, rules.radius) do
		if other ~= target and other.player and other.player ~= player then
			CombatService.DotBurst(player, other, side)
		end
	end
end

local function interrupt(player: Player, target: any, skillId: string)
	local lock = hook(player, "interruptLock")
	if lock <= 0 or not WarriorRules.interrupt.skills[skillId] then
		return
	end
	if target.kind == "player" and target.player then
		local seconds = WarriorHooks.lockSeconds(lock, true, Config.PvpCcMultiplier, WarriorRules.interrupt.maxLock)
		SkillService.InterruptLock(target.player, seconds)
	elseif target.kind == "monster" and target.monster and not StatusEffectService.IsBossLike(target) then
		target.monster:Interrupt(os.clock())
	end
end

local function onHit(player: Player, target: any, result: any, options: any?)
	if not target or not result or result.dodged then
		return
	end
	local skillId: string? = options and options.skill
	local def = if skillId then SkillData.get(skillId) else nil
	if def and skillId and not (options and options.secondary) then
		if Skills.tag(def) == "single" and hook(player, "challenged") > 0 then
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
end

return WarriorService
