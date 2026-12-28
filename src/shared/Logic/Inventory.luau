--!strict
-- Backpack operations on the sparse slot table (DESIGN §5.7). Pure: every function works on the table it
-- gets (keys "1".."capacity") and returns what changed, so the server can mirror changes to the client.
-- Stackable items (materials, potions, scrolls) merge up to their maxStack (999).
-- S121 overflow: items may sit above the capacity (Merchant's Pockets taken away, or before the server confirms the
-- pass after joining). Nothing is lost: they can be taken out (`move` from them), never added to (`add`, `firstFree`,
-- `freeSlots`, `canFit`, `split` and move targets only use 1..capacity); `sort` packs everything.

local Config = require("../Config")
local Items = require("../Data/Items")
local Products = require("../Data/Products")
local StoneRenames = require("./StoneRenames")
local Types = require("../Types")

type ItemInstance = Types.ItemInstance
export type Inventory = { [string]: ItemInstance }

local Inventory = {}

local function key(index: number): string
	return tostring(index)
end

-- S121: the only capacity formula (DESIGN-17 §2): server (InventoryService.CapacityOf) and client (BackpackPanel,
-- DepositWindow, backpack shops) call it. The backpack item's capacity (or Config.DefaultCapacity without one), plus
-- Data/Products.POCKETS_SLOTS with the Merchant's Pockets pass.
function Inventory.capacityOf(backpackId: string?, pockets: boolean?): number
	local def = if backpackId then Items.get(backpackId) else nil
	local base = if def and def.capacity then def.capacity else Config.DefaultCapacity
	return base + (if pockets == true then Products.POCKETS_SLOTS else 0)
end

-- 2026-12-28: whether a backpack bigger than the worn one lies inside it, wearable at `level` (the "full" toast says so).
function Inventory.biggerInside(inv: Inventory, wornId: string?, level: number): boolean
	local now = Inventory.capacityOf(wornId)
	for _, item in inv do
		local def = Items.get(item.id)
		if def and def.slot == "backpack" and (def.level or 1) <= level and Inventory.capacityOf(item.id) > now then
			return true
		end
	end
	return false
end

-- S121: the highest occupied slot (0 for an empty backpack); above the capacity it is overflow.
function Inventory.lastIndex(inv: Inventory): number
	local last = 0
	for k in inv do
		local index = tonumber(k)
		if index and index > last then
			last = index
		end
	end
	return last
end

local function maxStack(item: ItemInstance): number
	local def = Items.get(item.id)
	return if def and def.stackable then def.maxStack else 1
end

-- Two stacks can merge when they are the same stackable item with the same binding (S134k: and the same `ns`). Owner
-- 2026-10-31 (Logic/Binding): a bound and a free stack never merge, also when an old save lacks the field.
function Inventory.canMerge(a: ItemInstance, b: ItemInstance): boolean
	-- (owner 2026-11-01: an everlasting stone has its own destination and cooldown)
	local def = Items.get(a.id)
	if def and def.use and def.use.keep == true then
		return false
	end
	return a.id == b.id
		and (a.bound == true) == (b.bound == true)
		and (a.ns == true) == (b.ns == true)
		and maxStack(a) > 1
		and a.up == 0
		and b.up == 0
end

function Inventory.firstFree(inv: Inventory, capacity: number): number?
	for i = 1, capacity do
		if inv[key(i)] == nil then
			return i
		end
	end
	return nil
end

function Inventory.used(inv: Inventory): number
	local n = 0
	for _ in inv do
		n += 1
	end
	return n
end

function Inventory.freeSlots(inv: Inventory, capacity: number): number
	local n = 0
	for i = 1, capacity do
		if inv[key(i)] == nil then
			n += 1
		end
	end
	return n
end

-- Adds `item` (stacks first). Mutates inv. Returns (changed slot indices, leftover count that did not fit).
-- `newUid` is called when a stack must be split into a new slot. Owner 2026-12-15: an old dungeon stone (from the
-- guild vault, a parcel, a trade) comes in as its new stone (Logic/StoneRenames).
function Inventory.add(inv: Inventory, capacity: number, item: ItemInstance, newUid: () -> string): ({ number }, number)
	item = StoneRenames.renamed(item)
	local changed = {}
	local remaining = math.max(1, item.n)
	local limit = maxStack(item)
	if limit > 1 then
		for i = 1, capacity do
			local existing = inv[key(i)]
			if existing and Inventory.canMerge(existing, item) and existing.n < limit then
				local moved = math.min(limit - existing.n, remaining)
				existing.n += moved
				remaining -= moved
				table.insert(changed, i)
				if remaining <= 0 then
					return changed, 0
				end
			end
		end
	end
	local first = true
	while remaining > 0 do
		local slot = Inventory.firstFree(inv, capacity)
		if not slot then
			break
		end
		local placed = table.clone(item)
		placed.n = math.min(limit, remaining)
		if not first or #changed > 0 then
			placed.uid = newUid()
		end
		first = false
		inv[key(slot)] = placed
		remaining -= placed.n
		table.insert(changed, slot)
	end
	return changed, remaining
end

-- True when every item fits (simulated on a copy).
function Inventory.canFit(inv: Inventory, capacity: number, items: { ItemInstance }): boolean
	local copy: Inventory = {}
	for k, v in inv do
		copy[k] = table.clone(v)
	end
	for _, item in items do
		local _, leftover = Inventory.add(copy, capacity, table.clone(item), function()
			return "sim"
		end)
		if leftover > 0 then
			return false
		end
	end
	return true
end

-- Moves (or merges / swaps) the item at `from` to `to`. Returns changed indices, or nil when invalid.
-- S121: `from` may be an overflow slot (above `capacity`, holding an item); `to` never is.
function Inventory.move(inv: Inventory, capacity: number, from: number, to: number): { number }?
	if from == to or from < 1 or to < 1 or to > capacity then
		return nil
	end
	local source = inv[key(from)]
	if not source or from > math.max(capacity, Inventory.lastIndex(inv)) then
		return nil
	end
	local target = inv[key(to)]
	-- S121: nothing goes into the overflow, so an overflow item is not swapped with a slot's item (merging is fine).
	local overflow = from > capacity
	if target and Inventory.canMerge(source, target) then
		local limit = maxStack(target)
		local moved = math.min(limit - target.n, source.n)
		if moved <= 0 then
			if overflow then
				return nil
			end
			-- Full target stack: swap instead.
			local slots = inv :: any
			slots[key(from)], slots[key(to)] = target, source
			return { from, to }
		end
		target.n += moved
		source.n -= moved
		if source.n <= 0 then
			inv[key(from)] = nil
		end
		return { from, to }
	end
	if overflow and target then
		return nil
	end
	local slots = inv :: any
	slots[key(from)], slots[key(to)] = target, source
	return { from, to }
end

-- Splits `amount` off the stack at `from` into the first free slot. Returns changed indices or nil.
function Inventory.split(
	inv: Inventory,
	capacity: number,
	from: number,
	amount: number,
	newUid: () -> string
): { number }?
	local source = inv[key(from)]
	if not source or amount < 1 or amount >= source.n or amount ~= math.floor(amount) then
		return nil
	end
	local slot = Inventory.firstFree(inv, capacity)
	if not slot then
		return nil
	end
	local part = table.clone(source)
	part.uid = newUid()
	part.n = amount
	source.n -= amount
	inv[key(slot)] = part
	return { from, slot }
end

local CATEGORY_ORDER: { [string]: number } = {
	equipment = 1,
	backpack = 2,
	consumable = 3,
	stone = 4,
	scroll = 5,
	tool = 6,
	material = 7,
}

local SLOT_ORDER: { [string]: number } = {
	weapon = 1,
	offhand = 2,
	helmet = 3,
	armor = 4,
	gloves = 5,
	boots = 6,
	necklace = 7,
	ring = 8,
	talisman = 9,
	backpack = 10,
}

-- Sort key: category, slot, rarity (best first), level (highest first), id.
local function less(a: ItemInstance, b: ItemInstance): boolean
	local da, db = Items.get(a.id), Items.get(b.id)
	local ca = if da then CATEGORY_ORDER[da.category] or 99 else 99
	local cb = if db then CATEGORY_ORDER[db.category] or 99 else 99
	if ca ~= cb then
		return ca < cb
	end
	local sa = if da and da.slot then SLOT_ORDER[da.slot] or 99 else 99
	local sb = if db and db.slot then SLOT_ORDER[db.slot] or 99 else 99
	if sa ~= sb then
		return sa < sb
	end
	if a.rarity ~= b.rarity then
		return a.rarity > b.rarity
	end
	local la = if da then da.level else 0
	local lb = if db then db.level else 0
	if la ~= lb then
		return la > lb
	end
	if a.id ~= b.id then
		return a.id < b.id
	end
	return a.uid < b.uid
end

-- Merges stacks and packs items to the front in sorted order. Mutates inv. Returns the new table.
function Inventory.sort(inv: Inventory, capacity: number, newUid: () -> string): Inventory
	local list: { ItemInstance } = {}
	for _, item in inv do
		table.insert(list, item)
	end
	table.sort(list, less)
	local result: Inventory = {}
	for _, item in list do
		Inventory.add(result, math.max(capacity, #list), item, newUid)
	end
	table.clear(inv)
	for k, v in result do
		inv[k] = v
	end
	return inv
end

-- Moves every item into slots 1..capacity keeping order (for a smaller backpack). Returns false when they
-- do not fit (inv untouched).
function Inventory.compact(inv: Inventory, capacity: number): boolean
	if Inventory.used(inv) > capacity then
		return false
	end
	local indices = {}
	for k in inv do
		table.insert(indices, tonumber(k) :: number)
	end
	table.sort(indices)
	local result: Inventory = {}
	for i, index in indices do
		result[key(i)] = inv[key(index)]
	end
	table.clear(inv)
	for k, v in result do
		inv[k] = v
	end
	return true
end

function Inventory.count(inv: Inventory, itemId: string): number
	local n = 0
	for _, item in inv do
		if item.id == itemId then
			n += item.n
		end
	end
	return n
end

-- Removes up to `n` units of `itemId` (smallest stacks first). Returns (removed, changed indices).
function Inventory.remove(inv: Inventory, itemId: string, n: number): (number, { number })
	local slots = {}
	for k, item in inv do
		if item.id == itemId then
			table.insert(slots, { index = tonumber(k) :: number, n = item.n })
		end
	end
	table.sort(slots, function(a, b)
		if a.n ~= b.n then
			return a.n < b.n
		end
		return a.index < b.index
	end)
	local removed = 0
	local changed = {}
	for _, slot in slots do
		if removed >= n then
			break
		end
		local item = inv[key(slot.index)]
		local take = math.min(item.n, n - removed)
		item.n -= take
		removed += take
		if item.n <= 0 then
			inv[key(slot.index)] = nil
		end
		table.insert(changed, slot.index)
	end
	return removed, changed
end

return Inventory
