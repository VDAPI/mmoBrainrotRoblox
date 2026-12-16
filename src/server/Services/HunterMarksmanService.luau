--!strict
-- Hunter A P6b (lowca/A/PROJEKT.md §1; numbers Data/HunterRules/Marksman, rules Logic/HunterMarksman): the Marksman's
-- node effects. Each works only while its hook (HunterRules.HOOKS "marks*") is above 0; who has which is checked once
-- a second (HOLDER_CHECK), so a character without the nodes pays one table lookup per hit.
--   * a shot modifier (CombatService.RegisterShotModifier): Weak Spot, Finisher, Deadly Arrow, Lone Wolf, One Shot
--     (S3 x2.5 and a sure crit, the other hits less), King's Arrow's armour break on the S3's hit, Verdict's record;
--   * CombatService.Crit: Split Armour, Shared Target (S3 crits), Countdown (crits of the other skills);
--   * CombatService.MonsterKilled: Executioner (S1 ready), Verdict (S3 ready); SkillService.ResetCooldown;
--   * SkillService.Casted: Patience (the Hunter's Mark on the selected target is kept until it dies);
--   * Push.RegisterSteady: Unmoved (full Focus: no knockback). King's Arrow's shorter aim: SkillService
--     (HunterMarksman.aimTime).
--   * P6e: Hunter's Eye (the hunterEye hook, a switch; Bounty Hunter 68): every RULES.eyeCheck s in combat the strongest
--     monster within RULES.eyeRadius gets the hunter's Hunter's Mark (the skill's own effects at its rank, so Deep Mark
--     and Wounded Trail ride along), unless it already carries it (HunterMarksman.eyePick).
-- S1 / S2 / S3 are pool roles (Data/Skills role), so the Bow's and the Crossbow's skills follow the same nodes.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage.Shared
local HunterFocus = require(Shared.Logic.HunterFocus)
local HunterMarksman = require(Shared.Logic.HunterMarksman)
local HunterRules = require(Shared.Data.HunterRules)
local Push = require(script.Parent.Parent.Skills.Push)

local HunterMarksmanService = {
	Name = "HunterMarksmanService",
	Deps = {
		"CombatService",
		"SkillService",
		"StatusEffectService",
		"EntityService",
		"PartyService",
		"ResourceService",
		"StatService",
	},
}

local RULES = HunterMarksman.RULES
local HOLDER_CHECK = 1 -- seconds between the checks of who has which hook
local MARK_GRACE = 3 -- seconds a recorded Hunter's Mark may still be on its way (the cast's hit delay)

local CombatService: any
local SkillService: any
local StatusEffectService: any
local EntityService: any
local PartyService: any
local ResourceService: any
local StatService: any

-- The Marksman hooks of HunterRules.HOOKS (the "P6b" ones)
local HOOK_IDS: { string } = {}
for id: string, owner: string in HunterRules.HOOKS :: any do
	if owner == "P6b" then
		table.insert(HOOK_IDS, id)
	end
end
table.sort(HOOK_IDS)

type On = { [string]: boolean }
type Kill = { entity: string, at: number, hpBefore: number }
type Marked = { entity: any, since: number }

local active: { [Player]: On } = {}
local weak: { [Player]: HunterMarksman.WeakState } = {}
local countdown: { [Player]: HunterMarksman.CountdownState } = {}
local lastS3: { [Player]: Kill } = {}
local marked: { [Player]: Marked } = {}

local S1 = HunterMarksman.roleSkills("S1")
local S3 = HunterMarksman.roleSkills("S3")

local function forget(player: Player)
	active[player] = nil
	weak[player] = nil
	countdown[player] = nil
	lastS3[player] = nil
	marked[player] = nil
end

local function checkHolders()
	for _, player in Players:GetPlayers() do
		local on: On? = nil
		for _, id in HOOK_IDS do
			if CombatService.Hook(player, id) > 0 then
				on = on or {}
				(on :: On)[id] = true
			end
		end
		if on then
			active[player] = on
		elseif active[player] then
			forget(player)
		end
	end
end

local function rootOf(player: Player): BasePart?
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function hpOf(entity: any): (number?, number?)
	if entity.kind == "monster" and entity.monster then
		return entity.monster.hp, entity.monster.stats.maxHp
	elseif entity.player then
		return (ResourceService.Get(entity.player)), StatService.GetValue(entity.player, "maxHp")
	end
	return nil, nil
end

local function alive(entity: any): boolean
	if entity.kind == "monster" then
		return entity.monster ~= nil and entity.monster:IsAlive()
	end
	return entity.player ~= nil and entity.player.Parent ~= nil and not ResourceService.IsDead(entity.player)
end

-- Living party members within loneRadius, the hunter not counted.
local function alliesNear(player: Player): number
	local root = rootOf(player)
	if not root then
		return 0
	end
	local count = 0
	for _, member in PartyService.MembersInRange(player, root.Position, RULES.loneRadius) do
		if member ~= player then
			count += 1
		end
	end
	return count
end

local function breakArmor(player: Player, target: any, value: number, duration: number, key: string)
	StatusEffectService.Apply(target, "armorBreak", {
		duration = duration,
		value = value,
		source = player,
		skillId = key,
		category = "enemyArmor",
	})
end

-- Ends the running cooldown of every skill in `ids` (both pools' skill of a role); true when one was cooling down.
local function reset(player: Player, ids: { string }): boolean
	local any = false
	for _, id in ids do
		if SkillService.ResetCooldown(player, id) then
			any = true
		end
	end
	return any
end

local function shotModifier(
	player: Player,
	target: any,
	_params: any,
	options: any?
): (number, boolean?, number?, (() -> ())?)
	local on = active[player]
	if not on then
		return 1
	end
	local skill = options and options.skill
	local role = HunterMarksman.roleOf(skill)
	local noProc = options ~= nil and options.noProc == true
	local hp, maxHp = hpOf(target)
	local pct = HunterMarksman.hpPct(hp, maxHp)
	local mul = 1
	local crit: boolean? = nil
	local landed: (() -> ())? = nil
	if on.marksWeakSpot then
		local state = weak[player]
		if not state then
			state = { stacks = 0 }
			weak[player] = state
		end
		local selected = CombatService.GetTarget(player)
		-- Przegląd Łowcy A W2: a stack only for a hit that lands (worked on a copy, kept in `landed`)
		local probe = { target = state.target, stacks = state.stacks }
		mul *= HunterMarksman.weakSpot(probe, target.id, if selected then selected.id else nil, noProc)
		local kept = state
		landed = function()
			kept.target = probe.target
			kept.stacks = probe.stacks
		end
	end
	if on.marksFinisher then
		mul *= HunterMarksman.finisherMul(role, pct)
	end
	if on.marksDeadlyArrow then
		mul *= HunterMarksman.deadlyMul(role, pct, HunterMarksman.ownFinisherHp(skill))
	end
	if on.marksLoneWolf then
		mul *= HunterMarksman.loneMul(alliesNear(player))
	end
	if on.marksOneShot then
		local m, sure = HunterMarksman.oneShot(role)
		mul *= m
		if sure then
			crit = true
		end
	end
	if role == "S3" and not noProc then
		-- before the hit reads the target's armour break (CombatService: enemyArmor after the shot modifiers)
		if on.marksKingsArrow and target.kind == "monster" then
			breakArmor(player, target, RULES.kingsArmor, RULES.kingsArmorDuration, "marksKingsArrow")
		end
		if on.marksVerdict then
			lastS3[player] = { entity = target.id, at = os.clock(), hpBefore = pct }
		end
	end
	return mul, crit, nil, landed
end

local function onCrit(player: Player, target: any, options: any?)
	local on = active[player]
	if not on then
		return
	end
	local skill = options and options.skill
	local noProc = options ~= nil and options.noProc == true
	if HunterMarksman.roleOf(skill) == "S3" and not noProc then
		if on.marksSplitArmor and StatusEffectService.IsBossLike(target) then
			breakArmor(player, target, RULES.splitArmor, RULES.splitArmorDuration, "marksSplitArmor")
		end
		local root = rootOf(player)
		if on.marksSharedTarget and root then
			for _, member in PartyService.MembersInRange(player, root.Position, RULES.sharedRadius) do
				local entity = EntityService.GetPlayerEntity(member)
				if entity then
					StatusEffectService.Apply(entity, "statBuff", {
						duration = RULES.sharedDuration,
						stats = { critChance = RULES.sharedCrit },
						source = player,
						skillId = "marksSharedTarget",
						category = "allyCrit",
					})
				end
			end
		end
	end
	if on.marksCountdown and not on.marksOneShot then
		local state = countdown[player]
		if not state then
			state = { count = 0 }
			countdown[player] = state
		end
		local now = os.clock()
		HunterMarksman.countCrit(state, skill, noProc, now)
		if HunterMarksman.countdownReady(state, now, false) and reset(player, S3) then
			HunterMarksman.countdownSpent(state, now)
		end
	end
end

local function onKill(info: any)
	local player: Player? = info.finisher
	local on = if player then active[player] else nil
	if not player or not on then
		return
	end
	if on.marksExecutioner then
		reset(player, S1)
	end
	local kill = lastS3[player]
	if on.marksVerdict and kill and kill.entity == info.entityId and os.clock() - kill.at <= RULES.killWindow then
		lastS3[player] = nil
		if HunterMarksman.verdict("S3", kill.hpBefore) then
			reset(player, S3)
		end
	end
end

-- Patience: the Hunter's Mark cast on the selected monster is kept while it lives (a player's mark keeps its own
-- time: Przegląd Łowcy A D5).
local function onCast(player: Player, skillId: string)
	local on = active[player]
	if skillId ~= RULES.patienceSkill or not on or not on.marksPatience then
		return
	end
	local target = CombatService.GetTarget(player)
	if target and target.kind == "monster" then
		marked[player] = { entity = target, since = os.clock() }
	end
end

-- `elapsed` = seconds since the last pass: the mark gains what it lost meanwhile.
local function keepMarks(elapsed: number)
	local now = os.clock()
	for player, mark in marked do
		local on = active[player]
		local entity = mark.entity
		local live = on ~= nil and on.marksPatience == true and alive(entity)
		if live and StatusEffectService.HasSkillFrom(entity, player, RULES.patienceSkill) then
			StatusEffectService.Extend(entity, player, RULES.patienceSkill, elapsed)
		elseif not live or now - mark.since > MARK_GRACE then
			-- the target died, the node is gone, or the mark never landed / was cleansed
			marked[player] = nil
		end
	end
end

-- Hunter's Eye: the strongest monster near each hunter with the hook gets the hunter's Mark by itself.
local function eyeScan()
	local markSkill = HunterRules.Scout.MARK_SKILL
	for _, player in Players:GetPlayers() do
		local eye = CombatService.Hook(player, "hunterEye")
		if eye <= 0 or ResourceService.IsDead(player) or not ResourceService.InCombat(player) then
			continue
		end
		local root = rootOf(player)
		if not root then
			continue
		end
		local candidates: { HunterMarksman.EyeCandidate } = {}
		for _, entity in EntityService.QueryMonsters(root.Position, RULES.eyeRadius) do
			if alive(entity) then
				local _, maxHp = hpOf(entity)
				table.insert(candidates, {
					key = entity,
					maxHp = maxHp or 0,
					boss = StatusEffectService.IsBossLike(entity),
					marked = StatusEffectService.HasSkillFrom(entity, player, markSkill),
				})
			end
		end
		local target = HunterMarksman.eyePick(eye, candidates)
		local ctx = target and SkillService.ContextFor(player, markSkill)
		if ctx then
			ctx.applyEffects(target, "enemy")
		end
	end
end

-- Unmoved: full Focus keeps the hunter in place under knockbacks.
local function steady(player: Player): boolean
	local on = active[player]
	if not on or not on.marksUnmoved or CombatService.Hook(player, "focus") <= 0 then
		return false
	end
	local entity = EntityService.GetPlayerEntity(player)
	if not entity then
		return false
	end
	local max = HunterFocus.maxCharges(CombatService.Hook(player, "focusCharges"))
	return HunterMarksman.unmoved((StatusEffectService.Stacks(entity, "focus")), max)
end

function HunterMarksmanService.Init(registry)
	CombatService = registry.Get("CombatService")
	SkillService = registry.Get("SkillService")
	StatusEffectService = registry.Get("StatusEffectService")
	EntityService = registry.Get("EntityService")
	PartyService = registry.Get("PartyService")
	ResourceService = registry.Get("ResourceService")
	StatService = registry.Get("StatService")
	CombatService.RegisterShotModifier(shotModifier)
	Push.RegisterSteady(steady)
end

function HunterMarksmanService.Start()
	CombatService.Crit:Connect(onCrit)
	CombatService.MonsterKilled:Connect(onKill)
	SkillService.Casted:Connect(onCast)
	Players.PlayerRemoving:Connect(forget)
	local since = HOLDER_CHECK
	local sinceMark = 0
	local sinceEye = 0
	RunService.Heartbeat:Connect(function(dt: number)
		since += dt
		if since >= HOLDER_CHECK then
			since = 0
			checkHolders()
		end
		sinceEye += dt
		if sinceEye >= RULES.eyeCheck then
			sinceEye = 0
			eyeScan()
		end
		if next(marked) == nil then
			return
		end
		sinceMark += dt
		if sinceMark >= RULES.patienceTick then
			local elapsed = sinceMark
			sinceMark = 0
			keepMarks(elapsed)
		end
	end)
end

return HunterMarksmanService
