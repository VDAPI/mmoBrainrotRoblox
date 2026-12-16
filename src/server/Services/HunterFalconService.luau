--!strict
-- Hunter A P4, the Falconer (lowca/A/PROJEKT.md §3; numbers Data/HunterRules.Falcon, rules Logic/Falcon): the
-- permanent falcon and the falcon nodes that live outside a cast. Every rule is off while its hook is 0, so a
-- character without the nodes plays as before.
--   * falconCompanion: every RULES.scan s a hunter with the hook who is in combat gets the permanent falcon
--     (Skills/Companion.startPermanent: the Falcon at the bought rank, else the rank of the character's level, both
--     weapons; SkillService.ContextFor); it flies away RULES.linger s out of combat. Dive out of combat releases it
--     at once (Companion.setSummoner).
--   * falconMark (Marked Prey): a shot modifier, the hunter's party hits the falcon's target RULES.markedParty % harder
--     (+ RULES.sovereignMark with Lord of the Hunt); the strongest live mark counts, marks never add up.
--   * sovereign (Lord of the Hunt, drawback): the same modifier, the hunter's own hits (not the falcon's) x
--     (1 - RULES.sovereignShots %).
--   * duetDive (Perfect Duet): a crit of the hunter (not of the falcon) sends the bird diving at the target, at most
--     once per RULES.duetGap s (CombatService.Crit).
--   * falconGuard (Guardian Falcon, P6e): every RULES.scan s a hunter with the hook picks the weakest living ally (the
--     lowest share of max HP, the hunter left out) within RULES.guardRadius studs; that ally takes the hook's % less
--     damage until the next scan (an incoming modifier; several guards: the largest counts).
-- No loop per frame: one scan every RULES.scan s that reads the hook of each player.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Log = require(Shared.Util.Log)

local Companion = require(script.Parent.Parent.Skills.Companion)
local Falcon = require(Shared.Logic.Falcon)
local HunterRules = require(Shared.Data.HunterRules)
local SkillData = require(Shared.Data.Skills)
local Skills = require(Shared.Logic.Skills)

local log = Log.new("HunterFalconService")
local RULES = HunterRules.Falcon
local FALCON_SKILL = "falcon" -- the Bow's Falcon (K2): the permanent falcon strikes with its numbers

local HunterFalconService = {
	Name = "HunterFalconService",
	Deps = { "CombatService", "SkillService", "ResourceService", "PartyService", "StatService" },
}

local CombatService: any
local SkillService: any
local ResourceService: any
local PartyService: any
local StatService: any

local lastDuet: { [Player]: number } = {}
local guarded: { [Player]: number } = {} -- Guardian Falcon: ally -> % less damage (rebuilt every scan)

local function hook(player: Player, id: string): number
	return CombatService.Hook(player, id)
end

-- Releases the player's permanent falcon now; true when one flies (already or now).
local function release(player: Player): boolean
	if Companion.hasPermanent(player) then
		return true
	end
	if hook(player, "falconCompanion") <= 0 or ResourceService.IsDead(player) then
		return false
	end
	local ctx = SkillService.ContextFor(player, FALCON_SKILL)
	local def = SkillData.get(FALCON_SKILL)
	if not ctx or not def then
		return false
	end
	local basePct = Falcon.strikePct(ctx.value("dmg"), Skills.valueAt(def, "dmg", 1), 0)
	Companion.startPermanent(ctx, basePct)
	return true
end

-- Guardian Falcon: who each hunter with the hook guards now.
local function scanGuards(): { [Player]: number }
	local found: { [Player]: { number } } = {}
	for _, player in Players:GetPlayers() do
		local guard = hook(player, "falconGuard")
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		if guard <= 0 or not root or not root:IsA("BasePart") or ResourceService.IsDead(player) then
			continue
		end
		local allies: { Falcon.Ally } = {}
		for _, member in PartyService.MembersInRange(player, root.Position, RULES.guardRadius) do
			if member ~= player and PartyService.AreAllies(player, member) then
				local hp = ResourceService.Get(member)
				table.insert(allies, { key = member, hp = hp, maxHp = StatService.GetValue(member, "maxHp") or 0 })
			end
		end
		local ward = Falcon.guardPick(guard, allies)
		if ward then
			local list = found[ward]
			if not list then
				list = {}
				found[ward] = list
			end
			table.insert(list, guard)
		end
	end
	local out: { [Player]: number } = {}
	for ally, list in found do
		out[ally] = Falcon.guardPct(list)
	end
	return out
end

local function incomingModifier(player: Player, _source: string, _attacker: any?): number
	return guarded[player] or 0
end

local function releaseIfFighting(player: Player)
	if
		not Companion.hasPermanent(player)
		and hook(player, "falconCompanion") > 0
		and ResourceService.InCombat(player)
	then
		release(player)
	end
end

-- Przegląd Łowcy A W3: no error ends the loop; a failed guard scan drops every guard (no frozen -15 %), one player's
-- error never stops the others' falcons.
local function scan()
	local ok, found = pcall(scanGuards :: any)
	if ok then
		guarded = found
	else
		guarded = {}
		log:error("guard scan: %s", tostring(found))
	end
	for _, player in Players:GetPlayers() do
		local fine, err = pcall(releaseIfFighting :: any, player)
		if not fine then
			log:error("falcon for %s: %s", player.Name, tostring(err))
		end
	end
	Companion.sweepMarks()
end

-- Marked Prey and Lord of the Hunt's drawback (CombatService.RegisterShotModifier).
local function shotModifier(player: Player, target: any, _params: any, options: any?): number
	local mul = 1
	local falconHit = Falcon.isFalconSkill(options and options.skill)
	local sovereign = hook(player, "sovereign")
	if sovereign > 0 then
		mul *= Falcon.shotMul(sovereign, falconHit)
	end
	if target and target.id then
		local best = 0
		for _, marker in Companion.markers(target.id) do
			if marker == player or PartyService.AreAllies(player, marker) then
				best = math.max(best, Falcon.markPct(hook(marker, "falconMark"), hook(marker, "sovereign")))
			end
		end
		if best > 0 then
			mul *= 1 + best / 100
		end
	end
	return mul
end

-- Perfect Duet (CombatService.Crit).
local function onCrit(player: Player, target: any, options: any?)
	if Falcon.isFalconSkill(options and options.skill) or hook(player, "duetDive") <= 0 then
		return
	end
	local now = os.clock()
	if not Falcon.duetReady(lastDuet[player], now) then
		return
	end
	if Companion.autoDive(player, target) then
		lastDuet[player] = now
	end
end

function HunterFalconService.Init(registry)
	CombatService = registry.Get("CombatService")
	SkillService = registry.Get("SkillService")
	ResourceService = registry.Get("ResourceService")
	PartyService = registry.Get("PartyService")
	StatService = registry.Get("StatService")
	CombatService.RegisterIncomingModifier(incomingModifier)
end

function HunterFalconService.Start()
	Companion.setSummoner(release)
	CombatService.RegisterShotModifier(shotModifier)
	CombatService.Crit:Connect(onCrit)
	CombatService.MonsterKilled:Connect(function(info: any)
		if info.entityId and info.entityId ~= "" then
			Companion.forgetTarget(info.entityId)
		end
	end)
	Players.PlayerRemoving:Connect(function(player: Player)
		lastDuet[player] = nil
		guarded[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(RULES.scan)
			local ok, err = pcall(scan :: any)
			if not ok then
				guarded = {}
				log:error("scan: %s", tostring(err))
			end
		end
	end)
end

return HunterFalconService
