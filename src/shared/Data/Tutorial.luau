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

-- Owner 2026-12-10 (the first hour, "Dopracuj pierwszą godzinę gry"): gifts for levels of the first hour. start-R02
-- (owner 2026-12-15, audit "pierwsza godzina" P5, "mniej prezentów, ale widocznych"): instead of eight packs of
-- potions and stones, three milestones the player sees: level 3 the first skill with a moment (the skills button
-- lights up, `moment`, and a few potions the first fights really use), level 7 a look worn on the character
-- (`cosmetic`, a Data/Cosmetics id with obtain.tutorial, worn at once when its slot is free), level 10 a borrowed horse
-- (`loan`: a Data/Mounts id ridden before Config.Mount.minLevel for `minutes` of play, then given back with "your own
-- in N levels"; MountService.Lend). Comfort only, like REWARD: never EXP, gold, Fortune or power, so the pace and the
-- economy of 1-20 stay as they are (the horse is for travel only: no mount fights). Characters made before the gifts
-- start counting from the level they had (Logic/Tutorial.gifts nil -> the level, no back pay); a save that had the old
-- gifts keeps its number and gets only the milestones above it.
export type Gift = {
	level: number,
	items: { RewardItem },
	blessing: number?,
	moment: string?, -- start-R02 ("skills"): the client marks the skills button (Controllers/LevelGiftController)
	cosmetic: string?, -- start-R02: Data/Cosmetics id given to the account and worn when its slot is free
	loan: { mount: string, minutes: number }?, -- start-R02: a borrowed mount (MountService.Lend)
}

Tutorial.GIFTS = table.freeze({
	table.freeze({
		level = 3,
		items = table.freeze({ table.freeze({ id = "potion_hp_1", n = 5 }) }),
		moment = "skills",
	}),
	table.freeze({ level = 7, items = table.freeze({}), cosmetic = "trail_scout" }),
	table.freeze({
		level = 10,
		items = table.freeze({}),
		loan = table.freeze({ mount = "mount_horse", minutes = 30 }),
	}),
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
