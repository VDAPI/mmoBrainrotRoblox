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
			lots = { "h126", "h097" },
			gardens = { "g128", "g135", "g136", "g145" },
			streets = { "stajenna", "turniejowa" },
		},
		-- h097 (south of the plaza, x 190 z -43) stood in the plaza's blend: its ground rose over its plinth (lotpads)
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
		z = -252,
		y = 6, -- the plateau (plan height 6)
		rot = 180,
		blend = 8,
		props = { "arenaFame", "tourneyFame" },
		clear = { gardens = { "g106", "g107", "g108", "g115" } },
	},
}

return models :: { Types.TownModelPlace }
