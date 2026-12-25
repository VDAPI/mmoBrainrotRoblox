--!strict
-- Chests of the Dragon Shop (Data/Chests), pure: what a given player can draw and how likely each thing is, the purchase
-- rule and the draw. The window and the server call the same `outcomes`, so the odds on the screen are the odds of the
-- draw; `signature` of the list goes with the purchase and the server refuses it when the list changed meanwhile.
-- Roblox's rules for paid random items kept here: a reward the player could not use is never in the list (an owned
-- cosmetic, another class's or sex's outfit, a look of a mount they do not have, Auto Potions time for who has it forever), and a
-- chest worth less than its price on average for this player is not sold to them.

local CharacterLook = require("./CharacterLook")
local Chests = require("../Data/Chests")
local CosmeticRules = require("./CosmeticRules")
local Cosmetics = require("../Data/Cosmetics")
local Premium = require("./Premium")
local Products = require("../Data/Products")
local Rng = require("./Rng")

local ChestLogic = {}

-- Shop entries a chest may give, by kind (the server has a grant for each).
ChestLogic.SHOP_KINDS =
	table.freeze({ item = true, gold = true, lure = true, autoPotion = true, autoGrind = true }) :: { [string]: boolean }

export type Context = {
	classId: string?, -- the active character's class
	sex: string?, -- CharacterLook.fitOf its look
	owned: { [string]: boolean }, -- account.cosmetics.owned
	pets: { [string]: boolean }, -- account.pets.owned
	mounts: { [string]: any }, -- the active character's mounts
	autoPotionForever: boolean,
	offered: (def: Cosmetics.Def) -> boolean, -- Util/CosmeticLook.offered (needs the place)
}

export type Outcome = {
	id: string, -- a shop entry's key or a cosmetic's id
	kind: "shop" | "cosmetic",
	group: string,
	tier: number,
	chance: number, -- 0..1
}

-- Whether the player could use the cosmetic and does not have it yet.
function ChestLogic.usable(def: Cosmetics.Def, ctx: Context): boolean
	if def.price <= 0 or def.obtain ~= nil or def.hidden == true or not ctx.offered(def) then
		return false
	end
	if CosmeticRules.ownsIn(def, if def.kind == "pet" then ctx.pets else ctx.owned) then
		return false
	end
	if def.kind == "outfit" then
		-- without the man / woman switch both halves of a pair fit: one of them stands for it
		if ctx.sex == nil and def.pair ~= nil and def.body == "f" then
			return false
		end
		return def.retiring ~= true and CharacterLook.allowed(def, ctx.classId, ctx.sex)
	elseif def.kind == "mountskin" then
		return def.mount ~= nil and ctx.mounts[def.mount] ~= nil
	end
	return true
end

local function idsOf(group: Chests.Group, ctx: Context): ({ string }, "shop" | "cosmetic")
	local out: { string } = {}
	if group.pool then
		for _, def in Cosmetics.list do
			if
				def.price >= group.pool.min
				and def.price <= group.pool.max
				and table.find(group.pool.kinds, def.kind :: string)
				and ChestLogic.usable(def, ctx)
			then
				table.insert(out, def.id)
			end
		end
		return out, "cosmetic"
	end
	local rewards: { Chests.Reward } = group.rewards or {}
	for _, reward in rewards do
		local entry = Products.getShop(reward.shop)
		if entry and not (entry.kind == "autoPotion" and ctx.autoPotionForever) then
			table.insert(out, entry.key)
		end
	end
	return out, "shop"
end

-- Everything this player can draw from the chest now, in the order of its groups; the chances add up to 1. The share of
-- a group with nothing left goes to the nearest plainer one (to the first with something when there is none). Empty when
-- nothing is left for them.
function ChestLogic.outcomes(chest: Chests.Chest, ctx: Context): { Outcome }
	type Share = { group: Chests.Group, ids: { string }, kind: "shop" | "cosmetic", weight: number }
	local shares: { Share } = {}
	local loose = 0
	for _, group in chest.groups do
		local ids, kind = idsOf(group, ctx)
		if #ids > 0 then
			table.insert(
				shares,
				{ group = group, ids = ids, kind = kind :: "shop" | "cosmetic", weight = group.weight + loose }
			)
			loose = 0
		elseif #shares > 0 then
			shares[#shares].weight += group.weight
		else
			loose += group.weight
		end
	end
	local out: { Outcome } = {}
	for _, share in shares do
		for _, id in share.ids do
			local outcome: Outcome = {
				id = id,
				kind = share.kind,
				group = share.group.id,
				tier = share.group.tier,
				chance = share.weight / #share.ids / 100,
			}
			table.insert(out, outcome)
		end
	end
	return out
end

-- One number for a list of outcomes: what is in it and how likely.
function ChestLogic.signature(list: { Outcome }): number
	local parts = {}
	for _, outcome in list do
		table.insert(parts, string.format("%s:%.9f", outcome.id, outcome.chance))
	end
	return Rng.seedOf(table.concat(parts, "|"))
end

-- A chest seen as a shop entry: the same limits, balance and region rule as everything else (Premium.canBuy).
function ChestLogic.entryOf(chest: Chests.Chest): Products.ShopEntry
	return {
		key = chest.key,
		kind = "chest",
		cat = "chest",
		price = chest.price,
		dailyLimit = chest.dailyLimit,
		random = true,
	}
end

-- What the outcome costs when bought directly (Dragon Shards).
function ChestLogic.worth(outcome: Outcome): number
	if outcome.kind == "cosmetic" then
		local def = Cosmetics.get(outcome.id)
		return if def then def.price else 0
	end
	local entry = Products.getShop(outcome.id)
	return if entry then entry.price else 0
end

-- What a draw is worth on average.
function ChestLogic.average(list: { Outcome }): number
	local sum = 0
	for _, outcome in list do
		sum += outcome.chance * ChestLogic.worth(outcome)
	end
	return sum
end

function ChestLogic.canBuy(
	chest: Chests.Chest,
	account: Premium.ShopAccount,
	now: number,
	randomRestricted: boolean,
	list: { Outcome }
): (boolean, string?)
	if ChestLogic.average(list) < chest.price then
		return false, "premium.error.chestEmpty"
	end
	return Premium.canBuy(ChestLogic.entryOf(chest), account, now, randomRestricted)
end

-- The outcome at `roll` (0 <= roll < 1).
function ChestLogic.pick(list: { Outcome }, roll: number): Outcome?
	local sum = 0
	for _, outcome in list do
		sum += outcome.chance
		if roll < sum then
			return outcome
		end
	end
	return list[#list]
end

-- A chance as a percentage without "%": four more digits than its first one, as Roblox asks for long decimals
-- ("0.055556"), and no trailing zeros ("30").
function ChestLogic.percent(chance: number): string
	local pct = chance * 100
	if pct <= 0 then
		return "0"
	end
	local digits = math.max(0, 4 - math.floor(math.log10(pct) + 1e-9))
	local text = string.format(`%.{digits}f`, pct)
	if string.find(text, ".", 1, true) then
		text = string.gsub(string.gsub(text, "0+$", ""), "%.$", "")
	end
	return text
end

return ChestLogic
