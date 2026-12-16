--!strict
-- Pet levels and the fighting pet (owner 2026-12-15, pets variant A "Companion from the fight",
-- docs/zespol/pety/R02/LICZBY.md; numbers Data/PetLevels, Data/PetCombat, Data/PetTreats; rules Logic/PetProgress).
--   PD: a kill the active pet fought beside (credit of CombatService.MonsterKilled, a pet out and the owner alive),
--       a won dungeon boss and the world boss (QuestEvents "boss" / "worldboss"), Auto Hunt x0.5, today's pet task;
--       all under the daily fight limit. Treats ("Feed" = PetFeed, or using one from the backpack) under the feeding
--       limit. A level up toasts "<pet>: level N!" and refreshes the pet's stats (CosmeticService's "pet" source).
--   Treat drops: rolled per credited player (a normal monster only within the level window) into a loot bag; bosses,
--       fishing chests and herbs straight into the backpack (a full backpack drops a personal bag at the feet).
--   The fight: every TICK s each pet out beside a living owner looks for the owner's target (or a monster that fights
--       the owner) within PetCombat.LEASH; every BASIC.interval s it hits it for Logic/PetProgress.basicDamage (x0.5 on
--       bosses and Elite II) through Monster:TakeDamage with the owner as the source, so the kill, the EXP and the
--       loot are the owner's and the threat is the owner's too (monsters never aim at the pet, it is no entity). From
--       level 10 the category's first skill, from 20 its utility skill (mana PetCombat.MANA). Players are never hit.
--       The client draws the run and the strike from the pet model's attributes PetTarget / PetStrike / PetSkill.
--   Ranked arena: SetSuspended (Arena/Match) turns the pet's stats and its fighting off for the match.
-- The pet has HP only as a number of the window (nothing hurts it yet; docs/DECYZJE.md).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local QuestEvents = require(script.Parent.Parent.QuestEvents)

local Binding = require(Shared.Logic.Binding)
local Clock = require(Shared.Util.Clock)
local Cosmetics = require(Shared.Data.Cosmetics)
local ItemRoll = require(Shared.Logic.ItemRoll)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local PetCombat = require(Shared.Data.PetCombat)
local PetLevels = require(Shared.Data.PetLevels)
local PetProgress = require(Shared.Logic.PetProgress)
local PetTreats = require(Shared.Data.PetTreats)
local Rng = require(Shared.Logic.Rng)
local Types = require(Shared.Types)

local log = Log.new("PetService")
local rng = Rng.new()

local PetService = {
	Name = "PetService",
	Deps = {
		"DataService",
		"PlayerStateService",
		"CharacterService",
		"CombatService",
		"EntityService",
		"ResourceService",
		"StatService",
		"StatusEffectService",
		"InventoryService",
		"LootService",
		"CosmeticService",
		"ZoneService",
		"AutoGrindService",
	},
}

local DataService: any
local PlayerStateService: any
local CharacterService: any
local CombatService: any
local EntityService: any
local ResourceService: any
local StatService: any
local StatusEffectService: any
local InventoryService: any
local LootService: any
local CosmeticService: any
local ZoneService: any
local AutoGrindService: any

local TICK = 0.25

type Fight = {
	nextBasic: number,
	nextSkill1: number,
	nextSkill2: number,
	mana: number,
	fighting: boolean, -- in combat at the last tick (Call of the Road after it ends)
	strikes: number,
}

local fights: { [Player]: Fight } = {}
local suspended: { [Player]: boolean } = {}
local afkRest: { [Player]: number } = {} -- the half PD of Auto Hunt kills waiting for the next half

local function account(player: Player): Types.AccountData?
	return DataService.GetData(player)
end

local function now(): number
	return Clock.now()
end

local function activePet(player: Player): string?
	local data = account(player)
	return if data then data.pets.equipped else nil
end

local function petName(id: string): string
	local def = Cosmetics.get(id)
	return if def then `@{def.nameKey}` else id
end

local function rootOf(player: Player): BasePart?
	local model = player.Character
	return if model then model:FindFirstChild("HumanoidRootPart") :: BasePart? else nil
end

-- The pet stands beside its owner: a pet out, its model in the world, the owner alive and not in a ranked match.
local function present(player: Player): string?
	local id = activePet(player)
	if not id or suspended[player] or not CosmeticService.PetModel(player) then
		return nil
	end
	if ResourceService.IsDead(player) or not rootOf(player) then
		return nil
	end
	return id
end

local function saveDaily(player: Player, daily: PetProgress.Daily)
	PlayerStateService.Set(player, { "account", "pets", "daily" }, daily)
end

-- Adds `amount` PD to pet `id` (no limit here) and announces the levels gained.
local function addExp(player: Player, id: string, amount: number)
	local data = account(player)
	if not data or amount <= 0 or not data.pets.owned[id] then
		return
	end
	local before = PetProgress.entry(data.pets.levels, id)
	local after, gained = PetProgress.addExp(before, amount)
	if after.lv == before.lv and after.xp == before.xp then
		return
	end
	PlayerStateService.Set(player, { "account", "pets", "levels", id }, { lv = after.lv, xp = after.xp })
	if gained > 0 then
		Net.Fire(player, "Toast", "pet.levelUp", { pet = petName(id), n = after.lv }, "success")
		if data.pets.equipped == id then
			StatService.Invalidate(player)
		end
		log:info("%s: %s level %d", player.Name, id, after.lv)
	end
end

-- Fight PD under today's limit (kills, bosses, the pet task) for the active pet.
local function addFightExp(player: Player, id: string, amount: number)
	local data = account(player)
	if not data or amount <= 0 then
		return
	end
	local daily = PetProgress.today(data.pets.daily, now())
	local got, after = PetProgress.takeFight(daily, amount)
	if got <= 0 then
		return
	end
	saveDaily(player, after)
	addExp(player, id, got)
end

-- Today's pet task: a kill of `variant` with the pet out; the reward goes through the fight limit.
local function taskKill(player: Player, id: string, variant: string)
	local data = account(player)
	if not data then
		return
	end
	local daily = PetProgress.today(data.pets.daily, now())
	if daily.taskDone then
		return
	end
	local task = PetProgress.taskOf(daily.day)
	if not PetProgress.taskCounts(task, variant) then
		return
	end
	daily.task += 1
	if daily.task >= task.goal then
		daily.taskDone = true
		saveDaily(player, daily)
		Net.Fire(player, "Toast", "pet.task.done", { pet = petName(id), n = PetLevels.TASK_EXP }, "success")
		addFightExp(player, id, PetLevels.TASK_EXP)
	else
		saveDaily(player, daily)
	end
end

-- One treat into the backpack, or a personal bag at the feet when it does not fit.
local function giveTreat(player: Player, treatId: string, bag: Vector3?)
	local item = Binding.apply(ItemRoll.makeStack(treatId, 1, InventoryService.NewUid()), "drop")
	if bag then
		LootService.SpawnBag(player, bag, { item }, "pet")
		return
	end
	if InventoryService.AddItem(player, item) > 0 then
		local root = rootOf(player)
		if root then
			LootService.SpawnBag(player, root.Position, { item }, "pet", true)
		end
	end
end

-- The treats of one drop source (`field` of Data/PetTreats drop) for one player.
local function rollTreats(player: Player, field: string, bag: Vector3?)
	for _, treat in PetTreats.list do
		local chance = (treat.drop :: any)[field]
		if type(chance) == "number" and chance > 0 and rng:next() < chance then
			giveTreat(player, treat.id, bag)
		end
	end
end

local function onKill(info: any, credit: { Player })
	-- dungeon bosses come as QuestEvents "boss"; summoned helpers and the world boss's helpers give nothing
	if info.boss or info.noLoot then
		return
	end
	for _, player in credit do
		local char = PlayerStateService.GetCharacter(player)
		if not char then
			continue
		end
		local variant = info.variant or "normal"
		local inWindow = math.abs((info.level or 0) - char.level) <= PetLevels.EXP.levelWindow
		if variant ~= "normal" or inWindow then
			rollTreats(player, variant, info.position)
		end
		local id = present(player)
		if not id then
			continue
		end
		local afk = AutoGrindService.IsActive(player)
		local exp = PetProgress.killExp(variant, info.level or 0, char.level, afk)
		if afk then
			exp += afkRest[player] or 0
			local whole = math.floor(exp)
			afkRest[player] = exp - whole
			exp = whole
		end
		addFightExp(player, id, exp)
		taskKill(player, id, variant)
	end
end

local function onEvent(player: Player, kind: string, data: { [string]: any })
	if kind == "boss" then
		rollTreats(player, "boss", nil)
		local id = present(player)
		if id then
			addFightExp(player, id, PetLevels.EXP.boss)
			taskKill(player, id, "boss")
		end
	elseif kind == "worldboss" then
		rollTreats(player, "worldBoss", nil)
		local id = present(player)
		if id then
			addFightExp(player, id, PetLevels.EXP.boss)
		end
	elseif kind == "fish" and data.chest == true then
		rollTreats(player, "fishChest", nil)
	elseif kind == "gather" and data.category == "herb" then
		rollTreats(player, "herb", nil)
	end
end

-- Feeds the active pet one treat; `take` removes it from the backpack once every check passed.
local function feedWith(player: Player, treatId: string, take: () -> boolean): (boolean, string?)
	local data = account(player)
	local id = data and data.pets.equipped
	if not data or not id then
		return false, "pet.error.none"
	end
	if not PetTreats.get(treatId) then
		return false, "error.badRequest"
	end
	local entry = PetProgress.entry(data.pets.levels, id)
	local exp, after, err = PetProgress.feed(PetProgress.today(data.pets.daily, now()), treatId, entry.lv)
	if err then
		return false, err
	end
	if not take() then
		return false, "pet.error.noTreat"
	end
	saveDaily(player, after)
	addExp(player, id, exp)
	return true, nil
end

local function feed(player: Player, treatId: string): (boolean, string?)
	if InventoryService.IsTradeLocked(player) then
		return false, "trade.error.locked"
	end
	return feedWith(player, treatId, function(): boolean
		return InventoryService.Remove(player, treatId, 1) == 1
	end)
end

-- Fight ------------------------------------------------------------------------------------------------------------

local function flat(a: Vector3, b: Vector3): number
	return Vector3.new(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

-- The owner's target when it is a living monster within the leash; else the nearest monster within the leash that
-- already fights the owner (its threat table). Never a player, never a passive monster nobody hit.
local function pickTarget(player: Player, origin: Vector3): any
	local selected = CombatService.GetTarget(player)
	if selected and selected.kind == "monster" and selected.monster and selected.monster:IsAlive() then
		local at = EntityService.Position(selected)
		if at and flat(at, origin) <= PetCombat.LEASH and selected.monster.threat[player] ~= nil then
			return selected
		end
	end
	local best, bestDistance = nil, math.huge
	for _, entity in EntityService.QueryMonsters(origin, PetCombat.LEASH) do
		local monster = entity.monster
		local at = EntityService.Position(entity)
		if monster and at and monster:IsAlive() and monster.threat[player] ~= nil then
			local distance = flat(at, origin)
			if distance <= PetCombat.LEASH and distance < bestDistance then
				best, bestDistance = entity, distance
			end
		end
	end
	return best
end

local function setLook(player: Player, attribute: string, value: any)
	local model = CosmeticService.PetModel(player)
	if model then
		model:SetAttribute(attribute, value)
	end
end

-- One hit of the pet on `target` (the owner is the source: credit, EXP, loot and threat are the owner's).
local function hit(player: Player, target: any, amount: number)
	local monster = target.monster
	if not monster or not monster:IsAlive() then
		return
	end
	local mul = PetProgress.targetMul(StatusEffectService.IsBossLike(target))
	local dealt = monster:TakeDamage(math.max(1, math.floor(amount * mul + 0.5)), player)
	if dealt > 0 then
		local me = EntityService.GetPlayerEntity(player)
		CombatService.QueueFx(EntityService.Position(target), {
			k = "dmg",
			e = target.id,
			s = if me then me.id else nil,
			a = dealt,
			dot = true, -- a small number without the owner's hit reaction
		})
	end
end

local function strike(player: Player, fight: Fight, target: any, skill: string?)
	fight.strikes += 1
	setLook(player, "PetTarget", target.id)
	setLook(player, "PetSkill", skill or "basic")
	setLook(player, "PetStrike", fight.strikes)
end

-- The first skill (level 10): Hunter's Pounce / Greed Flash 3 %, Rush 1.5 % to two, Venom Lash 3 % over 6 s.
local function castSkill1(player: Player, fight: Fight, target: any, category: string, level: number, class: string?)
	local S = PetCombat.SKILL1
	local dmg = PetProgress.skillDamage(level, class)
	if category == "travel" then
		local at = EntityService.Position(target)
		hit(player, target, dmg / S.travelTargets)
		local others = 1
		for _, entity in (if at then EntityService.QueryMonsters(at, 10) else {}) do
			if others >= S.travelTargets then
				break
			end
			if entity ~= target and entity.monster and entity.monster:IsAlive() and entity.monster.threat[player] then
				hit(player, entity, dmg / S.travelTargets)
				others += 1
			end
		end
	elseif category == "guard" then
		local ticks = 3
		for i = 1, ticks do
			task.delay(S.poisonSec / ticks * i, function()
				if player.Parent then
					hit(player, target, dmg / ticks)
				end
			end)
		end
	else
		hit(player, target, dmg)
	end
	strike(player, fight, target, "skill1")
end

-- The utility skill (level 20) while fighting: Hamstring (hunt) on the target, Ward (guard) under half HP. Fetch
-- (treasure) and Call of the Road (travel) work outside the fight (utilityIdle).
local function castSkill2(player: Player, fight: Fight, target: any, category: string): boolean
	local U = PetCombat.UTILITY
	if category == "hunt" then
		local slowed = StatusEffectService.Apply(target, "slow", {
			duration = U.hamstringSec,
			value = U.hamstringSlow,
			source = player,
			skillId = "pet_hamstring",
			category = "enemySlow",
			notBoss = true,
		})
		if slowed then
			strike(player, fight, target, "skill2")
		end
		return slowed
	elseif category == "guard" then
		local maxHp = StatService.GetValue(player, "maxHp")
		local char = PlayerStateService.GetCharacter(player)
		local me = EntityService.GetPlayerEntity(player)
		if not char or not me or maxHp <= 0 or char.hp >= maxHp * U.wardBelowHp then
			return false
		end
		if ZoneService.GetPvpZone(player) ~= "green" then
			return false -- Ward is PvE only
		end
		return StatusEffectService.Apply(me, "shield", {
			duration = U.wardSec,
			value = math.floor(maxHp * U.wardPct + 0.5),
			source = player,
			skillId = "pet_ward",
		})
	end
	return false
end

local function utilityIdle(player: Player, fight: Fight, category: string, root: BasePart, t: number)
	local U = PetCombat.UTILITY
	local S = PetCombat.SKILL2
	if t < fight.nextSkill2 or fight.mana < S.mana then
		return
	end
	if category == "treasure" then
		local picked = false
		for _, bagId in LootService.BagsNear(player, root.Position, U.fetchRadius) do
			local ok = LootService.Pickup(player, bagId, true)
			picked = picked or ok
		end
		if picked then
			fight.mana -= S.mana
			fight.nextSkill2 = t + S.cooldown
		end
	end
end

local function step(player: Player, fight: Fight, t: number)
	local id = present(player)
	local root = rootOf(player)
	if not id or not root then
		setLook(player, "PetTarget", nil)
		return
	end
	local data = account(player)
	local char = PlayerStateService.GetCharacter(player)
	if not data or not char then
		return
	end
	local level = PetProgress.entry(data.pets.levels, id).lv
	local category = PetLevels.categoryOf(id) or "hunt"
	local inCombat = ResourceService.InCombat(player)
	local M = PetCombat.MANA
	fight.mana = math.min(M.max, fight.mana + (if inCombat then M.regenCombat else M.regenIdle) * TICK)
	-- Call of the Road: the first tick after a fight, on foot outside PvP zones (a mount ignores buffs anyway)
	if fight.fighting and not inCombat and category == "travel" and level >= PetCombat.SKILL2.level then
		local me = EntityService.GetPlayerEntity(player)
		if me and ZoneService.GetPvpZone(player) == "green" and fight.mana >= PetCombat.SKILL2.mana then
			if t >= fight.nextSkill2 then
				StatusEffectService.Apply(me, "statBuff", {
					duration = PetCombat.UTILITY.roadSec,
					stats = { moveSpeed = PetCombat.UTILITY.roadMove },
					source = player,
					skillId = "pet_road",
					category = "allyMove",
				})
				fight.mana -= PetCombat.SKILL2.mana
				fight.nextSkill2 = t + PetCombat.SKILL2.cooldown
			end
		end
	end
	fight.fighting = inCombat
	if level >= PetCombat.SKILL2.level then
		utilityIdle(player, fight, category, root, t)
	end
	local target = if inCombat then pickTarget(player, root.Position) else nil
	if not target then
		setLook(player, "PetTarget", nil)
		return
	end
	setLook(player, "PetTarget", target.id)
	local S1, S2 = PetCombat.SKILL1, PetCombat.SKILL2
	if level >= S2.level and t >= fight.nextSkill2 and fight.mana >= S2.mana then
		if castSkill2(player, fight, target, category) then
			fight.mana -= S2.mana
			fight.nextSkill2 = t + (if category == "guard" then S2.guardCooldown else S2.cooldown)
		end
	end
	if level >= S1.level and t >= fight.nextSkill1 and fight.mana >= S1.mana then
		fight.mana -= S1.mana
		fight.nextSkill1 = t + S1.cooldown
		castSkill1(player, fight, target, category, char.level, char.class)
		return
	end
	if t >= fight.nextBasic then
		fight.nextBasic = t + PetCombat.BASIC.interval
		hit(player, target, PetProgress.basicDamage(char.level, level, char.class))
		strike(player, fight, target, nil)
	end
end

-- Public -------------------------------------------------------------------------------------------------------------

-- Ranked arena (Arena/Match): the pet gives no stats and does not fight while `on`.
function PetService.SetSuspended(player: Player, on: boolean)
	if on then
		suspended[player] = true
	else
		suspended[player] = nil
	end
	CosmeticService.SetPetSuspended(player, on)
end

-- Admin / tests: PD for pet `id` (no limits).
function PetService.GiveExp(player: Player, id: string, amount: number)
	addExp(player, id, amount)
end

function PetService.Init(registry)
	DataService = registry.Get("DataService")
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	CombatService = registry.Get("CombatService")
	EntityService = registry.Get("EntityService")
	ResourceService = registry.Get("ResourceService")
	StatService = registry.Get("StatService")
	StatusEffectService = registry.Get("StatusEffectService")
	InventoryService = registry.Get("InventoryService")
	LootService = registry.Get("LootService")
	CosmeticService = registry.Get("CosmeticService")
	ZoneService = registry.Get("ZoneService")
	AutoGrindService = registry.Get("AutoGrindService")
	-- using a treat from the backpack feeds the active pet
	InventoryService.UseHandlers.petTreat = function(player: Player, index: number, item: any): (boolean, string?)
		return feedWith(player, item.id, function(): boolean
			return InventoryService.ConsumeAt(player, index) == item.id
		end)
	end
end

function PetService.Start()
	Net.Handle("PetFeed", feed)
	CombatService.MonsterKilled:Connect(onKill)
	QuestEvents.Fired:Connect(onEvent)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		fights[player] = nil
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		fights[player] = nil
		suspended[player] = nil
		afkRest[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(TICK)
			local t = os.clock()
			for _, player in Players:GetPlayers() do
				if not activePet(player) or not PlayerStateService.GetCharacter(player) then
					continue
				end
				local fight = fights[player]
				if not fight then
					fight = {
						nextBasic = t,
						nextSkill1 = t,
						nextSkill2 = t,
						mana = PetCombat.MANA.max,
						fighting = false,
						strikes = 0,
					}
					fights[player] = fight
				end
				local current: Fight = fight
				local ok, err = pcall(function()
					step(player, current, t)
				end)
				if not ok then
					log:warn("pet step failed for %s: %s", player.Name, tostring(err))
				end
			end
		end
	end)
end

return PetService
