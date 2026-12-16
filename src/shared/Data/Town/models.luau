--!strict
-- 2026-12-16 (owner: "chciałbym ją zobaczyć w Roblox Studio"): whole Blender buildings in the city, in place of a
-- generator's special building. The geometry is generated (Data/Town/Models/<model>.luau, tools/kit/town_models.py);
-- here is where each stands and what of the generated plan (Data/Town/city.luau, docs/miasto/tools) makes way for it.
-- Data/Town applies the changes when it loads, so a re-export of city.luau keeps them (an id that is gone is skipped;
-- tests/townmodels.spec checks that nothing new stands in a building's core).
--
-- Placement (Logic/ModelFrame): `x`, `z` the map point of the Blender origin, `y` the map height of Blender z = 0,
-- `rot` the building's turn (its front, Blender -Y, faces (-sin rot, -cos rot)). Keep x, z multiples of 4 and rot a
-- multiple of 90: the ground grid's nodes then sit on the terrain's voxel centres. `blend`: studs over which the
-- model's ground meets the plan's around its grid (Logic/TownModels).
--
-- Without the model in ReplicatedStorage.Assets.Kit.city the generator's building (`special`, moved onto the site)
-- stands there as before (Util/TownModels); the ground, the cleared plots and the NPC spots are the model's either way.

local Types = require("./Types")

-- (untyped literal: luau-lsp does not match the street literals to Types.Street exactly)
local models: { any } = {
	{
		-- the Forge under the Mountain (miasto.wielka-kuznia v4): its stair comes down onto Ulica Popielna west of
		-- the market; the crag stands where the craft quarter's back plots were
		id = "kuznia",
		model = "city_greatforge_01",
		x = -196,
		z = 80,
		y = 7.8, -- the stair's foot (Blender z -7.5) on the street (plan height ~0.3)
		rot = 0,
		blend = 10,
		-- the generator's forge, on the terrace, while the model is not imported
		special = { x = -196, z = 63.5, w = 30, d = 14 },
		clear = {
			lots = { "h016", "h018", "h054", "h055", "h056", "h057", "h058", "h136", "h137", "h138", "h139", "h140" },
			gardens = { "g016", "g017", "g027", "g028", "g034", "g045", "g046", "g047" },
			streets = { "mlynska" },
		},
	},
	{
		-- the Courtyard of the Iron Oath with its training yard (miasto.koszary v4): on the castle hill, its stairs
		-- facing south over the upper town towards the Temple Square; the Castellan's Keep, its curtain wall and
		-- Ulica Zamkowa made way (the keep stays the fallback)
		id = "donzon",
		model = "city_barracks_01",
		x = -176,
		z = -212,
		y = 21.5, -- the street at the stairs' foot (Blender z -9.5) on the upper town (12)
		rot = 180,
		blend = 10,
		special = { x = -176, z = -207, w = 28, d = 28 },
		clear = {
			gardens = { "g020", "g021", "g022", "g023", "g029", "g030", "g037", "g038", "g039" },
			plateaus = { "castle" },
			ramps = { "zamkowa" },
			squares = { "dziedziniec" },
			retaining = {
				"rw024",
				"rw025",
				"rw026",
				"rw027",
				"rw028",
				"rw029",
				"rw030",
				"rw031",
				"rw032",
				"rw033",
				"rw034",
				"rw035",
				"rw036",
				"rw037",
				"rw038",
				"rw039",
				"rw043",
				"rw044",
				"rw045",
				"rw046",
				"rw047",
				"rw048",
			},
		},
		-- the lane from the stairs' foot to the Temple Square (Ulica Zamkowa's name stays with it)
		streets = {
			{
				id = "koszarowa",
				name = "Ulica Zamkowa",
				kind = "lane",
				w = 10,
				pts = { { -176, -151 }, { -150, -143 } },
			},
		},
		-- the cemetery gives its west strip to the yard's slope
		cemetery = { { -126, -281.3 }, { -60, -285 }, { -40, -250 }, { -60, -212 }, { -126, -212 } },
	},
	{
		-- the Ristalle (pvp.arena v04, owner 2026-12-16: 100/100; tools/kit/arena_model.py): the gothic colosseum with
		-- the Arena Lantern on its north tower. Turned 270: the fighters' gates (Blender +-Y) face west and east like
		-- the starts, the way out (Blender -X) south. Its plaza reaches 68 studs from the sand's centre, so the sand
		-- moves 10 south (`arena`) to keep the north tower off the Champions' Square (which starts at z -218).
		id = "arena",
		model = "city_arena_01",
		x = 190,
		z = -150,
		y = 6, -- the plateau (plan height 6): the sand and the plaza on it
		rot = 270,
		blend = 36, -- wide: the plateau falls south of the arena (street stajenna), keep it walkable
		arena = { x = 190, z = -150, exit = { 205, -66 } }, -- the way out: past the south gate, on Stajenna
		special = { x = 190, z = -150, w = 80, d = 80 },
		clear = {
			lots = { "h126" },
			gardens = { "g128", "g135", "g136", "g145" },
			streets = { "stajenna", "turniejowa" },
		},
		-- the lanes up to the arena now end at its plaza (the sand moved 10 studs south, the building is bigger)
		streets = {
			{ id = "stajenna", name = "Stajenna", kind = "lane", w = 10, pts = { { 205, -4 }, { 205, -80 } } },
			{
				id = "turniejowa",
				name = "Turniejowa",
				kind = "lane",
				w = 10,
				pts = { { 84, -140 }, { 128, -99 }, { 184, -80 } },
			},
		},
	},
	{
		-- the Champions' Square (pvp.plac v04, owner 2026-12-16: 100/100; tools/kit/town_models.py --square): the
		-- terrace ring with the sun mosaic, the column of the Champions' Fire, the gothic cloister, the gate towers
		-- and the entrance pylons, scaled 0.65 (48 x 57 studs). Turned 180: the stair and the two Hall of Fame boards
		-- face south to the Ristalle. It does not fit the paved square (45 studs deep between the arena's plaza,
		-- z -218, and the city wall): it stands on its west end over the back gardens, its stair's foot 3.5 studs
		-- off the arena's plaza and its gate towers 5 off the wall; the square's paving east of it stays the
		-- forecourt. It stands for the two generated Hall of Fame props (Logic/TownGen/Props fameHall), which stay
		-- the fallback while the model is not imported (World/ChampionSquare builds the halls' surfaces on it).
		id = "placCzempionow",
		model = "city_champions_01",
		x = 144,
		z = -246,
		y = 6, -- the plateau (plan height 6)
		rot = 180,
		blend = 8,
		props = { "arenaFame", "tourneyFame" },
		clear = { gardens = { "g106", "g107", "g108", "g115" } },
	},
	-- 2026-12-16, round miasto-R03 (owner accepted on the review page): the GLB-only buildings (tools/kit/town_models.py
	-- SPECS). The Inn (miasto.karczma v2) on its mound north of Ulica Kupiecka, where the generator's tavern stood.
	{
		id = "karczma",
		model = "city_tavern_01",
		x = 160,
		z = -40,
		y = 7.6, -- the street at the stairs' foot (Blender z -7.2) on the plan (0.4)
		rot = 180,
		blend = 10,
		special = { x = 160, z = -43, w = 30, d = 26 },
		clear = { lots = { "h097", "h098" }, gardens = { "g112", "g119" } },
	},
	-- The House of the Alchemists (miasto.dom-alchemikow v4, 94 x 74 with its garden): north of Ulica Popielna, east of
	-- Podgórna (which stays), its stairs on the street; the three alchemists at their stations inside
	{
		id = "apteka",
		model = "city_alchemy_01",
		x = -164,
		z = -28,
		y = 0.2,
		rot = 180,
		blend = 10,
		special = { x = -164, z = -28, w = 22, d = 20 },
		clear = {
			lots = { "h015", "h017", "h109" },
			gardens = { "g026", "g032", "g033", "g043", "g044", "g054", "g055" },
		},
	},
	-- The Hunters' Range (miasto.strzelnica v4): south of the East Gate square, its antler gate on the square; the
	-- stable makes way to Nadrzeczna (below)
	{
		id = "loza",
		model = "city_archery_01",
		x = 250,
		z = 60,
		y = 6.7, -- the ground before the gate's stairs (Blender z ~-6.3) on the plan (0.4)
		rot = 0,
		blend = 4, -- its square stands over Spichrzowa: the slope down to the street stays off the street
		special = { x = 235, z = 46, w = 26, d = 16 },
		clear = {
			lots = { "h070", "h071", "h102", "h103", "h104" },
			gardens = { "g138", "g139", "g146", "g147", "g152", "g153" },
		},
		move = { stajnia = { x = 266, z = 110, rot = 180 } },
	},
	-- The Mage's Spire (miasto.iglica-maga v2) on the upper town where the mage tower stood, its stairs to the south
	{
		id = "wieza",
		model = "city_magespire_01",
		x = -248,
		z = -184,
		y = 12,
		rot = 180,
		blend = 10,
		special = { x = -248, z = -184, w = 14, d = 14 },
		clear = { gardens = { "g001", "g002", "g010", "g012" } },
	},
	-- The Spire's Training Circle (miasto.krag-maga v2) west of the Spire's stairs, its own stairs at the end of
	-- Ulica Rycerska (no NPC, no generator building)
	{
		id = "krag",
		model = "city_magecircle_01",
		x = -272,
		z = -140,
		y = 12,
		rot = 270,
		blend = 8,
		clear = { streets = { "rycerska" }, lots = { "h048" } },
		-- Ulica Rycerska's last leg passes east of the circle's stairs to the Spire's stairs (it ran over the circle)
		streets = {
			{
				id = "rycerska",
				name = "Ulica Rycerska",
				kind = "lane",
				w = 10,
				pts = { { -160, -97 }, { -232, -101 }, { -246, -112 }, { -250, -152 } },
			},
		},
	},
	-- The Dawn Garden (miasto.sanktuarium v2): the cleric's sanctuary takes the east of the cemetery behind the
	-- Temple of Light (the temple stays with the teacher and Brother Anzelm), its stairs on Katedralna
	{
		id = "sanktuarium",
		model = "city_sanctuary_01",
		x = -104,
		z = -230,
		y = 12,
		rot = 270,
		blend = 8,
		clear = { gardens = { "g059" } },
		cemetery = { { -126, -281.3 }, { -60, -285 }, { -48, -262 }, { -126, -258 } },
	},
	-- The Infirmary (miasto.lecznica v3): the healer leaves the temple for her own house in the herb lane north of
	-- Ulica Popielna, between the alchemists and the market
	{
		id = "lecznica",
		model = "city_infirmary_01",
		x = -80,
		z = -28,
		y = 11.7, -- the street at the stairs' foot (Blender z ~-7.9) on the plan (3.8, the market's slope)
		rot = 180,
		blend = 10,
		clear = {
			lots = { "h012", "h013", "h014", "h163", "h164", "h165" },
			gardens = { "g061" },
		},
	},
	-- The War Table (miasto.stol-wojenny v2): the captain's dais on the market, its stairs facing the spawn
	{
		id = "stol",
		model = "city_wartable_01",
		x = -40.25,
		z = 6.25,
		y = 4,
		rot = 315,
		blend = 6,
		clear = {},
		noSign = true,
	},
	-- 2026-12-16, round miasto-R04 (owner 100/100). The Square of the Four Paths (miasto.plac-sciezek v2): the
	-- fountain of the four class statues at the top of the Great Stairs, its stairs (they replace the old flight
	-- `schody`) down to the market's north-west corner, its west exit onto the Temple Square, its north exit onto the
	-- hill (Katedralna now starts there), its east exit a balcony over the upper town's edge. Turned 180: the stairs
	-- south; the mage points west to the Spire (12 deg off), the knight north, the priestess east, the huntress south.
	{
		id = "plac",
		model = "city_pathsquare_01",
		x = -64,
		z = -132,
		y = 12.5, -- the paving over the upper town (12): the west path meets the Temple Square level
		rot = 180,
		blend = 8,
		clear = {
			lots = { "h049", "h050", "h052" },
			gardens = { "g073" },
			streets = { "katedralna" },
			ramps = { "schody" },
			retaining = { "rw012", "rw013", "rw040", "rw041", "rw042" },
		},
		streets = {
			{
				id = "katedralna",
				name = "Katedralna",
				kind = "lane",
				w = 10,
				pts = { { -67, -172 }, { -56, -200 }, { -74, -244 } },
			},
		},
	},
	-- The Board under the Antlers (miasto.tablica v2): the contract board on its terrace and Huntmaster Dalibor's spot
	-- (both NPCs on the model, Data/Town/Models), where the generated board stood (its Build `questboard` steps aside
	-- while the model is present). The model's front faces Blender +Y: rot 0 turns the board to the market (south).
	{
		id = "tablica",
		model = "city_huntboard_01",
		x = 28,
		z = -68,
		y = 4.6, -- the market (4) 0.6 under the stairs' foot, as the art has it at Dalibor's feet
		rot = 0,
		blend = 4,
		props = { "questboard" },
		clear = {},
		noSign = true, -- the board is the sign
	},
	-- The Ring of the Waystones (miasto.krag-kamieni v2): Teodor's ring on the north side of Ulica Kupiecka inside the
	-- East Gate, across the street from the Shrine of Oblivion, its stairs on the street (Teodor on the dais)
	{
		id = "kamienie",
		model = "city_waystones_01",
		x = 236, -- 4 studs clear of the guardhouse
		z = -28,
		y = 0.4, -- the street at the stairs' foot
		rot = 180,
		blend = 6,
		clear = { lots = { "h009", "h099" }, gardens = { "g137" } },
	},
}

return models :: { Types.TownModelPlace }
