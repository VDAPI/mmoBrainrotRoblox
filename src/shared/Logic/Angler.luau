--!strict
-- Fishing with rods, finds and shoals (owner 2026-12-15, round lowienie-R01 variant B; Data/Rods, Data/Fish). Pure:
-- the server (Services/FishingService, Services/AnglerService) and the UI share it.
-- Character state `angler` (optional, no migration): plus = rod id -> upgrade level, day = Time.dayNumber of `shards`,
-- shards = rare-material shards fished that day.

local Fish = require("../Data/Fish")
local Rng = require("./Rng")
local Rods = require("../Data/Rods")

local Angler = {}

export type State = { plus: { [string]: number }?, day: number?, shards: number?, orders: any? }

export type Stats = {
	rod: string,
	tier: number,
	plus: number,
	range: number,
	zone: number,
	bite: number,
	luck: number,
	waters: { [string]: boolean },
}

export type Catch = {
	kind: "fish" | "find",
	fish: Fish.FishEntry?,
	find: Fish.Find?,
	n: number,
	legendary: boolean?,
}

function Angler.plusOf(state: State?, rodId: string): number
	local plus = state and state.plus and state.plus[rodId]
	return if type(plus) == "number" then math.clamp(math.floor(plus), 0, Rods.MAX_PLUS) else 0
end

-- The rod's numbers at its upgrade level (nil = not a rod).
function Angler.stats(rodId: string, plus: number): Stats?
	local rod = Rods.get(rodId)
	if not rod then
		return nil
	end
	local p = math.clamp(plus, 0, Rods.MAX_PLUS)
	return {
		rod = rod.id,
		tier = rod.tier,
		plus = p,
		range = rod.range,
		zone = rod.zone + p * Rods.PER_PLUS.zone,
		bite = math.max(0.3, rod.bite - p * Rods.PER_PLUS.bite),
		luck = rod.luck + p * Rods.PER_PLUS.luck,
		waters = rod.waters,
	}
end

-- The best rod among item ids the player carries (highest tier the character's level allows), or nil.
function Angler.bestRod(ids: { string }, level: number): string?
	local best: Rods.Rod? = nil
	for _, id in ids do
		local rod = Rods.get(id)
		if rod and rod.level <= level and (best == nil or rod.tier > best.tier) then
			best = rod
		end
	end
	return best and best.id
end

function Angler.reaches(stats: Stats, spot: Fish.Spot): boolean
	return stats.waters[spot.water] == true
end

-- The chance of a find instead of a fish (0 when the rod does not reach the water).
function Angler.findChance(stats: Stats, spot: Fish.Spot, shoal: boolean): number
	if not Angler.reaches(stats, spot) then
		return 0
	end
	local chance = Fish.FIND_BASE + stats.luck / 100
	if shoal then
		chance *= Fish.SHOAL_FIND_MUL
	end
	return math.min(Fish.FIND_MAX, chance)
end

-- Shards still allowed today.
function Angler.shardsLeft(state: State?, today: number): number
	if not state or state.day ~= today then
		return Fish.SHARD_DAILY
	end
	return math.max(0, Fish.SHARD_DAILY - (state.shards or 0))
end

-- The fish list of a spot for this rod: everyone's fish, plus the deep fish when the rod reaches the water.
function Angler.fishList(stats: Stats, spot: Fish.Spot): { Fish.FishEntry }
	local list = table.clone(spot.fish)
	if spot.deep and Angler.reaches(stats, spot) then
		for _, fish in spot.deep do
			table.insert(list, fish)
		end
	end
	return list
end

-- What bites: in a shoal the legendary fish first (rod reaches the water), then a find (findChance), else a fish.
-- A shard over today's cap is rolled again from the finds without shards.
function Angler.roll(rng: Rng.Rng, stats: Stats, spot: Fish.Spot, shoal: boolean, shardsLeft: number): Catch
	local reach = Angler.reaches(stats, spot)
	if shoal and reach and rng:chance(Fish.SHOAL_LEGEND) then
		return { kind = "fish", fish = spot.legendary, n = 1, legendary = true }
	end
	if rng:chance(Angler.findChance(stats, spot, shoal)) then
		local pool = spot.finds
		if shardsLeft <= 0 then
			pool = {}
			for _, f in spot.finds do
				if not f.shard then
					table.insert(pool, f)
				end
			end
		end
		if #pool > 0 then
			local f = Fish.pickFrom(pool, rng:next())
			return { kind = "find", find = f, n = rng:int(f.min, f.max) }
		end
	end
	return { kind = "fish", fish = Fish.pickFrom(Angler.fishList(stats, spot), rng:next()), n = 1 }
end

-- The minigame's numbers for a fish with this rod (a wider zone; the speed stays the fish's).
function Angler.zone(stats: Stats, fish: Fish.FishEntry): number
	return math.min(0.6, fish.zone * stats.zone)
end

-- The bite delay range (s) for this rod, in a shoal or not.
function Angler.biteRange(stats: Stats, shoal: boolean): (number, number)
	local mul = stats.bite * (if shoal then Fish.SHOAL_BITE_MUL else 1)
	return Fish.BITE_MIN * mul, Fish.BITE_MAX * mul
end

-- Cost of upgrading a rod to `nextPlus` (1..MAX_PLUS), or nil past the top.
function Angler.upgradeCost(rodId: string, nextPlus: number): { gold: number, fish: string, n: number }?
	local rod = Rods.get(rodId)
	local step = Rods.GOLD_STEP[nextPlus]
	if not rod or not step then
		return nil
	end
	return { gold = math.max(10, math.floor(rod.price * step / 10 + 0.5) * 10), fish = rod.fish, n = Rods.FISH_PER_PLUS }
end

-- The plus a newly bought rod starts at: half (CARRY, rounded down) of the best plus of a lower-tier rod.
function Angler.carriedPlus(state: State?, rodId: string): number
	local rod = Rods.get(rodId)
	if not rod or not state or not state.plus then
		return 0
	end
	local best = 0
	for id, plus in state.plus do
		local other = Rods.get(id)
		if other and other.tier < rod.tier and type(plus) == "number" then
			best = math.max(best, plus)
		end
	end
	return math.floor(best * Rods.CARRY)
end

-- Whether the Master Angler sells this rod now (ok, error key). `owns(id)` = the backpack holds that rod, `trophies` =
-- legendary fish carried (Rods.TROPHIES).
function Angler.canBuy(
	rodId: string,
	level: number,
	gold: number,
	state: State?,
	owns: (id: string) -> boolean,
	trophies: number
): (boolean, string?)
	local rod = Rods.get(rodId)
	if not rod then
		return false, "error.badRequest"
	end
	if owns(rod.id) then
		return false, "angler.owned"
	end
	if level < rod.level then
		return false, "angler.level"
	end
	if rod.trophy then
		local need = Rods.LEVIATHAN_NEEDS
		if Angler.plusOf(state, need.rod) < need.plus then
			return false, "angler.needMaster"
		end
		if trophies < 1 then
			return false, "angler.needTrophy"
		end
	end
	if gold < rod.price then
		return false, "shop.error.gold"
	end
	return true, nil
end

-- Whether the rod can go one level up now (ok, error key, the cost).
function Angler.canUpgrade(
	rodId: string,
	state: State?,
	gold: number,
	owns: (id: string) -> boolean,
	count: (id: string) -> number
): (boolean, string?, { gold: number, fish: string, n: number }?)
	if not Rods.get(rodId) or not owns(rodId) then
		return false, "error.badRequest", nil
	end
	local cost = Angler.upgradeCost(rodId, Angler.plusOf(state, rodId) + 1)
	if not cost then
		return false, "angler.maxPlus", nil
	end
	if gold < cost.gold then
		return false, "shop.error.gold", cost
	end
	if count(cost.fish) < cost.n then
		return false, "angler.needFish", cost
	end
	return true, nil, cost
end

-- The trophy to take for the Leviathan rod: the first legendary fish carried, or nil.
function Angler.trophyOf(count: (id: string) -> number): string?
	for _, id in Rods.TROPHIES do
		if count(id) > 0 then
			return id
		end
	end
	return nil
end

return Angler
