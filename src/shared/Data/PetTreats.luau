--!strict
-- Pet treats (owner 2026-12-15, docs/zespol/pety/R02/LICZBY.md §3): items (Data/Items/Consumables, use.kind
-- "petTreat") that give the active pet PD when fed (the pet window's "Feed" or using one from the backpack), under
-- Data/PetLevels.DAILY.feed a day; at most DAILY.feedRusk Tracker's Rusks a day whatever their source. Only the rusk
-- trades (and is sold by the Trainer, `shop.perDay` a day); the others bind on pickup. Drops: PetService rolls them per
-- credited player (`normal` only within PetLevels.EXP.levelWindow levels) into a loot bag (a boss's straight into the
-- backpack); fishChest = a fishing chest, herb = a gathered herb.

export type Drop = {
	normal: number?,
	elite: number?,
	elite2: number?,
	boss: number?,
	worldBoss: number?,
	fishChest: number?,
	herb: number?,
}

export type Treat = {
	id: string,
	exp: number,
	tradable: boolean,
	shop: { npc: string, perDay: number, pricePerLevel: number }?,
	drop: Drop,
}

local LIST: { Treat } = {
	{
		id = "pet_treat_rusk",
		exp = 30,
		tradable = true,
		-- 15 gold x the buyer's level: 150 at 10, 1500 at 100 (a little of an hour's gold, R01 "max ~24 min a day")
		shop = { npc = "trainer", perDay = 2, pricePerLevel = 15 },
		drop = { normal = 0.01 },
	},
	{
		id = "pet_treat_honey",
		exp = 120,
		tradable = false,
		drop = { elite = 0.15, elite2 = 0.30, fishChest = 0.25, herb = 0.02 },
	},
	{
		id = "pet_treat_bone",
		exp = 400,
		tradable = false,
		drop = { boss = 0.40, worldBoss = 1.0 },
	},
}

local byId: { [string]: Treat } = {}
for _, treat in LIST do
	byId[treat.id] = table.freeze(treat)
end

return table.freeze({
	list = LIST,
	RUSK = "pet_treat_rusk",
	get = function(id: string?): Treat?
		return if id then byId[id] else nil
	end,
})
