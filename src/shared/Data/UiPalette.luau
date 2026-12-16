--!strict
-- S135 "Parchment and iron" (owner's mock-up A, 2026-10-15; DESIGN §23): the only place with interface colour values.
-- Pure hex data (Lune, wiki, tests); UI/Theme builds the Color3 roles from it (Theme.Paper, Theme.Iron, Theme.Brass,
-- Theme.Wood, Theme.Stone, Theme.Resource, Theme.Zone). Every text-on-background pair the interface uses is in PAIRS
-- with its WCAG minimum (text 4.5:1, informative edges 3:1) and tests/uipalette.spec checks each one. Decorative lines
-- (`rule`, `brass.line`, the wood's grain and seams) carry no information and are not in PAIRS.
--
-- Owner 2026-12-09 (his plan "zrobić w stylu drewnianej tablicy": a wooden frame, tabs on top and on the left in the
-- colour of stone, a brown background inside and white text, like his reference quest journal): the window surface
-- keeps its role name `paper` but is the dark-brown board now (it was light parchment with dark ink); `wood` is the
-- frame, the title bar and the footer band around it, `stone` the tabs, the section bars and the plain buttons.
-- The rarities keep their parchment colours (Rarities.textHex / paperHex) for the wiki's light pages; the game draws
-- rarity names in their night colours on every surface (UI/ItemText).
--
-- Two surfaces with the same roles:
--   paper  the inside of windows (the dark-brown board, white text)
--   iron   title bars of popovers, tooltips, HUD, overlays, nameplates (dark iron, parchment-coloured text)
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

local paper: Surface = {
	surface = "#2E2219", -- owner 2026-12-09: the board inside the wooden frame (S135 parchment #EFE3C6)
	raised = "#3B2D21",
	sunken = "#241A13",
	hover = "#4A3829",
	selected = "#523F2E",
	text = "#F6F0E7",
	textMuted = "#CDBEA9",
	label = "#DCC7A2",
	heading = "#F8E6BC",
	border = "#937A5B",
	rule = "#5E4935",
	accent = "#3E7B2C", -- the reference's green button
	accentText = "#FFFFFF",
	danger = "#FF9C8E",
	dangerText = "#2A1810",
	success = "#96D981",
	warning = "#F2BA52",
	link = "#93C4F7",
}

local iron: Surface = {
	surface = "#2A2016",
	raised = "#3B2E1C",
	sunken = "#211910",
	hover = "#46371F",
	selected = "#4E3D24",
	text = "#F3E6C4",
	textMuted = "#CDB98F",
	label = "#D8C08A",
	heading = "#E8C25A",
	border = "#A08654",
	rule = "#6B5434",
	accent = "#4E6A26",
	accentText = "#F3E6C4",
	danger = "#FF8A7E",
	dangerText = "#2A2016",
	success = "#8FD07A",
	warning = "#E8B04A",
	link = "#8DB8F0",
}

local UiPalette = {}

UiPalette.paper = paper
UiPalette.iron = iron

-- Window frame and accents: `frame` the strong edge (a selected card, a highlighted offer, the minimap's frame; S135 the
-- iron frame #4A3A24, a bright bronze on the dark board since 2026-12-09), `line` the inner brass line (decorative),
-- `bright` gold text accents on iron (guild tag, own name on the nameplate).
UiPalette.brass = {
	frame = "#B08A4E",
	line = "#B89B5E",
	bright = "#E8C25A",
}

-- Owner 2026-12-09: the wooden frame of windows and dialogs (UI/Wood): `base` / `light` / `dark` the planks' grain,
-- `seam` the joints between planks, `edge` the frame's outer line, `bevel` its lit inner edge, `inset` the dark line
-- round the board, `plaque` / `plaqueEdge` / `plaqueText` the title plaque, `close*` the red ×, `stud` / `studEdge`
-- the corner rivets, `primaryEdge` the light frame of a green button, `danger` / `dangerText` a red button.
UiPalette.wood = {
	base = "#6E4828",
	light = "#85593A",
	dark = "#553620",
	seam = "#2F1D0F",
	edge = "#1C1209",
	bevel = "#A57B55",
	inset = "#140D08",
	plaque = "#25221F",
	plaqueEdge = "#BEB6A9",
	plaqueText = "#FFFFFF",
	close = "#A8261D",
	closeHover = "#C9342A",
	closeEdge = "#EBD8C6",
	closeText = "#FFFFFF",
	stud = "#C9B48A",
	studEdge = "#3A2614",
	primaryEdge = "#B5DC9A",
	danger = "#9E2B22",
	dangerText = "#FFFFFF",
}

-- Owner 2026-12-09: stone for the tabs (on top and on the left), the section bars and the plain buttons: `face` a
-- tab / button, `top` the lighter top of its gradient, `hover`, `selected` the chosen tab (white text), `edge` its dark
-- outline, `bevel` the light line on its top edge (decorative), `text` / `textMuted` (an unchosen tab's label).
UiPalette.stone = {
	face = "#4A4642",
	top = "#5A5550",
	hover = "#57524D",
	selected = "#6E6963",
	edge = "#24211F",
	bevel = "#9D978E",
	text = "#FFFFFF",
	textMuted = "#D6D0C7",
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

-- Resource bars: the fills on the dark `track` (>= 3:1 each).
UiPalette.resource = {
	hp = "#D0402F",
	mana = "#4A7BE0",
	energy = "#D9B23A",
	exp = "#9563DE",
	track = "#1A140C",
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
	for _, key in { "hp", "mana", "energy", "exp" } do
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
