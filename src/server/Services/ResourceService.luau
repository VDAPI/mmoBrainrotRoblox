--!strict
-- HP / Mana / Energy of active characters (ARCHITECTURE §7, DESIGN §4.4). The server owns the values;
-- Humanoid.Health only mirrors the HP percentage (MaxHealth = 100) and Roblox's own regeneration is
-- disabled by the empty StarterCharacterScripts/Health script.
--
-- API: Damage, Heal, SpendMana, SpendEnergy, Restore, MarkCombat, InCombat, CombatStart (G2), IsDead, Revive, SetGod.
-- Damage(player, amount, source?, attacker?) runs the damage filters in FilterPriority order (S61, ROZWOJ 7.6).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Config = require(Shared.Config)
local Formula = require(Shared.Data.Stats).Formula
local Log = require(Shared.Util.Log)
local Signal = require(ReplicatedStorage.Packages.Signal)
local Types = require(Shared.Types)
local UseGuards = require(script.Parent.Parent.UseGuards)

local log = Log.new("ResourceService")

local ResourceService = {
	Name = "ResourceService",
	Deps = { "PlayerStateService", "CharacterService", "StatService" },
	-- (player, source: string) when HP reaches 0 (or the Roblox humanoid died, e.g. falling into the void).
	Died = Signal.new(),
	-- (player, amount, source, attacker?) after damage was applied (S134f: the attacker passed to Damage, e.g. a monster).
	Damaged = Signal.new(),
	-- (target: Player, amount: number, source: Player?, kind: "heal" | "shield") after HP was restored or a shield
	-- soaked damage (S60: the fight summary of a boss).
	Healed = Signal.new(),
}

local PlayerStateService: any
local CharacterService: any
local StatService: any

type Pool = {
	hp: number,
	mana: number,
	energy: number,
	lastCombat: number,
	combatStart: number, -- Cleric A G2: os.clock() when the running fight began (0 = none yet)
	dead: boolean,
	god: boolean,
	-- Last replicated whole numbers.
	sent: { hp: number, mana: number, energy: number },
}

local pools: { [Player]: Pool } = {}

-- Filters applied to incoming damage (S61). `attacker` is the Monster object for "monster" (also red zones and boss
-- hazards), the attacking Player for "pvp", and for "intercept" the monster that hit the ally; nil for damage over time
-- (source = the effect kind), "admin" and "world".
export type DamageFilter = (player: Player, amount: number, source: string, attacker: any?) -> number
type FilterEntry = { filter: DamageFilter, priority: number }
local damageFilters: { FilterEntry } = {}

-- Code order, not balance. ROZWOJ 7.6: intercept, then the target's reductions and shields, then Guardian Angel; the
-- duel knockout sees the final amount; S126: the ranked match knockout (ArenaService) at the same step. S140: Phoenix
-- Heart (the player's own passive, SkillService) just before Guardian Angel, so the angel stays for the next blow.
-- Warrior tree A: the Warrior's shared last stand (lastStandShared) right after Phoenix Heart.
ResourceService.FilterPriority = table.freeze({
	intercept = 10,
	mitigation = 20,
	phoenixHeart = 85,
	-- Warrior tree A (WarriorService): the shared "leave 1 HP" of the Warrior's nodes, after Phoenix Heart
	lastStand = 87,
	-- Strażnik (WarriorService): Last Sacrifice moves a ward's lethal blow onto the Warrior, then Standard Never Falls
	-- leaves an ally 1 HP; both after the ally's own saves, before Guardian Angel
	guardianSave = 88,
	guardianAngel = 90,
	duel = 100,
	arena = 100,
})

-- Cleric A G1 (Calm Breath): a factor on every player's mana regeneration (SkillService sets it; default 1).
local manaRegenFactor: (player: Player) -> number = function(_player: Player): number
	return 1
end

function ResourceService.SetManaRegenFactor(factor: (player: Player) -> number)
	manaRegenFactor = factor
end

-- Adds a filter that may reduce incoming damage. Lower priority runs first; equal priorities keep registration order.
function ResourceService.SetDamageFilter(filter: DamageFilter, priority: number)
	local at = #damageFilters + 1
	for i, entry in damageFilters do
		if entry.priority > priority then
			at = i
			break
		end
	end
	table.insert(damageFilters, at, { filter = filter, priority = priority })
end

-- walka-E: the player's "InCombat" attribute (the HUD's swords / moon by the portrait), written only when it flips.
local function markCombatFlag(player: Player, inCombat: boolean)
	if player:GetAttribute("InCombat") ~= inCombat then
		player:SetAttribute("InCombat", inCombat)
	end
end

local function maxOf(player: Player, id: string): number
	return math.max(1, StatService.GetValue(player, id))
end

local function mirrorHumanoid(player: Player, pool: Pool)
	local model = player.Character
	local humanoid = model and model:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 then
		return
	end
	humanoid.MaxHealth = 100
	if pool.dead then
		return
	end
	-- Keep a sliver above 0 so the humanoid only dies when the server says so.
	humanoid.Health = math.max(0.1, pool.hp / maxOf(player, "maxHp") * 100)
end

-- Writes changed whole-number values into the character data (and therefore to the client).
local function publish(player: Player, pool: Pool, force: boolean?)
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not character then
		return
	end
	for _, id in { "hp", "mana", "energy" } do
		local rounded = math.floor((pool :: any)[id] + 0.5)
		if force or rounded ~= (pool.sent :: any)[id] then
			(pool.sent :: any)[id] = rounded
			PlayerStateService.Set(player, { "character", id }, rounded)
		end
	end
	mirrorHumanoid(player, pool)
end

local function clampToMax(player: Player, pool: Pool)
	pool.hp = math.clamp(pool.hp, 0, maxOf(player, "maxHp"))
	pool.mana = math.clamp(pool.mana, 0, maxOf(player, "maxMana"))
	pool.energy = math.clamp(pool.energy, 0, maxOf(player, "maxEnergy"))
end

function ResourceService.Get(player: Player): (number, number, number)
	local pool = pools[player]
	if not pool then
		return 0, 0, 0
	end
	return pool.hp, pool.mana, pool.energy
end

function ResourceService.IsDead(player: Player): boolean
	local pool = pools[player]
	return pool ~= nil and pool.dead
end

-- Cleric A G2 (Logic/HealerCrown): the first mark after Config.CombatTimeout starts a new fight.
local function markCombat(pool: Pool)
	local t = os.clock()
	if t - pool.lastCombat >= Config.CombatTimeout then
		pool.combatStart = t
	end
	pool.lastCombat = t
end

function ResourceService.MarkCombat(player: Player)
	local pool = pools[player]
	if pool then
		markCombat(pool)
		markCombatFlag(player, true)
	end
end

-- Cleric A G2: the running fight's key (its start, os.clock()) and its age in seconds; nil, nil out of a fight.
function ResourceService.CombatStart(player: Player): (number?, number?)
	local pool = pools[player]
	if not pool or os.clock() - pool.lastCombat >= Config.CombatTimeout then
		return nil, nil
	end
	return pool.combatStart, os.clock() - pool.combatStart
end

function ResourceService.InCombat(player: Player): boolean
	local pool = pools[player]
	return pool ~= nil and os.clock() - pool.lastCombat < Config.CombatTimeout
end

function ResourceService.SetGod(player: Player, enabled: boolean)
	local pool = pools[player]
	if pool then
		pool.god = enabled
	end
end

function ResourceService.IsGod(player: Player): boolean
	local pool = pools[player]
	return pool ~= nil and pool.god
end

-- walka-C: shield points soaked during the last Damage call per player (the "(🛡120)" of a blow that went through).
local soakedLast: { [Player]: number } = setmetatable({}, { __mode = "k" }) :: any

-- Applies damage. Returns the HP actually removed and the damage left after the filters (shields, mana
-- shield, protection), before clamping to the remaining HP: the number to show over the head (S22).
function ResourceService.Damage(player: Player, amount: number, source: string?, attacker: any?): (number, number)
	local pool = pools[player]
	if not pool or pool.dead or amount <= 0 or amount ~= amount then
		return 0, 0
	end
	markCombat(pool)
	markCombatFlag(player, true)
	soakedLast[player] = nil -- walka-C
	if pool.god then
		return 0, 0
	end
	for _, entry in damageFilters do
		amount = entry.filter(player, amount, source or "unknown", attacker)
		if amount <= 0 then
			return 0, 0
		end
	end
	local dealt = math.min(pool.hp, amount)
	pool.hp -= dealt
	local died = pool.hp <= 0
	if died then
		pool.hp = 0
		pool.dead = true
	end
	publish(player, pool)
	ResourceService.Damaged:Fire(player, dealt, source or "unknown", attacker) -- S134f: + the attacker (fight meter)
	if died then
		ResourceService.Died:Fire(player, source or "unknown")
	end
	return dealt, amount
end

-- S157: (healer, ally) -> true when the healer may not support that ally (CombatService.SupportLocked).
local supportGuard: ((healer: Player, ally: Player) -> boolean)? = nil

function ResourceService.SetSupportGuard(guard: ((healer: Player, ally: Player) -> boolean)?)
	supportGuard = guard
end

-- Returns the HP actually restored.
-- `source` (S60): the player who heals (skills and their effects); nil for potions, regeneration, kill heal and
-- life steal. S157: nothing from a healer level-locked out of the ally's fight (heals over time too).
function ResourceService.Heal(player: Player, amount: number, source: Player?): number
	local pool = pools[player]
	if not pool or pool.dead or amount <= 0 or amount ~= amount then
		return 0
	end
	local guard = supportGuard
	if source and source ~= player and guard and guard(source, player) then
		return 0
	end
	local before = pool.hp
	pool.hp = math.min(maxOf(player, "maxHp"), pool.hp + amount)
	publish(player, pool)
	local restored = pool.hp - before
	if restored > 0 then
		ResourceService.Healed:Fire(player, restored, source, "heal")
	end
	return restored
end

-- A shield of `source` soaked `amount` damage on `target` (S60; StatusEffectService's damage filter).
-- walka-C: what absorb shields soaked of the last Damage call on `player` (0 when nothing).
function ResourceService.LastSoaked(player: Player): number
	return soakedLast[player] or 0
end

function ResourceService.ShieldAbsorbed(target: Player, amount: number, source: Player?)
	if amount > 0 then
		soakedLast[target] = (soakedLast[target] or 0) + amount
		ResourceService.Healed:Fire(target, amount, source, "shield")
	end
end

local function spend(player: Player, id: "mana" | "energy", amount: number): boolean
	local pool = pools[player]
	if not pool or pool.dead or amount < 0 then
		return false
	end
	if pool.god then
		return true
	end
	if (pool :: any)[id] < amount then
		return false
	end
	(pool :: any)[id] -= amount
	publish(player, pool)
	return true
end

function ResourceService.SpendMana(player: Player, amount: number): boolean
	return spend(player, "mana", amount)
end

function ResourceService.SpendEnergy(player: Player, amount: number): boolean
	return spend(player, "energy", amount)
end

-- Restores one resource (potions). Returns the amount actually restored.
function ResourceService.Add(player: Player, resource: "hp" | "mana" | "energy", amount: number): number
	local pool = pools[player]
	if not pool or pool.dead or amount <= 0 or amount ~= amount then
		return 0
	end
	local maxId = if resource == "hp" then "maxHp" elseif resource == "mana" then "maxMana" else "maxEnergy"
	local before = (pool :: any)[resource]
	local after = math.min(maxOf(player, maxId), before + amount);
	(pool :: any)[resource] = after
	publish(player, pool)
	return after - before
end

-- walka-E: the maximum of a resource (potions restore a share of it, Logic/Potions.restore).
function ResourceService.Max(player: Player, resource: "hp" | "mana" | "energy"): number
	return maxOf(player, if resource == "hp" then "maxHp" elseif resource == "mana" then "maxMana" else "maxEnergy")
end

-- Missing amount of a resource (0 when full).
function ResourceService.Missing(player: Player, resource: "hp" | "mana" | "energy"): number
	local pool = pools[player]
	if not pool then
		return 0
	end
	local maxId = if resource == "hp" then "maxHp" elseif resource == "mana" then "maxMana" else "maxEnergy"
	return math.max(0, maxOf(player, maxId) - (pool :: any)[resource])
end

-- Fills HP, Mana and Energy (level up, respawn, /heal).
function ResourceService.Restore(player: Player)
	local pool = pools[player]
	if not pool then
		return
	end
	pool.hp = maxOf(player, "maxHp")
	pool.mana = maxOf(player, "maxMana")
	pool.energy = maxOf(player, "maxEnergy")
	publish(player, pool)
end

-- Sets HP directly (S22: 1 HP after a respawn, the Cleric's resurrection percentage). No damage filters, no
-- combat flag, no death: clamped to 1..max HP. Only for living characters.
function ResourceService.SetHp(player: Player, hp: number)
	local pool = pools[player]
	if not pool or pool.dead or hp ~= hp then
		return
	end
	pool.hp = math.clamp(hp, 1, maxOf(player, "maxHp"))
	publish(player, pool)
end

-- Clears the dead flag and restores everything (DeathService calls this before respawning the model).
function ResourceService.Revive(player: Player)
	local pool = pools[player]
	if not pool then
		return
	end
	pool.dead = false
	pool.lastCombat = 0
	ResourceService.Restore(player)
end

local function onEntered(player: Player, character: Types.CharacterData)
	-- Signal handler order is not guaranteed; make sure the maxima exist before clamping.
	if StatService.Get(player) == nil then
		StatService.Recompute(player)
	end
	local pool: Pool = {
		hp = character.hp,
		mana = character.mana,
		energy = character.energy,
		lastCombat = 0,
		combatStart = 0,
		dead = false,
		god = false,
		sent = { hp = -1, mana = -1, energy = -1 },
	}
	pools[player] = pool
	-- New characters (and ones that logged out dead) start full.
	if character.hp <= 0 then
		pool.hp = maxOf(player, "maxHp")
		pool.mana = maxOf(player, "maxMana")
		pool.energy = maxOf(player, "maxEnergy")
	end
	clampToMax(player, pool)
	publish(player, pool, true)
end

-- drzewka 2.0 (Arcanist's Last Drop): true = the player's mana does not regenerate in combat
local manaRegenBlock: ((player: Player) -> boolean)? = nil

function ResourceService.SetManaRegenBlock(block: ((player: Player) -> boolean)?)
	manaRegenBlock = block
end

local function regenerate(dt: number)
	for player, pool in pools do
		if pool.dead then
			continue
		end
		local result = StatService.Get(player)
		if not result then
			continue
		end
		local v = result.values
		local since = os.clock() - pool.lastCombat
		local inCombat = since < Config.CombatTimeout
		markCombatFlag(player, inCombat)
		-- walka-E (SPOJNE 12): out of combat HP and mana climb from the combat rates to the rest rates over
		-- Formula.regenRamp seconds (3 % a second each, ~30 s from empty to full)
		local rest = if inCombat then 0 else math.clamp((since - Config.CombatTimeout) / Formula.regenRamp, 0, 1)
		local combatHp = v.hpRegenCombat or 0
		local hpRate = combatHp + (v.hpRegen - combatHp) * rest
		local baseMana = v.manaRegen + math.max(0, (v.manaRegenRest or v.manaRegen) - v.manaRegen) * rest
		-- S158: the energy base regenerates slower in combat (Data/Stats energyRegenCombatMul)
		local energyRate = if inCombat then v.energyRegenCombat or v.energyRegen else v.energyRegen
		pool.hp = math.min(v.maxHp, pool.hp + hpRate * dt)
		-- G1 Calm Breath: the factor is asked only while mana is missing; drzewka 2.0 (Last Drop): no mana regen in combat
		local block = manaRegenBlock
		local manaRate = if inCombat
				and block
				and block(player)
			then 0
			elseif pool.mana < v.maxMana then baseMana * manaRegenFactor(player)
			else baseMana
		pool.mana = math.min(v.maxMana, pool.mana + manaRate * dt)
		pool.energy = math.min(v.maxEnergy, pool.energy + energyRate * dt)
		publish(player, pool)
	end
end

local function onModelSpawned(player: Player, model: Model)
	local humanoid = model:FindFirstChildOfClass("Humanoid")
	local pool = pools[player]
	if not humanoid or not pool then
		return
	end
	mirrorHumanoid(player, pool)
	humanoid.Died:Connect(function()
		-- Deaths the server did not cause (void, Roblox reset) still go through the death system.
		local current = pools[player]
		if current and not current.dead and player.Character == model then
			current.hp = 0
			current.dead = true
			-- 2026-12-27: where and how, for the log: the death screen calls every one of these a fall
			local root = model:FindFirstChild("HumanoidRootPart") :: BasePart?
			log:warn(
				"%s died without the server's doing at %s (falling %s studs/s, state %s, health %s)",
				player.Name,
				if root then tostring(root.Position) else "no root left",
				if root then string.format("%.0f", -root.AssemblyLinearVelocity.Y) else "?",
				humanoid:GetState().Name,
				string.format("%.0f", humanoid.Health)
			)
			publish(player, current)
			ResourceService.Died:Fire(player, "world")
		end
	end)
end

function ResourceService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	StatService = registry.Get("StatService")
end

-- Switching characters is not a way out of a fight.
local function switchGuard(player: Player): string?
	if ResourceService.IsDead(player) then
		return "death.error.switchDead"
	end
	if ResourceService.InCombat(player) then
		return "error.inCombat"
	end
	return nil
end

function ResourceService.Start()
	UseGuards.register("dead", ResourceService.IsDead, "ResourceService") -- S122 Logic/UseBlocks
	UseGuards.register("combat", ResourceService.InCombat, "ResourceService") -- S150 Logic/UseBlocks (friendJoin)
	CharacterService.SetSwitchGuard(switchGuard)
	CharacterService.CharacterEntered:Connect(onEntered)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		local pool = pools[player]
		if pool then
			publish(player, pool)
		end
		pools[player] = nil
	end)
	CharacterService.ModelSpawned:Connect(onModelSpawned)

	StatService.Changed:Connect(function(player: Player)
		local pool = pools[player]
		if pool then
			clampToMax(player, pool)
			publish(player, pool)
		end
	end)

	task.spawn(function()
		local last = os.clock()
		while true do
			task.wait(Config.ResourceTick)
			local now = os.clock()
			regenerate(now - last)
			last = now
		end
	end)

	Players.PlayerRemoving:Connect(function(player)
		task.defer(function()
			pools[player] = nil
		end)
	end)
end

return ResourceService
