--!strict
-- Mounts (S96, docs/DESIGN-15.md §2). A mount is owned per character (character.mounts.owned[id] = { lvl });
-- its look is a procedural Anatomy rig (plan "horse") unless Mounts.assets names a real model in
-- ReplicatedStorage.Assets.Mounts (assets/Mounts/<model>.rbxm). Speed comes from Config.Mount, the mount's tier and
-- its level only (owner 2026-12-15: tiers 1-5, Logic/Mounts.speedMul): mounts never give combat stats. S97: boss
-- mounts (a personal roll of the winners, BOSS_DROPS; 2026-12-15: sure after BOSS_PITY x the average kills),
-- the premium mount (Data/Products.mounts, off until the owner decides), the upgrade curve UPGRADE (the
-- stablemaster, gold and monster parts) and skins (Data/Cosmetics kind "mountskin", Logic/Mounts.lookWith).

local Mounts = {}

export type Source = "quest" | "boss" | "premium" | "event"

-- Same shape as Logic/Anatomy.Look (kept here so Data does not require Logic, like Data/MonsterLooks.Look).
export type Look = {
	plan: string, -- "horse"
	build: { [string]: number }?, -- horse: mane (0/1), tail (0/1), feathering (0/1: fringes above the hooves)
	-- cloth: caparison and plume (default detail), trim: metal plates, horns and crystals (default accent); S97
	colors: { base: string, accent: string, detail: string?, eye: string?, cloth: string?, trim: string? },
	materials: { base: string?, accent: string?, detail: string? }?,
	-- accessories (Logic/Anatomy/Accessories): saddle, bridle, saddlebags; S97: peytral, chamfron, spikes,
	-- warPaint, caparison, caparisonTorn, plume, wreath, emberCracks, frostHorns, frostCrystals
	parts: { string }?,
	glow: string?, -- S97: colour of the glowing pieces (emberCracks)
	glowEyes: boolean?, -- S97: boss mounts
}

export type MountDef = {
	id: string, -- "mount_<name>"
	nameKey: string, -- mount.<id>.name
	-- owner 2026-12-15: speed tier 1..5 (Config.Mount.baseMul + tierStep x (tier - 1) at level 1); tiers 3-5 only from
	-- bosses, a premium mount never above tier 2. A fresh copy starts at level 1.
	tier: number,
	source: Source,
	look: Look, -- plan "horse"; scale in `scale`
	scale: number?, -- rig scale (default 1)
	boss: string?, -- S97: source = "boss": the boss id
	product: string?, -- S97: source = "premium": Data/Products id (off until the owner decides)
	wiki: boolean?, -- false: left out of the wiki (S97 publishes)
}

-- Real model hook (docs/ASSETS.md "Wierzchowce"): mount id -> a Model in ReplicatedStorage.Assets.Mounts,
-- facing -Z, its pivot on the ground between the hooves. `saddle` = where the rider sits (studs from the
-- pivot), `rig` like MonsterLooks.AssetLook ("animator": clips in `anims`, "gait": Gait_* Motor6Ds,
-- "static"), `walkSpeed` = the speed the walk clip was made for. No entry or no model: the procedural look.
export type MountAsset = {
	model: string,
	saddle: { number },
	rig: "animator" | "gait" | "static" | "quad",
	walkSpeed: number?,
	anims: { [string]: string }?,
	style: string?, -- rig "quad": the Data/QuadStyles walk (bones driven by Logic/QuadMotion, map in Data/QuadRigs)
	rider: RiderFit?, -- the rider's own fit on this model (Logic/RiderPose.rider)
}

-- A model's own fit over RIDER (Logic/RiderPose.Over): any field of Rider but `stride`. On the quadruped template the
-- saddle's own motion carries the rider (Logic/QuadMotion.saddle), so its `bob` is 0.
export type RiderFit = {
	rHip: { number }?,
	lHip: { number }?,
	rKnee: { number }?,
	lKnee: { number }?,
	bob: number?,
	seatLift: number?,
}

export type Rules = { noBiomes: { string }, noZones: { string } }

-- Rider pose (Logic/RiderPose), degrees like Data/SkillMotions (KNEEL: hip + = thigh forward, knee + = bent).
-- The third hip angle spreads the thighs outwards around the horse: + on the right hip and - on the left one, the
-- same signs as KNEEL (rHip z 6). bob = upper body lift per step (studs, two per walk cycle while moving),
-- seatLift = height of the rider's HumanoidRootPart centre above the saddle socket (studs), stride = extra stride
-- length of the mount's walk cycle (Gait.advance scale x stride: 25-42 studs/s would spin the legs too fast).
export type Rider = {
	rHip: { number },
	lHip: { number },
	rKnee: { number },
	lKnee: { number },
	bob: number,
	seatLift: number,
	stride: number,
}

local function mount(def: MountDef): MountDef
	return table.freeze(def)
end

local LIST: { MountDef } = {
	-- The stablemaster's bay horse (side quest arc "stable", S96): brown coat, black mane and tail, leather saddle.
	mount({
		id = "mount_horse",
		nameKey = "mount.mount_horse.name",
		tier = 1,
		source = "quest",
		look = {
			plan = "horse",
			build = { mane = 1, tail = 1, feathering = 0 },
			colors = { base = "#6B4A2B", accent = "#2A1D14", detail = "#3A2A1A", eye = "#1C1410" },
			materials = { base = "Fabric", accent = "Fabric", detail = "Leather" },
			parts = { "saddle", "bridle", "saddlebags" },
		},
	}),
	-- S97 boss mounts: the horse plan with the boss's colours and gear (no saddlebags: room for the extras within
	-- Anatomy.BUDGET.mount together with a skin). Grimrok: a war warg (lochy-R01, owner 2026-12-15: the warg of its name;
	-- the real model Mounts.assets.mount_grimrok walks as a canine), the procedural stand-in is the horse plan in rough
	-- spiked iron with red paint (Anatomy has no wolf plan).
	mount({
		id = "mount_grimrok",
		nameKey = "mount.mount_grimrok.name",
		tier = 2,
		source = "boss",
		boss = "grimrok",
		scale = 1.05,
		look = {
			plan = "horse",
			build = { mane = 1, tail = 1, feathering = 0 },
			colors = { base = "#7A4A26", accent = "#24180F", detail = "#3A2A1A", eye = "#1C1410", trim = "#5C5A58" },
			materials = { base = "Fabric", accent = "Fabric", detail = "Leather" },
			parts = { "saddle", "bridle", "peytral", "chamfron", "spikes", "warPaint" },
		},
	}),
	-- Morvane: a pale ash horse, a tattered black caparison, mane and tail in a faint green-blue light, glowing eyes
	-- (lochy-R01: named a steed, "Upiorny Rumak", like its model; it was called a stag).
	mount({
		id = "mount_morvane",
		nameKey = "mount.mount_morvane.name",
		tier = 3,
		source = "boss",
		boss = "morvane",
		look = {
			plan = "horse",
			build = { mane = 1, tail = 1, feathering = 0 },
			colors = {
				base = "#9C9A96",
				accent = "#7FD6C8",
				detail = "#2A262E",
				eye = "#B8F5E4",
				cloth = "#24222A",
			},
			materials = { base = "Fabric", accent = "Neon", detail = "Leather" },
			parts = { "saddle", "bridle", "caparisonTorn" },
			glowEyes = true,
		},
	}),
	-- Azgor: a black horse with ember cracks in the hide, a flame mane and tail, scorched barding.
	mount({
		id = "mount_azgor",
		nameKey = "mount.mount_azgor.name",
		tier = 4,
		source = "boss",
		boss = "azgor",
		look = {
			plan = "horse",
			build = { mane = 1, tail = 1, feathering = 0 },
			colors = { base = "#2A2422", accent = "#FF7A1C", detail = "#3E3634", eye = "#FFB347", trim = "#4A3E3A" },
			materials = { base = "Fabric", accent = "Neon", detail = "Leather" },
			parts = { "saddle", "bridle", "peytral", "chamfron", "emberCracks" },
			glow = "#FF8A2A",
			glowEyes = true,
		},
	}),
	-- Vaelgrath: a white-blue horse with two ice horns, frost crystals on the shoulders and a frost mane.
	mount({
		id = "mount_vaelgrath",
		nameKey = "mount.mount_vaelgrath.name",
		tier = 5,
		source = "boss",
		boss = "vaelgrath",
		scale = 1.05,
		look = {
			plan = "horse",
			build = { mane = 1, tail = 1, feathering = 0 },
			colors = { base = "#DCE8F0", accent = "#9FD8F5", detail = "#4A6A8A", eye = "#9FE8FF", trim = "#CFEFFF" },
			materials = { base = "Fabric", accent = "Ice", detail = "Leather" },
			parts = { "saddle", "bridle", "frostHorns", "frostCrystals" },
			glowEyes = true,
		},
	}),
	-- S97 premium (Data/Products.mounts, enabled = false until the owner decides): a snow-white charger in royal
	-- barding. Tier 2 = the first boss's warg: buying never gives a faster mount than the first boss.
	mount({
		id = "mount_royal",
		nameKey = "mount.mount_royal.name",
		tier = 2,
		source = "premium",
		product = "mount_royal",
		wiki = false,
		look = {
			plan = "horse",
			build = { mane = 1, tail = 1, feathering = 0 },
			colors = {
				base = "#E8E4DA",
				accent = "#D8CFB8",
				detail = "#3A2A1A",
				eye = "#1C1410",
				cloth = "#1F2A5A",
				trim = "#D4AF37",
			},
			materials = { base = "Fabric", accent = "Fabric", detail = "Leather" },
			parts = { "saddle", "bridle", "caparison", "chamfron", "plume" },
		},
	}),
}

-- Where riding is not allowed: map biomes (Data/Maps) and zone names (ZoneService nameKey).
Mounts.RULES = table.freeze({
	noBiomes = table.freeze({ "cave", "crypt", "dungeon" }),
	noZones = table.freeze({ "zone.arena" }),
}) :: Rules

Mounts.RIDER = table.freeze({
	rHip = table.freeze({ 70, 0, 22 }),
	lHip = table.freeze({ 70, 0, -22 }),
	rKnee = table.freeze({ 75 }),
	lKnee = table.freeze({ 75 }),
	bob = 0.12,
	seatLift = 0.75,
	stride = 1.6,
}) :: Rider

-- Real models (docs/ASSETS.md "Wierzchowce"), e.g.
--   mount_horse = { model = "BayHorse", saddle = { 0, 4.4, 0.4 }, rig = "animator", walkSpeed = 26,
--       anims = { idle = "rbxassetid://...", walk = "rbxassetid://...", run = "rbxassetid://..." } },
-- owner 2026-11-01: Tripo models without clips, walked by their bones
-- Styles 2026-11-01: the horse and the stag on the horse's walk (Data/QuadStyles horse: a nod, a level trot), the lion,
-- the griffin and the wingless frost drake on the lion's (a steady head, a lagging tail), the warg on the approved wolf.
local QUAD_RIDE: RiderFit = table.freeze({ bob = 0 })
local BROAD_RIDE: RiderFit = table.freeze({ rHip = { 70, 0, 30 }, lHip = { 70, 0, -30 }, bob = 0 })
local ASSETS: { [string]: MountAsset } = {
	mount_horse = {
		model = "mount_horse",
		saddle = { 0, 3.7, -0.35 },
		rig = "quad",
		style = "horse",
		rider = QUAD_RIDE,
	},
	mount_azgor = { model = "mount_azgor", saddle = { 0, 3.6, 0.55 }, rig = "quad", style = "lion", rider = BROAD_RIDE },
	mount_grimrok = {
		model = "mount_grimrok",
		saddle = { 0, 3.15, 0.4 },
		rig = "quad",
		style = "canine",
		rider = QUAD_RIDE,
	},
	mount_morvane = {
		model = "mount_morvane",
		saddle = { 0, 3.6, 0.2 },
		rig = "quad",
		style = "horse",
		rider = QUAD_RIDE,
	},
	mount_vaelgrath = {
		model = "mount_vaelgrath",
		saddle = { 0, 3.35, 0.3 },
		rig = "quad",
		style = "lion",
		rider = BROAD_RIDE,
	},
	mount_royal = { model = "mount_royal", saddle = { 0, 3.9, 0.45 }, rig = "quad", style = "lion", rider = BROAD_RIDE },
}
Mounts.assets = table.freeze(ASSETS)

-- Shoeing at the stablemaster (owner 2026-12-15, LICZBY §4): UPGRADE[tier][n] raises a mount of that tier to level n
-- (character level needed, gold, monster parts of that level band). Gold priced like S97 against the level income of
-- the S84 model at `level` (0.3-1.0 of it, balance.spec "S97 mounts"); see docs/BALANS.md "Wierzchowce".
export type Material = { id: string, n: number }
export type UpgradeStep = { level: number, gold: number, materials: { Material } }

local function step(level: number, gold: number, materials: { Material }): UpgradeStep
	for _, m in materials do
		table.freeze(m)
	end
	return table.freeze({ level = level, gold = gold, materials = table.freeze(materials) })
end

Mounts.UPGRADE = table.freeze({
	[1] = table.freeze({
		[2] = step(20, 1500, { { id = "goblin_ear", n = 15 }, { id = "thick_hide", n = 10 } }),
		[3] = step(25, 2000, { { id = "werewolf_claw", n = 12 } }),
		[4] = step(30, 2500, { { id = "werewolf_claw", n = 20 }, { id = "ectoplasm", n = 10 } }),
		[5] = step(35, 4000, { { id = "ectoplasm", n = 15 } }),
	}),
	[2] = table.freeze({
		[2] = step(25, 2000, { { id = "werewolf_claw", n = 12 } }),
		[3] = step(30, 2500, { { id = "werewolf_claw", n = 20 }, { id = "ectoplasm", n = 10 } }),
		[4] = step(35, 4000, { { id = "ectoplasm", n = 15 } }),
		[5] = step(40, 6000, { { id = "ectoplasm", n = 20 } }),
	}),
	[3] = table.freeze({
		[2] = step(45, 7000, { { id = "ectoplasm", n = 20 } }),
		[3] = step(50, 8500, { { id = "salamander_scale", n = 15 } }),
		[4] = step(55, 10500, { { id = "salamander_scale", n = 15 }, { id = "magma_shard", n = 10 } }),
		[5] = step(60, 12500, { { id = "salamander_scale", n = 15 }, { id = "magma_shard", n = 15 } }),
	}),
	[4] = table.freeze({
		[2] = step(70, 22000, { { id = "magma_shard", n = 20 }, { id = "yeti_fur", n = 10 } }),
		[3] = step(75, 24000, { { id = "yeti_fur", n = 20 } }),
		[4] = step(80, 25500, { { id = "yeti_fur", n = 25 } }),
		[5] = step(85, 28000, { { id = "yeti_fur", n = 20 }, { id = "frost_scale", n = 10 } }),
	}),
	[5] = table.freeze({
		-- LICZBY had 20 yeti_fur + 15 frost_scale here: no level 90+ monster drops yeti fur (balance.spec), so 20 scales
		[2] = step(100, 32000, { { id = "frost_scale", n = 20 } }),
		[3] = step(100, 34000, { { id = "frost_scale", n = 20 } }),
		[4] = step(100, 36000, { { id = "frost_scale", n = 25 } }),
		[5] = step(100, 40000, { { id = "frost_scale", n = 30 } }),
	}),
}) :: { [number]: { [number]: UpgradeStep } }

-- The S97 curve (one for every mount, levels 2..10) and the start levels of that time: only the one-time migration of
-- old saves reads them (Logic/Mounts.migrateState: the refund of the shoeing paid then minus the new levels reached).
Mounts.LEGACY_UPGRADE = table.freeze({
	[2] = step(20, 1500, { { id = "goblin_ear", n = 15 }, { id = "thick_hide", n = 10 } }),
	[3] = step(25, 2000, { { id = "werewolf_claw", n = 12 } }),
	[4] = step(30, 2500, { { id = "werewolf_claw", n = 20 }, { id = "ectoplasm", n = 10 } }),
	[5] = step(40, 6000, { { id = "ectoplasm", n = 20 } }),
	[6] = step(50, 8500, { { id = "salamander_scale", n = 15 } }),
	[7] = step(60, 12500, { { id = "salamander_scale", n = 15 }, { id = "magma_shard", n = 15 } }),
	[8] = step(70, 22000, { { id = "magma_shard", n = 20 }, { id = "yeti_fur", n = 10 } }),
	[9] = step(80, 25500, { { id = "yeti_fur", n = 25 } }),
	[10] = step(90, 32000, { { id = "yeti_fur", n = 20 }, { id = "frost_scale", n = 15 } }),
}) :: { [number]: UpgradeStep }
Mounts.LEGACY_START = table.freeze({
	mount_horse = 1,
	mount_grimrok = 3,
	mount_morvane = 4,
	mount_azgor = 5,
	mount_vaelgrath = 6,
	mount_royal = 4,
}) :: { [string]: number }
Mounts.LEGACY_MAX_LEVEL = 10

-- Condition (owner 2026-12-15, LICZBY §4): every level also needs Condition, gathered by the mount that is ridden
-- (1 per `ridePerStuds` studs, at most `rideDaily` a day per character) and by feeding it oats (`OATS`: bought and fed
-- in one click from the mounts window, `cond` each, `perDay` a day, `goldPerLevel` x character level in gold).
-- Condition stops at the need of the next level and is spent by the shoeing. Never for Robux.
export type Condition = { toLevel: { [number]: number }, ridePerStuds: number, rideDaily: number }
Mounts.CONDITION = table.freeze({
	toLevel = table.freeze({ [2] = 300, [3] = 400, [4] = 500, [5] = 600 }),
	ridePerStuds = 100,
	rideDaily = 300,
}) :: Condition

export type Oats = { cond: number, perDay: number, goldPerLevel: number }
Mounts.OATS = table.freeze({ cond = 50, perDay = 2, goldPerLevel = 15 }) :: Oats

-- Personal boss drops (DESIGN-15 §2, S97): every winner of a kill rolls once for the boss's mount and once for its
-- mount skin. Flat chances: no kills-today ladder (that is the item pity of LootTables.bosses), no luck, no party
-- split. A roll is skipped when the character already owns the mount / the account already owns the skin.
-- Owner 2026-12-15: the mount is sure on the ceil(BOSS_PITY / mountChance)-th kill without it (a per-character
-- counter per boss, Logic/Mounts.pityKills); skins stay a flat roll.
export type BossDrop = { mount: string?, mountChance: number?, skin: string?, skinChance: number? }

local function drop(def: BossDrop): BossDrop
	return table.freeze(def)
end

Mounts.BOSS_DROPS = table.freeze({
	grimrok = drop({ mount = "mount_grimrok", mountChance = 0.02 }),
	morvane = drop({ mount = "mount_morvane", mountChance = 0.015, skin = "mountskin_shade", skinChance = 0.03 }),
	azgor = drop({ mount = "mount_azgor", mountChance = 0.012, skin = "mountskin_cinder", skinChance = 0.03 }),
	vaelgrath = drop({ mount = "mount_vaelgrath", mountChance = 0.01 }),
}) :: { [string]: BossDrop }

Mounts.BOSS_PITY = 2

local BY_ID: { [string]: MountDef } = {}
for _, def in LIST do
	assert(BY_ID[def.id] == nil, `Mounts: duplicate id {def.id}`)
	BY_ID[def.id] = def
end

Mounts.list = table.freeze(LIST)
Mounts.byId = table.freeze(BY_ID)

function Mounts.get(id: string): MountDef?
	return BY_ID[id]
end

return table.freeze(Mounts)
