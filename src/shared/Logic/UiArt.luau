--!strict
-- Interface pictures (S119): the one place that knows the keys of the owner's interface art (the BRAKI-GRAFIK path of
-- the file without tylko_2d/ and .png, e.g. "umiejetnosci/skill_charge", "hud/menu_map", "mapy/meadows") and finds
-- them in the generated registry (Data/UiArt) and the id file (Data/UiArtSheets). Pure: no Roblox API (Lune tests).
-- A key without a cell / single, or a file without an id, means "draw today's glyph" (UI/UiArtState, ArtIcon).

local Items = require("../Data/Items")
local Maps = require("../Data/Maps")
local Products = require("../Data/Products")
local Registry = require("../Data/UiArt")
local Sheets = require("../Data/UiArtSheets")
local StarterOutfits = require("../Data/StarterOutfits")

export type Cell = Registry.Cell
export type Single = Registry.Single
export type Frame = Registry.Frame
export type Region = Registry.Region

local UiArt = {}

UiArt.CELL = Registry.CELL

-- Pictures without a game id of their own (hud/<name>, mapa/map_<kind>). tools/icons/ids.luau exports these lists.
UiArt.FIXED = table.freeze({
	hud = table.freeze({
		"pvp",
		"lock",
		"bound",
		"potion_empty",
		"attack",
		"sprint",
		"party_leader",
		"dead",
		"mail",
		"vip",
		-- S151b: the achievement categories (Data/Achievements.CATEGORIES; UiArt.achCategory, glyphs until the pictures)
		"ach_combat",
		"ach_bosses",
		"ach_explore",
		"ach_craft",
		"ach_social",
		"ach_journey",
		"ach_bestiary", -- powroty-kronika: the Kronika's bestiary category (glyph until the picture)
		-- S152b: the season pass button next to the login reward (Hud/SeasonButton; glyph ❖ until the picture)
		"season",
		-- 2026-12-24: the guild banner emblems (Data/GuildBanners; silhouettes in the banner's colour, UiArt.banner)
		"banner_clover",
		"banner_crown",
		"banner_flag",
		"banner_frost",
		"banner_hammers",
		"banner_knight",
		"banner_moon",
		"banner_seal",
		"banner_shield",
		"banner_star",
		"banner_sun",
		"banner_swords",
	}),
	map = table.freeze({
		"portal",
		"cave",
		"dungeon",
		"vein",
		"herb",
		"fishing",
		"player",
		"quest",
		"guide",
		"party",
		"recommended",
		"monster",
		"elite",
		"boss",
		"area",
		"npc",
		"lair", -- S134i: Elite II hideout (glyph ☠ until the owner's picture)
		"worldboss", -- S149b: the world boss and its barrow (glyph 👑 until the owner's picture)
	}),
})

-- Ids of the HUD bar and the game menu's tiles (Controllers/ScreenController MENU and TILE_DEFS; tests/uiart.spec
-- checks they match).
UiArt.MENUS = table.freeze({
	"inventory",
	"skills",
	"map",
	"quests",
	"guild",
	"party",
	"friends", -- S133: no picture yet (glyph ☺)
	"mounts",
	"rankings", -- S124: no picture yet (glyph 👑)
	"arena", -- S126: no picture yet (glyph ⚔)
	"bloodmoon", -- S129: no picture yet (glyph 🌙)
	"achievements", -- S151b: no picture yet (glyph ★)
	"wardrobe",
	"premium",
	"menu",
})

-- HUD R02 (F0c): names of the drawn HUD sheets (tools/icons/build_hud_r02.py, import_ui.py --hud). hudicons = colour
-- icons in 128 px cells (keys "hudicons/<name>"), hudframes / hudfx = regions (keys "hudframes/<name>", "hudfx/<name>",
-- some with a 9-slice SliceCenter), loading = 1280x720 loading pictures ("loading/<name>"). Until the files get an id
-- in Data/UiArtSheets, every caller draws as before (code frames, glyphs).
UiArt.HUD = table.freeze({
	icons = table.freeze({
		"achievements",
		"alchemy",
		"arena",
		"attack",
		"auto",
		"auto_potion",
		"bestiary",
		"bloodmoon",
		"book",
		"calendar",
		"cave",
		"character",
		"chat",
		"coins",
		"craft",
		"crest_animal",
		"crest_beast",
		"crest_dragon",
		"crest_elemental",
		"crest_humanoid",
		"crest_undead",
		"crown",
		"cue_run",
		"cue_together",
		"dice",
		"drawer",
		"emotes",
		"feast",
		"fishing",
		"freeze",
		"friends",
		"fx_clap",
		"fx_flex",
		"fx_heart",
		"fx_laugh",
		"fx_moon",
		"fx_note",
		"fx_puff",
		"fx_sleep",
		"fx_snow",
		"fx_sparkle",
		"fx_tear",
		"fx_wolf",
		"gift",
		"glory",
		"guide",
		"guild",
		"heart",
		"herb",
		"hunt",
		"inventory",
		"it_armor",
		"it_bow",
		"it_helmet",
		"it_potion_hp",
		"it_potion_mp",
		"it_ring",
		"it_staff",
		"it_sword",
		"jump",
		"layout",
		"login",
		"luck",
		"lure",
		"mail",
		"mana",
		"map",
		"md_arena",
		"md_boss",
		"md_event",
		"md_moon",
		"md_quests",
		"md_timers",
		"md_tourney",
		"medal_1",
		"medal_2",
		"medal_3",
		"menu",
		"mining",
		"more",
		"mount",
		"notice",
		"npc",
		"parcel",
		"party",
		"premium",
		"pvp",
		"quests",
		"rankings",
		"recall",
		"rest",
		"revive",
		"scroll",
		"search",
		"season",
		"settings",
		"ship",
		"sk_arrow",
		"sk_curse",
		"sk_fire",
		"sk_heal",
		"sk_ice",
		"sk_lightning",
		"sk_poison",
		"sk_shield",
		"sk_slash",
		"sk_whirl",
		"skills",
		"sprint",
		"st_info",
		"st_locked",
		"st_new",
		"st_wait",
		"st_warn",
		"star",
		"stats",
		"streak",
		"surrender",
		"swap",
		"target",
		"title",
		"trade",
		"trash",
		"unlock",
		"upgrade",
		"vip",
		"wagon",
		"walk",
		"wardrobe",
		"whatsnew",
	}),
	frames = table.freeze({
		"buff",
		"chevron",
		"corner",
		"debuff",
		"medallion",
		"plate",
		"rarity_common",
		"rarity_heroic",
		"rarity_legendary",
		"rarity_mythic",
		"rarity_unique",
		"ribbon",
		"slider_groove",
		"slider_knob",
		"wedge",
		"window",
	}),
	fx = table.freeze({
		"clock_half",
		"edge_flash",
		"lantern_dim",
		"lantern_lit",
		"lantern_out",
		"plank",
		"rays",
		"vignette",
	}),
	loading = table.freeze({ "brama" }),
})

-- Menu id -> its HUD R02 icon when the names differ (UiArt.menu).
-- R02 ikony: the gear button's id is "menu" (owner 2026-12-09: it opens the settings); hudicons/menu is the three bars.
local MENU_HUD_ICON: { [string]: string } = { mounts = "mount", menu = "settings" }

-- Atlas styles: silhouettes (white on transparent) are tinted with the colour of the glyph they replace.
UiArt.STYLE = table.freeze({
	skills = table.freeze({ tint = false }),
	status = table.freeze({ tint = false }),
	emblems = table.freeze({ tint = false }),
	hud = table.freeze({ tint = true }),
	map = table.freeze({ tint = true }),
	shop = table.freeze({ tint = false }),
	hudicons = table.freeze({ tint = false }), -- HUD R02: colour icons, never tinted
	hudframes = table.freeze({ tint = false }),
	hudfx = table.freeze({ tint = false }), -- white pieces (clock, flash) take ImageColor3 from their caller
})

-- Gathering node family of the map sketches -> map icon name.
local NODE_ICON: { [string]: string } = { vein = "vein", bush = "herb", fishing = "fishing" }

local passKeys: { [string]: boolean } = {}
for _, pass in Products.passes do
	passKeys[pass.key] = true
end

-- ------------------------------------------------------------------------------------------------ keys

function UiArt.skill(id: string): string
	return `umiejetnosci/skill_{id}`
end

function UiArt.effect(kind: string): string
	return `efekty/effect_{kind}`
end

function UiArt.element(element: string): string
	return `zywioly/element_{element}`
end

function UiArt.profile(id: string): string
	return `profile/profile_{id}`
end

function UiArt.guildSkill(id: string): string
	return `gildia/guild_{id}`
end

function UiArt.classEmblem(classId: string): string
	return `klasy/class_{string.lower(classId)}`
end

function UiArt.classPortrait(classId: string): string
	return `klasy/portrait_{string.lower(classId)}`
end

function UiArt.title(id: string): string
	return `tytuly/title_{id}`
end

-- HUD R02 keys (UiArt.HUD lists the names).
function UiArt.hudIcon(name: string): string
	return `hudicons/{name}`
end

function UiArt.hudFrame(name: string): string
	return `hudframes/{name}`
end

function UiArt.hudFx(name: string): string
	return `hudfx/{name}`
end

function UiArt.loading(name: string): string
	return `loading/{name}`
end

function UiArt.hud(name: string): string
	return `hud/{name}`
end

-- S151b: an achievement category (one of UiArt.FIXED.hud "ach_<cat>").
function UiArt.achCategory(cat: string): string
	return `hud/ach_{cat}`
end

-- A guild banner's emblem (Data/GuildBanners id): a silhouette, tinted with the banner's colour.
function UiArt.banner(emblemId: string): string
	return `hud/banner_{emblemId}`
end

-- Equipment slot id (ring1 / ring2 share "ring") -> empty slot silhouette.
function UiArt.slot(slotId: string): string
	return `hud/slot_{Items.slotGroup[slotId] or slotId}`
end

-- Map / minimap icon; `family` only for "node" (vein | bush | fishing from the sketch icon id).
function UiArt.mapIcon(kind: string, family: string?): string
	if kind == "node" then
		return `mapa/map_{NODE_ICON[family or "vein"] or "vein"}`
	end
	return `mapa/map_{kind}`
end

function UiArt.service(name: string): string
	return `mapa/service_{name}`
end

-- Services without a silhouette of their own in the map atlas yet: the picture that means the same thing.
local SERVICE_PICTURE: { [string]: string } = table.freeze({
	talk = "hudicons/chat",
	weaponsmith = "hudicons/it_sword",
	armorer = "hudicons/it_armor",
	jeweler = "hudicons/it_ring",
	angler = "mapa/map_fishing",
	voyage = "hudicons/ship",
	wagon = "hudicons/wagon",
})

-- The picture of an NPC service: its silhouette (UiArt.service) once the atlas has it, else its stand-in.
function UiArt.serviceIcon(name: string): string
	local own = UiArt.service(name)
	return if Registry.ICONS[own] then own else SERVICE_PICTURE[name] or own
end

-- Icon of an NPC on the maps and over its head: its first service besides "talk" ("story" for the story tellers);
-- an NPC with no service but talk is a plain "map_npc".
function UiArt.serviceOfNpc(npc: any): string -- an NpcDef (Data/Npcs), or any { services = { ... } }
	for _, service: string in npc.services do
		if service ~= "talk" then
			return UiArt.serviceIcon(service)
		end
	end
	return UiArt.mapIcon("npc")
end

function UiArt.mark(id: string): string
	return `mapa/mark_{id}`
end

function UiArt.map(mapId: string): string
	return `mapy/{mapId}`
end

-- Premium shop entry: a Gamepass key -> "sklep/pass_<key>", anything else (shards_<n>, respawn, rename, wardrobe)
-- -> "sklep/<key>".
function UiArt.shop(key: string): string
	if passKeys[key] then
		return `sklep/pass_{key}`
	end
	return `sklep/{key}`
end

function UiArt.cosmetic(id: string): string
	-- a title's card shows the title's own medal unless the shop sheet has a picture of its own
	if string.sub(id, 1, 6) == "title_" and not Registry.ICONS[`kosmetyki/{id}`] and Registry.ICONS[`tytuly/{id}`] then
		return `tytuly/{id}`
	end
	return `kosmetyki/{id}`
end

-- R11: the new picture of a remade cosmetic (an older outfit on body B, REDRAWN), next to its old one, which stays until
-- the new sheet is uploaded.
function UiArt.remade(id: string): string
	return UiArt.cosmetic(`{id}_b`)
end

-- K02 (2026-12-26): new outfits have no old picture: until their sheet is uploaded their tile shows the picture of the
-- closest outfit there is (the pair's other half, else one of the same class).
UiArt.STAND_IN = table.freeze({
	outfit_b_zelazna_pani = "outfit_b_zelazny_lord",
	outfit_b_tarczowniczka = "outfit_b_najemnik_polnocy",
	outfit_b_wiedzma_ksiezyca = "outfit_lc_wizard_star_b",
	outfit_b_strazniczka_plomienia = "outfit_b_kaplan_switu",
	outfit_b_lowczyni_jelenia = "outfit_b_straznik_lasu",
	outfit_b_mieszczka = "outfit_b_mieszczanin",
	outfit_b_dama_dworu = "outfit_b_szlachcic",
	outfit_b_pani_nocy = "outfit_lc_nightlord_black_b",
	-- R24: the reward outfits that never had a picture: the outfit they are cut from (Data/RewardOutfits)
	outfit_s2_alpha = "outfit_lc_nightlord_black_b",
	outfit_s2_tracker = "outfit_b_wedrowiec",
	outfit_s2_wolfnight = "outfit_hunter_wolfpelt_b",
	-- 2026-12-27: the outfits of Grimrok and Vaelgrath, the same way, until their sheet (ui_shop_15)
	outfit_warrior_meadows = "outfit_cleric_inquisitor_b",
	outfit_mage_meadows = "outfit_mage_autumn_b",
	outfit_cleric_meadows = "outfit_cleric_dawnguard_b",
	outfit_hunter_meadows = "outfit_b_straznik_lasu",
	outfit_warrior_frostpeak = "outfit_b_rycerz_zmierzchu",
	outfit_mage_frostpeak = "outfit_b_popielny_arcymag",
	outfit_cleric_frostpeak = "outfit_b_wyrocznia",
	outfit_hunter_frostpeak = "outfit_lc_shade_night_b",
} :: { [string]: string })

-- R16-R27: the cosmetics whose effect or model was remade and whose old picture is already in an uploaded sheet.
UiArt.REDRAWN = table.freeze({
	"aura_ancestorfrost",
	"aura_arena_crown",
	"aura_arena_diamond",
	"aura_arena_ember",
	"aura_arena_frost",
	"aura_arena_moon",
	"aura_arena_season",
	"aura_arena_storm",
	"aura_cauldron",
	"aura_champion",
	"aura_ember",
	"aura_frost",
	"aura_gladiator",
	"aura_gold",
	"aura_s1_frostmist",
	"aura_s1_starfrost",
	"aura_s1_winterheart",
	"aura_s2_duskmist",
	"aura_s2_nightheart",
	"aura_s2_starnight",
	"aura_shadow",
	"aura_valor",
	"aura_vip_bloodrose",
	"aura_vip_hearth",
	"levelup_embers",
	"levelup_frost",
	"levelup_gatherer",
	"levelup_radiance",
	"levelup_runes",
	"levelup_s1_aurora",
	"levelup_s1_hoarfrost",
	"mountskin_cinder",
	"mountskin_dapple",
	"mountskin_dragonslayer",
	"mountskin_drake_obsidian",
	"mountskin_drake_rider",
	"mountskin_drake_storm",
	"mountskin_gladiator",
	"mountskin_griffin_gold",
	"mountskin_griffin_sky",
	"mountskin_griffin_wild",
	"mountskin_herald",
	"mountskin_ivory",
	"mountskin_lantern",
	"mountskin_lion_desert",
	"mountskin_lion_sun",
	"mountskin_lion_war",
	"mountskin_meadow",
	"mountskin_raven",
	"mountskin_s1_frost",
	"mountskin_shade",
	"mountskin_spring",
	"mountskin_stag_moon",
	"mountskin_warg_bone",
	"mountskin_warg_frost",
	"mountskin_warg_raider",
	"mountskin_warg_shadow",
	"pet_cat",
	"pet_dragon",
	"pet_fox",
	"pet_frog",
	"pet_hound",
	"pet_owl",
	"pet_s1_snowfox",
	"pet_wisp",
	"trail_mist",
	"trail_spark",
	"trail_vip_thaw",
	"weapon_frost",
	"weapon_gladiator",
	"weapon_holy",
})

-- R10: the class's own outfit (the wardrobe's "class outfit" tile).
function UiArt.classOutfit(classId: string): string
	return UiArt.cosmetic(`outfit_class_{string.lower(classId)}`)
end

function UiArt.boss(id: string): string
	return `bossowie/boss_{id}`
end

function UiArt.dungeon(bossId: string): string
	return `lochy/dungeon_{bossId}`
end

-- Ikony drzewek R01: a tree 2.0 node that is not a skill (passive, modify, keystone, luck, aura; node ids are unique in
-- the game). A skill node keeps UiArt.skill(node.skill).
function UiArt.treeNode(nodeId: string): string
	return `drzewka/node_{nodeId}`
end

-- Ikony drzewek R01: a direction head ("drzewka/dir_<Class>_<direction>") or a branch head. A branch takes the long
-- form "dir_<Class>_<direction>_<branch>" (Cleric: branch ids repeat between its directions) when the registry has it,
-- else the short "dir_<Class>_<branch>" when that one is there; neither = the long form (no picture: the glyph stays).
-- `icons` replaces Data/UiArt ICONS (tests).
function UiArt.treeHead(classId: string, directionId: string, branchId: string?, icons: { [string]: any }?): string
	if not branchId then
		return `drzewka/dir_{classId}_{directionId}`
	end
	local long = `drzewka/dir_{classId}_{directionId}_{branchId}`
	local short = `drzewka/dir_{classId}_{branchId}`
	local cells: { [string]: any } = icons or Registry.ICONS
	if cells[long] == nil and cells[short] ~= nil then
		return short
	end
	return long
end

-- ------------------------------------------------------------------------------------------------ registry

function UiArt.cell(key: string?): Cell?
	return if key then Registry.ICONS[key] else nil
end

function UiArt.single(key: string?): Single?
	return if key then Registry.SINGLES[key] else nil
end

-- The wardrobe's pictures of the free starting outfits: the head-to-belt square of their creator tiles.
local STARTER_TOP = 60 -- px under the tile's upper edge
local starterRegions: { [string]: Region } = {}
for _, classId in StarterOutfits.ROWS do
	for _, starter in StarterOutfits.of(classId) do
		local picture = StarterOutfits.picture(starter.id)
		if starter.cosmetic and picture then
			starterRegions[`kosmetyki/{starter.cosmetic}`] =
				{ file = picture.sheet, x = picture.x, y = picture.y + STARTER_TOP, w = picture.w, h = picture.w }
		end
	end
end

-- HUD R02: a piece of the hudframes / hudfx sheets (file, x, y, w, h, slice = SliceCenter x0, y0, x1, y1), nil
-- for any other key.
function UiArt.region(key: string?): Region?
	return if key then Registry.REGIONS[key] or starterRegions[key] else nil
end

-- HUD R02: the uploaded asset id and the piece of a region key, nil while its sheet has no id (draw in code).
function UiArt.regionArt(key: string?, ids: { [string]: string }?): (string?, Region?)
	local region = UiArt.region(key)
	if not region then
		return nil, nil
	end
	local id = UiArt.idOf(region.file, ids)
	if not id then
		return nil, nil
	end
	return id, region
end

-- Painted map square in map-relative studs (from the wiki SVG viewBox), nil without a painted map.
function UiArt.mapFrame(mapId: string): Frame?
	return Registry.MAP_FRAMES[mapId]
end

-- 2026-12-08 (owner: "mapa jest nadal kwadratowa na podglądzie M"): the painted map's square while it still frames
-- the map as it is, else nil. A picture is painted over the map of its day: once a map changes its size (the
-- reshaped regions grew from 1600 studs to about 2000 with a free edge) the picture shows land that is gone, so the
-- map windows draw the land themselves (UI/MapReliefState, the sketch) until a new picture is imported (the importer
-- frames it by the current wiki SVG, so it matches again).
UiArt.FRAME_SLACK = 0.04 -- share of the map's side a painted frame may be off by (size and centre)
function UiArt.paintedFrame(mapId: string): Frame?
	local frame = Registry.MAP_FRAMES[mapId]
	local map = Maps.get(mapId)
	if not frame or not map then
		return nil
	end
	local side = math.max(map.size.x, map.size.z)
	local slack = side * UiArt.FRAME_SLACK
	if
		math.abs(frame.size - side) > slack
		or math.abs(frame.x0 + frame.size / 2) > slack
		or math.abs(frame.z0 + frame.size / 2) > slack
	then
		return nil
	end
	return frame
end

-- File of a key: its atlas sheet or its single picture.
function UiArt.fileOf(key: string?): string?
	local cell = UiArt.cell(key)
	if cell then
		local files = Registry.ATLASES[cell.atlas]
		return if files then files[cell.s] else nil
	end
	local single = UiArt.single(key)
	if single then
		return single.file
	end
	local region = UiArt.region(key)
	return if region then region.file else nil
end

-- Asset id of a file ("rbxassetid://..."), nil when it is not uploaded yet. `ids` replaces Data/UiArtSheets (tests).
function UiArt.idOf(file: string?, ids: { [string]: string }?): string?
	if not file then
		return nil
	end
	local id = (ids or Sheets)[file]
	return if id and id ~= "" then id else nil
end

-- HUD R02: the colour icon "hudicons/<name>" once its sheet has an id, else the old silhouette "hud/menu_<id>" (so an
-- empty id draws exactly as before). `ids` replaces Data/UiArtSheets (tests).
function UiArt.menu(id: string, ids: { [string]: string }?): string
	local hudKey = UiArt.hudIcon(MENU_HUD_ICON[id] or id)
	if UiArt.idOf(UiArt.fileOf(hudKey), ids) then
		return hudKey
	end
	return `hud/menu_{id}`
end

-- Atlas name of a key (nil for singles and unknown keys).
function UiArt.atlasOf(key: string?): string?
	local cell = UiArt.cell(key)
	return if cell then cell.atlas else nil
end

-- Silhouette atlas: the picture takes the colour of the glyph.
function UiArt.tinted(key: string?): boolean
	local atlas = UiArt.atlasOf(key)
	local style = if atlas then (UiArt.STYLE :: any)[atlas] else nil
	return style ~= nil and style.tint == true
end

-- Every atlas file in order (atlas name, then sheet), and every single picture file.
function UiArt.atlasFiles(): { string }
	local out = {}
	local names = {}
	for name in Registry.ATLASES do
		table.insert(names, name)
	end
	table.sort(names)
	for _, name in names do
		for _, file in Registry.ATLASES[name] do
			table.insert(out, file)
		end
	end
	return out
end

function UiArt.singleFiles(): { string }
	local out = {}
	for _, single in Registry.SINGLES do
		table.insert(out, single.file)
	end
	table.sort(out)
	return out
end

-- Keys of one atlas, sorted (admin /icongrid ui <atlas>).
function UiArt.keysOf(atlas: string): { string }
	local out = {}
	for key, cell in Registry.ICONS do
		if cell.atlas == atlas then
			table.insert(out, key)
		end
	end
	table.sort(out)
	return out
end

UiArt.ATLAS_NAMES = table.freeze({ "skills", "status", "emblems", "hud", "map", "shop", "hudicons" })

return table.freeze(UiArt)
