--!strict
-- What the target frame's "More ▸" tells about an Elite or Elite II (elites audit 2026-12-15, P5; Hud/TargetFrame):
-- its blows (the kit's first, then its kind's own), its loot (an Elite II's own slot groups, the best rarity, the
-- region's rare material), the halved stuns of an Elite II and the level lock with the real number ("You hit it up to
-- level N"). Pure: the client turns it into text.

local Config = require("../Config")
local LevelLock = require("./LevelLock")
local LootTables = require("../Data/LootTables")
local MonsterAbilities = require("../Data/MonsterAbilities")
local Monsters = require("../Data/Monsters")
local Rarities = require("../Data/Rarities")

local EliteInfo = {}

export type Info = {
	abilities: { string }, -- MonsterAbilities ids, in the order the monster uses them
	slots: { string }, -- an Elite II's own item groups (LootTables.slotKey of each); empty = every group
	rarity: number, -- the best rarity it can drop (Rarities.cap)
	rarePct: number, -- the chance of the region's rare material, in %
	stunMul: number?, -- an Elite II: players' stuns last this share (Config.BossStunMultiplier)
	hitsUpTo: number, -- the highest character level that still hits it (LevelLock)
}

-- Whether a variant has the panel: only an Elite and an Elite II.
function EliteInfo.has(variant: string?): boolean
	return variant == "elite" or variant == "elite2"
end

function EliteInfo.of(monsterId: string, variant: string, level: number, cap: number?): Info?
	if not EliteInfo.has(variant) then
		return nil
	end
	local def = Monsters.get(monsterId)
	local abilities: { string } = {}
	local kit = MonsterAbilities.kit(variant)
	for _, id in (if kit then kit.abilities else {}) :: { string } do
		table.insert(abilities, id)
	end
	local own = MonsterAbilities.own(def and def.ability, variant)
	if own and not table.find(abilities, own.id) then
		table.insert(abilities, own.id)
	end
	local slots: { string } = {}
	if variant == "elite2" and LootTables.ELITE2_SLOTS[monsterId] then
		for _, group in LootTables.elite2Groups(monsterId) do
			table.insert(slots, LootTables.slotKey(group))
		end
	end
	local rarePct = 0
	local tableDef = def and LootTables.get(def.lootTable)
	if tableDef then
		for _, drop in (tableDef.variantMaterials[variant] or {}) :: { LootTables.MaterialDrop } do
			if string.sub(drop.id, 1, 5) == "rare_" and drop.id ~= "rare_starmetal" then
				rarePct = math.max(rarePct, drop.chance * 100)
			end
		end
	end
	return {
		abilities = abilities,
		slots = slots,
		rarity = Rarities.cap[variant] or Rarities.UNIQUE,
		rarePct = rarePct,
		stunMul = if variant == "elite2" then Config.BossStunMultiplier else nil,
		hitsUpTo = cap or LevelLock.maxLevel(level, variant),
	}
end

return EliteInfo
