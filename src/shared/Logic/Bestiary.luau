--!strict
-- Bestiary (S151c, docs/DESIGN.md §20c; data in Data/Bestiary). Pure: the kills and the drops seen of every entry in
-- the character's achievement branch, the tiers, the bestiary points, the family bonus, the region progress and the
-- view model of the window's tab. AchievementService feeds the kills and drops in and writes the changed leaves.
--
-- Save (no migration, AccountSchema template + reconcile), inside character.ach:
--   b  = { [entryId] = kills }                       (every variant counts; bosses: rewarded wins)
--   bd = { [entryId] = { [itemId] = true } }         (the drops of the entry seen by this character)
--   bv = { [entryId] = { [variant] = kills } }       (powroty/bestiariusz: the named variants, "elite" / "elite2")
-- powroty/bestiariusz 2026-12-15: four tiers (Data/Bestiary.REVEAL: look, combat, weaknesses, master); the tiers follow
-- from the raw kills, so a save from the old 10/100/1000 tiers shows the new ones at once. The tile shows the step to
-- the next tier (pct, the dots), an unknown one its levels (a silhouette); the window filters all / unknown / close
-- to the next tier (Data/Bestiary.NEAR); the details are sections (combat with the Elite II ability, weaknesses,
-- drops from their first drop with how often they fall from the master tier, the named variants, the lore) and
-- `where` points the world map at the creature's home.

local AreaAdvice = require("./AreaAdvice")
local Bosses = require("../Data/Bosses")
local Data = require("../Data/Bestiary")
local Maps = require("../Data/Maps")
local Monsters = require("../Data/Monsters")
local Portals = require("../Data/Portals")
local WorldBossData = require("../Data/WorldBoss")

type Entry = Data.Entry

export type Branch = {
	b: { [string]: number },
	bd: { [string]: { [string]: boolean } },
	bv: { [string]: { [string]: number } },
}
export type Kill = { id: string, kills: number, from: number, to: number } -- tiers before and after
export type Line = { key: string, args: { [string]: any }? }
-- A drop: `seen` from its first drop; `freq` (master tier) "often" | "sometimes" | "rarely" (best.freq.<freq>).
export type Drop = { id: string, seen: boolean, freq: string? }
-- A named variant (Elite, Elite II): its name once one was slain.
export type Variant = { variant: string, kills: number, nameKey: string? }
export type Ability = { id: string, nameKey: string, hintKey: string }
export type Row = {
	id: string,
	boss: boolean,
	known: boolean, -- killed at least once (the name shows)
	nameKey: string?, -- nil while unknown
	levels: { min: number, max: number }, -- shown on an unknown tile too (the silhouette's "Lv 10-15")
	kills: number,
	tier: number,
	tiers: number, -- how many tiers
	goal: number, -- the next tier's kills (the last tier's when mastered)
	pct: number, -- 0..1 towards the next tier
	mastered: boolean,
	near: boolean, -- known, not mastered, at most Data/Bestiary.NEAR of the step missing
}
export type Step = { goal: number, points: number, done: boolean, key: string }
export type View = Row & {
	region: string,
	placeKey: string, -- the map it lives on
	family: string?, -- shown from the first kill
	cave: boolean?,
	left: number, -- kills to the next tier (0 when mastered)
	nextKey: string?, -- the next tier's name (best.tier.<n>)
	attack: { Line }?, -- REVEAL.combat: melee / ranged, physical / magic
	ability: Ability?, -- REVEAL.combat: the Elite II ability and what to do
	weak: { Line }?, -- REVEAL.weak
	defence: string?, -- REVEAL.weak: the family defence trait (Data/Families)
	drops: { Drop }, -- every drop (unseen ones "???"), how often from REVEAL.master
	dropsSeen: number,
	variants: { Variant }, -- empty for a creature without elites
	variantsSeen: number,
	loreKey: string?, -- REVEAL.master
	steps: { Step },
	familyPct: number, -- the character's bonus against the family now
}
export type Summary = { known: number, total: number, mastered: number }
-- Where the world map opens for an entry (NavTarget.Focus): the map, the point and the card.
export type Where = { map: string, x: number, z: number, card: { kind: string, id: string, extra: any? }? }
export type RegionRow = { region: string, done: number, max: number, pct: number, complete: boolean, known: number }
-- Owner 2026-12-09 (the statistics book: the bestiary by map): the entries of one map of a region (`place` "open" the
-- region's map, "cave" its cave, "dungeon" its boss dungeon), `key` the map's name, `known` of `total` killed once.
export type Place = { id: string, place: string, key: string, known: number, total: number, rows: { Row } }

local Bestiary = {}

local function number(value: any): number
	if type(value) ~= "number" or value ~= value or value < 0 or value == math.huge then
		return 0
	end
	return math.floor(value)
end

-- Repairs the bestiary tables of a character achievement branch in place (garbage -> empty, bad numbers -> 0).
function Bestiary.repair(branch: any)
	if type(branch) ~= "table" then
		return
	end
	if type(branch.b) ~= "table" then
		branch.b = {}
	end
	if type(branch.bd) ~= "table" then
		branch.bd = {}
	end
	if type(branch.bv) ~= "table" then
		branch.bv = {}
	end
	for id, set in branch.bv do
		if type(set) ~= "table" then
			branch.bv[id] = {}
		else
			for variant, value in set do
				if type(value) ~= "number" or number(value) ~= value then
					set[variant] = number(value)
				end
			end
		end
	end
	for id, value in branch.b do
		if type(value) ~= "number" or number(value) ~= value then
			branch.b[id] = number(value)
		end
	end
	for id, set in branch.bd do
		if type(set) ~= "table" then
			branch.bd[id] = {}
		end
	end
end

local function killsOf(branch: any, id: string): number
	local b = if type(branch) == "table" and type(branch.b) == "table" then branch.b else nil
	return if b then number(b[id]) else 0
end

-- The tier an entry reaches with `kills` (0 = none).
function Bestiary.tierOf(entry: Entry, kills: number): number
	local tier = 0
	for i, goal in entry.tiers do
		if kills >= goal then
			tier = i
		end
	end
	return tier
end

function Bestiary.kills(branch: any, id: string): number
	return killsOf(branch, id)
end

function Bestiary.tier(branch: any, id: string): number
	local entry = Data.get(id)
	return if entry then Bestiary.tierOf(entry, killsOf(branch, id)) else 0
end

function Bestiary.mastered(branch: any, entry: Entry): boolean
	return Bestiary.tierOf(entry, killsOf(branch, entry.id)) >= #entry.tiers
end

-- Adds `n` kills (default 1) of entry `id`. Nil for an unknown id or a bad count; otherwise the kills and the tiers
-- before and after (a crossed tier: to > from).
function Bestiary.addKill(branch: any, id: string, n: number?): Kill?
	local entry = Data.get(id)
	local count = if n == nil then 1 else number(n)
	if not entry or count <= 0 or type(branch) ~= "table" then
		return nil
	end
	Bestiary.repair(branch)
	local old = number(branch.b[id])
	local new = old + count
	branch.b[id] = new
	return { id = id, kills = new, from = Bestiary.tierOf(entry, old), to = Bestiary.tierOf(entry, new) }
end

-- Counts one kill of a named variant ("elite" / "elite2") of entry `id`; nil for an unknown id, a variant the entry
-- has not or a bad branch. Otherwise the variant's kills now (1 = the first one: a new name in the book).
function Bestiary.addVariant(branch: any, id: string, variant: any): number?
	local entry = Data.get(id)
	if not entry or type(variant) ~= "string" or not table.find(entry.variants, variant) or type(branch) ~= "table" then
		return nil
	end
	Bestiary.repair(branch)
	local set = branch.bv[id]
	if not set then
		set = {}
		branch.bv[id] = set
	end
	local n = number(set[variant]) + 1
	set[variant] = n
	return n
end

-- Marks the drops of entry `id` seen; only ids the entry can drop count. Returns the newly seen ids.
function Bestiary.addDrops(branch: any, id: string, ids: any): { string }
	local out: { string } = {}
	local entry = Data.get(id)
	if not entry or type(branch) ~= "table" or type(ids) ~= "table" then
		return out
	end
	Bestiary.repair(branch)
	local set = branch.bd[id]
	for _, itemId in ids :: { any } do
		if type(itemId) == "string" and table.find(entry.drops, itemId) and not (set and set[itemId] == true) then
			if not set then
				set = {}
				branch.bd[id] = set
			end
			set[itemId] = true
			table.insert(out, itemId)
		end
	end
	return out
end

-- Points ------------------------------------------------------------------------------------------------------------

function Bestiary.pointsOf(entry: Entry, tier: number): number
	local total = 0
	for i = 1, math.min(tier, #entry.points) do
		total += entry.points[i]
	end
	return total
end

-- The bestiary points of a character branch (every reached tier).
function Bestiary.points(branch: any): number
	local total = 0
	for _, entry in Data.list do
		total += Bestiary.pointsOf(entry, Bestiary.tierOf(entry, killsOf(branch, entry.id)))
	end
	return total
end

function Bestiary.pointsMax(): number
	local total = 0
	for _, entry in Data.list do
		total += Bestiary.pointsOf(entry, #entry.tiers)
	end
	return total
end

-- Family bonus ----------------------------------------------------------------------------------------------------------

-- % damage against each family: FAMILY_PCT per mastered entry, at most FAMILY_CAP (families without one are absent).
function Bestiary.familyBonus(branch: any): { [string]: number }
	local out: { [string]: number } = {}
	for _, entry in Data.list do
		if Bestiary.mastered(branch, entry) then
			out[entry.family] = math.min(Data.FAMILY_CAP, (out[entry.family] or 0) + Data.FAMILY_PCT)
		end
	end
	return out
end

-- Regions -------------------------------------------------------------------------------------------------------------

-- (tiers reached, tiers in all) of a region.
function Bestiary.regionProgress(branch: any, region: string): (number, number)
	local done, max = 0, 0
	for _, entry in Data.forRegion(region) do
		done += Bestiary.tierOf(entry, killsOf(branch, entry.id))
		max += #entry.tiers
	end
	return done, max
end

function Bestiary.regionComplete(branch: any, region: string): boolean
	local done, max = Bestiary.regionProgress(branch, region)
	return max > 0 and done >= max
end

-- The complete regions in world order.
function Bestiary.completeRegions(branch: any): { string }
	local out: { string } = {}
	for _, region in Data.REGIONS do
		if Bestiary.regionComplete(branch, region) then
			table.insert(out, region)
		end
	end
	return out
end

function Bestiary.regions(branch: any): { RegionRow }
	local out: { RegionRow } = {}
	for _, region in Data.REGIONS do
		local done, max = Bestiary.regionProgress(branch, region)
		local known = 0
		for _, entry in Data.forRegion(region) do
			if killsOf(branch, entry.id) > 0 then
				known += 1
			end
		end
		table.insert(out, {
			region = region,
			done = done,
			max = max,
			pct = if max > 0 then done / max else 0,
			complete = max > 0 and done >= max,
			known = known,
		})
	end
	return out
end

-- Weaknesses ----------------------------------------------------------------------------------------------------------

-- The ratio over which armour or magic resistance counts as the weaker side.
local SIDE = 1.15

local function elementsOf(entry: Entry): { string }
	local out: { string } = {}
	if entry.boss then
		local def = Bosses.get(entry.id)
		for _, attack in (if def then def.attacks else {}) :: { any } do
			if attack.element and not table.find(out, attack.element) then
				table.insert(out, attack.element)
			end
		end
		table.sort(out)
	else
		local def = Monsters.get(entry.id)
		if def and def.element then
			table.insert(out, def.element)
		end
	end
	return out
end

-- What helps against the entry, from its numbers (armour against magic resistance, dodge, the element of its blows).
function Bestiary.weaknesses(entry: Entry): { Line }
	local out: { Line } = {}
	local defMul, mresMul, dodge = 1, 1, 0
	if entry.boss then
		local def = Bosses.get(entry.id)
		if def then
			defMul, mresMul = def.defMul, def.mresMul or 1
		end
	else
		local def = Monsters.get(entry.id)
		if def then
			defMul, mresMul, dodge = def.defMul, def.mresMul, def.dodge
		end
	end
	if defMul > mresMul * SIDE then
		table.insert(out, { key = "best.weak.magic" })
	elseif mresMul > defMul * SIDE then
		table.insert(out, { key = "best.weak.phys" })
	elseif defMul >= 1.3 and mresMul >= 1.3 then
		table.insert(out, { key = "best.weak.tough" })
	end
	if dodge > 0 then
		table.insert(out, { key = "best.weak.skills", args = { n = dodge } })
	end
	for _, element in elementsOf(entry) do
		table.insert(out, { key = "best.weak.element", args = { element = `element.{element}` } })
	end
	if #out == 0 then
		table.insert(out, { key = "best.weak.none" })
	end
	return out
end

local function attackOf(entry: Entry): { Line }
	local attack, kind = "melee", "phys"
	if entry.boss then
		local def = Bosses.get(entry.id)
		if def then
			attack, kind = def.attack, def.damageKind
		end
	else
		local def = Monsters.get(entry.id)
		if def then
			attack, kind = def.attack, def.damageKind
		end
	end
	return { { key = `best.attack.{attack}` }, { key = `best.damage.{kind}` } }
end

local function defenceOf(entry: Entry): string?
	if entry.boss then
		return nil
	end
	local def = Monsters.get(entry.id)
	return if def then def.defence else nil
end

-- View ----------------------------------------------------------------------------------------------------------------

function Bestiary.row(branch: any, entry: Entry): Row
	local kills = killsOf(branch, entry.id)
	local tier = Bestiary.tierOf(entry, kills)
	local tiers = #entry.tiers
	local mastered = tier >= tiers
	local goal = entry.tiers[math.min(tier + 1, tiers)]
	local from = if tier > 0 and not mastered then entry.tiers[tier] else 0
	local pct = if mastered then 1 else math.clamp((kills - from) / math.max(1, goal - from), 0, 1)
	local near = kills > 0 and not mastered and (goal - kills) <= math.max(1, (goal - from) * Data.NEAR)
	return {
		id = entry.id,
		boss = entry.boss,
		known = kills > 0,
		nameKey = if kills > 0 then entry.nameKey else nil,
		levels = entry.levels,
		kills = kills,
		tier = tier,
		tiers = tiers,
		goal = goal,
		pct = pct,
		mastered = mastered,
		near = near,
	}
end

-- The window's filters: "all", "unknown" (never slain), "near" (close to the next tier).
Bestiary.FILTERS = table.freeze({ "all", "unknown", "near" })

function Bestiary.passes(row: Row, filter: string): boolean
	if filter == "unknown" then
		return not row.known
	elseif filter == "near" then
		return row.near
	end
	return true
end

-- Known (slain once) and mastered entries of all.
function Bestiary.summary(branch: any): Summary
	local known, mastered = 0, 0
	for _, entry in Data.list do
		local kills = killsOf(branch, entry.id)
		if kills > 0 then
			known += 1
		end
		if Bestiary.tierOf(entry, kills) >= #entry.tiers then
			mastered += 1
		end
	end
	return { known = known, total = #Data.list, mastered = mastered }
end

-- The rows of a region in the data order (the monsters by level, then the bosses).
function Bestiary.rows(branch: any, region: string): { Row }
	local out: { Row } = {}
	for _, entry in Data.forRegion(region) do
		table.insert(out, Bestiary.row(branch, entry))
	end
	return out
end

local PLACES = { "open", "cave", "dungeon" }

local function placeOf(entry: Entry): string
	local dungeon = Bosses.forRegion(entry.region)
	if entry.boss and dungeon ~= nil and entry.id == dungeon.id then
		return "dungeon"
	end
	return if entry.cave then "cave" else "open"
end

local function placeKey(region: string, place: string): string
	if place == "cave" then
		return `map.{region}_cave.name`
	elseif place == "dungeon" then
		return `map.dungeon_{region}.name`
	end
	return `map.{region}.name`
end

-- The name key of the map entry `id` lives on (nil for an unknown id).
function Bestiary.placeKey(id: string): string?
	local entry = Data.get(id)
	return if entry then placeKey(entry.region, placeOf(entry)) else nil
end

-- Owner 2026-12-09 ("zakładka z nazwą mapy i na niej są potwory ... tam też będą bossy"): the entries of a region under
-- the map they live on, in the world's order: the region's map (its monsters and a world boss), its cave, then its
-- dungeon (the dungeon boss). A map without entries is left out.
function Bestiary.places(branch: any, region: string): { Place }
	local groups: { [string]: { Row } } = { open = {}, cave = {}, dungeon = {} }
	for _, entry in Data.forRegion(region) do
		table.insert(groups[placeOf(entry)], Bestiary.row(branch, entry))
	end
	local out: { Place } = {}
	for _, place in PLACES do
		local rows = groups[place]
		if #rows > 0 then
			local known = 0
			for _, row in rows do
				if row.known then
					known += 1
				end
			end
			table.insert(out, {
				id = `{region}_{place}`,
				place = place,
				key = placeKey(region, place),
				known = known,
				total = #rows,
				rows = rows,
			})
		end
	end
	return out
end

-- The word for how often a drop falls (best.freq.<word>).
function Bestiary.freq(chance: number): string
	if chance >= Data.FREQ.often then
		return "often"
	elseif chance >= Data.FREQ.sometimes then
		return "sometimes"
	end
	return "rarely"
end

local function abilityOf(entry: Entry): Ability?
	local id = entry.ability
	if not id then
		return nil
	end
	return { id = id, nameKey = `ability.{id}.name`, hintKey = `best.ability.{id}` }
end

-- The lowest and highest level of the creatures of a map (its heading).
function Bestiary.placeLevels(place: Place): { min: number, max: number }
	local low, high = math.huge, 0
	for _, row in place.rows do
		low = math.min(low, row.levels.min)
		high = math.max(high, row.levels.max)
	end
	return { min = if low == math.huge then 0 else low, max = high }
end

-- Everything the window shows of entry `id`, as far as its tier reveals it (nil for an unknown id).
function Bestiary.view(branch: any, id: string): View?
	local entry = Data.get(id)
	if not entry then
		return nil
	end
	local row: any = Bestiary.row(branch, entry)
	local tier = row.tier
	row.region = entry.region
	row.placeKey = placeKey(entry.region, placeOf(entry))
	row.family = if row.known then entry.family else nil
	row.cave = if row.known then entry.cave else nil
	row.left = if row.mastered then 0 else math.max(0, row.goal - row.kills)
	row.nextKey = if row.mastered then nil else `best.tier.{tier + 1}`
	if tier >= Data.REVEAL.combat then
		row.attack = attackOf(entry)
		row.ability = abilityOf(entry)
	end
	if tier >= Data.REVEAL.weak then
		row.weak = Bestiary.weaknesses(entry)
		row.defence = defenceOf(entry)
	end
	local seen = if type(branch) == "table" and type(branch.bd) == "table" then branch.bd[id] else nil
	local master = tier >= Data.REVEAL.master
	local drops: { Drop } = {}
	local dropsSeen = 0
	for _, itemId in entry.drops do
		local was = type(seen) == "table" and seen[itemId] == true
		if was then
			dropsSeen += 1
		end
		local chance = entry.chance[itemId]
		table.insert(drops, {
			id = itemId,
			seen = was,
			freq = if master and was and chance then Bestiary.freq(chance) else nil,
		})
	end
	row.drops = drops
	row.dropsSeen = dropsSeen
	local counts = if type(branch) == "table" and type(branch.bv) == "table" then branch.bv[id] else nil
	local variants: { Variant } = {}
	local variantsSeen = 0
	local def = if entry.boss then nil else Monsters.get(entry.id)
	for _, variant in entry.variants do
		local n = if type(counts) == "table" then number(counts[variant]) else 0
		if n > 0 then
			variantsSeen += 1
		end
		table.insert(variants, {
			variant = variant,
			kills = n,
			nameKey = if n > 0 and def then (def.nameKeys :: any)[variant] else nil,
		})
	end
	row.variants = variants
	row.variantsSeen = variantsSeen
	row.loreKey = if master then entry.loreKey else nil
	local steps: { Step } = {}
	for i, goal in entry.tiers do
		table.insert(steps, { goal = goal, points = entry.points[i], done = tier >= i, key = `best.tier.{i}` })
	end
	row.steps = steps
	row.familyPct = Bestiary.familyBonus(branch)[entry.family] or 0
	return row :: View
end

-- Map ---------------------------------------------------------------------------------------------------------------

-- Where the world map opens for entry `id` (the search's places, Logic/MapSearch): a monster its lowest area, else the
-- cave it lives in; a dungeon boss the dungeon's gate; the world boss its barrow. Nil when none is known.
function Bestiary.where(id: string): Where?
	local entry = Data.get(id)
	if not entry then
		return nil
	end
	if entry.boss then
		local def = Bosses.get(id)
		if def and def.world then
			local spot = WorldBossData.spots[1]
			return if spot
				then { map = WorldBossData.map, x = spot.x, z = spot.z, card = { kind = "worldboss", id = spot.id } }
				else nil
		end
		local gate = Portals.get(`dungeon_{entry.region}`)
		return if gate
			then { map = gate.map, x = gate.x, z = gate.z, card = { kind = "dungeon", id = entry.region } }
			else nil
	end
	local card = { kind = "monster", id = id, extra = { variant = "normal" } }
	local area, mapId = AreaAdvice.forKind(id, 1)
	if area and mapId then
		local x, z = AreaAdvice.centre(area)
		return { map = mapId, x = x, z = z, card = card }
	end
	local cave = AreaAdvice.caveFor(id)
	local map = cave and Maps.get(cave.id)
	if cave and map then
		return { map = cave.id, x = map.spawn.x, z = map.spawn.z, card = card }
	end
	return nil
end

return Bestiary.tierOf(entry, killsOf(branch, entry.id)) >= #entry.tiers
end

-- Adds `n` kills (default 1) of entry `id`. Nil for an unknown id or a bad count; otherwise the kills and the tiers
-- before and after (a crossed tier: to > from).
function Bestiary.addKill(branch: any, id: string, n: number?): Kill?
	local entry = Data.get(id)
	local count = if n == nil then 1 else number(n)
	if not entry or count <= 0 or type(branch) ~= "table" then
		return nil
	end
	Bestiary.repair(branch)
	local old = number(branch.b[id])
	local new = old + count
	branch.b[id] = new
	return { id = id, kills = new, from = Bestiary.tierOf(entry, old), to = Bestiary.tierOf(entry, new) }
end

-- Counts one kill of a named variant ("elite" / "elite2") of entry `id`; nil for an unknown id, a variant the entry
-- has not or a bad branch. Otherwise the variant's kills now (1 = the first one: a new name in the book).
function Bestiary.addVariant(branch: any, id: string, variant: any): number?
	local entry = Data.get(id)
	if not entry or type(variant) ~= "string" or not table.find(entry.variants, variant) or type(branch) ~= "table" then
		return nil
	end
	Bestiary.repair(branch)
	local set = branch.bv[id]
	if not set then
		set = {}
		branch.bv[id] = set
	end
	local n = number(set[variant]) + 1
	set[variant] = n
	return n
end

-- Marks the drops of entry `id` seen; only ids the entry can drop count. Returns the newly seen ids.
function Bestiary.addDrops(branch: any, id: string, ids: any): { string }
	local out: { string } = {}
	local entry = Data.get(id)
	if not entry or type(branch) ~= "table" or type(ids) ~= "table" then
		return out
	end
	Bestiary.repair(branch)
	local set = branch.bd[id]
	for _, itemId in ids :: { any } do
		if type(itemId) == "string" and table.find(entry.drops, itemId) and not (set and set[itemId] == true) then
			if not set then
				set = {}
				branch.bd[id] = set
			end
			set[itemId] = true
			table.insert(out, itemId)
		end
	end
	return out
end

-- Points ------------------------------------------------------------------------------------------------------------

function Bestiary.pointsOf(entry: Entry, tier: number): number
	local total = 0
	for i = 1, math.min(tier, #entry.points) do
		total += entry.points[i]
	end
	return total
end

-- The bestiary points of a character branch (every reached tier).
function Bestiary.points(branch: any): number
	local total = 0
	for _, entry in Data.list do
		total += Bestiary.pointsOf(entry, Bestiary.tierOf(entry, killsOf(branch, entry.id)))
	end
	return total
end

function Bestiary.pointsMax(): number
	local total = 0
	for _, entry in Data.list do
		total += Bestiary.pointsOf(entry, #entry.tiers)
	end
	return total
end

-- Family bonus ----------------------------------------------------------------------------------------------------------

-- % damage against each family: FAMILY_PCT per mastered entry, at most FAMILY_CAP (families without one are absent).
function Bestiary.familyBonus(branch: any): { [string]: number }
	local out: { [string]: number } = {}
	for _, entry in Data.list do
		if Bestiary.mastered(branch, entry) then
			out[entry.family] = math.min(Data.FAMILY_CAP, (out[entry.family] or 0) + Data.FAMILY_PCT)
		end
	end
	return out
end

-- Regions -------------------------------------------------------------------------------------------------------------

-- (tiers reached, tiers in all) of a region.
function Bestiary.regionProgress(branch: any, region: string): (number, number)
	local done, max = 0, 0
	for _, entry in Data.forRegion(region) do
		done += Bestiary.tierOf(entry, killsOf(branch, entry.id))
		max += #entry.tiers
	end
	return done, max
end

function Bestiary.regionComplete(branch: any, region: string): boolean
	local done, max = Bestiary.regionProgress(branch, region)
	return max > 0 and done >= max
end

-- The complete regions in world order.
function Bestiary.completeRegions(branch: any): { string }
	local out: { string } = {}
	for _, region in Data.REGIONS do
		if Bestiary.regionComplete(branch, region) then
			table.insert(out, region)
		end
	end
	return out
end

function Bestiary.regions(branch: any): { RegionRow }
	local out: { RegionRow } = {}
	for _, region in Data.REGIONS do
		local done, max = Bestiary.regionProgress(branch, region)
		local known = 0
		for _, entry in Data.forRegion(region) do
			if killsOf(branch, entry.id) > 0 then
				known += 1
			end
		end
		table.insert(out, {
			region = region,
			done = done,
			max = max,
			pct = if max > 0 then done / max else 0,
			complete = max > 0 and done >= max,
			known = known,
		})
	end
	return out
end

-- Weaknesses ----------------------------------------------------------------------------------------------------------

-- The ratio over which armour or magic resistance counts as the weaker side.
local SIDE = 1.15

local function elementsOf(entry: Entry): { string }
	local out: { string } = {}
	if entry.boss then
		local def = Bosses.get(entry.id)
		for _, attack in (if def then def.attacks else {}) :: { any } do
			if attack.element and not table.find(out, attack.element) then
				table.insert(out, attack.element)
			end
		end
		table.sort(out)
	else
		local def = Monsters.get(entry.id)
		if def and def.element then
			table.insert(out, def.element)
		end
	end
	return out
end

-- What helps against the entry, from its numbers (armour against magic resistance, dodge, the element of its blows).
function Bestiary.weaknesses(entry: Entry): { Line }
	local out: { Line } = {}
	local defMul, mresMul, dodge = 1, 1, 0
	if entry.boss then
		local def = Bosses.get(entry.id)
		if def then
			defMul, mresMul = def.defMul, def.mresMul or 1
		end
	else
		local def = Monsters.get(entry.id)
		if def then
			defMul, mresMul, dodge = def.defMul, def.mresMul, def.dodge
		end
	end
	if defMul > mresMul * SIDE then
		table.insert(out, { key = "best.weak.magic" })
	elseif mresMul > defMul * SIDE then
		table.insert(out, { key = "best.weak.phys" })
	elseif defMul >= 1.3 and mresMul >= 1.3 then
		table.insert(out, { key = "best.weak.tough" })
	end
	if dodge > 0 then
		table.insert(out, { key = "best.weak.skills", args = { n = dodge } })
	end
	for _, element in elementsOf(entry) do
		table.insert(out, { key = "best.weak.element", args = { element = `element.{element}` } })
	end
	if #out == 0 then
		table.insert(out, { key = "best.weak.none" })
	end
	return out
end

local function attackOf(entry: Entry): { Line }
	local attack, kind = "melee", "phys"
	if entry.boss then
		local def = Bosses.get(entry.id)
		if def then
			attack, kind = def.attack, def.damageKind
		end
	else
		local def = Monsters.get(entry.id)
		if def then
			attack, kind = def.attack, def.damageKind
		end
	end
	return { { key = `best.attack.{attack}` }, { key = `best.damage.{kind}` } }
end

local function defenceOf(entry: Entry): string?
	if entry.boss then
		return nil
	end
	local def = Monsters.get(entry.id)
	return if def then def.defence else nil
end

-- View ----------------------------------------------------------------------------------------------------------------

function Bestiary.row(branch: any, entry: Entry): Row
	local kills = killsOf(branch, entry.id)
	local tier = Bestiary.tierOf(entry, kills)
	local tiers = #entry.tiers
	local mastered = tier >= tiers
	local goal = entry.tiers[math.min(tier + 1, tiers)]
	local from = if tier > 0 and not mastered then entry.tiers[tier] else 0
	local pct = if mastered then 1 else math.clamp((kills - from) / math.max(1, goal - from), 0, 1)
	local near = kills > 0 and not mastered and (goal - kills) <= math.max(1, (goal - from) * Data.NEAR)
	return {
		id = entry.id,
		boss = entry.boss,
		known = kills > 0,
		nameKey = if kills > 0 then entry.nameKey else nil,
		levels = entry.levels,
		kills = kills,
		tier = tier,
		tiers = tiers,
		goal = goal,
		pct = pct,
		mastered = mastered,
		near = near,
	}
end

-- The window's filters: "all", "unknown" (never slain), "near" (close to the next tier).
Bestiary.FILTERS = table.freeze({ "all", "unknown", "near" })

function Bestiary.passes(row: Row, filter: string): boolean
	if filter == "unknown" then
		return not row.known
	elseif filter == "near" then
		return row.near
	end
	return true
end

-- Known (slain once) and mastered entries of all.
function Bestiary.summary(branch: any): Summary
	local known, mastered = 0, 0
	for _, entry in Data.list do
		local kills = killsOf(branch, entry.id)
		if kills > 0 then
			known += 1
		end
		if Bestiary.tierOf(entry, kills) >= #entry.tiers then
			mastered += 1
		end
	end
	return { known = known, total = #Data.list, mastered = mastered }
end

-- The rows of a region in the data order (the monsters by level, then the bosses).
function Bestiary.rows(branch: any, region: string): { Row }
	local out: { Row } = {}
	for _, entry in Data.forRegion(region) do
		table.insert(out, Bestiary.row(branch, entry))
	end
	return out
end

local PLACES = { "open", "cave", "dungeon" }

local function placeOf(entry: Entry): string
	local dungeon = Bosses.forRegion(entry.region)
	if entry.boss and dungeon ~= nil and entry.id == dungeon.id then
		return "dungeon"
	end
	return if entry.cave then "cave" else "open"
end

local function placeKey(region: string, place: string): string
	if place == "cave" then
		return `map.{region}_cave.name`
	elseif place == "dungeon" then
		return `map.dungeon_{region}.name`
	end
	return `map.{region}.name`
end

-- The name key of the map entry `id` lives on (nil for an unknown id).
function Bestiary.placeKey(id: string): string?
	local entry = Data.get(id)
	return if entry then placeKey(entry.region, placeOf(entry)) else nil
end

-- Owner 2026-12-09 ("zakładka z nazwą mapy i na niej są potwory ... tam też będą bossy"): the entries of a region under
-- the map they live on, in the world's order: the region's map (its monsters and a world boss), its cave, then its
-- dungeon (the dungeon boss). A map without entries is left out.
function Bestiary.places(branch: any, region: string): { Place }
	local groups: { [string]: { Row } } = { open = {}, cave = {}, dungeon = {} }
	for _, entry in Data.forRegion(region) do
		table.insert(groups[placeOf(entry)], Bestiary.row(branch, entry))
	end
	local out: { Place } = {}
	for _, place in PLACES do
		local rows = groups[place]
		if #rows > 0 then
			local known = 0
			for _, row in rows do
				if row.known then
					known += 1
				end
			end
			table.insert(out, {
				id = `{region}_{place}`,
				place = place,
				key = placeKey(region, place),
				known = known,
				total = #rows,
				rows = rows,
			})
		end
	end
	return out
end

-- The lowest and highest level of the creatures of a map (its heading).
function Bestiary.placeLevels(place: Place): { min: number, max: number }
	local low, high = math.huge, 0
	for _, row in place.rows do
		low = math.min(low, row.levels.min)
		high = math.max(high, row.levels.max)
	end
	return { min = if low == math.huge then 0 else low, max = high }
end

-- Everything the window shows of entry `id`, as far as its tier reveals it (nil for an unknown id).
function Bestiary.view(branch: any, id: string): View?
	local entry = Data.get(id)
	if not entry then
		return nil
	end
	local row: any = Bestiary.row(branch, entry)
	local tier = row.tier
	row.region = entry.region
	row.family = if row.known then entry.family else nil
	if tier >= Data.REVEAL.portrait then
		row.levels = entry.levels
		row.cave = entry.cave
		row.attack = attackOf(entry)
	end
	if tier >= Data.REVEAL.drops then
		local seen = if type(branch) == "table" and type(branch.bd) == "table" then branch.bd[id] else nil
		local drops: { Drop } = {}
		for _, itemId in entry.drops do
			table.insert(drops, { id = itemId, seen = type(seen) == "table" and seen[itemId] == true })
		end
		row.drops = drops
		row.defence = defenceOf(entry)
	end
	if tier >= Data.REVEAL.weak then
		row.weak = Bestiary.weaknesses(entry)
	end
	local steps = {}
	for i, goal in entry.tiers do
		table.insert(steps, { goal = goal, points = entry.points[i], done = tier >= i })
	end
	row.steps = steps
	row.familyPct = Bestiary.familyBonus(branch)[entry.family] or 0
	return row :: View
end

return Bestiary
