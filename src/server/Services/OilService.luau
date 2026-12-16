--!strict
-- ALCH-1 (alchemia wariant B, owner 2026-12-15): weapon oils, brewed by Fabian the Distiller (Data/Recipes group
-- "oil"). Using an oil fills the oil slot beside the blessing (character.oil: family and Util/Clock expiry, real time
-- like the blessings, offline too) for Data/Blessings.OIL_DURATION: +OIL_VALUE % damage against monsters of that
-- family, given as the hook vs_<family> (CombatService.RegisterHookProvider), so it adds to the item lines, the
-- bestiary's bonus and FightSim's model like any other vs_ source. One oil at a time: a new one replaces the old.
-- Monsters only (the hook is read against a monster's family), so it does nothing in PvP or ranked matches.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Blessings = require(Shared.Data.Blessings)
local Bonuses = require(Shared.Data.Bonuses)
local Clock = require(Shared.Util.Clock)
local Items = require(Shared.Data.Items)
local Net = require(Shared.Net)
local Types = require(Shared.Types)

local OilService = {
	Name = "OilService",
	Deps = { "PlayerStateService", "InventoryService", "CharacterService", "CombatService" },
}

local CHECK_INTERVAL = 5

local PlayerStateService: any
local InventoryService: any
local CharacterService: any
local CombatService: any

-- The active oil as the hook reads it per hit: its vs_<family> id and expiry (rebuilt when the oil changes).
local active: { [Player]: { hook: string, expiresAt: number } } = {}

local function isOil(family: string): boolean
	for _, oil in Blessings.OILS do
		if oil.family == family then
			return true
		end
	end
	return false
end

local function refresh(player: Player)
	local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local oil = char and char.oil
	if oil and oil.expiresAt > Clock.now() then
		active[player] = { hook = Bonuses.familyLine("vs_", oil.family), expiresAt = oil.expiresAt }
	else
		active[player] = nil
	end
end

local function useOil(player: Player, index: number, item: Types.ItemInstance): (boolean, string?)
	local def = Items.get(item.id)
	local family = def and def.use and def.use.target
	if not family or not isOil(family) or not PlayerStateService.GetCharacter(player) then
		return false, "error.badRequest"
	end
	if InventoryService.ConsumeAt(player, index) == nil then
		return false, "error.badRequest"
	end
	PlayerStateService.Set(player, { "character", "oil" }, {
		family = family,
		expiresAt = Clock.now() + Blessings.OIL_DURATION,
	})
	refresh(player)
	Net.Fire(player, "Toast", "oil.used", { name = `#item:{item.id}:0` }, "success")
	return true, nil
end

-- Clears an expired oil from the save and tells the player.
local function expire(player: Player)
	local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if char and char.oil and char.oil.expiresAt <= Clock.now() then
		PlayerStateService.Set(player, { "character", "oil" }, nil)
		active[player] = nil
		Net.Fire(player, "Toast", "oil.expired", nil, "info")
	end
end

function OilService.CheckAll()
	for _, player in Players:GetPlayers() do
		if PlayerStateService.HasState(player) then
			expire(player)
		end
	end
end

function OilService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	InventoryService = registry.Get("InventoryService")
	CharacterService = registry.Get("CharacterService")
	CombatService = registry.Get("CombatService")
	InventoryService.UseHandlers.oil = useOil
end

function OilService.Start()
	CombatService.RegisterHookProvider(function(player: Player, id: string): number
		local oil = active[player]
		if oil and oil.hook == id and oil.expiresAt > Clock.now() then
			return Blessings.OIL_VALUE
		end
		return 0
	end)
	CharacterService.CharacterEntered:Connect(function(player: Player)
		expire(player)
		refresh(player)
	end)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		active[player] = nil
	end)
	Players.PlayerRemoving:Connect(function(player)
		active[player] = nil
	end)

	task.spawn(function()
		while true do
			task.wait(CHECK_INTERVAL)
			OilService.CheckAll()
		end
	end)
end

return OilService
