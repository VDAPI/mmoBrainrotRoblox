--!strict
-- Premium shop for Dragon Shards (DESIGN §21, DESIGN-17 §1): scrolls with daily/weekly limits from Data/Products,
-- renaming the active character (NameService: filter + unique reservation) and cosmetics/pets (owned by the account).
-- S120: every shop entry goes through Logic/Premium.canBuy (the same rule as the shop window) and the limit counters
-- of account.shopLimits. Every purchase checks, pays and counts in one step without yielding between the check and
-- the change; renaming yields for the name store and checks again afterwards.
-- S122 (DESIGN-17 §3): item entries give `n` items (Elixir of Wholeness packs, bound from creation through
-- ItemRoll.makeStack); `lure` entries add real time to account.lure (Logic/Lure.extend, buying switches it on).
-- S134d: `autoPotion` entries add real time or mark the account forever (Logic/AutoPotion.extend), `autoGrind` entries
-- add seconds to the Auto Hunt bank (Logic/AutoGrind.add).
-- S123 (DESIGN-17 §4): a cosmetic costs Logic/WeeklyOffer.priceOf at Util/Clock.now() (the offer of the week, the
-- same clock as the window, /time moves both); a client that saw another price (the week changed in between) is
-- refused with premium.error.priceChanged before anything is paid. Starter packs: the grant handlers of
-- MonetizationService (Developer Products, once per account in account.packs): shards, the pack's cosmetics
-- (CosmeticService.Grant) and passes in the profile (MonetizationService.GrantProfilePass), without yielding. A pack
-- bought twice (two Roblox prompts racing) adds the shards only.
-- 2026-12-25: chests (Data/Chests, Logic/Chests): PremiumChest checks the list of outcomes the client showed (its
-- signature) against today's, pays, draws one outcome and gives it in one step (`give`, shared with the ordinary
-- purchases of the same goods).
-- S131: analytics. The economy event keeps the entry key / cosmetic id as the SKU; the custom event name is bounded:
-- "PremiumSpend_<shop cat>" or "PremiumSpend_cosmetic_<kind>" (Roblox counts unique names). The shop funnel
-- (src/server/PremiumFunnel) gets "prompt" after the server check and "granted" after the purchase.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.Shared

local Analytics = require(script.Parent.Parent.Analytics)
local AutoGrind = require(Shared.Logic.AutoGrind)
local AutoPotion = require(Shared.Logic.AutoPotion)
local CharacterLook = require(ReplicatedStorage.Shared.Logic.CharacterLook)
local ChestLogic = require(Shared.Logic.Chests)
local Chests = require(Shared.Data.Chests)
local Clock = require(Shared.Util.Clock)
local CosmeticLook = require(Shared.Util.CosmeticLook)
local Cosmetics = require(Shared.Data.Cosmetics)
local Binding = require(Shared.Logic.Binding)
local ItemRoll = require(Shared.Logic.ItemRoll)
local Log = require(Shared.Util.Log)
local Lure = require(Shared.Logic.Lure)
local PaidGold = require(Shared.Logic.PaidGold)
local Net = require(Shared.Net)
local Premium = require(Shared.Logic.Premium)
local PremiumFunnel = require(script.Parent.Parent.PremiumFunnel)
local Products = require(Shared.Data.Products)
local Rng = require(Shared.Logic.Rng)
local Types = require(Shared.Types)
local WeeklyOffer = require(Shared.Logic.WeeklyOffer)

local log = Log.new("PremiumShopService")

local PremiumShopService = {
	Name = "PremiumShopService",
	-- S123: MonetizationService (starter pack handlers, passes in the profile), CosmeticService (Grant)
	Deps = {
		"DataService",
		"PlayerStateService",
		"InventoryService",
		"NameService",
		"MonetizationService",
		"CosmeticService",
		"PlayerPolicyService",
	},
}

local DataService: any
local PlayerStateService: any
local InventoryService: any
local NameService: any
local PlayerPolicyService: any
local MonetizationService: any
local CosmeticService: any

local busy: { [Player]: boolean } = {}
-- the draws of the chests: seeded from the engine's own generator, not from the clock
local chestRng = Rng.new(Random.new():NextInteger(1, 2 ^ 31))

local function account(player: Player): Types.AccountData?
	return DataService.GetData(player)
end

-- `sku` = the entry key or cosmetic id (economy SKU), `group` = a bounded name part (shop cat, cosmetic_<kind>).
local function spend(player: Player, price: number, sku: string, group: string)
	local total = PlayerStateService.Update(player, { "account", "dragonShards" }, function(shards: number)
		return shards - price
	end)
	Analytics.shards(player, -price, total, sku, true)
	Analytics.custom(player, "PremiumSpend_" .. group, price)
	PremiumFunnel.step(player, "shop", "granted")
end

-- S120: the limit counters after a purchase, in the same step as the payment (only entries with a limit write).
local function countLimit(player: Player, entry: Products.ShopEntry, data: Types.AccountData, now: number)
	if entry.dailyLimit or entry.weeklyLimit then
		PlayerStateService.Set(player, { "account", "shopLimits" }, Premium.countPurchase(entry, data, now))
	end
end

-- What a shop entry gives, without payment, limits, toast or save (an ordinary purchase and a chest). The caller made
-- sure that the character is there and that an item fits. AUD-sklep (2026-12-15, Data/Binding "shop"): every item bought
-- here binds on pickup, for good.
local function shopItem(entry: Products.ShopEntry): Types.ItemInstance
	return Binding.apply(ItemRoll.makeStack(entry.itemId :: string, entry.n or 1, InventoryService.NewUid()), "shop")
end

local give: { [string]: (player: Player, data: Types.AccountData, entry: Products.ShopEntry, now: number) -> any } = {
	item = function(player, _data, entry)
		InventoryService.AddItem(player, shopItem(entry))
		return nil
	end,
	lure = function(player, data, entry, now)
		local fresh = Lure.extend(data.lure, entry.seconds or 0, now)
		PlayerStateService.Set(player, { "account", "lure" }, fresh)
		return fresh
	end,
	autoPotion = function(player, data, entry, now)
		local fresh = AutoPotion.extend(data.autoPotion, entry.seconds or 0, now, entry.permanent)
		PlayerStateService.Set(player, { "account", "autoPotion" }, fresh)
		return fresh
	end,
	autoGrind = function(player, data, entry)
		local fresh = AutoGrind.add(data.autoGrind, entry.seconds or 0)
		PlayerStateService.Set(player, { "account", "autoGrind" }, fresh)
		return fresh
	end,
	gold = function(player, _data, entry)
		local gold = Premium.goldOf(entry, PlayerStateService.GetCharacter(player).level)
		local balance = PlayerStateService.Update(player, { "character", "gold" }, function(value: number?)
			return (value or 0) + gold
		end)
		-- AUD-sklep (2026-12-15): bought gold never goes to another player where paid trading is not allowed
		PlayerStateService.Update(player, { "character", "paidGold" }, function(value: number?)
			return PaidGold.add(value, gold)
		end)
		Analytics.gold(player, gold, balance, "premium_" .. entry.key)
		return gold
	end,
}

-- A bought cosmetic, from a card or a chest. Not CosmeticService.Grant: that one counts as earned in the game (achievements).
local function own(player: Player, def: Cosmetics.Def)
	PlayerStateService.Set(
		player,
		{ "account", if def.kind == "pet" then "pets" else "cosmetics", "owned", def.id },
		true
	)
	CosmeticService.OwnedChanged(player, def.id)
end

local function buyItem(player: Player, key: string): (boolean, string?)
	local data = account(player)
	local entry = Products.getShop(key)
	if not data or not entry or entry.kind ~= "item" or not entry.itemId then
		return false, "error.badRequest"
	end
	local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local now = os.time()
	local owned = Premium.backpackOf(char.equipment, char.inventory)
	local ok, err = Premium.canBuy(entry, data, now, PlayerPolicyService.PaidRandomRestricted(player), owned)
	if not ok then
		return false, err
	end
	if not InventoryService.CanFit(player, { shopItem(entry) }) then
		return false, "inventory.full"
	end
	PremiumFunnel.step(player, "shop", "prompt")
	spend(player, entry.price, key, entry.cat)
	countLimit(player, entry, data, now)
	give.item(player, data, entry, now)
	DataService.Save(player)
	return true, nil
end

-- S122: Cloak of Luring time (account, no character needed); checked, paid and added in one step.
local function buyLure(player: Player, key: string): (boolean, string?)
	local data = account(player)
	local entry = Products.getShop(key)
	if not data or not entry or entry.kind ~= "lure" or not entry.seconds or entry.seconds <= 0 then
		return false, "error.badRequest"
	end
	local now = os.time()
	local ok, err = Premium.canBuy(entry, data, now)
	if not ok then
		return false, err
	end
	PremiumFunnel.step(player, "shop", "prompt")
	spend(player, entry.price, key, entry.cat)
	countLimit(player, entry, data, now)
	local fresh = give.lure(player, data, entry, now)
	DataService.Save(player)
	local addedKey, addedArgs = Lure.timeKey(entry.seconds)
	local leftKey, leftArgs = Lure.timeKey(Lure.left(fresh, now))
	Net.Fire(player, "Toast", "lure.added", {
		time = { key = addedKey, args = addedArgs },
		left = { key = leftKey, args = leftArgs },
	}, "success")
	return true, nil
end

-- S134d: Auto Potions, timed (real time, adds up) or forever (once; Premium.canBuy refuses everything after it).
local function buyAutoPotion(player: Player, key: string): (boolean, string?)
	local data = account(player)
	local entry = Products.getShop(key)
	if not data or not entry or entry.kind ~= "autoPotion" then
		return false, "error.badRequest"
	end
	if entry.permanent ~= true and (not entry.seconds or entry.seconds <= 0) then
		return false, "error.badRequest"
	end
	local now = os.time()
	local ok, err = Premium.canBuy(entry, data, now)
	if not ok then
		return false, err
	end
	PremiumFunnel.step(player, "shop", "prompt")
	spend(player, entry.price, key, entry.cat)
	countLimit(player, entry, data, now)
	local fresh = give.autoPotion(player, data, entry, now)
	DataService.Save(player)
	if fresh.permanent then
		Net.Fire(player, "Toast", "autoPotion.addedPerm", nil, "success")
	else
		local addedKey, addedArgs = Lure.timeKey(entry.seconds or 0)
		local leftKey, leftArgs = Lure.timeKey(AutoPotion.left(fresh, now))
		Net.Fire(player, "Toast", "autoPotion.added", {
			time = { key = addedKey, args = addedArgs },
			left = { key = leftKey, args = leftArgs },
		}, "success")
	end
	return true, nil
end

-- S134d: Auto Hunt seconds into the bank (spent only while hunting, Logic/AutoGrind).
local function buyAutoGrind(player: Player, key: string): (boolean, string?)
	local data = account(player)
	local entry = Products.getShop(key)
	if not data or not entry or entry.kind ~= "autoGrind" or not entry.seconds or entry.seconds <= 0 then
		return false, "error.badRequest"
	end
	local now = os.time()
	local ok, err = Premium.canBuy(entry, data, now)
	if not ok then
		return false, err
	end
	PremiumFunnel.step(player, "shop", "prompt")
	spend(player, entry.price, key, entry.cat)
	countLimit(player, entry, data, now)
	local fresh = give.autoGrind(player, data, entry, now)
	DataService.Save(player)
	local addedKey, addedArgs = Lure.timeKey(entry.seconds)
	local leftKey, leftArgs = Lure.timeKey(fresh.bank)
	Net.Fire(player, "Toast", "autoGrind.added", {
		time = { key = addedKey, args = addedArgs },
		left = { key = leftKey, args = leftArgs },
	}, "success")
	return true, nil
end

-- 2026-12-10: a gold pack: goldPerLevel x the active character's level, checked, paid and given in one step.
local function buyGold(player: Player, key: string): (boolean, string?)
	local data = account(player)
	local entry = Products.getShop(key)
	if not data or not entry or entry.kind ~= "gold" then
		return false, "error.badRequest"
	end
	local char = PlayerStateService.GetCharacter(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local now = os.time()
	local ok, err = Premium.canBuy(entry, data, now)
	if not ok then
		return false, err
	end
	if Premium.goldOf(entry, char.level) <= 0 then
		return false, "error.badRequest"
	end
	PremiumFunnel.step(player, "shop", "prompt")
	spend(player, entry.price, key, entry.cat)
	countLimit(player, entry, data, now)
	local gold = give.gold(player, data, entry, now)
	DataService.Save(player)
	Net.Fire(player, "Toast", "premium.gold.added", { gold = gold }, "success")
	return true, nil
end

-- PremiumBuy: one remote for every shop entry, split by the entry's kind.
local function buy(player: Player, key: string): (boolean, string?)
	local entry = Products.getShop(key)
	if entry and entry.kind == "lure" then
		return buyLure(player, key)
	elseif entry and entry.kind == "autoPotion" then
		return buyAutoPotion(player, key)
	elseif entry and entry.kind == "autoGrind" then
		return buyAutoGrind(player, key)
	elseif entry and entry.kind == "gold" then
		return buyGold(player, key)
	end
	return buyItem(player, key)
end

-- PremiumChest: opens a chest. `shown` = the signature of the outcomes the window listed; when they changed since (a
-- cosmetic bought in another window, another character) nothing is paid and the window shows the new odds. Returns the
-- drawn outcome's id as the third value. Never yields between the check and the reward.
local function openChest(player: Player, key: string, shown: number): (boolean, string?, string?)
	local data = account(player)
	local chest = Chests.get(key)
	if not data or not chest then
		return false, "error.badRequest"
	end
	local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	if not char then
		return false, "error.wrongPhase"
	end
	local now = os.time()
	local list = ChestLogic.outcomes(chest, {
		classId = char.class,
		sex = CharacterLook.fitOf(char.look),
		owned = data.cosmetics.owned,
		pets = data.pets.owned,
		mounts = char.mounts.owned,
		autoPotionForever = data.autoPotion ~= nil and data.autoPotion.permanent == true,
		offered = CosmeticLook.offered,
	})
	local ok, err = ChestLogic.canBuy(chest, data, now, PlayerPolicyService.PaidRandomRestricted(player), list)
	if not ok then
		return false, err
	end
	if ChestLogic.signature(list) ~= shown then
		return false, "premium.error.oddsChanged"
	end
	-- room for whichever item may come, so the draw never fails after the payment
	for _, each in list do
		local goods = if each.kind == "shop" then Products.getShop(each.id) else nil
		if goods and goods.kind == "item" and not InventoryService.CanFit(player, { shopItem(goods) }) then
			return false, "inventory.full"
		end
	end
	local outcome = ChestLogic.pick(list, chestRng:next())
	if not outcome then
		return false, "error.internal"
	end
	local entry = ChestLogic.entryOf(chest)
	PremiumFunnel.step(player, "shop", "prompt")
	spend(player, chest.price, key, entry.cat)
	countLimit(player, entry, data, now)
	if outcome.kind == "cosmetic" then
		own(player, Cosmetics.get(outcome.id) :: Cosmetics.Def)
	else
		local goods = Products.getShop(outcome.id) :: Products.ShopEntry
		give[goods.kind](player, data, goods, now)
	end
	Analytics.custom(player, "ChestTier_" .. key, outcome.tier)
	DataService.Save(player)
	return true, nil, outcome.id
end

-- S123: `expected` = the price the client showed; another price on the server (a new week) refuses without paying.
local function buyCosmetic(player: Player, id: string, expected: number?): (boolean, string?)
	local data = account(player)
	local def = Cosmetics.get(id)
	if not data or not def then
		return false, "error.badRequest"
	end
	local now = Clock.now()
	local price = WeeklyOffer.priceOf(id, now) or def.price
	if expected ~= nil and expected ~= price then
		return false, "premium.error.priceChanged"
	end
	local owned = if def.kind == "pet" then data.pets.owned else data.cosmetics.owned
	-- 2026-12-22: a worn light whose model is not in this place would be paid for and never seen
	if not CosmeticLook.offered(def) then
		return false, "premium.error.notForSale"
	end
	local ok, err = Premium.canBuyCosmetic(id, owned, data.dragonShards, now)
	if not ok then
		return false, err
	end
	local refusal = CosmeticService.DyeRefusal(player, id)
	if refusal then
		return false, refusal
	end
	PremiumFunnel.step(player, "shop", "prompt")
	spend(player, price, id, `cosmetic_{def.kind}`)
	own(player, def)
	DataService.Save(player)
	if WeeklyOffer.inOffer(id, now) then
		Analytics.custom(player, "WeeklyOffer", price)
	end
	return true, nil
end

-- S123: grants a starter pack (the MonetizationService handler; the receipt and the save are its job). False = the
-- profile is not ready (the receipt waits). Never yields.
local function grantPack(player: Player, pack: Products.StarterPack): boolean
	local data = account(player)
	if not data then
		return false
	end
	local total = PlayerStateService.Update(player, { "account", "dragonShards" }, function(shards: number)
		return shards + pack.shards
	end)
	Analytics.shards(player, pack.shards, total, pack.key) -- "starter_<name>" (the key)
	if data.packs[pack.key] == true then
		-- bought twice (two prompts racing): paid for, so the shards stay; the rest only once
		Net.Fire(player, "Toast", "premium.pack.duplicate", nil, "info")
		Analytics.custom(player, "StarterPackDuplicate", pack.robux)
		return true
	end
	for _, id in pack.cosmetics do
		CosmeticService.Grant(player, id)
	end
	for _, passKey in pack.passes do
		MonetizationService.GrantProfilePass(player, passKey)
	end
	PlayerStateService.Set(player, { "account", "packs", pack.key }, true)
	Net.Fire(player, "Toast", "premium.pack.granted", { pack = `@premium.pack.{pack.key}` }, "success")
	return true
end

-- S123 (admin /pack grant): the pack without Robux (any server; the admin's own test). Saves.
function PremiumShopService.GrantPack(player: Player, key: string): boolean
	local pack = Products.getStarterPack(key)
	if not pack or not grantPack(player, pack) then
		return false
	end
	DataService.Save(player)
	return true
end

-- S123 (admin /pack reset): forgets the purchase and takes back the passes the pack granted (its cosmetics and shards
-- stay).
function PremiumShopService.ResetPack(player: Player, key: string): boolean
	local pack = Products.getStarterPack(key)
	if not pack or not account(player) then
		return false
	end
	PlayerStateService.Set(player, { "account", "packs", key }, nil)
	for _, passKey in pack.passes do
		MonetizationService.RevokeProfilePass(player, passKey)
	end
	DataService.Save(player)
	return true
end

local function rename(player: Player, newName: string): (boolean, string?)
	local data = account(player)
	local char: Types.CharacterData? = PlayerStateService.GetCharacter(player)
	local entry = Products.getShop("rename")
	if not data or not char or not entry then
		return false, "error.wrongPhase"
	end
	if newName == char.name then
		return false, "premium.error.sameName"
	end
	local canBuy, buyErr = Premium.canBuy(entry, data, os.time())
	if not canBuy then
		return false, buyErr
	end
	local valid, err = NameService.Validate(player, newName)
	if not valid then
		return false, err
	end
	local ownerKey = NameService.OwnerKey(player.UserId, char.id)
	local reserved, reserveErr = NameService.Reserve(newName, ownerKey)
	if not reserved then
		return false, reserveErr
	end
	-- Yielded: make sure the same character is active and can still pay.
	local now = os.time()
	local fresh = account(player)
	if not fresh or PlayerStateService.GetCharacter(player) ~= char then
		NameService.Release(newName, ownerKey)
		return false, "error.wrongPhase"
	end
	local stillOk, stillErr = Premium.canBuy(entry, fresh, now)
	if not stillOk then
		NameService.Release(newName, ownerKey)
		return false, stillErr
	end
	local oldName = char.name
	PremiumFunnel.step(player, "shop", "prompt")
	spend(player, entry.price, "rename", entry.cat)
	countLimit(player, entry, fresh, now)
	PlayerStateService.Set(player, { "character", "name" }, newName)
	local slot = PlayerStateService.Get(player, { "session", "slot" })
	if slot then
		PlayerStateService.Set(player, { "slots", tostring(slot), "name" }, newName)
	end
	if player.Character then
		player.Character:SetAttribute("CharName", newName)
	end
	DataService.Save(player)
	task.spawn(NameService.Release, oldName, ownerKey)
	log:info("%s renamed '%s' to '%s'", player.Name, oldName, newName)
	return true, nil
end

-- S123: a second, optional argument (PremiumBuyCosmetic's expected price).
-- 2026-12-25: a third result (the outcome of a chest).
local function locked(
	fn: (Player, string, any) -> (boolean, string?, any)
): (Player, string, any) -> (boolean, string?, any)
	return function(player: Player, arg: string, arg2: any)
		if busy[player] then
			return false, "error.busy"
		end
		busy[player] = true
		local ok, result, err, extra = pcall(fn, player, arg, arg2)
		busy[player] = nil
		if not ok then
			log:error("premium request failed for %s: %s", player.Name, tostring(result))
			return false, "error.internal"
		end
		return result, err, extra
	end
end

function PremiumShopService.Init(registry)
	DataService = registry.Get("DataService")
	PlayerStateService = registry.Get("PlayerStateService")
	InventoryService = registry.Get("InventoryService")
	NameService = registry.Get("NameService")
	PlayerPolicyService = registry.Get("PlayerPolicyService")
	MonetizationService = registry.Get("MonetizationService")
	CosmeticService = registry.Get("CosmeticService")
end

function PremiumShopService.Start()
	Net.Handle("PremiumBuy", locked(buy))
	Net.Handle("PremiumBuyCosmetic", locked(buyCosmetic))
	Net.Handle("PremiumChest", locked(openChest))
	Net.Handle("PremiumRename", locked(rename))
	-- S123: starter packs (Developer Products) granted through MonetizationService's receipts
	for _, pack in Products.starterPacks do
		MonetizationService.RegisterProduct(pack.key, function(player: Player): boolean
			return grantPack(player, pack)
		end)
	end
	Players.PlayerRemoving:Connect(function(player)
		busy[player] = nil
	end)
end

return PremiumShopService
