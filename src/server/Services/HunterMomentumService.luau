--!strict
-- Hunter A (P2, the Falconer's Skirmisher; lowca/A/PROJEKT.md §3): Momentum on the server. Rules only in
-- Logic/HunterMomentum, numbers in Data/HunterRules/Momentum. Everything is off while the player's "momentum" hook is 0
-- (no state, no samples, no effect), so a character without the nodes plays as before.
--   * Every Momentum.sample seconds the flat position of each player with the hook is sampled (never while riding,
--     dead or without a character); the stacks live here and are mirrored into the own effect "momentum" (stacks in
--     the "Effects" attribute: Hud/HunterMeter, EffectIcons).
--   * Shot modifier (CombatService.RegisterShotModifier): full Momentum on a basic attack or a skill hit spends every
--     stack (only Momentum's own: Focus spends its own in its own modifier) for x (1 + momentum %), a slow of
--     Momentum.slow % (enemySlow) and, with Binding Shot (momentumRoot), a root of that many seconds.
--   * CombatService.Dodged: Light Foot (momentumOnDodge) gives dodgeStacks stacks and +dodgeMove % move speed;
--     Elusive (momentumElusive) fills Momentum. SkillService.Casted "disengage": Elusive fills it too.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Shared = ReplicatedStorage.Shared
local HunterMomentum = require(Shared.Logic.HunterMomentum)
local HunterRules = require(Shared.Data.HunterRules)
local Log = require(Shared.Util.Log)

local log = Log.new("HunterMomentumService")

local RULES = HunterRules.Momentum
local EFFECT = "momentum"
local SKILL_KEY = "hunterMomentum" -- skillId of the own effect and of the shot's slow / root
local LIGHT_FOOT_KEY = "hunterLightFoot"
local DISENGAGE = "disengage"

local HunterMomentumService = {
	Name = "HunterMomentumService",
	Deps = {
		"CombatService",
		"StatusEffectService",
		"EntityService",
		"MountService",
		"ResourceService",
		"SkillService",
	},
}

local CombatService: any
local StatusEffectService: any
local EntityService: any
local MountService: any
local ResourceService: any
local SkillService: any

-- player -> Momentum state (only players with the hook)
local states: { [Player]: HunterMomentum.State } = {}
-- player -> stacks last written to the effect
local shown: { [Player]: number } = {}

local function hook(player: Player, id: string): number
	return CombatService.Hook(player, id)
end

local function now(): number
	return Workspace:GetServerTimeNow()
end

-- The effect mirrors the state: a gain stacks up (EffectStack keeps the larger count), a fall rewrites the entry.
local function sync(player: Player, stacks: number, refresh: boolean)
	local entity = EntityService.GetPlayerEntity(player)
	if not entity then
		return
	end
	local before = shown[player] or 0
	if stacks == before and not (refresh and stacks > 0) then
		return
	end
	if stacks < before then
		StatusEffectService.Remove(entity, EFFECT, SKILL_KEY)
	end
	if stacks > 0 then
		StatusEffectService.Apply(entity, EFFECT, {
			duration = RULES.effectDuration,
			value = 1,
			stacks = stacks,
			maxStacks = RULES.maxStacks,
			source = player,
			skillId = SKILL_KEY,
		})
	end
	shown[player] = stacks
end

local function forget(player: Player)
	if states[player] and (shown[player] or 0) > 0 then
		sync(player, 0, false)
	end
	states[player] = nil
	shown[player] = nil
end

local function flatPosition(player: Player): (number?, number?)
	local entity = EntityService.GetPlayerEntity(player)
	local position = entity and EntityService.Position(entity)
	if not position then
		return nil, nil
	end
	return position.X, position.Z
end

local HOLDER_CHECK = 1 -- seconds between the checks of who has the momentum hook

local function sample(player: Player, t: number)
	if hook(player, "momentum") <= 0 or ResourceService.IsDead(player) then
		forget(player)
		return
	end
	local x, z = flatPosition(player)
	if not x or not z then
		forget(player)
		return
	end
	local state = states[player]
	if not state then
		states[player] = HunterMomentum.new(x, z, t)
		return
	end
	local before = state.moved
	local stacks = HunterMomentum.step(state, x, z, t, MountService.IsRiding(player))
	-- a counted sample keeps the effect alive while the player keeps moving at full Momentum
	sync(player, stacks, state.moved ~= before)
end

-- Gains from outside the samples (Light Foot, Elusive); only with the momentum hook.
local function gain(player: Player, fill: boolean, count: number)
	if hook(player, "momentum") <= 0 then
		return
	end
	local x, z = flatPosition(player)
	if not x or not z then
		return
	end
	local t = now()
	local state = states[player]
	if not state then
		state = HunterMomentum.new(x, z, t)
		states[player] = state
	end
	local stacks = if fill then HunterMomentum.fill(state, t) else HunterMomentum.add(state, count, t)
	sync(player, stacks, true)
end

local function onDodged(player: Player)
	if hook(player, "momentum") <= 0 then
		return
	end
	if hook(player, "momentumElusive") > 0 then
		gain(player, true, 0)
	elseif hook(player, "momentumOnDodge") > 0 then
		gain(player, false, RULES.dodgeStacks)
	end
	if hook(player, "momentumOnDodge") > 0 then
		local entity = EntityService.GetPlayerEntity(player)
		if entity then
			-- moveSpeed has base 0: points, not pct (S53)
			StatusEffectService.Apply(entity, "statBuff", {
				duration = RULES.dodgeMoveDuration,
				stats = { moveSpeed = RULES.dodgeMove },
				source = player,
				skillId = LIGHT_FOOT_KEY,
			})
		end
	end
end

-- Momentum's slow and root on the target of a landed full shot.
local function snare(player: Player, target: any)
	if target then
		StatusEffectService.Apply(target, "slow", {
			duration = RULES.slowDuration,
			value = RULES.slow,
			source = player,
			skillId = SKILL_KEY,
			category = "enemySlow",
		})
		local root = HunterMomentum.rootFor(hook(player, "momentumRoot"), StatusEffectService.IsBossLike(target))
		if root > 0 then
			-- a player target gets it x Config.PvpCcMultiplier in StatusEffectService (Momentum.rootDurationPvp)
			StatusEffectService.Apply(target, "root", { duration = root, source = player, skillId = SKILL_KEY })
		end
	end
end

-- The shot modifier: full Momentum spends itself on this hit.
local function shotModifier(
	player: Player,
	target: any,
	_params: any,
	options: any?
): (number, boolean?, number?, (() -> ())?)
	local bonus = hook(player, "momentum")
	if bonus <= 0 or not HunterMomentum.shotCounts(options) then
		return 1
	end
	local state = states[player]
	if not HunterMomentum.isFull(state) then
		return 1
	end
	-- Przegląd Łowcy A K1 / W2: Momentum spends itself, slows and roots only when the hit lands
	local function landed()
		if HunterMomentum.spend(states[player]) then
			sync(player, 0, false)
			snare(player, target)
		end
	end
	return HunterMomentum.shotMul(bonus), nil, nil, landed
end

function HunterMomentumService.Init(registry)
	CombatService = registry.Get("CombatService")
	StatusEffectService = registry.Get("StatusEffectService")
	EntityService = registry.Get("EntityService")
	MountService = registry.Get("MountService")
	ResourceService = registry.Get("ResourceService")
	SkillService = registry.Get("SkillService")
	CombatService.RegisterShotModifier(shotModifier)
end

function HunterMomentumService.Start()
	CombatService.Dodged:Connect(onDodged)
	SkillService.Casted:Connect(function(player: Player, skillId: string)
		if skillId == DISENGAGE and hook(player, "momentumElusive") > 0 then
			gain(player, true, 0)
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		states[player] = nil
		shown[player] = nil
	end)
	-- Przegląd Łowcy A D1: who has the hook is checked once a second; only they are sampled (no closure a tick)
	local holders: { [Player]: boolean } = {}
	local last = os.clock()
	local checked = -math.huge
	RunService.Heartbeat:Connect(function()
		local clock = os.clock()
		if clock - checked >= HOLDER_CHECK then
			checked = clock
			for _, player in Players:GetPlayers() do
				if hook(player, "momentum") > 0 then
					holders[player] = true
				elseif holders[player] then
					holders[player] = nil
					pcall(forget, player)
				end
			end
			for player in holders do
				if player.Parent == nil then
					holders[player] = nil
				end
			end
		end
		if clock - last < RULES.sample or next(holders) == nil then
			return
		end
		last = clock
		local t = now()
		for player in holders do
			local ok, err = pcall(sample :: any, player, t)
			if not ok then
				log:error("momentum failed for %s: %s", player.Name, tostring(err))
			end
		end
	end)
end

return HunterMomentumService
