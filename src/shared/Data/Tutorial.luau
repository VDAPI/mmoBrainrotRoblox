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
-- start-R02 (audit P3/P4): the first kill is a raid goblin in the city; the tutorial's "loot" and "equip" steps lead
-- to its bag and its "Załóż", its card carries "Załóż" and opens its reveal by itself (once: the drop is once), and the
-- smith's +1 quest now comes after it, so the +1 goes on this weapon.
Tutorial.FIRST_DROP = table.freeze({
	rarity = 3, -- Data/Rarities.HEROIC (blue; never an announced rarity)
})

-- start-R02 (audit "pierwsza godzina" P1/P2, owner 2026-12-15: the first fight before the city's errands): the goblin
-- raid on the market. While the arrival quest wants its kills (or the tutorial still waits for its attack / skill step)
-- a character standing in the city gets its own goblin thieves round the stalls, `count` of them less the kills it
-- already has. They are goblinScout models (Data/Monsters, the thieves of the Meadows' burrows) at `level` with the
-- multipliers below, named `nameKey` and tagged `area`, private to that player (only it may hit them and they go only for it, also in
-- the city's green zone: server/TutorialRaid). Places: TownPlaces.freeNear round (x, z) within `spread` (Logic/
-- TutorialRaid). A kill pays like any level-1 monster (EXP, gold, loot); the first one drops FIRST_DROP below.
Tutorial.RAID = table.freeze({
	monster = "goblinScout",
	area = "cityRaid", -- the AreaId of the goblins: the arrival quest's kill objective counts only these
	map = "city",
	placeKey = "place.cityMarket", -- the quest tracker's and the golden arrow's name of the spot (UI/QuestText)
	nameKey = "monster.goblinThief.normal",
	level = 1,
	count = 3,
	hpMul = 0.45, -- a level-1 goblin scout falls in 3-4 basic hits of a fresh character
	atkMul = 0.55, -- three of them take a fresh character under POTION_HP in about 15 s, never to 0 alone in 30 s
	-- R06 (plan B): the main aisle of the Isle's market (Data/Town/city stalls, z 72-131), over the Merchants' Bridge
	-- ~120 studs west of the captain and the spawn
	x = 20,
	z = 94,
	spread = 12,
	despawn = 600, -- seconds an untouched raid stays before it goes (it comes back while the quest still wants it)
})

-- start-R02 (P2): the potion hint shows the moment the character's HP falls under this share of its maximum (the
-- potion is not a step of its own any more: a full-HP drink in the city taught nothing).
Tutorial.POTION_HP = 0.6

-- start-R02 (P7): degrees the camera has to turn (by the player, summed yaw) for the "move" step besides walking.
Tutorial.LOOK_DEGREES = 60
-- 2026-12-28: studs walked that stand in for it (who steers without turning the camera, or goes by "Go to", stayed on
-- step 1 at level 3).
Tutorial.LOOK_STUDS = 120

-- start-R02 (scene package): seconds the first step waits for the arrival scene (player attribute VaelIntroDone)
-- before it shows anyway.
Tutorial.INTRO_WAIT = 30

-- Studs the player has to walk (steering, Logic/Tutorial.walk) for the "move" step (not a balance number).
Tutorial.MOVE_STUDS = 8
-- Studs between two samples (0.2 s) above which a jump is a pivot or a teleport, not walking (walk speed 16 gives 3.2).
Tutorial.MAX_STEP = 6

-- Seconds the closing "done" card stays (a touch closes it sooner; not a balance number). start-R02 (P8): longer, it
-- carries the fanfare and the next goal.
Tutorial.DONE_SECONDS = 9

return Tutorial
