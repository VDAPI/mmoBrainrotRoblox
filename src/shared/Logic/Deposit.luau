--!strict
-- Account vault rules (pure; DepositService and DepositWindow). The vault is one per account, shared by every
-- character (3 free + 2 from passes): items on the sparse slot table `account.deposit.items` (Logic/Inventory) and
-- the account's gold `account.deposit.gold`.
-- audyt-plecak2 (2026-12-15, owner accepted the vault audit):
--   * size = the saved base (Config.Deposit.baseSize, +upgradeSlots per gold upgrade, up to #upgradePrices) and
--     Data/Products.VAULT_PASS_SLOTS with the "Skarbiec" pass; items above the size (pass lost) stay visible and
--     can only be taken out (Logic/Inventory overflow rules);
--   * `transfer` moves a whole stack or a part of it between the backpack and the vault (either way);
--   * `stackAll` ("Add to stacks") puts every backpack stack whose item already lies in the vault on top of it;
--   * `moveGold` moves gold between the character and the vault, no fee (the banker only).

local Config = require("../Config")
local Inventory = require("./Inventory")
local Products = require("../Data/Products")
local Types = require("../Types")

type ItemInstance = Types.ItemInstance
type Slots = Inventory.Inventory

local Deposit = {}

local function key(index: number): string
	return tostring(index)
end

local function isWhole(n: number): boolean
	return n == n and n == math.floor(n) and n > -math.huge and n < math.huge
end

-- Gold upgrades bought so far for a saved base size (0..#upgradePrices; odd sizes round down).
function Deposit.upgrades(base: number): number
	local cfg = Config.Deposit
	local done = math.floor((base - cfg.baseSize) / cfg.upgradeSlots)
	return math.clamp(done, 0, #cfg.upgradePrices)
end

-- The price of the next gold upgrade, or nil when all are bought.
function Deposit.nextPrice(base: number): number?
	return Config.Deposit.upgradePrices[Deposit.upgrades(base) + 1]
end

-- The usable size: the saved base plus the "Skarbiec" pass.
function Deposit.size(base: number?, vaultPass: boolean?): number
	local b = if type(base) == "number" then base else Config.Deposit.baseSize
	return b + (if vaultPass == true then Products.VAULT_PASS_SLOTS else 0)
end

-- Slots to draw: the size, or more while items sit above it (overflow, only to be taken out).
function Deposit.shown(size: number, items: Slots): number
	return math.max(size, Inventory.lastIndex(items))
end

-- Moves the item at `from[fromIndex]` (all of it, or `amount` of a stack) into `to`: into the empty `toIndex` when it
-- is given and valid, else stacks first, then the first free slot (Inventory.add). Mutates both tables.
-- Returns (error key or nil, changed indices of `from`, changed indices of `to`). `fullKey` is the error when nothing
-- fits. A part keeps nothing of the stack's uid (a fresh uid from `newUid`).
function Deposit.transfer(
	from: Slots,
	fromIndex: number,
	to: Slots,
	toCapacity: number,
	toIndex: number?,
	amount: number?,
	fullKey: string,
	newUid: () -> string
): (string?, { number }, { number })
	local item = from[key(fromIndex)]
	if not item then
		return "error.stale", {}, {} -- W28: the click before already took it (silent on the client)
	end
	if amount ~= nil and (not isWhole(amount) or amount < 1) then
		return "error.badRequest", {}, {}
	end
	local count = if amount == nil then item.n else math.min(amount, item.n)
	local whole = count >= item.n
	if
		toIndex
		and toIndex >= 1
		and toIndex <= toCapacity
		and toIndex == math.floor(toIndex)
		and to[key(toIndex)] == nil
	then
		if whole then
			to[key(toIndex)] = item
			from[key(fromIndex)] = nil
		else
			local part = table.clone(item)
			part.n = count
			part.uid = newUid()
			to[key(toIndex)] = part
			item.n -= count
		end
		return nil, { fromIndex }, { toIndex }
	end
	local moving = table.clone(item)
	moving.n = count
	if not whole then
		moving.uid = newUid()
	end
	local changed, leftover = Inventory.add(to, toCapacity, moving, newUid)
	local moved = count - leftover
	if moved <= 0 then
		return fullKey, {}, {}
	end
	if moved >= item.n then
		from[key(fromIndex)] = nil
	else
		item.n -= moved
	end
	return nil, { fromIndex }, changed
end

-- Backpack indices (ascending) of the stacks whose item already lies in a vault slot it can merge with.
function Deposit.stackTargets(inv: Slots, dep: Slots, depSize: number): { number }
	local list = {}
	for k, item in inv do
		local index = tonumber(k)
		if index then
			for i = 1, depSize do
				local there = dep[key(i)]
				if there and Inventory.canMerge(there, item) then
					table.insert(list, index)
					break
				end
			end
		end
	end
	table.sort(list)
	return list
end

-- "Add to stacks": every target of stackTargets goes into the vault (its stacks first, the rest to free slots; what
-- does not fit stays in the backpack). Returns (changed backpack indices, changed vault indices, units moved).
function Deposit.stackAll(
	inv: Slots,
	dep: Slots,
	depSize: number,
	newUid: () -> string
): ({ number }, { number }, number)
	local invChanged, depChanged, units = {}, {}, 0
	for _, index in Deposit.stackTargets(inv, dep, depSize) do
		local before = inv[key(index)].n
		local err, a, b = Deposit.transfer(inv, index, dep, depSize, nil, nil, "deposit.full", newUid)
		if not err then
			local after = inv[key(index)]
			units += before - (if after then after.n else 0)
			table.move(a, 1, #a, #invChanged + 1, invChanged)
			for _, i in b do
				if not table.find(depChanged, i) then
					table.insert(depChanged, i)
				end
			end
		end
	end
	return invChanged, depChanged, units
end

-- Gold between the character and the vault. `amount` nil = everything on the giving side. Returns
-- (error key or nil, new character gold, new vault gold); on an error both stay as they were.
function Deposit.moveGold(
	charGold: number,
	bankGold: number,
	amount: number?,
	toBank: boolean
): (string?, number, number)
	local available = if toBank then charGold else bankGold
	local n = if amount == nil then available else amount
	if not isWhole(n) or n < 0 or (amount ~= nil and n < 1) then
		return "deposit.error.amount", charGold, bankGold
	end
	if n < 1 then
		return if toBank then "shop.error.gold" else "deposit.error.goldShort", charGold, bankGold
	end
	if toBank then
		if n > charGold then
			return "shop.error.gold", charGold, bankGold
		end
		if bankGold + n > Config.Deposit.maxGold then
			return "deposit.error.goldMax", charGold, bankGold
		end
		return nil, charGold - n, bankGold + n
	end
	if n > bankGold then
		return "deposit.error.goldShort", charGold, bankGold
	end
	return nil, charGold + n, bankGold - n
end

return Deposit
