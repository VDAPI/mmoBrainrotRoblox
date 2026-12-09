--!strict
-- Owner 2026-12-08 (POPRAWKI1 #14): the Monk of Oblivion (Data/Npcs service "expreset", Data/Town/npcExtra by the east
-- gate). ResetLevelExp(npcId): next to him, out of combat, the EXP of the character's current level goes back to 0 for
-- Logic/ExpReset.cost gold; the level, points, skills and items stay. One block without yields, so a double click
-- cannot pay twice.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Analytics = require(script.Parent.Parent.Analytics)
local Config = require(Shared.Config)
local ExpReset = require(Shared.Logic.ExpReset)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local Npcs = require(Shared.Data.Npcs)
local Types = require(Shared.Types)

local log = Log.new("ExpResetService")

local ExpResetService = {
	Name = "ExpResetService",
	Deps = { "PlayerStateService", "NpcService", "ResourceService" },
}

local PlayerStateService: any
local NpcService: any
local ResourceService: any

local function resetLevelExp(player: Player, npcId: string): (boolean, string?)
	local npc = Npcs.get(npcId)
	if not npc or not table.find(npc.services, "expreset") then
		return false, "error.badRequest"
	end
	local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not char then
		return false, "error.wrongPhase"
	end
	if not NpcService.Near(player, npcId) then
		return false, "npc.error.tooFar"
	end
	if ResourceService.InCombat(player) then
		return false, "paths.error.combat"
	end
	local ok, err, price = ExpReset.check(char.level, char.exp, char.gold, Config.MaxLevel)
	if not ok then
		return false, err
	end
	local lost = char.exp
	local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return math.max(0, gold - price)
	end)
	PlayerStateService.Set(player, { "character", "exp" }, 0)
	Analytics.gold(player, -price, balance, "expreset")
	Net.Fire(player, "Toast", "expreset.done", { level = char.level }, "success")
	log:info("%s reset %d EXP of level %d for %d gold", player.Name, lost, char.level, price)
	return true, nil
end

function ExpResetService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	NpcService = registry.Get("NpcService")
	ResourceService = registry.Get("ResourceService")
end

function ExpResetService.Start()
	Net.Handle("ResetLevelExp", resetLevelExp)
end

return ExpResetService
