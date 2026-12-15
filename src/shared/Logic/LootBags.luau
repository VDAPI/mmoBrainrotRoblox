--!strict
-- Loot bags on the ground (audit przedmioty-lup 2026-12-15, owner): pure rules shared by LootService and LootController.
--   * who may take a bag: its owner always; anyone else once the reservation is over (Config.Loot.reserved s after the
--     drop), unless it is a personal reward bag (a boss's, an event's, the tutorial's first drop): those stay the owner's;
--   * the loot line: the picked items merged (the same item, upgrade, element and rarity is one entry with its count),
--     best rarity first, at most `max` entries and the count of the rest;
--   * near bags share one plate: every bag joins the cluster of the best bag within `radius` (Logic/LootLook order:
--     rarity, then the older bag), which shows the cluster's item count.

local LootBags = {}

export type BagRule = {
	owner: number, -- the owner's UserId
	personal: boolean?, -- a personal reward bag: never free for others
	reservedUntil: number, -- the clock time the bag becomes free
}

-- Whether the bag is free for everyone at `now` (never for a personal bag).
function LootBags.isFree(bag: BagRule, now: number): boolean
	return bag.personal ~= true and now >= bag.reservedUntil
end

-- Whether `userId` may take the bag at `now`.
function LootBags.canTake(bag: BagRule, userId: number, now: number): boolean
	return bag.owner == userId or LootBags.isFree(bag, now)
end

-- The plate's ownership tag: "mine" (only yours for now), "free" (anyone near may take it) or nil (a personal bag,
-- or the last seconds, when the countdown takes the tag's place).
function LootBags.tag(bag: BagRule, userId: number, now: number, expiresAt: number, blink: number): string?
	if expiresAt - now <= blink then
		return nil
	end
	if bag.personal == true then
		return nil
	end
	if LootBags.isFree(bag, now) then
		return "free"
	end
	return if bag.owner == userId then "mine" else nil
end

export type LineItem = { id: string, up: number?, el: string?, rarity: number, n: number }

-- The loot line's entries (see the header) and the count of the entries left out.
function LootBags.line(items: { LineItem }, max: number): ({ LineItem }, number)
	local merged: { LineItem } = {}
	local byKey: { [string]: LineItem } = {}
	for _, item in items do
		local key = `{item.id}|{item.up or 0}|{item.el or ""}|{item.rarity}`
		local found = byKey[key]
		if found then
			found.n += item.n
		else
			local entry: LineItem = { id = item.id, up = item.up, el = item.el, rarity = item.rarity, n = item.n }
			byKey[key] = entry
			table.insert(merged, entry)
		end
	end
	local order: { [LineItem]: number } = {}
	for i, entry in merged do
		order[entry] = i
	end
	table.sort(merged, function(a, b)
		if a.rarity ~= b.rarity then
			return a.rarity > b.rarity
		end
		return order[a] < order[b]
	end)
	local shown: { LineItem } = {}
	for i = 1, math.min(max, #merged) do
		shown[i] = merged[i]
	end
	return shown, #merged - #shown
end

export type PlateBag = { id: string, x: number, z: number, rarity: number, born: number, items: number }

-- Near bags share one plate: { [bag id] = the id of the bag whose plate shows } and { [leader id] = items in its
-- cluster }. A bag follows the best bag within `radius` (itself when none is better), and that bag's leader in turn.
function LootBags.plates(bags: { PlateBag }, radius: number): ({ [string]: string }, { [string]: number })
	local function better(a: PlateBag, b: PlateBag): boolean
		if a.rarity ~= b.rarity then
			return a.rarity > b.rarity
		end
		if a.born ~= b.born then
			return a.born < b.born
		end
		return a.id < b.id
	end
	local leaderOf: { [string]: string } = {}
	local counts: { [string]: number } = {}
	local r2 = radius * radius
	for _, bag in bags do
		local best = bag
		for _, other in bags do
			local dx, dz = other.x - bag.x, other.z - bag.z
			if dx * dx + dz * dz <= r2 and better(other, best) then
				best = other
			end
		end
		leaderOf[bag.id] = best.id
	end
	-- a leader that itself follows a better bag hands its cluster on (the order is strict, so the chain ends)
	local rooted: { [string]: string } = {}
	for _, bag in bags do
		local leader = leaderOf[bag.id]
		while leaderOf[leader] ~= leader do
			leader = leaderOf[leader]
		end
		rooted[bag.id] = leader
		counts[leader] = (counts[leader] or 0) + bag.items
	end
	leaderOf = rooted
	return leaderOf, counts
end

return LootBags
