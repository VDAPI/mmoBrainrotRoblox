--!strict
-- Daily login reward: the Wanderer's Calendar (powroty/logowanie 2026-12-15, replaces the S100 7-day streak). 28 fields
-- per account in UTC days; every day with a claim moves one field on and a break takes nothing away (the calendar
-- waits). The fields follow the 7-day rhythm of `days` four times (field f has the day (f - 1) % 7 + 1), so a week
-- costs what the S100 week did; fields 7 / 14 / 21 / 28 hold the class chest, 14 / 21 / 28 a cosmetic on top
-- (`milestones`). The character that claims gets the reward scaled by its level; the flame of the account's day
-- streak (Logic/DayStreak) adds a little gold. Pure data; Logic/LoginReward builds the contents and rolls the chest.
-- Balance numbers: tools/balance_reasons.luau (BALANCE_MODULES), targets in tests/balance.spec.luau ("Login reward").

export type DayDef = {
	gold: number?, -- multiple of the gold unit (gold.base + gold.perLevel x level)
	potions: number?, -- multiple of the potion count of the quality (HP + the class resource)
	essence: number?, -- multiple of the essence count of the level band
	stones: number?, -- Return Stones
	blessing: number?, -- blessing rarity (1 Common, 2 Unique) of the class line
	chest: boolean?, -- day 7: one Unique / Heroic item for the level and class
}
export type PotionBand = { from: number, quality: number, n: number }
-- `item`, not `id`: two bands hold shards (the ledger dump keys records by `id`)
export type EssenceBand = { from: number, item: string, n: number }
-- A cosmetic on a milestone field: one fixed Data/Cosmetics id, or a pool rotating with the calendar's cycle (cycle c
-- offers pool[c % #pool + 1]; an owned one gives way to the next one the account lacks).
export type Milestone = { cosmetic: string?, pool: { string }?, tag: string }
-- The flame: from `from` days of the streak in a row, the gold of the day + pct %.
export type FlameStep = { from: number, pct: number }

local DAYS: { DayDef } = {
	{ gold = 1, stones = 2 }, -- 1
	{ potions = 1 }, -- 2
	{ gold = 1, essence = 1 }, -- 3
	{ blessing = 1, stones = 1 }, -- 4
	{ gold = 1.5, potions = 1 }, -- 5
	{ gold = 1, essence = 1 }, -- 6
	{ gold = 1.5, blessing = 2, chest = true }, -- 7: the chest (DESIGN-15 §5: up to Heroic + a Unique blessing)
}

-- Potion quality by character level (the highest band with from <= level whose potion the level may drink,
-- Logic/Potions.canDrink, S87) and potions of each kind for potions = 1. Great potions (700) from 70, two of each
-- (powroty 2026-12-15: one was not felt at 80); no Mighty potions (1800).
local POTION_BANDS: { PotionBand } = {
	{ from = 1, quality = 1, n = 5 },
	{ from = 12, quality = 2, n = 3 },
	{ from = 35, quality = 3, n = 1 },
	{ from = 70, quality = 4, n = 2 },
}

-- Essence by level: dust (+1..+3) up to 19, shards (+4..+6) from 20. No crystals: one crystal is worth ~3 900 gold
-- (transmuted, the S84 material prices), alone ~0.25 h of income at 45 against the 0.12 h day cap (G3).
local ESSENCE_BANDS: { EssenceBand } = {
	{ from = 1, item = "essence_dust", n = 3 },
	{ from = 20, item = "essence_shard", n = 1 },
	{ from = 45, item = "essence_shard", n = 2 },
}

-- Looks only (no power, no Dragon Shards): field 14 the calendar's own title, 21 a trail, 28 the cosmetic of the
-- calendar (a new one every cycle, no end date: nobody loses it to a holiday). Pools hold existing shop cosmetics.
local MILESTONES: { [number]: Milestone } = {
	[14] = { cosmetic = "title_faithful", tag = "title" },
	[21] = { pool = { "trail_spark", "trail_mist" }, tag = "trail" },
	[28] = {
		pool = {
			"outfit_lc_shade_night",
			"frame_runic",
			"outfit_lc_wanderer_indigo",
			"levelup_runes",
			"aura_frost",
			"frame_thorns",
		},
		tag = "cosmetic",
	},
}

-- The flame of the day streak (Logic/DayStreak.current, counted on entering the world): a small gold bonus, never a
-- penalty. A break only puts it out.
local FLAME: { FlameStep } = {
	{ from = 3, pct = 10 },
	{ from = 7, pct = 20 },
}

return table.freeze({
	DAYS = 7, -- the rhythm of the contents (a week)
	FIELDS = 28, -- the calendar
	-- Gold unit at level L: base + perLevel x L, rounded to 5. A daily contract pays 50 + 30 x L (Quests/Daily).
	gold = table.freeze({ base = 10, perLevel = 8, round = 5 }),
	days = table.freeze(DAYS),
	potionBands = table.freeze(POTION_BANDS),
	essenceBands = table.freeze(ESSENCE_BANDS),
	milestones = table.freeze(MILESTONES),
	flame = table.freeze(FLAME),
	-- Blessing line of each class (never "fortune": the login reward gives no EXP bonus, DESIGN-15 §3.2 pace).
	classLine = table.freeze({ Warrior = "warrior", Hunter = "hunter", Mage = "sage", Cleric = "guardian" }),
	chest = table.freeze({
		-- Rarities.UNIQUE / HEROIC weights (numeric keys: Data stays free of Data/Rarities for two constants). S100:
		-- Unique 85 / Heroic 15. start-R02 (owner 2026-12-15, audit "start_wow" P6: the day 7 chest is the goal for
		-- tomorrow and gives at least a Heroic): always Heroic, 1 a week = 28.6% of the D5 floor over 7 h of play
		-- (T-LR5 <= 30%).
		rarity = table.freeze({ [3] = 100 }),
		-- the item binds on pickup: the "reward" source of Data/Binding (no alt-account farming for the market)
	}),
})
