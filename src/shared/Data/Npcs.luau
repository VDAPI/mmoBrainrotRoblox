--!strict
-- City NPCs (DESIGN §3.2). Positions are relative to the map offset. City NPCs take their position and facing
-- from the city plan (Town.npcSpot, S21: one source of truth with the buildings); the numbers below are only
-- used when the plan has no spot for the NPC.
-- `services` are the buttons of the dialog window; their windows live on the client (NpcController).

local Areas = require("./Areas")
local FieldWatch = require("../Logic/FieldWatch")
local Outposts = require("./Outposts")
local Town = require("./Town")

export type Service =
	"shop" -- buy / sell / buyback (shop id below)
	| "heal" -- free full restore in the city
	| "deposit"
	| "blacksmith" -- owner 2026-12-15: upgrades, transmutes, effects and dismantling (no crafting any more)
	| "weaponsmith" -- owner 2026-12-15: forges weapons and off-hands (Data/Crafting.CRAFTERS), dismantles
	| "armorer" -- owner 2026-12-15: forges helmets, chest armour, gloves and boots, dismantles
	| "jeweler" -- owner 2026-12-15: forges necklaces, rings and talismans, dismantles
	| "backpacks"
	| "alchemy" -- S07
	| "guild" -- S12
	| "auction" -- S13
	| "mail" -- S13
	| "quests" -- S11: daily contracts board
	| "story" -- S11: main story quests
	| "talk" -- S27: only conversation (side quests, gossip)
	| "vendors" -- S95: the dealer's "Where can I buy gear?" (leads to the player's class vendor, client only)
	| "mounts" -- S97: the stablemaster's mounts window (upgrades only near him)
	| "arena" -- S126: the ranked arena window (ArenaController)
	| "arenashop" -- S128: Arena Tokens shop (opens the arena window on its shop tab)
	| "look" -- S132: change face, skin and hair (the look window; paid changes only here, Logic/CharacterLook)
	| "huntshop" -- S134k: the Huntmaster's shop for Hunter's Marks (Data/HuntShop)
	| "wanderer" -- S159w: the wandering merchant's goods (Data/WanderingMerchant, WanderingMerchantController)
	| "portalshop" -- S160k: the Portal Master's teleport stones for Dragon Shards (Data/PortalShop)
	| "expreset" -- owner 2026-12-08: the Monk of Oblivion, the current level's EXP back to 0 for gold (Logic/ExpReset)
	| "expfreeze" -- owner 2026-12-10: the Monk of Oblivion, no EXP gained until unfrozen (Logic/ExpFreeze)
	| "angler" -- owner 2026-12-15: the Master Angler, rods and their upgrades (AnglerService)
	| "wagon" -- open world S2: an outpost's wagon to the other open outposts (Data/Outposts, WagonService; prototype)
	| "voyage" -- Wybrzeże Mgieł: the captain's voyages over the sea (Data/Voyages; every one "Wkrótce" for now)

export type NpcDef = {
	id: string,
	map: string,
	nameKey: string,
	greetingKey: string,
	services: { Service },
	shop: string?, -- Data/Shops id for the "shop" service
	-- `floor`: the map-relative floor of a whole Blender building under the figure (its dais, its upper floor): the
	-- server's floor ray starts above it (NpcService), never inside a piece of the model's collision (2026-12-16)
	position: { x: number, z: number, floor: number? },
	facing: number, -- yaw in degrees
	colors: { body: string, accent: string },
	icon: string, -- glyph shown above the head
	decoration: boolean?, -- guards: no dialog
	-- "board" (S21): no figure, only an invisible anchor over a model that the world already has (the quest
	-- board of the city plan); default: a humanoid figure.
	body: "board"?,
	-- S27: random lines in the dialog instead of the greeting (npc.<id>.line1..N); the innkeeper adds gossip.
	lines: number?,
	gossip: boolean?,
	wiki: boolean?, -- S102: false = left out of the wiki until published (the series S102-S108 published in S109)
	ghost: boolean?, -- S103: a pale, half-transparent figure with a cold light (NpcService)
	-- S104: id of a main quest; the NPC is shown to a character once that quest is active or done (Logic/NpcVisibility)
	showFrom: string?,
	-- Shop audit 2026-12-15 (P1): the NPC sells something; `npc.<id>.offer` says what (the line under the name over
	-- the head and in the dialog). Set from OFFERS below. A "shop" NPC's button and window title are
	-- `shop.name.<shop>`, its map search words `worldmap.search.shop.<shop>` (Logic/MapSearch).
	offer: boolean?,
}

local LIST: { NpcDef } = {}

local function npc(def: NpcDef)
	local spot = if def.map == "city" then Town.npcSpot(def.id) else nil
	if spot then
		def.position = { x = spot.x, z = spot.z, floor = spot.floor }
		def.facing = spot.facing
	end
	table.insert(LIST, def)
end

npc({
	id = "healer",
	map = "city",
	nameKey = "npc.healer.name",
	greetingKey = "npc.healer.greeting",
	services = { "shop", "heal" },
	shop = "healer",
	position = { x = -142, z = 50 },
	facing = 0,
	colors = { body = "#EADDBE", accent = "#C2352E" },
	icon = "♡",
})
npc({
	id = "blacksmith",
	map = "city",
	nameKey = "npc.blacksmith.name",
	greetingKey = "npc.blacksmith.greeting",
	services = { "blacksmith", "shop" },
	shop = "blacksmith",
	position = { x = -100, z = -26 },
	facing = 180,
	colors = { body = "#5A4636", accent = "#8E8E93" },
	icon = "┳",
})
-- Owner 2026-12-15: the crafters of the Great Forge (Data/Crafting.CRAFTERS); Dorgan above only upgrades. The class
-- vendors keep the Common items; these forge Unique .. Mythic from materials.
npc({
	id = "weaponsmith",
	map = "city",
	nameKey = "npc.weaponsmith.name",
	greetingKey = "npc.weaponsmith.greeting",
	services = { "weaponsmith" },
	position = { x = -174, z = 32 },
	facing = 0,
	colors = { body = "#4A3A30", accent = "#B0B4BA" },
	icon = "⇔",
})
npc({
	id = "armorer",
	map = "city",
	nameKey = "npc.armorer.name",
	greetingKey = "npc.armorer.greeting",
	services = { "armorer" },
	position = { x = -152, z = 24 },
	facing = 0,
	colors = { body = "#3A3E46", accent = "#9AA3AE" },
	icon = "┳",
})
npc({
	id = "jeweler",
	map = "city",
	nameKey = "npc.jeweler.name",
	greetingKey = "npc.jeweler.greeting",
	services = { "jeweler" },
	position = { x = -166, z = 23 },
	facing = 0,
	colors = { body = "#3E2E4A", accent = "#D4AF37" },
	icon = "◆",
})
-- Class vendors (S95, DESIGN-15 §1): gear of one class each, at a place of that class (the castle keep, the temple,
-- the hunters' lodge, the mages' tower); the dealer in the armoury only buys and sells back.
local function classVendor(id: string, colors: { body: string, accent: string }, icon: string, x: number, z: number)
	npc({
		id = id,
		map = "city",
		nameKey = `npc.{id}.name`,
		greetingKey = `npc.{id}.greeting`,
		services = { "shop" },
		shop = id,
		position = { x = x, z = z },
		facing = 0,
		colors = colors,
		icon = icon,
	})
end
classVendor("vendor_warrior", { body = "#5A2E2E", accent = "#C9CED6" }, "⇔", -210, -205)
classVendor("vendor_cleric", { body = "#E8E2D0", accent = "#C8A040" }, "⊙", -110, -130)
classVendor("vendor_hunter", { body = "#3E5A34", accent = "#8A6A44" }, "↗", 262, 21)
classVendor("vendor_mage", { body = "#2E3A6B", accent = "#8E7CC3" }, "❖", -246, -168)
npc({
	id = "fence",
	map = "city",
	nameKey = "npc.fence.name",
	greetingKey = "npc.fence.greeting",
	services = { "shop", "vendors" },
	shop = "fence",
	position = { x = -126, z = 33 },
	facing = 0,
	colors = { body = "#4A3A2E", accent = "#B89A6A" },
	icon = "$",
})
npc({
	id = "alchemist",
	map = "city",
	nameKey = "npc.alchemist.name",
	greetingKey = "npc.alchemist.greeting",
	services = { "alchemy" },
	position = { x = -190, z = -28 },
	facing = 180,
	colors = { body = "#3E5A3A", accent = "#7ACB3A" },
	icon = "◊",
})
-- ALCH-1 (alchemia wariant B, owner 2026-12-15): the two alchemists beside Ysolde (Data/Recipes.NPC_GROUPS): Fabian
-- brews herbal potions, resistance elixirs and weapon oils, Orvel the everlasting stones, the Scroll of Protection and
-- the transmutations. One queue for the three. Their places stand in front of the pharmacy (Data/Town/city) until the
-- city build places its interior.
npc({
	id = "alchemist_distiller",
	map = "city",
	nameKey = "npc.alchemist_distiller.name",
	greetingKey = "npc.alchemist_distiller.greeting",
	services = { "alchemy" },
	position = { x = -192, z = 26 },
	facing = 180,
	colors = { body = "#5A3E2A", accent = "#D98A2E" },
	icon = "◊",
})
npc({
	id = "alchemist_transmuter",
	map = "city",
	nameKey = "npc.alchemist_transmuter.name",
	greetingKey = "npc.alchemist_transmuter.greeting",
	services = { "alchemy" },
	position = { x = -208, z = 26 },
	facing = 180,
	colors = { body = "#2E3A5A", accent = "#B07CFF" },
	icon = "◈",
})
npc({
	id = "merchant",
	map = "city",
	nameKey = "npc.merchant.name",
	greetingKey = "npc.merchant.greeting",
	services = { "shop" },
	shop = "merchant",
	position = { x = 92, z = -48 },
	facing = 180,
	colors = { body = "#6B4A2B", accent = "#E8C25A" },
	icon = "$",
})
npc({
	id = "backpacker",
	map = "city",
	nameKey = "npc.backpacker.name",
	greetingKey = "npc.backpacker.greeting",
	services = { "backpacks" },
	position = { x = 130, z = -48 },
	facing = 180,
	colors = { body = "#8A6B4A", accent = "#4FA35A" },
	icon = "▣",
})
npc({
	id = "banker",
	map = "city",
	nameKey = "npc.banker.name",
	greetingKey = "npc.banker.greeting",
	services = { "deposit" },
	position = { x = 240, z = -36 },
	facing = 180,
	colors = { body = "#2F3540", accent = "#C9A45C" },
	icon = "¤",
})
-- Shop audit 2026-12-15 (P2): Master Eldwin only talks now; his two reset scrolls (Data/Shops "teacher") are sold by
-- the Monk of Oblivion, so every reset is in one place.
npc({
	id = "teacher",
	map = "city",
	nameKey = "npc.teacher.name",
	greetingKey = "npc.teacher.greeting",
	services = { "talk" },
	position = { x = -118, z = 50 },
	facing = 0,
	colors = { body = "#4A3B6B", accent = "#B455FF" },
	icon = "≡",
})
npc({
	id = "guildmaster",
	map = "city",
	nameKey = "npc.guildmaster.name",
	greetingKey = "npc.guildmaster.greeting",
	services = { "guild" },
	position = { x = -225, z = 42 },
	facing = 0,
	colors = { body = "#6B2F2A", accent = "#C9A45C" },
	icon = "▲",
})
npc({
	id = "auctioneer",
	map = "city",
	nameKey = "npc.auctioneer.name",
	greetingKey = "npc.auctioneer.greeting",
	services = { "auction", "mail" },
	position = { x = 185, z = -32 },
	facing = 180,
	colors = { body = "#2A3A5A", accent = "#4A8FE7" },
	icon = "▽",
})
-- Owner 2026-12-15 (audit R01 powtarzalne, SPOJNE §12): a notice board is a kind of NPC, not one place: every board
-- (the city's and each outpost's, docs/swiat/PLAN.md §2) shows the notices and the hunting contracts and takes them
-- back (the "quests" service: QuestService claims, Logic/Contracts.giversOf). A new board is one `noticeBoard` line;
-- `body = "board"` stands over a board model the map already has (TownGen Props in the city).
local BOARDS: { string } = {}
local function noticeBoard(id: string, map: string, position: { x: number, z: number, floor: number? }, facing: number)
	npc({
		id = id,
		map = map,
		nameKey = "npc.questboard.name",
		greetingKey = "npc.questboard.greeting",
		services = { "quests" },
		position = position,
		facing = facing,
		colors = { body = "#6B4A2B", accent = "#EADDBE" },
		icon = "¶",
		body = "board",
	})
	table.insert(BOARDS, id)
end
noticeBoard("questboard", "city", { x = 28, z = -36 }, 160) -- S21: the notice board on the market (Town plan)
-- Main story (S11): the captain of the guard on the plaza and a scout at the entrance of every region.
npc({
	id = "captain",
	map = "city",
	nameKey = "npc.captain.name",
	greetingKey = "npc.captain.greeting",
	services = { "story" },
	position = { x = -22, z = 46 },
	facing = 270,
	colors = { body = "#7A1F2B", accent = "#C9A45C" },
	icon = "▲",
})
for _, region in { "meadows", "duskwood", "ashen", "frostpeak" } do
	npc({
		id = `scout_{region}`,
		map = region,
		nameKey = `npc.scout_{region}.name`,
		greetingKey = `npc.scout_{region}.greeting`,
		services = { "story" },
		position = { x = -690, z = -36 },
		facing = 0,
		colors = { body = "#4F6B2E", accent = "#C9A45C" },
		icon = "▲",
	})
end
for i, position in { { x = 272, z = -16 }, { x = 272, z = 16 } } do
	npc({
		id = `guard{i}`,
		map = "city",
		nameKey = "npc.guard.name",
		greetingKey = "npc.guard.name",
		services = {},
		position = position,
		facing = 90,
		colors = { body = "#8E96A3", accent = "#C2352E" },
		icon = "⬢",
		decoration = true,
	})
end

-- Side quest givers in the city (S27): by their buildings, spots in Data/Town/npcExtra (hand-placed next to the
-- generated plan).
local function townsfolk(id: string, colors: { body: string, accent: string }, icon: string, extra: any)
	local e: any = extra or {}
	npc({
		id = id,
		map = "city",
		nameKey = `npc.{id}.name`,
		greetingKey = `npc.{id}.greeting`,
		services = e.services or { "talk" },
		shop = e.shop,
		position = { x = 0, z = 0 }, -- from Town.npcSpot
		facing = 0,
		colors = colors,
		icon = icon,
		lines = e.lines or 3,
		gossip = e.gossip,
	})
end

townsfolk("granary_keeper", { body = "#8A7A52", accent = "#5A4A2E" }, "$")
townsfolk("brother_anzelm", { body = "#5A4A3A", accent = "#2E2620" }, "⊙")
townsfolk("fishwife", { body = "#3E6B5A", accent = "#C9B98A" }, "≈")
townsfolk("innkeeper", { body = "#7A3E2A", accent = "#E8D8B0" }, "♪", { gossip = true })
townsfolk("miller_widow", { body = "#4A4A52", accent = "#1E1E22" }, "⊕")
-- open world S2 (Data/Outposts city_stable): the stablemaster also runs the wagons
townsfolk("stablemaster", { body = "#6B4A2B", accent = "#3A2A1A" }, "»", { services = { "talk", "mounts", "wagon" } })
townsfolk("sergeant", { body = "#8E96A3", accent = "#7A1F2B" }, "⇔")
-- S132 (DESIGN-17 §9a): the barber by the cloth stall on the market square: the paid look change (gold)
townsfolk("barber", { body = "#4A3A5A", accent = "#C9B98A" }, "≫", { services = { "talk", "look" } })

-- Owner 2026-12-15 (pets variant A): the Trainer by the stables (Data/Town/npcExtra): Tracker's Rusks for gold, two a
-- day per account (Data/PetTreats, Data/Shops.trainer); feeding and the pet's levels are in the pet window.
townsfolk(
	"trainer",
	{ body = "#5A6B3A", accent = "#C9A26B" },
	"∵",
	{ services = { "talk", "shop" }, shop = "trainer" }
)

-- S126: the Arena Master by the north gate of Ristalle (Data/Town/npcExtra), the ranked arena window.
npc({
	id = "arenamaster",
	map = "city",
	nameKey = "npc.arenamaster.name",
	greetingKey = "npc.arenamaster.greeting",
	services = { "arena", "arenashop" },
	position = { x = 0, z = 0 }, -- from Town.npcSpot
	facing = 0,
	colors = { body = "#6B2A24", accent = "#C8A040" }, -- the crimson and gold of the lord's box of Ristalle
	icon = "★",
	lines = 3,
})

-- S134k (DESIGN-15 §3.3): the Huntmaster by the contract board (Data/Town/npcExtra): takes and hands in the hunting
-- contracts like the board ("quests" opens the journal's hunting tab) and keeps the shop for Hunter's Marks.
townsfolk(
	"huntmaster",
	{ body = "#4F5A2E", accent = "#A8743A" },
	"↗",
	{ services = { "talk", "quests", "huntshop" } }
)

-- S160k (owner 2026-10-21): the Portal Master inside the east gate (Data/Town/npcExtra): every teleport stone of the
-- game for Dragon Shards, by the piece or forever (Data/PortalShop, PortalShopService).
townsfolk("portalmaster", { body = "#2E3A6B", accent = "#7FB8FF" }, "◈", { services = { "talk", "portalshop" } })

-- Owner 2026-12-08 (POPRAWKI1 #14): the Monk of Oblivion across the street from the Portal Master (Data/Town/npcExtra):
-- for gold the EXP of the current level goes back to 0 (Logic/ExpReset, ExpResetService). Owner 2026-12-10: he also
-- freezes the EXP for gold, to stay in a level range (Logic/ExpFreeze, ExpFreezeService; its own window). Shop audit
-- 2026-12-15 (P2): he also sells Eldwin's reset scrolls (Data/Shops "teacher"): three buttons, every reset here.
townsfolk(
	"oblivion_monk",
	{ body = "#3B3650", accent = "#B9A9E3" },
	"∞",
	{ services = { "talk", "expfreeze", "shop", "expreset" }, shop = "teacher" }
)

-- S102: an NPC of a region map standing on a prepared spot of Areas.byMap[map].npcSpots (S27 on the Meadows, S103-S108
-- elsewhere); `extra.services` / `shop` / `wiki` as for townsfolk; S103: `extra.ghost`; S104: `extra.showFrom`.
local function regionfolk(
	map: string,
	id: string,
	spot: string,
	colors: { body: string, accent: string },
	icon: string,
	extra: any?
)
	local data = Areas.byMap[map]
	local spots: { [string]: Areas.NpcSpot } = if data then data.npcSpots or {} else {}
	local place = assert(spots[spot], `{map} npc spot {spot}`)
	local e: any = extra or {}
	npc({
		id = id,
		map = map,
		nameKey = `npc.{id}.name`,
		greetingKey = `npc.{id}.greeting`,
		services = e.services or { "talk" },
		shop = e.shop,
		position = { x = place.x, z = place.z },
		facing = place.facing,
		colors = colors,
		icon = icon,
		lines = 3,
		wiki = e.wiki,
		ghost = e.ghost,
		showFrom = e.showFrom,
	})
end

-- Side quest NPCs on the Whispering Meadows (S27), on the places S26 prepared (Areas/meadows npcSpots).
local function meadowsfolk(id: string, spot: string, colors: { body: string, accent: string }, icon: string, extra: any)
	regionfolk("meadows", id, spot, colors, icon, extra)
end

meadowsfolk("farmer_bartosz", "farmer", { body = "#7A6A3A", accent = "#C9A45C" }, "♧")
meadowsfolk(
	"fisher_wit",
	"fisher",
	{ body = "#4A5A4A", accent = "#8A7A5A" },
	"≈",
	{ services = { "talk", "shop" }, shop = "fisher" }
)
-- Owner 2026-12-15 (round lowienie-R01, AnglerService): sells the port's rods and upgrades every rod; since Wybrzeże
-- Mgieł stands, at his stall by the main pier of Port Mgieł (PLAN §12; Data/Areas/coast npcSpots "angler").
regionfolk(
	"coast",
	"angler_master",
	"angler",
	{ body = "#2F4A5A", accent = "#C9A45C" },
	"≈",
	{ services = { "talk", "angler" } }
)
-- Wybrzeże Mgieł (PLAN §2 v3): the captain at Port Mgieł's main pier; the voyages to the islands over the sea are all
-- "Wkrótce" (Data/Voyages, disabled buttons in the dialog): the place for the lands beyond the sea.
regionfolk(
	"coast",
	"captain_maren",
	"captain",
	{ body = "#1E2A44", accent = "#C9A050" },
	"∪",
	{ services = { "talk", "voyage" } }
)
-- 2026-12-22 (PLAN §2, question 5): the port's merchants. The overseas trader's stock changes every week (Data/Shops
-- "overseas", Logic/ShopStock); the shipwright only talks (the ships are in repair, the voyages come later); the
-- fishmonger sells the angler's small things and buys the catch.
regionfolk(
	"coast",
	"trader_idris",
	"overseas",
	{ body = "#5B4A6E", accent = "#C9A050" },
	"$",
	{ services = { "talk", "shop" }, shop = "overseas" }
)
regionfolk("coast", "shipwright_gniewko", "shipwright", { body = "#6E4A2E", accent = "#A8926A" }, "┳")
regionfolk(
	"coast",
	"fishmonger_dorota",
	"fishmonger",
	{ body = "#2F4652", accent = "#DCD0B2" },
	"≈",
	{ services = { "talk", "shop" }, shop = "fishmonger" }
)
meadowsfolk("woodcutter_gerwazy", "woodcutter", { body = "#6B2F2A", accent = "#3A2A1A" }, "⊥")
meadowsfolk("merchant_lucjan", "merchant", { body = "#2A3A5A", accent = "#C9A45C" }, "$")
meadowsfolk(
	"miner_dobromir",
	"miner",
	{ body = "#5A5650", accent = "#C9A45C" },
	"⌒",
	{ services = { "talk", "shop" }, shop = "miner" }
)
meadowsfolk("hunter_borys", "hunter", { body = "#4F5A2E", accent = "#6B4A2B" }, "↗")

-- Story NPCs of Duskwood (S103, docs/FABULA.md §2.3), on the places of Areas/duskwood npcSpots.
regionfolk("duskwood", "forester_radomir", "radomir", { body = "#4A5236", accent = "#6B4A2B" }, "♤")
regionfolk("duskwood", "ghost_oswin", "oswin", { body = "#B8D4D0", accent = "#6E8C9A" }, "❖", { ghost = true })
regionfolk("duskwood", "defector_jorund", "jorund", { body = "#4A4A52", accent = "#7A4AA0" }, "◊")
regionfolk("duskwood", "witch_ragna", "ragna", { body = "#3E4A36", accent = "#8A7A5A" }, "♧")

-- S106: Duskwood side arc NPCs (Data/Quests/Side arcs K-R), on the places of Areas/duskwood npcSpots.
regionfolk("duskwood", "huntress_wanda", "huntress", { body = "#3A4A5A", accent = "#7FB8FF" }, "◊")
regionfolk("duskwood", "beekeeper_maciej", "beekeeper", { body = "#6B5A2E", accent = "#D8A43A" }, "※")
regionfolk("duskwood", "gravedigger_bogumil", "gravedigger", { body = "#3A3A3E", accent = "#8A7A5E" }, "∅")
regionfolk("duskwood", "herbalist_dobrawa", "herbalist", { body = "#4A5A3A", accent = "#B8C08A" }, "♧")
regionfolk("duskwood", "warden_zbyszko", "warden", { body = "#5A5650", accent = "#7A1F2B" }, "⬢")
regionfolk("duskwood", "ferryman_oldrzych", "ferryman", { body = "#3E4A3A", accent = "#8A7A58" }, "≈")
regionfolk("duskwood", "exorcist_kalina", "exorcist", { body = "#E8E2D0", accent = "#5A4A3A" }, "◊")
regionfolk("duskwood", "mason_wojslaw", "mason", { body = "#6E6A64", accent = "#6E2F2A" }, "┳")

-- Story NPCs of the Ashen Wastes (S104, docs/FABULA.md §2.4), on the places of Areas/ashen npcSpots. Brokk reaches
-- Kesra's camp with deadOasis, Ghasha the Hot Spring once freed in warcampCages (NpcDef.showFrom); Kaspar always stands
-- before his temple.
regionfolk(
	"ashen",
	"runesmith_brokk",
	"runesmith",
	{ body = "#4A3A2E", accent = "#6FB8FF" },
	"❖",
	{ services = { "story" }, showFrom = "deadOasis" }
)
regionfolk(
	"ashen",
	"shaman_ghasha",
	"shaman",
	{ body = "#4A5A3A", accent = "#A3282A" },
	"◐",
	{ showFrom = "warcampCages" }
)
regionfolk("ashen", "hermit_kaspar", "hermit", { body = "#4A4236", accent = "#C9A45C" }, "◊")

-- S107: Ashen side arc NPCs (Data/Quests/Side arcs S-Z), on the places of Areas/ashen npcSpots.
regionfolk("ashen", "waterkeeper_orren", "waterkeeper", { body = "#5A6B7A", accent = "#C9B98A" }, "◊")
regionfolk("ashen", "prospector_dragan", "prospector", { body = "#6B5A48", accent = "#C9A45C" }, "┳")
regionfolk("ashen", "wyvernhunter_wieslawa", "wyvernhunter", { body = "#6B3A2A", accent = "#B8C0C8" }, "↗")
regionfolk("ashen", "tombwarden_ezra", "tombwarden", { body = "#B8A47A", accent = "#3A6B6B" }, "▽")
regionfolk("ashen", "wagoner_bogna", "wagoner", { body = "#7A5A3A", accent = "#3A2A1A" }, "Ω")

-- Story NPCs of the Frost Peaks (S105, docs/FABULA.md §2.5), on the places of Areas/frostpeak npcSpots. Both always
-- stand there (no showFrom): Sigrun in the abandoned trappers' camp, the ghost of Brother Halgrim before the Ice Watch's
-- keep, also after the oath (one NPC for everyone; his lines hold before and after it). S108 gives Sigrun side arcs.
regionfolk("frostpeak", "trapper_sigrun", "trapper", { body = "#6B5A44", accent = "#C9C2B0" }, "∵")
regionfolk("frostpeak", "ghost_halgrim", "halgrim", { body = "#BFD3E0", accent = "#2F3A4A" }, "⬢", { ghost = true })

-- S108: Frost Peaks side arc NPCs (Data/Quests/Side arcs fp_*), on the places of Areas/frostpeak npcSpots with a small
-- camp behind each (Logic/FrostpeakGen/SideCamps).
regionfolk("frostpeak", "cairn_ingrid", "cairn", { body = "#5A4A5E", accent = "#C9A45C" }, "∞")
regionfolk("frostpeak", "hornblower_eskil", "horn", { body = "#4A5A6B", accent = "#B8862E" }, "♪")
regionfolk("frostpeak", "skald_ragnvald", "skald", { body = "#6B3A2A", accent = "#D8C8A0" }, "≡")
regionfolk("frostpeak", "icefisher_torvi", "icefisher", { body = "#3E5A6B", accent = "#9FC8D8" }, "≈")
regionfolk("frostpeak", "bonecarver_gunnar", "bonecarver", { body = "#5A5046", accent = "#E8DCC0" }, "∽")
regionfolk("frostpeak", "squire_asmund", "squire", { body = "#5E6670", accent = "#7A1F2B" }, "⬢")
regionfolk("frostpeak", "scholar_vigdis", "scholar", { body = "#2E3A5A", accent = "#C9A45C" }, "§")

-- 2026-12-25: the people of the settlements on the larger regions' lands (Data/Lands npcSpots), beside their wagoners.
meadowsfolk("settler_tomira", "settler", { body = "#6E5A4A", accent = "#B8923E" }, "♧")
meadowsfolk("wheelwright_bolko", "wheelwright", { body = "#5A4A3A", accent = "#A8926A" }, "┳")
regionfolk("duskwood", "forewoman_gniewka", "forewoman", { body = "#5A3A2E", accent = "#8A7A4A" }, "♤")
regionfolk("duskwood", "sawyer_mscislaw", "sawyer", { body = "#4A5236", accent = "#A8743A" }, "⊥")
regionfolk("ashen", "caravaneer_zahra", "caravaneer", { body = "#8A3E2E", accent = "#C9A25A" }, "$")
regionfolk("ashen", "waterseller_harun", "waterseller", { body = "#4E6E6A", accent = "#D8C8A0" }, "≈")
regionfolk("frostpeak", "huntsman_hakon", "huntsman", { body = "#4F565E", accent = "#8A5A3A" }, "↗")
regionfolk("frostpeak", "furrier_solveig", "furrier", { body = "#6B5A44", accent = "#B8C0C8" }, "∵")

-- Open world S2 (Data/Outposts): the wagoners of the new outposts. Every server and client knows them (`byId`, `get`)
-- and they are in `list`: they stand in the world, show on the map and the wiki (2026-12-17: the one world is the game)
-- and are placed by NpcService.
local OUTPOST_NPCS: { NpcDef } = {}
for _, w in Outposts.WAGONERS do
	local outpost = assert(Outposts.byId[w.outpost], `outpost {w.outpost}`)
	table.insert(OUTPOST_NPCS, {
		id = w.id,
		map = outpost.map,
		nameKey = `npc.{w.id}.name`,
		greetingKey = `npc.{w.id}.greeting`,
		services = { "talk", "wagon" },
		position = { x = outpost.spot.x, z = outpost.spot.z },
		facing = outpost.spot.facing,
		colors = w.colors,
		icon = w.icon,
		lines = 3,
	})
end
for _, def in OUTPOST_NPCS do
	table.insert(LIST, def)
end

-- Owner 2026-12-17 (docs/zespol/swiat/PLAN.md §14 "Straż pól"): the city watch's guards at the field watch sites
-- (Data/FieldWatch, Logic/FieldWatch): the posts stand at their gate, a patrol's figure stands at its loop's first point
-- and the clients walk it (FieldWatchController). The city guards' colours and look; no dialog.
for _, g in FieldWatch.guards() do
	local site = assert(FieldWatch.site(g.site), g.site)
	local x, z = FieldWatch.toMap(site.map, g.x, g.z)
	table.insert(LIST, {
		id = g.id,
		map = site.map,
		nameKey = FieldWatch.NAME_KEY,
		greetingKey = FieldWatch.NAME_KEY,
		services = {},
		position = { x = x, z = z },
		facing = g.facing,
		colors = { body = "#8E96A3", accent = "#C2352E" },
		icon = "⬢",
		decoration = true,
	})
end

local byId: { [string]: NpcDef } = {}
for _, def in LIST do
	byId[def.id] = def
end
for _, def in OUTPOST_NPCS do
	byId[def.id] = def
end

-- S159w (owner 2026-10-20): the wandering merchant Radoslav (Data/WanderingMerchant). He has no fixed place, so he is
-- not in `list` (the map pins, the wiki, the guide and the NPC placement read `list`); `get` finds him and
-- WanderingMerchantService places his figure (NpcService.PlaceAt) where the visit is. `map` / `position` below are only
-- the fallback of code that reads them.
local WANDERER: NpcDef = {
	id = "wanderer",
	map = "city",
	nameKey = "npc.wanderer.name",
	greetingKey = "npc.wanderer.greeting",
	services = { "talk", "wanderer" },
	position = { x = 8, z = -48 },
	facing = 180,
	colors = { body = "#7A3E5A", accent = "#D8A43A" }, -- a plum coat and a saffron hat, the colours of his canvas
	icon = "$",
	lines = 3,
	wiki = false,
}
byId[WANDERER.id] = WANDERER

-- Shop audit 2026-12-15 (P1): the NPCs whose line under the name says what they sell (`npc.<id>.offer`).
local OFFERS: { [string]: boolean } = {
	healer = true,
	blacksmith = true,
	vendor_warrior = true,
	vendor_cleric = true,
	vendor_hunter = true,
	vendor_mage = true,
	fence = true,
	merchant = true,
	backpacker = true,
	huntmaster = true,
	portalmaster = true,
	oblivion_monk = true,
	fisher_wit = true,
	miner_dobromir = true,
	trainer = true,
	angler_master = true,
	captain_maren = true,
	trader_idris = true,
	shipwright_gniewko = true,
	fishmonger_dorota = true,
}
for id in OFFERS do
	local def = byId[id]
	if def then
		def.offer = true
	end
end

return table.freeze({
	list = LIST,
	byId = byId,
	get = function(id: string): NpcDef?
		return byId[id]
	end,
	-- Max distance (studs) between a player and an NPC for any service (+ lag tolerance on the server).
	INTERACT_RANGE = 12,
	-- S102: NPCs of later sessions on region spots (exported for tests/story.spec)
	regionfolk = regionfolk,
	WANDERER = WANDERER, -- S159w (wandering merchant)
	OUTPOST_NPCS = OUTPOST_NPCS, -- open world S2: the new outposts' wagoners (also in `list`)
	boards = table.freeze(BOARDS), -- owner 2026-12-15: every notice board's id (the city's first)
})
