--!strict
-- NPC trade (DESIGN §9, §13, §18): buying from Data/Shops (price from ShopPrice / ItemValue.buyPrice), selling
-- any item to any trader for its value (S31: Logic/ItemValue, the same function the tooltip uses), the
-- healer's free restore in the city and the backpack merchant's "buy and equip".
-- Shop audit 2026-12-15 (Logic/ShopSell): the buyback list lives in the character (`buyback`: 20 items for 24 h, valuable
-- ones never pushed out by junk; survives relogs and the Arena) and a purchase is returned for the full price within
-- 5 minutes while unused and never worn (`bought`, "Refund"). "Sell junk" is a preview on the client that sells
-- through `Sell`.
-- Every operation validates the NPC distance and changes data in one step (ARCHITECTURE §10).

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)

local BackpackPages = require(Shared.Logic.BackpackPages)
local Inventory = require(Shared.Logic.Inventory)
local ItemRoll = require(Shared.Logic.ItemRoll)
local ItemValue = require(Shared.Logic.ItemValue)
local Items = require(Shared.Data.Items)
local Log = require(Shared.Util.Log)
local Net = require(Shared.Net)
local Npcs = require(Shared.Data.Npcs)
local PetProgress = require(Shared.Logic.PetProgress)
local Potions = require(Shared.Logic.Potions)
local Rarities = require(Shared.Data.Rarities)
local Rng = require(Shared.Logic.Rng)
local ShopPrice = require(Shared.Logic.ShopPrice)
local ShopSell = require(Shared.Logic.ShopSell)
local ShopStock = require(Shared.Logic.ShopStock)
local Shops = require(Shared.Data.Shops)
local Tidy = require(Shared.Logic.Tidy)
local Types = require(Shared.Types)
local Clock = require(Shared.Util.Clock)

local log = Log.new("ShopService")
local rng = Rng.new()

local ShopService = {
	Name = "ShopService",
	Deps = {
		"DataService", -- owner 2026-12-15: the account's daily shop counter (the Trainer's rusk)
		"PlayerStateService",
		"InventoryService",
		"NpcService",
		"ResourceService",
		"StatService",
	},
}

type ItemInstance = Types.ItemInstance

local DataService: any
local PlayerStateService: any
local InventoryService: any
local NpcService: any
local ResourceService: any
local StatService: any

local function character(player: Player): Types.CharacterData?
	return PlayerStateService.GetCharacter(player)
end

local function addGold(player: Player, delta: number)
	local balance = PlayerStateService.Update(player, { "character", "gold" }, function(gold: number)
		return math.max(0, gold + delta)
	end)
	Analytics.gold(player, delta, balance, "shop")
end

-- The character's buyback list without the entries older than 24 h.
local function liveBuyback(char: Types.CharacterData): { ShopSell.Sold }
	return ShopSell.live(char.buyback or {}, os.time(), Shops.BUYBACK_SECONDS)
end

-- Remembers a purchase for the 5-minute refund (the last REFUND_KEEP still in time).
local function rememberPurchase(player: Player, char: Types.CharacterData, item: ItemInstance, total: number)
	local list = ShopSell.live(char.bought or {}, os.time(), Shops.REFUND_SECONDS)
	table.insert(list, 1, { uid = item.uid, id = item.id, n = item.n, price = total, at = os.time() })
	while #list > Shops.REFUND_KEEP do
		table.remove(list)
	end
	PlayerStateService.Set(player, { "character", "bought" }, list)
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
	for _, candidate in ShopStock.at(shop, Clock.now()) do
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
	-- owner 2026-12-15: a daily limit per account (the Trainer's rusk), counted in account.pets.daily.bought
	local daily: PetProgress.Daily? = nil
	if entry.perDay then
		local data = DataService.GetData(player)
		if not data then
			return false, "error.wrongPhase"
		end
		daily = PetProgress.today(data.pets.daily, Clock.now())
		local left = entry.perDay - (daily :: PetProgress.Daily).bought
		if left <= 0 then
			return false, "shop.error.daily"
		end
		count = math.min(count, left)
	end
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
	rememberPurchase(player, char, item, total)
	if daily then
		daily.bought += count
		PlayerStateService.Set(player, { "account", "pets", "daily" }, daily)
	end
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

-- `batch` (the backpack's quick sale): the sold items become the latest batch (the backpack's "buy the batch back").
local function sell(player: Player, npcId: string, indices: { any }, batch: boolean?): (boolean, string?, number?)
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
	local now = os.time()
	local list = liveBuyback(char)
	if batch then
		for i, old in list do
			list[i] = { item = old.item, price = old.price, at = old.at }
		end
	end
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
				list = ShopSell.pushSold(
					list,
					{ item = item, price = price, at = now, batch = if batch then true else nil },
					Shops.BUYBACK_SIZE
				)
			end
		end
	end
	if sold == 0 then
		return false, "shop.error.nothing"
	end
	InventoryService.SetSlots(player, cleared)
	PlayerStateService.Set(player, { "character", "buyback" }, list)
	addGold(player, total)
	log:info("%s sold %d items for %d gold", player.Name, sold, total)
	return true, nil, total
end

-- Quick sell (S20, DESIGN §5.9; the backpack's "Porządki" menu): every unprotected equipment item up to `maxRarity`
-- (Logic/Tidy.sellPlan: locked, bound and named items stay); it lands in the buyback as one batch.
local function sellAll(player: Player, npcId: string, maxRarity: number): (boolean, string?, number?)
	local char = character(player)
	if not char then
		return false, "error.badRequest"
	end
	local plan = Tidy.sellPlan(char.inventory, tonumber(maxRarity) or Rarities.COMMON)
	if plan.count == 0 then
		return false, "shop.error.nothing"
	end
	return sell(player, npcId, plan.indices, true)
end

-- Buys the whole latest quick-sale batch back at once (only when all of it fits and is paid).
local function buyBackBatch(player: Player, npcId: string): (boolean, string?, number?)
	local char = character(player)
	if not char or not shopOf(npcId) then
		return false, "error.badRequest"
	end
	if not NpcService.Near(player, npcId) then
		return false, "npc.error.tooFar"
	end
	local list = liveBuyback(char)
	local items: { ItemInstance } = {}
	local keep: { ShopSell.Sold } = {}
	local total = 0
	for _, entry in list do
		if entry.batch then
			table.insert(items, entry.item)
			total += entry.price
		else
			table.insert(keep, entry)
		end
	end
	if #items == 0 then
		return false, "shop.error.nothing"
	end
	if char.gold < total then
		return false, "shop.error.gold"
	end
	if not InventoryService.CanFit(player, items) then
		return false, "inventory.full"
	end
	PlayerStateService.Set(player, { "character", "buyback" }, keep)
	addGold(player, -total)
	for _, item in items do
		InventoryService.AddItem(player, item)
	end
	return true, nil, #items
end

-- `uid` names the sold item (the list's order changes as it is pinned and pruned).
local function buyBack(player: Player, npcId: string, uid: string): (boolean, string?)
	local char = character(player)
	if not char or not shopOf(npcId) then
		return false, "error.badRequest"
	end
	local list = liveBuyback(char)
	local index: number? = nil
	for i, candidate in list do
		if candidate.item.uid == uid then
			index = i
		end
	end
	local entry = if index then list[index] else nil
	if not index or not entry then
		return false, "shop.error.expired"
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
	PlayerStateService.Set(player, { "character", "buyback" }, list)
	addGold(player, -entry.price)
	InventoryService.AddItem(player, entry.item)
	return true, nil
end

-- P8: returns a purchase of the last 5 minutes for what was paid (a single item by uid, unworn and unupgraded; a stack
-- by the bought amount still in the backpack). Nothing to gain: it only undoes the purchase.
local function refund(player: Player, npcId: string, uid: string): (boolean, string?)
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
	local list = ShopSell.live(char.bought or {}, os.time(), Shops.REFUND_SECONDS)
	local index: number? = nil
	for i, candidate in list do
		if candidate.uid == uid then
			index = i
		end
	end
	local entry = if index then list[index] else nil
	if not index or not entry then
		return false, "shop.error.expired"
	end
	local key = ShopSell.refundable(entry, char.inventory)
	if not key then
		return false, "shop.error.used"
	end
	local def = Items.get(entry.id)
	if def and def.maxStack > 1 then
		if InventoryService.Remove(player, entry.id, entry.n) < entry.n then
			return false, "shop.error.used"
		end
	else
		InventoryService.SetSlot(player, tonumber(key) :: number, nil)
	end
	table.remove(list, index)
	PlayerStateService.Set(player, { "character", "bought" }, list)
	addGold(player, entry.price)
	log:info("%s returned %s x%d for %d gold", player.Name, entry.id, entry.n, entry.price)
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
	local old = char.equipment.backpack
	-- audit 2026-12-15 (P4): only a bigger backpack than the worn one is sold (Logic/BackpackPages.offer)
	local oldDef = if old then Items.get(old.id) else nil
	local worn = if oldDef and oldDef.capacity then oldDef.capacity else Inventory.capacityOf(nil, false)
	if BackpackPages.offer(def, if old then old.id else nil, worn).state ~= "bigger" then
		return false, "backpacks.error.smaller"
	end
	local capacity = InventoryService.CapacityFor(player, itemId) -- S121: with Merchant's Pockets
	local needed = Inventory.used(char.inventory) + (if old then 1 else 0)
	if needed > capacity then
		return false, "equip.error.backpackFit"
	end
	addGold(player, -price)
	-- owner 2026-10-31: a backpack bought for gold is worn at once and never binds (Logic/Binding)
	local backpack = ItemRoll.makeStack(itemId, 1, InventoryService.NewUid())
	-- audit 2026-12-15 (P4): the items keep their places; only overflow (items above the new capacity) is packed
	if Inventory.lastIndex(char.inventory) > capacity then
		Inventory.compact(char.inventory, capacity)
	end
	PlayerStateService.Set(player, { "character", "equipment", "backpack" }, backpack)
	InventoryService.SyncAll(player)
	if old then
		InventoryService.AddItem(player, old) -- the first free slot
	end
	return true, nil
end

function ShopService.Init(registry)
	DataService = registry.Get("DataService")
	PlayerStateService = registry.Get("PlayerStateService")
	InventoryService = registry.Get("InventoryService")
	NpcService = registry.Get("NpcService")
	ResourceService = registry.Get("ResourceService")
	StatService = registry.Get("StatService")
end

function ShopService.Start()
	Net.Handle("Buy", buy)
	Net.Handle("BuySet", buySet)
	Net.Handle("Sell", function(player: Player, npcId: string, indices: { any })
		return sell(player, npcId, indices)
	end)
	Net.Handle("Buyback", buyBack)
	Net.Handle("Refund", refund)
	Net.Handle("SellAll", function(player: Player, npcId: string, maxRarity: number)
		return sellAll(player, npcId, maxRarity)
	end)
	Net.Handle("BuybackBatch", buyBackBatch)
	Net.Handle("HealMe", healMe)
	Net.Handle("BuyBackpack", buyBackpack)
end

return ShopService
