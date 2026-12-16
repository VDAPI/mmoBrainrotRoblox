--!strict
-- Hunter A P6c (Data/HunterRules/Trapper, Logic/HunterVenom): the events of the Trapper's venom. The tips of A1 / A2
-- come from Skills/Context (CombatService.ToxicTip), Paralysis, Corrosive Venom, Contagion / Epidemic and Forest Cure
-- from CombatService's poison section; this service keeps the rest:
--   your snares (Skills/HunterSnares.onSpring): Venom Tips (a stack, a crossbow 2, on every caught enemy), Thrift
--     (energy per caught enemy) and Hunting Ground (the circle stays groundLife s and slows);
--   a shot modifier: Plague's drawback (direct hits less), Venom Burst (the S3 main hit spends your stacks for more)
--     and Toxic Cloud (the first hit of an A1 / A2 cast leaves a cloud that adds a stack every cloudTick s);
--   an incoming modifier: Toxicologist (less damage from an enemy carrying your poison);
--   StatusEffectService.Ticked: Reaper (a poison tick under reaperBelow % HP hits again, its own number);
--   CombatService.Poisoned: the bearers of your poison, for Basilisk Venom (on a boss your poisons do not run out)
--     and the keystone Plague (every plagueInterval s each bearer passes the tip poison to the next enemy).
-- Only characters with one of the hooks above 0 (checked every Trapper.holderCheck s) cost more than a table look-up;
-- the loops run while something lives (circles, clouds, bearers). Colours: venom green, never red.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.Shared
local HunterFocus = require(Shared.Logic.HunterFocus)
local HunterRules = require(Shared.Data.HunterRules)
local HunterSnares = require(script.Parent.Parent.Skills.HunterSnares)
local HunterVenom = require(Shared.Logic.HunterVenom)
local Items = require(Shared.Data.Items)
local SkillData = require(Shared.Data.Skills)
local Types = require(Shared.Types)

local HunterVenomService = {
	Name = "HunterVenomService",
	Deps = {
		"CombatService",
		"StatusEffectService",
		"EntityService",
		"PlayerStateService",
		"ResourceService",
		"StatService",
	},
}

local RULES = HunterVenom.RULES
local SNARE = HunterRules.Snare
local TIP_KEY = HunterVenom.TIP_KEY
local LOOP = 0.25 -- seconds between the loop's looks (a server interval, not a balance number)

local CombatService: any
local StatusEffectService: any
local EntityService: any
local PlayerStateService: any
local ResourceService: any
local StatService: any

-- The hooks the hot paths read, cached per player (nil = none of them above 0)
type Flags = {
	plague: number,
	basilisk: number,
	reaper: number,
	toxicologist: number,
	venomBurst: number,
	toxicCloud: number,
	huntingGround: number,
}
local FLAG_HOOKS = { "plague", "basilisk", "reaper", "toxicologist", "venomBurst", "toxicCloud", "huntingGround" }

type Circle = { at: Vector3, radius: number, expires: number }
type Cloud = { player: Player, at: Vector3, expires: number, nextTick: number }

local flags: { [Player]: Flags } = {}
local circles: { [Player]: { Circle } } = {}
local clouds: { Cloud } = {}
local bearers: { [Player]: { [any]: boolean } } = {}
local lastCast: { [Player]: HunterVenom.Cast } = {}

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function crossbow(player: Player): boolean
	local character: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local item = character and (character.equipment :: any).weapon
	local def = item and Items.get(item.id)
	return HunterFocus.isCrossbow(if def then def.type else nil)
end

local function attackOf(player: Player): number
	return StatService.GetValue(player, "physAtk") or 0
end

local function aliveMonster(entity: any): boolean
	return type(entity) == "table" and entity.kind == "monster" and entity.monster ~= nil and entity.monster:IsAlive()
end

local function fx(at: Vector3?, event: { [string]: any })
	CombatService.QueueFx(at, event)
end

local function drop(player: Player)
	flags[player] = nil
	circles[player] = nil
	bearers[player] = nil
	lastCast[player] = nil
end

local function checkFlags()
	for _, player in Players:GetPlayers() do
		local f: { [string]: number } = {}
		local any = false
		for _, id in FLAG_HOOKS do
			local v = CombatService.Hook(player, id)
			f[id] = v
			any = any or v > 0
		end
		if any then
			flags[player] = f :: any
		elseif flags[player] then
			drop(player)
		end
	end
end

-- Hunting Ground: a circle of yours that slows the enemies inside it until `expires` (os.clock)
local function addCircle(player: Player, at: Vector3, radius: number, life: number)
	local list = circles[player]
	if not list then
		list = {}
		circles[player] = list
	end
	table.insert(list, { at = at, radius = radius, expires = os.clock() + life })
	fx(at, { k = "venom", v = "ground", p = at, r = radius, d = life })
end

local function addCloud(player: Player, at: Vector3)
	local now = os.clock()
	table.insert(clouds, { player = player, at = at, expires = now + RULES.cloudLife, nextTick = now })
	fx(at, { k = "venom", v = "cloud", p = at, r = RULES.cloudRadius, d = RULES.cloudLife })
	local f = flags[player]
	if f and f.huntingGround > 0 then
		local list = circles[player]
		if not list then
			list = {}
			circles[player] = list
		end
		table.insert(list, { at = at, radius = RULES.cloudRadius, expires = now + RULES.cloudLife })
	end
end

-- Venom Burst: removes every running poison of `player` on `target` and returns the stacks it held.
local function takeAll(player: Player, target: any): number
	local ids: { any } = {}
	for _, effect in StatusEffectService.Active(target, "poison") do
		if effect.source == player and not table.find(ids, effect.skillId or false) then
			table.insert(ids, effect.skillId or false)
		end
	end
	local total = 0
	for _, id in ids do
		total += StatusEffectService.TakeStacks(target, "poison", player, if id == false then nil else id)
	end
	return total
end

-- The stacks takeAll would take now, without taking them (one entry per skill, like TakeStacks).
local function countAll(player: Player, target: any): number
	local seen: { any } = {}
	local total = 0
	for _, effect in StatusEffectService.Active(target, "poison") do
		local id = effect.skillId or false
		if effect.source == player and not table.find(seen, id) then
			table.insert(seen, id)
			total += effect.stacks or 1
		end
	end
	return total
end

local function shotModifier(
	player: Player,
	target: any,
	_params: any,
	options: any?
): (number, boolean?, number?, (() -> ())?)
	local f = flags[player]
	if not f then
		return 1
	end
	local mul = HunterVenom.plagueMul(f.plague)
	local skillId = options and options.skill
	if not skillId or options.noProc then
		return mul
	end
	local def = SkillData.get(skillId)
	local role = def and def.role
	local burst: (() -> ())? = nil
	if HunterVenom.bursts(f.venomBurst, role) and target then
		-- Przegląd Łowcy A W2: the stacks go only when the hit lands (a dodge keeps them)
		local stacks = countAll(player, target)
		if stacks > 0 then
			mul *= HunterVenom.burstMul(stacks)
			burst = function()
				local taken = takeAll(player, target)
				if taken > 0 then
					fx(EntityService.Position(target), { k = "venom", v = "burst", e = target.id, n = taken })
				end
			end
		end
	end
	if HunterVenom.leavesCloud(f.toxicCloud, role) and target then
		local now = os.clock()
		if not HunterVenom.sameCast(lastCast[player], skillId, now) then
			lastCast[player] = { skill = skillId, at = now }
			local at = EntityService.Position(target)
			if at then
				addCloud(player, at)
			end
		end
	end
	return mul, nil, nil, burst
end

local function incomingModifier(player: Player, source: string, attacker: any?): number
	local f = flags[player]
	if not f or f.toxicologist <= 0 or not attacker then
		return 0
	end
	local entity = if source == "monster"
		then attacker.entity
		elseif source == "pvp" then EntityService.GetPlayerEntity(attacker)
		else nil
	return HunterVenom.guard(f.toxicologist, entity ~= nil and StatusEffectService.HasFrom(entity, "poison", player))
end

-- Reaper: a poison tick of a hunter with the hook on a monster under reaperBelow % HP deals the extra at once (its
-- own number, the copy marked so it never repeats).
local function onTicked(entity: any, effect: any, _amount: number?)
	if effect.kind ~= "poison" or effect.reaped then
		return
	end
	local source: Player? = effect.source
	local f = source and flags[source]
	if not source or not f or f.reaper <= 0 or not aliveMonster(entity) then
		return
	end
	local monster = entity.monster
	local maxHp = monster.stats and monster.stats.maxHp or 0
	local extra =
		HunterVenom.reaperExtra(f.reaper, if maxHp > 0 then monster.hp / maxHp else nil, effect.tickAmount or 0)
	if extra <= 0 then
		return
	end
	local dealt = monster:TakeDamage(extra, source)
	StatusEffectService.Ticked:Fire(entity, {
		kind = "poison",
		source = source,
		tickAmount = extra,
		element = effect.element,
		skillId = effect.skillId,
		reaped = true,
	}, if type(dealt) == "number" then dealt else nil)
end

local function onPoisoned(player: Player, entity: any, _skillId: string?)
	local f = flags[player]
	if not f or (f.plague <= 0 and f.basilisk <= 0) or not aliveMonster(entity) then
		return
	end
	local set = bearers[player]
	if not set then
		set = setmetatable({}, { __mode = "k" }) :: any
		bearers[player] = set
	end
	set[entity] = true
end

-- Your snares: Venom Tips, Thrift and Hunting Ground
local function onSpring(player: Player, at: Vector3, radius: number, caught: { any })
	local stacks = HunterVenom.snareStacks(CombatService.Hook(player, "venomTips"), crossbow(player))
	if stacks > 0 and #caught > 0 then
		local attack = attackOf(player)
		for _, entity in caught do
			CombatService.ToxicTip(player, entity, RULES.tipPct, attack, true, stacks)
		end
	end
	local energy = HunterVenom.thriftEnergy(CombatService.Hook(player, "thrift"), #caught)
	if energy > 0 then
		ResourceService.Add(player, "energy", energy)
	end
	if CombatService.Hook(player, "huntingGround") > 0 then
		addCircle(player, at, radius, RULES.groundLife)
	end
end

local function tickGround(now: number)
	for player, list in circles do
		for i = #list, 1, -1 do
			if list[i].expires <= now then
				table.remove(list, i)
			end
		end
		if #list == 0 or player.Parent == nil then
			circles[player] = nil
			continue
		end
		for _, circle in list do
			for _, entity in EntityService.QueryMonsters(circle.at, circle.radius) do
				if aliveMonster(entity) then
					StatusEffectService.Apply(entity, "slow", {
						duration = RULES.groundSlowFor,
						value = SNARE.huntingGroundSlow,
						source = player,
						skillId = "huntingGround",
						category = "enemySlow",
					})
				end
			end
		end
	end
end

local function tickClouds(now: number)
	for i = #clouds, 1, -1 do
		local cloud = clouds[i]
		if cloud.expires <= now or cloud.player.Parent == nil then
			table.remove(clouds, i)
		elseif now >= cloud.nextTick then
			cloud.nextTick = now + RULES.cloudTick
			local attack = attackOf(cloud.player)
			for _, entity in EntityService.QueryMonsters(cloud.at, RULES.cloudRadius) do
				if aliveMonster(entity) then
					CombatService.ToxicTip(cloud.player, entity, RULES.tipPct, attack, false, 1)
				end
			end
		end
	end
end

-- The living bearers of `player`'s poison (the dead and the cured dropped).
local function bearersOf(player: Player): { any }
	local set = bearers[player]
	local out: { any } = {}
	if not set then
		return out
	end
	for entity in set do
		if aliveMonster(entity) and StatusEffectService.HasFrom(entity, "poison", player) then
			table.insert(out, entity)
		else
			set[entity] = nil
		end
	end
	if #out == 0 then
		bearers[player] = nil
	end
	return out
end

local function tickBasilisk(player: Player, hook: number, list: { any })
	local root = rootOf(player)
	for _, entity in list do
		local at = EntityService.Position(entity)
		local distance = if root and at then (at - root.Position).Magnitude else nil
		if HunterVenom.basiliskHolds(hook, StatusEffectService.IsBossLike(entity), distance) then
			local seen: { any } = {}
			for _, effect in StatusEffectService.Active(entity, "poison") do
				local id = effect.skillId or false
				if effect.source == player and not table.find(seen, id) then
					table.insert(seen, id)
					StatusEffectService.Extend(entity, player, effect.skillId :: any, RULES.basiliskTick)
				end
			end
		end
	end
end

-- Plague: each bearer of the tip poison passes plagueStacks of it to the nearest enemy without your poison.
local function tickPlague(player: Player, list: { any })
	local attack = attackOf(player)
	local count = #list
	local taken: { [any]: boolean } = {}
	for _, entity in list do
		taken[entity] = true
	end
	for _, bearer in list do
		local stacks = StatusEffectService.StacksFrom(bearer, "poison", player, TIP_KEY)
		local n = HunterVenom.plagueJump(stacks, count)
		local at = EntityService.Position(bearer)
		if n <= 0 or not at then
			continue
		end
		local best, bestDistance = nil, math.huge
		for _, other in EntityService.QueryMonsters(at, RULES.plagueRadius) do
			local p = EntityService.Position(other)
			if
				other ~= bearer
				and p
				and not taken[other]
				and aliveMonster(other)
				and not StatusEffectService.HasFrom(other, "poison", player)
			then
				local d = (p - at).Magnitude
				if d < bestDistance then
					best, bestDistance = other, d
				end
			end
		end
		if best then
			local unit = RULES.tipPct
			for _, effect in StatusEffectService.Active(bearer, "poison") do
				if effect.source == player and effect.skillId == TIP_KEY then
					unit = effect.unit or unit
				end
			end
			if CombatService.ToxicTip(player, best, unit, attack, true, n) then
				taken[best] = true
				count += 1
				fx(at, { k = "trait", v = "venomJump", s = bearer.id, t = best.id })
			end
		end
	end
end

function HunterVenomService.Init(registry)
	CombatService = registry.Get("CombatService")
	StatusEffectService = registry.Get("StatusEffectService")
	EntityService = registry.Get("EntityService")
	PlayerStateService = registry.Get("PlayerStateService")
	ResourceService = registry.Get("ResourceService")
	StatService = registry.Get("StatService")
	CombatService.RegisterShotModifier(shotModifier)
	CombatService.RegisterIncomingModifier(incomingModifier)
end

function HunterVenomService.Start()
	HunterSnares.onSpring(onSpring)
	CombatService.Poisoned:Connect(onPoisoned)
	StatusEffectService.Ticked:Connect(onTicked)
	Players.PlayerRemoving:Connect(drop)
	local sinceCheck = RULES.holderCheck
	local sinceLoop = 0
	local sinceGround = 0
	local sinceBasilisk = 0
	local sincePlague = 0
	RunService.Heartbeat:Connect(function(dt: number)
		sinceCheck += dt
		if sinceCheck >= RULES.holderCheck then
			sinceCheck = 0
			checkFlags()
		end
		sinceLoop += dt
		if sinceLoop < LOOP then
			return
		end
		local step = sinceLoop
		sinceLoop = 0
		local now = os.clock()
		sinceGround += step
		if sinceGround >= RULES.groundTick and next(circles) ~= nil then
			sinceGround = 0
			tickGround(now)
		end
		if #clouds > 0 then
			tickClouds(now)
		end
		if next(bearers) == nil then
			return
		end
		sinceBasilisk += step
		sincePlague += step
		local basilisk = sinceBasilisk >= RULES.basiliskTick
		local plague = sincePlague >= RULES.plagueInterval
		if basilisk then
			sinceBasilisk = 0
		end
		if plague then
			sincePlague = 0
		end
		if not basilisk and not plague then
			return
		end
		for player in bearers do
			local f = flags[player]
			if not f then
				bearers[player] = nil
				continue
			end
			local list = bearersOf(player)
			if basilisk and f.basilisk > 0 then
				tickBasilisk(player, f.basilisk, list)
			end
			if plague and f.plague > 0 then
				tickPlague(player, list)
			end
		end
	end)
end

return HunterVenomService
