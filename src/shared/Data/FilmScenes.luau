--!strict
-- Film scenes on one command (owner 2026-12-25: "I type a command, I record", "simulate many players at times", "scenes
-- with the HUD may stay"): /film <number> sets the whole scene up by itself: the place, the hour, the heroes with
-- their gear, the crowd of figures that look like other players, the monsters or the boss, the camera (one or more
-- takes of the same action) and the hidden interface; at the end the owner's character comes back where it stood.
-- Nothing of the owner's character changes: in a camera scene it stands hidden on `stand`, in a `hud` scene it is
-- played by the owner as always.
-- Logic/FilmStage turns a scene into figures (who, in what, along which path, casting when), the same on the server
-- (Admin/FilmStage builds the bodies, spawns the monsters, times the hits) and on the client (Film/Stage moves them).
-- Coordinates of a `map` scene are map-local. A `boss` scene has no coordinates: its figures stand by `polar` (degrees off
-- the boss-to-owner line, studs off the boss's body) and its cameras circle the boss. Heights of cameras are studs over
-- the ground under the camera's own look target.
-- Films are cut to 9:16: the action stays in the middle, cameras use a tall frame.

local ClassLooks = require("./ClassLooks")
local FilmPath = require("../Logic/FilmPath")

export type Pair = { number }
export type Point = { number } -- { x, z }

-- What a figure looks like. Everything optional: the figure's class fills it (HEROES for the four named heroes).
export type Kit = {
	class: string,
	name: string?,
	outfit: string?, -- Data/Cosmetics "outfit" (nil: the class's hero's)
	weapon: string,
	offhand: string?,
	level: number?, -- picks the weapon model's tier (default 100)
	rarity: number?, -- Data/Rarities key of the weapon (nil: Mythic)
	fx: string?, -- weapon effect
	aura: string?, -- Data/Cosmetics "aura"
	mount: string?,
	skin: string?, -- mount look
	pet: string?,
	face: number?, -- the face, hair and build: a row of LOOKS (nil: the class's hero)
}

-- `on`: what the skill is aimed at: a pack of the scene (its number), the boss, or a hero (a heal on figure n).
export type Cast = {
	at: number,
	skill: string,
	pack: number?,
	boss: boolean?,
	ally: number?,
	kill: boolean?, -- the pack falls to this blow
}

export type Figure = {
	kit: Kit,
	path: { Point }, -- one point: it stands there
	face: Point?, -- a standing figure looks here
	polar: Pair?, -- boss scenes: { degrees, studs off the body }
	speed: number, -- studs per second along the path
	start: number, -- studs along the path at t = 0
	wait: number, -- seconds before it sets off
	casts: { Cast },
	emotes: { { at: number, id: string } },
	window: Pair?, -- seen only between these seconds
	hero: boolean?,
}

-- A crowd made up by Logic/FilmStage: `plan` says what it does.
--   stroll: walkers up and down the `lanes`, `idle` of them standing in twos and threes at the `spots`
--   column: riders in pairs along `path`
--   ring:   fighters round the boss, melee close, ranged behind
--   hunt:   small parties, one at each pack of `packs`
export type Lane = { a: Point, b: Point, width: number }
export type Crowd = {
	plan: "stroll" | "column" | "ring" | "hunt",
	count: number,
	seed: number,
	lanes: { Lane }?,
	spots: { Point }?,
	idle: number?,
	path: { Point }?,
	speed: number?,
	side: number?, -- studs of a column's riders off its middle
	packs: { number }?,
	mounts: number?, -- share riding (stroll)
	pets: number?, -- share with a pet
}

export type Pack = {
	at: Point,
	monster: string,
	level: number,
	count: number,
	spread: number,
	respawn: boolean?, -- comes back when it fell (long `hud` scenes)
}

export type Camera = {
	focus: ("hero" | "boss" | "party")?, -- what an orbit / follow is about (default hero = the first figure;
	-- party = the middle of the heroes of a boss scene, facing the boss: angle 0 is behind them)
	orbit: FilmPath.Orbit?,
	follow: FilmPath.Follow?,
	pos: { FilmPath.Vec }?, -- map-local x, z; y over the ground
	look: { FilmPath.Vec }?,
}

export type Take = {
	seconds: number,
	from: number?, -- the action's second this take starts at (default 0)
	fov: Pair?,
	ease: FilmPath.Ease?,
	calm: boolean?, -- a boss's portrait: it alone, the camera goes round with its face
	still: boolean?, -- a hero's face: the pack stays where it stands (rushing in, it stood before the lens)
	exposure: number?, -- instead of the scene's
	haze: number?, -- share of the place's haze left (a view from high up)
	win: boolean?, -- a boss scene's last take: the boss gone, the heroes abreast at WIN, cheering, nothing cast
	camera: Camera,
}

export type Scene = {
	n: number, -- /film <n>
	id: string,
	map: string?, -- nil in a boss scene
	boss: string?, -- Data/Bosses id: its dungeon, or the world boss
	stand: Point?, -- where the owner's character stands (hidden, or played in a `hud` scene)
	face: Point?,
	hour: number?,
	clear: { Point }?, -- posts and the like in the camera's way, out of the picture on the owner's client
	charge: number?, -- the action's second pack 1 rushes at the first hero (until then it stands)
	exposure: number?, -- the picture lighter (+) or darker (-), in stops: a dark forest, faces over snow
	key: boolean?, -- a dark land: a soft light goes with the heroes
	hud: boolean?, -- the owner plays, the interface stays, no camera; ends with /film stop
	zoom: number?, -- a hud scene: studs the owner's camera opens at (the owner zooms on)
	seconds: number?, -- a hud scene's length of the crowd's action
	heroes: { Figure },
	crowd: Crowd?,
	packs: { Pack }?,
	loot: { Point }?, -- where a look-only mythic drop lies
	takes: { Take },
}

local FilmScenes = {}

-- Where the four heroes stand in a `win` take: { studs to the side, studs off the body }, no face behind another.
FilmScenes.WIN = { { -1.3, 8 }, { 2.6, 10.2 }, { -3.8, 11 }, { 0.9, 13 } } :: { Pair }

FilmScenes.SLATE = 1.6 -- seconds of the black card (scene and take) before a take
-- The takes are framed for an upright picture (TikTok). A wide window (the video of the game's Roblox page, 16:9) shows the
-- same height and three times the width, so a figure gets lost in it: the lens closes to this share of the height. A boss
-- keeps the whole height.
FilmScenes.WIDE_LENS = 0.82
FilmScenes.WIN_CLEAR = 3 -- more seconds of it before a `win` take: the blows on their way land unseen
FilmScenes.WIN_HUSH = 20 -- seconds the fight rests for that take, from the black card on
FilmScenes.PREROLL = 0.6 -- seconds of the action's camera standing still before it moves
FilmScenes.HOLD = 0.5
FilmScenes.SETTLE = 1.2 -- seconds after everything stands before the first picture
FilmScenes.LOAD = 25 -- seconds at most to load the figures' pictures and meshes
FilmScenes.BOSS_WAIT = 25 -- seconds at most until the boss stands
FilmScenes.BOSS_SETTLE = 5 -- seconds after it rose (its own arrival scene) before the first take
FilmScenes.HUD_COUNT = 3 -- seconds of black before a hud scene opens
FilmScenes.MAX_CROWD = 40 -- figures besides the heroes (smooth picture)
FilmScenes.CAST_GAP = { 1.7, 3.1 } :: Pair -- seconds between two casts of a crowd figure
FilmScenes.TURN = 3 -- studs of path a walker's turn is spread over
FilmScenes.PAUSE = 1.4 -- seconds a stroller stands at the end of its lane
FilmScenes.HIT_LAG = 0.12 -- seconds after the motion's blow the number shows
FilmScenes.DAMAGE = { 2400, 8600 } :: Pair -- the numbers shown over struck monsters
FilmScenes.TAKEN = { 380, 1240 } :: Pair -- and over a hero the boss strikes (nothing is dealt)
FilmScenes.TAKEN_OTHER = 0.3 -- share of those blows that land on another hero than the nearest
FilmScenes.CRIT = 0.3 -- share shown as critical
FilmScenes.TAG_PACK = "FilmPack" -- attribute of a scene monster: the number of its pack

-- The four heroes of every film (the kits of /film actors' cast, dressed up).
FilmScenes.HEROES = {
	Warrior = {
		class = "Warrior",
		name = "Kael",
		outfit = "outfit_b_zelazny_lord",
		weapon = "sword2h",
		fx = "weapon_flame",
		face = 1,
	},
	Mage = {
		class = "Mage",
		name = "Lyra",
		outfit = "outfit_mage_ashen",
		weapon = "staff",
		offhand = "orb", -- no weapon effect: at a staff's head it burns before the face (trial 2026-12-30)
		face = 2,
	},
	Hunter = {
		class = "Hunter",
		name = "Ryn",
		outfit = "outfit_hunter_frostpeak",
		weapon = "longbow",
		offhand = "quiver",
		fx = "weapon_frost",
		face = 3,
	},
	Cleric = {
		class = "Cleric",
		name = "Elden",
		outfit = "outfit_cleric_dawnguard",
		weapon = "scepter",
		offhand = "relic",
		face = 4,
	},
} :: { [string]: Kit }

-- The faces of the films, picked by hand (a rolled one can come out plain or odd): 1–4 the heroes, 5–8 a second one of
-- each class of the other sex, the rest dealt to the crowd, none twice in a scene. face, skin, hair, hair colour, brows,
-- beard, eyes, build (Data/ClassLooks); a face k_... makes the whole figure a woman (2026-12-30: half of everybody).
local LOOKS: { { string } } = {
	{ "stern", "4", "warrior", "auburn", "3", "short", "green", "strong" }, -- Kael
	{ "k_vera", "1", "k_waves", "copper", "k2", "none", "blue", "medium" }, -- Lyra
	{ "k_runa", "5", "k_sidebraid", "black", "k3", "none", "ice", "medium" }, -- Ryn
	{ "weary", "3", "slicked", "chestnut", "5", "full", "grey", "medium" }, -- Elden (white hair burns out in holy light)
	{ "k_sana", "3", "k_highpony", "black", "k1", "none", "amber", "medium" }, -- Warrior
	{ "sharp", "2", "mane", "dark", "4", "goatee", "blue", "medium" }, -- Mage
	{ "calm", "7", "braid", "black", "4", "goatee", "hazel", "medium" }, -- Hunter
	{ "k_mila", "2", "k_crown", "paleblond", "k1", "none", "green", "medium" }, -- Cleric
	{ "k_mila", "4", "k_twinbraids", "red", "k2", "none", "green", "medium" },
	{ "scarred", "5", "slicked", "dark", "3", "stubble", "brown", "strong" },
	{ "k_vera", "8", "k_curls", "black", "k4", "none", "brown", "medium" },
	{ "bearded", "4", "short", "chestnut", "5", "bushy", "brown", "strong" },
	{ "k_runa", "1", "k_bob", "blond", "k1", "none", "grey", "medium" },
	{ "young", "2", "fringe", "blond", "1", "none", "blue", "medium" },
	{ "k_sana", "6", "k_waves", "dark", "k3", "none", "hazel", "medium" },
	{ "stern", "11", "ponytail", "dark", "6", "vandyke", "hazel", "medium" },
	{ "k_mila", "3", "k_halfup", "chestnut", "k1", "none", "blue", "medium" },
	{ "weary", "2", "mane", "grey", "3", "long", "blue", "medium" },
	{ "k_vera", "2", "k_lowpony", "auburn", "k2", "none", "amber", "medium" },
	{ "calm", "8", "curls", "dark", "3", "chinstrap", "brown", "strong" },
	{ "k_runa", "10", "k_pixie", "black", "k4", "none", "brown", "medium" },
	{ "stern", "2", "braid", "blond", "5", "full", "blue", "strong" },
	{ "k_sana", "1", "k_fringe", "red", "k2", "none", "ice", "medium" },
	{ "scarred", "3", "charmer", "auburn", "4", "short", "green", "medium" },
	{ "k_mila", "7", "k_chignon", "dark", "k3", "none", "hazel", "medium" },
	{ "stern", "4", "warrior", "darkblond", "3", "moustache", "grey", "strong" },
	{ "k_vera", "4", "k_highpony", "white", "k1", "none", "blue", "medium" },
	{ "freckled", "3", "charmer", "copper", "2", "stubble", "blue", "medium" },
	{ "k_runa", "3", "k_curls", "copper", "k2", "none", "green", "medium" },
	{ "sharp", "12", "ponytail", "black", "5", "goatee", "brown", "strong" },
	{ "k_sana", "9", "k_twinbraids", "black", "k4", "none", "brown", "medium" },
	{ "weary", "11", "short", "grey", "6", "short", "brown", "medium" },
	{ "k_mila", "1", "k_bob", "paleblond", "k1", "none", "grey", "medium" },
	{ "calm", "2", "bun", "auburn", "5", "full", "hazel", "medium" },
	{ "k_vera", "5", "k_crown", "brown", "k3", "none", "hazel", "medium" },
	{ "stern", "8", "warrior", "black", "3", "short", "amber", "strong" },
	{ "k_runa", "2", "k_lowpony", "grey", "k1", "none", "ice", "medium" },
	{ "bearded", "2", "long", "grey", "6", "long", "grey", "medium" },
	{ "k_sana", "4", "k_halfup", "auburn", "k2", "none", "green", "medium" },
	{ "scarred", "1", "short", "darkblond", "4", "goatee", "ice", "strong" },
	{ "k_mila", "11", "k_sidebraid", "blond", "k2", "none", "amber", "medium" },
	{ "calm", "11", "slicked", "black", "2", "moustache", "darkbrown", "medium" },
	{ "k_vera", "3", "k_pixie", "red", "k1", "none", "green", "medium" },
	{ "weary", "1", "curls", "white", "5", "bushy", "blue", "strong" },
	{ "k_runa", "7", "k_waves", "black", "k3", "none", "amber", "medium" },
	{ "young", "3", "fringe", "red", "3", "chinstrap", "green", "medium" },
	{ "k_sana", "2", "k_chignon", "chestnut", "k1", "none", "blue", "medium" },
	{ "stern", "9", "slicked", "black", "4", "full", "brown", "strong" },
	{ "scarred", "7", "mane", "dark", "5", "vandyke", "hazel", "medium" },
}
FilmScenes.LOOKS = LOOKS
FilmScenes.HERO_LOOKS = 8

-- The sex of a face of LOOKS: "f" or "m" (Data/Cosmetics `body` of an outfit cut for one of them).
function FilmScenes.sexOf(face: number?): string
	local row = LOOKS[face or 1] or LOOKS[1]
	return if string.sub(row[1], 1, 2) == "k_" then "f" else "m"
end

function FilmScenes.look(face: number?): ClassLooks.Look
	local row = LOOKS[face or 1] or LOOKS[1]
	local woman = FilmScenes.sexOf(face) == "f"
	local out: any = table.clone(if woman then ClassLooks.DEFAULT_LOOK_F else ClassLooks.DEFAULT_LOOK)
	out.face = `face_{row[1]}`
	out.skin = `skin_{row[2]}`
	out.hair = `hair_{row[3]}`
	out.hairColor = `hc_{row[4]}`
	out.brows = `brows_{row[5]}`
	out.beard = `beard_{row[6]}`
	out.eyes = `ec_{row[7]}`
	out.build = `build_{row[8]}`
	return out
end

-- What the crowd is dressed from (the wardrobe's outfits of body B, no starting ones; Logic/FilmStage deals them
-- out so that no outfit repeats before all of a class that fit the figure's sex were worn).
FilmScenes.WARDROBE = {
	Warrior = {
		outfits = {
			"outfit_warrior_frostpeak",
			"outfit_b_straznik_bramy",
			"outfit_b_zelazna_pani",
			"outfit_b_rycerz_zmierzchu",
			"outfit_warrior_ashen",
			"outfit_b_najemnik_polnocy",
			"outfit_b_tarczowniczka",
			"outfit_warrior_meadows",
			"outfit_warrior_bannerlord",
			"outfit_lc_nightlord_black",
			"outfit_warrior_duskwood",
		},
		arms = {
			{ "sword1h", "shield" },
			{ "axe2h" },
			{ "sword2h" },
			{ "mace1h", "shield" },
			{ "spear2h" },
			{ "hammer2h" },
			{ "axe1h", "shield" },
		},
	},
	Mage = {
		outfits = {
			"outfit_mage_frostpeak",
			"outfit_b_astrolog",
			"outfit_b_wiedzma_ksiezyca",
			"outfit_b_mag_szronu",
			"outfit_mage_duskwood",
			"outfit_b_szlachcic",
			"outfit_b_dama_dworu",
			"outfit_lc_wizard_star",
			"outfit_mage_autumn",
			"outfit_mage_warlock",
			"outfit_lc_rose_starry",
		},
		arms = { { "staff", "tome" }, { "runestaff" }, { "wand", "orb" }, { "staff", "orb" } },
	},
	Hunter = {
		outfits = {
			"outfit_hunter_ashen",
			"outfit_b_straznik_lasu",
			"outfit_b_lowczyni_jelenia",
			"outfit_b_tropiciel",
			"outfit_hunter_meadows",
			"outfit_b_wydmowy_biegacz",
			"outfit_b_lowca_nocy",
			"outfit_b_zimowe_swieto",
			"outfit_hunter_wolfpelt",
			"outfit_lc_wanderer_indigo",
			"outfit_hunter_duskwood",
		},
		arms = { { "bow", "quiver" }, { "crossbow", "quiver" }, { "longbow", "quiver" }, { "heavycrossbow", "quiver" } },
	},
	Cleric = {
		outfits = {
			"outfit_cleric_frostpeak",
			"outfit_b_zakon_lampy",
			"outfit_b_strazniczka_plomienia",
			"outfit_b_wyrocznia",
			"outfit_b_kaplan_switu",
			"outfit_cleric_ashen",
			"outfit_b_mieszczka",
			"outfit_b_mieszczanin",
			"outfit_cleric_inquisitor",
			"outfit_cleric_meadows",
		},
		arms = { { "holystaff" }, { "mace1h", "shield" }, { "scepter", "relic" }, { "flail1h", "shield" } },
	},
} :: { [string]: { outfits: { string }, arms: { { string } } } }
FilmScenes.CLASSES = { "Warrior", "Mage", "Hunter", "Cleric" }
FilmScenes.NAMES = {
	m = {
		"Torvin",
		"Aske",
		"Corwin",
		"Finnic",
		"Brannoc",
		"Garrick",
		"Oswin",
		"Halric",
		"Alden",
		"Bryn",
		"Dorrik",
		"Falk",
		"Hale",
		"Joren",
		"Marek",
		"Perrin",
		"Ulric",
		"Cedric",
		"Rurik",
		"Leoric",
		"Tobin",
	},
	f = {
		"Mirabel",
		"Juna",
		"Sable",
		"Edda",
		"Rowena",
		"Ysolde",
		"Tamsin",
		"Nerys",
		"Vesna",
		"Petra",
		"Cassia",
		"Elara",
		"Greta",
		"Isolde",
		"Kestrel",
		"Linnea",
		"Odette",
		"Runa",
		"Sunniva",
		"Thea",
		"Wrenna",
	},
}
FilmScenes.WEAPON_FX = { "weapon_flame", "weapon_frost", "weapon_holy", "weapon_thorn_whole" }
FilmScenes.PETS = { "pet_fox", "pet_owl", "pet_dragon", "pet_cat", "pet_hound", "pet_s1_snowfox", "pet_s2_wolfpup" }
FilmScenes.MOUNTS = {
	{ "mount_horse", "mountskin_dapple" },
	{ "mount_azgor", "mountskin_lion_sun" },
	{ "mount_grimrok", "mountskin_warg_frost" },
	{ "mount_royal", "mountskin_griffin_gold" },
	{ "mount_morvane" },
	{ "mount_horse", "mountskin_herald" },
	{ "mount_vaelgrath", "mountskin_drake_storm" },
	{ "mount_grimrok" },
	{ "mount_azgor" },
	{ "mount_royal", "mountskin_griffin_sky" },
} :: { { string } }
FilmScenes.RARITIES = { 2, 3, 3, 4, 5 } -- of the crowd's weapons (Data/Rarities)
FilmScenes.LEVELS = { 100, 90, 80, 70, 60, 45, 30 } -- the crowd's weapon tiers
FilmScenes.TALK = { "wave", "laugh", "nod", "point", "cheer", "bow", "shrug", "clap" }
-- What a crowd fighter casts and how far off the target it stands
FilmScenes.FIGHT = {
	Warrior = { skills = { "cleave", "brutalStrike", "warStomp" }, off = 3 },
	Mage = { skills = { "fireball", "frostNova", "meteor" }, off = 24 },
	Hunter = { skills = { "volley", "arrowRain", "stormArrow" }, off = 20 },
	Cleric = { skills = { "holyStrike", "judgement" }, off = 7 },
} :: { [string]: { skills: { string }, off: number } }

local HEROES = FilmScenes.HEROES

local function v(x: number, y: number, z: number): FilmPath.Vec
	return { x = x, y = y, z = z }
end

local function figure(kit: Kit, path: { Point }, over: { [string]: any }?): Figure
	local out: any = { kit = kit, path = path, speed = 0, start = 0, wait = 0, casts = {}, emotes = {} }
	local extra: { [string]: any } = over or {}
	for key, value in extra do
		out[key] = value
	end
	return out
end

local function with(kit: Kit, over: { [string]: any }): Kit
	local out: any = table.clone(kit)
	for key, value in over do
		out[key] = value
	end
	return out
end

-- Without the weapon's own fire, which outshone the auras (`kit` is a copy).
local function plain(kit: Kit): Kit
	kit.fx = nil
	return kit
end

-- The four heroes before a boss, close enough together for one upright picture (trial 2026-12-30: far apart they were
-- specks): the warrior in its face, the mage and the hunter at his shoulders, the cleric behind.
local function party(): { Figure }
	return {
		figure(HEROES.Warrior, {}, {
			hero = true,
			polar = { 4, 6 },
			casts = {
				{ at = 0.6, skill = "brutalStrike", boss = true },
				{ at = 2.6, skill = "cleave", boss = true },
				{ at = 4.9, skill = "titansWrath", boss = true },
				{ at = 7.4, skill = "bladeWhirl", boss = true },
				{ at = 9.6, skill = "titansWrath", boss = true },
			},
		}),
		figure(HEROES.Mage, {}, {
			hero = true,
			polar = { 9, 11 },
			casts = {
				{ at = 0.9, skill = "fireball", boss = true },
				{ at = 3.1, skill = "meteor", boss = true },
				{ at = 6.0, skill = "fireball", boss = true },
				{ at = 8.4, skill = "meteor", boss = true },
			},
		}),
		figure(HEROES.Hunter, {}, {
			hero = true,
			polar = { -9, 12 },
			casts = {
				{ at = 0.3, skill = "volley", boss = true },
				{ at = 2.2, skill = "stormArrow", boss = true },
				{ at = 5.4, skill = "arrowRain", boss = true },
				{ at = 8.0, skill = "stormArrow", boss = true },
			},
		}),
		figure(HEROES.Cleric, {}, {
			hero = true,
			polar = { -3, 15.5 },
			casts = {
				{ at = 1.6, skill = "heal", ally = 1 } :: Cast,
				{ at = 4.2, skill = "hammerOfHeaven", boss = true },
				{ at = 7.0, skill = "renew", ally = 1 },
				{ at = 9.2, skill = "hammerOfHeaven", boss = true },
			},
		}),
	}
end

-- (The angles and distances keep all four inside a 9:16 picture for bosses 4-8 studs wide, none hidden by another.)
-- Behind the heroes, the boss over them; and their faces as they cheer over it. (Trial 2 of 2026-12-30: faces during the
-- fight never worked, the boss walked into the lens and its blows lay over them.)
local function partyTakes(lookUp: number, back: number): { Take }
	return {
		{
			seconds = 9,
			ease = "linear",
			fov = { 70, 66 },
			camera = {
				focus = "party",
				orbit = {
					angle = { -6, 6 },
					radius = { back, back - 1 },
					height = { 3, 5 },
					lookUp = lookUp,
					lookAhead = 10,
				},
			},
		},
		{
			seconds = 6,
			win = true,
			ease = "linear",
			fov = { 64 },
			camera = {
				focus = "party",
				orbit = {
					angle = { 190, 176 },
					radius = { 16, 13.5 },
					height = { 0.8, 1.8 },
					lookUp = 0.8,
					lookAhead = 0,
				},
			},
		},
	}
end

local OUT_OF_SIGHT = 60 -- studs behind the hero of a class scene the owner's character waits

-- One hero and one pack in front of it: the class scenes. `z` studs from the hero to the pack along `dir` (unit).
local function duel(
	n: number,
	id: string,
	class: string,
	map: string,
	hour: number,
	at: Point,
	dir: Point,
	reach: number,
	pack: { monster: string, level: number, count: number },
	casts: { { any } },
	takes: { Take },
	charge: number,
	exposure: number?
): Scene
	local spot = { at[1] + dir[1] * reach, at[2] + dir[2] * reach }
	local list: { Cast } = {}
	for i, c in casts do
		table.insert(list, { at = c[1], skill = c[2], pack = 1, kill = if i == #casts then true else nil })
	end
	-- monsters run up to the owner's (hidden) character: it waits far behind, so the pack stays under the blows instead of
	-- standing before the hero (2026-12-25; since the trial of 2026-12-30 the fighter's too)
	local back = OUT_OF_SIGHT
	return {
		key = if map == "duskwood" then true else nil,
		clear = if n == 6 then { { 257.8, -104.2 } } else nil, -- a road post between the camera and the wolves
		n = n,
		id = id,
		map = map,
		stand = { at[1] - dir[1] * back, at[2] - dir[2] * back },
		face = spot,
		hour = hour,
		charge = charge,
		exposure = exposure,
		heroes = { figure(HEROES[class], { at }, { hero = true, face = spot, casts = list }) },
		packs = {
			{ at = spot, monster = pack.monster, level = pack.level, count = pack.count, spread = 6 },
		},
		takes = takes,
	}
end

-- The merchant road of the Meadows (owner 2026-12-25: the riders on a road, not through the grass): its long straight,
-- 14 studs of bare earth, clear of trees and rocks 32 studs to both sides.
-- (2026-12-30: from past the timber gate at x -736, whose posts stood in the cameras' way)
local RIDE: { Point } = { { -712, 0 }, { -640, 0 }, { -520, 6 }, { -420, 16 }, { -300, 34 } }
local RIDE_SPEED = 42

-- One rider after another on the same strip: cut on the beat it is one rider whose mount changes.
local function rides(): { Figure }
	local out = {}
	local each = 1.5
	for i, mount in
		{
			{ "mount_azgor" },
			{ "mount_horse", "mountskin_herald" },
			{ "mount_grimrok", "mountskin_warg_frost" },
			{ "mount_royal", "mountskin_griffin_gold" },
			{ "mount_morvane" },
			{ "mount_vaelgrath", "mountskin_drake_storm" },
		} :: { { string } }
	do
		table.insert(
			out,
			figure(plain(with(HEROES.Warrior, { mount = mount[1], skin = mount[2] })), RIDE, {
				hero = true,
				speed = 30,
				window = { (i - 1) * each, if i == 6 then 99 else i * each },
			})
		)
	end
	return out
end

local FIT: Point = { 178, 108 }
-- A hero of `class` in another outfit, with one weapon and nothing in the other hand.
local function dressed(class: string, outfit: string, weapon: string, face: number): Kit
	local kit = with(HEROES[class], { outfit = outfit, weapon = weapon, face = face })
	kit.offhand = nil
	if class ~= "Warrior" then
		kit.fx = nil -- the outfit is the picture, not the weapon's light
	end
	return kit
end

-- One pose, another outfit every beat pair (160 BPM: 0.75 s).
local function outfits(): { Figure }
	local out = {}
	local each = 0.75
	-- class, outfit, weapon, face
	local list: { { any } } = {
		{ "Warrior", "outfit_warrior_frostpeak", "sword2h", 1 },
		{ "Mage", "outfit_b_wiedzma_ksiezyca", "wand", 2 }, -- a staff's head hid the face
		{ "Cleric", "outfit_cleric_dawnguard", "scepter", 4 },
		{ "Hunter", "outfit_b_lowczyni_jelenia", "longbow", 3 },
		{ "Warrior", "outfit_b_zelazna_pani", "axe2h", 5 },
		{ "Mage", "outfit_mage_frostpeak", "wand", 6 },
		{ "Hunter", "outfit_hunter_frostpeak", "longbow", 3 },
		{ "Mage", "outfit_mage_ashen", "wand", 2 },
	}
	for i, row in list do
		table.insert(
			out,
			figure(dressed(row[1], row[2], row[3], row[4]), { FIT }, {
				hero = true,
				face = { FIT[1], FIT[2] + 20 },
				window = { (i - 1) * each, if i == #list then 99 else i * each },
			})
		)
	end
	return out
end

-- The Market of the capital: the ways to the roundabout, the lanes past it and the corners where people stand and talk.
local MARKET_LANES: { Lane } = {
	{ a = { 112, 56 }, b = { 162, 56 }, width = 10 },
	{ a = { 230, 56 }, b = { 270, 56 }, width = 10 },
	{ a = { 196, -20 }, b = { 196, 28 }, width = 8 },
	{ a = { 196, 84 }, b = { 196, 124 }, width = 8 },
	{ a = { 160, 94 }, b = { 160, 126 }, width = 5 },
	{ a = { 124, 105 }, b = { 206, 105 }, width = 6 },
	{ a = { 132, -2 }, b = { 132, 74 }, width = 3 },
	{ a = { 222, 82 }, b = { 247, 107 }, width = 5 },
}
local MARKET_SPOTS: { Point } = {
	{ 138, 67 },
	{ 219, 68 },
	{ 188, 99 },
	{ 170, 84 },
	{ 215, 13 },
	{ 266, 80 },
	{ 240, 100 },
	{ 168, 116 },
	{ 169, 30 },
}

-- Scene 3 (the recording of 2027-01-01: the people of the whole Market were too few for any one picture): everyone where
-- its cameras look, on the east way to the fountain and on the south side.
local CROWD_LANES: { Lane } = {
	MARKET_LANES[2],
	MARKET_LANES[4],
	{ a = { 228, 50 }, b = { 262, 50 }, width = 5 },
	MARKET_LANES[6],
	{ a = { 228, 63 }, b = { 262, 63 }, width = 5 },
	MARKET_LANES[8],
	MARKET_LANES[2],
	MARKET_LANES[4],
	MARKET_LANES[1],
}
local CROWD_SPOTS: { Point } = {
	{ 219, 68 },
	{ 188, 99 },
	{ 236, 64 },
	{ 170, 84 },
	{ 240, 46 },
	{ 206, 92 },
	{ 240, 100 },
	{ 168, 116 },
}

-- The market's lanes and corners without its east side, where the friends of scene 16 dance.
local DANCE: Point = { 178, 94 } -- open paving; at z 110-130 carts and a house corner stood before the lens
local DANCE_LANES: { Lane } = { MARKET_LANES[1], MARKET_LANES[2], MARKET_LANES[3], MARKET_LANES[7] }
local DANCE_SPOTS: { Point } = { MARKET_SPOTS[1], MARKET_SPOTS[2], MARKET_SPOTS[4], MARKET_SPOTS[6] }

-- Six friends in two rows, one dance after another, all in step.
local function dancers(): { Figure }
	local kits: { Kit } = {
		dressed("Mage", "outfit_b_wiedzma_ksiezyca", "wand", 2),
		dressed("Warrior", "outfit_b_zelazny_lord", "sword2h", 1),
		dressed("Hunter", "outfit_hunter_frostpeak", "longbow", 3),
		dressed("Cleric", "outfit_cleric_dawnguard", "scepter", 4),
		dressed("Warrior", "outfit_b_zelazna_pani", "sword1h", 5),
		dressed("Mage", "outfit_mage_ashen", "wand", 6),
	}
	local places: { Point } = { { 0, 4.5 }, { -3, 1.2 }, { 3, 1.2 }, { -4.7, -3 }, { 4.7, -3 }, { 0, -3 } }
	local out = {}
	for i, kit in kits do
		kit.fx = nil -- a burning sword swung over the other faces
		local at = { DANCE[1] + places[i][1], DANCE[2] + places[i][2] }
		table.insert(
			out,
			figure(kit, { at }, {
				hero = true,
				face = { at[1], at[2] + 20 },
				emotes = { { at = 0.1, id = "dance" }, { at = 5, id = "dance2" }, { at = 10, id = "dance3" } },
			})
		)
	end
	return out
end

-- One dark warrior at night, another aura every other bar.
local AURAS = {
	"aura_arena_storm",
	"aura_ember",
	"aura_ancestorfrost",
	"aura_shadow",
	"aura_gold",
	"aura_arena_moon",
	"aura_frost",
	"aura_vip_hearth",
}
local AURA_EACH = 2.25 -- six beats at 160 BPM
local function auras(): { Figure }
	local out = {}
	for i, id in AURAS do
		table.insert(
			out,
			figure(plain(with(HEROES.Warrior, { aura = id })), { FIT }, {
				hero = true,
				face = { FIT[1], FIT[2] + 20 },
				window = { (i - 1) * AURA_EACH, if i == #AURAS then 99 else i * AURA_EACH },
			})
		)
	end
	return out
end

-- 18-20: the four heroes at each of the other three region bosses: its face (`lookUp`: how high it carries its head), the party before it, their faces.
local function lairs(n: number, boss: string, lookUp: number, winLight: number?): Scene
	local takes = partyTakes(5, 15)
	local face: Take = {
		seconds = 5,
		calm = true,
		fov = { 70, 60 },
		camera = {
			focus = "boss",
			orbit = { angle = { 166, 184 }, radius = { 12.5, 9.5 }, height = { 1.5, 3 }, lookUp = lookUp },
		},
	}
	table.insert(takes, 1, face)
	takes[#takes].exposure = winLight

	return { n = n, id = boss, boss = boss, heroes = party(), takes = takes }
end

local list: { Scene } = {
	-- 1: four heroes against the dragon.
	{
		n = 1,
		id = "dragon",
		boss = "vaelgrath",
		heroes = party(),
		takes = {
			-- its face fills the picture
			{
				seconds = 5,
				calm = true,
				fov = { 72, 58 },
				camera = {
					focus = "boss",
					orbit = { angle = { 168, 186 }, radius = { 13, 10 }, height = { 1.2, 2.5 }, lookUp = 3.6 },
				},
			},
			partyTakes(5, 15)[1],
			partyTakes(5, 15)[2],
		},
	},
	-- 2: a raid on the giant of the peaks.
	{
		n = 2,
		id = "giant",
		boss = "hrimvald",
		hour = 16.5,
		heroes = party(),
		crowd = { plan = "ring", count = 11, seed = 21, pets = 0.2 },
		takes = {
			-- the giant over the raid, from the ground behind the heroes
			{
				seconds = 6,
				fov = { 78, 72 },
				camera = {
					focus = "party",
					orbit = {
						angle = { 24, 14 },
						radius = { 29, 25 }, -- its head stays in the picture when it straightens up
						height = { 0.8, 2 },
						lookUp = 14,
						lookAhead = 14,
					},
				},
			},
			{
				seconds = 10,
				ease = "linear",
				fov = { 68 },
				camera = {
					focus = "boss",
					orbit = { angle = { 150, 215 }, radius = { 17, 15 }, height = { 4, 6 }, lookUp = 0.5 },
				},
			},
			partyTakes(8, 15)[2],
		},
	},
	-- 3: the Market at golden hour, full of players.
	{
		n = 3,
		id = "market",
		map = "city",
		stand = { 116, 62 }, -- nearer the middle of the city: all of it is streamed in for the last take
		face = { 200, 60 },
		hour = 16.6, -- at 17.6 the recording was grey (2027-01-01)
		heroes = {
			figure(
				with(HEROES.Cleric, { mount = "mount_royal", skin = "mountskin_griffin_gold" }),
				{ -- round the fountain
					{ 262, 58 },
					{ 224, 50 },
					{ 216, 36 },
					{ 196, 28 },
					{ 176, 36 },
					{ 167, 52 },
					{ 116, 56 },
				},
				{
					hero = true,
					speed = 15,
				}
			),
		},
		crowd = {
			plan = "stroll",
			count = 40,
			seed = 136,
			lanes = CROWD_LANES,
			spots = CROWD_SPOTS,
			idle = 0.45,
			mounts = 0.15,
			pets = 0.35,
		},
		takes = {
			-- through the crowd at eye height toward the fountain
			{
				seconds = 8,
				fov = { 70 },
				camera = {
					pos = { v(268, 6, 58), v(263, 5.6, 57.5), v(256, 6.2, 56.5) }, -- it stays behind the people
					look = { v(196, 6, 56), v(196, 7, 56), v(196, 9, 56) },
				},
			},
			-- before the rider, on the way the ride goes itself (beside it the plane trees passed the lens)
			{
				seconds = 4.4, -- then someone walked into the lens
				from = 1.8, -- and before it a mount's plumes filled it
				fov = { 66 },
				camera = {
					follow = { side = { 4, 2 }, up = { 1.5, 2 }, ahead = { 17, 11 }, lookUp = 1, lookAhead = 0 },
				},
			},
			-- up and away over the whole square
			{
				seconds = 9,
				from = 2,
				haze = 0.7,
				exposure = 0.15,
				fov = { 64, 72 },
				camera = {
					pos = { v(198, 11, 90), v(203, 25, 116), v(212, 46, 150) },
					look = { v(196, 8, 56), v(196, 8, 54), v(194, 6, 50) },
				},
			},
			-- and on up, the whole city below (owner 2026-12-25)
			{
				seconds = 11,
				from = 8,
				haze = 0.5,
				exposure = 0.35,
				fov = { 68, 74 },
				camera = {
					pos = { v(212, 46, 150), v(200, 95, 230), v(165, 150, 310), v(125, 185, 360) },
					look = { v(194, 6, 50), v(175, 6, 20), v(130, 4, 0), v(85, 0, -15) },
				},
			},
		},
	},
	-- 4: a charge of riders over the Meadows.
	{
		n = 4,
		id = "riders",
		map = "meadows",
		stand = { -540, -45 },
		face = { -540, 0 },
		hour = 16.6,
		heroes = {
			figure(
				plain(with(HEROES.Warrior, { mount = "mount_azgor" })), -- its burning sword hid the lion's face
				RIDE,
				{ hero = true, speed = RIDE_SPEED, start = 26 }
			),
		},
		crowd = { plan = "column", count = 8, seed = 44, path = RIDE, speed = RIDE_SPEED, side = 3.2 },
		takes = {
			-- the lion runs into the camera
			{
				seconds = 4.5,
				ease = "linear",
				fov = { 76 },
				camera = {
					follow = { side = { 4, 2 }, up = { 3, 3.5 }, ahead = { 21, 11 }, lookUp = -0.5, lookAhead = -3 },
				},
			},
			{
				seconds = 4, -- after it a tree stands before the lens
				ease = "linear",
				fov = { 68 },
				camera = {
					follow = { side = { 19, 16 }, up = { 6, 7 }, ahead = { 4, -12 }, lookUp = -0.5, lookAhead = -8 },
				},
			},
			{
				seconds = 5,
				ease = "linear",
				fov = { 66 },
				camera = {
					follow = { side = { -8, 4 }, up = { 17, 9 }, ahead = { -40, -34 }, lookUp = 1, lookAhead = 6 },
				},
			},
		},
	},
	-- 5-8: one class, one pack, its biggest blow last. 2026-12-30: each before one of the world's great places (the first
	-- take from behind the hero, the place over the pack; the second its face), out in the open past the place's own groups.
	duel(
		5,
		"warrior",
		"Warrior",
		"ashen", -- the Scorpion Nests
		17.4,
		{ 404, 366 },
		{ 0, 1 },
		11,
		{ monster = "desertScorpion", level = 63, count = 6 },
		{ { 0.9, "cleave" }, { 2.5, "bladeWhirl" }, { 4.4, "titansWrath" } },
		{
			{
				seconds = 6.5,
				ease = "linear",
				fov = { 70, 66 },
				camera = {
					orbit = {
						angle = { -20, 14 },
						radius = { 14, 12 },
						height = { 5, 6 },
						lookUp = 3,
						lookAhead = 9,
					},
				},
			},
			{
				seconds = 4.6,
				still = true,
				ease = "linear",
				fov = { 60 },
				camera = {
					orbit = {
						angle = { 122, 102 },
						radius = { 12, 10.5 },
						height = { 1.5, 2.5 },
						lookUp = 1,
						lookAhead = 0.5,
					},
				},
			},
		},
		0.3
	),
	duel(
		6,
		"mage",
		"Mage",
		"frostpeak", -- the gate of the Giants' Hold
		16.4,
		{ 262, -112 },
		{ 0, 1 },
		20,
		{ monster = "iceWolf", level = 90, count = 7 },
		{ { 0.6, "fireball" }, { 2.2, "meteor" }, { 4.7, "meteor" } },
		{
			{
				seconds = 7.5,
				ease = "linear",
				fov = { 70, 66 },
				camera = {
					orbit = {
						angle = { 16, -12 },
						radius = { 14, 12 },
						height = { 3, 3.5 },
						lookUp = 6,
						lookAhead = 14,
					},
				},
			},
			{
				seconds = 3.8,
				still = true,
				ease = "linear",
				fov = { 60 },
				camera = {
					orbit = {
						angle = { -138, -122 },
						radius = { 11, 9.5 },
						height = { 1.5, 2.5 },
						lookUp = 1,
						lookAhead = 0.5,
					},
				},
			},
		},
		2.6,
		-0.3
	),
	duel(
		7,
		"hunter",
		"Hunter",
		"meadows", -- the Old Oakwood
		17,
		{ -98, -471 },
		{ -0.77, -0.64 },
		18,
		{ monster = "boar", level = 20, count = 7 },
		{ { 0.4, "volley" }, { 2.0, "arrowRain" }, { 4.4, "stormArrow" } },
		{
			{
				seconds = 6.5,
				ease = "linear",
				fov = { 70, 66 },
				camera = {
					orbit = {
						angle = { 18, 0 },
						radius = { 14, 12 },
						height = { 3.5, 4 },
						lookUp = 4,
						lookAhead = 12,
					},
				},
			},
			{
				seconds = 5,
				still = true,
				ease = "linear",
				fov = { 60 },
				camera = {
					orbit = {
						angle = { 138, 122 },
						radius = { 11, 9.5 },
						height = { 1.5, 2.5 },
						lookUp = 1,
						lookAhead = 0.5,
					},
				},
			},
		},
		2.4
	),
	duel(
		8,
		"cleric",
		"Cleric",
		"duskwood", -- the witch's house in the dead willow
		14,
		{ -83, 42 },
		{ 0, 1 },
		11,
		{ monster = "wolf", level = 50, count = 6 },
		{ { 0.9, "holyStrike" }, { 2.4, "judgement" }, { 4.3, "hammerOfHeaven" } },
		{
			{
				seconds = 6.5,
				ease = "linear",
				fov = { 70, 66 },
				camera = {
					orbit = {
						angle = { 18, -14 },
						radius = { 14, 12 },
						height = { 5, 5.5 },
						lookUp = 4,
						lookAhead = 9,
					},
				},
			},
			{
				seconds = 3.4,
				still = true,
				exposure = 0.35, -- near by his own light is enough: at the scene's his face burnt out
				ease = "linear",
				fov = { 60 },
				camera = {
					orbit = {
						angle = { 134, 124 }, -- from the side its winged shoulders hid its face
						radius = { 10, 9 },
						height = { 1.5, 2.5 },
						lookUp = 1,
						lookAhead = 0.5,
					},
				},
			},
		},
		0.5,
		1.15
	),
	-- 9: several parties hunting side by side before the Crystal Heart.
	{
		n = 9,
		id = "hunt",
		map = "frostpeak",
		stand = { 306, 468 },
		face = { 306, 508 },
		hour = 17.2,
		charge = 0.2,
		exposure = -0.5,
		heroes = {
			figure(HEROES.Warrior, { { 306, 486 } }, {
				hero = true,
				face = { 306, 494 },
				casts = {
					{ at = 0.6, skill = "cleave", pack = 1 },
					{ at = 2.6, skill = "bladeWhirl", pack = 1 },
					{ at = 5.0, skill = "titansWrath", pack = 1, kill = true },
				},
			}),
		},
		crowd = { plan = "hunt", count = 9, seed = 92, packs = { 1, 2, 3 }, pets = 0.3 },
		packs = {
			{ at = { 306, 492 }, monster = "iceWolf", level = 78, count = 5, spread = 5 },
			{ at = { 282, 508 }, monster = "iceWolf", level = 78, count = 4, spread = 5 },
			{ at = { 330, 508 }, monster = "iceWolf", level = 78, count = 4, spread = 5 },
		},
		takes = {
			{
				seconds = 8,
				ease = "linear",
				fov = { 72 },
				camera = {
					orbit = {
						angle = { -20, 20 },
						radius = { 18, 16 },
						height = { 6, 5 },
						lookUp = 4.5,
						lookAhead = 12,
					},
				},
			},
			{
				seconds = 7,
				from = 1,
				fov = { 64, 70 },
				camera = {
					-- over the wolves' backs
					orbit = {
						angle = { 180, 165 },
						radius = { 15, 24 },
						height = { 11, 15 },
						lookUp = 1,
						lookAhead = 3,
					},
				},
			},
		},
	},
	-- 10: a mythic drop at dusk before the Salamander Springs.
	{
		n = 10,
		id = "mythic",
		map = "ashen",
		stand = { -646, 30 },
		face = { -640, 58 },
		hour = 18.9,
		heroes = {
			figure(HEROES.Hunter, { { -646, 34 }, { -642, 55 } }, {
				hero = true,
				speed = 9,
				wait = 0.8,
				emotes = { { at = 4.4, id = "cheer" } },
			}),
		},
		loot = { { -645.5, 58.5 } },
		takes = {
			-- from beside the drop at the hero walking up to it: its pillar of light stands next to the hero, not before it
			{
				seconds = 7,
				fov = { 70, 60 },
				camera = {
					pos = { v(-631.8, 2.4, 71.5), v(-635.6, 2.4, 67.2) }, -- near: from 26 studs both were specks (recording 2027-01-01)
					look = { v(-644, 4.2, 56), v(-643.2, 3.2, 56.3) },
				},
			},
			-- from behind, the springs' fires past the light
			{
				seconds = 7,
				fov = { 68 },
				camera = {
					orbit = {
						angle = { 34, 14 },
						radius = { 14, 15 },
						height = { 1.5, 2.5 },
						lookUp = 4.5,
						lookAhead = 5,
					},
				},
			},
		},
	},
	-- 11: one rider, six mounts.
	{
		n = 11,
		id = "mounts",
		map = "meadows",
		stand = { -540, -45 },
		face = { -540, 0 },
		hour = 16.6,
		heroes = rides(),
		takes = {
			{
				seconds = 8.4,
				ease = "linear",
				fov = { 70 },
				camera = {
					follow = { side = { 3, 3 }, up = { 3, 3 }, ahead = { 15, 15 }, lookUp = -0.3, lookAhead = 0 },
				},
			},
			{
				seconds = 8.4,
				ease = "linear",
				fov = { 66 },
				camera = {
					follow = { side = { -14, -14 }, up = { 4.5, 4.5 }, ahead = { 1, 1 }, lookUp = -0.5, lookAhead = 0 },
				},
			},
		},
	},
	-- 12: one pose, eight outfits.
	{
		n = 12,
		id = "outfits",
		map = "city",
		stand = { 246, 104 },
		face = { 200, 60 },
		hour = 16.8,
		heroes = outfits(),
		takes = {
			{
				seconds = 5.6,
				ease = "linear",
				fov = { 50 },
				camera = { orbit = { angle = { 180, 180 }, radius = { 10, 10 }, height = { 0.6, 0.6 }, lookUp = 0.2 } },
			},
			{
				seconds = 5.6,
				ease = "linear",
				fov = { 50 },
				camera = {
					orbit = { angle = { 180, 180 }, radius = { 5.5, 5.5 }, height = { 1.6, 1.6 }, lookUp = 1.3 },
				},
			},
		},
	},
	-- 13-15: the owner plays, the interface stays, other players around.
	{
		n = 13,
		id = "play-hunt",
		hud = true,
		zoom = 17,
		seconds = 120,
		map = "meadows",
		stand = { -520, -168 },
		face = { -520, -200 },
		hour = 15.5,
		heroes = {},
		crowd = { plan = "hunt", count = 5, seed = 131, packs = { 2, 3 }, pets = 0.4 },
		packs = {
			{ at = { -520, -200 }, monster = "boar", level = 5, count = 5, spread = 8, respawn = true },
			{ at = { -566, -206 }, monster = "boar", level = 5, count = 4, spread = 5, respawn = true },
			{ at = { -476, -212 }, monster = "boar", level = 5, count = 4, spread = 5, respawn = true },
		},
		takes = {},
	},
	{
		n = 14,
		id = "play-boss",
		hud = true,
		zoom = 30,
		seconds = 120,
		boss = "grimrok", -- the first region boss: a young character's blows show on its bar
		heroes = {},
		crowd = { plan = "ring", count = 3, seed = 141, pets = 0 },
		takes = {},
	},
	{
		n = 15,
		id = "play-market",
		hud = true,
		zoom = 17,
		seconds = 120,
		map = "city",
		stand = { 252, 58 },
		face = { 180, 52 },
		hour = 16.8,
		heroes = {},
		crowd = {
			plan = "stroll",
			count = 14,
			seed = 151,
			lanes = MARKET_LANES,
			spots = MARKET_SPOTS,
			idle = 0.4,
			mounts = 0.2,
			pets = 0.35,
		},
		takes = {},
	},
	-- 16: the whole party dances in the Market.
	{
		n = 16,
		id = "dance",
		map = "city",
		stand = { 246, 104 },
		face = { 200, 60 },
		hour = 17.6,
		heroes = dancers(),
		crowd = {
			plan = "stroll",
			count = 14,
			seed = 160,
			lanes = DANCE_LANES,
			spots = DANCE_SPOTS,
			idle = 0.5,
			mounts = 0.15,
			pets = 0.35,
		},
		takes = {
			{
				seconds = 14,
				ease = "linear",
				fov = { 62, 58 },
				camera = {
					pos = { v(178, 4.5, 121), v(178, 4, 118.5) },
					look = { v(178, 3.4, 94), v(178, 3.2, 94) },
				},
			},
			{
				seconds = 14,
				ease = "linear",
				fov = { 68 },
				camera = {
					pos = { v(173, 1.8, 114), v(178, 2.2, 115), v(183, 1.8, 114) },
					look = { v(177.5, 3.8, 95), v(178, 3.8, 95), v(178.5, 3.8, 95) },
				},
			},
		},
	},
	-- 17: one warrior, eight auras.
	{
		n = 17,
		id = "auras",
		map = "city",
		stand = { 246, 104 },
		face = { 200, 60 },
		hour = 21,
		heroes = auras(),
		takes = {
			{
				seconds = AURA_EACH * #AURAS - 0.5,
				ease = "linear",
				fov = { 54 },
				camera = { orbit = { angle = { 180, 180 }, radius = { 11, 11 }, height = { 0.6, 0.6 }, lookUp = 0.8 } },
			},
			{
				seconds = AURA_EACH * #AURAS - 0.5,
				ease = "linear",
				fov = { 60 },
				camera = {
					orbit = { angle = { 205, 155 }, radius = { 9, 9 }, height = { -1.4, -1.4 }, lookUp = 1.4 },
				},
			},
		},
	},
	lairs(18, "grimrok", 4),
	lairs(19, "morvane", 4.3),
	lairs(20, "azgor", 3, 0.5),
}

FilmScenes.list = list

-- Every scene with a crowd also plays without it, as "<id>_solo" (/film 3 solo): the video of the game's Roblox page may
-- not show players who are not there.
FilmScenes.SOLO = "solo"
local alone: { Scene } = {}
for _, scene in list do
	if scene.crowd then
		local copy = table.clone(scene)
		copy.id = `{scene.id}_{FilmScenes.SOLO}`
		copy.crowd = nil
		table.insert(alone, copy)
	end
end

-- The scene without its crowd (the same scene when it has none).
function FilmScenes.solo(scene: Scene): Scene
	return FilmScenes.get(`{scene.id}_{FilmScenes.SOLO}`) or scene
end

-- The scene of a number ("3") or of an id ("market", "market_solo"), nil when there is none.
function FilmScenes.get(key: string | number): Scene?
	local n = tonumber(key)
	for _, scene in alone do
		if scene.id == key then
			return scene
		end
	end
	for _, scene in list do
		if scene.n == n or scene.id == key then
			return scene
		end
	end
	return nil
end

-- The scene after `n`; after the last one the first.
function FilmScenes.next(n: number): Scene
	for i, scene in list do
		if scene.n == n then
			return list[i % #list + 1]
		end
	end
	return list[1]
end

-- The films come out in Polish and in English (owner 2026-12-25): a scene with the interface in the picture is played
-- once in each language, a camera scene has no text and is recorded once.
FilmScenes.LANGS = { "pl", "en" }

-- What /film next plays after scene `n` in `lang`: the same hud scene in its next language, else the next scene. The
-- second value is the language of a hud scene (nil: a camera scene).
function FilmScenes.after(n: number, lang: string?): (Scene, string?)
	local now = FilmScenes.get(n)
	if now and now.hud and lang then
		local following = FilmScenes.LANGS[(table.find(FilmScenes.LANGS, lang) or #FilmScenes.LANGS) + 1]
		if following then
			return now, following
		end
	end
	local scene = FilmScenes.next(n)
	return scene, if scene.hud then FilmScenes.LANGS[1] else nil
end

-- /film all: the first scene from number `n` on that plays by itself (the owner plays the hud scenes), nil after the last.
FilmScenes.ALL = "all"
function FilmScenes.selfFrom(n: number): Scene?
	for _, scene in list do
		if scene.n >= n and not scene.hud then
			return scene
		end
	end
	return nil
end

-- Seconds of the action a scene needs: its longest take (a hud scene: its own length).
function FilmScenes.length(scene: Scene): number
	local longest = scene.seconds or 0
	for _, take in scene.takes do
		longest = math.max(longest, (take.from or 0) + FilmScenes.PREROLL + take.seconds + FilmScenes.HOLD)
	end
	return longest
end

return FilmScenes
