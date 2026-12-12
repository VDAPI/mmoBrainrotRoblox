--!strict
-- Owner 2026-12-10: the Monk of Oblivion's EXP freeze (Data/Npcs service "expfreeze", rules Logic/ExpFreeze; the level
-- down was removed by the owner 2026-12-12). Owner 2026-12-11: BuyExpFreeze(npcId, option id) pays the option's gold and moves
-- character.expFrozenUntil (Util/Clock seconds) on by its time; UnfreezeExp(npcId) ends the freeze early for free; while
-- frozen LevelService.GiveExp gives nothing. Next to the monk, out of
-- combat, in one block without yields (a double click cannot pay twice).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Analytics = require(script.Parent.Parent.Analytics)
local Clock = require(Shared.Util.Clock)
local Config = require(Shared.Config)
local ExpFreeze = require(Shared.Logic.ExpFreeze)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local Npcs = require(Shared.Data.Npcs)
local Types = require(Shared.Types)

local log = Log.new("ExpFreezeService")

local ExpFreezeService = {
	Name = "ExpFreezeService",
	Deps = { "PlayerStateService", "NpcService", "ResourceService" },
}

local PlayerStateService: any
local NpcService: any
local ResourceService: any

-- The common checks of both services: (character, nil) or (nil, error key).
local function atMonk(player: Player, npcId: string, service: string): (Types.CharacterData?, string?)
	local npc = Npcs.get(npcId)
	if not npc or not table.find(npc.services, service) then
		return nil, "error.badRequest"
	end
	local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not char then
		return nil, "error.wrongPhase"
	end
	if not NpcService.Near(player, npcId) then
		return nil, "npc.error.tooFar"
	end
	if ResourceService.InCombat(player) then
		return nil, "paths.error.combat"
	end
	return char, nil
end

local function pay(player: Player, price: number, reason: string)
	local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return math.max(0, gold - price)
	end)
	Analytics.gold(player, -price, balance, reason)
end

local function buyExpFreeze(player: Player, npcId: string, optionId: string): (boolean, string?)
	local char, err = atMonk(player, npcId, "expfreeze")
	if not char then
		return false, err
	end
	local now = Clock.now()
	local left = ExpFreeze.left(char.expFrozen, char.expFrozenUntil, now)
	local ok, why, price = ExpFreeze.checkFreeze(char.level, optionId, left, char.gold, Config.MaxLevel)
	if not ok then
		return false, why
	end
	local until_ = ExpFreeze.extendedUntil(char.expFrozenUntil, now, optionId)
	pay(player, price, "expfreeze")
	PlayerStateService.Set(player, { "character", "expFrozenUntil" }, until_)
	Net.Fire(
		player,
		"Toast",
		"expfreeze.doneOn",
		{ level = char.level, hours = math.ceil((until_ - now) / 3600) },
		"success"
	)
	log:info("%s froze EXP at level %d (%s) for %d gold", player.Name, char.level, optionId, price)
	return true, nil
end

local function unfreezeExp(player: Player, npcId: string): (boolean, string?)
	local char, err = atMonk(player, npcId, "expfreeze")
	if not char then
		return false, err
	end
	if not ExpFreeze.isFrozen(char.expFrozen, char.expFrozenUntil, Clock.now()) then
		return false, "expfreeze.error.notFrozen"
	end
	PlayerStateService.Set(player, { "character", "expFrozen" }, nil)
	PlayerStateService.Set(player, { "character", "expFrozenUntil" }, nil)
	Net.Fire(player, "Toast", "expfreeze.doneOff", { level = char.level }, "success")
	log:info("%s unfroze EXP at level %d", player.Name, char.level)
	return true, nil
end

function ExpFreezeService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	NpcService = registry.Get("NpcService")
	ResourceService = registry.Get("ResourceService")
end

function ExpFreezeService.Start()
	Net.Handle("BuyExpFreeze", buyExpFreeze)
	Net.Handle("UnfreezeExp", unfreezeExp)
end

return ExpFreezeService
