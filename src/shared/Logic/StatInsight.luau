--!strict
-- What the character window says about each statistic (audyt R01 postac-okno P2-P4, owner 2026-12-15: "statystyki
-- mówią, co robią"). Pure; tested in tests/statinsight.spec.luau.
--   effect(id, values, level)   -> the arguments of "stat.<id>.effect", one sentence of what the stat does now
--                                  (armour and magic resistance as % of a monster's hit of the character's level)
--   hidden(id, value, resource) -> P3: a row that says nothing (0) or another class's resource (Mana for a Warrior)
--   summaryIds(group, ...)      -> P3: the two numbers a folded group shows in its header
--   pointMark(stat, plan, kind, ranged) -> P4: "main" (the direction's plan, a star) or "weak" (does not raise the
--                                  attack and is off the plan: a grey note) for a primary stat
--   pendingEffects(before, after, ...) -> P4: what the reserved points change, for the line over "Zatwierdź"
--   resetPrice(level)           -> P4: the gold price of the Scroll of Oblivion at the Teacher (the stat reset)

local CharacterPower = require("./CharacterPower")
local ShopPrice = require("./ShopPrice")
local Shops = require("../Data/Shops")
local Stats = require("../Data/Stats")

local StatInsight = {}

export type Kind = "phys" | "magic"
export type Resource = "mana" | "energy"

-- Rows of the other resource (P3): a Warrior or a Hunter never sees Mana, a Mage or a Cleric never Energy.
local RESOURCE_ROWS: { [string]: Resource } = {
	maxMana = "mana",
	manaRegen = "mana",
	manaReserve = "mana",
	maxEnergy = "energy",
	energyRegen = "energy",
	energyRegenCombat = "energy",
}

local EPS = 1e-6

-- One number as the effect sentence writes it: at most one decimal, none on a whole number.
local function short(value: number, mark: string): string
	local rounded = math.floor(value * 10 + 0.5) / 10
	local text = if rounded == math.floor(rounded) then string.format("%d", rounded) else string.format("%.1f", rounded)
	return (string.gsub(text, "%.", mark))
end
StatInsight.short = short

-- A whole number with its thousands apart ("2 870"; a no-break space, so a tile never breaks it).
function StatInsight.whole(value: number): string
	local text = tostring(math.floor(math.abs(value) + 0.5))
	local head = #text % 3
	local parts: { string } = {}
	if head > 0 then
		table.insert(parts, string.sub(text, 1, head))
	end
	for i = head + 1, #text, 3 do
		table.insert(parts, string.sub(text, i, i + 2))
	end
	return (if value <= -0.5 then "-" else "") .. table.concat(parts, "\u{00A0}")
end

-- The arguments of "stat.<id>.effect": `v` the value itself, `pct` armour / magic resistance as % taken off a monster's
-- hit of `level`, `level`, `mul` the crit's damage in %.
function StatInsight.effect(id: string, values: { [string]: number }, level: number, mark: string): { [string]: any }
	local v = values[id] or 0
	local args: { [string]: any } = { v = short(v, mark), level = level }
	if id == "armor" or id == "mres" then
		args.pct = short(CharacterPower.reduction(id :: any, v, level), mark)
	elseif id == "critChance" then
		args.mul = short(values.critDmg or Stats.Formula.critDmgBase, mark)
	end
	return args
end

function StatInsight.hidden(id: string, value: number, resource: Resource?): boolean
	local owner = RESOURCE_ROWS[id]
	if owner and resource and owner ~= resource then
		return true
	end
	return math.abs(value) < EPS
end

-- The attack row of the class's basic attack.
function StatInsight.attackId(kind: string): string
	return if kind == "magic" then "magAtk" else "physAtk"
end

function StatInsight.resourceId(resource: Resource?): string
	return if resource == "mana" then "maxMana" else "maxEnergy"
end

-- P3: the two numbers of a folded group (Data/Stats.groups); "other" shows its first two shown rows.
function StatInsight.summaryIds(
	group: string,
	kind: string,
	resource: Resource?,
	values: { [string]: number }
): { string }
	if group == "offense" then
		return { StatInsight.attackId(kind), "critChance" }
	elseif group == "defense" then
		return { "armor", "mres" }
	elseif group == "resources" then
		return { "maxHp", StatInsight.resourceId(resource) }
	end
	local out: { string } = {}
	for _, def in Stats.list do
		if def.group == group and not StatInsight.hidden(def.id, values[def.id] or 0, resource) then
			table.insert(out, def.id)
			if #out == 2 then
				break
			end
		end
	end
	return out
end

-- How many rows of the list P3 hides.
function StatInsight.hiddenCount(values: { [string]: number }, resource: Resource?): number
	local n = 0
	for _, def in Stats.list do
		if StatInsight.hidden(def.id, values[def.id] or 0, resource) then
			n += 1
		end
	end
	return n
end

-- Which attack a primary stat raises (Logic/StatCalc: STR melee weapons, DEX ranged, INT magic).
local function raisesAttack(stat: string, kind: string, ranged: boolean): boolean
	if stat == "str" then
		return kind == "phys" and not ranged
	elseif stat == "dex" then
		return kind == "phys" and ranged
	elseif stat == "int" then
		return kind == "magic"
	end
	return true -- VIT: life, armour and magic resistance for everyone
end

function StatInsight.pointMark(stat: string, plan: { [string]: number }, kind: string, ranged: boolean): string?
	if (plan[stat] or 0) > 0 then
		return "main"
	end
	return if raisesAttack(stat, kind, ranged) then nil else "weak"
end

export type Change = { id: string, delta: number, pct: number? }

-- The rows a stat point can move, in the order the line lists them.
local function changeIds(kind: string, resource: Resource?): { string }
	return {
		StatInsight.attackId(kind),
		"maxHp",
		"armor",
		"mres",
		"critChance",
		"atkSpeed",
		"dodge",
		StatInsight.resourceId(resource),
	}
end

-- P4: what changes between `before` and `after` (StatCalc values), at most `limit` rows; the attack also in % of itself.
function StatInsight.pendingEffects(
	before: { [string]: number },
	after: { [string]: number },
	kind: string,
	resource: Resource?,
	limit: number?
): { Change }
	local out: { Change } = {}
	local attack = StatInsight.attackId(kind)
	for _, id in changeIds(kind, resource) do
		local a, b = before[id] or 0, after[id] or 0
		if math.abs(b - a) > EPS then
			local change: Change = { id = id, delta = b - a }
			if id == attack and a > EPS then
				change.pct = (b - a) / a * 100
			end
			table.insert(out, change)
			if limit and #out >= limit then
				break
			end
		end
	end
	return out
end

-- The stat reset: the Scroll of Oblivion at the Teacher's shop (Data/Shops "teacher"), its price at `level`.
local RESET_SHOP, RESET_ITEM = "teacher", "scroll_oblivion"
function StatInsight.resetPrice(level: number): number?
	local shop = Shops.get(RESET_SHOP)
	if shop == nil then
		return nil
	end
	for _, entry in shop.entries do
		if entry.item == RESET_ITEM then
			return ShopPrice.unit(entry, level, nil, shop)
		end
	end
	return nil
end

return StatInsight
