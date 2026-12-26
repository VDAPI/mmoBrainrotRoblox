--!strict
-- The models wired before the owner's rating (`prepared` in Data/WorldModels, docs/zespol/swiat/PRZYGOTOWANE.md), by
-- placement id: tests/worldmodels.spec counts them from here and reads what it has to know of the camps among them. An
-- entry stays when its model is accepted and goes when the model is dropped.
--   home: the camp groups standing in its plaza (default 1); replaces: false when it stands for no generated camp;
--   rim: its back stands in the first rise of the map's rim;
--   flat: the world studs round its middle inside which its ground may not rise over its walls' feet; past them its rock stands
--   in the slopes round it (default: nowhere);
--   bad: an offset at which the same model stands wrong ({ 0, 0 }: its own place without its pads): the spec's ground
--   check has to catch it there;
--   bowl: how deep under its base the plaza lies, a hollow of the map's terrain (default: level with it);
--   way: the map point its way in starts from, where its ground has no road (default: the nearest road)
export type Prepared = {
	home: number?,
	replaces: boolean?,
	rim: boolean?,
	flat: number?,
	bad: { number }?,
	bowl: number?,
	way: { number }?,
}

local PREPARED: { [string]: Prepared } = {}

-- prepared: wiszacy-most
PREPARED.hanging_bridge = {}
-- (end wiszacy-most)

-- prepared: wies-mlynska
PREPARED.mill_village = {}
-- (end wies-mlynska)

-- prepared: kryjowka-przemytnikow
PREPARED.smuggler_den = {}
-- (end kryjowka-przemytnikow)

-- prepared: stara-sztolnia
PREPARED.old_adit = {}
-- (end stara-sztolnia)

-- prepared: wilcze-legowisko
PREPARED.wolf_den = { bad = { -100, 0 } } -- 2026-12-25: on Mill Vale; into the land's west cliffs
-- (end wilcze-legowisko)

-- prepared: matecznik-niedzwiedzi
PREPARED.bear_ravine = { flat = 45, bad = { 40, 0 } } -- its cliffs stand in the bowl's own rock walls
-- (end matecznik-niedzwiedzi)

-- prepared: ropuszy-mokradel
PREPARED.toad_mire = { way = { -456, 632 } } -- from the ground's arrival (Data/Areas), where its map stone sends a player
-- (end ropuszy-mokradel)

-- prepared: debowy-las
PREPARED.old_oakwood = {}
-- (end debowy-las)

-- prepared: polana-krolikow
PREPARED.rabbit_glade = {}
-- (end polana-krolikow)

-- krucze-pole (its plants are a file and a placement of their own)
-- (2026-12-26, v03: `flat` ends before its terraces' walls, which hold up its own shaped ground, Data/Lands/CrowGround; their heights:
-- tests/world_crow_field.spec)
PREPARED.crow_field = { flat = 33, bad = { 0, -60 } }
PREPARED.crow_field_grain = {}
-- (end krucze-pole)

-- prepared: klify-nietoperzy
PREPARED.bat_cliffs = { replaces = false, rim = true, bad = { 0, 110 } } -- (2026-12-25: into the ravine before it)
-- (end klify-nietoperzy)

-- prepared: gawra-czarnych
PREPARED.bear_hollow = { replaces = false, rim = true, flat = 102, bad = { 28, 28 } } -- at the end of the gorge's road
-- (2026-12-25, v02: its earth is the terrain, Geo.relief, so 40 studs along the gorge it still stands; 40 across, in the wall, not)
-- (end gawra-czarnych)

-- prepared: zgnily-gaj
PREPARED.rotting_grove = { replaces = false, bad = { 0, 40 } } -- no generated camp stood there
-- (end zgnily-gaj)

-- prepared: gniazda-skorpionow
PREPARED.scorpion_nests = { home = 2, replaces = false, bad = { 0, 40 } } -- the dunes' five packs over four homes
-- (end gniazda-skorpionow)

-- prepared: leze-bazyliszka
PREPARED.basilisk_lair = { bad = { 0, -40 } }
-- (end leze-bazyliszka)

-- prepared: rowniny-salamander
PREPARED.salamander_springs = { home = 2, replaces = false } -- no named build stood there
-- (end rowniny-salamander)

-- prepared: jaskinie-yeti
PREPARED.yeti_caves = { flat = 100, bad = { 0, -60 } } -- its back in the slope behind the shelf
-- (end jaskinie-yeti)

-- prepared: dolina-wilkow
PREPARED.ice_wolf_valley = { replaces = false, flat = 105, bad = { 0, 0 } } -- its back in the valley's side; no camp stood there
-- (end dolina-wilkow)

-- prepared: krysztaly-jeziora
PREPARED.crystal_heart = { bad = { 0, -40 } }
-- (end krysztaly-jeziora)

-- prepared: twierdza-olbrzymow
PREPARED.giants_hold = { flat = 110, bad = { 0, 90 } } -- its back and its west wall stand in the mountain and the gate's spur
PREPARED.giants_hold_keep = {} -- the second file of the same art, at the same origin
-- (end twierdza-olbrzymow)

-- prepared: kurhan-hrimvalda
PREPARED.hrimvald_barrow = {} -- the world boss's place (tests/world_hrimvald_barrow.spec)
-- (end kurhan-hrimvalda)

-- prepared: leze-wyrmow
PREPARED.wyrm_lair = { flat = 79, bowl = 3.6, bad = { 0, -40 } } -- its north-west ledge leans on the Wyrm Spire's horn
PREPARED.wyrm_lair_bones = {} -- the second file of the same art, at the same origin
-- (end leze-wyrmow)

-- prepared: twierdza-kultu
PREPARED.cult_fortress_gate = {} -- four files of one art at one origin (tests/world_cult_fortress.spec)
PREPARED.cult_fortress_yard = {}
PREPARED.cult_fortress_ritual = {}
PREPARED.cult_fortress_keep = {}
-- (end twierdza-kultu)

-- prepared: cytadela-lawy
PREPARED.lava_citadel_gate = {} -- four files of one art at one origin (tests/world_lava_citadel.spec)
PREPARED.lava_citadel_yard = {}
PREPARED.lava_citadel_forge = {}
PREPARED.lava_citadel_keep = {}
-- (end cytadela-lawy)

-- prepared: lodowa-warownia
PREPARED.ice_hold_gate = {} -- four files of one art at one origin (tests/world_ice_hold.spec)
PREPARED.ice_hold_yard = {}
PREPARED.ice_hold_hall = {}
PREPARED.ice_hold_keep = {}
-- (end lodowa-warownia)

return PREPARED
