--!strict
-- Skills (DESIGN §14): the hotbar (SetHotbar, PutOnBar; S137: 8 slots, the bar of the active weapon pool, nothing is
-- put on it by a level-up any more: ranks are bought, PathService places a newly bought skill), passives as a
-- StatService modifier source + combat hooks, and casting.
-- S137 (DESIGN-18 §4.1): only a skill of the active pool casts (Paths.skillUsable "cast.error.wrongPool"); after a
-- pool switch in combat every cast waits Config.SkillPools.swapLock ("cast.error.poolSwap", LockPool).
-- S57: which skills a character has, their rank, the path weapon, the passives and the skill changes of path nodes come from Logic/Paths (base + paths); the
-- bar check on load and on level changes is PathService's (Paths.validHotbar).
--   CastSkill(skillId, targetId?, aim?) -> validate (unlocked, alive, not stunned, GCD 0.5 s, cooldown, cost,
--   target, range) -> spend -> SkillFx "cast" (everyone nearby plays the skill's animation, Data/SkillMotions) ->
--   after the motion's hit time (S28, at most 0.6 s) the Skills/Types/* handler -> SkillFx impact events.
--   S28/S55/S57: the skill works as Logic/Paths.effectiveFor makes it (breakpoints at ranks 5 and 10 in the chosen
--   option, modify nodes).
-- S70: whether a channel ends early is Logic/Channel.stops (Prayer 10B steadfast keeps praying through damage);
-- Prayer 5B rolls Roll of the Dice at the end; Guardian Angel's save (StatusEffectService.AngelSaved) plays angelSave.
-- S73: extendOnKill (Bloodlust with Bloodthirst, S75): after the cast every kill (the killing blow, info.finisher)
-- lengthens the skill's running effects on the caster (StatusEffectService.Extend) up to the breakpoint's max.
-- S76 (ROZWOJ 11.3, 14.3): castTime aims before the shot (startChannel kind "castTime"): cost and cooldown at the
-- start, no basic attacks (CombatService), another skill is refused (cast.error.channeling); moving or a stun ends it
-- with the cost and the skill's cooldown back (the GCD stays), damage never; the handler fires at the end.
-- S77: the Falcon's loop lives in Skills/Companion; death, leaving the character and leaving the game stop it.
-- ReduceCooldown shortens one running cooldown (critCdr, Mage cdrPerTarget in S79).
-- S79: circle spells grow with the areaRadius hook (a copy of the definition, the VFX too); the mana share before the
-- cost goes to ctx.manaFraction (resonance); a channel with channelMove survives moving (Logic/Channel); Master Mind
-- (channelGuard) guards the whole channel and comes off at its one exit (closeChannel); vortexGuard after Elemental Vortex.
-- S80 (ROZWOJ 12.5, 14.4): the beam (Arcane Torrent) is a channel kind with ticks, mana drain and its own ends
-- (Logic/Channel "beam": a stun, a knockback through Push.Moved, moving, the target lost or out of range, no mana,
-- another cast; never damage). Every channel ends in closeChannel. Arcane Charges: a snapshot at the cast (cost
-- through Skills.cost, damage through ctx.castMul), +1 after a damaging spell, all consumed by Arcane Discharge, off
-- on death and out of combat; empowered loses a use per damaging spell; grantCharges / empower after a full channel.
-- S140 (DESIGN-18 §6.1): Phoenix Heart is a damage filter (FilterPriority.phoenixHeart, before Guardian Angel): a lethal
-- blow leaves 1 HP once per the passive's rest (hook phoenixRest; Logic/Burn.phoenixSave; the ready time lives on the
-- server only, never in the save), then invulnerability (phoenixInvuln) and a fire blast around the player.
-- S145 (Logic/Faith, DESIGN-18 §6.4): Zeal (hook `zeal`) after an offensive cast of a Mace and Flail skill takes its
-- seconds off the running cooldowns of the pool's other skills; services.Interrupt (Rebuke) ends a player's channel with
-- Logic/Channel event "interrupt". Prayer's 5B dice need no Roll of the Dice node (prayerDice reads the skill's rank limit
-- at the level, the Healer has Prayer since S145).
-- Cleric A (package G1, Logic/HealerTrunk): Steady Hand (hook uninterruptible, Logic/Channel.resists) keeps a channel
-- through damage and Rebuke; Calm Breath (hook idleRegen) multiplies the mana regeneration while no channel runs and
-- the last cast is HEALER.idleSeconds old (ResourceService.SetManaRegenFactor; rt.lastCast, server time).
-- Cleric A (package G2, Logic/HealerCrown): Rescue Flash (hook nextHealBoost) lets HEALER_CROWN.boostSkill skip its
-- cooldown and cast time every boostEvery s and doubles its heals (ctx.healBoost; a refund gives the boost back);
-- Tireless (hook freeOpen) makes the heals free in the first seconds of a fight (ResourceService.CombatStart); Second
-- Breath / Second Chance (hook resetOnce) roll once per fight on a successful resurrection to drop its cooldown.
-- Cooldowns replicate as state branch `skills` = { cd = { [skillId] = readyAt }, gcd = readyAt, channel? }
-- (server time), so the client draws the cooldown sweep.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared

local Signal = require(ReplicatedStorage.Packages.Signal)

local Banner = require(script.Parent.Parent.Skills.Banner)
local Bastion = require(script.Parent.Parent.Skills.Bastion)
local Burn = require(Shared.Logic.Burn)
local Channel = require(Shared.Logic.Channel)
local Crossbow = require(Shared.Logic.Crossbow)
local Dice = require(script.Parent.Parent.Skills.Dice)
local Faith = require(Shared.Logic.Faith)
local HealerCrown = require(Shared.Logic.HealerCrown)
local HealerTrunk = require(Shared.Logic.HealerTrunk)
local Frontline = require(Shared.Logic.Frontline)
local Falcon = require(Shared.Logic.Falcon)
local HunterMarksman = require(Shared.Logic.HunterMarksman)
local HunterRules = require(Shared.Data.HunterRules)
local HunterScout = require(Shared.Logic.HunterScout)
local Hammer = require(Shared.Logic.Hammer)
local Combat = require(Shared.Data.Combat)
local Companion = require(script.Parent.Parent.Skills.Companion)
local Context = require(script.Parent.Parent.Skills.Context)
local TreeHooks = require(script.Parent.Parent.Skills.Tree) -- drzewka 2.0
local TreeArcanist = require(Shared.Logic.TreeArcanist) -- drzewka 2.0 (Overflow's charge cap)
local Log = require(Shared.Util.Log)
local Movement = require(script.Parent.Parent.Skills.Types.Movement)
local RuneTypes = require(script.Parent.Parent.Skills.Types.Rune) -- drzewka 2.0 Mag (Runist)
local Net = require(Shared.Net)
local PathData = require(Shared.Data.Paths)
local Paths = require(Shared.Logic.Paths)
local Push = require(script.Parent.Parent.Skills.Push)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Rng = require(Shared.Logic.Rng)
local PartyLuck = require(Shared.Logic.PartyLuck)
local Roll = require(Shared.Logic.Roll)
local SkillCharges = require(Shared.Logic.SkillCharges)
local Spring = require(Shared.Logic.Spring)
local Sun = require(Shared.Logic.Sun)
local SpringRoad = require(script.Parent.Parent.Skills.Spring)
local FrontlineRoad = require(script.Parent.Parent.Skills.Frontline)
local TutorialRaid = require(script.Parent.Parent.TutorialRaid)
local Offense = require(script.Parent.Parent.Skills.Types.Offense)
local SkillData = require(Shared.Data.Skills)
local SkillMotions = require(Shared.Data.SkillMotions)
local Skills = require(Shared.Logic.Skills)
local Support = require(script.Parent.Parent.Skills.Types.Support)
local Types = require(Shared.Types)
-- Strażnik (Warrior tree A: Legion Bearer)
local BuffCategories = require(Shared.Data.BuffCategories)
local WarriorHooks = require(Shared.Logic.WarriorHooks)
local WarriorRules = require(Shared.Data.WarriorRules)

local log = Log.new("SkillService")
local crownRng = Rng.new() -- Cleric A G2: Second Chance's d6 (Logic/HealerCrown.resets)
local SCOUT = HunterRules.Scout -- Hunter A P6d: Quick Mark, Retreat / Elusive charges

local SkillService = {
	Name = "SkillService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"StatService",
		"ResourceService",
		"CombatService",
		"StatusEffectService",
		"EntityService",
		"PvpService",
		"PartyService",
		"DeathService",
		"ZoneService",
		"LevelService",
		"MountService", -- S96: a skill interrupts mounting and dismounts
	},
	-- S155: (player, skillId) after a skill cast from the bar (the CastSkill remote) succeeded; TutorialService
	Casted = Signal.new(),
}

local FX_RADIUS = 120
local RANGE_TOLERANCE = 5
-- S71 (ROZWOJ 9.5, Ardor): skills whose running cooldown the zealCdr hook shortens after an offensive cast.
local ZEAL_SKILLS = { "heal", "purify" }
local CHARGES = SkillData.ARCANE_CHARGES

local PlayerStateService: any
local CharacterService: any
local StatService: any
local ResourceService: any
local CombatService: any
local StatusEffectService: any
local EntityService: any
local PvpService: any
local PartyService: any
local DeathService: any
local ZoneService: any
local LevelService: any
local PartyAuraService: any
local MountService: any
-- S96: a cast that dismounted: until then (os.clock) a channel's start follows the rider settling to the ground (the
-- HipHeight drop is not a move).
local DISMOUNT_SETTLE = 0.6
local settling: { [Player]: number } = {}

type Handler = (ctx: Context.Ctx) -> (boolean, string?)

local HANDLERS: { [string]: Handler } = {}
for _, group in { Offense, Movement, Support, RuneTypes } do
	for kind, handler in group do
		HANDLERS[kind] = handler
	end
end

-- S80: a beam channel (Arcane Torrent): its target, ticks every `interval`, reach, mana per tick and the tick itself.
type Beam = { target: any, interval: number, ticks: number, range: number, drain: number, tick: (n: number) -> () }

-- S70: kind for Logic/Channel.stops, def = the channelled skill after Skills.effective (ctx.skill)
-- S76: kind "castTime" (aiming) with fx (the cast's ctx.fx) and onRefund (gives the cost and the cooldown back)
-- S80: ctx and onDone (closeChannel needs no closure of the loop), the beam and its target
type ChannelState = {
	skillId: string,
	token: number,
	startedAt: Vector3,
	kind: string,
	def: any,
	fx: ((data: { [string]: any }) -> ())?,
	onRefund: (() -> ())?,
	guard: string?, -- S79: skillId of the channelGuard damage reduction on the caster (removed at the end)
	ctx: Context.Ctx,
	onDone: (() -> ())?,
	onCancel: (() -> ())?, -- S80 review: an aim cut short without a refund (frees the cast's empowered use)
	target: any?,
	beam: Beam?,
	opened: number, -- Kapłan A (pakiet B): os.clock() at the start (a held beam lasts at least one tick)
}

type Runtime = {
	cooldowns: { [string]: number },
	gcd: number,
	channel: ChannelState?,
	channelToken: number,
	noCooldowns: boolean,
	infiniteResources: boolean,
	cdr: number, -- S64: % item cooldown reduction (Skills.cooldownReduction), published as { "skills", "cdr" }
	-- S144 (Logic/Crossbow): Quick Reload's % for the Crossbow's skills only, published as { "skills", "reload" }
	reload: number,
	-- S73 extendOnKill per skillId: seconds per kill, the cap and the seconds added since the cast
	extend: { [string]: { seconds: number, max: number, added: number } },
	-- S80 review: empowered uses taken by casts whose hit has not landed yet (a hit delay longer than the GCD)
	empowerPending: number,
	-- Kaplan A I1 (Roll after Roll, behaviour cdCharges): charges per skillId (Logic/Roll), published as
	-- { "skills", "charges", skillId } = { n, max, at, cd }; `cooldowns` keeps the time the next one is castable
	charges: { [string]: { state: Roll.Charges, max: number, cd: number } },
	-- Cleric A G1 (Calm Breath): server time of the last cast or channel end (nil = none yet)
	lastCast: number?,
	-- Cleric A G2: server time Rescue Flash was last used (nil = ready), the fight key of the last resetOnce roll
	boostUsedAt: number?,
	resetFight: number?,
}

local runtimes: { [Player]: Runtime } = {}
local hookCache: { [Player]: { [string]: number } } = {}
-- S137: os.clock() until which a pool switched in combat refuses casts
local poolLock: { [Player]: number } = {}
-- S80: players who got an Arcane Charge (the out-of-combat sweep in Start looks only at them)
local chargeHolders: { [Player]: boolean } = {}

local function now(): number
	return Workspace:GetServerTimeNow()
end

-- Kaplan A I2 (Eternal Wheel): how often the automatic rolls are checked (the hook autoRoll sets their interval)
local AUTO_ROLL_POLL = 0.5

-- Kaplan A I1: every die face name of the roll skills (SetDiceFace accepts these)
local DICE_FACES: { [string]: boolean } = {}
for _, def in SkillData.byId do
	for _, effect in (def.effects or {}) :: { any } do
		if effect.face then
			DICE_FACES[effect.face] = true
		end
	end
end

local function runtime(player: Player): Runtime
	local rt = runtimes[player]
	if not rt then
		rt = {
			cooldowns = {},
			gcd = 0,
			channel = nil,
			channelToken = 0,
			noCooldowns = false,
			infiniteResources = false,
			cdr = 0,
			reload = 0,
			extend = {},
			empowerPending = 0,
			charges = {},
		}
		runtimes[player] = rt
	end
	return rt
end

-- S64 (STATY 2C): item cooldown reduction (leg_cooldown, myth_cooldown) for casts, the skill bar and descriptions.
-- S144: Quick Reload's hook beside it (the Crossbow's skills only, Logic/Crossbow.cdrFor).
local function refreshCdr(player: Player)
	local rt = runtime(player)
	local cdr = Skills.cooldownReduction(CombatService.Hook(player, "cooldownReduction"))
	local reload = CombatService.Hook(player, "quickReload")
	if cdr == rt.cdr and reload == rt.reload then
		return
	end
	rt.cdr = cdr
	rt.reload = reload
	if PlayerStateService.HasState(player) and PlayerStateService.Get(player, { "skills" }) ~= nil then
		PlayerStateService.Set(player, { "skills", "cdr" }, cdr)
		PlayerStateService.Set(player, { "skills", "reload" }, reload)
	end
end

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

-- Passives ------------------------------------------------------------------------------------------------

local function passiveHooks(player: Player): { [string]: number }
	local cached = hookCache[player]
	if cached then
		return cached
	end
	local char = character(player)
	if not char then
		return {} -- not cached (see EquipmentService.GetHooks)
	end
	local hooks = Paths.passiveTotals(char, Paths.weaponTypesOf(char.equipment)).hooks
	hookCache[player] = hooks
	return hooks
end

function SkillService.PassiveHook(player: Player, id: string): number
	return passiveHooks(player)[id] or 0
end

local function passivesChanged(player: Player)
	hookCache[player] = nil
	StatService.Invalidate(player)
end

type Source = { key: string, flat: { [string]: number }?, pct: { [string]: number }? }

local function modifierSource(_player: Player, char: Types.CharacterData): Source?
	local totals = Paths.passiveTotals(char, Paths.weaponTypesOf(char.equipment))
	if next(totals.flat) == nil and next(totals.pct) == nil then
		return nil
	end
	return { key = "source.passives", flat = totals.flat, pct = totals.pct }
end

-- Hotbar and unlocks -----------------------------------------------------------------------------------------

-- Every placement goes through here, so the quest "learn" objective fires once per skill put on the bar. S137: a skill
-- of the bar's pool (barPool) with a bought rank there.
local function setHotbar(player: Player, slot: number, skillId: string?): (boolean, string?)
	local char = character(player)
	if
		not char
		or not Skills.validSlot(slot)
		or (skillId ~= nil and not Paths.canPutOnBar(char, skillId, Paths.barPoolOf(char)))
	then
		return false, "error.badRequest"
	end
	-- A skill sits in one slot only: moving it clears the old slot.
	if skillId then
		for key, existing in char.hotbar do
			if existing == skillId and key ~= tostring(slot) then
				PlayerStateService.Set(player, { "character", "hotbar", key }, nil)
			end
		end
	end
	PlayerStateService.Set(player, { "character", "hotbar", tostring(slot) }, skillId)
	if skillId ~= nil then
		QuestEvents.fire(player, "learn", { skillId = skillId })
	end
	return true, nil
end

-- Remote PutOnBar (S56, ROZWOJ 3.3) and the auto-put: without `slot` the first free slot (nothing when the skill is
-- already on the bar; "skills.error.barFull" when there is no free slot), with `slot` that slot is replaced.
function SkillService.PutOnBar(player: Player, skillId: string, slot: number?): (boolean, string?)
	local char = character(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local ok, err = Paths.canPutOnBar(char, skillId, Paths.barPoolOf(char))
	if not ok then
		return false, err
	end
	if slot ~= nil then
		return setHotbar(player, slot, skillId)
	end
	for _, existing in char.hotbar do
		if existing == skillId then
			return true, nil
		end
	end
	local free = Skills.firstFreeSlot(char.hotbar)
	if not free then
		return false, "skills.error.barFull"
	end
	return setHotbar(player, free, skillId)
end

-- S137 (DESIGN-18 §4.1): SetPoolBar of the active pool's bar (PathService): the same rules as SetHotbar.
function SkillService.SetSlot(player: Player, slot: number, skillId: string?): (boolean, string?)
	return setHotbar(player, slot, skillId)
end

-- S137: after a pool switch in combat every cast waits `seconds` (Config.SkillPools.swapLock).
function SkillService.LockPool(player: Player, seconds: number)
	poolLock[player] = os.clock() + seconds
end

-- S56: passive ranks and hooks are refreshed on every level change (a new level raises rank limits only). S137
-- (DESIGN-18 §3): nothing is put on the bar by a level-up any more, ranks are bought (PathService); going down,
-- LevelService and PathService clean the ranks and the bars.
local function onLevelChanged(player: Player, _newLevel: number, _oldLevel: number)
	passivesChanged(player)
end

-- Admin helpers --------------------------------------------------------------------------------------------

function SkillService.SetNoCooldowns(player: Player, enabled: boolean)
	local rt = runtime(player)
	rt.noCooldowns = enabled
	if enabled then
		table.clear(rt.cooldowns)
		table.clear(rt.charges)
		rt.gcd = 0
		PlayerStateService.Set(player, { "skills" }, { cd = {}, gcd = 0, cdr = rt.cdr, reload = rt.reload })
	end
end

function SkillService.SetInfiniteResources(player: Player, enabled: boolean)
	runtime(player).infiniteResources = enabled
end

-- Passives changed outside a level change (admin S28; S57 PathService: nodes, weapon).
function SkillService.RefreshPassives(player: Player)
	passivesChanged(player)
end

-- Casting -----------------------------------------------------------------------------------------------------

local function sendFx(player: Player, data: { [string]: any })
	local entity = EntityService.GetPlayerEntity(player)
	local position = entity and EntityService.Position(entity)
	if not position then
		return
	end
	Net.FireList(EntityService.PlayersNear(position, FX_RADIUS), "SkillFx", data)
end

local services: Context.Services

local function publishCooldowns(player: Player)
	local rt = runtime(player)
	PlayerStateService.Set(player, { "skills", "cd" }, table.clone(rt.cooldowns))
	PlayerStateService.Set(player, { "skills", "gcd" }, rt.gcd)
	-- Kaplan A I1: charges (Roll after Roll); the client counts the ones back since from `at` and `cd`
	local charges: { [string]: { [string]: number } } = {}
	for id, entry in rt.charges do
		charges[id] = { n = entry.state.stored, max = entry.max, at = entry.state.readyAt, cd = entry.cd }
	end
	PlayerStateService.Set(player, { "skills", "charges" }, charges)
end

-- Kaplan A I1 (Roll after Roll): the cooldown of a skill with charges follows its charges (castable while one is
-- ready). A changed cooldown elsewhere (zeal) is honoured by the cast (castCharges).
local function syncCharges(rt: Runtime, skillId: string, t: number)
	local entry = rt.charges[skillId]
	if not entry then
		return
	end
	Roll.chargesNow(entry.state, t, entry.cd, entry.max)
	local ready = Roll.nextReady(entry.state, t)
	rt.cooldowns[skillId] = (if ready > t then ready else nil) :: any
end

-- Spends a charge of a cast (cooldown just computed). Without cdCharges (> 1) the skill's charges are dropped and the
-- plain cooldown is set.
local function castCharges(rt: Runtime, skillId: string, t: number, cooldown: number, max: number?)
	if not max or max <= 1 then
		rt.charges[skillId] = nil
		rt.cooldowns[skillId] = t + cooldown
		return
	end
	local entry = rt.charges[skillId]
	if not entry then
		entry = { state = Roll.newCharges(max), max = max, cd = cooldown }
		rt.charges[skillId] = entry
	end
	entry.max = max
	entry.cd = cooldown
	if not Roll.chargeCast(entry.state, t, cooldown, max) then
		-- the cast check passed: another source shortened the cooldown, so the charge is back now
		entry.state.readyAt = t
		Roll.chargeCast(entry.state, t, cooldown, max)
	end
	syncCharges(rt, skillId, t)
end

-- Ends one skill's cooldown at once (Carnage kills reset Charge and Blade Whirl, ROZWOJ 10.4). The GCD stays.
-- True when the skill was cooling down.
function SkillService.ResetCooldown(player: Player, skillId: string): boolean
	local rt = runtimes[player]
	local ready = rt and rt.cooldowns[skillId]
	if not rt or not ready or ready <= now() then
		return false
	end
	rt.cooldowns[skillId] = nil
	rt.charges[skillId] = nil -- Kaplan A I1: full charges
	publishCooldowns(player)
	return true
end

-- S76: shortens one running cooldown by `seconds` (critCdr; S79 cdrPerTarget). The GCD stays.
function SkillService.ReduceCooldown(player: Player, skillId: string, seconds: number)
	local rt = runtimes[player]
	if not rt or rt.noCooldowns or seconds <= 0 then
		return
	end
	local entry = rt.charges[skillId]
	if entry then
		-- Kaplan A I1: the charge being restored comes back sooner
		local t = now()
		Roll.chargeReduce(entry.state, t, seconds)
		syncCharges(rt, skillId, t)
		publishCooldowns(player)
		return
	end
	local ready = rt.cooldowns[skillId]
	if not ready then
		return
	end
	rt.cooldowns[skillId] = math.max(now(), ready - seconds)
	publishCooldowns(player)
end

-- Kapłan A (pakiet C, Forge of Wrath): shortens every running cooldown (charges too) by `seconds`. The GCD stays.
function SkillService.ReduceCooldowns(player: Player, seconds: number)
	local rt = runtimes[player]
	if not rt or rt.noCooldowns or seconds <= 0 then
		return
	end
	local ids: { [string]: boolean } = {}
	for id in rt.cooldowns do
		ids[id] = true
	end
	for id in rt.charges do
		ids[id] = true
	end
	for id in ids do
		SkillService.ReduceCooldown(player, id, seconds)
	end
end

-- Arcane Charges (S80) ---------------------------------------------------------------------------------------

-- ROZWOJ 12.5: charges work with Arcane Discharge and the path's weapon only; others never pay their cost
local function chargesEnabled(char: Types.CharacterData): boolean
	return (Paths.skillUsable(char, CHARGES.consumer, Paths.weaponTypesOf(char.equipment)))
end

-- Charges that count now (none out of combat or after their 15 s).
local function chargesOf(player: Player, caster: any): number
	local stacks, expiresAt = StatusEffectService.Stacks(caster, "arcaneCharge")
	return Skills.chargesNow(stacks, expiresAt, now(), ResourceService.InCombat(player))
end

-- Sets the charges to `stacks` (at least the running ones, StatusEffectService ApplyOptions.stacks) or, without
-- `stacks`, adds one; the time starts again. One entry: source = the player, no skillId, category own.
local function giveCharges(player: Player, caster: any, stacks: number?)
	StatusEffectService.Apply(caster, "arcaneCharge", {
		duration = CHARGES.duration,
		maxStacks = TreeArcanist.chargeMax(SkillService.PassiveHook(player, "chargeMax")), -- drzewka 2.0 Overflow
		stacks = stacks,
		source = player,
		category = "own",
		value = 0,
	})
	chargeHolders[player] = true
end

local function dropCharges(player: Player, caster: any?)
	if caster then
		StatusEffectService.Remove(caster, "arcaneCharge")
	end
	chargeHolders[player] = nil
end

-- Channels -----------------------------------------------------------------------------------------------------

-- S70 (Prayer 5B, ROZWOJ 9.4): Roll of the Dice as the player would cast it (rank from the level, at least 1, their
-- breakpoint choices and nodes), one face for half its duration; works without knowing the skill.
local function prayerDice(ctx: Context.Ctx)
	local diceCtx = Context.diceFor(ctx.player, ctx.character, ctx.caster, ctx.root)
	if diceCtx then
		diceCtx.rollDice({ half = true })
	end
end

-- Cleric A, Last Ward (Skills/Bastion.autoShield): the Cleric's Shield of Faith (BASTION.autoSkill) as it would cast
-- it (its rank, at least 1; its breakpoints and nodes) on `target` alone, free: no second or extra targets, no cost, no
-- cooldown. True when it was cast.
local function autoShieldCast(cleric: Player, target: any): boolean
	local char = character(cleric)
	local base = SkillData.get(SkillData.BASTION.autoSkill)
	local caster = EntityService.GetPlayerEntity(cleric)
	local model = cleric.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not char or not base or base.class ~= char.class or not caster or not root then
		return false
	end
	local rank = Paths.skillRank(char, base.id)
	if rank <= 0 then
		rank = math.max(1, Skills.rankAt(base, char.level))
	end
	local def, behaviour = Paths.effectiveFor(char, base.id, Paths.weaponTypesOf(char.equipment), rank)
	local bp = table.clone(behaviour)
	bp.secondTarget = nil
	bp.extraTargets = nil
	local ctx = Context.new(cleric, def, rank, char, caster, root, services, bp)
	ctx.target = target
	local handler = Support[def.type]
	return handler ~= nil and (handler(ctx))
end

-- Evocation / Prayer after the full channel: mana back (Prayer also to the party), Prayer 5B's dice and (S80,
-- ROZWOJ 12.5) Evocation 10B's charges and Empowering Invocation. An interrupted channel gives none of these.
local function completeChannel(player: Player, ctx: Context.Ctx)
	local maxMana = StatService.GetValue(player, "maxMana")
	ResourceService.Add(player, "mana", maxMana * ctx.value("mana") / 100)
	if ctx.skill.values.group then
		for _, ally in ctx.alliesInCircle(ctx.root.Position, 40) do
			if ally ~= player then
				ResourceService.Add(ally, "mana", StatService.GetValue(ally, "maxMana") * ctx.value("group") / 100)
			end
		end
	end
	-- S70 (Prayer 5B): the prayer ends with Roll of the Dice for the party
	if ctx.bp.roll then
		prayerDice(ctx)
	end
	local char = character(player)
	local grant = ctx.bp.grantCharges
	if grant and grant > 0 and char and chargesEnabled(char) then
		local max = TreeArcanist.chargeMax(SkillService.PassiveHook(player, "chargeMax")) -- drzewka 2.0 Overflow
		giveCharges(player, ctx.caster, TreeArcanist.gain(chargesOf(player, ctx.caster), grant, max))
	end
	local empower = ctx.bp.empower
	if empower and empower.uses > 0 then
		StatusEffectService.Apply(ctx.caster, "empowered", {
			duration = SkillData.EMPOWERED.duration,
			value = ctx.resolve(empower.pct),
			stacks = empower.uses,
			maxStacks = empower.uses,
			source = player,
			category = "own",
		})
	end
end

-- S80: the only way a channel ends (time up, Logic/Channel stop, another cast, death, leaving). Clears the state,
-- removes what the channel put on the caster (channelGuard, S79) and tells the clients (beamEnd / aimEnd + fizzle /
-- channelEnd).
-- `completed`: the channel ran its full time (aiming shoots, Evocation / Prayer restore); `refund` gives an aim's cost
-- and cooldown back (S76).
local function closeChannel(player: Player, completed: boolean, reason: string?, refund: boolean?, event: string?)
	local rt = runtimes[player]
	local channel = rt and rt.channel
	if not rt or not channel then
		return
	end
	-- Kapłan A (pakiet B, Zenith's drawback, Logic/Sun.breakSilences): a held beam broken by a stun, a push or an
	-- interrupt silences the caster: no skill for `silence` s (the global cooldown held; SkillService has no silence
	-- effect of its own yet)
	local zenith = channel.kind == "beam" and channel.ctx.bp.beam or nil
	if zenith and not completed and Sun.breakSilences(event) and not rt.noCooldowns then
		rt.gcd = math.max(rt.gcd, now() + zenith.silence)
		publishCooldowns(player)
	end
	rt.channel = nil
	rt.channelToken += 1
	rt.lastCast = now() -- G1 Calm Breath: the idle time starts when the channel ends
	PlayerStateService.Set(player, { "skills", "channel" }, nil)
	-- S79 Master Mind: only this channel's guard entry (StatusEffectService.Remove by skillId)
	local guard = channel.guard
	if guard then
		StatusEffectService.Remove(channel.ctx.caster, "damageReduction", guard)
	end
	local fx = channel.fx
	if channel.kind == "castTime" then
		if completed then
			if channel.onDone then
				channel.onDone()
			end
		else
			if refund and channel.onRefund then
				channel.onRefund()
			elseif channel.onCancel then
				channel.onCancel()
			end
			if fx then
				fx({ v = "aimEnd" })
				fx({ v = "fizzle" })
			end
		end
	elseif channel.kind == "beam" then
		if fx then
			fx({ v = "beamEnd" }) -- the clients put the ray out and stop the motion's loop
		end
	elseif completed then
		completeChannel(player, channel.ctx)
	elseif fx then
		fx({ v = "channelEnd" }) -- cut short: the clients stop the motion's loop and give the caster's walk back
	end
	if reason then
		Net.Fire(player, "Toast", reason, nil, "warning")
	end
end

-- S76: `refund` gives an aim's cost and cooldown back (Channel.stops). S80: a thin wrapper of closeChannel.
local function interruptChannel(player: Player, reason: string?, refund: boolean?)
	local rt = runtimes[player]
	if rt and rt.channel then
		closeChannel(player, false, reason, refund)
	end
end

-- Warrior tree A (Interrupt, Data/WarriorRules.interrupt): an enemy's hit breaks `target`'s channel, aim or beam
-- (Logic/Channel "interrupt", like Rebuke) and that skill cannot be cast for `seconds` (its cooldown ends no sooner).
-- The id of the broken skill, nil when nothing was running.
function SkillService.InterruptLock(target: Player, seconds: number): string?
	local rt = runtimes[target]
	local channel = rt and rt.channel
	if not rt or not channel or not Channel.stops(channel.kind, "interrupt", channel.def) then
		return nil
	end
	local skillId = channel.skillId
	closeChannel(target, false, "cast.interrupted", false)
	if seconds > 0 then
		rt.cooldowns[skillId] = math.max(rt.cooldowns[skillId] or 0, now() + seconds)
		publishCooldowns(target)
	end
	return skillId
end

-- S126: every cooldown and the GCD at once, a running channel or aim broken off (the start of a ranked round). The
-- admin's no-cooldown mode stays as it is.
function SkillService.ResetAllCooldowns(player: Player)
	local rt = runtimes[player]
	if not rt then
		return
	end
	interruptChannel(player, nil, false)
	table.clear(rt.cooldowns)
	table.clear(rt.charges)
	rt.gcd = 0
	publishCooldowns(player)
end

-- Toast of a channel stopped by `event` (S76: a cancelled aim says so; S80: a lost target says nothing).
local function stopReason(event: Channel.Event, refund: boolean): string?
	if refund then
		return "cast.aimCancelled"
	elseif event == "target" then
		return nil
	elseif event == "range" then
		return "cast.error.beamRange"
	elseif event == "noMana" then
		return "cast.error.resource.mana"
	end
	return "cast.interrupted"
end

-- Channels (Evocation, Prayer), with `onDone` (S76, ROZWOJ 14.3) aiming: the castTime wait before the shot, and with
-- `beam` (S80, ROZWOJ 12.5) the beam of Arcane Torrent: a tick every beam.interval, each draining beam.drain mana.
-- Logic/Channel.stops decides what ends it; every end goes through closeChannel.
local function startChannel(ctx: Context.Ctx, onDone: (() -> ())?, onRefund: (() -> ())?, beam: Beam?)
	local player = ctx.player
	local rt = runtime(player)
	rt.channelToken += 1
	local token = rt.channelToken
	local kind = if beam then "beam" elseif onDone then "castTime" else "channel"
	local duration = if beam
		then beam.ticks * beam.interval
		elseif onDone then ctx.skill.castTime or 0
		else ctx.scaled(ctx.skill.duration)
	local channel: ChannelState = {
		skillId = ctx.skill.id,
		token = token,
		startedAt = ctx.root.Position,
		kind = kind,
		def = ctx.skill,
		fx = ctx.fx,
		onRefund = onRefund,
		guard = nil,
		ctx = ctx,
		onDone = onDone,
		target = if beam then beam.target else nil,
		beam = beam,
		opened = os.clock(),
	}
	rt.channel = channel
	StatService.SetSprint(player, false) -- channelling stops the sprint (S18)
	PlayerStateService.Set(
		player,
		{ "skills", "channel" },
		{ skill = ctx.skill.id, endsAt = now() + duration, duration = duration, kind = kind }
	)
	if kind == "castTime" then
		ctx.fx({ v = "aim", t = if ctx.target then ctx.target.id else nil, p = ctx.point, d = duration })
	elseif kind == "channel" then
		ctx.fx({ t = ctx.caster.id, d = duration }) -- the channel's aura and rune (the cast event went before, S80)
	end
	-- S79 Master Mind (ROZWOJ 12.5): damage reduction for the whole channel or beam (not for aiming), off at closeChannel
	local guard = Skills.channelGuard(kind, SkillService.PassiveHook(player, "channelGuard"), duration)
	if guard then
		StatusEffectService.Apply(ctx.caster, guard.kind, {
			duration = guard.duration,
			value = guard.value,
			source = player,
			skillId = guard.skillId,
			category = guard.category,
		})
		channel.guard = guard.skillId
	end
	local Entity = EntityService
	task.spawn(function()
		local started = os.clock()
		local nextTick = 1
		while true do
			task.wait(0.1)
			if rt.channelToken ~= token then
				return
			end
			local model = player.Character
			local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
			-- S70 / S76 / S80: Logic/Channel decides; the checks go before the tick, so no tick lands after a reason.
			-- Every event that applies counts (a stunned Prayer pushed away still ends on "move").
			local events: { string } = {} -- Channel.Event names
			if not root or ResourceService.IsDead(player) then
				table.insert(events, "death")
			else
				if
					StatusEffectService.IsDisabled(ctx.caster)
					and not TreeHooks.uninterruptible(player, channel.def) -- drzewka 2.0 (Bedrock)
				then
					table.insert(events, "disabled")
				end
				local settleUntil = settling[player]
				if settleUntil and os.clock() < settleUntil then
					-- S96: the rider drops to the ground after a dismount; only the height of the start follows
					local start = channel.startedAt
					channel.startedAt = Vector3.new(start.X, root.Position.Y, start.Z)
				end
				if Channel.afterMove(kind, (root.Position - channel.startedAt).Magnitude, channel.def) then
					table.insert(events, "move")
				end
				if beam then
					if not ctx.isEnemy(beam.target) then
						table.insert(events, "target")
					else
						local distance = Entity.BodyDistance(beam.target, root.Position)
						if not distance or distance > beam.range + RANGE_TOLERANCE then
							table.insert(events, "range")
						end
					end
				end
			end
			local event, refund = Channel.firstStop(kind, events, channel.def)
			if event then
				closeChannel(player, false, stopReason(event :: any, refund), refund, event)
				return
			end
			if beam then
				local elapsed = os.clock() - started
				while nextTick <= beam.ticks and elapsed >= nextTick * beam.interval - 1e-3 do
					if
						beam.drain > 0
						and not rt.infiniteResources
						and not ResourceService.SpendMana(player, beam.drain)
					then
						if Channel.stops(kind, "noMana", channel.def) then
							closeChannel(player, false, stopReason("noMana", false), false)
							return
						end
					end
					local ok, err = pcall(beam.tick :: any, nextTick)
					if not ok then
						log:error("%s tick failed: %s", channel.skillId, tostring(err))
						closeChannel(player, false)
						return
					end
					nextTick += 1
					if rt.channelToken ~= token then
						return
					end
				end
				if nextTick > beam.ticks then
					closeChannel(player, true)
					return
				end
			elseif os.clock() - started >= duration then
				closeChannel(player, true)
				return
			end
		end
	end)
end

-- S80 (services.Beam, Types/Offense.beam): mana per tick from Skills.drain with the cast's CostMods (charges, hooks,
-- saving); refused when the mana does not pay one tick (the cost is 0, so nothing was spent).
local function startBeam(ctx: Context.Ctx, target: any, tick: (n: number) -> ()): (boolean, string?)
	local player = ctx.player
	local rt = runtime(player)
	local drain =
		Skills.drain(ctx.skill, ctx.rank, StatService.GetValue(player, "maxMana"), ctx.costMods, ctx.character.level)
	if drain > 0 and not rt.infiniteResources then
		local _, mana = ResourceService.Get(player)
		if mana < drain then
			return false, "cast.error.resource.mana"
		end
	end
	startChannel(ctx, nil, nil, {
		target = target,
		interval = ctx.skill.interval or 0.5,
		ticks = Skills.beamTicks(ctx.skill),
		range = ctx.skill.range or 30,
		drain = drain,
		tick = tick,
	})
	return true, nil
end

local function resolveTarget(player: Player, skill: SkillData.SkillDef, targetId: string?): any
	if targetId then
		local entity = EntityService.Get(targetId)
		if entity then
			return entity
		end
	end
	if skill.target == "enemy" then
		return CombatService.GetTarget(player)
	end
	return nil
end

-- Element of the equipped weapon (mage weapons only), from the derived stats.
local function weaponElement(player: Player): string?
	local weapon = PlayerStateService.Get(player, { "derived", "weapon" })
	return if type(weapon) == "table" then weapon.element else nil
end

-- Base speed of the equipped weapon (nil = unarmed), for the skill damage normalisation (S54, Skills.speedFactor).
local function weaponSpeed(player: Player): number?
	local weapon = PlayerStateService.Get(player, { "derived", "weapon" })
	return if type(weapon) == "table" and type(weapon.speed) == "number" then weapon.speed else nil
end

-- Types whose handler may still refuse (no dead ally): they run at once, so the refusal reaches the caster.
-- S80: a beam too (no mana for a tick, a lost target).
local INSTANT: { [string]: boolean } = { resurrect = true, channel = true, beam = true }

-- S128: ArenaService taken lazily (it depends on this service through its Deps; wzór S60), never in Init.
local Registry: any = nil
local function arenaService(): any?
	if not Registry then
		return nil
	end
	local ok, service = pcall(Registry.Get, "ArenaService")
	return if ok then service else nil
end

local function cast(player: Player, skillId: string, targetId: string?, aim: any): (boolean, string?)
	-- S96 (DESIGN-15 §2): pressing a skill stops mounting, even when the cast is refused below
	MountService.Interrupt(player)
	local char = character(player)
	local base = SkillData.get(skillId)
	if not char or not base or base.class ~= char.class then
		return false, "error.badRequest"
	end
	-- S128: a fighter knocked out in a 3v3 match watches from the bench (ArenaService lazily: it needs this service)
	local arena = arenaService()
	if arena and arena.IsSidelined(player) then
		return false, "arena.error.out"
	end
	-- S57: rank from Logic/Paths (S137: bought in the active pool, path skills with their node), the pool, the path
	-- weapon
	local weapons = Paths.weaponTypesOf(char.equipment)
	local usable, usableErr = Paths.skillUsable(char, skillId, weapons)
	if not usable then
		return false, usableErr
	end
	local rank = Paths.skillRank(char, skillId)
	if rank <= 0 or base.type == "passive" then
		return false, "cast.error.notLearned"
	end
	-- S137 (DESIGN-18 §4.1): a pool switched in combat waits Config.SkillPools.swapLock
	local lock = poolLock[player]
	if lock and os.clock() < lock then
		return false, "cast.error.poolSwap"
	end
	-- S28/S57: numbers and behaviours at this rank (breakpoints in the chosen option, modify nodes).
	local skill, behaviour = Paths.effectiveFor(char, skillId, weapons, rank)
	-- S79 Broad Rings: circle spells grow; the VFX event carries the grown radius. Always on a copy: without sources
	-- effectiveFor returns the data definition itself.
	local radiusPct = SkillService.PassiveHook(player, "areaRadius")
	if radiusPct ~= 0 then
		local grown = Skills.areaRadius(skill, radiusPct)
		if grown ~= skill.radius then
			skill = table.clone(skill)
			skill.radius = grown
		end
	end
	-- Hunter A P6b (King's Arrow, Logic/HunterMarksman.aimTime): the S3 of either pool aims shorter
	if (skill.castTime or 0) > 0 and skill.role == "S3" and CombatService.Hook(player, "marksKingsArrow") > 0 then
		skill = table.clone(skill)
		skill.castTime = HunterMarksman.aimTime(skill.castTime :: number)
	end
	-- Strażnik (Warrior tree A, Legion Bearer): Order to Advance reaches further and lasts longer (legionOrder hook)
	local legion = WarriorRules.legionOrder
	if skillId == legion.skill and CombatService.Hook(player, "legionOrder") > 0 then
		skill = WarriorHooks.legionOrder(skill, legion.radius, legion.durationMul, BuffCategories.rules.maxRadius)
	end
	skill, behaviour = TreeHooks.adjustSkill(player, skill, behaviour) -- drzewka 2.0 (changed copies or the same)
	local caster = EntityService.GetPlayerEntity(player)
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not caster or not root or ResourceService.IsDead(player) then
		return false, "error.wrongPhase"
	end
	-- Kapłan A (pakiet C, Logic/Hammer): full Embers make this cast of the ember skill free and its radius larger
	local embers = Hammer.spendsEmbers(skillId)
		and Hammer.emberFull(
			StatusEffectService.StacksFrom(caster, "embers", player, Hammer.EMBER_KEY),
			SkillService.PassiveHook(player, Hammer.HOOKS.embers)
		)
	if embers and skill.radius then
		skill = table.clone(skill)
		skill.radius = Hammer.emberRadius(skill.radius :: number)
	end
	if StatusEffectService.IsDisabled(caster) then
		return false, "cast.error.disabled"
	end
	-- S142 (DESIGN-18 §4.1): no element check of its own any more (S18's wrongElement error): the weapon's element
	-- picks the Mage's pool and a skill of another pool stops at "cast.error.wrongPool" (Paths.skillUsable above).
	-- S74: a rooted guard cannot leap (like Charge); its self variant goes with it
	if
		(skill.type == "blink" or skill.type == "charge" or skill.type == "guard")
		and (StatusEffectService.IsRooted(caster) or StatService.IsHeld(player))
	then
		return false, "cast.error.disabled"
	end
	local rt = runtime(player)
	-- S76 (ROZWOJ 14.3): another skill never ends an aim (it says so, before the quiet cooldown message: the GCD is
	-- still running in the first half second); Focus and Prayer are still ended by interruptChannel below.
	if rt.channel and rt.channel.kind == "castTime" then
		return false, "cast.error.channeling"
	end
	local t = now()
	-- Cleric A G2, Rescue Flash: the boosted skill ignores its own cooldown (the GCD stays) and its cast time
	local boostHook = SkillService.PassiveHook(player, HealerCrown.HOOKS.nextHealBoost)
	local boosted = HealerCrown.boostReady(boostHook, skillId, rt.boostUsedAt, t)
	if not rt.noCooldowns and (t < rt.gcd or (not boosted and t < (rt.cooldowns[skillId] or 0))) then
		return false, "cast.error.cooldown"
	end
	local treeOk, treeErr = TreeHooks.canCast(player, skill) -- drzewka 2.0
	if not treeOk then
		return false, treeErr or "cast.error.disabled"
	end
	if boosted and skill.castTime then
		skill = table.clone(skill)
		skill.castTime = nil
	end

	-- Target / point resolution and range.
	local target = resolveTarget(player, skill, targetId)
	local point: Vector3? = nil
	if typeof(aim) == "Vector3" then
		local v = aim :: Vector3
		-- Reject NaN / infinite aims (they would teleport blinks into nowhere).
		if v.X ~= v.X or v.Y ~= v.Y or v.Z ~= v.Z or v.Magnitude > 1e6 then
			return false, "error.badRequest"
		end
		point = v
	end
	-- Cleric A (pakiet H, Leap to the Wounded, Logic/Frontline): a skill with allyLeap cast on an allied player within
	-- the leap's range goes to them (Types/Offense.target heals instead of striking; no safe-zone refusal then)
	local leapSpec = behaviour.allyLeap
	local leapAlly = false
	if
		leapSpec
		and target
		and target.kind == "player"
		and target.player
		and target ~= caster
		and PartyService.AreAllies(player, target.player)
	then
		if ResourceService.IsDead(target.player) then
			return false, "cast.error.invalidTarget"
		end
		local distance = EntityService.BodyDistance(target, root.Position)
		if not Frontline.leaps(leapSpec, true, false, if distance then distance - RANGE_TOLERANCE else math.huge) then
			return false, "cast.error.range"
		end
		leapAlly = true
	end
	local offensive = Skills.offensive(skill) and not leapAlly -- S74
	-- start-R02: the goblin raid of a new character's first minutes is fought in the city (server/TutorialRaid)
	if offensive and ZoneService.GetPvpZone(player) == "green" and not TutorialRaid.active(player) then
		return false, "cast.error.safeZone"
	end
	if skill.target == "enemy" and not leapAlly then
		if not target or target == caster then
			return false, "cast.error.noTarget"
		end
		local isEnemy = (target.kind == "monster" and target.monster and target.monster:IsAlive())
			or (target.kind == "player" and target.player and (PvpService.CanAttack(player, target.player)))
		-- Hunter A P4 (Falcon Shield, HunterRules.Falcon): Dive on an ally of the help group shields them
		local allyDive = not isEnemy
			and skill.needsFalcon == true
			and target.kind == "player"
			and target.player ~= nil
			and not ResourceService.IsDead(target.player)
			and PartyService.AreAllies(player, target.player)
			and CombatService.Hook(player, "diveShield") > 0
		if not isEnemy and not allyDive then
			return false, "cast.error.invalidTarget"
		end
		if isEnemy and CombatService.OverCap(player, target) then
			return false, "cast.error.overLevel" -- S157 (Logic/LevelLock)
		end
		-- 2026-12-11: measured to the target's body, not its centre (a huge boss's centre is ~25 studs up)
		local distance = EntityService.BodyDistance(target, root.Position)
		if not distance or distance > (skill.range or Combat.meleeRange) + RANGE_TOLERANCE then
			return false, "cast.error.range"
		end
	elseif skill.target == "point" and skill.type ~= "blink" then
		if not point then
			local targetPosition = target and EntityService.Position(target)
			-- S74 (ROZWOJ 10.5): a banner with no aim and no target stands at the caster's feet
			local ahead = if skill.type == "banner"
				then root.CFrame:PointToWorldSpace(Vector3.new(1.45, 0, -0.6)) -- 2026-12-23: SkillKeys/warBanner
				else root.Position + root.CFrame.LookVector * math.min(skill.range or 10, 10)
			point = targetPosition or ahead
		end
		local p = point :: Vector3
		local offset = p - root.Position
		local range = skill.range or 30
		if offset.Magnitude > range then
			point = root.Position + offset.Unit * range
		end
	end

	-- Hunter A P4 (Dive): the caster's falcon; with the permanent falcon's node a Dive out of combat releases it now
	if skill.needsFalcon and not Companion.ready(player, true) then
		return false, "cast.error.noFalcon"
	end

	-- S80 (ROZWOJ 12.5): Arcane Charges now; a weapon change (or the end of combat) takes them off
	local charges = chargesOf(player, caster)
	if StatusEffectService.Stacks(caster, "arcaneCharge") > 0 and (charges == 0 or not chargesEnabled(char)) then
		dropCharges(player, caster)
		charges = 0
	end
	-- Cost (S54: one formula with the bar and the description; Mage mana grows with the character level).
	local costMods: Skills.CostMods = {
		costReduce = StatService.GetValue(player, "costReduce"), -- S62 item saving
		-- S76: trapCost; S79: areaCost / spellCost; S80: chargeCost; drzewka 2.0: tree modules may change them
		hooks = TreeHooks.costHooks(player, skill, passiveHooks(player)),
		charges = charges, -- S80: Skills.cost counts them for damaging spells only
	}
	local cost = Skills.cost(skill, rank, char.level, char.class, costMods)
	if embers then
		cost = 0
	end
	local resource = skill.resource
	-- Cleric A G2, Tireless: the heals cost no mana in the first seconds of a fight (a cast out of one opens it)
	if cost > 0 then
		local _, combatAge = ResourceService.CombatStart(player)
		if
			HealerCrown.freeCast(
				SkillService.PassiveHook(player, HealerCrown.HOOKS.freeOpen),
				skill.type,
				resource,
				combatAge
			)
		then
			cost = 0
		end
	end
	-- S79 (resonance): the mana share before this cast pays (also with infinite resources)
	local _, manaBefore = ResourceService.Get(player)
	local manaFraction = manaBefore / math.max(1, StatService.GetValue(player, "maxMana"))
	-- Cleric A (pakiet H, Sacrifice, Logic/Frontline.hpPay): HP the cast took instead of the mana it lacked
	local paidHp = 0
	if cost > 0 and resource and not rt.infiniteResources then
		local ok = if resource == "mana"
			then ResourceService.SpendMana(player, cost)
			else ResourceService.SpendEnergy(player, cost)
		if not ok and resource == "mana" then
			local hp, mana = ResourceService.Get(player)
			local price = Frontline.hpPay(
				cost,
				mana,
				hp,
				StatService.GetValue(player, "maxHp"),
				SkillService.PassiveHook(player, Frontline.HOOKS.hpCost)
			)
			if price then
				ResourceService.SetHp(player, hp - price)
				paidHp = price
				ok = true
			end
		end
		if not ok then
			return false, `cast.error.resource.{resource}`
		end
	end
	-- the cost back (a refund, a cancelled aim): the HP when the cast paid with HP
	local function payBack()
		if paidHp > 0 then
			ResourceService.Add(player, "hp", paidHp)
		elseif cost > 0 and resource and not rt.infiniteResources then
			ResourceService.Add(player, resource, cost)
		end
	end
	-- S80 review: the empowered use this cast reserved (see the snapshot below); `consume` takes the stack off, else
	-- the reservation is just freed (refund, fizzle). Runs at most once per cast.
	local empowerReserved = false
	local function releaseEmpower(consume: boolean)
		if not empowerReserved then
			return
		end
		empowerReserved = false
		rt.empowerPending = math.max(0, rt.empowerPending - 1)
		if consume then
			StatusEffectService.UseStack(caster, "empowered")
		end
	end
	-- Cleric A G2: the Rescue Flash this cast takes (given back by both refunds)
	local boostBefore = rt.boostUsedAt
	if boosted then
		rt.boostUsedAt = t
	end
	local function refundBoost()
		if boosted then
			rt.boostUsedAt = boostBefore
		end
	end
	local function refund()
		releaseEmpower(false)
		refundBoost()
		payBack()
		if not rt.noCooldowns then
			rt.cooldowns[skillId] = nil
			local entry = rt.charges[skillId]
			if entry then
				Roll.chargeRefund(entry.state, entry.max) -- Kaplan A I1
			end
			rt.gcd = 0
			publishCooldowns(player)
		end
	end
	-- S76: a cancelled aim gives the cost and this skill's cooldown back; the GCD stays.
	local function refundAim()
		releaseEmpower(false)
		refundBoost()
		payBack()
		if not rt.noCooldowns then
			rt.cooldowns[skillId] = nil
			local entry = rt.charges[skillId]
			if entry then
				Roll.chargeRefund(entry.state, entry.max) -- Kaplan A I1
			end
			publishCooldowns(player)
		end
	end

	-- S96 (DESIGN-15 §2): a skill dismounts first, then it is cast
	if MountService.IsRiding(player) then
		MountService.Dismount(player, "skill")
		settling[player] = os.clock() + DISMOUNT_SETTLE
	end
	-- S80: a new cast ends a channel or a beam (Logic/Channel "cast"); a refused cast above never does
	local running = rt.channel
	if running and (Channel.stops(running.kind, "cast", running.def)) then
		closeChannel(player, false)
	end
	local ctx = Context.new(player, skill, rank, char, caster, root, services, behaviour)
	ctx.target = target
	ctx.point = point
	ctx.manaFraction = manaFraction
	if embers then
		-- Kapłan A (pakiet C): the Embers are spent by this cast (it adds none)
		StatusEffectService.TakeStacks(caster, "embers", player, Hammer.EMBER_KEY)
		ctx.embersSpent = true
	end
	ctx.costMods = costMods
	-- S80 (ROZWOJ 12.5): a snapshot of the charges and empowered for every hit of this cast (waves, echo, splash,
	-- the Torrent's ticks)
	local spell = Skills.isSpell(skill)
	local consumes = Skills.consumesCharges(skill)
	local castMul = 1
	if consumes then
		castMul *= Skills.dischargeFactor(ctx.value("perCharge"), charges)
		ctx.chargesSpent = charges
	elseif spell and charges > 0 then
		castMul *= Skills.chargeDamageFactor(charges, ctx.hook("chargeDamage"))
	end
	if spell then
		-- one use per damaging spell: uses already reserved by casts still before their hit do not count again
		local uses, _, pct = StatusEffectService.Stacks(caster, "empowered")
		if uses > rt.empowerPending then
			castMul *= 1 + pct / 100
			empowerReserved = true
			rt.empowerPending += 1
		end
	end
	ctx.castMul = castMul
	TreeHooks.beforeCast(ctx) -- drzewka 2.0
	if boosted then
		ctx.healBoost = HealerCrown.boostMul(boostHook) -- G2 Rescue Flash
	end
	if not rt.noCooldowns then
		rt.gcd = t + SkillData.GCD
		-- S144 (Logic/Crossbow): Quick Reload on the Crossbow's skills only
		local cooldown = Skills.cooldown(skill, rank, Crossbow.cdrFor(skill.pool, rt.cdr, rt.reload), behaviour)
		-- Hunter A P6d (Logic/HunterScout): Quick Mark (markFast) on the Hunter's Mark
		if skillId == SCOUT.MARK_SKILL then
			cooldown = HunterScout.markCooldown(cooldown, CombatService.Hook(player, "markFast"))
		end
		-- Kaplan A I1: Roll after Roll; F: Twin Springs (zoneLimit) gives its fields as charges (Logic/Spring.charges).
		-- Hunter A P6d (Logic/SkillCharges): Retreat / Elusive add Disengage charges (disengageCharges hook); P6e: Snare
		-- Master adds a Hunter's Snare charge (huntersSnareCharges hook, HunterRules.Snare.CHARGE_HOOKS)
		local chargeHook, chargeCap = SkillCharges.hookFor(SCOUT.CHARGE_HOOKS, skillId), SCOUT.maxDisengageCharges
		if not chargeHook then
			chargeHook, chargeCap =
				SkillCharges.hookFor(HunterRules.Snare.CHARGE_HOOKS, skillId), HunterRules.Snare.masterCharges
		end
		local castMax = if chargeHook
			then SkillCharges.count(Spring.charges(behaviour), CombatService.Hook(player, chargeHook), chargeCap)
			else Spring.charges(behaviour)
		cooldown = TreeHooks.cooldown(player, skill, cooldown) -- drzewka 2.0
		castCharges(rt, skillId, t, cooldown, castMax)
		ctx.cooldown = cooldown -- S76: critCdr shortens this
		publishCooldowns(player)
	end
	ResourceService.MarkCombat(player)
	-- Offensive skills end the respawn protection even when they hit nothing (S22).
	if offensive then
		StatusEffectService.BreakRespawnShield(player)
	end

	-- After a successful handler: breakpoint effects on the caster.
	local function finished()
		local selfEffects = skill.selfEffects
		if selfEffects and not ctx.skipSelfEffects then
			for _, effect in selfEffects do
				ctx.applyEffect(caster, effect)
			end
		end
		if behaviour.selfHeal then
			ctx.heal(player, StatService.GetValue(player, "maxHp") * behaviour.selfHeal / 100)
		end
		-- S79 Mantle of Elements (vortexGuard, ROZWOJ 12.4): damage reduction until the last wave of Elemental Vortex;
		-- its own key (destroyer_mantle), so it multiplies with other reductions under the cap (7.1)
		local mantle = Skills.castGuard(skill, SkillService.PassiveHook(player, "vortexGuard"))
		if mantle then
			StatusEffectService.Apply(caster, mantle.kind, {
				duration = mantle.duration,
				value = mantle.value,
				source = player,
				skillId = mantle.skillId,
				category = mantle.category,
			})
		end
		-- S80 (ROZWOJ 12.5): Arcane Discharge spends every charge (reclaiming mana per charge with chargeReclaim);
		-- other damaging spells add one (the Torrent at the start of its beam); empowered loses a use
		if consumes then
			dropCharges(player, caster)
			local spent = ctx.chargesSpent or 0
			local reclaim = ctx.hook("chargeReclaim")
			if reclaim > 0 and spent > 0 then
				local flow = Skills.manaFlow(char.level) -- 2026-12-11 (Skills.manaFlow)
				ResourceService.Add(
					player,
					"mana",
					StatService.GetValue(player, "maxMana") * flow * reclaim / 100 * spent
				)
			end
		elseif spell and chargesEnabled(char) then
			giveCharges(player, caster, nil)
		end
		releaseEmpower(true)
		TreeHooks.afterCast(ctx) -- drzewka 2.0
		-- Cleric A G2, Second Breath / Second Chance: one roll per fight drops this skill's cooldown
		if not rt.noCooldowns then
			local fight = ResourceService.CombatStart(player)
			local reset, rolled = HealerCrown.resets(
				SkillService.PassiveHook(player, HealerCrown.HOOKS.resetOnce),
				skillId,
				rt.resetFight,
				fight,
				crownRng:next()
			)
			if rolled then
				rt.resetFight = fight
			end
			if reset then
				rt.cooldowns[skillId] = nil
				publishCooldowns(player)
			end
		end
		-- S73 extendOnKill: a new cast starts from zero added seconds
		local extend = behaviour.extendOnKill
		if extend then
			rt.extend[skillId] = { seconds = extend.seconds, max = ctx.resolve(extend.max), added = 0 }
		end
		-- S65 (STATY 5): Full Draw after an offensive skill or a trap (a trap is an attack too).
		if offensive or skill.type == "trap" then
			CombatService.PrimeFullDraw(player)
		end
		-- S71 Ardor (zealCdr): every successful offensive cast, hit or not, shortens the running cooldowns of
		-- ZEAL_SKILLS; now() because this runs after the motion's hit delay.
		local zeal = if offensive and not rt.noCooldowns then SkillService.PassiveHook(player, "zealCdr") else 0
		if zeal > 0 then
			local at = now()
			local shortened = false
			for _, id in ZEAL_SKILLS do
				local ready = rt.cooldowns[id]
				if ready and ready > at then
					rt.cooldowns[id] = math.max(at, ready - zeal)
					shortened = true
				end
			end
			if shortened then
				publishCooldowns(player)
			end
		end
		-- S145 Zeal (Logic/Faith.zealCut): an offensive cast of a Mace and Flail skill shortens the running cooldowns of
		-- the pool's other skills
		local zealCut = if offensive and not rt.noCooldowns
			then Faith.zealCut(skill.pool, SkillService.PassiveHook(player, "zeal"))
			else 0
		if zealCut > 0 then
			local at = now()
			local shortened = false
			for id, ready in rt.cooldowns do
				local def = SkillData.get(id)
				if id ~= skillId and def and Faith.zealShortens(def.pool) and ready > at then
					rt.cooldowns[id] = math.max(at, ready - zealCut)
					shortened = true
				end
			end
			if shortened then
				publishCooldowns(player)
			end
		end
	end

	if skill.type == "channel" then
		-- S80: the cast event of a channel carries its time (the motion loops for it) and channelMove (walk speed)
		ctx.fx({ v = "cast", d = ctx.scaled(skill.duration), mv = skill.channelMove })
		startChannel(ctx)
		finished()
		return true, nil
	end
	-- Hunter A P4: a falcon skill (Dive) is the falcon's own handler, whatever its target type
	local handler = if skill.needsFalcon then Support.falconDive else HANDLERS[skill.type]
	if not handler then
		refund()
		return false, "error.internal"
	end
	local function run(): (boolean, string?)
		local success, a, b = pcall(handler, ctx)
		if not success then
			log:error("%s failed: %s", skillId, tostring(a))
			refund()
			if skill.type == "beam" then
				ctx.fx({ v = "fizzle" })
			end
			return false, "error.internal"
		end
		if not a then
			-- The handler refused (e.g. no dead ally to revive): nothing was spent.
			refund()
			if skill.type == "beam" then
				ctx.fx({ v = "fizzle" }) -- S80: the cast event already started the motion's loop
			end
			return false, b
		end
		finished()
		return true, nil
	end

	-- S76 (ROZWOJ 11.3, 14.3): aim first; the shot fires at the end without the motion's hit delay and without a new
	-- range check (the arrow flies). A target that died or stopped being an enemy meanwhile gives everything back.
	local castTime = TreeHooks.castTime(player, skill, skill.castTime or 0) -- drzewka 2.0
	if castTime ~= (skill.castTime or 0) then
		skill = table.clone(skill)
		skill.castTime = castTime
		ctx.skill = skill
	end
	if castTime > 0 then
		ctx.fx({
			v = "cast",
			t = if target then target.id else nil,
			p = point,
			mv = behaviour.castMove,
			ct = castTime,
			w = skill.hits, -- S115 (DESIGN-16 §0.2.3): the aimed cast's motion variant, looks only
		})
		startChannel(ctx, function()
			if skill.target == "enemy" and not ctx.isEnemy(ctx.target) then
				refundAim()
				ctx.fx({ v = "aimEnd" })
				Net.Fire(player, "Toast", "cast.error.noTarget", nil, "warning")
				return
			end
			ctx.fx({ v = "aimEnd" })
			local ok, err = run()
			if not ok and err then
				Net.Fire(player, "Toast", err, nil, "warning")
			end
		end, refundAim)
		local aiming = rt.channel
		if aiming then
			aiming.onCancel = function()
				releaseEmpower(false)
			end
		end
		return true, nil
	end

	-- S28: everyone nearby starts the animation now; the blow lands at the motion's hit time.
	local delay = if INSTANT[skill.type] then 0 else SkillMotions.hitDelay(skillId)
	local isBeam = skill.type == "beam"
	ctx.fx({
		v = "cast",
		t = if target then target.id else nil,
		p = point,
		-- S80: a beam walks at channelMove % (5B) and loops its motion for the whole beam
		mv = if isBeam then skill.channelMove else behaviour.castMove,
		d = if isBeam then Skills.beamTicks(skill) * (skill.interval or 0.5) else nil,
		-- Kapłan A (pakiet B): a skill held as a beam (Zenith; its data type is not "beam"), so the clients loop it
		bm = if isBeam and skill.hold then true else nil,
		-- S114 (DESIGN-16 §0.2.3): the waves after breakpoints and nodes, looks only (the motion's variant)
		w = skill.hits,
	})
	if delay <= 0 then
		return run()
	end
	task.delay(delay, function()
		-- Killed or stunned during the windup: the skill fizzles and its cost comes back.
		if
			player.Parent == nil
			or ResourceService.IsDead(player)
			or (StatusEffectService.IsDisabled(caster) and not TreeHooks.uninterruptible(player, skill)) -- drzewka 2.0
			or player.Character ~= model
		then
			refund()
			ctx.fx({ v = "fizzle" })
			return
		end
		local ok, err = run()
		if not ok and err then
			Net.Fire(player, "Toast", err, nil, "warning")
		end
	end)
	return true, nil
end

function SkillService.Cast(player: Player, skillId: string, targetId: string?, aim: Vector3?): (boolean, string?)
	local ok, err = cast(player, skillId, targetId, aim)
	if ok then
		runtime(player).lastCast = now() -- G1 Calm Breath
	end
	return ok, err
end

-- Cleric A G1 (Calm Breath): ResourceService's mana regeneration factor of `player`.
local function manaRegenFactor(player: Player): number
	local hook = SkillService.PassiveHook(player, HealerTrunk.HOOKS.idleRegen)
	if hook <= 0 then
		return 1
	end
	local rt = runtimes[player]
	local last = rt and rt.lastCast
	return HealerTrunk.manaRegenMul(hook, if last then now() - last else nil, rt ~= nil and rt.channel ~= nil)
end

-- Cleric A G1 (Steady Hand): the uninterruptible hook keeps `player`'s channel through `event` (Logic/Channel.resists).
local function steady(player: Player, event: Channel.Event): boolean
	return Channel.resists(event, SkillService.PassiveHook(player, HealerTrunk.HOOKS.uninterruptible))
end

-- Hunter A P4 (the Falconer's permanent falcon, Services/HunterFalconService): a Context of `skillId` as the player
-- would cast it now, also without knowing it (the Crossbow, the Bow's Falcon not bought): the bought rank, else the
-- rank the character's level allows, at least 1 (Logic/Falcon.rank), with their breakpoint choices and nodes. Nil
-- without a character of the skill's class, a body or an entity.
function SkillService.ContextFor(player: Player, skillId: string): Context.Ctx?
	local char = character(player)
	local def = SkillData.get(skillId)
	if not char or not def or def.class ~= char.class then
		return nil
	end
	local caster = EntityService.GetPlayerEntity(player)
	local model = player.Character
	local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not caster or not root then
		return nil
	end
	local rank = Falcon.rank(Paths.skillRank(char, skillId), Skills.rankAt(def, char.level))
	local skill, behaviour = Paths.effectiveFor(char, skillId, Paths.weaponTypesOf(char.equipment), rank)
	return Context.new(player, skill, rank, char, caster, root, services, behaviour)
end

-- S140 Phoenix Heart ---------------------------------------------------------------------------------------------

-- Server time the passive is ready again (no entry = ready).
local phoenixReady: { [Player]: number } = {}

-- After a save (the blow already left 1 HP, the filter already gave the invulnerability): a fire blast of `blast` %
-- magic attack on the enemies within PHOENIX.radius (monsters and attackable players).
local function phoenixRise(player: Player, blast: number)
	local entity = EntityService.GetPlayerEntity(player)
	local position = entity and EntityService.Position(entity)
	if not entity or not position or ResourceService.IsDead(player) then
		return
	end
	local radius = SkillData.PHOENIX.radius
	local params: any = { kind = "magic", multiplier = blast / 100, element = "fire", canDodge = false, isSkill = true }
	local options = { skill = "phoenixHeart", noProc = true, delivery = "ranged", consumeShot = false }
	local function near(other: any): boolean
		local at = EntityService.Position(other)
		return at ~= nil and Vector3.new(at.X - position.X, 0, at.Z - position.Z).Magnitude <= radius + 1.5
	end
	for _, other in EntityService.QueryMonsters(position, radius + 4) do
		if other.monster and other.monster:IsAlive() and near(other) then
			CombatService.DealDamage(player, other, params, nil, options)
		end
	end
	for _, other in EntityService.QueryPlayers(position, radius + 4) do
		local victim: Player? = other.player
		if
			victim
			and victim ~= player
			and not ResourceService.IsDead(victim)
			and near(other)
			and (PvpService.CanAttack(player, victim))
		then
			CombatService.DealDamage(player, other, params, nil, options)
		end
	end
	sendFx(player, { s = "phoenixHeart", v = "phoenixSave", t = entity.id, p = position, r = radius, el = "fire" })
	Net.Fire(player, "Toast", "skills.phoenixSave", nil, "success")
end

local function phoenixFilter(player: Player, amount: number, source: string, _attacker: any?): number
	local blast = SkillService.PassiveHook(player, "phoenixHeart")
	if blast <= 0 then
		return amount
	end
	local t = now()
	local allowed, saved = Burn.phoenixSave(ResourceService.Get(player), amount, source, true, phoenixReady[player], t)
	if saved then
		phoenixReady[player] = Burn.phoenixReady(t, SkillService.PassiveHook(player, "phoenixRest"))
		-- Invulnerability (shorter after a player's blow) right away, so the other blows of the same server step
		-- (several monsters in one Heartbeat) already miss; only the blast, fx and toast wait.
		local entity = EntityService.GetPlayerEntity(player)
		if entity then
			StatusEffectService.Apply(entity, "invuln", {
				duration = Burn.phoenixInvuln(SkillService.PassiveHook(player, "phoenixInvuln"), source == "pvp"),
				source = player,
				skillId = "phoenixHeart",
			})
		end
		task.defer(phoenixRise, player, blast)
	end
	return allowed
end

function SkillService.Init(registry)
	Registry = registry
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	StatService = registry.Get("StatService")
	ResourceService = registry.Get("ResourceService")
	CombatService = registry.Get("CombatService")
	StatusEffectService = registry.Get("StatusEffectService")
	EntityService = registry.Get("EntityService")
	PvpService = registry.Get("PvpService")
	PartyService = registry.Get("PartyService")
	DeathService = registry.Get("DeathService")
	ZoneService = registry.Get("ZoneService")
	LevelService = registry.Get("LevelService")
	MountService = registry.Get("MountService")
	-- S73: not in Deps: PartyAuraService -> PathService -> SkillService would be a cycle. Deps only order Init and
	-- BehindAnchor is called on a cast, after every Init.
	PartyAuraService = registry.Get("PartyAuraService")

	services = {
		Combat = CombatService,
		StatusEffect = StatusEffectService,
		Resource = ResourceService,
		Stat = StatService,
		Entity = EntityService,
		Pvp = PvpService,
		Party = PartyService,
		Death = DeathService,
		PartyAura = PartyAuraService,
		Zone = ZoneService,
		Fx = sendFx,
		Beam = startBeam, -- S80
		-- S145 (Rebuke): an enemy's hit ends `target`'s channel, aim or beam (Logic/Channel "interrupt")
		Interrupt = function(target: Player): boolean
			local rt = runtimes[target]
			local channel = rt and rt.channel
			if
				not channel
				or steady(target, "interrupt")
				or not (Channel.stops(channel.kind, "interrupt", channel.def))
			then
				return false
			end
			closeChannel(target, false, "cast.interrupted", false, "interrupt")
			return true
		end,
		Toast = function(p: Player, key: string, args: { [string]: any }?, kind: string?)
			Net.Fire(p, "Toast", key, args, kind)
		end,
		PassiveHook = SkillService.PassiveHook,
		ReduceCooldown = SkillService.ReduceCooldown, -- S76: critCdr
		-- drzewka 2.0 (Arcanist): adds `gain` Arcane Charges (up to the cap); the skill of the caster's running channel,
		-- aim or beam (nil = none)
		GiveCharges = function(p: Player, gain: number)
			local entity = EntityService.GetPlayerEntity(p)
			local char = character(p)
			if entity and char and chargesEnabled(char) and gain > 0 then
				local max = TreeArcanist.chargeMax(SkillService.PassiveHook(p, "chargeMax"))
				giveCharges(p, entity, TreeArcanist.gain(chargesOf(p, entity), gain, max))
			end
		end,
		Casting = function(p: Player): string?
			local rt = runtimes[p]
			return if rt and rt.channel then rt.channel.skillId else nil
		end,
		ReduceCooldowns = SkillService.ReduceCooldowns, -- Kapłan A (pakiet C): Forge of Wrath
		WeaponElement = weaponElement,
		WeaponSpeed = weaponSpeed,
	}
	-- S74: the banner folder exists before clients wait for it
	Banner.folder()
	-- S65: shared helpers of Skills/Context (most wounded ally, heal an ally) for CombatService's Saving Blow.
	Context.bind(services)
	TreeHooks.bind(services) -- drzewka 2.0
	-- Kapłan A (pakiet J, Ill Omen): CombatService breaks a tripped player's channel the way Rebuke does
	CombatService.SetInterrupt(services.Interrupt)

	StatService.RegisterModifierSource("passives", modifierSource)
	CombatService.RegisterHookProvider(SkillService.PassiveHook)
	-- S140: Phoenix Heart before Guardian Angel (an angel then stays for the next lethal blow)
	ResourceService.SetDamageFilter(phoenixFilter, ResourceService.FilterPriority.phoenixHeart)
	ResourceService.SetManaRegenFactor(manaRegenFactor) -- Cleric A G1 (Calm Breath)
end

function SkillService.Start()
	ResourceService.Died:Connect(function(player: Player)
		StatService.SetSprint(player, false)
		Companion.stop(player) -- S77
		-- S80 (ROZWOJ 12.5): charges and empowered end with death (CleanseOnDeath keeps buffs)
		local entity = EntityService.GetPlayerEntity(player)
		dropCharges(player, entity)
		if entity then
			StatusEffectService.Remove(entity, "empowered")
		end
	end)
	-- S80: a knockback or a pull ends a beam (Logic/Channel "knockback"); other channels keep the distance rule
	Push.Moved:Connect(function(entity: any)
		local moved: Player? = entity.player
		local rt = if moved then runtimes[moved] else nil
		local channel = rt and rt.channel
		if moved and channel then
			local stop, refund = Channel.stops(channel.kind, "knockback", channel.def)
			if stop and not TreeHooks.uninterruptible(moved, channel.def) then -- drzewka 2.0
				closeChannel(moved, false, "cast.interrupted", refund, "knockback")
			end
		end
	end)
	-- S80: Arcane Charges end with combat (Config.CombatTimeout), not only after their 15 s
	task.spawn(function()
		while true do
			task.wait(1)
			for holder in chargeHolders do
				local entity = if holder.Parent then EntityService.GetPlayerEntity(holder) else nil
				if not entity then
					chargeHolders[holder] = nil
				elseif chargesOf(holder, entity) == 0 then
					dropCharges(holder, entity)
				end
			end
		end
	end)
	-- Kaplan A I2 (Eternal Wheel, hook autoRoll = seconds): while the Cleric fights, the party within the dice's
	-- radius gets a face every that many seconds (Roll of the Dice as they would cast it); the Cleric gets none
	task.spawn(function()
		while true do
			task.wait(AUTO_ROLL_POLL)
			for _, player in Players:GetPlayers() do
				local interval = SkillService.PassiveHook(player, "autoRoll")
				local char = if interval > 0 then character(player) else nil
				local entity = if char then EntityService.GetPlayerEntity(player) else nil
				local model = player.Character
				local root = model and model:FindFirstChild("HumanoidRootPart") :: BasePart?
				if
					char
					and entity
					and root
					and not ResourceService.IsDead(player)
					and ResourceService.InCombat(player)
					and Dice.autoDue(player, interval)
				then
					local diceCtx = Context.diceFor(player, char, entity, root)
					if diceCtx then
						diceCtx.rollDice({ exclude = player })
					end
				end
			end
		end
	end)
	-- Kaplan A I2 (Shared Chance, dice bp.rollSharedCrit): an ally's crit gives mana to the Cleric whose face they hold
	CombatService.Crit:Connect(function(player: Player)
		Dice.onCrit(player, function(ally: Player, caster: Player, skillId: string): boolean
			local entity = EntityService.GetPlayerEntity(ally)
			return entity ~= nil and StatusEffectService.HasSkillFrom(entity, caster, skillId)
		end, function(caster: Player, spec: PartyLuck.SharedCrit, lastAt: number?, t: number): number
			if ResourceService.IsDead(caster) then
				return 0
			end
			local mana = PartyLuck.sharedMana(StatService.GetValue(caster, "maxMana"), spec, lastAt, t)
			if mana > 0 then
				ResourceService.Add(caster, "mana", mana)
			end
			return mana
		end)
	end)
	-- S72 Carnage (ROZWOJ 10.4): the killing blow of a player under Carnage ends the cooldowns of its reset skills.
	-- One boss has no kills, so there only the Fury bonus works; boss helpers are ordinary kills.
	CombatService.MonsterKilled:Connect(function(info)
		local finisher = info.finisher
		if finisher and StatusEffectService.PlayerHas(finisher, "carnage") then
			for _, id in PathData.HOOK_RULES.carnage.resets do
				SkillService.ResetCooldown(finisher, id)
			end
		end
		-- S73 extendOnKill: monsters only (no PvP), the killing blow like Carnage
		local rt = if finisher then runtimes[finisher] else nil
		local casterEntity = if finisher then EntityService.GetPlayerEntity(finisher) else nil
		if finisher and rt and casterEntity then
			for id, spec in rt.extend do
				local step = math.min(spec.seconds, spec.max - spec.added)
				if step > 0 and StatusEffectService.Extend(casterEntity, finisher, id, step) then
					spec.added += step
				else
					rt.extend[id] = nil -- the buff ended or the cap is reached
				end
			end
		end
	end)
	Net.Handle("SetHotbar", setHotbar)
	Net.Handle("PutOnBar", function(player: Player, skillId: string, slot: number?): (boolean, string?)
		return SkillService.PutOnBar(player, skillId, slot)
	end)
	Net.Handle("CastSkill", function(player: Player, skillId: string, targetId: string?, aim: any): (boolean, string?)
		local ok, err = cast(player, skillId, targetId, aim)
		if ok then
			SkillService.Casted:Fire(player, skillId)
		end
		return ok, err
	end)
	-- Kaplan A I1 (Die in Hand): an ally rerolls the face of their last roll once
	Net.Handle("RerollDice", function(player: Player): (boolean, string?)
		if not character(player) or ResourceService.IsDead(player) then
			return false, "error.wrongPhase"
		end
		return Dice.reroll(player)
	end)
	-- Kaplan A I1 (Loaded Dice): the favourite face of the player's dice (a face of a roll skill), "" = none
	Net.Handle("SetDiceFace", function(player: Player, face: string): (boolean, string?)
		local char = character(player)
		if not char then
			return false, "error.wrongPhase"
		end
		if face ~= "" and not DICE_FACES[face] then
			return false, "error.badRequest"
		end
		local value: string? = if face == "" then nil else face
		if char.diceFace ~= value then
			PlayerStateService.Set(player, { "character", "diceFace" }, value)
		end
		return true, nil
	end)
	Dice.SetPublisher(function(player: Player, view: { [string]: any })
		if PlayerStateService.HasState(player) and PlayerStateService.Get(player, { "skills" }) ~= nil then
			PlayerStateService.Set(player, { "skills", "dice" }, view)
		end
	end)
	-- S56: the one-time "character progression has changed" notice was seen.
	-- Kapłan A (pakiet B, Zenith): the key of a held beam was let go; it ends cleanly after at least its first tick
	Net.On("EndBeam", function(player: Player)
		local rt = runtimes[player]
		local channel = rt and rt.channel
		if not rt or not channel or channel.kind ~= "beam" or not channel.def.hold then
			return
		end
		local token = channel.token
		local wait = Sun.releaseDelay(os.clock() - channel.opened, channel.def.interval or 0.5)
		local function finish()
			local live = rt.channel
			if live and live.token == token then
				closeChannel(player, false)
			end
		end
		if wait > 0 then
			task.delay(wait + 0.15, finish) -- the channel loop looks every 0.1 s
		else
			finish()
		end
	end)
	Net.On("AckRework", function(player: Player)
		if character(player) then
			PlayerStateService.Set(player, { "character", "reworkNotice" }, false)
		end
	end)
	LevelService.LevelChanged:Connect(onLevelChanged)
	-- S64: equipment changes clear EquipmentService's hook cache before StatService.Invalidate, so the value is fresh.
	StatService.Changed:Connect(function(player: Player)
		refreshCdr(player)
	end)

	-- Taking damage interrupts channels.
	ResourceService.Damaged:Connect(function(player: Player, amount: number)
		if amount > 0 then
			-- S70: Logic/Channel decides (Prayer 10B steadfast keeps praying)
			-- S76: never an aim (Channel.stops "castTime")
			local channel = runtime(player).channel
			if
				channel
				and not steady(player, "damage")
				and Channel.stops(channel.kind, "damage", channel.def)
				and not TreeHooks.uninterruptible(player, channel.def) -- drzewka 2.0 (Bedrock)
			then
				interruptChannel(player, "cast.interrupted")
			end
			-- Cleric A, Last Ward: an allied Cleric's free Shield of Faith below the hook % of max HP
			Bastion.autoShield(services, player, autoShieldCast)
		end
	end)
	-- Cleric A, Warden: a shield after Guardian Angel's or a Bastion shield's save (Skills/Bastion.warden)
	StatusEffectService.ShieldSaved:Connect(function(player: Player, caster: Player?)
		Bastion.warden(services, player, caster)
	end)
	-- Cleric A, Dew: a heal over time's tick returns mana to its healer (Skills/Spring.manaTick)
	StatusEffectService.Ticked:Connect(function(_entity: any, effect: any, amount: number?)
		if effect.kind == "hot" and amount then
			SpringRoad.manaTick(services, effect.source, effect.skillId, amount)
		end
	end)
	-- S70: Guardian Angel left the player at 1 HP
	StatusEffectService.AngelSaved:Connect(function(player: Player, caster: Player?)
		Bastion.warden(services, player, caster) -- Cleric A, Warden
		local entity = EntityService.GetPlayerEntity(player)
		if not entity then
			return
		end
		local from = if caster then EntityService.GetPlayerEntity(caster) else nil
		sendFx(player, {
			s = "guardianAngel",
			v = "angelSave",
			t = entity.id,
			p = EntityService.Position(entity),
			c = if from then from.id else nil,
		})
		Net.Fire(player, "Toast", "skills.angelSave", nil, "success")
	end)
	CharacterService.CharacterEntered:Connect(function(player: Player)
		hookCache[player] = nil
		local rt = runtime(player)
		table.clear(rt.cooldowns)
		table.clear(rt.extend)
		table.clear(rt.charges)
		rt.gcd = 0
		rt.cdr = Skills.cooldownReduction(CombatService.Hook(player, "cooldownReduction"))
		rt.reload = CombatService.Hook(player, "quickReload")
		PlayerStateService.Set(player, { "skills" }, { cd = {}, gcd = 0, cdr = rt.cdr, reload = rt.reload })
		Dice.publish(player) -- Kaplan A I1: the Coin's next face survives a respawn
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		hookCache[player] = nil
		interruptChannel(player, nil)
		Companion.stop(player) -- S77
		local rt = runtimes[player]
		if rt then
			table.clear(rt.extend)
		end
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "skills" }, nil)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		Companion.stop(player, true) -- S77: the entity is gone
		chargeHolders[player] = nil -- S80
		settling[player] = nil -- S96
		poolLock[player] = nil -- S137
		phoenixReady[player] = nil -- S140
		TreeHooks.playerRemoving(player) -- drzewka 2.0
		Bastion.forget(player) -- Cleric A, Last Ward's cooldown
		Dice.forget(player) -- Kaplan A I1
		SpringRoad.forget(player) -- Cleric A F: Dew's window, Twin Springs' fields
		FrontlineRoad.forget(player) -- Cleric A H: Rhythm's counts
		task.defer(function()
			runtimes[player] = nil
			hookCache[player] = nil
		end)
	end)
end

return SkillService
