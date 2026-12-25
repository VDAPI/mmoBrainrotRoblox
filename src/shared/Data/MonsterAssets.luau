--!strict
-- W26: the imported Tripo models (ReplicatedStorage.Assets.Monsters.<id>, docs/wyglad/SESJE-W.md) that replace the
-- generated look of a monster kind or boss. Data/MonsterLooks merges each entry into its look as `asset` (model = the
-- key, tint = true). The hitbox numbers are the generator's at LookScale 1, so the fight stays the same; the models
-- were scaled in Studio to the generator's height (hover plans stand `Anatomy.HOVER` above their root part).
-- rig "bones": clips from Data/MonsterClips/<id> (client/Anim/BoneClips); "static": no clips yet.
-- Variants (Data/MonsterAssetVariants) get an entry copied from their base's with `from` (the model and clips to use)
-- and `tint` (the multiply colour of its textures); a variant whose base has no entry yet keeps the generator.

local MonsterAssetVariants = require("./MonsterAssetVariants")

export type Entry = {
	rig: "bones" | "static",
	rootSize: { number },
	hipHeight: number,
	height: number,
	walkSpeed: number,
	visual: number?, -- filled below: the drawn model's size over the hitbox (looks only)
	from: string?, -- filled below for variants: the base kind whose model and clips this kind uses
	flat: boolean?, -- filled below for variants (Data/MonsterAssetVariants)
	tint: string?, -- filled below for variants: "#RRGGBB" multiply colour of the base model's textures
	-- template animation (owner 2026-10-25): a Data/BipedStyles style that animates the bones (Logic/BipedMotion)
	-- instead of the clips of Data/MonsterClips (a Data/QuadStyles one: Logic/QuadMotion; Data/FlyerStyles:
	-- Logic/FlyerMotion; Data/RigidStyles: the models without bones moved whole by Logic/RigidMotion, 2026-10-26)
	motion: string?,
	-- template animation: the weapon's direction in the right hand at rest (root space, -Z = forward): from the hand to
	-- the head/blade end, measured 2026-12-10 from the mesh's hand-weighted vertices (EditableMesh). A grip without the
	-- forward (-Z) part turned the blade backwards in the sword/great-sword mocap (owner: fire humanoids).
	grip: { number }?,
	-- template animation (2026-10-31): the kind's new model, animated by the style `motion` once it replaces the old one
	-- in Assets: a look with every bone named in `marker` takes it (the old model keeps the entry's own `motion`)
	remodel: { marker: { string }, motion: string }?,
}

local MonsterAssets: { [string]: Entry } = {
	bandit = {
		rig = "bones",
		rootSize = { 1.56, 1.77, 1.02 },
		hipHeight = 1.94,
		height = 4.77,
		walkSpeed = 7.2,
		motion = "humanoid1h",
	},
	desertMummy = {
		rig = "bones",
		rootSize = { 1.34, 1.86, 0.88 },
		hipHeight = 2.03,
		height = 5.33,
		walkSpeed = 8.0,
		motion = "brute",
	},
	-- 2026-12-25 (art/zespol/potwory/tombScarab, made in Blender): six legs, a horned head, mandibles and wing covers
	tombScarab = {
		rig = "static",
		rootSize = { 3.10, 2.28, 4.40 }, -- the shell, from its belly (0.62) to its crown, without the legs and the horn
		hipHeight = 0.62,
		height = 3.00,
		walkSpeed = 3.6,
		motion = "scarab",
	},
	dragonspawn = {
		rig = "bones",
		rootSize = { 1.70, 1.77, 1.11 },
		hipHeight = 1.94,
		height = 5.18,
		walkSpeed = 7.8,
		motion = "humanoid1h",
		grip = { 0.16, 0.98, -0.06 },
	},
	flameSmith = {
		rig = "bones",
		rootSize = { 2.00, 1.86, 1.29 },
		hipHeight = 2.03,
		height = 4.73,
		walkSpeed = 7.1,
		motion = "humanoid1h",
		grip = { 0.84, 0.35, -0.41 },
	},
	darkCultist = {
		rig = "bones",
		rootSize = { 1.49, 1.77, 0.97 },
		hipHeight = 2.15,
		height = 5.85,
		walkSpeed = 8.8,
		motion = "caster",
	},
	renegadeDwarf = {
		rig = "bones",
		rootSize = { 2.07, 1.36, 1.34 },
		hipHeight = 1.45,
		height = 4.12,
		walkSpeed = 6.2,
		motion = "humanoid2h", -- 2026-10-31: a two-handed weapon (the great sword mocap)
		grip = { 0.42, -0.17, -0.89 },
	},
	koboldMiner = {
		rig = "bones",
		rootSize = { 1.41, 1.53, 1.22 },
		hipHeight = 1.37,
		height = 3.45,
		walkSpeed = 5.2,
		motion = "humanoid1h",
		grip = { 0.25, 0.07, -0.96 },
	},
	fireImp = {
		rig = "bones",
		rootSize = { 1.34, 1.19, 0.88 },
		hipHeight = 1.26,
		height = 4.08,
		walkSpeed = 6.1,
		motion = "caster",
	},
	forestWraith = {
		rig = "bones",
		rootSize = { 1.83, 2.91, 1.50 },
		hipHeight = 2.75,
		height = 6.33,
		walkSpeed = 9.5,
		motion = "ghost",
	},
	hrimvald = {
		rig = "bones",
		rootSize = { 2.58, 2.95, 1.66 },
		hipHeight = 3.29,
		height = 8.79,
		walkSpeed = 13.2,
		motion = "hrimvald", -- 2026-10-26: the boss on the biped template (Data/BossStyles)
	},
	frostGiant = {
		rig = "bones",
		rootSize = { 2.29, 2.78, 1.48 },
		hipHeight = 3.10,
		height = 6.91,
		walkSpeed = 10.4,
		motion = "humanoid2h", -- 2026-10-31: a two-handed weapon (the great sword mocap)
		grip = { 0.19, 0.92, -0.33 },
	},
	goblinShaman = {
		rig = "bones",
		rootSize = { 1.34, 1.31, 0.88 },
		hipHeight = 1.43,
		height = 4.65,
		walkSpeed = 7.0,
		motion = "caster",
	},
	grimrok = {
		rig = "bones",
		rootSize = { 2.29, 1.61, 1.48 },
		hipHeight = 1.75,
		height = 5.40,
		walkSpeed = 8.1,
		motion = "grimrok", -- 2026-10-26: the boss on the biped template (Data/BossStyles)
	},
	frozenKnight = {
		rig = "bones",
		rootSize = { 1.78, 1.94, 1.16 },
		hipHeight = 2.13,
		height = 5.00,
		walkSpeed = 7.5,
		motion = "humanoid1h",
		grip = { 0.31, -0.62, -0.72 },
	},
	-- 2026-12-25 (art/zespol/potwory/iceWraith, made in Blender): it floats on a robe of bones, 29 in all. The kind's
	-- size is 0.77 (the model is drawn at the game's size, `visual` is at least 1.3): the hitbox here is over it
	iceWraith = {
		rig = "static",
		rootSize = { 1.95, 3.90, 1.75 }, -- in the game 1.50 x 3.00 x 1.35: the robe under the belt to the hood
		hipHeight = 2.86, -- .. 2.20
		height = 6.44, -- the crown's tip (the drawn height: x 0.77 x 1.3)
		walkSpeed = 5,
		motion = "iceWraith",
	},
	fireGolem = {
		rig = "bones",
		rootSize = { 2.58, 2.75, 2.08 },
		hipHeight = 1.27,
		height = 4.58,
		walkSpeed = 6.9,
		motion = "humanoid1h",
		grip = { 0, -1, 0 },
	},
	marshWitch = {
		rig = "bones",
		rootSize = { 1.41, 1.91, 1.27 },
		hipHeight = 2.20,
		height = 6.05,
		walkSpeed = 9.1,
		motion = "caster",
	},
	necromancer = {
		rig = "bones",
		rootSize = { 1.41, 1.77, 0.93 },
		hipHeight = 2.15,
		height = 5.18,
		walkSpeed = 7.8,
		motion = "caster",
	},
	azgor = {
		rig = "bones",
		rootSize = { 2.58, 3.00, 2.10 },
		hipHeight = 1.42,
		height = 5.70,
		walkSpeed = 8.6,
		motion = "azgor", -- 2026-10-26: the boss on the biped template (Data/BossStyles)
	},
	ashOrc = {
		rig = "bones",
		rootSize = { 2.07, 1.97, 1.34 },
		hipHeight = 2.17,
		height = 5.01,
		walkSpeed = 7.5,
		motion = "humanoid2h", -- 2026-10-31: a two-handed weapon (the great sword mocap)
		grip = { 0.46, -0.25, -0.85 },
	},
	skeletonGuard = {
		rig = "bones",
		rootSize = { 1.56, 1.77, 1.02 },
		hipHeight = 1.94,
		height = 4.82,
		walkSpeed = 7.2,
		motion = "humanoid1h",
		grip = { -0.11, -0.41, -0.9 },
	},
	swampTroll = {
		rig = "bones",
		rootSize = { 2.60, 3.09, 2.92 },
		hipHeight = 1.74,
		height = 4.72,
		walkSpeed = 7.1,
		motion = "humanoid1h",
		grip = { -0.12, -0.23, -0.97 },
	},
	morvane = {
		rig = "bones",
		rootSize = { 1.49, 2.03, 0.97 },
		hipHeight = 2.47,
		height = 6.79,
		walkSpeed = 10.2,
		motion = "morvane", -- 2026-10-26: the boss on the biped template (Data/BossStyles)
	},
	werewolf = {
		rig = "bones",
		rootSize = { 2.20, 2.85, 2.60 },
		hipHeight = 1.49,
		height = 4.98,
		walkSpeed = 7.5,
		motion = "brute",
	},
	spectralStag = {
		rig = "static",
		rootSize = { 1.70, 2.36, 3.90 },
		hipHeight = 3.29,
		height = 9.53,
		walkSpeed = 5.6,
		motion = "stag",
	},
	yeti = {
		rig = "bones",
		rootSize = { 2.70, 3.22, 3.03 },
		hipHeight = 1.59,
		height = 4.76,
		walkSpeed = 7.1,
		motion = "brute",
	},
	crystalGuardian = {
		rig = "bones",
		rootSize = { 3.08, 2.58, 3.08 },
		hipHeight = 1.36,
		height = 5.10,
		walkSpeed = 7.6,
		motion = "brute",
	},
	goblinScout = {
		rig = "bones",
		rootSize = { 1.34, 1.27, 0.88 },
		hipHeight = 1.36,
		height = 3.67,
		walkSpeed = 5.5,
		motion = "humanoid1h",
		grip = { 0.1, -0.95, -0.2 },
	},
	magmaGolem = {
		rig = "bones",
		rootSize = { 2.58, 3.12, 2.12 },
		hipHeight = 1.49,
		height = 5.16,
		walkSpeed = 7.7,
		motion = "brute",
	},
	wolf = {
		rig = "static",
		rootSize = { 1.56, 1.34, 2.91 },
		hipHeight = 1.06,
		height = 3.39,
		walkSpeed = 5.1,
		motion = "canine",
	},
	boar = {
		rig = "static",
		rootSize = { 1.94, 1.77, 3.02 },
		hipHeight = 0.70,
		height = 2.74,
		walkSpeed = 4.1,
		motion = "boar",
	},
	wasteHyena = {
		rig = "static",
		rootSize = { 1.56, 1.72, 3.05 },
		hipHeight = 0.97,
		height = 3.70,
		walkSpeed = 5.6,
		motion = "canine",
	},
	iceMammoth = {
		rig = "static",
		rootSize = { 2.91, 2.69, 3.99 },
		hipHeight = 1.72,
		height = 4.97,
		walkSpeed = 7.5,
		motion = "mammoth",
	},
	youngFrostDragon = {
		rig = "static",
		rootSize = { 1.82, 1.61, 3.23 },
		hipHeight = 1.17,
		height = 3.83,
		walkSpeed = 5.7,
		-- 2026-10-26: the regular wyvern's style until its new model (Data/BipedStyles frostDragon)
		motion = "frostDragon",
		-- 2026-10-31: the new Tripo model (four legs, wing chains) on Data/QuadStyles dragon, picked by its bones (the
		-- old model's are BoneRoot, Hip, L_Thigh ...)
		remodel = { marker = { "tripo::Spine_4", "bone_21" }, motion = "dragon" },
	},
	wyvern = {
		rig = "static",
		rootSize = { 1.86, 1.61, 3.23 },
		hipHeight = 1.17,
		height = 3.63,
		walkSpeed = 5.4,
		motion = "wyvernRegular",
	},
	peakHarpy = {
		rig = "static",
		rootSize = { 1.40, 1.72, 1.18 },
		hipHeight = 3.54,
		height = 6.20,
		walkSpeed = 9.3,
		motion = "harpy",
	},
	ashVulture = {
		rig = "static",
		rootSize = { 1.23, 1.18, 1.83 },
		hipHeight = 2.88,
		height = 5.02,
		walkSpeed = 7.5,
		motion = "vulture",
	},
	iceElemental = {
		rig = "static",
		rootSize = { 1.61, 1.94, 1.61 },
		hipHeight = 2.78,
		height = 5.00,
		walkSpeed = 7.5,
		motion = "iceElemental",
	},
	basilisk = {
		rig = "static",
		rootSize = { 1.94, 1.34, 3.56 },
		hipHeight = 0.38,
		height = 2.04,
		walkSpeed = 3.1,
		motion = "lizard",
		remodel = { marker = { "HR_Hock", "FR_Elbow" }, motion = "basilisk" }, -- its skeleton of 2026-12-23
	},
	desertScorpion = {
		rig = "static",
		rootSize = { 1.94, 0.96, 2.15 },
		hipHeight = 0.33,
		height = 3.60,
		walkSpeed = 4.7,
		motion = "scorpion",
	},
	-- 2026-12-25 (art/zespol/potwory/shoreCrab, made in Blender): eight legs and two pincers on bones
	shoreCrab = {
		rig = "static",
		rootSize = { 2.60, 1.17, 2.00 }, -- the shell (its belly 0.58 to its crown 1.75), without the legs and pincers
		hipHeight = 0.58,
		height = 1.79,
		walkSpeed = 4.4,
		motion = "crab",
	},
	bloodBat = {
		rig = "static",
		rootSize = { 1.07, 1.29, 1.07 },
		hipHeight = 2.76,
		height = 5.13,
		walkSpeed = 7.7,
		motion = "bat",
	},
	-- 2026-12-25 (art/zespol/potwory/gargoyle, made in Blender): a biped with wings on 22 bones
	gargoyle = {
		rig = "static",
		rootSize = { 2.40, 2.75, 2.00 }, -- the trunk, from the groin (1.60) to the shoulders, without arms and wings
		hipHeight = 1.60,
		height = 6.14, -- the wings' tips; the horns 5.35
		walkSpeed = 4.2,
		motion = "gargoyle",
	},
	carrionCrow = {
		rig = "static",
		rootSize = { 1.23, 1.18, 1.83 },
		hipHeight = 2.88,
		height = 4.33,
		walkSpeed = 6.5,
		motion = "crow",
	},
	bogSerpent = {
		rig = "static",
		rootSize = { 1.40, 1.04, 1.72 },
		hipHeight = 0.10,
		height = 1.60,
		walkSpeed = 2.4,
		motion = "serpent",
		remodel = { marker = { "Neck_2", "Coil_2" }, motion = "bogSerpent" }, -- its skeleton of 2026-12-23
	},
	swampToad = {
		rig = "static",
		rootSize = { 2.26, 1.56, 2.15 },
		hipHeight = 0.17,
		height = 2.02,
		walkSpeed = 3.0,
		motion = "toad",
		remodel = { marker = { "HR_Hock", "FR_Elbow" }, motion = "toadling" }, -- its skeleton of 2026-12-23
	},
	rotEnt = {
		rig = "static",
		rootSize = { 1.94, 4.64, 1.94 },
		hipHeight = 0.61,
		height = 6.88,
		walkSpeed = 10.3,
		motion = "ent",
		remodel = { marker = { "Trunk_2", "Trunk_3" }, motion = "rotEnt" }, -- its skeleton of 2026-12-23
	},
	salamander = {
		rig = "static",
		rootSize = { 1.40, 1.02, 2.91 },
		hipHeight = 0.36,
		height = 1.71,
		walkSpeed = 2.6,
		motion = "lizard",
		remodel = { marker = { "LeftUpLeg", "RightForeArm" }, motion = "salamander" }, -- its skeleton of 2026-12-23
	},
	caveSpider = {
		rig = "static",
		rootSize = { 1.50, 1.02, 1.50 },
		hipHeight = 0.54,
		height = 2.35,
		walkSpeed = 3.5,
		motion = "spider",
	},
	lynx = {
		rig = "static",
		rootSize = { 1.56, 1.34, 2.91 },
		hipHeight = 1.06,
		height = 3.61,
		walkSpeed = 5.4,
		motion = "cat",
		remodel = { marker = { "HR_Hock", "FR_Elbow" }, motion = "felid" }, -- its skeleton of 2026-12-23
	},
	rabbit = {
		rig = "static",
		rootSize = { 1.50, 1.34, 1.94 },
		hipHeight = 0.28,
		height = 2.96,
		walkSpeed = 4.4,
		motion = "hare",
		remodel = { marker = { "HR_Hock", "FR_Elbow" }, motion = "hopper" }, -- its skeleton of 2026-12-23
	},
	-- owner 2026-10-20: the serpent model (first imported as youngFrostDragon) is the Frost Wyrm
	frostWyrm = {
		rig = "static",
		rootSize = { 1.66, 1.53, 1.72 },
		hipHeight = 0.20,
		height = 2.00,
		walkSpeed = 3.0,
		motion = "serpent",
	},
	-- owner 2026-10-20: the bear (blackBear inherits it with its tint) and the frost dragon boss; the young frost dragon
	-- above got its own small dragon model the same day
	brownBear = {
		rig = "static",
		rootSize = { 2.37, 1.99, 3.45 },
		hipHeight = 1.05,
		height = 3.70,
		walkSpeed = 5.1,
		motion = "bear",
	},
	ghoul = {
		rig = "bones",
		rootSize = { 1.25, 2.52, 2.24 },
		hipHeight = 1.34,
		height = 3.90,
		walkSpeed = 5.8,
		motion = "brute",
	},
	specter = {
		rig = "static",
		rootSize = { 1.83, 2.91, 1.50 },
		hipHeight = 2.75,
		height = 6.33,
		walkSpeed = 9.5,
		motion = "specter",
	},
	vaelgrath = {
		rig = "static",
		rootSize = { 1.94, 1.61, 3.23 },
		hipHeight = 1.17,
		height = 4.70,
		walkSpeed = 7.0,
		motion = "wyvern",
	},
}

-- Owner 2026-10-20: the models looked too small next to the players. Only the drawn model grows (the hitbox, the hip
-- height and the fight stay the generator's): x1.3, small creatures up to a drawn height of VISUAL_MIN studs (at most
-- x2.2).
local VISUAL = 1.3
local VISUAL_MIN = 3.4
local VISUAL_MAX = 2.2
for _, entry in MonsterAssets do
	entry.visual = math.clamp(VISUAL_MIN / entry.height, VISUAL, VISUAL_MAX)
end

-- Variants: the base's numbers (the same model at the variant's own LookScale), its model and clips by `from`.
for id, variant in MonsterAssetVariants do
	local base = MonsterAssets[variant.from]
	if base and not base.from and not MonsterAssets[id] then
		MonsterAssets[id] = {
			rig = base.rig,
			rootSize = base.rootSize,
			hipHeight = base.hipHeight,
			height = base.height,
			walkSpeed = base.walkSpeed,
			visual = base.visual,
			motion = base.motion,
			grip = base.grip,
			remodel = base.remodel,
			from = variant.from,
			tint = variant.tint,
			flat = variant.flat,
		}
	end
end

return MonsterAssets
