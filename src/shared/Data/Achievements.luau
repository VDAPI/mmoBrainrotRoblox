--!strict
-- Kronika Czynów (powroty/kronika 2026-12-15, replaces the S151 achievements; docs/zespol/powroty/wdrozenie/kronika.md):
-- about 120 deeds of the whole account in four ranks (RANKS: bronze 10, silver 25, gold 50, legendary 100 Glory).
-- A deed is a threshold of a counter (COUNTERS, summed over every character of the account: Logic/Achievements keeps
-- the totals on the account), a feat (`feat`: proved by the server at the end of a fight, FightLogService -> the
-- "fight" event, thresholds in FEATS) or a secret (`secret`: name and goal hidden until earned). Every deed gives
-- something without power: a title (Data/Titles, req { kind = "achievement", id }) or an existing cosmetic; never
-- Dragon Shards. GLORY: every GLORY_STEP Glory unlocks one more reward (milestone id glory_<n>, kept with the deeds).
-- Names: ach.<id>.name, ach.<id>.desc ({goal}, {n} = the feat's threshold), categories ach.cat.<cat>, ranks
-- ach.rank.<rank> (Localization).
--
-- COUNTERS: `scope` = where the per-character statistics live (the statistics book, Logic/StatsBook): "character"
-- counters are kept per character AND as an account total, "account" ones only on the account. `mode` = how a game
-- event changes it: "add" (+value), "max" (the highest value seen: level and story count the best character), "set" (a
-- set of distinct ids in s[counter]; the value is the number of its elements).
-- A deed is done when its counter (the account total) reaches `goal`; with `key` (a set counter) when the set holds
-- that id; with `all` (a set counter) when the set holds every id of that group (Logic/Achievements.group, computed
-- from the game data, so a new map, hideout or fish raises the goal by itself; a done deed stays done).
-- `after` = the previous step of a series (same counter, lower goal); the window shows the current step.
-- Ids kept from S151 (slayer4, elite3, dodge3, boss_*, bossAll, worldBoss1, worldBoss3, maps2, lairs2,
-- upgrade9, gather3) are the deeds that give the S151 rewards, so nobody loses a title or cosmetic: the new goal is
-- never higher than the old one. Every other S151 id is left in old saves and read by nothing.
-- Not a balance module (tools/balance_reasons NOT_BALANCE): the goals are milestones, not the pace of the game.

local Main = require("./Quests/Main")

export type Scope = string -- "account" | "character"
export type Mode = string -- "add" | "max" | "set"
export type CounterDef = { scope: Scope, mode: Mode }

export type Rank = string -- "bronze" | "silver" | "gold" | "legendary"
export type Reward = { title: string?, cosmetic: string? }

export type AchDef = {
	id: string,
	cat: string,
	rank: Rank,
	points: number, -- the Glory of the rank (RANKS)
	counter: string,
	goal: number, -- 1 for `key`, 0 for `all` (Logic/Achievements.goalOf counts the group)
	key: string?,
	all: string?,
	reward: Reward,
	secret: boolean?,
	feat: boolean?,
	wiki: boolean?,
	after: string?,
}

export type Milestone = { id: string, glory: number, reward: Reward }

-- The window's categories in order (Kronika tab chips; report audyt-powroty/osiagniecia §c).
local CATEGORIES: { string } = { "combat", "bestiary", "explore", "craft", "journey" }

local RANK_ORDER: { Rank } = { "bronze", "silver", "gold", "legendary" }
local RANKS: { [Rank]: number } = { bronze = 10, silver = 25, gold = 50, legendary = 100 }

-- Glory milestones come every GLORY_STEP points.
local GLORY_STEP = 250

local COUNTERS: { [string]: CounterDef } = {
	-- per character (and an account total)
	kills = { scope = "character", mode = "add" },
	eliteKills = { scope = "character", mode = "add" },
	elite2Kills = { scope = "character", mode = "add" },
	dodged = { scope = "character", mode = "add" },
	pvpKills = { scope = "character", mode = "add" },
	duelsWon = { scope = "character", mode = "add" },
	arenaWins = { scope = "character", mode = "add" },
	level = { scope = "character", mode = "max" },
	mainDone = { scope = "character", mode = "max" },
	sideDone = { scope = "character", mode = "add" },
	contracts = { scope = "character", mode = "add" },
	-- owner 2026-12-15: the longest series of days of the account (account.dayStreak.best, Logic/DayStreak)
	dayStreak = { scope = "account", mode = "max" },
	maps = { scope = "character", mode = "set" },
	caves = { scope = "character", mode = "set" },
	lairs = { scope = "character", mode = "set" },
	crafted = { scope = "character", mode = "add" },
	upgraded7 = { scope = "character", mode = "add" },
	upgraded9 = { scope = "character", mode = "add" },
	dismantled = { scope = "character", mode = "add" },
	rerolled = { scope = "character", mode = "add" },
	brewed = { scope = "character", mode = "add" },
	gathered = { scope = "character", mode = "add" },
	fish = { scope = "character", mode = "add" },
	bestiaryRegions = { scope = "character", mode = "set" }, -- S151c: complete bestiary regions (Logic/Bestiary)
	deaths = { scope = "character", mode = "add" }, -- owner 2026-12-09: every death (the statistics book)
	discoveries = { scope = "character", mode = "set" }, -- alchemia: kociol (2026-12-15): Book of Alchemy pages found
	-- account only
	bosses = { scope = "account", mode = "set" },
	bossKills = { scope = "account", mode = "add" },
	worldBoss = { scope = "account", mode = "add" },
	bloodMoon = { scope = "account", mode = "set" }, -- occurrence ids: two characters in one Blood Moon count once
	invasions = { scope = "account", mode = "add" },
	fullParty = { scope = "account", mode = "add" },
	bossFeats = { scope = "account", mode = "set" }, -- audit lochy 2026-12-15: mastery feats (Logic/BossFeats; lochy-R01: + Data/Bosses.feats)
	trades = { scope = "account", mode = "add" },
	mailSent = { scope = "account", mode = "add" },
	friends = { scope = "account", mode = "max" },
	guild = { scope = "account", mode = "max" },
	earnedCosmetics = { scope = "account", mode = "add" }, -- +1 per cosmetic earned in the game (obtain ~= nil)
	-- powroty/kronika: the feats and secrets proved (keys of FEATS below), the fish species caught, the wins without a
	-- death (dungeon bosses with nobody of the party dying, Elite II without dying oneself)
	feats = { scope = "account", mode = "set" },
	fishKinds = { scope = "account", mode = "set" },
	flawlessBoss = { scope = "account", mode = "add" },
	flawlessElite = { scope = "account", mode = "add" },
}

-- The winners present at a won dungeon boss for `fullParty` (a full party, Config.PartyFinder.maxMembers).
local FULL_PARTY = 5

-- The thresholds of the feats (Logic/Achievements.featsOf reads a finished fight against them).
local FEATS = table.freeze({
	-- swift_<boss>: the boss fight (from the boss's appearance) shorter than this many seconds
	swift = table.freeze({ grimrok = 180, morvane = 180, azgor = 240, vaelgrath = 300 } :: { [string]: number }),
	-- solo_<boss>: the bosses that may be beaten alone (a feat only where it is possible)
	solo = table.freeze({ grimrok = true } :: { [string]: boolean }),
	danceMin = 10, -- dance: at least this many telegraphed blows aimed at the player, every one dodged
	carryShare = 0.4, -- carry: the share of a full party's damage
	e2Swift = 30, -- e2_swift: an Elite II beaten within this many seconds of the first blow
	e2Flash = 10, -- e2_flash (secret)
	phoenixDeaths = 3, -- phoenix (secret): own deaths in one won boss fight
	lastStandParty = 3, -- laststand (secret): the smallest party
	wbTopMin = 5, -- wb_top: the fewest participants of the world boss fight
	nightFrom = 0, -- night (secret): a dungeon boss beaten in [nightFrom, nightTo) Polish time
	nightTo = 4,
	goldfin = "fish_goldfin", -- goldfin (secret): this fish caught
	voidSource = "world", -- void (secret): a death of this source (ResourceService "world": fallen into the void)
})

type Opts = {
	reward: Reward,
	key: string?,
	all: string?,
	after: string?,
	secret: boolean?,
	feat: boolean?,
	wiki: boolean?,
}

local list: { AchDef } = {}

local function deed(id: string, cat: string, rank: Rank, counter: string, goal: number, o: Opts)
	assert(RANKS[rank] ~= nil, `Achievements: unknown rank {rank} of {id}`)
	table.insert(list, {
		id = id,
		cat = cat,
		rank = rank,
		points = RANKS[rank],
		counter = counter,
		goal = goal,
		key = o.key,
		all = o.all,
		reward = o.reward,
		secret = o.secret,
		feat = o.feat,
		wiki = o.wiki,
		after = o.after,
	})
end

-- The end of story chapters I-IV (the quest before the next chapter's first one) and the finale (the last quest).
local function chapterEnd(n: number): number
	local nextChapter = Main.CHAPTERS[n + 1]
	local first = if nextChapter then Main.indexOf[nextChapter.first] else nil
	return if first then first - 1 else #Main.list
end

-- combat --------------------------------------------------------------------------------------------------------
deed("kills_1", "combat", "bronze", "kills", 1, { reward = { cosmetic = "emote_salute" } })
deed("kills_1k", "combat", "bronze", "kills", 1000, { after = "kills_1", reward = { cosmetic = "dye_crimson" } })
deed("kills_10k", "combat", "silver", "kills", 10000, { after = "kills_1k", reward = { title = "kr_wildterror" } })
deed("slayer4", "combat", "gold", "kills", 25000, { after = "kills_10k", reward = { title = "ach_butcher" } })
deed("elite_50", "combat", "bronze", "eliteKills", 50, { reward = { cosmetic = "emote_flex" } })
deed("elite_500", "combat", "silver", "eliteKills", 500, { after = "elite_50", reward = { title = "kr_elitebreaker" } })
deed(
	"elite3",
	"combat",
	"gold",
	"eliteKills",
	1500,
	{ after = "elite_500", reward = { cosmetic = "frame_elitehunter" } }
)
deed("elite2_10", "combat", "bronze", "elite2Kills", 10, { reward = { cosmetic = "dye_onyx" } })
-- owner 2026-12-15 (pets variant A, merged into the Chronicle): the free way to the fox (Data/PetLevels.FREE; the pet
-- is granted by AchievementService and stays for sale, so the deed's own reward is a title)
deed(
	"pet_treasurer",
	"combat",
	"silver",
	"elite2Kills",
	50,
	{ after = "elite2_10", reward = { title = "kr_foxfriend" } }
)
deed("elite2_100", "combat", "silver", "elite2Kills", 100, { after = "elite2_10", reward = { title = "kr_elitebane" } })
deed(
	"elite2_300",
	"combat",
	"gold",
	"elite2Kills",
	300,
	{ after = "elite2_100", reward = { title = "kr_oneinthousand" } }
)
deed("dodge_50", "combat", "bronze", "dodged", 50, { reward = { cosmetic = "emote_stretch" } })
deed("dodge_300", "combat", "silver", "dodged", 300, { after = "dodge_50", reward = { title = "kr_bladedancer" } })
deed("dodge3", "combat", "gold", "dodged", 1000, { after = "dodge_300", reward = { title = "ach_elusive" } })
deed("pvp_10", "combat", "bronze", "pvpKills", 10, { reward = { cosmetic = "emote_beckon" } })
deed("pvp_100", "combat", "silver", "pvpKills", 100, { after = "pvp_10", reward = { title = "kr_manhunter" } })
deed("pvp_500", "combat", "gold", "pvpKills", 500, { after = "pvp_100", reward = { title = "kr_roadscourge" } })
deed("duel_10", "combat", "bronze", "duelsWon", 10, { reward = { cosmetic = "emote_bow" } })
-- owner 2026-12-15 (pets variant A): the free way to the frog (Data/PetLevels.FREE), as pet_treasurer
deed("pet_duelist", "combat", "silver", "duelsWon", 20, { after = "duel_10", reward = { title = "kr_marshking" } })
deed("duel_50", "combat", "silver", "duelsWon", 50, { after = "duel_10", reward = { title = "kr_firstblade" } })
deed("arena_25", "combat", "silver", "arenaWins", 25, { reward = { title = "kr_crowdfavourite" } })
deed("arena_200", "combat", "gold", "arenaWins", 200, { after = "arena_25", reward = { title = "kr_sandlord" } })
deed("e2_solo", "combat", "silver", "feats", 1, { key = "e2_solo", feat = true, reward = { title = "kr_lonewolf" } })
deed(
	"e2_swift",
	"combat",
	"gold",
	"feats",
	1,
	{ key = "e2_swift", feat = true, reward = { title = "kr_swiftverdict" } }
)
deed("e2_clean_25", "combat", "silver", "flawlessElite", 25, { feat = true, reward = { title = "kr_professional" } })
deed(
	"e2_clean_100",
	"combat",
	"gold",
	"flawlessElite",
	100,
	{ after = "e2_clean_25", feat = true, reward = { title = "kr_cleanblade" } }
)
deed("dance", "combat", "gold", "feats", 1, { key = "dance", feat = true, reward = { cosmetic = "aura_shadow" } })
deed("firstdeath", "combat", "bronze", "deaths", 1, { secret = true, reward = { cosmetic = "emote_sad" } })
deed("stubborn", "combat", "silver", "deaths", 100, { secret = true, reward = { title = "kr_everrising" } })
deed("void", "combat", "bronze", "feats", 1, { key = "void", secret = true, reward = { cosmetic = "emote_ponder" } })
deed("e2_flash", "combat", "gold", "feats", 1, { key = "e2_flash", secret = true, reward = { title = "kr_lightning" } })
deed("phoenix", "combat", "silver", "feats", 1, { key = "phoenix", secret = true, reward = { title = "kr_phoenix" } })
-- bestiary ------------------------------------------------------------------------------------------------------
-- merge with powroty/bestiariusz: a mastered region gives the bestiary's own title best_<region> (Data/Titles req
-- "bestiary", the same moment), the whole book best_all. The S151 ids bestiary_<region> and their titles ach_lore_<region>
-- are not goals any more: whoever earned them keeps the title (character.ach.done of S151, Data/Titles `legacy`).
deed(
	"master_meadows",
	"bestiary",
	"gold",
	"bestiaryRegions",
	1,
	{ key = "meadows", reward = { title = "best_meadows" } }
)
deed(
	"master_duskwood",
	"bestiary",
	"gold",
	"bestiaryRegions",
	1,
	{ key = "duskwood", reward = { title = "best_duskwood" } }
)
deed(
	"master_ashen",
	"bestiary",
	"legendary",
	"bestiaryRegions",
	1,
	{ key = "ashen", reward = { title = "best_ashen" } }
)
deed(
	"master_frostpeak",
	"bestiary",
	"legendary",
	"bestiaryRegions",
	1,
	{ key = "frostpeak", reward = { title = "best_frostpeak" } }
)
deed(
	"bestiary_all",
	"bestiary",
	"legendary",
	"bestiaryRegions",
	0,
	{ all = "bestiaryRegions", reward = { title = "best_all" } }
)
-- explore -------------------------------------------------------------------------------------------------------
deed("boss_grimrok", "explore", "bronze", "bosses", 1, { key = "grimrok", reward = { cosmetic = "emote_cheer" } })
deed("boss_morvane", "explore", "silver", "bosses", 1, { key = "morvane", reward = { title = "kr_morvanedusk" } })
deed("boss_azgor", "explore", "silver", "bosses", 1, { key = "azgor", reward = { title = "kr_emberquencher" } })
deed("boss_vaelgrath", "explore", "gold", "bosses", 1, { key = "vaelgrath", reward = { cosmetic = "weapon_frost" } })
deed("bossAll", "explore", "gold", "bosses", 0, { all = "dungeonBosses", reward = { title = "ach_fourslayer" } })
deed("bosskills_25", "explore", "bronze", "bossKills", 25, { reward = { cosmetic = "dye_ivory" } })
deed(
	"bosskills_100",
	"explore",
	"silver",
	"bossKills",
	100,
	{ after = "bosskills_25", reward = { title = "kr_dungeonbane" } }
)
deed(
	"bosskills_300",
	"explore",
	"gold",
	"bossKills",
	300,
	{ after = "bosskills_100", reward = { title = "kr_lordbelow" } }
)
deed("worldBoss1", "explore", "silver", "worldBoss", 1, { reward = { title = "ach_ancestorbane" } })
deed("wb_10", "explore", "gold", "worldBoss", 10, { after = "worldBoss1", reward = { title = "kr_icevigil" } })
deed(
	"worldBoss3",
	"explore",
	"legendary",
	"worldBoss",
	30,
	{ after = "wb_10", reward = { cosmetic = "aura_ancestorfrost" } }
)
deed("maps_regions", "explore", "bronze", "maps", 0, { all = "regions", reward = { cosmetic = "emote_lookout" } })
deed(
	"maps2",
	"explore",
	"gold",
	"maps",
	0,
	{ all = "world", after = "maps_regions", reward = { title = "ach_cartographer" } }
)
deed("caves_all", "explore", "gold", "caves", 0, { all = "caves", reward = { title = "kr_deepdelver" } })
deed("lairs_3", "explore", "bronze", "lairs", 3, { reward = { cosmetic = "dye_azure" } })
deed("lairs_6", "explore", "silver", "lairs", 6, { after = "lairs_3", reward = { title = "kr_bloodhound" } })
deed(
	"lairs2",
	"explore",
	"gold",
	"lairs",
	0,
	{ all = "lairs", after = "lairs_6", reward = { title = "ach_lairtracker" } }
)
deed(
	"flawless_grimrok",
	"explore",
	"silver",
	"feats",
	1,
	{ key = "flawless_grimrok", feat = true, reward = { title = "kr_nolosses" } }
)
deed(
	"flawless_morvane",
	"explore",
	"gold",
	"feats",
	1,
	{ key = "flawless_morvane", feat = true, reward = { title = "kr_woodlight" } }
)
deed(
	"flawless_azgor",
	"explore",
	"gold",
	"feats",
	1,
	{ key = "flawless_azgor", feat = true, reward = { title = "kr_fireproof" } }
)
deed(
	"flawless_vaelgrath",
	"explore",
	"legendary",
	"feats",
	1,
	{ key = "flawless_vaelgrath", feat = true, reward = { title = "kr_dragonshield" } }
)
deed(
	"swift_grimrok",
	"explore",
	"silver",
	"feats",
	1,
	{ key = "swift_grimrok", feat = true, reward = { title = "kr_swift" } }
)
deed(
	"swift_morvane",
	"explore",
	"gold",
	"feats",
	1,
	{ key = "swift_morvane", feat = true, reward = { title = "kr_shadowrunner" } }
)
deed(
	"swift_azgor",
	"explore",
	"gold",
	"feats",
	1,
	{ key = "swift_azgor", feat = true, reward = { cosmetic = "levelup_embers" } }
)
deed(
	"swift_vaelgrath",
	"explore",
	"legendary",
	"feats",
	1,
	{ key = "swift_vaelgrath", feat = true, reward = { title = "kr_dragonstorm" } }
)
deed(
	"solo_grimrok",
	"explore",
	"legendary",
	"feats",
	1,
	{ key = "solo_grimrok", feat = true, reward = { title = "kr_mountainalone" } }
)
deed(
	"five_flawless",
	"explore",
	"gold",
	"feats",
	1,
	{ key = "five_flawless", feat = true, reward = { title = "kr_fellowship" } }
)
deed("carry", "explore", "silver", "feats", 1, { key = "carry", feat = true, reward = { title = "kr_spearhead" } })
deed("flawless_count", "explore", "gold", "flawlessBoss", 25, { feat = true, reward = { title = "kr_immaculate" } })
deed(
	"wb_top",
	"explore",
	"legendary",
	"feats",
	1,
	{ key = "wb_top", feat = true, reward = { title = "kr_frostcrown" } }
)
deed(
	"wb_flawless",
	"explore",
	"gold",
	"feats",
	1,
	{ key = "wb_flawless", feat = true, reward = { cosmetic = "levelup_frost" } }
)
deed(
	"laststand",
	"explore",
	"gold",
	"feats",
	1,
	{ key = "laststand", secret = true, reward = { title = "kr_laststand" } }
)
deed(
	"untouched",
	"explore",
	"gold",
	"feats",
	1,
	{ key = "untouched", secret = true, reward = { cosmetic = "aura_ember" } }
)
deed("night", "explore", "bronze", "feats", 1, { key = "night", secret = true, reward = { cosmetic = "emote_nap" } })
-- audit lochy 2026-12-15 (merged into the Chronicle): the mastery feats of a won Azgor / Vaelgrath fight
-- (Logic/BossFeats, counter bossFeats, sent with the "boss" event); ids and titles kept from the lochy thread
deed(
	"feat_az_coolhead",
	"explore",
	"gold",
	"bossFeats",
	1,
	{ key = "az_coolhead", feat = true, reward = { title = "ach_coolhead" } }
)
deed(
	"feat_vg_warm",
	"explore",
	"gold",
	"bossFeats",
	1,
	{ key = "vg_warm", feat = true, reward = { title = "ach_hearthkeeper" } }
)
deed(
	"feat_vg_zero",
	"explore",
	"gold",
	"bossFeats",
	1,
	{ key = "vg_zero", feat = true, reward = { title = "ach_frostbreaker" } }
)
deed(
	"feat_vg_swift",
	"explore",
	"gold",
	"bossFeats",
	1,
	{ key = "vg_swift", feat = true, reward = { title = "ach_dragonsbane" } }
)
-- lochy-R01 (Grimrok P8, merged into the Chronicle): Grimrok's own feats (Data/Bosses.feats via the "boss" event)
deed(
	"grimrok_fast",
	"explore",
	"silver",
	"bossFeats",
	1,
	{ key = "grimrok_fast", feat = true, reward = { title = "kr_quickaxe" } }
)
deed(
	"grimrok_flawless",
	"explore",
	"silver",
	"bossFeats",
	1,
	{ key = "grimrok_flawless", feat = true, reward = { title = "kr_unbowed" } }
)
-- craft ---------------------------------------------------------------------------------------------------------
deed("craft_10", "craft", "bronze", "crafted", 10, { reward = { cosmetic = "dye_gold" } })
deed("craft_100", "craft", "silver", "crafted", 100, { after = "craft_10", reward = { title = "kr_journeyman" } })
deed("craft_300", "craft", "gold", "crafted", 300, { after = "craft_100", reward = { title = "kr_goldenanvil" } })
deed("up7_1", "craft", "bronze", "upgraded7", 1, { reward = { cosmetic = "emote_heart" } })
deed("up7_10", "craft", "silver", "upgraded7", 10, { after = "up7_1", reward = { title = "kr_steadyhand" } })
deed("upgrade9", "craft", "gold", "upgraded9", 1, { reward = { title = "ach_forgemaster" } })
deed("up9_5", "craft", "legendary", "upgraded9", 5, { after = "upgrade9", reward = { title = "kr_wonderforge" } })
deed("dism_100", "craft", "bronze", "dismantled", 100, { reward = { cosmetic = "emote_sit" } })
deed("dism_500", "craft", "silver", "dismantled", 500, { after = "dism_100", reward = { title = "kr_salvager" } })
deed("reroll_10", "craft", "bronze", "rerolled", 10, { reward = { cosmetic = "emote_facepalm" } })
deed("reroll_100", "craft", "silver", "rerolled", 100, { after = "reroll_10", reward = { title = "kr_fatebender" } })
deed("brew_25", "craft", "bronze", "brewed", 25, { reward = { cosmetic = "emote_meditate" } })
deed("brew_250", "craft", "silver", "brewed", 250, { after = "brew_25", reward = { title = "kr_alchemist" } })
-- alchemia: kociol (2026-12-15, merged into the Chronicle): pages of the Book of Alchemy (Data/Experiments, 30 in all),
-- one reward a deed: the three cauldron titles at 5 / 15 / 25 pages, the aura "Cauldron Vapours" for every page
deed("cauldron1", "craft", "bronze", "discoveries", 5, { reward = { title = "ach_cauldron_apprentice" } })
deed(
	"cauldron2",
	"craft",
	"silver",
	"discoveries",
	15,
	{ after = "cauldron1", reward = { title = "ach_mad_alchemist" } }
)
deed(
	"cauldron25",
	"craft",
	"gold",
	"discoveries",
	25,
	{ after = "cauldron2", reward = { title = "ach_cauldron_master" } }
)
deed(
	"cauldron3",
	"craft",
	"legendary",
	"discoveries",
	30,
	{ after = "cauldron25", reward = { cosmetic = "aura_cauldron" } }
)
deed("gather_100", "craft", "bronze", "gathered", 100, { reward = { cosmetic = "dye_forest" } })
deed("gather_1k", "craft", "silver", "gathered", 1000, { after = "gather_100", reward = { title = "kr_forager" } })
deed("gather3", "craft", "gold", "gathered", 5000, { after = "gather_1k", reward = { cosmetic = "levelup_gatherer" } })
deed("fish_25", "craft", "bronze", "fish", 25, { reward = { cosmetic = "emote_joy" } })
deed("fish_250", "craft", "silver", "fish", 250, { after = "fish_25", reward = { title = "kr_angler" } })
deed("fish_750", "craft", "gold", "fish", 750, { after = "fish_250", reward = { title = "kr_riverking" } })
deed("fish_all", "craft", "gold", "fishKinds", 0, { all = "fish", reward = { title = "kr_osprey" } })
deed(
	"goldfin",
	"craft",
	"silver",
	"feats",
	1,
	{ key = "goldfin", secret = true, reward = { cosmetic = "emote_dance" } }
)
deed("scrapper", "craft", "silver", "dismantled", 1000, { secret = true, reward = { title = "kr_scrapper" } })
deed("gambler", "craft", "silver", "rerolled", 250, { secret = true, reward = { title = "kr_gambler" } })
-- journey -------------------------------------------------------------------------------------------------------
deed("level_10", "journey", "bronze", "level", 10, { reward = { title = "kr_greenhorn" } })
deed("level_25", "journey", "bronze", "level", 25, { after = "level_10", reward = { cosmetic = "emote_jig" } })
deed("level_50", "journey", "silver", "level", 50, { after = "level_25", reward = { title = "kr_hardened" } })
deed("level_75", "journey", "gold", "level", 75, { after = "level_50", reward = { cosmetic = "weapon_flame" } })
deed("level_100", "journey", "legendary", "level", 100, { after = "level_75", reward = { title = "kr_summit" } })
deed("story_1", "journey", "bronze", "mainDone", chapterEnd(1), { reward = { title = "kr_frostmarked" } })
deed("story_2", "journey", "silver", "mainDone", chapterEnd(2), { after = "story_1", reward = { title = "kr_heir" } })
deed(
	"story_3",
	"journey",
	"silver",
	"mainDone",
	chapterEnd(3),
	{ after = "story_2", reward = { title = "kr_coldfire" } }
)
deed(
	"story_4",
	"journey",
	"gold",
	"mainDone",
	chapterEnd(4),
	{ after = "story_3", reward = { title = "kr_winterborn" } }
)
deed(
	"story_5",
	"journey",
	"legendary",
	"mainDone",
	chapterEnd(5),
	{ after = "story_4", reward = { title = "kr_springherald" } }
)
deed("side_25", "journey", "bronze", "sideDone", 25, { reward = { cosmetic = "emote_kneel" } })
deed("side_60", "journey", "silver", "sideDone", 60, { after = "side_25", reward = { title = "kr_peoplefriend" } })
deed("side_100", "journey", "gold", "sideDone", 100, { after = "side_60", reward = { title = "kr_kindsoul" } })
deed("contract_25", "journey", "bronze", "contracts", 25, { reward = { title = "kr_sworn" } })
deed("contract_99", "journey", "gold", "contracts", 99, { after = "contract_25", reward = { title = "kr_unerring" } })
deed("collector_5", "journey", "silver", "earnedCosmetics", 5, { reward = { title = "kr_collector" } })
deed(
	"collector_15",
	"journey",
	"gold",
	"earnedCosmetics",
	15,
	{ after = "collector_5", reward = { title = "kr_trophykeeper" } }
)
deed("party_10", "journey", "silver", "fullParty", 10, { reward = { title = "kr_companion" } })
deed("party_50", "journey", "gold", "fullParty", 50, { after = "party_10", reward = { title = "kr_partyrock" } })
deed("bloodmoon_1", "journey", "bronze", "bloodMoon", 1, { reward = { title = "kr_bathedred" } })
deed("bloodmoon_5", "journey", "silver", "bloodMoon", 5, { after = "bloodmoon_1", reward = { title = "kr_wolfhour" } })
deed(
	"bloodmoon_15",
	"journey",
	"gold",
	"bloodMoon",
	15,
	{ after = "bloodmoon_5", reward = { title = "kr_moonexecutioner" } }
)
deed("invasion_5", "journey", "bronze", "invasions", 5, { reward = { cosmetic = "emote_dance3" } })
deed(
	"invasion_25",
	"journey",
	"silver",
	"invasions",
	25,
	{ after = "invasion_5", reward = { title = "kr_livingwall" } }
)
deed("invasion_75", "journey", "gold", "invasions", 75, { after = "invasion_25", reward = { title = "kr_bulwark" } })
deed(
	"inv_flawless",
	"journey",
	"gold",
	"feats",
	1,
	{ key = "inv_flawless", feat = true, reward = { title = "kr_fortress" } }
)
-- owner 2026-12-15 (powtarzalne, merged into the Chronicle): the account's series of days (Logic/DayStreak,
-- Data/Quests/Daily.STREAK_MILESTONES 7/14/30/60); ids and rewards kept from the notice board thread
deed("streak7", "journey", "silver", "dayStreak", 7, { reward = { title = "ach_steadfast" } })
deed("streak14", "journey", "silver", "dayStreak", 14, { after = "streak7", reward = { cosmetic = "frame_streak" } })
deed("streak30", "journey", "gold", "dayStreak", 30, { after = "streak14", reward = { cosmetic = "levelup_streak" } })
deed("streak60", "journey", "legendary", "dayStreak", 60, { after = "streak30", reward = { title = "ach_unbroken" } })

-- Glory milestones (every GLORY_STEP): looks and titles only, never power, never Dragon Shards.
local GLORY: { Milestone } = {}
for _, m in
	{
		{ glory = 250, reward = { cosmetic = "frame_bronze" } },
		{ glory = 500, reward = { cosmetic = "trail_spark" } },
		{ glory = 750, reward = { cosmetic = "emote_dance2" } },
		{ glory = 1000, reward = { title = "kr_chronicler" } },
		{ glory = 1250, reward = { cosmetic = "frame_silver" } },
		{ glory = 1500, reward = { cosmetic = "levelup_radiance" } },
		{ glory = 1750, reward = { cosmetic = "frame_runic" } },
		{ glory = 2000, reward = { cosmetic = "trail_mist" } },
		{ glory = 2250, reward = { cosmetic = "levelup_runes" } },
		{ glory = 2500, reward = { cosmetic = "frame_thorns" } },
		{ glory = 2750, reward = { cosmetic = "aura_frost" } },
		{ glory = 3000, reward = { title = "kr_livinglegend" } },
		{ glory = 3250, reward = { cosmetic = "weapon_holy" } },
		{ glory = 3500, reward = { cosmetic = "aura_gold" } },
		{ glory = 3750, reward = { cosmetic = "frame_royal" } },
	} :: { { glory: number, reward: Reward } }
do
	assert(m.glory % GLORY_STEP == 0, `Achievements: glory milestone {m.glory} off the step`)
	table.insert(GLORY, { id = `glory_{m.glory}`, glory = m.glory, reward = m.reward })
end

local byId: { [string]: AchDef } = {}
local byCounter: { [string]: { AchDef } } = {}
local byCategory: { [string]: { AchDef } } = {}
for _, def in list do
	assert(byId[def.id] == nil, `Achievements: duplicate id {def.id}`)
	assert(COUNTERS[def.counter] ~= nil, `Achievements: unknown counter {def.counter} of {def.id}`)
	byId[def.id] = def
	local forCounter = byCounter[def.counter]
	if not forCounter then
		forCounter = {}
		byCounter[def.counter] = forCounter
	end
	table.insert(forCounter, def)
	local forCat = byCategory[def.cat]
	if not forCat then
		forCat = {}
		byCategory[def.cat] = forCat
	end
	table.insert(forCat, def)
end
local milestoneById: { [string]: Milestone } = {}
for _, m in GLORY do
	milestoneById[m.id] = m
end

return table.freeze({
	CATEGORIES = table.freeze(CATEGORIES),
	RANK_ORDER = table.freeze(RANK_ORDER),
	RANKS = table.freeze(RANKS),
	GLORY_STEP = GLORY_STEP,
	GLORY = GLORY,
	COUNTERS = table.freeze(COUNTERS),
	FULL_PARTY = FULL_PARTY,
	FEATS = FEATS,
	list = list,
	byId = byId,
	byCounter = byCounter,
	get = function(id: string): AchDef?
		return byId[id]
	end,
	milestone = function(id: string): Milestone?
		return milestoneById[id]
	end,
	forCategory = function(cat: string): { AchDef }
		return byCategory[cat] or {}
	end,
})
