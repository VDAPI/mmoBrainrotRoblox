--!strict
-- The Master Angler (owner 2026-12-15, round lowienie-R01; Data/Rods, Logic/Angler): sells the port's rods and
-- upgrades any rod +0..+5, never failing. Upgrades belong to the character (character.angler.plus, rod id -> level);
-- a newly bought rod starts at half the best plus of a lower rod (Rods.CARRY). The Leviathan rod also needs the Master
-- rod at +5 and takes one legendary fish (a trophy, shoals only). Rods change only fishing and are never sold for
-- Robux or Dragon Shards.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared
local Analytics = require(script.Parent.Parent.Analytics)
local Angler = require(Shared.Logic.Angler)
local ItemRoll = require(Shared.Logic.ItemRoll)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local Npcs = require(Shared.Data.Npcs)
local Rods = require(Shared.Data.Rods)

local log = Log.new("AnglerService")

local AnglerService = {
	Name = "AnglerService",
	Deps = { "PlayerStateService", "InventoryService", "NpcService", "FishingService" },
}

local PlayerStateService: any
local InventoryService: any
local NpcService: any
local FishingService: any

local busy: { [Player]: boolean } = {}

local function nearAngler(player: Player, npcId: string): boolean
	local def = Npcs.get(npcId)
	return def ~= nil and table.find(def.services, "angler" :: any) ~= nil and NpcService.Near(player, npcId)
end

local function count(player: Player): (id: string) -> number
	return function(id: string): number
		return InventoryService.Count(player, id)
	end
end

local function owns(player: Player): (id: string) -> boolean
	return function(id: string): boolean
		return InventoryService.Count(player, id) > 0
	end
end

local function pay(player: Player, gold: number, what: string)
	local balance = PlayerStateService.Update(player, { "character", "gold" }, function(value: number)
		return math.max(0, value - gold)
	end)
	Analytics.gold(player, -gold, balance, what)
end

local function setPlus(player: Player, rodId: string, plus: number)
	PlayerStateService.Update(player, { "character", "angler" }, function(state: Angler.State?)
		local next: Angler.State = if state then table.clone(state) else {}
		local map = if next.plus then table.clone(next.plus) else {}
		map[rodId] = plus
		next.plus = map
		return next
	end)
end

local function buy(player: Player, npcId: string, rodId: string): (boolean, string?)
	local char = PlayerStateService.GetCharacter(player)
	if not char then
		return false, "error.wrongPhase"
	end
	if not nearAngler(player, npcId) then
		return false, "npc.error.tooFar"
	end
	local ok, err = Angler.canBuy(
		rodId,
		char.level,
		char.gold,
		char.angler,
		owns(player),
		(function(): number
			local id = Angler.trophyOf(count(player))
			return if id then 1 else 0
		end)()
	)
	if not ok then
		return false, err
	end
	local rod = Rods.get(rodId) :: Rods.Rod
	local item = ItemRoll.makeStack(rod.id, 1, InventoryService.NewUid())
	if not InventoryService.CanFit(player, { item }) then
		return false, "inventory.full"
	end
	-- pay, take the trophy, give: no yields in between
	pay(player, rod.price, `angler_rod_{rod.id}`)
	if rod.trophy then
		local trophy = Angler.trophyOf(count(player))
		if trophy then
			InventoryService.Remove(player, trophy, 1)
		end
	end
	InventoryService.AddItem(player, item)
	local carried = Angler.carriedPlus(char.angler, rod.id)
	if carried > Angler.plusOf(char.angler, rod.id) then
		setPlus(player, rod.id, carried)
	end
	log:info("%s bought %s (+%d carried)", player.Name, rod.id, carried)
	return true, nil
end

local function upgrade(player: Player, npcId: string, rodId: string): (boolean, string?, number?)
	local char = PlayerStateService.GetCharacter(player)
	if not char then
		return false, "error.wrongPhase"
	end
	if not nearAngler(player, npcId) then
		return false, "npc.error.tooFar"
	end
	local ok, err, cost = Angler.canUpgrade(rodId, char.angler, char.gold, owns(player), count(player))
	if not ok or not cost then
		return false, err
	end
	local plus = Angler.plusOf(char.angler, rodId) + 1
	pay(player, cost.gold, `angler_up_{rodId}`)
	InventoryService.Remove(player, cost.fish, cost.n)
	setPlus(player, rodId, plus)
	-- the rod in the hand: its new numbers (range) on the character
	if FishingService.Held(player) == rodId then
		local model = player.Character
		local stats = Angler.stats(rodId, plus)
		if model and stats then
			model:SetAttribute("RodRange", stats.range)
		end
	end
	log:info("%s upgraded %s to +%d", player.Name, rodId, plus)
	return true, nil, plus
end

local function guarded<A...>(fn: (Player, A...) -> (boolean, string?, any)): (Player, A...) -> (boolean, string?, any)
	return function(player: Player, ...: A...): (boolean, string?, any)
		if busy[player] then
			return false, "error.busy"
		end
		busy[player] = true
		local ok, a, b, c = pcall(fn, player, ...)
		busy[player] = nil
		if not ok then
			log:warn("angler call failed for %s: %s", player.Name, tostring(a))
			return false, "error.internal"
		end
		return a, b, c
	end
end

function AnglerService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	InventoryService = registry.Get("InventoryService")
	NpcService = registry.Get("NpcService")
	FishingService = registry.Get("FishingService")
end

function AnglerService.Start()
	Net.Handle("AnglerBuy", guarded(buy))
	Net.Handle("AnglerUpgrade", guarded(upgrade))
	game:GetService("Players").PlayerRemoving:Connect(function(player)
		busy[player] = nil
	end)
end

return AnglerService
