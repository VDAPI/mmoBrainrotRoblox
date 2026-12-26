--!strict
-- Cosmetics and pets (DESIGN §22): looks only, never stats (owner 2026-12-09: except pets, two small bonuses each,
-- Data/PetBonuses). Bought with Dragon Shards in the wardrobe and
-- owned by the account. Visuals are placeholders built from parts/particles (Util/CosmeticLook); real
-- models can replace them later without touching this table's shape.
--   outfit  : body colours + accessory parts ("hood", "crown", "cape", "pauldrons", "horns", "halo", "mask")
--   aura    : particles around the character
--   light   : solid things floating round the character (wisps, a lantern), worn next to the aura (2026-12-22,
--             Data/CosmeticLights)
--   trail   : a trail behind the character while moving
--   weapon  : particles on the weapon in hand
--   pet     : a small creature that follows its owner
--   mountskin: the look of ONE mount (`mount`, Data/Mounts id): its gear model (Assets.MountGear, `gear`) is skinned to
--              that mount's bones; account-wide, one slot per mount (account.cosmetics.mountSkins; owner 2026-12-13)
-- S123 (DESIGN-17 §4):
--   dye      : recolours the worn outfit (main and second colour); one slot, does nothing without an outfit
--   frame    : a frame around the portrait (HUD, character window, profile); account-wide, one slot
--   (chatframe: removed 2026-12-12 by the owner, kind and code gone 2026-12-15; an old save's equipped.chatframe is
--   never read: CosmeticRules.SLOT_KINDS refuses it in saved looks)
--   title    : a bought title; the title itself lives in Data/Titles with req { kind = "cosmetic", id }
--   emote    : a gesture played from the emote wheel or "/e <alias>"; every owned emote is available, no slot
--   levelup  : the effect shown to everyone when the character levels up; one slot
-- obtain.vipMonth (S121, DESIGN-17 §2): given for good to an account with VIP during that month (VipService); never
-- sold. obtain.pack (S123): only in a starter pack (Data/Products.starterPacks), never sold on its own.
-- weekly (S123): the cosmetic is in the pool of the offer of the week (Logic/WeeklyOffer); free (S123): every account
-- owns it without buying (Logic/CosmeticRules.owns, price 0).
-- S132 (DESIGN-17 §9a): class looks. An outfit replaces the clothing of the class (Data/ClassLooks); `class` = the class
-- that may wear it (nil = every class; only outfits), `outfit` = the full look (colour roles, body parts, procedural
-- garments of Logic/CharacterLook.GARMENTS, catalog ids; without it Logic/CharacterLook.outfitSpec builds one from
-- color / color2 / parts). obtain.bossWin = every character of the outfit's class among the winners of that boss gets
-- it; obtain.quest on a class outfit = the character of that class handing the quest in gets it.
-- Owner 2026-12-07 (look shop):
--   look     : unlocks a premium choice of the character creator and the look change (Data/ClassLooks `paid`: face,
--              skin, hairstyle, beard, head detail, face paint) for every character of the account; no slot, the
--              choice is worn through the look. Made below from the choice lists, `unlock` = { field, choice }.

local ClassLooks = require("./ClassLooks")
local RewardOutfits = require("./RewardOutfits")
local StarterOutfits = require("./StarterOutfits")
local Pace = require("../Util/Pace")

export type Kind =
	"outfit"
	| "aura"
	| "light"
	| "trail"
	| "weapon"
	| "pet"
	| "mountskin"
	| "dye"
	| "frame"
	| "title"
	| "emote"
	| "levelup"
	| "look"

-- S97: a mount skin over the mount's look (Logic/Mounts.lookWith): colour roles (base, accent, detail, eye, cloth,
-- trim) and material roles (base, accent, detail) win over the mount's, parts are added, glow replaces its glow.
-- owner 2026-12-13: `fx` = particles / lights on bones of the gear (Util/MountGear), `tint` = false keeps the coat of a
-- real model untouched (the gear does the talking).
export type MountFx =
	{ bone: string, kind: "embers" | "sparkle" | "frost" | "wisp" | "petals" | "light", color: string }
export type Skin = {
	colors: { [string]: string }?,
	fx: { MountFx }?,
	tint: boolean?,
	materials: { [string]: string }?,
	parts: { string }?,
	glow: string?,
}

-- S97: earned in the game, never sold (price 0, Logic/Premium.canBuyCosmetic): exactly one of the fields.
-- S121: vipMonth = "YYYYMM" (UTC) of the VIP cosmetic of the month (Logic/Vip.monthCosmetic).
-- S123: pack = the key of the starter pack (Data/Products.starterPacks) that gives it.
-- S128: arena = "shop" (Arena Tokens shop, Data/Arena.SHOP) or "season" (a season reward, Data/Arena.SEASON_REWARDS).
-- S129: event = a reward of a wall-clock event (Data/ScheduledEvents key, "bloodmoon"; S130 "tourney"), never sold
-- S132: bossWin = a class outfit for every winner of that class over the boss (deterministic, no roll; CosmeticService)
-- S134k: hunt = "shop" (the Huntmaster's shop for Hunter's Marks, Data/HuntShop); Hunter A P5: hunt = "trophy" (the
-- same shop for Trophies, the Bounty Hunter's bound weekly currency)
export type Obtain = {
	boss: string?,
	quest: string?,
	vipMonth: string?,
	pack: string?,
	arena: ("shop" | "season")?,
	event: string?,
	bossWin: string?,
	-- S134k: the Huntmaster's shop: "shop" for Hunter's Marks, "trophy" (Hunter A P5) for Trophies (Data/HuntShop)
	hunt: ("shop" | "trophy")?,
	achievement: string?, -- S151: the reward of this achievement (Data/Achievements reward.cosmetic)
	-- S152: a reward of this season pass (Data/Seasons rewards; free or premium track), never sold, never in the offer
	-- of the week, kept for good after the season
	season: string?,
	tutorial: boolean?, -- S155: the tutorial reward at level 5 (Data/Tutorial.REWARD.title), never sold
	merchant: boolean?, -- S159w: sold for gold by the wandering merchant (Data/WanderingMerchant.dyes), never for shards
	login: boolean?, -- powroty 2026-12-15: a milestone of the Wanderer's Calendar (Data/LoginReward.milestones)
	-- Q-nagrody (2026-12-16): the region chronicle: every side arc of this region (Data/Quests/Side.REGIONS) done by a
	-- character of the account (Logic/StoryRewards.regionLooks, SideQuestService), never sold
	region: string?,
}

-- S123 looks of the new kinds (all colours hex).
-- frame: the stroke (a gradient from stroke to stroke2) `thickness` px at an 84 px portrait, an ornament glyph in the
-- four corners and a soft second stroke (glow).
export type Frame = { stroke: string, stroke2: string?, thickness: number, ornament: string?, glow: boolean? }
-- 2026-12-23: every level-up is a scene of its own (Logic/LevelUpScene); "herald" = nothing worn
export type LevelUpStyle =
	"herald"
	| "sunrise"
	| "runes"
	| "eruption"
	| "icecrown"
	| "antlers"
	| "bloom"
	| "flamewheel"
	| "hoarfrost"
	| "blizzard"
	| "curtain"
	| "arch"
	| "phases"
	| "eclipse"
	| "howl"
	| "moonrise"
export type LevelUp = { style: LevelUpStyle, color: string, color2: string? }
-- dye: the outfit's main colour and second colour (nil keeps the outfit's second colour). bodyB: the colour on a painted
-- body B outfit (BODY_B_DYES below), nil = `main`.
export type Dye = { main: string, second: string?, bodyB: string? }

-- The character an outfit is cut for (character.look.sex; Logic/CharacterLook.fitOf).
export type Sex = "m" | "f"

export type Def = {
	id: string,
	kind: Kind,
	nameKey: string,
	price: number, -- Dragon Shards
	icon: string,
	color: string, -- main colour (hex)
	color2: string?, -- secondary colour
	parts: { string }?, -- outfit accessories
	-- Pets (S24): a "chibi" look for Logic/Anatomy (same format as Data/MonsterLooks; `color` stays for the
	-- wardrobe swatch) and whether the pet flies (hovers at shoulder height and flaps).
	look: any?,
	flies: boolean?,
	skin: Skin?, -- S97: mountskin
	-- owner 2026-12-13: mountskin only. `mount` = the Data/Mounts id the look fits (only that mount wears it), `gear` =
	-- the model in ReplicatedStorage.Assets.MountGear (default "gear_" .. id; art/mounts/gear, tools/mountgear)
	mount: string?,
	gear: string?,
	obtain: Obtain?, -- S97: a boss drop (Data/Mounts.BOSS_DROPS) or a quest reward (Reward.cosmetic), not for sale
	wiki: boolean?, -- S105: false = left out of the wiki until published (tools/WikiData/Visibility)
	-- 2026-12-22: made but not released (tools/WikiData/Visibility reads the same field): never sold, never in the offer
	-- of the week, listed in the wardrobe only for an account that owns it (/cosmetic give) and left out of the wiki
	hidden: boolean?,
	-- S123 (DESIGN-17 §4): one field per new kind
	frame: Frame?,
	title: string?, -- id in Data/Titles
	emote: string?, -- id in Data/Emotes
	levelup: LevelUp?,
	dye: Dye?,
	weekly: boolean?, -- in the pool of the offer of the week (price > 0, no obtain, not free)
	free: boolean?, -- owned by every account (price 0)
	-- S132 (DESIGN-17 §9a): outfits only
	class: string?, -- the class that may wear it (nil = every class)
	outfit: ClassLooks.OutfitSpec?, -- the full look (nil: built from color / color2 / parts)
	-- 2026-12-25, outfits only (set from the tables at the end): `body` = who it is cut for (nil: both), `pair` = the same
	-- outfit for the other sex (owning one is owning both, Logic/CosmeticRules.ownsIn), `retiring` = an old block-body outfit
	-- that will leave the game (data only: the shop still sells it)
	body: Sex?,
	pair: string?,
	retiring: boolean?,
	-- owner 2026-12-07: kind "look" only, the creator choice it unlocks (Logic/CharacterLook.FIELDS key, choice id)
	unlock: { field: string, choice: string }?,
}

local LIST: { Def } = {}

local function add(id: string, kind: Kind, price: number, icon: string, color: string, extra: { [string]: any }?)
	local def: any = { id = id, kind = kind, nameKey = `cosmetic.{id}`, price = price, icon = icon, color = color }
	for k, v in (extra or {}) :: { [string]: any } do
		def[k] = v
	end
	table.insert(LIST, def)
end

-- Outfits
add("outfit_ranger", "outfit", 300, "♤", "#3E5B33", { weekly = true, color2 = "#6B4E2E", parts = { "hood", "cape" } })
add(
	"outfit_paladin",
	"outfit",
	450,
	"⬢",
	"#D8D2C0",
	{ weekly = true, color2 = "#C9A45C", parts = { "pauldrons", "cape" } }
)
add("outfit_shadow", "outfit", 450, "◐", "#1E1E26", { weekly = true, color2 = "#5A2A7A", parts = { "hood", "mask" } })
add("outfit_royal", "outfit", 800, "❖", "#6B1F2A", { weekly = true, color2 = "#E8C25A", parts = { "crown", "cape" } })
add(
	"outfit_frost",
	"outfit",
	600,
	"✽",
	"#BFE3F2",
	{ weekly = true, color2 = "#4A8FE7", parts = { "pauldrons", "crown" } }
)
add("outfit_ember", "outfit", 600, "▲", "#7A2A12", { weekly = true, color2 = "#FF8A2A", parts = { "horns", "cape" } })
add("outfit_druid", "outfit", 350, "♧", "#5E7A3A", { weekly = true, color2 = "#A88A5A", parts = { "horns", "hood" } })
add("outfit_saint", "outfit", 900, "☆", "#F4EFE0", { weekly = true, color2 = "#FFD86A", parts = { "halo", "cape" } })
-- Auras
add("aura_gold", "aura", 500, "✽", "#E3BE64", { color2 = "#FFF6D0", weekly = true })
add("aura_frost", "aura", 500, "✽", "#6FD6FF", { color2 = "#FFFFFF", weekly = true })
add("aura_shadow", "aura", 650, "◐", "#7A3AB0", { color2 = "#1E1430", weekly = true })
add("aura_ember", "aura", 650, "▲", "#FF6A2A", { color2 = "#FFC35C", weekly = true })
-- Worn lights (2026-12-22, docs/zespol/postac/DODATKI.md §4). A light of a model is not offered until its model is in the
-- place (Util/LightLook.ready); the offer of the week and the wiki cannot see that, so a new one waits with `wiki = false`
-- and gets `weekly = true` once it is imported (the four models are in since 2026-12-23).
add("light_ogniki", "light", 400, "✽", "#A8D88A", { weekly = true, color2 = "#FFE3A0" })
add("light_latarnia", "light", 500, "✽", "#FFB35C", { weekly = true, color2 = "#3B3F45" })
add("light_swiece", "light", 600, "✽", "#FFC878", { weekly = true, color2 = "#E6D8B8" })
add("light_now", "light", 650, "✽", "#E0E4EC", { weekly = true, color2 = "#BCCDF4" })
add("light_sfera", "light", 800, "✽", "#FFD08A", { weekly = true, color2 = "#B4803A" })
-- Trails
add("trail_spark", "trail", 250, "≈", "#FFE08A", { weekly = true, color2 = "#FF9F1C" })
add("trail_mist", "trail", 250, "≈", "#B8B0FF", { weekly = true, color2 = "#5A4FCF" })
-- Weapon effects
add("weapon_flame", "weapon", 400, "▲", "#FF7A2A", { color2 = "#FFC35C", weekly = true })
add("weapon_frost", "weapon", 400, "✽", "#5FD0FF", { color2 = "#FFFFFF", weekly = true })
add("weapon_holy", "weapon", 500, "☆", "#FFF2B0", { color2 = "#FFFFFF", weekly = true })
-- Q-fabula (2026-12-15, docs/zespol/questy/R01/fabula.md §6): the Thorn of Vael in three stages of the story (the shaft
-- in queensLegacy, the spearhead in coldFire, sworn whole in oathWords): the glow of each stage on the weapon in hand
add("weapon_thorn_shaft", "weapon", 0, "❖", "#9FD18B", { color2 = "#E8C25A", obtain = { quest = "queensLegacy" } })
add("weapon_thorn_head", "weapon", 0, "❖", "#3A6FE8", { color2 = "#E8C25A", obtain = { quest = "coldFire" } })
add("weapon_thorn_whole", "weapon", 0, "❖", "#E8C25A", { color2 = "#CFF6FF", obtain = { quest = "oathWords" } })
-- Pets
add("pet_fox", "pet", 600, "◆", "#D9752E", {
	weekly = true,
	color2 = "#F4EFE0",
	flies = false,
	look = {
		plan = "canine",
		build = { chibi = 1, snout = 0.9, ears = 1.3, tail = 2, mane = 0 },
		colors = { base = "#D9752E", accent = "#F4EFE0", detail = "#3A2A24" },
	},
})
add("pet_owl", "pet", 600, "◆", "#8A6A4A", {
	weekly = true,
	color2 = "#E8D8B0",
	flies = true,
	look = {
		plan = "bird",
		build = { chibi = 1 },
		colors = { base = "#8A6A4A", accent = "#E8D8B0", detail = "#C9A45C", eye = "#FFD23A" },
	},
})
add("pet_dragon", "pet", 1200, "◈", "#3E8A4A", {
	weekly = true,
	color2 = "#E8C25A",
	flies = true,
	look = {
		plan = "dragon",
		build = { chibi = 1 },
		colors = { base = "#3E8A4A", accent = "#E8C25A", detail = "#E8DCC8" },
		materials = { base = "SmoothPlastic", accent = "Fabric", detail = "SmoothPlastic" },
	},
})
add("pet_wisp", "pet", 900, "❖", "#9ED8FF", {
	weekly = true,
	color2 = "#FFFFFF",
	flies = true,
	look = {
		plan = "elemental",
		build = { chibi = 1 },
		colors = { base = "#9ED8FF", accent = "#E4F6FF", detail = "#5A9AC9" },
		materials = { base = "Glass", accent = "Glass", detail = "Glass" },
		glow = "#E4F6FF",
	},
})
add("pet_cat", "pet", 500, "◆", "#4A4A52", {
	weekly = true,
	color2 = "#E8E4DA",
	flies = false,
	look = {
		plan = "canine",
		build = { chibi = 1, snout = 0.45, ears = 1.0, tail = 1, thinTail = 1, mane = 0 },
		colors = { base = "#4A4A52", accent = "#E8E4DA", detail = "#2A2A30" },
		parts = { "whiskers" },
	},
})
add("pet_frog", "pet", 400, "◆", "#5EA83A", {
	weekly = true,
	color2 = "#E8D85A",
	flies = false,
	look = {
		plan = "toad",
		build = { chibi = 1 },
		colors = { base = "#5EA83A", accent = "#E8D85A", detail = "#3A6A24" },
		materials = { base = "SmoothPlastic" },
	},
})

-- Mount skins (S97): the look of every mount the character owns (Logic/Mounts.lookWith). Sold ones like mid-range
-- cosmetics; Morvane's and Azgor's from their bosses (Data/Mounts.BOSS_DROPS), two from quests (Reward.cosmetic).
add("mountskin_dapple", "mountskin", 350, "»", "#B8A27A", {
	weekly = true,
	color2 = "#6E3226",
	skin = { colors = { base = "#B8B4AC", accent = "#E4E0D6", detail = "#5A3E24" } },
})
add("mountskin_raven", "mountskin", 500, "»", "#24222A", {
	weekly = true,
	color2 = "#C8CCD2",
	skin = {
		colors = { base = "#24222A", accent = "#1E1E24", detail = "#2E2A30", trim = "#C8CCD2" },
		materials = { accent = "SmoothPlastic" },
	},
})
add("mountskin_ivory", "mountskin", 700, "»", "#E8E0CC", {
	weekly = true,
	color2 = "#6E1F2E",
	skin = {
		colors = { base = "#E8E0CC", accent = "#D8CCB0", cloth = "#6E1F2E", trim = "#D4AF37" },
		parts = { "caparison" },
	},
})
add("mountskin_herald", "mountskin", 900, "»", "#E8E4DA", {
	weekly = true,
	color2 = "#B0202A",
	skin = {
		colors = { base = "#E8E4DA", accent = "#D8D0C0", cloth = "#B0202A", trim = "#D4AF37" },
		parts = { "caparison", "plume" },
	},
})
add("mountskin_shade", "mountskin", 0, "◐", "#4A4850", {
	color2 = "#9FE0B8",
	obtain = { boss = "morvane" },
	skin = {
		colors = { base = "#4A4850", accent = "#9FE0B8", cloth = "#24222A", eye = "#B8F5D0" },
		materials = { accent = "Neon" },
		parts = { "caparisonTorn" },
	},
})
add("mountskin_cinder", "mountskin", 0, "▲", "#6A6460", {
	color2 = "#FF7A2A",
	obtain = { boss = "azgor" },
	skin = {
		colors = { base = "#6A6460", accent = "#2E2826", detail = "#2A2422", trim = "#3E3634" },
		parts = { "emberCracks" },
		glow = "#FF7A2A",
	},
})
add("mountskin_meadow", "mountskin", 0, "♧", "#8A4A26", {
	color2 = "#50633A",
	obtain = { quest = "side_stable_ride" },
	skin = {
		colors = { base = "#8A4A26", accent = "#5A2E18", cloth = "#50633A" },
		parts = { "caparison", "wreath" },
	},
})
add("mountskin_dragonslayer", "mountskin", 0, "◈", "#8E949C", {
	color2 = "#2C4A38",
	obtain = { quest = "vaelgrath" },
	skin = {
		colors = { base = "#5A5E66", accent = "#2E3138", trim = "#A8AEB6", cloth = "#9FD8F5" },
		parts = { "peytral", "chamfron" },
	},
})
-- S105: the reward of the story's finale (firstSpring): pale green cloth with white flowers, a wreath of field flowers
-- by the bridle
add("mountskin_spring", "mountskin", 0, "♧", "#B8E07A", {
	color2 = "#F4F0E8",
	obtain = { quest = "firstSpring" },
	skin = {
		colors = { cloth = "#9CCB6A", trim = "#F4F0E8", accent = "#E8D8B0" },
		parts = { "caparison", "wreath" },
	},
})

-- S106: the reward of the Dusk Lanterns arc (side_lastLight since Q-poboczne): ash-grey coat, a navy caparison with a silver lantern
-- trim, black tack and a cold bluish mane
add("mountskin_lantern", "mountskin", 0, "◊", "#8A8884", {
	color2 = "#7FB8FF",
	obtain = { quest = "side_lastLight" },
	skin = {
		colors = { base = "#8A8884", accent = "#9FB8D8", detail = "#1A1A1E", cloth = "#1E2A4A", trim = "#C8CCD4" },
		parts = { "caparison" },
	},
})

-- S121: VIP cosmetics of the month (DESIGN-17 §2): given for good to an account with VIP in that UTC month.
add("aura_vip_hearth", "aura", 0, "✽", "#FFB04A", { color2 = "#FFE3A0", obtain = { vipMonth = "202611" } })
add("trail_vip_snowfall", "trail", 0, "✽", "#EAF6FF", { color2 = "#9ED8FF", obtain = { vipMonth = "202612" } })
add("weapon_vip_starlight", "weapon", 0, "☆", "#7C8CFF", { color2 = "#E8ECFF", obtain = { vipMonth = "202701" } })
add("aura_vip_bloodrose", "aura", 0, "♧", "#F06C9B", { color2 = "#7CC46A", obtain = { vipMonth = "202702" } })
add("trail_vip_thaw", "trail", 0, "≈", "#8FD18B", { color2 = "#E8F6E0", obtain = { vipMonth = "202703" } })
add("outfit_vip_herald", "outfit", 0, "❖", "#1F2E5A", {
	color2 = "#E8C25A",
	parts = { "cape", "crown" },
	obtain = { vipMonth = "202704" },
})

-- S123 (DESIGN-17 §4): marks, gestures, effects and dyes. Prices in the ranges of KATALOG.md (frames 100-300, chat
-- frames 100-250, titles 100-250, emotes 50-150, level-up effects 250-600, dyes 30-60); S131 reviews them.
-- Portrait frames
add("frame_bronze", "frame", 100, "□", "#9A6A3A", {
	weekly = true,
	color2 = "#C8955A",
	frame = { stroke = "#9A6A3A", stroke2 = "#C8955A", thickness = 3 },
})
add("frame_silver", "frame", 150, "❖", "#A8AEB6", {
	weekly = true,
	color2 = "#E8ECF0",
	frame = { stroke = "#A8AEB6", stroke2 = "#E8ECF0", thickness = 3, ornament = "❖" },
})
add("frame_runic", "frame", 200, "◈", "#1E2A4A", {
	weekly = true,
	color2 = "#7FB8FF",
	frame = { stroke = "#1E2A4A", stroke2 = "#7FB8FF", thickness = 4, ornament = "◈", glow = true },
})
add("frame_thorns", "frame", 250, "♧", "#1A1A1E", {
	weekly = true,
	color2 = "#2F4A2A",
	frame = { stroke = "#1A1A1E", stroke2 = "#3E6A34", thickness = 4, ornament = "♧" },
})
add("frame_royal", "frame", 300, "❖", "#E8C25A", {
	weekly = true,
	color2 = "#6B1F2A",
	frame = { stroke = "#E8C25A", stroke2 = "#6B1F2A", thickness = 5, ornament = "❖", glow = true },
})
-- Q-nagrody (2026-12-16, docs/zespol/questy/R01/nagrody.md proposal 8, owner: the chronicle's look on the account): one
-- portrait frame per region for all its side arcs (the region's title, side_region_<region>, stays on the character)
add("frame_region_meadows", "frame", 0, "✽", "#5E8A3A", {
	color2 = "#E8C25A",
	frame = { stroke = "#5E8A3A", stroke2 = "#E8C25A", thickness = 4, ornament = "✽" },
	obtain = { region = "meadows" },
})
add("frame_region_duskwood", "frame", 0, "◈", "#3A2E5A", {
	color2 = "#CFC8F0",
	frame = { stroke = "#3A2E5A", stroke2 = "#CFC8F0", thickness = 4, ornament = "◈", glow = true },
	obtain = { region = "duskwood" },
})
add("frame_region_ashen", "frame", 0, "▲", "#4A2418", {
	color2 = "#FF8A3A",
	frame = { stroke = "#4A2418", stroke2 = "#FF8A3A", thickness = 4, ornament = "▲", glow = true },
	obtain = { region = "ashen" },
})
add("frame_region_frostpeak", "frame", 0, "✽", "#2A4A6A", {
	color2 = "#CFF6FF",
	frame = { stroke = "#2A4A6A", stroke2 = "#CFF6FF", thickness = 5, ornament = "✽", glow = true },
	obtain = { region = "frostpeak" },
})
-- Chat frames
-- Bought titles (Data/Titles req { kind = "cosmetic", id })
add("title_pilgrim", "title", 100, "¶", "#CDBB94", { weekly = true, title = "pilgrim" })
add("title_lorekeeper", "title", 150, "¶", "#9FC3E8", { weekly = true, title = "lorekeeper" })
add("title_oathbound", "title", 200, "¶", "#D8C27A", { weekly = true, title = "oathbound" })
add("title_nightwatch", "title", 200, "¶", "#7F8FB8", { weekly = true, title = "nightwatch" })
add("title_highborn", "title", 250, "¶", "#E0B0D8", { weekly = true, title = "highborn" })
-- Emotes (Data/Emotes); the first two belong to every account
add("emote_wave", "emote", 0, "□", "#CFC6B0", { free = true, emote = "wave" })
add("emote_point", "emote", 0, "☞", "#CFC6B0", { free = true, emote = "point" })
-- 2026-12-12 (owner: better emotes): the everyday answers belong to every account too
add("emote_nod", "emote", 0, "↑", "#CFC6B0", { free = true, emote = "nod" })
add("emote_headshake", "emote", 0, "↓", "#CFC6B0", { free = true, emote = "headshake" })
add("emote_laugh", "emote", 0, "◆", "#E8C25A", { free = true, emote = "laugh" })
add("emote_clap", "emote", 0, "◆", "#E8C25A", { free = true, emote = "clap" })
add("emote_shrug", "emote", 0, "◆", "#CFC6B0", { free = true, emote = "shrug" })
add("emote_bow", "emote", 50, "○", "#C9A45C", { weekly = true, emote = "bow" })
add("emote_salute", "emote", 50, "⇔", "#A8AEB6", { weekly = true, emote = "salute" })
add("emote_kneel", "emote", 80, "○", "#9FC3E8", { weekly = true, emote = "kneel" })
add("emote_cheer", "emote", 80, "▲", "#E8C25A", { weekly = true, emote = "cheer" })
add("emote_ponder", "emote", 100, "?", "#B8A8D8", { weekly = true, emote = "ponder" })
add("emote_sit", "emote", 120, "□", "#8A7A6A", { weekly = true, emote = "sit" })
-- 2026-12-12 (owner: better emotes)
add("emote_beckon", "emote", 50, "☞", "#C9A45C", { weekly = true, emote = "beckon" })
add("emote_facepalm", "emote", 60, "◆", "#B8A8D8", { weekly = true, emote = "facepalm" })
add("emote_stretch", "emote", 60, "◆", "#9FC3E8", { weekly = true, emote = "stretch" })
add("emote_lookout", "emote", 60, "◎", "#A8AEB6", { weekly = true, emote = "lookout" })
add("emote_flex", "emote", 80, "◆", "#E8A05A", { weekly = true, emote = "flex" })
add("emote_sad", "emote", 80, "◆", "#8FCBFF", { weekly = true, emote = "sad" })
add("emote_heart", "emote", 100, "♡", "#FF5C7A", { weekly = true, emote = "heart" })
add("emote_joy", "emote", 100, "✽", "#FFE38A", { weekly = true, emote = "joy" })
add("emote_nap", "emote", 120, "◐", "#9FB8D8", { weekly = true, emote = "nap" })
add("emote_meditate", "emote", 140, "○", "#B8E0FF", { weekly = true, emote = "meditate" })
add("emote_jig", "emote", 150, "♪", "#E8C25A", { weekly = true, emote = "jig" })
add("emote_dance", "emote", 150, "♪", "#FF8AC8", { weekly = true, emote = "dance" })
add("emote_dance2", "emote", 150, "♪", "#8AD0FF", { weekly = true, emote = "dance2" })
add("emote_dance3", "emote", 150, "♬", "#B8FF8A", { weekly = true, emote = "dance3" })
-- Level-up effects (EffectsController; nothing equipped = the gold pillar of S22)
add("levelup_radiance", "levelup", 250, "✽", "#FFF6DC", {
	weekly = true,
	color2 = "#F4D98A",
	levelup = { style = "sunrise", color = "#FFF6DC", color2 = "#F4D98A" },
})
add("levelup_runes", "levelup", 350, "◈", "#7FB8FF", {
	weekly = true,
	color2 = "#D8E0EA",
	levelup = { style = "runes", color = "#7FB8FF", color2 = "#D8E0EA" },
})
add("levelup_embers", "levelup", 400, "▲", "#FF7A2A", {
	weekly = true,
	color2 = "#FFD08A",
	levelup = { style = "eruption", color = "#FF7A2A", color2 = "#FFD08A" },
})
add("levelup_frost", "levelup", 400, "✽", "#9ED8FF", {
	weekly = true,
	color2 = "#E4F6FF",
	levelup = { style = "icecrown", color = "#9ED8FF", color2 = "#E4F6FF" },
})
-- Dyes (the worn outfit's colours; kept for good, DECYZJE S123)
add("dye_crimson", "dye", 30, "◐", "#7A1E22", { color2 = "#C9A45C", dye = { main = "#7A1E22", second = "#C9A45C" } })
add("dye_azure", "dye", 30, "◐", "#1F4E8C", { color2 = "#D8D2C0", dye = { main = "#1F4E8C", second = "#D8D2C0" } })
add("dye_forest", "dye", 30, "◐", "#2F4A2A", { color2 = "#8A6A3A", dye = { main = "#2F4A2A", second = "#8A6A3A" } })
add("dye_onyx", "dye", 40, "◐", "#1A1A1E", { color2 = "#7A7A86", dye = { main = "#1A1A1E", second = "#7A7A86" } })
add("dye_ivory", "dye", 40, "◐", "#E8E0CC", { color2 = "#8A6A3A", dye = { main = "#E8E0CC", second = "#8A6A3A" } })
add("dye_gold", "dye", 60, "◐", "#B8902E", { color2 = "#3A2A1A", dye = { main = "#B8902E", second = "#3A2A1A" } })

-- S123: only in the starter packs (Data/Products.starterPacks), never sold alone. The wayfarer's cloak is an outfit
-- with a cape (there is no cape kind) and, like every outfit of this session, for every class (S132 adds `class`).
add("outfit_wayfarer", "outfit", 0, "✽", "#4A3E2E", {
	color2 = "#7A2E22",
	parts = { "hood", "cape" },
	obtain = { pack = "starter_wanderer" },
})
add("pet_hound", "pet", 0, "◆", "#8A7A6A", {
	color2 = "#E8E0CC",
	flies = false,
	obtain = { pack = "starter_wanderer" },
	look = {
		plan = "canine",
		build = { chibi = 1, snout = 1.1, ears = 0.8, tail = 1.6, mane = 0 },
		colors = { base = "#8A7A6A", accent = "#E8E0CC", detail = "#3A2E24" },
	},
})
add("aura_valor", "aura", 0, "★", "#5BA8FF", { color2 = "#FFFFFF", obtain = { pack = "starter_hero" } })

-- S128 (DESIGN-17 §6): the arena cosmetics, never sold for shards (price 0, obtain.arena): bought with Arena Tokens at
-- the Arena Master (Data/Arena.SHOP) or given as a season reward (Data/Arena.SEASON_REWARDS). On the wiki with the
-- arena article (S131).
add("frame_gladiator", "frame", 0, "⇔", "#8A5A2A", {
	color2 = "#D9B26A",
	obtain = { arena = "shop" },
	frame = { stroke = "#8A5A2A", stroke2 = "#D9B26A", thickness = 4, ornament = "⇔" },
})
add("title_ironwill", "title", 0, "¶", "#B8B2A6", { obtain = { arena = "shop" }, title = "ironwill" })
add("title_sandveteran", "title", 0, "¶", "#D9B26A", { obtain = { arena = "shop" }, title = "sandveteran" })
add("aura_gladiator", "aura", 0, "⇔", "#D9A441", { color2 = "#8A5A2A", obtain = { arena = "shop" } })
-- 2026-12-09 (owner: the arena shop needs things worth the tokens): the exclusive looks of the arena, only for Arena
-- Tokens (Data/Arena.SHOP group "look"): two weapon effects (a gradient from color to color2, sparks and a glow,
-- Util/CosmeticLook.applyWeapon) and a gladiator's barding for every mount
add("weapon_gladiator", "weapon", 0, "⇔", "#E0A040", { color2 = "#FFE6A0", obtain = { arena = "shop" } })
add("weapon_arenastar", "weapon", 0, "★", "#FFD23A", { color2 = "#6AF0FF", obtain = { arena = "shop" } })
add("mountskin_gladiator", "mountskin", 0, "⇔", "#5A3E24", {
	color2 = "#D9A441",
	obtain = { arena = "shop" },
	skin = {
		colors = { base = "#5A3E24", accent = "#3A2A18", detail = "#2A1E14", cloth = "#7A2E1E", trim = "#D9A441" },
		materials = { detail = "Metal" },
		parts = { "peytral", "chamfron" },
	},
})
-- 2026-12-15 arena_ranking_wdr (audit P2/P5): the S128 season frame and aura are the first season set (Data/Arena
-- SEASON_LOOKS "sand"), with the arena's crossed swords instead of the clover
add("frame_arena_season", "frame", 0, "⇔", "#C9D1D9", {
	color2 = "#8A9098",
	obtain = { arena = "season" },
	frame = { stroke = "#C9D1D9", stroke2 = "#8A9098", thickness = 5, ornament = "⇔", glow = true },
})
add("aura_arena_season", "aura", 0, "⇔", "#8CCB4A", { color2 = "#FFE9A0", obtain = { arena = "season" } })
-- 2026-12-15 arena_ranking_wdr (owner accepted audit P5): the other season sets, one a month in turn (Data/Arena
-- SEASON_LOOKS), each a frame and an aura with the set's sign; Diamond's own ice aura and the Grandmaster's weapon
-- look. Never sold (obtain.arena = "season"), looks only.
for _, set in
	{
		{ id = "frost", sign = "✽", frame = { "#BFE4FF", "#5A86B0" }, aura = { "#A8DCFF", "#F2FAFF" } },
		{ id = "ember", sign = "▲", frame = { "#E08A3A", "#6A3418" }, aura = { "#FF7A5A", "#FFE08A" } },
		{ id = "storm", sign = "※", frame = { "#9A8CFF", "#3A3478" }, aura = { "#8C7CFF", "#E6ECFF" } },
		{ id = "moon", sign = "◐", frame = { "#D6DAF0", "#4A5488" }, aura = { "#B0B4F0", "#5A68B8" } },
		{ id = "crown", sign = "❖", frame = { "#F2C94E", "#7A5A18" }, aura = { "#D9A0FF", "#FFF0B0" } },
	} :: { any }
do
	add(`frame_arena_{set.id}`, "frame", 0, set.sign, set.frame[1], {
		color2 = set.frame[2],
		obtain = { arena = "season" },
		frame = { stroke = set.frame[1], stroke2 = set.frame[2], thickness = 5, ornament = set.sign, glow = true },
	})
	add(
		`aura_arena_{set.id}`,
		"aura",
		0,
		set.sign,
		set.aura[1],
		{ color2 = set.aura[2], obtain = { arena = "season" } }
	)
end
add("aura_arena_diamond", "aura", 0, "◆", "#3AE0E0", { color2 = "#D8FBFF", obtain = { arena = "season" } })
add("weapon_arena_grandmaster", "weapon", 0, "❖", "#B04AE0", { color2 = "#F4D8FF", obtain = { arena = "season" } })

-- S129 (DESIGN-17 §7): the frame of the top 10 of a Blood Moon region, never sold (obtain.event); on the wiki with the
-- Blood Moon article (S131).
add("frame_bloodmoon", "frame", 0, "◐", "#8E1A22", {
	color2 = "#2A0A0E",
	obtain = { event = "bloodmoon" },
	frame = { stroke = "#8E1A22", stroke2 = "#D04A3A", thickness = 5, ornament = "◐", glow = true },
})

-- S130 (DESIGN-17 §8): the Champion's Tournament rewards, never sold (obtain.event = "tourney"): the champion's aura
-- (a bright golden crown of light, CosmeticLook.applyAura from the colours) and the finalist's frame (dark silver with
-- crossed swords). On the wiki with the tournament article (S131).
add("aura_champion", "aura", 0, "❖", "#FFF4D6", { color2 = "#F2C14E", obtain = { event = "tourney" } })
add("frame_tourney", "frame", 0, "⇔", "#6E7480", {
	color2 = "#C9CED6",
	obtain = { event = "tourney" },
	frame = { stroke = "#6E7480", stroke2 = "#C9CED6", thickness = 5, ornament = "⇔", glow = true },
})

-- S134k (DESIGN-15 §3.3): the hunting contracts' cosmetics, never sold for shards (price 0): the title and the frame of
-- the Huntmaster's shop (Hunter's Marks, Data/HuntShop; obtain.hunt) and the title of the 99th contract (its reward).
-- Procedural like the arena's (no pictures yet).
add("title_bountyhunter", "title", 0, "¶", "#A8743A", { obtain = { hunt = "shop" }, title = "bountyhunter" })
add("frame_trophy", "frame", 0, "↗", "#6B5A2E", {
	color2 = "#C9A45C",
	obtain = { hunt = "shop" },
	frame = { stroke = "#6B5A2E", stroke2 = "#C9A45C", thickness = 4, ornament = "↗" },
})
add("title_huntlord", "title", 0, "¶", "#7FA04A", { obtain = { quest = "contract_99" }, title = "huntlord" })

-- Hunter A P5 (lowca/A/PROJEKT.md §6): the Trophy cosmetics of the Huntmaster's shop (Trophies, obtain.hunt =
-- "trophy"; Data/HuntShop currency "trophy"): untradeable dyes, a level-up effect and a frame. Never sold for shards or Robux
-- (price 0, tests/paywall.spec, tests/huntshop.spec). Procedural like the arena's (no pictures yet).
add("dye_huntgreen", "dye", 0, "◐", "#3F5A34", {
	color2 = "#C9A45C",
	obtain = { hunt = "trophy" },
	dye = { main = "#3F5A34", second = "#C9A45C" },
})
add("dye_trophybronze", "dye", 0, "◐", "#8A6A3A", {
	color2 = "#E8D8A0",
	obtain = { hunt = "trophy" },
	dye = { main = "#8A6A3A", second = "#E8D8A0" },
})
add("dye_falconblue", "dye", 0, "◐", "#5C6E86", {
	color2 = "#E8E0CC",
	obtain = { hunt = "trophy" },
	dye = { main = "#5C6E86", second = "#E8E0CC" },
})
add("levelup_quarry", "levelup", 0, "↗", "#E8C25A", {
	color2 = "#8FD18B",
	obtain = { hunt = "trophy" },
	levelup = { style = "antlers", color = "#E8C25A", color2 = "#8FD18B" },
})
add("frame_bountyseal", "frame", 0, "❖", "#8A6A3A", {
	color2 = "#FFC94D",
	obtain = { hunt = "trophy" },
	frame = { stroke = "#8A6A3A", stroke2 = "#FFC94D", thickness = 5, ornament = "❖", glow = true },
})

-- S151 (docs/DESIGN.md §20b): achievement rewards, never sold (price 0, obtain.achievement = the achievement id, never in
-- the offer of the week). Looks from the existing fields only; off the wiki until S151b.
add("frame_elitehunter", "frame", 0, "✽", "#5A3A2A", {
	color2 = "#D9A441",
	obtain = { achievement = "elite3" },
	wiki = false,
	frame = { stroke = "#5A3A2A", stroke2 = "#D9A441", thickness = 4, ornament = "✽", glow = true },
})
add("levelup_gatherer", "levelup", 0, "♧", "#8FD18B", {
	color2 = "#E8D8A0",
	obtain = { achievement = "gather3" },
	wiki = false,
	levelup = { style = "bloom", color = "#8FD18B", color2 = "#E8D8A0" },
})
add("aura_ancestorfrost", "aura", 0, "✽", "#7FE8D2", {
	color2 = "#2F6F86",
	obtain = { achievement = "worldBoss3" },
	wiki = false,
})
-- owner 2026-12-15: the series of days' milestones 14 and 30 (Data/Achievements streak14 / streak30)
add("frame_streak", "frame", 0, "★", "#6B4A2B", {
	color2 = "#E8C25A",
	obtain = { achievement = "streak14" },
	wiki = false,
	frame = { stroke = "#6B4A2B", stroke2 = "#E8C25A", thickness = 4, ornament = "★", glow = true },
})
add("levelup_streak", "levelup", 0, "★", "#FFC860", {
	color2 = "#FF8A3A",
	obtain = { achievement = "streak30" },
	wiki = false,
	levelup = { style = "flamewheel", color = "#FFC860", color2 = "#FF8A3A" },
})
-- alchemia: kociol (2026-12-15): "Cauldron Vapours", every recipe of the Book of Alchemy found (achievement cauldron3)
add("aura_cauldron", "aura", 0, "◊", "#5AE0A8", {
	color2 = "#9A6BFF",
	obtain = { achievement = "cauldron3" },
	wiki = false,
})

-- S152 (docs/DESIGN.md §21b): the rewards of season pass 1 "Season of Frost" (Data/Seasons), never sold (price 0,
-- obtain.season, never in the offer of the week), kept for good after the season. Cold blues, silver and navy; looks
-- from the existing fields only. Off the wiki until S152b.
-- Free track
add("emote_s1_breath", "emote", 0, "✽", "#CFE3F2", { obtain = { season = "s1" }, wiki = false, emote = "breath" })
add("dye_s1_glacier", "dye", 0, "◐", "#9FC8E8", {
	color2 = "#E8F2FA",
	obtain = { season = "s1" },
	wiki = false,
	dye = { main = "#9FC8E8", second = "#E8F2FA" },
})
add("frame_s1_rime", "frame", 0, "✽", "#A8C4DC", {
	color2 = "#EAF4FC",
	obtain = { season = "s1" },
	wiki = false,
	frame = { stroke = "#A8C4DC", stroke2 = "#EAF4FC", thickness = 4, ornament = "✽" },
})
add("levelup_s1_hoarfrost", "levelup", 0, "✽", "#BFE3FF", {
	color2 = "#F4FAFF",
	obtain = { season = "s1" },
	wiki = false,
	levelup = { style = "hoarfrost", color = "#BFE3FF", color2 = "#F4FAFF" },
})
add("title_s1_veteran", "title", 0, "¶", "#B8D4EC", { obtain = { season = "s1" }, wiki = false, title = "s1_veteran" })
-- Premium track
add("frame_s1_hoarfrost", "frame", 0, "☆", "#1E2A4A", {
	color2 = "#C9D8E8",
	obtain = { season = "s1" },
	wiki = false,
	frame = { stroke = "#1E2A4A", stroke2 = "#C9D8E8", thickness = 5, ornament = "☆", glow = true },
})
add("emote_s1_brushfrost", "emote", 0, "✽", "#C9D8E8", {
	obtain = { season = "s1" },
	wiki = false,
	emote = "brushfrost",
})
add("dye_s1_midnight", "dye", 0, "◐", "#1A2440", {
	color2 = "#B8C4D4",
	obtain = { season = "s1" },
	wiki = false,
	dye = { main = "#1A2440", second = "#B8C4D4" },
})
add("trail_s1_snowdrift", "trail", 0, "≈", "#A8E6FF", {
	color2 = "#3F7FC0",
	obtain = { season = "s1" },
	wiki = false,
})
add("title_s1_frostwarden", "title", 0, "¶", "#8FC8F0", {
	obtain = { season = "s1" },
	wiki = false,
	title = "s1_frostwarden",
})
add("outfit_s1_frostwarden", "outfit", 0, "✽", "#1E2A4A", {
	color2 = "#C9D8E8",
	parts = { "pauldrons", "cape", "hood" },
	obtain = { season = "s1" },
	wiki = false,
})
add("weapon_s1_rime", "weapon", 0, "✽", "#DDF2FF", { color2 = "#9ED8FF", obtain = { season = "s1" }, wiki = false })
add("mountskin_s1_frost", "mountskin", 0, "✽", "#D8E0E8", {
	color2 = "#1E2A4A",
	obtain = { season = "s1" },
	wiki = false,
	skin = {
		colors = { base = "#D8E0E8", accent = "#B8C4D4", detail = "#2A3040", cloth = "#1E2A4A", trim = "#C9D8E8" },
		parts = { "caparison", "plume" },
	},
})
add("pet_s1_snowfox", "pet", 0, "◆", "#EEF2F6", {
	color2 = "#9FB8D0",
	flies = false,
	obtain = { season = "s1" },
	wiki = false,
	look = {
		plan = "canine",
		build = { chibi = 1, snout = 0.9, ears = 1.3, tail = 2.2, mane = 0 },
		colors = { base = "#EEF2F6", accent = "#C9D8E8", detail = "#2A3040" },
	},
})
add("levelup_s1_aurora", "levelup", 0, "✽", "#8FE0D0", {
	color2 = "#A8B8FF",
	obtain = { season = "s1" },
	wiki = false,
	levelup = { style = "curtain", color = "#8FE0D0", color2 = "#A8B8FF" },
})
add("aura_s1_winterheart", "aura", 0, "✽", "#CFE8FF", {
	color2 = "#4A6FB0",
	obtain = { season = "s1" },
	wiki = false,
})

-- powroty/przepustka 2026-12-15 ("Przepustka 2.0", Data/Seasons): season 1 grows to 50 tiers with a reward on every
-- free tier, season 2 "Wolf Night" (dusk violet, moon silver, night navy), and each season's star aura (STARS.reward
-- season stars, both tracks). Looks from the existing fields only; never sold (price 0, obtain.season).
local function season(id: string, kind: Kind, icon: string, color: string, extra: { [string]: any }?)
	local obtain = { season = string.match(id, "_(s%d+)_") }
	local fields: { [string]: any } = { obtain = obtain, wiki = false }
	for k, v in (extra or {}) :: { [string]: any } do
		fields[k] = v
	end
	add(id, kind, 0, icon, color, fields)
end
local function frame(id: string, icon: string, stroke: string, stroke2: string, thickness: number, glow: boolean?)
	season(id, "frame", icon, stroke, {
		color2 = stroke2,
		frame = { stroke = stroke, stroke2 = stroke2, thickness = thickness, ornament = icon, glow = glow },
	})
end
local function dye(id: string, main: string, second: string)
	season(id, "dye", "◐", main, { color2 = second, dye = { main = main, second = second } })
end
local function levelup(id: string, icon: string, style: string, color: string, color2: string)
	season(id, "levelup", icon, color, { color2 = color2, levelup = { style = style, color = color, color2 = color2 } })
end
local function canine(
	id: string,
	icon: string,
	base: string,
	accent: string,
	detail: string,
	build: { [string]: number }
)
	season(id, "pet", icon, base, {
		color2 = accent,
		flies = false,
		look = { plan = "canine", build = build, colors = { base = base, accent = accent, detail = detail } },
	})
end
local function seasonTitle(id: string, color: string)
	season(`title_{id}`, "title", "¶", color, { title = id })
end
-- Season 1: the free track's new tiers
dye("dye_s1_icicle", "#DDEEFA", "#6F9CC8")
frame("frame_s1_icicle", "✽", "#6F9CC8", "#EAF6FF", 3)
levelup("levelup_s1_snowfall", "✽", "blizzard", "#EAF6FF", "#6F9CC8")
canine(
	"pet_s1_snowpup",
	"◆",
	"#F2F6FA",
	"#B8CCE0",
	"#2A3040",
	{ chibi = 1.15, snout = 0.8, ears = 1.1, tail = 1.6, mane = 0.4 }
)
season("aura_s1_frostmist", "aura", "✽", "#A8C8C8", { color2 = "#E8F4FF" })
-- Season 1: the premium track's new tiers
dye("dye_s1_aurora", "#2E3F7A", "#8FE0D0")
season("trail_s1_aurora", "trail", "≈", "#8FE0D0", { color2 = "#A8B8FF" })
seasonTitle("s1_icebound", "#9ED8FF")
season("weapon_s1_glacier", "weapon", "✽", "#9ED8FF", { color2 = "#2E5FA0" })
canine(
	"pet_s1_icewolf",
	"◆",
	"#DDE8F2",
	"#8FB0D0",
	"#1E2A4A",
	{ chibi = 0.85, snout = 1.1, ears = 1.2, tail = 1.9, mane = 1 }
)
-- Season 1: the star aura
season("aura_s1_starfrost", "aura", "★", "#88B0E8", { color2 = "#E8F4FF" })
-- Season 2 "Wolf Night": free track
season("emote_s2_howl", "emote", "◆", "#B8B0D8", { emote = "howl" })
frame("frame_s2_fang", "◐", "#4A3A6A", "#D8D4E8", 4)
dye("dye_s2_dusk", "#5A4A7A", "#D8C8E8")
seasonTitle("s2_tracker", "#B8A8D8")
levelup("levelup_s2_moonglow", "◐", "phases", "#D8E0F8", "#8A7AC8")
season("outfit_s2_tracker", "outfit", "◆", "#4A4A5A", { color2 = "#8A7A9A", parts = { "hood", "cape" } })
season("trail_s2_pawprints", "trail", "≈", "#A89878", { color2 = "#5A4A7A" })
canine(
	"pet_s2_wolfpup",
	"◆",
	"#8A8A9A",
	"#D8D8E0",
	"#2A2A34",
	{ chibi = 1.2, snout = 0.8, ears = 1.2, tail = 1.5, mane = 0.5 }
)
dye("dye_s2_silverfur", "#B8BCC8", "#4A4A5A")
seasonTitle("s2_veteran", "#C8C0E0")
frame("frame_s2_howl", "◐", "#2A2440", "#B8B0D8", 5)
season("aura_s2_duskmist", "aura", "◐", "#8A7AC8", { color2 = "#2A2440" })
-- Season 2: premium track
frame("frame_s2_moon", "◐", "#1E1E3A", "#E8E8F8", 5, true)
dye("dye_s2_bloodmoon", "#6A1E2A", "#D8C8B8")
season("emote_s2_wolfbow", "emote", "◆", "#8A7AC8", { emote = "wolfbow" })
dye("dye_s2_mist", "#A8A0C8", "#3A3458")
seasonTitle("s2_moonhunter", "#D8D4F0")
frame("frame_s2_silver", "★", "#8A90A8", "#E8ECF4", 4)
levelup("levelup_s2_moonfire", "◐", "eclipse", "#C8D0FF", "#6A5AC8")
frame("frame_s2_stars", "★", "#1A1A30", "#FFE8A8", 4, true)
dye("dye_s2_navy", "#1A2040", "#A8B0C8")
levelup("levelup_s2_howl", "◆", "howl", "#B8A8E8", "#3A2E68")
frame("frame_s2_fireflies", "★", "#5A6A3A", "#E8F0A8", 4, true)
seasonTitle("s2_nightwarden", "#A8A0E8")
season(
	"outfit_s2_wolfnight",
	"outfit",
	"◐",
	"#2A2440",
	{ color2 = "#B8B0D8", parts = { "pauldrons", "cape", "hood" } }
)
dye("dye_s2_frostfur", "#DDE4F0", "#5A6A8A")
season("weapon_s2_iceedge", "weapon", "✽", "#3FA8E0", { color2 = "#DDF2FF" })
frame("frame_s2_crescent", "◐", "#3A2E58", "#E8D8A8", 4)
dye("dye_s2_shadow", "#3A3458", "#1A1626")
levelup("levelup_s2_moonrise", "◐", "moonrise", "#E8E8FF", "#8A7AC8")
seasonTitle("s2_packleader", "#C8B8F0")
season("pet_s2_nightowl", "pet", "◆", "#4A4A6A", {
	color2 = "#C8C0E0",
	flies = true,
	look = {
		plan = "bird",
		build = { chibi = 1 },
		colors = { base = "#4A4A6A", accent = "#C8C0E0", detail = "#8A7AC8", eye = "#E8E8FF" },
	},
})
dye("dye_s2_eclipse", "#14121E", "#C8A85A")
frame("frame_s2_shadow", "◐", "#14121E", "#5A4A8A", 5)
frame("frame_s2_wolfking", "❖", "#2A2440", "#E8C878", 6, true)
levelup("levelup_s2_aurora", "★", "arch", "#8FE0D0", "#B8A8FF")
season("outfit_s2_alpha", "outfit", "◆", "#1E1E2E", { color2 = "#C8C8D8", parts = { "pauldrons", "cape", "horns" } })
season("trail_s2_aurora", "trail", "≈", "#D08FE0", { color2 = "#8FE0D0" })
seasonTitle("s2_alpha", "#E8D8A8")
dye("dye_s2_starlight", "#FFF2C8", "#8A7AC8")
season("aura_s2_nightheart", "aura", "◐", "#4A5AC8", { color2 = "#B8A8FF" })
canine(
	"pet_s2_duskwolf",
	"◆",
	"#4A4458",
	"#B8B0D8",
	"#E8E0FF",
	{ chibi = 0.8, snout = 1.15, ears = 1.25, tail = 2, mane = 1.2 }
)
-- Season 2: the star aura
season("aura_s2_starnight", "aura", "★", "#FFB8E8", { color2 = "#6A5AC8" })

-- S155 (docs/DESIGN.md §20 "Samouczek"): the title of the tutorial reward at level 5 (Data/Tutorial.REWARD), never sold
-- (price 0, obtain.tutorial, never in the offer of the week); on the wiki with the next bulk data refresh.
add("title_firststeps", "title", 0, "¶", "#C9B48A", { obtain = { tutorial = true }, title = "firststeps" })
-- start-R02 (audit "pierwsza godzina" P5): the level 7 gift (Data/Tutorial.GIFTS cosmetic), a trail in the colours of
-- Mira's scouts (the existing trail look, no new model), never sold (price 0, obtain.tutorial).
add("trail_scout", "trail", 0, "≈", "#7FA36A", { color2 = "#D9C79A", obtain = { tutorial = true } })

-- powroty/logowanie 2026-12-15: the title of field 14 of the Wanderer's Calendar (Data/LoginReward.milestones), never
-- sold (price 0, obtain.login, never in the offer of the week).
add("title_faithful", "title", 0, "¶", "#D9B26A", { obtain = { login = true }, title = "faithful" })

-- S132 (DESIGN-17 §9a): class outfits. Each replaces the default outfit of its class (Data/ClassLooks): per class
-- three for Dragon Shards, one for the end of the story's chapter II and one for defeating Azgor with that class. All
-- catalog ids 0 (procedural garments, docs/WYGLAD-KLAS.md). `color` / `color2` are the wardrobe and wiki swatch. A
-- garment's catalog item: `wear(g, role, { catalog = id, type = ..., order = ..., hides = { ... } })` (the fields of
-- ClassLooks.Garment); the outfit's classic Shirt / Pants: `shirt = id` / `pants = id` in the last table of
-- classOutfit.
local QUEST_CHAPTER2_END = "queensLegacy" -- the last story quest of chapter II "Zapomniany Ród" (S103)
local ASHEN_BOSS = "azgor"

type Garment = ClassLooks.Garment

local function wear(g: string, role: string?, item: { [string]: any }?): Garment
	local out: any = { g = g, catalog = 0, role = role }
	for k, v in (item or {}) :: { [string]: any } do
		out[k] = v
	end
	return out :: Garment
end

-- A long robe: the legs in the robe's colour (as the default looks of the Cleric and the Mage).
local ROBE_BODY: { [string]: string } = {
	LowerTorso = "main",
	LeftUpperLeg = "main",
	RightUpperLeg = "main",
	LeftLowerLeg = "main",
	RightLowerLeg = "main",
}

-- Variant Blender kits per wardrobe outfit (tools/kits/<kit>.json); an outfit missing here wears its class's base kit.
local OUTFIT_KITS: { [string]: string } = {
	outfit_warrior_blackiron = "kit_warrior_dark",
	outfit_warrior_ashen = "kit_warrior_dark",
	outfit_warrior_duskwood = "kit_warrior_mail",
	outfit_cleric_pilgrim = "kit_cleric_pilgrim",
	outfit_cleric_duskwood = "kit_cleric_pilgrim",
	outfit_cleric_inquisitor = "kit_cleric_templar",
	outfit_cleric_ashen = "kit_cleric_templar",
	outfit_hunter_wolfpelt = "kit_hunter_fur",
	outfit_hunter_nightstalker = "kit_hunter_shadow",
	outfit_hunter_ashen = "kit_hunter_shadow",
	outfit_mage_scholar = "kit_mage_scholar",
	outfit_mage_duskwood = "kit_mage_scholar",
	outfit_mage_ember = "kit_mage_arcane",
	outfit_mage_frostweave = "kit_mage_arcane",
	outfit_mage_ashen = "kit_mage_arcane",
	outfit_warrior_knight = "kit_warrior_knight",
	outfit_warrior_bannerlord = "kit_warrior_knight",
	outfit_warrior_berserk = "kit_warrior_berserk",
	outfit_warrior_frostborn = "kit_warrior_berserk",
	outfit_cleric_oracle = "kit_cleric_oracle",
	outfit_cleric_starseer = "kit_cleric_oracle",
	outfit_cleric_warden = "kit_cleric_warden",
	outfit_cleric_dawnguard = "kit_cleric_warden",
	outfit_hunter_ranger = "kit_hunter_ranger",
	outfit_hunter_greenwarden = "kit_hunter_ranger",
	outfit_hunter_scout = "kit_hunter_scout",
	outfit_hunter_dunerunner = "kit_hunter_scout",
	outfit_mage_warlock = "kit_mage_warlock",
	outfit_mage_voidcaller = "kit_mage_warlock",
	outfit_mage_druid = "kit_mage_druid",
	outfit_mage_autumn = "kit_mage_druid",
	-- R05: the fallbacks until body B is in the place (apart from the same class kit's colours)
	outfit_b_zelazny_lord = "kit_warrior_dark",
	outfit_b_zelazna_pani = "kit_warrior_dark",
	outfit_b_tropiciel = "kit_hunter_scout",
}

local function classOutfit(
	id: string,
	class: string,
	price: number,
	icon: string,
	colors: ClassLooks.Colors,
	garments: { Garment },
	extra: { [string]: any }?
)
	local e: { [string]: any } = {
		class = class,
		color2 = colors.second,
		outfit = {
			colors = colors,
			body = if class == "Cleric" or class == "Mage" then ROBE_BODY else nil,
			garments = garments,
			shirt = 0,
			pants = 0,
			-- owner 2026-12-07: every wardrobe outfit wears a Blender kit; the class's base kit unless `extra.kit` names a variant
			kit = OUTFIT_KITS[id] or "kit_" .. string.lower(class),
		} :: ClassLooks.OutfitSpec,
	}
	if price > 0 then
		e.weekly = true
	end
	for k, v in (extra or {}) :: { [string]: any } do
		if k == "shirt" or k == "pants" or k == "bodyB" then
			e.outfit[k] = v -- the outfit's classic clothing; owner 2026-12-16: its body B look (Data/OutfitsB)
		else
			e[k] = v
		end
	end
	add(id, "outfit", price, icon, colors.main, e)
end

-- Warrior
classOutfit("outfit_warrior_vanguard", "Warrior", 450, "⬢", {
	main = "#6A707A",
	second = "#2A3550",
	trim = "#C9A45C",
	leather = "#5A3E26",
	metal = "#B4BCC6",
}, {
	wear("breastplate", "metal"),
	wear("plate_pauldrons", "metal"),
	wear("gauntlets", "metal"),
	wear("greaves", "metal"),
	wear("belt", "leather"),
	wear("amulet", "trim"),
	wear("cape", "second"),
})
classOutfit("outfit_warrior_blackiron", "Warrior", 700, "⬢", {
	main = "#2A2A2E",
	second = "#4A4A50",
	trim = "#7A7A80",
	leather = "#3A2A1E",
	metal = "#3C3C42",
	gilt = "#9A9CA2",
}, {
	wear("breastplate", "metal"),
	wear("plate_pauldrons", "metal"),
	wear("gauntlets", "metal"),
	wear("greaves", "metal"),
	wear("belt", "leather"),
	wear("cape", "trim"),
})
classOutfit("outfit_warrior_crimson", "Warrior", 900, "⬢", {
	main = "#7A1E22",
	second = "#5A1418",
	trim = "#B03028",
	leather = "#4A2E1E",
	metal = "#B8903E",
}, {
	wear("breastplate", "metal"),
	wear("plate_pauldrons", "metal"),
	wear("gauntlets", "metal"),
	wear("greaves", "metal"),
	wear("tabard", "trim"),
	wear("cape", "trim"),
	wear("helm_crest", "metal"),
})
classOutfit("outfit_warrior_duskwood", "Warrior", 0, "♧", {
	main = "#4A5A3A",
	second = "#5A4A30",
	trim = "#3E6A34",
	leather = "#5A3E24",
	metal = "#7A7E84",
}, {
	wear("chain_mail", "metal"),
	wear("tabard", "trim"),
	wear("fur_collar", "leather"),
	wear("belt", "leather"),
	wear("bracers", "leather"),
	wear("boots", "leather"),
}, { obtain = { quest = QUEST_CHAPTER2_END } })
classOutfit("outfit_warrior_ashen", "Warrior", 0, "▲", {
	main = "#3A3432",
	second = "#2A2422",
	trim = "#FF7A2A",
	leather = "#3A2A20",
	metal = "#5A3A30",
	gilt = "#FF8A3A",
}, {
	wear("breastplate", "metal"),
	wear("plate_pauldrons", "metal"),
	wear("gauntlets", "metal"),
	wear("greaves", "metal"),
	wear("glow_seams", "trim"),
	wear("cape", "second"),
}, { obtain = { bossWin = ASHEN_BOSS } })
-- Cleric
classOutfit("outfit_cleric_pilgrim", "Cleric", 400, "⊙", {
	main = "#8A8680",
	second = "#6B4A2B",
	trim = "#A8916A",
	leather = "#5A4030",
	metal = "#6B4A2B",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "main"),
	wear("sash", "trim"),
	wear("holy_symbol", "second"),
})
classOutfit("outfit_cleric_dawn", "Cleric", 700, "⊙", {
	main = "#F4EFE0",
	second = "#D8B24A",
	trim = "#E8C25A",
	leather = "#8A6A3A",
	metal = "#D8B24A",
}, {
	wear("robe_skirt", "main"),
	wear("holy_symbol", "second"),
	wear("stole", "second"),
	wear("sash", "trim"),
	wear("shoulder_mantle", "trim"),
})
-- R11 to R15 (owner 2026-12-23, accepted at 100): older outfits remade on body B (`bodyB` on an entry that is not an
-- outfit_b_*): the ids and the owners stay, the price is 500 or 600 (the remade ones are the cheaper ones, 400-600).
-- Their kits and garments stand in until the models are in.
classOutfit("outfit_cleric_inquisitor", "Cleric", 600, "±", {
	main = "#1E1C20",
	second = "#A8AEB6",
	trim = "#8E1A22",
	leather = "#2A2226",
	metal = "#A8AEB6",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "main"),
	wear("holy_symbol", "second"),
	wear("stole", "trim"),
	wear("sash", "trim"),
}, { bodyB = "pogromca" })
classOutfit("outfit_cleric_duskwood", "Cleric", 0, "♧", {
	main = "#3E5A34",
	second = "#7A5A3A",
	trim = "#6B8A3A",
	leather = "#5A4030",
	metal = "#7A5A3A",
	gilt = "#8E9A5A",
}, {
	wear("robe_skirt", "main"),
	wear("wreath", "trim"),
	wear("holy_symbol", "second"),
	wear("sash", "leather"),
}, { obtain = { quest = QUEST_CHAPTER2_END } })
classOutfit("outfit_cleric_ashen", "Cleric", 0, "▲", {
	main = "#5A5654",
	second = "#8A6A2E",
	trim = "#FF8A3A",
	leather = "#3A302A",
	metal = "#8A6A2E",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "main"),
	wear("holy_symbol", "second"),
	wear("glow_seams", "trim"),
}, { obtain = { bossWin = ASHEN_BOSS } })
-- Hunter
classOutfit("outfit_hunter_tracker", "Hunter", 400, "↗", {
	main = "#3E5A2E",
	second = "#6B4A2B",
	trim = "#8A6A3A",
	leather = "#6B4A2B",
	metal = "#7A7468",
}, {
	wear("leather_vest", "leather"),
	wear("hood", "main"),
	wear("cape", "main"),
	wear("quiver_back", "leather"),
	wear("belt", "leather"),
	wear("boots", "leather"),
})
classOutfit("outfit_hunter_wolfpelt", "Hunter", 500, "↗", {
	main = "#6A6660",
	second = "#4A3A2A",
	trim = "#8A8278",
	leather = "#4A3424",
	metal = "#7A7468",
}, {
	wear("leather_vest", "leather"),
	wear("hood", "main"),
	wear("fur_mantle", "main"),
	wear("quiver_back", "leather"),
	wear("bracers", "leather"),
	wear("boots", "leather"),
}, { bodyB = "wilcza_skora" })
classOutfit("outfit_hunter_nightstalker", "Hunter", 900, "↗", {
	main = "#1E1E22",
	second = "#2E2A2A",
	trim = "#5A5A66",
	leather = "#26222A",
	metal = "#4A4A52",
}, {
	wear("leather_vest", "leather"),
	wear("hood", "main"),
	wear("mask", "second"),
	wear("quiver_back", "leather"),
	wear("bracers", "leather"),
	wear("boots", "leather"),
})
classOutfit("outfit_hunter_duskwood", "Hunter", 0, "♧", {
	main = "#4A5A2E",
	second = "#6A5A3A",
	trim = "#7A9A3A",
	leather = "#2E2A1C",
	metal = "#56604A",
}, {
	wear("leather_vest", "leather"),
	wear("hood", "main"),
	wear("wreath", "trim"),
	wear("quiver_back", "leather"),
	wear("bracers", "leather"),
	wear("boots", "leather"),
}, { obtain = { quest = QUEST_CHAPTER2_END } })
classOutfit("outfit_hunter_ashen", "Hunter", 0, "▲", {
	main = "#8A3E22",
	second = "#4A2A1A",
	trim = "#FF8A2A",
	leather = "#5A2E1A",
	metal = "#6A5A50",
}, {
	wear("leather_vest", "main"),
	wear("hood", "second"),
	wear("quiver_back", "leather"),
	wear("ember_arrows", "trim"),
	wear("bracers", "leather"),
	wear("boots", "leather"),
}, { obtain = { bossWin = ASHEN_BOSS } })
-- Mage
classOutfit("outfit_mage_scholar", "Mage", 400, "❖", {
	main = "#6B4E2E",
	second = "#C9B98A",
	trim = "#8A6A3A",
	leather = "#4A3424",
	metal = "#B8A060",
}, {
	wear("robe_skirt", "main"),
	wear("belt_book", "leather"),
	wear("spectacles", "metal"),
	wear("sash", "trim"),
	wear("shoulder_mantle", "second"),
})
classOutfit("outfit_mage_ember", "Mage", 700, "▲", {
	main = "#5A1414",
	second = "#2A1010",
	trim = "#FF8A2A",
	leather = "#3A2018",
	metal = "#B8603A",
	gilt = "#FFB040",
}, {
	wear("robe_skirt", "main"),
	wear("high_collar", "trim"),
	wear("glow_seams", "trim"),
	wear("sash", "trim"),
	wear("belt_book", "leather"),
})
classOutfit("outfit_mage_frostweave", "Mage", 900, "✽", {
	main = "#E4F0F6",
	second = "#7FB8E8",
	trim = "#BFE8FF",
	leather = "#5A6A7A",
	metal = "#A8C8E0",
}, {
	wear("robe_skirt", "main"),
	wear("high_collar", "main"),
	wear("frost_crystals", "trim"),
	wear("sash", "second"),
	wear("belt_book", "leather"),
})
classOutfit("outfit_mage_duskwood", "Mage", 0, "♧", {
	main = "#24361E",
	second = "#4A3A2A",
	trim = "#D8D0B8",
	leather = "#3A2A1E",
	metal = "#8A7A5A",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "main"),
	wear("amulet", "trim"),
	wear("sash", "second"),
	wear("belt_book", "leather"),
}, { obtain = { quest = QUEST_CHAPTER2_END } })
classOutfit("outfit_mage_ashen", "Mage", 0, "▲", {
	main = "#141214",
	second = "#2A2628",
	trim = "#FF6A2A",
	leather = "#2A2020",
	metal = "#1A1A22",
	gilt = "#6A6670",
}, {
	wear("robe_skirt", "main"),
	wear("high_collar", "metal"),
	wear("glow_seams", "trim"),
	wear("belt_book", "leather"),
	wear("shoulder_mantle", "second"),
}, { obtain = { bossWin = ASHEN_BOSS } })

-- Owner 2026-12-07 ("the more outfits to buy the better"): two shop outfits per new Blender kit (tools/kits), 4 per class.
classOutfit("outfit_warrior_knight", "Warrior", 800, "⬢", {
	main = "#B9BEC6",
	second = "#7A1E22",
	trim = "#C9A45C",
	leather = "#4A3020",
	metal = "#B4BCC6",
}, {
	wear("breastplate", "metal"),
	wear("plate_pauldrons", "metal"),
	wear("gauntlets", "metal"),
	wear("greaves", "metal"),
	wear("tabard", "main"),
	wear("cape", "second"),
})
classOutfit("outfit_warrior_bannerlord", "Warrior", 600, "⬢", {
	main = "#1E2E5A",
	second = "#D8C080",
	trim = "#E0C060",
	leather = "#3A2A1E",
	metal = "#CDB46A",
	gilt = "#F2DA8A",
}, {
	wear("breastplate", "metal"),
	wear("plate_pauldrons", "metal"),
	wear("gauntlets", "metal"),
	wear("greaves", "metal"),
	wear("tabard", "main"),
	wear("cape", "second"),
}, { bodyB = "pan_choragwi" })
classOutfit("outfit_warrior_berserk", "Warrior", 650, "⇔", {
	main = "#5A4632",
	second = "#3A2A1E",
	trim = "#8A3A22",
	leather = "#6B4A2B",
	metal = "#8A8C90",
}, {
	wear("chain_mail", "metal"),
	wear("fur_collar", "leather"),
	wear("belt", "leather"),
	wear("bracers", "leather"),
	wear("boots", "leather"),
})
classOutfit("outfit_warrior_frostborn", "Warrior", 1000, "✽", {
	main = "#5E6E7E",
	second = "#2A3A4A",
	trim = "#9EC8E8",
	leather = "#4A3A2E",
	metal = "#A8B6C4",
	gilt = "#C8DCEC",
}, {
	wear("chain_mail", "metal"),
	wear("fur_collar", "leather"),
	wear("belt", "leather"),
	wear("bracers", "leather"),
	wear("boots", "leather"),
})
classOutfit("outfit_cleric_oracle", "Cleric", 750, "◉", {
	main = "#E6E0D2",
	second = "#4A5A8A",
	trim = "#C9A45C",
	leather = "#6B4A2B",
	metal = "#C9A45C",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "second"),
	wear("sash", "trim"),
})
classOutfit("outfit_cleric_starseer", "Cleric", 1100, "❖", {
	main = "#22264A",
	second = "#5A4A8A",
	trim = "#D8C27A",
	leather = "#3A2A1E",
	metal = "#D8C27A",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "second"),
	wear("sash", "trim"),
})
classOutfit("outfit_cleric_warden", "Cleric", 850, "⬢", {
	main = "#D8D2C4",
	second = "#3E5A7A",
	trim = "#C9A45C",
	leather = "#5A4030",
	metal = "#C2C8CE",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "second"),
	wear("sash", "trim"),
})
classOutfit("outfit_cleric_dawnguard", "Cleric", 600, "❖", {
	main = "#F0E6D0",
	second = "#B07A2A",
	trim = "#F2C860",
	leather = "#6B4A2B",
	metal = "#E2C47A",
	gilt = "#F2D27A",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "second"),
	wear("sash", "trim"),
}, { bodyB = "straz_switu" })
classOutfit("outfit_hunter_ranger", "Hunter", 700, "↗", {
	main = "#4A5A3A",
	second = "#2E3E26",
	trim = "#C9A45C",
	leather = "#5A4028",
	metal = "#7A7468",
}, {
	wear("leather_vest", "leather"),
	wear("hood", "main"),
	wear("cape", "main"),
	wear("belt", "leather"),
	wear("boots", "leather"),
})
classOutfit("outfit_hunter_greenwarden", "Hunter", 1000, "♧", {
	main = "#2E4A2A",
	second = "#3E5A2E",
	trim = "#B8D27A",
	leather = "#2C4026",
	metal = "#8A9E6E",
	gilt = "#7FA88A",
}, {
	wear("leather_vest", "leather"),
	wear("hood", "main"),
	wear("cape", "main"),
	wear("belt", "leather"),
	wear("boots", "leather"),
})
classOutfit("outfit_hunter_scout", "Hunter", 650, "↗", {
	main = "#6B5A44",
	second = "#3A4A5A",
	trim = "#B0503A",
	leather = "#5A4030",
	metal = "#7A7A80",
}, {
	wear("leather_vest", "leather"),
	wear("hood", "main"),
	wear("cape", "main"),
	wear("belt", "leather"),
	wear("boots", "leather"),
})
classOutfit("outfit_hunter_dunerunner", "Hunter", 1000, "⊙", {
	main = "#C8A878",
	second = "#8A5A2E",
	trim = "#3A7A8A",
	leather = "#7A5A3A",
	metal = "#B89A6A",
}, {
	wear("leather_vest", "leather"),
	wear("hood", "main"),
	wear("cape", "main"),
	wear("belt", "leather"),
	wear("boots", "leather"),
})
classOutfit("outfit_mage_warlock", "Mage", 600, "★", {
	main = "#2A1E2E",
	second = "#141018",
	trim = "#8A4AC8",
	leather = "#2A1E1A",
	metal = "#4A4450",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "second"),
	wear("sash", "trim"),
}, { bodyB = "czarnoksieznik" })
classOutfit("outfit_mage_voidcaller", "Mage", 1200, "★", {
	main = "#141A2A",
	second = "#0A0E18",
	trim = "#3AC8C0",
	leather = "#1E1A22",
	metal = "#3A4250",
	gilt = "#8AD0D0",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "second"),
	wear("sash", "trim"),
})
classOutfit("outfit_mage_druid", "Mage", 700, "♧", {
	main = "#4A5A34",
	second = "#6B4A2B",
	trim = "#6E9A3A",
	leather = "#5A4028",
	metal = "#7A6A4A",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "second"),
	wear("sash", "trim"),
})
classOutfit("outfit_mage_autumn", "Mage", 500, "♧", {
	main = "#7A3A1E",
	second = "#5A3A22",
	trim = "#D88A2A",
	leather = "#4A2E1E",
	metal = "#8A6A3A",
	gilt = "#C87A2A",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "second"),
	wear("sash", "trim"),
}, { bodyB = "druid_jesieni" })

-- Owner 2026-12-24: the simple starting outfits (Data/StarterOutfits), free for every account: the class's own outfit in
-- another cut and colour. Until the body and the outfit are in the place the class's kit stands in.
local STARTER_ICON: { [string]: string } = { Warrior = "⬢", Mage = "❖", Hunter = "♤", Cleric = "☆" }
for _, classId in StarterOutfits.ROWS do
	local class = assert(ClassLooks.get(classId))
	for _, starter in StarterOutfits.of(classId) do
		if starter.cosmetic and starter.cloth then
			local spec = table.clone(class.outfit)
			spec.colors = table.clone(spec.colors)
			spec.colors.main = starter.cloth
			spec.bodyB = starter.id
			add(starter.cosmetic, "outfit", 0, STARTER_ICON[classId], starter.cloth, {
				class = classId,
				color2 = spec.colors.second,
				free = true,
				outfit = spec,
			})
		end
	end
end

-- Owner 2026-12-16 (postac R01/R02, accepted at 100): the outfits made on body B (tools/postac/stroje, Data/OutfitsB):
-- layered clothing with painted textures on the slim body, one per class. Until the body and the outfit are in the
-- place (Util/BodyB.ready) the class's base kit and these garments stand in.
-- Prices of the new body B outfits (outfit_b_*; owner 2026-12-23: the new polished outfits are rarer and dearer, 1200-1800), by how much
-- an outfit carries: 1200 the three starting outfits, 1300 Burgher, 1400 the two Guards and the Wanderer, 1500 Astrologer,
-- Mercenary, Dune Runner, Nobleman, 1600 lit or armed (Dawn Priest, Frost Mage, Night Hunter, Winter Feast), 1700 the
-- swinging lanterns (Dusk Knight, Lamp Order), 1800 the masks and crowns (Archmage, Oracle, Iron Lord).
classOutfit("outfit_b_straznik_bramy", "Warrior", 1400, "⬢", {
	main = "#2F4652",
	second = "#8A3A2A",
	trim = "#B08A4A",
	leather = "#4A3322",
	metal = "#5E646A",
}, {
	wear("breastplate", "metal"),
	wear("plate_pauldrons", "metal"),
	wear("gauntlets", "metal"),
	wear("greaves", "metal"),
	wear("belt", "leather"),
	wear("fur_collar", "leather"),
	wear("cape", "second"),
}, { bodyB = "straznik_bramy" })
classOutfit("outfit_b_astrolog", "Mage", 1500, "★", {
	main = "#1E2A44",
	second = "#2F4652",
	trim = "#D9B45E",
	leather = "#3B2A1F",
	metal = "#B08A4A",
	gilt = "#FFB35C",
}, {
	wear("robe_skirt", "main"),
	wear("high_collar", "second"),
	wear("sash", "trim"),
}, { bodyB = "astrolog" })
classOutfit("outfit_b_kaplan_switu", "Cleric", 1600, "⊙", {
	main = "#E2DBCB",
	second = "#2F4652",
	trim = "#D9B45E",
	leather = "#5A3D28",
	metal = "#D2AE5C",
	gilt = "#FFB35C",
}, {
	wear("robe_skirt", "main"),
	wear("tabard", "second"),
	wear("sash", "trim"),
}, { bodyB = "kaplan_switu" })
classOutfit("outfit_b_straznik_lasu", "Hunter", 1400, "♧", {
	main = "#1E3A3A",
	second = "#7A5A2E",
	trim = "#CFC7B6",
	leather = "#2A1E16",
	metal = "#B08A4A",
}, {
	wear("leather_vest", "leather"),
	wear("hood", "main"),
	wear("cape", "main"),
	wear("belt", "leather"),
	wear("boots", "leather"),
}, { bodyB = "straznik_lasu" })
-- Postac R03 (owner 2026-12-16, accepted at 100): four more body B outfits, one per class; their lanterns and scarf ends
-- swing (Data/OutfitsB swing), the lanterns and the frost crystals glow.
classOutfit("outfit_b_rycerz_zmierzchu", "Warrior", 1700, "❖", {
	main = "#1E2A44",
	second = "#15182E",
	trim = "#C9A24E",
	leather = "#4A3326",
	metal = "#8C9298",
	gilt = "#FFD08A",
}, {
	wear("breastplate", "metal"),
	wear("plate_pauldrons", "metal"),
	wear("gauntlets", "metal"),
	wear("greaves", "metal"),
	wear("tabard", "main"),
	wear("belt", "leather"),
	wear("cape", "second"),
}, { bodyB = "rycerz_zmierzchu" })
classOutfit("outfit_b_mag_szronu", "Mage", 1600, "✽", {
	main = "#3E2F52",
	second = "#6E9CB8",
	trim = "#C9CED6",
	leather = "#2C2838",
	metal = "#C9CED6",
	gilt = "#BFE8FF",
}, {
	wear("robe_skirt", "main"),
	wear("fur_collar", "trim"),
	wear("sash", "second"),
}, { bodyB = "mag_szronu" })
classOutfit("outfit_b_zakon_lampy", "Cleric", 1700, "◉", {
	main = "#878369",
	second = "#1E2A44",
	trim = "#C9A55A",
	leather = "#5A3D28",
	metal = "#8C9298",
	gilt = "#FFB35C",
}, {
	wear("robe_skirt", "main"),
	wear("tabard", "second"),
	wear("sash", "trim"),
}, { bodyB = "zakon_lampy" })
classOutfit("outfit_b_lowca_nocy", "Hunter", 1600, "↗", {
	main = "#2A3A5C",
	second = "#9A7A52",
	trim = "#C9CED6",
	leather = "#4A3A2E",
	metal = "#C9CED6",
}, {
	wear("leather_vest", "leather"),
	wear("cape", "main"),
	wear("belt", "second"),
	wear("boots", "leather"),
}, { bodyB = "lowca_nocy" })
-- Postac R04 (owner 2026-12-16, accepted at 100): four more, one per class; the Archmage and the Oracle are their
-- classes' dearest; the turban's tail swings, the turban and the Oracle's cap
-- hide the hair (Data/OutfitsB hood), the Archmage's two embers are Neon only.
classOutfit("outfit_b_najemnik_polnocy", "Warrior", 1500, "┳", {
	main = "#7A3A2C",
	second = "#B8B0A2",
	trim = "#A2442F",
	leather = "#2A1E16",
	metal = "#3E4248",
	gilt = "#A85A32",
}, {
	wear("breastplate", "metal"),
	wear("fur_collar", "second"),
	wear("greaves", "metal"),
	wear("belt", "leather"),
	wear("cape", "main"),
}, { bodyB = "najemnik_polnocy" })
classOutfit("outfit_b_popielny_arcymag", "Mage", 1800, "▲", {
	main = "#413833",
	second = "#4E2522",
	trim = "#FFB35C",
	leather = "#2E2724",
	metal = "#8A6D3E",
	gilt = "#FF8A3C",
}, {
	wear("robe_skirt", "main"),
	wear("high_collar", "second"),
	wear("sash", "trim"),
}, { bodyB = "popielny_arcymag" })
classOutfit("outfit_b_wyrocznia", "Cleric", 1800, "◎", {
	main = "#21585B",
	second = "#653D55",
	trim = "#DDBF72",
	leather = "#5A3D28",
	metal = "#C4A05A",
	gilt = "#FFB35C",
}, {
	wear("robe_skirt", "main"),
	wear("hood", "second"),
	wear("sash", "trim"),
}, { bodyB = "wyrocznia" })
classOutfit("outfit_b_wydmowy_biegacz", "Hunter", 1500, "♤", {
	main = "#A8783C",
	second = "#5F5242",
	trim = "#CFC7B6",
	leather = "#8A6A44",
	metal = "#B08A4A",
}, {
	wear("leather_vest", "leather"),
	wear("hood", "main"),
	wear("belt", "second"),
	wear("boots", "leather"),
}, { bodyB = "wydmowy_biegacz" })
-- Postac R05 (owner 2026-12-17, accepted at 100): the Iron Lord is the Warrior's dearest, like the Archmage and the
-- Oracle; the Academy Student, the Tracker and the Pilgrim are their classes' starting outfits, the cheapest of body B.
-- The helm and the Archmage's mask hide the
-- hair (Data/OutfitsB hood); the Pilgrim's hood tail swings, the Student's scroll bag and the Tracker's quiver are rigid.
classOutfit("outfit_b_zelazny_lord", "Warrior", 1800, "⇔", {
	main = "#4A4F57",
	second = "#5E1B26",
	trim = "#A07C3E",
	leather = "#2E241F",
	metal = "#6A7078",
}, {
	wear("breastplate", "metal"),
	wear("plate_pauldrons", "metal"),
	wear("gauntlets", "metal"),
	wear("greaves", "metal"),
	wear("belt", "leather"),
	wear("cape", "second"),
	wear("helm_crest", "metal"),
}, { bodyB = "zelazny_lord" })
classOutfit("outfit_b_uczen_akademii", "Mage", 1200, "¶", {
	main = "#5C2430",
	second = "#D5C7A4",
	trim = "#A2442F",
	leather = "#3E2C20",
	metal = "#B08A4A",
}, {
	wear("robe_skirt", "main"),
	wear("shoulder_mantle", "second"),
	wear("belt_book", "leather"),
	wear("sash", "trim"),
}, { bodyB = "uczen_akademii" })
classOutfit("outfit_b_tropiciel", "Hunter", 1200, "↗", {
	main = "#585E3C",
	second = "#77482A",
	trim = "#D8CCAC",
	leather = "#4A3022",
	metal = "#B08A4A",
}, {
	wear("leather_vest", "second"),
	wear("cape", "main"),
	wear("quiver_back", "leather"),
	wear("belt", "leather"),
	wear("boots", "leather"),
}, { bodyB = "tropiciel" })
classOutfit("outfit_b_pielgrzym", "Cleric", 1200, "⊙", {
	main = "#6B5641",
	second = "#526C85",
	trim = "#CDBF9F",
	leather = "#5A4030",
	metal = "#A3653F",
}, {
	wear("robe_skirt", "main"),
	wear("sash", "second"),
	wear("holy_symbol", "trim"),
}, { bodyB = "pielgrzym" })
-- Postac K02 (2026-12-26): women's outfits (BODY, PAIRS below); the pair of a man's outfit has his price.
classOutfit("outfit_b_zelazna_pani", "Warrior", 1800, "⇔", {
	main = "#4B1420",
	second = "#4A4F57",
	trim = "#A8874A",
	leather = "#3A2A22",
	metal = "#565D68",
	gilt = "#8A6838",
}, {
	wear("breastplate", "metal"),
	wear("plate_pauldrons", "metal"),
	wear("gauntlets", "metal"),
	wear("greaves", "metal"),
	wear("belt", "leather"),
	wear("cape", "main"),
}, { bodyB = "zelazna_pani" })
classOutfit("outfit_b_tarczowniczka", "Warrior", 1500, "┳", {
	main = "#5F7280",
	second = "#8F877A",
	trim = "#A2442F",
	leather = "#4A3022",
	metal = "#7F8EA0",
	gilt = "#C07A34",
}, {
	wear("breastplate", "metal"),
	wear("fur_collar", "second"),
	wear("greaves", "leather"),
	wear("belt", "leather"),
	wear("cape", "second"),
}, { bodyB = "tarczowniczka" })
classOutfit("outfit_b_wiedzma_ksiezyca", "Mage", 1500, "◐", {
	main = "#7C8674",
	second = "#7A6A94",
	trim = "#C9CED6",
	leather = "#4A3322",
	metal = "#C9CED6",
}, {
	wear("robe_skirt", "main"),
	wear("shoulder_mantle", "second"),
	wear("sash", "trim"),
}, { bodyB = "wiedzma_ksiezyca" })
classOutfit("outfit_b_strazniczka_plomienia", "Cleric", 1600, "▲", {
	main = "#A2442F",
	second = "#E2D3B0",
	trim = "#E0A03C",
	leather = "#4A3022",
	metal = "#B08A4A",
	gilt = "#FFB35C",
}, {
	wear("robe_skirt", "second"),
	wear("cape", "main"),
	wear("sash", "trim"),
}, { bodyB = "strazniczka_plomienia" })
classOutfit("outfit_b_lowczyni_jelenia", "Hunter", 1500, "♧", {
	main = "#54432F",
	second = "#A9743C",
	trim = "#9E2F22",
	leather = "#4A3022",
	metal = "#D8CCAC",
}, {
	wear("leather_vest", "leather"),
	wear("fur_collar", "second"),
	wear("belt", "leather"),
	wear("boots", "leather"),
}, { bodyB = "lowczyni_jelenia" })

-- Owner 2026-12-12 (the outfit pattern sheet: "zrób je porządnie ... na każdą profesję ze wzorca do kupna w garderobie"):
-- own designs in the sheet's styles, every class may wear each (class nil), themed so every class has its own choice
-- (plate for the Warrior, robes for the Mage and the Cleric, leathers and hoods for the Hunter, gowns and a tailcoat
-- for anyone). Each model is a kit (tools/layered/wardrobe.py: its rigid pieces, the layers cut into preview pieces)
-- wearing a Roblox layered look (Data/LayeredOutfits); several outfits share a model in their own colours. `garments`:
-- the procedural fallback until the kit is in the place.
local function sheetOutfit(
	id: string,
	kit: string,
	price: number,
	icon: string,
	colors: ClassLooks.Colors,
	body: { [string]: string }?,
	garments: { Garment },
	bodyB: string? -- its body B look (Data/OutfitsB); the kit is then the stand-in until the models are in the place
)
	add(id, "outfit", price, icon, colors.main, {
		color2 = colors.second,
		weekly = true,
		outfit = {
			colors = colors,
			body = body,
			garments = garments,
			shirt = 0,
			pants = 0,
			kit = kit,
			bodyB = bodyB,
		} :: ClassLooks.OutfitSpec,
	})
end

local PLATE_GEAR = {
	wear("breastplate", "metal"),
	wear("plate_pauldrons", "metal"),
	wear("gauntlets", "metal"),
	wear("greaves", "metal"),
	wear("belt", "leather"),
	wear("cape", "second"),
}
local DREAD_GEAR = {
	wear("breastplate", "metal"),
	wear("plate_pauldrons", "metal"),
	wear("gauntlets", "metal"),
	wear("greaves", "metal"),
	wear("horns", "metal"),
	wear("fur_collar", "leather"),
	wear("cape", "second"),
}
local WINTER_GEAR =
	{ wear("robe_skirt", "main"), wear("fur_collar", "trim"), wear("stole", "trim"), wear("sash", "trim") }
local WIZARD_GEAR = { wear("robe_skirt", "main"), wear("high_collar", "second"), wear("sash", "second") }
local PRIEST_GEAR =
	{ wear("robe_skirt", "main"), wear("tabard", "second"), wear("shoulder_mantle", "second"), wear("belt", "trim") }
local MONK_GEAR = { wear("robe_skirt", "main"), wear("hood", "second"), wear("sash", "leather") }
local RANGER_GEAR = {
	wear("leather_vest", "leather"),
	wear("bracers", "leather"),
	wear("boots", "leather"),
	wear("belt", "leather"),
	wear("hood", "second"),
	wear("cape", "second"),
}
local SHADE_GEAR = {
	wear("robe_skirt", "main"),
	wear("hood", "main"),
	wear("mask", "second"),
	wear("sash", "second"),
	wear("bracers", "second"),
}
local TAILCOAT_GEAR = { wear("belt", "leather"), wear("boots", "leather"), wear("amulet", "trim") }
local GOWN_GEAR = { wear("robe_skirt", "main"), wear("cape", "second"), wear("sash", "trim"), wear("amulet", "trim") }
local NIGHTLORD_GEAR = {
	wear("high_collar", "second"),
	wear("cape", "main"),
	wear("sash", "second"),
	wear("boots", "leather"),
	wear("amulet", "trim"),
}
local WANDERER_GEAR = { wear("robe_skirt", "main"), wear("sash", "second") }

-- Postac R06 (owner 2026-12-23, all accepted at 100): body B outfits every class may wear, no class marks. The kits are
-- the stand-ins until the models are in the place. The beret and the hat hide the hair (Data/OutfitsB hood).
sheetOutfit("outfit_b_mieszczanin", "kit_lc_tailcoat", 1300, "≫", {
	main = "#2F5A6B",
	second = "#A2442F",
	trim = "#D8CCAC",
	leather = "#4A3022",
	metal = "#B08A4A",
	gilt = "#B08A4A",
}, nil, TAILCOAT_GEAR, "mieszczanin")
sheetOutfit("outfit_b_szlachcic", "kit_lc_tailcoat", 1500, "❖", {
	main = "#285A48",
	second = "#DDBE82",
	trim = "#E8E2D2",
	leather = "#4A3022",
	metal = "#8A7A5A",
	gilt = "#C0924A",
}, nil, TAILCOAT_GEAR, "szlachcic")
sheetOutfit("outfit_b_wedrowiec", "kit_lc_wanderer", 1400, "⊙", {
	main = "#475B5C",
	second = "#A8824A",
	trim = "#D5C7A4",
	leather = "#584A41",
	metal = "#B08A4A",
}, ROBE_BODY, WANDERER_GEAR, "wedrowiec")
sheetOutfit("outfit_b_zimowe_swieto", "kit_lc_winter", 1600, "✽", {
	main = "#2F4F6B",
	second = "#B9AA8C",
	trim = "#B87A34",
	leather = "#5A4030",
	metal = "#B08A4A",
	gilt = "#B08A4A",
	fur = "#5A4434",
}, ROBE_BODY, WINTER_GEAR, "zimowe_swieto")
-- K02 (2026-12-26): the women's halves of the Burgher and the Nobleman (the Night Lord's is with his kit below)
sheetOutfit("outfit_b_mieszczka", "kit_lc_rose", 1300, "≫", {
	main = "#294A54",
	second = "#C08A3C",
	trim = "#D8CCAC",
	leather = "#4A3022",
	metal = "#B08A4A",
	gilt = "#B08A4A",
}, ROBE_BODY, GOWN_GEAR, "mieszczka")
sheetOutfit("outfit_b_dama_dworu", "kit_lc_rose", 1500, "❖", {
	main = "#285A48",
	second = "#DDBE82",
	trim = "#E8E2D2",
	leather = "#4A3022",
	metal = "#8A7A5A",
	gilt = "#C0924A",
}, ROBE_BODY, GOWN_GEAR, "dama_dworu")

-- plate (kit_lc_plate)
sheetOutfit("outfit_lc_plate_azure", "kit_lc_plate", 1200, "⬢", {
	main = "#3E6FB8",
	second = "#22345E",
	trim = "#D8E2EE",
	leather = "#4A3322",
	metal = "#B9C2CC",
	gilt = "#D4AF5A",
}, nil, PLATE_GEAR)
sheetOutfit("outfit_lc_plate_silver", "kit_lc_plate", 1200, "⬢", {
	main = "#E4E2DA",
	second = "#F2F0EA",
	trim = "#C8D4E0",
	leather = "#5A4632",
	metal = "#D2D8DE",
	gilt = "#E6E9EE",
}, nil, PLATE_GEAR)
sheetOutfit("outfit_lc_plate_crimson", "kit_lc_plate", 1300, "⬢", {
	main = "#8E1E26",
	second = "#6A141A",
	trim = "#E0C88A",
	leather = "#3A2418",
	metal = "#A9B0B8",
	gilt = "#C9A04A",
}, nil, PLATE_GEAR)
sheetOutfit("outfit_lc_plate_gold", "kit_lc_plate", 1500, "⬢", {
	main = "#C2541E",
	second = "#7A1E12",
	trim = "#F2D27A",
	leather = "#4A2A16",
	metal = "#D9B45A",
	gilt = "#F4E2A0",
}, nil, PLATE_GEAR)

sheetOutfit("outfit_lc_plate_emerald", "kit_lc_plate", 1300, "⬢", {
	main = "#2E6A3A",
	second = "#1E3A22",
	trim = "#D8E8C8",
	leather = "#4A3420",
	metal = "#A8B4AA",
	gilt = "#D4AF5A",
}, nil, PLATE_GEAR)

-- dread plate (kit_lc_dread: closed horned helm, spiked pauldrons, fur collar, ragged cape)
sheetOutfit("outfit_lc_dread_black", "kit_lc_dread", 1400, "⇔", {
	main = "#26262C",
	second = "#3A1014",
	trim = "#C0283A",
	leather = "#2E221A",
	metal = "#3A3C44",
	gilt = "#9A9EA8",
	fur = "#4A4440",
}, ROBE_BODY, DREAD_GEAR)
sheetOutfit("outfit_lc_dread_warlord", "kit_lc_dread", 1300, "⇔", {
	main = "#3A2E22",
	second = "#4A2A1A",
	trim = "#E07A2A",
	leather = "#3A2A1C",
	metal = "#5A4632",
	gilt = "#B08A4A",
	fur = "#6E5A44",
}, ROBE_BODY, DREAD_GEAR)
sheetOutfit("outfit_lc_dread_frost", "kit_lc_dread", 1500, "✽", {
	main = "#2A3E5A",
	second = "#DDE6EE",
	trim = "#7FC8FF",
	leather = "#3A4A5A",
	metal = "#9DB4C8",
	gilt = "#E8F2FA",
	fur = "#F2F4F6",
}, ROBE_BODY, DREAD_GEAR)

-- winter robe (kit_lc_winter: ermine in the outfit's fur colour)
sheetOutfit("outfit_lc_winter_ice", "kit_lc_winter", 1100, "✽", {
	main = "#5F97CE",
	second = "#2E5A8A",
	trim = "#DCEAF6",
	leather = "#4A5A6A",
	metal = "#4A4C52",
	gilt = "#C9D6E3",
	fur = "#F4F4F2",
}, ROBE_BODY, WINTER_GEAR)
sheetOutfit("outfit_lc_winter_royal", "kit_lc_winter", 1400, "❖", {
	main = "#5A2A7A",
	second = "#3A1A50",
	trim = "#E8D8F0",
	leather = "#3A2A30",
	metal = "#3A3036",
	gilt = "#D4AF5A",
	fur = "#F2EEE6",
}, ROBE_BODY, WINTER_GEAR)
sheetOutfit("outfit_lc_winter_snow", "kit_lc_winter", 1200, "✽", {
	main = "#EEF2F6",
	second = "#9FC3E6",
	trim = "#BFD9EE",
	leather = "#6A7A8A",
	metal = "#40444C",
	gilt = "#9FC3E6",
	fur = "#FFFFFF",
}, ROBE_BODY, WINTER_GEAR)

-- wizard's robe (kit_lc_wizard: a tall pointed hat, a fan collar)
sheetOutfit("outfit_lc_wizard_crimson", "kit_lc_wizard", 1100, "★", {
	main = "#8E1E2A",
	second = "#2A3F8E",
	trim = "#FFE38A",
	leather = "#3A2418",
	metal = "#8A6A3A",
	gilt = "#D9B252",
}, ROBE_BODY, WIZARD_GEAR)
sheetOutfit("outfit_lc_wizard_witch", "kit_lc_wizard", 1200, "★", {
	main = "#1E1A24",
	second = "#5A2A7A",
	trim = "#F08AC8",
	leather = "#2A1E24",
	metal = "#6A5A7A",
	gilt = "#B8A0D8",
}, ROBE_BODY, WIZARD_GEAR)
sheetOutfit("outfit_lc_wizard_star", "kit_lc_wizard", 600, "★", {
	main = "#1E2A5A",
	second = "#E8D9A0",
	trim = "#FFF1A8",
	leather = "#2A2030",
	metal = "#8A8AA0",
	gilt = "#E2C25A",
}, ROBE_BODY, WIZARD_GEAR, "gwiezdny_mag")

-- priest's robe (kit_lc_priest: tabards from the belt, a chest plate with a sun, shoulder plates, a round collar)
sheetOutfit("outfit_lc_priest_gold", "kit_lc_priest", 1200, "⊙", {
	main = "#EDEAE2",
	second = "#C9A44A",
	trim = "#D9C9A0",
	leather = "#7A5A3A",
	metal = "#B8A27A",
	gilt = "#D6B25A",
}, ROBE_BODY, PRIEST_GEAR)
sheetOutfit("outfit_lc_priest_azure", "kit_lc_priest", 1200, "⊙", {
	main = "#EEF0F2",
	second = "#3E6FB8",
	trim = "#C8D8EA",
	leather = "#5A4632",
	metal = "#B4BCC6",
	gilt = "#E0E4EA",
}, ROBE_BODY, PRIEST_GEAR)
sheetOutfit("outfit_lc_priest_dusk", "kit_lc_priest", 1300, "⊙", {
	main = "#2A2430",
	second = "#6A2A5A",
	trim = "#B89AC8",
	leather = "#2A1E24",
	metal = "#7A6A8A",
	gilt = "#C9A04A",
}, ROBE_BODY, PRIEST_GEAR)

-- monk's robe (kit_lc_monk: a hood lying down, the rope's ends)
sheetOutfit("outfit_lc_monk_gold", "kit_lc_monk", 900, "◉", {
	main = "#C8962E",
	second = "#6A4A28",
	trim = "#E8C878",
	leather = "#5A3A20",
	metal = "#8A6A3A",
}, ROBE_BODY, MONK_GEAR)
sheetOutfit("outfit_lc_monk_ash", "kit_lc_monk", 900, "◉", {
	main = "#6A6A70",
	second = "#3A3A40",
	trim = "#B8B4AC",
	leather = "#2E2A26",
	metal = "#5A5A60",
}, ROBE_BODY, MONK_GEAR)
sheetOutfit("outfit_lc_monk_forest", "kit_lc_monk", 1000, "♧", {
	main = "#4A5A34",
	second = "#3A2E1E",
	trim = "#B8A878",
	leather = "#4A3420",
	metal = "#6A5A3A",
}, ROBE_BODY, MONK_GEAR)

-- ranger's leathers (kit_lc_ranger: a short cloak, its hood down)
sheetOutfit("outfit_lc_ranger_green", "kit_lc_ranger", 1000, "↗", {
	main = "#4E7A3A",
	second = "#3A4E2A",
	trim = "#C8B48A",
	leather = "#7A5434",
	metal = "#A8A090",
}, nil, RANGER_GEAR)
sheetOutfit("outfit_lc_ranger_autumn", "kit_lc_ranger", 1000, "↗", {
	main = "#9A4A22",
	second = "#4A3420",
	trim = "#E0B070",
	leather = "#6A4428",
	metal = "#A08A6A",
}, nil, RANGER_GEAR)
sheetOutfit("outfit_lc_ranger_snow", "kit_lc_ranger", 1100, "✽", {
	main = "#DDE3E8",
	second = "#8A9AAA",
	trim = "#F2F4F6",
	leather = "#9A8A7A",
	metal = "#C8D0D8",
}, nil, RANGER_GEAR)

-- shadow's coat (kit_lc_shade: a deep hood up with a mask, a ragged shoulder cape)
sheetOutfit("outfit_lc_shade_night", "kit_lc_shade", 500, "◐", {
	main = "#22222A",
	second = "#4A3A5A",
	trim = "#8A7AA0",
	leather = "#3A2C20",
	metal = "#8A8A94",
}, ROBE_BODY, SHADE_GEAR, "cien")
sheetOutfit("outfit_lc_shade_ash", "kit_lc_shade", 1100, "◐", {
	main = "#4A4A50",
	second = "#2A2A2E",
	trim = "#9A9AA0",
	leather = "#2A2420",
	metal = "#6A6A70",
}, ROBE_BODY, SHADE_GEAR)
sheetOutfit("outfit_lc_shade_crimson", "kit_lc_shade", 1300, "◐", {
	main = "#1C1A1E",
	second = "#7A1420",
	trim = "#C02A3A",
	leather = "#2A1A18",
	metal = "#9A8A8A",
}, ROBE_BODY, SHADE_GEAR)

sheetOutfit("outfit_lc_shade_forest", "kit_lc_shade", 1200, "♧", {
	main = "#24361E",
	second = "#3E5A2A",
	trim = "#8AA86A",
	leather = "#3A2C1C",
	metal = "#7A7A6A",
}, ROBE_BODY, SHADE_GEAR)

-- tailcoat (kit_lc_tailcoat: tails swinging behind, a cravat)
sheetOutfit("outfit_lc_tailcoat_noir", "kit_lc_tailcoat", 1000, "❖", {
	main = "#1E1E24",
	second = "#7A1E2A",
	trim = "#EEEAE2",
	leather = "#3A2A20",
	metal = "#8A8A94",
	gilt = "#D4B25A",
}, nil, TAILCOAT_GEAR)
sheetOutfit("outfit_lc_tailcoat_count", "kit_lc_tailcoat", 600, "❖", {
	main = "#5A1420",
	second = "#1E1A1E",
	trim = "#EEEAE2",
	leather = "#2A1A14",
	metal = "#8A7A7A",
	gilt = "#D4B25A",
}, nil, TAILCOAT_GEAR, "hrabia")
sheetOutfit("outfit_lc_tailcoat_royal", "kit_lc_tailcoat", 1100, "❖", {
	main = "#23408A",
	second = "#EEEAE2",
	trim = "#F4F2EC",
	leather = "#2A2018",
	metal = "#9AA0B0",
	gilt = "#E2C25A",
}, nil, TAILCOAT_GEAR)

-- night lord's frock coat (kit_lc_nightlord: a high flared collar, fringed epaulettes, a lined cape)
sheetOutfit("outfit_lc_nightlord_black", "kit_lc_nightlord", 600, "◐", {
	main = "#1C1A20",
	second = "#8A1424",
	trim = "#E0384A",
	leather = "#2A1E18",
	metal = "#8A8A94",
	gilt = "#D4B25A",
}, ROBE_BODY, NIGHTLORD_GEAR, "wladca_nocy")
sheetOutfit("outfit_b_pani_nocy", "kit_lc_nightlord", 600, "◐", {
	main = "#36343B",
	second = "#8A1424",
	trim = "#C9CED6",
	leather = "#2A1E18",
	metal = "#C9CED6",
	gilt = "#C9CED6",
}, ROBE_BODY, NIGHTLORD_GEAR, "pani_nocy")
sheetOutfit("outfit_lc_nightlord_ash", "kit_lc_nightlord", 1300, "◐", {
	main = "#3A3A42",
	second = "#1E1E24",
	trim = "#9AC8FF",
	leather = "#24201C",
	metal = "#9A9AA4",
	gilt = "#C8CCD4",
}, ROBE_BODY, NIGHTLORD_GEAR)
sheetOutfit("outfit_lc_nightlord_violet", "kit_lc_nightlord", 1500, "❖", {
	main = "#3A1A4A",
	second = "#D4B25A",
	trim = "#C88AFF",
	leather = "#2A1A20",
	metal = "#8A7A9A",
	gilt = "#E2C25A",
}, ROBE_BODY, NIGHTLORD_GEAR)

-- wanderer's robe (kit_lc_wanderer: a wide straw hat, the sash's bow)
sheetOutfit("outfit_lc_wanderer_rust", "kit_lc_wanderer", 1000, "⊙", {
	main = "#A8482A",
	second = "#1E1C20",
	trim = "#E8DCC0",
	leather = "#C8A060",
	metal = "#8A7A6A",
}, ROBE_BODY, WANDERER_GEAR)
sheetOutfit("outfit_lc_wanderer_indigo", "kit_lc_wanderer", 500, "⊙", {
	main = "#2A3A6A",
	second = "#9A1E24",
	trim = "#EEEAE2",
	leather = "#D2B070",
	metal = "#8A8A94",
}, ROBE_BODY, WANDERER_GEAR, "wedrowiec_zmierzchu")
sheetOutfit("outfit_lc_wanderer_moss", "kit_lc_wanderer", 1000, "♧", {
	main = "#5A6A3A",
	second = "#4A3020",
	trim = "#D8CCA8",
	leather = "#BC9A5A",
	metal = "#7A7A6A",
}, ROBE_BODY, WANDERER_GEAR)

-- gown (kit_lc_rose: puffed sleeves, a cape with a gilt hem)
sheetOutfit("outfit_lc_rose_pink", "kit_lc_rose", 1100, "✽", {
	main = "#D97A9A",
	second = "#7A3E8E",
	trim = "#F3DCE0",
	leather = "#5A3A40",
	metal = "#B8A0A8",
	gilt = "#D6AE52",
}, ROBE_BODY, GOWN_GEAR)
sheetOutfit("outfit_lc_rose_emerald", "kit_lc_rose", 1200, "✽", {
	main = "#2E7A4A",
	second = "#1E4A30",
	trim = "#F0E8D0",
	leather = "#3A2E22",
	metal = "#A8B0A0",
	gilt = "#D4AF5A",
}, ROBE_BODY, GOWN_GEAR)
sheetOutfit("outfit_lc_rose_frost", "kit_lc_rose", 1200, "✽", {
	main = "#A8D0EE",
	second = "#EEF4FA",
	trim = "#FFFFFF",
	leather = "#5A6A7A",
	metal = "#C8D4E0",
	gilt = "#C9D6E3",
}, ROBE_BODY, GOWN_GEAR)
sheetOutfit("outfit_lc_rose_starry", "kit_lc_rose", 600, "★", {
	main = "#1E2A5A",
	second = "#3A2A6A",
	trim = "#E8D9A0",
	leather = "#2A2030",
	metal = "#8A8AA0",
	gilt = "#E2C25A",
}, ROBE_BODY, GOWN_GEAR, "gwiezdna_suknia")

-- Owner 2026-12-13 ("the first 5 outfits for sale under Shared are broken: nothing on them, only colours"): the outfits
-- from before S132 (body colours and a part or two drawn from blocks) wear a sheet model each, in colours of their own
-- that no sheet outfit on the same model has. Their ids, prices and icons stay.
local function restyle(
	id: string,
	kit: string,
	colors: ClassLooks.Colors,
	body: { [string]: string }?,
	garments: { Garment }
)
	for _, def in LIST do
		if def.id == id and def.kind == "outfit" then
			def.color = colors.main
			def.color2 = colors.second
			def.parts = nil
			def.outfit = { colors = colors, body = body, garments = garments, shirt = 0, pants = 0, kit = kit }
			return
		end
	end
	error(`Cosmetics.restyle: no outfit {id}`)
end
restyle("outfit_ranger", "kit_lc_ranger", {
	main = "#3E5B33",
	second = "#6B4E2E",
	trim = "#D8C8A0",
	leather = "#4A3424",
	metal = "#7A7468",
}, nil, RANGER_GEAR)
restyle("outfit_paladin", "kit_lc_plate", {
	main = "#D8D2C0",
	second = "#C9A45C",
	trim = "#F2E6C0",
	leather = "#6A4A2A",
	metal = "#CFC8B6",
	gilt = "#E2B85A",
}, nil, PLATE_GEAR)
restyle("outfit_shadow", "kit_lc_shade", {
	main = "#2A1A3A",
	second = "#5A2A7A",
	trim = "#C890FF",
	leather = "#1E1622",
	metal = "#8A7A9A",
}, ROBE_BODY, SHADE_GEAR)
restyle("outfit_royal", "kit_lc_nightlord", {
	main = "#6B1F2A",
	second = "#E8C25A",
	trim = "#F4E2A0",
	leather = "#2A1A14",
	metal = "#B8A27A",
	gilt = "#E8C25A",
}, ROBE_BODY, NIGHTLORD_GEAR)
restyle("outfit_frost", "kit_lc_winter", {
	main = "#BFE3F2",
	second = "#4A8FE7",
	trim = "#EAF6FF",
	leather = "#5A6A7A",
	metal = "#8AA8C8",
	gilt = "#DDEEFF",
	fur = "#FFFFFF",
}, ROBE_BODY, WINTER_GEAR)
restyle("outfit_ember", "kit_lc_dread", {
	main = "#7A2A12",
	second = "#FF8A2A",
	trim = "#FFC24A",
	leather = "#3A1E12",
	metal = "#4A3A34",
	gilt = "#E0A040",
	fur = "#3A2A22",
}, ROBE_BODY, DREAD_GEAR)
restyle("outfit_druid", "kit_lc_monk", {
	main = "#5E7A3A",
	second = "#A88A5A",
	trim = "#E0D0A0",
	leather = "#6A4A2A",
	metal = "#7A6A4A",
}, ROBE_BODY, MONK_GEAR)
restyle("outfit_saint", "kit_lc_rose", {
	main = "#F4EFE0",
	second = "#FFD86A",
	trim = "#FFF8E0",
	leather = "#8A6A3A",
	metal = "#D8C8A0",
	gilt = "#F2C84A",
}, ROBE_BODY, GOWN_GEAR)
restyle("outfit_vip_herald", "kit_lc_priest", {
	main = "#1F2E5A",
	second = "#E8C25A",
	trim = "#C8D4F0",
	leather = "#3A2A1E",
	metal = "#B8A27A",
	gilt = "#E8C25A",
}, ROBE_BODY, PRIEST_GEAR)
restyle("outfit_wayfarer", "kit_lc_wanderer", {
	main = "#4A3E2E",
	second = "#7A2E22",
	trim = "#D8C8A8",
	leather = "#A8865A",
	metal = "#6A5A4A",
}, ROBE_BODY, WANDERER_GEAR)
restyle("outfit_s1_frostwarden", "kit_lc_plate", {
	main = "#1E2A4A",
	second = "#C9D8E8",
	trim = "#9ED8FF",
	leather = "#2A3442",
	metal = "#9DB4C8",
	gilt = "#DDEEFF",
}, nil, PLATE_GEAR)
-- powroty/przepustka 2026-12-15: season 2 outfits
restyle("outfit_s2_tracker", "kit_lc_ranger", {
	main = "#4A4A5A",
	second = "#8A7A9A",
	trim = "#C8C0E0",
	leather = "#3A3040",
	metal = "#8A8A9A",
}, nil, RANGER_GEAR)
restyle("outfit_s2_wolfnight", "kit_lc_shade", {
	main = "#2A2440",
	second = "#B8B0D8",
	trim = "#E8E8F8",
	leather = "#1E1A2A",
	metal = "#8A90A8",
}, ROBE_BODY, SHADE_GEAR)
restyle("outfit_s2_alpha", "kit_lc_nightlord", {
	main = "#1E1E2E",
	second = "#C8C8D8",
	trim = "#E8C878",
	leather = "#2A2430",
	metal = "#9A9AB0",
	gilt = "#E8D8A8",
}, ROBE_BODY, NIGHTLORD_GEAR)

-- 2026-12-26: the outfits won in the game wear body B looks (Data/RewardOutfits); their ids and sources stay, and the kits
-- above stand in until the models are in the place, their main cloth in the look's colour.
for _, reward in RewardOutfits.list do
	for _, def in LIST do
		if def.id == reward.cosmetic then
			local spec = def.outfit :: ClassLooks.OutfitSpec
			def.color = reward.cloth
			spec.colors.main = reward.cloth
			spec.bodyB = reward.id
		end
	end
end

-- S159w (owner 2026-10-20): the caravan dyes of the wandering merchant (Data/WanderingMerchant.dyes), one a visit for gold,
-- never for shards (price 0, obtain.merchant, never in the offer of the week). Warm trade-road colours of his canvas.
-- Off the wiki until the merchant's article.
add("dye_caravan_saffron", "dye", 0, "◐", "#D8A43A", {
	color2 = "#5A3E26",
	obtain = { merchant = true },
	wiki = false,
	dye = { main = "#D8A43A", second = "#5A3E26" },
})
add("dye_caravan_plum", "dye", 0, "◐", "#7A3E5A", {
	color2 = "#E8D8B0",
	obtain = { merchant = true },
	wiki = false,
	dye = { main = "#7A3E5A", second = "#E8D8B0" },
})
add("dye_caravan_teal", "dye", 0, "◐", "#2E6B6B", {
	color2 = "#D8C08A",
	obtain = { merchant = true },
	wiki = false,
	dye = { main = "#2E6B6B", second = "#D8C08A" },
})
add("dye_caravan_rust", "dye", 0, "◐", "#9A4A2A", {
	color2 = "#3A3A3E",
	obtain = { merchant = true },
	wiki = false,
	dye = { main = "#9A4A2A", second = "#3A3A3E" },
})

-- Owner 2026-12-07 (look shop): one "look" cosmetic per premium creator choice (Data/ClassLooks `paid`), its price
-- and weekly flag from the choice; the swatch is the choice's own colour (a skin tone) or the field's.
local LOOK_ICONS: { [string]: { icon: string, color: string } } = {
	face = { icon = "○", color = "#D6A57C" },
	skin = { icon = "◐", color = "#D6A57C" },
	hair = { icon = "≫", color = "#5A3A24" },
	beard = { icon = "≫", color = "#4A3020" },
	detail = { icon = "☆", color = "#C9A45C" },
	paint = { icon = "¶", color = "#C08A3A" },
}
for _, field in ClassLooks.FIELDS do
	for _, choice in field.list do
		if type(choice.cosmetic) == "string" then
			local style = LOOK_ICONS[field.key] or LOOK_ICONS.detail
			add(choice.cosmetic, "look", choice.price or 0, style.icon, choice.color or style.color, {
				weekly = choice.weekly,
				unlock = { field = field.key, choice = choice.id },
			})
		end
	end
end

-- owner 2026-12-13 ("skins only change the colour, only the horse has any"): every mount has its own looks, each a
-- skinned gear model from Blender (armour, caparisons, banners, ornaments; tools/mountgear, Assets.MountGear) worn by
-- that mount only. The older skins keep their ids (owned stays owned) and get the mount they now fit.
local MOUNT_OF: { [string]: string } = {
	mountskin_herald = "mount_horse",
	mountskin_dragonslayer = "mount_horse",
	mountskin_meadow = "mount_horse",
	mountskin_gladiator = "mount_horse",
	mountskin_raven = "mount_horse",
	mountskin_dapple = "mount_horse",
	mountskin_cinder = "mount_azgor",
	mountskin_shade = "mount_morvane",
	mountskin_spring = "mount_morvane",
	mountskin_lantern = "mount_morvane",
	mountskin_s1_frost = "mount_vaelgrath",
	mountskin_ivory = "mount_royal",
}
local function mountSkin(
	id: string,
	mount: string,
	price: number,
	icon: string,
	color: string,
	color2: string,
	fx: { any }?
)
	add(id, "mountskin", price, icon, color, {
		weekly = true,
		color2 = color2,
		mount = mount,
		skin = { tint = false, fx = fx },
	})
end
-- Azgor (lion)
mountSkin("mountskin_lion_sun", "mount_azgor", 900, "⊙", "#F3EEDF", "#D4AF37", {
	{ bone = "tripo::Head_2", kind = "light", color = "#FFD86A" },
})
mountSkin("mountskin_lion_war", "mount_azgor", 700, "⇔", "#8E1B1B", "#B9BEC6")
mountSkin("mountskin_lion_desert", "mount_azgor", 500, "◈", "#AE8340", "#2F7F7A")
-- Grimrok (warg)
mountSkin("mountskin_warg_bone", "mount_grimrok", 700, "∅", "#E8DCC0", "#4A3628")
mountSkin("mountskin_warg_raider", "mount_grimrok", 600, "⇔", "#7A1414", "#151515")
mountSkin("mountskin_warg_frost", "mount_grimrok", 800, "✽", "#DCEBF5", "#6FA8DC", {
	{ bone = "tripo::Spine_1", kind = "frost", color = "#BFEFFF" },
})
mountSkin("mountskin_warg_shadow", "mount_grimrok", 900, "◐", "#231833", "#8A5CF6", {
	{ bone = "tripo::Spine_1", kind = "wisp", color = "#B48CFF" },
	{ bone = "tripo::Spine_1", kind = "light", color = "#8A5CF6" },
})
-- Morvane (reindeer)
mountSkin("mountskin_stag_moon", "mount_morvane", 800, "◐", "#2A2F5A", "#C9D3F2", {
	{ bone = "tripo::Head_1", kind = "sparkle", color = "#DDE6FF" },
})
-- Vaelgrath (drake)
mountSkin("mountskin_drake_rider", "mount_vaelgrath", 700, "◈", "#8C1C1C", "#D4AF37")
mountSkin("mountskin_drake_obsidian", "mount_vaelgrath", 1000, "◆", "#141418", "#D4AF37")
mountSkin("mountskin_drake_storm", "mount_vaelgrath", 900, "※", "#203A5A", "#7FE8FF", {
	{ bone = "tripo::Spine_2", kind = "sparkle", color = "#7FE8FF" },
	{ bone = "tripo::Head_2", kind = "light", color = "#6FE0FF" },
})
-- Royal griffin
mountSkin("mountskin_griffin_sky", "mount_royal", 800, "〜", "#2E6DB4", "#E8EEF5")
mountSkin("mountskin_griffin_gold", "mount_royal", 1100, "❖", "#5E1018", "#C4922F")
mountSkin("mountskin_griffin_wild", "mount_royal", 600, "✽", "#B08A5A", "#C8553D")

-- effects of the older skins, now on their gear
local OLD_FX: { [string]: { any } } = {
	mountskin_cinder = {
		{ bone = "tripo::Spine_0", kind = "embers", color = "#FF7A2A" },
		{ bone = "tripo::Head_2", kind = "light", color = "#FF7A2A" },
	},
	mountskin_shade = {
		{ bone = "tripo::Head_1", kind = "wisp", color = "#5CFF9D" },
		{ bone = "tripo::Spine_3", kind = "wisp", color = "#5CFF9D" },
	},
	mountskin_spring = { { bone = "tripo::Head_1", kind = "petals", color = "#F49AC2" } },
	mountskin_lantern = { { bone = "tripo::Head_1", kind = "light", color = "#FFC24A" } },
	-- the pack's lantern, behind the saddle on the right: the nearest bone that does not swing with the leg
	mountskin_dapple = { { bone = "tripo::1_Right_Limb_0", kind = "light", color = "#FFBA6E" } },
	mountskin_s1_frost = { { bone = "tripo::Spine_2", kind = "frost", color = "#BFEFFF" } },
}
for _, def in LIST do
	local mount = MOUNT_OF[def.id]
	if mount then
		def.mount = mount
		local fx = OLD_FX[def.id]
		if fx and def.skin then
			def.skin.fx = fx
		end
	end
end

-- R11 v2: the dyes on a painted body B outfit (Data/OutfitDyes). There only the main cloth takes the dye and the second
-- colour is not seen, so dyes whose main colours are close would look alike; these get a colour of their own on body B.
-- The kit outfits and the swatches keep `dye.main`. tests/outfitdyes.spec keeps every two dyes apart.
local BODY_B_DYES: { [string]: string } = {
	dye_crimson = "#8A2434",
	dye_ivory = "#DDD0B0",
	dye_gold = "#A4791A",
	dye_huntgreen = "#6B7A2E",
	dye_trophybronze = "#6E4A2A",
	dye_falconblue = "#4C6C98",
	dye_s1_glacier = "#76ACCE",
	dye_s1_midnight = "#0A424E",
	dye_s1_icicle = "#A6E0DC",
	dye_s1_aurora = "#4CB48C",
	dye_s2_silverfur = "#94908A",
	dye_s2_bloodmoon = "#4A0E20",
	dye_s2_frostfur = "#DDE4F0",
	dye_s2_shadow = "#56565E",
	dye_s2_navy = "#101C4E",
	dye_s2_eclipse = "#4A1A5C",
	dye_s2_starlight = "#F8D47C",
	dye_caravan_saffron = "#D9822B",
	dye_caravan_plum = "#86406A",
	dye_caravan_teal = "#2A7E84",
}

-- 2026-12-25 (owner: a man / woman switch, outfits told apart): the outfits cut for one sex; the rest fit both.
local BODY: { [string]: Sex } = {
	outfit_b_zelazny_lord = "m",
	outfit_b_najemnik_polnocy = "m",
	outfit_b_mieszczanin = "m",
	outfit_b_szlachcic = "m",
	outfit_lc_tailcoat_count = "m",
	outfit_lc_nightlord_black = "m",
	outfit_lc_rose_starry = "f",
	outfit_b_zelazna_pani = "f",
	outfit_b_tarczowniczka = "f",
	outfit_b_wiedzma_ksiezyca = "f",
	outfit_b_strazniczka_plomienia = "f",
	outfit_b_lowczyni_jelenia = "f",
	outfit_b_mieszczka = "f",
	outfit_b_dama_dworu = "f",
	outfit_b_pani_nocy = "f",
}
-- man's outfit -> woman's outfit
local PAIRS: { [string]: string } = {
	outfit_lc_tailcoat_count = "outfit_lc_rose_starry",
	outfit_b_zelazny_lord = "outfit_b_zelazna_pani",
	outfit_b_najemnik_polnocy = "outfit_b_tarczowniczka",
	outfit_b_mieszczanin = "outfit_b_mieszczka",
	outfit_b_szlachcic = "outfit_b_dama_dworu",
	outfit_lc_nightlord_black = "outfit_b_pani_nocy",
}

local byId: { [string]: Def } = {}
for _, def in LIST do
	if def.kind == "outfit" then
		def.body = BODY[def.id]
		local painted = def.outfit ~= nil and def.outfit.bodyB ~= nil
		if def.price > 0 and def.obtain == nil and def.free ~= true and not painted then
			def.retiring = true
		end
	end
	if def.dye then
		def.dye.bodyB = BODY_B_DYES[def.id]
	end
	byId[def.id] = def
end
for man, woman in PAIRS do
	byId[man].pair, byId[woman].pair = woman, man
end

local KINDS: { Kind } = {
	"outfit",
	"aura",
	"light",
	"trail",
	"weapon",
	"pet",
	"mountskin",
	"dye",
	"frame",
	"title",
	"emote",
	"levelup",
	"look",
}

-- Wardrobe groups (S123): two-level tabs, every kind in exactly one group (tests/cosmetics2.spec). Mock-up R03: the
-- outfit, the effects, the companions, the marks and the gestures.
export type Group = { id: string, kinds: { Kind } }
local GROUPS: { Group } = {
	{ id = "look", kinds = { "outfit", "dye", "look" } },
	{ id = "effects", kinds = { "aura", "light", "trail", "weapon", "levelup" } },
	{ id = "companions", kinds = { "pet", "mountskin" } },
	{ id = "marks", kinds = { "title", "frame" } },
	{ id = "gestures", kinds = { "emote" } },
}

-- S123, DESIGN-17 §4: four cosmetics a week (Monday 00:00 UTC, Logic/Time.weekNumber), one at -30 %; the same on every
-- server (seeded Logic/Rng, no messaging). The discounted price is rounded to `round` shards (never below it); `salt`
-- moves the seed away from other weekly rolls.
local WEEKLY = table.freeze({ size = 4, discount = 0.3, round = 5, salt = 1723 })

Pace.tick()

return table.freeze({
	list = LIST,
	byId = byId,
	kinds = KINDS,
	groups = GROUPS,
	weekly = WEEKLY,
	PET_SCALE = 0.42, -- pet looks are built at this scale (S24)
	get = function(id: string): Def?
		return byId[id]
	end,
	-- owner 2026-12-13: the looks that fit mount `mountId`, in list order
	mountSkins = function(mountId: string): { Def }
		local out: { Def } = {}
		for _, def in LIST do
			if def.kind == "mountskin" and def.mount == mountId then
				table.insert(out, def)
			end
		end
		return out
	end,
	-- the gear model of a mount look (Assets.MountGear)
	gearOf = function(def: Def): string
		return def.gear or `gear_{def.id}`
	end,
})
