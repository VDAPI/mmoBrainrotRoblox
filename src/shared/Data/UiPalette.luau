--!strict
-- S135 "Parchment and iron" (owner's mock-up A, 2026-10-15; DESIGN §23): the only place with interface colour values.
-- Pure hex data (Lune, wiki, tests); UI/Theme builds the Color3 roles from it (Theme.Paper, Theme.Iron, Theme.Brass,
-- Theme.Wood, Theme.Stone, Theme.Resource, Theme.Zone). Every text-on-background pair the interface uses is in PAIRS
-- with its WCAG minimum (text 4.5:1, informative edges 3:1) and tests/uipalette.spec checks each one. Decorative lines
-- (`rule`, `brass.line`, the wood's grain and seams) carry no information and are not in PAIRS.
--
-- Owner 2026-12-09 (his plan "zrobić w stylu drewnianej tablicy"): a wooden frame, tabs on top and on the left in the
-- colour of stone, a dark board inside and light text. R02 F0a (owner 2026-12-15, family A "Iron and amber"): the
-- board is navy (`paper` keeps its role name), the frame dark oak (`wood`), the stone cold (`stone`), the HUD navy
-- iron with an amber rim (`iron`), the primary button amber (`accent`). The rarities keep their parchment colours
-- (Rarities.textHex / paperHex) for the wiki's light pages; the game draws rarity names in their night colours on
-- every surface (UI/ItemText).
--
-- Two surfaces with the same roles:
--   paper  the inside of windows (the navy board, light text)
--   iron   title bars of popovers, tooltips, HUD, overlays, nameplates (navy iron, warm light text)
-- Roles: surface (base), raised (slot, card), sunken (field, alternate row), hover, selected, text, textMuted, label
-- (upper-case section labels), heading, border (informative edge), rule (decorative line), accent (primary button)
-- with accentText, danger (error text and danger button) with dangerText (text on a danger button), success,
-- warning, link.

local Contrast = require("../Logic/Contrast")

export type Surface = {
	surface: string,
	raised: string,
	sunken: string,
	hover: string,
	selected: string,
	text: string,
	textMuted: string,
	label: string,
	heading: string,
	border: string,
	rule: string,
	accent: string,
	accentText: string,
	danger: string,
	dangerText: string,
	success: string,
	warning: string,
	link: string,
}

export type Pair = { fg: string, bg: string, min: number, what: string }

-- R02 F0a (family A "Iron and amber", owner 2026-12-15, art/zespol/hud/_kit/kit.css ?r=A): the board inside windows
-- is the navy board (kit --board / --board2 / --board-sunk), its text cold white, labels and headings warm brass;
-- the primary button is amber with dark text (P3: amber replaces the 2026-12-09 green).
local paper: Surface = {
	surface = "#1E2230", -- kit --board (owner 2026-12-09 brown board #2E2219, S135 parchment #EFE3C6)
	raised = "#262B3C", -- kit --board2 (slot, card)
	sunken = "#151925", -- kit --board-sunk (field, alternate row)
	hover = "#2F3549",
	selected = "#383F57",
	text = "#EEF0F6",
	textMuted = "#A9B1C6",
	label = "#D9C39A",
	heading = "#F4DDA6",
	border = "#7C86A3",
	rule = "#3A4157", -- kit --board-line
	accent = "#C9862F", -- R02 P3: amber primary button (was the reference's green #3E7B2C)
	accentText = "#1B1206",
	danger = "#FF8A7E",
	dangerText = "#2A1810",
	success = "#96D981",
	warning = "#F2BA52",
	link = "#93C4F7",
}

-- R02 F0a: the HUD's navy iron (kit --hud-bg #1E2638 -> #141A29) with an amber rim (kit --hud-edge).
local iron: Surface = {
	surface = "#1B2230",
	raised = "#2A3344",
	sunken = "#121722",
	hover = "#323C50",
	selected = "#3A4560", -- kit --slate
	text = "#F1E7D2", -- kit --hud-text
	textMuted = "#AFB6C8", -- kit --hud-muted
	label = "#D9C39A",
	heading = "#F0CB78",
	border = "#B98A4A", -- kit --hud-edge (the amber rim)
	rule = "#5E4A30", -- kit --hud-edge2
	accent = "#C9862F",
	accentText = "#1B1206",
	danger = "#FFA196",
	dangerText = "#1B1206",
	success = "#8FD07A",
	warning = "#E8B04A",
	link = "#8DB8F0",
}

local UiPalette = {}

UiPalette.paper = paper
UiPalette.iron = iron

-- Window frame and accents: `frame` the strong edge (a selected card, a highlighted offer, the minimap's frame),
-- `line` the inner brass line (decorative), `bright` gold text accents on iron (guild tag, own name on the nameplate).
-- R02 F0a: the brass ramp of family A, `light` -> `frame` -> `dark` (kit button edge #F3D9A0 -> #B98A4A -> #4E3416:
-- okucia, rivets, the rim of the primary button and of the rarity fittings).
UiPalette.brass = {
	light = "#F3D9A0",
	frame = "#B98A4A",
	dark = "#4E3416",
	line = "#A8844E",
	bright = "#E8C25A",
}

-- R02 F0a (P3): the amber of the primary button and of every "on" state (toggle, slider fill, chosen segment's
-- underline, selected row's stripe): `base` the face, `top` its lit top, `hot` the lamp-hot highlight, `deep` the
-- bottom of its gradient, `text` dark text on it, `edgeLight` / `edgeDark` the brass rim, `glow` its halo.
UiPalette.accent = {
	base = "#C9862F",
	top = "#E5A54A",
	hot = "#FFD08A",
	deep = "#96631F",
	text = "#1B1206",
	edgeLight = "#FFF0C8",
	edgeDark = "#4E3416",
	glow = "#FFB35C",
}

-- Owner 2026-12-09, R02 F0a family A: the dark oak frame of windows and dialogs (UI/Wood): `base` / `light` / `dark`
-- the planks' grain (kit #3E2C1F / #57402C / #24180F), `seam` the joints between planks, `edge` the frame's outer line,
-- `bevel` its lit inner edge, `inset` the dark line round the board, `plaque` / `plaqueEdge` / `plaqueText` the title
-- plaque, `close*` the red x, `stud` / `studEdge` the corner rivets, `primaryEdge` the light rim of the primary
-- (amber) button, `danger` / `dangerText` a red button.
UiPalette.wood = {
	base = "#3E2C1F",
	light = "#57402C",
	dark = "#24180F",
	seam = "#120C07",
	edge = "#120C07",
	bevel = "#7B5A3C",
	inset = "#0B0F18",
	plaque = "#141823",
	plaqueEdge = "#C9A050",
	plaqueText = "#F6E7C4",
	close = "#A8362A",
	closeHover = "#C4473A",
	closeEdge = "#EBD8C6",
	closeText = "#FFFFFF",
	stud = "#D9B678",
	studEdge = "#3A2A12",
	primaryEdge = "#F3D9A0",
	danger = "#8E2A20",
	dangerText = "#FFF1EC",
}

-- Owner 2026-12-09, R02 F0a: cold stone for the tabs, the section bars and the plain buttons (kit --stone / --stone2):
-- `face` a tab / button, `top` the lighter top of its gradient, `hover`, `selected` the chosen tab, `edge` its dark
-- outline, `bevel` the light line on its top edge (decorative), `text` / `textMuted` (an unchosen tab's label).
UiPalette.stone = {
	face = "#3B4152",
	top = "#4A5165",
	hover = "#4F576C",
	selected = "#5A6278",
	edge = "#10131B",
	bevel = "#8A93AE",
	text = "#F1F3F8",
	textMuted = "#C9CED9",
}

-- drzewka 2.0 (2026-12-15): the colour of a class direction in the skills window by its role (SkillsWindow/TreeTab):
-- a graphic (stripe, frame, line); its text goes through Theme.readable.
UiPalette.direction = {
	damage = "#C8553D",
	tank = "#5B8DB8",
	healer = "#6FAE5C",
	support = "#D4A84B",
	luck = "#9B6FC8",
	default = "#B08A4E",
}

-- Resource bars: the fills on the dark `track` (>= 3:1 each; the shield and the heal too).
UiPalette.resource = {
	hp = "#D0402F",
	mana = "#4A7BE0",
	energy = "#D9B23A",
	exp = "#9563DE",
	track = "#0C0F18", -- R02 F0a: kit --track (navy black)
	-- R02 F0a (hud.postac / hud.grupa): an absorb shield over the HP bar and an incoming heal after its fill
	shield = "#CFE3FF",
	heal = "#7DE06A",
}

-- PvP zones (S16; the wiki reads them from here since S135).
UiPalette.zone = {
	green = "#4FD16B",
	yellow = "#E0C23B",
	red = "#D64A3E",
}

-- PvP indicator dot (S16): the zone colours plus the switching / locked states (PvpDot).
UiPalette.pvp = {
	switching = "#F0962E",
	locked = "#7C7F88",
	novice = "#5B9BD5", -- 2026-12-15 pvp_ochrona (P2): the novice shield (a shield in the dot)
}

-- Server-wide drop announcements (Announcement, HUD): the dark backdrop gradients and the mythic text.
UiPalette.announce = {
	legendaryGlow = "#3A2A10",
	legendaryBase = "#1B1D23",
	mythicGlow = "#4A0C0A",
	mythicBase = "#1B1013",
	mythicText = "#FFD0C8",
	-- audit R01 P4 (world events): the world events' and the merchant's banner in steel blue, apart from the loot's gold
	eventGlow = "#16293A",
	eventBase = "#161B22",
	eventFrame = "#7FA6C8",
	eventText = "#D8E7F4",
	-- S136: the mythic reveal's veil (LegendReveal), the death screen's red glow (Hud/DeathScreen)
	mythicVeil = "#2A0505",
	deathGlow = "#3A0D0B",
}

-- S136: arena league tiers (identity colours; text and edges through Theme.readable on parchment).
UiPalette.league = {
	bronze = "#A8703A",
	silver = "#B8BCC4",
	gold = "#D4A537",
	diamond = "#5EC8E6",
	master = "#B04AE0",
}

-- Currency glyphs shown before the atlases load (CurrencyIcon; identity colours, made readable per surface).
UiPalette.currency = {
	gold = "#E8C25A",
	exp = "#8E5BD9",
	dragon = "#E5302A",
	token = "#D9A441",
	huntmarks = "#9BC46A",
	trophy = "#C9A26B", -- Hunter A: Trophies (bone and bronze)
}

-- S136: medals of rankings, the arena and tournaments (places 1-3): a bright digit on an iron plaque (gold is not
-- readable as text on parchment).
UiPalette.medal = {
	gold = "#E8C25A",
	silver = "#C9CED6",
	bronze = "#D69A66", -- the S124 bronze #C48A58 was 4.47:1 on iron.raised
}

-- powroty/kronika 2026-12-15: the ranks of the Kronika's deeds (the ◆ of a row, the toast's edge, the profile): the
-- medal colours and an amber legendary, bright on the dark board and on iron.
UiPalette.deedRank = {
	bronze = "#D69A66",
	silver = "#C9CED6",
	gold = "#E8C25A",
	legendary = "#FF9F1C",
}

-- Owner 2026-12-08 (POPRAWKI1 #12, his reference tooltip): the item tooltip is a dark navy panel with a blue frame,
-- the header box a shade lighter; a statistic's name white, its number yellow; the requirements and the value under a
-- thin rule; "Equipped" over the worn item's panel beside it. Rarity names keep Rarities.nightHex (>= 4.5:1 on iron,
-- darker here). UI/Components/ItemTooltip draws it.
UiPalette.itemTip = {
	surface = "#101826",
	header = "#18243A",
	frame = "#3AA6DB",
	frameDim = "#2A6F96", -- the header box's edge, the worn panel's frame
	rule = "#2C3E55",
	text = "#F2F4F7",
	value = "#F5C542",
	muted = "#A9B8CA",
	good = "#8FD07A",
	bad = "#FF8A7E",
	caption = "#CFE6F5", -- "Założone" over the worn item's panel
}

-- R02 F0a (hud.dymki P5): the comparison column of the item tooltip: `better` / `worse` a stat above / below the worn
-- item, `same` an equal one (muted, so the eye goes to the changes). Theme.ItemTipDelta.
UiPalette.itemTip.delta = {
	better = "#8FD07A",
	worse = "#FF8A7E",
	same = "#8C9AAE",
}

-- R02 F0a (hud.sloty P6): the "+N" upgrade plaque grows with the level: +1-3 cream, +4-6 gold, +7-9 a burning amber
-- plaque (`flame` / `flameDeep` its fill, `flameText` its digits); the plaque behind cream and gold is iron.sunken.
UiPalette.upgrade = {
	low = "#EDE3CC",
	mid = "#FFD36A",
	flame = "#C9862F",
	flameDeep = "#7A4A12",
	flameText = "#FFF1C4",
}

-- R02 F0a: slot and button marks (hud.sloty P3/P4, hud.minimapa): `better` the green ▲ "better than worn" (fill
-- `better`, glyph `betterText`), `new` the amber spark ✦ of a new item / a new thing in a menu, `waiting` the
-- count badge (something waits: rewards to collect), `urgent` the red badge (act now), `req` the red strip
-- "Lv 42" under an item the character cannot use yet, `bound` the chain ring of a bound item.
UiPalette.badge = {
	better = "#3E9A2E",
	betterText = "#FFFFFF",
	new = "#FFC46E",
	waiting = "#C9862F",
	waitingText = "#1B1206",
	urgent = "#C4473A",
	urgentText = "#FFFFFF",
	req = "#7A1E18",
	reqText = "#FFB4A8",
	bound = "#B89CE0",
}

-- R02 F0a (family C's lamp light, kept in A): the glow of readiness (a skill off cooldown, a button to press, a
-- hovered amber control) and of the lamp-hot highlight.
UiPalette.glow = {
	ready = "#E5A54A",
	lamp = "#FFB35C",
	hot = "#FFD08A",
}

-- R02 F0a (hud.sloty P1): an item slot's face (kit .is: `top` -> `bottom`), the empty slot, the Heroic inner rim and
-- the state ring drawn 5 px OUTSIDE the slot (the rarity frame always stays): `hover`, `selected`, drop `ok` / `bad`.
UiPalette.slot = {
	top = "#283048",
	bottom = "#121726",
	empty = "#1A2133",
	heroicRim = "#9CC4FF",
	hover = "#F4EEE2",
	selected = "#FFF2D2",
	ok = "#7DE06A",
	bad = "#FF6A5E",
}

-- S136: HUD tiles and monster / NPC plates are iron with this background transparency; their pairs are checked on the
-- tile mixed with the brightest world behind it (snow, WORLD_BRIGHT). Badges on plates (level, group) are darker
-- (iron.sunken) and more opaque.
UiPalette.HUD_ALPHA = 0.15
UiPalette.BADGE_ALPHA = 0.1
UiPalette.WORLD_BRIGHT = "#E8EEF2"
-- The HUD tile over the brightest world: iron.surface and iron.raised at HUD_ALPHA mixed with WORLD_BRIGHT (the
-- backgrounds of Theme.readable(hex, "hud") and of the HUD pairs).
UiPalette.HUD_TILES = {
	Contrast.mix(iron.surface, UiPalette.WORLD_BRIGHT, UiPalette.HUD_ALPHA),
	Contrast.mix(iron.raised, UiPalette.WORLD_BRIGHT, UiPalette.HUD_ALPHA),
}

-- S136: monster name colours on the plate (DESIGN §15.1: Elite gold, Elite II purple, boss orange), lightened from the
-- S18 values to reach 4.5:1 on the HUD tile. Elites audit 2026-12-15 (one mark everywhere, no red): Elite gold (was
-- salmon red #FF9080), the colour of its ★ and of its ring on the ground. walka-A (audit walka-cel P5): red is
-- kept for "it hits you".
UiPalette.plate = {
	normal = "#F3E6C4",
	elite = "#FFC94D",
	elite2 = "#D9A0FF",
	boss = "#FF9F1C",
	trail = "#F2E6C9", -- the HP bar's trail fill (a bar, not text)
}

-- powroty/tytuly 2026-12-15 (audit "osiagniecia" §d): the four title rarities (Data/Titles `rarity`), on the nameplate
-- (the HUD tile) and in the backpack's title catalog (paper): common cream, rare blue, epic violet, legendary gold
-- (drawn "◆ Name ◆", Logic/Titles.decorate). A locked title in the catalog is paper.textMuted whatever its rarity.
UiPalette.titleRarity = {
	common = "#EFE3C6",
	rare = "#8EC5FF",
	epic = "#D2A6FF",
	legendary = "#F2C14E",
}

-- S136: NPC quest marks (NpcMarkState): plates, minimap and world map.
-- Q-fundament (docs/zespol/questy/R01/SPOJNE.md §3): the one quest palette. Kind by hue: `story` gold, `side` amber,
-- `repeat` blue (board, daily / weekly, hunting contracts); `ready` green only for "ready to hand in"; `primary` the
-- amber fill of a quest window's main button, `primaryText` its ink. The world map's quest category and the guide
-- arrow take `story` too (one gold, not four).
local QUEST_GOLD = "#E8C25A"
local QUEST_AMBER = "#F2A54A"
UiPalette.mark = {
	available = QUEST_GOLD,
	low = "#B3B6BF", -- S98 grey offer; lighter than the S25 #9A9DA8 (3.8:1 on the HUD tile)
	turnIn = QUEST_GOLD,
	active = "#B3B6BF",
	story = QUEST_GOLD,
	side = QUEST_AMBER,
	["repeat"] = "#8CCBF5", -- lighter than map.party #4A8FE7, so a repeatable mark never reads as a party member
	ready = "#8FD07A",
	primary = QUEST_AMBER,
}
-- The ink on a `mark.primary` button (a fill, not text on the HUD: tested as its own pair below).
UiPalette.markInk = "#2A1810"

-- S136: monster group sizes 1-4 (S19, UI/GroupColors): ground rings, the "xN" plate badge, minimap dots.
UiPalette.group = { "#C9CED6", "#4FD16B", "#FF9F1C", "#FF7A7A" }

-- S136: PvP zone colours as text on iron (ZoneBanner, minimap label): red lightened (#D64A3E is 3.7:1 on iron).
UiPalette.zoneText = {
	green = "#4FD16B",
	yellow = "#E0C23B",
	red = "#FF9080",
}

-- S136: chat channel colours (ChatController) on the chat window (`window`). General = iron.text, system = brass.bright.
-- Audit czat 2026-12-15: the window is the HUD's iron (iron.sunken; it was Roblox's default #191B1D).
UiPalette.chat = {
	window = "#211910",
	trade = "#E0A23B",
	party = "#6FB3FF",
	guild = "#6FD38A",
	whisper = "#D58CFF",
}

-- S136: HUD glyphs and edges (a graphic, >= 3:1 on iron and on the HUD tile over snow): the on-state glyphs of the
-- auto-hunt, lure and auto-potion buttons, the arena team edges, the Blood Moon panel edge. Text in these colours goes
-- through Theme.readable. The reds are lighter than their first S136 values (2.4-2.8:1 on the HUD tile).
UiPalette.glyph = {
	hunt = "#DE7058",
	lure = "#DC707A",
	potion = "#E06C60",
	amber = "#D9922E",
	ally = "#B8C85A",
	enemy = "#E06C60",
	blood = "#E6666C",
}

-- S136: the drawing of the world map and the minimap (Hud/Minimap, WorldMap/Canvas, WorldMap/Overlay): icons,
-- captions and markers are graphics on the painted terrain (DESIGN §23: the map drawing keeps its colours); the
-- frames, cards and panels around it use the roles. No pairs: the terrain behind them is the map's own picture.
UiPalette.map = {
	portal = "#B9A8FF",
	portalCaption = "#D8CCFF",
	cave = "#D9C9A8",
	caveCaption = "#F2B8A8",
	dungeon = "#D64A3E",
	dungeonMark = "#B8423A",
	lair = "#E0823C",
	lairCaption = "#F2C29A",
	worldBoss = "#8FD8FF", -- S149b: the world boss's crown and its barrow (icy blue, apart from the event's red)
	worldBossCaption = "#CDEBFA",
	-- Owner 2026-12-15 (minimap audit P3): gold is the quests' alone; ore is steel, the own flag rose, the guide
	-- ("Go to") aquamarine, the animals' family tan (tests/uipalette: none of them near the quest's hue)
	node = "#B8C4CC",
	vein = "#B8C4CC",
	bush = "#6FCF5A",
	fishing = "#5AA8E8",
	spawn = "#C9A45C",
	quest = QUEST_GOLD,
	guide = "#4FF0C8",
	flag = "#FF8FC8",
	event = "#E0564A",
	party = "#4A8FE7",
	npc = "#F2E8C9",
	label = "#FFFFFF",
	elite2 = "#C77BFF", -- the Elite II return timer line on the creature card
	-- W28: monster dots on the minimap by family (Data/Families): one clear hue each, readable on the painted maps
	famAnimal = "#C98F6B",
	famHumanoid = "#FF6A4A",
	famUndead = "#B98CFF",
	famBeast = "#FF9A3C",
	famElemental = "#4FD8F0",
	famDragon = "#5CE6A0",
	dotOutline = "#140E0A",
	-- Owner 2026-12-15 (minimap audit P3): monster dots by threat (Logic/LevelBand: grey band easy, green and white
	-- even, yellow hard, red too strong), Elites ringed red; the compass's north on the iron rim (stone.face)
	threatEasy = "#9A9A9A",
	threatEven = "#5FCF6B",
	threatHard = "#F08A3C",
	threatDeadly = "#E0503F",
	eliteRim = "#FF3B30",
	compassNorth = "#FF9A8A",
	-- Owner 2026-10-20 "Mapa": world map symbol categories (Logic/MapMarkers): one clear hue each, on a dark plate
	catQuest = QUEST_GOLD, -- Q-fundament: was #F5C542, one quest gold (mark.story)
	catShop = "#62D37E",
	catSmith = "#F08A3C",
	catBank = "#4FB8E8",
	catNpc = "#F2E8C9",
	catTravel = "#B58CFF",
	catCave = "#D9B98A",
	catDungeon = "#E0453A",
	catLair = "#FF9F1C",
	catArea = "#D8C27A",
	catExp = "#9FE36B", -- owner 2026-12-07: EXP spot markers (the marker itself takes its level band colour)
	catRoom = "#D9A0FF", -- audit 2026-12-15: cave rooms (the Elite II's ★★ and the room names)
	catBuilding = "#E3C98F", -- owner 2026-12-17: the city's important buildings (town hall, cloth hall...)
	plate = "#17110C", -- the dark disc behind every map symbol (reads on any terrain)
	cluster = "#F2E28A", -- the ring of a cluster badge (several symbols in one)
}

-- Neutral values: `plain` is an untinted image (ImageColor3 white), `shade` the black of overlays and text strokes.
UiPalette.neutral = {
	plain = "#FFFFFF",
	shade = "#000000",
	swatch = "#808080", -- S136: a colour swatch without data (wardrobe)
	bubbleBg = "#FAFAFA", -- S136: the default Roblox speech bubble in the wardrobe preview
	bubbleText = "#1E1E1E",
}

-- S135's parchment, the light page the rarities' parchment colours (Rarities.textHex / paperHex) are made for: the
-- wiki's light pages still use them (tests/uipalette.spec); the game's windows are the dark board since 2026-12-09.
UiPalette.parchment = {
	surface = "#EFE3C6",
	raised = "#E2D2AC",
}

-- lowienie-R02 (owner 2026-12-16): the Master Angler's cork order board and the legend gold of the catch card / atlas
UiPalette.fishBoard = {
	cork = "#5E4128",
	paper = "#E8DCC0",
	ink = "#2B2118",
	inkMuted = "#6B5A45",
	stamp = "#3F8A4A",
	slate = "#1F2430",
	legend = "#F2B84B",
}

UiPalette.SURFACES = { "paper", "iron" }
UiPalette.BACKGROUNDS = { "surface", "raised", "sunken", "hover", "selected" }
UiPalette.TEXT_ROLES = { "text", "textMuted", "label", "heading", "link", "danger", "success", "warning" }
UiPalette.MIN_TEXT = 4.5
UiPalette.MIN_EDGE = 3

local function buildPairs(): { Pair }
	local out: { Pair } = {}
	for _, name in UiPalette.SURFACES do
		local s: Surface = (UiPalette :: any)[name]
		for _, bg in UiPalette.BACKGROUNDS do
			for _, fg in UiPalette.TEXT_ROLES do
				table.insert(out, {
					fg = (s :: any)[fg],
					bg = (s :: any)[bg],
					min = UiPalette.MIN_TEXT,
					what = `{name}.{fg} on {name}.{bg}`,
				})
			end
		end
		for _, bg in { "surface", "raised", "sunken" } do
			table.insert(out, {
				fg = s.border,
				bg = (s :: any)[bg],
				min = UiPalette.MIN_EDGE,
				what = `{name}.border on {name}.{bg}`,
			})
		end
		table.insert(
			out,
			{ fg = s.accentText, bg = s.accent, min = UiPalette.MIN_TEXT, what = `{name}.accentText on {name}.accent` }
		)
		table.insert(
			out,
			{ fg = s.dangerText, bg = s.danger, min = UiPalette.MIN_TEXT, what = `{name}.dangerText on {name}.danger` }
		)
	end
	-- the strong edge (a selected card) on the board and on a card
	for _, bg in { "surface", "raised", "sunken" } do
		table.insert(out, {
			fg = UiPalette.brass.frame,
			bg = (paper :: any)[bg],
			min = UiPalette.MIN_EDGE,
			what = `brass.frame on paper.{bg}`,
		})
	end
	-- owner 2026-12-09: the wooden frame's title plaque, its ×, the text of its footer band, the green and red buttons
	local wood = UiPalette.wood
	local stone = UiPalette.stone
	table.insert(
		out,
		{ fg = wood.plaqueText, bg = wood.plaque, min = UiPalette.MIN_TEXT, what = "wood.plaqueText on wood.plaque" }
	)
	table.insert(
		out,
		{ fg = wood.closeText, bg = wood.close, min = UiPalette.MIN_TEXT, what = "wood.closeText on wood.close" }
	)
	table.insert(out, {
		fg = wood.closeText,
		bg = wood.closeHover,
		min = UiPalette.MIN_TEXT,
		what = "wood.closeText on wood.closeHover",
	})
	table.insert(
		out,
		{ fg = paper.text, bg = wood.base, min = UiPalette.MIN_TEXT, what = "paper.text on wood.base (footer band)" }
	)
	table.insert(
		out,
		{ fg = paper.text, bg = wood.light, min = UiPalette.MIN_TEXT, what = "paper.text on wood.light (footer band)" }
	)
	table.insert(
		out,
		{ fg = wood.dangerText, bg = wood.danger, min = UiPalette.MIN_TEXT, what = "wood.dangerText on wood.danger" }
	)
	table.insert(
		out,
		{ fg = wood.plaqueEdge, bg = wood.base, min = UiPalette.MIN_EDGE, what = "wood.plaqueEdge on wood.base" }
	)
	-- the stone tabs and buttons: white on every face, an unchosen tab's muted label on its face and hover
	for _, bg in { "face", "top", "hover", "selected" } do
		table.insert(out, {
			fg = stone.text,
			bg = (stone :: any)[bg],
			min = UiPalette.MIN_TEXT,
			what = `stone.text on stone.{bg}`,
		})
	end
	for _, bg in { "face", "top", "hover" } do
		table.insert(out, {
			fg = stone.textMuted,
			bg = (stone :: any)[bg],
			min = UiPalette.MIN_TEXT,
			what = `stone.textMuted on stone.{bg}`,
		})
	end
	table.insert(out, {
		fg = UiPalette.brass.bright,
		bg = iron.surface,
		min = UiPalette.MIN_TEXT,
		what = "brass.bright on iron.surface",
	})
	table.insert(out, {
		fg = UiPalette.brass.bright,
		bg = iron.raised,
		min = UiPalette.MIN_TEXT,
		what = "brass.bright on iron.raised",
	})
	for _, key in { "hp", "mana", "energy", "exp", "shield", "heal" } do
		table.insert(out, {
			fg = (UiPalette.resource :: any)[key],
			bg = UiPalette.resource.track,
			min = UiPalette.MIN_EDGE,
			what = `resource.{key} on resource.track`,
		})
	end
	-- S152b: the season pass bar (brass on the track) and the green edge of a cell to claim on its board (paper.success
	-- since the board turned dark on 2026-12-09; paper.accent before)
	table.insert(out, {
		fg = UiPalette.brass.bright,
		bg = UiPalette.resource.track,
		min = UiPalette.MIN_EDGE,
		what = "brass.bright on resource.track (season pass bar)",
	})
	for _, bg in { "selected", "raised", "surface" } do
		table.insert(out, {
			fg = paper.success,
			bg = (paper :: any)[bg],
			min = UiPalette.MIN_EDGE,
			what = `paper.success on paper.{bg} (season pass cell to claim)`,
		})
	end
	-- S154: the transmog collection is an iron showcase inside the smith's window: the brass frame of the worn look on
	-- a tile (raised, selected) and on the showcase around it (sunken)
	for _, bg in { "raised", "selected", "sunken" } do
		table.insert(out, {
			fg = UiPalette.brass.bright,
			bg = (iron :: any)[bg],
			min = UiPalette.MIN_EDGE,
			what = `brass.bright on iron.{bg} (transmog: the worn look's frame)`,
		})
	end
	-- bar numbers: iron text with a dark stroke on the track
	table.insert(out, {
		fg = iron.text,
		bg = UiPalette.resource.track,
		min = UiPalette.MIN_TEXT,
		what = "iron.text on resource.track",
	})
	-- S136: HUD tiles over the brightest world
	local hud = UiPalette.HUD_TILES[1]
	local badge = Contrast.mix(iron.sunken, UiPalette.WORLD_BRIGHT, UiPalette.BADGE_ALPHA)
	local function add(fg: string, bg: string, min: number, what: string)
		table.insert(out, { fg = fg, bg = bg, min = min, what = what })
	end
	for key, hex in UiPalette.glyph :: { [string]: string } do
		add(hex, iron.surface, UiPalette.MIN_EDGE, `glyph.{key} on iron.surface`)
		add(hex, iron.raised, UiPalette.MIN_EDGE, `glyph.{key} on iron.raised`)
		add(hex, hud, UiPalette.MIN_EDGE, `glyph.{key} on the HUD tile`)
	end
	for _, role in UiPalette.TEXT_ROLES do
		add((iron :: any)[role], hud, UiPalette.MIN_TEXT, `iron.{role} on the HUD tile`)
	end
	add(UiPalette.brass.bright, hud, UiPalette.MIN_TEXT, "brass.bright on the HUD tile")
	for key, hex in UiPalette.zoneText :: { [string]: string } do
		add(hex, hud, UiPalette.MIN_TEXT, `zoneText.{key} on the HUD tile`)
		add(hex, iron.surface, UiPalette.MIN_TEXT, `zoneText.{key} on iron.surface`)
	end
	for _, key in { "normal", "elite", "elite2", "boss" } do
		add((UiPalette.plate :: any)[key], hud, UiPalette.MIN_TEXT, `plate.{key} on the HUD tile`)
	end
	-- powroty/tytuly 2026-12-15: title rarities on the nameplate and on the catalog's rows (selected = the worn one)
	for key, hex in UiPalette.titleRarity :: { [string]: string } do
		add(hex, hud, UiPalette.MIN_TEXT, `titleRarity.{key} on the HUD tile`)
		for _, bg in { "surface", "raised", "sunken", "selected", "hover" } do
			add(hex, (paper :: any)[bg], UiPalette.MIN_TEXT, `titleRarity.{key} on paper.{bg}`)
		end
	end
	for key, hex in UiPalette.mark :: { [string]: string } do
		add(hex, hud, UiPalette.MIN_TEXT, `mark.{key} on the HUD tile`)
	end
	add(UiPalette.markInk, UiPalette.mark.primary, UiPalette.MIN_TEXT, "markInk on mark.primary")
	for i, hex in UiPalette.group do
		add(hex, badge, UiPalette.MIN_TEXT, `group[{i}] on the plate badge`)
	end
	for key, hex in UiPalette.medal :: { [string]: string } do
		add(hex, iron.surface, UiPalette.MIN_TEXT, `medal.{key} on iron.surface`)
		add(hex, iron.raised, UiPalette.MIN_TEXT, `medal.{key} on iron.raised`)
	end
	for _, key in { "trade", "party", "guild", "whisper" } do
		add((UiPalette.chat :: any)[key], UiPalette.chat.window, UiPalette.MIN_TEXT, `chat.{key} on chat.window`)
	end
	add(iron.text, UiPalette.chat.window, UiPalette.MIN_TEXT, "chat general (iron.text) on chat.window")
	add(
		UiPalette.announce.mythicText,
		UiPalette.announce.mythicBase,
		UiPalette.MIN_TEXT,
		"announce.mythicText on mythicBase"
	)
	add(iron.text, UiPalette.announce.legendaryBase, UiPalette.MIN_TEXT, "iron.text on announce.legendaryBase")
	add(
		UiPalette.announce.eventText,
		UiPalette.announce.eventBase,
		UiPalette.MIN_TEXT,
		"announce.eventText on eventBase"
	)
	add(UiPalette.brass.bright, UiPalette.chat.window, UiPalette.MIN_TEXT, "chat system (brass.bright) on chat.window")
	-- owner 2026-12-08: the item tooltip's text roles on its panel and on its header box, the frame as an edge
	local tip = UiPalette.itemTip
	for _, role in { "text", "value", "muted", "good", "bad", "caption" } do
		add((tip :: any)[role], tip.surface, UiPalette.MIN_TEXT, `itemTip.{role} on itemTip.surface`)
		add((tip :: any)[role], tip.header, UiPalette.MIN_TEXT, `itemTip.{role} on itemTip.header`)
	end
	add(tip.frame, tip.surface, UiPalette.MIN_EDGE, "itemTip.frame on itemTip.surface")
	for key, hex in tip.delta :: { [string]: string } do
		add(hex, tip.surface, UiPalette.MIN_TEXT, `itemTip.delta.{key} on itemTip.surface`)
		add(hex, tip.header, UiPalette.MIN_TEXT, `itemTip.delta.{key} on itemTip.header`)
	end
	-- R02 F0a: the amber primary button (text on every tone of its face), the "on" toggle / chosen segment
	local accent = UiPalette.accent
	for _, bg in { "base", "top", "hot" } do
		add(accent.text, (accent :: any)[bg], UiPalette.MIN_TEXT, `accent.text on accent.{bg}`)
	end
	add(accent.base, paper.surface, UiPalette.MIN_EDGE, "accent.base on paper.surface (a filled control)")
	add(accent.base, paper.sunken, UiPalette.MIN_EDGE, "accent.base on paper.sunken (slider fill, toggle on)")
	add(accent.top, paper.raised, UiPalette.MIN_EDGE, "accent.top on paper.raised (chosen segment underline)")
	add(wood.plaqueText, wood.danger, UiPalette.MIN_TEXT, "wood.plaqueText on wood.danger")
	-- R02 F0a: "+N" plaques and slot marks
	local up = UiPalette.upgrade
	add(up.low, iron.sunken, UiPalette.MIN_TEXT, "upgrade.low on iron.sunken")
	add(up.mid, iron.sunken, UiPalette.MIN_TEXT, "upgrade.mid on iron.sunken")
	add(up.flameText, up.flameDeep, UiPalette.MIN_TEXT, "upgrade.flameText on upgrade.flameDeep")
	local b = UiPalette.badge
	add(b.betterText, b.better, UiPalette.MIN_EDGE, "badge.betterText on badge.better (the ▲ glyph)")
	add(b.waitingText, b.waiting, UiPalette.MIN_TEXT, "badge.waitingText on badge.waiting")
	add(b.urgentText, b.urgent, UiPalette.MIN_TEXT, "badge.urgentText on badge.urgent")
	add(b.reqText, b.req, UiPalette.MIN_TEXT, "badge.reqText on badge.req")
	add(b.new, iron.surface, UiPalette.MIN_EDGE, "badge.new on iron.surface")
	add(b.new, paper.raised, UiPalette.MIN_EDGE, "badge.new on paper.raised")
	-- the slot's state ring outside the slot, on the board and on the HUD
	for _, key in { "hover", "selected", "ok", "bad" } do
		add((UiPalette.slot :: any)[key], paper.surface, UiPalette.MIN_EDGE, `slot.{key} on paper.surface`)
		add((UiPalette.slot :: any)[key], iron.surface, UiPalette.MIN_EDGE, `slot.{key} on iron.surface`)
	end
	add(UiPalette.glow.ready, iron.surface, UiPalette.MIN_EDGE, "glow.ready on iron.surface")
	-- Owner 2026-12-15 (minimap audit P3, P4): the map's symbol and dot colours on the dark plate, north on the rim
	local map = UiPalette.map
	for _, key in
		{
			"quest",
			"vein",
			"node",
			"flag",
			"guide",
			"famAnimal",
			"threatEasy",
			"threatEven",
			"threatHard",
			"threatDeadly",
			"eliteRim",
		}
	do
		add((map :: any)[key], map.plate, UiPalette.MIN_EDGE, `map.{key} on map.plate`)
	end
	add(map.compassNorth, UiPalette.stone.face, UiPalette.MIN_TEXT, "map.compassNorth on stone.face")
	add(UiPalette.stone.text, UiPalette.stone.face, UiPalette.MIN_TEXT, "stone.text (compass) on stone.face")
	return out
end

UiPalette.PAIRS = buildPairs()

return UiPalette
