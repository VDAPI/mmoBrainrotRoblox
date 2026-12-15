--!strict
-- Fishing rods (owner 2026-12-15, round lowienie-R01, docs/zespol/lowienie/R01/PROJEKT.md §1): the simple rod in the
-- city, four better ones at the Master Angler (Port Mgieł). A rod only changes fishing (never a combat stat) and is
-- never sold for Robux or Dragon Shards. `waters` = the water types whose deep fish and finds it reaches (Data/Fish);
-- `zone` multiplies the minigame's green zone, `bite` the bite delay, `range` = Fish.CAST_RANGE for this rod, `luck`
-- = percentage points on Fish.FIND_BASE.
-- Upgrades +0..+MAX_PLUS at the Master Angler, never failing: every level adds PER_PLUS. Paid with gold (the rod's
-- price x GOLD_STEP[next level]) and FISH_PER_PLUS of the rod's `fish`. Buying a better rod carries half the plus of
-- the best rod already upgraded (CARRY), so the gold spent is not lost.

export type Rod = {
	id: string,
	tier: number,
	level: number, -- character level to hold it
	price: number, -- gold at the Master Angler (the simple rod: Items buyPrice)
	trophy: boolean?, -- buying needs one legendary fish (any water)
	waters: { [string]: boolean },
	range: number,
	zone: number,
	bite: number,
	luck: number,
	fish: string, -- the fish its upgrades take
}

local list: { Rod } = {}
local byId: { [string]: Rod } = {}

local function rod(r: Rod)
	assert(byId[r.id] == nil, `duplicate rod {r.id}`)
	byId[r.id] = r
	table.insert(list, r)
end

local function waters(...: string): { [string]: boolean }
	local out = {}
	for _, w in { ... } do
		out[w] = true
	end
	return out
end

-- stylua: ignore start
rod({ id = "fishing_rod",   tier = 1, level = 1,  price = 300,    waters = waters("fresh"),
	range = 22, zone = 1.0, bite = 1.0,  luck = 0, fish = "fish_carp" })
rod({ id = "rod_oak",       tier = 2, level = 10, price = 3000,   waters = waters("fresh", "coastal"),
	range = 26, zone = 1.1, bite = 0.92, luck = 2, fish = "fish_pike" })
rod({ id = "rod_sea",       tier = 3, level = 20, price = 15000,  waters = waters("fresh", "coastal", "deep"),
	range = 30, zone = 1.2, bite = 0.83, luck = 4, fish = "fish_cod" })
rod({ id = "rod_master",    tier = 4, level = 45, price = 120000, waters = waters("fresh", "coastal", "deep", "lava", "ice"),
	range = 34, zone = 1.3, bite = 0.75, luck = 6, fish = "fish_emberscale" })
rod({ id = "rod_leviathan", tier = 5, level = 75, price = 500000, trophy = true,
	waters = waters("fresh", "coastal", "deep", "lava", "ice"),
	range = 38, zone = 1.4, bite = 0.66, luck = 8, fish = "fish_icecatfish" })
-- stylua: ignore end

-- the legendary fish that count as the Leviathan rod's trophy (shoals only, Data/Fish legendary)
local TROPHIES = { "fish_oldwhisker", "fish_mistking", "fish_cinderwyrm", "fish_frostjaw" }

return table.freeze({
	list = list,
	get = function(id: string): Rod?
		return byId[id]
	end,
	TROPHIES = TROPHIES,
	MAX_PLUS = 5,
	PER_PLUS = { zone = 0.03, bite = 0.03, luck = 1 },
	GOLD_STEP = { 0.07, 0.15, 0.25, 0.4, 0.6 },
	FISH_PER_PLUS = 10,
	CARRY = 0.5,
	-- the Leviathan rod also needs the previous rod at this plus
	LEVIATHAN_NEEDS = { rod = "rod_master", plus = 5 },
})
