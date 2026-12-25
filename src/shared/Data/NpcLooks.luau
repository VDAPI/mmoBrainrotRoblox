--!strict
-- W31 (owner 2026-10-21, Studio: "about 60 NPCs stand as bare default avatars with a flat cap"): what an NPC without
-- the owner's model (ReplicatedStorage.Assets.Npcs.<id>) wears. The player's body and procedural garments
-- (Logic/CharacterLook, Util/AvatarBuild) by role, in the NPC's own colours (Data/Npcs `colors`: `body` = the main
-- cloth, `accent` = the trim; the second colour is a darker main). Faces, hair and beards are fixed here or picked
-- from the NPC's id (Logic/NpcLook: the same on every server). tests/npclook.spec keeps every NPC with a figure here,
-- the women beardless and every look within MAX_PIECES. Looks only.

local ClassLooks = require("./ClassLooks")
local FieldWatch = require("../Logic/FieldWatch")

type Garment = ClassLooks.Garment

export type Role = {
	garments: { Garment },
	body: { [string]: string }?, -- R15 part -> colour role (default Data/ClassLooks.BODY_ROLES)
	build: string?, -- Data/ClassLooks BUILDS id (default build_medium)
}

export type Npc = {
	role: string,
	female: boolean?,
	old: boolean?, -- grey or white hair
	north: boolean?, -- fair or red hair (Frostpeak)
	add: { Garment }?, -- garments over the role's
	kit: string?, -- owner 2026-12-07: a Blender kit instead of the role's (NpcLooks.KITS)
	-- fixed look fields (Data/ClassLooks ids: face, skin, hair, hairColor, beard, build, detail), the rest is picked
	look: { [string]: string }?,
}

local NpcLooks = {}

-- Procedural parts one NPC may wear (garments, hairstyle; Config.CharacterLook.maxPieces is the player's 28): some
-- 70 NPCs stand in the world at once, every one Persistent.
NpcLooks.MAX_PIECES = 18

-- Colours every role shares: worn leather and plain steel.
NpcLooks.LEATHER = "#5A4030"
NpcLooks.METAL = "#9AA3AD"
-- The second colour of an outfit: the main one this much darker.
NpcLooks.SECOND = 0.62

local function g(name: string, role: string?): Garment
	return { g = name, catalog = 0, role = role }
end

-- A long robe or a dress: the legs in the robe's colour down to the shoes.
local ROBE: { [string]: string } = {
	LowerTorso = "main",
	LeftUpperLeg = "main",
	RightUpperLeg = "main",
	LeftLowerLeg = "main",
	RightLowerLeg = "main",
}

-- Owner 2026-11-01 ("all NPCs blocky, pretty, in outfits from packs"): classic catalog Shirt / Pants pairs per role,
-- picked off Studio screenshots on the block body; an NPC wears one by its id (Logic/NpcLook). A pair covers the body,
-- so only a role's `over` garments (a catalog helmet) go over it, the skin shows where the shirt leaves it bare. The roles'
-- `garments` stay for an NPC whose clothes fail to load. USE_MODELS false: Assets.Npcs stay in the place, unused.
NpcLooks.USE_MODELS = false
NpcLooks.outfits = table.freeze({
	guard = { { 1517057060, 1517089264 }, { 1566202636, 1566204007 } },
	soldier = { { 2503362790, 4110257458 }, { 10982519012, 4110257458 }, { 1517057060, 1517089264 } },
	knight = { { 6962895458, 6962898847 }, { 2503362790, 4110257458 } },
	merchant = { { 6035048242, 3837797396 }, { 8979911916, 10013957828 } },
	noble = { { 1586347940, 1586348360 }, { 4041800704, 1586348360 }, { 4862947927, 4863136941 } },
	priest = { { 88459025813113, 16104137810 }, { 140628902548645, 93451212204356 } },
	monk = { { 7608417939, 7608425385 }, { 4862947927, 4863136941 } },
	mage = {
		{ 92407930233991, 84545186380755 },
		{ 111457546389650, 84545186380755 },
		{ 90288143423440, 115998093387659 },
	},
	scholar = { { 7608417939, 7608425385 }, { 4862947927, 4863136941 } },
	smith = { { 6994804090, 6994806825 }, { 6873403919, 10482967100 } },
	hunter = { { 8979911916, 10013957828 }, { 13894732451, 3837797396 } },
	scout = { { 8979911916, 595223818 }, { 6856612123, 6856612978 } },
	worker = { { 12473806522, 12473807332 }, { 12499047262, 595223818 }, { 8979911916, 10013957828 } },
	dress = { { 1792094435, 137133070104546 }, { 14034194772, 6573134987 }, { 6887480743, 137133070104546 } },
	witch = { { 111457546389650, 84545186380755 } },
	shaman = { { 7892563233, 7892575669 } },
	north = { { 6856612123, 6856612978 }, { 7892563233, 7892575669 } },
} :: { [string]: { { number } } })
-- What a role keeps drawn over its pair.
NpcLooks.over = table.freeze({
	guard = { { g = "helm_crest", catalog = 5858010220, role = "metal", type = "Hat" } }, -- Chainmail Hood
} :: { [string]: { any } })

-- Owner 2026-12-07 ("NPCs look unfinished, dress them like the players"): the Blender kit (Data/ClassKits,
-- Data/ClassKitPieces) each role wears over its pair once the kit's model is in Assets.ClassLooks, the same way a
-- player's outfit wears its kit (the catalog `over` helmet drops, the Shirt / Pants stay under it); an NPC may name its
-- own (`kit`). A kit with a piece on the head hides the hair (Logic/ClassKit.coversHair). The owner's models
-- (Assets.Npcs, USE_MODELS) are not touched: an NPC that stands as one keeps it.
NpcLooks.KITS = table.freeze({
	guard = "npc_guard",
	soldier = "kit_warrior_mail",
	knight = "kit_warrior",
	merchant = "npc_merchant",
	noble = "npc_noble",
	priest = "kit_cleric",
	monk = "npc_monk",
	mage = "kit_mage",
	scholar = "kit_mage_scholar",
	smith = "npc_smith",
	hunter = "kit_hunter",
	scout = "kit_hunter_shadow",
	worker = "npc_worker",
	dress = "npc_dress",
	witch = "npc_shaman",
	shaman = "npc_shaman",
	north = "kit_hunter_fur",
} :: { [string]: string })

NpcLooks.roles = table.freeze({
	-- city watch: mail under the city's tabard, a crested helmet
	guard = {
		garments = {
			g("chain_mail", "metal"),
			g("tabard", "trim"),
			g("helm_crest", "metal"),
			g("gauntlets", "metal"),
			g("belt", "leather"),
			g("boots", "leather"),
		},
		build = "build_strong",
	},
	-- a soldier or a warden off the wall: mail and tabard, bare head
	soldier = {
		garments = {
			g("chain_mail", "metal"),
			g("tabard", "trim"),
			g("bracers", "leather"),
			g("belt", "leather"),
			g("boots", "leather"),
		},
		build = "build_strong",
	},
	-- officers and champions: plate and a cape
	knight = {
		garments = {
			g("breastplate", "metal"),
			g("plate_pauldrons", "metal"),
			g("gauntlets", "metal"),
			g("cape", "trim"),
			g("belt", "leather"),
			g("boots", "leather"),
		},
		build = "build_strong",
	},
	-- traders: a fur collar and a sash in the trim colour
	merchant = {
		garments = { g("fur_collar", "second"), g("sash", "trim"), g("belt", "leather"), g("boots", "leather") },
	},
	-- the rich of the city: a cape, a fur collar and a chain
	noble = {
		garments = {
			g("cape", "second"),
			g("fur_collar", "trim"),
			g("amulet", "trim"),
			g("belt", "leather"),
			g("boots", "leather"),
		},
	},
	-- clergy: a long robe, the stole and the holy symbol
	priest = {
		garments = { g("robe_skirt", "main"), g("stole", "trim"), g("holy_symbol", "trim"), g("sash", "second") },
		body = ROBE,
	},
	-- monks, nuns and hermits: the hooded habit with a rope belt
	monk = {
		garments = { g("robe_skirt", "main"), g("hood", "main"), g("sash", "leather"), g("holy_symbol", "trim") },
		body = ROBE,
	},
	-- mages: robe, high collar, a mantle and the book on the belt
	mage = {
		garments = {
			g("robe_skirt", "main"),
			g("high_collar", "second"),
			g("shoulder_mantle", "trim"),
			g("belt_book", "leather"),
			g("sash", "trim"),
		},
		body = ROBE,
		build = "build_slim",
	},
	-- scholars and alchemists: robe, collar, spectacles and the book
	scholar = {
		garments = {
			g("robe_skirt", "main"),
			g("high_collar", "second"),
			g("spectacles", "metal"),
			g("belt_book", "leather"),
			g("sash", "trim"),
		},
		body = ROBE,
		build = "build_slim",
	},
	-- smiths and stoneworkers: the leather apron-vest and bracers
	smith = {
		garments = {
			g("leather_vest", "leather"),
			g("bracers", "leather"),
			g("belt", "leather"),
			g("boots", "leather"),
		},
		build = "build_strong",
	},
	-- hunters: leather, a quiver on the back
	hunter = {
		garments = {
			g("leather_vest", "leather"),
			g("quiver_back", "leather"),
			g("bracers", "leather"),
			g("belt", "leather"),
			g("boots", "leather"),
		},
	},
	-- scouts: the hood in the main colour over leather
	scout = {
		garments = {
			g("hood", "main"),
			g("leather_vest", "leather"),
			g("bracers", "leather"),
			g("belt", "leather"),
			g("boots", "leather"),
		},
	},
	-- farmers, fishers, carters, miners: a shirt, the leather vest and boots
	worker = {
		garments = { g("leather_vest", "leather"), g("belt", "leather"), g("boots", "leather") },
	},
	-- townswomen and villagers: a long dress with a sash
	dress = {
		garments = { g("robe_skirt", "main"), g("sash", "trim"), g("belt", "leather") },
		body = ROBE,
	},
	-- witches: a hooded robe, the amulet and a fur mantle
	witch = {
		garments = { g("hood", "main"), g("robe_skirt", "main"), g("amulet", "trim"), g("fur_mantle", "second") },
		body = ROBE,
	},
	-- shamans and herbalists: a robe with a wreath or a mantle
	shaman = {
		garments = { g("robe_skirt", "main"), g("fur_mantle", "second"), g("amulet", "trim"), g("wreath", "trim") },
		body = ROBE,
	},
	-- the north: furs over the shoulders
	north = {
		garments = { g("fur_mantle", "second"), g("bracers", "leather"), g("belt", "leather"), g("boots", "leather") },
		build = "build_strong",
	},
} :: { [string]: Role })

local function npc(
	role: string,
	extra: {
		female: boolean?,
		old: boolean?,
		north: boolean?,
		add: { Garment }?,
		kit: string?,
		look: { [string]: string }?,
	}?
): Npc
	if not extra then
		return { role = role }
	end
	return {
		role = role,
		female = extra.female,
		old = extra.old,
		north = extra.north,
		add = extra.add,
		kit = extra.kit,
		look = extra.look,
	}
end

local F = { female = true }

-- Every NPC with a figure (Data/Npcs, the wandering merchant too).
local NPCS: { [string]: Npc } = {
	-- the city
	healer = npc("dress", { female = true, add = { g("belt_book", "leather"), g("amulet", "trim") } }),
	blacksmith = npc(
		"smith",
		{ add = { g("gauntlets", "metal") }, look = { beard = "beard_full", hair = "hair_shaved" } }
	),
	-- owner 2026-12-15: the Great Forge's crafters
	weaponsmith = npc("smith", {
		add = { g("gauntlets", "metal") },
		look = { beard = "beard_short", hair = "hair_shaved", build = "build_strong" },
	}),
	armorer = npc("knight", { female = true, add = { g("gauntlets", "metal") } }),
	jeweler = npc(
		"noble",
		{ add = { g("spectacles", "metal"), g("amulet", "trim") }, look = { beard = "beard_moustache" } }
	),
	vendor_warrior = npc("knight", { look = { beard = "beard_short" } }),
	vendor_cleric = npc("priest", { female = true, kit = "kit_cleric_templar" }),
	vendor_hunter = npc("hunter", { add = { g("cape", "second") } }),
	vendor_mage = npc("mage", F),
	fence = npc("merchant"),
	alchemist = npc("scholar", F),
	-- ALCH-1 (owner 2026-12-15): Ysolde's fellow alchemists, the distiller in a leather vest over the robe, the old master
	-- of transmutation with a mantle and an amulet
	alchemist_distiller = npc(
		"scholar",
		{ add = { g("leather_vest", "leather"), g("bracers", "leather") }, look = { beard = "beard_short" } }
	),
	alchemist_transmuter = npc(
		"scholar",
		{ old = true, add = { g("shoulder_mantle", "trim"), g("amulet", "trim") }, look = { beard = "beard_long" } }
	),
	merchant = npc("merchant", { look = { build = "build_strong" } }),
	backpacker = npc("dress", { female = true, add = { g("belt_book", "leather") } }),
	banker = npc("noble", { add = { g("spectacles", "metal") } }),
	teacher = npc("mage", { old = true, kit = "kit_mage_scholar", look = { beard = "beard_long" } }),
	guildmaster = npc("noble", { look = { build = "build_strong", beard = "beard_short" } }),
	auctioneer = npc("noble", F),
	captain = npc("knight", { look = { beard = "beard_moustache" } }),
	guard1 = npc("guard"),
	guard2 = npc("guard"),
	granary_keeper = npc("merchant"),
	brother_anzelm = npc("monk"),
	fishwife = npc("dress", F),
	innkeeper = npc("worker", { add = { g("sash", "trim") }, look = { build = "build_strong", beard = "beard_full" } }),
	miller_widow = npc("dress", F),
	stablemaster = npc("worker", { add = { g("bracers", "leather") } }),
	-- owner 2026-12-15: the Trainer (pets) beside him
	trainer = npc("hunter", { female = true, add = { g("bracers", "leather") } }),
	sergeant = npc("soldier", { look = { beard = "beard_moustache" } }),
	barber = npc("merchant", { look = { beard = "beard_moustache", hair = "hair_slicked" } }),
	arenamaster = npc("knight", { kit = "kit_warrior_dark", look = { beard = "beard_short" } }),
	huntmaster = npc("hunter", { add = { g("cape", "second") }, kit = "kit_hunter_fur" }),
	portalmaster = npc(
		"mage",
		{ add = { g("glow_seams", "trim") }, kit = "kit_mage_arcane", look = { beard = "beard_goatee" } }
	),
	wanderer = npc("merchant", { add = { g("cape", "main") }, look = { beard = "beard_short" } }),
	-- owner 2026-12-08: the Monk of Oblivion (EXP of the current level back to 0 for gold)
	oblivion_monk = npc("monk", { old = true, add = { g("sash", "trim") }, look = { beard = "beard_long" } }),
	-- regions: the scouts
	scout_meadows = npc("scout", F),
	scout_duskwood = npc("scout"),
	scout_ashen = npc("scout", F),
	scout_frostpeak = npc("scout", { north = true }),
	-- the Meadows
	farmer_bartosz = npc("worker", { add = { g("wreath", "trim") } }),
	fisher_wit = npc("worker"),
	angler_master = npc("worker"), -- owner 2026-12-15
	captain_maren = npc("noble", { add = { g("cape", "second") }, look = { beard = "beard_short" } }), -- Port Mgieł
	trader_idris = npc(
		"merchant",
		{ add = { g("sash", "trim"), g("cape", "main") }, look = { beard = "beard_goatee" } }
	),
	shipwright_gniewko = npc(
		"worker",
		{ add = { g("bracers", "leather") }, look = { build = "build_strong", beard = "beard_full" } }
	),
	fishmonger_dorota = npc("dress", F),
	woodcutter_gerwazy = npc("worker", { add = { g("bracers", "leather") }, look = { build = "build_strong" } }),
	merchant_lucjan = npc("merchant"),
	miner_dobromir = npc("worker", { add = { g("bracers", "leather") }, look = { build = "build_strong" } }),
	hunter_borys = npc("hunter"),
	-- Duskwood
	forester_radomir = npc("hunter", { add = { g("cape", "second") } }),
	ghost_oswin = npc("noble", { old = true }),
	defector_jorund = npc("witch"),
	witch_ragna = npc("witch", F),
	huntress_wanda = npc("hunter", F),
	beekeeper_maciej = npc("worker", { add = { g("hood", "trim") } }),
	gravedigger_bogumil = npc("worker", { add = { g("hood", "main") } }),
	herbalist_dobrawa = npc("shaman", { female = true, add = { g("belt_book", "leather") } }),
	warden_zbyszko = npc("soldier", { add = { g("cape", "trim") } }),
	ferryman_oldrzych = npc("worker", { old = true, add = { g("hood", "main") } }),
	exorcist_kalina = npc("monk", { female = true, kit = "kit_cleric_templar" }),
	mason_wojslaw = npc("smith"),
	-- the Ashen Wastes
	runesmith_brokk = npc("smith", { add = { g("glow_seams", "trim") }, look = { beard = "beard_long" } }),
	shaman_ghasha = npc("shaman", F),
	hermit_kaspar = npc("monk", { old = true, kit = "kit_cleric_pilgrim" }),
	waterkeeper_orren = npc("worker"),
	prospector_dragan = npc("worker", { add = { g("bracers", "leather") } }),
	wyvernhunter_wieslawa = npc("hunter", F),
	tombwarden_ezra = npc("soldier", { add = { g("hood", "second") }, kit = "kit_warrior_dark" }),
	wagoner_bogna = npc("worker", F),
	-- open world S2 (Data/Outposts): the outposts' wagoners (they stand only in the prototype, Data/Npcs OUTPOST_NPCS)
	wagoner_jarek = npc("worker", { add = { g("hood", "trim") } }),
	wagoner_radko = npc("worker", { old = true, add = { g("bracers", "leather") } }), -- the Fisher's Haven
	wagoner_lubawa = npc("worker", { female = true, add = { g("sash", "trim") } }), -- the Mill Village
	wagoner_mirko = npc("worker", { old = true, add = { g("hood", "main") } }),
	wagoner_tamir = npc("worker", { add = { g("bracers", "leather") } }),
	wagoner_ulfa = npc("hunter", { female = true, north = true, add = { g("fur_collar", "second") } }),
	wagoner_morwen = npc("worker", { female = true, add = { g("hood", "trim") } }), -- Wybrzeże Mgieł
	-- 2026-12-25: the settlements on the larger regions' lands, wagoners and people
	wagoner_czcibor = npc("worker", { add = { g("sash", "trim") }, look = { beard = "beard_short" } }),
	settler_tomira = npc("dress", F),
	wheelwright_bolko = npc("worker", { old = true, add = { g("bracers", "leather") } }),
	wagoner_przemko = npc("worker", { add = { g("hood", "main") } }),
	forewoman_gniewka = npc("worker", { female = true, add = { g("bracers", "leather") } }),
	sawyer_mscislaw = npc(
		"worker",
		{ add = { g("bracers", "leather") }, look = { build = "build_strong", beard = "beard_full" } }
	),
	wagoner_nasim = npc("worker", { add = { g("hood", "trim") }, look = { beard = "beard_goatee" } }),
	caravaneer_zahra = npc("merchant", { female = true, add = { g("sash", "trim") } }),
	waterseller_harun = npc("worker", { old = true, add = { g("sash", "trim") } }),
	wagoner_thora = npc("hunter", { female = true, north = true, add = { g("fur_collar", "second") } }),
	huntsman_hakon = npc("north", { north = true, look = { beard = "beard_full" } }),
	furrier_solveig = npc("hunter", { female = true, north = true, add = { g("fur_collar", "second") } }),
	-- Frostpeak
	trapper_sigrun = npc("hunter", { female = true, north = true, add = { g("fur_collar", "second") } }),
	ghost_halgrim = npc("monk", { north = true }),
	cairn_ingrid = npc("dress", { female = true, old = true, add = { g("fur_mantle", "second") } }),
	hornblower_eskil = npc("north", { north = true }),
	skald_ragnvald = npc("north", { north = true, add = { g("cape", "trim") }, look = { beard = "beard_long" } }),
	icefisher_torvi = npc("north", { north = true }),
	bonecarver_gunnar = npc("north", { north = true, look = { beard = "beard_full" } }),
	squire_asmund = npc("soldier", { north = true }),
	scholar_vigdis = npc("scholar", { female = true, north = true }),
}
-- Owner 2026-12-17 (PLAN §14 "Straż pól"): the field watch's guards wear the city guard's look (Logic/FieldWatch).
for _, guard in FieldWatch.guards() do
	NPCS[guard.id] = npc("guard")
end
NpcLooks.npcs = table.freeze(NPCS)

-- What the id picks from (Data/ClassLooks ids): faces, hairstyles, hair colours, eye colours and beards.
NpcLooks.FACES = { "face_calm", "face_stern", "face_young", "face_weary", "face_scarred", "face_bearded", "face_sharp" }
NpcLooks.FACES_FEMALE = { "face_calm", "face_young", "face_freckled", "face_sharp", "face_weary" }
-- Hair fixes 2026-10-31: Short Curls, Straight Bangs (now the shoulder-length bob) and the black Side Part (the same
-- cut as hair_short) left the creator, the side ponytail and the bun joined it.
-- Owner 2026-12-08 night: + the face kit's short curls and twin braids (the paid ones stay the players').
NpcLooks.HAIRS = { "hair_short", "hair_fringe", "hair_charmer", "hair_slicked", "hair_curls", "hair_shaved" }
NpcLooks.HAIRS_FEMALE = {
	"hair_bob",
	"hair_long",
	"hair_straight",
	"hair_ponytail",
	"hair_sidetail",
	"hair_braid",
	"hair_twinbraids",
	"hair_bun",
}
NpcLooks.HAIR_COLORS =
	{ "hc_black", "hc_dark", "hc_brown", "hc_chestnut", "hc_auburn", "hc_darkblond", "hc_blond", "hc_copper" }
NpcLooks.HAIR_COLORS_NORTH = { "hc_blond", "hc_paleblond", "hc_darkblond", "hc_red", "hc_copper" }
NpcLooks.HAIR_COLORS_OLD = { "hc_grey", "hc_white" }
-- Owner 2026-12-08: the eye colours (Data/ClassLooks.EYE_COLORS), the browns twice as often; the north's the light
-- ones.
NpcLooks.EYES = {
	"ec_brown",
	"ec_brown",
	"ec_darkbrown",
	"ec_darkbrown",
	"ec_amber",
	"ec_hazel",
	"ec_green",
	"ec_grey",
	"ec_blue",
}
NpcLooks.EYES_NORTH = { "ec_blue", "ec_blue", "ec_grey", "ec_ice", "ec_green", "ec_hazel" }
-- owner 2026-12-07: the new beards of the creator too (the look shop's ones as well: an NPC owns nothing)
NpcLooks.BEARDS = {
	"beard_moustache",
	"beard_goatee",
	"beard_short",
	"beard_full",
	"beard_stubble",
	"beard_chinstrap",
	"beard_muttonchops",
	"beard_forked",
	"beard_braided",
	-- owner 2026-12-08: two of the Blender face kit's new ones
	"beard_vandyke",
	"beard_bushy",
}
-- Share of the men the id gives a beard to (the older ones all have one).
NpcLooks.BEARDED = 0.55
-- Owner 2026-12-07: head details some townsfolk wear (Data/ClassLooks.DETAILS), and the share of them that wear one.
NpcLooks.DETAILS = { "detail_headband", "detail_earrings", "detail_beads", "detail_eyepatch" }
NpcLooks.DETAILS_FEMALE = { "detail_headband", "detail_earrings", "detail_circlet" }
NpcLooks.DETAILED = 0.2

return table.freeze(NpcLooks)
