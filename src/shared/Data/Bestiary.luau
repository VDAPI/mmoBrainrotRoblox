--!strict
-- Bestiary (S151c, docs/DESIGN.md §20c): the tab of the statistics book. Every monster kind (Data/Monsters) and
-- every boss (Data/Bosses.all, the world boss too) is one entry with four kill tiers; a tier reveals more of the entry
-- (REVEAL), gives bestiary points (counted with the achievement points) and the last tier ("mastered") adds a little
-- damage against the entry's family (FAMILY_PCT each, at most FAMILY_CAP per family; a hook vs_<family> like the item
-- lines, never in the pace model: the cap stays below the smallest Common vs_<family> line, tests/balance.spec).
-- A region is complete when every entry of it is mastered: its title (Data/Titles req bestiaryRegion, the block
-- "Bestiariusz"). Rules in Logic/Bestiary, the server in AchievementService.
-- powroty/bestiariusz 2026-12-15 (owner accepted the audit docs/zespol/powroty/audyt/ksiega): tiers 1/10/50/200
-- (bosses 1/3/10/25) instead of 10/100/1000: look, combat, weaknesses, master. The save keeps the raw kills, so every
-- character's tiers follow from its kills at once (no migration). The drops show from their first drop; the master tier
-- adds how often they fall (FREQ). An entry with elites lists its named variants (Elite, Elite II) and counts their
-- kills apart (save `bv`).
-- Not a balance module (tools/balance_reasons NOT_BALANCE "postęp"): milestones, the bonus is checked by its own test.

local Bosses = require("./Bosses")
local LootTables = require("./LootTables")
local Monsters = require("./Monsters")
local WorldBoss = require("./WorldBoss")

export type Entry = {
	id: string, -- the monster kind or boss id (the save key)
	boss: boolean,
	region: string, -- REGIONS id
	family: string,
	nameKey: string,
	levels: { min: number, max: number },
	cave: boolean, -- lives in the region's cave (monsters only)
	tiers: { number }, -- kills per tier (ascending)
	points: { number }, -- bestiary points per tier
	drops: { string }, -- item ids it can drop (materials; bosses also their named items), in data order
	-- audit lochy-R01 (P4): a dungeon boss's own named items (Legendary weapons, then Mythics): the "Boss loot" list
	-- with a tick at the ones seen, shown from the first kill
	loot: { string }?,
	-- powroty/bestiariusz: the chance of each drop per kill (a material's of the normal variant; an elite-only material
	-- its elite chance; a boss's named item NAMED_CHANCE), the Elite II ability, the named variants and the lore key
	chance: { [string]: number },
	ability: string?,
	variants: { string }, -- "elite", "elite2" (monsters with elites); empty otherwise
	loreKey: string, -- monster.<id>.lore / boss.<id>.lore (Localization)
}

-- The world order of the regions (Data/Monsters region 1-4 = this index).
local REGIONS: { string } = { "meadows", "duskwood", "ashen", "frostpeak" }

local TIERS = table.freeze({
	monster = table.freeze({ 1, 10, 50, 200 }),
	boss = table.freeze({ 1, 3, 10, 25 }),
})

local POINTS = table.freeze({
	monster = table.freeze({ 1, 3, 5, 10 }),
	boss = table.freeze({ 3, 5, 10, 25 }),
})

-- What each tier shows in the window (0 kills: a dark silhouette, "???" and the levels).
local REVEAL = table.freeze({
	look = 1, -- the name, the model, the map, the family, the levels
	combat = 2, -- melee / ranged, physical / magic, life and attack, the Elite II ability with what to do
	weak = 3, -- the weaknesses, the defence trait and the element of its attacks
	master = 4, -- how often the drops fall, the lore, the gold frame
})

-- The tile counts as "close to the next tier" when at most this share of the step is missing (the filter).
local NEAR = 0.2

-- How often a drop falls, in words (master tier): at least `often` per kill "often", at least `sometimes` "sometimes",
-- below "rarely"; a boss's named item (rolled against the rest of its pool) is NAMED_CHANCE.
local FREQ = table.freeze({ often = 0.25, sometimes = 0.05 })
local NAMED_CHANCE = 0.01

-- % damage against the family per mastered entry and the cap per family (a Common vs_<family> line rolls 5-12).
local FAMILY_PCT = 1
local FAMILY_CAP = 3

local list: { Entry } = {}
local byId: { [string]: Entry } = {}
local byRegion: { [string]: { Entry } } = {}

local function addUnique(out: { string }, id: string)
	if not table.find(out, id) then
		table.insert(out, id)
	end
end

local function monsterDrops(def: Monsters.MonsterDef): ({ string }, { [string]: number })
	local out: { string } = {}
	local chance: { [string]: number } = {}
	local loot = LootTables.get(def.lootTable)
	if loot then
		for _, m in loot.materials do
			addUnique(out, m.id)
			chance[m.id] = math.max(chance[m.id] or 0, m.chance)
		end
		for _, variant in Monsters.variantsOf(def) do
			if variant ~= "normal" then
				local extra: { LootTables.MaterialDrop } = loot.variantMaterials[variant] or {}
				for _, m in extra do
					addUnique(out, m.id)
					if chance[m.id] == nil then
						chance[m.id] = m.chance
					end
				end
			end
		end
	end
	return out, chance
end

local function bossChances(drops: { string }, materials: { LootTables.MaterialDrop }): { [string]: number }
	local chance: { [string]: number } = {}
	for _, id in drops do
		chance[id] = NAMED_CHANCE
	end
	for _, m in materials do
		chance[m.id] = m.chance
	end
	return chance
end

local function bossDrops(def: Bosses.BossDef): ({ string }, { [string]: number })
	local out: { string } = {}
	if def.world then
		local reward = WorldBoss.reward
		local byClass: { [string]: { string } } = reward.named.byClass :: any
		local classes: { string } = {}
		for class in byClass do
			table.insert(classes, class)
		end
		table.sort(classes)
		for _, class in classes do
			for _, id in byClass[class] do
				addUnique(out, id)
			end
		end
		for _, m in reward.materials do
			addUnique(out, m.id)
		end
		return out, bossChances(out, reward.materials :: any)
	end
	local loot = LootTables.bosses[def.id]
	if loot then
		-- audit lochy-R01 (P4): the named Legendary weapons first, then the named Mythics
		for _, id in LootTables.bossLegends(def.id) do
			addUnique(out, id)
		end
		for _, id in loot.named do
			addUnique(out, id)
		end
		for _, m in loot.materials do
			addUnique(out, m.id)
		end
		return out, bossChances(out, loot.materials)
	end
	return out, {}
end

-- Audit lochy-R01 (P4): the named items of a dungeon boss (nil for the world boss).
local function bossLoot(def: Bosses.BossDef): { string }?
	local loot = LootTables.bosses[def.id]
	if def.world or not loot then
		return nil
	end
	local out = LootTables.bossLegends(def.id)
	for _, id in loot.named do
		table.insert(out, id)
	end
	return out
end

local function add(entry: Entry)
	assert(byId[entry.id] == nil, `Bestiary: duplicate id {entry.id}`)
	byId[entry.id] = entry
	table.insert(list, entry)
	local forRegion = byRegion[entry.region]
	if not forRegion then
		forRegion = {}
		byRegion[entry.region] = forRegion
	end
	table.insert(forRegion, entry)
end

for index, region in REGIONS do
	-- the monsters of the region by their lowest level (the order a player meets them), then its bosses
	local kinds: { Monsters.MonsterDef } = {}
	for _, def in Monsters.list do
		if def.region == index then
			table.insert(kinds, def)
		end
	end
	table.sort(kinds, function(a: Monsters.MonsterDef, b: Monsters.MonsterDef): boolean
		if a.levels.min ~= b.levels.min then
			return a.levels.min < b.levels.min
		end
		return a.id < b.id
	end)
	for _, def in kinds do
		local drops, chance = monsterDrops(def)
		add({
			id = def.id,
			boss = false,
			region = region,
			family = def.family,
			nameKey = def.nameKeys.normal,
			levels = { min = def.levels.min, max = def.levels.max },
			cave = def.cave,
			tiers = TIERS.monster,
			points = POINTS.monster,
			drops = drops,
			chance = chance,
			ability = def.ability,
			variants = if def.king then { "elite" } elseif def.elites then { "elite", "elite2" } else {},
			loreKey = `monster.{def.id}.lore`,
		})
	end
	for _, def in Bosses.all do
		if def.region == region then
			local drops, chance = bossDrops(def)
			add({
				id = def.id,
				boss = true,
				region = region,
				family = def.family,
				nameKey = def.nameKey,
				levels = { min = def.level, max = def.level },
				cave = false,
				tiers = TIERS.boss,
				points = POINTS.boss,
				drops = drops,
				loot = bossLoot(def),
				chance = chance,
				ability = nil,
				variants = {},
				loreKey = `boss.{def.id}.lore`,
			})
		end
	end
end

return table.freeze({
	REGIONS = table.freeze(REGIONS),
	TIERS = TIERS,
	POINTS = POINTS,
	REVEAL = REVEAL,
	NEAR = NEAR,
	FREQ = FREQ,
	FAMILY_PCT = FAMILY_PCT,
	FAMILY_CAP = FAMILY_CAP,
	list = list,
	byId = byId,
	get = function(id: string): Entry?
		return byId[id]
	end,
	forRegion = function(region: string): { Entry }
		return byRegion[region] or {}
	end,
})
