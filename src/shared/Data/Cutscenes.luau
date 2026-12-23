--!strict
-- Story cutscenes (S102, FABULA §2.1): "chapter" = chapter card, "scene" = a short shot with 2–4 lines. Once per
-- character (quests.scenes), skippable, replayable; queued by QuestService, played by CutsceneController when idle.
-- Texts: cutscene.<id>.title / .l1..lN. People who are not NPCs (Ilvar) appear only as figures.
-- Rules (triggers, queue order, camera path, line times, validation): Logic/Cutscenes; timing: Config.Cutscene.
-- S103: the ten scenes of chapter II "The Forgotten House" (Duskwood); figures may be ghosts (`ghost`: a projection
-- or a spirit, half-transparent in a cold light) and wear a crown (FIGURES.queen); Brother Anzelm stands by the
-- captain as a figure (the city NPC stays in the temple). Shots on a cave map (the Tomb of Morvane) take the ground
-- from Logic/CaveTerrain, not a ray from the sky.
-- S104: the nine scenes of chapter III "Cold Fire" (the Ashen Wastes and Deepforge); speakers without an NPC: the freed
-- smith and the freed villager of the burnt town (WHO); Brother Anzelm stands by the smith Dorgan at the chapter's end.
-- S105: the fourteen scenes of chapter IV "The Long Winter" and the finale "The First Spring"; figures in ice (`ice`:
-- the frozen trappers and knights), Ilvar turning to ice for good (`fade = "freeze"`), the scouts of the four lands and
-- the ghost of Halgrim as figures, and client-only props of the story (`props`: Util/StoryProps on the client: the
-- Thorn of Vael, a lantern).

local Areas = require("./Areas")
local CavePlan = require("../Logic/CavePlan")
local Npcs = require("./Npcs")
local Town = require("./Town")

export type Shot = {
	-- "city": Town.city.selectCamera; "point": map, x, z; "npc": an NPC (yaw = its facing); "anchor": a quest
	-- anchor (Areas.anchorById); "self": the player's character.
	kind: "city" | "point" | "npc" | "anchor" | "self",
	map: string?,
	x: number?,
	z: number?,
	npc: string?,
	anchor: string?,
	lift: number?, -- focus height over the ground (studs, default Config.Cutscene.lift)
	yaw: number?, -- direction from the focus to the eye, degrees; front of yaw 0 = (-sin 0, -cos 0) like the city plan
	dist: number?, -- eye distance from the focus (default Config.Cutscene.dist)
	height: number?, -- eye height over the focus (default Config.Cutscene.height)
	orbit: number?, -- degrees the eye turns around the focus over the whole shot (default 10)
	push: number?, -- studs the eye moves towards the focus over the whole shot (default 4)
}
export type Line = { who: string?, key: string } -- who: NPC id, "boss:<bossId>", a WHO key, or nil = narration
export type Figure = {
	look: string,
	x: number,
	z: number,
	facing: number,
	-- "frost": vanishes in frost over the last line; S105 "freeze": turns to ice over the last line and stays so
	fade: ("frost" | "freeze" | "none")?,
	ghost: boolean?, -- S103: half-transparent with a cold light in the trim's colour (Ilvar's projection, a spirit)
	ice: boolean?, -- S105: frozen through (ice, 0.3 transparent): the trappers in the Grotto, the knights of the Guard
}
-- S105: a client-only prop of the shot (Util/StoryProps): map-relative x / z, `y` over the ground, `yaw` in degrees.
export type Prop = { kind: "thorn" | "lantern", x: number, z: number, y: number?, yaw: number?, lit: boolean? }
export type Scene = {
	id: string,
	kind: "chapter" | "scene",
	quest: string, -- Data/Quests/Main id
	on: "accept" | "objective" | "complete" | "turnIn",
	index: number?, -- "objective": which objective (1-based)
	shot: Shot,
	title: string?, -- locale key of the big title ("chapter" kind, or an end card)
	subtitle: string?, -- locale key under the title (story.chapter.<n> for chapter cards)
	lines: { Line },
	figures: { Figure }?, -- client-only figures placed for the shot (map of the shot, map-relative x / z)
	light: { color: string, range: number }?, -- a warm light at the focus (candle, fire)
	clock: number?, -- show the shot's map at this time of day (0..24); nil = as it is now
	props: { Prop }?, -- S105: story props built for the shot (the Thorn in the dragon's lair, a lantern)
}

-- start-R02 (audit "pierwsza godzina", P1 / P7 / godzina P3): the intro moments outside the quest queue (INTRO below,
-- played by IntroController, saved by IntroService in quests.scenes under INTRO.flags). A flight is a few legs, each a
-- Catmull-Rom path of keys on one map: the eye at (x, z) `h` studs over the terrain there, looking at (lx, lz) `lh`
-- over the terrain there; `t` is the key's moment in the leg (0..1). Legs on different maps are joined by a white
-- frost cut; the last leg may end behind the player's back (`toPlayer`). Events fire `at` seconds into their leg.
export type FlightKey = { t: number, x: number, z: number, h: number, lx: number, lz: number, lh: number }
export type FlightEventKind = "title" | "gust" | "dragon" | "bell" | "snow"
export type FlightEvent = { at: number, kind: FlightEventKind }
export type FlightLeg = {
	map: string,
	seconds: number,
	clock: number?, -- show the leg's map at this time of day (nil: as it is now)
	keys: { FlightKey },
	events: { FlightEvent }?,
	toPlayer: boolean?, -- the leg's path ends behind the player (the player's map only; else a cut to the player)
}
export type Flight = { legs: { FlightLeg }, title: string, epithet: string, music: string }

-- Who speaks: locale keys of speakers that are not NPCs or bosses.
local WHO: { [string]: string } = {
	ilvar = "cutscene.who.ilvar",
	queen = "cutscene.who.queen", -- S103: the spirit of Queen Morvane after the fight (not the boss any more)
	-- S104: the captives freed in Deepforge (forgeChains)
	freedSmith = "cutscene.who.freedSmith",
	freedVillager = "cutscene.who.freedVillager",
	-- S105: Arne's journal read in the Ice Grotto
	journal = "cutscene.who.journal",
}

-- Looks of the figures (colours of the robe, the hood and the trim).
local FIGURES: { [string]: { robe: string, hood: string, trim: string, crown: string? } } = {
	ilvar = { robe = "#7E8288", hood = "#5E6268", trim = "#C8DDF0" },
	-- S103: Brother Anzelm by the captain (the city NPC's colours) and the young queen with a crown of thorns
	anzelm = { robe = "#5A4A3A", hood = "#2E2620", trim = "#C9A45C" },
	queen = { robe = "#9FE0C9", hood = "#6E9C8E", trim = "#E8FFF6", crown = "#3A4A44" },
	-- S105: the ghost of Brother Halgrim (the NPC's colours), the scouts of the four lands (theirs), a knight of the Ice
	-- Guard and a trapper (both shown frozen, `ice`)
	halgrim = { robe = "#BFD3E0", hood = "#2F3A4A", trim = "#C8DDF0" },
	scout = { robe = "#4F6B2E", hood = "#3A4F22", trim = "#C9A45C" },
	knight = { robe = "#9FB6C9", hood = "#4A4E56", trim = "#2F3A4A" },
	trapper = { robe = "#6B5A44", hood = "#7A6450", trim = "#C9C2B0" },
	-- Q-fabula: Mira, the Meadows scout, with the red of the rose of thorns
	mira = { robe = "#4F6B2E", hood = "#3A4F22", trim = "#B8322A" },
}

local function line(who: string?, key: string): Line
	return { who = who, key = key }
end

local function figure(
	look: string,
	x: number,
	z: number,
	facing: number,
	fade: ("frost" | "freeze" | "none")?,
	ghost: boolean?,
	ice: boolean?
): Figure
	return { look = look, x = x, z = z, facing = facing, fade = fade, ghost = ghost, ice = ice }
end

-- S105: a point in a Frost Peaks site's local frame (the formula of Areas/frostpeak atSite, Logic/WorldGen/Kit.toWorld).
local function atSite(site: string, lx: number, lz: number): (number, number)
	local s = assert((Areas.byMap.frostpeak.sites :: any)[site], site)
	local r = math.rad(s.rot)
	local c, sn = math.cos(r), math.sin(r)
	return s.x + c * lx + sn * lz, s.z - sn * lx + c * lz
end

-- S105: a figure standing in a site's frame, facing `facing` degrees off the site's front.
local function siteFigure(
	look: string,
	site: string,
	lx: number,
	lz: number,
	turn: number,
	fade: ("frost" | "freeze" | "none")?
): Figure
	local x, z = atSite(site, lx, lz)
	local s = (Areas.byMap.frostpeak.sites :: any)[site]
	return figure(look, x, z, s.rot + turn, fade)
end

local function prop(kind: "thorn" | "lantern", x: number, z: number, y: number?, yaw: number?, lit: boolean?): Prop
	return { kind = kind, x = x, z = z, y = y, yaw = yaw, lit = lit }
end

-- S103: Brother Anzelm as a figure 3.5 studs to an NPC's left (both facing the camera of an "npc" shot); S104: by any
-- city NPC (the smith Dorgan at the end of chapter III).
local function anzelmBeside(npcId: string): Figure
	local npc = assert(Npcs.get(npcId), npcId)
	local r = math.rad(npc.facing)
	-- the NPC's left: its front (-sin, -cos) turned 90 degrees
	local lx, lz = -math.cos(r), math.sin(r)
	return figure("anzelm", npc.position.x + lx * 3.5, npc.position.z + lz * 3.5, npc.facing, "none")
end

local function besideCaptain(): Figure
	return anzelmBeside("captain")
end

-- The seven scenes of chapter I "The Frost Sign", (S103) the ten of chapter II "The Forgotten House", (S104) the
-- nine of chapter III "Cold Fire" and (S105) the fourteen of chapter IV and the finale (order = playing order when
-- several are queued).
local list: { Scene } = {
	{
		-- the chapter card over the city when the first quest is taken. start-R02: the arrival flight (INTRO.arrival)
		-- shows the city and its name first, so the card names the chapter and keeps one line of narration (the
		-- captain's own window says the rest)
		id = "ch1_open",
		kind = "chapter",
		quest = "arrival",
		on = "accept",
		shot = { kind = "city", push = 30, orbit = 6 },
		title = "cutscene.ch1_open.title",
		subtitle = "cutscene.ch1_open.subtitle",
		lines = { line(nil, "cutscene.ch1_open.l1") },
	},
	{
		-- Mira on the road behind the Meadows gate (the eye on the gate's side, looking east)
		id = "portal_gate",
		kind = "scene",
		quest = "portal",
		on = "objective",
		index = 1,
		shot = { kind = "point", map = "meadows", x = -700, z = -30, yaw = 270, dist = 26, height = 7 },
		lines = { line("scout_meadows", "cutscene.portal_gate.l1"), line("scout_meadows", "cutscene.portal_gate.l2") },
	},
	{
		-- Q-pierwsza-godzina: the frosted wolf carcass on the rabbit fields (firstHunt), Mira's "frost in July?"
		id = "frost_carcass",
		kind = "scene",
		quest = "firstHunt",
		on = "objective",
		index = 3,
		shot = { kind = "anchor", anchor = "frost_carcass", dist = 14, height = 5, orbit = 20 },
		lines = {
			line(nil, "cutscene.frost_carcass.l1"),
			line(nil, "cutscene.frost_carcass.l2"),
			line("scout_meadows", "cutscene.frost_carcass.l3"),
		},
	},
	{
		-- the frosted crest on the tower ruins (the anchor's frost effect is already shown)
		id = "frost_ruins",
		kind = "scene",
		quest = "frostRuins",
		on = "objective",
		index = 2,
		shot = { kind = "anchor", anchor = "tower_crest", dist = 16, height = 6, orbit = 20 },
		lines = { line(nil, "cutscene.frost_ruins.l1"), line(nil, "cutscene.frost_ruins.l2") },
	},
	{
		-- Aldric reads the bandits' orders
		id = "bandit_orders",
		kind = "scene",
		quest = "banditOrders",
		on = "turnIn",
		shot = { kind = "npc", npc = "captain", dist = 9, height = 3, lift = 4.5 },
		lines = {
			line("captain", "cutscene.bandit_orders.l1"),
			line("captain", "cutscene.bandit_orders.l2"),
			line("captain", "cutscene.bandit_orders.l3"),
		},
	},
	{
		-- Brother Anzelm by candlelight names Ilvar
		id = "frost_sign",
		kind = "scene",
		quest = "frostSign",
		on = "objective",
		index = 3,
		shot = { kind = "npc", npc = "brother_anzelm", dist = 8, height = 2.5, lift = 4.5 },
		lines = {
			line("brother_anzelm", "cutscene.frost_sign.l1"),
			line("brother_anzelm", "cutscene.frost_sign.l2"),
			line("brother_anzelm", "cutscene.frost_sign.l3"),
		},
		light = { color = "#FFB35A", range = 14 },
	},
	{
		-- Grimrok's last words over the player
		id = "grimrok_end",
		kind = "scene",
		quest = "grimrok",
		on = "objective",
		index = 1,
		shot = { kind = "self", dist = 18, height = 9, orbit = 40 },
		lines = {
			line("boss:grimrok", "cutscene.grimrok_end.l1"),
			line("boss:grimrok", "cutscene.grimrok_end.l2"),
			line(nil, "cutscene.grimrok_end.l3"),
		},
	},
	{
		-- a man in a grey cloak at the edge of Duskwood, gone in the frost (the end card of chapter I)
		id = "ch1_close",
		kind = "scene",
		quest = "warCouncil",
		on = "turnIn",
		shot = { kind = "point", map = "meadows", x = 704, z = -694, yaw = 220, dist = 30, height = 10, push = 8 },
		lines = { line(nil, "cutscene.ch1_close.l1"), line(nil, "cutscene.ch1_close.l2") },
		figures = { figure("ilvar", 712, -702, 225, "frost") },
		title = "story.chapter.1.end",
	},
	-- S103: chapter II "The Forgotten House" (Duskwood) -----------------------------------------------------------
	{
		-- the chapter card over the dusk gate with its blue lanterns, the eye on the road from the west
		id = "ch2_title",
		kind = "chapter",
		quest = "toDuskwood",
		on = "objective",
		index = 1,
		shot = {
			kind = "point",
			map = "duskwood",
			x = -646,
			z = 9,
			yaw = 90,
			dist = 32,
			height = 9,
			push = 10,
			orbit = 6,
		},
		title = "cutscene.ch2_title.title",
		subtitle = "story.chapter.2",
		lines = { line(nil, "cutscene.ch2_title.l1"), line(nil, "cutscene.ch2_title.l2") },
	},
	{
		-- the frost rune cracks on the menhir at night
		id = "moonstone",
		kind = "scene",
		quest = "moonstone",
		on = "objective",
		index = 2,
		shot = { kind = "anchor", anchor = "moonstone_rune", dist = 14, height = 4, lift = 5, orbit = 15 },
		clock = 0,
		lines = {
			line(nil, "cutscene.moonstone.l1"),
			line(nil, "cutscene.moonstone.l2"),
			line("forester_radomir", "cutscene.moonstone.l3"),
		},
	},
	{
		-- inside the chapel, the eye by the door, the stained glass behind the altar; the ghost's voice
		id = "houseOfVael",
		kind = "scene",
		quest = "houseOfVael",
		on = "objective",
		index = 2,
		shot = {
			kind = "point",
			map = "duskwood",
			x = 4,
			z = -593,
			yaw = 180,
			dist = 11,
			height = 0,
			lift = 6.5,
			orbit = 0,
			push = 3,
		},
		light = { color = "#B08A2A", range = 16 },
		lines = {
			line(nil, "cutscene.houseOfVael.l1"),
			line("ghost_oswin", "cutscene.houseOfVael.l2"),
			line("ghost_oswin", "cutscene.houseOfVael.l3"),
		},
	},
	{
		-- Q-fabula: Mira holds her mother's pendant to the stained glass (she walks with the player as a companion)
		id = "miraSign",
		kind = "scene",
		quest = "miraSign",
		on = "objective",
		index = 2,
		shot = { kind = "anchor", anchor = "chapel_window", dist = 9, height = 2.5, lift = 4, orbit = 10 },
		light = { color = "#E8C25A", range = 12 },
		lines = {
			line("scout_meadows", "cutscene.miraSign.l1"),
			line("scout_meadows", "cutscene.miraSign.l2"),
			line(nil, "cutscene.miraSign.l3"),
		},
	},
	{
		-- the cold blue in the Elder Tree's crack goes out, the gold comes back
		id = "elderHeart",
		kind = "scene",
		quest = "elderHeart",
		on = "objective",
		index = 1,
		shot = { kind = "anchor", anchor = "elder_tree", dist = 16, height = 5, lift = 6, orbit = 12 },
		lines = {
			line(nil, "cutscene.elderHeart.l1"),
			line(nil, "cutscene.elderHeart.l2"),
			line(nil, "cutscene.elderHeart.l3"),
		},
	},
	{
		-- Aldric and Brother Anzelm over the cult's seals; Anzelm names Ilvar the Voice
		id = "cult",
		kind = "scene",
		quest = "cult",
		on = "turnIn",
		shot = { kind = "npc", npc = "captain", dist = 11, height = 3, lift = 4.5, orbit = 8 },
		figures = { besideCaptain() },
		lines = {
			line("captain", "cutscene.cult.l1"),
			line("brother_anzelm", "cutscene.cult.l2"),
			line("brother_anzelm", "cutscene.cult.l3"),
		},
	},
	{
		-- Jorund whispers in the mist by the shrine's lantern
		id = "turncoat",
		kind = "scene",
		quest = "turncoat",
		on = "objective",
		index = 2,
		shot = { kind = "npc", npc = "defector_jorund", dist = 8, height = 2.5, lift = 4.5 },
		light = { color = "#7FB8FF", range = 12 },
		lines = {
			line("defector_jorund", "cutscene.turncoat.l1"),
			line("defector_jorund", "cutscene.turncoat.l2"),
			line("defector_jorund", "cutscene.turncoat.l3"),
		},
	},
	{
		-- the empty shroud in the Heart of the Barrow (a generated cave: the shot is over the player)
		id = "barrow",
		kind = "scene",
		quest = "barrow",
		on = "objective",
		index = 3,
		shot = { kind = "self", dist = 14, height = 12, orbit = 30 },
		lines = {
			line(nil, "cutscene.barrow.l1"),
			line(nil, "cutscene.barrow.l2"),
			line(nil, "cutscene.barrow.l3"),
		},
	},
	{
		-- Ilvar's projection in the frost before the Crypt Gate, the eye from the courtyard's west side
		id = "cryptGate",
		kind = "scene",
		quest = "cryptGate",
		on = "objective",
		index = 2,
		shot = {
			kind = "point",
			map = "duskwood",
			x = 742,
			z = -4,
			yaw = 90,
			dist = 26,
			height = 6,
			lift = 5,
			push = 6,
		},
		figures = { figure("ilvar", 738, -4, 90, "frost", true) },
		lines = {
			line(nil, "cutscene.cryptGate.l1"),
			line("ilvar", "cutscene.cryptGate.l2"),
			line("ilvar", "cutscene.cryptGate.l3"),
			line(nil, "cutscene.cryptGate.l4"),
		},
	},
	{
		-- the spirit of the young queen before her empty sarcophagus in the apse of the Tomb (Logic/CaveDress/Tomb:
		-- the sarcophagus on the dais at 0 / -128), the eye from the middle of the arena
		id = "morvane",
		kind = "scene",
		quest = "morvane",
		on = "objective",
		index = 1,
		shot = {
			kind = "point",
			map = "dungeon_duskwood",
			x = 0,
			z = -120,
			yaw = 180,
			dist = 60,
			height = 8,
			lift = 4,
			orbit = 0,
			push = 12,
		},
		figures = { figure("queen", 0, -116, 180, "frost", true) },
		light = { color = "#9FE0C9", range = 18 },
		lines = {
			line("queen", "cutscene.morvane.l1"),
			line("queen", "cutscene.morvane.l2"),
			line("queen", "cutscene.morvane.l3"),
			line("queen", "cutscene.morvane.l4"),
		},
	},
	{
		-- the end of chapter II: Anzelm lays the branch by the ring and it starts to glow
		id = "queensLegacy",
		kind = "scene",
		quest = "queensLegacy",
		on = "turnIn",
		shot = { kind = "npc", npc = "captain", dist = 11, height = 3, lift = 4.5, orbit = 8 },
		figures = { besideCaptain() },
		light = { color = "#E8C25A", range = 12 },
		lines = {
			line(nil, "cutscene.queensLegacy.l1"),
			line("brother_anzelm", "cutscene.queensLegacy.l2"),
			line("brother_anzelm", "cutscene.queensLegacy.l3"),
			line("captain", "cutscene.queensLegacy.l4"),
		},
		title = "story.chapter.2.end",
	},
	-- S104: chapter III "Cold Fire" (the Ashen Wastes and Deepforge) -----------------------------------------------
	{
		-- the chapter card over the Ribcage Gate, the eye from the south-west over the portals' road, the glow of the
		-- Glowing Pit behind the ribs
		id = "ch3_title",
		kind = "chapter",
		quest = "ashen",
		on = "objective",
		index = 1,
		shot = {
			kind = "point",
			map = "ashen",
			x = -612,
			z = 0,
			yaw = 145,
			dist = 44,
			height = 12,
			lift = 8,
			push = 10,
			orbit = 6,
		},
		title = "cutscene.ch3_title.title",
		subtitle = "story.chapter.3",
		lines = { line(nil, "cutscene.ch3_title.l1"), line(nil, "cutscene.ch3_title.l2") },
	},
	{
		-- the cages from the warcamp's yard side, the war drum behind them
		id = "ch3_cages",
		kind = "scene",
		quest = "warcampCages",
		on = "objective",
		index = 1,
		shot = { kind = "point", map = "ashen", x = -350, z = -520, yaw = 140, dist = 30, height = 9, lift = 3 },
		lines = {
			line("shaman_ghasha", "cutscene.ch3_cages.l1"),
			line("shaman_ghasha", "cutscene.ch3_cages.l2"),
			line(nil, "cutscene.ch3_cages.l3"),
		},
	},
	{
		-- Q-fabula: Mira reads her mother's name on the dry fountain of the burnt town
		id = "miraFountain",
		kind = "scene",
		quest = "miraFountain",
		on = "objective",
		index = 1,
		shot = { kind = "anchor", anchor = "ash_dry_fountain", dist = 10, height = 3, lift = 3, orbit = 12 },
		light = { color = "#FFB46E", range = 10 },
		lines = {
			line("scout_meadows", "cutscene.miraFountain.l1"),
			line("scout_meadows", "cutscene.miraFountain.l2"),
			line("scout_meadows", "cutscene.miraFountain.l3"),
		},
	},
	{
		-- the bell tower seen from the square, the smoke over it thinning
		id = "ch3_bell",
		kind = "scene",
		quest = "burntTemple",
		on = "objective",
		index = 3,
		shot = {
			kind = "point",
			map = "ashen",
			x = 214,
			z = 604,
			yaw = 90,
			dist = 48,
			height = 10,
			lift = 14,
			orbit = 4,
			push = 8,
		},
		lines = {
			line("hermit_kaspar", "cutscene.ch3_bell.l1"),
			line("hermit_kaspar", "cutscene.ch3_bell.l2"),
			line(nil, "cutscene.ch3_bell.l3"),
		},
	},
	{
		-- the nest mesa seen from the Wyvern Crags at dusk (no figure: the camera and the lines)
		id = "ch3_wyvern",
		kind = "scene",
		quest = "wyvernLair",
		on = "turnIn",
		shot = {
			kind = "point",
			map = "ashen",
			x = 724,
			z = -500,
			yaw = 133,
			dist = 70,
			height = 24,
			lift = 16,
			orbit = 8,
		},
		clock = 20,
		lines = { line("scout_ashen", "cutscene.ch3_wyvern.l1"), line("scout_ashen", "cutscene.ch3_wyvern.l2") },
	},
	{
		-- Q-fabula: Kesra's camp after the raid of the Grey Hand: Ilvar's projection in the frost where Mira stood
		id = "miraTaken",
		kind = "scene",
		quest = "miraTaken",
		on = "complete",
		shot = {
			kind = "point",
			map = "ashen",
			x = -662,
			z = -36,
			yaw = 90,
			dist = 16,
			height = 4,
			lift = 4,
			orbit = 8,
		},
		figures = { figure("ilvar", -662, -36, 90, "frost", true) },
		lines = {
			line("ilvar", "cutscene.miraTaken.l1"),
			line("ilvar", "cutscene.miraTaken.l2"),
			line(nil, "cutscene.miraTaken.l3"),
		},
	},
	{
		-- a short card at the Gate of the Deep: the eye in the first hall looking west at the gate and the stone kings
		id = "ch3_forge",
		kind = "chapter",
		quest = "deepforge",
		on = "objective",
		index = 1,
		shot = {
			kind = "point",
			map = "ashen_cave",
			x = -250,
			z = 0,
			yaw = 270,
			dist = 30,
			height = 7,
			lift = 6,
			orbit = 4,
			push = 6,
		},
		title = "cutscene.ch3_forge.title",
		subtitle = "cutscene.ch3_forge.subtitle",
		lines = { line(nil, "cutscene.ch3_forge.l1") },
	},
	{
		-- Brokk by the Ribcage Gate, the runes on the spearhead lighting up blue, the ribs behind him
		id = "ch3_runes",
		kind = "scene",
		quest = "runesOfBinding",
		on = "turnIn",
		shot = { kind = "npc", npc = "runesmith_brokk", dist = 9, height = 3, lift = 4.5, orbit = 10 },
		light = { color = "#6FB8FF", range = 14 },
		lines = {
			line("runesmith_brokk", "cutscene.ch3_runes.l1"),
			line("runesmith_brokk", "cutscene.ch3_runes.l2"),
			line(nil, "cutscene.ch3_runes.l3"),
		},
	},
	{
		-- the freed captives walking from the Heart of the Forge towards the Great Forge and the way out
		id = "ch3_freed",
		kind = "scene",
		quest = "forgeChains",
		on = "objective",
		index = 1,
		shot = {
			kind = "point",
			map = "ashen_cave",
			x = 60,
			z = 0,
			yaw = 270,
			dist = 46,
			height = 9,
			lift = 5,
			orbit = 0,
			push = 10,
		},
		lines = { line("freedSmith", "cutscene.ch3_freed.l1"), line("freedVillager", "cutscene.ch3_freed.l2") },
	},
	{
		-- Azgor's furnace goes out (the arena of the dungeon: the shot is over the player)
		id = "ch3_azgor",
		kind = "scene",
		quest = "azgor",
		on = "objective",
		index = 1,
		shot = { kind = "self", dist = 22, height = 14, orbit = 40 },
		lines = { line(nil, "cutscene.ch3_azgor.l1"), line("boss:azgor", "cutscene.ch3_azgor.l2") },
	},
	{
		-- the end of chapter III: Dorgan's forge at night, sparks, the spearhead on the shaft, Anzelm beside him
		id = "ch3_end",
		kind = "scene",
		quest = "coldFire",
		on = "turnIn",
		shot = { kind = "npc", npc = "blacksmith", dist = 10, height = 3, lift = 4.5, orbit = 8 },
		figures = { anzelmBeside("blacksmith") },
		light = { color = "#FF8A3A", range = 16 },
		clock = 22,
		lines = {
			line("blacksmith", "cutscene.ch3_end.l1"),
			line("brother_anzelm", "cutscene.ch3_end.l2"),
			line("captain", "cutscene.ch3_end.l3"),
		},
		title = "story.chapter.3.end",
	},
	-- S105: chapter IV "The Long Winter" (the Frost Peaks) and the finale "The First Spring" ---------------------------
	{
		-- the chapter card from the horned cairn along the Ice Wolf Valley east, towards the Step and the passes
		id = "ch4_title",
		kind = "chapter",
		quest = "frostpeak",
		on = "objective",
		index = 1,
		shot = {
			kind = "point",
			map = "frostpeak",
			x = -600,
			z = -14,
			yaw = 90,
			dist = 50,
			height = 10,
			lift = 10,
			push = 12,
			orbit = 4,
		},
		title = "cutscene.ch4_title.title",
		subtitle = "story.chapter.4",
		lines = { line(nil, "cutscene.ch4_title.l1"), line(nil, "cutscene.ch4_title.l2") },
	},
	{
		-- the ice window of the Mountain King's Den: three trappers frozen in it, a lantern still glowing at their feet
		-- (jaskinie R04: the window with the mammoth stands beside the throne now)
		id = "grottoTrappers",
		kind = "scene",
		quest = "iceGrotto",
		on = "objective",
		index = 3,
		shot = {
			kind = "point",
			map = "frostpeak_grotto",
			x = 164.5,
			z = 22.7,
			yaw = 76, -- the model's own trappers stay out of the shot
			dist = 16,
			height = 3,
			lift = 4,
			orbit = 6,
			push = 4,
		},
		figures = {
			figure("trapper", 162.5, 26.2, 60, "none", false, true),
			figure("trapper", 164, 22.4, 60, "none", false, true),
			figure("trapper", 166.5, 19.2, 40, "none", false, true),
		},
		props = { prop("lantern", 163.1, 20.2, 0, 260, true) },
		light = { color = "#FFB46E", range = 10 },
		lines = {
			line(nil, "cutscene.grottoTrappers.l1"),
			line("journal", "cutscene.grottoTrappers.l2"),
			line("journal", "cutscene.grottoTrappers.l3"),
		},
	},
	{
		-- the courtyard under the glacier from below: the Frost Flower pulsing over it, a frozen knight raising his head
		id = "frostBloom",
		kind = "scene",
		quest = "frozenHold",
		on = "objective",
		index = 3,
		shot = {
			kind = "point",
			map = "frostpeak_hold",
			x = 7,
			z = -5,
			yaw = 0,
			dist = 18,
			height = -12,
			lift = 16,
			orbit = 12,
			push = 2,
		},
		figures = { figure("knight", 7, 12, 0, "none", false, true) },
		light = { color = "#9FE0FF", range = 18 },
		lines = { line(nil, "cutscene.frostBloom.l1"), line(nil, "cutscene.frostBloom.l2") },
	},
	{
		-- Q-fabula: the chapel of the Hold after the Ice Jailer falls: Mira freed from the ice
		id = "miraFreed",
		kind = "scene",
		quest = "miraRescue",
		on = "complete",
		shot = {
			kind = "point",
			map = "frostpeak_hold",
			x = 130,
			z = -68,
			yaw = 180,
			dist = 14,
			height = 4,
			lift = 4,
			orbit = 8,
			push = 3,
		},
		figures = { figure("mira", 130, -66, 0, "none") },
		light = { color = "#9FE0FF", range = 14 },
		lines = {
			line(nil, "cutscene.miraFreed.l1"),
			line("scout_meadows", "cutscene.miraFreed.l2"),
			line("scout_meadows", "cutscene.miraFreed.l3"),
		},
	},
	{
		-- the crystals of the Frozen Lake flash together (the heart under the glacier)
		id = "crystalPulse",
		kind = "scene",
		quest = "frozenLake",
		on = "objective",
		index = 2,
		shot = { kind = "anchor", anchor = "crystal_garden", dist = 22, height = 6, lift = 4, orbit = 20 },
		light = { color = "#9FE0FF", range = 20 },
		lines = { line(nil, "cutscene.crystalPulse.l1"), line(nil, "cutscene.crystalPulse.l2") },
	},
	{
		-- the ghost of Halgrim before the keep (the NPC stands there already)
		id = "halgrimRises",
		kind = "scene",
		quest = "iceWatch",
		on = "objective",
		index = 1,
		shot = { kind = "npc", npc = "ghost_halgrim", dist = 12, height = 3, lift = 4.5, orbit = 10 },
		light = { color = "#C8DDF0", range = 12 },
		lines = {
			line("ghost_halgrim", "cutscene.halgrimRises.l1"),
			line("ghost_halgrim", "cutscene.halgrimRises.l2"),
		},
	},
	{
		-- Q-fabula: Halgrim gives Mira the banner of House Vael before the keep
		id = "vaelBanner",
		kind = "scene",
		quest = "vaelBanner",
		on = "complete",
		shot = { kind = "npc", npc = "ghost_halgrim", dist = 13, height = 3, lift = 4.5, orbit = 10 },
		figures = { figure("mira", 625, 566, 90, "none") },
		light = { color = "#C8DDF0", range = 12 },
		lines = {
			line("ghost_halgrim", "cutscene.vaelBanner.l1"),
			line("scout_meadows", "cutscene.vaelBanner.l2"),
		},
	},
	{
		-- the chapel of eternal winter: Halgrim by the sword in the ice, three knights crumbling to snow; the end card
		id = "thornWhole",
		kind = "scene",
		quest = "oathWords",
		on = "objective",
		index = 2,
		shot = {
			kind = "point",
			map = "frostpeak_hold",
			x = 130,
			z = -72,
			yaw = 180,
			dist = 20,
			height = 5,
			lift = 5,
			orbit = 8,
			push = 4,
		},
		figures = {
			figure("halgrim", 125, -74, 150, "none", true),
			figure("knight", 122, -64, 0, "frost", false, true),
			figure("knight", 130, -61, 0, "frost", false, true),
			figure("knight", 138, -64, 0, "frost", false, true),
		},
		light = { color = "#E8C25A", range = 14 },
		lines = {
			line("ghost_halgrim", "cutscene.thornWhole.l1"),
			line("ghost_halgrim", "cutscene.thornWhole.l2"),
			line(nil, "cutscene.thornWhole.l3"),
		},
		title = "cutscene.thornWhole.title",
	},
	{
		-- Ilvar on the sanctuary's upper step, the colossus's eyes gone dark; he walks off into the frost
		id = "ilvarStairs",
		kind = "scene",
		quest = "dragonTemple",
		on = "objective",
		index = 3,
		shot = {
			kind = "point",
			map = "frostpeak",
			x = 610,
			z = -96,
			yaw = 180,
			dist = 24,
			height = 5,
			lift = 5,
			orbit = 6,
			push = 6,
		},
		figures = { figure("ilvar", 610, -97, 180, "frost") },
		lines = {
			line("ilvar", "cutscene.ilvarStairs.l1"),
			line("ilvar", "cutscene.ilvarStairs.l2"),
			line("ilvar", "cutscene.ilvarStairs.l3"),
			line("ilvar", "cutscene.ilvarStairs.l4"),
		},
	},
	{
		-- the Dragon Stairs at dawn: the scouts of the four lands
		id = "eveOfBattle",
		kind = "scene",
		quest = "eveOfBattle",
		on = "objective",
		index = 3,
		shot = {
			kind = "point",
			map = "frostpeak",
			x = 560,
			z = 0,
			yaw = 90,
			dist = 18,
			height = 4,
			lift = 4,
			orbit = 12,
			push = 4,
		},
		clock = 6.5,
		figures = {
			figure("scout", 557, -6, 90, "none"),
			figure("scout", 557, 6, 90, "none"),
			figure("scout", 563, -2.5, 90, "none"),
			figure("scout", 563, 2.5, 90, "none"),
		},
		lines = {
			line("scout_meadows", "cutscene.eveOfBattle.l1"),
			line("scout_duskwood", "cutscene.eveOfBattle.l2"),
			line("scout_ashen", "cutscene.eveOfBattle.l3"),
			line("scout_frostpeak", "cutscene.eveOfBattle.l4"),
		},
	},
	{
		-- the middle of the lair's arena: the Thorn of Vael in the ice
		id = "vaelgrathFalls",
		kind = "scene",
		quest = "vaelgrath",
		on = "objective",
		index = 1,
		shot = {
			kind = "point",
			map = "dungeon_frostpeak",
			x = 0,
			z = -10,
			yaw = 180,
			dist = 26,
			height = 3,
			lift = 5,
			orbit = 30,
			push = 10,
		},
		props = { prop("thorn", 0, -10, 0, 25) },
		light = { color = "#CFF6FF", range = 16 },
		lines = { line(nil, "cutscene.vaelgrathFalls.l1"), line(nil, "cutscene.vaelgrathFalls.l2") },
	},
	{
		-- the finale's card over the market square under snow (the city's season is "snow" by now)
		id = "finaleTitle",
		kind = "chapter",
		quest = "snowInSummer",
		on = "accept",
		shot = { kind = "city", push = 24, orbit = 6 },
		title = "cutscene.finaleTitle.title",
		subtitle = "story.chapter.5",
		lines = { line(nil, "cutscene.finaleTitle.l1"), line(nil, "cutscene.finaleTitle.l2") },
	},
	{
		-- Aldric and Anzelm on the square in the snow
		id = "snowInSummer",
		kind = "scene",
		quest = "snowInSummer",
		on = "accept",
		shot = { kind = "npc", npc = "captain", dist = 11, height = 3, lift = 4.5, orbit = 8 },
		figures = { besideCaptain() },
		lines = {
			line("captain", "cutscene.snowInSummer.l1"),
			line("brother_anzelm", "cutscene.snowInSummer.l2"),
			line("captain", "cutscene.snowInSummer.l3"),
		},
	},
	{
		-- Q-fabula: Ilvar in the Rite Circle before the fight (the scene of the same name plays when the rite breaks)
		id = "ilvarCircle",
		kind = "scene",
		quest = "voiceOfWinter",
		on = "objective",
		index = 1,
		shot = {
			kind = "point",
			map = "frostpeak",
			x = 628,
			z = -574,
			yaw = 177,
			dist = 22,
			height = 5,
			lift = 4,
			orbit = 8,
			push = 4,
		},
		figures = { siteFigure("ilvar", "summitRite", 3.4, 0.5, 0, "frost") },
		light = { color = "#9FE0FF", range = 18 },
		lines = {
			line("ilvar", "cutscene.ilvarCircle.l1"),
			line("ilvar", "cutscene.ilvarCircle.l2"),
			line("ilvar", "cutscene.ilvarCircle.l3"),
		},
	},
	{
		-- the Rite Circle: Ilvar by the Heart of Winter; at the end he turns to ice and stays so (the effect `rite` keeps
		-- his statue there for this player afterwards, Logic/FrostpeakGen/Rite)
		id = "voiceOfWinter",
		kind = "scene",
		quest = "voiceOfWinter",
		on = "objective",
		index = 3, -- Q-fabula: the rite, after Ilvar falls
		shot = {
			kind = "point",
			map = "frostpeak",
			x = 628,
			z = -574,
			yaw = 177,
			dist = 20,
			height = 5,
			lift = 4,
			orbit = 10,
			push = 4,
		},
		figures = { siteFigure("ilvar", "summitRite", 3.4, 0.5, 0, "freeze") },
		light = { color = "#9FE0FF", range = 18 },
		lines = {
			line("ilvar", "cutscene.voiceOfWinter.l1"),
			line("ilvar", "cutscene.voiceOfWinter.l2"),
			line("ilvar", "cutscene.voiceOfWinter.l3"),
			line(nil, "cutscene.voiceOfWinter.l4"),
		},
	},
	{
		-- the Thorn in the Heart of Winter (the effect `thorn` is built by now), gold light spreading over the circle
		id = "thornSinks",
		kind = "scene",
		quest = "firstSpring",
		on = "objective",
		index = 1,
		shot = { kind = "anchor", anchor = "summit_thorn", dist = 14, height = 4, lift = 3, orbit = 25 },
		light = { color = "#E8C25A", range = 20 },
		lines = { line(nil, "cutscene.thornSinks.l1"), line(nil, "cutscene.thornSinks.l2") },
	},
	{
		-- high over the city down to the market square in spring (flowers, the maypole, petals); the end card
		id = "firstSpring",
		kind = "scene",
		quest = "firstSpring",
		on = "turnIn",
		shot = {
			kind = "point",
			map = "city",
			-- R06 (plan B): the maypole on the east bank's market square (Logic/TownGen/Spring.MAYPOLE)
			x = 184,
			z = 44,
			yaw = 228,
			dist = 120,
			height = 60,
			lift = 4,
			orbit = 8,
			push = 70,
		},
		figures = { besideCaptain() },
		lines = {
			line("captain", "cutscene.firstSpring.l1"),
			line("brother_anzelm", "cutscene.firstSpring.l2"),
			line("captain", "cutscene.firstSpring.l3"),
		},
		title = "cutscene.firstSpring.title",
		subtitle = "cutscene.firstSpring.subtitle",
	},
}

-- start-R02: the intro moments. Every point comes from the world's data (the city's east gate, market hall and town
-- hall, the Meadows gate behind the city portal, the Frost Peaks' horn summit), so a rebuilt world moves the shots
-- with it; the offsets and heights below are the only hand-set numbers (looks, not balance).
local function cityGate(id: string): { x: number, z: number, out: { number } }
	for _, gate in Town.city.gates do
		if gate.id == id then
			return gate :: any
		end
	end
	error(`Cutscenes: no city gate {id}`)
end
local function citySpecial(id: string): Town.Special
	return assert(Town.special(id), id)
end
local function site(mapId: string, id: string): { x: number, z: number }
	return assert((Areas.byMap :: any)[mapId].sites[id], `{mapId}.{id}`)
end

local function key(t: number, x: number, z: number, h: number, lx: number, lz: number, lh: number): FlightKey
	return { t = t, x = x, z = z, h = h, lx = lx, lz = lz, lh = lh }
end

local function event(at: number, kind: FlightEventKind): FlightEvent
	return { at = at, kind = kind }
end

local EAST = cityGate("east") -- the gate the Meadows road leaves by (x, z, out = its outward direction)
local HALL = citySpecial("hala") -- the market hall in the middle of the square
local BELFRY = citySpecial("ratusz") -- the town hall and its bell tower
local GATE = site("meadows", "gate") -- the timber gate over the road behind the Meadows' city portal
local SUMMIT = site("frostpeak", "summit") -- the horn's summit with its snow plume
local OUT_X, OUT_Z = EAST.out[1], EAST.out[2]

local INTRO = {
	-- character.quests.scenes keys (false = owed, true = seen; no key = not decided yet, IntroService decides on entry)
	flags = table.freeze({ arrival = "introArrival", omen = "introOmen", kill = "introKill", skill = "introSkill" }),
	-- the player attribute the tutorial waits for (true: the arrival is over, skipped or not owed)
	attribute = "VaelIntroDone",
	-- seconds after entering with the arrival owed when the server sets the attribute anyway (a client that never
	-- reports); the scene stays owed
	serverWait = 180,
	cut = 0.35, -- seconds of each half of the white cut between legs
	clearance = 9, -- the eye stays at least this far over roofs and rocks under it
	-- sounds (Data/AudioIds upload names; a missing one is silence)
	sounds = table.freeze({ roar = "vs_mob_dragon_aggro_1", bell = "vs_boss_phase_1" }),
	arrival = {
		title = "intro.arrival.title",
		epithet = "intro.arrival.epithet",
		music = "ch1_open", -- the story scene whose mood plays (Data/Music.SCENE_MOOD: epic)
		legs = {
			{
				-- the snowy horn of the Frost Peaks in the evening light
				map = "frostpeak",
				seconds = 4.5,
				clock = 17.6,
				keys = {
					key(0, SUMMIT.x - 330, SUMMIT.z + 160, 80, SUMMIT.x, SUMMIT.z, 40),
					key(0.5, SUMMIT.x - 260, SUMMIT.z + 70, 66, SUMMIT.x + 10, SUMMIT.z - 10, 36),
					key(1, SUMMIT.x - 200, SUMMIT.z - 20, 56, SUMMIT.x + 20, SUMMIT.z - 40, 30),
				},
				events = { event(0, "snow") },
			},
			{
				-- low over the Meadows along the road to the gate of the city
				map = "meadows",
				seconds = 4,
				clock = 17.6,
				keys = {
					key(0, GATE.x + 330, GATE.z + 60, 50, GATE.x + 120, GATE.z, 8),
					key(0.5, GATE.x + 200, GATE.z + 30, 38, GATE.x, GATE.z, 10),
					key(1, GATE.x + 90, GATE.z + 12, 30, GATE.x - 60, GATE.z, 14),
				},
			},
			{
				-- over the fields to the east gate, over the walls and roofs to the square, the town hall's bell, down
				-- behind the player
				map = "city",
				seconds = 11,
				keys = {
					key(0, EAST.x + OUT_X * 200, EAST.z + OUT_Z * 200 + 30, 60, EAST.x, EAST.z, 22),
					key(
						0.22,
						EAST.x + OUT_X * 45,
						EAST.z + OUT_Z * 45 + 10,
						46,
						(EAST.x + HALL.x) / 2,
						(EAST.z + HALL.z) / 2,
						8
					),
					key(0.48, HALL.x + 150, HALL.z - 10, 58, HALL.x, HALL.z, 6),
					key(0.72, BELFRY.x + 60, BELFRY.z + 40, 44, BELFRY.x, BELFRY.z, 28),
				},
				toPlayer = true,
				events = {
					event(0.8, "title"),
					event(3.8, "gust"),
					event(4.0, "dragon"),
					event(7.6, "bell"),
				},
			},
		},
	} :: Flight,
	-- the omen on the road (godzina P3): after `kills` kills on `map` in one session a figure in a grey cloak stands
	-- on the highest ground `near`..`far` studs ahead (within `arc` degrees each side), frosted tracks lead to it, it
	-- vanishes in frost and Mira says one line
	omen = table.freeze({
		map = "meadows",
		kills = 5,
		seconds = 7,
		look = "ilvar",
		speaker = "scout_meadows",
		line = "intro.omen.l1",
		near = 38,
		far = 62,
		arc = 60,
		music = "voiceOfWinter", -- (dark mood)
		calm = 2.5, -- seconds without damage taken before it plays
	}),
	-- the first kill and the first skill (P7)
	firstKill = table.freeze({ color = "#F2D27A", coin = "#E8B83A" }),
	firstSkill = table.freeze({ seconds = 3.2, epithet = "intro.firstSkill.epithet" }),
}

-- S134h: a shot in a scaled cave (Logic/CavePlan) is written in plan units: its point, figures and props are drawn
-- scaled here, once (anchors come scaled from Areas.anchorById).
for _, scene in list do
	local shot = scene.shot
	local mapId = if shot.kind == "point"
		then shot.map
		elseif shot.kind == "anchor" then select(2, Areas.anchorById(shot.anchor or ""))
		else nil
	local s = if mapId then CavePlan.scale(mapId) else 1
	if s ~= 1 then
		if shot.kind == "point" and shot.x and shot.z then
			shot.x, shot.z = shot.x * s, shot.z * s
		end
		for _, f in scene.figures or {} :: { Figure } do
			f.x, f.z = f.x * s, f.z * s
		end
		for _, p in scene.props or {} :: { Prop } do
			p.x, p.z = p.x * s, p.z * s
		end
	end
end

local byId: { [string]: Scene } = {}
local byQuest: { [string]: { Scene } } = {}
for _, scene in list do
	assert(byId[scene.id] == nil, `Cutscenes: duplicate id {scene.id}`)
	byId[scene.id] = scene
	local scenes = byQuest[scene.quest]
	if not scenes then
		scenes = {}
		byQuest[scene.quest] = scenes
	end
	table.insert(scenes, scene)
end

return table.freeze({
	list = table.freeze(list),
	byId = table.freeze(byId),
	byQuest = table.freeze(byQuest),
	get = function(id: string): Scene?
		return byId[id]
	end,
	WHO = table.freeze(WHO),
	FIGURES = table.freeze(FIGURES),
	INTRO = INTRO,
})
