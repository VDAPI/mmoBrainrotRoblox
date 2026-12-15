--!strict
-- What the worn equipment gives (audit przedmioty-ekwipunek P2, owner 2026-12-15: "the power bar with 3 numbers").
-- The server's equipment modifier source and weapon provider (Services/EquipmentService -> StatService) are `source`
-- and `weapon` here, so the backpack window's power bar (attack, armour, life, and their change while an item is
-- pointed at or carried) is the same sum the server makes. The change is StatCalc run twice on the character's
-- merged sources (derived.mods, the server's sum of every source): once with the worn gear, once with the gear after
-- the equip, the worn gear's own part taken out and the new one put in. Pure, tested in tests/gearpower.spec.

local Classes = require("../Data/Classes")
local ItemCompare = require("./ItemCompare")
local ItemRoll = require("./ItemRoll")
local ItemScore = require("./ItemScore")
local Items = require("../Data/Items")
local StatCalc = require("./StatCalc")
local Stats = require("../Data/Stats")
local Types = require("../Types")

type ItemInstance = Types.ItemInstance
type Equipment = { [string]: ItemInstance }

export type Power = { attack: number, armor: number, hp: number }

export type Input = {
	level: number,
	stats: Types.Stats,
	classId: string,
	mods: StatCalc.Source?, -- derived.mods: every source merged, the worn gear's part in it
	worn: Equipment, -- the equipment the server's mods were made with
}

local GearPower = {}

-- The equipment modifier source (EquipmentService's): the flat and % stats of every worn item but the backpack.
function GearPower.source(equipment: Equipment): StatCalc.Source
	local flat: { [string]: number } = {}
	local pct: { [string]: number } = {}
	for slot, item in equipment do
		if slot ~= "backpack" then
			local stats = ItemRoll.itemStats(item)
			for stat, value in stats.flat do
				flat[stat] = (flat[stat] or 0) + value
			end
			for stat, value in stats.pct do
				pct[stat] = (pct[stat] or 0) + value
			end
		end
	end
	return { key = "source.gear", flat = flat, pct = pct }
end

-- The weapon provider (EquipmentService's): the worn weapon's numbers, nil without one.
function GearPower.weapon(equipment: Equipment): StatCalc.Weapon?
	local item = equipment.weapon
	if not item then
		return nil
	end
	local weapon = ItemRoll.itemStats(item).weapon
	if not weapon then
		return nil
	end
	return {
		dmg = weapon.dmg,
		mdmg = weapon.mdmg,
		speed = weapon.speed,
		ranged = weapon.ranged,
		element = weapon.element,
	}
end

-- Bare hands as StatService computes them: Stats.Formula.unarmed, ranged for a ranged class.
function GearPower.unarmed(classId: string): StatCalc.Weapon
	local class = Classes.get(classId)
	local unarmed = Stats.Formula.unarmed
	return {
		dmg = unarmed.dmg,
		mdmg = unarmed.mdmg,
		speed = unarmed.speed,
		ranged = if class then class.basicAttack.ranged else false,
	}
end

-- The attack the class fights with: magic attack for the magic classes, else physical.
function GearPower.attackKey(classId: string): string
	local class = Classes.get(classId)
	return if class and class.basicAttack.kind == "magic" then "magAtk" else "physAtk"
end

-- The equipment after `item` goes on (the slot the equip action picks: a ring into the free ring slot, else over the
-- weaker one; a two-hander also takes the off-hand off); nil when it is not compared (ItemCompare: another class, an
-- off-hand under a two-hander, a worn item, no equipment).
function GearPower.after(item: ItemInstance, equipment: Equipment, context: ItemScore.Context): Equipment?
	local def = Items.get(item.id)
	if not def or not def.slot or def.slot == "backpack" then
		return nil
	end
	if not ItemCompare.comparable(item, equipment, context) then
		return nil
	end
	for _, worn in equipment do
		if worn.uid == item.uid then
			return nil
		end
	end
	local slot: string = def.slot
	if def.slot == "ring" then
		slot = ItemCompare.targetSlot(def, equipment, context)
			or (if equipment.ring1 == nil then "ring1" elseif equipment.ring2 == nil then "ring2" else "ring1")
	end
	local out: { [string]: any } = table.clone(equipment)
	out[slot] = item
	local weapon = ItemRoll.itemStats(item).weapon
	if slot == "weapon" and weapon and weapon.twoHanded then
		out.offhand = nil
	end
	return out
end

-- The equipment with `slot` taken off.
function GearPower.without(equipment: Equipment, slot: string): Equipment
	local out: { [string]: any } = table.clone(equipment)
	out[slot] = nil
	return out
end

local function negate(source: StatCalc.Source): StatCalc.Source
	local flat: { [string]: number } = {}
	local pct: { [string]: number } = {}
	for id, v in (source.flat or {}) :: { [string]: number } do
		flat[id] = -v
	end
	for id, v in (source.pct or {}) :: { [string]: number } do
		pct[id] = -v
	end
	return { key = source.key, flat = flat, pct = pct }
end

-- Attack, armour and life with `equipment` worn instead of `input.worn`.
function GearPower.of(input: Input, equipment: Equipment): Power
	local sources: { StatCalc.Source } = {}
	if input.mods then
		table.insert(sources, input.mods)
	end
	table.insert(sources, negate(GearPower.source(input.worn)))
	table.insert(sources, GearPower.source(equipment))
	local values = StatCalc.compute({
		level = input.level,
		stats = input.stats,
		sources = sources,
		weapon = GearPower.weapon(equipment) or GearPower.unarmed(input.classId),
	}).values
	return {
		attack = values[GearPower.attackKey(input.classId)] or 0,
		armor = values.armor or 0,
		hp = values.maxHp or 0,
	}
end

-- What `equipment` changes against the worn gear, rounded to whole numbers as the bar writes them.
function GearPower.change(input: Input, equipment: Equipment): Power
	local before = GearPower.of(input, input.worn)
	local after = GearPower.of(input, equipment)
	local function round(x: number): number
		return math.floor(x + 0.5)
	end
	return {
		attack = round(after.attack) - round(before.attack),
		armor = round(after.armor) - round(before.armor),
		hp = round(after.hp) - round(before.hp),
	}
end

return GearPower
