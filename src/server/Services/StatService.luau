--!strict
-- Derived statistics of the active character (Logic/StatCalc). Keeps the result in memory, replicates it
-- as state branch `derived`, applies WalkSpeed, and handles stat point allocation.
-- `stats` and `statPoints` are the active build set; the other one sits in `buildOther` (S58).
--
-- Later systems plug in without touching this file:
--   StatService.RegisterModifierSource("gear", function(player, character) return { key = "source.gear",
--       flat = {...}, pct = {...} } end)     -- S04 items, S05 passives, S07 blessings, S12 guild
--   StatService.SetWeaponProvider(function(player, character) return { dmg, mdmg, speed, ranged } end)
-- and call StatService.Invalidate(player) whenever their contribution changes.
-- S63: StatusEffectService registers the walk speed factor (slows, roots, stuns) through SetSpeedFactor and calls
-- RefreshWalkSpeed when it changes (this service cannot require it: the dependency goes the other way).
-- S96: MountService registers the mount provider through SetMountProvider (the level of the mount ridden now, nil on
-- foot); the walk speed rule for both is Logic/Mounts.walkSpeed (riding: mount multiplier x gear moveSpeed only).
-- S72: InvalidateThrottled(player, interval) recomputes no sooner than `interval` s after the last recompute, for
-- fast-changing sources (Fury, ROZWOJ 10.4).
-- Audyt postac-okno (2026-12-15): `derived.power` is the character power (Logic/CharacterPower, P5) with the hooks of
-- SetHooksProvider (EquipmentService: legendary effects, as /balance counts them); AutoAllocate spends the free stat
-- points by the direction's plan on a level-up while the character's `autoStats` says so (P4, SetAutoStats).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.Shared

local CharacterPower = require(Shared.Logic.CharacterPower)
local Classes = require(Shared.Data.Classes)
local Log = require(Shared.Util.Log)
local Mounts = require(Shared.Logic.Mounts)
local Net = require(Shared.Net)
local Paths = require(Shared.Logic.Paths)
local QuestEvents = require(script.Parent.Parent.QuestEvents)
local Signal = require(ReplicatedStorage.Packages.Signal)
local StatCalc = require(Shared.Logic.StatCalc)
local StatPlan = require(Shared.Logic.StatPlan)
local Stats = require(Shared.Data.Stats)
local Types = require(Shared.Types)

local log = Log.new("StatService")

type Provider = (player: Player, character: Types.CharacterData) -> StatCalc.Source?
type WeaponProvider = (player: Player, character: Types.CharacterData) -> StatCalc.Weapon?
type HooksProvider = (player: Player) -> { [string]: number }

local StatService = {
	Name = "StatService",
	Deps = { "PlayerStateService", "CharacterService" },
	-- (player, result: StatCalc.Result) after every recompute.
	Changed = Signal.new(),
}

local PlayerStateService: any
local CharacterService: any

local providers: { [string]: Provider } = {}
local weaponProvider: WeaponProvider? = nil
local hooksProvider: HooksProvider? = nil
local results: { [Player]: StatCalc.Result } = {}
local dirty: { [Player]: boolean } = {}
-- S72: last recompute (os.clock) and the time a throttled invalidation waits for.
local lastRecompute: { [Player]: number } = {}
local deferred: { [Player]: number } = {}

function StatService.RegisterModifierSource(name: string, provider: Provider)
	assert(providers[name] == nil, `StatService: modifier source '{name}' registered twice`)
	providers[name] = provider
end

-- The legendary effects of the gear (EquipmentService.GetHooks) for the character power.
function StatService.SetHooksProvider(provider: HooksProvider)
	hooksProvider = provider
end

function StatService.SetWeaponProvider(provider: WeaponProvider)
	weaponProvider = provider
end

function StatService.Get(player: Player): StatCalc.Result?
	return results[player]
end

function StatService.GetValue(player: Player, id: string): number
	local result = results[player]
	return if result then result.values[id] or 0 else 0
end

-- Players holding the sprint key (S18): walk speed x Config.SprintMultiplier.
local sprinting: { [Player]: boolean? } = {}
-- Admin /speed (S23): a fixed walk speed that wins over stats and sprint.
local speedOverride: { [Player]: number? } = {}
-- Owner 2026-12-14: fighters stand still in the arena's countdown (Arena/Match); wins over everything.
local held: { [Player]: boolean? } = {}

local speedFactor: ((player: Player) -> number)? = nil
-- alchemia: kociol (2026-12-15): a walk multiplier on foot (Lightfoot Tonic, ExperimentService), 1 = none
local walkBonus: ((player: Player) -> number)? = nil
-- S96: level of the mount ridden now (MountService), nil on foot; 2026-12-15: and its id (the tier).
local mountProvider: ((player: Player) -> (number?, string?))? = nil

local function applyWalkSpeed(player: Player)
	local result = results[player]
	local model = player.Character
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	local override = speedOverride[player]
	local speed: number? = nil
	if humanoid and held[player] then
		speed = 0
	elseif humanoid and override then
		speed = override
	elseif result and humanoid then
		-- S96: one rule on foot and riding (riding: no buffs, passives or sprint; slows still count)
		local lvl, mountId = nil, nil
		if mountProvider then
			lvl, mountId = mountProvider(player)
		end
		speed = Mounts.walkSpeed({
			riding = lvl ~= nil,
			mount = mountId,
			lvl = lvl,
			walk = result.walkSpeed,
			gearMove = Mounts.gearMove(result.breakdown.moveSpeed),
			sprint = sprinting[player] == true and humanoid.Health > 0,
			factor = if speedFactor then speedFactor(player) else 1,
		})
		if lvl == nil and walkBonus then
			speed = (speed :: number) * walkBonus(player)
		end
	end
	if humanoid and speed then
		humanoid.WalkSpeed = speed
		-- The client restores this after its own movement lock (VfxController): a server write equal to the locked
		-- value (0 under a stun) does not replicate as a change, so comparing WalkSpeed cannot tell it apart.
		humanoid:SetAttribute("ServerWalkSpeed", speed)
	end
end

-- S63: walk speed factor of status effects (StatusEffectService.SlowFactor of the player).
function StatService.SetSpeedFactor(fn: (player: Player) -> number)
	speedFactor = fn
end

-- alchemia: kociol (2026-12-15): the on-foot walk multiplier (ExperimentService; call RefreshWalkSpeed when it changes).
function StatService.SetWalkBonus(fn: (player: Player) -> number)
	walkBonus = fn
end

-- S96: level and id of the mount the player rides (nil on foot), registered by MountService.
function StatService.SetMountProvider(fn: (player: Player) -> (number?, string?))
	mountProvider = fn
end

-- S63: re-applies WalkSpeed (a slow started or ended).
function StatService.RefreshWalkSpeed(player: Player)
	applyWalkSpeed(player)
end

-- Keeps the player on the spot (walk speed 0, no movement skills: SkillService) until it is let go.
function StatService.SetHeld(player: Player, on: boolean)
	if (held[player] == true) == on then
		return
	end
	held[player] = if on then true else nil
	applyWalkSpeed(player)
end

function StatService.IsHeld(player: Player): boolean
	return held[player] == true
end

-- Fixed walk speed for an admin (nil = back to normal).
function StatService.SetSpeedOverride(player: Player, speed: number?)
	speedOverride[player] = speed
	applyWalkSpeed(player)
end

function StatService.SetSprint(player: Player, on: boolean)
	if (sprinting[player] == true) == on then
		return
	end
	sprinting[player] = if on then true else nil
	applyWalkSpeed(player)
end

function StatService.IsSprinting(player: Player): boolean
	return sprinting[player] == true
end

local function collectSources(player: Player, character: Types.CharacterData): { StatCalc.Source }
	local names = {}
	for name in providers do
		table.insert(names, name)
	end
	table.sort(names)
	local list = {}
	for _, name in names do
		local ok, source = pcall(providers[name], player, character)
		if not ok then
			log:error("modifier source '%s' failed: %s", name, tostring(source))
		elseif source then
			source.key = source.key or `source.{name}`
			table.insert(list, source)
		end
	end
	return list
end

-- Recomputes immediately. Returns the result (nil when no character is active).
function StatService.Recompute(player: Player): StatCalc.Result?
	dirty[player] = nil
	deferred[player] = nil
	lastRecompute[player] = os.clock()
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		results[player] = nil
		return nil
	end
	local sources = collectSources(player, character)
	local weapon: StatCalc.Weapon? = nil
	if weaponProvider then
		local ok, value = pcall(weaponProvider, player, character)
		weapon = if ok then value else nil
	end
	if not weapon then
		-- Bare hands, but ranged classes still scale their basic attack with DEX.
		local class = Classes.get(character.class)
		local unarmed = Stats.Formula.unarmed
		weapon = {
			dmg = unarmed.dmg,
			mdmg = unarmed.mdmg,
			speed = unarmed.speed,
			ranged = if class then class.basicAttack.ranged else false,
		}
	end
	local result = StatCalc.compute({
		level = character.level,
		stats = character.stats,
		sources = sources,
		weapon = weapon,
	})
	results[player] = result
	local hooks: { [string]: number } = {}
	if hooksProvider then
		local ok, value = pcall(hooksProvider, player)
		hooks = if ok and type(value) == "table" then value else {}
	end
	local class = Classes.get(character.class)
	local magic = class ~= nil and class.basicAttack.kind == "magic"
	PlayerStateService.Set(player, { "derived" }, {
		primary = result.primary,
		values = result.values,
		breakdown = result.breakdown,
		mods = StatCalc.merge(sources, "source.total"),
		weapon = weapon,
		power = CharacterPower.of(character.level, result.values, hooks, magic),
	})
	applyWalkSpeed(player)
	StatService.Changed:Fire(player, result)
	return result
end

-- Schedules a recompute on the next frame (coalesces bursts, e.g. equipping several items).
function StatService.Invalidate(player: Player)
	dirty[player] = true
end

-- S72: recompute no sooner than `interval` seconds after the last recompute (fast-changing sources such as Fury,
-- ROZWOJ 10.4). Calls inside the interval collapse into one recompute at its end.
function StatService.InvalidateThrottled(player: Player, interval: number)
	local last = lastRecompute[player]
	if last == nil or os.clock() - last >= interval then
		dirty[player] = true
		return
	end
	deferred[player] = math.min(deferred[player] or math.huge, last + interval)
end

-- AllocateStats({ str = 2, vit = 3 }, buildSlot?): spends unallocated points. Validated against statPoints.
-- buildSlot is the set the client reserved the points in: a set switch that landed first rejects it (S58 F3).
local function allocate(player: Player, request: { [any]: any }, slot: number?): (boolean, string?)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return false, "error.wrongPhase"
	end
	if slot ~= nil and slot ~= (if character.buildSlot == 2 then 2 else 1) then
		return false, "buildset.error.changed"
	end
	local total = 0
	local adds: { [string]: number } = {}
	for key, value in request do
		if type(key) ~= "string" or not table.find(Stats.primary, key) then
			return false, "error.badRequest"
		end
		if type(value) ~= "number" or value ~= math.floor(value) or value < 0 or value > 10000 then
			return false, "error.badRequest"
		end
		adds[key] = value
		total += value
	end
	if total <= 0 then
		return false, "error.badRequest"
	end
	if total > character.statPoints then
		return false, "error.notEnoughPoints"
	end
	-- Single step, no yields: check and write together (ARCHITECTURE §10).
	for id, value in adds do
		PlayerStateService.Update(player, { "character", "stats", id }, function(current: number)
			return current + value
		end)
	end
	PlayerStateService.Set(player, { "character", "statPoints" }, character.statPoints - total)
	StatService.Recompute(player)
	QuestEvents.fire(player, "stats", nil)
	return true, nil
end

-- P4 (audyt postac-okno): after a level-up, the free points of the active set by the plan of the leading direction (or
-- the class; Logic/Paths.statPlan, split by Logic/StatPlan.suggest like the window's "Rozdaj wg kierunku") while the
-- character's choice (or, without one, its level) says so (Logic/CharacterPower.autoStats). True when it spent any.
function StatService.AutoAllocate(player: Player): boolean
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character or character.statPoints <= 0 then
		return false
	end
	if not CharacterPower.autoStats(character.autoStats, character.level) then
		return false
	end
	local class = Classes.get(character.class)
	if not class then
		return false
	end
	local plan = Paths.statPlan(character)
	local adds = StatPlan.suggest(plan, class.startStats :: any, character.stats :: any, character.statPoints)
	if next(adds) == nil then
		return false
	end
	return (allocate(player, adds, nil))
end

local function setAutoStats(player: Player, on: boolean)
	if type(on) ~= "boolean" or not PlayerStateService.GetCharacter(player) then
		return
	end
	PlayerStateService.Set(player, { "character", "autoStats" }, on)
end

function StatService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
end

function StatService.Start()
	Net.Handle("AllocateStats", allocate)
	Net.On("SetAutoStats", setAutoStats)

	CharacterService.CharacterEntered:Connect(function(player: Player)
		StatService.Recompute(player)
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		results[player] = nil
		dirty[player] = nil
		deferred[player] = nil
		lastRecompute[player] = nil
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "derived" }, nil)
		end
	end)
	CharacterService.ModelSpawned:Connect(function(player: Player)
		sprinting[player] = nil
		applyWalkSpeed(player)
	end)
	-- owner 2026-12-25: left Shift is the sprint key, and Roblox's Shift Lock (on by default, only a server script may
	-- turn it off) would take the key and lock the camera
	local function noShiftLock(player: Player)
		player.DevEnableMouseLock = false
	end
	Players.PlayerAdded:Connect(noShiftLock)
	for _, player in Players:GetPlayers() do
		noShiftLock(player)
	end
	Net.On("SetSprint", function(player: Player, on: boolean)
		StatService.SetSprint(player, on)
	end)

	RunService.Heartbeat:Connect(function()
		local clock = os.clock()
		for player, at in deferred do
			if at <= clock then
				deferred[player] = nil
				dirty[player] = true
			end
		end
		for player in dirty do
			StatService.Recompute(player)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		speedOverride[player] = nil
		task.defer(function()
			results[player] = nil
			dirty[player] = nil
			deferred[player] = nil
			lastRecompute[player] = nil
			sprinting[player] = nil
		end)
	end)
end

return StatService
