--!strict
-- Character titles (S16): shown above the name on the nameplate. Each one unlocks from a milestone the
-- character data already tracks. Names: title.<id> (Localization). Order = display order inside a rarity group of the
-- catalog (Logic/Titles.catalog).
-- S59 (ROZWOJ 3.1, 16.7): path titles have the id path_<pathId> (= PathDef.titleId), the name key title.path_<pathId>
-- and req = { kind = "mainPath", path = "<pathId>" }; a class session adds them together with its PathDef, at the
-- end of the list, e.g. id path_healer, req { kind = "mainPath", path = "healer" }, rarity "common". Unpublished
-- paths hide them on the wiki (tools/WikiData/Visibility).
-- powroty/tytuly 2026-12-15 (audit "osiagniecia" §d): every title has a `rarity` ("common" | "rare" | "epic" |
-- "legendary"); its colour comes from Data/UiPalette.titleRarity (no own hex any more; `color` is derived here so
-- every reader keeps working). Legendary is drawn as "◆ Name ◆" (Logic/Titles.decorate). Titles bought with premium
-- currency or a subscription carry `bought = true` and are at most "rare" (tests/titles.spec). `source` overrides the
-- catalog's "where from" line (Localization key + args; an arg "@key" is a Localization key itself), `secret` hides
-- the name and source of a locked title in the catalog. New systems add their titles in their own block at the end
-- of the list, with rarity (and source when the default of their req.kind says too little).

local Main = require("./Quests/Main")
local Side = require("./Quests/Side")
local UiPalette = require("./UiPalette")

export type Requirement =
	{ kind: "level", value: number }
	| { kind: "pvpKills", value: number }
	| { kind: "duelsWon", value: number }
	| { kind: "mainDone", value: number }
	-- S59: unlocked while the active set's main path is this path id; drzewka 2.0: `branch` = also the main branch of
	-- that direction (Logic/Paths.branchOf, the branch id inside the direction)
	| { kind: "mainPath", path: string, branch: string? }
	-- S121: shown while the account has VIP (MonetizationService.HasVip); needs the context argument of Logic/Titles
	| { kind: "vip" }
	-- S123: owned cosmetic of kind title; the account owns it, every character may show it (needs the context argument
	-- of Logic/Titles with `owned`)
	| { kind: "cosmetic", id: string }
	-- S125: unlocked while character.timedTitles[id] is in the future (rankings, events); granted by
	-- TitleService.GrantTimed or a mail parcel (Logic/Mail `timedTitle`)
	| { kind: "timed" }
	-- S128: earned once in any finished arena season at this tier; character.arena.titles[tier] = season id
	-- (Logic/Titles)
	| { kind: "arenaSeason", tier: string }
	-- S151: the achievement `id` is done (Data/Achievements; a character achievement in character.ach.done, an account one
	-- in the context's `ach`, so every character of the account shows an account achievement's title)
	| { kind: "achievement", id: string }
	-- Q-poboczne (2026-12-15): every quest of the side arc `arc` is done (character.quests.side.done); `said` = only with
	-- (`is`) or without (`isNot`) this answer saved for that quest (character.quests.said: the flagship's two endings)
	| { kind: "sideArc", arc: string, said: SaidReq? }
	-- Q-poboczne: every side arc of the region `region` (Data/Quests/Side.REGIONS) is done
	| { kind: "sideRegion", region: string }
	-- powroty/bestiariusz: every entry of the bestiary region mastered (nil region: every region; Logic/Titles)
	| { kind: "bestiary", region: string? }
	-- owner 2026-12-16 (lowienie-R02): every species of the fishing spot caught (Logic/FishAtlas)
	| { kind: "fishAtlas", spot: string }

-- Q-poboczne: an answer saved for a quest (`is`) or any other / none (`isNot`)
export type SaidReq = { quest: string, is: string?, isNot: string? }

-- powroty/tytuly 2026-12-15: the four title rarities, lowest first (RARITIES)
export type Rarity = "common" | "rare" | "epic" | "legendary"

-- The "where from" line of the catalog: a Localization key and its arguments (an argument "@key" is a key itself).
export type Source = { key: string, args: { [string]: any }? }

-- What a title entry in the list below holds.
export type TitleSpec = {
	id: string,
	nameKey: string,
	req: Requirement,
	rarity: Rarity,
	bought: boolean?, -- premium currency / subscription / paid track: at most "rare", marked in the catalog
	source: Source?, -- the catalog's "where from" line (default: by req.kind, Logic/Titles.sourceOf)
	secret: boolean?, -- a locked secret title shows "???" in the catalog
	-- merge powroty/kronika: no longer earned (its achievement is gone); kept by whoever has it, hidden in the catalog
	-- while locked
	legacy: boolean?,
	wiki: boolean?, -- S105: false = left out of the wiki (tools/WikiData/Visibility) until published
	-- S128: the name key has a {season} placeholder filled from character.arena.titles[tier] (Titles.argsOf); the
	-- key "<nameKey>.plain" is the name without it
	seasonArg: boolean?,
}

export type TitleDef = {
	id: string,
	nameKey: string,
	req: Requirement,
	rarity: Rarity,
	color: string, -- derived: Data/UiPalette.titleRarity[rarity] (how the title is drawn)
	bought: boolean?,
	source: Source?,
	secret: boolean?,
	legacy: boolean?,
	wiki: boolean?,
	seasonArg: boolean?,
}

local RARITIES: { Rarity } = { "common", "rare", "epic", "legendary" }
local RANK: { [string]: number } = { common = 1, rare = 2, epic = 3, legendary = 4 }

local specs: { TitleSpec } = {
	{ id = "wanderer", nameKey = "title.wanderer", req = { kind = "level", value = 10 }, rarity = "common" },
	{ id = "adventurer", nameKey = "title.adventurer", req = { kind = "level", value = 25 }, rarity = "common" },
	{ id = "veteran", nameKey = "title.veteran", req = { kind = "level", value = 50 }, rarity = "rare" },
	{ id = "champion", nameKey = "title.champion", req = { kind = "level", value = 75 }, rarity = "epic" },
	{ id = "legend", nameKey = "title.legend", req = { kind = "level", value = 100 }, rarity = "legendary" },
	-- S102: story titles follow the quest positions (Main.indexOf), so story insertions never move their meaning
	{
		id = "sentinel",
		nameKey = "title.sentinel",
		req = { kind = "mainDone", value = Main.indexOf.herbs },
		rarity = "common",
	},
	{
		id = "dragonbane",
		nameKey = "title.dragonbane",
		req = { kind = "mainDone", value = Main.indexOf.vaelgrath },
		rarity = "epic",
	},
	-- S105: the end of the story (the Thorn of Vael in the Heart of Winter and the first spring)
	{
		id = "thornbearer",
		nameKey = "title.thornbearer",
		req = { kind = "mainDone", value = Main.indexOf.firstSpring },
		rarity = "legendary",
	},
	-- Q-fabula (2026-12-15): level 100 after the story (the quest endAndBeginning)
	{
		id = "springwarden",
		nameKey = "title.springwarden",
		req = { kind = "mainDone", value = Main.indexOf.endAndBeginning },
		rarity = "legendary",
	},
	{ id = "duelist", nameKey = "title.duelist", req = { kind = "duelsWon", value = 10 }, rarity = "common" },
	{ id = "gladiator", nameKey = "title.gladiator", req = { kind = "duelsWon", value = 50 }, rarity = "rare" },
	{ id = "bloodied", nameKey = "title.bloodied", req = { kind = "pvpKills", value = 10 }, rarity = "common" },
	{ id = "warlord", nameKey = "title.warlord", req = { kind = "pvpKills", value = 100 }, rarity = "rare" },
	-- S71: Cleric paths
	{
		id = "path_healer",
		nameKey = "title.path_healer",
		req = { kind = "mainPath", path = "healer" },
		rarity = "common",
	},
	{
		id = "path_fortune",
		nameKey = "title.path_fortune",
		req = { kind = "mainPath", path = "fortune" },
		rarity = "common",
	},
	{
		id = "path_slayer", -- drzewka 2.0: the Inquisitor became the Slayer
		nameKey = "title.path_slayer",
		req = { kind = "mainPath", path = "slayer" },
		rarity = "common",
	},
	-- S75: Warrior paths
	{
		id = "path_guardian",
		nameKey = "title.path_guardian",
		req = { kind = "mainPath", path = "guardian" },
		rarity = "common",
	},
	{
		id = "path_berserker",
		nameKey = "title.path_berserker",
		req = { kind = "mainPath", path = "berserker" },
		rarity = "common",
	},
	-- drzewka 2.0 (2026-12-15): the Standard-Bearer is the Guardian's Banner branch; the title follows it
	{
		id = "path_standard",
		nameKey = "title.path_standard",
		req = { kind = "mainPath", path = "guardian", branch = "standard" },
		rarity = "common",
	},
	{
		id = "path_champion",
		nameKey = "title.path_champion",
		req = { kind = "mainPath", path = "champion" },
		rarity = "common",
	},
	-- S78: Hunter paths
	{
		id = "path_marksman",
		nameKey = "title.path_marksman",
		req = { kind = "mainPath", path = "marksman" },
		rarity = "common",
	},
	{
		id = "path_trapper",
		nameKey = "title.path_trapper",
		req = { kind = "mainPath", path = "trapper" },
		rarity = "common",
	},
	{
		id = "path_scout",
		nameKey = "title.path_scout",
		req = { kind = "mainPath", path = "scout" },
		rarity = "common",
	},
	-- S81: Mage paths
	{
		id = "path_destroyer",
		nameKey = "title.path_destroyer",
		req = { kind = "mainPath", path = "destroyer" },
		rarity = "common",
	},
	{
		id = "path_arcanist",
		nameKey = "title.path_arcanist",
		req = { kind = "mainPath", path = "arcanist" },
		rarity = "common",
	},
	-- drzewka 2.0: the Mage's third direction (Data/Paths/MageTree)
	{
		id = "path_runist",
		nameKey = "title.path_runist",
		req = { kind = "mainPath", path = "runist" },
		rarity = "common",
	},
	-- S121: published on the wiki together with the VIP article (S131)
	{ id = "vip", nameKey = "title.vip", req = { kind = "vip" }, rarity = "rare", bought = true },
	-- S123 (DESIGN-17 §4): bought titles (Data/Cosmetics kind "title"); names unlike the ranking and arena titles of
	-- S124-S130, so a purchase never poses as an achievement. Kept out of titles.json (cosmetics.json lists them).
	{
		id = "pilgrim",
		nameKey = "title.pilgrim",
		req = { kind = "cosmetic", id = "title_pilgrim" },
		rarity = "common",
		bought = true,
	},
	{
		id = "lorekeeper",
		nameKey = "title.lorekeeper",
		req = { kind = "cosmetic", id = "title_lorekeeper" },
		rarity = "common",
		bought = true,
	},
	{
		id = "oathbound",
		nameKey = "title.oathbound",
		req = { kind = "cosmetic", id = "title_oathbound" },
		rarity = "rare",
		bought = true,
	},
	{
		id = "nightwatch",
		nameKey = "title.nightwatch",
		req = { kind = "cosmetic", id = "title_nightwatch" },
		rarity = "rare",
		bought = true,
	},
	{
		id = "highborn",
		nameKey = "title.highborn",
		req = { kind = "cosmetic", id = "title_highborn" },
		rarity = "rare",
		bought = true,
	},
	-- S125 (DESIGN-17 §5): the top 3 of each weekly EXP bracket, 7 days; published on the wiki with the Rankings article
	-- (S131). S129 / S130 add their timed titles here.
	{
		id = "weekly_diligent",
		nameKey = "title.weekly_diligent",
		req = { kind = "timed" },
		rarity = "epic",
		source = { key = "title.src.weekly" },
	},
	-- 2026-12-15 (audyt-spolecznosc, skarbiec P4): one of the 3 biggest givers of a guild's bank in a week, 7 days
	-- (mail `timedTitle`, GuildService). Cosmetic only.
	{
		id = "guild_patron",
		nameKey = "title.guild_patron",
		req = { kind = "timed" },
		rarity = "epic",
	},
	-- S129 (DESIGN-17 §7): the top 100 of a Blood Moon region, 7 days from the end of the event (mail `timedTitle`);
	-- not "bloodied" (10 PvP kills). Published on the wiki with the Blood Moon article (S131).
	{
		id = "bloodmoon",
		nameKey = "title.bloodmoon",
		req = { kind = "timed" },
		rarity = "rare",
		source = { key = "title.src.bloodmoon" },
	},
	-- S130 (DESIGN-17 §8): the Champion of Vaelthorn, the winner of a Champion's Tournament bracket, 7 days from the
	-- mail (`timedTitle`); not "champion" (level 75). Published on the wiki with the tournament article (S131).
	{
		id = "tourney_champion",
		nameKey = "title.tourney_champion",
		req = { kind = "timed" },
		rarity = "epic",
		source = { key = "title.src.tourney" },
	},
	-- S128 (DESIGN-17 §6): arena titles, published on the wiki with the arena article (S131). Bought with Arena Tokens
	-- (Data/Cosmetics kind "title", obtain.arena = "shop"; kept out of titles.json like every bought title, their
	-- cosmetics are in cosmetics.json since S131):
	{
		id = "ironwill",
		nameKey = "title.ironwill",
		req = { kind = "cosmetic", id = "title_ironwill" },
		rarity = "common",
		source = { key = "title.src.arenaShop" },
	},
	{
		id = "sandveteran",
		nameKey = "title.sandveteran",
		req = { kind = "cosmetic", id = "title_sandveteran" },
		rarity = "rare",
		source = { key = "title.src.arenaShop" },
	},
	-- S134k (DESIGN-15 §3.3): the hunting contracts' titles (Data/Cosmetics kind "title"): bought with Hunter's Marks at
	-- the Huntmaster (obtain.hunt) and the reward of the 99th contract
	{
		id = "bountyhunter",
		nameKey = "title.bountyhunter",
		req = { kind = "cosmetic", id = "title_bountyhunter" },
		rarity = "common",
		source = { key = "title.src.huntShop" },
	},
	{
		id = "huntlord",
		nameKey = "title.huntlord",
		req = { kind = "cosmetic", id = "title_huntlord" },
		rarity = "epic",
		source = { key = "title.src.contract99" },
	},
	-- the season titles of each tier (Data/Arena.SEASON_REWARDS), carrying the season of the latest one
	{
		id = "arena_bronze",
		nameKey = "title.arena_bronze",
		req = { kind = "arenaSeason", tier = "bronze" },
		rarity = "common",
		seasonArg = true,
	},
	{
		id = "arena_silver",
		nameKey = "title.arena_silver",
		req = { kind = "arenaSeason", tier = "silver" },
		rarity = "rare",
		seasonArg = true,
	},
	{
		id = "arena_gold",
		nameKey = "title.arena_gold",
		req = { kind = "arenaSeason", tier = "gold" },
		rarity = "rare",
		seasonArg = true,
	},
	{
		id = "arena_diamond",
		nameKey = "title.arena_diamond",
		req = { kind = "arenaSeason", tier = "diamond" },
		rarity = "epic",
		seasonArg = true,
	},
	{
		id = "arena_master",
		nameKey = "title.arena_master",
		req = { kind = "arenaSeason", tier = "master" },
		rarity = "legendary",
		seasonArg = true,
	},
	-- S152 (docs/DESIGN.md §21b): season pass 1 titles, cosmetics with obtain.season (the free track's tier 40 and a
	-- premium tier); off the wiki with their cosmetics until S152b
	{
		id = "s1_veteran",
		nameKey = "title.s1_veteran",
		req = { kind = "cosmetic", id = "title_s1_veteran" },
		rarity = "rare",
		source = { key = "title.src.seasonFree" },
	},
	{
		id = "s1_frostwarden",
		nameKey = "title.s1_frostwarden",
		req = { kind = "cosmetic", id = "title_s1_frostwarden" },
		rarity = "rare",
		bought = true,
		source = { key = "title.src.seasonPremium" },
	},
	-- S151 (docs/DESIGN.md §20b): achievement titles (Data/Achievements reward.title); on the wiki since WIKI-3
	-- (2026-10-21: the owner wants the full information; the wiki's TitleTable names the achievement)
	-- owner 2026-12-15: the series of days (Data/Achievements streak7 / streak60)
	{
		id = "ach_steadfast",
		nameKey = "title.ach_steadfast",
		req = { kind = "achievement", id = "streak7" },
		rarity = "rare",
	},
	{
		id = "ach_unbroken",
		nameKey = "title.ach_unbroken",
		req = { kind = "achievement", id = "streak60" },
		rarity = "legendary",
	},
	{
		id = "ach_butcher",
		nameKey = "title.ach_butcher",
		req = { kind = "achievement", id = "slayer4" },
		rarity = "epic",
	},
	{
		id = "ach_elusive",
		nameKey = "title.ach_elusive",
		req = { kind = "achievement", id = "dodge3" },
		rarity = "epic",
	},
	{
		id = "ach_fourslayer",
		nameKey = "title.ach_fourslayer",
		req = { kind = "achievement", id = "bossAll" },
		rarity = "epic",
	},
	{
		id = "ach_ancestorbane",
		nameKey = "title.ach_ancestorbane",
		req = { kind = "achievement", id = "worldBoss1" },
		rarity = "epic",
	},
	-- audit lochy 2026-12-15: mastery feats of Azgor and Vaelgrath (Logic/BossFeats)
	{
		id = "ach_coolhead",
		nameKey = "title.ach_coolhead",
		req = { kind = "achievement", id = "feat_az_coolhead" },
		rarity = "epic",
	},
	{
		id = "ach_hearthkeeper",
		nameKey = "title.ach_hearthkeeper",
		req = { kind = "achievement", id = "feat_vg_warm" },
		rarity = "epic",
	},
	{
		id = "ach_frostbreaker",
		nameKey = "title.ach_frostbreaker",
		req = { kind = "achievement", id = "feat_vg_zero" },
		rarity = "epic",
	},
	{
		id = "ach_dragonsbane",
		nameKey = "title.ach_dragonsbane",
		req = { kind = "achievement", id = "feat_vg_swift" },
		rarity = "epic",
	},
	{
		id = "ach_cartographer",
		nameKey = "title.ach_cartographer",
		req = { kind = "achievement", id = "maps2" },
		rarity = "rare",
	},
	{
		id = "ach_lairtracker",
		nameKey = "title.ach_lairtracker",
		req = { kind = "achievement", id = "lairs2" },
		rarity = "rare",
	},
	{
		id = "ach_forgemaster",
		nameKey = "title.ach_forgemaster",
		req = { kind = "achievement", id = "upgrade9" },
		rarity = "epic",
	},
	-- S151c: a complete region of the bestiary (every entry at its last tier, Data/Bestiary). Merge of powroty/kronika
	-- with powroty/bestiariusz: legacy, no goal any more (the region's title is best_<region> below); whoever earned the
	-- S151 achievement keeps it (character.ach.done), nobody else sees it in the catalog
	{
		id = "ach_lore_meadows",
		nameKey = "title.ach_lore_meadows",
		req = { kind = "achievement", id = "bestiary_meadows" },
		rarity = "legendary",
		legacy = true,
		wiki = false,
		source = { key = "title.src.legacy" },
	},
	{
		id = "ach_lore_duskwood",
		nameKey = "title.ach_lore_duskwood",
		req = { kind = "achievement", id = "bestiary_duskwood" },
		rarity = "legendary",
		legacy = true,
		wiki = false,
		source = { key = "title.src.legacy" },
	},
	{
		id = "ach_lore_ashen",
		nameKey = "title.ach_lore_ashen",
		req = { kind = "achievement", id = "bestiary_ashen" },
		rarity = "legendary",
		legacy = true,
		wiki = false,
		source = { key = "title.src.legacy" },
	},
	{
		id = "ach_lore_frostpeak",
		nameKey = "title.ach_lore_frostpeak",
		req = { kind = "achievement", id = "bestiary_frostpeak" },
		rarity = "legendary",
		legacy = true,
		wiki = false,
		source = { key = "title.src.legacy" },
	},
	-- S155: the tutorial reward at level 5 (Data/Tutorial.REWARD.title, a cosmetic with obtain.tutorial)
	{
		id = "firststeps",
		nameKey = "title.firststeps",
		req = { kind = "cosmetic", id = "title_firststeps" },
		rarity = "common",
		source = { key = "title.src.tutorial" },
	},
	-- Bestiariusz (powroty/bestiariusz 2026-12-15): a region's bestiary mastered (every monster and boss of it at the
	-- master tier, Data/Bestiary), and the whole book; earned by play only, never bought
	{
		id = "best_meadows",
		nameKey = "title.best_meadows",
		req = { kind = "bestiary", region = "meadows" },
		rarity = "rare",
	},
	{
		id = "best_duskwood",
		nameKey = "title.best_duskwood",
		req = { kind = "bestiary", region = "duskwood" },
		rarity = "rare",
	},
	{
		id = "best_ashen",
		nameKey = "title.best_ashen",
		req = { kind = "bestiary", region = "ashen" },
		rarity = "epic",
	},
	{
		id = "best_frostpeak",
		nameKey = "title.best_frostpeak",
		req = { kind = "bestiary", region = "frostpeak" },
		rarity = "epic",
	},
	{
		id = "best_all",
		nameKey = "title.best_all",
		req = { kind = "bestiary" },
		rarity = "legendary",
	},
	-- owner 2026-12-16 (lowienie-R02): the Fish Atlas's spot titles (Data/FishAtlas.TITLES)
	{
		id = "atlas_meadows",
		nameKey = "title.atlas_meadows",
		req = { kind = "fishAtlas", spot = "meadows" },
		rarity = "common",
	},
	{
		id = "atlas_coast_bay",
		nameKey = "title.atlas_coast_bay",
		req = { kind = "fishAtlas", spot = "coast_bay" },
		rarity = "common",
	},
	{
		id = "atlas_coast_deep",
		nameKey = "title.atlas_coast_deep",
		req = { kind = "fishAtlas", spot = "coast_deep" },
		rarity = "rare",
	},
	{
		id = "atlas_duskwood",
		nameKey = "title.atlas_duskwood",
		req = { kind = "fishAtlas", spot = "duskwood" },
		rarity = "rare",
	},
	{
		id = "atlas_ashen",
		nameKey = "title.atlas_ashen",
		req = { kind = "fishAtlas", spot = "ashen" },
		rarity = "epic",
	},
	{
		id = "atlas_frostpeak",
		nameKey = "title.atlas_frostpeak",
		req = { kind = "fishAtlas", spot = "frostpeak" },
		rarity = "epic",
	},
	-- powroty/logowanie 2026-12-15: field 14 of the Wanderer's Calendar (Data/LoginReward.milestones)
	{
		id = "faithful",
		nameKey = "title.faithful",
		req = { kind = "cosmetic", id = "title_faithful" },
		rarity = "rare",
	},
	-- powroty/przepustka 2026-12-15 ("Przepustka 2.0", Data/Seasons): season pass titles, cosmetics with obtain.season
	{
		id = "s1_icebound",
		nameKey = "title.s1_icebound",
		req = { kind = "cosmetic", id = "title_s1_icebound" },
		rarity = "epic",
	},
	{
		id = "s2_tracker",
		nameKey = "title.s2_tracker",
		req = { kind = "cosmetic", id = "title_s2_tracker" },
		rarity = "rare",
	},
	{
		id = "s2_veteran",
		nameKey = "title.s2_veteran",
		req = { kind = "cosmetic", id = "title_s2_veteran" },
		rarity = "epic",
	},
	{
		id = "s2_moonhunter",
		nameKey = "title.s2_moonhunter",
		req = { kind = "cosmetic", id = "title_s2_moonhunter" },
		rarity = "rare",
	},
	{
		id = "s2_nightwarden",
		nameKey = "title.s2_nightwarden",
		req = { kind = "cosmetic", id = "title_s2_nightwarden" },
		rarity = "epic",
	},
	{
		id = "s2_packleader",
		nameKey = "title.s2_packleader",
		req = { kind = "cosmetic", id = "title_s2_packleader" },
		rarity = "epic",
	},
	{
		id = "s2_alpha",
		nameKey = "title.s2_alpha",
		req = { kind = "cosmetic", id = "title_s2_alpha" },
		rarity = "legendary",
	},
	-- powroty/rankingi 2026-12-15: the weekly ranking's top 10% ("Czołówka", 7 days from the next Monday, given by
	-- LeaderboardService when the account plays; Data/Leaderboards.WEEK_REWARDS.topTitle)
	{
		id = "weekly_top",
		nameKey = "title.weekly_top",
		req = { kind = "timed" },
		rarity = "rare",
	},
	-- powroty/kronika 2026-12-15: Kronika Czynów (Data/Achievements deeds and Glory milestones; rarity from the deed's rank)
	{
		id = "kr_wildterror",
		nameKey = "title.kr_wildterror",
		req = { kind = "achievement", id = "kills_10k" },
		rarity = "rare",
	},
	{
		id = "kr_elitebreaker",
		nameKey = "title.kr_elitebreaker",
		req = { kind = "achievement", id = "elite_500" },
		rarity = "rare",
	},
	{
		id = "kr_elitebane",
		nameKey = "title.kr_elitebane",
		req = { kind = "achievement", id = "elite2_100" },
		rarity = "rare",
	},
	{
		id = "kr_oneinthousand",
		nameKey = "title.kr_oneinthousand",
		req = { kind = "achievement", id = "elite2_300" },
		rarity = "epic",
	},
	{
		id = "kr_bladedancer",
		nameKey = "title.kr_bladedancer",
		req = { kind = "achievement", id = "dodge_300" },
		rarity = "rare",
	},
	{
		id = "kr_manhunter",
		nameKey = "title.kr_manhunter",
		req = { kind = "achievement", id = "pvp_100" },
		rarity = "rare",
	},
	{
		id = "kr_roadscourge",
		nameKey = "title.kr_roadscourge",
		req = { kind = "achievement", id = "pvp_500" },
		rarity = "epic",
	},
	{
		id = "kr_firstblade",
		nameKey = "title.kr_firstblade",
		req = { kind = "achievement", id = "duel_50" },
		rarity = "rare",
	},
	{
		id = "kr_crowdfavourite",
		nameKey = "title.kr_crowdfavourite",
		req = { kind = "achievement", id = "arena_25" },
		rarity = "rare",
	},
	{
		id = "kr_sandlord",
		nameKey = "title.kr_sandlord",
		req = { kind = "achievement", id = "arena_200" },
		rarity = "epic",
	},
	{
		id = "kr_lonewolf",
		nameKey = "title.kr_lonewolf",
		req = { kind = "achievement", id = "e2_solo" },
		rarity = "rare",
	},
	{
		id = "kr_swiftverdict",
		nameKey = "title.kr_swiftverdict",
		req = { kind = "achievement", id = "e2_swift" },
		rarity = "epic",
	},
	{
		id = "kr_professional",
		nameKey = "title.kr_professional",
		req = { kind = "achievement", id = "e2_clean_25" },
		rarity = "rare",
	},
	{
		id = "kr_cleanblade",
		nameKey = "title.kr_cleanblade",
		req = { kind = "achievement", id = "e2_clean_100" },
		rarity = "epic",
	},
	{
		id = "kr_everrising",
		nameKey = "title.kr_everrising",
		req = { kind = "achievement", id = "stubborn" },
		rarity = "rare",
	},
	{
		id = "kr_lightning",
		nameKey = "title.kr_lightning",
		req = { kind = "achievement", id = "e2_flash" },
		rarity = "epic",
	},
	{
		id = "kr_phoenix",
		nameKey = "title.kr_phoenix",
		req = { kind = "achievement", id = "phoenix" },
		rarity = "rare",
	},
	{
		id = "kr_morvanedusk",
		nameKey = "title.kr_morvanedusk",
		req = { kind = "achievement", id = "boss_morvane" },
		rarity = "rare",
	},
	{
		id = "kr_emberquencher",
		nameKey = "title.kr_emberquencher",
		req = { kind = "achievement", id = "boss_azgor" },
		rarity = "rare",
	},
	{
		id = "kr_dungeonbane",
		nameKey = "title.kr_dungeonbane",
		req = { kind = "achievement", id = "bosskills_100" },
		rarity = "rare",
	},
	{
		id = "kr_lordbelow",
		nameKey = "title.kr_lordbelow",
		req = { kind = "achievement", id = "bosskills_300" },
		rarity = "epic",
	},
	{
		id = "kr_icevigil",
		nameKey = "title.kr_icevigil",
		req = { kind = "achievement", id = "wb_10" },
		rarity = "epic",
	},
	{
		id = "kr_deepdelver",
		nameKey = "title.kr_deepdelver",
		req = { kind = "achievement", id = "caves_all" },
		rarity = "epic",
	},
	{
		id = "kr_bloodhound",
		nameKey = "title.kr_bloodhound",
		req = { kind = "achievement", id = "lairs_6" },
		rarity = "rare",
	},
	{
		id = "kr_nolosses",
		nameKey = "title.kr_nolosses",
		req = { kind = "achievement", id = "flawless_grimrok" },
		rarity = "rare",
	},
	{
		id = "kr_woodlight",
		nameKey = "title.kr_woodlight",
		req = { kind = "achievement", id = "flawless_morvane" },
		rarity = "epic",
	},
	{
		id = "kr_fireproof",
		nameKey = "title.kr_fireproof",
		req = { kind = "achievement", id = "flawless_azgor" },
		rarity = "epic",
	},
	{
		id = "kr_dragonshield",
		nameKey = "title.kr_dragonshield",
		req = { kind = "achievement", id = "flawless_vaelgrath" },
		rarity = "legendary",
	},
	{
		id = "kr_swift",
		nameKey = "title.kr_swift",
		req = { kind = "achievement", id = "swift_grimrok" },
		rarity = "rare",
	},
	{
		id = "kr_shadowrunner",
		nameKey = "title.kr_shadowrunner",
		req = { kind = "achievement", id = "swift_morvane" },
		rarity = "epic",
	},
	{
		id = "kr_dragonstorm",
		nameKey = "title.kr_dragonstorm",
		req = { kind = "achievement", id = "swift_vaelgrath" },
		rarity = "legendary",
	},
	{
		id = "kr_mountainalone",
		nameKey = "title.kr_mountainalone",
		req = { kind = "achievement", id = "solo_grimrok" },
		rarity = "legendary",
	},
	{
		id = "kr_fellowship",
		nameKey = "title.kr_fellowship",
		req = { kind = "achievement", id = "five_flawless" },
		rarity = "epic",
	},
	{
		id = "kr_spearhead",
		nameKey = "title.kr_spearhead",
		req = { kind = "achievement", id = "carry" },
		rarity = "rare",
	},
	{
		id = "kr_immaculate",
		nameKey = "title.kr_immaculate",
		req = { kind = "achievement", id = "flawless_count" },
		rarity = "epic",
	},
	{
		id = "kr_frostcrown",
		nameKey = "title.kr_frostcrown",
		req = { kind = "achievement", id = "wb_top" },
		rarity = "legendary",
	},
	{
		id = "kr_laststand",
		nameKey = "title.kr_laststand",
		req = { kind = "achievement", id = "laststand" },
		rarity = "epic",
	},
	{
		id = "kr_journeyman",
		nameKey = "title.kr_journeyman",
		req = { kind = "achievement", id = "craft_100" },
		rarity = "rare",
	},
	{
		id = "kr_goldenanvil",
		nameKey = "title.kr_goldenanvil",
		req = { kind = "achievement", id = "craft_300" },
		rarity = "epic",
	},
	{
		id = "kr_steadyhand",
		nameKey = "title.kr_steadyhand",
		req = { kind = "achievement", id = "up7_10" },
		rarity = "rare",
	},
	{
		id = "kr_wonderforge",
		nameKey = "title.kr_wonderforge",
		req = { kind = "achievement", id = "up9_5" },
		rarity = "legendary",
	},
	{
		id = "kr_salvager",
		nameKey = "title.kr_salvager",
		req = { kind = "achievement", id = "dism_500" },
		rarity = "rare",
	},
	{
		id = "kr_fatebender",
		nameKey = "title.kr_fatebender",
		req = { kind = "achievement", id = "reroll_100" },
		rarity = "rare",
	},
	{
		id = "kr_alchemist",
		nameKey = "title.kr_alchemist",
		req = { kind = "achievement", id = "brew_250" },
		rarity = "rare",
	},
	{
		id = "kr_forager",
		nameKey = "title.kr_forager",
		req = { kind = "achievement", id = "gather_1k" },
		rarity = "rare",
	},
	{
		id = "kr_angler",
		nameKey = "title.kr_angler",
		req = { kind = "achievement", id = "fish_250" },
		rarity = "rare",
	},
	{
		id = "kr_riverking",
		nameKey = "title.kr_riverking",
		req = { kind = "achievement", id = "fish_750" },
		rarity = "epic",
	},
	{
		id = "kr_osprey",
		nameKey = "title.kr_osprey",
		req = { kind = "achievement", id = "fish_all" },
		rarity = "epic",
	},
	{
		id = "kr_scrapper",
		nameKey = "title.kr_scrapper",
		req = { kind = "achievement", id = "scrapper" },
		rarity = "rare",
	},
	{
		id = "kr_gambler",
		nameKey = "title.kr_gambler",
		req = { kind = "achievement", id = "gambler" },
		rarity = "rare",
	},
	{
		id = "kr_greenhorn",
		nameKey = "title.kr_greenhorn",
		req = { kind = "achievement", id = "level_10" },
		rarity = "common",
	},
	{
		id = "kr_hardened",
		nameKey = "title.kr_hardened",
		req = { kind = "achievement", id = "level_50" },
		rarity = "rare",
	},
	{
		id = "kr_summit",
		nameKey = "title.kr_summit",
		req = { kind = "achievement", id = "level_100" },
		rarity = "legendary",
	},
	{
		id = "kr_frostmarked",
		nameKey = "title.kr_frostmarked",
		req = { kind = "achievement", id = "story_1" },
		rarity = "common",
	},
	{
		id = "kr_heir",
		nameKey = "title.kr_heir",
		req = { kind = "achievement", id = "story_2" },
		rarity = "rare",
	},
	{
		id = "kr_coldfire",
		nameKey = "title.kr_coldfire",
		req = { kind = "achievement", id = "story_3" },
		rarity = "rare",
	},
	{
		id = "kr_winterborn",
		nameKey = "title.kr_winterborn",
		req = { kind = "achievement", id = "story_4" },
		rarity = "epic",
	},
	{
		id = "kr_springherald",
		nameKey = "title.kr_springherald",
		req = { kind = "achievement", id = "story_5" },
		rarity = "legendary",
	},
	{
		id = "kr_peoplefriend",
		nameKey = "title.kr_peoplefriend",
		req = { kind = "achievement", id = "side_60" },
		rarity = "rare",
	},
	{
		id = "kr_kindsoul",
		nameKey = "title.kr_kindsoul",
		req = { kind = "achievement", id = "side_100" },
		rarity = "epic",
	},
	{
		id = "kr_sworn",
		nameKey = "title.kr_sworn",
		req = { kind = "achievement", id = "contract_25" },
		rarity = "common",
	},
	{
		id = "kr_unerring",
		nameKey = "title.kr_unerring",
		req = { kind = "achievement", id = "contract_99" },
		rarity = "epic",
	},
	{
		id = "kr_collector",
		nameKey = "title.kr_collector",
		req = { kind = "achievement", id = "collector_5" },
		rarity = "rare",
	},
	{
		id = "kr_trophykeeper",
		nameKey = "title.kr_trophykeeper",
		req = { kind = "achievement", id = "collector_15" },
		rarity = "epic",
	},
	{
		id = "kr_companion",
		nameKey = "title.kr_companion",
		req = { kind = "achievement", id = "party_10" },
		rarity = "rare",
	},
	{
		id = "kr_partyrock",
		nameKey = "title.kr_partyrock",
		req = { kind = "achievement", id = "party_50" },
		rarity = "epic",
	},
	{
		id = "kr_bathedred",
		nameKey = "title.kr_bathedred",
		req = { kind = "achievement", id = "bloodmoon_1" },
		rarity = "common",
	},
	{
		id = "kr_wolfhour",
		nameKey = "title.kr_wolfhour",
		req = { kind = "achievement", id = "bloodmoon_5" },
		rarity = "rare",
	},
	{
		id = "kr_moonexecutioner",
		nameKey = "title.kr_moonexecutioner",
		req = { kind = "achievement", id = "bloodmoon_15" },
		rarity = "epic",
	},
	{
		id = "kr_livingwall",
		nameKey = "title.kr_livingwall",
		req = { kind = "achievement", id = "invasion_25" },
		rarity = "rare",
	},
	{
		id = "kr_bulwark",
		nameKey = "title.kr_bulwark",
		req = { kind = "achievement", id = "invasion_75" },
		rarity = "epic",
	},
	{
		id = "kr_fortress",
		nameKey = "title.kr_fortress",
		req = { kind = "achievement", id = "inv_flawless" },
		rarity = "epic",
	},
	{
		id = "kr_quickaxe",
		nameKey = "title.kr_quickaxe",
		req = { kind = "achievement", id = "grimrok_fast" },
		rarity = "rare",
	},
	{
		id = "kr_unbowed",
		nameKey = "title.kr_unbowed",
		req = { kind = "achievement", id = "grimrok_flawless" },
		rarity = "rare",
	},
	{
		id = "kr_foxfriend",
		nameKey = "title.kr_foxfriend",
		req = { kind = "achievement", id = "pet_treasurer" },
		rarity = "rare",
	},
	{
		id = "kr_marshking",
		nameKey = "title.kr_marshking",
		req = { kind = "achievement", id = "pet_duelist" },
		rarity = "rare",
	},
	{
		id = "kr_chronicler",
		nameKey = "title.kr_chronicler",
		req = { kind = "achievement", id = "glory_1000" },
		rarity = "rare",
	},
	{
		id = "kr_livinglegend",
		nameKey = "title.kr_livinglegend",
		req = { kind = "achievement", id = "glory_3000" },
		rarity = "legendary",
	},
	-- alchemia: kociol (2026-12-15): pages of the Book of Alchemy (Chronicle deeds cauldron1, cauldron2, cauldron25: 5, 15, 25)
	{
		id = "ach_cauldron_apprentice",
		nameKey = "title.ach_cauldron_apprentice",
		req = { kind = "achievement", id = "cauldron1" },
		rarity = "common",
	},
	{
		id = "ach_mad_alchemist",
		nameKey = "title.ach_mad_alchemist",
		req = { kind = "achievement", id = "cauldron2" },
		rarity = "rare",
	},
	{
		id = "ach_cauldron_master",
		nameKey = "title.ach_cauldron_master",
		req = { kind = "achievement", id = "cauldron25" },
		rarity = "epic",
	},
}

-- Q-poboczne (2026-12-15, docs/zespol/questy/R01/poboczne.md, owner: a title for every side arc): the memento of each
-- arc (side_<arc>, name title.side_<arc>, common), the flagship's second ending (side_lanterns_kin: Stach brought back,
-- rare; side_lanterns: the lantern only) and a title for all arcs of a region (side_region_<map>, epic). Q-integracja
-- 2026-12-16: rarities instead of the old region colours (powroty/tytuly).
local LANTERN_CHOICE = "side_lampLighter"
local LANTERN_SAVE = "save" -- the answer that brings Stach back (Data/Quests/Side side_lampLighter)
local function sideArcReq(arc: string, said: SaidReq?): Requirement
	return { kind = "sideArc", arc = arc, said = said }
end
for _, region in Side.REGION_ORDER do
	for _, arc in Side.REGIONS[region] do
		local spec: TitleSpec = {
			id = `side_{arc}`,
			nameKey = `title.side_{arc}`,
			req = sideArcReq(arc),
			rarity = "common",
		}
		if arc == "lanterns" then
			spec.req = sideArcReq(arc, { quest = LANTERN_CHOICE, isNot = LANTERN_SAVE })
			table.insert(specs, spec)
			table.insert(specs, {
				id = "side_lanterns_kin",
				nameKey = "title.side_lanterns_kin",
				req = sideArcReq(arc, { quest = LANTERN_CHOICE, is = LANTERN_SAVE }),
				rarity = "rare",
			})
		else
			table.insert(specs, spec)
		end
	end
end
for _, region in Side.REGION_ORDER do
	table.insert(specs, {
		id = `side_region_{region}`,
		nameKey = `title.side_region_{region}`,
		req = { kind = "sideRegion", region = region },
		rarity = "epic",
	})
end

-- Q-nagrody (2026-12-16, docs/zespol/questy/R01/nagrody.md, owner: chapter titles on the character): the end of chapters
-- I-III (chapter IV ends with dragonbane, the finale with springwarden). Shown on the chapter card (Logic/StoryRewards).
table.insert(specs, {
	id = "chapter_1",
	nameKey = "title.chapter_1",
	req = { kind = "mainDone", value = Main.indexOf.warCouncil },
	rarity = "common",
})
table.insert(specs, {
	id = "chapter_2",
	nameKey = "title.chapter_2",
	req = { kind = "mainDone", value = Main.indexOf.queensLegacy },
	rarity = "rare",
})
table.insert(specs, {
	id = "chapter_3",
	nameKey = "title.chapter_3",
	req = { kind = "mainDone", value = Main.indexOf.coldFire },
	rarity = "rare",
})

-- S59: character.title when the player hid the title; nil = never chose (powroty/tytuly 2026-12-15: no title shows,
-- it was the main path title before)
local NONE = "none"

local list: { TitleDef } = {}
local byId: { [string]: TitleDef } = {}
for _, spec in specs do
	assert(spec.id ~= NONE, `Titles: "{NONE}" is reserved`)
	assert(byId[spec.id] == nil, `Titles: duplicate id {spec.id}`)
	local color = (UiPalette.titleRarity :: any)[spec.rarity]
	assert(type(color) == "string", `Titles: {spec.id} has an unknown rarity`)
	local def: TitleDef = {
		id = spec.id,
		nameKey = spec.nameKey,
		req = spec.req,
		rarity = spec.rarity,
		color = color,
		bought = spec.bought,
		source = spec.source,
		secret = spec.secret,
		legacy = spec.legacy,
		wiki = spec.wiki,
		seasonArg = spec.seasonArg,
	}
	table.insert(list, def)
	byId[def.id] = def
end

return table.freeze({
	NONE = NONE,
	RARITIES = table.freeze(RARITIES),
	-- 1 (common) .. 4 (legendary); 0 for an unknown rarity
	rank = function(rarity: string): number
		return RANK[rarity] or 0
	end,
	list = list,
	get = function(id: string): TitleDef?
		return byId[id]
	end,
})
