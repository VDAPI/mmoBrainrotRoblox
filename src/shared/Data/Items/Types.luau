--!strict
-- Item definition shape (DESIGN §5.3). Instances (what players own) are Types.ItemInstance.

export type Category = "equipment" | "material" | "consumable" | "backpack" | "scroll" | "stone" | "tool"

-- Equipment slot groups. "ring" fits ring1 and ring2.
export type SlotGroup =
	"weapon"
	| "offhand"
	| "helmet"
	| "armor"
	| "gloves"
	| "boots"
	| "necklace"
	| "ring"
	| "talisman"
	| "backpack"

export type WeaponStats = {
	dmg: number,
	mdmg: number,
	speed: number, -- attacks per second at +0
	ranged: boolean,
	twoHanded: boolean,
	element: string?, -- mage weapons (from the item instance, S18)
}

export type UseEffect = {
	-- S122: "fullElixir" = Elixir of Wholeness, restores everything; PotionService, Logic/FullElixir
	-- S134d: "autoGrind" = Scroll of the Hunt, Config.AutoGrind.scrollSeconds into the Auto Hunt bank (AutoGrindService)
	-- ALCH-1: "oil" = a weapon oil (Data/Blessings.OILS, OilService), target = the monster family
	-- alchemia: kociol (2026-12-15): "strange" = a Strange Potion, target = Data/Experiments recipe id (ExperimentService)
	-- owner 2026-12-15: "petTreat" = a pet treat, PD for the active pet (PetService, Data/PetTreats)
	-- audit lochy R01 P5: "seal" = Pieczęć Hrimvalda, one of the class's named items from their level (WorldBossService)
	kind: "potion"
		| "teleport"
		| "scroll"
		| "blessing"
		| "elixir"
		| "fullElixir"
		| "autoGrind"
		| "rod"
		| "oil"
		| "strange"
		| "petTreat"
		| "seal"
		| "none",
	resource: ("hp" | "mana" | "energy")?,
	amount: number?,
	pct: number?, -- walka-E: a potion's share of the pool it restores, % (Logic/Potions.restore)
	target: string?, -- teleport / scroll specifics (S06–S07)
	keep: boolean?, -- S160k: a teleport stone that is never used up (the Portal Master's everlasting stones)
}

export type ItemDef = {
	id: string,
	category: Category,
	type: string, -- base type: "sword1h", "armor_heavy", "potion_hp", "ore", ...
	slot: SlotGroup?, -- equippable when set
	classes: { string }?, -- nil = every class
	level: number, -- required character level
	tier: number?, -- generated equipment tier (1, 5, 10, ..., 100)
	stackable: boolean,
	maxStack: number,
	base: { [string]: number }?, -- base stats of a common +0 item (non-weapon stats)
	weapon: WeaponStats?,
	elemental: boolean?, -- mage weapon: instances carry an element (S18)
	element: string?, -- 2026-10-31: a named elemental weapon's own element (its name and effects), never rolled
	bonusGroup: string?, -- Data/Bonuses pool
	trait: string?, -- S62: weapon / off-hand trait (Data/ItemTraits), from the base type
	-- Name: a fixed key, or a generated prefix + base noun with Polish gender agreement.
	nameKey: string?,
	namePrefix: string?, -- "itemTier.<tier>" (resolved as "<prefix>.<gender>")
	nameBase: string?, -- "itemBase.<type>"
	gender: ("m" | "f" | "n" | "p")?,
	descKey: string?,
	icon: { glyph: string, color: string },
	price: number, -- sell price of one common unit
	buyPrice: number?, -- shop price (S06)
	use: UseEffect?,
	capacity: number?, -- backpacks
	-- Named (hand-made Mythic) boss items: fixed bonuses and the boss that drops them.
	fixedBonuses: { { stat: string, v: number } }?,
	-- S134g: fixed skill effects of a named boss item (Data/ItemEffects ids): a list for a one-class item, or a list per
	-- class (Classes.order form) for a shared one; read from the definition like fixedBonuses (Logic/ItemEffects.idsOf)
	fx: ({ string } | { [string]: { string } })?,
	bossId: string?,
	-- Audit lochy-R01 (P4): a named Legendary boss weapon (Items/BossLegends): the boss that drops it. Rolled like its
	-- generated type (no fixed bonuses), kept out of every monster's and the boss's random slot pools.
	bossLegend: string?,
	-- owner 2026-10-31 (Data/Binding, Logic/Binding): the item's own binding rule, over its category's; "pickup" =
	-- bound from creation (named boss items, premium consumables and backpacks)
	bind: ("none" | "equip" | "pickup")?,
	noSell: boolean?, -- S31: merchants refuse it (the tooltip says "Cannot be sold"; its value still shows)
	-- Fixed rarity of stackable items (blessings) and of named boss items; other equipment rolls its rarity.
	rarity: number?,
}

return nil
