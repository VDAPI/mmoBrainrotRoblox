--!strict
-- Hunter A P1 (Data/HunterRules/Focus, Logic/HunterFocus): the Marksman's Focus. Only characters with the `focus` hook
-- above 0 (checked once a second) are sampled, at Focus.tick (10 Hz): standing still adds charges to the own effect
-- "focus" (Hud/HunterMeter, the "focus" status aura). A shot modifier (CombatService.RegisterShotModifier) spends one
-- charge on the next basic attack or skill hit for the bow's / crossbow's bonus and a pierce: projectile skills pierce
-- in Skills/Types/Offense (CombatService.ShotPierce), basic attacks here after BasicHit (monsters). Long Breath
-- (focusCharges), Slayer (focusBoss: faster while the target is a boss) and Quick Hand (focusOnDisengage: Disengage
-- fills Focus). An area cast spends one charge for all its targets (Focus.castWindow). The character model's attribute
-- "FocusMax" tells the meter the charges it may hold.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local HunterFocus = require(Shared.Logic.HunterFocus)
local Items = require(Shared.Data.Items)
local Traits = require(Shared.Logic.Traits)
local Types = require(Shared.Types)

local HunterFocusService = {
	Name = "HunterFocusService",
	Deps = {
		"CombatService",
		"StatusEffectService",
		"EntityService",
		"SkillService",
		"PlayerStateService",
		"ResourceService",
	},
}

local RULES = HunterFocus.RULES
local HOLDER_CHECK = 1 -- seconds between the checks of who has the hook
local MAX_DT = 0.5 -- a longer gap between samples (a server hitch) counts as this many seconds
local PENDING_FOR = 2 -- seconds a spent basic shot waits for its BasicHit
local MAX_ATTRIBUTE = "FocusMax"
local DISENGAGE = "disengage"

local CombatService: any
local StatusEffectService: any
local EntityService: any
local SkillService: any
local PlayerStateService: any
local ResourceService: any

type Pending = { target: any, params: any, pierce: number, at: number }

local holders: { [Player]: boolean } = {}
local states: { [Player]: HunterFocus.State } = {}
local pending: { [Player]: Pending } = {}
local spent: { [Player]: HunterFocus.Spent } = {}

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function alive(player: Player): boolean
	return PlayerStateService.GetPhase(player) == "playing"
		and player.Character ~= nil
		and not ResourceService.IsDead(player)
end

local function crossbow(player: Player): boolean
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local item = character and (character.equipment :: any).weapon
	local def = item and Items.get(item.id)
	return HunterFocus.isCrossbow(if def then def.type else nil)
end

local function maxOf(player: Player): number
	return HunterFocus.maxCharges(CombatService.Hook(player, "focusCharges"))
end

local function publishMax(player: Player, max: number?)
	local character = player.Character
	if character and character:GetAttribute(MAX_ATTRIBUTE) ~= max then
		character:SetAttribute(MAX_ATTRIBUTE, max)
	end
end

-- Sets the charges to `stacks` (at least the running ones) and starts their time again.
local function give(player: Player, entity: any, stacks: number, max: number)
	StatusEffectService.Apply(entity, "focus", {
		duration = RULES.effectDuration,
		maxStacks = max,
		stacks = stacks,
		source = player,
		category = "own",
		value = 0,
	})
end

local function drop(player: Player)
	holders[player] = nil
	states[player] = nil
	pending[player] = nil
	spent[player] = nil
	local entity = EntityService.GetPlayerEntity(player)
	if entity then
		StatusEffectService.Remove(entity, "focus")
	end
	publishMax(player, nil)
end

local function checkHolders()
	for _, player in Players:GetPlayers() do
		local on = CombatService.Hook(player, "focus") > 0
		if on then
			holders[player] = true
			publishMax(player, maxOf(player))
		elseif holders[player] then
			drop(player)
		end
	end
end

local function sample(player: Player, dt: number, now: number)
	local root = rootOf(player)
	local entity = EntityService.GetPlayerEntity(player)
	if not root or not entity or not alive(player) then
		states[player] = nil
		return
	end
	local max = maxOf(player)
	local charges, expiresAt = StatusEffectService.Stacks(entity, "focus")
	local target = CombatService.GetTarget(player)
	local speed =
		HunterFocus.chargeSpeed(CombatService.Hook(player, "focusBoss"), StatusEffectService.IsBossLike(target))
	local x, z = root.Position.X, root.Position.Z
	local before = states[player]
	local state, gain = HunterFocus.step(before, x, z, dt, speed, charges, max)
	states[player] = state
	local standing = before ~= nil and HunterFocus.still(before, x, z)
	if gain > 0 then
		give(player, entity, math.min(max, charges + gain), max)
	elseif charges > 0 and standing and expiresAt - now < RULES.refreshBelow then
		give(player, entity, math.min(max, charges), max) -- standing keeps the charges
	end
end

-- The charged shot (CombatService shot modifier): one charge for the bonus and the pierce, spent only when the hit
-- lands (the 4th return: not on a dodge).
local function shotModifier(
	player: Player,
	target: any,
	params: any,
	options: any?
): (number, boolean?, number?, (() -> ())?)
	if not holders[player] or not HunterFocus.spends(options) then
		return 1
	end
	local clock = os.clock()
	local last = spent[player]
	if HunterFocus.sameCast(last, options, clock) then
		return (HunterFocus.shot(crossbow(player))) -- another target of the same area cast: its bonus, no charge
	end
	local entity = EntityService.GetPlayerEntity(player)
	if not entity or StatusEffectService.Stacks(entity, "focus") <= 0 then
		return 1
	end
	local mul, pierce = HunterFocus.shot(crossbow(player))
	local copy: any = nil
	if options and options.basic then
		copy = table.clone(params)
		copy.forceCrit = nil
	end
	local function landed()
		StatusEffectService.UseStack(entity, "focus")
		if options and options.skill then
			spent[player] = { skill = options.skill, at = clock }
		else
			spent[player] = nil
		end
		if copy then
			pending[player] = { target = target, params = copy, pierce = pierce, at = clock }
		end
	end
	return mul, nil, pierce, landed
end

-- One more charge (Trophy rules: Game Trail), within the character's limit; nothing without the `focus` hook.
function HunterFocusService.GrantCharge(player: Player)
	if not holders[player] then
		return
	end
	local entity = EntityService.GetPlayerEntity(player)
	if not entity then
		return
	end
	local max = maxOf(player)
	local charges = StatusEffectService.Stacks(entity, "focus")
	if charges < max then
		give(player, entity, charges + 1, max)
	end
end

-- A charged basic shot that hit a monster goes on to the nearest monster behind it (pierce % of the blow, no procs).
local function pierceBasic(player: Player, target: any)
	local shot = pending[player]
	pending[player] = nil
	if not shot or shot.target ~= target or os.clock() - shot.at > PENDING_FOR then
		return
	end
	local root = rootOf(player)
	local at = EntityService.Position(target)
	if not root or not at then
		return
	end
	local victims: { any } = {}
	local spots: { Traits.Spot } = {}
	for _, entity in EntityService.QueryMonsters(at, RULES.pierceReach + RULES.pierceWidth) do
		local p = EntityService.Position(entity)
		if entity ~= target and p and entity.monster and entity.monster:IsAlive() then
			table.insert(victims, entity)
			table.insert(spots, { x = p.X, z = p.Z })
		end
	end
	local me = root.Position
	local index = Traits.behind(
		{ x = me.X, z = me.Z },
		{ x = at.X, z = at.Z },
		1,
		spots,
		RULES.pierceWidth,
		RULES.pierceReach
	)
	if not index then
		return
	end
	local victim = victims[index]
	CombatService.QueueFx(at, { k = "trait", v = "runThrough", s = target.id, t = victim.id })
	CombatService.DealDamage(player, victim, shot.params, nil, {
		basic = true,
		noProc = true,
		consumeShot = false,
		multiplier = shot.pierce / 100,
		delivery = "ranged",
	})
end

-- Quick Hand: Disengage fills Focus.
local function onCast(player: Player, skillId: string)
	if skillId ~= DISENGAGE or not holders[player] or CombatService.Hook(player, "focusOnDisengage") <= 0 then
		return
	end
	local entity = EntityService.GetPlayerEntity(player)
	if entity then
		local max = maxOf(player)
		give(player, entity, max, max)
	end
end

function HunterFocusService.Init(registry)
	CombatService = registry.Get("CombatService")
	StatusEffectService = registry.Get("StatusEffectService")
	EntityService = registry.Get("EntityService")
	SkillService = registry.Get("SkillService")
	PlayerStateService = registry.Get("PlayerStateService")
	ResourceService = registry.Get("ResourceService")
	CombatService.RegisterShotModifier(shotModifier)
end

function HunterFocusService.Start()
	CombatService.BasicHit:Connect(pierceBasic)
	SkillService.Casted:Connect(onCast)
	Players.PlayerRemoving:Connect(function(player: Player)
		holders[player] = nil
		states[player] = nil
		pending[player] = nil
		spent[player] = nil
	end)
	local sinceCheck = HOLDER_CHECK
	local sinceTick = 0
	RunService.Heartbeat:Connect(function(dt: number)
		sinceCheck += dt
		if sinceCheck >= HOLDER_CHECK then
			sinceCheck = 0
			checkHolders()
		end
		if next(holders) == nil then
			return
		end
		sinceTick += dt
		if sinceTick < RULES.tick then
			return
		end
		local step = math.min(sinceTick, MAX_DT)
		sinceTick = 0
		local now = Workspace:GetServerTimeNow()
		for player in holders do
			sample(player, step, now)
		end
	end)
end

return HunterFocusService
