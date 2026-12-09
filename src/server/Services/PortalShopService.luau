--!strict
-- S160k (owner 2026-10-21, docs/DESIGN.md §13a): the Portal Master in the capital sells every teleport stone of the
-- game (Data/PortalShop). Owner 2026-12-08 (POPRAWKI1 #6): by the piece for gold or for Dragon Shards (the amount the
-- player typed), or one everlasting stone for shards; no free copies. Everything bought here binds on pickup (moves
-- through the deposit, never trades). Logic/PortalShop.canBuy is the only rule (the window uses it too); the server
-- checks the NPC's distance and the backpack, then pays, counts and gives in one step without yielding in between.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local Data = require(Shared.Data.PortalShop)
local Binding = require(Shared.Logic.Binding)
local ItemRoll = require(Shared.Logic.ItemRoll)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local PortalShop = require(Shared.Logic.PortalShop)
local Types = require(Shared.Types)

local log = Log.new("PortalShopService")

local PortalShopService = {
	Name = "PortalShopService",
	Deps = { "DataService", "PlayerStateService", "InventoryService", "NpcService" },
}

local DataService: any
local PlayerStateService: any
local InventoryService: any
local NpcService: any

local busy: { [Player]: boolean } = {}

-- (stone item id, "gold" | "piece" | "perm", amount of a purchase by the piece) -> (ok, err)
local function buy(player: Player, itemId: string, mode: string, n: number): (boolean, string?)
	local data: Types.AccountData? = DataService.GetData(player)
	local char = PlayerStateService.GetCharacter(player)
	if not data or not char then
		return false, "error.wrongPhase"
	end
	if not NpcService.Near(player, Data.NPC) then
		return false, "npc.error.tooFar"
	end
	if mode == "perm" then
		n = 1
	end
	local entry = Data.get(itemId)
	local ok, err = PortalShop.canBuy(entry, mode, n, { dragonShards = data.dragonShards, gold = char.gold })
	if not ok or not entry then
		return false, err
	end
	local price = PortalShop.price(entry, mode, n) :: number
	local give = if mode == "perm" then entry.permId else entry.itemId
	local item = ItemRoll.makeStack(give, n, InventoryService.NewUid())
	-- owner 2026-12-08: bound on pickup whatever it was paid with: the deposit takes it to another character of the
	-- account, a trade, the mail, the auction house and the guild vault never (Data/Binding "premium")
	Binding.apply(item, "premium")
	if not InventoryService.CanFit(player, { item }) then
		return false, "inventory.full"
	end
	-- Pay, count and give — no yields in between.
	if mode == "gold" then
		local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
			return math.max(0, gold - price)
		end)
		Analytics.gold(player, -price, balance, `portal_gold_{itemId}`)
	else
		local total = PlayerStateService.Update(player, { "account", "dragonShards" }, function(shards: number)
			return shards - price
		end)
		Analytics.shards(player, -price, total, `portal_{mode}_{itemId}`, true)
		Analytics.custom(player, "PremiumSpend_portal", price)
	end
	InventoryService.AddItem(player, item)
	DataService.Save(player)
	log:info("%s portal shop %s %s x%d for %d", player.Name, mode, itemId, n, price)
	return true, nil
end

function PortalShopService.Init(registry)
	DataService = registry.Get("DataService")
	PlayerStateService = registry.Get("PlayerStateService")
	InventoryService = registry.Get("InventoryService")
	NpcService = registry.Get("NpcService")
end

function PortalShopService.Start()
	Net.Handle("PortalShopBuy", function(player: Player, itemId: string, mode: string, n: number): (boolean, string?)
		if busy[player] then
			return false, "error.busy"
		end
		busy[player] = true
		local ok, result, err = pcall(buy, player, itemId, mode, n)
		busy[player] = nil
		if not ok then
			log:error("portal shop failed for %s: %s", player.Name, tostring(result))
			return false, "error.internal"
		end
		return result, err
	end)
	Players.PlayerRemoving:Connect(function(player)
		busy[player] = nil
	end)
end

return PortalShopService
