--!strict
-- NPC trade (DESIGN §9, §13, §18): buying from Data/Shops (price from ShopPrice / ItemValue.buyPrice), selling
-- any item to any trader for its value (S31: Logic/ItemValue, the same function the tooltip uses), buying back the last 10 sold items (session only, state branch `buyback`), the
-- healer's free restore in the city and the backpack merchant's "buy and equip".
-- Every operation validates the NPC distance and changes data in one step (ARCHITECTURE §10).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)

local Inventory = require(Shared.Logic.Inventory)
local ItemRoll = require(Shared.Logic.ItemRoll)
local ItemValue = require(Shared.Logic.ItemValue)
local Items = require(Shared.Data.Items)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local Npcs = require(Shared.Data.Npcs)
local Potions = require(Shared.Logic.Potions)
local Rarities = require(Shared.Data.Rarities)
local Rng = require(Shared.Logic.Rng)
local ShopPrice = require(Shared.Logic.ShopPrice)
local Shops = require(Shared.Data.Shops)
local Types = require(Shared.Types)

local log = Log.new("ShopService")
local rng = Rng.new()

local ShopService = {
	Name = "ShopService",
	Deps = {
		"PlayerStateService",
		"CharacterService",
		"InventoryService",
		"NpcService",
		"ResourceService",
		"StatService",
	},
}

type ItemInstance = Types.ItemInstance

local PlayerStateService: any
local CharacterService: any
local InventoryService: any
local NpcService: any
local ResourceService: any
local StatService: any

-- Last sold items per player (newest first): { item, price }.
local buyback: { [Player]: { { item: ItemInstance, price: number } } } = {}

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

local function addGold(player: Player, delta: number)
	local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return math.max(0, gold + delta)
	end)
	Analytics.gold(player, delta, balance, "shop")
end

local function publishBuyback(player: Player)
	local list = {}
	local entries: { { item: ItemInstance, price: number } } = buyback[player] or {}
	for _, entry in entries do
		table.insert(list, { item = entry.item, price = entry.price })
	end
	PlayerStateService.Set(player, { "buyback" }, list)
end

-- Unit price of a shop entry for this character (guild potion discount included).
function ShopService.Price(player: Player, entry: Shops.Entry, char: Types.CharacterData, shop: Shops.ShopDef?): number
	return ShopPrice.unit(entry, char.level, StatService.GetValue(player, "potionDiscount"), shop)
end

local function shopOf(npcId: string): Shops.ShopDef?
	local npc = Npcs.get(npcId)
	return if npc and npc.shop then Shops.get(npc.shop) else nil
end

-- `itemId` is the entry key (the item id, or "<item>:<element>" for mage weapons at the Mage's vendor).
local function buy(player: Player, npcId: string, itemId: string, n: number): (boolean, string?)
	local char = character(player)
	local shop = shopOf(npcId)
	if not char or not shop then
		return false, "error.badRequest"
	end
	if not NpcService.Near(player, npcId) then
		return false, "npc.error.tooFar"
	end
	local entry: Shops.Entry? = nil
	for _, candidate in shop.entries do
		if (candidate.key or candidate.item) == itemId then
			entry = candidate
		end
	end
	local def = entry and Items.get(entry.item)
	if not entry or not def then
		return false, "shop.error.notSold"
	end
	if not ShopPrice.offered(entry, char.class) then
		return false, "shop.error.unavailable"
	end
	-- S95: gear only for the classes that can wear it (before the level: "never" beats "not yet")
	if not ShopPrice.usableBy(entry, char.class) then
		return false, "shop.error.class"
	end
	-- S87: the entry's level or the potion's (Great 45, Mighty 70), the same expression as ShopWindow
	local required = math.max(entry.level or 1, Potions.requiredLevel(def))
	if char.level < required then
		return false, "shop.error.level"
	end
	local count = math.clamp(n, 1, def.maxStack)
	local total = ShopService.Price(player, entry, char, shop) * count
	if char.gold < total then
		return false, "shop.error.gold"
	end
	local item: ItemInstance
	if entry.ilvl and def.category == "equipment" then
		-- Fixed common equipment (class vendors): no bonuses, the entry's ilvl and element.
		item =
			ItemRoll.rollItem(entry.item, entry.ilvl, entry.rarity or Rarities.COMMON, rng, InventoryService.NewUid())
		item.el = entry.el
	else
		item = ItemRoll.makeStack(entry.item, count, InventoryService.NewUid())
	end
	if not InventoryService.CanFit(player, { item }) then
		return false, "inventory.full"
	end
	addGold(player, -total)
	InventoryService.AddItem(player, item)
	return true, nil
end

-- Shops 2026-12-15 (class vendors' "Buy upgrades"): one piece of each listed class-vendor entry (keys as in `buy`) in
-- one step: every entry passes the same checks as `buy`, the gold covers the sum and the backpack fits them all, or
-- nothing is bought. Returns the gold paid.
local function buySet(player: Player, npcId: string, keys: { any }): (boolean, string?, number?)
	local char = character(player)
	local shop = shopOf(npcId)
	if not char or not shop or not shop.class or #keys == 0 or #keys > #Shops.VENDOR_SLOTS then
		return false, "error.badRequest"
	end
	if not NpcService.Near(player, npcId) then
		return false, "npc.error.tooFar"
	end
	local seen: { [string]: boolean } = {}
	local picked: { Shops.Entry } = {}
	local total = 0
	for _, key in keys do
		if type(key) ~= "string" or seen[key] then
			return false, "error.badRequest"
		end
		seen[key] = true
		local entry: Shops.Entry? = nil
		for _, candidate in shop.entries do
			if (candidate.key or candidate.item) == key then
				entry = candidate
			end
		end
		local def = entry and Items.get(entry.item)
		if not entry or not def or not entry.ilvl or def.category ~= "equipment" then
			return false, "shop.error.notSold"
		end
		if not ShopPrice.usableBy(entry, char.class) then
			return false, "shop.error.class"
		end
		if char.level < (entry.level or 1) then
			return false, "shop.error.level"
		end
		total += ShopService.Price(player, entry, char, shop)
		table.insert(picked, entry)
	end
	if char.gold < total then
		return false, "shop.error.gold"
	end
	local items: { ItemInstance } = {}
	for _, entry in picked do
		local item = ItemRoll.rollItem(
			entry.item,
			entry.ilvl :: number,
			entry.rarity or Rarities.COMMON,
			rng,
			InventoryService.NewUid()
		)
		item.el = entry.el
		table.insert(items, item)
	end
	if not InventoryService.CanFit(player, items) then
		return false, "inventory.full"
	end
	addGold(player, -total)
	for _, item in items do
		InventoryService.AddItem(player, item)
	end
	return true, nil, total
end

local function sell(player: Player, npcId: string, indices: { any }): (boolean, string?, number?)
	if InventoryService.IsTradeLocked(player) then
		return false, "trade.error.locked"
	end
	local char = character(player)
	if not char or not shopOf(npcId) then
		return false, "error.badRequest"
	end
	if not NpcService.Near(player, npcId) then
		return false, "npc.error.tooFar"
	end
	local seen: { [number]: boolean } = {}
	local total = 0
	local sold = 0
	local list = buyback[player] or {}
	buyback[player] = list
	local cleared: { [number]: false } = {} -- S134f: one inventory sync for the whole sale
	for i, raw in indices do
		if i > 200 then
			break
		end
		local index = tonumber(raw)
		if index and index == math.floor(index) and not seen[index] then
			seen[index] = true
			local item = InventoryService.Get(player, index)
			if item and ItemValue.canSell(item) then
				local price = ItemValue.sellPrice(item)
				cleared[index] = false
				total += price
				sold += 1
				table.insert(list, 1, { item = item, price = price })
			end
		end
	end
	if sold == 0 then
		return false, "shop.error.nothing"
	end
	InventoryService.SetSlots(player, cleared)
	while #list > Shops.BUYBACK_SIZE do
		table.remove(list)
	end
	addGold(player, total)
	publishBuyback(player)
	log:info("%s sold %d items for %d gold", player.Name, sold, total)
	return true, nil, total
end

-- Quick sell (S20, DESIGN §5.9): every equipment item in the backpack up to `maxRarity` (S30: Common, or Common
-- and Unique; only rarities with `quickSell`), except locked, named and bound items. Equipped items are never in the backpack.
local function sellAll(player: Player, npcId: string, maxRarity: number): (boolean, string?, number?)
	local char = character(player)
	if not char then
		return false, "error.badRequest"
	end
	local limit = math.clamp(math.floor(tonumber(maxRarity) or 1), Rarities.COMMON, Rarities.UNIQUE)
	local indices = {}
	for key, item in char.inventory do
		local def = Items.get(item.id)
		if
			def
			and def.category == "equipment"
			and item.rarity <= limit
			and not item.locked
			and not item.bound
			and Rarities.get(item.rarity).quickSell
			and def.fixedBonuses == nil
		then
			table.insert(indices, tonumber(key))
		end
	end
	if #indices == 0 then
		return false, "shop.error.nothing"
	end
	return sell(player, npcId, indices)
end

local function buyBack(player: Player, npcId: string, index: number): (boolean, string?)
	local char = character(player)
	local list = buyback[player]
	local entry = list and list[index]
	if not char or not entry or not shopOf(npcId) then
		return false, "error.badRequest"
	end
	if not NpcService.Near(player, npcId) then
		return false, "npc.error.tooFar"
	end
	if char.gold < entry.price then
		return false, "shop.error.gold"
	end
	if not InventoryService.CanFit(player, { entry.item }) then
		return false, "inventory.full"
	end
	table.remove(list, index)
	addGold(player, -entry.price)
	InventoryService.AddItem(player, entry.item)
	publishBuyback(player)
	return true, nil
end

local function healMe(player: Player, npcId: string): (boolean, string?)
	local npc = Npcs.get(npcId)
	if not npc or not table.find(npc.services, "heal") then
		return false, "error.badRequest"
	end
	if not NpcService.Near(player, npcId) then
		return false, "npc.error.tooFar"
	end
	ResourceService.Restore(player)
	return true, nil
end

-- Backpack merchant: pays, equips the new backpack and puts the old one into the (bigger) backpack.
local function buyBackpack(player: Player, npcId: string, itemId: string): (boolean, string?)
	local char = character(player)
	local npc = Npcs.get(npcId)
	local def = Items.get(itemId)
	if not char or not npc or not table.find(npc.services, "backpacks") or not def or def.category ~= "backpack" then
		return false, "error.badRequest"
	end
	if not NpcService.Near(player, npcId) then
		return false, "npc.error.tooFar"
	end
	if char.level < def.level then
		return false, "shop.error.level"
	end
	if (def.buyPrice or 0) <= 0 then
		return false, "shop.error.notSold"
	end
	local price = ItemValue.buyPrice({ item = itemId })
	if char.gold < price then
		return false, "shop.error.gold"
	end
	local capacity = InventoryService.CapacityFor(player, itemId) -- S121: with Merchant's Pockets
	local old = char.equipment.backpack
	local needed = Inventory.used(char.inventory) + (if old then 1 else 0)
	if needed > capacity then
		return false, "equip.error.backpackFit"
	end
	addGold(player, -price)
	-- owner 2026-10-31: a backpack bought for gold is worn at once and never binds (Logic/Binding)
	local backpack = ItemRoll.makeStack(itemId, 1, InventoryService.NewUid())
	Inventory.compact(char.inventory, capacity)
	PlayerStateService.Set(player, { "character", "equipment", "backpack" }, backpack)
	InventoryService.SyncAll(player)
	if old then
		InventoryService.AddItem(player, old)
	end
	return true, nil
end

function ShopService.Init(registry)
	PlayerStateService = registry.Get("PlayerStateService")
	CharacterService = registry.Get("CharacterService")
	InventoryService = registry.Get("InventoryService")
	NpcService = registry.Get("NpcService")
	ResourceService = registry.Get("ResourceService")
	StatService = registry.Get("StatService")
end

function ShopService.Start()
	Net.Handle("Buy", buy)
	Net.Handle("BuySet", buySet)
	Net.Handle("SellAll", function(player: Player, npcId: string, maxRarity: number)
		return sellAll(player, npcId, maxRarity)
	end)
	Net.Handle("Sell", sell)
	Net.Handle("Buyback", buyBack)
	Net.Handle("HealMe", healMe)
	Net.Handle("BuyBackpack", buyBackpack)
	CharacterService.CharacterLeaving:Connect(function(player: Player)
		buyback[player] = nil
		if PlayerStateService.HasState(player) then
			PlayerStateService.Set(player, { "buyback" }, nil)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		buyback[player] = nil
	end)
end

return ShopService
