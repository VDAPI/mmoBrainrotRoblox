--!strict
-- Premium rules (DESIGN §21–22, DESIGN-17 §1), pure: the one purchase rule of the shop (`canBuy`, used by the shop
-- window and PremiumShopService), daily/weekly limits, tabs and sections of the shop window, cosmetic ownership and
-- equipping, receipt idempotency. S97: cosmetics earned in the game are not for sale, premium mounts (sold only while
-- their product is enabled; Data/Products.mounts). S121 (DESIGN-17 §2): passes (enabled, requires), the VIP
-- subscription, character slots 4-5 and saved looks (Garderoba+). S123 (DESIGN-17 §4): the price of the week
-- (Logic/WeeklyOffer.priceOf), free cosmetics (Logic/CosmeticRules), kinds without a slot (emote, title) and the
-- starter packs (once per account).

local AutoPotion = require("./AutoPotion")
local CharacterLook = require("./CharacterLook")
local Config = require("../Config")
local CosmeticRules = require("./CosmeticRules")
local Cosmetics = require("../Data/Cosmetics")
local Items = require("../Data/Items")
local Products = require("../Data/Products")
local Time = require("./Time")
local Types = require("../Types")
local WeeklyOffer = require("./WeeklyOffer")

local Premium = {}

-- Per-account shop counters (S120, account.shopLimits): purchases of each limited entry today and this week.
-- `day` is Time.dayNumber, `week` is Time.weekNumber (Monday 00:00 UTC, the same week as weekly quests, S98).
export type ShopLimits = { day: number, week: number, daily: { [string]: number }, weekly: { [string]: number } }

-- The pre-S120 counter (account.dailyLimits): Scrolls of Protection bought on `day`.
export type OldDailyLimits = { day: number, protectScrolls: number }

-- What the purchase rule reads from the account (the server passes AccountData, the window its replicated branches).
export type ShopAccount = {
	dragonShards: number,
	shopLimits: ShopLimits?,
	dailyLimits: OldDailyLimits?,
	-- S134d: Auto Potions (an account that owns it forever buys none of its entries again)
	autoPotion: AutoPotion.State?,
}

-- Tabs of the shop window in order (texts premium.tab.<id>).
Premium.TABS = table.freeze({ "currency", "passes", "items", "chests", "cosmetics", "mounts" })

local OLD_LIMIT_KEY = "scroll_protection"

function Premium.emptyLimits(): ShopLimits
	return { day = 0, week = 0, daily = {}, weekly = {} }
end

-- The counters for today and this week as a new table (the input is never changed).
function Premium.limitsOf(account: { shopLimits: ShopLimits?, dailyLimits: OldDailyLimits? }, now: number): ShopLimits
	local day = Time.dayNumber(now)
	local week = Time.weekNumber(now)
	local saved = account.shopLimits
	local daily: { [string]: number } = {}
	local weekly: { [string]: number } = {}
	if saved and saved.day == day and type(saved.daily) == "table" then
		daily = table.clone(saved.daily)
	end
	if saved and saved.week == week and type(saved.weekly) == "table" then
		weekly = table.clone(saved.weekly)
	end
	-- S120: reads the pre-S120 counter for the day of the update only; dailyLimits is never written again.
	local old = account.dailyLimits
	if daily[OLD_LIMIT_KEY] == nil and old and old.day == day and (old.protectScrolls or 0) > 0 then
		daily[OLD_LIMIT_KEY] = old.protectScrolls
	end
	return { day = day, week = week, daily = daily, weekly = weekly }
end

-- Bought today and this week of `entry`.
function Premium.usedOf(
	entry: Products.ShopEntry,
	account: { shopLimits: ShopLimits?, dailyLimits: OldDailyLimits? },
	now: number
): (number, number)
	local limits = Premium.limitsOf(account, now)
	return limits.daily[entry.key] or 0, limits.weekly[entry.key] or 0
end

-- 2026-12-23: slots of the biggest backpack the character wears or carries (0 without one).
function Premium.backpackOf(equipment: any, inventory: any): number
	local best = 0
	local function look(item: any)
		local def = if type(item) == "table" and type(item.id) == "string" then Items.get(item.id) else nil
		if def and def.category == "backpack" then
			best = math.max(best, def.capacity or 0)
		end
	end
	look(if type(equipment) == "table" then equipment.backpack else nil)
	if type(inventory) == "table" then
		for _, item in inventory do
			look(item)
		end
	end
	return best
end

-- The one purchase rule for Dragon Currency entries (shop window and server). The limit goes before the price: a
-- player who used up the limit learns that first.
-- `randomRestricted`: the player's PolicyService ArePaidRandomItemsRestricted (2026-12-09): no paid random items.
-- `backpack`: slots of the biggest backpack the active character has (Premium.backpackOf, 2026-12-23), nil = not checked.
function Premium.canBuy(
	entry: Products.ShopEntry?,
	account: ShopAccount,
	now: number,
	randomRestricted: boolean?,
	backpack: number?
): (boolean, string?)
	if entry == nil then
		return false, "error.badRequest"
	end
	if entry.unavailable == true then
		return false, "premium.error.soon"
	end
	if entry.random == true and randomRestricted == true then
		return false, "premium.error.randomRestricted"
	end
	if entry.dailyLimit or entry.weeklyLimit then
		local today, thisWeek = Premium.usedOf(entry, account, now)
		if entry.dailyLimit and today >= entry.dailyLimit then
			return false, "premium.error.dailyLimit"
		end
		if entry.weeklyLimit and thisWeek >= entry.weeklyLimit then
			return false, "premium.error.weeklyLimit"
		end
	end
	-- S134d: Auto Potions owned forever: none of its entries again (timed time would be wasted)
	if entry.kind == "autoPotion" then
		local ok, err = AutoPotion.canBuy(entry, account.autoPotion, now)
		if not ok then
			return false, err
		end
	end
	-- 2026-12-23: no backpack that gives nothing (the character has one as big or bigger)
	if entry.cat == "backpack" and backpack ~= nil then
		local def = if entry.itemId then Items.get(entry.itemId) else nil
		if def and (def.capacity or 0) <= backpack then
			return false, "premium.error.backpack"
		end
	end
	if (account.dragonShards or 0) < entry.price then
		return false, "premium.error.shards"
	end
	return true, nil
end

-- AUD-sklep (2026-12-15, audit sklep-robux P5): the honest label of a shop entry (texts premium.tag.<tag>): gold
-- packs, the smith's items (random results, daily limits) and everything else as comfort. Cosmetics are "look".
export type Tag = "gold" | "smith" | "comfort"
function Premium.tagOf(entry: Products.ShopEntry): Tag
	if entry.kind == "gold" then
		return "gold"
	elseif entry.random == true then
		return "smith"
	end
	return "comfort"
end

-- AUD-sklep (audit sklep-robux P6): a disabled button says when it comes back, the short reason under it says why.
-- Returns (button key?, note key?, args): nil button key = the price stays on the button.
function Premium.blockedText(
	entry: Products.ShopEntry,
	err: string?,
	account: ShopAccount,
	now: number
): (string?, string?, { [string]: any })
	if err == "premium.error.dailyLimit" or err == "premium.error.weeklyLimit" then
		local today, week = Premium.usedOf(entry, account, now)
		if err == "premium.error.dailyLimit" then
			return "premium.limit.tomorrow", "premium.note.daily", { used = today, max = entry.dailyLimit or today }
		end
		return "premium.limit.monday", "premium.note.weekly", { used = week, max = entry.weeklyLimit or week }
	elseif err == "premium.error.shards" then
		return nil, "premium.note.shards", { n = math.max(0, entry.price - (account.dragonShards or 0)) }
	elseif err == "premium.error.backpack" then
		return nil, "premium.note.backpack", {}
	elseif err == "premium.error.randomRestricted" then
		return "premium.unavailableHere", "premium.note.region", {}
	end
	return nil, nil, {}
end

-- The counters after one purchase of `entry` (an entry without limits returns limitsOf unchanged).
-- 2026-12-10: gold of a `gold` shop entry for a character of `level` (0 for other entries).
function Premium.goldOf(entry: Products.ShopEntry, level: number): number
	if entry.kind ~= "gold" or not entry.goldPerLevel then
		return 0
	end
	return math.floor(entry.goldPerLevel * math.max(1, level))
end

function Premium.countPurchase(
	entry: Products.ShopEntry,
	account: { shopLimits: ShopLimits?, dailyLimits: OldDailyLimits? },
	now: number
): ShopLimits
	local limits = Premium.limitsOf(account, now)
	if entry.dailyLimit then
		limits.daily[entry.key] = (limits.daily[entry.key] or 0) + 1
	end
	if entry.weeklyLimit then
		limits.weekly[entry.key] = (limits.weekly[entry.key] or 0) + 1
	end
	return limits
end

-- DESIGN-17 §1: the mounts tab exists only while a mount product is enabled (S97).
function Premium.visibleTabs(mountOffers: number): { string }
	local out: { string } = {}
	for _, id in Premium.TABS do
		if id ~= "mounts" or mountOffers > 0 then
			table.insert(out, id)
		end
	end
	return out
end

export type ShopSection = { cat: Products.ShopCat, entries: { Products.ShopEntry } }

-- Sections of the "Items" tab: Data/Products.shopCats in order, without empty ones.
function Premium.shopSections(): { ShopSection }
	local out: { ShopSection } = {}
	for _, cat: Products.ShopCat in Products.shopCats :: { Products.ShopCat } do
		local entries = Products.shopIn(cat)
		if #entries > 0 then
			table.insert(out, { cat = cat, entries = entries })
		end
	end
	return out
end

-- Passes shown in the shop, in list order (default Data/Products.passes).
-- S121 turns the lifetime VIP pass off with enabled = false; owners still see it as owned.
function Premium.shownPasses(owned: { [string]: boolean }, list: { Products.Pass }?): { Products.Pass }
	local out: { Products.Pass } = {}
	for _, pass in list or Products.passes do
		if (pass :: any).enabled ~= false or owned[pass.key] == true then
			table.insert(out, pass)
		end
	end
	return out
end

-- The buy button of a Robux product (DESIGN-17 §0.8): a configured id, or Studio (simulated purchase), can be bought;
-- id 0 on a live server shows "Soon" (MonetizationService refuses it with premium.error.notConfigured).
function Premium.robuxState(id: number, studio: boolean): "buy" | "soon"
	return if id ~= 0 or studio then "buy" else "soon"
end

-- S121: the subscription's buy button: an empty id on a live server shows "Soon" (refused with notConfigured).
function Premium.subscriptionState(sub: Products.Subscription, studio: boolean): "buy" | "soon"
	return if sub.subscriptionId ~= "" or studio then "buy" else "soon"
end

-- S121: whether a pass may be bought (server BuyPass and the shop window). A switched-off pass (VIP forever) answers
-- premium.error.soon like an unavailable shop entry; a missing `requires` answers premium.error.requires (the caller
-- adds { pass = "@premium.pass.<requires>" }).
function Premium.canBuyPass(key: string, owned: { [string]: boolean }): (boolean, string?)
	local pass = Products.getPass(key)
	if not pass then
		return false, "error.badRequest"
	end
	if pass.enabled == false then
		return false, "premium.error.soon"
	end
	if owned[key] == true then
		return false, "premium.error.owned"
	end
	if pass.requires ~= nil and owned[pass.requires] ~= true then
		return false, "premium.error.requires"
	end
	return true, nil
end

-- S121: whether the subscription `key` may be bought (`active` = the player has it now).
function Premium.canBuySubscription(key: string, active: boolean): (boolean, string?)
	local sub = Products.getSubscription(key)
	if not sub then
		return false, "error.badRequest"
	end
	if sub.enabled ~= true then
		return false, "premium.error.soon"
	end
	if active then
		return false, "premium.error.owned"
	end
	return true, nil
end

-- S121: whether a character may be CREATED on `slot` (playing or deleting one never needs the passes).
function Premium.slotOpen(slot: number, owned: { [string]: boolean }): boolean
	if slot ~= math.floor(slot) or slot < 1 or slot > Config.MaxCharacters then
		return false
	end
	if slot <= Config.FreeCharacters then
		return true
	end
	local needs = Products.SLOT_PASSES[slot]
	if needs == nil then
		return false
	end
	for _, key in needs do
		if owned[key] ~= true then
			return false
		end
	end
	return true
end

-- S121: the pass to buy next for a locked `slot` (the first missing one of SLOT_PASSES), nil when open or unknown.
function Premium.slotPass(slot: number, owned: { [string]: boolean }): string?
	local needs: { string } = Products.SLOT_PASSES[slot] or {}
	for _, key in needs do
		if owned[key] ~= true then
			return key
		end
	end
	return nil
end

-- S121: saved looks the account may use (Wardrobe+ or not).
function Premium.outfitSlots(owned: { [string]: boolean }): number
	return if owned.wardrobePlus == true then Products.OUTFITS_PLUS else Products.OUTFITS_FREE
end

-- S121: the current look as a saved look (shallow copies; the input is never shared).
-- S132: with `classId` the class outfit of that class and `sex` (CharacterLook.outfitBranch) goes in as
-- equipped.outfit and the look
-- remembers the class it was saved on (`class`, shown in the wardrobe); the face, skin and hair are not part of it.
function Premium.snapshotOutfit(
	cosmetics: {
		equipped: { [string]: string },
		classOutfits: { [string]: string }?,
		classOutfitsF: { [string]: string }?,
	},
	pets: { equipped: string? },
	classId: string?,
	sex: string?
): Types.Outfit
	local equipped: { [string]: string } = {}
	for kind, id in (if type(cosmetics.equipped) == "table" then cosmetics.equipped else {}) :: { [string]: string } do
		if kind ~= "pet" and type(id) == "string" then
			equipped[kind] = id
		end
	end
	local out: Types.Outfit =
		{ equipped = equipped, pet = if type(pets.equipped) == "string" then pets.equipped else nil }
	if type(classId) == "string" then
		local worn: any = (cosmetics :: any)[CharacterLook.outfitBranch(sex)]
		local saved = if type(worn) == "table" then worn[classId] else nil
		if type(saved) == "string" then
			equipped.outfit = saved
		end
		out.class = classId
	end
	return out
end

-- S121: what a saved look puts on: only the positions canEquip lets through (a kind of Cosmetics.kinds except "pet",
-- an existing cosmetic of that kind, owned), plus the pet when owned. Anything else is skipped quietly, so a look with
-- bad data never breaks the appearance.
function Premium.outfitLooks(
	outfit: any,
	owned: { [string]: boolean },
	petsOwned: { [string]: boolean }
): ({ [string]: string }, string?)
	local looks: { [string]: string } = {}
	local saved = if type(outfit) == "table" and type(outfit.equipped) == "table" then outfit.equipped else {}
	for kind, id in saved do
		if type(kind) == "string" and kind ~= "pet" and type(id) == "string" then
			if Premium.canEquip(kind, id, owned) then
				looks[kind] = id
			end
		end
	end
	local pet = if type(outfit) == "table" then outfit.pet else nil
	local petDef = if type(pet) == "string" then Cosmetics.get(pet) else nil
	local wearPet: string? = if petDef and petDef.kind == "pet" and petsOwned[petDef.id] == true then petDef.id else nil
	return looks, wearPet
end

-- S132: what a saved look puts on a character of `classId`: the slots of outfitLooks without the outfit (it never
-- lives in `equipped` since migration 9), the pet, and the outfit for cosmetics.classOutfits[classId] only when owned
-- and allowed for that class and `sex` (nil = the class outfit stays as it is). Here and not in
-- Logic/CharacterLook: that module
-- is required by this one (canEquip).
function Premium.applySet(
	set: any,
	classId: string,
	owned: { [string]: boolean },
	petsOwned: { [string]: boolean },
	sex: string?
): ({ [string]: string }, string?, string?)
	local looks, pet = Premium.outfitLooks(set, owned, petsOwned)
	local loose: any = looks
	loose.outfit = nil
	local saved = if type(set) == "table" and type(set.equipped) == "table" then set.equipped.outfit else nil
	local def = if type(saved) == "string" then Cosmetics.get(saved) else nil
	local outfit: string? = nil
	if def and CharacterLook.allowed(def, classId, sex) and CosmeticRules.ownsIn(def, owned) then
		outfit = def.id
	end
	return looks, pet, outfit
end

-- Percent more currency per Robux than `base` (default the smallest pack), rounded down.
function Premium.packBonus(pack: Products.ShardPack, base: Products.ShardPack?): number
	local b = base or Products.shardPacks[1]
	return math.floor((pack.shards / pack.robux) / (b.shards / b.robux) * 100 + 1e-9) - 100
end

-- The balance left after paying `price` (purchase confirmation and tooltips).
function Premium.balanceAfter(shards: number, price: number): number
	return shards - price
end

-- `now` (S123): the price of that moment (the offer of the week, Logic/WeeklyOffer.priceOf); without it the list
-- price. A free cosmetic is owned already; one earned in the game or in a starter pack (obtain) is not for sale, nor is
-- a hidden one (Data/Cosmetics `hidden`).
function Premium.canBuyCosmetic(
	id: string,
	owned: { [string]: boolean },
	shards: number,
	now: number?
): (boolean, string?)
	local def = Cosmetics.get(id)
	if not def then
		return false, "error.badRequest"
	end
	if CosmeticRules.ownsIn(def, owned) then
		return false, "premium.error.owned"
	end
	if def.obtain ~= nil or def.hidden == true then
		return false, "premium.error.notForSale"
	end
	local price = if now then WeeklyOffer.priceOf(id, now) or def.price else def.price
	if shards < price then
		return false, "premium.error.shards"
	end
	return true, nil
end

-- Equip check: nil id = take off the slot of `kind`. S123: emotes and titles have no slot (the wheel, SetTitle);
-- a free cosmetic counts as owned. S132: an outfit needs the class of the active character (`classId`; nil = no
-- character: error.wrongPhase) and must be shared or of that class, and cut for `sex` (CharacterLook.fitOf); other
-- kinds ignore both.
function Premium.canEquip(
	kind: string,
	id: string?,
	owned: { [string]: boolean },
	classId: string?,
	sex: string?
): (boolean, string?)
	if kind ~= "pet" and not table.find(CosmeticRules.SLOT_KINDS, kind) then
		return false, "error.badRequest"
	end
	if id == nil then
		return true, nil
	end
	local def = Cosmetics.get(id)
	if not def or def.kind ~= kind then
		return false, "error.badRequest"
	end
	if not CosmeticRules.ownsIn(def, owned) then
		return false, "premium.error.notOwned"
	end
	if kind == "outfit" then
		if classId == nil then
			return false, "error.wrongPhase"
		end
		if not CharacterLook.allowed(def, classId) then
			return false, "wardrobe.error.otherClass"
		elseif not CharacterLook.allowed(def, classId, sex) then
			return false, "wardrobe.error.otherBody"
		end
	end
	return true, nil
end

-- S123: whether the starter pack `key` may be bought (shop window and MonetizationService.buyProduct).
function Premium.canBuyPack(key: string, account: { packs: { [string]: boolean }? }): (boolean, string?)
	if not Products.getStarterPack(key) then
		return false, "error.badRequest"
	end
	local packs = account.packs
	if type(packs) == "table" and packs[key] == true then
		return false, "premium.error.owned"
	end
	return true, nil
end

-- S123: the shop shows a starter pack while it exists and is not bought.
function Premium.packVisible(key: string, account: { packs: { [string]: boolean }? }): boolean
	return (Premium.canBuyPack(key, account))
end

-- Premium mounts on sale (enabled) from `list` (default Data/Products.mounts). Empty while the owner has not decided.
function Premium.mountOffers(list: { Products.MountProduct }?): { Products.MountProduct }
	local out: { Products.MountProduct } = {}
	for _, entry in list or Products.mounts do
		if entry.enabled == true then
			table.insert(out, entry)
		end
	end
	return out
end

-- Whether `character` may buy the premium mount `key` (from `list`, default Data/Products.mounts).
function Premium.canBuyMount(
	key: string,
	character: { mounts: { owned: { [string]: any } }? }?,
	list: { Products.MountProduct }?
): (boolean, string?)
	local entry: Products.MountProduct? = nil
	for _, e in list or Products.mounts do
		if e.key == key then
			entry = e
		end
	end
	if not entry then
		return false, "error.badRequest"
	end
	if entry.enabled ~= true then
		return false, "premium.error.notOnSale"
	end
	if not character then
		return false, "error.wrongPhase"
	end
	local owned = character.mounts and character.mounts.owned
	if owned and owned[entry.mount] ~= nil then
		return false, "premium.error.owned"
	end
	return true, nil
end

-- Receipts already granted must answer PurchaseGranted again without granting twice.
function Premium.alreadyGranted(purchases: { [string]: number }, receiptId: string): boolean
	return purchases[receiptId] ~= nil
end

-- Drops receipts older than `keepSeconds` so the profile does not grow forever.
function Premium.pruneReceipts(purchases: { [string]: number }, now: number, keepSeconds: number): number
	local removed = 0
	for id, at in purchases do
		if now - at > keepSeconds then
			purchases[id] = nil
			removed += 1
		end
	end
	return removed
end

return Premium
