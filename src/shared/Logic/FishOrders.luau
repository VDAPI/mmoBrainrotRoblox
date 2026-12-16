--!strict
-- The Master Angler's orders (owner 2026-12-16, round lowienie-R02; Data/FishAtlas ORDERS): ORDERS a day per
-- character, each asks for `n` of one fish (or a plain find) of a spot the character's best rod reaches and whose level
-- is at most the character's + LEVEL_AHEAD; reward gold and essence dust, no EXP. ORDER_SWAPS free swaps a day.
-- State `character.angler.orders` = { day, list, swaps }; the server (AnglerService) rolls and pays, the window
-- (AnglerWindow) shows. Pure.

local Angler = require("./Angler")
local Data = require("../Data/FishAtlas")
local Fish = require("../Data/Fish")
local GatherNodes = require("../Data/GatherNodes")
local Items = require("../Data/Items")
local Rng = require("./Rng")

export type Order = {
	item: string,
	n: number,
	spot: string,
	who: string, -- Data/FishAtlas.CUSTOMERS
	gold: number,
	dust: number,
	done: boolean?,
}
export type State = { day: number, list: { Order }, swaps: number? }
-- One choice for an order: the item, its spot and its rarity (1..4).
export type Choice = { item: string, spot: string, rarity: number }

local FishOrders = {}

-- What may be ordered from a character with this rod stats at this level (spot order, no duplicates per spot).
function FishOrders.choices(stats: Angler.Stats?, level: number): { Choice }
	local out: { Choice } = {}
	if not stats then
		return out
	end
	for _, spotId in Data.SPOTS do
		local spot = Fish.get(spotId)
		local node = GatherNodes.get(`fishing_{spotId}`)
		if spot and node and node.level <= level + Data.LEVEL_AHEAD then
			for _, fish in Angler.fishList(stats, spot) do
				if fish.rarity <= Data.ORDER_MAX_RARITY then
					table.insert(out, { item = fish.id, spot = spotId, rarity = fish.rarity })
				end
			end
			if Angler.reaches(stats, spot) then
				for _, find in spot.finds do
					if table.find(Data.ORDER_FINDS, find.id) then
						table.insert(out, { item = find.id, spot = spotId, rarity = Data.FIND_RARITY })
					end
				end
			end
		end
	end
	return out
end

-- The reward of `n` of `item` at `rarity`.
function FishOrders.reward(item: string, n: number, rarity: number): (number, number)
	local def = Items.get(item)
	local price = if def then (def :: any).price or 0 else 0
	local gold = math.max(Data.GOLD_MIN, math.floor(price * n * Data.GOLD_MUL + 0.5))
	local dust = Data.DUST_PER_RARITY * rarity + math.floor(n / 3)
	return gold, dust
end

local function customerOf(rng: Rng.Rng, item: string): string
	return Data.FIND_CUSTOMER[item] or Data.CUSTOMERS[rng:int(1, #Data.CUSTOMERS)]
end

-- One order from `choices`, not asking for an item already in `taken`.
function FishOrders.rollOne(rng: Rng.Rng, choices: { Choice }, taken: { [string]: boolean }): Order?
	local pool = {}
	for _, choice in choices do
		if not taken[choice.item] then
			table.insert(pool, choice)
		end
	end
	if #pool == 0 then
		return nil
	end
	local choice = pool[rng:int(1, #pool)]
	local range = Data.ORDER_COUNT[math.clamp(choice.rarity, 1, #Data.ORDER_COUNT)]
	local n = rng:int(range[1], range[2])
	local gold, dust = FishOrders.reward(choice.item, n, choice.rarity)
	return {
		item = choice.item,
		n = n,
		spot = choice.spot,
		who = customerOf(rng, choice.item),
		gold = gold,
		dust = dust,
	}
end

-- A fresh day of orders.
function FishOrders.roll(rng: Rng.Rng, choices: { Choice }, day: number): State
	local list, taken = {}, {}
	for _ = 1, Data.ORDERS do
		local order = FishOrders.rollOne(rng, choices, taken)
		if not order then
			break
		end
		taken[order.item] = true
		table.insert(list, order)
	end
	return { day = day, list = list, swaps = 0 }
end

-- Whether the state is today's (else the server rolls a new day).
function FishOrders.current(state: State?, day: number): boolean
	return state ~= nil and state.day == day and type(state.list) == "table"
end

function FishOrders.swapsLeft(state: State?): number
	return math.max(0, Data.ORDER_SWAPS - (if state then state.swaps or 0 else 0))
end

-- Why order `index` cannot be handed in (nil = it can): `count` says how many of an item the backpack holds.
function FishOrders.canHandIn(state: State?, index: number, count: (id: string) -> number): string?
	local order = state and state.list[index]
	if not order then
		return "error.badRequest"
	end
	if order.done then
		return "fishorder.done"
	end
	if count(order.item) < order.n then
		return "fishorder.missing"
	end
	return nil
end

-- Why order `index` cannot be swapped (nil = it can).
function FishOrders.canSwap(state: State?, index: number): string?
	local order = state and state.list[index]
	if not order then
		return "error.badRequest"
	end
	if order.done then
		return "fishorder.done"
	end
	if FishOrders.swapsLeft(state) <= 0 then
		return "fishorder.noSwaps"
	end
	return nil
end

-- How many orders are done today, and how many are ready to hand in (`count` as above).
function FishOrders.summary(state: State?, count: (id: string) -> number): (number, number)
	local done, ready = 0, 0
	local list: { Order } = if state then state.list else {}
	for _, order in list do
		if order.done then
			done += 1
		elseif count(order.item) >= order.n then
			ready += 1
		end
	end
	return done, ready
end

return FishOrders
