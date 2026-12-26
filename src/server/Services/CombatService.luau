--!strict
-- Basic combat (DESIGN §4.5, §15, §24). Server-driven auto-attack: the client only selects a target
-- (SetTarget); the server attacks at the player's attack speed whenever the target is in range
-- (melee 7 / ranged 35 studs + lag tolerance). Fewer remotes and nothing to forge.
--
-- Also resolves monster attacks and Elite II abilities (MonsterService handlers), grants EXP/gold on kills,
-- and batches visual events (damage numbers, attack swings/projectiles, telegraphs) to nearby clients
-- through one "CombatFx" remote per frame.
--
-- Later systems: skills (S05) call CombatService.DealDamage; loot (S04) and quests (S11) listen to
-- MonsterKilled; parties (S09) extend ResolveKillCredit.
--
-- S64: the block (regular blows only, healing with Parry) and the counter (tryCounter) live in monsterHitsPlayer and
-- the PvP branch of DealDamage; melee / ranged protection is a reduction provider fed by `incoming`. Their caps
-- (blockCap, riposteCap, executionerCap, cdrCap, pvp.block / pvp.counter) are in Data/Combat.
--
-- S65: rhythm and player-state traits: Twin Cut and Full Draw in tryBasicAttack, Run Through and Elemental Spark after
-- a basic hit (Skills/Elements), Runic Seal polled in Heartbeat (BreakSeal on blinks, pushes and death), Frostbite and
-- the seal in offensiveMultiplier, Saving Blow at the end of DealDamage (Skills/Context.mostWounded / healFrom).
--
-- S72 (ROZWOJ 10.3, 10.4, 14.2): receivers of the Warrior's node hooks (all 0 until the S75 nodes or /hook): Fury
-- gain in DealDamage, furyDamage and damagePerEnemy in offensiveMultiplier, own reductions guardPerEnemy, furyGuard
-- and lastStand (also on intercepted parts), threat through MonsterService's threatMultiplier, bleedDamage in DotBonus,
-- block energy in onBlock (NodeHook), KillInfo.finisher for Carnage.
--
-- S76 (ROZWOJ 11.3, 11.4): no basic attacks while aiming (castTime, S80: and beams); every poison of a player goes through ApplyPoison
-- (poisonSlow), poisonDamage sits in DotBonus, poisonedGuard is an own reduction against an attacker the player has
-- poisoned, and a monster's death moves the rest of its poisons (poisonSpread) and marks (jump) to the nearest.
--
-- Cleric A (pakiet M, Logic/Mark): the Slayer's mark. A skill hit marks an unmarked enemy (markAfter), the owner's hits
-- refresh and arm it (markBefore), the death of a marked monster pays the owner and moves an armed mark (markDeath).
-- Kapłan A (pakiet C, Logic/Hammer): Wave (stunSpread hook) spreads a player's stun to the enemies around the stunned
-- one (StatusEffectService.Stunned -> spreadStun).
-- Kapłan A (pakiet J, Logic/Hex): Fortune's Misfortune stacks. A skill cast's first hit adds a stack (AddHex, from
-- Skills/Context), an enemy's miss moves one on (Black Cat), full stacks trip it (Ill Omen) and put Doom on it
-- (exposedCrit, read with the crit below), Cursed Chance keeps full stacks on the enemies in combat around the player.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)

local AreaProfiles = require(Shared.Data.AreaProfiles)
local AttackPose = require(Shared.Logic.AttackPose)
local AutoGrind = require(Shared.Logic.AutoGrind)
local Bonuses = require(Shared.Data.Bonuses)
local Config = require(Shared.Config)
local BossMechanics = require(Shared.Logic.BossMechanics)
local BuffCategories = require(Shared.Data.BuffCategories)
local Block = require(Shared.Logic.Block)
local Crossbow = require(Shared.Logic.Crossbow)
local Burn = require(Shared.Logic.Burn)
local Chill = require(Shared.Logic.Chill)
local Shock = require(Shared.Logic.Shock)
local Skills = require(Shared.Logic.Skills)
local Classes = require(Shared.Data.Classes)
local Context = require(script.Parent.Parent.Skills.Context)
local DamageText = require(Shared.Logic.DamageText)
local Combat = require(Shared.Data.Combat)
local Damage = require(Shared.Logic.Damage)
local Drawbacks = require(Shared.Logic.Drawbacks)
local Frontline = require(Shared.Logic.Frontline)
local EffectStack = require(Shared.Logic.EffectStack)
local Elements = require(script.Parent.Parent.Skills.Elements)
local TreeHooks = require(script.Parent.Parent.Skills.Tree) -- drzewka 2.0
local Exp = require(Shared.Logic.Exp)
local ItemTraits = require(Shared.Data.ItemTraits)
local Items = require(Shared.Data.Items)
local LevelLock = require(Shared.Logic.LevelLock)
local Mark = require(Shared.Logic.Mark)
local Hammer = require(Shared.Logic.Hammer)
local Hex = require(Shared.Logic.Hex)
local HunterVenom = require(Shared.Logic.HunterVenom)
local Log = require(Shared.Util.Log)
local HazardPatterns = require(Shared.Data.HazardPatterns)
local Hazards = require(Shared.Logic.Hazards)
local MonsterAbilities = require(Shared.Data.MonsterAbilities)
local MonsterRelease = require(Shared.Data.MonsterRelease)
local MonsterCast = require(Shared.Logic.MonsterCast)
local MonsterMind = require(Shared.Logic.MonsterMind)
local MonsterStats = require(Shared.Logic.MonsterStats)
local QuestBudget = require(Shared.Logic.QuestBudget)
local QuestSpawns = require(Shared.Logic.QuestSpawns)
local Net = require(Shared.Net)
local Loot = require(Shared.Logic.Loot)
local Luck = require(Shared.Logic.Luck)
local PartyBonus = require(Shared.Logic.PartyBonus)
local PartyLoot = require(Shared.Logic.PartyLoot)
local Paths = require(Shared.Data.Paths)
local Progression = require(Shared.Data.Progression)
local Push = require(script.Parent.Parent.Skills.Push)
local TutorialRaid = require(script.Parent.Parent.TutorialRaid)
local Rng = require(Shared.Logic.Rng)
local Signal = require(ReplicatedStorage.Packages.Signal)
local SkillData = require(Shared.Data.Skills)
local SkillGeom = require(Shared.Logic.SkillGeom)
local Traits = require(Shared.Logic.Traits)
local Types = require(Shared.Types)
local Vigilance = require(Shared.Logic.Vigilance)
local WarriorHooks = require(Shared.Logic.WarriorHooks)
local WarriorRules = require(Shared.Data.WarriorRules)

local log = Log.new("CombatService")

local HOOK_RULES = Paths.HOOK_RULES

local CombatService = {
	Name = "CombatService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"EntityService",
		"MonsterService",
		"StatService",
		"ResourceService",
		"LevelService",
		"PvpService",
		"ZoneService",
		"EquipmentService",
		"StatusEffectService",
		"PartyService",
		"HazardService", -- S159: dodgeable projectiles and waves (it has no dependency on this service)
	},
	-- (info: KillInfo, credit: { Player }, killer: Player?) after a monster died.
	MonsterKilled = Signal.new(),
	-- S134f: (monster, player, dealt) whenever a player's damage is booked on a monster (Monster.TakeDamage
	-- damageBy: hits, damage over time, thorns); FightLogService counts it.
	MonsterDamaged = Signal.new(),
	-- S134f: (monster, abilityId, aimed: { Player }, hit: { Player }) after a telegraphed blow landed; `aimed` were
	-- inside the area when it was announced, `hit` took the blow (dodged = aimed - hit). Moving marks and channels
	-- (no ground area at the announcement) do not fire.
	TelegraphResolved = Signal.new(),
	-- S155: (player, monster entity) after a player's basic attack hit a monster (not dodged); TutorialService
	BasicHit = Signal.new(),
	-- Hunter A (P0; Momentum's Light Foot, Elusive): (player, attacker) after the player dodged a regular blow (the dodge
	-- stat, not a miss of the attacker and not a block); attacker = the monster object (monster blows) or the attacking
	-- Player (PvP). Red zones and hazards are dodged by moving (TelegraphResolved), never here.
	Dodged = Signal.new(),
	-- Warrior tree A: (player, target entity, result, options?) after any hit of a player that was not dodged
	-- (monsters and players; WarriorService: challenged, exposed, interruptLock, bleedBurst)
	PlayerHit = Signal.new(),
	-- Kaplan A I2 (Shared Chance): (player, target entity) after a player's hit landed as a crit (damage > 0); Hunter A
	-- P4 (Perfect Duet) reads the third argument, the hit's options (DealOptions?)
	Crit = Signal.new(),
	-- Hunter A P6c (Services/HunterVenomService: Plague, Basilisk Venom): (player, target entity, skillId?) after one of
	-- the player's poisons landed (CombatService.ApplyPoison)
	Poisoned = Signal.new(),
	-- Strażnik (Warrior tree A, WarriorService: Spiked Shield, Iron Answer): (player, attacker entity?, full, landed,
	-- pvp) after the player blocked or parried a blow (a red zone too, with blockZone); `full` = the blow without the
	-- guard (0 unless the blockThorns hook asks for it), `landed` = what still got through
	Guarded = Signal.new(),
	-- Strażnik (Warrior tree A, Iron Answer): (player, attacker entity) after the player's counter struck
	Countered = Signal.new(),
}

export type KillInfo = {
	monsterId: string,
	variant: string,
	level: number,
	position: Vector3,
	mapId: string?,
	entityId: string,
	boss: boolean?, -- dungeon bosses: DungeonService hands out the rewards
	noLoot: boolean?, -- boss helpers: no item drops
	areaId: string?, -- S27: named area of the monster's group (model attribute AreaId)
	dropLevel: number?, -- S32: base level for item drops (spawner level without the variant's levels)
	luck: Luck.MonsterLuck?, -- S60: luck of the credited group (nil for bosses)
	finisher: Player?, -- S72: the player who dealt the killing blow (Monster.killedBy); credit is unchanged
	lair: string?, -- S151: the Elite II hideout of the monster's spawner (MonsterService.LairOf; achievements)
	-- audyt-spolecznosc 2026-12-15: party members killed in the fight (ResolveKillCredit); quest credit only
	fallen: { Player }?,
	-- Q-typy-zadan: who the kill counts for in quests (CombatService.ResolveQuestCredit: the reward credit + everyone with
	-- QuestSpawnRules.credit.share of the damage and their party, within range); only QuestService reads it
	questCredit: { Player }?,
}

type FxEvent = { [string]: any }

type Entity = {
	id: string,
	kind: "player" | "monster",
	model: Model?,
	player: Player?,
	monster: any?,
}

local PlayerStateService: any
local CharacterService: any
local EntityService: any
local MonsterService: any
local StatService: any
local ResourceService: any
local LevelService: any
local PvpService: any
local ZoneService: any
local EquipmentService: any
local StatusEffectService: any
local PartyService: any
local HazardService: any
local Registry: any
local PathService: any

-- Lazy: PathService depends on DungeonService (NearAnyEntrance), which depends on this service, so a Deps entry here
-- would be a cycle. Never call during Init.
local function pathService(): any
	PathService = PathService or Registry.Get("PathService")
	return PathService
end

-- Lazy: MountService already depends on services that depend on this one. Never call during Init.
local MountServiceRef: any
local function mountService(): any
	MountServiceRef = MountServiceRef or Registry.Get("MountService")
	return MountServiceRef
end

type Attacker = {
	target: string?,
	attack: boolean, -- false: target kept (skills, admin) but no auto-attack (the player walked away)
	nextAttack: number,
	damageOverride: number?,
	rejectedAt: number, -- last AttackRejected sent (rate limit)
	lockToast: number?, -- owner 2026-10-20: last level lock toast (os.clock)
	supportToast: number?, -- S157: last support lock toast (os.clock)
	outOfRangeSince: number?, -- standing still out of range since (for the "too far" message)
	shockAt: { [string]: number }, -- S63: last Concussion stun (os.clock) per target entity id
	resourceAt: number?, -- S63: last resourceOnHit refund (os.clock)
	twinCount: number?, -- S65: Twin Cut: basic attacks counted since the last extra cut
	twinAt: number?, -- S65: Twin Cut: last counted basic attack (os.clock)
	seal: Traits.Seal?, -- S65: Runic Seal anchor (os.clock)
	-- S77 Weak Spot: the selected target the stacks belong to and how many (each +weakSpotPerStack % on it)
	weakTarget: string?,
	weakStacks: number?,
	-- S77 Vigilance / Warning: os.clock() of this Scout's last trigger of each kind (move, guard)
	vigilance: { [string]: number }?,
	-- S143 (Logic/Block): os.clock() of the blocks inside Data/Skills.BLOCK.window (Vindicate)
	blocks: { number }?,
	-- S144 (Logic/Crossbow): os.clock() of the last Toxic Tips stack per target entity id (Data/Skills.CROSSBOW.tipGap)
	tips: { [any]: number }?,
}

local REJECT_INTERVAL = 2
local TOO_FAR_AFTER = 1
local SEAL_POLL = 0.1 -- polling rate, not a balance number
local SEAL_MARKER = 3600 -- marker lives until the seal breaks

-- S65: services of Skills/Elements (set in Init).
local elementServices: Elements.Services

-- S65: a fixed number of a trait (Data/ItemTraits params); never a number in code.
local function traitParam(id: string, key: string): number
	local def = ItemTraits.get(id)
	local params = def and def.params
	local value = params and params[key]
	assert(value ~= nil, `ItemTraits: {id}.params.{key} is missing`)
	return value
end

-- S65: Elemental Spark's recipe (its params) with exact item ticks.
local sparkSpec: Traits.ElementSpec = {
	burnPct = traitParam("elementalSpark", "burnPct"),
	burnDuration = traitParam("elementalSpark", "burnDuration"),
	exactTicks = true,
	slowPct = traitParam("elementalSpark", "slowPct"),
	slowDuration = traitParam("elementalSpark", "slowDuration"),
	arcPct = traitParam("elementalSpark", "arcPct"),
	arcRadius = traitParam("elementalSpark", "arcRadius"),
	sameTargetPct = traitParam("elementalSpark", "sameTargetPct"),
}

local attackers: { [Player]: Attacker } = {}

-- S134d: Auto Hunt (AutoGrindService registers it; CombatService never depends on it): who hunts now (rewards x0.7
-- with the source "autoGrind") and what to do when the client picks a target itself while hunting (a manual stop).
-- walka-A: `rewarded` sums the hunt's EXP and gold for its end-of-hunt card.
export type AutoGrindHooks = {
	active: (player: Player) -> boolean,
	manual: (player: Player) -> (),
	rewarded: ((player: Player, exp: number, gold: number) -> ())?,
}
local autoGrindHooks: AutoGrindHooks? = nil
local rng = Rng.new()
local fxQueue: { { position: Vector3, event: FxEvent, radius: number? } } = {}

-- S61: telegraphed areas until they resolve (see telegraph).
-- S134f: `aimed` = living players inside the area when it was announced (the fight meter's dodges).
local monsterStatus: (monster: any, ability: MonsterAbilities.Ability, player: Player) -> ()

export type RedZone = {
	monster: any,
	ability: MonsterAbilities.Ability,
	area: CFrame,
	endsAt: number,
	aimed: { Player }?,
}
local redZones: { RedZone } = {}

-- S64: the facts of the hit a player is taking, set only around ResourceService.Damage ("monster" / "pvp") so the
-- protection provider (Init) knows the kind of blow.
-- Audit pvp_strefy P7 (2026-12-15): + the skill of a PvP blow (IncomingSkill, the "Defeated by a player" card).
local incoming: { [Player]: { delivery: string?, monster: any?, skill: string? } } = {}

-- walka-F (death recap): the named monster blow being resolved right now (a telegraphed ability or a hazard pattern),
-- set only around its hits; DeathService reads it in ResourceService.Damaged through CombatService.CurrentBlow.
export type Blow = { id: string, area: boolean }
local currentBlow: Blow? = nil

function CombatService.CurrentBlow(): Blow?
	return currentBlow
end

local function attackerState(player: Player): Attacker
	local state = attackers[player]
	if not state then
		state = {
			target = nil,
			attack = false,
			nextAttack = 0,
			damageOverride = nil,
			rejectedAt = 0,
			shockAt = {},
			resourceAt = nil,
		}
		attackers[player] = state
	end
	return state
end

-- Visual events --------------------------------------------------------------------------------------

-- S159: `radius` = studs round `position` whose players get it (default Combat.fxRadius; a boss's hazards reach
-- the whole arena).
local function queueFx(position: Vector3?, event: FxEvent, radius: number?)
	if position then
		table.insert(fxQueue, { position = position, event = event, radius = radius })
	end
end

local function flushFx()
	if #fxQueue == 0 then
		return
	end
	local queue = fxQueue
	fxQueue = {}
	for _, player in Players:GetPlayers() do
		local model = player.Character
		local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root then
			local batch = {}
			for _, item in queue do
				if (item.position - root.Position).Magnitude <= (item.radius or Combat.fxRadius) then
					table.insert(batch, item.event)
				end
			end
			if #batch > 0 then
				Net.Fire(player, "CombatFx", batch)
			end
		end
	end
end

-- Helpers ----------------------------------------------------------------------------------------------

local function rootOf(model: Model?): BasePart?
	return if model then model:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
end

-- S29: why a player took nothing from a hit that was not dodged: "im" (god mode, invulnerability, respawn
-- protection) or "ab" (shields / mana shield soaked all of it).
local function blockedFlag(player: Player): string
	if ResourceService.IsGod(player) then
		return "im"
	end
	local entity = EntityService.GetPlayerEntity(player)
	if entity and (StatusEffectService.Has(entity, "invuln") or StatusEffectService.Has(entity, "respawnShield")) then
		return "im"
	end
	return "ab"
end

-- S29: the damage event of a resolved hit on a player (every hit shows something).
local function playerHitEvent(
	target: Player,
	targetId: string,
	attackerId: string?,
	result: Damage.Result,
	taken: number
): FxEvent
	local event: FxEvent =
		{ k = "dmg", e = targetId, s = attackerId, a = math.floor(taken), c = result.crit, d = result.dodged }
	if result.missed then
		event.mi = true -- S61: the attacker missed (misfortune), "Miss"
	end
	if result.blocked then
		event.bl = true -- S64: the defender blocked, "Blocked" (d stays true)
	end
	if not result.dodged and taken <= 0 then
		event[blockedFlag(target)] = true
	end
	-- walka-C: the part absorb shields soaked of a blow that still went through, "80 (🛡120)"
	local soaked = if result.dodged or taken <= 0 then 0 else math.floor(ResourceService.LastSoaked(target))
	if soaked > 0 then
		event.sh = soaked
	end
	return event
end

local function flatDistance(a: Vector3, b: Vector3): number
	return (Vector3.new(a.X, 0, a.Z) - Vector3.new(b.X, 0, b.Z)).Magnitude
end

local function playerAlive(player: Player): boolean
	return PlayerStateService.GetPhase(player) == "playing"
		and player.Character ~= nil
		and not ResourceService.IsDead(player)
end

local function playerCombat(player: Player): (Damage.Attacker?, Damage.Defender?)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local result = StatService.Get(player)
	if not character or not result then
		return nil, nil
	end
	return Damage.fromStats(character.level, result.values)
end

local function basicAttackProfile(player: Player): ("phys" | "magic", boolean, string)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local class = character and Classes.get(character.class)
	local derived = PlayerStateService.Get(player, { "derived" })
	local ranged = if derived and derived.weapon
		then derived.weapon.ranged == true
		elseif class then class.basicAttack.ranged
		else false
	local kind: "phys" | "magic" = if class then class.basicAttack.kind else "phys"
	local style: string = if class then class.basicAttack.style else "melee"
	if ranged and style == "melee" then
		style = "arrow"
	end
	return kind, ranged, style
end

-- Weapon type and element of a player's attack for the client's animation (S22: "atk" events carry them).
local function weaponFx(player: Player): (string?, string?)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local item = character and (character.equipment :: any).weapon
	local def = item and Items.get(item.id)
	local derived = PlayerStateService.Get(player, { "derived" })
	local element = if derived and derived.weapon then derived.weapon.element else nil
	return if def then def.type else nil, element
end

local function entityRadius(entity: Entity): number
	local root = rootOf(entity.model)
	return if root then math.max(root.Size.X, root.Size.Z) / 2 else 1
end

-- Damage params of the player's basic attack: its kind and the weapon's element (S18: Mage weapons).
local function basicParams(player: Player): Damage.Params
	local kind = basicAttackProfile(player)
	local derived = PlayerStateService.Get(player, { "derived" })
	local element = if derived and derived.weapon then derived.weapon.element else nil
	return { kind = if kind == "magic" then "magic" else "phys", element = element }
end

-- True when `targetEntity` stands within the player's basic attack reach (weapon range + lag tolerance).
local function inBasicReach(player: Player, targetEntity: any, ranged: boolean): boolean
	local myRoot = rootOf(player.Character)
	local targetPosition = EntityService.Position(targetEntity)
	if not myRoot or not targetPosition then
		return false
	end
	local range = (if ranged then Combat.rangedRange else Combat.meleeRange) + Combat.rangeTolerance
	return flatDistance(myRoot.Position, targetPosition) - entityRadius(targetEntity) <= range
end

-- Legendary effects (Data/Bonuses hooks) ---------------------------------------------------------------

-- Other systems (skill passives) add hook values through providers.
local hookProviders: { (player: Player, id: string) -> number } = {}

function CombatService.RegisterHookProvider(provider: (player: Player, id: string) -> number)
	table.insert(hookProviders, provider)
end

local function hook(player: Player, id: string): number
	local total = EquipmentService.GetHook(player, id)
	for _, provider in hookProviders do
		total += provider(player, id)
	end
	return total
end

CombatService.Hook = hook

-- Hunter A (P0): shot and incoming modifiers. Nobody registered = nothing changes.
-- A shot modifier runs once per DealDamage of the player (monsters and players), right after "nextShot":
-- fn(player, targetEntity, params (this hit's copy, Damage.Params), options (DealOptions?)) -> (mul, forceCrit?, pierce?)
-- mul multiplies the hit (1 = none), forceCrit makes it crit, pierce = % of the hit a pierce of the caller passes on to
-- the next enemy behind (the largest of the hit; read with CombatService.ShotPierce right after DealDamage). The
-- modifier spends its own resource (Focus, Momentum) itself; options.noProc / basic / skill / delivery tell the hit.
-- It runs only on a valid target (a living monster, a player PvpService.CanAttack allows). A 4th return, landed, is
-- called once the hit is resolved and not dodged: spend charges and apply effects on the target there.
export type ShotModifier = (
	player: Player,
	target: any,
	params: Damage.Params,
	options: any?
) -> (number, boolean?, number?, (() -> ())?)
-- An incoming modifier: fn(player, source ("monster" | "pvp" | "intercept" | ...), attacker (monster object or Player)?)
-- -> % less damage taken: one own entry of the damage reduction (multiplicative with the other own entries, under the
-- BuffCategories damageReduction cap), like StatusEffectService.RegisterReductionProvider. 0 = nothing.
export type IncomingModifier = (player: Player, source: string, attacker: any?) -> number

local shotModifiers: { ShotModifier } = {}
local incomingModifiers: { IncomingModifier } = {}
local shotPierce: { [Player]: number? } = {}

function CombatService.RegisterShotModifier(fn: ShotModifier)
	table.insert(shotModifiers, fn)
end

function CombatService.RegisterIncomingModifier(fn: IncomingModifier)
	table.insert(incomingModifiers, fn)
end

-- The pierce % the shot modifiers gave the player's last DealDamage (0 = none); Offense reads it after its main hit.
function CombatService.ShotPierce(player: Player): number
	return shotPierce[player] or 0
end

-- S143 (Logic/Block): the player's blocks of the last Data/Skills.BLOCK.window seconds, at most BLOCK.max (Vindicate).
function CombatService.RecentBlocks(player: Player): number
	local state = attackers[player]
	local blocks = SkillData.BLOCK
	return Block.count(if state then state.blocks else nil, os.clock(), blocks.window, blocks.max)
end

-- S144 (Logic/Crossbow, DESIGN-18 §6.3): Toxic Tips. A main hit of a Crossbow skill adds one stack of the player's tip
-- poison on the target (one entry, skillId CROSSBOW.tipKey) worth `pct` % of `attack` over CROSSBOW.tipDuration s per
-- stack (+ the poison DotBonus), at most tipStacks stacks and at most once per tipGap s per target (`gapless`: a trap of
-- the Trapper's keystone Master Trapper, Crossbow.tipFor); through ApplyPoison (poisonSlow). PvP x0.6 comes once in
-- StatusEffectService.Apply. Hunter A P6c (Logic/HunterVenom): `stacks` adds more than one (Venom Tips with a
-- crossbow, Plague's jump) and Virulent Venom (poisonCap) raises the limit to HunterRules.Trapper.capVirulent.
function CombatService.ToxicTip(
	player: Player,
	entity: any,
	pct: number,
	attack: number,
	gapless: boolean?,
	stacks: number?
): boolean
	if pct <= 0 or not entity then
		return false
	end
	local rules = SkillData.CROSSBOW
	local state = attackerState(player)
	local t = os.clock()
	local tips = state.tips or {}
	if not gapless and not Crossbow.tipReady(tips[entity.id], t, rules.tipGap) then
		return false
	end
	state.tips = Crossbow.tipRecord(tips, entity.id, t, rules.tipGap)
	local tick = math.max(1, attack * pct / 100 / Traits.ticks(rules.tipDuration))
		* (1 + CombatService.DotBonus(player, "poison") / 100)
	local cap = HunterVenom.cap(hook(player, "poisonCap"))
	local current = StatusEffectService.StacksFrom(entity, "poison", player, rules.tipKey)
	return CombatService.ApplyPoison(player, entity, {
		duration = rules.tipDuration,
		value = pct,
		tickAmount = tick,
		maxStacks = cap,
		stacks = HunterVenom.addStacks(current, stacks or 1, cap),
		skillId = rules.tipKey,
	})
end

-- Hook values from providers only: path nodes and class passives (SkillService.PassiveHook) and the admin /hook,
-- without items. The block's energy (ROZWOJ 10.3) comes with block nodes, not with a shield's Parry.
function CombatService.NodeHook(player: Player, id: string): number
	local total = 0
	for _, provider in hookProviders do
		total += provider(player, id)
	end
	return total
end

-- S72: /hook values per player (admin, see Admin/Combat); a provider like the path nodes.
local adminHooks: { [Player]: { [string]: number } } = {}

function CombatService.SetAdminHook(player: Player, id: string, value: number?)
	local own = adminHooks[player]
	if not own then
		if value == nil then
			return
		end
		own = {}
		adminHooks[player] = own
	end
	local slots: { [string]: number? } = own
	slots[id] = value
	if next(own) == nil then
		adminHooks[player] = nil
	end
end

-- S63: +% damage of the player's damage over time of `kind` (bleed, poison, burn), items and skills alike.
-- One owner of DoT bonuses (the tick amount is set when the effect is applied): S72 added bleedDamage (Deep and Open
-- Wounds, ROZWOJ 10.4) for every bleed of the player, skills and items; S76 poisonDamage (Hunter's Venom, Basilisk
-- Venom, ROZWOJ 11.4) for every poison of the player: skills, items and Biting Arrows' poison field.
function CombatService.DotBonus(player: Player, kind: string): number
	if kind == "bleed" then
		return hook(player, "dotPower") + hook(player, "bleedDamage")
	elseif kind == "poison" then
		return hook(player, "dotPower") + hook(player, "poisonDamage")
	elseif kind == "burn" then
		return hook(player, "dotPower")
	end
	return 0
end

-- Owner 2026-10-20 / S157 (Logic/LevelLock): whether `player` is locked out of a monster entity (the monster's
-- capLevel: Elites, Elites II, a dungeon boss and its helpers; never players).
local function overCap(player: Player, entity: any): boolean
	if type(entity) ~= "table" or entity.kind ~= "monster" or not entity.monster then
		return false
	end
	return entity.monster:LockedFor(player)
end
CombatService.OverCap = overCap

-- S157 (no "support from above"): whether `healer` may not heal, shield or buff `ally` because the ally fights a
-- monster that locks the healer out (Logic/LevelLock.supportLocked); tells the healer, at most every 4 s.
function CombatService.SupportLocked(healer: Player, ally: Player): boolean
	if healer == ally then
		return false
	end
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(healer)
	if not character or not LevelLock.supportLocked(character.level, MonsterService.FightCaps(ally)) then
		return false
	end
	local state = attackerState(healer)
	local now = os.clock()
	if now - (state.supportToast or 0) > 4 then
		state.supportToast = now
		Net.Fire(healer, "Toast", "combat.supportLock", { gap = Config.LevelLock.gap }, "error")
	end
	return true
end

-- Owner 2026-10-20: the level lock message, at most every 4 s.
-- Owner 2026-12-11: the gap of that monster (an Elite II 25) read from its cap.
local function lockToast(player: Player, entity: any)
	local state = attackerState(player)
	local now = os.clock()
	if now - (state.lockToast or 0) > 4 then
		state.lockToast = now
		local gap = Config.LevelLock.gap
		local monster = if type(entity) == "table" then entity.monster else nil
		if monster and type(monster.capLevel) == "number" and monster.stats then
			gap = monster.capLevel - monster.stats.level + 1
		end
		Net.Fire(player, "Toast", "combat.levelLock", { gap = gap }, "error")
	end
end

-- S140 (Logic/Burn, DESIGN-18 §6.1): every fire burn of a player but the items' (fire skills, the adaptive weapon burn,
-- Ember Shield's retaliation) is applied here: ONE entry per target (skillId Burn.KEY), `stacks` more stacks up to
-- Burn.cap with Kindling's burnStacks hook, `tick` = the damage per tick of these stacks (Burn.tick / the element plan,
-- dotPower already in it), accumulate without the stack cap (every hit is paid in full).
function CombatService.ApplyBurn(player: Player, entity: any, tick: number, stacks: number, duration: number?): boolean
	if overCap(player, entity) then
		return false
	end
	local cap = Burn.cap(hook(player, "burnStacks"))
	local current = StatusEffectService.StacksFrom(entity, "burn", player, Burn.KEY)
	return StatusEffectService.Apply(entity, "burn", {
		duration = duration or SkillData.BURN.duration,
		value = SkillData.BURN.pct,
		source = player,
		tickAmount = tick,
		skillId = Burn.KEY,
		accumulate = true,
		uncapped = true,
		maxStacks = cap,
		stacks = Burn.add(current, stacks, cap),
	})
end

-- S140 / S141: a melee blow of a monster on a player with an own retaliation effect answers the attacker, at most once
-- per the effect's gap per attacker (its `ready`; monsters only, players are not answered): Ember Shield
-- ("emberShield") burns it with one stack worth the effect's value % of the player's magic attack, Ice Barrier
-- ("iceBarrier", Logic/Chill.barrierReady) slows it by the effect's value % for Data/Skills.CHILL.barrierSlow s (with
-- an ice weapon also Frostbite). S142: Storm Armor ("stormArmor", Logic/Shock.armorReady) strikes it back for the
-- effect's value % of the player's magic attack in lightning (a skill hit without on-hit effects).
type Retaliation = {
	ready: (last: number?, now: number) -> boolean,
	act: (player: Player, attacker: any, value: number) -> (),
}
local RETALIATIONS: { [string]: Retaliation } = {
	emberShield = {
		ready = function(last: number?, now: number): boolean
			return Traits.gapReady(last, now, SkillData.EMBER.gap)
		end,
		act = function(player: Player, attacker: any, pct: number)
			local magAtk = StatService.GetValue(player, "magAtk")
			local tick = Burn.tick(magAtk, 1, CombatService.DotBonus(player, "burn"), pct)
			CombatService.ApplyBurn(player, attacker, tick, 1)
		end,
	},
	iceBarrier = {
		ready = Chill.barrierReady,
		act = function(player: Player, attacker: any, pct: number)
			local duration = SkillData.CHILL.barrierSlow
			local slowed = StatusEffectService.Apply(attacker, "slow", {
				duration = duration,
				value = pct,
				source = player,
				skillId = "iceBarrier",
				category = "enemySlow",
			})
			if slowed then
				local _, element = weaponFx(player)
				Elements.chill(elementServices, player, attacker, duration, element)
			end
		end,
	},
}
RETALIATIONS.stormArmor = {
	ready = Shock.armorReady,
	act = function(player: Player, attacker: any, pct: number)
		-- defined below (DealDamage reads the retaliations through monsterHitsPlayer)
		(CombatService :: any).DealDamage(player, attacker, {
			kind = "magic",
			multiplier = pct / 100,
			element = "lightning",
			isSkill = true,
		}, nil, { consumeShot = false, noProc = true, skill = "stormArmor", delivery = "ranged" })
	end,
}
local retaliateLast: { [Player]: { [string]: { [any]: number } } } = {}
local function shieldRetaliate(player: Player, attacker: any)
	local entity = EntityService.GetPlayerEntity(player)
	if not entity then
		return
	end
	for kind, spec in RETALIATIONS do
		local value = StatusEffectService.Max(entity, kind)
		if value > 0 then
			local byKind = retaliateLast[player]
			if not byKind then
				byKind = {}
				retaliateLast[player] = byKind
			end
			local last = byKind[kind]
			if not last then
				last = setmetatable({}, { __mode = "k" }) :: any
				byKind[kind] = last
			end
			local t = os.clock()
			if spec.ready(last[attacker], t) then
				last[attacker] = t
				spec.act(player, attacker, value)
			end
		end
	end
end

-- S76: every poison of a player (skill, item trait, spread copy) is applied here. tickAmount already holds DotBonus
-- (dotPower + poisonDamage); this adds poisonSlow (Numbing Venom: slowed while poisoned, enemySlow). Hunter A P6c
-- (Logic/HunterVenom, HunterRules.Trapper): Paralysis (paralysis: a slow from paralysisStacks of your poison) and
-- Corrosive Venom (corrosive: less armour while poisoned), then the Poisoned signal (Services/HunterVenomService).
function CombatService.ApplyPoison(player: Player, entity: any, options: any): boolean
	if overCap(player, entity) then
		return false
	end
	local opts = table.clone(options)
	opts.source = player
	local applied = StatusEffectService.Apply(entity, "poison", opts)
	local slow = hook(player, "poisonSlow")
	if applied and slow > 0 then
		StatusEffectService.Apply(entity, "slow", {
			duration = opts.duration,
			value = slow,
			source = player,
			skillId = "poisonSlow",
			category = "enemySlow",
		})
	end
	if not applied then
		return false
	end
	local venom = HunterVenom.RULES
	local paralysis = hook(player, "paralysis")
	if paralysis > 0 and HunterVenom.paralyzed(paralysis, StatusEffectService.StacksBy(entity, "poison", player)) then
		StatusEffectService.Apply(entity, "slow", {
			duration = venom.paralysisFor,
			value = venom.paralysisSlow,
			source = player,
			skillId = "venomParalysis",
			category = "enemySlow",
		})
	end
	if hook(player, "corrosive") > 0 then
		StatusEffectService.Apply(entity, "armorBreak", {
			duration = opts.duration,
			value = venom.corrosiveArmor,
			source = player,
			skillId = "corrosiveVenom",
			category = "enemyArmor",
			keepLonger = true,
		})
	end
	CombatService.Poisoned:Fire(player, entity, opts.skillId)
	return true
end

-- Cleric A (pakiet M, Logic/Mark) -------------------------------------------------------------------------------

local function markOptions(player: Player, value: number, duration: number, jump: number?): any
	return {
		duration = duration,
		value = value,
		source = player,
		skillId = Mark.KEY,
		category = "enemyWeak",
		ownOnly = true,
		jump = jump,
	}
end

-- HP and max HP of a monster or a player entity; nil for anything else.
local function entityHp(entity: any): (number?, number?)
	if entity.kind == "monster" and entity.monster then
		return entity.monster.hp, entity.monster.stats.maxHp
	elseif entity.player then
		return ResourceService.Get(entity.player), StatService.GetValue(entity.player, "maxHp")
	end
	return nil, nil
end

-- Before the damage of `player`'s skill hit on `entity` (hpAfter = the bearer's HP after it): the owner's running mark
-- lasts at least markRefresh s more and, under markExecute % HP, is armed (the entry's jump, read at the death).
local function markBefore(player: Player, entity: any, hpAfter: number, maxHp: number)
	local t = Workspace:GetServerTimeNow()
	local entries = StatusEffectService.Active(entity, "vulnerability")
	local live = Mark.current(entries, t) :: any
	if not live or live.source ~= player then
		return
	end
	local hit = Mark.onHit(entries, player, t, 0, hook(player, Mark.HOOKS.refresh))
	if hit then
		StatusEffectService.Apply(
			entity,
			"vulnerability",
			markOptions(player, live.value, hit.expiresAt - t, live.jump)
		)
	end
	if Mark.executes(hpAfter, maxHp, hook(player, Mark.HOOKS.execute)) then
		live.jump = SkillData.MARK.jumpRadius
	end
end

-- After `player`'s skill hit: a living enemy without a mark gets one (the mark hook = its vulnerability %).
local function markAfter(player: Player, entity: any)
	local vuln = hook(player, Mark.HOOKS.mark)
	if vuln <= 0 then
		return
	end
	local t = Workspace:GetServerTimeNow()
	local hit = Mark.onHit(StatusEffectService.Active(entity, "vulnerability"), player, t, vuln, 0)
	if not hit or hit.action ~= "new" then
		return
	end
	local hp, maxHp = entityHp(entity)
	local armed = hp ~= nil
		and maxHp ~= nil
		and entity.kind == "monster"
		and Mark.executes(hp, maxHp, hook(player, Mark.HOOKS.execute))
	StatusEffectService.Apply(
		entity,
		"vulnerability",
		markOptions(player, vuln, hit.expiresAt - t, if armed then SkillData.MARK.jumpRadius else nil)
	)
end

-- The death of a monster marked by `owner` (the mark's copy `effect`, `left` seconds of it): mana (markMana), the
-- blast around it (lastMark), the party heal (markTorch); an armed mark moves to the nearest unmarked monster.
local function markDeath(owner: Player, dead: any, position: Vector3, effect: any, left: number)
	local hooks: { [string]: number } = {}
	for _, id in Mark.HOOKS do
		hooks[id :: string] = hook(owner, id :: string)
	end
	local pay = Mark.payout(hooks, StatService.GetValue(owner, "maxMana"))
	local alive = not ResourceService.IsDead(owner)
	if alive and pay.mana > 0 then
		ResourceService.Add(owner, "mana", pay.mana)
	end
	if alive and pay.blast > 0 then
		local radius = SkillData.MARK.blastRadius
		local params: any = { kind = "magic", multiplier = pay.blast, canDodge = false, isSkill = true }
		local options: DealOptions = { noProc = true, delivery = "ranged", consumeShot = false }
		for _, other in EntityService.QueryMonsters(position, radius + 4) do
			local at = EntityService.Position(other)
			if
				other ~= dead
				and other.monster
				and other.monster:IsAlive()
				and at
				and Vector3.new(at.X - position.X, 0, at.Z - position.Z).Magnitude <= radius
			then
				CombatService.DealDamage(owner, other, params, nil, options)
			end
		end
	end
	if alive and pay.torch > 0 then
		for _, member in PartyService.MembersInRange(owner, position, SkillData.MARK.torchRadius) do
			local healed = ResourceService.Heal(member, StatService.GetValue(member, "maxHp") * pay.torch / 100, owner)
			local entity = EntityService.GetPlayerEntity(member)
			if healed > 0 and entity then
				queueFx(
					EntityService.Position(entity),
					{ k = "heal", e = entity.id, s = entity.id, a = math.floor(healed) }
				)
			end
		end
	end
	if effect.jump and effect.jump > 0 then
		local t = Workspace:GetServerTimeNow()
		local list: { Mark.Candidate } = {}
		for _, entity in EntityService.QueryMonsters(position, SkillData.MARK.jumpRadius + 4) do
			local p = EntityService.Position(entity)
			if entity ~= dead and p and entity.monster and entity.monster:IsAlive() then
				local marked = Mark.current(StatusEffectService.Active(entity, "vulnerability"), t) ~= nil
				table.insert(list, { id = entity.id, x = p.X, z = p.Z, marked = marked })
			end
		end
		local id = Mark.jumpTarget(position.X, position.Z, list)
		local target = if id then EntityService.Get(id) else nil
		if target then
			StatusEffectService.Apply(target, "vulnerability", markOptions(owner, effect.value, left, nil))
		end
	end
end

-- Kapłan A (pakiet C, Logic/Hammer) ------------------------------------------------------------------------------

-- Wave (stunSpread hook = % of the time): a stun of `source` on `entity` stuns the other enemies of `source` within
-- HAMMER.spreadRadius for that share of `duration`; never bosses or Elite II, the copies never spread again.
local function spreadStun(entity: any, source: Player, duration: number)
	local pct = hook(source, Hammer.HOOKS.stunSpread)
	local seconds = Hammer.spreadDuration(duration, pct)
	local at = EntityService.Position(entity)
	if seconds <= 0 or not at or source.Parent == nil then
		return
	end
	local reach = SkillData.HAMMER.spreadRadius + 4
	local byId: { [any]: any } = {}
	local list: { Hammer.Candidate } = {}
	local function consider(other: any)
		local p = EntityService.Position(other)
		if p and other ~= entity then
			byId[other.id] = other
			table.insert(list, { id = other.id, x = p.X, z = p.Z, bossLike = StatusEffectService.IsBossLike(other) })
		end
	end
	for _, other in EntityService.QueryMonsters(at, reach) do
		if other.monster and other.monster:IsAlive() and not other.monster:LockedFor(source) then
			consider(other)
		end
	end
	for _, other in EntityService.QueryPlayers(at, reach) do
		local p = other.player
		if p and p ~= source and playerAlive(p) and PvpService.CanAttack(source, p) then
			consider(other)
		end
	end
	for _, id in Hammer.spreadTargets(entity.id, at.X, at.Z, list) do
		local applied = StatusEffectService.Apply(byId[id], "stun", {
			duration = seconds,
			source = source,
			skillId = Hammer.SPREAD_KEY,
			notBoss = true,
			spreadCopy = true,
		})
		if applied then
			queueFx(at, { k = "trait", v = "stunSpread", s = entity.id, t = id })
		end
	end
end

-- Kapłan A (pakiet J, Logic/Hex) --------------------------------------------------------------------------------

local HEX = SkillData.HEX
local omenAt: { [any]: number } = {} -- entity id -> the last Ill Omen trip (Hex.omenFires)
-- SkillService breaks a player's channel, aim or beam (Skills/Context services.Interrupt); set in its Init
local interruptPlayer: ((target: Player) -> boolean)? = nil

function CombatService.SetInterrupt(fn: (target: Player) -> boolean)
	interruptPlayer = fn
end

local function hexEnemyAlive(source: Player, entity: any): boolean
	if entity.kind == "monster" then
		return entity.monster ~= nil and entity.monster:IsAlive() and not entity.monster:LockedFor(source)
	end
	local p = entity.player
	return p ~= nil and p ~= source and playerAlive(p) and PvpService.CanAttack(source, p)
end

-- After the player's stacks on `entity` changed to `stacks`: Doom (exposedCrit hook) and Ill Omen (illOmen hook;
-- `trip` = a stack was added, not the Cursed Chance hold).
local function hexFull(source: Player, entity: any, stacks: number, trip: boolean)
	local crit = hook(source, Hex.HOOKS.exposedCrit)
	if Hex.doomOn(stacks, crit) then
		StatusEffectService.Apply(entity, "exposedCrit", {
			duration = HEX.duration,
			value = crit,
			source = source,
			skillId = Hex.DOOM_KEY,
		})
	end
	local t = os.clock()
	if not trip or not Hex.omenFires(hook(source, Hex.HOOKS.illOmen) > 0, stacks, omenAt[entity.id], t) then
		return
	end
	omenAt[entity.id] = t
	StatusEffectService.TakeStacks(entity, "misfortune", source, Hex.KEY)
	local bossLike = StatusEffectService.IsBossLike(entity)
	local stun = Hex.omenOutcome(bossLike)
	if stun > 0 then
		-- a stun stops a monster's cast and wound-up blow itself (Monster.Step)
		StatusEffectService.Apply(entity, "stun", { duration = stun, source = source, skillId = Hex.KEY })
	elseif entity.monster then
		entity.monster:BreakBlow()
	end
	if entity.player and interruptPlayer then
		interruptPlayer(entity.player)
	end
	local at = EntityService.Position(entity)
	if at then
		queueFx(at, { k = "trait", v = "illOmen", s = entity.id, t = entity.id })
	end
end

-- One stack of `source`'s Misfortune on the enemy `entity` (misfortuneOnSkill hook = % per stack); true when applied.
function CombatService.AddHex(source: Player, entity: any): boolean
	local pct = hook(source, Hex.HOOKS.onSkill)
	if pct <= 0 or not entity or not hexEnemyAlive(source, entity) then
		return false
	end
	local cursed = hook(source, Hex.HOOKS.cursed) > 0
	local unit = Hex.unit(pct, StatusEffectService.IsBossLike(entity), cursed)
	local applied = StatusEffectService.Apply(entity, "misfortune", {
		duration = HEX.duration,
		value = unit,
		source = source,
		skillId = Hex.KEY,
		category = "enemyMiss",
		maxStacks = Hex.MAX,
	})
	if applied then
		hexFull(source, entity, StatusEffectService.StacksFrom(entity, "misfortune", source, Hex.KEY), true)
	end
	return applied
end

-- Black Cat: `entity` missed a blow; every player with stacks on it and the blackCat hook moves one stack on to the
-- nearest other enemy of theirs within HEX.catRadius that is not full (the missing one keeps its stacks).
local function hexMissed(entity: any)
	local at = EntityService.Position(entity)
	if not at then
		return
	end
	local sources: { Player } = {}
	for _, effect in StatusEffectService.Active(entity, "misfortune") do
		local source = effect.source
		if source and effect.skillId == Hex.KEY and source.Parent ~= nil and hook(source, Hex.HOOKS.blackCat) > 0 then
			table.insert(sources, source)
		end
	end
	for _, source in sources do
		local byId: { [any]: any } = {}
		local list: { Hex.Candidate } = {}
		local function consider(other: any)
			local p = EntityService.Position(other)
			if p and other ~= entity and hexEnemyAlive(source, other) then
				byId[other.id] = other
				local stacks = StatusEffectService.StacksFrom(other, "misfortune", source, Hex.KEY)
				table.insert(list, { id = other.id, x = p.X, z = p.Z, stacks = stacks })
			end
		end
		local reach = HEX.catRadius + 4
		for _, other in EntityService.QueryMonsters(at, reach) do
			consider(other)
		end
		for _, other in EntityService.QueryPlayers(at, reach) do
			consider(other)
		end
		local id = Hex.catTarget(entity.id, at.X, at.Z, list)
		if id ~= nil and CombatService.AddHex(source, byId[id]) then
			queueFx(at, { k = "trait", v = "blackCat", s = entity.id, t = id })
		end
	end
end

-- Cursed Chance: the enemies of `player` in combat within HEX.cursedRadius hold full stacks (refreshed each poll).
local function pollCursed(player: Player)
	if hook(player, Hex.HOOKS.cursed) <= 0 or not playerAlive(player) then
		return
	end
	local pct = hook(player, Hex.HOOKS.onSkill)
	local selfEntity = EntityService.GetPlayerEntity(player)
	local at = selfEntity and EntityService.Position(selfEntity)
	if pct <= 0 or not at then
		return
	end
	local function hold(other: any, inCombat: boolean)
		local p = EntityService.Position(other)
		if not p or not Hex.cursedHolds(true, inCombat, (p - at).Magnitude) then
			return
		end
		local applied = StatusEffectService.Apply(other, "misfortune", {
			duration = HEX.cursedHold,
			value = Hex.unit(pct, StatusEffectService.IsBossLike(other), true),
			source = player,
			skillId = Hex.KEY,
			category = "enemyMiss",
			maxStacks = Hex.MAX,
			stacks = Hex.MAX,
		})
		if applied then
			hexFull(player, other, Hex.MAX, false)
		end
	end
	for _, other in EntityService.QueryMonsters(at, HEX.cursedRadius) do
		local monster = other.monster
		if monster and hexEnemyAlive(player, other) then
			hold(other, monster.target ~= nil and (monster.state == "chase" or monster.state == "cast"))
		end
	end
	for _, other in EntityService.QueryPlayers(at, HEX.cursedRadius) do
		if other.player and hexEnemyAlive(player, other) then
			hold(other, PvpService.InPvpCombat(other.player))
		end
	end
end

-- Berserker (Blood Plague): fn(dead entity, position, effects: StatusEffectService.Snapshot read before the monster
-- was unregistered), deferred after a monster's death; WarriorService registers it, so this service never requires it.
export type DeathSpread = (dead: any, position: Vector3, effects: { any }) -> ()
local deathSpreaders: { DeathSpread } = {}

function CombatService.RegisterDeathSpread(fn: DeathSpread)
	table.insert(deathSpreaders, fn)
end

-- S76 (ROZWOJ 11.4): Contagion (poisonSpread hook + the breakpoint's spread) and Wounded Trail (a vulnerability's
-- jump). `effects` is StatusEffectService.Snapshot of the dead monster, read before it was unregistered; monsters only.
local function spreadOnDeath(dead: any, position: Vector3, effects: { any })
	local t = Workspace:GetServerTimeNow()
	local cured: { [Player]: boolean } = {}
	local function candidates(radius: number): { SkillGeom.Candidate }
		local list: { SkillGeom.Candidate } = {}
		for _, entity in EntityService.QueryMonsters(position, radius) do
			local p = EntityService.Position(entity)
			if entity ~= dead and p and entity.monster and entity.monster:IsAlive() then
				table.insert(list, { id = entity.id, x = p.X, z = p.Z })
			end
		end
		return list
	end
	for _, effect in effects do
		local source: Player? = effect.source
		local left = effect.expiresAt - t
		if not source or source.Parent == nil or left <= 0.1 then
			continue
		end
		if effect.kind == "vulnerability" and effect.skillId == Mark.KEY then
			markDeath(source, dead, position, effect, left)
			continue
		end
		if effect.kind == "poison" then
			-- Hunter A P6c: Forest Cure heals the source once per kill; Contagion / Epidemic pass the stacks on
			if not cured[source] then
				cured[source] = true
				local cure = hook(source, "forestCure")
				local me = EntityService.GetPlayerEntity(source)
				if cure > 0 and me and not ResourceService.IsDead(source) then
					local healed = ResourceService.Heal(
						source,
						HunterVenom.forestHeal(cure, StatService.GetValue(source, "maxHp")),
						source
					)
					if healed > 0 then
						queueFx(
							EntityService.Position(me),
							{ k = "heal", e = me.id, s = me.id, a = math.floor(healed) }
						)
					end
				end
			end
			local count = hook(source, "poisonSpread")
				+ (effect.spread or 0)
				+ HunterVenom.spreadCount(hook(source, "contagion"), hook(source, "epidemic"))
			if count <= 0 then
				continue
			end
			local radius = SkillData.POISON_SPREAD_RADIUS
			local stacks = math.max(1, effect.stacks or 1)
			local unit = effect.unit or effect.value / stacks
			for _, id in SkillGeom.spreadTargets(position.X, position.Z, candidates(radius), count, radius) do
				local target = EntityService.Get(id)
				if target then
					CombatService.ApplyPoison(source, target, {
						duration = left,
						value = unit,
						tickAmount = if effect.tickAmount then effect.tickAmount / stacks else nil,
						stacks = stacks,
						maxStacks = stacks,
						skillId = effect.skillId,
						category = effect.category,
						spread = effect.spread,
					})
				end
			end
		elseif effect.kind == "vulnerability" and effect.jump and effect.jump > 0 then
			local radius = effect.jump
			local id = SkillGeom.spreadTargets(position.X, position.Z, candidates(radius), 1, radius)[1]
			local target = if id then EntityService.Get(id) else nil
			if target then
				StatusEffectService.Apply(target, "vulnerability", {
					duration = left,
					value = effect.value,
					source = source,
					skillId = effect.skillId,
					category = effect.category,
					jump = effect.jump,
				})
			end
		end
	end
end

-- Living monsters within HOOK_RULES.perEnemy.radius of the player, at most HOOK_RULES.perEnemy.max
-- (ROZWOJ 10.3: Front Line, Menace). Players never count, also in PvP.
local function enemiesNear(player: Player): number
	local entity = EntityService.GetPlayerEntity(player)
	local position = entity and EntityService.Position(entity)
	if not position then
		return 0
	end
	local rules = HOOK_RULES.perEnemy
	local count = 0
	for _, other in EntityService.QueryMonsters(position, rules.radius) do
		if other.monster and other.monster:IsAlive() then
			count += 1
			if count >= rules.max then
				break
			end
		end
	end
	return count
end

local function hpFraction(player: Player): number
	local hp = ResourceService.Get(player)
	local maxHp = math.max(1, StatService.GetValue(player, "maxHp"))
	return hp / maxHp
end

-- S67 (STATY 8): the attacker's vs_<target class> and the target's res_<attacker class>; 1 without both characters.
local function classLineMul(player: Player, target: Player): number
	local mine: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local theirs: Types.CharacterData? = PlayerStateService.GetCharacter(target)
	if not mine or not theirs then
		return 1
	end
	return Damage.classLineMul(
		hook(player, Bonuses.classLine("vs_", theirs.class :: string)),
		hook(target, Bonuses.classLine("res_", mine.class :: string))
	)
end

-- Warrior tree A: other services add % damage of a player's hits on a target (WarriorService: challenged, Duel,
-- Arena Law); like the hook providers, so this service never requires them.
local offenseProviders: { (player: Player, targetEntity: any) -> number } = {}

function CombatService.RegisterOffenseProvider(provider: (player: Player, targetEntity: any) -> number)
	table.insert(offenseProviders, provider)
end

-- Strażnik (Warrior tree A, Iron Answer): multipliers of the threat a player's damage makes (1 = none).
local threatProviders: { (player: Player) -> number } = {}

function CombatService.RegisterThreatProvider(provider: (player: Player) -> number)
	table.insert(threatProviders, provider)
end

-- Damage multiplier from the attacker's legendary effects against this target.
local function offensiveMultiplier(player: Player, targetEntity: any): number
	local mult = 1
	local low, pvp = false, false
	if targetEntity.kind == "monster" then
		local monster = targetEntity.monster
		if monster.variant == "elite" or monster.variant == "elite2" then
			mult += hook(player, "eliteDamage") / 100
		elseif monster.variant == "boss" then
			mult += hook(player, "bossDamage") / 100
		end
		-- S67 (STATY 4): vs_<family> lines against monsters of that family (bosses and their adds too), no cap.
		local family = monster.def and monster.def.family
		if family then
			mult += hook(player, Bonuses.familyLine("vs_", family)) / 100
		end
		low = monster.hp / math.max(1, monster.stats.maxHp) < Combat.lowHpFraction
	elseif targetEntity.player then
		low = hpFraction(targetEntity.player) < Combat.lowHpFraction
		pvp = true
	end
	-- S64 (STATY 3, 5): executioner (legends, later the node) + Beheading, capped by Combat.executionerCap.
	if low then
		local traitPvp = if pvp then ItemTraits.pvpByHook.traitExecute else nil
		mult += Traits.executeBonus(hook(player, "executioner"), hook(player, "traitExecute"), traitPvp) / 100
	end
	-- S64: Easy Prey on slowed, rooted, frozen or stunned targets, whoever controlled them.
	local controlled = hook(player, "controlledDamage")
	if controlled > 0 then
		local traitPvp = if pvp then ItemTraits.pvpByHook.controlledDamage else nil
		mult += Traits.controlledBonus(controlled, StatusEffectService.SlowFactor(targetEntity), traitPvp) / 100
	end
	-- S65 (STATY 5): a glowing Runic Seal raises all the player's damage (ticks take dotBase after this).
	local state = attackers[player]
	local seal = state and state.seal
	if seal and seal.lit then
		local value = hook(player, "traitRuneSeal")
		mult += (if pvp then Traits.pvpValue(value, ItemTraits.pvpByHook.traitRuneSeal) else value) / 100
	end
	-- S65 (STATY 3): Frostbite on targets this player's ice slowed or froze.
	local frost = StatusEffectService.SourceValue(targetEntity, "frostbite", player)
	if frost > 0 then
		mult += (if pvp then frost * Combat.pvp.frostbite else frost) / 100
	end
	-- S141 (Logic/Chill): this player's Deep Chill (bosses and Elite II only)
	local deep = StatusEffectService.SourceValue(targetEntity, "deepChill", player)
	if deep > 0 then
		mult += deep / 100
	end
	-- S72 Menace (ROZWOJ 10.3): +damagePerEnemy % per living monster within 10 studs, at most 5.
	local perEnemy = hook(player, "damagePerEnemy")
	if perEnemy > 0 then
		mult += perEnemy * enemiesNear(player) / 100
	end
	-- Warrior tree A (WarriorService): challenged, Duel, Arena Law
	for _, provider in offenseProviders do
		mult += provider(player, targetEntity) / 100
	end
	-- S72 Fury (ROZWOJ 10.4): +furyDamage % per stack.
	local stacks = StatusEffectService.FuryStacks(player)
	if stacks > 0 then
		local perStack = hook(player, "furyDamage")
		if perStack > 0 then
			mult += stacks * perStack / 100
		end
	end
	return mult
end

-- The defender's "last stand" is an own damage-reduction entry in StatusEffectService since S53 (the provider
-- registered in Init), under the shared multiplicative cap.

-- Kill credit and rewards ----------------------------------------------------------------------------

-- Players who get EXP/gold/loot for a monster (DESIGN §15.1, §17): the top damage dealer, or their party
-- members within PARTY_RANGE of the monster (alive). The top damage dealer comes first. S134b: their EXP and gold
-- form a pool growing with the active, not carried members (Logic/PartyLoot, `poolMembers`).
local PARTY_RANGE = Progression.partyRange

-- audyt-spolecznosc 2026-12-15 (owner): when a player died (os.clock) and where, and when they last healed or shielded
-- someone else; a member killed in the fight keeps the EXP share and the quest credit of the kill (fallenOf).
local diedAt: { [Player]: { at: number, position: Vector3? } } = {}
local supportedAt: { [Player]: number } = {}

-- The second list (audyt-spolecznosc 2026-12-15): party members of the top damage dealer who are still dead, died at
-- most Progression.partyFallenSeconds ago within PARTY_RANGE of the monster and hit it or healed / shielded an ally in
-- that window before dying. They get the EXP share and the quest credit, never gold or loot (owner's answer).
function CombatService.ResolveKillCredit(monster: any): ({ Player }, { Player })
	local top = monster:TopDamager()
	-- /testmode: a kill counts for nobody (required here: this file is at Luau's 200 locals)
	if not top or require(script.Parent.Parent.TestMode).active() then
		return {}, {}
	end
	local credit = { top }
	local position = monster:Position()
	for _, member in PartyService.MembersInRange(top, position, PARTY_RANGE) do
		-- S157: a member over the monster's level cap gets no share (no EXP, gold, loot or quest credit)
		if member ~= top and not monster:LockedFor(member) then
			table.insert(credit, member)
		end
	end
	local fallen: { Player } = {}
	local now = os.clock()
	local window = Progression.partyFallenSeconds
	for _, member in PartyService.Members(top) do
		local death = diedAt[member]
		if
			member ~= top
			and death
			and now - death.at <= window
			and ResourceService.IsDead(member)
			and death.position ~= nil
			and position ~= nil
			and (death.position - position).Magnitude <= PARTY_RANGE
			and not monster:LockedFor(member)
		then
			local hit = (monster.damageBy[member] or 0) > 0
			local support = supportedAt[member]
			local helped = support ~= nil and support >= death.at - window
			if hit or helped then
				table.insert(fallen, member)
			end
		end
	end
	return credit, fallen
end

-- Q-typy-zadan (zabij.md: helping instead of stealing kills): the players a kill counts for in quests: the reward
-- credit (the top damage dealer and their party), then everyone who dealt at least QuestSpawnRules.credit.share of the
-- damage and is within credit.range, with their party members within range (alive). The level cap (S157) still applies.
function CombatService.ResolveQuestCredit(monster: any, credit: { Player }): { Player }
	local out: { Player } = table.clone(credit)
	if require(script.Parent.Parent.TestMode).active() then
		return out
	end
	local seen: { [Player]: boolean } = {}
	for _, player in out do
		seen[player] = true
	end
	local position = monster:Position()
	local range = QuestSpawns.Rules.credit.range
	local function add(player: Player)
		if seen[player] or player.Parent == nil or monster:LockedFor(player) then
			return
		end
		seen[player] = true
		table.insert(out, player)
	end
	for _, player in QuestSpawns.questCredit(monster.damageBy :: { [Player]: number }) do
		local model = player.Character
		local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		if root and (root.Position - position).Magnitude <= range then
			add(player)
			for _, member in PartyService.MembersInRange(player, position, range) do
				add(member)
			end
		end
	end
	return out
end

-- S134b: the credited players for the party pool (Logic/PartyLoot): level and whether they fought. Active = in
-- combat (ResourceService.MarkCombat: hits, casts incl. heals and shields, being hit) or damage on this monster; the
-- top damage dealer always counts.
local function poolMembers(credit: { Player }, monster: any, fallen: { Player }?): { PartyLoot.Member }
	local members: { PartyLoot.Member } = {}
	for i, player in credit do
		local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
		table.insert(members, {
			level = if character then character.level else 0,
			active = i == 1 or ResourceService.InCombat(player) or (monster.damageBy[player] or 0) > 0,
		})
	end
	-- audyt-spolecznosc 2026-12-15: members killed in the fight fought, so they grow the EXP pool (after the living)
	for _, player in (fallen or {}) :: { Player } do
		local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
		table.insert(members, { level = if character then character.level else 0, active = true })
	end
	return members
end

-- EXP and gold for one credited player; `baseExp` = their share of the kill's EXP pool (S134b, Logic/PartyLoot:
-- with the kind reward, the area profile's EXP multiplier (S33) and the class variety bonus (S60), before the
-- level difference), `goldShare` = their gold (already with the area's gold multiplier and the pool);
-- `luckGold` = Fortune's gold % (S60), added to the player's own goldBonus.
-- `expOnly` (audyt-spolecznosc 2026-12-15): a member killed in the fight, EXP without gold or the kill heal.
local function reward(
	player: Player,
	monster: any,
	baseExp: number,
	goldShare: number,
	luckGold: number,
	expOnly: boolean?
)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return
	end
	local level = monster.stats.level
	-- S32: gold also drops for monsters far below (goldLevelMultiplier).
	local exp = math.floor(baseExp * Exp.levelDiffMultiplier(character.level, level) + 0.5)
	-- S98: quest EXP budget (Data/QuestBudget): quests replace part of the grinding. The receiver's own level (every
	-- party member has its own multiplier); dungeon bosses never come here (their EXP stays).
	exp = math.floor(exp * QuestBudget.monsterExpMul(character.level) + 0.5)
	local goldBonus = StatService.GetValue(player, "goldBonus")
	local goldMul = MonsterStats.goldLevelMultiplier(character.level, level)
	local gold = if expOnly then 0 else math.floor(goldShare * goldMul * (1 + (goldBonus + luckGold) / 100) + 0.5)
	local expBonus = StatService.GetValue(player, "expBonus")
	-- S134d: a player in Auto Hunt gets x Progression.autoGrindExpPct / GoldPct after the pool, the level difference
	-- and the quest budget, with the EXP source "autoGrind" (never in the weekly ranking). Per player: a party member
	-- who plays by hand gets the full reward of the same kill.
	local source = "monster"
	-- powroty/rankingi 2026-12-15: a monster pulled by the Cloak of Luring (LureService marks it) is not counted for
	-- the weekly ranking (the source "lure" is outside Data/Leaderboards.WEEK_SOURCES): the ranking never depends on a
	-- purchase (DESIGN-17 §0.2). The EXP itself stays.
	if monster.lured == true then
		source = "lure"
	end
	local hooks = autoGrindHooks
	if hooks and hooks.active(player) then
		exp, gold, source = AutoGrind.reward(exp, gold)
		local rewarded = hooks.rewarded
		if rewarded then
			rewarded(player, exp, gold) -- walka-A
		end
	end
	LevelService.GiveExp(player, exp, source)
	if gold > 0 then
		local balance = PlayerStateService.Update(player, { "character", "gold" }, function(current: number)
			return current + gold
		end)
		Analytics.gold(player, gold, balance, source)
	end
	-- killHeal: lines, legends and Reaping (S64, the axe's trait); monsters only, so never in PvP. S88: capped by
	-- Traits.killHeal (the lifesteal cap).
	local killHeal = Traits.killHeal(hook(player, "killHeal"))
	if killHeal > 0 then
		local healed = ResourceService.Heal(player, StatService.GetValue(player, "maxHp") * killHeal / 100)
		local entity = EntityService.GetPlayerEntity(player)
		if healed > 0 and entity then
			queueFx(
				EntityService.Position(entity),
				{ k = "heal", e = entity.id, s = entity.id, a = math.floor(healed) }
			)
		end
	end
	local shownExp = if character.level >= 100 then 0 else math.floor(exp * (1 + expBonus / 100))
	Net.Fire(player, "CombatFx", { { k = "reward", exp = shownExp, gold = gold } })
end

local function onMonsterDied(monster: any)
	-- S76: the dead monster's effects now, before MonsterService unregisters it (the move is deferred: a tick may be
	-- walking the effect table right now)
	local dead = monster.entity
	if dead then
		local effects = StatusEffectService.Snapshot(dead)
		local at = monster:Position()
		if #effects > 0 and at then
			task.defer(spreadOnDeath, dead, at, effects)
			-- Berserker (Blood Plague): WarriorService moves the bleeds
			for _, spread in deathSpreaders do
				task.defer(spread, dead, at, effects)
			end
		end
	end
	for i = #redZones, 1, -1 do
		if redZones[i].monster == monster then
			table.remove(redZones, i)
		end
	end
	local credit, fallen = CombatService.ResolveKillCredit(monster)
	local areaId = monster.model:GetAttribute("AreaId") :: string?
	local luck: Luck.MonsterLuck? = nil
	-- S149: the world boss's helpers (noReward) give neither EXP nor gold
	if not monster.isBoss and not monster.noReward then
		-- S60: luck of the credited group (best dropBonus + Fortune, one cap) and the class variety bonus.
		local members: { Luck.Member } = {}
		local classes: { string } = {}
		for _, player in credit do
			local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
			table.insert(members, {
				name = if character then character.name else player.Name,
				dropBonus = StatService.GetValue(player, "dropBonus"),
				luck = pathService().GetLuck(player),
			})
			table.insert(classes, if character then character.class else "")
		end
		local groupLuck = Luck.monster(members)
		luck = groupLuck
		local varietyMul = PartyBonus.expMul(classes)
		-- S33: the area profile scales the kill's EXP and gold before the party pool (quests are not affected).
		local mods = AreaProfiles.modsOf(areaId)
		-- Boss helpers (2026-10-10) give EXP but no gold.
		local total = if monster.summoned
			then 0
			else math.max(
				1,
				math.floor(
					MonsterStats.gold(monster.stats.level, monster.variant, rng:next())
							* MonsterStats.kindReward(monster.def, monster.variant)
							* mods.goldMul
						+ 0.5
				)
			)
		-- S32: tougher kinds pay more EXP and gold (MonsterStats.kindReward). S134b: one pool per kill, the shares by
		-- Logic/PartyLoot (solo unchanged).
		local level = monster.stats.level
		local pool = poolMembers(credit, monster, fallen)
		local livingPool = table.move(pool, 1, #credit, 1, {})
		-- S134d: an Invasion zone monster pays x its expMul
		local expTotal = Exp.monsterExp(level, monster.variant)
			* MonsterStats.kindReward(monster.def, monster.variant)
			* (mods.expMul * varietyMul)
			* (monster.expMul or 1)
		local expShares = PartyLoot.expShares(expTotal, pool, level)
		-- audyt-spolecznosc 2026-12-15: gold among the living only; the fallen get their EXP share (after the living)
		local shares = PartyLoot.goldShares(total, livingPool, level, rng)
		for i, player in credit do
			reward(player, monster, expShares[i], shares[i], groupLuck.gold)
		end
		for j, player in fallen do
			reward(player, monster, expShares[#credit + j], 0, 0, true)
		end
	end
	local position = monster:Position()
	TreeHooks.onEnemyDeath(monster.entity, position, monster.killedBy) -- drzewka 2.0: effects still readable
	local zone = ZoneService.ZoneAt(position, "city")
	local info: KillInfo = {
		monsterId = monster.def.id,
		variant = monster.variant,
		level = monster.stats.level,
		position = position,
		mapId = zone.map,
		entityId = if monster.entity then monster.entity.id else "",
		boss = monster.isBoss == true,
		noLoot = monster.summoned == true or monster.noReward == true,
		areaId = areaId,
		dropLevel = Loot.dropBaseLevel(monster.stats.level, monster.variant, monster.levelCap),
		luck = luck,
		finisher = monster.killedBy,
		lair = MonsterService.LairOf(monster),
		fallen = if #fallen > 0 then fallen else nil,
		questCredit = CombatService.ResolveQuestCredit(monster, credit),
	}
	CombatService.MonsterKilled:Fire(info, credit, credit[1])
	-- Clear player targets pointing at the corpse.
	for _, state in attackers do
		if state.target == info.entityId then
			state.target = nil
		end
	end
end

-- Damage pipeline --------------------------------------------------------------------------------------

-- Warrior tree A (Bleed Burst): `amount` of the player's damage at once on `entity` (a monster or an attackable
-- player), no roll, no multipliers (the bleed ticks had them), shown as a bleed number. Returns what was dealt.
function CombatService.DotBurst(player: Player, entity: any, amount: number): number
	if amount <= 0 or not entity or overCap(player, entity) then
		return 0
	end
	local selfEntity = EntityService.GetPlayerEntity(player)
	local at = EntityService.Position(entity)
	local dealt = 0
	if entity.kind == "monster" and entity.monster and entity.monster:IsAlive() then
		local taken = entity.monster:TakeDamage(amount, player)
		dealt = if type(taken) == "number" then taken else amount
	elseif entity.kind == "player" and entity.player and PvpService.CanAttack(player, entity.player) then
		local _, filtered = ResourceService.Damage(entity.player, amount, "bleed")
		dealt = filtered
	else
		return 0
	end
	if at then
		queueFx(at, {
			k = "dmg",
			e = entity.id,
			s = if selfEntity then selfEntity.id else nil,
			a = math.floor(dealt),
			c = false,
			d = false,
			el = DamageText.dotElement("bleed"),
		})
	end
	return dealt
end

-- S77 (ROZWOJ 11.5): Spotting. Basic attacks, Aimed Shot and the Royal Falcon's strikes leave a short vulnerability
-- (enemyWeak: the strongest counts, so it fills the gaps between Hunter's Marks). Nothing without the node.
-- Audit pvp_strefy P7 (2026-12-15): the skill id of the PvP blow `target` is taking right now (nil: a basic attack or
-- no blow); read inside ResourceService.Damaged (BountyService: the last blow on the death card).
function CombatService.IncomingSkill(target: Player): string?
	local hit = incoming[target]
	return if hit then hit.skill else nil
end

function CombatService.Spot(player: Player, entity: any)
	local value = hook(player, "spotOnHit")
	if value <= 0 then
		return
	end
	value += hook(player, "spotBonus")
	StatusEffectService.Apply(entity, "vulnerability", {
		duration = HOOK_RULES.spot.duration,
		value = value,
		source = player,
		skillId = "scout_spotting",
		category = "enemyWeak",
	})
end

-- Deals damage from a player to an entity with the given params. Returns the Damage.Result or nil when the
-- hit was not allowed. Skills (S05) use this too.
export type DealOptions = {
	-- extra multiplier: skill passives (elementalist, divine wrath) x weapon speed normalisation (S54, Skills.speedFactor)
	multiplier: number?,
	consumeShot: boolean?, -- default true: consumes "nextShot" / "guaranteedCrit"
	keepCrit: boolean?, -- S144: a sure crit of its own (Dead Eye) leaves "guaranteedCrit" (nextShot is still consumed)
	skill: string?, -- S28: skill id shown with the damage number (bigger numbers, the name on the first hit)
	noProc: boolean?, -- S63: no on-hit effects: second hits, counters, splashes, arcs, pierce, pulses
	basic: boolean?, -- S63: basic attack: full on-hit chance; S62 basicDmg; S65 rhythm
	area: boolean?, -- S63: area skill hit: chance x Combat.areaProcShare per target
	delivery: ("melee" | "ranged")?, -- S64: kind of blow for the target's melee / ranged protection (PvP)
	counter: boolean?, -- Czempion: a counter of tryCounter (Master Counter's stun, WarriorService)
}

-- On-hit effects of item traits and lines (S63, STATY 5) -----------------------------------------------------

local function maxResourceOf(player: Player): (Types.ResourceId?, number)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local class = character and Classes.get(character.class)
	if not class then
		return nil, 0
	end
	if class.resource == "mana" and character then
		-- 2026-12-11: returns on mana follow the level's mana flow (Skills.manaFlow), as costs and regeneration do
		return class.resource, StatService.GetValue(player, "maxMana") * Skills.manaFlow(character.level)
	end
	return class.resource, StatService.GetValue(player, "maxEnergy")
end

-- resourceOnHit (STATY 4, 6): at most Combat.resourceOnHitCap % of the maximum per hit, once per resourceOnHitGap.
-- The legendary manaOnHit stays separate.
local function refundResource(player: Player)
	local pct = hook(player, "resourceOnHit")
	if pct <= 0 then
		return
	end
	local state = attackerState(player)
	local resource, maxResource = maxResourceOf(player)
	local amount = Traits.resourceOnHit(pct, maxResource, state.resourceAt, os.clock())
	if resource and amount > 0 then
		ResourceService.Add(player, resource, amount)
		state.resourceAt = os.clock()
	end
end

-- Rolls `chance` % (no roll at 0).
local function roll(chance: number): boolean
	return chance > 0 and rng:chance(chance / 100)
end

-- Every-hit effects of an area skill still roll the area share.
local function everyHit(share: number): boolean
	return share >= 1 or rng:chance(share)
end

local function applyTraitEffect(
	player: Player,
	target: any,
	entry: ItemTraits.OnHitEntry,
	grown: number,
	line: number,
	share: number,
	hit: number,
	pvp: boolean
)
	local spec = entry.onHit
	local effect = spec.effect
	if effect == "bleed" or effect == "poison" then
		local chance = Traits.chance(if grown > 0 then spec.chance or 0 else 0, line, share)
		if not roll(chance) then
			return
		end
		-- The trait's grown % when the weapon carries it; the line alone gives its own %.
		local pct = if grown > 0 then grown else spec.linePct or 0
		local bonus = CombatService.DotBonus(player, effect)
		-- Wound from the line and from the axe share one key: 3 stacks together.
		local options = {
			duration = spec.duration,
			value = pct,
			source = player,
			tickAmount = Traits.dotTick(hit, pct, spec.duration, bonus),
			maxStacks = spec.maxStacks,
			skillId = EffectStack.ITEM,
			healCut = if pvp and grown > 0 then spec.healCut else nil,
			-- S65 (ROZWOJ 7.2): a refresh adds the unpaid rest, at most maxStacks sums of one hit.
			accumulate = true,
		}
		if effect == "poison" then
			CombatService.ApplyPoison(player, target, options) -- S76: poisonSlow
		else
			StatusEffectService.Apply(target, effect, options)
		end
		if grown > 0 and spec.attackSlow then
			StatusEffectService.Apply(target, "attackSlow", {
				duration = spec.duration,
				value = spec.attackSlow,
				source = player,
				skillId = EffectStack.ITEM,
				category = "enemyAttackSlow",
			})
		end
	elseif effect == "armorBreak" then
		if grown <= 0 or not everyHit(share) then
			return
		end
		StatusEffectService.Apply(target, "armorBreak", {
			duration = spec.duration,
			value = grown,
			source = player,
			maxStacks = if pvp then Combat.pvp.armorBreakStacks else spec.maxStacks,
			skillId = EffectStack.ITEM,
			category = "enemyArmor",
		})
	elseif effect == "weaken" then
		if grown <= 0 or not everyHit(share) then
			return
		end
		StatusEffectService.Apply(target, "weaken", {
			duration = spec.duration,
			value = if pvp then Traits.pvpValue(grown, entry.trait.pvp) else grown,
			source = player,
			skillId = EffectStack.ITEM,
			category = "enemyDamageDown",
		})
	elseif effect == "harass" then
		if not roll(Traits.chance(grown, 0, share)) then
			return
		end
		StatusEffectService.Apply(target, "slow", {
			duration = spec.duration,
			value = spec.slow,
			source = player,
			skillId = EffectStack.ITEM,
			category = "enemySlow",
		})
		StatusEffectService.Apply(target, "attackSlow", {
			duration = spec.duration,
			value = spec.attackSlow,
			source = player,
			skillId = EffectStack.ITEM,
			category = "enemyAttackSlow",
		})
	elseif effect == "shock" then
		local state = attackerState(player)
		local clock = os.clock()
		local gap = spec.gap or 0
		if
			StatusEffectService.IsBossLike(target)
			or not Traits.gapReady(state.shockAt[target.id], clock, gap)
			or not roll(Traits.chance(grown, 0, share))
		then
			return
		end
		local stunned = StatusEffectService.Apply(target, "stun", {
			duration = spec.duration,
			source = player,
			skillId = EffectStack.ITEM,
			notBoss = spec.notBoss,
		})
		if stunned then
			for id, at in state.shockAt do
				if clock - at >= gap then
					state.shockAt[id] = nil
				end
			end
			state.shockAt[target.id] = clock
			if target.kind == "monster" and target.monster then
				target.monster:DelayAttack(
					if StatusEffectService.IsBossLike(target) then Traits.bossStun(spec.duration) else spec.duration,
					spec.delayShare or 0
				)
			end
		end
	end
end

-- S63 (STATY 5): on-hit effects of item traits and lines; `hit` is the hit before Combat.pvpModifier.
local function applyOnHit(player: Player, target: any, hit: number, options: DealOptions?, pvp: boolean)
	local share = Traits.procShare(options)
	if share <= 0 then
		return
	end
	for _, entry in ItemTraits.onHitList do
		local grown = hook(player, entry.trait.hook :: string) -- trait value x strength, 0 without the weapon
		local line = if entry.onHit.line then hook(player, entry.onHit.line) else 0
		if grown > 0 or line > 0 then
			applyTraitEffect(player, target, entry, grown, line, share, hit, pvp)
		end
	end
	refundResource(player)
end

-- Block and counter (S64) ----------------------------------------------------------------------------------

-- S64 (STATY 3): every block heals blockHeal % max HP (Parry trait, grown with rarity); half vs players. No heal
-- source, like lifesteal and killHeal: no PvP HealScale, not in the fight summary.
local function onBlock(player: Player, entity: any?, pvp: boolean)
	-- S143 (Logic/Block): Vindicate counts the blocks of the last BLOCK.window seconds
	local state = attackerState(player)
	state.blocks = Block.record(state.blocks or {}, os.clock(), SkillData.BLOCK.window)
	-- ROZWOJ 10.3: Block returns energy; only with block from path nodes (Parry alone gives none)
	if CombatService.NodeHook(player, "block") > 0 or CombatService.NodeHook(player, "parry") > 0 then
		ResourceService.Add(player, "energy", HOOK_RULES.blockEnergy)
	end
	local heal = hook(player, "blockHeal")
	if pvp then
		heal = Traits.pvpValue(heal, ItemTraits.pvpByHook.blockHeal)
	end
	if heal <= 0 then
		return
	end
	local healed = ResourceService.Heal(player, StatService.GetValue(player, "maxHp") * heal / 100)
	if healed > 0 and entity then
		queueFx(EntityService.Position(entity), { k = "heal", e = entity.id, s = entity.id, a = math.floor(healed) })
	end
end

-- Warrior tree A (Data/WarriorRules.parry): the block chance of a regular blow on `player` (block + parry share one
-- chance and the cap) and whether a "block" roll is a parry (the parry hook, a two-handed weapon, no shield).
local function guardOf(player: Player, pvp: boolean): (number, boolean)
	local parry = hook(player, "parry")
	-- Strażnik (Living Fortress, Iron Wall): the blockCap hook raises the shared cap
	local cap = WarriorHooks.blockCap(Combat.blockCap, hook(player, "blockCap"), WarriorRules.blockCap.max)
	local chance = WarriorHooks.guardChance(hook(player, "block"), parry, cap, pvp, Combat.pvp.block)
	if parry <= 0 then
		return chance, false
	end
	local types = EquipmentService.WeaponTypes(player)
	local twoHanded = WarriorRules.parry.twoHanded[types.main or ""] == true
	return chance, WarriorHooks.parries(parry, twoHanded, Block.hasShield(types.offhand))
end

-- A parried blow lands after all: rolled again without dodge, miss or block, at WarriorRules.parry.mul of its damage.
-- The second result: the blow's damage before the parry (Strażnik: Spiked Shield).
local function landParry(attacker: any, defender: any, params: Damage.Params): (Damage.Result, number)
	local again = table.clone(params)
	again.canDodge = false
	again.block = nil
	local landed = Damage.computeDamage(attacker, defender, again, rng)
	local full = landed.amount
	landed.amount = WarriorHooks.parried(landed.amount, WarriorRules.parry.mul)
	if landed.dotBase then
		landed.dotBase = WarriorHooks.parried(landed.dotBase, WarriorRules.parry.mul)
	end
	return landed, full
end

-- Strażnik (Warrior tree A: Spiked Shield, Iron Answer): tells WarriorService the player guarded a blow. A full block
-- (`full` nil) rolls the blow again without the guard, only when the blockThorns hook needs its size.
local function guarded(
	player: Player,
	attackerEntity: any?,
	attacker: any,
	defender: any,
	params: Damage.Params,
	full: number?,
	landed: number,
	pvp: boolean
)
	local size = full or 0
	if full == nil and hook(player, "blockThorns") > 0 then
		local again = table.clone(params)
		again.canDodge = false
		again.block = nil
		size = Damage.computeDamage(attacker, defender, again, rng).amount
	end
	CombatService.Guarded:Fire(player, attackerEntity, size, landed, pvp)
end

-- Defined after DealDamage (it calls it); the PvP branch of DealDamage calls it too.
local tryCounter: (defender: Player, attackerEntity: any, pvp: boolean) -> ()

-- S65 (STATY 5): Saving Blow: `amount` x pct % heals the most wounded ally within the radius (heal multipliers of
-- Context.healFrom), or the bearer like lifesteal: no multipliers, only the room left under the lifesteal cap.
local function savingBlow(player: Player, selfEntity: any, attacker: Damage.Attacker, amount: number, pvp: boolean)
	local value = hook(player, "traitSavingBlow")
	local position = selfEntity and EntityService.Position(selfEntity)
	if value <= 0 or not position then
		return
	end
	local pct = if pvp then Traits.pvpValue(value, ItemTraits.pvpByHook.traitSavingBlow) else value
	local ally = Context.mostWounded(player, position, traitParam("savingBlow", "radius"), nil)
	if not ally then
		return
	end
	if ally ~= player then
		Context.healFrom(player, ally, amount * pct / 100)
		return
	end
	-- The same lifesteal Damage.computeDamage used for this hit (halved against players, S63).
	local lifesteal = (attacker.lifesteal or 0) * (if pvp then Combat.pvp.lifesteal else 1)
	local share = Traits.savingSelfShare(pct, lifesteal)
	local healed = ResourceService.Heal(player, math.floor(amount * share / 100))
	if healed > 0 then
		queueFx(position, { k = "heal", e = selfEntity.id, s = selfEntity.id, a = math.floor(healed) })
	end
end

-- Cleric A (pakiet H, Poured Light, Logic/Frontline.pouredShares): the damageHealsParty hook's share of a hit heals
-- the wounded allies within Data/Skills.FRONTLINE.partyRadius of the attacker (never the attacker), split evenly,
-- through Context.healFrom (heal bonuses, PvP scale, the fight summary).
local function pouredLight(player: Player, selfEntity: any, dealt: number)
	local pct = hook(player, Frontline.HOOKS.damageHealsParty)
	local at = if pct > 0 and selfEntity then EntityService.Position(selfEntity) else nil
	if not at then
		return
	end
	local allies: { Player }, fractions: { number } = {}, {}
	for _, ally in Context.alliesInCircle(player, at, SkillData.FRONTLINE.partyRadius) do
		if ally ~= player then
			local maxHp = StatService.GetValue(ally, "maxHp")
			table.insert(allies, ally)
			table.insert(fractions, if maxHp > 0 then ResourceService.Get(ally) / maxHp else 1)
		end
	end
	for i, amount in Frontline.pouredShares(dealt, pct, fractions) do
		if amount > 0 then
			Context.healFrom(player, allies[i], amount)
		end
	end
end

function CombatService.DealDamage(
	player: Player,
	targetEntity: any,
	baseParams: Damage.Params,
	style: string?,
	options: DealOptions?
): Damage.Result?
	local attacker = playerCombat(player)
	if not attacker then
		return nil
	end
	-- Owner 2026-10-20 / S157: no hit at all on a locked monster (no number, no procs; areas and pets skip it before)
	if overCap(player, targetEntity) then
		lockToast(player, targetEntity)
		return nil
	end
	-- Any attack ends the attacker's respawn protection (S22).
	StatusEffectService.BreakRespawnShield(player)
	-- Przegląd Łowcy A K1: the target is valid before any one-shot buff or shot modifier spends itself (a dead monster,
	-- a player one may not attack); the branches below check it again.
	if targetEntity.kind == "monster" then
		if not targetEntity.monster or not targetEntity.monster:IsAlive() then
			return nil
		end
	elseif
		not targetEntity.player
		or not PvpService.CanAttack(player, targetEntity.player)
		or not playerAlive(targetEntity.player)
	then
		return nil
	end
	local selfEntity = EntityService.GetPlayerEntity(player)
	local params = table.clone(baseParams)
	if options and options.basic then
		params.basic = true -- S62 basicDmg
	end
	-- Kapłan A (Z): a keystone drawback, no crit at all (a guaranteedCrit stays unspent)
	local noCrit = Drawbacks.on(hook(player, Drawbacks.HOOKS.noCrit))
	if noCrit then
		params.noCrit = true
	end
	local extra = if options and options.multiplier then options.multiplier else 1
	-- One-shot buffs from the Hunter tree.
	if selfEntity and not (options and options.consumeShot == false) then
		if
			not (options and options.keepCrit)
			and not noCrit
			and StatusEffectService.Has(selfEntity, "guaranteedCrit")
		then
			params.forceCrit = true
			StatusEffectService.Remove(selfEntity, "guaranteedCrit")
		end
		local bonus = StatusEffectService.Consume(selfEntity, "nextShot")
		if bonus then
			extra *= 1 + bonus / 100
		end
	end
	-- Hunter A (P0): shot modifiers (Focus, Momentum, Trophy rules); none registered = no change. Runs after the target
	-- checks above; what a modifier spends or applies on the target goes in its `landed` callback (only a hit that is
	-- not dodged).
	local pierce = 0
	local landed: { () -> () }? = nil
	if #shotModifiers > 0 then
		for _, modifier in shotModifiers do
			local mul, crit, extraPierce, onLanded = modifier(player, targetEntity, params, options)
			extra *= mul
			if crit then
				params.forceCrit = true
			end
			if extraPierce and extraPierce > pierce then
				pierce = extraPierce
			end
			if onLanded then
				landed = landed or {}
				table.insert(landed :: { () -> () }, onLanded)
			end
		end
	end
	-- S77: Draw a Bead, only the caster's hits (ROZWOJ 11.3).
	local sight = StatusEffectService.FromSource(targetEntity, "sighted", player)
	if sight and sight.stats then
		-- S142: on top of the skill's own crit (Logic/Shock: Lightning Bolt, Overcharge)
		params.critAdd = (params.critAdd or 0) + (sight.stats.critChance or 0)
		params.critDmgAdd = (params.critDmgAdd or 0) + (sight.stats.critDmg or 0)
	end
	-- Kapłan A (pakiet J, Doom): full Misfortune stacks, every attacker's hits crit more (x pvp.misfortune on players)
	local doom = Hex.critBonus(StatusEffectService.Max(targetEntity, "exposedCrit"), targetEntity.kind == "player")
	if doom > 0 then
		params.critAdd = (params.critAdd or 0) + doom
	end
	-- Hunter's Mark and other vulnerabilities on the target.
	-- Pakiet M: the Slayer's mark (ownOnly) counts only for its owner.
	extra *= 1 + StatusEffectService.VulnerabilityFor(targetEntity, player) / 100
	-- S77: Weak Spot. Hits on the selected target build stacks (+1% each, up to the hook); a new target resets them.
	-- Hits on other enemies neither build nor reset; noProc hits (falcon, splash, a pierce's second target) do not count.
	local weakState: Attacker? = nil
	local maxStacks = hook(player, "weakSpot")
	if maxStacks > 0 and not (options and options.noProc) then
		local state = attackerState(player)
		if state.target == targetEntity.id then
			if state.weakTarget ~= targetEntity.id then
				state.weakTarget = targetEntity.id
				state.weakStacks = 0
			end
			extra *= 1 + (state.weakStacks or 0) * HOOK_RULES.weakSpotPerStack / 100
			weakState = state
		end
	end
	local targetPosition = EntityService.Position(targetEntity)
	-- Pakiet M (Logic/Mark): a skill's own hit (not a basic attack, splash, tick or second hit) marks.
	local markSkillHit = options ~= nil and options.skill ~= nil and not options.basic and not options.noProc
	local result: Damage.Result
	local pvpTarget: Player? = nil -- S64: the target player of the PvP branch (counter)
	local pvpRegular = false
	local pvpImmune = false -- the PvP target took nothing through invulnerability (no Fury, like an invulnerable boss)

	if targetEntity.kind == "monster" then
		local monster = targetEntity.monster
		if not monster or not monster:IsAlive() then
			return nil
		end
		local defender = MonsterStats.asDefender(monster.stats)
		-- S62: armour break goes to Damage.defenseOf (before pierce). S63: strongest skill + strongest item (<= 50).
		local monsterParams = table.clone(params)
		monsterParams.armorBreak = StatusEffectService.CategoryValue(targetEntity, "enemyArmor")
		-- Czempion (Weak Spot, Data/WarriorRules.champion.weakSpot): the shred adds to the skills' break, one cap
		local shred = 0
		for _, effect in StatusEffectService.Active(targetEntity, "armorBreak") do
			if effect.skillId == WarriorRules.champion.weakSpot.skillKey then
				shred = math.max(shred, effect.value)
			end
		end
		if shred > 0 then
			monsterParams.armorBreak = math.min(BuffCategories.caps.enemyArmor, (monsterParams.armorBreak or 0) + shred)
		end
		-- S66 (STATY 6): monsters dodge only basic attacks (and their second hits and counters, all `basic`).
		monsterParams = Damage.paramsVsMonster(monsterParams, options ~= nil and options.basic == true)
		result = Damage.computeDamage(attacker, defender, monsterParams, rng)
		if not result.dodged then
			result.amount = math.max(1, math.floor(result.amount * offensiveMultiplier(player, targetEntity) * extra))
		end
		local override = attackerState(player).damageOverride
		if override and not result.dodged then
			result.amount = override
		end
		-- audit lochy 2026-12-15: a boss bound by its script takes more (Azgor in the Chains: monster.damageTakenMul)
		if monster.damageTakenMul and not result.dodged then
			result.amount = math.floor(result.amount * monster.damageTakenMul)
		end
		if monster.invulnerable then
			result.amount = 0
		end
		result.dotBase = if result.dodged then 0 else result.amount
		-- lifesteal is a share of the damage dealt: after the multipliers above, none from an invulnerable monster
		result.lifesteal = if result.dodged then 0 else Damage.lifestealOf(result.amount, attacker.lifesteal, false)
		if style and selfEntity then
			local weaponType, element = weaponFx(player)
			queueFx(
				targetPosition,
				{ k = "atk", s = selfEntity.id, t = targetEntity.id, st = style, w = weaponType, el = element }
			)
		end
		-- S29: every resolved hit shows a number; an untouchable boss shows "Immune". S162e: an evading monster
		-- (Logic/Pursuit) shows "Evade" instead.
		local untouched = monster.invulnerable and not result.dodged
		local event: FxEvent = {
			k = "dmg",
			e = targetEntity.id,
			s = if selfEntity then selfEntity.id else nil,
			a = result.amount,
			c = result.crit,
			d = result.dodged,
			im = if untouched and not monster.evading then true else nil,
			ev = if untouched and monster.evading then true else nil,
			sk = options and options.skill,
		}
		queueFx(targetPosition, event)
		-- Pakiet M: the owner's skill hit refreshes and arms the mark before a killing blow snapshots it.
		if markSkillHit and not result.dodged then
			markBefore(player, targetEntity, math.max(0, monster.hp - result.amount), monster.stats.maxHp)
		end
		if result.amount > 0 then
			monster:TakeDamage(result.amount, player)
			-- walka-B: the killing blow says so (the client's hit recipe: its freeze, flash, sound and the fall); the
			-- batch goes out after this, so the queued event still takes the flag
			if not monster:IsAlive() then
				event.kb = true
			end
		end
		if result.dodged and not monster.invulnerable then
			monster:AddThreat(player, 0) -- S66: a dodged hit still starts the fight and pulls the group
		end
	else
		local target = targetEntity.player :: Player
		local allowed = PvpService.CanAttack(player, target)
		if not allowed or not playerAlive(target) then
			return nil
		end
		local _, defender = playerCombat(target)
		if not defender then
			return nil
		end
		pvpTarget = target
		pvpRegular = params.canDodge ~= false
		local pvpParams = table.clone(params)
		pvpParams.pvp = true
		-- S63 (STATY 8): only the item part of armour break counts on players, at most 3 stacks.
		pvpParams.armorBreak = StatusEffectService.PvpArmorBreak(targetEntity)
		if params.canDodge ~= false and selfEntity then
			-- S61: misfortune on the attacking player, category cap first, then the PvP multiplier.
			-- Kapłan A (pakiet J): and at most Combat.pvp.missCap (Logic/Hex.pvpMiss)
			local miss = math.min(StatusEffectService.Max(selfEntity, "misfortune"), BuffCategories.caps.enemyMiss)
			pvpParams.miss = Hex.pvpMiss(miss)
		end
		local parrying = false
		if pvpRegular then
			-- S64 (STATY 8): the target's block, half after blockCap.
			-- path nodes (Block, Shield Master; S75) join this sum through SkillService.PassiveHook (ROZWOJ 10.3);
			-- Warrior tree A: the parry hook too (guardOf)
			pvpParams.block, parrying = guardOf(target, true)
		end
		result = Damage.computeDamage(attacker, defender, pvpParams, rng)
		if result.blocked then
			onBlock(target, targetEntity, true)
			local full: number? = nil
			if parrying then
				result, full = landParry(attacker, defender, pvpParams)
			end
			guarded(target, selfEntity, attacker, defender, pvpParams, full, result.amount, true) -- Strażnik
		elseif result.dodged and pvpRegular and not result.missed then
			CombatService.Dodged:Fire(target, player) -- Hunter A (P0)
		end
		if result.missed and selfEntity then
			hexMissed(selfEntity) -- Kapłan A (pakiet J): Black Cat
		end
		if not result.dodged then
			-- S63: Bonebreaker on the attacker (from players only) counts in PvP alone; monsters take full hits.
			local weakenMul = 1
				- (if selfEntity then StatusEffectService.CategoryValue(selfEntity, "enemyDamageDown") else 0) / 100
			local mul = offensiveMultiplier(player, targetEntity) * extra * weakenMul
			-- S67 (STATY 8): class lines only here, after CanAttack (on top of the 0.6 of computeDamage). Ticks
			-- take dotBase from before the class lines (S63 keeps them on the bare hit).
			-- 2026-12-15 pvp_balans (audit P5): the hit after every multiplier goes through Damage.pvpKnee (big hits
			-- on players count less); its ticks take the attacker's PvP level multiplier and the same share
			local full = result.amount * mul * classLineMul(player, target)
			local kneed = Damage.pvpKnee(full, defender.maxHp)
			local share = if full > 0 then kneed / full else 1
			local level = attacker.level
			local dotBase =
				math.max(1, math.floor((result.dotBase or result.amount) * mul * Damage.pvpLevelMul(level) * share))
			result.amount = math.max(1, math.floor(kneed))
			result.dotBase = dotBase
		else
			result.dotBase = 0
		end
		local override = attackerState(player).damageOverride
		if override and not result.dodged then
			result.amount = math.floor(override * Damage.pvpModifier(attacker.level))
			result.dotBase = override
		end
		if style and selfEntity then
			local weaponType, element = weaponFx(player)
			queueFx(
				targetPosition,
				{ k = "atk", s = selfEntity.id, t = targetEntity.id, st = style, w = weaponType, el = element }
			)
		end
		PvpService.MarkPvpCombat(player)
		PvpService.MarkPvpCombat(target)
		PvpService.RecordHit(player, target)
		local taken = 0
		if result.amount > 0 then
			incoming[target] = { delivery = options and options.delivery, skill = options and options.skill }
			local _, filtered = ResourceService.Damage(target, result.amount, "pvp", player)
			incoming[target] = nil
			taken = filtered
		end
		pvpImmune = not result.dodged and taken <= 0 and blockedFlag(target) == "im"
		-- lifesteal is a share of the damage dealt (after the multipliers and class lines above); none on an immune target
		result.lifesteal = if result.dodged or pvpImmune
			then 0
			else Damage.lifestealOf(result.amount, attacker.lifesteal, true)
		-- S29 (changes S22): a hit stopped in full by shields shows "Absorbed", by invulnerability "Immune".
		local event = playerHitEvent(target, targetEntity.id, if selfEntity then selfEntity.id else nil, result, taken)
		event.sk = options and options.skill
		queueFx(targetPosition, event)
	end

	ResourceService.MarkCombat(player)
	if landed and not result.dodged then
		for _, onLanded in landed do
			onLanded()
		end
	end
	if not result.dodged then
		CombatService.PlayerHit:Fire(player, targetEntity, result, options)
	end
	if weakState and not result.dodged then
		weakState.weakStacks = math.min(maxStacks, (weakState.weakStacks or 0) + 1)
	end
	-- S77: Spotting from basic attacks and Aimed Shot (HOOK_RULES.spot.skills); the falcon calls Spot itself.
	local skillId = options and options.skill
	if
		not result.dodged
		and result.amount > 0
		and ((options and options.basic) or (skillId and HOOK_RULES.spot.skills[skillId]))
	then
		CombatService.Spot(player, targetEntity)
	end
	-- S72 (ROZWOJ 10.4): every hit that dealt damage feeds Fury (ticks, thorns and Retribution never come here).
	-- A hit absorbed in full by shields still counts; one stopped by invulnerability does not.
	if not result.dodged and result.amount > 0 and not pvpImmune then
		-- S143: the skill's furyGain (Brutal Strike) on its own hits
		local skillDef = if skillId then SkillData.get(skillId) else nil
		-- Czempion (Titanslayer's drawback, areaNoFury): area skills give no Fury
		local areaNoFury = skillDef ~= nil and Traits.isAreaSkill(skillDef.type) and hook(player, "areaNoFury") > 0
		if not areaNoFury then
			StatusEffectService.AddFury(player, if skillDef then skillDef.furyGain else nil)
		end
	end
	if not result.dodged and result.amount > 0 and not (options and options.noProc) then
		local alive = if targetEntity.kind == "monster"
			then targetEntity.monster ~= nil and targetEntity.monster:IsAlive()
			else targetEntity.player ~= nil and playerAlive(targetEntity.player)
		if alive then
			applyOnHit(player, targetEntity, result.dotBase or result.amount, options, targetEntity.kind == "player")
			if markSkillHit and not pvpImmune then
				if targetEntity.kind == "player" then
					local hp, maxHp = entityHp(targetEntity)
					if hp and maxHp then
						markBefore(player, targetEntity, hp, maxHp)
					end
				end
				markAfter(player, targetEntity)
			end
		end
	end
	if result.crit and not result.dodged and result.amount > 0 then
		CombatService.Crit:Fire(player, targetEntity, options)
	end
	local manaOnHit = hook(player, "manaOnHit")
	if manaOnHit > 0 and result.amount > 0 then
		local character = PlayerStateService.GetCharacter(player)
		local flow = if character then Skills.manaFlow(character.level) else 1 -- 2026-12-11 (Skills.manaFlow)
		ResourceService.Add(player, "mana", StatService.GetValue(player, "maxMana") * flow * manaOnHit / 100)
	end
	if result.lifesteal > 0 then
		local healed = ResourceService.Heal(player, result.lifesteal)
		if healed > 0 and selfEntity then
			queueFx(
				EntityService.Position(selfEntity),
				{ k = "heal", e = selfEntity.id, s = selfEntity.id, a = math.floor(healed) }
			)
		end
	end
	if not result.dodged and result.amount > 0 and not pvpImmune then
		pouredLight(player, selfEntity, result.amount)
	end
	if not result.dodged and result.amount > 0 and not (options and options.noProc) then
		savingBlow(player, selfEntity, attacker, result.amount, targetEntity.kind == "player")
	end
	-- S64 (STATY 6, 8): a regular PvP hit may be countered (never a counter, second hit or splash: noProc).
	if
		pvpTarget
		and pvpRegular
		and not (options and options.noProc)
		and selfEntity
		and playerAlive(player)
		and playerAlive(pvpTarget)
	then
		tryCounter(pvpTarget, selfEntity, true)
	end
	-- Przegląd Łowcy A D2: written last, so a DealDamage nested in this hit (procs, sparks) cannot wipe it
	if #shotModifiers > 0 then
		shotPierce[player] = if pierce > 0 and not result.dodged then pierce else nil
	end
	return result
end

-- S64 (STATY 3, 5): after a regular attack on `defender` (also blocked, missed or dodged; never a red zone):
-- min(riposte, riposteCap) % (x pvp.counter vs players) for an instant basic attack without on-hit effects, in the
-- reach of the defender's weapon and not while stunned or frozen.
tryCounter = function(defender: Player, attackerEntity: any, pvp: boolean)
	if not playerAlive(defender) then
		return
	end
	local chance = Traits.counterChance(hook(defender, "riposte"), pvp)
	if chance <= 0 or not rng:chance(chance / 100) then
		return
	end
	local selfEntity = EntityService.GetPlayerEntity(defender)
	if not selfEntity or StatusEffectService.IsDisabled(selfEntity) then
		return
	end
	local _, ranged, style = basicAttackProfile(defender)
	if not inBasicReach(defender, attackerEntity, ranged) then
		return
	end
	local bonus = hook(defender, "counterDamage")
	if pvp then
		bonus = Traits.pvpValue(bonus, ItemTraits.pvpByHook.counterDamage)
	end
	CombatService.DealDamage(defender, attackerEntity, basicParams(defender), style, {
		consumeShot = false,
		noProc = true,
		basic = true,
		multiplier = 1 + bonus / 100,
		delivery = if ranged then "ranged" else "melee",
		counter = true,
	})
	CombatService.Countered:Fire(defender, attackerEntity) -- Strażnik (Iron Answer)
end

-- Tells the client why its auto-attack does nothing (at most once per REJECT_INTERVAL).
local function reject(player: Player, state: Attacker, now: number, reason: string)
	if now - state.rejectedAt < REJECT_INTERVAL then
		return
	end
	state.rejectedAt = now
	Net.Fire(player, "AttackRejected", reason)
end

-- True while a monster target lives (players: DealDamage checks them).
local function targetAlive(target: any): boolean
	return target.kind ~= "monster" or (target.monster ~= nil and target.monster:IsAlive())
end

-- Base speed of the main weapon (nil = unarmed), S54 derived stats.
local function weaponSpeed(player: Player): number?
	local weapon = PlayerStateService.Get(player, { "derived", "weapon" })
	return if type(weapon) == "table" and type(weapon.speed) == "number" then weapon.speed else nil
end

-- S65 (STATY 5): Run Through: the nearest enemy in the band behind the target takes value % of the blow as a
-- secondary basic hit (basicDmg counts, no on-hit effects); players only when attackable.
local function runThrough(player: Player, target: any, params: Damage.Params, delivery: "melee" | "ranged")
	local value = hook(player, "traitRunThrough")
	local myRoot = rootOf(player.Character)
	local at = EntityService.Position(target)
	if value <= 0 or not myRoot or not at then
		return
	end
	local width, depth = traitParam("runThrough", "width"), traitParam("runThrough", "depth")
	local radius = entityRadius(target)
	local reach = radius + depth + width
	local victims: { any } = {}
	local spots: { Traits.Spot } = {}
	local function consider(entity: any)
		local p = EntityService.Position(entity)
		if p then
			table.insert(victims, entity)
			table.insert(spots, { x = p.X, z = p.Z })
		end
	end
	for _, entity in EntityService.QueryMonsters(at, reach) do
		if entity ~= target and entity.monster and entity.monster:IsAlive() then
			consider(entity)
		end
	end
	for _, entity in EntityService.QueryPlayers(at, reach) do
		local other = entity.player
		if
			entity ~= target
			and other
			and other ~= player
			and playerAlive(other)
			and PvpService.CanAttack(player, other)
		then
			consider(entity)
		end
	end
	local me = myRoot.Position
	local index = Traits.behind({ x = me.X, z = me.Z }, { x = at.X, z = at.Z }, radius, spots, width, depth)
	if not index then
		return
	end
	local victim = victims[index]
	queueFx(at, { k = "trait", v = "runThrough", s = target.id, t = victim.id })
	CombatService.DealDamage(player, victim, params, nil, {
		basic = true,
		noProc = true,
		consumeShot = false,
		multiplier = value / 100,
		delivery = delivery,
	})
end

-- Berserker (Fury Whirl, furyCleave): at full Fury a landed basic hit also strikes every other enemy within
-- WarriorRules.berserker.cleaveRadius studs of the player for the hook's % (a secondary basic hit: basicDmg counts, no
-- on-hit effects); players only when attackable.
local function furyCleave(player: Player, target: any, params: Damage.Params, delivery: "melee" | "ranged")
	local pct = hook(player, "furyCleave")
	if pct <= 0 then
		return
	end
	if not WarriorHooks.fullFury(StatusEffectService.FuryStacks(player), StatusEffectService.FuryMax(player)) then
		return
	end
	local entity = EntityService.GetPlayerEntity(player)
	local at = entity and EntityService.Position(entity)
	if not at then
		return
	end
	local radius = WarriorRules.berserker.cleaveRadius
	local victims: { any } = {}
	for _, other in EntityService.QueryMonsters(at, radius) do
		if other ~= target and other.monster and other.monster:IsAlive() then
			table.insert(victims, other)
		end
	end
	for _, other in EntityService.QueryPlayers(at, radius) do
		local p = other.player
		if other ~= target and p and p ~= player and playerAlive(p) and PvpService.CanAttack(player, p) then
			table.insert(victims, other)
		end
	end
	for _, victim in victims do
		CombatService.DealDamage(player, victim, params, nil, {
			basic = true,
			noProc = true,
			consumeShot = false,
			multiplier = pct / 100,
			delivery = delivery,
		})
	end
end

-- S65 (STATY 5): Elemental Spark: a chance (capped like on-hit effects) to wake the weapon's element on a basic hit.
local function spark(
	player: Player,
	target: any,
	params: Damage.Params,
	result: Damage.Result,
	delivery: "melee" | "ranged"
)
	local chance = Traits.chance(hook(player, "traitSpark"), 0, 1)
	if not params.element or not roll(chance) then
		return
	end
	Elements.apply(elementServices, {
		player = player,
		element = params.element,
		target = target,
		hit = result.dotBase or result.amount,
		spec = sparkSpec,
		skillId = EffectStack.ITEM,
		accumulate = true,
		players = true,
		jump = function(other: any, pct: number)
			CombatService.DealDamage(player, other, params, nil, {
				basic = true,
				noProc = true,
				consumeShot = false,
				multiplier = pct / 100,
				delivery = delivery,
			})
		end,
		fx = function(from: any, to: any)
			queueFx(EntityService.Position(from), { k = "trait", v = "arc", s = from.id, t = to.id })
		end,
	})
end

-- S65 (STATY 5): Full Draw: an offensive skill or a trap readies the next basic attack (a new skill refreshes it).
function CombatService.PrimeFullDraw(player: Player)
	local value = hook(player, "traitFullDraw")
	local entity = EntityService.GetPlayerEntity(player)
	if value <= 0 or not entity then
		return
	end
	StatusEffectService.Apply(
		entity,
		"nextBasic",
		{ duration = traitParam("fullDraw", "window"), value = value, source = player }
	)
end

-- S65: shows (value) or hides (nil) the glowing seal marker "runeSeal" (icon, rune under the Mage).
local function showSeal(player: Player, value: number?)
	local entity = EntityService.GetPlayerEntity(player)
	if not entity then
		return
	end
	if value then
		StatusEffectService.Apply(entity, "runeSeal", { duration = SEAL_MARKER, value = value, source = player })
	else
		StatusEffectService.Remove(entity, "runeSeal")
	end
end

-- S65: the Runic Seal breaks (blink, knockback / pull, death); any other move beyond the step is caught by pollSeal.
function CombatService.BreakSeal(player: Player)
	local state = attackers[player]
	local seal = state and state.seal
	if not state or not seal then
		return
	end
	state.seal = nil
	if seal.lit then
		showSeal(player, nil)
	end
end

local function pollSeal(player: Player, now: number)
	local value = hook(player, "traitRuneSeal")
	local root = rootOf(player.Character)
	if value <= 0 or not root or not playerAlive(player) then
		CombatService.BreakSeal(player)
		return
	end
	local state = attackerState(player)
	local wasLit = state.seal ~= nil and (state.seal :: Traits.Seal).lit
	local still, step = traitParam("runicSeal", "still"), traitParam("runicSeal", "step")
	local seal = Traits.sealStep(state.seal, root.Position.X, root.Position.Z, now, still, step)
	state.seal = seal
	if seal.lit ~= wasLit then
		showSeal(player, if seal.lit then value else nil)
	elseif seal.lit then
		-- The marker expired (SEAL_MARKER) while the seal stays lit: show it again.
		local entity = EntityService.GetPlayerEntity(player)
		if entity and not StatusEffectService.Has(entity, "runeSeal") then
			showSeal(player, value)
		end
	end
end

local function tryBasicAttack(player: Player, state: Attacker, now: number)
	local targetId = state.target
	if not targetId or not state.attack or now < state.nextAttack or not playerAlive(player) then
		return
	end
	-- S76: no basic attacks while aiming (castTime); Focus / Prayer channels keep them (ROZWOJ 14.3).
	-- S80: nor during a beam (the ray comes from the weapon; a swing would break the channel's animation loop).
	local channel = PlayerStateService.Get(player, { "skills", "channel" })
	if type(channel) == "table" and (channel.kind == "castTime" or channel.kind == "beam") then
		return
	end
	local target = EntityService.Get(targetId)
	if not target then
		state.target = nil
		return
	end
	if target.kind == "monster" and (not target.monster or not target.monster:IsAlive()) then
		state.target = nil
		return
	end
	-- Przegląd Łowcy A K1: no swing at a player one may not attack (party, safe zone, no PvP flag)
	if target.kind == "player" and not (target.player and PvpService.CanAttack(player, target.player)) then
		return
	end
	-- S157: a monster over the level cap stays selected, but the attack stops with a message
	if overCap(player, target) then
		lockToast(player, target)
		state.attack = false
		return
	end
	local myRoot = rootOf(player.Character)
	local targetPosition = EntityService.Position(target)
	if not myRoot or not targetPosition then
		return
	end
	-- No fighting from inside a safe zone (start-R02: but one's own raid goblins, server/TutorialRaid), or while stunned
	-- / frozen.
	if ZoneService.GetPvpZone(player) == "green" and not TutorialRaid.owns(player, target.monster) then
		reject(player, state, now, "combat.reject.safeZone")
		return
	end
	local selfEntity = EntityService.GetPlayerEntity(player)
	if selfEntity and StatusEffectService.IsDisabled(selfEntity) then
		reject(player, state, now, "combat.reject.stunned")
		return
	end
	local _, ranged, style = basicAttackProfile(player)
	if not inBasicReach(player, target, ranged) then
		-- Walking into range is normal; only complain when the player stands still out of range.
		local velocity = myRoot.AssemblyLinearVelocity
		if Vector3.new(velocity.X, 0, velocity.Z).Magnitude < 1 then
			state.outOfRangeSince = state.outOfRangeSince or now
			if now - (state.outOfRangeSince :: number) >= TOO_FAR_AFTER then
				reject(player, state, now, "combat.reject.tooFar")
			end
		else
			state.outOfRangeSince = nil
		end
		return
	end
	state.outOfRangeSince = nil
	-- Audit wierzchowce P5 (2026-12-15): a basic attack dismounts like a skill (no kiting from the saddle).
	local mounts = mountService()
	if mounts and mounts.IsRiding(player) then
		mounts.Dismount(player, "skill")
	end
	local speed = math.max(0.2, StatService.GetValue(player, "atkSpeed"))
	state.nextAttack = now + 1 / speed
	local params = basicParams(player)
	local delivery: "melee" | "ranged" = if ranged then "ranged" else "melee"
	-- FIX 2026-10-09: the swing / shot starts now, the damage comes when the blow lands or the projectile
	-- arrives (AttackPose.hitDelay, the same timing the client animates); before, the HP dropped at once.
	local weaponType = weaponFx(player)
	local delay = AttackPose.hitDelay(weaponType, flatDistance(myRoot.Position, targetPosition), ranged)
	if selfEntity then
		local _, weaponElement = weaponFx(player)
		queueFx(
			targetPosition,
			{ k = "atk", s = selfEntity.id, t = target.id, st = style, w = weaponType, el = weaponElement }
		)
	end
	local double = hook(player, "doubleAttack")
	local twice = double > 0 and rng:chance(double / 100)
	-- S65 (STATY 5): Twin Cut counts every basic swing of a saber; the fifth one strikes again.
	local twinValue = hook(player, "traitTwinCut")
	local twin = false
	if twinValue > 0 then
		local every, reset = traitParam("twinCut", "every"), traitParam("twinCut", "reset")
		state.twinCount, twin = Traits.twinCut(state.twinCount or 0, state.twinAt, now, every, reset)
		state.twinAt = now
	end
	task.delay(delay, function()
		if not playerAlive(player) or not targetAlive(target) then
			return
		end
		local options: DealOptions = { basic = true, delivery = delivery }
		-- S65: Full Draw: the shot after an offensive skill, consumed by this attack even when it misses.
		local draw = if selfEntity then StatusEffectService.Consume(selfEntity, "nextBasic") else nil
		if draw and draw > 0 then
			local traitPvp = if target.kind == "player" then ItemTraits.pvpByHook.traitFullDraw else nil
			options.multiplier = 1 + Traits.drawBonus(draw, weaponSpeed(player), traitPvp) / 100
		end
		local result = CombatService.DealDamage(player, target, params, nil, options)
		if twice and targetAlive(target) then
			-- S63: the second hit keeps basicDmg but rolls no on-hit effects.
			CombatService.DealDamage(player, target, params, nil, { basic = true, noProc = true, delivery = delivery })
		end
		if twin and targetAlive(target) then
			-- S65: the extra cut of Twin Cut, also after a dodged main hit.
			CombatService.DealDamage(player, target, params, nil, {
				basic = true,
				noProc = true,
				consumeShot = false,
				multiplier = twinValue / 100,
				delivery = delivery,
			})
		end
		if result and not result.dodged and result.amount > 0 then
			runThrough(player, target, params, delivery)
			spark(player, target, params, result, delivery)
			furyCleave(player, target, params, delivery) -- Berserker
		end
		if result and not result.dodged and target.kind == "monster" then
			CombatService.BasicHit:Fire(player, target)
		end
	end)
end

-- Monster -> player ------------------------------------------------------------------------------------

-- `delivery`: kind of blow for melee / ranged protection (S64; nil for red zones).
local function monsterHitsPlayer(
	monster: any,
	player: Player,
	baseParams: Damage.Params,
	style: string?,
	delivery: string?,
	big: boolean?
): number
	if not playerAlive(player) then
		return 0
	end
	local _, defender = playerCombat(player)
	if not defender then
		return 0
	end
	local regular = baseParams.canDodge ~= false
	local params = table.clone(baseParams)
	local parrying = false
	if regular then
		if monster.entity then
			-- S61: misfortune on the monster (regular attacks only; red zones come with canDodge = false, never miss).
			params.miss = math.min(StatusEffectService.Max(monster.entity, "misfortune"), BuffCategories.caps.enemyMiss)
		end
		-- S64 (STATY 3, 5): the player's block (shield trait, lines, later nodes), regular blows only.
		-- path nodes (Block, Shield Master; S75) join this sum through SkillService.PassiveHook (ROZWOJ 10.3);
		-- Warrior tree A: the parry hook too (guardOf)
		params.block, parrying = guardOf(player, false)
	end
	local monsterAttacker = MonsterStats.asAttacker(monster.stats)
	local result = Damage.computeDamage(monsterAttacker, defender, params, rng)
	local parried = false
	local guardFull: number? = nil -- Strażnik: the blow before a parry / a zone guard
	if result.blocked and parrying then
		result, guardFull = landParry(monsterAttacker, defender, params)
		parried = true
	end
	-- Strażnik (Living Fortress, blockZone): a red zone or a telegraphed blow rolls the block chance too; a success
	-- takes the hook's % off it (Data/WarriorRules.blockZone) and counts as a block
	local zoneGuard = false
	if not regular and result.amount > 0 then
		local zone = hook(player, "blockZone")
		if zone > 0 then
			local chance = guardOf(player, false)
			if chance > 0 and rng:chance(chance / 100) then
				guardFull = result.amount
				result.amount = WarriorHooks.zoneGuarded(result.amount, zone, WarriorRules.blockZone.zoneMax)
				zoneGuard = true
			end
		end
	end
	if result.dodged and regular and not result.missed and not result.blocked then
		CombatService.Dodged:Fire(player, monster) -- Hunter A (P0)
	end
	if result.missed and monster.entity then
		hexMissed(monster.entity) -- Kapłan A (pakiet J): Black Cat
	end
	if not result.dodged and monster.entity then
		-- S63 (STATY 6): Bonebreaker on the monster; red zones and bosses come this way too.
		local weaken = StatusEffectService.CategoryValue(monster.entity, "enemyDamageDown")
		if weaken > 0 then
			result.amount = math.max(1, math.floor(result.amount * (1 - weaken / 100)))
		end
	end
	local playerEntity = EntityService.GetPlayerEntity(player)
	local position = EntityService.Position(playerEntity or { model = player.Character } :: any)
	if result.blocked or parried or zoneGuard then
		onBlock(player, playerEntity, false)
		guarded(player, monster.entity, monsterAttacker, defender, params, guardFull, result.amount, false) -- Strażnik
	end
	if style and monster.entity and playerEntity then
		queueFx(position, { k = "atk", s = monster.entity.id, t = playerEntity.id, st = style })
	end
	-- The number shown is the damage after shields and protection (S22); S29: a hit stopped in full shows
	-- "Absorbed" / "Immune" instead of nothing.
	local taken = 0
	if result.amount > 0 then
		-- S64: melee / ranged protection reads the blow's kind through `incoming` (reduction provider in Init).
		incoming[player] = { delivery = delivery, monster = monster }
		local _, filtered = ResourceService.Damage(player, result.amount, "monster", monster)
		incoming[player] = nil
		taken = filtered
	end
	if playerEntity then
		local event =
			playerHitEvent(player, playerEntity.id, if monster.entity then monster.entity.id else nil, result, taken)
		if big and taken > 0 then
			event.bg = true -- S159: a heavy blow: the struck player's screen flashes and shakes
		end
		queueFx(position, event)
	end
	-- S64 (STATY 6): the counter answers every regular blow, also a blocked, missed or dodged one.
	if regular and monster:IsAlive() and monster.entity then
		tryCounter(player, monster.entity, false)
	end
	-- S140 / S141: Ember Shield burns and Ice Barrier slows a monster that strikes in melee (landed or absorbed); S142:
	-- Storm Armor strikes it back
	if delivery == "melee" and not result.dodged and monster:IsAlive() and monster.entity then
		shieldRetaliate(player, monster.entity)
	end
	if taken > 0 then
		local thorns = hook(player, "thorns")
		if thorns > 0 and monster:IsAlive() then
			local reflected = math.max(1, math.floor(taken * thorns / 100))
			local dealt = monster:TakeDamage(reflected, player)
			if dealt > 0 and monster.entity then
				queueFx(monster:Position(), {
					k = "dmg",
					e = monster.entity.id,
					s = if playerEntity then playerEntity.id else nil,
					a = math.floor(dealt),
					c = false,
					d = false,
					th = true, -- walka-C: thorns, the number carries a spike
				})
			end
		end
	else
		ResourceService.MarkCombat(player)
	end
	return taken
end

-- S159: a regular ranged blow flies as a real projectile (Data/HazardPatterns `regular`): aimed at where the target
-- will be a moment later (the pattern's `lead` share of its movement over the flight), it hits only the target and
-- only when it reaches it (the hit handler runs monsterHitsPlayer with these params: dodge, block and ranged
-- protection as before). Without the hazard service (never in the game) the old instant blow.
local function shoot(
	monster: any,
	player: Player,
	patternId: string,
	params: Damage.Params,
	leftHand: boolean?
): boolean
	local pattern = HazardPatterns.get(patternId)
	local from = monster.root and monster.root.Position
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not pattern or not from or not root or not root:IsA("BasePart") or not HazardService then
		return false
	end
	local emitter = pattern.emitters[1]
	local speed = math.max(1, emitter.speed or 40)
	local ground = monster.humanoid and (from.Y - monster.humanoid.HipHeight - monster.root.Size.Y / 2) or from.Y
	-- S162m (Data/MonsterRelease): the shot leaves the root's Muzzle (the mouth, the beak, the hand), not its centre;
	-- the bolt flies at its flight height from there, the clients draw it dropping from the Muzzle's height
	local muzzle = monster.root:FindFirstChild("Muzzle")
	local release: Vector3? = if muzzle and muzzle:IsA("Attachment") then muzzle.WorldPosition else nil
	if release and leftHand and muzzle and muzzle:IsA("Attachment") then
		-- a biped throws with its free left hand (Data/BipedStyles `throw`): the Muzzle mirrored to the root's left
		local p = muzzle.Position
		release = monster.root.CFrame:PointToWorldSpace(Vector3.new(-p.X, p.Y, p.Z))
	end
	if release then
		from = Vector3.new(release.X, from.Y, release.Z)
	end
	local origin = Vector3.new(from.X, ground, from.Z)
	local at = root.Position
	local velocity = root.AssemblyLinearVelocity
	local flight = flatDistance(at, from) / speed
	local lead = (pattern.lead or 0) * flight
	local aim = Vector3.new(at.X + velocity.X * lead, at.Y - Hazards.ROOT_HEIGHT, at.Z + velocity.Z * lead)
	-- the bolt flies at the shooter's ground height: aim it at the target's height difference too
	local id = HazardService.Cast(monster, patternId, {
		origin = Vector3.new(origin.X, at.Y - Hazards.ROOT_HEIGHT, origin.Z),
		targets = { player },
		points = { aim },
		damage = params.multiplier or 1,
		element = params.element,
		damageKind = params.kind,
		delivery = "ranged",
		only = player,
		params = params,
		fxRadius = Combat.fxRadius,
		release = release,
	})
	return id ~= nil
end

local function monsterBasicAttack(monster: any, player: Player)
	local params: Damage.Params = { kind = monster.stats.damageKind, element = monster.def.element }
	if monster.def.attack == "ranged" then
		local patternId = if monster.def.damageKind == "magic" then "mobBolt" else "mobArrow"
		if shoot(monster, player, patternId, params) then
			return
		end
	end
	local style = if monster.def.attack == "ranged"
		then (if monster.def.damageKind == "magic" then "bolt" else "arrow")
		else "melee"
	monsterHitsPlayer(monster, player, params, style, monster.def.attack)
end

-- S134e: an Elite II's throw at a fleeing target (Data/MonsterAbilities.KITS.elite2.throw): a regular ranged blow
-- through the same path as the basic attack (dodge, block, ranged protection). S159: a real projectile (a rock or a
-- dark bolt) that can be sidestepped.
local function monsterThrow(monster: any, player: Player, params: Damage.Params)
	local biped = MonsterRelease.planOf(monster.def.id) == "biped"
	if shoot(monster, player, if params.kind == "magic" then "eliteThrowMagic" else "eliteThrow", params, biped) then
		return
	end
	monsterHitsPlayer(monster, player, params, if params.kind == "magic" then "bolt" else "arrow", "ranged")
end

-- S159: the hit of a hazard (HazardService): a regular shot with its own params, a boss pattern as a telegraphed blow
-- (no dodge stat: it was dodged by moving), x the instance's share.
local function hazardHit(cast: any, inst: Hazards.Inst, player: Player)
	local monster = cast.caster
	local opts = cast.opts
	if cast.pattern.regular and opts.params then
		monsterHitsPlayer(monster, player, opts.params, nil, opts.delivery)
		return
	end
	local params: Damage.Params = {
		kind = (opts.damageKind or monster.stats.damageKind) :: any,
		multiplier = Hazards.damageOf(inst, opts.damage),
		element = opts.element :: any,
		canDodge = false,
	}
	local previous = currentBlow -- walka-F
	currentBlow = { id = opts.attackId or cast.patternId, area = true }
	monsterHitsPlayer(monster, player, params, nil, opts.delivery, cast.pattern.big == true)
	currentBlow = previous
end

local function insideArea(ability: MonsterAbilities.Ability, area: CFrame, position: Vector3): boolean
	local localPos = area:PointToObjectSpace(position)
	local flatLocal = Vector3.new(localPos.X, 0, localPos.Z)
	if math.abs(localPos.Y) > 12 then
		return false
	end
	if ability.shape == "circle" then
		return flatLocal.Magnitude <= (ability.radius or 8)
	elseif ability.shape == "cone" then
		local radius = ability.radius or 10
		if flatLocal.Magnitude > radius then
			return false
		end
		if flatLocal.Magnitude < 1 then
			return true
		end
		-- Forward is -Z in CFrame.lookAt space.
		local angle = math.deg(math.acos(math.clamp(flatLocal.Unit:Dot(Vector3.new(0, 0, -1)), -1, 1)))
		return angle <= (ability.angle or 90) / 2
	elseif ability.shape == "line" then
		local length, width = ability.length or 15, ability.width or 5
		return localPos.Z <= 0 and localPos.Z >= -length and math.abs(localPos.X) <= width / 2
	elseif ability.shape == "ring" then
		local distance = flatLocal.Magnitude
		return distance <= (ability.radius or 20) and distance > (ability.inner or 5)
	end
	return false
end

-- Red zones (S61, ROZWOJ 14.2): every telegraphed area until it resolves (the cover's target choice S74, vigilance S77
-- read it). A cast that never resolves (boss killed in the windup, Elite II stunned) drops out after its windup plus
-- Combat.redZoneGrace, or when its monster dies.
local function zoneAlive(zone: RedZone, now: number): boolean
	return zone.endsAt >= now and zone.monster ~= nil and zone.monster:IsAlive()
end

-- Drops expired zones and zones of dead monsters.
local function pruneZones()
	local now = os.clock()
	for i = #redZones, 1, -1 do
		if not zoneAlive(redZones[i], now) then
			table.remove(redZones, i)
		end
	end
end

-- S77 (ROZWOJ 11.5, 7.3): Vigilance (vigilanceMove, allyMove) and Warning (vigilanceGuard, allyGuard). A red zone
-- started by a monster within 30 studs of a Scout gives the Scout's party within 40 studs a short bonus for the
-- windup + 0.5 s; each kind has its own trigger, at most once per 8 s per Scout. Monsters only (no PvP zones).
-- Hunter A P6d (HunterRules.Scout): the new nodes' hooks (vigilance, warning) add to the old ones.
local VIGILANCE = {
	{ hook = "vigilanceMove", node = "vigilance", key = "move" },
	{ hook = "vigilanceGuard", node = "warning", key = "guard" },
}

local function vigilance(monster: any, ability: MonsterAbilities.Ability)
	local at = if monster.entity then EntityService.Position(monster.entity) else nil
	if not at then
		return
	end
	local rules = HOOK_RULES.vigilance
	local windup = ability.windup or 0
	local duration = Vigilance.duration(windup)
	for _, entity in EntityService.QueryPlayers(at, rules.monsterRange) do
		local scout = entity.player :: Player?
		local position = EntityService.Position(entity)
		if not scout or not position or not playerAlive(scout) then
			continue
		end
		local zone: Vigilance.Zone = {
			windup = windup,
			monsterDistance = Vector3.new(position.X - at.X, 0, position.Z - at.Z).Magnitude,
		}
		local state = attackerState(scout)
		local now = os.clock()
		for _, kind in VIGILANCE do
			local value = hook(scout, kind.hook) + hook(scout, kind.node)
			local times = state.vigilance or {}
			if value <= 0 or not Vigilance.ready(times[kind.key], now, zone) then
				continue
			end
			times[kind.key] = now
			state.vigilance = times
			for _, member in PartyService.MembersInRange(scout, position, rules.partyRange) do
				local target = EntityService.GetPlayerEntity(member)
				if not target then
					continue
				end
				if kind.key == "move" then
					-- moveSpeed has base 0: points, not pct (S53)
					StatusEffectService.Apply(target, "statBuff", {
						duration = duration,
						stats = { moveSpeed = value },
						source = scout,
						skillId = "scout_vigilance",
						category = "allyMove",
					})
				else
					StatusEffectService.Apply(target, "damageReduction", {
						duration = duration,
						value = value,
						source = scout,
						skillId = "scout_warning",
						category = "allyGuard",
					})
				end
			end
		end
	end
end

-- S134 (bosses 2.0): what a boss telegraph tells the clients. `mechanic`: "avoid" (a big blow: a thicker rim),
-- "split" (the golden circle to stand in together), "mark" (the circle follows `follow`'s character; no red zone, no
-- vigilance: it moves) or "channel" (no ground area: the clients only pose the boss); `castWindup`: the boss's own
-- gesture when it differs from the area's windup (a mark). S134e: `lethal` (an Elite II's Crushing Blow: its own colour
-- and faster pulse, field `x`), `warn` = the player it aims at (a warning toast).
export type TelegraphOpts = {
	mechanic: ("avoid" | "split" | "mark" | "channel")?,
	follow: Player?,
	castWindup: number?,
	lethal: boolean?,
	warn: Player?,
	interruptible: boolean?, -- walka-telegrafy P2: a stun breaks it (the clients' lightning sign, field `ip`)
	travel: number?, -- bossy.pomysly A5: seconds the blow travels after the windup (ResolveOpts.sweep)
}

-- bossy.pomysly A6: who gets a boss's telegraph: its whole hall (an empty golden circle kills those far away too)
local function bossReach(monster: any): number?
	return if monster.isBoss then Combat.bossFxRadius else nil
end

local function telegraph(monster: any, ability: MonsterAbilities.Ability, area: CFrame, opts: TelegraphOpts?)
	-- 2026-12-25: a heal (ability.heal) has no area to step out of: the clients show the cast alone
	local mechanic = if ability.heal then "heal" elseif opts then opts.mechanic else nil
	local moving = mechanic == "mark" or mechanic == "channel" or mechanic == "heal"
	if not moving then
		-- S134f: who stands in the area now (a dodge = aimed now, not hit when it lands)
		local aimed: { Player } = {}
		local reach = (ability.radius or 0) + (ability.length or 0) + 10
		for _, entity in EntityService.QueryPlayers(area.Position, reach) do
			local player = entity.player :: Player
			local position = EntityService.Position(entity)
			if position and playerAlive(player) and insideArea(ability, area, position) then
				table.insert(aimed, player)
			end
		end
		table.insert(redZones, {
			monster = monster,
			ability = ability,
			area = area,
			endsAt = os.clock() + ability.windup + Combat.redZoneGrace + (if opts then opts.travel or 0 else 0),
			aimed = aimed,
		})
	end
	local followEntity = if opts and opts.follow then EntityService.GetPlayerEntity(opts.follow) else nil
	queueFx(area.Position, {
		k = "tele",
		e = if monster.entity then monster.entity.id else nil,
		sh = ability.shape,
		cf = area,
		r = ability.radius,
		ir = ability.inner,
		an = ability.angle,
		l = ability.length,
		w = ability.width,
		t = ability.windup,
		el = ability.element,
		a = ability.id, -- S117: the attack's id (the client picks its pose / effect; looks only, DESIGN-16 §0.2.3)
		m = mechanic, -- S134: the boss mechanic (TelegraphOpts)
		f = if followEntity then followEntity.id else nil, -- S134: the marked player's entity (the circle follows it)
		cw = if opts then opts.castWindup else nil, -- S134: the boss's gesture when it differs from `t`
		x = if opts and opts.lethal then true else nil, -- S134e: a lethal blow (striped rim, Config.Telegraph.cue)
		t0 = Workspace:GetServerTimeNow(), -- audit lochy R01 (P3): the client fills the area by the server's clock
		ip = if opts and opts.interruptible then true else nil, -- walka-telegrafy P2: a stun breaks it
		lt = if ability.light then true else nil, -- walka-ai P3: a normal monster's light ability (no banner)
	}, bossReach(monster))
	if not moving then
		vigilance(monster, ability)
	end
	local warned = if opts then opts.warn else nil
	if warned and warned.Parent ~= nil then
		local name = if monster.Name then monster:Name() else nil
		if type(name) == "string" then
			Net.Fire(warned, "Toast", "monster.crush.warn", { name = "@" .. name }, "warning")
		end
	end
end

-- S134 (bosses 2.0, Logic/BossMechanics): how a boss blow lands. `split` (2026-12-15, the golden circle rule
-- `splitRule` = Data/Bosses.SPLIT): everyone inside takes `inside` of its own max HP, nobody inside = `empty` of its own
-- max HP on every one of `fighters`; `marked` (a mark's blast): that player takes damage x
-- `markSelf` (also outside the area), the others inside the full damage; `all` (an unbroken channel): every one of
-- `fighters`, no area. Every hit goes through monsterHitsPlayer with its own multiplier.
export type ResolveOpts = {
	split: boolean?,
	splitRule: BossMechanics.SplitRule?,
	fighters: { Player }?,
	marked: Player?,
	markSelf: number?,
	all: boolean?,
	-- owner 2026-12-09 (boss fury, Data/Bosses.FURY): each target loses this share of its max HP (no defence, no dodge)
	maxHpPct: number?,
	-- bossy.pomysly A5: a `line` that travels (the dragon's flight): only its part `from`-`to` studs out lands now, each
	-- fighter once in the whole sweep (`hit`); the red zone closes with the `last` part
	sweep: Sweep?,
}
export type Sweep = { from: number, to: number, hit: { [Player]: boolean }, last: boolean }

-- Audit lochy R01 (P3, ping): a fighter on its way out whose position Combat.areaGrace s ahead at its current pace lies
-- outside the area (the step out the server has not seen yet) is spared.
local function stepsOut(player: Player, ability: MonsterAbilities.Ability, area: CFrame, position: Vector3): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return false
	end
	local v = root.AssemblyLinearVelocity
	local ahead = position + Vector3.new(v.X, 0, v.Z) * Combat.areaGrace
	return not insideArea(ability, area, ahead)
end

-- walka-statusy P5 (2026-12-15, owner): an Elite's or an Elite II's ability leaves its element's status on a player it
-- hit (Logic/MonsterMind.status, Data/Temperaments.STATUS: poison, burn, slow; never a stun). Not on a dead player.
monsterStatus = function(monster: any, ability: MonsterAbilities.Ability, player: Player)
	local def = monster.def
	local status = MonsterMind.status(monster.variant, ability.element, if def then def.element else nil)
	if not status or not playerAlive(player) or monster.isBoss then
		return
	end
	local entity = EntityService.GetPlayerEntity(player)
	if not entity then
		return
	end
	local attack = if monster.stats then monster.stats.attack else 0
	if status.kind == "slow" then
		StatusEffectService.Apply(entity, "slow", {
			duration = status.seconds,
			value = status.slow or 0,
			skillId = "monster_" .. ability.id,
		})
	else
		StatusEffectService.Apply(entity, status.kind, {
			duration = status.seconds,
			tickAmount = math.max(1, math.floor(attack * (status.tickShare or 0))),
			skillId = "monster_" .. ability.id,
			element = if status.kind == "burn" then "fire" else "poison",
		})
	end
end

local function sweepReaches(sweep: Sweep, area: CFrame, position: Vector3): boolean
	local out = -area:PointToObjectSpace(position).Z
	return out >= sweep.from and out < sweep.to
end

local function resolveAbilityHits(monster: any, ability: MonsterAbilities.Ability, area: CFrame, opts: ResolveOpts?)
	local params: Damage.Params = {
		kind = ability.damageKind or monster.stats.damageKind,
		multiplier = ability.damage,
		element = ability.element,
		canDodge = false, -- telegraphed attacks are dodged by moving out of the area
		canCrit = ability.canCrit, -- S134e: a lethal blow never crits (nil = may)
	}
	local o: ResolveOpts = opts or {}
	local sweep = o.sweep
	local inside: { Player } = {}
	local fighters: { Player } = o.fighters or {}
	if o.all then
		for _, player in fighters do
			table.insert(inside, player)
		end
	else
		local reach = (ability.radius or 0) + (ability.length or 0) + 10
		for _, entity in EntityService.QueryPlayers(area.Position, reach) do
			local player = entity.player :: Player
			local position = EntityService.Position(entity)
			-- a split counts only the living (a body left in the circle neither takes a blow nor stops the `empty` one)
			local counts = not o.split or playerAlive(player)
			if
				counts
				and position
				and insideArea(ability, area, position)
				and (o.split or not stepsOut(player, ability, area, position))
				and (not sweep or sweepReaches(sweep, area, position) and not sweep.hit[player])
			then
				if sweep then
					sweep.hit[player] = true
				end
				table.insert(inside, player)
			end
		end
		if o.marked and not table.find(inside, o.marked) then
			table.insert(inside, o.marked)
		end
	end
	local targets: { Player } = inside
	-- each target loses `pct` of its own max HP (no defence, no dodge): the fury, the golden circle
	local function hitMaxHp(pct: number)
		for _, player in targets do
			if playerAlive(player) then
				local hp = ResourceService.Get(player)
				local amount = math.floor((hp + ResourceService.Missing(player, "hp")) * pct)
				local _, taken = ResourceService.Damage(player, amount, "monster", monster)
				local playerEntity = EntityService.GetPlayerEntity(player)
				if playerEntity then
					local event = {
						k = "dmg",
						e = playerEntity.id,
						s = if monster.entity then monster.entity.id else nil,
						a = math.floor(taken),
						bg = true,
					}
					queueFx(EntityService.Position(playerEntity), event :: any)
				end
			end
		end
	end
	if o.maxHpPct then
		hitMaxHp(o.maxHpPct)
		return
	end
	if o.split and o.splitRule then
		if #inside == 0 then
			targets = fighters
		end
		hitMaxHp(BossMechanics.splitPct(#inside, o.splitRule))
	else
		for _, player in targets do
			local hit = params
			if o.marked then
				hit = table.clone(params)
				hit.multiplier = BossMechanics.markDamage(
					player == o.marked,
					ability.damage,
					{ seconds = 0, self = o.markSelf or 1 }
				)
			end
			if ability.lethal then
				-- S134e: the lethal blow's ramp of the monster's level advantage (Logic/MonsterCast.lethalMul; from 6
				-- levels Damage.levelGap in computeDamage adds its own)
				local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
				local mul =
					MonsterCast.lethalMul(ability, monster.stats.level, if character then character.level else 1)
				if mul ~= 1 then
					hit = table.clone(hit)
					hit.multiplier = (hit.multiplier or 1) * mul
				end
			end
			local taken = monsterHitsPlayer(
				monster,
				player,
				hit,
				nil,
				ability.delivery,
				BossMechanics.isAvoidable(ability :: any) or ability.lethal == true or monster.isBoss == true
			)
			-- the ability's status only on a blow that landed (not dodged, blocked or absorbed in full)
			if taken > 0 then
				monsterStatus(monster, ability, player)
			end
		end
	end
	if sweep then
		if not sweep.last then
			return
		end
		targets = {}
		for player in sweep.hit do
			table.insert(targets, player)
		end
	end
	for i, zone in redZones do
		if zone.monster == monster and zone.ability == ability and zone.area == area then
			table.remove(redZones, i)
			local aimed = zone.aimed
			if aimed and #aimed > 0 then
				CombatService.TelegraphResolved:Fire(monster, ability.id, aimed, targets) -- S134f
			end
			break
		end
	end
end

-- walka-F: the blow's id stays readable while its hits land (death recap).
local function resolveAbility(monster: any, ability: MonsterAbilities.Ability, area: CFrame, opts: ResolveOpts?)
	local previous = currentBlow
	currentBlow = { id = ability.id, area = true }
	resolveAbilityHits(monster, ability, area, opts)
	currentBlow = previous
end

-- Active red zones (a copy).
function CombatService.RedZones(): { RedZone }
	pruneZones()
	return table.clone(redZones)
end

-- The first active red zone that holds `position`, or nil.
function CombatService.InRedZone(position: Vector3): RedZone?
	pruneZones()
	for _, zone in redZones do
		if insideArea(zone.ability, zone.area, position) then
			return zone
		end
	end
	return nil
end

-- Boss attacks (DungeonService): the same telegraph and area damage as Elite II abilities; S134: `opts` carry the
-- boss mechanics (TelegraphOpts / ResolveOpts).
function CombatService.MonsterTelegraph(
	monster: any,
	ability: MonsterAbilities.Ability,
	area: CFrame,
	opts: TelegraphOpts?
)
	telegraph(monster, ability, area, opts)
end

function CombatService.MonsterResolve(monster: any, ability: MonsterAbilities.Ability, area: CFrame, opts: ResolveOpts?)
	resolveAbility(monster, ability, area, opts)
end

-- S134: a boss blow without a ground telegraph (an unbroken channel landing on everyone): the clients play the
-- attack's effect, shake and sound at `area` ("blow").
function CombatService.MonsterBlow(monster: any, ability: MonsterAbilities.Ability, area: CFrame)
	queueFx(area.Position, {
		k = "blow",
		e = if monster.entity then monster.entity.id else nil,
		a = ability.id,
		sh = ability.shape,
		cf = area,
		r = ability.radius,
		el = ability.element,
	}, bossReach(monster))
end

-- S134: a mark gone before its blast (the marked one died or left, the boss died): the clients stop its following
-- circle and glow without a blow ("teleCancel", matched by caster `e` and attack `a`; `f` = the marked entity).
function CombatService.MonsterTelegraphCancel(monster: any, ability: MonsterAbilities.Ability, follow: Player?)
	local followEntity = if follow then EntityService.GetPlayerEntity(follow) else nil
	local position = if followEntity then EntityService.Position(followEntity) else nil
	queueFx(position or monster:Position(), {
		k = "teleCancel",
		e = if monster.entity then monster.entity.id else nil,
		a = ability.id,
		f = if followEntity then followEntity.id else nil,
	}, bossReach(monster))
end

-- Lets skills draw damage numbers / heals / swings with the same batching (S159: `radius` as queueFx).
function CombatService.QueueFx(position: Vector3?, event: { [string]: any }, radius: number?)
	queueFx(position, event, radius)
end

-- S159: a monster's (a boss's) dodgeable hazard pattern (HazardService.Cast; Data/HazardPatterns). Its id or nil.
function CombatService.MonsterHazard(monster: any, patternId: string, opts: any): number?
	return HazardService.Cast(monster, patternId, opts)
end

-- S159: a basic attack's windup on the clients ("aw": the monster draws back before the blow lands). S159a `shot`
-- ("melee" / "arrow" / "bolt" / "throw", st) picks the draw's pose.
function CombatService.MonsterWindup(monster: any, player: Player, seconds: number, shot: string?)
	local target = EntityService.GetPlayerEntity(player)
	if monster.entity then
		queueFx(monster:Position(), {
			k = "aw",
			s = monster.entity.id,
			t = if target then target.id else nil,
			w = seconds,
			st = shot,
		})
	end
end

-- Admin and queries --------------------------------------------------------------------------------------

function CombatService.GetTarget(player: Player): any
	local state = attackers[player]
	return if state and state.target then EntityService.Get(state.target) else nil
end

function CombatService.SetDamageOverride(player: Player, amount: number?)
	attackerState(player).damageOverride = amount
end

-- Remote --------------------------------------------------------------------------------------------------

-- S77: Weak Spot stacks end with the selected target (a new one, none, death).
local function resetWeakSpot(state: Attacker)
	state.weakTarget = nil
	state.weakStacks = 0
end

local function applyTarget(player: Player, entityId: string?, attack: boolean?)
	local state = attackerState(player)
	if state.target ~= entityId then
		resetWeakSpot(state)
	end
	if entityId == nil then
		state.target = nil
		state.attack = false
		return
	end
	state.attack = attack ~= false
	state.outOfRangeSince = nil
	local entity = EntityService.Get(entityId)
	if not entity or entity.player == player then
		state.target = nil
		return
	end
	-- Ignore targets far away (client sends what it sees; streaming radius is the natural bound).
	local myRoot = rootOf(player.Character)
	local position = EntityService.Position(entity)
	if not myRoot or not position or (position - myRoot.Position).Magnitude > 250 then
		state.target = nil
		return
	end
	if state.target ~= entityId then
		state.target = entityId
		-- Switching targets never makes the next swing come sooner.
		state.nextAttack = math.max(state.nextAttack, os.clock())
	end
end

-- SetTarget from the client. S134d: while Auto Hunt picks the targets, a target from the client is the player taking
-- over: the hunt stops (manual) and the client's choice applies.
local function onSetTarget(player: Player, entityId: string?, attack: boolean?)
	local hooks = autoGrindHooks
	if hooks and hooks.active(player) then
		hooks.manual(player)
	end
	applyTarget(player, entityId, attack)
end

-- S134d: the target Auto Hunt chose (the same state as SetTarget with attack = true; nil = no target). The server
-- attacks whenever it is in range, the client walks there.
function CombatService.SetServerTarget(player: Player, entityId: string?)
	applyTarget(player, entityId, true)
end

-- S134d: AutoGrindService registers its hooks (see AutoGrindHooks).
function CombatService.SetAutoGrindHooks(hooks: AutoGrindHooks?)
	autoGrindHooks = hooks
end

function CombatService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	EntityService = registry.Get("EntityService")
	MonsterService = registry.Get("MonsterService")
	StatService = registry.Get("StatService")
	ResourceService = registry.Get("ResourceService")
	LevelService = registry.Get("LevelService")
	PvpService = registry.Get("PvpService")
	ZoneService = registry.Get("ZoneService")
	EquipmentService = registry.Get("EquipmentService")
	StatusEffectService = registry.Get("StatusEffectService")
	PartyService = registry.Get("PartyService")
	HazardService = registry.Get("HazardService")
	Registry = registry
	-- S159: the hazards' damage, fx and targets go through this service
	HazardService.SetHandlers({
		hit = hazardHit,
		-- alive and playing (as every monster blow: monsterHitsPlayer checks the rest)
		canHit = playerAlive,
		fx = queueFx,
		entityId = function(caster: any): string?
			return if type(caster) == "table" and caster.entity then caster.entity.id else nil
		end,
		playerEntityId = function(player: Player): string?
			local entity = EntityService.GetPlayerEntity(player)
			return if entity then entity.id else nil
		end,
		resolved = function(cast: any, aimed: { Player }, hit: { Player })
			local id = cast.opts.attackId or cast.patternId
			CombatService.TelegraphResolved:Fire(cast.caster, id, aimed, hit) -- the fight meter's dodges
		end,
	})

	StatusEffectService.SetHookReader(hook)
	ResourceService.SetSupportGuard(CombatService.SupportLocked) -- S157
	-- S72: /hook values (admin) count like path nodes (NodeHook too, so /hook block gives the block's energy).
	CombatService.RegisterHookProvider(function(player: Player, id: string): number
		local own = adminHooks[player]
		return if own then own[id] or 0 else 0
	end)

	-- Own damage-reduction entries for monster blows, PvP hits and intercepted parts (ROZWOJ 7.1, 14.2).
	local OWN_REDUCTION_SOURCES: { [string]: boolean } = { monster = true, pvp = true, intercept = true }
	StatusEffectService.RegisterReductionProvider(function(player: Player, source: string): number
		-- "Last stand" (items, Clenched Teeth from S75) as an own entry under the multiplicative cap (ROZWOJ 7.1);
		-- S72: also on the part a guard intercepts.
		if not OWN_REDUCTION_SOURCES[source] then
			return 0
		end
		local lastStand = hook(player, "lastStand")
		return if lastStand > 0 and hpFraction(player) < Combat.lowHpFraction then lastStand else 0
	end)
	-- S72 Front Line: guardPerEnemy % per living monster within 10 studs, at most 5.
	StatusEffectService.RegisterReductionProvider(function(player: Player, source: string): number
		if not OWN_REDUCTION_SOURCES[source] then
			return 0
		end
		local per = hook(player, "guardPerEnemy")
		return if per > 0 then per * enemiesNear(player) else 0
	end)
	-- S76 Toxicologist (poisonedGuard, ROZWOJ 11.4): less damage from an attacker the player has poisoned (own).
	StatusEffectService.RegisterReductionProvider(function(player: Player, source: string, attacker: any?): number
		local entity = if source == "monster" and attacker
			then attacker.entity
			elseif source == "pvp" and attacker then EntityService.GetPlayerEntity(attacker)
			else nil
		if not entity then
			return 0
		end
		local guard = hook(player, "poisonedGuard")
		return if guard > 0 and StatusEffectService.HasFrom(entity, "poison", player) then guard else 0
	end)
	-- S141 Ice Blood (Logic/Chill.bloodGuard): less damage from a slowed or frozen attacker (own).
	StatusEffectService.RegisterReductionProvider(function(player: Player, source: string, attacker: any?): number
		local guard = hook(player, "iceBlood")
		if guard <= 0 or not attacker then
			return 0
		end
		local entity = if source == "monster"
			then attacker.entity
			elseif source == "pvp" then EntityService.GetPlayerEntity(attacker)
			else nil
		if not entity then
			return 0
		end
		return Chill.bloodGuard(
			guard,
			StatusEffectService.Has(entity, "slow"),
			StatusEffectService.Has(entity, "freeze")
		)
	end)
	-- S72 Relentless: furyGuard % while Fury is full.

	StatusEffectService.RegisterReductionProvider(function(player: Player, source: string): number
		if not OWN_REDUCTION_SOURCES[source] then
			return 0
		end
		local guard = hook(player, "furyGuard")
		local max = StatusEffectService.FuryMax(player)
		return if guard > 0 and max > 0 and StatusEffectService.FuryStacks(player) >= max then guard else 0
	end)

	-- Hunter A (P0): the incoming modifiers as one own entry, combined like separate entries (1 - product of 1 - r)
	StatusEffectService.RegisterReductionProvider(function(player: Player, source: string, attacker: any?): number
		if #incomingModifiers == 0 then
			return 0
		end
		local kept = 1
		for _, modifier in incomingModifiers do
			local r = modifier(player, source, attacker)
			if r > 0 then
				kept *= 1 - math.min(r, 100) / 100
			end
		end
		return (1 - kept) * 100
	end)

	-- S64 (STATY 6): melee / ranged protection is one more own entry of this hit. The hit's facts live in
	-- `incoming` only during ResourceService.Damage; S67 joins family resistance here the same way.
	StatusEffectService.RegisterReductionProvider(function(player: Player, source: string): number
		local hit = incoming[player]
		if not hit or (source ~= "monster" and source ~= "pvp") then
			return 0
		end
		return Damage.guard(
			hit.delivery,
			StatService.GetValue(player, "meleeGuard"),
			StatService.GetValue(player, "rangedGuard")
		)
	end)

	-- S67 (STATY 4, 6, 7): res_<family> lines against the family of the monster of this hit, capped at
	-- Combat.familyResCap; one more own entry under the 75 % damage reduction cap.
	StatusEffectService.RegisterReductionProvider(function(player: Player, source: string): number
		local hit = incoming[player]
		local monster = if source == "monster" and hit then hit.monster else nil
		local family = monster and monster.def and monster.def.family
		if not family then
			return 0
		end
		return (1 - Damage.familyResMul(hook(player, Bonuses.familyLine("res_", family)))) * 100
	end)

	elementServices = {
		StatusEffect = StatusEffectService,
		Entity = EntityService,
		Combat = CombatService,
		Pvp = PvpService,
		Resource = ResourceService,
	}
	-- S65: every knockback and pull breaks the Runic Seal of a moved player.
	Push.OnMoved(function(entity: any)
		if entity.kind == "player" and entity.player then
			CombatService.BreakSeal(entity.player)
		end
	end)

	MonsterService.SetCombatHandlers({
		basicAttack = monsterBasicAttack,
		telegraph = telegraph,
		resolveAbility = resolveAbility,
		rangedThrow = monsterThrow,
		attackWind = CombatService.MonsterWindup, -- S159
		died = onMonsterDied,
		damaged = function(monster: any, player: Player, dealt: number)
			CombatService.MonsterDamaged:Fire(monster, player, dealt) -- S134f: the fight meter
		end,
		-- S162e: a monster gives up a target it cannot reach (Logic/Pursuit): "Evade" over it, from the target's view
		-- (the setting "mine" shows it to that player)
		evaded = function(monster: any, player: Player?)
			local entity = monster.entity
			if not entity then
				return
			end
			local source = if player then EntityService.GetPlayerEntity(player) else nil
			queueFx(monster:Position(), { k = "dmg", e = entity.id, s = source and source.id, a = 0, ev = true })
		end,
		-- walka-ai P5 (2026-12-15): "!" over a monster that noticed a player by sight (seen near it, Combat.fxRadius)
		alerted = function(monster: any, _player: Player)
			local entity = monster.entity
			if entity then
				queueFx(monster:Position(), { k = "alert", e = entity.id })
			end
		end,
		-- 2026-12-25 (ability.heal): the green number over the healed monster
		healed = function(monster: any, ally: any, amount: number)
			local entity = ally.entity
			if entity then
				local s = if monster.entity then monster.entity.id else nil
				queueFx(ally:Position(), { k = "heal", e = entity.id, s = s, a = math.floor(amount) })
			end
		end,
		-- walka-telegrafy P1: a stun broke the cast: the red zone goes (nothing lands) and the clients shatter the circle,
		-- show "Interrupted!" over the monster and stagger it ("teleCancel" with `ip`)
		interrupted = function(monster: any, ability: MonsterAbilities.Ability, area: CFrame?)
			for i = #redZones, 1, -1 do
				local zone = redZones[i]
				if zone.monster == monster and zone.ability == ability then
					table.remove(redZones, i)
				end
			end
			queueFx(if area then area.Position else monster:Position(), {
				k = "teleCancel",
				e = if monster.entity then monster.entity.id else nil,
				a = ability.id,
				ip = true,
				cf = area,
				r = ability.radius or ability.length,
			})
		end,
		-- S72 Menace (ROZWOJ 10.3): the threat hook raises the threat of every damage of the player (not the credit).
		threatMultiplier = function(_monster: any, player: Player): number
			-- a DoT tick can outlive its source (logout, character switch): no hook reads then
			if player.Parent == nil or not PlayerStateService.GetCharacter(player) then
				return 1
			end
			local bonus = hook(player, "threat")
			local mul = if bonus > 0 then 1 + bonus / 100 else 1
			-- Strażnik (Iron Answer): providers multiply the threat of the player's damage (WarriorService)
			for _, provider in threatProviders do
				mul *= provider(player)
			end
			return mul
		end,
	})
end

function CombatService.Start()
	Net.On("SetTarget", onSetTarget)
	-- Kapłan A (pakiet C): Wave spreads a player's stun (stunSpread hook)
	StatusEffectService.Stunned:Connect(spreadStun)

	-- walka-telegrafy P3 (2026-12-15, owner): a player who stood in a red circle (or a boss pattern's aim) when it was
	-- announced and is not hit when it lands escaped it: "You slipped out!" and a whoosh, at once, to that player only
	-- (another word than "Dodge", the dodge stat)
	CombatService.TelegraphResolved:Connect(function(_caster: any, _id: string, aimed: { Player }, hit: { Player })
		for _, player in aimed do
			if player.Parent ~= nil and playerAlive(player) and not table.find(hit, player) then
				Net.Fire(player, "CombatFx", { { k = "slip" } })
			end
		end
	end)

	-- Bleed / poison / burn ticks show as small numbers in their element's colour, heal-over-time ticks as
	-- green "+N" (S29). `amount` is what the tick really did (after shields; healed HP).
	StatusEffectService.Ticked:Connect(function(entity, effect, amount: number?)
		local source = effect.source and EntityService.GetPlayerEntity(effect.source)
		local shown = math.floor(if amount then amount else effect.tickAmount or 0)
		local position = EntityService.Position(entity)
		if effect.kind == "hot" then
			if shown > 0 then
				queueFx(position, { k = "heal", e = entity.id, s = source and source.id, a = shown, hot = true })
			end
			return
		end
		local event: FxEvent = {
			k = "dmg",
			e = entity.id,
			s = source and source.id,
			a = shown,
			c = false,
			d = false,
			dot = true,
			el = effect.element or DamageText.dotElement(effect.kind), -- S70: a holy burn shows in light
		}
		if shown <= 0 then
			if entity.kind == "player" and entity.player then
				event[blockedFlag(entity.player)] = true
			elseif entity.kind == "monster" and entity.monster and entity.monster.evading then
				event.ev = true -- S162e
			elseif entity.kind == "monster" and entity.monster and entity.monster.invulnerable then
				event.im = true
			else
				return
			end
		end
		queueFx(position, event)
	end)

	-- S61: the part of a monster blow a guard took shows over the guard (the target's number is already without it).
	StatusEffectService.Intercepted:Connect(
		function(guard: Player, _target: Player, _moved: number, taken: number, attacker: any?, returned: number?)
			local guardEntity = EntityService.GetPlayerEntity(guard)
			if not guardEntity then
				return
			end
			-- S72 Retribution: the number over the monster that struck, like thorns.
			if returned and returned > 0 and type(attacker) == "table" and attacker.entity then
				queueFx(attacker:Position(), {
					k = "dmg",
					e = attacker.entity.id,
					s = guardEntity.id,
					a = math.floor(returned),
					c = false,
					d = false,
				})
			end
			local monsterEntity = if attacker and type(attacker) == "table" then attacker.entity else nil
			local event: FxEvent = {
				k = "dmg",
				e = guardEntity.id,
				s = if monsterEntity then monsterEntity.id else nil,
				a = math.floor(taken),
				c = false,
				d = false,
			}
			if taken <= 0 then
				event[blockedFlag(guard)] = true
			end
			queueFx(EntityService.Position(guardEntity), event)
		end
	)

	ResourceService.Died:Connect(function(player: Player)
		CombatService.BreakSeal(player)
		local state = attackers[player]
		if state then
			state.target = nil
			resetWeakSpot(state)
		end
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		attackers[player] = nil
		incoming[player] = nil
		adminHooks[player] = nil
	end)
	Players.PlayerRemoving:Connect(function(player)
		attackers[player] = nil
		incoming[player] = nil
		adminHooks[player] = nil
		retaliateLast[player] = nil -- S140 / S141
		shotPierce[player] = nil -- Hunter A (P0)
		diedAt[player] = nil
		supportedAt[player] = nil
	end)
	-- audyt-spolecznosc 2026-12-15: the death time and place, and heals / shields on others (ResolveKillCredit)
	ResourceService.Died:Connect(function(player: Player)
		local model = player.Character
		local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
		diedAt[player] = { at = os.clock(), position = if root then root.Position else nil }
	end)
	ResourceService.Healed:Connect(function(target: Player, _amount: number, source: Player?)
		if source and source ~= target then
			supportedAt[source] = os.clock()
		end
	end)

	local sealPolled = 0
	local cursedPolled = 0
	RunService.Heartbeat:Connect(function()
		local now = os.clock()
		-- Kapłan A (pakiet J): Cursed Chance holds full Misfortune on the enemies in combat around its players
		if now - cursedPolled >= HEX.cursedTick then
			cursedPolled = now
			for id, at in omenAt do
				if now - at >= HEX.omenGap then
					omenAt[id] = nil
				end
			end
			for _, player in Players:GetPlayers() do
				local ok, err = pcall(function()
					pollCursed(player)
				end)
				if not ok then
					log:error("cursed chance failed for %s: %s", player.Name, tostring(err))
				end
			end
		end
		-- S65: Runic Seal of every player (attacks below still run only for states with a target).
		if now - sealPolled >= SEAL_POLL then
			sealPolled = now
			for _, player in Players:GetPlayers() do
				local ok, err = pcall(function()
					pollSeal(player, now)
				end)
				if not ok then
					log:error("seal failed for %s: %s", player.Name, tostring(err))
				end
			end
		end
		for player, state in attackers do
			if state.target then
				local ok, err = pcall(function()
					tryBasicAttack(player, state, now)
				end)
				if not ok then
					log:error("attack failed for %s: %s", player.Name, tostring(err))
				end
			end
		end
		flushFx()
	end)
end

return CombatService
