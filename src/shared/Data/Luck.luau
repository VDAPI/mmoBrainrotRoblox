--!strict
-- Luck fields and caps (docs/ROZWOJ.md 6.3). Path nodes give these fields (PathNode.luck = { [field] = valueKey },
-- the value in node.values); Logic/Luck caps every field and takes the best value in the group.
export type FieldDef = { cap: number, scope: string } -- scope: "monster" | "boss"

return table.freeze({
	-- One cap for every source of item chance on monsters: items, blessing, guild (dropBonus) and Fortune, in %.
	monsterItemCap = 100,
	fields = table.freeze({
		monsterItem = { cap = 100, scope = "monster" }, -- % item chance, inside monsterItemCap with dropBonus
		elite2 = { cap = 20, scope = "monster" }, -- % of the Legendary weight of Elite II (5 -> 6)
		gold = { cap = 15, scope = "monster" }, -- % monster gold, added to goldBonus (outside monsterItemCap)
		bossLegendary = { cap = 13, scope = "boss" }, -- points of the Legendary multiplier: 13 = x1.13
		bossUpgrade = { cap = 50, scope = "boss" }, -- % chance that a winner's Unique boss item becomes Heroic
		bossExtra = { cap = 25, scope = "boss" }, -- % chance of a second Unique / Heroic boss item
	}) :: { [string]: FieldDef },
	order = table.freeze({ "monsterItem", "elite2", "gold", "bossLegendary", "bossUpgrade", "bossExtra" }),
	-- Kapłan A (package K, Logic/Coin): the Fortune coin. Node hooks give the numbers of each priest (coinDrop = Fever
	-- seconds, coinLuck = monsterItem of the Fever, coinMove = move speed points, coinPurse = coins kept, coinMagnet =
	-- pull radius, coinHeal = % max HP and mana); these are the rules around them. A coin lies `life` s where an elite
	-- (kinds in `from`) died, only its owner picks it up within `pickup` studs (a magnet pulls it `pullSpeed` studs/s).
	-- One Fever lasts at most `feverMax` s however many coins feed it.
	coin = table.freeze({
		from = table.freeze({ elite = true, elite2 = true } :: { [string]: boolean }),
		life = 20,
		pickup = 3,
		pullSpeed = 40,
		feverMax = 60,
		maxOnGround = 10, -- per owner: the oldest goes first
	}),
})
