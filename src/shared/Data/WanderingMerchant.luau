--!strict
-- The wandering merchant (owner 2026-10-20, docs/DESIGN.md §8b): Radoslav's caravan comes every `interval` seconds for
-- `duration` seconds to one place of `spots` (a city square or a respawn camp of a region), the same on every server
-- (Logic/WanderingMerchant: the visit and its stock are seeded from the visit number of the UTC clock, no messages
-- between servers). He sells a few rare things that reroll every visit: one "rarity of the stop" (`rare`: Heroic or
-- Legendary gear, a legend core, a Scroll of Protection or a caravan dye; named in the arrival's announcement), gear of
-- the buyer's own level (Heroic for gold, rarely a Legendary for Hunter's Marks, never Unique nor Mythic), materials of
-- the buyer's level plus one local material of the region he stands in, and consumables (shops audit 2026-12-15 P2-P4). Every offer has a per-character limit per visit; whatever he sells is
-- never sold back for gold (`ns`, no gold or mark laundering); owner 2026-10-31 (Data/Binding): goods for gold are
-- free and gear for gold binds on equip, everything for marks binds on pickup. No Robux, no Dragon Shards.
-- Balance numbers: tools/balance_reasons.luau (BALANCE_MODULES, session S159w); the checks in
-- tests/wanderingmerchant.spec.luau.

export type Currency = "gold" | "marks"
export type Kind =
	"gear" -- `slot` = Data/LootTables.bossSlots slot: an item of that slot for the buyer's class (Logic.pickGear)
	| "item" -- `id` = Data/Items id, `n` per purchase
	| "potion" -- `id` = "hp" | "resource": `n` potions of the quality the level gets (Logic/LoginReward.potionQuality)
	| "blessing" -- `id` = Data/Blessings line picked for the visit, `rarity` its rarity
	| "dye" -- `id` = Data/Cosmetics id (obtain.merchant)
-- the window's two groups (audit P5): the rarity and the gear, the supplies and the materials
export type Group = "gear" | "goods"

-- One offer of a visit's stock (Logic/WanderingMerchant.stock). `key` is unique within the visit.
export type Offer = {
	key: string,
	kind: Kind,
	group: Group,
	id: string?,
	slot: string?,
	rarity: number?,
	n: number,
	currency: Currency,
	price: number?, -- fixed price
	perLevel: number?, -- price x the item level (gear: the item's level; others: the buyer's level in the band)
	minLevel: number, -- character level needed
	limit: number, -- purchases per character per visit
	rare: boolean?, -- the visit's rarity (on top of the window, in the arrival's announcement)
}

-- A pool entry the stock draws from (materials, consumables, local materials, the rarity): `weight` = chance to be
-- drawn, `minLevel` = the character level needed (audit P3: a buyer below it does not get the entry drawn).
export type PoolEntry = {
	key: string,
	kind: Kind,
	id: string,
	n: number,
	currency: Currency,
	price: number?,
	perLevel: number?,
	minLevel: number,
	limit: number,
	weight: number,
	rarity: number?, -- blessings
}

-- A place of the caravan (map-relative studs): the merchant stands at (x, z) facing `facing` degrees (front = (-sin,
-- -cos) like the city plan), the wagon `behind` studs behind his back. City squares: open ground off the streets and
-- NPCs (tests/wanderingmerchant.spec, Logic/TownTerrain.isOpen); regions: 10 studs south of a respawn point, inside
-- its no-monster circle (Data/Areas avoid).
export type Spot = { id: string, map: string, x: number, z: number, facing: number }

local function spot(id: string, map: string, x: number, z: number, facing: number): Spot
	return table.freeze({ id = id, map = map, x = x, z = z, facing = facing })
end

local SPOTS: { Spot } = {
	-- the city (levels 1-100): the market square and the squares by the gates
	-- R06 (plan B, Miasto Dwóch Brzegów): the market square on the east bank, the squares of three gates and the
	-- Cathedral Square
	spot("rynek", "city", 200, 100, 0),
	spot("placPolnocny", "city", -363, -266, 0),
	spot("placZachodni", "city", -420, 54, 0),
	spot("placPoludniowy", "city", -66, 418, 0),
	spot("placSwiatynny", "city", -117, 68, 0),
	-- the regions: by the respawn camps (Data/Terrain respawns, the Meadows' in Data/Terrain/meadows flats)
	spot("meadowsGate", "meadows", -700, 40, 0),
	-- R13: on the merchants' waystation's open yard south-east of the respawn point (Data/WorldModels
	-- merchant_waystation: by (120, 310) the caravan's wagon stood in its campfire's ring and benches)
	spot("meadowsTrail", "meadows", 131, 284, 0),
	spot("meadowsDiggings", "meadows", 395, -140, 0),
	spot("duskwoodGate", "duskwood", -700, 62, 0),
	spot("duskwoodMarsh", "duskwood", 112, 94, 0),
	spot("duskwoodCrossroads", "duskwood", 400, -252, 0),
	spot("ashenGate", "ashen", -700, 62, 0),
	spot("ashenOasis", "ashen", -110, 40, 0),
	spot("ashenCamp", "ashen", 296, 260, 0),
	spot("frostpeakGate", "frostpeak", -700, 66, 0),
	spot("frostpeakPass", "frostpeak", -130, 50, 0),
	spot("frostpeakHold", "frostpeak", 430, 54, 0),
}

-- Level bands of the maps (the same as Data/Maps minLevel / maxLevel, tests/wanderingmerchant.spec), for the wiki only:
-- audit P3 (2026-12-15) the goods follow the buyer's level, the place adds only its local materials (LOCAL).
local BANDS: { [string]: { number } } = {
	city = { 1, 100 },
	meadows = { 1, 20 },
	duskwood = { 20, 45 },
	ashen = { 45, 70 },
	frostpeak = { 70, 100 },
}

-- Chance of each map to get the visit (then a spot of the map, uniform); never the same spot twice in a row.
local MAP_WEIGHTS: { [string]: number } = { city = 2, meadows = 1, duskwood = 1, ashen = 1, frostpeak = 1 }

-- Materials (2 a visit, different): rare essences, ores, herbs and fish. Gold ~3-4x their merchant value; the
-- essences 1 a visit (the upgrade path stays on the loot and the Huntmaster's weekly limits, Data/HuntShop).
local MATERIALS: { PoolEntry } = {
	{
		key = "mat_dust",
		kind = "item",
		id = "essence_dust",
		n = 20,
		currency = "gold",
		price = 600,
		minLevel = 1,
		limit = 1,
		weight = 3,
	},
	{
		key = "mat_shard",
		kind = "item",
		id = "essence_shard",
		n = 5,
		currency = "gold",
		price = 1200,
		minLevel = 20,
		limit = 1,
		weight = 3,
	},
	{
		key = "mat_crystal",
		kind = "item",
		id = "essence_crystal",
		n = 1,
		currency = "gold",
		price = 1500,
		minLevel = 45,
		limit = 1,
		weight = 2,
	},
	{
		key = "mat_moonpetal",
		kind = "item",
		id = "herb_moonpetal",
		n = 3,
		currency = "gold",
		price = 1200,
		minLevel = 30,
		limit = 2,
		weight = 2,
	},
	{
		key = "mat_goldfin",
		kind = "item",
		id = "fish_goldfin",
		n = 2,
		currency = "gold",
		price = 2000,
		minLevel = 30,
		limit = 2,
		weight = 1,
	},
	-- owner 2026-12-10: no ore from any NPC (silver, mithril and adamantite offers removed; mined or bought from players)
}

-- Consumables (3 a visit, different). Potions: 10 of the level's quality at 80 % of the alchemist's price
-- (`price` = the share, Logic.priceOf); a blessing of a line picked for the visit (Heroic, 30 min); stones; rarely a
-- the Scroll of Protection moved to the rarity (RARE).
local CONSUMABLES: { PoolEntry } = {
	{
		key = "con_potion_hp",
		kind = "potion",
		id = "hp",
		n = 10,
		currency = "gold",
		price = 0.8,
		minLevel = 1,
		limit = 3,
		weight = 3,
	},
	{
		key = "con_potion_resource",
		kind = "potion",
		id = "resource",
		n = 10,
		currency = "gold",
		price = 0.8,
		minLevel = 1,
		limit = 3,
		weight = 3,
	},
	{
		key = "con_blessing",
		kind = "blessing",
		id = "line",
		n = 1,
		currency = "gold",
		perLevel = 60,
		minLevel = 20,
		limit = 2,
		weight = 3,
		rarity = 3,
	},
	{
		key = "con_stone_map",
		kind = "item",
		id = "stone_map",
		n = 3,
		currency = "gold",
		price = 2100, -- owner 2026-12-11: stones dearer (Portal Master 3 x 800)
		minLevel = 1,
		limit = 2,
		weight = 2,
	},
}

-- Local materials (audit P3): one a visit at a region's spot (none in the city), whatever the buyer's level: the
-- region's rare smith material (1 for ~8x its value) or a monster part of its Legendary recipes (~4x its value).
local function loc(key: string, id: string, n: number, price: number): PoolEntry
	return {
		key = key,
		kind = "item",
		id = id,
		n = n,
		currency = "gold",
		price = price,
		minLevel = 1,
		limit = 1,
		weight = 1,
	}
end
local LOCAL: { [string]: { PoolEntry } } = {
	meadows = { loc("loc_heartwood", "rare_heartwood", 1, 320), loc("loc_bearclaw", "bear_claw", 5, 200) },
	duskwood = { loc("loc_moonshard", "rare_moonshard", 1, 720), loc("loc_entbark", "ent_bark", 5, 560) },
	ashen = { loc("loc_emberheart", "rare_emberheart", 1, 1600), loc("loc_wyvernhide", "wyvern_hide", 5, 1300) },
	frostpeak = { loc("loc_frostcore", "rare_frostcore", 1, 3200), loc("loc_rimecrystal", "rime_crystal", 5, 2400) },
}

-- The rarity of the stop (audit P2): one a visit, on top of the window in a gold frame and named in the arrival's
-- announcement. `kind = "gear"`: a slot of its own (not one of the 3 gear offers) at `gearRarity`; the others as the
-- pools; "dye": one of `dyes`.
local DYE_PRICE = 12000
local RARE: { PoolEntry } = {
	{
		key = "rare",
		kind = "gear",
		id = "gear",
		n = 1,
		currency = "gold",
		minLevel = 1,
		limit = 1,
		weight = 6,
	},
	{
		key = "rare",
		kind = "item",
		id = "legend_core",
		n = 1,
		currency = "marks",
		price = 150,
		minLevel = 60,
		limit = 1,
		weight = 1,
	},
	{
		key = "rare",
		kind = "item",
		id = "scroll_protection",
		n = 1,
		currency = "gold",
		perLevel = 400,
		minLevel = 20,
		limit = 1,
		weight = 2,
	},
	{
		key = "rare",
		kind = "dye",
		id = "dye",
		n = 1,
		currency = "gold",
		price = DYE_PRICE,
		minLevel = 1,
		limit = 1,
		weight = 2,
	},
}

local GROUPS: { Group } = { "gear", "goods" }

export type GearPrice = { currency: Currency, perLevel: number?, price: number? }
-- by rarity: gold = perLevel x item level; audit P4 (2026-12-15): a Heroic about 3x the smith's cost of one
-- (ItemValue 8 x L x 6 x 0.8 x 2.25 = ~86 x L), not 12x; the Legendary for Hunter's Marks only (the Huntmaster's
-- Heroic chest is 200)
local GEAR_PRICES: { [number]: GearPrice } = {
	[3] = { currency = "gold", perLevel = 260 },
	[4] = { currency = "marks", price = 400 },
}

return table.freeze({
	-- the clock (UTC): a visit starts at offset + k x interval and lasts `duration`
	schedule = table.freeze({
		interval = 3 * 3600, -- every 3 h
		offset = 5400, -- 01:30, 04:30, ..., 22:30 UTC: off the full hours of the other events
		duration = 45 * 60, -- 45 min
		warn = table.freeze({ 600 }), -- announcements before the arrival (seconds, descending; audit R01 P4: 10 min only)
		leaving = 300, -- "he packs up" this many seconds before the end
		-- audit R01 P4 (world events): the banners a visit shows, 2 instead of 5 (the warning and the arrival; the
		-- calendar of the Timers panel and the map caption tell the rest)
		banners = table.freeze({ warn = true, arrive = true, leaving = false, left = false }),
		salt = 4111, -- moves the seed away from other seeded rolls
	}),
	npc = "wanderer", -- Data/Npcs id (Npcs.WANDERER, outside Npcs.list: it has no fixed place)
	spots = table.freeze(SPOTS),
	bands = table.freeze(BANDS),
	mapWeights = table.freeze(MAP_WEIGHTS),
	-- the tab order of the window
	groups = table.freeze(GROUPS),
	gear = table.freeze({
		count = 3, -- offers a visit, different slots (weights of Data/LootTables.bossSlots)
		-- audit P4: Rarities.HEROIC / LEGENDARY, no Unique, never Mythic (tests/wanderingmerchant.spec)
		rarity = table.freeze({ [3] = 97, [4] = 3 }) :: { [number]: number },
		-- the rarity's gear (RARE): Legendary about 15 %
		rareRarity = table.freeze({ [3] = 85, [4] = 15 }) :: { [number]: number },
		-- price by rarity (GEAR_PRICES)
		price = table.freeze(GEAR_PRICES),
		limit = 1, -- the item level is the buyer's own (Logic.ilvlOf)
	}),
	materials = table.freeze(MATERIALS),
	materialCount = 2,
	localMaterials = table.freeze(LOCAL),
	consumables = table.freeze(CONSUMABLES),
	consumableCount = 3,
	rare = table.freeze(RARE),
	-- the caravan dyes (Data/Cosmetics obtain.merchant), account-wide, for gold: only as the rarity of a stop
	dyes = table.freeze({ "dye_caravan_saffron", "dye_caravan_plum", "dye_caravan_teal", "dye_caravan_rust" }),
	dyePrice = DYE_PRICE,
	blessingLines = table.freeze({ "warrior", "hunter", "sage", "guardian", "fortune" }),
	-- the caravan's look (WanderingMerchantService; looks, not balance)
	look = table.freeze({
		behind = 7, -- studs from the merchant to the wagon's centre
		canvas = "#D8A43A",
		canvas2 = "#7A3E5A",
		wood = "#5A3E26",
		mule = "#7A6A5A",
	}),
})
