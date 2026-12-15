--!strict
-- The first minutes (S155, docs/DESIGN.md §20 "Samouczek"): the numbers of the hands-on tutorial and its reward at
-- level 5. Pure data; the steps, their order and the onboarding funnel live in Logic/Tutorial. The reward is comfort
-- only (a cosmetic title and convenience items): no EXP and no gold, so the pace of levels 1-20 stays as it is.
-- Balance numbers: tools/balance_reasons.luau (BALANCE_MODULES, pick REWARD / REWARD_LEVEL).

export type RewardItem = { id: string, n: number }
export type Reward = {
	title: string, -- Data/Cosmetics id of the title cosmetic (obtain.tutorial)
	items: { RewardItem }, -- free stacks (owner 2026-10-31; a full backpack sends them by mail)
}

local Tutorial = {}

-- The character level that earns the reward (every character made from S155 on, skipped tutorial or not).
Tutorial.REWARD_LEVEL = 5

Tutorial.REWARD = table.freeze({
	title = "title_firststeps",
	items = table.freeze({
		table.freeze({ id = "stone_return", n = 3 }),
		table.freeze({ id = "potion_hp_1", n = 10 }),
	}),
} :: Reward)

-- Owner 2026-12-10 (the first hour, "Dopracuj pierwszą godzinę gry"): a small gift on every level 2-10 but the reward
-- level (5, REWARD above), so each level of the first hour brings something into the hands. Comfort only, like REWARD:
-- potions, teleport stones and 30-minute blessings of the class's own line (`blessing` = its rarity; Logic/Tutorial
-- .blessingLine), never EXP, gold, Fortune or essence, so the pace and the economy of 1-20 stay as they are. Characters
-- made before it start counting from the level they had (Logic/Tutorial.gifts nil -> the level, no back pay).
export type Gift = { level: number, items: { RewardItem }, blessing: number? }

Tutorial.GIFTS = table.freeze({
	table.freeze({ level = 2, items = table.freeze({ table.freeze({ id = "potion_hp_1", n = 5 }) }) }),
	table.freeze({ level = 3, items = table.freeze({ table.freeze({ id = "blessing_guardian_1", n = 1 }) }) }),
	table.freeze({ level = 4, items = table.freeze({ table.freeze({ id = "stone_return", n = 2 }) }) }),
	table.freeze({ level = 6, items = table.freeze({ table.freeze({ id = "potion_hp_1", n = 5 }) }) }), -- walka-E
	table.freeze({ level = 7, items = table.freeze({}), blessing = 1 }),
	table.freeze({ level = 8, items = table.freeze({ table.freeze({ id = "stone_map", n = 1 }) }) }),
	table.freeze({ level = 9, items = table.freeze({ table.freeze({ id = "potion_hp_1", n = 5 }) }) }), -- walka-E
	table.freeze({ level = 10, items = table.freeze({ table.freeze({ id = "stone_return", n = 2 }) }), blessing = 2 }),
} :: { Gift })

-- S155b: the first valuable drop of a new character: the first monster it kills drops, next to the usual loot, a
-- Heroic copy of the weapon it wields (the same weapon kind and element, so the skill pool stays) at its level. It
-- opens the reveal window and serves the gearUp quest ("equip an item"). Once per character (state.drop).
Tutorial.FIRST_DROP = table.freeze({
	rarity = 3, -- Data/Rarities.HEROIC (blue; never an announced rarity)
})

-- Studs the player has to walk (steering, Logic/Tutorial.walk) for the "move" step (not a balance number).
Tutorial.MOVE_STUDS = 8
-- Studs between two samples (0.2 s) above which a jump is a pivot or a teleport, not walking (walk speed 16 gives 3.2).
Tutorial.MAX_STEP = 6

-- Seconds the closing "done" hint stays (a touch closes it sooner; not a balance number).
Tutorial.DONE_SECONDS = 6

return Tutorial
