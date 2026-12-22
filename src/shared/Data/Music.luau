--!strict
-- Music (owner 2026-12-08: "podczas cutscenki by była jakaś muzyczka i ogólnie podczas gameplayu"): the tracks and
-- which one plays where. MusicController (client) crossfades to the track Logic/MusicPick chooses: a cutscene's (by its
-- mood), a dungeon boss fight's, the world boss fight's in its circle, else the map's (by its biome; an arena server
-- has its own), and the character screen's before a character is in the world. Data only.
--
-- Every track is one of the owner's CC0 uploads (Data/AudioIds, files and licences docs/DZWIEKI.md); a track without
-- an id is silence, and a map's own `music` id (Data/Maps) wins over its biome's track.

local AudioIds = require("./AudioIds")

export type Track = {
	upload: string, -- the upload name in Data/AudioIds (the file in Downloads\do_wgrania without its extension)
	volume: number, -- the Sound's volume before the "Music" group (settings.musicVolume)
	title: string, -- the piece and its author (docs/DZWIEKI.md)
	resume: boolean?, -- coming back within RESUME_SECONDS continues where it stopped (map tracks)
}

local Music = {}

-- Seconds of the fades: the old track out, the new one in (a cutscene fades in faster).
Music.FADE_OUT = 1.2
Music.FADE_IN = 2
Music.FADE_IN_SCENE = 0.8
-- A map track left for a fight or a scene continues from where it stopped when it comes back within this long.
Music.RESUME_SECONDS = 240

Music.tracks = table.freeze({
	city = { upload = "vs_music_city", volume = 0.4, title = "Town Theme RPG · cynicmusic", resume = true },
	meadows = { upload = "vs_music_meadows", volume = 0.4, title = "GrassLands Theme · DST", resume = true },
	duskwood = {
		upload = "vs_music_duskwood",
		volume = 0.4,
		title = "Dark Forest Theme · cynicmusic",
		resume = true,
	},
	ashen = { upload = "vs_music_ashen", volume = 0.4, title = "Desert Theme · Tarush Singhal", resume = true },
	frostpeak = {
		upload = "vs_music_frostpeak",
		volume = 0.4,
		title = "Fantasy Choir 2 · Cesar da Rocha",
		resume = true,
	},
	cave = {
		upload = "vs_music_cave",
		volume = 0.45,
		title = "Loopable Dungeon Ambience · JaggedStone",
		resume = true,
	},
	dungeon = { upload = "vs_music_dungeon", volume = 0.45, title = "Dungeon Ambience · yd", resume = true },
	boss = { upload = "vs_music_boss", volume = 0.45, title = "Epic Boss Battle · Juhani Junkala" },
	-- audit lochy 2026-12-15: own fight music of a boss (Music.BY_BOSS); until its file has an id the shared one plays
	boss_azgor = { upload = "vs_music_boss_azgor", volume = 0.45, title = "Azgor (do wgrania, docs/DZWIEKI.md)" },
	boss_vaelgrath = {
		upload = "vs_music_boss_vaelgrath",
		volume = 0.45,
		title = "Vaelgrath (do wgrania, docs/DZWIEKI.md)",
	},
	boss_grimrok = { upload = "vs_music_boss_grimrok", volume = 0.45, title = "(do wgrania) bębny wojenne goblinów" },
	boss_morvane = { upload = "vs_music_boss_morvane", volume = 0.45, title = "(do wgrania) chór i organy krypty" },
	worldboss = { upload = "vs_music_worldboss", volume = 0.45, title = "Determined Pursuit · Emma_MA" },
	arena = { upload = "vs_music_arena", volume = 0.4, title = "Battle Theme A · cynicmusic" },
	cutscene = { upload = "vs_music_cutscene", volume = 0.5, title = "Fantasy Orchestral Theme · joth" },
	cutsceneDark = { upload = "vs_music_cutscene_dark", volume = 0.5, title = "Laments of the War · Cethiel" },
	cutsceneEpic = {
		upload = "vs_music_cutscene_epic",
		volume = 0.5,
		title = "A Legend Will Rise (Orchestral) · CodeManu",
	},
	menu = {
		upload = "vs_music_menu",
		volume = 0.4,
		title = "Medieval: Exploration · RandomMind",
		resume = true,
	},
} :: { [string]: Track })

-- The track of a map's biome (Data/Maps Biome); a biome missing here is silent.
Music.BY_BIOME = table.freeze({
	city = "city",
	grass = "meadows",
	forest = "duskwood",
	desert = "ashen",
	snow = "frostpeak",
	cave = "cave",
	crypt = "dungeon",
	dungeon = "dungeon",
} :: { [string]: string })
-- Audit lochy 2026-12-15: a dungeon boss with its own fight track (played once its file has an id, else `boss`).
Music.BY_BOSS = table.freeze({
	azgor = "boss_azgor",
	vaelgrath = "boss_vaelgrath",
	grimrok = "boss_grimrok", -- lochy-R01
	morvane = "boss_morvane",
} :: { [string]: string })
-- Maps with a track of their own over their biome's (the arena server's sand is "grass").
Music.BY_MAP = table.freeze({
	arena_pit = "arena",
	-- Wybrzeże Mgieł (2026-12-22): "grass" gave it the Meadows' theme; the calm travelling piece of the character screen
	-- until the coast has a track of its own (docs/DZWIEKI.md)
	coast = "menu",
} :: { [string]: string })

-- A cutscene's mood (Data/Cutscenes ids): "dark" for threats, deaths and the enemy's lairs, "epic" for chapter cards
-- and the great moments; every other scene is "calm".
Music.SCENE_MOOD = table.freeze({
	ch1_open = "epic",
	ch2_title = "epic",
	ch3_title = "epic",
	ch4_title = "epic",
	finaleTitle = "epic",
	eveOfBattle = "epic",
	vaelgrathFalls = "epic",
	thornWhole = "epic",
	bandit_orders = "dark",
	grimrok_end = "dark",
	cult = "dark",
	turncoat = "dark",
	barrow = "dark",
	cryptGate = "dark",
	morvane = "dark",
	ch3_cages = "dark",
	ch3_wyvern = "dark",
	ch3_azgor = "dark",
	crystalPulse = "dark",
	halgrimRises = "dark",
	voiceOfWinter = "dark",
} :: { [string]: string })
Music.MOOD_TRACK = table.freeze({
	calm = "cutscene",
	dark = "cutsceneDark",
	epic = "cutsceneEpic",
} :: { [string]: string })

-- The asset id of a track (Data/AudioIds by its upload name), nil when the owner has not uploaded it yet.
function Music.idOf(trackId: string, ids: { [string]: string }?): string?
	local track = Music.tracks[trackId]
	if not track then
		return nil
	end
	return (ids or AudioIds)[track.upload]
end

return Music
