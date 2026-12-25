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
	focus: ("hero" | "boss")?, -- what an orbit / follow is about (default hero = the first figure)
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

FilmScenes.SLATE = 1.6 -- seconds of the black card (scene and take) before a take
-- The takes are framed for an upright picture (TikTok). A wide window (the video of the game's Roblox page, 16:9) shows the
-- same height and three times the width, so a figure gets lost in it: the lens closes to this share of the height. A boss
-- keeps the whole height.
FilmScenes.WIDE_LENS = 0.82
FilmScenes.PREROLL = 0.6 -- seconds of the action's camera standing still before it moves
FilmScenes.HOLD = 0.5
FilmScenes.SETTLE = 1.2 -- seconds after everything stands before the first picture
FilmScenes.LOAD = 25 -- seconds at most to load the figures' pictures and meshes
FilmScenes.BOSS_WAIT = 25 -- seconds at most until the boss stands
FilmScenes.BOSS_SETTLE = 5 -- seconds after it rose (its own arrival scene) before the first take
FilmScenes.HUD_COUNT = 3 -- seconds of black before a hud scene opens
FilmScenes.MAX_CROWD = 34 -- figures besides the heroes (smooth picture)
FilmScenes.CAST_GAP = { 1.7, 3.1 } :: Pair -- seconds between two casts of a crowd figure
FilmScenes.TURN = 3 -- studs of path a walker's turn is spread over
FilmScenes.PAUSE = 1.4 -- seconds a stroller stands at the end of its lane
FilmScenes.HIT_LAG = 0.12 -- seconds after the motion's blow the number shows
FilmScenes.DAMAGE = { 2400, 8600 } :: Pair -- the numbers shown over struck monsters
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
		outfit = "outfit_b_popielny_arcymag",
		weapon = "staff",
		offhand = "orb",
		fx = "weapon_flame",
		face = 2,
	},
	Hunter = {
		class = "Hunter",
		name = "Ryn",
		outfit = "outfit_b_lowca_nocy",
		weapon = "longbow",
		offhand = "quiver",
		fx = "weapon_frost",
		face = 3,
	},
	Cleric = {
		class = "Cleric",
		name = "Elden",
		outfit = "outfit_b_kaplan_switu",
		weapon = "scepter",
		offhand = "relic",
		fx = "weapon_holy",
		face = 4,
	},
} :: { [string]: Kit }

-- The faces of the films, picked by hand (a rolled one can come out plain or odd): 1–4 the heroes, the rest dealt to
-- the crowd, none twice in a scene. face, skin, hair, hair colour, brows, beard, eyes, build (Data/ClassLooks).
local LOOKS: { { string } } = {
	{ "stern", "4", "warrior", "auburn", "3", "short", "green", "strong" }, -- Kael
	{ "sharp", "1", "mane", "copper", "2", "none", "blue", "slim" }, -- Lyra
	{ "calm", "7", "braid", "black", "4", "goatee", "hazel", "medium" }, -- Ryn
	{ "weary", "3", "slicked", "white", "5", "full", "grey", "medium" }, -- Elden
	{ "young", "2", "fringe", "blond", "1", "none", "blue", "medium" },
	{ "scarred", "5", "slicked", "dark", "3", "stubble", "brown", "strong" },
	{ "calm", "1", "long", "paleblond", "2", "none", "green", "slim" },
	{ "bearded", "4", "short", "chestnut", "5", "bushy", "brown", "strong" },
	{ "sharp", "9", "curls", "black", "4", "none", "brown", "medium" },
	{ "freckled", "1", "twinbraids", "red", "1", "none", "green", "slim" },
	{ "stern", "11", "ponytail", "dark", "6", "vandyke", "hazel", "medium" },
	{ "weary", "2", "mane", "grey", "3", "long", "blue", "medium" },
	{ "young", "6", "bun", "brown", "2", "none", "hazel", "slim" },
	{ "calm", "8", "curls", "dark", "3", "chinstrap", "brown", "strong" },
	{ "sharp", "3", "straight", "black", "6", "none", "grey", "slim" },
	{ "stern", "2", "braid", "blond", "5", "full", "blue", "strong" },
	{ "young", "10", "sidetail", "black", "2", "none", "brown", "slim" },
	{ "scarred", "3", "charmer", "auburn", "4", "short", "green", "medium" },
	{ "calm", "5", "bob", "chestnut", "1", "none", "hazel", "slim" },
	{ "stern", "4", "warrior", "darkblond", "3", "moustache", "grey", "strong" },
	{ "freckled", "3", "charmer", "copper", "2", "stubble", "blue", "medium" },
	{ "sharp", "12", "ponytail", "black", "5", "goatee", "brown", "strong" },
	{ "weary", "11", "short", "grey", "6", "short", "brown", "medium" },
	{ "young", "1", "straight", "red", "4", "none", "green", "slim" },
	{ "calm", "2", "bun", "auburn", "5", "full", "hazel", "medium" },
	{ "stern", "8", "warrior", "black", "3", "short", "amber", "strong" },
	{ "sharp", "4", "bob", "blond", "1", "none", "blue", "slim" },
	{ "bearded", "2", "long", "grey", "6", "long", "grey", "medium" },
	{ "young", "7", "braid", "dark", "2", "none", "green", "slim" },
	{ "scarred", "1", "short", "darkblond", "4", "goatee", "ice", "strong" },
	{ "freckled", "4", "sidetail", "chestnut", "3", "none", "amber", "medium" },
	{ "calm", "11", "slicked", "black", "2", "moustache", "darkbrown", "medium" },
	{ "weary", "1", "curls", "white", "5", "bushy", "blue", "strong" },
	{ "sharp", "6", "long", "brown", "6", "none", "amber", "slim" },
	{ "young", "3", "fringe", "red", "3", "chinstrap", "green", "medium" },
	{ "stern", "9", "slicked", "black", "4", "full", "brown", "strong" },
	{ "calm", "3", "twinbraids", "paleblond", "1", "none", "ice", "slim" },
	{ "scarred", "7", "mane", "dark", "5", "vandyke", "hazel", "medium" },
}
FilmScenes.LOOKS = LOOKS
FilmScenes.HERO_LOOKS = 4

function FilmScenes.look(face: number?): ClassLooks.Look
	local row = LOOKS[face or 1] or LOOKS[1]
	local out: any = table.clone(ClassLooks.DEFAULT_LOOK)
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
-- out so that no outfit repeats before all of a class were worn).
FilmScenes.WARDROBE = {
	Warrior = {
		outfits = {
			"outfit_b_straznik_bramy",
			"outfit_b_rycerz_zmierzchu",
			"outfit_b_najemnik_polnocy",
			"outfit_b_zelazny_lord",
			"outfit_b_wedrowiec",
			"outfit_warrior_bannerlord",
			"outfit_lc_nightlord_black",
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
			"outfit_b_astrolog",
			"outfit_b_mag_szronu",
			"outfit_b_uczen_akademii",
			"outfit_b_popielny_arcymag",
			"outfit_b_szlachcic",
			"outfit_lc_wizard_star",
			"outfit_lc_rose_starry",
		},
		arms = { { "staff", "tome" }, { "runestaff" }, { "wand", "orb" }, { "staff", "orb" } },
	},
	Hunter = {
		outfits = {
			"outfit_b_straznik_lasu",
			"outfit_b_tropiciel",
			"outfit_b_wydmowy_biegacz",
			"outfit_b_lowca_nocy",
			"outfit_b_zimowe_swieto",
			"outfit_hunter_wolfpelt",
			"outfit_lc_wanderer_indigo",
		},
		arms = { { "bow", "quiver" }, { "crossbow", "quiver" }, { "longbow", "quiver" }, { "heavycrossbow", "quiver" } },
	},
	Cleric = {
		outfits = {
			"outfit_b_zakon_lampy",
			"outfit_b_wyrocznia",
			"outfit_b_pielgrzym",
			"outfit_b_kaplan_switu",
			"outfit_b_mieszczanin",
			"outfit_cleric_dawnguard",
			"outfit_cleric_inquisitor",
		},
		arms = { { "holystaff" }, { "mace1h", "shield" }, { "scepter", "relic" }, { "flail1h", "shield" } },
	},
} :: { [string]: { outfits: { string }, arms: { { string } } } }
FilmScenes.CLASSES = { "Warrior", "Mage", "Hunter", "Cleric" }
FilmScenes.NAMES = {
	"Torvin",
	"Mirabel",
	"Aske",
	"Juna",
	"Corwin",
	"Sable",
	"Edda",
	"Finnic",
	"Rowena",
	"Brannoc",
	"Ysolde",
	"Tamsin",
	"Garrick",
	"Nerys",
	"Oswin",
	"Vesna",
	"Halric",
	"Petra",
	"Alden",
	"Bryn",
	"Cassia",
	"Dorrik",
	"Elara",
	"Falk",
	"Greta",
	"Hale",
	"Isolde",
	"Joren",
	"Kestrel",
	"Linnea",
	"Marek",
	"Odette",
	"Perrin",
	"Runa",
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

-- The four heroes round a boss: the warrior in its face, the mage and the hunter off to the sides, the cleric behind.
local function party(): { Figure }
	return {
		figure(HEROES.Warrior, {}, {
			hero = true,
			polar = { 0, 3 },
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
			polar = { 52, 24 },
			casts = {
				{ at = 0.9, skill = "fireball", boss = true },
				{ at = 3.1, skill = "meteor", boss = true },
				{ at = 6.0, skill = "fireball", boss = true },
				{ at = 8.4, skill = "meteorStorm", boss = true },
			},
		}),
		figure(HEROES.Hunter, {}, {
			hero = true,
			polar = { -48, 22 },
			casts = {
				{ at = 0.3, skill = "volley", boss = true },
				{ at = 2.2, skill = "stormArrow", boss = true },
				{ at = 5.4, skill = "arrowRain", boss = true },
				{ at = 8.0, skill = "stormArrow", boss = true },
			},
		}),
		figure(HEROES.Cleric, {}, {
			hero = true,
			polar = { 16, 26 },
			casts = {
				{ at = 1.6, skill = "heal", ally = 1 } :: Cast,
				{ at = 4.2, skill = "hammerOfHeaven", boss = true },
				{ at = 7.0, skill = "renew", ally = 1 },
				{ at = 9.2, skill = "hammerOfHeaven", boss = true },
			},
		}),
	}
end

local CASTER = 15 -- studs to its pack: a hero that casts from afar
local OUT_OF_SIGHT = 60 -- studs behind such a hero the owner's character waits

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
	takes: { Take }
): Scene
	local spot = { at[1] + dir[1] * reach, at[2] + dir[2] * reach }
	local list: { Cast } = {}
	for i, c in casts do
		table.insert(list, { at = c[1], skill = c[2], pack = 1, kill = if i == #casts then true else nil })
	end
	-- monsters run up to the owner's (hidden) character: a fighter's pack closes in on it, a caster's stays under the
	-- spells instead of standing before the hero (2026-12-25)
	local back = if reach >= CASTER then OUT_OF_SIGHT else 0
	return {
		n = n,
		id = id,
		map = map,
		stand = { at[1] - dir[1] * back, at[2] - dir[2] * back },
		face = spot,
		hour = hour,
		heroes = { figure(HEROES[class], { at }, { hero = true, face = spot, casts = list }) },
		packs = {
			{ at = spot, monster = pack.monster, level = pack.level, count = pack.count, spread = 6 },
		},
		takes = takes,
	}
end

-- The merchant road of the Meadows (owner 2026-12-25: the riders on a road, not through the grass): its long straight,
-- 14 studs of bare earth, clear of trees and rocks 32 studs to both sides.
local RIDE: { Point } = { { -800, 0 }, { -640, 0 }, { -520, 6 }, { -450, 13 } }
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
			figure(with(HEROES.Warrior, { mount = mount[1], skin = mount[2] }), RIDE, {
				hero = true,
				speed = 30,
				window = { (i - 1) * each, if i == 6 then 99 else i * each },
			})
		)
	end
	return out
end

local FIT: Point = { 178, 108 }
-- One pose, another outfit every beat pair (160 BPM: 0.75 s).
local function outfits(): { Figure }
	local out = {}
	local each = 0.75
	local list = {
		{ "Warrior", "outfit_b_zelazny_lord", "sword2h" },
		{ "Mage", "outfit_b_popielny_arcymag", "staff" },
		{ "Hunter", "outfit_b_lowca_nocy", "longbow" },
		{ "Cleric", "outfit_b_kaplan_switu", "scepter" },
		{ "Warrior", "outfit_b_rycerz_zmierzchu", "axe2h" },
		{ "Mage", "outfit_b_mag_szronu", "runestaff" },
		{ "Hunter", "outfit_b_wydmowy_biegacz", "crossbow" },
		{ "Cleric", "outfit_b_wyrocznia", "holystaff" },
	}
	for i, row in list do
		table.insert(
			out,
			figure(with(HEROES[row[1]], { outfit = row[2], weapon = row[3], offhand = nil }), { FIT }, {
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
	{ a = { 220, 80 }, b = { 252, 110 }, width = 5 },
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

local list: { Scene } = {
	-- 1: four heroes against the dragon.
	{
		n = 1,
		id = "dragon",
		boss = "vaelgrath",
		heroes = party(),
		takes = {
			-- its face over the party, the camera on the ground among them
			{
				seconds = 5,
				fov = { 74, 66 },
				camera = {
					focus = "boss",
					orbit = { angle = { 172, 186 }, radius = { 17, 13 }, height = { 1.2, 2 }, lookUp = 6 },
				},
			},
			{
				seconds = 10,
				ease = "linear",
				fov = { 66 },
				camera = {
					focus = "boss",
					orbit = { angle = { 140, 218 }, radius = { 19, 17 }, height = { 4, 3.5 }, lookUp = 3 },
				},
			},
			{
				seconds = 8,
				from = 3,
				fov = { 62 },
				camera = {
					focus = "boss",
					orbit = { angle = { 205, 165 }, radius = { 15, 21 }, height = { 8, 5 }, lookUp = 1.5 },
				},
			},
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
			{
				seconds = 6,
				fov = { 78, 70 },
				camera = {
					focus = "boss",
					orbit = { angle = { 188, 170 }, radius = { 16, 12 }, height = { 0.6, 1 }, lookUp = 5.5 },
				},
			},
			{
				seconds = 10,
				ease = "linear",
				fov = { 68 },
				camera = {
					focus = "boss",
					orbit = { angle = { 120, 235 }, radius = { 25, 22 }, height = { 6, 9 }, lookUp = 2.5 },
				},
			},
			{
				seconds = 8,
				from = 2,
				fov = { 64, 70 },
				camera = {
					focus = "boss",
					orbit = { angle = { 180, 195 }, radius = { 15, 22 }, height = { 3, 9 }, lookUp = 1.5 },
				},
			},
		},
	},
	-- 3: the Market at golden hour, full of players.
	{
		n = 3,
		id = "market",
		map = "city",
		stand = { 116, 62 }, -- nearer the middle of the city: all of it is streamed in for the last take
		face = { 200, 60 },
		hour = 17.6,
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
			count = 34,
			seed = 38,
			lanes = MARKET_LANES,
			spots = MARKET_SPOTS,
			idle = 0.4,
			mounts = 0.15,
			pets = 0.35,
		},
		takes = {
			-- through the crowd at eye height toward the fountain
			{
				seconds = 8,
				fov = { 70 },
				camera = {
					pos = { v(262, 5.5, 57), v(246, 5, 55), v(231, 6, 53) },
					look = { v(196, 6, 56), v(196, 8, 56), v(196, 11, 56) },
				},
			},
			-- beside the rider
			{
				seconds = 7,
				fov = { 66 },
				camera = {
					follow = { side = { 12, 9 }, up = { 1, 2.5 }, ahead = { 12, 5 }, lookUp = 1.5, lookAhead = 0 },
				},
			},
			-- up and away over the whole square
			{
				seconds = 9,
				from = 2,
				fov = { 64, 72 },
				camera = {
					pos = { v(200, 6, 96), v(204, 22, 118), v(212, 46, 150) },
					look = { v(196, 8, 56), v(196, 8, 54), v(194, 6, 50) },
				},
			},
			-- and on up, the whole city below (owner 2026-12-25)
			{
				seconds = 11,
				from = 8,
				fov = { 68, 74 },
				camera = {
					pos = { v(212, 46, 150), v(190, 120, 260), v(120, 215, 400), v(60, 270, 480) },
					look = { v(194, 6, 50), v(150, 6, 0), v(70, 4, -20), v(10, 0, -30) },
				},
			},
		},
	},
	-- 4: a charge of riders over the Meadows.
	{
		n = 4,
		id = "riders",
		map = "meadows",
		stand = { -625, -45 },
		face = { -625, 0 },
		hour = 16.6,
		heroes = {
			figure(
				with(HEROES.Warrior, { mount = "mount_azgor" }),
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
				seconds = 5,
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
	-- 5-8: one class, one pack, its biggest blow last.
	duel(
		5,
		"warrior",
		"Warrior",
		"ashen",
		17,
		{ -104, -224 },
		{ 0, -1 },
		5,
		{ monster = "fireImp", level = 80, count = 6 },
		{ { 0.5, "cleave" }, { 2.1, "bladeWhirl" }, { 4.1, "titansWrath" } },
		{
			{
				seconds = 6,
				ease = "linear",
				fov = { 68, 62 },
				camera = {
					orbit = { angle = { 60, 120 }, radius = { 15, 12 }, height = { 5, 4 }, lookUp = 1, lookAhead = 2 },
				},
			},
			{
				seconds = 6,
				fov = { 66 },
				camera = { orbit = { angle = { 215, 160 }, radius = { 17, 14 }, height = { 7, 6 }, lookUp = 0.5 } },
			},
		}
	),
	duel(
		6,
		"mage",
		"Mage",
		"frostpeak",
		16,
		{ -8, 454 },
		{ 0, -1 },
		20,
		{ monster = "iceWolf", level = 90, count = 7 },
		{ { 0.4, "fireball" }, { 2.0, "meteor" }, { 4.3, "meteorStorm" } },
		{
			-- the meteor comes down between the camera and the mage
			{
				seconds = 7.5,
				fov = { 72, 66 },
				camera = {
					orbit = { angle = { 208, 196 }, radius = { 37, 33 }, height = { 9, 8 }, lookUp = 3, lookAhead = 8 },
				},
			},
			{
				seconds = 7.5,
				ease = "linear",
				fov = { 68 },
				camera = {
					orbit = { angle = { 28, 50 }, radius = { 11, 14 }, height = { 4, 5 }, lookUp = 2, lookAhead = 12 },
				},
			},
		}
	),
	duel(
		7,
		"hunter",
		"Hunter",
		"meadows",
		17,
		{ 392, -28 },
		{ 0, -1 },
		18,
		{ monster = "goblinScout", level = 20, count = 7 },
		{ { 0.4, "volley" }, { 2.0, "arrowRain" }, { 4.4, "stormArrow" } },
		{
			{
				seconds = 6.5,
				ease = "linear",
				fov = { 66 },
				camera = {
					orbit = {
						angle = { -30, -65 },
						radius = { 13, 15 },
						height = { 4.5, 5.5 },
						lookUp = 1,
						lookAhead = 9,
					},
				},
			},
			{
				seconds = 6.5,
				fov = { 70, 62 },
				camera = {
					orbit = {
						angle = { 158, 170 },
						radius = { 33, 30 },
						height = { 9, 8 },
						lookUp = 1.5,
						lookAhead = 8,
					},
				},
			},
		}
	),
	duel(
		8,
		"cleric",
		"Cleric",
		"duskwood",
		17.4,
		{ -178, 14 },
		{ -0.93, 0.37 },
		9,
		{ monster = "wolf", level = 50, count = 6 },
		{ { 0.5, "holyStrike" }, { 2.0, "judgement" }, { 4.0, "hammerOfHeaven" } },
		{
			-- the heart tree behind the pack
			{
				seconds = 6.5,
				ease = "linear",
				fov = { 68, 62 },
				camera = {
					orbit = {
						angle = { 25, -20 },
						radius = { 15, 13 },
						height = { 5.5, 5 },
						lookUp = 3,
						lookAhead = 5,
					},
				},
			},
			{
				seconds = 6.5,
				fov = { 66 },
				camera = {
					orbit = {
						angle = { 135, 160 },
						radius = { 18, 16 },
						height = { 8, 7.5 },
						lookUp = 1,
						lookAhead = 2,
					},
				},
			},
		}
	),
	-- 9: several parties hunting side by side.
	{
		n = 9,
		id = "hunt",
		map = "duskwood",
		stand = { 392, -240 },
		face = { 392, -280 },
		hour = 17.2,
		heroes = {
			figure(HEROES.Warrior, { { 392, -258 } }, {
				hero = true,
				face = { 392, -266 },
				casts = {
					{ at = 0.6, skill = "cleave", pack = 1 },
					{ at = 2.6, skill = "bladeWhirl", pack = 1 },
					{ at = 5.0, skill = "titansWrath", pack = 1, kill = true },
				},
			}),
		},
		crowd = { plan = "hunt", count = 9, seed = 92, packs = { 1, 2, 3 }, pets = 0.3 },
		packs = {
			{ at = { 392, -264 }, monster = "wolf", level = 48, count = 5, spread = 5 },
			{ at = { 366, -288 }, monster = "wolf", level = 48, count = 4, spread = 5 },
			{ at = { 420, -286 }, monster = "wolf", level = 48, count = 4, spread = 5 },
		},
		takes = {
			{
				seconds = 8,
				ease = "linear",
				fov = { 68 },
				camera = {
					orbit = { angle = { -30, 30 }, radius = { 22, 19 }, height = { 8, 6.5 }, lookUp = 1, lookAhead = 8 },
				},
			},
			{
				seconds = 7,
				from = 1,
				fov = { 64, 70 },
				camera = {
					orbit = { angle = { 180, 165 }, radius = { 17, 26 }, height = { 7, 12 }, lookUp = 1, lookAhead = 5 },
				},
			},
		},
	},
	-- 10: a mythic drop at dusk.
	{
		n = 10,
		id = "mythic",
		map = "ashen",
		stand = { 392, -106 },
		face = { 392, -136 },
		hour = 19.4,
		heroes = {
			figure(HEROES.Hunter, { { 392, -108 }, { 392, -129 } }, {
				hero = true,
				speed = 9,
				wait = 0.8,
				emotes = { { at = 4.4, id = "cheer" } },
			}),
		},
		loot = { { 392, -136 } },
		takes = {
			-- from beside the drop at the hero walking up to it: its pillar of light stands next to the hero, not before it
			{
				seconds = 7,
				fov = { 70, 60 },
				camera = {
					pos = { v(406, 2.4, -154), v(403, 2.8, -150) },
					look = { v(392, 5, -131), v(392, 3.6, -132) },
				},
			},
			{
				seconds = 7,
				fov = { 66 },
				camera = {
					orbit = { angle = { 20, 50 }, radius = { 10, 13 }, height = { 2, 3 }, lookUp = 3, lookAhead = 7 },
				},
			},
		},
	},
	-- 11: one rider, six mounts.
	{
		n = 11,
		id = "mounts",
		map = "meadows",
		stand = { -625, -45 },
		face = { -625, 0 },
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
					follow = { side = { 14, 14 }, up = { 4.5, 4.5 }, ahead = { 1, 1 }, lookUp = -0.5, lookAhead = 0 },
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
		zoom = 34,
		seconds = 120,
		boss = "azgor",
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

-- Seconds of the action a scene needs: its longest take (a hud scene: its own length).
function FilmScenes.length(scene: Scene): number
	local longest = scene.seconds or 0
	for _, take in scene.takes do
		longest = math.max(longest, (take.from or 0) + FilmScenes.PREROLL + take.seconds + FilmScenes.HOLD)
	end
	return longest
end

return FilmScenes
