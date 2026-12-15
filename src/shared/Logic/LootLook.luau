--!strict
-- Owner 2026-12-08 (POPRAWKI1 #1: "an orange ball with a white cube under the name, make drops look better"): what a
-- loot bag shows on the ground (Vfx/LootLook draws it, Controllers/LootController places it). The bag's best item
-- decides: a weapon or an off-hand lies there as itself (its held model: a blade stuck in the ground, an axe bitten
-- into it, a club, a bow or a shield lying on its side, a magic focus floating and turning); anything else is a leather
-- pouch, Heroic and better (or a heap of items) a small iron-bound chest. The rarity sets the glow around it: a soft halo
-- from Unique, a turning rune ring and sparks from Heroic, a light shaft for Heroic (Legendary and Mythic keep their
-- pillar, LootController). Pure: Lune tests read it.

local Items = require("../Data/Items")
local Rarities = require("../Data/Rarities")
local Types = require("../Types")

type ItemInstance = Types.ItemInstance

local LootLook = {}

export type Kind = "weapon" | "pouch" | "chest"
export type Pose = "stuck" | "planted" | "lie" | "float"

export type Look = {
	kind: Kind,
	item: ItemInstance?, -- the item the look shows (the best one)
	itemType: string?, -- a weapon look's WeaponLooks type
	pose: Pose?,
	rarity: number,
	halo: number, -- 0 = none, else the halo's strength (0..1)
	ring: boolean, -- a turning rune ring on the ground
	sparks: number, -- sparks per second (0 = none)
	shaft: boolean, -- a soft light shaft up from the drop
	lid: number, -- a chest's lid turned open this far (radians; 0 for anything else)
}

-- How a weapon or an off-hand type lies on the ground. A type missing here is shown as a pouch.
LootLook.POSES = table.freeze({
	sword1h = "stuck",
	saber1h = "stuck",
	sword2h = "stuck",
	spear2h = "stuck",
	staff = "stuck",
	runestaff = "stuck",
	holystaff = "stuck",
	axe1h = "planted",
	axe2h = "planted",
	mace1h = "lie",
	flail1h = "lie",
	hammer2h = "lie",
	bow = "lie",
	shortbow = "lie",
	longbow = "lie",
	crossbow = "lie",
	heavycrossbow = "lie",
	shield = "lie",
	quiver = "lie",
	wand = "float",
	scepter = "float",
	tome = "float",
	orb = "float",
	relic = "float",
} :: { [string]: Pose })

-- A bag with this many items (or more) is a chest whatever its rarity.
LootLook.CHEST_ITEMS = 4

-- Halo strength by rarity id (Common none: most drops stay quiet).
local HALO: { [number]: number } = { [1] = 0, [2] = 0.55, [3] = 0.75, [4] = 0.9, [5] = 1 }
-- Sparks per second by rarity id.
local SPARKS: { [number]: number } = { [1] = 0, [2] = 2, [3] = 5, [4] = 8, [5] = 12 }
-- A chest's lid: ajar on a heap of items (a thin line of light), open wider from Heroic (the light spills out).
-- `boss`: an opened dungeon boss chest (audit lochy-R01), thrown wide.
LootLook.LID = table.freeze({ ajar = 0.14, open = 0.36, boss = 0.9 })

-- The best item of a bag: the highest rarity; among equal ones equipment first, then the one with a weapon look.
function LootLook.best(items: { ItemInstance }): ItemInstance?
	local best: ItemInstance? = nil
	local bestScore = -math.huge
	for _, item in items do
		local def = Items.get(item.id)
		local score = item.rarity * 10
		if def and def.category == "equipment" then
			score += 2
			if LootLook.POSES[def.type] then
				score += 1
			end
		end
		if score > bestScore then
			best, bestScore = item, score
		end
	end
	return best
end

export type Colors = {
	glow: string, -- the rarity's identity colour: halo, ring, sparks, the model's accent pieces (3D light)
	pillar: { string }, -- Legendary / Mythic pillar gradient (c1, c2)
	flash: string, -- the screen flash of a Legendary / Mythic drop
	name: string, -- the name plate over the drop: >= 4.5:1 on iron (Rarities.nightHex)
}

-- audyt-plecak2 (rzadkość P4): every colour a drop shows, from the rarity's data only (no hex in the controllers):
-- the Legendary flash is its orange (was Unique's cream), Mythic's flash and name its one red.
function LootLook.colors(rarity: number): Colors
	local r = Rarities.get(rarity)
	local gradient = r.frame.gradientHex
	return {
		glow = r.hex,
		pillar = if gradient then { r.hex, gradient[2] } else { r.hex, r.hex },
		flash = r.nightHex,
		name = r.nightHex,
	}
end

function LootLook.of(items: { ItemInstance }): Look
	local best = LootLook.best(items)
	local rarity = if best then math.clamp(best.rarity, Rarities.COMMON, Rarities.MYTHIC) else Rarities.COMMON
	local def = if best then Items.get(best.id) else nil
	local pose: Pose? = if def and def.category == "equipment" then LootLook.POSES[def.type] else nil
	local kind: Kind = if pose
		then "weapon"
		elseif rarity >= Rarities.HEROIC or #items >= LootLook.CHEST_ITEMS then "chest"
		else "pouch"
	return {
		kind = kind,
		item = best,
		itemType = if pose and def then def.type else nil,
		pose = pose,
		rarity = rarity,
		halo = HALO[rarity] or 0,
		ring = rarity >= Rarities.HEROIC,
		sparks = SPARKS[rarity] or 0,
		shaft = rarity == Rarities.HEROIC,
		lid = if kind ~= "chest" then 0 elseif rarity >= Rarities.HEROIC then LootLook.LID.open else LootLook.LID.ajar,
	}
end

-- Audit lochy-R01 (P1): a dungeon boss's chest. Closed (`open` false): the lid shut, no halo, ring, sparks or shaft, so
-- nothing tells the rarity before the owner opens it. Opened: the lid thrown wide over the best item's full glow.
function LootLook.chest(items: { ItemInstance }, open: boolean): Look
	local look = LootLook.of(items)
	look.kind = "chest"
	look.itemType = nil
	look.pose = nil
	if not open then
		look.halo = 0
		look.ring = false
		look.sparks = 0
		look.shaft = false
		look.lid = 0
	else
		look.lid = LootLook.LID.boss
	end
	return look
end

return LootLook
